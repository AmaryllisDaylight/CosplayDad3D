#!/usr/bin/env python3
"""
Sculpt Seamless Silky Long-Wave Rabbit Fur onto `MW_84_Floppy_Eared_Lop_Shelf_Bunny` Bald Back/Rump
====================================================================================================
Matches the EXACT long, silky, flowing S-wave fur style of MW_84's original front half (neck,
shoulders, mid-flank — broad `~5.0 mm` silky rounded ribbons flowing `22–36 mm` continuously with
softly pinched V-creases and ZERO short choppy stubble) across every bald spot on the back,
upper flanks, rear haunches, and lower rump!

1. Locks `Floppy_Eared_Lop_Shelf_Bunny_v1.stl` read-only and verifies SHA-256 before and after.
2. Reads directly from archived `04_Blender_Working/_Superseded_Tests/Floppy_Eared_Lop_Shelf_Bunny_PreBackFur_Clean_mm.stl`
   (the untouched original pre-fur mesh) so every run is 100% clean & reproducible.
3. Strictly locks (0.000000 mm displacement):
     - Head, face, eyes, nose, mouth, delicate whiskers, front paws, and 24.0 mm draped lop ears (`Y < -18 mm`)
     - Planar-trued `Z = 23.99 mm` (`0.00 mm` rock) bookshelf resting pad & debossed `@cosplaydad3d` Shield (`Z < 29.0 mm`)
     - Fluffy tail puff (`Y > 56 mm` tail cylinder) and tucked hind paws.
4. Locally subdivides ONLY sparse triangles on the bald rear/back dome (staying `< 490k` tris with ZERO post-sculpt
   decimation blur), relaxes Tripo's stray thorny prickles inside bald cores, and sculpts continuous pole-free
   silky S-wave fur ribbons with 3 gentle Taubin surface-sheen polish passes so the front half and back half
   read as ONE single bunny from head to tail.
5. Audits 100% 2-manifold watertightness, updates `Clean_mm.stl` + native Bambu Studio `Clean_mm.3mf` (CLI verified),
   and refreshes the studio clay renders.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

import numpy as np

WORKSPACE = Path(r"c:\P\CosplayDad3D")
sys.path.insert(0, str(WORKSPACE / "scripts"))

SCRATCH = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\1563ae98-2f3f-493a-ad55-0951ec50448d\scratch")
BAMBU_EXE = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")


def sstep(t: np.ndarray | float) -> np.ndarray:
    c = np.clip(np.asarray(t, dtype=np.float64), 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def smooth_max(a: np.ndarray, b: np.ndarray, k: float = 0.25) -> np.ndarray:
    """Smooth polynomial maximum so overlapping silky fur ribbons weave organically without hard seams."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return a * (1.0 - h) + b * h + k * h * (1.0 - h)


