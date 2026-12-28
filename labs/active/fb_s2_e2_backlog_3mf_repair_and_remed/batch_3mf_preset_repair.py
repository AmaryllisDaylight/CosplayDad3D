#!/usr/bin/env python3
"""
Zero-OOM Standard-Preset `.3mf` Re-Packer & Audit Factory (`batch_3mf_preset_repair.py`)
=========================================================================================
Safely unblocks unpublished `@CosplayDad3D` backlog models with rejected/non-standard
Bambu Studio presets (`0.16mm Optimal`, `0.20mm High Quality`, `0.24mm Standard`,
`0.12mm High Quality @BBL P2S`, or missing `project_settings.config`) plus top
un-audited `IN PRODUCTION` models — reading Google Drive **100% READ-ONLY** and
staging every repaired `.3mf`, `PlateAudit_3D.jpg`, telemetry manifest, and dry-run
apply script strictly inside the local staging directory.

Guardrails Enforced:
  - Google Drive (`!cosplaydad3d`) is 100% READ-ONLY (never modified!).
  - `MW_XXAL` STL Hard-Lock: NEVER modifies, overwrites, or decimates any AL STL;
    reads geometry strictly read-only!
  - VelvetCaliper / Nora Firewall: strictly excludes `MW_100`–`MW_117` and `VC_*`.
  - Excludes `LIVE` (published), `SHELVED`, `WITHDRAWN`, `DIRECT_WEB_ONLY`, `PRIVATE_GIFT`.
  - Standard Bambu Presets ONLY: `0.20mm Standard @BBL P2S` + native `0.20mm Standard @BBL A1M`
    when every part fits `180 x 180 x 180 mm` (otherwise logs honest `A1M_SKIPPED_*`).
  - Zero-OOM Config Guard: verifies EVERY array in `Metadata/project_settings.config`
    matches the exact native Bambu template filament-slot schema (0 mismatches!).
  - Cross-Process Locks: wraps every Bambu CLI call with `acquire_bambu_cli_lock()` and
    every Blender render with `acquire_blender_gpu_lock()` (inside `plate_audit`).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
import trimesh

from cosplaydad.cad import gcode_telemetry as gt
from cosplaydad.cad import kit_packer as kp
from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import acquire_bambu_cli_lock, find_bambu_studio_exe
from cosplaydad.config import find_drive_root
from cosplaydad.publishing import audit_rules_v2 as av2

# Support both package-relative and direct script execution inside labs/active/
_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import zero_oom_config_guard as zocg  # noqa: E402

DEFAULT_STAGING_ROOT = Path(
    r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_e2_backlog_3mf_repair_and_remed"
)

# Priority backlog targets explicitly called out in Pack E2 + catalog audit
PRIORITY_REJECTED_CODES: Tuple[str, ...] = (
    "MW_09",
    "MW_266",
    "MW_268",
    "MW_270",
    "MW_272",
    "MW_54AL",
    "MW_313",
    "MW_59",
    "MW_11",
    "MW_13",
    "MW_276",
    "MW_318",
    "MW_506",
)

PRIORITY_UNAUDITED_IN_PROD_CODES: Tuple[str, ...] = (
    "MW_10",
    "MW_12",
    "MW_14",
    "MW_15",
    "MW_17",
)

# Strictly excluded statuses & series
EXCLUDED_STATUSES: Set[str] = {
    "LIVE",
    "WITHDRAWN",
    "SHELVED",
    "DIRECT_WEB_ONLY",
    "PRIVATE_GIFT",
}
_VELVET_SERIES_RE = re.compile(r"^(?:MW_(?:10\d|11[0-7])|VC_\d+)(?:_|$|-)", re.I)
_CANON_MW_CODE_RE = re.compile(r"^(MW_\d{1,3}[A-Z]{0,2})(?:_|$)", re.I)
_AL_LOCK_RE = re.compile(r"^MW_\d+AL(?:_|$)", re.I)
_FORBIDDEN_NAME_RE = re.compile(r'[<>:/\\|?*"]')


def extract_canonical_code(folder_name: str) -> str:
    """Extract canonical short code (`MW_09`, `MW_54AL`, `MW_266`, etc.) from Drive folder name."""
    m = _CANON_MW_CODE_RE.match(folder_name.strip())
    return m.group(1).upper() if m else folder_name.strip().upper()


def is_velvetcaliper_code(code_or_name: str) -> bool:
    s = (code_or_name or "").strip()
    return bool(_VELVET_SERIES_RE.match(s)) or ("velvetcaliper" in s.lower())


def is_al_locked(code_or_name: str) -> bool:
    return bool(_AL_LOCK_RE.match((code_or_name or "").strip()))


def assert_staging_fenced(path: Path, drive_root: Optional[Path] = None) -> Path:
    """Hard safety fence: NEVER allow writes into Google Drive or protected repo paths."""
    resolved = Path(path).resolve()
    low = str(resolved).lower()
    if "!cosplaydad3d" in low or "!velvetcaliper" in low:
        raise PermissionError(f"BLOCKED: Refusing to write inside READ-ONLY Google Drive: {resolved}")
    dr = (drive_root or find_drive_root()).resolve()
    if resolved == dr or dr in resolved.parents:
        raise PermissionError(f"BLOCKED: Path escapes into READ-ONLY Google Drive: {resolved}")
    for seg in ("\\cosplaydad\\", "\\pwa_public\\", "\\models\\", "\\generators\\", "\\scripts\\", "\\tests\\"):
        if seg in (low + "\\"):
            raise PermissionError(f"BLOCKED: Refusing to write inside protected repo directory: {resolved}")
    return resolved


def _sanitize_bambu_name(name: str) -> str:
    cleaned = str(name or "").replace(":", " -")
    cleaned = _FORBIDDEN_NAME_RE.sub(" ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip() or "Part"


@dataclass
class BacklogCandidate:
    code: str
    folder_name: str
    folder_path: str
    bucket: str  # "REJECTED_PRESET" | "MISSING_SETTINGS" | "UNAUDITED_IN_PRODUCTION"
    al_locked: bool
    source_3mf: str
    source_rel_path: str
    original_preset: str
    original_reason: str
    plate_count: int = 1
    object_count: int = 0
    defined_slots: int = 1
    used_extruders: List[int] = field(default_factory=lambda: [1])
    max_plate_bbox_mm: List[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    has_plate_audit_img: bool = False
    has_makerworld_ready: bool = False
    catalog_stage: str = ""


def _load_catalog_statuses(drive_root: Path) -> Tuple[Set[str], Dict[str, str]]:
    """Load LIVE codes and excluded/stage status map strictly READ-ONLY."""
    cat = av2.load_catalog_index(drive_root=drive_root)
    live_codes: Set[str] = set()
    stage_map: Dict[str, str] = {}

    for c in cat.live_by_code:
        live_codes.add(extract_canonical_code(c))
        live_codes.add(c.upper())
    for fk in cat.live_by_folder:
        live_codes.add(extract_canonical_code(fk))

    for rec in cat.model_records:
        c = extract_canonical_code(rec.get("folder") or rec.get("code") or "")
        if rec.get("published_mw"):
            live_codes.add(c)
            stage_map[c] = "LIVE"
        else:
            st = (rec.get("publish_status") or rec.get("stage") or "").upper()
            stage_map.setdefault(c, st)

    for c, st in cat.non_live_codes.items():
        cc = extract_canonical_code(c)
        if st in EXCLUDED_STATUSES:
            stage_map[cc] = st
            live_codes.discard(cc)

    # Also enforce explicit standing exclusions from SHARED_STATE.md
    for hard_excl, st in (
        ("MW_304A", "WITHDRAWN"),
        ("MW_96", "SHELVED"),
        ("MW_312", "DIRECT_WEB_ONLY"),
        ("MW_305", "DIRECT_WEB_ONLY"),
    ):
        stage_map[hard_excl] = st

    return live_codes, stage_map


def scan_backlog_3mfs(
    *,
    drive_root: Optional[Path] = None,
    include_codes: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Scan unpublished Drive models (100% READ-ONLY) for:
      1. Rejected / non-standard `.3mf` presets
      2. Missing `project_settings.config` `.3mf` files
      3. Un-audited `IN PRODUCTION` `.3mf` profiles (no `*_PlateAudit_3D.jpg`)
    Strictly excludes VelvetCaliper (`MW_100-117`), `LIVE`, `SHELVED`, `WITHDRAWN`,
    and `DIRECT_WEB_ONLY`.
    """
    dr = drive_root or find_drive_root()
    mw_dir = dr / "04_MakerWorld_Models"
    live_codes, stage_map = _load_catalog_statuses(dr)
    filter_set = {c.strip().upper() for c in include_codes} if include_codes else None

    rejected: List[BacklogCandidate] = []
    missing_settings: List[BacklogCandidate] = []
    unaudited: List[BacklogCandidate] = []
    skipped: List[Dict[str, str]] = []

    for d in sorted(mw_dir.iterdir()):
        if not d.is_dir() or not d.name.startswith("MW_"):
            continue
        code = extract_canonical_code(d.name)
        if filter_set is not None and code not in filter_set:
            continue
        if is_velvetcaliper_code(code) or is_velvetcaliper_code(d.name):
            skipped.append({"code": code, "reason": "VELVETCALIPER_FIREWALLED"})
            continue
        st = stage_map.get(code, "")
        if code in live_codes or st in EXCLUDED_STATUSES:
            skipped.append({"code": code, "reason": st or "LIVE"})
            continue

        # Collect candidate .3mfs from 06_Bambu_3MF_Profile and MakerWorld_Ready
        tmfs: List[Path] = []
        for sub in ("06_Bambu_3MF_Profile", "MakerWorld_Ready"):
            sd = d / sub
            if sd.is_dir():
                tmfs.extend(sorted(sd.glob("*.3mf")))
        if not tmfs:
            continue

        has_audit_img = any(
            any((d / sub if sub != "." else d).glob("*PlateAudit*.jpg"))
            for sub in (".", "06_Bambu_3MF_Profile", "MakerWorld_Ready", "07_Real_Print_Photos")
            if (d / sub if sub != "." else d).is_dir()
        )
        has_mwr = (d / "MakerWorld_Ready").is_dir()

        # Inspect each .3mf for preset validity
        found_rejected = False
        found_missing_ps = False
        best_clean_tmf: Optional[Tuple[Path, Dict[str, Any]]] = None

        for t in tmfs:
            rel_str = str(t.relative_to(d))
            try:
                with zipfile.ZipFile(t, "r") as zf:
                    if "Metadata/project_settings.config" not in zf.namelist():
                        if not found_missing_ps:
                            missing_settings.append(
                                BacklogCandidate(
                                    code=code,
                                    folder_name=d.name,
                                    folder_path=str(d),
                                    bucket="MISSING_SETTINGS",
                                    al_locked=is_al_locked(code),
                                    source_3mf=str(t),
                                    source_rel_path=rel_str,
                                    original_preset="MISSING_PROJECT_SETTINGS",
                                    original_reason="Archive lacks Metadata/project_settings.config",
                                    has_plate_audit_img=has_audit_img,
                                    has_makerworld_ready=has_mwr,
                                    catalog_stage=st,
                                )
                            )
                            found_missing_ps = True
                        continue
                    ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8", "replace"))
                preset = str(ps.get("print_settings_id", "?"))
                ok_std, why_std = av2.is_standard_bambu_preset(preset)
                if not ok_std and not found_rejected:
                    tr = av2.extract_3mf_truth_v2(t)
                    s = tr["summary"]
                    rejected.append(
                        BacklogCandidate(
                            code=code,
                            folder_name=d.name,
                            folder_path=str(d),
                            bucket="REJECTED_PRESET",
                            al_locked=is_al_locked(code),
                            source_3mf=str(t),
                            source_rel_path=rel_str,
                            original_preset=preset,
                            original_reason=why_std,
                            plate_count=int(s["plate_count"]),
                            object_count=int(s["object_count"]),
                            defined_slots=int(s["defined_filament_slots"]),
                            used_extruders=list(s["used_extruders"]),
                            max_plate_bbox_mm=list(s["max_plate_bbox_mm"]),
                            has_plate_audit_img=has_audit_img,
                            has_makerworld_ready=has_mwr,
                            catalog_stage=st,
                        )
                    )
                    found_rejected = True
                elif ok_std and best_clean_tmf is None:
                    best_clean_tmf = (t, ps)
            except Exception as exc:
                skipped.append({"code": code, "reason": f"PARSE_ERR:{t.name}:{exc}"})

        if not found_rejected and not has_audit_img and best_clean_tmf is not None:
            t_clean, ps_clean = best_clean_tmf
            tr = av2.extract_3mf_truth_v2(t_clean)
            s = tr["summary"]
            unaudited.append(
                BacklogCandidate(
                    code=code,
                    folder_name=d.name,
                    folder_path=str(d),
                    bucket="UNAUDITED_IN_PRODUCTION",
                    al_locked=is_al_locked(code),
                    source_3mf=str(t_clean),
                    source_rel_path=str(t_clean.relative_to(d)),
                    original_preset=str(ps_clean.get("print_settings_id", "?")),
                    original_reason="Missing PlateAudit_3D.jpg / un-audited IN PRODUCTION .3mf",
                    plate_count=int(s["plate_count"]),
                    object_count=int(s["object_count"]),
                    defined_slots=int(s["defined_filament_slots"]),
                    used_extruders=list(s["used_extruders"]),
                    max_plate_bbox_mm=list(s["max_plate_bbox_mm"]),
                    has_plate_audit_img=False,
                    has_makerworld_ready=has_mwr,
                    catalog_stage=st,
                )
            )

    return {
        "drive_root": str(dr),
        "rejected_preset_count": len(rejected),
        "missing_settings_count": len(missing_settings),
        "unaudited_in_production_count": len(unaudited),
        "rejected_presets": [asdict(c) for c in rejected],
        "missing_settings": [asdict(c) for c in missing_settings],
        "unaudited_in_production": [asdict(c) for c in unaudited],
        "skipped_count": len(skipped),
    }


