#!/usr/bin/env python3
"""
Cycle 6: Expo FoldForge 12-Piece Collection — Multi-Cycle QA, Render & Concept-Diff Harness
===========================================================================================
Supports `--kit E01..E12|ALL --cycle c1..c10 [--samples 28] [--no-render]`.
Enforces EVERY non-negotiable engineering gate:
  - 10-step hidden-hinge fold collision sweep == `0.000000 mm^3`
  - 25-step continuous `+Z` vertical balcony extraction sweep == `0.000000 mm^3`
  - Ground-floor snap-in shutter seated clash == `0.000000 mm^3` & `ov52 <= 0.5%` & `Z0 >= 25 mm^2`
  - Hinge knuckle wall thickness >= `1.48 mm` (PLA Tough+ `0.50` radial / `0.48` axial)
  - Solid dead-flat `Z=0` drop-in balconies (`>= 54.0 mm` inscribed circle for `50 mm` bases!)
  - Support-free `ov52 <= 3.5%`, `0/0/0/1` watertight, upright `COSPLAY / DAD 3D` Foundry Shield
  - IP-clean metadata firewall + Fits ONE `256x256 mm` Bambu Lab P2S build plate!
Generates:
  - `E##_c#_audit_3x2.jpg` (Hero Shutters IN | Interior Hidden Hinges | Shutters OUT | Folded Flat | 12° Grazing | 2.2× Macro)
  - `E##_c#_vs_concept.jpg` (Side-by-side Original Concept Art vs. 3D CAD Hero + Folded Proof!)
  - `E##_c#_summary.json` + appends to `E##_convergence_ledger.jsonl`
"""

from __future__ import annotations

import argparse
import importlib
import json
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

from expo_12_common import pack_single_plate_256

DRIVE_ROOT = find_drive_root()
OUT_ROOT = DRIVE_ROOT / "Grim Dark" / "15_Cycle6_Expo_FoldForge_12_Collection"
CONCEPTS_DIR = OUT_ROOT / "00_Concepts"

KIT_MODULES = {
    "E01": "kit_e01_bell_tower_bastion",
    "E02": "kit_e02_abbey_cloister_walk",
    "E03": "kit_e03_reliquary_gatehouse",
    "E04": "kit_e04_refinery_silo_bastion",
    "E05": "kit_e05_gantry_overpass_bridge",
    "E06": "kit_e06_armored_cargo_depot",
    "E07": "kit_e07_trench_command_dugout",
    "E08": "kit_e08_artillery_gun_pit",
    "E09": "kit_e09_siege_gatehouse_bastion",
    "E10": "kit_e10_sewer_sluice_overpass",
    "E11": "kit_e11_comms_relay_outpost",
    "E12": "kit_e12_shrine_obelisk_cloister",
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


def _z0_contact_area_mm2(stl_path: Path) -> float:
    m = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    v = np.asarray(m.vertices, dtype=np.float64)
    f = np.asarray(m.faces, dtype=np.int64)
    zmin = float(v[:, 2].min())
    fv = v[f]
    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.20, axis=1) & (m.face_normals[:, 2] < -0.92)
    return round(float(m.area_faces[flat_bot].sum()), 2)


def _find_concept_image(kit_id: str) -> Optional[Path]:
    if not CONCEPTS_DIR.is_dir():
        return None
    for ext in ("png", "jpg", "jpeg", "webp"):
        hits = sorted(CONCEPTS_DIR.glob(f"{kit_id}_*.{ext}"))
        if hits:
            return hits[0]
    return None


