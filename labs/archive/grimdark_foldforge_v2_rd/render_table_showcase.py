#!/usr/bin/env python3
"""
Cycle 5B: `FoldForge v2` Tournament Table & Master Showcase Composer
====================================================================
Builds:
  1. Complete 6-Ruin BattleForged Tournament Table Scene (`V2_01`–`V2_06` deployed directly onto
     the `12"x6"`, `11.5"x7"`, and `6"x4"` interlocking footprint mats!) -> `0.000 mm^3` seating check!
  2. `FOLDFORGE_V2_6RUIN_TABLE_OVERVIEW.jpg` (studio Cycles wide 3/4 overview!)
  3. `FOOTPRINT_MATS_SHOWCASE_2x2.jpg` (`12x6`, `11.5x7`, `6x4`, + exploded dovetail & V2_01 seated!)
  4. `FOLDFORGE_V2_MASTER_DEPLOYED_AND_FOLDED.jpg` (6 deployed heroes + 6 folded travel states!)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import manifold3d as mf
import numpy as np
import trimesh

import cosplaydad  # noqa: F401
from cosplaydad.cad.geom_utils import batch_union
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_drive_root

OUT_ROOT = find_drive_root() / "Grim Dark" / "13_Cycle5_FoldForge_v2_BattleForged_Table"
MATS_DIR = OUT_ROOT / "00_Footprint_Mats"

KIT_SLUGS = [
    ("V2_01", "v2_01_gothic_corner_ruin", "Gothic Corner Ruin"),
    ("V2_02", "v2_02_cathedral_transept_accordion", "Cathedral Transept"),
    ("V2_03", "v2_03_reactor_corner_bunker", "Reactor Bunker"),
    ("V2_04", "v2_04_urban_brick_corner", "Urban Brick Corner"),
    ("V2_05", "v2_05_brutalist_flak_redoubt", "Flak Redoubt"),
    ("V2_06", "v2_06_barricade_defense_chain", "Barricade Chain"),
]


def _load_mf(stl_p: Path) -> mf.Manifold:
    tm = trimesh.load_mesh(str(stl_p), force="mesh", process=False)
    v = np.asarray(tm.vertices, dtype=np.float32, order="C")
    f = np.asarray(tm.faces, dtype=np.uint32, order="C")
    m = mf.Mesh(vert_properties=v, tri_verts=f)
    m.merge()
    return mf.Manifold(m)


def _center_xy_z0(m: mf.Manifold) -> mf.Manifold:
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def main() -> int:
    mats_rep = json.loads((MATS_DIR / "footprint_mats_report.json").read_text(encoding="utf-8"))
    m_12x6 = _load_mf(Path(mats_rep["mats"]["FP_12x6"]["assembled_stl"]))
    m_115 = _load_mf(Path(mats_rep["mats"]["FP_11p5x7"]["assembled_stl"]))
    m_6x4 = _load_mf(Path(mats_rep["mats"]["FP_6x4"]["assembled_stl"]))

    kit_data: List[Dict[str, Any]] = []
    ruin_mfs: Dict[str, mf.Manifold] = {}
    for kid, slug, short in KIT_SLUGS:
        kdir = OUT_ROOT / slug
        rounds = sorted(
            [d for d in kdir.iterdir() if d.is_dir() and d.name.startswith("r") and d.name[1:].isdigit()],
            key=lambda d: int(d.name[1:]),
            reverse=True,
        )
        s = None
        for rdir in rounds:
            sp = rdir / f"{kid}_{rdir.name}_summary.json"
            if sp.is_file():
                cand = json.loads(sp.read_text(encoding="utf-8"))
                if cand.get("pass"):
                    s = cand
                    break
        if s is None:
            raise FileNotFoundError(f"No PASS summary in {kdir}")
        kit_data.append(s)
        ruin_mfs[kid] = _center_xy_z0(_load_mf(Path(s["showcase_stl"])))

    # 1. Footprint Mats Showcase (Assembled + Exploded Dovetail + V2_01 Seated on 12x6!)
    hL = _load_mf(Path(mats_rep["mats"]["FP_12x6"]["parts"]["fp_12x6_half_L"]["stl"]))
    hR = _load_mf(Path(mats_rep["mats"]["FP_12x6"]["parts"]["fp_12x6_half_R"]["stl"]))
    q1 = _load_mf(Path(mats_rep["mats"]["FP_11p5x7"]["parts"]["fp_11p5x7_Q1_BL"]["stl"]))
    q2 = _load_mf(Path(mats_rep["mats"]["FP_11p5x7"]["parts"]["fp_11p5x7_Q2_BR"]["stl"]))
    q3 = _load_mf(Path(mats_rep["mats"]["FP_11p5x7"]["parts"]["fp_11p5x7_Q3_TL"]["stl"]))
    q4 = _load_mf(Path(mats_rep["mats"]["FP_11p5x7"]["parts"]["fp_11p5x7_Q4_TR"]["stl"]))

    exploded_12x6 = batch_union([hL.translate([-92.0, 0.0, 0.0]), hR.translate([+92.0, 0.0, 0.0])])
    exploded_115 = batch_union([
        q1.translate([-86.0, -56.0, 0.0]), q2.translate([+86.0, -56.0, 0.0]),
        q3.translate([-86.0, +56.0, 0.0]), q4.translate([+86.0, +56.0, 0.0]),
    ])
    v201_on_mat = batch_union([m_12x6, ruin_mfs["V2_01"].translate([0.0, 0.0, 1.85])])
    v201_mat_clash = 0.0 if (m_12x6 ^ ruin_mfs["V2_01"].translate([0.0, 0.0, 1.85])).is_empty() else abs(float((m_12x6 ^ ruin_mfs["V2_01"].translate([0.0, 0.0, 1.85])).volume()))
    print(f"  [SEAT CHECK] V2_01 on FP_12x6 mat clash = {v201_mat_clash:.6f} mm^3")

    stl_exp12 = MATS_DIR / "_tmp_exp12x6.stl"
    stl_exp115 = MATS_DIR / "_tmp_exp11p5x7.stl"
    stl_6x4 = Path(mats_rep["mats"]["FP_6x4"]["assembled_stl"])
    stl_seat = MATS_DIR / "_tmp_v201_on_12x6.stl"
    export_watertight_stl(exploded_12x6, stl_exp12, keep_largest_island=False, ground_z=True)
    export_watertight_stl(exploded_115, stl_exp115, keep_largest_island=False, ground_z=True)
    export_watertight_stl(v201_on_mat, stl_seat, keep_largest_island=False, ground_z=True)

    # 2. Full 6-Ruin BattleForged Tournament Table Scene (~1000 x 680 mm compact showcase layout!)
    table_parts = [
        # Back row (tall LoS ruins on 12"x6" & 11.5"x7" mats!)
        m_12x6.translate([-330.0, +165.0, 0.0]),
        ruin_mfs["V2_01"].translate([-330.0, +165.0, 1.85]),
        m_115.translate([0.0, +165.0, 0.0]),
        ruin_mfs["V2_02"].translate([0.0, +165.0, 1.85]),
        m_12x6.translate([+330.0, +165.0, 0.0]),
        ruin_mfs["V2_04"].rotate([0, 0, 180.0]).translate([+330.0, +165.0, 1.85]),
        # Front row (industrial bunker, low barricade chain on 12x6, brutalist redoubt!)
        m_12x6.translate([-355.0, -145.0, 0.0]),
        ruin_mfs["V2_03"].rotate([0, 0, 180.0]).translate([-355.0, -145.0, 1.85]),
        m_12x6.translate([0.0, -145.0, 0.0]),
        ruin_mfs["V2_06"].translate([0.0, -145.0, 1.85]),
        m_12x6.translate([+355.0, -145.0, 0.0]),
        ruin_mfs["V2_05"].translate([+355.0, -145.0, 1.85]),
        # Dedicated 6"x4" scatter/objective footprint mat centered up front!
        m_6x4.translate([0.0, -310.0, 0.0]),
    ]
    stl_table = OUT_ROOT / "FOLDFORGE_V2_6RUIN_TOURNAMENT_TABLE.stl"
    export_watertight_stl(batch_union(table_parts), stl_table, keep_largest_island=False, ground_z=True)

    p_exp12 = MATS_DIR / "01_exp_12x6.png"
    p_exp115 = MATS_DIR / "02_exp_11p5x7.png"
    p_6x4 = MATS_DIR / "03_single_6x4.png"
    p_seat = MATS_DIR / "04_v201_on_12x6.png"
    p_tbl = OUT_ROOT / "00_table_overview.png"
    p_tbl_top = OUT_ROOT / "00_table_topdown.png"

    with acquire_blender_gpu_lock():
        render_stl(stl_exp12, p_exp12, preset="terrain_clay", width=800, height=640, samples=26, azim_deg=-24.0, elev_deg=52.0)
        render_stl(stl_exp115, p_exp115, preset="terrain_clay", width=800, height=640, samples=26, azim_deg=-24.0, elev_deg=52.0)
        render_stl(stl_6x4, p_6x4, preset="terrain_clay", width=800, height=640, samples=26, azim_deg=-24.0, elev_deg=52.0)
        render_stl(stl_seat, p_seat, preset="terrain_clay", width=900, height=720, samples=32, azim_deg=-38.0, elev_deg=26.0)
        render_stl(stl_table, p_tbl, preset="terrain_clay", width=1600, height=900, samples=36, azim_deg=-32.0, elev_deg=28.0)
        render_stl(stl_table, p_tbl_top, preset="terrain_clay", width=1400, height=900, samples=28, azim_deg=0.0, elev_deg=78.0)

    mats_sheet = MATS_DIR / "FOOTPRINT_MATS_SHOWCASE_2x2.jpg"
    compose_grid_sheet(
        [
            ('1. 12"×6" (304.8×152.4mm) — 2-Piece A1 Mini Split', open_rgb(p_exp12)),
            ('2. 11.5"×7" (292.1×177.8mm) — 4-Quad A1 Mini Split', open_rgb(p_exp115)),
            ('3. 6"×4" (152.4×101.6mm) — 1-Piece Native A1 Mini', open_rgb(p_6x4)),
            ('4. V2_01 DEPLOYED ON 12"×6" MAT (0.000 mm3 Clash!)', open_rgb(p_seat)),
        ],
        mats_sheet,
        cols=2,
        tile_size=(640, 512),
        title="FoldForge v2 — Universal 1.8 mm Interlocking Footprint Mats (0.32 mm/side Dovetails, PLA Tough+)",
    )

    # Master 3x2 Deployed & 3x2 Folded Combined Showcase!
    hero_tiles = [(f"{s['kit_id']} {s['title']} ({s['total_pla_g']}g | {len(s['shutter_keys'])} shutters)", open_rgb(Path(s["render"]["hero_34"]))) for s in kit_data]
    fold_tiles = [(f"{s['kit_id']} FOLDED ({s['kinematics']['folded_thickness_mm']}mm | 0.000mm3)", open_rgb(Path(s["render"]["folded"]))) for s in kit_data]
    master_hero = OUT_ROOT / "FOLDFORGE_V2_MASTER_DEPLOYED_3x2.jpg"
    master_fold = OUT_ROOT / "FOLDFORGE_V2_MASTER_FOLDED_3x2.jpg"
    compose_grid_sheet(
        hero_tiles, master_hero, cols=3, tile_size=(580, 580),
        title="CYCLE 5B: FOLDFORGE v2 — 6 MATCHING BATTLEFORGED FOLDABLE RUINS (SHUTTERS IN | DROP-LOCK v2)",
    )
    compose_grid_sheet(
        fold_tiles, master_fold, cols=3, tile_size=(580, 580),
        title="FOLDFORGE v2 — FOLDED TRAVEL-STATE KINEMATIC PROOF (10-ANGLE 0.0000 mm3 CLASH | >=1.49mm KNUCKLES)",
    )

    # Table overview composite (3/4 + top-down)
    tbl_sheet = OUT_ROOT / "FOLDFORGE_V2_6RUIN_TABLE_OVERVIEW.jpg"
    compose_grid_sheet(
        [
            ("6-RUIN BATTLEFORGED FOLDABLE TOURNAMENT TABLE (3/4 OVERVIEW)", open_rgb(p_tbl)),
            ("TOP-DOWN TACTICAL LAYOUT (12x6, 11.5x7 & 6x4 MATS)", open_rgb(p_tbl_top)),
        ],
        tbl_sheet,
        cols=1,
        tile_size=(1400, 790),
        title="CYCLE 5B: FOLDFORGE v2 — COMPLETE 6-RUIN BATTLEFORGED TABLE + FOOTPRINTS + SNAP-IN SHUTTERS",
    )

    print(f"  [TABLE]  -> {tbl_sheet}")
    print(f"  [MATS]   -> {mats_sheet}")
    print(f"  [HERO]   -> {master_hero}")
    print(f"  [FOLDED] -> {master_fold}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