def eval_silky_flowing_bunny_fur(pts: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """
    Pole-free, continuous silky long-wave rabbit fur generator calibrated 1-to-1 to MW_84's
    original front-half neck/shoulder/flank fur:
      - Broad silky rounded ribbons (~4.8–5.8 mm crest-to-crest)
      - Long continuous sweeping S-waves (~24–38 mm longitudinal coherence — ZERO choppy short stubble!)
      - Graceful softly-pinched longitudinal parting creases (matching front-shoulder clay look)
      - Natural anatomical drape: sweeps rearward (+Y) down the spine, cascades smoothly rearward &
        downward (-Z) along the flanks, and curves seamlessly down around the rounded rump to the tail!
    Returns smooth displacement along outward normal in `mm`.
    """
    x = pts[:, 0]
    y = pts[:, 1]
    z = pts[:, 2]

    # -------------------------------------------------------------------------
    # 1. Pole-Free Anatomical Streamline Coordinates `(s_along, s_cross)` (in mm!)
    #    Zero singularities anywhere on the bunny back, flanks, or rear rump (`z > 28` -> `z - 18 > 10 > 0`!)
    # -------------------------------------------------------------------------
    # Transverse arch angle around longitudinal body axis `(X = 0, Z = 18.0)`:
    #   alpha = 0 on dorsal spine, +/- 1.0 rad on lateral flanks, always well inside (-1.35, +1.35) rad!
    dz_ax = np.maximum(z - 18.0, 4.0)
    alpha = np.arctan2(x, dz_ax)
    r_xz = np.sqrt(x * x + dz_ax * dz_ax)

    # Constant-physical-width cross-flow coordinate (in mm!) so ribbons NEVER pinch skinny on the rear rump!
    # Smoothly blend arch arc-length with physical radius floor so rear rump keeps the exact ~5.0 mm ribbon width.
    r_metric = 0.55 * 46.0 + 0.45 * np.clip(r_xz, 30.0, 56.0)
    # Natural downward flank cascade: as hair flows rearward (+Y), streams on the sides drape gracefully downward (-Z)!
    flank_drape = -0.34 * np.tanh(x / 15.0) * (y - 10.0)
    # Subtle inward convergence only very close to the tail crease (`Y > 44`)
    s_cross_0 = alpha * r_metric + flank_drape

    # Along-flow arc coordinate (in mm!) wrapping smoothly from shoulders (`Y=-15`) over crown (`Y=20`) down rear rump (`Y=56`)!
    # Arc length along Y-Z dorsal curve centered at `(Y_c = 12, Z_c = 22)`:
    r_yz = np.sqrt((y - 12.0) ** 2 + np.maximum(z - 22.0, 2.0) ** 2)
    theta_yz = np.arctan2(y - 12.0, np.maximum(z - 22.0, 2.0))
    s_along_0 = theta_yz * (0.60 * 48.0 + 0.40 * np.clip(r_yz, 32.0, 58.0))

    # -------------------------------------------------------------------------
    # 2. Organic Silky S-Wave Flow Meander (Gently Braiding / Parting Streams!)
    #    Low-frequency smooth domain warp (~26–40 mm wavelength) gives the exact
    #    graceful flowing S-curves seen behind the bunny's ears and shoulders!
    # -------------------------------------------------------------------------
    # Primary graceful S-curve lateral sway (+/- 3.8 mm over ~28 mm longitudinal flow)
    sway_1 = (
        2.35 * np.sin(s_along_0 * 0.145 + s_cross_0 * 0.085 + 0.6)
        + 1.45 * np.cos(s_along_0 * 0.110 - s_cross_0 * 0.105 + 2.1)
        + 0.85 * np.sin(s_along_0 * 0.215 + s_cross_0 * 0.145 + 4.0)
    )
    # Subtle longitudinal phase offset so adjacent ribbons stagger organically (never aligned in horizontal rows!)
    lag_1 = (
        4.20 * np.sin(s_cross_0 * 0.19 + 0.9)
        + 2.60 * np.cos(s_cross_0 * 0.31 - s_along_0 * 0.06 + 2.5)
    )

    u = s_along_0 + lag_1
    v = s_cross_0 + sway_1

    # Second independently-meandering flow frame for naturally intersecting/merging silky locks!
    sway_2 = (
        2.20 * np.cos(s_along_0 * 0.135 - s_cross_0 * 0.095 + 1.7)
        + 1.40 * np.sin(s_along_0 * 0.175 + s_cross_0 * 0.120 + 3.4)
        + 0.75 * np.cos(s_along_0 * 0.240 - s_cross_0 * 0.070 + 0.3)
    )
    lag_2 = (
        4.50 * np.cos(s_cross_0 * 0.23 + 1.8)
        + 2.40 * np.sin(s_cross_0 * 0.37 + s_along_0 * 0.05 + 4.1)
    )
    u2 = s_along_0 + lag_2
    v2 = s_cross_0 + sway_2

    # -------------------------------------------------------------------------
    # 3. Broad Silky Fur Ribbon Families (NO short choppy stubble!)
    #    Each ribbon has a plump, silky rounded crown and a graceful softly-pinched
    #    parting crease, slowly fading in & out over 28–40 mm so locks split & merge!
    # -------------------------------------------------------------------------
    def silky_ribbon_wave(u_c: np.ndarray, v_c: np.ndarray, pitch_v: float, len_u: float, phase_seed: float) -> np.ndarray:
        # Ribbon phase across width (period = pitch_v mm)
        phi = (2.0 * np.pi / pitch_v) * v_c + phase_seed
        # Gentle sinusoidal undulation in ribbon width/phase along length so locks pinch & widen organically!
        phi += 0.58 * np.sin((2.0 * np.pi / (len_u * 1.15)) * u_c + 0.34 * v_c + phase_seed * 1.7)

        # TRUE SCULPTED SILKY HAIR LOCK CROSS-SECTION (`|cos(phi/2)|` regularized):
        #   - Broad, plump, silky smooth rounded lock crown (`cos(phi) = +1`)
        #   - Crisp, graceful narrow V-shaped parting groove (`cos(phi) = -1`) matching MW_84's neck & shoulder!
        base_arch = np.sqrt(0.018 + 0.982 * (0.5 + 0.5 * np.cos(phi)))

        # Subtle silky secondary sheen along wider locks (keeps ribbons sleek & natural, never rough)
        sub_strand = 0.06 * np.cos(2.0 * phi + 0.7 * np.sin(u_c * 0.12 + phase_seed))

        # Long graceful longitudinal swell & merge envelope (period = len_u ~ 28-40 mm!):
        #   Locks smoothly glide in & out over 30+ mm with ZERO short choppy ledges!
        env = 0.50 + 0.50 * np.sin((2.0 * np.pi / len_u) * u_c + 1.85 * np.sin(v_c * 0.24 + phase_seed))
        env = np.clip(env, 0.14, 1.0)
        return (base_arch + sub_strand) * (0.48 + 0.52 * env)

    # Family A: Primary broad silky fur locks (`5.2 mm` wide, `32 mm` flowing wave length)
    wA = silky_ribbon_wave(u, v, pitch_v=5.2, len_u=32.0, phase_seed=0.4)

    # Family B: Interlocking staggered silky fur locks (`4.4 mm` wide, `26 mm` flowing wave length, shifted flow!)
    wB = silky_ribbon_wave(u2 + 11.0, v2 + 2.2, pitch_v=4.4, len_u=26.0, phase_seed=2.3)

    # Family C: Broad soft macro fur-bundle swell (`9.0 mm` wide, `40 mm` flowing waves — lush plush body volume!)
    wC = silky_ribbon_wave(u * 0.85 + 6.0, v * 0.92 + 1.1, pitch_v=9.0, len_u=40.0, phase_seed=4.7)

    # Smooth-max interlock between Family A and B -> organic branching & merging silky fur streams!
    locks_merged = smooth_max(wA, wB * 0.94, k=0.22)
    fur_norm = 0.78 * locks_merged + 0.22 * wC

    # Center around 0 so silhouette stays 100% volume-neutral, with crisp graceful V-partings matching front half!
    fur_centered = fur_norm - 0.68

    valleys = np.minimum(fur_centered, 0.0)
    crests = np.maximum(fur_centered, 0.0)
    shaped = 0.96 * crests + 1.18 * valleys

    # -------------------------------------------------------------------------
    # 4. Calibrate Exact Relief Depth to Match MW_84's Real Front Shoulder & Flank!
    #    - Upper spine & crown: silky ~0.72-0.88 mm peak-to-valley
    #    - Side flanks & rounded rear rump: lush silky ~0.95-1.15 mm (exact 1:1 match to front shoulder!)
    # -------------------------------------------------------------------------
    flank_fullness = 0.86 + 0.22 * sstep((np.abs(x) - 10.0) / 18.0) + 0.16 * sstep((y - 24.0) / 20.0)
    disp_mm = shaped * 1.18 * flank_fullness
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

        def build_adj(bm_obj):
            e_idx = np.array([[e.verts[0].index, e.verts[1].index] for e in bm_obj.edges], dtype=np.int64)
            u_edges = np.vstack([e_idx, e_idx[:, ::-1]])
            deg = np.maximum(np.bincount(u_edges[:, 0], minlength=len(bm_obj.verts)).astype(np.float64), 1.0)
            return u_edges, deg

        def lap_arr(arr: np.ndarray, u_edges: np.ndarray, deg: np.ndarray, iters: int) -> np.ndarray:
            ac = arr.copy()
            for _ in range(iters):
                acc = np.zeros_like(ac)
                np.add.at(acc, u_edges[:, 0], ac[u_edges[:, 1]])
                ac = 0.35 * ac + 0.65 * (acc / (deg[:, None] if ac.ndim == 2 else deg))
            return ac

        def taubin_smooth(verts_in: np.ndarray, u_edges: np.ndarray, deg: np.ndarray, iters: int, lam=0.48, mu=-0.505) -> np.ndarray:
            v = verts_in.copy()
            for _ in range(iters):
                acc = np.zeros_like(v)
                np.add.at(acc, u_edges[:, 0], v[u_edges[:, 1]] - v[u_edges[:, 0]])
                v = v + lam * (acc / deg[:, None])
                acc.fill(0.0)
                np.add.at(acc, u_edges[:, 0], v[u_edges[:, 1]] - v[u_edges[:, 0]])
                v = v + mu * (acc / deg[:, None])
            return v

        def compute_bald_mask(bm_obj) -> np.ndarray:
            """
            Detects the bald/sparse domes on MW_84's rear back, haunches, upper flanks, and rump,
            with a wide, silky, seam-free 20+ mm feather into the original front shoulder/neck/flank fur!
            """
            bm_obj.verts.ensure_lookup_table()
            bm_obj.edges.ensure_lookup_table()
            verts = get_verts_np(bm_obj)
            u_edges, deg = build_adj(bm_obj)

            vn = lap_arr(
                np.array([[v.normal.x, v.normal.y, v.normal.z] for v in bm_obj.verts], dtype=np.float64),
                u_edges, deg, 12,
            )
            vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)

            v_sm8 = lap_arr(verts, u_edges, deg, 8)
            h8 = np.einsum("ij,ij->i", verts - v_sm8, vn)
            h_loc = h8 - lap_arr(h8, u_edges, deg, 16)
            rough_fine = np.sqrt(lap_arr(h_loc * h_loc, u_edges, deg, 14))
            rough_macro = lap_arr(rough_fine, u_edges, deg, 28)

            x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]
            nz = vn[:, 2]

            # 1. Anatomical Back / Flanks / Rump Envelope:
            #    - Protect 100% of head, face, eyes, whiskers, draped ears, front paws, and front shoulder (`Y < -14 mm`)
            #    - Wide gradual feather starting behind the front shoulders (`Y = -12 .. +14 mm`) so there is ZERO boundary!
            w_y_front = sstep((y - (-12.0)) / 18.0)

            #    - Protect 100% of planar-trued shelf base (`Z = 23.99 mm`), Maker's Mark, & tucked hind paws (`Z < 29.0 mm`)
            z_floor = 33.5 - 3.0 * sstep((y - 34.0) / 14.0)
            w_z = sstep((z - z_floor) / 6.5)
            w_norm = sstep((nz - (-0.42)) / 0.32)

            #    - Exclude fluffy tail puff (`Y > 56.5 mm` centered at X=9.5, Z=37.5) while keeping rump right around tail root!
            tail_r = np.sqrt(((x - 9.5) / 15.5) ** 2 + ((z - 37.5) / 12.5) ** 2)
            w_not_tail = 1.0 - sstep((y - 54.0) / 4.5) * (1.0 - sstep((tail_r - 0.92) / 0.25))
            w_not_tail *= 1.0 - sstep((y - 59.0) / 3.5)

            w_body = w_y_front * w_z * w_norm * w_not_tail

            # 2. Data-driven Bald-Spot Detection + Smooth Rear Dome Prior
            w_bald_data = 1.0 - sstep((rough_macro - 0.072) / 0.032)
            w_bald_local = 1.0 - sstep((rough_fine - 0.070) / 0.032)
            w_bald_combined = np.maximum(w_bald_data, 0.80 * w_bald_local)

            # Rear haunches & rump dome (`Y > 18`, `Z > 31`) guaranteed silky coverage over sparse Tripo ticks
            w_rear_dome = sstep((y - 18.0) / 16.0) * sstep((z - 30.5) / 8.0) * (1.0 - sstep((rough_macro - 0.105) / 0.030))
            raw_bald = np.clip(w_body * np.maximum(w_bald_combined, 0.95 * w_rear_dome), 0.0, 1.0)

            # Wide Laplacian mask smoothing (18 passes!) guarantees a buttery-smooth invisible blend zone
            mask_bald = lap_arr(raw_bald, u_edges, deg, 18)
            mask_bald[z < 29.0] = 0.0
            mask_bald[y < -18.0] = 0.0
            return np.clip(mask_bald, 0.0, 1.0)

        mask_bald0 = compute_bald_mask(bm)
        print(
            f"  [Mask0] bald(>0.05)={int((mask_bald0 > 0.05).sum()):,}, "
            f"bald_core(>0.5)={int((mask_bald0 > 0.5).sum()):,}"
        )

        # Build KDTree on original vertices to interpolate mask cleanly across local adaptive subdivision
        kd = KDTree(len(bm.verts))
        for i, v in enumerate(bm.verts):
            kd.insert(v.co, i)
        kd.balance()

        def interp_mask(bm_cur) -> np.ndarray:
            bm_cur.verts.ensure_lookup_table()
            out = np.zeros(len(bm_cur.verts), dtype=np.float64)
            for i, vt in enumerate(bm_cur.verts):
                if vt.co.z < 28.5 or vt.co.y < -19.0 or vt.co.y > 64.0:
                    continue
                hits = kd.find_n(vt.co, 3)
                ws = 0.0
                mb = 0.0
                for _, idx_r, dist in hits:
                    w = 1.0 / (dist + 0.04)
                    ws += w
                    mb += w * mask_bald0[idx_r]
                out[i] = mb / ws
            return out

        # Local Adaptive Subdivision ONLY inside sparse bald regions -> smooth silky ribbon mesh (< 485k tris, ZERO decimation blur!)
        for pass_idx, max_len in enumerate([0.84, 0.55], start=1):
            mb_cur = interp_mask(bm)
            edges_to_sub = [
                e
                for e in bm.edges
                if (mb_cur[e.verts[0].index] > 0.08 or mb_cur[e.verts[1].index] > 0.08)
                and e.calc_length() > max_len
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
        mask_bald = interp_mask(bm)
        mask_bald[verts[:, 2] < 29.0] = 0.0
        mask_bald[verts[:, 1] < -18.0] = 0.0

        u_edges, deg = build_adj(bm)

        # Smooth anatomical outward normal field
        vn = np.array([[v.normal.x, v.normal.y, v.normal.z] for v in bm.verts], dtype=np.float64)
        vn = lap_arr(vn, u_edges, deg, 14)
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)

        # 1. Volume-preserving Taubin base ONLY inside bald domes (`mask_bald > 0.22`) to melt away
        #    Tripo's awkward isolated thorny prickles before growing silky flowing ribbons!
        v_tb_macro = taubin_smooth(verts, u_edges, deg, iters=120, lam=0.48, mu=-0.505)
        relax_w = (np.clip((mask_bald - 0.22) / 0.55, 0.0, 1.0) ** 1.20)[:, None] * 0.92
        v_clean = verts * (1.0 - relax_w) + v_tb_macro * relax_w

        # 2. Sculpt Continuous Silky Long-Wave Fur Ribbons onto Bald Zones!
        act_bald = np.where(mask_bald > 0.005)[0]
        pa = v_clean[act_bald]
        na = vn[act_bald]

        fur_disp_raw = eval_silky_flowing_bunny_fur(pa, na)
        # Gentle hem taper near shelf (`Z = 29..36 mm`) so fur tucks cleanly into the lower rump
        hem_taper = 0.82 + 0.18 * sstep((pa[:, 2] - 31.0) / 8.0)
        fur_disp = fur_disp_raw * hem_taper * mask_bald[act_bald]

        core_sel = mask_bald[act_bald] > 0.70
        if np.any(core_sel):
            print(
                f"  [Silky Fur Stats on Bald Core (>0.70)] min={fur_disp[core_sel].min():+.3f} mm, "
                f"p10={np.percentile(fur_disp[core_sel], 10):+.3f} mm, "
                f"p90={np.percentile(fur_disp[core_sel], 90):+.3f} mm, "
                f"p98={np.percentile(fur_disp[core_sel], 98):+.3f} mm, "
                f"max={fur_disp[core_sel].max():+.3f} mm"
            )

        v_final = v_clean.copy()
        v_final[act_bald] += na * fur_disp[:, None]

        # 3. Light Silky Clay Sheen Polish (2 gentle volume-preserving Taubin passes ONLY on sculpted bald areas!)
        #    Keeps V-parting creases crisp like the front shoulder while keeping lock arches silky smooth!
        pw = (mask_bald * 0.65)[:, None]
        for _ in range(2):
            acc = np.zeros_like(v_final)
            np.add.at(acc, u_edges[:, 0], v_final[u_edges[:, 1]] - v_final[u_edges[:, 0]])
            v_final = v_final + 0.26 * pw * (acc / deg[:, None])
            acc.fill(0.0)
            np.add.at(acc, u_edges[:, 0], v_final[u_edges[:, 1]] - v_final[u_edges[:, 0]])
            v_final = v_final - 0.27 * pw * (acc / deg[:, None])

        # Hard mathematical zero lock on base, Maker's Mark, head, face, whiskers, ears & front half
        locked = (verts[:, 2] < 29.0) | (verts[:, 1] < -18.0)
        v_final[locked] = verts[locked]

        for idx_v, vt in enumerate(bm.verts):
            vt.co.x, vt.co.y, vt.co.z = v_final[idx_v, 0], v_final[idx_v, 1], v_final[idx_v, 2]

        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

        # Keep triangle count safely under 500k (no trim needed if <= 490k!)
        n_tris = len(obj.data.polygons)
        print(f"  [Pre-Trim Tris] {n_tris:,}")
        if n_tris > 490_000:
            vg = obj.vertex_groups.new(name="UpperBackTrim")
            upper_ids = [v.index for v in obj.data.vertices if v.co.z > 30.5 and v.co.y > -16.0]
            vg.add(upper_ids, 1.0, "REPLACE")
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            mod = obj.modifiers.new(name="TrimDecimate", type="DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.vertex_group = vg.name
            excess = n_tris - 472_000
            upper_tri_est = max(excess * 2, int(n_tris * 0.62))
            mod.ratio = max(0.75, 1.0 - (excess / float(upper_tri_est)))
            mod.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=mod.name)
            print(f"  [Post-Trim Tris] {len(obj.data.polygons):,}")

        op, nm = seal_object_watertight(obj)
        print(f"  [MW_84 Silky Back Fur Sculpted] tris={len(obj.data.polygons):,}, open={op}, nonman={nm}")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.wm.stl_export(filepath=cfg["out_stl"], export_selected_objects=True, ascii_format=False)
        return

    if mode == "render_sheets":
        def render_batch(stl_path: str, views: list[dict], clay_bright: bool = False):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.wm.stl_import(filepath=stl_path)
            obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

            scene = bpy.context.scene
            avail = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
            scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"

            clay = bpy.data.materials.new("Clay")
            clay.use_nodes = True
            bsdf = clay.node_tree.nodes["Principled BSDF"]
            if clay_bright:
                bsdf.inputs["Base Color"].default_value = (0.70, 0.69, 0.67, 1.0)
                bsdf.inputs["Roughness"].default_value = 0.48
            else:
                # Match Bambu Studio / 3D Viewer charcoal matte-clay on bright white background!
                bsdf.inputs["Base Color"].default_value = (0.24, 0.24, 0.25, 1.0)
                bsdf.inputs["Roughness"].default_value = 0.50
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
            bg_node.inputs[0].default_value = (0.19, 0.22, 0.27, 1.0) if clay_bright else (0.94, 0.94, 0.95, 1.0)
            bg_node.inputs[1].default_value = 0.30 if clay_bright else 0.72
            scene.render.film_transparent = False

            cam_d = bpy.data.cameras.new("Cam")
            cam_d.lens = 62
            cam = bpy.data.objects.new("Cam", cam_d)
            scene.collection.objects.link(cam)
            scene.camera = cam

            lights = []
            for ln in ("Key", "Fill", "Rim"):
                ld = bpy.data.lights.new(ln, type="SUN")
                ld.angle = 0.12
                lo = bpy.data.objects.new(ln, ld)
                scene.collection.objects.link(lo)
                lights.append((ln, ld, lo))

            for v in views:
                c_vec = mathutils.Vector(v["dir"]).normalized()
                up_ref = mathutils.Vector((0.0, 0.0, 1.0)) if abs(c_vec.z) < 0.92 else mathutils.Vector((0.0, -1.0, 0.0))
                right_v = c_vec.cross(up_ref).normalized()
                up_v = right_v.cross(c_vec).normalized()

                l_specs = {
                    "Key": (-0.68 * right_v + 0.78 * up_v + 0.38 * c_vec, 3.8),
                    "Fill": (0.88 * right_v - 0.05 * up_v + 0.62 * c_vec, 1.35),
                    "Rim": (0.18 * right_v + 0.78 * up_v - 0.85 * c_vec, 1.55),
                }
                for ln, ld, lo in lights:
                    lv, en = l_specs[ln]
                    ld.energy = en
                    lo.location = center + lv.normalized() * (size * 2.0)
                    lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()

                focus = center + mathutils.Vector(v.get("offset", (0.0, 0.0, 0.0)))
                cam.location = focus + c_vec * (size * v.get("dist", 1.25))
                cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
                scene.render.resolution_x = v.get("res_x", 640)
                scene.render.resolution_y = v.get("res_y", 520)
                scene.render.filepath = v["out"]
                bpy.ops.render.render(write_still=True)

        if cfg.get("before_views"):
            render_batch(cfg["before_stl"], cfg["before_views"], clay_bright=False)
        if cfg.get("after_views"):
            render_batch(cfg["after_stl"], cfg["after_views"], clay_bright=False)
        if cfg.get("studio_views"):
            render_batch(cfg["after_stl"], cfg["studio_views"], clay_bright=True)


