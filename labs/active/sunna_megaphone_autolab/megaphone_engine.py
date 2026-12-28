#!/usr/bin/env python3
"""
MW_315 — Sunna's Multi-Function Megaphone (Zenless Zone Zero) — Parametric Analytical CAD Engine
================================================================================================
Lab Sprint: `labs/active/sunna_megaphone_autolab/megaphone_engine.py`

Pure analytical `manifold3d` + `shapely` + `matplotlib.textpath` parametric geometry kernel
matched to HoYoverse's official 5-view turnaround (`ref_official_megaphone_5view_fullres.png`)
and our polished `v6` 0° side orthographic blueprint (`target_height = 216.0 mm`, `length ~ 339 mm`).

World Coordinate System (matches AutoLab `view_axis="Y"` front ortho camera from `-Y`):
  - `X`: Megaphone optical axis (`-X` = Flared slanted coral-pink bell LEFT,
         `+X` = White chassis & rear fluted cylinder RIGHT)
  - `Y`: Depth axis (`-Y` = Right-side canon face viewed by 0° ortho camera, `+Y` = Left-side face)
  - `Z`: Vertical height (`Z = 0.0` at pistol grip bottom -> `Z = 216.0 mm` at top horn/bow crest;
         Optical centerline at `Z = 127.0 mm`)
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.affinity import rotate as sh_rotate
from shapely.affinity import scale as sh_scale
from shapely.affinity import translate as sh_translate
from shapely.geometry import Polygon
from shapely.ops import unary_union

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold

FONT_ARIAL_BLACK = Path(r"C:\Windows\Fonts\ariblk.ttf")
FONT_BAHNSCHRIFT = Path(r"C:\Windows\Fonts\bahnschrift.ttf")


@dataclass
class MegaphoneConfig:
    """Tunable parametric specification for Sunna's Multi-Function Megaphone (MW_315)."""

    # Global 1:1 cosplay hand scale (~13.3" long x 8.5" tall — ideal teen/adult grip ergonomics!)
    target_height_mm: float = 216.0
    axis_z_mm: float = 127.0

    # --- 1. Slanted Exponential Flared Coral-Pink Horn Bell + Dark Rim Lip ---
    horn_x_neck: float = -8.0
    horn_x_front_center: float = -132.0
    horn_slant_slope: float = 0.40        # Front rim tilts forward at top (+Z -> more -X!)
    horn_r_neck: float = 36.0
    horn_r_rim: float = 84.0
    horn_flare_power: float = 2.15        # Sleek concave exponential bullhorn flare
    horn_wall_mm: float = 4.6
    rim_lip_radius_mm: float = 3.5        # Thin matte-charcoal rim trim bead
    staff_text_relief_mm: float = 1.6
    enable_horn_staff_text: bool = True

    # --- 2. Inner Perforated Acoustic Compression Barrel + 4 Struts + Lime Glow Ring ---
    inner_barrel_x_front: float = -112.0
    inner_barrel_x_back: float = -6.0
    inner_barrel_r_outer: float = 22.5
    inner_barrel_r_inner: float = 16.0
    inner_barrel_vents: bool = True       # 2 staggered rows of circular acoustic vent holes
    lime_ring_r_outer: float = 16.4
    lime_ring_r_inner: float = 10.5

    # --- 3. Rounded Cool-White Rectangular Electronics Chassis ---
    box_x_front: float = -8.0
    box_x_back: float = 104.0
    box_z_bot: float = 69.0
    box_z_top: float = 178.0
    box_half_y: float = 43.0
    box_corner_r: float = 13.5
    box_bevel_mm: float = 3.5

    # --- 4. Side Controls: 7-Hole Speaker Grille, Rotary Knob, Toggle, Winged Heart, 3-Bar LED ---
    speaker_x: float = 64.0
    speaker_z: float = 148.0
    speaker_r_bezel: float = 24.5
    speaker_r_plate: float = 19.0
    speaker_bezel_proud: float = 4.5
    knob_x: float = 18.0
    knob_z: float = 160.0
    knob_r: float = 7.8
    knob_h: float = 6.5
    toggle_x: float = 30.0
    toggle_z: float = 96.0
    emblem_x: float = 68.0
    emblem_z: float = 103.0
    enable_side_micro_details: bool = True
    enable_left_cb_band: bool = True      # Canon HoYoverse left-side (+Y) vertical CB stencil panel!

    # --- 5. Stepped Horizontally-Fluted Dark-Charcoal Rear Cylinder ---
    rear_x_front: float = 102.0
    rear_x_back: float = 164.0
    rear_r_base: float = 31.0
    rear_r_tip: float = 25.5
    rear_flute_count: int = 16
    rear_flute_depth: float = 2.6

    # --- 6. Ergonomic 3-Groove Angled Pistol Grip + Red Open Trigger + Lanyard Ring ---
    grip_x_top: float = 74.0
    grip_z_top: float = 72.0
    grip_x_bot: float = 96.0
    grip_z_bot: float = 4.0
    grip_width_x: float = 31.0
    grip_thick_y: float = 28.0
    grip_finger_grooves: bool = True
    grip_stipple_panels: bool = True
    trigger_x: float = 44.0
    trigger_z: float = 54.0
    lanyard_x: float = 111.0
    lanyard_z: float = 11.0

    # --- 7. 4x Sculpted Mint-Teal Polka-Dot Ribbon Bows with Notched Hanging Tails ---
    bow_polka_dots: bool = True
    bow_ribbon_tails: bool = True
    bow_soft_sculpted_r03: bool = False  # R03 softly rounded/folded plush ribbon bows
    r04_precision_lock: bool = False     # R04 exact controls + beveled dial + sleek curved trigger
    r05_plush_ribbon_lock: bool = False  # R05 3D hollow-loop folded satin bows + full-height silhouette lock
    bow_scale: float = 1.0
    bow_depth_y: float = 16.0
    staff_z_offset_mm: float = -22.0     # Vertical offset of STAFF. relative to axis_z_mm (-10 in R03 lifts S off bottom rim!)
    staff_x_pos_mm: float = -114.0

    # Mesh smoothness
    radial_segs: int = 72

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# SHARED HELPERS
# ==============================================================================

def _shapely_to_cs(geom) -> mf.CrossSection:
    polys: List[List[Tuple[float, float]]] = []
    geoms = [geom] if geom.geom_type == "Polygon" else list(getattr(geom, "geoms", []))
    for g in geoms:
        if g.is_empty or g.area < 1e-4:
            continue
        ext = list(g.exterior.coords)[:-1]
        if len(ext) >= 3:
            if not Polygon(ext).exterior.is_ccw:
                ext = ext[::-1]
            polys.append([(float(x), float(y)) for x, y in ext])
        for hole in g.interiors:
            hc = list(hole.coords)[:-1]
            if len(hc) >= 3:
                if Polygon(hc).exterior.is_ccw:
                    hc = hc[::-1]
                polys.append([(float(x), float(y)) for x, y in hc])
    return mf.CrossSection(polys, mf.FillRule.NonZero) if polys else mf.CrossSection()


def _text_to_poly(text: str, font_path: Path, height_mm: float) -> Any:
    fp = FontProperties(fname=str(font_path))
    tp = TextPath((0, 0), text, size=100.0, prop=fp)
    raw = [Polygon(pts).buffer(0.0) for pts in tp.to_polygons() if len(pts) >= 3]
    raw = [p for p in raw if not p.is_empty and p.area > 1e-3]
    if not raw:
        return Polygon()
    raw.sort(key=lambda p: p.area, reverse=True)
    outers, holes = [], []
    for p in raw:
        if any(o.contains(p.representative_point()) for o in outers):
            holes.append(p)
        else:
            outers.append(p)
    shp = unary_union(outers)
    if holes:
        shp = shp.difference(unary_union(holes))
    shp = shp.buffer(0.0)
    minx, miny, maxx, maxy = shp.bounds
    s = height_mm / max(1e-6, maxy - miny)
    shp = sh_translate(shp, -0.5 * (minx + maxx), -0.5 * (miny + maxy))
    return sh_scale(shp, xfact=s, yfact=s, origin=(0.0, 0.0))


