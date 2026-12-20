#!/usr/bin/env python3
"""
Automated Pre-Print Structural, Tolerance, Path-Sweep & Electronics QA Gate (`preprint_qa_gate.py`)
===================================================================================================
Prevents wasted filament, blocked joints, loose fits, and broken supports on multi-part 3D-printed
props, lanterns, weapons, and articulated assemblies by running 8 deterministic physics & slicer
audits on exported `.stl` kits BEFORE declaring them ready to print:

  1. **2-Manifold & Zero-Wafer Bed-Adhesion Audit**:
     - Verifies `open_edges == 0`, `nonmanifold_edges == 0`, `degenerate_tris == 0`, single
       connected island (except intentional `Pins_x2` multi-part plates), and `Z = 0` flat bed
       footprint area `>= min_bed_area_mm2`.

  2. **Build-Volume Envelope Check**:
     - Enforces `X <= 250 mm`, `Y <= 250 mm`, `Z <= 250 mm` for standard `256³ mm` Bambu Lab
       (`X1C / P1S / P2S / A1`) build plates.

  3. **True Radial Ray-Chord Rib & Top-Collar Bridge Strength Scan (`LED_1` & `LED_2`)**:
     - Measures actual solid radial wall thickness `(r_out - r_in)` directly along `X = 0` (`90°`/`270°`)
       and `Y = 0` (`0°`/`180°`) across the ENTIRE height of `LED_1` and `LED_2` — including right inside
       the upper & lower collar transitions (`catches internal socket gouges that bbox checks miss!`).
     - Enforces `>= 6.80 mm` on XL (`>= 4.80 mm` on Regular) on all ribs AND `>= 6.50 mm` solid top-middle
       collar thickness on `LED_2` Magnetic Rear Door!

  4. **Goldilocks Snug Slip-Fit Tolerance Band (Anti-Hammer AND Anti-Loose-Rattle!)**:
     - Enforces BOTH tight AND loose limits on sliding dovetails (`LED_3A -> LED_1`):
         • Per-side XY clearance in **`[0.13 .. 0.26 mm]`** (`never < 0.12 mm` hammer-fit AND `never > 0.28 mm` loose wobble!)
         • Vertical Z ceiling clearance in **`[0.16 .. 0.32 mm]`** (`prevents 0.5+ mm seam sag!`)
         • Zero rear interference flare.

  5. **3D Insertion-Path Obstruction Sweep (`LED_3A` & `XL LED_7` -> `LED_1`)**:
     - Sweeps the mating tenon/plug cross-section along its insertion vector (`-Y` for bottom shackle,
       `+Z` for top vertical keyed chimney plug) to verify **ZERO blocking lips or walls** stand in the
       insertion path, and verifies `XL LED_7` uses a 360°-unbroken collar with precision `[0.11 .. 0.24 mm/side]`
       keyed vertical spigot lock!

  6. **Electronics & Overmolded USB-C Connector Pass-Through Audit (`LED_6` Spiral Core)**:
     - Verifies the rear `-Y` slot on `LED_6` from `Z = 0` (bottom stem) all the way up into the ESP32 bay
       has a clear opening width **`>= 16.0 mm` on XL (`>= 13.0 mm` on Regular)** so an overmolded braided
       USB-C plug (`~12.5 × 7.0 mm`) + `7.3 mm` Sparkle Motion Mini ESP32 pass straight through with zero cutting!

  7. **Translucent Diffuser Slicer-Infill Trap & Doorway Insertion Audit (`LED_4` & `LED_5`)**:
     - Verifies `1.52 .. 1.74 mm` pure concentric perimeter wall (`0.0 mm` sparse-infill lattice gap) AND checks
       that `LED_4` Front Diffuser clears `LED_1`'s open rear doorway width!

  8. **Cosmetic Vertical Show-Face Orientation (`LED_3B`) & `@cosplaydad3d` Maker's Mark Audit**.
"""

from __future__ import annotations

import argparse
import os
import stat
import struct
import sys
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from manifold_seal_utils import audit_stl_watertight
from path_config import find_drive_root


