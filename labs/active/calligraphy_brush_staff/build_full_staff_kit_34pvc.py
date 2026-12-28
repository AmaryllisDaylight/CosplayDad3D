#!/usr/bin/env python3
"""
3/4-Inch Schedule 40 PVC Edition — 1500 mm (60") Cosplay Calligraphy Brush Staff
================================================================================
Lab Sprint: `labs/active/calligraphy_brush_staff/build_full_staff_kit_34pvc.py`

Sibling pro-cosplayer edition leaving `04_Print_Ready_1500mm_Kit` (1/2" dowel)
100% untouched! Saves all outputs into a dedicated Drive folder:
  `G:/My Drive/!cosplaydad3d/05_Concept_Vault_And_Lookbooks/AutoLab_Calligraphy_Brush_Staff/05_Print_Ready_1500mm_34PVC_Kit/`

Hardware Architecture (Zero Printed Center Shaft Seams!):
  - Uses ONE continuous piece of standard hardware-store **3/4" Schedule 40 PVC pipe**
    (ASTM D1785: `1.050"` = `26.67 mm` OD, `0.824"` = `20.93 mm` ID), cut to **`1086 mm` (`42.75"`)**:
      * Bottom `58 mm` (`2.3"`) locks into `01_Pommel_Finial_34PVC` via a **Dual-Wall Annular Socket**
        (`Ø27.25 mm` outer socket + `Ø20.30 mm` concentric internal core plug gripping BOTH the outside
        and inside of the PVC pipe simultaneously — zero overhangs on PEI, `>= 4.1 mm` outer walls!).
      * Middle **`756 mm` (`29.75"`)** serves as the visible, completely seamless painted handle shaft!
      * Top **`272 mm` (`10.7"`)** runs continuously through `02_Head_LowerRibbons_34PVC` (`138 mm`)
        and deep into `03_Ferrule_RibbonCollar_34PVC` (`134 mm`, terminating inside the solid lower
        bristle core with a `45°` self-supporting conical roof — `>= 4.1 mm` radial wall everywhere!).
  - **Only 8 printed parts total** (vs 15 on the 1/2" dowel version — zero center-shaft sanding seams!):
      1. `01_Pommel_Finial_34PVC.stl`      (Z=0..244 mm, upside-down on flat base, dual-wall 3/4" PVC socket)
      2. `02_Head_LowerRibbons_34PVC.stl`  (Z=1000..1138 mm, chamfered entry cuff + lower silk ribbons)
      3. `03_Ferrule_RibbonCollar_34PVC.stl` (Z=1138..1318 mm, ferrule + hero collar + crest fin + blind PVC socket)
      4. `04_Bristle_UpperTip.stl`         (Z=1318..1500 mm, zero-support tip + 26 mm COSPLAY/DAD 3D Shield)
      5. `05A/B_Ring_Upper_HalfA/B.stl`    (2 flat zero-support keyed snap-in halves, OD 51 / ID 33 / H 14.6 mm)
      6. `06A/B_Ring_Lower_HalfA/B.stl`    (2 flat zero-support keyed snap-in halves, OD 50 / ID 32 / H 14.6 mm)
  - Packs native 2-plate Bambu Studio `.3mf` + runs mandatory `cd3d qa` + renders 60" PVC Hero Sheet!

Usage:
    python labs/active/calligraphy_brush_staff/build_full_staff_kit_34pvc.py
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, Tuple

import cosplaydad  # noqa: F401
import manifold3d as mf
import numpy as np

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import build_brush_head as bh
import build_full_staff_kit as base_kit
import build_pommel as bp

from cosplaydad.cad.geom_utils import batch_union
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.pack_3mf import PLATE_PRESETS, pack_plates
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root

DRIVE_ROOT = find_drive_root()
LAB_DRIVE_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Calligraphy_Brush_Staff"
KIT_DIR = LAB_DRIVE_DIR / "05_Print_Ready_1500mm_34PVC_Kit"
STL_DIR = KIT_DIR / "STLs"

# Exact ASTM D1785 3/4" Schedule 40 PVC Pipe Dimensions & Goldilocks Clearances
PVC_OD_MM = 26.67        # 1.050" exact standard OD
PVC_ID_MM = 20.93        # 0.824" exact standard ID
PVC_SOCK_D = 27.25       # +0.29 mm radial slip/epoxy fit over 26.67 mm OD
PVC_SOCK_R = 0.5 * PVC_SOCK_D
PVC_PLUG_D = 20.30       # -0.315 mm radial slip/epoxy fit inside 20.93 mm ID
PVC_PLUG_R = 0.5 * PVC_PLUG_D
COLLAR_OUT_R = 17.80     # Ø35.6 mm reinforced sleeve -> 4.18 mm solid wall around Ø27.25 socket!

# Full Staff Vertical Layout (exact 1500.0 mm = 59.06")
TOTAL_HEIGHT_MM = 1500.0
POMMEL_CUT_Z = 244.0     # Pommel Finial spans Z = 0..244 mm (fits 256 mm Z bed easily!)
PVC_Z_BOT = 186.0        # 58.0 mm (2.3") deep dual-wall annular socket inside Pommel!
HEAD_ENTRY_Z = 1000.0    # Brush Head lower collar begins right at lower ribbon tail (Z_local ~ 37.4 mm)
HEAD_MID_SPLIT_Z = 1138.0
HEAD_TIP_SPLIT_Z = 1318.0
PVC_Z_TOP = 1272.0       # 272.0 mm (10.7") deep continuous PVC engagement across Parts 02 + 03!
PVC_CUT_LEN_MM = PVC_Z_TOP - PVC_Z_BOT  # 1086.0 mm = 42.76 inches!


def build_chamfered_collar_sleeve(z_entry: float, z_far: float, r_entry: float, r_body: float, chamfer_len: float = 10.0) -> mf.Manifold:
    """
    Build a sleek tapered reinforcing collar sleeve (45-deg chamfered entry lip transitioning
    from near-pipe diameter `r_entry` to full `r_body = 17.8 mm` wall reinforcement).
    Supports both ascending (`z_far > z_entry`, Brush Head) and descending (`z_far < z_entry`, Pommel).
    """
    if z_far > z_entry:
        # Ascending: chamfer from z_entry..z_entry+chamfer_len, body to z_far
        c1 = mf.Manifold.cylinder(chamfer_len, r_entry, r_body, 96).translate([0.0, 0.0, z_entry])
        c2 = mf.Manifold.cylinder(z_far - (z_entry + chamfer_len) + 0.2, r_body, r_body, 96).translate([0.0, 0.0, z_entry + chamfer_len - 0.1])
        return batch_union([c1, c2])
    else:
        # Descending: entry at top z_entry, chamfer down chamfer_len, body down to z_far
        c1 = mf.Manifold.cylinder(chamfer_len, r_body, r_entry, 96).translate([0.0, 0.0, z_entry - chamfer_len])
        c2 = mf.Manifold.cylinder((z_entry - chamfer_len) - z_far + 0.2, r_body, r_body, 96).translate([0.0, 0.0, z_far - 0.1])
        return batch_union([c1, c2])


def build_pvc_annular_socket_cutter(z_entry: float, z_bottom: float, r_outer: float, r_inner_plug: float) -> mf.Manifold:
    """
    Create the annular cutter for `01_Pommel_Finial_34PVC` (`z_entry = 244`, `z_bottom = 186`):
      - Cuts a crisp annular sleeve between `r_inner_plug` (10.15 mm) and `r_outer` (13.625 mm)
        with a 45-deg self-supporting conical roof at `z_bottom` (which points UP when flipped
        upside-down on PEI -> 100% zero-support internal dual-wall grip!).
      - Also adds a subtle 1.0 mm entry lead-in bevel at `z_entry` so the 3/4" PVC slides in smoothly!
    """
    h = z_entry - z_bottom
    # Outer cylinder from z_bottom..z_entry+1
    outer = mf.Manifold.cylinder(h + 1.0, r_outer, r_outer, 96).translate([0.0, 0.0, z_bottom])
    # 45-deg conical roof at z_bottom (pointing down in world = UP on flipped print bed!)
    roof_h = (r_outer - r_inner_plug) * 1.05
    roof = mf.Manifold.cylinder(roof_h, r_inner_plug + 0.4, r_outer, 96).translate([0.0, 0.0, z_bottom - roof_h + 0.05])
    # Entry chamfer flare at z_entry
    flare = mf.Manifold.cylinder(1.5, r_outer, r_outer + 0.9, 96).translate([0.0, 0.0, z_entry - 1.4])
    outer_tot = batch_union([outer, roof, flare])

    # Preserve the solid concentric inner plug (`r_inner_plug`) right through the center!
    # Taper top 2 mm of plug slightly at z_entry for easy PVC insertion!
    plug_body = mf.Manifold.cylinder(h - 2.0 + 4.0, r_inner_plug, r_inner_plug, 72).translate([0.0, 0.0, z_bottom - 4.0])
    plug_tip = mf.Manifold.cylinder(2.2, r_inner_plug, r_inner_plug - 0.7, 72).translate([0.0, 0.0, z_entry - 2.1])
    plug = batch_union([plug_body, plug_tip])

    return outer_tot - plug


def make_pvc_joint_rabbet_key(z_plane: float, r_in: float, r_mid: float, height: float, clearance: float = 0.0) -> mf.Manifold:
    """
    Crisp annular rabbet step with asymmetric D-key lug at +X for indexing
    `02_Head_LowerRibbons_34PVC` <-> `03_Ferrule_RibbonCollar_34PVC` around the Ø27.25 mm PVC bore!
    """
    n = 48
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    r_out = r_mid + clearance
    pts = []
    for a in ang:
        # Subtle D-key alignment bump on +X side (tucked inside right ribbon mass!)
        rad = r_out + (1.4 if math.cos(a) > 0.78 else 0.0)
        pts.append((rad * math.cos(a), rad * math.sin(a)))

    h = height + (0.6 if clearance > 0 else 0.0)
    cs = mf.CrossSection([pts])
    boss = mf.Manifold.extrude(cs, h)

    if clearance > 0.0:
        # 45-deg self-supporting ceiling taper into the PVC bore!
        roof_h = max(2.2, (r_out + 1.5 - r_in) * 1.05)
        roof = mf.Manifold.cylinder(roof_h, r_out + 1.6, r_in - 0.2, 48).translate([0.0, 0.0, h - 0.05])
        boss = boss + roof

    # Subtract center PVC bore
    bore = mf.Manifold.cylinder(h + 8.0, max(1.0, r_in - 0.2), max(1.0, r_in - 0.2), 72).translate([0.0, 0.0, -2.0])
    return (boss - bore).translate([0.0, 0.0, z_plane])


def build_34pvc_staff_kit() -> Dict[str, Any]:
    t0 = time.time()
    STL_DIR.mkdir(parents=True, exist_ok=True)
    print("=== Building 3/4-Inch Schedule 40 PVC Edition — 1500 mm (60\") Calligraphy Brush Staff ===")

    # 1. Build Official Riot-Verified Champions: Pommel R06 + Head R08!
    p_cfg = bp.get_pommel_config("R06")
    p_cfg.include_dowel_bore = False
    p_asm = bp.build_pommel_assembly(p_cfg)
    p_bb = p_asm["pommel_body"].bounding_box()
    z_p_shift = -p_bb[2]
    pommel_raw = p_asm["pommel_body"].translate([0.0, 0.0, z_p_shift])
    ring1_posed = p_asm["ring1"].translate([0.0, 0.0, z_p_shift])
    ring2_posed = p_asm["ring2"].translate([0.0, 0.0, z_p_shift])

    h_cfg = bh.get_head_config("R08")
    h_cfg.include_dowel_bore = False
    head_raw = bh.build_brush_head_manifold(h_cfg)
    h_bb = head_raw.bounding_box()
    head_h_actual = h_bb[5] - h_bb[2]
    head_positioned = head_raw.translate([0.0, 0.0, TOTAL_HEIGHT_MM - head_h_actual])

    # 2. Reinforce PVC Entry Collars (`>= 4.18 mm` rock-solid wall around Ø27.25 mm socket!)
    # 2a. Pommel sleeve reinforcement: Z = 184..244 mm blending cleanly into bevel shoulder
    pommel_collar = build_chamfered_collar_sleeve(
        z_entry=POMMEL_CUT_Z, z_far=PVC_Z_BOT - 4.0, r_entry=15.6, r_body=COLLAR_OUT_R, chamfer_len=8.0
    )
    pommel_reinforced = batch_union([pommel_raw, pommel_collar])

    # 2b. Head lower collar reinforcement: Z = 1000..1152 mm (sleek chamfered entry lip into lower ribbons -> ferrule)
    head_collar = build_chamfered_collar_sleeve(
        z_entry=HEAD_ENTRY_Z, z_far=HEAD_MID_SPLIT_Z + 14.0, r_entry=15.6, r_body=COLLAR_OUT_R, chamfer_len=9.0
    )
    head_reinforced = batch_union([head_positioned, head_collar])

    # 3. Build Full 1500 mm Assembled Hero Visual (with visual 3/4" Sch 40 PVC pipe shown in position!)
    pvc_pipe_visual = mf.Manifold.cylinder(
        height=PVC_CUT_LEN_MM,
        radius_low=0.5 * PVC_OD_MM,
        radius_high=0.5 * PVC_OD_MM,
        circular_segments=96,
    ).translate([0.0, 0.0, PVC_Z_BOT])

    pommel_vis = base_kit.slice_z_slab(pommel_reinforced, 0.0, POMMEL_CUT_Z)
    head_vis = base_kit.slice_z_slab(head_reinforced, HEAD_ENTRY_Z, TOTAL_HEIGHT_MM)
    full_hero = batch_union([pommel_vis, pvc_pipe_visual, head_vis, ring1_posed, ring2_posed])
    hero_stl = KIT_DIR / "CalligraphyBrush_34PVC_1500mm_AssembledHero.stl"
    export_binary_stl_from_manifold(full_hero, hero_stl, keep_largest_island=False)
    hbb = full_hero.bounding_box()
    print(
        f"Full 1500 mm 3/4\" PVC Hero built: dims=({hbb[3]-hbb[0]:.1f} x {hbb[4]-hbb[1]:.1f} x {hbb[5]-hbb[2]:.1f} mm) | "
        f"PVC pipe cut length = {PVC_CUT_LEN_MM:.1f} mm ({PVC_CUT_LEN_MM/25.4:.2f}\")"
    )

    # 4. Carve Precision 3/4" Sch 40 PVC Sockets & Keyed Joints!
    # 4a. `01_Pommel_Finial_34PVC` (Z = 0..244 mm): Dual-wall annular socket (OD 27.25 + ID 20.30 plug!)
    pommel_part = base_kit.slice_z_slab(pommel_reinforced, 0.0, POMMEL_CUT_Z)
    pommel_sock = build_pvc_annular_socket_cutter(
        z_entry=POMMEL_CUT_Z, z_bottom=PVC_Z_BOT, r_outer=PVC_SOCK_R, r_inner_plug=PVC_PLUG_R
    )
    pommel_part = pommel_part - pommel_sock

    # 4b. Brush Head PVC Socket (`Z = 999..1272 mm` + 45-deg self-supporting conical roof at top!)
    pvc_head_bore = mf.Manifold.cylinder(
        height=(PVC_Z_TOP - HEAD_ENTRY_Z) + 2.0,
        radius_low=PVC_SOCK_R,
        radius_high=PVC_SOCK_R,
        circular_segments=96,
    ).translate([0.0, 0.0, HEAD_ENTRY_Z - 1.5])
    # 45-deg self-supporting conical roof inside blind socket ceiling (zero internal support needed!)
    pvc_roof = mf.Manifold.cylinder(
        height=PVC_SOCK_R * 1.05,
        radius_low=PVC_SOCK_R,
        radius_high=0.4,
        circular_segments=96,
    ).translate([0.0, 0.0, PVC_Z_TOP - 0.1])
    # Entry lead-in bevel at HEAD_ENTRY_Z
    pvc_entry_bevel = mf.Manifold.cylinder(
        height=1.8,
        radius_low=PVC_SOCK_R + 0.9,
        radius_high=PVC_SOCK_R,
        circular_segments=96,
    ).translate([0.0, 0.0, HEAD_ENTRY_Z - 0.2])
    head_bored = head_reinforced - batch_union([pvc_head_bore, pvc_roof, pvc_entry_bevel])

    # Slice Brush Head into 3 clean Bambu-ready segments:
    p_low = base_kit.slice_z_slab(head_bored, HEAD_ENTRY_Z, HEAD_MID_SPLIT_Z)
    p_mid = base_kit.slice_z_slab(head_bored, HEAD_MID_SPLIT_Z, HEAD_TIP_SPLIT_Z)
    p_tip = base_kit.slice_z_slab(head_bored, HEAD_TIP_SPLIT_Z, TOTAL_HEIGHT_MM)

    # Anti-rotation D-key rabbet between `02_Head_LowerRibbons_34PVC` and `03_Ferrule_RibbonCollar_34PVC`
    male_rab = make_pvc_joint_rabbet_key(HEAD_MID_SPLIT_Z, PVC_SOCK_R, 15.6, 5.5, clearance=0.0)
    fem_rab = make_pvc_joint_rabbet_key(HEAD_MID_SPLIT_Z, PVC_SOCK_R, 15.6, 5.9, clearance=0.30)
    p_low = p_low + male_rab
    p_mid = p_mid - fem_rab

    # Dual asymmetric alignment pins between `03_Ferrule_RibbonCollar_34PVC` and `04_Bristle_UpperTip`
    male_pins = base_kit.make_dual_dowel_pin_pair(HEAD_TIP_SPLIT_Z, x_offset=30.0, pin_r=4.6, pin_h=7.5, clearance=0.0)
    fem_socks = base_kit.make_dual_dowel_pin_pair(HEAD_TIP_SPLIT_Z, x_offset=30.0, pin_r=4.6, pin_h=8.0, clearance=0.30)
    p_mid = p_mid + male_pins
    p_tip = p_tip - fem_socks

    # 5. Orient flat on Z=0 PEI & stamp official 26 mm COSPLAY / DAD 3D Shield on Bristle Tip underside!
    bed_parts: Dict[str, mf.Manifold] = {
        "01_Pommel_Finial_34PVC":         base_kit.ground_and_center(pommel_part, flip_upside_down=True),
        "02_Head_LowerRibbons_34PVC":     base_kit.ground_and_center(p_low, flip_upside_down=False),
        "03_Ferrule_RibbonCollar_34PVC":  base_kit.ground_and_center(p_mid, flip_upside_down=False),
        "04_Bristle_UpperTip":            base_kit.stamp_foundry_shield_on_bottom_z0(
            base_kit.ground_and_center(p_tip, flip_upside_down=False), shield_width_mm=26.0
        ),
    }

    # 6. Split-and-Doweled Captured Pommel Rings (Pink=Right Spine, Cyan=Left Spur) + 4 chamfered dowel pins!
    r_pink_a, r_pink_b = base_kit.build_doweled_ring_halves(p_cfg.ring1_od, p_cfg.ring1_id, p_cfg.ring1_h, bevel=1.8)
    r_blue_a, r_blue_b = base_kit.build_doweled_ring_halves(p_cfg.ring2_od, p_cfg.ring2_id, p_cfg.ring2_h, bevel=1.8)
    dowel_pin = base_kit.build_ring_dowel_pin(dowel_d=4.0, length=13.6)
    bed_parts["05A_Ring_Magenta_HalfA"] = r_pink_a
    bed_parts["05B_Ring_Magenta_HalfB"] = r_pink_b
    bed_parts["06A_Ring_Cyan_HalfA"] = r_blue_a
    bed_parts["06B_Ring_Cyan_HalfB"] = r_blue_b
    for idx in range(1, 5):
        bed_parts[f"07_Ring_Dowel_Pin_{idx}"] = dowel_pin

    # 7. Export all 8 STLs & verify 100% Watertight 0/0/0/1 + Bed Fit!
    part_paths: Dict[str, Path] = {}
    qa_report: Dict[str, Any] = {}
    for name, m in bed_parts.items():
        p = STL_DIR / f"{name}.stl"
        export_binary_stl_from_manifold(m, p, keep_largest_island=True)
        qa = audit_prop_stl(p)
        dfam = audit_dfam_part(p)
        part_paths[name] = p
        qa_report[name] = {
            "dims_mm": qa["dims_mm"],
            "triangles": qa["triangles"],
            "closed_manifold": qa["is_closed_manifold"],
            "islands": qa["islands"],
            "open_edges": qa["open_edges"],
            "nonmanifold_edges": qa["nonmanifold_edges"],
            "degenerate_tris": qa["degenerate_tris"],
            "fits_250_bed": all(d <= 250.0 for d in qa["dims_mm"]),
        }
        print(
            f"  [STL] {name:30s} | dims={qa['dims_mm']} | closed={qa['is_closed_manifold']} "
            f"isl={qa['islands']} | tris={qa['triangles']:,} | fit250={all(d <= 250.0 for d in qa['dims_mm'])}"
        )
        if not (qa["is_closed_manifold"] and qa["islands"] == 1 and all(d <= 250.0 for d in qa["dims_mm"])):
            raise RuntimeError(f"STL QA failed on {name}: {qa}")

    # 8. Pack Ultra-Clean 2-Plate Native Bambu `.3mf` (ONLY 8 Parts!) + Mandatory 3D Plate Audit!
    out_3mf = KIT_DIR / "CosplayDad3D_Calligraphy_Brush_Staff_1500mm_34PVC_P2S.3mf"
    ov_tree = dict(PLATE_PRESETS["armor_tree_brim"])
    ov_zero = dict(PLATE_PRESETS["zero_support"])

    plates = [
        (
            "Plate 1 - Hero Sculpted Pieces for 3/4-in PVC (Tree Support Build Plate Only)",
            "#D8D4CC",
            1,
            [
                (part_paths["03_Ferrule_RibbonCollar_34PVC"], "03_Ferrule_RibbonCollar_34PVC", 128.0, 184.0, ov_tree, 1, "Hero Collar"),
                (part_paths["02_Head_LowerRibbons_34PVC"],    "02_Head_LowerRibbons_34PVC",     68.0,  64.0, ov_tree, 1, "Lower Ribbons"),
                (part_paths["01_Pommel_Finial_34PVC"],        "01_Pommel_Finial_34PVC",        188.0,  64.0, ov_tree, 1, "Pommel Finial"),
            ],
        ),
        (
            "Plate 2 - Zero-Support Bristle Tip & Doweled Captured Rings",
            "#D8D4CC",
            1,
            [
                (part_paths["04_Bristle_UpperTip"],    "04_Bristle_UpperTip",    128.0, 182.0, ov_zero, 1, "Bristle Tip"),
                (part_paths["05A_Ring_Magenta_HalfA"], "05A_Ring_Magenta_HalfA",  52.0,  76.0, ov_zero, 1, "Magenta Ring A"),
                (part_paths["05B_Ring_Magenta_HalfB"], "05B_Ring_Magenta_HalfB", 102.0,  76.0, ov_zero, 1, "Magenta Ring B"),
                (part_paths["06A_Ring_Cyan_HalfA"],    "06A_Ring_Cyan_HalfA",    154.0,  76.0, ov_zero, 1, "Cyan Ring A"),
                (part_paths["06B_Ring_Cyan_HalfB"],    "06B_Ring_Cyan_HalfB",    204.0,  76.0, ov_zero, 1, "Cyan Ring B"),
                (part_paths["07_Ring_Dowel_Pin_1"],    "07_Ring_Dowel_Pin_1",     74.0,  28.0, ov_zero, 1, "Dowel Pin 1"),
                (part_paths["07_Ring_Dowel_Pin_2"],    "07_Ring_Dowel_Pin_2",    110.0,  28.0, ov_zero, 1, "Dowel Pin 2"),
                (part_paths["07_Ring_Dowel_Pin_3"],    "07_Ring_Dowel_Pin_3",    146.0,  28.0, ov_zero, 1, "Dowel Pin 3"),
                (part_paths["07_Ring_Dowel_Pin_4"],    "07_Ring_Dowel_Pin_4",    182.0,  28.0, ov_zero, 1, "Dowel Pin 4"),
            ],
        ),
    ]

    print(f"\nPacking native 2-plate Bambu .3mf (3/4\" PVC Edition) -> {out_3mf}")
    pack_plates(
        plates=plates,
        filaments=["#D8D4CC"],
        out_path=out_3mf,
        title="Calligraphy Brush Cosplay Staff 1500mm (3/4-in Sch 40 PVC Pipe Edition)",
        run_audit=True,
    )

    # 9. Render Full 1500 mm 3/4" PVC Assembled Hero Showcase Sheet!
    print("\nRendering Full 1500 mm 3/4\" PVC Staff Hero Sheet...")
    p_front = KIT_DIR / "_tmp_pvc_front.png"
    p_34 = KIT_DIR / "_tmp_pvc_34.png"
    p_side = KIT_DIR / "_tmp_pvc_side.png"
    p_back = KIT_DIR / "_tmp_pvc_back.png"
    with acquire_blender_gpu_lock():
        render_stl(hero_stl, p_front, preset="weapon_clay", width=800, height=1400, samples=32, azim_deg=0.0, elev_deg=4.0)
        render_stl(hero_stl, p_34, preset="weapon_clay", width=800, height=1400, samples=32, azim_deg=34.0, elev_deg=8.0)
        render_stl(hero_stl, p_side, preset="weapon_clay", width=800, height=1400, samples=32, azim_deg=90.0, elev_deg=4.0)
        render_stl(hero_stl, p_back, preset="weapon_clay", width=800, height=1400, samples=32, azim_deg=-140.0, elev_deg=10.0)

    hero_sheet = KIT_DIR / "CalligraphyBrush_34PVC_1500mm_Hero_Sheet.jpg"
    compose_grid_sheet(
        [
            ("1. 3/4\" PVC STAFF FRONT", open_rgb(p_front)),
            ("2. 3/4\" PVC STAFF 3/4", open_rgb(p_34)),
            ("3. 3/4\" PVC STAFF 90° SIDE", open_rgb(p_side)),
            ("4. 3/4\" PVC STAFF REAR 3/4", open_rgb(p_back)),
        ],
        hero_sheet,
        cols=4,
        tile_size=(460, 820),
        title="AUTOLAB ZERO-TRIPO — 1500 mm (60\") CALLIGRAPHY BRUSH STAFF (3/4\" SCH 40 PVC EDITION)",
    )
    for tmp in (p_front, p_34, p_side, p_back):
        tmp.unlink(missing_ok=True)

    summary = {
        "edition": "3/4-Inch Schedule 40 PVC Pipe Edition (Zero Printed Center Shaft Seams)",
        "total_height_mm": round(float(hbb[5] - hbb[2]), 2),
        "pvc_pipe_spec": {
            "nominal_size": "3/4-inch Schedule 40 PVC Pipe (ASTM D1785)",
            "standard_od_mm": PVC_OD_MM,
            "standard_id_mm": PVC_ID_MM,
            "socket_bore_mm": PVC_SOCK_D,
            "pommel_inner_plug_mm": PVC_PLUG_D,
            "cut_length_mm": PVC_CUT_LEN_MM,
            "cut_length_inches": round(PVC_CUT_LEN_MM / 25.4, 2),
            "pommel_socket_depth_mm": round(POMMEL_CUT_Z - PVC_Z_BOT, 1),
            "head_socket_depth_mm": round(PVC_Z_TOP - HEAD_ENTRY_Z, 1),
            "visible_pvc_grip_mm": round(HEAD_ENTRY_Z - POMMEL_CUT_Z, 1),
        },
        "maker_mark": "Primary Armorer Shield (COSPLAY / DAD 3D, 26.0 mm) debossed inside flat Ø98 mm base of 04_Bristle_UpperTip",
        "head_champion": "R08 (R06 Parallel Twin Spirals Restored + Giant Cupped Calla-Lily Leaf + Bold Square-Cut Wave Hook, 0/0/0/1)",
        "pommel_champion": "R06 (Compact Faceted Riot 3D Eye + Per-Arm Captured Rings, 0.00000 mm^3 clash)",
        "bambu_3mf": str(out_3mf),
        "hero_sheet": str(hero_sheet),
        "parts_qa": qa_report,
        "elapsed_s": round(time.time() - t0, 2),
    }
    (KIT_DIR / "kit_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n=== 3/4\" PVC KIT COMPLETE in {summary['elapsed_s']}s -> {KIT_DIR} ===")
    return summary


if __name__ == "__main__":
    build_34pvc_staff_kit()
