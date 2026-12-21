#!/usr/bin/env python3
"""
AutoLab V5 Round 14 Master Runner (`run_v5_r14.py`)
===================================================
Executes the complete V5 Hybrid Museum Pipeline across all 3 arcane props:
  1. Builds V5 `manifold3d` base CAD (`build_props_v5.py`).
  2. Runs headless Blender 5.2 **Selective Hybrid Sculpt & Bevel Finisher** (`v5_sculpt_finish.py`):
       - `P1` roots: `0.72 mm` voxel + 3-layer Voronoi fractured bog-oak bark micro-sculpt (`<= 270k` tris, `open=0`)
       - `P1/P2/P3` crystals: exact `0.26-0.32 mm` physical diamond edge chamfers + `0.54x` glowing inner prism cores
       - `P1/P2/P3` Body STLs: clean `bmesh` watertight verification (`open=0, isl=1`)
  3. Runs strict `audit_prop_stl` QA + CV Silhouette Diff.
  4. Runs GPU-locked (`%TEMP%\cd3d_blender_gpu.lock`) 44-sample Cycles/OPTIX V5 Caustic Lighting
     render batch (layered glowing inner core + Pixar Shadow-Ray bounce glow + Zero-Blind-Spot plates!).
  5. Composes `V5_R14_InspectionBoard.png` + 3 Blind Shuffled A/B sheets vs R13 Champions!
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from botanical_render import render_botanical_batch
from build_props import BUILDERS
from build_props_v5 import BUILDERS_V5
from cosplaydad.cad.parts.arcane_botanical import batch_union
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept, export_manifold_stl
from cosplaydad.labs.autolab.mesh_io import _write_binary_stl
from judge_and_gallery import make_blind_ab
from v5_sculpt_finish import run_v5_sculpt_batch


def _write_raw_manifold(m: mf.Manifold, path: Path, keep_largest: bool = False) -> None:
    if keep_largest:
        parts = m.decompose()
        if len(parts) > 1:
            m = max(parts, key=lambda x: x.volume())
    mesh = m.to_mesh()
    _write_binary_stl(np.asarray(mesh.vert_properties[:, :3], dtype=np.float64), np.asarray(mesh.tri_verts, dtype=np.int64), path)


def _stl_to_manifold(path: Path) -> mf.Manifold:
    tm = trimesh.load_mesh(str(path), force="mesh", process=True)
    return mf.Manifold(mf.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32),
    ))


def main() -> None:
    round_tag = "V5_R14"
    champs = {"P1_StaffHead": "R13", "P2_ElvenLantern": "R13", "P3_AstralScepter": "R13"}

    suite_dir = find_drive_root() / "06_Parametric_Suites" / "17_AutoLab_V4_Arcane_Botanical"
    concept_dir = suite_dir / "concepts"
    round_dir = suite_dir / "rounds" / round_tag
    round_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Build raw V5 base CAD & prepare Blender V5 micro-sculpt/bevel batch
    sculpt_jobs = []
    built_meta = {}
    t_all = time.time()

    for aid, rspec in BUILDERS_V5.items():
        print(f"\n=== [{aid} | {round_tag}] Building V5 Hybrid Museum Base CAD... ===", flush=True)
        t0 = time.time()
        primary_m, accent_m, crys_m, diff_m = rspec["fn"]()

        combined_body_m = batch_union([primary_m, accent_m]) if accent_m is not None else primary_m
        full_m = batch_union([combined_body_m, crys_m])
        bb = full_m.bounding_box()
        cx, cy, dz = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4]), -bb[2]

        primary_m = primary_m.translate([-cx, -cy, dz])
        if accent_m is not None:
            accent_m = accent_m.translate([-cx, -cy, dz])
        combined_body_m = combined_body_m.translate([-cx, -cy, dz])
        crys_m = crys_m.translate([-cx, -cy, dz])
        diff_m = diff_m.translate([-cx, -cy, dz])
        full_m = full_m.translate([-cx, -cy, dz])

        prefix = round_dir / f"{aid}_{round_tag}"
        body_stl = prefix.with_name(f"{prefix.name}_Body.stl")
        crys_raw_stl = prefix.with_name(f"{prefix.name}_CrystalRaw.stl")
        crys_stl = prefix.with_name(f"{prefix.name}_Crystal.stl")
        core_stl = prefix.with_name(f"{prefix.name}_InnerCore.stl")
        diff_stl = prefix.with_name(f"{prefix.name}_Diffuser_1p64mm.stl")
        full_stl = prefix.with_name(f"{prefix.name}_FullCV.stl")
        prim_stl = prefix.with_name(f"{prefix.name}_PrimaryLayer.stl")
        accent_stl = prefix.with_name(f"{prefix.name}_AccentLayer.stl") if accent_m is not None else None

        # Export raw crystals & schedule exact physical `0.26-0.32 mm` diamond edge bevel + `0.54x` glowing core!
        _write_raw_manifold(crys_m, crys_raw_stl, keep_largest=True)
        sculpt_jobs.append({
            "mode": "jewel_crystal",
            "in_stl": str(crys_raw_stl),
            "out_stl": str(crys_stl),
            "core_stl": str(core_stl),
            "bevel_mm": float(rspec["bevel_crystal_mm"]),
            "core_scale": 0.54,
        })

        # Export watertight 1.64mm diffuser cleanly
        export_manifold_stl(diff_m, diff_stl, keep_largest_island=True, max_tris=60_000, ground_z=True)

        if rspec.get("sculpt_wood"):
            # Export organic root base -> Blender 5.2 fractured bog-oak bark micro-sculpt (ferrule stays 100% untouched!)
            prim_raw_stl = prefix.with_name(f"{prefix.name}_PrimaryRaw.stl")
            _write_raw_manifold(primary_m, prim_raw_stl, keep_largest=True)
            _write_raw_manifold(accent_m, accent_stl, keep_largest=False)  # type: ignore[arg-type]
            sculpt_jobs.append({
                "mode": "bogwood_bark",
                "in_stl": str(prim_raw_stl),
                "out_stl": str(prim_stl),
                "z_protect_min": 68.0,
                "bark_amp_mm": 2.45,
                "voxel_size": 0.72,
                "target_tris": 245_000,
            })
        else:
            if accent_m is not None:
                _write_raw_manifold(primary_m, prim_stl, keep_largest=False)
                _write_raw_manifold(accent_m, accent_stl, keep_largest=False)  # type: ignore[arg-type]
            _write_raw_manifold(combined_body_m, body_stl, keep_largest=True)
            sculpt_jobs.append({
                "mode": "watertight_metal",
                "in_stl": str(body_stl),
                "out_stl": str(body_stl),
                "keep_largest": True,
            })

        _write_raw_manifold(full_m, full_stl, keep_largest=True)
        built_meta[aid] = {
            "t0": t0, "prefix": prefix, "body_stl": body_stl, "crys_stl": crys_stl, "core_stl": core_stl,
            "diff_stl": diff_stl, "full_stl": full_stl, "prim_stl": prim_stl, "accent_stl": accent_stl,
            "accent_m": accent_m, "crys_m": crys_m, "sculpt_wood": bool(rspec.get("sculpt_wood")),
            "crys_raw_stl": crys_raw_stl,
        }
        print(f"  Base CAD ready in {time.time() - t0:.1f}s", flush=True)

    # Step 2: Execute Blender 5.2 CPU Selective Micro-Sculpt, Crystal Edge Bevel, & Watertight Cleanup Batch!
    print("\n=== Launching Headless Blender 5.2 V5 Micro-Sculpt & Diamond Bevel Batch (CPU) ===", flush=True)
    t_sc = time.time()
    run_v5_sculpt_batch(sculpt_jobs)
    print(f"=== Blender V5 Sculpt/Bevel complete in {time.time() - t_sc:.1f}s ===", flush=True)

    # Step 3: Union sculpted P1 bog-oak roots with crisp Celtic bronze ferrule into single printable Body STL,
    #         run full QA + CV Silhouette Diff, and assemble render batch!
    render_jobs = []
    report = {}
    for aid, rspec in BUILDERS_V5.items():
        base_spec = BUILDERS[aid]
        bm = built_meta[aid]
        prefix = bm["prefix"]
        body_stl = bm["body_stl"]
        crys_stl = bm["crys_stl"]
        core_stl = bm["core_stl"]
        diff_stl = bm["diff_stl"]
        full_stl = bm["full_stl"]
        prim_stl = bm["prim_stl"]
        accent_stl = bm["accent_stl"]
        bm["crys_raw_stl"].unlink(missing_ok=True)

        if bm["sculpt_wood"]:
            # Union Blender-sculpted bog-oak roots cleanly with crisp Celtic bronze ferrule -> 1 watertight printable STL!
            roots_sc = _stl_to_manifold(prim_stl)
            comb_sc = batch_union([roots_sc, bm["accent_m"]])
            _write_raw_manifold(comb_sc, body_stl, keep_largest=True)
            # Clean any float32 edge slivers on unioned body STL
            run_v5_sculpt_batch([{"mode": "watertight_metal", "in_stl": str(body_stl), "out_stl": str(body_stl), "keep_largest": True}])
            # Refresh FullCV STL with sculpted roots + beveled crystal
            full_sc = batch_union([comb_sc, bm["crys_m"]])
            _write_raw_manifold(full_sc, full_stl, keep_largest=True)
            prefix.with_name(f"{prefix.name}_PrimaryRaw.stl").unlink(missing_ok=True)

        qa_body = audit_prop_stl(body_stl, height_range_mm=(250.0, 420.0), max_width_mm=280.0, min_depth_mm=16.0)
        qa_crys = audit_prop_stl(crys_stl, height_range_mm=(30.0, 260.0), max_width_mm=120.0, min_depth_mm=12.0)
        qa_diff = audit_prop_stl(diff_stl, height_range_mm=(20.0, 260.0), max_width_mm=120.0, min_depth_mm=10.0)

        concept_img = concept_dir / f"{aid}_Concept.jpg"
        diff_img = prefix.with_name(f"{prefix.name}_CVDiff.png")
        cv = compare_stl_to_concept(stl_path=full_stl, concept_img_path=concept_img, out_diff_img=diff_img)
        dt_s = round(time.time() - bm["t0"], 1)
        print(
            f"  [{aid} | {round_tag}] QA | BodyQA={qa_body['qa_pass']} (tris={qa_body['triangles']}, isl={qa_body['islands']}, "
            f"open={qa_body['open_edges']}, dims={[round(x,1) for x in qa_body['dims_mm']]}) | Diff1.64QA={qa_diff['qa_pass']} "
            f"| Sil-IoU={cv.get('silhouette_iou'):.1f}% | Outer-IoU={cv.get('outer_envelope_iou'):.1f}% "
            f"| Void={cv.get('void_match_score'):.1f}% | Chamfer={cv.get('chamfer_dist_pct'):.2f}%",
            flush=True,
        )
        report[aid] = {
            "round": round_tag, "build_s": dt_s,
            "body_stl": str(body_stl), "crystal_stl": str(crys_stl), "inner_core_stl": str(core_stl),
            "diffuser_stl": str(diff_stl), "full_stl": str(full_stl),
            "diff_img": str(diff_img), "concept_img": str(concept_img),
            "qa_body": qa_body, "qa_crystal": qa_crys, "qa_diffuser": qa_diff, "cv": cv,
        }
        render_body_stl = prim_stl if accent_stl is not None else body_stl
        render_jobs.append({
            "body_stl": str(render_body_stl),
            "collar_stl": str(accent_stl) if accent_stl else None,
            "collar_material": rspec["collar_material"],
            "crystal_stl": str(crys_stl),
            "inner_core_stl": str(core_stl),
            "out_prefix": str(prefix),
            "hero_material": rspec["hero_material"],
            "crystal_material": rspec["crystal_material"],
            "hero_az": rspec["hero_az"],
            "led_mult": rspec["led_mult"],
            "macro_z_lo": base_spec["macro_z_lo"],
            "macro_z_hi": base_spec["macro_z_hi"],
            "macro_az": base_spec["macro_az"],
            "macro_el": base_spec["macro_el"],
            "split_angle_deg": rspec["split_angle_deg"],
            "render_standalone": True,
            "render_clay4": True,
            "concept_img": str(concept_img),
        })

    # Step 4: GPU-Locked Cycles/OPTIX V5 Caustic Lighting Render Batch!
    print("\n=== Launching GPU-locked Blender Cycles/OPTIX V5_R14 batch (44 samples, Caustic Bounce + Layered Gem Cores!) ===", flush=True)
    t_r0 = time.time()
    render_botanical_batch(render_jobs, samples=44)
    print(f"=== Render batch complete in {time.time() - t_r0:.1f}s (Total V5 pipeline: {time.time() - t_all:.1f}s) ===", flush=True)
    (round_dir / f"metrics_{round_tag}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Step 5: Master Inspection Board + Blind A/B Sheets vs R13 Champions!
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
    for i, aid in enumerate(BUILDERS_V5.keys()):
        y0 = 10 + i * 535
        d.text((14, y0), f"{aid} — {round_tag}  (Concept | Audit3P: Hero/Clay/Macro | 4-View Clay | CV Mass Diff)", fill=(246, 222, 150), font=f)
        sheet.paste(fit(Image.open(concept_dir / f"{aid}_Concept.jpg"), 360, 495), (12, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_{round_tag}_Audit3P.png"), 980, 495), (382, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_{round_tag}_Clay4View.png"), 420, 495), (1372, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_{round_tag}_CVDiff.png"), 390, 495), (1802, y0 + 26))
    board_p = round_dir / f"{round_tag}_InspectionBoard.png"
    sheet.save(board_p, quality=92)
    print("V5_R14 BOARD:", board_p)

    for idx, (aid, ch) in enumerate(champs.items()):
        ab = make_blind_ab(aid, ch, round_tag, seed=5140 + idx * 83)
        print("BLIND_AB", aid, f"{ch}_vs_{round_tag}", ab["sheet"], ab["key"])


if __name__ == "__main__":
    main()
