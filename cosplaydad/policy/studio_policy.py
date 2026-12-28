#!/usr/bin/env python3
"""
Single Machine-Readable Source of Truth for @CosplayDad3D Studio Policy
=======================================================================
Loads, strictly schema-validates, and queries `studio_policy.yaml`, and provides
`audit_repo_policy_drift()` — a strictly READ-ONLY AST + semantic drift scanner
checking canonical studio modules against every locked Kevin ruling (2026-12-28).

Wave-B Graduation Target: `cosplaydad/policy/studio_policy.py` + `studio_policy.yaml`.
"""

from __future__ import annotations

import argparse
import ast
import dataclasses
import json
import re
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Union

import yaml

DEFAULT_POLICY_PATH = Path(__file__).resolve().parent / "studio_policy.yaml"

__all__ = [
    "DEFAULT_POLICY_PATH",
    "PolicyValidationError",
    "MakerWorldPolicy",
    "MiniTier02mmPolicy",
    "FleetPrinterPolicy",
    "PresetsPolicy",
    "CosplayDadMarkPolicy",
    "GrimDadMarkPolicy",
    "MakerMarksPolicy",
    "GrimDadLockupPolicy",
    "GrimDadTerrainSopPolicy",
    "GrimDadPolicy",
    "VelvetCaliperFirewallPolicy",
    "FirewallPolicy",
    "CoversPolicy",
    "PortsPolicy",
    "OperationsPolicy",
    "StudioPolicy",
    "PolicyDriftFinding",
    "RepoDriftReport",
    "validate_policy_dict",
    "load_policy",
    "get_studio_policy",
    "dump_policy_yaml",
    "dump_policy_json",
    "validate_title",
    "validate_tags",
    "validate_boost",
    "validate_preset",
    "validate_maker_mark",
    "check_firewall_text",
    "is_velvetcaliper_code",
    "audit_repo_policy_drift",
]


class PolicyValidationError(ValueError):
    """Raised when a studio policy YAML/dict violates schema or Kevin's locked invariants."""

    def __init__(self, errors: Sequence[str]) -> None:
        self.errors = list(errors)
        super().__init__("Studio policy validation failed:\n  - " + "\n  - ".join(self.errors))


# ---------------------------------------------------------------------------
# Typed Immutable Policy Dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MakerWorldPolicy:
    exclusive_allowed: bool
    title_max_chars: int
    exact_tag_count: int
    boost_title_locked: str
    boost_message_max_chars: int
    boost_headline_on_line_1: bool
    franchise_names_in_cosplay_titles_allowed: bool
    require_bom_in_both_md_and_docx: bool
    require_hardware_row_in_bom: bool
    require_paste_surviving_richtext_docx: bool
    require_aigc_yes_for_ai_sculpts: bool
    brand_waste_tags: Tuple[str, ...]
    verified_categories: Tuple[str, ...]


@dataclass(frozen=True)
class MiniTier02mmPolicy:
    nozzle_mm: float
    allowed_layer_heights_mm: Tuple[float, ...]
    default_layer_height_mm: float
    allowed_presets: Tuple[str, ...]


@dataclass(frozen=True)
class FleetPrinterPolicy:
    printer_id: str
    model: str
    bed_mm: Tuple[float, float, float]
    ams_slots: int
    enclosed: bool
    standard_preset: str
    owned: bool


@dataclass(frozen=True)
class PresetsPolicy:
    allowed_standard: Tuple[str, ...]
    allowed_fleet_standard: Tuple[str, ...]
    rejected_presets: Tuple[str, ...]
    preserve_linked_filament_arrays: bool
    mini_tier_02mm: MiniTier02mmPolicy
    printer_build_volumes_mm: Dict[str, Tuple[float, float, float]]
    owned_workshop_fleet: Dict[str, FleetPrinterPolicy]


@dataclass(frozen=True)
class CosplayDadMarkPolicy:
    allowed_mark: str
    mark_kind: str
    min_width_mm: float
    default_width_mm: float
    max_width_mm: float
    vgroove_angle_deg: float
    default_depth_mm: float
    banned_marks: Tuple[str, ...]
    unmarked_if_too_small: bool


@dataclass(frozen=True)
class GrimDadMarkPolicy:
    allowed_mark: str
    mark_kind: str
    nozzle_04_width_mm: Tuple[float, float]
    nozzle_04_default_width_mm: float
    nozzle_02_width_mm: Tuple[float, float]
    nozzle_02_default_width_mm: float
    vgroove_angle_deg: float
    vgroove_depth_mm: float
    banned_marks: Tuple[str, ...]
    unmarked_if_too_small: bool


@dataclass(frozen=True)
class MakerMarksPolicy:
    cosplaydad3d: CosplayDadMarkPolicy
    grimdad: GrimDadMarkPolicy


@dataclass(frozen=True)
class GrimDadLockupPolicy:
    placement: str
    height_frac_target: float
    height_frac_min: float
    height_frac_max: float
    blue_only: bool
    orange_allowed: bool
    byline: str


@dataclass(frozen=True)
class GrimDadTerrainSopPolicy:
    no_individual_single_piece_3mfs: bool
    require_a1m_profile_on_scatter: bool
    no_process_advertising: bool


@dataclass(frozen=True)
class GrimDadPolicy:
    brand_name: str
    title_formula: str
    title_suffix: str
    forbidden_suffixes: Tuple[str, ...]
    series_range: Tuple[int, int]
    required_tag: str
    makerworld_free_only: bool
    exclusive_allowed: bool
    collection_url: str
    lockup: GrimDadLockupPolicy
    terrain_sop: GrimDadTerrainSopPolicy
    banned_third_party_game_names: Tuple[str, ...]


@dataclass(frozen=True)
class VelvetCaliperFirewallPolicy:
    series_range: Tuple[int, int]
    blocked_paths: Tuple[str, ...]
    blocked_tokens: Tuple[str, ...]
    blocked_tokens_in_velvetcaliper: Tuple[str, ...]
    nora_zero_em_en_dashes: bool
    nora_gallery_size_px: Tuple[int, int]
    nora_strip_exif: bool


@dataclass(frozen=True)
class FirewallPolicy:
    velvetcaliper: VelvetCaliperFirewallPolicy


@dataclass(frozen=True)
class CoversPolicy:
    web_size_px: Tuple[int, int]
    app_size_px: Tuple[int, int]
    hero_height_frac_min: float
    hero_height_frac_max: float
    hero_height_frac_target: float
    instagram_size_px: Tuple[int, int]
    min_real_photos: int
    recommended_real_photos_max: int
    min_distinct_viewpoints: int
    require_upright_baked_exif: bool
    thumb_audit_width_px: int
    cad_preview_label: str


@dataclass(frozen=True)
class PortsPolicy:
    command_center: int
    forge_studio: int
    gem_image_studio: int


@dataclass(frozen=True)
class OperationsPolicy:
    stl_al_hard_lock: bool
    zenkaikon_ai_disclosure_allowed: bool
    require_blender_gpu_lock: bool
    require_bambu_cli_lock: bool
    direct_web_only_models: Tuple[str, ...]


