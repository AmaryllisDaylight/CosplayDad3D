#!/usr/bin/env python3
"""
Ready-Plates-First Parametric-to-Multi-Plate `.3mf` Compiler (`ready_plate_factory.py`)
======================================================================================
Compiles OpenSCAD (`.scad`) parameter matrices AND Python `manifold3d` callable
generators into dense, 1-click ready-to-print multi-plate `.3mf` profiles for BOTH:
  - Bambu Lab P2S / P1S / X1C / A1 (`256 x 256 x 256 mm`, `0.20mm Standard @BBL P2S`)
  - Bambu Lab A1 Mini (`180 x 180 x 180 mm`, `0.20mm Standard @BBL A1M`)

Every generated `.3mf` pack is:
  1. Packed with strict inter-part clearance (`>= 3.0 mm`) and bed margin (`>= 6.0 mm`)
     using multi-strategy optimization:
       - `grid`      : baseline rectilinear grid
       - `smart_hex` : Grid + Hex H/V + Stretched-Row Variable-Pitch Hex + Quincunx +
                       Exact 2-Zone Mixed-Orientation Guillotine + Unified-Slot Pair Packing
       - `optimal`   : `smart_hex` + Hybrid Voronoi-Void / 3-Stage Inflation Continuation
                       L-BFGS-B Soft-Sphere Circle Optimizer + 2D Shapely Arch-Interlocking
     with optional per-plate print-time balancing (`max_plate_minutes`).
  2. Built with separate clickable `<object>` instances sharing welded meshes cleanly
     with embedded shaded 3D isometric Bambu plate thumbnails.
  3. Audited via `cosplaydad.cad.plate_audit.audit_3mf(..., render_3d=False)` AND real
     Bambu Studio CLI (`--slice 0`) under `acquire_bambu_cli_lock()` for 0 floating-region
     warnings and exact ground-truth per-plate grams & print time.
  4. Accompanied by a `2400 x 1800` MakerWorld-ready dark-studio Visual Plate-Index
     Cheat Sheet PNG (`studio_pro`) + reconciled `BOM.json` & `BOM.md`.
"""

from __future__ import annotations

import datetime
import hashlib
import io
import json
import math
import re
import shutil
import subprocess
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import minimize
from scipy.spatial import ConvexHull
from shapely import affinity as shp_affinity
from shapely.geometry import Polygon as ShpPoly

from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import acquire_bambu_cli_lock, find_bambu_studio_exe
from cosplaydad.cad.stl_io import audit_dfam_part, export_watertight_stl
from cosplaydad.config import find_drive_root, find_openscad_exe

# ---------------------------------------------------------------------------
# Constants & Canonical Bambu Printer Specifications
# ---------------------------------------------------------------------------

BBL_PROFILES_DIR = Path(r"C:\Program Files\Bambu Studio\resources\profiles\BBL")
FONT_BAHN = Path(r"C:\Windows\Fonts\bahnschrift.ttf")
BAMBU_FORBIDDEN_NAME_RE = re.compile(r'[<>:/\\|?*"]')


def sanitize_bambu_name(name: str) -> str:
    """Strip characters rejected by Bambu Studio GUI (`<>:/\\|?*\"`)."""
    cleaned = str(name or "").replace(":", " -")
    cleaned = BAMBU_FORBIDDEN_NAME_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


@dataclass(frozen=True)
class PrinterSpec:
    key: str                      # "p2s" | "a1m"
    display_name: str
    short_tag: str                # "P2S_256mm" | "A1Mini_180mm"
    bed_w: float                  # 256.0 | 180.0
    bed_d: float                  # 256.0 | 180.0
    bed_h: float                  # 256.0 | 180.0
    margin_mm: float              # 6.0
    gap_mm: float                 # 3.0
    plate_pitch_mm: float         # 307.2 (256*1.2) | 216.0 (180*1.2)
    printer_model: str            # "Bambu Lab P2S" | "Bambu Lab A1 mini"
    printer_settings_id: str      # "Bambu Lab P2S 0.4 nozzle" | "Bambu Lab A1 mini 0.4 nozzle"
    print_settings_id: str        # "0.20mm Standard @BBL P2S" | "0.20mm Standard @BBL A1M"
    filament_settings_id: str     # "Bambu PLA Basic @BBL P2S" | "Bambu PLA Basic @BBL A1M"

    @property
    def usable_w(self) -> float:
        return self.bed_w - 2.0 * self.margin_mm

    @property
    def usable_d(self) -> float:
        return self.bed_d - 2.0 * self.margin_mm


PRINTER_P2S = PrinterSpec(
    key="p2s",
    display_name="Bambu P2S / P1S / X1C / A1 (256mm)",
    short_tag="P2S_256mm",
    bed_w=256.0,
    bed_d=256.0,
    bed_h=256.0,
    margin_mm=6.0,
    gap_mm=3.0,
    plate_pitch_mm=307.2,
    printer_model="Bambu Lab P2S",
    printer_settings_id="Bambu Lab P2S 0.4 nozzle",
    print_settings_id="0.20mm Standard @BBL P2S",
    filament_settings_id="Bambu PLA Basic @BBL P2S",
)

PRINTER_A1M = PrinterSpec(
    key="a1m",
    display_name="Bambu A1 Mini (180mm)",
    short_tag="A1Mini_180mm",
    bed_w=180.0,
    bed_d=180.0,
    bed_h=180.0,
    margin_mm=6.0,
    gap_mm=3.0,
    plate_pitch_mm=216.0,
    printer_model="Bambu Lab A1 mini",
    printer_settings_id="Bambu Lab A1 mini 0.4 nozzle",
    print_settings_id="0.20mm Standard @BBL A1M",
    filament_settings_id="Bambu PLA Basic @BBL A1M",
)

PRINTERS_BY_KEY: Dict[str, PrinterSpec] = {
    "p2s": PRINTER_P2S,
    "a1m": PRINTER_A1M,
}


# ---------------------------------------------------------------------------
# Declarative Suite / Plate / Part Specifications
# ---------------------------------------------------------------------------

@dataclass
class PartSpec:
    part_id: str
    display_name: str
    source: str                                      # "openscad" | "callable" | "stl"
    scad_path: Optional[Path] = None
    scad_params: Dict[str, Any] = field(default_factory=dict)
    builder: Optional[Callable[[], mf.Manifold]] = None
    builder_params: Dict[str, Any] = field(default_factory=dict)
    stl_path: Optional[Path] = None
    shape_hint: str = "polygon"                      # "circle" | "rect" | "polygon"
    nominal_diameter_mm: Optional[float] = None
    has_maker_mark: bool = False
    maker_mark_width_mm: float = 0.0
    overrides: Dict[str, str] = field(default_factory=dict)


@dataclass
class PlateSpec:
    plate_id: str
    sku_label: str                                   # e.g. "25mm Round Bases"
    short_spec: str                                  # e.g. "Dia 25mm x 3.8mm H"
    parts: List[PartSpec]
    is_paired_set: bool = False                      # True -> pack equal copies of parts[0], parts[1]
    unit_noun: str = "pcs"                           # "pcs" | "pairs"
    filament_color: Optional[str] = None
    gap_override_mm: Optional[float] = None
    plate_overrides: Dict[str, str] = field(default_factory=dict)


@dataclass
class SuiteSpec:
    suite_id: str
    title: str
    subtitle: str
    brand: str                                       # "grimdad" | "cosplaydad"
    filament_color: str
    plates: List[PlateSpec]
    default_wall_loops: int = 2
    default_infill_pct: int = 15
    default_infill_pattern: str = "gyroid"
    max_plate_minutes: Optional[float] = None


@dataclass
class CompiledPart:
    spec: PartSpec
    stl_path: Path
    dims_mm: Tuple[float, float, float]
    xy_hull_pts: np.ndarray                          # Centered (N, 2) convex hull vertices
    xy_polygon: ShpPoly                              # Centered exact 2D XY convex hull polygon
    xy_footprint_area_mm2: float
    is_circular: bool
    effective_diameter_mm: float
    qa_report: Dict[str, Any]
    compile_sec: float = 0.0
    cache_hit: bool = False
    xy_outer_contours: List[np.ndarray] = field(default_factory=list)
    xy_hole_contours: List[np.ndarray] = field(default_factory=list)
    xy_top_recess_contours: List[np.ndarray] = field(default_factory=list)


@dataclass
class PlacedItem:
    part_id: str
    label: str
    stl_path: Path
    cx: float
    cy: float
    rot_deg: float = 0.0
    overrides: Dict[str, str] = field(default_factory=dict)
    color_hex: str = "#2F353B"


@dataclass
class PackedPlate:
    plate_num: int
    plate_id: str
    plate_name: str
    sku_label: str
    short_spec: str
    unit_noun: str
    unit_count: int                                  # copy count (or pair count if paired)
    object_count: int                                # total individual clickable objects
    placements: List[PlacedItem]
    strategy_used: str
    footprint_area_mm2: float
    buffered_coverage_pct: float
    packing_efficiency: float                        # fixed objective 0..1 metric
    math_upper_bound: Optional[int]
    min_clearance_mm: float
    dims_summary: str
    filament_color: str


@dataclass
class SlicerPlateStats:
    plate_num: int
    plate_name: str
    object_count: int
    grams: float
    print_time_min: float
    model_time_min: float
    warning_message: str
    passed: bool


@dataclass
class PackBuildResult:
    suite_id: str
    suite_title: str
    suite_subtitle: str
    brand: str
    printer: PrinterSpec
    output_3mf: Path
    cheat_sheet_png: Optional[Path]
    bom_json_path: Optional[Path]
    bom_md_path: Optional[Path]
    packed_plates: List[PackedPlate]
    slicer_stats: List[SlicerPlateStats]
    plate_audit_report: Dict[str, Any]
    slicer_ok: bool
    preset_verified: bool
    thumbnails_embedded: bool
    total_grams: float
    total_print_time_min: float
    compile_time_sec: float
    pack_time_sec: float
    slice_time_sec: float
    graphic_metrics: Dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# OpenSCAD Discovery & Part Compilation (Content-Hash Cache + Parallelism)
# ---------------------------------------------------------------------------

def find_openscad_exe_robust() -> Path:
    """Resolve OpenSCAD executable via `cosplaydad.config` with `C:\\tools\\OpenSCAD*` fallback."""
    try:
        p = Path(find_openscad_exe())
        if p.exists():
            return p
    except FileNotFoundError:
        pass

    tools_root = Path(r"C:\tools")
    if tools_root.is_dir():
        for pat in ("OpenSCAD*/openscad.com", "OpenSCAD*/openscad.exe"):
            hits = sorted(tools_root.glob(pat), reverse=True)
            if hits:
                return hits[0]

    for cand in (
        Path(r"C:\Program Files\OpenSCAD (Nightly)\openscad.com"),
        Path(r"C:\Program Files\OpenSCAD (Nightly)\openscad.exe"),
        Path(r"C:\Program Files\OpenSCAD\openscad.com"),
        Path(r"C:\Program Files\OpenSCAD\openscad.exe"),
    ):
        if cand.exists():
            return cand
    raise FileNotFoundError("Could not locate openscad.com / openscad.exe on this workstation.")


def _format_scad_define(key: str, val: Any) -> str:
    if isinstance(val, bool):
        return f"{key}={'true' if val else 'false'}"
    if isinstance(val, (int, float)):
        return f"{key}={val}"
    s = str(val).replace("\\", "\\\\").replace('"', '\\"')
    return f'{key}="{s}"'


def _part_cache_key(part: PartSpec) -> str:
    h = hashlib.sha256()
    h.update(part.part_id.encode("utf-8"))
    h.update(part.source.encode("utf-8"))
    if part.source == "openscad" and part.scad_path is not None:
        sp = Path(part.scad_path)
        h.update(str(sp.resolve()).encode("utf-8"))
        if sp.is_file():
            h.update(sp.read_bytes())
        h.update(json.dumps(part.scad_params, sort_keys=True, default=str).encode("utf-8"))
    elif part.source == "callable":
        h.update(json.dumps(part.builder_params, sort_keys=True, default=str).encode("utf-8"))
        h.update(f"mark={part.has_maker_mark}:{part.maker_mark_width_mm}".encode("utf-8"))
        if part.builder is not None:
            fn = getattr(part.builder, "func", part.builder)
            h.update(f"{fn.__module__}.{fn.__qualname__}".encode("utf-8"))
    elif part.source == "stl" and part.stl_path is not None:
        h.update(Path(part.stl_path).read_bytes())
    return h.hexdigest()[:16]


def _analyze_compiled_stl(part: PartSpec, stl_path: Path, compile_sec: float, cache_hit: bool) -> CompiledPart:
    tm = trimesh.load(str(stl_path), force="mesh")
    verts = np.asarray(tm.vertices, dtype=np.float64)
    bmin, bmax = verts.min(axis=0), verts.max(axis=0)
    dims = (float(bmax[0] - bmin[0]), float(bmax[1] - bmin[1]), float(bmax[2] - bmin[2]))
    mid_xy = 0.5 * (bmin[:2] + bmax[:2])
    v2 = verts[:, :2] - mid_xy

    if len(v2) > 4000:
        idx = np.linspace(0, len(v2) - 1, 4000, dtype=int)
        hull = ConvexHull(v2[idx])
        hull_pts = v2[idx][hull.vertices]
    else:
        hull = ConvexHull(v2)
        hull_pts = v2[hull.vertices]
    poly = ShpPoly(hull_pts).buffer(0)
    area = float(poly.area)

    max_r = float(np.max(np.linalg.norm(hull_pts, axis=1)))
    eff_diam = 2.0 * max_r
    is_circ = part.shape_hint == "circle" or (
        abs(dims[0] - dims[1]) <= 0.6
        and abs(area - math.pi * (0.5 * eff_diam) ** 2) / max(area, 1e-6) < 0.04
    )
    if is_circ:
        eff_diam = max(dims[0], dims[1], eff_diam)

    qa = audit_dfam_part(stl_path, name=part.part_id, bed_mm=(256.0, 256.0, 256.0))

    # Extract true 2D cross-section outer + inner-hole silhouettes for realistic Plate-Index graphics
    outer_contours: List[np.ndarray] = []
    hole_contours: List[np.ndarray] = []
    top_recess_contours: List[np.ndarray] = []
    try:
        m_sl = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            )
        )
        z0_b, z1_b = float(bmin[2]), float(bmax[2])
        hz = max(0.2, z1_b - z0_b)
        cs_bot = m_sl.slice(z0_b + min(1.0, 0.22 * hz)).simplify(0.08)
        for pts in cs_bot.to_polygons():
            if len(pts) < 3:
                continue
            p_c = np.asarray(pts, dtype=np.float64) - mid_xy
            signed_a = 0.5 * float(np.sum(p_c[:, 0] * np.roll(p_c[:, 1], -1) - np.roll(p_c[:, 0], -1) * p_c[:, 1]))
            if signed_a > 0.5:
                outer_contours.append(p_c)
            elif signed_a < -0.5:
                hole_contours.append(p_c)

        cs_top = m_sl.slice(z0_b + 0.78 * hz).simplify(0.08)
        for pts in cs_top.to_polygons():
            if len(pts) < 3:
                continue
            p_c = np.asarray(pts, dtype=np.float64) - mid_xy
            signed_a = 0.5 * float(np.sum(p_c[:, 0] * np.roll(p_c[:, 1], -1) - np.roll(p_c[:, 0], -1) * p_c[:, 1]))
            if signed_a < -2.0 and not hole_contours:
                top_recess_contours.append(p_c)
    except Exception:
        pass
    if not outer_contours:
        outer_contours = [hull_pts]

    return CompiledPart(
        spec=part,
        stl_path=stl_path,
        dims_mm=(round(dims[0], 3), round(dims[1], 3), round(dims[2], 3)),
        xy_hull_pts=hull_pts,
        xy_polygon=poly,
        xy_footprint_area_mm2=area,
        is_circular=is_circ,
        effective_diameter_mm=eff_diam,
        qa_report=qa,
        compile_sec=compile_sec,
        cache_hit=cache_hit,
        xy_outer_contours=outer_contours,
        xy_hole_contours=hole_contours,
        xy_top_recess_contours=top_recess_contours,
    )


