#!/usr/bin/env python3
"""
sprint_01_printcraft.kit_packer
===============================
Dual-printer (Bambu P2S 256 mm + A1 Mini 180 mm) native multi-plate `.3mf` packing on top of
the canonical SDK writer (`cosplaydad.cad.pack_3mf.pack_plates` ->
`build_mw100_bambu_3mf.build_native_multiplate_3mf`).

The SDK writer is P2S-only (hard-coded 256 mm bed, 307.2 mm plate pitch, MW_94 P2S
`project_settings.config`). `printer_profile_context()` temporarily re-targets that SAME writer to
the A1 Mini (180 mm bed, 216 mm pitch, verified native A1 Mini `project_settings.config`
cloned from MW_92's A1 Mini `.3mf`, `0.20mm Standard @BBL A1M`) without copying any packing
plumbing. Every Bambu CLI touch is serialized via `acquire_bambu_cli_lock`.
"""

from __future__ import annotations

import contextlib
import json
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.bambu_slice_qa import acquire_bambu_cli_lock

CACHE_DIR = Path(tempfile.gettempdir()) / "cd3d_printcraft"
SPRINT_STAGING = CACHE_DIR


@dataclass(frozen=True)
class PrinterProfile:
    key: str
    label: str
    bed: Tuple[float, float, float]
    process: str
    plate_pitch: float
    edge_margin_mm: float = 6.0


PRINTERS: Dict[str, PrinterProfile] = {
    "P2S": PrinterProfile("P2S", "Bambu Lab P2S (256 x 256 x 256 mm)", (256.0, 256.0, 256.0), "0.20mm Standard @BBL P2S", 307.2),
    "A1M": PrinterProfile("A1M", "Bambu Lab A1 mini (180 x 180 x 180 mm)", (180.0, 180.0, 180.0), "0.20mm Standard @BBL A1M", 216.0),
}

# Supported-print overrides (tree auto, build-plate only, >= 8 mm brim satisfies plate_audit tall-shell rule)
SUPPORTED_OVERRIDES: Dict[str, str] = {
    "brim_type": "outer_only",
    "brim_width": "8",
    "enable_support": "1",
    "support_type": "tree(auto)",
    "support_on_build_plate_only": "1",
}
ZERO_SUPPORT_OVERRIDES: Dict[str, str] = {"brim_type": "no_brim", "enable_support": "0"}
ZERO_SUPPORT_BRIM_OVERRIDES: Dict[str, str] = {"brim_type": "outer_only", "brim_width": "5", "enable_support": "0"}


BBL_PROCESS_DIR = Path(r"C:\Program Files\Bambu Studio\resources\profiles\BBL\process")
_META_KEYS = {"type", "name", "inherits", "from", "setting_id", "instantiation", "description", "compatible_printers",
              "compatible_printers_condition", "filament_id", "is_custom_defined", "version"}
# Studio support standard (prop-qa-gate): easy-peel slim tree supports on top of the stock preset
STUDIO_SUPPORT_KEYS = ("support_style", "tree_support_wall_count", "support_threshold_angle", "support_top_z_distance",
                       "support_bottom_z_distance", "support_object_xy_distance", "support_interface_top_layers",
                       "support_interface_bottom_layers")


def resolve_bbl_process(name: str) -> Dict[str, Any]:
    """Resolve a stock Bambu system process preset (following `inherits`) into a flat dict."""
    chain = []
    cur: Optional[str] = name
    while cur:
        p = BBL_PROCESS_DIR / f"{cur}.json"
        if not p.is_file():
            break
        j = json.loads(p.read_text(encoding="utf-8"))
        chain.append(j)
        cur = j.get("inherits")
    out: Dict[str, Any] = {}
    for j in reversed(chain):
        for k, v in j.items():
            if k not in _META_KEYS:
                out[k] = v
    return out


def stock_process_overrides(name: str, template: Dict[str, Any]) -> Dict[str, Any]:
    """Stock preset values coerced to the template's scalar/list shape (only keys the template has)."""
    out: Dict[str, Any] = {}
    for k, v in resolve_bbl_process(name).items():
        if k not in template:
            continue
        tv = template[k]
        if isinstance(tv, list) and not isinstance(v, list):
            out[k] = [str(v)] * max(1, len(tv))
        elif isinstance(tv, list) and isinstance(v, list):
            out[k] = [str(x) for x in v] if len(v) == len(tv) else ([str(v[0])] * len(tv) if v else tv)
        elif not isinstance(tv, list) and isinstance(v, list):
            out[k] = str(v[0]) if v else tv
        else:
            out[k] = str(v)
    out["print_settings_id"] = name
    return out