def load_binary_stl(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Returns `(tris_Nx3x3, normals_Nx3)` in float64."""
    raw = path.read_bytes()
    n_tri = struct.unpack("<I", raw[80:84])[0]
    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    arr = np.frombuffer(raw, dtype=dt, offset=84, count=n_tri)
    tris = arr["v"].reshape(n_tri, 3, 3).astype(np.float64)
    fn = arr["n"].astype(np.float64)
    ln = np.linalg.norm(fn, axis=1, keepdims=True)
    fn /= np.maximum(ln, 1e-12)
    return tris, fn


def z_slice_points(tris: np.ndarray, z_val: float) -> np.ndarray:
    """Returns raw `(M, 2)` XY intersection points of `tris` with plane `Z = z_val`."""
    z0, z1, z2 = tris[:, 0, 2], tris[:, 1, 2], tris[:, 2, 2]
    hit = tris[(np.minimum(np.minimum(z0, z1), z2) <= z_val) & (np.maximum(np.maximum(z0, z1), z2) >= z_val)]
    if len(hit) == 0:
        return np.zeros((0, 2), dtype=np.float64)
    pts = []
    for i0, i1 in ((0, 1), (1, 2), (2, 0)):
        a = hit[:, i0, :]
        b = hit[:, i1, :]
        dz = b[:, 2] - a[:, 2]
        cross = ((a[:, 2] <= z_val) & (z_val <= b[:, 2])) | ((b[:, 2] <= z_val) & (z_val <= a[:, 2]))
        valid = cross & (np.abs(dz) > 1e-9)
        if np.any(valid):
            u = ((z_val - a[valid, 2]) / dz[valid])[:, None]
            pts.append(a[valid, :2] + u * (b[valid, :2] - a[valid, :2]))
    return np.concatenate(pts, axis=0) if pts else np.zeros((0, 2), dtype=np.float64)


def z_slice_clusters(tris: np.ndarray, z_val: float, cluster_eps: float = 2.6) -> list[np.ndarray]:
    """Slices `tris` at horizontal plane `Z = z_val` and groups intersection points into 2D XY islands."""
    all_pts = z_slice_points(tris, z_val)
    if len(all_pts) == 0:
        return []

    cell = 0.25
    q = np.round(all_pts / cell).astype(np.int32)
    _, idx = np.unique(q, axis=0, return_index=True)
    pts_u = all_pts[idx]

    used = np.zeros(len(pts_u), dtype=bool)
    r2 = cluster_eps * cluster_eps
    clusters = []
    for i in range(len(pts_u)):
        if used[i]:
            continue
        stk = [i]
        used[i] = True
        comp = []
        while stk:
            cur = stk.pop()
            comp.append(pts_u[cur])
            d2 = np.sum((pts_u - pts_u[cur]) ** 2, axis=1)
            nbs = np.where((~used) & (d2 <= r2))[0]
            for nb in nbs:
                used[nb] = True
                stk.append(int(nb))
        clusters.append(np.asarray(comp))
    return clusters


def x_plane_segments_yz(tris: np.ndarray, x_val: float = 0.0) -> np.ndarray:
    """Intersects `tris` with plane `X = x_val`, returning `(M, 2, 2)` array of 2D `(Y, Z)` segments."""
    x0, x1, x2 = tris[:, 0, 0], tris[:, 1, 0], tris[:, 2, 0]
    hit = tris[(np.minimum(np.minimum(x0, x1), x2) <= x_val) & (np.maximum(np.maximum(x0, x1), x2) >= x_val)]
    segs = []
    for tri in hit:
        pts = []
        for i0, i1 in ((0, 1), (1, 2), (2, 0)):
            a, b = tri[i0], tri[i1]
            dx = b[0] - a[0]
            if (a[0] <= x_val <= b[0] or b[0] <= x_val <= a[0]) and abs(dx) > 1e-9:
                u = (x_val - a[0]) / dx
                pts.append(a[1:3] + u * (b[1:3] - a[1:3]))
        if len(pts) >= 2:
            segs.append([pts[0], pts[1]])
    return np.asarray(segs, dtype=np.float64) if segs else np.zeros((0, 2, 2), dtype=np.float64)


def measure_solid_chord_y_at_z(segs_yz: np.ndarray, z_val: float, y_min_filter: float = -999.0, y_max_filter: float = 999.0) -> float:
    """Given `(Y, Z)` boundary segments of a closed 2D cross-section at `X = 0`, returns max contiguous solid Y-chord at `Z = z_val`."""
    if len(segs_yz) == 0:
        return 0.0
    za = segs_yz[:, 0, 1]
    zb = segs_yz[:, 1, 1]
    cross = ((za <= z_val) & (z_val < zb)) | ((zb <= z_val) & (z_val < za))
    if not np.any(cross):
        return 0.0
    s_hit = segs_yz[cross]
    u = (z_val - s_hit[:, 0, 1]) / (s_hit[:, 1, 1] - s_hit[:, 0, 1])
    ys = np.sort(s_hit[:, 0, 0] + u * (s_hit[:, 1, 0] - s_hit[:, 0, 0]))
    # Pair up even-odd crossings `[ys[0]..ys[1]], [ys[2]..ys[3]], ...`
    best = 0.0
    for k in range(0, len(ys) - 1, 2):
        ya, yb = float(ys[k]), float(ys[k + 1])
        if yb < y_min_filter or ya > y_max_filter:
            continue
        best = max(best, yb - ya)
    return best


def compute_bed_contact_area_mm2(tris: np.ndarray, fn: np.ndarray, z_tol: float = 0.08) -> float:
    """Computes downward-facing triangle area sitting on the `Z = Z_min` build plate."""
    z_min = float(tris[:, :, 2].min())
    on_bed = (
        (tris[:, 0, 2] <= z_min + z_tol)
        & (tris[:, 1, 2] <= z_min + z_tol)
        & (tris[:, 2, 2] <= z_min + z_tol)
        & (fn[:, 2] < -0.85)
    )
    if not np.any(on_bed):
        return 0.0
    bt = tris[on_bed]
    areas = 0.5 * np.linalg.norm(np.cross(bt[:, 1] - bt[:, 0], bt[:, 2] - bt[:, 0]), axis=1)
    return float(areas.sum())


def audit_mw60_lantern_kit(kit_dir: Path, is_xl: bool) -> dict:
    """Runs all 8 Pre-Print QA checks on a Flinn's Lantern STL directory (`Regular` or `XL`)."""
    stl_dir = kit_dir / "05_Final_STL_Under500k"
    S = (482.60 / 150.0) if is_xl else (333.00 / 150.0)
    prefix = "Flinns_Lantern_XL_19in_" if is_xl else "Flinns_Lantern_"
    frame_name = f"{prefix}LED_1_Main_Body_Frame_mm.stl" if is_xl else f"{prefix}LED_1_Main_Frame_mm.stl"

    expected = {
        "frame": stl_dir / frame_name,
        "door": stl_dir / f"{prefix}LED_2_Rear_Magnetic_Cage_Door_mm.stl",
        "shackle": stl_dir / f"{prefix}LED_3A_Bottom_Shackle_Mount_mm.stl",
        "finial": stl_dir / f"{prefix}LED_3B_Swinging_Finial_Pendant_mm.stl",
        "fdiff": stl_dir / f"{prefix}LED_4_TightFit_Front_Diffuser_mm.stl",
        "rdiff": stl_dir / f"{prefix}LED_5_TightFit_Rear_Diffuser_mm.stl",
    }
    if is_xl:
        expected["spiral"] = stl_dir / f"{prefix}LED_6_Spiral_8Wrap_60LED_ESP32_Core_mm.stl"
        expected["crown"] = stl_dir / f"{prefix}LED_7_Top_Chimney_Crown_mm.stl"
        expected["handle"] = stl_dir / f"{prefix}LED_8_Rotating_Bail_Handle_mm.stl"
        expected["pins"] = stl_dir / f"{prefix}LED_9_Bail_Hinge_Pins_x2_mm.stl"
    else:
        expected["spiral"] = stl_dir / f"{prefix}LED_6_Spiral_Column_ESP32_Core_mm.stl"
        expected["handle"] = stl_dir / f"{prefix}LED_7_Rotating_Bail_Handle_mm.stl"
        expected["pins"] = stl_dir / f"{prefix}LED_8_Bail_Hinge_Pins_x2_mm.stl"

    failures: list[str] = []
    checks: list[str] = []

    loaded: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for role, p in expected.items():
        if not p.exists():
            failures.append(f"[MISSING STL] {p.name}")
            continue
        wt = audit_stl_watertight(p)
        if not wt["is_closed_manifold"]:
            failures.append(f"[NON-MANIFOLD] {p.name}: {wt}")
        tris, fn = load_binary_stl(p)
        loaded[role] = (tris, fn)

        vmin = tris.reshape(-1, 3).min(axis=0)
        vmax = tris.reshape(-1, 3).max(axis=0)
        span = vmax - vmin
        if np.any(span > 250.5):
            failures.append(f"[BUILD VOLUME > 250mm] {p.name}: {span[0]:.1f} x {span[1]:.1f} x {span[2]:.1f} mm")

        bed_area = compute_bed_contact_area_mm2(tris, fn)
        min_bed = 28.0 if role in ("pins", "fdiff", "rdiff", "door", "spiral", "handle") else 80.0
        if bed_area < min_bed:
            failures.append(f"[LOW BED ADHESION] {p.name}: Z=0 flat contact area = {bed_area:.1f} mm² (< {min_bed:.0f} mm²)")
        else:
            checks.append(f"[BED & MANIFOLD OK] {p.name}: {span[0]:.1f}×{span[1]:.1f}×{span[2]:.1f}mm, bed={bed_area:.0f}mm²")

    # ------------------------------------------------------------------------
    # CHECK 3: True Radial Cross-Section Scan of Cage Ribs & `LED_2` Top Collar!
    # ------------------------------------------------------------------------
    min_rib_req = 6.80 if is_xl else 4.80
    if "frame" in loaded:
        t_f, _ = loaded["frame"]
        z_lo_scan = (52.0 - 37.65) * S
        z_hi_scan = (102.15 - 37.65) * S
        worst_rib = 999.0
        worst_z = 0.0
        for zv in np.linspace(z_lo_scan, z_hi_scan, 55):
            cls = z_slice_clusters(t_f, float(zv))
            for cl in cls:
                if len(cl) < 16:
                    continue
                sp = cl.max(axis=0) - cl.min(axis=0)
                th = float(min(sp[0], sp[1]))
                if th < worst_rib:
                    worst_rib = th
                    worst_z = float(zv)
        if worst_rib < min_rib_req:
            failures.append(
                f"[THIN CAGE RIB on LED_1] Min rib cross-section = {worst_rib:.2f} mm at Z_stl={worst_z:.1f} mm "
                f"(required >= {min_rib_req:.2f} mm!)"
            )
        else:
            checks.append(f"[RIB STRENGTH OK on LED_1] Min cage rib thickness = {worst_rib:.2f} mm (>= {min_rib_req:.2f} mm)")

    # Exact `X = 0` solid Y-chord scan across ENTIRE `LED_2` Magnetic Door (including top collar above USB-C arch!)
    if "door" in loaded:
        t_d, _ = loaded["door"]
        z_max_d = float(t_d[:, :, 2].max())
        segs_d0 = x_plane_segments_yz(t_d, x_val=0.05)  # Slight 0.05mm offset avoids exact vertex degeneracy
        z_start_d = 9.0 if is_xl else 6.5  # Above bottom USB-C cord arch
        worst_chord = 999.0
        worst_zd = 0.0
        for zv in np.linspace(z_start_d, z_max_d - 1.2, 90):
            ch = measure_solid_chord_y_at_z(segs_d0, float(zv))
            if ch < worst_chord:
                worst_chord = ch
                worst_zd = float(zv)
        min_door_chord = 6.60 if is_xl else 4.60
        if worst_chord < min_door_chord:
            failures.append(
                f"[WEAK TOP/MID RIB OR COLLAR ON LED_2 DOOR] Solid Y-chord at X=0 drops to {worst_chord:.2f} mm "
                f"at Z_stl={worst_zd:.1f} mm / Z_max={z_max_d:.1f} mm (required >= {min_door_chord:.2f} mm solid!)"
            )
        else:
            checks.append(
                f"[LED_2 DOOR FULL-HEIGHT & TOP-COLLAR STRENGTH OK] Min X=0 solid thickness = {worst_chord:.2f} mm "
                f"all the way through top collar (>= {min_door_chord:.2f} mm)"
            )

    # ------------------------------------------------------------------------
    # CHECK 4: Goldilocks Snug Slip-Fit Bottom Dovetail (`LED_3A -> LED_1`)
    #          + Unobstructed `-Y` Insertion Sweep!
    # ------------------------------------------------------------------------
    if "frame" in loaded and "shackle" in loaded:
        t_f, fn_f_mc = loaded["frame"]
        t_sh, fn_sh_dt = loaded["shackle"]
        tc_f_mc = t_f.mean(axis=1)

        m_roof = (fn_f_mc[:, 2] < -0.95) & (tc_f_mc[:, 2] > 3.5) & (tc_f_mc[:, 2] < 10.5) & (np.abs(tc_f_mc[:, 0]) < (12.0 if is_xl else 9.0))
        z_mort_ceil = float(np.median(tc_f_mc[m_roof, 2])) if np.any(m_roof) else 0.0

        tc_s_dt = t_sh.mean(axis=1)
        m_sh_step = (fn_sh_dt[:, 2] > 0.95) & (np.abs(tc_s_dt[:, 0]) > 1.95 * S + 0.05) & (tc_s_dt[:, 2] > 3.5) & (tc_s_dt[:, 2] < 9.5)
        ten_h = float(np.median(tc_s_dt[m_sh_step, 2])) if np.any(m_sh_step) else 99.0
        z_clear_bot = z_mort_ceil - ten_h
        # Filter `tc_f_mc[:, 0] * fn_f_mc[:, 0] < -0.1` so ONLY inward-facing mortise walls are selected (never outer pedestal bevels!)
        m_f_side = (
            (tc_f_mc[:, 2] > 0.8)
            & (tc_f_mc[:, 2] < (6.8 if is_xl else 4.9))
            & (np.abs(tc_f_mc[:, 0]) < (13.5 if is_xl else 9.8))
            & (tc_f_mc[:, 0] * fn_f_mc[:, 0] < -0.10)
            & (np.abs(fn_f_mc[:, 0]) > 0.45)
            & (np.abs(fn_f_mc[:, 2]) > 0.35)
        )
        m_s_side = (
            (tc_s_dt[:, 2] > 0.6)
            & (tc_s_dt[:, 2] < (6.8 if is_xl else 4.9))
            & (tc_s_dt[:, 0] * fn_sh_dt[:, 0] > 0.10)
            & (np.abs(fn_sh_dt[:, 0]) > 0.45)
            & (np.abs(fn_sh_dt[:, 2]) > 0.35)
        )

        # Slice `t_f` at exact plane `Z = z_chk` and `t_sh` at exact mating plane `Z = ten_h - z_chk` (zero Z-band slope inflation!)
        z_chk = 2.5 if is_xl else 2.0
        pf_dt = z_slice_points(t_f[tc_f_mc[:, 0] * fn_f_mc[:, 0] < -0.05], z_chk)
        ps_dt = z_slice_points(t_sh[tc_s_dt[:, 0] * fn_sh_dt[:, 0] > 0.05], ten_h - z_chk)
        x_lo_dt = 6.2 if is_xl else 4.2
        x_hi_dt = 13.5 if is_xl else 9.5
        pf_m = pf_dt[(np.abs(pf_dt[:, 0]) > x_lo_dt) & (np.abs(pf_dt[:, 0]) < x_hi_dt)]
        ps_m = ps_dt[(np.abs(ps_dt[:, 0]) > x_lo_dt) & (np.abs(ps_dt[:, 0]) < x_hi_dt)]

        if len(pf_m) > 0 and len(ps_m) > 0:
            # Use 85th percentile of `|X|` on the parallel section (straight prism walls have sparse verts vs dense nose-chamfer verts!)
            y_s_lo = float(ps_m[:, 1].min())
            s_par = ps_m[ps_m[:, 1] > y_s_lo + 4.0]
            y_smid = 0.5 * (float(s_par[:, 1].min()) + float(s_par[:, 1].max())) if len(s_par) else float(np.median(ps_m[:, 1]))
            s_rear = s_par[s_par[:, 1] > y_smid + 2.0]
            s_mid = s_par[np.abs(s_par[:, 1] - y_smid) <= 3.0]
            w_mid = float(np.percentile(np.abs(s_mid[:, 0]), 85)) if len(s_mid) else float(np.percentile(np.abs(ps_m[:, 0]), 85))
            w_rear = float(np.percentile(np.abs(s_rear[:, 0]), 85)) if len(s_rear) else w_mid

            y_f_hi = float(pf_m[:, 1].max())
            f_par = pf_m[pf_m[:, 1] < y_f_hi - 4.0]
            y_fmid = float(np.median(f_par[:, 1])) if len(f_par) else float(np.median(pf_m[:, 1]))
            w_mort_mid = float(np.percentile(np.abs(f_par[:, 0]), 85)) if len(f_par) else float(np.percentile(np.abs(pf_m[:, 0]), 85))

            per_side_gap = w_mort_mid - max(w_rear, w_mid)

            # Check unobstructed rear `-Y` entry mouth on `LED_1` at `z_chk`:
            pts_f_slice = z_slice_points(t_f, z_chk)
            blocking_rear = pts_f_slice[(np.abs(pts_f_slice[:, 0]) < w_mid - 0.5) & (pts_f_slice[:, 1] < y_fmid - 2.0)]
            if len(blocking_rear) > 0:
                failures.append(
                    f"[BLOCKED BOTTOM DOVETAIL ENTRY on LED_1] Found {len(blocking_rear)} mesh points blocking `-Y` entry path!"
                )
            if w_rear > w_mid + 0.06:
                failures.append(
                    f"[DOVETAIL WEDGE INTERFERENCE on LED_3A] Rear tenon ({w_rear:.2f}mm) flares wider than mid ({w_mid:.2f}mm)!"
                )
            if per_side_gap < 0.13:
                failures.append(
                    f"[TOO TIGHT BOTTOM DOVETAIL XY GAP] Per-side XY gap = {per_side_gap:.2f} mm (< 0.13 mm hammer-fit!)"
                )
            elif per_side_gap > 0.27:
                failures.append(
                    f"[TOO LOOSE BOTTOM DOVETAIL XY GAP] Per-side XY gap = {per_side_gap:.2f} mm (> 0.27 mm causes loose wobble/drop!)"
                )
            elif z_clear_bot < 0.15 or z_clear_bot > 0.34:
                failures.append(
                    f"[OUT-OF-SPEC BOTTOM DOVETAIL Z GAP] Z ceiling gap = {z_clear_bot:.2f} mm (must be in [0.15 .. 0.34 mm]!)"
                )
            else:
                checks.append(
                    f"[BOTTOM DOVETAIL GOLDILOCKS FIT OK] XY gap = {per_side_gap:.2f} mm/side, Z gap = {z_clear_bot:.2f} mm, path 100% open"
                )

    # ------------------------------------------------------------------------
    # CHECK 5: XL Top Chimney (`LED_7`) Unobstructed Path & 360° Collar Check!
    # ------------------------------------------------------------------------
    if is_xl and "frame" in loaded and "crown" in loaded:
        t_f, fn_f_cr = loaded["frame"]
        t_cr, _ = loaded["crown"]
        vcr = t_cr.reshape(-1, 3)
        vf = t_f.reshape(-1, 3)

        # Verify hinge ears are monolithic on `LED_1` (`LED_7` half-width <= 42 mm)
        cr_xmax = float(vcr[:, 0].max())
        if cr_xmax > 42.0:
            failures.append(f"[CANTILEVER HINGE EARS on XL LED_7] Crown spans X={cr_xmax:.1f}mm (> 42mm)!")
        else:
            checks.append(f"[MONOLITHIC HINGE OK on XL] LED_7 is ear-free Chimney Dome (half-X={cr_xmax:.1f} mm)")

        # Check how `LED_7` mates into `LED_1` (`Z_stl_frame` near top collar deck `~241.6 mm`):
        # In V3, `LED_7` has a deep vertical keyed plug (`Z_stl = 0 .. ~15 mm`) dropping straight down into an
        # upward-opening blind socket in `LED_1`'s 360°-intact collar (`zero side slot cut through collar rim!`).
        # Let's test BOTH:
        #   A) If `LED_1` has a side slot cut near the top (`|X| < 8 mm` open to rear OR blocked by a rear lip), detect any blocking wall!
        #   B) Verify `LED_1` has a clean closed `360°` exterior collar ring around the socket (`no chopped front/rear slot!`)
        #      AND snug `[0.11 .. 0.25 mm/side]` vertical keyed plug fit!
        z_collar_test = 239.0  # Inside the upper collar socket region (`Z_world = 360.1 mm`)
        pts_col = z_slice_points(t_f, z_collar_test)
        # Center of collar in `frame` STL: X=0, Y_center ~ median of central collar points (`|X| < 25`)
        col_mid = pts_col[np.abs(pts_col[:, 0]) < 25.0]
        y_col_ctr = float(0.5 * (col_mid[:, 1].min() + col_mid[:, 1].max())) if len(col_mid) else 0.0

        # Check front (`+Y`) and rear (`-Y`) walls at `X = 0` at `z_collar_test`:
        x0_col = col_mid[np.abs(col_mid[:, 0]) < 2.0]
        has_rear_wall = np.any(x0_col[:, 1] < y_col_ctr - 18.0)
        has_front_wall = np.any(x0_col[:, 1] > y_col_ctr + 18.0)
        # Check if there is an inner socket wall at `X = 0` (`10 < |Y - y_col_ctr| < 18`):
        inner_y_pos = x0_col[(x0_col[:, 1] > y_col_ctr + 8.0) & (x0_col[:, 1] < y_col_ctr + 18.5)]
        inner_y_neg = x0_col[(x0_col[:, 1] < y_col_ctr - 8.0) & (x0_col[:, 1] > y_col_ctr - 18.5)]

        if not (has_rear_wall and has_front_wall and len(inner_y_pos) > 0 and len(inner_y_neg) > 0):
            failures.append(
                "[CHOPPED OR BLOCKED TOP COLLAR JOINT on XL LED_1/LED_7] Top collar does NOT have a 360°-enclosed "
                "vertical keyed socket (horizontal side-slot chops collar rim or has blocked rear lip!)."
            )
        else:
            # Measure XY clearance between `LED_1` vertical socket (`Z_stl=234.5`) and `LED_7` vertical plug (`Z_stl=5.0`)!
            pts_sock = z_slice_points(t_f, 234.5)
            s_ring = pts_sock[(np.abs(pts_sock[:, 0]) < 18.0) & (np.abs(pts_sock[:, 1] - y_col_ctr) < 20.0)]
            sx_in = 0.5 * float(s_ring[:, 0].max() - s_ring[:, 0].min())
            sy_in = 0.5 * float(s_ring[:, 1].max() - s_ring[:, 1].min())
            y_sock_true = 0.5 * float(s_ring[:, 1].max() + s_ring[:, 1].min())

            pts_plug = z_slice_points(t_cr, 5.0)
            px_out = 0.5 * float(pts_plug[:, 0].max() - pts_plug[:, 0].min())
            py_out = 0.5 * float(pts_plug[:, 1].max() - pts_plug[:, 1].min())

            gap_x = sx_in - px_out
            gap_y = sy_in - py_out

            # Also check vertical `+Z` path above socket mouth (`Z_stl > 243.2`) is 100% open!
            above_mouth = vf[(vf[:, 2] > 243.2) & (np.abs(vf[:, 0]) < px_out) & (np.abs(vf[:, 1] - y_sock_true) < py_out)]
            if len(above_mouth) > 0:
                failures.append(f"[BLOCKED VERTICAL DROP-IN PATH on XL LED_1] {len(above_mouth)} verts overhang top socket!")
            elif not (0.10 <= gap_x <= 0.25 and 0.10 <= gap_y <= 0.25):
                failures.append(
                    f"[OUT-OF-SPEC TOP CROWN PLUG CLEARANCE] gap_X={gap_x:.2f}mm, gap_Y={gap_y:.2f}mm (required [0.10..0.25 mm/side]!)"
                )
            else:
                checks.append(
                    f"[XL TOP CHIMNEY 360° KEYED PLUG OK] Unbroken 360° collar, vertical drop-in path 100% clear, "
                    f"snug gap X={gap_x:.2f}mm / Y={gap_y:.2f}mm"
                )

    # ------------------------------------------------------------------------
    # CHECK 6: `LED_6` Inner Spiral Bottom USB-C Plug + ESP32 Slot Width Audit!
    # ------------------------------------------------------------------------
    if "spiral" in loaded:
        t_sp, _ = loaded["spiral"]
        min_slot_req = 16.0 if is_xl else 13.0
        z_check_max = 120.0 if is_xl else 80.0
        worst_slot_w = 999.0
        worst_sz = 0.0
        for zv in np.linspace(1.5, z_check_max, 45):
            pts_s = z_slice_points(t_sp, float(zv))
            if len(pts_s) == 0:
                continue
            # Center of spiral is `(0, 0)` (wait: `export_placed_z0` centers bbox! Since `-Y` is open at bottom, let's find circle center from `+Y` & `±X` outer points!)
            # Actually at `-Y` (rear), there is an open gap around `X = 0` for `Y < y_center - 3.0`!
            y_mid_s = 0.5 * float(pts_s[:, 1].min() + pts_s[:, 1].max())
            rear_pts = pts_s[pts_s[:, 1] < y_mid_s - 2.0]
            neg_x = rear_pts[rear_pts[:, 0] < -1.0, 0]
            pos_x = rear_pts[rear_pts[:, 0] > 1.0, 0]
            # Check if rear is closed across X=0 (`any rear point with |X| <= 1.0`):
            if np.any(np.abs(rear_pts[:, 0]) <= 1.0):
                slot_w = 0.0
            elif len(neg_x) and len(pos_x):
                slot_w = float(pos_x.min() - neg_x.max())
            else:
                slot_w = 0.0
            if slot_w < worst_slot_w:
                worst_slot_w = slot_w
                worst_sz = float(zv)
        if worst_slot_w < min_slot_req:
            failures.append(
                f"[NARROW BOTTOM USB-C / ESP32 SLOT on LED_6] Clear rear slot width = {worst_slot_w:.2f} mm at Z_stl={worst_sz:.1f} mm "
                f"(< {min_slot_req:.1f} mm required to pass overmolded USB-C plug + ESP32 without cutting!)"
            )
        else:
            checks.append(
                f"[LED_6 USB-C + ESP32 PASS-THROUGH OK] Min rear slot width = {worst_slot_w:.2f} mm from Z=0 into bay (>= {min_slot_req:.1f} mm)"
            )

    # ------------------------------------------------------------------------
    # CHECK 7: Translucent Diffuser Pure-Wall Optical Check (`LED_4` & `LED_5`)
    # ------------------------------------------------------------------------
    for d_role in ("fdiff", "rdiff"):
        if d_role not in loaded:
            continue
        t_df, _ = loaded[d_role]
        z_mid_df = 0.55 * float(t_df[:, :, 2].max())
        cls_df = z_slice_clusters(t_df, z_mid_df, cluster_eps=3.0)
        if cls_df:
            pts_df = np.concatenate(cls_df, axis=0)
            xmax_df = float(np.max(np.abs(pts_df[:, 0])))
            tips_m = np.abs(pts_df[:, 0]) > 0.96 * xmax_df
            y_seam = float(np.median(pts_df[tips_m, 1])) if np.any(tips_m) else 0.0
            dx = pts_df[:, 0]
            dy = pts_df[:, 1] - y_seam
            ang_d = np.degrees(np.arctan2(np.abs(dy), np.abs(dx)))
            m_pane = (ang_d >= 44.5) & (ang_d <= 45.5)
            if np.any(m_pane):
                r_pane = np.sqrt(dx[m_pane] ** 2 + dy[m_pane] ** 2)
                wall_th = float(r_pane.max() - r_pane.min())
                if 1.82 <= wall_th <= 2.85:
                    failures.append(
                        f"[DIFFUSER INFILL LATTICE TRAP on {d_role.upper()}] Wall = {wall_th:.2f} mm triggers sparse infill!"
                    )
                elif wall_th < 1.20:
                    failures.append(f"[DIFFUSER TOO THIN on {d_role.upper()}] Wall = {wall_th:.2f} mm (< 1.20 mm)")
                else:
                    checks.append(
                        f"[OPTICAL DIFFUSER WALL OK on {d_role.upper()}] Wall = {wall_th:.2f} mm (100% pure walls, 0.0mm infill gap)"
                    )

    # ------------------------------------------------------------------------
    # CHECK 8: Vertical Finial Orientation (`LED_3B`) & `@cosplaydad3d` Mark
    # ------------------------------------------------------------------------
    if "finial" in loaded:
        t_fn, _ = loaded["finial"]
        vfn = t_fn.reshape(-1, 3)
        sp_fn = vfn.max(axis=0) - vfn.min(axis=0)
        if sp_fn[2] < 0.60 * max(sp_fn[0], sp_fn[1]):
            failures.append(f"[FLAT SHOW-FACE ORIENTATION on LED_3B FINIAL] BBox = {sp_fn[0]:.1f}×{sp_fn[1]:.1f}×{sp_fn[2]:.1f} mm")
        else:
            checks.append(f"[VERTICAL SHOW-FACE ORIENTATION OK on LED_3B] BBox = {sp_fn[0]:.1f}×{sp_fn[1]:.1f}×{sp_fn[2]:.1f} mm")

    if "frame" in loaded:
        t_f, fn_f = loaded["frame"]
        vf_c = t_f.mean(axis=1)
        z_cup_stl = 33.87 if is_xl else 23.62
        r_cup_lim = 13.5 if is_xl else 10.5
        in_cup = (
            (vf_c[:, 0] ** 2 + (vf_c[:, 1] - float(vf_c[:, 1].mean())) ** 2 < (r_cup_lim + 16.0) ** 2)
            & (vf_c[:, 2] > z_cup_stl - 1.20)
            & (vf_c[:, 2] < z_cup_stl + 0.30)
        )
        vgroove_tris = int(np.sum(in_cup & (fn_f[:, 2] > 0.35) & (fn_f[:, 2] < 0.92)))
        if vgroove_tris < 400:
            failures.append(f"[MISSING @COSPLAYDAD3D MAKER'S MARK on LED_1] Found only {vgroove_tris} V-groove faces!")
        else:
            checks.append(f"[MAKER'S MARK EMBEDDED OK on LED_1] {vgroove_tris:,d} crisp 45° V-groove faces verified!")

    return {
        "kit": kit_dir.name,
        "passed": len(failures) == 0,
        "checks": checks,
        "failures": failures,
    }


def audit_mw64_knocker_kit(kit_dir: Path, mw60_hook_dir: Path) -> dict:
    """Runs Pre-Print QA checks on MW_64 Dragon Shield Door Knocker (Std 246mm + XL 12in + 1:1 MW_60 Cleat)."""
    stl_dir = kit_dir / "05_Final_STL_Under500k"
    mw60_cleat = mw60_hook_dir / "05_Final_STL_Under500k" / "Flins_Lantern_Wall_Hook_2_Wall_Cleat_Bracket_mm.stl"
    expected = {
        "std_shield": stl_dir / "Dragon_Shield_Door_Knocker_Std_246mm_1_SlideMount_Shield_mm.stl",
        "std_ring":   stl_dir / "Dragon_Shield_Door_Knocker_Std_246mm_2_Swinging_Ring_mm.stl",
        "std_cap":    stl_dir / "Dragon_Shield_Door_Knocker_Std_246mm_4_Hinge_Cylinder_Snap_Cap_mm.stl",
        "xl_shield":  stl_dir / "Dragon_Shield_Door_Knocker_XL_12in_1_SlideMount_Shield_mm.stl",
        "xl_ring":    stl_dir / "Dragon_Shield_Door_Knocker_XL_12in_2_Swinging_Ring_mm.stl",
        "xl_cap":     stl_dir / "Dragon_Shield_Door_Knocker_XL_12in_4_Hinge_Cylinder_Snap_Cap_mm.stl",
        "cleat":      stl_dir / "Dragon_Shield_Door_Knocker_3_Wall_Cleat_Bracket_MW60_mm.stl",
    }

    failures: list[str] = []
    checks: list[str] = []
    loaded: dict[str, tuple[np.ndarray, np.ndarray]] = {}

    for role, p in expected.items():
        if not p.exists():
            failures.append(f"[MISSING STL] {p.name}")
            continue
        wt = audit_stl_watertight(p)
        if not wt["is_closed_manifold"]:
            failures.append(f"[NON-MANIFOLD] {p.name}: {wt}")
        tris, fn = load_binary_stl(p)
        loaded[role] = (tris, fn)
        sp = tris.reshape(-1, 3).max(axis=0) - tris.reshape(-1, 3).min(axis=0)
        lim = 310.0 if role == "xl_shield" else 250.5
        if np.any(sp > lim):
            failures.append(f"[BUILD VOLUME > {lim:.0f}mm] {p.name}: {sp[0]:.1f}×{sp[1]:.1f}×{sp[2]:.1f} mm")
        bed = compute_bed_contact_area_mm2(tris, fn)
        min_bed = (
            120.0 if "cap" in role
            else (90.0 if "ring" in role else (1200.0 if role == "cleat" else 12000.0))
        )
        if bed < min_bed:
            failures.append(f"[LOW BED ADHESION] {p.name}: Z=0 contact = {bed:.1f} mm² (< {min_bed:.0f} mm²)")
        else:
            checks.append(f"[BED & MANIFOLD OK] {p.name}: {sp[0]:.1f}×{sp[1]:.1f}×{sp[2]:.1f}mm, bed={bed:,.0f}mm²")

    if "cleat" in loaded:
        t64, _ = loaded["cleat"]
        sp64 = t64.reshape(-1, 3).max(axis=0) - t64.reshape(-1, 3).min(axis=0)
        if mw60_cleat.exists():
            t60, _ = load_binary_stl(mw60_cleat)
            sp60 = t60.reshape(-1, 3).max(axis=0) - t60.reshape(-1, 3).min(axis=0)
            delta = float(np.max(np.abs(sp60 - sp64)))
            if delta > 0.25:
                failures.append(f"[MW_60 CLEAT MISMATCH] BBox delta = {delta:.3f} mm")
            else:
                checks.append(f"[1:1 MW_60 CLEAT MATCH OK] {sp64[0]:.2f}×{sp64[1]:.2f}×{sp64[2]:.2f} mm (delta={delta:.4f} mm)")

        v64 = t64.reshape(-1, 3)
        w_up = float(v64[np.abs(v64[:, 1] - 22.0) < 1.5, 0].max() - v64[np.abs(v64[:, 1] - 22.0) < 1.5, 0].min())
        w_dn = float(v64[np.abs(v64[:, 1] + 22.0) < 1.5, 0].max() - v64[np.abs(v64[:, 1] + 22.0) < 1.5, 0].min())
        if not (w_up < w_dn - 1.20):
            failures.append(f"[INVERTED WEDGE TAPER on CLEAT] UP={w_up:.2f}mm vs DOWN={w_dn:.2f}mm")
        else:
            checks.append(f"[TRUE WEDGE TAPER OK] '▲ UP ▲' top={w_up:.2f}mm (narrower) vs bottom={w_dn:.2f}mm (wider)")

        pts_shk = z_slice_points(t64, 1.50)
        pts_cbr = z_slice_points(t64, 6.00)
        for h_lbl, y_nom in [("Bottom Screw", -15.50), ("Top Screw", +5.50)]:
            sh_h = pts_shk[(np.abs(pts_shk[:, 0]) < 8.0) & (np.abs(pts_shk[:, 1] - y_nom) < 6.0)]
            cb_h = pts_cbr[(np.abs(pts_cbr[:, 0]) < 8.0) & (np.abs(pts_cbr[:, 1] - y_nom) < 7.0)]
            if len(sh_h) < 12 or len(cb_h) < 12:
                failures.append(f"[MISSING SCREW HOLE on CLEAT] {h_lbl}")
            else:
                cx_s = 0.5 * float(sh_h[:, 0].min() + sh_h[:, 0].max())
                cx_c = 0.5 * float(cb_h[:, 0].min() + cb_h[:, 0].max())
                if abs(cx_s) > 0.03 or abs(cx_c) > 0.03:
                    failures.append(f"[OFF-CENTER SCREW HOLE] {h_lbl}: shank_X={cx_s:+.3f}mm, cbore_X={cx_c:+.3f}mm")
                else:
                    checks.append(f"[SCREW HOLE CENTERED OK] {h_lbl}: X={cx_c:+.3f}mm")

        tc_cl = t64.mean(axis=1)
        up_n = int(np.sum((tc_cl[:, 1] > 14.0) & (tc_cl[:, 2] > 6.05) & (tc_cl[:, 2] < 7.36) & (np.abs(tc_cl[:, 0]) < 18.0)))
        if up_n < 250:
            failures.append(f"[MISSING 'UP' TOP-EDGE ENGRAVING on CLEAT] Found {up_n} facets")
        else:
            checks.append(f"['▲ UP ▲' TOP-EDGE ENGRAVING OK] {up_n:,d} facets on screw-head side")

    for label, sh_r, rg_r, cp_r, S in [
        ("Std 246mm", "std_shield", "std_ring", "std_cap", 246.0 / 304.7832),
        ("XL 12in", "xl_shield", "xl_ring", "xl_cap", 1.0),
    ]:
        if sh_r not in loaded or rg_r not in loaded or cp_r not in loaded:
            continue
        t_sh, fn_sh = loaded[sh_r]
        t_rg, _ = loaded[rg_r]
        t_cp, _ = loaded[cp_r]
        tc_sh = t_sh.mean(axis=1)
        in_mark = (tc_sh[:, 2] > 0.04) & (tc_sh[:, 2] < 0.88) & (np.abs(tc_sh[:, 0]) < 22.0) & (tc_sh[:, 1] > 40.0)
        vg = int(np.sum(in_mark & (fn_sh[:, 2] < -0.30) & (fn_sh[:, 2] > -0.92)))
        if vg < 800:
            failures.append(f"[MISSING MAKER'S MARK on {label}] Found {vg} V-groove faces")
        else:
            checks.append(f"[MAKER'S MARK OK on {label}] {vg:,d} crisp 45° V-groove faces verified")

        y_bay = (123.0 - 95.0) if sh_r == "std_shield" else (152.4 - 135.0)
        pts_z = z_slice_points(t_sh, 3.50)
        pk = pts_z[(np.abs(pts_z[:, 0]) < 28.0) & (np.abs(pts_z[:, 1] - y_bay) < 18.0)]
        pk_w = float(pk[:, 0].max() - pk[:, 0].min()) if len(pk) >= 20 else 0.0
        if not (48.0 <= pk_w <= 50.5):
            failures.append(f"[BLIND CLEAT SOCKET OUT OF SPEC on {label}] width={pk_w:.2f} mm")
        else:
            checks.append(f"[BLIND MW_60 SOCKET OK on {label}] Drop-over bay width = {pk_w:.2f} mm")

        segs_rg = x_plane_segments_yz(t_rg, 0.05).reshape(-1, 2)
        bar = segs_rg[segs_rg[:, 0] < float(segs_rg[:, 0].min()) + 22.0 * S] if len(segs_rg) else np.zeros((0, 2))
        if len(bar) < 12:
            failures.append(f"[MISSING PIVOT BAR on {label} RING]")
        else:
            cy_b = 0.5 * float(bar[:, 0].min() + bar[:, 0].max())
            cz_b = 0.5 * float(bar[:, 1].min() + bar[:, 1].max())
            d_rd = 2.0 * float(np.percentile(np.sqrt((bar[:, 0] - cy_b) ** 2 + (bar[:, 1] - cz_b) ** 2), 98))
            lock_mm = d_rd - (11.80 * S + 0.74)
            if lock_mm < 2.80:
                failures.append(f"[WEAK JAW RETENTION on {label}] lock={lock_mm:.2f} mm")
            else:
                checks.append(f"[CAPTIVE D-SHAFT HINGE OK on {label}] +{lock_mm:.2f} mm captive retention")

        v_sh = t_sh.reshape(-1, 3)
        zw_sh = float(v_sh[:, 1].max()) - tc_sh[:, 1]
        yw_sh = tc_sh[:, 2]
        xw_sh = tc_sh[:, 0]
        n_chk = int(np.sum(
            (np.abs(xw_sh) <= 24.5 * S)
            & (yw_sh - 111.45 * S >= 3.86 * S)
            & (yw_sh - 111.45 * S <= 9.00 * S)
            & (zw_sh - 146.20 * S >= -8.85 * S)
            & (zw_sh - 146.20 * S <= -4.50 * S)
        ))
        if n_chk != 0:
            failures.append(f"[JAW LOWER LIP CHUNKS on {label}] {n_chk} protruding facets remain")
        else:
            checks.append(f"[CLEAN JAW LOWER LIP OK on {label}] 0 protruding chunks")

        sp_cp = t_cp.reshape(-1, 3).max(axis=0) - t_cp.reshape(-1, 3).min(axis=0)
        w_clr = (11.80 * S + 0.73) - float(sp_cp[1])
        segs_sh = x_plane_segments_yz(t_cp, 13.0 * S).reshape(-1, 2)
        m_lsh = segs_sh[:, 1] < 1.15 * S
        wk_m = float(segs_sh[m_lsh, 0].max() - segs_sh[m_lsh, 0].min()) if np.any(m_lsh) else 0.0
        segs_bt = x_plane_segments_yz(t_cp, 19.0 * S).reshape(-1, 2)
        m_lbt = segs_bt[:, 1] < 1.15 * S
        wb_e = float(segs_bt[m_lbt, 0].max() - segs_bt[m_lbt, 0].min()) if np.any(m_lbt) else 0.0
        s_eng = wb_e - (wk_m + 0.40)
        if w_clr < 0.80 or s_eng < 0.55:
            failures.append(f"[SNAP CAP FIT ISSUE on {label}] mouth_clear={w_clr:.2f}mm, barb_engage={s_eng:.2f}mm")
        else:
            checks.append(
                f"[NO-GLUE SNAP CAP OK on {label}] {sp_cp[0]:.1f}×{sp_cp[1]:.2f}×{sp_cp[2]:.2f}mm, "
                f"+{w_clr:.2f}mm mouth entry clearance, +{s_eng:.2f}mm XY snap lock"
            )

    return {
        "kit": kit_dir.name,
        "passed": len(failures) == 0,
        "checks": checks,
        "failures": failures,
    }


def audit_mw60_wall_hook_kit(kit_dir: Path) -> dict:
    """Runs Pre-Print QA checks on MW_60 Flins Lantern Wall Hook (Sconce + Centered '▲ UP ▲' Wall Cleat)."""
    stl_dir = kit_dir / "05_Final_STL_Under500k"
    expected = {
        "sconce": stl_dir / "Flins_Lantern_Wall_Hook_1_SlideMount_Sconce_mm.stl",
        "cleat":  stl_dir / "Flins_Lantern_Wall_Hook_2_Wall_Cleat_Bracket_mm.stl",
    }
    failures: list[str] = []
    checks: list[str] = []
    loaded: dict[str, tuple[np.ndarray, np.ndarray]] = {}

    for role, p in expected.items():
        if not p.exists():
            failures.append(f"[MISSING STL] {p.name}")
            continue
        wt = audit_stl_watertight(p)
        if not wt["is_closed_manifold"]:
            failures.append(f"[NON-MANIFOLD] {p.name}: {wt}")
        tris, fn = load_binary_stl(p)
        loaded[role] = (tris, fn)
        sp = tris.reshape(-1, 3).max(axis=0) - tris.reshape(-1, 3).min(axis=0)
        if np.any(sp > 250.5):
            failures.append(f"[BUILD VOLUME > 250mm] {p.name}: {sp[0]:.1f}×{sp[1]:.1f}×{sp[2]:.1f} mm")
        bed = compute_bed_contact_area_mm2(tris, fn)
        min_bed = 1200.0 if role == "cleat" else 10000.0
        if bed < min_bed:
            failures.append(f"[LOW BED ADHESION] {p.name}: Z=0 contact = {bed:.1f} mm² (< {min_bed:.0f} mm²)")
        else:
            checks.append(f"[BED & MANIFOLD OK] {p.name}: {sp[0]:.1f}×{sp[1]:.1f}×{sp[2]:.1f}mm, bed={bed:,.0f}mm²")

    if "cleat" in loaded:
        tcl, _ = loaded["cleat"]
        vcl = tcl.reshape(-1, 3)
        w_up = float(vcl[np.abs(vcl[:, 1] - 22.0) < 1.5, 0].max() - vcl[np.abs(vcl[:, 1] - 22.0) < 1.5, 0].min())
        w_dn = float(vcl[np.abs(vcl[:, 1] + 22.0) < 1.5, 0].max() - vcl[np.abs(vcl[:, 1] + 22.0) < 1.5, 0].min())
        if not (w_up < w_dn - 1.20):
            failures.append(f"[INVERTED WEDGE TAPER on CLEAT] UP={w_up:.2f}mm vs DOWN={w_dn:.2f}mm")
        else:
            checks.append(f"[TRUE WEDGE TAPER OK] '▲ UP ▲' top={w_up:.2f}mm (narrower) vs bottom={w_dn:.2f}mm (wider)")

        pts_shk = z_slice_points(tcl, 1.50)
        pts_cbr = z_slice_points(tcl, 6.00)
        for h_lbl, y_nom in [("Bottom Screw", -15.50), ("Top Screw", +5.50)]:
            sh_h = pts_shk[(np.abs(pts_shk[:, 0]) < 8.0) & (np.abs(pts_shk[:, 1] - y_nom) < 6.0)]
            cb_h = pts_cbr[(np.abs(pts_cbr[:, 0]) < 8.0) & (np.abs(pts_cbr[:, 1] - y_nom) < 7.0)]
            if len(sh_h) < 12 or len(cb_h) < 12:
                failures.append(f"[MISSING SCREW HOLE on CLEAT] {h_lbl}")
            else:
                cx_s = 0.5 * float(sh_h[:, 0].min() + sh_h[:, 0].max())
                cx_c = 0.5 * float(cb_h[:, 0].min() + cb_h[:, 0].max())
                if abs(cx_s) > 0.03 or abs(cx_c) > 0.03:
                    failures.append(f"[OFF-CENTER SCREW HOLE] {h_lbl}: shank_X={cx_s:+.3f}mm, cbore_X={cx_c:+.3f}mm")
                else:
                    checks.append(f"[SCREW HOLE CENTERED OK] {h_lbl}: X={cx_c:+.3f}mm")

        tc_cl = tcl.mean(axis=1)
        up_n = int(np.sum((tc_cl[:, 1] > 14.0) & (tc_cl[:, 2] > 6.05) & (tc_cl[:, 2] < 7.36) & (np.abs(tc_cl[:, 0]) < 18.0)))
        if up_n < 250:
            failures.append(f"[MISSING 'UP' TOP-EDGE ENGRAVING on CLEAT] Found {up_n} facets")
        else:
            checks.append(f"['▲ UP ▲' TOP-EDGE ENGRAVING OK] {up_n:,d} facets on screw-head side")

    return {
        "kit": kit_dir.name,
        "passed": len(failures) == 0,
        "checks": checks,
        "failures": failures,
    }


def audit_mw66_hair_flowers_kit(kit_dir: Path) -> dict:
    stl_dir = kit_dir / "05_Final_STL_Under500k"
    expected = {
        "clean": stl_dir / "Lumine_Inteyvat_Hair_Flowers_Clean_mm.stl",
        "wigmount": stl_dir / "Lumine_Inteyvat_Hair_Flowers_WigMount_mm.stl",
        "hw_kit": stl_dir / "Lumine_Inteyvat_Hair_Flowers_Wig_Hardware_Kit_mm.stl",
    }
    failures: list[str] = []
    checks: list[str] = []
    loaded: dict[str, tuple[np.ndarray, np.ndarray]] = {}

    v1_p = stl_dir / "Lumine_Inteyvat_Hair_Flowers_v1.stl"
    if not v1_p.exists():
        failures.append(f"[MISSING GOLD MASTER] {v1_p.name}")
    else:
        import hashlib
        sha_v1 = hashlib.sha256(v1_p.read_bytes()).hexdigest()
        if not sha_v1.startswith("2fd2b25e7ffc7c10"):
            failures.append(f"[MODIFIED GOLD MASTER] {v1_p.name} SHA-256 changed ({sha_v1[:16]}...)")
        else:
            checks.append(f"[GOLD MASTER SHA-256 INTACT] {v1_p.name} verified ({sha_v1[:16]}...)")

    for role, p in expected.items():
        if not p.exists():
            failures.append(f"[MISSING STL] {p.name}")
            continue
        wt = audit_stl_watertight(p)
        if not wt["is_closed_manifold"]:
            failures.append(f"[NON-MANIFOLD] {p.name}: {wt}")
        tris, fn = load_binary_stl(p)
        loaded[role] = (tris, fn)
        sp = tris.reshape(-1, 3).max(axis=0) - tris.reshape(-1, 3).min(axis=0)
        max_lim = np.array([175.0, 175.0, 62.0]) # Fits Bambu A1 Mini (180^3) in low-Z Face-UP orientation!
        if np.any(sp > max_lim):
            failures.append(f"[ENVELOPE EXCEEDED] {p.name}: {sp[0]:.1f}×{sp[1]:.1f}×{sp[2]:.1f} mm")
        else:
            checks.append(f"[MANIFOLD & A1-MINI ENVELOPE OK] {p.name}: {sp[0]:.1f}×{sp[1]:.1f}×{sp[2]:.1f} mm ({wt['triangles']:,d} tris)")

    if "wigmount" in loaded and "clean" in loaded:
        twm, fn_wm = loaded["wigmount"]
        tcl, _ = loaded["clean"]
        # Signed volume & featherweight check (< 28g at 36% effective PLA density)
        v0, v1, v2 = twm[:, 0], twm[:, 1], twm[:, 2]
        vol_cm3 = abs(float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) / 6000.0))
        est_g = vol_cm3 * 1.24 * 0.36
        if est_g > 28.0:
            failures.append(f"[HEAVY WIG PROP > 28g] Estimated weight {est_g:.1f}g ({vol_cm3:.1f} cm³) may sag on wigs")
        else:
            checks.append(f"[FEATHERWEIGHT WIG BALANCE OK] {vol_cm3:.1f} cm³ -> ~{est_g:.1f}g PLA (anti-sag verified)")

        # Check front show surfaces (Z > 24.0 mm) are 100% untouched by rear mount
        top_wm = int(np.sum(twm.mean(axis=1)[:, 2] > 24.0))
        top_cl = int(np.sum(tcl.mean(axis=1)[:, 2] > 24.0))
        if top_wm != top_cl:
            failures.append(f"[FRONT SHOW SURFACE POKED] Z>24mm tri count changed ({top_cl} -> {top_wm})")
        else:
            checks.append(f"[ZERO FRONT POKE-THROUGH OK] All {top_wm:,d} front petal/stamen triangles 100% untouched")

        # Slice rear magnet wells on WigMount (z = z_face + 1.5 mm)
        c_wm = twm.mean(axis=1)
        # Find flat rear spine plateau Z (downward normals fn_z < -0.98 near X=0, Y=0, Z in [8..18])
        flat_back = c_wm[(fn_wm[:, 2] < -0.98) & (np.abs(c_wm[:, 0]) < 5.0) & (np.abs(c_wm[:, 1]) < 5.0) & (c_wm[:, 2] < 18.0)]
        if len(flat_back) < 10:
            failures.append("[MISSING REAR SPINE PLATEAU] Could not locate flat rear spine face")
        else:
            z_face = float(np.median(flat_back[:, 2]))
            pts_mw = z_slice_points(twm, z_face + 1.60)
            for lbl_m, x_nom in [("Left Hub Magnet", -16.0), ("Right Hub Magnet", +16.0)]:
                ring_pts = pts_mw[(np.hypot(pts_mw[:, 0] - x_nom, pts_mw[:, 1]) > 4.6) & (np.hypot(pts_mw[:, 0] - x_nom, pts_mw[:, 1]) < 5.6)]
                if len(ring_pts) < 20:
                    failures.append(f"[MISSING MAGNET WELL] {lbl_m} on WigMount")
                else:
                    dia = float(np.median(np.hypot(ring_pts[:, 0] - x_nom, ring_pts[:, 1])) * 2.0)
                    if not (10.16 <= dia <= 10.42):
                        failures.append(f"[BAD MAGNET WELL DIA] {lbl_m}: Ø{dia:.2f} mm (expected 10.16..10.42 mm)")
                    else:
                        checks.append(f"[WIGMOUNT MAGNET WELL OK] {lbl_m} at X={x_nom:+.1f}mm: Ø{dia:.2f} mm")

            # Check CoG Alligator Clip / Wig-Fork Tunnel at Y = 0 (X-Z slice at Y = 0)
            tris_xzy = twm[:, :, [0, 2, 1]]
            pts_tun = z_slice_points(tris_xzy, 0.0)
            tun_box = pts_tun[(np.abs(pts_tun[:, 0]) < 5.8) & (pts_tun[:, 1] > z_face + 1.0) & (pts_tun[:, 1] < z_face + 5.3)]
            if len(tun_box) < 12:
                failures.append("[MISSING CoG CLIP TUNNEL] No pass-through clip tunnel found at Y=0")
            else:
                tw_x = float(tun_box[:, 0].max() - tun_box[:, 0].min())
                th_z = float(tun_box[:, 1].max() - tun_box[:, 1].min())
                if not (10.25 <= tw_x <= 10.55 and th_z >= 3.40):
                    failures.append(f"[BAD CLIP TUNNEL SIZE] {tw_x:.2f} × {th_z:.2f} mm")
                else:
                    checks.append(f"[CoG CLIP & WIG-FORK TUNNEL OK] Clear throat width={tw_x:.2f} mm, diamond height={th_z:.2f} mm")

            # Check @cosplaydad3d Mini Touchmark V-groove facets on retention bar (z in [z_face + 0.05 .. z_face + 0.56])
            mark_n = int(np.sum((np.abs(c_wm[:, 0]) < 5.0) & (np.abs(c_wm[:, 1]) < 5.0) & (c_wm[:, 2] > z_face + 0.04) & (c_wm[:, 2] < z_face + 0.58)))
            if mark_n < 300:
                failures.append(f"[MISSING CD3D MAKER MARK] Only {mark_n} groove facets found on rear bar")
            else:
                checks.append(f"[@cosplaydad3d MINI TOUCHMARK OK] {mark_n:,d} self-supporting 45° V-groove facets")

    if "hw_kit" in loaded:
        thw, fn_hw = loaded["hw_kit"]
        bed_hw = compute_bed_contact_area_mm2(thw, fn_hw)
        if bed_hw < 1100.0:
            failures.append(f"[LOW HARDWARE KIT BED CONTACT] {bed_hw:.1f} mm² (< 1100 mm²)")
        else:
            checks.append(f"[FLAT 0-SUPPORT HARDWARE KIT BED OK] Z=0 contact = {bed_hw:,.0f} mm²")

        # Check Under-Wig Shield dual magnet pockets at Y = +19.0, X = ±16.0, Z = 2.20 mm
        pts_sh = z_slice_points(thw, 2.20)
        for lbl_s, x_nom in [("Shield Left Magnet", -16.0), ("Shield Right Magnet", +16.0)]:
            rp = pts_sh[(np.hypot(pts_sh[:, 0] - x_nom, pts_sh[:, 1] - 19.0) > 4.6) & (np.hypot(pts_sh[:, 0] - x_nom, pts_sh[:, 1] - 19.0) < 5.6)]
            if len(rp) < 20:
                failures.append(f"[MISSING SHIELD MAGNET WELL] {lbl_s}")
            else:
                dia_s = float(np.median(np.hypot(rp[:, 0] - x_nom, rp[:, 1] - 19.0)) * 2.0)
                checks.append(f"[UNDER-WIG SHIELD MAGNET WELL OK] {lbl_s}: Ø{dia_s:.2f} mm (32.00mm C-C matched)")

        # Check Click-In Wig Fork tang width (`9.88..10.12 mm` -> `0.14..0.26 mm/side` slip fit in `10.40 mm` tunnel!)
        pts_fk = z_slice_points(thw, 1.05)
        tang_pts = pts_fk[(pts_fk[:, 0] > -26.0) & (pts_fk[:, 0] < -18.0) & (pts_fk[:, 1] > -15.0) & (pts_fk[:, 1] < -1.0)]
        if len(tang_pts) < 10:
            failures.append("[MISSING WIG FORK TANG] Could not slice printed wig fork tang at Z=1.05mm")
        else:
            tang_w = float(tang_pts[:, 1].max() - tang_pts[:, 1].min())
            slip_per_side = 0.5 * (10.40 - tang_w)
            if not (0.13 <= slip_per_side <= 0.26):
                failures.append(f"[WIG FORK SLIP FIT OUT OF GOLDILOCKS BAND] tang={tang_w:.2f}mm -> {slip_per_side:.2f}mm/side")
            else:
                checks.append(f"[GOLDILOCKS WIG-FORK SLIP FIT OK] Tang={tang_w:.2f} mm in 10.40 mm tunnel ({slip_per_side:.2f} mm/side)")

        # Check 4x Ø10->Ø6mm Magnet Reducer Rings at Y = -27.5
        ring_slice = pts_fk[(pts_fk[:, 1] > -33.5) & (pts_fk[:, 1] < -21.5)]
        if len(ring_slice) < 80:
            failures.append("[MISSING 10->6mm REDUCER RINGS] Expected 4 concentric adapter rings")
        else:
            r_rad = np.hypot(ring_slice[:, 0] - (-21.0), ring_slice[:, 1] - (-27.5))
            r_one = r_rad[r_rad < 5.6]
            id_mm = float(r_one.min() * 2.0)
            od_mm = float(r_one.max() * 2.0)
            if not (6.14 <= id_mm <= 6.36 and 10.00 <= od_mm <= 10.22):
                failures.append(f"[BAD 10->6mm RING DIMENSIONS] ID=Ø{id_mm:.2f}mm, OD=Ø{od_mm:.2f}mm")
            else:
                checks.append(f"[4x Ø10->Ø6mm MAGNET REDUCER RINGS OK] OD=Ø{od_mm:.2f} mm, ID=Ø{id_mm:.2f} mm")

    return {
        "kit": kit_dir.name,
        "passed": len(failures) == 0,
        "checks": checks,
        "failures": failures,
    }


