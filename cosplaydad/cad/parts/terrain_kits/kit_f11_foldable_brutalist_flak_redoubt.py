#!/usr/bin/env python3
"""
FoldForge Kit F11 — Twin-Wing Folding Brutalist Flak Bunker & Stepped Command Deck
(`foldable_brutalist_flak_redoubt`)
===================================================================================
100% original, IP-safe, MakerWorld-Exclusive-ready Print-In-Place (PIP) Twin-Wing
Folding Brutalist Concrete Flak Bunker & Stepped AA Command Deck built strictly on
`manifold3d` (`0/0/0/1` watertight, support-free `<= 41 deg` FDM engineering, fits
ONE single `256x256` Bambu build plate!).

Round 2 Master Convergence Release (resolving ALL 12 Round 1 Blind Pro Critic findings!):
  - P0-1: FULL-HEIGHT CHAMFERED EXTERIOR SHIPLAP ARMOR CHEEK on Center Wall's right
          corner overlapping Right Wing's miter (`0.55 mm` slip clearance, `0.000000 mm^3`
          clash since Right Wing folds INWARD!) -> ZERO vertical daylight crack, ZERO
          Z=0 triangular notch, and 100% aligned horizontal belt/cornice lines across all 3 walls!
  - P0-2: UNINTERRUPTED MENACING PANORAMIC FLAK SLIT matching Concept F11 (removed
          off-center front mullion; deep 2-step `<= 40.3 deg` anti-ricochet casemate cheeks!).
  - P0-3: RAZOR-SHARP BRUTALIST SURFACE LANGUAGE — subtle `0.15 mm` poured-concrete tooth
          applied ONLY to raw concrete mass BEFORE unioning razor-crisp un-weathered bolted
          steel rain-hood visors, louver bezels, hex bolts, cornice clamps & hinges + crisp
          angular flat-bottomed chiseled concrete spall chips & circular formwork tie-holes!
  - P0-4: DELETED muddy lower-louver micro-glyphs; replaced with crisp circular brutalist
          concrete formwork tie-cone recesses & bolted armored inspection plates!
  - P1-5: MASSIVE MONUMENTAL BATTERED CORNER BUTTRESSES (`12.4 mm` wide flaring out to
          `v = -7.65 mm` plinth boots!), bold flared toe-buttress spurs flanking the lower
          louver, and chunky overhanging concrete C-clamp brackets wrapping over top cornice!
  - P1-6: CONCEPT-FAITHFUL 5 CHUNKY INDUSTRIAL INTERLOCKING HINGE KNUCKLES (`16.8 mm` tall
          each, `R = 5.25 mm`) with smooth `36`-segment cylindrical bearing caps & recessed hex bolts!
  - P1-7: ZERO BLANK INTERIOR/FOLDED BAYS — crisp interior concrete formwork grooves, circular
          tie-holes, bolted steel anti-spall embrasure collars, chamfered armored Poka-Yoke
          corbel joinery, full 3-face sculpted rear wing end-buttresses w/ vertical bolt columns,
          and flanged pipe mounting shoes at all conduit bases!
  - P1-8 & P2-10: DE-CROWDED AA COMMAND ROOF DECK (`Ø 55 mm` flat playable turret ring with
          generous walkway clearance front & rear, balanced left hatch & right ammo locker,
          deleted redundant front-left hinge cutout, tightened `0.42 mm` wall-deck seam,
          and beveled armored rear kick-plate tread strip!).
  - P2-9: BOLD UPRIGHT `30 mm` (`1.00 mm` crisp deboss) `COSPLAY / DAD 3D` Armorer's Shield
          centered on 100% SOLID DEAD-FLAT `Z = 0.000 mm` PEI underside!
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    embed_underside_foundry_shield,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import (
    beveled_x_plate,
    beveled_y_plate,
    build_beveled_wall_recess_y,
    build_pip_conical_hinge_pair,
    support_free_armored_louver_bank,
    support_free_hex_bolt,
)
from cosplaydad.cad.parts.terrain_weathering import WeatheringConfig, apply_terrain_weathering


# ==============================================================================
# 1. Parametric Configuration & Exact 120-deg Interdigitated Z-Fold Constants
# ==============================================================================
@dataclass
class FoldForgeF11Config:
    # Deployed 120-deg Trapezoidal Fortress Crescent dimensions
    # Center exterior faces -Y (FRONT), interior faces +Y (REAR) -> matches Hero 3/4 (-38 deg)!
    center_ext_half_w_mm: float = 52.0       # Center exterior span = 104.0 mm
    wing_ext_len_mm: float = 72.0            # Left & Right canted flank wings = 72.0 mm each

    # Local wall cross-section planes (local v: -v = Exterior front, +v = Interior rear)
    # Bold brutalist Atlantic-Wall exterior batter headroom (`3.55 mm` flare from -4.20 -> -7.75 mm!)
    v_ext_core_mm: float = -4.20             # Main battered concrete reference plane
    v_ext_min_mm: float = -7.50              # Hard exterior relief bound -> dramatic flared concrete plinth boots & ~44.9 mm fold!
    v_parapet_in_mm: float = +0.80           # Upper parapet interior face (4.80 mm brutalist parapet rim!)
    v_int_core_mm: float = +3.60             # Lower bunker interior concrete face (7.80-9.60 mm solid ferrocrete!)
    v_int_flat_max_mm: float = +4.20         # Flat lower interior relief bound (outside interdigitated corbels)
    v_corbel_tip_mm: float = +7.80           # Deep 4.20 mm sculpted steel-and-concrete roof corbel shelf!

    # Vertical elevation milestones (Exact 3.00" = 76.20 mm AA Command Roof Deck!)
    # Aligned horizontal cornice/molding bands across ALL 3 walls (`z_cornice_top = 86.40 mm`),
    # with Center Wall's overhanging buttress clamp caps crowning cleanly at `88.00 mm`!
    ledge_z_mm: float = 68.60                # Roof-deck corbel ledge top (0.10 mm below seat -> 0 clash!)
    deck_seat_z_mm: float = 68.70            # Drop-in AA roof deck bottom elevation when seated
    deck_thick_mm: float = 7.50              # -> Exact playable AA gun deck Z = 76.200 mm!
    wall_cornice_z_mm: float = 86.40         # Aligned brutalist cornice height across Center + Left + Right!
    center_clamp_top_z_mm: float = 88.20     # Overhanging concrete cornice clamp caps on Center Wall
    wing_clamp_top_z_mm: float = 87.60       # Overhanging concrete cornice clamp caps on Left/Right Wings
    deck_shield_rise_mm: float = 12.60       # Chamfered AA flak parapet blast shields -> Z = 88.80 mm!

    # Dual Full-Height 5-Knuckle Chunky Industrial Upward-Cone Armored Barrel PIP Hinges (Concept F11!)
    hinge_total_h_mm: float = 84.00          # 5 massive industrial knuckles x 16.80 mm each!
    hinge_n_knuckles: int = 5                # Even (0,2,4) = Center Wall; Odd (1,3) = Left/Right Wings
    hinge_outer_r_mm: float = 5.20           # Bold monumental armored barrel radius
    hinge_band_r_mm: float = 5.55            # Smooth 36-seg chamfered knuckle collar band
    hinge_pin_r_mm: float = 3.25             # Upward-only 40.7 deg conical pin base radius
    hinge_radial_clear_mm: float = 0.46      # Strict 0.46 mm radial PIP clearance (bore R = 6.01 mm)
    hinge_axial_clear_mm: float = 0.45       # Strict 0.45 mm axial knuckle clearance
    hinge_ext_fold_gap_mm: float = 0.65      # 2 x 0.65 = 1.30 mm exterior folded face gap at H_L
    hinge_int_mid_offset_mm: float = 2.40    # H_R sits 2.40 mm inside v_int_flat_max -> >=1.20 mm nested corbel gap!
    miter_half_gap_mm: float = 0.28          # Ultra-crisp 0.56 mm precision vertical joint

    # Interdigitated Sculpted Corbel Piers & Tapered Poka-Yoke Locking Tenons (ZERO fold clash!)
    tenon_len_mm: float = 12.00
    tenon_width_mm: float = 2.40
    tenon_h_mm: float = 3.55                 # 68.60 -> 72.15 mm (local inside deck = 3.45 mm!)
    tenon_clear_mm: float = 0.36
    tenon_v_center_mm: float = +4.45         # Centered cleanly on [+0.80, +7.80] bearing shelf!

    # Drop-In Trapezoidal Brutalist AA Roof Deck (De-crowded turret ring + tight wall fit!)
    deck_wall_gap_mm: float = 0.48           # Tight crisp 0.48 mm slip-fit seam inside bunker walls!
    deck_rear_y_mm: float = +67.50           # Rear command apron edge
    gun_ring_center_y_mm: float = +35.00     # Centered with generous concrete walkway breathing room front & rear!
    gun_ring_curb_in_r_mm: float = 27.60     # Ø 55.2 mm flat playable circular AA gun pad -> fits_50mm=True!
    gun_ring_curb_out_r_mm: float = 31.00    # Crisp chamfered concrete turret curb (zero edge kissing!)

    # Subtle Cast-Ferrocrete Tooth (concrete mass ONLY) & Bold Upright Foundry Maker's Mark
    apply_weathering: bool = True
    wall_weather_amp_mm: float = 0.15        # Crisp drybrush aggregate tooth (ZERO melty smears!)
    deck_weather_amp_mm: float = 0.12
    embed_foundry_mark: bool = True
    foundry_shield_w_mm: float = 30.0        # Bold high-contrast 30 mm Armorer's Shield!
    foundry_shield_depth_mm: float = 1.00    # Crisp deep V-groove (< 1.05 mm verify band!)

    seed: int = 1102

    @property
    def cos30(self) -> float:
        return math.sqrt(3.0) * 0.5

    @property
    def tan30(self) -> float:
        return 1.0 / math.sqrt(3.0)

    @property
    def hinge_clear_r_mm(self) -> float:
        return self.hinge_band_r_mm + self.hinge_radial_clear_mm

    @property
    def deck_top_z_mm(self) -> float:
        return self.deck_seat_z_mm + self.deck_thick_mm

    @property
    def hinge_left_xy(self) -> Tuple[float, float]:
        """Exterior Front-Left Hero Barrel Hinge axis on the 120-deg exterior angle bisector."""
        p_ext = (-self.center_ext_half_w_mm, self.v_ext_core_mm)
        relief_d = self.v_ext_core_mm - self.v_ext_min_mm  # 3.55 mm
        step = (relief_d + self.hinge_ext_fold_gap_mm) / self.cos30
        return (p_ext[0] - 0.5 * step, p_ext[1] - self.cos30 * step)

    @property
    def hinge_right_xy(self) -> Tuple[float, float]:
        """Interior Front-Right Barrel Hinge axis on the 120-deg interior angle bisector."""
        t_core = self.v_int_core_mm - self.v_ext_core_mm  # 7.80 mm
        p_int = (self.center_ext_half_w_mm - t_core * self.tan30, self.v_int_core_mm)
        relief_in = self.v_int_flat_max_mm - self.v_int_core_mm  # 0.60 mm
        step = (relief_in + self.hinge_int_mid_offset_mm) / self.cos30
        return (p_int[0] - 0.5 * step, p_int[1] + self.cos30 * step)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["hinge_left_xy"] = [round(v, 3) for v in self.hinge_left_xy]
        d["hinge_right_xy"] = [round(v, 3) for v in self.hinge_right_xy]
        d["hinge_clear_r_mm"] = round(self.hinge_clear_r_mm, 3)
        d["deck_top_z_mm"] = round(self.deck_top_z_mm, 3)
        return d


# ==============================================================================
# 2. Core Math, Clipping & Crisp Support-Free Brutalist Concrete Primitives
# ==============================================================================
def _rotate_around_z_point(m: mf.Manifold, cx: float, cy: float, angle_deg: float) -> mf.Manifold:
    if abs(angle_deg) <= 1e-7 or m.is_empty():
        return m
    return m.translate([-cx, -cy, 0.0]).rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0])


def _clip_to_halfplane_2d(
    m: mf.Manifold,
    px: float,
    py: float,
    nx: float,
    ny: float,
    span: float = 340.0,
    z_min: float = -10.0,
    z_max: float = 140.0,
) -> mf.Manifold:
    """Keep strictly the half-space `(x - px)*nx + (y - py)*ny >= 0`."""
    if m.is_empty():
        return m
    n_len = math.hypot(nx, ny)
    if n_len < 1e-9:
        return m
    ux, uy = nx / n_len, ny / n_len
    tx, ty = -uy, ux
    poly = ensure_ccw(
        [
            (px - tx * span, py - ty * span),
            (px + tx * span, py + ty * span),
            (px + tx * span + ux * span, py + ty * span + uy * span),
            (px - tx * span + ux * span, py - ty * span + uy * span),
        ]
    )
    hs = mf.Manifold.extrude(mf.CrossSection([poly]), z_max - z_min).translate([0.0, 0.0, z_min])
    return m ^ hs


def _orient_louver_y(
    width_x: float,
    height_z: float,
    y_surface: float,
    z0: float,
    outward_sign: float = -1.0,
    recess_depth: float = 3.1,
    fin_proud: float = 2.30,
    n_fins: int = 5,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Reuses canonical `support_free_armored_louver_bank` (`39.3 deg` fins!) onto a Y-normal wall."""
    cav_x, fins_x = support_free_armored_louver_bank(
        width_y=width_x,
        height_z=height_z,
        recess_depth_x=recess_depth,
        fin_proud_x=fin_proud,
        n_fins=n_fins,
        outward_sign=1.0,
    )
    rot_z = -90.0 if outward_sign < 0.0 else +90.0
    cav = cav_x.rotate([0.0, 0.0, rot_z]).translate([0.0, y_surface, z0])
    fins = fins_x.rotate([0.0, 0.0, rot_z]).translate([0.0, y_surface, z0])
    return cav, fins