@dataclass(frozen=True)
class StudioPolicy:
    schema_version: str
    policy_version: str
    locked_date: str
    owner: str
    makerworld: MakerWorldPolicy
    presets: PresetsPolicy
    maker_marks: MakerMarksPolicy
    grimdad: GrimDadPolicy
    firewall: FirewallPolicy
    covers: CoversPolicy
    ports: PortsPolicy
    operations: OperationsPolicy

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to plain JSON/YAML-safe nested dicts/lists."""
        def _conv(obj: Any) -> Any:
            if dataclasses.is_dataclass(obj):
                return {k: _conv(v) for k, v in dataclasses.asdict(obj).items()}
            if isinstance(obj, tuple):
                return [_conv(x) for x in obj]
            if isinstance(obj, list):
                return [_conv(x) for x in obj]
            if isinstance(obj, dict):
                return {str(k): _conv(v) for k, v in obj.items()}
            return obj

        out = _conv(self)
        fleet_out: Dict[str, Any] = {}
        for pid, pinfo in out["presets"]["owned_workshop_fleet"].items():
            p_copy = dict(pinfo)
            p_copy.pop("printer_id", None)
            fleet_out[pid] = p_copy
        out["presets"]["owned_workshop_fleet"] = fleet_out
        return out


# ---------------------------------------------------------------------------
# Strict Schema + Standing-Invariant Validation
# ---------------------------------------------------------------------------

_REQUIRED_TOP_KEYS = {
    "schema_version",
    "policy_version",
    "locked_date",
    "owner",
    "makerworld",
    "presets",
    "maker_marks",
    "grimdad",
    "firewall",
    "covers",
    "ports",
    "operations",
}


def _expect_dict(parent: Dict[str, Any], key: str, path: str, errors: List[str]) -> Dict[str, Any]:
    val = parent.get(key)
    if not isinstance(val, dict):
        errors.append(f"{path}.{key}: expected mapping/dict, got {type(val).__name__}")
        return {}
    return val


def _expect_bool(d: Dict[str, Any], key: str, path: str, errors: List[str], *, must_be: Optional[bool] = None) -> bool:
    val = d.get(key)
    if not isinstance(val, bool):
        errors.append(f"{path}.{key}: expected bool, got {type(val).__name__}")
        return False
    if must_be is not None and val is not must_be:
        errors.append(f"{path}.{key}: standing Kevin invariant requires {must_be!r}, got {val!r}")
    return val


def _expect_int(
    d: Dict[str, Any],
    key: str,
    path: str,
    errors: List[str],
    *,
    min_val: Optional[int] = None,
    max_val: Optional[int] = None,
    must_be: Optional[int] = None,
) -> int:
    val = d.get(key)
    if isinstance(val, bool) or not isinstance(val, int):
        errors.append(f"{path}.{key}: expected int, got {type(val).__name__}")
        return 0
    if must_be is not None and val != must_be:
        errors.append(f"{path}.{key}: standing invariant requires {must_be}, got {val}")
    if min_val is not None and val < min_val:
        errors.append(f"{path}.{key}: {val} < minimum {min_val}")
    if max_val is not None and val > max_val:
        errors.append(f"{path}.{key}: {val} > maximum {max_val}")
    return val


def _expect_float(
    d: Dict[str, Any],
    key: str,
    path: str,
    errors: List[str],
    *,
    min_val: Optional[float] = None,
    max_val: Optional[float] = None,
) -> float:
    val = d.get(key)
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        errors.append(f"{path}.{key}: expected float, got {type(val).__name__}")
        return 0.0
    fval = float(val)
    if min_val is not None and fval < min_val:
        errors.append(f"{path}.{key}: {fval} < minimum {min_val}")
    if max_val is not None and fval > max_val:
        errors.append(f"{path}.{key}: {fval} > maximum {max_val}")
    return fval


def _expect_str(
    d: Dict[str, Any],
    key: str,
    path: str,
    errors: List[str],
    *,
    non_empty: bool = True,
    must_be: Optional[str] = None,
) -> str:
    val = d.get(key)
    if not isinstance(val, str):
        errors.append(f"{path}.{key}: expected str, got {type(val).__name__}")
        return ""
    if non_empty and not val.strip():
        errors.append(f"{path}.{key}: must be non-empty string")
    if must_be is not None and val != must_be:
        errors.append(f"{path}.{key}: standing invariant requires {must_be!r}, got {val!r}")
    return val


def _expect_str_list(d: Dict[str, Any], key: str, path: str, errors: List[str], *, min_len: int = 1) -> Tuple[str, ...]:
    val = d.get(key)
    if not isinstance(val, list) or not all(isinstance(x, str) and x.strip() for x in val):
        errors.append(f"{path}.{key}: expected list of non-empty strings")
        return ()
    if len(val) < min_len:
        errors.append(f"{path}.{key}: expected at least {min_len} item(s), got {len(val)}")
    return tuple(val)


def _expect_pair_float(d: Dict[str, Any], key: str, path: str, errors: List[str]) -> Tuple[float, float]:
    val = d.get(key)
    if (
        not isinstance(val, list)
        or len(val) != 2
        or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in val)
    ):
        errors.append(f"{path}.{key}: expected [min_float, max_float]")
        return (0.0, 0.0)
    lo, hi = float(val[0]), float(val[1])
    if lo > hi:
        errors.append(f"{path}.{key}: lower bound {lo} > upper bound {hi}")
    return (lo, hi)


def _expect_pair_int(
    d: Dict[str, Any],
    key: str,
    path: str,
    errors: List[str],
    *,
    must_be: Optional[Tuple[int, int]] = None,
) -> Tuple[int, int]:
    val = d.get(key)
    if (
        not isinstance(val, list)
        or len(val) != 2
        or any(isinstance(x, bool) or not isinstance(x, int) for x in val)
    ):
        errors.append(f"{path}.{key}: expected [int, int]")
        return (0, 0)
    pair = (int(val[0]), int(val[1]))
    if must_be is not None and pair != must_be:
        errors.append(f"{path}.{key}: standing invariant requires {list(must_be)}, got {list(pair)}")
    return pair


def validate_policy_dict(raw: Any, *, strict_unknown_keys: bool = True) -> StudioPolicy:
    """Validate raw parsed YAML/JSON dict against schema & locked Kevin rulings."""
    errors: List[str] = []
    if not isinstance(raw, dict):
        raise PolicyValidationError([f"root: expected dict, got {type(raw).__name__}"])

    missing_top = sorted(_REQUIRED_TOP_KEYS - set(raw.keys()))
    if missing_top:
        errors.append(f"root: missing required top-level section(s): {missing_top}")
    if strict_unknown_keys:
        unknown_top = sorted(set(raw.keys()) - _REQUIRED_TOP_KEYS)
        if unknown_top:
            errors.append(f"root: unknown top-level section(s): {unknown_top}")

    schema_version = _expect_str(raw, "schema_version", "root", errors)
    policy_version = _expect_str(raw, "policy_version", "root", errors)
    locked_date = _expect_str(raw, "locked_date", "root", errors)
    if locked_date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", locked_date):
        errors.append(f"root.locked_date: expected YYYY-MM-DD, got {locked_date!r}")
    owner = _expect_str(raw, "owner", "root", errors)

    # 1. makerworld
    mw_d = _expect_dict(raw, "makerworld", "root", errors)
    mw = MakerWorldPolicy(
        exclusive_allowed=_expect_bool(mw_d, "exclusive_allowed", "makerworld", errors, must_be=False),
        title_max_chars=_expect_int(mw_d, "title_max_chars", "makerworld", errors, must_be=50),
        exact_tag_count=_expect_int(mw_d, "exact_tag_count", "makerworld", errors, must_be=10),
        boost_title_locked=_expect_str(mw_d, "boost_title_locked", "makerworld", errors, must_be="Boost Me"),
        boost_message_max_chars=_expect_int(mw_d, "boost_message_max_chars", "makerworld", errors, must_be=500),
        boost_headline_on_line_1=_expect_bool(mw_d, "boost_headline_on_line_1", "makerworld", errors, must_be=True),
        franchise_names_in_cosplay_titles_allowed=_expect_bool(
            mw_d, "franchise_names_in_cosplay_titles_allowed", "makerworld", errors
        ),
        require_bom_in_both_md_and_docx=_expect_bool(
            mw_d, "require_bom_in_both_md_and_docx", "makerworld", errors, must_be=True
        ),
        require_hardware_row_in_bom=_expect_bool(
            mw_d, "require_hardware_row_in_bom", "makerworld", errors, must_be=True
        ),
        require_paste_surviving_richtext_docx=_expect_bool(
            mw_d, "require_paste_surviving_richtext_docx", "makerworld", errors, must_be=True
        ),
        require_aigc_yes_for_ai_sculpts=_expect_bool(
            mw_d, "require_aigc_yes_for_ai_sculpts", "makerworld", errors, must_be=True
        ),
        brand_waste_tags=_expect_str_list(mw_d, "brand_waste_tags", "makerworld", errors, min_len=3),
        verified_categories=_expect_str_list(mw_d, "verified_categories", "makerworld", errors, min_len=5),
    )

    # 2. presets
    pr_d = _expect_dict(raw, "presets", "root", errors)
    allowed_std = _expect_str_list(pr_d, "allowed_standard", "presets", errors, min_len=2)
    for req_p in ("0.20mm Standard @BBL P2S", "0.20mm Standard @BBL A1M"):
        if req_p not in allowed_std:
            errors.append(f"presets.allowed_standard: missing required preset {req_p!r}")
    allowed_fleet = _expect_str_list(pr_d, "allowed_fleet_standard", "presets", errors, min_len=2)
    rejected = _expect_str_list(pr_d, "rejected_presets", "presets", errors, min_len=1)
    overlap = set(p.lower() for p in allowed_std) & set(p.lower() for p in rejected)
    if overlap:
        errors.append(f"presets: allowed_standard overlaps rejected_presets: {sorted(overlap)}")

    mt_d = _expect_dict(pr_d, "mini_tier_02mm", "presets", errors)
    mt_lh_raw = mt_d.get("allowed_layer_heights_mm")
    if (
        not isinstance(mt_lh_raw, list)
        or not mt_lh_raw
        or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in mt_lh_raw)
    ):
        errors.append("presets.mini_tier_02mm.allowed_layer_heights_mm: expected non-empty float list")
        mt_lh = ()
    else:
        mt_lh = tuple(float(x) for x in mt_lh_raw)
    mini_tier = MiniTier02mmPolicy(
        nozzle_mm=_expect_float(mt_d, "nozzle_mm", "presets.mini_tier_02mm", errors, min_val=0.15, max_val=0.25),
        allowed_layer_heights_mm=mt_lh,
        default_layer_height_mm=_expect_float(
            mt_d, "default_layer_height_mm", "presets.mini_tier_02mm", errors, min_val=0.04, max_val=0.12
        ),
        allowed_presets=_expect_str_list(mt_d, "allowed_presets", "presets.mini_tier_02mm", errors, min_len=1),
    )

    bv_raw = _expect_dict(pr_d, "printer_build_volumes_mm", "presets", errors)
    build_vols: Dict[str, Tuple[float, float, float]] = {}
    for pk, pv in bv_raw.items():
        if (
            not isinstance(pv, list)
            or len(pv) != 3
            or any(isinstance(x, bool) or not isinstance(x, (int, float)) or float(x) <= 0 for x in pv)
        ):
            errors.append(f"presets.printer_build_volumes_mm.{pk}: expected 3 positive floats")
        else:
            build_vols[str(pk).lower()] = (float(pv[0]), float(pv[1]), float(pv[2]))
    for req_pr in ("a1m", "p2s", "h2s"):
        if req_pr not in build_vols:
            errors.append(f"presets.printer_build_volumes_mm: missing required printer {req_pr!r}")

    fl_raw = _expect_dict(pr_d, "owned_workshop_fleet", "presets", errors)
    fleet: Dict[str, FleetPrinterPolicy] = {}
    for pid, pf in fl_raw.items():
        if not isinstance(pf, dict):
            errors.append(f"presets.owned_workshop_fleet.{pid}: expected dict")
            continue
        bed = pf.get("bed_mm")
        if not isinstance(bed, list) or len(bed) != 3:
            errors.append(f"presets.owned_workshop_fleet.{pid}.bed_mm: expected [x, y, z]")
            bed_t = (0.0, 0.0, 0.0)
        else:
            bed_t = (float(bed[0]), float(bed[1]), float(bed[2]))
        fleet[str(pid).lower()] = FleetPrinterPolicy(
            printer_id=str(pid).lower(),
            model=_expect_str(pf, "model", f"presets.owned_workshop_fleet.{pid}", errors),
            bed_mm=bed_t,
            ams_slots=_expect_int(pf, "ams_slots", f"presets.owned_workshop_fleet.{pid}", errors, min_val=1, max_val=16),
            enclosed=_expect_bool(pf, "enclosed", f"presets.owned_workshop_fleet.{pid}", errors),
            standard_preset=_expect_str(pf, "standard_preset", f"presets.owned_workshop_fleet.{pid}", errors),
            owned=_expect_bool(pf, "owned", f"presets.owned_workshop_fleet.{pid}", errors),
        )

    presets = PresetsPolicy(
        allowed_standard=allowed_std,
        allowed_fleet_standard=allowed_fleet,
        rejected_presets=rejected,
        preserve_linked_filament_arrays=_expect_bool(
            pr_d, "preserve_linked_filament_arrays", "presets", errors, must_be=True
        ),
        mini_tier_02mm=mini_tier,
        printer_build_volumes_mm=build_vols,
        owned_workshop_fleet=fleet,
    )

    # 3. maker_marks
    mm_d = _expect_dict(raw, "maker_marks", "root", errors)
    cd_d = _expect_dict(mm_d, "cosplaydad3d", "maker_marks", errors)
    cd_banned = _expect_str_list(cd_d, "banned_marks", "maker_marks.cosplaydad3d", errors, min_len=1)
    if not any(b.upper() == "CD3D" for b in cd_banned):
        errors.append("maker_marks.cosplaydad3d.banned_marks: must ban retired 'CD3D'")
    cd_min_w = _expect_float(cd_d, "min_width_mm", "maker_marks.cosplaydad3d", errors, min_val=20.0, max_val=40.0)
    cd_def_w = _expect_float(cd_d, "default_width_mm", "maker_marks.cosplaydad3d", errors, min_val=20.0, max_val=50.0)
    cd_max_w = _expect_float(cd_d, "max_width_mm", "maker_marks.cosplaydad3d", errors, min_val=20.0, max_val=60.0)
    if not (cd_min_w <= cd_def_w <= cd_max_w):
        errors.append("maker_marks.cosplaydad3d: must satisfy min_width_mm <= default_width_mm <= max_width_mm")
    cd_mark = CosplayDadMarkPolicy(
        allowed_mark=_expect_str(cd_d, "allowed_mark", "maker_marks.cosplaydad3d", errors, must_be="COSPLAY / DAD 3D"),
        mark_kind=_expect_str(cd_d, "mark_kind", "maker_marks.cosplaydad3d", errors),
        min_width_mm=cd_min_w,
        default_width_mm=cd_def_w,
        max_width_mm=cd_max_w,
        vgroove_angle_deg=_expect_float(cd_d, "vgroove_angle_deg", "maker_marks.cosplaydad3d", errors, min_val=40.0, max_val=50.0),
        default_depth_mm=_expect_float(cd_d, "default_depth_mm", "maker_marks.cosplaydad3d", errors, min_val=0.3, max_val=1.2),
        banned_marks=cd_banned,
        unmarked_if_too_small=_expect_bool(cd_d, "unmarked_if_too_small", "maker_marks.cosplaydad3d", errors, must_be=True),
    )

    gd_m_d = _expect_dict(mm_d, "grimdad", "maker_marks", errors)
    gd_banned = _expect_str_list(gd_m_d, "banned_marks", "maker_marks.grimdad", errors, min_len=1)
    if not any(b.upper() == "GD" for b in gd_banned):
        errors.append("maker_marks.grimdad.banned_marks: must ban 'GD' monogram on physical 3D prints")
    n04 = _expect_pair_float(gd_m_d, "nozzle_04_width_mm", "maker_marks.grimdad", errors)
    n02 = _expect_pair_float(gd_m_d, "nozzle_02_width_mm", "maker_marks.grimdad", errors)
    if n04 != (24.0, 40.0):
        errors.append(f"maker_marks.grimdad.nozzle_04_width_mm: standing spec is [24.0, 40.0], got {list(n04)}")
    if n02 != (18.0, 22.0):
        errors.append(f"maker_marks.grimdad.nozzle_02_width_mm: standing spec is [18.0, 22.0], got {list(n02)}")
    gd_mark = GrimDadMarkPolicy(
        allowed_mark=_expect_str(gd_m_d, "allowed_mark", "maker_marks.grimdad", errors, must_be="GrimDad"),
        mark_kind=_expect_str(gd_m_d, "mark_kind", "maker_marks.grimdad", errors),
        nozzle_04_width_mm=n04,
        nozzle_04_default_width_mm=_expect_float(
            gd_m_d, "nozzle_04_default_width_mm", "maker_marks.grimdad", errors, min_val=n04[0], max_val=n04[1]
        ),
        nozzle_02_width_mm=n02,
        nozzle_02_default_width_mm=_expect_float(
            gd_m_d, "nozzle_02_default_width_mm", "maker_marks.grimdad", errors, min_val=n02[0], max_val=n02[1]
        ),
        vgroove_angle_deg=_expect_float(gd_m_d, "vgroove_angle_deg", "maker_marks.grimdad", errors, min_val=40.0, max_val=50.0),
        vgroove_depth_mm=_expect_float(gd_m_d, "vgroove_depth_mm", "maker_marks.grimdad", errors, min_val=0.30, max_val=0.72),
        banned_marks=gd_banned,
        unmarked_if_too_small=_expect_bool(gd_m_d, "unmarked_if_too_small", "maker_marks.grimdad", errors, must_be=True),
    )
    maker_marks = MakerMarksPolicy(cosplaydad3d=cd_mark, grimdad=gd_mark)

    # 4. grimdad
    gd_d = _expect_dict(raw, "grimdad", "root", errors)
    lk_d = _expect_dict(gd_d, "lockup", "grimdad", errors)
    lk_min = _expect_float(lk_d, "height_frac_min", "grimdad.lockup", errors, min_val=0.05, max_val=0.10)
    lk_max = _expect_float(lk_d, "height_frac_max", "grimdad.lockup", errors, min_val=0.05, max_val=0.12)
    lk_tgt = _expect_float(lk_d, "height_frac_target", "grimdad.lockup", errors, min_val=lk_min, max_val=lk_max)
    if abs(lk_tgt - 0.088) > 1e-4:
        errors.append(f"grimdad.lockup.height_frac_target: standing spec is 0.088 (8.8%), got {lk_tgt}")
    lockup = GrimDadLockupPolicy(
        placement=_expect_str(lk_d, "placement", "grimdad.lockup", errors, must_be="bottom_left"),
        height_frac_target=lk_tgt,
        height_frac_min=lk_min,
        height_frac_max=lk_max,
        blue_only=_expect_bool(lk_d, "blue_only", "grimdad.lockup", errors, must_be=True),
        orange_allowed=_expect_bool(lk_d, "orange_allowed", "grimdad.lockup", errors, must_be=False),
        byline=_expect_str(lk_d, "byline", "grimdad.lockup", errors, must_be="by CosplayDad3D"),
    )
    tsop_d = _expect_dict(gd_d, "terrain_sop", "grimdad", errors)
    tsop = GrimDadTerrainSopPolicy(
        no_individual_single_piece_3mfs=_expect_bool(tsop_d, "no_individual_single_piece_3mfs", "grimdad.terrain_sop", errors, must_be=True),
        require_a1m_profile_on_scatter=_expect_bool(tsop_d, "require_a1m_profile_on_scatter", "grimdad.terrain_sop", errors, must_be=True),
        no_process_advertising=_expect_bool(tsop_d, "no_process_advertising", "grimdad.terrain_sop", errors, must_be=True),
    )
    banned_games = _expect_str_list(gd_d, "banned_third_party_game_names", "grimdad", errors, min_len=8)
    bg_low = {x.lower() for x in banned_games}
    for must_ban in ("warhammer", "40k", "gw", "opr", "trench crusade", "mork borg", "d&d"):
        if must_ban not in bg_low:
            errors.append(f"grimdad.banned_third_party_game_names: missing required IP block {must_ban!r}")
    grimdad = GrimDadPolicy(
        brand_name=_expect_str(gd_d, "brand_name", "grimdad", errors, must_be="GrimDad"),
        title_formula=_expect_str(gd_d, "title_formula", "grimdad", errors, must_be="[Searchable Words] [Scale] | GrimDad"),
        title_suffix=_expect_str(gd_d, "title_suffix", "grimdad", errors, must_be=" | GrimDad"),
        forbidden_suffixes=_expect_str_list(gd_d, "forbidden_suffixes", "grimdad", errors, min_len=1),
        series_range=_expect_pair_int(gd_d, "series_range", "grimdad", errors, must_be=(500, 599)),
        required_tag=_expect_str(gd_d, "required_tag", "grimdad", errors, must_be="grimdad"),
        makerworld_free_only=_expect_bool(gd_d, "makerworld_free_only", "grimdad", errors, must_be=True),
        exclusive_allowed=_expect_bool(gd_d, "exclusive_allowed", "grimdad", errors, must_be=False),
        collection_url=_expect_str(gd_d, "collection_url", "grimdad", errors),
        lockup=lockup,
        terrain_sop=tsop,
        banned_third_party_game_names=banned_games,
    )

    # 5. firewall
    fw_d = _expect_dict(raw, "firewall", "root", errors)
    vc_d = _expect_dict(fw_d, "velvetcaliper", "firewall", errors)
    vc_paths = _expect_str_list(vc_d, "blocked_paths", "firewall.velvetcaliper", errors, min_len=3)
    vc_tokens = _expect_str_list(vc_d, "blocked_tokens", "firewall.velvetcaliper", errors, min_len=4)
    vc_tok_low = {t.lower() for t in vc_tokens}
    for req_tok in ("velvetcaliper", "nora", "cults3d", "accessories.html"):
        if req_tok not in vc_tok_low:
            errors.append(f"firewall.velvetcaliper.blocked_tokens: missing required token {req_tok!r}")
    firewall = FirewallPolicy(
        velvetcaliper=VelvetCaliperFirewallPolicy(
            series_range=_expect_pair_int(vc_d, "series_range", "firewall.velvetcaliper", errors, must_be=(100, 117)),
            blocked_paths=vc_paths,
            blocked_tokens=vc_tokens,
            blocked_tokens_in_velvetcaliper=_expect_str_list(
                vc_d, "blocked_tokens_in_velvetcaliper", "firewall.velvetcaliper", errors, min_len=5
            ),
            nora_zero_em_en_dashes=_expect_bool(vc_d, "nora_zero_em_en_dashes", "firewall.velvetcaliper", errors, must_be=True),
            nora_gallery_size_px=_expect_pair_int(vc_d, "nora_gallery_size_px", "firewall.velvetcaliper", errors, must_be=(1600, 1600)),
            nora_strip_exif=_expect_bool(vc_d, "nora_strip_exif", "firewall.velvetcaliper", errors, must_be=True),
        )
    )

    # 6. covers
    cv_d = _expect_dict(raw, "covers", "root", errors)
    h_min = _expect_float(cv_d, "hero_height_frac_min", "covers", errors, min_val=0.75, max_val=0.75)
    h_max = _expect_float(cv_d, "hero_height_frac_max", "covers", errors, min_val=0.85, max_val=0.85)
    h_tgt = _expect_float(cv_d, "hero_height_frac_target", "covers", errors, min_val=h_min, max_val=h_max)
    covers = CoversPolicy(
        web_size_px=_expect_pair_int(cv_d, "web_size_px", "covers", errors, must_be=(2400, 1800)),
        app_size_px=_expect_pair_int(cv_d, "app_size_px", "covers", errors, must_be=(1800, 2400)),
        hero_height_frac_min=h_min,
        hero_height_frac_max=h_max,
        hero_height_frac_target=h_tgt,
        instagram_size_px=_expect_pair_int(cv_d, "instagram_size_px", "covers", errors, must_be=(1440, 1920)),
        min_real_photos=_expect_int(cv_d, "min_real_photos", "covers", errors, must_be=4),
        recommended_real_photos_max=_expect_int(cv_d, "recommended_real_photos_max", "covers", errors, min_val=4, max_val=8),
        min_distinct_viewpoints=_expect_int(cv_d, "min_distinct_viewpoints", "covers", errors, must_be=3),
        require_upright_baked_exif=_expect_bool(cv_d, "require_upright_baked_exif", "covers", errors, must_be=True),
        thumb_audit_width_px=_expect_int(cv_d, "thumb_audit_width_px", "covers", errors, must_be=120),
        cad_preview_label=_expect_str(cv_d, "cad_preview_label", "covers", errors, must_be="3D CAD PREVIEW"),
    )

    # 7. ports
    pt_d = _expect_dict(raw, "ports", "root", errors)
    ports = PortsPolicy(
        command_center=_expect_int(pt_d, "command_center", "ports", errors, must_be=5055),
        forge_studio=_expect_int(pt_d, "forge_studio", "ports", errors, must_be=5056),
        gem_image_studio=_expect_int(pt_d, "gem_image_studio", "ports", errors, must_be=5050),
    )

    # 8. operations
    op_d = _expect_dict(raw, "operations", "root", errors)
    operations = OperationsPolicy(
        stl_al_hard_lock=_expect_bool(op_d, "stl_al_hard_lock", "operations", errors, must_be=True),
        zenkaikon_ai_disclosure_allowed=_expect_bool(
            op_d, "zenkaikon_ai_disclosure_allowed", "operations", errors, must_be=False
        ),
        require_blender_gpu_lock=_expect_bool(op_d, "require_blender_gpu_lock", "operations", errors, must_be=True),
        require_bambu_cli_lock=_expect_bool(op_d, "require_bambu_cli_lock", "operations", errors, must_be=True),
        direct_web_only_models=_expect_str_list(op_d, "direct_web_only_models", "operations", errors, min_len=1),
    )

    if errors:
        raise PolicyValidationError(errors)

    return StudioPolicy(
        schema_version=schema_version,
        policy_version=policy_version,
        locked_date=locked_date,
        owner=owner,
        makerworld=mw,
        presets=presets,
        maker_marks=maker_marks,
        grimdad=grimdad,
        firewall=firewall,
        covers=covers,
        ports=ports,
        operations=operations,
    )


def load_policy(path: Optional[Union[str, Path]] = None) -> StudioPolicy:
    """Load and strictly validate a YAML or JSON studio policy file."""
    p = Path(path) if path is not None else DEFAULT_POLICY_PATH
    text = p.read_text(encoding="utf-8")
    raw = json.loads(text) if p.suffix.lower() == ".json" else yaml.safe_load(text)
    return validate_policy_dict(raw)


@lru_cache(maxsize=4)
def get_studio_policy(path_str: str = str(DEFAULT_POLICY_PATH)) -> StudioPolicy:
    """Cached singleton accessor for the canonical StudioPolicy."""
    return load_policy(Path(path_str))


def dump_policy_yaml(policy: StudioPolicy) -> str:
    return yaml.safe_dump(policy.to_dict(), sort_keys=False, allow_unicode=True)


def dump_policy_json(policy: StudioPolicy) -> str:
    return json.dumps(policy.to_dict(), indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Runtime Policy Enforcement Helpers (for Downstream SDKs)
# ---------------------------------------------------------------------------


def validate_title(title: str, *, is_grimdad: bool = False, policy: Optional[StudioPolicy] = None) -> List[str]:
    pol = policy or get_studio_policy()
    t = str(title or "").strip()
    issues: List[str] = []
    if not t:
        return ["Title is empty."]
    if len(t) > pol.makerworld.title_max_chars:
        issues.append(f"Title length {len(t)} exceeds max {pol.makerworld.title_max_chars}.")
    if is_grimdad:
        if not t.endswith(pol.grimdad.title_suffix):
            issues.append(f"GrimDad title must end with {pol.grimdad.title_suffix!r}.")
        for bad_sfx in pol.grimdad.forbidden_suffixes:
            if bad_sfx.lower() in t.lower():
                issues.append(f"GrimDad title contains forbidden suffix {bad_sfx!r}.")
        for banned in pol.grimdad.banned_third_party_game_names:
            if re.search(rf"(?<![a-z0-9]){re.escape(banned)}(?![a-z0-9])", t, re.I):
                issues.append(f"GrimDad title contains banned 3rd-party game name {banned!r}.")
    return issues


def validate_tags(tags: Sequence[str], *, is_grimdad: bool = False, policy: Optional[StudioPolicy] = None) -> List[str]:
    pol = policy or get_studio_policy()
    cleaned = [str(t).strip().lower() for t in tags if str(t).strip()]
    issues: List[str] = []
    if len(cleaned) != pol.makerworld.exact_tag_count:
        issues.append(f"Expected exact {pol.makerworld.exact_tag_count} tags, got {len(cleaned)}.")
    if len(set(cleaned)) != len(cleaned):
        issues.append("Duplicate tags detected.")
    waste_set = {w.lower() for w in pol.makerworld.brand_waste_tags}
    waste_hits = [t for t in cleaned if t in waste_set]
    if waste_hits:
        issues.append(f"Brand-waste tags not allowed: {waste_hits}")
    if is_grimdad:
        if pol.grimdad.required_tag.lower() not in cleaned:
            issues.append(f"GrimDad listing missing required tag {pol.grimdad.required_tag!r}.")
        for t in cleaned:
            for banned in pol.grimdad.banned_third_party_game_names:
                if re.search(rf"(?<![a-z0-9]){re.escape(banned)}(?![a-z0-9])", t, re.I):
                    issues.append(f"GrimDad tag {t!r} contains banned game name {banned!r}.")
    return issues


def validate_boost(boost_title: str, boost_message: str, *, policy: Optional[StudioPolicy] = None) -> List[str]:
    pol = policy or get_studio_policy()
    issues: List[str] = []
    if str(boost_title or "").strip() != pol.makerworld.boost_title_locked:
        issues.append(f"Boost title must be locked to {pol.makerworld.boost_title_locked!r}, got {boost_title!r}.")
    msg = str(boost_message or "").strip()
    if not msg:
        issues.append("Boost message is empty.")
    elif len(msg) > pol.makerworld.boost_message_max_chars:
        issues.append(f"Boost message length {len(msg)} exceeds max {pol.makerworld.boost_message_max_chars}.")
    return issues


def validate_preset(preset_name: str, *, allow_mini_02mm: bool = False, policy: Optional[StudioPolicy] = None) -> List[str]:
    pol = policy or get_studio_policy()
    p = str(preset_name or "").strip()
    low = p.lower()
    issues: List[str] = []
    if low in {r.lower() for r in pol.presets.rejected_presets}:
        issues.append(f"Preset {p!r} is explicitly rejected by MakerWorld/studio policy.")
    allowed = {a.lower() for a in pol.presets.allowed_fleet_standard}
    if allow_mini_02mm:
        allowed |= {a.lower() for a in pol.presets.mini_tier_02mm.allowed_presets}
    if low not in allowed:
        issues.append(f"Preset {p!r} is not in allowed standard presets: {sorted(allowed)}.")
    return issues


def validate_maker_mark(
    brand: str,
    mark_kind: str,
    width_mm: Optional[float] = None,
    *,
    nozzle_mm: float = 0.4,
    policy: Optional[StudioPolicy] = None,
) -> List[str]:
    pol = policy or get_studio_policy()
    b = str(brand or "").strip().lower()
    k = str(mark_kind or "").strip()
    issues: List[str] = []
    if b in ("grimdad", "tabletop", "mw_5xx"):
        gm = pol.maker_marks.grimdad
        if k.lower() in {x.lower() for x in gm.banned_marks}:
            issues.append(f"Banned GrimDad mark {k!r}: use full '{gm.allowed_mark}' wordmark ONLY (or leave unmarked).")
        if width_mm is not None:
            lo, hi = gm.nozzle_02_width_mm if nozzle_mm <= 0.25 else gm.nozzle_04_width_mm
            if not (lo <= float(width_mm) <= hi):
                issues.append(f"GrimDad mark width {width_mm}mm outside [{lo}, {hi}]mm for {nozzle_mm}mm nozzle.")
    else:
        cm = pol.maker_marks.cosplaydad3d
        if k.lower() in {x.lower() for x in cm.banned_marks}:
            issues.append(f"Banned CosplayDad3D mark {k!r}: '{cm.allowed_mark}' shield ONLY (CD3D retired).")
        if width_mm is not None and float(width_mm) < cm.min_width_mm:
            issues.append(f"CosplayDad3D shield width {width_mm}mm < minimum {cm.min_width_mm}mm (leave unmarked).")
    return issues


def check_firewall_text(text: str, *, direction: str = "cosplaydad_to_nora", policy: Optional[StudioPolicy] = None) -> List[str]:
    pol = policy or get_studio_policy()
    low = str(text or "").lower()
    tokens = (
        pol.firewall.velvetcaliper.blocked_tokens
        if direction == "cosplaydad_to_nora"
        else pol.firewall.velvetcaliper.blocked_tokens_in_velvetcaliper
    )
    hits: List[str] = []
    for tok in tokens:
        if re.search(rf"(?<![a-z0-9]){re.escape(tok.lower())}(?![a-z0-9])", low):
            hits.append(tok)
    if direction == "cosplaydad_to_nora" and re.search(r"(?<![A-Za-z0-9])MW_1(?:0\d|1[0-7])(?![0-9])", text or "", re.I):
        hits.append("MW_100..MW_117")
    return sorted(set(hits))


def is_velvetcaliper_code(model_id: str, policy: Optional[StudioPolicy] = None) -> bool:
    pol = policy or get_studio_policy()
    lo, hi = pol.firewall.velvetcaliper.series_range
    m = re.search(r"(?<![A-Za-z0-9])MW_(\d{1,3})(?![0-9])", str(model_id or ""), re.I)
    if m and lo <= int(m.group(1)) <= hi:
        return True
    low = str(model_id or "").lower()
    return any(tok in low for tok in ("velvetcaliper", "velvet_caliper", "vc_"))


# ---------------------------------------------------------------------------
# AST-Backed Strictly Read-Only Repo Policy Drift Scanner
# ---------------------------------------------------------------------------


@dataclass
class PolicyDriftFinding:
    rule_id: str
    file: str
    line: int
    severity: str  # "error" | "warning" | "info"
    policy_key: str
    expected: str
    observed: str
    message: str
    remediation: str = ""


@dataclass
class RepoDriftReport:
    repo_root: str
    policy_version: str
    files_scanned: List[str] = field(default_factory=list)
    files_missing: List[str] = field(default_factory=list)
    checks_passed: List[str] = field(default_factory=list)
    findings: List[PolicyDriftFinding] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "warning")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "repo_root": self.repo_root,
            "policy_version": self.policy_version,
            "files_scanned": self.files_scanned,
            "files_missing": self.files_missing,
            "checks_passed_count": len(self.checks_passed),
            "checks_passed": self.checks_passed,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "finding_count": len(self.findings),
            "findings": [asdict(f) for f in self.findings],
        }

    def to_markdown(self) -> str:
        lines = [
            f"### Repo Policy Drift Audit (policy `{self.policy_version}`)",
            f"- Scanned: **{len(self.files_scanned)}** modules | Passed checks: **{len(self.checks_passed)}** | "
            f"Errors: **{self.error_count}** | Warnings: **{self.warning_count}**",
            "",
            "| Severity | Rule ID | File:Line | Policy Key | Expected | Observed |",
            "| :---: | :--- | :--- | :--- | :--- | :--- |",
        ]
        for f in self.findings:
            lines.append(
                f"| **{f.severity.upper()}** | `{f.rule_id}` | `{f.file}:{f.line}` | "
                f"`{f.policy_key}` | {f.expected} | {f.observed} |"
            )
        if not self.findings:
            lines.append("| PASS | — | — | All checked rules | — | 0 drifts |")
        return "\n".join(lines)


def _find_line(text: str, needle: str) -> int:
    idx = text.find(needle)
    if idx < 0:
        return 1
    return text.count("\n", 0, idx) + 1


def _ast_parse_safe(text: str) -> Optional[ast.Module]:
    try:
        return ast.parse(text)
    except SyntaxError:
        return None


def _ast_const_assignments(tree: ast.Module) -> Dict[str, Tuple[Any, int]]:
    """Extract top-level literal assignments (`X = 50`, `X: float = 0.088`, tuples/lists/sets/dicts)."""
    out: Dict[str, Tuple[Any, int]] = {}
    for node in tree.body:
        target_name: Optional[str] = None
        val_node: Optional[ast.AST] = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name = node.targets[0].id
            val_node = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            target_name = node.target.id
            val_node = node.value
        if target_name and val_node is not None:
            try:
                val = ast.literal_eval(val_node)
                out[target_name] = (val, int(getattr(node, "lineno", 1)))
            except Exception:
                # Try extracting string literals inside set/tuple/sorted(...) expressions!
                strings = _collect_string_literals(val_node)
                if strings:
                    out[target_name] = (tuple(strings), int(getattr(node, "lineno", 1)))
    return out


def _collect_string_literals(node: ast.AST) -> List[str]:
    out: List[str] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            out.append(sub.value)
    return out


def _collect_string_literals_with_lines(node: ast.AST) -> List[Tuple[str, int]]:
    out: List[Tuple[str, int]] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            out.append((sub.value, int(getattr(sub, "lineno", 1))))
    return out


def _extract_env_default_int(tree: ast.Module, env_var: str) -> Optional[Tuple[int, int]]:
    """Find `os.environ.get(env_var, <default>)` via AST across the entire module."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get":
            if len(node.args) >= 2 and isinstance(node.args[0], ast.Constant) and node.args[0].value == env_var:
                dv = node.args[1]
                if isinstance(dv, ast.Constant):
                    try:
                        return int(str(dv.value)), int(getattr(node, "lineno", 1))
                    except ValueError:
                        pass
    return None