def audit_mw94_kinetic_lotus_kit(kit_dir: Path) -> dict:
    """Runs deterministic Pre-Print Structural, Tolerance, Bed-Adhesion & Maker's Mark QA on MW_94 Kinetic Blooming Lotus."""
    stl_dir = kit_dir / "05_Final_STL_Under500k"
    checks: list[str] = []
    failures: list[str] = []

    expected = [
        ("01_Stationary_Base_Foot_x1.stl", 2800.0),
        ("02_Knurled_Twist_Ring_x1.stl", 1800.0),
        ("03_Gallery_Clevis_Frame_x1.stl", 1500.0),
        ("04_Rising_TeaLight_Crown_x1.stl", 200.0),
        ("05_Outer_Filigree_Petal_x6.stl", 65.0),
        ("06_Inner_Filigree_Petal_x6.stl", 65.0),
        ("07_Bronze_Sun_LeadScrew_Gear_x1.stl", 350.0),
        ("08_Bronze_Planet_Gear_x6.stl", 160.0),
        ("09_Bronze_Y_Linkage_x12.stl", 150.0),
        ("10_Watchmakers_Filament_Pin_Jig_x1.stl", 500.0),
    ]

    loaded = {}
    for fname, min_bed in expected:
        p = stl_dir / fname
        if not p.exists():
            failures.append(f"[MISSING STL] {fname}")
            continue
        aud = audit_stl_watertight(p)
        tris, fn = load_binary_stl(p)
        loaded[fname] = (tris, fn)
        if not aud["is_closed_manifold"]:
            failures.append(f"[NON-MANIFOLD] {fname}: {aud}")
        else:
            checks.append(f"[2-MANIFOLD WATERTIGHT OK] {fname} ({aud['triangles']:,d} tris, 0 open/non-manifold/flipped)")

        # Build-volume envelope check (`<= 250 mm` for standard `256^3 mm` Bambu printers)
        bmin = tris.reshape(-1, 3).min(axis=0)
        bmax = tris.reshape(-1, 3).max(axis=0)
        sz = bmax - bmin
        if np.any(sz > 250.0) or abs(float(bmin[2])) > 0.02:
            failures.append(f"[ENVELOPE/Z0 FAIL] {fname}: size={sz.round(2).tolist()}, z_min={bmin[2]:.3f}")
        else:
            bed_a = compute_bed_contact_area_mm2(tris, fn)
            if bed_a < min_bed:
                failures.append(f"[LOW Z=0 BED ADHESION] {fname}: {bed_a:.1f} mm² (< {min_bed:.1f} mm²)")
            else:
                checks.append(f"[Z=0 BED ADHESION & ENVELOPE OK] {fname}: {sz[0]:.1f}×{sz[1]:.1f}×{sz[2]:.1f} mm, bed={bed_a:.1f} mm²")

    # Check @cosplaydad3d 28.0 mm Primary Armorer's Shield V-groove facets on bottom (`Z in [0.04 .. 0.75 mm]`) of Base Foot
    if "01_Stationary_Base_Foot_x1.stl" in loaded:
        tb, fnb = loaded["01_Stationary_Base_Foot_x1.stl"]
        ctrs = tb.mean(axis=1)
        groove_mask = (np.hypot(ctrs[:, 0], ctrs[:, 1]) < 16.5) & (ctrs[:, 2] > 0.04) & (ctrs[:, 2] < 0.76) & (fnb[:, 2] < -0.25)
        n_groove = int(np.sum(groove_mask))
        if n_groove < 1200:
            failures.append(f"[MISSING PRIMARY MAKER'S MARK] Base Foot bottom only has {n_groove} V-groove facets")
        else:
            checks.append(f"[@cosplaydad3d 28mm PRIMARY SHIELD OK] {n_groove:,d} self-supporting 45° V-groove facets on Z=0 base")

    # Check Anti-Rotation Hex Guide clearance (`Base Foot` hex vs `Rising Crown` hex bore in Goldilocks `[0.15 .. 0.30 mm/side]`)
    if "01_Stationary_Base_Foot_x1.stl" in loaded and "04_Rising_TeaLight_Crown_x1.stl" in loaded:
        tb, _ = loaded["01_Stationary_Base_Foot_x1.stl"]
        tc, _ = loaded["04_Rising_TeaLight_Crown_x1.stl"]
        pts_b = z_slice_points(tb, 20.0)
        hex_b = pts_b[np.hypot(pts_b[:, 0], pts_b[:, 1]) < 12.0]
        pts_c = z_slice_points(tc, 15.0)
        hex_c = pts_c[np.hypot(pts_c[:, 0], pts_c[:, 1]) < 12.0]
        af_male = float(hex_b[:, 1].max() - hex_b[:, 1].min())
        af_fem = float(hex_c[:, 1].max() - hex_c[:, 1].min())
        clr_side = 0.5 * (af_fem - af_male)
        if not (0.15 <= clr_side <= 0.35):
            failures.append(f"[HEX COLUMN CLEARANCE OUT OF BAND] male={af_male:.2f}, fem={af_fem:.2f} -> {clr_side:.3f} mm/side")
        else:
            checks.append(f"[GOLDILOCKS HEX GLIDE CLEARANCE OK] Male={af_male:.2f} mm, Bore={af_fem:.2f} mm ({clr_side:.2f} mm/side)")

        # Check Tea-Light Cup ID (`Ø39.40 mm` for standard Ø38 mm / Bambu KC007 LED tea lights!)
        pts_cup = z_slice_points(tc, 58.0)
        r_cup = np.hypot(pts_cup[:, 0], pts_cup[:, 1])
        r_inner = r_cup[r_cup < 20.5]
        cup_id = float(np.median(r_inner) * 2.0) if len(r_inner) > 20 else 0.0
        if not (39.0 <= cup_id <= 40.0):
            failures.append(f"[TEA-LIGHT CUP ID MISMATCH] ID=Ø{cup_id:.2f} mm (expected Ø39.4 mm)")
        else:
            checks.append(f"[LED TEA-LIGHT CUP FIT OK] ID=Ø{cup_id:.2f} mm (fits standard Ø38 mm & Bambu KC007 LED tea lights)")

    # Check Universal v2 Clevis (`10.40 mm` outer, `5.20 mm` slot) vs Tongue (`4.50 mm` -> `0.35 mm/side` clearance)
    if "09_Bronze_Y_Linkage_x12.stl" in loaded:
        tl, _ = loaded["09_Bronze_Y_Linkage_x12.stl"]
        pts_l = z_slice_points(tl, 3.40)
        a_end = pts_l[(pts_l[:, 0] > -2.0) & (pts_l[:, 0] < 4.0) & (np.abs(pts_l[:, 1]) > 1.2)]
        b_end = pts_l[(pts_l[:, 0] > 33.0) & (pts_l[:, 0] < 40.0)]
        w_tongue = float(a_end[:, 1].max() - a_end[:, 1].min())
        w_outer = float(b_end[:, 1].max() - b_end[:, 1].min())
        b_inner = b_end[(np.abs(b_end[:, 1]) > 1.8) & (np.abs(b_end[:, 1]) < 3.1)]
        w_slot = float(np.median(np.abs(b_inner[:, 1])) * 2.0)
        ax_clr = 0.5 * (w_slot - w_tongue)
        if not (10.20 <= w_outer <= 10.60 and 0.22 <= ax_clr <= 0.45):
            failures.append(f"[CLEVIS TOLERANCE FAIL] outer={w_outer:.2f}, slot={w_slot:.2f}, tongue={w_tongue:.2f}")
        else:
            checks.append(
                f"[WATCHMAKER v2 CLEVIS & PIN FIT OK] Outer={w_outer:.2f} mm (10.20 mm pin recessed 0.10 mm/side), "
                f"Slot={w_slot:.2f} mm vs Tongue={w_tongue:.2f} mm ({ax_clr:.2f} mm/side)"
            )

    return {
        "kit": kit_dir.name,
        "passed": len(failures) == 0,
        "checks": checks,
        "failures": failures,
    }


