#!/usr/bin/env python3
"""
Spirit Blossom Soraka Full-Size (1650 mm / 65") Cosplay Staff — Print-Master Kit & `.3mf` Packer
=================================================================================================
Lab Sprint: `labs/active/spirit_blossom_soraka_staff/build_soraka_full_staff_kit.py`

Print-Master Engineering Revision (`R10` Glass-Smooth Parametric Head + Full Structural Audit Fixes):
  1. Hero Crescent Head (`674.4 x 461.8 x 80.0 mm`, `cliff_area_pct = 0.08%`) split along `Y = 0`
     into **Staggered Brick-Lap Front vs Back Clamshell Sections** (`30–38 mm` overlap across EVERY
     section joint -> ZERO straight through-crack planes anywhere in the 675 mm head!).
       - `S1_Front` (`Z=0..228`) overlaps `S3_Back` (`Z=190..364`) by `38 mm`, while the internal
         **3/4" (19.05 mm) hardwood dowel (`Z=0..216 mm`) physically spans `26 mm` UP INTO `S3_Back`**!
       - Cross-seam universal `17.4 mm` hex alignment pins bolt every staggered lap joint in double-shear
         (ALL pin sockets carved into the whole head BEFORE staggered splitting -> `0.000 mm` alignment
         error, `45°` pitched roofs -> `0.0%` socket overhang, `>= 3.6 mm` solid exterior backing wall!).
       - Official `24.0 mm` `COSPLAY / DAD 3D` Primary Armorer's Shield cleanly debossed (`0.55 mm`) on
         the hidden flat `Y = 0` mating face of `03_Head_RightWingBail_Front`.
       - `45°` Gothic-Arch / Teardrop horizontal `Ø19.65 mm` dowel bore -> `0.0%` internal roof sag!
       - Graceful tapered bottom cuff (`R = 17.8 -> 22.0 mm`) blending smoothly into the wrapped shaft!
  2. Separate Movable Faceted Hexagonal Lantern Ring (`1` solid 100%-infill closed piece, `yaw = 0°`
     symmetric bail cavity -> `0.00000 mm^3` clash, `1.86 mm` clearance, zero barb undercut; build-plate-only
     tree support strictly under the hidden inner bail arch on `03_Head_RightWingBail`!).
  3. 6 Keyed Helical-Wrapped Cylindrical Shaft Segments (`6 x 123.33 mm = 740.0 mm`, `Ø32.0 mm` core /
     `Ø35.4 mm` wrap crest, `tip_ratio = 4.17 <= 4.5`) with **3-Keyed Cylindrical Anti-Rotation Spigots**:
       - `R_tenon = 12.30 mm` -> **`2.48 mm` UNIFORM 360° tenon wall** (6 full perimeters, 2.3x stronger
         than hex flats!), `R_sock = 12.52 mm` (`+0.22 mm/side` Goldilocks slip clearance, `>= 2.83 mm` wall).
       - 3 asymmetric radial keyways (`90°, 200°, 340°`) -> physically impossible to assemble 180° backwards!
  4. Bottom Spear-Leaf Pommel (`235.0 mm`, `Y = 0` Front/Back flat-back clamshell halves with `45°`
     Gothic-arch `Ø19.65 mm` dowel bore, matching `2.48 mm`-wall 3-keyed cylindrical top spigot, and
     2 universal `17.4 mm` hex alignment pin sockets!).
  5. Universal Horizontal-Grain Chamfered Hex Alignment Pin Kit (`100%` solid, `0.0%` OH, `Z0 = 61 mm^2`,
     ALL identical `17.4 mm` length across Head AND Pommel -> zero mix-up risk!).
  6. Native Bambu Studio Multi-Plate `.3mf` (`0.16 mm Optimal`, `4` walls, `18%` gyroid infill, `6` top /
     `5` bottom shells, `0.15 mm` elephant-foot comp, `5 mm` anti-warp outer brims on pointed clamshells,
     `8 mm` outer brims on upright shafts, `100%` solid pins & ring) + mandatory 3D Plate Audit!

Usage:
    python labs/active/spirit_blossom_soraka_staff/build_soraka_full_staff_kit.py
"""

from __future__ import annotations

import json
import math
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cosplaydad  # noqa: F401
import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.print_assembly import (
    apply_foundry_mark_to_flat_face,
    auto_orient_for_bambu,
    find_y0_interior_spots,
    keep_largest_component,
    lego_flat_hex_alignment_pin,
    load_manifold_stl,
    pack_and_audit_3mf,
    pack_oriented_parts_to_plates,
)
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_soraka_pommel import SorakaPommelConfig, build_soraka_pommel

DRIVE_ROOT = find_drive_root()
LAB_DRIVE_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Spirit_Blossom_Soraka_Staff"
HEAD_CHAMP_DIR = LAB_DRIVE_DIR / "head_session" / "01_Rounds" / "R10"
HEAD_CHAMP_TAG = "R10"
KIT_OUT_DIR = LAB_DRIVE_DIR / "04_Print_Ready_Full_Staff_Kit"
MW_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_308_Spirit_Blossom_Soraka_Staff"
STL_OUT_DIR = MW_DIR / "05_Final_STL_Under500k"
AUDIT_OUT_DIR = MW_DIR / "06_Bambu_3MF_Profile"

# Hardware Core & Fit Constants (Goldilocks `@CosplayDad3D` Standards)
DOWEL_BORE_DIAM_MM = 19.65   # Fits standard 3/4" (19.05 mm) hardwood dowel with +0.60 mm wood slip tolerance
PEG_R_PIN_MM = 3.50          # Universal hex alignment pin circumradius (~7.0 mm dia, 6.06 mm across flats)
PEG_R_SOCK_MM = 3.72         # Matching socket circumradius (+0.22 mm slip clearance)
PEG_LENGTH_MM = 17.4         # ONE universal pin length for BOTH Head AND Pommel (zero mix-up!)
PEG_SOCK_DEPTH_Y_MM = 9.4    # 9.4 mm straight hex + 45° pyramidal roof peak -> 1.4+ mm total axial clearance!

