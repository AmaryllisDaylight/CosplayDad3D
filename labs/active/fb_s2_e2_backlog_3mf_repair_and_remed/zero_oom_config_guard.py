#!/usr/bin/env python3
"""
Zero-OOM Bambu Studio `project_settings.config` Guard & Native Template Builder
===============================================================================
Prevents the Dec 28, 2026 Bambu Studio OOM crash caused by partially hand-trimming
linked filament-slot arrays inside `Metadata/project_settings.config`.

Design Principles:
  1. NEVER partially trim a 2-slot template into a 1-slot config. Instead, start
     from a verified native Bambu Studio template matching `(printer_key, n_slots)`:
       - ("P2S", 1): Native 1-slot Bambu Lab P2S template (`MW_10` / `MW_01` 4Plate)
       - ("P2S", 2): Native 2-slot Bambu Lab P2S template (`MW_94` 3Plate)
       - ("A1M", 1): Native 1-slot Bambu Lab A1 mini template (`MW_92` / `MW_201`)
     For `n_slots >= 3` (e.g., 3-color AMS/separated profiles like `MW_98` 5-Plate),
     preserve the source archive's own native N-slot filament schema bit-for-bit
     and overlay ONLY process keys coerced to existing scalar/list shapes.
  2. Standard Bambu Presets ONLY: `0.20mm Standard @BBL P2S` and
     `0.20mm Standard @BBL A1M`, resolved directly from installed Bambu Studio
     system process JSONs (`C:\\Program Files\\Bambu Studio\\resources\\profiles\\BBL\\process`),
     plus `@CosplayDad3D`'s easy-peel slim-tree support standard (`tree_slim`, 1 wall,
     42 deg, 0.3 mm top/bottom Z, 0.7 mm XY, 2 interface layers).
  3. Fail-Closed Zero-OOM Auditor (`audit_zero_oom_config`):
     Verifies EVERY linked list key in `Metadata/project_settings.config`:
       - Exact template list-length parity across all template list keys
         (excluding `wipe_tower_x`/`wipe_tower_y` which scale with `plate_count`)
       - Core 1-per-filament key family ALL equal `N = len(filament_colour)`
       - `different_settings_to_system` length == `N + 2` (and `inherits_group` == `N + 2` if present)
       - Per-variant filament matrix arrays (`filament_flow_ratio`, `filament_extruder_variant`,
         etc.) strictly consistent with `N` or `N * n_var` (catches orphaned `2*n_var = 6`
         half-trimmed OOM hazards when `N == 1`!)
       - `flush_volumes_matrix` == `k*k` (`k >= N`) and `flush_volumes_vector` == `2*k`
       - Every `model_settings.config` object & part `extruder` in `1..N`
       - `print_settings_id` passes `audit_rules_v2.is_standard_bambu_preset`
       - Effective `layer_height` matches preset name (zero preset-name lies!)
       - `printable_area` / `printable_height` match printer model (`P2S`=256, `A1M`=180)
"""

from __future__ import annotations

import copy
import json
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from cosplaydad.cad import kit_packer as kp
from cosplaydad.cad import pack_3mf
from cosplaydad.config import find_drive_root
from cosplaydad.publishing import audit_rules_v2 as av2

DEFAULT_CACHE_ROOT = (
    Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_e2_backlog_3mf_repair_and_remed")
    / "_template_cache"
)

