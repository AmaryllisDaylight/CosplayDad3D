#!/usr/bin/env python3
"""
Sculpt Seamless Multi-Scale Cephalopod Dermal Papillae onto `MW_91_Curled_Tentacle_Shelf_Octopus` Bald Rear Head
================================================================================================================
1. Locks `Curled_Tentacle_Shelf_Octopus_v1.stl` read-only and verifies its SHA-256 before and after.
2. Archives the pre-fix `Curled_Tentacle_Shelf_Octopus_Clean_mm.stl` and `.3mf` into
   `04_Blender_Working/_Superseded_Tests/`.
3. Detects the exact featureless Tripo rear-camera blind-spot on the posterior mantle dome (`Y > 18..81 mm`,
   `Z > 37.5..99.3 mm`, `|X| < 36 mm`, curvature-free roughness `< 0.064 mm`) while protecting 100% of:
     - All 8 tentacles & suction cups
     - Both eyes, brow ridges, and existing front/lateral skin texture
     - The planar-trued `Z = 20.72 mm` (`0.00 mm` rock) bookshelf pads and `20.72 mm` front draped tentacles.
4. Locally subdivides ONLY the sparse bald rear mantle triangles in Headless Blender 5.2 `bmesh` (2 passes down
   to `~0.30 mm` edge length) and displaces a 3D isotropic, pole-free, domain-warped **multi-scale cephalopod
   dermal papillae field**:
     - Primary rounded dome warts/tubercles (`3.85 mm` 3D jittered Voronoi cells, bimodal organic clustering,
       `+0.34..+0.56 mm` rounded domes with `-0.085 mm` dermal crease moats)
     - Secondary interstitial micro-tubercles (`2.05 mm` 3D jittered cells, `+0.18..+0.25 mm` in skin valleys)
     - Subtle leathery circumferential mantle skin folds (`±0.07 mm`) that break up concentric FDM layer rings.
5. Verifies 100% 2-manifold watertightness (`open_edges == 0`, `nonmanifold_edges == 0`, `degenerate_tris == 0`,
   `islands == 1`), updates `06_Bambu_3MF_Profile/Curled_Tentacle_Shelf_Octopus_Clean_mm.3mf` in-place, updates
   `03_Curled_Tentacle_Shelf_Octopus_4View_Clay_Sheet.jpg`, and renders a 3-panel `BEFORE vs. AFTER` sheet.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import zipfile

import numpy as np

WORKSPACE = Path(r"c:\P\CosplayDad3D")
sys.path.insert(0, str(WORKSPACE / "scripts"))

SCRATCH = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\fd5f8cc1-de35-40d1-89b5-2faec6239ec9\scratch")


def sstep(t: np.ndarray | float) -> np.ndarray:
    c = np.clip(np.asarray(t, dtype=np.float64), 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def eval_domain_warp_3d(pts: np.ndarray, freq: float, amp_mm: float, seed: float = 0.0) -> np.ndarray:
    """Smooth C-infinity 3D divergence-balanced spatial warp so warts never align on a regular lattice."""
    x = pts[:, 0] * freq
    y = pts[:, 1] * freq
    z = pts[:, 2] * freq
    wx = (
        0.52 * np.sin(y * 1.17 + z * 0.83 + 0.6 + seed)
        + 0.31 * np.cos(z * 1.63 - x * 0.71 + 2.1 + seed)
        + 0.19 * np.sin(x * 2.11 + y * 1.49 + 3.8 + seed)
    ) * amp_mm
    wy = (
        0.52 * np.cos(z * 1.13 - x * 0.89 + 1.4 + seed)
        + 0.31 * np.sin(x * 1.57 + y * 0.77 + 2.9 + seed)
        + 0.19 * np.cos(y * 2.07 - z * 1.43 + 0.3 + seed)
    ) * amp_mm
    wz = (
        0.52 * np.sin(x * 1.21 + y * 0.81 + 2.7 + seed)
        + 0.31 * np.cos(y * 1.61 - z * 0.73 + 0.9 + seed)
        + 0.19 * np.sin(z * 2.03 + x * 1.53 + 4.5 + seed)
    ) * amp_mm
    return pts + np.column_stack([wx, wy, wz])


def eval_3d_papillae_layer(
    pts_warped: np.ndarray,
    normals: np.ndarray,
    pitch_mm: float,
    radius_min_frac: float,
    radius_max_frac: float,
    quiet_prob: float,
    seed_offset: float,
    with_moat: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Evaluates a 3D tangent-projected isotropic jittered-cell rounded wart/papilla layer with ZERO UV poles,
    ZERO spherical stretching, and 100% full peak height directly on the curved 2-manifold surface!
    Returns:
      - `height`: normalized bump profile (`~ -0.22 .. +1.0`)
      - `cover`: `[0..1]` footprint mask of active warts (used to place secondary bumps in interstitial valleys)
    """
    u = pts_warped / float(pitch_mm)
    base_ijk = np.floor(u).astype(np.int64)
    n = len(pts_warped)

    best_h = np.zeros(n, dtype=np.float64)
    moat_acc = np.zeros(n, dtype=np.float64)
    cover = np.zeros(n, dtype=np.float64)

    for dx in (-1, 0, 1):
        ix = base_ijk[:, 0] + dx
        for dy in (-1, 0, 1):
            iy = base_ijk[:, 1] + dy
            for dz in (-1, 0, 1):
                iz = base_ijk[:, 2] + dz

                # Fast deterministic 3D spatial hashes in [0, 1)
                h0 = np.sin(ix * 127.1 + iy * 311.7 + iz * 74.7 + seed_offset) * 43758.5453123
                r0 = h0 - np.floor(h0)
                h1 = np.sin(ix * 269.5 + iy * 183.3 + iz * 246.1 + seed_offset * 1.37) * 43758.5453123
                r1 = h1 - np.floor(h1)
                h2 = np.sin(ix * 419.2 + iy * 371.9 + iz * 128.5 + seed_offset * 1.91) * 43758.5453123
                r2 = h2 - np.floor(h2)
                h3 = np.sin(ix * 93.7 + iy * 517.3 + iz * 389.1 + seed_offset * 2.43) * 43758.5453123
                r3 = h3 - np.floor(h3)

                # Organic center jitter inside cell (0.16 .. 0.84)
                c = np.column_stack([ix + 0.16 + 0.68 * r0, iy + 0.16 + 0.68 * r1, iz + 0.16 + 0.68 * r2])
                delta = u - c
                d_n_signed = np.einsum("ij,ij->i", delta, normals)
                d_perp = np.abs(d_n_signed)
                w_slab = sstep((0.64 - d_perp) / 0.22)

                # Project onto local 2D surface tangent plane so every wart hits 100% peak dome height on the skin!
                d_tan_vec = delta - d_n_signed[:, None] * normals
                ang = r3 * 6.28318
                d_par = np.linalg.norm(d_tan_vec, axis=1) * (1.0 + 0.13 * np.sin(ang + delta[:, 0] * 2.1))

                # Bimodal biological clustering: quiet skin gaps + medium rounded warts + prominent hero papillae!
                active = sstep((r3 - quiet_prob) / 0.08) * w_slab
                amp = active * (0.48 + 0.56 * (r1 ** 0.70))
                rad = radius_min_frac + (radius_max_frac - radius_min_frac) * r2

                q = d_par / np.maximum(rad, 1e-4)
                # Broader, softer organic octopus papilla dome (`C^1` smooth, flatter crown matching Tripo front)
                inside = np.maximum(0.0, 1.0 - q * q)
                dome = (inside ** 1.08) * amp

                best_h = np.maximum(best_h, dome)
                cover = np.maximum(cover, sstep((1.05 - q) / 0.28) * active)

                if with_moat:
                    # Soft dermal skin-crease dimple ring right around the base of each primary wart (`q in [0.85..1.38]`)
                    ring = np.exp(-(((q - 1.08) / 0.22) ** 2)) * active * (0.65 + 0.35 * r1)
                    moat_acc = np.maximum(moat_acc, ring)

    if with_moat:
        height = best_h - 0.22 * moat_acc * (1.0 - 0.65 * cover)
    else:
        height = best_h
    return height, cover


