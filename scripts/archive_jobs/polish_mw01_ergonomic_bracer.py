#!/usr/bin/env python3
"""
MW_01 EmberCore Mage Filigree Bracer — 215mm Ergonomic Bracer Sizing, C-Infinity Wrist Flare & 4x 1-Inch Strap Slots
====================================================================================================================
Applies all proven `@cosplaydad3d` Bracer Playbook (`ARMOR_PROCESSING_PLAYBOOK.md`) rules to the
diamond-mesh-repaired `MW_01` filigree bracer:
  1. Canonical Orientation & Standard Bracer Scale (`Z = 215.00 mm` upright, `X` = Left/Right,
     `-Y` = Sculpted Front Crest, `+Y` = Open Inner Forearm Channel; fits every 256^3 mm Bambu printer!).
  2. Localized C-Infinity Monotonic Wrist Un-Pinch & C-Channel Deepening (`0` boolean cuts on lower
     scroll curls, `0` broken diamond-mesh struts):
       - Opens the narrow `50.6 mm` wrist pinch (`Z = 15..65 mm`) to `~68.5-71.0 mm` clear inner width
         (`~85-88 mm` sleek outer cuff width) and deepens the shallow `30 mm` lower C-wrap to `~42-44 mm`,
         comfortably clearing an adult `66 x 44 mm` wrist with breathing room for liner / future LED stack.
       - Gently wraps the over-splayed `120 mm` upper wings (`Z = 135..170 mm`) to `~109.5 mm` outer /
         `~92 mm` inner width (matching `MW_52AL` Approved EmberCore Filigree Bracer ergonomics).
  3. Zero-Interference Recessed Rear-Flange `1-Inch` (`27.8 x 3.8 mm`) 45-Deg Diamond-Tip Strap Slots:
       - `2` lower wrist + `2` upper forearm slots seated strictly onto the inner half of the `6+ mm`
         flat rear flange (`>= 1.8 mm` inside exterior scrollwork, `0.0%` exterior detail wash-out),
         pre-slotted and fused via C++ `manifold3d` (`open_edges == 0`, `nonmanifold_edges == 0`, `islands == 1`).
"""

from __future__ import annotations

import hashlib
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path
import numpy as np
import trimesh
import manifold3d
from PIL import Image, ImageDraw

sys.path.insert(0, r"c:\P\CosplayDad3D\scripts")
from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def smoothstep(t: np.ndarray) -> np.ndarray:
    tc = np.clip(t, 0.0, 1.0)
    return tc * tc * (3.0 - 2.0 * tc)


def build_manifold_prism_from_rings(rings: list[list[tuple[float, float, float]]]) -> manifold3d.Manifold:
    """Builds an outward-oriented closed watertight quad-ring prism and converts to manifold3d.Manifold."""
    verts = []
    for r in rings:
        for pt in r:
            verts.append(pt)
    verts_arr = np.array(verts, dtype=np.float64)
    n_r = len(rings)
    m_v = len(rings[0])
    faces = []
    for i in range(n_r - 1):
        base0 = i * m_v
        base1 = (i + 1) * m_v
        for k in range(m_v):
            kn = (k + 1) % m_v
            faces.append([base0 + k, base0 + kn, base1 + kn])
            faces.append([base0 + k, base1 + kn, base1 + k])
    # End caps (fan from ring 0 and ring n_r-1)
    for k in range(1, m_v - 1):
        faces.append([0, k + 1, k])
    last = (n_r - 1) * m_v
    for k in range(1, m_v - 1):
        faces.append([last, last + k, last + k + 1])

    tm = trimesh.Trimesh(vertices=verts_arr, faces=np.array(faces, dtype=np.int64), process=True)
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
        raise RuntimeError(f"Helper prism manifold error: {m.status()}")
    return m


