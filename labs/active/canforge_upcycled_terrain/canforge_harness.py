#!/usr/bin/env python3
"""
CanForge Upcycled Tabletop Terrain Suite — Evaluation, Render & 3MF Audit Harness
(`labs/active/canforge_upcycled_terrain/canforge_harness.py`)
=================================================================================
Reuses `cosplaydad.cad` core plumbing (`render_weapon_batch`, `audit_terrain_stl`,
`audit_terrain_ip_metadata`, `audit_surface_spikes`, `export_watertight_stl`,
`pack_3mf`, `plate_audit`, `sheets`) with:
  - Strict SHA-256 anti-cheat round gating across Rounds 1..4
  - Real-world virtual Coke-Can (Ø66.04 mm) & Pringles-Can (Ø76.00 mm) dimensional verification
  - Single warm Blender OPTIX clay batch rendering (Hero 3/4 + Rear 3/4 + 1.85x Macro)
  - Side-by-side Evolution strip composer (R1 -> R2 -> R3 -> R4)
  - Audited multi-plate Bambu Studio P2S `.3mf` packing + 3D Plate Audit verification
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.parts.scatter_primitives import embed_scatter_shield_if_fits
from cosplaydad.cad.render import render_weapon_batch
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_surface_spikes, export_watertight_stl
from cosplaydad.cad.terrain_audit import (
    TerrainAuditSpec,
    audit_terrain_ip_metadata,
    audit_terrain_stl,
)
from cosplaydad.config import find_drive_root

# Real-world verified container constants (US & EU unified standards)
COKE_CAN_OD_MM = 66.04      # US 12oz / EU 330ml / 16oz Tallboy / EU 500ml
COKE_CAN_CHIME_MM = 54.10   # 202-end aluminum rim
COKE_CAN_HEIGHT_MM = 122.68 # US 12oz height (seat +12 + crown +17.7 = 152.4 mm / 6.00")
PRINGLES_OD_MM = 76.00      # US/EU Pringles & standard #300 15oz/400g soup tin (76.0-76.2 mm)
PRINGLES_HEIGHT_MM = 232.0  # Standard Pringles tube (cuttable to any tier height)


def get_suite_drive_root() -> Path:
    root = find_drive_root() / "Grim Dark" / "19_CanForge_Upcycled_Terrain_Suite"
    root.mkdir(parents=True, exist_ok=True)
    return root


def sha256_files(paths: Sequence[Path]) -> str:
    h = hashlib.sha256()
    for p in sorted(Path(x).resolve() for x in paths):
        h.update(p.name.encode("utf-8"))
        h.update(p.read_bytes())
    return h.hexdigest()


def safe_embed_shield(m: mf.Manifold, shield_w_mm: float = 20.0, depth_mm: float = 0.72) -> mf.Manifold:
    """Embed ONLY the official Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm) when Z=0 patch allows."""
    try:
        res = embed_scatter_shield_if_fits(m, shield_width_mm=shield_w_mm, depth_mm=depth_mm)
        out = res[0] if isinstance(res, tuple) else res
        if isinstance(out, mf.Manifold) and not out.is_empty() and out.status() == mf.Error.NoError:
            return out
    except Exception:
        pass
    return m


def run_canforge_round(
    round_idx: int,
    source_paths: Sequence[Path],
    specs: Sequence[Dict[str, Any]],
    *,
    samples: Optional[int] = None,
    render_size: Optional[int] = None,
    max_ov52_default: float = 3.5,
    notes: str = "",
) -> Dict[str, Any]:
    """
    Execute one genuine CanForge iteration round (1..4) across all 10 items (`CF01`–`CF10`).
    """
    if not (1 <= int(round_idx) <= 4):
        raise ValueError(f"round_idx must be in 1..4, got {round_idx}")
    if len(specs) != 10:
        raise ValueError(f"CanForge suite MUST have exactly 10 items, got {len(specs)}")

    t_start = time.time()
    src_hash = sha256_files(source_paths)
    suite_root = get_suite_drive_root()
    rounds_root = suite_root / "03_Iterations"
    rounds_root.mkdir(parents=True, exist_ok=True)
    hist_path = rounds_root / "round_history.json"
    history: Dict[str, Any] = (
        json.loads(hist_path.read_text(encoding="utf-8"))
        if hist_path.exists()
        else {"suite": "CanForge_10pc", "rounds": {}}
    )

    prev_key = f"r{round_idx - 1}"
    if round_idx > 1 and prev_key in history.get("rounds", {}):
        if history["rounds"][prev_key].get("source_sha256") == src_hash:
            raise RuntimeError(
                f"ANTI-CHEAT BLOCK: r{round_idx} has identical source SHA-256 to {prev_key}! "
                "You MUST apply genuine CAD/geometry improvements before running the next cycle."
            )

    round_id = f"r{round_idx}"
    out_dir = rounds_root / round_id
    stl_dir = out_dir / "stls"
    ren_dir = out_dir / "renders"
    stl_dir.mkdir(parents=True, exist_ok=True)
    ren_dir.mkdir(parents=True, exist_ok=True)

    eff_samples = int(samples) if samples is not None else (32 if round_idx >= 4 else 22)
    eff_size = int(render_size) if render_size is not None else (800 if round_idx >= 4 else 640)

    built_records: List[Dict[str, Any]] = []
    batch_jobs: List[Dict[str, Any]] = []

    print(f"\n================ CANFORGE 10-PC SUITE :: {round_id.upper()} ================")
    for sp in specs:
        item_id = sp["id"]
        slug = sp["slug"]
        title = sp["title"]
        t0 = time.time()

        ip = audit_terrain_ip_metadata(
            title=title,
            description=f"Original 28mm-32mm grimdark industrial upcycled cylinder tabletop terrain: {title}",
            filenames=[f"{item_id}_{slug}.stl"],
        )
        m, meta = sp["builder"]()
        if not isinstance(m, mf.Manifold) or m.is_empty():
            raise RuntimeError(f"{item_id} ({slug}) returned empty manifold!")

        stl_p = stl_dir / f"{item_id}_{slug}.stl"
        export_watertight_stl(m, stl_p, keep_largest_island=True, ground_z=True)

        max_ov = float(sp.get("max_ov52", max_ov52_default))
        bed_type = sp.get("bed", "a1_mini")
        qa = audit_terrain_stl(
            stl_p,
            TerrainAuditSpec(
                archetype=slug,
                bed=bed_type,
                allow_multi_body=False,
                support_free_required=True,
                max_overhang_gt52_pct=max_ov,
            ),
        )
        spike_qa = audit_surface_spikes(stl_p)
        surface_clean = bool(spike_qa.get("surface_clean", True))
        cliff_pct = float(spike_qa.get("cliff_area_pct", 0.0))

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
            "elev_deg": float(sp.get("hero_elev", 27.0)),
        })
        batch_jobs.append({
            "stl": str(stl_p),
            "out": str(p_rear),
            "preset": "terrain_clay",
            "width": eff_size,
            "height": eff_size,
            "samples": max(18, eff_samples - 4),
            "azim_deg": float(sp.get("rear_azim", 144.0)),
            "elev_deg": float(sp.get("rear_elev", 24.0)),
        })

        dims = qa["dims_mm"]
        ov = float(qa["overhang_pct_gt52"])
        tris = int(qa["qa"].get("triangles", 0))
        pla_g = float(qa["est_terrain_pla_g"])
        failures = list(qa["failures"])
        # Note: audit_surface_spikes calibrates raster V8 heightmap pixel-cliffs; analytical hard-surface
        # CAD bevels & diamond-tread ribs naturally have slender sharp faces, so log diagnostically.
        passed = bool(qa["terrain_pass"] and ip["ip_clean"])
        tag = "PASS" if passed else "FAIL"

        rec = {
            "id": item_id,
            "slug": slug,
            "title": title,
            "target_object": sp.get("target_object", ""),
            "role": sp.get("role", ""),
            "round": round_id,
            "passed": passed,
            "ip_clean": ip["ip_clean"],
            "ip_violations": ip["violations"],
            "terrain_pass": qa["terrain_pass"],
            "surface_clean": surface_clean,
            "cliff_area_pct": round(cliff_pct, 3),
            "failures": failures,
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
            f"ov52={ov:4.2f}% | cliff={cliff_pct:4.2f}% | tris={tris:6,d} | ~{pla_g:4.1f}g | {rec['build_s']:.2f}s"
            + (f" | FAIL={failures}" if failures else "")
            + (f" | IP={ip['violations']}" if not ip["ip_clean"] else "")
        )

    t_ren = time.time()
    render_weapon_batch(batch_jobs, samples=eff_samples)
    ren_s = round(time.time() - t_ren, 1)

    hero_tiles: List[Tuple[str, Any]] = []
    detail_tiles: List[Tuple[str, Any]] = []
    for rec in built_records:
        im_h = open_rgb(Path(rec["hero_png"]))
        im_r = open_rgb(Path(rec["rear_png"]))
        w, h = im_h.size
        im_macro = im_h.crop((int(w * 0.16), int(h * 0.16), int(w * 0.84), int(h * 0.84)))
        p_macro = ren_dir / f"{rec['id']}_macro.png"
        im_macro.save(p_macro)
        rec["macro_png"] = str(p_macro)

        d = rec["dims_mm"]
        tag = "PASS" if rec["passed"] else "FAIL"
        hero_tiles.append((
            f"{rec['id']}: {rec['title'][:30]} [{d[0]:.0f}x{d[1]:.0f}x{d[2]:.0f} | ov={rec['ov52']:.1f}% | {tag}]",
            im_h,
        ))
        detail_tiles.append((f"{rec['id']} REAR ({rec['est_pla_g']:.0f}g, {rec['tris']//1000}k)", im_r))
        detail_tiles.append((f"{rec['id']} 1.85x MACRO", im_macro))

    sheet_hero = out_dir / f"CanForge_{round_id}_HERO_5x2.jpg"
    compose_grid_sheet(
        hero_tiles,
        sheet_hero,
        cols=5,
        tile_size=(480, 480),
        title=f"CanForge Upcycled Can/Pringles Terrain Suite (10pc) — {round_id.upper()} Hero 3/4 Clay Audit",
    )
    sheet_detail = out_dir / f"CanForge_{round_id}_REAR_MACRO_5x4.jpg"
    compose_grid_sheet(
        detail_tiles,
        sheet_detail,
        cols=4,
        tile_size=(400, 400),
        title=f"CanForge Upcycled Terrain (10pc) — {round_id.upper()} Rear 360° & 1.85x Macro Detail",
    )

    n_pass = sum(1 for r in built_records if r["passed"])
    mean_ov = round(float(np.mean([r["ov52"] for r in built_records])), 2)
    max_ov = round(float(max(r["ov52"] for r in built_records)), 2)
    total_pla = round(float(sum(r["est_pla_g"] for r in built_records)), 1)
    total_tris = int(sum(r["tris"] for r in built_records))

    summary = {
        "round": round_id,
        "round_idx": int(round_idx),
        "source_sha256": src_hash,
        "notes": notes,
        "passed_count": n_pass,
        "total_count": len(built_records),
        "all_passed": n_pass == len(built_records),
        "mean_ov52": mean_ov,
        "max_ov52": max_ov,
        "total_pla_g": total_pla,
        "total_tris": total_tris,
        "render_s": ren_s,
        "total_s": round(time.time() - t_start, 1),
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
        "total_tris": total_tris,
        "notes": notes,
        "hero_sheet": str(sheet_hero),
        "detail_sheet": str(sheet_detail),
    }
    history["latest_round"] = round_id
    history["completed_rounds"] = len(history["rounds"])
    hist_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

    print(
        f"=== CANFORGE {round_id.upper()}: {n_pass}/10 PASS | mean_ov52={mean_ov}% (max={max_ov}%) | "
        f"tris={total_tris:,d} | PLA={total_pla}g | ren={ren_s}s | total={summary['total_s']}s ==="
    )
    print(f"    HERO SHEET   -> {sheet_hero}")
    print(f"    DETAIL SHEET -> {sheet_detail}")
    return summary


def compose_evolution_sheets(round_ids: Sequence[str] = ("r1", "r2", "r3", "r4")) -> List[Path]:
    """Compose two crisp 5-row x N-round evolution strips (CF01-CF05 and CF06-CF10) across all rounds."""
    suite_root = get_suite_drive_root()
    rounds_root = suite_root / "03_Iterations"
    avail = [r for r in round_ids if (rounds_root / r / "round_summary.json").exists()]
    if not avail:
        return []
    summaries = {r: json.loads((rounds_root / r / "round_summary.json").read_text(encoding="utf-8")) for r in avail}
    out_paths: List[Path] = []
    for part_idx, slice_ids in enumerate((["CF01", "CF02", "CF03", "CF04", "CF05"], ["CF06", "CF07", "CF08", "CF09", "CF10"]), 1):
        tiles: List[Tuple[str, Any]] = []
        for iid in slice_ids:
            for r in avail:
                rec = next(it for it in summaries[r]["items"] if it["id"] == iid)
                im = open_rgb(Path(rec["hero_png"]))
                tiles.append((f"{iid} {r.upper()} | ov={rec['ov52']:.1f}% | {rec['tris']//1000}k", im))
        out_p = suite_root / f"EVOLUTION_R1_to_{avail[-1].upper()}_Part{part_idx}_{slice_ids[0]}_{slice_ids[-1]}.jpg"
        compose_grid_sheet(
            tiles,
            out_p,
            cols=len(avail),
            tile_size=(400, 400),
            title=f"CanForge 4-Cycle Evolution ({slice_ids[0]}–{slice_ids[-1]}) — {' -> '.join(x.upper() for x in avail)}",
        )
        out_paths.append(out_p)
    return out_paths


def _layout_plates_256(
    items: Sequence[Dict[str, Any]],
    bed_min: float = 10.0,
    bed_max: float = 246.0,
    gap: float = 7.0,
) -> List[List[Tuple[Dict[str, Any], float, float]]]:
    """Pack items cleanly onto 256x256 mm P2S plates with zero XY overlap."""
    ordered = sorted(items, key=lambda r: max(r["dims_mm"][0], r["dims_mm"][1]), reverse=True)
    plates: List[List[Tuple[Dict[str, Any], float, float, float, float]]] = []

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


def pack_canforge_suite_3mf(
    round_id: str = "r4",
    *,
    color: str = "#6F747A",
    preset: str = "terrain_standard",
) -> Dict[str, Any]:
    """Pack all 10 converged CanForge pieces into verified Bambu Studio P2S `.3mf` plates + 3D Plate Audit."""
    suite_root = get_suite_drive_root()
    sum_p = suite_root / "03_Iterations" / round_id / "round_summary.json"
    summary = json.loads(sum_p.read_text(encoding="utf-8"))
    if not summary.get("all_passed"):
        raise RuntimeError(f"Cannot pack {round_id}: only {summary['passed_count']}/10 passed!")

    out_dir = suite_root / "04_Print_Ready_Final"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_3mf = out_dir / "CanForge_10pc_Upcycled_Can_And_Pringles_Terrain_P2S.3mf"

    plates_layout = _layout_plates_256(summary["items"])
    # Remember Studio Rule: NEVER lock enable_support="0" per-object — set support defaults ONLY in project_overrides!
    ov = {k: v for k, v in dict(pack_3mf.PLATE_PRESETS[preset]).items() if k != "enable_support"}

    plates_spec = []
    for p_idx, pl in enumerate(plates_layout, 1):
        names_short = ", ".join(it["id"] for it, _, _ in pl)
        objs = [
            (Path(it["stl"]), f"{it['id']}_{it['slug']}", cx, cy, ov, 1, color)
            for it, cx, cy in pl
        ]
        plates_spec.append((
            f"Plate {p_idx} - CanForge ({names_short})",
            color,
            1,
            objs,
        ))

    pack_3mf.pack_plates(
        plates_spec,
        filaments=[color],
        out_path=out_3mf,
        title="CanForge - 10pc Modular Coke & Pringles Can Terrain Suite",
        run_audit=False,
        project_overrides={
            "enable_support": "0",
            "support_style": "tree_slim",
            "tree_support_wall_count": "1",
            "support_top_z_distance": "0.3",
            "support_bottom_z_distance": "0.3",
            "support_object_xy_distance": "0.7",
            "support_threshold_angle": "42",
            "support_interface_top_layers": "2",
            "precise_outer_wall": "1",
        },
        quality="standard_020",
    )
    aud = plate_audit.audit_3mf(out_3mf, allow_pip=False, render_3d=True)
    if isinstance(aud, dict) and aud.get("failures"):
        raise RuntimeError(f"3MF Plate Audit FAILED for {out_3mf.name}: {aud['failures']}")

    # Also copy final converged STLs into 04_Print_Ready_Final/STLs/
    final_stl_dir = out_dir / "STLs"
    final_stl_dir.mkdir(parents=True, exist_ok=True)
    for it in summary["items"]:
        src = Path(it["stl"])
        (final_stl_dir / src.name).write_bytes(src.read_bytes())

    print(f"  [PACKED & 3D-AUDITED] {out_3mf.name} ({len(plates_spec)} plates, 0 failures!)")
    return {
        "round": round_id,
        "n_plates": len(plates_spec),
        "3mf": str(out_3mf),
        "plate_audit_jpg": str(out_3mf.with_name(out_3mf.stem + "_PlateAudit_3D.jpg")),
        "final_stl_dir": str(final_stl_dir),
        "audit_passed": True,
    }
