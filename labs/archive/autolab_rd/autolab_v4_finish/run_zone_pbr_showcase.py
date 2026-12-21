#!/usr/bin/env python3
"""
Render Zero-Texture Zone-Assigned PBR Material Plates across ALL 4 AutoLab V4 Champions!
Strictly uses `FinishZoneSpec` material masks (zero fake image textures, zero bump/normal
shaders!), keeps Panel 2 (`HONEST MATTE CLAY`) & Panel 3 (`EDGE-ON DISTAL TAPER`) 100%
monochrome clay, and outputs standalone `(2480, 980)` confirmation plates for blind
Flash + Senior Pro scoring alongside our monochrome single-shader scores!
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.config import find_drive_root
from curved_weapons_foundry import get_e1_finish_config, get_v1_finish_config
from run_baseline_finish_r2 import cfg_a1_r2, cfg_s2_r2
from v4_judge_helpers import compose_standalone_museum_plate
from v4_zone_pbr_render import render_zone_pbr_batch, save_zone_ids_for_stl


def main() -> None:
    drive = find_drive_root()
    v1_d = drive / "06_Parametric_Suites/08_AutoLab_V1_Engine_Proof"
    v2_d = drive / "06_Parametric_Suites/09_AutoLab_V2_LEGO_Foundry"
    v4 = drive / "06_Parametric_Suites/12_AutoLab_V4_Finish_9Plus"
    out_pbr = v4 / "04_Museum_Confirmation_Panel" / "Zone_PBR_Plates"
    out_pbr.mkdir(parents=True, exist_ok=True)

    dummy = out_pbr / "_unused.png"
    # For Zone-PBR display, assign seamless satin steel across full blade zones (tip doesn't get a hard band!)
    e1_zones = [asdict(z) for z in get_e1_finish_config(dummy).zones if z.name != "saber_tip"]
    for z in e1_zones:
        if z["name"] == "blade_forged":
            z["zone_type"] = "protect_edge"
    s2_zones = [asdict(z) for z in cfg_s2_r2(dummy).zones]
    for z in s2_zones:
        if z["name"] in ("blade_forged", "tip_razor"):
            z["zone_type"] = "protect_edge"
    a1_zones = [asdict(z) for z in cfg_a1_r2(dummy).zones]
    for z in a1_zones:
        if z["name"] in ("pommel",):
            z["zone_type"] = "cast_metal"
        if z["name"] in ("blade_forged",):
            z["zone_type"] = "protect_edge"
            z["x_range"] = [122.0, 178.0]
    a1_zones.append({"name": "cheek_iron", "zone_type": "forged_metal", "z_range": [572.0, 682.0], "x_range": [18.0, 128.0], "priority": 14})
    v1_zones = [asdict(z) for z in get_v1_finish_config(dummy).zones]
    for z in v1_zones:
        if z["name"] == "clip_tip":
            z["x_range"] = [10.0, 34.0]
            z["z_range"] = [355.0, 442.0]

    specs = [
        (
            "A1_Dwarven_Bearded_Axe_V4M2",
            v4 / "01_Baseline_Upgrades/A1_Dwarven_Bearded_Axe/V4_M2/A1_Dwarven_Bearded_Axe_V4_M2.stl",
            a1_zones,
            v1_d / "00_Concepts/A1_Dwarven_Bearded_Axe.jpg",
            (0.58, 0.98), -15.0, 8.0,
            "Dwarven Bearded Battle Axe (Zone-PBR Geom Audit)",
        ),
        (
            "S2_Dwarven_Runic_Greatsword_V4M2",
            v4 / "01_Baseline_Upgrades/S2_Dwarven_Runic_Greatsword/V4_M2/S2_Dwarven_Runic_Greatsword_V4_M2.stl",
            s2_zones,
            v2_d / "00_Concepts/S2_Dwarven_Runic_Greatsword.jpg",
            (0.04, 0.50), -16.0, 9.0,
            "Dwarven Runic Greatsword (Zone-PBR Geom Audit)",
        ),
        (
            "E1_Elven_Curved_Saber_R4FIN",
            v4 / "02_New_Curved_Weapons/E1_Elven_Curved_Saber/R4_FIN/E1_Elven_Curved_Saber_R4_FIN.stl",
            e1_zones,
            v4 / "00_Concepts/E1_Elven_Curved_Saber.jpg",
            (0.04, 0.42), -15.0, 8.0,
            "Elven Curved Saber (Zone-PBR Geom Audit)",
        ),
        (
            "V1_Viking_Seax_Dagger_R4FIN",
            v4 / "02_New_Curved_Weapons/V1_Viking_Seax_Dagger/R4_FIN/V1_Viking_Seax_Dagger_R4_FIN.stl",
            v1_zones,
            v4 / "00_Concepts/V1_Viking_Seax_Dagger.jpg",
            (0.12, 0.72), -15.0, 8.0,
            "Viking Broken-Back Seax Dagger (Zone-PBR Geom Audit)",
        ),
    ]

    rjobs = []
    post = []
    for name, stl_p, zones, cp, mz, maz, mel, title in specs:
        znpy = save_zone_ids_for_stl(stl_p, zones)
        aud = out_pbr / f"{name}_PBR_Audit4P.png"
        hero = out_pbr / f"{name}_PBR_Hero.png"
        rjobs.append({"stl": str(stl_p), "zones_npy": str(znpy), "out": str(aud), "mode": "audit4", "macro_z_frac": mz, "macro_azim": maz, "macro_elev": mel, "width": 2160, "height": 860, "samples": 44})
        rjobs.append({"stl": str(stl_p), "zones_npy": str(znpy), "out": str(hero), "mode": "hero", "width": 720, "height": 960, "samples": 44})
        post.append((name, cp, hero, aud, title))

    t0 = time.perf_counter()
    print(f"[Cycles OPTIX Zone-PBR] Rendering {len(rjobs)} views (samples=44, ZERO textures/bump)...")
    render_zone_pbr_batch(rjobs, samples=44)
    print(f"[Cycles OPTIX Zone-PBR] Done in {time.perf_counter()-t0:.1f}s")

    for name, cp, hero, aud, title in post:
        plate = out_pbr / f"{name}_ZonePBR_Standalone_Museum_Plate.jpg"
        compose_standalone_museum_plate(cp, hero, aud, plate, title)
        print("Wrote:", plate.name)


if __name__ == "__main__":
    main()