def _beveled_extrude(shape_2d: Any, depth: float, bevel: float = 0.0, layers: int = 4) -> mf.Manifold:
    if shape_2d.is_empty:
        return mf.Manifold()
    if bevel <= 0.05 or layers <= 1:
        return _shapely_to_cs(shape_2d).extrude(depth)
    bh = min(bevel, depth * 0.65)
    base_h = max(0.2, depth - bh)
    parts = [_shapely_to_cs(shape_2d).extrude(base_h + 0.12)]
    dz = bh / layers
    for i in range(layers):
        t = (i + 0.5) / layers
        inset = bevel * (1.0 - math.sqrt(max(0.0, 1.0 - t * t))) * 0.90
        g = shape_2d.buffer(-inset)
        if g.is_empty or g.area < 0.2:
            break
        parts.append(_shapely_to_cs(g).extrude(dz + 0.15).translate([0.0, 0.0, base_h + i * dz]))
    return batch_union(parts)


def horn_radius_at_x(x: float, cfg: MegaphoneConfig) -> float:
    """Smooth exponential concave megaphone flare radius from `horn_x_neck` to front."""
    # Normalized distance from neck forward (0 at neck -> 1 at front extreme)
    span = max(1.0, cfg.horn_x_neck - (cfg.horn_x_front_center - cfg.horn_slant_slope * cfg.horn_r_rim))
    t = max(0.0, min(1.05, (cfg.horn_x_neck - x) / span))
    return cfg.horn_r_neck + (cfg.horn_r_rim - cfg.horn_r_neck) * (t ** cfg.horn_flare_power)


def horn_slant_x_at_z(z: float, cfg: MegaphoneConfig) -> float:
    """Exact slanted front rim plane `x_rim(z)` (top lip sticks farther left `-X` than bottom lip!)."""
    return cfg.horn_x_front_center - cfg.horn_slant_slope * (z - cfg.axis_z_mm)


def revolve_x(xr_pts: Sequence[Tuple[float, float]], zc: float, segs: int = 72) -> mf.Manifold:
    angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    ca, sa = np.cos(angs), np.sin(angs)
    rings = [
        np.stack([np.full(segs, float(x)), max(0.05, float(r)) * ca, zc + max(0.05, float(r)) * sa], axis=1)
        for x, r in xr_pts
    ]
    return loft_rings_manifold(
        rings,
        cap_start=True,
        cap_end=True,
        start_center=np.array([float(xr_pts[0][0]), 0.0, zc]),
        end_center=np.array([float(xr_pts[-1][0]), 0.0, zc]),
    )


# ==============================================================================
# MODULAR COMPONENT BUILDERS (EXACT WORLD COORDINATES)
# ==============================================================================

def build_horn_and_rim(cfg: MegaphoneConfig) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Returns `(coral_pink_horn_bell, charcoal_slanted_rim_lip)` with exact `~21°` slanted bullhorn face!
    """
    zc = cfg.axis_z_mm
    x_min = cfg.horn_x_front_center - cfg.horn_slant_slope * cfg.horn_r_rim - 12.0
    xs = np.linspace(x_min, cfg.horn_x_neck, 34)
    outer_pts = [(float(x), horn_radius_at_x(float(x), cfg)) for x in xs]
    inner_pts = [(float(x), max(12.0, horn_radius_at_x(float(x), cfg) - cfg.horn_wall_mm)) for x in xs]
    # Keep inner hollow extending cleanly past front & back, leaving solid rear neck flange!
    inner_pts[0] = (x_min - 8.0, inner_pts[0][1] + 5.0)
    inner_pts[-1] = (cfg.horn_x_neck - 8.0, cfg.horn_r_neck - 8.0)

    horn_solid = revolve_x(outer_pts, zc, segs=cfg.radial_segs)
    horn_hollow = revolve_x(inner_pts, zc, segs=cfg.radial_segs)
    horn_raw = horn_solid - horn_hollow

    # Slanted plane cutter (`x < horn_slant_x_at_z(z)` gets cleanly sliced off!)
    # Ry(-slant_deg) tilts top (-Z' / +Z) toward -X, matching horn_slant_x_at_z(z) = xc - slope*(z-zc)!
    slant_deg = math.degrees(math.atan(cfg.horn_slant_slope))
    front_cut = (
        mf.Manifold.cube([300.0, 400.0, 400.0])
        .translate([-300.0, -200.0, -200.0])
        .rotate([0.0, -slant_deg, 0.0])
        .translate([cfg.horn_x_front_center, 0.0, zc])
    )
    horn_bell = horn_raw - front_cut

    # Crisp dark-charcoal slanted lip trim torus swept directly along the slanted elliptical bell rim!
    segs = cfg.radial_segs
    angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    # Solve exact (x_rim, y_rim, z_rim) intersection of exponential flare with slant plane for each angle theta!
    rim_centers = []
    for th in angs:
        # Iterative fixed-point solve for r & x on slant plane (converges in 5 iters!)
        r_est = cfg.horn_r_rim * 0.85
        for _ in range(10):
            z_est = zc + r_est * math.sin(th)
            x_est = horn_slant_x_at_z(z_est, cfg)
            r_est = horn_radius_at_x(x_est, cfg) - 0.5 * cfg.horn_wall_mm
        z_f = zc + r_est * math.sin(th)
        x_f = horn_slant_x_at_z(z_f, cfg)
        y_f = r_est * math.cos(th)
        rim_centers.append(np.array([x_f, y_f, z_f]))

    # Loft smooth circular bead tube (`rim_lip_radius_mm`) along closed rim curve!
    m_tube = 14
    t_angs = np.linspace(0.0, 2.0 * math.pi, m_tube, endpoint=False)
    tube_rings = []
    for k in range(segs):
        p = rim_centers[k]
        p_prev = rim_centers[(k - 1) % segs]
        p_next = rim_centers[(k + 1) % segs]
        tang = p_next - p_prev
        tang /= max(1e-9, float(np.linalg.norm(tang)))
        rad_dir = np.array([0.0, p[1], p[2] - zc])
        rad_dir /= max(1e-9, float(np.linalg.norm(rad_dir)))
        n1 = rad_dir - np.dot(rad_dir, tang) * tang
        n1 /= max(1e-9, float(np.linalg.norm(n1)))
        n2 = np.cross(tang, n1)
        ring = [p + cfg.rim_lip_radius_mm * (math.cos(a) * n1 + math.sin(a) * n2) for a in t_angs]
        tube_rings.append(np.asarray(ring))
    rim_lip = loft_rings_manifold(tube_rings, closed_loop=True)

    # Optional crisp `STAFF.` embossed cleanly along the lower-front exterior pink bell!
    if cfg.enable_horn_staff_text and cfg.staff_text_relief_mm > 0.2:
        txt_2d = _text_to_poly("STAFF.", FONT_ARIAL_BLACK, height_mm=16.5)
        # Rotate to run parallel to the slanted lower-left horn rim (~68° from horizontal!)
        txt_rot = sh_rotate(txt_2d, 68.0 + 180.0, origin=(0.0, 0.0))  # Reads vertically up-left along rim!
        txt_rot = sh_rotate(txt_2d, 112.0, origin=(0.0, 0.0))
        # Extrude slab & intersect with an outer shell offset of the pink horn (`+staff_text_relief_mm`)!
        txt_slab = _beveled_extrude(txt_rot, depth=140.0, bevel=0.0).rotate([90.0, 0.0, 0.0])
        # Position on front-lower (-Y) flank near front rim!
        txt_placed = txt_slab.translate([cfg.staff_x_pos_mm, 0.0, zc + cfg.staff_z_offset_mm])
        shell_outer = revolve_x([(x, r + cfg.staff_text_relief_mm) for x, r in outer_pts], zc, segs=cfg.radial_segs) - front_cut
        shell_inner = revolve_x([(x, max(10.0, r - 1.2)) for x, r in outer_pts], zc, segs=cfg.radial_segs)
        # Keep only -Y front flank half
        front_half = mf.Manifold.cube([300.0, 200.0, 300.0]).translate([-250.0, -200.0, 0.0])
        staff_relief = (txt_placed ^ (shell_outer - shell_inner)) ^ front_half
        horn_bell = horn_bell + staff_relief

    return horn_bell, rim_lip


def build_inner_acoustic_barrel(cfg: MegaphoneConfig) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Returns `(perforated_black_barrel_and_struts, neon_lime_inner_ring)` centered inside the pink horn!
    """
    zc = cfg.axis_z_mm
    xf = cfg.inner_barrel_x_front
    xb = cfg.inner_barrel_x_back
    ro = cfg.inner_barrel_r_outer
    ri = cfg.inner_barrel_r_inner

    # Stepped cylindrical barrel (slight chamfered nozzle lip at front)
    barrel_out = revolve_x(
        [(xf, ro - 2.5), (xf + 4.0, ro), (xb - 14.0, ro + 2.0), (xb, ro + 7.5)],
        zc,
        segs=48,
    )
    barrel_in = revolve_x(
        [(xf - 4.0, ri), (xb - 10.0, ri - 1.5)],
        zc,
        segs=48,
    )
    barrel = barrel_out - barrel_in

    # 2 staggered rows of crisp circular acoustic perforation holes!
    if cfg.inner_barrel_vents:
        vents = []
        n_v = 10
        for row_idx, x_v in enumerate((xf + 16.0, xf + 32.0)):
            ang_off = 0.5 * (2.0 * math.pi / n_v) if row_idx == 1 else 0.0
            for k in range(n_v):
                th = ang_off + 2.0 * math.pi * k / n_v
                vc = mf.Manifold.cylinder(ro * 2.4, 3.4, 3.4, circular_segments=18, center=True)
                vc = vc.rotate([90.0, 0.0, 0.0]).rotate([math.degrees(th), 0.0, 0.0]).translate([x_v, 0.0, zc])
                vents.append(vc)
        barrel = batch_diff(barrel, vents)

    # 4 sturdy radial support struts anchoring barrel cleanly to inner pink horn wall!
    struts = []
    x_st = xf + 38.0
    r_horn_here = horn_radius_at_x(x_st, cfg) - cfg.horn_wall_mm + 2.5
    strut_len = max(12.0, r_horn_here - (ro - 3.0))
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        st = mf.Manifold.cube([12.0, strut_len, 6.2]).translate([x_st - 6.0, ro - 3.0, -3.1])
        st = st.rotate([ang_deg, 0.0, 0.0]).translate([0.0, 0.0, zc])
        struts.append(st)

    black_driver = batch_union([barrel] + struts)

    # Crisp neon-lime concentric glowing acoustic ring nested inside the nozzle throat!
    lime_out = revolve_x([(xf + 3.0, cfg.lime_ring_r_outer), (xf + 24.0, cfg.lime_ring_r_outer)], zc, segs=48)
    lime_in = revolve_x([(xf - 2.0, cfg.lime_ring_r_inner), (xf + 28.0, cfg.lime_ring_r_inner)], zc, segs=48)
    # Recessed dark center dome cap behind lime ring
    center_plug = revolve_x([(xf + 14.0, cfg.lime_ring_r_inner + 1.0), (xf + 26.0, cfg.lime_ring_r_inner + 1.0)], zc, segs=36)
    lime_ring = lime_out - lime_in
    black_driver = black_driver + center_plug

    return black_driver, lime_ring