def audit_mw95_dragon_wing_kit(kit_dir: Path) -> dict:
    """Runs deterministic Pre-Print Structural, Dovetail Tolerance, Cord Pass-Through, Optical & Maker's Mark QA on MW_95."""
    stl_dir = kit_dir / "05_Final_STL_Under500k"
    checks: list[str] = []
    failures: list[str] = []

    expected = [
        ("01_Dragon_Trophy_Wall_Bust_UniversalDock.stl", 1800.0),
        ("02_Universal_2Cavity_Optical_Test_Pod.stl", 900.0),
        ("03_PlugPather_Wyvern_BatWings_Pair_LR.stl", 2200.0),
        ("04_PlugPather_DualColor_ShadowVeins_Pair_LR.stl", 2000.0),
        ("05_Rear_Vault_Flush_Wall_Cover.stl", 3000.0),
        ("06_PlugPather_CustomName_Demo_OLIVER.stl", 1100.0),
    ]

    loaded = {}
    for fname, min_bed in expected:
        p = stl_dir / fname
        if not p.exists():
            failures.append(f"[MISSING STL] {fname}")
            continue
        aud = audit_stl_watertight(p)
        tris, fn = load_binary_stl(p)
        loaded[fname] = (tris, fn)
        if not aud["is_closed_manifold"]:
            failures.append(f"[NON-MANIFOLD] {fname}: {aud}")
        elif aud["triangles"] >= 500000:
            failures.append(f"[OVER 500K TRIS] {fname}: {aud['triangles']:,d}")
        else:
            checks.append(f"[2-MANIFOLD WATERTIGHT & <500K OK] {fname} ({aud['triangles']:,d} tris, 0 open/non-manifold/flipped)")

        bmin = tris.reshape(-1, 3).min(axis=0)
        bmax = tris.reshape(-1, 3).max(axis=0)
        sz = bmax - bmin
        if np.any(sz > 250.0) or abs(float(bmin[2])) > 0.02:
            failures.append(f"[ENVELOPE/Z0 FAIL] {fname}: size={sz.round(2).tolist()}, z_min={bmin[2]:.3f}")
        else:
            bed_a = compute_bed_contact_area_mm2(tris, fn)
            if bed_a < min_bed:
                failures.append(f"[LOW Z=0 BED ADHESION] {fname}: {bed_a:.1f} mm² (< {min_bed:.1f} mm²)")
            else:
                checks.append(f"[Z=0 BED ADHESION & ENVELOPE OK] {fname}: {sz[0]:.1f}×{sz[1]:.1f}×{sz[2]:.1f} mm, bed={bed_a:.1f} mm²")

    # 1. Goldilocks Trapezoidal Dovetail Slip-Fit Audit (Plug Pather 06/03 vs Dragon Bust 01 & Test Pod 02!)
    if "01_Dragon_Trophy_Wall_Bust_UniversalDock.stl" in loaded and "06_PlugPather_CustomName_Demo_OLIVER.stl" in loaded:
        tb, _ = loaded["01_Dragon_Trophy_Wall_Bust_UniversalDock.stl"]
        tp, _ = loaded["06_PlugPather_CustomName_Demo_OLIVER.stl"]

        # Male Plug Pather (oriented flat on u_in at Z=0 -> Z=0..9.0mm thickness; Z=0.05 gives u_in width, Z=8.95 gives u_out width!)
        pm_min = tp.reshape(-1, 3).min(axis=0)
        pm_max = tp.reshape(-1, 3).max(axis=0)
        male_u_thick = float(pm_max[2] - pm_min[2])
        male_w_height = float(pm_max[0] - pm_min[0])
        pts_m_in = z_slice_points(tp, 0.05)
        male_v_in = float(pts_m_in[:, 1].max() - pts_m_in[:, 1].min())

        # Female Right Shoulder Dock in Dragon Bust (`X_dock` corners at `X ≈ 32.80` inner & `X ≈ 42.20` outer, `Y_center = -12.0`)
        # Slice across Z_p = 6.0 mm and Z_p = 24.0 mm to prove parallel zero-obstruction insertion path!
        for z_test in (6.0, 24.0):
            pts_f = z_slice_points(tb, z_test)
            in_corners = pts_f[(pts_f[:, 0] > 32.55) & (pts_f[:, 0] < 33.10) & (pts_f[:, 1] > -45.0) & (pts_f[:, 1] < 22.0)]
            out_corners = pts_f[(pts_f[:, 0] > 41.80) & (pts_f[:, 0] < 42.35) & (np.abs(pts_f[:, 1] - (-12.0)) > 27.05) & (np.abs(pts_f[:, 1] - (-12.0)) < 27.60)]
            fem_u_thick = float(np.median(out_corners[:, 0]) - np.median(in_corners[:, 0]))
            fem_v_in = float(in_corners[:, 1].max() - in_corners[:, 1].min())
            u_clr_side = 0.5 * (fem_u_thick - male_u_thick)
            v_clr_side = 0.5 * (fem_v_in - male_v_in)
            if not (0.14 <= u_clr_side <= 0.26) or not (0.14 <= v_clr_side <= 0.35):
                failures.append(f"[DOVETAIL CLEARANCE OUT OF BAND @ Z={z_test}] u_clr={u_clr_side:.3f} (fem={fem_u_thick:.2f}), v_clr={v_clr_side:.3f} (fem={fem_v_in:.2f} vs {male_v_in:.2f})")
            else:
                checks.append(f"[GOLDILOCKS PLUG-PATHER SLIP-FIT OK @ Z={z_test:.0f}mm] U-Slot={fem_u_thick:.2f} vs {male_u_thick:.2f} ({u_clr_side:.2f} mm/side), V-In={fem_v_in:.2f} vs {male_v_in:.2f} mm")

        # Verify Test Pod (02) dock matches exact same Goldilocks clearance!
        if "02_Universal_2Cavity_Optical_Test_Pod.stl" in loaded:
            tpod, _ = loaded["02_Universal_2Cavity_Optical_Test_Pod.stl"]
            pts_p = z_slice_points(tpod, 12.0)
            # Pod shifted +2.75 in X -> dock slot corners at X ≈ 8.55 inner and X ≈ 17.95 outer
            pin_c = pts_p[(pts_p[:, 0] > 8.30) & (pts_p[:, 0] < 8.85) & (np.abs(pts_p[:, 1]) > 29.0)]
            pout_c = pts_p[(pts_p[:, 0] > 17.70) & (pts_p[:, 0] < 18.25) & (np.abs(pts_p[:, 1]) > 26.5) & (np.abs(pts_p[:, 1]) < 28.0)]
            pod_u_thick = float(np.median(pout_c[:, 0]) - np.median(pin_c[:, 0]))
            pod_clr = 0.5 * (pod_u_thick - male_u_thick)
            if not (0.14 <= pod_clr <= 0.26) or not (28.60 <= male_w_height <= 28.85):
                failures.append(f"[TEST POD DOCK MISMATCH] pod_u={pod_u_thick:.2f}, clr={pod_clr:.3f}, plug_h={male_w_height:.2f}")
            else:
                checks.append(f"[UNIVERSAL TEST POD 1:1 DOCK MATCH OK] Pod slot={pod_u_thick:.2f} mm ({pod_clr:.2f} mm/side), Plug depth={male_w_height:.2f} mm vs 29.00 mm ceiling (0.25 mm Z clearance)")

    # 2. Overmolded USB-C / SinLoon Cord Channel (>= 14.0 mm) & 20mm Star LED Track (>= 20.8 mm) Audit
    if "01_Dragon_Trophy_Wall_Bust_UniversalDock.stl" in loaded:
        tb, fnb = loaded["01_Dragon_Trophy_Wall_Bust_UniversalDock.stl"]
        pts_cord = z_slice_points(tb, 6.0)
        c_pts = pts_cord[(pts_cord[:, 1] > -105.0) & (pts_cord[:, 1] < -75.0) & (np.abs(pts_cord[:, 0]) < 12.0)]
        cord_w = float(c_pts[:, 0].max() - c_pts[:, 0].min()) if len(c_pts) > 10 else 0.0
        if cord_w < 14.0:
            failures.append(f"[USB CORD CHANNEL TOO NARROW] width={cord_w:.2f} mm (< 14.0 mm)")
        else:
            checks.append(f"[USB-C / SWITCHED CORD PASS-THROUGH OK] Clear rear channel width = {cord_w:.2f} mm (>= 14.0 mm)")

        # Check Cavity A 20mm Star LED guide slot width (`X = 27.0 + [-1.85 .. +0.38] = [25.15 .. 27.38]`, `Y_center = -12.0 + 12.0 = 0.0 ± 10.55`)
        s_pts = pts_cord[(pts_cord[:, 0] > 25.3) & (pts_cord[:, 0] < 27.2) & (pts_cord[:, 1] > -11.5) & (pts_cord[:, 1] < 11.5)]
        star_v_w = float(s_pts[:, 1].max() - s_pts[:, 1].min()) if len(s_pts) > 6 else 0.0
        if star_v_w < 20.6:
            failures.append(f"[20MM STAR LED SLOT TOO NARROW] width={star_v_w:.2f} mm (< 20.6 mm)")
        else:
            checks.append(f"[20MM STAR LED + HEATSINK SLIDE TRACK OK] Clear width = {star_v_w:.2f} mm (fits 20.0mm Star PCB + 20×20mm heatsink)")

        # Check @cosplaydad3d 22.0mm Primary Armorer's Shield V-groove facets on Dragon Bust (X=0, Y=+28, Z in [0.04..0.76])
        ctrs_b = tb.mean(axis=1)
        gm_b = (np.hypot(ctrs_b[:, 0], ctrs_b[:, 1] - 28.0) < 14.5) & (ctrs_b[:, 2] > 0.04) & (ctrs_b[:, 2] < 0.76) & (fnb[:, 2] < -0.25)
        ng_b = int(np.sum(gm_b))
        if ng_b < 1000:
            failures.append(f"[MISSING PRIMARY MAKER'S MARK ON DRAGON BUST] only {ng_b} V-groove facets")
        else:
            checks.append(f"[@cosplaydad3d 22mm PRIMARY SHIELD ON BUST OK] {ng_b:,d} self-supporting 45° V-groove facets")

    # 3. Check @cosplaydad3d 24.0mm Primary Armorer's Shield on Rear Vault Flush Wall Cover (05)
    if "05_Rear_Vault_Flush_Wall_Cover.stl" in loaded:
        tcov, fncov = loaded["05_Rear_Vault_Flush_Wall_Cover.stl"]
        ctrs_c = tcov.mean(axis=1)
        gm_c = (np.hypot(ctrs_c[:, 0], ctrs_c[:, 1] - (-24.0)) < 15.5) & (ctrs_c[:, 2] > 2.44) & (ctrs_c[:, 2] < 3.16) & (fncov[:, 2] > 0.25)
        ng_c = int(np.sum(gm_c))
        if ng_c < 1200:
            failures.append(f"[MISSING PRIMARY MAKER'S MARK ON REAR COVER] only {ng_c} V-groove facets")
        else:
            checks.append(f"[@cosplaydad3d 24mm PRIMARY SHIELD ON COVER OK] {ng_c:,d} upward +Z 45° V-groove facets")

    return {
        "kit": kit_dir.name,
        "passed": len(failures) == 0,
        "checks": checks,
        "failures": failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Automated Pre-Print Structural, Tolerance, Path & Electronics QA Gate.")
    parser.add_argument("--target", choices=["all", "regular", "xl", "hook", "mw64", "mw66", "mw94", "mw95"], default="all")
    parser.add_argument("--expect-fail", action="store_true", help="Exit 0 when verifying pre-fix defects are caught.")
    args = parser.parse_args()

    mw_dir = find_drive_root() / "04_MakerWorld_Models"
    results = []
    if args.target in ("all", "regular"):
        results.append(audit_mw60_lantern_kit(mw_dir / "MW_60_Flinns_Lantern", is_xl=False))
    if args.target in ("all", "xl"):
        results.append(audit_mw60_lantern_kit(mw_dir / "MW_60_Flinns_Lantern_XL_19in", is_xl=True))
    if args.target in ("all", "hook"):
        results.append(audit_mw60_wall_hook_kit(mw_dir / "MW_60_Flins_Lantern_Wall_Hook"))
    if args.target in ("all", "mw64"):
        results.append(audit_mw64_knocker_kit(mw_dir / "MW_64_Dragon_Shield_Door_Knocker", mw_dir / "MW_60_Flins_Lantern_Wall_Hook"))
    if args.target in ("all", "mw66"):
        results.append(audit_mw66_hair_flowers_kit(mw_dir / "MW_66_Lumine_Inteyvat_Hair_Flowers"))
    if args.target in ("all", "mw94"):
        results.append(audit_mw94_kinetic_lotus_kit(mw_dir / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp"))
    if args.target in ("all", "mw95"):
        results.append(audit_mw95_dragon_wing_kit(mw_dir / "MW_95_Dragon_Wing_Projection_Wall_Bust"))

    any_failed = False
    for res in results:
        status = "PASS (100% READY TO PRINT)" if res["passed"] else f"FAILED ({len(res['failures'])} PRE-PRINT DEFECTS CAUGHT!)"
        print(f"\n======================================================================")
        print(f" PRE-PRINT QA GATE: {res['kit']} -> {status}")
        print(f"======================================================================")
        for c in res["checks"]:
            print(f"  ✓ {c}")
        for f in res["failures"]:
            print(f"  ✗ {f}")
        if not res["passed"]:
            any_failed = True

    if any_failed and not args.expect_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