def _build_formwork_tie_hole_y(
    cx: float,
    cz: float,
    y_surface: float,
    r_outer: float = 1.65,
    depth: float = 1.35,
    outward_sign: float = -1.0,
) -> mf.Manifold:
    """
    Authentic brutalist poured-concrete circular formwork tie-rod cone recess (`<= 40 deg` upper cone,
    ZERO overhang, razor-crisp architectural concrete signature!).
    """
    s = float(outward_sign)
    r_in = max(0.55, r_outer * 0.45)
    # Sloped teardrop/cone axis shifted cleanly down inside so upper soffit <= 40 deg!
    y_out = y_surface + s * 1.8
    y_in = y_surface - s * depth
    n = 12
    angs = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    r0 = np.asarray([(cx + r_outer * 1.25 * math.cos(a), y_out, cz + r_outer * 1.25 * math.sin(a) + (1.8 * 1.15 if math.sin(a) > 0 else 0.0)) for a in angs], dtype=np.float64)
    r1 = np.asarray([(cx + r_outer * math.cos(a), y_surface, cz + r_outer * math.sin(a)) for a in angs], dtype=np.float64)
    r2 = np.asarray([(cx + r_in * math.cos(a), y_in, cz + r_in * math.sin(a) - (depth * 1.12 * max(0.0, math.sin(a)))) for a in angs], dtype=np.float64)
    rings = [r0, r1, r2] if s < 0 else [r2, r1, r0]
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _build_faceted_spall_chip_y(
    cx: float,
    cz: float,
    y_surface: float,
    ru: float,
    rz: float,
    depth: float = 1.45,
    outward_sign: float = -1.0,
    seed: int = 1,
) -> mf.Manifold:
    """
    Razor-crisp, flat-bottomed, angular faceted concrete spall chip (6-7 crisp chiseled
    polygonal edges, strictly `<= 39.8 deg` upper overhang facet — NEVER melty or wavy!).
    """
    rng = np.random.default_rng(seed)
    n_pts = 7
    angs = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False) + rng.uniform(0.0, 0.45)
    r_jit = rng.uniform(0.74, 1.18, size=n_pts)
    s = float(outward_sign)
    y_out = y_surface + s * 2.2
    y_in = y_surface - s * depth
    brow_drop = depth * 1.22  # 39.3 deg upper cleaved concrete plane!

    ring_out: List[Tuple[float, float, float]] = []
    ring_surf: List[Tuple[float, float, float]] = []
    ring_in: List[Tuple[float, float, float]] = []
    for k, ang in enumerate(angs):
        ca, sa = math.cos(float(ang)), math.sin(float(ang))
        dx = ru * float(r_jit[k]) * ca
        dz = rz * float(r_jit[k]) * sa
        ring_out.append((cx + dx * 1.12, y_out, cz + dz * 1.12 + (2.2 * 1.20 if sa > 0 else 0.0)))
        ring_surf.append((cx + dx, y_surface, cz + dz))
        dz_in = dz * 0.54 - (brow_drop * max(0.0, sa))
        ring_in.append((cx + dx * 0.54, y_in, cz + dz_in))
    rings = [
        np.asarray(ring_out, dtype=np.float64),
        np.asarray(ring_surf, dtype=np.float64),
        np.asarray(ring_in, dtype=np.float64),
    ]
    if s > 0:
        rings = list(reversed(rings))
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _build_stepped_flak_embrasure_cutter(
    cx: float,
    slit_w: float,
    slit_h: float,
    z_slit_bot: float,
    y_ext: float,
    y_int: float,
) -> mf.Manifold:
    """
    Deep, menacing, uninterrupted stepped anti-ricochet brutalist artillery/flak observation
    embrasure cutter (Concept F11 iconic horizontal concrete firing slit!):
      - Deep 2-step chamfered anti-ricochet concrete cheeks on `-Y` exterior
      - Clean uninterrupted panoramic firing slit (`slit_w x slit_h`, ZERO off-center pillar!)
      - Splayed anti-spall concrete cheeks on `+Y` interior
      - STRICTLY `<= 40.0 deg` sloped upper lintel soffits on BOTH exterior & interior!
    """
    z_slit_top = z_slit_bot + slit_h
    ym = 0.5 * (y_ext + y_int)

    def _rect_ring(yv: float, hw: float, zb: float, zt: float, ch: float = 1.4) -> np.ndarray:
        c = min(ch, hw * 0.28, max(0.4, (zt - zb) * 0.30))
        return np.asarray(
            [
                [cx - hw + c, yv, zb],
                [cx + hw - c, yv, zb],
                [cx + hw, yv, zb + c],
                [cx + hw, yv, zt - c],
                [cx + hw - c, yv, zt],
                [cx - hw + c, yv, zt],
                [cx - hw, yv, zt - c],
                [cx - hw, yv, zb + c],
            ],
            dtype=np.float64,
        )

    # Outer 2-step anti-ricochet stepped bunker casemate opening (`-Y` exterior)
    y_step1 = y_ext + 1.95
    y_throat_ext = ym - 0.85
    dz_step2 = max(1.0, (y_throat_ext - y_step1) * 1.20)

    z_top_throat = z_slit_top - 1.15
    z_top_step1 = z_top_throat + dz_step2
    z_top_ext_lip = z_top_step1 + 1.95 * 1.20
    z_top_ext_out = z_top_ext_lip + 3.4 * 1.20

    hw_s0 = slit_w * 0.5
    hw_s1 = hw_s0 + 4.4
    hw_s2 = hw_s0 + 9.0
    zb_s1 = z_slit_bot - 2.6
    zb_s2 = z_slit_bot - 5.2

    ext_funnel = loft_rings_manifold(
        [
            _rect_ring(y_ext - 3.4, hw_s2 + 1.5, zb_s2 - 0.8, z_top_ext_out, ch=2.2),
            _rect_ring(y_ext, hw_s2, zb_s2, z_top_ext_lip, ch=2.0),
            _rect_ring(y_step1, hw_s1, zb_s1, z_top_step1, ch=1.5),
            _rect_ring(y_throat_ext, hw_s0, z_slit_bot, z_top_throat, ch=0.8),
            _rect_ring(ym + 0.35, hw_s0, z_slit_bot, z_top_throat, ch=0.8),
        ],
        cap_start=True,
        cap_end=True,
    )

    # Interior anti-spall splayed embrasure funnel (`+Y` interior)
    y_throat_int = ym + 0.20
    dz_int = max(1.0, (y_int - y_throat_int) * 1.20)
    z_top_int_lip = z_top_throat + dz_int
    z_top_int_out = z_top_int_lip + 3.2 * 1.20

    int_funnel = loft_rings_manifold(
        [
            _rect_ring(y_throat_int - 0.5, hw_s0, z_slit_bot, z_top_throat, ch=0.8),
            _rect_ring(y_int, hw_s0 + 4.4, z_slit_bot - 2.2, z_top_int_lip, ch=1.5),
            _rect_ring(y_int + 3.2, hw_s0 + 5.8, z_slit_bot - 3.0, z_top_int_out, ch=1.8),
        ],
        cap_start=True,
        cap_end=True,
    )

    return batch_union([ext_funnel, int_funnel])


def _build_vertical_vent_stack_y(
    cx: float,
    y_surface: float,
    z0: float,
    z1: float,
    radius: float = 1.85,
    outward_sign: float = -1.0,
    clamp_zs: Sequence[float] = (),
    with_flanged_base_shoe: bool = True,
) -> mf.Manifold:
    """
    Support-free riveted vertical cylindrical exhaust/ventilation stack w/ 40-deg flanged
    wall-mounting base shoe (P2-12!), bolted U-clamps, and smooth 24-seg cylindrical pipe!
    """
    s = float(outward_sign)
    cy = y_surface + s * (radius * 0.56)
    cone_h = radius * 1.24
    bolt_ax = "-Y" if s < 0 else "+Y"

    parts: List[mf.Manifold] = [
        mf.Manifold.cylinder(max(2.0, z1 - z0), radius, radius, 24).translate([cx, cy, z0]),
        mf.Manifold.cylinder(1.2, radius, radius * 0.62, 24).translate([cx, cy, z1 - 0.05]),
    ]
    if z0 > 1.5:
        parts.append(mf.Manifold.cylinder(cone_h + 0.3, 0.40, radius, 24).translate([cx, cy, z0 - cone_h]))
    y_a = min(y_surface - s * 1.2, cy)
    y_b = max(y_surface - s * 1.2, cy)
    parts.append(box_xyz(cx - radius * 0.72, cx + radius * 0.72, y_a, y_b, max(0.0, z0 - cone_h * 0.7), z1))

    # Crisp flanged wall-mounting base shoe & top cap bracket (eliminates abrupt mid-wall pipe stops!)
    if with_flanged_base_shoe:
        shoe_z0 = max(1.0, z0 - 2.6)
        shoe_z1 = z0 + 2.4
        parts.append(
            beveled_y_plate(cx - radius - 1.9, cx + radius + 1.9, shoe_z0, shoe_z1, y_surface, radius * 1.05, outward_sign=s, anchor_mm=1.4)
        )
        for sx_b in (-1.0, +1.0):
            parts.append(
                support_free_hex_bolt(r_base=0.78, proud_mm=0.45, axis=bolt_ax, anchor_mm=0.8).translate(
                    [cx + sx_b * (radius + 0.9), y_surface + s * (radius * 0.95), 0.5 * (shoe_z0 + shoe_z1)]
                )
            )
        # Matching top flange collar
        parts.append(
            beveled_y_plate(cx - radius - 1.6, cx + radius + 1.6, z1 - 2.4, z1 + 0.6, y_surface, radius * 0.90, outward_sign=s, anchor_mm=1.4)
        )

    # Riveted U-clamp collar bands with crisp proud hex bolts
    for cz in clamp_zs:
        if z0 + 3.0 < cz < z1 - 3.0:
            parts.append(mf.Manifold.cylinder(0.95, radius, radius + 0.62, 24).translate([cx, cy, cz - 1.65]))
            parts.append(mf.Manifold.cylinder(1.35, radius + 0.62, radius + 0.62, 24).translate([cx, cy, cz - 0.70]))
            parts.append(mf.Manifold.cylinder(0.80, radius + 0.62, radius, 24).translate([cx, cy, cz + 0.65]))
            parts.append(
                beveled_y_plate(cx - radius - 1.6, cx + radius + 1.6, cz - 1.5, cz + 1.5, y_surface, 0.95, outward_sign=s, anchor_mm=1.2)
            )
            parts.append(
                support_free_hex_bolt(r_base=0.92, proud_mm=0.56, axis=bolt_ax, anchor_mm=0.8).translate(
                    [cx, cy + s * (radius + 0.55), cz]
                )
            )
    return batch_union(parts)


