#!/usr/bin/env python3
"""
Zero-Idle Printer Scheduler Public Facade (`cosplaydad.ops.idle_printer_scheduler`)
===================================================================================
Canonical top-level module exporting the full Zero-Idle Printer Scheduler,
AMS 4-Slot Swap Minimizer, Print-Back Calibration Ledger, and `cd3d next-print` /
`cd3d queue` CLI entrypoint, wired directly to `cosplaydad.ops.print_roi_scorer`.
"""

from __future__ import annotations

from cosplaydad.ops.scheduler import (  # noqa: F401
    STANDARD_PRESET_A1M,
    STANDARD_PRESET_P2S,
    WINDOW_PRESETS,
    CalibrationSummary,
    CanonicalFilament,
    FastWinItem,
    IdlePrinterScheduler,
    PlateSpec,
    PrintCandidate,
    PrinterSpec,
    PrintRecommendation,
    QueueSnapshot,
    SchedulerStateStore,
    SpoolSwapPlan,
    TimeWindow,
    WeekendSchedule,
    WeekendSlot,
    check_printer_constraints,
    default_printer_fleet,
    default_state_dir,
    extract_mw_number,
    format_finish_label,
    hex_to_canonical_filament,
    is_velvetcaliper_model,
    normalize_filament,
    normalize_spool_list,
    optimize_job_sequence_2opt_belady,
    parse_fit_note,
    plan_ams_swaps,
    resolve_time_window,
    scan_catalog_snapshot,
    unique_canonical_filaments,
)
from cosplaydad.ops.scheduler.next_print_cli import main  # noqa: F401

__all__ = [
    "CalibrationSummary",
    "CanonicalFilament",
    "FastWinItem",
    "IdlePrinterScheduler",
    "PlateSpec",
    "PrintCandidate",
    "PrintRecommendation",
    "PrinterSpec",
    "QueueSnapshot",
    "STANDARD_PRESET_A1M",
    "STANDARD_PRESET_P2S",
    "SchedulerStateStore",
    "SpoolSwapPlan",
    "TimeWindow",
    "WINDOW_PRESETS",
    "WeekendSchedule",
    "WeekendSlot",
    "check_printer_constraints",
    "default_printer_fleet",
    "default_state_dir",
    "extract_mw_number",
    "format_finish_label",
    "hex_to_canonical_filament",
    "is_velvetcaliper_model",
    "main",
    "normalize_filament",
    "normalize_spool_list",
    "optimize_job_sequence_2opt_belady",
    "parse_fit_note",
    "plan_ams_swaps",
    "resolve_time_window",
    "scan_catalog_snapshot",
    "unique_canonical_filaments",
]

if __name__ == "__main__":
    raise SystemExit(main())
