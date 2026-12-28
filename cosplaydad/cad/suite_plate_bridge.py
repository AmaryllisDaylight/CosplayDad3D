#!/usr/bin/env python3
"""
Ready-Plate Suite Bridge & OpenSCAD Customizer Boundary Fuzz-Verifier
=====================================================================
Bridges `cosplaydad.cad.ready_plate_factory` (multi-plate P2S 256mm + A1 Mini
180mm compiler) into the studio's real parametric suites in `generators/`,
providing:

  1. Read-only auto-discovery of `generators/` `.scad` and Python parametric
     suites with strict VelvetCaliper / Nora firewalling.
  2. Reusable `SuiteSpec` recipe registry covering ALL 8 production `.scad`
     families (17/17 production `.scad` files!) + Python callable strap hardware:
       - `TABLETOP_ROUND_BASES_LOCAL`   (`01_universal_miniature_bases.scad`)
       - `TABLETOP_MOVEMENT_TRAYS_LOCAL`(`02_parametric_movement_trays.scad`)
       - `TABLETOP_CONVERTERS_LOCAL`    (`03_base_size_converters.scad`)
       - `TABLETOP_DISPLAY_PLINTHS`     (`04_display_plinths_and_flight_stands.scad`)
       - `MINI_BOOK_STUDIO`             (`cosplaydad_mini_book_studio.scad`)
       - `FOCAL_BEAD_STUDIO`            (`cosplaydad_focal_and_spacer_bead_studio.scad`)
       - `MINI_BOOK_SPRAY_RACK`         (`cosplaydad_mini_book_spray_rack.scad`)
       - `CHRISTMAS_TREE_STUDIO`        (`cosplaydad_christmas_tree_studio.scad`)
       - `SNOWFLAKE_STUDIO`             (`cosplaydad_snowflake_studio.scad`)
       - `ORNAMENT_BAUBLE_STUDIO`       (`cosplaydad_ornament_studio.scad`)
       - `CHAINMAIL_JOINERS_AND_CLIPS`  (`cosplaydad_euro4in1_maille.scad` + dart clip + sternum clasp)
       - `CHAINMAIL_FRONT_CLASPS`       (`front_closure_bra_clasp.scad` + `front_pushbutton_clasp.scad` paired sets)
       - `CHAINMAIL_SWATCHES_PIP`       (`cosplaydad_euro4in1_maille.scad` 3x3 PIP swatches, `allow_pip=True`)
       - `HYPE_CHAIN_LINKS`             (`HypeChain_All_Styles_Customizer.scad` via PMM `mw_plate_1()` shim)
       - `WALL_PLUG_PATHER`             (`Universal_Plug_Pather_Customizer.scad`)
       - `COSPLAY_STRAP_HARDWARE`       (Python `manifold3d` callable with >=20mm `COSPLAY / DAD 3D` shield)
  3. Automatic OpenSCAD PMM v0.10.0+ wrapper-shim synthesis (in scratch/cache
     dir ONLY — never modifying `generators/`) + resilient Bambu CLI retry
     wrappers under `acquire_bambu_cli_lock()`.
  4. `fuzz_verify_scad(...)`: parses OpenSCAD Customizer parameter ranges
     (`// [min:step:max]`, `[min:max]`, `[k:Label, ...]`, `[opt1, opt2]`),
     generates a Tab- and dynamic-range-prioritized combinatorial boundary test
     matrix (defaults, min/max edges, aspect extremes, all-min/all-max compound
     stress, A1-Mini bed preset, and enum sweeps), compiles via
     `find_openscad_exe_robust()`, audits BOTH raw OpenSCAD STL and repaired
     manifold topology + bed fit + DfAM contact/overhangs, and emits crisp
     `fuzz_report.json` (+ optional Markdown summary) with auto-remediation hints.
"""

from __future__ import annotations

import dataclasses
import functools
import hashlib
import json
import math
import re
import shutil
import subprocess
import tempfile
import time
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import find_bambu_studio_exe
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.ready_plate_factory import (
    PRINTER_A1M,
    PRINTER_P2S,
    PRINTERS_BY_KEY,
    CompiledPart,
    PackBuildResult,
    PackedPlate,
    PartSpec,
    PlateSpec,
    PrinterSpec,
    SuiteSpec,
    _analyze_compiled_stl,
    _format_scad_define,
    build_multiplate_3mf,
    compile_suite_parts,
    find_openscad_exe_robust,
    pack_plate,
    render_plate_index_graphic,
    sanitize_bambu_name,
    verify_3mf_with_bambu_slicer,
    write_bom_files,
)
from cosplaydad.cad.ready_plate_presets import make_cosplay_strap_hardware_suite
from cosplaydad.cad.stl_io import audit_dfam_part, export_watertight_stl
from cosplaydad.config import find_workspace_root

# ---------------------------------------------------------------------------
# Standing Studio Guardrails & VelvetCaliper Firewall
# ---------------------------------------------------------------------------

_VELVET_CALIPER_RE = re.compile(
    r"(velvet\s*caliper|velvetcaliper|\bnora\b|mw[_\-\s]?1(?:0[0-9]|1[0-7])(?!\d))",
    re.IGNORECASE,
)

STANDARD_BAMBU_PRESETS: Dict[str, str] = {
    "p2s": "0.20mm Standard @BBL P2S",
    "a1m": "0.20mm Standard @BBL A1M",
}


def is_velvetcaliper_firewalled(text_or_path: Any) -> bool:
    """Return True if a path, ID, or metadata string touches firewalled VelvetCaliper / MW_100-117."""
    return bool(_VELVET_CALIPER_RE.search(str(text_or_path or "")))


# ---------------------------------------------------------------------------
# OpenSCAD Customizer Schema Parser
# ---------------------------------------------------------------------------

@dataclass
class ScadParam:
    name: str
    default: Any
    param_type: str  # "number" | "enum" | "bool" | "string" | "color" | "font"
    tab: str = "General"
    tab_index: int = 0
    description: str = ""
    min_val: Optional[float] = None
    step_val: Optional[float] = None
    max_val: Optional[float] = None
    is_int: bool = False
    options: List[Any] = field(default_factory=list)
    option_labels: Dict[str, str] = field(default_factory=dict)
    raw_spec: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "default": self.default,
            "param_type": self.param_type,
            "tab": self.tab,
            "tab_index": self.tab_index,
            "description": self.description,
            "min_val": self.min_val,
            "step_val": self.step_val,
            "max_val": self.max_val,
            "is_int": self.is_int,
            "options": self.options,
            "option_labels": self.option_labels,
        }


@dataclass
class ScadSchema:
    scad_path: Path
    rel_path: str
    family: str
    is_prototype: bool
    exec_mode: str  # "direct" | "cli_preview" | "pmm_module"
    pmm_modules: List[str]
    tabs: List[str]
    params: List[ScadParam]
    hidden_vars: List[str]
    has_cli_preview: bool
    has_constraint_warning: bool

    def param_map(self) -> Dict[str, ScadParam]:
        return {p.name: p for p in self.params}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scad_path": str(self.scad_path),
            "rel_path": self.rel_path,
            "family": self.family,
            "is_prototype": self.is_prototype,
            "exec_mode": self.exec_mode,
            "pmm_modules": list(self.pmm_modules),
            "tabs": list(self.tabs),
            "param_count": len(self.params),
            "numeric_param_count": sum(1 for p in self.params if p.param_type == "number"),
            "enum_param_count": sum(1 for p in self.params if p.param_type == "enum"),
            "bool_param_count": sum(1 for p in self.params if p.param_type == "bool"),
            "has_cli_preview": self.has_cli_preview,
            "has_constraint_warning": self.has_constraint_warning,
            "params": [p.to_dict() for p in self.params],
        }


_TAB_RE = re.compile(r"^\s*/\*\s*\[([^\]]+)\]\s*\*/\s*$")
_ASSIGN_RE = re.compile(
    r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^;]+?)\s*;\s*(?://\s*(.*))?$"
)
_NUM_RANGE_RE = re.compile(
    r"^\[\s*(-?\d+(?:\.\d+)?)\s*:\s*(-?\d+(?:\.\d+)?)(?:\s*:\s*(-?\d+(?:\.\d+)?))?\s*\]$"
)
_PMM_MOD_RE = re.compile(r"^\s*module\s+(mw_plate_\d+|mw_assembly_view)\s*\(", re.MULTILINE)
_CLI_PREV_CALL_RE = re.compile(r"if\s*\(\s*cli_preview\s*\)")


def _parse_scad_literal(raw: str) -> Tuple[Any, str]:
    s = raw.strip()
    if s == "true":
        return True, "bool"
    if s == "false":
        return False, "bool"
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1], "string"
    if re.fullmatch(r"-?\d+", s):
        return int(s), "int"
    if re.fullmatch(r"-?\d+\.\d+", s):
        return float(s), "float"
    return None, "expr"


def _split_top_level_csv(inner: str) -> List[str]:
    parts: List[str] = []
    cur: List[str] = []
    in_quote = False
    depth = 0
    for ch in inner:
        if ch == '"' and (not cur or cur[-1] != "\\"):
            in_quote = not in_quote
            cur.append(ch)
        elif not in_quote and ch in "([":
            depth += 1
            cur.append(ch)
        elif not in_quote and ch in ")]":
            depth = max(0, depth - 1)
            cur.append(ch)
        elif not in_quote and depth == 0 and ch == ",":
            tok = "".join(cur).strip()
            if tok:
                parts.append(tok)
            cur = []
        else:
            cur.append(ch)
    tok = "".join(cur).strip()
    if tok:
        parts.append(tok)
    return parts


def _parse_enum_options(spec_inner: str, default_kind: str) -> Tuple[List[Any], Dict[str, str]]:
    tokens = _split_top_level_csv(spec_inner)
    opts: List[Any] = []
    labels: Dict[str, str] = {}
    for tok in tokens:
        if ":" in tok:
            if ":style=" in tok:
                if tok.count(":") >= 2:
                    idx = tok.rfind(":")
                    val_s, lbl_s = tok[:idx].strip(), tok[idx + 1 :].strip()
                else:
                    val_s, lbl_s = tok.strip(), tok.strip()
            else:
                val_s, lbl_s = tok.split(":", 1)
                val_s, lbl_s = val_s.strip(), lbl_s.strip()
        else:
            val_s, lbl_s = tok.strip(), tok.strip()

        if len(val_s) >= 2 and val_s[0] == '"' and val_s[-1] == '"':
            val_s = val_s[1:-1]

        if default_kind == "int" and re.fullmatch(r"-?\d+", val_s):
            v: Any = int(val_s)
        elif default_kind == "float" and re.fullmatch(r"-?\d+(?:\.\d+)?", val_s):
            v = float(val_s)
        else:
            v = val_s
        opts.append(v)
        labels[str(v)] = lbl_s
    return opts, labels


