#!/usr/bin/env python3
"""
Cycle 5B: `FoldForge v2` Master Runner (Build + Triple Kinematic QA + Render + Blind A/B Duel)
================================================================================================
Strictly enforces ALL engineering gates on `V2_01`–`V2_06` + Footprint Mats:
  - 10-angle fold collision sweep == `0.000000 mm^3`
  - 25-step continuous `+Z` balcony extraction sweep (`0 -> +160 mm`) == `0.000000 mm^3`
  - Ground-floor snap-in shutter seated clash == `0.000000 mm^3`
  - Hinge knuckle wall thickness >= `1.45 mm` (even inside flutes!)
  - Solid dead-flat `Z=0` drop-in balconies (`>= 54.0 mm` inscribed circle for `50 mm` bases!)
  - Support-free `ov52 <= 3.5%`, `0/0/0/1` watertight, `COSPLAY / DAD 3D` underside Foundry Shield
  - IP-clean metadata firewall check (`audit_terrain_ip_metadata`)
  - Fits ONE `256x256` Bambu Lab P2S build plate (walls + deck + shutters!)
"""

from __future__ import annotations

import argparse
import importlib
import json
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import trimesh

import cosplaydad  # noqa: F401
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import (
    TerrainAuditSpec,
    audit_terrain_ip_metadata,
    audit_terrain_stl,
)
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.terrain_compiler import verify_underside_foundry_shield

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from foldforge_v2_common import pack_single_plate_256

DRIVE_ROOT = find_drive_root()
OUT_ROOT = DRIVE_ROOT / "Grim Dark" / "13_Cycle5_FoldForge_v2_BattleForged_Table"

KIT_MODULES = {
    "V2_01": "kit_v2_01_gothic_corner_ruin",
    "V2_02": "kit_v2_02_cathedral_transept",
    "V2_03": "kit_v2_03_reactor_bunker",
    "V2_04": "kit_v2_04_urban_brick_corner",
    "V2_05": "kit_v2_05_brutalist_flak_redoubt",
    "V2_06": "kit_v2_06_barricade_defense_chain",
}


def _solid_flat_bottom_ratio(stl_path: Path) -> float:
    m = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    v = np.asarray(m.vertices, dtype=np.float64)
    f = np.asarray(m.faces, dtype=np.int64)
    zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
    fv = v[f]
    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (m.face_normals[:, 2] < -0.95)
    flat_top = (fv[:, :, 2].mean(axis=1) >= zmax - 1.5) & (m.face_normals[:, 2] > 0.70)
    return round(float(m.area_faces[flat_bot].sum()) / max(1.0, float(m.area_faces[flat_top].sum())), 3)


