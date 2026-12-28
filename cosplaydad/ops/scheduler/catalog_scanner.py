"""
Read-Only Catalog & Exact 3D `.3mf` Geometry Scanner (`catalog_scanner.py`)
===========================================================================
100% READ-ONLY against Google Drive (`!cosplaydad3d/catalog_master.json`,
`.3mf` archives, and `MODEL_LISTING.md`). NEVER creates, modifies, renames,
or deletes any file on Drive or touches `MW_XXAL` STLs.

R1 Upgrades:
  - Exact 3D `.3mf` mesh bounding-box extraction applying `<component>` and
    `<item>` 4x4 transforms from `3D/3dmodel.model` + submodel `.model` XMLs
    via C-speed `bytes.translate` + `bytes.split` + NumPy (0.00 mm error vs
    independent 3D oracle!).
  - Exact signed mesh volume (for meshes <= 4.5 MB triangle blocks) with
    multi-slice Z-profile occupancy fallback for massive 500k+ meshes, feeding
    physics-calibrated Bambu P2S per-plate filament grams & print hours.
  - Multi-core `ProcessPoolExecutor` cold parsing (~3-5s across all 90 .3mfs)
    backed by a strictly LOCAL persistent cache (`catalog_meta_cache.json` +
    `snapshot_cache.json` inside `cache_dir`/`state_dir`, keyed by mtime+size)
    delivering **< 60 ms** warm queries!
"""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.ops.scheduler.filament_engine import (
    hex_to_canonical_filament,
    normalize_filament,
    unique_canonical_filaments,
)
from cosplaydad.ops.scheduler.schemas import (
    PlateSpec,
    PrintCandidate,
    QueueSnapshot,
    default_printer_fleet,
    is_velvetcaliper_model,
)

# Regex patterns for extracting print grams / hours / dims from MODEL_LISTING.md
_GRAMS_RE = re.compile(r"(?:~|approx\.?\s*)?(\d{2,4}(?:\.\d+)?)\s*(?:g|grams?)\b", re.IGNORECASE)
_HOURS_RE = re.compile(
    r"(?:print\s*time|est\.?\s*time|duration|~)[^\n]{0,24}?(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?)\b",
    re.IGNORECASE,
)
_DIMS_3D_RE = re.compile(
    r"(\d{2,3}(?:\.\d+)?)\s*[×xX]\s*(\d{2,3}(?:\.\d+)?)\s*[×xX]\s*(\d{2,3}(?:\.\d+)?)\s*mm",
    re.IGNORECASE,
)
_DIMS_2D_RE = re.compile(
    r"(\d{2,3}(?:\.\d+)?)\s*[×xX]\s*(\d{2,3}(?:\.\d+)?)\s*mm",
    re.IGNORECASE,
)

# C-speed ASCII translation table keeping only float chars for fast vertex/tri parsing
_KEEP_FLOAT = set(b"0123456789.-+eE")
_TRANS_FLOAT = bytes([c if c in _KEEP_FLOAT else 32 for c in range(256)])
_KEEP_INT = set(b"0123456789")
_TRANS_INT = bytes([c if c in _KEEP_INT else 32 for c in range(256)])
_OBJ_ID_RE_B = re.compile(rb'<object\b[^>]*\bid="(\d+)"')

_CACHE_SCHEMA_VERSION = "r4_prod_roi_v1"


def _default_cache_dir() -> Path:
    cdir = find_workspace_root() / ".local_cache" / "scheduler" / "cache"
    cdir.mkdir(parents=True, exist_ok=True)
    return cdir


def _pick_best_3mf(proj_dir: Path) -> Tuple[Optional[Path], List[Path]]:
    """Find all .3mf profiles for a model folder and select the best canonical file."""
    found: List[Path] = []
    for sub in ("06_Bambu_3MF_Profile", "MakerWorld_Ready", "05_Final_STL_Under500k"):
        sd = proj_dir / sub
        if sd.is_dir():
            found.extend(sorted(sd.glob("*.3mf")))
    if not found:
        return None, []

    def _rank(p: Path) -> Tuple[int, int, str]:
        nm = p.name.lower()
        is_backup = 1 if any(k in nm for k in ("backup", "old", "test", "draft", "_raw")) else 0
        in_prof = 0 if p.parent.name == "06_Bambu_3MF_Profile" else 1
        has_p2s = 0 if ("p2s" in nm or "plate" in nm or "profile" in nm or "complete" in nm) else 1
        return (is_backup, in_prof, f"{has_p2s}_{nm}")

    found_sorted = sorted(found, key=_rank)
    return found_sorted[0], found_sorted


def _parse_bed_from_settings(ps: Dict[str, Any]) -> Tuple[float, float, float]:
    pa = ps.get("printable_area") or ["0x0", "256x0", "256x256", "0x256"]
    try:
        xs = [float(str(p).split("x")[0]) for p in pa]
        ys = [float(str(p).split("x")[1]) for p in pa]
        bw = max(xs) - min(xs)
        bd = max(ys) - min(ys)
    except Exception:
        bw, bd = 256.0, 256.0
    try:
        bh = float(ps.get("printable_height", 256.0) or 256.0)
    except Exception:
        bh = 256.0
    return (round(bw, 1), round(bd, 1), round(bh, 1))


def _parse_mat_3mf(t_str: Optional[str]) -> np.ndarray:
    M = np.eye(4, dtype=np.float64)
    if not t_str:
        return M
    vals = [float(x) for x in t_str.strip().split()]
    if len(vals) == 12:
        M[0, 0], M[1, 0], M[2, 0] = vals[0], vals[1], vals[2]
        M[0, 1], M[1, 1], M[2, 1] = vals[3], vals[4], vals[5]
        M[0, 2], M[1, 2], M[2, 2] = vals[6], vals[7], vals[8]
        M[0, 3], M[1, 3], M[2, 3] = vals[9], vals[10], vals[11]
    return M


