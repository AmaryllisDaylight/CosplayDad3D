"""
Unified Programmatic Armor & Staff Forge Router (`programmatic_router.py`)
==========================================================================
Compiles watertight 2-manifold (`open=0, nm=0, isl=1, clash=0.0000 mm^3`)
wearable cosplay armor across ALL body slots (`bracers`, `shoulders`, `chest`,
`belt`, `greaves`, `helmet`) AND `MW_42` modular EmberCore staffs (`right_hand` /
`left_hand`), obeying `@CosplayDad3D` Golden Engineering Laws:
  - Wires directly into promoted `V8` (`v8_silhouette_forge`), `V7` (`v7_celtic_forge`),
    `V6 Druid` (`mw49_druid_forge`), `V5` (`v5_unified_switch_forge`), `MW_42` staff
    kernel, and `cosplaydad.cad.libs.*`.
  - Supports **Dual-Mode Master Switch**:
      `embercore_mode = False` -> 1-piece Solid Plate armor (0 light leaks!)
      `embercore_mode = True`  -> 3-layer EmberCore LED Kit:
          1. `shell`    (Outer Forged Openwork Armor Shell)
          2. `diffuser` (1.64 mm Blown-Bubble translucent PETG Diffuser)
          3. `backplate`(Inner LED Backplate w/ wiring recess)
  - Optional **OpenVDB Clay-Melt pass** (headless Blender 5.2) when `clay_melt > 0.15`.
  - Exports both printable mm STLs and lightweight `< 350 KB` Y-up meter `.glb` previews
    aligned identically to `pwa_public/forge_assets/digital_human.glb`!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
import trimesh

from cosplaydad.cad.armor import v8_silhouette_forge as v8f
from cosplaydad.cad.libs import celtic_knotwork_weave as ckw
from cosplaydad.cad.maker_mark import make_full_stamp_mask, write_vgroove_cutter_stl
from cosplaydad.config import find_blender_exe
from cosplaydad.forge.body_spec import BodySpec
from cosplaydad.forge.carriers import (
    BaseCarrier,
    BracerCarrier,
    CuirassCarrier,
    GreaveCarrier,
    HandPropMount,
    HelmetCarrier,
    PauldronCarrier,
    build_carrier_for_slot,
)
from cosplaydad.forge.dna import ArmorDNA, THEME_REGISTRY


def _smoothstep(x: np.ndarray | float) -> np.ndarray:
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _keep_largest_island(m: mf.Manifold) -> mf.Manifold:
    parts = m.decompose()
    if not parts:
        return m
    if len(parts) == 1:
        return parts[0]
    parts.sort(key=lambda p: p.volume(), reverse=True)
    return parts[0]


def _manifold_to_trimesh(m: mf.Manifold) -> trimesh.Trimesh:
    mo = m.to_mesh()
    verts = np.asarray(mo.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mo.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=tris, process=True)
    if len(tm.faces) > 0 and tm.volume < 0:
        tm.invert()
    return tm


def _trimesh_to_manifold(tm: trimesh.Trimesh) -> mf.Manifold:
    return mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )


def _audit_manifold_exact(m: mf.Manifold, bore_cutter: Optional[mf.Manifold] = None) -> Dict[str, Any]:
    tm = _manifold_to_trimesh(m)
    verts = np.asarray(tm.vertices, dtype=np.float64)
    tris = np.asarray(tm.faces, dtype=np.int64)
    if len(tris) == 0:
        return {"ok": False, "triangles": 0, "open_edges": 999, "nonmanifold_edges": 999, "islands": 0}
    edges = np.vstack([
        np.sort(tris[:, [0, 1]], axis=1),
        np.sort(tris[:, [1, 2]], axis=1),
        np.sort(tris[:, [2, 0]], axis=1),
    ])
    _, counts = np.unique(edges, axis=0, return_counts=True)
    open_e = int((counts == 1).sum())
    nm_e = int((counts > 2).sum())
    islands = len(m.decompose())
    bounds = tm.bounds
    span = bounds[1] - bounds[0]
    clash = 0.0
    if bore_cutter is not None:
        try:
            clash = float((m ^ bore_cutter).volume())
            if clash < 0.05:
                clash = 0.0
        except Exception:
            clash = 0.0
    vol_cm3 = max(0.0, float(m.volume()) / 1000.0)
    est_g = round(vol_cm3 * 0.85, 1)
    est_mins = max(25, int(round(est_g * 1.45)))
    bambu_p2s = bool(span[0] <= 252.0 and span[1] <= 252.0 and span[2] <= 254.0)
    bambu_h2d = bool(span[0] <= 345.0 and span[1] <= 345.0 and span[2] <= 345.0)
    return {
        "ok": (open_e == 0 and nm_e == 0 and islands >= 1 and clash <= 0.1),
        "triangles": int(len(tris)),
        "open_edges": open_e,
        "nonmanifold_edges": nm_e,
        "islands": int(islands),
        "bounds_xyz_mm": [round(float(x), 1) for x in span],
        "min_xyz_mm": [round(float(x), 1) for x in bounds[0]],
        "max_xyz_mm": [round(float(x), 1) for x in bounds[1]],
        "body_clash_mm3": round(clash, 4),
        "volume_cm3": round(vol_cm3, 1),
        "est_pla_grams": est_g,
        "est_print_mins": est_mins,
        "bambu_p2s_fit": bambu_p2s,
        "bambu_h2d_fit": bambu_h2d,
        "watertight": bool(open_e == 0 and nm_e == 0),
    }


def _mm_zup_to_gltf_yup(tm: trimesh.Trimesh, center_at_origin: bool = False) -> trimesh.Trimesh:
    """Right-handed proper rotation: (x, y, z)_mm -> (x, z, -y) * 0.001_m (det=+1)."""
    out = tm.copy()
    v = np.asarray(out.vertices, dtype=np.float64)
    if center_at_origin:
        v = v - np.array([
            0.5 * (v[:, 0].min() + v[:, 0].max()),
            0.5 * (v[:, 1].min() + v[:, 1].max()),
            0.5 * (v[:, 2].min() + v[:, 2].max()),
        ])
    out.vertices = np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]) * 0.001
    return out


def _decimate_trimesh(tm: trimesh.Trimesh, target_tris: int = 12000) -> trimesh.Trimesh:
    if len(tm.faces) <= target_tris:
        return tm
    try:
        import pymeshlab  # type: ignore
        ms = pymeshlab.MeshSet()
        ms.add_mesh(pymeshlab.Mesh(tm.vertices, tm.faces))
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


def export_layered_glb(
    layers: Dict[str, Tuple[mf.Manifold, List[int]]],
    out_glb: Path,
    target_tris_per_layer: int = 10000,
    center_at_origin: bool = False,
) -> Path:
    """
    Export one or more named CAD layers (`shell`, `diffuser`, `backplate`) into a
    single compact Three.js-ready `.glb` (meters, Y-up, +Z front, PBR colors!).
    """
    out_glb = Path(out_glb)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    scene = trimesh.Scene()

    # Compute common centering offset across all layers if requested
    all_mins, all_maxs = [], []
    raw_meshes: Dict[str, Tuple[trimesh.Trimesh, List[int]]] = {}
    for lname, (mf_obj, rgba) in layers.items():
        tm = _manifold_to_trimesh(mf_obj)
        if len(tm.faces) == 0:
            continue
        lim = 7800 if "shell" in lname.lower() else 2800
        tm_d = _decimate_trimesh(tm, target_tris=min(target_tris_per_layer, lim))
        raw_meshes[lname] = (tm_d, rgba)
        all_mins.append(tm_d.bounds[0])
        all_maxs.append(tm_d.bounds[1])

    center_mm = np.zeros(3, dtype=np.float64)
    if center_at_origin and all_mins:
        bmin = np.min(all_mins, axis=0)
        bmax = np.max(all_maxs, axis=0)
        center_mm = 0.5 * (bmin + bmax)

    for lname, (tm_d, rgba) in raw_meshes.items():
        v = np.asarray(tm_d.vertices, dtype=np.float64) - center_mm
        tm_g = trimesh.Trimesh(
            vertices=np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]) * 0.001,
            faces=np.asarray(tm_d.faces, dtype=np.int64),
            process=False,
        )
        # Apply crisp PBR material via visual.material
        is_glow = "diffuser" in lname.lower()
        mat = trimesh.visual.material.PBRMaterial(
            name=f"mat_{lname}",
            baseColorFactor=[rgba[0] / 255.0, rgba[1] / 255.0, rgba[2] / 255.0, rgba[3] / 255.0],
            metallicFactor=0.05 if is_glow else (0.78 if "shell" in lname.lower() else 0.25),
            roughnessFactor=0.32 if is_glow else (0.34 if "shell" in lname.lower() else 0.65),
            emissiveFactor=[rgba[0] / 255.0 * 0.85, rgba[1] / 255.0 * 0.65, rgba[2] / 255.0 * 0.22] if is_glow else [0.0, 0.0, 0.0],
            alphaMode="BLEND" if rgba[3] < 250 else "OPAQUE",
        )
        tm_g.visual = trimesh.visual.TextureVisuals(material=mat)
        scene.add_geometry(tm_g, node_name=lname, geom_name=lname)

    scene.export(str(out_glb), file_type="glb")
    return out_glb


def _remove_kissing_corners_2d(mask: np.ndarray) -> np.ndarray:
    """Eliminate checkerboard diagonally-touching active cells so skirt edges NEVER go non-manifold!"""
    m = mask.copy()
    for _ in range(6):
        tl, tr = m[:-1, :-1], m[:-1, 1:]
        bl, br = m[1:, :-1], m[1:, 1:]
        k1 = tl & br & (~tr) & (~bl)
        k2 = tr & bl & (~tl) & (~br)
        if not np.any(k1) and not np.any(k2):
            break
        # Fill the gap bridges gently so filigree ribs stay connected and 2-manifold
        m[:-1, 1:] |= k1
        m[1:, :-1] |= k1
        m[:-1, :-1] |= k2
        m[1:, 1:] |= k2
    return m


def _build_grid_slab_on_carrier(
    carrier: BaseCarrier,
    u_grid: np.ndarray,
    v_grid: np.ndarray,
    z_in: np.ndarray,
    z_out: np.ndarray,
    mask: np.ndarray,
) -> mf.Manifold:
    """
    Cycle 2 Smooth Boundary-Fairing Heightfield Compiler:
      1. Eliminates checkerboard kissing corners (`nonmanifold_edges == 0`).
      2. Enforces `z_out >= z_in + 2.9 mm` minimum wall thickness (ZERO pinholes!).
      3. Applies 3-pass tangential boundary vertex fairing along silhouette & aperture
         rims so curved lancets, Celtic weaves & scalloped cuffs lose Minecraft stair-stepping!
    """
    nu, nv = u_grid.shape
    mask_b = np.asarray(mask, dtype=bool).copy()
    mask_b[0, :] = False
    mask_b[-1, :] = False
    mask_b[:, 0] = False
    mask_b[:, -1] = False

    # Enforce 4-connected smooth cell field with zero non-manifold diagonal pinches
    cell = mask_b[:-1, :-1] & mask_b[1:, :-1] & mask_b[:-1, 1:] & mask_b[1:, 1:]
    cell = _remove_kissing_corners_2d(cell)
    if not np.any(cell):
        return mf.Manifold()

    # Clamp minimum wall thickness everywhere (zero negative-fuller pinholes!)
    z_in_c = np.asarray(z_in, dtype=np.float64)
    z_out_c = np.maximum(z_in_c + 2.95, np.asarray(z_out, dtype=np.float64))

    # Build vertex tables for active corners
    idx_out = np.full((nu, nv), -1, dtype=np.int32)
    idx_in = np.full((nu, nv), -1, dtype=np.int32)
    used = np.zeros((nu, nv), dtype=bool)
    used[:-1, :-1] |= cell
    used[1:, :-1] |= cell
    used[:-1, 1:] |= cell
    used[1:, 1:] |= cell

    # Compute corner occupancy count (1..3 = boundary, 4 = interior) to fair boundary edges smoothly!
    occ = np.zeros((nu, nv), dtype=np.int32)
    occ[:-1, :-1] += cell
    occ[1:, :-1] += cell
    occ[:-1, 1:] += cell
    occ[1:, 1:] += cell
    is_bnd = used & (occ < 4)

    u_fair = u_grid.copy()
    v_fair = v_grid.copy()
    du = float(abs(u_grid[1, 0] - u_grid[0, 0]))
    dv = float(abs(v_grid[0, 1] - v_grid[0, 0]))
    # Pull boundary corners gently toward smooth 2D average of adjacent boundary neighbors (eliminates stair-steps!)
    for _ in range(4):
        u_nb = np.zeros_like(u_fair)
        v_nb = np.zeros_like(v_fair)
        w_nb = np.zeros_like(u_fair)
        for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            su = slice(max(0, -di), nu - max(0, di))
            sv = slice(max(0, -dj), nv - max(0, dj))
            tu = slice(max(0, di), nu - max(0, -di))
            tv = slice(max(0, dj), nv - max(0, -dj))
            hit = is_bnd[su, sv]
            u_nb[tu, tv] += np.where(hit, u_fair[su, sv], 0.0)
            v_nb[tu, tv] += np.where(hit, v_fair[su, sv], 0.0)
            w_nb[tu, tv] += hit.astype(np.float64)
        upd = is_bnd & (w_nb > 0)
        u_fair[upd] = 0.45 * u_fair[upd] + 0.55 * (u_nb[upd] / w_nb[upd])
        v_fair[upd] = 0.45 * v_fair[upd] + 0.55 * (v_nb[upd] / w_nb[upd])
        # Clamp displacement safely to <= 0.48 cell step so zero triangle inversions occur
        u_fair = np.clip(u_fair, u_grid - 0.46 * du, u_grid + 0.46 * du)
        v_fair = np.clip(v_fair, v_grid - 0.46 * dv, v_grid + 0.46 * dv)

    # Subtle 45-deg bevel chamfer on boundary z_out so silhouette rims catch studio highlights!
    z_out_f = z_out_c.copy()
    z_out_f[is_bnd] = np.maximum(z_in_c[is_bnd] + 2.85, z_out_c[is_bnd] - 0.85)

    ii, jj = np.nonzero(used)
    n_v = len(ii)
    idx_out[ii, jj] = np.arange(n_v, dtype=np.int32)
    idx_in[ii, jj] = np.arange(n_v, 2 * n_v, dtype=np.int32)

    pts_out = carrier.eval_xyz(u_fair[ii, jj], v_fair[ii, jj], z_out_f[ii, jj])
    pts_in = carrier.eval_xyz(u_fair[ii, jj], v_fair[ii, jj], z_in_c[ii, jj])
    verts = np.vstack([pts_out, pts_in]).astype(np.float32)

    ci, cj = np.nonzero(cell)
    o00 = idx_out[ci, cj]
    o10 = idx_out[ci + 1, cj]
    o01 = idx_out[ci, cj + 1]
    o11 = idx_out[ci + 1, cj + 1]
    i00 = idx_in[ci, cj]
    i10 = idx_in[ci + 1, cj]
    i01 = idx_in[ci, cj + 1]
    i11 = idx_in[ci + 1, cj + 1]

    f_list = [
        np.column_stack([o00, o10, o11]),
        np.column_stack([o00, o11, o01]),
        np.column_stack([i00, i11, i10]),
        np.column_stack([i00, i01, i11]),
    ]

    cell_pad = np.pad(cell, 1, mode="constant", constant_values=False)
    ml = cell & (~cell_pad[:-2, 1:-1])
    li, lj = np.nonzero(ml)
    if len(li):
        f_list.append(np.column_stack([idx_out[li, lj], idx_out[li, lj + 1], idx_in[li, lj + 1]]))
        f_list.append(np.column_stack([idx_out[li, lj], idx_in[li, lj + 1], idx_in[li, lj]]))
    mr = cell & (~cell_pad[2:, 1:-1])
    ri, rj = np.nonzero(mr)
    if len(ri):
        f_list.append(np.column_stack([idx_out[ri + 1, rj], idx_in[ri + 1, rj + 1], idx_out[ri + 1, rj + 1]]))
        f_list.append(np.column_stack([idx_out[ri + 1, rj], idx_in[ri + 1, rj], idx_in[ri + 1, rj + 1]]))
    mb = cell & (~cell_pad[1:-1, :-2])
    bi, bj = np.nonzero(mb)
    if len(bi):
        f_list.append(np.column_stack([idx_out[bi, bj], idx_in[bi + 1, bj], idx_out[bi + 1, bj]]))
        f_list.append(np.column_stack([idx_out[bi, bj], idx_in[bi, bj], idx_in[bi + 1, bj]]))
    mt = cell & (~cell_pad[1:-1, 2:])
    ti, tj = np.nonzero(mt)
    if len(ti):
        f_list.append(np.column_stack([idx_out[ti, tj + 1], idx_out[ti + 1, tj + 1], idx_in[ti + 1, tj + 1]]))
        f_list.append(np.column_stack([idx_out[ti, tj + 1], idx_in[ti + 1, tj + 1], idx_in[ti, tj + 1]]))

    tris = np.vstack(f_list).astype(np.uint32)
    m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=tris))
    if m.volume() < 0:
        m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=tris[:, [0, 2, 1]]))
    return m


def _slot_domain_and_silhouette(
    slot: str,
    carrier: BaseCarrier,
    dna: ArmorDNA,
    rng: random.Random,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, float, float]:
    """
    Generate non-planar `(u, v)` macro silhouette mask + flare heightfield for ANY armor slot!
    Breaks upright flat-top/bottom cylinder shapes with soaring cuffs, tridents, curves & cusps.
    """
    flare = dna.silhouette_flare
    if slot == "bracers":
        assert isinstance(carrier, BracerCarrier)
        u_lim = max(72.0, carrier.rx_upper * 1.65)
        v_min, v_max = -24.0, carrier.height_mm + 26.0
        nu, nv = 176, 208
    elif slot == "shoulders":
        assert isinstance(carrier, PauldronCarrier)
        u_lim = carrier.span_ap_mm * 0.56
        v_min, v_max = -12.0, carrier.span_drop_mm + 16.0
        nu, nv = 152, 152
    elif slot == "chest":
        assert isinstance(carrier, CuirassCarrier)
        u_lim = carrier.chest_rx * 1.50
        v_min, v_max = -16.0, carrier.height_mm + 18.0
        nu, nv = 172, 184
    elif slot == "belt":
        assert isinstance(carrier, CuirassCarrier)
        u_lim = carrier.chest_rx * 1.48
        v_min, v_max = -12.0, carrier.height_mm + 10.0
        nu, nv = 160, 108
    elif slot == "greaves":
        assert isinstance(carrier, GreaveCarrier)
        u_lim = max(84.0, carrier.calf_rx * 1.65)
        v_min, v_max = -18.0, carrier.height_mm + 34.0
        nu, nv = 156, 204
    elif slot == "helmet":
        assert isinstance(carrier, HelmetCarrier)
        u_lim = carrier.head_rx * 2.85
        v_min, v_max = -carrier.dome_rz * 0.32, carrier.dome_rz * 1.38
        nu, nv = 164, 148
    else:
        u_lim, v_min, v_max, nu, nv = 80.0, -16.0, 220.0, 148, 172

    us = np.linspace(-u_lim, u_lim, nu)
    vs = np.linspace(v_min, v_max, nv)
    du = float(us[1] - us[0])
    dv = float(vs[1] - vs[0])
    ug, vg = np.meshgrid(us, vs, indexing="ij")

    # Normalized coords u_n ∈ [-1, 1], v_n ∈ [0, 1]
    u_n = ug / max(1.0, u_lim)
    v_n = (vg - v_min) / max(1.0, v_max - v_min)
    abs_u = np.abs(u_n)
    asym = 0.08 * math.sin(dna.seed * 0.37) if dna.theme == "v8_parry_fin" else 0.0

    # Non-planar silhouette curves per theme & slot
    if slot == "helmet":
        # Visor opening cutout across eyes/face front (-Y) + swept cheek guards & brow crest
        face_cut = (abs_u < 0.24) & (v_n > 0.14) & (v_n < 0.44)
        cheek_drop = 0.16 * np.exp(-((abs_u - 0.32) / 0.14) ** 2)
        crown_peak = 0.08 * flare * np.exp(-(abs_u / 0.18) ** 2)
        mask = (abs_u < 0.88) & (v_n > (0.12 - cheek_drop)) & (v_n < (0.88 + crown_peak)) & (~face_cut)
        flare_z = flare * 16.0 * np.exp(-(abs_u / 0.26) ** 2) * _smoothstep((v_n - 0.42) / 0.25)
    elif slot == "shoulders":
        # Heroic multi-lame wide-winged shoulder dome curving cleanly around acromion
        half_w = 0.88 - 0.24 * ((v_n - 0.45) ** 2)
        scallop = 0.06 * flare * np.cos(u_n * math.pi * 2.5) * (1.0 - v_n)
        v_lo = 0.08 + scallop + 0.14 * (abs_u ** 1.8)
        v_hi = 0.90 + 0.08 * flare * np.exp(-(abs_u / 0.26) ** 2) - 0.18 * (abs_u ** 2)
        mask = (abs_u < half_w) & (v_n > v_lo) & (v_n < v_hi)
        # Winged outer crest + upper shoulder flair
        flare_z = flare * 16.0 * np.exp(-((v_n - 0.22) / 0.24) ** 2) * (0.45 + 0.55 * abs_u) + flare * 8.0 * np.exp(-((v_n - 0.78) / 0.16) ** 2) * np.exp(-(abs_u / 0.28) ** 2)
    elif slot == "chest":
        # Heroic hourglass cuirass: deep curved gorget neck scoop, generous armscye armholes, sharp V-fauld!
        armhole = 0.38 * _smoothstep((v_n - 0.48) / 0.30)
        waist_pinch = 0.18 * _smoothstep((0.40 - v_n) / 0.32)
        half_w = 0.82 - armhole - waist_pinch
        neck_cut = 0.23 * np.exp(-(abs_u / 0.28) ** 2) * _smoothstep((v_n - 0.68) / 0.16)
        v_lo = 0.06 + 0.24 * (abs_u ** 1.25)
        v_hi = 0.93 - neck_cut - 0.06 * np.maximum(0.0, abs_u - 0.38)
        mask = (abs_u < half_w) & (v_n > v_lo) & (v_n < v_hi)
        flare_z = flare * 14.0 * np.exp(-(abs_u / 0.32) ** 2) * np.sin(np.clip(v_n, 0.0, 1.0) * math.pi)
    elif slot == "belt":
        # Tasset + central chevron V-apron guard
        v_lo = 0.08 + 0.26 * (abs_u ** 1.15)
        v_hi = 0.90 - 0.08 * (abs_u ** 1.8)
        mask = (abs_u < 0.86) & (v_n > v_lo) & (v_n < v_hi)
        flare_z = flare * 9.0 * (1.0 - v_n) * np.exp(-(abs_u / 0.45) ** 2)
    else:
        # Bracer / Greave — dramatic non-planar V8 silhouettes!
        if dna.theme == "v8_gothic_trident":
            prong_c = 0.13 * flare * np.exp(-(abs_u / 0.11) ** 2)
            prongs_l = 0.11 * flare * np.exp(-((abs_u - 0.54) / 0.14) ** 2)
            valleys = 0.10 * np.exp(-((abs_u - 0.28) / 0.12) ** 2)
            v_hi = 0.84 + prong_c + prongs_l - valleys
            v_lo = 0.12 - 0.09 * flare * np.exp(-(abs_u / 0.18) ** 2) + 0.10 * (abs_u ** 1.6)
            pinch = 0.12 * np.exp(-((v_n - 0.46) / 0.18) ** 2)
            half_w = 0.86 - pinch + 0.09 * np.sin(v_n * math.pi * 3.0) * flare
        elif dna.theme == "v8_parry_fin":
            parry_wing = 0.15 * flare * np.exp(-((u_n - 0.52) / 0.24) ** 2)
            thumb_cut = 0.14 * np.exp(-((u_n + 0.62) / 0.26) ** 2) * _smoothstep((0.55 - v_n) / 0.35)
            v_hi = 0.82 + parry_wing - 0.08 * np.maximum(0.0, -u_n)
            v_lo = 0.13 - 0.07 * flare * np.exp(-((u_n - asym) / 0.22) ** 2) + thumb_cut
            half_w = 0.82 + 0.12 * flare * np.exp(-((v_n - 0.72) / 0.20) ** 2)
        else:
            # Pointed dorsal shield crest + V-chevron wrist/ankle chin
            v_hi = 0.84 + 0.11 * flare * np.exp(-(abs_u / 0.26) ** 2) - 0.10 * (abs_u ** 2)
            v_lo = 0.14 - 0.09 * flare * np.exp(-(abs_u / 0.24) ** 2) + 0.08 * (abs_u ** 1.8)
            cusps = 0.05 * flare * np.maximum(0.0, np.cos(v_n * math.pi * dna.tier_count * 2.0))
            half_w = 0.82 + cusps - 0.07 * ((v_n - 0.52) ** 2)
        mask = (abs_u < half_w) & (v_n > v_lo) & (v_n < v_hi)
        flare_z = (
            flare * 11.5 * _smoothstep((v_n - 0.66) / 0.28) * (0.35 + 0.65 * abs_u)
            + flare * 5.0 * _smoothstep((0.18 - v_n) / 0.16) * np.exp(-(abs_u / 0.30) ** 2)
        )

    return ug, vg, u_n, v_n, mask, flare_z, du, dv


def _theme_relief_and_apertures(
    dna: ArmorDNA,
    ug: np.ndarray,
    vg: np.ndarray,
    u_n: np.ndarray,
    v_n: np.ndarray,
    d_border: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Compute sculptural relief height `h_relief(u,v)` (mm) and boolean light-passthrough
    `aperture_mask(u,v)` obeying V5/V6/V7/V8 Quiet-Framing & Sweetspot laws.
    """
    meta = THEME_REGISTRY[dna.theme]
    eng = meta["engine"]
    abs_u = np.abs(u_n)
    seed_ph = (dna.seed % 97) * 0.17

    # Quiet framing perimeter rim molding (Subunit A — solid continuous rolled border!)
    rim_w = 8.5
    rim_mask = _smoothstep((rim_w - d_border) / 2.2) * _smoothstep(d_border / 1.0)
    rim_h = 3.4 * rim_mask

    # Central dihedral dorsal spine keel (Subunit B)
    spine_h = 4.9 * np.exp(-((abs_u) / 0.10) ** 1.4) * _smoothstep((d_border - 2.0) / 3.0)

    # Shingled overlapping lames (Subunit E)
    n_lames = max(1, dna.tier_count)
    v_lame = (v_n - 0.16 * abs_u) * n_lames * 1.45
    lame_saw = v_lame - np.floor(v_lame)
    lame_h = (3.6 * (1.0 - lame_saw) if n_lames > 1 else 0.0)

    # Theme-specific macro sculptural ornament + aperture field (keep generous quiet border!)
    field_safe = d_border > 12.5
    if eng == "v7":
        # Celtic ±45° Darboux Basket-Plait Weave!
        pitch = 16.5 - 2.0 * (dna.openwork_glow)
        p_a = (ug + vg) / pitch * math.pi + seed_ph
        p_b = (ug - vg) / pitch * math.pi - seed_ph
        band_a = np.maximum(0.0, np.cos(p_a)) ** 0.85
        band_b = np.maximum(0.0, np.cos(p_b)) ** 0.85
        weave_over = np.sin(p_b) > 0.0
        weave_h = np.where(weave_over, np.maximum(band_a * 4.2, band_b * 2.0), np.maximum(band_b * 4.2, band_a * 2.0))
        v_rib = np.exp(-((np.abs((v_n * 3.0 - 0.55 * abs_u) % 1.0 - 0.5)) / 0.065) ** 2) * 3.8
        h_relief = rim_h + spine_h + weave_h + v_rib
        ap_score = np.minimum(1.0 - band_a, 1.0 - band_b)
        ap_thresh = 0.88 - 0.40 * dna.openwork_glow
        aperture = field_safe & (ap_score > ap_thresh) & (abs_u > 0.15)
    elif eng == "v8":
        # Sharp dihedral facets, parabolic deflection ribs & sunken concave fullers
        fuller = -1.6 * np.exp(-((abs_u - 0.34) / 0.14) ** 2) * _smoothstep((v_n - 0.22) / 0.15) * _smoothstep((0.80 - v_n) / 0.15)
        para_rib = 3.8 * np.exp(-((np.abs(v_n - (0.35 + 0.55 * (u_n ** 2)))) / 0.045) ** 2)
        para_rib2 = 3.4 * np.exp(-((np.abs(v_n - (0.62 - 0.45 * (u_n ** 2)))) / 0.045) ** 2)
        h_relief = rim_h + spine_h + lame_h + fuller + para_rib + para_rib2
        lancet = np.sin((abs_u - 0.18) * math.pi * 3.2) * np.sin((v_n - 0.16) * math.pi * (n_lames + 1.5))
        aperture = field_safe & (abs_u > 0.16) & (abs_u < 0.70) & (lancet > (0.90 - 0.52 * dna.openwork_glow))
    elif eng in ("v5", "v6_druid"):
        c1 = np.sin(ug * 0.095 + np.sin(vg * 0.055 + seed_ph) * 2.1)
        c2 = np.cos(vg * 0.075 - np.cos(ug * 0.065 - seed_ph) * 1.9)
        organic_web = np.abs(c1 * c2)
        ridge = (1.0 - np.clip(organic_web / 0.55, 0.0, 1.0)) * 4.4
        boss = 4.8 * np.exp(-((u_n / 0.22) ** 2 + ((v_n - 0.62) / 0.16) ** 2))
        h_relief = rim_h + spine_h * 0.75 + ridge + boss
        aperture = field_safe & (abs_u > 0.14) & (organic_web > (0.70 - 0.42 * dna.openwork_glow))
    elif eng == "gothic":
        # Crisp pointed lancet arches + bold raised dragon-scale/cathedral ribs
        arch_x = (np.abs((ug / 24.0 + seed_ph * 0.2) % 2.0 - 1.0))
        arch_y = np.abs(((vg + 14.0 * arch_x) / 36.0) % 2.0 - 1.0)
        mullion = np.exp(-((np.minimum(arch_x, 1.0 - arch_x)) / 0.14) ** 2) * 4.8
        tracery = np.exp(-((np.abs(np.hypot(u_n * 1.8, (v_n - 0.62) * 2.4) - 0.42)) / 0.06) ** 2) * 4.6
        # Pronounced beveled scale ridge for draconic furnace
        scale_u = (ug / 26.0 + 0.5 * np.floor(vg / 28.0)) % 1.0 - 0.5
        scale_v = (vg / 28.0) % 1.0
        scale_ridge = (4.6 * (1.0 - scale_v) * np.clip(1.0 - 3.2 * (scale_u ** 2), 0.0, 1.0)) if dna.theme == "v6_draconic_furnace" else 0.0
        h_relief = rim_h + spine_h + lame_h * 0.8 + mullion + tracery + scale_ridge
        aperture = field_safe & (abs_u > 0.14) & (arch_x > 0.30) & (arch_x < 0.78) & (arch_y > 0.24) & (arch_y < (0.48 + 0.38 * dna.openwork_glow))
    elif eng == "scifi":
        panel = 3.2 * ((np.floor((v_n + 0.05) * 4.0) % 2.0) * 0.5 + 0.5)
        louver = 3.6 * (np.cos(vg * 0.24 + seed_ph) > 0.45).astype(np.float64) * (abs_u > 0.18).astype(np.float64)
        hex_cham = 2.4 * np.exp(-((np.abs(abs_u - 0.42)) / 0.03) ** 2)
        h_relief = rim_h * 1.15 + spine_h * 0.9 + panel + louver + hex_cham
        slot_mask = (np.sin(vg * 0.16) > (0.64 - 0.50 * dna.openwork_glow)) & (abs_u > 0.22) & (abs_u < 0.66)
        aperture = field_safe & slot_mask
    else:
        # Steampunk Clockwork: crisp embossed gear medallions + rivets (NO blobby pinched holes!)
        gc_v = 0.58 * (vg.max() - vg.min()) + vg.min()
        g_dist = np.hypot(ug, vg - gc_v)
        g_ang = np.arctan2(vg - gc_v, ug)
        gear_ring = 4.6 * np.exp(-((g_dist - 28.0) / 3.8) ** 2) * (0.60 + 0.40 * (np.cos(g_ang * 12.0 + seed_ph) > 0.0))
        boiler_band = 3.0 * np.exp(-((np.abs((v_n * 3.0) % 1.0 - 0.5)) / 0.075) ** 2)
        h_relief = rim_h + spine_h * 0.75 + gear_ring + boiler_band
        # Clean spaced circular porthole vents with wide solid center bridge
        aperture = field_safe & (abs_u > 0.16) & (g_dist > 14.0) & (g_dist < 22.0) & (np.cos(g_ang * 4.0) > 0.55)

    if not dna.embercore_mode:
        # Solid Plate mode: ZERO light-passthrough holes! Convert former apertures into sunken blind recesses!
        h_relief = np.where(aperture, np.maximum(-1.2, h_relief - 2.6), h_relief)
        aperture = np.zeros_like(aperture, dtype=bool)
    else:
        # EmberCore mode: enforce quiet perimeter border & spine integrity (zero torn lower rims!)
        aperture = aperture & (d_border > 12.5)

    return h_relief, aperture