def compile_part(
    part: PartSpec,
    work_dir: Path,
    *,
    use_cache: bool = True,
    openscad_exe: Optional[Path] = None,
) -> CompiledPart:
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    safe_id = sanitize_bambu_name(part.part_id).replace(" ", "_")

    if use_cache:
        ckey = _part_cache_key(part)
        out_stl = work_dir / f"{safe_id}_{ckey}.stl"
        if out_stl.is_file() and out_stl.stat().st_size > 256:
            return _analyze_compiled_stl(part, out_stl, compile_sec=0.0, cache_hit=True)
    else:
        out_stl = work_dir / f"{safe_id}.stl"

    t0 = time.perf_counter()
    if part.source == "openscad":
        if part.scad_path is None or not Path(part.scad_path).is_file():
            raise FileNotFoundError(f"OpenSCAD source missing for {part.part_id}: {part.scad_path}")
        exe = openscad_exe or find_openscad_exe_robust()
        raw_stl = work_dir / f"{safe_id}_{uuid.uuid4().hex[:8]}_raw.stl"
        cmd = [str(exe), "--backend=manifold", "-o", str(raw_stl)]
        for k, v in part.scad_params.items():
            cmd += ["-D", _format_scad_define(k, v)]
        cmd.append(str(part.scad_path))
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if res.returncode != 0 or not raw_stl.is_file() or raw_stl.stat().st_size < 100:
            raise RuntimeError(
                f"OpenSCAD compile failed for {part.part_id} (rc={res.returncode}):\n{res.stderr[-800:]}"
            )
        tm = trimesh.load(str(raw_stl), force="mesh")
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            )
        )
        tmp_out = work_dir / f"{safe_id}_{uuid.uuid4().hex[:8]}_tmp.stl"
        export_watertight_stl(m, tmp_out, keep_largest_island=True, ground_z=True, center_xy=True)
        shutil.move(str(tmp_out), str(out_stl))
        raw_stl.unlink(missing_ok=True)
    elif part.source == "callable":
        if part.builder is None:
            raise ValueError(f"PartSpec {part.part_id!r} has source='callable' but builder=None")
        m = part.builder()
        if not isinstance(m, mf.Manifold):
            raise TypeError(f"Builder for {part.part_id!r} must return manifold3d.Manifold, got {type(m)}")
        tmp_out = work_dir / f"{safe_id}_{uuid.uuid4().hex[:8]}_tmp.stl"
        export_watertight_stl(m, tmp_out, keep_largest_island=True, ground_z=True, center_xy=True)
        shutil.move(str(tmp_out), str(out_stl))
    elif part.source == "stl":
        if part.stl_path is None or not Path(part.stl_path).is_file():
            raise FileNotFoundError(f"Prebuilt STL missing for {part.part_id}: {part.stl_path}")
        tm = trimesh.load(str(part.stl_path), force="mesh")
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            )
        )
        export_watertight_stl(m, out_stl, keep_largest_island=True, ground_z=True, center_xy=True)
    else:
        raise ValueError(f"Unsupported PartSpec.source={part.source!r}")

    dt = time.perf_counter() - t0
    return _analyze_compiled_stl(part, out_stl, compile_sec=dt, cache_hit=False)


def compile_suite_parts(
    suite: SuiteSpec,
    work_dir: Path,
    *,
    use_cache: bool = True,
    parallel_workers: int = 4,
) -> Dict[str, CompiledPart]:
    unique: Dict[str, PartSpec] = {}
    for pl in suite.plates:
        for p in pl.parts:
            unique[p.part_id] = p

    oscad_exe = None
    if any(p.source == "openscad" for p in unique.values()):
        oscad_exe = find_openscad_exe_robust()

    compiled: Dict[str, CompiledPart] = {}
    if parallel_workers <= 1:
        for pid, pspec in unique.items():
            compiled[pid] = compile_part(pspec, work_dir, use_cache=use_cache, openscad_exe=oscad_exe)
    else:
        with ThreadPoolExecutor(max_workers=parallel_workers) as pool:
            futs = {
                pool.submit(compile_part, pspec, work_dir, use_cache=use_cache, openscad_exe=oscad_exe): pid
                for pid, pspec in unique.items()
            }
            for fut in as_completed(futs):
                pid = futs[fut]
                compiled[pid] = fut.result()
    return compiled


# ---------------------------------------------------------------------------
# Fixed Objective Mathematical Packing Upper Bound & Efficiency Metric
# ---------------------------------------------------------------------------

_EXACT_CIRCLE_SQ_RATIOS: List[Tuple[int, float]] = [
    (1, 1.000000),
    (2, 1.707107),
    (3, 1.931852),
    (4, 2.000000),
    (5, 2.414214),
    (6, 2.638958),
    (7, 2.866025),
    (8, 2.931852),
    (9, 3.000000),
    (10, 3.377203),
    (11, 3.510565),
    (12, 3.577350),
    (13, 3.732051),
    (14, 3.866025),
    (15, 3.931852),
]


def circle_square_math_upper_bound(usable_w: float, usable_d: float, diam: float, gap: float) -> int:
    """Fixed mathematical upper bound on circles of diameter `diam` with `gap` in `usable_w x usable_d`."""
    side = min(usable_w, usable_d)
    d_eff = diam + gap
    L_eff = side + gap
    ratio = L_eff / d_eff
    if ratio < 1.0 - 1e-6:
        return 0
    if ratio < _EXACT_CIRCLE_SQ_RATIOS[-1][1] + 0.05:
        best = 1
        for n, r_min in _EXACT_CIRCLE_SQ_RATIOS:
            if ratio + 1e-6 >= r_min:
                best = n
        return best
    hex_cell = (math.sqrt(3.0) / 2.0) * (d_eff ** 2)
    wall_loss = 0.55 * ratio
    return max(15, int(math.floor(((usable_w + gap) * (usable_d + gap)) / hex_cell - wall_loss)))


def verify_plate_placements(
    placements: Sequence[PlacedItem],
    compiled_parts: Dict[str, CompiledPart],
    printer: PrinterSpec,
    gap_mm: float,
) -> float:
    """
    Strict geometric verifier: asserts EVERY placed object stays strictly inside
    `[margin, bed - margin]` AND every pair has exact 2D edge-to-edge clearance >= gap_mm.
    """
    polys: List[Tuple[str, ShpPoly, bool, float, float, float]] = []
    m = printer.margin_mm
    for item in placements:
        cp = compiled_parts[item.part_id]
        p = cp.xy_polygon
        if abs(item.rot_deg) > 1e-6:
            p = shp_affinity.rotate(p, item.rot_deg, origin=(0.0, 0.0))
        p = shp_affinity.translate(p, xoff=item.cx, yoff=item.cy)
        minx, miny, maxx, maxy = p.bounds
        tol = 0.15
        if minx < m - tol or maxx > printer.bed_w - m + tol or miny < m - tol or maxy > printer.bed_d - m + tol:
            raise AssertionError(
                f"Placement {item.label} out of bed margin [{m}, {printer.bed_w - m}]: "
                f"X=[{minx:.2f}, {maxx:.2f}] Y=[{miny:.2f}, {maxy:.2f}]"
            )
        polys.append((item.label, p, cp.is_circular, item.cx, item.cy, 0.5 * cp.effective_diameter_mm))

    if len(polys) <= 1:
        return gap_mm

    min_clear = 1e9
    for i in range(len(polys)):
        lbl_i, pi, ci, xi, yi, ri = polys[i]
        for j in range(i + 1, len(polys)):
            lbl_j, pj, cj, xj, yj, rj = polys[j]
            if ci and cj:
                d = math.hypot(xi - xj, yi - yj) - (ri + rj)
            else:
                d = float(pi.distance(pj))
            if d < min_clear:
                min_clear = d
            if d < gap_mm - 0.10:
                raise AssertionError(
                    f"Placement overlap/gap violation: {lbl_i} vs {lbl_j} clearance={d:.3f}mm < {gap_mm:.2f}mm"
                )
    return float(min_clear)


# ---------------------------------------------------------------------------
# Smart Dense Plate Packing Engine (Grid / Smart-Hex / L-BFGS-B Optimal)
# ---------------------------------------------------------------------------

def _center_coords_on_bed(
    raw_items: List[Tuple[str, float, float, float]],
    compiled_parts: Dict[str, CompiledPart],
    printer: PrinterSpec,
) -> List[Tuple[str, float, float, float]]:
    if not raw_items:
        return []
    minx, miny, maxx, maxy = 1e9, 1e9, -1e9, -1e9
    for pid, x, y, rot in raw_items:
        p = compiled_parts[pid].xy_polygon
        if abs(rot) > 1e-6:
            p = shp_affinity.rotate(p, rot, origin=(0.0, 0.0))
        bx0, by0, bx1, by1 = p.bounds
        minx = min(minx, x + bx0)
        miny = min(miny, y + by0)
        maxx = max(maxx, x + bx1)
        maxy = max(maxy, y + by1)
    dx = 0.5 * printer.bed_w - 0.5 * (minx + maxx)
    dy = 0.5 * printer.bed_d - 0.5 * (miny + maxy)
    return [(pid, x + dx, y + dy, rot) for pid, x, y, rot in raw_items]


def _circles_valid(pts: Sequence[Tuple[float, float]] | np.ndarray, D: float, gap: float, uw: float, ud: float) -> bool:
    if len(pts) == 0:
        return False
    arr = np.asarray(pts, dtype=np.float64)
    r = 0.5 * D
    if np.any(arr[:, 0] < r - 1e-4) or np.any(arr[:, 0] > uw - r + 1e-4):
        return False
    if np.any(arr[:, 1] < r - 1e-4) or np.any(arr[:, 1] > ud - r + 1e-4):
        return False
    if len(arr) <= 1:
        return True
    diff = arr[:, None, :] - arr[None, :, :]
    dist2 = np.sum(diff * diff, axis=-1)
    np.fill_diagonal(dist2, 1e12)
    min_d = D + gap - 1e-4
    return float(dist2.min()) >= min_d * min_d


def _pack_single_grid(cp: CompiledPart, printer: PrinterSpec, gap: float) -> Tuple[List[Tuple[str, float, float, float]], str]:
    w, h = cp.dims_mm[0], cp.dims_mm[1]
    uw, ud = printer.usable_w, printer.usable_d
    if w > uw + 0.05 or h > ud + 0.05:
        return [], "grid_overflow"
    nx = max(1, int(math.floor((uw + gap) / (w + gap))))
    ny = max(1, int(math.floor((ud + gap) / (h + gap))))
    pts: List[Tuple[str, float, float, float]] = []
    for r in range(ny):
        for c in range(nx):
            pts.append((cp.spec.part_id, c * (w + gap), r * (h + gap), 0.0))
    return _center_coords_on_bed(pts, {cp.spec.part_id: cp}, printer), "grid"


