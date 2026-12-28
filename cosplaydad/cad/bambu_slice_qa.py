#!/usr/bin/env python3
"""
cosplaydad.cad.bambu_slice_qa
=============================
Ground-truth Bambu Studio CLI slicer QA & zero-floating-region auto-closure engine.

Runs the real Bambu Studio executable (`--slice`) against `.3mf` build plates or
in-memory `manifold3d.Manifold` parts to detect and eliminate MakerWorld's
"It seems object X has floating regions. Please re-orient the object or enable
support generation." rejection popup — while preserving watertightness (`0/0/0/1`),
dead-flat `Z = 0` PEI adhesion, crisp architectural silhouettes, and the upright
`COSPLAY / DAD 3D` Primary Armorer's Shield Maker's Mark.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from shapely.geometry import Polygon
from shapely.ops import nearest_points, unary_union

from cosplaydad.cad import pack_3mf
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock

BAMBU_CLI_LOCK_PATH = Path(tempfile.gettempdir()) / "cd3d_bambu_cli.lock"


def acquire_bambu_cli_lock(timeout_s: float = 1200.0):
    """Cross-process re-entrant mutex for `bambu-studio.exe --slice` invocations."""
    return acquire_blender_gpu_lock(timeout_s=timeout_s, lock_path=BAMBU_CLI_LOCK_PATH)


DEFAULT_BAMBU_STUDIO_PATHS = (
    Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe"),
    Path(r"C:\Program Files (x86)\Bambu Studio\bambu-studio.exe"),
)


def find_bambu_studio_exe() -> Path:
    """Locate the installed Bambu Studio CLI executable."""
    try:
        from cosplaydad.config import BAMBU_STUDIO_EXE  # type: ignore[attr-defined]

        p = Path(BAMBU_STUDIO_EXE)
        if p.exists():
            return p
    except Exception:
        pass
    for p in DEFAULT_BAMBU_STUDIO_PATHS:
        if p.exists():
            return p
    raise FileNotFoundError("Could not find bambu-studio.exe in standard install locations.")


def count_underside_mark_holes(m: mf.Manifold, z_probe: float = 0.15) -> int:
    """Count negative-area holes at `z_probe` (COSPLAY / DAD 3D shield yields >= 17 holes)."""
    holes = 0
    for pts in m.slice(float(z_probe)).to_polygons():
        if len(pts) >= 3:
            area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
            if area < -0.05:
                holes += 1
    return holes


def load_stl_as_manifold(stl_path: Path) -> mf.Manifold:
    """Load an STL file as a watertight `manifold3d.Manifold` grounded at `Z = 0`."""
    tm = trimesh.load(str(stl_path), force="mesh")
    m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )
    bb = m.bounding_box()
    if abs(float(bb[2])) > 1e-4:
        m = m.translate([0.0, 0.0, -float(bb[2])])
    return m


def audit_3mf_bambu_warnings(
    path_3mf: Path,
    plate: int = 0,
    timeout: int = 180,
    retries: int = 2,
) -> Dict[str, Any]:
    """
    Slice a `.3mf` file in real Bambu Studio CLI (`--slice <plate>`, `0` = all plates)
    and return exact per-plate `warning_message` strings from `result.json`.

    FAIL-CLOSED: never reports `ok=True` unless `return_code == 0`, `plates_checked >= 1`,
    and every sliced plate has an empty `warning_message`. Automatically retries transient
    Bambu Studio CLI startup/lock hiccups.
    """
    import time as _time

    bs = find_bambu_studio_exe()
    path_3mf = Path(path_3mf)
    last_res: Dict[str, Any] = {}
    for attempt in range(max(1, int(retries) + 1)):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            with acquire_bambu_cli_lock(timeout_s=max(300.0, float(timeout) * 3.0)):
                proc = subprocess.run(
                    [str(bs), "--slice", str(int(plate)), "--outputdir", str(td_p), str(path_3mf)],
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )
            rj = td_p / "result.json"
            if not rj.exists():
                last_res = {
                    "ok": False,
                    "slicer_error": True,
                    "return_code": proc.returncode,
                    "plates_checked": 0,
                    "warnings": [{"plate": plate, "warning_message": f"SLICER_ERROR: no result.json (rc={proc.returncode})"}],
                }
            else:
                data = json.loads(rj.read_text(encoding="utf-8", errors="ignore"))
                sliced = data.get("sliced_plates", [])
                rc = data.get("return_code", proc.returncode)
                warnings: List[Dict[str, Any]] = []
                for idx, sp in enumerate(sliced, 1):
                    wm = (sp.get("warning_message") or "").strip()
                    if wm:
                        warnings.append({"plate": sp.get("index", idx), "warning_message": wm})
                if rc != 0 or len(sliced) == 0:
                    err_msg = (data.get("error_string") or "").strip()
                    warnings.append({
                        "plate": plate,
                        "warning_message": f"SLICER_ERROR: rc={rc}, plates={len(sliced)} {err_msg}".strip(),
                    })
                    last_res = {
                        "ok": False,
                        "slicer_error": True,
                        "return_code": rc,
                        "plates_checked": len(sliced),
                        "warnings": warnings,
                    }
                else:
                    return {
                        "ok": len(warnings) == 0,
                        "slicer_error": False,
                        "return_code": rc,
                        "plates_checked": len(sliced),
                        "warnings": warnings,
                    }
        if attempt < retries:
            _time.sleep(1.5)
    return last_res


def audit_stl_bambu_warning(
    stl_path: Path,
    label: Optional[str] = None,
    *,
    overrides: Optional[Dict[str, str]] = None,
    verify_runs: int = 1,
    timeout: int = 60,
) -> str:
    """
    Pack an existing STL file from disk (zero mesh round-trip!) into a temp P2S `.3mf`
    (`0.20mm Standard`, zero supports, zero brim) and slice it `verify_runs` consecutive
    times in real Bambu Studio CLI. Fails fast on the first warning or slicer error.
    """
    stl_path = Path(stl_path)
    lbl = label or stl_path.stem
    safe_label = "".join(c if (c.isalnum() or c in "_-") else "_" for c in lbl)
    ov = {
        "wall_loops": "2",
        "sparse_infill_density": "10%",
        "sparse_infill_pattern": "gyroid",
        "brim_type": "no_brim",
    }
    if overrides:
        ov.update(overrides)
    proj_ov = {"enable_support": "0"}
    if str(ov.get("enable_support", "0")) == "0":
        ov.pop("enable_support", None)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        out_3mf = td_p / f"{safe_label}.3mf"
        manifest = {
            "title": safe_label,
            "output": str(out_3mf),
            "filaments": ["#7D8085"],
            "quality": "standard_020",
            "audit": False,
            "project_overrides": proj_ov,
            "plates": [
                {
                    "name": safe_label,
                    "color": "#7D8085",
                    "filament_idx": 1,
                    "preset": "zero_support",
                    "overrides": ov,
                    "objects": [{"stl": str(stl_path), "name": safe_label, "x": 128.0, "y": 128.0}],
                }
            ],
        }
        mp = td_p / "manifest.json"
        mp.write_text(json.dumps(manifest), encoding="utf-8")
        pack_3mf.pack_from_manifest(mp, run_audit_override=False)
        for _ in range(max(1, int(verify_runs))):
            res = audit_3mf_bambu_warnings(out_3mf, plate=1, timeout=timeout)
            if not res.get("ok"):
                if res.get("warnings"):
                    return str(res["warnings"][0]["warning_message"])
                return f"SLICER_ERROR: {res}"
        return ""


def audit_manifold_bambu_warning(
    m: mf.Manifold,
    label: str = "part",
    *,
    overrides: Optional[Dict[str, str]] = None,
    keep_largest_island: bool = True,
    verify_runs: int = 1,
    timeout: int = 60,
) -> str:
    """
    Slice an in-memory `Manifold` on a `0.20mm Standard @BBL P2S` plate with zero supports
    and zero brim in real Bambu Studio CLI; returns `""` when 100% clean across all
    `verify_runs` consecutive runs, or the first warning text.
    Exports via canonical `export_watertight_stl` so tested bytes match shipped disk bytes 1:1.
    """
    from cosplaydad.cad.stl_io import export_watertight_stl

    safe_label = "".join(c if (c.isalnum() or c in "_-") else "_" for c in label)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        stl_p = td_p / f"{safe_label}.stl"
        export_watertight_stl(m, stl_p, keep_largest_island=keep_largest_island, ground_z=True)
        return audit_stl_bambu_warning(
            stl_p, label=safe_label, overrides=overrides, verify_runs=verify_runs, timeout=timeout
        )


def _cs_to_shapely(cs: mf.CrossSection):
    outers, holes = [], []
    for pts in cs.to_polygons():
        if len(pts) < 3:
            continue
        area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
        if area > 1e-4:
            outers.append(Polygon(pts))
        elif area < -1e-4:
            holes.append(Polygon(pts[::-1]))
    if not outers:
        return Polygon()
    u = unary_union([p.buffer(0) for p in outers])
    if holes:
        u = u.difference(unary_union([h.buffer(0) for h in holes]))
    return u.buffer(0)


def _apply_miter_drift_underfillets(
    m: mf.Manifold,
    *,
    dz: float = 0.20,
    slope_deg: float = 36.0,
    z_protect: float = 0.90,
    hole_min_mm2: float = 3.0,
    simp_mm: float = 0.05,
    min_comp_area: float = 0.01,
    min_added_area: float = 0.01,
    exclude_mark_on_base: bool = True,
) -> mf.Manifold:
    """
    Mode A: Component-Aware Miter Drift Underfillets (`<= 36 deg` micro-chamfers that drift
    floating islands toward the nearest body wall via Shapely `nearest_points`).
    """
    bb = m.bounding_box()
    zmin, zmax = float(bb[2]), float(bb[5])
    zs = np.arange(zmin + z_protect, zmax - 0.02, dz)
    if len(zs) < 3:
        return m
    slices = [m.slice(float(z)).simplify(simp_mm) for z in zs]
    dr = dz * float(np.tan(np.radians(slope_deg)))

    n = len(zs)
    A: List[mf.CrossSection] = [mf.CrossSection()] * n
    A[n - 1] = slices[n - 1]
    slabs: List[mf.Manifold] = []

    for k in range(n - 2, -1, -1):
        hole_cs = None
        if hole_min_mm2 > 0.0:
            hole_polys = []
            for pts in slices[k].to_polygons():
                if len(pts) >= 3:
                    a = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
                    if a < -hole_min_mm2:
                        hole_polys.append(pts[::-1])
            if hole_polys:
                hc = mf.CrossSection(hole_polys)
                hole_cs = hc.offset(-0.6, mf.JoinType.Round) if hole_min_mm2 >= 8.0 else hc

        sk_buf = slices[k].offset(0.18, mf.JoinType.Miter, 2.0)
        prop_parts: List[mf.CrossSection] = []
        sk_shp = None

        for comp in A[k + 1].decompose():
            if comp.area() < min_comp_area:
                continue
            shrunk = comp.offset(-dr, mf.JoinType.Miter, 2.0).simplify(simp_mm)
            if shrunk.area() > 0.02 and (shrunk ^ sk_buf).area() > 0.01:
                prop_parts.append(shrunk)
            else:
                if sk_shp is None:
                    sk_shp = _cs_to_shapely(slices[k])
                c_shp = _cs_to_shapely(comp)
                if not c_shp.is_empty and not sk_shp.is_empty:
                    p1, p2 = nearest_points(c_shp, sk_shp)
                    vx, vy = p2.x - p1.x, p2.y - p1.y
                    dist = float(np.hypot(vx, vy))
                    if dist > 1e-4:
                        step = min(dr, dist)
                        prop_parts.append(comp.translate([vx * (step / dist), vy * (step / dist)]))
                    else:
                        prop_parts.append(comp)
                else:
                    prop_parts.append(comp)

        prop = mf.CrossSection.batch_boolean(prop_parts, mf.OpType.Add).simplify(simp_mm) if prop_parts else mf.CrossSection()
        if hole_cs is not None and not hole_cs.is_empty() and not prop.is_empty():
            prop = prop - hole_cs

        A[k] = (slices[k] + prop).simplify(simp_mm)
        added = (prop - slices[k]).simplify(simp_mm)
        if added.area() > min_added_area:
            slabs.append(
                mf.Manifold.extrude(added.offset(0.06, mf.JoinType.Miter, 2.0).simplify(simp_mm), dz + 0.08).translate(
                    [0.0, 0.0, float(zs[k]) - 0.04]
                )
            )

    extra_base = (A[0] - slices[0]).simplify(simp_mm)
    if extra_base.area() > min_added_area:
        cur_base = extra_base - mf.CrossSection.square([32.0, 29.0], True) if exclude_mark_on_base else extra_base
        if cur_base.area() > min_added_area:
            slabs.append(
                mf.Manifold.extrude(cur_base.offset(0.06, mf.JoinType.Miter, 2.0), float(zs[0]) + 0.06).translate(
                    [0.0, 0.0, -0.02]
                )
            )

    if not slabs:
        return m
    fillets = mf.Manifold.batch_boolean(slabs, mf.OpType.Add)
    zclip = mf.Manifold.cube([500.0, 500.0, 500.0]).translate([-250.0, -250.0, 0.0])
    return (m + fillets) ^ zclip


def _apply_golden_rule_underfillets(
    m: mf.Manifold,
    *,
    dz: float = 0.20,
    slope_deg: float = 34.0,
    z_start: float = 0.80,
    hole_min_mm2: float = 10.0,
    slab_simp: float = 0.04,
) -> mf.Manifold:
    """
    Mode B: Golden-Rule Embedded Underfillets — keeps disjoint local-minimum specks and
    thin tips unshrunk straight down until they reconnect solidly into `cur`, with fillets
    strictly embedded inside `A[k]` (zero outward bulge).
    """
    bb = m.bounding_box()
    z0, z1 = float(bb[2]), float(bb[5])
    dr = dz * float(np.tan(np.radians(slope_deg)))
    zs = np.arange(z0 + z_start, z1 + 0.001, dz)
    if len(zs) < 3:
        return m
    slices = [m.slice(float(z)).simplify(0.025) for z in zs]
    A: List[mf.CrossSection] = [mf.CrossSection()] * len(zs)
    A[-1] = slices[-1]

    for k in range(len(zs) - 2, -1, -1):
        cur, upper = slices[k], A[k + 1]
        if upper.is_empty():
            A[k] = cur
            continue
        shrunk = upper.offset(-dr, mf.JoinType.Round)
        extras = [c for c in upper.decompose() if (c ^ cur).is_empty() or c.offset(-dr, mf.JoinType.Round).is_empty()]
        prop = mf.CrossSection.batch_boolean([shrunk] + extras, mf.OpType.Add) if extras else shrunk
        if hole_min_mm2 > 0.0 and not prop.is_empty():
            hp = [
                pts[::-1]
                for pts in cur.to_polygons()
                if len(pts) >= 3
                and 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])) < -hole_min_mm2
            ]
            if hp:
                hi = mf.CrossSection(hp).offset(-0.65, mf.JoinType.Round)
                if not hi.is_empty():
                    prop = prop - hi
        A[k] = (cur + prop).simplify(0.025)

    slabs: List[mf.Manifold] = []
    bot_add = A[0] - slices[0]
    if not bot_add.is_empty() and bot_add.area() > 1e-4:
        slabs.append(
            mf.Manifold.extrude(bot_add.offset(0.08, mf.JoinType.Round).simplify(slab_simp), z_start + 0.05).translate(
                [0.0, 0.0, -0.02]
            )
        )
    for k in range(len(zs) - 1):
        added = A[k] - slices[k]
        if added.is_empty() or added.area() <= 1e-4:
            continue
        slab_cs = (A[k] ^ added.offset(0.40, mf.JoinType.Round)).simplify(slab_simp)
        if not slab_cs.is_empty():
            slabs.append(mf.Manifold.extrude(slab_cs, dz + 0.06).translate([0.0, 0.0, float(zs[k]) - 0.03]))

    if not slabs:
        return m
    fm = mf.Manifold.batch_boolean(slabs, mf.OpType.Add)
    zclip = mf.Manifold.cube([500.0, 500.0, 500.0]).translate([-250.0, -250.0, 0.0])
    return (m + fm) ^ zclip


def ensure_bambu_zero_floating_regions(
    m: mf.Manifold,
    label: str = "part",
    *,
    require_mark_holes: Optional[int] = None,
    verify_runs: int = 3,
    timeout: int = 60,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Guarantee ZERO Bambu Studio floating-region warnings on `m` across `verify_runs`
    consecutive slices (defeating multithreaded SupportSpotsGenerator borderline flakiness!)
    by stepping through the lightest-touch verified underfillet ladder.
    """
    v0 = max(1e-6, float(m.volume()))
    orig_holes = count_underside_mark_holes(m)
    min_holes = (max(1, orig_holes - 1) if orig_holes >= 15 else 0) if require_mark_holes is None else require_mark_holes

    # Step 0: Check untouched geometry first!
    w0 = audit_manifold_bambu_warning(m, label=f"{label}_orig", verify_runs=verify_runs, timeout=timeout)
    if not w0:
        return m, {
            "label": label,
            "mode": "untouched",
            "clean": True,
            "vol_delta_pct": 0.0,
            "tris": int(m.num_tri()),
            "mark_holes": orig_holes,
            "warning": "",
        }

    ladder = [
        ("A-36/0.20-crisp", lambda: _apply_miter_drift_underfillets(m, dz=0.20, slope_deg=36.0, z_protect=0.90, hole_min_mm2=3.0, simp_mm=0.05, min_comp_area=0.01, min_added_area=0.01, exclude_mark_on_base=True)),
        ("A-36/0.20-h10",   lambda: _apply_miter_drift_underfillets(m, dz=0.20, slope_deg=36.0, z_protect=0.85, hole_min_mm2=10.0, simp_mm=0.04, min_comp_area=1e-4, min_added_area=0.005, exclude_mark_on_base=False)),
        ("B-38/0.20",       lambda: _apply_golden_rule_underfillets(m, dz=0.20, slope_deg=38.0, hole_min_mm2=10.0)),
        ("B-34/0.20",       lambda: _apply_golden_rule_underfillets(m, dz=0.20, slope_deg=34.0, hole_min_mm2=10.0)),
        ("A-30/0.12",       lambda: _apply_miter_drift_underfillets(m, dz=0.12, slope_deg=30.0, z_protect=0.85, hole_min_mm2=10.0, simp_mm=0.04, min_comp_area=1e-4, min_added_area=0.005, exclude_mark_on_base=False)),
        ("B-30/0.12",       lambda: _apply_golden_rule_underfillets(m, dz=0.12, slope_deg=30.0, hole_min_mm2=10.0)),
        ("A-26/0.12-nh",    lambda: _apply_miter_drift_underfillets(m, dz=0.12, slope_deg=26.0, z_protect=0.85, hole_min_mm2=0.0, simp_mm=0.04, min_comp_area=1e-4, min_added_area=0.005, exclude_mark_on_base=False)),
        ("B-26/0.12-nh",    lambda: _apply_golden_rule_underfillets(m, dz=0.12, slope_deg=26.0, hole_min_mm2=0.0)),
        ("B-22/0.12-nh",    lambda: _apply_golden_rule_underfillets(m, dz=0.12, slope_deg=22.0, hole_min_mm2=0.0)),
        ("B-16/0.12-nh",    lambda: _apply_golden_rule_underfillets(m, dz=0.12, slope_deg=16.0, hole_min_mm2=0.0)),
    ]

    last_m, last_mode, last_w = m, "failed", w0
    for mode_name, builder in ladder:
        cand = builder()
        # Keep single largest watertight island grounded at Z=0
        comps = cand.decompose()
        if len(comps) > 1:
            cand = max(comps, key=lambda c: abs(float(c.volume())))
        holes = count_underside_mark_holes(cand)
        if min_holes > 0 and holes < min_holes:
            continue
        w = audit_manifold_bambu_warning(cand, label=f"{label}_{mode_name[:6]}", verify_runs=verify_runs, timeout=timeout)
        last_m, last_mode, last_w = cand, mode_name, w
        if not w:
            vp = round(100.0 * (float(cand.volume()) - v0) / v0, 2)
            return cand, {
                "label": label,
                "mode": mode_name,
                "clean": True,
                "vol_delta_pct": vp,
                "tris": int(cand.num_tri()),
                "mark_holes": holes,
                "warning": "",
            }

    vp = round(100.0 * (float(last_m.volume()) - v0) / v0, 2)
    return last_m, {
        "label": label,
        "mode": last_mode,
        "clean": False,
        "vol_delta_pct": vp,
        "tris": int(last_m.num_tri()),
        "mark_holes": count_underside_mark_holes(last_m),
        "warning": last_w,
    }