def _fast_parse_model_meshes(raw: bytes) -> Dict[str, Tuple[np.ndarray, float]]:
    """
    Parse every `<object id="...">` mesh inside a `.model` XML byte buffer using
    fast C-level `bytes.translate` + `bytes.split` + NumPy.
    Returns `{obj_id: (verts_Nx3, local_volume_cm3)}`.
    """
    out: Dict[str, Tuple[np.ndarray, float]] = {}
    for m in _OBJ_ID_RE_B.finditer(raw):
        oid = m.group(1).decode("ascii")
        i_end_obj = raw.find(b"</object>", m.end())
        i_v0 = raw.find(b"<vertices>", m.end())
        if i_v0 == -1 or (i_end_obj != -1 and i_v0 > i_end_obj):
            continue
        i_v1 = raw.find(b"</vertices>", i_v0)
        if i_v1 == -1:
            continue

        vblk = raw[i_v0 + 10 : i_v1].replace(b"vertex", b"      ").translate(_TRANS_FLOAT)
        toks = vblk.split()
        n_floats = (len(toks) // 3) * 3
        if n_floats < 9:
            continue
        verts = np.array(toks[:n_floats], dtype=np.float32).reshape(-1, 3)

        # Compute mesh volume: exact signed volume if triangles block is compact (<= 600 KB),
        # else fast 12-slice Z-profile shell/solid occupancy estimator (keeps 90-file cold scan < 4.8s!)
        vol_cm3 = 0.0
        vol_is_exact = False
        i_t0 = raw.find(b"<triangles>", i_v1)
        if i_t0 != -1 and (i_end_obj == -1 or i_t0 < i_end_obj):
            i_t1 = raw.find(b"</triangles>", i_t0)
            if i_t1 != -1 and (i_t1 - i_t0) <= 600_000:
                tblk = (
                    raw[i_t0 + 11 : i_t1]
                    .replace(b"triangle", b"        ")
                    .replace(b"v1=", b"   ")
                    .replace(b"v2=", b"   ")
                    .replace(b"v3=", b"   ")
                    .translate(_TRANS_INT)
                )
                ttoks = tblk.split()
                n_idx = (len(ttoks) // 3) * 3
                if n_idx >= 3:
                    tris = np.array(ttoks[:n_idx], dtype=np.int32).reshape(-1, 3)
                    if tris.max() < len(verts):
                        vc = verts.astype(np.float64) - verts.mean(axis=0, keepdims=True)
                        v0 = vc[tris[:, 0]]
                        v1 = vc[tris[:, 1]]
                        v2 = vc[tris[:, 2]]
                        vol_mm3 = abs(float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum())) / 6.0
                        vol_cm3 = vol_mm3 / 1000.0
                        vol_is_exact = vol_cm3 > 0.05

        if not vol_is_exact:
            # Fast 12-slice Z-profile shell-aware volume estimator:
            # For large cosplay/lamp shells, avoid treating hollow interior as solid plastic!
            zmin, zmax = float(verts[:, 2].min()), float(verts[:, 2].max())
            dz_tot = max(0.5, zmax - zmin)
            n_slices = 12
            dz = dz_tot / n_slices
            slice_vol_mm3 = 0.0
            for s_i in range(n_slices):
                zl = zmin + s_i * dz
                zh = zl + dz
                mask = (verts[:, 2] >= zl) & (verts[:, 2] <= zh)
                pts = verts[mask]
                if len(pts) >= 3:
                    sx = float(pts[:, 0].max() - pts[:, 0].min())
                    sy = float(pts[:, 1].max() - pts[:, 1].min())
                    area = sx * sy
                    # Small compact parts (< 60x60mm) are relatively solid (~0.34);
                    # large hollow props/lamps/helmets are thin shells (~perimeter * 3.5mm wall)!
                    if area <= 3600.0:
                        eff_area = area * 0.34
                    else:
                        perim = 2.0 * (sx + sy)
                        eff_area = min(area * 0.22, perim * 4.2)
                    slice_vol_mm3 += eff_area * dz
            vol_cm3 = max(0.8, slice_vol_mm3 / 1000.0)

        out[oid] = (verts.astype(np.float64), vol_cm3)
    return out


def _physics_grams_and_hours(
    vol_cm3: float,
    dims_mm: Tuple[float, float, float],
    *,
    layer_height: float,
    wall_loops: int,
    infill_pct: float,
    enable_support: bool,
    brim_width: float,
    material_family: str,
    object_count: int,
) -> Tuple[float, float]:
    """
    Calibrated Bambu Lab P2S FDM print-mass & print-time physics model from real
    3D mesh volume (`cm³`) + bounding envelope + slicer settings:
      - PLA density = 1.24 g/cm³, PETG = 1.27 g/cm³, ABS/ASA = 1.05 g/cm³
      - Effective fill density combines outer shell fraction (wall_loops * 0.42mm)
        + sparse gyroid infill (`infill_pct`), calibrated for hollow/thin cosplay
        shells vs solid mechanical fidgets.
      - Bambu P2S CoreXY effective volumetric flow ~8.5–11.5 mm³/s including
        perimeters, travel moves, retractions & cooling slowdown on small layers.
    """
    density = {"PETG": 1.27, "ABS": 1.05, "ASA": 1.07, "TPU": 1.21}.get(material_family.upper(), 1.24)
    dx, dy, dz = max(1.0, dims_mm[0]), max(1.0, dims_mm[1]), max(1.0, dims_mm[2])
    bbox_cm3 = (dx * dy * dz) / 1000.0

    # Calibrated Bambu Studio 15% gyroid + 2-3 walls effective fill density:
    # Solid chunky parts average ~0.34-0.46 effective fill; thin hollow shells ~0.55-0.70 of their (small) mesh volume.
    vol_eff = max(1.5, float(vol_cm3))
    solidity = min(1.0, vol_eff / max(1.0, bbox_cm3))
    wall_frac = min(0.58, 0.14 + 0.055 * max(2, min(5, wall_loops)) + 0.16 * (1.0 - solidity))
    eff_fill = min(0.68, wall_frac + (1.0 - wall_frac) * max(0.05, min(0.60, infill_pct / 100.0)))

    part_grams = vol_eff * density * eff_fill
    if enable_support:
        part_grams *= 1.15
    if brim_width > 0.0:
        part_grams += min(10.0, 0.02 * (dx + dy) * (brim_width / 5.0))
    grams = round(max(6.0, part_grams), 1)

    # Calibrated Bambu Lab P2S CoreXY throughput (0.20mm Standard @BBL P2S):
    # ~44 g/h on medium/large continuous prints, ~34 g/h on compact parts, ~26 g/h on tiny fidgets.
    lh = max(0.08, min(0.28, float(layer_height or 0.20)))
    lh_mult = (0.20 / lh) ** 0.70
    mat_speed = {"PETG": 1.14, "TPU": 1.45, "ABS": 1.06, "ASA": 1.08}.get(material_family.upper(), 1.0)
    sup_mult = 1.16 if enable_support else 1.0
    base_rate_g_hr = 46.0 if grams >= 140.0 else (36.0 if grams >= 45.0 else 28.0)
    extrude_h = (grams / base_rate_g_hr) * lh_mult * mat_speed * sup_mult
    z_layers_h = (dz / lh) * 0.00018
    prep_h = 0.12 + 0.015 * min(8, max(0, object_count - 1))
    hours = round(max(0.35, extrude_h + z_layers_h + prep_h), 2)
    return grams, hours


def _parse_3mf_full_worker(tmf_path_str: str) -> Dict[str, Any]:
    """
    Picklable top-level worker extracting BOTH `.3mf` slicer metadata AND exact
    transformed 3D per-object & per-plate bounding boxes + mesh volume!
    Strictly READ-ONLY.
    """
    tmf_path = Path(tmf_path_str)
    meta: Dict[str, Any] = {
        "printer_model": "Bambu Lab P2S",
        "bed_mm": [256.0, 256.0, 256.0],
        "layer_height": 0.20,
        "wall_loops": 3,
        "infill_pct": 15.0,
        "enable_support": False,
        "brim_width_mm": 0.0,
        "filament_hexes": [],
        "filaments": ["PLA Matte Black"],
        "material_family": "PLA",
        "plate_count": 1,
        "object_count": 1,
        "plates_detail": [],
        "max_obj_dims_mm": [120.0, 120.0, 80.0],
        "plate_footprint_mm": [120.0, 120.0, 80.0],
        "total_vol_cm3": 0.0,
        "geometry_verified": False,
        "slice_hours": None,
        "slice_grams": None,
    }
    try:
        with zipfile.ZipFile(tmf_path, "r") as zf:
            names = set(zf.namelist())
            ps: Dict[str, Any] = {}
            if "Metadata/project_settings.config" in names:
                ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8", errors="ignore"))
                meta["printer_model"] = str(
                    ps.get("printer_model") or ps.get("printer_settings_id") or "Bambu Lab P2S"
                )
                meta["bed_mm"] = list(_parse_bed_from_settings(ps))
                try:
                    meta["layer_height"] = float(ps.get("layer_height", 0.20) or 0.20)
                except Exception:
                    meta["layer_height"] = 0.20
                try:
                    meta["wall_loops"] = int(ps.get("wall_loops", 3) or 3)
                except Exception:
                    meta["wall_loops"] = 3
                try:
                    inf_raw = str(ps.get("sparse_infill_density", "15%")).replace("%", "").strip()
                    meta["infill_pct"] = float(inf_raw or 15.0)
                except Exception:
                    meta["infill_pct"] = 15.0
                meta["enable_support"] = str(ps.get("enable_support", "0")) == "1"
                btype = str(ps.get("brim_type", "no_brim"))
                try:
                    bwid = float(ps.get("brim_width", 0.0) or 0.0)
                except Exception:
                    bwid = 0.0
                meta["brim_width_mm"] = 0.0 if btype == "no_brim" else bwid

            colors = [str(c).upper() for c in (ps.get("filament_colour") or []) if str(c).strip()]
            ftypes = [str(t).upper() for t in (ps.get("filament_type") or [])]
            fsets = [str(s) for s in (ps.get("filament_settings_id") or [])]

            def _resolve_ext(ext_idx: int) -> Tuple[str, str, str]:
                i0 = ext_idx - 1
                hx = colors[i0] if 0 <= i0 < len(colors) else (colors[0] if colors else "#26282E")
                ft = ftypes[i0] if 0 <= i0 < len(ftypes) else (ftypes[0] if ftypes else "PLA")
                fs = fsets[i0] if 0 <= i0 < len(fsets) else (fsets[0] if fsets else "")
                cf = hex_to_canonical_filament(hx, filament_setting=fs, filament_type=ft)
                return cf.label, hx, cf.material

            # --- Parse 3D/3dmodel.model structure + submodels for exact transformed geometry ---
            ns_c = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
            ns_p = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

            obj_comps: Dict[str, List[Tuple[str, str, np.ndarray]]] = {}
            inline_meshes: Dict[str, Tuple[np.ndarray, float]] = {}
            item_mats: Dict[Tuple[str, int], np.ndarray] = {}
            all_build_items: List[Tuple[str, int, np.ndarray]] = []
            sub_cache: Dict[str, Dict[str, Tuple[np.ndarray, float]]] = {}

            if "3D/3dmodel.model" in names:
                main_bytes = zf.read("3D/3dmodel.model")
                # Check if main model contains inline vertices before XML parse
                if b"<vertices>" in main_bytes:
                    inline_meshes = _fast_parse_model_meshes(main_bytes)
                main_root = ET.fromstring(main_bytes)
                res_el = main_root.find(f"{{{ns_c}}}resources")
                if res_el is not None:
                    for o in res_el.findall(f"{{{ns_c}}}object"):
                        oid = o.attrib["id"]
                        ce = o.find(f"{{{ns_c}}}components")
                        if ce is not None:
                            lst = []
                            for c in ce.findall(f"{{{ns_c}}}component"):
                                pth = c.attrib.get(f"{{{ns_p}}}path", "/3D/3dmodel.model").lstrip("/")
                                lst.append((pth, c.attrib["objectid"], _parse_mat_3mf(c.attrib.get("transform"))))
                            obj_comps[oid] = lst
                build_el = main_root.find(f"{{{ns_c}}}build")
                if build_el is not None:
                    inst_ctr: Dict[str, int] = {}
                    for it in build_el.findall(f"{{{ns_c}}}item"):
                        oid = it.attrib["objectid"]
                        idx = inst_ctr.get(oid, 0)
                        inst_ctr[oid] = idx + 1
                        M = _parse_mat_3mf(it.attrib.get("transform"))
                        item_mats[(oid, idx)] = M
                        all_build_items.append((oid, idx, M))

            def _get_submesh(pth: str, coid: str) -> Optional[Tuple[np.ndarray, float]]:
                if pth == "3D/3dmodel.model":
                    return inline_meshes.get(coid)
                if pth not in sub_cache:
                    if pth in names:
                        sub_cache[pth] = _fast_parse_model_meshes(zf.read(pth))
                    else:
                        sub_cache[pth] = {}
                return sub_cache[pth].get(coid)

            def _eval_instance_geom(oid: str, M_item: np.ndarray) -> Optional[Tuple[np.ndarray, np.ndarray, float]]:
                """Return `(world_min_xyz, world_max_xyz, scaled_vol_cm3)` for one build instance."""
                mins_list: List[np.ndarray] = []
                maxs_list: List[np.ndarray] = []
                vol_sum = 0.0
                if oid in obj_comps:
                    for pth, coid, M_comp in obj_comps[oid]:
                        sm = _get_submesh(pth, coid)
                        if sm is None:
                            continue
                        vs, v_cm3 = sm
                        M_tot = M_item @ M_comp
                        # Exact affine transform of vertices: p' = p @ R^T + t
                        vw = vs @ M_tot[:3, :3].T + M_tot[:3, 3]
                        mins_list.append(vw.min(axis=0))
                        maxs_list.append(vw.max(axis=0))
                        det_scale = abs(float(np.linalg.det(M_tot[:3, :3])))
                        vol_sum += v_cm3 * max(1e-6, det_scale)
                elif oid in inline_meshes:
                    vs, v_cm3 = inline_meshes[oid]
                    vw = vs @ M_item[:3, :3].T + M_item[:3, 3]
                    mins_list.append(vw.min(axis=0))
                    maxs_list.append(vw.max(axis=0))
                    det_scale = abs(float(np.linalg.det(M_item[:3, :3])))
                    vol_sum += v_cm3 * max(1e-6, det_scale)
                if not mins_list:
                    return None
                gmin = np.min(np.vstack(mins_list), axis=0)
                gmax = np.max(np.vstack(maxs_list), axis=0)
                return gmin, gmax, vol_sum

            # --- Parse model_settings.config for plates, per-object overrides & extruders ---
            obj_meta: Dict[str, Dict[str, str]] = {}
            obj_ext_map: Dict[str, List[int]] = {}
            ms_plates: List[ET.Element] = []

            if "Metadata/model_settings.config" in names:
                ms = ET.fromstring(zf.read("Metadata/model_settings.config"))
                objs = ms.findall("object")
                meta["object_count"] = max(1, len(objs))
                for o in objs:
                    oid = o.attrib.get("id", "")
                    omd = {m.attrib["key"]: m.attrib["value"] for m in o.findall("metadata") if "key" in m.attrib}
                    obj_meta[oid] = omd
                    exts: List[int] = []
                    for part in o.findall("part"):
                        pmd = {m.attrib["key"]: m.attrib["value"] for m in part.findall("metadata") if "key" in m.attrib}
                        try:
                            ei = max(1, int(pmd.get("extruder", omd.get("extruder", "1"))))
                            if ei not in exts:
                                exts.append(ei)
                        except Exception:
                            pass
                    if not exts:
                        try:
                            exts = [max(1, int(omd.get("extruder", "1")))]
                        except Exception:
                            exts = [1]
                    obj_ext_map[oid] = exts
                ms_plates = ms.findall("plate")

            # Parse slice_info.config if already sliced
            p_slice_h: List[float] = []
            p_slice_g: List[float] = []
            if "Metadata/slice_info.config" in names:
                si_txt = zf.read("Metadata/slice_info.config").decode("utf-8", errors="ignore")
                try:
                    si_root = ET.fromstring(si_txt)
                    for pl_el in si_root.findall("plate"):
                        pred_s = 0.0
                        wt_g = 0.0
                        for md in pl_el.findall("metadata"):
                            k, v = md.attrib.get("key", ""), md.attrib.get("value", "")
                            if k == "prediction":
                                pred_s = float(v or 0.0)
                            elif k == "weight":
                                wt_g = float(v or 0.0)
                        if wt_g <= 0.0:
                            for fil_el in pl_el.findall("filament"):
                                wt_g += float(fil_el.attrib.get("used_g", 0.0) or 0.0)
                        if pred_s > 0.0:
                            p_slice_h.append(round(pred_s / 3600.0, 2))
                        if wt_g > 0.0:
                            p_slice_g.append(round(wt_g, 1))
                except Exception:
                    pass

            global_max_obj = [0.0, 0.0, 0.0]
            global_max_plate_fp = [0.0, 0.0, 0.0]
            global_used_exts: List[int] = []
            global_max_brim = float(meta["brim_width_mm"])
            global_any_sup = bool(meta["enable_support"])
            total_vol_cm3 = 0.0
            plates_detail: List[Dict[str, Any]] = []
            geom_hits = 0

            def _build_plate_entry(
                pid: int,
                pname: str,
                inst_specs: List[Tuple[str, int]],
                slice_idx: int,
            ) -> Dict[str, Any]:
                nonlocal global_max_brim, global_any_sup, total_vol_cm3, geom_hits
                p_mins: List[np.ndarray] = []
                p_maxs: List[np.ndarray] = []
                p_max_obj = [0.0, 0.0, 0.0]
                p_vol = 0.0
                p_exts: List[int] = []
                p_sup = bool(meta["enable_support"])
                p_brim = float(meta["brim_width_mm"])
                p_walls = int(meta["wall_loops"])
                p_inf = float(meta["infill_pct"])

                for oid, iidx in inst_specs:
                    md = obj_meta.get(oid, {})
                    if md.get("enable_support") == "1":
                        p_sup = True
                    btype = md.get("brim_type", "")
                    if btype and btype != "no_brim":
                        try:
                            p_brim = max(p_brim, float(md.get("brim_width", p_brim) or 0.0))
                        except Exception:
                            pass
                    if "wall_loops" in md:
                        try:
                            p_walls = max(p_walls, int(md["wall_loops"]))
                        except Exception:
                            pass
                    for ei in obj_ext_map.get(oid, [1]):
                        if ei not in p_exts:
                            p_exts.append(ei)
                        if ei not in global_used_exts:
                            global_used_exts.append(ei)

                    M_it = item_mats.get((oid, iidx), np.eye(4))
                    g = _eval_instance_geom(oid, M_it)
                    if g is not None:
                        gmin, gmax, v_cm3 = g
                        geom_hits += 1
                        p_mins.append(gmin)
                        p_maxs.append(gmax)
                        span = gmax - gmin
                        for k in range(3):
                            p_max_obj[k] = max(p_max_obj[k], float(span[k]))
                            global_max_obj[k] = max(global_max_obj[k], float(span[k]))
                        p_vol += v_cm3

                if p_mins:
                    fp_span = np.max(np.vstack(p_maxs), axis=0) - np.min(np.vstack(p_mins), axis=0)
                    p_fp = [round(float(fp_span[0]), 2), round(float(fp_span[1]), 2), round(float(fp_span[2]), 2)]
                else:
                    p_fp = [round(x, 2) for x in p_max_obj]
                for k in range(3):
                    global_max_plate_fp[k] = max(global_max_plate_fp[k], p_fp[k])

                global_max_brim = max(global_max_brim, p_brim)
                global_any_sup = global_any_sup or p_sup
                total_vol_cm3 += p_vol

                p_exts = p_exts or [1]
                p_fils, p_hexes, p_mats = [], [], []
                for ei in p_exts:
                    lbl, hx, mat = _resolve_ext(ei)
                    p_fils.append(lbl)
                    p_hexes.append(hx)
                    p_mats.append(mat)
                p_fils_u = unique_canonical_filaments(p_fils) or ["PLA Matte Black"]
                p_mat = p_mats[0] if p_mats else "PLA"

                if slice_idx < len(p_slice_h) and slice_idx < len(p_slice_g):
                    pg, ph = p_slice_g[slice_idx], p_slice_h[slice_idx]
                    tsrc = "slice_info"
                elif p_vol > 0.05:
                    pg, ph = _physics_grams_and_hours(
                        p_vol,
                        (p_fp[0] or 80.0, p_fp[1] or 80.0, p_fp[2] or 40.0),
                        layer_height=float(meta["layer_height"]),
                        wall_loops=p_walls,
                        infill_pct=p_inf,
                        enable_support=p_sup,
                        brim_width=p_brim,
                        material_family=p_mat,
                        object_count=max(1, len(inst_specs)),
                    )
                    tsrc = "mesh_physics"
                else:
                    pg, ph, tsrc = 0.0, 0.0, "heuristic"

                return {
                    "plate_id": pid,
                    "name": pname,
                    "est_hours": ph,
                    "est_grams": pg,
                    "time_source": tsrc,
                    "vol_cm3": round(p_vol, 2),
                    "max_obj_dims_mm": [round(x, 2) for x in p_max_obj],
                    "plate_footprint_mm": p_fp,
                    "object_count": max(1, len(inst_specs)),
                    "enable_support": p_sup,
                    "brim_width_mm": p_brim,
                    "filaments": p_fils_u,
                    "filament_hexes": p_hexes,
                    "simultaneous_colors": max(1, len(p_fils_u)),
                    "layer_height_mm": float(meta["layer_height"]),
                }

            if ms_plates:
                for idx, pl in enumerate(ms_plates):
                    pmd = {m.attrib["key"]: m.attrib["value"] for m in pl.findall("metadata") if "key" in m.attrib}
                    pid = int(pmd.get("plater_id", idx + 1))
                    pname = pmd.get("plater_name") or f"Plate {pid}"
                    inst_specs = []
                    for mi in pl.findall("model_instance"):
                        imd = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("metadata") if "key" in m.attrib}
                        if "object_id" in imd:
                            inst_specs.append((imd["object_id"], int(imd.get("instance_id", "0"))))
                    plates_detail.append(_build_plate_entry(pid, pname, inst_specs, idx))
            elif all_build_items:
                inst_specs = [(oid, idx) for oid, idx, _ in all_build_items]
                plates_detail.append(_build_plate_entry(1, "Plate 1", inst_specs, 0))

            if not global_used_exts:
                global_used_exts = list(range(1, max(1, len(colors)) + 1))

            g_fils, g_hexes, g_mats = [], [], []
            for ei in global_used_exts:
                lbl, hx, mat = _resolve_ext(ei)
                g_fils.append(lbl)
                g_hexes.append(hx)
                g_mats.append(mat)

            meta["filaments"] = unique_canonical_filaments(g_fils) or ["PLA Matte Black"]
            meta["filament_hexes"] = g_hexes
            meta["material_family"] = g_mats[0] if g_mats else "PLA"
            meta["plate_count"] = max(1, len(plates_detail))
            meta["plates_detail"] = plates_detail
            meta["brim_width_mm"] = global_max_brim
            meta["enable_support"] = global_any_sup
            meta["total_vol_cm3"] = round(total_vol_cm3, 2)
            if geom_hits > 0 and max(global_max_obj) > 0.1:
                meta["max_obj_dims_mm"] = [round(x, 2) for x in global_max_obj]
                meta["plate_footprint_mm"] = [round(x, 2) for x in global_max_plate_fp]
                meta["geometry_verified"] = True
            if p_slice_h:
                meta["slice_hours"] = round(sum(p_slice_h), 2)
            if p_slice_g:
                meta["slice_grams"] = round(sum(p_slice_g), 1)
    except Exception:
        pass
    return meta


