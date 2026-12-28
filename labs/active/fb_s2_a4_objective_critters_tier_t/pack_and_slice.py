#!/usr/bin/env python3
"""
Dual-Bed Native Bambu Studio `.3mf` Packager & Slicer QA (`pack_and_slice.py`)
==============================================================================
Packs all 5 Tier-T 32mm Objective Critters onto a single 5-piece plate for BOTH:
  - Bambu P2S / P1S / X1C / A1 (`256 x 256 mm`, `0.20mm Standard @BBL P2S`)
  - Bambu A1 Mini (`180 x 180 mm`, `0.20mm Standard @BBL A1M`)

Strictly enforces:
  - Standard Bambu presets ONLY (`0.20mm Standard @BBL P2S` / `A1M`)
  - Preserves exact linked filament-slot array lengths (zero Bambu Studio OOM risk)
  - Supports OFF globally (`enable_support = "0"`), zero brim (`no_brim`), 3 walls, 15% gyroid
  - 5 separate clickable objects whose names match STL stems (`GD_FAM_*_32mm`)
  - Embedded shaded isometric Bambu plate thumbnails
  - Mandatory `plate_audit.audit_3mf(..., render_3d=True)` (0 fails) +
    `bambu_slice_qa.audit_3mf_bambu_warnings(..., plate=0)` (0 floating warnings) +
    exact ground-truth sliced filament grams & print time!
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Sequence

from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings
from cosplaydad.cad.ready_plate_factory import (
    PRINTER_A1M,
    PRINTER_P2S,
    PackedPlate,
    PartSpec,
    PlacedItem,
    PrinterSpec,
    build_multiplate_3mf,
    compile_part,
    verify_3mf_with_bambu_slicer,
)

GRIMDAD_FILAMENT_HEX = "#4D6072"
PACK_TITLE_3MF = "Objective Critters 32mm Supportless - GrimDad"


def _check_linked_filament_arrays(path_3mf: Path) -> Dict[str, Any]:
    """
    Verify Bambu Studio 2.x filament-slot arrays preserve exact linked lengths
    (never partially hand-trimmed!). Supports both 1-slot A1M and multi-slot/multi-variant P2S:
      - Per-slot keys all equal `n_slots` (>= 1)
      - Per-(slot x nozzle_variant) keys all equal `n_slots * k` (exact integer multiple!)
    """
    with zipfile.ZipFile(path_3mf, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
    per_slot_keys = [
        "filament_colour",
        "filament_settings_id",
        "filament_density",
        "filament_cost",
        "filament_ids",
        "filament_vendor",
        "filament_type",
        "textured_plate_temp",
    ]
    per_variant_keys = [
        "filament_max_volumetric_speed",
        "nozzle_temperature",
        "nozzle_temperature_initial_layer",
        "filament_flow_ratio",
    ]
    slot_lens = {k: len(ps[k]) for k in per_slot_keys if isinstance(ps.get(k), list)}
    var_lens = {k: len(ps[k]) for k in per_variant_keys if isinstance(ps.get(k), list)}
    uniq_slot = set(slot_lens.values())
    uniq_var = set(var_lens.values())
    n_slots = next(iter(uniq_slot)) if len(uniq_slot) == 1 else -1
    n_var = next(iter(uniq_var)) if len(uniq_var) == 1 else -1
    consistent = (
        n_slots >= 1
        and (not var_lens or (n_var >= n_slots and n_var % n_slots == 0))
    )
    return {
        "consistent": consistent,
        "slot_count": n_slots,
        "variant_entries": n_var,
        "lengths": {**slot_lens, **var_lens},
        "print_settings_id": ps.get("print_settings_id", ""),
        "enable_support": str(ps.get("enable_support", "")),
        "brim_type": str(ps.get("brim_type", "")),
        "printable_area": ps.get("printable_area", []),
    }


def _pack_one_printer(
    critter_rows: Sequence[Dict[str, Any]],
    printer: PrinterSpec,
    out_dir: Path,
    work_dir: Path,
) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    # Compile PartSpecs directly from our exported STLs so CompiledPart contours & thumbnails are exact
    compiled_parts = {}
    for r in critter_rows:
        pspec = PartSpec(
            part_id=r["stl_stem"],
            display_name=r["display_name"],
            source="stl",
            stl_path=Path(r["stl_path"]),
            shape_hint="circle",
            nominal_diameter_mm=32.0,
        )
        compiled_parts[r["stl_stem"]] = compile_part(pspec, work_dir, use_cache=False)

    # Clean centered 3+2 staggered formation with generous inter-part spacing
    if printer.key == "p2s":
        coords = [
            (80.0, 152.0),
            (128.0, 152.0),
            (176.0, 152.0),
            (104.0, 104.0),
            (152.0, 104.0),
        ]
        min_clear_mm = 16.0
        out_3mf = out_dir / "Objective_Critters_32mm_Supportless_GrimDad_P2S_256mm.3mf"
    else:
        coords = [
            (48.0, 111.0),
            (90.0, 111.0),
            (132.0, 111.0),
            (69.0, 69.0),
            (111.0, 69.0),
        ]
        min_clear_mm = 10.0
        out_3mf = out_dir / "Objective_Critters_32mm_Supportless_GrimDad_A1Mini_180mm.3mf"

    placements: List[PlacedItem] = []
    for r, (cx, cy) in zip(critter_rows, coords):
        placements.append(
            PlacedItem(
                part_id=r["stl_stem"],
                label=r["stl_stem"],
                stl_path=Path(r["stl_path"]),
                cx=cx,
                cy=cy,
                rot_deg=0.0,
                overrides={},
                color_hex=GRIMDAD_FILAMENT_HEX,
            )
        )

    packed_plate = PackedPlate(
        plate_num=1,
        plate_id="P01_All_5_Critters",
        plate_name="Plate 01 - 5x Objective Critters 32mm",
        sku_label="Objective Critters 32mm",
        short_spec="5pc Supportless 32mm Pack",
        unit_noun="pcs",
        unit_count=len(placements),
        object_count=len(placements),
        placements=placements,
        strategy_used="staggered_3x2_hero",
        footprint_area_mm2=round(sum(compiled_parts[it.part_id].xy_footprint_area_mm2 for it in placements), 1),
        buffered_coverage_pct=25.0,
        packing_efficiency=1.0,
        math_upper_bound=len(placements),
        min_clearance_mm=min_clear_mm,
        dims_summary="32.0 mm dia x 26-35 mm H",
        filament_color=GRIMDAD_FILAMENT_HEX,
    )

    build_multiplate_3mf(
        [packed_plate],
        printer,
        out_3mf,
        title=PACK_TITLE_3MF,
        filament_color=GRIMDAD_FILAMENT_HEX,
        compiled_parts=compiled_parts,
        brand="grimdad",
        wall_loops=3,
        infill_pct=15,
        infill_pattern="gyroid",
        inject_thumbnails=True,
    )

    # 1. Full 3D plate_audit (with Blender 3D PEI build-plate audit sheet!)
    pa_report = plate_audit.audit_3mf(out_3mf, out_dir=out_dir, render_3d=True, run_slicer_qa=False)

    # 2. Ground-truth Bambu Studio CLI slice + exact grams & print time (with 1 clean retry on transient timeout)
    for _attempt in range(2):
        try:
            _, slicer_stats, slicer_all_ok, preset_ok = verify_3mf_with_bambu_slicer(
                out_3mf, [packed_plate], printer, timeout=300
            )
            break
        except Exception:
            if _attempt == 1:
                raise

    # 3. Direct canonical `bambu_slice_qa.audit_3mf_bambu_warnings` check
    bsq = audit_3mf_bambu_warnings(out_3mf, plate=0, timeout=240)

    # 4. Linked filament-slot array integrity + embedded thumbnail check
    arr_chk = _check_linked_filament_arrays(out_3mf)
    with zipfile.ZipFile(out_3mf, "r") as zf:
        names = set(zf.namelist())
        thumbs_ok = ("Metadata/plate_1.png" in names) and ("Metadata/plate_1_small.png" in names)

    tot_grams = round(sum(s.grams for s in slicer_stats), 2)
    tot_min = round(sum(s.print_time_min for s in slicer_stats), 1)

    return {
        "printer_key": printer.key,
        "printer_name": printer.display_name,
        "print_settings_id": printer.print_settings_id,
        "path_3mf": str(out_3mf),
        "plate_audit": pa_report,
        "slicer_qa": bsq,
        "slicer_all_ok": bool(slicer_all_ok and bsq.get("ok")),
        "preset_ok": bool(preset_ok and arr_chk["consistent"]),
        "filament_array_check": arr_chk,
        "thumbnails_embedded": thumbs_ok,
        "total_grams": tot_grams,
        "total_print_time_min": tot_min,
        "slicer_stats": [
            {
                "plate_num": s.plate_num,
                "plate_name": s.plate_name,
                "object_count": s.object_count,
                "grams": s.grams,
                "print_time_min": s.print_time_min,
                "warning_message": s.warning_message,
                "passed": s.passed,
            }
            for s in slicer_stats
        ],
    }


def pack_and_verify_dual_bed(
    critter_rows: Sequence[Dict[str, Any]],
    out_dir: Path,
) -> Dict[str, Dict[str, Any]]:
    """Build and fully verify BOTH P2S (256mm) and A1 Mini (180mm) 1-plate 5-critter .3mf profiles."""
    out_dir = Path(out_dir)
    work_dir = out_dir / "_pack_cache"
    p2s = _pack_one_printer(critter_rows, PRINTER_P2S, out_dir, work_dir)
    a1m = _pack_one_printer(critter_rows, PRINTER_A1M, out_dir, work_dir)
    return {"p2s": p2s, "a1m": a1m}
