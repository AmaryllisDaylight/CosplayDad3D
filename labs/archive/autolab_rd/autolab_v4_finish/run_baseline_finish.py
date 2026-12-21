#!/usr/bin/env python3
"""
AutoLab V4 — Baseline Upgrade Experiment (`A1_V3_R8` & `S2_V3_R3`)
==================================================================
Tests `cosplaydad.cad.parts.selective_finish.apply_selective_finish()` (ZERO voxel remesh!)
directly against the exact raw V3 watertight champions:
  1. `A1_Dwarven_Bearded_Axe` (`V3_R8` raw -> `V4_FinR1` selective finish)
  2. `S2_Dwarven_Runic_Greatsword` (`V3_R3` raw -> `V4_FinR1` selective finish)

Generates:
  - Finished watertight STLs (`<= 350k tris`, `open=0, nm=0, deg=0, islands=1`)
  - Protection & Zone-Mask diagnostic plates (`*_zone_mask.png`)
  - Identical apples-to-apples 4-Panel Museum Audit Plates (`audit4`, incl. True Edge-On Distal Taper!)
  - Zero-quota CV Silhouette IoU comparison proving zero silhouette degradation!
  - Blind Shuffled A/B sheets (Full 4-panel + Macro close-up) for Flash & Senior Pro!
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.cad.parts.selective_finish import (
    FinishZoneSpec,
    SelectiveFinishConfig,
    apply_selective_finish,
)
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    audit_prop_stl,
    compare_stl_to_concept,
    compose_blind_ab_sheet,
    compose_part_macro_blind_ab,
)
from v4_render import render_v4_batch


def get_a1_config(mask_png: Path, strength: float = 1.0) -> SelectiveFinishConfig:
    """Explicit semantic zone map for centered `A1_Dwarven_Bearded_Axe_V3_R8.stl` (X=[-172..+172], Z=[0..720])."""
    zones = [
        # Pommel: cast stone-cut bronze with eased shoulders & sand-cast texture
        FinishZoneSpec("pommel", "cast_metal", (0.0, 112.0), priority=10),
        # Lower & upper leather wraps: cowhide pebble + seam tuck under collars
        FinishZoneSpec("grip_lo", "leather", (123.0, 213.0), x_range=(-30.0, 26.0), priority=12),
        FinishZoneSpec("grip_hi", "leather", (237.0, 353.0), x_range=(-30.0, 26.0), priority=12),
        # Interlocking bronze collars: cast metal
        FinishZoneSpec("col_0", "cast_metal", (109.0, 127.0), x_range=(-32.0, 28.0), priority=14),
        FinishZoneSpec("col_1", "cast_metal", (211.0, 239.0), x_range=(-32.0, 28.0), priority=14),
        FinishZoneSpec("col_2", "cast_metal", (351.0, 377.0), x_range=(-32.0, 28.0), priority=14),
        FinishZoneSpec("col_3", "cast_metal", (485.0, 507.0), x_range=(-32.0, 28.0), priority=14),
        # Organic oak haft segment
        FinishZoneSpec("oak_shaft", "wood", (374.0, 486.0), x_range=(-28.0, 24.0), priority=12),
        # Socket & langet cast frames + protected raised knotwork interlace faces!
        FinishZoneSpec("langet_cast", "cast_metal", (504.0, 574.0), x_range=(-34.0, 28.0), priority=10),
        FinishZoneSpec("socket_cast", "cast_metal", (574.0, 685.0), x_range=(-38.0, 32.0), priority=10),
        FinishZoneSpec("langet_crest", "protect_crest", (510.0, 568.0), x_range=(-24.0, 20.0), y_abs_min=19.0, priority=22),
        FinishZoneSpec("socket_crest", "protect_crest", (582.0, 666.0), x_range=(-26.0, 22.0), y_abs_min=21.0, priority=22),
        # Forged steel blade flat + cheek + hammer-peen rear poll anvil
        FinishZoneSpec("blade_forged", "forged_metal", (450.0, 725.0), x_range=(18.0, 178.0), priority=11),
        FinishZoneSpec("cheek_crest", "protect_crest", (582.0, 672.0), x_range=(28.0, 128.0), y_abs_min=16.5, priority=20),
        FinishZoneSpec("poll_forged", "forged_metal", (580.0, 675.0), x_range=(-175.0, -24.0), priority=11),
        # Extra explicit cutting-edge safety shield (on top of auto BVHTree thin-wedge mask!)
        FinishZoneSpec("cutting_arc", "protect_edge", (452.0, 722.0), x_range=(148.0, 178.0), priority=30),
        FinishZoneSpec("beard_edge", "protect_edge", (452.0, 515.0), x_range=(106.0, 152.0), priority=30),
        FinishZoneSpec("spike_tip", "protect_edge", (616.0, 644.0), x_range=(-176.0, -142.0), priority=30),
    ]
    return SelectiveFinishConfig(
        max_tris=338_000,
        subdivide_passes=2,
        subdivide_min_edge_forged_mm=2.5,
        subdivide_min_edge_organic_mm=2.3,
        subdivide_min_edge_seam_mm=2.2,
        subdivide_min_edge_cast_mm=3.5,
        edge_thickness_protect_mm=7.5,
        edge_convex_angle_protect_deg=114.0,
        crest_convex_angle_protect_deg=28.0,
        protect_falloff_rings=2,
        concave_crease_deg=22.0,
        fillet_iters=5,
        fillet_push_mm=0.28 * strength,
        fillet_max_disp_mm=0.45 * strength,
        shoulder_min_deg=30.0,
        shoulder_max_deg=104.0,
        shoulder_soften_iters=2,
        shoulder_max_disp_mm=0.22 * strength,
        forged_peen_depth_mm=0.30 * strength,
        forged_peen_cell_mm=9.2,
        forged_scale_mm=0.075 * strength,
        cast_grain_mm=0.095 * strength,
        wood_fiber_depth_mm=0.28 * strength,
        leather_pebble_mm=0.11 * strength,
        seam_band_mm=3.4,
        seam_tuck_mm=0.28 * strength,
        seam_collar_ease_mm=0.18 * strength,
        seed=401,
        mask_preview_path=str(mask_png),
        zones=zones,
    )


def get_s2_config(mask_png: Path, strength: float = 1.0) -> SelectiveFinishConfig:
    """Explicit semantic zone map for centered `S2_Dwarven_Runic_Greatsword_V3_R3.stl` (X=[-160.5..+160.5], Z=[0..1021])."""
    zones = [
        # Flat-faceted stone-cut pommel
        FinishZoneSpec("pommel", "cast_metal", (0.0, 92.0), priority=10),
        # Stepped collars
        FinishZoneSpec("col_bot", "cast_metal", (87.0, 109.0), priority=14),
        FinishZoneSpec("col_top", "cast_metal", (286.0, 318.0), priority=14),
        # Leather grip
        FinishZoneSpec("leather_grip", "leather", (107.0, 288.0), priority=12),
        # Crossguard & central hub
        FinishZoneSpec("guard", "cast_metal", (316.0, 374.0), priority=10),
        # Protect chunky XXXX fretwork crests & hub inner diamond facets!
        FinishZoneSpec("guard_fret_l", "protect_crest", (323.0, 362.0), x_range=(-120.0, -37.0), y_abs_min=17.5, priority=22),
        FinishZoneSpec("guard_fret_r", "protect_crest", (323.0, 362.0), x_range=(37.0, 120.0), y_abs_min=17.5, priority=22),
        FinishZoneSpec("guard_hub_crest", "protect_crest", (314.0, 372.0), x_range=(-30.0, 30.0), y_abs_min=23.0, priority=22),
        # Ricasso M-gable & diamond shrine
        FinishZoneSpec("ricasso", "cast_metal", (366.0, 502.0), priority=10),
        FinishZoneSpec("ricasso_crest", "protect_crest", (376.0, 496.0), x_range=(-48.0, 48.0), y_abs_min=15.0, priority=20),
        # Broad forged blade core (central fuller & flats) — razor double edges locked by auto + explicit!
        FinishZoneSpec("blade_forged", "forged_metal", (496.0, 1022.0), priority=11),
        FinishZoneSpec("edge_l", "protect_edge", (485.0, 922.0), x_range=(-50.0, -31.0), priority=28),
        FinishZoneSpec("edge_r", "protect_edge", (485.0, 922.0), x_range=(31.0, 50.0), priority=28),
        FinishZoneSpec("tip_razor", "protect_edge", (920.0, 1022.0), priority=28),
        # Protect central fuller shoulder arrises lightly via crest lock
        FinishZoneSpec("fuller_edges", "protect_crest", (500.0, 912.0), x_range=(-18.0, 18.0), y_abs_min=8.0, priority=18),
    ]
    return SelectiveFinishConfig(
        max_tris=330_000,
        subdivide_passes=2,
        subdivide_min_edge_forged_mm=3.8,
        subdivide_min_edge_organic_mm=2.6,
        subdivide_min_edge_seam_mm=2.6,
        subdivide_min_edge_cast_mm=4.2,
        edge_thickness_protect_mm=7.0,
        edge_convex_angle_protect_deg=114.0,
        crest_convex_angle_protect_deg=29.0,
        protect_falloff_rings=2,
        concave_crease_deg=22.0,
        fillet_iters=5,
        fillet_push_mm=0.30 * strength,
        fillet_max_disp_mm=0.46 * strength,
        shoulder_min_deg=30.0,
        shoulder_max_deg=104.0,
        shoulder_soften_iters=2,
        shoulder_max_disp_mm=0.22 * strength,
        forged_peen_depth_mm=0.32 * strength,
        forged_peen_cell_mm=10.5,
        forged_scale_mm=0.08 * strength,
        cast_grain_mm=0.10 * strength,
        wood_fiber_depth_mm=0.24 * strength,
        leather_pebble_mm=0.12 * strength,
        seam_band_mm=3.4,
        seam_tuck_mm=0.30 * strength,
        seam_collar_ease_mm=0.18 * strength,
        seed=503,
        mask_preview_path=str(mask_png),
        zones=zones,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="V4_FinR1")
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--only", nargs="*", default=None)
    args = ap.parse_args()

    drive = find_drive_root()
    v1_dir = drive / "06_Parametric_Suites" / "08_AutoLab_V1_Engine_Proof"
    v2_dir = drive / "06_Parametric_Suites" / "09_AutoLab_V2_LEGO_Foundry"
    v3_dir = drive / "06_Parametric_Suites" / "10_AutoLab_V3_Museum_9Plus"
    v4_dir = drive / "06_Parametric_Suites" / "12_AutoLab_V4_Finish_9Plus"
    out_root = v4_dir / "01_Baseline_Upgrades"
    ab_root = v4_dir / "03_Blind_Before_After"
    out_root.mkdir(parents=True, exist_ok=True)
    ab_root.mkdir(parents=True, exist_ok=True)

    specs = {
        "A1_Dwarven_Bearded_Axe": {
            "raw_stl": v3_dir / "01_Weapons/A1_Dwarven_Bearded_Axe/V3_R8/A1_Dwarven_Bearded_Axe_V3_R8.stl",
            "concept": v1_dir / "00_Concepts/A1_Dwarven_Bearded_Axe.jpg",
            "cfg_fn": get_a1_config,
            "macro_z": (0.58, 0.98),
            "macro_az": -15.0,
            "macro_el": 8.0,
            "part_zoom": ("Head_Socket_Cheek_Edge_Macro", (0.58, 1.00)),
            "qa_bounds": ((620.0, 820.0), 400.0, 20.0),
            "raw_label": "A1_V3_R8_RAW",
        },
        "S2_Dwarven_Runic_Greatsword": {
            "raw_stl": v3_dir / "01_Weapons/S2_Dwarven_Runic_Greatsword/V3_R3/S2_Dwarven_Runic_Greatsword_V3_R3.stl",
            "concept": v2_dir / "00_Concepts/S2_Dwarven_Runic_Greatsword.jpg",
            "cfg_fn": get_s2_config,
            "macro_z": (0.04, 0.50),
            "macro_az": -16.0,
            "macro_el": 9.0,
            "part_zoom": ("Hilt_Crossguard_Ricasso_Edge_Macro", (0.00, 0.52)),
            "qa_bounds": ((940.0, 1100.0), 380.0, 20.0),
            "raw_label": "S2_V3_R3_RAW",
        },
    }

    targets = args.only if args.only else list(specs.keys())
    render_jobs: List[Dict[str, Any]] = []
    results: Dict[str, Any] = {}

    for aid in targets:
        sp = specs[aid]
        wdir = out_root / aid / args.tag
        rdir = out_root / aid / "RAW_BASELINE_AUDIT4"
        wdir.mkdir(parents=True, exist_ok=True)
        rdir.mkdir(parents=True, exist_ok=True)

        fin_stl = wdir / f"{aid}_{args.tag}.stl"
        mask_png = wdir / f"{aid}_{args.tag}_zone_mask.png"
        tel_json = wdir / f"{aid}_{args.tag}_finish_telemetry.json"

        print(f"\n=== [{aid}] Selective Zone-Protected Micro-Finishing ({args.tag}, strength={args.strength}) ===")
        tel = apply_selective_finish(sp["raw_stl"], fin_stl, sp["cfg_fn"](mask_png, args.strength), tel_json)
        qa = audit_prop_stl(fin_stl, height_range_mm=sp["qa_bounds"][0], max_width_mm=sp["qa_bounds"][1], min_depth_mm=sp["qa_bounds"][2])
        print(
            f"  tris: {tel['before_tris']:,} -> {tel['after_tris']:,} | dt={tel['runtime_s']}s | "
            f"prot_edge={tel['pct_protected_edge']}% (max_disp={tel['max_disp_edge_core_mm']}mm!) | "
            f"prot_crest={tel['pct_protected_crest']}% | forged={tel['pct_forged_wear']}% | "
            f"fillets={tel['pct_concave_fillets']}% | seam={tel['pct_seam_transitions']}% | "
            f"QA={qa['qa_pass']} (open={qa['open_edges']}, nm={qa['nonmanifold_edges']}, isl={qa['islands']})"
        )

        # Render apples-to-apples 4-panel audit plates (with True Edge-On Distal Taper View!) + Hero
        raw_aud = rdir / f"{sp['raw_label']}_Audit4P.png"
        raw_hero = rdir / f"{sp['raw_label']}_Hero.png"
        fin_aud = wdir / f"{aid}_{args.tag}_Audit4P.png"
        fin_hero = wdir / f"{aid}_{args.tag}_Hero.png"

        if not raw_aud.is_file():
            render_jobs.append({"stl": str(sp["raw_stl"]), "out": str(raw_aud), "mode": "audit4", "macro_z_frac": sp["macro_z"], "macro_azim": sp["macro_az"], "macro_elev": sp["macro_el"], "width": 2160, "height": 860, "samples": args.samples})
        if not raw_hero.is_file():
            render_jobs.append({"stl": str(sp["raw_stl"]), "out": str(raw_hero), "mode": "hero", "width": 720, "height": 960, "samples": args.samples})
        render_jobs.append({"stl": str(fin_stl), "out": str(fin_aud), "mode": "audit4", "macro_z_frac": sp["macro_z"], "macro_azim": sp["macro_az"], "macro_elev": sp["macro_el"], "width": 2160, "height": 860, "samples": args.samples})
        render_jobs.append({"stl": str(fin_stl), "out": str(fin_hero), "mode": "hero", "width": 720, "height": 960, "samples": args.samples})

        results[aid] = {
            "raw_stl": str(sp["raw_stl"]), "raw_aud": str(raw_aud), "raw_hero": str(raw_hero), "raw_dir": str(rdir),
            "fin_stl": str(fin_stl), "fin_aud": str(fin_aud), "fin_hero": str(fin_hero), "fin_dir": str(wdir),
            "mask_png": str(mask_png), "telemetry": tel, "qa": qa, "concept": str(sp["concept"]),
            "part_zoom": sp["part_zoom"], "raw_label": sp["raw_label"],
        }

    t_r = time.perf_counter()
    print(f"\n[Cycles OPTIX] Rendering {len(render_jobs)} V4 Audit4P/Hero views (samples={min(44, args.samples)})...")
    render_v4_batch(render_jobs, samples=min(44, args.samples))
    print(f"[Cycles OPTIX] Done in {time.perf_counter() - t_r:.1f}s")

    for idx, (aid, info) in enumerate(results.items()):
        cp = Path(info["concept"])
        raw_diff = Path(info["raw_dir"]) / f"{info['raw_label']}_diff.jpg"
        fin_diff = Path(info["fin_dir"]) / f"{aid}_{args.tag}_diff.jpg"
        cv_raw = compare_stl_to_concept(Path(info["raw_stl"]), cp, out_diff_img=raw_diff, title=f"RAW {info['raw_label']}", allow_mirror_x=False)
        cv_fin = compare_stl_to_concept(Path(info["fin_stl"]), cp, out_diff_img=fin_diff, title=f"FINISHED {aid} {args.tag}", allow_mirror_x=False)
        info["cv_raw"] = cv_raw
        info["cv_fin"] = cv_fin
        print(
            f"  [CV {aid}] RAW IoU={cv_raw['silhouette_iou']:.2f}% (Ch={cv_raw['chamfer_dist_pct']:.2f}%) "
            f"-> FIN IoU={cv_fin['silhouette_iou']:.2f}% (Ch={cv_fin['chamfer_dist_pct']:.2f}%) | "
            f"delta={cv_fin['silhouette_iou'] - cv_raw['silhouette_iou']:+.2f}%"
        )

        # Blind Shuffled Before vs After Sheets (Full 4-panel + Macro!)
        ab_full = ab_root / f"{aid}_{args.tag}_BeforeAfter_Full_BlindAB.jpg"
        key_full = ab_root / f"{aid}_{args.tag}_BeforeAfter_Full_key.json"
        kf = compose_blind_ab_sheet(
            prev_audit_img=Path(info["raw_aud"]),
            curr_audit_img=Path(info["fin_aud"]),
            target_concept_img=cp,
            out_path=ab_full,
            prev_diff_img=raw_diff,
            curr_diff_img=fin_diff,
            seed=4100 + idx * 73 + int(args.strength * 100),
            key_out_path=key_full,
        )
        kf["prev_label"], kf["curr_label"] = info["raw_label"], f"{aid}_{args.tag}"
        key_full.write_text(json.dumps(kf, indent=2), encoding="utf-8")
        info["ab_full"] = str(ab_full)

        pname, zrng = info["part_zoom"]
        ab_mac = ab_root / f"{aid}_{args.tag}_BeforeAfter_Macro_BlindAB.jpg"
        key_mac = ab_root / f"{aid}_{args.tag}_BeforeAfter_Macro_key.json"
        km = compose_part_macro_blind_ab(
            part_name=pname,
            prev_audit_img=Path(info["raw_aud"]),
            curr_audit_img=Path(info["fin_aud"]),
            target_concept_img=cp,
            z_frac_range=zrng,
            out_path=ab_mac,
            seed=4500 + idx * 73 + int(args.strength * 100),
            key_out_path=key_mac,
        )
        km["prev_label"], km["curr_label"] = info["raw_label"], f"{aid}_{args.tag}"
        key_mac.write_text(json.dumps(km, indent=2), encoding="utf-8")
        info["ab_macro"] = str(ab_mac)

        meta_p = Path(info["fin_dir"]) / f"{aid}_{args.tag}_meta.json"
        meta_p.write_text(json.dumps(info, indent=2), encoding="utf-8")

    print("\n[DONE] Baseline finish experiment complete!")


if __name__ == "__main__":
    main()