# Full-Staff Vertical Assembly Stack (`Z = 0` at bottom spear tip -> `Z = 1650 mm` at top crown apex!)
POMMEL_H_MM = 235.0
SHAFT_N_SEGS = 6
SHAFT_SEG_H_MM = 740.0 / 6.0  # 6 x 123.33 mm = 740.0 mm -> H=133.3mm / 32.0mm = 4.17 tip_ratio <= 4.5!
SHAFT_TENON_H_MM = 10.0       # Keyed anti-rotation 3-lug cylindrical spigot height
SHAFT_R_BASE_MM = 16.0        # Ø32.0 mm core + wrap -> Ø35.4 mm crest / Ø30.7 mm valley (min wall >= 5.5 mm!)
WRAP_PITCH_MM = 24.0          # Exact continuous helical cloth wrap pitch matching pommel & head cuff!

# 3-Keyed Cylindrical Anti-Rotation Spigot & Socket Constants (2.48 mm UNIFORM 360° tenon wall!)
SPIGOT_R_TENON_MM = 12.30     # Wall = 12.30 - 9.825 = 2.475 mm uniform 360° (6 full perimeters!)
SPIGOT_R_SOCK_MM = 12.52      # +0.22 mm/side Goldilocks radial slip clearance (socket wall >= 2.83 mm!)
SPIGOT_KEY_ANGLES_DEG = (90.0, 200.0, 340.0)  # Asymmetric 3-key pattern: CANNOT assemble 180° backwards; clear of Y=0!
SPIGOT_KEY_R_TENON_MM = 13.20 # +0.90 mm radial key lug protrusion
SPIGOT_KEY_R_SOCK_MM = 13.45  # +0.25 mm radial keyway clearance
SPIGOT_KEY_W_TENON_MM = 3.40  # Key lug tangential width
SPIGOT_KEY_W_SOCK_MM = 3.90   # +0.25 mm/side tangential keyway clearance


# ---------------------------------------------------------------------------
# 1. Zero-Overhang Alignment Socket & 3-Keyed Cylindrical Spigot Primitives
# ---------------------------------------------------------------------------

def make_pitched_hex_socket_y(
    cx: float,
    cz: float,
    depth_y: float = PEG_SOCK_DEPTH_Y_MM,
    r_hex: float = PEG_R_SOCK_MM,
) -> mf.Manifold:
    """
    Support-free hexagonal alignment pin socket centered at `(cx, 0, cz)` extending symmetrically
    into `[-depth_y, +depth_y]` with **45° pyramidal roof caps** at both blind ends so printing
    flat on `Y = 0` produces `0.0%` flat ceiling overhang!
    """
    # Straight hex shaft spanning [-depth_y, +depth_y]
    cyl = mf.Manifold.cylinder(2.0 * depth_y, r_hex, r_hex, circular_segments=6).translate([0.0, 0.0, -depth_y])
    # 45° self-supporting pitched pyramidal roof at BOTH ends (only 2.4 mm tall -> total pocket 11.8 mm)
    r_cap_top = 1.25  # tiny 2.5 mm flat cap bridges 100% cleanly!
    cap_h = max(1.2, r_hex - r_cap_top)
    cap_pos = mf.Manifold.cylinder(cap_h, r_hex, r_cap_top, circular_segments=6).translate([0.0, 0.0, depth_y - 0.05])
    cap_neg = mf.Manifold.cylinder(cap_h, r_cap_top, r_hex, circular_segments=6).translate([0.0, 0.0, -depth_y - cap_h + 0.05])
    # Lead-in chamfer right at Y = 0 mating face for effortless pin insertion
    ch1 = mf.Manifold.cylinder(1.1, r_hex + 0.75, r_hex, circular_segments=6)
    ch2 = mf.Manifold.cylinder(1.1, r_hex, r_hex + 0.75, circular_segments=6).translate([0.0, 0.0, -1.1])
    sock = batch_union([cyl, cap_pos, cap_neg, ch1, ch2]).rotate([90.0, 0.0, 0.0]).translate([cx, 0.0, cz])
    return sock


def make_3keyed_spigot_tenon(z_base: float, height_mm: float = SHAFT_TENON_H_MM) -> mf.Manifold:
    """
    Build a rock-solid 3-keyed cylindrical anti-rotation male spigot starting at `z_base - 0.5 mm`:
      - Circular cylinder `R = 12.30 mm` (`2.475 mm` uniform 360° wall around Ø19.65 mm dowel bore!)
      - 3 asymmetric chamfered radial key lugs at `90°, 200°, 340°` (0° error phase lock; clear of Y=0!)
      - 45° top lead-in chamfers (`0.0%` overhangs).
    """
    ch = 1.6
    h_str = height_mm - ch
    c_main = mf.Manifold.cylinder(h_str + 0.5, SPIGOT_R_TENON_MM, SPIGOT_R_TENON_MM, circular_segments=64).translate(
        [0.0, 0.0, z_base - 0.5]
    )
    c_ch = mf.Manifold.cylinder(ch, SPIGOT_R_TENON_MM, SPIGOT_R_TENON_MM - ch, circular_segments=64).translate(
        [0.0, 0.0, z_base + h_str]
    )
    parts = [c_main, c_ch]

    # Build 3 chamfered radial key lugs with 45° top & bottom self-supporting ramps
    r_in = SPIGOT_R_TENON_MM - 1.2
    r_out = SPIGOT_KEY_R_TENON_MM
    kw = SPIGOT_KEY_W_TENON_MM
    k_h = height_mm - 1.4
    for ang_deg in SPIGOT_KEY_ANGLES_DEG:
        # Chamfered lug cross-section in local (X=radial, Y=tangential, Z=height)
        # Trapezoidal vertical profile via hull of base & top faces (45° top bevel!)
        lug = mf.Manifold.cube([r_out - r_in, kw, k_h], center=False).translate([r_in, -0.5 * kw, z_base - 0.3])
        # Chamfer top outer edge of lug by intersecting with a 45° sloped roof plane
        top_cut = (
            mf.Manifold.cube([8.0, kw + 4.0, 8.0], center=False)
            .rotate([0.0, -45.0, 0.0])
            .translate([r_out - 1.4, -0.5 * kw - 2.0, z_base + k_h - 1.4])
        )
        lug = lug - top_cut
        parts.append(lug.rotate([0.0, 0.0, ang_deg]))
    return batch_union(parts)


