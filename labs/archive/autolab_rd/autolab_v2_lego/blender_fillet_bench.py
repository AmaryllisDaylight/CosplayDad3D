#!/usr/bin/env python3
"""
Step 6: Headless Blender 5.2 Cast-Metal Fillet & Organic Bone Sculpt Blind Benchmark
=====================================================================================
Tests `cosplaydad.cad.parts.blender_finish.apply_blender_finish` scientifically against
Raw CAD STLs in 100% unbiased Blind Shuffled A/B:
  - `A1_Dwarven_Bearded_Axe` (cast_metal_fillet: voxel=0.45mm, smooth_iters=3, factor=0.32)
  - `A2_Obsidian_Crescent_Axe` (cast_metal_fillet: voxel=0.42mm, smooth_iters=3, factor=0.30)
  - `B4_AbyssalBone` (organic_bone_sculpt: voxel=0.35mm, smooth_iters=4, factor=0.40, voronoi=0.35mm!)
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from cosplaydad.cad.parts.blender_finish import apply_blender_finish
from cosplaydad.cad.render import render_weapon_batch
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    audit_prop_stl,
    compare_stl_to_concept,
    compose_blind_ab_sheet,
    compose_part_macro_blind_ab,
)


def main() -> int:
    drive = find_drive_root()
    v1 = drive / "06_Parametric_Suites/08_AutoLab_V1_Engine_Proof"
    v2 = drive / "06_Parametric_Suites/09_AutoLab_V2_LEGO_Foundry"
    old_dag = drive / "06_Parametric_Suites/07_Cosplay_Dagger_Forge_Lab"
    bf_dir = v2 / "03_Blender_Fillet_Benchmark"
    bf_dir.mkdir(parents=True, exist_ok=True)

    # Pick each weapon's best raw CAD STL (`A1` V2_R6, `A2` V2_R6, `B4` V1_IT05 organic bone!)
    jobs = [
        {
            "aid": "A1_Dwarven_Bearded_Axe",
            "raw_tag": "V2_R6",
            "raw_dir": v2 / "01_Weapons/A1_Dwarven_Bearded_Axe/V2_R6",
            "raw_prefix": "A1_Dwarven_Bearded_Axe_V2_R6",
            "concept": v1 / "00_Concepts/A1_Dwarven_Bearded_Axe.jpg",
            "flip_v": False,
            "preset_audit": "axe_audit",
            "preset_hero": "axe_hero",
            "qa_bounds": ((580.0, 860.0), 420.0, 20.0),
            "bf_kwargs": dict(mode="cast_metal_fillet", voxel_size_mm=0.46, smooth_iters=3, smooth_factor=0.32, target_tris=320_000, displace_strength_mm=0.0),
            "part_zoom": ("CastMetal_Socket_Poll_Cheek", (0.62, 1.00)),
        },
        {
            "aid": "A2_Obsidian_Crescent_Axe",
            "raw_tag": "V2_R6",
            "raw_dir": v2 / "01_Weapons/A2_Obsidian_Crescent_Axe/V2_R6",
            "raw_prefix": "A2_Obsidian_Crescent_Axe_V2_R6",
            "concept": v1 / "00_Concepts/A2_Obsidian_Crescent_Axe.jpg",
            "flip_v": False,
            "preset_audit": "axe_audit",
            "preset_hero": "axe_hero",
            "qa_bounds": ((620.0, 880.0), 400.0, 20.0),
            "bf_kwargs": dict(mode="cast_metal_fillet", voxel_size_mm=0.44, smooth_iters=3, smooth_factor=0.30, target_tris=300_000, displace_strength_mm=0.0),
            "part_zoom": ("CastMetal_Crescent_Socket", (0.56, 1.00)),
        },
        {
            "aid": "B4_AbyssalBone",
            "raw_tag": "V1_IT05",
            "raw_dir": v1 / "02_Daggers_AutoLab/B4_AbyssalBone/IT05",
            "raw_prefix": "B4_AbyssalBone_IT05",
            "concept": old_dag / "Concepts_10/C07_Abyssal_Bone.jpg",
            "flip_v": True,
            "preset_audit": "weapon_audit",
            "preset_hero": "weapon_hero",
            "qa_bounds": ((320.0, 480.0), 180.0, 14.0),
            "bf_kwargs": dict(mode="organic_bone_sculpt", voxel_size_mm=0.36, smooth_iters=4, smooth_factor=0.38, target_tris=280_000, displace_strength_mm=0.32, displace_scale=5.5),
            "part_zoom": ("OrganicBone_Sculpt_Hilt", (0.00, 0.65)),
        },
    ]

    render_jobs = []
    meta = {}
    for j in jobs:
        aid = j["aid"]
        odir = bf_dir / aid
        odir.mkdir(parents=True, exist_ok=True)
        stl_in = j["raw_dir"] / f"{j['raw_prefix']}.stl"
        stl_out = odir / f"{aid}_BlenderFinish.stl"
        t0 = time.perf_counter()
        apply_blender_finish(stl_in, stl_out, **j["bf_kwargs"])
        hr, mw, md = j["qa_bounds"]
        qa = audit_prop_stl(stl_out, height_range_mm=hr, max_width_mm=mw, min_depth_mm=md)
        dt = time.perf_counter() - t0
        print(
            f"  [BF {aid}] {dt:.1f}s ({j['bf_kwargs']['mode']}) | {qa['dims_mm'][0]}x{qa['dims_mm'][1]}x{qa['dims_mm'][2]}mm | "
            f"{qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} "
            f"deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}"
        )
        aud_p = odir / f"{aid}_BF_Audit3P.png"
        hero_p = odir / f"{aid}_BF_Hero.png"
        render_jobs.append({"stl": str(stl_out), "out": str(aud_p), "preset": j["preset_audit"], "width": 1620, "height": 860, "samples": 40})
        render_jobs.append({"stl": str(stl_out), "out": str(hero_p), "preset": j["preset_hero"], "width": 660, "height": 880, "samples": 40})
        meta[aid] = {"job": {k: str(v) if isinstance(v, Path) else v for k, v in j.items()}, "stl": str(stl_out), "audit_png": str(aud_p), "hero_png": str(hero_p), "out_dir": str(odir), "qa": qa}

    tr = time.perf_counter()
    print(f"  [Cycles OPTIX] Rendering {len(render_jobs)} Blender-Finished views...")
    render_weapon_batch(render_jobs, samples=40)
    print(f"  [Cycles OPTIX] Done in {time.perf_counter() - tr:.1f}s")

    for idx, j in enumerate(jobs):
        aid = j["aid"]
        info = meta[aid]
        odir = Path(info["out_dir"])
        diff_p = odir / f"{aid}_BF_diff.jpg"
        cv = compare_stl_to_concept(
            Path(info["stl"]), j["concept"], flip_v=j["flip_v"],
            clay_render_path=Path(info["audit_png"]), out_diff_img=diff_p,
            title=f"BLENDER FINISH ({j['bf_kwargs']['mode']}) — {aid}", allow_mirror_x=False,
        )
        info["cv"] = cv
        info["diff_png"] = str(diff_p)
        print(
            f"  [CV BF {aid}] Sil-IoU={cv['silhouette_iou']:5.1f}% | Out-IoU={cv['outer_envelope_iou']:5.1f}% | "
            f"Chamf={cv['chamfer_dist_pct']:.2f}% | Relief={cv['relief_contrast']} | CV={cv['composite_cv_score']:.1f}"
        )
        raw_aud = j["raw_dir"] / f"{j['raw_prefix']}_Audit3P.png"
        raw_diff = j["raw_dir"] / f"{j['raw_prefix']}_diff.jpg"
        ab_full = odir / f"{aid}_RawVsBF_Full_BlindAB.jpg"
        key_full = odir / f"{aid}_RawVsBF_Full_key.json"
        kf = compose_blind_ab_sheet(
            prev_audit_img=raw_aud, curr_audit_img=Path(info["audit_png"]),
            target_concept_img=j["concept"], out_path=ab_full,
            prev_diff_img=raw_diff, curr_diff_img=diff_p,
            flip_concept_v=j["flip_v"], seed=6600 + idx * 19, key_out_path=key_full,
        )
        kf["prev_label"] = f"{j['raw_tag']}_RAW"
        kf["curr_label"] = f"{j['raw_tag']}_BF"
        key_full.write_text(json.dumps(kf, indent=2), encoding="utf-8")

        pname, zrange = j["part_zoom"]
        ab_part = odir / f"{aid}_RawVsBF_Part_BlindAB.jpg"
        key_part = odir / f"{aid}_RawVsBF_Part_key.json"
        kp = compose_part_macro_blind_ab(
            part_name=pname, prev_audit_img=raw_aud, curr_audit_img=Path(info["audit_png"]),
            target_concept_img=j["concept"], z_frac_range=zrange, out_path=ab_part,
            flip_concept_v=j["flip_v"], seed=6800 + idx * 19, key_out_path=key_part,
        )
        kp["prev_label"] = f"{j['raw_tag']}_RAW"
        kp["curr_label"] = f"{j['raw_tag']}_BF"
        key_part.write_text(json.dumps(kp, indent=2), encoding="utf-8")
        (odir / f"{aid}_BF_meta.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