def _is_orange_rgb(rgb: Any) -> bool:
    if not isinstance(rgb, (tuple, list)) or len(rgb) != 3:
        return False
    try:
        r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
    except (TypeError, ValueError):
        return False
    return (r > b + 25.0) and (r > 120.0)


def _check_port_module(
    rep: RepoDriftReport,
    rel: str,
    tree: ast.Module,
    txt: str,
    *,
    rule_id: str,
    policy_key: str,
    expected_port: int,
    env_var: Optional[str] = None,
    call_kw: bool = False,
) -> None:
    found: Optional[Tuple[int, int]] = None
    if env_var:
        found = _extract_env_default_int(tree, env_var)
    if found is None and call_kw:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "run":
                for kw in node.keywords:
                    if kw.arg == "port" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, int):
                        found = (int(kw.value.value), int(getattr(node, "lineno", 1)))
                        break
    if found is None:
        m = re.search(r"port\s*=\s*(\d{4,5})", txt)
        if m:
            found = (int(m.group(1)), _find_line(txt, m.group(0)))

    if found is not None and found[0] == expected_port:
        rep.checks_passed.append(f"{rule_id}_ok")
    else:
        obs = str(found[0]) if found is not None else "NOT_FOUND"
        ln = found[1] if found is not None else 1
        rep.findings.append(
            PolicyDriftFinding(
                rule_id=rule_id,
                file=rel,
                line=ln,
                severity="error",
                policy_key=policy_key,
                expected=str(expected_port),
                observed=obs,
                message=f"Port default in `{rel}` is {obs}, expected {expected_port}.",
                remediation=f"Load default port from `studio_policy.{policy_key}` ({expected_port}).",
            )
        )


