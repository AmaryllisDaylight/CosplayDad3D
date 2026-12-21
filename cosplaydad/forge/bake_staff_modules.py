"""
Bake Lightweight Web `.glb` Modules for the Interactive `MW_42` EmberCore Staff Builder
=======================================================================================
Strictly READ-ONLY extraction of 16 real studio-graded `MW_42` 250 mm modular shafts
(`V4–V16` labs), the real `V13` Urnes Halo Crown Finial & Forged Ferrule Pommel, plus
5 watertight programmatic sculptural Finials and 2 extra Pommels -> compact `< 140 KB`
Y-up meter `.glb` modules anchored strictly at `Y = 0.000 m` for seamless 60 FPS stacking
in `@CosplayDad3D Forge` (`pwa_public/forge_assets/staff_modules/`).

Run:
    .venv\\Scripts\\python.exe -m cosplaydad.forge.bake_staff_modules
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.config import find_drive_root

WS = Path(__file__).resolve().parents[2]
OUT_DIR = WS / "pwa_public" / "forge_assets" / "staff_modules"
CATALOG_PATH = WS / "pwa_public" / "forge_assets" / "forge_catalog.json"


# 16 Real Studio-Graded MW_42 250 mm Modular EmberCore Shafts (Strictly Read-Only Sources!)
REAL_SHAFT_SPECS: List[Dict[str, Any]] = [
    {
        "id": "v15_cologne_buttress",
        "label": "V15 Cologne Flying Buttress",
        "genre": "Gothic",
        "badge": "V15",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V15_Gothic_Cathedral_Tracery_Lab/V15_04_Cologne_FlyingButtress_R5.stl",
        "tris": 6400,
    },
    {
        "id": "v15_notredame_rose",
        "label": "V15 Notre-Dame Rose Tracery",
        "genre": "Gothic",
        "badge": "V15",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V15_Gothic_Cathedral_Tracery_Lab/V15_01_NotreDame_RoseTracery_R5.stl",
        "tris": 6400,
    },
    {
        "id": "v6_carian_spire",
        "label": "V6 Carian Imperial Spire",
        "genre": "Gothic",
        "badge": "V6",
        "grip_safe": False,
        "role": "focal",
        "rel_path": "V6_Beyond_NextLevel_Lab/V6_02_Carian_Imperial_Spire_R2.stl",
        "tris": 6400,
    },
    {
        "id": "v6_drake_furnace",
        "label": "V6 DrakeKnight Furnace Plate",
        "genre": "Draconic",
        "badge": "V6",
        "grip_safe": False,
        "role": "focal",
        "rel_path": "V6_Beyond_NextLevel_Lab/V6_03_DrakeKnight_Furnace_Plate_R2.stl",
        "tris": 6400,
    },
    {
        "id": "v7_kinetic_orrery",
        "label": "V7 Kinetic Spinning Orrery",
        "genre": "Arcane",
        "badge": "V7",
        "grip_safe": False,
        "role": "focal",
        "rel_path": "V7_NextFrontier_Lab/V7_01_Kinetic_Spinning_Orrery_R2.stl",
        "tris": 6400,
    },
    {
        "id": "v7_crystal_shrine",
        "label": "V7 Suspended Crystal Shrine",
        "genre": "Arcane",
        "badge": "V7",
        "grip_safe": False,
        "role": "focal",
        "rel_path": "V7_NextFrontier_Lab/V7_02_Suspended_Crystal_Shrine_R2.stl",
        "tris": 6400,
    },
    {
        "id": "v7_anorlondo_belfry",
        "label": "V7 Anor Londo Triple Belfry",
        "genre": "Gothic",
        "badge": "V7",
        "grip_safe": False,
        "role": "focal",
        "rel_path": "V7_NextFrontier_Lab/V7_05_AnorLondo_TripleLayer_Belfry_R2.stl",
        "tris": 6400,
    },
    {
        "id": "v13_yggdrasil_roots",
        "label": "V13 Norse Yggdrasil Roots",
        "genre": "Norse",
        "badge": "V13",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V13_Norse_Knotwork_Forge_Lab/V13_03_Yggdrasil_Roots_R4.stl",
        "tris": 6200,
    },
    {
        "id": "v13_urnes_serpent",
        "label": "V13 Norse Urnes Serpent",
        "genre": "Norse",
        "badge": "V13",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V13_Norse_Knotwork_Forge_Lab/V13_05_Urnes_Serpent_R4.stl",
        "tris": 6200,
    },
    {
        "id": "v12_prague_orloj",
        "label": "V12 Prague Orloj Clockwork",
        "genre": "Clockwork",
        "badge": "V12",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V12_Clockwork_Masterwork_Lab/V12_04_Prague_Orloj_R4.stl",
        "tris": 6200,
    },
    {
        "id": "v12_breguet_tourbillon",
        "label": "V12 Breguet Tourbillon",
        "genre": "Clockwork",
        "badge": "V12",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V12_Clockwork_Masterwork_Lab/V12_01_Breguet_Tourbillon_R4.stl",
        "tris": 6200,
    },
    {
        "id": "v14_hyperion_railgun",
        "label": "V14 Sci-Fi Hyperion Railgun",
        "genre": "Sci-Fi",
        "badge": "V14",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V14_SciFi_Mecha_Cyberpunk_Lab/V14_05_Hyperion_HexRailgun_R5.stl",
        "tris": 6200,
    },
    {
        "id": "v14_valkyrie_truss",
        "label": "V14 Sci-Fi Valkyrie ExoTruss",
        "genre": "Sci-Fi",
        "badge": "V14",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V14_SciFi_Mecha_Cyberpunk_Lab/V14_06_Valkyrie_ExoTruss_R5.stl",
        "tris": 6200,
    },
    {
        "id": "v16_asanoha_kumiko",
        "label": "V16 Japanese Asanoha Kumiko",
        "genre": "Shrine",
        "badge": "V16",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V16_Japanese_Kumiko_Samurai_Lab/V16_01_Asanoha_Kumiko_R3.stl",
        "tris": 6200,
    },
    {
        "id": "v9_rd_coral",
        "label": "V9 Bio-Coral Morphogenesis",
        "genre": "Organic",
        "badge": "V9",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V9_Organic_Morphogenesis_Lab/V9_01_ReactionDiffusion_Coral_R4.stl",
        "tris": 6200,
    },
    {
        "id": "v4_celtic_knot",
        "label": "V4 Celtic Octagonal Knot",
        "genre": "Celtic",
        "badge": "V4",
        "grip_safe": True,
        "role": "both",
        "rel_path": "V4_Living_Bronze_250mm_7Pack/MW42_V4_Shaft_04_Celtic_Knotwork_Octagonal_250mm.stl",
        "tris": 6200,
    },
]


def _decimate(tm: trimesh.Trimesh, target_tris: int) -> trimesh.Trimesh:
    if len(tm.faces) <= target_tris:
        return tm
    try:
        import pymeshlab  # type: ignore

        ms = pymeshlab.MeshSet()
        ms.add_mesh(pymeshlab.Mesh(np.asarray(tm.vertices, dtype=np.float64), np.asarray(tm.faces, dtype=np.int32)))
        ms.meshing_decimation_quadric_edge_collapse(
            targetfacenum=int(target_tris),
            preserveboundary=False,
            preservenormal=True,
            preservetopology=False,
        )
        cm = ms.current_mesh()
        return trimesh.Trimesh(vertices=cm.vertex_matrix(), faces=cm.face_matrix(), process=True)
    except Exception:
        return tm


def _manifold_to_trimesh(m: mf.Manifold) -> trimesh.Trimesh:
    mo = m.to_mesh()
    tm = trimesh.Trimesh(
        vertices=np.asarray(mo.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mo.tri_verts, dtype=np.int64),
        process=True,
    )
    if len(tm.faces) > 0 and tm.volume < 0:
        tm.invert()
    return tm


def _export_zup_mm_to_yup_glb(
    layers: Dict[str, Tuple[trimesh.Trimesh, List[int]]],
    out_glb: Path,
    anchor_z_min: bool = True,
) -> Dict[str, Any]:
    """
    Convert Z-up mm trimesh layer(s) into Y-up meter `.glb` centered on X/Y=0
    with bottom resting strictly at Y=0.000 m (for exact modular stacking!).
    """
    all_v = np.vstack([tm.vertices for tm, _ in layers.values() if len(tm.vertices) > 0])
    cx = 0.5 * (all_v[:, 0].min() + all_v[:, 0].max())
    cy = 0.5 * (all_v[:, 1].min() + all_v[:, 1].max())
    z0 = float(all_v[:, 2].min()) if anchor_z_min else 0.0
    height_mm = float(all_v[:, 2].max() - z0)
    span_x = float(all_v[:, 0].max() - all_v[:, 0].min())
    span_y = float(all_v[:, 1].max() - all_v[:, 1].min())

    scene = trimesh.Scene()
    total_tris = 0
    for lname, (tm, rgba) in layers.items():
        v = np.asarray(tm.vertices, dtype=np.float64) - np.array([cx, cy, z0])
        tm_g = trimesh.Trimesh(
            vertices=np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]) * 0.001,
            faces=np.asarray(tm.faces, dtype=np.int64),
            process=False,
        )
        is_glow = "diffuser" in lname.lower() or "crystal" in lname.lower()
        mat = trimesh.visual.material.PBRMaterial(
            name=f"mat_{lname}",
            baseColorFactor=[rgba[0] / 255.0, rgba[1] / 255.0, rgba[2] / 255.0, rgba[3] / 255.0],
            metallicFactor=0.05 if is_glow else 0.72,
            roughnessFactor=0.22 if is_glow else 0.34,
            emissiveFactor=[rgba[0] / 255.0 * 0.9, rgba[1] / 255.0 * 0.65, rgba[2] / 255.0 * 0.25] if is_glow else [0.0, 0.0, 0.0],
            alphaMode="BLEND" if rgba[3] < 250 else "OPAQUE",
        )
        tm_g.visual = trimesh.visual.TextureVisuals(material=mat)
        scene.add_geometry(tm_g, node_name=lname, geom_name=lname)
        total_tris += len(tm_g.faces)

    out_glb.parent.mkdir(parents=True, exist_ok=True)
    scene.export(str(out_glb), file_type="glb")
    return {
        "height_mm": round(height_mm, 1),
        "diameter_mm": round(max(span_x, span_y), 1),
        "tris": total_tris,
        "bytes": out_glb.stat().st_size,
    }


def _sweep_tube(pts: np.ndarray, radii: np.ndarray, segs: int = 12) -> mf.Manifold:
    """Swept closed watertight 3D tube along a polyline `pts` (N,3) with varying `radii` (N,)."""
    n = len(pts)
    tangents = np.zeros_like(pts)
    tangents[0] = pts[1] - pts[0]
    tangents[-1] = pts[-1] - pts[-2]
    if n > 2:
        tangents[1:-1] = pts[2:] - pts[:-2]
    tangents /= np.maximum(1e-8, np.linalg.norm(tangents, axis=1, keepdims=True))

    # Parallel transport frame
    up_ref = np.array([0.0, 0.0, 1.0])
    if abs(np.dot(tangents[0], up_ref)) > 0.92:
        up_ref = np.array([1.0, 0.0, 0.0])
    n0 = np.cross(tangents[0], up_ref)
    n0 /= np.linalg.norm(n0)
    b0 = np.cross(tangents[0], n0)

    rings = []
    cur_n, cur_b = n0, b0
    ang = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    for i in range(n):
        if i > 0:
            v_n = cur_n - np.dot(cur_n, tangents[i]) * tangents[i]
            ln = np.linalg.norm(v_n)
            if ln > 1e-6:
                cur_n = v_n / ln
            cur_b = np.cross(tangents[i], cur_n)
        ring = pts[i][None, :] + radii[i] * (ca[:, None] * cur_n[None, :] + sa[:, None] * cur_b[None, :])
        rings.append(ring)

    verts = np.vstack(rings)
    # Add start & end cap centers
    c_start = pts[0].reshape(1, 3)
    c_end = pts[-1].reshape(1, 3)
    i_start = len(verts)
    i_end = len(verts) + 1
    verts = np.vstack([verts, c_start, c_end])

    faces = []
    for i in range(n - 1):
        r0 = i * segs
        r1 = (i + 1) * segs
        for j in range(segs):
            jn = (j + 1) % segs
            faces.append([r0 + j, r0 + jn, r1 + jn])
            faces.append([r0 + j, r1 + jn, r1 + j])
    for j in range(segs):
        jn = (j + 1) % segs
        faces.append([i_start, jn, j])
        r_last = (n - 1) * segs
        faces.append([i_end, r_last + j, r_last + jn])

    tm = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces, dtype=np.int64), process=True)
    if tm.volume < 0:
        tm.invert()
    return mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )


def _octa_crystal(rx: float, ry: float, rz: float, z_center: float) -> mf.Manifold:
    """Faceted 8-sided arcane crystal gem (for glowing EmberCore finials!)."""
    top = mf.Manifold.cylinder(rz, rx, 1.2, 8, False).translate([0.0, 0.0, z_center])
    bot = mf.Manifold.cylinder(rz * 0.78, 1.2, rx, 8, False).translate([0.0, 0.0, z_center - rz * 0.78])
    return (top + bot).scale([1.0, ry / max(1e-4, rx), 1.0])


def _finial_cathedral_lantern() -> Dict[str, Tuple[trimesh.Trimesh, List[int]]]:
    """Soaring 6-rib Gothic Cathedral Lancet Crown Spire with floating EmberCore crystal."""
    parts = []
    # Flared gothic collar socket (matches MW_42 Ø60 mm shaft)
    parts.append(mf.Manifold.cylinder(28.0, 31.5, 42.0, 36, False))
    parts.append(mf.Manifold.cylinder(10.0, 44.0, 38.0, 36, False).translate([0, 0, 26.0]))
    # 6 sweeping pointed Gothic lancet flying-buttress arches converging to a tall spire
    for k in range(6):
        ang = 2.0 * math.pi * k / 6.0
        ts = np.linspace(0.0, 1.0, 20)
        # Bowed gothic ogee profile: flares out to R=76 mm then pinches sharply to spire tip!
        r = 35.0 + 46.0 * np.sin(ts * math.pi) ** 0.85 * (1.0 - 0.35 * ts) - 24.0 * (ts ** 2.6)
        z = 26.0 + 245.0 * ts
        pts = np.column_stack([r * math.cos(ang), r * math.sin(ang), z])
        rad = 6.2 * (1.0 - 0.45 * ts) + 1.8 * np.sin(ts * math.pi)
        parts.append(_sweep_tube(pts, rad, segs=10))
        # Outer gothic flying crocket finial spirelet
        sp_pts = np.array([
            [math.cos(ang) * 66.0, math.sin(ang) * 66.0, 128.0],
            [math.cos(ang) * 84.0, math.sin(ang) * 84.0, 168.0],
            [math.cos(ang) * 76.0, math.sin(ang) * 76.0, 226.0],
        ])
        parts.append(_sweep_tube(sp_pts, np.array([5.5, 4.4, 1.3]), segs=8))
    # Crown equatorial halo ring + top spire finial
    tor_pts = np.array([[math.cos(a) * 64.0, math.sin(a) * 64.0, 134.0] for a in np.linspace(0, 2 * math.pi, 37)])
    parts.append(_sweep_tube(tor_pts, np.full(len(tor_pts), 4.6), segs=10))
    parts.append(mf.Manifold.cylinder(78.0, 13.5, 1.8, 8, False).translate([0, 0, 262.0]))
    # Bore out lower socket cleanly
    shell = mf.Manifold.compose(parts) - mf.Manifold.cylinder(42.0, 21.5, 21.5, 32, False).translate([0, 0, -2.0])
    crystal = _octa_crystal(30.0, 30.0, 74.0, 148.0)
    return {
        "shell": (_decimate(_manifold_to_trimesh(shell), 6200), [168, 134, 92, 255]),
        "diffuser_crystal": (_decimate(_manifold_to_trimesh(crystal), 1200), [255, 162, 48, 225]),
    }


def _finial_draconic_brazier() -> Dict[str, Tuple[trimesh.Trimesh, List[int]]]:
    """Fierce 4-talon Draconic Flame Brazier Crown cupping a blazing molten orb."""
    parts = [
        mf.Manifold.cylinder(30.0, 32.0, 44.0, 32, False),
        mf.Manifold.cylinder(14.0, 48.0, 38.0, 12, False).translate([0, 0, 26.0]),
    ]
    # 4 sweeping horned dragon talons + 4 smaller secondary fangs
    for k in range(4):
        ang = 2.0 * math.pi * k / 4.0 + math.pi * 0.25
        ts = np.linspace(0.0, 1.0, 22)
        r = 36.0 + 72.0 * np.sin(ts * math.pi * 0.78) + 22.0 * (ts ** 2.2) * np.cos(ts * 1.4)
        z = 26.0 + 260.0 * ts
        # Slight predatory twist
        twist = ang + 0.22 * np.sin(ts * math.pi)
        pts = np.column_stack([r * np.cos(twist), r * np.sin(twist), z])
        rad = 9.5 * (1.0 - 0.76 * ts) + 1.4
        parts.append(_sweep_tube(pts, rad, segs=10))
        # Secondary inner flame rib
        ang2 = ang + math.pi * 0.25
        ts2 = np.linspace(0.0, 1.0, 14)
        r2 = 34.0 + 42.0 * np.sin(ts2 * math.pi * 0.9)
        z2 = 28.0 + 160.0 * ts2
        pts2 = np.column_stack([r2 * np.cos(ang2), r2 * np.sin(ang2), z2])
        parts.append(_sweep_tube(pts2, 6.0 * (1.0 - 0.72 * ts2) + 1.2, segs=8))
    shell = mf.Manifold.compose(parts) - mf.Manifold.cylinder(42.0, 21.5, 21.5, 32, False).translate([0, 0, -2.0])
    crystal = _octa_crystal(42.0, 42.0, 82.0, 162.0)
    return {
        "shell": (_decimate(_manifold_to_trimesh(shell), 6200), [140, 102, 72, 255]),
        "diffuser_crystal": (_decimate(_manifold_to_trimesh(crystal), 1200), [255, 118, 32, 230]),
    }


def _finial_celestial_orrery() -> Dict[str, Tuple[trimesh.Trimesh, List[int]]]:
    """Intersecting 3-ring Celestial Armillary Astrolabe Crown with floating star core."""
    parts = [
        mf.Manifold.cylinder(30.0, 31.5, 42.0, 36, False),
        mf.Manifold.cylinder(36.0, 10.0, 6.0, 16, False).translate([0, 0, 26.0]),
    ]
    z_ctr = 158.0
    # 3 nested tilted astrolabe gimbal rings
    for rad_r, tilt_x, tilt_y, thick in [(104.0, 90.0, 0.0, 6.2), (86.0, 64.0, 52.0, 5.4), (68.0, -56.0, 42.0, 4.8)]:
        ring = mf.Manifold.cylinder(thick * 2.1, rad_r + thick, rad_r + thick, 48, True) - mf.Manifold.cylinder(
            thick * 3.0, rad_r - thick, rad_r - thick, 48, True
        )
        # Rivet/star studs around the ring
        studs = [ring]
        for s in range(8):
            a = 2.0 * math.pi * s / 8.0
            studs.append(mf.Manifold.sphere(thick * 1.15, 10).translate([math.cos(a) * rad_r, math.sin(a) * rad_r, 0.0]))
        r_full = mf.Manifold.compose(studs).rotate([tilt_x, tilt_y, 0.0]).translate([0.0, 0.0, z_ctr])
        parts.append(r_full)
    # Twin crescent cradle arms anchoring outer ring to collar
    for sgn in (-1.0, 1.0):
        ts = np.linspace(0.0, 1.0, 14)
        x = sgn * (32.0 + 78.0 * np.sin(ts * math.pi * 0.55))
        z = 26.0 + 132.0 * ts
        pts = np.column_stack([x, np.zeros_like(x), z])
        parts.append(_sweep_tube(pts, 7.2 * (1.0 - 0.35 * ts), segs=10))
    # Top celestial spire needle
    parts.append(mf.Manifold.cylinder(58.0, 8.5, 1.5, 12, False).translate([0.0, 0.0, z_ctr + 100.0]))
    shell = mf.Manifold.compose(parts) - mf.Manifold.cylinder(42.0, 21.5, 21.5, 32, False).translate([0, 0, -2.0])
    crystal = mf.Manifold.sphere(34.0, 24).translate([0.0, 0.0, z_ctr])
    return {
        "shell": (_decimate(_manifold_to_trimesh(shell), 6400), [194, 154, 86, 255]),
        "diffuser_crystal": (_decimate(_manifold_to_trimesh(crystal), 1200), [255, 188, 64, 230]),
    }


def _finial_scifi_plasma() -> Dict[str, Tuple[trimesh.Trimesh, List[int]]]:
    """Sci-Fi Mecha Twin Plasma Railgun Emitter with cryo-fins & suspended energy core."""
    parts = [
        mf.Manifold.cylinder(34.0, 32.0, 38.0, 8, False),
        mf.Manifold.cube([94.0, 34.0, 22.0], center=True).translate([0, 0, 44.0]),
    ]
    # Twin angled armored plasma rails
    for sgn in (-1.0, 1.0):
        rail = mf.Manifold.cube([22.0, 32.0, 236.0], center=True).rotate([0.0, sgn * -5.0, 0.0]).translate([sgn * 56.0, 0.0, 162.0])
        parts.append(rail)
        # 5 cryo heatsink fins per rail
        for f in range(5):
            zf = 86.0 + f * 32.0
            fin = mf.Manifold.cube([36.0, 42.0, 7.5], center=True).translate([sgn * 66.0, 0.0, zf])
            parts.append(fin)
        # Forward emitter blade tip
        tip = mf.Manifold.cylinder(56.0, 14.0, 2.0, 4, False).translate([sgn * 44.0, 0.0, 268.0])
        parts.append(tip)
    # Cross energy containment ring
    ring = mf.Manifold.cylinder(14.0, 62.0, 62.0, 8, True) - mf.Manifold.cylinder(22.0, 48.0, 48.0, 8, True)
    parts.append(ring.translate([0.0, 0.0, 158.0]))
    shell = mf.Manifold.compose(parts) - mf.Manifold.cylinder(42.0, 21.5, 21.5, 32, False).translate([0, 0, -2.0])
    crystal = mf.Manifold.cylinder(146.0, 22.0, 22.0, 16, True).translate([0.0, 0.0, 158.0])
    return {
        "shell": (_decimate(_manifold_to_trimesh(shell), 5800), [146, 168, 192, 255]),
        "diffuser_crystal": (_decimate(_manifold_to_trimesh(crystal), 1000), [56, 189, 248, 230]),
    }


def _finial_druid_crescent() -> Dict[str, Tuple[trimesh.Trimesh, List[int]]]:
    """Organic Druid Living-Bough Twin Antler Cradle wrapping a glowing forest gem."""
    parts = [mf.Manifold.cylinder(28.0, 31.0, 36.0, 24, False)]
    # Twin twisted living branches curving into an asymmetric crescent moon cradle
    for sgn, scale_h in [(-1.0, 1.0), (1.0, 0.86)]:
        ts = np.linspace(0.0, 1.0, 26)
        x = sgn * (24.0 + 78.0 * np.sin(ts * math.pi * 0.86)) - sgn * 36.0 * (ts ** 2.8)
        y = 16.0 * np.sin(ts * math.pi * 2.0) * sgn
        z = 22.0 + 255.0 * scale_h * ts
        pts = np.column_stack([x, y, z])
        rad = 11.5 * (1.0 - 0.72 * ts) + 1.8
        parts.append(_sweep_tube(pts, rad, segs=10))
        # Side twig fork
        t2 = np.linspace(0.0, 1.0, 12)
        fx = sgn * (76.0 + 38.0 * t2)
        fy = sgn * (10.0 - 16.0 * t2)
        fz = 135.0 * scale_h + 78.0 * t2
        parts.append(_sweep_tube(np.column_stack([fx, fy, fz]), 6.5 * (1.0 - 0.78 * t2) + 1.1, segs=8))
    shell = mf.Manifold.compose(parts) - mf.Manifold.cylinder(40.0, 21.5, 21.5, 28, False).translate([0, 0, -2.0])
    crystal = _octa_crystal(30.0, 26.0, 66.0, 152.0)
    return {
        "shell": (_decimate(_manifold_to_trimesh(shell), 6000), [142, 122, 92, 255]),
        "diffuser_crystal": (_decimate(_manifold_to_trimesh(crystal), 1000), [52, 211, 153, 230]),
    }


def _pommel_cathedral_taper() -> Dict[str, Tuple[trimesh.Trimesh, List[int]]]:
    """Fluted Gothic tapering butt ferrule (110 mm tall, top fits Ø60 mm shaft)."""
    parts = [
        mf.Manifold.cylinder(78.0, 8.0, 31.5, 12, False),
        mf.Manifold.cylinder(22.0, 31.5, 34.0, 32, False).translate([0, 0, 76.0]),
        mf.Manifold.cylinder(14.0, 35.5, 30.5, 32, False).translate([0, 0, 96.0]),
    ]
    shell = mf.Manifold.compose(parts)
    return {"shell": (_decimate(_manifold_to_trimesh(shell), 2400), [158, 134, 98, 255])}


def _pommel_mecha_cap() -> Dict[str, Tuple[trimesh.Trimesh, List[int]]]:
    """Octagonal CNC Sci-Fi Mecha butt cap (95 mm tall)."""
    parts = [
        mf.Manifold.cylinder(24.0, 24.0, 34.0, 8, False),
        mf.Manifold.cylinder(52.0, 34.0, 34.0, 8, False).translate([0, 0, 24.0]),
        mf.Manifold.cylinder(19.0, 37.0, 31.0, 8, False).translate([0, 0, 76.0]),
    ]
    shell = mf.Manifold.compose(parts)
    return {"shell": (_decimate(_manifold_to_trimesh(shell), 1800), [146, 168, 192, 255])}


def bake_all_staff_modules() -> Dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mw42_base = find_drive_root() / "04_MakerWorld_Models" / "MW_42_EmberCore_Modular_LED_Staff_System" / "05_Final_STL_Under500k"

    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "module_height_mm": 250.0,
        "shafts": [],
        "finials": [],
        "pommels": [],
        "presets": [],
    }

    # 1. Bake all 16 REAL MW_42 250 mm Modular Shafts (Strictly Read-Only!)
    print("=== Baking 16 Real MW_42 250 mm EmberCore Shaft Modules ===")
    for spec in REAL_SHAFT_SPECS:
        src = mw42_base / spec["rel_path"]
        if not src.exists():
            print(f"  [SKIP] Missing source: {src}")
            continue
        tm = trimesh.load_mesh(src)
        tm_d = _decimate(tm, spec["tris"])
        out_glb = OUT_DIR / f"shaft_{spec['id']}.glb"
        meta = _export_zup_mm_to_yup_glb({"shell": (tm_d, [168, 138, 96, 255])}, out_glb, anchor_z_min=True)
        entry = {
            "id": spec["id"],
            "label": spec["label"],
            "genre": spec["genre"],
            "badge": spec["badge"],
            "grip_safe": spec["grip_safe"],
            "role": spec["role"],
            "glb": f"/forge_assets/staff_modules/{out_glb.name}",
            "source_rel": spec["rel_path"],
            **meta,
        }
        manifest["shafts"].append(entry)
        print(f"  [OK] {out_glb.name:36s} {meta['height_mm']:5.1f}mm  Ø{meta['diameter_mm']:4.1f}mm  {meta['tris']:5d} tris  {meta['bytes']//1024:3d} KB")

    # 2. Bake 6 Sculptural Top Finials (1 Real V13 Urnes Halo Crown + 5 Programmatic Hero Finials)
    print("\n=== Baking 6 Sculptural Staff Finials / Crowns ===")
    real_finial = mw42_base / "V13_Norse_Knotwork_Forge_Lab/09_Full_Staff_Mockup_Concept/Mock_Top_Urnes_Halo_Crown_Finial.stl"
    if real_finial.exists():
        tm_f = _decimate(trimesh.load_mesh(real_finial), 6400)
        # Add glowing crystal inside the Urnes Halo ring!
        z_mid = float(tm_f.bounds[0][2] + (tm_f.bounds[1][2] - tm_f.bounds[0][2]) * 0.56)
        crys = _decimate(_manifold_to_trimesh(_octa_crystal(28.0, 28.0, 58.0, z_mid)), 1000)
        out_glb = OUT_DIR / "finial_urnes_halo.glb"
        meta = _export_zup_mm_to_yup_glb(
            {"shell": (tm_f, [156, 144, 126, 255]), "diffuser_crystal": (crys, [56, 189, 248, 230])},
            out_glb,
            anchor_z_min=True,
        )
        manifest["finials"].append({
            "id": "urnes_halo",
            "label": "Urnes Halo Crown (Real V13)",
            "genre": "Norse",
            "glb": f"/forge_assets/staff_modules/{out_glb.name}",
            "source_rel": "V13_Norse_Knotwork_Forge_Lab/09_Full_Staff_Mockup_Concept/Mock_Top_Urnes_Halo_Crown_Finial.stl",
            **meta,
        })
        print(f"  [OK] {out_glb.name:36s} {meta['height_mm']:5.1f}mm  Ø{meta['diameter_mm']:5.1f}mm  {meta['tris']:5d} tris  {meta['bytes']//1024:3d} KB")

    prog_finials = [
        ("cathedral_lantern", "Cathedral Lancet Spire", "Gothic", _finial_cathedral_lantern),
        ("draconic_brazier", "Draconic Talon Brazier", "Draconic", _finial_draconic_brazier),
        ("celestial_orrery", "Celestial Astrolabe Orrery", "Clockwork", _finial_celestial_orrery),
        ("scifi_plasma", "Hyperion Plasma Emitter", "Sci-Fi", _finial_scifi_plasma),
        ("druid_crescent", "Druid Bough Crescent", "Organic", _finial_druid_crescent),
    ]
    for fid, flbl, fgen, fn in prog_finials:
        out_glb = OUT_DIR / f"finial_{fid}.glb"
        meta = _export_zup_mm_to_yup_glb(fn(), out_glb, anchor_z_min=True)
        manifest["finials"].append({
            "id": fid,
            "label": flbl,
            "genre": fgen,
            "glb": f"/forge_assets/staff_modules/{out_glb.name}",
            "source_rel": None,
            **meta,
        })
        print(f"  [OK] {out_glb.name:36s} {meta['height_mm']:5.1f}mm  Ø{meta['diameter_mm']:5.1f}mm  {meta['tris']:5d} tris  {meta['bytes']//1024:3d} KB")

    # 3. Bake 3 Pommels (1 Real V13 Forged Ferrule + 2 Programmatic)
    print("\n=== Baking 3 Staff Pommels ===")
    real_pom = mw42_base / "V13_Norse_Knotwork_Forge_Lab/09_Full_Staff_Mockup_Concept/Mock_Bottom_Forged_Ferrule_Pommel.stl"
    if real_pom.exists():
        tm_p = _decimate(trimesh.load_mesh(real_pom), 3200)
        out_glb = OUT_DIR / "pommel_forged_ferrule.glb"
        meta = _export_zup_mm_to_yup_glb({"shell": (tm_p, [152, 132, 102, 255])}, out_glb, anchor_z_min=True)
        manifest["pommels"].append({
            "id": "forged_ferrule",
            "label": "Forged Iron Ferrule (Real V13)",
            "glb": f"/forge_assets/staff_modules/{out_glb.name}",
            "source_rel": "V13_Norse_Knotwork_Forge_Lab/09_Full_Staff_Mockup_Concept/Mock_Bottom_Forged_Ferrule_Pommel.stl",
            **meta,
        })
        print(f"  [OK] {out_glb.name:36s} {meta['height_mm']:5.1f}mm  {meta['bytes']//1024:3d} KB")

    for pid, plbl, fn in [
        ("cathedral_taper", "Cathedral Fluted Butt", _pommel_cathedral_taper),
        ("mecha_cap", "Mecha Hex Endcap", _pommel_mecha_cap),
    ]:
        out_glb = OUT_DIR / f"pommel_{pid}.glb"
        meta = _export_zup_mm_to_yup_glb(fn(), out_glb, anchor_z_min=True)
        manifest["pommels"].append({
            "id": pid,
            "label": plbl,
            "glb": f"/forge_assets/staff_modules/{out_glb.name}",
            "source_rel": None,
            **meta,
        })
        print(f"  [OK] {out_glb.name:36s} {meta['height_mm']:5.1f}mm  {meta['bytes']//1024:3d} KB")

    # 4. Curated Hero EmberCore Staff Presets (Appear in Armory -> Staffs & EmberCore!)
    manifest["presets"] = [
        {
            "id": "prog_mw42_staff",
            "title": "MW_42 Cathedral Sovereign",
            "badge": "V15",
            "summary": "Modular EmberCore LED staff stacked from V15 Cologne Flying Buttress & Notre-Dame Rose 250 mm sections with Cathedral Lancet Spire.",
            "theme": "v6_carian_cathedral",
            "recipe": {
                "finial": "cathedral_lantern",
                "focal_bay": "v7_anorlondo_belfry",
                "grip_bay": "v15_cologne_buttress",
                "lower_bay": "v15_notredame_rose",
                "pommel": "forged_ferrule",
                "bays": 6,
                "led_color": "#ff8c1a",
                "finish": "aged_bronze",
            },
        },
        {
            "id": "prog_staff_draconic",
            "title": "MW_42 DrakeKnight Furnace",
            "badge": "V6",
            "summary": "Blazing molten EmberCore staff pairing V6 DrakeKnight Furnace Armor bays with a 4-talon Draconic Flame Brazier crown.",
            "theme": "v6_draconic_furnace",
            "recipe": {
                "finial": "draconic_brazier",
                "focal_bay": "v6_drake_furnace",
                "grip_bay": "v15_cologne_buttress",
                "lower_bay": "v4_celtic_knot",
                "pommel": "cathedral_taper",
                "bays": 6,
                "led_color": "#ff6a14",
                "finish": "obsidian_gold",
            },
        },
        {
            "id": "prog_staff_norse",
            "title": "MW_42 Norse Yggdrasil",
            "badge": "V13",
            "summary": "Real V13 Urnes Halo Crown & Forged Ferrule stacked on Darboux Urnes Serpent & Yggdrasil Root EmberCore shafts.",
            "theme": "v5_yggdrasil_runic",
            "recipe": {
                "finial": "urnes_halo",
                "focal_bay": "v13_urnes_serpent",
                "grip_bay": "v13_yggdrasil_roots",
                "lower_bay": "v13_yggdrasil_roots",
                "pommel": "forged_ferrule",
                "bays": 6,
                "led_color": "#38bdf8",
                "finish": "forged_iron",
            },
        },
        {
            "id": "prog_staff_clockwork",
            "title": "MW_42 Prague Orloj",
            "badge": "V12",
            "summary": "Haute-horology V12 Prague Orloj & Breguet Tourbillon shafts topped with an intersecting Celestial Astrolabe Orrery.",
            "theme": "v11_steampunk_clockwork",
            "recipe": {
                "finial": "celestial_orrery",
                "focal_bay": "v7_kinetic_orrery",
                "grip_bay": "v12_prague_orloj",
                "lower_bay": "v12_breguet_tourbillon",
                "pommel": "forged_ferrule",
                "bays": 6,
                "led_color": "#f59e0b",
                "finish": "burnished_brass",
            },
        },
        {
            "id": "prog_staff_scifi",
            "title": "MW_42 Hyperion Railgun",
            "badge": "V14",
            "summary": "9.37-rated V14 Sci-Fi Hyperion Hex Railgun & Valkyrie ExoTruss shafts crowned by a Twin Plasma Emitter.",
            "theme": "v14_scifi_mecha",
            "recipe": {
                "finial": "scifi_plasma",
                "focal_bay": "v14_hyperion_railgun",
                "grip_bay": "v14_valkyrie_truss",
                "lower_bay": "v14_hyperion_railgun",
                "pommel": "mecha_cap",
                "bays": 6,
                "led_color": "#38bdf8",
                "finish": "carian_silver",
            },
        },
        {
            "id": "prog_staff_druid",
            "title": "MW_42 Bio-Coral & Kumiko",
            "badge": "V9/16",
            "summary": "9.6-rated V9 Reaction-Diffusion Coral & V16 Japanese Asanoha Kumiko shafts crowned by a Druid Living-Bough Crescent.",
            "theme": "v5_druid_heartwood",
            "recipe": {
                "finial": "druid_crescent",
                "focal_bay": "v9_rd_coral",
                "grip_bay": "v16_asanoha_kumiko",
                "lower_bay": "v9_rd_coral",
                "pommel": "cathedral_taper",
                "bays": 6,
                "led_color": "#10b981",
                "finish": "aged_bronze",
            },
        },
    ]

    manifest_path = OUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # 5. Update `forge_catalog.json` so all 6 Hero EmberCore Staff Presets appear in Armory!
    if CATALOG_PATH.exists():
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        # Remove old staff presets and insert fresh modular staff presets cleanly
        keep = [it for it in cat.get("items", []) if it.get("id") != "prog_mw42_staff" and not str(it.get("id", "")).startswith("prog_staff_")]
        staff_items = []
        for pr in manifest["presets"]:
            staff_items.append({
                "id": pr["id"],
                "title": pr["title"],
                "source_type": "programmatic",
                "category": "Staffs",
                "slot": "right_hand",
                "badge": pr["badge"],
                "summary": pr["summary"],
                "theme": pr["theme"],
                "mw_code": "MW_42",
                "preview_glb": f"/forge_assets/staff_modules/shaft_{pr['recipe']['grip_bay']}.glb",
                "preview_thumb": None,
                "supports_embercore": True,
                "modular_staff": True,
                "locked_readonly": False,
                "default_dna": {
                    "slot": "right_hand",
                    "theme": pr["theme"],
                    "embercore_mode": True,
                    "silhouette_flare": 0.68,
                    "openwork_glow": 0.44,
                    "tier_count": 2,
                    "seed": 420,
                    "staff_recipe": pr["recipe"],
                },
                "tags": ["staff", "mw_42", "embercore", "modular"],
            })
        # Insert right after programmatic armor items (before mesh items)
        first_mesh_idx = next((i for i, it in enumerate(keep) if it.get("source_type") == "mesh"), len(keep))
        cat["items"] = keep[:first_mesh_idx] + staff_items + keep[first_mesh_idx:]
        cat["staff_manifest_url"] = "/forge_assets/staff_modules/manifest.json"
        CATALOG_PATH.write_text(json.dumps(cat, indent=2), encoding="utf-8")
        print(f"\n[OK] Updated forge_catalog.json -> {len(cat['items'])} total items ({len(staff_items)} modular EmberCore staffs)")

    total_kb = sum(p.stat().st_size for p in OUT_DIR.glob("*.glb")) // 1024
    print(f"[DONE] Baked {len(manifest['shafts'])} shafts + {len(manifest['finials'])} finials + {len(manifest['pommels'])} pommels ({total_kb} KB total!)")
    return manifest


if __name__ == "__main__":
    bake_all_staff_modules()
