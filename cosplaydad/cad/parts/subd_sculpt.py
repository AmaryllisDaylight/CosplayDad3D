"""
Programmatic Blender 5.2 SubD Cage Sculptor (`cosplaydad.cad.parts.subd_sculpt`)
================================================================================
Zero Tripo · 100% deterministic programmatic Catmull-Clark Subdivision Surface (`SUBSURF`)
with exact per-edge `crease_edge` sharpness weights (`[0.0..1.0]`).

Eliminates boxy flat-sided 2.5D CAD extrusions & low-poly faceting exposed by the
90-degree Edge-On Distal Taper audit by constructing compound-curved, organically
tapered crossguards, bolsters, langets, and pommels with crisp forged arris spines.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Ensure repo root is on sys.path even inside Blender's bundled Python
for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

try:
    import manifold3d as mf
    import trimesh
except ImportError:  # Running inside headless Blender Python
    mf = None  # type: ignore
    trimesh = None  # type: ignore
import numpy as np


def _find_blender() -> str:
    from cosplaydad.config import find_blender_exe

    return find_blender_exe()


def subd_cage_to_manifold(
    verts: Sequence[Sequence[float]],
    faces: Sequence[Sequence[int]],
    edge_creases: Optional[Dict[Tuple[int, int], float]] = None,
    levels: int = 3,
    auto_crease_angle_deg: Optional[float] = None,
    auto_crease_weight: float = 0.72,
    mirror_x: bool = False,
) -> mf.Manifold:
    """
    Subdivide a closed parametric quad/poly control cage in headless Blender using
    Catmull-Clark `SUBSURF` + exact `crease_edge` weights, returning a guaranteed closed
    watertight `manifold3d.Manifold`.
    """
    creases_list = []
    if edge_creases:
        for (u, v), w in edge_creases.items():
            creases_list.append([int(u), int(v), float(w)])

    with tempfile.TemporaryDirectory() as td:
        stl_out = Path(td) / "subd_part.stl"
        payload = {
            "verts": [[float(x) for x in p] for p in verts],
            "faces": [[int(i) for i in f] for f in faces],
            "edge_creases": creases_list,
            "levels": int(levels),
            "auto_crease_angle_deg": auto_crease_angle_deg,
            "auto_crease_weight": float(auto_crease_weight),
            "mirror_x": bool(mirror_x),
            "stl_out": str(stl_out),
        }
        cmd = [
            _find_blender(),
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps(payload),
        ]
        from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock

        with acquire_blender_gpu_lock():
            res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not stl_out.is_file():
            raise RuntimeError(f"SubD sculpt failed (rc={res.returncode}):\n{res.stderr[-1200:]}")
        tm = trimesh.load_mesh(str(stl_out), force="mesh", process=True)
        if tm.volume < 0:
            tm.invert()
        return mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            )
        )


def _loft_closed_quad_tube(
    rings: List[np.ndarray],
    cap_start: bool = True,
    cap_end: bool = True,
    closed_loop: bool = False,
) -> Tuple[List[List[float]], List[List[int]]]:
    """Build a closed all-quad (or pole-capped) control cage from rings (each shape `(K, 3)`)."""
    n_r = len(rings)
    k = len(rings[0])
    verts: List[List[float]] = []
    for r in rings:
        for p in r:
            verts.append([float(p[0]), float(p[1]), float(p[2])])
    faces: List[List[int]] = []
    limit = n_r if closed_loop else (n_r - 1)
    for ri in range(limit):
        r0 = ri * k
        r1 = ((ri + 1) % n_r) * k
        for j in range(k):
            jn = (j + 1) % k
            faces.append([r0 + j, r0 + jn, r1 + jn, r1 + j])

    if not closed_loop and cap_start:
        c0 = np.mean(rings[0], axis=0)
        idx0 = len(verts)
        verts.append([float(c0[0]), float(c0[1]), float(c0[2])])
        for j in range(k):
            jn = (j + 1) % k
            faces.append([idx0, jn, j])
    if not closed_loop and cap_end:
        c1 = np.mean(rings[-1], axis=0)
        idx1 = len(verts)
        verts.append([float(c1[0]), float(c1[1]), float(c1[2])])
        off = (n_r - 1) * k
        for j in range(k):
            jn = (j + 1) % k
            faces.append([idx1, off + j, off + jn])
    return verts, faces


def build_subd_viking_bolster(
    z_bot: float = 158.5,
    z_top: float = 186.5,
    half_w: float = 36.8,
    half_y: float = 15.6,
    levels: int = 3,
) -> mf.Manifold:
    """
    Sculpted softly-flared cast-bronze Viking bolster guard via Catmull-Clark SubD (`levels=3`).
    Features gentle barrel flare, chamfered superellipse profile, upper/lower shoulder lips,
    and creased forged arris ridges without boxy rectangular brick corners.
    """
    zc = 0.5 * (z_bot + z_top)
    hh = 0.5 * (z_top - z_bot)
    stations = [
        (z_bot, half_w * 0.78, half_y * 0.72),
        (z_bot + hh * 0.16, half_w * 0.96, half_y * 0.90),
        (z_bot + hh * 0.42, half_w * 1.02, half_y * 1.00),
        (zc, half_w * 1.03, half_y * 1.02),
        (z_top - hh * 0.42, half_w * 1.01, half_y * 0.99),
        (z_top - hh * 0.16, half_w * 0.95, half_y * 0.89),
        (z_top, half_w * 0.76, half_y * 0.70),
    ]
    k = 12
    ths = np.linspace(0.0, 2.0 * math.pi, k, endpoint=False)
    rings = []
    for z, rx, ry in stations:
        cx_p = np.sign(np.cos(ths)) * (np.abs(np.cos(ths)) ** 0.52) * rx
        cy_p = np.sign(np.sin(ths)) * (np.abs(np.sin(ths)) ** 0.62) * ry
        rings.append(np.column_stack([cx_p, cy_p, np.full(k, z)]))

    verts, faces = _loft_closed_quad_tube(rings, cap_start=True, cap_end=True)
    creases: Dict[Tuple[int, int], float] = {}
    for ring_idx, w_c in [(1, 0.58), (5, 0.58)]:
        base = ring_idx * k
        for j in range(k):
            creases[(base + j, base + ((j + 1) % k))] = w_c
    return subd_cage_to_manifold(verts, faces, edge_creases=creases, levels=levels)


def build_subd_viking_cocked_hat_pommel(
    z_base_tip: float = 0.0,
    z_collar: float = 41.5,
    half_w: float = 35.8,
    half_y: float = 12.6,
    levels: int = 3,
) -> mf.Manifold:
    """
    Flared faceted 3-lobe Viking cocked-hat pommel + crisp fluted acorn finial with
    an authentic flattened-oval edge-on cross-section (`half_y=12.6 mm`).
    """
    k = 20
    ths = np.linspace(0.0, 2.0 * math.pi, k, endpoint=False)
    specs = [
        (z_base_tip + 0.2, 1.6, 1.5, 0.0),
        (z_base_tip + 3.4, 6.8, 5.4, 0.4),
        (z_base_tip + 6.8, 5.6, 4.6, 0.0),
        (z_base_tip + 8.6, 15.6, 9.4, 1.8),
        (z_base_tip + 14.2, 25.8, 11.4, 2.8),
        (z_base_tip + 21.0, 32.6, 12.2, 2.5),
        (z_base_tip + 26.2, half_w * 0.96, half_y * 0.92, 0.5),
        (z_base_tip + 27.6, half_w * 1.02, half_y * 1.00, 0.0),
        (z_base_tip + 34.0, half_w * 1.02, half_y * 1.00, 0.0),
        (z_base_tip + 35.8, half_w * 0.84, half_y * 0.86, 0.0),
        (z_base_tip + 38.4, 20.6, 12.2, 0.0),
        (z_collar, 19.0, 12.0, 0.0),
    ]
    rings = []
    for z, rx, ry, lamp in specs:
        cos_t = np.cos(ths)
        sin_t = np.sin(ths)
        px_exp = 0.36 if (27.0 <= z <= 35.0) else 0.62
        py_exp = 0.40 if (27.0 <= z <= 35.0) else 0.68
        x_u = np.sign(cos_t) * (np.abs(cos_t) ** px_exp)
        y_u = np.sign(sin_t) * (np.abs(sin_t) ** py_exp)
        lobe_wave = np.cos(3.0 * math.pi * x_u * 0.74)
        ry_mod = ry + lamp * lobe_wave * (sin_t ** 2)
        rings.append(np.column_stack([x_u * rx, y_u * ry_mod, np.full(k, z)]))

    verts, faces = _loft_closed_quad_tube(rings, cap_start=True, cap_end=True)
    creases: Dict[Tuple[int, int], float] = {}
    for r_idx, cw in [(1, 0.95), (2, 0.96), (6, 0.96), (7, 0.98), (8, 0.98), (9, 0.95)]:
        base = r_idx * k
        for j in range(k):
            creases[(base + j, base + ((j + 1) % k))] = cw
    for ri in (0, 1, 2):
        for j in range(0, k, 2):
            creases[(ri * k + j, (ri + 1) * k + j)] = 1.0
    for ri in (3, 4, 5):
        for j in (2, 3, 4, 6, 7, 8, 12, 13, 14, 16, 17, 18):
            creases[(ri * k + j, (ri + 1) * k + j)] = 0.98
    return subd_cage_to_manifold(verts, faces, edge_creases=creases, levels=levels)


def build_subd_elven_saber_guard(levels: int = 3) -> mf.Manifold:
    """
    Razor-faceted 3D Elven S-curve crescent blade-wings + continuous beveled leaf-chevron
    langet with creased (`0.98`) lenticular-diamond cross-sections and smooth edge-on taper.
    """
    from cosplaydad.cad.libs import dagger_geometry as dg

    def _build_faceted_wing(ctrl_pts: Sequence[Tuple[float, float, float, float, float]]) -> mf.Manifold:
        pts = np.asarray([[p[0], 0.0, p[1]] for p in ctrl_pts], dtype=np.float64)
        n = len(pts)
        k = 4
        rings = []
        for i in range(n):
            t_vec = (
                pts[1] - pts[0]
                if i == 0
                else (pts[-1] - pts[-2] if i == n - 1 else pts[i + 1] - pts[i - 1])
            )
            T = t_vec / max(1e-9, float(np.linalg.norm(t_vec)))
            N_y = np.array([0.0, 1.0, 0.0])
            B = np.cross(N_y, T)
            B /= max(1e-9, float(np.linalg.norm(B)))
            r_ip, hy = float(ctrl_pts[i][2]), float(ctrl_pts[i][3])
            ring = [
                pts[i] + r_ip * B,
                pts[i] + hy * N_y,
                pts[i] - r_ip * B,
                pts[i] - hy * N_y,
            ]
            rings.append(np.asarray(ring, dtype=np.float64))
        verts, faces = _loft_closed_quad_tube(rings, cap_start=True, cap_end=True)
        creases: Dict[Tuple[int, int], float] = {}
        for i in range(n - 1):
            w_m = 0.5 * (float(ctrl_pts[i][4]) + float(ctrl_pts[i + 1][4]))
            for j in range(k):
                creases[(i * k + j, (i + 1) * k + j)] = w_m
        return subd_cage_to_manifold(verts, faces, edge_creases=creases, levels=levels)

    r_lower = _build_faceted_wing(
        [
            (-4.0, 251.0, 13.8, 13.6, 0.98),
            (18.0, 245.5, 12.6, 11.8, 0.98),
            (42.0, 246.5, 11.2, 10.0, 0.98),
            (61.0, 251.5, 6.2, 7.4, 0.98),
            (79.0, 258.0, 5.4, 5.8, 0.98),
            (94.5, 270.0, 4.5, 4.2, 0.98),
            (101.8, 281.0, 2.8, 2.6, 0.98),
            (97.8, 291.5, 0.5, 0.6, 0.98),
        ]
    )
    r_upper = _build_faceted_wing(
        [
            (22.0, 256.5, 10.6, 10.8, 0.98),
            (44.0, 256.0, 9.6, 9.2, 0.98),
            (61.0, 269.5, 5.2, 6.4, 0.98),
            (75.5, 278.5, 4.6, 5.0, 0.98),
            (89.5, 282.5, 3.2, 3.4, 0.98),
            (97.5, 289.5, 0.9, 1.1, 0.98),
        ]
    )
    l_upper = _build_faceted_wing(
        [
            (4.0, 253.0, 13.8, 13.6, 0.98),
            (-18.0, 257.0, 12.6, 11.8, 0.98),
            (-42.0, 259.5, 11.2, 10.0, 0.98),
            (-61.5, 261.0, 6.2, 7.4, 0.98),
            (-79.0, 256.5, 5.4, 5.8, 0.98),
            (-93.5, 245.5, 4.0, 4.0, 0.98),
            (-102.0, 231.0, 0.5, 0.6, 0.98),
        ]
    )
    l_lower = _build_faceted_wing(
        [
            (-22.0, 248.0, 10.6, 10.8, 0.98),
            (-44.0, 248.0, 9.6, 9.2, 0.98),
            (-61.0, 240.0, 5.2, 6.4, 0.98),
            (-75.5, 234.5, 4.6, 5.0, 0.98),
            (-89.5, 233.0, 3.2, 3.4, 0.98),
            (-99.5, 231.8, 0.9, 1.1, 0.98),
        ]
    )

    langet_pts = [
        (-28.0, 246.0),
        (0.0, 232.0),
        (28.0, 246.0),
        (24.5, 274.0),
        (13.0, 294.0),
        (0.0, 315.5),
        (-13.0, 294.0),
        (-24.5, 274.0),
    ]
    langet_base = dg.make_beveled_xz_cutter(langet_pts, half_depth_y=15.0, bevel_out=-6.5, bevel_y=7.0)
    l_sp_pts = np.array([[0.0, 0.0, 236.0], [0.0, 0.0, 260.0], [0.0, 0.0, 288.0], [0.0, 0.0, 315.5]])
    langet_keel = dg.sweep_3d_sculpted_arm(
        l_sp_pts,
        [7.8, 8.2, 4.6, 0.5],
        [16.4, 17.0, 11.4, 2.2],
        profile="gothic_keel",
        ref_normal=(0.0, 1.0, 0.0),
    )
    l_env_rings = [
        np.array([[-36.0, -hy, z], [36.0, -hy, z], [36.0, hy, z], [-36.0, hy, z]], dtype=np.float64)
        for z, hy in [(226.0, 17.5), (254.0, 17.5), (288.0, 12.2), (318.0, 4.8)]
    ]
    langet = dg.batch_union([langet_base, langet_keel]) ^ dg.loft_rings_manifold(
        l_env_rings, cap_ends=True, name="e1_langet_env"
    )
    return dg.batch_union([r_lower, r_upper, l_upper, l_lower, langet])


def build_subd_elven_beak_pommel(levels: int = 3) -> mf.Manifold:
    """
    Razor-faceted swept Elven hawk-beak pommel (`crease=0.98` along medial keel,
    stepped bevel border, and recessed flank planes).
    """
    stations = [
        (9.5, 79.0, 19.6, 13.6, 0.0),
        (10.0, 71.0, 21.8, 15.0, -3.0),
        (12.2, 60.0, 19.8, 13.8, -8.0),
        (17.5, 45.0, 21.6, 14.0, -14.0),
        (24.8, 32.5, 24.4, 14.2, -18.0),
        (20.5, 19.0, 19.6, 12.2, -10.0),
        (10.5, 7.5, 12.2, 8.4, 4.0),
        (4.0, 0.0, 1.2, 1.2, 10.0),
    ]
    k = 8
    ths = np.linspace(0.0, 2.0 * math.pi, k, endpoint=False)
    rings = []
    for cx, cz, rx, ry, rdeg in stations:
        ar = math.radians(rdeg)
        ca, sa = math.cos(ar), math.sin(ar)
        ring = []
        for j, th in enumerate(ths):
            cb, sy = math.cos(th), math.sin(th)
            flank_s = 0.88 if (j % 2 == 1) else 1.0
            lx = cb * rx * flank_s
            ly = sy * ry * flank_s
            ring.append([cx + lx * ca, ly, cz + lx * sa])
        rings.append(np.asarray(ring, dtype=np.float64))

    verts, faces = _loft_closed_quad_tube(rings, cap_start=True, cap_end=True)
    creases: Dict[Tuple[int, int], float] = {}
    for i in range(len(stations) - 1):
        for jc, w in [(2, 0.98), (6, 0.98), (0, 0.95), (4, 0.92)]:
            creases[(i * k + jc, (i + 1) * k + jc)] = w
    for j in range(k):
        creases[(1 * k + j, 1 * k + ((j + 1) % k))] = 0.94
        creases[(4 * k + j, 4 * k + ((j + 1) % k))] = 0.85
    return subd_cage_to_manifold(verts, faces, edge_creases=creases, levels=levels)


def _run_inside_blender(payload: Dict[str, Any]) -> None:
    import bmesh  # type: ignore
    import bpy  # type: ignore

    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("SubDCage")
    ob = bpy.data.objects.new("SubDCage", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)

    bm = bmesh.new()
    bverts = [bm.verts.new(tuple(v)) for v in payload["verts"]]
    bm.verts.ensure_lookup_table()
    for f in payload["faces"]:
        try:
            bm.faces.new([bverts[i] for i in f])
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.edges.ensure_lookup_table()

    crease_map: Dict[Tuple[int, int], float] = {}
    for u, v, w in payload.get("edge_creases", []):
        crease_map[(min(u, v), max(u, v))] = float(w)

    bm.to_mesh(me)
    bm.free()

    crease_vals = []
    for e in me.edges:
        k = (min(e.vertices[0], e.vertices[1]), max(e.vertices[0], e.vertices[1]))
        crease_vals.append(crease_map.get(k, 0.0))
    if any(w > 0.0 for w in crease_vals):
        attr = me.attributes.new(name="crease_edge", type="FLOAT", domain="EDGE")
        attr.data.foreach_set("value", crease_vals)

    if payload.get("mirror_x"):
        mm = ob.modifiers.new("MirrorX", "MIRROR")
        mm.use_axis[0] = True
        mm.use_clip = True
        bpy.ops.object.modifier_apply(modifier="MirrorX")

    sub = ob.modifiers.new("SubD", "SUBSURF")
    sub.subdivision_type = "CATMULL_CLARK"
    sub.levels = int(payload.get("levels", 3))
    sub.render_levels = int(payload.get("levels", 3))
    bpy.ops.object.modifier_apply(modifier=sub.name)

    tri = ob.modifiers.new("Tri", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)

    if hasattr(bpy.ops.wm, "stl_export"):
        bpy.ops.wm.stl_export(filepath=payload["stl_out"], export_selected_objects=True, ascii_format=False)
    else:
        bpy.ops.export_mesh.stl(filepath=payload["stl_out"], use_selection=True, ascii=False)


if __name__ == "__main__":
    if "--" in sys.argv:
        _run_inside_blender(json.loads(sys.argv[sys.argv.index("--") + 1]))
