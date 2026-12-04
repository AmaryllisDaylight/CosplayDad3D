#!/usr/bin/env python3
"""
Sculptural Multi-Tier 3D Emblem Builders for Blender 5.2 (`render_all_6_theme_sheets.py`).
Builds crisp, beveled, multi-color 3D geometry (`c1_list, c2_list, c3_list, c4_list`)
for all 24 themed medallions across Sheets 1–6!
"""

from __future__ import annotations
import math


def add_disc(extrude_poly_fn, lst, nm: str, cx: float, cy: float, r: float, z0: float, z1: float, bev: float = 0.22, n: int = 40, sx: float = 1.0, sy: float = 1.0, rot_deg: float = 0.0):
    ar = math.radians(rot_deg)
    ca, sa = math.cos(ar), math.sin(ar)
    pts = []
    for k in range(n):
        a = 2.0 * math.pi * k / n
        x0, y0 = sx * r * math.cos(a), sy * r * math.sin(a)
        pts.append((cx + x0 * ca - y0 * sa, cy + x0 * sa + y0 * ca))
    lst.append(extrude_poly_fn(nm, pts, z0, z1, bevel_top=bev))


def add_ring(extrude_ring_fn, lst, nm: str, cx: float, cy: float, ro: float, ri: float, z0: float, z1: float, ch: float = 0.25, n: int = 56, sx: float = 1.0, sy: float = 1.0, rot_deg: float = 0.0):
    ar = math.radians(rot_deg)
    ca, sa = math.cos(ar), math.sin(ar)
    po, pi = [], []
    for k in range(n):
        a = 2.0 * math.pi * k / n
        xo, yo = sx * ro * math.cos(a), sy * ro * math.sin(a)
        xi, yi = sx * ri * math.cos(a), sy * ri * math.sin(a)
        po.append((cx + xo * ca - yo * sa, cy + xo * sa + yo * ca))
        pi.append((cx + xi * ca - yi * sa, cy + xi * sa + yi * ca))
    lst.append(extrude_ring_fn(nm, po, pi, z0, z1, top_chamfer=ch))


def add_box(extrude_poly_fn, round_fn, resample_fn, lst, nm: str, cx: float, cy: float, w: float, h: float, z0: float, z1: float, rc: float = 0.8, bev: float = 0.20, rot_deg: float = 0.0):
    hw, hh = 0.5 * w, 0.5 * h
    raw = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    pts = resample_fn(round_fn(raw, min(rc, 0.4 * min(w, h)), 4), 28) if rc > 0.1 else raw
    ar = math.radians(rot_deg)
    ca, sa = math.cos(ar), math.sin(ar)
    pts_t = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for (x, y) in pts]
    lst.append(extrude_poly_fn(nm, pts_t, z0, z1, bevel_top=bev))


def add_capsule(extrude_poly_fn, lst, nm: str, x0: float, y0: float, x1: float, y1: float, rad: float, z0: float, z1: float, bev: float = 0.20):
    dx, dy = x1 - x0, y1 - y0
    ang0 = math.atan2(dy, dx)
    pts = []
    for k in range(13):
        a = ang0 - 0.5 * math.pi + math.pi * (k / 12.0)
        pts.append((x1 + rad * math.cos(a), y1 + rad * math.sin(a)))
    for k in range(13):
        a = ang0 + 0.5 * math.pi + math.pi * (k / 12.0)
        pts.append((x0 + rad * math.cos(a), y0 + rad * math.sin(a)))
    lst.append(extrude_poly_fn(nm, pts, z0, z1, bevel_top=bev))


def add_star5(extrude_poly_fn, lst, nm: str, cx: float, cy: float, ro: float, ri: float, z0: float, z1: float, bev: float = 0.18):
    pts = []
    for i in range(10):
        r = ro if (i % 2 == 0) else ri
        a = math.radians(90.0 + i * 36.0)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    lst.append(extrude_poly_fn(nm, pts, z0, z1, bevel_top=bev))


def add_circular_seal_frame(extrude_poly_fn, extrude_ring_fn, c1, c2, c3, tag: str, cx: float, cy: float, r_seal: float, z_arena: float, side_decor: str = "stars"):
    """Builds the circular crimson/gold championship seal band (`PARTICIPATION`, `SALES MVP`, `BAKING CHAMP`)."""
    r_in = r_seal * 0.67
    # Dark inner recessed sunburst floor (`c1`)
    add_disc(extrude_poly_fn, c1, f"SealCenter_{tag}", cx, cy, r_in + 0.4, z_arena, 4.55, bev=0.1, n=64)
    for k in range(12):
        ang = k * 30.0
        ar = math.radians(ang)
        pts_ray = [
            (cx, cy),
            (cx + (r_in - 1.0) * math.cos(ar - 0.08), cy + (r_in - 1.0) * math.sin(ar - 0.08)),
            (cx + (r_in - 1.0) * math.cos(ar + 0.08), cy + (r_in - 1.0) * math.sin(ar + 0.08)),
        ]
        c1.append(extrude_poly_fn(f"SunRay_{tag}_{k}", pts_ray, 4.45, 4.82, bevel_top=0.05))
    # Crimson annular seal band (`c3`) + outer & inner gold rings (`c2`)
    add_ring(extrude_ring_fn, c3, f"SealBand_{tag}", cx, cy, r_seal - 1.6, r_in + 1.6, z_arena, 6.12, ch=0.15, n=72)
    add_ring(extrude_ring_fn, c2, f"SealOutRim_{tag}", cx, cy, r_seal + 0.6, r_seal - 1.8, z_arena, 6.50, ch=0.28, n=72)
    add_ring(extrude_ring_fn, c2, f"SealInRim_{tag}", cx, cy, r_in + 1.8, r_in - 0.4, z_arena, 6.45, ch=0.26, n=72)

    rm = 0.5 * (r_seal + r_in)
    if side_decor == "stars":
        for sx in (-1.0, 1.0):
            add_star5(extrude_poly_fn, c2, f"SealSt_{tag}_{sx}", cx + sx * rm, cy - 2.5, 3.6, 1.5, 5.95, 6.60, bev=0.15)
    elif side_decor == "diamonds":
        for sx in (-1.0, 1.0):
            gx, gy = cx + sx * rm, cy - 2.5
            pts_d = [(gx, gy + 3.2), (gx - 3.4, gy + 0.8), (gx, gy - 3.4), (gx + 3.4, gy + 0.8)]
            c2.append(extrude_poly_fn(f"SealDia_{tag}_{sx}", pts_d, 5.95, 6.60, bevel_top=0.22))
    elif side_decor == "wheat":
        # Flanking curved golden wheat sheaves outside & inside the seal (`BAKING CHAMP`)!
        for sx in (-1.0, 1.0):
            for deg in range(-32, 36, 9):
                ar = math.radians((0.0 if sx > 0 else 180.0) + sx * deg)
                wx = cx + (r_seal + 5.8) * math.cos(ar)
                wy = cy + (r_seal + 5.8) * math.sin(ar)
                add_disc(extrude_poly_fn, c2, f"Wh_{tag}_{sx}_{deg}", wx, wy, 2.2, 4.80, 6.35, bev=0.22, n=16, sx=1.85, sy=0.72, rot_deg=sx * deg + 55.0)
            for deg in range(-22, 16, 9):
                ar = math.radians((0.0 if sx > 0 else 180.0) + sx * deg)
                wx = cx + rm * math.cos(ar)
                wy = cy + rm * math.sin(ar)
                add_disc(extrude_poly_fn, c2, f"WhIn_{tag}_{sx}_{deg}", wx, wy, 1.6, 5.95, 6.55, bev=0.15, n=14, sx=1.7, sy=0.68, rot_deg=sx * deg + 55.0)


