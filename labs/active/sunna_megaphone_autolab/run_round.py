#!/usr/bin/env python3
"""
AutoLab Round Runner — MW_315 Sunna's Multi-Function Megaphone (`R01`, `R02`, `R03`, ...)
=========================================================================================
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
from megaphone_engine import MegaphoneConfig, build_master_assembled

DRIVE_ROOT = find_drive_root()
PROJECT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sunna_ZZZ_Weapon"
BLUEPRINT_IMG = PROJECT_DIR / "concepts" / "02_Sunna_Megaphone_AI_Ortho_Side_v6_blueprint.jpg"
SESSION_DIR = PROJECT_DIR / "autolab_megaphone_session"
ASSET_ID = "MW_315_Sunna_Megaphone"


def get_round_config(round_id: str) -> MegaphoneConfig:
    r = round_id.upper()
    if r == "R01":
        # Baseline clean parametric architecture (basic smooth bows, simpler controls)
        return MegaphoneConfig(
            enable_horn_staff_text=False,
            inner_barrel_vents=False,
            enable_side_micro_details=False,
            enable_left_cb_band=False,
            grip_finger_grooves=False,
            grip_stipple_panels=False,
            bow_polka_dots=False,
            bow_ribbon_tails=False,
            rear_flute_depth=1.4,
        )
    elif r == "R02":
        # Full canon micro-detail & silhouette surgery upgrade (tuned after inspecting R01 diff!)
        return MegaphoneConfig(
            enable_horn_staff_text=True,
            inner_barrel_vents=True,
            enable_side_micro_details=True,
            enable_left_cb_band=True,
            grip_finger_grooves=True,
            grip_stipple_panels=True,
            bow_polka_dots=True,
            bow_ribbon_tails=True,
            rear_flute_depth=2.8,
        )
    elif r == "R03":
        # Surgical Stage 1+2+3 upgrade driven directly by R02 Silhouette Diff & D01 blind critiques:
        # - Lock pistol grip ergonomic backward cant (+13mm rear sweep + curved backstrap & aligned lanyard loop)
        # - Extend slanted horn rim (+5mm forward, steeper 0.43 slant, 87mm rim) & lift STAFF. +12mm off bottom edge
        # - Softly Chaikin-curved plush folded bows moved cleanly onto exact upper-front & upper-rear corners
        #   with hidden recessed cylinder mounts (eliminating blocky under-bow stems & Q4 overshoot!)
        return MegaphoneConfig(
            horn_x_front_center=-137.0,
            horn_slant_slope=0.43,
            horn_r_rim=87.0,
            horn_flare_power=2.10,
            staff_text_relief_mm=1.9,
            staff_x_pos_mm=-116.0,
            staff_z_offset_mm=-10.0,
            enable_horn_staff_text=True,
            inner_barrel_vents=True,
            enable_side_micro_details=True,
            enable_left_cb_band=True,
            grip_x_top=78.0,
            grip_x_bot=109.0,
            grip_z_bot=4.0,
            grip_width_x=31.0,
            grip_finger_grooves=True,
            grip_stipple_panels=True,
            trigger_x=52.0,
            trigger_z=54.0,
            lanyard_x=124.0,
            lanyard_z=11.0,
            bow_polka_dots=True,
            bow_ribbon_tails=True,
            bow_soft_sculpted_r03=True,
            rear_flute_depth=3.0,
        )
    elif r == "R04":
        # Surgical Stage 1+2+3 convergence lock driven directly by BOTH Flash & Pro D02 critiques of R02:
        # - Mathematically fixed Ry-sign bow tilts: top-front (+16° @ X=-16,Z=179) & top-rear (-22° @ X=103,Z=178)
        #   wipe out BOTH blue vertical spikes & fill BOTH outer red ear wedges simultaneously!
        # - Crisp pinched-crease plush bows + clean lower-rear butterfly bow w/ open under-barrel void (`box_z_bot=72`)
        # - Extended flared horn (`horn_x_front_center=-140.5, slope=0.45, r_rim=88.5, flare=1.95`) kills front red crescent
        # - Fuller locked grip (`grip_x_top=73, grip_x_bot=92.5, width=33.5`) + compact curved red trigger blade
        # - Smooth beveled rotary dial w/ notch + deeper 5.4 mm 1.18x angel-winged heart & halo relief
        return MegaphoneConfig(
            horn_x_front_center=-140.5,
            horn_slant_slope=0.45,
            horn_r_rim=88.5,
            horn_flare_power=1.95,
            staff_text_relief_mm=2.2,
            staff_x_pos_mm=-118.0,
            staff_z_offset_mm=-10.0,
            enable_horn_staff_text=True,
            inner_barrel_vents=True,
            box_z_bot=72.0,
            enable_side_micro_details=True,
            enable_left_cb_band=True,
            grip_x_top=73.0,
            grip_z_top=75.0,
            grip_x_bot=92.5,
            grip_z_bot=4.0,
            grip_width_x=33.5,
            grip_finger_grooves=True,
            grip_stipple_panels=True,
            trigger_x=53.0,
            trigger_z=62.0,
            lanyard_x=106.0,
            lanyard_z=13.0,
            bow_polka_dots=True,
            bow_ribbon_tails=True,
            bow_soft_sculpted_r03=True,
            r04_precision_lock=True,
            rear_flute_depth=3.0,
        )
    elif r == "R05":
        # Breakthrough collector-prop lock driven directly by R04_diff_sil.jpg + BOTH Pro & Flash D03 critiques:
        # - TRUE 3D hollow-loop folded satin bows w/ pinched gather pleats at exact full-height crests!
        # - Extended flared slanted horn (-144mm, r=90mm) w/ refined conformal 1.25mm STAFF. lettering
        # - Full ergonomic pistol grip (width=37mm, x_bot=95.5) + right-aligned compact lanyard eyelet (117.5, 12.5)
        # - Sleek compact red curved trigger + smooth beveled rotary dial + crisp enlarged winged-heart & halo
        return MegaphoneConfig(
            horn_x_front_center=-144.0,
            horn_slant_slope=0.45,
            horn_r_rim=90.0,
            horn_flare_power=1.92,
            staff_text_relief_mm=1.25,
            staff_x_pos_mm=-120.0,
            staff_z_offset_mm=-10.0,
            enable_horn_staff_text=True,
            inner_barrel_vents=True,
            box_z_bot=72.0,
            enable_side_micro_details=True,
            enable_left_cb_band=True,
            grip_x_top=75.5,
            grip_z_top=74.0,
            grip_x_bot=95.5,
            grip_z_bot=4.0,
            grip_width_x=37.0,
            grip_finger_grooves=True,
            grip_stipple_panels=True,
            trigger_x=52.0,
            trigger_z=62.0,
            lanyard_x=117.5,
            lanyard_z=12.5,
            bow_polka_dots=True,
            bow_ribbon_tails=True,
            bow_soft_sculpted_r03=True,
            r04_precision_lock=True,
            r05_plush_ribbon_lock=True,
            rear_flute_depth=3.0,
        )
    raise ValueError(f"Unknown round_id: {round_id}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("round_id")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--record-baseline", action="store_true")
    args = ap.parse_args()

    cfg = get_round_config(args.round_id)
    sess = AutoLabSession(
        session_dir=SESSION_DIR,
        asset_id=ASSET_ID,
        concept_img=BLUEPRINT_IMG,
        domain="weapon",
        target_height_mm=cfg.target_height_mm,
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

    metrics = sess.evaluate_round(
        args.round_id,
        stl_path,
        render_samples=args.samples,
        allow_mirror_x=False,  # Strictly asymmetric: slanted horn LEFT (-X), rear cylinder RIGHT (+X)!
    )
    qa = metrics["qa"]
    print(f"\n--- {args.round_id} OBJECTIVE SUMMARY ---")
    print(f"  Watertight : closed={qa.get('is_closed_manifold')} | open={qa.get('open_edges')} | nonman={qa.get('nonmanifold_edges')} | islands={qa.get('islands')}")
    print(f"  Surface    : clean={qa.get('surface_clean')} | cliff_area_pct={qa.get('cliff_area_pct')}%")
    print(f"  Silhouette : IoU={metrics.get('silhouette_iou')}% | Outer={metrics.get('outer_envelope_iou')}% | Chamfer={metrics.get('chamfer_dist_pct')}% | MirroredX={metrics.get('mirrored_x')}")
    print(f"  Interior   : composite={metrics.get('composite_interior_score')}% | relief_contrast={metrics.get('relief_contrast')}")
    print(f"  Bottleneck : {metrics.get('bottleneck')}")

    if args.record_baseline:
        sess.record_baseline(
            args.round_id,
            metrics,
            technique="analytical_megaphone_baseline",
            hypothesis="Initial pure-parametric slanted-horn, rounded-chassis, ergonomic grip & bow baseline of MW_315 Sunna Megaphone",
        )
        print(f"Recorded {args.round_id} as BASELINE in {sess.ledger.path}")


if __name__ == "__main__":
    main()
