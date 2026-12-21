#!/usr/bin/env python3
"""Run AutoLab V4 Botanical Round 8 (True SDF Roots + Dual-Mat Ferrule + Curved Ogee Dome + Inner Bounce)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Dict, List

from PIL import Image, ImageDraw, ImageFont

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from cosplaydad.cad.parts.arcane_botanical import batch_union
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept, export_manifold_stl

from botanical_render import render_botanical_batch
from build_props import BUILDERS
from build_props_r8 import BUILDERS_R8
from judge_and_gallery import make_blind_ab


def main() -> None:
    round_tag = "R8"
    champs = {"P1_StaffHead": "R7", "P2_ElvenLantern": "R5", "P3_AstralScepter": "R4"}
    hero_az_map = {"P1_StaffHead": -12.0, "P2_ElvenLantern": -2.0, "P3_AstralScepter": -4.0}
    suite_dir = find_drive_root() / "06_Parametric_Suites" / "17_AutoLab_V4_Arcane_Botanical"
    round_dir = suite_dir / "rounds" / round_tag
    round_dir.mkdir(parents=True, exist_ok=True)
    concept_dir = suite_dir / "concepts"

    report: Dict[str, object] = {}
    render_jobs: List[Dict[str, object]] = []

    for aid, fn in BUILDERS_R8.items():
        spec = BUILDERS[aid]
        t0 = time.time()
        print(f"\n=== [{aid} | {round_tag}] Building CAD... ===")
        primary_m, collar_m, crys_m, diff_m = fn()
        combined_body_m = batch_union([primary_m, collar_m]) if collar_m is not None else primary_m
        full_m = batch_union([combined_body_m, crys_m])
        bb = full_m.bounding_box()
        cx, cy, dz = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4]), -bb[2]

        primary_m = primary_m.translate([-cx, -cy, dz])
        if collar_m is not None:
            collar_m = collar_m.translate([-cx, -cy, dz])
        combined_body_m = combined_body_m.translate([-cx, -cy, dz])
        crys_m = crys_m.translate([-cx, -cy, dz])
        diff_m = diff_m.translate([-cx, -cy, dz])
        full_m = full_m.translate([-cx, -cy, dz])

        prefix = round_dir / f"{aid}_{round_tag}"
        body_stl = prefix.with_name(f"{prefix.name}_Body.stl")
        crys_stl = prefix.with_name(f"{prefix.name}_Crystal.stl")
        diff_stl = prefix.with_name(f"{prefix.name}_Diffuser_1p64mm.stl")
        full_stl = prefix.with_name(f"{prefix.name}_FullCV.stl")
        render_body_stl = body_stl
        collar_stl = None

        export_manifold_stl(combined_body_m, body_stl, keep_largest_island=True, max_tris=340_000, ground_z=False)
        if collar_m is not None:
            roots_stl = prefix.with_name(f"{prefix.name}_RootsOnly.stl")
            collar_stl = prefix.with_name(f"{prefix.name}_CollarBronze.stl")
            export_manifold_stl(primary_m, roots_stl, keep_largest_island=True, max_tris=240_000, ground_z=False)
            export_manifold_stl(collar_m, collar_stl, keep_largest_island=True, max_tris=100_000, ground_z=False)
            render_body_stl = roots_stl
        export_manifold_stl(crys_m, crys_stl, keep_largest_island=True, max_tris=40_000, ground_z=False)
        export_manifold_stl(diff_m, diff_stl, keep_largest_island=True, max_tris=60_000, ground_z=False)
        export_manifold_stl(full_m, full_stl, keep_largest_island=True, max_tris=345_000, ground_z=False)

        qa_body = audit_prop_stl(body_stl, height_range_mm=(250.0, 420.0), max_width_mm=280.0, min_depth_mm=16.0)
        qa_crys = audit_prop_stl(crys_stl, height_range_mm=(30.0, 260.0), max_width_mm=120.0, min_depth_mm=12.0)
        qa_diff = audit_prop_stl(diff_stl, height_range_mm=(20.0, 260.0), max_width_mm=120.0, min_depth_mm=10.0)

        concept_img = concept_dir / f"{aid}_Concept.jpg"
        diff_img = prefix.with_name(f"{prefix.name}_CVDiff.png")
        cv = compare_stl_to_concept(stl_path=full_stl, concept_img_path=concept_img, out_diff_img=diff_img)
        dt_s = round(time.time() - t0, 1)
        print(
            f"  CAD {dt_s}s | BodyQA={qa_body['qa_pass']} (tris={qa_body['triangles']}, isl={qa_body['islands']}, "
            f"open={qa_body['open_edges']}, dims={qa_body['dims_mm']}) | Diff1.64QA={qa_diff['qa_pass']} "
            f"| Sil-IoU={cv.get('silhouette_iou'):.1f}% | Outer-IoU={cv.get('outer_envelope_iou'):.1f}% "
            f"| Void={cv.get('void_match_score'):.1f}% | Chamfer={cv.get('chamfer_dist_pct'):.2f}%"
        )
        report[aid] = {
            "round": round_tag, "build_s": dt_s,
            "body_stl": str(body_stl), "crystal_stl": str(crys_stl),
            "diffuser_stl": str(diff_stl), "full_stl": str(full_stl),
            "diff_img": str(diff_img), "concept_img": str(concept_img),
            "qa_body": qa_body, "qa_crystal": qa_crys, "qa_diffuser": qa_diff, "cv": cv,
        }
        render_jobs.append({
            "body_stl": str(render_body_stl),
            "collar_stl": str(collar_stl) if collar_stl else None,
            "crystal_stl": str(crys_stl),
            "out_prefix": str(prefix),
            "hero_material": spec["hero_material"], "crystal_material": spec["crystal_material"],
            "hero_az": hero_az_map[aid],
            "macro_z_lo": spec["macro_z_lo"], "macro_z_hi": spec["macro_z_hi"],
            "macro_az": spec["macro_az"], "macro_el": spec["macro_el"],
            "split_angle_deg": 48.0 if aid == "P1_StaffHead" else spec["split_angle_deg"],
            "render_standalone": True, "render_clay4": True, "concept_img": str(concept_img),
        })

    print("\n=== Launching GPU-locked Blender Cycles/OPTIX R8 batch (44 samples, SDF + Dual-Mat + Bounce!) ===")
    t_r0 = time.time()
    render_botanical_batch(render_jobs, samples=44)
    print(f"=== Render batch complete in {time.time() - t_r0:.1f}s ===")
    (round_dir / f"metrics_{round_tag}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    def fit(im, w, h, bg=(14, 17, 23)):
        im = im.convert("RGB")
        sc = min(w / im.width, h / im.height)
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        t = Image.new("RGB", (w, h), bg)
        t.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), ((w - nw) // 2, (h - nh) // 2))
        return t

    sheet = Image.new("RGB", (2200, 1620), (12, 15, 21))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 18)
    except Exception:
        f = ImageFont.load_default()
    for i, aid in enumerate(BUILDERS_R8.keys()):
        y0 = 10 + i * 535
        d.text((14, y0), f"{aid} — R8  (Concept | Audit3P: Hero/Clay/Macro | 4-View Clay | CV Mass Diff)", fill=(246, 222, 150), font=f)
        sheet.paste(fit(Image.open(concept_dir / f"{aid}_Concept.jpg"), 360, 495), (12, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_R8_Audit3P.png"), 980, 495), (382, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_R8_Clay4View.png"), 420, 495), (1372, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_R8_CVDiff.png"), 390, 495), (1802, y0 + 26))
    board_p = round_dir / "R8_InspectionBoard.png"
    sheet.save(board_p, quality=92)
    print("R8 BOARD:", board_p)

    for idx, (aid, ch) in enumerate(champs.items()):
        ab = make_blind_ab(aid, ch, "R8", seed=808 + idx * 47)
        print("BLIND_AB", aid, f"{ch}_vs_R8", ab["sheet"], ab["key"])


if __name__ == "__main__":
    main()