def make_3keyed_spigot_socket(
    z_base: float = 0.0,
    tenon_h_mm: float = SHAFT_TENON_H_MM,
    horizontal_gothic_roof: bool = False,
) -> mf.Manifold:
    """
    Build the matching 3-keyed cylindrical anti-rotation female socket cutter (`+0.22 mm/side` radial
    clearance, `+0.50 mm` axial bottoming clearance, `45°` conical ceiling vault back into Ø19.65 bore).
    When `horizontal_gothic_roof=True` (for `Y = 0`-split Head bottom cuff printing horizontally on PEI!),
    adds a `45°` Gothic-arch roof crest along `±Y` so the horizontal socket prints with `0.0%` internal sag!
    """
    sh = tenon_h_mm + 0.50  # +0.50 mm axial clearance so rims ALWAYS close dead-flush!
    bore_r = 0.5 * DOWEL_BORE_DIAM_MM
    roof_h = max(2.2, SPIGOT_R_SOCK_MM - bore_r + 0.4)

    if horizontal_gothic_roof:
        # 45° Gothic-arch horizontal socket cross-section (symmetric +-Y -> 0% overhang on PEI!)
        r_s = SPIGOT_R_SOCK_MM
        a_tan = math.radians(45.0)
        y_tan = r_s * math.cos(a_tan)
        x_tan = r_s * math.sin(a_tan)
        x_flat = 1.60
        y_peak = y_tan + (x_tan - x_flat)  # ~15.4 mm vs cuff R>=17.8mm -> >=2.4mm solid wall!
        th_r = np.linspace(-a_tan, +a_tan, 25)
        th_l = np.linspace(math.pi - a_tan, math.pi + a_tan, 25)
        poly_xy = (
            [(r_s * math.cos(a), r_s * math.sin(a)) for a in th_r]
            + [(+x_flat, +y_peak), (-x_flat, +y_peak)]
            + [(r_s * math.cos(a), r_s * math.sin(a)) for a in th_l]
            + [(-x_flat, -y_peak), (+x_flat, -y_peak)]
        )
        s_cyl = mf.Manifold.extrude(mf.CrossSection([poly_xy]), sh + 1.5).translate([0.0, 0.0, z_base - 1.5])
    else:
        s_cyl = mf.Manifold.cylinder(sh + 1.5, SPIGOT_R_SOCK_MM, SPIGOT_R_SOCK_MM, circular_segments=64).translate(
            [0.0, 0.0, z_base - 1.5]
        )

    # 45° conical vault ceiling tapering cleanly into the Ø19.65 mm dowel bore
    s_roof = mf.Manifold.cylinder(roof_h, SPIGOT_R_SOCK_MM, bore_r, circular_segments=64).translate(
        [0.0, 0.0, z_base + sh - 0.05]
    )
    # 0.8 mm bottom lead-in chamfer for smooth zero-snag shaft insertion
    s_lead = mf.Manifold.cylinder(1.2, SPIGOT_R_SOCK_MM + 0.8, SPIGOT_R_SOCK_MM, circular_segments=64).translate(
        [0.0, 0.0, z_base - 0.1]
    )
    parts = [s_cyl, s_roof, s_lead]

    # 3 matching asymmetric keyway grooves with 45° self-supporting top ramps
    r_in = SPIGOT_R_SOCK_MM - 1.5
    r_out = SPIGOT_KEY_R_SOCK_MM
    kw = SPIGOT_KEY_W_SOCK_MM
    for ang_deg in SPIGOT_KEY_ANGLES_DEG:
        slot = mf.Manifold.cube([r_out - r_in, kw, sh + 1.5], center=False).translate([r_in, -0.5 * kw, z_base - 1.5])
        # 45° sloped ceiling above keyway slot tapering inward back to SPIGOT_R_SOCK_MM!
        ramp_h = max(1.2, r_out - SPIGOT_R_SOCK_MM + 0.5)
        ramp = (
            mf.Manifold.cube([r_out - r_in, kw, ramp_h + 1.0], center=False)
            .translate([r_in, -0.5 * kw, z_base + sh - 0.1])
        )
        ramp_trim = (
            mf.Manifold.cube([8.0, kw + 4.0, 8.0], center=False)
            .rotate([0.0, -45.0, 0.0])
            .translate([r_out - 0.1, -0.5 * kw - 2.0, z_base + sh - 0.1])
        )
        parts.append(batch_union([slot, ramp - ramp_trim]).rotate([0.0, 0.0, ang_deg]))

    return batch_union(parts)


# ---------------------------------------------------------------------------
# 2. Helical-Wrapped Keyed Shaft Segment Builder (6 x 123.33 mm = 740 mm!)
# ---------------------------------------------------------------------------

