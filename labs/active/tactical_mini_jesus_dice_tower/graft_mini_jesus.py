#!/usr/bin/env python3
"""
Graft the exact Keyed Octagonal Topper Plug + Ø6x3mm Magnet Socket onto the
RTX 3090 Hunyuan3D Tactical Mini Jesus sculpt and verify zero clash against
the Tower Core, Olive Battlement Crown, and Neon Halo Diffuser Ring!
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

import cosplaydad  # noqa: F401
from cosplaydad.config import find_drive_root

# Shared constants synced with build_tower.py
CLEAR_XY = 0.20
MAG_D = 6.35
MAG_H = 3.25
TOPPER_CY = 18.0
TOPPER_OCT_R = 12.2
TOPPER_DEPTH = 9.5
CORE_H = 152.0


def stl_to_manifold(path: Path) -> mf.Manifold:
    tm = trimesh.load(str(path), force="mesh")
    if isinstance(tm, trimesh.Scene):
        tm = trimesh.util.concatenate(list(tm.geometry.values()))
    tm.merge_vertices(merge_tex=True, merge_norm=True)
    m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.ascontiguousarray(tm.vertices, dtype=np.float32),
            tri_verts=np.ascontiguousarray(tm.faces, dtype=np.uint32),
        )
    )
    if m.status() != mf.Error.NoError or m.is_empty():
        raise RuntimeError(f"Failed loading watertight manifold from {path}: {m.status()}")
    return m


def oct_prism_z(cx: float, cy: float, z0: float, z1: float, r: float) -> mf.Manifold:
    pts = [(cx + r * math.cos(math.radians(22.5 + 45.0 * k)), cy + r * math.sin(math.radians(22.5 + 45.0 * k))) for k in range(8)]
    return mf.Manifold.extrude(mf.CrossSection([pts]), z1 - z0).translate([0.0, 0.0, z0])


def graft_mini_jesus(raw_stl: Path, stls_dir: Path, target_fig_h: float = 65.0) -> dict:
    raw = stl_to_manifold(raw_stl)
    bb = raw.bounding_box()
    w_raw = bb[3] - bb[0]
    d_raw = bb[4] - bb[1]
    h_raw = bb[5] - bb[2]
    print(f"[Graft] Raw Mini Jesus dims: {w_raw:.2f} x {d_raw:.2f} x {h_raw:.2f} mm")

    # Scale cleanly to target_fig_h (ensuring outstretched hands fit cleanly inside 74mm turret inner opening!)
    scale = target_fig_h / max(1e-5, h_raw)
    if w_raw * scale > 66.0:
        scale = 66.0 / w_raw
        print(f"[Graft] Clamped scale to fit 66mm max arm span -> height={h_raw * scale:.1f}mm")

    # Rotate 180 deg around Z so Tactical Mini Jesus faces -Y FRONT (welcoming dice into the chute!)
    fig = raw.rotate([0.0, 0.0, 180.0]).scale([scale, scale, scale])
    bb2 = fig.bounding_box()
    # Trim off the oversized raw Hunyuan3D pancake disc cleanly right below his sandals (4.9mm raw -> 4.9*scale)!
    trim_z = 4.9 * scale
    fig = fig.translate([-0.5 * (bb2[0] + bb2[3]), -0.5 * (bb2[1] + bb2[4]), -bb2[2] - trim_z])
    fig = fig - mf.Manifold.cube([200.0, 200.0, 40.0], True).translate([0.0, 0.0, -20.0])

    # Build Keyed Octagonal Plug + seamless 45-deg self-supporting flared plinth (ZERO overhang shelf!)
    peg_r = TOPPER_OCT_R - CLEAR_XY  # 12.0mm
    peg_h = TOPPER_DEPTH - 0.3       # 9.2mm
    collar_r = 16.0                  # Ø32mm tactical plinth cleanly supporting his Ø27mm sandals
    flare_h = collar_r - peg_r       # 4.0mm -> exact 45-deg self-supporting cone!
    z_seat = peg_h + 0.15 + flare_h

    peg = oct_prism_z(0.0, 0.0, 0.0, peg_h + 0.4, peg_r)
    flare = mf.Manifold.cylinder(flare_h + 0.2, peg_r * 0.94, collar_r, 48, False).translate([0.0, 0.0, peg_h + 0.15])
    plinth = mf.Manifold.cylinder(2.0, collar_r, collar_r, 48, False).translate([0.0, 0.0, z_seat])
    # Embed sandal soles 0.5mm into top of plinth so fusion is 100% solid watertight!
    fig_up = fig.translate([0.0, 0.0, z_seat + 1.5])

    topper = fig_up + peg + flare + plinth
    # Subtract central Ø6.35x3.25mm magnet pocket from bottom of octagonal peg!
    mag_hole = mf.Manifold.cylinder(MAG_H + 0.5, MAG_D / 2, MAG_D / 2, 48, False).translate([0.0, 0.0, -0.5])
    topper = topper - mag_hole

    # Keep largest watertight component (prunes any micro-specks from neural mesh if present)
    comps = topper.decompose()
    if len(comps) > 1:
        topper = max(comps, key=lambda c: c.volume())

    # Drop exact min_z == 0.000
    bb_f = topper.bounding_box()
    topper = topper.translate([0.0, 0.0, -bb_f[2]])

    out_stl = stls_dir / "21_Tactical_Mini_Jesus_Topper.stl"
    m = topper.to_mesh()
    tm = trimesh.Trimesh(vertices=m.vert_properties[:, :3], faces=m.tri_verts, process=False)
    tm.export(str(out_stl))

    # Also export assembled world-space copy for Blender Cycles multi-color hero assembly render!
    topper_asm = topper.translate([0.0, TOPPER_CY, CORE_H - TOPPER_DEPTH + 0.3])
    asm_dir = stls_dir.parent / "_assembly_preview_stls"
    asm_dir.mkdir(parents=True, exist_ok=True)
    ma = topper_asm.to_mesh()
    trimesh.Trimesh(vertices=ma.vert_properties[:, :3], faces=ma.tri_verts, process=False).export(
        str(asm_dir / "asm_mini_jesus.stl")
    )

    # Clash audit against Black Core + Olive Crown + Neon Halo!
    clashes = {}
    for name, fname in [
        ("MiniJesus vs Core+Sled", "asm_black.stl"),
        ("MiniJesus vs Olive Crown", "asm_olive.stl"),
        ("MiniJesus vs Glow Halo", "asm_glow.stl"),
    ]:
        p = asm_dir / fname
        if p.is_file():
            other = stl_to_manifold(p)
            inter = topper_asm ^ other
            vol = 0.0 if inter.is_empty() else float(inter.volume())
            clashes[name] = round(vol, 4)
            print(f"  [ClashCheck] {name:28s}: {vol:8.4f} mm3")

    bb_out = topper.bounding_box()
    info = {
        "file": out_stl.name,
        "dims_mm": [round(bb_out[3] - bb_out[0], 2), round(bb_out[4] - bb_out[1], 2), round(bb_out[5] - bb_out[2], 2)],
        "min_z": round(float(bb_out[2]), 4),
        "volume_cm3": round(float(topper.volume()) / 1000.0, 2),
        "tris": int(len(tm.faces)),
        "islands": int(len(topper.decompose())),
        "watertight": bool(tm.is_watertight),
        "clashes_mm3": clashes,
    }
    print(json.dumps(info, indent=2))
    return info


def main() -> int:
    drive_model = find_drive_root() / "04_MakerWorld_Models" / "MW_264_Tactical_Mini_Jesus_ESP32_Dice_Tower"
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(drive_model / "_raw_mini_jesus.stl"))
    ap.add_argument("--stls", default=str(drive_model / "05_Final_STL_Under500k"))
    ap.add_argument("--height", type=float, default=68.0)
    args = ap.parse_args()
    graft_mini_jesus(Path(args.raw), Path(args.stls), target_fig_h=args.height)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