def build_white_chassis_and_controls(
    cfg: MegaphoneConfig,
) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Returns `(white_chassis, black_controls_grilles, pink_emblems, lime_led_bars)`.
    """
    x0, x1 = cfg.box_x_front, cfg.box_x_back
    z0, z1 = cfg.box_z_bot, cfg.box_z_top
    hy = cfg.box_half_y
    cr = cfg.box_corner_r

    # Rounded rectangular profile in XZ plane (`x0..x1`, `z0..z1`), extruded along Y (`-hy..+hy`) with clean edge bevels!
    rect = Polygon([(x0 + cr, z0 + cr), (x1 - cr, z0 + cr), (x1 - cr, z1 - cr), (x0 + cr, z1 - cr)]).buffer(cr, resolution=12)
    half_box = _beveled_extrude(rect, depth=hy + 0.5, bevel=cfg.box_bevel_mm, layers=4)
    # Rotate +Z -> +Y (Rx(-90°): (x,y,z) -> (x, z, -y); Wait: rect is in (x, z) so put rect in XY then rotate Rx(90)!)
    # Let's map cleanly: build half_box with rect(x, z), extrude along +Z (0..hy):
    # Rx(+90°): (x, y, z) -> (x, -z, y) => (x_old, z_old, depth) -> (x_old, -depth, z_old)!
    # So Rx(+90°) maps rect(x, z) directly to world (X, -Y, Z) cleanly!
    front_half = half_box.rotate([90.0, 0.0, 0.0])  # spans Y = -hy .. 0
    back_half = front_half.mirror([0.0, 1.0, 0.0])  # spans Y = 0 .. +hy
    chassis = front_half + back_half

    # Front circular collar socket step blending white box cleanly into pink horn neck
    front_collar = revolve_x(
        [(x0 - 6.0, cfg.horn_r_neck + 2.5), (x0 + 4.0, cfg.horn_r_neck + 4.5)],
        cfg.axis_z_mm,
        segs=cfg.radial_segs,
    )
    chassis = chassis + front_collar

    # --- Raised Smooth Circular Speaker Bezels + Recessed 7-Hole Dark Speaker Plates (BOTH ±Y faces!) ---
    sx, sz = cfg.speaker_x, cfg.speaker_z
    bezel_parts, grille_parts, pockets = [], [], []
    for sy in (-1.0, 1.0):
        # Outer smooth round raised white bezel (ZERO diagonal tick bars!)
        bz_o = mf.Manifold.cylinder(cfg.speaker_bezel_proud + 4.0, cfg.speaker_r_bezel, cfg.speaker_r_bezel - 1.2, circular_segments=48)
        bz_i = mf.Manifold.cylinder(cfg.speaker_bezel_proud + 10.0, cfg.speaker_r_plate + 0.35, cfg.speaker_r_plate + 0.35, circular_segments=48).translate([0.0, 0.0, -2.0])
        bz = bz_o - bz_i
        # Orient +Z outward along sy*Y
        bz = bz.rotate([90.0 if sy < 0 else -90.0, 0.0, 0.0]).translate([sx, sy * (hy - 3.5), sz])
        bezel_parts.append(bz)

        # Recessed pocket in white chassis wall
        pkt = mf.Manifold.cylinder(8.0, cfg.speaker_r_plate + 0.35, cfg.speaker_r_plate + 0.35, circular_segments=48)
        pkt = pkt.rotate([90.0 if sy < 0 else -90.0, 0.0, 0.0]).translate([sx, sy * (hy - 4.5), sz])
        pockets.append(pkt)

        # Dark charcoal 7-hole speaker plate (1 center + 6 outer holes!)
        plate = mf.Manifold.cylinder(5.2, cfg.speaker_r_plate, cfg.speaker_r_plate, circular_segments=48)
        holes = [mf.Manifold.cylinder(10.0, 3.6, 3.6, circular_segments=20).translate([0.0, 0.0, -2.0])]
        for k in range(6):
            ang = math.radians(60.0 * k + 30.0)
            holes.append(mf.Manifold.cylinder(10.0, 3.5, 3.5, circular_segments=20).translate([11.2 * math.cos(ang), 11.2 * math.sin(ang), -2.0]))
        plate = batch_diff(plate, holes)
        plate = plate.rotate([90.0 if sy < 0 else -90.0, 0.0, 0.0]).translate([sx, sy * (hy - 3.2), sz])
        grille_parts.append(plate)

    chassis = batch_union([batch_diff(chassis, pockets)] + bezel_parts)

    # --- Right-Side (-Y) Rotary Knob, Toggle Switch, & Small Round Fastener Dot ---
    # 1. Upper-front rotary dial (`knob_x, knob_z`) — sleek smooth beveled dial in R04 (zero gear-like teeth!)
    if cfg.r04_precision_lock:
        knob_base = mf.Manifold.cylinder(cfg.knob_h + 2.5, cfg.knob_r, cfg.knob_r - 1.2, circular_segments=40)
        knob_cap = mf.Manifold.cylinder(1.8, cfg.knob_r - 1.2, cfg.knob_r - 2.6, circular_segments=40).translate([0.0, 0.0, cfg.knob_h + 2.0])
        notch = mf.Manifold.cube([2.0, 5.5, 2.5], center=True).translate([0.0, cfg.knob_r * 0.45, cfg.knob_h + 3.2])
        knob_m = ((knob_base + knob_cap) - notch).rotate([90.0, 0.0, 0.0]).translate([cfg.knob_x, -(hy - 2.0), cfg.knob_z])
    else:
        knob_base = mf.Manifold.cylinder(cfg.knob_h + 3.0, cfg.knob_r, cfg.knob_r - 0.8, circular_segments=32)
        knurls = []
        for k in range(12):
            ang = math.radians(30.0 * k)
            knurls.append(mf.Manifold.cylinder(cfg.knob_h + 2.0, 1.3, 1.3, circular_segments=10).translate([cfg.knob_r * math.cos(ang), cfg.knob_r * math.sin(ang), 0.5]))
        knob_m = (knob_base + batch_union(knurls)).rotate([90.0, 0.0, 0.0]).translate([cfg.knob_x, -(hy - 2.0), cfg.knob_z])
    grille_parts.append(knob_m)

    # 2. Lower-front toggle switch plate + lever (`toggle_x, toggle_z`) & lower-front small round port dot
    tog_plate = mf.Manifold.cylinder(4.0, 6.2, 5.8, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([cfg.toggle_x, -(hy - 1.5), cfg.toggle_z])
    tog_lever = mf.Manifold.cylinder(8.5, 1.8, 2.3, circular_segments=16).rotate([72.0, 0.0, 0.0]).translate([cfg.toggle_x, -(hy + 1.5), cfg.toggle_z])
    port_dot = mf.Manifold.cylinder(3.2, 3.0, 3.0, circular_segments=20).rotate([90.0, 0.0, 0.0]).translate([cfg.toggle_x, -(hy - 1.5), cfg.box_z_bot + 11.0])
    grille_parts.extend([tog_plate, tog_lever, port_dot])

    # --- Sculpted Pastel-Pink Angel-Winged Heart + Halo Emblem & 3-Segment Neon-Lime LED Meter (BOTH ±Y sides!) ---
    pink_emblems, lime_bars = [], []
    if cfg.enable_side_micro_details:
        # Heart polygon (crisper, bolder relief in R04 so heart + wings + halo pop in 18° raking clay!)
        em_sc = 1.18 if cfg.r04_precision_lock else 1.0
        th = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
        hx = 0.55 * em_sc * (16.0 * np.sin(th) ** 3)
        hy_p = 0.55 * em_sc * (13.0 * np.cos(th) - 5.0 * np.cos(2 * th) - 2.0 * np.cos(3 * th) - np.cos(4 * th))
        heart_p = Polygon(np.stack([hx, hy_p], axis=1)).buffer(0.0)
        # Symmetrical small angel wings flanking the heart
        wing_r = Polygon([(5.0 * em_sc, 1.0 * em_sc), (15.5 * em_sc, 6.5 * em_sc), (16.5 * em_sc, 2.0 * em_sc), (13.0 * em_sc, -1.5 * em_sc), (14.0 * em_sc, -4.5 * em_sc), (5.0 * em_sc, -3.5 * em_sc)]).buffer(0.7)
        wing_l = sh_scale(wing_r, xfact=-1.0, yfact=1.0, origin=(0.0, 0.0))
        # Crisp oval halo above heart
        halo_o = Polygon([(9.2 * em_sc * math.cos(a), 11.6 * em_sc + 2.8 * em_sc * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)])
        halo_i = Polygon([(6.0 * em_sc * math.cos(a), 11.6 * em_sc + 1.2 * em_sc * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)])
        emblem_2d = unary_union([heart_p, wing_r, wing_l, halo_o.difference(halo_i)]).buffer(0.0)
        em_depth = 5.4 if cfg.r04_precision_lock else 4.0
        emblem_3d = _beveled_extrude(emblem_2d, depth=em_depth, bevel=0.65, layers=3)

        # 3-segment neon-lime horizontal LED meter bar
        bar_segs = [
            mf.Manifold.cube([7.5, 3.6, 3.2], center=True).translate([(k - 1) * 9.5, 0.0, 0.0])
            for k in range(3)
        ]
        bar_3d = batch_union(bar_segs)

        for sy in (-1.0, 1.0):
            em = emblem_3d.rotate([90.0 if sy < 0 else -90.0, 0.0, 0.0]).translate([cfg.emblem_x, sy * (hy - 1.2), cfg.emblem_z])
            pink_emblems.append(em)
            lb = bar_3d.translate([cfg.emblem_x, sy * (hy + 0.4), cfg.box_z_bot + 12.0])
            lime_bars.append(lb)

        # Canon Left-Side (+Y) Vertical `CR` / `CB` Stencil Band (from official HoYoverse 5-view left ortho!)
        if cfg.enable_left_cb_band:
            cb_2d = sh_rotate(_text_to_poly("CR", FONT_ARIAL_BLACK, height_mm=22.0), 90.0, origin=(0.0, 0.0))
            cb_3d = _beveled_extrude(cb_2d, depth=3.0, bevel=0.5, layers=2)
            cb_3d = cb_3d.rotate([-90.0, 0.0, 0.0]).translate([cfg.box_x_front + 24.0, +(hy - 0.8), cfg.axis_z_mm])
            grille_parts.append(cb_3d)

    return chassis, batch_union(grille_parts), batch_union(pink_emblems), batch_union(lime_bars)


def build_rear_ribbed_cylinder(cfg: MegaphoneConfig) -> mf.Manifold:
    """Stepped horizontally-fluted dark-charcoal rear battery/mic module (`rear_x_front .. rear_x_back`)."""
    zc = cfg.axis_z_mm
    xf, xb = cfg.rear_x_front, cfg.rear_x_back
    rb, rt = cfg.rear_r_base, cfg.rear_r_tip

    core = revolve_x(
        [
            (xf, rb + 3.0),
            (xf + 5.0, rb + 3.0),
            (xf + 7.0, rb),
            (xb - 14.0, rb - 1.5),
            (xb - 10.0, rt + 1.5),
            (xb - 4.0, rt),
            (xb, rt - 4.0),
        ],
        zc,
        segs=cfg.radial_segs,
    )

    # 16 crisp axial cooling flutes/ribs running longitudinally along the rear cylinder!
    flutes = []
    n_f = cfg.rear_flute_count
    flute_len = (xb - 15.0) - (xf + 8.0)
    flute_xc = 0.5 * ((xb - 15.0) + (xf + 8.0))
    for k in range(n_f):
        ang = 2.0 * math.pi * k / n_f
        fl = mf.Manifold.cylinder(flute_len, cfg.rear_flute_depth, cfg.rear_flute_depth, circular_segments=12, center=True)
        fl = fl.rotate([0.0, 90.0, 0.0]).translate([flute_xc, (rb - 0.4) * math.cos(ang), zc + (rb - 0.4) * math.sin(ang)])
        flutes.append(fl)

    # Recessed circular dial dimple on flat rear cap face (`X = xb`)
    rear_dish = revolve_x([(xb - 4.5, rt - 9.0), (xb + 3.0, rt - 7.5)], zc, segs=48)
    rear_boss = revolve_x([(xb - 5.0, 10.5), (xb - 1.0, 9.5)], zc, segs=36)
    return (batch_diff(core, flutes) - rear_dish) + rear_boss


def build_pistol_grip_and_trigger(cfg: MegaphoneConfig) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Returns `(ergonomic_black_pistol_grip_with_lanyard_loop, bright_red_curved_open_trigger)`.
    """
    # Swept ergonomic grip loft from chassis underside down to angled heel (`Z = 6 .. 74 mm`)
    n_s = 22
    segs = 44
    angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    ca, sa = np.cos(angs), np.sin(angs)
    rings = []
    for i in range(n_s):
        t = i / (n_s - 1)  # 0 at bottom heel -> 1 at top chassis root
        z = cfg.grip_z_bot + (cfg.grip_z_top - cfg.grip_z_bot) * t
        # Gentle ergonomic backward sweep
        cx = cfg.grip_x_bot + (cfg.grip_x_top - cfg.grip_x_bot) * (t ** 0.85)
        # Slightly wider ergonomic palm swell in middle & top flared neck!
        wx = 0.5 * cfg.grip_width_x * (0.94 + 0.14 * math.sin(math.pi * t) + 0.18 * (t ** 3))
        wy = 0.5 * cfg.grip_thick_y * (0.92 + 0.10 * math.sin(math.pi * t) + 0.14 * (t ** 3))
        # Superellipse cross-section for comfy rounded rectangular pistol grip feel
        rx = np.sign(ca) * (np.abs(ca) ** 0.78) * wx
        ry = np.sign(sa) * (np.abs(sa) ** 0.78) * wy
        rings.append(np.stack([cx + rx, ry, np.full(segs, z)], axis=1))

    grip = loft_rings_manifold(
        rings,
        cap_start=True,
        cap_end=True,
        start_center=np.array([cfg.grip_x_bot, 0.0, cfg.grip_z_bot]),
        end_center=np.array([cfg.grip_x_top, 0.0, cfg.grip_z_top]),
    )

    # 3 ergonomic front scalloped finger grooves along the front (-X) edge of the grip!
    if cfg.grip_finger_grooves:
        grooves = []
        for idx in range(3):
            tg = 0.24 + idx * 0.24
            zg = cfg.grip_z_bot + (cfg.grip_z_top - cfg.grip_z_bot) * tg
            xg = cfg.grip_x_bot + (cfg.grip_x_top - cfg.grip_x_bot) * (tg ** 0.85) - 0.5 * cfg.grip_width_x - 1.5
            gc = mf.Manifold.cylinder(cfg.grip_thick_y + 16.0, 6.2, 6.2, circular_segments=24, center=True)
            grooves.append(gc.rotate([90.0, 0.0, 0.0]).translate([xg, 0.0, zg]))
        grip = batch_diff(grip, grooves)

    # Subtle recessed side grip inlay panels on ±Y
    if cfg.grip_stipple_panels:
        inlay_pts = []
        for t in (0.18, 0.80):
            z = cfg.grip_z_bot + (cfg.grip_z_top - cfg.grip_z_bot) * t
            cx = cfg.grip_x_bot + (cfg.grip_x_top - cfg.grip_x_bot) * (t ** 0.85)
            inlay_pts.append((cx, z))
        p0, p1 = inlay_pts
        ang_g = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])) - 90.0
        len_g = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        panel_2d = Polygon([(-7.0, -0.5 * len_g), (7.0, -0.5 * len_g), (7.0, 0.5 * len_g), (-7.0, 0.5 * len_g)]).buffer(3.0)
        panel_cut = _beveled_extrude(panel_2d, depth=cfg.grip_thick_y + 10.0, bevel=0.0)
        panel_cut = panel_cut.translate([0.0, 0.0, -0.5 * (cfg.grip_thick_y + 10.0)])
        panel_cut = panel_cut.rotate([90.0, 0.0, 0.0]).rotate([0.0, -ang_g, 0.0]).translate([mx, 0.0, mz])
        # Keep core inside (only carve 1.4 mm recessed frame on ±Y!)
        core_keep = mf.Manifold.cube([120.0, cfg.grip_thick_y - 2.8, 120.0], center=True).translate([mx, 0.0, mz])
        grip = grip - (panel_cut - core_keep)

    # Sturdy bottom-rear circular lanyard eyelet ring (`lanyard_x, lanyard_z`)!
    if cfg.r05_plush_ribbon_lock:
        l_ro, l_ri, l_th = 6.0, 3.0, 5.8
    elif cfg.r04_precision_lock:
        l_ro, l_ri, l_th = 7.4, 3.8, 6.6
    else:
        l_ro, l_ri, l_th = 8.5, 4.2, 7.0
    lan_o = mf.Manifold.cylinder(l_th, l_ro, l_ro, circular_segments=28, center=True).rotate([90.0, 0.0, 0.0]).translate([cfg.lanyard_x, 0.0, cfg.lanyard_z])
    lan_i = mf.Manifold.cylinder(14.0, l_ri, l_ri, circular_segments=24, center=True).rotate([90.0, 0.0, 0.0]).translate([cfg.lanyard_x, 0.0, cfg.lanyard_z])
    lan_stem = mf.Manifold.cube([11.0, l_th, 6.2], center=True).translate([cfg.lanyard_x - 6.0, 0.0, cfg.lanyard_z + 1.4])
    grip = grip + ((lan_o + lan_stem) - lan_i)

    # Bright red sleek curved open trigger tucked cleanly directly under chassis front!
    if cfg.r04_precision_lock:
        # Compact slender curved anime trigger blade tucked right under white box (zero blue overshoot!)
        trig_poly = Polygon([
            (cfg.trigger_x + 9.0, cfg.box_z_bot + 4.0),
            (cfg.trigger_x + 2.0, cfg.box_z_bot + 4.0),
            (cfg.trigger_x - 2.0, cfg.trigger_z + 2.0),
            (cfg.trigger_x - 3.5, cfg.trigger_z - 5.5),
            (cfg.trigger_x + 0.5, cfg.trigger_z - 6.8),
            (cfg.trigger_x + 4.5, cfg.trigger_z - 1.0),
            (cfg.trigger_x + 8.5, cfg.trigger_z + 5.0),
        ]).buffer(1.1)
        trig_3d = _beveled_extrude(trig_poly, depth=7.5, bevel=1.2, layers=3)
        trigger_red = trig_3d.translate([0.0, 0.0, -3.75]).rotate([90.0, 0.0, 0.0])
    else:
        trig_poly = Polygon([
            (cfg.trigger_x + 18.0, cfg.box_z_bot + 5.0),
            (cfg.trigger_x + 2.0, cfg.box_z_bot + 5.0),
            (cfg.trigger_x - 8.0, cfg.trigger_z + 2.0),
            (cfg.trigger_x - 4.0, cfg.trigger_z - 7.0),
            (cfg.trigger_x + 9.0, cfg.trigger_z - 1.0),
            (cfg.trigger_x + 18.0, cfg.trigger_z + 3.0),
        ]).buffer(2.2)
        trig_3d = _beveled_extrude(trig_poly, depth=10.5, bevel=1.8, layers=3)
        # Place centered on Y = 0!
        trigger_red = trig_3d.translate([0.0, 0.0, -5.25]).rotate([90.0, 0.0, 0.0])

    return grip, trigger_red