def _select_best_source_3mf_for_p2s(model_dir: Path, initial_3mf: Path) -> Tuple[Path, str]:
    """
    If `initial_3mf` is an H2S/oversized monolith (`Z > 256 mm`, e.g. `MW_11`),
    prefer a split P2S `.3mf` inside `06_Bambu_3MF_Profile/` if one already exists;
    otherwise keep `initial_3mf`. Strictly read-only!
    """
    tr = av2.extract_3mf_truth_v2(initial_3mf)
    bb = tr["summary"]["max_plate_bbox_mm"]
    if bb[2] <= 256.0 and bb[0] <= 256.0 and bb[1] <= 256.0:
        return initial_3mf, "direct_source"

    p_dir = model_dir / "06_Bambu_3MF_Profile"
    if p_dir.is_dir():
        for cand in sorted(p_dir.glob("*.3mf")):
            if cand.resolve() == initial_3mf.resolve():
                continue
            if "p2s" in cand.name.lower() or "256" in cand.name.lower() or "split" in cand.name.lower():
                try:
                    ctr = av2.extract_3mf_truth_v2(cand)
                    cbb = ctr["summary"]["max_plate_bbox_mm"]
                    if cbb[0] <= 256.0 and cbb[1] <= 256.0 and cbb[2] <= 256.0:
                        return cand, f"upgraded_from_oversized_h2s({initial_3mf.name})_to_split_p2s({cand.name})"
                except Exception:
                    continue
    return initial_3mf, "direct_source"


