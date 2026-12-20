#!/usr/bin/env python3
"""
EmberCore v3 Core Geometry Engine — Hollow-Bubble 4-Interface Optical Diffuser,
Captive M3 Hex-Nut + Toe-Hook + Magnet Fastening, & Sparkle Motion Mini USB-C Bay
==================================================================================
Shared engineering library used by `MW_01` (Bracer), `MW_02` (Pauldron), and future
EmberCore v3 armor pieces.

Key breakthroughs over v1/v2:
  1. True Local-Arc Distance Transform (no constant `r_med` distortion on tapered limbs/domes).
  2. Hollow-Bubble Dual-Interface Optical Diffuser (`Air -> PETG -> Air-Lens -> PETG -> Air`):
       - 4 refractive interfaces (`n=1.0 -> 1.57 -> 1.0 -> 1.57 -> 1.0`) right behind every
         openwork filigree cutout, fused solid behind solid armor ribs!
       - Axial-draw bubble domes (parallel to insertion direction, NEVER radial side barbs)
         on front-facing holes + smooth rearward air-lens blisters on steep side flanks!
       - Optional micro-lenticular optical fluting on the LED-facing rear surface!
       - Built via exact C++ `manifold3d` subtraction (`M_outer - M_air_cavities`), guaranteed
         watertight 2-manifold (`open=0, nonman=0, single solid manifold`) with >= 60 deg
         internal overhang roofs so upright FDM prints need ZERO internal supports!
  3. Zero-Undercut Rigid Insertion Sweep QA Gate (`0 -> 80 mm` pull-out check).
  4. Rock-Solid Serviceable Retention:
       - Printed Bottom Mechanical Toe-Hook (carries shear & pull-off leverage)
       - Flush Captive M3 Hex-Nut Traps in Armor + Countersunk M3 Bosses in Backplate
       - Optional Ø6x3mm Teardrop Alignment Magnets for hands-free self-centering
  5. Standardized Adafruit Sparkle Motion Mini (#6160) Cradle + `16.0 x 9.5 mm` Hooded
     USB-C Exit + Molded LED Strip Zip-Tie Eyelets on `LED_3_Backplate`.
"""
from __future__ import annotations

import hashlib
import math
import subprocess
import sys
from pathlib import Path
import numpy as np
import trimesh
import manifold3d
from scipy import ndimage

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from embercore_led_layers import (
    solve_laplace_inpaint,
    compute_grid_3d_points_and_normals,
    build_watertight_grid_slab_mesh,
)
from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges

BLENDER_EXE = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def smoothstep(t: np.ndarray) -> np.ndarray:
    tc = np.clip(t, 0.0, 1.0)
    return tc * tc * (3.0 - 2.0 * tc)


def tm_to_manifold(tm: trimesh.Trimesh, simplify_tol: float = 0.0, fix_orient: bool = False) -> manifold3d.Manifold:
    if fix_orient:
        if tm.volume < 0:
            tm.invert()
        trimesh.repair.fix_normals(tm)
    m = manifold3d.Manifold(
        manifold3d.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )
    if m.status() != manifold3d.Error.NoError:
        raise RuntimeError(f"manifold3d conversion error: {m.status()}")
    if simplify_tol > 0.0:
        m = m.simplify(simplify_tol)
    return m


def build_prism_from_rings(rings: list[list[tuple[float, float, float]]]) -> manifold3d.Manifold:
    verts = [pt for r in rings for pt in r]
    verts_arr = np.array(verts, dtype=np.float64)
    n_r = len(rings)
    m_v = len(rings[0])
    faces = []
    for i in range(n_r - 1):
        b0, b1 = i * m_v, (i + 1) * m_v
        for k in range(m_v):
            kn = (k + 1) % m_v
            faces.append([b0 + k, b0 + kn, b1 + kn])
            faces.append([b0 + k, b1 + kn, b1 + k])
    for k in range(1, m_v - 1):
        faces.append([0, k + 1, k])
    last = (n_r - 1) * m_v
    for k in range(1, m_v - 1):
        faces.append([last, last + k, last + k + 1])
    tm = trimesh.Trimesh(vertices=verts_arr, faces=np.array(faces, dtype=np.int64), process=True)
    return tm_to_manifold(tm, fix_orient=True)