def _circle_smart_hex_local(D: float, gap: float, uw: float, ud: float) -> Tuple[List[Tuple[float, float]], str]:
    """Local usable-box [0..uw, 0..ud] analytical multi-strategy circle packer."""
    r = 0.5 * D
    pitch = D + gap
    best_pts: List[Tuple[float, float]] = []
    best_name = "grid"

    def _consider(cand: List[Tuple[float, float]], name: str) -> None:
        nonlocal best_pts, best_name
        if len(cand) > len(best_pts) and _circles_valid(cand, D, gap, uw, ud):
            best_pts = cand
            best_name = name

    # 1. Rectilinear Grid
    nx = max(0, int(math.floor((uw + gap) / pitch)))
    ny = max(0, int(math.floor((ud + gap) / pitch)))
    if nx > 0 and ny > 0:
        _consider([(r + c * pitch, r + row * pitch) for row in range(ny) for c in range(nx)], "grid")

    # 2. Standard Hexagonal (H & V)
    dy_std = pitch * math.sqrt(3.0) * 0.5
    for swap, sfx in ((False, "h"), (True, "v")):
        bw, bh = (ud, uw) if swap else (uw, ud)
        if D > bw + 1e-4 or D > bh + 1e-4:
            continue
        n_rows = 1 + max(0, int(math.floor((bh - D + 1e-6) / dy_std)))
        n_even = max(0, int(math.floor((bw + gap + 1e-6) / pitch)))
        n_odd = max(0, int(math.floor((bw - 0.5 * pitch + gap + 1e-6) / pitch)))
        for start_odd in (False, True):
            pts = []
            for row in range(n_rows):
                y = r + row * dy_std
                is_shifted = (row % 2 == 1) if not start_odd else (row % 2 == 0)
                cnt = n_odd if is_shifted else n_even
                x0 = r + (0.5 * pitch if is_shifted else 0.0)
                for c in range(cnt):
                    x = x0 + c * pitch
                    pts.append((y, x) if swap else (x, y))
            _consider(pts, f"hex_{sfx}")

    # 3. Adaptive Stretched-Row Variable-Pitch Hex (H & V)
    for swap, sfx in ((False, "h"), (True, "v")):
        bw, bh = (ud, uw) if swap else (uw, ud)
        k_max = int(math.floor((bw + gap + 1e-6) / pitch))
        for k in range(2, k_max + 1):
            px_max = min((bw - D) / float(k - 1), 1.98 * pitch)
            if px_max >= pitch - 1e-6:
                for alpha in np.linspace(0.0, 1.0, 21):
                    px = pitch + alpha * (px_max - pitch)
                    half_px = 0.5 * px
                    if half_px >= pitch - 1e-4:
                        continue
                    dy = math.sqrt(max(0.0, pitch * pitch - half_px * half_px))
                    if dy < 1e-3:
                        continue
                    n_rows = 1 + max(0, int(math.floor((bh - D + 1e-6) / dy)))
                    for start_short in (False, True):
                        pts = []
                        for row in range(n_rows):
                            y = r + row * dy
                            is_short = (row % 2 == 1) if not start_short else (row % 2 == 0)
                            cnt = (k - 1) if is_short else k
                            x0 = r + (half_px if is_short else 0.0)
                            for c in range(cnt):
                                x = x0 + c * px
                                pts.append((y, x) if swap else (x, y))
                        _consider(pts, f"stretched_hex_{sfx}")

            max_shift = bw - D - (k - 1) * pitch
            if max_shift >= 0.5 * pitch - 1e-6:
                s_cap = min(max_shift, 0.98 * pitch)
                px = pitch
                for s in np.linspace(0.5 * pitch, max(0.5 * pitch, s_cap), 15):
                    dx_eff = min(s, px - s)
                    if dx_eff <= 0.0:
                        continue
                    dy = math.sqrt(max(0.0, pitch * pitch - dx_eff * dx_eff))
                    n_rows = 1 + max(0, int(math.floor((bh - D + 1e-6) / dy)))
                    pts = []
                    for row in range(n_rows):
                        y = r + row * dy
                        x0 = r + (s if row % 2 == 1 else 0.0)
                        for c in range(k):
                            x = x0 + c * px
                            pts.append((y, x) if swap else (x, y))
                    _consider(pts, f"shifted_hex_{sfx}")

    # 4. Quincunx (4 corners + center)
    if 2.0 * D + gap <= uw + 1e-4 and 2.0 * D + gap <= ud + 1e-4:
        _consider([(r, r), (uw - r, r), (r, ud - r), (uw - r, ud - r), (0.5 * uw, 0.5 * ud)], "quincunx")

    return best_pts, best_name


def _pack_circle_smart_hex(cp: CompiledPart, printer: PrinterSpec, gap: float) -> Tuple[List[Tuple[str, float, float, float]], str]:
    pts, name = _circle_smart_hex_local(cp.effective_diameter_mm, gap, printer.usable_w, printer.usable_d)
    raw = [(cp.spec.part_id, x, y, 0.0) for x, y in pts]
    return _center_coords_on_bed(raw, {cp.spec.part_id: cp}, printer), name


