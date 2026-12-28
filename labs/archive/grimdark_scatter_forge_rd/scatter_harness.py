#!/usr/bin/env python3
"""
Shared ScatterForge Pack Evaluation & Studio Render Harness (`labs/active/grimdark_scatter_forge/scatter_harness.py`)
======================================================================================================================
Ensures all 5 ScatterForge packs (30 pieces total) pass identical un-cheatable DfAM QA, IP checks,
serialized RTX 3090 honest monochrome clay renders, and 2x3 + macro contact sheets!
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Sequence, Tuple

import manifold3d as mf

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_ip_metadata, audit_terrain_stl
from cosplaydad.config import find_drive_root


def get_scatter_drive_root() -> Path:
    root = find_drive_root() / "Grim Dark" / "11_Cycle4_ScatterForge_30_Suite"
    root.mkdir(parents=True, exist_ok=True)
    return root


def run_scatter_pack(
    pack_id: str,
    pack_title: str,
    round_id: str,
    specs: Sequence[Dict[str, Any]],
    *,
    samples: int = 34,
) -> Dict[str, Any]:
    """
    Build, audit (`audit_terrain_stl` + `audit_terrain_ip_metadata`), render honest clay hero +
    rear 3/4 + grazing crops, and compose a crisp 2x3 Pack Showcase Sheet + 2x3 Macro Detail Sheet
    for all 6 scatter props in a pack!

    Each entry in `specs`:
      {
        "id": "S01",
        "slug": "hollow_lightning_tree_stump",
        "title": "Hollow Lightning-Split Ancient Tree Stump",
        "builder": Callable[[], Tuple[mf.Manifold, Dict[str, Any]]],
        "max_ov52": 4.2,   # optional override
      }
    """
    t_pack = time.time()
    out_dir = get_scatter_drive_root() / f"{pack_id}" / round_id
    stl_dir = out_dir / "stls"
    ren_dir = out_dir / "renders"
    stl_dir.mkdir(parents=True, exist_ok=True)
    ren_dir.mkdir(parents=True, exist_ok=True)

    results: List[Dict[str, Any]] = []
    hero_tiles: List[Tuple[str, Any]] = []
    rear_macro_tiles: List[Tuple[str, Any]] = []

    for sp in specs:
        sid = sp["id"]
        slug = sp["slug"]
        title = sp["title"]
        t0 = time.time()

        ip = audit_terrain_ip_metadata(title=title, description=f"Original 28mm tabletop scatter terrain: {title}", filenames=[f"{sid}_{slug}.stl"])
        m, meta = sp["builder"]()
        stl_p = stl_dir / f"{sid}_{slug}.stl"
        export_watertight_stl(m, stl_p, keep_largest_island=True, ground_z=True)

        max_ov = float(sp.get("max_ov52", 4.2))
        qa = audit_terrain_stl(
            stl_p,
            TerrainAuditSpec(
                archetype=slug,
                bed="a1_mini",
                allow_multi_body=False,
                support_free_required=True,
                max_overhang_gt52_pct=max_ov,
            ),
        )
        # Render Hero 3/4 + Opposite Rear 3/4 under serialized RTX 3090 lock
        p_hero = ren_dir / f"{sid}_hero34.png"
        p_rear = ren_dir / f"{sid}_rear34.png"
        with acquire_blender_gpu_lock():
            render_stl(stl_p, p_hero, preset="terrain_clay", width=860, height=860, samples=samples, azim_deg=-36.0, elev_deg=26.0)
            render_stl(stl_p, p_rear, preset="terrain_clay", width=860, height=860, samples=max(26, samples - 6), azim_deg=144.0, elev_deg=24.0)

        im_h = open_rgb(p_hero)
        im_r = open_rgb(p_rear)
        # Tight 1.9x central macro crop of hero render so cracks/chips/splinters jump out!
        w, h = im_h.size
        im_macro = im_h.crop((int(w * 0.18), int(h * 0.18), int(w * 0.82), int(h * 0.82)))
        p_macro = ren_dir / f"{sid}_macro.png"
        im_macro.save(p_macro)

        dims = qa["dims_mm"]
        ov = qa["overhang_pct_gt52"]
        tris = int(qa["qa"].get("triangles", 0))
        pla_g = float(qa["est_terrain_pla_g"])
        passed = bool(qa["terrain_pass"] and ip["ip_clean"])

        tag = "PASS" if passed else "FAIL"
        hero_tiles.append((f"{sid}: {title} [{dims[0]:.0f}x{dims[1]:.0f}x{dims[2]:.0f}mm | ov={ov:.1f}% | {tag}]", im_h))
        rear_macro_tiles.append((f"{sid} REAR 3/4 ({pla_g:.1f}g, {tris//1000}k tris)", im_r))
        rear_macro_tiles.append((f"{sid} 1.9x MACRO DETAIL", im_macro))

        rec = {
            "id": sid,
            "pack": pack_id,
            "slug": slug,
            "title": title,
            "round": round_id,
            "passed": passed,
            "ip_clean": ip["ip_clean"],
            "ip_violations": ip["violations"],
            "terrain_pass": qa["terrain_pass"],
            "failures": qa["failures"],
            "dims_mm": dims,
            "ov52": ov,
            "tris": tris,
            "est_pla_g": pla_g,
            "build_s": round(time.time() - t0, 2),
            "stl": str(stl_p),
            "hero_png": str(p_hero),
            "rear_png": str(p_rear),
            "macro_png": str(p_macro),
            "meta": meta,
        }
        results.append(rec)
        print(
            f"  [{sid}] {tag} | {dims[0]:.1f}x{dims[1]:.1f}x{dims[2]:.1f}mm | ov52={ov:.2f}% | "
            f"tris={tris:,} | ~{pla_g:.1f}g | {rec['build_s']}s"
            + (f" | FAIL={qa['failures']}" if qa["failures"] else "")
        )

    sheet_hero = out_dir / f"{pack_id}_{round_id}_HERO_2x3.jpg"
    compose_grid_sheet(
        hero_tiles,
        sheet_hero,
        cols=3,
        tile_size=(620, 620),
        title=f"{pack_title} ({round_id.upper()}) — Hero 3/4 Monochrome Clay Audit",
    )

    sheet_detail = out_dir / f"{pack_id}_{round_id}_REAR_AND_MACRO_6x2.jpg"
    compose_grid_sheet(
        rear_macro_tiles,
        sheet_detail,
        cols=4,
        tile_size=(480, 480),
        title=f"{pack_title} ({round_id.upper()}) — Rear 360° & 1.9x Macro Battle-Damage Detail",
    )

    n_pass = sum(1 for r in results if r["passed"])
    summary = {
        "pack_id": pack_id,
        "pack_title": pack_title,
        "round": round_id,
        "total_s": round(time.time() - t_pack, 1),
        "passed_count": n_pass,
        "total_count": len(results),
        "all_passed": n_pass == len(results),
        "hero_sheet": str(sheet_hero),
        "detail_sheet": str(sheet_detail),
        "items": results,
    }
    (out_dir / "pack_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"=== {pack_id} ({round_id}): {n_pass}/{len(results)} PASS in {summary['total_s']}s -> {sheet_hero} ===")
    return summary