def eval_octopus_dermal_papillae_3d(pts: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """
    Combines:
      1. Broad, soft-crowned primary cephalopod dermal warts (`~4.65 mm` pitch, organic clustering, flatter dome)
      2. Sparse secondary micro-tubercles (`~2.55 mm` pitch, `quiet_prob=0.42` so it never looks uniformly pebbled)
      3. Richer broad leathery muscular mantle folds / skin creases (`±0.14 mm`) matching Tripo's front/side skin!
    Returns displacement in `mm`.
    """
    # 1. Primary broader/softer dome warts (clustered, non-uniform)
    p1 = eval_domain_warp_3d(pts, freq=0.078, amp_mm=2.15, seed=0.4)
    h_primary, cov_primary = eval_3d_papillae_layer(
        p1,
        normals,
        pitch_mm=4.65,
        radius_min_frac=0.35,
        radius_max_frac=0.54,
        quiet_prob=0.33,
        seed_offset=1.7,
        with_moat=True,
    )

    # 2. Sparse secondary tubercles nestled in valleys (dialed back so skin reads leathery, not uniform beadwork)
    p2 = eval_domain_warp_3d(pts, freq=0.125, amp_mm=1.20, seed=5.6)
    h2, _ = eval_3d_papillae_layer(
        p2,
        normals,
        pitch_mm=2.55,
        radius_min_frac=0.30,
        radius_max_frac=0.45,
        quiet_prob=0.42,
        seed_offset=14.9,
        with_moat=False,
    )
    h_secondary = h2 * (1.0 - 0.85 * cov_primary)

    # 3. Broader leathery muscular mantle skin folds & creases matching Tripo's side cheek wrinkles
    pw = eval_domain_warp_3d(pts, freq=0.085, amp_mm=2.8, seed=9.2)
    folds1 = np.sin(pw[:, 2] * 0.56 + pw[:, 0] * 0.24) * np.cos(pw[:, 1] * 0.46 - pw[:, 0] * 0.34)
    folds2 = np.sin(pw[:, 0] * 0.68 - pw[:, 1] * 0.51 + pw[:, 2] * 0.32)
    leathery = 0.145 * (0.38 - np.abs(0.58 * folds1 + 0.42 * folds2)) + 0.055 * folds1

    disp_mm = 0.88 * (0.58 * h_primary + 0.21 * h_secondary + leathery - 0.065)
    return disp_mm


def run_in_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    from mathutils.kdtree import KDTree

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    mode = cfg["mode"]
    from manifold_seal_utils import seal_object_watertight

    if mode == "sculpt":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.stl_import(filepath=cfg["in_stl"])
        obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bm.normal_update()

        def get_verts_np(bm_obj) -> np.ndarray:
            return np.array([[v.co.x, v.co.y, v.co.z] for v in bm_obj.verts], dtype=np.float64)

        def compute_bald_mantle_mask(bm_obj) -> np.ndarray:
            bm_obj.verts.ensure_lookup_table()
            bm_obj.edges.ensure_lookup_table()
            verts = get_verts_np(bm_obj)
            e_idx = np.array([[e.verts[0].index, e.verts[1].index] for e in bm_obj.edges], dtype=np.int64)
            u_edges = np.vstack([e_idx, e_idx[:, ::-1]])
            deg = np.maximum(np.bincount(u_edges[:, 0], minlength=len(verts)).astype(np.float64), 1.0)

            def lap_arr(arr: np.ndarray, iters: int) -> np.ndarray:
                ac = arr.copy()
                for _ in range(iters):
                    acc = np.zeros_like(ac)
                    np.add.at(acc, u_edges[:, 0], ac[u_edges[:, 1]])
                    ac = 0.35 * ac + 0.65 * (acc / (deg[:, None] if ac.ndim == 2 else deg))
                return ac

            vn = lap_arr(np.array([[v.normal.x, v.normal.y, v.normal.z] for v in bm_obj.verts], dtype=np.float64), 10)
            vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)

            v_sm6 = lap_arr(verts, 6)
            h6 = np.einsum("ij,ij->i", verts - v_sm6, vn)
            # Subtract local mean curvature so spherical dome radius doesn't masquerade as texture!
            h_loc = h6 - lap_arr(h6, 14)
            rough = np.sqrt(lap_arr(h_loc * h_loc, 14))

            x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]
            nx, ny, nz = vn[:, 0], vn[:, 1], vn[:, 2]

            # 1. Strict 3D Octopus Mantle Bulb Envelope (covers full lateral mantle cheeks up to |X|<=37mm above Z=48,
            #    while excluding 100% of lateral curled tentacles at |X|>46mm, eyes, & Z=20.72 base):
            x_lim = 32.5 + 5.5 * sstep((z - 46.0) / 10.0)
            w_x = 1.0 - sstep((np.abs(x) - x_lim) / 5.5)
            # Diagonal anatomical plane: reaches forward across the smooth lateral cheek crescent while protecting eyes
            y_front_gate = 28.0 - 0.34 * np.clip(z - 40.0, 0.0, 58.0)
            w_y = sstep((y - y_front_gate) / 11.0)
            # Protect neck crease and everything near/below Z = 37.5 mm (shelf base is Z = 20.72 mm)
            z_neck_floor = 37.5 + 3.5 * (1.0 - sstep((y - 34.0) / 14.0))
            w_z = sstep((z - z_neck_floor) / 5.5)
            # Outward mantle dome + lateral cheeks + rear overhanging mantle belly
            w_norm = sstep((ny + 0.55 * np.maximum(nz, -0.35) + 0.48 * np.abs(nx) - (-0.12)) / 0.25)

            w_mantle = w_x * w_y * w_z * w_norm

            # 2. Data-driven baldness weight (closes 100% of the smooth lateral cheek crescent up to rough ~ 0.072):
            w_bald = 1.0 - sstep((rough - 0.068) / 0.028)
            w_rear_halo = 0.28 * sstep((y - 30.0) / 14.0) * sstep((z - 52.0) / 12.0) * (1.0 - sstep((rough - 0.090) / 0.025))
            raw_mask = np.clip(w_mantle * np.maximum(w_bald, w_rear_halo), 0.0, 1.0)

            # Hard zero lock below Z = 35.0 mm so shelf pads & tentacles are mathematically 0.000000 displacement!
            smooth_mask = lap_arr(raw_mask, 12)
            smooth_mask[z < 35.0] = 0.0
            return np.clip(smooth_mask, 0.0, 1.0)

        mask0 = compute_bald_mantle_mask(bm)
        print(f"  [Mask0] active verts (>0.05)={int((mask0 > 0.05).sum()):,}, core (>0.5)={int((mask0 > 0.5).sum()):,}")

        # Build KDTree on original vertices to interpolate `mask0` cleanly after local adaptive subdivision!
        kd = KDTree(len(bm.verts))
        for i, v in enumerate(bm.verts):
            kd.insert(v.co, i)
        kd.balance()

        def interp_mask(bm_cur) -> np.ndarray:
            bm_cur.verts.ensure_lookup_table()
            out = np.zeros(len(bm_cur.verts), dtype=np.float64)
            for i, vt in enumerate(bm_cur.verts):
                if vt.co.z < 34.5 or abs(vt.co.x) > 43.0 or vt.co.y < 2.0:
                    continue
                hits = kd.find_n(vt.co, 3)
                ws = 0.0
                ms = 0.0
                for _, idx_r, dist in hits:
                    w = 1.0 / (dist + 0.04)
                    ws += w
                    ms += w * mask0[idx_r]
                out[i] = ms / ws
            return out

        # Local Adaptive Subdivision (2 passes on sparse 1.5mm rear edges -> uniform ~0.36mm micro-sculpt mesh, <460k tris with ZERO decimation blur!)
        for pass_idx, max_len in enumerate([0.70, 0.42], start=1):
            m_cur = interp_mask(bm)
            edges_to_sub = [
                e
                for e in bm.edges
                if (m_cur[e.verts[0].index] > 0.03 or m_cur[e.verts[1].index] > 0.03) and e.calc_length() > max_len
            ]
            print(f"  [Subdivide Pass {pass_idx} (> {max_len:.2f} mm)] edges={len(edges_to_sub):,}")
            if edges_to_sub:
                bmesh.ops.subdivide_edges(bm, edges=edges_to_sub, cuts=1, use_grid_fill=True)
                bmesh.ops.triangulate(bm, faces=bm.faces[:])
                bm.normal_update()

        print(f"  [Locally Subdivided Mesh] verts={len(bm.verts):,}, tris={len(bm.faces):,}")

        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        verts = get_verts_np(bm)
        mask_hi = interp_mask(bm)
        mask_hi[verts[:, 2] < 35.0] = 0.0

        e_idx = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges], dtype=np.int64)
        u_edges = np.vstack([e_idx, e_idx[:, ::-1]])
        deg = np.maximum(np.bincount(u_edges[:, 0], minlength=len(verts)).astype(np.float64), 1.0)

        # Shrinkage-free Taubin pass inside deep bald core (`mask_hi > 0.6`) to erase decimation planar facets
        v_tb = verts.copy()
        for _ in range(14):
            acc = np.zeros_like(v_tb)
            np.add.at(acc, u_edges[:, 0], v_tb[u_edges[:, 1]] - v_tb[u_edges[:, 0]])
            v_tb = v_tb + 0.48 * (acc / deg[:, None])
            acc.fill(0.0)
            np.add.at(acc, u_edges[:, 0], v_tb[u_edges[:, 1]] - v_tb[u_edges[:, 0]])
            v_tb = v_tb - 0.505 * (acc / deg[:, None])

        vn = np.array([[v.normal.x, v.normal.y, v.normal.z] for v in bm.verts], dtype=np.float64)
        for _ in range(10):
            acc = np.zeros_like(vn)
            np.add.at(acc, u_edges[:, 0], vn[u_edges[:, 1]])
            vn = 0.35 * vn + 0.65 * (acc / deg[:, None])
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)

        smooth_blend = (np.clip((mask_hi - 0.35) / 0.65, 0.0, 1.0) ** 1.5)[:, None] * 0.75
        v_clean = verts * (1.0 - smooth_blend) + v_tb * smooth_blend

        act = np.where(mask_hi > 0.005)[0]
        pa = v_clean[act]
        na = vn[act]

        disp_raw = eval_octopus_dermal_papillae_3d(pa, na)
        # Slightly fuller relief on upper/mid dome, tapering gently near lower rear under-chin (`Z < 44`)
        under_taper = 0.72 + 0.28 * sstep((pa[:, 2] - 40.0) / 14.0)
        disp_mm = disp_raw * under_taper * mask_hi[act]
        core_sel = mask_hi[act] > 0.75

        print(
            f"  [Displacement Stats on Bald Core (>0.75)] min={disp_mm[core_sel].min():+.3f} mm, "
            f"p90={np.percentile(disp_mm[core_sel], 90):+.3f} mm, "
            f"p98={np.percentile(disp_mm[core_sel], 98):+.3f} mm, max={disp_mm[core_sel].max():+.3f} mm"
        )

        v_final = v_clean.copy()
        v_final[act] += na * disp_mm[:, None]

        for idx_v, vt in enumerate(bm.verts):
            vt.co.x, vt.co.y, vt.co.z = v_final[idx_v, 0], v_final[idx_v, 1], v_final[idx_v, 2]

        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

        # Keep triangle count crisp & compact (< 480k, well under 500k!)
        n_tris = len(obj.data.polygons)
        if n_tris > 475_000:
            vg = obj.vertex_groups.new(name="UpperTrim")
            upper_ids = [v.index for v in obj.data.vertices if v.co.z > 35.5]
            vg.add(upper_ids, 1.0, "REPLACE")
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            mod = obj.modifiers.new(name="TrimDecimate", type="DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.vertex_group = vg.name
            # Compute ratio relative to upper group so total tris lands around ~355k
            excess = n_tris - 355_000
            upper_tri_est = max(excess * 2, int(n_tris * 0.45))
            mod.ratio = max(0.45, 1.0 - (excess / float(upper_tri_est)))
            mod.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=mod.name)

        op, nm = seal_object_watertight(obj)
        print(f"  [MW_91 Rear Head Texture Sculpted] tris={len(obj.data.polygons):,}, open={op}, nonman={nm}")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.wm.stl_export(filepath=cfg["out_stl"], export_selected_objects=True, ascii_format=False)
        return

    if mode == "render_sheets":
        def render_view(stl_path: str, out_png: str, cam_dir: tuple[float, float, float], dist_mult: float, focus_offset=(0.0, 0.0, 0.0), res=(760, 660)):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.wm.stl_import(filepath=stl_path)
            obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

            scene = bpy.context.scene
            avail = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
            scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"

            clay = bpy.data.materials.new("Clay")
            clay.use_nodes = True
            bsdf = clay.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = (0.24, 0.25, 0.27, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.52
            obj.data.materials.append(clay)

            min_v = mathutils.Vector((1e9, 1e9, 1e9))
            max_v = mathutils.Vector((-1e9, -1e9, -1e9))
            for c in obj.bound_box:
                wc = obj.matrix_world @ mathutils.Vector(c)
                for k in range(3):
                    min_v[k] = min(min_v[k], wc[k])
                    max_v[k] = max(max_v[k], wc[k])
            center = (min_v + max_v) * 0.5
            size = (max_v - min_v).length

            if not scene.world:
                scene.world = bpy.data.worlds.new("W")
            scene.world.use_nodes = True
            bg_node = scene.world.node_tree.nodes["Background"]
            bg_node.inputs[0].default_value = (0.85, 0.86, 0.88, 1.0)
            bg_node.inputs[1].default_value = 0.26
            scene.render.film_transparent = True
            scene.render.image_settings.color_mode = "RGBA"

            # Grazing studio three-point lighting relative to camera so rear dome relief pops cleanly
            c_vec = mathutils.Vector(cam_dir).normalized()
            up_ref = mathutils.Vector((0.0, 0.0, 1.0)) if abs(c_vec.z) < 0.92 else mathutils.Vector((0.0, 1.0, 0.0))
            right_v = c_vec.cross(up_ref).normalized()
            up_v = right_v.cross(c_vec).normalized()

            for ln, l_vec, en in [
                ("Key", (-0.65 * right_v + 0.85 * up_v + 0.55 * c_vec), 4.2),
                ("Fill", (0.95 * right_v + 0.15 * up_v + 0.65 * c_vec), 1.45),
                ("Rim", (0.20 * right_v + 0.75 * up_v - 0.85 * c_vec), 1.7),
            ]:
                ld = bpy.data.lights.new(ln, type="SUN")
                ld.energy = en
                ld.angle = 0.11
                lo = bpy.data.objects.new(ln, ld)
                scene.collection.objects.link(lo)
                lo.location = center + l_vec.normalized() * (size * 2.0)
                lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()

            cam_d = bpy.data.cameras.new("Cam")
            cam_d.lens = 60
            cam = bpy.data.objects.new("Cam", cam_d)
            scene.collection.objects.link(cam)
            scene.camera = cam

            focus = center + mathutils.Vector(focus_offset)
            cam.location = focus + c_vec * (size * dist_mult)
            up_axis = "Y"
            cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", up_axis).to_euler()

            scene.render.resolution_x = res[0]
            scene.render.resolution_y = res[1]
            scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)

        # 1. Before vs After panels (175deg Rear, Macro Right-Rear 3/4 Seam)
        render_view(cfg["before_stl"], cfg["bef_rear_png"], (0.08, 1.0, 0.24), 1.32, focus_offset=(0.0, 14.0, 14.0))
        render_view(cfg["after_stl"], cfg["aft_rear_png"], (0.08, 1.0, 0.24), 1.32, focus_offset=(0.0, 14.0, 14.0))
        render_view(cfg["after_stl"], cfg["aft_seam_png"], (0.78, 0.72, 0.30), 0.96, focus_offset=(4.0, 16.0, 18.0))

        # 2. Updated 4-View Clay Sheet panels + Hero MatCap render for `07_Real_Print_Photos`
        render_view(cfg["after_stl"], cfg["hero_clay_png"], (-0.42, -0.92, 0.38), 1.48, res=(1600, 1200))
        render_view(cfg["after_stl"], cfg["v_front_png"], (0.0, -1.0, 0.22), 1.50, res=(800, 640))
        render_view(cfg["after_stl"], cfg["v_right_png"], (1.0, 0.0, 0.22), 1.50, res=(800, 640))
        render_view(cfg["after_stl"], cfg["v_rear_png"], (0.0, 1.0, 0.22), 1.50, res=(800, 640))
        render_view(cfg["after_stl"], cfg["v_bot_png"], (0.0, -0.08, -1.0), 1.55, res=(800, 640))