def _pack_circle_lbfgs_optimal(cp: CompiledPart, printer: PrinterSpec, gap: float) -> Tuple[List[Tuple[str, float, float, float]], str]:
    """
    R2 Architectural Upgrade: Hybrid Analytical + Voronoi-Void + 3-Stage Inflation-Continuation
    L-BFGS-B Soft-Sphere Circle Optimizer.
    Starts from the best analytical `smart_hex` solution and iteratively attempts N = len + 1..bound
    using exact analytical vectorized pairwise soft-sphere energy gradients until convergence!
    """
    D = cp.effective_diameter_mm
    r = 0.5 * D
    uw, ud = printer.usable_w, printer.usable_d
    base_pts, base_name = _circle_smart_hex_local(D, gap, uw, ud)
    n_bound = circle_square_math_upper_bound(uw, ud, D, gap)
    if len(base_pts) >= n_bound or len(base_pts) == 0:
        raw = [(cp.spec.part_id, x, y, 0.0) for x, y in base_pts]
        return _center_coords_on_bed(raw, {cp.spec.part_id: cp}, printer), base_name

    d_target = D + gap + 0.03  # tiny buffer so 3-decimal rounding keeps clearance >= gap

    def _solve_stage(pts0: np.ndarray, d_cur: float, bounds: list, iu: np.ndarray, ju: np.ndarray, maxiter: int):
        N = len(pts0)

        def fg(z: np.ndarray):
            pts = z.reshape(N, 2)
            dx = pts[iu, 0] - pts[ju, 0]
            dy = pts[iu, 1] - pts[ju, 1]
            dist = np.sqrt(dx * dx + dy * dy + 1e-12)
            ov = d_cur - dist
            mask = ov > 0.0
            if not np.any(mask):
                return 0.0, np.zeros_like(z)
            ov_m = ov[mask]
            energy = float(np.sum(ov_m * ov_m))
            coeff = -2.0 * ov_m / dist[mask]
            gx = np.zeros(N, dtype=np.float64)
            gy = np.zeros(N, dtype=np.float64)
            im, jm = iu[mask], ju[mask]
            fx = coeff * dx[mask]
            fy = coeff * dy[mask]
            np.add.at(gx, im, fx)
            np.add.at(gx, jm, -fx)
            np.add.at(gy, im, fy)
            np.add.at(gy, jm, -fy)
            g = np.empty_like(z)
            g[0::2] = gx
            g[1::2] = gy
            return energy, g

        res = minimize(
            fg,
            pts0.ravel(),
            method="L-BFGS-B",
            jac=True,
            bounds=bounds,
            options={"maxiter": maxiter, "ftol": 1e-14, "gtol": 1e-10},
        )
        return res.x.reshape(N, 2), float(res.fun)

    def _insert_voronoi_void(pts: np.ndarray) -> np.ndarray:
        gx = np.linspace(r, uw - r, 24)
        gy = np.linspace(r, ud - r, 24)
        xx, yy = np.meshgrid(gx, gy)
        cands = np.column_stack([xx.ravel(), yy.ravel()])
        d2 = np.sum((cands[:, None, :] - pts[None, :, :]) ** 2, axis=-1)
        idx = int(np.argmax(d2.min(axis=1)))
        return np.vstack([pts, cands[idx : idx + 1]])

    best_arr = np.asarray(base_pts, dtype=np.float64)
    best_name = base_name
    n_trials = 28 if len(best_arr) <= 45 else 18

    def _tilted_hex_seed(N: int, angle_deg: float, rng_s: np.random.Generator) -> np.ndarray:
        """Generate N points from a rotated triangular lattice clipped inside [r, uw-r] x [r, ud-r]."""
        ang = math.radians(angle_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        step = max(D * 0.72, math.sqrt((uw * ud) / max(1.0, N * 0.90)))
        pts_l = []
        span = int(math.ceil(max(uw, ud) / max(step, 1.0))) + 4
        cx0, cy0 = 0.5 * uw, 0.5 * ud
        for rr in range(-span, span + 1):
            for cc in range(-span, span + 1):
                u = (cc + (0.5 if rr % 2 else 0.0)) * step
                v = rr * step * 0.8660254
                x = cx0 + u * ca - v * sa
                y = cy0 + u * sa + v * ca
                if r <= x <= uw - r and r <= y <= ud - r:
                    pts_l.append((math.hypot(x - cx0, y - cy0), x, y))
        pts_l.sort(key=lambda t: t[0])
        chosen = [[x, y] for _, x, y in pts_l[:N]]
        while len(chosen) < N:
            chosen.append([float(rng_s.uniform(r, uw - r)), float(rng_s.uniform(r, ud - r))])
        arr_t = np.array(chosen, dtype=np.float64)
        arr_t += rng_s.uniform(-0.10 * D, 0.10 * D, size=arr_t.shape)
        return arr_t

    while len(best_arr) < n_bound:
        N = len(best_arr) + 1
        bounds = [(r, uw - r), (r, ud - r)] * N
        iu, ju = np.triu_indices(N, k=1)
        found: Optional[np.ndarray] = None

        for trial in range(n_trials):
            rng = np.random.default_rng(7331 + N * 97 + trial)
            if trial < 6:
                p0 = _insert_voronoi_void(best_arr)
                if trial > 0:
                    p0 = p0 + rng.uniform(-0.16 * D, 0.16 * D, size=p0.shape)
            elif trial < 12:
                # Tilted triangular lattice domains (15, 22.5, 30, 37.5, 45, 60 deg)
                tilts = (15.0, 22.5, 30.0, 37.5, 45.0, 60.0)
                p0 = _tilted_hex_seed(N, tilts[trial - 6], rng)
            elif trial < 18:
                cols = max(2, int(round(math.sqrt(N * (1.14 if trial % 2 == 0 else 1.0)))))
                rows = int(math.ceil(N / cols))
                xs = np.linspace(r, uw - r, cols)
                ys = np.linspace(r, ud - r, rows)
                pts_l = []
                for rr in range(rows):
                    sh = 0.5 * (xs[1] - xs[0]) if (rr % 2 == 1 and cols > 1 and trial % 2 == 0) else 0.0
                    for cc in range(cols):
                        if len(pts_l) < N:
                            pts_l.append([min(uw - r, xs[cc] + sh * 0.55), ys[rr]])
                p0 = np.array(pts_l, dtype=np.float64) + rng.uniform(-0.18 * D, 0.18 * D, size=(N, 2))
            elif trial == 18:
                idx_a = np.arange(N) + 0.5
                ang = idx_a * 2.399963229728653
                rad = np.sqrt(idx_a / N) * (0.48 * min(uw, ud) - r)
                p0 = np.column_stack([0.5 * uw + rad * np.cos(ang), 0.5 * ud + rad * np.sin(ang)])
            else:
                p0 = np.column_stack([rng.uniform(r, uw - r, size=N), rng.uniform(r, ud - r, size=N)])

            p0[:, 0] = np.clip(p0[:, 0], r, uw - r)
            p0[:, 1] = np.clip(p0[:, 1], r, ud - r)

            if trial % 2 == 0:
                # 3-stage diameter inflation continuation (avoids jammed glass local minima!)
                p, _ = _solve_stage(p0, 0.85 * d_target, bounds, iu, ju, 80)
                p, _ = _solve_stage(p, 0.94 * d_target, bounds, iu, ju, 120)
                p, f = _solve_stage(p, 1.00 * d_target, bounds, iu, ju, 360)
            else:
                p, f = _solve_stage(p0, 1.00 * d_target, bounds, iu, ju, 420)

            if f < 1e-7 and _circles_valid(p, D, gap, uw, ud):
                # Gentle clearance polishing for clean, even visual spacing
                p_pol, _ = _solve_stage(p, d_target + 0.12, bounds, iu, ju, 40)
                found = p_pol if _circles_valid(p_pol, D, gap, uw, ud) else p
                break

        if found is not None:
            best_arr = found
            best_name = "lbfgs_optimal"
        else:
            break

    # Sort neatly by row-bands for crisp human-readable numbering in Bambu Studio
    order = np.lexsort((best_arr[:, 0], np.round(best_arr[:, 1] / max(D * 0.6, 1.0))))
    best_arr = best_arr[order]
    raw = [(cp.spec.part_id, float(x), float(y), 0.0) for x, y in best_arr]
    return _center_coords_on_bed(raw, {cp.spec.part_id: cp}, printer), best_name


def _two_zone_mixed_orientation_slots(
    slot_w: float,
    slot_h: float,
    uw: float,
    ud: float,
    gap: float,
) -> Tuple[List[Tuple[float, float, float]], str]:
    best_slots: List[Tuple[float, float, float]] = []
    best_name = "grid_0"

    def _grid_in_box(x0: float, y0: float, bw: float, bh: float, w: float, h: float, rot: float) -> List[Tuple[float, float, float]]:
        if w > bw + 1e-4 or h > bh + 1e-4:
            return []
        nx = int(math.floor((bw + gap + 1e-6) / (w + gap)))
        ny = int(math.floor((bh + gap + 1e-6) / (h + gap)))
        out = []
        for r in range(ny):
            for c in range(nx):
                out.append((x0 + 0.5 * w + c * (w + gap), y0 + 0.5 * h + r * (h + gap), rot))
        return out

    def _try(slots: List[Tuple[float, float, float]], name: str) -> None:
        nonlocal best_slots, best_name
        if len(slots) > len(best_slots):
            best_slots = slots
            best_name = name

    _try(_grid_in_box(0.0, 0.0, uw, ud, slot_w, slot_h, 0.0), "grid_0")
    _try(_grid_in_box(0.0, 0.0, uw, ud, slot_h, slot_w, 90.0), "grid_90")

    for (w1, h1, r1, w2, h2, r2, tag) in (
        (slot_w, slot_h, 0.0, slot_h, slot_w, 90.0, "guillotine_h_0_90"),
        (slot_h, slot_w, 90.0, slot_w, slot_h, 0.0, "guillotine_h_90_0"),
    ):
        max_r1 = int(math.floor((ud + gap + 1e-6) / (h1 + gap)))
        for k in range(1, max_r1 + 1):
            used_h = k * h1 + (k - 1) * gap
            rem_h = ud - used_h - gap
            s1 = _grid_in_box(0.0, 0.0, uw, used_h + 1e-4, w1, h1, r1)
            s2 = _grid_in_box(0.0, used_h + gap, uw, rem_h, w2, h2, r2) if rem_h >= h2 - 1e-4 else []
            _try(s1 + s2, tag if s2 else f"grid_{int(r1)}")

    for (w1, h1, r1, w2, h2, r2, tag) in (
        (slot_w, slot_h, 0.0, slot_h, slot_w, 90.0, "guillotine_v_0_90"),
        (slot_h, slot_w, 90.0, slot_w, slot_h, 0.0, "guillotine_v_90_0"),
    ):
        max_c1 = int(math.floor((uw + gap + 1e-6) / (w1 + gap)))
        for k in range(1, max_c1 + 1):
            used_w = k * w1 + (k - 1) * gap
            rem_w = uw - used_w - gap
            s1 = _grid_in_box(0.0, 0.0, used_w + 1e-4, ud, w1, h1, r1)
            s2 = _grid_in_box(used_w + gap, 0.0, rem_w, ud, w2, h2, r2) if rem_w >= w2 - 1e-4 else []
            _try(s1 + s2, tag if s2 else f"grid_{int(r1)}")

    return best_slots, best_name


def _pack_single_polygon_smart(
    cp: CompiledPart,
    printer: PrinterSpec,
    gap: float,
    *,
    try_arch_interlock: bool = False,
) -> Tuple[List[Tuple[str, float, float, float]], str]:
    w, h = cp.dims_mm[0], cp.dims_mm[1]
    uw, ud = printer.usable_w, printer.usable_d
    slots, strat = _two_zone_mixed_orientation_slots(w, h, uw, ud, gap)
    best_items = [(cp.spec.part_id, x, y, rot) for x, y, rot in slots]
    best_strat = strat

    if try_arch_interlock:
        # Test staggered 0/180-deg arch-to-arch paired columns with exact alternating (dx_arch, dx_back) pitch!
        p0 = cp.xy_polygon
        for rot_base, (bw_dir, bh_dir) in ((0.0, (w, h)), (90.0, (h, w))):
            pa = shp_affinity.rotate(p0, rot_base, origin=(0.0, 0.0))
            pb = shp_affinity.rotate(p0, (rot_base + 180.0) % 360.0, origin=(0.0, 0.0))
            py = bh_dir + gap
            half_y = 0.5 * py

            def _min_pitch_x(p_left: ShpPoly, p_right: ShpPoly, y_off: float) -> float:
                lo, hi = 0.35 * bw_dir, bw_dir + gap + 0.1
                for _ in range(18):
                    mid = 0.5 * (lo + hi)
                    pr_up = shp_affinity.translate(p_right, xoff=mid, yoff=y_off)
                    pr_dn = shp_affinity.translate(p_right, xoff=mid, yoff=-y_off)
                    if min(p_left.distance(pr_up), p_left.distance(pr_dn)) >= gap + 0.08:
                        hi = mid
                    else:
                        lo = mid
                return hi

            dx_ab = _min_pitch_x(pa, pb, half_y)
            dx_ba = _min_pitch_x(pb, pa, half_y)
            if min(dx_ab, dx_ba) < bw_dir + gap - 0.5:
                for start_flip in (False, True):
                    cand = []
                    col_x = 0.5 * bw_dir
                    c_idx = 0
                    while col_x + 0.5 * bw_dir <= uw + 1e-4:
                        is_b = (c_idx % 2 == 1) if not start_flip else (c_idx % 2 == 0)
                        rot_c = (rot_base + 180.0) % 360.0 if is_b else rot_base
                        y_cur = 0.5 * bh_dir + (half_y if (c_idx % 2 == 1) else 0.0)
                        while y_cur + 0.5 * bh_dir <= ud + 1e-4:
                            cand.append((cp.spec.part_id, col_x, y_cur, rot_c))
                            y_cur += py
                        step_x = dx_ba if is_b else dx_ab
                        col_x += step_x
                        c_idx += 1
                    if len(cand) > len(best_items):
                        # Exact pre-acceptance Shapely clearance check across entire layout
                        c_polys = [
                            shp_affinity.translate(
                                shp_affinity.rotate(p0, rot_c, origin=(0.0, 0.0)), xoff=cx, yoff=cy
                            )
                            for _, cx, cy, rot_c in cand
                        ]
                        ok = True
                        for i in range(len(c_polys)):
                            for j in range(i + 1, len(c_polys)):
                                if c_polys[i].distance(c_polys[j]) < gap - 0.02:
                                    ok = False
                                    break
                            if not ok:
                                break
                        if ok:
                            best_items = cand
                            best_strat = f"arch_interlock_{int(rot_base)}"

    return _center_coords_on_bed(best_items, {cp.spec.part_id: cp}, printer), best_strat


def _pack_paired_grid(
    cp_a: CompiledPart,
    cp_b: CompiledPart,
    printer: PrinterSpec,
    gap: float,
) -> Tuple[List[Tuple[str, float, float, float]], str]:
    wa, ha = cp_a.dims_mm[0], cp_a.dims_mm[1]
    wb, hb = cp_b.dims_mm[0], cp_b.dims_mm[1]
    uw, ud = printer.usable_w, printer.usable_d

    cell_w1, cell_h1 = wa + gap + wb, max(ha, hb)
    nx1 = int(math.floor((uw + gap) / (cell_w1 + gap))) if cell_w1 <= uw + 0.05 and cell_h1 <= ud + 0.05 else 0
    ny1 = int(math.floor((ud + gap) / (cell_h1 + gap))) if nx1 > 0 else 0
    n1 = nx1 * ny1

    cell_w2, cell_h2 = max(wa, wb), ha + gap + hb
    nx2 = int(math.floor((uw + gap) / (cell_w2 + gap))) if cell_w2 <= uw + 0.05 and cell_h2 <= ud + 0.05 else 0
    ny2 = int(math.floor((ud + gap) / (cell_h2 + gap))) if nx2 > 0 else 0
    n2 = nx2 * ny2

    pts: List[Tuple[str, float, float, float]] = []
    if n1 >= n2 and n1 > 0:
        for r in range(ny1):
            for c in range(nx1):
                x0 = c * (cell_w1 + gap)
                y0 = r * (cell_h1 + gap)
                pts.append((cp_a.spec.part_id, x0 + 0.5 * wa, y0 + 0.5 * cell_h1, 0.0))
                pts.append((cp_b.spec.part_id, x0 + wa + gap + 0.5 * wb, y0 + 0.5 * cell_h1, 0.0))
    elif n2 > 0:
        for r in range(ny2):
            for c in range(nx2):
                x0 = c * (cell_w2 + gap)
                y0 = r * (cell_h2 + gap)
                pts.append((cp_a.spec.part_id, x0 + 0.5 * cell_w2, y0 + 0.5 * ha, 0.0))
                pts.append((cp_b.spec.part_id, x0 + 0.5 * cell_w2, y0 + ha + gap + 0.5 * hb, 0.0))
    return _center_coords_on_bed(pts, {cp_a.spec.part_id: cp_a, cp_b.spec.part_id: cp_b}, printer), "paired_grid"


def _pack_paired_smart(
    cp_a: CompiledPart,
    cp_b: CompiledPart,
    printer: PrinterSpec,
    gap: float,
) -> Tuple[List[Tuple[str, float, float, float]], str]:
    uw, ud = printer.usable_w, printer.usable_d
    sw = max(cp_a.dims_mm[0], cp_b.dims_mm[0])
    sh = max(cp_a.dims_mm[1], cp_b.dims_mm[1])
    uni_slots, uni_strat = _two_zone_mixed_orientation_slots(sw, sh, uw, ud, gap)
    n_pairs_uni = len(uni_slots) // 2

    best_items: List[Tuple[str, float, float, float]] = []
    best_strat = "paired_grid"
    if n_pairs_uni > 0:
        used = uni_slots[: 2 * n_pairs_uni]
        for idx, (cx, cy, rot) in enumerate(used):
            pid = cp_a.spec.part_id if idx % 2 == 0 else cp_b.spec.part_id
            best_items.append((pid, cx, cy, rot))
        best_strat = f"unified_pair_{uni_strat}"

    wa, ha = cp_a.dims_mm[0], cp_a.dims_mm[1]
    wb, hb = cp_b.dims_mm[0], cp_b.dims_mm[1]
    for mode, cw, ch in (("hpair", wa + gap + wb, max(ha, hb)), ("vpair", max(wa, wb), ha + gap + hb)):
        c_slots, c_strat = _two_zone_mixed_orientation_slots(cw, ch, uw, ud, gap)
        if len(c_slots) > len(best_items) // 2:
            pts = []
            for cx, cy, rot in c_slots:
                if mode == "hpair":
                    dx_a, dy_a = -0.5 * cw + 0.5 * wa, 0.0
                    dx_b, dy_b = -0.5 * cw + wa + gap + 0.5 * wb, 0.0
                else:
                    dx_a, dy_a = 0.0, -0.5 * ch + 0.5 * ha
                    dx_b, dy_b = 0.0, -0.5 * ch + ha + gap + 0.5 * hb
                rad = math.radians(rot)
                cr, sr = math.cos(rad), math.sin(rad)
                pts.append((cp_a.spec.part_id, cx + dx_a * cr - dy_a * sr, cy + dx_a * sr + dy_a * cr, rot))
                pts.append((cp_b.spec.part_id, cx + dx_b * cr - dy_b * sr, cy + dx_b * sr + dy_b * cr, rot))
            best_items = pts
            best_strat = f"{mode}_{c_strat}"

    g_items, g_strat = _pack_paired_grid(cp_a, cp_b, printer, gap)
    if len(g_items) > len(best_items):
        return g_items, g_strat

    return _center_coords_on_bed(best_items, {cp_a.spec.part_id: cp_a, cp_b.spec.part_id: cp_b}, printer), best_strat


def _estimate_unit_print_minutes(parts: Sequence[CompiledPart], printer: PrinterSpec) -> float:
    """Empirical Bambu 0.20mm Standard print-time estimator (min/unit) for optional time-balanced mode."""
    speed_scale = 1.48 if printer.key == "a1m" else 1.0
    total = 0.0
    for cp in parts:
        vol_cm3 = float(cp.qa_report.get("volume_cm3", 1.0))
        perim_mm = float(cp.xy_polygon.length)
        layers = max(1.0, cp.dims_mm[2] / 0.20)
        # Empirically calibrated against Bambu P2S/A1M real slicer outputs
        total += (1.15 * vol_cm3 + 0.00055 * perim_mm * layers) * speed_scale
    return max(0.8, total)


def pack_plate(
    plate_num: int,
    plate_spec: PlateSpec,
    compiled_parts: Dict[str, CompiledPart],
    printer: PrinterSpec,
    default_color: str,
    *,
    strategy: str = "optimal",
    max_plate_minutes: Optional[float] = None,
) -> PackedPlate:
    """Pack a PlateSpec onto `printer` using the selected strategy and verify zero collisions."""
    gap = float(plate_spec.gap_override_mm if plate_spec.gap_override_mm is not None else printer.gap_mm)
    color = plate_spec.filament_color or default_color

    if plate_spec.is_paired_set:
        if len(plate_spec.parts) != 2:
            raise ValueError(f"Paired plate {plate_spec.plate_id!r} expects exactly 2 PartSpecs.")
        cp_a = compiled_parts[plate_spec.parts[0].part_id]
        cp_b = compiled_parts[plate_spec.parts[1].part_id]
        if strategy == "grid":
            raw_pts, strat_used = _pack_paired_grid(cp_a, cp_b, printer, gap)
        else:
            raw_pts, strat_used = _pack_paired_smart(cp_a, cp_b, printer, gap)
        unit_count = len(raw_pts) // 2
        dims_summary = (
            f"{cp_a.dims_mm[0]:.1f}x{cp_a.dims_mm[1]:.1f} + {cp_b.dims_mm[0]:.1f}x{cp_b.dims_mm[1]:.1f} mm"
        )
        math_bound = None
        unit_parts = [cp_a, cp_b]
    else:
        cp = compiled_parts[plate_spec.parts[0].part_id]
        if strategy == "grid":
            raw_pts, strat_used = _pack_single_grid(cp, printer, gap)
        elif cp.is_circular:
            if strategy == "optimal":
                raw_pts, strat_used = _pack_circle_lbfgs_optimal(cp, printer, gap)
            else:
                raw_pts, strat_used = _pack_circle_smart_hex(cp, printer, gap)
        else:
            raw_pts, strat_used = _pack_single_polygon_smart(
                cp, printer, gap, try_arch_interlock=(strategy == "optimal")
            )
        unit_count = len(raw_pts)
        if cp.is_circular:
            dims_summary = f"{cp.effective_diameter_mm:.1f} mm dia x {cp.dims_mm[2]:.1f} mm H"
            math_bound = circle_square_math_upper_bound(printer.usable_w, printer.usable_d, cp.effective_diameter_mm, gap)
        else:
            dims_summary = f"{cp.dims_mm[0]:.1f} x {cp.dims_mm[1]:.1f} x {cp.dims_mm[2]:.1f} mm"
            math_bound = None
        unit_parts = [cp]

    # Optional per-plate print-time cap (e.g. Bambu Handy 2-hour balanced profile mode)
    if max_plate_minutes is not None and max_plate_minutes > 0 and unit_count > 1:
        prep_min = 7.0 if printer.key == "p2s" else 6.0
        est_u = _estimate_unit_print_minutes(unit_parts, printer)
        cap_units = max(1, int(math.floor(max(1.0, max_plate_minutes - prep_min) / est_u)))
        if cap_units < unit_count:
            if plate_spec.is_paired_set:
                raw_pts = raw_pts[: 2 * cap_units]
            else:
                raw_pts = raw_pts[:cap_units]
            raw_pts = _center_coords_on_bed(raw_pts, compiled_parts, printer)
            unit_count = cap_units
            strat_used = f"{strat_used}_timecap"

    if not raw_pts:
        raise RuntimeError(f"Could not place any copies of {plate_spec.plate_id} onto {printer.key}!")

    counters: Dict[str, int] = {}
    placements: List[PlacedItem] = []
    for pid, cx, cy, rot in raw_pts:
        counters[pid] = counters.get(pid, 0) + 1
        cp = compiled_parts[pid]
        ov = dict(plate_spec.plate_overrides)
        ov.update(cp.spec.overrides)
        lbl = sanitize_bambu_name(f"{pid}_{counters[pid]:02d}")
        placements.append(
            PlacedItem(
                part_id=pid,
                label=lbl,
                stl_path=cp.stl_path,
                cx=round(cx, 3),
                cy=round(cy, 3),
                rot_deg=round(rot, 3),
                overrides=ov,
                color_hex=color,
            )
        )

    min_clear = verify_plate_placements(placements, compiled_parts, printer, gap)

    hull_area = sum(compiled_parts[it.part_id].xy_footprint_area_mm2 for it in placements)
    buf_area = sum(float(compiled_parts[it.part_id].xy_polygon.buffer(0.5 * gap).area) for it in placements)
    usable_exp_area = (printer.usable_w + gap) * (printer.usable_d + gap)
    buf_cov_pct = min(100.0, 100.0 * buf_area / usable_exp_area)

    if math_bound is not None and math_bound > 0:
        eff = min(1.0, float(unit_count) / float(math_bound))
    else:
        eff = min(1.0, (buf_cov_pct / 100.0) / 0.80)

    count_tag = f"{unit_count}x" if plate_spec.unit_noun == "pcs" else f"{unit_count} Pairs"
    plate_name = sanitize_bambu_name(f"Plate {plate_num:02d} - {count_tag} {plate_spec.sku_label}")

    return PackedPlate(
        plate_num=plate_num,
        plate_id=plate_spec.plate_id,
        plate_name=plate_name,
        sku_label=plate_spec.sku_label,
        short_spec=plate_spec.short_spec,
        unit_noun=plate_spec.unit_noun,
        unit_count=unit_count,
        object_count=len(placements),
        placements=placements,
        strategy_used=strat_used,
        footprint_area_mm2=round(hull_area, 1),
        buffered_coverage_pct=round(buf_cov_pct, 2),
        packing_efficiency=round(eff, 4),
        math_upper_bound=math_bound,
        min_clearance_mm=round(min_clear, 3),
        dims_summary=dims_summary,
        filament_color=color,
    )


# ---------------------------------------------------------------------------
# Fast Shaded 3D Isometric Bambu Plate Thumbnail Renderer (512x512 + 128x128)
# ---------------------------------------------------------------------------

def render_isometric_plate_thumbnail(
    packed_plate: PackedPlate,
    compiled_parts: Dict[str, CompiledPart],
    printer: PrinterSpec,
    *,
    size: int = 512,
    base_rgb: Tuple[int, int, int] = (72, 206, 174),
) -> Image.Image:
    bed_mm = printer.bed_w
    img = Image.new("RGBA", (size, size), (16, 22, 32, 255))
    draw = ImageDraw.Draw(img)

    elev = np.deg2rad(54.0)
    azim = np.deg2rad(-35.0)
    ca, sa = float(np.cos(azim)), float(np.sin(azim))
    ce, se = float(np.cos(elev)), float(np.sin(elev))

    def project(pts: np.ndarray):
        x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
        xr = x * ca - y * sa
        yr = x * sa + y * ca
        u = xr
        v = -(yr * se + z * ce)
        depth = -yr * ce + z * se
        return u, v, depth

    half = 0.5 * bed_mm
    bed_corners = np.array([[-half, -half, 0.0], [half, -half, 0.0], [half, half, 0.0], [-half, half, 0.0]])
    cu, cv, _ = project(bed_corners)
    scale = (size * 0.82) / max(float(cu.max() - cu.min()), 1.0)
    cx_px, cy_px = size * 0.50, size * 0.54

    def to_px(u, v):
        return (cx_px + float(u) * scale, cy_px + float(v) * scale)

    poly = [to_px(cu[i], cv[i]) for i in range(4)]
    draw.polygon(poly, fill=(30, 36, 46, 255), outline=(88, 102, 122, 255))

    step = 30.0 if bed_mm <= 185.0 else 32.0
    for g in np.arange(-half + step, half, step):
        u1, v1, _ = project(np.array([[g, -half, 0.0], [g, half, 0.0]]))
        draw.line([to_px(u1[0], v1[0]), to_px(u1[1], v1[1])], fill=(44, 52, 66, 255), width=1)
        u2, v2, _ = project(np.array([[-half, g, 0.0], [half, g, 0.0]]))
        draw.line([to_px(u2[0], v2[0]), to_px(u2[1], v2[1])], fill=(44, 52, 66, 255), width=1)

    fu, fv, _ = project(np.array([[-half * 0.42, -half, 0.0], [half * 0.42, -half, 0.0]]))
    draw.line([to_px(fu[0], fv[0]), to_px(fu[1], fv[1])], fill=(0, 186, 86, 255), width=3)

    order_items = sorted(
        packed_plate.placements,
        key=lambda it: -((it.cx - half) * sa + (it.cy - half) * ca),
    )
    top_col = (min(255, int(base_rgb[0] * 1.08)), min(255, int(base_rgb[1] * 1.08)), min(255, int(base_rgb[2] * 1.08)), 255)
    side_col = (int(base_rgb[0] * 0.58), int(base_rgb[1] * 0.58), int(base_rgb[2] * 0.58), 255)
    edge_col = (min(255, int(base_rgb[0] * 1.25)), min(255, int(base_rgb[1] * 1.25)), min(255, int(base_rgb[2] * 1.25)), 255)

    for it in order_items:
        cp = compiled_parts[it.part_id]
        pts2 = cp.xy_hull_pts
        if abs(it.rot_deg) > 1e-6:
            rad = math.radians(it.rot_deg)
            cr, sr = math.cos(rad), math.sin(rad)
            pts2 = pts2 @ np.array([[cr, -sr], [sr, cr]]).T
        wx = pts2[:, 0] + (it.cx - half)
        wy = pts2[:, 1] + (it.cy - half)
        h_z = cp.dims_mm[2]

        bot3 = np.column_stack([wx, wy, np.zeros(len(wx))])
        top3 = np.column_stack([wx, wy, np.full(len(wx), h_z)])
        bu, bv, _ = project(bot3)
        tu, tv, _ = project(top3)
        b_px = [to_px(bu[i], bv[i]) for i in range(len(wx))]
        t_px = [to_px(tu[i], tv[i]) for i in range(len(wx))]

        draw.polygon(b_px, fill=(14, 17, 22, 200))
        n_v = len(wx)
        for i in range(n_v):
            j = (i + 1) % n_v
            draw.polygon([b_px[i], b_px[j], t_px[j], t_px[i]], fill=side_col)
        draw.polygon(t_px, fill=top_col, outline=edge_col)

    return img


def _inject_plate_thumbs_into_3mf(
    path_3mf: Path,
    packed_plates: Sequence[PackedPlate],
    compiled_parts: Dict[str, CompiledPart],
    printer: PrinterSpec,
    brand: str,
) -> None:
    base_rgb = (68, 198, 242) if brand == "grimdad" else (58, 212, 168)
    png_map: Dict[str, bytes] = {}
    for pl in packed_plates:
        im = render_isometric_plate_thumbnail(pl, compiled_parts, printer, size=512, base_rgb=base_rgb)
        b_full = io.BytesIO()
        im.save(b_full, format="PNG", optimize=True)
        b_small = io.BytesIO()
        im.resize((128, 128), Image.Resampling.LANCZOS).save(b_small, format="PNG", optimize=True)
        png_map[f"Metadata/plate_{pl.plate_num}.png"] = b_full.getvalue()
        png_map[f"Metadata/plate_{pl.plate_num}_small.png"] = b_small.getvalue()
        png_map[f"Metadata/plate_no_light_{pl.plate_num}.png"] = b_full.getvalue()
        png_map[f"Metadata/top_{pl.plate_num}.png"] = b_full.getvalue()

    tmp_p = path_3mf.with_suffix(".3mf.thumbtmp")
    written = set()
    with zipfile.ZipFile(path_3mf, "r") as zin, zipfile.ZipFile(
        tmp_p, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as zout:
        for item in zin.infolist():
            if item.filename in png_map:
                zout.writestr(item.filename, png_map[item.filename])
                written.add(item.filename)
            else:
                zout.writestr(item, zin.read(item.filename))
        for k, v in png_map.items():
            if k not in written:
                zout.writestr(k, v)
    shutil.move(str(tmp_p), str(path_3mf))


# ---------------------------------------------------------------------------
# Dual-Printer Native Bambu Studio `.3mf` Builder (P2S 256mm + A1 Mini 180mm)
# ---------------------------------------------------------------------------

def _resolve_bbl_profile(folder: str, name: str) -> Dict[str, Any]:
    p = BBL_PROFILES_DIR / folder / f"{name}.json"
    if not p.is_file():
        return {}
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("inherits"):
        base = _resolve_bbl_profile(folder, str(d["inherits"]))
        base.update(d)
        return base
    return d


def _load_printer_project_settings(
    printer: PrinterSpec,
    filament_color: str,
    plate_count: int,
    wall_loops: int = 2,
    infill_pct: int = 15,
    infill_pattern: str = "gyroid",
) -> Tuple[bytes, str]:
    models_root = Path(find_drive_root()) / "04_MakerWorld_Models"
    if printer.key == "a1m":
        tpl = (
            models_root
            / "MW_92_Standing_Highland_Cow_And_Wooden_Fence"
            / "06_Bambu_3MF_Profile"
            / "Standing_Highland_Cow_And_Wooden_Fence_2Plate_A1Mini.3mf"
        )
    else:
        tpl = (
            models_root
            / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp"
            / "06_Bambu_3MF_Profile"
            / "MW_94_v3_Kinetic_Blooming_Lotus_Tea_Lamp_3Plate.3mf"
        )
    if not tpl.is_file():
        raise FileNotFoundError(f"Missing verified Bambu Studio template .3mf: {tpl}")

    with zipfile.ZipFile(tpl, "r") as zr:
        ps = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))

    ver = str(ps.get("version", "02.08.02.61"))
    n_slots = max(1, len(ps.get("filament_colour") or ["#2F353B"]))
    bw, bd, bh = int(round(printer.bed_w)), int(round(printer.bed_d)), int(round(printer.bed_h))

    fil_prof = _resolve_bbl_profile("filament", printer.filament_settings_id)
    fil_id = str(fil_prof.get("filament_id") or "GFA00")
    fil_dens = str((fil_prof.get("filament_density") or ["1.26"])[0])
    fil_mvs = str((fil_prof.get("filament_max_volumetric_speed") or ["21"])[0])
    fil_cost = str((fil_prof.get("filament_cost") or ["19.99"])[0])
    fil_vendor = str((fil_prof.get("filament_vendor") or ["Bambu Lab"])[0])
    noz_temp = str((fil_prof.get("nozzle_temperature") or ["220"])[0])
    bed_temp = str((fil_prof.get("textured_plate_temp") or ["65" if printer.key == "a1m" else "55"])[0])

    ps["printer_model"] = printer.printer_model
    ps["printer_settings_id"] = printer.printer_settings_id
    ps["print_settings_id"] = printer.print_settings_id
    ps["printable_area"] = ["0x0", f"{bw}x0", f"{bw}x{bd}", f"0x{bd}"]
    ps["printable_height"] = str(bh)
    ps["curr_bed_type"] = "Textured PEI Plate"
    ps["layer_height"] = "0.2"
    ps["initial_layer_print_height"] = "0.2"
    ps["top_shell_layers"] = "4"
    ps["bottom_shell_layers"] = "3"
    ps["wall_loops"] = str(int(wall_loops))
    ps["wall_generator"] = "arachne"
    ps["detect_thin_wall"] = "1"
    ps["sparse_infill_density"] = f"{int(infill_pct)}%"
    ps["sparse_infill_pattern"] = str(infill_pattern)
    ps["enable_support"] = "0"
    ps["enable_prime_tower"] = "0"
    ps["brim_type"] = "no_brim"
    ps["brim_width"] = "5"
    ps["brim_object_gap"] = "0.1"

    def _set_slot_arr(key: str, val: str) -> None:
        if isinstance(ps.get(key), list):
            ps[key] = [val] * len(ps[key])
        else:
            ps[key] = [val] * n_slots

    _set_slot_arr("filament_colour", filament_color)
    _set_slot_arr("filament_settings_id", printer.filament_settings_id)
    _set_slot_arr("filament_density", fil_dens)
    _set_slot_arr("filament_max_volumetric_speed", fil_mvs)
    _set_slot_arr("filament_cost", fil_cost)
    _set_slot_arr("filament_ids", fil_id)
    _set_slot_arr("filament_vendor", fil_vendor)
    _set_slot_arr("filament_type", "PLA")
    _set_slot_arr("nozzle_temperature", noz_temp)
    _set_slot_arr("nozzle_temperature_initial_layer", noz_temp)
    _set_slot_arr("textured_plate_temp", bed_temp)
    _set_slot_arr("textured_plate_temp_initial_layer", bed_temp)

    n_pl = max(1, int(plate_count))
    if isinstance(ps.get("wipe_tower_x"), list) and ps["wipe_tower_x"]:
        ps["wipe_tower_x"] = [str(ps["wipe_tower_x"][0])] * n_pl
    if isinstance(ps.get("wipe_tower_y"), list) and ps["wipe_tower_y"]:
        ps["wipe_tower_y"] = [str(ps["wipe_tower_y"][0])] * n_pl

    return json.dumps(ps, indent=4).encode("utf-8"), ver