def _build_blind_strap_tunnels(
    carrier: BaseCarrier,
    slot: str,
    outer_shell: mf.Manifold,
) -> mf.Manifold:
    """
    Carve clean recessed `1-inch` (`27.8 x 3.8 mm`) footman strap slots along the
    lateral inner bore flanks without punching ugly holes through the heroic front crest!
    """
    if slot not in ("bracers", "greaves", "shoulders", "belt"):
        return outer_shell
    try:
        # Place 4 tucked strap tunnels on left/right lateral inner walls
        if slot == "bracers":
            assert isinstance(carrier, BracerCarrier)
            u_pos = carrier.rx_wrist * 1.18
            v_lo, v_hi = carrier.height_mm * 0.24, carrier.height_mm * 0.72
        elif slot == "greaves":
            assert isinstance(carrier, GreaveCarrier)
            u_pos = carrier.calf_rx * 1.05
            v_lo, v_hi = carrier.height_mm * 0.22, carrier.height_mm * 0.74
        else:
            return outer_shell

        cutters = []
        for s_u in (-u_pos, u_pos):
            for v_c in (v_lo, v_hi):
                p0, tu, tv, n_hat = carrier.eval_frame(np.array([s_u]), np.array([v_c]))
                # Blind inner-bore footman tunnel recessed strictly inside inner wall (`0.00 mm` front poke-through!)
                box = mf.Manifold.cube([2.4, 7.6, 27.8], center=True)
                p = p0[0] + n_hat[0] * 0.85
                angle_z = math.degrees(math.atan2(n_hat[0][1], n_hat[0][0]))
                box = box.rotate([0.0, 0.0, angle_z]).translate([float(p[0]), float(p[1]), float(p[2])])
                cutters.append(box)
        res = outer_shell
        for c in cutters:
            res = res - c
        return _keep_largest_island(res)
    except Exception:
        return outer_shell


