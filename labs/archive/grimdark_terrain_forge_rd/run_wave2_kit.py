#!/usr/bin/env python3
"""
Wave 2 15-Kit AutoLab Grimdark Terrain Harness (`run_wave2_kit.py`)
===================================================================
Standardized build + strict QA + 3x2 studio clay render runner for all 15 Wave 2 kits.
Every kit lives cleanly in `labs/active/grimdark_terrain_forge/wave2_kits/kit_<id>.py`
exposing `build_kit(ref_img: Optional[Path] = None) -> Tuple[mf.Manifold, Dict[str, mf.Manifold], Dict[str, Any]]`.

Usage:
    python run_wave2_kit.py --kit K01 --round r1 --samples 28
    python run_wave2_kit.py --kit K01 --round r2 --samples 32 --no-render   # Fast QA-only pre-check!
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
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab.pipelines import render_audit_bundle

DRIVE_ROOT = find_drive_root()
REF_DIR = DRIVE_ROOT / "Grim Dark" / "04_Visual_Reference_Library" / "02_MakerWorld_Top_Models"
WAVE2_DIR = DRIVE_ROOT / "Grim Dark" / "07_Wave2_15Kit_StressTest"
KITS_CODE_DIR = Path(__file__).resolve().parent / "wave2_kits"


@dataclass(frozen=True)
class KitSpec:
    kit_id: str
    slug: str
    title: str
    ref_file: str
    bed: str = "a1_mini"
    allow_multi_body: bool = False
    expected_islands: Optional[int] = None
    expected_balcony_z_mm: Optional[float] = None
    min_balcony_base_mm: float = 40.0
    max_overhang_gt52_pct: float = 4.5
    batch: int = 1


KIT_REGISTRY: Dict[str, KitSpec] = {
    "K01": KitSpec("K01", "armored_cargo_container", "Armored Grimdark Cargo Container", "04_pcek11_Shipping_Container.jpg", bed="a1_mini", allow_multi_body=False, expected_islands=1, batch=1),
    "K02": KitSpec("K02", "shell_impact_crater", "Artillery Shell Impact Crater", "15_Wargame_Terrain_Wargame_Crater_terrain.jpg", bed="a1_mini", allow_multi_body=False, expected_islands=1, batch=1),
    "K03": KitSpec("K03", "broken_monolith_cross", "Shattered Gothic Monolith Cross", "19_Sebdar_Trench_Crusade_Broken_Cross.jpg", bed="a1_mini", allow_multi_body=False, expected_islands=1, batch=1),
    "K04": KitSpec("K04", "defensive_bastion_barricades", "Defensive Bastion Platform & Barricades", "08_TwoGoblins_Defensive_Platforms_and_Barriers.jpg", bed="standard", allow_multi_body=True, expected_islands=None, batch=2),
    "K05": KitSpec("K05", "octagonal_watchtower", "Stackable Octagonal Gothic Watchtower", "17_TwoGoblins_Imperial_Tower.jpg", bed="a1_mini", allow_multi_body=True, expected_islands=None, expected_balcony_z_mm=152.4, min_balcony_base_mm=40.0, batch=2),
    "K06": KitSpec("K06", "siege_firing_platform", "Brutalist Concrete Siege Firing Platform", "23_OrdoTabula_Vraks_s_platform.jpg", bed="a1_mini", allow_multi_body=False, expected_islands=1, expected_balcony_z_mm=34.0, min_balcony_base_mm=50.0, batch=2),
    "K07": KitSpec("K07", "cathedral_gothic_alpha_ruin", "Grand Gothic Cathedral Corner Ruin", "01_Wargame_Terrain_Wargame_terrain_ruin_Grimdark_Gothic_Alpha.jpg", bed="standard", allow_multi_body=False, expected_islands=1, expected_balcony_z_mm=76.2, min_balcony_base_mm=50.0, batch=3),
    "K08": KitSpec("K08", "ruined_brick_killzone_wall", "Urban Ruined Brick Killzone Wall", "13_Laurentina_Brick_Wall_Ruins_War_gaming_Terrain.jpg", bed="a1_mini", allow_multi_body=False, expected_islands=1, batch=3),
    "K09": KitSpec("K09", "ruined_medieval_stone_arch", "Forgotten Fieldstone Gateway Arch", "25_user_405826010_Ruin_V3_B_The_Forgotten_Ruins.jpg", bed="a1_mini", allow_multi_body=False, expected_islands=1, batch=3),
    "K10": KitSpec("K10", "modular_trench_block_tile", "6x6 Modular Trench Block Tile", "26_TwoGoblins_Trench_Blocks.jpg", bed="a1_mini", allow_multi_body=False, expected_islands=1, batch=4),
    "K11": KitSpec("K11", "openlock_trench_dugout", "6x6 OpenLOCK Trench Dugout & Sandbag Breastwork", "28_WWargamer_Trench_Tabletop_Wargame_Terrain.jpg", bed="a1_mini", allow_multi_body=False, expected_islands=1, batch=4),
    "K12": KitSpec("K12", "hive_zone_walls_and_doors", "Industrial Bulkhead Walls & Armored Blast Door", "10_TwoGoblins_Hive_City_Walls_and_Doors.jpg", bed="standard", allow_multi_body=True, expected_islands=None, batch=4),
    "K13": KitSpec("K13", "tileable_industrial_floor_grid", "Tileable Industrial Grate Deck Grid (2x2)", "11_TwoGoblins_Tileable_Hive_City_Grid.jpg", bed="standard", allow_multi_body=True, expected_islands=None, batch=5),
    "K14": KitSpec("K14", "gothic_bridge_tower_arch", "Monumental Gothic Spanning Bridge & Gatehouse", "20_Wargame_Terrain_Wargame_terrain_Melassa_Tower_Imperial_ruins.jpg", bed="standard", allow_multi_body=False, expected_islands=1, expected_balcony_z_mm=76.2, min_balcony_base_mm=40.0, batch=5),
    "K15": KitSpec("K15", "foldable_wtc_two_storey_ruin", "Print-In-Place Foldable Two-Storey Tournament Ruin", "30_FRTO_WTC_Foldable_Destroyed_Terrain_TWO_STOREY_RUIN.jpg", bed="standard", allow_multi_body=True, expected_islands=None, expected_balcony_z_mm=76.2, min_balcony_base_mm=40.0, batch=5),
}


def _load_kit_module(spec: KitSpec):
    mod_path = KITS_CODE_DIR / f"kit_{spec.kit_id.lower()}_{spec.slug}.py"
    if not mod_path.is_file():
        raise FileNotFoundError(f"Kit builder script not found: {mod_path}")
    sp = importlib.util.spec_from_file_location(f"wave2_{spec.kit_id.lower()}", str(mod_path))
    if sp is None or sp.loader is None:
        raise RuntimeError(f"Could not load module from {mod_path}")
    mod = importlib.util.module_from_spec(sp)
    sys.modules[sp.name] = mod
    sp.loader.exec_module(mod)
    return mod


def run_kit(kit_id: str, round_id: str = "r1", samples: int = 28, no_render: bool = False) -> Dict[str, Any]:
    kid = kit_id.upper().strip()
    if kid not in KIT_REGISTRY:
        raise ValueError(f"Unknown kit {kit_id!r}; choose from {sorted(KIT_REGISTRY)}")
    spec = KIT_REGISTRY[kid]
    ref_img = REF_DIR / spec.ref_file
    out_dir = WAVE2_DIR / f"{spec.kit_id}_{spec.slug}" / round_id
    parts_dir = out_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    mod = _load_kit_module(spec)
    showcase_m, indiv_map, meta = mod.build_kit(ref_img if ref_img.is_file() else None)
    build_s = round(time.time() - t0, 2)

    stem = f"{spec.kit_id}_{spec.slug}_{round_id}"
    out_stl = out_dir / f"{stem}.stl"
    export_watertight_stl(
        showcase_m,
        out_stl,
        header=f"@CosplayDad3D AutoLab Terrain {spec.kit_id} {spec.slug}".encode("ascii", "ignore")[:78],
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

    # Export & strictly audit every individual printable part!
    indiv_audits: Dict[str, Any] = {}
    indiv_paths: Dict[str, str] = {}
    for pname, pm in indiv_map.items():
        p_stl = parts_dir / f"{pname}.stl"
        # Individual printable parts default to single-island watertight (unless PIP hinged assembly!)
        is_pip_part = ("hinged" in pname.lower()) or ("foldable" in pname.lower())
        export_watertight_stl(
            pm,
            p_stl,
            header=f"@CosplayDad3D {spec.kit_id} {pname}".encode("ascii", "ignore")[:78],
            keep_largest_island=(not is_pip_part),
            ground_z=True,
        )
        indiv_paths[pname] = str(p_stl)
        p_spec = TerrainAuditSpec(
            archetype=spec.slug,
            bed=spec.bed,
            allow_multi_body=is_pip_part,
            support_free_required=True,
            max_overhang_gt52_pct=spec.max_overhang_gt52_pct,
            expected_balcony_z_mm=(spec.expected_balcony_z_mm if len(indiv_map) == 1 else None),
            min_balcony_base_mm=spec.min_balcony_base_mm,
        )
        indiv_audits[pname] = audit_terrain_stl(p_stl, spec=p_spec)

    all_parts_pass = all(a["terrain_pass"] for a in indiv_audits.values()) if indiv_audits else showcase_audit["terrain_pass"]
    overall_pass = bool(showcase_audit["terrain_pass"] and all_parts_pass)

    tri_cnt = showcase_audit["qa"].get("triangles", showcase_audit["qa"].get("tris", 0))
    print(
        f"\n==================== {spec.kit_id}_{spec.slug} [{round_id}] ====================\n"
        f"BUILD {build_s:.2f}s | terrain_pass={overall_pass} | dims={showcase_audit['dims_mm']}mm | "
        f"min_z={showcase_audit['min_z_mm']} | manifold={showcase_audit['qa']['is_closed_manifold']} "
        f"islands={showcase_audit['qa']['islands']} tris={tri_cnt} | "
        f"ov52={showcase_audit['overhang_pct_gt52']}% ({showcase_audit['overhang_gt70_mm2']}mm2 >70) | "
        f"est_pla={showcase_audit['est_terrain_pla_g']}g"
    )
    if showcase_audit.get("balcony_fit"):
        print(f"  balcony_fit={showcase_audit['balcony_fit']}")
    if showcase_audit["failures"]:
        print(f"  SHOWCASE FAILURES: {showcase_audit['failures']}")
    for pname, pa in indiv_audits.items():
        if not pa["terrain_pass"] or len(indiv_audits) <= 6:
            print(f"  PART {pname:32s}: pass={pa['terrain_pass']} dims={pa['dims_mm']} isl={pa['qa']['islands']} ov52={pa['overhang_pct_gt52']}% fails={pa['failures']}")

    render_info: Optional[Dict[str, Any]] = None
    if not no_render:
        print(f"  Rendering full-res 3x2 studio clay audit sheet ({samples} samples)...")
        render_info = render_audit_bundle(
            out_stl,
            out_dir,
            domain="terrain",
            stem=stem,
            title=f"{spec.kit_id}: {spec.title} — {round_id.upper()} (AutoLab Wave 2)",
            samples=samples,
        )
        print(f"  Audit Sheet: {render_info['audit_sheet']}")
        print(f"  Reference  : {ref_img}")

    summary = {
        "kit": asdict(spec),
        "round": round_id,
        "build_s": build_s,
        "terrain_pass": overall_pass,
        "stl": str(out_stl),
        "ref_img": str(ref_img),
        "individual_stls": indiv_paths,
        "showcase_audit": showcase_audit,
        "individual_audits": indiv_audits,
        "render": render_info,
        "meta": meta,
    }
    (out_dir / f"{stem}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Wave 2 15-Kit AutoLab Grimdark Terrain Runner")
    ap.add_argument("--kit", required=True, help="Kit ID (K01..K15)")
    ap.add_argument("--round", default="r1", help="Round tag (r1, r2, r3...)")
    ap.add_argument("--samples", type=int, default=28, help="Cycles samples")
    ap.add_argument("--no-render", action="store_true", help="Fast CAD+QA check only (skip Blender)")
    args = ap.parse_args(argv)
    res = run_kit(args.kit, round_id=args.round, samples=args.samples, no_render=args.no_render)
    return 0 if res["terrain_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