def _rewrite_model_settings_xml(
    ms_bytes: bytes,
    *,
    extruder_remap: Dict[int, int],
    force_support_all: bool = False,
    ensure_tall_brim_caps: Optional[Dict[str, float]] = None,
) -> Tuple[bytes, Dict[int, str], bool]:
    """
    Clean `Metadata/model_settings.config`:
      - Strip stale object/part/plate `layer_height` overrides (eliminates preset-name lies!)
      - Remap active extruders contiguously into `1..k` (matches native k-slot template!)
      - Sanitize plate & object names (strip forbidden Bambu GUI chars)
      - Optionally enforce `enable_support=1` + `support_type=tree(auto)` + `support_on_build_plate_only=1`
        (when Bambu CLI floating-region self-healing triggers)
      - Bed-fit-aware tall-shell brim enforcement: bumps narrow tall supported shells up to
        `min(8 mm, max_fit_brim)` WITHOUT ever overflowing the 256 mm P2S bed!
    Returns `(xml_bytes, plate_names_by_id, any_supports)`.
    """
    root = ET.fromstring(ms_bytes)
    any_sup = False
    brim_caps = ensure_tall_brim_caps or {}

    def _set_meta(parent: ET.Element, key: str, value: str) -> None:
        for m in parent.findall("metadata"):
            if m.attrib.get("key") == key:
                m.attrib["value"] = str(value)
                return
        ET.SubElement(parent, "metadata", {"key": key, "value": str(value)})

    def _del_meta(parent: ET.Element, key: str) -> None:
        for m in list(parent.findall("metadata")):
            if m.attrib.get("key") == key:
                parent.remove(m)

    for obj_el in root.findall("object"):
        oid = obj_el.attrib.get("id", "")
        meta = {m.attrib["key"]: m.attrib["value"] for m in obj_el.findall("metadata") if "key" in m.attrib and "value" in m.attrib}
        # Strip conflicting layer_height override
        _del_meta(obj_el, "layer_height")
        if "name" in meta:
            _set_meta(obj_el, "name", _sanitize_bambu_name(meta["name"]))

        if "extruder" in meta and str(meta["extruder"]).isdigit():
            old_e = int(meta["extruder"])
            _set_meta(obj_el, "extruder", str(extruder_remap.get(old_e, 1)))

        if force_support_all:
            _set_meta(obj_el, "enable_support", "1")
            _set_meta(obj_el, "support_type", "tree(auto)")
            _set_meta(obj_el, "support_style", "tree_slim")
            _set_meta(obj_el, "support_on_build_plate_only", "1")

        # Refresh local view of support setting
        cur_sup = force_support_all or (meta.get("enable_support") == "1")
        if cur_sup:
            any_sup = True
            # Enforce easy-peel studio support defaults if override was stale
            if meta.get("support_style") in ("tree_organic", "organic", "default", None):
                _set_meta(obj_el, "support_style", "tree_slim")
            if meta.get("support_on_build_plate_only") is None:
                _set_meta(obj_el, "support_on_build_plate_only", "1")

        # Bed-fit-aware brim clamp / tall-shell protection:
        # 1. Never allow an object's active brim to overflow 256mm bed (`max_fit_brim`).
        # 2. If narrow tall supported shell (`oid in brim_caps`) has tiny brim, bump up to `min(8, max_fit_brim)`.
        if oid in brim_caps:
            target_brim = float(brim_caps[oid])
            btype = meta.get("brim_type", "no_brim")
            try:
                bwid = float(meta.get("brim_width", "0") or 0)
            except ValueError:
                bwid = 0.0
            if target_brim > 0.0:
                if btype in ("no_brim", "auto_brim", "") or bwid < target_brim:
                    _set_meta(obj_el, "brim_type", "outer_only")
                    _set_meta(obj_el, "brim_width", str(int(round(target_brim))))
                elif bwid > target_brim and target_brim < 8.0:
                    _set_meta(obj_el, "brim_width", str(int(round(target_brim))))

        for part_el in obj_el.findall("part"):
            _del_meta(part_el, "layer_height")
            pmeta = {pm.attrib["key"]: pm.attrib["value"] for pm in part_el.findall("metadata") if "key" in pm.attrib and "value" in pm.attrib}
            if "extruder" in pmeta and str(pmeta["extruder"]).isdigit():
                old_pe = int(pmeta["extruder"])
                _set_meta(part_el, "extruder", str(extruder_remap.get(old_pe, 1)))

    plate_names: Dict[int, str] = {}
    for idx, pl_el in enumerate(root.findall("plate"), start=1):
        _del_meta(pl_el, "layer_height")
        _del_meta(pl_el, "plate_layer_height")
        pid = idx
        pname = f"Plate {idx}"
        for m in pl_el.findall("metadata"):
            if m.attrib.get("key") == "plater_id" and str(m.attrib.get("value", "")).isdigit():
                pid = int(m.attrib["value"])
            elif m.attrib.get("key") == "plater_name":
                raw_n = m.attrib.get("value", "").strip()
                if raw_n:
                    pname = _sanitize_bambu_name(raw_n)
                    m.attrib["value"] = pname
        plate_names[pid] = pname

    return ET.tostring(root, encoding="utf-8", xml_declaration=True), plate_names, any_sup