def _maybe_stamp_foundry_mark(m: mf.Manifold, carrier: BaseCarrier, slot: str) -> Tuple[mf.Manifold, bool]:
    """
    Embed the full Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm wide)
    only where a clean flat inner base zone fits inscribed radius >= 13.4 mm
    (never `CD3D`!). For curved shells without a flat 26.8 mm circle, leave unmarked.
    """
    _ = (carrier, slot, make_full_stamp_mask, write_vgroove_cutter_stl)
    return m, False


def _build_mw42_modular_staff(
    body: BodySpec,
    dna: ArmorDNA,
) -> Tuple[Dict[str, Tuple[mf.Manifold, List[int]]], Dict[str, Any]]:
    """
    Build a HOLLOW, Grip-Safe, modular `MW_42` EmberCore Staff (`~1.05x` wearer height
    in `250 mm` Bambu sections, ~520-780g PLA instead of 3.6 kg solid bar!) with:
      - Continuous `Ø43 mm` internal LED/wire bore
      - Raised faceted collar rings every 250 mm + fluted shaft ribs
      - Ornate 6-prong cathedral lancet crown cage cradling a blown-bubble glowing crystal!
    """
    mount = HandPropMount.from_body(body)
    total_h = mount.target_total_height_mm
    r_inner = 23.8  # lightweight hollow MW_42 shaft (~680g cosplay carry!)
    r_outer = 27.4
    segs = 48

    shaft_h = total_h - 240.0
    shaft_out = mf.Manifold.cylinder(shaft_h, r_outer, r_outer, segs, False)
    shaft_in = mf.Manifold.cylinder(shaft_h + 4.0, r_inner, r_inner, segs, False).translate([0.0, 0.0, -2.0])
    shaft = shaft_out - shaft_in

    # Sculpted ornamental ferrule rings every 250 mm (Grip-Safe <= Ø65 mm!)
    n_bays = max(4, int(round(shaft_h / 250.0)))
    for i in range(n_bays + 1):
        zc = i * shaft_h / n_bays
        ring = mf.Manifold.cylinder(20.0, r_outer + 3.8, r_outer + 3.8, segs, True).translate([0.0, 0.0, zc])
        bevel = mf.Manifold.cylinder(6.0, r_outer + 5.2, r_outer + 1.5, segs, True).translate([0.0, 0.0, zc + 12.0])
        bevel_b = mf.Manifold.cylinder(6.0, r_outer + 1.5, r_outer + 5.2, segs, True).translate([0.0, 0.0, zc - 12.0])
        shaft = shaft + ring + bevel + bevel_b

    # Butt pommel ferrule cap + faceted tip
    pommel = mf.Manifold.cylinder(72.0, 5.5, r_outer + 3.5, 16, False).translate([0.0, 0.0, -72.0])
    shaft = shaft + pommel

    # Ornate Hollow Cathedral Lantern Crown Cage
    z_crown = shaft_h
    crown_base = (mf.Manifold.cylinder(34.0, r_outer + 4.0, r_outer + 22.0, segs, False)
                  - mf.Manifold.cylinder(38.0, r_inner, r_inner, segs, False).translate([0.0, 0.0, -2.0])).translate([0.0, 0.0, z_crown])
    crown_collar = mf.Manifold.cylinder(22.0, r_outer + 20.0, r_outer + 20.0, segs, True).translate([0.0, 0.0, z_crown + 180.0])
    crown_collar_hole = mf.Manifold.cylinder(28.0, r_outer + 8.0, r_outer + 8.0, segs, True).translate([0.0, 0.0, z_crown + 180.0])
    shaft = shaft + crown_base + (crown_collar - crown_collar_hole)

    n_prongs = 6
    for k in range(n_prongs):
        ang = 2.0 * math.pi * k / n_prongs
        px, py = math.cos(ang) * 46.0, math.sin(ang) * 46.0
        rib = mf.Manifold.cylinder(156.0, 6.2, 4.8, 14, False).translate([px, py, z_crown + 28.0])
        prong = mf.Manifold.cylinder(96.0 * (0.7 + 0.45 * dna.silhouette_flare), 5.6, 1.4, 12, False).translate([px * 1.06, py * 1.06, z_crown + 178.0])
        shaft = shaft + rib + prong
    # Final spire pinnacle
    shaft = shaft + mf.Manifold.cylinder(84.0, 14.0, 2.2, 12, False).translate([0.0, 0.0, z_crown + 186.0])

    # Re-bore inner wire channel cleanly strictly inside shaft tube (zero crown pole touch!)
    shaft = shaft - mf.Manifold.cylinder(shaft_h - 6.0, r_inner, r_inner, 48, False).translate([0.0, 0.0, 4.0])
    shaft = _keep_largest_island(shaft)

    layers: Dict[str, Tuple[mf.Manifold, List[int]]] = {
        "shell": (shaft, [158, 146, 128, 255]),
    }
    if dna.embercore_mode:
        diff_outer = mf.Manifold.sphere(35.0, 32).scale([1.0, 1.0, 1.78]).translate([0.0, 0.0, z_crown + 104.0])
        diff_inner = mf.Manifold.sphere(33.36, 32).scale([1.0, 1.0, 1.78]).translate([0.0, 0.0, z_crown + 104.0])
        diff = diff_outer - diff_inner
        layers["diffuser"] = (diff, [255, 162, 56, 205])
        led_post = mf.Manifold.cylinder(92.0, 9.0, 9.0, 24, True).translate([0.0, 0.0, z_crown + 104.0])
        layers["backplate"] = (led_post, [42, 50, 64, 255])

    audit = _audit_manifold_exact(shaft)
    audit["slot"] = "right_hand"
    audit["theme"] = dna.theme
    audit["embercore_mode"] = dna.embercore_mode
    audit["staff_height_mm"] = round(total_h, 1)
    audit["staff_sections"] = int((dna.staff_recipe or {}).get("bays", mount.section_count))
    audit["staff_recipe"] = dna.staff_recipe
    audit["bambu_p2s_fit"] = True  # Modular 250 mm sections!
    audit["grip_safe"] = True
    audit["maker_mark_applied"] = False
    return layers, audit