def build_emblem_geometry(
    emblem: str,
    tag: str,
    cx: float,
    cy: float,
    scale_u: float,
    z_arena: float,
    helpers: dict,
):
    """Returns `(c1_objs, c2_objs, c3_objs, c4_objs)` for any of the 24 themed emblems."""
    extrude_poly = helpers["extrude_poly"]
    extrude_ring = helpers["extrude_ring"]
    round_poly = helpers["round_poly"]
    resample_poly = helpers["resample_poly"]
    shield_poly = helpers["shield_poly"]
    make_domed_baseball = helpers["make_domed_baseball"]
    make_faceted_star = helpers["make_faceted_star"]
    apply_bool = helpers["apply_bool"]
    join_zero = helpers["join_zero"]

    c1, c2, c3, c4 = [], [], [], []
    u = scale_u  # ~1.0 at standard size

    if emblem == "Coffee & Calendar":
        # Calendar behind right (`c1` shadow + `c2` gold frame & grid squares)
        cal_x, cal_y = cx + 12.0 * u, cy - 1.0 * u
        add_box(extrude_poly, round_poly, resample_poly, c1, f"CalSh_{tag}", cal_x, cal_y, 17.5 * u, 16.5 * u, z_arena, 5.30, rc=2.2 * u, bev=0.25)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"CalTop_{tag}", cal_x, cal_y + 5.2 * u, 16.0 * u, 4.2 * u, 5.15, 6.25, rc=1.4 * u, bev=0.22)
        po = resample_poly(round_poly([(cal_x - 8 * u, cal_y - 7.5 * u), (cal_x + 8 * u, cal_y - 7.5 * u), (cal_x + 8 * u, cal_y + 7.2 * u), (cal_x - 8 * u, cal_y + 7.2 * u)], 1.8 * u, 4), 40)
        pi = resample_poly(round_poly([(cal_x - 6.2 * u, cal_y - 5.8 * u), (cal_x + 6.2 * u, cal_y - 5.8 * u), (cal_x + 6.2 * u, cal_y + 3.4 * u), (cal_x - 6.2 * u, cal_y + 3.4 * u)], 1.0 * u, 4), 40)
        c2.append(extrude_ring(f"CalRim_{tag}", po, pi, 5.15, 6.20, top_chamfer=0.22))
        for rx in (-3.8, 3.8):
            add_box(extrude_poly, round_poly, resample_poly, c2, f"CalRing_{tag}_{rx}", cal_x + rx * u, cal_y + 7.8 * u, 2.2 * u, 4.2 * u, 5.20, 6.50, rc=0.8 * u, bev=0.20)
        for gx in (-3.6, 0.0, 3.6):
            for gy in (-3.6, -0.2):
                add_box(extrude_poly, round_poly, resample_poly, c2, f"CalCell_{tag}_{gx}_{gy}", cal_x + gx * u, cal_y + gy * u, 2.3 * u, 2.1 * u, 5.15, 6.10, rc=0.3 * u, bev=0.15)

        # Steaming Coffee Cup & Saucer in front left (`c1` shadow + `c2` sculpted cup)
        mx, my = cx - 6.0 * u, cy - 1.5 * u
        add_disc(extrude_poly, c1, f"CupSh_{tag}", mx, my - 9.2 * u, 11.5 * u, z_arena, 5.45, bev=0.25, sx=1.25, sy=0.32)
        add_disc(extrude_poly, c2, f"Saucer_{tag}", mx, my - 9.0 * u, 10.6 * u, 5.30, 6.45, bev=0.30, sx=1.22, sy=0.28)
        # Cup body + handle
        cup_pts = resample_poly(round_poly([(mx - 6.2 * u, my - 7.5 * u), (mx + 6.2 * u, my - 7.5 * u), (mx + 8.6 * u, my + 5.2 * u), (mx - 8.6 * u, my + 5.2 * u)], 2.8 * u, 5), 48)
        c1.append(extrude_poly(f"MugBack_{tag}", cup_pts, z_arena, 5.60, bevel_top=0.2))
        c2.append(extrude_poly(f"MugBody_{tag}", cup_pts, 5.45, 6.95, bevel_top=0.45))
        add_ring(extrude_ring, c2, f"MugHandle_{tag}", mx + 8.2 * u, my - 0.8 * u, 4.6 * u, 2.3 * u, 5.40, 6.65, ch=0.28, n=36)
        # 3 S-curved steam wisps above rim
        for kx in (-4.2, 0.0, 4.2):
            sx0 = mx + kx * u
            add_capsule(extrude_poly, c2, f"StmA_{tag}_{kx}", sx0 - 0.8 * u, my + 7.2 * u, sx0 + 1.0 * u, my + 11.2 * u, 1.05 * u, 5.10, 6.35, bev=0.20)
            add_capsule(extrude_poly, c2, f"StmB_{tag}_{kx}", sx0 + 1.0 * u, my + 11.2 * u, sx0 - 0.6 * u, my + 15.0 * u, 0.95 * u, 5.10, 6.35, bev=0.20)

    elif emblem == "Thumbs Up Seal":
        add_circular_seal_frame(extrude_poly, extrude_ring, c1, c2, c3, tag, cx, cy, 27.5 * u, z_arena, side_decor="stars")
        hx, hy = cx - 0.8 * u, cy - 2.0 * u
        add_box(extrude_poly, round_poly, resample_poly, c2, f"Cuff_{tag}", hx - 6.8 * u, hy - 2.0 * u, 4.8 * u, 10.8 * u, 4.80, 6.85, rc=1.3 * u, bev=0.35, rot_deg=6.0)
        add_disc(extrude_poly, c1, f"CuffBtn_{tag}", hx - 6.6 * u, hy - 5.0 * u, 1.0 * u, 6.70, 7.15, bev=0.15, n=16)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"Palm_{tag}", hx - 0.4 * u, hy - 1.8 * u, 8.2 * u, 9.8 * u, 4.80, 7.10, rc=2.5 * u, bev=0.45)
        for fi, fy in enumerate([2.0, -0.5, -3.0, -5.3]):
            fw = (6.8 - fi * 0.38) * u
            add_box(extrude_poly, round_poly, resample_poly, c2, f"Fing_{tag}_{fi}", hx + 4.7 * u, hy + fy * u, fw, 2.4 * u, 4.90, 7.35, rc=1.1 * u, bev=0.35)
        add_capsule(extrude_poly, c2, f"Thumb1_{tag}", hx - 1.8 * u, hy + 2.1 * u, hx + 0.5 * u, hy + 9.8 * u, 2.4 * u, 4.90, 7.35, bev=0.40)

    elif emblem == "Skeptical Mask":
        # Shield frame + two-tone unamused mask (`SOCIALLY ACCEPTABLE`)
        sh_o = shield_poly(cx, cy, 34.0 * u, 40.0 * u, 0.0, 72)
        sh_i = shield_poly(cx, cy, 34.0 * u, 40.0 * u, 2.8 * u, 72)
        c1.append(extrude_poly(f"MaskShFill_{tag}", sh_i, z_arena, 5.40, bevel_top=0.15))
        c2.append(extrude_ring(f"MaskShRim_{tag}", sh_o, sh_i, z_arena, 6.35, top_chamfer=0.30))
        # Face plate (`c2`) minus skeptical eyes, brows & crooked mouth!
        face_p = shield_poly(cx, cy + 0.5 * u, 23.5 * u, 29.5 * u, 0.0, 64)
        face_ob = extrude_poly(f"MaskFace_{tag}", face_p, 5.30, 6.85, bevel_top=0.45)
        cut_list = []
        for sx in (-1.0, 1.0):
            add_disc(extrude_poly, cut_list, f"MEye_{tag}_{sx}", cx + sx * 4.6 * u, cy + 3.2 * u, 2.4 * u, 4.5, 8.0, bev=0.0, n=20, sx=1.35, sy=0.62)
            add_box(extrude_poly, round_poly, resample_poly, cut_list, f"MBrow_{tag}_{sx}", cx + sx * 4.8 * u, cy + 6.8 * u, 6.2 * u, 1.5 * u, 4.5, 8.0, rc=0.5 * u, bev=0.0, rot_deg=sx * (-8.0))
        add_box(extrude_poly, round_poly, resample_poly, cut_list, f"MMouth_{tag}", cx + 0.5 * u, cy - 5.5 * u, 10.5 * u, 1.8 * u, 4.5, 8.0, rc=0.6 * u, bev=0.0, rot_deg=9.0)
        cutter = join_zero(f"MaskCut_{tag}", cut_list)
        apply_bool(face_ob, cutter, "DIFFERENCE")
        c2.append(face_ob)

    elif emblem == "Chores Trio":
        # Left: Folded Sticky Notes/Mail | Center: Woven Laundry Basket | Right: Banded Cash Stack
        add_box(extrude_poly, round_poly, resample_poly, c2, f"Mail1_{tag}", cx - 22.0 * u, cy - 0.5 * u, 9.5 * u, 11.8 * u, 4.60, 6.35, rc=1.0 * u, bev=0.25, rot_deg=14.0)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"Mail2_{tag}", cx - 19.8 * u, cy - 1.2 * u, 8.8 * u, 11.0 * u, 5.00, 6.65, rc=1.0 * u, bev=0.25, rot_deg=6.0)
        # Woven Laundry Basket
        b_raw = [(cx - 9.0 * u, cy - 7.5 * u), (cx + 9.0 * u, cy - 7.5 * u), (cx + 12.0 * u, cy + 3.5 * u), (cx - 12.0 * u, cy + 3.5 * u)]
        basket_ob = extrude_poly(f"Basket_{tag}", resample_poly(round_poly(b_raw, 1.4 * u, 4), 40), 4.60, 6.55, bevel_top=0.25)
        holes = []
        for gx in (-6.4, -3.2, 0.0, 3.2, 6.4):
            for gy in (-4.6, -1.6, 1.2):
                add_box(extrude_poly, round_poly, resample_poly, holes, f"BH_{tag}_{gx}_{gy}", cx + gx * u, cy + gy * u, 2.0 * u, 1.9 * u, 4.0, 7.5, rc=0.2, bev=0.0)
        apply_bool(basket_ob, join_zero(f"BHoles_{tag}", holes), "DIFFERENCE")
        c2.append(basket_ob)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"BasketRim_{tag}", cx, cy + 4.4 * u, 26.0 * u, 2.6 * u, 4.80, 6.80, rc=0.9 * u, bev=0.25)
        # Cash Stack on Right
        add_box(extrude_poly, round_poly, resample_poly, c2, f"Cash_{tag}", cx + 21.5 * u, cy - 1.2 * u, 12.0 * u, 7.5 * u, 4.60, 6.55, rc=1.0 * u, bev=0.25, rot_deg=-22.0)
        add_box(extrude_poly, round_poly, resample_poly, c1, f"CashBand_{tag}", cx + 21.5 * u, cy - 1.2 * u, 3.2 * u, 8.2 * u, 6.20, 6.75, rc=0.4 * u, bev=0.12, rot_deg=-22.0)

    elif emblem == "Trophy & Laurels":
        # Championship Cup (`c2`) + Laurel Wreath Branches (`EMPLOYEE OF THE MONTH`)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"TrBase1_{tag}", cx, cy - 12.2 * u, 13.5 * u, 2.8 * u, 4.80, 6.60, rc=0.8 * u, bev=0.25)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"TrBase2_{tag}", cx, cy - 9.8 * u, 9.5 * u, 2.4 * u, 4.80, 6.45, rc=0.7 * u, bev=0.22)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"TrStem_{tag}", cx, cy - 6.2 * u, 3.6 * u, 6.0 * u, 4.80, 6.45, rc=0.6 * u, bev=0.22)
        cup_raw = [(cx - 5.2 * u, cy - 3.2 * u), (cx + 5.2 * u, cy - 3.2 * u), (cx + 9.2 * u, cy + 9.5 * u), (cx - 9.2 * u, cy + 9.5 * u)]
        c2.append(extrude_poly(f"TrBowl_{tag}", resample_poly(round_poly(cup_raw, 2.4 * u, 5), 48), 4.80, 7.05, bevel_top=0.45))
        add_box(extrude_poly, round_poly, resample_poly, c2, f"TrLip_{tag}", cx, cy + 9.8 * u, 19.8 * u, 2.4 * u, 5.00, 7.15, rc=0.9 * u, bev=0.28)
        for sx in (-1.0, 1.0):
            add_ring(extrude_ring, c2, f"TrHnd_{tag}_{sx}", cx + sx * 9.2 * u, cy + 4.2 * u, 4.4 * u, 2.3 * u, 4.80, 6.50, ch=0.25, n=32)
            for deg in range(-44, 58, 13):
                ar = math.radians((0.0 if sx > 0 else 180.0) + sx * deg)
                lx = cx + 19.2 * u * math.cos(ar)
                ly = cy + 16.5 * u * math.sin(ar)
                add_disc(extrude_poly, c2, f"Laur_{tag}_{sx}_{deg}", lx, ly, 2.1 * u, 4.80, 6.35, bev=0.22, n=16, sx=1.95, sy=0.72, rot_deg=sx * deg + 52.0)

    elif emblem == "Sales Growth Chart":
        add_circular_seal_frame(extrude_poly, extrude_ring, c1, c2, c3, tag, cx, cy, 27.5 * u, z_arena, side_decor="diamonds")
        for i in range(4):
            bh = (5.4 + i * 3.1) * u
            bx = cx + (-6.8 + i * 4.5) * u
            add_box(extrude_poly, round_poly, resample_poly, c2, f"SBar_{tag}_{i}", bx, cy - 8.6 * u + 0.5 * bh, 3.1 * u, bh, 4.80, 6.65, rc=0.5 * u, bev=0.22)
        add_capsule(extrude_poly, c2, f"SAr1_{tag}", cx - 8.0 * u, cy - 0.8 * u, cx - 2.3 * u, cy + 4.8 * u, 1.2 * u, 4.90, 6.80, bev=0.22)
        add_capsule(extrude_poly, c2, f"SAr2_{tag}", cx - 2.3 * u, cy + 4.8 * u, cx + 1.2 * u, cy + 2.0 * u, 1.2 * u, 4.90, 6.80, bev=0.22)
        add_capsule(extrude_poly, c2, f"SAr3_{tag}", cx + 1.2 * u, cy + 2.0 * u, cx + 7.6 * u, cy + 8.8 * u, 1.2 * u, 4.90, 6.80, bev=0.22)
        ah_pts = [(cx + 9.2 * u, cy + 10.4 * u), (cx + 4.0 * u, cy + 9.8 * u), (cx + 8.6 * u, cy + 5.2 * u)]
        c2.append(extrude_poly(f"SArHead_{tag}", ah_pts, 4.90, 6.85, bevel_top=0.20))

    elif emblem == "Safety Hard Hat":
        sh_o = shield_poly(cx, cy - 1.0 * u, 34.0 * u, 40.0 * u, 0.0, 72)
        sh_i = shield_poly(cx, cy - 1.0 * u, 34.0 * u, 40.0 * u, 2.8 * u, 72)
        c1.append(extrude_poly(f"HHShFill_{tag}", sh_i, z_arena, 5.40, bevel_top=0.15))
        c2.append(extrude_ring(f"HHShRim_{tag}", sh_o, sh_i, z_arena, 6.35, top_chamfer=0.30))
        # Construction Hard Hat Dome + Center Ridge + Visor Brim!
        dome_pts = []
        for k in range(25):
            a = math.pi * (k / 24.0)
            dome_pts.append((cx + 13.0 * u * math.cos(a), cy + 1.5 * u + 11.8 * u * math.sin(a)))
        c2.append(extrude_poly(f"HHDome_{tag}", resample_poly(dome_pts, 48), 5.35, 7.15, bevel_top=0.55))
        add_box(extrude_poly, round_poly, resample_poly, c2, f"HHRidge_{tag}", cx, cy + 8.5 * u, 4.0 * u, 11.5 * u, 6.80, 7.65, rc=1.4 * u, bev=0.30)
        add_disc(extrude_poly, c2, f"HHBrim_{tag}", cx - 0.8 * u, cy + 0.8 * u, 15.2 * u, 5.45, 6.95, bev=0.32, n=40, sx=1.05, sy=0.28, rot_deg=-5.0)

    elif emblem == "IT Tools Trio":
        # Left: Crossed Wrench & Screwdriver | Center: Cog Gear w/ Wrench | Right: Magnifying Glass
        lx = cx - 20.5 * u
        add_capsule(extrude_poly, c2, f"ITWr_{tag}", lx - 5.2 * u, cy - 5.2 * u, lx + 5.2 * u, cy + 5.2 * u, 1.3 * u, 4.60, 6.45, bev=0.20)
        add_capsule(extrude_poly, c2, f"ITSc_{tag}", lx - 5.2 * u, cy + 5.2 * u, lx + 5.2 * u, cy - 5.2 * u, 1.3 * u, 4.60, 6.45, bev=0.20)
        add_disc(extrude_poly, c2, f"ITWrH_{tag}", lx - 5.5 * u, cy - 5.5 * u, 2.8 * u, 4.60, 6.50, bev=0.20, n=18)
        # Center 8-tooth Cog Gear
        add_ring(extrude_ring, c2, f"ITGear_{tag}", cx, cy, 7.6 * u, 3.8 * u, 4.60, 6.65, ch=0.28, n=48)
        for g in range(8):
            ang = g * 45.0
            ar = math.radians(ang)
            add_box(extrude_poly, round_poly, resample_poly, c2, f"ITGT_{tag}_{g}", cx + 8.2 * u * math.cos(ar), cy + 8.2 * u * math.sin(ar), 3.4 * u, 3.0 * u, 4.60, 6.60, rc=0.4 * u, bev=0.18, rot_deg=ang)
        # Right Magnifying Glass
        rx = cx + 20.0 * u
        add_ring(extrude_ring, c2, f"ITLoupe_{tag}", rx - 1.5 * u, cy + 1.8 * u, 6.2 * u, 4.0 * u, 4.60, 6.60, ch=0.26, n=40)
        add_disc(extrude_poly, c2, f"ITLens_{tag}", rx - 1.5 * u, cy + 1.8 * u, 4.1 * u, 4.60, 5.75, bev=0.10, n=32)
        add_capsule(extrude_poly, c2, f"ITHnd_{tag}", rx + 2.8 * u, cy - 2.4 * u, rx + 7.8 * u, cy - 6.8 * u, 1.35 * u, 4.60, 6.55, bev=0.20)

    elif emblem == "Atom & DNA":
        ax, ay = cx - 4.5 * u, cy + 0.5 * u
        add_disc(extrude_poly, c2, f"Nucleus_{tag}", ax, ay, 3.8 * u, 4.80, 6.85, bev=0.45, n=28)
        for ang in (0.0, 60.0, 120.0):
            add_ring(extrude_ring, c2, f"Orbit_{tag}_{ang}", ax, ay, 9.2 * u, 7.4 * u, 4.80, 6.45, ch=0.24, n=56, sx=1.95, sy=0.68, rot_deg=ang)
        add_disc(extrude_poly, c2, f"Elec1_{tag}", ax - 13.5 * u, ay + 6.8 * u, 1.8 * u, 4.90, 6.75, bev=0.25, n=18)
        add_disc(extrude_poly, c2, f"Elec2_{tag}", ax + 11.2 * u, ay + 8.5 * u, 1.8 * u, 4.90, 6.75, bev=0.25, n=18)
        # Tilted Double-Helix DNA Strand on Right!
        dx0, dy0 = cx + 17.5 * u, cy - 1.5 * u
        ar_d = math.radians(-26.0)
        cd, sd = math.cos(ar_d), math.sin(ar_d)
        for k in range(-4, 5):
            yy = k * 3.1 * u
            xx = 4.2 * u * math.sin(k * 0.85)
            p1 = (dx0 + xx * cd - yy * sd, dy0 + xx * sd + yy * cd)
            p2 = (dx0 - xx * cd - yy * sd, dy0 - xx * sd + yy * cd)
            add_capsule(extrude_poly, c2, f"DNARung_{tag}_{k}", p1[0], p1[1], p2[0], p2[1], 0.85 * u, 4.80, 6.25, bev=0.15)
            add_disc(extrude_poly, c2, f"DNAN1_{tag}_{k}", p1[0], p1[1], 1.55 * u, 4.90, 6.55, bev=0.22, n=16)
            add_disc(extrude_poly, c2, f"DNAN2_{tag}_{k}", p2[0], p2[1], 1.55 * u, 4.90, 6.55, bev=0.22, n=16)

    elif emblem == "Chef Hat & Rolling Pin":
        add_circular_seal_frame(extrude_poly, extrude_ring, c1, c2, c3, tag, cx, cy, 27.5 * u, z_arena, side_decor="wheat")
        add_disc(extrude_poly, c4, f"ChefMid_{tag}", cx, cy + 5.8 * u, 5.4 * u, 4.90, 7.15, bev=0.50, n=32)
        for sx in (-1.0, 1.0):
            add_disc(extrude_poly, c4, f"ChefSide_{tag}_{sx}", cx + sx * 5.2 * u, cy + 4.4 * u, 4.4 * u, 4.90, 6.95, bev=0.45, n=28)
        add_box(extrude_poly, round_poly, resample_poly, c4, f"ChefBand_{tag}", cx, cy - 0.4 * u, 11.2 * u, 4.4 * u, 4.90, 6.85, rc=1.0 * u, bev=0.28)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"PinBody_{tag}", cx, cy - 6.4 * u, 16.0 * u, 3.4 * u, 4.90, 6.80, rc=1.2 * u, bev=0.32)
        add_capsule(extrude_poly, c2, f"PinHandles_{tag}", cx - 11.8 * u, cy - 6.4 * u, cx + 11.8 * u, cy - 6.4 * u, 1.1 * u, 4.90, 6.45, bev=0.20)

    elif emblem == "Robotic Arm & Gears":
        # Articulated Industrial Robot Arm + Twin Meshing Gears (`ROBOTICS TEAM`)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"RobBase_{tag}", cx - 9.5 * u, cy - 11.2 * u, 16.5 * u, 4.4 * u, 4.60, 6.65, rc=1.2 * u, bev=0.28)
        j0 = (cx - 9.5 * u, cy - 7.8 * u)
        j1 = (cx - 15.5 * u, cy + 3.2 * u)
        j2 = (cx + 1.5 * u, cy + 10.8 * u)
        j3 = (cx + 12.0 * u, cy + 4.8 * u)
        add_capsule(extrude_poly, c2, f"RobLimb1_{tag}", j0[0], j0[1], j1[0], j1[1], 3.2 * u, 4.60, 6.65, bev=0.32)
        add_capsule(extrude_poly, c2, f"RobLimb2_{tag}", j1[0], j1[1], j2[0], j2[1], 2.9 * u, 4.60, 6.65, bev=0.32)
        add_capsule(extrude_poly, c2, f"RobLimb3_{tag}", j2[0], j2[1], j3[0], j3[1], 2.4 * u, 4.60, 6.65, bev=0.28)
        for ji, jp in enumerate([j0, j1, j2, j3]):
            add_disc(extrude_poly, c2, f"RobJt_{tag}_{ji}", jp[0], jp[1], 3.8 * u, 4.80, 7.05, bev=0.30, n=24)
            add_disc(extrude_poly, c1, f"RobPin_{tag}_{ji}", jp[0], jp[1], 1.4 * u, 6.80, 7.25, bev=0.15, n=16)
        # Open Gripper Claw!
        add_capsule(extrude_poly, c2, f"ClawU_{tag}", j3[0], j3[1], j3[0] + 6.8 * u, j3[1] + 2.8 * u, 1.25 * u, 4.60, 6.65, bev=0.20)
        add_capsule(extrude_poly, c2, f"ClawL_{tag}", j3[0], j3[1], j3[0] + 6.2 * u, j3[1] - 3.6 * u, 1.25 * u, 4.60, 6.65, bev=0.20)
        # Meshing Cog Gear on Bottom Right
        gx, gy = cx + 8.5 * u, cy - 6.8 * u
        add_ring(extrude_ring, c2, f"RobGear_{tag}", gx, gy, 6.8 * u, 3.0 * u, 4.60, 6.55, ch=0.25, n=40)
        for g in range(8):
            ar = math.radians(g * 45.0)
            add_box(extrude_poly, round_poly, resample_poly, c2, f"RobGT_{tag}_{g}", gx + 7.4 * u * math.cos(ar), gy + 7.4 * u * math.sin(ar), 2.8 * u, 2.5 * u, 4.60, 6.50, rc=0.3 * u, bev=0.16, rot_deg=g * 45.0)

    elif emblem == "Gamer Controls":
        # Solid rounded dark backing plate (`c1`) so D-pad, pixels & buttons pop off the Pixel Matrix!
        add_box(extrude_poly, round_poly, resample_poly, c1, f"GBack_{tag}", cx, cy, 56.0 * u, 19.5 * u, z_arena, 5.35, rc=6.5 * u, bev=0.35)
        add_ring(extrude_ring, c2, f"GBackRim_{tag}", cx, cy, 29.0 * u, 27.2 * u, 5.10, 5.75, ch=0.18, n=48, sx=1.0, sy=0.36)
        dx = cx - 18.5 * u
        add_box(extrude_poly, round_poly, resample_poly, c2, f"DPadH_{tag}", dx, cy, 12.8 * u, 4.4 * u, 5.20, 6.85, rc=0.9 * u, bev=0.25)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"DPadV_{tag}", dx, cy, 4.4 * u, 12.8 * u, 5.20, 6.85, rc=0.9 * u, bev=0.25)
        for px, py in [(-6, 3), (-6, 0), (-6, -3), (-3, 3), (-3, 0), (3, 3), (6, 3), (6, 0), (3, -1), (6, -3), (3, -3), (0, 2), (0, -2)]:
            add_box(extrude_poly, round_poly, resample_poly, c2, f"GPix_{tag}_{px}_{py}", cx + px * 1.15 * u, cy + py * 1.15 * u, 2.0 * u, 2.0 * u, 5.20, 6.55, rc=0.2, bev=0.15)
        bx0 = cx + 18.5 * u
        for ba in (0.0, 90.0, 180.0, 270.0):
            ar = math.radians(ba)
            add_disc(extrude_poly, c3, f"GBtn_{tag}_{ba}", bx0 + 4.8 * u * math.cos(ar), cy + 4.8 * u * math.sin(ar), 2.35 * u, 5.20, 6.90, bev=0.32, n=24)

    elif emblem == "Trumpet & Sticks":
        # Crossed Drumsticks + Detailed 3-Valve Brass Trumpet (`MARCHING BAND`)
        for sa in (25.0, -25.0):
            ar = math.radians(sa)
            add_capsule(extrude_poly, c2, f"Stick_{tag}_{sa}", cx - 21.0 * u * math.cos(ar), cy - 21.0 * u * math.sin(ar), cx + 21.0 * u * math.cos(ar), cy + 21.0 * u * math.sin(ar), 1.15 * u, 4.70, 6.20, bev=0.20)
            add_disc(extrude_poly, c2, f"StTip_{tag}_{sa}", cx - 21.5 * u * math.cos(ar), cy - 21.5 * u * math.sin(ar), 1.85 * u, 4.70, 6.35, bev=0.25, n=16)
        # Brass Trumpet Leadpipe + Tuning Loop + 3 Valves + Flared Bell!
        add_capsule(extrude_poly, c2, f"TrPipe_{tag}", cx - 22.0 * u, cy + 0.8 * u, cx + 14.0 * u, cy + 0.8 * u, 1.45 * u, 5.20, 6.95, bev=0.28)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"TrMP_{tag}", cx - 23.0 * u, cy + 0.8 * u, 3.2 * u, 4.0 * u, 5.20, 7.00, rc=0.8 * u, bev=0.22)
        po = resample_poly(round_poly([(cx - 9.0 * u, cy - 5.2 * u), (cx + 8.0 * u, cy - 5.2 * u), (cx + 8.0 * u, cy + 0.8 * u), (cx - 9.0 * u, cy + 0.8 * u)], 2.2 * u, 4), 40)
        pi = resample_poly(round_poly([(cx - 6.8 * u, cy - 3.2 * u), (cx + 5.8 * u, cy - 3.2 * u), (cx + 5.8 * u, cy - 1.0 * u), (cx - 6.8 * u, cy - 1.0 * u)], 0.8 * u, 4), 40)
        c2.append(extrude_ring(f"TrLoop_{tag}", po, pi, 5.10, 6.70, top_chamfer=0.22))
        for vx in (-3.2, 0.0, 3.2):
            add_box(extrude_poly, round_poly, resample_poly, c2, f"TrValve_{tag}_{vx}", cx + vx * u, cy + 1.2 * u, 2.2 * u, 10.2 * u, 5.25, 7.15, rc=0.6 * u, bev=0.22)
            add_disc(extrude_poly, c2, f"TrBtn_{tag}_{vx}", cx + vx * u, cy + 6.8 * u, 1.45 * u, 5.30, 7.25, bev=0.20, n=16)
        bell_raw = [(cx + 10.0 * u, cy - 0.6 * u), (cx + 22.5 * u, cy - 7.2 * u), (cx + 22.5 * u, cy + 8.8 * u), (cx + 10.0 * u, cy + 2.2 * u)]
        c2.append(extrude_poly(f"TrBell_{tag}", resample_poly(round_poly(bell_raw, 1.2 * u, 4), 36), 5.20, 7.15, bevel_top=0.35))

    elif emblem == "Comedy Tragedy Masks":
        # Distinct Cheerful Smiling Comedy Mask (`sx < 0`) vs Sad Furrowed Tragedy Mask (`sx > 0`)!
        for sx in (-1.0, 1.0):
            mx, my = cx + sx * 9.6 * u, cy + 0.5 * u
            m_pts = shield_poly(mx, my, 17.8 * u, 22.8 * u, 0.0, 56)
            ar = math.radians(sx * (-9.0))
            ca, sa = math.cos(ar), math.sin(ar)
            m_rot = [(mx + (x - mx) * ca - (y - my) * sa, my + (x - mx) * sa + (y - my) * ca) for (x, y) in m_pts]
            mask_ob = extrude_poly(f"TMask_{tag}_{sx}", m_rot, 4.80, 6.95, bevel_top=0.45)
            cuts = []
            for ex in (-1.0, 1.0):
                add_disc(extrude_poly, cuts, f"TEye_{tag}_{sx}_{ex}", mx + ex * 3.5 * u, my + 2.8 * u, 1.85 * u, 4.0, 8.0, bev=0.0, n=18, sx=1.40, sy=0.72, rot_deg=(ex * -10.0 if sx < 0 else ex * 16.0))
                add_box(extrude_poly, round_poly, resample_poly, cuts, f"TBrow_{tag}_{sx}_{ex}", mx + ex * 3.6 * u, my + 5.8 * u, 4.2 * u, 1.15 * u, 4.0, 8.0, rc=0.3, bev=0.0, rot_deg=(ex * -14.0 if sx < 0 else ex * 22.0))
            # Crescent mouth: wide upward grin (`sx < 0`) vs deep downward frown (`sx > 0`)!
            c_mouth = []
            if sx < 0:
                for k in range(15):
                    a = math.radians(200.0 + 140.0 * (k / 14.0))
                    c_mouth.append((mx + 5.2 * u * math.cos(a), my - 1.2 * u + 4.6 * u * math.sin(a)))
                for k in range(15):
                    a = math.radians(340.0 - 140.0 * (k / 14.0))
                    c_mouth.append((mx + 3.8 * u * math.cos(a), my - 0.2 * u + 2.4 * u * math.sin(a)))
            else:
                for k in range(15):
                    a = math.radians(20.0 + 140.0 * (k / 14.0))
                    c_mouth.append((mx + 5.2 * u * math.cos(a), my - 7.8 * u + 4.6 * u * math.sin(a)))
                for k in range(15):
                    a = math.radians(160.0 - 140.0 * (k / 14.0))
                    c_mouth.append((mx + 3.8 * u * math.cos(a), my - 8.8 * u + 2.4 * u * math.sin(a)))
            cuts.append(extrude_poly(f"TMth_{tag}_{sx}", c_mouth, 4.0, 8.0, bevel_top=0.0))
            apply_bool(mask_ob, join_zero(f"TCuts_{tag}_{sx}", cuts), "DIFFERENCE")
            c2.append(mask_ob)
            nx, ny = cx + sx * 23.5 * u, cy - 1.5 * u
            add_disc(extrude_poly, c2, f"NoteHd_{tag}_{sx}", nx, ny - 3.5 * u, 2.3 * u, 4.80, 6.55, bev=0.22, n=18, sx=1.25, sy=0.90, rot_deg=20.0)
            add_box(extrude_poly, round_poly, resample_poly, c2, f"NoteSt_{tag}_{sx}", nx + 1.8 * u, ny + 1.5 * u, 1.3 * u, 9.0 * u, 4.80, 6.55, rc=0.4 * u, bev=0.18)
            add_box(extrude_poly, round_poly, resample_poly, c2, f"NoteFl_{tag}_{sx}", nx + 3.8 * u, ny + 5.0 * u, 4.8 * u, 1.7 * u, 4.80, 6.55, rc=0.4 * u, bev=0.18, rot_deg=-18.0)

    elif emblem == "Music Staff & Notes":
        # Wavy 5-Line Musical Staff + Notes (`FALL MUSICAL`)
        for ly in (-2, -1, 0, 1, 2):
            add_box(extrude_poly, round_poly, resample_poly, c2, f"StaffL_{tag}_{ly}", cx, cy + ly * 2.3 * u, 52.0 * u, 0.95 * u, 4.70, 6.15, rc=0.2, bev=0.12)
        for nx_off, ny_off in [(-18.0, -1.5), (-7.0, 1.5), (5.0, -0.8), (17.0, 1.8)]:
            nx, ny = cx + nx_off * u, cy + ny_off * u
            add_disc(extrude_poly, c2, f"SNote_{tag}_{nx_off}", nx, ny - 2.2 * u, 2.1 * u, 4.80, 6.65, bev=0.22, n=18, sx=1.25, sy=0.88, rot_deg=18.0)
            add_box(extrude_poly, round_poly, resample_poly, c2, f"SNSt_{tag}_{nx_off}", nx + 1.8 * u, ny + 2.0 * u, 1.2 * u, 8.2 * u, 4.80, 6.65, rc=0.3, bev=0.15)

    elif emblem == "Wedding Rings & Florals":
        # Crown Blossoms proudly above BRIDE (`+0.13 * ph`) + Interlocking Wedding Rings centered cleanly in the open gap (`cy = -0.07 * ph`)!
        for fx, fy, sr in [(-12.5, 34.0, 0.85), (0.0, 36.5, 1.12), (12.5, 34.0, 0.85), (-15.0, 0.0, 0.85), (15.0, 0.0, 0.85)]:
            bx, by = cx + fx * u, cy + fy * u
            for pa in range(0, 360, 72):
                ar = math.radians(pa)
                add_disc(extrude_poly, c2, f"Pet_{tag}_{fx}_{fy}_{pa}", bx + 2.5 * sr * u * math.cos(ar), by + 2.5 * sr * u * math.sin(ar), 1.85 * sr * u, 4.80, 6.55, bev=0.25, n=16)
            add_disc(extrude_poly, c2, f"Pist_{tag}_{fx}_{fy}", bx, by, 1.45 * sr * u, 5.20, 6.85, bev=0.25, n=16)
        for sx in (-1.0, 1.0):
            add_ring(extrude_ring, c2, f"WRing_{tag}_{sx}", cx + sx * 4.2 * u, cy, 5.8 * u, 3.9 * u, 4.80, 6.75, ch=0.30, n=48)

    elif emblem == "Floral Stars":
        # 3 Gold Stars + Blush Pink Floral Garland cleanly in the upper crown above BRIDESMAID (`+0.105 * ph`)!
        for sx, sy, sr in [(-12.0, 33.0, 0.82), (0.0, 36.0, 1.12), (12.0, 33.0, 0.82)]:
            add_star5(extrude_poly, c2, f"RStar_{tag}_{sx}", cx + sx * u, cy + sy * u, 4.5 * sr * u, 1.9 * sr * u, 4.80, 6.85, bev=0.25)
        for fx, fy, sr in [(-18.5, 23.5, 0.82), (0.0, 26.0, 1.05), (18.5, 23.5, 0.82)]:
            bx, by = cx + fx * u, cy + fy * u
            for pa in range(0, 360, 72):
                ar = math.radians(pa)
                add_disc(extrude_poly, c3, f"RPet_{tag}_{fx}_{pa}", bx + 2.6 * sr * u * math.cos(ar), by + 2.6 * sr * u * math.sin(ar), 1.95 * sr * u, 4.90, 6.65, bev=0.25, n=16)
            add_disc(extrude_poly, c2, f"RPist_{tag}_{fx}", bx, by, 1.4 * sr * u, 5.30, 6.90, bev=0.22, n=16)

    elif emblem == "Pine Trees & Mountains":
        # Circular Badge Rim + Twin Tan Mountains + 3 Layered Forest-Green Pine Trees (`CAMP COOPER`)!
        r_c = 28.5 * u
        add_disc(extrude_poly, c3, f"CampDisc_{tag}", cx, cy + 2.0 * u, r_c - 1.5 * u, z_arena, 5.05, bev=0.10, n=64)
        add_ring(extrude_ring, c2, f"CampRim_{tag}", cx, cy + 2.0 * u, r_c + 1.2 * u, r_c - 1.6 * u, z_arena, 6.25, ch=0.28, n=64)
        for mx_off, mh in [(-10.5, 19.5), (10.5, 18.5)]:
            m_pts = [(cx + (mx_off - 11.0) * u, cy + 3.0 * u), (cx + (mx_off + 11.0) * u, cy + 3.0 * u), (cx + mx_off * u, cy + mh * u)]
            c2.append(extrude_poly(f"Mtn_{tag}_{mx_off}", m_pts, 4.95, 5.85, bevel_top=0.22))
        for tx_off, tsc in [(-9.5, 0.88), (0.0, 1.18), (9.5, 0.88)]:
            tx = cx + tx_off * u
            for tier in (0, 1, 2):
                ty = cy + (4.0 + tier * 5.0 * tsc) * u
                tw = (6.8 - tier * 1.1) * tsc * u
                th = 7.6 * tsc * u
                t_pts = [(tx - tw, ty), (tx + tw, ty), (tx, ty + th)]
                c1.append(extrude_poly(f"Pine_{tag}_{tx_off}_{tier}", t_pts, 5.10, 6.50 + tier * 0.15, bevel_top=0.22))

    elif emblem == "Guitar & Music Notes":
        # Nested Shield + Flanking Beamed Eighth Notes + Angled Guitar (`ROCKSTAR`)
        sh_o = shield_poly(cx, cy, 70.0 * u, 74.0 * u, 0.0, 84)
        sh_m = shield_poly(cx, cy, 70.0 * u, 74.0 * u, 3.2 * u, 84)
        c1.append(extrude_poly(f"RkShBack_{tag}", shield_poly(cx, cy, 70.0 * u, 74.0 * u, -2.0 * u, 84), z_arena, 5.20, bevel_top=0.25))
        c2.append(extrude_ring(f"RkShRim_{tag}", sh_o, sh_m, 5.00, 6.30, top_chamfer=0.30))
        c3.append(extrude_poly(f"RkShFill_{tag}", sh_m, 4.90, 5.65, bevel_top=0.15))
        for sx in (-1.0, 1.0):
            nx, ny = cx + sx * 42.5 * u, cy + 16.5 * u
            add_disc(extrude_poly, c2, f"RkN1_{tag}_{sx}", nx - 3.2 * u, ny - 4.0 * u, 2.4 * u, 5.20, 6.95, bev=0.22, n=18)
            add_disc(extrude_poly, c2, f"RkN2_{tag}_{sx}", nx + 3.2 * u, ny - 2.8 * u, 2.4 * u, 5.20, 6.95, bev=0.22, n=18)
            add_box(extrude_poly, round_poly, resample_poly, c2, f"RkS1_{tag}_{sx}", nx - 1.6 * u, ny + 1.2 * u, 1.4 * u, 10.0 * u, 5.20, 6.95, rc=0.3, bev=0.15)
            add_box(extrude_poly, round_poly, resample_poly, c2, f"RkS2_{tag}_{sx}", nx + 4.8 * u, ny + 2.4 * u, 1.4 * u, 10.0 * u, 5.20, 6.95, rc=0.3, bev=0.15)
            add_box(extrude_poly, round_poly, resample_poly, c2, f"RkBm_{tag}_{sx}", nx + 1.6 * u, ny + 6.6 * u, 8.0 * u, 2.2 * u, 5.20, 6.95, rc=0.4, bev=0.18, rot_deg=11.0)
        # Angled Guitar tucked below main word (`y = cy - 12.5 * u`)
        add_disc(extrude_poly, c2, f"GtBody1_{tag}", cx - 6.5 * u, cy - 13.5 * u, 5.2 * u, 5.55, 6.55, bev=0.25, n=24)
        add_disc(extrude_poly, c2, f"GtBody2_{tag}", cx - 1.2 * u, cy - 12.0 * u, 3.8 * u, 5.55, 6.55, bev=0.25, n=24)
        add_capsule(extrude_poly, c2, f"GtNeck_{tag}", cx - 1.0 * u, cy - 12.0 * u, cx + 13.5 * u, cy - 7.5 * u, 1.2 * u, 5.55, 6.55, bev=0.20)

    elif emblem == "Baseball":
        # Crossed Bats tucked cleanly BEHIND 3D Domed Stitched Baseball (`ALL-STAR / SLUGGER`)!
        for sx in (-1.0, 1.0):
            ar = math.radians(sx * 34.0)
            add_capsule(extrude_poly, c2, f"Bat_{tag}_{sx}", cx - 35.0 * u * math.sin(ar), cy - 35.0 * u * math.cos(ar), cx + 35.0 * u * math.sin(ar), cy + 35.0 * u * math.cos(ar), 1.9 * u, 4.20, 5.18, bev=0.22)
        dome_ob, stitches_ob = make_domed_baseball(tag, cx, cy, 26.5 * u, z_arena)
        c3.append(dome_ob)
        c2.append(stitches_ob)

    elif emblem in ("Baseball Showcase", "Softball"):
        # Wide-Angled Crossed Bats (`±54°` so barrels & handle knobs show boldly left/right!) + Stitched Ball!
        is_sb = (emblem == "Softball")
        ang_b = 55.0 if is_sb else 52.0
        for sx in (-1.0, 1.0):
            ar = math.radians(sx * ang_b)
            sn, cs = math.sin(ar), math.cos(ar)
            bat_pts_local = [
                (-1.05 * u, -24.5 * u),
                ( 1.05 * u, -24.5 * u),
                ( 2.45 * u,   5.5 * u),
                ( 2.65 * u,  23.0 * u),
                ( 1.50 * u,  25.2 * u),
                (-1.50 * u,  25.2 * u),
                (-2.65 * u,  23.0 * u),
                (-2.45 * u,   5.5 * u),
            ]
            b_pts = [(cx + x * cs + y * sn, cy - x * sn + y * cs) for (x, y) in bat_pts_local]
            c1.append(extrude_poly(f"BatSh_{tag}_{sx}", resample_poly(b_pts, 40), z_arena, 4.95, bevel_top=0.15))
            c2.append(extrude_poly(f"BatBd_{tag}_{sx}", resample_poly(b_pts, 40), 4.75, 5.95, bevel_top=0.28))
            add_disc(extrude_poly, c2, f"BatKnb_{tag}_{sx}", cx - 25.2 * u * sn, cy - 25.2 * u * cs, 2.35 * u, 4.80, 6.10, bev=0.22, n=20)
        r_b = 15.6 * u
        c1.append(extrude_poly(f"BCollar_{tag}", [(cx + (r_b + 1.6 * u) * math.cos(2 * math.pi * k / 56), cy + (r_b + 1.6 * u) * math.sin(2 * math.pi * k / 56)) for k in range(56)], z_arena, 5.35, bevel_top=0.22))
        dome_ob, stitches_ob = make_domed_baseball(tag, cx, cy, r_b, z_arena)
        c3.append(dome_ob)
        c2.append(stitches_ob)

    elif emblem == "Football":
        # Pointed-Tip Tilted `18°` Collegiate Pigskin Football + White Laces & End-Stripes!
        def vesica_pts(r_f: float, inset_f: float = 0.0, rot_d: float = 18.0, n_half: int = 32):
            R_arc = 1.28 * r_f - inset_f
            y_off = 0.52 * r_f
            x_max = math.sqrt(max(1.0, R_arc * R_arc - y_off * y_off)) - 0.15
            raw_v = []
            for k in range(n_half + 1):
                xx = -x_max + 2.0 * x_max * (k / n_half)
                yy = math.sqrt(max(0.0, R_arc * R_arc - xx * xx)) - y_off
                raw_v.append((xx, yy))
            for k in range(1, n_half):
                xx = x_max - 2.0 * x_max * (k / n_half)
                yy = -(math.sqrt(max(0.0, R_arc * R_arc - xx * xx)) - y_off)
                raw_v.append((xx, yy))
            ar = math.radians(rot_d)
            ca, sa = math.cos(ar), math.sin(ar)
            return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for (x, y) in raw_v]

        r_fb = 18.8 * u
        fb_sh = vesica_pts(r_fb, -1.6 * u)
        fb_out = vesica_pts(r_fb, 0.0)
        fb_in = vesica_pts(r_fb, 2.2 * u)
        c1.append(extrude_poly(f"FBSh_{tag}", fb_sh, z_arena, 5.15, bevel_top=0.25))
        c2.append(extrude_ring(f"FBRim_{tag}", fb_out, fb_in, 4.95, 6.35, top_chamfer=0.28))
        c3.append(extrude_poly(f"FBFill_{tag}", fb_in, 4.85, 5.95, bevel_top=0.22))

        stripes_fb = []
        ar_f = math.radians(18.0)
        ca_f, sa_f = math.cos(ar_f), math.sin(ar_f)
        for sx in (-1.0, 1.0):
            lx = sx * 0.72 * r_fb
            add_box(extrude_poly, round_poly, resample_poly, stripes_fb, f"FBStr_{tag}_{sx}", cx + lx * ca_f, cy + lx * sa_f, 3.1 * u, 2.0 * r_fb, 5.80, 6.42, rc=0.3, bev=0.15, rot_deg=18.0)
        fb_st_j = join_zero(f"FBStrJoin_{tag}", stripes_fb)
        apply_bool(fb_st_j, extrude_poly(f"FBClip_{tag}", vesica_pts(r_fb, 2.3 * u), 4.0, 7.2), "INTERSECT")
        c2.append(fb_st_j)

        add_box(extrude_poly, round_poly, resample_poly, c4, f"FBLaceMain_{tag}", cx, cy, 15.0 * u, 2.1 * u, 5.90, 6.72, rc=0.5 * u, bev=0.20, rot_deg=18.0)
        for lk in (-2, -1, 0, 1, 2):
            off_l = lk * 3.0 * u
            add_box(extrude_poly, round_poly, resample_poly, c4, f"FBLace_{tag}_{lk}", cx + off_l * ca_f, cy + off_l * sa_f, 1.80 * u, 6.6 * u, 5.90, 6.80, rc=0.45 * u, bev=0.20, rot_deg=18.0)

    elif emblem == "Soccer":
        # Classic 3D Pentagon-Hexagon Soccer Ball (100% Unobstructed Full Circle Between Ribbons!)
        r_sc = 19.2 * u
        add_disc(extrude_poly, c1, f"SocSh_{tag}", cx, cy, r_sc + 1.8 * u, z_arena, 5.15, bev=0.22, n=64)
        add_ring(extrude_ring, c2, f"SocRim_{tag}", cx, cy, r_sc + 0.8 * u, r_sc - 1.5 * u, 4.95, 6.45, ch=0.28, n=64)
        add_disc(extrude_poly, c4, f"SocWhite_{tag}", cx, cy, r_sc - 1.3 * u, 4.90, 5.95, bev=0.20, n=64)

        def pent_pts(px: float, py: float, pr: float, rot_d: float):
            return [(px + pr * math.cos(math.radians(rot_d + i * 72.0)), py + pr * math.sin(math.radians(rot_d + i * 72.0))) for i in range(5)]

        pents_c1 = []
        seams_c2 = []
        pents_c1.append(extrude_poly(f"SocP0_{tag}", pent_pts(cx, cy, 0.34 * r_sc, 90.0), 5.85, 6.48, bevel_top=0.22))
        for i in range(5):
            ang_d = 90.0 + i * 72.0
            ar = math.radians(ang_d)
            x0, y0 = cx + 0.31 * r_sc * math.cos(ar), cy + 0.31 * r_sc * math.sin(ar)
            x1, y1 = cx + 0.64 * r_sc * math.cos(ar), cy + 0.64 * r_sc * math.sin(ar)
            add_capsule(extrude_poly, seams_c2, f"SocSm_{tag}_{i}", x0, y0, x1, y1, 0.80 * u, 5.85, 6.28, bev=0.14)
            px, py = cx + 0.88 * r_sc * math.cos(ar), cy + 0.88 * r_sc * math.sin(ar)
            pents_c1.append(extrude_poly(f"SocPOut_{tag}_{i}", pent_pts(px, py, 0.32 * r_sc, ang_d + 180.0), 5.85, 6.48, bevel_top=0.20))

        p_join = join_zero(f"SocPents_{tag}", pents_c1)
        apply_bool(p_join, extrude_poly(f"SocClip1_{tag}", [(cx + (r_sc - 1.4 * u) * math.cos(2 * math.pi * k / 64), cy + (r_sc - 1.4 * u) * math.sin(2 * math.pi * k / 64)) for k in range(64)], 4.0, 7.2), "INTERSECT")
        c1.append(p_join)
        s_join = join_zero(f"SocSeams_{tag}", seams_c2)
        apply_bool(s_join, extrude_poly(f"SocClip2_{tag}", [(cx + (r_sc - 1.5 * u) * math.cos(2 * math.pi * k / 64), cy + (r_sc - 1.5 * u) * math.sin(2 * math.pi * k / 64)) for k in range(64)], 4.0, 7.2), "INTERSECT")
        c2.append(s_join)

    elif emblem == "Lacrosse":
        # Wide-Crossed (`±56°`) Lacrosse Crosse Sticks so BOTH Woven Diamond-Mesh Heads & Ball Show in Full View!
        cy_lx = cy - 1.5 * u
        for sx in (-1.0, 1.0):
            rot_d = sx * (-56.0)
            ar = math.radians(rot_d)
            ca, sa = math.cos(ar), math.sin(ar)

            def tr_lx(x_l: float, y_l: float):
                return (cx + x_l * ca - y_l * sa, cy_lx + x_l * sa + y_l * ca)

            p0 = tr_lx(0.0, -18.5 * u)
            p1 = tr_lx(0.0,   5.0 * u)
            add_capsule(extrude_poly, c1, f"LxShSh_{tag}_{sx}", p0[0], p0[1], p1[0], p1[1], 2.0 * u, z_arena, 5.05, bev=0.15)
            add_capsule(extrude_poly, c2, f"LxSh_{tag}_{sx}", p0[0], p0[1], p1[0], p1[1], 1.40 * u, 4.85, 6.20, bev=0.22)
            add_box(extrude_poly, round_poly, resample_poly, c3, f"LxButt_{tag}_{sx}", p0[0], p0[1], 3.6 * u, 2.8 * u, 4.95, 6.40, rc=0.6 * u, bev=0.20, rot_deg=rot_d)

            hd_out_local = [(-2.4 * u, 4.2 * u), (2.4 * u, 4.2 * u), (6.8 * u, 17.5 * u), (5.0 * u, 21.5 * u), (0.0, 22.8 * u), (-5.0 * u, 21.5 * u), (-6.8 * u, 17.5 * u)]
            hd_in_local  = [(-1.4 * u, 6.0 * u), (1.4 * u, 6.0 * u), (4.6 * u, 16.8 * u), (3.2 * u, 19.6 * u), (0.0, 20.5 * u), (-3.2 * u, 19.6 * u), (-4.6 * u, 16.8 * u)]
            hd_out = resample_poly(round_poly([tr_lx(x, y) for (x, y) in hd_out_local], 1.4 * u, 4), 48)
            hd_in  = resample_poly(round_poly([tr_lx(x, y) for (x, y) in hd_in_local], 1.0 * u, 4), 48)
            c1.append(extrude_poly(f"LxHdBack_{tag}_{sx}", hd_out, z_arena, 5.20, bevel_top=0.18))
            c2.append(extrude_ring(f"LxHdRim_{tag}_{sx}", hd_out, hd_in, 5.00, 6.55, top_chamfer=0.26))

            mesh_strs = []
            for da in (38.0, -38.0):
                for dk in range(-3, 4):
                    mc = tr_lx(0.0, 13.5 * u + dk * 2.6 * u)
                    add_box(extrude_poly, round_poly, resample_poly, mesh_strs, f"LxM_{tag}_{sx}_{da}_{dk}", mc[0], mc[1], 13.5 * u, 0.85 * u, 5.10, 5.90, rc=0.2, bev=0.12, rot_deg=rot_d + da)
            m_join = join_zero(f"LxMesh_{tag}_{sx}", mesh_strs)
            apply_bool(m_join, extrude_poly(f"LxClip_{tag}_{sx}", hd_in, 4.0, 7.0), "INTERSECT")
            c4.append(m_join)

        # 3D Lacrosse Ball centered cleanly in the open V above the crossed shafts!
        add_disc(extrude_poly, c1, f"LxBSh_{tag}", cx, cy_lx + 7.2 * u, 5.2 * u, z_arena, 5.20, bev=0.20, n=36)
        add_disc(extrude_poly, c4, f"LxBall_{tag}", cx, cy_lx + 7.2 * u, 4.1 * u, 5.05, 6.72, bev=0.42, n=36)

    elif emblem == "Basketball":
        # Full Unobstructed 3D Domed Orange Basketball + Curved Authentic Channel Ribs!
        r_bb = 15.6 * u
        add_disc(extrude_poly, c1, f"BBSh_{tag}", cx, cy, r_bb + 1.8 * u, z_arena, 5.15, bev=0.22, n=64)
        add_ring(extrude_ring, c2, f"BBRim_{tag}", cx, cy, r_bb + 0.8 * u, r_bb - 1.4 * u, 4.95, 6.45, ch=0.28, n=64)
        dome_ob, unused_st = make_domed_baseball(f"BB_{tag}", cx, cy, r_bb + 0.9 * u, z_arena)
        import bpy as _bpy
        _bpy.data.objects.remove(unused_st, do_unlink=True)
        c3.append(dome_ob)

        ribs = []
        add_box(extrude_poly, round_poly, resample_poly, ribs, f"BBH_{tag}", cx, cy, 2.1 * r_bb, 1.65 * u, 5.40, 6.48, rc=0.2, bev=0.15)
        add_box(extrude_poly, round_poly, resample_poly, ribs, f"BBV_{tag}", cx, cy, 1.65 * u, 2.1 * r_bb, 5.40, 6.48, rc=0.2, bev=0.15)
        for sx in (-1.0, 1.0):
            add_ring(extrude_ring, ribs, f"BBCrv_{tag}_{sx}", cx + sx * 0.74 * r_bb, cy, 0.72 * r_bb + 0.85 * u, 0.72 * r_bb - 0.85 * u, 5.40, 6.48, ch=0.15, n=56)
        r_join = join_zero(f"BBRibs_{tag}", ribs)
        apply_bool(r_join, extrude_poly(f"BBClip_{tag}", [(cx + (r_bb - 1.4 * u) * math.cos(2 * math.pi * k / 64), cy + (r_bb - 1.4 * u) * math.sin(2 * math.pi * k / 64)) for k in range(64)], 4.0, 7.2), "INTERSECT")
        c1.append(r_join)
        for sx in (-1.0, 1.0):
            add_star5(extrude_poly, c2, f"BBSt_{tag}_{sx}", cx + sx * 23.5 * u, cy - 0.5 * u, 4.2 * u, 1.8 * u, 5.00, 6.45, bev=0.22)

    elif emblem == "Cheer":
        # Layered 16-Frond Spirit Pom-Starburst + 3D Angled Varsity Cheer Megaphone!
        px_c, py_c = cx - 12.5 * u, cy + 7.0 * u
        for k in range(12):
            ang_p = k * 30.0
            ar_p = math.radians(ang_p)
            len_p = (11.2 if k % 2 == 0 else 9.4) * u
            dst_bucket = c2 if (k % 2 == 0) else c4
            z_top_p = 6.35 if (k % 2 == 0) else 5.95
            add_capsule(extrude_poly, dst_bucket, f"Pom_{tag}_{k}", px_c, py_c, px_c + len_p * math.cos(ar_p), py_c + len_p * math.sin(ar_p), 1.35 * u, 4.90, z_top_p, bev=0.22)
        add_star5(extrude_poly, c2, f"PomStar_{tag}", px_c, py_c, 5.8 * u, 2.5 * u, 5.40, 6.75, bev=0.25)

        # Angled Megaphone (`+18°` tilt at `(cx + 3.5*u, cy - 2.0*u)`)
        mx_c, my_c = cx + 3.5 * u, cy - 2.0 * u
        rot_m = 18.0
        ar_m = math.radians(rot_m)
        ca_m, sa_m = math.cos(ar_m), math.sin(ar_m)

        def tr_mg(xl: float, yl: float):
            return (mx_c + xl * ca_m - yl * sa_m, my_c + xl * sa_m + yl * ca_m)

        cone_out = resample_poly(round_poly([tr_mg(-15.5 * u, -4.2 * u), tr_mg(14.5 * u, -12.5 * u), tr_mg(14.5 * u, 12.5 * u), tr_mg(-15.5 * u, 4.2 * u)], 1.2 * u, 4), 44)
        cone_in  = resample_poly(round_poly([tr_mg(-13.5 * u, -2.6 * u), tr_mg(12.5 * u, -9.8 * u), tr_mg(12.5 * u,  9.8 * u), tr_mg(-13.5 * u,  2.6 * u)], 0.9 * u, 4), 44)
        c1.append(extrude_poly(f"MgSh_{tag}", resample_poly(round_poly([tr_mg(-17.0 * u, -5.5 * u), tr_mg(16.2 * u, -14.0 * u), tr_mg(16.2 * u, 14.0 * u), tr_mg(-17.0 * u, 5.5 * u)], 1.5 * u, 4), 44), z_arena, 5.20, bevel_top=0.20))
        c2.append(extrude_ring(f"MgRim_{tag}", cone_out, cone_in, 5.05, 6.50, top_chamfer=0.26))
        c3.append(extrude_poly(f"MgFill_{tag}", cone_in, 4.95, 6.05, bevel_top=0.18))

        # Center varsity chevron/stripe + mouthpiece + flared bell lip + bottom grip handle!
        st_c = tr_mg(0.5 * u, 0.0)
        add_box(extrude_poly, round_poly, resample_poly, c4, f"MgStripe_{tag}", st_c[0], st_c[1], 3.4 * u, 15.0 * u, 5.95, 6.55, rc=0.4 * u, bev=0.18, rot_deg=rot_m)
        mp_c = tr_mg(-16.0 * u, 0.0)
        add_box(extrude_poly, round_poly, resample_poly, c4, f"MgMouth_{tag}", mp_c[0], mp_c[1], 2.8 * u, 9.6 * u, 5.15, 6.70, rc=0.9 * u, bev=0.22, rot_deg=rot_m)
        bl_c = tr_mg(15.2 * u, 0.0)
        add_box(extrude_poly, round_poly, resample_poly, c4, f"MgBell_{tag}", bl_c[0], bl_c[1], 3.0 * u, 26.8 * u, 5.15, 6.75, rc=1.0 * u, bev=0.24, rot_deg=rot_m)
        hd_c = tr_mg(-4.5 * u, -9.2 * u)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"MgHnd_{tag}", hd_c[0], hd_c[1], 7.8 * u, 4.6 * u, 4.95, 6.35, rc=1.2 * u, bev=0.22, rot_deg=rot_m - 25.0)
        for ry_s in (-1, 0, 1):
            sp_p0 = tr_mg(19.5 * u, ry_s * 6.0 * u)
            sp_p1 = tr_mg(24.2 * u, ry_s * 8.2 * u)
            add_capsule(extrude_poly, c2, f"MgSnd_{tag}_{ry_s}", sp_p0[0], sp_p0[1], sp_p1[0], sp_p1[1], 1.05 * u, 4.95, 6.45, bev=0.18)

    elif emblem == "Hockey":
        # Twin Crossed Taped Ice Hockey Sticks + Heavy Beveled Vulcanized Puck (100% Unobstructed)!
        cy_hk = cy + 1.8 * u
        for sx in (-1.0, 1.0):
            x_top, y_top = cx - sx * 17.5 * u, cy_hk + 16.5 * u
            x_hl,  y_hl  = cx + sx *  9.8 * u, cy_hk - 10.5 * u
            add_capsule(extrude_poly, c1, f"HkShS_{tag}_{sx}", x_top, y_top, x_hl, y_hl, 2.1 * u, z_arena, 5.05, bev=0.15)
            add_capsule(extrude_poly, c2, f"HkSh_{tag}_{sx}", x_top, y_top, x_hl, y_hl, 1.50 * u, 4.85, 6.20, bev=0.22)
            bl_raw = [
                (x_hl - sx * 1.1 * u, y_hl + 1.8 * u),
                (cx + sx * 22.8 * u,  y_hl - 0.4 * u),
                (cx + sx * 24.2 * u,  y_hl - 3.4 * u),
                (cx + sx * 21.5 * u,  y_hl - 4.6 * u),
                (x_hl - sx * 0.4 * u, y_hl - 2.5 * u),
            ]
            if sx < 0:
                bl_raw = list(reversed(bl_raw))
            bl_pts = resample_poly(round_poly(bl_raw, 1.0 * u, 4), 36)
            c1.append(extrude_poly(f"HkBlSh_{tag}_{sx}", bl_pts, z_arena, 5.15, bevel_top=0.15))
            c1.append(extrude_poly(f"HkBl_{tag}_{sx}", bl_pts, 4.95, 6.30, bevel_top=0.24))
            for tk in (-1, 0, 1):
                tx = cx + sx * (16.2 + tk * 2.4) * u
                add_box(extrude_poly, round_poly, resample_poly, c4, f"HkTp_{tag}_{sx}_{tk}", tx, y_hl - 2.0 * u, 1.15 * u, 4.0 * u, 6.10, 6.52, rc=0.2, bev=0.12, rot_deg=sx * (-8.0))

        py_pk = cy_hk - 2.8 * u
        add_disc(extrude_poly, c1, f"PuckBody_{tag}", cx, py_pk, 10.2 * u, z_arena, 6.45, bev=0.36, n=56)
        add_ring(extrude_ring, c2, f"PuckRim_{tag}", cx, py_pk, 8.2 * u, 6.4 * u, 6.25, 6.75, ch=0.22, n=48)
        add_star5(extrude_poly, c2, f"PuckStar_{tag}", cx, py_pk, 4.6 * u, 2.0 * u, 6.25, 6.82, bev=0.20)

    elif emblem == "Volleyball":
        # Full Unobstructed 3D 18-Panel Swirled Volleyball + Flanking Championship Stars!
        cy_vb = cy - 1.2 * u
        r_vb = 13.8 * u
        add_disc(extrude_poly, c1, f"VBSh_{tag}", cx, cy_vb, r_vb + 1.8 * u, z_arena, 5.15, bev=0.22, n=64)
        add_ring(extrude_ring, c2, f"VBRim_{tag}", cx, cy_vb, r_vb + 0.8 * u, r_vb - 1.3 * u, 4.95, 6.45, ch=0.26, n=64)
        add_disc(extrude_poly, c4, f"VBBase_{tag}", cx, cy_vb, r_vb - 1.1 * u, 4.90, 5.98, bev=0.22, n=64)

        vb_seams = []
        for va in (0.0, 120.0, 240.0):
            ar_v = math.radians(va)
            ca_v, sa_v = math.cos(ar_v), math.sin(ar_v)
            add_capsule(extrude_poly, vb_seams, f"VBY_{tag}_{va}", cx, cy_vb, cx + r_vb * ca_v, cy_vb + r_vb * sa_v, 0.78 * u, 5.85, 6.45, bev=0.14)
            sec_poly = [(cx, cy_vb)]
            for sd in range(0, 124, 8):
                asr = math.radians(va + sd)
                sec_poly.append((cx + 1.4 * r_vb * math.cos(asr), cy_vb + 1.4 * r_vb * math.sin(asr)))
            sec_clip = extrude_poly(f"VBSec_{tag}_{va}", sec_poly, 4.0, 7.2)
            ox_c = cx + 0.30 * r_vb * math.cos(math.radians(va - 30.0))
            oy_c = cy_vb + 0.30 * r_vb * math.sin(math.radians(va - 30.0))
            arcs_sec = []
            for rk in (0.48, 0.80):
                add_ring(extrude_ring, arcs_sec, f"VBArc_{tag}_{va}_{rk}", ox_c, oy_c, rk * r_vb + 0.75 * u, rk * r_vb - 0.75 * u, 5.85, 6.42, ch=0.14, n=48)
            a_join = join_zero(f"VBAJ_{tag}_{va}", arcs_sec)
            apply_bool(a_join, sec_clip, "INTERSECT")
            vb_seams.append(a_join)

        vb_j = join_zero(f"VBSeams_{tag}", vb_seams)
        apply_bool(vb_j, extrude_poly(f"VBClip_{tag}", [(cx + (r_vb - 1.2 * u) * math.cos(2 * math.pi * k / 64), cy_vb + (r_vb - 1.2 * u) * math.sin(2 * math.pi * k / 64)) for k in range(64)], 4.0, 7.2), "INTERSECT")
        c2.append(vb_j)
        for sx in (-1.0, 1.0):
            add_star5(extrude_poly, c2, f"VBSt_{tag}_{sx}", cx + sx * 22.5 * u, cy_vb, 4.5 * u, 1.9 * u, 5.00, 6.45, bev=0.22)

    elif emblem == "Wrestling":
        # Circular Mat Boundary Seal + Sculpted 3D Earguard Wrestling Headgear!
        add_circular_seal_frame(extrude_poly, extrude_ring, c1, c2, c3, tag, cx, cy, 27.5 * u, z_arena, side_decor="stars")
        add_ring(extrude_ring, c2, f"WrTopStr_{tag}", cx, cy + 1.5 * u, 10.2 * u, 8.0 * u, 4.85, 6.15, ch=0.22, n=48, sx=0.96, sy=0.95)
        add_box(extrude_poly, round_poly, resample_poly, c4, f"WrForePad_{tag}", cx, cy + 9.2 * u, 9.5 * u, 2.8 * u, 5.95, 6.55, rc=0.9 * u, bev=0.20)
        for sx in (-1.0, 1.0):
            ex, ey = cx + sx * 8.8 * u, cy - 0.5 * u
            add_disc(extrude_poly, c1, f"WrEarSh_{tag}_{sx}", ex, ey, 5.8 * u, 4.80, 5.55, bev=0.20, n=32, sx=0.72, sy=1.18, rot_deg=sx * (-8.0))
            add_disc(extrude_poly, c2, f"WrEarCup_{tag}_{sx}", ex, ey, 5.0 * u, 5.30, 6.72, bev=0.35, n=32, sx=0.72, sy=1.18, rot_deg=sx * (-8.0))
            for vy in (-2.2, 0.0, 2.2):
                add_disc(extrude_poly, c1, f"WrVent_{tag}_{sx}_{vy}", ex, ey + vy * u, 0.95 * u, 6.45, 6.85, bev=0.08, n=16)

    elif emblem == "Gymnastics":
        # 3 Championship Crown Stars + Swirling Ribbon + Leaping Split-Jump Gymnast!
        for kx, sy_st, r_st in [(-12.5, 14.5, 3.2), (0.0, 17.5, 4.4), (12.5, 14.5, 3.2)]:
            add_star5(extrude_poly, c2, f"GymSt_{tag}_{kx}", cx + kx * u, cy + sy_st * u, r_st * u, 0.42 * r_st * u, 5.00, 6.65, bev=0.24)
        rib_pts = []
        for k in range(25):
            tt = -1.0 + 2.0 * (k / 24.0)
            rib_pts.append((cx + tt * 22.0 * u, cy - 11.5 * u + 3.2 * u * math.sin(tt * math.pi)))
        for k in range(24):
            add_capsule(extrude_poly, c3, f"GymRib_{tag}_{k}", rib_pts[k][0], rib_pts[k][1], rib_pts[k + 1][0], rib_pts[k + 1][1], 1.45 * u, 4.95, 6.15, bev=0.20)
        add_disc(extrude_poly, c4, f"GymHead_{tag}", cx, cy + 7.2 * u, 3.0 * u, 5.10, 6.70, bev=0.28, n=24)
        add_capsule(extrude_poly, c4, f"GymTorso_{tag}", cx, cy + 4.0 * u, cx - 0.8 * u, cy - 3.5 * u, 2.1 * u, 5.10, 6.70, bev=0.25)
        for sx in (-1.0, 1.0):
            add_capsule(extrude_poly, c4, f"GymArm_{tag}_{sx}", cx, cy + 3.5 * u, cx + sx * 13.5 * u, cy + (9.5 + sx * 1.2) * u, 1.25 * u, 5.10, 6.65, bev=0.20)
            add_capsule(extrude_poly, c4, f"GymLeg_{tag}_{sx}", cx - 0.8 * u, cy - 3.5 * u, cx + sx * 17.5 * u, cy + (-4.5 + sx * 1.5) * u, 1.45 * u, 5.10, 6.68, bev=0.22)

    elif emblem == "Track":
        # Sprinting Spike Shoe + 4 Swept Golden Mercury Wings + Track Lane (100% Unobstructed)!
        cy_tr = cy - 2.2 * u
        add_box(extrude_poly, round_poly, resample_poly, c1, f"TrkLnB_{tag}", cx, cy_tr - 8.2 * u, 44.0 * u, 3.2 * u, z_arena, 5.20, rc=0.6 * u, bev=0.14)
        add_box(extrude_poly, round_poly, resample_poly, c4, f"TrkStr_{tag}", cx, cy_tr - 8.2 * u, 42.0 * u, 1.1 * u, 5.10, 6.05, rc=0.3 * u, bev=0.12)

        shoe_raw = [
            (cx - 12.5 * u, cy_tr - 4.8 * u),
            (cx + 15.0 * u, cy_tr - 5.0 * u),
            (cx + 16.5 * u, cy_tr - 3.2 * u),
            (cx + 12.8 * u, cy_tr - 0.8 * u),
            (cx +  2.8 * u, cy_tr + 1.4 * u),
            (cx -  3.5 * u, cy_tr + 4.2 * u),
            (cx - 10.2 * u, cy_tr + 3.2 * u),
            (cx - 13.5 * u, cy_tr - 1.5 * u),
        ]
        shoe_pts = resample_poly(round_poly(shoe_raw, 1.4 * u, 4), 48)
        c1.append(extrude_poly(f"ShoeSh_{tag}", shoe_pts, z_arena, 5.25, bevel_top=0.18))
        c3.append(extrude_poly(f"ShoeUp_{tag}", shoe_pts, 5.05, 6.22, bevel_top=0.26))
        add_box(extrude_poly, round_poly, resample_poly, c2, f"ShoeSole_{tag}", cx + 1.2 * u, cy_tr - 4.9 * u, 29.5 * u, 2.0 * u, 5.15, 6.45, rc=0.6 * u, bev=0.18)
        for spk in range(-1, 4):
            sx_p = cx + (1.8 + spk * 3.1) * u
            c2.append(extrude_poly(f"Spk_{tag}_{spk}", [(sx_p - 0.90 * u, cy_tr - 5.4 * u), (sx_p + 0.90 * u, cy_tr - 5.4 * u), (sx_p, cy_tr - 7.8 * u)], 5.10, 6.32, bevel_top=0.12))
        for lk in (0, 1, 2):
            add_box(extrude_poly, round_poly, resample_poly, c4, f"ShLc_{tag}_{lk}", cx + (-0.8 + lk * 3.0) * u, cy_tr + (2.0 - lk * 0.7) * u, 1.25 * u, 3.5 * u, 6.08, 6.58, rc=0.3, bev=0.14, rot_deg=25.0)
        for wk in range(4):
            x0, y0 = cx - (5.8 - wk * 0.7) * u, cy_tr + (2.2 + wk * 2.0) * u
            x1, y1 = cx - (20.5 - wk * 2.0) * u, cy_tr + (5.2 + wk * 2.7) * u
            add_capsule(extrude_poly, c2, f"Wing_{tag}_{wk}", x0, y0, x1, y1, (1.45 - wk * 0.10) * u, 5.30, 6.45 + wk * 0.12, bev=0.24)

    elif emblem == "Foam Finger #1":
        # Giant 3D `#1` Superfan Foam Finger (`+16%` bolder scale!) + Palm `#1` + Flanking Stadium Stars!
        su = 1.15 * u
        cy_ff = cy - 1.0 * u
        mitt_out_raw = [
            (cx -  7.2 * su, cy_ff - 11.6 * su),
            (cx +  8.8 * su, cy_ff - 11.6 * su),
            (cx + 10.2 * su, cy_ff -  3.5 * su),
            (cx +  9.6 * su, cy_ff +  2.6 * su),
            (cx -  0.5 * su, cy_ff +  3.4 * su),
            (cx -  1.0 * su, cy_ff + 13.6 * su),
            (cx -  6.8 * su, cy_ff + 13.6 * su),
            (cx -  7.2 * su, cy_ff +  2.6 * su),
            (cx - 11.4 * su, cy_ff +  0.8 * su),
            (cx - 11.2 * su, cy_ff -  4.0 * su),
            (cx -  7.8 * su, cy_ff -  6.0 * su),
        ]
        mitt_in_raw = [
            (cx -  5.2 * su, cy_ff -  9.6 * su),
            (cx +  6.8 * su, cy_ff -  9.6 * su),
            (cx +  8.0 * su, cy_ff -  3.5 * su),
            (cx +  7.4 * su, cy_ff +  0.8 * su),
            (cx -  2.4 * su, cy_ff +  1.5 * su),
            (cx -  2.6 * su, cy_ff + 11.8 * su),
            (cx -  5.2 * su, cy_ff + 11.8 * su),
            (cx -  5.6 * su, cy_ff +  0.8 * su),
            (cx -  9.0 * su, cy_ff -  0.5 * su),
            (cx -  8.8 * su, cy_ff -  3.3 * su),
            (cx -  5.8 * su, cy_ff -  4.8 * su),
        ]
        m_out = resample_poly(round_poly(mitt_out_raw, 1.8 * su, 4), 64)
        m_in  = resample_poly(round_poly(mitt_in_raw,  1.2 * su, 4), 64)
        c1.append(extrude_poly(f"FFSh_{tag}", m_out, z_arena, 5.20, bevel_top=0.20))
        c2.append(extrude_ring(f"FFRim_{tag}", m_out, m_in, 5.05, 6.55, top_chamfer=0.28))
        c3.append(extrude_poly(f"FFFill_{tag}", m_in, 4.95, 5.98, bevel_top=0.18))
        for kx_f in (1.2, 4.5):
            add_box(extrude_poly, round_poly, resample_poly, c2, f"FFKn_{tag}_{kx_f}", cx + kx_f * su, cy_ff + 0.5 * su, 1.15 * su, 4.4 * su, 5.85, 6.45, rc=0.3 * su, bev=0.14)
        for hx_s in (-2.6, -0.6):
            add_box(extrude_poly, round_poly, resample_poly, c4, f"FFHashV_{tag}_{hx_s}", cx + hx_s * su, cy_ff - 4.8 * su, 0.95 * su, 5.2 * su, 5.90, 6.70, rc=0.2, bev=0.12, rot_deg=-8.0)
        for hy_s in (-3.7, -5.8):
            add_box(extrude_poly, round_poly, resample_poly, c4, f"FFHashH_{tag}_{hy_s}", cx - 1.6 * su, cy_ff + hy_s * su, 4.8 * su, 0.95 * su, 5.90, 6.70, rc=0.2, bev=0.12)
        add_box(extrude_poly, round_poly, resample_poly, c4, f"FFOneV_{tag}", cx + 3.4 * su, cy_ff - 4.7 * su, 2.1 * su, 7.2 * su, 5.90, 6.78, rc=0.35 * su, bev=0.18)
        add_box(extrude_poly, round_poly, resample_poly, c4, f"FFOneTop_{tag}", cx + 2.3 * su, cy_ff - 1.8 * su, 3.2 * su, 1.5 * su, 5.90, 6.75, rc=0.3 * su, bev=0.15, rot_deg=26.0)
        add_box(extrude_poly, round_poly, resample_poly, c4, f"FFOneBs_{tag}", cx + 3.4 * su, cy_ff - 8.0 * su, 4.8 * su, 1.55 * su, 5.90, 6.75, rc=0.3 * su, bev=0.15)
        for sx in (-1.0, 1.0):
            add_star5(extrude_poly, c2, f"FFStar_{tag}_{sx}", cx + sx * 20.5 * u, cy_ff + 0.5 * u, 5.4 * u, 2.3 * u, 5.05, 6.55, bev=0.24)

    elif emblem == "Tailgate Kettle Grill":
        # Circular Championship Seal + Prominent Crossed BBQ Spatula & Fork + Smoking 3D Kettle Grill!
        add_circular_seal_frame(extrude_poly, extrude_ring, c1, c2, c3, tag, cx, cy, 27.5 * u, z_arena, side_decor="stars")
        gy = cy - 2.0 * u
        for sx in (-1.0, 1.0):
            ar_g = math.radians(sx * 44.0)
            sn_g, cs_g = math.sin(ar_g), math.cos(ar_g)
            add_capsule(extrude_poly, c2, f"GrUt_{tag}_{sx}", cx - 14.8 * u * sn_g, gy - 14.8 * u * cs_g, cx + 13.5 * u * sn_g, gy + 13.5 * u * cs_g, 1.15 * u, 4.75, 5.95, bev=0.18)
        # Prominent slotted spatula head at upper-right (`+44°`) & 2-prong BBQ fork at upper-left (`-44°`)!
        sp_a = math.radians(44.0)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"GrSpat_{tag}", cx + 13.8 * u * math.sin(sp_a), gy + 13.8 * u * math.cos(sp_a), 4.8 * u, 5.8 * u, 4.85, 6.20, rc=0.6 * u, bev=0.20, rot_deg=-44.0)
        fk_a = math.radians(-44.0)
        fk_cx, fk_cy = cx + 13.8 * u * math.sin(fk_a), gy + 13.8 * u * math.cos(fk_a)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"GrFkBs_{tag}", cx + 11.8 * u * math.sin(fk_a), gy + 11.8 * u * math.cos(fk_a), 3.8 * u, 1.4 * u, 4.85, 6.18, rc=0.3 * u, bev=0.14, rot_deg=44.0)
        for fp in (-1.25, 1.25):
            add_box(extrude_poly, round_poly, resample_poly, c2, f"GrFk_{tag}_{fp}", fk_cx + fp * u * math.cos(fk_a), fk_cy - fp * u * math.sin(fk_a), 1.05 * u, 4.8 * u, 4.85, 6.20, rc=0.25 * u, bev=0.14, rot_deg=44.0)

        for lx_i in (-1, 0, 1):
            add_capsule(extrude_poly, c2, f"GrLeg_{tag}_{lx_i}", cx + lx_i * 2.8 * u, gy - 4.2 * u, cx + lx_i * 5.8 * u, gy - 11.2 * u, 1.00 * u, 4.85, 6.10, bev=0.16)
        bowl_pts = [(cx - 9.0 * u, gy)] + [(cx + 9.0 * u * math.cos(math.radians(a)), gy + 7.8 * u * math.sin(math.radians(a))) for a in range(180, 365, 10)] + [(cx + 9.0 * u, gy)]
        lid_pts  = [(cx + 8.5 * u, gy + 1.3 * u)] + [(cx + 8.5 * u * math.cos(math.radians(a)), gy + 1.3 * u + 6.2 * u * math.sin(math.radians(a))) for a in range(0, 185, 10)] + [(cx - 8.5 * u, gy + 1.3 * u)]
        c1.append(extrude_poly(f"GrSh_{tag}", bowl_pts, z_arena, 5.25, bevel_top=0.18))
        c3.append(extrude_poly(f"GrBowl_{tag}", bowl_pts, 5.05, 6.38, bevel_top=0.28))
        c3.append(extrude_poly(f"GrLid_{tag}", lid_pts, 5.05, 6.38, bevel_top=0.28))
        add_box(extrude_poly, round_poly, resample_poly, c2, f"GrRim_{tag}", cx, gy + 0.65 * u, 20.0 * u, 2.1 * u, 5.20, 6.62, rc=0.7 * u, bev=0.22)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"GrHnd_{tag}", cx, gy + 8.6 * u, 4.6 * u, 1.7 * u, 5.20, 6.58, rc=0.6 * u, bev=0.18)
        for sx_sm in (-3.8, 0.0, 3.8):
            add_capsule(extrude_poly, c4, f"GrSm1_{tag}_{sx_sm}", cx + sx_sm * u, gy + 10.6 * u, cx + (sx_sm - 0.9) * u, gy + 12.8 * u, 0.95 * u, 5.15, 6.68, bev=0.20)
            add_capsule(extrude_poly, c4, f"GrSm2_{tag}_{sx_sm}", cx + (sx_sm - 0.9) * u, gy + 12.8 * u, cx + (sx_sm + 0.9) * u, gy + 15.0 * u, 0.95 * u, 5.15, 6.68, bev=0.20)

    elif emblem == "Tailgate Cheers Mugs":
        # Giant (`+32%` Scale!) Clinking Frothy Stadium Mugs (`±13°`) + Overflowing Foam Heads & Clink Rays!
        mu = 1.28 * u
        cy_mg = cy - 2.6 * u
        for sx in (-1.0, 1.0):
            rot_m = sx * (-13.0)
            ar_m = math.radians(rot_m)
            ca_m, sa_m = math.cos(ar_m), math.sin(ar_m)
            mx = cx + sx * 8.4 * mu
            my = cy_mg

            def tr_cm(xl: float, yl: float):
                return (mx + xl * ca_m - yl * sa_m, my + xl * sa_m + yl * ca_m)

            hc = tr_cm(sx * 6.8 * mu, -0.8 * mu)
            add_ring(extrude_ring, c2, f"MugHnd_{tag}_{sx}", hc[0], hc[1], 4.3 * mu, 2.1 * mu, 4.95, 6.36, ch=0.22, n=32, sx=0.82, sy=1.18, rot_deg=rot_m)
            add_box(extrude_poly, round_poly, resample_poly, c1, f"MugSh_{tag}_{sx}", mx, my, 12.8 * mu, 15.8 * mu, z_arena, 5.20, rc=1.8 * mu, bev=0.20, rot_deg=rot_m)
            add_box(extrude_poly, round_poly, resample_poly, c2, f"MugOut_{tag}_{sx}", mx, my, 11.6 * mu, 14.6 * mu, 5.05, 6.42, rc=1.5 * mu, bev=0.25, rot_deg=rot_m)
            add_box(extrude_poly, round_poly, resample_poly, c3, f"MugFill_{tag}_{sx}", mx, my - 0.4 * mu, 8.8 * mu, 11.4 * mu, 5.95, 6.52, rc=0.9 * mu, bev=0.16, rot_deg=rot_m)
            for fx_l in (-2.3, 0.0, 2.3):
                fc = tr_cm(fx_l * mu, -1.0 * mu)
                add_box(extrude_poly, round_poly, resample_poly, c2, f"MugFl_{tag}_{sx}_{fx_l}", fc[0], fc[1], 0.95 * mu, 8.6 * mu, 6.20, 6.62, rc=0.3 * mu, bev=0.12, rot_deg=rot_m)
            for fx_c, fy_c, fr_c in [(-3.5, 7.5, 2.8), (0.0, 8.5, 3.5), (3.5, 7.5, 2.8)]:
                fp = tr_cm(fx_c * mu, fy_c * mu)
                add_disc(extrude_poly, c4, f"MugFm_{tag}_{sx}_{fx_c}", fp[0], fp[1], fr_c * mu, 5.30, 6.82, bev=0.38, n=24)

        for ra in (-28.0, 0.0, 28.0):
            rar = math.radians(90.0 + ra)
            add_capsule(extrude_poly, c2, f"MugRay_{tag}_{ra}", cx + 2.0 * mu * math.cos(rar), cy_mg + 11.2 * mu + 2.0 * mu * math.sin(rar), cx + 5.2 * mu * math.cos(rar), cy_mg + 11.2 * mu + 5.2 * mu * math.sin(rar), 0.95 * u, 5.05, 6.58, bev=0.18)

    elif emblem == "Cornhole Boards & Bags":
        # Twin Angled Regulation Cornhole Boards (`+12%` Scale!) + Target Holes & Tossed Air-Mail Beanbags!
        cu = 1.12 * u
        cy_ch = cy - 1.2 * u
        for sx in (-1.0, 1.0):
            rot_c = sx * (-14.0)
            ar_c = math.radians(rot_c)
            ca_c, sa_c = math.cos(ar_c), math.sin(ar_c)
            bx = cx + sx * 13.2 * cu
            by = cy_ch

            def tr_ch(xl: float, yl: float):
                return (bx + xl * ca_c - yl * sa_c, by + xl * sa_c + yl * ca_c)

            add_box(extrude_poly, round_poly, resample_poly, c1, f"CHSh_{tag}_{sx}", bx, by, 12.4 * cu, 18.0 * cu, z_arena, 5.20, rc=1.4 * cu, bev=0.18, rot_deg=rot_c)
            add_box(extrude_poly, round_poly, resample_poly, c2, f"CHRim_{tag}_{sx}", bx, by, 11.2 * cu, 16.8 * cu, 5.05, 6.42, rc=1.1 * cu, bev=0.24, rot_deg=rot_c)
            add_box(extrude_poly, round_poly, resample_poly, c3, f"CHDeck_{tag}_{sx}", bx, by, 8.6 * cu, 14.2 * cu, 5.90, 6.48, rc=0.6 * cu, bev=0.14, rot_deg=rot_c)
            v_raw = [tr_ch(-4.1 * cu, -6.5 * cu), tr_ch(0.0, -1.0 * cu), tr_ch(4.1 * cu, -6.5 * cu), tr_ch(2.4 * cu, -6.5 * cu), tr_ch(0.0, -3.2 * cu), tr_ch(-2.4 * cu, -6.5 * cu)]
            c4.append(extrude_poly(f"CHChev_{tag}_{sx}", v_raw, 6.10, 6.62, bevel_top=0.14))
            hl_p = tr_ch(0.0, 4.1 * cu)
            add_ring(extrude_ring, c4, f"CHHlR_{tag}_{sx}", hl_p[0], hl_p[1], 3.1 * cu, 2.0 * cu, 6.10, 6.64, ch=0.16, n=32)
            add_disc(extrude_poly, c1, f"CHHlC_{tag}_{sx}", hl_p[0], hl_p[1], 2.05 * cu, 5.80, 6.66, bev=0.08, n=28)

        add_box(extrude_poly, round_poly, resample_poly, c4, f"CHBag1_{tag}", cx - 1.9 * cu, cy_ch + 5.8 * cu, 4.8 * cu, 4.8 * cu, 5.30, 6.80, rc=1.1 * cu, bev=0.32, rot_deg=24.0)
        add_box(extrude_poly, round_poly, resample_poly, c2, f"CHBag2_{tag}", cx + 1.9 * cu, cy_ch - 0.6 * cu, 4.5 * cu, 4.5 * cu, 5.30, 6.75, rc=1.0 * cu, bev=0.30, rot_deg=-18.0)

    elif emblem == "Faceted Star":
        r_st = 34.5 * u
        st_collar = []
        for i in range(10):
            rr = (r_st * 1.15) if (i % 2 == 0) else (r_st * 0.50)
            a = math.radians(90.0 + i * 36.0)
            st_collar.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        c1.append(extrude_poly(f"StarBack_{tag}", resample_poly(st_collar, 80), z_arena, 5.45, bevel_top=0.30))
        c2.append(make_faceted_star(f"Star3D_{tag}", cx, cy, r_st, r_st * 0.42, 5.10, 5.85, 7.25))

    elif emblem == "Crest Shield":
        sw, sh = 66.0 * u, 68.0 * u
        sh_o = shield_poly(cx, cy, sw, sh, 0.0, 84)
        sh_m = shield_poly(cx, cy, sw, sh, 3.2 * u, 84)
        sh_i = shield_poly(cx, cy, sw, sh, 6.0 * u, 84)
        c1.append(extrude_poly(f"ShShadow_{tag}", shield_poly(cx, cy, sw, sh, -2.0 * u, 84), z_arena, 5.20, bevel_top=0.28))
        c2.append(extrude_ring(f"ShRim_{tag}", sh_o, sh_m, 5.00, 6.25, top_chamfer=0.30))
        c3.append(extrude_poly(f"ShFill_{tag}", sh_m, 4.90, 5.65, bevel_top=0.16))
        stripes = []
        for kx in (-1, 0, 1):
            add_box(extrude_poly, round_poly, resample_poly, stripes, f"VSt_{tag}_{kx}", cx + kx * sw * 0.165, cy - 0.25 * sh, sw * 0.095, 0.46 * sh, 5.55, 6.00, rc=0.2, bev=0.12)
        st_j = join_zero(f"VStripes_{tag}", stripes)
        apply_bool(st_j, extrude_poly(f"ShClip_{tag}", sh_i, 4.0, 7.0), "INTERSECT")
        c2.append(st_j)

    elif emblem == "Crest Shield Plain":
        sw, sh = 66.0 * u, 74.0 * u
        sh_o = shield_poly(cx, cy, sw, sh, 0.0, 84)
        sh_m = shield_poly(cx, cy, sw, sh, 3.2 * u, 84)
        c1.append(extrude_poly(f"ShShadow_{tag}", shield_poly(cx, cy, sw, sh, -2.0 * u, 84), z_arena, 5.20, bevel_top=0.28))
        c2.append(extrude_ring(f"ShRim_{tag}", sh_o, sh_m, 5.00, 6.25, top_chamfer=0.30))
        c3.append(extrude_poly(f"ShFill_{tag}", sh_m, 4.90, 5.65, bevel_top=0.16))

    # Scale all sculptural 3D emblem Z-heights above `z_arena` (`3.60 mm`) into the chunky `12.0 mm` Z-stack (`6.20 .. 8.85 mm`)!
    for bucket in (c1, c2, c3, c4):
        for ob in bucket:
            if ob is None or not hasattr(ob, "data"):
                continue
            for v in ob.data.vertices:
                if v.co.z > z_arena + 0.02:
                    v.co.z = z_arena + (v.co.z - z_arena) * 1.38
            ob.data.update()

    return c1, c2, c3, c4
