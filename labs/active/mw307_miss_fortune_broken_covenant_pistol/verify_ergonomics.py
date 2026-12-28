#!/usr/bin/env python3
"""Fast exact 2D/3D ergonomic measurement suite for MW_307 trigger, trigger guard, and grip."""

from __future__ import annotations

import cv2
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt, label

from pistol_engine import PistolSculptConfig, build_pistol_manifold_gun_frame


def main() -> None:
    cfg = PistolSculptConfig(version=6)
    m = build_pistol_manifold_gun_frame(cfg)
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.int32)
    tm = trimesh.Trimesh(vertices=v, faces=f, process=False)

    # Fast exact Y=0 plane section via trimesh.section + OpenCV rasterization (~0.2 s!)
    sec = tm.section(plane_origin=[0.0, 0.0, 0.0], plane_normal=[0.0, 1.0, 0.0])
    assert sec is not None, "Y=0 section empty!"

    # Rasterize [gx: 230..325] x [gz: -75..-10] at 0.25 mm/px!
    gx0, gx1 = 230.0, 325.0
    gz0, gz1 = -75.0, -10.0
    res = 0.25  # mm/px
    W = int(round((gx1 - gx0) / res)) + 1
    H = int(round((gz1 - gz0) / res)) + 1

    # Extract closed 2D polygons in (gx, gz) plane from sec.discrete
    # Even-odd fill handles holes (the trigger guard void!) automatically!
    mask = np.zeros((H, W), dtype=np.uint8)
    for poly3 in sec.discrete:
        px = np.round((poly3[:, 0] - gx0) / res).astype(np.int32)
        pz = np.round((gz1 - poly3[:, 2]) / res).astype(np.int32)
        pts = np.column_stack([px, pz]).reshape(-1, 1, 2)
        layer = np.zeros((H, W), dtype=np.uint8)
        cv2.fillPoly(layer, [pts], 1)
        mask ^= layer

    # Find internal closed void(s) not touching image border
    open_mask = mask == 0
    lbl, n = label(open_mask)
    border = set(lbl[0, :]) | set(lbl[-1, :]) | set(lbl[:, 0]) | set(lbl[:, -1])
    void_mask = np.zeros_like(open_mask)
    for i in range(1, n + 1):
        if i not in border:
            void_mask |= lbl == i

    dt = distance_transform_edt(void_mask) * res
    gx_arr = gx0 + np.arange(W) * res
    gz_arr = gz1 - np.arange(H) * res

    iy, ix = np.unravel_index(np.argmax(dt), dt.shape)
    max_d = 2.0 * float(dt[iy, ix])

    # Split void in front of trigger (gx < 282) vs behind trigger (gx > 286)
    dt_front = dt.copy()
    dt_front[:, gx_arr > 282.0] = 0.0
    iy_f, ix_f = np.unravel_index(np.argmax(dt_front), dt_front.shape)

    dt_rear = dt.copy()
    dt_rear[:, gx_arr < 286.0] = 0.0
    iy_r, ix_r = np.unravel_index(np.argmax(dt_rear), dt_rear.shape)

    print("=== MW_307 V6 ERGONOMIC TRIGGER & GUARD AUDIT ===")
    print(f"  Total trigger-guard void area          : {void_mask.sum() * res * res:.1f} mm^2")
    print(f"  MAX inscribed finger diameter (overall): {max_d:.1f} mm  at (gx={gx_arr[ix]:.1f}, gz={gz_arr[iy]:.1f})")
    print(f"  MAX gloved-finger diam IN FRONT trigger: {2.0*dt_front.max():.1f} mm  at (gx={gx_arr[ix_f]:.1f}, gz={gz_arr[iy_f]:.1f})")
    print(f"  MAX clearance BEHIND trigger           : {2.0*dt_rear.max():.1f} mm  at (gx={gx_arr[ix_r]:.1f}, gz={gz_arr[iy_r]:.1f})")

    # Print crisp 2mm ASCII side slice of trigger box (gx: 236..316, gz: -18..-68)
    print("\n=== Y=0 TRIGGER BOX SLICE (gx: 236..316, gz: -18..-68) ===")
    cols = [int(round((x - gx0) / res)) for x in range(236, 317, 2)]
    print("    " + "".join([f"{x//10%10}" if (x - 236) % 10 == 0 else " " for x in range(236, 317, 2)]))
    print("    " + "".join([f"{x%10}" if (x - 236) % 10 == 0 else " " for x in range(236, 317, 2)]))
    for gz in range(-18, -69, -2):
        r = int(round((gz1 - gz) / res))
        row = "".join(["#" if mask[r, c] else ("." if void_mask[r, c] else " ") for c in cols])
        print(f"{gz:+4d}|{row}")

    # Measure grip circumference & cross-section across adult palm zone (gz = -35..-65)
    print("\n=== GRIP PALM CROSS-SECTION & CIRCUMFERENCE ===")
    for gz_test in [-35.0, -45.0, -55.0, -65.0]:
        sl = tm.section(plane_origin=[0.0, 0.0, gz_test], plane_normal=[0.0, 0.0, 1.0])
        if sl is not None:
            for ent in sl.discrete:
                if ent[:, 0].mean() > 300:
                    dx = ent[:, 0].max() - ent[:, 0].min()
                    dy = ent[:, 1].max() - ent[:, 1].min()
                    perim = float(np.sum(np.linalg.norm(np.diff(ent, axis=0), axis=1)))
                    print(
                        f"  gz={gz_test:+5.1f} mm: depth(gx)={dx:4.1f} mm, width(gy)={dy:4.1f} mm, "
                        f"circumference={perim:5.1f} mm  [front={ent[:,0].min():.1f}..back={ent[:,0].max():.1f}]"
                    )


if __name__ == "__main__":
    main()