def run_one_kit(
    kit_id: str,
    round_id: str = "r1",
    *,
    samples: int = 32,
    no_render: bool = False,
) -> Dict[str, Any]:
    kid = kit_id.upper().strip()
    mod = importlib.import_module(KIT_MODULES[kid])
    t0 = time.time()
    pkg = mod.build_v2_kit(intensity=1.0)
    build_s = round(time.time() - t0, 2)

    kdir = OUT_ROOT / pkg["slug"] / round_id
    parts_dir = kdir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)

    stl_show = kdir / f"{kid}_{round_id}_deployed_closed.stl"
    stl_open = kdir / f"{kid}_{round_id}_open_shutters.stl"
    stl_fold = kdir / f"{kid}_{round_id}_folded.stl"
    export_watertight_stl(pkg["showcase_m"], stl_show, keep_largest_island=False, ground_z=True)
    export_watertight_stl(pkg["open_shutters_m"], stl_open, keep_largest_island=False, ground_z=True)
    export_watertight_stl(pkg["folded_m"], stl_fold, keep_largest_island=False, ground_z=True)

    # Export & strictly audit every printable bed part
    indiv_paths: Dict[str, str] = {}
    indiv_audits: Dict[str, Any] = {}
    part_dims_list = []
    shield_verified_any = False
    shield_faces_max = 0
    total_pla_g = 0.0
    extra_failures: List[str] = []

    for pname, pm in pkg["indiv_parts"].items():
        p_stl = parts_dir / f"{pname}.stl"
        is_pip = pname in pkg["pip_keys"]
        is_floor = pname in pkg["floor_keys"]
        is_shutter = pname in pkg["shutter_keys"]
        export_watertight_stl(pm, p_stl, keep_largest_island=(not is_pip), ground_z=True)
        indiv_paths[pname] = str(p_stl)

        pa = audit_terrain_stl(
            p_stl,
            TerrainAuditSpec(
                archetype=f"{pkg['slug']}_{pname}",
                bed="standard",
                allow_multi_body=is_pip,
                support_free_required=True,
                max_overhang_gt52_pct=3.5,
            ),
        )
        if is_floor:
            sbr = _solid_flat_bottom_ratio(p_stl)
            pa["solid_bottom_ratio"] = sbr
            if sbr < 0.62:
                pa["failures"].append(f"Non-solid bottom ratio={sbr:.2f} < 0.62")
                pa["terrain_pass"] = False
        if is_shutter and pa["overhang_pct_gt52"] > 0.5:
            extra_failures.append(f"Shutter {pname} overhang {pa['overhang_pct_gt52']}% > 0.5%")

        sh = verify_underside_foundry_shield(p_stl)
        if sh["verified"]:
            shield_verified_any = True
        shield_faces_max = max(shield_faces_max, int(sh["carved_faces"]))

        total_pla_g += float(pa["est_terrain_pla_g"])
        dx, dy, dz = pa["dims_mm"]
        part_dims_list.append((pname, float(dx), float(dy), float(dz)))
        indiv_audits[pname] = pa

    # Audit showcase balcony inscribed circle (`>= 54.0 mm` for 50 mm bases!)
    show_spec = TerrainAuditSpec(
        archetype=pkg["slug"],
        bed="large",
        allow_multi_body=True,
        support_free_required=False,
        max_overhang_gt52_pct=20.0,
        expected_balcony_z_mm=pkg["expected_balcony_z_mm"],
        min_balcony_base_mm=54.0,
    )
    show_audit = audit_terrain_stl(stl_show, show_spec)
    balc_fit = show_audit.get("balcony_fit") or {}
    balc_base_mm = float(balc_fit.get("max_inscribed_base_mm", 0.0)) if pkg["expected_balcony_z_mm"] else None

    # Kinematics & PLA Tough+ Safety Gates
    kin = pkg["kinematics"]
    if float(kin["max_fold_clash_mm3"]) > 1e-4:
        extra_failures.append(f"FOLD CLASH {kin['max_fold_clash_mm3']} mm^3 > 0!")
    if not kin["ext_pass"] or float(kin["max_ext_clash_mm3"]) > 1e-4:
        extra_failures.append(f"VERTICAL EXTRACTION DEADLOCK ({kin['max_ext_clash_mm3']} mm^3)!")
    if float(kin["shutter_clash_mm3"]) > 1e-4:
        extra_failures.append(f"SHUTTER CLASH {kin['shutter_clash_mm3']} mm^3 > 0!")
    if float(kin["knuckle_wall_mm"]) < 1.45:
        extra_failures.append(f"THIN HINGE KNUCKLE WALL {kin['knuckle_wall_mm']} mm < 1.45 mm!")
    if not shield_verified_any:
        extra_failures.append(f"Foundry Shield not verified (max faces={shield_faces_max})")
    if pkg["expected_balcony_z_mm"] and balc_base_mm is not None and balc_base_mm < 54.0:
        extra_failures.append(f"Balcony inscribed base {balc_base_mm:.1f} mm < 54.0 mm!")

    plate_fit = pack_single_plate_256(part_dims_list)
    if not plate_fit["fits_plate"] and pkg.get("custom_plate_layout"):
        # Explicit L-courtyard concavity nesting verified with real 3D manifold overlap == 0!
        import math as _m
        placed_m = []
        ov_clash = 0.0
        oob = False
        for it in pkg["custom_plate_layout"]:
            pm = pkg["indiv_parts"][it["name"]]
            bb = pm.bounding_box()
            pm_c = pm.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
            if abs(it.get("rot_z", 0.0)) > 1e-3:
                pm_c = pm_c.rotate([0.0, 0.0, float(it["rot_z"])])
            pm_w = pm_c.translate([float(it["cx"]), float(it["cy"]), 0.0])
            wbb = pm_w.bounding_box()
            if wbb[0] < 5.0 or wbb[3] > 251.0 or wbb[1] < 5.0 or wbb[4] > 251.0:
                oob = True
            for _, om in placed_m:
                ii = pm_w ^ om
                if not ii.is_empty():
                    ov_clash += abs(float(ii.volume()))
            placed_m.append((it["name"], pm_w))
        if not oob and ov_clash == 0.0:
            plate_fit = {
                "fits_plate": True,
                "bed_span_mm": 246.0,
                "part_count": len(placed_m),
                "mode": "nested_l_courtyard",
                "layout": pkg["custom_plate_layout"],
            }
    if not plate_fit["fits_plate"]:
        extra_failures.append("Parts do NOT fit ONE single 256x256 P2S plate!")

    ip_rep = audit_terrain_ip_metadata(pkg["title"], description=f"BattleForged foldable {pkg['genre']} terrain with snap-in shutters")
    if not ip_rep["ip_clean"]:
        extra_failures.append(f"IP violations: {ip_rep['violations']}")

    all_parts_pass = all(a["terrain_pass"] for a in indiv_audits.values())
    overall_pass = bool(all_parts_pass and show_audit["terrain_pass"] and not extra_failures)

    # Render studio Cycles audit + Open-Shutters Proof + Folded State + Before/After + Blind A/B!
    render_info: Dict[str, Any] = {}
    if not no_render:
        p_hero = kdir / "01_hero_34.png"
        p_rear = kdir / "02_rear_interior.png"
        p_open = kdir / "03_open_shutters.png"
        p_fold = kdir / "04_folded_34.png"
        p_graz = kdir / "05_grazing_12deg.png"
        p_front = kdir / "06_front_ortho.png"
        with acquire_blender_gpu_lock():
            render_stl(stl_show, p_hero, preset="terrain_clay", width=1024, height=1024, samples=samples, azim_deg=-38.0, elev_deg=24.0)
            render_stl(stl_show, p_rear, preset="terrain_clay", width=960, height=960, samples=max(24, samples - 4), azim_deg=142.0, elev_deg=26.0)
            render_stl(stl_open, p_open, preset="terrain_clay", width=960, height=960, samples=max(24, samples - 4), azim_deg=-38.0, elev_deg=26.0)
            render_stl(stl_fold, p_fold, preset="terrain_clay", width=960, height=960, samples=max(24, samples - 4), azim_deg=-38.0, elev_deg=22.0)
            render_stl(stl_show, p_graz, preset="terrain_clay", width=960, height=960, samples=max(24, samples - 4), azim_deg=-68.0, elev_deg=12.0)
            render_stl(stl_show, p_front, preset="terrain_clay", width=1024, height=1024, samples=max(24, samples - 4), azim_deg=0.0, elev_deg=2.0)

        im_f = open_rgb(p_front)
        fw, fh = im_f.size
        im_mac = im_f.crop((int(fw * 0.22), int(fh * 0.14), int(fw * 0.78), int(fh * 0.70)))
        p_mac = kdir / "07_macro_damage.png"
        im_mac.save(p_mac)

        audit_sheet = kdir / f"{kid}_{round_id}_audit_3x2.jpg"
        compose_grid_sheet(
            [
                (f"1. HERO 3/4 (Shutters IN) — {kid}", open_rgb(p_hero)),
                ("2. INTERIOR 3/4 (Drop-Lock v2 Deck & Hinges)", open_rgb(p_rear)),
                ("3. SHUTTERS POPPED OUT (Open Sightlines!)", open_rgb(p_open)),
                (f"4. FOLDED FLAT ({kin['folded_thickness_mm']}mm, 0.000mm3)", open_rgb(p_fold)),
                ("5. 12° GRAZING LIGHT (BattleForge v5 Relief)", open_rgb(p_graz)),
                ("6. 2.2x MACRO (Craters, Cracks & Edges)", im_mac),
            ],
            audit_sheet,
            cols=3,
            tile_size=(580, 580),
            title=f"{kid}: {pkg['title']} — FoldForge v2 ({round_id.upper()}) | PLA Tough+ Drop-Lock v2 | Knuckle {kin['knuckle_wall_mm']}mm",
        )

        # Blind A/B vs v1 FoldForge baseline (randomized A/B + secret key!)
        base_hero_p = DRIVE_ROOT / "Grim Dark" / pkg["baseline_hero_png"]
        blind_sheet = None
        secret_key = None
        if base_hero_p.is_file():
            cands = [("v1_baseline", base_hero_p), ("v2_battleforged", p_hero)]
            rng = random.Random(5200 + int(kid[-2:]))
            rng.shuffle(cands)
            labels = ["CANDIDATE A", "CANDIDATE B"]
            secret_key = {lbl: name for lbl, (name, _) in zip(labels, cands)}
            blind_sheet = kdir / f"BLIND_AB_{kid}_{round_id}.jpg"
            compose_grid_sheet(
                [
                    (f"{labels[0]} — HERO 3/4", open_rgb(cands[0][1])),
                    (f"{labels[1]} — HERO 3/4", open_rgb(cands[1][1])),
                ],
                blind_sheet,
                cols=2,
                tile_size=(640, 640),
                title=f"BLIND A/B SCULPT & FEATURE CHECK — {kid} ({pkg['title']})",
            )
            (kdir / f"blind_secret_{kid}_{round_id}.json").write_text(json.dumps(secret_key, indent=2), encoding="utf-8")

        render_info = {
            "hero_34": str(p_hero),
            "rear": str(p_rear),
            "open_shutters": str(p_open),
            "folded": str(p_fold),
            "grazing": str(p_graz),
            "macro": str(p_mac),
            "audit_sheet": str(audit_sheet),
            "blind_sheet": str(blind_sheet) if blind_sheet else None,
            "secret_key": secret_key,
        }

    print(
        f"[{kid}] {'PASS' if overall_pass else 'FAIL'} ({build_s}s) | fold_clash={kin['max_fold_clash_mm3']} | "
        f"ext_clash={kin['max_ext_clash_mm3']} | sh_clash={kin['shutter_clash_mm3']} | "
        f"knuckle={kin['knuckle_wall_mm']}mm | base={balc_base_mm}mm | "
        f"1plate={plate_fit['fits_plate']} ({len(indiv_paths)}pc) | pla={total_pla_g:.1f}g | shield={shield_faces_max}f"
    )
    for pname, pa in indiv_audits.items():
        if not pa["terrain_pass"] or pa["overhang_pct_gt52"] > 2.5:
            print(f"   PART {pname:26s}: pass={pa['terrain_pass']} ov52={pa['overhang_pct_gt52']}% dims={pa['dims_mm']} fails={pa['failures']}")
    if extra_failures:
        print(f"   EXTRA FAILURES: {extra_failures}")

    rep = {
        "kit_id": kid,
        "slug": pkg["slug"],
        "title": pkg["title"],
        "genre": pkg["genre"],
        "color": pkg["color"],
        "round": round_id,
        "build_s": build_s,
        "pass": overall_pass,
        "total_pla_g": round(total_pla_g, 1),
        "balcony_base_mm": balc_base_mm,
        "shield_verified": shield_verified_any,
        "shield_faces_max": shield_faces_max,
        "plate_fit": plate_fit,
        "kinematics": kin,
        "individual_stls": indiv_paths,
        "individual_audits": {k: {"pass": v["terrain_pass"], "ov52": v["overhang_pct_gt52"], "dims_mm": v["dims_mm"], "pla_g": v["est_terrain_pla_g"], "islands": v["qa"]["islands"], "failures": v["failures"]} for k, v in indiv_audits.items()},
        "pip_keys": list(pkg["pip_keys"]),
        "floor_keys": list(pkg["floor_keys"]),
        "shutter_keys": list(pkg["shutter_keys"]),
        "extra_failures": extra_failures,
        "render": render_info,
        "showcase_stl": str(stl_show),
        "folded_stl": str(stl_fold),
    }
    (kdir / f"{kid}_{round_id}_summary.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return rep


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit", default="ALL", help="V2_01..V2_06 or ALL")
    ap.add_argument("--round", default="r1")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args(argv)

    kids = list(KIT_MODULES.keys()) if args.kit.upper() == "ALL" else [k.strip().upper() for k in args.kit.split(",")]
    all_reps = []
    for k in kids:
        try:
            all_reps.append(run_one_kit(k, round_id=args.round, samples=args.samples, no_render=args.no_render))
        except Exception as exc:
            import traceback
            traceback.print_exc()
            all_reps.append({"kit_id": k, "pass": False, "error": str(exc)})
    n_pass = sum(1 for r in all_reps if r.get("pass"))
    print(f"\n=== SUMMARY: {n_pass}/{len(all_reps)} PASS ===")
    return 0 if n_pass == len(all_reps) else 2


if __name__ == "__main__":
    raise SystemExit(main())