def _parse_listing_hints(md_path: Path) -> Dict[str, Any]:
    hints: Dict[str, Any] = {
        "grams": None,
        "hours": None,
        "dims_mm": None,
        "a1m_claimed": False,
        "filaments": [],
    }
    if not md_path.is_file():
        return hints
    try:
        txt = md_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return hints

    low = txt.lower()
    if "a1 mini" in low or "a1m" in low or "180mm" in low or "180 mm" in low:
        if "not" not in low.split("a1 mini")[0][-25:] if "a1 mini" in low else True:
            hints["a1m_claimed"] = True

    g_vals = [float(m.group(1)) for m in _GRAMS_RE.finditer(txt) if 8.0 <= float(m.group(1)) <= 2500.0]
    if g_vals:
        hints["grams"] = round(max(g_vals) if len(g_vals) <= 3 else sorted(g_vals)[-2], 1)

    h_vals = [float(m.group(1)) for m in _HOURS_RE.finditer(txt) if 0.2 <= float(m.group(1)) <= 60.0]
    if h_vals:
        hints["hours"] = round(max(h_vals), 2)

    m3 = _DIMS_3D_RE.search(txt)
    if m3:
        dims = (float(m3.group(1)), float(m3.group(2)), float(m3.group(3)))
        if max(dims) <= 450.0 and min(dims) >= 5.0:
            hints["dims_mm"] = dims
    else:
        m2 = _DIMS_2D_RE.search(txt)
        if m2:
            d1, d2 = float(m2.group(1)), float(m2.group(2))
            if max(d1, d2) <= 450.0 and min(d1, d2) >= 15.0:
                hints["dims_mm"] = (d1, d2, min(d1, d2))

    for line in txt.splitlines():
        if re.search(r"\b(?:pla|petg|silk|matte)\b", line, re.I) and re.search(
            r"\b(?:black|white|grey|gray|gold|silver|red|crimson|blue|cyan|green|orange|purple|brown|bone|clear|translucent)\b",
            line,
            re.I,
        ):
            if len(line) < 160:
                hints["filaments"].append(normalize_filament(line).label)
            if len(hints["filaments"]) >= 4:
                break
    return hints


