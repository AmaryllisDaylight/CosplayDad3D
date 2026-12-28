#!/usr/bin/env python3
"""
Master Gothic Wall Lab — Standalone QA & Dual-View Runner (`run_master_wall.py`)
================================================================================
Builds `master_gothic_front_wall.py`, runs ALL strict FDM printability gates
(`0` wide bridges > 16 mm, `ov52 <= 2.5%`, `0/0/0/1` watertight, `Z0 >= 25 mm^2`),
and renders BOTH full-res Flat-Shaded Bambu Slicer sheets:
  - `W##_01_OVERALL.jpg` (3/4 Hero + Front Ortho Overhang Heatmap)
  - `W##_02_ZOOMED_MACRO.jpg` (4x Extreme Zoomed-In Macro Quad across all 4 masonry zones!)
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
V3_HQ = HERE.parent / "grimdark_foldforge_v3_hq"
for d in (HERE, V3_HQ):
    if str(d) not in sys.path:
        sys.path.insert(0, str(d))

import cosplaydad  # noqa: F401
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl
from cosplaydad.config import find_drive_root

from hq_masonry_and_damage import audit_wide_bridges_mm
from render_wall_dual import render_wall_dual_sheets

LAB_ROOT = find_drive_root() / "Grim Dark" / "17_Cycle8_Master_Gothic_Wall_Lab"
RUNS_DIR = LAB_ROOT / "02_Wall_Iterations"
RUNS_DIR.mkdir(parents=True, exist_ok=True)


def run_wall(cycle_id: str = "w1", samples: int = 28) -> dict:
    mod = importlib.import_module("master_gothic_front_wall")
    importlib.reload(mod)

    t0 = time.perf_counter()
    pkg = mod.build_master_wall(cycle_id=cycle_id)
    build_s = round(time.perf_counter() - t0, 2)

    cdir = RUNS_DIR / cycle_id
    cdir.mkdir(parents=True, exist_ok=True)
    stl_p = cdir / f"Master_Gothic_Wall_{cycle_id}.stl"
    export_watertight_stl(
        pkg["wall_m"],
        stl_p,
        keep_largest_island=True,
        max_tris=int(pkg.get("max_tris", 2_000_000)),
        ground_z=True,
    )

    pa = audit_terrain_stl(
        stl_p,
        TerrainAuditSpec(
            archetype=f"master_gothic_wall_{cycle_id}",
            bed="standard",
            allow_multi_body=False,
            support_free_required=True,
            max_overhang_gt52_pct=2.5,
        ),
    )
    tm = trimesh.load(str(stl_p), force="mesh")
    wb = audit_wide_bridges_mm(tm, min_depth_mm=2.4, min_span_mm=16.0)
    failures = list(pa.get("failures", []))
    if not tm.is_watertight:
        failures.append("NOT watertight")
    if wb:
        w0 = wb[0]
        failures.append(f"WIDE BRIDGE {w0['span_mm']}x{w0['depth_mm']}mm @ Z={w0['z_mm']}mm")
    if float(pa["overhang_pct_gt52"]) > 2.5:
        failures.append(f"ov52={pa['overhang_pct_gt52']}% > 2.5%")

    qa_pass = len(failures) == 0
    tris = len(tm.faces)
    ov52 = float(pa["overhang_pct_gt52"])
    pla_g = round(float(pa["est_terrain_pla_g"]), 1)
    dx, dy, dz = [round(float(x), 1) for x in tm.extents]

    banner = f"{'QA_PASS' if qa_pass else 'QA_FAIL'} | tris={tris:,} | ov52={ov52:.2f}% | bridges={len(wb)} | {dx}x{dy}x{dz}mm | {pla_g}g"
    ov_img, mc_img = render_wall_dual_sheets(
        stl_path=stl_p,
        out_dir=cdir,
        prefix=f"MasterWall_{cycle_id}",
        title=f"MASTER GOTHIC WALL ({cycle_id.upper()})",
        banner=banner,
        front_is_pos_y=bool(pkg.get("front_is_pos_y", False)),
        samples=samples,
        macros=pkg.get("macros"),
    )

    summ = {
        "cycle": cycle_id,
        "build_s": build_s,
        "qa_pass": qa_pass,
        "failures": failures,
        "tris": tris,
        "ov52_pct": ov52,
        "wide_bridges_count": len(wb),
        "wide_bridges": wb,
        "dims_mm": [dx, dy, dz],
        "pla_g": pla_g,
        "stl_path": str(stl_p),
        "overall_img": str(ov_img),
        "macro_img": str(mc_img),
    }
    (cdir / f"MasterWall_{cycle_id}_summary.json").write_text(json.dumps(summ, indent=2), encoding="utf-8")
    print(f"[MasterWall {cycle_id}] {'PASS' if qa_pass else 'FAIL'} ({build_s}s) | tris={tris:,} | ov52={ov52:.2f}% | brg={len(wb)} | {pla_g}g")
    for f in failures:
        print("   FAIL:", f)
    return summ


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cycle", default="w1")
    ap.add_argument("--samples", type=int, default=28)
    args = ap.parse_args()
    s = run_wall(args.cycle, args.samples)
    return 0 if s["qa_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
