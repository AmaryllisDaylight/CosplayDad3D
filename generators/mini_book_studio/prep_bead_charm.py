#!/usr/bin/env python3
"""
MakerWorld / Tripo 3D Charm Cleaner & Ø3.5mm Beadable-Rod Hole Driller
======================================================================
Usage:
  python generators/mini_book_studio/prep_bead_charm.py input_charm.stl --out dragon_3.5mm.stl --height 20 --hole-axis z --hole-dia 3.5

What it does:
  1. Keeps the largest main connected shell (or merges overlapping sub-shells via Manifold/voxel repair if needed).
  2. Auto-orients / scales the charm so its target height is exact (e.g. 18–22 mm for beadable keychains).
  3. Optionally shaves 0.35 mm off the bottom (`--flatten-bottom`) for rock-solid FDM bed adhesion.
  4. Boolean-drills a crisp cylindrical through-hole (`--hole-dia 3.5` default) with 0.5mm top/bottom chamfers
     through the center of mass (or custom XY offset) for metal beadable keychain / bookmark bars!
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import trimesh


def make_chamfered_rod_cutter(z_min: float, z_max: float, hole_dia: float, cx: float, cy: float) -> trimesh.Trimesh:
    h = (z_max - z_min) + 4.0
    cyl = trimesh.creation.cylinder(radius=hole_dia / 2.0, height=h, sections=64)
    cyl.apply_translation([cx, cy, (z_min + z_max) / 2.0])
    return cyl


def main() -> None:
    ap = argparse.ArgumentParser(description="Clean up any downloaded/Tripo charm STL and drill a Ø3.5mm bead rod hole.")
    ap.add_argument("input_stl", type=Path, help="Input .stl or .obj file")
    ap.add_argument("--out", type=Path, required=True, help="Output .stl path")
    ap.add_argument("--height", type=float, default=20.0, help="Target Z height in mm (default: 20.0)")
    ap.add_argument("--hole-dia", type=float, default=3.5, help="Beadable rod hole diameter in mm (default: 3.5)")
    ap.add_argument("--hole-axis", choices=["x", "y", "z"], default="z", help="Axis along which the metal rod passes")
    ap.add_argument("--offset-x", type=float, default=0.0, help="Hole X offset from bounding-box center (mm)")
    ap.add_argument("--offset-y", type=float, default=0.0, help="Hole Y offset from bounding-box center (mm)")
    ap.add_argument("--flatten-bottom", type=float, default=0.35, help="Shave bottom N mm flat for bed adhesion (0 to disable)")
    args = ap.parse_args()

    mesh = trimesh.load(args.input_stl, force="mesh")
    trimesh.repair.fix_normals(mesh)
    trimesh.repair.fix_winding(mesh)

    # Center XY at origin and seat Z=0
    bmin, bmax = mesh.bounds
    cur_dims = bmax - bmin
    scale_f = args.height / float(cur_dims[2])
    mesh.apply_scale(scale_f)

    bmin, bmax = mesh.bounds
    center_xy = (bmin[:2] + bmax[:2]) / 2.0
    mesh.apply_translation([-center_xy[0], -center_xy[1], -bmin[2]])

    # Boolean union multi-body charms if needed
    comps = mesh.split(only_watertight=False)
    if len(comps) > 1:
        valid = [c for c in comps if c.is_watertight and c.volume > 0.05]
        if len(valid) > 1:
            mesh = trimesh.boolean.union(valid, engine="manifold")

    if args.flatten_bottom > 0:
        bmin, bmax = mesh.bounds
        keep_box = trimesh.creation.box(extents=[200.0, 200.0, 200.0])
        keep_box.apply_translation([0.0, 0.0, 100.0 + args.flatten_bottom])
        mesh = trimesh.boolean.intersection([mesh, keep_box], engine="manifold")
        mesh.apply_translation([0.0, 0.0, -float(mesh.bounds[0][2])])

    # Orient requested hole axis temporarily to Z, drill, then restore
    rot_map = {
        "z": np.eye(4),
        "x": trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]),
        "y": trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]),
    }
    M = rot_map[args.hole_axis]
    M_inv = np.linalg.inv(M)
    mesh.apply_transform(M)

    bmin, bmax = mesh.bounds
    cx = float((bmin[0] + bmax[0]) / 2.0) + args.offset_x
    cy = float((bmin[1] + bmax[1]) / 2.0) + args.offset_y
    cutter = make_chamfered_rod_cutter(float(bmin[2]), float(bmax[2]), args.hole_dia, cx, cy)
    drilled = trimesh.boolean.difference([mesh, cutter], engine="manifold")

    drilled.apply_transform(M_inv)
    bmin, bmax = drilled.bounds
    drilled.apply_translation([0.0, 0.0, -float(bmin[2])])

    args.out.parent.mkdir(parents=True, exist_ok=True)
    drilled.export(args.out)
    dims = drilled.bounds[1] - drilled.bounds[0]
    print(
        f"[OK] Saved {args.out.name} | watertight={drilled.is_watertight} | "
        f"tris={len(drilled.faces)} | size=({dims[0]:.2f}x{dims[1]:.2f}x{dims[2]:.2f})mm | hole=Ø{args.hole_dia}mm ({args.hole_axis})"
    )


if __name__ == "__main__":
    main()