def _build_mint_ribbon_bow(
    span_w: float,
    loop_h: float,
    depth_t: float,
    tail_len: float,
    polka_dots: bool = True,
    with_tails: bool = True,
) -> mf.Manifold:
    """
    Build one crisp sculpted mint-teal 2-loop bow with center knot, notched hanging ribbon tails,
    and subtle raised/recessed polka-dot reliefs (centered in local XZ plane, extruded along ±Y).
    """
    hw = 0.5 * span_w
    hh = 0.5 * loop_h

    # Left & right puffed rounded-trapezoid bow loops
    if with_tails and polka_dots:
        # Softly curved, plump anime ribbon loops with organic rounded outer bellies & pinched inner creases!
        r_ctrl = [
            (2.5, -hh * 0.28),
            (hw * 0.45, -hh * 0.82),
            (hw * 0.94, -hh * 0.98),
            (hw * 1.08, -hh * 0.35),
            (hw * 1.08, +hh * 0.35),
            (hw * 0.94, +hh * 0.98),
            (hw * 0.45, +hh * 0.82),
            (2.5, +hh * 0.28),
        ]
        # Chaikin smooth 2x for lush curved anime fabric look (zero sharp wedge corners!)
        pts = np.asarray(r_ctrl, dtype=np.float64)
        for _ in range(2):
            n = len(pts)
            np_l = []
            for i in range(n):
                p0, p1 = pts[i], pts[(i + 1) % n]
                np_l.append(0.75 * p0 + 0.25 * p1)
                np_l.append(0.25 * p0 + 0.75 * p1)
            pts = np.asarray(np_l, dtype=np.float64)
        r_loop = Polygon(pts).buffer(0.0)
    else:
        r_loop = Polygon([
            (2.0, -hh * 0.36),
            (hw, -hh * 0.96),
            (hw * 1.04, 0.0),
            (hw, +hh * 0.96),
            (2.0, +hh * 0.36),
        ]).buffer(3.2)
    l_loop = sh_scale(r_loop, xfact=-1.0, yfact=1.0, origin=(0.0, 0.0))

    # Central cinched pillow knot
    knot_2d = Polygon([(-5.2, -hh * 0.42), (5.2, -hh * 0.42), (5.2, hh * 0.42), (-5.2, hh * 0.42)]).buffer(2.6)

    parts = [
        _beveled_extrude(r_loop, depth=depth_t, bevel=3.2, layers=4).translate([0.0, 0.0, -0.5 * depth_t]),
        _beveled_extrude(l_loop, depth=depth_t, bevel=3.2, layers=4).translate([0.0, 0.0, -0.5 * depth_t]),
        _beveled_extrude(knot_2d, depth=depth_t + 3.2, bevel=2.4, layers=4).translate([0.0, 0.0, -0.5 * (depth_t + 3.2)]),
    ]

    if with_tails and tail_len > 4.0:
        # Two crisp notched swallowtail ribbon tails draping downward at ±24°!
        tw = max(7.0, span_w * 0.22)
        tail_r = Polygon([
            (1.0, -2.0),
            (tw * 0.85, -2.0),
            (tw * 1.35 + tail_len * 0.32, -tail_len),
            (tw * 0.72 + tail_len * 0.24, -tail_len + 6.5),  # Swallowtail V-notch!
            (tw * 0.15 + tail_len * 0.18, -tail_len),
        ]).buffer(0.8)
        tail_l = sh_scale(tail_r, xfact=-1.0, yfact=1.0, origin=(0.0, 0.0))
        t_d = depth_t * 0.62
        parts.append(_beveled_extrude(tail_r, depth=t_d, bevel=1.5, layers=3).translate([0.0, 0.0, -0.5 * t_d]))
        parts.append(_beveled_extrude(tail_l, depth=t_d, bevel=1.5, layers=3).translate([0.0, 0.0, -0.5 * t_d]))

    bow = batch_union(parts)
    # Orient local XY bow into world XZ (thickness along ±Y)!
    bow = bow.rotate([90.0, 0.0, 0.0])

    # Crisp pinched fabric fold creases fanning outward from center knot on BOTH ±Y faces!
    if with_tails and polka_dots:
        creases = []
        c_len = hw * 0.56
        for sx in (-1.0, 1.0):
            for ang_f in (-12.0, +12.0):
                cr = mf.Manifold.cylinder(c_len, 1.45, 0.65, circular_segments=12)
                cr = cr.rotate([0.0, 90.0 if sx > 0 else -90.0, 0.0]).rotate([0.0, ang_f * sx, 0.0])
                for sy in (-1.0, 1.0):
                    creases.append(cr.translate([sx * 4.5, sy * (0.5 * depth_t - 0.1), 0.0]))
        bow = batch_diff(bow, creases)

    # Subtle polka-dot puff reliefs on both front & back bow faces!
    if polka_dots:
        dots = []
        dot_u = mf.Manifold.sphere(2.25, circular_segments=14).scale([1.0, 0.52, 1.0])
        for dx, dz in (
            (-hw * 0.58, +hh * 0.34), (-hw * 0.68, -hh * 0.34), (-hw * 0.38, 0.0),
            (+hw * 0.58, +hh * 0.34), (+hw * 0.68, -hh * 0.34), (+hw * 0.38, 0.0),
        ):
            for sy in (-1.0, 1.0):
                dots.append(dot_u.translate([dx, sy * (0.5 * depth_t - 0.4), dz]))
        bow = batch_union([bow] + dots)

    return bow