def main() -> None:
    scratch = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\1e776f92-1848-4efe-b9d2-0e2d2366a982\scratch")
    mw01_dir = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_01_EmberCore_Mage_Filigree_Bracer")
    stl_dir = mw01_dir / "05_Final_STL_Under500k"
    sup_dir = mw01_dir / "04_Blender_Working" / "_Superseded_Tests"
    sup_dir.mkdir(parents=True, exist_ok=True)

    v1_stl = stl_dir / "EmberCore_Mage_Bracer_v1.stl"
    src_repaired_276 = sup_dir / "EmberCore_Mage_Filigree_Bracer_276mm_LatticeRepaired_Backup.stl"
    cur_led1 = stl_dir / "EmberCore_Mage_Filigree_Bracer_LED_1_Armor_mm.stl"

    out_clean = stl_dir / "EmberCore_Mage_Filigree_Bracer_Clean_mm.stl"
    out_straps = stl_dir / "EmberCore_Mage_Filigree_Bracer_StrapSlots_mm.stl"

    # 1. Lock & hash gold-master v1.stl
    os.chmod(v1_stl, stat.S_IREAD)
    v1_sha_before = sha256_file(v1_stl)

    # Archive the 275.7mm lattice-repaired mesh once so we always can re-run cleanly from it!
    if not src_repaired_276.exists():
        shutil.copy2(cur_led1, src_repaired_276)
    print(f"[Source] Loading lattice-repaired mesh from {src_repaired_276.name}")

    tm_src = trimesh.load_mesh(src_repaired_276)
    v0 = np.asarray(tm_src.vertices, dtype=np.float64).copy()
    f0 = np.asarray(tm_src.faces, dtype=np.int64).copy()

    # 2. Canonical right-handed orientation:
    #    X = Left/Right (-Y_old), -Y = Sculpted Front (+X_old < 0), +Y = Open Inner Arm Channel, Z = Upright
    spine_x_old = float(np.median(v0[np.abs(v0[:, 1]) < 5.0, 0]))
    wing_x_old = float(np.median(v0[np.abs(v0[:, 1]) > 50.0, 0]))
    if spine_x_old < wing_x_old:
        # Right-handed +90 deg rotation around +Z: (x, y, z) -> (-y, x, z), det = +1 (preserves face winding!)
        vc = np.column_stack([-v0[:, 1], v0[:, 0], v0[:, 2]])
    else:
        # Right-handed -90 deg rotation around +Z: (x, y, z) -> (y, -x, z), det = +1
        vc = np.column_stack([v0[:, 1], -v0[:, 0], v0[:, 2]])

    # Uniform scale to TARGET_LEN_MM = 215.00 mm
    TARGET_LEN_MM = 215.0
    z_span_raw = float(vc[:, 2].max() - vc[:, 2].min())
    scale_215 = TARGET_LEN_MM / z_span_raw
    vc *= scale_215
    vc[:, 0] -= 0.5 * (vc[:, 0].min() + vc[:, 0].max())
    vc[:, 2] -= vc[:, 2].min()

    # -------------------------------------------------------------------------
    # 3. Smooth C-Infinity Positive-Jacobian Ergonomic Cuff Warp (Wrist Un-Pinch + Forearm Wrap)
    # -------------------------------------------------------------------------
    z = vc[:, 2]
    x = vc[:, 0]
    y = vc[:, 1]
    u = np.abs(x)
    sgn_x = np.sign(x)

    # Fit smooth front-spine baseline `y_front(z)` across Z = 12..195 mm
    zf_s, yf_s = [], []
    for zs in np.linspace(12.0, 195.0, 38):
        ms = (np.abs(z - zs) < 3.5) & (u < 9.0)
        if ms.sum() >= 10:
            zf_s.append(float(zs))
            yf_s.append(float(np.percentile(y[ms], 5)))
    poly_yf = np.polyfit(zf_s, yf_s, 2)
    yf_z = np.polyval(poly_yf, np.clip(z, 8.0, 200.0))

    # Vertical smooth weights:
    # - `w_low`: smooth lower cuff flare across Z = 0..108 mm (1.0 at Z<=20, 0.0 at Z>=108)
    # - `w_waist`: Gaussian waist un-pincher centered right on the Z = 41 mm hourglass pinch!
    # - `w_upper`: smooth upper wing wrap above Z = 120 mm (tames 120mm V-splay down to sleek 109.5mm MW_52AL width!)
    w_low = 1.0 - smoothstep((z - 18.0) / (106.0 - 18.0))
    w_waist = np.exp(-0.5 * ((z - 40.0) / 21.0) ** 2)
    w_upper = smoothstep((z - 116.0) / (154.0 - 116.0)) * (1.0 - smoothstep((z - 172.0) / (192.0 - 172.0)))

    # Monotonic radial expansion profile `dx_flare(u)` for lower cuff (dX'/du > 0.72 everywhere -> zero mesh distortion!):
    # Rounds out BOTH the 45-deg front-shoulder V-corners (u = 10..20mm) AND the rear wrist rim (u = 24..30mm)
    # so the entire 66 x 44 mm adult wrist oval sits comfortably inside with room to spare!
    u_knots = np.array([0.0, 8.0, 16.0, 24.0, 30.0, 38.0, 50.0, 65.0], dtype=np.float64)
    dx_low_knots = np.array([0.0, 3.6, 6.8, 7.8, 7.4, 6.0, 4.2, 2.5], dtype=np.float64)
    dx_waist_knots = np.array([0.0, 1.6, 3.1, 3.4, 3.1, 2.6, 1.8, 1.0], dtype=np.float64)

    u_dense = np.linspace(0.0, 68.0, 681)
    ker = np.exp(-0.5 * (np.linspace(-2.5, 2.5, 35) ** 2))
    ker /= ker.sum()
    dx_low_sm = np.convolve(np.pad(np.interp(u_dense, u_knots, dx_low_knots), 17, mode="edge"), ker, mode="valid")
    dx_waist_sm = np.convolve(np.pad(np.interp(u_dense, u_knots, dx_waist_knots), 17, mode="edge"), ker, mode="valid")
    dx_low_sm[0] = 0.0
    dx_waist_sm[0] = 0.0

    dx_add = (
        np.interp(u, u_dense, dx_low_sm) * w_low
        + np.interp(u, u_dense, dx_waist_sm) * w_waist
    )
    # Upper wing gentle sleeking (-8.5% on outer wings at Z=155: 119.9mm -> ~109.7mm, matching MW_52AL's 109.5mm!)
    sx_upper = 1.0 - 0.086 * w_upper * smoothstep((u - 10.0) / 35.0)
    x_new = sgn_x * (u * sx_upper + dx_add)

    # Deepen shallow lower wrist C-channel wrap (`30.3 mm -> ~42.5 mm`) + wrap upper wing tips gently rearward (+4.5 mm):
    dy_from_front = np.maximum(0.0, y - yf_z)
    sy_depth = 1.0 + 0.24 * w_low + 0.16 * w_waist
    upper_wrap_y = 4.2 * w_upper * (smoothstep((u - 24.0) / 34.0) ** 1.4)
    y_new = np.where(y >= yf_z, yf_z + dy_from_front * sy_depth + upper_wrap_y, y + upper_wrap_y)

    # Re-center Y around 0 and normalize Z = [0.00, 215.00]
    y_new -= 0.5 * (y_new.min() + y_new.max())
    z_new = (z - z.min()) * (TARGET_LEN_MM / (z.max() - z.min()))

    v_clean = np.column_stack([x_new, y_new, z_new])
    tm_clean = trimesh.Trimesh(vertices=v_clean, faces=f0, process=True)
    if tm_clean.volume < 0:
        tm_clean.invert()

    m_clean = manifold3d.Manifold(
        manifold3d.Mesh(
            vert_properties=np.asarray(tm_clean.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm_clean.faces, dtype=np.uint32),
        )
    )
    if m_clean.status() != manifold3d.Error.NoError:
        raise RuntimeError(f"Clean warped manifold status error: {m_clean.status()}")

    print(
        f"[Clean 215mm] Bounds: X=[{v_clean[:,0].min():.1f}, {v_clean[:,0].max():.1f}] (W={v_clean[:,0].max()-v_clean[:,0].min():.1f}), "
        f"Y=[{v_clean[:,1].min():.1f}, {v_clean[:,1].max():.1f}] (D={v_clean[:,1].max()-v_clean[:,1].min():.1f}), "
        f"Z=[{v_clean[:,2].min():.2f}, {v_clean[:,2].max():.2f}]"
    )

    # Print post-flare ergonomic cross-section table!
    print("\nPost-Flare 215.0mm Ergonomic Cross-Sections:")
    print("   Z_mm | Outer_W | Clear_Rear_Gap | Mid_Inner_W | Rear_Flange_W | C_Channel_Depth")
    for z0 in [15, 25, 35, 45, 55, 75, 95, 115, 135, 155]:
        m = np.abs(v_clean[:, 2] - z0) < 2.5
        pts = v_clean[m]
        ow = pts[:, 0].max() - pts[:, 0].min()
        rp = pts[pts[:, 0] > 6.0]
        ymax = np.percentile(rp[:, 1], 99)
        ymin = np.percentile(pts[:, 1], 2)
        tips = rp[rp[:, 1] >= ymax - 3.6]
        xin = np.percentile(tips[:, 0], 8)
        xout = np.percentile(tips[:, 0], 94)
        ymid = ymin + 0.55 * (ymax - ymin)
        mp = rp[np.abs(rp[:, 1] - ymid) < 5.0]
        iw = 2.0 * np.percentile(mp[:, 0], 5) if len(mp) >= 8 else 2.0 * xin
        print(f" {z0:6.1f} | {ow:7.1f} | {2*xin:14.1f} | {iw:11.1f} | {(xout-xin):13.1f} | {(ymax-ymin):15.1f}")

    # Export Clean_mm.stl
    tm_clean.export(out_clean)
    wt_clean = audit_stl_watertight(out_clean)
    if wt_clean["nonmanifold_edges"] > 0:
        wt_clean = unpinch_stl_kissing_edges(out_clean)
    print(f"[Audit Clean] {out_clean.name} -> {wt_clean}")

    # -------------------------------------------------------------------------
    # 4. Build 4 Zero-Interference Recessed Rear-Flange `1-Inch` (`27.8 x 3.8 mm`) Strap Slots
    #    Following `ARMOR_PROCESSING_PLAYBOOK.md` §3.5 + `HEADLESS_3D_TOOLCHAIN_PLAYBOOK.md` §3.2
    #    (Pre-slot each lug FIRST `m_lug - m_slot`, THEN union onto `m_clean`!)
    # -------------------------------------------------------------------------
    SLOT_H_U = 24.0   # 24.0mm straight + 2 x 1.9mm 45-deg diamond tips = 27.8mm clear 1-inch webbing opening!
    SLOT_W_T = 3.8
    LUG_THICK = 3.80  # Sturdy chamfered frame seated on inner half of 6.5-8.0mm rear flange

    # Two surgical continuous-rail segments (100% clear of Z<30 lower scroll curls AND Z>123 V-notch!):
    #   (zc, z_fit0, z_fit1, hu_root, lug_ext_t, s_ctr_t, embed_t)
    tab_specs = [
        (48.0, 31.5, 64.5, 19.8, 10.6, 5.2, 3.2),   # Lower Wrist 1-inch slot
        (98.5, 81.0, 116.0, 19.8, 10.6, 5.2, 3.2),  # Upper Forearm 1-inch slot
    ]

    slotted_lugs = []
    for side_sgn in (-1.0, +1.0):
        for (zc, z_fit0, z_fit1, hu_root, lug_ext_t, s_ctr_t, embed_t) in tab_specs:
            z_seg = np.linspace(z_fit0, z_fit1, 29)
            raw_zr, raw_xin, raw_xout, raw_ymax = [], [], [], []
            for zv in z_seg:
                band = v_clean[(np.abs(v_clean[:, 2] - zv) < 2.2) & (v_clean[:, 0] * side_sgn >= 18.0)]
                if len(band) < 10:
                    continue
                y_hi = float(np.percentile(band[:, 1], 99))
                tips = band[band[:, 1] >= y_hi - 3.2]
                ax = tips[:, 0] * side_sgn
                raw_zr.append(float(zv))
                raw_xin.append(float(np.percentile(ax, 8)))
                raw_xout.append(float(np.percentile(ax, 92)))
                raw_ymax.append(float(np.percentile(tips[:, 1], 88)))

            zr_a = np.array(raw_zr, dtype=np.float64)
            xin_sm = np.interp(z_seg, zr_a, np.array(raw_xin, dtype=np.float64))
            xout_sm = np.interp(z_seg, zr_a, np.array(raw_xout, dtype=np.float64))
            ymax_sm = np.interp(z_seg, zr_a, np.array(raw_ymax, dtype=np.float64))

            p_xin = np.polyfit(z_seg, xin_sm, 1)
            p_ymax = np.polyfit(z_seg, ymax_sm, 1)

            # Orthonormal contour-parallel frame (u_rim, t_out, n_wall)
            u_rim = np.array([side_sgn * float(p_xin[0]), float(p_ymax[0]), 1.0], dtype=np.float64)
            u_rim /= np.linalg.norm(u_rim)
            n_wall = np.array([side_sgn, 0.0, 0.0], dtype=np.float64)
            n_wall = n_wall - np.dot(n_wall, u_rim) * u_rim
            n_wall /= np.linalg.norm(n_wall)
            t_out = np.cross(u_rim, n_wall)
            if t_out[1] < 0.0:
                t_out = -t_out
            t_out /= np.linalg.norm(t_out)

            p_origin = np.array(
                [side_sgn * float(np.polyval(p_xin, zc)), float(np.polyval(p_ymax, zc)), float(zc)],
                dtype=np.float64,
            )

            # Ensure slot clears any local rearward rim curvature across the entire lug span (`MW_38AL` step check!)
            hu_flat = 0.5 * SLOT_H_U + 2.4  # 14.4 mm -> sleek ~45-deg self-supporting chamfers to hu_root=19.8!
            du_vals = np.linspace(-hu_root, +hu_root, 33)

            max_step = 0.0
            for du_chk in np.linspace(-0.5 * SLOT_H_U - 2.0, +0.5 * SLOT_H_U + 2.0, 17):
                pa = p_origin + float(du_chk) * u_rim
                zv_c = float(np.clip(pa[2], z_seg[0], z_seg[-1]))
                p_rim_c = np.array([side_sgn * float(np.interp(zv_c, z_seg, xin_sm)), float(np.interp(zv_c, z_seg, ymax_sm)), float(pa[2])])
                step_t = float(np.dot(p_rim_c - pa, t_out))
                max_step = max(max_step, step_t)

            s_ctr_eff = max(s_ctr_t, max_step + 0.5 * SLOT_W_T + 0.85)
            lug_ext_eff = max(lug_ext_t, s_ctr_eff + 0.5 * SLOT_W_T + 3.6)

            rings_lug = []
            for du_v in du_vals:
                p_along = p_origin + float(du_v) * u_rim
                zv_cur = float(np.clip(p_along[2], z_seg[0], z_seg[-1]))
                ymax_act = float(np.interp(zv_cur, z_seg, ymax_sm))
                xin_act = float(np.interp(zv_cur, z_seg, xin_sm))
                xout_act = float(np.interp(zv_cur, z_seg, xout_sm))

                flange_w = max(3.2, xout_act - xin_act)
                # Keep outer root face >= 1.8 mm INSIDE `xout_act` -> 0.0% overlap with exterior carved border!
                root_w = min(LUG_THICK, max(2.2, flange_w - 1.85))

                p_rim_here = np.array([side_sgn * xin_act, ymax_act, float(p_along[2])], dtype=np.float64)
                p_root_base = p_rim_here - embed_t * t_out
                p_root_in = p_root_base + 0.30 * n_wall
                p_root_out = p_root_base + (0.30 + root_w) * n_wall

                ad = abs(float(du_v))
                p_flat_tip = p_along + lug_ext_eff * t_out
                if ad <= hu_flat:
                    p_tip_base = p_flat_tip
                    tip_w = LUG_THICK
                else:
                    t_ch = (ad - hu_flat) / max(1e-6, hu_root - hu_flat)
                    p_end_tuck = p_rim_here - 1.4 * t_out
                    p_tip_base = p_flat_tip * (1.0 - t_ch) + p_end_tuck * t_ch
                    tip_w = LUG_THICK * (1.0 - t_ch) + root_w * t_ch
                if float(np.dot(p_tip_base - p_root_base, t_out)) < 0.8:
                    p_tip_base = p_root_base + 0.8 * t_out

                p_tip_in = p_tip_base + 0.30 * n_wall
                p_tip_out = p_tip_base + (0.30 + tip_w) * n_wall
                rings_lug.append([
                    tuple(map(float, p_root_in)),
                    tuple(map(float, p_tip_in)),
                    tuple(map(float, p_tip_out)),
                    tuple(map(float, p_root_out)),
                ])

            m_lug = build_manifold_prism_from_rings(rings_lug)

            # Build 27.8 x 3.8 mm 45-deg diamond-tip slot cutter prism
            hs = 0.5 * SLOT_W_T
            hu_sl = 0.5 * SLOT_H_U
            slot_poly = [
                (s_ctr_eff, -hu_sl - hs),
                (s_ctr_eff + hs, -hu_sl),
                (s_ctr_eff + hs, +hu_sl),
                (s_ctr_eff, +hu_sl + hs),
                (s_ctr_eff - hs, +hu_sl),
                (s_ctr_eff - hs, -hu_sl),
            ]
            ring_a = [tuple(map(float, p_origin + duv * u_rim + sv * t_out + (-3.0) * n_wall)) for (sv, duv) in slot_poly]
            ring_b = [tuple(map(float, p_origin + duv * u_rim + sv * t_out + (LUG_THICK + 4.0) * n_wall)) for (sv, duv) in slot_poly]
            m_slot = build_manifold_prism_from_rings([ring_a, ring_b])

            # Pre-slot isolated lug FIRST (Rule 3.2 -> mathematically impossible to punch exterior wall!)
            m_slotted = m_lug - m_slot
            slotted_lugs.append(m_slotted)

    m_straps = m_clean
    for ml in slotted_lugs:
        m_straps = m_straps + ml

    parts_s = m_straps.decompose()
    print(f"[StrapSlots] Manifold status={m_straps.status()}, tris={m_straps.num_tri():,}, islands={len(parts_s)}, genus_delta={m_straps.genus() - m_clean.genus()}")
    assert len(parts_s) == 1, f"Expected 1 solid island on StrapSlots, got {len(parts_s)}!"
    assert m_straps.genus() == m_clean.genus() + 4, f"Expected genus +4 from 4 strap tunnels, got {m_straps.genus() - m_clean.genus()}!"

    mesh_s = m_straps.to_mesh()
    tm_straps = trimesh.Trimesh(
        vertices=np.asarray(mesh_s.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mesh_s.tri_verts, dtype=np.int64),
        process=True,
    )
    tm_straps.export(out_straps)

    wt_straps = audit_stl_watertight(out_straps)
    if wt_straps["nonmanifold_edges"] > 0 or wt_straps["open_edges"] > 0 or wt_straps["degenerate_tris"] > 0:
        cmd = [
            r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
            "--background", "--factory-startup",
            "--python-expr",
            (
                "import bpy, sys; "
                "sys.path.insert(0, r'c:\\P\\CosplayDad3D\\scripts'); "
                "from manifold_seal_utils import seal_object_watertight; "
                f"bpy.ops.wm.stl_import(filepath=r'{out_straps}'); "
                "obj = bpy.context.selected_objects[0]; "
                "print('Blender seal StrapSlots:', seal_object_watertight(obj)); "
                f"bpy.ops.wm.stl_export(filepath=r'{out_straps}', export_selected_objects=True, ascii_format=False)"
            ),
        ]
        subprocess.run(cmd, check=True)
        wt_straps = unpinch_stl_kissing_edges(out_straps)
    print(f"[Audit StrapSlots] {out_straps.name} -> {wt_straps}")
    assert wt_straps["is_closed_manifold"], f"StrapSlots failed manifold audit: {wt_straps}"

    # Verify v1.stl SHA-256 unchanged
    assert sha256_file(v1_stl) == v1_sha_before, "CRITICAL: v1.stl hash changed!"
    print(f"[Lock Verified] {v1_stl.name} SHA-256 100% unchanged!")

    # -------------------------------------------------------------------------
    # 5. Plot Post-Flare Cross-Sections vs Adult Wrist (66x44mm) & Forearm (84x56mm) Ellipses!
    # -------------------------------------------------------------------------
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), (22, 24, 30))
    draw = ImageDraw.Draw(img)
    vs_st = np.asarray(tm_straps.vertices)

    z_list = [15, 35, 55, 75, 95, 115, 135, 155]
    for idx, z0 in enumerate(z_list):
        gx = (idx % 4) * 380 + 200
        gy = (idx // 4) * 430 + 225
        rx_ref = 33.0 if z0 <= 65 else 42.0
        ry_ref = 22.0 if z0 <= 65 else 28.0
        m = np.abs(vs_st[:, 2] - z0) < 1.8
        pts = vs_st[m]
        ymin_p, ymax_p = np.percentile(pts[:, 1], [3, 97])
        yc_slice = 0.5 * (ymin_p + ymax_p)
        s_px = 2.2
        draw.ellipse(
            [gx - rx_ref * s_px, gy - ry_ref * s_px, gx + rx_ref * s_px, gy + ry_ref * s_px],
            outline=(50, 210, 110),
            width=2,
        )
        for px, py, _ in pts:
            sx = int(gx + px * s_px)
            sy = int(gy + (py - yc_slice) * s_px)
            if 0 <= sx < W and 0 <= sy < H:
                img.putpixel((sx, sy), (255, 215, 100))
        draw.text((gx - 150, gy - 195), f"Z = {z0} mm (green = {int(2*rx_ref)}x{int(2*ry_ref)}mm arm)", fill=(255, 255, 255))

    out_slice_png = scratch / "mw01_cross_sections_flared215.png"
    img.save(out_slice_png)
    print("Saved post-flare cross-section check:", out_slice_png)


if __name__ == "__main__":
    main()