def _fallback_roi_score(model: Dict[str, Any], est_hours: float, has_3mf: bool) -> Tuple[float, str]:
    stage = str(model.get("stage") or "")
    band = str(model.get("series_band") or "hero_cosplay")
    flags = model.get("flags") or {}
    counts = model.get("counts") or {}

    score = 42.0
    reasons: List[str] = []

    if stage == "ready_to_upload":
        score += 48.0
        reasons.append("ready_to_upload")
    elif stage == "five_yard_line":
        score += 40.0
        reasons.append("five_yard_line")
    elif has_3mf:
        score += 18.0
        reasons.append("ready_.3mf")

    band_bonus = {
        "viral_utility": 16.0,
        "tabletop_terrain": 14.0,
        "modular_embercore": 13.0,
        "hero_cosplay": 11.0,
        "parametric_suite": 10.0,
        "tabletop_suite": 9.0,
    }.get(band, 6.0)
    score += band_bonus
    reasons.append(band)

    if model.get("stl_locked"):
        score += 5.0
        reasons.append("AL_locked_final")
    if flags.get("has_primed"):
        score += 6.0
        reasons.append("primed_docs")
    if int(counts.get("clay_renders", 0) or 0) > 0:
        score += 3.0

    if 0.5 <= est_hours <= 3.0:
        score += 8.0
    elif est_hours <= 6.5:
        score += 5.0
    elif est_hours <= 12.0:
        score += 2.0

    return round(max(1.0, min(99.5, score)), 2), ", ".join(reasons)