def _build_recessed_interior_blast_door(
    cx: float,
    y_int_surface: float,
    z0: float = 2.2,
    width: float = 22.0,
    height: float = 33.5,
    recess_d: float = 2.6,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Support-free `<= 40.3 deg` recessed armored bulkhead blast-door hatch on `+Y` interior wall."""
    cav = build_beveled_wall_recess_y(
        cx - width * 0.5,
        cx + width * 0.5,
        z0,
        z0 + height,
        y_int_surface,
        depth_mm=recess_d,
        outward_sign=+1.0,
        ch_corner=3.2,
    )
    y_door = y_int_surface - recess_d
    adds: List[mf.Manifold] = []
    frame_t = 2.4
    adds.append(beveled_y_plate(cx - width * 0.5 - frame_t, cx - width * 0.5 + 0.4, z0 - 0.4, z0 + height + 1.6, y_int_surface, 0.55, outward_sign=+1.0, anchor_mm=1.6))
    adds.append(beveled_y_plate(cx + width * 0.5 - 0.4, cx + width * 0.5 + frame_t, z0 - 0.4, z0 + height + 1.6, y_int_surface, 0.55, outward_sign=+1.0, anchor_mm=1.6))
    adds.append(beveled_y_plate(cx - width * 0.5 - frame_t, cx + width * 0.5 + frame_t, z0 + height - 0.4, z0 + height + 2.4, y_int_surface, 0.55, outward_sign=+1.0, anchor_mm=1.6))

    adds.append(beveled_y_plate(cx - width * 0.44, cx + width * 0.44, z0 + 1.2, z0 + height - 4.2, y_door, 1.05, outward_sign=+1.0, anchor_mm=1.5))
    for rz_f in (0.22, 0.72):
        rz = z0 + height * rz_f
        adds.append(beveled_y_plate(cx - width * 0.42, cx + width * 0.42, rz - 1.9, rz + 1.9, y_door + 0.95, 1.05, outward_sign=+1.0, anchor_mm=1.4))
    for hz in (z0 + height * 0.22, z0 + height * 0.72):
        adds.append(beveled_y_plate(cx - width * 0.46, cx - width * 0.30, hz - 2.6, hz + 2.6, y_door + 1.2, 1.15, outward_sign=+1.0, anchor_mm=1.2))

    wz = z0 + height * 0.47
    y_w = y_door + 1.15
    hub = support_free_hex_bolt(r_base=2.2, proud_mm=1.35, axis="+Y", anchor_mm=1.2, sides=8).translate([cx + 0.8, y_w, wz])
    rim_out = support_free_hex_bolt(r_base=5.8, proud_mm=1.40, axis="+Y", anchor_mm=1.1, sides=8).translate([cx + 0.8, y_w, wz])
    rim_in = mf.Manifold.cylinder(4.0, 3.6, 3.6, 8).rotate([-90.0, 0.0, 0.0]).translate([cx + 0.8, y_w - 0.8, wz])
    spokes = [
        beveled_y_plate(-0.85, 0.85, -4.6, 4.6, y_w, 1.20, outward_sign=+1.0, anchor_mm=1.1)
        .rotate([0.0, ang, 0.0])
        .translate([cx + 0.8, 0.0, wz])
        for ang in (0.0, 60.0, 120.0)
    ]
    adds.append(batch_union([hub, rim_out - rim_in, *spokes]))
    for rx in (cx - width * 0.5 - 1.1, cx + width * 0.5 + 1.1):
        for rz in (z0 + 4.5, z0 + 14.5, z0 + 24.5, z0 + height + 0.8):
            adds.append(support_free_hex_bolt(r_base=0.88, proud_mm=0.45, axis="+Y", anchor_mm=0.9).translate([rx, y_int_surface + 0.48, rz]))
    return cav, batch_union(adds)


# ==============================================================================
# 3. Full-Height 5-Knuckle Chunky Industrial Upward-Cone Barrel PIP Hinge (36-seg!)
# ==============================================================================
def _build_armored_pip_hinge_at(
    cfg: FoldForgeF11Config,
    hx: float,
    hy: float,
    center_arm_angle_deg: float,
    center_clip_planes: Sequence[Tuple[float, float, float, float]],
    wing_arm_angle_deg: float,
    wing_clip_planes: Sequence[Tuple[float, float, float, float]],
    arm_len_mm: float = 16.5,
    arm_half_w_mm: float = 3.9,
    is_hero_exterior: bool = True,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Concept-Faithful 5-Knuckle Chunky Industrial Armored Barrel PIP Hinge (P1-6!):
      - 5 massive `16.8 mm`-tall stacked knuckles built on `build_pip_conical_hinge_pair`
        (upward-only `40.7 deg` conical pins, `0.46 mm` radial / `0.45 mm` axial clearance!).
      - Smooth `36`-segment cylindrical bearing collar rings & chamfered cylindrical bearing
        cap finial with recessed hex socket (eliminates octagonal low-poly top caps in `2x2 P3`!).
      - `40 deg`-sloped underside anchor webs starting strictly outside conical pin bore (`r >= 4.16 mm`).
      - Crisp `0.75 mm x 45 deg` Z=0 elephant's-foot chamfer on bottom knuckle `k=0`!
    """
    c_barrels, w_barrels = build_pip_conical_hinge_pair(
        total_h=cfg.hinge_total_h_mm,
        outer_r=cfg.hinge_outer_r_mm,
        pin_r=cfg.hinge_pin_r_mm,
        clearance_mm=cfg.hinge_axial_clear_mm,
        n_knuckles=cfg.hinge_n_knuckles,
    )
    c_barrels = c_barrels.translate([hx, hy, 0.0])
    w_barrels = w_barrels.translate([hx, hy, 0.0])

    n_k = cfg.hinge_n_knuckles
    kh = cfg.hinge_total_h_mm / float(n_k)  # 16.80 mm chunky knuckles!
    c_ax = cfg.hinge_axial_clear_mm
    r_out = cfg.hinge_outer_r_mm
    r_bnd = cfg.hinge_band_r_mm
    r_arm_start = cfg.hinge_pin_r_mm + cfg.hinge_radial_clear_mm + 0.45

    c_parts: List[mf.Manifold] = [c_barrels]
    w_parts: List[mf.Manifold] = [w_barrels]

    for k in range(n_k):
        zb = k * kh + (c_ax * 0.5 if k > 0 else 0.0)
        zt = (k + 1) * kh - (c_ax * 0.5 if k < n_k - 1 else 0.0)
        zm = 0.5 * (zb + zt)

        # Smooth 36-segment HOLLOW armored barrel collar jacket (strictly outside conical pin bore!)
        band_out = batch_union(
            [
                mf.Manifold.cylinder(0.75, r_out, r_bnd, 36).translate([hx, hy, zb + 1.8]),
                mf.Manifold.cylinder(max(2.0, (zt - zb) - 4.8), r_bnd, r_bnd, 36).translate([hx, hy, zb + 2.55]),
                mf.Manifold.cylinder(0.75, r_bnd, r_out, 36).translate([hx, hy, zt - 2.25]),
            ]
        )
        band_bore = mf.Manifold.cylinder(kh + 2.0, r_out - 0.70, r_out - 0.70, 36).translate([hx, hy, zb - 1.0])
        band = band_out - band_bore

        # Heavy beveled armored anchor web (starts outside conical pin bore; 39-deg sloped underside for k>=1!)
        ang = center_arm_angle_deg if (k % 2 == 0) else wing_arm_angle_deg
        clip_planes = center_clip_planes if (k % 2 == 0) else wing_clip_planes
        arm_z0 = zb if k == 0 else zb + 0.65
        arm_z1 = zt - 0.65 if k < n_k - 1 else zt - 0.45
        if k == 0:
            arm = box_xyz(r_arm_start, arm_len_mm, -arm_half_w_mm, +arm_half_w_mm, arm_z0, arm_z1)
        else:
            arm_xz = [
                (r_arm_start, min(arm_z1 - 2.4, arm_z0 + 4.4)),
                (r_arm_start + 3.5, arm_z0),
                (arm_len_mm, arm_z0),
                (arm_len_mm, arm_z1),
                (r_arm_start, arm_z1),
            ]
            arm = extrude_xz_profile(arm_xz, -arm_half_w_mm, +arm_half_w_mm)
        arm = arm.rotate([0.0, 0.0, ang]).translate([hx, hy, 0.0])
        for px, py, nx, ny in clip_planes:
            arm = _clip_to_halfplane_2d(arm, px, py, nx, ny)

        if k % 2 == 0:
            c_parts.extend([band, arm])
        else:
            w_parts.extend([band, arm])

    # Smooth 36-segment cylindrical armored bearing cap finial with recessed industrial hex socket!
    z_top = cfg.hinge_total_h_mm
    cap_h = 2.6 if is_hero_exterior else 1.8
    cap = batch_union(
        [
            mf.Manifold.cylinder(1.0, r_out, r_bnd, 36).translate([hx, hy, z_top - 0.2]),
            mf.Manifold.cylinder(cap_h, r_bnd, r_out * 0.72, 36).translate([hx, hy, z_top + 0.75]),
        ]
    )
    hex_sock = mf.Manifold.cylinder(1.6, 1.85, 2.05, 6).translate([hx, hy, z_top + cap_h - 0.55])
    c_parts.append(cap - hex_sock)

    c_full = batch_union(c_parts)
    w_full = batch_union(w_parts)

    # Crisp 0.75 mm x 45 deg elephant's-foot Z=0 chamfer on bottom knuckle k=0
    ef_out = mf.Manifold.cylinder(1.2, r_bnd + 1.5, r_bnd + 1.5, 36).translate([hx, hy, -0.2])
    ef_cone = mf.Manifold.cylinder(0.85, r_out - 0.75, r_out + 0.15, 36).translate([hx, hy, -0.05])
    c_full = c_full - (ef_out - ef_cone)

    return clamp_z0_flat(c_full), w_full


# ==============================================================================
# 4. Sculpted Brutalist Cast-Ferrocrete Wall Panel Builder (Center / Left / Right)
# ==============================================================================
def _build_local_flak_wall_panel(
    cfg: FoldForgeF11Config,
    u0: float,
    u1: float,
    role: str,  # "center" | "left_wing" | "right_wing"
) -> mf.Manifold:
    """
    Build one monumental battered brutalist cast-ferrocrete flak bunker wall panel in local `(u, v, z)`:
      - Phase 1 (Poured Concrete Mass): Monolithic battered bunker wall + massive flared corner buttresses
        + deep stepped anti-ricochet firing slit + crisp subtle `0.15 mm` cast_ferrocrete tooth + angular
        chiseled spall chips + formwork grooves & circular tie-rod cone holes!
      - Phase 2 (Crisp Un-Weathered Steel & Armored Hardware): Bolted steel rain-hood visors, `39.3 deg`
        armored storm-louver grilles, overhanging cornice clamp caps, hex bolts, interior blast door,
        shell rack, flanged ventilation stacks, sculpted end-caps & chamfered armored corbel joinery!
    """
    is_center = role == "center"
    is_left = role == "left_wing"
    is_right = role == "right_wing"

    v_par_in = cfg.v_parapet_in_mm     # +0.80
    v_int = cfg.v_int_core_mm          # +3.60
    z_ledge = cfg.ledge_z_mm           # 68.60
    z_cornice = cfg.wall_cornice_z_mm  # 86.40 (100% aligned horizontal cornice height across ALL 3 walls!)
    z_clamp = cfg.center_clamp_top_z_mm if is_center else cfg.wing_clamp_top_z_mm

    # --- PHASE 1: MONOLITHIC BATTERED POURED-CONCRETE MASS ---
    # Stronger Atlantic-Wall concrete batter: grounded heavy plinth (-6.15 mm at Z=0..7) sloping boldly
    # back to -4.60 mm at Z=18 -> -3.85 mm at Z=68.6 -> crisp beveled heavy cornice band to z_cornice!
    wall_yz = [
        (-6.10, 0.0),
        (+3.60, 0.0),
        (+3.60, z_ledge),
        (v_par_in, z_ledge),
        (v_par_in, z_cornice),
        (-3.20, z_cornice),
        (-4.50, z_cornice - 2.00),
        (-4.50, 71.0),
        (-3.90, 68.6),
        (-4.55, 18.0),
        (-6.10, 7.2),
    ]
    concrete_parts: List[mf.Manifold] = [extrude_yz_profile(wall_yz, u0 - 2.5, u1 + 2.5)]
    concrete_cuts: List[mf.Manifold] = []
    hardware_cuts: List[mf.Manifold] = []
    hardware_adds: List[mf.Manifold] = []
    corbel_adds: List[mf.Manifold] = []

    # Helper: MASSIVE Concept-F11 Battered Flared Concrete Buttress Pier + Overhanging Cornice C-Clamp!
    def _add_monumental_buttress(
        bx: float,
        half_w: float,
        base_out_v: float = -7.42,
        mid_out_v: float = -5.95,
        top_out_v: float = -5.45,
    ) -> None:
        # Sweeping battered concrete pier flaring boldly wide at the grounded plinth boot!
        p_yz = [
            (base_out_v, 0.0),
            (-2.4, 0.0),
            (-2.4, z_cornice + 0.2),
            (top_out_v + 0.80, z_cornice + 0.2),
            (top_out_v, z_cornice - 1.5),
            (mid_out_v, 36.0),
            (base_out_v + 0.45, 18.5),
            (base_out_v, 8.2),
        ]
        pier = extrude_yz_profile(p_yz, bx - half_w, bx + half_w)
        # Bold 45-deg brutalist vertical corner chamfers along outer edges of buttress pier
        ch_w = min(1.85, half_w * 0.32)
        for sx in (-1.0, +1.0):
            ex_c = bx + sx * half_w
            ch_poly = ensure_ccw(
                [
                    (ex_c + sx * 2.5, base_out_v - 2.5),
                    (ex_c - sx * ch_w, base_out_v - 2.5),
                    (ex_c + sx * 0.25, base_out_v + ch_w + 2.4),
                    (ex_c + sx * 2.5, base_out_v + ch_w + 2.4),
                ]
            )
            pier = pier - mf.Manifold.extrude(mf.CrossSection([ch_poly]), z_cornice + 6.0).translate([0.0, 0.0, -2.0])
        concrete_parts.append(pier)

        # Crisp un-weathered armored plinth shoe & mid-height clamping collar band + proud hex bolts
        hardware_adds.append(beveled_y_plate(bx - half_w - 0.35, bx + half_w + 0.35, 0.0, 8.2, -5.80, 1.85, outward_sign=-1.0, anchor_mm=2.2))
        hardware_adds.append(beveled_y_plate(bx - half_w - 0.30, bx + half_w + 0.30, 32.0, 36.4, -4.65, 1.85, outward_sign=-1.0, anchor_mm=2.0))
        hardware_adds.append(support_free_hex_bolt(r_base=1.22, proud_mm=0.72, axis="-Y", anchor_mm=1.0).translate([bx, -6.42, 34.2]))

        # ICONIC CONCEPT-F11 OVERHANGING CONCRETE-AND-STEEL CORNICE C-CLAMP HOOD!
        # Boldly clamps UP AND OVER the top cornice (`Z = 71..z_clamp`, strictly <= 40 deg underside!)
        cap_yz = [
            (-4.2, z_cornice - 17.5),
            (v_par_in + 0.15, z_cornice - 17.5),
            (v_par_in + 0.15, z_clamp),
            (top_out_v + 0.45, z_clamp),
            (top_out_v - 0.95, z_clamp - 1.55),
            (top_out_v - 0.95, z_cornice - 14.2),
        ]
        clamp_blk = extrude_yz_profile(cap_yz, bx - (half_w + 0.75), bx + (half_w + 0.75))
        # Bevel left & right edges of the overhanging clamp hood cleanly
        for sx in (-1.0, +1.0):
            ex_c = bx + sx * (half_w + 0.75)
            ch_p = ensure_ccw(
                [
                    (ex_c + sx * 2.0, top_out_v - 3.0),
                    (ex_c - sx * 1.35, top_out_v - 3.0),
                    (ex_c + sx * 0.2, top_out_v + 1.2),
                    (ex_c + sx * 2.0, top_out_v + 1.2),
                ]
            )
            clamp_blk = clamp_blk - mf.Manifold.extrude(mf.CrossSection([ch_p]), 24.0).translate([0.0, 0.0, z_cornice - 19.0])
        hardware_adds.append(clamp_blk)
        # Dual crisp proud hex anchor bolts locking the cornice C-clamp hood!
        for bz_c in (z_cornice - 10.5, z_cornice - 4.2):
            hardware_adds.append(
                support_free_hex_bolt(r_base=1.18, proud_mm=0.68, axis="-Y", anchor_mm=1.0).translate([bx, top_out_v - 0.90, bz_c])
            )

    # Aligned Horizontal Board-Formwork Lift Grooves across ALL 3 walls (STRICT 38.6 deg upper bevel -> 0% overhang!)
    for gz in (18.0, 29.0, 66.2, 74.5):
        y_loc = -4.55 + 0.65 * max(0.0, min(1.0, (gz - 18.0) / 50.6)) if gz <= 68.6 else -4.50
        gv_yz = [(y_loc - 1.4, gz - 0.55), (y_loc + 0.50, gz), (y_loc - 1.4, gz + 2.38)]
        concrete_cuts.append(extrude_yz_profile(gv_yz, u0 + 1.2, u1 - 1.2))
    # Matching Continuous Interior Concrete Formwork Lift Grooves (full wall span -> zero broken dash ticks in 2x2 P2!)
    for gz_i in (18.0, 29.0, 41.5, 57.5, 64.5):
        gvi_yz = [(v_int + 1.4, gz_i - 0.50), (v_int - 0.45, gz_i), (v_int + 1.4, gz_i + 2.32)]
        concrete_cuts.append(extrude_yz_profile(gvi_yz, u0 + 1.5, u1 - 1.5))

    # --- ROLE-SPECIFIC HERO EXTERIOR ARCHITECTURE (Concept F11 Faithful!) ---
    if is_center:
        # 1. Massive Flared Corner Buttress Piers (`u = ±42.8`, `12.2 mm` wide!) + Chunky Flared Lower Toe Spurs (`u = ±21.5`, `9.2 mm` wide!)
        for sx in (-1.0, +1.0):
            _add_monumental_buttress(sx * 42.8, half_w=6.1, base_out_v=-7.42, mid_out_v=-5.95, top_out_v=-5.45)
            # Bold Concept-F11 Battered Toe-Buttress Spurs framing the central lower blast louver (`Z = 0..36.5 mm`!)
            spur_yz = [
                (-7.38, 0.0),
                (-2.8, 0.0),
                (-2.8, 36.8),
                (-4.75, 36.8),
                (-6.05, 27.5),
                (-7.38, 9.0),
            ]
            spur = extrude_yz_profile(spur_yz, sx * 21.6 - 4.6, sx * 21.6 + 4.6)
            for s_ch in (-1.0, +1.0):
                ex_s = sx * 21.6 + s_ch * 4.6
                ch_s = ensure_ccw([(ex_s + s_ch * 2.0, -9.5), (ex_s - s_ch * 1.35, -9.5), (ex_s + s_ch * 0.2, -5.8), (ex_s + s_ch * 2.0, -5.8)])
                spur = spur - mf.Manifold.extrude(mf.CrossSection([ch_s]), 40.0).translate([0.0, 0.0, -1.0])
            concrete_parts.append(spur)
            hardware_adds.append(support_free_hex_bolt(r_base=1.18, proud_mm=0.68, axis="-Y", anchor_mm=1.0).translate([sx * 21.6, -6.28, 25.5]))

            # P0-4 & P2-5 FIX: Crisp Brutalist Formwork Tie-Cone Holes centered with generous bevel breathing room!
            concrete_cuts.append(_build_formwork_tie_hole_y(sx * 32.8, 25.0, -4.45, r_outer=1.45, depth=1.25, outward_sign=-1.0))
            concrete_cuts.append(_build_formwork_tie_hole_y(sx * 32.8, 13.5, -4.85, r_outer=1.45, depth=1.25, outward_sign=-1.0))
            hardware_adds.append(beveled_y_plate(sx * 32.6 - 3.4, sx * 32.6 + 3.4, 17.4, 21.4, -4.55, 1.05, outward_sign=-1.0, anchor_mm=1.6))
            for dx_b in (-1.8, +1.8):
                hardware_adds.append(support_free_hex_bolt(r_base=0.80, proud_mm=0.50, axis="-Y", anchor_mm=0.9).translate([sx * 32.6 + dx_b, -5.54, 19.4]))

        # 2. HERO UNINTERRUPTED MENACING PANORAMIC FLAK EMBRASURE (`P0-2 FIX: ZERO off-center mullion!`)
        concrete_cuts.append(
            _build_stepped_flak_embrasure_cutter(
                cx=0.0,
                slit_w=49.0,
                slit_h=7.4,
                z_slit_bot=44.6,
                y_ext=-4.25,
                y_int=v_int,
            )
        )
        # Razor-crisp un-weathered bolted steel rain-hood visor brow (`Z = 58.2 .. 64.6 mm`) & anti-ricochet apron sill!
        hardware_adds.append(beveled_y_plate(-34.8, +34.8, 58.2, 64.6, -4.05, 1.95, outward_sign=-1.0, anchor_mm=2.2))
        for bx in np.linspace(-30.0, +30.0, 7):
            hardware_adds.append(support_free_hex_bolt(r_base=1.18, proud_mm=0.72, axis="-Y", anchor_mm=1.0).translate([float(bx), -5.94, 61.5]))
        hardware_adds.append(beveled_y_plate(-34.5, +34.5, 34.4, 39.2, -4.30, 1.50, outward_sign=-1.0, anchor_mm=2.0))

        # 3. Centered Lower Armored Blast-Vent Louver Grille (`Z = 8.0..26.5 mm`, exact Concept F11 position!)
        lv_c, lv_f = _orient_louver_y(
            width_x=25.0,
            height_z=18.5,
            y_surface=-4.65,
            z0=8.0,
            outward_sign=-1.0,
            recess_depth=3.1,
            fin_proud=2.30,
            n_fins=5,
        )
        hardware_cuts.append(lv_c)
        hardware_adds.append(lv_f)
        hardware_adds.append(beveled_y_plate(-1.20, +1.20, 7.8, 26.6, -4.75, 0.95, outward_sign=-1.0, anchor_mm=3.2))
        for sx in (-1.0, +1.0):
            hardware_adds.append(beveled_y_plate(sx * 14.2 - 1.85, sx * 14.2 + 1.85, 7.0, 28.0, -4.60, 1.55, outward_sign=-1.0, anchor_mm=2.0))
            for bz in (9.2, 25.8):
                hardware_adds.append(support_free_hex_bolt(r_base=1.05, proud_mm=0.65, axis="-Y", anchor_mm=1.0).translate([sx * 14.2, -6.08, bz]))
        hardware_adds.append(beveled_y_plate(-16.1, +16.1, 26.5, 29.6, -4.55, 1.60, outward_sign=-1.0, anchor_mm=2.0))

        # 4. Aligned Upper Parapet Cornice Belt & Bolted Armored Sight Plates (`Z = 68.6 .. 86.4 mm`)
        hardware_adds.append(beveled_y_plate(-36.5, +36.5, 68.4, 72.2, -4.25, 1.35, outward_sign=-1.0, anchor_mm=2.0))
        for sx in (-1.0, +1.0):
            hardware_adds.append(beveled_y_plate(sx * 18.5 - 7.2, sx * 18.5 + 7.2, 74.6, 82.8, -4.45, 1.15, outward_sign=-1.0, anchor_mm=1.8))
            for bx in (sx * 18.5 - 4.8, sx * 18.5 + 4.8):
                hardware_adds.append(support_free_hex_bolt(r_base=1.05, proud_mm=0.64, axis="-Y", anchor_mm=0.9).translate([bx, -5.54, 78.7]))
            # Crisp formwork tie-holes flanking upper crest block
            concrete_cuts.append(_build_formwork_tie_hole_y(sx * 9.0, 78.7, -4.45, r_outer=1.55, depth=1.25, outward_sign=-1.0))
        # Central brutalist concrete-and-steel crest keystone block
        hardware_adds.append(beveled_y_plate(-6.0, +6.0, 73.6, z_cornice - 0.8, -4.45, 1.45, outward_sign=-1.0, anchor_mm=2.0))
        hardware_adds.append(support_free_hex_bolt(r_base=1.20, proud_mm=0.68, axis="-Y", anchor_mm=1.0).translate([0.0, -5.84, 79.4]))

        # 5. Razor-Sharp Angular Faceted Brutalist Concrete Spall Chips (P0-3 & P2-3: bold asymmetric battle gouges!)
        concrete_cuts.append(_build_faceted_spall_chip_y(-29.2, 77.2, -4.45, ru=3.6, rz=2.8, depth=1.55, outward_sign=-1.0, seed=cfg.seed + 1))
        concrete_cuts.append(_build_faceted_spall_chip_y(+29.8, 31.4, -4.45, ru=3.1, rz=2.5, depth=1.45, outward_sign=-1.0, seed=cfg.seed + 2))
        concrete_cuts.append(_build_faceted_spall_chip_y(-8.5, 67.2, -4.15, ru=2.8, rz=2.1, depth=1.35, outward_sign=-1.0, seed=cfg.seed + 3))
        # Asymmetric diagonal edge spall gouges biting into left buttress flank & right toe spur (Concept F11 grit!)
        concrete_cuts.append(_build_faceted_spall_chip_y(-37.2, 48.0, -5.85, ru=3.2, rz=3.8, depth=1.85, outward_sign=-1.0, seed=cfg.seed + 4))
        concrete_cuts.append(_build_faceted_spall_chip_y(+25.2, 18.5, -6.20, ru=3.0, rz=3.4, depth=1.75, outward_sign=-1.0, seed=cfg.seed + 5))

    else:
        # LEFT & RIGHT CANTED FLANK WINGS (`u in [-72, 0]` for left, `[0, +72]` for right!)
        sgn_w = -1.0 if is_left else +1.0
        u_hinge_pier = sgn_w * 11.8
        u_bay_c = sgn_w * 37.0
        u_end_pier = sgn_w * 64.0

        # 1. Massive Battered Corner-Cheek Pier + Full 3-Face Sculpted Brutalist End-Buttress Pilaster!
        _add_monumental_buttress(u_hinge_pier, half_w=4.8, base_out_v=-7.36, mid_out_v=-5.88, top_out_v=-5.38)
        _add_monumental_buttress(u_end_pier, half_w=6.0, base_out_v=-7.42, mid_out_v=-5.95, top_out_v=-5.45)

        # P1-7 & P2-6 FIX: Full 3-Face Sculpted Brutalist End-Cap + Interior Edge Trim Column on FREE REAR WING END!
        x_end_face = u0 if is_left else u1
        end_out_s = -1.0 if is_left else +1.0
        bolt_end_ax = "-X" if is_left else "+X"
        # Heavy battered lower plinth wrap around rear end-edge
        hardware_adds.append(beveled_x_plate(-5.6, +3.4, 0.0, 12.5, x_end_face, 1.65, outward_sign=end_out_s, anchor_mm=2.6))
        # Continuous chamfered vertical steel armor trim column + recessed tie-plate pockets + 6 bold hex bolts!
        hardware_adds.append(beveled_x_plate(-4.4, +3.1, 12.0, z_cornice - 1.2, x_end_face, 1.35, outward_sign=end_out_s, anchor_mm=2.4))
        for z_e0, z_e1 in ((18.5, 35.5), (43.5, 62.5), (70.5, 81.5)):
            hardware_adds.append(beveled_x_plate(-3.2, +2.1, z_e0, z_e1, x_end_face + end_out_s * 1.20, 0.72, outward_sign=end_out_s, anchor_mm=1.6))
        for bz in (22.5, 31.5, 48.0, 58.0, 76.0):
            hardware_adds.append(
                support_free_hex_bolt(r_base=1.05, proud_mm=0.62, axis=bolt_end_ax, anchor_mm=1.0).translate(
                    [x_end_face + end_out_s * 1.85, -0.5, bz]
                )
            )
        # Interior rear-edge vertical bolted pilaster rib (`3x2 P2` bottom-left -> kills plain slab edge!)
        u_int_rib = (u0 + 4.0) if is_left else (u1 - 4.0)
        hardware_adds.append(beveled_y_plate(u_int_rib - 2.4, u_int_rib + 2.4, 2.0, z_ledge - 1.5, v_int, 0.56, outward_sign=+1.0, anchor_mm=1.6))
        for bz_ir in (10.0, 26.0, 42.0, 58.0):
            hardware_adds.append(support_free_hex_bolt(r_base=0.86, proud_mm=0.44, axis="+Y", anchor_mm=0.9).translate([u_int_rib, v_int + 0.50, bz_ir]))

        # 2. Secondary Uninterrupted Stepped Flak Gun-Slit Embrasure (EXACT aligned Z with Center Wall!)
        concrete_cuts.append(
            _build_stepped_flak_embrasure_cutter(
                cx=u_bay_c,
                slit_w=26.0,
                slit_h=7.0,
                z_slit_bot=44.8,
                y_ext=-4.25,
                y_int=v_int,
            )
        )
        hardware_adds.append(beveled_y_plate(u_bay_c - 18.8, u_bay_c + 18.8, 58.2, 64.2, -4.05, 1.85, outward_sign=-1.0, anchor_mm=2.2))
        for bx in np.linspace(u_bay_c - 15.0, u_bay_c + 15.0, 5):
            hardware_adds.append(support_free_hex_bolt(r_base=1.12, proud_mm=0.68, axis="-Y", anchor_mm=1.0).translate([float(bx), -5.84, 61.3]))
        hardware_adds.append(beveled_y_plate(u_bay_c - 18.2, u_bay_c + 18.2, 34.6, 39.2, -4.30, 1.40, outward_sign=-1.0, anchor_mm=2.0))

        # 3. Centered Lower Armored Blast-Vent Louver Grille (EXACT aligned Z with Center Wall!)
        lv_c, lv_f = _orient_louver_y(
            width_x=20.0,
            height_z=18.2,
            y_surface=-4.65,
            z0=8.0,
            outward_sign=-1.0,
            recess_depth=3.1,
            fin_proud=2.25,
            n_fins=4,
        )
        hardware_cuts.append(lv_c.translate([u_bay_c, 0.0, 0.0]))
        hardware_adds.append(lv_f.translate([u_bay_c, 0.0, 0.0]))
        hardware_adds.append(beveled_y_plate(u_bay_c - 1.1, u_bay_c + 1.1, 7.8, 26.4, -4.75, 0.90, outward_sign=-1.0, anchor_mm=3.2))
        for sx in (-1.0, +1.0):
            hardware_adds.append(beveled_y_plate(u_bay_c + sx * 11.6 - 1.8, u_bay_c + sx * 11.6 + 1.8, 7.0, 27.8, -4.60, 1.50, outward_sign=-1.0, anchor_mm=2.0))
            for bz in (9.2, 25.4):
                hardware_adds.append(support_free_hex_bolt(r_base=1.02, proud_mm=0.64, axis="-Y", anchor_mm=1.0).translate([u_bay_c + sx * 11.6, -6.04, bz]))
        hardware_adds.append(beveled_y_plate(u_bay_c - 13.4, u_bay_c + 13.4, 26.2, 29.2, -4.55, 1.55, outward_sign=-1.0, anchor_mm=2.0))

        # 4. Aligned Upper Cornice Belt + Flanged Vent Stacks + Crisp Formwork Tie-Holes & Faceted Spalls!
        hardware_adds.append(beveled_y_plate(u_bay_c - 19.2, u_bay_c + 19.2, 68.4, 72.2, -4.25, 1.35, outward_sign=-1.0, anchor_mm=2.0))
        concrete_cuts.append(_build_formwork_tie_hole_y(u_bay_c - 14.5, 78.6, -4.45, r_outer=1.50, depth=1.20, outward_sign=-1.0))
        concrete_cuts.append(_build_formwork_tie_hole_y(u_bay_c + 14.5, 78.6, -4.45, r_outer=1.50, depth=1.20, outward_sign=-1.0))

        if is_left:
            hardware_adds.append(
                _build_vertical_vent_stack_y(
                    cx=u_bay_c - 17.5,
                    y_surface=-4.45,
                    z0=10.0,
                    z1=66.0,
                    radius=1.80,
                    outward_sign=-1.0,
                    clamp_zs=(21.0, 38.0, 54.0),
                    with_flanged_base_shoe=True,
                )
            )
            hardware_adds.append(beveled_y_plate(u_bay_c - 10.5, u_bay_c + 10.5, 74.6, 82.6, -4.45, 1.15, outward_sign=-1.0, anchor_mm=1.8))
            for bx in (u_bay_c - 7.0, u_bay_c, u_bay_c + 7.0):
                hardware_adds.append(support_free_hex_bolt(r_base=1.05, proud_mm=0.64, axis="-Y", anchor_mm=0.9).translate([bx, -5.54, 78.6]))
            concrete_cuts.append(_build_faceted_spall_chip_y(u_bay_c + 11.5, 76.2, -4.45, ru=3.1, rz=2.4, depth=1.40, outward_sign=-1.0, seed=cfg.seed + 11))
        else:
            hardware_adds.append(
                _build_vertical_vent_stack_y(
                    cx=u_bay_c + 17.2,
                    y_surface=-4.45,
                    z0=10.5,
                    z1=66.0,
                    radius=1.85,
                    outward_sign=-1.0,
                    clamp_zs=(21.0, 38.0, 54.0),
                    with_flanged_base_shoe=True,
                )
            )
            hardware_adds.append(beveled_y_plate(u_bay_c - 11.5, u_bay_c + 11.5, 74.6, 82.6, -4.45, 1.25, outward_sign=-1.0, anchor_mm=1.8))
            hardware_cuts.append(build_beveled_wall_recess_y(u_bay_c - 7.0, u_bay_c + 7.0, 76.6, 80.6, -5.65, depth_mm=1.15, outward_sign=-1.0, ch_corner=0.8))
            for bx in (u_bay_c - 9.0, u_bay_c + 9.0):
                hardware_adds.append(support_free_hex_bolt(r_base=1.05, proud_mm=0.64, axis="-Y", anchor_mm=0.9).translate([bx, -5.64, 78.6]))
            concrete_cuts.append(_build_faceted_spall_chip_y(u_bay_c - 12.2, 31.0, -4.45, ru=2.9, rz=2.2, depth=1.35, outward_sign=-1.0, seed=cfg.seed + 21))

    # --- 360-DEGREE PLAYABLE BUNKER INTERIOR (`+Y` face, kept strictly `<= v_int_flat_max = +4.20 mm`!) ---
    # ZERO blank interior/folded bays (P1-7 & P2-12!):
    if is_center:
        # Interior bolted steel anti-spall embrasure collar + firing shelf beneath panoramic slit
        hardware_adds.append(beveled_y_plate(-36.0, +36.0, 36.2, 40.0, v_int, 0.58, outward_sign=+1.0, anchor_mm=1.6))
        hardware_adds.append(beveled_y_plate(-34.0, +34.0, 58.6, 62.2, v_int, 0.56, outward_sign=+1.0, anchor_mm=1.6))
        for bx_i in (-28.0, -14.0, 0.0, +14.0, +28.0):
            hardware_adds.append(support_free_hex_bolt(r_base=0.88, proud_mm=0.45, axis="+Y", anchor_mm=0.9).translate([bx_i, v_int + 0.50, 60.4]))
            concrete_cuts.append(_build_formwork_tie_hole_y(bx_i, 64.8, v_int, r_outer=1.35, depth=1.10, outward_sign=+1.0))

        # Central recessed Ready-Ammo Artillery Shell Alcove (`u in [-14, +14]`, `Z = 10..31 mm`)
        hardware_cuts.append(build_beveled_wall_recess_y(-14.0, +14.0, 10.0, 31.0, v_int, depth_mm=2.5, outward_sign=+1.0, ch_corner=2.2))
        hardware_adds.append(beveled_y_plate(-13.2, +13.2, 19.2, 21.4, v_int - 2.4, 2.05, outward_sign=+1.0, anchor_mm=1.2))
        for sx_sh in (-9.0, -4.5, 0.0, +4.5, +9.0):
            hardware_adds.append(mf.Manifold.cylinder(7.4, 1.35, 1.25, 16).translate([sx_sh, v_int - 1.15, 10.2]))
            hardware_adds.append(mf.Manifold.cylinder(1.4, 1.25, 0.45, 16).translate([sx_sh, v_int - 1.15, 17.5]))
            hardware_adds.append(mf.Manifold.cylinder(5.2, 1.35, 1.25, 16).translate([sx_sh, v_int - 1.15, 21.3]))
            hardware_adds.append(mf.Manifold.cylinder(1.3, 1.25, 0.45, 16).translate([sx_sh, v_int - 1.15, 26.4]))

        # Twin Recessed Interior Riveted Ventilation Stacks w/ Flanged Mounting Shoes (`u = ±27.5 mm`, P2-12!)
        for sx in (-1.0, +1.0):
            vx = sx * 27.5
            hardware_cuts.append(build_beveled_wall_recess_y(vx - 4.4, vx + 4.4, 5.0, 57.5, v_int, depth_mm=2.1, outward_sign=+1.0, ch_corner=1.5))
            hardware_adds.append(
                _build_vertical_vent_stack_y(
                    cx=vx,
                    y_surface=v_int - 1.9,
                    z0=7.5,
                    z1=53.5,
                    radius=1.70,
                    outward_sign=+1.0,
                    clamp_zs=(17.0, 30.5, 44.0),
                    with_flanged_base_shoe=True,
                )
            )
    elif is_left:
        # HERO LEFT WING INTERIOR (visible BOTH in `3x2 P2` Interior AND `2x2 P2` Folded Travel Hero Front!!):
        # 1. Recessed Armored Bulkhead Blast-Door Hatch (`u = -48.0, Z = 2.2..35.7`)
        bd_cav, bd_adds = _build_recessed_interior_blast_door(cx=-48.0, y_int_surface=v_int, z0=2.2, width=22.0, height=33.5, recess_d=2.6)
        hardware_cuts.append(bd_cav)
        hardware_adds.append(bd_adds)
        # 2. Recessed Vertical Flanged Vent Stack (`u = -23.0`) + Bolted Conduit Panel beside door
        hardware_cuts.append(build_beveled_wall_recess_y(-27.8, -18.2, 5.5, 35.5, v_int, depth_mm=2.1, outward_sign=+1.0, ch_corner=1.6))
        hardware_adds.append(
            _build_vertical_vent_stack_y(
                cx=-23.0,
                y_surface=v_int - 1.9,
                z0=8.0,
                z1=32.0,
                radius=1.65,
                outward_sign=+1.0,
                clamp_zs=(16.5, 25.5),
                with_flanged_base_shoe=True,
            )
        )
        # 3. P1-7 FIX FOR `2x2 P2` FOLDED UPPER BAND: Armored Steel Embrasure Sill, Upper Riveted Stiffener
        #    Beam (`Z = 58.2..62.0`), Upper Interior Panel Trim (`Z = 71..83`), & Crisp Formwork Tie-Holes!
        hardware_adds.append(beveled_y_plate(-56.0, -18.0, 36.4, 39.8, v_int, 0.56, outward_sign=+1.0, anchor_mm=1.6))
        hardware_adds.append(beveled_y_plate(-56.0, -18.0, 58.2, 61.8, v_int, 0.56, outward_sign=+1.0, anchor_mm=1.6))
        for bx_l in (-52.0, -42.0, -32.0, -22.0):
            hardware_adds.append(support_free_hex_bolt(r_base=0.88, proud_mm=0.45, axis="+Y", anchor_mm=0.9).translate([bx_l, v_int + 0.50, 60.0]))
            concrete_cuts.append(_build_formwork_tie_hole_y(bx_l, 65.2, v_int, r_outer=1.35, depth=1.10, outward_sign=+1.0))
        # Flanking interior embrasure steel shutter cheek plates (`u = -55` and `u = -19`, `Z = 40..58`)
        for ux_c in (-54.5, -19.5):
            hardware_adds.append(beveled_y_plate(ux_c - 2.4, ux_c + 2.4, 40.2, 57.8, v_int, 0.54, outward_sign=+1.0, anchor_mm=1.4))
            for bz_c in (44.0, 54.0):
                hardware_adds.append(support_free_hex_bolt(r_base=0.82, proud_mm=0.44, axis="+Y", anchor_mm=0.8).translate([ux_c, v_int + 0.48, bz_c]))
        # Upper inner parapet riveted armored fascia band (strictly ABOVE seated Z=76.20 deck -> 0 deck clash!)
        hardware_adds.append(beveled_y_plate(-62.0, -14.0, 77.2, 83.6, v_par_in, 0.42, outward_sign=+1.0, anchor_mm=1.6))
        for bx_u in (-56.0, -44.0, -32.0, -20.0):
            hardware_adds.append(support_free_hex_bolt(r_base=0.84, proud_mm=0.38, axis="+Y", anchor_mm=0.8).translate([bx_u, v_par_in + 0.36, 80.4]))
    else:
        # Right Wing Interior: Recessed Armored Breaker Bulkhead + Twin Flanged Vent Risers + Stiffener Beam!
        hardware_cuts.append(build_beveled_wall_recess_y(+20.0, +42.0, 8.0, 33.0, v_int, depth_mm=2.4, outward_sign=+1.0, ch_corner=2.0))
        hardware_adds.append(beveled_y_plate(+23.0, +39.0, 11.0, 30.0, v_int - 2.3, 1.85, outward_sign=+1.0, anchor_mm=1.2))
        for bx in (+25.5, +36.5):
            for bz in (13.5, 27.5):
                hardware_adds.append(support_free_hex_bolt(r_base=0.95, proud_mm=0.52, axis="+Y", anchor_mm=0.9).translate([bx, v_int - 0.50, bz]))
        hardware_cuts.append(build_beveled_wall_recess_y(+48.0, +60.0, 5.5, 56.5, v_int, depth_mm=2.1, outward_sign=+1.0, ch_corner=1.6))
        for dx_v in (-2.6, +2.6):
            hardware_adds.append(
                _build_vertical_vent_stack_y(
                    cx=+54.0 + dx_v,
                    y_surface=v_int - 1.9,
                    z0=8.0,
                    z1=52.5,
                    radius=1.42,
                    outward_sign=+1.0,
                    clamp_zs=(17.0, 30.5, 44.0),
                    with_flanged_base_shoe=True,
                )
            )
        hardware_adds.append(beveled_y_plate(+18.0, +56.0, 36.4, 39.8, v_int, 0.56, outward_sign=+1.0, anchor_mm=1.6))
        hardware_adds.append(beveled_y_plate(+18.0, +56.0, 58.2, 61.8, v_int, 0.56, outward_sign=+1.0, anchor_mm=1.6))
        for bx_r in (+22.0, +32.0, +42.0, +52.0):
            hardware_adds.append(support_free_hex_bolt(r_base=0.88, proud_mm=0.45, axis="+Y", anchor_mm=0.9).translate([bx_r, v_int + 0.50, 60.0]))
            concrete_cuts.append(_build_formwork_tie_hole_y(bx_r, 65.2, v_int, r_outer=1.35, depth=1.10, outward_sign=+1.0))

    # --- INTERDIGITATED SCULPTED ARMORED ROOF-DECK CORBEL JOINERY + POKA-YOKE TENONS (P1-7!) ---
    def _build_armored_corbel_with_tenon(u_lo: float, u_hi: float, u_ten: float) -> mf.Manifold:
        """Streamlined, 45-deg chamfered armored steel-and-concrete corbel bracket (looks crisp even folded in 2x2 P2!)."""
        v_tip = cfg.v_corbel_tip_mm  # +7.80
        proj = v_tip - v_int         # 4.20 mm
        slope_h = proj * 1.24        # 5.21 mm -> 38.9 deg strictly support-free!
        corb_yz = [
            (v_int - 1.6, z_ledge - slope_h - 2.8),
            (v_int, z_ledge - slope_h - 2.8),
            (v_tip, z_ledge - 2.8),
            (v_tip, z_ledge),
            (v_int - 1.6, z_ledge),
        ]
        bracket = extrude_yz_profile(corb_yz, u_lo, u_hi)
        # Bevel BOTH side cheeks of the corbel bracket cleanly at 45 deg so it reads as forged steel joinery!
        for sx in (-1.0, +1.0):
            ex_c = u_hi if sx > 0 else u_lo
            ch_p = ensure_ccw(
                [
                    (ex_c + sx * 2.0, v_tip + 2.0),
                    (ex_c - sx * 2.4, v_tip + 2.0),
                    (ex_c + sx * 0.2, v_tip - 2.6),
                    (ex_c + sx * 2.0, v_tip - 2.6),
                ]
            )
            bracket = bracket - mf.Manifold.extrude(mf.CrossSection([ch_p]), 14.0).translate([0.0, 0.0, z_ledge - 10.0])
        # Twin sculpted 39-deg armored steel gusset fins + proud side rivets beneath the corbel ledge!
        for gx in (u_lo + 4.0, u_hi - 4.0):
            g_yz = [
                (v_int - 1.4, z_ledge - slope_h - 5.2),
                (v_int, z_ledge - slope_h - 5.2),
                (v_tip - 0.6, z_ledge - 5.0),
                (v_tip - 0.6, z_ledge - 2.4),
                (v_int - 1.4, z_ledge - 2.4),
            ]
            bracket = bracket + extrude_yz_profile(g_yz, gx - 1.25, gx + 1.25)
        # Crisp proud bolt studs on the vertical face of the corbel beam
        bolts = [
            support_free_hex_bolt(r_base=0.78, proud_mm=0.38, axis="+Y", anchor_mm=0.8).translate([u_ten + sx * 5.8, v_tip - 0.05, z_ledge - 1.45])
            for sx in (-1.0, +1.0)
        ]
        # Tapered self-centering Poka-Yoke locking tenon
        tenon = chamfered_z_prism(cfg.tenon_len_mm, cfg.tenon_width_mm, cfg.tenon_h_mm + 0.6, ch_xy=0.75, ch_top=0.90).translate(
            [u_ten, cfg.tenon_v_center_mm, z_ledge - 0.6]
        )
        return batch_union([bracket, *bolts, tenon])

    if is_center:
        corbel_adds.append(_build_armored_corbel_with_tenon(-40.0, -18.0, -29.0))
        corbel_adds.append(_build_armored_corbel_with_tenon(+18.0, +40.0, +29.0))
    elif is_left:
        corbel_adds.append(_build_armored_corbel_with_tenon(-60.0, -38.0, -49.0))
    else:
        corbel_adds.append(_build_armored_corbel_with_tenon(+38.0, +60.0, +49.0))

    # --- ASSEMBLE PHASE 1 (SUBTLY WEATHERED CONCRETE) -> THEN UNION PHASE 2 (RAZOR-CRISP HARDWARE!) ---
    concrete_raw = batch_diff(batch_union(concrete_parts), concrete_cuts)

    if cfg.apply_weathering and cfg.wall_weather_amp_mm > 1e-4:
        excl = [
            (u0 - 4.0, u0 + 12.0, -12.0, +12.0, -2.0, z_clamp + 6.0),
            (u1 - 12.0, u1 + 4.0, -12.0, +12.0, -2.0, z_clamp + 6.0),
            (u0 - 4.0, u1 + 4.0, v_par_in - 1.5, v_int + 3.0, z_ledge - 2.5, z_ledge + 3.5),
            # Keep embrasure throat & sill razor-crisp (eliminates R1 3x2 P6 wavy sill!)
            (u0 - 4.0, u1 + 4.0, -8.5, +5.0, 36.5, 62.0),
        ]
        concrete_raw = apply_terrain_weathering(
            concrete_raw,
            WeatheringConfig(
                material="cast_ferrocrete",
                max_edge_mm=1.75,
                target_max_tris=95_000,
                amp_mm=cfg.wall_weather_amp_mm,
                z_bed_protect_mm=3.4,
                overhang_nz_cutoff=-0.34,
                top_face_damp=0.45,
                seed=cfg.seed + (0 if is_center else (37 if is_left else 73)),
            ),
            exclude_boxes=excl,
            exclude_fade_mm=2.5,
        )

    # Now carve precision hardware cavities (louvers, interior recesses) & union 100% RAZOR-SHARP steel hardware!
    wall_body = batch_union([batch_diff(concrete_raw, hardware_cuts), *hardware_adds])

    # Strict hard fold-envelope clamp (guarantees ZERO fold-gap intrusion!)
    env_clip = box_xyz(
        u0 - 4.5,
        u1 + 4.5,
        cfg.v_ext_min_mm + 0.02,
        cfg.v_int_flat_max_mm - 0.02,
        0.0,
        z_clamp + 4.0,
    )
    wall_clamped = slice_above_z(wall_body ^ env_clip, 0.0)
    return slice_above_z(batch_union([wall_clamped, *corbel_adds]), 0.0)


# ==============================================================================
# 5. Assemble All 3 Hinged Walls in Deployed 120-deg Crescent + Shiplap Corner Seal!
# ==============================================================================
def _build_three_hinged_flak_walls(
    cfg: FoldForgeF11Config,
) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, Dict[str, Any]]:
    hx_L, hy_L = cfg.hinge_left_xy
    hx_R, hy_R = cfg.hinge_right_xy
    p_ext_L = (-cfg.center_ext_half_w_mm, cfg.v_ext_core_mm)
    p_ext_R = (+cfg.center_ext_half_w_mm, cfg.v_ext_core_mm)
    c30 = cfg.cos30
    mg = cfg.miter_half_gap_mm

    raw_center = _build_local_flak_wall_panel(cfg, -cfg.center_ext_half_w_mm, +cfg.center_ext_half_w_mm, role="center")
    raw_left_loc = _build_local_flak_wall_panel(cfg, -cfg.wing_ext_len_mm, 0.0, role="left_wing")
    raw_left = (
        raw_left_loc.translate([0.0, -cfg.v_ext_core_mm, 0.0])
        .rotate([0.0, 0.0, -60.0])
        .translate([p_ext_L[0], p_ext_L[1], 0.0])
    )
    raw_right_loc = _build_local_flak_wall_panel(cfg, 0.0, cfg.wing_ext_len_mm, role="right_wing")
    raw_right = (
        raw_right_loc.translate([0.0, -cfg.v_ext_core_mm, 0.0])
        .rotate([0.0, 0.0, +60.0])
        .translate([p_ext_R[0], p_ext_R[1], 0.0])
    )

    # Disjoint polar-sector clip planes for BOTH hinges
    c_planes_L = [
        (hx_L + c30 * mg, hy_L - 0.5 * mg, +c30, -0.5),
        (hx_L, hy_L + cfg.hinge_ext_fold_gap_mm, 0.0, +1.0),
    ]
    l_planes_L = [
        (hx_L - c30 * mg, hy_L + 0.5 * mg, -c30, +0.5),
        (hx_L + c30 * cfg.hinge_ext_fold_gap_mm, hy_L + 0.5 * cfg.hinge_ext_fold_gap_mm, +c30, +0.5),
    ]

    c_miter_R = (hx_R - c30 * mg, hy_R - 0.5 * mg, -c30, -0.5)
    r_miter_R = (hx_R + c30 * mg, hy_R + 0.5 * mg, +c30, +0.5)
    c_arm_planes_R = [
        c_miter_R,
        (hx_R, hy_R - cfg.hinge_int_mid_offset_mm, 0.0, -1.0),
        (0.0, cfg.v_ext_core_mm + 0.4, 0.0, +1.0),
    ]
    r_arm_planes_R = [
        r_miter_R,
        (hx_R + c30 * cfg.hinge_int_mid_offset_mm, hy_R - 0.5 * cfg.hinge_int_mid_offset_mm, +c30, -0.5),
    ]

    # Clean brutalist 45-deg corner bevel at P_ext_R (`2.2 mm` chamfer — ZERO triangular Z=0 notch!)
    blunt_R = (p_ext_R[0] - 0.5 * 2.2, p_ext_R[1] + c30 * 2.2, -0.5, +c30)

    # Clip Left Wing, Center Wall & Right Wing cleanly!
    for px, py, nx, ny in [*c_planes_L, c_miter_R, blunt_R]:
        raw_center = _clip_to_halfplane_2d(raw_center, px, py, nx, ny)
    for px, py, nx, ny in l_planes_L:
        raw_left = _clip_to_halfplane_2d(raw_left, px, py, nx, ny)
    for px, py, nx, ny in (r_miter_R, blunt_R):
        raw_right = _clip_to_halfplane_2d(raw_right, px, py, nx, ny)

    # --- P0-1 & P1-1 MASTER FIX: THICK, BLUNTED CHAMFERED EXTERIOR SHIPLAP ARMOR CHEEK AT RIGHT CORNER! ---
    # Thick >= 2.0 mm solid wall throughout (`u_r <= 3.2 mm` blunted bumper nose -> ZERO sharp V-fin in 2x2 P3,
    # ZERO dark narrow chevron recess in 2x2 P4, 100% multi-perimeter printable, 100% light-tight exterior seal!)
    rabbet_cut_loc = box_xyz(-4.0, +4.4, -10.0, -4.35, -1.0, cfg.wing_clamp_top_z_mm + 4.0)
    rabbet_cut_world = (
        rabbet_cut_loc.translate([0.0, -cfg.v_ext_core_mm, 0.0])
        .rotate([0.0, 0.0, +60.0])
        .translate([p_ext_R[0], p_ext_R[1], 0.0])
    )
    raw_right = raw_right - rabbet_cut_world

    def _rw_to_world(ur: float, vr: float) -> Tuple[float, float]:
        dv = vr - cfg.v_ext_core_mm
        wx = p_ext_R[0] + 0.5 * ur - c30 * dv
        wy = p_ext_R[1] + c30 * ur + 0.5 * dv
        return (wx, wy)

    # Chunky >= 2.1 mm blunted shiplap bumper wrapping 3.2 mm cleanly across the miter seam (0.60 mm clear of -4.35 rabbet!)
    sh_poly_bot = ensure_ccw(
        [
            (45.5, -3.60),
            (45.5, -7.35),
            (51.4, -7.35),
            _rw_to_world(2.0, -7.30),
            _rw_to_world(3.2, -6.45),
            _rw_to_world(3.2, -5.00),
            _rw_to_world(-0.8, -5.00),
        ]
    )
    sh_poly_top = ensure_ccw(
        [
            (45.5, -3.40),
            (45.5, -6.20),
            (51.0, -6.20),
            _rw_to_world(2.0, -6.85),
            _rw_to_world(3.2, -6.10),
            _rw_to_world(3.2, -5.00),
            _rw_to_world(-0.8, -5.00),
        ]
    )
    shiplap_cheek = loft_rings_manifold(
        [
            np.asarray([(x, y, 0.0) for x, y in sh_poly_bot], dtype=np.float64),
            np.asarray([(x, y, 10.0) for x, y in sh_poly_bot], dtype=np.float64),
            np.asarray([(x, y, 22.0) for x, y in sh_poly_top], dtype=np.float64),
            np.asarray([(x, y, cfg.wall_cornice_z_mm) for x, y in sh_poly_top], dtype=np.float64),
        ],
        cap_start=True,
        cap_end=True,
    )
    shiplap_cheek = shiplap_cheek ^ box_xyz(42.0, 62.0, cfg.v_ext_min_mm + 0.05, 16.0, 0.0, cfg.wall_cornice_z_mm + 2.0)
    sh_bolts: List[mf.Manifold] = []
    for bz_s in (16.0, 34.0, 52.0, 70.0, 80.5):
        bx_w, by_w = _rw_to_world(1.4, -6.60)
        sh_bolts.append(
            support_free_hex_bolt(r_base=0.92, proud_mm=0.50, axis="-Y", anchor_mm=1.0)
            .rotate([0.0, 0.0, +60.0])
            .translate([bx_w, by_w, bz_s])
        )
    shiplap_full = batch_union([shiplap_cheek, *sh_bolts])

    # Carve precision cylindrical hinge sleeve bores (`R_clear = band_r + 0.46 mm`)
    r_clr = cfg.hinge_clear_r_mm
    cyl_L = mf.Manifold.cylinder(cfg.center_clamp_top_z_mm + 12.0, r_clr, r_clr, 36).translate([hx_L, hy_L, -2.0])
    cyl_R = mf.Manifold.cylinder(cfg.center_clamp_top_z_mm + 12.0, r_clr, r_clr, 36).translate([hx_R, hy_R, -2.0])
    raw_center = batch_diff(raw_center, [cyl_L, cyl_R])
    shiplap_full = shiplap_full - cyl_R
    raw_left = raw_left - cyl_L
    raw_right = raw_right - cyl_R

    # Clip H_L arms cleanly behind the upper parapet inner planes so they NEVER poke into the drop-in deck bay!
    t_par_l = cfg.v_parapet_in_mm - cfg.v_ext_core_mm  # 5.00 mm
    pl_par_x = p_ext_L[0] + c30 * t_par_l
    pl_par_y = p_ext_L[1] + 0.5 * t_par_l
    c_arm_planes_L = [*c_planes_L, (0.0, cfg.v_parapet_in_mm - 0.15, 0.0, -1.0)]
    l_arm_planes_L = [*l_planes_L, (pl_par_x + c30 * 0.15, pl_par_y + 0.5 * 0.15, -c30, -0.5)]

    # Build BOTH 5-Knuckle Chunky Industrial Upward-Cone Armored PIP Barrel Hinges!
    hinge_L_center, hinge_L_wing = _build_armored_pip_hinge_at(
        cfg,
        hx=hx_L,
        hy=hy_L,
        center_arm_angle_deg=+30.0,
        center_clip_planes=c_arm_planes_L,
        wing_arm_angle_deg=+90.0,
        wing_clip_planes=l_arm_planes_L,
        arm_len_mm=13.0,
        arm_half_w_mm=3.7,
        is_hero_exterior=True,
    )
    hinge_R_center, hinge_R_wing = _build_armored_pip_hinge_at(
        cfg,
        hx=hx_R,
        hy=hy_R,
        center_arm_angle_deg=-120.0,
        center_clip_planes=c_arm_planes_R,
        wing_arm_angle_deg=0.0,
        wing_clip_planes=r_arm_planes_R,
        arm_len_mm=12.0,
        arm_half_w_mm=3.5,
        is_hero_exterior=False,
    )

    center_wall = keep_main_island(clamp_z0_flat(batch_union([raw_center, shiplap_full, hinge_L_center, hinge_R_center])))
    left_wing = keep_main_island(clamp_z0_flat(batch_union([raw_left, hinge_L_wing])))
    right_wing = keep_main_island(clamp_z0_flat(batch_union([raw_right, hinge_R_wing])))

    # --- Strict Exhaustive Kinematic Sweep Audit (ALL 3 wall pairs + order-independent checks!) ---
    sweep_fracs = [0.0, 0.10, 0.25, 0.40, 0.50, 0.60, 0.75, 0.85, 0.92, 0.96, 1.0]
    sweep_clash: Dict[str, float] = {}
    max_clash = 0.0
    for frac in sweep_fracs:
        ang_L = +240.0 * frac
        ang_R = +120.0 * frac
        lw_t = _rotate_around_z_point(left_wing, hx_L, hy_L, ang_L)
        rw_t = _rotate_around_z_point(right_wing, hx_R, hy_R, ang_R)
        v_lc = 0.0 if (lw_t ^ center_wall).is_empty() else abs(float((lw_t ^ center_wall).volume()))
        v_rc = 0.0 if (rw_t ^ center_wall).is_empty() else abs(float((rw_t ^ center_wall).volume()))
        v_lr = 0.0 if (lw_t ^ rw_t).is_empty() else abs(float((lw_t ^ rw_t).volume()))
        v_tot = v_lc + v_rc + v_lr
        key = f"t={int(round(frac * 100))}pct(L+{int(round(ang_L))}deg_R+{int(round(ang_R))}deg)"
        sweep_clash[key] = round(v_tot, 6)
        max_clash = max(max_clash, v_tot)

    lw_fold = _rotate_around_z_point(left_wing, hx_L, hy_L, +240.0)
    rw_fold = _rotate_around_z_point(right_wing, hx_R, hy_R, +120.0)
    for label, a_m, b_m in (
        ("L_folded_vs_R_deployed", lw_fold, right_wing),
        ("R_folded_vs_L_deployed", rw_fold, left_wing),
    ):
        vv = 0.0 if (a_m ^ b_m).is_empty() else abs(float((a_m ^ b_m).volume()))
        sweep_clash[label] = round(vv, 6)
        max_clash = max(max_clash, vv)

    folded_m = batch_union([lw_fold, center_wall, rw_fold])
    fbb = folded_m.bounding_box()
    folded_dims = [round(float(fbb[i + 3] - fbb[i]), 2) for i in range(3)]
    folded_thickness_mm = folded_dims[1]

    walls_deployed = batch_union([left_wing, center_wall, right_wing])
    kin_info = {
        "fold_mechanism": "dual_barrel_pip_interdigitated_z_fold",
        "deployed_interior_angle_deg": 120.0,
        "left_hinge_sweep_deg": +240.0,
        "right_hinge_sweep_deg": +120.0,
        "sweep_angles_tested": list(sweep_clash.keys()),
        "sweep_clash_mm3": sweep_clash,
        "max_sweep_clash_mm3": round(max_clash, 6),
        "folded_dims_mm": folded_dims,
        "folded_thickness_mm": folded_thickness_mm,
        "walls_islands": len(walls_deployed.decompose()),
        "folded_manifold": folded_m,
    }
    return left_wing, center_wall, right_wing, kin_info