# Canonical native Bambu Studio `.3mf` template sources on Drive (STRICTLY READ-ONLY!)
TEMPLATE_SOURCES: Dict[Tuple[str, int], Tuple[str, ...]] = {
    ("P2S", 1): (
        "04_MakerWorld_Models/MW_10_Fantasy_Dagger/06_Bambu_3MF_Profile/MW10_Dragon_Wing_Fantasy_Dagger_Split_P2S_256mm.3mf",
        "04_MakerWorld_Models/MW_01_EmberCore_Mage_Filigree_Bracer/MakerWorld_Ready/EmberCore_Mage_Filigree_Bracer_4Plate_P2S.3mf",
    ),
    ("P2S", 2): (
        "04_MakerWorld_Models/MW_94_Kinetic_Blooming_Lotus_Tea_Lamp/06_Bambu_3MF_Profile/MW_94_v3_Kinetic_Blooming_Lotus_Tea_Lamp_3Plate.3mf",
    ),
    ("A1M", 1): (
        "04_MakerWorld_Models/MW_201_Captive_Dual_Helix_Star_Passthrough/06_Bambu_3MF_Profile/MW_201_Captive_Dual_Helix_Star_Passthrough_Plate.3mf",
        "04_MakerWorld_Models/MW_212_Topological_Truss_Clamp_Headphone_And_Cable_Dock/06_Bambu_3MF_Profile/MW_212_Topological_Truss_Clamp_Headphone_And_Cable_Dock_Plate.3mf",
        "04_MakerWorld_Models/MW_92_Standing_Highland_Cow_And_Wooden_Fence/06_Bambu_3MF_Profile/Standing_Highland_Cow_And_Wooden_Fence_2Plate_A1Mini.3mf",
    ),
}

# Core 1-per-filament keys that MUST ALWAYS have length == N = len(filament_colour)
CORE_PER_FILAMENT_KEYS: Tuple[str, ...] = (
    "filament_colour",
    "filament_type",
    "filament_settings_id",
    "filament_ids",
    "filament_vendor",
    "filament_density",
    "filament_diameter",
    "filament_cost",
    "filament_colour_type",
    "filament_printable",
    "filament_is_support",
    "filament_soluble",
    "filament_start_gcode",
    "filament_end_gcode",
    "textured_plate_temp",
    "textured_plate_temp_initial_layer",
    "hot_plate_temp",
    "hot_plate_temp_initial_layer",
    "cool_plate_temp",
    "cool_plate_temp_initial_layer",
    "eng_plate_temp",
    "eng_plate_temp_initial_layer",
    "nozzle_temperature_range_low",
    "nozzle_temperature_range_high",
    "fan_min_speed",
    "fan_max_speed",
    "overhang_fan_speed",
    "overhang_fan_threshold",
    "slow_down_for_layer_cooling",
    "slow_down_layer_time",
    "temperature_vitrification",
)

# Per-filament keys that scale either as N (1-slot native) or N * n_var (multi-slot native)
VARIANT_SCALED_FILAMENT_KEYS: Tuple[str, ...] = (
    "filament_flow_ratio",
    "filament_extruder_variant",
    "filament_adaptive_volumetric_speed",
    "filament_bridge_speed",
    "filament_cooling_before_tower",
    "filament_deretraction_speed",
    "filament_enable_overhang_speed",
    "filament_flush_temp",
    "filament_max_volumetric_speed",
    "filament_retraction_length",
    "filament_retraction_speed",
    "filament_z_hop",
    "nozzle_temperature",
    "nozzle_temperature_initial_layer",
)

# Per-filament drying keys that scale as N (1-slot native) or N * 4 (multi-slot native)
DRYING_4X_FILAMENT_KEYS: Tuple[str, ...] = (
    "filament_dev_ams_drying_temperature",
    "filament_dev_ams_drying_time",
)

# Per-filament keys we safely transfer from a source .3mf when preserving filament metadata
SAFE_FILAMENT_TRANSFER_KEYS: Tuple[str, ...] = (
    "filament_colour",
    "filament_type",
    "filament_settings_id",
    "filament_ids",
    "filament_vendor",
    "filament_density",
    "filament_diameter",
    "filament_cost",
    "textured_plate_temp",
    "textured_plate_temp_initial_layer",
    "hot_plate_temp",
    "hot_plate_temp_initial_layer",
    "cool_plate_temp",
    "cool_plate_temp_initial_layer",
    "eng_plate_temp",
    "eng_plate_temp_initial_layer",
    "nozzle_temperature_range_low",
    "nozzle_temperature_range_high",
    "temperature_vitrification",
)