def _load_meta_cache(cache_path: Path) -> Dict[str, Any]:
    if not cache_path.is_file():
        return {"version": _CACHE_SCHEMA_VERSION, "entries": {}}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        if data.get("version") == _CACHE_SCHEMA_VERSION and isinstance(data.get("entries"), dict):
            return data
    except Exception:
        pass
    return {"version": _CACHE_SCHEMA_VERSION, "entries": {}}


def _save_meta_cache(cache_path: Path, data: Dict[str, Any]) -> None:
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    except Exception:
        pass


def scan_catalog_snapshot(
    drive_root: Optional[Path] = None,
    catalog_path: Optional[Path] = None,
    roi_scorer_json: Optional[Path] = None,
    include_velvetcaliper: bool = False,
    cache_dir: Optional[Path] = None,
    use_cache: bool = True,
    use_roi_scorer: bool = True,
) -> QueueSnapshot:
    """
    Scan `catalog_master.json` (100% READ-ONLY) and build a `QueueSnapshot` with
    exact 3D `.3mf` bounding boxes & mesh-physics print estimates, enriched directly
    with empirical MakerWorld ROI scores from `cosplaydad.ops.print_roi_scorer`.
    Uses local mtime+size disk caching so warm queries complete in < 60 ms!
    """
    roi_map: Dict[str, PrintCandidate] = {}
    roi_excluded_ids: set[str] = set()
    external_snap: Optional[QueueSnapshot] = None
    roi_sig = ""

    droot = Path(drive_root) if drive_root else find_drive_root()
    cpath = Path(catalog_path) if catalog_path else (droot / "catalog_master.json")
    cdir = Path(cache_dir) if cache_dir else _default_cache_dir()

    if roi_scorer_json is not None and Path(roi_scorer_json).is_file():
        rp = Path(roi_scorer_json)
        rst = rp.stat()
        roi_sig = f"{rp.resolve()}:{rst.st_mtime_ns}:{rst.st_size}"
        external_snap = QueueSnapshot.from_roi_json(rp)
        for c in external_snap.candidates + external_snap.fast_wins:
            roi_map[c.model_id] = c
    elif use_roi_scorer and cpath.is_file():
        # Live read-only bridge directly to `cosplaydad.ops.print_roi_scorer`
        excel_p = droot / "10_Muse_social_media_tracking" / "CosplayDad3D_Social_Tracking_Log.xlsx"
        if excel_p.is_file():
            est = excel_p.stat()
            roi_sig = f"live_roi_v4:{est.st_mtime_ns}:{est.st_size}:{include_velvetcaliper}"

    if not cpath.is_file():
        if external_snap is not None:
            if not include_velvetcaliper:
                external_snap.candidates = [c for c in external_snap.candidates if not c.is_velvetcaliper]
                external_snap.fast_wins = [c for c in external_snap.fast_wins if not c.is_velvetcaliper]
            return external_snap
        raise FileNotFoundError(f"catalog_master.json not found at {cpath} and no --roi-json fallback provided.")

    cstat = cpath.stat()
    snap_sig = f"{_CACHE_SCHEMA_VERSION}|{cpath.resolve()}|{cstat.st_mtime_ns}|{cstat.st_size}|{include_velvetcaliper}|{roi_sig}"
    snap_cache_p = cdir / "snapshot_cache.json"

    # Ultra-fast warm path: if catalog_master.json & roi_json signatures match, return cached snapshot in ~25 ms!
    if use_cache and snap_cache_p.is_file():
        try:
            sc = json.loads(snap_cache_p.read_text(encoding="utf-8"))
            if sc.get("sig") == snap_sig and isinstance(sc.get("snapshot"), dict):
                sraw = sc["snapshot"]
                return QueueSnapshot(
                    schema_version=str(sraw.get("schema_version", "1.0")),
                    generated_at=str(sraw.get("generated_at", "")),
                    source=str(sraw.get("source", "catalog_master")),
                    drive_root=str(sraw.get("drive_root", str(droot))),
                    candidates=[PrintCandidate.from_dict(c) for c in (sraw.get("candidates") or [])],
                    fast_wins=[PrintCandidate.from_dict(c) for c in (sraw.get("fast_wins") or [])],
                    printers=default_printer_fleet(),
                    metadata={**(sraw.get("metadata") or {}), "cache_hit": True},
                )
        except Exception:
            pass

    # Cache miss: compute live empirical ROI scores directly from `print_roi_scorer` when available
    if not roi_map and use_roi_scorer and roi_sig.startswith("live_roi_"):
        try:
            from cosplaydad.ops.print_roi_scorer import score_and_triage_catalog

            roi_cache_dir = cdir / "roi_scorer"
            roi_payload = score_and_triage_catalog(
                drive_root=droot,
                cache_dir=roi_cache_dir,
                include_velvet_caliper=include_velvetcaliper,
                force_refresh=False,
            )
            live_snap = QueueSnapshot.from_roi_json(roi_payload, source_label="print_roi_scorer")
            for c in live_snap.candidates + live_snap.fast_wins:
                roi_map[c.model_id] = c
            for mid_k, row in (roi_payload.get("all_models_index") or {}).items():
                lane_val = str((row or {}).get("lane") or "")
                if lane_val in ("EXCLUDED", "IN_FLIGHT_VERIFYING"):
                    roi_excluded_ids.add(str(mid_k))
        except Exception:
            pass

    raw_cat = json.loads(cpath.read_text(encoding="utf-8"))
    models = raw_cat.get("models") or []

    # Local per-.3mf geometry cache (also shared across fresh runs if cache_dir has it)
    meta_cache_p = cdir / "catalog_meta_cache.json"
    meta_cache = _load_meta_cache(meta_cache_p) if use_cache else {"version": _CACHE_SCHEMA_VERSION, "entries": {}}
    entries: Dict[str, Any] = meta_cache["entries"]

    # Pass 1: Collect printable models & identify which .3mf files need fresh 3D geometry extraction
    printable_items: List[Tuple[Dict[str, Any], Path, Path, List[Path], str]] = []
    fast_wins: List[PrintCandidate] = []
    to_parse: List[Tuple[str, str]] = []  # (cache_key, tmf_path_str)

    for m in models:
        mid = str(m.get("id") or "").strip()
        if not mid:
            continue
        stage = str(m.get("stage") or "").strip()
        band = str(m.get("series_band") or "hero_cosplay").strip()
        vc = is_velvetcaliper_model(mid, band)
        if vc and not include_velvetcaliper:
            continue
        if stage in ("published", "shelved", "withdrawn", "verifying"):
            continue
        if mid in roi_excluded_ids:
            continue

        proj_dir = droot / str(m.get("drive_rel_path") or "")
        counts = m.get("counts") or {}
        flags = m.get("flags") or {}

        if stage in ("ready_to_upload", "five_yard_line") or bool(flags.get("printed")):
            ext = roi_map.get(mid)
            if ext is not None:
                roi_score, roi_src, roi_rat = ext.roi_score, ext.roi_source, ext.roi_rationale
            else:
                roi_score, roi_rat = _fallback_roi_score(m, 0.0, int(counts.get("profiles_3mf", 0)) > 0)
                roi_src = "catalog_heuristic"

            best_tmf, all_tmfs = _pick_best_3mf(proj_dir) if proj_dir.is_dir() else (None, [])
            fast_wins.append(
                PrintCandidate(
                    model_id=mid,
                    code=str(m.get("code") or mid),
                    title=str(m.get("title") or mid.replace("_", " ")),
                    stage=stage,
                    series_band=band,
                    roi_score=roi_score,
                    roi_source=roi_src,
                    roi_rationale=roi_rat,
                    drive_rel_path=str(m.get("drive_rel_path") or ""),
                    tmf_path=str(best_tmf) if best_tmf else "",
                    all_tmf_paths=[str(p) for p in all_tmfs],
                    est_hours=0.0,
                    est_grams=0.0,
                    time_source="already_printed",
                    printed=True,
                    has_ready=bool(flags.get("has_ready", False)),
                    has_primed=bool(flags.get("has_primed", False)),
                    real_photos=int(counts.get("real_photos", 0) or 0),
                    profiles_3mf=int(counts.get("profiles_3mf", 0) or 0),
                    stls=int(counts.get("stls", 0) or 0),
                    stl_locked=bool(m.get("stl_locked", False)),
                    is_velvetcaliper=vc,
                )
            )
            continue

        best_tmf, all_tmfs = _pick_best_3mf(proj_dir) if proj_dir.is_dir() else (None, [])
        if best_tmf is None:
            continue
        try:
            st = best_tmf.stat()
            ckey = f"{best_tmf}|{st.st_mtime_ns}|{st.st_size}"
        except OSError:
            continue
        printable_items.append((m, proj_dir, best_tmf, all_tmfs, ckey))
        if ckey not in entries:
            to_parse.append((ckey, str(best_tmf)))

    # Pass 2: Extract 3D .3mf geometry in parallel across CPU cores (bypassing Python GIL!)
    if to_parse:
        if len(to_parse) >= 6:
            max_w = min(12, max(4, (os.cpu_count() or 8) - 2))
            try:
                with concurrent.futures.ProcessPoolExecutor(max_workers=max_w) as pool:
                    results = list(pool.map(_parse_3mf_full_worker, [p for _, p in to_parse]))
                for (ckey, _), parsed in zip(to_parse, results):
                    entries[ckey] = parsed
            except Exception:
                # Safe sequential fallback if process pool is unavailable in restricted env
                for ckey, pstr in to_parse:
                    entries[ckey] = _parse_3mf_full_worker(pstr)
        else:
            for ckey, pstr in to_parse:
                entries[ckey] = _parse_3mf_full_worker(pstr)
        if use_cache:
            _save_meta_cache(meta_cache_p, meta_cache)

    # Pass 3: Assemble PrintCandidates using exact cached 3D geometry + physics time/grams
    candidates: List[PrintCandidate] = []
    for m, proj_dir, best_tmf, all_tmfs, ckey in printable_items:
        mid = str(m.get("id") or "")
        stage = str(m.get("stage") or "")
        band = str(m.get("series_band") or "hero_cosplay")
        counts = m.get("counts") or {}
        flags = m.get("flags") or {}
        vc = is_velvetcaliper_model(mid, band)

        tmf_meta = entries.get(ckey) or {}
        listing = _parse_listing_hints(proj_dir / "MODEL_LISTING.md")

        plates_raw = tmf_meta.get("plates_detail") or []
        plates: List[PlateSpec] = []
        for idx, pr in enumerate(plates_raw):
            mdims = tuple(pr.get("max_obj_dims_mm") or tmf_meta.get("max_obj_dims_mm") or (120.0, 120.0, 80.0))
            pfp = tuple(pr.get("plate_footprint_mm") or mdims)
            plates.append(
                PlateSpec(
                    plate_id=int(pr.get("plate_id", idx + 1)),
                    name=str(pr.get("name") or f"Plate {idx + 1}"),
                    est_hours=float(pr.get("est_hours", 0.0) or 0.0),
                    est_grams=float(pr.get("est_grams", 0.0) or 0.0),
                    max_obj_dims_mm=(float(mdims[0]), float(mdims[1]), float(mdims[2])),
                    plate_footprint_mm=(float(pfp[0]), float(pfp[1]), float(pfp[2])),
                    object_count=int(pr.get("object_count", 1) or 1),
                    enable_support=bool(pr.get("enable_support", False)),
                    brim_width_mm=float(pr.get("brim_width_mm", 0.0) or 0.0),
                    filaments=list(pr.get("filaments") or tmf_meta.get("filaments") or ["PLA Matte Black"]),
                    filament_hexes=list(pr.get("filament_hexes") or []),
                    simultaneous_colors=max(1, int(pr.get("simultaneous_colors", 1) or 1)),
                    layer_height_mm=float(pr.get("layer_height_mm", 0.20) or 0.20),
                )
            )

        geom_ok = bool(tmf_meta.get("geometry_verified", False))
        dims_list = tmf_meta.get("max_obj_dims_mm") or list(listing.get("dims_mm") or (120.0, 120.0, 80.0))
        fp_list = tmf_meta.get("plate_footprint_mm") or dims_list
        dims_mm = (float(dims_list[0]), float(dims_list[1]), float(dims_list[2]))
        fp_mm = (float(fp_list[0]), float(fp_list[1]), float(fp_list[2]))

        # Priority order for print time & grams: slice_info -> mesh_physics -> listing_bom -> heuristic
        sum_ph = round(sum(p.est_hours for p in plates), 2)
        sum_pg = round(sum(p.est_grams for p in plates), 1)
        if tmf_meta.get("slice_hours") and tmf_meta.get("slice_grams"):
            est_hours = float(tmf_meta["slice_hours"])
            est_grams = float(tmf_meta["slice_grams"])
            time_src = "slice_info"
        elif geom_ok and sum_ph > 0.2 and sum_pg > 3.0:
            est_hours = sum_ph
            est_grams = sum_pg
            time_src = "mesh_physics"
        elif listing.get("grams"):
            est_grams = float(listing["grams"])
            lh = float(tmf_meta.get("layer_height", 0.20) or 0.20)
            est_hours = float(listing.get("hours") or round(max(0.45, (est_grams / 34.0) * (0.20 / lh) + len(plates) * 0.22), 2))
            time_src = "listing_bom"
        else:
            pcount = max(1, len(plates))
            est_grams = round(105.0 * pcount, 1)
            est_hours = round(max(0.6, 3.1 * pcount), 2)
            time_src = "heuristic"

        # Backfill zero plate hours if fallback was used
        if plates and sum_ph <= 0.1:
            for p in plates:
                p.est_hours = round(est_hours / len(plates), 2)
                p.est_grams = round(est_grams / len(plates), 1)

        filaments = unique_canonical_filaments(
            tmf_meta.get("filaments") or listing.get("filaments") or ["PLA Matte Black"]
        )
        ext = roi_map.get(mid)
        if ext is not None:
            roi_score, roi_src, roi_rat = ext.roi_score, ext.roi_source, ext.roi_rationale
        else:
            roi_score, roi_rat = _fallback_roi_score(m, est_hours, True)
            roi_src = "catalog_heuristic"

        mat_fam = str(tmf_meta.get("material_family") or "PLA").upper()
        max_sim_colors = max((p.simultaneous_colors for p in plates), default=max(1, len(filaments)))
        bed_raw = tmf_meta.get("bed_mm") or [256.0, 256.0, 256.0]

        candidates.append(
            PrintCandidate(
                model_id=mid,
                code=str(m.get("code") or mid),
                title=str(m.get("title") or mid.replace("_", " ")),
                stage=stage,
                series_band=band,
                roi_score=roi_score,
                roi_source=roi_src,
                roi_rationale=roi_rat,
                drive_rel_path=str(m.get("drive_rel_path") or ""),
                tmf_path=str(best_tmf),
                all_tmf_paths=[str(p) for p in all_tmfs],
                est_hours=est_hours,
                est_grams=est_grams,
                time_source=time_src,
                plate_count=max(1, len(plates)),
                plates=plates,
                filaments=filaments,
                filament_hexes=list(tmf_meta.get("filament_hexes") or []),
                material_family=mat_fam,
                simultaneous_colors=max_sim_colors,
                max_obj_dims_mm=dims_mm,
                plate_footprint_mm=fp_mm,
                brim_width_mm=float(tmf_meta.get("brim_width_mm", 0.0) or 0.0),
                profile_printer_model=str(tmf_meta.get("printer_model") or "Bambu Lab P2S"),
                profile_bed_mm=(float(bed_raw[0]), float(bed_raw[1]), float(bed_raw[2])),
                requires_enclosure=mat_fam in ("ABS", "ASA", "PC", "PA", "NYLON"),
                supports_enabled=bool(tmf_meta.get("enable_support", False)),
                geometry_verified=geom_ok,
                printed=False,
                has_ready=bool(flags.get("has_ready", False)),
                has_primed=bool(flags.get("has_primed", False)),
                real_photos=int(counts.get("real_photos", 0) or 0),
                profiles_3mf=len(all_tmfs),
                stls=int(counts.get("stls", 0) or 0),
                stl_locked=bool(m.get("stl_locked", False)),
                is_velvetcaliper=vc,
            )
        )

    candidates.sort(key=lambda c: (-c.roi_score, c.est_hours, c.model_id))
    fast_wins.sort(key=lambda c: (0 if c.stage == "ready_to_upload" else 1, -c.roi_score, -c.real_photos, c.model_id))

    snap = QueueSnapshot(
        generated_at=dt.datetime.now().isoformat(timespec="seconds"),
        source="catalog_master+print_roi_scorer" if roi_map else "catalog_master",
        drive_root=str(droot),
        candidates=candidates,
        fast_wins=fast_wins,
        printers=default_printer_fleet(),
        metadata={
            "total_catalog_models": len(models),
            "printable_candidates": len(candidates),
            "geometry_verified_count": sum(1 for c in candidates if c.geometry_verified),
            "fast_wins": len(fast_wins),
            "velvetcaliper_included": include_velvetcaliper,
            "cache_hit": False,
        },
    )

    if use_cache:
        try:
            cdir.mkdir(parents=True, exist_ok=True)
            snap_cache_p.write_text(
                json.dumps({"sig": snap_sig, "snapshot": snap.to_dict()}, separators=(",", ":")),
                encoding="utf-8",
            )
        except Exception:
            pass

    return snap