def build_multiplate_3mf(
    packed_plates: Sequence[PackedPlate],
    printer: PrinterSpec,
    out_3mf: Path,
    title: str,
    filament_color: str,
    *,
    compiled_parts: Optional[Dict[str, CompiledPart]] = None,
    brand: str = "grimdad",
    wall_loops: int = 2,
    infill_pct: int = 15,
    infill_pattern: str = "gyroid",
    inject_thumbnails: bool = True,
) -> Path:
    bs = find_bambu_studio_exe()
    proj_bytes, bbl_ver = _load_printer_project_settings(
        printer,
        filament_color=filament_color,
        plate_count=len(packed_plates),
        wall_loops=wall_loops,
        infill_pct=infill_pct,
        infill_pattern=infill_pattern,
    )
    today_str = datetime.date.today().isoformat()

    stl_registry: Dict[Path, Tuple[str, int, int, Tuple[float, float, float], Tuple[float, float, float]]] = {}
    part_files: List[Tuple[str, bytes]] = []
    model_rels_xml: List[str] = []

    def _register_stl(stl_path: Path):
        stl_res = stl_path.resolve()
        if stl_res not in stl_registry:
            tm = trimesh.load(str(stl_res), force="mesh")
            vs_raw = np.asarray(tm.vertices, dtype=np.float64)
            ts_raw = np.asarray(tm.faces, dtype=np.int32)
            vq = np.round(vs_raw * 100000.0).astype(np.int64)
            uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
            vs = uniq_vq.astype(np.float64) / 100000.0
            ts = inv[ts_raw].astype(np.int32)
            keep = (ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])
            ts = ts[keep]
            bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
            mid = (
                0.5 * float(bb_min[0] + bb_max[0]),
                0.5 * float(bb_min[1] + bb_max[1]),
                0.5 * float(bb_min[2] + bb_max[2]),
            )
            half = (
                0.5 * float(bb_max[0] - bb_min[0]),
                0.5 * float(bb_max[1] - bb_min[1]),
                0.5 * float(bb_max[2] - bb_min[2]),
            )
            vc = vs - np.array(mid, dtype=np.float64)

            k = len(stl_registry) + 1
            rel_path = f"/3D/Objects/object_{k}.model"
            part_id = k
            v_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vc]
            t_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in ts]
            part_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<model unit="millimeter" xml:lang="en-US" '
                'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
                'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
                'requiredextensions="p">\n'
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                ' <resources>\n'
                f'  <object id="{part_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <mesh>\n'
                '    <vertices>\n' + "\n".join(v_lines) + '\n    </vertices>\n'
                '    <triangles>\n' + "\n".join(t_lines) + '\n    </triangles>\n'
                '   </mesh>\n'
                '  </object>\n'
                ' </resources>\n'
                '</model>\n'
            )
            part_files.append((rel_path.lstrip("/"), part_xml.encode("utf-8")))
            model_rels_xml.append(
                f' <Relationship Target="{rel_path}" Id="rel-{k}" '
                'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            )
            stl_registry[stl_res] = (rel_path, part_id, len(ts), mid, half)
        return stl_registry[stl_res]

    for pl in packed_plates:
        for it in pl.placements:
            _register_stl(it.stl_path)

    wrapper_objs_xml: List[str] = []
    build_xml: List[str] = []
    ms_objects_xml: List[str] = []
    ms_plates_xml: List[str] = []
    ms_assemble_xml: List[str] = []
    cut_info_xml: List[str] = []
    fil_seq: Dict[str, Dict[str, list]] = {}

    next_obj_id = len(stl_registry) + 10
    identify_id = 100
    n_cols = max(2, int(math.ceil(math.sqrt(max(1, len(packed_plates))))))

    for p_idx, pl in enumerate(packed_plates):
        p_title = sanitize_bambu_name(pl.plate_name)
        col = p_idx % n_cols
        row = p_idx // n_cols
        ox = col * printer.plate_pitch_mm
        oy = -row * printer.plate_pitch_mm
        plate_insts_xml: List[str] = []

        for it in pl.placements:
            rel_path, part_id, n_faces, mid, half = _register_stl(it.stl_path)
            obj_id = next_obj_id
            next_obj_id += 1
            identify_id += 11

            rad = math.radians(it.rot_deg)
            c_th, s_th = math.cos(rad), math.sin(rad)
            wx, wy, wz = ox + it.cx, oy + it.cy, float(half[2])
            t_str = f"{c_th:.6f} {s_th:.6f} 0 {-s_th:.6f} {c_th:.6f} 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}"

            wrapper_objs_xml.append(
                f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <components>\n'
                f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                '   </components>\n'
                '  </object>'
            )
            build_xml.append(
                f'  <item objectid="{obj_id}" p:UUID="{uuid.uuid4()}" transform="{t_str}" printable="1"/>'
            )

            clean_ov = {k: v for k, v in it.overrides.items() if not (k == "enable_support" and str(v) == "0")}
            ov_lines = "".join(
                f'    <metadata key="{xml_escape(k)}" value="{xml_escape(str(v))}"/>\n'
                for k, v in clean_ov.items()
            )
            esc_lbl = xml_escape(sanitize_bambu_name(it.label))
            ms_objects_xml.append(
                f'  <object id="{obj_id}">\n'
                f'    <metadata key="name" value="{esc_lbl}"/>\n'
                '    <metadata key="extruder" value="1"/>\n'
                f'{ov_lines}'
                f'    <metadata face_count="{n_faces}"/>\n'
                f'    <part id="{part_id}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
                f'      <metadata key="name" value="{esc_lbl}.stl"/>\n'
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{esc_lbl}.stl"/>\n'
                '      <metadata key="source_object_id" value="0"/>\n'
                '      <metadata key="source_volume_id" value="0"/>\n'
                f'      <metadata key="source_offset_x" value="{mid[0]:.5f}"/>\n'
                f'      <metadata key="source_offset_y" value="{mid[1]:.5f}"/>\n'
                f'      <metadata key="source_offset_z" value="{mid[2]:.5f}"/>\n'
                f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                '    </part>\n'
                '  </object>'
            )
            plate_insts_xml.append(
                '    <model_instance>\n'
                f'      <metadata key="object_id" value="{obj_id}"/>\n'
                '      <metadata key="instance_id" value="0"/>\n'
                f'      <metadata key="identify_id" value="{identify_id}"/>\n'
                '    </model_instance>'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" instance_id="0" transform="{t_str}" offset="0 0 0" />'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" volume_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
            )
            cut_info_xml.append(
                f' <object id="{obj_id}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>'
            )

        ms_plates_xml.append(
            '  <plate>\n'
            f'    <metadata key="plater_id" value="{p_idx + 1}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(p_title)}"/>\n'
            '    <metadata key="locked" value="false"/>\n'
            '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            + "\n".join(plate_insts_xml)
            + '\n  </plate>'
        )
        fil_seq[f"plate_{p_idx + 1}"] = {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-{bbl_ver}</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="CreationDate">{today_str}</metadata>\n'
        ' <metadata name="Designer">@CosplayDad3D</metadata>\n'
        f' <metadata name="ModificationDate">{today_str}</metadata>\n'
        f' <metadata name="Title">{xml_escape(sanitize_bambu_name(title))}</metadata>\n'
        ' <resources>\n' + "\n".join(wrapper_objs_xml) + '\n </resources>\n'
        f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(build_xml) + '\n </build>\n'
        '</model>\n'
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )
    model_rels_doc = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(model_rels_xml)
        + '\n</Relationships>\n'
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n'
        '</Types>\n'
    )
    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        + "\n".join(ms_objects_xml) + '\n'
        + "\n".join(ms_plates_xml) + '\n'
        '  <assemble>\n'
        + "\n".join(ms_assemble_xml) + '\n'
        '  </assemble>\n'
        '</config>\n'
    )
    slice_info_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        '  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
        '  </header>\n'
        '</config>\n'
    )
    cut_info_doc = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + '\n</objects>\n'

    with tempfile.TemporaryDirectory(prefix="rpf_3mf_") as td:
        td_p = Path(td)
        staged = td_p / "staged.3mf"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            zf.writestr("[Content_Types].xml", ct_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("3D/3dmodel.model", model_xml)
            zf.writestr("3D/_rels/3dmodel.model.rels", model_rels_doc)
            for rel_p, payload in part_files:
                zf.writestr(rel_p, payload)
            zf.writestr("Metadata/project_settings.config", proj_bytes)
            zf.writestr("Metadata/model_settings.config", model_settings_xml)
            zf.writestr("Metadata/slice_info.config", slice_info_xml)
            zf.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, separators=(",", ":")))
            zf.writestr("Metadata/cut_information.xml", cut_info_doc)

        exported = td_p / "exported.3mf"
        with acquire_bambu_cli_lock(timeout_s=300.0):
            res_v = subprocess.run(
                [str(bs), "--export-3mf", str(exported), str(staged)],
                capture_output=True,
                text=True,
                timeout=90,
            )
        combo = (res_v.stdout or "") + "\n" + (res_v.stderr or "")
        if res_v.returncode != 0 or not exported.is_file() or "invalid config" in combo.lower():
            raise RuntimeError(f"Bambu CLI --export-3mf failed (rc={res_v.returncode}): {combo[:500]}")

        with zipfile.ZipFile(exported, "r") as zv:
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            v_plates = v_ms.findall("plate")
            counts = [len(pl_el.findall("model_instance")) for pl_el in v_plates]
            expected_counts = [pl.object_count for pl in packed_plates]
            if counts != expected_counts:
                raise RuntimeError(f"Plate instance mismatch after export: got {counts}, expected {expected_counts}")
            for pl_el, pl in zip(v_plates, packed_plates):
                nm = sanitize_bambu_name(pl.plate_name)
                nm_el = pl_el.find("metadata[@key='plater_name']")
                if nm_el is not None:
                    nm_el.attrib["value"] = nm
                else:
                    ET.SubElement(pl_el, "metadata", {"key": "plater_name", "value": nm})

        patched_ms = ET.tostring(v_ms, encoding="utf-8", xml_declaration=True)
        out_3mf = Path(out_3mf)
        out_3mf.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(exported, "r") as zin, zipfile.ZipFile(
            out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as zout:
            for item in zin.infolist():
                if item.filename == "Metadata/model_settings.config":
                    zout.writestr(item, patched_ms)
                else:
                    zout.writestr(item, zin.read(item.filename))

    if inject_thumbnails and compiled_parts is not None:
        _inject_plate_thumbs_into_3mf(out_3mf, packed_plates, compiled_parts, printer, brand=brand)

    return out_3mf


# ---------------------------------------------------------------------------
# Real Bambu Studio CLI Slicer Verification + plate_audit Integration
# ---------------------------------------------------------------------------

def verify_3mf_with_bambu_slicer(
    path_3mf: Path,
    packed_plates: Sequence[PackedPlate],
    printer: PrinterSpec,
    *,
    timeout: int = 360,
) -> Tuple[Dict[str, Any], List[SlicerPlateStats], bool, bool]:
    path_3mf = Path(path_3mf)
    pa_report = plate_audit.audit_3mf(path_3mf, render_3d=False, run_slicer_qa=False)

    with zipfile.ZipFile(path_3mf, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
    preset_id = str(ps.get("print_settings_id", ""))
    area = ps.get("printable_area") or []
    bw_str = f"{int(round(printer.bed_w))}x{int(round(printer.bed_d))}"
    preset_ok = (
        preset_id == printer.print_settings_id
        and bw_str in area
        and str(ps.get("enable_support", "0")) == "0"
    )

    bs = find_bambu_studio_exe()
    stats: List[SlicerPlateStats] = []
    slicer_all_ok = False
    with tempfile.TemporaryDirectory(prefix="rpf_slice_") as td:
        td_p = Path(td)
        with acquire_bambu_cli_lock(timeout_s=max(300.0, float(timeout) * 2.0)):
            proc = subprocess.run(
                [str(bs), "--slice", "0", "--outputdir", str(td_p), str(path_3mf)],
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        rj = td_p / "result.json"
        if rj.is_file():
            data = json.loads(rj.read_text(encoding="utf-8", errors="ignore"))
            rc = int(data.get("return_code", proc.returncode))
            sliced = data.get("sliced_plates") or []
            by_id = {int(sp.get("id", i + 1)): sp for i, sp in enumerate(sliced)}
            all_clean = (rc == 0) and (len(sliced) == len(packed_plates))
            for pl in packed_plates:
                sp = by_id.get(pl.plate_num)
                if sp is None:
                    stats.append(
                        SlicerPlateStats(
                            plate_num=pl.plate_num,
                            plate_name=pl.plate_name,
                            object_count=0,
                            grams=0.0,
                            print_time_min=0.0,
                            model_time_min=0.0,
                            warning_message="MISSING_SLICED_PLATE",
                            passed=False,
                        )
                    )
                    all_clean = False
                    continue
                wm = (sp.get("warning_message") or "").strip()
                grams = sum(float(f.get("total_used_g", 0.0)) for f in (sp.get("filaments") or []))
                tot_s = float(sp.get("total_predication", 0.0))
                mod_s = float(sp.get("main_predication", 0.0))
                n_obj = len(sp.get("objects") or [])
                ok_pl = (
                    (wm == "")
                    and (n_obj == pl.object_count)
                    and (grams > 0.0)
                    and (tot_s > 0.0)
                )
                if not ok_pl:
                    all_clean = False
                stats.append(
                    SlicerPlateStats(
                        plate_num=pl.plate_num,
                        plate_name=pl.plate_name,
                        object_count=n_obj,
                        grams=round(grams, 2),
                        print_time_min=round(tot_s / 60.0, 1),
                        model_time_min=round(mod_s / 60.0, 1),
                        warning_message=wm,
                        passed=ok_pl,
                    )
                )
            slicer_all_ok = all_clean
        else:
            for pl in packed_plates:
                stats.append(
                    SlicerPlateStats(
                        plate_num=pl.plate_num,
                        plate_name=pl.plate_name,
                        object_count=0,
                        grams=0.0,
                        print_time_min=0.0,
                        model_time_min=0.0,
                        warning_message=f"NO_RESULT_JSON (rc={proc.returncode})",
                        passed=False,
                    )
                )

    return pa_report, stats, slicer_all_ok, preset_ok


# ---------------------------------------------------------------------------
# Studio-Pro Visual Plate-Index Cheat Sheet Generator (2400 x 1800 Dark Studio)
# ---------------------------------------------------------------------------

def _load_font(size_px: int, weight: int = 700, width: int = 92) -> ImageFont.FreeTypeFont:
    if FONT_BAHN.is_file():
        f = ImageFont.truetype(str(FONT_BAHN), max(10, int(size_px)))
        try:
            f.set_variation_by_axes([weight, width])
        except Exception:
            pass
        return f
    return ImageFont.load_default()


def _fmt_time(minutes: float) -> str:
    m_tot = int(round(minutes))
    if m_tot >= 60:
        return f"{m_tot // 60}h {m_tot % 60:02d}m"
    return f"{m_tot} min"


def _make_studio_bg(W: int, H: int, top_rgb: Tuple[int, int, int], bot_rgb: Tuple[int, int, int]) -> Image.Image:
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    t = np.array(top_rgb, dtype=np.float32).reshape(1, 1, 3)
    b = np.array(bot_rgb, dtype=np.float32).reshape(1, 1, 3)
    arr = np.broadcast_to(t * (1.0 - yy) + b * yy, (H, W, 3)).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def _try_load_grimdad_wordmark(target_h: int) -> Optional[Image.Image]:
    try:
        from cosplaydad.media.grimdad_lockup import default_wordmark_png_path

        wm_p = default_wordmark_png_path()
        if wm_p.is_file():
            raw = Image.open(wm_p).convert("RGBA")
            arr = np.asarray(raw)
            ys, xs = np.where(arr[..., 3] > 8)
            if len(xs) > 0:
                raw = raw.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
            w = max(1, int(round(target_h * (raw.width / float(raw.height)))))
            return raw.resize((w, target_h), Image.Resampling.LANCZOS)
    except Exception:
        pass
    return None


def _draw_fitted_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: int,
    y: int,
    max_w: int,
    base_size: int,
    fill: Tuple[int, int, int],
    *,
    weight: int = 700,
    width: int = 90,
    min_size: int = 14,
) -> None:
    """Draw single-line text strictly fitting within `max_w` (auto-shrinks font smoothly, zero clipping!)."""
    sz = int(base_size)
    font = _load_font(sz, weight=weight, width=width)
    while sz > min_size and draw.textlength(text, font=font) > max_w:
        sz -= 1
        font = _load_font(sz, weight=weight, width=width)
    # Center vertically relative to base_size baseline
    dy = max(0, (base_size - sz) // 2)
    draw.text((x, y + dy), text, fill=fill, font=font)


def _draw_pei_bed_preview(
    draw: ImageDraw.ImageDraw,
    bx0: int,
    by0: int,
    side_px: int,
    pl: PackedPlate,
    compiled_parts: Dict[str, CompiledPart],
    printer: PrinterSpec,
    part_fill_a: Tuple[int, int, int],
    part_fill_b: Tuple[int, int, int],
    part_edge: Tuple[int, int, int],
    style: str,
) -> None:
    bx1 = bx0 + side_px
    by1 = by0 + side_px
    bed_bg = (20, 27, 40)
    draw.rounded_rectangle([bx0 - 2, by0 - 2, bx1 + 2, by1 + 2], radius=8, fill=(12, 17, 26), outline=(88, 114, 148), width=2)
    draw.rectangle([bx0, by0, bx1, by1], fill=bed_bg)
    sc = side_px / printer.bed_w

    # Subtle PEI grid
    grid_step = 30.0 if printer.bed_w <= 185.0 else 32.0
    for g_mm in np.arange(grid_step, printer.bed_w, grid_step):
        gx = bx0 + g_mm * sc
        gy = by1 - g_mm * sc
        draw.line([(gx, by0 + 1), (gx, by1 - 1)], fill=(31, 41, 58), width=1)
        draw.line([(bx0 + 1, gy), (bx1 - 1, gy)], fill=(31, 41, 58), width=1)

    # Margin guide subtle inner frame
    m_px = printer.margin_mm * sc
    draw.rectangle([bx0 + m_px, by0 + m_px, bx1 - m_px, by1 - m_px], outline=(44, 58, 82), width=1)

    # Bambu green front bed accent strip
    draw.line([(bx0 + side_px * 0.24, by1 - 1), (bx0 + side_px * 0.76, by1 - 1)], fill=(20, 212, 122), width=4)

    def _xform_poly(pts2: np.ndarray, cx: float, cy: float, rot_deg: float, dx_px: float = 0.0, dy_px: float = 0.0):
        arr = pts2
        if abs(rot_deg) > 1e-6:
            rad = math.radians(rot_deg)
            cr, sr = math.cos(rad), math.sin(rad)
            arr = arr @ np.array([[cr, -sr], [sr, cr]]).T
        return [(bx0 + (cx + float(p[0])) * sc + dx_px, by1 - (cy + float(p[1])) * sc + dy_px) for p in arr]

    distinct_pids: Dict[str, int] = {}
    for it in pl.placements:
        cp = compiled_parts[it.part_id]
        if it.part_id not in distinct_pids:
            distinct_pids[it.part_id] = len(distinct_pids)
        fill_c = part_fill_a if distinct_pids[it.part_id] % 2 == 0 else part_fill_b
        recess_c = (int(fill_c[0] * 0.68), int(fill_c[1] * 0.68), int(fill_c[2] * 0.72))

        if style == "basic":
            hw = 0.5 * cp.dims_mm[0] * sc
            hh = 0.5 * cp.dims_mm[1] * sc
            px = bx0 + it.cx * sc
            py = by1 - it.cy * sc
            draw.rectangle([px - hw, py - hh, px + hw, py + hh], fill=fill_c, outline=part_edge, width=1)
        elif style == "studio_pro":
            outers = cp.xy_outer_contours or [cp.xy_hull_pts]
            for oc in outers:
                sh_px = _xform_poly(oc, it.cx, it.cy, it.rot_deg, dx_px=2.5, dy_px=3.0)
                draw.polygon(sh_px, fill=(9, 13, 21))
            for oc in outers:
                poly_px = _xform_poly(oc, it.cx, it.cy, it.rot_deg)
                draw.polygon(poly_px, fill=fill_c, outline=part_edge)
            # Punch true through-holes (open converter rings, triglide slots, D-ring cutouts, buckle slots!)
            for hc in cp.xy_hole_contours:
                hole_px = _xform_poly(hc, it.cx, it.cy, it.rot_deg)
                draw.polygon(hole_px, fill=bed_bg, outline=(72, 102, 136))
            # Draw subtle hollow underside / beveled top recess (round bases!)
            for rc in cp.xy_top_recess_contours:
                rec_px = _xform_poly(rc, it.cx, it.cy, it.rot_deg)
                draw.polygon(rec_px, fill=recess_c, outline=(108, 174, 218))
        else:
            poly_px = _xform_poly(cp.xy_hull_pts, it.cx, it.cy, it.rot_deg)
            draw.polygon(poly_px, fill=fill_c, outline=part_edge)


def _strategy_badge_label(strategy_used: str) -> str:
    s = strategy_used.lower()
    if "lbfgs" in s:
        return "OPT CIRCLE PACK"
    if "stretched_hex" in s or "shifted_hex" in s:
        return "STRETCHED HEX"
    if "hex" in s:
        return "DENSE HEX PACK"
    if "quincunx" in s:
        return "QUINCUNX PACK"
    if "arch_interlock" in s:
        return "ARCH INTERLOCK"
    if "guillotine" in s:
        return "MIXED-ROT NEST"
    return "PRECISION GRID"


def render_plate_index_graphic(
    suite: SuiteSpec,
    printer: PrinterSpec,
    packed_plates: Sequence[PackedPlate],
    slicer_stats: Sequence[SlicerPlateStats],
    compiled_parts: Dict[str, CompiledPart],
    out_png: Path,
    *,
    style: str = "studio_pro",
) -> Dict[str, Any]:
    """
    Generate a crisp `2400 x 1800` dark-studio Plate-Index Cheat Sheet PNG showing
    every plate's layout, SKU count, dimensions, exact Bambu slicer grams, and exact
    print time.
      - `basic`      : R0 simple bounding-box schematic cards
      - `footprints` : R1 high-contrast true-geometry STL polygon footprints on PEI grids
      - `studio_pro` : R2+ MakerWorld-grade GrimDad / CosplayDad3D adaptive split/vertical
                       layout, shaded 2.5D footprints, fill gauges, official wordmark lockup
    """
    W, H = 2400, 1800
    is_grimdad = suite.brand == "grimdad"

    # GrimDad enforces BLUE FAMILY ONLY (zero orange); CosplayDad uses Electric Cyan + Emerald
    if is_grimdad:
        img = _make_studio_bg(W, H, (8, 15, 28), (6, 10, 19))
        accent = (72, 198, 255)
        accent_2 = (146, 224, 255)
        part_fill_a = (68, 162, 220)
        part_fill_b = (114, 198, 242)
        part_edge = (206, 238, 255)
    else:
        img = _make_studio_bg(W, H, (9, 16, 24), (7, 11, 18))
        accent = (34, 211, 238)
        accent_2 = (72, 236, 158)
        part_fill_a = (42, 192, 146)
        part_fill_b = (52, 194, 232)
        part_edge = (202, 250, 238)

    draw = ImageDraw.Draw(img)

    header_h = 204 if style == "studio_pro" else 192
    footer_h = 92 if style == "studio_pro" else 88

    # Header band
    draw.rectangle([0, 0, W, header_h], fill=(13, 21, 35))
    draw.line([(0, header_h), (W, header_h)], fill=accent, width=4)

    f_title = _load_font(64, weight=700, width=88)
    f_sub = _load_font(28, weight=500, width=94)
    f_pill = _load_font(26, weight=700, width=92)
    f_card_title = _load_font(29, weight=700, width=90)
    f_card_sub = _load_font(21, weight=500, width=95)
    f_stat_val = _load_font(30, weight=700, width=92)
    f_stat_lbl = _load_font(17, weight=600, width=95)
    f_chip = _load_font(18, weight=700, width=92)
    f_foot = _load_font(26, weight=600, width=94)

    title_x = 48
    if style == "studio_pro" and is_grimdad:
        wm = _try_load_grimdad_wordmark(target_h=118)
        if wm is not None:
            img.paste(wm, (44, 34), wm)
            draw = ImageDraw.Draw(img)
            title_x = 44 + wm.width + 32
            draw.line([(title_x - 16, 36), (title_x - 16, 162)], fill=(54, 82, 118), width=3)

    draw.text((title_x, 30), f"{suite.title.upper()} — PLATE SELECTOR", fill=(248, 252, 255), font=f_title)
    draw.text(
        (title_x + 2, 114),
        f"{printer.display_name}  •  {printer.print_settings_id}  •  {len(packed_plates)} Ready-to-Print Plates  •  0 Supports",
        fill=accent_2,
        font=f_sub,
    )

    # Top-right Printer & Preset pills
    pill_txt = "BAMBU P2S  256mm" if printer.key == "p2s" else "BAMBU A1 MINI  180mm"
    pill_bg = (56, 189, 248) if printer.key == "p2s" else (20, 202, 118)
    pb_w = int(draw.textlength(pill_txt, font=f_pill)) + 52
    draw.rounded_rectangle([W - 48 - pb_w, 34, W - 48, 94], radius=14, fill=pill_bg)
    draw.text((W - 48 - pb_w + 26, 49), pill_txt, fill=(6, 16, 26), font=f_pill)

    if style == "studio_pro":
        p2_txt = "1-CLICK READY PLATES"
        p2_w = int(draw.textlength(p2_txt, font=f_chip)) + 36
        draw.rounded_rectangle([W - 48 - p2_w, 108, W - 48, 146], radius=10, fill=(24, 38, 58), outline=accent, width=2)
        draw.text((W - 48 - p2_w + 18, 117), p2_txt, fill=accent_2, font=f_chip)

    n = len(packed_plates)
    if n <= 4:
        cols = 2
    elif n <= 6:
        cols = 3
    elif n <= 8:
        cols = 4
    else:
        cols = 3
    rows = max(1, int(math.ceil(n / cols)))

    pad_x, pad_y = 38, 24
    gap_x, gap_y = 24, 22
    grid_y0 = header_h + pad_y
    grid_h = H - header_h - footer_h - 2 * pad_y
    grid_w = W - 2 * pad_x
    card_w = (grid_w - (cols - 1) * gap_x) // cols
    card_h = (grid_h - (rows - 1) * gap_y) // rows
    use_split_card = (style == "studio_pro") and (card_w > card_h * 1.18)

    stats_by_num = {s.plate_num: s for s in slicer_stats}
    max_plate_min = max((s.print_time_min for s in slicer_stats), default=60.0)
    cards_drawn = 0
    card_boxes: List[Tuple[int, int, int, int]] = []

    for idx, pl in enumerate(packed_plates):
        r, c = divmod(idx, cols)
        x0 = pad_x + c * (card_w + gap_x)
        y0 = grid_y0 + r * (card_h + gap_y)
        x1 = x0 + card_w
        y1 = y0 + card_h
        card_boxes.append((x0, y0, x1, y1))

        # Card backdrop with subtle top highlight stroke
        draw.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(16, 24, 38), outline=(54, 78, 108), width=2)
        if style == "studio_pro":
            draw.line([(x0 + 20, y0 + 1), (x1 - 20, y0 + 1)], fill=accent, width=3)

        st = stats_by_num.get(pl.plate_num)
        grams = st.grams if st else 0.0
        mins = st.print_time_min if st else 0.0
        count_txt = f"{pl.unit_count}x" if pl.unit_noun == "pcs" else f"{pl.unit_count} Pairs"

        if use_split_card:
            # PRO SPLIT-CARD LAYOUT: Full-height PEI bed on LEFT + Rich Telemetry Panel on RIGHT!
            bed_pad = 20
            side_px = min(card_h - 2 * bed_pad, int(card_w * 0.50))
            bx0 = x0 + bed_pad
            by0 = y0 + (card_h - side_px) // 2
            _draw_pei_bed_preview(
                draw, bx0, by0, side_px, pl, compiled_parts, printer,
                part_fill_a, part_fill_b, part_edge, style,
            )

            rx0 = bx0 + side_px + 24
            rx1 = x1 - 20
            rw = rx1 - rx0
            ry = y0 + 20

            # Plate pill + Strategy pill
            draw.rounded_rectangle([rx0, ry, rx0 + 78, ry + 40], radius=10, fill=accent)
            draw.text((rx0 + 14, ry + 6), f"P{pl.plate_num:02d}", fill=(8, 16, 26), font=f_card_title)
            st_lbl = _strategy_badge_label(pl.strategy_used)
            st_w = int(draw.textlength(st_lbl, font=f_chip)) + 24
            draw.rounded_rectangle([rx1 - st_w, ry + 4, rx1, ry + 36], radius=8, fill=(24, 38, 56), outline=(74, 102, 136), width=1)
            draw.text((rx1 - st_w + 12, ry + 10), st_lbl, fill=accent_2, font=f_chip)

            # Giant SKU count + name (auto-fitted strictly inside rw -> ZERO right-edge clipping!)
            ry += 52
            _draw_fitted_text(draw, f"{count_txt} {pl.sku_label}", rx0, ry, rw, 29, (248, 252, 255), weight=700, width=90)
            ry += 38
            _draw_fitted_text(draw, pl.short_spec, rx0, ry, rw, 21, (176, 200, 224), weight=500, width=95)

            # Two side-by-side metric stat boxes: PLA GRAMS & PRINT TIME
            ry += 44
            box_gap = 12
            bw_stat = (rw - box_gap) // 2
            bh_stat = 88 if card_h >= 620 else 82
            draw.rounded_rectangle([rx0, ry, rx0 + bw_stat, ry + bh_stat], radius=12, fill=(22, 34, 52), outline=(56, 82, 114), width=1)
            draw.text((rx0 + 14, ry + 10), "FILAMENT (SLICED)", fill=(142, 174, 204), font=f_stat_lbl)
            draw.text((rx0 + 14, ry + 38), f"{grams:.1f} g", fill=(248, 252, 255), font=f_stat_val)

            tx0 = rx0 + bw_stat + box_gap
            draw.rounded_rectangle([tx0, ry, rx1, ry + bh_stat], radius=12, fill=(22, 34, 52), outline=(56, 82, 114), width=1)
            draw.text((tx0 + 14, ry + 10), "EST. PRINT TIME", fill=(142, 174, 204), font=f_stat_lbl)
            draw.text((tx0 + 14, ry + 38), _fmt_time(mins), fill=accent_2, font=f_stat_val)

            # Bed Fill Density Progress Bar
            ry += bh_stat + 22
            draw.text((rx0, ry), f"BED PACK DENSITY: {pl.buffered_coverage_pct:.0f}%", fill=(184, 208, 230), font=f_stat_lbl)
            obj_lbl = f"{pl.object_count} objs"
            ol_w = int(draw.textlength(obj_lbl, font=f_stat_lbl))
            draw.text((rx1 - ol_w, ry), obj_lbl, fill=accent_2, font=f_stat_lbl)
            ry += 26
            bar_h = 14
            draw.rounded_rectangle([rx0, ry, rx1, ry + bar_h], radius=7, fill=(26, 38, 56))
            fill_w = max(14, int(round(rw * min(1.0, pl.buffered_coverage_pct / 100.0))))
            draw.rounded_rectangle([rx0, ry, rx0 + fill_w, ry + bar_h], radius=7, fill=accent)

            # Dimensions & paired legend footer inside card
            ry += 30
            _draw_fitted_text(draw, f"Dims: {pl.dims_summary}", rx0, ry, rw, 18, (160, 184, 210), weight=600, width=95)
            if pl.unit_noun == "pairs":
                ry += 28
                draw.rounded_rectangle([rx0, ry + 2, rx0 + 16, ry + 18], radius=3, fill=part_fill_a)
                draw.text((rx0 + 22, ry), "Male Plug", fill=(214, 232, 248), font=f_stat_lbl)
                draw.rounded_rectangle([rx0 + 122, ry + 2, rx0 + 138, ry + 18], radius=3, fill=part_fill_b)
                _draw_fitted_text(draw, "Female (Shield Mark)", rx0 + 144, ry, max(80, rw - 144), 17, (214, 232, 248), weight=600, width=95)
            elif card_h >= 620:
                # Extra crisp print-ready spec panel on spacious 2x2 cards (fills right panel cleanly!)
                ry += 44
                spec_h = min(176, y1 - ry - 22)
                if spec_h >= 110:
                    draw.rounded_rectangle([rx0, ry, rx1, ry + spec_h], radius=12, fill=(20, 30, 46), outline=(48, 70, 98), width=1)
                    draw.text((rx0 + 16, ry + 14), "1-CLICK PRINT PROFILE SPECS", fill=accent, font=f_chip)
                    specs_lines = [
                        f"• Preset: {printer.print_settings_id}",
                        f"• Supports: OFF  •  Brim: OFF  •  Z=0 Flat",
                        f"• Clearance: >= {pl.min_clearance_mm:.1f} mm inter-part gap",
                        f"• Material: {printer.filament_settings_id}",
                    ]
                    sy = ry + 44
                    for sl in specs_lines:
                        if sy + 24 < ry + spec_h:
                            _draw_fitted_text(draw, sl, rx0 + 16, sy, rw - 32, 18, (196, 218, 240), weight=500, width=95)
                            sy += 28
        else:
            # PRO VERTICAL CARD LAYOUT (ideal for 4x2 8-plate round bases grid!)
            draw.rounded_rectangle([x0 + 16, y0 + 16, x0 + 82, y0 + 52], radius=9, fill=accent)
            draw.text((x0 + 27, y0 + 20), f"P{pl.plate_num:02d}", fill=(8, 16, 26), font=f_card_title)
            _draw_fitted_text(draw, f"{count_txt} {pl.sku_label}", x0 + 94, y0 + 19, card_w - 110, 29, (248, 252, 255), weight=700, width=90)

            if style == "studio_pro":
                st_lbl = _strategy_badge_label(pl.strategy_used)
                _draw_fitted_text(draw, f"{pl.short_spec}  •  {st_lbl}", x0 + 18, y0 + 62, card_w - 36, 17, (168, 194, 220), weight=600, width=95)
                # Crisp inline metric pills: PLA g | Time | Fill %
                py_pill = y0 + 90
                pills = [
                    (f"{grams:.1f}g PLA", (24, 38, 56), (246, 250, 255)),
                    (_fmt_time(mins), (22, 42, 62), accent_2),
                    (f"{pl.buffered_coverage_pct:.0f}% Fill", (18, 44, 58), accent),
                ]
                px_cur = x0 + 16
                for txt, bg_c, fg_c in pills:
                    pw = int(draw.textlength(txt, font=f_chip)) + 26
                    draw.rounded_rectangle([px_cur, py_pill, px_cur + pw, py_pill + 34], radius=8, fill=bg_c, outline=(56, 82, 112), width=1)
                    draw.text((px_cur + 13, py_pill + 7), txt, fill=fg_c, font=f_chip)
                    px_cur += pw + 10
                bed_top = y0 + 136
                bed_bot = y1 - 32
            else:
                draw.text((x0 + 18, y0 + 58), pl.short_spec, fill=(178, 198, 220), font=f_card_sub)
                draw.text(
                    (x0 + 18, y0 + 84),
                    f"{grams:.1f}g PLA  •  {_fmt_time(mins)}  •  {pl.buffered_coverage_pct:.0f}% Fill",
                    fill=accent_2,
                    font=f_card_sub,
                )
                bed_top = y0 + 118
                bed_bot = y1 - 16

            avail_h = max(60, bed_bot - bed_top)
            avail_w = max(60, card_w - 36)
            side_px = min(avail_w, avail_h)
            bx0 = x0 + (card_w - side_px) // 2
            by0 = bed_top + (avail_h - side_px) // 2
            _draw_pei_bed_preview(
                draw, bx0, by0, side_px, pl, compiled_parts, printer,
                part_fill_a, part_fill_b, part_edge, style,
            )

            # Subtle relative print-time bar along bottom of vertical studio_pro cards
            if style == "studio_pro":
                bar_y = y1 - 18
                bw_tot = card_w - 36
                draw.rounded_rectangle([x0 + 18, bar_y, x0 + 18 + bw_tot, bar_y + 8], radius=4, fill=(26, 38, 56))
                t_frac = min(1.0, max(0.08, mins / max(max_plate_min, 1.0)))
                draw.rounded_rectangle([x0 + 18, bar_y, x0 + 18 + int(bw_tot * t_frac), bar_y + 8], radius=4, fill=accent)

        cards_drawn += 1

    overlaps = 0
    for i in range(len(card_boxes)):
        ax0, ay0, ax1, ay1 = card_boxes[i]
        for j in range(i + 1, len(card_boxes)):
            bx0_, by0_, bx1_, by1_ = card_boxes[j]
            if min(ax1, bx1_) > max(ax0, bx0_) and min(ay1, by1_) > max(ay0, by0_):
                overlaps += 1

    # Footer BOM summary strip
    tot_g = sum(s.grams for s in slicer_stats)
    tot_m = sum(s.print_time_min for s in slicer_stats)
    draw.rectangle([0, H - footer_h, W, H], fill=(12, 19, 31))
    draw.line([(0, H - footer_h), (W, H - footer_h)], fill=accent, width=2)
    draw.text(
        (48, H - footer_h + 30),
        f"FULL SUITE BOM: {len(packed_plates)} Ready Plates  •  {sum(p.object_count for p in packed_plates)} Printable Objects  •  "
        f"{tot_g:.1f}g Bambu PLA Basic  •  {_fmt_time(tot_m)} Total  •  Hardware: NONE",
        fill=(236, 246, 255),
        font=f_foot,
    )
    brand_tag = "GRIMDAD by CosplayDad3D" if is_grimdad else "COSPLAY / DAD 3D  •  @CosplayDad3D"
    bt_w = int(draw.textlength(brand_tag, font=f_foot))
    draw.text((W - 48 - bt_w, H - footer_h + 30), brand_tag, fill=accent, font=f_foot)

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG", optimize=True)

    arr = np.asarray(img, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    return {
        "width": W,
        "height": H,
        "style": style,
        "cards_drawn": cards_drawn,
        "card_overlaps": overlaps,
        "mean_luminance": round(float(lum.mean()), 2),
        "p95_luminance": round(float(np.percentile(lum, 95)), 2),
        "true_geometry_footprints": style != "basic",
        "brand_styled": style in ("studio_grimdad", "studio_pro"),
    }


def write_bom_files(
    suite: SuiteSpec,
    printer: PrinterSpec,
    packed_plates: Sequence[PackedPlate],
    slicer_stats: Sequence[SlicerPlateStats],
    out_dir: Path,
    *,
    write_markdown: bool = True,
) -> Tuple[Path, Optional[Path]]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stats_by_num = {s.plate_num: s for s in slicer_stats}
    rows = []
    for pl in packed_plates:
        st = stats_by_num.get(pl.plate_num)
        rows.append({
            "plate_num": pl.plate_num,
            "plate_id": pl.plate_id,
            "plate_name": pl.plate_name,
            "sku_label": pl.sku_label,
            "short_spec": pl.short_spec,
            "dims_summary": pl.dims_summary,
            "unit_count": pl.unit_count,
            "unit_noun": pl.unit_noun,
            "object_count": pl.object_count,
            "strategy_used": pl.strategy_used,
            "buffered_coverage_pct": pl.buffered_coverage_pct,
            "packing_efficiency": pl.packing_efficiency,
            "math_upper_bound": pl.math_upper_bound,
            "min_clearance_mm": pl.min_clearance_mm,
            "slicer_grams": st.grams if st else 0.0,
            "slicer_print_time_min": st.print_time_min if st else 0.0,
            "slicer_warning": st.warning_message if st else "",
            "slicer_passed": st.passed if st else False,
        })

    bom_payload = {
        "suite_id": suite.suite_id,
        "title": suite.title,
        "printer": printer.key,
        "printer_display": printer.display_name,
        "print_settings_id": printer.print_settings_id,
        "filament": printer.filament_settings_id,
        "filament_color": suite.filament_color,
        "hardware": "NONE",
        "plate_count": len(rows),
        "total_objects": sum(r["object_count"] for r in rows),
        "total_grams": round(sum(r["slicer_grams"] for r in rows), 2),
        "total_print_time_min": round(sum(r["slicer_print_time_min"] for r in rows), 1),
        "plates": rows,
    }
    stem = f"{suite.suite_id}_{printer.short_tag}"
    bom_json = out_dir / f"{stem}_BOM.json"
    bom_json.write_text(json.dumps(bom_payload, indent=2), encoding="utf-8")

    bom_md = None
    if write_markdown:
        lines = [
            f"# {suite.title} — {printer.display_name} Ready-Plate BOM",
            "",
            f"- **Preset:** `{printer.print_settings_id}` | **Filament:** `{printer.filament_settings_id}` (`{suite.filament_color}`)",
            f"- **Hardware Required:** NONE",
            f"- **Total:** {bom_payload['plate_count']} Plates | {bom_payload['total_objects']} Printable Objects | {bom_payload['total_grams']:.1f} g PLA | {_fmt_time(bom_payload['total_print_time_min'])}",
            "",
            "| Plate | SKU | Qty | Dimensions | Strategy | Coverage | PLA (g) | Print Time |",
            "| :---: | :--- | :---: | :--- | :--- | :---: | :---: | :---: |",
        ]
        for r in rows:
            q_txt = f"{r['unit_count']}x" if r["unit_noun"] == "pcs" else f"{r['unit_count']} pairs"
            lines.append(
                f"| P{r['plate_num']:02d} | {r['sku_label']} | {q_txt} | {r['dims_summary']} | "
                f"`{r['strategy_used']}` | {r['buffered_coverage_pct']:.1f}% | {r['slicer_grams']:.1f}g | {_fmt_time(r['slicer_print_time_min'])} |"
            )
        bom_md = out_dir / f"{stem}_BOM.md"
        bom_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return bom_json, bom_md


# ---------------------------------------------------------------------------
# Top-Level End-to-End Factory Orchestrator
# ---------------------------------------------------------------------------

def compile_ready_plate_suite(
    suite: SuiteSpec,
    printers: Sequence[PrinterSpec] = (PRINTER_P2S, PRINTER_A1M),
    out_dir: Path = Path("."),
    *,
    cache_dir: Optional[Path] = None,
    use_cache: bool = True,
    parallel_compile: int = 4,
    packing_strategy: str = "optimal",
    inject_thumbnails: bool = True,
    graphic_style: str = "studio_pro",
    write_bom_markdown: bool = True,
    max_plate_minutes: Optional[float] = None,
    run_slicer: bool = True,
) -> Dict[str, PackBuildResult]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    part_work_dir = Path(cache_dir) if cache_dir is not None else (out_dir / "_compiled_stls" / suite.suite_id)

    t_c0 = time.perf_counter()
    compiled_parts = compile_suite_parts(
        suite,
        part_work_dir,
        use_cache=use_cache,
        parallel_workers=parallel_compile,
    )
    compile_sec = time.perf_counter() - t_c0

    eff_time_cap = max_plate_minutes if max_plate_minutes is not None else suite.max_plate_minutes
    results: Dict[str, PackBuildResult] = {}
    for printer in printers:
        t_p0 = time.perf_counter()
        packed_plates: List[PackedPlate] = []
        for idx, pspec in enumerate(suite.plates, start=1):
            packed_plates.append(
                pack_plate(
                    idx,
                    pspec,
                    compiled_parts,
                    printer,
                    suite.filament_color,
                    strategy=packing_strategy,
                    max_plate_minutes=eff_time_cap,
                )
            )
        pack_sec = time.perf_counter() - t_p0

        stem = f"{suite.suite_id}_{printer.short_tag}"
        out_3mf = out_dir / f"{stem}.3mf"
        build_multiplate_3mf(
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
            inject_thumbnails=inject_thumbnails,
        )

        t_s0 = time.perf_counter()
        if run_slicer:
            pa_rep, slicer_stats, slicer_ok, preset_ok = verify_3mf_with_bambu_slicer(
                out_3mf, packed_plates, printer
            )
        else:
            pa_rep = plate_audit.audit_3mf(out_3mf, render_3d=False, run_slicer_qa=False)
            slicer_stats = []
            slicer_ok = bool(pa_rep.get("passed"))
            preset_ok = True
        slice_sec = time.perf_counter() - t_s0

        out_png = out_dir / f"{stem}_PlateIndex.png"
        g_metrics = render_plate_index_graphic(
            suite,
            printer,
            packed_plates,
            slicer_stats,
            compiled_parts,
            out_png,
            style=graphic_style,
        )
        bom_json, bom_md = write_bom_files(
            suite,
            printer,
            packed_plates,
            slicer_stats,
            out_dir,
            write_markdown=write_bom_markdown,
        )

        with zipfile.ZipFile(out_3mf, "r") as zf:
            names = set(zf.namelist())
        thumbs_ok = all(
            f"Metadata/plate_{pl.plate_num}.png" in names and f"Metadata/plate_{pl.plate_num}_small.png" in names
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