def parse_scad_customizer(scad_path: Path, workspace_root: Optional[Path] = None) -> ScadSchema:
    """
    Parse OpenSCAD Customizer parameters (`/* [Tab] */`, `// [min:step:max]`,
    `// [opt:Label, ...]`, booleans, strings, color/font annotations) and detect
    MakerWorld PMM execution mode (`direct` vs `cli_preview` vs `pmm_module`).
    """
    scad_path = Path(scad_path).resolve()
    ws = Path(workspace_root).resolve() if workspace_root else find_workspace_root().resolve()
    try:
        rel = scad_path.relative_to(ws).as_posix()
    except ValueError:
        rel = scad_path.name

    parts = Path(rel).parts
    family = parts[1] if len(parts) >= 2 and parts[0] == "generators" else scad_path.parent.name
    is_prototype = any(p.lower() == "prototypes" for p in scad_path.parts)

    text = scad_path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()

    current_tab = "General"
    current_tab_idx = 0
    in_hidden = False
    tabs: List[str] = []
    params: List[ScadParam] = []
    hidden_vars: List[str] = []
    pending_comments: List[str] = []
    brace_depth = 0

    for line in lines:
        stripped = line.strip()
        if brace_depth == 0:
            m_tab = _TAB_RE.match(line)
            if m_tab:
                tab_name = m_tab.group(1).strip()
                pending_comments.clear()
                if tab_name.lower() == "hidden":
                    in_hidden = True
                else:
                    in_hidden = False
                    current_tab = tab_name
                    if tab_name not in tabs:
                        tabs.append(tab_name)
                    current_tab_idx = tabs.index(tab_name)
                continue

            if stripped.startswith("//"):
                c_txt = stripped.lstrip("/").strip()
                if c_txt and not set(c_txt) <= {"=", "-", "*"}:
                    pending_comments.append(c_txt)
                continue

            if not stripped:
                pending_comments.clear()
                continue

            if stripped.startswith(("module ", "function ", "include ", "use ")):
                pending_comments.clear()
            else:
                m_as = _ASSIGN_RE.match(line)
                if m_as:
                    var_name = m_as.group(1)
                    raw_val = m_as.group(2).strip()
                    comment_tail = (m_as.group(3) or "").strip()

                    if var_name.startswith("$"):
                        pending_comments.clear()
                    elif in_hidden:
                        hidden_vars.append(var_name)
                        pending_comments.clear()
                    else:
                        lit_val, lit_kind = _parse_scad_literal(raw_val)
                        if lit_kind != "expr":
                            desc = " ".join(pending_comments[-2:]) if pending_comments else ""
                            pending_comments.clear()
                            c_low = comment_tail.lower()

                            if c_low == "color":
                                params.append(
                                    ScadParam(
                                        name=var_name,
                                        default=lit_val,
                                        param_type="color",
                                        tab=current_tab,
                                        tab_index=current_tab_idx,
                                        description=desc,
                                        raw_spec=comment_tail,
                                    )
                                )
                            elif c_low == "font":
                                params.append(
                                    ScadParam(
                                        name=var_name,
                                        default=lit_val,
                                        param_type="font",
                                        tab=current_tab,
                                        tab_index=current_tab_idx,
                                        description=desc,
                                        raw_spec=comment_tail,
                                    )
                                )
                            elif comment_tail.startswith("[") and "]" in comment_tail:
                                spec_str = comment_tail[: comment_tail.rfind("]") + 1]
                                m_rng = _NUM_RANGE_RE.match(spec_str)
                                if m_rng and lit_kind in ("int", "float"):
                                    v1 = float(m_rng.group(1))
                                    v2 = float(m_rng.group(2))
                                    v3 = float(m_rng.group(3)) if m_rng.group(3) is not None else None
                                    if v3 is not None:
                                        mn, stp, mx = v1, v2, v3
                                    else:
                                        mn, stp, mx = v1, 1.0 if lit_kind == "int" else 0.1, v2
                                    is_i = (
                                        lit_kind == "int"
                                        and "." not in m_rng.group(1)
                                        and "." not in m_rng.group(2)
                                        and (m_rng.group(3) is None or "." not in m_rng.group(3))
                                    )
                                    params.append(
                                        ScadParam(
                                            name=var_name,
                                            default=lit_val,
                                            param_type="number",
                                            tab=current_tab,
                                            tab_index=current_tab_idx,
                                            description=desc,
                                            min_val=mn,
                                            step_val=stp,
                                            max_val=mx,
                                            is_int=is_i,
                                            raw_spec=spec_str,
                                        )
                                    )
                                else:
                                    inner = spec_str[1:-1].strip()
                                    opts, labels = _parse_enum_options(inner, lit_kind)
                                    params.append(
                                        ScadParam(
                                            name=var_name,
                                            default=lit_val,
                                            param_type="enum",
                                            tab=current_tab,
                                            tab_index=current_tab_idx,
                                            description=desc,
                                            options=opts,
                                            option_labels=labels,
                                            raw_spec=spec_str,
                                        )
                                    )
                            elif lit_kind == "bool":
                                params.append(
                                    ScadParam(
                                        name=var_name,
                                        default=lit_val,
                                        param_type="bool",
                                        tab=current_tab,
                                        tab_index=current_tab_idx,
                                        description=desc,
                                        options=[False, True],
                                    )
                                )
                            elif lit_kind in ("int", "float"):
                                params.append(
                                    ScadParam(
                                        name=var_name,
                                        default=lit_val,
                                        param_type="number",
                                        tab=current_tab,
                                        tab_index=current_tab_idx,
                                        description=desc,
                                        is_int=(lit_kind == "int"),
                                    )
                                )
                            else:
                                params.append(
                                    ScadParam(
                                        name=var_name,
                                        default=lit_val,
                                        param_type="string",
                                        tab=current_tab,
                                        tab_index=current_tab_idx,
                                        description=desc,
                                    )
                                )
                        else:
                            pending_comments.clear()

        code_part = line.split("//", 1)[0]
        brace_depth = max(0, brace_depth + code_part.count("{") - code_part.count("}"))

    pmm_mods = sorted(set(_PMM_MOD_RE.findall(text)))
    has_cli_preview = bool(_CLI_PREV_CALL_RE.search(text)) or ("cli_preview" in hidden_vars)
    has_constraint_warning = "build_constraint_warning" in text or "geometry_valid" in text

    if has_cli_preview and pmm_mods:
        exec_mode = "cli_preview"
    elif pmm_mods:
        exec_mode = "pmm_module"
    else:
        exec_mode = "direct"

    return ScadSchema(
        scad_path=scad_path,
        rel_path=rel,
        family=family,
        is_prototype=is_prototype,
        exec_mode=exec_mode,
        pmm_modules=pmm_mods,
        tabs=tabs,
        params=params,
        hidden_vars=hidden_vars,
        has_cli_preview=has_cli_preview,
        has_constraint_warning=has_constraint_warning,
    )


# ---------------------------------------------------------------------------
# Auto-Discovery Scanner Over `generators/` (100% Read-Only)
# ---------------------------------------------------------------------------

@dataclass
class DiscoveredGenerator:
    generator_id: str
    kind: str  # "openscad" | "python"
    family: str
    path: Path
    rel_path: str
    is_prototype: bool
    exec_mode: str = "direct"
    param_count: int = 0
    numeric_params: int = 0
    enum_params: int = 0
    registered_suite_ids: List[str] = field(default_factory=list)
    scad_schema: Optional[ScadSchema] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "generator_id": self.generator_id,
            "kind": self.kind,
            "family": self.family,
            "path": str(self.path),
            "rel_path": self.rel_path,
            "is_prototype": self.is_prototype,
            "exec_mode": self.exec_mode,
            "param_count": self.param_count,
            "numeric_params": self.numeric_params,
            "enum_params": self.enum_params,
            "registered_suite_ids": list(self.registered_suite_ids),
        }


def discover_generator_suites(
    generators_root: Optional[Path] = None,
    *,
    include_prototypes: bool = False,
    include_python: bool = True,
) -> List[DiscoveredGenerator]:
    """Read-only auto-discovery scan over `generators/` with VelvetCaliper firewalling."""
    ws = find_workspace_root().resolve()
    groot = Path(generators_root).resolve() if generators_root else (ws / "generators")
    if not groot.is_dir():
        return []

    discovered: List[DiscoveredGenerator] = []

    for scad_p in sorted(groot.rglob("*.scad")):
        if "__pycache__" in scad_p.parts or is_velvetcaliper_firewalled(scad_p):
            continue
        schema = parse_scad_customizer(scad_p, workspace_root=ws)
        if schema.is_prototype and not include_prototypes:
            continue
        gid = re.sub(r"[^a-zA-Z0-9]+", "_", f"{schema.family}_{scad_p.stem}").strip("_").upper()
        discovered.append(
            DiscoveredGenerator(
                generator_id=gid,
                kind="openscad",
                family=schema.family,
                path=scad_p,
                rel_path=schema.rel_path,
                is_prototype=schema.is_prototype,
                exec_mode=schema.exec_mode,
                param_count=len(schema.params),
                numeric_params=sum(1 for p in schema.params if p.param_type == "number"),
                enum_params=sum(1 for p in schema.params if p.param_type == "enum"),
                scad_schema=schema,
            )
        )

    if include_python:
        for py_p in sorted(groot.rglob("*.py")):
            if "__pycache__" in py_p.parts or is_velvetcaliper_firewalled(py_p):
                continue
            nm = py_p.name.lower()
            if not (nm.startswith("build_mw") or nm.endswith("_studio.py") or nm == "chainmail_gen.py"):
                continue
            try:
                rel = py_p.relative_to(ws).as_posix()
            except ValueError:
                rel = py_p.name
            parts = Path(rel).parts
            family = parts[1] if len(parts) >= 2 and parts[0] == "generators" else py_p.parent.name
            gid = re.sub(r"[^a-zA-Z0-9]+", "_", f"{family}_{py_p.stem}").strip("_").upper()
            discovered.append(
                DiscoveredGenerator(
                    generator_id=gid,
                    kind="python",
                    family=family,
                    path=py_p,
                    rel_path=rel,
                    is_prototype=False,
                    exec_mode="python_script",
                )
            )

    return discovered


# ---------------------------------------------------------------------------
# PMM Wrapper Shim Helper (Never Touches `generators/`)
# ---------------------------------------------------------------------------

def prepare_scad_target(
    scad_path: Path,
    work_dir: Path,
    *,
    pmm_module: Optional[str] = None,
    schema: Optional[ScadSchema] = None,
) -> Tuple[Path, Dict[str, Any]]:
    """
    Resolve exact `.scad` target for `openscad.com` + automatic `-D` hooks:
      - `direct`      -> compile `scad_path` directly.
      - `cli_preview` -> compile `scad_path` directly with `-D cli_preview=true`.
      - `pmm_module`  -> synthesize deterministic wrapper inside `work_dir/_scad_shims/`
                         doing `include <scad_path>; mw_plate_1();` so `-D` overrides
                         apply seamlessly without ever editing `generators/`.
    """
    scad_path = Path(scad_path).resolve()
    sch = schema or parse_scad_customizer(scad_path)
    if pmm_module or sch.exec_mode == "pmm_module":
        mod = pmm_module or ("mw_plate_1" if "mw_plate_1" in sch.pmm_modules else sch.pmm_modules[0])
        shim_dir = Path(work_dir) / "_scad_shims"
        shim_dir.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha256(f"{scad_path.as_posix()}::{mod}".encode("utf-8")).hexdigest()[:12]
        shim_path = shim_dir / f"{scad_path.stem}_{mod}_{h}.scad"
        content = f"include <{scad_path.as_posix()}>\n{mod}();\n"
        if not shim_path.is_file() or shim_path.read_text(encoding="utf-8") != content:
            shim_path.write_text(content, encoding="utf-8")
        return shim_path, {}
    if sch.exec_mode == "cli_preview":
        return scad_path, {"cli_preview": True}
    return scad_path, {}


# ---------------------------------------------------------------------------
# Suite Recipe Metadata & Registry
# ---------------------------------------------------------------------------

@dataclass
class SuiteRecipeEntry:
    suite_id: str
    family: str
    title: str
    source_kind: str  # "openscad" | "callable"
    source_paths: List[Path]
    brand: str  # "grimdad" | "cosplaydad"
    builder_fn: Callable[[], SuiteSpec]
    allow_pip: bool = False
    pmm_module: Optional[str] = None
    makerworld_exclusive: bool = False  # Studio standing rule: ALWAYS OFF!
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "suite_id": self.suite_id,
            "family": self.family,
            "title": self.title,
            "source_kind": self.source_kind,
            "source_paths": [str(p) for p in self.source_paths],
            "brand": self.brand,
            "allow_pip": self.allow_pip,
            "pmm_module": self.pmm_module,
            "makerworld_exclusive": self.makerworld_exclusive,
            "description": self.description,
        }