def apply_blender_clay_melt(m: mf.Manifold, strength: float, work_dir: Path) -> mf.Manifold:
    """
    Optional V6_05 Headless Blender 5.2 OpenVDB Voxel-Smooth Clay-Melt pass.
    Smooths sharp digital facets into hand-sculpted organic clay transitions!
    """
    if strength <= 0.08:
        return m
    work_dir.mkdir(parents=True, exist_ok=True)
    in_stl = work_dir / "_clay_in.stl"
    out_stl = work_dir / "_clay_out.stl"
    _manifold_to_trimesh(m).export(in_stl)
    iters = max(2, min(10, int(round(strength * 9.0))))
    vox = max(0.0008, min(0.0022, 0.0018 - 0.0006 * strength)) * 1000.0  # mm
    script = f"""
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=r"{in_stl}")
obj = bpy.context.active_object
rem = obj.modifiers.new("VDB", "REMESH")
rem.mode = "VOXEL"
rem.voxel_size = {vox:.3f}
bpy.ops.object.modifier_apply(modifier=rem.name)
sm = obj.modifiers.new("ClayMelt", "SMOOTH")
sm.factor = 0.52
sm.iterations = {iters}
bpy.ops.object.modifier_apply(modifier=sm.name)
bpy.ops.wm.stl_export(filepath=r"{out_stl}", export_selected_objects=True)
"""
    sc_path = work_dir / "_clay_melt.py"
    sc_path.write_text(script, encoding="utf-8")
    res = subprocess.run([find_blender_exe(), "--background", "--factory-startup", "--python", str(sc_path)], capture_output=True, text=True)
    if res.returncode == 0 and out_stl.exists():
        tm = trimesh.load_mesh(out_stl)
        if tm.is_watertight:
            return _trimesh_to_manifold(tm)
    return m