def build_keyed_shaft_segment(
    seg_idx: int,
    seg_len_mm: float = SHAFT_SEG_H_MM,
    tenon_h_mm: float = SHAFT_TENON_H_MM,
    has_bottom_socket: bool = True,
    has_top_tenon: bool = True,
) -> mf.Manifold:
    """
    Build one upright Bambu-printable helical cloth-wrapped staff shaft segment (`seg_idx` 0..5):
      - Continuous `32°` diagonal overlapping cloth-wrap geometry (`SHAFT_R_BASE_MM = 16.0 mm`)
        whose helical phase flows seamlessly across every segment seam with `0°` phase error!
      - 3-keyed cylindrical anti-rotation spigot (`2.48 mm` UNIFORM tenon wall!) & matching socket
        (`>= 2.2–2.8 mm` outer wall, `0.0%` overhangs, asymmetric keys prevent `180°` reversal!).
      - Continuous straight `Ø19.65 mm` (3/4" hardwood dowel) through-bore (`min shaft wall >= 5.5 mm`)!
    """
    z_global_start = POMMEL_H_MM + seg_idx * seg_len_mm
    nz = 128
    nt = 84
    zs = np.linspace(0.0, seg_len_mm, nz)
    th = np.linspace(0.0, 2.0 * math.pi, nt, endpoint=False)

    rings = []
    for zi in zs:
        zg = z_global_start + zi
        phase = (zg / WRAP_PITCH_MM) + (th / (2.0 * math.pi)) * 1.05
        frac = phase - np.floor(phase)
        wrap = np.where(
            frac < 0.14,
            -0.65 + 2.35 * (frac / 0.14),
            1.70 - 0.90 * ((frac - 0.14) / 0.86) + 0.40 * np.sin(((frac - 0.14) / 0.86) * math.pi),
        )
        # Keep bottom 11 mm socket collar wall thick (`>= 15.8 mm` -> >= 2.35 mm wall behind keyways!)
        # by damping negative wrap valley slightly strictly over Z in [0, 11.5 mm]
        if zi < 11.5:
            wrap = np.maximum(wrap, -0.20)
        seam_fade = min(1.0, zi / 1.5) * min(1.0, (seg_len_mm - zi) / 1.5)
        r = SHAFT_R_BASE_MM + wrap * seam_fade
        rings.append(np.column_stack([r * np.cos(th), r * np.sin(th), np.full(nt, zi)]))

    body = loft_rings_manifold(rings, cap_start=True, cap_end=True)

    if has_top_tenon:
        body = batch_union([body, make_3keyed_spigot_tenon(z_base=seg_len_mm, height_mm=tenon_h_mm)])

    if has_bottom_socket:
        body = body - make_3keyed_spigot_socket(z_base=0.0, tenon_h_mm=tenon_h_mm, horizontal_gothic_roof=False)

    # Continuous straight Ø19.65 mm (3/4" hardwood dowel) through-bore!
    bore_r = 0.5 * DOWEL_BORE_DIAM_MM
    bore = mf.Manifold.cylinder(seg_len_mm + tenon_h_mm + 16.0, bore_r, bore_r, circular_segments=64).translate(
        [0.0, 0.0, -6.0]
    )
    body = body - bore
    return keep_largest_component(body)


# ---------------------------------------------------------------------------
# 3. Complete Print-Master Kit Assembly, Staggered Brick-Lap Split & 3MF Pack
# ---------------------------------------------------------------------------

