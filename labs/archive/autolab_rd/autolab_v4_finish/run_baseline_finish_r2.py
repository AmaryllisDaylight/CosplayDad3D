#!/usr/bin/env python3
"""
AutoLab V4 — Baseline Selective Finishing R2 (`V4_FinR2` on UNMODIFIED `A1_V3_R8` & `S2_V3_R3`)
Fixes the 3 diagnostic discoveries exposed by `zone_mask.png` & Senior Pro `V4_FinR1`:
  1. `subdivide_passes=5` w/ even per-pass budget -> densely subdivides ALL sparse flat CAD planes
     (broad axe blade flats, anvil block, spike facets, pommel, guard hammerheads, sword flats!)
     while strictly keeping `tris <= 345k` & ZERO voxel remesh!
  2. Fixes `BVHTree` thin-wedge false-positive on raised knotwork ribbons (so braid stays GOLD crest!).
  3. Silky low-frequency `cast_grain_mm` (kills speckled collar noise!) + bolder visible broad
     3D Voronoi hammer-peen breakup (`0.42–0.46mm`, `cell=10.5mm`) across forged metal flats +
     clean zero-clipping Macro Blind A/B sheets (`compose_v4_macro_blind_ab`)!
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.cad.parts.selective_finish import (
    FinishZoneSpec,
    SelectiveFinishConfig,
    apply_selective_finish,
)
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept, compose_blind_ab_sheet
from v4_judge_helpers import compose_v4_macro_blind_ab
from v4_render import render_v4_batch


def cfg_a1_r2(mask_png: Path) -> SelectiveFinishConfig:
    zones = [
        FinishZoneSpec("pommel", "cast_metal", (0.0, 112.0), priority=10),
        FinishZoneSpec("grip_lo", "leather", (123.0, 213.0), x_range=(-30.0, 26.0), priority=12),
        FinishZoneSpec("grip_hi", "leather", (237.0, 353.0), x_range=(-30.0, 26.0), priority=12),
        FinishZoneSpec("col_0", "cast_metal", (109.0, 127.0), x_range=(-32.0, 28.0), priority=14),
        FinishZoneSpec("col_1", "cast_metal", (211.0, 239.0), x_range=(-32.0, 28.0), priority=14),
        FinishZoneSpec("col_2", "cast_metal", (351.0, 377.0), x_range=(-32.0, 28.0), priority=14),
        FinishZoneSpec("col_3", "cast_metal", (485.0, 507.0), x_range=(-32.0, 28.0), priority=14),
        FinishZoneSpec("oak_shaft", "wood", (374.0, 486.0), x_range=(-28.0, 24.0), priority=12),
        FinishZoneSpec("langet_cast", "cast_metal", (504.0, 574.0), x_range=(-34.0, 28.0), priority=10),
        FinishZoneSpec("socket_cast", "cast_metal", (574.0, 685.0), x_range=(-38.0, 32.0), priority=10),
        FinishZoneSpec("langet_crest", "protect_crest", (510.0, 568.0), x_range=(-24.0, 20.0), y_abs_min=19.5, priority=22),
        FinishZoneSpec("socket_crest", "protect_crest", (582.0, 666.0), x_range=(-26.0, 22.0), y_abs_min=21.5, priority=22),
        FinishZoneSpec("blade_forged", "forged_metal", (450.0, 725.0), x_range=(18.0, 178.0), priority=11),
        FinishZoneSpec("cheek_crest", "protect_crest", (582.0, 672.0), x_range=(28.0, 128.0), y_abs_min=17.0, priority=20),
        FinishZoneSpec("poll_forged", "forged_metal", (580.0, 675.0), x_range=(-175.0, -24.0), priority=11),
        FinishZoneSpec("cutting_arc", "protect_edge", (452.0, 722.0), x_range=(148.0, 178.0), priority=30),
        FinishZoneSpec("beard_edge", "protect_edge", (452.0, 515.0), x_range=(106.0, 152.0), priority=30),
        FinishZoneSpec("spike_tip", "protect_edge", (616.0, 644.0), x_range=(-176.0, -142.0), priority=30),
    ]
    return SelectiveFinishConfig(
        max_tris=346_000,
        subdivide_passes=5,
        subdivide_min_edge_forged_mm=3.2,
        subdivide_min_edge_organic_mm=3.2,
        subdivide_min_edge_seam_mm=3.0,
        subdivide_min_edge_cast_mm=4.2,
        edge_thickness_protect_mm=6.2,
        edge_convex_angle_protect_deg=114.0,
        crest_convex_angle_protect_deg=29.0,
        protect_falloff_rings=2,
        concave_crease_deg=20.0,
        fillet_iters=6,
        fillet_push_mm=0.34,
        fillet_max_disp_mm=0.52,
        shoulder_min_deg=28.0,
        shoulder_max_deg=104.0,
        shoulder_soften_iters=3,
        shoulder_max_disp_mm=0.28,
        forged_peen_depth_mm=0.46,
        forged_peen_cell_mm=10.8,
        forged_scale_mm=0.08,
        cast_grain_mm=0.055,
        wood_fiber_depth_mm=0.22,
        leather_pebble_mm=0.095,
        seam_band_mm=3.4,
        seam_tuck_mm=0.28,
        seam_collar_ease_mm=0.16,
        seed=409,
        mask_preview_path=str(mask_png),
        zones=zones,
    )


def cfg_s2_r2(mask_png: Path) -> SelectiveFinishConfig:
    zones = [
        FinishZoneSpec("pommel", "cast_metal", (0.0, 92.0), priority=10),
        FinishZoneSpec("col_bot", "cast_metal", (87.0, 109.0), priority=14),
        FinishZoneSpec("col_top", "cast_metal", (286.0, 318.0), priority=14),
        FinishZoneSpec("leather_grip", "leather", (107.0, 288.0), priority=12),
        FinishZoneSpec("guard", "cast_metal", (316.0, 374.0), priority=10),
        FinishZoneSpec("guard_fret_l", "protect_crest", (323.0, 362.0), x_range=(-120.0, -37.0), y_abs_min=17.5, priority=22),
        FinishZoneSpec("guard_fret_r", "protect_crest", (323.0, 362.0), x_range=(37.0, 120.0), y_abs_min=17.5, priority=22),
        FinishZoneSpec("guard_hub_crest", "protect_crest", (314.0, 372.0), x_range=(-30.0, 30.0), y_abs_min=23.0, priority=22),
        FinishZoneSpec("ricasso", "cast_metal", (366.0, 502.0), priority=10),
        FinishZoneSpec("ricasso_crest", "protect_crest", (376.0, 496.0), x_range=(-48.0, 48.0), y_abs_min=15.0, priority=20),
        FinishZoneSpec("blade_forged", "forged_metal", (496.0, 1022.0), priority=11),
        FinishZoneSpec("edge_l", "protect_edge", (485.0, 922.0), x_range=(-50.0, -31.0), priority=28),
        FinishZoneSpec("edge_r", "protect_edge", (485.0, 922.0), x_range=(31.0, 50.0), priority=28),
        FinishZoneSpec("tip_razor", "protect_edge", (920.0, 1022.0), priority=28),
    ]
    return SelectiveFinishConfig(
        max_tris=335_000,
        subdivide_passes=5,
        subdivide_min_edge_forged_mm=3.6,
        subdivide_min_edge_organic_mm=3.0,
        subdivide_min_edge_seam_mm=3.0,
        subdivide_min_edge_cast_mm=3.8,
        edge_thickness_protect_mm=6.4,
        edge_convex_angle_protect_deg=114.0,
        crest_convex_angle_protect_deg=30.0,
        protect_falloff_rings=2,
        concave_crease_deg=20.0,
        fillet_iters=6,
        fillet_push_mm=0.34,
        fillet_max_disp_mm=0.50,
        shoulder_min_deg=28.0,
        shoulder_max_deg=104.0,
        shoulder_soften_iters=3,
        shoulder_max_disp_mm=0.25,
        forged_peen_depth_mm=0.38,
        forged_peen_cell_mm=11.5,
        forged_scale_mm=0.065,
        cast_grain_mm=0.048,
        wood_fiber_depth_mm=0.22,
        leather_pebble_mm=0.085,
        seam_band_mm=3.4,
        seam_tuck_mm=0.28,
        seam_collar_ease_mm=0.14,
        seed=509,
        mask_preview_path=str(mask_png),
        zones=zones,
    )


def main() -> None:
    drive = find_drive_root()
    v1_d = drive / "06_Parametric_Suites/08_AutoLab_V1_Engine_Proof"
    v2_d = drive / "06_Parametric_Suites/09_AutoLab_V2_LEGO_Foundry"
    v3_d = drive / "06_Parametric_Suites/10_AutoLab_V3_Museum_9Plus"
    v4_d = drive / "06_Parametric_Suites/12_AutoLab_V4_Finish_9Plus"
    out_r = v4_d / "01_Baseline_Upgrades"
    ab_r = v4_d / "03_Blind_Before_After"
    tag = "V4_FinR2"

    items = [
        ("A1_Dwarven_Bearded_Axe", v3_d / "01_Weapons/A1_Dwarven_Bearded_Axe/V3_R8/A1_Dwarven_Bearded_Axe_V3_R8.stl",
         v1_d / "00_Concepts/A1_Dwarven_Bearded_Axe.jpg", cfg_a1_r2, (0.58, 0.98), "A1_V3_R8_RAW", ((620.0, 820.0), 400.0, 20.0)),
        ("S2_Dwarven_Runic_Greatsword", v3_d / "01_Weapons/S2_Dwarven_Runic_Greatsword/V3_R3/S2_Dwarven_Runic_Greatsword_V3_R3.stl",
         v2_d / "00_Concepts/S2_Dwarven_Runic_Greatsword.jpg", cfg_s2_r2, (0.04, 0.50), "S2_V3_R3_RAW", ((940.0, 1100.0), 380.0, 20.0)),
    ]

    rjobs = []
    meta = {}
    for aid, raw_stl, cp, cfn, mz, rlbl, qb in items:
        wdir = out_r / aid / tag
        rdir = out_r / aid / "RAW_BASELINE_AUDIT4"
        wdir.mkdir(parents=True, exist_ok=True)
        fin_stl = wdir / f"{aid}_{tag}.stl"
        mpng = wdir / f"{aid}_{tag}_zone_mask.png"
        tel = apply_selective_finish(raw_stl, fin_stl, cfn(mpng), wdir / f"{aid}_{tag}_finish_telemetry.json")
        qa = audit_prop_stl(fin_stl, height_range_mm=qb[0], max_width_mm=qb[1], min_depth_mm=qb[2])
        print(f"[{aid}/{tag}] {tel['before_tris']:,}->{tel['after_tris']:,} ({tel['runtime_s']}s) edge_disp={tel['max_disp_edge_core_mm']}mm prot_e={tel['pct_protected_edge']}% prot_c={tel['pct_protected_crest']}% forged={tel['pct_forged_wear']}% fill={tel['pct_concave_fillets']}% QA={qa['qa_pass']}")
        fa = wdir / f"{aid}_{tag}_Audit4P.png"
        fh = wdir / f"{aid}_{tag}_Hero.png"
        rjobs.append({"stl": str(fin_stl), "out": str(fa), "mode": "audit4", "macro_z_frac": mz, "width": 2160, "height": 860, "samples": 40})
        rjobs.append({"stl": str(fin_stl), "out": str(fh), "mode": "hero", "width": 720, "height": 960, "samples": 40})
        meta[aid] = (raw_stl, fin_stl, rdir / f"{rlbl}_Audit4P.png", fa, rdir / f"{rlbl}_diff.jpg", wdir / f"{aid}_{tag}_diff.jpg", cp, rlbl, wdir, qa, tel)

    render_v4_batch(rjobs, samples=40)
    for idx, (aid, (raw_stl, fin_stl, ra, fa, rd, fd, cp, rlbl, wdir, qa, tel)) in enumerate(meta.items()):
        cv = compare_stl_to_concept(fin_stl, cp, out_diff_img=fd, title=f"{aid} {tag}", allow_mirror_x=False)
        print(f"  [CV {aid}/{tag}] IoU={cv['silhouette_iou']:.2f}% Ch={cv['chamfer_dist_pct']:.2f}%")
        ab_f = ab_r / f"{aid}_{tag}_BeforeAfter_Full_BlindAB.jpg"
        kf = compose_blind_ab_sheet(ra, fa, cp, ab_f, prev_diff_img=rd, curr_diff_img=fd, seed=5100 + idx * 53, key_out_path=ab_r / f"{aid}_{tag}_BeforeAfter_Full_key.json")
        kf["prev_label"], kf["curr_label"] = rlbl, f"{aid}_{tag}"
        (ab_r / f"{aid}_{tag}_BeforeAfter_Full_key.json").write_text(json.dumps(kf, indent=2), encoding="utf-8")
        ab_m = ab_r / f"{aid}_{tag}_BeforeAfter_Macro_BlindAB.jpg"
        km = compose_v4_macro_blind_ab(ra, fa, cp, ab_m, seed=5500 + idx * 53, key_out_path=ab_r / f"{aid}_{tag}_BeforeAfter_Macro_key.json")
        km["prev_label"], km["curr_label"] = rlbl, f"{aid}_{tag}"
        (ab_r / f"{aid}_{tag}_BeforeAfter_Macro_key.json").write_text(json.dumps(km, indent=2), encoding="utf-8")
        (wdir / f"{aid}_{tag}_meta.json").write_text(json.dumps({"qa": qa, "cv": cv, "telemetry": tel}, indent=2), encoding="utf-8")
    print("[DONE] V4_FinR2 complete!")


if __name__ == "__main__":
    main()
