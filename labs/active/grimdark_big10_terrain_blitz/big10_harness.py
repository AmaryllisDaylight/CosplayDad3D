#!/usr/bin/env python3
"""
Shared Big-10 Search-Term Tabletop Terrain Harness (`labs/active/grimdark_big10_terrain_blitz/big10_harness.py`)
===============================================================================================================
Un-cheatable truth checker, single-session warm Blender OPTIX clay batch renderer, round-hash
anti-cheat ledger (enforcing 4..8 genuine code-edited cycles per category), and native Bambu P2S
`.3mf` packer + 3D plate auditor for the 100-piece Big-10 Terrain Suite (`B01`–`B100`).
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.parts.scatter_primitives import embed_scatter_shield_if_fits
from cosplaydad.cad.render import render_weapon_batch
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import (
    TerrainAuditSpec,
    audit_terrain_ip_metadata,
    audit_terrain_stl,
)
from cosplaydad.config import find_drive_root


def get_big10_drive_root() -> Path:
    root = find_drive_root() / "Grim Dark" / "15_Big10_SearchTerms_100pc_Suite"
    root.mkdir(parents=True, exist_ok=True)
    return root


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def safe_embed_shield(m: mf.Manifold, shield_w_mm: float = 20.0, depth_mm: float = 0.72) -> mf.Manifold:
    """
    Safely embed the official Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm) on Z=0
    ONLY when the bottom footprint can hold it cleanly (NEVER uses retired `CD3D`).
    """
    try:
        res = embed_scatter_shield_if_fits(m, shield_width_mm=shield_w_mm, depth_mm=depth_mm)
        out = res[0] if isinstance(res, tuple) else res
        if isinstance(out, mf.Manifold) and not out.is_empty() and out.status() == mf.Error.NoError:
            return out
    except Exception:
        pass
    return m


def run_big10_category_round(
    cat_id: str,
    cat_title: str,
    search_term: str,
    round_idx: int,
    source_py_path: Path,
    specs: Sequence[Dict[str, Any]],
    *,
    samples: Optional[int] = None,
    max_ov52_default: float = 3.5,
    render_size: Optional[int] = None,
    notes: str = "",
) -> Dict[str, Any]:
    """
    Execute one genuine iteration round (`1 <= round_idx <= 8`) for a 10-piece Big-10 category:
      1. Anti-cheat SHA-256 verification ensuring `source_py_path` actually changed since prior round.
      2. Builds all 10 watertight STLs (`0/0/0/1`, 1 island, dead-flat `Z = 0`, A1 Mini `<= 170 mm`).
      3. Runs deterministic `audit_terrain_stl` + `audit_terrain_ip_metadata` on all 10 STLs.
      4. Renders ALL 20 honest monochrome clay views (10 Hero 3/4 + 10 Rear 3/4) in ONE warm
         Blender Cycles OPTIX batch (`render_weapon_batch`, serialized via `acquire_blender_gpu_lock`).
      5. Composes `HERO_5x2.jpg` and `REAR_MACRO_5x4.jpg` for mandatory visual critique!
    """
    if not (1 <= int(round_idx) <= 8):
        raise ValueError(f"round_idx must be in 1..8, got {round_idx}")
    if len(specs) != 10:
        raise ValueError(f"Each Big-10 category MUST have exactly 10 items, got {len(specs)}")

    t_cat = time.time()
    src_path = Path(source_py_path).resolve()
    src_hash = sha256_file(src_path)

    cat_dir = get_big10_drive_root() / cat_id
    cat_dir.mkdir(parents=True, exist_ok=True)
    hist_path = cat_dir / "round_history.json"
    history: Dict[str, Any] = json.loads(hist_path.read_text(encoding="utf-8")) if hist_path.exists() else {"cat_id": cat_id, "search_term": search_term, "rounds": {}}

    # Anti-cheat gate: disallow running a new round with byte-identical source code to the previous round!
    prev_key = f"r{round_idx - 1}"
    if round_idx > 1 and prev_key in history.get("rounds", {}):
        prev_hash = history["rounds"][prev_key].get("source_sha256")
        if prev_hash and prev_hash == src_hash:
            raise RuntimeError(
                f"ANTI-CHEAT BLOCK: {cat_id} r{round_idx} has IDENTICAL source SHA-256 to {prev_key}! "
                f"You MUST make real CAD/geometry upgrades in {src_path.name} before running round {round_idx}."
            )

    round_id = f"r{round_idx}"
    out_dir = cat_dir / round_id
    stl_dir = out_dir / "stls"
    ren_dir = out_dir / "renders"
    stl_dir.mkdir(parents=True, exist_ok=True)
    ren_dir.mkdir(parents=True, exist_ok=True)

    # Higher quality on Round 4+ convergence rounds; crisp fast iterations on R1..R3
    eff_samples = int(samples) if samples is not None else (28 if round_idx >= 4 else 20)
    eff_size = int(render_size) if render_size is not None else (760 if round_idx >= 4 else 620)

    built_records: List[Dict[str, Any]] = []
    batch_jobs: List[Dict[str, Any]] = []

    print(f"\n================ {cat_id.upper()} ({search_term.upper()}) :: {round_id.upper()} ================")
    for sp in specs:
        item_id = sp["id"]
        slug = sp["slug"]
        title = sp["title"]
        t0 = time.time()

        ip = audit_terrain_ip_metadata(
            title=title,
            description=f"Original 28mm-32mm grimdark tabletop {search_term} terrain: {title}",
            filenames=[f"{item_id}_{slug}.stl"],
        )
        m, meta = sp["builder"]()
        if not isinstance(m, mf.Manifold) or m.is_empty():
            raise RuntimeError(f"{item_id} ({slug}) returned empty manifold!")

        stl_p = stl_dir / f"{item_id}_{slug}.stl"
        export_watertight_stl(m, stl_p, keep_largest_island=True, ground_z=True)

        max_ov = float(sp.get("max_ov52", max_ov52_default))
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
        p_hero = ren_dir / f"{item_id}_hero34.png"
        p_rear = ren_dir / f"{item_id}_rear34.png"
        batch_jobs.append({
            "stl": str(stl_p),
            "out": str(p_hero),
            "preset": "terrain_clay",
            "width": eff_size,
            "height": eff_size,
            "samples": eff_samples,
            "azim_deg": float(sp.get("hero_azim", -36.0)),
            "elev_deg": float(sp.get("hero_elev", 26.0)),
        })
        batch_jobs.append({
            "stl": str(stl_p),
            "out": str(p_rear),
            "preset": "terrain_clay",
            "width": eff_size,
            "height": eff_size,
            "samples": max(16, eff_samples - 4),
            "azim_deg": float(sp.get("rear_azim", 144.0)),
            "elev_deg": float(sp.get("rear_elev", 24.0)),
        })

        dims = qa["dims_mm"]
        ov = float(qa["overhang_pct_gt52"])
        tris = int(qa["qa"].get("triangles", 0))
        pla_g = float(qa["est_terrain_pla_g"])
        passed = bool(qa["terrain_pass"] and ip["ip_clean"])
        tag = "PASS" if passed else "FAIL"

        rec = {
            "id": item_id,
            "category": cat_id,
            "search_term": search_term,
            "slug": slug,
            "title": title,
            "round": round_id,
            "passed": passed,
            "ip_clean": ip["ip_clean"],
            "ip_violations": ip["violations"],
            "terrain_pass": qa["terrain_pass"],
            "failures": qa["failures"],
            "warnings": qa["warnings"],
            "dims_mm": dims,
            "min_z_mm": qa["min_z_mm"],
            "ov52": ov,
            "ov70_mm2": float(qa.get("overhang_gt70_mm2", 0.0)),
            "tris": tris,
            "volume_cm3": qa["volume_cm3"],
            "est_pla_g": pla_g,
            "build_s": round(time.time() - t0, 2),
            "stl": str(stl_p),
            "hero_png": str(p_hero),
            "rear_png": str(p_rear),
            "meta": meta or {},
        }
        built_records.append(rec)
        print(
            f"  [{item_id}] {tag} | {dims[0]:5.1f}x{dims[1]:5.1f}x{dims[2]:5.1f}mm | "
            f"ov52={ov:4.2f}% | tris={tris:6,d} | ~{pla_g:4.1f}g | {rec['build_s']:.2f}s"
            + (f" | FAIL={qa['failures']}" if qa["failures"] else "")
            + (f" | IP={ip['violations']}" if not ip["ip_clean"] else "")
        )

    # Single warm headless Blender Cycles OPTIX batch for all 20 clay frames!
    t_ren = time.time()
    render_weapon_batch(batch_jobs, samples=eff_samples)
    ren_s = round(time.time() - t_ren, 1)

    hero_tiles: List[Tuple[str, Any]] = []
    detail_tiles: List[Tuple[str, Any]] = []
    for rec in built_records:
        im_h = open_rgb(Path(rec["hero_png"]))
        im_r = open_rgb(Path(rec["rear_png"]))
        w, h = im_h.size
        im_macro = im_h.crop((int(w * 0.18), int(h * 0.18), int(w * 0.82), int(h * 0.82)))
        p_macro = ren_dir / f"{rec['id']}_macro.png"
        im_macro.save(p_macro)
        rec["macro_png"] = str(p_macro)

        d = rec["dims_mm"]
        tag = "PASS" if rec["passed"] else "FAIL"
        hero_tiles.append((
            f"{rec['id']}: {rec['title'][:34]} [{d[0]:.0f}x{d[1]:.0f}x{d[2]:.0f} | ov={rec['ov52']:.1f}% | {tag}]",
            im_h,
        ))
        detail_tiles.append((f"{rec['id']} REAR ({rec['est_pla_g']:.1f}g, {rec['tris']//1000}k)", im_r))
        detail_tiles.append((f"{rec['id']} 1.85x MACRO", im_macro))

    sheet_hero = out_dir / f"{cat_id}_{round_id}_HERO_5x2.jpg"
    compose_grid_sheet(
        hero_tiles,
        sheet_hero,
        cols=5,
        tile_size=(460, 460),
        title=f"{cat_title} ({search_term.upper()}) — {round_id.upper()} Hero 3/4 Clay Audit (10pc)",
    )
    sheet_detail = out_dir / f"{cat_id}_{round_id}_REAR_MACRO_5x4.jpg"
    compose_grid_sheet(
        detail_tiles,
        sheet_detail,
        cols=4,
        tile_size=(380, 380),
        title=f"{cat_title} ({search_term.upper()}) — {round_id.upper()} Rear 360° & 1.85x Macro Detail",
    )

    n_pass = sum(1 for r in built_records if r["passed"])
    mean_ov = round(float(np.mean([r["ov52"] for r in built_records])), 2)
    max_ov = round(float(max(r["ov52"] for r in built_records)), 2)
    total_pla = round(float(sum(r["est_pla_g"] for r in built_records)), 1)

    summary = {
        "cat_id": cat_id,
        "cat_title": cat_title,
        "search_term": search_term,
        "round": round_id,
        "round_idx": int(round_idx),
        "source_file": str(src_path),
        "source_sha256": src_hash,
        "notes": notes,
        "passed_count": n_pass,
        "total_count": len(built_records),
        "all_passed": n_pass == len(built_records),
        "mean_ov52": mean_ov,
        "max_ov52": max_ov,
        "total_pla_g": total_pla,
        "render_s": ren_s,
        "total_s": round(time.time() - t_cat, 1),
        "hero_sheet": str(sheet_hero),
        "detail_sheet": str(sheet_detail),
        "items": built_records,
    }
    (out_dir / "round_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    history.setdefault("rounds", {})[round_id] = {
        "round_idx": int(round_idx),
        "source_sha256": src_hash,
        "passed_count": n_pass,
        "mean_ov52": mean_ov,
        "max_ov52": max_ov,
        "total_pla_g": total_pla,
        "notes": notes,
        "hero_sheet": str(sheet_hero),
        "detail_sheet": str(sheet_detail),
    }
    history["latest_round"] = round_id
    history["completed_rounds"] = len(history["rounds"])
    hist_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

    print(
        f"=== {cat_id} {round_id}: {n_pass}/10 PASS | mean_ov52={mean_ov}% (max={max_ov}%) | "
        f"PLA={total_pla}g | ren={ren_s}s | total={summary['total_s']}s ==="
    )
    print(f"    HERO SHEET   -> {sheet_hero}")
    print(f"    DETAIL SHEET -> {sheet_detail}")
    return summary


def _layout_plates_256(
    items: Sequence[Dict[str, Any]],
    bed_min: float = 8.0,
    bed_max: float = 248.0,
    gap: float = 5.5,
) -> List[List[Tuple[Dict[str, Any], float, float]]]:
    """Pack items cleanly onto 1 (or 2 if oversized) 256x256 mm P2S plates with zero XY overlap."""
    ordered = sorted(items, key=lambda r: max(r["dims_mm"][0], r["dims_mm"][1]), reverse=True)
    plates: List[List[Tuple[Dict[str, Any], float, float, float, float]]] = []  # item, cx, cy, dx, dy

    for it in ordered:
        dx, dy = float(it["dims_mm"][0]), float(it["dims_mm"][1])
        placed = False
        for pl in plates:
            cand_ys = sorted({bed_min} | {oy + ody * 0.5 + gap for _, _, oy, _, ody in pl})
            for y0 in cand_ys:
                cy = y0 + dy * 0.5
                if cy + dy * 0.5 > bed_max:
                    continue
                cand_xs = sorted({bed_min} | {ox + odx * 0.5 + gap for _, ox, _, odx, _ in pl})
                for x0 in cand_xs:
                    cx = x0 + dx * 0.5
                    if cx + dx * 0.5 > bed_max:
                        continue
                    overlap = any(
                        abs(cx - ox) < 0.5 * (dx + odx) + gap - 0.1
                        and abs(cy - oy) < 0.5 * (dy + ody) + gap - 0.1
                        for _, ox, oy, odx, ody in pl
                    )
                    if not overlap:
                        pl.append((it, cx, cy, dx, dy))
                        placed = True
                        break
                if placed:
                    break
            if placed:
                break
        if not placed:
            plates.append([(it, bed_min + dx * 0.5, bed_min + dy * 0.5, dx, dy)])

    # Center each plate cleanly around (128, 128)
    centered: List[List[Tuple[Dict[str, Any], float, float]]] = []
    for pl in plates:
        min_x = min(cx - dx * 0.5 for _, cx, _, dx, _ in pl)
        max_x = max(cx + dx * 0.5 for _, cx, _, dx, _ in pl)
        min_y = min(cy - dy * 0.5 for _, _, cy, _, dy in pl)
        max_y = max(cy + dy * 0.5 for _, _, cy, _, dy in pl)
        sx = 128.0 - 0.5 * (min_x + max_x)
        sy = 128.0 - 0.5 * (min_y + max_y)
        centered.append([(it, round(cx + sx, 2), round(cy + sy, 2)) for it, cx, cy, _, _ in pl])
    return centered


def pack_big10_category_3mf(
    cat_id: str,
    round_id: str,
    *,
    color: str = "#7D8085",
    preset: str = "terrain_scatter_fine",
) -> Dict[str, Any]:
    """Pack a converged 10-piece Big-10 category into a verified Bambu Studio P2S `.3mf` + 3D Plate Audit."""
    root = get_big10_drive_root()
    sum_p = root / cat_id / round_id / "round_summary.json"
    summary = json.loads(sum_p.read_text(encoding="utf-8"))
    if not summary.get("all_passed"):
        raise RuntimeError(f"Cannot pack {cat_id} {round_id}: only {summary['passed_count']}/10 passed!")

    out_dir = root / "00_Print_Ready_Big10_P2S_3MFs"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_3mf = out_dir / f"{cat_id}_{summary['search_term']}_10pc_P2S.3mf"

    plates_layout = _layout_plates_256(summary["items"])
    ov = dict(pack_3mf.PLATE_PRESETS[preset])

    plates_spec = []
    for p_idx, pl in enumerate(plates_layout, 1):
        objs = [
            (Path(it["stl"]), f"{it['id']}_{it['slug']}", cx, cy, ov, 1, color)
            for it, cx, cy in pl
        ]
        plates_spec.append((
            f"Plate {p_idx} - {summary['cat_title']} ({len(objs)}pc)",
            color,
            1,
            objs,
        ))

    pack_3mf.pack_plates(
        plates_spec,
        filaments=[color],
        out_path=out_3mf,
        title=f"{summary['cat_title']} - 10pc Support-Free 28mm Pack",
        run_audit=False,
        project_overrides={"precise_outer_wall": "1"},
        quality="standard_020",
    )
    aud = plate_audit.audit_3mf(out_3mf, allow_pip=False, render_3d=True)
    if isinstance(aud, dict) and aud.get("failures"):
        raise RuntimeError(f"3MF Plate Audit FAILED for {out_3mf.name}: {aud['failures']}")
    print(f"  [PACKED & 3D-AUDITED] {out_3mf.name} ({len(plates_spec)} plate(s), 0 failures!)")
    return {
        "cat_id": cat_id,
        "search_term": summary["search_term"],
        "round": round_id,
        "n_plates": len(plates_spec),
        "3mf": str(out_3mf),
        "plate_audit_jpg": str(out_3mf.with_name(out_3mf.stem + "_PlateAudit_3D.jpg")),
        "audit_passed": True,
    }


__all__ = [
    "get_big10_drive_root",
    "pack_big10_category_3mf",
    "run_big10_category_round",
    "safe_embed_shield",
    "sha256_file",
]