def _build_plush_hollow_ribbon_bow(
    span_w: float,
    loop_h: float,
    depth_t: float,
    tail_len: float,
    polka_dots: bool = True,
    with_tails: bool = True,
) -> mf.Manifold:
    """
    Collector-grade 3D folded hollow-loop satin ribbon bow (R05):
    - Plump Chaikin-curved outer satin ribbon silhouette with smooth curved top/bottom folds
    - REAL open folded hollow ribbon-loop pockets carved longitudinally along the ribbon curl
      (visible in 3/4, raking clay, top, & rear views — zero stiff flat CAD wedges!)
    - Pinched satin gather pleats radiating from a lush pillowy rounded center knot
    - Sweeping gently curved V-notched swallowtail tails + raised polka-dot micro-reliefs!
    """
    hw = 0.5 * span_w
    hh = 0.5 * loop_h

    # Smooth plump curved satin bow loop profile in XZ (local XY before Rx(90))
    r_ctrl = [
        (3.2, -hh * 0.24),
        (hw * 0.42, -hh * 0.86),
        (hw * 0.90, -hh * 1.00),
        (hw * 1.06, -hh * 0.42),
        (hw * 1.06, +hh * 0.42),
        (hw * 0.90, +hh * 1.00),
        (hw * 0.42, +hh * 0.86),
        (3.2, +hh * 0.24),
    ]
    pts = np.asarray(r_ctrl, dtype=np.float64)
    for _ in range(3):
        n = len(pts)
        nxt = []
        for i in range(n):
            p0, p1 = pts[i], pts[(i + 1) % n]
            nxt.append(0.75 * p0 + 0.25 * p1)
            nxt.append(0.25 * p0 + 0.75 * p1)
        pts = np.asarray(nxt, dtype=np.float64)
    r_loop_2d = Polygon(pts).buffer(0.0)
    l_loop_2d = sh_scale(r_loop_2d, xfact=-1.0, yfact=1.0, origin=(0.0, 0.0))

    # Build thick pillowy beveled ribbon body in local XY -> extruded along Z (-depth_t/2 .. +depth_t/2)
    r_solid = _beveled_extrude(r_loop_2d, depth=depth_t, bevel=4.2, layers=5).translate([0.0, 0.0, -0.5 * depth_t])
    l_solid = _beveled_extrude(l_loop_2d, depth=depth_t, bevel=4.2, layers=5).translate([0.0, 0.0, -0.5 * depth_t])

    # Carve TRUE 3D hollow folded ribbon pockets into the top/bottom edges of each loop (so each loop
    # reads as a REAL curved folded ribbon band ~3.4mm thick wrapping around an open shadow loop pocket!)
    # Local coords here: X = span, Y = loop height, Z = bow thickness!
    # A hollow pocket running along Y (height) through the inner core of each loop creates a real curved
    # front ribbon sheet + curved back ribbon sheet joined around the outer fold!
    pocket_r_x = hw * 0.46
    pocket_z_half = max(2.2, 0.5 * depth_t - 3.6)  # Leaves crisp 3.6 mm thick front & back satin ribbon walls!
    pocket_cuts = []
    for sx in (-1.0, 1.0):
        # Smooth oval hollow cylinder running vertically (local Y) inside each loop, open at top & bottom fold openings!
        # Wait: open it ONLY partially from the front/back top-bottom crease so from 0° side ortho it stays 100% solid green silhouette,
        # while from 3/4, edge-on, top, and steel macro you see real open folded ribbon loops!
        pk = mf.Manifold.cylinder(loop_h * 1.15, 1.0, 1.0, circular_segments=24, center=True)
        pk = pk.scale([pocket_r_x * 0.62, pocket_z_half, 1.0]).rotate([90.0, 0.0, 0.0])
        # Wait: after Rx(90), local Z -> -Y (vertical in local XY!), so cylinder axis aligns with local Y (loop height)!
        pk = pk.translate([sx * (hw * 0.54), 0.0, 0.0])
        # Clip inner top & bottom wall slightly so outer rounded bow rim stays thick & watertight!
        pocket_cuts.append(pk)

    # Also sculpt soft front/back dish concavities + pinched fabric pleats radiating from center knot!
    loops_raw = batch_diff(batch_union([r_solid, l_solid]), pocket_cuts)

    # Lush rounded pillow center knot wrapping cleanly over pinched waist
    knot_2d = Polygon([(-5.6, -hh * 0.36), (5.6, -hh * 0.36), (5.6, hh * 0.36), (-5.6, hh * 0.36)]).buffer(3.2)
    knot_3d = _beveled_extrude(knot_2d, depth=depth_t + 4.4, bevel=3.2, layers=5).translate([0.0, 0.0, -0.5 * (depth_t + 4.4)])

    parts = [loops_raw, knot_3d]

    if with_tails and tail_len > 4.0:
        # Sweeping gently S-curved swallowtail ribbon tails draping downward!
        tw = max(7.5, span_w * 0.21)
        tail_r = Polygon([
            (1.2, -2.0),
            (tw * 0.88, -2.0),
            (tw * 1.18 + tail_len * 0.22, -tail_len * 0.55),
            (tw * 1.48 + tail_len * 0.30, -tail_len),
            (tw * 0.82 + tail_len * 0.22, -tail_len + 7.5),  # Crisp swallowtail V-notch!
            (tw * 0.18 + tail_len * 0.14, -tail_len),
            (tw * 0.14 + tail_len * 0.10, -tail_len * 0.52),
        ]).buffer(0.9)
        tail_l = sh_scale(tail_r, xfact=-1.0, yfact=1.0, origin=(0.0, 0.0))
        t_d = depth_t * 0.44
        parts.append(_beveled_extrude(tail_r, depth=t_d, bevel=1.4, layers=3).translate([0.0, 0.0, -0.5 * t_d]))
        parts.append(_beveled_extrude(tail_l, depth=t_d, bevel=1.4, layers=3).translate([0.0, 0.0, -0.5 * t_d]))

    bow = batch_union(parts)
    # Orient local XY bow into world XZ (thickness along ±Y)!
    bow = bow.rotate([90.0, 0.0, 0.0])

    # Deep graceful pinched satin gather creases fanning outward from center knot on BOTH ±Y faces!
    creases = []
    c_len = hw * 0.64
    for sx in (-1.0, 1.0):
        for ang_f in (-14.0, 0.0, +14.0):
            r_c = 1.75 if ang_f == 0.0 else 1.25
            cr = mf.Manifold.cylinder(c_len, r_c, 0.45, circular_segments=14)
            cr = cr.rotate([0.0, 90.0 if sx > 0 else -90.0, 0.0]).rotate([0.0, ang_f * sx, 0.0])
            for sy in (-1.0, 1.0):
                creases.append(cr.translate([sx * 4.8, sy * (0.5 * depth_t - 0.15), 0.0]))
    bow = batch_diff(bow, creases)

    # Crisp raised polka-dot reliefs on both outer bow loop faces!
    if polka_dots:
        dots = []
        dot_u = mf.Manifold.sphere(2.35, circular_segments=14).scale([1.0, 0.48, 1.0])
        for dx, dz in (
            (-hw * 0.62, +hh * 0.36), (-hw * 0.72, -hh * 0.34), (-hw * 0.42, 0.02),
            (+hw * 0.62, +hh * 0.36), (+hw * 0.72, -hh * 0.34), (+hw * 0.42, 0.02),
        ):
            for sy in (-1.0, 1.0):
                dots.append(dot_u.translate([dx, sy * (0.5 * depth_t - 0.55), dz]))
        bow = batch_union([bow] + dots)

    return bow