__all__ = [
    "find_bambu_studio_exe",
    "count_underside_mark_holes",
    "load_stl_as_manifold",
    "audit_3mf_bambu_warnings",
    "audit_stl_bambu_warning",
    "audit_manifold_bambu_warning",
    "ensure_bambu_zero_floating_regions",
    "main",
]


def main(argv: Optional[List[str]] = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(
        prog="cd3d qa --slicer",
        description="Real Bambu Studio CLI zero-floating-region slicer QA gate for .3mf or .stl files.",
    )
    ap.add_argument("target", type=Path, help="Path to .3mf build plate or .stl mesh")
    ap.add_argument("--plate", type=int, default=0, help="Plate index for .3mf slicing (0 = all plates)")
    ap.add_argument("--verify-runs", type=int, default=1, help="Consecutive slicer runs for .stl check")
    ap.add_argument("--timeout", type=int, default=180, help="Per-slice timeout in seconds")
    ap.add_argument("--json", action="store_true", help="Emit structured JSON report")
    args = ap.parse_args(argv)

    target = Path(args.target)
    if not target.exists():
        print(f"ERROR: Target file not found: {target}")
        return 2

    if target.suffix.lower() == ".3mf":
        res = audit_3mf_bambu_warnings(target, plate=args.plate, timeout=args.timeout)
        ok = bool(res.get("ok"))
    elif target.suffix.lower() == ".stl":
        warn = audit_stl_bambu_warning(target, verify_runs=args.verify_runs, timeout=args.timeout)
        ok = not bool(warn)
        res = {"ok": ok, "file": str(target), "warning": warn}
    else:
        print(f"ERROR: Unsupported target extension {target.suffix!r} (expected .3mf or .stl)")
        return 2

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        if ok:
            print(f"[bambu_slice_qa] PASS: 0 floating-region/slicer warnings on {target.name}")
        else:
            print(f"[bambu_slice_qa] FAIL on {target.name}: {res.get('warnings') or res.get('warning')}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
