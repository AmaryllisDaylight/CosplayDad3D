#!/usr/bin/env python3
"""
AutoLab Round Runner — Sunna's Mischief Meteor Hammer (`R01`, `R02`, `R03`, ...)
================================================================================
Builds a parametric `HammerConfig` round via `hammer_engine.build_master_assembled`,
exports a watertight `0/0/0/1` STL on Google Drive, and runs the full objective
`AutoLabSession.evaluate_round(..., allow_mirror_x=False)` suite:
  - Watertight + surface-spike QA (`audit_prop_stl`)
  - Honest monochrome matte clay renders + 0° ortho clay + grazing close-up
  - Locked asymmetric Silhouette CV diff (`allow_mirror_x=False`)
  - Interior Relief CV diff (`compare_interior_relief`)
  - Error-Budget Bottleneck routing (`route_next_bottleneck`)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import cosplaydad  # noqa: F401
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hammer_engine import HammerConfig, build_master_assembled

DRIVE_ROOT = find_drive_root()
PROJECT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sunna_ZZZ_Weapon"
BLUEPRINT_IMG = PROJECT_DIR / "concepts" / "04_Sunna_Hammer_AI_Ortho_Side_v2_blueprint.jpg"
SESSION_DIR = PROJECT_DIR / "autolab_hammer_session"
ASSET_ID = "Sunna_Mischief_Meteor_Hammer"


def get_round_config(round_id: str) -> HammerConfig:
    """Named evolutionary round configurations for honest iterative AutoLab refinement."""
    r = round_id.upper()
    if r == "R01":
        # Baseline clean parametric architecture (simple 3-lobe wing, basic smooth bands, baseline proportions)
        return HammerConfig(
            wing_4step_feathers=False,
            enable_surface_grooves=False,
            bow_puffy_detail=False,
            device_screen_detail=False,
            charm_face_detail=False,
            checker_relief_mm=1.2,
            puff_relief_mm=2.5,
            collar_scallop_amp=4.0,
            neck_scallop_amp=2.0,
            charm_pleat_amp=0.5,
        )
    elif r == "R02":
        # Targeted Stage 1+2+3 upgrade driven directly by R01 Silhouette + Interior Diff:
        # - Full 4-step swept angel wing filling upper-right/lower-right RED + sculpted feather flutes
        # - Centered crisp high-relief PUFF typography (puff_x_center=86, zero overlap with pink rear cap!)
        # - Wider chunky mint horn flares (+8mm base) + full mint ring rim
        # - Proud puffy twin top bows + fuller neck collar + mini-device screen/cat-icon/top-bow
        # - Stouter twin-disc pink roller pommel + open pierced eyelet void + fuller Bubblegum cat charm!
        return HammerConfig(
            mint_ring_x_front=-236.0,
            mint_ring_x_back=-171.0,
            mint_ring_r_outer=107.0,
            horn_base_half_w=42.0,
            horn_blend_power=1.45,
            collar_scallop_amp=7.5,
            barrel_r_mid=111.0,
            checker_relief_mm=2.4,
            enable_surface_grooves=True,
            groove_depth_mm=1.9,
            wing_4step_feathers=True,
            wing_feather_valleys=True,
            puff_font_height_mm=48.0,
            puff_relief_mm=4.6,
            puff_angle_deg=27.0,
            puff_x_center=86.0,
            puff_z_center=926.0,
            bow_puffy_detail=True,
            bow_z_lift=14.0,
            bow_height_mm=18.0,
            bow_length_mm=44.0,
            neck_r_top=46.0,
            neck_r_bot=39.0,
            neck_scallop_amp=4.0,
            device_w_x=50.5,
            device_w_y=46.0,
            device_screen_detail=True,
            device_top_bow=True,
            pommel_half_y=27.0,
            pommel_disc_r=26.5,
            pommel_rim_recess=4.2,
            charm_open_eyelet=True,
            charm_skirt_r_bot=22.5,
            charm_head_rx=23.0,
            charm_head_ry=20.0,
            charm_head_rz=19.0,
            charm_ear_tip_z=82.0,
            charm_face_detail=True,
            charm_pleat_amp=1.7,
        )
    elif r == "R03":
        # Stage 2+3+4 surgical upgrade driven directly by BOTH Flash & Pro D01 blind critiques:
        # - Crisp machined stepped 4-plume wing with deep V-notches & +14mm outward rear sweep flare
        # - Crisp raised wavy squiggle + diagonal pastel sash bands & sharper 2.8mm checkerboard blocks
        # - Pixel-aligned bold PUFF relief (x=92, z=930, 29.5 deg, 5.4mm proud machined bevel)
        # - Thicker torus bead & deeper 9mm medallion on pink rear cap
        # - Distinct well-separated puffy top bows (-94 & -40 mm, 20mm proud)
        # - Crisp collar undercut groove, bolder 3.2mm triple downward chevrons, chunkier mini-device,
        #   cleaner twin-disc pommel recess, and sharper Bubblegum cat face + waist collar + deep skirt pleats!
        return HammerConfig(
            mint_ring_x_front=-236.0,
            mint_ring_x_back=-171.0,
            mint_ring_r_outer=107.5,
            horn_base_half_w=43.0,
            horn_blend_power=1.42,
            collar_scallop_amp=8.0,
            barrel_r_mid=111.5,
            checker_relief_mm=2.8,
            enable_surface_grooves=True,
            groove_depth_mm=1.6,
            raised_sash_ribbons=True,
            rear_cap_x_back=210.0,
            rear_cap_r_outer=104.0,
            rear_cap_medallion_depth=9.0,
            wing_4step_feathers=True,
            wing_feather_valleys=False,
            wing_machined_r03=True,
            wing_thickness_mm=22.0,
            puff_font_height_mm=49.0,
            puff_relief_mm=5.4,
            puff_angle_deg=29.5,
            puff_x_center=92.0,
            puff_z_center=930.0,
            bow_puffy_detail=True,
            bow_x_left=-94.0,
            bow_x_right=-40.0,
            bow_z_lift=16.0,
            bow_height_mm=20.0,
            bow_length_mm=46.0,
            bow_width_mm=25.0,
            neck_r_top=46.0,
            neck_r_bot=39.5,
            neck_scallop_amp=4.4,
            crisp_collar_undercuts=True,
            chevron_relief_mm=3.2,
            device_w_x=52.0,
            device_w_y=48.0,
            device_h_z=70.0,
            device_screen_detail=True,
            device_top_bow=True,
            staff_text_relief_mm=0.0,  # Keep lower shaft ultra-clean in clay (Pro flagged stray lower-shaft bump!)
            pommel_half_y=27.5,
            pommel_disc_r=27.0,
            pommel_rim_recess=5.5,
            charm_open_eyelet=True,
            charm_skirt_r_bot=23.0,
            charm_head_rx=23.5,
            charm_head_ry=20.5,
            charm_head_rz=19.5,
            charm_ear_tip_z=83.0,
            charm_face_detail=True,
            charm_pleat_amp=2.4,
        )
    elif r == "R04":
        # Final surgical polish driven directly by BOTH Flash & Pro D02 critiques:
        # - Replace cog-like sphere studs on black collar & mint waist cuff with smooth sinusoidal anime wave collars!
        # - Lift & cantilever the 4-plume PUFF wing boldly past the pink rear cap (+22mm flare, deep open V-notches!)
        # - Plumper, softer rounded mint horn tips (horn_tip_round_r=12.5mm, wider root)
        # - Bolder top bows & sharper 3.8mm triple downward chevrons + cleaner recessed mini-device
        return HammerConfig(
            mint_ring_x_front=-236.0,
            mint_ring_x_back=-171.0,
            mint_ring_r_outer=108.0,
            horn_base_half_w=46.0,
            horn_tip_round_r=12.5,
            horn_blend_power=1.35,
            smooth_wave_collars_r04=True,
            collar_scallop_count=10,
            barrel_r_mid=111.5,
            checker_relief_mm=3.0,
            enable_surface_grooves=True,
            groove_depth_mm=1.6,
            raised_sash_ribbons=True,
            rear_cap_x_back=210.0,
            rear_cap_r_outer=104.5,
            rear_cap_medallion_depth=9.5,
            wing_4step_feathers=True,
            wing_feather_valleys=False,
            wing_machined_r03=True,
            wing_thickness_mm=24.0,
            puff_font_height_mm=50.0,
            puff_relief_mm=5.8,
            puff_angle_deg=29.0,
            puff_x_center=98.0,
            puff_z_center=932.0,
            bow_puffy_detail=True,
            bow_x_left=-94.0,
            bow_x_right=-40.0,
            bow_z_lift=19.0,
            bow_height_mm=22.0,
            bow_length_mm=48.0,
            bow_width_mm=27.0,
            neck_r_top=46.0,
            neck_r_bot=39.5,
            crisp_collar_undercuts=True,
            chevron_relief_mm=3.8,
            device_w_x=53.0,
            device_w_y=48.0,
            device_h_z=70.0,
            device_screen_detail=True,
            device_top_bow=True,
            staff_text_relief_mm=0.0,
            pommel_half_y=27.5,
            pommel_disc_r=27.0,
            pommel_rim_recess=5.8,
            charm_open_eyelet=True,
            charm_skirt_r_bot=23.0,
            charm_head_rx=23.5,
            charm_head_ry=20.5,
            charm_head_rz=19.5,
            charm_ear_tip_z=83.0,
            charm_face_detail=True,
            charm_pleat_amp=2.5,
        )
    raise ValueError(f"Unknown round_id: {round_id}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("round_id", help="Round ID (R01, R02, R03, ...)")
    ap.add_argument("--samples", type=int, default=32, help="Blender Cycles studio render samples")
    ap.add_argument("--record-baseline", action="store_true", help="Record this round as AutoLab baseline in ledger")
    ap.add_argument("--config-json", type=Path, default=None, help="Optional JSON overrides for HammerConfig")
    args = ap.parse_args()

    cfg = get_round_config(args.round_id)
    if args.config_json and args.config_json.is_file():
        overrides = json.loads(args.config_json.read_text(encoding="utf-8"))
        for k, v in overrides.items():
            if hasattr(cfg, k):
                setattr(cfg, k, v)

    sess = AutoLabSession(
        session_dir=SESSION_DIR,
        asset_id=ASSET_ID,
        concept_img=BLUEPRINT_IMG,
        domain="weapon",
        target_height_mm=cfg.total_height_mm,
    )
    sess.extract_blueprint()

    rdir = sess.round_dir(args.round_id)
    (rdir / "config.json").write_text(json.dumps(cfg.to_dict(), indent=2), encoding="utf-8")

    t0 = time.time()
    print(f"=== Building {ASSET_ID} {args.round_id} via pure analytical manifold3d ===")
    master = build_master_assembled(cfg)
    stl_path = rdir / f"{ASSET_ID}_{args.round_id}.stl"
    export_watertight_stl(master, stl_path, keep_largest_island=True, max_tris=420_000, ground_z=True, center_xy=False)
    print(f"Built & exported {stl_path.name} in {time.time() - t0:.1f}s")

    print(f"=== Evaluating {args.round_id} (QA + Blender Studio Clay + Locked Asymmetric CV Diff) ===")
    metrics = sess.evaluate_round(
        args.round_id,
        stl_path,
        render_samples=args.samples,
        allow_mirror_x=False,  # Asymmetric hammer: mint striking cap LEFT (-X), pink rear cap RIGHT (+X)!
    )

    qa = metrics["qa"]
    print(f"\n--- {args.round_id} OBJECTIVE SUMMARY ---")
    print(f"  Watertight : closed={qa.get('is_closed_manifold')} | open={qa.get('open_edges')} | nonman={qa.get('nonmanifold_edges')} | islands={qa.get('islands')}")
    print(f"  Surface    : clean={qa.get('surface_clean')} | cliff_area_pct={qa.get('cliff_area_pct')}%")
    print(f"  Silhouette : IoU={metrics.get('silhouette_iou')}% | Outer={metrics.get('outer_envelope_iou')}% | Chamfer={metrics.get('chamfer_dist_pct')}% | MirroredX={metrics.get('mirrored_x')}")
    print(f"  Interior   : composite={metrics.get('composite_interior_score')}% | relief_contrast={metrics.get('relief_contrast')}")
    print(f"  Bottleneck : {metrics.get('bottleneck')}")
    print(f"  Audit Sheet: {metrics.get('audit_sheet')}")
    print(f"  Sil Diff   : {metrics.get('diff_sil')}")
    print(f"  Int Diff   : {metrics.get('diff_interior')}")

    if args.record_baseline:
        sess.record_baseline(
            args.round_id,
            metrics,
            technique="analytical_manifold3d_baseline",
            hypothesis="Initial pure-parametric coaxial spline-revolved & wrapped-wing baseline of Sunna's Mischief Meteor Hammer",
        )
        print(f"Recorded {args.round_id} as BASELINE in {sess.ledger.path}")


if __name__ == "__main__":
    main()