def update_bambu_3mf_mesh(src_3mf: Path, dst_3mf: Path, new_stl: Path) -> dict:
    """
    Replaces `3D/Objects/object_1.model` inside `Curled_Tentacle_Shelf_Octopus_Clean_mm.3mf` with the newly
    textured watertight mesh, subtracting the exact `<component transform>` translation `[2.01786041, 5.28502655, 49.6497955]`
    so Plate 1 placement, rotation, 0.16 mm slicer settings, and tree supports stay 100% intact!
    """
    import trimesh
    import xml.etree.ElementTree as ET

    with zipfile.ZipFile(src_3mf, "r") as zin:
        root_xml = zin.read("3D/3dmodel.model").decode("utf-8")
        obj1_xml = zin.read("3D/Objects/object_1.model").decode("utf-8")

    # Parse exact component offset from 3dmodel.model
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    rt = ET.fromstring(root_xml)
    comp = rt.find(".//m:component", ns)
    tx, ty, tz = 2.01786041, 5.28502655, 49.6497955
    if comp is not None and "transform" in comp.attrib:
        vals = [float(x) for x in comp.attrib["transform"].split()]
        if len(vals) == 12:
            tx, ty, tz = vals[9], vals[10], vals[11]

    # Preserve exact object UUID from existing object_1.model
    ot = ET.fromstring(obj1_xml)
    obj_el = ot.find(".//m:object", ns)
    p_ns = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}UUID"
    obj_uuid = obj_el.attrib.get(p_ns, "00010000-81cb-4c03-9d28-80fed5dfa1dc") if obj_el is not None else "00010000-81cb-4c03-9d28-80fed5dfa1dc"

    mesh = trimesh.load_mesh(new_stl, process=True)
    V = mesh.vertices - np.array([tx, ty, tz], dtype=np.float64)
    F = mesh.faces

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        ' <resources>',
        f'  <object id="1" p:UUID="{obj_uuid}" type="model">',
        '   <mesh>',
        '    <vertices>',
    ]
    v_lines = [f'     <vertex x="{v[0]:.7g}" y="{v[1]:.7g}" z="{v[2]:.7g}"/>' for v in V]
    lines.extend(v_lines)
    lines.append('    </vertices>')
    lines.append('    <triangles>')
    f_lines = [f'     <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}"/>' for f in F]
    lines.extend(f_lines)
    lines.extend([
        '    </triangles>',
        '   </mesh>',
        '  </object>',
        ' </resources>',
        ' <build/>',
        '</model>',
        '',
    ])
    new_obj1_bytes = "\n".join(lines).encode("utf-8")

    tmp_3mf = dst_3mf.with_suffix(".tmp.3mf")
    with zipfile.ZipFile(src_3mf, "r") as zin, zipfile.ZipFile(tmp_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        for item in zin.infolist():
            if item.filename == "3D/Objects/object_1.model":
                zout.writestr(item, new_obj1_bytes)
            else:
                zout.writestr(item, zin.read(item.filename))
    tmp_3mf.replace(dst_3mf)
    return {"3mf_path": str(dst_3mf), "offset": [tx, ty, tz], "verts": len(V), "tris": len(F), "size_mb": round(dst_3mf.stat().st_size / (1024 * 1024), 2)}


def run_host() -> None:
    import trimesh
    from PIL import Image, ImageDraw, ImageFont
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight
    from path_config import find_drive_root

    SCRATCH.mkdir(parents=True, exist_ok=True)
    root = find_drive_root()
    p91 = root / "04_MakerWorld_Models" / "MW_91_Curled_Tentacle_Shelf_Octopus"
    v1_stl = p91 / "05_Final_STL_Under500k" / "Curled_Tentacle_Shelf_Octopus_v1.stl"
    clean_stl = p91 / "05_Final_STL_Under500k" / "Curled_Tentacle_Shelf_Octopus_Clean_mm.stl"
    bambu_3mf = p91 / "06_Bambu_3MF_Profile" / "Curled_Tentacle_Shelf_Octopus_Clean_mm.3mf"
    sup_dir = p91 / "04_Blender_Working" / "_Superseded_Tests"
    sup_dir.mkdir(parents=True, exist_ok=True)

    # 1. Enforce Gold-Master read-only lock & record SHA-256 on `_v1.stl`
    os.chmod(v1_stl, stat.S_IREAD)
    v1_sha_before = sha256_file(v1_stl)
    print(f"[Gold-Master Lock] {v1_stl.name} SHA-256 = {v1_sha_before}")

    # 2. Archive pre-texture Clean_mm.stl & .3mf (idempotent if re-run!)
    backup_clean_stl = sup_dir / "Curled_Tentacle_Shelf_Octopus_PreBackTexture_Clean_mm.stl"
    backup_3mf = sup_dir / "Curled_Tentacle_Shelf_Octopus_PreBackTexture_Clean_mm.3mf"
    if not backup_clean_stl.exists():
        shutil.copy2(clean_stl, backup_clean_stl)
    if not backup_3mf.exists() and bambu_3mf.exists():
        shutil.copy2(bambu_3mf, backup_3mf)

    candidate_stl = SCRATCH / "Curled_Tentacle_Shelf_Octopus_TexturedBack_Clean_mm.stl"
    blender_exe = find_blender_exe()

    subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps({"mode": "sculpt", "in_stl": str(backup_clean_stl), "out_stl": str(candidate_stl)}),
        ],
        check=True,
    )

    # 3. Strict Watertight & Shelf-Pad Integrity Audit!
    aud = audit_stl_watertight(candidate_stl)
    print("[Watertight Audit]", json.dumps(aud, indent=2))
    assert aud["open_edges"] == 0, f"Open edges detected: {aud}"
    assert aud["nonmanifold_edges"] == 0, f"Non-manifold edges detected: {aud}"
    assert aud["degenerate_tris"] == 0, f"Degenerate tris detected: {aud}"

    mc_new = trimesh.load_mesh(candidate_stl, process=True)
    islands = mc_new.split(only_watertight=False)
    assert len(islands) == 1, f"Expected 1 connected island, got {len(islands)}"
    assert len(mc_new.faces) < 500_000, f"Triangle count {len(mc_new.faces)} exceeds 500k!"

    fn = mc_new.face_normals
    fc = mc_new.triangles_center
    fa = mc_new.area_faces
    down = fn[:, 2] < -0.999
    z_shelf = float(np.median(fc[down, 2]))
    flat_area_mm2 = float(fa[down].sum())
    overhang_mm = z_shelf - float(mc_new.bounds[0, 2])
    print(f"[Shelf Pad Audit] flat -Z faces={int(down.sum())}, area={flat_area_mm2:.2f} mm2, z_shelf={z_shelf:.4f} mm, overhang={overhang_mm:.3f} mm")
    assert abs(z_shelf - 20.72) < 0.02 and abs(flat_area_mm2 - 253.02) < 5.0, "Shelf pads must stay 100% untouched!"

    # 4. Promote to production `05_Final_STL_Under500k/Curled_Tentacle_Shelf_Octopus_Clean_mm.stl` + update `.3mf`!
    shutil.copy2(candidate_stl, clean_stl)
    res_3mf = update_bambu_3mf_mesh(backup_3mf, bambu_3mf, clean_stl)
    print("[Updated Bambu .3mf]", json.dumps(res_3mf, indent=2))

    # Verify v1 SHA-256 unchanged!
    v1_sha_after = sha256_file(v1_stl)
    assert v1_sha_before == v1_sha_after, "CRITICAL: v1.stl hash changed!"
    print("[Gold-Master Verified] v1.stl SHA-256 100% unchanged.")

    # 5. Render BEFORE vs AFTER comparison sheet + updated 02_ / 03_ Clay Renders!
    bef_rear = SCRATCH / "mw91_bef_rear.png"
    aft_rear = SCRATCH / "mw91_aft_rear.png"
    aft_seam = SCRATCH / "mw91_aft_seam.png"
    hero_clay = SCRATCH / "mw91_hero_clay.png"
    vf = SCRATCH / "mw91_vf.png"
    vr = SCRATCH / "mw91_vr.png"
    vbk = SCRATCH / "mw91_vbk.png"
    vbt = SCRATCH / "mw91_vbt.png"

    subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps(
                {
                    "mode": "render_sheets",
                    "before_stl": str(backup_clean_stl),
                    "after_stl": str(clean_stl),
                    "bef_rear_png": str(bef_rear),
                    "aft_rear_png": str(aft_rear),
                    "aft_seam_png": str(aft_seam),
                    "hero_clay_png": str(hero_clay),
                    "v_front_png": str(vf),
                    "v_right_png": str(vr),
                    "v_rear_png": str(vbk),
                    "v_bot_png": str(vbt),
                }
            ),
        ],
        check=True,
    )

    try:
        ft = ImageFont.truetype("arialbd.ttf", 22)
        fp = ImageFont.truetype("arialbd.ttf", 16)
    except Exception:
        ft = fp = ImageFont.load_default()

    # Compose 3-panel BEFORE vs AFTER sheet in SCRATCH
    W = 640 * 3
    H = 68 + 560
    sheet = Image.new("RGB", (W, H), (22, 24, 30))
    dr = ImageDraw.Draw(sheet)
    dr.rectangle([0, 0, W, 68], fill=(24, 34, 48))
    dr.text(
        (22, 20),
        f"MW_91 Octopus Rear Head Texture Restoration — BEFORE vs. AFTER ({len(mc_new.faces):,} tris, 100% Watertight 2-Manifold)",
        fill=(255, 255, 255),
        font=ft,
    )
    for idx, (p_im, lbl) in enumerate(
        [
            (bef_rear, "BEFORE: Bald Tripo Rear Mantle (175° View)"),
            (aft_rear, "AFTER: Multi-Scale Cephalopod Dermal Papillae (175°)"),
            (aft_seam, "MACRO 3/4 SEAM: Side-to-Rear Transition Check"),
        ]
    ):
        x0 = idx * 640
        rgba = Image.open(p_im).convert("RGBA").resize((640, 560), Image.Resampling.LANCZOS)
        bg = Image.new("RGBA", (640, 560), (240, 242, 246, 255))
        comp = Image.alpha_composite(bg, rgba).convert("RGB")
        sheet.paste(comp, (x0, 68))
        if idx > 0:
            dr.line([(x0, 68), (x0, H)], fill=(190, 196, 206), width=2)
        dr.rectangle([x0, 68, x0 + 640, 104], fill=(56, 62, 74) if idx == 0 else (22, 92, 62))
        dr.text((x0 + 14, 77), lbl, fill=(255, 255, 255), font=fp)

    ba_path = SCRATCH / "mw91_back_texture_before_after.jpg"
    sheet.save(ba_path, "JPEG", quality=93)
    print("Saved Before/After comparison:", ba_path)

    # Update `02_` and `03_` clay renders in `07_Real_Print_Photos/`
    rp_dir = p91 / "07_Real_Print_Photos"
    hero_rgba = Image.open(hero_clay).convert("RGBA")
    hero_bg = Image.new("RGBA", hero_rgba.size, (242, 244, 247, 255))
    Image.alpha_composite(hero_bg, hero_rgba).convert("RGB").save(
        rp_dir / "02_Curled_Tentacle_Shelf_Octopus_MatCap_Clay_Render.jpg", "JPEG", quality=93
    )

    s4 = Image.new("RGB", (1600, 1340), (240, 242, 246))
    d4 = ImageDraw.Draw(s4)
    d4.rectangle([0, 0, 1600, 60], fill=(24, 34, 48))
    d4.text(
        (20, 16),
        f"MW_91 Curled-Tentacle Shelf Octopus — 4-View Watertight Clay Sheet ({len(mc_new.faces):,} tris, 360° Dermal Texture)",
        fill=(255, 255, 255),
        font=ft,
    )
    panels4 = [
        (vf, "1. Front Bookshelf View (-Y) — 20.7 mm Draped Tentacles"),
        (vr, "2. Right Profile (+X) — Seamless Side-to-Rear Papillae"),
        (vbk, "3. Rear Mantle View (+Y) — Restored Cephalopod Warts"),
        (vbt, "4. Planar-Trued Base (-Z) — Clean Unmarked Pads (0.00 mm Rock)"),
    ]
    for idx, (p_im, lbl) in enumerate(panels4):
        gx = (idx % 2) * 800
        gy = 60 + (idx // 2) * 640
        rgba = Image.open(p_im).convert("RGBA").resize((800, 640), Image.Resampling.LANCZOS)
        bg = Image.new("RGBA", (800, 640), (242, 244, 247, 255))
        s4.paste(Image.alpha_composite(bg, rgba).convert("RGB"), (gx, gy))
        d4.rectangle([gx, gy, gx + 800, gy + 34], fill=(38, 48, 64))
        d4.text((gx + 14, gy + 8), lbl, fill=(255, 255, 255), font=fp)
    d4.line([(800, 60), (800, 1340)], fill=(190, 196, 206), width=2)
    d4.line([(0, 700), (1600, 700)], fill=(190, 196, 206), width=2)
    s4.save(rp_dir / "03_Curled_Tentacle_Shelf_Octopus_4View_Clay_Sheet.jpg", "JPEG", quality=93)
    print("Updated 02_ and 03_ clay renders in 07_Real_Print_Photos/")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_in_blender()
    else:
        run_host()
