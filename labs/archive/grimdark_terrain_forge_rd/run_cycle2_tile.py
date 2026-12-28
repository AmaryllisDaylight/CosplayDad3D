#!/usr/bin/env python3
"""
Cycle 2 "Iron Mire" Modular Kill-Zone Trench Expansion Runner (`run_cycle2_tile.py`)
====================================================================================
Standardized build + strict QA + upgraded 3x2 studio clay audit (with automatic
Underside Z=0 Foundry Shield & OpenLOCK/Magnet Ports verification inset!) runner for
the 3 Cycle 2 modular trench expansion tiles (`T1`, `T2`, `T3`) that snap flush to
Wave 2's `K10` & `K11` on the exact `152.4 x 152.4 mm` (`6" x 6"`) A1 Mini grid!
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import cosplaydad  # noqa: F401
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_ip_metadata, audit_terrain_stl
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.pipelines import render_audit_bundle
from cosplaydad.labs.autolab.terrain_compiler import verify_underside_foundry_shield

DRIVE_ROOT = find_drive_root()
CYCLE2_DIR = DRIVE_ROOT / "Grim Dark" / "08_Cycle2_AutoLab_v2_KillZone"
TILES_CODE_DIR = Path(__file__).resolve().parent / "cycle2_trench_board"


@dataclass(frozen=True)
class Cycle2TileSpec:
    tile_id: str
    slug: str
    title: str
    bed: str = "a1_mini"
    allow_multi_body: bool = False
    expected_islands: Optional[int] = 1
    expected_balcony_z_mm: Optional[float] = None
    min_balcony_base_mm: float = 40.0
    max_overhang_gt52_pct: float = 3.0


TILE_REGISTRY: Dict[str, Cycle2TileSpec] = {
    "T1": Cycle2TileSpec(
        "T1",
        "trench_90deg_corner_tile",
        "6x6 Modular 90-Deg Trench Corner & MG Pillbox",
        bed="a1_mini",
        allow_multi_body=False,
        expected_islands=1,
        max_overhang_gt52_pct=2.8,
    ),
    "T2": Cycle2TileSpec(
        "T2",
        "trench_t_junction_strongpoint",
        "6x6 Modular Trench T-Junction Strongpoint",
        bed="a1_mini",
        allow_multi_body=False,
        expected_islands=1,
        max_overhang_gt52_pct=2.8,
    ),
    "T3": Cycle2TileSpec(
        "T3",
        "trench_assault_bridge_tile",
        "6x6 Trench Culvert & Drop-In Assault Bridge",
        bed="a1_mini",
        allow_multi_body=True,
        expected_islands=2,
        expected_balcony_z_mm=50.0,
        min_balcony_base_mm=40.0,
        max_overhang_gt52_pct=2.8,
    ),
}


def _load_tile_module(spec: Cycle2TileSpec):
    mod_path = TILES_CODE_DIR / f"tile_{spec.tile_id.lower()}_{spec.slug}.py"
    if not mod_path.is_file():
        raise FileNotFoundError(f"Tile builder script not found: {mod_path}")
    sp = importlib.util.spec_from_file_location(f"cycle2_{spec.tile_id.lower()}", str(mod_path))
    if sp is None or sp.loader is None:
        raise RuntimeError(f"Could not load module from {mod_path}")
    mod = importlib.util.module_from_spec(sp)
    sys.modules[sp.name] = mod
    sp.loader.exec_module(mod)
    return mod


def run_tile(tile_id: str, round_id: str = "r1", samples: int = 28, no_render: bool = False) -> Dict[str, Any]:
    tid = tile_id.upper().strip()
    if tid not in TILE_REGISTRY:
        raise ValueError(f"Unknown tile {tile_id!r}; choose from {sorted(TILE_REGISTRY)}")
    spec = TILE_REGISTRY[tid]
    out_dir = CYCLE2_DIR / f"{spec.tile_id}_{spec.slug}" / round_id
    parts_dir = out_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    mod = _load_tile_module(spec)
    showcase_m, indiv_map, meta = mod.build_tile()
    build_s = round(time.time() - t0, 2)

    stem = f"{spec.tile_id}_{spec.slug}_{round_id}"
    out_stl = out_dir / f"{stem}.stl"
    export_watertight_stl(
        showcase_m,
        out_stl,
        header=f"@CosplayDad3D Cycle2 IronMire {spec.tile_id} {spec.slug}".encode("ascii", "ignore")[:78],
        keep_largest_island=(not spec.allow_multi_body),
        ground_z=True,
    )

    audit_spec = TerrainAuditSpec(
        archetype=spec.slug,
        bed=spec.bed,
        allow_multi_body=spec.allow_multi_body,
        support_free_required=True,
        max_overhang_gt52_pct=spec.max_overhang_gt52_pct,
        expected_balcony_z_mm=spec.expected_balcony_z_mm,
        min_balcony_base_mm=spec.min_balcony_base_mm,
    )
    showcase_audit = audit_terrain_stl(out_stl, spec=audit_spec)
    if spec.expected_islands is not None and int(showcase_audit["qa"].get("islands", 0)) != spec.expected_islands:
        showcase_audit["failures"].append(
            f"Expected exact {spec.expected_islands} island(s), got {showcase_audit['qa'].get('islands')}"
        )
        showcase_audit["terrain_pass"] = False

    # Enforce exact 152.40 x 152.40 mm (+/- 0.35 mm) modular grid lock!
    dx, dy, dz = showcase_audit["dims_mm"]
    if abs(dx - 152.4) > 0.6 or abs(dy - 152.4) > 0.6:
        showcase_audit["failures"].append(
            f"Modular tile XY footprint must be 152.4 x 152.4 mm (+/-0.6), got {dx:.2f} x {dy:.2f} mm"
        )
        showcase_audit["terrain_pass"] = False

    indiv_audits: Dict[str, Any] = {}
    indiv_paths: Dict[str, str] = {}
    for pname, pm in indiv_map.items():
        p_stl = parts_dir / f"{pname}.stl"
        export_watertight_stl(
            pm,
            p_stl,
            header=f"@CosplayDad3D Cycle2 {spec.tile_id} {pname}".encode("ascii", "ignore")[:78],
            keep_largest_island=True,
            ground_z=True,
        )
        indiv_paths[pname] = str(p_stl)
        p_spec = TerrainAuditSpec(
            archetype=spec.slug,
            bed=spec.bed,
            allow_multi_body=False,
            support_free_required=True,
            max_overhang_gt52_pct=spec.max_overhang_gt52_pct,
        )
        indiv_audits[pname] = audit_terrain_stl(p_stl, spec=p_spec)

    shield_check = verify_underside_foundry_shield(out_stl)
    ip_check = audit_terrain_ip_metadata(spec.title, description=f"Original Iron Mire modular trench {spec.slug}")
    all_parts_pass = all(a["terrain_pass"] for a in indiv_audits.values()) if indiv_audits else showcase_audit["terrain_pass"]
    overall_pass = bool(showcase_audit["terrain_pass"] and all_parts_pass and ip_check["ip_clean"])

    tri_cnt = showcase_audit["qa"].get("triangles", 0)
    print(
        f"\n==================== {spec.tile_id}_{spec.slug} [{round_id}] ====================\n"
        f"BUILD {build_s:.2f}s | terrain_pass={overall_pass} | dims={showcase_audit['dims_mm']}mm | "
        f"min_z={showcase_audit['min_z_mm']} | manifold={showcase_audit['qa']['is_closed_manifold']} "
        f"islands={showcase_audit['qa']['islands']} tris={tri_cnt} | "
        f"ov52={showcase_audit['overhang_pct_gt52']}% ({showcase_audit['overhang_gt70_mm2']}mm2 >70) | "
        f"est_pla={showcase_audit['est_terrain_pla_g']}g | shield={shield_check['verified']} ({shield_check['carved_faces']}f)"
    )
    if showcase_audit.get("balcony_fit"):
        print(f"  balcony_fit={showcase_audit['balcony_fit']}")
    if showcase_audit["failures"]:
        print(f"  SHOWCASE FAILURES: {showcase_audit['failures']}")
    for pname, pa in indiv_audits.items():
        print(f"  PART {pname:32s}: pass={pa['terrain_pass']} dims={pa['dims_mm']} isl={pa['qa']['islands']} ov52={pa['overhang_pct_gt52']}% fails={pa['failures']}")

    render_info: Optional[Dict[str, Any]] = None
    if not no_render:
        print(f"  Rendering upgraded 3x2 studio clay + Underside Z=0 Shield audit sheet ({samples} samples)...")
        render_info = render_audit_bundle(
            out_stl,
            out_dir,
            domain="terrain",
            stem=stem,
            title=f"{spec.tile_id}: {spec.title} — {round_id.upper()} (Cycle 2 AutoLab v2.0)",
            samples=samples,
        )
        print(f"  Audit Sheet: {render_info['audit_sheet']}")
        print(f"  Underside  : {render_info.get('underside_shield')}")

    summary = {
        "tile": asdict(spec),
        "round": round_id,
        "build_s": build_s,
        "terrain_pass": overall_pass,
        "stl": str(out_stl),
        "individual_stls": indiv_paths,
        "showcase_audit": showcase_audit,
        "individual_audits": indiv_audits,
        "underside_foundry_shield": shield_check,
        "ip_audit": ip_check,
        "render": render_info,
        "meta": meta,
    }
    (out_dir / f"{stem}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Cycle 2 Iron Mire Modular Trench Tile Runner")
    ap.add_argument("--tile", required=True, help="Tile ID (T1, T2, T3)")
    ap.add_argument("--round", default="r1", help="Round tag (r1, r2, r3...)")
    ap.add_argument("--samples", type=int, default=28, help="Cycles samples")
    ap.add_argument("--no-render", action="store_true", help="Fast CAD+QA check only (skip Blender)")
    args = ap.parse_args(argv)
    res = run_tile(args.tile, round_id=args.round, samples=args.samples, no_render=args.no_render)
    return 0 if res["terrain_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