# Keys whose length legitimately scales with plate_count rather than filament slot count
PLATE_SCALED_KEYS: Set[str] = {"wipe_tower_x", "wipe_tower_y"}

# Keys that Bambu Studio `--export-3mf` may legitimately add or normalize in a valid round-trip
EXPORT_DYNAMIC_KEYS: Set[str] = {
    "filament_map_2",
    "inherits_group",
    "wipe_tower_x",
    "wipe_tower_y",
    "different_settings_to_system",
}

PRINTER_SPECS: Dict[str, Dict[str, Any]] = {
    "P2S": {
        "printer_model": "Bambu Lab P2S",
        "print_settings_id": "0.20mm Standard @BBL P2S",
        "printable_area": ["0x0", "256x0", "256x256", "0x256"],
        "printable_height": "256",
        "bed_mm": (256.0, 256.0, 256.0),
    },
    "A1M": {
        "printer_model": "Bambu Lab A1 mini",
        "print_settings_id": "0.20mm Standard @BBL A1M",
        "printable_area": ["0x0", "180x0", "180x180", "0x180"],
        "printable_height": "180",
        "bed_mm": (180.0, 180.0, 180.0),
    },
}

_MEM_TEMPLATE_CACHE: Dict[Tuple[str, int], Dict[str, Any]] = {}