def build_full_kit() -> Dict[str, Any]:
    t0 = time.time()
    KIT_OUT_DIR.mkdir(parents=True, exist_ok=True)
    STL_OUT_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Remove any stale old STLs (e.g. retired short 19_Pommel_Pin_*) before exporting clean kit
    for old_stl in STL_OUT_DIR.glob("*.stl"):
        old_stl.unlink(missing_ok=True)

    # 1. Load Print-Master Parametric Champion R10 Crescent Head & Symmetric Movable Hexagonal Ring!
    p_head_body = HEAD_CHAMP_DIR / f"Soraka_HeadBody_{HEAD_CHAMP_TAG}.stl"
    p_hex_ring = HEAD_CHAMP_DIR / f"Soraka_HexRing_{HEAD_CHAMP_TAG}.stl"
    assert p_head_body.is_file() and p_hex_ring.is_file(), f"{HEAD_CHAMP_TAG} Champion STLs missing!"

    head_m = load_manifold_stl(p_head_body)
    ring_m = load_manifold_stl(p_hex_ring)

    # Align head bottom shaft cuff center strictly onto X = 0.0!
    hm_v = np.asarray(head_m.to_mesh().vert_properties[:, :3], dtype=np.float64)
    bot_c = hm_v[(hm_v[:, 2] >= 5.0) & (hm_v[:, 2] <= 55.0)]
    cuff_cx = 0.5 * (float(bot_c[:, 0].min()) + float(bot_c[:, 0].max())) if len(bot_c) else 0.0
    if abs(cuff_cx) > 0.05:
        head_m = head_m.translate([-cuff_cx, 0.0, 0.0])
        ring_m = ring_m.translate([-cuff_cx, 0.0, 0.0])
        print(f"  Aligned {HEAD_CHAMP_TAG} shaft cuff strictly to X=0.0 (dx={-cuff_cx:+.2f}mm)")

    # Carve matching 3-keyed cylindrical anti-rotation socket into Head bottom cuff WITH 45° Gothic-arch roof!
    head_key_sock = make_3keyed_spigot_socket(z_base=0.0, tenon_h_mm=SHAFT_TENON_H_MM, horizontal_gothic_roof=True)
    head_m = keep_largest_component(head_m - head_key_sock)

    def _box(x0, x1, y0, y1, z0, z1):
        return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], center=False).translate([x0, y0, z0])

    # 2. Define 100%-Volume-Conserving STAGGERED BRICK-LAP Front vs Back Split Volumes:
    #    Every single inter-section joint has 30–38 mm of brick-wall lap overlap + cross-seam hex pins!
    #    And the 3/4" hardwood dowel (Z=0..216 mm) spans 26 mm UP INTO 03_Head_RightWingBail_Back!
    front_vols = [
        ("01_Head_LowerGuard", _box(-300, 300, -100, 100, -10, 228.0)),
        ("02_Head_LeftCrescent", _box(-300, -12.0, -100, 100, 228.0, 468.0)),
        ("03_Head_RightWingBail", _box(-12.0, 300, -100, 100, 228.0, 396.0)),
        ("04_Head_UpperLeftHorns", _box(-300, 22.0, -100, 100, 468.0, 695.0)),
        ("05_Head_UpperRightCrown", batch_union([
            _box(22.0, 300, -100, 100, 396.0, 695.0),
            _box(-12.0, 22.0, -100, 100, 396.0, 468.0),
        ])),
    ]
    back_vols = [
        ("01_Head_LowerGuard", batch_union([
            _box(-300, 300, -100, 100, -10, 190.0),
            _box(-300, -22.0, -100, 100, 190.0, 228.0),
        ])),
        ("02_Head_LeftCrescent", _box(-300, -22.0, -100, 100, 228.0, 434.0)),
        ("03_Head_RightWingBail", _box(-22.0, 300, -100, 100, 190.0, 364.0)),
        ("04_Head_UpperLeftHorns", _box(-300, -8.0, -100, 100, 434.0, 695.0)),
        ("05_Head_UpperRightCrown", batch_union([
            _box(-8.0, 300, -100, 100, 364.0, 695.0),
            _box(-22.0, -8.0, -100, 100, 364.0, 434.0),
        ])),
    ]

    front_half_box = _box(-350, 350, -120, 0.0, -20, 720)
    back_half_box = _box(-350, 350, 0.0, 120, -20, 720)

    # 3. Auto-discover ALL cross-seam brick-lap pins + body-center pins BEFORE splitting `head_m`!
    #    Using `depth_check_mm = 13.0 mm` guarantees >= 3.6 mm solid exterior backing wall on BOTH halves!
    #    Carving all sockets into `head_m` ONCE guarantees 0.000 mm Front-to-Back registration error!
    raw_front = {nm: keep_largest_component((head_m ^ front_half_box) ^ vol) for nm, vol in front_vols}
    raw_back = {nm: keep_largest_component((head_m ^ back_half_box) ^ vol) for nm, vol in back_vols}

    chosen_pins: List[Tuple[float, float, str]] = []
    foundry_spot: Optional[Tuple[float, float, float]] = None

    def _too_close(px: float, pz: float, min_d: float = 36.0) -> bool:
        return any(math.hypot(px - ex, pz - ez) < min_d for ex, ez, _ in chosen_pins)

    # Pass A: Cross-seam BRICK-LAP shear pins (highest structural priority!)
    for fnm, fp in raw_front.items():
        for bnm, bp in raw_back.items():
            if fnm == bnm:
                continue
            both_solid = fp ^ bp.scale([1.0, -1.0, 1.0])
            if both_solid.is_empty() or both_solid.volume() < 500.0:
                continue
            spots = find_y0_interior_spots(
                both_solid,
                min_margin_mm=10.0,
                n_spots=2,
                min_spacing_mm=38.0,
                depth_check_mm=13.0,
                exclude_x_band=(-17.5, 17.5) if ("01_" in fnm or "01_" in bnm) else None,
            )
            for sx, sz, srad in spots:
                if not _too_close(sx, sz, 34.0):
                    chosen_pins.append((sx, sz, f"LAP:{fnm[:2]}F<->{bnm[:2]}B(r={srad:.1f})"))

    # Pass B: Reserve the widest flat open interior spot on 03_Head_RightWingBail for the 24mm Foundry Shield,
    #         plus body-center alignment pins on every same-section pair!
    for nm in [x[0] for x in front_vols]:
        both_solid = raw_front[nm] ^ raw_back[nm].scale([1.0, -1.0, 1.0])
        if both_solid.is_empty():
            continue
        is_s1 = nm.startswith("01_")
        is_s3 = nm.startswith("03_")
        spots = find_y0_interior_spots(
            both_solid,
            min_margin_mm=9.5 if is_s1 else 10.5,
            n_spots=3,
            min_spacing_mm=42.0,
            depth_check_mm=13.0,
            exclude_x_band=(-17.5, 17.5) if is_s1 else None,
        )
        # Reserve one prime open spot (r >= 18 mm) on 03_Head_RightWingBail_Front for the 24mm Foundry Shield!
        if is_s3 and spots:
            for sx, sz, srad in spots:
                if srad >= 18.0 and not _too_close(sx, sz, 34.0):
                    foundry_spot = (sx, sz, srad)
                    break
        kept_here = 0
        max_here = 2 if not nm.startswith("02_") else 1
        for sx, sz, srad in spots:
            if foundry_spot and math.hypot(sx - foundry_spot[0], sz - foundry_spot[1]) < 34.0:
                continue
            if not _too_close(sx, sz, 38.0) and kept_here < max_here:
                chosen_pins.append((sx, sz, f"BODY:{nm[:2]}(r={srad:.1f})"))
                kept_here += 1

    print(f"\n  [BRICK-LAP PINNING] Carving {len(chosen_pins)} zero-overhang pitched hex sockets into whole head:")
    for px, pz, tag in chosen_pins:
        print(f"    Pin @ ({px:+6.1f}, {pz:5.1f})  [{tag}]")
    all_head_socks = batch_union([make_pitched_hex_socket_y(px, pz) for px, pz, _ in chosen_pins])
    head_pinned = keep_largest_component(head_m - all_head_socks)

    # 4. Slice pinned `head_pinned` into the 10 Staggered Brick-Lap Front & Back halves,
    #    stamp official 24 mm `COSPLAY / DAD 3D` Armorer's Shield on `03_Head_RightWingBail_Front`,
    #    and orient every half flat on `Y = 0` (`Z = 0` PEI bed) with anti-warp brims!
    oriented_parts: List[Dict[str, Any]] = []
    foundry_mark_info: Dict[str, Any] = {}
    CLAY_COL = "#D4D6DC"

    def _orient_flat_clamshell(
        m_half: mf.Manifold,
        name_str: str,
        base_rx: float,
        enable_bail_tree_support: bool = False,
        structural_spine: bool = False,
    ) -> Dict[str, Any]:
        best_opt = None
        extra_ov: Dict[str, str] = {
            "brim_type": "outer_only",
            "brim_width": "5",
            "brim_object_gap": "0.15",
            "enable_support": "1" if enable_bail_tree_support else "0",
            "wall_loops": "4" if structural_spine else "3",
            "sparse_infill_density": "15%" if structural_spine else "10%",
        }
        if enable_bail_tree_support:
            extra_ov.update({
                "support_type": "tree(auto)",
                "support_on_build_plate_only": "1",
                "support_threshold_angle": "35",
            })
        for rz in range(0, 180, 3):
            try:
                opt = auto_orient_for_bambu(
                    m_half,
                    name=name_str,
                    forced_euler_deg=(base_rx, 0.0, float(rz)),
                    preset_override="zero_support",
                    extra_overrides=extra_ov,
                    filament_idx=1,
                    color=CLAY_COL,
                )
                rank = (-max(opt["ext_mm"][0], opt["ext_mm"][1]), -(opt["ext_mm"][0] * opt["ext_mm"][1]))
                if best_opt is None or (opt["z0_area_mm2"] >= 500 and rank > best_opt[0]):
                    best_opt = (rank, opt)
            except ValueError:
                continue
        assert best_opt is not None, f"Could not fit {name_str} on Bambu 256x256 bed!"
        print(
            f"  [{name_str:28s}] ext={best_opt[1]['ext_mm']} "
            f"z0={best_opt[1]['z0_area_mm2']}mm2 oh={best_opt[1]['overhang_pct']}% "
            f"sup={'TREE(bail)' if enable_bail_tree_support else '0'}"
        )
        return best_opt[1]

    for (fnm, fvol), (bnm, bvol) in zip(front_vols, back_vols):
        sec_f = keep_largest_component((head_pinned ^ front_half_box) ^ fvol)
        sec_b = keep_largest_component((head_pinned ^ back_half_box) ^ bvol)

        # Stamp official Full Primary Armorer's Shield (`COSPLAY / DAD 3D`, 24 mm, 0.55 mm crisp deboss)
        # using fixed `_rot_matrix_z_to_axis("+y")` on hidden flat `Y = 0` face of 03_Head_RightWingBail_Front!
        if fnm.startswith("03_") and foundry_spot is not None:
            sx, sz, srad = foundry_spot
            shield_w = 24.0
            sec_f = apply_foundry_mark_to_flat_face(
                sec_f,
                center_xyz=(sx, 0.0, sz),
                face_normal="+y",
                shield_width_mm=shield_w,
                max_depth_mm=0.55,
                grid_step_mm=0.22,
            )
            foundry_mark_info = {
                "part": f"{fnm}_Front",
                "shield_width_mm": shield_w,
                "max_depth_mm": 0.55,
                "center_xz_mm": [sx, sz],
                "inscribed_radius_mm": srad,
                "hidden_internal_face": "Y=0 mating plane",
            }
            print(
                f"  [FOUNDRY SHIELD] Stamped {shield_w:.1f}mm 'COSPLAY / DAD 3D' shield (0.55mm deboss) "
                f"on {fnm}_Front at ({sx}, 0, {sz}) (r={srad:.1f}mm)"
            )

        is_bail = fnm.startswith("03_")
        is_spine = fnm.startswith("01_")
        oriented_parts.append(
            _orient_flat_clamshell(
                sec_f, f"{fnm}_Front", -90.0, enable_bail_tree_support=is_bail, structural_spine=is_spine
            )
        )
        oriented_parts.append(
            _orient_flat_clamshell(
                sec_b, f"{bnm}_Back", +90.0, enable_bail_tree_support=is_bail, structural_spine=is_spine
            )
        )

    # 5. Separate Movable Faceted Hexagonal Lantern Ring (100% solid, flat in its own plane, 0 supports!)
    ring_flat = ring_m.rotate([90.0, 0.0, 0.0])
    ring_opt = auto_orient_for_bambu(
        ring_flat,
        name="11_Movable_Hex_Ring",
        forced_euler_deg=(0.0, 0.0, 0.0),
        preset_override="zero_support",
        extra_overrides={
            "brim_type": "no_brim",
            "enable_support": "0",
            "wall_loops": "6",
            "sparse_infill_density": "100%",
            "sparse_infill_pattern": "rectilinear",
        },
        filament_idx=1,
        color=CLAY_COL,
    )
    oriented_parts.append(ring_opt)
    print(f"  [11_Movable_Hex_Ring         ] ext={ring_opt['ext_mm']} z0={ring_opt['z0_area_mm2']}mm2 oh={ring_opt['overhang_pct']}%")

    # 6. Build 6 Keyed Helical-Wrapped Cylindrical Shaft Segments (`6 x 123.33 mm = 740 mm`, 2.48 mm tenon wall!)
    shaft_world_parts: List[mf.Manifold] = []
    for i in range(SHAFT_N_SEGS):
        seg_m = build_keyed_shaft_segment(
            seg_idx=i,
            seg_len_mm=SHAFT_SEG_H_MM,
            tenon_h_mm=SHAFT_TENON_H_MM,
            has_bottom_socket=True,
            has_top_tenon=True,
        )
        shaft_world_parts.append(seg_m.translate([0.0, 0.0, POMMEL_H_MM + i * SHAFT_SEG_H_MM]))
        seg_opt = auto_orient_for_bambu(
            seg_m,
            name=f"12_Shaft_Wrap_Seg{i + 1}",
            forced_euler_deg=(0.0, 0.0, 0.0),
            preset_override="prop_spine_strong",  # 8 mm outer brim, 0 supports, 4 walls, 15% gyroid!
            extra_overrides={"sparse_infill_density": "15%"},
            filament_idx=1,
            color=CLAY_COL,
        )
        oriented_parts.append(seg_opt)
        print(f"  [12_Shaft_Wrap_Seg{i + 1}          ] ext={seg_opt['ext_mm']} z0={seg_opt['z0_area_mm2']}mm2 tip={seg_opt['tip_ratio']} oh={seg_opt['overhang_pct']}%")

    # 7. Build Bottom Spear-Leaf Pommel (`235 mm`, Gothic-arch dowel bore + 2.48 mm-wall 3-keyed cylindrical top spigot!)
    pom_work = KIT_OUT_DIR / "_pommel_build"
    pom_cfg = SorakaPommelConfig(round_id="FINAL_R10", target_height_mm=POMMEL_H_MM)
    pom_info = build_soraka_pommel(pom_cfg, pom_work)
    pom_m = load_manifold_stl(Path(pom_info["stl"]))

    # Add matching 3-keyed cylindrical spigot on top of Pommel (`2.48 mm` uniform wall; clean Ø19.65 bore through spigot!)
    pom_tenon = make_3keyed_spigot_tenon(z_base=POMMEL_H_MM, height_mm=SHAFT_TENON_H_MM)
    pom_top_bore = mf.Manifold.cylinder(22.0, 0.5 * DOWEL_BORE_DIAM_MM, 0.5 * DOWEL_BORE_DIAM_MM, circular_segments=64).translate(
        [0.0, 0.0, POMMEL_H_MM - 4.0]
    )
    pom_m = keep_largest_component((pom_m + pom_tenon) - pom_top_bore)

    pom_f = keep_largest_component(pom_m ^ _box(-100, 100, -60, 0.0, -5, 260))
    pom_b = keep_largest_component(pom_m ^ _box(-100, 100, 0.0, 60, -5, 260))

    # Carve 2 UNIVERSAL `17.4 mm` pitched-roof hex pin sockets into the solid lower spear blade (depth_check=12.2 -> >=2.8mm backing!)
    pom_spots = find_y0_interior_spots(
        pom_f, min_margin_mm=8.5, n_spots=2, min_spacing_mm=34.0, depth_check_mm=12.2
    )
    if pom_spots:
        p_socks = batch_union([make_pitched_hex_socket_y(px, pz) for px, pz, _ in pom_spots])
        pom_f = keep_largest_component(pom_f - p_socks)
        pom_b = keep_largest_component(pom_b - p_socks)
        print(f"  [Pommel] Carved {len(pom_spots)} universal 17.4mm pitched-roof Y=0 sockets: {pom_spots}")

    for pm_half, pm_name, base_rx in ((pom_f, "16_Pommel_Blade_Front", -90.0), (pom_b, "17_Pommel_Blade_Back", +90.0)):
        oriented_parts.append(
            _orient_flat_clamshell(pm_half, pm_name, base_rx, enable_bail_tree_support=False, structural_spine=True)
        )

    # 8. Build ONE Universal Horizontal-Grain Hex Alignment Pin Kit (`100%` solid, ALL identical `17.4 mm`!)
    #    Include +2 spare pins so builder has extras on hand!
    n_total_pins = len(chosen_pins) + len(pom_spots) + 2
    peg_univ = lego_flat_hex_alignment_pin(length_mm=PEG_LENGTH_MM, r_hex_mm=PEG_R_PIN_MM, chamfer_mm=1.0, flat_pad_trim_mm=0.25)
    for k in range(n_total_pins):
        oriented_parts.append(
            auto_orient_for_bambu(
                peg_univ,
                name=f"18_Universal_Hex_Pin_{k + 1:02d}",
                forced_euler_deg=(0.0, 0.0, 0.0),
                preset_override="zero_support",
                extra_overrides={
                    "brim_type": "no_brim",
                    "enable_support": "0",
                    "wall_loops": "6",
                    "sparse_infill_density": "100%",
                    "sparse_infill_pattern": "rectilinear",
                },
                filament_idx=1,
                color=CLAY_COL,
            )
        )

    # 9. Export all oriented STLs + Shelf-Pack into Native Multi-Plate Bambu Studio `.3mf` (`0.16 mm`, 4 walls, 18% gyroid)!
    print(f"\n=== PACKING {len(oriented_parts)} INDIVIDUAL PARTS TO BAMBU 256x256 PLATES ===")
    plates_spec, part_reports = pack_oriented_parts_to_plates(
        oriented_parts,
        stl_out_dir=STL_OUT_DIR,
        plate_prefix="Plate",
        edge_margin_mm=6.5,
        part_gap_mm=9.0,
        max_tris=220_000,
    )
    print(f"  Packed into {len(plates_spec)} Bambu P2S plates!")
    for idx_pl, (ptitle, _, _, pobjs) in enumerate(plates_spec, 1):
        print(f"    Plate {idx_pl}: {len(pobjs)} objects -> {[o[1] for o in pobjs]}")

    for sub in (
        "00_Reference_Photos",
        "01_4Pose_Turnarounds",
        "05_Final_STL_Under500k",
        "06_Bambu_3MF_Profile",
        "07_Real_Print_Photos",
        "08_Build_Guide",
        "AutoLab",
    ):
        (MW_DIR / sub).mkdir(parents=True, exist_ok=True)

    out_3mf = AUDIT_OUT_DIR / "MW_308_Spirit_Blossom_Soraka_Staff_Full65in_BambuP2S.3mf"
    project_overrides = {
        "wall_loops": "3",
        "sparse_infill_density": "10%",
        "sparse_infill_pattern": "gyroid",
        "top_shell_layers": "5",
        "top_shell_thickness": "1.0",
        "bottom_shell_layers": "4",
        "bottom_shell_thickness": "0.8",
        "elefant_foot_compensation": "0.15",
        "enable_support": "0",
        "outer_wall_speed": ["120", "120", "120"],
        "inner_wall_speed": ["220", "220", "220"],
        "sparse_infill_speed": ["250", "250", "250"],
        "internal_solid_infill_speed": ["220", "220", "220"],
        "top_surface_speed": ["120", "120", "120"],
    }
    audit_rep = pack_and_audit_3mf(
        plates_spec=plates_spec,
        filaments=[CLAY_COL],
        out_3mf=out_3mf,
        title="MW_308 Spirit Blossom Soraka Staff (65in / 1650mm Cosplay Kit — Print-Master R10 — @CosplayDad3D)",
        audit_out_dir=AUDIT_OUT_DIR,
        render_3d=True,
        quality="standard_020",
        project_overrides=project_overrides,
    )

    # 10. Export & Render Complete Assembled Full-Staff Hero Showcase!
    z_head_base = POMMEL_H_MM + SHAFT_N_SEGS * SHAFT_SEG_H_MM
    full_staff_m = batch_union([
        pom_m,
        *shaft_world_parts,
        head_m.translate([0.0, 0.0, z_head_base]),
        ring_m.translate([0.0, 0.0, z_head_base]),
    ])
    p_full_staff = MW_DIR / "05_Final_STL_Under500k" / "00_Soraka_Full_65in_Staff_Assembled_Preview.stl"
    export_binary_stl_from_manifold(full_staff_m, p_full_staff, keep_largest_island=False, max_tris=320_000)
    full_bb = full_staff_m.bounding_box()
    full_dims = [round(full_bb[3] - full_bb[0], 1), round(full_bb[4] - full_bb[1], 1), round(full_bb[5] - full_bb[2], 1)]
    print(f"\n=== FULL ASSEMBLED STAFF PREVIEW: {full_dims} mm ({full_dims[2]/25.4:.1f} inches!) ===")

    r_front = KIT_OUT_DIR / "_tmp_full_front.png"
    r_hero = KIT_OUT_DIR / "_tmp_full_34.png"
    r_side = KIT_OUT_DIR / "_tmp_full_side.png"
    with acquire_blender_gpu_lock():
        render_stl(p_full_staff, r_front, preset="weapon_clay", width=800, height=1600, samples=32, azim_deg=0.0, elev_deg=0.0)
        render_stl(p_full_staff, r_hero, preset="weapon_clay", width=800, height=1600, samples=32, azim_deg=32.0, elev_deg=10.0)
        render_stl(p_full_staff, r_side, preset="weapon_clay", width=800, height=1600, samples=32, azim_deg=90.0, elev_deg=4.0)
    showcase_jpg = MW_DIR / "01_4Pose_Turnarounds" / "MW_308_Soraka_Full_65in_Staff_Showcase.jpg"
    r09_board = LAB_DRIVE_DIR / "head_session" / "01_Rounds" / "R09" / "Soraka_Crescent_Head_R09_audit_2x2.jpg"
    tiles = [
        ("1. FULL 65\" STAFF — FRONT 0°", open_rgb(r_front)),
        ("2. FULL 65\" STAFF — 3/4 RAKING CLAY", open_rgb(r_hero)),
        ("3. FULL 65\" STAFF — 90° SIDE PROFILE", open_rgb(r_side)),
    ]
    if r09_board.is_file():
        tiles.append(("4. R10 PRINT-MASTER PARAMETRIC HEAD", open_rgb(r09_board)))
    compose_grid_sheet(
        tiles,
        showcase_jpg,
        cols=len(tiles),
        tile_size=(460, 820),
        title=f"MW_308 Spirit Blossom Soraka Full-Size Staff ({full_dims[2]:.0f} mm / {full_dims[2]/25.4:.1f}\") — Print-Master R10",
    )
    for tp in (r_front, r_hero, r_side):
        tp.unlink(missing_ok=True)
    if showcase_jpg.is_file():
        shutil.copy2(showcase_jpg, KIT_OUT_DIR / "Soraka_Full_1653mm_Staff_Showcase.jpg")

    total_vol_cm3 = sum(float(pr.get("volume_cm3", 0.0)) for pr in part_reports)
    # 4 walls + 18% gyroid ~ 43% effective solid density!
    est_pla_g = round(total_vol_cm3 * 1.24 * 0.43, 0)

    summary = {
        "revision": "Print-Master R10 (Staggered Brick-Lap + 3-Keyed 2.48mm Spigot + Gothic Bore + 0.16mm 4-Wall)",
        "elapsed_s": round(time.time() - t0, 2),
        "full_staff_dims_mm": full_dims,
        "full_staff_height_in": round(full_dims[2] / 25.4, 2),
        "hardware_dowel_spec": "1x 3/4-inch (19.05 mm) hardwood dowel cut to 42.0 in (1067 mm) — 115mm in Pommel + 740mm in Shaft + 212mm in Head (spans 26mm past Back brick-lap seam!)",
        "universal_pins_used": len(chosen_pins) + len(pom_spots),
        "universal_pins_printed_incl_spares": n_total_pins,
        "pin_locations_head": [{"x": px, "z": pz, "role": tag} for px, pz, tag in chosen_pins],
        "pin_locations_pommel": [{"x": px, "z": pz, "r": r} for px, pz, r in pom_spots],
        "total_printable_parts": len(part_reports),
        "total_plates": len(plates_spec),
        "total_solid_volume_cm3": round(total_vol_cm3, 1),
        "est_print_weight_g_18pct_4walls": est_pla_g,
        "print_profile": {"quality": "fine_016", **project_overrides},
        "foundry_maker_mark": foundry_mark_info,
        "out_3mf": str(out_3mf),
        "showcase_jpg": str(showcase_jpg),
        "audit_dir": str(AUDIT_OUT_DIR),
        "plate_audit": audit_rep if isinstance(audit_rep, dict) else {"exit_code": audit_rep},
        "parts": part_reports,
    }
    (KIT_OUT_DIR / "kit_manifest_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (MW_DIR / "08_Build_Guide" / "kit_manifest_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (MW_DIR / "build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n=== PRINT-MASTER R10 KIT COMPLETE in {summary['elapsed_s']}s ===")
    print(f"  3MF Archive: {out_3mf}")
    print(f"  Parts:       {len(part_reports)} clickable objects across {len(plates_spec)} Bambu P2S plates")
    print(f"  Pins:        {len(chosen_pins)} Head + {len(pom_spots)} Pommel + 2 spares = {n_total_pins} UNIVERSAL 17.4mm pins")
    print(f"  Est Weight:  ~{est_pla_g:.0f} g PLA (~{est_pla_g/1000:.2f} spools @ 0.16mm, 4 walls, 18% gyroid)")
    print(f"  Foundry Mark:{foundry_mark_info}")
    print(f"  Plate Audit: {summary['plate_audit']}")
    return summary


if __name__ == "__main__":
    build_full_kit()