def run_one_kit(
    kit_id: str,
    cycle_id: str = "c1",
    *,
    samples: int = 28,
    no_render: bool = False,
) -> Dict[str, Any]:
    kid = kit_id.upper().strip()
    mod = importlib.import_module(KIT_MODULES[kid])
    importlib.reload(mod)
    t0 = time.time()
    pkg = mod.build_expo_kit(cycle_id=cycle_id)
    build_s = round(time.time() - t0, 2)

    kdir = OUT_ROOT / pkg["slug"] / cycle_id
    parts_dir = kdir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)

    stl_show = kdir / f"{kid}_{cycle_id}_deployed_closed.stl"
    stl_open = kdir / f"{kid}_{cycle_id}_open_shutters.stl"
    stl_fold = kdir / f"{kid}_{cycle_id}_folded.stl"
    export_watertight_stl(pkg["showcase_m"], stl_show, keep_largest_island=False, ground_z=True)
    export_watertight_stl(pkg["open_shutters_m"], stl_open, keep_largest_island=False, ground_z=True)
    export_watertight_stl(pkg["folded_m"], stl_fold, keep_largest_island=False, ground_z=True)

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
        z0_area = _z0_contact_area_mm2(p_stl)
        pa["z0_area_mm2"] = z0_area
        if z0_area < 25.0:
            extra_failures.append(f"Part {pname} Z0 contact {z0_area} mm^2 < 25 mm^2!")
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

    kin = pkg["kinematics"]
    if float(kin["max_fold_clash_mm3"]) > 1e-4:
        extra_failures.append(f"FOLD CLASH {kin['max_fold_clash_mm3']} mm^3 > 0!")
    if not kin["ext_pass"] or float(kin["max_ext_clash_mm3"]) > 1e-4:
        extra_failures.append(f"VERTICAL EXTRACTION DEADLOCK ({kin['max_ext_clash_mm3']} mm^3)!")
    if float(kin["shutter_clash_mm3"]) > 1e-4:
        extra_failures.append(f"SHUTTER CLASH {kin['shutter_clash_mm3']} mm^3 > 0!")
    if float(kin["knuckle_wall_mm"]) < 1.48:
        extra_failures.append(f"THIN HINGE KNUCKLE WALL {kin['knuckle_wall_mm']} mm < 1.48 mm!")
    if not shield_verified_any:
        extra_failures.append(f"Foundry Shield not verified (max faces={shield_faces_max})")
    if pkg["expected_balcony_z_mm"] and balc_base_mm is not None and balc_base_mm < 54.0:
        extra_failures.append(f"Balcony inscribed base {balc_base_mm:.1f} mm < 54.0 mm!")

    plate_fit = pack_single_plate_256(part_dims_list)
    if not plate_fit["fits_plate"]:
        extra_failures.append("Parts do NOT fit ONE single 256x256 P2S plate!")

    ip_rep = audit_terrain_ip_metadata(pkg["title"], description=f"FoldForge Expo {pkg['genre']} foldable terrain with hidden interior hinges")
    if not ip_rep["ip_clean"]:
        extra_failures.append(f"IP violations: {ip_rep['violations']}")

    all_parts_pass = all(a["terrain_pass"] for a in indiv_audits.values())
    overall_pass = bool(all_parts_pass and show_audit["terrain_pass"] and not extra_failures)

    render_info: Dict[str, Any] = {}
    if not no_render:
        p_hero = kdir / "01_hero_34.png"
        p_rear = kdir / "02_rear_interior.png"
        p_open = kdir / "03_open_shutters.png"
        p_fold = kdir / "04_folded_34.png"
        p_graz = kdir / "05_grazing_12deg.png"
        p_front = kdir / "06_front_ortho.png"
        hero_az = float(pkg.get("hero_azim_deg", -38.0))
        rear_az = float(pkg.get("rear_azim_deg", hero_az + 180.0))
        front_az = float(pkg.get("front_azim_deg", 0.0))
        with acquire_blender_gpu_lock():
            render_stl(stl_show, p_hero, preset="terrain_clay", width=960, height=960, samples=samples, azim_deg=hero_az, elev_deg=24.0)
            render_stl(stl_show, p_rear, preset="terrain_clay", width=896, height=896, samples=max(22, samples - 4), azim_deg=rear_az, elev_deg=26.0)
            render_stl(stl_open, p_open, preset="terrain_clay", width=896, height=896, samples=max(22, samples - 4), azim_deg=hero_az, elev_deg=26.0)
            render_stl(stl_fold, p_fold, preset="terrain_clay", width=896, height=896, samples=max(22, samples - 4), azim_deg=-38.0, elev_deg=22.0)
            render_stl(stl_show, p_graz, preset="terrain_clay", width=896, height=896, samples=max(22, samples - 4), azim_deg=hero_az - 30.0, elev_deg=12.0)
            render_stl(stl_show, p_front, preset="terrain_clay", width=960, height=960, samples=max(22, samples - 4), azim_deg=front_az, elev_deg=3.0)

        im_f = open_rgb(p_front)
        fw, fh = im_f.size
        im_mac = im_f.crop((int(fw * 0.22), int(fh * 0.14), int(fw * 0.78), int(fh * 0.70)))
        p_mac = kdir / "07_macro_damage.png"
        im_mac.save(p_mac)

        audit_sheet = kdir / f"{kid}_{cycle_id}_audit_3x2.jpg"
        compose_grid_sheet(
            [
                (f"1. HERO 3/4 (Shutters IN) — {kid}", open_rgb(p_hero)),
                ("2. INTERIOR / BACK 3/4 (Hidden Hinges & Deck)", open_rgb(p_rear)),
                ("3. SHUTTERS POPPED OUT (Open Sightlines)", open_rgb(p_open)),
                (f"4. FOLDED FLAT ({kin['folded_thickness_mm']}mm, 0.000mm3)", open_rgb(p_fold)),
                ("5. 12° GRAZING LIGHT (Surface & Seam Check)", open_rgb(p_graz)),
                ("6. 2.2x MACRO (Details, Relief & Battle Damage)", im_mac),
            ],
            audit_sheet,
            cols=3,
            tile_size=(540, 540),
            title=f"{kid}: {pkg['title']} — Expo FoldForge ({cycle_id.upper()}) | Hidden Hinges | Knuckle {kin['knuckle_wall_mm']}mm",
        )

        concept_p = _find_concept_image(kid)
        vs_concept = None
        if concept_p and concept_p.is_file():
            vs_concept = kdir / f"{kid}_{cycle_id}_vs_concept.jpg"
            compose_grid_sheet(
                [
                    (f"ORIGINAL CONCEPT ART — {kid}", open_rgb(concept_p)),
                    (f"3D CAD HERO ({cycle_id.upper()}) — {pkg['title']}", open_rgb(p_hero)),
                    (f"FOLDED TRAVEL STATE ({kin['folded_thickness_mm']}mm)", open_rgb(p_fold)),
                ],
                vs_concept,
                cols=3,
                tile_size=(560, 560),
                title=f"{kid} CONCEPT FIDELITY & FOLD CHECK — {cycle_id.upper()} | Base={balc_base_mm}mm | PLA={total_pla_g:.1f}g",
            )

        render_info = {
            "hero_34": str(p_hero),
            "rear": str(p_rear),
            "open_shutters": str(p_open),
            "folded": str(p_fold),
            "grazing": str(p_graz),
            "macro": str(p_mac),
            "audit_sheet": str(audit_sheet),
            "vs_concept": str(vs_concept) if vs_concept else None,
            "concept_image": str(concept_p) if concept_p else None,
        }

    print(
        f"[{kid} {cycle_id}] {'PASS' if overall_pass else 'FAIL'} ({build_s}s) | fold={kin['max_fold_clash_mm3']} | "
        f"ext={kin['max_ext_clash_mm3']} | sh={kin['shutter_clash_mm3']} | kn={kin['knuckle_wall_mm']}mm | "
        f"thick={kin['folded_thickness_mm']}mm | base={balc_base_mm}mm | 1plate={plate_fit['fits_plate']} | "
        f"pla={total_pla_g:.1f}g | shield={shield_faces_max}f"
    )
    for pname, pa in indiv_audits.items():
        if not pa["terrain_pass"] or pa["overhang_pct_gt52"] > 2.8:
            print(f"   PART {pname:28s}: pass={pa['terrain_pass']} ov52={pa['overhang_pct_gt52']}% z0={pa['z0_area_mm2']} dims={pa['dims_mm']} fails={pa['failures']}")
    if extra_failures:
        print(f"   EXTRA FAILURES: {extra_failures}")

    rep = {
        "kit_id": kid,
        "slug": pkg["slug"],
        "title": pkg["title"],
        "genre": pkg["genre"],
        "color": pkg["color"],
        "cycle": cycle_id,
        "build_s": build_s,
        "pass": overall_pass,
        "total_pla_g": round(total_pla_g, 1),
        "balcony_base_mm": balc_base_mm,
        "shield_verified": shield_verified_any,
        "shield_faces_max": shield_faces_max,
        "plate_fit": plate_fit,
        "kinematics": kin,
        "individual_stls": indiv_paths,
        "individual_audits": {
            k: {
                "pass": v["terrain_pass"],
                "ov52": v["overhang_pct_gt52"],
                "z0_area_mm2": v["z0_area_mm2"],
                "dims_mm": v["dims_mm"],
                "pla_g": v["est_terrain_pla_g"],
                "islands": v["qa"]["islands"],
                "failures": v["failures"],
            }
            for k, v in indiv_audits.items()
        },
        "pip_keys": list(pkg["pip_keys"]),
        "floor_keys": list(pkg["floor_keys"]),
        "shutter_keys": list(pkg["shutter_keys"]),
        "extra_failures": extra_failures,
        "render": render_info,
        "showcase_stl": str(stl_show),
        "folded_stl": str(stl_fold),
    }
    (kdir / f"{kid}_{cycle_id}_summary.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")

    # Append compact telemetry row to per-kit convergence ledger
    ledger_p = OUT_ROOT / pkg["slug"] / f"{kid}_convergence_ledger.jsonl"
    with ledger_p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "kit_id": kid, "cycle": cycle_id, "pass": overall_pass,
            "fold_clash": kin["max_fold_clash_mm3"], "ext_clash": kin["max_ext_clash_mm3"],
            "shutter_clash": kin["shutter_clash_mm3"], "folded_thick": kin["folded_thickness_mm"],
            "knuckle_mm": kin["knuckle_wall_mm"], "balcony_base": balc_base_mm,
            "pla_g": round(total_pla_g, 1), "extra_failures": extra_failures,
            "audit_sheet": render_info.get("audit_sheet"), "vs_concept": render_info.get("vs_concept"),
        }) + "\n")
    return rep


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit", default="ALL", help="E01..E12 comma-separated or ALL")
    ap.add_argument("--cycle", default="c1", help="Cycle id: c1..c10")
    ap.add_argument("--samples", type=int, default=26)
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args(argv)

    kids = list(KIT_MODULES.keys()) if args.kit.upper() == "ALL" else [k.strip().upper() for k in args.kit.split(",")]
    all_reps = []
    for k in kids:
        try:
            all_reps.append(run_one_kit(k, cycle_id=args.cycle, samples=args.samples, no_render=args.no_render))
        except Exception as exc:
            import traceback
            traceback.print_exc()
            all_reps.append({"kit_id": k, "cycle": args.cycle, "pass": False, "error": str(exc)})
    n_pass = sum(1 for r in all_reps if r.get("pass"))
    print(f"\n=== EXPO-12 {args.cycle.upper()} SUMMARY: {n_pass}/{len(all_reps)} PASS ===")
    return 0 if n_pass == len(all_reps) else 2


if __name__ == "__main__":
    raise SystemExit(main())
