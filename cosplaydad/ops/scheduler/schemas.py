"""
Decoupled Data Contracts for Zero-Idle Printer Scheduler (`schemas.py`)
=======================================================================
Provides clean, zero-coupling JSON/dataclass schemas (`PrintCandidate`,
`PlateSpec`, `PrinterSpec`, `QueueSnapshot`, `PrintRecommendation`,
`WeekendSchedule`, `CalibrationSummary`) so `idle_printer_scheduler.py` can:

  1. Ingest `fb_s1_04_print_roi_scorer` JSON output directly (with resilient
     field-alias normalization across versions), OR
  2. Fall back cleanly to scanning `catalog_master.json` directly on its own.

All Drive paths are strictly READ-ONLY metadata references.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_MW_NUM_RE = re.compile(r"^MW_(\d+)(?:AL|A)?(?:_|$)", re.IGNORECASE)

# Standard Bambu presets (Studio Guardrail: Standard Bambu Presets ONLY)
STANDARD_PRESET_P2S = "0.20mm Standard @BBL P2S"
STANDARD_PRESET_A1M = "0.20mm Standard @BBL A1M"


def extract_mw_number(model_id: str) -> Optional[int]:
    m = _MW_NUM_RE.match(str(model_id or "").strip())
    return int(m.group(1)) if m else None


def is_velvetcaliper_model(
    model_id: str,
    series_band: str = "",
    tags: Sequence[str] = (),
    brand: str = "",
) -> bool:
    """
    Studio Standing Firewall: MW_100–MW_117 cosplay accessories belong to
    Nora (`VelvetCaliper`) for paid Cults3D release and MUST stay separated
    from default public CosplayDad3D/GrimDad schedules unless explicitly opted in.
    """
    low_id = str(model_id or "").lower()
    low_brand = str(brand or "").lower()
    if "velvetcaliper" in low_id or "velvetcaliper" in low_brand:
        return True
    if any("velvetcaliper" in str(t).lower() for t in (tags or ())):
        return True
    num = extract_mw_number(model_id)
    if num is not None and 100 <= num <= 117:
        return True
    # Only treat franchise_collection as VelvetCaliper when in MW_100..117 or unspecified MW
    if series_band == "franchise_collection" and (num is None or 100 <= num <= 117):
        return True
    return False


@dataclass
class PlateSpec:
    """Geometry, filament, and time profile of one printable build plate inside a .3mf."""

    plate_id: int
    name: str = ""
    est_hours: float = 0.0
    est_grams: float = 0.0
    max_obj_dims_mm: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    plate_footprint_mm: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    object_count: int = 1
    enable_support: bool = False
    brim_width_mm: float = 0.0
    filaments: List[str] = field(default_factory=list)
    filament_hexes: List[str] = field(default_factory=list)
    simultaneous_colors: int = 1
    layer_height_mm: float = 0.20

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["max_obj_dims_mm"] = [round(float(x), 2) for x in self.max_obj_dims_mm]
        d["plate_footprint_mm"] = [round(float(x), 2) for x in self.plate_footprint_mm]
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PlateSpec":
        md = data.get("max_obj_dims_mm") or (0.0, 0.0, 0.0)
        pf = data.get("plate_footprint_mm") or md
        return cls(
            plate_id=int(data.get("plate_id", 1)),
            name=str(data.get("name", "")),
            est_hours=float(data.get("est_hours", 0.0) or 0.0),
            est_grams=float(data.get("est_grams", 0.0) or 0.0),
            max_obj_dims_mm=(float(md[0]), float(md[1]), float(md[2])),
            plate_footprint_mm=(float(pf[0]), float(pf[1]), float(pf[2])),
            object_count=int(data.get("object_count", 1) or 1),
            enable_support=bool(data.get("enable_support", False)),
            brim_width_mm=float(data.get("brim_width_mm", 0.0) or 0.0),
            filaments=[str(x) for x in (data.get("filaments") or [])],
            filament_hexes=[str(x) for x in (data.get("filament_hexes") or [])],
            simultaneous_colors=max(1, int(data.get("simultaneous_colors", 1) or 1)),
            layer_height_mm=float(data.get("layer_height_mm", 0.20) or 0.20),
        )


@dataclass
class PrintCandidate:
    """
    Canonical scheduler candidate representing either an unprinted .3mf model
    or an already-printed fast-win model. Decoupled from `print_roi_scorer`
    so either ROI scorer JSON or direct `catalog_master.json` populates it.
    """

    model_id: str
    code: str
    title: str
    stage: str
    series_band: str = "hero_cosplay"
    roi_score: float = 50.0
    roi_source: str = "catalog_heuristic"  # "print_roi_scorer" | "catalog_heuristic"
    roi_rationale: str = ""

    # Paths (read-only metadata)
    drive_rel_path: str = ""
    tmf_path: str = ""
    all_tmf_paths: List[str] = field(default_factory=list)

    # Print time & material estimates (base uncalibrated)
    est_hours: float = 3.0
    est_grams: float = 100.0
    time_source: str = "heuristic"  # "slice_info" | "mesh_physics" | "listing_bom" | "roi_scorer" | "heuristic"
    plate_count: int = 1
    plates: List[PlateSpec] = field(default_factory=list)

    # Filament requirements (canonical workshop labels, e.g. "PLA Matte Black")
    filaments: List[str] = field(default_factory=lambda: ["PLA Matte Black"])
    filament_hexes: List[str] = field(default_factory=list)
    material_family: str = "PLA"  # "PLA" | "PETG" | "ABS" | "ASA" | "TPU"
    simultaneous_colors: int = 1

    # Geometry & printer constraints
    max_obj_dims_mm: Tuple[float, float, float] = (120.0, 120.0, 80.0)
    plate_footprint_mm: Tuple[float, float, float] = (120.0, 120.0, 80.0)
    brim_width_mm: float = 0.0
    profile_printer_model: str = "Bambu Lab P2S"
    profile_bed_mm: Tuple[float, float, float] = (256.0, 256.0, 256.0)
    requires_enclosure: bool = False
    supports_enabled: bool = False
    geometry_verified: bool = False

    # Catalog & studio flags
    printed: bool = False
    has_ready: bool = False
    has_primed: bool = False
    real_photos: int = 0
    profiles_3mf: int = 0
    stls: int = 0
    stl_locked: bool = False
    is_velvetcaliper: bool = False
    tags: List[str] = field(default_factory=list)

    def runnable_hours(self, whole_kit: bool = False) -> float:
        """
        Return the duration of the next runnable job:
        - Single-plate kit or whole_kit=True -> full est_hours.
        - Multi-plate kit with plate durations -> Plate 1 duration (or max/next plate),
          while still exposing full `est_hours` for total kit planning.
        """
        if whole_kit or not self.plates or len(self.plates) <= 1:
            return max(0.1, float(self.est_hours))
        p0 = float(self.plates[0].est_hours or 0.0)
        return max(0.1, p0 if p0 > 0 else float(self.est_hours) / max(1, len(self.plates)))

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["max_obj_dims_mm"] = [round(float(x), 2) for x in self.max_obj_dims_mm]
        d["plate_footprint_mm"] = [round(float(x), 2) for x in self.plate_footprint_mm]
        d["profile_bed_mm"] = [round(float(x), 2) for x in self.profile_bed_mm]
        d["plates"] = [p.to_dict() for p in self.plates]
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PrintCandidate":
        """Resilient constructor supporting native schema AND external print_roi_scorer aliases."""
        model_id = str(
            data.get("model_id")
            or data.get("id")
            or data.get("folder")
            or data.get("name")
            or ""
        ).strip()
        code = str(data.get("code") or "").strip()
        if not code:
            num = extract_mw_number(model_id)
            code = f"MW_{num}" if num is not None else model_id

        title = str(data.get("title") or data.get("display_name") or model_id.replace("_", " ")).strip()
        stage = str(data.get("stage") or "needs_emberstage").strip()
        series_band = str(data.get("series_band") or data.get("band") or "hero_cosplay").strip()

        raw_roi = (
            data.get("roi_score")
            if data.get("roi_score") is not None
            else data.get("total_score")
            if data.get("total_score") is not None
            else data.get("score")
            if data.get("score") is not None
            else data.get("priority_score")
        )
        if raw_roi is not None:
            roi_score = float(raw_roi)
        elif data.get("demand_score") is not None or data.get("roi_per_hour") is not None:
            dem = float(data.get("demand_score") or 30.0)
            rph = float(data.get("roi_per_hour") or 0.0)
            is_pr = bool(data.get("printed", stage in ("ready_to_upload", "five_yard_line")))
            if is_pr:
                mins_live = float(data.get("est_minutes_to_live") or 30.0)
                roi_score = round(min(99.5, 62.0 + 0.35 * dem + max(0.0, (60.0 - mins_live) * 0.25)), 2)
            else:
                a1_bonus = 7.0 if data.get("fits_a1_mini") else 0.0
                roi_score = round(min(99.0, max(15.0, 0.55 * dem + 1.15 * min(40.0, rph) + a1_bonus)), 2)
        else:
            roi_score = 50.0

        est_hours = float(
            data.get("est_hours")
            or data.get("estimated_hours")
            or data.get("print_hours")
            or data.get("est_print_hours")
            or 3.0
        )
        est_grams = float(
            data.get("est_grams")
            or data.get("estimated_grams")
            or data.get("est_filament_g")
            or data.get("pla_g")
            or data.get("filament_grams")
            or max(20.0, est_hours * 32.0)
        )

        raw_fils = (
            data.get("filaments")
            or data.get("filament_colors_or_materials")
            or data.get("filament_palettes")
            or data.get("spools")
            or data.get("required_spools")
            or []
        )
        if isinstance(raw_fils, str):
            raw_fils = [x.strip() for x in raw_fils.split(",") if x.strip()]
        filaments = [str(x).strip() for x in raw_fils if str(x).strip()] or ["PLA Matte Black"]

        raw_dims = (
            data.get("max_obj_dims_mm")
            or data.get("bbox_mm")
            or data.get("dimensions_mm")
            or data.get("dims_mm")
            or (120.0, 120.0, 80.0)
        )
        if isinstance(raw_dims, dict):
            dims_t = (
                float(raw_dims.get("x", 120.0)),
                float(raw_dims.get("y", 120.0)),
                float(raw_dims.get("z", 80.0)),
            )
        else:
            dims_t = (float(raw_dims[0]), float(raw_dims[1]), float(raw_dims[2]))

        raw_fp = data.get("plate_footprint_mm") or dims_t
        fp_t = (float(raw_fp[0]), float(raw_fp[1]), float(raw_fp[2]))

        raw_bed = data.get("profile_bed_mm") or (256.0, 256.0, 256.0)
        bed_t = (float(raw_bed[0]), float(raw_bed[1]), float(raw_bed[2]))

        plates = [
            PlateSpec.from_dict(p) if isinstance(p, dict) else p
            for p in (data.get("plates") or [])
        ]
        plate_count = max(1, int(data.get("plate_count") or len(plates) or 1))
        tags = [str(t) for t in (data.get("tags") or [])]

        vc = bool(
            data.get("is_velvetcaliper")
            or is_velvetcaliper_model(model_id, series_band, tags, str(data.get("brand") or ""))
        )

        mat_fam = str(data.get("material_family") or data.get("material") or "PLA").upper()
        req_enc = bool(data.get("requires_enclosure") or mat_fam in ("ABS", "ASA", "PC", "PA", "NYLON"))

        return cls(
            model_id=model_id,
            code=code,
            title=title,
            stage=stage,
            series_band=series_band,
            roi_score=roi_score,
            roi_source=str(data.get("roi_source") or "print_roi_scorer"),
            roi_rationale=str(data.get("roi_rationale") or data.get("why_it_won") or data.get("rationale") or ""),
            drive_rel_path=str(data.get("drive_rel_path") or ""),
            tmf_path=str(
                data.get("tmf_path")
                or data.get("profile_3mf")
                or data.get("file_3mf")
                or (data.get("primary_print_file") if str(data.get("primary_print_file") or "").lower().endswith(".3mf") else "")
                or ""
            ),
            all_tmf_paths=[str(p) for p in (data.get("all_tmf_paths") or [])],
            est_hours=est_hours,
            est_grams=est_grams,
            time_source=str(data.get("time_source") or "roi_scorer"),
            plate_count=plate_count,
            plates=plates,
            filaments=filaments,
            filament_hexes=[str(h) for h in (data.get("filament_hexes") or [])],
            material_family=mat_fam,
            simultaneous_colors=max(
                1,
                int(data.get("simultaneous_colors") or min(4, len(filaments)) or 1),
            ),
            max_obj_dims_mm=dims_t,
            plate_footprint_mm=fp_t,
            brim_width_mm=float(data.get("brim_width_mm", 0.0) or 0.0),
            profile_printer_model=str(data.get("profile_printer_model") or "Bambu Lab P2S"),
            profile_bed_mm=bed_t,
            requires_enclosure=req_enc,
            supports_enabled=bool(data.get("supports_enabled", False)),
            geometry_verified=bool(data.get("geometry_verified", False)),
            printed=bool(data.get("printed", stage in ("ready_to_upload", "five_yard_line", "published"))),
            has_ready=bool(data.get("has_ready", stage == "ready_to_upload")),
            has_primed=bool(data.get("has_primed", False)),
            real_photos=int(data.get("real_photos") if data.get("real_photos") is not None else (data.get("real_photo_count") or 0)),
            profiles_3mf=int(data.get("profiles_3mf", 1 if data.get("tmf_path") else 0) or 0),
            stls=int(data.get("stls", 0) or 0),
            stl_locked=bool(data.get("stl_locked", False)),
            is_velvetcaliper=vc,
            tags=tags,
        )


@dataclass
class PrinterSpec:
    """Physical capabilities, standard preset, and currently loaded AMS spools of a printer."""

    printer_id: str
    display_name: str
    bed_mm: Tuple[float, float, float]
    ams_slots: int = 4
    loaded_spools: List[str] = field(default_factory=list)
    standard_preset: str = STANDARD_PRESET_P2S
    speed_multiplier: float = 1.0  # Relative print duration multiplier vs Bambu P2S baseline
    enclosed: bool = True
    supported_materials: List[str] = field(default_factory=lambda: ["PLA", "PETG", "TPU", "ABS", "ASA"])
    enabled: bool = True

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["bed_mm"] = [float(x) for x in self.bed_mm]
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PrinterSpec":
        bed = data.get("bed_mm") or (256.0, 256.0, 256.0)
        return cls(
            printer_id=str(data["printer_id"]).strip().lower(),
            display_name=str(data.get("display_name") or data["printer_id"]),
            bed_mm=(float(bed[0]), float(bed[1]), float(bed[2])),
            ams_slots=max(1, int(data.get("ams_slots", 4))),
            loaded_spools=[str(s) for s in (data.get("loaded_spools") or [])],
            standard_preset=str(data.get("standard_preset") or STANDARD_PRESET_P2S),
            speed_multiplier=float(data.get("speed_multiplier", 1.0) or 1.0),
            enclosed=bool(data.get("enclosed", True)),
            supported_materials=[str(m).upper() for m in (data.get("supported_materials") or ["PLA", "PETG"])],
            enabled=bool(data.get("enabled", True)),
        )


def default_printer_fleet() -> Dict[str, PrinterSpec]:
    """Default @CosplayDad3D workshop fleet: Bambu P2S (256mm) + A1 Mini (180mm)."""
    return {
        "p2s": PrinterSpec(
            printer_id="p2s",
            display_name="Bambu Lab P2S (256mm CoreXY + 4-Slot AMS)",
            bed_mm=(256.0, 256.0, 256.0),
            ams_slots=4,
            loaded_spools=[
                "PLA Matte Black",
                "PLA Basic Grey",
                "PLA Silk Gold",
                "PLA Basic White",
            ],
            standard_preset=STANDARD_PRESET_P2S,
            speed_multiplier=1.00,
            enclosed=True,
            supported_materials=["PLA", "PETG", "TPU", "ABS", "ASA"],
            enabled=True,
        ),
        "a1m": PrinterSpec(
            printer_id="a1m",
            display_name="Bambu Lab A1 Mini (180mm + 4-Slot AMS Lite)",
            bed_mm=(180.0, 180.0, 180.0),
            ams_slots=4,
            loaded_spools=[
                "PLA Matte Black",
                "PLA Basic White",
                "PLA Basic Grey",
                "PLA Silk Silver",
            ],
            standard_preset=STANDARD_PRESET_A1M,
            speed_multiplier=1.12,
            enclosed=False,
            supported_materials=["PLA", "PETG", "TPU"],
            enabled=True,
        ),
    }


@dataclass
class QueueSnapshot:
    """
    Portable snapshot bridging `print_roi_scorer` -> `idle_printer_scheduler` -> Command Center UI.
    """

    schema_version: str = "1.0"
    generated_at: str = field(default_factory=lambda: dt.datetime.now().isoformat(timespec="seconds"))
    source: str = "catalog_master"
    drive_root: str = ""
    candidates: List[PrintCandidate] = field(default_factory=list)
    fast_wins: List[PrintCandidate] = field(default_factory=list)
    printers: Dict[str, PrinterSpec] = field(default_factory=default_printer_fleet)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "generated_at": self.generated_at,
            "source": self.source,
            "drive_root": self.drive_root,
            "candidates": [c.to_dict() for c in self.candidates],
            "fast_wins": [c.to_dict() for c in self.fast_wins],
            "printers": {k: v.to_dict() for k, v in self.printers.items()},
            "metadata": self.metadata,
        }

    @classmethod
    def from_roi_json(cls, payload: Any, source_label: str = "print_roi_scorer") -> "QueueSnapshot":
        """
        Parse ANY reasonable `print_roi_scorer` JSON payload (list of model dicts or
        envelope dict with `candidates`/`models`/`ranked`/`items` + optional `fast_wins`).
        """
        if isinstance(payload, (str, Path)):
            p = Path(payload)
            payload = json.loads(p.read_text(encoding="utf-8"))

        if isinstance(payload, list):
            raw_items = payload
            raw_fast: List[Any] = []
            meta: Dict[str, Any] = {}
            drive_root = ""
        elif isinstance(payload, dict):
            if any(
                k in payload
                for k in ("lane_b_high_roi_prints", "lane_b_overnight_hero_prints", "lane_a_fast_wins")
            ):
                raw_items = list(payload.get("lane_b_high_roi_prints") or []) + list(
                    payload.get("lane_b_overnight_hero_prints") or []
                )
                raw_fast = list(payload.get("lane_a_fast_wins") or [])
            else:
                raw_items = (
                    payload.get("candidates")
                    or payload.get("ranked_candidates")
                    or payload.get("ranked")
                    or payload.get("models")
                    or payload.get("items")
                    or []
                )
                raw_fast = payload.get("fast_wins") or payload.get("already_printed") or []
            meta = dict(payload.get("metadata") or payload.get("summary") or {})
            drive_root = str(payload.get("drive_root") or "")
        else:
            raise ValueError(f"Unsupported ROI scorer JSON type: {type(payload).__name__}")

        candidates: List[PrintCandidate] = []
        fast_wins: List[PrintCandidate] = []

        for item in raw_items:
            if not isinstance(item, dict):
                continue
            cand = PrintCandidate.from_dict(item)
            cand.roi_source = source_label
            if cand.printed or cand.stage in ("ready_to_upload", "five_yard_line"):
                fast_wins.append(cand)
            elif cand.stage not in ("published", "shelved", "withdrawn", "verifying"):
                candidates.append(cand)

        seen_fw = {c.model_id for c in fast_wins}
        for item in raw_fast:
            if not isinstance(item, dict):
                continue
            cand = PrintCandidate.from_dict(item)
            cand.roi_source = source_label
            if cand.model_id not in seen_fw:
                fast_wins.append(cand)
                seen_fw.add(cand.model_id)

        printers = default_printer_fleet()
        if isinstance(payload, dict) and isinstance(payload.get("printers"), dict):
            printers = {
                k: PrinterSpec.from_dict(v)
                for k, v in payload["printers"].items()
                if isinstance(v, dict)
            }

        return cls(
            source=source_label,
            drive_root=drive_root,
            candidates=candidates,
            fast_wins=fast_wins,
            printers=printers,
            metadata=meta,
        )


@dataclass
class SpoolSwapPlan:
    """Exact AMS slot match & swap instructions for a single print job."""

    swaps_needed: int
    matched_slots: List[Dict[str, Any]] = field(default_factory=list)
    swap_actions: List[Dict[str, Any]] = field(default_factory=list)
    resulting_spools: List[str] = field(default_factory=list)
    zero_swap: bool = False
    material_change: bool = False
    match_summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PrintRecommendation:
    """One ranked 'PRINT RIGHT NOW' recommendation returned by the scheduler."""

    rank: int
    model_id: str
    code: str
    title: str
    printer_id: str
    printer_name: str
    standard_preset: str
    tmf_path: str
    plate_note: str
    job_hours: float
    full_kit_hours: float
    est_grams: float
    calibration_factor: float
    start_time: str
    finish_time: str
    finish_label: str
    window_name: str
    window_fill_pct: float
    roi_score: float
    composite_score: float
    filaments: List[str]
    spool_plan: SpoolSwapPlan
    fit_check_notes: List[str] = field(default_factory=list)
    clearance_advisories: List[str] = field(default_factory=list)
    reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["spool_plan"] = self.spool_plan.to_dict()
        return d


@dataclass
class FastWinItem:
    """An already-printed model needing zero printer time to launch on MakerWorld."""

    rank: int
    model_id: str
    code: str
    title: str
    stage: str
    real_photos: int
    profiles_3mf: int
    has_ready: bool
    roi_score: float
    next_action: str
    folder_path: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class WeekendSlot:
    """One scheduled job inside a multi-job weekend / multi-day batch sequence."""

    seq: int
    slot_type: str  # "quick" | "daytime" | "overnight"
    printer_id: str
    model_id: str
    title: str
    tmf_path: str
    start_time: str
    finish_time: str
    job_hours: float
    est_grams: float
    roi_score: float
    filaments: List[str]
    spool_plan: SpoolSwapPlan

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["spool_plan"] = self.spool_plan.to_dict()
        return d


@dataclass
class WeekendSchedule:
    """Complete multi-job batch schedule (24–48h) minimizing spool swaps & idle time."""

    horizon_hours: float
    printer_ids: List[str]
    start_time: str
    end_time: str
    slots: List[WeekendSlot]
    total_print_hours: float
    available_hours: float
    utilization_pct: float
    total_roi: float
    total_spool_swaps: int
    zero_swap_jobs: int
    total_grams: float
    eviction_policy: str = "fifo"

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["slots"] = [s.to_dict() for s in self.slots]
        return d


@dataclass
class CalibrationSummary:
    """Aggregated empirical print-back calibration multipliers & clearance notes."""

    updated_at: str
    sample_count: int
    global_time_ratio: float = 1.0
    global_gram_ratio: float = 1.0
    by_printer: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    by_material: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    by_series_band: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    by_printer_material: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    clearance_offsets_mm: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    method: str = "mean"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