def _a1m_template_settings() -> Dict[str, Any]:
    """Load the verified native A1 Mini project_settings (staging cache, else read-only Drive MW_92)."""
    cache = SPRINT_STAGING / "templates" / "a1m_project_settings.json"
    if cache.is_file():
        return json.loads(cache.read_text(encoding="utf-8"))
    src = SPRINT_STAGING / "templates" / "a1m_ref.3mf"
    if not src.is_file():
        from cosplaydad.config import find_drive_root

        src = (
            Path(find_drive_root()) / "04_MakerWorld_Models" / "MW_92_Standing_Highland_Cow_And_Wooden_Fence"
            / "06_Bambu_3MF_Profile" / "Standing_Highland_Cow_And_Wooden_Fence_2Plate_A1Mini.3mf"
        )
    with zipfile.ZipFile(src, "r") as zr:
        ps = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(ps, indent=2), encoding="utf-8")
    except OSError:
        pass
    return ps


def _make_a1m_loader():
    def load_bambu_a1m_settings_template(filament_colors, any_supports, plate_count=1, project_overrides=None):
        ps = _a1m_template_settings()
        ver = str(ps.get("version", "02.08.02.61"))
        ps["printable_area"] = ["0x0", "180x0", "180x180", "0x180"]
        ps["printable_height"] = "180"
        ps["curr_bed_type"] = "Textured PEI Plate"
        ps["print_settings_id"] = "0.20mm Standard @BBL A1M"
        ps["layer_height"] = "0.2"
        ps["initial_layer_print_height"] = "0.2"
        ps["wall_loops"] = "3"
        ps["wall_generator"] = "arachne"
        ps["sparse_infill_density"] = "15%"
        ps["sparse_infill_pattern"] = "gyroid"
        ps["enable_support"] = "1" if any_supports else "0"
        ps["support_type"] = "tree(auto)"
        ps["support_on_build_plate_only"] = "1"
        ps["enable_prime_tower"] = "0"
        ps["brim_type"] = "no_brim"
        ps["brim_width"] = "5"
        ps["brim_object_gap"] = "0.1"
        n_pl = max(1, int(plate_count))
        for k in ("wipe_tower_x", "wipe_tower_y"):
            if isinstance(ps.get(k), list) and ps[k]:
                ps[k] = [str(ps[k][0])] * n_pl
        if isinstance(ps.get("filament_colour"), list):
            for i in range(min(len(filament_colors), len(ps["filament_colour"]))):
                ps["filament_colour"][i] = filament_colors[i]
        if project_overrides:
            for k, v in project_overrides.items():
                ps[k] = v
        return json.dumps(ps, indent=4).encode("utf-8"), ver

    return load_bambu_a1m_settings_template


@contextlib.contextmanager
def printer_profile_context(printer: PrinterProfile) -> Iterator[Any]:
    """Temporarily retarget the canonical SDK native writer to `printer` (P2S = no-op)."""
    bm = pack_3mf._load_bambu_builder()
    if printer.key == "P2S":
        yield bm
        return
    saved = {k: getattr(bm, k) for k in ("BED_W", "BED_H", "BED_Z", "PLATE_PITCH", "load_bambu_p2s_settings_template")}
    try:
        bm.BED_W, bm.BED_H, bm.BED_Z = printer.bed
        bm.PLATE_PITCH = printer.plate_pitch
        bm.load_bambu_p2s_settings_template = _make_a1m_loader()
        yield bm
    finally:
        for k, v in saved.items():
            setattr(bm, k, v)


_OV_CACHE: Dict[str, Dict[str, Any]] = {}
_SDK_OWNED = ("enable_support", "support_type", "support_on_build_plate_only", "brim_type", "brim_width",
              "brim_object_gap", "enable_prime_tower", "wipe_tower_x", "wipe_tower_y")


def project_overrides_for(printer: PrinterProfile) -> Dict[str, Any]:
    """Full stock `0.20mm Standard @BBL <printer>` process values + studio slim-tree support standard."""
    if printer.key in _OV_CACHE:
        return dict(_OV_CACHE[printer.key])
    if printer.key == "P2S":
        bm = pack_3mf._load_bambu_builder()
        tmpl = json.loads(bm.load_bambu_p2s_settings_template(["#8A734D"], False)[0].decode("utf-8"))
    else:
        tmpl = _a1m_template_settings()
    ov = stock_process_overrides(printer.process, tmpl)
    std = pack_3mf.QUALITY_PROFILES["standard_020"]
    for k in STUDIO_SUPPORT_KEYS:
        if k in std:
            ov[k] = std[k]
    for k in _SDK_OWNED:
        ov.pop(k, None)
    ov.update({"print_settings_id": printer.process, "layer_height": "0.2", "initial_layer_print_height": "0.2"})
    _OV_CACHE[printer.key] = dict(ov)
    return ov