def audit_repo_policy_drift(
    repo_root: Optional[Union[str, Path]] = None,
    policy: Optional[StudioPolicy] = None,
) -> RepoDriftReport:
    """
    Strictly READ-ONLY AST + semantic policy drift scanner checking all 12 canonical
    studio modules against `studio_policy.yaml`.
    """
    pol = policy or get_studio_policy()
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]
    rep = RepoDriftReport(repo_root=str(root), policy_version=pol.policy_version)

    target_rel_map = {
        "audit_rules_v2": "cosplaydad/publishing/audit_rules_v2.py",
        "reality_audit": "cosplaydad/publishing/reality_audit.py",
        "primed_builder": "cosplaydad/publishing/primed_builder.py",
        "maker_mark": "cosplaydad/cad/maker_mark.py",
        "pack_3mf": "cosplaydad/cad/pack_3mf.py",
        "grimdad_lockup": "cosplaydad/media/grimdad_lockup.py",
        "cover_style_engine": "cosplaydad/media/cover_style_engine.py",
        "mw_seo_engine": "cosplaydad/seo/mw_seo_engine.py",
        "command_center": "cosplaydad/ops/command_center.py",
        "scheduler_schemas": "cosplaydad/ops/scheduler/schemas.py",
        "forge_server": "forge_studio/server.py",
        "gem_studio": "gem_image_studio/app.py",
    }
    optional_helper_rel = "cosplaydad/publishing/ip_and_seo.py"

    texts: Dict[str, str] = {}
    trees: Dict[str, ast.Module] = {}
    consts: Dict[str, Dict[str, Tuple[Any, int]]] = {}

    for key, rel in target_rel_map.items():
        path = root / rel
        if path.is_file():
            rep.files_scanned.append(rel)
            txt = path.read_text(encoding="utf-8", errors="replace")
            texts[key] = txt
            t = _ast_parse_safe(txt)
            if t is not None:
                trees[key] = t
                consts[key] = _ast_const_assignments(t)
        else:
            rep.files_missing.append(rel)

    # Also read ip_and_seo.py read-only so TERRAIN_IP_REDLIST = BANNED_IP_TOKENS | {...} resolves accurately
    ip_seo_tokens: Set[str] = set()
    ip_seo_path = root / optional_helper_rel
    if ip_seo_path.is_file():
        ip_t = _ast_parse_safe(ip_seo_path.read_text(encoding="utf-8", errors="replace"))
        if ip_t is not None:
            ip_c = _ast_const_assignments(ip_t)
            if "BANNED_IP_TOKENS" in ip_c and isinstance(ip_c["BANNED_IP_TOKENS"][0], (list, tuple, set)):
                ip_seo_tokens = {str(x).lower() for x in ip_c["BANNED_IP_TOKENS"][0]}

    # 1. Ports: Forge Studio (5056), Command Center (5055), Gem Image Studio (5050)
    if "forge_server" in trees:
        _check_port_module(
            rep, target_rel_map["forge_server"], trees["forge_server"], texts["forge_server"],
            rule_id="drift_forge_port", policy_key="ports.forge_studio",
            expected_port=pol.ports.forge_studio, env_var="FORGE_PORT",
        )
    if "command_center" in trees:
        _check_port_module(
            rep, target_rel_map["command_center"], trees["command_center"], texts["command_center"],
            rule_id="drift_command_center_port", policy_key="ports.command_center",
            expected_port=pol.ports.command_center, env_var="COSPLAYDAD_HUB_PORT",
        )
    if "gem_studio" in trees:
        _check_port_module(
            rep, target_rel_map["gem_studio"], trees["gem_studio"], texts["gem_studio"],
            rule_id="drift_gem_studio_port", policy_key="ports.gem_image_studio",
            expected_port=pol.ports.gem_image_studio, call_kw=True,
        )

    # 2. grimdad_lockup.py — 8.8% height target, [7%..9%] bounds, blue-only (zero orange)
    if "grimdad_lockup" in consts:
        rel = target_rel_map["grimdad_lockup"]
        cm = consts["grimdad_lockup"]
        txt = texts["grimdad_lockup"]
        v_tgt = cm.get("DEFAULT_LOCKUP_HEIGHT_FRAC")
        if v_tgt and isinstance(v_tgt[0], (int, float)) and abs(float(v_tgt[0]) - pol.grimdad.lockup.height_frac_target) < 1e-4:
            rep.checks_passed.append("grimdad_lockup.height_frac_target")
        else:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_grimdad_lockup_height",
                    file=rel,
                    line=v_tgt[1] if v_tgt else 1,
                    severity="error",
                    policy_key="grimdad.lockup.height_frac_target",
                    expected=str(pol.grimdad.lockup.height_frac_target),
                    observed=str(v_tgt[0] if v_tgt else "NOT_FOUND"),
                    message="GrimDad lockup height target disagrees with policy (8.8%).",
                    remediation="Sync DEFAULT_LOCKUP_HEIGHT_FRAC with studio_policy.grimdad.lockup.height_frac_target.",
                )
            )
        rgb_drifts = []
        for cname in ("BAND_DARK_RGB", "BYLINE_RGB"):
            entry = cm.get(cname)
            if entry and _is_orange_rgb(entry[0]):
                rgb_drifts.append((cname, entry[0], entry[1]))
        if rgb_drifts:
            cname, rgb_val, ln = rgb_drifts[0]
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_grimdad_lockup_orange",
                    file=rel,
                    line=ln,
                    severity="error",
                    policy_key="grimdad.lockup.orange_allowed",
                    expected="Blue-only RGB (orange_allowed=False)",
                    observed=f"{cname}={rgb_val}",
                    message=f"Warm/orange RGB detected in GrimDad lockup constant `{cname}`.",
                    remediation="Keep GrimDad lockup strictly glacier/ice blue (B > R, zero orange).",
                )
            )
        else:
            rep.checks_passed.append("grimdad_lockup.blue_only_rgb")
        # Subtle docstring vs constant check (info only — never a false-positive error)
        if re.search(r"default\s+8\.0%", txt, re.I) and v_tgt and abs(float(v_tgt[0]) - 0.088) < 1e-4:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="info_grimdad_lockup_docstring",
                    file=rel,
                    line=_find_line(txt, "8.0%"),
                    severity="info",
                    policy_key="grimdad.lockup.height_frac_target",
                    expected="8.8% in docstring matching DEFAULT_LOCKUP_HEIGHT_FRAC=0.088",
                    observed="docstring mentions 'default 8.0%'",
                    message="Docstring says 'default 8.0%' while constant is 0.088 (8.8%).",
                    remediation="Update module docstring from 8.0% to 8.8%.",
                )
            )

    # 3. cover_style_engine.py — Hero 75-85% framing band
    if "cover_style_engine" in consts:
        rel = target_rel_map["cover_style_engine"]
        cm = consts["cover_style_engine"]
        hmin = cm.get("HERO_HEIGHT_MIN_FRAC")
        hmax = cm.get("HERO_HEIGHT_MAX_FRAC")
        if (
            hmin
            and hmax
            and abs(float(hmin[0]) - pol.covers.hero_height_frac_min) < 1e-4
            and abs(float(hmax[0]) - pol.covers.hero_height_frac_max) < 1e-4
        ):
            rep.checks_passed.append("cover_style_engine.hero_height_75_85")
        else:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_cover_hero_height",
                    file=rel,
                    line=hmin[1] if hmin else 1,
                    severity="error",
                    policy_key="covers.hero_height_frac_min/max",
                    expected=f"[{pol.covers.hero_height_frac_min}, {pol.covers.hero_height_frac_max}]",
                    observed=f"[{hmin[0] if hmin else None}, {hmax[0] if hmax else None}]",
                    message="Cover hero height band disagrees with policy [0.75, 0.85].",
                    remediation="Sync HERO_HEIGHT_MIN_FRAC/MAX_FRAC with studio_policy.covers.",
                )
            )

    # 4. mw_seo_engine.py — TITLE_MAX == 50 & GrimDad collection URL
    if "mw_seo_engine" in consts:
        rel = target_rel_map["mw_seo_engine"]
        cm = consts["mw_seo_engine"]
        tmax = cm.get("TITLE_MAX")
        if tmax and tmax[0] == pol.makerworld.title_max_chars:
            rep.checks_passed.append("mw_seo_engine.title_max_50")
        else:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_seo_title_max",
                    file=rel,
                    line=tmax[1] if tmax else 1,
                    severity="error",
                    policy_key="makerworld.title_max_chars",
                    expected=str(pol.makerworld.title_max_chars),
                    observed=str(tmax[0] if tmax else "NOT_FOUND"),
                    message="mw_seo_engine TITLE_MAX disagrees with 50-char MakerWorld cap.",
                    remediation="Load TITLE_MAX from studio_policy.makerworld.title_max_chars.",
                )
            )
        gurl = cm.get("GRIMDAD_COLLECTION_URL")
        if gurl and gurl[0] == pol.grimdad.collection_url:
            rep.checks_passed.append("mw_seo_engine.grimdad_collection_url")
        elif gurl:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_seo_grimdad_url",
                    file=rel,
                    line=gurl[1],
                    severity="error",
                    policy_key="grimdad.collection_url",
                    expected=pol.grimdad.collection_url,
                    observed=str(gurl[0]),
                    message="GRIMDAD_COLLECTION_URL disagrees with policy.",
                    remediation="Sync GRIMDAD_COLLECTION_URL with studio_policy.grimdad.collection_url.",
                )
            )

    # 5. maker_mark.py — CD3D permanently retired + >= 20.0 mm minimum shield width enforced
    if "maker_mark" in trees:
        rel = target_rel_map["maker_mark"]
        tree = trees["maker_mark"]
        fn_defs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        if "make_mini_stamp_mask" in fn_defs:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_maker_mark_cd3d_fn",
                    file=rel,
                    line=int(fn_defs["make_mini_stamp_mask"].lineno),
                    severity="warning",
                    policy_key="maker_marks.cosplaydad3d.banned_marks",
                    expected="CD3D permanently retired (no public CD3D mask generator)",
                    observed="def make_mini_stamp_mask(...) still publicly exposed",
                    message="Legacy CD3D generator `make_mini_stamp_mask` is still callable.",
                    remediation="Remove or raise ValueError inside `make_mini_stamp_mask` so CD3D cannot be generated.",
                )
            )
        else:
            rep.checks_passed.append("maker_mark.no_cd3d_public_fn")

        # Verify write_vgroove_cutter_stl enforces min_width_mm >= 20.0
        cutter_fn = fn_defs.get("write_vgroove_cutter_stl")
        has_20mm_guard = False
        if cutter_fn is not None:
            for sub in ast.walk(cutter_fn):
                if isinstance(sub, ast.Compare):
                    cmp_src = ast.unparse(sub) if hasattr(ast, "unparse") else ""
                    if "shield_width_mm" in cmp_src and ("20" in cmp_src or "MIN_SHIELD_WIDTH" in cmp_src):
                        has_20mm_guard = True
                        break
        if has_20mm_guard:
            rep.checks_passed.append("maker_mark.min_width_20mm_guard")
        else:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_maker_mark_min_width_guard",
                    file=rel,
                    line=int(cutter_fn.lineno) if cutter_fn else 1,
                    severity="error",
                    policy_key="maker_marks.cosplaydad3d.min_width_mm",
                    expected=f"Runtime guard rejecting shield_width_mm < {pol.maker_marks.cosplaydad3d.min_width_mm} mm",
                    observed="No runtime shield_width_mm < 20.0 check in write_vgroove_cutter_stl",
                    message="write_vgroove_cutter_stl allows shield_width_mm < 20.0 mm silently.",
                    remediation="Raise ValueError when shield_width_mm < studio_policy.maker_marks.cosplaydad3d.min_width_mm.",
                )
            )

    # 6. pack_3mf.py — Zero rejected Bambu presets (catches `0.12mm High Quality @BBL P2S`!)
    if "pack_3mf" in trees:
        rel = target_rel_map["pack_3mf"]
        tree = trees["pack_3mf"]
        rejected_low = {r.lower(): r for r in pol.presets.rejected_presets}
        bad_hits: List[Tuple[str, int]] = []
        has_std_p2s = False
        for lit, ln in _collect_string_literals_with_lines(tree):
            low = lit.strip().lower()
            if low in rejected_low:
                bad_hits.append((lit, ln))
            if low == "0.20mm standard @bbl p2s":
                has_std_p2s = True
        if bad_hits:
            lit, ln = bad_hits[0]
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_pack3mf_rejected_preset",
                    file=rel,
                    line=ln,
                    severity="error",
                    policy_key="presets.rejected_presets",
                    expected="Only MakerWorld-accepted stock presets (e.g. '0.12mm Fine @BBL P2S', '0.20mm Standard @BBL P2S')",
                    observed=f"Rejected preset literal {lit!r}",
                    message=f"`{rel}` references MakerWorld-rejected preset {lit!r}.",
                    remediation="Replace with stock Bambu preset validated by studio_policy.validate_preset().",
                )
            )
        else:
            rep.checks_passed.append("pack_3mf.no_rejected_presets")
        if has_std_p2s:
            rep.checks_passed.append("pack_3mf.has_standard_p2s_preset")

    # 7. audit_rules_v2.py — Boost Me lock, 500 chars, GrimDad IP redlist (incl. OPR/Trench Crusade/MORK BORG), Nora firewall
    if "audit_rules_v2" in trees:
        rel = target_rel_map["audit_rules_v2"]
        txt = texts["audit_rules_v2"]
        cm = consts["audit_rules_v2"]

        if re.search(r'!= *["\']boost me["\']', txt, re.I):
            rep.checks_passed.append("audit_rules_v2.boost_title_locked")
        else:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_audit_v2_boost_title",
                    file=rel,
                    line=_find_line(txt, "boost"),
                    severity="error",
                    policy_key="makerworld.boost_title_locked",
                    expected=pol.makerworld.boost_title_locked,
                    observed="Boost Me title lock comparison missing",
                    message="audit_rules_v2 does not enforce locked 'Boost Me' title.",
                    remediation="Compare Boost Title against studio_policy.makerworld.boost_title_locked.",
                )
            )

        # Terrain IP redlist check (merges local TERRAIN_IP_REDLIST + imported BANNED_IP_TOKENS)
        t_entry = cm.get("TERRAIN_IP_REDLIST")
        local_ip = {str(x).lower() for x in t_entry[0]} if t_entry and isinstance(t_entry[0], (tuple, list, set)) else set()
        combined_ip = local_ip | ip_seo_tokens
        core_games = ("gw", "warhammer", "40k", "opr", "trench crusade", "mork borg", "d&d")
        missing_games = [g for g in core_games if g not in combined_ip]
        if missing_games:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_audit_v2_terrain_ip_redlist",
                    file=rel,
                    line=t_entry[1] if t_entry else 1,
                    severity="error",
                    policy_key="grimdad.banned_third_party_game_names",
                    expected=f"All standing GrimDad IP red-list games: {list(core_games)}",
                    observed=f"Missing: {missing_games}",
                    message=f"TERRAIN_IP_REDLIST is missing Kevin-banned game name(s): {missing_games}.",
                    remediation="Source TERRAIN_IP_REDLIST directly from studio_policy.grimdad.banned_third_party_game_names.",
                )
            )
        else:
            rep.checks_passed.append("audit_rules_v2.terrain_ip_redlist_complete")

        # VelvetCaliper leak list check
        n_entry = cm.get("COSPLAYDAD_FORBIDDEN_NORA_LEAKS")
        nora_toks = {str(x).lower() for x in n_entry[0]} if n_entry and isinstance(n_entry[0], (tuple, list, set)) else set()
        missing_nora = [t for t in ("velvetcaliper", "nora", "cults3d", "accessories.html") if t not in nora_toks]
        if missing_nora:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_audit_v2_nora_firewall_tokens",
                    file=rel,
                    line=n_entry[1] if n_entry else 1,
                    severity="warning",
                    policy_key="firewall.velvetcaliper.blocked_tokens",
                    expected="Contains velvetcaliper, nora, cults3d, accessories.html",
                    observed=f"Missing: {missing_nora}",
                    message=f"COSPLAYDAD_FORBIDDEN_NORA_LEAKS omits required firewall token(s): {missing_nora}.",
                    remediation="Sync COSPLAYDAD_FORBIDDEN_NORA_LEAKS with studio_policy.firewall.velvetcaliper.blocked_tokens.",
                )
            )
        else:
            rep.checks_passed.append("audit_rules_v2.nora_firewall_complete")

    # 8. primed_builder.py — tag slice cap <= 10 (catches real live `out[:22]` drift!)
    if "primed_builder" in trees:
        rel = target_rel_map["primed_builder"]
        tree = trees["primed_builder"]
        fn_defs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        tag_fn = fn_defs.get("build_ip_safe_tags")
        bad_slice: Optional[Tuple[int, int]] = None
        if tag_fn is not None:
            for sub in ast.walk(tag_fn):
                if isinstance(sub, ast.Return) and isinstance(sub.value, ast.Subscript) and isinstance(sub.value.slice, ast.Slice):
                    up = sub.value.slice.upper
                    if isinstance(up, ast.Constant) and isinstance(up.value, int) and up.value > pol.makerworld.exact_tag_count:
                        bad_slice = (int(up.value), int(getattr(sub, "lineno", tag_fn.lineno)))
                        break
        if bad_slice is not None:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_primed_builder_tag_cap",
                    file=rel,
                    line=bad_slice[1],
                    severity="error",
                    policy_key="makerworld.exact_tag_count",
                    expected=f"<= {pol.makerworld.exact_tag_count} tags",
                    observed=f"out[:{bad_slice[0]}] ({bad_slice[0]} tags)",
                    message=f"build_ip_safe_tags returns up to {bad_slice[0]} tags (MakerWorld cap is {pol.makerworld.exact_tag_count}).",
                    remediation="Cap returned tags at studio_policy.makerworld.exact_tag_count (10) and drop brand-waste tags.",
                )
            )
        else:
            rep.checks_passed.append("primed_builder.tag_cap_10")

    # 9. reality_audit.py — Boost Me standard + Dec 28 franchise-in-cosplay-title ruling
    if "reality_audit" in trees:
        rel = target_rel_map["reality_audit"]
        txt = texts["reality_audit"]
        cm = consts["reality_audit"]
        if re.search(r"boost\s*me", txt, re.I):
            rep.checks_passed.append("reality_audit.boost_me_present")
        else:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_reality_audit_missing_boost_me",
                    file=rel,
                    line=1,
                    severity="warning",
                    policy_key="makerworld.boost_title_locked",
                    expected="Checks Boost Title == 'Boost Me' & message <= 500 chars",
                    observed="No Boost Me check in legacy reality_audit.py",
                    message="Legacy reality_audit.py lacks Kevin's Dec 28 Boost Me check (only audit_rules_v2 checks it).",
                    remediation="Wire studio_policy.validate_boost() into reality_audit.py or delegate to audit_rules_v2.",
                )
            )
        tf_entry = cm.get("TITLE_FRANCHISE_TOKENS")
        if tf_entry and pol.makerworld.franchise_names_in_cosplay_titles_allowed:
            tf_toks = {str(x).lower() for x in tf_entry[0]} if isinstance(tf_entry[0], (tuple, list, set)) else set()
            if "genshin" in tf_toks:
                rep.findings.append(
                    PolicyDriftFinding(
                        rule_id="drift_reality_audit_cosplay_franchise_ban",
                        file=rel,
                        line=tf_entry[1],
                        severity="warning",
                        policy_key="makerworld.franchise_names_in_cosplay_titles_allowed",
                        expected="Franchise/anime names allowed in cosplay titles Kevin chose (Dec 28 ruling); only GrimDad bans game names",
                        observed="TITLE_FRANCHISE_TOKENS unconditionally flags 'genshin' etc.",
                        message="Legacy TITLE_FRANCHISE_TOKENS conflicts with Kevin's Dec 28 cosplay franchise title ruling.",
                        remediation="Scope franchise red-list to IP-safe / GrimDad lines per studio_policy.yaml.",
                    )
                )

    # 10. ops/scheduler/schemas.py — Standard presets & owned workshop fleet (2x P2S + H2S)
    if "scheduler_schemas" in trees:
        rel = target_rel_map["scheduler_schemas"]
        cm = consts["scheduler_schemas"]
        txt = texts["scheduler_schemas"]
        p2s_c = cm.get("STANDARD_PRESET_P2S")
        a1m_c = cm.get("STANDARD_PRESET_A1M")
        if (
            p2s_c
            and a1m_c
            and p2s_c[0] in pol.presets.allowed_standard
            and a1m_c[0] in pol.presets.allowed_standard
        ):
            rep.checks_passed.append("scheduler_schemas.standard_presets")
        else:
            rep.findings.append(
                PolicyDriftFinding(
                    rule_id="drift_scheduler_presets",
                    file=rel,
                    line=p2s_c[1] if p2s_c else 1,
                    severity="error",
                    policy_key="presets.allowed_standard",
                    expected=str(list(pol.presets.allowed_standard)),
                    observed=f"P2S={p2s_c[0] if p2s_c else None}, A1M={a1m_c[0] if a1m_c else None}",
                    message="Scheduler standard preset constants disagree with policy.",
                    remediation="Sync STANDARD_PRESET_P2S/A1M with studio_policy.presets.allowed_standard.",
                )
            )
        fn_defs = {n.name: n for n in trees["scheduler_schemas"].body if isinstance(n, ast.FunctionDef)}
        fl_fn = fn_defs.get("default_printer_fleet")
        if fl_fn is not None:
            lits = set(_collect_string_literals(fl_fn))
            if "h2s" in lits and "p2s_1" in lits:
                rep.checks_passed.append("scheduler_schemas.owned_fleet_2xp2s_h2s")
            else:
                rep.findings.append(
                    PolicyDriftFinding(
                        rule_id="drift_scheduler_default_fleet",
                        file=rel,
                        line=int(fl_fn.lineno),
                        severity="warning",
                        policy_key="presets.owned_workshop_fleet",
                        expected="Default owned fleet: 2x P2S (p2s_1, p2s_2) + 1x H2S (h2s)",
                        observed="default_printer_fleet() still returns legacy p2s + a1m",
                        message="default_printer_fleet() in schemas.py lags Kevin's actual 2x P2S + 1x H2S fleet.",
                        remediation="Generate default_printer_fleet() from studio_policy.presets.owned_workshop_fleet.",
                    )
                )

    return rep


def _cli(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="cd3d policy-check",
        description="@CosplayDad3D Studio Policy Loader & Drift Auditor",
    )
    ap.add_argument("--policy", default=str(DEFAULT_POLICY_PATH))
    ap.add_argument("--audit-drift", action="store_true", help="Run AST + semantic read-only repo drift audit")
    ap.add_argument("--markdown", action="store_true", help="Render drift audit as Markdown")
    ap.add_argument("--repo-root", default=None, help="Optional repository root override")
    ap.add_argument("--json", action="store_true", help="Emit canonical studio policy as JSON")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if error-level drift findings exist")
    args = ap.parse_args(list(argv) if argv is not None else None)

    pol = load_policy(args.policy)
    if args.audit_drift:
        rep = audit_repo_policy_drift(args.repo_root, pol)
        if args.markdown:
            print(rep.to_markdown())
        else:
            print(json.dumps(rep.to_dict(), indent=2))
        if args.strict and any(f.severity == "error" for f in rep.findings):
            return 1
        return 0
    if args.json:
        print(dump_policy_json(pol))
    else:
        print(dump_policy_yaml(pol))
    return 0


main = _cli


if __name__ == "__main__":
    raise SystemExit(_cli())
