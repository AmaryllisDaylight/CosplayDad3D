#!/usr/bin/env python3
"""
sprint_01_printcraft.gcode_telemetry
====================================
Real Bambu Studio CLI `--slice` wrapper + per-plate telemetry extractor.

Every `bambu-studio.exe` invocation is serialized through
`cosplaydad.cad.bambu_slice_qa.acquire_bambu_cli_lock` (`cd3d_bambu_cli.lock`).

Per-plate telemetry (from `result.json` + exported `plate_N.gcode`):
  - print_time_min           : Bambu `total_predication` / 60
  - filament_g               : sum of `filaments[].total_used_g`
  - support_g / support_pct  : relative-E extrusion under `; FEATURE: Support*` (gcode) -> grams
  - warnings                 : exact `warning_message` (floating regions / overhang / slicer errors)
  - first_layer_area_mm2     : first-layer model extrusion volume / first-layer height
                               (excludes brim / skirt / custom start-gcode moves)
  - first_layer_hull_mm2     : convex-hull area of first-layer model extrusion XY points
  - cg_height_mm, tip_stability_ratio : supplied part CG (mesh) vs. first-layer contact hull
  - bbox_utilization         : union of object bounding rectangles / bed area
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from cosplaydad.cad.bambu_slice_qa import acquire_bambu_cli_lock, find_bambu_studio_exe

FILAMENT_DIAMETER_MM = 1.75
PLA_DENSITY_G_CM3 = 1.24
_FIL_AREA_MM2 = math.pi * (0.5 * FILAMENT_DIAMETER_MM) ** 2

SUPPORT_FEATURES = ("support", "support interface", "support transition", "support material")
NON_MODEL_FIRST_LAYER = ("brim", "skirt", "custom", "prime tower", "wipe tower", "undefined")

_FEATURE_RE = re.compile(r"^;\s*FEATURE:\s*(.+?)\s*$")
_G1_RE = re.compile(r"^G[01]\s")
_TOK_RE = re.compile(r"([XYZEF])(-?\d*\.?\d+)")


def _mm_to_g(e_mm: float, density: float = PLA_DENSITY_G_CM3) -> float:
    return float(e_mm) * _FIL_AREA_MM2 / 1000.0 * float(density)


def _hull_area(points: np.ndarray) -> float:
    if points is None or len(points) < 3:
        return 0.0
    try:
        from scipy.spatial import ConvexHull

        return float(ConvexHull(points).volume)
    except Exception:
        return 0.0


def parse_gcode(gcode_path: Path, max_first_layer_pts: int = 60000) -> Dict[str, Any]:
    """Stream-parse a Bambu `.gcode`: per-feature extrusion (mm), first-layer area & XY hull."""
    gcode_path = Path(gcode_path)
    feat_e: Dict[str, float] = {}
    header: Dict[str, str] = {}
    feature = "undefined"
    layer = 0
    first_layer_h = 0.2
    first_layer_e = 0.0
    fl_pts: List[tuple] = []
    x = y = 0.0
    relative_e = True
    in_header = False
    with open(gcode_path, "r", encoding="utf-8", errors="ignore") as fp:
        for raw in fp:
            line = raw.rstrip("\n")
            if not line:
                continue
            c0 = line[0]
            if c0 == ";":
                if line.startswith("; HEADER_BLOCK_START"):
                    in_header = True
                    continue
                if line.startswith("; HEADER_BLOCK_END"):
                    in_header = False
                    continue
                if in_header and ":" in line:
                    k, v = line[1:].split(":", 1)
                    header[k.strip()] = v.strip()
                    continue
                if line.startswith("; CHANGE_LAYER"):
                    layer += 1
                    continue
                if layer == 1 and line.startswith("; LAYER_HEIGHT:"):
                    try:
                        first_layer_h = float(line.split(":", 1)[1])
                    except ValueError:
                        pass
                    continue
                m = _FEATURE_RE.match(line)
                if m:
                    feature = m.group(1).strip().lower()
                continue
            if c0 == "M":
                if line.startswith("M82"):
                    relative_e = False
                elif line.startswith("M83"):
                    relative_e = True
                continue
            if c0 != "G" or not _G1_RE.match(line):
                continue
            code = line.split(";", 1)[0]
            e = None
            nx, ny = x, y
            for tk, tv in _TOK_RE.findall(code):
                if tk == "X":
                    nx = float(tv)
                elif tk == "Y":
                    ny = float(tv)
                elif tk == "E":
                    e = float(tv)
            if e is not None and e > 0.0 and relative_e and layer >= 1:
                feat_e[feature] = feat_e.get(feature, 0.0) + e
                if layer == 1 and not any(feature.startswith(nm) for nm in NON_MODEL_FIRST_LAYER):
                    first_layer_e += e
                    if len(fl_pts) < max_first_layer_pts:
                        fl_pts.append((nx, ny))
            x, y = nx, ny

    support_e = sum(v for k, v in feat_e.items() if k.startswith("support"))
    total_e = sum(feat_e.values())
    pts = np.asarray(fl_pts, dtype=np.float64) if fl_pts else np.zeros((0, 2))
    return {
        "feature_extrusion_mm": {k: round(v, 2) for k, v in sorted(feat_e.items())},
        "support_extrusion_mm": round(support_e, 2),
        "total_extrusion_mm": round(total_e, 2),
        "support_g": round(_mm_to_g(support_e), 3),
        "extruded_g": round(_mm_to_g(total_e), 3),
        "first_layer_height_mm": first_layer_h,
        "first_layer_area_mm2": round(first_layer_e * _FIL_AREA_MM2 / max(first_layer_h, 0.05), 1),
        "first_layer_hull_mm2": round(_hull_area(pts), 1),
        "first_layer_points": pts,
        "header": header,
        "layers": layer,
    }


def tip_stability(first_layer_pts: np.ndarray, cg_xy: Sequence[float], cg_z: float) -> Dict[str, float]:
    """Distance from CG ground projection to the contact convex-hull boundary vs. CG height."""
    out = {"cg_height_mm": round(float(cg_z), 2), "cg_margin_mm": 0.0, "tip_stability_ratio": 0.0, "tip_angle_deg": 0.0}
    if first_layer_pts is None or len(first_layer_pts) < 3:
        return out
    try:
        from scipy.spatial import ConvexHull
        from shapely.geometry import Point, Polygon

        h = ConvexHull(first_layer_pts)
        poly = Polygon(first_layer_pts[h.vertices])
        p = Point(float(cg_xy[0]), float(cg_xy[1]))
        d = float(poly.exterior.distance(p))
        if not poly.contains(p):
            d = -d
        ratio = d / max(float(cg_z), 1e-3)
        out.update({
            "cg_margin_mm": round(d, 2),
            "tip_stability_ratio": round(ratio, 3),
            "tip_angle_deg": round(math.degrees(math.atan2(d, max(float(cg_z), 1e-3))), 2),
        })
    except Exception:
        pass
    return out


def _run_bambu_until_result(bs: Path, args: List[str], result_json: Path, timeout: float, settle_s: float = 2.5) -> int:
    """
    Run Bambu Studio CLI WITHOUT pipe capture and return as soon as the process exits OR
    `result.json` exists and has been stable for `settle_s` (Bambu CLI occasionally finishes
    slicing in ~1 s but then hangs forever in process teardown -> never block on it).
    """
    proc = subprocess.Popen([str(bs), *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    rc: Optional[int] = None
    while True:
        rc = proc.poll()
        if rc is not None:
            return int(rc)
        if result_json.exists() and (time.time() - result_json.stat().st_mtime) >= settle_s:
            try:
                json.loads(result_json.read_text(encoding="utf-8", errors="ignore"))
                rc = 0
                break
            except Exception:
                pass
        if time.time() - t0 > timeout:
            rc = -9
            break
        time.sleep(0.25)
    try:
        proc.kill()
    except Exception:
        pass
    return int(rc)


def slice_3mf(
    path_3mf: Path,
    outdir: Optional[Path] = None,
    *,
    bed_mm: Sequence[float] = (256.0, 256.0),
    plate: int = 0,
    timeout: int = 600,
    retries: int = 1,
    keep_gcode: bool = False,
    object_cg: Optional[Dict[str, Sequence[float]]] = None,
) -> Dict[str, Any]:
    """
    Slice `path_3mf` (all plates by default) in real Bambu Studio CLI and return per-plate telemetry.

    `object_cg`: optional `{object_name: (cg_x_rel, cg_y_rel, cg_z)}` where `cg_x_rel/cg_y_rel`
    are measured from the object's XY bounding-box minimum corner (as placed), used for
    CG height / tip-over stability against the REAL gcode first-layer contact hull.
    """
    path_3mf = Path(path_3mf)
    bs = find_bambu_studio_exe()
    own_tmp = outdir is None
    od = Path(tempfile.mkdtemp(prefix="pc_slice_")) if own_tmp else Path(outdir)
    od.mkdir(parents=True, exist_ok=True)
    res: Dict[str, Any] = {"ok": False, "file": str(path_3mf), "plates": [], "warnings": [], "return_code": None}
    try:
        data = None
        rc = None
        t0 = time.time()
        for attempt in range(max(1, retries + 1)):
            for f in od.glob("plate_*.gcode"):
                f.unlink()
            rj = od / "result.json"
            if rj.exists():
                rj.unlink()
            with acquire_bambu_cli_lock(timeout_s=max(600.0, timeout * 3.0)):
                rc = _run_bambu_until_result(bs, ["--slice", str(int(plate)), "--outputdir", str(od), str(path_3mf)], rj, timeout)
            if rj.exists():
                data = json.loads(rj.read_text(encoding="utf-8", errors="ignore"))
                # Deterministic slicer verdicts (success OR e.g. G-code conflicts) are final;
                # only retry transient CLI failures that produced no result.json at all.
                break
            time.sleep(1.0)
        res["slice_wall_s"] = round(time.time() - t0, 2)
        if data is None:
            res["return_code"] = rc
            res["warnings"].append({"plate": plate, "warning_message": f"SLICER_ERROR: no result.json (rc={rc})"})
            return res
        res["return_code"] = int(data.get("return_code", rc if rc is not None else -1))
        bed_area = float(bed_mm[0]) * float(bed_mm[1])
        sliced = data.get("sliced_plates", []) or []
        # result.json object bboxes are in GLOBAL multi-plate coordinates (plates tiled on a
        # 1.2 x bed pitch grid); gcode is plate-local -> fold bboxes back onto the plate.
        for sp in sliced:
            for o in sp.get("objects", []) or []:
                bb = o.get("bbox") or {}
                if not bb:
                    continue
                for ax, dim, size in (("x", "width", float(bed_mm[0])), ("y", "depth", float(bed_mm[1]))):
                    pitch = 1.2 * size
                    c = float(bb[ax]) + 0.5 * float(bb.get(dim, 0.0))
                    k = round((c - 0.5 * size) / pitch)
                    bb[ax] = float(bb[ax]) - k * pitch
        for idx, sp in enumerate(sliced, 1):
            pid = int(sp.get("id", idx))
            wm = (sp.get("warning_message") or "").strip()
            fil_g = float(sum(float(f.get("total_used_g", 0.0)) for f in sp.get("filaments", []) or []))
            objs = sp.get("objects", []) or []
            gpath = od / f"plate_{pid}.gcode"
            g = parse_gcode(gpath) if gpath.exists() else None
            sup_g = float(g["support_g"]) if g else 0.0
            if fil_g <= 0.0 and g is not None:
                # A1 Mini result.json omits per-filament grams -> fall back to gcode header / extrusion integral
                try:
                    fil_g = float(str(g["header"].get("total filament weight [g]", "0")).split(",")[0])
                except ValueError:
                    fil_g = 0.0
                if fil_g <= 0.0:
                    fil_g = float(g["extruded_g"])
            # Union of placed object rectangles (exact rectangle union via shapely)
            util = 0.0
            try:
                from shapely.geometry import box
                from shapely.ops import unary_union

                rects = [box(o["bbox"]["x"], o["bbox"]["y"], o["bbox"]["x"] + o["bbox"]["width"], o["bbox"]["y"] + o["bbox"]["depth"]) for o in objs]
                util = float(unary_union(rects).area) / bed_area if rects else 0.0
            except Exception:
                pass
            plate_rep: Dict[str, Any] = {
                "plate": pid,
                "warning_message": wm,
                "print_time_min": round(float(sp.get("total_predication", 0.0)) / 60.0, 2),
                "filament_g": round(fil_g, 3),
                "support_g": round(sup_g, 3),
                "support_pct": round(100.0 * sup_g / max(fil_g, 1e-6), 2),
                "first_layer_area_mm2": g["first_layer_area_mm2"] if g else 0.0,
                "first_layer_hull_mm2": g["first_layer_hull_mm2"] if g else 0.0,
                "bbox_utilization": round(util, 4),
                "objects": [
                    {"name": o.get("name"), "bbox": {k: round(float(v), 3) for k, v in (o.get("bbox") or {}).items()}}
                    for o in objs
                ],
                "feature_times_s": {k: round(float(v), 1) for k, v in (sp.get("feature_type_times") or {}).items()},
                "gcode_layers": g["layers"] if g else 0,
            }
            # CG / tip-over stability (single-object plates use real first-layer hull; multi-object -> per object bbox hull)
            if object_cg and g is not None and len(objs) >= 1:
                stab = []
                for o in objs:
                    cg = object_cg.get(str(o.get("name")))
                    if cg is None:
                        continue
                    bb = o["bbox"]
                    pts = g["first_layer_points"]
                    if len(objs) > 1 and len(pts):
                        inb = (
                            (pts[:, 0] >= bb["x"] - 1.0) & (pts[:, 0] <= bb["x"] + bb["width"] + 1.0)
                            & (pts[:, 1] >= bb["y"] - 1.0) & (pts[:, 1] <= bb["y"] + bb["depth"] + 1.0)
                        )
                        pts = pts[inb]
                    st = tip_stability(pts, (bb["x"] + float(cg[0]), bb["y"] + float(cg[1])), float(cg[2]))
                    st["name"] = o.get("name")
                    stab.append(st)
                plate_rep["stability"] = stab
            if wm:
                res["warnings"].append({"plate": pid, "warning_message": wm})
            res["plates"].append(plate_rep)
            if not keep_gcode and gpath.exists():
                try:
                    gpath.unlink()
                except OSError:
                    pass
        if res["return_code"] != 0 or not sliced:
            res["warnings"].append({
                "plate": plate,
                "warning_message": f"SLICER_ERROR: rc={res['return_code']} plates={len(sliced)} {(data.get('error_string') or '').strip()}",
            })
        res["ok"] = res["return_code"] == 0 and len(sliced) >= 1 and not res["warnings"]
        res["totals"] = {
            "plates": len(res["plates"]),
            "print_time_min": round(sum(p["print_time_min"] for p in res["plates"]), 2),
            "filament_g": round(sum(p["filament_g"] for p in res["plates"]), 3),
            "support_g": round(sum(p["support_g"] for p in res["plates"]), 3),
        }
        res["totals"]["support_pct"] = round(100.0 * res["totals"]["support_g"] / max(res["totals"]["filament_g"], 1e-6), 2)
        return res
    finally:
        if own_tmp:
            shutil.rmtree(od, ignore_errors=True)


__all__ = ["parse_gcode", "slice_3mf", "tip_stability", "SUPPORT_FEATURES"]
