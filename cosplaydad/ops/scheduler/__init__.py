"""
Zero-Idle Printer Scheduler, AMS Filament-Swap Minimizer & Telemetry Package
(`cosplaydad.ops.scheduler`)
"""

from cosplaydad.ops.scheduler.catalog_scanner import scan_catalog_snapshot
from cosplaydad.ops.scheduler.filament_engine import (
    CanonicalFilament,
    hex_to_canonical_filament,
    normalize_filament,
    normalize_spool_list,
    optimize_job_sequence_2opt_belady,
    plan_ams_swaps,
    unique_canonical_filaments,
)
from cosplaydad.ops.scheduler.idle_printer_scheduler import (
    WINDOW_PRESETS,
    IdlePrinterScheduler,
    TimeWindow,
    check_printer_constraints,
    format_finish_label,
    resolve_time_window,
)
from cosplaydad.ops.scheduler.schemas import (
    STANDARD_PRESET_A1M,
    STANDARD_PRESET_P2S,
    CalibrationSummary,
    FastWinItem,
    PlateSpec,
    PrintCandidate,
    PrinterSpec,
    PrintRecommendation,
    QueueSnapshot,
    SpoolSwapPlan,
    WeekendSchedule,
    WeekendSlot,
    default_printer_fleet,
    extract_mw_number,
    is_velvetcaliper_model,
)
from cosplaydad.ops.scheduler.state_ledger import (
    SchedulerStateStore,
    default_state_dir,
    parse_fit_note,
)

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
    "normalize_filament",
    "normalize_spool_list",
    "optimize_job_sequence_2opt_belady",
    "parse_fit_note",
    "plan_ams_swaps",
    "resolve_time_window",
    "scan_catalog_snapshot",
    "unique_canonical_filaments",
]