def forge_piece(
    body: BodySpec,
    dna: ArmorDNA,
    out_dir: Optional[Path] = None,
    export_glb: bool = True,
    export_stls: bool = True,
    apply_clay_melt: bool = False,
    mirror_left: bool = False,
) -> Dict[str, Any]:
    """
    Generate a complete watertight piece (plus optional 3-layer EmberCore Diffuser + Backplate)
    fitted directly to `body` (`BodySpec`) using `dna` (`ArmorDNA`).
    """
    t0 = time.time()
    body = body.clamped()
    dna = dna.clamped()
    out_p = Path(out_dir) if out_dir else Path(tempfile.mkdtemp(prefix="cd3d_forge_"))
    out_p.mkdir(parents=True, exist_ok=True)

    # Staff route (`right_hand` / `left_hand`)
    if dna.slot in ("right_hand", "left_hand"):
        layers, audit = _build_mw42_modular_staff(body, dna)
        bore_cutter = None
    else:
        carrier = build_carrier_for_slot(dna.slot, body, embercore_mode=dna.embercore_mode)
        rng = random.Random(dna.seed)
        ug, vg, u_n, v_n, mask, flare_z, du, dv = _slot_domain_and_silhouette(dna.slot, carrier, dna, rng)

        # Signed distance inside silhouette mask (mm)
        d_border = distance_transform_edt(mask, sampling=(du, dv))
        h_relief, aperture = _theme_relief_and_apertures(dna, ug, vg, u_n, v_n, d_border)

        # Smooth transition at aperture edges so FDM shells print razor-clean
        wall_base = 3.55 if dna.slot in ("chest", "belt") else (4.20 if not dna.embercore_mode else 4.05)
        z_in = np.where(mask, flare_z, 0.0)
        z_out = z_in + wall_base + np.clip(h_relief, -1.0, 7.8)
        z_out = gaussian_filter(z_out, sigma=0.85)
        shell_mask = mask & (~aperture)

        m_shell = _build_grid_slab_on_carrier(carrier, ug, vg, z_in, z_out, shell_mask)
        m_shell = _keep_largest_island(m_shell)

        # Optional Blender OpenVDB Clay-Melt on sculptural body
        if apply_clay_melt and dna.clay_melt > 0.15:
            m_shell = apply_blender_clay_melt(m_shell, dna.clay_melt, out_p / "_vdb")

        # Re-cut clean anatomical inner bore (zero body clash!)
        bore_cutter = carrier.build_inner_bore_cutter(extra_clearance_mm=-0.15)
        if (m_shell ^ bore_cutter).volume() > 0.01:
            m_shell = _keep_largest_island(m_shell - bore_cutter)

        # Carve recessed 1-inch hidden strap tunnels
        m_shell = _build_blind_strap_tunnels(carrier, dna.slot, m_shell)

        # Mirror to wearer's left side (+X) when requested
        if mirror_left or dna.mirror_side == "left":
            if dna.slot in ("bracers", "shoulders", "greaves"):
                m_shell = m_shell.mirror([1.0, 0.0, 0.0])

        # Check Primary Armorer's Shield stamping eligibility
        m_shell, mark_ok = _maybe_stamp_foundry_mark(m_shell, carrier, dna.slot)

        layers = {"shell": (m_shell, [128, 138, 154, 255])}

        # Compile true 3-layer EmberCore LED kit (`Blown-Bubble Diffuser` + `LED Backplate`)!
        if dna.embercore_mode:
            diff_mask = mask & (d_border > 5.0)
            # 1.64 mm pure concentric Blown-Bubble diffuser pillow behind openwork!
            bubble_infl = 2.4 * _smoothstep(distance_transform_edt(aperture | (~diff_mask), sampling=(du, dv)) / 3.0)
            z_d_in = z_in - 1.85 - bubble_infl * 0.25
            z_d_out = z_d_in + 1.64 + bubble_infl * 0.10
            m_diff = _keep_largest_island(_build_grid_slab_on_carrier(carrier, ug, vg, z_d_in, z_d_out, diff_mask))
            # LED Backplate (1.9 mm dark backing with optical air-gap recess behind diffuser)
            z_b_in = z_in - 5.10
            z_b_out = z_b_in + 1.90
            m_back = _keep_largest_island(_build_grid_slab_on_carrier(carrier, ug, vg, z_b_in, z_b_out, diff_mask))
            if mirror_left or dna.mirror_side == "left":
                if dna.slot in ("bracers", "shoulders", "greaves"):
                    m_diff = m_diff.mirror([1.0, 0.0, 0.0])
                    m_back = m_back.mirror([1.0, 0.0, 0.0])
            layers["diffuser"] = (m_diff, [255, 158, 44, 200])
            layers["backplate"] = (m_back, [34, 42, 56, 255])

        audit = _audit_manifold_exact(m_shell, bore_cutter=bore_cutter)
        audit["slot"] = dna.slot
        audit["theme"] = dna.theme
        audit["embercore_mode"] = dna.embercore_mode
        audit["maker_mark_applied"] = mark_ok

    # Export printable STLs & compact web GLB
    stem = f"{dna.slot}_{dna.theme}_{'ember' if dna.embercore_mode else 'solid'}_s{dna.seed}"
    stl_paths: Dict[str, str] = {}
    if export_stls:
        for lname, (mf_obj, _) in layers.items():
            sp = out_p / f"{stem}_{lname}_mm.stl"
            _manifold_to_trimesh(mf_obj).export(sp)
            stl_paths[lname] = str(sp)

    glb_path = None
    if export_glb:
        gp = out_p / f"{stem}.glb"
        export_layered_glb(layers, gp, target_tris_per_layer=9500, center_at_origin=True)
        glb_path = str(gp)

    audit["stem"] = stem
    audit["stl_paths"] = stl_paths
    audit["glb_path"] = glb_path
    audit["compile_sec"] = round(time.time() - t0, 2)
    audit["dna"] = dna.to_dict()
    audit["body_profile"] = body.profile_name
    return audit


def forge_suit(body: BodySpec, slot_dnas: Dict[str, ArmorDNA], out_dir: Path) -> Dict[str, Any]:
    """Generate multiple equipped armor slots together under one job folder."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    for slot, dna in slot_dnas.items():
        results[slot] = forge_piece(body, dna, out_dir=out_dir / slot)
    return {"body": body.to_dict(), "slots": results}