# ==============================================================================
# 6. De-Crowded Solid-Bottom Drop-In Brutalist AA Command Roof Deck (`Z = 76.20 mm`)
# ==============================================================================
def _build_dropin_flak_roof_deck(cfg: FoldForgeF11Config) -> mf.Manifold:
    """
    Build `f11_dropin_flak_roof_deck` (`islands=1`, dead-flat `Z = 0` PEI underside!):
      - `7.50 mm` trapezoidal brutalist cast-concrete slab -> seats at `Z_seat = 68.70` for EXACT
        `Z = 76.200 mm` (`3.00"`) playable AA gun & command deck holding `>= 54 mm` flat base!
      - P1-8 & P2-10 Upgrades:
          * Trimmed turret ring outer curb (`R_out = 31.0 mm`, `R_in = 27.6 mm` -> Ø 55.2 mm flat pad!)
            centered at `y = +35.0 mm` for generous chamfered walkway breathing room front & rear!
          * De-crowded Right Deck Bay: single sculpted Bolted AA Ready-Rack Ammo Locker balanced
            symmetrically against the Left Bolted Armored Ammo-Feed Hatch (deleted cramped cupola!).
          * Deleted redundant front-left hinge hole (`H_L` is EXTERIOR!); tightened `0.42 mm` wall-deck
            slip-fit seam across ALL 3 walls!
          * Crisp low beveled armored rear kick-plate / tread strip + riveted hatch expansion apron!
      - P2-9 Upgrade:
          * Bold UPRIGHT `30 mm` (`1.00 mm` crisp deboss) `COSPLAY / DAD 3D` Primary Armorer's Shield
            dead-center on the 100% SOLID DEAD-FLAT `Z = 0.000 mm` PEI underside!
    """
    t_deck = cfg.deck_thick_mm             # 7.50 mm
    cy_gun = cfg.gun_ring_center_y_mm      # +35.00 mm
    curb_r_in = cfg.gun_ring_curb_in_r_mm  # 27.60 mm (Ø 55.2 mm flat playable circle!)
    curb_r_out = cfg.gun_ring_curb_out_r_mm  # 31.00 mm
    c30 = cfg.cos30
    gap = cfg.deck_wall_gap_mm             # 0.42 mm tight precision fit!
    hx_R, hy_R = cfg.hinge_right_xy

    p_ext_L = (-cfg.center_ext_half_w_mm, cfg.v_ext_core_mm)
    p_ext_R = (+cfg.center_ext_half_w_mm, cfg.v_ext_core_mm)
    t_par = cfg.v_parapet_in_mm - cfg.v_ext_core_mm  # 5.00 mm

    y_front_edge = cfg.v_parapet_in_mm + gap  # +1.22 mm
    pl_x = p_ext_L[0] + c30 * t_par
    pl_y = p_ext_L[1] + 0.5 * t_par
    d_left_wall = (-c30 * pl_x - 0.5 * pl_y) - gap
    pr_x = p_ext_R[0] - c30 * t_par
    pr_y = p_ext_R[1] + 0.5 * t_par
    d_right_wall = (+c30 * pr_x - 0.5 * pr_y) - gap

    # Tight front-left corner (NO interior hinge on left!) + clean concentric relief ONLY around H_R!
    proj_hR = 0.5 * hx_R - c30 * hy_R
    d_corner_R = proj_hR - (cfg.hinge_clear_r_mm + 1.45)
    d_corner_L = 0.5 * 48.0 - c30 * 1.22 - 1.2  # Crisp small 2 mm concrete corner bevel (no huge dark hole!)

    y_rear = cfg.deck_rear_y_mm  # +67.50 mm
    halfplanes: List[Tuple[float, float, float]] = [
        (0.0, -1.0, -y_front_edge),
        (-c30, -0.5, d_left_wall),
        (+c30, -0.5, d_right_wall),
        (-0.5, -c30, d_corner_L),
        (+0.5, -c30, d_corner_R),
        (0.0, +1.0, y_rear),
        (-0.70710678, +0.70710678, 0.70710678 * (81.5 + 44.5)),
        (+0.70710678, +0.70710678, 0.70710678 * (81.5 + 44.5)),
        (-1.0, 0.0, 83.0),
        (+1.0, 0.0, 83.0),
    ]

    def _clip_poly(planes: Sequence[Tuple[float, float, float]]) -> List[Tuple[float, float]]:
        poly = [(-150.0, -150.0), (150.0, -150.0), (150.0, 150.0), (-150.0, 150.0)]
        for nx, ny, d in planes:
            out: List[Tuple[float, float]] = []
            n_p = len(poly)
            for i in range(n_p):
                a = poly[i]
                b = poly[(i + 1) % n_p]
                da = a[0] * nx + a[1] * ny - d
                db = b[0] * nx + b[1] * ny - d
                if da <= 1e-9:
                    out.append(a)
                if (da <= 1e-9) != (db <= 1e-9):
                    t = da / (da - db)
                    out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            poly = out
        clean: List[Tuple[float, float]] = []
        for pt in poly:
            if not clean or math.hypot(pt[0] - clean[-1][0], pt[1] - clean[-1][1]) > 0.15:
                clean.append(pt)
        if len(clean) > 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.15:
            clean.pop()
        return ensure_ccw(clean)

    deck_poly = _clip_poly(halfplanes)
    slab_raw = mf.Manifold.extrude(mf.CrossSection([deck_poly]), t_deck)

    # Smooth concentric clearance ONLY around interior H_R barrel column (ZERO fake hole at front-left!)
    halo_r = cfg.hinge_clear_r_mm + 1.45  # 7.46 mm
    halo_cut_R = mf.Manifold.cylinder(t_deck + 4.0, halo_r, halo_r, 36).translate([hx_R, hy_R, -2.0])

    bevel_cuts: List[mf.Manifold] = [halo_cut_R]
    for nx, ny, d in halfplanes[5:8]:
        ang_deg = math.degrees(math.atan2(ny, nx))
        bv_yz = [(d - 1.45, t_deck + 0.5), (d + 5.0, t_deck + 0.5), (d + 5.0, t_deck - 1.55), (d + 0.15, t_deck - 1.55)]
        bevel_cuts.append(extrude_yz_profile(bv_yz, -110.0, 110.0).rotate([0.0, 0.0, ang_deg - 90.0]))
    slab = batch_diff(slab_raw, bevel_cuts)

    top_cuts: List[mf.Manifold] = []
    top_adds: List[mf.Manifold] = []

    # --- A. HERO CIRCULAR AA GUN MOUNT TURRET RING (Generous Front & Rear Concrete Walkway Breathing Room!) ---
    def _v_ring_cut(radius_mm: float, half_w_top: float = 0.68, depth: float = 0.46, segs: int = 64) -> mf.Manifold:
        c_out = mf.Manifold.cylinder(depth + 0.35, radius_mm, radius_mm + half_w_top * 1.15, segs)
        c_in = mf.Manifold.cylinder(depth + 0.45, radius_mm, max(0.4, radius_mm - half_w_top * 1.15), segs).translate([0.0, 0.0, -0.05])
        return (c_out - c_in).translate([0.0, cy_gun, t_deck - depth])

    # Crisp circular turret race grooves strictly inside R <= 25.4 mm -> Ø 55+ mm dead-flat play pad!
    top_cuts.append(_v_ring_cut(25.2, half_w_top=0.80, depth=0.48, segs=64))
    top_cuts.append(_v_ring_cut(20.2, half_w_top=0.58, depth=0.45, segs=56))
    top_cuts.append(_v_ring_cut(8.8, half_w_top=0.55, depth=0.45, segs=36))
    for i in range(12):
        ang = i * 30.0
        gr = box_xyz(20.6, 24.8, -0.40, +0.40, t_deck - 0.44, t_deck + 0.30).rotate([0.0, 0.0, ang]).translate([0.0, cy_gun, 0.0])
        top_cuts.append(gr)
        rad_b = math.radians(ang + 15.0)
        top_cuts.append(
            mf.Manifold.cylinder(0.75, 0.82, 1.14, 6).translate([22.7 * math.cos(rad_b), cy_gun + 22.7 * math.sin(rad_b), t_deck - 0.46])
        )
    for i in range(6):
        rad = math.radians(i * 60.0 + 30.0)
        top_cuts.append(
            mf.Manifold.cylinder(0.75, 0.85, 1.18, 6).translate([14.2 * math.cos(rad), cy_gun + 14.2 * math.sin(rad), t_deck - 0.46])
        )

    # Crisp Chamfered Concrete AA Gun-Ring Surround Curb (`R_in = 27.6 .. R_out = 31.0 mm` -> leaves >= 2.8 mm walkway front & >= 1.5 mm rear!)
    curb_h = 4.25  # Top at t_deck + 3.90 mm > 3.5 mm z_tol -> locks exact measured_z_mm = 76.20!
    curb_ring_out = batch_union(
        [
            mf.Manifold.cylinder(curb_h - 0.9, curb_r_out, curb_r_out, 56).translate([0.0, cy_gun, t_deck - 0.4]),
            mf.Manifold.cylinder(1.0, curb_r_out, curb_r_out - 0.95, 56).translate([0.0, cy_gun, t_deck + curb_h - 1.35]),
        ]
    )
    curb_ring_in = batch_union(
        [
            mf.Manifold.cylinder(curb_h + 2.0, curb_r_in, curb_r_in, 56).translate([0.0, cy_gun, t_deck - 1.0]),
            mf.Manifold.cylinder(1.1, curb_r_in, curb_r_in + 0.95, 56).translate([0.0, cy_gun, t_deck + curb_h - 1.35]),
        ]
    )
    notch_fr = box_xyz(-12.5, +12.5, -36.0, +36.0, t_deck - 0.5, t_deck + curb_h + 3.0).translate([0.0, cy_gun, 0.0])
    deck_prism_low = mf.Manifold.extrude(mf.CrossSection([deck_poly]), curb_h + 6.0).translate([0.0, 0.0, t_deck - 1.0])
    top_adds.append(((curb_ring_out - curb_ring_in) - notch_fr) ^ deck_prism_low)
    for ang_deg in (-48.0, -18.0, +18.0, +48.0, 132.0, 162.0, 198.0, 228.0):
        rad = math.radians(ang_deg)
        bx = 29.3 * math.cos(rad)
        by = cy_gun + 29.3 * math.sin(rad)
        top_adds.append(support_free_hex_bolt(r_base=1.02, proud_mm=0.62, axis="+Z", anchor_mm=0.9).translate([bx, by, t_deck + curb_h - 0.40]))

    # --- B. Concrete Expansion Joint Grid & Hatch Apron Seam Framing (P2-10!) ---
    for jx in (-35.0, +35.0):
        top_cuts.append(box_xyz(jx - 0.42, jx + 0.42, y_front_edge + 1.0, y_rear - 1.0, t_deck - 0.46, t_deck + 0.30))
    for jy in (17.5, 52.5):
        top_cuts.append(box_xyz(-78.0, -35.0, jy - 0.42, jy + 0.42, t_deck - 0.46, t_deck + 0.30))
        top_cuts.append(box_xyz(+35.0, +78.0, jy - 0.42, jy + 0.42, t_deck - 0.46, t_deck + 0.30))

    # Crisp Low Beveled Armored Rear Kick-Plate / Tread Strip with Bold Transverse Grip Ribs (`P2-6`!)
    # Strictly outside central R >= 28.0 mm circle -> zero play obstruction, high tabletop drybrush crispness!
    top_adds.append(chamfered_z_prism(54.0, 3.0, 1.35, ch_xy=0.65, ch_top=0.45).translate([0.0, y_rear - 2.6, t_deck - 0.35]))
    for tx_k in np.linspace(-23.0, +23.0, 11):
        top_adds.append(chamfered_z_prism(1.55, 2.2, 0.65, ch_xy=0.28, ch_top=0.22).translate([float(tx_k), y_rear - 2.6, t_deck + 0.90]))

    # P1-2 FIX: Clean Chamfered Circular Concrete Shroud Collar embracing interior H_R barrel column (`3x2 P4` bottom-right!)
    hr_shroud_out = batch_union(
        [
            mf.Manifold.cylinder(3.4, halo_r + 2.8, halo_r + 2.8, 36).translate([hx_R, hy_R, t_deck - 0.4]),
            mf.Manifold.cylinder(0.95, halo_r + 2.8, halo_r + 1.8, 36).translate([hx_R, hy_R, t_deck + 2.95]),
        ]
    )
    hr_shroud_in = mf.Manifold.cylinder(6.0, halo_r, halo_r, 36).translate([hx_R, hy_R, t_deck - 1.0])
    top_adds.append((hr_shroud_out - hr_shroud_in) ^ deck_prism_low)

    # --- C. Low Chamfered Armored Flak Parapet Blast Shields (`+12.6 mm` above deck -> `Z = 88.80 mm`) ---
    sh_h = cfg.deck_shield_rise_mm
    deck_prism_sh = mf.Manifold.extrude(mf.CrossSection([deck_poly]), sh_h + 6.0).translate([0.0, 0.0, t_deck - 1.0])
    for sx in (-1.0, +1.0):
        x_in_s, x_out_s = sx * 33.5, sx * 66.5
        xa, xb = min(x_in_s, x_out_s), max(x_in_s, x_out_s)
        sh_yz = [
            (y_rear - 7.8, t_deck - 0.5),
            (y_rear, t_deck - 0.5),
            (y_rear, t_deck + sh_h - 2.2),
            (y_rear - 2.0, t_deck + sh_h),
            (y_rear - 5.8, t_deck + sh_h),
            (y_rear - 7.8, t_deck + sh_h - 2.2),
        ]
        rear_sh = extrude_yz_profile(sh_yz, xa, xb) ^ deck_prism_sh
        notch_x = sx * 49.5
        rear_sh = rear_sh - box_xyz(notch_x - 5.5, notch_x + 5.5, y_rear - 10.0, y_rear + 3.0, t_deck + sh_h - 4.0, t_deck + sh_h + 3.0)
        cap_blk = chamfered_z_prism(8.6, 8.6, sh_h + 1.3, ch_xy=1.2, ch_top=1.1).translate([sx * 37.5, y_rear - 4.2, t_deck - 0.4])
        top_adds.append(batch_union([rear_sh, cap_blk ^ deck_prism_sh]))
        top_adds.append(support_free_hex_bolt(r_base=1.15, proud_mm=0.66, axis="+Z", anchor_mm=0.9).translate([sx * 37.5, y_rear - 4.2, t_deck + sh_h + 0.85]))
        top_adds.append(support_free_hex_bolt(r_base=1.10, proud_mm=0.62, axis="+Z", anchor_mm=0.9).translate([sx * 59.5, y_rear - 4.0, t_deck + sh_h - 0.05]))

        # Angled Rear-Flank Oblique Cheek Shield connecting cleanly toward canted wing wall
        ob_blk = chamfered_z_prism(18.5, 7.6, sh_h, ch_xy=1.3, ch_top=1.5).rotate([0.0, 0.0, -45.0 * sx]).translate([sx * 68.0, 56.8, t_deck - 0.4])
        top_adds.append(ob_blk ^ deck_prism_sh)

        # Front-Corner Poka-Yoke Alignment Bosses (`+4.2 mm` > 3.5 mm z_tol -> keeps exact 76.20 mm!)
        boss = chamfered_z_prism(13.2, 5.4, 4.5, ch_xy=1.1, ch_top=1.0).translate([sx * 29.0, y_front_edge + 3.2, t_deck - 0.4])
        top_adds.append(boss)
        top_adds.append(support_free_hex_bolt(r_base=1.10, proud_mm=0.64, axis="+Z", anchor_mm=0.9).translate([sx * 29.0, y_front_edge + 3.2, t_deck + 4.04]))

    # --- D. BALANCED & DE-CROWDED DECK PROPS (P1-8: Clean Negative Space Around Turret Ring!) ---
    # Left Deck: Bolted Armored Ammo-Feed Hatch Cover (`x = -52.5, y = +35.0`, generous gap from R=31.0 ring!)
    hx_l, hy_l = -52.5, 35.0
    hatch_frame = chamfered_z_prism(18.2, 22.0, 4.4, ch_xy=1.6, ch_top=0.95).translate([hx_l, hy_l, t_deck - 0.4])
    hatch_recess = box_xyz(hx_l - 6.6, hx_l + 6.6, hy_l - 8.5, hy_l + 8.5, t_deck + 2.4, t_deck + 5.5)
    hatch_lid = chamfered_z_prism(12.0, 15.6, 2.35, ch_xy=1.1, ch_top=0.65).translate([hx_l, hy_l, t_deck + 2.25])
    hatch_rib = chamfered_z_prism(9.8, 2.2, 0.95, ch_xy=0.35, ch_top=0.25).translate([hx_l, hy_l, t_deck + 4.40])
    hatch_hinges = [
        chamfered_z_prism(2.4, 3.6, 3.6, ch_xy=0.45, ch_top=0.4).translate([hx_l - 6.5, hy_l + sy * 5.2, t_deck + 1.0])
        for sy in (-1.0, +1.0)
    ]
    hatch_bolts = [
        support_free_hex_bolt(r_base=0.92, proud_mm=0.55, axis="+Z", anchor_mm=0.8).translate([hx_l + sx * 7.2, hy_l + sy * 9.0, t_deck + 3.92])
        for sx in (-1.0, +1.0)
        for sy in (-1.0, +1.0)
    ]
    # Subtle riveted concrete hatch apron tread-bars in front & rear of hatch (`P2-10`!)
    apron_bars = [
        chamfered_z_prism(16.0, 2.2, 0.75, ch_xy=0.4, ch_top=0.25).translate([hx_l, hy_l + sy * 14.0, t_deck - 0.2])
        for sy in (-1.0, +1.0)
    ]
    top_adds.append(batch_union([hatch_frame - hatch_recess, hatch_lid, hatch_rib, *hatch_hinges, *hatch_bolts, *apron_bars]))

    # Right Deck: Cleanly Spaced Sculpted Bolted AA Ready-Rack Ammo Locker (`x = +52.5, y = +35.0`, ZERO cramped cupola!)
    rx_r, ry_r = +52.5, 35.0
    locker = chamfered_z_prism(16.8, 21.6, 5.2, ch_xy=1.5, ch_top=1.0).translate([rx_r, ry_r, t_deck - 0.4])
    locker_lid = chamfered_z_prism(14.4, 19.0, 1.35, ch_xy=1.0, ch_top=0.45).translate([rx_r, ry_r, t_deck + 4.45])
    locker_straps = [
        chamfered_z_prism(15.2, 2.4, 1.65, ch_xy=0.4, ch_top=0.35).translate([rx_r, ry_r + sy * 5.2, t_deck + 4.65])
        for sy in (-1.0, +1.0)
    ]
    locker_bolts = [
        support_free_hex_bolt(r_base=0.88, proud_mm=0.52, axis="+Z", anchor_mm=0.8).translate([rx_r + sx * 5.2, ry_r + sy * 5.2, t_deck + 6.24])
        for sx in (-1.0, +1.0)
        for sy in (-1.0, +1.0)
    ]
    locker_apron = [
        chamfered_z_prism(15.2, 2.2, 0.75, ch_xy=0.4, ch_top=0.25).translate([rx_r, ry_r + sy * 14.0, t_deck - 0.2])
        for sy in (-1.0, +1.0)
    ]
    top_adds.append(batch_union([locker, locker_lid, *locker_straps, *locker_bolts, *locker_apron]))

    # Rear Exposed Deck Fascia Blocks & Anchor Bolts (`y = y_rear = +67.5`)
    for sx in (-1.0, +1.0):
        top_adds.append(beveled_y_plate(sx * 20.0 - 6.0, sx * 20.0 + 6.0, 0.8, t_deck - 1.2, y_rear, 0.95, outward_sign=+1.0, anchor_mm=1.6))
        top_adds.append(support_free_hex_bolt(r_base=1.02, proud_mm=0.60, axis="+Y", anchor_mm=0.9).translate([sx * 20.0, y_rear + 0.90, t_deck * 0.48]))

    # Carve top cuts FIRST, union top adds, then apply ultra-subtle concrete grain ONLY to parapets!
    slab_carved = batch_diff(slab, top_cuts)
    deck = batch_union([slab_carved, *top_adds])
    deck = keep_main_island(clamp_z0_flat(deck))

    if cfg.apply_weathering and cfg.deck_weather_amp_mm > 1e-4:
        deck = apply_terrain_weathering(
            deck,
            WeatheringConfig(
                material="cast_ferrocrete",
                max_edge_mm=2.0,
                target_max_tris=80_000,
                amp_mm=cfg.deck_weather_amp_mm,
                z_bed_protect_mm=3.5,
                protect_z_planes=(t_deck,),
                z_plane_half_band_mm=2.4,
                overhang_nz_cutoff=-0.34,
                top_face_damp=0.45,
                seed=cfg.seed + 99,
            ),
            exclude_boxes=[
                (-33.0, +33.0, cy_gun - 33.0, cy_gun + 33.0, -2.0, t_deck + 5.0),
                (-64.0, -40.0, 20.0, 50.0, -2.0, t_deck + 8.0),
                (+40.0, +64.0, 20.0, 50.0, -2.0, t_deck + 8.0),
            ],
            exclude_fade_mm=2.4,
        )
        deck = keep_main_island(clamp_z0_flat(deck ^ mf.Manifold.extrude(mf.CrossSection([deck_poly]), t_deck + sh_h + 6.0).translate([0.0, 0.0, -1.0])))

    # --- E. 4 POKA-YOKE `40.3 deg`-PEAKED FEMALE MORTISE POCKETS IN 100% SOLID Z=0 BOTTOM ---
    c_t = cfg.tenon_clear_mm
    pw = cfg.tenon_len_mm + 2.0 * c_t
    pd = cfg.tenon_width_mm + 2.0 * c_t
    p_str_h = 3.90
    peak_h = (pd * 0.5) * 1.18
    flare = 0.70

    def _poka_yoke_mortise_cutter() -> mf.Manifold:
        yz_m = [(-pd * 0.5, -0.5), (pd * 0.5, -0.5), (pd * 0.5, p_str_h), (0.0, p_str_h + peak_h), (-pd * 0.5, p_str_h)]
        main_p = extrude_yz_profile(yz_m, -pw * 0.5, pw * 0.5)
        r_f0 = np.asarray(
            [[-pw * 0.5 - flare, -pd * 0.5 - flare, -0.35], [pw * 0.5 + flare, -pd * 0.5 - flare, -0.35], [pw * 0.5 + flare, pd * 0.5 + flare, -0.35], [-pw * 0.5 - flare, pd * 0.5 + flare, -0.35]],
            dtype=np.float64,
        )
        r_f1 = np.asarray(
            [[-pw * 0.5 - flare, -pd * 0.5 - flare, 0.02], [pw * 0.5 + flare, -pd * 0.5 - flare, 0.02], [pw * 0.5 + flare, pd * 0.5 + flare, 0.02], [-pw * 0.5 - flare, pd * 0.5 + flare, 0.02]],
            dtype=np.float64,
        )
        r_f2 = np.asarray(
            [[-pw * 0.5, -pd * 0.5, flare + 0.02], [pw * 0.5, -pd * 0.5, flare + 0.02], [pw * 0.5, pd * 0.5, flare + 0.02], [-pw * 0.5, pd * 0.5, flare + 0.02]],
            dtype=np.float64,
        )
        funnel = loft_rings_manifold([r_f0, r_f1, r_f2], cap_start=True, cap_end=True)
        return batch_union([main_p, funnel])

    mortise_cuts: List[mf.Manifold] = []
    for tx_c in (-29.0, +29.0):
        mortise_cuts.append(_poka_yoke_mortise_cutter().translate([tx_c, cfg.tenon_v_center_mm, 0.0]))
    mortise_cuts.append(
        _poka_yoke_mortise_cutter()
        .translate([-49.0, cfg.tenon_v_center_mm - cfg.v_ext_core_mm, 0.0])
        .rotate([0.0, 0.0, -60.0])
        .translate([p_ext_L[0], p_ext_L[1], 0.0])
    )
    mortise_cuts.append(
        _poka_yoke_mortise_cutter()
        .translate([+49.0, cfg.tenon_v_center_mm - cfg.v_ext_core_mm, 0.0])
        .rotate([0.0, 0.0, +60.0])
        .translate([p_ext_R[0], p_ext_R[1], 0.0])
    )
    deck = keep_main_island(clamp_z0_flat(batch_diff(deck, mortise_cuts)))

    # --- F. BOLD UPRIGHT 30 mm Primary Armorer's Shield (`COSPLAY / DAD 3D`, 1.00 mm crisp deboss!) ---
    if cfg.embed_foundry_mark:
        sh_cx, sh_cy = 0.0, cy_gun
        deck = _rotate_around_z_point(deck, sh_cx, sh_cy, 180.0)
        deck = embed_underside_foundry_shield(
            deck,
            cx=sh_cx,
            cy=sh_cy,
            shield_width_mm=cfg.foundry_shield_w_mm,
            depth_mm=cfg.foundry_shield_depth_mm,
        )
        deck = _rotate_around_z_point(deck, sh_cx, sh_cy, 180.0)

    return keep_main_island(clamp_z0_flat(deck))