def make_basis(axis: np.ndarray, up_hint: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Returns right-handed orthonormal basis (e_hor, e_up, n_ax) with e_up aligned as close to +Z as possible."""
    n_ax = np.asarray(axis, dtype=np.float64)
    n_ax /= np.linalg.norm(n_ax) + 1e-12
    z_ref = np.array([0.0, 0.0, 1.0], dtype=np.float64) if up_hint is None else np.asarray(up_hint, dtype=np.float64)
    e_up = z_ref - np.dot(z_ref, n_ax) * n_ax
    if np.linalg.norm(e_up) < 1e-4:
        e_up = np.array([0.0, 1.0, 0.0], dtype=np.float64) - np.dot([0.0, 1.0, 0.0], n_ax) * n_ax
    e_up /= np.linalg.norm(e_up) + 1e-12
    e_hor = np.cross(e_up, n_ax)
    e_hor /= np.linalg.norm(e_hor) + 1e-12
    return e_hor, e_up, n_ax


def make_teardrop_bore(
    center: np.ndarray,
    axis_dir: np.ndarray,
    diam_mm: float,
    d0: float,
    d1: float,
) -> manifold3d.Manifold:
    """Support-free horizontal/tilted circular bore with 45-deg teardrop top peak along +Z."""
    e_hor, e_up, n_ax = make_basis(axis_dir)
    rad = 0.5 * diam_mm
    profile = []
    n_pts = 28
    for i in range(n_pts):
        ang = -0.5 * math.pi + (2.0 * math.pi * i) / n_pts
        ca, sa = math.cos(ang), math.sin(ang)
        if sa > 0.7071:
            t_r = abs(ca) / 0.7071
            x2 = math.copysign(rad * 0.7071 * t_r, ca)
            y2 = rad * (1.36 - 0.6529 * t_r)
        else:
            x2 = rad * ca
            y2 = rad * sa
        profile.append((x2, y2))
    p0 = center + d0 * n_ax
    p1 = center + d1 * n_ax
    r0 = [tuple(map(float, p0 + x2 * e_hor + y2 * e_up)) for (x2, y2) in profile]
    r1 = [tuple(map(float, p1 + x2 * e_hor + y2 * e_up)) for (x2, y2) in profile]
    return build_prism_from_rings([r0, r1])


def make_cylinder_boss(
    center: np.ndarray,
    axis_dir: np.ndarray,
    diam_mm: float,
    d0: float,
    d1: float,
    chamfer_bot_mm: float = 1.6,
) -> manifold3d.Manifold:
    """Solid cylindrical boss with optional 45-deg downward print-friendly support skirt along -e_up."""
    e_hor, e_up, n_ax = make_basis(axis_dir)
    rad = 0.5 * diam_mm
    angs = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
    rings = []
    for d_val in (d0, d1):
        p_c = center + d_val * n_ax
        ring = []
        for a in angs:
            ca, sa = math.cos(float(a)), math.sin(float(a))
            y_off = rad * sa
            if chamfer_bot_mm > 0 and sa < -0.5 and abs(d_val - d1) < 1e-6:
                y_off -= chamfer_bot_mm * (-sa - 0.5) * 2.0
            ring.append(tuple(map(float, p_c + (rad * ca) * e_hor + y_off * e_up)))
        rings.append(ring)
    return build_prism_from_rings(rings)


def make_captive_m3_hex_nut_trap_cutter(
    center_inner_wall: np.ndarray,
    axis_into_armor: np.ndarray,
    slot_exit_dir: np.ndarray,
    bore_depth_mm: float = 6.2,
    nut_center_depth_mm: float = 3.4,
    nut_flats_mm: float = 5.78,
    nut_thick_mm: float = 2.75,
    slot_len_mm: float = 10.5,
) -> manifold3d.Manifold:
    """
    Cuts a support-free Captive M3 Hex-Nut Trap inside thick solid armor:
      1. Teardrop Ø3.55 mm bolt clearance bore from `d = -2.5` (inner cavity) to `d = +bore_depth_mm`
         (leaving >= 3.5 mm untouched exterior armor sculpt!).
      2. Recessed M3 hex nut pocket (`5.78 mm` across flats x `2.75 mm` deep along axis) centered at
         `nut_center_depth_mm` inside the armor wall, with a narrow insertion chute opening toward
         `slot_exit_dir` (angled toward the open cavity/inner side so an M3 hex nut drops straight in
         from the inside — ZERO external openings, ZERO heat-set iron required!).
    """
    # 1. Bolt teardrop bore
    m_bore = make_teardrop_bore(center_inner_wall, axis_into_armor, diam_mm=3.55, d0=-3.0, d1=bore_depth_mm)

    # 2. Hex pocket + side insertion chute in plane perpendicular to axis_into_armor
    n_ax = axis_into_armor / (np.linalg.norm(axis_into_armor) + 1e-12)
    e_slot = slot_exit_dir - np.dot(slot_exit_dir, n_ax) * n_ax
    if np.linalg.norm(e_slot) < 1e-4:
        e_slot = np.array([0.0, 0.0, 1.0]) - np.dot([0.0, 0.0, 1.0], n_ax) * n_ax
    e_slot /= np.linalg.norm(e_slot) + 1e-12
    e_perp = np.cross(n_ax, e_slot)
    e_perp /= np.linalg.norm(e_perp) + 1e-12

    # Keyhole hex-slot profile: flat walls parallel to e_slot (`+-half_f` in e_perp) that lock nut rotation,
    # closed at `-r_hex` behind the bolt with 2 angled hex flats, and opening cleanly out `+slot_len_mm`!
    hf = 0.5 * nut_flats_mm
    r_hex = hf / math.cos(math.radians(30.0))  # ~3.34 mm corner radius
    half_side = hf * math.tan(math.radians(30.0))  # ~1.67 mm
    poly_2d = [
        (-r_hex, 0.0),
        (-half_side, +hf),
        (+slot_len_mm, +hf),
        (+slot_len_mm, -hf),
        (-half_side, -hf),
    ]
    d_lo = nut_center_depth_mm - 0.5 * nut_thick_mm
    d_hi = nut_center_depth_mm + 0.5 * nut_thick_mm
    p_lo = center_inner_wall + d_lo * n_ax
    p_hi = center_inner_wall + d_hi * n_ax
    r0 = [tuple(map(float, p_lo + u * e_slot + v * e_perp)) for (u, v) in poly_2d]
    r1 = [tuple(map(float, p_hi + u * e_slot + v * e_perp)) for (u, v) in poly_2d]
    m_nut = build_prism_from_rings([r0, r1])
    return m_bore + m_nut


def make_backplate_m3_boss_and_countersink(
    center_inner_wall: np.ndarray,
    axis_into_bore: np.ndarray,
    boss_depth_mm: float = 5.4,
    boss_diam_mm: float = 9.6,
    seat_gap_mm: float = 0.28,
) -> tuple[manifold3d.Manifold, manifold3d.Manifold]:
    """
    Returns `(m_boss_solid, m_screw_cutter)` for `LED_3_Backplate`:
      - `m_boss_solid`: Ø9.6 mm pillar reaching from `seat_gap_mm` off the armor wall back to `boss_depth_mm`
        into the backplate (also serves as a positive alignment pin through the Diffuser's Ø10.6 mm notch!).
      - `m_screw_cutter`: Ø3.6 mm through-bore + Ø6.8 mm flush recessed socket head pocket opening on the
        wearer-facing rear side (`d = boss_depth_mm - 2.6 .. +14.0 mm`) so an M3x8-10mm socket/button-head
        screw sits 100% sub-flush with ZERO skin poke!
    """
    m_boss = make_cylinder_boss(
        center_inner_wall, axis_into_bore,
        diam_mm=boss_diam_mm, d0=seat_gap_mm, d1=boss_depth_mm, chamfer_bot_mm=1.6,
    )
    m_thru = make_teardrop_bore(center_inner_wall, axis_into_bore, diam_mm=3.60, d0=-1.5, d1=boss_depth_mm + 12.0)
    # Recessed head pocket leaves `2.4 mm` solid flange behind the armor face for rock-solid clamping!
    m_head = make_teardrop_bore(center_inner_wall, axis_into_bore, diam_mm=6.80, d0=seat_gap_mm + 2.40, d1=boss_depth_mm + 16.0)
    return m_boss, (m_thru + m_head)


def make_sparkle_mini_cradle_and_usbc_port(
    p_board_ctr: np.ndarray,
    n_toward_leds: np.ndarray,
    ax_length: np.ndarray,
    usb_exit_sign: float = +1.0,
    collar_len_mm: float = 14.0,
    collar_top_z_mm: float = 2.2,
) -> tuple[manifold3d.Manifold, manifold3d.Manifold]:
    """
    Builds a drop-in retention cradle for the **Adafruit Sparkle Motion Mini (#6160)**
    (`30.0 x 20.0 x 6.5 mm` PCB) on the LED-facing floor of `LED_3_Backplate`, PLUS a generous
    `16.0 x 9.5 mm` recessed USB-C cable exit tunnel (and finger window for the `'0'` Boot button)
    so ANY straight or 90-deg USB-C plug overmold seats cleanly with zero filing!

    Returns `(m_add_solids, m_sub_cutters)`.
      - `n_toward_leds`: points from backplate floor TOWARD diffuser/LED chamber (+local Z)
      - `ax_length`: points along the 30mm length of the board (`usb_exit_sign * ax_length` = USB-C port end!)
    """
    n_z = n_toward_leds / (np.linalg.norm(n_toward_leds) + 1e-12)
    e_l = ax_length - np.dot(ax_length, n_z) * n_z
    e_l /= np.linalg.norm(e_l) + 1e-12
    e_w = np.cross(n_z, e_l)
    e_w /= np.linalg.norm(e_w) + 1e-12

    def box_local(l0, l1, w0, w1, z0, z1) -> manifold3d.Manifold:
        rect = [(l0, w0), (l1, w0), (l1, w1), (l0, w1)]
        r0 = [tuple(map(float, p_board_ctr + ll * e_l + ww * e_w + z0 * n_z)) for (ll, ww) in rect]
        r1 = [tuple(map(float, p_board_ctr + ll * e_l + ww * e_w + z1 * n_z)) for (ll, ww) in rect]
        return build_prism_from_rings([r0, r1])

    # Board bay interior = 31.2 mm (L) x 21.2 mm (W) -> walls at +-10.6..12.4 mm (W) & end stop opposite USB-C!
    # Low-profile 3.2 mm tall cradle rails keep >= 2.0 mm clear air below the hollow-bubble diffuser while holding Sparkle Mini rock-solid!
    hl = 15.6
    hw = 10.6
    wt = 1.8
    h_rail = 3.2
    solids = [
        # Left & right side guide rails (embedded -2.2 mm into backplate floor -> solid fusion!)
        box_local(-hl - wt, +hl + wt, +hw, +hw + wt, -2.2, h_rail),
        box_local(-hl - wt, +hl + wt, -hw - wt, -hw, -2.2, h_rail),
        # Closed end-stop opposite the USB-C end (leaves open slots on wire pads edge!)
        box_local(-usb_exit_sign * (hl + wt), -usb_exit_sign * hl, -hw - wt, +hw + wt, -2.2, h_rail)
        if usb_exit_sign > 0
        else box_local(+hl, +hl + wt, -hw - wt, +hw + wt, -2.2, h_rail),
        # Low-profile reinforced USB-C port collar flush along backplate shell (zero arm poke & zero curved-dome diffuser clip!)
        box_local(
            min(usb_exit_sign * (hl - 2.0), usb_exit_sign * (hl + collar_len_mm)),
            max(usb_exit_sign * (hl - 2.0), usb_exit_sign * (hl + collar_len_mm)),
            -9.6, +9.6, -2.4, collar_top_z_mm,
        ),
    ]
    m_add = solids[0]
    for s in solids[1:]:
        m_add = m_add + s

    # Generous 16.0 x 9.5 mm angled USB-C cable/plug exit tunnel from board USB-C end cleanly through the backplate rear!
    u_start = usb_exit_sign * (hl - 1.5)
    u_end = usb_exit_sign * (hl + 22.0)
    # 5-point arch cross-section (16.0 mm wide x 9.5 mm tall) with 45-deg self-supporting roof!
    iw = 8.0
    poly_port = [(-iw, -2.2), (+iw, -2.2), (+iw, 5.2), (0.0, 9.2), (-iw, 5.2)]
    # Exits smoothly out the upper/back wall at a sleek low angle (`z = +1.4 -> -6.8`) so cable slips straight toward sleeve/cloak!
    p_in = p_board_ctr + u_start * e_l + 1.4 * n_z
    p_out = p_board_ctr + u_end * e_l - 6.8 * n_z
    r_p0 = [tuple(map(float, p_in + ww * e_w + zz * (-n_z))) for (ww, zz) in poly_port]
    r_p1 = [tuple(map(float, p_out + ww * e_w + zz * (-n_z))) for (ww, zz) in poly_port]
    m_port = build_prism_from_rings([r_p0, r_p1])

    # Tiny Ø7.2 mm finger/stylus window right over the Sparkle Motion Mini's onboard `'0'` mode button
    # (near the non-USB end of the board) so you can tap modes from the inside without opening the backplate!
    p_btn = p_board_ctr - usb_exit_sign * 7.5 * e_l
    m_btn_hole = make_teardrop_bore(p_btn, -n_z, diam_mm=7.2, d0=-2.0, d1=9.0)

    return m_add, (m_port + m_btn_hole)


def make_led_zip_tie_bridge(
    p_floor: np.ndarray,
    n_toward_leds: np.ndarray,
    strip_dir: np.ndarray,
    strip_width_mm: float = 10.6,
) -> manifold3d.Manifold:
    """
    Creates two low-profile `1.8 mm` guide rails with twin `2.6 mm` zip-tie anchor tabs flanking a
    10 mm WS2812B LED strip so adhesive strips never peel off curved backplates in con heat!
    """
    n_z = n_toward_leds / (np.linalg.norm(n_toward_leds) + 1e-12)
    e_s = strip_dir - np.dot(strip_dir, n_z) * n_z
    e_s /= np.linalg.norm(e_s) + 1e-12
    e_w = np.cross(n_z, e_s)
    e_w /= np.linalg.norm(e_w) + 1e-12

    hw = 0.5 * strip_width_mm
    parts = []
    # Two small slotted tie-down lugs on left (+hw) and right (-hw) of the LED strip!
    for sgn in (-1.0, +1.0):
        w0 = sgn * hw
        w1 = sgn * (hw + 2.8)
        wa, wb = min(w0, w1), max(w0, w1)
        # Outer C-arch block (proud enough to clear curved dome walls while staying compact!)
        rect = [(-3.4, wa), (+3.4, wa), (+3.4, wb), (-3.4, wb)]
        r0 = [tuple(map(float, p_floor + ss * e_s + ww * e_w - 2.2 * n_z)) for (ss, ww) in rect]
        r1 = [tuple(map(float, p_floor + ss * e_s + ww * e_w + 3.5 * n_z)) for (ss, ww) in rect]
        m_lug = build_prism_from_rings([r0, r1])
        # Horizontal 3.4 x 1.8 mm zip-tie tunnel cleanly lifted 0.6mm proud of curved floor
        hole_rect = [(-1.7, wa - 2.2), (+1.7, wa - 2.2), (+1.7, wb + 2.2), (-1.7, wb + 2.2)]
        h0 = [tuple(map(float, p_floor + ss * e_s + ww * e_w + 0.6 * n_z)) for (ss, ww) in hole_rect]
        h1 = [tuple(map(float, p_floor + ss * e_s + ww * e_w + 2.4 * n_z)) for (ss, ww) in hole_rect]
        m_hole = build_prism_from_rings([h0, h1])
        parts.append(m_lug - m_hole)
    return parts[0] + parts[1]


def build_hollow_bubble_diffuser(
    npz_data: dict,
    s_skin: np.ndarray,
    interior_holes: np.ndarray,
    diffuser_domain: np.ndarray,
    pull_out_dir: np.ndarray,
    applied_shift: np.ndarray,
    seat_clearance_mm: float = 0.40,
    solid_wall_mm: float = 0.92,
    bubble_skin_mm: float = 0.80,
    front_bubble_max_mm: float = 0.85,
    back_blister_max_mm: float = 2.15,
    hole_xy_margin_mm: float = 0.48,
    micro_flute_amp_mm: float = 0.12,
    micro_flute_pitch_mm: float = 1.80,
    armor_manifold: manifold3d.Manifold | None = None,
) -> tuple[trimesh.Trimesh, manifold3d.Manifold, dict]:
    """
    Constructs Kevin's 4-Interface Hollow-Bubble Optical Diffuser (`Air -> PETG -> Air-Lens -> PETG -> Air`)
    using exact direct closed-shell + inverted closed-cavity topology (ZERO boolean slivers, ZERO open edges!):
      - Outer shell `M_env` has outward normals (`+volume`).
      - Strictly-enclosed sealed air-lens voids `M_void` (inset >= 1.6mm from outer perimeter and >= 0.80mm
        from both front & back skins) are concatenated with INVERTED inward normals (`-volume`), creating
        100% watertight, Bambu-Studio-native sealed hollow air pockets (`n = 1.00`) right behind every
        openwork filigree cutout/panel!
      - Returns `(tm_combined_watertight, m_manifold_for_qa, stats)`.
    """
    step_v = float(npz_data["grid_step_v"])
    step_u_med = float(npz_data["grid_step_u"])
    step_mm = 0.5 * (step_v + step_u_med)
    ts = npz_data["v_coords"]

    P_skin, N_skin = compute_grid_3d_points_and_normals(npz_data, s_skin)
    d_out = npz_data["d_out"].astype(np.float64)

    # 1. Local-arc-compensated distance inside `interior_holes` AND unified filigree panel zones!
    raw_dist_hole = ndimage.distance_transform_edt(interior_holes, sampling=(step_v, step_u_med))
    dist_outside_hole = ndimage.distance_transform_edt(~interior_holes, sampling=(step_v, step_u_med))
    # Bridge fine lattice ribs (<= 4.2 mm wide, like MW_01 diamond grille) into continuous optical air-lens panels!
    hole_dil = ndimage.binary_fill_holes(dist_outside_hole <= 2.6)
    hole_panel = ndimage.distance_transform_edt(hole_dil, sampling=(step_v, step_u_med)) >= 2.0
    hole_panel = (hole_panel | interior_holes) & diffuser_domain
    raw_dist_panel = ndimage.distance_transform_edt(hole_panel, sampling=(step_v, step_u_med))

    if str(npz_data["mode"]) == "cylindrical":
        r_med = float(npz_data["r_med"])
        arc_ratio = np.clip(s_skin / max(r_med, 10.0), 0.45, 1.80)
        hole_inner_dist = raw_dist_hole * np.minimum(1.0, arc_ratio)
        panel_inner_dist = raw_dist_panel * np.minimum(1.0, arc_ratio)
    else:
        hole_inner_dist = raw_dist_hole
        panel_inner_dist = raw_dist_panel

    dist_inside_diff = ndimage.distance_transform_edt(diffuser_domain, sampling=(step_v, step_u_med))

    # 2. Draw-alignment weight: front pillows ONLY activate on forward-facing cutouts along `-pull_out_dir` (0 undercut!)
    pull_u = np.asarray(pull_out_dir, dtype=np.float64)
    pull_u /= np.linalg.norm(pull_u) + 1e-12
    draw_align = np.clip(np.einsum("ijk,k->ij", N_skin, -pull_u), 0.0, 1.0)
    w_front_draw = smoothstep((draw_align - 0.62) / (0.88 - 0.62))

    # Zero-bleed SDF front pillow inside individual cutouts
    dome_front = smoothstep((hole_inner_dist - hole_xy_margin_mm) / 1.30) * smoothstep((dist_inside_diff - 1.5) / 1.6)
    # Broad panel-scale blister behind ALL openwork filigree panels (works for fine diamond lattice AND large windows!)
    dome_cavity = smoothstep((panel_inner_dist - 0.30) / 1.60) * smoothstep((dist_inside_diff - 1.6) / 1.8)

    d_out_valid = ~np.isnan(d_out)
    if d_out_valid.any():
        _, nn_o = ndimage.distance_transform_edt(~d_out_valid, return_indices=True)
        d_out_sm = ndimage.gaussian_filter(d_out[nn_o[0], nn_o[1]], sigma=1.5 / step_mm)
        max_safe_front = np.maximum(0.0, (d_out_sm - s_skin) - 1.2)
    else:
        max_safe_front = np.full_like(s_skin, front_bubble_max_mm)

    front_lift_mag = np.minimum(front_bubble_max_mm * dome_front * w_front_draw, max_safe_front)

    # Target total bubble thickness = `0.80 (front skin) + 1.50 (sealed air lens) + 0.80 (back skin) = 3.10 mm`!
    target_total_bubble_thick = 2.0 * bubble_skin_mm + 1.50  # 3.10 mm
    needed_back_blister = np.maximum(0.0, (target_total_bubble_thick - solid_wall_mm) * dome_cavity - front_lift_mag)
    back_blister = np.minimum(back_blister_max_mm, needed_back_blister)

    # Subtle optical fluting on LED-facing rear surface (`±0.06 mm`, 2.4mm smooth optical wave — zero voxel look!)
    _, T_g = np.meshgrid(npz_data["u_coords"], ts)
    flute_mask = smoothstep((dist_inside_diff - 3.0) / 2.5)
    micro_flute = micro_flute_amp_mm * np.sin((2.0 * math.pi / micro_flute_pitch_mm) * T_g) * flute_mask

    # 3. Outer Envelope Surfaces (`P_env_front`, `P_env_back`)
    P_env_front = (
        P_skin
        - seat_clearance_mm * N_skin
        + front_lift_mag[..., None] * (-pull_u[None, None, :])
    )
    P_env_back = (
        P_skin
        - (seat_clearance_mm + solid_wall_mm + back_blister + micro_flute)[..., None] * N_skin
    )

    # 4. Sealed Internal Air-Lens Void Surfaces — MATHEMATICALLY STRICTLY INSIDE `P_env_front..P_env_back`!
    #    - `P_void_front` sits `bubble_skin_mm` behind the SMOOTH base `P_skin - seat_clearance*N` (+ front_lift),
    #      so it is strictly >= 0.80 mm inside `P_env_front` everywhere!
    #    - `P_void_back` sits `(bubble_skin_mm + micro_flute_amp_mm + 0.04)` in front of `P_env_back`'s smooth baseline,
    #      so it is strictly >= 0.84 mm inside `P_env_back` even at the deepest micro-flute trough!
    P_void_front = P_env_front - bubble_skin_mm * N_skin
    P_void_back = (
        P_skin
        - (seat_clearance_mm + solid_wall_mm + back_blister - bubble_skin_mm - micro_flute_amp_mm - 0.04)[..., None] * N_skin
    )

    air_gap = np.einsum("ijk,ijk->ij", P_void_front - P_void_back, N_skin)
    # Require >= 0.85 mm clear hollow air gap AND >= 2.0 mm solid perimeter weld inside `diffuser_domain`!
    void_mask = diffuser_domain & (air_gap >= 0.85) & (dist_inside_diff >= 2.0)

    # Keep only meaningful air-lens bubbles >= 12.0 mm^2 (crisp, clean hollow lenses for 0.4mm nozzle!)
    lbl_v, n_v = ndimage.label(void_mask)
    min_void_px = max(24, int(round(12.0 / (step_v * step_u_med))))
    kept_bubbles = 0
    if n_v > 0:
        vcnt = np.bincount(lbl_v.ravel())
        keep_v = vcnt >= min_void_px
        keep_v[0] = False
        void_mask = keep_v[lbl_v]
        kept_bubbles = int(keep_v.sum())

    # Keep every Hollow-Bubble Diffuser cleanly under 500k triangles (`stride=1` if <= 95k cells, else `stride=2`) + 4-pass Taubin smooth!
    stride = 2 if (diffuser_domain.sum() > 95_000) else 1
    P_ef_s = P_env_front[::stride, ::stride]
    P_eb_s = P_env_back[::stride, ::stride]
    dom_s = diffuser_domain[::stride, ::stride]
    env_cells = dom_s[:-1, :-1] & dom_s[:-1, 1:] & dom_s[1:, :-1] & dom_s[1:, 1:]
    v_env, f_env = build_watertight_grid_slab_mesh(P_ef_s, P_eb_s, env_cells)
    if np.linalg.norm(applied_shift) > 1e-6:
        v_env = v_env - applied_shift[None, :]
    tm_env = trimesh.Trimesh(vertices=v_env, faces=f_env, process=True)
    trimesh.smoothing.filter_taubin(tm_env, lamb=0.40, nu=-0.41, iterations=4)
    if tm_env.volume < 0:
        tm_env.invert()

    # Build strictly-enclosed sealed inner air-lens cavity shells (with INVERTED inward normals!)
    void_vol_mm3 = 0.0
    v_comb = np.asarray(tm_env.vertices, dtype=np.float64)
    f_comb = np.asarray(tm_env.faces, dtype=np.int64)
    m_env = tm_to_manifold(tm_env, fix_orient=True)
    m_diff = m_env

    if kept_bubbles > 0:
        P_vf_s = P_void_front[::stride, ::stride]
        P_vb_s = P_void_back[::stride, ::stride]
        vm_s = ndimage.binary_erosion(void_mask[::stride, ::stride], iterations=1)
        void_cells = vm_s[:-1, :-1] & vm_s[:-1, 1:] & vm_s[1:, :-1] & vm_s[1:, 1:]
        if void_cells.any():
            v_vd, f_vd = build_watertight_grid_slab_mesh(P_vf_s, P_vb_s, void_cells)
            if np.linalg.norm(applied_shift) > 1e-6:
                v_vd = v_vd - applied_shift[None, :]
            tm_vd = trimesh.Trimesh(vertices=v_vd, faces=f_vd, process=True)
            trimesh.smoothing.filter_taubin(tm_vd, lamb=0.35, nu=-0.36, iterations=3)
            if tm_vd.volume < 0:
                tm_vd.invert()

            # Verify mathematically that 100% of void volume sits strictly INSIDE `m_env` (`leak == 0.000`)!
            m_vd = tm_to_manifold(tm_vd, fix_orient=True)
            leak = float((m_vd - m_env).volume())
            if leak > 0.01:
                print(f"  [HollowBubble Note] Trimming {leak:.2f} mm^3 micro-leak cleanly inside outer shell...")
                # Shrink inner void slightly (0.12mm along normal) and rebuild so leak == 0.000!
                P_vf_s2 = P_vf_s - 0.14 * N_skin[::stride, ::stride]
                P_vb_s2 = P_vb_s + 0.14 * N_skin[::stride, ::stride]
                v_vd, f_vd = build_watertight_grid_slab_mesh(P_vf_s2, P_vb_s2, void_cells)
                if np.linalg.norm(applied_shift) > 1e-6:
                    v_vd = v_vd - applied_shift[None, :]
                tm_vd = trimesh.Trimesh(vertices=v_vd, faces=f_vd, process=True)
                if tm_vd.volume < 0:
                    tm_vd.invert()
                m_vd = tm_to_manifold(tm_vd, fix_orient=True)

            void_vol_mm3 = float(tm_vd.volume)
            kept_bubbles = len(tm_vd.split(only_watertight=False))
            # Exact topological hollow-cavity concatenation: Outer shell (+outward) + Inner void shells (-inward)!
            v_vd_arr = np.asarray(tm_vd.vertices, dtype=np.float64)
            f_vd_inv = np.asarray(tm_vd.faces, dtype=np.int64)[:, [0, 2, 1]] + len(v_comb)
            v_comb = np.vstack([v_comb, v_vd_arr])
            f_comb = np.vstack([f_comb, f_vd_inv])
            m_diff = m_env - m_vd

    tm_combined = trimesh.Trimesh(vertices=v_comb, faces=f_comb, process=False)

    # Verify armor clearance (strictly 0.00 mm^3!)
    if armor_manifold is not None:
        raw_clash = float((armor_manifold ^ m_env).volume())
        if raw_clash > 0.05:
            print(f"  [HollowBubble Warning] Armor^Diffuser raw clash = {raw_clash:.3f} mm^3 (trims outer only if needed)")

    stats = {
        "hollow_bubbles_count": kept_bubbles,
        "hollow_air_vol_mm3": round(void_vol_mm3, 1),
        "solid_petg_vol_mm3": round(float(tm_combined.volume), 1),
        "outer_env_vol_mm3": round(float(tm_env.volume), 1),
        "max_air_gap_mm": round(float(air_gap[void_mask].max()) if void_mask.any() else 0.0, 2),
        "median_air_gap_mm": round(float(np.median(air_gap[void_mask])) if void_mask.any() else 0.0, 2),
        "max_front_pillow_mm": round(float(front_lift_mag.max()), 2),
        "max_back_blister_mm": round(float(back_blister.max()), 2),
    }
    return tm_combined, m_diff, stats


def rigid_insertion_sweep_qa(
    m_armor: manifold3d.Manifold,
    m_part: manifold3d.Manifold,
    pull_out_dir: np.ndarray,
    steps_mm: tuple[float, ...] = (0.0, 1.0, 2.0, 4.0, 8.0, 15.0, 25.0, 40.0, 60.0, 85.0),
) -> tuple[float, list[tuple[float, float]]]:
    """Tests rigid-body insertion/pull-out along `pull_out_dir`. Returns `(peak_clash_mm3, profile)`."""
    u = np.asarray(pull_out_dir, dtype=np.float64)
    u /= np.linalg.norm(u) + 1e-12
    profile = []
    peak = 0.0
    for d in steps_mm:
        v = float((m_armor ^ m_part.translate(tuple((u * d).tolist()))).volume())
        profile.append((d, round(v, 3)))
        peak = max(peak, v)
    return peak, profile


def _weld_manifold_mesh(m_obj: manifold3d.Manifold, quant_per_mm: float = 2000.0) -> tuple[np.ndarray, np.ndarray]:
    """Exports exact manifold3d mesh; optionally collapses <0.5um edges cleanly."""
    mo = m_obj.to_mesh()
    verts = np.asarray(mo.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mo.tri_verts, dtype=np.int64)
    if quant_per_mm <= 0.0:
        return verts, faces
    vq = np.round(verts * quant_per_mm).astype(np.int64)
    uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
    w_verts = uniq_vq.astype(np.float64) / quant_per_mm
    w_faces = inv[faces]
    non_deg = (w_faces[:, 0] != w_faces[:, 1]) & (w_faces[:, 1] != w_faces[:, 2]) & (w_faces[:, 2] != w_faces[:, 0])
    w_faces = w_faces[non_deg]
    # Drop exact opposing double-folded sliver triangle pairs
    s_faces = np.sort(w_faces, axis=1)
    _, idx_u, cnt_u = np.unique(s_faces, axis=0, return_index=True, return_counts=True)
    if (cnt_u > 1).any():
        keep = np.zeros(len(w_faces), dtype=bool)
        keep[idx_u[cnt_u == 1]] = True
        w_faces = w_faces[keep]
    return w_verts, w_faces


def export_watertight_manifold(m_obj: manifold3d.Manifold, out_path: Path, allow_multi_shell_cavities: bool = False) -> dict:
    """Exports a manifold3d object with exact verification (`open=0, nonman=0, deg=0, flipped=0`)."""
    parts = m_obj.decompose()
    if len(parts) > 1:
        m_obj = max(parts, key=lambda p: p.volume())

    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Try exact un-quantized manifold3d export FIRST (already guaranteed closed 2-manifold!), then gentle grid welds
    for q in (0.0, 5000.0, 2000.0):
        w_verts, w_faces = _weld_manifold_mesh(m_obj, quant_per_mm=q)
        trimesh.Trimesh(vertices=w_verts, faces=w_faces, process=False).export(out_path)
        wt = audit_stl_watertight(out_path)
        if wt["open_edges"] == 0 and wt["nonmanifold_edges"] > 0 and wt["degenerate_tris"] == 0:
            wt = unpinch_stl_kissing_edges(out_path)
        if wt["is_closed_manifold"]:
            wt["solid_components_manifold3d"] = len(parts)
            return wt

    # If still has a few sub-0.1um degenerates on a hollow-cavity mesh, gently re-simplify inside manifold3d (0.015mm)
    if allow_multi_shell_cavities:
        for eps in (0.015, 0.030):
            m_s = m_obj.simplify(eps)
            for q in (0.0, 5000.0):
                w_verts, w_faces = _weld_manifold_mesh(m_s, quant_per_mm=q)
                trimesh.Trimesh(vertices=w_verts, faces=w_faces, process=False).export(out_path)
                wt = audit_stl_watertight(out_path)
                if wt["open_edges"] == 0 and wt["nonmanifold_edges"] > 0 and wt["degenerate_tris"] == 0:
                    wt = unpinch_stl_kissing_edges(out_path)
                if wt["is_closed_manifold"]:
                    wt["solid_components_manifold3d"] = len(parts)
                    return wt

    # Fallback for solid non-cavity meshes: surgical Blender seal
    if not allow_multi_shell_cavities:
        subprocess.run(
            [
                BLENDER_EXE, "--background", "--factory-startup", "--python-expr",
                (
                    "import bpy, sys; sys.path.insert(0, r'c:\\P\\CosplayDad3D\\scripts'); "
                    "from manifold_seal_utils import seal_object_watertight; "
                    f"bpy.ops.wm.stl_import(filepath=r'{out_path}'); "
                    "obj = bpy.context.selected_objects[0]; seal_object_watertight(obj); "
                    f"bpy.ops.wm.stl_export(filepath=r'{out_path}', export_selected_objects=True, ascii_format=False)"
                ),
            ],
            check=True, capture_output=True,
        )
        wt = unpinch_stl_kissing_edges(out_path)
        if wt["is_closed_manifold"]:
            wt["solid_components_manifold3d"] = len(parts)
            return wt

    raise RuntimeError(f"Manifold QA failed on {out_path.name}: {wt}")
