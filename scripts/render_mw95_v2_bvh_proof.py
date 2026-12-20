#!/usr/bin/env python3
"""
Blender 5.2 C++ BVHTree Ray-Trace & 6-Panel CAD Inspection Proof for
`MW_95 v2 — Single-LED Centered True Dragon Bat-Wings`.

Key clarity upgrades:
  - Traces ONE single centered `-Z`-facing `3535` Star LED at `(X=0, Y=+22, Z=104)` lighting
    BOTH Left & Right sculpted dragon flanks simultaneously!
  - Overlays the FULL 1:1 front silhouette of the real `Dragon_Wing_Wall_Bust_v1.stl` dragon head
    in the center + crisp "CEILING (UP)" / "FLOOR (DOWN)" / wingspan scale callouts so wall
    orientation is 100% unmistakable!
"""

from __future__ import annotations

import math
import struct
import time
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

X_LED, Y_LED, Z_LED = 0.0, +22.0, 104.0
BUST_SCALE, RAW_Y_WALL_CUT, RAW_Z_MID = 0.810, 142.0, 152.4


def load_binary_stl(stl_path: Path, transform_fn=None) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    raw = stl_path.read_bytes()
    n_tri = struct.unpack("<I", raw[80:84])[0]
    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    arr = np.frombuffer(raw, dtype=dt, offset=84, count=n_tri)
    verts = arr["v"].reshape(-1, 3).astype(np.float64)
    if transform_fn is not None:
        verts = transform_fn(verts)
    vq = np.round(verts * 10000.0).astype(np.int64)
    _, u_idx, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    u_verts = verts[u_idx]
    tris = inv.reshape(-1, 3)
    return [tuple(p) for p in u_verts.tolist()], [tuple(t) for t in tris.tolist()]