# ==============================================================================
# 7. Public FoldForge Entrypoint (`build_kit`)
# ==============================================================================
def build_kit(
    concept_img: Optional[Path] = None,
) -> Tuple[mf.Manifold, Dict[str, mf.Manifold], Dict[str, Any]]:
    cfg = FoldForgeF11Config()
    left_wing, center_wall, right_wing, kin_info = _build_three_hinged_flak_walls(cfg)
    folded_m = kin_info.pop("folded_manifold")

    walls_pip = batch_union([left_wing, center_wall, right_wing])
    deck_flat = _build_dropin_flak_roof_deck(cfg)
    deck_seated = deck_flat.translate([0.0, 0.0, cfg.deck_seat_z_mm])

    deck_inter = deck_seated ^ walls_pip
    deck_clash_mm3 = 0.0 if deck_inter.is_empty() else abs(float(deck_inter.volume()))

    kin_pass = bool(
        kin_info["max_sweep_clash_mm3"] == 0.0
        and deck_clash_mm3 == 0.0
        and kin_info["folded_thickness_mm"] <= 46.0
        and kin_info["walls_islands"] == 3
    )
    kin_info["deck_seated_clash_mm3"] = round(deck_clash_mm3, 6)
    kin_info["deck_islands"] = len(deck_flat.decompose())
    kin_info["kinematic_pass"] = kin_pass

    showcase_m = batch_union([walls_pip, deck_seated])
    bb = showcase_m.bounding_box()
    dims = [round(float(bb[i + 3] - bb[i]), 2) for i in range(3)]

    print(
        f"  [F11 KINEMATICS] pass={kin_pass} | max_sweep_clash={kin_info['max_sweep_clash_mm3']} mm3 | "
        f"deck_clash={kin_info['deck_seated_clash_mm3']} mm3 | "
        f"folded_dims={kin_info['folded_dims_mm']} mm (thick={kin_info['folded_thickness_mm']} mm <= 46 mm) | "
        f"walls_isl={kin_info['walls_islands']} deck_isl={kin_info['deck_islands']}"
    )

    indiv_map: Dict[str, mf.Manifold] = {
        "f11_hinged_flak_walls": walls_pip,
        "f11_dropin_flak_roof_deck": deck_flat,
    }
    meta: Dict[str, Any] = {
        "kit_id": "F11",
        "slug": "foldable_brutalist_flak_redoubt",
        "round": "r3",
        "dims_mm": dims,
        "config": cfg.to_dict(),
        "kinematic_sweep": kin_info,
        "folded_manifold": folded_m,
        "foundry_mark": (
            f"Primary Armorer's Shield (COSPLAY / DAD 3D, {cfg.foundry_shield_w_mm:.0f} mm, "
            f"depth {cfg.foundry_shield_depth_mm:.2f} mm) UPRIGHT dead-center on solid Z=0 PEI underside of f11_dropin_flak_roof_deck"
        ),
    }
    return showcase_m, indiv_map, meta


__all__ = ["FoldForgeF11Config", "build_kit"]
