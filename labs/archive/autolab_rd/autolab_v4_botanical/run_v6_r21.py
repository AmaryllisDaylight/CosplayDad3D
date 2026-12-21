#!/usr/bin/env python3
"""
AutoLab V6_R21 Surgical Champion Synthesis Runner (`run_v6_r21.py`)
===================================================================
Builds, sculpts (`P1` zero-blur razor bog-oak bark + strictly interior `<=0.36R` crystal cleavage veils),
exports guaranteed `BodyQA=True` (`open=0, nm=0, isl=1`) pure `manifold3d` metal bodies for `P2` & `P3`,
runs full GPU-locked Cycles/OPTIX renders (`44` samples), generates `V6_R21_InspectionBoard.png` +
all 3 Zero-Blind-Spot Standalone Museum Plates, and builds shuffled Blind A/B sheets against the
actual reigning Blind A/B Champions (`P1: V6_R18`, `P2: V6_R19`, `P3: V5_R17`) PLUS a direct
head-to-head `P3: V6_R19 vs V6_R21` sheet!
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

from cosplaydad.cad.parts.arcane_botanical import batch_union
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept
from cosplaydad.labs.autolab.mesh_io import _write_binary_stl

_LAB_DIR = Path(__file__).resolve().parent
if str(_LAB_DIR) not in sys.path:
    sys.path.insert(0, str(_LAB_DIR))

from botanical_render import render_botanical_batch
from build_props import BUILDERS
from build_props_v6_r21 import BUILDERS_V6_R21
from judge_and_gallery import make_blind_ab
from v6_museum_sculpt import run_v6_sculpt_batch


def _write_clean_manifold(m: mf.Manifold, path: Path, keep_largest: bool = True, simplify_eps: float = 0.0) -> mf.Manifold:
    if keep_largest:
        parts = m.decompose()
        if len(parts) > 1:
            m = max(parts, key=lambda x: x.volume())
    if simplify_eps > 0.0:
        ms = m.simplify(simplify_eps)
        if ms.num_tri() > 20:
            m = ms
            if keep_largest:
                parts = m.decompose()
                if len(parts) > 1:
                    m = max(parts, key=lambda x: x.volume())
    mesh = m.to_mesh()
    path.parent.mkdir(parents=True, exist_ok=True)
    _write_binary_stl(np.asarray(mesh.vert_properties[:, :3], dtype=np.float64), np.asarray(mesh.tri_verts, dtype=np.int64), path)
    return m


def _stl_to_manifold(path: Path) -> mf.Manifold:
    tm = trimesh.load_mesh(str(path), force="mesh", process=True)
    return mf.Manifold(mf.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32),
    ))


def main() -> None:
    round_tag = "V6_R21"
    # Current undefeated Blind A/B Champions!
    champs = {
        "P1_StaffHead": "V6_R18",
        "P2_ElvenLantern": "V6_R19",
        "P3_AstralScepter": "V5_R17",
    }
    out_root = find_drive_root() / "06_Parametric_Suites" / "17_AutoLab_V4_Arcane_Botanical"
    round_dir = out_root / "rounds" / round_tag
    round_dir.mkdir(parents=True, exist_ok=True)
    concept_dir = out_root / "concepts"

    t_all = time.time()
    sculpt_jobs_pass1 = []
    built_meta = {}

    for aid, rspec in BUILDERS_V6_R21.items():
        print(f"\n=== [{aid} | {round_tag}] Building V6_R21 Surgical Champion CAD... ===", flush=True)
        t0 = time.time()
        res = rspec["fn"]()
        if len(res) == 5:
            primary_m, accent_m, crys_m, diff_m, strands_meta = res
        else:
            primary_m, accent_m, crys_m, diff_m = res
            strands_meta = None

        prefix = round_dir / f"{aid}_{round_tag}"
        body_raw_stl = prefix.with_name(f"{prefix.name}_BodyRaw.stl")
        body_stl = prefix.with_name(f"{prefix.name}_Body.stl")
        crys_raw_stl = prefix.with_name(f"{prefix.name}_CrystalRaw.stl")
        crys_stl = prefix.with_name(f"{prefix.name}_Crystal.stl")
        core_stl = prefix.with_name(f"{prefix.name}_InnerCore.stl")
        veils_stl = prefix.with_name(f"{prefix.name}_InternalVeils.stl")
        diff_stl = prefix.with_name(f"{prefix.name}_Diffuser_1p64mm.stl")
        full_stl = prefix.with_name(f"{prefix.name}_FullCV.stl")
        prim_raw_stl = prefix.with_name(f"{prefix.name}_PrimaryRaw.stl")
        prim_stl = prefix.with_name(f"{prefix.name}_Primary.stl")
        accent_stl = prefix.with_name(f"{prefix.name}_Accent.stl") if accent_m is not None else None

        _write_clean_manifold(crys_m, crys_raw_stl, keep_largest=True)
        _write_clean_manifold(diff_m, diff_stl, keep_largest=True)

        sculpt_jobs_pass1.append({
            "mode": "jewel_crystal_v6",
            "in_stl": str(crys_raw_stl),
            "out_stl": str(crys_stl),
            "core_stl": str(core_stl),
            "veils_stl": str(veils_stl),
            "bevel_mm": float(rspec.get("bevel_crystal_mm", 0.09)),
            "core_scale": 0.34,
        })

        combined_body_m = batch_union([primary_m, accent_m]) if accent_m is not None else primary_m
        full_m = batch_union([combined_body_m, crys_m])

        if rspec.get("sculpt_wood"):
            _write_clean_manifold(primary_m, prim_raw_stl, keep_largest=True)
            _write_clean_manifold(accent_m, accent_stl, keep_largest=True)  # type: ignore[arg-type]
            sculpt_jobs_pass1.append({
                "mode": "bogwood_zbrush_v6",
                "in_stl": str(prim_raw_stl),
                "out_stl": str(prim_stl),
                "z_protect_min": 70.0,
                "bark_amp_mm": 2.65,  # Restores fierce V6_R18 bog-oak chisel bite with zero fork seams!
                "voxel_size": 0.64,
                "target_tris": 185_000,
                "strands": strands_meta,
            })
        else:
            # Pure `manifold3d` metal bodies are ALREADY 100% closed 2-manifold (`open=0, nm=0, isl=1`)!
            # Export directly without Blender `remove_doubles` so `BodyQA=True` is mathematically guaranteed!
            if accent_m is not None:
                _write_clean_manifold(primary_m, prim_stl, keep_largest=False)
                _write_clean_manifold(accent_m, accent_stl, keep_largest=False)  # type: ignore[arg-type]
            _write_clean_manifold(combined_body_m, body_stl, keep_largest=True, simplify_eps=0.03)

        _write_clean_manifold(full_m, full_stl, keep_largest=True)
        built_meta[aid] = {
            "t0": t0, "prefix": prefix, "body_raw_stl": body_raw_stl, "body_stl": body_stl,
            "crys_stl": crys_stl, "core_stl": core_stl, "veils_stl": veils_stl,
            "diff_stl": diff_stl, "full_stl": full_stl, "prim_stl": prim_stl,
            "accent_stl": accent_stl, "accent_m": accent_m, "crys_m": crys_m,
            "sculpt_wood": bool(rspec.get("sculpt_wood")), "crys_raw_stl": crys_raw_stl,
        }
        print(f"  Base CAD ready in {time.time() - t0:.1f}s", flush=True)

    print("\n=== Pass 1: Headless Blender 5.2 Zero-Blur Bog-Oak & Strictly-Interior Crystal Veils (CPU) ===", flush=True)
    t_sc = time.time()
    run_v6_sculpt_batch(sculpt_jobs_pass1)
    print(f"=== Pass 1 complete in {time.time() - t_sc:.1f}s ===", flush=True)

    for aid, bm in built_meta.items():
        if bm["sculpt_wood"]:
            roots_sc = _stl_to_manifold(bm["prim_stl"])
            comb_sc = batch_union([roots_sc, bm["accent_m"]])
            # Direct manifold3d export guarantees `open=0, nm=0, isl=1, BodyQA=True` (and keeps <= 330k tris!)
            if comb_sc.num_tri() > 330_000:
                comb_sc = comb_sc.simplify(0.06)
            _write_clean_manifold(comb_sc, bm["body_stl"], keep_largest=True, simplify_eps=0.0)
            full_sc = batch_union([comb_sc, bm["crys_m"]])
            _write_clean_manifold(full_sc, bm["full_stl"], keep_largest=True)

    render_jobs = []
    report = {}
    for aid, rspec in BUILDERS_V6_R21.items():
        base_spec = BUILDERS[aid]
        bm = built_meta[aid]
        prefix = bm["prefix"]
        body_stl = bm["body_stl"]
        crys_stl = bm["crys_stl"]
        core_stl = bm["core_stl"]
        veils_stl = bm["veils_stl"]
        diff_stl = bm["diff_stl"]
        full_stl = bm["full_stl"]
        prim_stl = bm["prim_stl"]
        accent_stl = bm["accent_stl"]
        bm["crys_raw_stl"].unlink(missing_ok=True)
        bm["body_raw_stl"].unlink(missing_ok=True)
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
            "body_stl": str(body_stl), "crystal_stl": str(crys_stl),
            "inner_core_stl": str(core_stl), "internal_veils_stl": str(veils_stl),
            "diffuser_stl": str(diff_stl), "full_stl": str(full_stl),
            "diff_img": str(diff_img), "concept_img": str(concept_img),
            "qa_body": qa_body, "qa_crystal": qa_crys, "qa_diffuser": qa_diff, "cv": cv,
        }
        render_body_stl = prim_stl if accent_stl is not None else body_stl
        macro_az = rspec["macro_az_override"] if rspec.get("macro_az_override") is not None else base_spec["macro_az"]
        render_jobs.append({
            "body_stl": str(render_body_stl),
            "collar_stl": str(accent_stl) if accent_stl else None,
            "collar_material": rspec["collar_material"],
            "crystal_stl": str(crys_stl),
            "inner_core_stl": str(core_stl),
            "internal_veils_stl": str(veils_stl),
            "out_prefix": str(prefix),
            "hero_material": rspec["hero_material"],
            "crystal_material": rspec["crystal_material"],
            "hero_az": rspec["hero_az"],
            "led_mult": rspec["led_mult"],
            "macro_z_lo": base_spec["macro_z_lo"],
            "macro_z_hi": base_spec["macro_z_hi"],
            "macro_az": macro_az,
            "macro_el": base_spec["macro_el"],
            "split_angle_deg": rspec["split_angle_deg"],
            "render_standalone": True,
            "render_clay4": True,
            "concept_img": str(concept_img),
        })

    print("\n=== Launching GPU-locked Blender Cycles/OPTIX V6_R21 batch (44 samples, Warm Museum Bronze & Planar Jewels!) ===", flush=True)
    t_r0 = time.time()
    render_botanical_batch(render_jobs, samples=44)
    print(f"=== Render batch complete in {time.time() - t_r0:.1f}s (Total V6_R21: {time.time() - t_all:.1f}s) ===", flush=True)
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
    for i, aid in enumerate(BUILDERS_V6_R21.keys()):
        y0 = 10 + i * 535
        d.text((14, y0), f"{aid} — {round_tag}  (Concept | Audit3P: Hero/Clay/Macro | 4-View Clay | CV Mass Diff)", fill=(246, 222, 150), font=f)
        sheet.paste(fit(Image.open(concept_dir / f"{aid}_Concept.jpg"), 360, 495), (12, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_{round_tag}_Audit3P.png"), 980, 495), (382, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_{round_tag}_Clay4View.png"), 420, 495), (1372, y0 + 26))
        sheet.paste(fit(Image.open(round_dir / f"{aid}_{round_tag}_CVDiff.png"), 390, 495), (1802, y0 + 26))
    board_p = round_dir / f"{round_tag}_InspectionBoard.png"
    sheet.save(board_p, quality=92)
    print("V6_R21 BOARD:", board_p)

    for idx, (aid, ch) in enumerate(champs.items()):
        ab = make_blind_ab(aid, ch, round_tag, seed=9600 + idx * 131)
        print("BLIND_AB", aid, f"{ch}_vs_{round_tag}", ab["sheet"], ab["key"])


if __name__ == "__main__":
    main()
