#!/usr/bin/env python3
"""
Builds a scientifically calibrated Adult Male (5'9" / 175.3 cm, 195 lb / 88.5 kg,
Large T-shirt, 34-36" waist with slight belly/love handles, 29" inseam) anatomical
3D fit mannequin for EmberCore cosplay armor ergonomic verification:
  1. `Adult_Male_5ft9_195lb_UpperBody_mm.stl`  (Head/Neck, Chest, Belly/Waist, Both Shoulders/Deltoids & Full Arms)
  2. `Adult_Male_5ft9_195lb_Forearm_Right_mm.stl` (Isolated canonical upright forearm: Z=0 at wrist crease -> Z=262mm elbow, -Y=dorsal top, +Y=volar underside)
  3. `Adult_Male_5ft9_195lb_Shoulder_Right_mm.stl` (Isolated right shoulder/deltoid/bicep + upper torso side in canonical pauldron frame: -Y=lateral outer deltoid, +Y=medial toward torso/neck, X=front/back)

Saved to `assets/mannequins/` AND synced to Google Drive `00_Shared_Assets/Mannequins/`.
"""
from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import math
import shutil
import sys
from pathlib import Path
import numpy as np
import trimesh
import manifold3d

sys.path.insert(0, str(Path(__file__).resolve().parent))
import path_config


def ellipse_ring(cx: float, cy: float, cz: float, rx: float, ry: float, n: int = 64,
                 ax_x=None, ax_y=None, belly_bulge: float = 0.0, love_handle: float = 0.0,
                 sq_exp: float = 2.0) -> list[np.ndarray]:
    """Builds a smooth super-elliptical anatomical cross-section ring in 3D."""
    if ax_x is None:
        ax_x = np.array([1.0, 0.0, 0.0])
    if ax_y is None:
        ax_y = np.array([0.0, 1.0, 0.0])
    ctr = np.array([cx, cy, cz], dtype=np.float64)
    pts = []
    for k in range(n):
        th = 2.0 * math.pi * k / n
        ct, st = math.cos(th), math.sin(th)
        # Superellipse factor for subtle anatomical flattening (e.g. chest/forearm)
        if abs(sq_exp - 2.0) > 1e-4:
            r_mod = (abs(ct) ** sq_exp + abs(st) ** sq_exp) ** (-1.0 / sq_exp)
        else:
            r_mod = 1.0
        u = rx * ct * r_mod
        v = ry * st * r_mod
        # Slight anterior belly fullness (-Y is anterior/front on torso!)
        if belly_bulge > 0.0 and st < 0.0:
            v -= belly_bulge * ((-st) ** 1.6)
        # Subtle lateral love-handle fullness around |ct| ~ 0.85..1.0
        if love_handle > 0.0:
            u += math.copysign(love_handle * (abs(ct) ** 2.4), ct)
        pts.append(ctr + u * ax_x + v * ax_y)
    return pts


def loft_closed_rings(rings: list[list[np.ndarray]]) -> manifold3d.Manifold:
    """Lofts a sequence of N-vertex closed rings with clean end caps into a watertight manifold3d.Manifold."""
    n_r = len(rings)
    m = len(rings[0])
    verts = []
    # Bottom pole
    bot_ctr = np.mean(rings[0], axis=0)
    verts.append(bot_ctr)
    for r in rings:
        for p in r:
            verts.append(p)
    top_ctr = np.mean(rings[-1], axis=0)
    verts.append(top_ctr)

    verts_arr = np.array(verts, dtype=np.float64)
    faces = []
    # Bottom fan (ring 0 starts at index 1)
    for k in range(m):
        kn = (k + 1) % m
        faces.append([0, 1 + kn, 1 + k])
    # Side quads
    for i in range(n_r - 1):
        b0 = 1 + i * m
        b1 = 1 + (i + 1) * m
        for k in range(m):
            kn = (k + 1) % m
            faces.append([b0 + k, b0 + kn, b1 + kn])
            faces.append([b0 + k, b1 + kn, b1 + k])
    # Top fan
    top_idx = len(verts_arr) - 1
    last_b = 1 + (n_r - 1) * m
    for k in range(m):
        kn = (k + 1) % m
        faces.append([top_idx, last_b + k, last_b + kn])

    tm = trimesh.Trimesh(vertices=verts_arr, faces=np.array(faces, dtype=np.int64), process=True)
    if tm.volume < 0:
        tm.invert()
    trimesh.repair.fix_normals(tm)
    man = manifold3d.Manifold(
        manifold3d.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )
    assert man.status() == manifold3d.Error.NoError, f"Loft manifold error: {man.status()}"
    return man


