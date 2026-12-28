#!/usr/bin/env python3
"""
AutoLab Wave-1 CAD "Ferrari" Domain Verifiers (`ferrari_domain_verifiers.py`)
=============================================================================
Lazy-loaded, fail-closed, multi-domain verification registry wiring the 5 graduated
Wave-1 CAD engines into AutoLab's closed evaluation loop:

  1. `verify_printcraft_slicer`   -> `printcraft_optimizer` + `gcode_telemetry` + `bambu_slice_qa` + `kit_packer`
  2. `verify_mechanism_kinematics`-> `kinematic_stress` (+ `mech_lego` primitives)
  3. `verify_wearable_ergo`       -> `cosplaydad.cad.ergonomics` (mask fit, FOV, wall uniformity, articulated flexion)
  4. `verify_mechatronics_conduit`-> `cosplaydad.cad.mechatronics` (virtual-ball passability, keepouts, USB-C)
  5. `verify_surface_and_inlay`   -> `surface_craft_v2` (0.4 mm FDM nozzle survival) + `paint_groove_inlay`

Supports 6 AutoLab domains via `DomainVerifierRegistry`:
  `weapon`, `terrain`, `mechanism`, `wearable`, `mechatronics`, `surface_craft`

Cold-import discipline: ONLY Python stdlib is imported at module load time (< 15 ms).
All heavy CAD/CV/slicer libraries (`manifold3d`, `trimesh`, `numpy`, `scipy`,
`shapely`, `cosplaydad.cad.*`) are loaded lazily inside verifier functions.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

SUPPORTED_DOMAINS: Tuple[str, ...] = (
    "weapon",
    "terrain",
    "mechanism",
    "wearable",
    "mechatronics",
    "surface_craft",
)

STANDARD_BAMBU_PRESETS: Tuple[str, ...] = (
    "0.20mm Standard @BBL P2S",
    "0.20mm Standard @BBL A1M",
)

DEFAULT_CACHE_DIR = Path(tempfile.gettempdir()) / "cd3d_autolab_ferrari_cache"


# ==============================================================================
# Standardized Fail-Closed Verification Result Schema
# ==============================================================================
@dataclass
class VerifierResult:
    """Normalized, JSON-serializable output from any single Wave-1 Ferrari verifier."""

    verifier: str
    qa_pass: bool
    score: float  # 0.0 - 100.0
    metrics: Dict[str, Any] = field(default_factory=dict)
    failures: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    bottleneck_hints: List[str] = field(default_factory=list)
    real_wave1_modules: List[str] = field(default_factory=list)
    elapsed_s: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return _json_clean(asdict(self))


@dataclass
class DomainSuiteResult:
    """Aggregated fail-closed output from `DomainVerifierRegistry.verify(...)`."""

    domain: str
    qa_pass: bool
    ferrari_score: float  # 0.0 - 100.0
    verifiers: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    failures: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    bottleneck_hints: List[str] = field(default_factory=list)
    real_wave1_modules: List[str] = field(default_factory=list)
    elapsed_s: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return _json_clean(asdict(self))


def _json_clean(obj: Any) -> Any:
    """Recursively convert numpy scalars/arrays and Paths to native JSON types."""
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): _json_clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_clean(v) for v in obj]
    # Handle numpy scalars/arrays without importing numpy eagerly
    tname = type(obj).__module__
    if tname.startswith("numpy"):
        if hasattr(obj, "item") and getattr(obj, "ndim", 0) == 0:
            return obj.item()
        if hasattr(obj, "tolist"):
            return _json_clean(obj.tolist())
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj


def _clamp_score(v: float) -> float:
    return round(max(0.0, min(100.0, float(v))), 2)


def _file_fingerprint(path: Path) -> str:
    st = path.stat()
    raw = f"{path.resolve()}|{st.st_size}|{int(st.st_mtime_ns)}".encode("utf-8")
    return hashlib.sha1(raw).hexdigest()[:16]


def _manifold_fingerprint(m: Any) -> str:
    import numpy as np

    mesh = m.to_mesh()
    h = hashlib.sha1()
    h.update(np.round(np.asarray(mesh.vert_properties[:, :3], dtype=np.float64), 3).tobytes())
    h.update(np.asarray(mesh.tri_verts, dtype=np.int64).tobytes())
    return h.hexdigest()[:16]


def _load_manifold_preserving_islands(target: Any) -> Tuple[Any, Any, Dict[str, Any]]:
    """
    Load an STL path or `manifold3d.Manifold` / `trimesh.Trimesh` WITHOUT silently
    dropping disconnected or floating islands!
    Returns `(manifold, trimesh_obj, topo_dict)`.
    """
    import manifold3d as mf
    import numpy as np
    import trimesh

    from cosplaydad.cad.mesh_qa import audit_stl_watertight

    topo: Dict[str, Any] = {}
    if isinstance(target, (str, Path)):
        p = Path(target)
        topo = audit_stl_watertight(p)
        tm = trimesh.load(str(p), force="mesh")
        verts = np.ascontiguousarray(tm.vertices, dtype=np.float32)
        faces = np.ascontiguousarray(tm.faces, dtype=np.uint32)
        mesh = mf.Mesh(vert_properties=verts, tri_verts=faces)
        m = mf.Manifold(mesh)
        if m.status() != mf.Error.NoError or m.is_empty():
            mesh2 = mf.Mesh(vert_properties=verts, tri_verts=faces)
            mesh2.merge()
            m = mf.Manifold(mesh2)
    elif isinstance(target, mf.Manifold):
        m = target
        mm = m.to_mesh()
        tm = trimesh.Trimesh(
            vertices=np.asarray(mm.vert_properties[:, :3], dtype=np.float64),
            faces=np.asarray(mm.tri_verts, dtype=np.int64),
            process=False,
        )
        edges = tm.edges_sorted
        if len(edges):
            _, counts = np.unique(edges, axis=0, return_counts=True)
            open_e = int(np.sum(counts == 1))
            nm_e = int(np.sum(counts > 2))
        else:
            open_e = nm_e = 0
        topo = {
            "open_edges": open_e,
            "nonmanifold_edges": nm_e,
            "triangles": int(len(tm.faces)),
            "is_closed_manifold": bool(
                m.status() == mf.Error.NoError and not m.is_empty() and open_e == 0 and nm_e == 0
            ),
        }
    elif isinstance(target, trimesh.Trimesh):
        tm = target
        verts = np.ascontiguousarray(tm.vertices, dtype=np.float32)
        faces = np.ascontiguousarray(tm.faces, dtype=np.uint32)
        mesh = mf.Mesh(vert_properties=verts, tri_verts=faces)
        mesh.merge()
        m = mf.Manifold(mesh)
        edges = tm.edges_sorted
        if len(edges):
            _, counts = np.unique(edges, axis=0, return_counts=True)
            open_e = int(np.sum(counts == 1))
            nm_e = int(np.sum(counts > 2))
        else:
            open_e = nm_e = 0
        topo = {
            "open_edges": open_e,
            "nonmanifold_edges": nm_e,
            "triangles": int(len(tm.faces)),
            "is_closed_manifold": bool(
                m.status() == mf.Error.NoError and not m.is_empty() and open_e == 0 and nm_e == 0
            ),
        }
    else:
        raise TypeError(f"Unsupported geometry target type: {type(target)}")

    return m, tm, topo


def _cache_get(cache_path: Path, key: str) -> Optional[Dict[str, Any]]:
    if not cache_path.is_file():
        return None
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        val = data.get(key)
        return val if isinstance(val, dict) else None
    except Exception:
        return None


def _cache_put(cache_path: Path, key: str, value: Dict[str, Any]) -> None:
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        data: Dict[str, Any] = {}
        if cache_path.is_file():
            try:
                data = json.loads(cache_path.read_text(encoding="utf-8"))
            except Exception:
                data = {}
        data[key] = _json_clean(value)
        tmp = cache_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        tmp.replace(cache_path)
    except Exception:
        pass


# ==============================================================================
# 1. SLICER-IN-THE-LOOP & DUAL-BED VERIFIER (`verify_printcraft_slicer`)
# ==============================================================================
def verify_printcraft_slicer(
    target: Union[Path, str, Any],
    *,
    printers: Sequence[str] = ("P2S", "A1M"),
    run_slicer: bool = True,
    slicer_timeout_s: int = 120,
    cache_dir: Optional[Path] = None,
    allow_multi_body: bool = False,
    allow_split_required: bool = True,
    require_zero_support: bool = False,
    require_a1m_fit: bool = False,
    max_support_pct: float = 35.0,
    check_maker_mark: bool = False,
    slice_proxy_max_tris: int = 80_000,
    label: Optional[str] = None,
) -> VerifierResult:
    """
    Slicer-in-the-loop dual-bed (`P2S 256 mm` + `A1 Mini 180 mm`) PrintCraft verifier.

    Executes real Wave-1 code paths:
      - `cosplaydad.cad.printcraft_optimizer` (`orientation_candidates`, `fits_any_orientation`,
        `solid_islands`, `split_to_fit`)
      - `cosplaydad.cad.kit_packer` (`PRINTERS`, `shelf_pack`, `pack_kit_3mf`, `audit_kit`, `read_3mf_printer`)
      - `cosplaydad.cad.gcode_telemetry` (`slice_3mf` via serialized `acquire_bambu_cli_lock`)
      - `cosplaydad.cad.bambu_slice_qa` (`count_underside_mark_holes` when `check_maker_mark=True`)
    """
    t0 = time.time()
    failures: List[str] = []
    warnings: List[str] = []
    hints: List[str] = []
    used_modules = [
        "cosplaydad.cad.printcraft_optimizer",
        "cosplaydad.cad.kit_packer",
        "cosplaydad.cad.gcode_telemetry",
        "cosplaydad.cad.bambu_slice_qa",
    ]

    from cosplaydad.cad import bambu_slice_qa as bsqa
    from cosplaydad.cad import gcode_telemetry as gt
    from cosplaydad.cad import kit_packer as kp
    from cosplaydad.cad import printcraft_optimizer as pco
    from cosplaydad.cad.stl_io import export_watertight_stl

    cdir = Path(cache_dir) if cache_dir is not None else DEFAULT_CACHE_DIR
    cache_file = cdir / "ferrari_slicer_cache.json"

    # ------------------------------------------------------------------
    # Branch A: Direct `.3mf` kit verification (plate_audit + preset + Bambu CLI)
    # ------------------------------------------------------------------
    if isinstance(target, (str, Path)) and Path(target).suffix.lower() == ".3mf":
        tmf_path = Path(target)
        if not tmf_path.is_file():
            return VerifierResult(
                verifier="printcraft_slicer",
                qa_pass=False,
                score=0.0,
                failures=[f"MISSING_3MF: {tmf_path}"],
                bottleneck_hints=["Provide an existing .3mf build-plate file."],
                real_wave1_modules=used_modules,
                elapsed_s=round(time.time() - t0, 3),
            )
        audit = kp.audit_kit(tmf_path)
        printer_info = kp.read_3mf_printer(tmf_path)
        preset = str(printer_info.get("print_settings_id") or "")
        if not audit.get("passed"):
            for fmsg in audit.get("failures") or ["plate_audit failed"]:
                failures.append(f"PLATE_AUDIT_FAIL: {fmsg}")
        if preset not in STANDARD_BAMBU_PRESETS:
            failures.append(
                f"NON_STANDARD_PRESET: got {preset!r}, expected one of {STANDARD_BAMBU_PRESETS}"
            )
            hints.append(
                "Repack .3mf using standard preset `0.20mm Standard @BBL P2S` or `0.20mm Standard @BBL A1M`."
            )

        bed_mm = (180.0, 180.0) if "A1M" in preset else (256.0, 256.0)
        slicer_res: Dict[str, Any] = {"skipped": True}
        if run_slicer:
            ckey = f"3mf|{_file_fingerprint(tmf_path)}|{bed_mm}"
            cached = _cache_get(cache_file, ckey)
            if cached is not None:
                slicer_res = {**cached, "cache_hit": True}
            else:
                try:
                    slicer_res = gt.slice_3mf(
                        tmf_path, bed_mm=bed_mm, plate=0, timeout=int(slicer_timeout_s), retries=1
                    )
                    slicer_res["cache_hit"] = False
                    if slicer_res.get("return_code") == 0:
                        _cache_put(cache_file, ckey, slicer_res)
                except FileNotFoundError as exc:
                    slicer_res = {"ok": False, "missing_exe": True, "warnings": [{"warning_message": f"BAMBU_EXE_NOT_FOUND: {exc}"}]}
                except subprocess.TimeoutExpired:
                    slicer_res = {"ok": False, "timed_out": True, "warnings": [{"warning_message": "SLICER_TIMEOUT"}]}
                except Exception as exc:
                    slicer_res = {"ok": False, "error": str(exc), "warnings": [{"warning_message": f"SLICER_EXC: {exc}"}]}

            if not slicer_res.get("ok"):
                if slicer_res.get("timed_out"):
                    failures.append(f"BAMBU_SLICER_TIMEOUT: exceeded {slicer_timeout_s}s on {tmf_path.name}")
                elif slicer_res.get("missing_exe"):
                    failures.append(f"BAMBU_EXE_NOT_FOUND: {slicer_res['warnings'][0]['warning_message']}")
                else:
                    for w in slicer_res.get("warnings") or []:
                        failures.append(f"BAMBU_SLICER_WARNING: {w.get('warning_message', w)}")
                    if not slicer_res.get("warnings"):
                        failures.append(f"BAMBU_SLICER_FAIL: rc={slicer_res.get('return_code')}")

        totals = slicer_res.get("totals") or {}
        sup_pct = float(totals.get("support_pct", 0.0))
        if run_slicer and slicer_res.get("ok") and sup_pct > max_support_pct:
            failures.append(f"EXCESSIVE_SUPPORT: {sup_pct:.1f}% > {max_support_pct:.1f}%")
            hints.append("Re-orient parts via `printcraft_optimizer.choose_orientation` or clamshell-split to cut support waste.")

        qa_pass = len(failures) == 0
        score = 100.0
        if not audit.get("passed"):
            score -= 40.0
        if preset not in STANDARD_BAMBU_PRESETS:
            score -= 20.0
        if run_slicer and not slicer_res.get("ok"):
            score -= 45.0
        score -= min(20.0, sup_pct * 0.5)
        if not qa_pass:
            score = min(score, 55.0)
        return VerifierResult(
            verifier="printcraft_slicer",
            qa_pass=qa_pass,
            score=_clamp_score(score),
            metrics={
                "target_kind": "3mf",
                "printer_settings": printer_info,
                "plate_audit": {"passed": audit.get("passed"), "failures": audit.get("failures")},
                "slicer": slicer_res,
                "totals": totals,
            },
            failures=failures,
            warnings=warnings,
            bottleneck_hints=hints,
            real_wave1_modules=used_modules,
            elapsed_s=round(time.time() - t0, 3),
        )

    # ------------------------------------------------------------------
    # Branch B: `.stl` or in-memory `manifold3d.Manifold` / `trimesh.Trimesh`
    # ------------------------------------------------------------------
    import manifold3d as mf
    import numpy as np

    m, tm, topo = _load_manifold_preserving_islands(target)
    lbl = label or (Path(target).stem if isinstance(target, (str, Path)) else "part")
    safe_lbl = "".join(c if (c.isalnum() or c in "_-") else "_" for c in str(lbl))[:48]

    if not topo.get("is_closed_manifold", False) or m.status() != mf.Error.NoError or m.is_empty():
        failures.append(
            f"NON_WATERTIGHT_MESH: open={topo.get('open_edges')} nm={topo.get('nonmanifold_edges')} status={m.status()}"
        )
        hints.append("Repair open/non-manifold edges via `export_watertight_stl` before slicing.")
        return VerifierResult(
            verifier="printcraft_slicer",
            qa_pass=False,
            score=0.0,
            metrics={"topology": topo},
            failures=failures,
            bottleneck_hints=hints,
            real_wave1_modules=used_modules,
            elapsed_s=round(time.time() - t0, 3),
        )

    bb_raw = m.bounding_box()
    dims_mm = [round(float(bb_raw[3] - bb_raw[0]), 2), round(float(bb_raw[4] - bb_raw[1]), 2), round(float(bb_raw[5] - bb_raw[2]), 2)]
    global_min_z = float(bb_raw[2])

    # Ground entire assembly by `-global_min_z` preserving exact relative Z offsets between islands!
    m_grounded = m.translate([0.0, 0.0, -global_min_z]) if abs(global_min_z) > 1e-4 else m
    islands = [c for c in pco.solid_islands(m_grounded) if abs(float(c.volume())) >= 1.0]
    n_islands = len(islands)

    # Detect true mid-air detached floating islands (`min_z > 0.35 mm` above grounded bed!)
    floating_islands: List[Dict[str, Any]] = []
    for idx_i, isl in enumerate(islands):
        ibb = isl.bounding_box()
        if float(ibb[2]) > 0.35:
            floating_islands.append({
                "island_index": idx_i,
                "min_z_mm": round(float(ibb[2]), 2),
                "volume_mm3": round(abs(float(isl.volume())), 2),
            })

    if floating_islands:
        failures.append(
            f"FLOATING_ISLAND_DETECTED: {len(floating_islands)} detached body(ies) hover above bed "
            f"(min_z={floating_islands[0]['min_z_mm']} mm)"
        )
        hints.append(
            "Eliminate or bridge floating disconnected islands to Z=0 (or fuse into main body) before print export."
        )
    if n_islands > 1 and not allow_multi_body and not floating_islands:
        warnings.append(f"MULTI_BODY_MESH: {n_islands} grounded solid islands detected.")

    # Optional Foundry Maker's Mark verification (COSPLAY / DAD 3D shield yields >= 15 holes at Z=0.15 mm)
    mark_holes: Optional[int] = None
    if check_maker_mark:
        mark_holes = int(bsqa.count_underside_mark_holes(m_grounded, z_probe=0.15))
        if mark_holes < 15:
            failures.append(f"MAKER_MARK_MISSING_OR_SHALLOW: found {mark_holes} holes at Z=0.15 mm (expected >= 15 for COSPLAY / DAD 3D shield)")
            hints.append("Embed full Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm) on Z=0 base via `cosplaydad.cad.maker_mark`.")

    # Dual-bed (`P2S 256mm` + `A1M 180mm`) fit & orientation analysis using REAL `printcraft_optimizer`!
    printer_objs = [kp.PRINTERS[pk] for pk in printers if pk in kp.PRINTERS]
    if not printer_objs:
        printer_objs = [kp.PRINTERS["P2S"], kp.PRINTERS["A1M"]]

    cands = pco.orientation_candidates(m_grounded, printer_objs, n_hull=10)
    as_is_cand = pco.evaluate_rotation(pco.m_to_tm(m_grounded), np.eye(3, dtype=np.float64), "as_is", printer_objs)

    dual_bed_fit: Dict[str, bool] = {}
    requires_split: Dict[str, bool] = {}
    best_by_printer: Dict[str, Optional[Dict[str, Any]]] = {}
    best_cand_obj: Dict[str, Any] = {}

    for pr in printer_objs:
        fitting = [c for c in cands if c.fits.get(pr.key)]
        if as_is_cand.fits.get(pr.key) and not fitting:
            fitting = [as_is_cand]
        fits = len(fitting) > 0
        dual_bed_fit[pr.key] = fits
        requires_split[pr.key] = not fits
        if fitting:
            bc = fitting[0]
            best_cand_obj[pr.key] = bc
            best_by_printer[pr.key] = bc.summary()
        else:
            best_by_printer[pr.key] = None

    if not dual_bed_fit.get("P2S", False) and not allow_split_required:
        failures.append(f"EXCEEDS_P2S_BED: extents={dims_mm} mm cannot fit P2S 256mm bed without splitting.")
        hints.append("Run `printcraft_optimizer.split_to_fit` with Goldilocks hex keys for multi-plate P2S/A1M fit.")
    if require_a1m_fit and not dual_bed_fit.get("A1M", False):
        failures.append(f"EXCEEDS_A1M_BED: extents={dims_mm} mm cannot fit A1 Mini 180mm bed.")
        hints.append("Scale or split part to fit A1 Mini 180mm bed envelope.")

    # Split-plan preview when oversized for P2S (real `printcraft_optimizer.split_to_fit` + `clamshell_split`!)
    split_preview: Optional[Dict[str, Any]] = None
    m_to_slice = m_grounded
    slice_mode = "as_is_whole"
    slice_printer = kp.PRINTERS["P2S"]
    src_fp_for_split = _file_fingerprint(Path(target)) if isinstance(target, (str, Path)) else _manifold_fingerprint(m_grounded)

    if not as_is_cand.fits.get("P2S", False):
        if dual_bed_fit.get("P2S", False) and "P2S" in best_cand_obj and not floating_islands:
            bc = best_cand_obj["P2S"]
            R_full = pco.rot_z(bc.yaw.get("P2S", 0.0)) @ bc.R
            m_to_slice = pco.ground_center(pco.apply_rot(m_grounded, R_full))
            slice_mode = f"oriented_{bc.tag}"
        elif allow_split_required and not floating_islands:
            split_ckey = f"split_preview_v2|{src_fp_for_split}|P2S"
            cached_sp = _cache_get(cache_file, split_ckey)
            lead_stl_cache = cdir / f"lead_{src_fp_for_split}.stl"
            if cached_sp is not None and lead_stl_cache.is_file():
                split_preview = dict(cached_sp)
                slice_mode = str(cached_sp.get("slice_mode", "split_lead_piece"))
                m_to_slice = pco.load_part(lead_stl_cache)
            else:
                m_split_src = m_grounded
                if int(m_split_src.num_tri()) > slice_proxy_max_tris:
                    prox = m_split_src.simplify(0.25)
                    if prox.status() == mf.Error.NoError and int(prox.num_tri()) > 200:
                        m_split_src = prox
                try:
                    sp = pco.split_to_fit(
                        m_split_src,
                        kp.PRINTERS["P2S"],
                        pco.SplitOptions(n_positions=7, clamshell=False, max_depth=3),
                    )
                    pieces = list(sp.get("pieces") or [])
                    seams = list(sp.get("seams") or [])
                    keys = list(sp.get("keys") or [])
                    clamshell_applied = False
                    if pieces:
                        lead = max(pieces, key=lambda c: abs(float(c.volume())))
                        # Try support-aware clamshell split (flat-face PEI zero-support rule for sculpted props!)
                        try:
                            cl = pco.clamshell_split(lead, kp.PRINTERS["P2S"], pco.SplitOptions(clamshell=True))
                        except Exception:
                            cl = None
                        if cl and cl.get("pieces"):
                            clamshell_applied = True
                            seams.append(cl["seam"])
                            keys.extend(cl.get("keys") or [])
                            lead = max(cl["pieces"], key=lambda c: abs(float(c.volume())))
                            pieces = [p for p in pieces if p is not lead] + list(cl["pieces"])

                        # Evaluate candidate orientations PLUS freshly cut flat seam-plane normals!
                        lead_tm = pco.m_to_tm(lead)
                        pc_cands = [c for c in pco.orientation_candidates(lead, [kp.PRINTERS["P2S"]], n_hull=8) if c.fits.get("P2S")]
                        for si, sm in enumerate(seams):
                            sn = np.asarray(sm.get("normal", [0.0, 0.0, 1.0]), dtype=np.float64)
                            nrm = float(np.linalg.norm(sn))
                            if nrm > 1e-6:
                                sn = sn / nrm
                                for sgn, s_lbl in ((1.0, "pos"), (-1.0, "neg")):
                                    R_s = pco.rot_align(sgn * sn, (0.0, 0.0, -1.0))
                                    cs = pco.evaluate_rotation(lead_tm, R_s, f"seam{si}_{s_lbl}", [kp.PRINTERS["P2S"]])
                                    if cs.fits.get("P2S"):
                                        pc_cands.append(cs)
                        pc_cands.sort(key=lambda c: c.heuristic)
                        if pc_cands:
                            pc0 = pc_cands[0]
                            m_to_slice = pco.ground_center(pco.apply_rot(lead, pco.rot_z(pc0.yaw["P2S"]) @ pc0.R))
                            slice_mode = f"split_lead_piece_{pc0.tag}"
                        else:
                            m_to_slice = pco.ground_center(lead)
                            slice_mode = "split_lead_piece"

                        split_preview = {
                            "printer": "P2S",
                            "pieces": len(pieces),
                            "seams": len(seams),
                            "goldilocks_keys": len(keys),
                            "clamshell_applied": clamshell_applied,
                            "slice_mode": slice_mode,
                            "all_pieces_fit_p2s": all(pco.fits_any_orientation(pc, kp.PRINTERS["P2S"]) for pc in pieces),
                        }
                        cdir.mkdir(parents=True, exist_ok=True)
                        export_watertight_stl(m_to_slice, lead_stl_cache, keep_largest_island=False, ground_z=True)
                        _cache_put(cache_file, split_ckey, split_preview)
                except Exception as exc:
                    warnings.append(f"SPLIT_PREVIEW_WARN: {exc}")

    # Real Bambu Studio CLI slicing (cached, timeout-guarded, serialized via `acquire_bambu_cli_lock`!)
    slicer_zero: Dict[str, Any] = {"skipped": True}
    slicer_supported: Optional[Dict[str, Any]] = None
    slicer_a1m: Optional[Dict[str, Any]] = None

    def _slice_manifold_real(
        m_part: Any,
        pr: Any,
        overrides: Dict[str, str],
        tag: str,
        preserve_islands: bool,
    ) -> Dict[str, Any]:
        # Simplify only if very dense AND no floating-island trap or PIP multi-body assembly is being preserved
        m_work = m_part
        if int(m_work.num_tri()) > slice_proxy_max_tris and not floating_islands and not preserve_islands:
            prox = m_work.simplify(0.15)
            if prox.status() == mf.Error.NoError and int(prox.num_tri()) > 200:
                pbb = prox.bounding_box()
                m_work = prox.translate([0.0, 0.0, -float(pbb[2])])

        fp_src = _file_fingerprint(Path(target)) if (isinstance(target, (str, Path)) and slice_mode == "as_is_whole") else _manifold_fingerprint(m_work)
        ckey = f"stl|{fp_src}|{slice_mode}|{pr.key}|{json.dumps(overrides, sort_keys=True)}|{preserve_islands}|{slice_proxy_max_tris}"
        hit = _cache_get(cache_file, ckey)
        if hit is not None:
            return {**hit, "cache_hit": True}

        with tempfile.TemporaryDirectory(prefix="ferrari_sl_") as td:
            td_p = Path(td)
            stl_p = td_p / f"{safe_lbl}_{tag}.stl"
            # CRITICAL: `keep_largest_island=False` always preserves floating islands, PIP bodies & internal voids!
            export_watertight_stl(
                m_work,
                stl_p,
                keep_largest_island=False,
                ground_z=not preserve_islands,
            )
            bb = m_work.bounding_box()
            w_mm = float(bb[3] - bb[0])
            d_mm = float(bb[4] - bb[1])
            h_mm = float(bb[5] - bb[2])
            if w_mm > pr.bed[0] - 2.0 * pr.edge_margin_mm or d_mm > pr.bed[1] - 2.0 * pr.edge_margin_mm or h_mm > pr.bed[2] - 1.0:
                return {
                    "ok": False,
                    "skipped_oversize": True,
                    "extents_mm": [round(w_mm, 1), round(d_mm, 1), round(h_mm, 1)],
                    "warnings": [{"warning_message": f"OVERSIZE_FOR_{pr.key}"}],
                }
            ov = pco.fit_brim(dict(overrides), w_mm, d_mm, pr)
            brim = float(ov.get("brim_width", "0")) if ov.get("brim_type", "no_brim") != "no_brim" else 0.0
            item = {"name": f"{safe_lbl}_{tag}", "stl": str(stl_p), "w": w_mm, "d": d_mm, "brim": brim, "overrides": ov}
            plates = kp.shelf_pack([item], pr)
            tmf = td_p / f"{safe_lbl}_{tag}_{pr.key}.3mf"
            kp.pack_kit_3mf(plates, pr, tmf, f"{safe_lbl}_{tag}")
            tm_p = pco.m_to_tm(m_work)
            cg = np.asarray(tm_p.center_mass, float)
            tb = tm_p.bounds
            try:
                res = gt.slice_3mf(
                    tmf,
                    bed_mm=pr.bed[:2],
                    plate=1,
                    timeout=int(slicer_timeout_s),
                    retries=1,
                    object_cg={item["name"]: (cg[0] - tb[0][0], cg[1] - tb[0][1], cg[2] - tb[0][2])},
                )
            except FileNotFoundError as exc:
                return {"ok": False, "missing_exe": True, "warnings": [f"BAMBU_EXE_NOT_FOUND: {exc}"]}
            except subprocess.TimeoutExpired:
                return {"ok": False, "timed_out": True, "warnings": ["SLICER_TIMEOUT"]}
            except Exception as exc:
                return {"ok": False, "error": str(exc), "warnings": [f"SLICER_EXC: {exc}"]}

            pl = res["plates"][0] if res.get("plates") else {}
            out = {
                "ok": bool(res.get("ok")),
                "printer": pr.key,
                "process": pr.process,
                "return_code": res.get("return_code"),
                "slice_wall_s": res.get("slice_wall_s"),
                "warnings": [w.get("warning_message", str(w)) for w in (res.get("warnings") or [])],
                "print_time_min": pl.get("print_time_min", 0.0),
                "filament_g": pl.get("filament_g", 0.0),
                "support_g": pl.get("support_g", 0.0),
                "support_pct": pl.get("support_pct", 0.0),
                "first_layer_area_mm2": pl.get("first_layer_area_mm2", 0.0),
                "first_layer_hull_mm2": pl.get("first_layer_hull_mm2", 0.0),
                "bbox_utilization": pl.get("bbox_utilization", 0.0),
                "stability": (pl.get("stability") or [{}])[0],
                "gcode_layers": pl.get("gcode_layers", 0),
                "cache_hit": False,
            }
            if out.get("return_code") == 0:
                _cache_put(cache_file, ckey, out)
            return out

    if run_slicer:
        preserve = bool(floating_islands or n_islands > 1)
        # First slice ZERO-SUPPORT on P2S (detects floating regions + proves zero-support readiness!)
        slicer_zero = _slice_manifold_real(
            m_to_slice, slice_printer, dict(kp.ZERO_SUPPORT_OVERRIDES), "zs", preserve_islands=preserve
        )
        zs_warns = slicer_zero.get("warnings") or []
        has_floating_warn = any("floating" in str(w).lower() for w in zs_warns)

        if slicer_zero.get("timed_out"):
            failures.append(f"BAMBU_SLICER_TIMEOUT: exceeded {slicer_timeout_s}s on {slice_printer.key}")
            hints.append("Simplify mesh proxy or increase `slicer_timeout_s`.")
        elif slicer_zero.get("missing_exe"):
            failures.append(f"BAMBU_EXE_NOT_FOUND: {zs_warns[0] if zs_warns else 'bambu-studio.exe missing'}")
            hints.append("Install Bambu Studio or pass `run_slicer=False` on headless CI hosts.")
        elif not slicer_zero.get("ok"):
            if has_floating_warn and (require_zero_support or floating_islands):
                failures.append(f"BAMBU_FLOATING_REGIONS: {zs_warns[0]}")
                hints.append("Re-orient, bridge floating islands, or run `bambu_slice_qa.ensure_bambu_zero_floating_regions`.")
            elif not slicer_zero.get("skipped_oversize"):
                # Evaluate supported fallback (`tree(auto)`, build-plate only, brim 8 mm) when zero-support is not mandatory
                if not floating_islands:
                    slicer_supported = _slice_manifold_real(
                        m_to_slice, slice_printer, dict(kp.SUPPORTED_OVERRIDES), "sup", preserve_islands=preserve
                    )
                    if slicer_supported.get("timed_out"):
                        failures.append(f"BAMBU_SLICER_TIMEOUT_SUPPORTED: exceeded {slicer_timeout_s}s")
                    elif not slicer_supported.get("ok"):
                        failures.append(f"BAMBU_SLICER_FAILED_EVEN_SUPPORTED: {slicer_supported.get('warnings')}")
                    else:
                        # Compute exact Bambu-authoritative net support mass from `result.json` filament delta
                        # (avoids gcode deretraction double-counting on dense multi-branch tree supports!).
                        raw_sup_g = float(slicer_supported.get("support_g", 0.0))
                        sup_fil_g = float(slicer_supported.get("filament_g", 0.0))
                        zs_fil_g = float(slicer_zero.get("filament_g", 0.0))
                        if sup_fil_g > 0.0 and zs_fil_g > 0.0 and sup_fil_g >= zs_fil_g:
                            net_sup_g = round(min(raw_sup_g, sup_fil_g - zs_fil_g), 3)
                        else:
                            net_sup_g = raw_sup_g
                        net_sup_pct = round(100.0 * net_sup_g / max(sup_fil_g, 1e-6), 2) if sup_fil_g > 0.0 else float(slicer_supported.get("support_pct", 0.0))
                        slicer_supported["raw_gcode_support_g"] = raw_sup_g
                        slicer_supported["raw_gcode_support_pct"] = float(slicer_supported.get("support_pct", 0.0))
                        slicer_supported["net_support_g"] = net_sup_g
                        slicer_supported["net_support_pct"] = net_sup_pct
                        warnings.append(
                            f"REQUIRES_TREE_SUPPORTS: zero-support had warnings ({zs_warns[:1]}); "
                            f"supported uses {net_sup_pct:.1f}% net support ({net_sup_g:.1f}g / {sup_fil_g:.1f}g)."
                        )
                        hints.append("Consider `printcraft_optimizer.clamshell_split` or re-orientation to reach 0% supports.")
                        if net_sup_pct > max_support_pct:
                            failures.append(f"EXCESSIVE_SUPPORT: {net_sup_pct:.1f}% > {max_support_pct:.1f}%")
                else:
                    failures.append(f"BAMBU_FLOATING_REGIONS: {zs_warns[0] if zs_warns else 'slice failed'}")
        elif dual_bed_fit.get("A1M", False) and as_is_cand.fits.get("A1M", False) and not floating_islands:
            # Bonus dual-bed telemetry verification on A1 Mini (`0.20mm Standard @BBL A1M`)!
            slicer_a1m = _slice_manifold_real(
                m_to_slice, kp.PRINTERS["A1M"], dict(kp.ZERO_SUPPORT_OVERRIDES), "a1m_zs", preserve_islands=preserve
            )
            if slicer_a1m and not slicer_a1m.get("ok"):
                warnings.append(f"A1M_ZERO_SUPPORT_WARN: {slicer_a1m.get('warnings')}")

    # Compute normalized 0-100 PrintCraft score
    active_slice = slicer_supported if (slicer_supported and slicer_supported.get("ok")) else slicer_zero
    sup_pct_val = (
        float(active_slice.get("net_support_pct", active_slice.get("support_pct", 0.0)))
        if isinstance(active_slice, dict)
        else 0.0
    )
    score = 100.0
    if not dual_bed_fit.get("P2S", False):
        score -= 10.0 if (split_preview and split_preview.get("all_pieces_fit_p2s")) else 25.0
    if not dual_bed_fit.get("A1M", False):
        score -= 5.0
    if floating_islands:
        score -= 50.0
    if run_slicer:
        if slicer_zero.get("ok"):
            pass
        elif slicer_supported and slicer_supported.get("ok"):
            score -= min(20.0, 5.0 + 0.5 * sup_pct_val)
        else:
            score -= 45.0
    if as_is_cand.oh52_pct > 18.0 and not (slicer_zero.get("ok")):
        score -= min(10.0, (as_is_cand.oh52_pct - 18.0) * 0.3)

    qa_pass = len(failures) == 0
    if not qa_pass:
        score = min(score, 52.0)

    return VerifierResult(
        verifier="printcraft_slicer",
        qa_pass=qa_pass,
        score=_clamp_score(score),
        metrics={
            "target_kind": "mesh",
            "dims_mm": dims_mm,
            "triangles": int(topo.get("triangles", m.num_tri())),
            "solid_islands": n_islands,
            "floating_islands": floating_islands,
            "maker_mark_holes": mark_holes,
            "dual_bed_fit": dual_bed_fit,
            "requires_split": requires_split,
            "as_is_orientation": as_is_cand.summary(),
            "best_orientation_by_printer": best_by_printer,
            "split_preview": split_preview,
            "slice_mode": slice_mode,
            "slicer_zero_support": slicer_zero,
            "slicer_supported": slicer_supported,
            "slicer_a1m": slicer_a1m,
        },
        failures=failures,
        warnings=warnings,
        bottleneck_hints=hints,
        real_wave1_modules=used_modules,
        elapsed_s=round(time.time() - t0, 3),
    )


# ==============================================================================
# 2. MECHANISM KINEMATICS & ANISOTROPIC FDM STRESS (`verify_mechanism_kinematics`)
# ==============================================================================
def verify_mechanism_kinematics(
    target: Any,
    *,
    kinematic_model: Optional[Any] = None,
    stress_case: Optional[Any] = None,
    n_poses: int = 21,
    min_rom_deg: float = 25.0,
    target_sf: float = 2.5,
    enforce_stress_gate: bool = True,
    require_multi_body_for_mechanism: bool = False,
) -> VerifierResult:
    """
    Mechanism kinematics (clearance ROM, interference, compliant flexure strain) +
    anisotropic Z-layer FDM beam/cantilever stress verifier.

    Executes real Wave-1 code paths:
      - `cosplaydad.cad.kinematic_stress` (`sweep_kinematic_envelope`, `static_clearance_audit`,
        `infer_hinge_rom`, `solve_cantilever_stress`, `suggest_reinforcement`, `topology_report`)
      - `cosplaydad.cad.parts.mech_lego` (when a `MechPrimitive` is supplied)
    """
    t0 = time.time()
    failures: List[str] = []
    warnings: List[str] = []
    hints: List[str] = []
    used_modules = ["cosplaydad.cad.kinematic_stress"]

    from cosplaydad.cad import kinematic_stress as ks
    from cosplaydad.cad import printcraft_optimizer as pco

    metrics: Dict[str, Any] = {}

    # Detect `MechPrimitive` or `KinematicModel`
    prim = None
    kmodel = kinematic_model
    if hasattr(target, "model") and hasattr(target, "print_parts") and hasattr(target, "stress"):
        prim = target
        kmodel = target.model
        used_modules.append("cosplaydad.cad.parts.mech_lego")
    elif isinstance(target, ks.KinematicModel):
        kmodel = target

    # ------------------------------------------------------------------
    # Part A: Full Kinematic Travel-Envelope Sweep (if KinematicModel supplied)
    # ------------------------------------------------------------------
    sweep_rep: Optional[Dict[str, Any]] = None
    if kmodel is not None:
        sweep_rep = ks.sweep_kinematic_envelope(kmodel, n_poses=max(21, int(n_poses)), with_witness=True)
        metrics["kinematic_sweep"] = {
            "model": sweep_rep["model"],
            "n_poses": sweep_rep["n_poses"],
            "collision_free": sweep_rep["collision_free"],
            "total_interference_mm3": sweep_rep["total_interference_mm3"],
            "global_d_min_mm": sweep_rep["global_d_min_mm"],
            "pairs": [
                {
                    "pair": p["pair"],
                    "d_min_mm": p["d_min_mm"],
                    "max_interference_mm3": p["max_interference_mm3"],
                    "band": p["band"],
                    "worst_t": p["worst_t"],
                    "slop_risk": p["slop_risk"],
                    "fuse_risk_count": len(p["fuse_risk_poses"]),
                }
                for p in sweep_rep["pairs"]
            ],
            "flex": sweep_rep["flex"],
        }
        if not sweep_rep["collision_free"]:
            failures.append(
                f"KINEMATIC_COLLISION: total_interference={sweep_rep['total_interference_mm3']} mm^3 across {sweep_rep['n_poses']} poses"
            )
            hints.append("Increase moving clearance cavity via `CrossSection.offset(+0.30, Round)` or adjust pivot/stop angle.")
        for pr in sweep_rep["pairs"]:
            if pr["band"] == "COLLISION":
                failures.append(f"PAIR_COLLISION: {pr['pair']} max_vol={pr['max_interference_mm3']} mm^3 at t={pr['worst_t']}")
            elif pr["band"] == "FUSE_RISK":
                failures.append(f"FUSE_RISK: {pr['pair']} d_min={pr['d_min_mm']} mm < {ks.FUSE_RISK_MM} mm (will weld shut on FDM)")
                hints.append(f"Widen `{pr['pair']}` gap to Goldilocks band (0.25-0.45 mm).")
            elif pr["slop_risk"]:
                warnings.append(f"SLOP_RISK: {pr['pair']} d_min={pr['d_min_mm']} mm > {ks.SLOP_RISK_MM} mm")
        for fl in sweep_rep["flex"]:
            if not fl["strain_pass"] or fl["bottomed_out"]:
                failures.append(
                    f"FLEXURE_OVERSTRAIN: {fl['name']} peak_strain={fl['peak_strain_pct']}% >= 2.0% (bottomed={fl['bottomed_out']})"
                )
                hints.append(f"Lengthen or thin compliant flexure `{fl['name']}` so peak PLA bending strain < 2.0%.")

    # ------------------------------------------------------------------
    # Part B: Stress & Multi-Body PIP Audit (on MechPrimitive OR raw STL/Manifold)
    # ------------------------------------------------------------------
    stress_results: List[Dict[str, Any]] = []
    if prim is not None:
        plate_m = prim.plate()
        topo = ks.topology_report(plate_m, expected_bodies=prim.expected_bodies)
        metrics["topology"] = topo
        if not topo["watertight_pass"]:
            failures.append(f"MECH_TOPOLOGY_FAIL: sig={topo['signature']} expected_bodies={prim.expected_bodies}")
        for member_m, scase in prim.stress:
            sres = ks.solve_cantilever_stress(member_m, scase)
            sug = ks.suggest_reinforcement(member_m, scase, sres) if sres.get("ok") else {"suggestions": []}
            stress_results.append(_compact_stress(sres, sug))
        if prim.static_compliant:
            sc_reps = [sc.report() for sc in prim.static_compliant]
            metrics["static_compliant"] = sc_reps
            for scr in sc_reps:
                if not scr["strain_pass"]:
                    failures.append(f"STATIC_FLEX_FAIL: {scr['name']} strain={scr['peak_strain_pct']}%")
    elif target is not None and not isinstance(target, ks.KinematicModel):
        m, _tm, topo_stl = _load_manifold_preserving_islands(target)
        if not topo_stl.get("is_closed_manifold", False) or m.is_empty():
            failures.append(f"NON_WATERTIGHT_MECH: open={topo_stl.get('open_edges')} nm={topo_stl.get('nonmanifold_edges')}")
            return VerifierResult(
                verifier="mechanism_kinematics",
                qa_pass=False,
                score=0.0,
                metrics={"topology": topo_stl},
                failures=failures,
                bottleneck_hints=["Repair non-manifold mesh edges before running kinematic/stress audit."],
                real_wave1_modules=used_modules,
                elapsed_s=round(time.time() - t0, 3),
            )

        bodies = sorted(
            [b for b in pco.solid_islands(m) if abs(float(b.volume())) >= 1.0],
            key=lambda b: -float(b.volume()),
        )
        metrics["solid_bodies"] = len(bodies)
        metrics["topology"] = topo_stl

        if require_multi_body_for_mechanism and len(bodies) < 2 and kmodel is None:
            failures.append(f"SINGLE_BODY_FUSED_MECHANISM: expected >= 2 moving bodies, found {len(bodies)}")
            hints.append("Verify print-in-place hinge/joint clearance >= 0.28 mm so bodies do not fuse into 1 solid.")

        if len(bodies) > 1:
            sc = ks.static_clearance_audit(bodies)
            metrics["static_clearance"] = {
                "n_bodies": sc["n_bodies"],
                "near_pairs": sc["near_pairs"],
                "checked": sc["checked"],
                "bands": sc["bands"],
                "collisions": sc["collisions"],
                "pairs": sc["pairs"][:12],
            }
            if sc["collisions"] > 0:
                failures.append(f"STATIC_PAIR_COLLISION: {sc['collisions']} overlapping body pair(s)")
                hints.append("Eliminate boolean overlap between moving sub-bodies (target 0.0000 mm^3).")
            fuse_pairs = [p for p in sc["pairs"] if p["band"] == "FUSE_RISK"]
            if fuse_pairs:
                failures.append(
                    f"STATIC_FUSE_RISK: {len(fuse_pairs)} pair(s) below {ks.FUSE_RISK_MM} mm (min={fuse_pairs[0]['d_min_mm']} mm)"
                )
                hints.append("Widen print-in-place gap to 0.25-0.45 mm Goldilocks band.")
            # Infer hinge ROM on closest non-colliding near pairs
            near_ok = [p for p in sc["pairs"] if 0.0 <= p["d_min_mm"] < 1.0]
            near_ok.sort(key=lambda p: p["d_min_mm"])
            roms: List[Dict[str, Any]] = []
            for p in near_ok[:2]:
                rom = ks.infer_hinge_rom(bodies[p["a"]], bodies[p["b"]])
                rom.update({"a": p["a"], "b": p["b"], "as_printed_gap_mm": p["d_min_mm"]})
                roms.append(rom)
            metrics["hinge_rom"] = roms
            if roms:
                best_rom = max(float(r.get("total_rom_deg", 0.0)) for r in roms if r.get("ok")) if any(r.get("ok") for r in roms) else 0.0
                if best_rom < min_rom_deg:
                    failures.append(f"INSUFFICIENT_HINGE_ROM: measured {best_rom:.1f} deg < {min_rom_deg:.1f} deg")
                    hints.append("Relieve knuckle/leaf stop interference to achieve target Range of Motion.")

        if bodies:
            main_b = bodies[0]
            scase = stress_case or ks.StressCase(
                name=Path(target).stem if isinstance(target, (str, Path)) else "prop_cantilever",
                auto_clamp=True,
                target_sf=float(target_sf),
            )
            sres = ks.solve_cantilever_stress(main_b, scase)
            sug = ks.suggest_reinforcement(main_b, scase, sres) if sres.get("ok") else {"suggestions": []}
            stress_results.append(_compact_stress(sres, sug))

    metrics["stress_analyses"] = stress_results
    min_sf_all = min((float(sr["min_sf"]) for sr in stress_results if sr.get("ok")), default=None)
    metrics["min_sf"] = min_sf_all

    for sr in stress_results:
        if not sr.get("ok"):
            failures.append(f"STRESS_SOLVER_FAIL: {sr.get('case')} ({sr.get('error')})")
            continue
        if not sr.get("pass"):
            neck = sr.get("weakest_neck") or {}
            msg = (
                f"WEAK_STRUCTURAL_NECK: {sr['case']} min_sf={sr['min_sf']} < {sr['target_sf']} "
                f"({sr['governing_mode']} at s={neck.get('s_mm')} mm, area={neck.get('area_mm2')} mm^2)"
            )
            if enforce_stress_gate:
                failures.append(msg)
            else:
                warnings.append(msg)
            top_sugs = (sr.get("reinforcement") or {}).get("suggestions") or []
            if top_sugs:
                hints.append(f"Stress fix ({top_sugs[0]['kind']}): {top_sugs[0]['action']}")

    # Compute normalized 0-100 score
    score = 100.0
    if sweep_rep is not None:
        if not sweep_rep["collision_free"]:
            score -= 55.0
        for pr in sweep_rep["pairs"]:
            if pr["band"] == "FUSE_RISK":
                score -= 30.0
            elif pr["band"] == "SLOP_RISK":
                score -= 8.0
        for fl in sweep_rep["flex"]:
            if not fl["strain_pass"] or fl["bottomed_out"]:
                score -= 25.0
    sc_m = metrics.get("static_clearance")
    if sc_m:
        if sc_m["collisions"] > 0:
            score -= 55.0
        if sc_m["bands"].get("FUSE_RISK", 0) > 0:
            score -= 30.0
    if min_sf_all is not None and min_sf_all < target_sf:
        deficit = (target_sf - min_sf_all) / max(target_sf, 1e-6)
        score -= min(45.0, 45.0 * deficit)

    qa_pass = len(failures) == 0
    if not qa_pass:
        score = min(score, 50.0)

    return VerifierResult(
        verifier="mechanism_kinematics",
        qa_pass=qa_pass,
        score=_clamp_score(score),
        metrics=metrics,
        failures=failures,
        warnings=warnings,
        bottleneck_hints=hints,
        real_wave1_modules=used_modules,
        elapsed_s=round(time.time() - t0, 3),
    )


def _compact_stress(sres: Dict[str, Any], sug: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "case": sres.get("case"),
        "ok": bool(sres.get("ok")),
        "error": sres.get("error"),
        "length_mm": sres.get("length_mm"),
        "phi_deg_from_bed": sres.get("phi_deg_from_bed"),
        "sigma_allow_mpa": sres.get("sigma_allow_mpa"),
        "governing_mode": sres.get("governing_mode"),
        "min_sf": sres.get("min_sf"),
        "target_sf": sres.get("target_sf"),
        "pass": bool(sres.get("pass")),
        "weakest_neck": sres.get("weakest_neck"),
        "reinforcement": sug,
    }


# ==============================================================================
# 3. WEARABLE ERGONOMICS VERIFIER (`verify_wearable_ergo`)
# ==============================================================================
def _inspect_strap_slots(seated_tm: Any) -> Dict[str, Any]:
    """
    Geometric temple/cheek strap-slot & mounting-feature detector on a `-Y`-facing
    seated mask mesh. Inspects lateral temple bands (`|x| >= 58 mm`, `y >= -35 mm`,
    `z in [40, 140] mm`) for bilateral mounting coverage / strap-bridge loop apertures.
    """
    import numpy as np

    verts = np.asarray(seated_tm.vertices, dtype=np.float64)
    left_pts = verts[(verts[:, 0] <= -58.0) & (verts[:, 1] >= -45.0) & (verts[:, 2] >= 35.0) & (verts[:, 2] <= 145.0)]
    right_pts = verts[(verts[:, 0] >= 58.0) & (verts[:, 1] >= -45.0) & (verts[:, 2] >= 35.0) & (verts[:, 2] <= 145.0)]
    bilateral_temple_span = bool(len(left_pts) >= 20 and len(right_pts) >= 20)
    # Check topology genus/euler characteristic as a proxy for strap-bridge loops / eye apertures
    euler = int(getattr(seated_tm, "euler_number", 2))
    # Each through-hole / strap bridge decreases Euler characteristic by 2 (sphere=2, 1 hole=0, 2 eyes=-2, 2 eyes+2 straps=-6)
    approx_through_holes = max(0, (2 - euler) // 2)
    return {
        "bilateral_temple_coverage": bilateral_temple_span,
        "left_temple_verts": int(len(left_pts)),
        "right_temple_verts": int(len(right_pts)),
        "euler_number": euler,
        "approx_through_holes": approx_through_holes,
        "likely_has_strap_bridges": bool(approx_through_holes >= 4 and bilateral_temple_span),
    }


def verify_wearable_ergo(
    target: Any,
    *,
    size: str = "M",
    auto_seat: bool = True,
    multiscale: bool = False,
    max_head_clash_mm3: float = 0.01,
    min_head_clearance_mm: float = 1.0,
    min_combined_fov_pct: float = 10.0,
    min_wall_p05_mm: float = 1.4,
    max_thin_spot_pct: float = 15.0,
    require_eyeglasses: bool = False,
    require_strap_bridges: bool = False,
    flexion_angles_deg: Sequence[float] = (0.0, 30.0, 60.0, 90.0, 110.0),
) -> VerifierResult:
    """
    Wearable ergonomics verifier for cosplay masks, helmets, and articulated armor.

    Executes real Wave-1 code paths:
      - `cosplaydad.cad.ergonomics.audit_mask_fit` (mannequin clearance, eyeglasses keepout,
        gnomonic Sightline FOV raycaster, true perpendicular wall thickness uniformity)
      - `cosplaydad.cad.ergonomics.audit_mask_multiscale` (optional S/M/L/XL)
      - `cosplaydad.cad.ergonomics.audit_articulated_flexion` (for multi-lame armor dicts)
    """
    t0 = time.time()
    failures: List[str] = []
    warnings: List[str] = []
    hints: List[str] = []
    used_modules = ["cosplaydad.cad.ergonomics"]

    from cosplaydad.cad import ergonomics as ergo

    # ------------------------------------------------------------------
    # Branch A: Articulated multi-lame armor assembly dict
    # ------------------------------------------------------------------
    if isinstance(target, dict) and "lames" in target and "kind" in target:
        used_modules.append("cosplaydad.cad.ergonomics.articulated_lame_forge")
        frep = ergo.audit_articulated_flexion(target, angles_deg=flexion_angles_deg)
        ok = bool(frep.get("flexion_pass", False))
        if not ok:
            failures.append(
                f"ARTICULATED_FLEXION_CLASH: max_lame_clash={frep.get('max_lame_clash_mm3')} mm^3 "
                f"max_limb_clash={frep.get('max_limb_clash_mm3')} mm^3"
            )
            hints.append("Increase concentric radial tier gap between telescoping armor lames.")
        score = 100.0 if ok else 35.0
        return VerifierResult(
            verifier="wearable_ergo",
            qa_pass=ok,
            score=_clamp_score(score),
            metrics={"mode": "articulated_armor", "flexion_audit": frep},
            failures=failures,
            warnings=warnings,
            bottleneck_hints=hints,
            real_wave1_modules=used_modules,
            elapsed_s=round(time.time() - t0, 3),
        )

    # ------------------------------------------------------------------
    # Branch B: Mask / Helmet STL or Trimesh
    # ------------------------------------------------------------------
    used_modules.append("cosplaydad.cad.ergonomics.mask_ergonomics")
    fit = ergo.audit_mask_fit(
        target,
        size=size,
        auto_seat=auto_seat,
        include_fov=True,
        include_wall_audit=True,
    )
    seated_tm = fit.pop("seated_mesh", None)
    strap_info = _inspect_strap_slots(seated_tm) if seated_tm is not None else {}

    ms_rep = None
    if multiscale:
        ms_rep = ergo.audit_mask_multiscale(target, sizes=("S", "M", "L", "XL"), auto_seat=auto_seat)

    topo = fit.get("topology") or {}
    if topo and (int(topo.get("open_edges", 0)) > 0 or int(topo.get("nonmanifold_edges", 0)) > 0):
        failures.append(f"NON_WATERTIGHT_MASK: open={topo.get('open_edges')} nm={topo.get('nonmanifold_edges')}")

    head_clash = float(fit.get("mannequin_collision_mm3", 0.0))
    head_clr = float(fit.get("min_head_clearance_mm", 0.0))
    if head_clash > max_head_clash_mm3:
        failures.append(f"MANNEQUIN_CLASH: {head_clash:.3f} mm^3 > {max_head_clash_mm3} mm^3 on size {size}")
        hints.append("Hollow interior shell via `ergonomics.refit_raw_mask_ergonomic` to guarantee >= 3.5 mm head clearance.")
    if head_clr < min_head_clearance_mm:
        failures.append(f"INSUFFICIENT_HEAD_CLEARANCE: {head_clr:.2f} mm < {min_head_clearance_mm} mm")
        hints.append("Offset inner head cavity outward by >= 3.5 mm around nose bridge and brow.")

    fov = fit.get("fov") or {}
    comb_fov = float(fov.get("combined_fov_pct", 0.0))
    if comb_fov < min_combined_fov_pct:
        failures.append(f"INSUFFICIENT_SIGHTLINE_FOV: combined_fov={comb_fov:.2f}% < {min_combined_fov_pct:.1f}%")
        hints.append("Widen or internally flare eye apertures (inner_flare >= 1.24) for safe convention visibility.")

    wall = fit.get("wall_uniformity") or {}
    w_samples = int(wall.get("samples", 0))
    w_p05 = float(wall.get("p05_mm", 0.0))
    w_thin = float(wall.get("thin_spot_pct", 100.0))
    w_med = float(wall.get("median_mm", 0.0))
    w_score = float(wall.get("uniformity_score", 0.0))
    if w_samples < 10:
        failures.append(f"SOLID_OR_UNHOLLOWED_SHELL: wall_uniformity measured only {w_samples} opposing shell pairs")
        hints.append("Shell mask to uniform 3.2-3.6 mm wall thickness (`refit_raw_mask_ergonomic`).")
    else:
        if w_p05 < min_wall_p05_mm:
            failures.append(f"THIN_MASK_WALL: p05={w_p05:.2f} mm < {min_wall_p05_mm:.2f} mm")
            hints.append("Reinforce thin wall regions to >= 2.4 mm (target 3.4 mm) to prevent cracking.")
        if w_thin > max_thin_spot_pct:
            failures.append(f"EXCESSIVE_THIN_SPOTS: {w_thin:.1f}% < 1.8 mm (max {max_thin_spot_pct:.1f}%)")

    glasses_ok = bool(fit.get("eyeglasses_compatible", False))
    if not glasses_ok:
        if require_eyeglasses:
            failures.append(f"EYEGLASSES_CLASH: {fit.get('eyeglasses_collision_mm3')} mm^3")
            hints.append("Expand brow/temple recess for eyeglasses compatibility.")
        else:
            warnings.append(f"EYEGLASSES_TIGHT: clash={fit.get('eyeglasses_collision_mm3')} mm^3")

    if not strap_info.get("likely_has_strap_bridges"):
        if require_strap_bridges:
            failures.append("MISSING_STRAP_BRIDGES: no bilateral temple strap-bridge apertures detected")
        else:
            warnings.append(
                f"STRAP_BRIDGE_ADVISORY: approx_through_holes={strap_info.get('approx_through_holes')}; "
                "verify hidden 1-inch elastic strap bridges or wig-safe clasp slots."
            )
            hints.append("Add hidden 1-inch strap bridges (`add_strap_bridges=True` in `refit_raw_mask_ergonomic`).")

    # Normalized 0-100 Ergonomics score
    s_head = 30.0 if (head_clash <= max_head_clash_mm3 and head_clr >= min_head_clearance_mm) else 0.0
    s_fov = 25.0 * min(1.0, comb_fov / 25.0)
    s_wall = 25.0 * max(0.0, min(1.0, w_score)) if w_samples >= 10 else 0.0
    s_glasses = 10.0 if glasses_ok else 3.0
    s_vent = 10.0 * min(1.0, float(fit.get("breathing_vent_open_pct", 0.0)) / 80.0)
    score = s_head + s_fov + s_wall + s_glasses + s_vent

    qa_pass = len(failures) == 0
    if not qa_pass:
        score = min(score, 50.0)

    return VerifierResult(
        verifier="wearable_ergo",
        qa_pass=qa_pass,
        score=_clamp_score(score),
        metrics={
            "mode": "mask_ergonomics",
            "fit": fit,
            "strap_inspection": strap_info,
            "multiscale": ms_rep,
        },
        failures=failures,
        warnings=warnings,
        bottleneck_hints=hints,
        real_wave1_modules=used_modules,
        elapsed_s=round(time.time() - t0, 3),
    )


# ==============================================================================
# 4. MECHATRONICS VIRTUAL-BALL CONDUIT VERIFIER (`verify_mechatronics_conduit`)
# ==============================================================================
def verify_mechatronics_conduit(
    target: Any,
    *,
    routed_conduits: Optional[Sequence[Any]] = None,
    placed_modules: Optional[Dict[str, Any]] = None,
    host_shell: Optional[Any] = None,
    extra_keepouts: Optional[Dict[str, Any]] = None,
    cyberbrick_config: Optional[Dict[str, Any]] = None,
    min_required_wall_mm: float = 1.6,
    min_bend_radius_mm: float = 6.0,
    check_usbc_catalog: bool = True,
) -> VerifierResult:
    """
    Mechatronics virtual-ball wire-conduit passability, remaining-wall thickness,
    and hardware/plug/insertion envelope clearance verifier.

    Executes real Wave-1 code paths:
      - `cosplaydad.cad.mechatronics.verify_virtual_ball_passability`
      - `cosplaydad.cad.mechatronics.verify_usbc_clearance_compliance`
      - `cosplaydad.cad.mechatronics.validate_cyberbrick_json_official`
      - `PlacedModule.world_nominal_solid` / `world_nominal_insertion_sweep` / `world_plug_clearance_solid`

    Accepts either:
      - `target` = carved enclosure STL / `mf.Manifold` / `trimesh.Trimesh` with `routed_conduits` / `placed_modules`
      - OR `target` = dict bundle `{"carved": ..., "routed_conduits": [...], "placed_modules": {...}, "host_shell": ...}`
    """
    t0 = time.time()
    failures: List[str] = []
    warnings: List[str] = []
    hints: List[str] = []
    used_modules = [
        "cosplaydad.cad.mechatronics",
        "cosplaydad.cad.mechatronics.conduit_router",
        "cosplaydad.cad.mechatronics.hardware_envelopes",
    ]

    from cosplaydad.cad import mechatronics as mech

    carved_target = target
    conduits = list(routed_conduits or ())
    modules = dict(placed_modules or {})
    shell = host_shell
    keepouts = dict(extra_keepouts or {})
    cb_cfg = cyberbrick_config

    if isinstance(target, dict) and ("carved" in target or "enclosure" in target):
        carved_target = target.get("carved") if target.get("carved") is not None else target.get("enclosure")
        if not conduits:
            conduits = list(target.get("routed_conduits") or ())
        if not modules:
            modules = dict(target.get("placed_modules") or {})
        if shell is None:
            shell = target.get("host_shell")
        if not keepouts:
            keepouts = dict(target.get("extra_keepouts") or {})
        if cb_cfg is None:
            cb_cfg = target.get("cyberbrick_config")

    if carved_target is None:
        return VerifierResult(
            verifier="mechatronics_conduit",
            qa_pass=False,
            score=0.0,
            failures=["NO_CARVED_ENCLOSURE: supply carved enclosure STL/Manifold for virtual-ball verification."],
            bottleneck_hints=["Pass carved enclosure + routed_conduits/placed_modules from `MechatronicsCoDesigner`."],
            real_wave1_modules=used_modules,
            elapsed_s=round(time.time() - t0, 3),
        )

    if not conduits and not modules:
        return VerifierResult(
            verifier="mechatronics_conduit",
            qa_pass=False,
            score=0.0,
            failures=["NO_MECHATRONICS_SPEC: neither routed_conduits nor placed_modules provided (fail-closed)."],
            bottleneck_hints=["Provide routed_conduits and/or placed_modules to verify wire passability & hardware envelopes."],
            real_wave1_modules=used_modules,
            elapsed_s=round(time.time() - t0, 3),
        )

    carved_mf, carved_tm, topo = _load_manifold_preserving_islands(carved_target)
    if not topo.get("is_closed_manifold", False) or carved_mf.is_empty():
        failures.append(f"NON_WATERTIGHT_ENCLOSURE: open={topo.get('open_edges')} nm={topo.get('nonmanifold_edges')}")

    # 1. Virtual-ball passability & radial remaining wall thickness on EVERY conduit!
    vb_reports: List[Dict[str, Any]] = []
    for rc in conduits:
        aud = mech.verify_virtual_ball_passability(
            carved_tm,
            rc,
            host_shell_mesh=shell,
            min_required_wall_mm=float(min_required_wall_mm),
        )
        adict = asdict(aud)
        vb_reports.append(adict)
        if not aud.passed:
            failures.append(
                f"CONDUIT_VIRTUAL_BALL_FAIL: {aud.conduit_name} coll={aud.collision_vol_mm3} mm^3 "
                f"wall={aud.min_remaining_wall_mm} mm (< {min_required_wall_mm} mm)"
            )
            if aud.collision_vol_mm3 > 1e-4:
                hints.append(
                    f"Clear obstruction in conduit `{aud.conduit_name}` near {aud.worst_collision_pt} "
                    f"(ball d={aud.connector_ball_diameter_mm} mm)."
                )
            if aud.min_remaining_wall_mm < min_required_wall_mm:
                hints.append(
                    f"Re-route conduit `{aud.conduit_name}` inward away from thin wall near {aud.worst_wall_pt} "
                    f"({aud.min_remaining_wall_mm:.2f} mm < {min_required_wall_mm:.2f} mm)."
                )
        if aud.min_bend_radius_mm < float(min_bend_radius_mm):
            failures.append(
                f"TIGHT_BEND_RADIUS: {aud.conduit_name} R_min={aud.min_bend_radius_mm} mm < {min_bend_radius_mm} mm"
            )
            hints.append(f"Smooth spline knots on `{aud.conduit_name}` to keep bend radius >= {min_bend_radius_mm} mm.")
        if not aud.within_cable_length:
            failures.append(
                f"CABLE_TOO_LONG: {aud.conduit_name} {aud.conduit_length_mm} mm > max {aud.max_cable_length_mm} mm"
            )

    # 2. Hardware keep-out pairwise overlap + nominal/insertion/plug clash vs carved enclosure
    hw_clearance: Dict[str, Any] = {}
    pair_overlaps: Dict[str, float] = {}
    mids = list(modules.keys())
    nom_solids = {mid: modules[mid].world_nominal_solid() for mid in mids}
    for i in range(len(mids)):
        for j in range(i + 1, len(mids)):
            ov = float((nom_solids[mids[i]] ^ nom_solids[mids[j]]).volume())
            if ov > 1e-4:
                pair_overlaps[f"{mids[i]}_vs_{mids[j]}"] = round(ov, 4)
                failures.append(f"MODULE_PAIR_OVERLAP: {mids[i]} vs {mids[j]} = {ov:.4f} mm^3")
    for kname, ksolid in keepouts.items():
        for mid, msolid in nom_solids.items():
            ov = float((ksolid ^ msolid).volume())
            if ov > 1e-4:
                pair_overlaps[f"{mid}_vs_{kname}"] = round(ov, 4)
                failures.append(f"MODULE_KEEPOUT_OVERLAP: {mid} vs {kname} = {ov:.4f} mm^3")

    for mid, pm in modules.items():
        nom_clash = float((carved_mf ^ nom_solids[mid]).volume())
        ins_clash = float((carved_mf ^ pm.world_nominal_insertion_sweep()).volume())
        plug_s = pm.world_plug_clearance_solid()
        plug_clash = float((carved_mf ^ plug_s).volume()) if plug_s is not None else 0.0
        ok_m = bool(nom_clash <= 1e-4 and ins_clash <= 1e-3 and plug_clash <= 0.05)
        hw_clearance[mid] = {
            "sku": pm.sku,
            "nominal_clash_mm3": round(nom_clash, 4),
            "insertion_clash_mm3": round(ins_clash, 4),
            "plug_clash_mm3": round(plug_clash, 4),
            "passed": ok_m,
        }
        if not ok_m:
            failures.append(
                f"HARDWARE_ENVELOPE_CLASH: {mid} ({pm.sku}) nom={nom_clash:.4f} ins={ins_clash:.4f} plug={plug_clash:.4f} mm^3"
            )
            hints.append(f"Subtract `PlacedModule({mid!r}).world_full_cutter()` cleanly from host shell.")

    # 3. USB-C catalog & optional CyberBrick JSON validation
    usbc_rep = mech.verify_usbc_clearance_compliance() if check_usbc_catalog else None
    if usbc_rep is not None and not usbc_rep.get("all_compliant", True):
        failures.append(f"USBC_CLEARANCE_NONCOMPLIANT: {usbc_rep}")

    cb_val = None
    if cb_cfg is not None:
        used_modules.append("cosplaydad.cad.mechatronics.cyberbrick_docgen")
        cb_val = mech.validate_cyberbrick_json_official(cb_cfg)
        if not cb_val.get("passed", False):
            failures.append(f"CYBERBRICK_JSON_INVALID: {cb_val}")

    # Score 0-100
    n_c = len(vb_reports)
    pass_c = sum(1 for a in vb_reports if a["passed"])
    n_m = len(hw_clearance)
    pass_m = sum(1 for h in hw_clearance.values() if h["passed"])

    if n_c > 0 and n_m > 0:
        score = 55.0 * (pass_c / n_c) + 35.0 * (pass_m / n_m) + (10.0 if not pair_overlaps else 0.0)
    elif n_c > 0:
        score = 90.0 * (pass_c / n_c) + (10.0 if topo.get("is_closed_manifold") else 0.0)
    else:
        score = 90.0 * (pass_m / max(1, n_m)) + (10.0 if not pair_overlaps else 0.0)

    qa_pass = len(failures) == 0
    if not qa_pass:
        score = min(score, 50.0)

    return VerifierResult(
        verifier="mechatronics_conduit",
        qa_pass=qa_pass,
        score=_clamp_score(score),
        metrics={
            "topology": topo,
            "virtual_ball_audits": vb_reports,
            "hardware_clearance": hw_clearance,
            "pair_overlaps": pair_overlaps,
            "usbc_compliance": usbc_rep,
            "cyberbrick_json_validation": cb_val,
        },
        failures=failures,
        warnings=warnings,
        bottleneck_hints=hints,
        real_wave1_modules=used_modules,
        elapsed_s=round(time.time() - t0, 3),
    )


# ==============================================================================
# 5. SURFACE CRAFT & PAINT-GROOVE / INLAY VERIFIER (`verify_surface_and_inlay`)
# ==============================================================================
def verify_surface_and_inlay(
    target: Any,
    *,
    base_mesh: Optional[Any] = None,
    paint_groove_regions: Optional[Any] = None,
    projection_dir: Tuple[float, float, float] = (0.0, 0.0, 1.0),
    inlay_kit: Optional[Dict[str, Any]] = None,
    nozzle_mm: float = 0.40,
    min_morph_survival: float = 0.45,
    min_relief_span_mm: float = 0.30,
    max_cliff_area_pct: float = 3.5,
    max_ov50_flat_pct: float = 10.0,
    require_relief: bool = False,
    run_bambu: bool = False,
    label: str = "surface",
) -> VerifierResult:
    """
    0.4 mm FDM nozzle survival + capillary paint-groove + No-AMS snap-inlay verifier.

    Executes real Wave-1 code paths:
      - `cosplaydad.cad.parts.surface_craft_v2.analyze_fdm_survival`
      - `cosplaydad.cad.parts.paint_groove_inlay.verify_paint_grooves` (when `paint_groove_regions` provided)
      - `cosplaydad.cad.parts.paint_groove_inlay.verify_snap_inlay_fit` (when `inlay_kit` provided)
    """
    t0 = time.time()
    failures: List[str] = []
    warnings: List[str] = []
    hints: List[str] = []
    used_modules = ["cosplaydad.cad.parts.surface_craft_v2"]

    from cosplaydad.cad.parts import paint_groove_inlay as pgi
    from cosplaydad.cad.parts import surface_craft_v2 as sc2

    m_sculp, _tm, topo = _load_manifold_preserving_islands(target)
    m_base_mf = None
    if base_mesh is not None:
        m_base_mf, _, _ = _load_manifold_preserving_islands(base_mesh)

    if not topo.get("is_closed_manifold", False) or m_sculp.is_empty():
        failures.append(f"NON_WATERTIGHT_SURFACE: open={topo.get('open_edges')} nm={topo.get('nonmanifold_edges')}")
        return VerifierResult(
            verifier="surface_and_inlay",
            qa_pass=False,
            score=0.0,
            metrics={"topology": topo},
            failures=failures,
            bottleneck_hints=["Export a watertight 0/0/1 manifold before running surface/inlay QA."],
            real_wave1_modules=used_modules,
            elapsed_s=round(time.time() - t0, 3),
        )

    fdm = sc2.analyze_fdm_survival(
        m_sculp,
        m_base=m_base_mf,
        nozzle_mm=float(nozzle_mm),
        run_bambu=bool(run_bambu),
        label=label,
    )

    if not fdm.get("watertight", False):
        failures.append(f"SURFACE_NOT_WATERTIGHT: islands={fdm.get('islands')}")
    cliff = float(fdm.get("cliff_area_pct", 0.0))
    if not fdm.get("surface_clean", True) or cliff > float(max_cliff_area_pct):
        failures.append(f"SURFACE_CLIFF_SPIKES: cliff_area_pct={cliff:.2f}% > {max_cliff_area_pct:.1f}%")
        hints.append("Apply Taubin smoothing or bilateral face-normal fairing; reduce V8 heightmap depth <= 6 mm.")

    ov_flat = float(fdm.get("ov50_flat_pct", 0.0))
    if ov_flat > float(max_ov50_flat_pct):
        failures.append(f"SURFACE_OVERHANG_FAIL: ov50_flat_pct={ov_flat:.2f}% > {max_ov50_flat_pct:.1f}%")
        hints.append("Enable `enforce_overhang_deg=48.0` in `SurfaceCraftConfig` to keep ridges <= 48 deg.")

    morph = float(fdm.get("morph_survival_04mm", 0.0))
    rspan = float(fdm.get("relief_span_mm", 0.0))
    if require_relief:
        if morph < float(min_morph_survival):
            failures.append(
                f"SUB_NOZZLE_MELT_RISK: morph_survival_04mm={morph:.3f} < {min_morph_survival:.2f} (0.4 mm nozzle erases fine noise)"
            )
            hints.append("Widen positive ridges >= 0.85 mm and grooves >= 0.55 mm deep via `surface_craft_v2` presets.")
        if rspan < float(min_relief_span_mm):
            failures.append(f"FLAT_UNSCULPTED_RELIEF: relief_span_mm={rspan:.3f} mm < {min_relief_span_mm:.2f} mm")

    if run_bambu and fdm.get("bambu_clean") is False:
        failures.append(f"SURFACE_BAMBU_WARNING: {fdm.get('bambu_warning')}")

    # Optional Mode A Paint-Groove geometric cross-section verification
    groove_rep: Optional[Dict[str, Any]] = None
    if paint_groove_regions is not None:
        used_modules.append("cosplaydad.cad.parts.paint_groove_inlay")
        if m_base_mf is None:
            failures.append("PAINT_GROOVE_BASE_REQUIRED: supply `base_mesh` alongside `paint_groove_regions`.")
        else:
            groove_rep = pgi.verify_paint_grooves(
                m_base_mf, m_sculp, paint_groove_regions, projection_dir=projection_dir
            )
            if int(groove_rep.get("probes_measured", 0)) < 3:
                failures.append(f"PAINT_GROOVE_UNDETECTED: only {groove_rep.get('probes_measured')} probes measured")
                hints.append("Carve capillary V-grooves (`0.62 mm` wide x `0.65 mm` deep) via `carve_paint_grooves`.")
            else:
                if not groove_rep.get("width_in_spec", False):
                    failures.append(
                        f"PAINT_GROOVE_WIDTH_OOS: median={groove_rep.get('median_width_mm')} mm (spec 0.55-0.75 mm)"
                    )
                if not groove_rep.get("depth_in_spec", False):
                    failures.append(
                        f"PAINT_GROOVE_DEPTH_OOS: median={groove_rep.get('median_depth_mm')} mm (spec 0.55-0.75 mm)"
                    )

    # Optional Mode B No-AMS Snap-Inlay verification
    inlay_rep: Optional[Dict[str, Any]] = None
    if inlay_kit is not None:
        used_modules.append("cosplaydad.cad.parts.paint_groove_inlay")
        if "carrier" in inlay_kit and "assembled_inserts" in inlay_kit:
            inlay_rep = pgi.verify_snap_inlay_fit(
                carrier=inlay_kit["carrier"],
                assembled_inserts=inlay_kit["assembled_inserts"],
                pocket_geoms=inlay_kit.get("pocket_geoms") or {},
                insert_geoms=inlay_kit.get("insert_geoms") or {},
                region_z_info=inlay_kit["region_z_info"],
                target_clearance_mm=float(
                    (inlay_kit.get("fit_audit") or {}).get("target_clearance_mm", 0.25)
                ),
            )
        elif "fit_audit" in inlay_kit:
            inlay_rep = dict(inlay_kit["fit_audit"])
        else:
            failures.append("INVALID_INLAY_KIT: expected dict with `carrier`, `assembled_inserts`, `region_z_info`.")

        if inlay_rep is not None:
            if not inlay_rep.get("zero_collision", False):
                failures.append(
                    f"INLAY_COLLISION: max_intersection={inlay_rep.get('max_intersection_mm3')} mm^3 > 0"
                )
                hints.append("Shrink insert polygons by `-0.25 mm` XY clearance (`SnapInlayConfig.xy_clearance_mm=0.25`).")
            if not inlay_rep.get("all_watertight", False):
                failures.append("INLAY_NON_WATERTIGHT: one or more inlay parts failed manifold check")
            if not inlay_rep.get("all_clearance_ok", False):
                failures.append(
                    f"INLAY_CLEARANCE_OOS: min={inlay_rep.get('overall_min_gap_mm')} med={inlay_rep.get('overall_median_gap_mm')} mm (spec 0.20-0.35 mm)"
                )
                hints.append("Calibrate XY snap-inlay clearance into Goldilocks [0.20, 0.35] mm band.")
            if not inlay_rep.get("all_bottom_chamfers_ok", False):
                failures.append("INLAY_MISSING_BOTTOM_CHAMFER: bottom lead-in chamfer required to prevent elephant's-foot bind")

    # Normalized 0-100 Surface & Inlay score
    s_clean = 35.0 if (fdm.get("surface_clean") and cliff <= max_cliff_area_pct) else max(0.0, 35.0 - cliff * 6.0)
    s_ov = 20.0 * max(0.0, 1.0 - ov_flat / max(max_ov50_flat_pct, 1.0))
    s_morph = 25.0 * min(1.0, morph / 0.72) if (require_relief or morph > 0.05) else 25.0
    s_extra = 20.0
    if groove_rep is not None:
        s_extra = 20.0 if (groove_rep.get("width_in_spec") and groove_rep.get("depth_in_spec")) else 5.0
    if inlay_rep is not None:
        ok_cnt = sum(
            1
            for k in ("zero_collision", "all_watertight", "all_clearance_ok", "all_bottom_chamfers_ok")
            if inlay_rep.get(k)
        )
        s_extra = min(s_extra, 20.0 * (ok_cnt / 4.0))
    score = s_clean + s_ov + s_morph + s_extra

    qa_pass = len(failures) == 0
    if not qa_pass:
        score = min(score, 50.0)

    return VerifierResult(
        verifier="surface_and_inlay",
        qa_pass=qa_pass,
        score=_clamp_score(score),
        metrics={
            "fdm_survival": fdm,
            "paint_grooves": groove_rep,
            "snap_inlay": inlay_rep,
        },
        failures=failures,
        warnings=warnings,
        bottleneck_hints=hints,
        real_wave1_modules=used_modules,
        elapsed_s=round(time.time() - t0, 3),
    )


# ==============================================================================
# 6. TERRAIN DOMAIN ADAPTER (Composes `terrain_audit` + `printcraft_slicer` + optional PIP hinge)
# ==============================================================================
def verify_terrain_physics(
    target: Union[Path, str],
    *,
    bed: str = "standard",
    allow_multi_body: bool = False,
    expected_balcony_z_mm: Optional[float] = None,
    min_balcony_base_mm: float = 40.0,
) -> VerifierResult:
    """Thin adapter around canonical `cosplaydad.cad.terrain_audit.audit_terrain_stl`."""
    t0 = time.time()
    from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl

    spec = TerrainAuditSpec(
        bed=str(bed),
        allow_multi_body=bool(allow_multi_body),
        expected_balcony_z_mm=expected_balcony_z_mm,
        min_balcony_base_mm=float(min_balcony_base_mm),
    )
    rep = audit_terrain_stl(Path(target), spec=spec)
    ok = bool(rep.get("terrain_pass", False))
    failures = list(rep.get("failures") or [])
    warnings = list(rep.get("warnings") or [])
    hints = [f"Fix terrain audit item: {f}" for f in failures[:3]]
    ov52 = float(rep.get("overhang_pct_gt52") or 0.0)
    score = (100.0 - min(20.0, ov52 * 2.0)) if ok else max(10.0, 48.0 - 10.0 * len(failures))
    return VerifierResult(
        verifier="terrain_audit",
        qa_pass=ok,
        score=_clamp_score(score),
        metrics={
            "terrain_pass": ok,
            "dims_mm": rep.get("dims_mm"),
            "overhang_pct_gt52": rep.get("overhang_pct_gt52"),
            "rules_compatibility": rep.get("rules_compatibility"),
            "balcony_fit": rep.get("balcony_fit"),
        },
        failures=failures,
        warnings=warnings,
        bottleneck_hints=hints,
        real_wave1_modules=["cosplaydad.cad.terrain_audit"],
        elapsed_s=round(time.time() - t0, 3),
    )


# ==============================================================================
# LAZY DOMAIN VERIFIER REGISTRY (6 AUTOLAB DOMAINS -> 5 WAVE-1 FERRARIS)
# ==============================================================================
class DomainVerifierRegistry:
    """
    Clean, lazy-loaded registry mapping each of the 6 AutoLab domains to its
    weighted Wave-1 CAD Ferrari verification suite:

      - `weapon`        : printcraft_slicer (0.50) + mechanism_kinematics cantilever stress (0.50)
      - `terrain`       : printcraft_slicer (0.45) + terrain_audit (0.35) + PIP hinge kinematics if multi-body (0.20)
      - `mechanism`     : mechanism_kinematics (0.65) + printcraft_slicer (0.35)
      - `wearable`      : wearable_ergo (0.65) + printcraft_slicer (0.35)
      - `mechatronics`  : mechatronics_conduit (0.65) + printcraft_slicer (0.35)
      - `surface_craft` : surface_and_inlay (0.65) + printcraft_slicer (0.35)
    """

    def __init__(self) -> None:
        self._custom_domains: Dict[str, Callable[..., DomainSuiteResult]] = {}

    @property
    def domains(self) -> Tuple[str, ...]:
        return tuple(sorted(set(SUPPORTED_DOMAINS) | set(self._custom_domains.keys())))

    def register_domain(self, domain: str, runner: Callable[..., DomainSuiteResult]) -> None:
        self._custom_domains[domain.lower().strip()] = runner

    def verify(
        self,
        domain: str,
        target: Any,
        *,
        run_slicer: bool = True,
        slicer_timeout_s: int = 120,
        cache_dir: Optional[Path] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> DomainSuiteResult:
        """
        Execute the domain's full Wave-1 Ferrari verification suite and return
        a fail-closed `DomainSuiteResult` (`qa_pass = ALL verifiers passed`).
        """
        t0 = time.time()
        dom = str(domain).lower().strip()
        opts = dict(extra or {})

        if dom in self._custom_domains:
            return self._custom_domains[dom](
                target, run_slicer=run_slicer, slicer_timeout_s=slicer_timeout_s, cache_dir=cache_dir, extra=opts
            )

        if dom not in SUPPORTED_DOMAINS:
            return DomainSuiteResult(
                domain=dom,
                qa_pass=False,
                ferrari_score=0.0,
                failures=[f"UNSUPPORTED_DOMAIN: {dom!r} not in {SUPPORTED_DOMAINS}"],
                bottleneck_hints=[f"Use one of: {', '.join(SUPPORTED_DOMAINS)}"],
                elapsed_s=round(time.time() - t0, 3),
            )

        results: List[Tuple[str, float, VerifierResult]] = []

        if dom == "weapon":
            r_sl = verify_printcraft_slicer(
                target,
                run_slicer=run_slicer,
                slicer_timeout_s=slicer_timeout_s,
                cache_dir=cache_dir,
                allow_split_required=bool(opts.get("allow_split_required", True)),
                require_zero_support=bool(opts.get("require_zero_support", False)),
                check_maker_mark=bool(opts.get("check_maker_mark", False)),
                label=opts.get("label"),
            )
            r_km = verify_mechanism_kinematics(
                target,
                stress_case=opts.get("stress_case"),
                target_sf=float(opts.get("target_sf", 2.5)),
                enforce_stress_gate=bool(opts.get("enforce_stress_gate", True)),
            )
            results = [("printcraft_slicer", 0.50, r_sl), ("mechanism_kinematics", 0.50, r_km)]

        elif dom == "terrain":
            # Detect whether terrain STL is multi-body hinged (like MW_500 foldable ruin)
            from cosplaydad.cad import printcraft_optimizer as pco

            m_chk, _, topo_chk = _load_manifold_preserving_islands(target)
            solid_n = len([b for b in pco.solid_islands(m_chk) if abs(float(b.volume())) >= 1.0]) if topo_chk.get("is_closed_manifold") else 1
            is_hinged_terrain = bool(opts.get("allow_multi_body", solid_n > 1))

            r_sl = verify_printcraft_slicer(
                target,
                run_slicer=run_slicer,
                slicer_timeout_s=slicer_timeout_s,
                cache_dir=cache_dir,
                allow_multi_body=is_hinged_terrain,
                allow_split_required=bool(opts.get("allow_split_required", False)),
                require_zero_support=bool(opts.get("require_zero_support", True)),
                require_a1m_fit=bool(opts.get("require_a1m_fit", False)),
                check_maker_mark=bool(opts.get("check_maker_mark", False)),
                label=opts.get("label"),
            )
            results.append(("printcraft_slicer", 0.45 if is_hinged_terrain else 0.55, r_sl))

            if isinstance(target, (str, Path)):
                r_ta = verify_terrain_physics(
                    target,
                    bed=str(opts.get("bed", "standard")),
                    allow_multi_body=is_hinged_terrain,
                    expected_balcony_z_mm=opts.get("expected_balcony_z_mm"),
                    min_balcony_base_mm=float(opts.get("min_balcony_base_mm", 40.0)),
                )
                results.append(("terrain_audit", 0.30 if is_hinged_terrain else 0.45, r_ta))

            if is_hinged_terrain and solid_n > 1:
                r_km = verify_mechanism_kinematics(
                    target,
                    min_rom_deg=float(opts.get("min_rom_deg", 25.0)),
                    target_sf=float(opts.get("target_sf", 2.0)),
                    enforce_stress_gate=bool(opts.get("enforce_stress_gate", True)),
                )
                results.append(("mechanism_kinematics", 0.25, r_km))

        elif dom == "mechanism":
            r_km = verify_mechanism_kinematics(
                target,
                kinematic_model=opts.get("kinematic_model"),
                stress_case=opts.get("stress_case"),
                n_poses=int(opts.get("n_poses", 21)),
                min_rom_deg=float(opts.get("min_rom_deg", 25.0)),
                target_sf=float(opts.get("target_sf", 2.5)),
                enforce_stress_gate=bool(opts.get("enforce_stress_gate", True)),
                require_multi_body_for_mechanism=bool(opts.get("require_multi_body_for_mechanism", False)),
            )
            results.append(("mechanism_kinematics", 0.65, r_km))
            slice_target = target.plate() if hasattr(target, "plate") else (opts.get("stl_target") or target)
            from cosplaydad.cad.kinematic_stress import KinematicModel

            if not isinstance(slice_target, KinematicModel):
                r_sl = verify_printcraft_slicer(
                    slice_target,
                    run_slicer=run_slicer,
                    slicer_timeout_s=slicer_timeout_s,
                    cache_dir=cache_dir,
                    allow_multi_body=True,
                    allow_split_required=bool(opts.get("allow_split_required", True)),
                    require_zero_support=bool(opts.get("require_zero_support", False)),
                    label=opts.get("label"),
                )
                results.append(("printcraft_slicer", 0.35, r_sl))

        elif dom == "wearable":
            r_we = verify_wearable_ergo(
                target,
                size=str(opts.get("size", "M")),
                auto_seat=bool(opts.get("auto_seat", True)),
                multiscale=bool(opts.get("multiscale", False)),
                min_combined_fov_pct=float(opts.get("min_combined_fov_pct", 10.0)),
                min_wall_p05_mm=float(opts.get("min_wall_p05_mm", 1.4)),
                require_eyeglasses=bool(opts.get("require_eyeglasses", False)),
                require_strap_bridges=bool(opts.get("require_strap_bridges", False)),
            )
            results.append(("wearable_ergo", 0.65, r_we))
            if not (isinstance(target, dict) and "lames" in target):
                r_sl = verify_printcraft_slicer(
                    target,
                    run_slicer=run_slicer,
                    slicer_timeout_s=slicer_timeout_s,
                    cache_dir=cache_dir,
                    allow_split_required=bool(opts.get("allow_split_required", True)),
                    require_zero_support=bool(opts.get("require_zero_support", False)),
                    label=opts.get("label"),
                )
                results.append(("printcraft_slicer", 0.35, r_sl))

        elif dom == "mechatronics":
            r_mc = verify_mechatronics_conduit(
                target,
                routed_conduits=opts.get("routed_conduits"),
                placed_modules=opts.get("placed_modules"),
                host_shell=opts.get("host_shell"),
                extra_keepouts=opts.get("extra_keepouts"),
                cyberbrick_config=opts.get("cyberbrick_config"),
                min_required_wall_mm=float(opts.get("min_required_wall_mm", 1.6)),
                min_bend_radius_mm=float(opts.get("min_bend_radius_mm", 6.0)),
                check_usbc_catalog=bool(opts.get("check_usbc_catalog", True)),
            )
            results.append(("mechatronics_conduit", 0.65, r_mc))
            enc_target = target.get("carved", target.get("enclosure")) if isinstance(target, dict) else target
            if enc_target is not None:
                r_sl = verify_printcraft_slicer(
                    enc_target,
                    run_slicer=run_slicer,
                    slicer_timeout_s=slicer_timeout_s,
                    cache_dir=cache_dir,
                    allow_split_required=bool(opts.get("allow_split_required", True)),
                    require_zero_support=bool(opts.get("require_zero_support", False)),
                    check_maker_mark=bool(opts.get("check_maker_mark", False)),
                    label=opts.get("label"),
                )
                results.append(("printcraft_slicer", 0.35, r_sl))

        elif dom == "surface_craft":
            r_sf = verify_surface_and_inlay(
                target,
                base_mesh=opts.get("base_mesh"),
                paint_groove_regions=opts.get("paint_groove_regions"),
                projection_dir=tuple(opts.get("projection_dir", (0.0, 0.0, 1.0))),
                inlay_kit=opts.get("inlay_kit"),
                nozzle_mm=float(opts.get("nozzle_mm", 0.40)),
                min_morph_survival=float(opts.get("min_morph_survival", 0.45)),
                min_relief_span_mm=float(opts.get("min_relief_span_mm", 0.30)),
                require_relief=bool(opts.get("require_relief", True)),
                run_bambu=False,  # Slicer check handled cleanly by printcraft_slicer below
                label=str(opts.get("label", "surface")),
            )
            results.append(("surface_and_inlay", 0.65, r_sf))
            r_sl = verify_printcraft_slicer(
                target,
                run_slicer=run_slicer,
                slicer_timeout_s=slicer_timeout_s,
                cache_dir=cache_dir,
                allow_split_required=bool(opts.get("allow_split_required", False)),
                require_zero_support=bool(opts.get("require_zero_support", True)),
                check_maker_mark=bool(opts.get("check_maker_mark", False)),
                label=opts.get("label"),
            )
            results.append(("printcraft_slicer", 0.35, r_sl))

        # Aggregate fail-closed verdict & weighted score
        w_sum = sum(w for _, w, _ in results) or 1.0
        weighted_score = sum((w / w_sum) * r.score for _, w, r in results)
        all_pass = bool(results) and all(r.qa_pass for _, _, r in results)

        all_failures: List[str] = []
        all_warnings: List[str] = []
        all_hints: List[str] = []
        all_mods: List[str] = []
        v_map: Dict[str, Dict[str, Any]] = {}
        for vname, weight, r in results:
            d = r.to_dict()
            d["weight"] = round(weight / w_sum, 3)
            v_map[vname] = d
            all_failures.extend(r.failures)
            all_warnings.extend(r.warnings)
            all_hints.extend(r.bottleneck_hints)
            for m_str in r.real_wave1_modules:
                if m_str not in all_mods:
                    all_mods.append(m_str)

        if not all_pass:
            weighted_score = min(weighted_score, 55.0)

        return DomainSuiteResult(
            domain=dom,
            qa_pass=all_pass,
            ferrari_score=_clamp_score(weighted_score),
            verifiers=v_map,
            failures=all_failures,
            warnings=all_warnings,
            bottleneck_hints=all_hints,
            real_wave1_modules=all_mods,
            elapsed_s=round(time.time() - t0, 3),
        )


_DEFAULT_REGISTRY = DomainVerifierRegistry()


def get_default_registry() -> DomainVerifierRegistry:
    return _DEFAULT_REGISTRY


__all__ = [
    "SUPPORTED_DOMAINS",
    "STANDARD_BAMBU_PRESETS",
    "VerifierResult",
    "DomainSuiteResult",
    "DomainVerifierRegistry",
    "get_default_registry",
    "verify_printcraft_slicer",
    "verify_mechanism_kinematics",
    "verify_wearable_ergo",
    "verify_mechatronics_conduit",
    "verify_surface_and_inlay",
    "verify_terrain_physics",
]