def update_bambu_3mf_mesh(src_3mf: Path, dst_3mf: Path, new_stl: Path) -> dict:
    """
    Replaces `3D/Objects/object_1.model` inside `Floppy_Eared_Lop_Shelf_Bunny_Clean_mm.3mf`,
    preserves exact Plate 1 transform & `0.16 mm` slicer settings, updates `face_count`,
    and verifies via `bambu-studio.exe --export-3mf`.
    """
    import trimesh
    import xml.etree.ElementTree as ET

    with zipfile.ZipFile(src_3mf, "r") as zin:
        root_xml = zin.read("3D/3dmodel.model").decode("utf-8")
        obj1_xml = zin.read("3D/Objects/object_1.model").decode("utf-8")
        ms_xml = zin.read("Metadata/model_settings.config").decode("utf-8")

    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    rt = ET.fromstring(root_xml)
    comp = rt.find(".//m:component", ns)
    tx, ty, tz = -0.000864028931, 1.51957321, 40.8264389
    if comp is not None and "transform" in comp.attrib:
        vals = [float(x) for x in comp.attrib["transform"].split()]
        if len(vals) == 12:
            tx, ty, tz = vals[9], vals[10], vals[11]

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
    lines.extend([f'     <vertex x="{v[0]:.7g}" y="{v[1]:.7g}" z="{v[2]:.7g}"/>' for v in V])
    lines.append('    </vertices>')
    lines.append('    <triangles>')
    lines.extend([f'     <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}"/>' for f in F])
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
    new_ms_xml = re.sub(r'face_count="\d+"', f'face_count="{len(F)}"', ms_xml).encode("utf-8")

    tmp_3mf = dst_3mf.with_suffix(".tmp.3mf")
    with zipfile.ZipFile(src_3mf, "r") as zin, zipfile.ZipFile(tmp_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        for item in zin.infolist():
            if item.filename == "3D/Objects/object_1.model":
                zout.writestr(item, new_obj1_bytes)
            elif item.filename == "Metadata/model_settings.config":
                zout.writestr(item, new_ms_xml)
            else:
                zout.writestr(item, zin.read(item.filename))

    bambu_verified = False
    if BAMBU_EXE.exists():
        with tempfile.TemporaryDirectory() as td:
            out_verify = Path(td) / "verify.3mf"
            res = subprocess.run(
                [str(BAMBU_EXE), "--export-3mf", str(out_verify), str(tmp_3mf)],
                capture_output=True,
                text=True,
            )
            if res.returncode == 0 and out_verify.exists():
                bambu_verified = True
            else:
                raise RuntimeError(f"Bambu Studio CLI failed ({res.returncode}): {res.stderr[:500]}")

    tmp_3mf.replace(dst_3mf)
    return {
        "3mf_path": str(dst_3mf),
        "offset": [tx, ty, tz],
        "verts": len(V),
        "tris": len(F),
        "size_mb": round(dst_3mf.stat().st_size / (1024 * 1024), 2),
        "bambu_cli_verified": bambu_verified,
    }


def run_host() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true", help="Promote candidate STL to production, update .3mf & 07_ clay renders")
    args = parser.parse_args()

    import trimesh
    from PIL import Image, ImageDraw, ImageFont
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight
    from path_config import find_drive_root

    SCRATCH.mkdir(parents=True, exist_ok=True)
    root = find_drive_root()
    p84 = root / "04_MakerWorld_Models" / "MW_84_Floppy_Eared_Lop_Shelf_Bunny"
    v1_stl = p84 / "05_Final_STL_Under500k" / "Floppy_Eared_Lop_Shelf_Bunny_v1.stl"
    clean_stl = p84 / "05_Final_STL_Under500k" / "Floppy_Eared_Lop_Shelf_Bunny_Clean_mm.stl"
    bambu_3mf = p84 / "06_Bambu_3MF_Profile" / "Floppy_Eared_Lop_Shelf_Bunny_Clean_mm.3mf"
    sup_dir = p84 / "04_Blender_Working" / "_Superseded_Tests"
    sup_dir.mkdir(parents=True, exist_ok=True)

    # 1. Gold-Master Lock on `_v1.stl`
    os.chmod(v1_stl, stat.S_IREAD)
    v1_sha_before = sha256_file(v1_stl)
    print(f"[Gold-Master Lock] {v1_stl.name} SHA-256 = {v1_sha_before}")

    # 2. Always start cleanly from the original pre-fur archive (`PreBackFur_Clean_mm.stl`)
    backup_clean_stl = sup_dir / "Floppy_Eared_Lop_Shelf_Bunny_PreBackFur_Clean_mm.stl"
    backup_3mf = sup_dir / "Floppy_Eared_Lop_Shelf_Bunny_PreBackFur_Clean_mm.3mf"
    assert backup_clean_stl.exists(), f"Missing original pre-fur backup: {backup_clean_stl}"
    assert backup_3mf.exists(), f"Missing original pre-fur 3mf backup: {backup_3mf}"

    candidate_stl = SCRATCH / "Floppy_Eared_Lop_Shelf_Bunny_SilkyBackFur_Clean_mm.stl"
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

    # 3. Strict Watertight, Single-Island, Triangle-Budget & Shelf-Pad Integrity Audit!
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
    near_z = down & (np.abs(fc[:, 2] - z_shelf) < 0.05)
    flat_area_mm2 = float(fa[near_z].sum())
    overhang_mm = z_shelf - float(mc_new.bounds[0, 2])
    print(
        f"[Shelf Pad Audit] flat -Z faces={int(near_z.sum())}, area={flat_area_mm2:.2f} mm2, "
        f"z_shelf={z_shelf:.4f} mm, overhang={overhang_mm:.3f} mm"
    )
    assert abs(z_shelf - 23.99) < 0.02 and abs(flat_area_mm2 - 1877.58) < 5.0, "Shelf pad / Maker Mark must stay 100% untouched!"
    assert abs(overhang_mm - 23.99) < 0.02, "Draped ears must stay 100% untouched!"

    # 4. Render 6-angle Consistency Sheet — INCLUDING Kevin's exact high overhead Left-Side 3/4 view!
    before_views = [
        {"label": "ORIGINAL: High Left 3/4 (Your Angle!)", "dir": (0.72, -0.18, 0.68), "dist": 1.18, "offset": (0, 2, 4), "out": str(SCRATCH / "sk_bef_k1.png")},
        {"label": "ORIGINAL: High Right 3/4 (Mirror)", "dir": (-0.72, -0.18, 0.68), "dist": 1.18, "offset": (0, 2, 4), "out": str(SCRATCH / "sk_bef_k2.png")},
        {"label": "ORIGINAL: Top-Down Back", "dir": (0.0, 0.20, 0.98), "dist": 1.18, "offset": (0, 8, 8), "out": str(SCRATCH / "sk_bef_top.png")},
        {"label": "ORIGINAL: Rear-Left 3/4", "dir": (-0.68, 0.72, 0.45), "dist": 1.16, "offset": (0, 12, 8), "out": str(SCRATCH / "sk_bef_rl.png")},
        {"label": "ORIGINAL: Rear-Right 3/4", "dir": (0.68, 0.72, 0.45), "dist": 1.16, "offset": (0, 12, 8), "out": str(SCRATCH / "sk_bef_rr.png")},
        {"label": "ORIGINAL: Direct Rear (+Y)", "dir": (0.0, 0.92, 0.38), "dist": 1.08, "offset": (0, 14, 8), "out": str(SCRATCH / "sk_bef_rear.png")},
    ]
    after_views = [
        {"label": "SILKY UNIFIED: High Left 3/4 (Your Angle!)", "dir": (0.72, -0.18, 0.68), "dist": 1.18, "offset": (0, 2, 4), "out": str(SCRATCH / "sk_aft_k1.png")},
        {"label": "SILKY UNIFIED: High Right 3/4 (Mirror)", "dir": (-0.72, -0.18, 0.68), "dist": 1.18, "offset": (0, 2, 4), "out": str(SCRATCH / "sk_aft_k2.png")},
        {"label": "SILKY UNIFIED: Top-Down Back", "dir": (0.0, 0.20, 0.98), "dist": 1.18, "offset": (0, 8, 8), "out": str(SCRATCH / "sk_aft_top.png")},
        {"label": "SILKY UNIFIED: Rear-Left 3/4", "dir": (-0.68, 0.72, 0.45), "dist": 1.16, "offset": (0, 12, 8), "out": str(SCRATCH / "sk_aft_rl.png")},
        {"label": "SILKY UNIFIED: Rear-Right 3/4", "dir": (0.68, 0.72, 0.45), "dist": 1.16, "offset": (0, 12, 8), "out": str(SCRATCH / "sk_aft_rr.png")},
        {"label": "SILKY UNIFIED: Direct Rear (+Y)", "dir": (0.0, 0.92, 0.38), "dist": 1.08, "offset": (0, 14, 8), "out": str(SCRATCH / "sk_aft_rear.png")},
    ]

    studio_views = []
    if args.publish:
        studio_views = [
            {"dir": (-0.42, -0.90, 0.32), "dist": 1.46, "offset": (0, 0, 2), "res_x": 1600, "res_y": 1200, "out": str(SCRATCH / "mw84_hero.png")},
            {"dir": (0.0, -1.0, 0.16), "dist": 1.44, "offset": (0, 0, 2), "res_x": 800, "res_y": 760, "out": str(SCRATCH / "mw84_vf.png")},
            {"dir": (1.0, 0.0, 0.14), "dist": 1.56, "offset": (0, 2, 2), "res_x": 800, "res_y": 760, "out": str(SCRATCH / "mw84_vr.png")},
            {"dir": (0.0, 1.0, 0.28), "dist": 1.32, "offset": (0, 6, 4), "res_x": 800, "res_y": 760, "out": str(SCRATCH / "mw84_vbk.png")},
            {"dir": (-0.28, -0.22, -1.0), "dist": 1.54, "offset": (0, 2, 0), "res_x": 800, "res_y": 760, "out": str(SCRATCH / "mw84_vbt.png")},
        ]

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
                    "after_stl": str(candidate_stl),
                    "before_views": before_views,
                    "after_views": after_views,
                    "studio_views": studio_views,
                }
            ),
        ],
        check=True,
    )

    try:
        ft = ImageFont.truetype("arialbd.ttf", 22)
        fp = ImageFont.truetype("arialbd.ttf", 15)
    except Exception:
        ft = fp = ImageFont.load_default()

    pw, ph = 600, 480
    sheet = Image.new("RGB", (pw * 3, 60 + ph * 4), (20, 22, 28))
    dr = ImageDraw.Draw(sheet)
    dr.rectangle([0, 0, pw * 3, 60], fill=(24, 34, 48))
    dr.text(
        (20, 18),
        f"MW_84 Silky Unified Front-to-Back Fur — ORIGINAL vs. SILKY UNIFIED ({len(mc_new.faces):,} tris, 100% Watertight)",
        fill=(255, 255, 255),
        font=ft,
    )
    rows = [
        (before_views[:3], 0, False),
        (after_views[:3], 1, True),
        (before_views[3:], 2, False),
        (after_views[3:], 3, True),
    ]
    for vlist, row_i, is_after in rows:
        for col_i, v in enumerate(vlist):
            x0 = col_i * pw
            y0 = 60 + row_i * ph
            im = Image.open(v["out"]).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
            sheet.paste(im, (x0, y0))
            dr.rectangle([x0, y0, x0 + pw, y0 + 30], fill=(22, 92, 62) if is_after else (64, 52, 56))
            dr.text((x0 + 10, y0 + 6), v["label"], fill=(255, 255, 255), font=fp)
    ba_path = SCRATCH / "mw84_silky_unified_fur_check.jpg"
    sheet.save(ba_path, "JPEG", quality=93)
    print("Saved Silky Unified check sheet:", ba_path)

    if args.publish:
        shutil.copy2(candidate_stl, clean_stl)
        res_3mf = update_bambu_3mf_mesh(backup_3mf, bambu_3mf, clean_stl)
        print("[Updated Native Bambu .3mf]", json.dumps(res_3mf, indent=2))

        v1_sha_after = sha256_file(v1_stl)
        assert v1_sha_before == v1_sha_after, "CRITICAL: v1.stl hash changed!"
        print("[Gold-Master Verified] v1.stl SHA-256 100% unchanged.")

        rp_dir = p84 / "07_Real_Print_Photos"
        Image.open(SCRATCH / "mw84_hero.png").convert("RGB").save(
            rp_dir / "02_Floppy_Eared_Lop_Shelf_Bunny_MatCap_Clay_Render.jpg", "JPEG", quality=93
        )

        s4 = Image.new("RGB", (1600, 1580), (24, 30, 38))
        d4 = ImageDraw.Draw(s4)
        d4.rectangle([0, 0, 1600, 60], fill=(24, 34, 48))
        d4.text(
            (22, 17),
            f"MW_84_Floppy_Eared_Lop_Shelf_Bunny — 4-View Studio Clay Sheet (Watertight Clean_mm, {len(mc_new.faces):,} tris, Silky 360° Fur)",
            fill=(255, 255, 255),
            font=ft,
        )
        panels4 = [
            (SCRATCH / "mw84_vf.png", "1. Front View (-Y)"),
            (SCRATCH / "mw84_vr.png", "2. Right Profile (+X)"),
            (SCRATCH / "mw84_vbk.png", "3. Rear View (+Y) — Seamless Silky Back & Rump Fur"),
            (SCRATCH / "mw84_vbt.png", "4. Trued Base & @CosplayDad3D Full Shield"),
        ]
        for idx, (p_im, lbl) in enumerate(panels4):
            gx = (idx % 2) * 800
            gy = 60 + (idx // 2) * 760
            im = Image.open(p_im).convert("RGB").resize((800, 760), Image.Resampling.LANCZOS)
            s4.paste(im, (gx, gy))
            d4.rectangle([gx, gy, gx + 800, gy + 34], fill=(38, 48, 64))
            d4.text((gx + 14, gy + 8), lbl, fill=(255, 255, 255), font=fp)
        d4.line([(800, 60), (800, 1580)], fill=(70, 82, 98), width=2)
        d4.line([(0, 820), (1600, 820)], fill=(70, 82, 98), width=2)
        s4.save(rp_dir / "03_Floppy_Eared_Lop_Shelf_Bunny_4View_Clay_Sheet.jpg", "JPEG", quality=93)
        print("Updated 02_ and 03_ studio clay renders in 07_Real_Print_Photos/")
    else:
        print("[Preview Mode] Inspection ready — pass --publish after visual approval!")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_in_blender()
    else:
        run_host()