def shelf_pack(
    items: Sequence[Dict[str, Any]],
    printer: PrinterProfile,
    gap_mm: float = 4.0,
    one_per_plate: bool = False,
) -> List[List[Dict[str, Any]]]:
    """
    Shelf-pack `items` (each with `w`, `d`, `brim` mm footprint) onto minimal plates.
    Brim rings are included in the footprint; returns per-plate lists with `cx`, `cy` set.
    """
    bw, bd = printer.bed[0], printer.bed[1]
    m = printer.edge_margin_mm
    uw, ud = bw - 2.0 * m, bd - 2.0 * m
    order = sorted(items, key=lambda it: (-(it["d"] + 2 * it["brim"]), -(it["w"] + 2 * it["brim"])))
    plates: List[List[Dict[str, Any]]] = []
    shelves_per_plate: List[List[List[float]]] = []
    for it in order:
        pad = float(it.get("pad", 0.0))
        fw, fd = it["w"] + 2.0 * it["brim"] + 2.0 * pad, it["d"] + 2.0 * it["brim"] + 2.0 * pad
        if fw > uw + 1e-6 or fd > ud + 1e-6:
            # padding is a soft clearance: drop it before giving up
            fw, fd = it["w"] + 2.0 * it["brim"], it["d"] + 2.0 * it["brim"]
        if fw > uw + 1e-6 or fd > ud + 1e-6:
            raise ValueError(f"{it['name']} footprint {fw:.1f}x{fd:.1f} exceeds usable {uw:.0f}x{ud:.0f} on {printer.key}")
        placed = False
        for pi, shelves in enumerate([] if one_per_plate else shelves_per_plate):
            for sh in shelves:
                y0, sh_h, xcur = sh
                if xcur + fw <= uw + 1e-6 and fd <= sh_h + 1e-6:
                    plates[pi].append({**it, "_x0": xcur, "_y0": y0, "_fw": fw, "_fd": fd})
                    sh[2] = xcur + fw + gap_mm
                    placed = True
                    break
            if placed:
                break
            ny = shelves[-1][0] + shelves[-1][1] + gap_mm
            if ny + fd <= ud + 1e-6:
                plates[pi].append({**it, "_x0": 0.0, "_y0": ny, "_fw": fw, "_fd": fd})
                shelves.append([ny, fd, fw + gap_mm])
                placed = True
                break
        if not placed:
            plates.append([{**it, "_x0": 0.0, "_y0": 0.0, "_fw": fw, "_fd": fd}])
            shelves_per_plate.append([[0.0, fd, fw + gap_mm]])
    # Center each plate's packed group on the bed
    for pl in plates:
        x1 = max(p["_x0"] + p["_fw"] for p in pl)
        y1 = max(p["_y0"] + p["_fd"] for p in pl)
        sx = m + 0.5 * (uw - x1)
        sy = m + 0.5 * (ud - y1)
        for p in pl:
            p["cx"] = round(sx + p["_x0"] + 0.5 * p["_fw"], 3)
            p["cy"] = round(sy + p["_y0"] + 0.5 * p["_fd"], 3)
    return plates


def pack_kit_3mf(
    plates: Sequence[Sequence[Dict[str, Any]]],
    printer: PrinterProfile,
    out_3mf: Path,
    title: str,
    color: str = "#8A734D",
    plate_prefix: str = "Plate",
) -> Path:
    """Write the native Bambu `.3mf` for `printer` from shelf-packed plates (each item: stl, name, cx, cy, overrides)."""
    spec = []
    for i, pl in enumerate(plates, 1):
        objs = [
            (Path(p["stl"]), str(p["name"]), float(p["cx"]), float(p["cy"]), dict(p["overrides"]), 1, color)
            for p in pl
        ]
        spec.append((f"{plate_prefix} {i} - {printer.key}", color, 1, objs))
    with acquire_bambu_cli_lock(timeout_s=1200.0):
        with printer_profile_context(printer):
            pack_3mf.pack_plates(
                spec,
                filaments=[color],
                out_path=Path(out_3mf),
                title=title,
                run_audit=False,
                project_overrides=project_overrides_for(printer),
                quality="standard_020",
            )
    return Path(out_3mf)


def read_3mf_printer(path_3mf: Path) -> Dict[str, Any]:
    with zipfile.ZipFile(path_3mf, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
    return {
        "printer_model": ps.get("printer_model"),
        "printer_settings_id": ps.get("printer_settings_id"),
        "print_settings_id": ps.get("print_settings_id"),
        "printable_area": ps.get("printable_area"),
        "printable_height": ps.get("printable_height"),
    }


def audit_kit(path_3mf: Path) -> Dict[str, Any]:
    """Mandatory `plate_audit.audit_3mf(..., render_3d=False)` floor gate."""
    import contextlib as _cl
    import io

    buf = io.StringIO()
    with _cl.redirect_stdout(buf):
        rep = plate_audit.audit_3mf(Path(path_3mf), render_3d=False)
    return {"passed": bool(rep.get("passed")), "failures": list(rep.get("failures") or []), "plates": rep.get("plates")}


__all__ = [
    "PrinterProfile", "PRINTERS", "SUPPORTED_OVERRIDES", "ZERO_SUPPORT_OVERRIDES", "ZERO_SUPPORT_BRIM_OVERRIDES",
    "printer_profile_context", "shelf_pack", "pack_kit_3mf", "audit_kit", "read_3mf_printer",
]