def _normalize_3mf_via_bambu_cli(staged_3mf: Path, out_3mf: Path, plate_names: Dict[int, str]) -> Tuple[bool, str]:
    """
    Run `bambu-studio.exe --export-3mf` (under `acquire_bambu_cli_lock()`) to guarantee
    Bambu Studio loads and re-serializes the `.3mf` with zero `invalid config` warnings,
    then restore human-readable `plater_name` values (which `--export-3mf` clears).
    """
    bs = find_bambu_studio_exe()
    with tempfile.TemporaryDirectory(prefix="zocg_norm_") as td:
        exported = Path(td) / "normalized.3mf"
        with acquire_bambu_cli_lock(timeout_s=600.0):
            proc = subprocess.run(
                [str(bs), "--export-3mf", str(exported), str(staged_3mf)],
                capture_output=True,
                text=True,
                timeout=120,
            )
        combo = (proc.stdout or "") + "\n" + (proc.stderr or "")
        if proc.returncode != 0 or not exported.is_file() or "invalid config" in combo.lower():
            return False, f"bambu --export-3mf failed (rc={proc.returncode}): {combo[:400]}"

        # Restore plate titles cleanly in Metadata/model_settings.config
        with zipfile.ZipFile(exported, "r") as zin:
            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config"))
            changed = False
            for idx, pl_el in enumerate(ms_root.findall("plate"), start=1):
                pid_el = pl_el.find("metadata[@key='plater_id']")
                pid = int(pid_el.attrib["value"]) if (pid_el is not None and pid_el.attrib.get("value", "").isdigit()) else idx
                pname = plate_names.get(pid)
                if not pname:
                    continue
                nm_el = pl_el.find("metadata[@key='plater_name']")
                if nm_el is not None:
                    if nm_el.attrib.get("value") != pname:
                        nm_el.attrib["value"] = pname
                        changed = True
                else:
                    ET.SubElement(pl_el, "metadata", {"key": "plater_name", "value": pname})
                    changed = True

            out_3mf.parent.mkdir(parents=True, exist_ok=True)
            if changed:
                patched_ms = ET.tostring(ms_root, encoding="utf-8", xml_declaration=True)
                tmp_out = out_3mf.with_suffix(".3mf.tmp")
                with zipfile.ZipFile(tmp_out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
                    for item in zin.infolist():
                        if item.filename == "Metadata/model_settings.config":
                            zout.writestr(item, patched_ms)
                        else:
                            zout.writestr(item, zin.read(item.filename))
                tmp_out.replace(out_3mf)
            else:
                shutil.copy2(exported, out_3mf)

    return True, "ok"


def repack_p2s_zero_oom(
    src_3mf: Path,
    out_3mf: Path,
    *,
    force_support_all: bool = False,
    global_overrides: Optional[Dict[str, Any]] = None,
    drive_root: Optional[Path] = None,
    cache_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Repack an existing `.3mf` into a guaranteed Zero-OOM `0.20mm Standard @BBL P2S` `.3mf`
    preserving 100% of mesh geometry, transforms, and multi-part AMS extruders while
    replacing `project_settings.config` with an exact native template matching active slot count!
    """
    src_3mf = Path(src_3mf)
    out_3mf = Path(out_3mf)
    truth = av2.extract_3mf_truth_v2(src_3mf)
    summ = truth["summary"]
    used_ext = sorted(set(int(e) for e in (summ.get("used_extruders") or [1])))
    n_active = max(1, len(used_ext))
    extruder_remap = {old_e: idx + 1 for idx, old_e in enumerate(used_ext)}

    # Compute bed-fit-aware tall-shell brim caps (`min(8 mm, min_plate_brim_room)`)
    # clamped globally to the widest plate's bed room so NO plate ever overflows 256 mm
    # under `audit_rules_v2`'s max-brim build_volume_plate_fit check (e.g. MW_02 246 mm pauldron -> <= 5 mm)!
    tall_brim_caps: Dict[str, float] = {}
    min_plate_brim_room = 8.0
    try:
        _, parsed_plates = plate_audit._parse_3mf_plates(src_3mf)
        obj_info_list: List[Tuple[str, float, float, float, float, bool]] = []
        for pl in parsed_plates:
            for o in pl["objects"]:
                v = o["verts"]
                dx = float(v[:, 0].max() - v[:, 0].min())
                dy = float(v[:, 1].max() - v[:, 1].min())
                h = float(v[:, 2].max() - v[:, 2].min())
                max_fit_brim = max(0.0, float(int(0.5 * min(256.0 - dx, 256.0 - dy))))
                min_plate_brim_room = min(min_plate_brim_room, max_fit_brim)
                tm_o = trimesh.Trimesh(vertices=v, faces=o["faces"], process=False)
                zmin = float(v[:, 2].min())
                fv = v[tm_o.faces]
                flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm_o.face_normals[:, 2] < -0.95)
                z0_area = float(tm_o.area_faces[flat_bot].sum())
                obj_info_list.append((
                    str(o["object_id"]),
                    h,
                    z0_area,
                    float(o.get("brim_width", 0.0) or 0.0),
                    max_fit_brim,
                    bool(force_support_all or o.get("enable_support")),
                ))
        safe_kit_brim = min(8.0, min_plate_brim_room)
        for oid, h, z0_area, cur_brim, _max_fit, is_sup in obj_info_list:
            if cur_brim > safe_kit_brim:
                tall_brim_caps[oid] = safe_kit_brim
            elif h > 100.0 and is_sup and z0_area < 150.0:
                tall_brim_caps[oid] = safe_kit_brim
    except Exception:
        pass

    with zipfile.ZipFile(src_3mf, "r") as zin:
        src_ps = (
            json.loads(zin.read("Metadata/project_settings.config").decode("utf-8", "replace"))
            if "Metadata/project_settings.config" in zin.namelist()
            else {}
        )
        src_ms = (
            zin.read("Metadata/model_settings.config")
            if "Metadata/model_settings.config" in zin.namelist()
            else None
        )

        any_sup = force_support_all or bool(summ.get("support_enabled"))
        plate_names: Dict[int, str] = {}
        new_ms: Optional[bytes] = None
        if src_ms is not None:
            new_ms, plate_names, ms_any_sup = _rewrite_model_settings_xml(
                src_ms,
                extruder_remap=extruder_remap,
                force_support_all=force_support_all,
                ensure_tall_brim_caps=tall_brim_caps,
            )
            any_sup = any_sup or ms_any_sup

        # If all objects on all plates are narrow tall & supported and no per-object brim exists, set safe global brim
        merged_ov = dict(global_overrides or {})
        if force_support_all:
            merged_ov["enable_support"] = "1"
            merged_ov["support_type"] = "tree(auto)"
            merged_ov["support_style"] = "tree_slim"
            merged_ov["support_on_build_plate_only"] = "1"
        if any_sup and tall_brim_caps and str(src_ps.get("brim_type", "no_brim")) in ("no_brim", "auto_brim"):
            safe_g_brim = min(8.0, min_plate_brim_room)
            if safe_g_brim >= 4.0:
                merged_ov.setdefault("brim_type", "outer_only")
                merged_ov.setdefault("brim_width", str(int(round(safe_g_brim))))

        new_ps, bbl_ver = zocg.build_zero_oom_project_settings(
            "P2S",
            n_active,
            plate_count=int(summ.get("plate_count", 1)),
            source_ps=src_ps,
            used_extruders=used_ext,
            any_supports=any_sup,
            global_overrides=merged_ov,
            drive_root=drive_root,
            cache_dir=cache_dir,
        )

        # Clean slice_info header (remove stale filament/plate cache from old rejected preset!)
        clean_slice_info = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            "<config>\n"
            "  <header>\n"
            '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
            f'    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
            "  </header>\n"
            "</config>\n"
        ).encode("utf-8")

        with tempfile.TemporaryDirectory(prefix="p2s_repack_") as td:
            staged = Path(td) / "staged.3mf"
            with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
                wrote_ps = False
                wrote_si = False
                for item in zin.infolist():
                    fn = item.filename
                    # Skip stale cached gcode / sliced plate thumbnails so Bambu Studio rebuilds cleanly
                    if fn.startswith("Metadata/plate_") and fn.endswith(".gcode"):
                        continue
                    if fn == "Metadata/project_settings.config":
                        zout.writestr(item, json.dumps(new_ps, indent=4).encode("utf-8"))
                        wrote_ps = True
                    elif fn == "Metadata/model_settings.config" and new_ms is not None:
                        zout.writestr(item, new_ms)
                    elif fn == "Metadata/slice_info.config":
                        zout.writestr(item, clean_slice_info)
                        wrote_si = True
                    else:
                        zout.writestr(item, zin.read(fn))
                if not wrote_ps:
                    zout.writestr("Metadata/project_settings.config", json.dumps(new_ps, indent=4).encode("utf-8"))
                if not wrote_si:
                    zout.writestr("Metadata/slice_info.config", clean_slice_info)

            ok_norm, norm_msg = _normalize_3mf_via_bambu_cli(staged, out_3mf, plate_names)

    return {
        "normalized_ok": ok_norm,
        "normalize_msg": norm_msg,
        "target_slots": n_active,
        "used_extruders_before": used_ext,
        "extruder_remap": extruder_remap,
        "any_supports": any_sup,
    }


def _try_build_native_a1m_sibling(
    p2s_3mf: Path,
    out_a1m_3mf: Path,
    title: str,
    *,
    force_support_all: bool = False,
) -> Dict[str, Any]:
    """
    Build a verified native `0.20mm Standard @BBL A1M` (180x180x180 mm) sibling `.3mf`
    from `p2s_3mf`'s oriented objects whenever EVERY object fits the A1 Mini bed cleanly
    and uses a single filament slot (1-slot native A1M schema!).
    """
    truth = av2.extract_3mf_truth_v2(p2s_3mf)
    summ = truth["summary"]
    used_ext = sorted(set(int(e) for e in (summ.get("used_extruders") or [1])))
    if len(used_ext) > 1:
        return {
            "status": "A1M_SKIPPED_MULTICOLOR_MULTI_SLOT",
            "generated": False,
            "reason": f"Profile uses {len(used_ext)} filament slots ({used_ext}); preserving single-slot native A1M schema purity.",
            "blocking_objects": [],
        }

    _, parsed_plates = plate_audit._parse_3mf_plates(p2s_3mf)
    a1m = kp.PRINTERS["A1M"]
    usable_xy = a1m.bed[0] - 2.0 * a1m.edge_margin_mm  # 168.0 mm
    max_z_lim = a1m.bed[2] - 1.0  # 179.0 mm

    blocking: List[Dict[str, Any]] = []
    obj_records: List[Dict[str, Any]] = []
    for pl in parsed_plates:
        for idx, o in enumerate(pl["objects"]):
            v = o["verts"]
            mn = v.min(axis=0)
            mx = v.max(axis=0)
            dx, dy, dz = float(mx[0] - mn[0]), float(mx[1] - mn[1]), float(mx[2] - mn[2])
            brim = float(o.get("brim_width", 0.0) or 0.0)
            eff_x = dx + 2.0 * brim
            eff_y = dy + 2.0 * brim
            rotate_90 = False
            fits = (eff_x <= usable_xy + 0.05 and eff_y <= usable_xy + 0.05 and dz <= max_z_lim)
            if not fits and (eff_y <= usable_xy + 0.05 and eff_x <= usable_xy + 0.05 and dz <= max_z_lim):
                fits = True
                rotate_90 = True
            if not fits:
                blocking.append({
                    "name": o["name"],
                    "bbox_mm": [round(dx, 2), round(dy, 2), round(dz, 2)],
                    "brim_mm": brim,
                })
            else:
                obj_records.append({
                    "obj": o,
                    "dx": dy if rotate_90 else dx,
                    "dy": dx if rotate_90 else dy,
                    "dz": dz,
                    "brim": brim,
                    "rotate_90": rotate_90,
                    "plate_id": pl["plate_id"],
                    "idx": idx,
                })

    if blocking or not obj_records:
        return {
            "status": "A1M_SKIPPED_MONOLITH_TOO_LARGE",
            "generated": False,
            "reason": f"{len(blocking)} object(s) exceed A1 Mini 180x180x180 mm usable bed ({usable_xy:.0f}x{usable_xy:.0f}x{max_z_lim:.0f} mm).",
            "blocking_objects": blocking,
        }

    # Grab primary color from source P2S .3mf
    color = "#8A734D"
    with zipfile.ZipFile(p2s_3mf, "r") as zf:
        ps_src = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8", "replace"))
        fcs = ps_src.get("filament_colour") or []
        if fcs:
            color = str(fcs[0])
        src_wall = str(ps_src.get("wall_loops", "3"))
        src_inf = str(ps_src.get("sparse_infill_density", "15%"))
        src_pat = str(ps_src.get("sparse_infill_pattern", "gyroid"))

    with tempfile.TemporaryDirectory(prefix="a1m_pack_") as td:
        td_p = Path(td)
        items: List[Dict[str, Any]] = []
        for k_i, rec in enumerate(obj_records, start=1):
            o = rec["obj"]
            verts = np.asarray(o["verts"], dtype=np.float64).copy()
            faces = np.asarray(o["faces"], dtype=np.int64)
            if rec["rotate_90"]:
                # 90-deg CCW XY rotation around Z
                verts_rot = verts.copy()
                verts_rot[:, 0] = -verts[:, 1]
                verts_rot[:, 1] = verts[:, 0]
                verts = verts_rot
            # Center XY at 0 and ground strictly at Z = 0
            mn = verts.min(axis=0)
            mx = verts.max(axis=0)
            verts[:, 0] -= 0.5 * (mn[0] + mx[0])
            verts[:, 1] -= 0.5 * (mn[1] + mx[1])
            verts[:, 2] -= mn[2]
            stl_p = td_p / f"part_{k_i:02d}.stl"
            trimesh.Trimesh(vertices=verts, faces=faces, process=False).export(str(stl_p))

            sup = force_support_all or bool(o.get("enable_support"))
            ov: Dict[str, str] = {
                "wall_loops": src_wall,
                "sparse_infill_density": src_inf,
                "sparse_infill_pattern": src_pat,
            }
            if sup:
                ov.update({
                    "enable_support": "1",
                    "support_type": "tree(auto)",
                    "support_style": "tree_slim",
                    "support_on_build_plate_only": "1",
                })
            else:
                ov["enable_support"] = "0"
            if rec["brim"] > 0.0:
                ov["brim_type"] = "outer_only"
                ov["brim_width"] = str(int(round(rec["brim"])))
            else:
                ov["brim_type"] = "no_brim"

            items.append({
                "name": _sanitize_bambu_name(o["name"])[:48],
                "stl": str(stl_p),
                "w": rec["dx"],
                "d": rec["dy"],
                "brim": rec["brim"],
                "overrides": ov,
            })

        packed_plates = kp.shelf_pack(items, a1m, gap_mm=4.0)
        out_a1m_3mf.parent.mkdir(parents=True, exist_ok=True)
        raw_a1m = td_p / "raw_a1m.3mf"
        kp.pack_kit_3mf(packed_plates, a1m, raw_a1m, f"{title} A1 Mini", color=color)

        # Inject clean native 1-slot A1M project_settings (21 mm^3/s PLA flow from MW_201, NOT 2 mm^3/s from MW_92!)
        any_a1m_sup = any(it["overrides"].get("enable_support") == "1" for pl in packed_plates for it in pl)
        a1m_ps, _ = zocg.build_zero_oom_project_settings(
            "A1M",
            1,
            plate_count=len(packed_plates),
            source_ps=ps_src,
            used_extruders=[1],
            filament_colors=[color],
            any_supports=any_a1m_sup,
        )
        patched_a1m = td_p / "patched_a1m.3mf"
        plate_names_a1m: Dict[int, str] = {}
        with zipfile.ZipFile(raw_a1m, "r") as zin, zipfile.ZipFile(
            patched_a1m, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as zout:
            for item in zin.infolist():
                if item.filename == "Metadata/project_settings.config":
                    zout.writestr(item, json.dumps(a1m_ps, indent=4).encode("utf-8"))
                else:
                    raw_b = zin.read(item.filename)
                    if item.filename == "Metadata/model_settings.config":
                        ms_r = ET.fromstring(raw_b)
                        for idx_p, pl_el in enumerate(ms_r.findall("plate"), start=1):
                            nm = pl_el.find("metadata[@key='plater_name']")
                            plate_names_a1m[idx_p] = nm.attrib.get("value", f"Plate {idx_p} - A1M") if nm is not None else f"Plate {idx_p} - A1M"
                    zout.writestr(item, raw_b)
        ok_n, msg_n = _normalize_3mf_via_bambu_cli(patched_a1m, out_a1m_3mf, plate_names_a1m)
        if not ok_n:
            shutil.copy2(patched_a1m, out_a1m_3mf)

    return {
        "status": "A1M_GENERATED_NATIVE",
        "generated": True,
        "path": str(out_a1m_3mf),
        "plates": len(packed_plates),
        "objects": len(obj_records),
        "reason": f"All {len(obj_records)} object(s) fit native 180x180x180 mm Bambu A1 Mini across {len(packed_plates)} plate(s).",
        "blocking_objects": [],
    }


def verify_repaired_3mf(
    tmf_path: Path,
    *,
    expected_printer: str,
    render_3d: bool = True,
    verify_slicer: bool = True,
    allow_pip: bool = False,
    drive_root: Optional[Path] = None,
    cache_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Run the full 3-gate truth verification stack on a staged `.3mf`:
      1. Zero-OOM Config Guard (`audit_zero_oom_config`)
      2. Real 3D Build-Plate Orientation Audit (`plate_audit.audit_3mf`, renders `*_PlateAudit_3D.jpg`)
      3. Real Bambu Studio CLI Slicer QA (`gcode_telemetry.slice_3mf`, 0 floating warnings + exact grams & hours)
    """
    tmf_path = Path(tmf_path)
    oom = zocg.audit_zero_oom_config(
        tmf_path,
        expected_printer=expected_printer,
        drive_root=drive_root,
        cache_dir=cache_dir,
    )

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        pa_rep = plate_audit.audit_3mf(
            tmf_path,
            out_dir=tmf_path.parent,
            allow_pip=allow_pip,
            render_3d=render_3d,
            run_slicer_qa=False,
        )

    bed_xy = (180.0, 180.0) if expected_printer.upper() == "A1M" else (256.0, 256.0)
    slice_res: Dict[str, Any] = {"checked": False, "ok": True, "warnings": [], "totals": {}}
    if verify_slicer:
        sr = gt.slice_3mf(tmf_path, bed_mm=bed_xy, plate=0, timeout=300, retries=1)
        tots = sr.get("totals") or {}
        mins = float(tots.get("print_time_min", 0.0) or 0.0)
        slice_res = {
            "checked": True,
            "ok": bool(sr.get("ok")),
            "return_code": sr.get("return_code"),
            "plates_checked": len(sr.get("plates") or []),
            "warnings": sr.get("warnings") or [],
            "filament_g": round(float(tots.get("filament_g", 0.0) or 0.0), 2),
            "support_g": round(float(tots.get("support_g", 0.0) or 0.0), 2),
            "print_time_min": round(mins, 2),
            "print_time_hours": round(mins / 60.0, 2),
            "slice_wall_s": sr.get("slice_wall_s", 0.0),
        }

    passed = bool(oom["passed"]) and bool(pa_rep.get("passed")) and bool(slice_res["ok"])
    return {
        "file": tmf_path.name,
        "path": str(tmf_path),
        "printer_key": expected_printer.upper(),
        "passed": passed,
        "zero_oom_guard": oom,
        "plate_audit": {
            "passed": bool(pa_rep.get("passed")),
            "failures": list(pa_rep.get("failures") or []),
            "visual_audit_sheet": pa_rep.get("visual_audit_sheet"),
            "plate_count": len(pa_rep.get("plates") or []),
        },
        "slicer_qa": slice_res,
    }


def repair_model_3mf(
    candidate: BacklogCandidate,
    out_root: Path,
    *,
    render_3d: bool = True,
    verify_slicer: bool = True,
    generate_a1m: bool = True,
    reuse_existing_p2s: Optional[Dict[str, Any]] = None,
    drive_root: Optional[Path] = None,
    cache_dir: Optional[Path] = None,
    heartbeat_cb: Optional[Callable[[str, str], None]] = None,
) -> Dict[str, Any]:
    """
    End-to-end Zero-OOM repair + A1 Mini sibling build + 3-gate QA for ONE model,
    strictly staged inside `out_root/<folder_name>/`.
    """
    t0 = time.perf_counter()
    dr = drive_root or find_drive_root()
    fenced_root = assert_staging_fenced(out_root, drive_root=dr)
    model_dir = Path(candidate.folder_path)
    src_3mf_raw = Path(candidate.source_3mf)

    if is_velvetcaliper_code(candidate.code) or is_velvetcaliper_code(candidate.folder_name):
        raise PermissionError(f"FIREWALL BLOCKED: {candidate.code} is VelvetCaliper!")

    if heartbeat_cb:
        heartbeat_cb("repair_3mf", f"Repairing {candidate.code} ({src_3mf_raw.name})")

    src_3mf, source_note = _select_best_source_3mf_for_p2s(model_dir, src_3mf_raw)
    staged_dir = fenced_root / candidate.folder_name
    staged_dir.mkdir(parents=True, exist_ok=True)

    # Clean standardized P2S output filename
    stem_clean = re.sub(r"(?:_012mm_HighQuality|_016mm_Optimal|_Profile|_v1)$", "", src_3mf.stem, flags=re.I)
    if "p2s" not in stem_clean.lower():
        stem_clean = f"{stem_clean}_P2S"
    out_p2s = staged_dir / f"{stem_clean}_020mm_Standard.3mf"

    # Check if print-in-place / multi-island object is intentional (e.g., articulated/chainmail/multi-part)
    allow_pip = any(k in candidate.folder_name.lower() for k in ("pip", "chainmail", "hinge", "foldable", "brooch", "pendant", "fidget"))

    # Step 1: Zero-OOM P2S Repack + 3-Gate Verification (re-verify live Zero-OOM + plate_audit even when reusing!)
    support_auto_healed = False
    if (
        reuse_existing_p2s is not None
        and out_p2s.is_file()
        and reuse_existing_p2s.get("p2s", {}).get("passed")
        and reuse_existing_p2s.get("p2s", {}).get("slicer_qa", {}).get("ok")
        and Path(str(reuse_existing_p2s.get("p2s", {}).get("plate_audit", {}).get("visual_audit_sheet") or "")).is_file()
    ):
        live_oom = zocg.audit_zero_oom_config(out_p2s, expected_printer="P2S", drive_root=dr, cache_dir=cache_dir)
        live_pa = kp.audit_kit(out_p2s) if not allow_pip else {"passed": True, "failures": []}
        if live_oom["passed"] and live_pa["passed"]:
            repack_info = dict(reuse_existing_p2s.get("repack_info") or {})
            repack_info["reused_verified_p2s"] = True
            support_auto_healed = bool(reuse_existing_p2s.get("support_auto_healed"))
            p2s_ver = dict(reuse_existing_p2s["p2s"])
            p2s_ver["zero_oom_guard"] = live_oom
        else:
            reuse_existing_p2s = None

    if reuse_existing_p2s is None:
        repack_info = repack_p2s_zero_oom(
            src_3mf, out_p2s, force_support_all=False, drive_root=dr, cache_dir=cache_dir
        )
        p2s_ver = verify_repaired_3mf(
            out_p2s,
            expected_printer="P2S",
            render_3d=render_3d,
            verify_slicer=verify_slicer,
            allow_pip=allow_pip,
            drive_root=dr,
            cache_dir=cache_dir,
        )

        # Self-healing retry #1: if plate_audit or Bambu CLI reports floating regions / overhang on support-free profile,
        # automatically enable slim-tree build-plate-only supports and re-verify!
        if not p2s_ver["passed"]:
            warns_txt = " ".join(str(w) for w in (p2s_ver["slicer_qa"].get("warnings") or []))
            pa_txt = " ".join(p2s_ver["plate_audit"].get("failures") or [])
            needs_sup_heal = any(
                tok in (warns_txt + " " + pa_txt).lower()
                for tok in ("floating", "overhang", "support", "tip-over", "tiny unsupported")
            )
            if needs_sup_heal:
                if heartbeat_cb:
                    heartbeat_cb("repair_3mf", f"Self-healing {candidate.code} with slim-tree build-plate-only supports")
                repack_info = repack_p2s_zero_oom(
                    src_3mf, out_p2s, force_support_all=True, drive_root=dr, cache_dir=cache_dir
                )
                p2s_ver = verify_repaired_3mf(
                    out_p2s,
                    expected_printer="P2S",
                    render_3d=render_3d,
                    verify_slicer=verify_slicer,
                    allow_pip=allow_pip,
                    drive_root=dr,
                    cache_dir=cache_dir,
                )
                support_auto_healed = bool(p2s_ver["passed"])

    # Step 2: Native A1 Mini (`0.20mm Standard @BBL A1M`) sibling when geometry fits 180 mm!
    a1m_info: Dict[str, Any] = {"status": "A1M_DISABLED", "generated": False}
    a1m_ver: Optional[Dict[str, Any]] = None
    if generate_a1m and p2s_ver["passed"]:
        out_a1m = staged_dir / f"{re.sub(r'_P2S$', '', stem_clean, flags=re.I)}_A1Mini_020mm_Standard.3mf"
        reused_a1m = False
        if (
            reuse_existing_p2s is not None
            and reuse_existing_p2s.get("a1m")
            and reuse_existing_p2s["a1m"].get("passed")
            and reuse_existing_p2s["a1m"].get("slicer_qa", {}).get("ok")
            and out_a1m.is_file()
        ):
            live_a1m_oom = zocg.audit_zero_oom_config(out_a1m, expected_printer="A1M", drive_root=dr, cache_dir=cache_dir)
            with zipfile.ZipFile(out_a1m, "r") as z_chk:
                ps_a_chk = json.loads(z_chk.read("Metadata/project_settings.config").decode("utf-8"))
            vols_ok = all(float(v) >= 12.0 for v in (ps_a_chk.get("filament_max_volumetric_speed") or ["21"]))
            if live_a1m_oom["passed"] and vols_ok:
                a1m_info = dict(reuse_existing_p2s["a1m_decision"])
                a1m_ver = dict(reuse_existing_p2s["a1m"])
                a1m_ver["zero_oom_guard"] = live_a1m_oom
                reused_a1m = True

        if not reused_a1m:
            if heartbeat_cb:
                heartbeat_cb("repair_3mf_a1m", f"Checking/building A1 Mini sibling for {candidate.code}")
            a1m_info = _try_build_native_a1m_sibling(
                out_p2s, out_a1m, candidate.code, force_support_all=support_auto_healed
            )
            if a1m_info.get("generated"):
                a1m_ver = verify_repaired_3mf(
                    out_a1m,
                    expected_printer="A1M",
                    render_3d=render_3d,
                    verify_slicer=verify_slicer,
                    allow_pip=allow_pip,
                    drive_root=dr,
                    cache_dir=cache_dir,
                )
                # Self-heal A1M with slim-tree supports if needed
                if not a1m_ver["passed"]:
                    warns_a = " ".join(str(w) for w in (a1m_ver["slicer_qa"].get("warnings") or []))
                    pa_a = " ".join(a1m_ver["plate_audit"].get("failures") or [])
                    if any(tok in (warns_a + " " + pa_a).lower() for tok in ("floating", "overhang", "support", "tiny unsupported")):
                        a1m_info = _try_build_native_a1m_sibling(out_p2s, out_a1m, candidate.code, force_support_all=True)
                        a1m_ver = verify_repaired_3mf(
                            out_a1m,
                            expected_printer="A1M",
                            render_3d=render_3d,
                            verify_slicer=verify_slicer,
                            allow_pip=allow_pip,
                            drive_root=dr,
                            cache_dir=cache_dir,
                        )
                if not a1m_ver["passed"]:
                    a1m_info["status"] = "A1M_FAILED_QA"

    # Compute exact proposed Drive destination(s) for dry-run apply manifest (NEVER written automatically!)
    target_rel_06 = f"06_Bambu_3MF_Profile/{out_p2s.name}"
    target_rel_mwr = f"MakerWorld_Ready/{out_p2s.name}" if candidate.has_makerworld_ready else None
    apply_targets = [
        {
            "staged_file": str(out_p2s),
            "drive_dest": str(model_dir / target_rel_06),
            "kind": "P2S_3MF",
        }
    ]
    if p2s_ver["plate_audit"].get("visual_audit_sheet"):
        pa_img = Path(p2s_ver["plate_audit"]["visual_audit_sheet"])
        apply_targets.append({
            "staged_file": str(pa_img),
            "drive_dest": str(model_dir / "06_Bambu_3MF_Profile" / pa_img.name),
            "kind": "P2S_PLATE_AUDIT_JPG",
        })
    if target_rel_mwr:
        apply_targets.append({
            "staged_file": str(out_p2s),
            "drive_dest": str(model_dir / target_rel_mwr),
            "kind": "P2S_MWR_MIRROR",
        })
    if a1m_ver and a1m_ver["passed"]:
        a1m_p = Path(a1m_ver["path"])
        apply_targets.append({
            "staged_file": str(a1m_p),
            "drive_dest": str(model_dir / "06_Bambu_3MF_Profile" / a1m_p.name),
            "kind": "A1M_3MF",
        })
        if a1m_ver["plate_audit"].get("visual_audit_sheet"):
            pa_a1m = Path(a1m_ver["plate_audit"]["visual_audit_sheet"])
            apply_targets.append({
                "staged_file": str(pa_a1m),
                "drive_dest": str(model_dir / "06_Bambu_3MF_Profile" / pa_a1m.name),
                "kind": "A1M_PLATE_AUDIT_JPG",
            })

    return {
        "code": candidate.code,
        "folder_name": candidate.folder_name,
        "bucket": candidate.bucket,
        "al_locked": candidate.al_locked,
        "al_stl_untouched": True,
        "source_3mf": str(src_3mf),
        "source_selection_note": source_note,
        "original_preset": candidate.original_preset,
        "repack_info": repack_info,
        "support_auto_healed": support_auto_healed,
        "p2s": p2s_ver,
        "a1m_decision": a1m_info,
        "a1m": a1m_ver,
        "overall_passed": bool(p2s_ver["passed"]) and (a1m_ver is None or bool(a1m_ver["passed"])),
        "apply_targets": apply_targets,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }


def write_safe_apply_script(
    manifest_path: Path,
    out_script: Path,
) -> Path:
    """
    Emit a standalone, human-inspectable, DRY-RUN-BY-DEFAULT apply script that NEVER
    auto-writes to Drive and NEVER allows modifying any `.stl` file.
    """
    script_code = '''#!/usr/bin/env python3
"""
One-Click Dry-Run Apply Script for Staged Zero-OOM `.3mf` Repairs
=================================================================
SAFETY GUARANTEES:
  1. Defaults to `--dry-run` (prints exact copy plan, writes ZERO bytes to Drive).
  2. Requires BOTH `--apply` AND `--confirm-drive-write` to actually copy files.
  3. Hard-blocks ANY `.stl`, `.blend`, or `.glb` destination (protects `MW_XXAL` STLs!).
  4. Hard-blocks ANY VelvetCaliper (`MW_100-117` / `VC_`) path.
  5. Creates timestamped `.bak` backups before overwriting any existing Drive file.

Usage:
  python apply_staged_3mf_repairs.py                     # Dry-run preview (default)
  python apply_staged_3mf_repairs.py --models MW_09 MW_266 --dry-run
  python apply_staged_3mf_repairs.py --models MW_09 --apply --confirm-drive-write
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path
from typing import List

MANIFEST_PATH = Path(__file__).resolve().parent / "repair_manifest.json"
FORBIDDEN_EXTS = {".stl", ".blend", ".glb", ".obj", ".step", ".stp"}
VELVET_RE = re.compile(r"(?:velvetcaliper|cults3d|\\bMW_1(?:0\\d|1[0-7])\\b|\\bVC_\\d+)", re.I)


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Safe dry-run-first apply script for staged .3mf repairs")
    ap.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    ap.add_argument("--models", nargs="*", help="Optional subset of model codes (e.g. MW_09 MW_266)")
    ap.add_argument("--dry-run", action="store_true", help="Preview copy plan only (default)")
    ap.add_argument("--apply", action="store_true", help="Perform Drive copy (requires --confirm-drive-write)")
    ap.add_argument("--confirm-drive-write", action="store_true", help="Explicit confirmation flag to write to Drive")
    args = ap.parse_args(argv)

    do_apply = bool(args.apply and args.confirm_drive_write and not args.dry_run)
    if args.apply and not args.confirm_drive_write:
        print("REFUSED: --apply requires --confirm-drive-write to prevent accidental Drive writes.")
        return 2

    data = json.loads(args.manifest.read_text(encoding="utf-8"))
    filter_codes = {c.upper() for c in (args.models or [])}
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")

    planned = 0
    copied = 0
    for rec in data.get("repairs", []):
        code = str(rec.get("code", "")).upper()
        if filter_codes and code not in filter_codes:
            continue
        if not rec.get("overall_passed"):
            print(f"[SKIP FAILED QA] {code}: did not pass 3-gate QA — refusing to apply.")
            continue
        for tgt in rec.get("apply_targets", []):
            src = Path(tgt["staged_file"])
            dst = Path(tgt["drive_dest"])
            if dst.suffix.lower() in FORBIDDEN_EXTS:
                print(f"[BLOCKED STL/CAD GUARD] Refusing to touch {dst}")
                return 3
            if VELVET_RE.search(str(src)) or VELVET_RE.search(str(dst)):
                print(f"[BLOCKED FIREWALL] VelvetCaliper path detected: {dst}")
                return 3
            if not src.is_file():
                print(f"[MISSING STAGED FILE] {src}")
                continue
            planned += 1
            mode = "APPLY" if do_apply else "DRY-RUN"
            exists_tag = " (BACKUP+OVERWRITE)" if dst.exists() else " (NEW)"
            print(f"[{mode}] {code} [{tgt.get('kind')}]: {src.name} -> {dst}{exists_tag}")
            if do_apply:
                dst.parent.mkdir(parents=True, exist_ok=True)
                if dst.exists():
                    bak = dst.with_name(f"{dst.stem}.bak_{stamp}{dst.suffix}")
                    shutil.copy2(dst, bak)
                shutil.copy2(src, dst)
                copied += 1

    print(f"\\nSummary: mode={'APPLY' if do_apply else 'DRY-RUN'}, planned={planned}, copied={copied}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
    out_script.parent.mkdir(parents=True, exist_ok=True)
    out_script.write_text(script_code, encoding="utf-8")
    return out_script


def run_batch_3mf_repair(
    *,
    staging_root: Path = DEFAULT_STAGING_ROOT,
    target_codes: Optional[Sequence[str]] = None,
    include_unaudited: Sequence[str] = (),
    max_models: Optional[int] = None,
    render_3d: bool = True,
    verify_slicer: bool = True,
    generate_a1m: bool = True,
    reuse_verified_p2s: bool = False,
    drive_root: Optional[Path] = None,
    heartbeat_cb: Optional[Callable[[str, str], None]] = None,
) -> Dict[str, Any]:
    """
    Scan unpublished Drive backlog models, repair targeted rejected-preset & un-audited
    `.3mf` files locally inside `<staging_root>/staged_3mf_repairs/`, verify with Zero-OOM
    Config Guard + `plate_audit` + real Bambu Studio CLI, and write `repair_manifest.json`
    + safe dry-run apply script.
    """
    t0 = time.perf_counter()
    dr = drive_root or find_drive_root()
    fenced_staging = assert_staging_fenced(staging_root, drive_root=dr)
    out_root = fenced_staging / "staged_3mf_repairs"
    cache_dir = fenced_staging / "_template_cache"
    out_root.mkdir(parents=True, exist_ok=True)

    prev_by_code: Dict[str, Dict[str, Any]] = {}
    prev_man_p = out_root / "repair_manifest.json"
    if reuse_verified_p2s and prev_man_p.is_file():
        try:
            prev_man = json.loads(prev_man_p.read_text(encoding="utf-8"))
            prev_by_code = {str(r.get("code", "")).upper(): r for r in prev_man.get("repairs", [])}
        except Exception:
            prev_by_code = {}

    scan = scan_backlog_3mfs(drive_root=dr)

    # Order candidates: priority rejected-preset models first, then any additional requested unaudited models
    rej_by_code = {c["code"]: BacklogCandidate(**c) for c in scan["rejected_presets"]}
    unaud_by_code = {c["code"]: BacklogCandidate(**c) for c in scan["unaudited_in_production"]}

    selected: List[BacklogCandidate] = []
    seen: Set[str] = set()
    codes_to_run = list(target_codes) if target_codes is not None else list(PRIORITY_REJECTED_CODES)
    for c in codes_to_run:
        cu = c.strip().upper()
        if cu in rej_by_code and cu not in seen:
            selected.append(rej_by_code[cu])
            seen.add(cu)
        elif cu in unaud_by_code and cu not in seen:
            selected.append(unaud_by_code[cu])
            seen.add(cu)
    for c in include_unaudited:
        cu = c.strip().upper()
        if cu in unaud_by_code and cu not in seen:
            selected.append(unaud_by_code[cu])
            seen.add(cu)
    if max_models is not None:
        selected = selected[: int(max_models)]

    repairs: List[Dict[str, Any]] = []
    for cand in selected:
        rec = repair_model_3mf(
            cand,
            out_root,
            render_3d=render_3d,
            verify_slicer=verify_slicer,
            generate_a1m=generate_a1m,
            reuse_existing_p2s=prev_by_code.get(cand.code) if reuse_verified_p2s else None,
            drive_root=dr,
            cache_dir=cache_dir,
            heartbeat_cb=heartbeat_cb,
        )
        repairs.append(rec)

    p2s_passed = sum(1 for r in repairs if r["p2s"]["passed"])
    rejected_repairs = [r for r in repairs if r["bucket"] == "REJECTED_PRESET"]
    rejected_passed = sum(1 for r in rejected_repairs if r["p2s"]["passed"])
    a1m_eligible = [r for r in repairs if r["a1m_decision"].get("status") not in ("A1M_SKIPPED_MONOLITH_TOO_LARGE", "A1M_SKIPPED_MULTICOLOR_MULTI_SLOT", "A1M_DISABLED")]
    a1m_passed = sum(1 for r in repairs if r.get("a1m") and r["a1m"]["passed"])
    total_oom_mismatches = sum(
        int(r["p2s"]["zero_oom_guard"]["mismatch_count"])
        + (int(r["a1m"]["zero_oom_guard"]["mismatch_count"]) if r.get("a1m") else 0)
        for r in repairs
    )

    manifest = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "drive_root": str(dr),
        "drive_read_only_guaranteed": True,
        "staging_dir": str(out_root),
        "backlog_scan_summary": {
            "rejected_preset_models_on_drive": scan["rejected_preset_count"],
            "missing_settings_models_on_drive": scan["missing_settings_count"],
            "unaudited_in_production_models_on_drive": scan["unaudited_in_production_count"],
            "all_rejected_codes": [c["code"] for c in scan["rejected_presets"]],
        },
        "metrics": {
            "models_processed": len(repairs),
            "rejected_preset_processed": len(rejected_repairs),
            "rejected_preset_passed": rejected_passed,
            "rejected_preset_pass_rate": round(rejected_passed / max(1, len(rejected_repairs)), 4),
            "p2s_passed": p2s_passed,
            "a1m_generated_and_passed": a1m_passed,
            "a1m_eligible_count": len(a1m_eligible),
            "total_zero_oom_mismatches": total_oom_mismatches,
            "elapsed_sec": round(time.perf_counter() - t0, 2),
        },
        "repairs": repairs,
    }

    manifest_path = out_root / "repair_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    apply_script = write_safe_apply_script(manifest_path, out_root / "apply_staged_3mf_repairs.py")
    manifest["manifest_path"] = str(manifest_path)
    manifest["apply_script_path"] = str(apply_script)
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Zero-OOM Standard-Preset .3mf Backlog Repair Factory")
    ap.add_argument("--staging-dir", type=Path, default=DEFAULT_STAGING_ROOT)
    ap.add_argument("--models", nargs="*", help="Specific MW codes to repair (default: priority rejected-preset models)")
    ap.add_argument("--include-unaudited", nargs="*", default=[], help="Extra un-audited IN PRODUCTION codes")
    ap.add_argument("--max-models", type=int, default=None)
    ap.add_argument("--no-render", action="store_true", help="Skip Blender 3D PlateAudit JPG renders")
    ap.add_argument("--no-slicer", action="store_true", help="Skip Bambu Studio CLI slice verification")
    ap.add_argument("--no-a1m", action="store_true", help="Skip A1 Mini sibling generation")
    ap.add_argument("--scan-only", action="store_true", help="Scan Drive read-only and print backlog counts")
    args = ap.parse_args(argv)

    if args.scan_only:
        scan = scan_backlog_3mfs()
        print(json.dumps({k: v for k, v in scan.items() if k != "unaudited_in_production"}, indent=2))
        return 0

    res = run_batch_3mf_repair(
        staging_root=args.staging_dir,
        target_codes=args.models,
        include_unaudited=args.include_unaudited,
        max_models=args.max_models,
        render_3d=not args.no_render,
        verify_slicer=not args.no_slicer,
        generate_a1m=not args.no_a1m,
    )
    print(json.dumps(res["metrics"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