def build_forearm_canonical() -> manifold3d.Manifold:
    """
    Canonical upright right forearm + fist for bracer fit checks (MW_01 / MW_32 / MW_52):
      - Z = 0.0 mm at wrist crease (ulnar styloid), Z = +262 mm at elbow crease
      - X = radial-ulnar width (thumb side / pinky side), centered at X=0
      - -Y = dorsal (top hairy side of forearm, facing armor crest!)
      - +Y = volar (inner underside of forearm, facing open strap opening!)
    Anthropometry for 5'9" / 195 lb muscular-stocky adult male (Large T-shirt):
      - Wrist (Z=0):       65 x 46 mm  (circum ~177 mm = 7.0 in)
      - Distal (Z=35):     72 x 54 mm  (circum ~199 mm = 7.8 in)
      - Mid-low (Z=85):    86 x 69 mm  (circum ~244 mm = 9.6 in)
      - Mid-high (Z=145):  98 x 81 mm  (circum ~282 mm = 11.1 in)
      - Upper (Z=205):    104 x 87 mm  (circum ~301 mm = 11.85 in)
      - Elbow (Z=262):     98 x 86 mm  (circum ~289 mm = 11.4 in)
    """
    # (z_mm, cy_mm, half_x_mm, half_y_mm, sq_exp)
    # Note: slight natural anatomical dorsal taper (center shifts slightly +Y near elbow as dorsal muscle bellies swell!)
    stations = [
        (-85.0,  2.0, 26.0, 20.0, 2.1),  # fingertips / closed fist front
        (-55.0,  2.0, 44.0, 26.0, 2.2),  # knuckles / palm (88 x 52 mm)
        (-25.0,  1.0, 39.0, 24.0, 2.1),  # heel of palm
        (  0.0,  0.0, 32.5, 23.0, 2.15), # wrist crease (65 x 46 mm)
        ( 20.0,  0.5, 34.0, 25.0, 2.15), # lower wrist cuff (68 x 50 mm)
        ( 45.0,  1.5, 37.5, 28.5, 2.10), # wrist-forearm transition (75 x 57 mm)
        ( 75.0,  2.5, 42.0, 33.0, 2.08), # lower-mid forearm (84 x 66 mm)
        (110.0,  3.5, 46.5, 37.5, 2.05), # mid forearm (93 x 75 mm)
        (150.0,  4.0, 50.0, 41.0, 2.04), # muscular brachioradialis belly (100 x 82 mm)
        (190.0,  4.5, 52.0, 43.5, 2.02), # upper forearm (104 x 87 mm)
        (225.0,  5.0, 51.0, 43.5, 2.02), # proximal forearm
        (262.0,  5.5, 49.0, 43.0, 2.00), # elbow crease
        (305.0,  6.0, 50.0, 45.0, 2.00), # distal bicep stub
    ]
    # Interpolate smoothly to 48 rings
    zs_raw = np.array([s[0] for s in stations])
    cys_raw = np.array([s[1] for s in stations])
    rxs_raw = np.array([s[2] for s in stations])
    rys_raw = np.array([s[3] for s in stations])
    sqs_raw = np.array([s[4] for s in stations])

    z_grid = np.linspace(zs_raw[0], zs_raw[-1], 64)
    rings = []
    for z in z_grid:
        cy = float(np.interp(z, zs_raw, cys_raw))
        rx = float(np.interp(z, zs_raw, rxs_raw))
        ry = float(np.interp(z, zs_raw, rys_raw))
        sq = float(np.interp(z, zs_raw, sqs_raw))
        rings.append(ellipse_ring(0.0, cy, float(z), rx, ry, n=64, sq_exp=sq))
    return loft_closed_rings(rings)


