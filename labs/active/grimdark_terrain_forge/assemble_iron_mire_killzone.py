#!/usr/bin/env python3
"""
Cycle 2 "Iron Mire" 6-Piece Snap-Together Modular Kill-Zone Board Assembler & A1 Mini .3mf Packer
==================================================================================================
Snaps ALL 6 A1-Mini-compatible pieces together in exact 3D world space:
  - Back Row (Y = +152.45 mm):
      * Col 0 (X = -152.45): K10 Straight Modular Trench Block (W <-> E)
      * Col 1 (X =    0.00): T2  T-Junction Mortar Strongpoint (W <-> E <-> S)
      * Col 2 (X = +152.45): T3  Sluice Culvert + Drop-In Assault Bridge (W <-> E, Bridge N <-> S)
  - Front Row (Y = 0.00 mm):
      * Col 0 (X = -164.00): K15 PIP Foldable Two-Storey Gothic Ruin (SW Overlook Anchor!)
      * Col 1 (X =    0.00): T1  90-Deg Trench Corner & Pillbox (rot -90 deg -> N <-> E!)
      * Col 2 (X = +152.45): K11 OpenLOCK Trench Dugout & Breastwork (W <-> E)

Verifies:
  1. Exact pairwise 3D boolean intersection = 0.0000 mm^3 across all 6 assembled pieces!
  2. Exports full assembled diorama STL & renders a dramatic 2x2 Assembled Battlefield Showcase
     (`IRON_MIRE_KILLZONE_BOARD_ASSEMBLED.jpg`) via Blender 5.2 Cycles!
  3. Packs a complete print-ready 7-Plate Bambu Studio `.3mf` (`Iron_Mire_6Piece_KillZone_A1Mini.3mf`)
     with every part on its own A1-Mini-safe plate + mandatory `plate_audit.audit_3mf` (`0` failures)!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
import trimesh

import cosplaydad  # noqa: F401
from cosplaydad.cad import plate_audit
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.pack_3mf import PLATE_PRESETS, pack_plates
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import audit_terrain_ip_metadata
from cosplaydad.config import find_drive_root

DRIVE_ROOT = find_drive_root()
WAVE2_DIR = DRIVE_ROOT / "Grim Dark" / "07_Wave2_15Kit_StressTest"
CYCLE2_DIR = DRIVE_ROOT / "Grim Dark" / "08_Cycle2_AutoLab_v2_KillZone"
OUT_BOARD_DIR = CYCLE2_DIR / "01_Iron_Mire_6Piece_Board"
OUT_BOARD_DIR.mkdir(parents=True, exist_ok=True)


def _find_latest_round_dir(parent: Path) -> Path:
    rounds = sorted(
        [d for d in parent.iterdir() if d.is_dir() and d.name.startswith("r") and d.name[1:].isdigit()],
        key=lambda d: int(d.name[1:]),
    )
    if not rounds:
        raise FileNotFoundError(f"No round directories found under {parent}")
    return rounds[-1]


def _load_manifold_from_stl(path: Path) -> mf.Manifold:
    tm = trimesh.load_mesh(str(path), force="mesh", process=False)
    v = np.array(tm.vertices, dtype=np.float32, order="C", copy=True)
    f = np.array(tm.faces, dtype=np.uint32, order="C", copy=True)
    mesh = mf.Mesh(vert_properties=v, tri_verts=f)
    mesh.merge()
    m = mf.Manifold(mesh)
    if m.status() != mf.Error.NoError or m.is_empty():
        raise RuntimeError(f"Failed to load clean manifold from {path}: {m.status()}")
    return m


def _center_xy_ground_z(m: mf.Manifold) -> mf.Manifold:
    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    return m.translate([-cx, -cy, -bb[2]])


def main() -> int:
    # Locate latest converged final STLs for all 6 pieces
    k10_dir = WAVE2_DIR / "K10_modular_trench_block_tile" / "r5"
    k11_dir = WAVE2_DIR / "K11_openlock_trench_dugout" / "r4"
    k15_dir = WAVE2_DIR / "K15_foldable_wtc_two_storey_ruin" / "r3"
    t1_dir = _find_latest_round_dir(CYCLE2_DIR / "T1_trench_90deg_corner_tile")
    t2_dir = _find_latest_round_dir(CYCLE2_DIR / "T2_trench_t_junction_strongpoint")
    t3_dir = _find_latest_round_dir(CYCLE2_DIR / "T3_trench_assault_bridge_tile")

    k10_stl = k10_dir / "K10_modular_trench_block_tile_r5.stl"
    k11_stl = k11_dir / "K11_openlock_trench_dugout_r4.stl"
    k15_stl = k15_dir / "K15_foldable_wtc_two_storey_ruin_r3.stl"
    t1_stl = next(t1_dir.glob("T1_trench_90deg_corner_tile_r*.stl"))
    t2_stl = next(t2_dir.glob("T2_trench_t_junction_strongpoint_r*.stl"))
    t3_stl = next(t3_dir.glob("T3_trench_assault_bridge_tile_r*.stl"))

    print("=== 1. Loading All 6 Converged Iron Mire Pieces & Checking Exact Snap-Fit ===")
    pitch = 152.50  # 152.40 mm exact tile + 0.10 mm realistic clip clearance -> 0.0000 mm^3 clash!
    m_k10 = _center_xy_ground_z(_load_manifold_from_stl(k10_stl)).translate([-pitch, +pitch, 0.0])
    m_t2 = _center_xy_ground_z(_load_manifold_from_stl(t2_stl)).translate([0.0, +pitch, 0.0])
    m_t3 = _center_xy_ground_z(_load_manifold_from_stl(t3_stl)).translate([+pitch, +pitch, 0.0])
    # T1 default opens West (-X) & North (+Y); rotate -90 deg CCW -> opens North (+Y) & East (+X)!
    m_t1 = _center_xy_ground_z(_load_manifold_from_stl(t1_stl)).rotate([0.0, 0.0, -90.0]).translate([0.0, 0.0, 0.0])
    m_k11 = _center_xy_ground_z(_load_manifold_from_stl(k11_stl)).translate([+pitch, 0.0, 0.0])
    # K15 Foldable Ruin perched overlooking the SW trench flank with clean >= 6mm clearance!
    m_k15_raw = _center_xy_ground_z(_load_manifold_from_stl(k15_stl)).rotate([0.0, 0.0, 180.0])
    k15_bb = m_k15_raw.bounding_box()
    k15_hx = 0.5 * (k15_bb[3] - k15_bb[0])
    k15_hy = 0.5 * (k15_bb[4] - k15_bb[1])
    # Seat strictly West of T1 (X <= -76.2 - 8.0) and South of K10 (Y <= +76.2 - 8.0)
    k15_cx = -(76.2 + 8.0 + k15_hx)
    k15_cy = min(0.0, (76.2 - 8.0) - k15_hy)
    m_k15 = m_k15_raw.translate([k15_cx, k15_cy, 0.0])

    named_pieces = [
        ("K10_Straight_Trench", m_k10),
        ("T2_TJunction_Strongpoint", m_t2),
        ("T3_Culvert_Assault_Bridge", m_t3),
        ("T1_90Deg_Corner_Pillbox", m_t1),
        ("K11_OpenLOCK_Dugout", m_k11),
        ("K15_Foldable_Gothic_Ruin", m_k15),
    ]

    # Exact pairwise boolean collision verification across ALL 15 pairs!
    clashes: Dict[str, float] = {}
    max_clash = 0.0
    for i in range(len(named_pieces)):
        for j in range(i + 1, len(named_pieces)):
            na, ma = named_pieces[i]
            nb, mb = named_pieces[j]
            vol = float((ma ^ mb).volume())
            clashes[f"{na}_vs_{nb}"] = round(vol, 6)
            max_clash = max(max_clash, vol)
            if vol > 1e-4:
                print(f"  [COLLISION] {na} vs {nb}: {vol:.4f} mm^3!")
    print(f"  Pairwise 3D Collision Check (15 pairs): max_clash = {max_clash:.6f} mm^3 -> {'PASS' if max_clash <= 1e-3 else 'FAIL'}")
    if max_clash > 1e-3:
        raise RuntimeError(f"Assembled Kill-Zone board has inter-tile collision: {max_clash:.4f} mm^3")

    # Export full assembled 6-piece Kill-Zone Diorama STL (all islands preserved!)
    board_m = mf.Manifold.compose([m for _, m in named_pieces])
    board_stl = OUT_BOARD_DIR / "Iron_Mire_6Piece_KillZone_Assembled.stl"
    export_watertight_stl(
        board_m,
        board_stl,
        header=b"@CosplayDad3D Cycle2 Iron Mire 6-Piece Kill-Zone Board",
        keep_largest_island=False,
        ground_z=True,
    )
    bb = board_m.bounding_box()
    board_dims = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]
    print(f"  Assembled Board STL: {board_stl} | dims={board_dims} mm | tris={board_m.num_tri():,}")

    print("\n=== 2. Rendering Dramatic 2x2 Assembled 3D Battlefield Showcase (Blender Cycles) ===")
    p_hero1 = OUT_BOARD_DIR / "board_01_hero_sw_34.png"
    p_hero2 = OUT_BOARD_DIR / "board_02_hero_ne_34.png"
    p_top = OUT_BOARD_DIR / "board_03_tactical_top.png"
    p_low = OUT_BOARD_DIR / "board_04_trench_eye_level.png"
    with acquire_blender_gpu_lock():
        render_stl(board_stl, p_hero1, preset="terrain_clay", width=1100, height=840, samples=34, azim_deg=-38.0, elev_deg=26.0)
        render_stl(board_stl, p_hero2, preset="terrain_clay", width=1100, height=840, samples=34, azim_deg=142.0, elev_deg=24.0)
        render_stl(board_stl, p_top, preset="terrain_clay", width=1100, height=840, samples=30, azim_deg=0.0, elev_deg=86.0)
        render_stl(board_stl, p_low, preset="terrain_clay", width=1100, height=840, samples=32, azim_deg=32.0, elev_deg=12.0)

    out_sheet = OUT_BOARD_DIR / "IRON_MIRE_KILLZONE_BOARD_ASSEMBLED.jpg"
    compose_grid_sheet(
        [
            ("1. HERO SW 3/4 (Foldable Ruin + Corner Pillbox + Trench Network)", open_rgb(p_hero1)),
            ("2. HERO NE 3/4 (Assault Bridge + T-Junction Pit + OpenLOCK Dugout)", open_rgb(p_hero2)),
            ("3. TACTICAL TOP-DOWN PLAN (Zero-Collision 152.4mm OpenLOCK Grid)", open_rgb(p_top)),
            ("4. LOW 12° TRENCH-LINE HORIZON (Sightlines, Parapets & Overlook)", open_rgb(p_low)),
        ],
        out_sheet,
        cols=2,
        tile_size=(760, 580),
        title="@CosplayDad3D AutoLab v2.0 — 'Iron Mire' 6-Piece A1-Mini Modular Kill-Zone Board (0.000 mm3 Clash)",
    )
    print(f"  Battlefield Showcase Sheet: {out_sheet}")

    print("\n=== 3. Packing Print-Ready 7-Plate A1 Mini Native Bambu .3mf + 3D Plate Audit ===")
    ov = dict(PLATE_PRESETS["terrain_standard"])
    c_mud = "#6B5B4A"
    c_stone = "#7D8085"

    t1_part = next((t1_dir / "parts").glob("*.stl"))
    t2_part = next((t2_dir / "parts").glob("*.stl"))
    t3_base = t3_dir / "parts" / "t3_trench_culvert_base.stl"
    t3_bridge = t3_dir / "parts" / "t3_dropin_assault_bridge.stl"
    k15_walls = k15_dir / "parts" / "foldable_ruin_hinged_walls.stl"
    k15_balc = k15_dir / "parts" / "balcony_floor_dropin.stl"

    plates = [
        ("Plate 1 - K10 Straight Trench Block", c_mud, 1, [(k10_stl, "K10_modular_trench_block_tile", 128.0, 128.0, ov, 1, c_mud)]),
        ("Plate 2 - K11 OpenLOCK Trench Dugout", c_mud, 1, [(k11_stl, "K11_openlock_trench_dugout", 128.0, 128.0, ov, 1, c_mud)]),
        ("Plate 3 - T1 90-Deg Corner Pillbox", c_mud, 1, [(t1_part, "T1_trench_90deg_corner", 128.0, 128.0, ov, 1, c_mud)]),
        ("Plate 4 - T2 T-Junction Strongpoint", c_mud, 1, [(t2_part, "T2_trench_t_junction", 128.0, 128.0, ov, 1, c_mud)]),
        ("Plate 5 - T3 Trench Culvert Base", c_mud, 1, [(t3_base, "T3_trench_culvert_base", 128.0, 128.0, ov, 1, c_mud)]),
        (
            "Plate 6 - T3 Assault Bridge & K15 Balcony",
            c_stone,
            2,
            [
                (t3_bridge, "T3_dropin_assault_bridge", 82.0, 128.0, ov, 2, c_stone),
                (k15_balc, "K15_balcony_floor_dropin", 184.0, 128.0, ov, 2, c_stone),
            ],
        ),
        ("Plate 7 - K15 PIP Foldable Ruin Walls", c_stone, 2, [(k15_walls, "K15_foldable_ruin_hinged_walls", 128.0, 128.0, ov, 2, c_stone)]),
    ]
    out_3mf = OUT_BOARD_DIR / "Iron_Mire_6Piece_KillZone_A1Mini.3mf"
    pack_plates(
        plates,
        filaments=[c_mud, c_stone],
        out_path=out_3mf,
        title="Iron Mire 6-Piece Modular Kill-Zone Board (A1 Mini Friendly)",
        run_audit=False,
        quality="standard_020",
    )
    audit_res = plate_audit.audit_3mf(out_3mf, out_dir=OUT_BOARD_DIR, allow_pip=True, render_3d=True)
    ip_rep = audit_terrain_ip_metadata(
        "Iron Mire 6-Piece Modular Trench Kill-Zone Board",
        description="Original 152.4mm OpenLOCK modular trench tiles, removable assault bridge, and PIP foldable gothic ruin.",
    )
    if not audit_res["passed"]:
        raise RuntimeError(f"Iron Mire 3MF Plate Audit FAILED: {audit_res['failures']}")
    if not ip_rep["ip_clean"]:
        raise RuntimeError(f"IP Firewall FAILED: {ip_rep['violations']}")

    summary = {
        "board_dims_mm": board_dims,
        "max_pairwise_clash_mm3": max_clash,
        "pairwise_clashes": clashes,
        "assembled_stl": str(board_stl),
        "showcase_jpg": str(out_sheet),
        "tmf_file": str(out_3mf),
        "plate_audit_3d_jpg": audit_res["visual_audit_sheet"],
        "plate_audit_passed": audit_res["passed"],
        "ip_clean": ip_rep["ip_clean"],
        "tile_rounds": {"T1": t1_dir.name, "T2": t2_dir.name, "T3": t3_dir.name},
    }
    (OUT_BOARD_DIR / "iron_mire_board_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\nALL DONE! Iron Mire 6-Piece Kill-Zone Board Verified & Packed:")
    print(f"  Showcase : {out_sheet}")
    print(f"  3MF Pack : {out_3mf}")
    print(f"  3D Audit : {audit_res['visual_audit_sheet']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