def build_four_mint_bows(cfg: MegaphoneConfig) -> List[mf.Manifold]:
    """
    Build all 4 canon mint-teal white-polka-dot ribbon bows matching HoYoverse's 5-view ortho
    and `02_Sunna_Megaphone_AI_Ortho_Side_v6_blueprint.jpg`:
      - `bow_top_front`: Large celebratory bow perched over upper-front horn/box neck collar
      - `bow_mid_front`: Medium bow strapped at front-lower chassis shoulder (`-Y` & `+Y` paired look)
      - `bow_top_rear`:  Medium-large bow perched at upper-rear chassis corner
      - `bow_bot_rear`:  Compact bow tucked neatly at lower-rear chassis corner above grip heel
    """
    s = cfg.bow_scale
    d = cfg.bow_depth_y
    hy = cfg.box_half_y

    if cfg.r05_plush_ribbon_lock:
        # R05 FULL-HEIGHT 3D HOLLOW-LOOP SATIN BOWS — millimeter-locked to R04_diff_sil.jpg!
        # 1. Top-front celebratory bow: plump full crest (`Z_top ~ 209 mm`) filling BOTH upper-front red ears!
        b1 = _build_plush_hollow_ribbon_bow(64.0 * s, 37.0 * s, 17.5, 28.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b1 = b1.rotate([0.0, +4.0, 0.0]).translate([-14.0, -(hy - 13.0), 190.0])
        b1_back = _build_plush_hollow_ribbon_bow(58.0 * s, 34.0 * s, 16.5, 25.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b1_back = b1_back.rotate([0.0, +4.0, 0.0]).translate([-14.0, +(hy - 13.0), 189.0])
        b1_stem = mf.Manifold.cylinder(22.0, 9.0, 9.0, circular_segments=20).translate([-10.0, -(hy - 16.0), 169.0]) + mf.Manifold.cylinder(22.0, 9.0, 9.0, circular_segments=20).translate([-10.0, +(hy - 16.0), 169.0])

        # 2. Mid-front seam bow w/ long sweeping swallowtail ribbons draping cleanly to Z ~ 64 mm (fills front-bottom red corner!)
        b2 = _build_plush_hollow_ribbon_bow(40.0 * s, 25.0 * s, 14.5, 56.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b2 = b2.rotate([0.0, +6.0, 0.0]).translate([-7.0, -(hy - 5.0), 129.0])
        b2_back = _build_plush_hollow_ribbon_bow(38.0 * s, 23.0 * s, 14.0, 52.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b2_back = b2_back.rotate([0.0, +6.0, 0.0]).translate([-7.0, +(hy - 5.0), 129.0])

        # 3. Top-rear bow: full twin-ear height (`Ry(+12°)` lifts left ear to Z=209 & swoops right ear to X=134, Z=195!)
        b3 = _build_plush_hollow_ribbon_bow(64.0 * s, 36.0 * s, 16.5, 23.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b3 = b3.rotate([0.0, +12.0, 0.0]).translate([103.0, +(hy - 14.0), 191.0])
        b3_front = _build_plush_hollow_ribbon_bow(62.0 * s, 35.0 * s, 16.5, 22.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b3_front = b3_front.rotate([0.0, +12.0, 0.0]).translate([103.0, -(hy - 14.0), 190.0])
        b3_stem = mf.Manifold.cylinder(22.0, 9.0, 9.0, circular_segments=20).translate([95.0, -(hy - 16.0), 169.0]) + mf.Manifold.cylinder(22.0, 9.0, 9.0, circular_segments=20).translate([95.0, +(hy - 16.0), 169.0])

        # 4. Crisp lower-rear butterfly bow filling lower-rear lobe w/ open air directly under rear fluted barrel!
        b4 = _build_plush_hollow_ribbon_bow(46.0 * s, 27.0 * s, 15.0, 17.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b4 = b4.rotate([0.0, -16.0, 0.0]).translate([112.0, -(hy - 9.0), 80.0])
        b4_back = _build_plush_hollow_ribbon_bow(44.0 * s, 26.0 * s, 14.5, 16.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b4_back = b4_back.rotate([0.0, -16.0, 0.0]).translate([112.0, +(hy - 9.0), 80.0])

        return [batch_union([b1, b1_back, b1_stem]), batch_union([b2, b2_back]), batch_union([b3, b3_front, b3_stem]), batch_union([b4, b4_back])]

    if cfg.r04_precision_lock:
        # R04 mathematically verified Ry-sign & silhouette lock:
        # Remember: Ry(+deg) lifts LEFT (-X) UP & drops RIGHT (+X) DOWN; Ry(-deg) lifts RIGHT (+X) UP!
        # 1. Top-front bow: wider, lower profile tilted Ry(+16°) -> fills left red wedge & kills right blue spike!
        b1 = _build_mint_ribbon_bow(56.0 * s, 26.0 * s, d, 25.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b1 = b1.rotate([0.0, +16.0, 0.0]).translate([-16.0, -(hy - 13.0), 179.0])
        b1_back = _build_mint_ribbon_bow(50.0 * s, 23.0 * s, d, 22.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b1_back = b1_back.rotate([0.0, +14.0, 0.0]).translate([-16.0, +(hy - 13.0), 178.0])
        b1_stem = mf.Manifold.cylinder(18.0, 8.5, 8.5, circular_segments=20).translate([-10.0, -(hy - 16.0), 163.0]) + mf.Manifold.cylinder(18.0, 8.5, 8.5, circular_segments=20).translate([-10.0, +(hy - 16.0), 163.0])

        # 2. Mid-front collar bow: neatly stacked below b1 along the pink/white junction seam
        b2 = _build_mint_ribbon_bow(38.0 * s, 22.0 * s, d * 0.88, 20.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b2 = b2.rotate([0.0, +6.0, 0.0]).translate([-7.0, -(hy - 5.0), 128.0])
        b2_back = _build_mint_ribbon_bow(36.0 * s, 21.0 * s, d * 0.84, 18.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b2_back = b2_back.rotate([0.0, +6.0, 0.0]).translate([-7.0, +(hy - 5.0), 128.0])

        # 3. Top-rear bow: tilted Ry(-22°) -> lifts RIGHT (+X) loop into exact red upper-right ear & kills left blue spike!
        b3 = _build_mint_ribbon_bow(50.0 * s, 24.0 * s, d * 0.90, 21.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b3 = b3.rotate([0.0, -22.0, 0.0]).translate([103.0, +(hy - 14.0), 178.0])
        b3_front = _build_mint_ribbon_bow(48.0 * s, 23.0 * s, d * 0.88, 19.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b3_front = b3_front.rotate([0.0, -22.0, 0.0]).translate([103.0, -(hy - 14.0), 177.0])
        b3_stem = mf.Manifold.cylinder(18.0, 8.5, 8.5, circular_segments=20).translate([96.0, -(hy - 16.0), 162.0]) + mf.Manifold.cylinder(18.0, 8.5, 8.5, circular_segments=20).translate([96.0, +(hy - 16.0), 162.0])

        # 4. Crisp lower-rear butterfly bow tucked cleanly at lower-rear corner with open undercut below rear barrel!
        b4 = _build_mint_ribbon_bow(38.0 * s, 21.0 * s, d * 0.86, 15.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b4 = b4.rotate([0.0, -26.0, 0.0]).translate([106.0, -(hy - 9.0), 77.0])
        b4_back = _build_mint_ribbon_bow(36.0 * s, 20.0 * s, d * 0.82, 14.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b4_back = b4_back.rotate([0.0, -26.0, 0.0]).translate([106.0, +(hy - 9.0), 77.0])

        return [batch_union([b1, b1_back, b1_stem]), batch_union([b2, b2_back]), batch_union([b3, b3_front, b3_stem]), batch_union([b4, b4_back])]

    if cfg.bow_soft_sculpted_r03:
        # R03 exact silhouette-locked bow placement (eliminates Q4 blue left-overshoot & fills top-rear red peak!)
        # 1. Top-front large collar bow (shifted +14mm right & +8mm higher, hidden tiny cylindrical weld pin inside chassis!)
        b1 = _build_mint_ribbon_bow(54.0 * s, 34.0 * s, d, 26.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b1 = b1.rotate([0.0, -14.0, 0.0]).translate([2.0, -(hy - 13.0), 192.0])
        b1_back = _build_mint_ribbon_bow(48.0 * s, 30.0 * s, d, 22.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b1_back = b1_back.rotate([0.0, -10.0, 0.0]).translate([2.0, +(hy - 13.0), 188.0])
        b1_stem = mf.Manifold.cylinder(22.0, 9.0, 9.0, circular_segments=20).translate([2.0, -(hy - 16.0), 170.0]) + mf.Manifold.cylinder(22.0, 9.0, 9.0, circular_segments=20).translate([2.0, +(hy - 16.0), 170.0])

        # 2. Mid-front collar bow (tucked squarely on front-lower neck shoulder!)
        b2 = _build_mint_ribbon_bow(42.0 * s, 25.0 * s, d * 0.90, 22.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b2 = b2.rotate([0.0, 12.0, 0.0]).translate([-2.0, -(hy - 5.0), 124.0])
        b2_back = _build_mint_ribbon_bow(40.0 * s, 23.0 * s, d * 0.85, 20.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b2_back = b2_back.rotate([0.0, 12.0, 0.0]).translate([-2.0, +(hy - 5.0), 124.0])

        # 3. Top-rear corner bow (shifted +16mm right onto exact rear-top corner peak!)
        b3 = _build_mint_ribbon_bow(48.0 * s, 30.0 * s, d * 0.92, 24.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b3 = b3.rotate([0.0, 36.0, 0.0]).translate([106.0, +(hy - 14.0), 186.0])
        b3_front = _build_mint_ribbon_bow(46.0 * s, 28.0 * s, d * 0.90, 22.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b3_front = b3_front.rotate([0.0, 36.0, 0.0]).translate([106.0, -(hy - 14.0), 185.0])
        b3_stem = mf.Manifold.cylinder(22.0, 9.0, 9.0, circular_segments=20).translate([98.0, -(hy - 16.0), 168.0]) + mf.Manifold.cylinder(22.0, 9.0, 9.0, circular_segments=20).translate([98.0, +(hy - 16.0), 168.0])

        # 4. Bottom-rear corner bow (shifted down-right to exact rear-lower corner!)
        b4 = _build_mint_ribbon_bow(40.0 * s, 24.0 * s, d * 0.88, 22.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b4 = b4.rotate([0.0, -28.0, 0.0]).translate([112.0, -(hy - 10.0), 78.0])
        b4_back = _build_mint_ribbon_bow(38.0 * s, 22.0 * s, d * 0.85, 20.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
        b4_back = b4_back.rotate([0.0, -28.0, 0.0]).translate([112.0, +(hy - 10.0), 78.0])

        return [batch_union([b1, b1_back, b1_stem]), batch_union([b2, b2_back]), batch_union([b3, b3_front, b3_stem]), batch_union([b4, b4_back])]

    # 1. Top-front large collar bow (perched cleanly OVER upper-front chassis/horn neck corner, solidly welded!)
    b1 = _build_mint_ribbon_bow(54.0 * s, 32.0 * s, d, 28.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
    b1 = b1.rotate([0.0, -24.0, 0.0]).translate([-12.0, -(hy - 14.0), 184.0])
    b1_back = _build_mint_ribbon_bow(48.0 * s, 28.0 * s, d, 24.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
    b1_back = b1_back.rotate([0.0, -18.0, 0.0]).translate([-12.0, +(hy - 14.0), 182.0])
    # Hidden weld stems linking top bows firmly into white chassis shoulder (`0` dropped islands!)
    b1_stem = mf.Manifold.cube([26.0, 2.0 * (hy - 12.0), 26.0], center=True).translate([-6.0, 0.0, 174.0])

    # 2. Mid-front collar bow (tucked squarely on the front-lower neck shoulder!)
    b2 = _build_mint_ribbon_bow(42.0 * s, 24.0 * s, d * 0.90, 22.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
    b2 = b2.rotate([0.0, 10.0, 0.0]).translate([-4.0, -(hy - 6.0), 124.0])
    b2_back = _build_mint_ribbon_bow(40.0 * s, 22.0 * s, d * 0.85, 20.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
    b2_back = b2_back.rotate([0.0, 10.0, 0.0]).translate([-4.0, +(hy - 6.0), 124.0])

    # 3. Top-rear corner bow (perched cleanly atop rear-top chassis corner, solidly overlapping box!)
    b3 = _build_mint_ribbon_bow(48.0 * s, 28.0 * s, d * 0.92, 24.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
    b3 = b3.rotate([0.0, 28.0, 0.0]).translate([90.0, +(hy - 14.0), 184.0])
    b3_front = _build_mint_ribbon_bow(46.0 * s, 26.0 * s, d * 0.90, 22.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
    b3_front = b3_front.rotate([0.0, 28.0, 0.0]).translate([90.0, -(hy - 14.0), 183.0])
    b3_stem = mf.Manifold.cube([26.0, 2.0 * (hy - 12.0), 24.0], center=True).translate([88.0, 0.0, 172.0])

    # 4. Bottom-rear corner bow (tucked cleanly at rear-lower corner above grip heel, overlapping box!)
    b4 = _build_mint_ribbon_bow(40.0 * s, 23.0 * s, d * 0.88, 22.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
    b4 = b4.rotate([0.0, -22.0, 0.0]).translate([102.0, -(hy - 10.0), 82.0])
    b4_back = _build_mint_ribbon_bow(38.0 * s, 22.0 * s, d * 0.85, 20.0 * s, cfg.bow_polka_dots, cfg.bow_ribbon_tails)
    b4_back = b4_back.rotate([0.0, -22.0, 0.0]).translate([102.0, +(hy - 10.0), 82.0])

    return [batch_union([b1, b1_back, b1_stem]), batch_union([b2, b2_back]), batch_union([b3, b3_front, b3_stem]), batch_union([b4, b4_back])]


# ==============================================================================
# MASTER ASSEMBLED MANIFOLD (FOR AUTOLAB CV DIFFS, QA & DUAL-TIER BLIND JUDGING)
# ==============================================================================

def build_master_assembled(cfg: MegaphoneConfig) -> mf.Manifold:
    """Build single watertight (`0/0/0/1`) unified AutoLab Master `manifold3d.Manifold`."""
    horn_pink, rim_black = build_horn_and_rim(cfg)
    driver_black, lime_ring = build_inner_acoustic_barrel(cfg)
    chassis_white, controls_black, emblems_pink, led_bars_lime = build_white_chassis_and_controls(cfg)
    rear_cyl_black = build_rear_ribbed_cylinder(cfg)
    grip_black, trigger_red = build_pistol_grip_and_trigger(cfg)
    bows = build_four_mint_bows(cfg)

    return batch_union([
        horn_pink,
        rim_black,
        driver_black,
        lime_ring,
        chassis_white,
        controls_black,
        emblems_pink,
        led_bars_lime,
        rear_cyl_black,
        grip_black,
        trigger_red,
        *bows,
    ])