def build_upper_body_and_shoulder() -> tuple[manifold3d.Manifold, manifold3d.Manifold]:
    """
    Builds full upper-body anatomical torso + both shoulders + arms (world coords: Z=height from floor in mm,
    -Y=front/anterior, +Y=back/posterior, +X=wearer's left, -X=wearer's right).
    5'9" (1753 mm), 195 lb (88.5 kg), 34-36" waist w/ slight belly & love handles, Large T-shirt (43" chest), 29" inseam.
    Also extracts the isolated Right Shoulder + Upper Torso Side in canonical Pauldron frame:
      - X = Front(-X)/Back(+X) across deltoid
      - -Y = Outer lateral deltoid (faces armor crest!)
      - +Y = Medial inward toward neck/ribcage (open side of pauldron!)
      - Z = Upright (0 at mid-bicep, acromion peak ~165 mm, neck ~210 mm)
    """
    # 1. TORSO (Z = 820 mm hip/crotch to 1500 mm neck base, plus neck + head up to 1753 mm)
    #    (z, cy_shift, rx_half_width, ry_half_depth, belly, love_handle, sq_exp)
    torso_spec = [
        ( 820.0,  5.0, 174.0, 120.0,  2.0,  0.0, 2.15), # upper hip / pelvis
        ( 900.0,  2.0, 176.0, 122.0,  8.0,  5.0, 2.15), # iliac crest / low waist
        ( 965.0, -4.0, 166.0, 118.0, 18.0, 12.0, 2.10), # navel / slight belly + love handles (~36" = 915mm circum)
        (1040.0, -2.0, 164.0, 118.0, 12.0,  6.0, 2.10), # upper waist
        (1140.0,  0.0, 174.0, 124.0,  4.0,  0.0, 2.18), # lower ribcage
        (1250.0,  0.0, 184.0, 128.0,  2.0,  0.0, 2.22), # chest / pectoral (~43" = 1090mm circum)
        (1340.0,  2.0, 196.0, 122.0,  0.0,  0.0, 2.20), # upper chest / axilla
        (1405.0,  4.0, 204.0, 104.0,  0.0,  0.0, 2.15), # shoulder / clavicle shelf (biacromial ~408mm)
        (1445.0,  6.0, 162.0,  82.0,  0.0,  0.0, 2.05), # trapezius slope
        (1478.0,  8.0,  82.0,  68.0,  0.0,  0.0, 2.00), # neck base
        (1545.0,  6.0,  65.0,  64.0,  0.0,  0.0, 2.00), # mid neck (~405mm circum)
        (1585.0,  2.0,  70.0,  82.0,  0.0,  0.0, 2.00), # jaw
        (1655.0,  0.0,  79.0, 100.0,  0.0,  0.0, 2.05), # head mid (158 x 200 mm)
        (1725.0,  2.0,  68.0,  88.0,  0.0,  0.0, 2.00), # upper cranium
        (1753.0,  4.0,  24.0,  30.0,  0.0,  0.0, 2.00), # crown (5'9" = 1753 mm!)
    ]
    ts = np.array([r[0] for r in torso_spec])
    t_rings = []
    for z in np.linspace(ts[0], ts[-1], 68):
        cy = float(np.interp(z, ts, [r[1] for r in torso_spec]))
        rx = float(np.interp(z, ts, [r[2] for r in torso_spec]))
        ry = float(np.interp(z, ts, [r[3] for r in torso_spec]))
        bl = float(np.interp(z, ts, [r[4] for r in torso_spec]))
        lh = float(np.interp(z, ts, [r[5] for r in torso_spec]))
        sq = float(np.interp(z, ts, [r[6] for r in torso_spec]))
        t_rings.append(ellipse_ring(0.0, cy, float(z), rx, ry, n=64, belly_bulge=bl, love_handle=lh, sq_exp=sq))
    m_torso = loft_closed_rings(t_rings)

    # 2. LEFT & RIGHT SHOULDERS + DELTOIDS + ARMS (slightly abducted ~10 deg natural relaxed stance!)
    #    Bideltoid outer breadth = ~492 mm -> outer right deltoid sits at X = -246 mm!
    #    Acromion height = 1438 mm, arm hangs down to wrist at Z = 875 mm!
    def build_arm(side: float) -> manifold3d.Manifold:
        # side = -1.0 (Right arm, -X) or +1.0 (Left arm, +X)
        # (z, cx_abs, cy, rx_lat, ry_ap)
        arm_spec = [
            (1446.0, 182.0,  6.0, 28.0, 34.0), # acromion top cap
            (1432.0, 192.0,  5.0, 50.0, 58.0), # upper deltoid dome
            (1395.0, 194.0,  4.0, 58.0, 69.0), # peak deltoid muscle (outer X = 194+58 = 252mm -> bideltoid ~500mm, AP = 138mm!)
            (1345.0, 197.0,  3.0, 56.0, 65.0), # lower deltoid insertion
            (1275.0, 206.0,  2.0, 54.0, 59.0), # mid bicep (108 x 118 mm -> ~356mm = 14.0" circum!)
            (1185.0, 218.0,  0.0, 50.0, 53.0), # distal bicep
            (1135.0, 224.0,  2.0, 47.0, 46.0), # elbow
            (1055.0, 232.0, -6.0, 48.0, 44.0), # upper forearm (~300mm circum)
            ( 975.0, 240.0,-16.0, 41.0, 36.0), # mid forearm
            ( 880.0, 248.0,-26.0, 32.5, 23.0), # wrist crease
            ( 815.0, 252.0,-32.0, 38.0, 24.0), # hand/fist
        ]
        zs = np.array([a[0] for a in arm_spec])
        a_rings = []
        for z in np.linspace(zs[-1], zs[0], 56):
            cx = side * float(np.interp(z, zs[::-1], [a[1] for a in arm_spec[::-1]]))
            cy = float(np.interp(z, zs[::-1], [a[2] for a in arm_spec[::-1]]))
            rx = float(np.interp(z, zs[::-1], [a[3] for a in arm_spec[::-1]]))
            ry = float(np.interp(z, zs[::-1], [a[4] for a in arm_spec[::-1]]))
            a_rings.append(ellipse_ring(cx, cy, float(z), rx, ry, n=56, sq_exp=2.05))
        return loft_closed_rings(a_rings)

    m_arm_r = build_arm(-1.0)
    m_arm_l = build_arm(+1.0)
    m_body = m_torso + m_arm_r + m_arm_l

    # 3. Extract Right Shoulder + Upper Torso Crop rotated into Canonical Pauldron Frame:
    #    In world body coords: Right outer deltoid faces -X, Anterior faces -Y, Posterior faces +Y, Up is +Z.
    #    Rotate +90 deg around +Z: (x, y, z) -> (-y, x, z)  ==>
    #       - Old -X (outer lateral deltoid) -> New -Y (pauldron outer crest!)
    #       - Old +X (medial toward neck)    -> New +Y (pauldron open inner pocket!)
    #       - Old -Y (anterior/chest)        -> New +X
    #       - Old +Y (posterior/back)        -> New -X
    #    Crop right side (old X <= -40 mm, Z in [1180..1530 mm]) and shift so mid-deltoid is centered nicely!
    crop_box = manifold3d.Manifold.cube([320.0, 320.0, 360.0], False).translate((-340.0, -160.0, 1185.0))
    m_sh_world = m_body ^ crop_box
    # Rotate +90 deg around Z: [0,-1,0; 1,0,0; 0,0,1], then shift so shoulder center sits at (X=0, Y_outer_deltoid=-58, Z_mid_bicep=0)
    mesh_sh = m_sh_world.to_mesh()
    vs = np.asarray(mesh_sh.vert_properties[:, :3], dtype=np.float64)
    fs = np.asarray(mesh_sh.tri_verts, dtype=np.int64)
    vs_rot = np.column_stack([-vs[:, 1], vs[:, 0], vs[:, 2]])
    # Center X around deltoid AP center (old cy ~ 4 -> new cx ~ -4), shift Z so Z=1185 -> 0, shift Y so outer deltoid min Y = -60
    vs_rot[:, 0] -= float(np.median(vs_rot[vs_rot[:, 2] > 1340, 0]))
    vs_rot[:, 1] -= float(vs_rot[:, 1].min()) + 60.0  # outer deltoid sits at Y = -60 mm!
    vs_rot[:, 2] -= 1185.0  # Z=0 mid bicep, Z=210 deltoid peak, Z=261 acromion top!
    tm_sh = trimesh.Trimesh(vertices=vs_rot, faces=fs, process=True)
    m_shoulder = manifold3d.Manifold(
        manifold3d.Mesh(np.asarray(tm_sh.vertices, np.float32), np.asarray(tm_sh.faces, np.uint32))
    )
    return m_body, m_shoulder


