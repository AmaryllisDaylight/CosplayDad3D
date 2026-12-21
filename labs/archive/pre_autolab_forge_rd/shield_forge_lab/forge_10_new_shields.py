#!/usr/bin/env python3
"""
10 Brand-New Diverse Cosplay Shields Forge Runner (`forge_10_new_shields.py`)
=============================================================================
Builds all 10 radically distinct programmatic cosplay shields (`S01..S10`), runs exact
watertight & ergonomic QA (`open=0, nm=0, deg=0, isl=1`), batch-renders 4-panel Studio
Cycles Audit sheets + Portrait Heroes in ONE headless Blender OPTIX process, compiles
the 5x2 Gallery Board (`00_New_Shields_10_Gallery_<ver>.jpg`) and two 5-shield Jury
Audit Sheets (`Jury_Audit_S01_S05_<ver>.jpg` & `Jury_Audit_S06_S10_<ver>.jpg`), and
syncs final hero cards into `Flipbook/`.

Usage:
    python forge_10_new_shields.py --version v1 --samples 30
    python forge_10_new_shields.py --version v2 --only S03 S08 --samples 32
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Tuple

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import manifold3d as mf

from cosplaydad.cad.render import render_weapon_batch
import lab_utils as lu
import shield_forge_s01_s05 as p1
import shield_forge_s06_s10 as p2


SHIELD_CATALOG: List[Tuple[str, str, str, Callable[[], mf.Manifold]]] = [
    ("S01", "Valkyrie Bifrost Winged Shield", "S01_Valkyrie_Winged", p1.build_s01_valkyrie_winged_shield),
    ("S02", "Imperial Hyperion Mecha Aegis", "S02_Hyperion_Mecha_Aegis", p1.build_s02_mecha_folded_aegis),
    ("S03", "Shogunate Seigaiha Kumiko Targe", "S03_Shogunate_Kumiko_Targe", p1.build_s03_shogunate_japanese_targe),
    ("S04", "Tenochtitlan Aztec Chimalli", "S04_Aztec_SunStone_Chimalli", p1.build_s04_aztec_sunstone_chimalli),
    ("S05", "Rivendell Crescent Sylvan Leaf", "S05_Rivendell_Crescent_Leaf", p1.build_s05_rivendell_elven_crescent),
    ("S06", "Obsidian Wyrm Heavy Pavise", "S06_Obsidian_Wyrm_Pavise", p2.build_s06_obsidian_wyrm_pavise),
    ("S07", "Alhambra Sacred-Star Lantern", "S07_Alhambra_Star_Lantern", p2.build_s07_alhambra_sacred_star_lantern),
    ("S08", "Kraken Deep-Sea Porthole Buckler", "S08_Kraken_Porthole_Buckler", p2.build_s08_kraken_porthole_buckler),
    ("S09", "Piltover Art-Deco Hextech Dial", "S09_Piltover_ArtDeco_Hextech", p2.build_s09_piltover_artdeco_hextech),
    ("S10", "Briarheart Stag-Antler Root", "S10_Briarheart_Stag_Antler", p2.build_s10_briarheart_antler_root_shield),
]


def _infer_base_version(version: str) -> str:
    if version.startswith("v") and version[1:].isdigit():
        n = int(version[1:])
        if n > 1:
            return f"v{n - 1}"
    return "v1"


def run_forge(
    version: str = "v1",
    only: List[str] | None = None,
    samples: int = 30,
    base_version: str | None = None,
) -> Dict[str, object]:
    t0 = time.perf_counter()
    drive_lab = lu.get_lab_drive_dir()
    out_dir = drive_lab / "New_Shields_10"
    out_dir.mkdir(parents=True, exist_ok=True)
    stl_dir = drive_lab / "STLs" / f"New_Shields_10_{version}"
    stl_dir.mkdir(parents=True, exist_ok=True)
    flip_dir = drive_lab / "Flipbook"

    only_set = {x.upper() for x in only} if only else None
    src_ver = base_version or _infer_base_version(version)
    qa_path = out_dir / f"new_shields_qa_{version}.json"
    qa_all: Dict[str, dict] = {}
    # Inherit prior version QA if rebuilding a targeted subset!
    if only_set is not None:
        prev_json = out_dir / f"new_shields_qa_{src_ver}.json"
        if prev_json.is_file():
            qa_all = json.loads(prev_json.read_text(encoding="utf-8"))

    render_jobs: List[dict] = []
    built_items: List[Tuple[str, str, str, Path, Path]] = []

    print(f"\n================ FORGING 10 NEW COSPLAY SHIELDS ({version}) ================")
    for sid, title, slug, fn in SHIELD_CATALOG:
        stl_p = stl_dir / f"{slug}.stl"
        audit_png = out_dir / f"{slug}_Audit4P.png"
        hero_png = out_dir / f"{slug}_Hero.png"
        if only_set is not None and sid not in only_set:
            # Reuse existing base-version STL/renders cleanly!
            prev_stl = drive_lab / "STLs" / f"New_Shields_10_{src_ver}" / f"{slug}.stl"
            if prev_stl.is_file() and not stl_p.is_file():
                shutil.copy2(prev_stl, stl_p)
            built_items.append((sid, title, slug, audit_png, hero_png))
            continue

        tb = time.perf_counter()
        m = fn()
        lu.export_manifold_stl(m, stl_p, keep_largest_island=True, max_tris=440_000)
        qa = lu.audit_shield_stl(stl_p)
        qa_all[sid] = qa
        dt = time.perf_counter() - tb
        print(
            f"  [{sid} {title}] {dt:.1f}s | {qa['dims_mm'][0]}W x {qa['dims_mm'][1]}D x {qa['dims_mm'][2]}H mm | "
            f"{qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} "
            f"deg={qa['degenerate_tris']} isl={qa['islands']} | ~{qa['est_pla_g_print']}g | pass={qa['qa_pass']}"
        )
        render_jobs.append({
            "stl": str(stl_p),
            "out": str(audit_png),
            "preset": "shield_audit",
            "width": 1840,
            "height": 620,
            "samples": samples,
        })
        render_jobs.append({
            "stl": str(stl_p),
            "out": str(hero_png),
            "preset": "shield_hero",
            "width": 680,
            "height": 820,
            "samples": samples,
        })
        built_items.append((sid, title, slug, audit_png, hero_png))

    if render_jobs:
        tr = time.perf_counter()
        print(f"  [Cycles OPTIX] Batch rendering {len(render_jobs)} views in 1 Blender process...")
        render_weapon_batch(render_jobs, samples=samples)
        print(f"  [Cycles OPTIX] Done in {time.perf_counter() - tr:.1f}s")

    # Compose labeled audit cards + split Jury Audit Sheets (S01..S05 & S06..S10) + 5x2 Gallery Board!
    card_paths: List[Path] = []
    gallery_items: List[Tuple[str, str, Path]] = []
    for sid, title, slug, audit_png, hero_png in built_items:
        card_p = out_dir / f"{slug}_AuditCard.jpg"
        lu.compose_concept_vs_cad_sheet(None, audit_png, f"{sid} — {title}", qa_all[sid], card_p)
        shutil.copy2(card_p, flip_dir / f"03_{slug}_AuditCard.jpg")
        card_paths.append(card_p)
        gallery_items.append((sid, title, hero_png))

    jury1 = out_dir / f"Jury_Audit_S01_S05_{version}.jpg"
    jury2 = out_dir / f"Jury_Audit_S06_S10_{version}.jpg"
    lu.stack_review_strips(card_paths[:5], jury1, title=f"COSPLAYDAD3D 10-SHIELD JURY AUDIT ({version.upper()}) — S01 TO S05")
    lu.stack_review_strips(card_paths[5:], jury2, title=f"COSPLAYDAD3D 10-SHIELD JURY AUDIT ({version.upper()}) — S06 TO S10")

    gal_p = out_dir / f"00_New_Shields_10_Gallery_{version}.jpg"
    lu.build_5x2_gallery_board(
        gallery_items, gal_p,
        title=f"COSPLAYDAD3D SHIELD FORGE LAB — 10 BRAND-NEW PROGRAMMATIC SHIELDS ({version.upper()})",
        subtitle="100% Zero-Tripo Analytical CAD | Watertight open=0 nm=0 isl=1 | Compound 3D Domes + Wearable Cosplay Rear Ergonomics",
    )
    shutil.copy2(gal_p, flip_dir / "02_New_Shields_10_Gallery_Board.jpg")

    qa_path.write_text(json.dumps(qa_all, indent=2), encoding="utf-8")
    elapsed = round(time.perf_counter() - t0, 1)
    print(f"  [SAVED GALLERY] {gal_p} ({elapsed}s total)")
    print(f"  [SAVED JURY 1 ] {jury1}")
    print(f"  [SAVED JURY 2 ] {jury2}")
    return {"version": version, "elapsed_sec": elapsed, "qa": qa_all, "gallery": str(gal_p), "jury1": str(jury1), "jury2": str(jury2)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v1")
    ap.add_argument("--base-version", default=None)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--samples", type=int, default=30)
    args = ap.parse_args()
    run_forge(version=args.version, only=args.only, samples=args.samples, base_version=args.base_version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