class SuiteRegistry:
    """Central registry mapping studio generator suites to `SuiteSpec` builders."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self.workspace_root = Path(workspace_root).resolve() if workspace_root else find_workspace_root().resolve()
        self.generators_root = self.workspace_root / "generators"
        self._entries: Dict[str, SuiteRecipeEntry] = {}

    def register(self, entry: SuiteRecipeEntry) -> None:
        if is_velvetcaliper_firewalled(entry.suite_id) or any(
            is_velvetcaliper_firewalled(p) for p in entry.source_paths
        ):
            raise ValueError(f"VelvetCaliper firewall violation: refused to register {entry.suite_id!r}")
        if entry.makerworld_exclusive:
            raise ValueError("Studio guardrail violation: MakerWorld Exclusive MUST always be OFF.")
        self._entries[entry.suite_id.upper()] = entry

    def get(self, suite_id: str) -> SuiteRecipeEntry:
        key = suite_id.strip().upper()
        if key not in self._entries:
            raise KeyError(f"Unknown suite_id={suite_id!r}. Available: {sorted(self._entries)}")
        return self._entries[key]

    def list_entries(self) -> List[SuiteRecipeEntry]:
        return [self._entries[k] for k in sorted(self._entries)]

    def build_spec(self, suite_id: str) -> SuiteSpec:
        return self.get(suite_id).builder_fn()

    def discover_with_coverage(self, *, include_prototypes: bool = False) -> Dict[str, Any]:
        discovered = discover_generator_suites(
            self.generators_root,
            include_prototypes=include_prototypes,
            include_python=True,
        )
        path_to_suites: Dict[Path, List[str]] = {}
        for ent in self._entries.values():
            for sp in ent.source_paths:
                path_to_suites.setdefault(sp.resolve(), []).append(ent.suite_id)

        for item in discovered:
            item.registered_suite_ids = sorted(path_to_suites.get(item.path.resolve(), []))

        scad_items = [d for d in discovered if d.kind == "openscad"]
        py_items = [d for d in discovered if d.kind == "python"]
        scad_families = sorted({d.family for d in scad_items})
        covered_families = sorted({e.family for e in self._entries.values()})
        scad_families_covered = [f for f in scad_families if f in covered_families]
        scad_files_mapped = [d for d in scad_items if d.registered_suite_ids]

        return {
            "generators_root": str(self.generators_root),
            "total_discovered": len(discovered),
            "scad_discovered_count": len(scad_items),
            "python_discovered_count": len(py_items),
            "registered_recipe_count": len(self._entries),
            "scad_families": scad_families,
            "scad_families_covered": scad_families_covered,
            "scad_family_coverage_ratio": round(
                len(scad_families_covered) / max(1, len(scad_families)), 4
            ),
            "scad_file_coverage_ratio": round(
                len(scad_files_mapped) / max(1, len(scad_items)), 4
            ),
            "discovered": [d.to_dict() for d in discovered],
            "recipes": [e.to_dict() for e in self.list_entries()],
        }


# ---------------------------------------------------------------------------
# All 16 Production Studio Suite Builders (100% of `generators/` SCAD Files!)
# ---------------------------------------------------------------------------

def _make_tabletop_round_bases_local(groot: Path) -> SuiteSpec:
    scad = groot / "tabletop_scad_suite" / "01_universal_miniature_bases.scad"
    diameters = [("25", "25mm"), ("32", "32mm"), ("40", "40mm"), ("50", "50mm")]
    plates = [
        PlateSpec(
            plate_id=f"Base_Round_{lbl}",
            sku_label=f"{lbl} Round Bases",
            short_spec=f"Dia {lbl} x 3.8mm H (PEI Top)",
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=f"Base_Round_{lbl}",
                    display_name=f"{lbl} Beveled Round Base",
                    source="openscad",
                    scad_path=scad,
                    scad_params={
                        "cli_preview": True,
                        "quantity": 1,
                        "base_shape": "round",
                        "round_preset": preset_str,
                        "rim_style": "beveled",
                        "hollow_underside": True,
                        "print_orientation": "auto_pei",
                        "curve_resolution": 72,
                    },
                    shape_hint="circle",
                    nominal_diameter_mm=float(preset_str),
                )
            ],
        )
        for preset_str, lbl in diameters
    ]
    return SuiteSpec(
        suite_id="TABLETOP_ROUND_BASES_LOCAL",
        title="GrimDad Round Bases (Local SCAD)",
        subtitle="25 / 32 / 40 / 50mm Beveled Hollow Bases • Zero Supports",
        brand="grimdad",
        filament_color="#2F353B",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_tabletop_movement_trays_local(groot: Path) -> SuiteSpec:
    scad = groot / "tabletop_scad_suite" / "02_parametric_movement_trays.scad"
    configs = [
        ("Tray_25mm_5x2", "25mm 10-Model Squad Trays", "r25", 2, 5),
        ("Tray_32mm_3x2", "32mm 6-Model Skirmish Trays", "r32", 2, 3),
        ("Tray_40mm_3x1", "40mm 3-Model Elite Trays", "r40", 1, 3),
    ]
    plates = [
        PlateSpec(
            plate_id=pid,
            sku_label=lbl,
            short_spec=f"{rows}x{cols} {preset_key[1:]}mm Staggered Tray",
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=pid,
                    display_name=lbl,
                    source="openscad",
                    scad_path=scad,
                    scad_params={
                        "cli_preview": True,
                        "tray_quantity": 1,
                        "include_matching_bases": False,
                        "slot_shape": "round",
                        "size_preset": preset_key,
                        "layout_mode": "staggered",
                        "tray_rows": rows,
                        "tray_cols": cols,
                        "curve_resolution": 64,
                    },
                    shape_hint="polygon",
                )
            ],
        )
        for pid, lbl, preset_key, rows, cols in configs
    ]
    return SuiteSpec(
        suite_id="TABLETOP_MOVEMENT_TRAYS_LOCAL",
        title="GrimDad Squad Movement Trays",
        subtitle="25mm / 32mm / 40mm Staggered Skirmish Trays • Fits P2S & A1 Mini",
        brand="grimdad",
        filament_color="#2F353B",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_tabletop_converters_local(groot: Path) -> SuiteSpec:
    scad = groot / "tabletop_scad_suite" / "03_base_size_converters.scad"
    conversions = [
        ("u_25_285", "25to28p5", "25 to 28.5mm", 28.5),
        ("u_25_32", "25to32", "25 to 32mm", 32.0),
        ("u_32_40", "32to40", "32 to 40mm", 40.0),
        ("u_40_50", "40to50", "40 to 50mm", 50.0),
    ]
    plates = [
        PlateSpec(
            plate_id=f"Converter_{slug}",
            sku_label=f"{lbl} Adapter Rings",
            short_spec=f"Flush Open Ring ({lbl})",
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=f"Converter_{slug}",
                    display_name=f"{lbl} Base Converter Ring",
                    source="openscad",
                    scad_path=scad,
                    scad_params={
                        "cli_preview": True,
                        "quantity": 1,
                        "conversion_mode": "round_to_round",
                        "upgrade_preset": preset_key,
                        "converter_style": "open_ring",
                        "fit_tolerance": 0.25,
                        "curve_resolution": 72,
                    },
                    shape_hint="circle",
                    nominal_diameter_mm=outer_d,
                )
            ],
        )
        for preset_key, slug, lbl, outer_d in conversions
    ]
    return SuiteSpec(
        suite_id="TABLETOP_CONVERTERS_LOCAL",
        title="GrimDad Base Converters (Local SCAD)",
        subtitle="4 Army Upgrade Rings (25->28.5, 25->32, 32->40, 40->50mm) • Zero Supports",
        brand="grimdad",
        filament_color="#3B4252",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_tabletop_display_plinths(groot: Path) -> SuiteSpec:
    scad = groot / "tabletop_scad_suite" / "04_display_plinths_and_flight_stands.scad"
    variants = [
        ("Plinth_Octagon_45mm", "Octagon Stepped Plinths", "45mm Top x 50mm H Hollow Plinth", {"plinth_shape": "octagon", "plinth_profile": "stepped"}),
        ("Plinth_Round_45mm", "Round Tapered Plinths", "45mm Top x 50mm H Hollow Plinth", {"plinth_shape": "round", "plinth_profile": "tapered"}),
        ("Plinth_Square_45mm", "Square Cove Plinths", "45mm Top x 50mm H Hollow Plinth", {"plinth_shape": "square", "plinth_profile": "cove"}),
    ]
    plates = [
        PlateSpec(
            plate_id=pid,
            sku_label=sku,
            short_spec=spec,
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=pid,
                    display_name=sku,
                    source="openscad",
                    scad_path=scad,
                    scad_params={
                        "cli_preview": True,
                        "mode": "plinth",
                        "enable_nameplate": False,
                        "plinth_top_width": 45.0,
                        "plinth_height": 50.0,
                        "hollow_plinth_core": True,
                        "curve_resolution": 72,
                        **extra,
                    },
                    shape_hint="circle" if extra["plinth_shape"] == "round" else "polygon",
                )
            ],
        )
        for pid, sku, spec, extra in variants
    ]
    return SuiteSpec(
        suite_id="TABLETOP_DISPLAY_PLINTHS",
        title="GrimDad Miniature Display Plinths",
        subtitle="Octagon, Round & Square Vaulted-Core Painter Plinths • Zero Supports",
        brand="grimdad",
        filament_color="#232830",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_mini_book_studio_suite(groot: Path) -> SuiteSpec:
    scad = groot / "mini_book_studio" / "cosplaydad_mini_book_studio.scad"
    variants = [
        ("MiniBook_Keychain", "Mini Book Keychains", "20x32mm Hardcover + Top Lug", "keychain_book", "rect"),
        ("MiniBook_Plain", "Plain Shelf Mini Books", "20x32mm No-Loop TBR Books", "plain_book", "rect"),
        ("MiniBook_StickerWrap", "Sticker-Wrap Mini Books", "1.0x0.65in Dust-Jacket Books", "sticker_plain_book", "rect"),
    ]
    plates = [
        PlateSpec(
            plate_id=pid,
            sku_label=sku,
            short_spec=spec,
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=pid,
                    display_name=sku,
                    source="openscad",
                    scad_path=scad,
                    scad_params={"part_mode": mode, "batch_rows": 1, "batch_cols": 1},
                    shape_hint=shape,
                )
            ],
        )
        for pid, sku, spec, mode, shape in variants
    ]
    return SuiteSpec(
        suite_id="MINI_BOOK_STUDIO",
        title="Mini Book Keychain & Shelf Studio",
        subtitle="Hardcover Keychains, Plain Shelf Books & Sticker-Wrap Editions • Zero Supports",
        brand="cosplaydad",
        filament_color="#4A2C40",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_focal_bead_studio_suite(groot: Path) -> SuiteSpec:
    scad = groot / "mini_book_studio" / "cosplaydad_focal_and_spacer_bead_studio.scad"
    beads = [
        ("Bead_CozyHouse", "Cozy Cottage Beads", "24mm Focal Bead (3.5mm Rod Bore)", "house_chimney", "polygon"),
        ("Bead_StarRecessed", "5-Point Star Beads", "24mm Recessed Star Focal Bead", "star_recessed", "polygon"),
        ("Bead_PawPrint", "Paw Print Focal Beads", "24mm Raised-Bean Focal Bead", "paw_print", "polygon"),
        ("Bead_FlutedSpacer", "Fluted Melon Spacers", "14.5mm Round Fluted Spacer Bead", "spacer_fluted", "circle"),
    ]
    plates = [
        PlateSpec(
            plate_id=pid,
            sku_label=sku,
            short_spec=spec,
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=pid,
                    display_name=sku,
                    source="openscad",
                    scad_path=scad,
                    scad_params={"bead_type": btype, "batch_rows": 1, "batch_cols": 1},
                    shape_hint=sh,
                )
            ],
        )
        for pid, sku, spec, btype, sh in beads
    ]
    return SuiteSpec(
        suite_id="FOCAL_BEAD_STUDIO",
        title="Focal & Spacer Bead Studio",
        subtitle="Cozy Cottage, Star, Paw Print & Fluted Spacer Beads • Self-Supporting Bores",
        brand="cosplaydad",
        filament_color="#D97B93",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_mini_book_spray_rack_suite(groot: Path) -> SuiteSpec:
    scad = groot / "mini_book_studio" / "cosplaydad_mini_book_spray_rack.scad"
    plates = [
        PlateSpec(
            plate_id="SprayRack_12Book_Compact",
            sku_label="12-Book Edge Spray Rack",
            short_spec="2x6 Compliant Spine Clips (Fits A1M & P2S)",
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id="SprayRack_12Book_Compact",
                    display_name="12-Book Compliant Spray Rack",
                    source="openscad",
                    scad_path=scad,
                    scad_params={"rack_cols": 2, "rack_rows": 6},
                    shape_hint="rect",
                )
            ],
        )
    ]
    return SuiteSpec(
        suite_id="MINI_BOOK_SPRAY_RACK",
        title="Mini Book Edge Spray-Painting Rack",
        subtitle="Compliant Leaf-Spring Spine Clips • All 3 Page Edges Exposed • Zero Supports",
        brand="cosplaydad",
        filament_color="#39404A",
        plates=plates,
        default_wall_loops=3,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_christmas_tree_studio_suite(groot: Path) -> SuiteSpec:
    scad = groot / "christmas_trees" / "cosplaydad_christmas_tree_studio.scad"
    designs = [
        ("Tree_Victorian", "Victorian Filigree Trees", "68mm Scrollwork Stocking Stuffer", "victorian_filigree"),
        ("Tree_Nordic", "Nordic Lattice Trees", "68mm Diamond Lattice Ornament", "nordic_lattice"),
        ("Tree_Starlight", "Starlight Cutout Trees", "68mm Scalloped Star Ornament", "starlight_cutout"),
        ("Tree_Herringbone", "Pine Herringbone Trees", "68mm Chevron Rib Ornament", "pine_herringbone"),
    ]
    plates = [
        PlateSpec(
            plate_id=pid,
            sku_label=sku,
            short_spec=spec,
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=pid,
                    display_name=sku,
                    source="openscad",
                    scad_path=scad,
                    scad_params={
                        "cli_preview": True,
                        "preset_mode": "blank_pack",
                        "blank_pack_quantity": 1,
                        "size_preset": "charm_68",
                        "tree_design": dkey,
                        "color_mode": "one_color",
                    },
                    shape_hint="polygon",
                )
            ],
        )
        for pid, sku, spec, dkey in designs
    ]
    return SuiteSpec(
        suite_id="CHRISTMAS_TREE_STUDIO",
        title="Heirloom Christmas Tree Ornaments",
        subtitle="4 Heirloom Blank Tree Designs (Victorian, Nordic, Starlight, Herringbone)",
        brand="cosplaydad",
        filament_color="#1D6F42",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_snowflake_studio_suite(groot: Path) -> SuiteSpec:
    scad = groot / "snowflakes" / "cosplaydad_snowflake_studio.scad"
    styles = [
        ("Flake_Heirloom", "Mixed Heirloom Snowflakes", "64mm Stocking Stuffer Filigree", "mixed_heirloom", 2026),
        ("Flake_Victorian", "Victorian Scroll Snowflakes", "64mm Heart-Lyre Filigree", "victorian_scroll", 2027),
        ("Flake_Nordic", "Nordic Crystal Snowflakes", "64mm Pine-Dendrite Crystal", "nordic_crystal", 2028),
    ]
    plates = [
        PlateSpec(
            plate_id=pid,
            sku_label=sku,
            short_spec=spec,
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=pid,
                    display_name=sku,
                    source="openscad",
                    scad_path=scad,
                    scad_params={
                        "cli_preview": True,
                        "preset_mode": "blank_pack",
                        "blank_pack_quantity": 1,
                        "size_preset": "charm_64",
                        "style_family": fam,
                        "random_seed": seed,
                        "color_mode": "one_color",
                    },
                    shape_hint="polygon",
                )
            ],
        )
        for pid, sku, spec, fam, seed in styles
    ]
    return SuiteSpec(
        suite_id="SNOWFLAKE_STUDIO",
        title="Heirloom Filigree Snowflake Studio",
        subtitle="Mixed Heirloom, Victorian Scroll & Nordic Crystal Snowflakes • Zero Supports",
        brand="cosplaydad",
        filament_color="#E8F1FA",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_ornament_bauble_studio_suite(groot: Path) -> SuiteSpec:
    scad = groot / "ornaments" / "cosplaydad_ornament_studio.scad"
    weaves = [
        ("Bauble_ClassicDiamond", "Classic Diamond Baubles", "56mm Spherical Helical Lattice", "classic_photo_diamond"),
        ("Bauble_BoldDiamond", "Bold Architectural Baubles", "56mm 14-Pair Fast-Print Sphere", "bold_open_diamond"),
    ]
    plates = [
        PlateSpec(
            plate_id=pid,
            sku_label=sku,
            short_spec=spec,
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=pid,
                    display_name=sku,
                    source="openscad",
                    scad_path=scad,
                    scad_params={
                        "cli_preview": True,
                        "preset_mode": "blank_pack",
                        "blank_pack_quantity": 1,
                        "size_preset": "mini_56",
                        "lattice_style": wkey,
                        "color_mode": "one_color",
                    },
                    shape_hint="circle",
                    nominal_diameter_mm=56.0,
                )
            ],
        )
        for pid, sku, spec, wkey in weaves
    ]
    return SuiteSpec(
        suite_id="ORNAMENT_BAUBLE_STUDIO",
        title="Helical Lattice Spherical Baubles",
        subtitle="56mm Support-Free Woven Spherical Tree Ornaments • Closed South Cap",
        brand="cosplaydad",
        filament_color="#C4161C",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_chainmail_joiners_and_clips_suite(groot: Path) -> SuiteSpec:
    maille_scad = groot / "chainmail" / "cosplaydad_euro4in1_maille.scad"
    dart_scad = groot / "chainmail" / "cupped_dart_clip.scad"
    sternum_scad = groot / "chainmail" / "fancy_sternum_clasp.scad"
    plates = [
        PlateSpec(
            plate_id="Maille_Split_Joiners",
            sku_label="Octagonal Split Joiner Pins",
            short_spec="14.8mm Snap-Fit Maille Joiners",
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id="Maille_Split_Joiner",
                    display_name="Octagonal Maille Split Joiner Pin",
                    source="openscad",
                    scad_path=maille_scad,
                    scad_params={"output_mode": "joiner_pins", "joiner_count": 1, "ring_sides": 8},
                    shape_hint="circle",
                    nominal_diameter_mm=14.8,
                )
            ],
        ),
        PlateSpec(
            plate_id="Maille_Dart_Clips",
            sku_label="Gothic Bust-Dart Clips",
            short_spec="20.2x16.1mm Flat Snap-Lock Clips",
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id="Maille_Dart_Clip",
                    display_name="Gothic Snap-Lock Dart Clip",
                    source="openscad",
                    scad_path=dart_scad,
                    scad_params={},
                    shape_hint="polygon",
                )
            ],
        ),
        PlateSpec(
            plate_id="Maille_Sternum_Clasps",
            sku_label="Gothic Sternum Clasps",
            short_spec="Cartouche Front-Closure Clasps",
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id="Maille_Sternum_Clasp",
                    display_name="Gothic Cartouche Sternum Clasp",
                    source="openscad",
                    scad_path=sternum_scad,
                    scad_params={"custom_text": "", "frame_style": "cartouche"},
                    shape_hint="polygon",
                )
            ],
        ),
    ]
    return SuiteSpec(
        suite_id="CHAINMAIL_JOINERS_AND_CLIPS",
        title="Chainmail Joiners & Clasp Hardware",
        subtitle="Split Joiner Pins, Gothic Dart Clips & Cartouche Clasps • Zero Supports",
        brand="cosplaydad",
        filament_color="#23262F",
        plates=plates,
        default_wall_loops=3,
        default_infill_pct=20,
        default_infill_pattern="gyroid",
    )


def _make_chainmail_front_clasps_suite(groot: Path) -> SuiteSpec:
    bra_scad = groot / "chainmail" / "front_closure_bra_clasp.scad"
    push_scad = groot / "chainmail" / "front_pushbutton_clasp.scad"
    plates = [
        PlateSpec(
            plate_id="BraClasp_Pairs",
            sku_label="Anti-Pinch Front Bra Clasps",
            short_spec="2-Piece Male + Female Gothic Cartouche Pairs",
            is_paired_set=True,
            unit_noun="pairs",
            parts=[
                PartSpec(
                    part_id="BraClasp_Female",
                    display_name="Front Bra Clasp Female Housing",
                    source="openscad",
                    scad_path=bra_scad,
                    scad_params={"part": "female", "custom_text": ""},
                    shape_hint="polygon",
                ),
                PartSpec(
                    part_id="BraClasp_Male",
                    display_name="Front Bra Clasp Male Pinch-Plug",
                    source="openscad",
                    scad_path=bra_scad,
                    scad_params={"part": "male", "custom_text": ""},
                    shape_hint="polygon",
                ),
            ],
        ),
        PlateSpec(
            plate_id="PushButtonClasp_Pairs",
            sku_label="Push-Button Crest Clasps",
            short_spec="2-Piece Compliant Spring-Loaded Clasp Pairs",
            is_paired_set=True,
            unit_noun="pairs",
            parts=[
                PartSpec(
                    part_id="PushClasp_Female",
                    display_name="Push-Button Clasp Female Housing",
                    source="openscad",
                    scad_path=push_scad,
                    scad_params={"part": "female", "custom_text": ""},
                    shape_hint="polygon",
                ),
                PartSpec(
                    part_id="PushClasp_Male",
                    display_name="Push-Button Clasp Spring Tongue",
                    source="openscad",
                    scad_path=push_scad,
                    scad_params={"part": "male", "custom_text": ""},
                    shape_hint="polygon",
                ),
            ],
        ),
    ]
    return SuiteSpec(
        suite_id="CHAINMAIL_FRONT_CLASPS",
        title="2-Piece Front-Closure Maille Clasps",
        subtitle="Matched Anti-Pinch Bra Clasps & Push-Button Spring Clasps • Zero Hardware",
        brand="cosplaydad",
        filament_color="#1E1F26",
        plates=plates,
        default_wall_loops=3,
        default_infill_pct=20,
        default_infill_pattern="gyroid",
    )


def _make_chainmail_swatches_pip_suite(groot: Path) -> SuiteSpec:
    scad = groot / "chainmail" / "cosplaydad_euro4in1_maille.scad"
    swatches = [
        ("Maille_Swatch_Oct8", "8-Sided Octagonal Swatches", "3x3 Calibration Swatch + Peel Base", 8, 14.8),
        ("Maille_Swatch_Hex6", "6-Sided Hexagonal Swatches", "3x3 Elven Honeycomb Swatch + Peel Base", 6, 20.5),
        ("Maille_Swatch_Sq4", "4-Sided Square Swatches", "3x3 Block-Frame Swatch + Peel Base", 4, 15.0),
    ]
    plates = [
        PlateSpec(
            plate_id=pid,
            sku_label=sku,
            short_spec=spec,
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=pid,
                    display_name=sku,
                    source="openscad",
                    scad_path=scad,
                    scad_params={
                        "output_mode": "swatch_3x3",
                        "ring_sides": sides,
                        "outer_diameter": od,
                        "include_base_plate": True,
                    },
                    shape_hint="rect",
                )
            ],
        )
        for pid, sku, spec, sides, od in swatches
    ]
    return SuiteSpec(
        suite_id="CHAINMAIL_SWATCHES_PIP",
        title="Euro 4-in-1 Chainmail Swatches (PIP)",
        subtitle="Octagonal, Hexagonal & Square 3x3 Tack-Dot Print-in-Place Calibration Swatches",
        brand="cosplaydad",
        filament_color="#3D4450",
        plates=plates,
        default_wall_loops=3,
        default_infill_pct=20,
        default_infill_pattern="gyroid",
    )


def _make_hype_chain_links_suite(groot: Path) -> SuiteSpec:
    scad = groot / "hype_chains" / "HypeChain_All_Styles_Customizer.scad"
    words = [
        ("HypeLink_CHAMP", "CHAMP Hype Links", "v4 Octagon Chamfered Chain Links", "CHAMP"),
        ("HypeLink_MVP", "MVP Hype Links", "v4 Octagon Chamfered Chain Links", "MVP"),
        ("HypeLink_GOAT", "GOAT Hype Links", "v4 Octagon Chamfered Chain Links", "GOAT"),
    ]
    plates = [
        PlateSpec(
            plate_id=pid,
            sku_label=sku,
            short_spec=spec,
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=pid,
                    display_name=sku,
                    source="openscad",
                    scad_path=scad,
                    scad_params={
                        "Generate_Mode": "Single Chain Link",
                        "Link_Style": "v4",
                        "Ring_Color_Mode": "Classic Solid Ring",
                        "Link_1_Text": word,
                    },
                    shape_hint="rect",
                )
            ],
        )
        for pid, sku, spec, word in words
    ]
    return SuiteSpec(
        suite_id="HYPE_CHAIN_LINKS",
        title="Hype Chain Varsity Links (PMM Bridge)",
        subtitle="CHAMP, MVP & GOAT Flush-Chamfered v4 Links via Auto PMM Shim • Zero Supports",
        brand="cosplaydad",
        filament_color="#1B7F3A",
        plates=plates,
        default_wall_loops=3,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


def _make_wall_plug_pather_suite(groot: Path) -> SuiteSpec:
    scad = groot / "wall_projection_plug_pather" / "Universal_Plug_Pather_Customizer.scad"
    themes = [
        ("Plug_DragonWing", "Dragon Bat-Wing Cassettes", "Scalloped Dragon Wing Wall Projection", "dragon_wing", ""),
        ("Plug_AngelStars", "Angel Wings & Stars Cassettes", "Nursery Angel Wings Wall Projection", "angel_stars", "STAR"),
        ("Plug_MoonClouds", "Moon & Clouds Cassettes", "Crescent Moon Nursery Projection", "moon_clouds", "LUNA"),
    ]
    plates = [
        PlateSpec(
            plate_id=pid,
            sku_label=sku,
            short_spec=spec,
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id=pid,
                    display_name=sku,
                    source="openscad",
                    scad_path=scad,
                    scad_params={
                        "art_theme": theme,
                        "custom_name": cname,
                        "print_orientation": "flat_fast_11min",
                    },
                    shape_hint="rect",
                )
            ],
        )
        for pid, sku, spec, theme, cname in themes
    ]
    return SuiteSpec(
        suite_id="WALL_PLUG_PATHER",
        title="Universal Wall-Projection Plug Pather",
        subtitle="Dragon Wing, Angel Stars & Moon Optical Cassettes • 9mm Flat Print • Zero Supports",
        brand="cosplaydad",
        filament_color="#1E242E",
        plates=plates,
        default_wall_loops=3,
        default_infill_pct=20,
        default_infill_pattern="gyroid",
    )


def _make_cosplay_armor_buckles_suite(groot: Path) -> SuiteSpec:
    scad = groot / "cosplay_buckles" / "cosplay_armor_buckles_customizer.scad"
    plates = [
        PlateSpec(
            plate_id="QR_25mm_Pair",
            sku_label="1 in Quick-Release Buckles",
            short_spec="25.4mm Clean Tactical Compliant Buckles",
            unit_noun="pairs",
            is_paired_set=True,
            parts=[
                PartSpec(
                    part_id="QR_25mm_Male",
                    display_name="1 in Quick-Release Male Plug",
                    source="openscad",
                    scad_path=scad,
                    scad_params={"buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "25.4"},
                    shape_hint="polygon",
                ),
                PartSpec(
                    part_id="QR_25mm_Female",
                    display_name="1 in Quick-Release Female Socket",
                    source="openscad",
                    scad_path=scad,
                    scad_params={"buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "25.4"},
                    shape_hint="polygon",
                ),
            ],
        ),
        PlateSpec(
            plate_id="TG_25mm",
            sku_label="1 in Tri-Glide Sliders",
            short_spec="25.4mm Zero-Support Strap Adjusters",
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id="TG_25mm",
                    display_name="1 in Tri-Glide Adjuster",
                    source="openscad",
                    scad_path=scad,
                    scad_params={"buckle_style": "triglide", "webbing_width_preset": "25.4"},
                    shape_hint="rect",
                ),
            ],
        ),
        PlateSpec(
            plate_id="WS_19mm",
            sku_label="3-4 in Wig-Safe Clasps",
            short_spec="19mm Hidden Hair-Clip Anchors",
            unit_noun="pcs",
            parts=[
                PartSpec(
                    part_id="WS_19mm",
                    display_name="3-4 in Wig-Safe Clasp",
                    source="openscad",
                    scad_path=scad,
                    scad_params={"buckle_style": "wig_safe_clasp", "webbing_width_preset": "19"},
                    shape_hint="polygon",
                ),
            ],
        ),
    ]
    return SuiteSpec(
        suite_id="COSPLAY_ARMOR_BUCKLES",
        title="Parametric Cosplay Armor Strap Buckles",
        subtitle="5 Styles (QR, Slide-Lock, Tri-Glide, Anchor Loop, Wig-Safe) • 12-60mm • Zero Supports",
        brand="cosplaydad",
        filament_color="#262A34",
        plates=plates,
        default_wall_loops=3,
        default_infill_pct=20,
        default_infill_pattern="gyroid",
    )


def get_default_registry(workspace_root: Optional[Path] = None) -> SuiteRegistry:
    """Create and populate the complete studio `SuiteRegistry` covering 100% of `generators/`."""
    reg = SuiteRegistry(workspace_root=workspace_root)
    g = reg.generators_root

    entries = [
        SuiteRecipeEntry(
            suite_id="TABLETOP_ROUND_BASES_LOCAL",
            family="tabletop_scad_suite",
            title="GrimDad Round Bases (Local SCAD)",
            source_kind="openscad",
            source_paths=[g / "tabletop_scad_suite" / "01_universal_miniature_bases.scad"],
            brand="grimdad",
            builder_fn=functools.partial(_make_tabletop_round_bases_local, g),
            description="4 standard wargaming round base sizes (25/32/40/50mm) from local tabletop_scad_suite.",
        ),
        SuiteRecipeEntry(
            suite_id="TABLETOP_MOVEMENT_TRAYS_LOCAL",
            family="tabletop_scad_suite",
            title="GrimDad Squad Movement Trays",
            source_kind="openscad",
            source_paths=[g / "tabletop_scad_suite" / "02_parametric_movement_trays.scad"],
            brand="grimdad",
            builder_fn=functools.partial(_make_tabletop_movement_trays_local, g),
            description="25mm, 32mm & 40mm staggered skirmish movement trays fitting both P2S and A1 Mini.",
        ),
        SuiteRecipeEntry(
            suite_id="TABLETOP_CONVERTERS_LOCAL",
            family="tabletop_scad_suite",
            title="GrimDad Base Converters (Local SCAD)",
            source_kind="openscad",
            source_paths=[g / "tabletop_scad_suite" / "03_base_size_converters.scad"],
            brand="grimdad",
            builder_fn=functools.partial(_make_tabletop_converters_local, g),
            description="4 round-to-round adapter rings (25->28.5, 25->32, 32->40, 40->50mm).",
        ),
        SuiteRecipeEntry(
            suite_id="TABLETOP_DISPLAY_PLINTHS",
            family="tabletop_scad_suite",
            title="GrimDad Miniature Display Plinths",
            source_kind="openscad",
            source_paths=[g / "tabletop_scad_suite" / "04_display_plinths_and_flight_stands.scad"],
            brand="grimdad",
            builder_fn=functools.partial(_make_tabletop_display_plinths, g),
            description="Octagon, Round & Square vaulted-core miniature display plinths.",
        ),
        SuiteRecipeEntry(
            suite_id="MINI_BOOK_STUDIO",
            family="mini_book_studio",
            title="Mini Book Keychain & Shelf Studio",
            source_kind="openscad",
            source_paths=[g / "mini_book_studio" / "cosplaydad_mini_book_studio.scad"],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_mini_book_studio_suite, g),
            description="Keychain, Plain Shelf, and Sticker-Wrap Mini Books ready plates.",
        ),
        SuiteRecipeEntry(
            suite_id="FOCAL_BEAD_STUDIO",
            family="mini_book_studio",
            title="Focal & Spacer Bead Studio",
            source_kind="openscad",
            source_paths=[g / "mini_book_studio" / "cosplaydad_focal_and_spacer_bead_studio.scad"],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_focal_bead_studio_suite, g),
            description="Cozy Cottage, Star, Paw Print & Fluted Melon beads with self-supporting rod bores.",
        ),
        SuiteRecipeEntry(
            suite_id="MINI_BOOK_SPRAY_RACK",
            family="mini_book_studio",
            title="Mini Book Edge Spray-Painting Rack",
            source_kind="openscad",
            source_paths=[g / "mini_book_studio" / "cosplaydad_mini_book_spray_rack.scad"],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_mini_book_spray_rack_suite, g),
            description="12-book compliant spine-clip edge spray rack fitting both A1 Mini & P2S.",
        ),
        SuiteRecipeEntry(
            suite_id="CHRISTMAS_TREE_STUDIO",
            family="christmas_trees",
            title="Heirloom Christmas Tree Ornaments",
            source_kind="openscad",
            source_paths=[g / "christmas_trees" / "cosplaydad_christmas_tree_studio.scad"],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_christmas_tree_studio_suite, g),
            description="4 heirloom blank Christmas tree ornament designs packed for P2S & A1 Mini.",
        ),
        SuiteRecipeEntry(
            suite_id="SNOWFLAKE_STUDIO",
            family="snowflakes",
            title="Heirloom Filigree Snowflake Studio",
            source_kind="openscad",
            source_paths=[g / "snowflakes" / "cosplaydad_snowflake_studio.scad"],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_snowflake_studio_suite, g),
            description="Mixed Heirloom, Victorian Scroll & Nordic Crystal filigree snowflakes.",
        ),
        SuiteRecipeEntry(
            suite_id="ORNAMENT_BAUBLE_STUDIO",
            family="ornaments",
            title="Helical Lattice Spherical Baubles",
            source_kind="openscad",
            source_paths=[g / "ornaments" / "cosplaydad_ornament_studio.scad"],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_ornament_bauble_studio_suite, g),
            description="56mm support-free spherical helical lattice baubles with closed bottom caps.",
        ),
        SuiteRecipeEntry(
            suite_id="CHAINMAIL_JOINERS_AND_CLIPS",
            family="chainmail",
            title="Chainmail Joiners & Clasp Hardware",
            source_kind="openscad",
            source_paths=[
                g / "chainmail" / "cosplaydad_euro4in1_maille.scad",
                g / "chainmail" / "cupped_dart_clip.scad",
                g / "chainmail" / "fancy_sternum_clasp.scad",
            ],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_chainmail_joiners_and_clips_suite, g),
            description="Octagonal split joiner pins, Gothic dart clips & sternum clasps.",
        ),
        SuiteRecipeEntry(
            suite_id="CHAINMAIL_FRONT_CLASPS",
            family="chainmail",
            title="2-Piece Front-Closure Maille Clasps",
            source_kind="openscad",
            source_paths=[
                g / "chainmail" / "front_closure_bra_clasp.scad",
                g / "chainmail" / "front_pushbutton_clasp.scad",
            ],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_chainmail_front_clasps_suite, g),
            description="Paired male+female anti-pinch bra clasps & spring-loaded push-button clasps.",
        ),
        SuiteRecipeEntry(
            suite_id="CHAINMAIL_SWATCHES_PIP",
            family="chainmail",
            title="Euro 4-in-1 Chainmail Swatches (PIP)",
            source_kind="openscad",
            source_paths=[g / "chainmail" / "cosplaydad_euro4in1_maille.scad"],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_chainmail_swatches_pip_suite, g),
            allow_pip=True,
            description="3x3 Print-in-Place calibration swatches (Octagonal/Hex/Square) with peel-away tack-dot base.",
        ),
        SuiteRecipeEntry(
            suite_id="HYPE_CHAIN_LINKS",
            family="hype_chains",
            title="Hype Chain Varsity Links (PMM Bridge)",
            source_kind="openscad",
            source_paths=[g / "hype_chains" / "HypeChain_All_Styles_Customizer.scad"],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_hype_chain_links_suite, g),
            pmm_module="mw_plate_1",
            description="CHAMP, MVP & GOAT flush-chamfered v4 Hype Chain links via automatic PMM wrapper shim.",
        ),
        SuiteRecipeEntry(
            suite_id="WALL_PLUG_PATHER",
            family="wall_projection_plug_pather",
            title="Universal Wall-Projection Plug Pather",
            source_kind="openscad",
            source_paths=[g / "wall_projection_plug_pather" / "Universal_Plug_Pather_Customizer.scad"],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_wall_plug_pather_suite, g),
            description="Dragon Wing, Angel Stars & Moon optical projection cassettes (flat Z=0 9mm print).",
        ),
        SuiteRecipeEntry(
            suite_id="COSPLAY_ARMOR_BUCKLES",
            family="cosplay_buckles",
            title="Parametric Cosplay Armor Strap Buckles",
            source_kind="openscad",
            source_paths=[g / "cosplay_buckles" / "cosplay_armor_buckles_customizer.scad"],
            brand="cosplaydad",
            builder_fn=functools.partial(_make_cosplay_armor_buckles_suite, g),
            description="5-style zero-hardware parametric cosplay strap buckles, slide-locks, tri-glides, anchors & wig-safe clasps.",
        ),
        SuiteRecipeEntry(
            suite_id="COSPLAY_STRAP_HARDWARE",
            family="callable_hardware",
            title="Cosplay Strap Hardware Armory",
            source_kind="callable",
            source_paths=[],
            brand="cosplaydad",
            builder_fn=make_cosplay_strap_hardware_suite,
            description="20/25/38mm triglides, D-rings & >=20mm COSPLAY / DAD 3D shield-stamped buckles.",
        ),
    ]
    for e in entries:
        reg.register(e)
    return reg


# ---------------------------------------------------------------------------
# Suite Ready-Plate Compiler (Dual P2S + A1 Mini + Resilient Bambu CLI QA)
# ---------------------------------------------------------------------------

def _resolve_printers(printer_keys: Sequence[str]) -> List[PrinterSpec]:
    out: List[PrinterSpec] = []
    for k in printer_keys:
        kl = k.strip().lower()
        if kl not in PRINTERS_BY_KEY:
            raise ValueError(f"Unknown printer key {k!r}. Valid: {sorted(PRINTERS_BY_KEY)}")
        out.append(PRINTERS_BY_KEY[kl])
    return out


def _compile_part_bridge(
    part: PartSpec,
    work_dir: Path,
    *,
    allow_pip: bool = False,
    pmm_module: Optional[str] = None,
    use_cache: bool = True,
    openscad_exe: Optional[Path] = None,
) -> CompiledPart:
    """
    Bridge OpenSCAD/callable part compiler supporting PMM wrapper shims AND
    `allow_pip=True` (preserving multi-island PIP meshes) with content-hash caching.
    """
    if part.source != "openscad":
        return compile_suite_parts(
            SuiteSpec("tmp", "tmp", "tmp", "cosplaydad", "#2F353B", [PlateSpec("p", "p", "p", [part])]),
            work_dir,
            use_cache=use_cache,
            parallel_workers=1,
        )[part.part_id]

    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    assert part.scad_path is not None
    sch = parse_scad_customizer(part.scad_path)
    target_scad, auto_defs = prepare_scad_target(part.scad_path, work_dir, pmm_module=pmm_module, schema=sch)
    merged_params = {**auto_defs, **part.scad_params}
    safe_id = sanitize_bambu_name(part.part_id).replace(" ", "_")

    h = hashlib.sha256()
    h.update(part.part_id.encode("utf-8"))
    h.update(str(part.scad_path.resolve()).encode("utf-8"))
    if part.scad_path.is_file():
        h.update(part.scad_path.read_bytes())
    h.update(json.dumps({"params": merged_params, "pip": allow_pip, "mod": pmm_module}, sort_keys=True, default=str).encode("utf-8"))
    out_stl = work_dir / f"{safe_id}_{h.hexdigest()[:16]}.stl"
    if use_cache and out_stl.is_file() and out_stl.stat().st_size > 256:
        return _analyze_compiled_stl(part, out_stl, compile_sec=0.0, cache_hit=True)

    exe = openscad_exe or find_openscad_exe_robust()
    t0 = time.perf_counter()
    raw_stl = work_dir / f"{safe_id}_{uuid.uuid4().hex[:8]}_raw.stl"
    cmd = [str(exe), "--backend=manifold", "--export-format=binstl", "-o", str(raw_stl)]
    for k, v in merged_params.items():
        cmd += ["-D", _format_scad_define(k, v)]
    cmd.append(str(target_scad))
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if res.returncode != 0 or not raw_stl.is_file() or raw_stl.stat().st_size < 100:
        raise RuntimeError(f"OpenSCAD compile failed for {part.part_id} (rc={res.returncode}): {res.stderr[-600:]}")
    tm = trimesh.load(str(raw_stl), force="mesh")
    m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )
    tmp_out = work_dir / f"{safe_id}_{uuid.uuid4().hex[:8]}_tmp.stl"
    export_watertight_stl(m, tmp_out, keep_largest_island=(not allow_pip), ground_z=True, center_xy=True)
    shutil.move(str(tmp_out), str(out_stl))
    raw_stl.unlink(missing_ok=True)
    return _analyze_compiled_stl(part, out_stl, compile_sec=time.perf_counter() - t0, cache_hit=False)


def _build_multiplate_3mf_resilient(
    packed_plates: Sequence[PackedPlate],
    printer: PrinterSpec,
    out_3mf: Path,
    *,
    title: str,
    filament_color: str,
    compiled_parts: Dict[str, CompiledPart],
    brand: str,
    wall_loops: int,
    infill_pct: int,
    infill_pattern: str,
    inject_thumbnails: bool = True,
    retries: int = 2,
) -> Path:
    last_exc: Optional[Exception] = None
    for attempt in range(max(1, int(retries) + 1)):
        try:
            return build_multiplate_3mf(
                packed_plates,
                printer,
                out_3mf,
                title=title,
                filament_color=filament_color,
                compiled_parts=compiled_parts,
                brand=brand,
                wall_loops=wall_loops,
                infill_pct=infill_pct,
                infill_pattern=infill_pattern,
                inject_thumbnails=inject_thumbnails,
            )
        except (subprocess.TimeoutExpired, RuntimeError) as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(2.0)
    assert last_exc is not None
    raise last_exc


def _verify_3mf_with_bambu_slicer_resilient(
    out_3mf: Path,
    packed_plates: Sequence[PackedPlate],
    printer: PrinterSpec,
    *,
    allow_pip: bool = False,
    timeout: int = 120,
    retries: int = 2,
):
    last_res = None
    last_exc: Optional[Exception] = None
    for attempt in range(max(1, int(retries) + 1)):
        try:
            pa_rep, slicer_stats, slicer_ok, preset_ok = verify_3mf_with_bambu_slicer(
                out_3mf, packed_plates, printer, timeout=timeout
            )
            if allow_pip:
                pa_rep = plate_audit.audit_3mf(out_3mf, allow_pip=True, render_3d=False, run_slicer_qa=False)
            last_res = (pa_rep, slicer_stats, slicer_ok, preset_ok)
            no_json = any("NO_RESULT_JSON" in (st.warning_message or "") for st in slicer_stats)
            if slicer_ok or not no_json:
                return last_res
        except subprocess.TimeoutExpired as exc:
            last_exc = exc
        if attempt < retries:
            time.sleep(2.5)
    if last_res is not None:
        return last_res
    assert last_exc is not None
    raise last_exc


def build_suite_ready_plates(
    suite_id: str,
    out_dir: Path,
    *,
    registry: Optional[SuiteRegistry] = None,
    printers: Sequence[str] = ("p2s", "a1m"),
    packing_strategy: str = "optimal",
    run_slicer: bool = True,
    use_cache: bool = True,
    cache_dir: Optional[Path] = None,
    graphic_style: str = "studio_pro",
    parallel_compile: int = 4,
    slicer_timeout: int = 120,
) -> Dict[str, PackBuildResult]:
    """
    Compile a registered studio suite into ready-to-print Bambu `.3mf` packs
    for the requested printers (`p2s` 256mm and/or `a1m` 180mm), running
    `plate_audit` + real Bambu Studio CLI (`verify_3mf_with_bambu_slicer` with
    bounded timeout & retry) and generating Plate-Index Cheat Sheets + `BOM.json`/`BOM.md`.
    """
    reg = registry or get_default_registry()
    entry = reg.get(suite_id)
    suite = entry.builder_fn()
    printer_specs = _resolve_printers(printers)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    part_work_dir = Path(cache_dir) if cache_dir else (out_dir / "_compiled_stls" / suite.suite_id)

    t_c0 = time.perf_counter()
    unique: Dict[str, PartSpec] = {pt.part_id: pt for pl in suite.plates for pt in pl.parts}
    oscad_exe = find_openscad_exe_robust() if any(p.source == "openscad" for p in unique.values()) else None
    compiled_parts: Dict[str, CompiledPart] = {}
    with ThreadPoolExecutor(max_workers=max(1, parallel_compile)) as pool:
        futs = {
            pool.submit(
                _compile_part_bridge,
                pt,
                part_work_dir,
                allow_pip=entry.allow_pip,
                pmm_module=entry.pmm_module,
                use_cache=use_cache,
                openscad_exe=oscad_exe,
            ): pid
            for pid, pt in unique.items()
        }
        for fut in as_completed(futs):
            compiled_parts[futs[fut]] = fut.result()
    compile_sec = time.perf_counter() - t_c0

    results: Dict[str, PackBuildResult] = {}
    for printer in printer_specs:
        t_p0 = time.perf_counter()
        packed_plates = [
            pack_plate(
                idx,
                pspec,
                compiled_parts,
                printer,
                suite.filament_color,
                strategy=packing_strategy,
                max_plate_minutes=suite.max_plate_minutes,
            )
            for idx, pspec in enumerate(suite.plates, start=1)
        ]
        pack_sec = time.perf_counter() - t_p0
        stem = f"{suite.suite_id}_{printer.short_tag}"
        out_3mf = out_dir / f"{stem}.3mf"
        _build_multiplate_3mf_resilient(
            packed_plates,
            printer,
            out_3mf,
            title=f"{suite.title} ({printer.short_tag})",
            filament_color=suite.filament_color,
            compiled_parts=compiled_parts,
            brand=suite.brand,
            wall_loops=suite.default_wall_loops,
            infill_pct=suite.default_infill_pct,
            infill_pattern=suite.default_infill_pattern,
            inject_thumbnails=True,
        )
        t_s0 = time.perf_counter()
        if run_slicer:
            pa_rep, slicer_stats, slicer_ok, preset_ok = _verify_3mf_with_bambu_slicer_resilient(
                out_3mf,
                packed_plates,
                printer,
                allow_pip=entry.allow_pip,
                timeout=slicer_timeout,
                retries=2,
            )
        else:
            pa_rep = plate_audit.audit_3mf(out_3mf, allow_pip=entry.allow_pip, render_3d=False, run_slicer_qa=False)
            slicer_stats = []
            slicer_ok = bool(pa_rep.get("passed"))
            preset_ok = True
        slice_sec = time.perf_counter() - t_s0

        out_png = out_dir / f"{stem}_PlateIndex.png"
        g_metrics = render_plate_index_graphic(
            suite, printer, packed_plates, slicer_stats, compiled_parts, out_png, style=graphic_style
        )
        bom_json, bom_md = write_bom_files(
            suite, printer, packed_plates, slicer_stats, out_dir, write_markdown=True
        )
        with zipfile.ZipFile(out_3mf, "r") as zf:
            znames = set(zf.namelist())
        thumbs_ok = all(
            f"Metadata/plate_{pl.plate_num}.png" in znames and f"Metadata/plate_{pl.plate_num}_small.png" in znames
            for pl in packed_plates
        )
        results[printer.key] = PackBuildResult(
            suite_id=suite.suite_id,
            suite_title=suite.title,
            suite_subtitle=suite.subtitle,
            brand=suite.brand,
            printer=printer,
            output_3mf=out_3mf,
            cheat_sheet_png=out_png,
            bom_json_path=bom_json,
            bom_md_path=bom_md,
            packed_plates=packed_plates,
            slicer_stats=slicer_stats,
            plate_audit_report=pa_rep,
            slicer_ok=slicer_ok,
            preset_verified=preset_ok,
            thumbnails_embedded=thumbs_ok,
            total_grams=round(sum(s.grams for s in slicer_stats), 2),
            total_print_time_min=round(sum(s.print_time_min for s in slicer_stats), 1),
            compile_time_sec=round(compile_sec, 2),
            pack_time_sec=round(pack_sec, 3),
            slice_time_sec=round(slice_sec, 2),
            graphic_metrics=g_metrics,
        )
    return results


# ---------------------------------------------------------------------------
# Parametric Boundary Fuzz-Verifier (`fuzz_verify_scad`) — R1 Upgraded
# ---------------------------------------------------------------------------

@dataclass
class FuzzCase:
    case_id: str
    category: str  # "default" | "min_edge" | "max_edge" | "aspect_hi_lo" | "aspect_lo_hi" | "compound_min" | "compound_max" | "a1m_bed" | "enum_mode"
    overrides: Dict[str, Any]
    note: str = ""


def _quantize_param_val(p: ScadParam, val: float) -> Any:
    if p.is_int:
        return int(round(val))
    return round(float(val), 4)


def _param_stress_priority(p: ScadParam) -> Tuple[int, int, float, str]:
    """
    Rank numeric Customizer sliders by real geometric impact:
      Tier 0: Primary dimensional/envelope/structural sliders (outer_diameter, wire_thickness,
              width, height, length, size, wall, thickness, flare) ordered by Tab & dynamic range!
      Tier 1: Secondary geometric tweaks (bevel, angle, radius, gap, clearance, depth, relief).
      Tier 2: Batch / printer-bed / seed / curve-resolution multipliers (deprioritized so
              core geometric boundary bugs are ALWAYS caught first!).
    """
    nl = p.name.lower()
    if any(tok in nl for tok in ("quantity", "batch_", "seed", "resolution", "joiner_count", "extra_blank", "custom_bed", "bed_margin", "peel_gap", "tack_dot", "plate_thick")):
        tier = 2
    elif any(tok in nl for tok in ("outer_diameter", "wire_thickness", "base_size", "book_width", "book_height", "book_thick", "pendant_width", "clasp_width", "clasp_height", "plinth_top_width", "plinth_height", "custom_height", "custom_diameter", "diameter", "width", "height", "length", "size", "wall_thick", "thick")):
        tier = 0
    elif any(tok in nl for tok in ("gap", "clearance", "bevel", "angle", "radius", "depth", "relief", "margin", "lift", "offset", "sweep", "flare", "pitch", "preload", "scale")):
        tier = 1
    else:
        tier = 1

    # Higher dynamic range ratio (span / |default|) gets priority within the same tier
    span = abs(float(p.max_val) - float(p.min_val)) if (p.min_val is not None and p.max_val is not None) else 0.0
    denom = max(abs(float(p.default)) if isinstance(p.default, (int, float)) else 1.0, 0.5)
    dyn_ratio = span / denom
    return (tier, int(p.tab_index), -round(dyn_ratio, 3), nl)


def generate_boundary_fuzz_matrix(
    schema: ScadSchema,
    *,
    base_overrides: Optional[Dict[str, Any]] = None,
    max_cases: int = 12,
) -> List[FuzzCase]:
    """
    Generate a high-signal OpenSCAD Customizer boundary fuzz matrix:
      1. `default` (canonical defaults + base_overrides)
      2. `aspect_hi_lo` & `aspect_lo_hi` across the top-2 primary dimensional sliders
      3. `compound_min` & `compound_max` across top-3 primary dimensional sliders
      4. `a1m_bed` when the `.scad` exposes a printer bed preset (`180x180` / `a1_mini`)
      5. Single-parameter `min_edge` / `max_edge` probes prioritized by structural impact
      6. `enum_mode` sweep across non-default geometry/mode enum options
    """
    base = dict(base_overrides or {})
    cases: List[FuzzCase] = [
        FuzzCase(case_id="default", category="default", overrides=dict(base), note="Canonical defaults")
    ]

    ranged = [
        p
        for p in schema.params
        if p.param_type == "number" and p.min_val is not None and p.max_val is not None and p.max_val > p.min_val
    ]
    ranged_sorted = sorted(ranged, key=_param_stress_priority)
    core_geom = [p for p in ranged_sorted if _param_stress_priority(p)[0] <= 1]

    # 1. Extreme aspect combinations across top-2 primary dimensional sliders
    if len(core_geom) >= 2:
        p_a, p_b = core_geom[0], core_geom[1]
        cases.append(
            FuzzCase(
                case_id=f"aspect_hi_lo_{p_a.name}_vs_{p_b.name}",
                category="aspect_hi_lo",
                overrides={
                    **base,
                    p_a.name: _quantize_param_val(p_a, float(p_a.max_val)),
                    p_b.name: _quantize_param_val(p_b, float(p_b.min_val)),
                },
                note=f"Max {p_a.name} + Min {p_b.name}",
            )
        )
        cases.append(
            FuzzCase(
                case_id=f"aspect_lo_hi_{p_a.name}_vs_{p_b.name}",
                category="aspect_lo_hi",
                overrides={
                    **base,
                    p_a.name: _quantize_param_val(p_a, float(p_a.min_val)),
                    p_b.name: _quantize_param_val(p_b, float(p_b.max_val)),
                },
                note=f"Min {p_a.name} + Max {p_b.name}",
            )
        )

    # 2. Compound all-min / all-max across top-3 primary sliders (catches compound overflow / collapse!)
    if len(core_geom) >= 3:
        top3 = core_geom[:3]
        cases.append(
            FuzzCase(
                case_id="compound_min_core",
                category="compound_min",
                overrides={**base, **{p.name: _quantize_param_val(p, float(p.min_val)) for p in top3}},
                note="Top-3 dimensional sliders simultaneously at lower bound",
            )
        )
        cases.append(
            FuzzCase(
                case_id="compound_max_core",
                category="compound_max",
                overrides={**base, **{p.name: _quantize_param_val(p, float(p.max_val)) for p in top3}},
                note="Top-3 dimensional sliders simultaneously at upper bound",
            )
        )

    # 3. A1 Mini bed preset probe (if exposed by Customizer)
    for p in schema.params:
        if p.param_type == "enum" and any(tok in p.name.lower() for tok in ("bed_size", "bed_preset")):
            for opt in p.options:
                if "180" in str(opt) or "a1_mini" in str(opt).lower():
                    cases.append(
                        FuzzCase(
                            case_id=f"a1m_bed_{p.name}",
                            category="a1m_bed",
                            overrides={**base, p.name: opt},
                            note=f"Bambu A1 Mini 180mm preset ({p.name}={opt!r})",
                        )
                    )
                    break
            break

    # 4. Single-parameter min/max boundary probes
    for p in ranged_sorted:
        if len(cases) >= max_cases + 4:
            break
        v_min = _quantize_param_val(p, float(p.min_val))
        if v_min != base.get(p.name, p.default):
            cases.append(
                FuzzCase(
                    case_id=f"min_{p.name}",
                    category="min_edge",
                    overrides={**base, p.name: v_min},
                    note=f"{p.name} at lower bound {v_min}",
                )
            )
        v_max = _quantize_param_val(p, float(p.max_val))
        if v_max != base.get(p.name, p.default):
            cases.append(
                FuzzCase(
                    case_id=f"max_{p.name}",
                    category="max_edge",
                    overrides={**base, p.name: v_max},
                    note=f"{p.name} at upper bound {v_max}",
                )
            )

    # 5. Non-default geometry enum mode probes
    enums = [
        p
        for p in schema.params
        if p.param_type == "enum"
        and len(p.options) >= 2
        and not any(tok in p.name.lower() for tok in ("bed_size", "bed_preset", "font", "color"))
    ]
    for p in enums:
        cur = base.get(p.name, p.default)
        alts = [opt for opt in p.options if opt != cur]
        if alts:
            pick = alts[-1]
            cases.append(
                FuzzCase(
                    case_id=f"enum_{p.name}_{re.sub(r'[^a-zA-Z0-9]+', '_', str(pick))[:22]}",
                    category="enum_mode",
                    overrides={**base, p.name: pick},
                    note=f"{p.name}={pick!r}",
                )
            )

    # Deduplicate while preserving order
    seen = set()
    uniq: List[FuzzCase] = []
    for c in cases:
        sig = json.dumps(c.overrides, sort_keys=True, default=str)
        if sig not in seen:
            seen.add(sig)
            uniq.append(c)
    return uniq[:max_cases]


def _remediation_hints_for_failures(failure_histogram: Dict[str, int]) -> List[str]:
    hints: List[str] = []
    if failure_histogram.get("EMPTY_MESH"):
        hints.append("Clamp minimum Customizer slider bounds (or add `max(min_floor, val)`) so geometry never vanishes.")
    if failure_histogram.get("BED_OVERFLOW"):
        hints.append("Enforce bed-envelope clamping against selected printer bed (`<= 176mm` A1 Mini / `<= 252mm` P2S).")
    if failure_histogram.get("FLOATING_GEOMETRY"):
        hints.append("Ground exported geometry explicitly to `Z = 0` after all vertical transforms (`min_z <= 0.15 mm`).")
    if failure_histogram.get("DISCONNECTED_ISLANDS"):
        hints.append("Ensure boolean overlaps (`>= 0.05 mm`) or constraint-clamp thin walls so parts stay a single solid island.")
    if failure_histogram.get("LOW_BED_CONTACT"):
        hints.append("Widen base footprint or add bottom flat cut so flat `Z = 0` PEI contact area stays `>= 25 mm^2`.")
    if failure_histogram.get("NON_MANIFOLD"):
        hints.append("Avoid exact coplanar boolean faces (add `eps = 0.02 mm` overshoot) for strict raw OpenSCAD 2-manifoldness.")
    if failure_histogram.get("CONSTRAINT_WARNING") or failure_histogram.get("LIKELY_WARNING_TEXT_MESH"):
        hints.append("Tighten Customizer `[min:step:max]` slider range or auto-clamp invalid combos instead of emitting warning text meshes.")
    return hints


def _evaluate_single_fuzz_case(
    case: FuzzCase,
    target_scad: Path,
    auto_defs: Dict[str, Any],
    work_dir: Path,
    openscad_exe: Path,
    *,
    bed_mm: Tuple[float, float, float] = (256.0, 256.0, 256.0),
    allow_pip: bool = False,
    timeout_sec: int = 60,
) -> Dict[str, Any]:
    merged_defs = {**auto_defs, **case.overrides}
    stl_raw = work_dir / f"{sanitize_bambu_name(case.case_id).replace(' ', '_')}_{uuid.uuid4().hex[:6]}.stl"
    cmd = [str(openscad_exe), "--backend=manifold", "--export-format=binstl", "-o", str(stl_raw)]
    for k, v in merged_defs.items():
        cmd += ["-D", _format_scad_define(k, v)]
    cmd.append(str(target_scad))

    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec)
    except subprocess.TimeoutExpired:
        return {
            "case_id": case.case_id,
            "category": case.category,
            "overrides": case.overrides,
            "status": "FAIL",
            "compile_ok": False,
            "compile_sec": round(time.perf_counter() - t0, 2),
            "failure_codes": ["COMPILE_TIMEOUT"],
            "warning_codes": [],
            "repro_cmd": " ".join(cmd),
        }
    dt = round(time.perf_counter() - t0, 2)
    combo_out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
    echo_lines = [ln.strip() for ln in combo_out.splitlines() if "ECHO:" in ln or "WARNING:" in ln or "ERROR:" in ln]

    if proc.returncode != 0:
        is_empty_msg = "top level object is empty" in combo_out.lower() or "object is empty" in combo_out.lower()
        return {
            "case_id": case.case_id,
            "category": case.category,
            "overrides": case.overrides,
            "status": "FAIL",
            "compile_ok": False,
            "compile_sec": dt,
            "failure_codes": ["EMPTY_MESH" if is_empty_msg else "COMPILE_ERROR"],
            "warning_codes": [],
            "echo_lines": echo_lines[:8],
            "stderr_tail": (proc.stderr or "")[-400:],
            "repro_cmd": " ".join(cmd),
        }

    if not stl_raw.is_file() or stl_raw.stat().st_size <= 84:
        return {
            "case_id": case.case_id,
            "category": case.category,
            "overrides": case.overrides,
            "status": "FAIL",
            "compile_ok": False,
            "compile_sec": dt,
            "failure_codes": ["EMPTY_MESH"],
            "warning_codes": [],
            "echo_lines": echo_lines[:8],
            "repro_cmd": " ".join(cmd),
        }

    raw_topo = audit_stl_watertight(stl_raw)
    dfam = audit_dfam_part(
        stl_raw,
        name=case.case_id,
        bed_mm=bed_mm,
        bed_margin_mm=4.0,
        allow_pip=allow_pip,
        support_free=True,
    )

    # Check whether `manifold3d` cleanly repairs float32 degenerates (separates harmless STL quantization from true non-manifold defects!)
    repaired_closed = bool(raw_topo["is_closed_manifold"])
    if not repaired_closed and raw_topo["triangles"] >= 4:
        try:
            tm_r = trimesh.load(str(stl_raw), force="mesh")
            m_r = mf.Manifold(
                mf.Mesh(
                    vert_properties=np.asarray(tm_r.vertices, dtype=np.float32),
                    tri_verts=np.asarray(tm_r.faces, dtype=np.uint32),
                )
            )
            repaired_closed = (m_r.status() == mf.Error.NoError) and (m_r.num_tri() >= 4)
        except Exception:
            repaired_closed = False

    failure_codes: List[str] = []
    warn_codes: List[str] = []

    if raw_topo["triangles"] == 0:
        failure_codes.append("EMPTY_MESH")
    if raw_topo["open_edges"] > 0 or raw_topo["nonmanifold_edges"] > 0 or raw_topo["flipped_edges"] > 0:
        failure_codes.append("NON_MANIFOLD")
    elif raw_topo["degenerate_tris"] > 0:
        warn_codes.append(f"RAW_DEGENERATE_TRIS({raw_topo['degenerate_tris']})")

    islands = int(dfam.get("islands", 0))
    if not allow_pip and islands != 1:
        failure_codes.append(f"DISCONNECTED_ISLANDS({islands})")
    if float(dfam.get("min_z_mm", 0.0)) > 0.15:
        failure_codes.append(f"FLOATING_GEOMETRY(min_z={dfam['min_z_mm']}mm)")

    dims = dfam.get("dims_mm") or [0.0, 0.0, 0.0]
    fits_p2s = dims[0] <= 252.0 and dims[1] <= 252.0 and dims[2] <= 252.0
    fits_a1m = dims[0] <= 176.0 and dims[1] <= 176.0 and dims[2] <= 176.0
    if not dfam.get("fits_bambu_bed", False):
        failure_codes.append("BED_OVERFLOW")
    elif not fits_a1m and bed_mm[0] > 185.0:
        warn_codes.append("EXCEEDS_A1_MINI_180MM")

    if float(dfam.get("z0_area_mm2", 0.0)) < 25.0:
        failure_codes.append(f"LOW_BED_CONTACT({dfam.get('z0_area_mm2')}mm2)")

    if any("TOO SMALL" in ln.upper() or "INVALID" in ln.upper() for ln in echo_lines):
        failure_codes.append("CONSTRAINT_WARNING")
    if not allow_pip and islands >= 15 and dims[2] <= 2.2:
        if "CONSTRAINT_WARNING" not in failure_codes:
            failure_codes.append("LIKELY_WARNING_TEXT_MESH")

    stl_raw.unlink(missing_ok=True)
    status = "FAIL" if failure_codes else ("WARN" if warn_codes else "PASS")
    return {
        "case_id": case.case_id,
        "category": case.category,
        "overrides": case.overrides,
        "status": status,
        "compile_ok": True,
        "compile_sec": dt,
        "dims_mm": dims,
        "triangles": raw_topo["triangles"],
        "open_edges": raw_topo["open_edges"],
        "nonmanifold_edges": raw_topo["nonmanifold_edges"],
        "degenerate_tris": raw_topo["degenerate_tris"],
        "flipped_edges": raw_topo["flipped_edges"],
        "islands": islands,
        "raw_is_closed_manifold": raw_topo["is_closed_manifold"],
        "repaired_is_closed_manifold": repaired_closed,
        "min_z_mm": dfam.get("min_z_mm", 0.0),
        "z0_area_mm2": dfam.get("z0_area_mm2", 0.0),
        "overhang_gt52_pct": dfam.get("overhang_gt52_pct", 0.0),
        "fits_p2s_bed": fits_p2s,
        "fits_a1m_bed": fits_a1m,
        "failure_codes": failure_codes,
        "warning_codes": warn_codes,
        "echo_lines": echo_lines[:6],
        "repro_cmd": " ".join(cmd),
    }


def write_fuzz_report_markdown(report: Dict[str, Any], out_md_path: Path) -> Path:
    s = report["summary"]
    lines = [
        f"# OpenSCAD Customizer Fuzz Report — `{report['rel_path']}`",
        "",
        f"- **Exec Mode:** `{report['exec_mode']}` | **Bed Target:** `{report['bed_target'].upper()}` (`{report['bed_mm'][0]:.0f}mm`) | **Elapsed:** `{report['elapsed_sec']:.2f}s`",
        f"- **Summary:** {s['total_cases']} cases | **{s['passed']} PASS** | **{s['warned']} WARN** | **{s['failed']} FAIL** | Strict Raw 0/0/0/1 Rate: `{s['strict_pass_rate']*100:.1f}%`",
        "",
        "| Case | Category | Status | Dims (mm) | Islands | Open/NM/Deg | Findings |",
        "| :--- | :--- | :---: | :--- | :---: | :---: | :--- |",
    ]
    for c in report["cases"]:
        dims = c.get("dims_mm", [0, 0, 0])
        d_str = f"{dims[0]:.1f}x{dims[1]:.1f}x{dims[2]:.1f}" if c.get("compile_ok") else "-"
        topo_str = f"{c.get('open_edges', '-')}/{c.get('nonmanifold_edges', '-')}/{c.get('degenerate_tris', '-')}"
        findings = ", ".join(c.get("failure_codes") or c.get("warning_codes") or ["OK"])
        lines.append(
            f"| `{c['case_id']}` | `{c['category']}` | **{c['status']}** | {d_str} | {c.get('islands', '-')} | {topo_str} | {findings} |"
        )
    if report.get("remediation_hints"):
        lines.append("")
        lines.append("## Recommended Customizer Fixes")
        for h in report["remediation_hints"]:
            lines.append(f"- {h}")
    out_md_path = Path(out_md_path)
    out_md_path.parent.mkdir(parents=True, exist_ok=True)
    out_md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_md_path


def fuzz_verify_scad(
    scad_path: Path,
    *,
    out_report_path: Optional[Path] = None,
    out_markdown_path: Optional[Path] = None,
    base_overrides: Optional[Dict[str, Any]] = None,
    max_cases: int = 12,
    bed_key: str = "p2s",
    allow_pip: bool = False,
    pmm_module: Optional[str] = None,
    parallel_workers: int = 4,
    timeout_sec: int = 60,
) -> Dict[str, Any]:
    """
    Parse OpenSCAD Customizer parameter ranges from `scad_path`, generate a
    prioritized combinatorial boundary fuzz matrix, compile via
    `find_openscad_exe_robust()`, audit every STL for `0/0/0/1` manifold
    integrity + bed fit + DfAM, and optionally emit `fuzz_report.json` (+ `.md`).
    """
    scad_path = Path(scad_path).resolve()
    if not scad_path.is_file():
        raise FileNotFoundError(f"SCAD file not found: {scad_path}")
    if is_velvetcaliper_firewalled(scad_path):
        raise ValueError(f"VelvetCaliper firewall violation: {scad_path}")

    printer = PRINTERS_BY_KEY.get(bed_key.lower(), PRINTER_P2S)
    bed_mm = (printer.bed_w, printer.bed_d, printer.bed_h)
    schema = parse_scad_customizer(scad_path)
    cases = generate_boundary_fuzz_matrix(schema, base_overrides=base_overrides, max_cases=max_cases)
    openscad_exe = find_openscad_exe_robust()

    t0 = time.perf_counter()
    results: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="cd3d_fuzz_") as td:
        td_p = Path(td)
        target_scad, auto_defs = prepare_scad_target(scad_path, td_p, pmm_module=pmm_module, schema=schema)
        if parallel_workers <= 1:
            for c in cases:
                results.append(
                    _evaluate_single_fuzz_case(
                        c, target_scad, auto_defs, td_p, openscad_exe,
                        bed_mm=bed_mm, allow_pip=allow_pip, timeout_sec=timeout_sec,
                    )
                )
        else:
            with ThreadPoolExecutor(max_workers=parallel_workers) as pool:
                futs = {
                    pool.submit(
                        _evaluate_single_fuzz_case,
                        c, target_scad, auto_defs, td_p, openscad_exe,
                        bed_mm=bed_mm, allow_pip=allow_pip, timeout_sec=timeout_sec,
                    ): idx
                    for idx, c in enumerate(cases)
                }
                ordered: List[Optional[Dict[str, Any]]] = [None] * len(cases)
                for fut in as_completed(futs):
                    ordered[futs[fut]] = fut.result()
                results = [r for r in ordered if r is not None]

    elapsed = round(time.perf_counter() - t0, 2)
    n_pass = sum(1 for r in results if r["status"] == "PASS")
    n_warn = sum(1 for r in results if r["status"] == "WARN")
    n_fail = sum(1 for r in results if r["status"] == "FAIL")

    failure_histogram: Dict[str, int] = {}
    for r in results:
        for fc in r.get("failure_codes", []):
            tag = fc.split("(", 1)[0]
            failure_histogram[tag] = failure_histogram.get(tag, 0) + 1

    remediation_hints = _remediation_hints_for_failures(failure_histogram)

    report: Dict[str, Any] = {
        "scad_path": str(scad_path),
        "rel_path": schema.rel_path,
        "exec_mode": schema.exec_mode,
        "bed_target": printer.key,
        "bed_mm": list(bed_mm),
        "allow_pip": bool(allow_pip),
        "openscad_exe": str(openscad_exe),
        "elapsed_sec": elapsed,
        "schema_summary": {
            "tabs": schema.tabs,
            "total_params": len(schema.params),
            "numeric_sliders": sum(1 for p in schema.params if p.param_type == "number" and p.min_val is not None),
            "enums": sum(1 for p in schema.params if p.param_type == "enum"),
            "booleans": sum(1 for p in schema.params if p.param_type == "bool"),
        },
        "summary": {
            "total_cases": len(results),
            "passed": n_pass,
            "warned": n_warn,
            "failed": n_fail,
            "pass_rate": round((n_pass + n_warn) / max(1, len(results)), 4),
            "strict_pass_rate": round(n_pass / max(1, len(results)), 4),
            "all_clean": n_fail == 0,
            "failure_histogram": failure_histogram,
        },
        "remediation_hints": remediation_hints,
        "cases": results,
    }

    if out_report_path is not None:
        out_p = Path(out_report_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if out_markdown_path is not None:
        write_fuzz_report_markdown(report, Path(out_markdown_path))

    return report


_DEFAULT_FUZZ_BASE_OVERRIDES: Dict[str, Dict[str, Any]] = {
    "01_universal_miniature_bases": {"quantity": 1, "curve_resolution": 48},
    "02_parametric_movement_trays": {"tray_quantity": 1, "include_matching_bases": False, "curve_resolution": 48},
    "03_base_size_converters": {"quantity": 1, "curve_resolution": 48},
    "04_display_plinths_and_flight_stands": {"mode": "plinth", "enable_nameplate": False, "curve_resolution": 48},
    "cosplaydad_mini_book_studio": {"batch_rows": 1, "batch_cols": 1},
    "cosplaydad_focal_and_spacer_bead_studio": {"bead_type": "house_chimney", "batch_rows": 1, "batch_cols": 1},
    "cosplaydad_mini_book_spray_rack": {"rack_cols": 2, "rack_rows": 4},
    "cosplaydad_christmas_tree_studio": {"preset_mode": "blank_pack", "blank_pack_quantity": 1},
    "cosplaydad_snowflake_studio": {"preset_mode": "blank_pack", "blank_pack_quantity": 1},
    "cosplaydad_ornament_studio": {"preset_mode": "blank_pack", "blank_pack_quantity": 1},
    "cosplaydad_euro4in1_maille": {"output_mode": "joiner_pins", "joiner_count": 1},
    "HypeChain_All_Styles_Customizer": {"Generate_Mode": "Single Chain Link", "Ring_Color_Mode": "Classic Solid Ring"},
    "front_closure_bra_clasp": {"part": "female"},
    "front_pushbutton_clasp": {"part": "female"},
}


def fuzz_all_generators(
    out_dir: Path,
    *,
    workspace_root: Optional[Path] = None,
    max_cases_per_file: int = 6,
    bed_key: str = "p2s",
    parallel_workers: int = 4,
    only_families: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Batch Customizer fuzz-audit across every production `.scad` file in `generators/`.
    Emits per-file JSON + Markdown reports plus unified `studio_fuzz_summary.json` & `.md`.
    """
    ws = Path(workspace_root).resolve() if workspace_root else find_workspace_root().resolve()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    discovered = [d for d in discover_generator_suites(ws / "generators", include_prototypes=False, include_python=False)]
    if only_families:
        fam_set = {f.strip().lower() for f in only_families if f.strip()}
        discovered = [d for d in discovered if d.family.lower() in fam_set]

    t0 = time.perf_counter()
    rows: List[Dict[str, Any]] = []
    for item in discovered:
        base_ov = dict(_DEFAULT_FUZZ_BASE_OVERRIDES.get(item.path.stem, {}))
        rep_json = out_dir / f"{item.path.stem}_fuzz_report.json"
        rep_md = out_dir / f"{item.path.stem}_fuzz_report.md"
        rep = fuzz_verify_scad(
            item.path,
            out_report_path=rep_json,
            out_markdown_path=rep_md,
            base_overrides=base_ov,
            max_cases=max_cases_per_file,
            bed_key=bed_key,
            parallel_workers=parallel_workers,
        )
        rows.append(
            {
                "rel_path": rep["rel_path"],
                "family": item.family,
                "exec_mode": rep["exec_mode"],
                "total_cases": rep["summary"]["total_cases"],
                "passed": rep["summary"]["passed"],
                "warned": rep["summary"]["warned"],
                "failed": rep["summary"]["failed"],
                "all_clean": rep["summary"]["all_clean"],
                "failure_histogram": rep["summary"]["failure_histogram"],
                "remediation_hints": rep["remediation_hints"],
                "report_json": str(rep_json),
            }
        )

    summary = {
        "bed_target": bed_key,
        "files_audited": len(rows),
        "files_clean": sum(1 for r in rows if r["all_clean"]),
        "files_with_findings": sum(1 for r in rows if not r["all_clean"]),
        "total_cases_run": sum(r["total_cases"] for r in rows),
        "total_failures_caught": sum(r["failed"] for r in rows),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "files": rows,
    }
    (out_dir / "studio_fuzz_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md_lines = [
        "# Studio OpenSCAD Customizer Batch Fuzz Summary",
        "",
        f"- **Files Audited:** {summary['files_audited']} | **Clean:** {summary['files_clean']} | **With Findings:** {summary['files_with_findings']} | **Total Cases:** {summary['total_cases_run']} | **Elapsed:** {summary['elapsed_sec']:.2f}s",
        "",
        "| File | Family | Mode | Pass | Warn | Fail | Findings |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in rows:
        f_txt = ", ".join(f"{k}:{v}" for k, v in r["failure_histogram"].items()) or "CLEAN"
        md_lines.append(
            f"| `{r['rel_path']}` | `{r['family']}` | `{r['exec_mode']}` | {r['passed']} | {r['warned']} | {r['failed']} | {f_txt} |"
        )
    (out_dir / "studio_fuzz_summary.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return summary


def run_environment_doctor(workspace_root: Optional[Path] = None) -> Dict[str, Any]:
    """Verify workstation readiness: OpenSCAD, Bambu Studio, registry coverage & firewall."""
    reg = get_default_registry(workspace_root)
    cov = reg.discover_with_coverage()
    oscad_ok, oscad_path = True, ""
    try:
        oscad_path = str(find_openscad_exe_robust())
    except Exception as exc:
        oscad_ok, oscad_path = False, str(exc)
    bambu_ok, bambu_path = True, ""
    try:
        bambu_path = str(find_bambu_studio_exe())
    except Exception as exc:
        bambu_ok, bambu_path = False, str(exc)
    missing_sources = [
        str(p)
        for ent in reg.list_entries()
        for p in ent.source_paths
        if not p.is_file()
    ]
    firewall_clean = not any(is_velvetcaliper_firewalled(e.suite_id) for e in reg.list_entries())
    exclusive_all_off = all(not e.makerworld_exclusive for e in reg.list_entries())
    ok = oscad_ok and bambu_ok and (len(missing_sources) == 0) and firewall_clean and exclusive_all_off
    return {
        "ok": ok,
        "openscad_ok": oscad_ok,
        "openscad_exe": oscad_path,
        "bambu_studio_ok": bambu_ok,
        "bambu_studio_exe": bambu_path,
        "registered_recipes": cov["registered_recipe_count"],
        "scad_discovered": cov["scad_discovered_count"],
        "scad_family_coverage_ratio": cov["scad_family_coverage_ratio"],
        "scad_file_coverage_ratio": cov["scad_file_coverage_ratio"],
        "missing_source_files": missing_sources,
        "velvetcaliper_firewall_clean": firewall_clean,
        "makerworld_exclusive_all_off": exclusive_all_off,
        "standard_bambu_presets": STANDARD_BAMBU_PRESETS,
    }