def export_m(m: manifold3d.Manifold, out_p: Path) -> None:
    mo = m.to_mesh()
    tm = trimesh.Trimesh(
        vertices=np.asarray(mo.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mo.tri_verts, dtype=np.int64),
        process=True,
    )
    out_p.parent.mkdir(parents=True, exist_ok=True)
    tm.export(out_p)
    sp = tm.bounds[1] - tm.bounds[0]
    print(f"Exported {out_p.name}: {len(tm.faces):,} tris | span=({sp[0]:.1f}, {sp[1]:.1f}, {sp[2]:.1f}) mm | wt={tm.is_watertight}")


def main() -> None:
    local_dir = Path(r"c:\P\CosplayDad3D\assets\mannequins")
    drive_dir = path_config.find_drive_root() / "00_Shared_Assets" / "Mannequins"

    m_forearm = build_forearm_canonical()
    m_body, m_shoulder = build_upper_body_and_shoulder()

    outputs = [
        (m_body, "Adult_Male_5ft9_195lb_UpperBody_mm.stl"),
        (m_forearm, "Adult_Male_5ft9_195lb_Forearm_Right_mm.stl"),
        (m_shoulder, "Adult_Male_5ft9_195lb_Shoulder_Right_mm.stl"),
    ]
    for m, name in outputs:
        lp = local_dir / name
        export_m(m, lp)
        if drive_dir.exists():
            shutil.copy2(lp, drive_dir / name)
            print(f"  Synced -> {drive_dir / name}")


if __name__ == "__main__":
    main()
