#!/usr/bin/env python3
"""
FoldForge v3 HQ — Strict Slicer-Truth QA & Build Runner (`run_v3_hq.py`)
========================================================================
Runs any of the 4 HQ rebuilt kits (`E03`, `V2_02`, `E09`, `E12`) through ALL hard gates:
  1. 0.0000 mm^3 fold / vertical-deck-extraction / shutter clash (incl. multi-unit folding!)
  2. TRUE WIDE-BRIDGE BAN: 0 unsupported horizontal spans (`depth >= 2.4 mm`, `span > 16.0 mm`, `Z > 1.5 mm`)
  3. TRUE FLAT-PACK BAN: Every loose non-hinged part `height_mm <= 22.0 mm` (NO bulky 57mm solid blocks!)
  4. Support-free (`ov52 <= 3.5%` walls/decks, `<= 0.5%` shutters), watertight `0/0/0`, `knuckle_wall >= 1.48 mm`
  5. Elevated deck `base >= 54.0 mm`, `1-Plate P2S` (`<= 256x256 mm`), upright `COSPLAY / DAD 3D` shield
  6. Renders `*_slicer_truth_2x2.jpg` (Flat-Shaded Bambu Slicer View + 3x Macro + Red Bridge Heatmap + Flat-Pack!)
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import manifold3d as mf
import numpy as np
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
EXPO12_DIR = SCRIPT_DIR.parent / "grimdark_expo_foldforge_12"
V2_DIR = SCRIPT_DIR.parent / "grimdark_foldforge_v2"
for _d in (SCRIPT_DIR, EXPO12_DIR, V2_DIR):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import cosplaydad  # noqa: F401
from cosplaydad.cad.geom_utils import batch_union
from cosplaydad.cad.parts.terrain_forge import clamp_z0_flat
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.terrain_compiler import verify_underside_foundry_shield

from expo_12_common import pack_single_plate_256
from hq_masonry_and_damage import audit_wide_bridges_mm
from render_slicer_truth import render_slicer_truth_sheet

OUT_ROOT = find_drive_root() / "Grim Dark" / "16_Cycle7_FoldForge_v3_HQ_4Hero_Rebuild"
OUT_ROOT.mkdir(parents=True, exist_ok=True)

KIT_MODULES = {
    "E03": "kit_e03_hq_reliquary_gatehouse",
    "V2_02": "kit_v2_02_hq_cathedral_transept",
    "E09": "kit_e09_hq_siege_gatehouse",
    "E12": "kit_e12_hq_shrine_obelisk_cloister",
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


def _compose_flatpack_manifold(folded_units: List[mf.Manifold], loose_parts: List[mf.Manifold]) -> mf.Manifold:
    """Lay EVERY folded unit & loose flat part side-by-side cleanly on Z=0 for honest Panel 4 proof!"""
    placed: List[mf.Manifold] = []
    cur_x = 0.0
    for m in list(folded_units) + list(loose_parts):
        m0 = clamp_z0_flat(m)
        bb = m0.bounding_box()
        dx = float(bb[3] - bb[0])
        cy = 0.5 * float(bb[1] + bb[4])
        placed.append(m0.translate([cur_x - float(bb[0]), -cy, 0.0]))
        cur_x += dx + 10.0
    return batch_union(placed) if placed else mf.Manifold()


def run_kit(kit_id: str, cycle_id: str = "r1", samples: int = 24) -> Dict[str, Any]:
    kid = kit_id.upper().strip()
    mod = importlib.import_module(KIT_MODULES[kid])
    importlib.reload(mod)

    t0 = time.perf_counter()
    pkg = mod.build_hq_kit(cycle_id=cycle_id)
    build_s = round(time.perf_counter() - t0, 2)

    slug = pkg["slug"]
    title = pkg["title"]
    cdir = OUT_ROOT / slug / cycle_id
    pdir = cdir / "parts"
    pdir.mkdir(parents=True, exist_ok=True)

    indiv: Dict[str, mf.Manifold] = pkg["indiv_parts"]
    pip_keys = set(pkg["pip_keys"])
    floor_keys = set(pkg["floor_keys"])
    shutter_keys = set(pkg.get("shutter_keys", ()))
    loose_flat_keys = [k for k in indiv.keys() if k not in pip_keys]

    deployed_stl = cdir / f"{kid}_{cycle_id}_deployed.stl"
    flatpack_stl = cdir / f"{kid}_{cycle_id}_flatpack_all.stl"
    export_watertight_stl(pkg["showcase_m"], deployed_stl, keep_largest_island=False, ground_z=True)

    folded_units = list(pkg.get("folded_units") or [pkg["folded_m"]])
    loose_ms = [indiv[k] for k in loose_flat_keys]
    export_watertight_stl(_compose_flatpack_manifold(folded_units, loose_ms), flatpack_stl, keep_largest_island=False, ground_z=True)

    indiv_paths: Dict[str, str] = {}
    indiv_audits: Dict[str, Any] = {}
    wide_bridges: Dict[str, Any] = {}
    loose_heights: Dict[str, float] = {}
    part_dims_list = []
    total_pla = 0.0
    shield_ok = False
    shield_faces_max = 0
    failures: List[str] = []

    for nm, m in indiv.items():
        sp = pdir / f"{nm}.stl"
        is_pip = nm in pip_keys
        is_floor = nm in floor_keys
        is_shutter = nm in shutter_keys
        export_watertight_stl(m, sp, keep_largest_island=(not is_pip), ground_z=True)
        indiv_paths[nm] = str(sp)

        pa = audit_terrain_stl(
            sp,
            TerrainAuditSpec(
                archetype=f"{slug}_{nm}",
                bed="standard",
                allow_multi_body=is_pip,
                support_free_required=True,
                max_overhang_gt52_pct=3.5,
            ),
        )
        z0_area = _z0_contact_area_mm2(sp)
        pa["z0_area_mm2"] = z0_area
        if z0_area < 25.0:
            failures.append(f"{nm}: Z0 contact {z0_area}mm2 < 25mm2")
        if not pa["terrain_pass"]:
            failures.extend([f"{nm}: {f}" for f in pa.get("failures", ["terrain_pass=False"])])
        if is_floor:
            sbr = _solid_flat_bottom_ratio(sp)
            pa["solid_bottom_ratio"] = sbr
            if sbr < 0.62:
                failures.append(f"{nm}: non-solid bottom ratio={sbr:.2f} < 0.62")
        if is_shutter and float(pa["overhang_pct_gt52"]) > 0.5:
            failures.append(f"{nm}: shutter ov52 {pa['overhang_pct_gt52']}% > 0.5%")

        sh = verify_underside_foundry_shield(sp)
        if sh["verified"]:
            shield_ok = True
            shield_faces_max = max(shield_faces_max, int(sh["carved_faces"]))

        # NEW GATE A: ZERO wide unsupported horizontal bridges (`depth >= 2.4 mm`, `span > 16.0 mm`)!
        wb = audit_wide_bridges_mm(sp, min_depth_mm=2.4, min_span_mm=16.0)
        wide_bridges[nm] = wb
        if wb:
            worst = wb[0]
            failures.append(
                f"{nm}: WIDE BRIDGE {worst['span_mm']}x{worst['depth_mm']}mm (area={worst['area_mm2']}mm2 @ Z={worst['z_mm']}mm) > 16mm!"
            )

        # NEW GATE B: TRUE FLAT-PACK BAN on ALL non-hinged loose parts (`height <= 22.0 mm`)!
        dx, dy, dz = [float(x) for x in pa["dims_mm"]]
        if nm in loose_flat_keys:
            loose_heights[nm] = round(dz, 2)
            if dz > 22.0:
                failures.append(f"{nm}: BULKY NON-FOLDING PART height={dz:.1f}mm > 22.0mm!")

        total_pla += float(pa["est_terrain_pla_g"])
        part_dims_list.append((nm, dx, dy, dz))
        indiv_audits[nm] = pa

    # Elevated deck inscribed base check
    show_audit = audit_terrain_stl(
        deployed_stl,
        TerrainAuditSpec(
            archetype=slug,
            bed="large",
            allow_multi_body=True,
            support_free_required=False,
            max_overhang_gt52_pct=20.0,
            expected_balcony_z_mm=pkg["expected_balcony_z_mm"],
            min_balcony_base_mm=54.0,
        ),
    )
    balc_fit = show_audit.get("balcony_fit") or {}
    balc_base = float(balc_fit.get("max_inscribed_base_mm", 0.0))
    if balc_base < 54.0:
        failures.append(f"balcony_base {balc_base:.1f}mm < 54.0mm")
    if not shield_ok:
        failures.append("COSPLAY / DAD 3D upright shield not verified on deck underside")

    # Kinematics & 1-Plate P2S fit
    kin = pkg["kinematics"]
    if float(kin["max_fold_clash_mm3"]) > 0.0001:
        failures.append(f"fold_clash={kin['max_fold_clash_mm3']}mm3 > 0")
    if float(kin["max_ext_clash_mm3"]) > 0.0001:
        failures.append(f"ext_clash={kin['max_ext_clash_mm3']}mm3 > 0")
    if float(kin["shutter_clash_mm3"]) > 0.0001:
        failures.append(f"shutter_clash={kin['shutter_clash_mm3']}mm3 > 0")
    if float(kin["knuckle_wall_mm"]) < 1.48:
        failures.append(f"knuckle_wall={kin['knuckle_wall_mm']}mm < 1.48mm")

    pfit = pack_single_plate_256(part_dims_list, bed_min=5.0, bed_max=251.0, gap=4.5)
    if not pfit["fits_plate"]:
        failures.append(f"1-Plate P2S fit FAILED (span={pfit['bed_span_mm']})")

    qa_pass = len(failures) == 0
    tot_wb = sum(len(v) for v in wide_bridges.values())
    max_lh = max(loose_heights.values(), default=0.0)
    banner = (
        f"{'QA_PASS' if qa_pass else 'QA_FAIL'} | bridges={tot_wb} | looseH<={max_lh:.1f}mm "
        f"| clash={kin['max_fold_clash_mm3']:.1f}mm3 | base={balc_base:.1f}mm | PLA={total_pla:.1f}g"
    )
    st_sheet = render_slicer_truth_sheet(
        kit_id=kid,
        title=title,
        cycle_id=cycle_id,
        deployed_stl=deployed_stl,
        flatpack_stl=flatpack_stl,
        out_dir=cdir,
        hero_azim_deg=float(pkg.get("hero_azim_deg", 38.0)),
        macro_azim_deg=float(pkg.get("macro_azim_deg", 16.0)),
        heatmap_azim_deg=float(pkg.get("heatmap_azim_deg", 14.0)),
        macro_target=pkg.get("macro_target"),
        qa_banner=banner,
        samples=samples,
    )

    summary = {
        "kit_id": kid,
        "slug": slug,
        "title": title,
        "cycle": cycle_id,
        "color": pkg["color"],
        "build_s": build_s,
        "pass": qa_pass,
        "failures": failures,
        "total_pla_g": round(total_pla, 1),
        "balcony_base_mm": round(balc_base, 1),
        "shield_verified": shield_ok,
        "shield_faces_max": shield_faces_max,
        "wide_bridges_count": tot_wb,
        "wide_bridges": wide_bridges,
        "max_loose_height_mm": round(max_lh, 2),
        "loose_heights_mm": loose_heights,
        "kinematics": kin,
        "plate_fit": pfit,
        "individual_stls": indiv_paths,
        "individual_audits": indiv_audits,
        "pip_keys": list(pip_keys),
        "floor_keys": list(floor_keys),
        "shutter_keys": list(shutter_keys),
        "deployed_stl": str(deployed_stl),
        "flatpack_stl": str(flatpack_stl),
        "slicer_truth_sheet": str(st_sheet),
    }
    (cdir / f"{kid}_{cycle_id}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(
        f"[{kid} {cycle_id}] {'PASS' if qa_pass else 'FAIL'} ({build_s}s) | bridges={tot_wb} "
        f"| looseH<={max_lh:.1f}mm | fold={kin['max_fold_clash_mm3']} | ext={kin['max_ext_clash_mm3']} "
        f"| sh={kin['shutter_clash_mm3']} | kn={kin['knuckle_wall_mm']:.2f}mm | base={balc_base:.1f}mm "
        f"| 1pl={pfit['fits_plate']} | pla={total_pla:.1f}g | sheet={st_sheet.name}"
    )
    for f in failures:
        print("   FAIL:", f)
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit", required=True, choices=list(KIT_MODULES.keys()))
    ap.add_argument("--cycle", default="r1")
    ap.add_argument("--samples", type=int, default=24)
    args = ap.parse_args()
    s = run_kit(args.kit, args.cycle, args.samples)
    return 0 if s["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