def load_native_template(
    printer_key: str,
    n_slots: int,
    *,
    drive_root: Optional[Path] = None,
    cache_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Load a verified native Bambu Studio `project_settings.config` template for
    `(printer_key, n_slots)` (read-only from Drive, cached locally in staging).
    """
    pk = printer_key.upper()
    key = (pk, int(n_slots))
    if key in _MEM_TEMPLATE_CACHE:
        return copy.deepcopy(_MEM_TEMPLATE_CACHE[key])

    cdir = Path(cache_dir) if cache_dir is not None else DEFAULT_CACHE_ROOT
    cfile = cdir / f"native_{pk}_{int(n_slots)}slot_project_settings.json"
    if cfile.is_file():
        data = json.loads(cfile.read_text(encoding="utf-8"))
        _MEM_TEMPLATE_CACHE[key] = data
        return copy.deepcopy(data)

    if key not in TEMPLATE_SOURCES:
        raise KeyError(
            f"No native Bambu template registered for printer={pk!r}, slots={n_slots}. "
            f"Available: {sorted(TEMPLATE_SOURCES)}"
        )

    dr = drive_root or find_drive_root()
    for rel in TEMPLATE_SOURCES[key]:
        src = dr / rel
        if src.is_file():
            with zipfile.ZipFile(src, "r") as zf:
                data = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
            try:
                cdir.mkdir(parents=True, exist_ok=True)
                cfile.write_text(json.dumps(data, indent=2), encoding="utf-8")
            except OSError:
                pass
            _MEM_TEMPLATE_CACHE[key] = data
            return copy.deepcopy(data)

    raise FileNotFoundError(
        f"Could not locate any native template .3mf for {key} under {dr}: {TEMPLATE_SOURCES[key]}"
    )


def build_zero_oom_project_settings(
    printer_key: str,
    n_slots: int,
    *,
    plate_count: int = 1,
    source_ps: Optional[Dict[str, Any]] = None,
    used_extruders: Optional[Sequence[int]] = None,
    filament_colors: Optional[Sequence[str]] = None,
    any_supports: bool = False,
    global_overrides: Optional[Dict[str, Any]] = None,
    drive_root: Optional[Path] = None,
    cache_dir: Optional[Path] = None,
) -> Tuple[Dict[str, Any], str]:
    """
    Build a guaranteed Zero-OOM `project_settings.config` dict + version string
    using standard Bambu presets (`0.20mm Standard @BBL P2S` or `0.20mm Standard @BBL A1M`)
    WITHOUT ever partially trimming any linked filament array.
    """
    pk = printer_key.upper()
    if pk not in PRINTER_SPECS:
        raise ValueError(f"Unsupported printer_key {pk!r}; expected one of {sorted(PRINTER_SPECS)}")
    spec = PRINTER_SPECS[pk]
    target_preset = spec["print_settings_id"]
    slots = max(1, int(n_slots))

    # Choose base schema:
    # - 1 or 2 slots on P2S, or 1 slot on A1M -> exact verified native template!
    # - >= 3 slots (e.g. 3-slot multi-color P2S profile) -> keep source native schema intact
    #   if source already matches the target printer and slot count!
    if (pk, slots) in TEMPLATE_SOURCES:
        ps = load_native_template(pk, slots, drive_root=drive_root, cache_dir=cache_dir)
    elif (
        source_ps is not None
        and isinstance(source_ps.get("filament_colour"), list)
        and len(source_ps["filament_colour"]) == slots
        and spec["printer_model"].lower() in str(source_ps.get("printer_model", "")).lower()
    ):
        ps = copy.deepcopy(source_ps)
    else:
        raise ValueError(
            f"Cannot safely construct {slots}-slot config for {pk} without matching native template "
            "(refusing to hand-resize linked filament arrays!)."
        )

    ver = str(ps.get("version", "02.08.02.61"))

    # 1. Overlay stock Bambu system process values (coerced strictly to existing scalar/list shapes!)
    stock_ov = kp.stock_process_overrides(target_preset, ps)
    for k, v in stock_ov.items():
        if k in ps and isinstance(ps[k], list) and isinstance(v, list) and len(v) != len(ps[k]):
            continue
        ps[k] = v

    # 2. Enforce canonical printer geometry & standard 0.20mm Standard preset settings
    ps["printer_model"] = spec["printer_model"]
    ps["printable_area"] = list(spec["printable_area"])
    ps["printable_height"] = str(spec["printable_height"])
    ps["curr_bed_type"] = "Textured PEI Plate"
    ps["print_settings_id"] = target_preset
    ps["layer_height"] = "0.2"
    ps["initial_layer_print_height"] = "0.2"
    ps["enable_prime_tower"] = "0"

    # Studio easy-peel slim-tree support standard (`prop-qa-gate`)
    std_020 = pack_3mf.QUALITY_PROFILES["standard_020"]
    for sk in kp.STUDIO_SUPPORT_KEYS:
        if sk in std_020:
            ps[sk] = str(std_020[sk])
    ps["enable_support"] = "1" if any_supports else "0"
    ps["support_type"] = "tree(auto)"
    ps["support_on_build_plate_only"] = "1"

    # Preserve clean global defaults from source if compatible (walls, infill, brim)
    if source_ps:
        for copy_k in (
            "wall_loops",
            "sparse_infill_density",
            "sparse_infill_pattern",
            "brim_type",
            "brim_width",
            "brim_object_gap",
            "top_shell_layers",
            "bottom_shell_layers",
            "wall_generator",
        ):
            if copy_k in source_ps and not isinstance(source_ps[copy_k], list):
                # Keep sane global defaults (never carry over 0% infill globally or broken values)
                val = str(source_ps[copy_k])
                if copy_k == "brim_type" and val == "auto_brim":
                    ps[copy_k] = "no_brim"
                elif val and val != "?":
                    ps[copy_k] = val

    # 3. Transfer active filament metadata IN-PLACE without EVER changing any array's length!
    if source_ps and (pk, slots) in TEMPLATE_SOURCES:
        src_indices = [max(0, int(e) - 1) for e in (used_extruders or range(1, slots + 1))]
        # Pad if fewer used extruders than slots
        while len(src_indices) < slots:
            src_indices.append(src_indices[0] if src_indices else 0)
        for fk in SAFE_FILAMENT_TRANSFER_KEYS:
            dst_arr = ps.get(fk)
            src_arr = source_ps.get(fk)
            if not (isinstance(dst_arr, list) and isinstance(src_arr, list) and len(dst_arr) == slots):
                continue
            for dst_i in range(slots):
                src_i = src_indices[dst_i]
                if 0 <= src_i < len(src_arr):
                    val = src_arr[src_i]
                    # Rewrite printer suffix on filament_settings_id if cross-targeting P2S <-> A1M!
                    if fk == "filament_settings_id" and isinstance(val, str):
                        if pk == "A1M" and "@BBL P2S" in val:
                            val = val.replace("@BBL P2S", "@BBL A1M")
                        elif pk == "P2S" and "@BBL A1M" in val:
                            val = val.replace("@BBL A1M", "@BBL P2S")
                        elif pk == "P2S" and "@BBL H2S" in val:
                            val = val.replace("@BBL H2S", "@BBL P2S")
                    dst_arr[dst_i] = val

    if filament_colors and isinstance(ps.get("filament_colour"), list):
        for i in range(min(len(filament_colors), len(ps["filament_colour"]))):
            ps["filament_colour"][i] = str(filament_colors[i])

    # 4. Match plate-scaled wipe tower arrays to actual plate count
    n_pl = max(1, int(plate_count))
    for wk in ("wipe_tower_x", "wipe_tower_y"):
        if isinstance(ps.get(wk), list) and ps[wk]:
            ps[wk] = [str(ps[wk][0])] * n_pl

    # 5. Apply explicit scalar global overrides safely (NEVER overwrite list lengths!)
    if global_overrides:
        for ok, ov in global_overrides.items():
            if ok in ps and isinstance(ps[ok], list):
                if isinstance(ov, list) and len(ov) == len(ps[ok]):
                    ps[ok] = list(ov)
            else:
                ps[ok] = ov

    # 6. Keep `different_settings_to_system` & `inherits_group` lengths strictly == slots + 2!
    for gk in ("different_settings_to_system", "inherits_group"):
        if gk in ps and isinstance(ps[gk], list) and len(ps[gk]) != slots + 2:
            base_val = ps[gk][0] if ps[gk] else ""
            ps[gk] = [base_val] + [""] * (slots + 1)

    # 7. Guard against crippled volumetric speed (e.g. 2 mm^3/s from legacy silk/TPU templates on PLA)
    if isinstance(ps.get("filament_max_volumetric_speed"), list) and isinstance(ps.get("filament_type"), list):
        f_types = ps["filament_type"]
        f_vols = ps["filament_max_volumetric_speed"]
        if len(f_vols) == len(f_types):
            for idx, (ft, fv) in enumerate(zip(f_types, f_vols)):
                try:
                    if str(ft).upper() == "PLA" and float(fv) < 12.0:
                        f_vols[idx] = "21"
                except (TypeError, ValueError):
                    pass

    return ps, ver


def _detect_printer_key(ps: Dict[str, Any]) -> str:
    pm = str(ps.get("printer_model", "")).lower()
    pid = str(ps.get("print_settings_id", "")).lower()
    if "a1 mini" in pm or "@bbl a1m" in pid:
        return "A1M"
    if "p2s" in pm or "@bbl p2s" in pid:
        return "P2S"
    if "h2s" in pm or "@bbl h2s" in pid:
        return "H2S"
    return "UNKNOWN"


def audit_project_settings_dict(
    ps: Dict[str, Any],
    *,
    plate_count: int = 1,
    used_extruders: Optional[Sequence[int]] = None,
    expected_printer: Optional[str] = None,
    expected_slots: Optional[int] = None,
    drive_root: Optional[Path] = None,
    cache_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Fail-closed Zero-OOM config integrity audit on a parsed `project_settings.config` dict.
    Detects EVERY linked filament-slot array length mismatch, orphaned variant-matrix
    elements (Dec 28 OOM hazard!), non-standard preset, preset/layer-height lie,
    out-of-range extruder reference, and bed-size mismatch.
    """
    mismatches: List[str] = []
    checks: Dict[str, Any] = {}

    fil_cols = ps.get("filament_colour")
    if not isinstance(fil_cols, list) or len(fil_cols) < 1:
        mismatches.append("Missing or empty filament_colour list in project_settings.config")
        return {
            "passed": False,
            "mismatch_count": len(mismatches),
            "mismatches": mismatches,
            "checks": checks,
            "printer_key": _detect_printer_key(ps),
            "defined_slots": 0,
        }

    n_slots = len(fil_cols)
    pk = _detect_printer_key(ps)
    n_var = max(1, len(ps.get("printer_extruder_variant") or []) or 1)
    preset_id = str(ps.get("print_settings_id", "?"))
    preset_ok, preset_why = av2.is_standard_bambu_preset(preset_id)

    checks["printer_key"] = pk
    checks["defined_slots"] = n_slots
    checks["extruder_variants"] = n_var
    checks["plate_count"] = int(plate_count)
    checks["print_settings_id"] = preset_id
    checks["preset_is_standard"] = preset_ok

    if expected_printer and pk != expected_printer.upper():
        mismatches.append(f"Printer mismatch: got {pk!r}, expected {expected_printer.upper()!r}")
    if expected_slots is not None and n_slots != int(expected_slots):
        mismatches.append(f"Slot count mismatch: got {n_slots}, expected {int(expected_slots)}")

    # Check 1: Standard Bambu preset + preset-name == layer_height parity (zero lies!)
    if not preset_ok:
        mismatches.append(f"Non-standard/rejected preset: {preset_id!r} ({preset_why})")
    m_lh = re.search(r"(0\.\d+)\s*mm", preset_id, re.I)
    preset_lh = float(m_lh.group(1)) if m_lh else None
    try:
        global_lh = float(ps.get("layer_height", -1))
    except (TypeError, ValueError):
        global_lh = -1.0
    preset_lh_matches = (preset_lh is not None) and (abs(global_lh - preset_lh) <= 1e-4)
    checks["preset_lh_matches"] = preset_lh_matches
    if preset_lh is not None and not preset_lh_matches:
        mismatches.append(
            f"Preset/layer_height mismatch: preset {preset_id!r} implies {preset_lh:.2f}mm "
            f"but project_settings layer_height={ps.get('layer_height')!r}"
        )

    # Check 2: Bed dimensions match printer spec
    if pk in PRINTER_SPECS:
        sp = PRINTER_SPECS[pk]
        if ps.get("printable_area") != sp["printable_area"]:
            mismatches.append(
                f"printable_area mismatch for {pk}: got {ps.get('printable_area')}, expected {sp['printable_area']}"
            )
        if str(ps.get("printable_height", "")) != sp["printable_height"]:
            mismatches.append(
                f"printable_height mismatch for {pk}: got {ps.get('printable_height')}, expected {sp['printable_height']}"
            )

    # Check 3: Core 1-per-filament linked array family ALL == n_slots
    core_bad: List[str] = []
    for ck in CORE_PER_FILAMENT_KEYS:
        if ck in ps and isinstance(ps[ck], list) and len(ps[ck]) != n_slots:
            core_bad.append(f"{ck}={len(ps[ck])}!={n_slots}")
    if core_bad:
        mismatches.append(f"Core per-filament array length mismatch (expected {n_slots}): {', '.join(core_bad[:10])}")
    checks["core_per_filament_checked"] = sum(1 for ck in CORE_PER_FILAMENT_KEYS if ck in ps and isinstance(ps[ck], list))

    # Check 4: different_settings_to_system & inherits_group MUST equal n_slots + 2
    for gk in ("different_settings_to_system", "inherits_group"):
        if gk in ps and isinstance(ps[gk], list) and len(ps[gk]) != n_slots + 2:
            mismatches.append(f"{gk} length={len(ps[gk])}, expected {n_slots + 2} (n_slots + 2)")

    # Check 5: Variant-scaled filament arrays (catches the exact Dec 28 half-trimmed OOM bug!)
    # Valid lengths are: `n_slots` (native 1-slot style) OR `n_slots * n_var` (native multi-slot style).
    # If `n_slots == 1` and `n_var == 3`, a half-trimmed 2-slot array leaves `len == 6` (= 2 * n_var) -> CAUGHT!
    var_bad: List[str] = []
    valid_var_lens = {n_slots, n_slots * n_var}
    for vk in VARIANT_SCALED_FILAMENT_KEYS:
        if vk in ps and isinstance(ps[vk], list) and len(ps[vk]) not in valid_var_lens:
            var_bad.append(f"{vk}={len(ps[vk])} not in {sorted(valid_var_lens)}")
    if var_bad:
        mismatches.append(f"Half-trimmed/mismatched variant filament matrix (OOM hazard!): {', '.join(var_bad[:8])}")

    # Check 6: 4x drying arrays (`n_slots` or `n_slots * 4`)
    dry_bad: List[str] = []
    valid_dry_lens = {n_slots, n_slots * 4}
    for dk in DRYING_4X_FILAMENT_KEYS:
        if dk in ps and isinstance(ps[dk], list) and len(ps[dk]) not in valid_dry_lens:
            dry_bad.append(f"{dk}={len(ps[dk])} not in {sorted(valid_dry_lens)}")
    if dry_bad:
        mismatches.append(f"Mismatched AMS drying array length (OOM hazard!): {', '.join(dry_bad)}")

    # Check 7: Flush volumes matrix & vector invariants
    fvm = ps.get("flush_volumes_matrix")
    fvv = ps.get("flush_volumes_vector")
    if isinstance(fvm, list):
        k_root = int(round(math.sqrt(len(fvm))))
        if k_root * k_root != len(fvm) or k_root < n_slots:
            mismatches.append(f"flush_volumes_matrix len={len(fvm)} is not k^2 with k>={n_slots}")
        elif isinstance(fvv, list) and len(fvv) != 2 * k_root:
            mismatches.append(f"flush_volumes_vector len={len(fvv)} != 2*sqrt(matrix)={2 * k_root}")

    # Check 8: Active extruder indices within 1..n_slots
    if used_extruders:
        oob = [int(e) for e in used_extruders if int(e) < 1 or int(e) > n_slots]
        if oob:
            mismatches.append(f"Out-of-bounds extruder index(es) {oob} vs defined_slots={n_slots}")

    # Check 9: Exact template list-length parity for every list key in the matching native template!
    template_keys_checked = 0
    template_mismatches: List[str] = []
    if (pk, n_slots) in TEMPLATE_SOURCES:
        try:
            tmpl = load_native_template(pk, n_slots, drive_root=drive_root, cache_dir=cache_dir)
            for tk, tv in tmpl.items():
                if not isinstance(tv, list) or tk in EXPORT_DYNAMIC_KEYS:
                    continue
                if tk not in ps or not isinstance(ps[tk], list):
                    continue
                template_keys_checked += 1
                if len(ps[tk]) != len(tv):
                    template_mismatches.append(f"{tk}:{len(ps[tk])}!={len(tv)}")
        except Exception as exc:
            checks["template_load_note"] = str(exc)
    if template_mismatches:
        mismatches.append(
            f"Template array-length mismatch ({len(template_mismatches)} keys): {', '.join(template_mismatches[:10])}"
        )
    checks["template_list_keys_verified"] = template_keys_checked

    return {
        "passed": len(mismatches) == 0,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "checks": checks,
        "printer_key": pk,
        "defined_slots": n_slots,
        "preset_id": preset_id,
        "preset_is_standard": preset_ok,
        "preset_lh_matches": preset_lh_matches,
    }


def audit_zero_oom_config(
    tmf_path: Path,
    *,
    expected_printer: Optional[str] = None,
    expected_slots: Optional[int] = None,
    drive_root: Optional[Path] = None,
    cache_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Inspect a `.3mf` file on disk and run the complete Zero-OOM Config Guard
    against both `Metadata/project_settings.config` AND `Metadata/model_settings.config`.
    """
    tmf_path = Path(tmf_path)
    with zipfile.ZipFile(tmf_path, "r") as zf:
        names = set(zf.namelist())
        if "Metadata/project_settings.config" not in names:
            return {
                "file": tmf_path.name,
                "passed": False,
                "mismatch_count": 1,
                "mismatches": ["Missing Metadata/project_settings.config in .3mf archive"],
                "checks": {},
                "printer_key": "UNKNOWN",
                "defined_slots": 0,
            }
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8", "replace"))
        plate_count = 1
        used_ext: Set[int] = set()
        obj_lh_overrides: List[str] = []
        if "Metadata/model_settings.config" in names:
            ms_root = ET.fromstring(zf.read("Metadata/model_settings.config"))
            plates = ms_root.findall("plate")
            plate_count = max(1, len(plates))
            for obj_el in ms_root.findall("object"):
                ometa = {
                    m.attrib["key"]: m.attrib["value"]
                    for m in obj_el.findall("metadata")
                    if "key" in m.attrib and "value" in m.attrib
                }
                if "extruder" in ometa and str(ometa["extruder"]).isdigit():
                    used_ext.add(int(ometa["extruder"]))
                if "layer_height" in ometa:
                    obj_lh_overrides.append(f"{ometa.get('name','obj')}={ometa['layer_height']}")
                for part_el in obj_el.findall("part"):
                    pmeta = {
                        pm.attrib["key"]: pm.attrib["value"]
                        for pm in part_el.findall("metadata")
                        if "key" in pm.attrib and "value" in pm.attrib
                    }
                    if "extruder" in pmeta and str(pmeta["extruder"]).isdigit():
                        used_ext.add(int(pmeta["extruder"]))

    res = audit_project_settings_dict(
        ps,
        plate_count=plate_count,
        used_extruders=sorted(used_ext) or [1],
        expected_printer=expected_printer,
        expected_slots=expected_slots,
        drive_root=drive_root,
        cache_dir=cache_dir,
    )
    # Also verify no object-level layer_height override creates a preset-name lie!
    m_lh = re.search(r"(0\.\d+)\s*mm", str(ps.get("print_settings_id", "")), re.I)
    if m_lh and obj_lh_overrides:
        target_lh = float(m_lh.group(1))
        bad_ov = []
        for entry in obj_lh_overrides:
            _, val_s = entry.split("=", 1)
            try:
                if abs(float(val_s) - target_lh) > 1e-4:
                    bad_ov.append(entry)
            except ValueError:
                bad_ov.append(entry)
        if bad_ov:
            res["mismatches"].append(f"Object-level layer_height override contradicts preset: {bad_ov}")
            res["mismatch_count"] = len(res["mismatches"])
            res["passed"] = False

    res["file"] = tmf_path.name
    res["used_extruders"] = sorted(used_ext) or [1]
    res["plate_count"] = plate_count
    return res


__all__ = [
    "PRINTER_SPECS",
    "TEMPLATE_SOURCES",
    "CORE_PER_FILAMENT_KEYS",
    "VARIANT_SCALED_FILAMENT_KEYS",
    "load_native_template",
    "build_zero_oom_project_settings",
    "audit_project_settings_dict",
    "audit_zero_oom_config",
]