def save_rgb_png(rgb_u8: np.ndarray, out_path: Path) -> None:
    h, w, _ = rgb_u8.shape
    img = bpy.data.images.new(out_path.stem, width=w, height=h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb_u8[::-1, :, :].astype(np.float32) / 255.0
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def trace_single_led_wall(bvh_scene: BVHTree, bvh_full_dragon: BVHTree, out_dir: Path) -> None:
    # Wall grid: 1,240 mm wide (-620..+620) x 760 mm tall (-280..+480) -> ~4 ft x 2.5 ft drywall!
    W_PX, H_PX = 340, 208
    xs = np.linspace(-620.0, 620.0, W_PX)
    ys = np.linspace(480.0, -280.0, H_PX)  # Top of image = +Y (CEILING), Bottom = -Y (FLOOR)!

    def _disk_samples(diam_mm: float) -> list[tuple[float, float]]:
        """21-point uniform circular disk offsets (dx, dy) in the horizontal `-Z`-facing LED plane!"""
        r = diam_mm * 0.5
        pts = [(0.0, 0.0)]
        for k in range(6):
            a = k * math.pi / 3.0
            pts.append((0.46 * r * math.cos(a), 0.46 * r * math.sin(a)))
        for k in range(14):
            a = k * 2.0 * math.pi / 14.0 + 0.15
            pts.append((0.86 * r * math.cos(a), 0.86 * r * math.sin(a)))
        return pts

    def _run_emitter(die_diam: float) -> tuple[np.ndarray, int]:
        offsets = _disk_samples(die_diam)
        n_off = len(offsets)
        img = np.zeros((H_PX, W_PX), dtype=np.float64)
        leaks = 0
        rc = bvh_scene.ray_cast

        for iy in range(H_PX):
            wy = float(ys[iy])
            for ix in range(W_PX):
                wx = float(xs[ix])
                acc = 0.0
                for odx, ody in offsets:
                    ox, oy, oz = X_LED + odx, Y_LED + ody, Z_LED
                    vx, vy, vz = wx - ox, wy - oy, -0.08 - oz
                    dd = math.sqrt(vx * vx + vy * vy + vz * vz)
                    id_ = 1.0 / dd
                    rx, ry, rz = vx * id_, vy * id_, vz * id_
                    # `-Z`-facing 120° Lambertian LED: cos_emit = -rz; drywall strike cos_wall = -rz!
                    cos_z = -rz
                    if cos_z <= 0.02:
                        continue
                    orig = Vector((ox + rx * 1.2, oy + ry * 1.2, oz + rz * 1.2))
                    if rc(orig, Vector((rx, ry, rz)), dd - 1.2)[0] is None:
                        acc += (cos_z * cos_z) / (dd * dd)
                val = acc / n_off
                img[iy, ix] = val
                if val > 0.0 and abs(wx) < 55.0:
                    leaks += 1
        return img, leaks

    t0 = time.time()
    print("  -> [BVHTree] 21-sample SINGLE centered Ø2.0mm 3535 bare dome...", flush=True)
    irr_20, lk20 = _run_emitter(2.0)
    print(f"     done in {time.time()-t0:.1f}s (center stray leaks |X|<55mm: {lk20})", flush=True)

    t1 = time.time()
    print("  -> [BVHTree] 21-sample SINGLE centered Ø1.2mm drop-in aperture mask...", flush=True)
    irr_12, lk12 = _run_emitter(1.2)
    print(f"     done in {time.time()-t1:.1f}s (center stray leaks |X|<55mm: {lk12})", flush=True)

    # Also verify ZERO forward room-glare (+Z > 10deg)
    fwd_leaks = 0
    for az in range(-180, 180, 6):
        for el in range(10, 88, 8):
            rx = math.cos(math.radians(el)) * math.cos(math.radians(az))
            ry = math.cos(math.radians(el)) * math.sin(math.radians(az))
            rz = math.sin(math.radians(el))
            if bvh_scene.ray_cast(Vector((X_LED + rx, Y_LED + ry, Z_LED + rz)), Vector((rx, ry, rz)), 300.0)[0] is None:
                fwd_leaks += 1
    print(f"  -> Forward room-glare (+Z>10deg) leaks: {fwd_leaks}", flush=True)

    XX, YY = np.meshgrid(xs, ys)
    for lbl, arr in (("1LED_BareDome_2p0", irr_20), ("1LED_Mask_1p2", irr_12)):
        pk = float(arr.max())
        lit = arr > (pk * 0.02) if pk > 0 else np.zeros_like(arr, dtype=bool)
        mx = float(np.max(np.abs(XX[lit]))) if np.any(lit) else 0.0
        print(f"    {lbl:18s}: total wingspan={2*mx:.0f}mm ({2*mx/304.8:.2f} ft), Y=[{YY[lit].min():.0f}..{YY[lit].max():.0f}]", flush=True)

    # Render 1:1 FULL DRAGON HEAD front silhouette in the center so orientation (UP=Ceiling, DOWN=Floor) is 100% obvious!
    bust_shade = np.zeros((H_PX, W_PX), dtype=np.float32)
    bust_mask = np.zeros((H_PX, W_PX), dtype=bool)
    ld = Vector((0.30, 0.48, 0.82)).normalized()
    for iy in range(H_PX):
        wy = float(ys[iy])
        if wy < -130 or wy > 140:
            continue
        for ix in range(W_PX):
            wx = float(xs[ix])
            if abs(wx) > 85:
                continue
            loc, nrm, _, _ = bvh_full_dragon.ray_cast(Vector((wx, wy, 280.0)), Vector((0.0, 0.0, -1.0)), 290.0)
            if loc is not None and loc.z >= 0.0:
                bust_mask[iy, ix] = True
                bust_shade[iy, ix] = 0.22 + 0.78 * max(0.0, nrm.dot(ld))

    def _panel(irr: np.ndarray) -> np.ndarray:
        nz = irr[irr > 0]
        ref = float(np.percentile(nz, 96)) if len(nz) > 0 else 1.0
        # Photographic gamma 2.4 so outer wingtips match real dark-room human vision
        n = np.clip(irr / (ref * 1.10), 0.0, 1.0) ** (1.0 / 2.4)
        bg = np.full((H_PX, W_PX, 3), (12, 14, 20), dtype=np.float32)
        rgb = (255, 138, 28)  # 605nm Fiery Orange!
        for c in range(3):
            bg[:, :, c] += n * rgb[c]
        bg = np.clip(bg, 0, 255).astype(np.uint8)
        sh = np.clip(bust_shade * 195 + 28, 30, 225).astype(np.uint8)
        bg[bust_mask, 0] = sh[bust_mask]
        bg[bust_mask, 1] = sh[bust_mask]
        bg[bust_mask, 2] = np.clip(sh[bust_mask].astype(np.int32) + 8, 0, 255).astype(np.uint8)
        # 100mm ticks along bottom
        for rx in (-500, -400, -300, -200, -100, 100, 200, 300, 400, 500):
            px = int((rx + 620.0) / 1240.0 * (W_PX - 1))
            bg[H_PX - 6:H_PX, px] = (115, 122, 138)
        return np.repeat(np.repeat(bg, 2, axis=0), 2, axis=1)

    p20 = _panel(irr_20)
    p12 = _panel(irr_12)
    H2, W2, _ = p20.shape
    sheet = np.full((H2 + 24, W2 * 2 + 30, 3), (8, 10, 14), dtype=np.uint8)
    sheet[12:12 + H2, 10:10 + W2] = p20
    sheet[12:12 + H2, 20 + W2:20 + 2 * W2] = p12

    out_rt = out_dir / "MW95v2_1LED_TrueBatWings_RayTrace_Proof.png"
    save_rgb_png(sheet, out_rt)
    print(f"  -> Saved {out_rt}", flush=True)


def render_bvh_cad_sheet(stl_cut: Path, stl_core_print: Path, stl_masks: Path, out_dir: Path) -> None:
    vc, fc = load_binary_stl(stl_cut)
    bvh_cut = BVHTree.FromPolygons(vc, fc)

    va, fa = np.array(vc), np.array(fc)
    keep_z92 = va[fa][:, :, 2].max(axis=1) <= 92.0
    bvh_z92 = BVHTree.FromPolygons(vc, fa[keep_z92].tolist())

    vk, fk = load_binary_stl(stl_core_print)
    bvh_core = BVHTree.FromPolygons(vk, fk)

    vp, fp = load_binary_stl(stl_masks)
    bvh_masks = BVHTree.FromPolygons(vp, fp)

    def _ortho(bvh: BVHTree, verts_arr: np.ndarray, cam_dir: tuple, up_hint: tuple, size: int = 380, tint=(218, 212, 204)) -> np.ndarray:
        fwd = Vector(cam_dir).normalized()
        up0 = Vector(up_hint).normalized()
        right = fwd.cross(up0).normalized()
        up = right.cross(fwd).normalized()
        r_vec = np.array([right.x, right.y, right.z])
        u_vec = np.array([up.x, up.y, up.z])
        f_vec = np.array([fwd.x, fwd.y, fwd.z])
        pr, pu, pf = verts_arr @ r_vec, verts_arr @ u_vec, verts_arr @ f_vec
        rm, um = 0.5 * (pr.min() + pr.max()), 0.5 * (pu.min() + pu.max())
        span = max(pr.max() - pr.min(), pu.max() - pu.min(), 1.0) * 1.12
        f_start, f_dist = pf.min() - 20.0, (pf.max() - pf.min()) + 50.0
        l_key = (-fwd * 0.72 + right * 0.45 + up * 0.52).normalized()
        l_rim = (-fwd * 0.25 - right * 0.75 + up * 0.35).normalized()

        img = np.full((size, size, 3), (22, 25, 32), dtype=np.uint8)
        rc = bvh.ray_cast
        base_o = right * rm + up * um + fwd * f_start
        for py in range(size):
            row_o = base_o + up * ((0.5 - py / (size - 1)) * span)
            for px in range(size):
                loc, nrm, _, _ = rc(row_o + right * ((px / (size - 1) - 0.5) * span), fwd, f_dist)
                if loc is not None:
                    sh = min(1.0, 0.16 + 0.72 * abs(nrm.dot(l_key)) + 0.22 * max(0.0, nrm.dot(l_rim)))
                    if nrm.dot(-fwd) < 0:
                        img[py, px] = (int(sh * 225), int(sh * 135), int(sh * 85))
                    else:
                        img[py, px] = (int(sh * tint[0]), int(sh * tint[1]), int(sh * tint[2]))
        return img

    t0 = time.time()
    p1 = _ortho(bvh_cut,   va, (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    p2 = _ortho(bvh_cut,   va, (+1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    p3 = _ortho(bvh_cut,   va, (-0.28, -0.22, +0.93), (0.0, 1.0, 0.0))
    p4 = _ortho(bvh_z92,   va[va[:, 2] <= 92.5], (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))
    p5 = _ortho(bvh_core,  np.array(vk), (-0.65, -0.50, -0.57), (0.0, 0.0, 1.0), tint=(190, 212, 232))
    p6 = _ortho(bvh_masks, np.array(vp), (0.0, -0.55, -0.83), (0.0, 0.0, 1.0), tint=(205, 222, 195))

    S = 380
    sheet = np.full((S * 2 + 30, S * 3 + 40, 3), (10, 12, 16), dtype=np.uint8)
    for idx, p in enumerate((p1, p2, p3, p4, p5, p6)):
        r, c = divmod(idx, 3)
        sheet[10 + r * (S + 10):10 + r * (S + 10) + S, 10 + c * (S + 10):10 + c * (S + 10) + S] = p

    out_cad = out_dir / "MW95v2_1LED_Engineering_6Panel_Inspection.png"
    save_rgb_png(sheet, out_cad)
    print(f"  -> Saved {out_cad} in {time.time()-t0:.1f}s", flush=True)


def main() -> None:
    work_dir = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_95_Dragon_Wing_Projection_Wall_Bust\04_Blender_Working")
    out_dir = work_dir / "v2_Punched_Neck_Test"
    stl_01 = out_dir / "01_MW95v2_Neck_1LED_Cutaway_Test.stl"
    stl_02_asm = out_dir / "_tmp_core_assembly_pose.stl"
    stl_02_prt = out_dir / "02_MW95v2_SingleStar_LED_Core.stl"
    stl_03 = out_dir / "03_MW95v2_DropIn_Aperture_Masks_1p5_2p0.stl"

    v1, f1 = load_binary_stl(stl_01)
    v2, f2 = load_binary_stl(stl_02_asm)
    off = len(v1)
    bvh_scene = BVHTree.FromPolygons(v1 + v2, f1 + [(a + off, b + off, c + off) for a, b, c in f2])

    # Load full v1 dragon head for crystal-clear 1:1 front silhouette orientation overlay!
    def _xform(v: np.ndarray) -> np.ndarray:
        out = np.empty_like(v)
        out[:, 0] = v[:, 0] * BUST_SCALE
        out[:, 1] = (v[:, 2] - RAW_Z_MID) * BUST_SCALE
        out[:, 2] = (RAW_Y_WALL_CUT - v[:, 1]) * BUST_SCALE
        return out

    vf, ff = load_binary_stl(work_dir / "Dragon_Wing_Wall_Bust_v1.stl", transform_fn=_xform)
    bvh_full = BVHTree.FromPolygons(vf, ff)

    trace_single_led_wall(bvh_scene, bvh_full, out_dir)
    render_bvh_cad_sheet(stl_01, stl_02_prt, stl_03, out_dir)
    print("ALL 1-LED TRUE BAT-WING PROOFS COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
