#!/usr/bin/env python3
"""
Auto-Exploded Isometric Assembly Diagram + Cutaway + Fast-Hook MP4 Reel Studio
==============================================================================
Generates high-converting MakerWorld, Reddit (`r/BambuLab`), and Instagram Reels
engineering visuals directly from any multi-part Bambu Studio `.3mf` or STL folder:

  1. Automatic multi-part extraction (preserving plate assignments, filament colors,
     clean display names, geometry extents, and estimated PLA mass).
  2. Intelligent assembly reconstruction (handles both already-assembled CAD exports
     AND multi-plate print-bed `.3mf` kits, including split-plane axial matching and
     multi-layer radial/vertical lantern/enclosure stacks) + iterative 3D & 2D
     camera-projected zero-overlap explosion solver.
  3. Studio-grade headless Blender 5.2 Cycles OPTIX isometric renders (with 3D glowing
     axial alignment dashed guide lines + optional translucent cutaway reveal):
       - Web 4:3 (`2400x1800`) annotated diagram with non-crossing leader lines,
         numbered callout badges, BOM/part-count legend strip, and `3D CAD PREVIEW`.
       - Vertical 9:16 (`1080x1920`) reel poster / exploded story card.
       - Cutaway X-Ray hero render (`2400x1800`) revealing internal cores/keys.
  4. Fast-hook 7.5-second (`225` frames @ `30 fps`, `1080x1920`, H.264 `yuv420p`) MP4 Reel:
       - `0.0-1.5s`: Hero assembled prop punch-in ("FREE ON MAKERWORLD")
       - `1.5-5.5s`: Smooth cubic exploded-view pull-apart + 3/4 turntable sweep
       - `5.5-7.5s`: Crisp snap-back assembly + `@CosplayDad3D` end-card

Every headless Blender invocation strictly acquires `acquire_blender_gpu_lock()`.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFilter

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.plate_audit import _parse_3mf_plates
from cosplaydad.config import find_blender_exe
from cosplaydad.media.cover_style_engine import (
    CATEGORY_THEMES,
    CategoryKey,
    load_din,
)


# Curated high-separation workshop material palette (RGB 0..1)
STUDIO_PART_PALETTE: List[Tuple[float, float, float]] = [
    (0.20, 0.23, 0.29),  # Matte forged charcoal
    (0.68, 0.54, 0.34),  # Burnished antique bronze
    (0.26, 0.72, 0.86),  # Electric cyan anodized
    (0.76, 0.79, 0.84),  # Satin forged steel
    (0.84, 0.48, 0.22),  # Warm copper / amber
    (0.46, 0.52, 0.62),  # Gunmetal slate
    (0.28, 0.74, 0.56),  # Emerald anodized
    (0.74, 0.42, 0.58),  # Deep crimson-plum
    (0.86, 0.74, 0.38),  # Champagne gold
    (0.40, 0.62, 0.84),  # Cobalt steel
    (0.60, 0.64, 0.70),  # Pewter silver
]


@dataclass
class PartSpec:
    part_id: int
    raw_name: str
    display_name: str
    plate_id: int
    plate_name: str
    filament_hex: str
    material_role: str
    mesh: trimesh.Trimesh
    volume_cm3: float
    est_grams: float
    extents_mm: List[float]
    bounds_mm: List[List[float]]
    centroid_mm: List[float]
    z0_flat_area_mm2: float = 0.0


@dataclass
class ExplodedPartTransform:
    part_id: int
    raw_name: str
    display_name: str
    plate_id: int
    material_role: str
    color_rgb: List[float]
    est_grams: float
    assembled_rot_deg: List[float]       # XYZ Euler degrees applied to raw centered mesh
    assembled_pos_mm: List[float]        # World center in assembled pose
    explosion_vec_mm: List[float]        # Offset added at t=1 (exploded_pos = assembled + vec)
    guide_anchor_local_mm: List[float]   # Mating anchor point in assembled world frame
    guide_parent_id: Optional[int] = None
    extents_assembled_mm: List[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])


@dataclass
class ExplodedDiagramConfig:
    title: str
    subtitle: str = "MULTI-PART SNAP & KEYED ASSEMBLY"
    badge_text: str = "EXPLODED ASSEMBLY GUIDE"
    category: CategoryKey = "cosplay_props"
    azim_deg: float = -36.0
    elev_deg: float = 22.0
    explosion_margin_factor: float = 1.15
    render_cutaway: bool = True
    render_reel: bool = True
    reel_duration_s: float = 6.5
    reel_fps: int = 30
    still_samples: int = 36
    reel_engine: str = "BLENDER_EEVEE"  # Fast raytraced EEVEE in Blender 5.2
    max_tris_per_part: int = 120_000
    assembly_mode: str = "auto"  # "auto" | "preserve" | "reconstruct"
    custom_overrides: Optional[Dict[str, Dict[str, Any]]] = None


def _clean_part_name(raw_name: str) -> str:
    s = Path(raw_name).stem
    s = re.sub(r"^(?:Flinns_Lantern_XL_19in_)?(?:LED_)?\d+[A-Za-z]?[_\-\s]+", "", s)
    s = re.sub(r"_mm$", "", s, flags=re.IGNORECASE)
    s = s.replace("_", " ").replace("-", " ")
    s = re.sub(r"\s+", " ", s).strip()
    if not s:
        s = raw_name
    # Preserve technical acronyms
    words = []
    for w in s.split():
        if w.upper() in ("LED", "ESP32", "PETG", "PLA", "USB", "XL", "HEX", "60LED"):
            words.append(w.upper())
        elif re.match(r"^\d+Wrap$", w, re.IGNORECASE):
            words.append(w)
        else:
            words.append(w.capitalize() if w.islower() else w)
    return " ".join(words)


def _infer_material_role(name: str, plate_name: str = "") -> str:
    """Classify part role strictly from its OWN object name (only consulting plate_name for PETG/translucent)."""
    nl = name.lower()
    pl = plate_name.lower()
    if any(k in nl for k in ("diffuser", "translucent", "lens", "glass", "window", "petg")):
        return "diffuser_petg"
    if any(k in nl for k in ("spiral", "60led", "led_core", "led core", "light_core", "embercore")):
        return "led_core"
    if any(k in nl for k in ("key", "pin", "bolt", "screw", "dowel", "peg", "fastener", "hinge_pin")):
        return "hardware_key"
    if any(k in nl for k in ("door", "cover", "lid", "hatch", "panel")):
        return "access_door"
    if any(k in nl for k in ("crown", "chimney", "bail", "handle", "finial", "shackle", "pendant", "trim", "guard", "pommel")):
        return "accent_trim"
    if any(k in nl for k in ("main", "body", "frame", "receiver", "barrel", "muzzle", "chassis", "housing")):
        return "main_body"
    if any(k in pl for k in ("translucent", "diffuser", "petg")):
        return "diffuser_petg"
    return "main_body"


def _hex_to_rgb01(hx: str) -> Optional[Tuple[float, float, float]]:
    if not hx:
        return None
    s = hx.strip().lstrip("#")
    if len(s) >= 6:
        try:
            r = int(s[0:2], 16) / 255.0
            g = int(s[2:4], 16) / 255.0
            b = int(s[4:6], 16) / 255.0
            return (r, g, b)
        except ValueError:
            return None
    return None


def _parse_3mf_colors(tmf_path: Path) -> Tuple[List[str], Dict[str, int]]:
    """Read filament colors and per-object extruder index from a Bambu `.3mf`."""
    fil_colors: List[str] = []
    obj_ext: Dict[str, int] = {}
    with zipfile.ZipFile(tmf_path, "r") as zf:
        if "Metadata/project_settings.config" in zf.namelist():
            ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
            fc = ps.get("filament_colour", [])
            if isinstance(fc, list):
                fil_colors = [str(c) for c in fc]
        if "Metadata/model_settings.config" in zf.namelist():
            ms_root = ET.fromstring(zf.read("Metadata/model_settings.config"))
            for o in ms_root.findall("object"):
                oid = o.attrib.get("id", "")
                md = {m.attrib["key"]: m.attrib["value"] for m in o.findall("metadata") if "key" in m.attrib}
                ext = int(md.get("extruder", "1") or 1)
                obj_ext[oid] = ext
    return fil_colors, obj_ext


def extract_parts_from_3mf(tmf_path: Path) -> List[PartSpec]:
    """Extract all distinct mesh parts across every plate of a Bambu `.3mf`."""
    tmf_path = Path(tmf_path)
    _bed_dims, plates = _parse_3mf_plates(tmf_path)
    fil_colors, obj_ext = _parse_3mf_colors(tmf_path)

    parts: List[PartSpec] = []
    pid_counter = 1
    for pl in plates:
        plate_id = int(pl["plate_id"])
        plate_name = str(pl["name"])
        for o in pl["objects"]:
            tm = trimesh.Trimesh(vertices=o["verts"], faces=o["faces"], process=False)
            if len(tm.faces) == 0:
                continue
            trimesh.repair.fix_normals(tm)
            mn, mx = tm.bounds[0], tm.bounds[1]
            ext = mx - mn
            fv = tm.vertices[tm.faces]
            z0_mask = (fv[:, :, 2].max(axis=1) <= mn[2] + 0.45) & (tm.face_normals[:, 2] < -0.90)
            z0_area = float(tm.area_faces[z0_mask].sum())

            vol_mm3 = abs(float(tm.volume)) if tm.is_watertight else float(np.prod(np.maximum(ext, 1.0)) * 0.28)
            vol_cm3 = vol_mm3 / 1000.0
            # Typical FDM 15% gyroid + 2-3 walls effective mass factor (~0.45 of solid PLA 1.24 g/cm3)
            est_g = max(1.0, round(vol_cm3 * 1.24 * 0.48, 1))

            oid = str(o.get("object_id", ""))
            ext_idx = obj_ext.get(oid, 1) - 1
            fhex = fil_colors[ext_idx] if 0 <= ext_idx < len(fil_colors) else ""
            raw_name = str(o["name"])
            parts.append(
                PartSpec(
                    part_id=pid_counter,
                    raw_name=raw_name,
                    display_name=_clean_part_name(raw_name),
                    plate_id=plate_id,
                    plate_name=plate_name,
                    filament_hex=fhex,
                    material_role=_infer_material_role(raw_name, plate_name),
                    mesh=tm,
                    volume_cm3=round(vol_cm3, 2),
                    est_grams=est_g,
                    extents_mm=[round(float(x), 2) for x in ext],
                    bounds_mm=[[round(float(x), 2) for x in mn], [round(float(x), 2) for x in mx]],
                    centroid_mm=[round(float(x), 2) for x in tm.centroid],
                    z0_flat_area_mm2=round(z0_area, 1),
                )
            )
            pid_counter += 1
    return parts


def extract_parts_from_stl_dir(stl_dir: Path) -> List[PartSpec]:
    """Extract all split STL parts from a directory (skipping assembled reference STLs if split parts exist)."""
    stl_dir = Path(stl_dir)
    all_stls = sorted(stl_dir.glob("*.stl"))
    if not all_stls:
        raise FileNotFoundError(f"No .stl files found in {stl_dir}")

    skip_tokens = ("full_assembled", "display_reference", "_v1.")
    filtered = [p for p in all_stls if not any(tok in p.name.lower() for tok in skip_tokens)]
    chosen = filtered if len(filtered) >= 2 else all_stls

    parts: List[PartSpec] = []
    for idx, sp in enumerate(chosen, start=1):
        tm = trimesh.load(str(sp), force="mesh")
        if isinstance(tm, trimesh.Scene):
            tm = trimesh.util.concatenate(tuple(tm.geometry.values()))
        trimesh.repair.fix_normals(tm)
        mn, mx = tm.bounds[0], tm.bounds[1]
        ext = mx - mn
        fv = tm.vertices[tm.faces]
        z0_mask = (fv[:, :, 2].max(axis=1) <= mn[2] + 0.45) & (tm.face_normals[:, 2] < -0.90)
        z0_area = float(tm.area_faces[z0_mask].sum())
        vol_mm3 = abs(float(tm.volume)) if tm.is_watertight else float(np.prod(np.maximum(ext, 1.0)) * 0.28)
        vol_cm3 = vol_mm3 / 1000.0
        est_g = max(1.0, round(vol_cm3 * 1.24 * 0.48, 1))
        parts.append(
            PartSpec(
                part_id=idx,
                raw_name=sp.stem,
                display_name=_clean_part_name(sp.stem),
                plate_id=1,
                plate_name="STL Folder",
                filament_hex="",
                material_role=_infer_material_role(sp.stem),
                mesh=tm,
                volume_cm3=round(vol_cm3, 2),
                est_grams=est_g,
                extents_mm=[round(float(x), 2) for x in ext],
                bounds_mm=[[round(float(x), 2) for x in mn], [round(float(x), 2) for x in mx]],
                centroid_mm=[round(float(x), 2) for x in tm.centroid],
                z0_flat_area_mm2=round(z0_area, 1),
            )
        )
    return parts


def extract_parts(source: Path) -> List[PartSpec]:
    source = Path(source)
    if source.is_dir():
        return extract_parts_from_stl_dir(source)
    if source.suffix.lower() == ".3mf":
        return extract_parts_from_3mf(source)
    raise ValueError(f"Unsupported multi-part source (expected .3mf or STL dir): {source}")


# ---------------------------------------------------------------------------
# Geometric Rotation, Assembly Reconstruction & Zero-Overlap Explosion Solver
# ---------------------------------------------------------------------------

def _euler_xyz_matrix(deg: Sequence[float]) -> np.ndarray:
    rx, ry, rz = [math.radians(float(a)) for a in deg]
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float64)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float64)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float64)
    return Rz @ Ry @ Rx


def _part_box_after_rot(part: PartSpec, rot_deg: Sequence[float]) -> Tuple[np.ndarray, np.ndarray]:
    """Return `(extents, sample_verts_centered)` after rotating raw mesh centered at its bbox center."""
    v = part.mesh.vertices
    c = 0.5 * (v.min(axis=0) + v.max(axis=0))
    # Subsample deterministically for blazing-fast overlap/projection math
    step = max(1, len(v) // 2500)
    vs = v[::step] - c
    R = _euler_xyz_matrix(rot_deg)
    vr = vs @ R.T
    ext = vr.max(axis=0) - vr.min(axis=0)
    return ext, vr


def _is_print_plate_layout(parts: List[PartSpec]) -> bool:
    """Detect whether parts are laid out on build plate(s) vs already assembled in 3D space."""
    if len({p.plate_id for p in parts}) > 1:
        return True
    # Single plate: if >= 80% of parts rest at min_z ~ 0 AND their XY AABBs do not overlap, it's a print plate
    zmins = [p.bounds_mm[0][2] for p in parts]
    on_bed = sum(1 for z in zmins if abs(z) < 0.8)
    if on_bed < max(2, int(0.75 * len(parts))):
        return False
    # Check XY overlap
    overlaps = 0
    for i in range(len(parts)):
        b1 = parts[i].bounds_mm
        for j in range(i + 1, len(parts)):
            b2 = parts[j].bounds_mm
            ox = min(b1[1][0], b2[1][0]) - max(b1[0][0], b2[0][0])
            oy = min(b1[1][1], b2[1][1]) - max(b1[0][1], b2[0][1])
            if ox > 2.0 and oy > 2.0:
                overlaps += 1
    return overlaps == 0


def _pick_part_color(part: PartSpec, idx: int, total_parts: int) -> List[float]:
    role = part.material_role
    if role == "diffuser_petg":
        return [0.76, 0.90, 0.96]  # Frosted translucent PETG ice-cyan
    if role == "led_core":
        return [0.18, 0.84, 0.96]  # Electric EmberCore cyan LED strip accent
    if role == "hardware_key":
        return [0.84, 0.68, 0.30] if idx % 2 == 0 else [0.24, 0.78, 0.92]  # Distinct gold/cyan keys!
    if role == "access_door":
        return [0.34, 0.39, 0.48]  # Contrasting dark slate door
    if role == "accent_trim":
        # Distinct metallic bronze/copper/gold accents
        trim_cols = [
            [0.72, 0.56, 0.32],
            [0.64, 0.44, 0.28],
            [0.78, 0.66, 0.38],
            [0.52, 0.58, 0.68],
        ]
        return trim_cols[idx % len(trim_cols)]
    # Check filament hex only if it isn't flat near-identical white/black across all parts
    rgb = _hex_to_rgb01(part.filament_hex)
    if rgb is not None and total_parts <= 4:
        # Brighten pitch-black slightly so sculptural details shine in studio renders
        lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
        if 0.14 <= lum <= 0.85:
            return [round(c, 3) for c in rgb]
    col = STUDIO_PART_PALETTE[idx % len(STUDIO_PART_PALETTE)]
    return [round(c, 3) for c in col]


def _detect_split_axial_prop(parts: List[PartSpec]) -> bool:
    """Detect split-plane axial prop kits (e.g., Front Barrel + Rear Receiver + Hex Keys)."""
    names = [p.raw_name.lower() for p in parts]
    has_front = any(any(t in n for t in ("front", "muzzle", "barrel", "blade", "tip")) for n in names)
    has_rear = any(any(t in n for t in ("rear", "receiver", "grip", "stock", "hilt", "pommel")) for n in names)
    # Also verify large flat Z=0 split planes on both major parts
    large_flat = [p for p in parts if p.z0_flat_area_mm2 >= 600.0 and max(p.extents_mm) >= 100.0]
    return has_front and has_rear and len(large_flat) >= 2 and len(parts) <= 6


def _project_points_camera(
    pts_3d: np.ndarray,
    cam_pos: np.ndarray,
    cam_target: np.ndarray,
    lens_mm: float = 55.0,
    sensor_w_mm: float = 36.0,
    aspect: float = 4.0 / 3.0,
) -> np.ndarray:
    """Project (N, 3) world points into normalized image coordinates (u, v) in [-1, 1]."""
    fwd = cam_target - cam_pos
    fwd /= max(1e-9, float(np.linalg.norm(fwd)))
    world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    right = np.cross(fwd, world_up)
    if np.linalg.norm(right) < 1e-6:
        right = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    else:
        right /= float(np.linalg.norm(right))
    up = np.cross(right, fwd)

    rel = pts_3d - cam_pos[None, :]
    x_cam = rel @ right
    y_cam = rel @ up
    z_cam = np.maximum(1.0, rel @ fwd)

    tan_hx = (0.5 * sensor_w_mm) / lens_mm
    tan_hy = tan_hx / aspect
    u = x_cam / (z_cam * tan_hx)
    v = y_cam / (z_cam * tan_hy)
    return np.column_stack([u, v])


def _aabb_3d_overlap(mn1: np.ndarray, mx1: np.ndarray, mn2: np.ndarray, mx2: np.ndarray, margin: float = 0.0) -> float:
    ov = np.minimum(mx1 + margin, mx2 + margin) - np.maximum(mn1 - margin, mn2 - margin)
    if np.all(ov > 0.0):
        return float(np.prod(ov))
    return 0.0


def _bbox_2d_iou_and_overlap(b1: Tuple[float, float, float, float], b2: Tuple[float, float, float, float], pad: float = 0.015) -> float:
    x0 = max(b1[0] - pad, b2[0] - pad)
    y0 = max(b1[1] - pad, b2[1] - pad)
    x1 = min(b1[2] + pad, b2[2] + pad)
    y1 = min(b1[3] + pad, b2[3] + pad)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    inter = (x1 - x0) * (y1 - y0)
    a1 = max(1e-6, (b1[2] - b1[0]) * (b1[3] - b1[1]))
    a2 = max(1e-6, (b2[2] - b2[0]) * (b2[3] - b2[1]))
    return inter / min(a1, a2)


def solve_assembly_and_explosion(
    parts: List[PartSpec],
    cfg: ExplodedDiagramConfig,
) -> Tuple[List[ExplodedPartTransform], Dict[str, Any]]:
    """
    Compute coherent assembled poses AND zero-overlap exploded vectors + axial guide anchors
    for ANY multi-part `.3mf` or STL folder.
    """
    if not parts:
        raise ValueError("Cannot compute explosion layout for 0 parts")

    is_plate = _is_print_plate_layout(parts)
    use_reconstruct = (cfg.assembly_mode == "reconstruct") or (cfg.assembly_mode == "auto" and is_plate)

    # Initial assembled poses & preliminary explosion directions
    transforms: List[ExplodedPartTransform] = []
    unit_dirs: List[np.ndarray] = []
    base_dists: List[float] = []

    if not use_reconstruct:
        # Parts are ALREADY in world assembled space! Center whole assembly at origin.
        all_mins = np.min([p.bounds_mm[0] for p in parts], axis=0)
        all_maxs = np.max([p.bounds_mm[1] for p in parts], axis=0)
        asm_center = 0.5 * (all_mins + all_maxs)
        asm_ext = np.maximum(all_maxs - all_mins, 10.0)
        dom_axis_idx = int(np.argmax(asm_ext))
        dom_axis = np.zeros(3, dtype=np.float64)
        dom_axis[dom_axis_idx] = 1.0

        # Largest part stays anchored
        anchor_idx = int(np.argmax([p.volume_cm3 for p in parts]))
        for i, p in enumerate(parts):
            c_rel = np.array(p.centroid_mm, dtype=np.float64) - asm_center
            ext_p = np.array(p.extents_mm, dtype=np.float64)
            if i == anchor_idx:
                d_vec = np.zeros(3, dtype=np.float64)
                dist = 0.0
            else:
                norm = float(np.linalg.norm(c_rel))
                if norm < 2.0:
                    # Co-centric internal part: push along cross-axis
                    d_vec = np.array([0.0, -0.8, 0.6], dtype=np.float64)
                    d_vec /= np.linalg.norm(d_vec)
                else:
                    # Blend radial centroid vector with dominant assembly axis for clean engineering pull-apart
                    radial = c_rel / norm
                    proj = float(np.dot(radial, dom_axis))
                    d_vec = radial + (0.65 * np.sign(proj) * dom_axis if abs(proj) > 0.25 else 0.0)
                    d_vec /= max(1e-9, float(np.linalg.norm(d_vec)))
                dist = max(45.0, float(np.max(ext_p)) * 0.65)

            transforms.append(
                ExplodedPartTransform(
                    part_id=p.part_id,
                    raw_name=p.raw_name,
                    display_name=p.display_name,
                    plate_id=p.plate_id,
                    material_role=p.material_role,
                    color_rgb=_pick_part_color(p, i, len(parts)),
                    est_grams=p.est_grams,
                    assembled_rot_deg=[0.0, 0.0, 0.0],
                    assembled_pos_mm=[round(float(x), 2) for x in c_rel],
                    explosion_vec_mm=[0.0, 0.0, 0.0],
                    guide_anchor_local_mm=[round(float(x), 2) for x in c_rel],
                    guide_parent_id=parts[anchor_idx].part_id if i != anchor_idx else None,
                    extents_assembled_mm=list(p.extents_mm),
                )
            )
            unit_dirs.append(d_vec)
            base_dists.append(dist)

    elif _detect_split_axial_prop(parts):
        # ARCHETYPE 1: Split-plane axial prop (e.g., MW_307 pistol, sword, rifle, staff)
        # Reconstruct along X axis: Front (-X) <-> Keys (center) <-> Rear (+X), upright in +Z!
        front_parts = []
        rear_parts = []
        key_parts = []
        other_parts = []
        for idx, p in enumerate(parts):
            nl = p.raw_name.lower()
            if p.material_role == "hardware_key":
                key_parts.append((idx, p))
            elif any(t in nl for t in ("front", "muzzle", "barrel", "blade", "tip")):
                front_parts.append((idx, p))
            elif any(t in nl for t in ("rear", "receiver", "grip", "stock", "hilt", "pommel")):
                rear_parts.append((idx, p))
            else:
                other_parts.append((idx, p))

        # Solve exact split-face upright orientation using world-X rolls (`Rx_post @ Ry(+-90)`):
        # Guarantees rear grip points straight DOWN (-Z) and front/rear split-face cross-sections mate flush!
        import warnings
        from scipy.spatial.transform import Rotation as SciRot

        def _split_face_stats(p: PartSpec, rot_obj: SciRot) -> Dict[str, Any]:
            v = p.mesh.vertices
            c = 0.5 * (v.min(axis=0) + v.max(axis=0))
            step = max(1, len(v) // 3000)
            vc = v[::step] - c
            zmin = float(v[:, 2].min() - c[2])
            low = vc[vc[:, 2] <= zmin + 1.2]
            if len(low) < 6:
                low = vc[vc[:, 2] <= np.percentile(vc[:, 2], 5)]
            vr = rot_obj.apply(vc)
            lr = rot_obj.apply(low)
            ext = vr.max(axis=0) - vr.min(axis=0)
            cut_ctr = lr.mean(axis=0)
            cut_ext = np.ptp(lr, axis=0)
            z_below = float(cut_ctr[2] - vr[:, 2].min())
            z_above = float(vr[:, 2].max() - cut_ctr[2])
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                eul = [round(float(a), 2) for a in rot_obj.as_euler("xyz", degrees=True)]
            return {
                "euler_xyz": eul,
                "ext": ext,
                "cut_ctr": cut_ctr,
                "cut_ext": cut_ext,
                "z_below": z_below,
                "z_above": z_above,
            }

        def _best_rear_orientation(p: PartSpec) -> Dict[str, Any]:
            base = SciRot.from_euler("y", 90.0, degrees=True)  # Z=0 cut -> -X, part extends +X
            best = None
            best_score = -1e9
            for roll in (0.0, 90.0, 180.0, -90.0):
                R = SciRot.from_euler("x", roll, degrees=True) * base
                st = _split_face_stats(p, R)
                ext = st["ext"]
                # Prefer upright tall profile (Z > Y), plus grip/heavier drop hanging DOWN (z_below > z_above)!
                score = (ext[2] - ext[1]) * 3.0 + (st["z_below"] - st["z_above"]) * 1.4
                if score > best_score:
                    best_score = score
                    best = st
            assert best is not None
            return best

        def _best_front_orientation(p: PartSpec, rear_st: Optional[Dict[str, Any]]) -> Dict[str, Any]:
            base = SciRot.from_euler("y", -90.0, degrees=True)  # Z=0 cut -> +X, barrel extends -X
            best = None
            best_score = -1e9
            for roll in (0.0, 90.0, 180.0, -90.0):
                R = SciRot.from_euler("x", roll, degrees=True) * base
                st = _split_face_stats(p, R)
                score = 0.0
                if rear_st is not None:
                    # Match split-face Y and Z spans & cut-face Z offset polarity!
                    dy_err = abs(float(st["cut_ext"][1]) - float(rear_st["cut_ext"][1]))
                    dz_err = abs(float(st["cut_ext"][2]) - float(rear_st["cut_ext"][2]))
                    score -= (dy_err * 2.5 + dz_err * 1.5)
                    # Prefer matching vertical drop polarity (same side below barrel centerline)
                    if (st["z_below"] - st["z_above"]) * (rear_st["z_below"] - rear_st["z_above"]) > 0:
                        score += 20.0
                else:
                    score = float(st["z_below"] - st["z_above"])
                if score > best_score:
                    best_score = score
                    best = st
            assert best is not None
            return best

        # Solve rear first so front matches its exact split-plane cross-section!
        rear_st_ref: Optional[Dict[str, Any]] = None
        rear_solved: Dict[int, Dict[str, Any]] = {}
        for idx, p in rear_parts:
            st = _best_rear_orientation(p)
            rear_solved[idx] = st
            if rear_st_ref is None:
                rear_st_ref = st

        # Place exact mating split-face centroid at (X=0, Y=0, Z=0)!
        front_ext_x = 0.0
        rear_ext_x = 0.0
        pre_map: Dict[int, Tuple[List[float], np.ndarray, np.ndarray, float, np.ndarray, Optional[int]]] = {}

        anchor_pid = rear_parts[0][1].part_id if rear_parts else parts[0].part_id
        for idx, p in front_parts:
            st = _best_front_orientation(p, rear_st_ref)
            ext = st["ext"]
            front_ext_x = float(ext[0])
            # Shift part so its split-face centroid sits right at (0, 0, 0)
            pos = -st["cut_ctr"]
            anchor = np.array([0.0, 0.0, 0.0], dtype=np.float64)
            pre_map[idx] = (st["euler_xyz"], pos, np.array([-1.0, 0.0, 0.0]), max(68.0, float(ext[0]) * 0.46), anchor, anchor_pid)

        for idx, p in rear_parts:
            st = rear_solved[idx]
            ext = st["ext"]
            rear_ext_x = float(ext[0])
            pos = -st["cut_ctr"]
            anchor = np.array([0.0, 0.0, 0.0], dtype=np.float64)
            pre_map[idx] = (st["euler_xyz"], pos, np.array([+1.0, 0.0, 0.0]), max(55.0, float(ext[0]) * 0.28), anchor, None)

        # Alignment keys sit right at seam X=0, oriented lengthwise along X!
        key_parts_sorted = sorted(key_parts, key=lambda kv: kv[1].volume_cm3, reverse=True)
        for k_rank, (idx, p) in enumerate(key_parts_sorted):
            e_raw = np.array(p.extents_mm, dtype=np.float64)
            long_ax = int(np.argmax(e_raw))
            if long_ax == 1:
                rot = [0.0, 0.0, 90.0]
            elif long_ax == 2:
                rot = [0.0, 90.0, 0.0]
            else:
                rot = [0.0, 0.0, 0.0]
            z_pos = -4.0 if k_rank == 0 else +24.0 + 18.0 * (k_rank - 1)
            pos = np.array([0.0, 0.0, z_pos], dtype=np.float64)
            if k_rank == 0:
                d_vec = np.array([-0.15, 0.0, -0.10], dtype=np.float64)
                dist = 14.0
            else:
                d_vec = np.array([-0.12, -0.08, +0.99], dtype=np.float64)
                dist = 44.0 + 26.0 * (k_rank - 1)
            d_vec /= max(1e-9, float(np.linalg.norm(d_vec)))
            pre_map[idx] = (rot, pos, d_vec, dist, pos.copy(), anchor_pid)

        for k_o, (idx, p) in enumerate(other_parts):
            pos = np.array([0.0, 0.0, 50.0 + k_o * 45.0], dtype=np.float64)
            pre_map[idx] = ([0.0, 0.0, 0.0], pos, np.array([0.0, 0.0, 1.0]), 70.0, pos.copy(), anchor_pid)

        # Center assembled prop around X=0
        x_shift = 0.25 * (front_ext_x - rear_ext_x)
        for i, p in enumerate(parts):
            rot, pos, d_vec, dist, anchor, g_par = pre_map[i]
            ext, _ = _part_box_after_rot(p, rot)
            pos_c = pos + np.array([x_shift, 0.0, 0.0])
            anc_c = anchor + np.array([x_shift, 0.0, 0.0])
            transforms.append(
                ExplodedPartTransform(
                    part_id=p.part_id,
                    raw_name=p.raw_name,
                    display_name=p.display_name,
                    plate_id=p.plate_id,
                    material_role=p.material_role,
                    color_rgb=_pick_part_color(p, i, len(parts)),
                    est_grams=p.est_grams,
                    assembled_rot_deg=rot,
                    assembled_pos_mm=[round(float(x), 2) for x in pos_c],
                    explosion_vec_mm=[0.0, 0.0, 0.0],
                    guide_anchor_local_mm=[round(float(x), 2) for x in anc_c],
                    guide_parent_id=g_par,
                    extents_assembled_mm=[round(float(x), 2) for x in ext],
                )
            )
            unit_dirs.append(d_vec)
            base_dists.append(dist)

    else:
        # ARCHETYPE 2: Multi-layer vertical/radial assembly kit (e.g., MW_60 Lantern, lamps, enclosures, multi-plate kits)
        # Identify main structural frame/body anchor
        def _anchor_score(p: PartSpec) -> float:
            nl = p.raw_name.lower()
            s = p.volume_cm3
            if any(t in nl for t in ("main", "frame", "body", "housing", "shell", "chassis")):
                s *= 4.0
            if p.material_role in ("hardware_key", "diffuser_petg"):
                s *= 0.1
            return s

        anchor_idx = int(np.argmax([_anchor_score(p) for p in parts]))
        anchor_p = parts[anchor_idx]
        anchor_ext = np.array(anchor_p.extents_mm, dtype=np.float64)
        ax, ay, az = float(anchor_ext[0]), float(anchor_ext[1]), float(anchor_ext[2])

        # Classify every part semantically into vertical/axial/lateral slots around anchor
        top_stack: List[Tuple[int, int, PartSpec]] = []   # (priority, idx, part)
        bot_stack: List[Tuple[int, int, PartSpec]] = []
        front_stack: List[Tuple[int, int, PartSpec]] = []
        rear_stack: List[Tuple[int, int, PartSpec]] = []
        core_parts: List[Tuple[int, PartSpec]] = []
        left_pins: List[Tuple[int, PartSpec]] = []
        right_pins: List[Tuple[int, PartSpec]] = []
        misc_parts: List[Tuple[int, PartSpec]] = []

        for idx, p in enumerate(parts):
            if idx == anchor_idx:
                continue
            nl = p.raw_name.lower()
            if p.material_role == "led_core":
                core_parts.append((idx, p))
            elif any(t in nl for t in ("pin", "hinge", "bolt", "screw", "clip")) or p.material_role == "hardware_key":
                if "right" in nl or "_r" in nl or nl.endswith("b"):
                    right_pins.append((idx, p))
                elif "left" in nl or "_l" in nl or nl.endswith("a"):
                    left_pins.append((idx, p))
                else:
                    (left_pins if len(left_pins) <= len(right_pins) else right_pins).append((idx, p))
            elif any(t in nl for t in ("crown", "chimney", "top", "cap", "lid", "bail", "handle")):
                prio = 2 if any(t in nl for t in ("bail", "handle", "ring")) else 1
                top_stack.append((prio, idx, p))
            elif any(t in nl for t in ("bottom", "base", "shackle", "finial", "pendant", "foot")):
                prio = 2 if any(t in nl for t in ("finial", "pendant", "drop")) else 1
                bot_stack.append((prio, idx, p))
            elif "front" in nl:
                prio = 1 if "diffuser" in nl else 2
                front_stack.append((prio, idx, p))
            elif any(t in nl for t in ("rear", "back", "door", "hatch")):
                prio = 1 if "diffuser" in nl else 2
                rear_stack.append((prio, idx, p))
            else:
                misc_parts.append((idx, p))

        top_stack.sort(key=lambda t: (t[0], t[2].part_id))
        bot_stack.sort(key=lambda t: (t[0], t[2].part_id))
        front_stack.sort(key=lambda t: (t[0], t[2].part_id))
        rear_stack.sort(key=lambda t: (t[0], t[2].part_id))

        slot_map: Dict[int, Tuple[List[float], np.ndarray, np.ndarray, float, np.ndarray]] = {}
        # Anchor at origin (0, 0, 0)
        slot_map[anchor_idx] = ([0.0, 0.0, 0.0], np.zeros(3), np.zeros(3), 0.0, np.zeros(3))

        # Core inside anchor -> explodes cleanly left (-X) with subtle forward offset so spiral LED core shines!
        for k, (idx, p) in enumerate(core_parts):
            pos = np.array([0.0, 0.0, 0.0], dtype=np.float64)
            d_vec = np.array([-0.92, -0.39, 0.05 * k], dtype=np.float64)
            d_vec /= np.linalg.norm(d_vec)
            dist = max(0.86 * ax, 168.0) + k * 75.0
            slot_map[idx] = ([0.0, 0.0, 0.0], pos, d_vec, dist, np.zeros(3))

        # Front stack (-Y)
        cur_y = -0.30 * ay
        for rank, (_, idx, p) in enumerate(front_stack):
            ey = p.extents_mm[1]
            pos = np.array([0.0, cur_y - 0.28 * ey, 0.0], dtype=np.float64)
            cur_y -= ey * 0.80
            d_vec = np.array([0.05 * rank, -1.0, -0.04], dtype=np.float64)
            d_vec /= np.linalg.norm(d_vec)
            dist = max(0.92 * ay + 62.0, 138.0) + rank * 95.0
            slot_map[idx] = ([0.0, 0.0, 0.0], pos, d_vec, dist, np.array([0.0, -0.42 * ay, 0.0]))

        # Rear stack (+Y): Diffuser first, Rear Door further back along +Y!
        cur_y = +0.30 * ay
        for rank, (_, idx, p) in enumerate(rear_stack):
            ey = p.extents_mm[1]
            pos = np.array([0.0, cur_y + 0.28 * ey, 0.0], dtype=np.float64)
            cur_y += ey * 0.80
            d_vec = np.array([0.14 * (rank + 1), +1.0, +0.03 * rank], dtype=np.float64)
            d_vec /= np.linalg.norm(d_vec)
            dist = max(1.05 * ay + 58.0, 145.0) + rank * 128.0
            slot_map[idx] = ([0.0, 0.0, 0.0], pos, d_vec, dist, np.array([0.0, +0.42 * ay, 0.0]))

        # Top stack (+Z): Crown -> Bail Handle (compact vertical rhythm so tall kits fill 4:3 boldly!)
        cur_z = +0.46 * az
        top_pin_z = +0.45 * az
        for rank, (_, idx, p) in enumerate(top_stack):
            ez = p.extents_mm[2]
            pos = np.array([0.0, 0.0, cur_z + 0.34 * ez], dtype=np.float64)
            if rank == 0:
                top_pin_z = cur_z + 0.34 * ez
            cur_z += ez * 0.78
            d_vec = np.array([0.0, 0.0, 1.0], dtype=np.float64)
            dist = 42.0 + rank * 74.0
            slot_map[idx] = ([0.0, 0.0, 0.0], pos, d_vec, dist, np.array([0.0, 0.0, +0.46 * az]))

        # Bottom stack (-Z): Shackle -> Finial Pendant
        cur_z = -0.46 * az
        for rank, (_, idx, p) in enumerate(bot_stack):
            ez = p.extents_mm[2]
            pos = np.array([0.0, 0.0, cur_z - 0.34 * ez], dtype=np.float64)
            cur_z -= ez * 0.78
            d_vec = np.array([0.0, 0.0, -1.0], dtype=np.float64)
            dist = 42.0 + rank * 68.0
            slot_map[idx] = ([0.0, 0.0, 0.0], pos, d_vec, dist, np.array([0.0, 0.0, -0.46 * az]))

        # Left & Right Hinge Pins (head outward, shaft pointing inward along +-X!)
        for k, (idx, p) in enumerate(left_pins):
            rot = [0.0, -90.0, 0.0] if p.extents_mm[2] > p.extents_mm[0] else [0.0, 0.0, 0.0]
            pos = np.array([-0.40 * ax, 0.0, top_pin_z - k * 28.0], dtype=np.float64)
            d_vec = np.array([-1.0, 0.0, 0.16], dtype=np.float64)
            d_vec /= np.linalg.norm(d_vec)
            dist = max(0.62 * ax, 128.0) + k * 45.0
            slot_map[idx] = (rot, pos, d_vec, dist, np.array([-0.36 * ax, 0.0, top_pin_z]))

        for k, (idx, p) in enumerate(right_pins):
            rot = [0.0, +90.0, 0.0] if p.extents_mm[2] > p.extents_mm[0] else [0.0, 0.0, 0.0]
            pos = np.array([+0.40 * ax, 0.0, top_pin_z - k * 28.0], dtype=np.float64)
            d_vec = np.array([+1.0, 0.0, 0.16], dtype=np.float64)
            d_vec /= np.linalg.norm(d_vec)
            dist = max(0.62 * ax, 128.0) + k * 45.0
            slot_map[idx] = (rot, pos, d_vec, dist, np.array([+0.36 * ax, 0.0, top_pin_z]))

        # Generic radial fallback for any remaining unclassified parts
        for k, (idx, p) in enumerate(misc_parts):
            ang = 2.0 * math.pi * (k + 0.5) / max(1, len(misc_parts))
            d_vec = np.array([math.cos(ang), math.sin(ang), 0.25], dtype=np.float64)
            d_vec /= np.linalg.norm(d_vec)
            pos = d_vec * (0.45 * max(ax, ay))
            slot_map[idx] = ([0.0, 0.0, 0.0], pos, d_vec, max(0.8 * ax, 130.0), np.zeros(3))

        for i, p in enumerate(parts):
            rot, pos, d_vec, dist, anc = slot_map[i]
            ext, _ = _part_box_after_rot(p, rot)
            transforms.append(
                ExplodedPartTransform(
                    part_id=p.part_id,
                    raw_name=p.raw_name,
                    display_name=p.display_name,
                    plate_id=p.plate_id,
                    material_role=p.material_role,
                    color_rgb=_pick_part_color(p, i, len(parts)),
                    est_grams=p.est_grams,
                    assembled_rot_deg=rot,
                    assembled_pos_mm=[round(float(x), 2) for x in pos],
                    explosion_vec_mm=[0.0, 0.0, 0.0],
                    guide_anchor_local_mm=[round(float(x), 2) for x in anc],
                    guide_parent_id=anchor_p.part_id if i != anchor_idx else None,
                    extents_assembled_mm=[round(float(x), 2) for x in ext],
                )
            )
            unit_dirs.append(d_vec)
            base_dists.append(dist)

    # Apply optional user overrides before separation refinement
    if cfg.custom_overrides:
        for i, t in enumerate(transforms):
            ov = cfg.custom_overrides.get(t.raw_name) or cfg.custom_overrides.get(str(t.part_id))
            if ov:
                if "rot_deg" in ov:
                    t.assembled_rot_deg = list(ov["rot_deg"])
                if "pos_mm" in ov:
                    t.assembled_pos_mm = list(ov["pos_mm"])
                if "dir" in ov:
                    dv = np.array(ov["dir"], dtype=np.float64)
                    unit_dirs[i] = dv / max(1e-9, float(np.linalg.norm(dv)))
                if "dist_mm" in ov:
                    base_dists[i] = float(ov["dist_mm"])

    # Precompute rotated sampled local vertices for fast 3D & 2D projected overlap solver
    sample_verts: List[np.ndarray] = []
    half_exts: List[np.ndarray] = []
    for p, t in zip(parts, transforms):
        ext, vr = _part_box_after_rot(p, t.assembled_rot_deg)
        t.extents_assembled_mm = [round(float(x), 2) for x in ext]
        sample_verts.append(vr)
        half_exts.append(0.5 * ext)

    # Iterative 3D AABB + 2D Isometric Projected Separation Solver!
    offsets = [unit_dirs[i] * (base_dists[i] * cfg.explosion_margin_factor) for i in range(len(parts))]
    az_r, el_r = math.radians(cfg.azim_deg), math.radians(cfg.elev_deg)
    cam_dir_unit = np.array(
        [math.cos(el_r) * math.sin(az_r), -math.cos(el_r) * math.cos(az_r), math.sin(el_r)],
        dtype=np.float64,
    )

    def _compute_exploded_boxes() -> Tuple[List[Tuple[np.ndarray, np.ndarray]], List[Tuple[float, float, float, float]]]:
        boxes_3d: List[Tuple[np.ndarray, np.ndarray]] = []
        all_pts = []
        for i, t in enumerate(transforms):
            pos = np.array(t.assembled_pos_mm, dtype=np.float64) + offsets[i]
            mn = pos - half_exts[i]
            mx = pos + half_exts[i]
            boxes_3d.append((mn, mx))
            all_pts.append(sample_verts[i] + pos[None, :])
        merged = np.vstack(all_pts)
        ctr = 0.5 * (merged.min(axis=0) + merged.max(axis=0))
        span = float(np.max(merged.max(axis=0) - merged.min(axis=0)))
        cam_pos = ctr + cam_dir_unit * (span * 2.35)
        boxes_2d: List[Tuple[float, float, float, float]] = []
        for pts in all_pts:
            uv = _project_points_camera(pts, cam_pos, ctr, lens_mm=58.0, aspect=4.0 / 3.0)
            boxes_2d.append((float(uv[:, 0].min()), float(uv[:, 1].min()), float(uv[:, 0].max()), float(uv[:, 1].max())))
        return boxes_3d, boxes_2d

    # Run up to 32 deterministic separation iterations
    for _it in range(32):
        boxes_3d, boxes_2d = _compute_exploded_boxes()
        any_conflict = False
        for i in range(len(parts)):
            for j in range(i + 1, len(parts)):
                ov3 = _aabb_3d_overlap(boxes_3d[i][0], boxes_3d[i][1], boxes_3d[j][0], boxes_3d[j][1], margin=10.0)
                ov2 = _bbox_2d_iou_and_overlap(boxes_2d[i], boxes_2d[j], pad=0.012)
                if ov3 > 0.0 or ov2 > 0.04:
                    any_conflict = True
                    # Push the non-anchored (or farther / smaller) part outward cleanly along its ray
                    ni = float(np.linalg.norm(unit_dirs[i]))
                    nj = float(np.linalg.norm(unit_dirs[j]))
                    if ni < 1e-6 and nj < 1e-6:
                        continue
                    mover = j if (ni < 1e-6 or (nj > 1e-6 and parts[j].volume_cm3 <= parts[i].volume_cm3)) else i
                    other = i if mover == j else j
                    step_mm = 22.0 if ov3 > 0.0 else 16.0
                    # If moving purely along unit_dir is nearly collinear with camera view ray, add small lateral screen-space spread
                    push_dir = unit_dirs[mover].copy()
                    if abs(float(np.dot(push_dir, cam_dir_unit))) > 0.84:
                        cam_right = np.cross(np.array([0.0, 0.0, 1.0]), cam_dir_unit)
                        cam_right /= max(1e-9, float(np.linalg.norm(cam_right)))
                        side = 1.0 if (boxes_2d[mover][0] + boxes_2d[mover][2]) >= (boxes_2d[other][0] + boxes_2d[other][2]) else -1.0
                        push_dir = push_dir * 0.72 + cam_right * (0.69 * side)
                        push_dir /= max(1e-9, float(np.linalg.norm(push_dir)))
                        unit_dirs[mover] = push_dir
                    offsets[mover] = offsets[mover] + push_dir * step_mm
        if not any_conflict:
            break

    # Final verification metrics
    final_3d, final_2d = _compute_exploded_boxes()
    pairs_3d_overlap = 0
    pairs_2d_overlap = 0
    max_2d_overlap = 0.0
    for i in range(len(parts)):
        transforms[i].explosion_vec_mm = [round(float(x), 2) for x in offsets[i]]
        for j in range(i + 1, len(parts)):
            if _aabb_3d_overlap(final_3d[i][0], final_3d[i][1], final_3d[j][0], final_3d[j][1], margin=0.0) > 0.0:
                pairs_3d_overlap += 1
            ov2 = _bbox_2d_iou_and_overlap(final_2d[i], final_2d[j], pad=0.0)
            max_2d_overlap = max(max_2d_overlap, ov2)
            if ov2 > 0.08:
                pairs_2d_overlap += 1

    layout_metrics = {
        "num_parts": len(parts),
        "num_plates": len({p.plate_id for p in parts}),
        "total_est_grams": round(sum(p.est_grams for p in parts), 1),
        "reconstructed_from_plate": bool(use_reconstruct),
        "pairs_3d_overlap": pairs_3d_overlap,
        "pairs_2d_overlap": pairs_2d_overlap,
        "max_2d_overlap_frac": round(max_2d_overlap, 4),
    }
    return transforms, layout_metrics


# ---------------------------------------------------------------------------
# Headless Blender 5.2 Studio Renderer (Diagrams + Cutaway + 8s Reel Frames)
# ---------------------------------------------------------------------------

_BLENDER_EXPLODED_SCRIPT = r'''
import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

manifest_path = Path(sys.argv[sys.argv.index("--") + 1])
cfg = json.loads(manifest_path.read_text(encoding="utf-8"))
MM = 0.001

def _set_engine(scene, engine_name, samples):
    scene.render.engine = engine_name
    if engine_name == "CYCLES":
        scene.cycles.samples = int(samples)
        scene.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for dt in ("OPTIX", "CUDA"):
                try:
                    prefs.compute_device_type = dt
                    prefs.get_devices()
                    if any(d.type == dt for d in prefs.devices):
                        for d in prefs.devices:
                            d.use = (d.type == dt)
                        scene.cycles.device = "GPU"
                        break
                except Exception:
                    continue
        except Exception:
            scene.cycles.device = "CPU"
    else:
        # Blender 5.2 fast EEVEE settings (blazing fast 225-frame animation!)
        if hasattr(scene, "eevee"):
            if hasattr(scene.eevee, "taa_render_samples"):
                scene.eevee.taa_render_samples = max(8, int(samples))
            if hasattr(scene.eevee, "use_raytracing"):
                scene.eevee.use_raytracing = False

def _make_part_material(name, rgb, role, cutaway_ghost=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    r, g, b = rgb

    if cutaway_ghost:
        # Translucent glass-like technical cutaway housing so internal cores/keys shine clearly!
        bsdf.inputs["Base Color"].default_value = (0.45, 0.62, 0.78, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Metallic"].default_value = 0.05
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = 0.24
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.55
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        return mat

    if role == "diffuser_petg":
        bsdf.inputs["Base Color"].default_value = (0.76, 0.92, 0.98, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.24
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.42
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = 0.86
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.28, 0.82, 0.96, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.22
    elif role == "led_core":
        bsdf.inputs["Base Color"].default_value = (0.22, 0.86, 0.98, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.22
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.16, 0.84, 1.0, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 1.65
    elif role == "hardware_key":
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.72
        bsdf.inputs["Roughness"].default_value = 0.26
    elif role == "accent_trim":
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.78
        bsdf.inputs["Roughness"].default_value = 0.28
    else:
        # Subtle cavity AO darkening for razor-sharp 3D print relief readability!
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.018
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (r * 0.34, g * 0.34, b * 0.36, 1.0)
        mix.inputs["B"].default_value = (r, g, b, 1.0)
        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.24
        bsdf.inputs["Roughness"].default_value = 0.36
    return mat

def _build_guide_dashes(scene, p0_m, p1_m, accent_rgb, collection_list):
    vec = p1_m - p0_m
    length = vec.length
    if length < 0.008:
        return
    direction = vec.normalized()
    dash_len = max(0.006, min(0.012, length * 0.08))
    gap_len = dash_len * 0.85
    rad = max(0.0009, min(0.0018, length * 0.009))

    mat = bpy.data.materials.get("GuideDashMat")
    if mat is None:
        mat = bpy.data.materials.new("GuideDashMat")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*accent_rgb, 1.0)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*accent_rgb, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 2.8

    quat = direction.to_track_quat("Z", "X")
    dist = dash_len * 0.6
    while dist < length - dash_len * 0.5:
        seg_end = min(length, dist + dash_len)
        seg_l = seg_end - dist
        if seg_l < 0.002:
            break
        mid = p0_m + direction * (dist + 0.5 * seg_l)
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=rad, depth=seg_l, location=mid)
        cyl = bpy.context.active_object
        cyl.rotation_euler = quat.to_euler()
        cyl.data.materials.append(mat)
        collection_list.append(cyl)
        dist += dash_len + gap_len

def _build_scene_objects():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.12

    world = bpy.data.worlds.new("ExplodedWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg_rgb = cfg.get("bg_rgb", [0.025, 0.035, 0.052])
    bg.inputs["Color"].default_value = (*bg_rgb, 1.0)
    bg.inputs["Strength"].default_value = 0.42

    objs = []
    for p in cfg["parts"]:
        bpy.ops.wm.stl_import(filepath=p["stl_path"])
        obj = bpy.context.active_object
        obj.name = f"Part_{p['part_id']:02d}"
        obj.scale = (MM, MM, MM)
        bpy.ops.object.transform_apply(scale=True)
        # Center geometry at local origin so rotation/translation match Python solver 1:1
        verts = obj.data.vertices
        xs = [v.co.x for v in verts]
        ys = [v.co.y for v in verts]
        zs = [v.co.z for v in verts]
        cx, cy, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))
        for v in verts:
            v.co.x -= cx
            v.co.y -= cy
            v.co.z -= cz
        obj.data.update()
        # Smooth with crisp edge split
        for poly in obj.data.polygons:
            poly.use_smooth = True
        mod = obj.modifiers.new("CrispEdge", type="EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(34.0)

        rot_deg = p["assembled_rot_deg"]
        obj.rotation_mode = "XYZ"
        obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")

        mat = _make_part_material(f"Mat_{p['part_id']}", p["color_rgb"], p["material_role"], cutaway_ghost=False)
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        objs.append((p, obj))

    # Camera
    cam_d = bpy.data.cameras.new("ExplodedCam")
    cam_d.lens = 58.0
    cam_d.sensor_width = 36.0
    cam_d.sensor_height = 24.0
    cam_d.sensor_fit = "HORIZONTAL"
    cam_d.clip_start = 0.005
    cam_d.clip_end = 40.0
    cam_o = bpy.data.objects.new("ExplodedCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    # 4-point dramatic museum CAD lighting rig (scaled dynamically after first placement)
    lights = []
    accent_rgb = cfg.get("accent_rgb", [0.13, 0.83, 0.93])
    light_specs = [
        ("KeyWarm", (-0.85, -1.05, 0.95), 24.0, 0.65, (1.0, 0.96, 0.90)),
        ("FillCool", (1.10, -0.75, 0.50), 10.5, 0.95, (0.84, 0.92, 1.0)),
        ("RimAccent", (0.55, 1.15, 0.72), 20.0, 0.75, tuple(0.45 + 0.55 * c for c in accent_rgb)),
        ("TopSoft", (0.0, -0.25, 1.35), 8.5, 1.10, (0.96, 0.98, 1.0)),
    ]
    for lname, ldir, en, sz, col in light_specs:
        ld = bpy.data.lights.new(lname, "AREA")
        ld.energy = en
        ld.size = sz
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lights.append((lo, ld, Vector(ldir), en, sz))

    return scene, objs, cam_o, cam_d, lights

def _set_explosion_factor(objs, t_val):
    for p, obj in objs:
        ap = Vector(p["assembled_pos_mm"]) * MM
        ev = Vector(p["explosion_vec_mm"]) * MM
        obj.location = ap + ev * t_val

def _compute_world_bounds(objs):
    bpy.context.view_layer.update()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for _p, obj in objs:
        for c in obj.bound_box:
            wc = obj.matrix_world @ Vector(c)
            mn.x, mn.y, mn.z = min(mn.x, wc.x), min(mn.y, wc.y), min(mn.z, wc.z)
            mx.x, mx.y, mx.z = max(mx.x, wc.x), max(mx.y, wc.y), max(mx.z, wc.z)
    return mn, mx

def _aim_camera_and_lights(scene, objs, cam_o, cam_d, lights, azim_deg, elev_deg, res_w, res_h, pad_x=1.42, pad_y=1.48, shift_y=0.0):
    mn, mx = _compute_world_bounds(objs)
    ctr = 0.5 * (mn + mx)
    span_vec = mx - mn
    span = max(span_vec.x, span_vec.y, span_vec.z, 0.05)

    # Position lights scaled around scene bounding sphere
    d_l = span * 2.1
    scale_e = (d_l / 1.0) ** 2
    for lo, ld, ldir, base_en, base_sz in lights:
        lo.location = ctr + ldir * d_l
        ld.energy = base_en * scale_e * 1.15
        ld.size = max(0.15, span * base_sz)
        lo.rotation_euler = (ctr - lo.location).to_track_quat("-Z", "Y").to_euler()

    # Exact camera distance fitting all 8 bounding-box corners with generous margin for callouts/header/legend
    az_r, el_r = math.radians(azim_deg), math.radians(elev_deg)
    cam_dir = Vector((math.cos(el_r) * math.sin(az_r), -math.cos(el_r) * math.cos(az_r), math.sin(el_r))).normalized()
    world_up = Vector((0.0, 0.0, 1.0))
    right = (-cam_dir).cross(world_up)
    if right.length < 1e-6:
        right = Vector((1.0, 0.0, 0.0))
    else:
        right.normalize()
    up = right.cross(-cam_dir).normalized()

    # Project all object bounding-box corners into camera right/up/depth basis
    max_rx, max_ry, max_depth = 0.01, 0.01, 0.01
    for _p, obj in objs:
        for c in obj.bound_box:
            wc = (obj.matrix_world @ Vector(c)) - ctr
            max_rx = max(max_rx, abs(wc.dot(right)))
            max_ry = max(max_ry, abs(wc.dot(up)))
            max_depth = max(max_depth, abs(wc.dot(cam_dir)))

    aspect = float(res_w) / max(1.0, float(res_h))
    if res_w >= res_h:
        cam_d.sensor_fit = "HORIZONTAL"
        tan_h = (0.5 * cam_d.sensor_width) / cam_d.lens
        tan_v = tan_h / aspect
    else:
        cam_d.sensor_fit = "VERTICAL"
        tan_v = (0.5 * cam_d.sensor_height) / cam_d.lens
        tan_h = tan_v * aspect

    dist_h = (max_rx * pad_x) / max(1e-4, tan_h)
    dist_v = (max_ry * pad_y) / max(1e-4, tan_v)
    dist = max(dist_h, dist_v) + max_depth * 0.92

    cam_d.shift_x = 0.0
    cam_d.shift_y = shift_y
    cam_o.location = ctr + cam_dir * dist
    cam_o.rotation_euler = (ctr - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    return ctr, span, dist

def _project_part_screen_boxes(scene, cam_o, objs, res_w, res_h):
    bpy.context.view_layer.update()
    out = {}
    for p, obj in objs:
        verts = obj.data.vertices
        step = max(1, len(verts) // 1600)
        us, vs = [], []
        for idx in range(0, len(verts), step):
            wc = obj.matrix_world @ verts[idx].co
            co_ndc = world_to_camera_view(scene, cam_o, wc)
            us.append(co_ndc.x * res_w)
            vs.append((1.0 - co_ndc.y) * res_h)
        # Center of mass projected
        c_ndc = world_to_camera_view(scene, cam_o, obj.matrix_world @ Vector((0, 0, 0)))
        out[str(p["part_id"])] = {
            "cx": round(float(c_ndc.x * res_w), 1),
            "cy": round(float((1.0 - c_ndc.y) * res_h), 1),
            "x0": round(float(min(us)), 1),
            "y0": round(float(min(vs)), 1),
            "x1": round(float(max(us)), 1),
            "y1": round(float(max(vs)), 1),
        }
    return out

scene, objs, cam_o, cam_d, lights = _build_scene_objects()
accent_rgb = cfg.get("accent_rgb", [0.13, 0.83, 0.93])
guide_objs = []

# 1. Render static Exploded Isometric Diagrams (Web 4:3 + Reel 9:16) with Cycles OPTIX
_set_engine(scene, "CYCLES", cfg.get("still_samples", 36))
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = True

_set_explosion_factor(objs, 1.0)

# Build 3D dashed axial guide lines between exploded parts & their mating anchors!
for p, obj in objs:
    ev = Vector(p["explosion_vec_mm"]) * MM
    if ev.length > 0.012:
        p0 = Vector(p["guide_anchor_local_mm"]) * MM
        p1 = Vector(p["assembled_pos_mm"]) * MM + ev
        _build_guide_dashes(scene, p0, p1, accent_rgb, guide_objs)

screen_meta = {}
for job in cfg.get("still_jobs", []):
    rw, rh = int(job["width"]), int(job["height"])
    scene.render.resolution_x = rw
    scene.render.resolution_y = rh
    _aim_camera_and_lights(
        scene, objs, cam_o, cam_d, lights,
        azim_deg=float(job["azim_deg"]),
        elev_deg=float(job["elev_deg"]),
        res_w=rw, res_h=rh,
        pad_x=float(job.get("pad_x", 1.44)),
        pad_y=float(job.get("pad_y", 1.54)),
        shift_y=float(job.get("shift_y", 0.0)),
    )
    scene.render.filepath = job["out_path"]
    bpy.ops.render.render(write_still=True)
    screen_meta[job["key"]] = _project_part_screen_boxes(scene, cam_o, objs, rw, rh)

# 2. Optional Cutaway / Translucent X-Ray Assembled Reveal!
if cfg.get("cutaway_job"):
    cj = cfg["cutaway_job"]
    for g in guide_objs:
        g.hide_render = True
    _set_explosion_factor(objs, 0.07)  # Micro-gap 7% shows seams + internal cores/keys through translucent shell!
    main_candidates = [(p, o) for p, o in objs if p["material_role"] == "main_body"]
    if main_candidates:
        # Make largest housing + front diffuser translucent glass cutaway, and super-glow internal LED core / keys!
        ghost_mat = _make_part_material("CutawayGhost", [0.42, 0.62, 0.80], "main_body", cutaway_ghost=True)
        glass_diff = _make_part_material("CutawayGlassDiff", [0.60, 0.82, 0.94], "diffuser_petg", cutaway_ghost=True)
        saved_mats = []
        for p, o in main_candidates[:1]:
            saved_mats.append((o, list(o.data.materials)))
            o.data.materials.clear()
            o.data.materials.append(ghost_mat)
        for p, o in objs:
            nl = p["raw_name"].lower()
            if p["material_role"] == "diffuser_petg" and "front" in nl:
                saved_mats.append((o, list(o.data.materials)))
                o.data.materials.clear()
                o.data.materials.append(glass_diff)
            elif p["material_role"] == "led_core":
                # Boost glowing cyan core so it shines vividly right through the cutaway cage!
                glow_mat = _make_part_material("CutawayCoreGlow", [0.16, 0.88, 1.0], "led_core", cutaway_ghost=False)
                bsdf_c = glow_mat.node_tree.nodes.get("Principled BSDF")
                if bsdf_c and "Emission Strength" in bsdf_c.inputs:
                    bsdf_c.inputs["Emission Strength"].default_value = 3.2
                saved_mats.append((o, list(o.data.materials)))
                o.data.materials.clear()
                o.data.materials.append(glow_mat)
        rw, rh = int(cj["width"]), int(cj["height"])
        scene.render.resolution_x = rw
        scene.render.resolution_y = rh
        _aim_camera_and_lights(
            scene, objs, cam_o, cam_d, lights,
            azim_deg=float(cj["azim_deg"]),
            elev_deg=float(cj["elev_deg"]),
            res_w=rw, res_h=rh,
            pad_x=1.22, pad_y=1.28, shift_y=-0.02,
        )
        scene.render.filepath = cj["out_path"]
        bpy.ops.render.render(write_still=True)
        for o, mats in saved_mats:
            o.data.materials.clear()
            for m in mats:
                o.data.materials.append(m)
    for g in guide_objs:
        g.hide_render = False

# Save projected screen coordinates JSON
Path(cfg["screen_meta_path"]).write_text(json.dumps(screen_meta, indent=2), encoding="utf-8")

# 3. Fast-Hook 6.5-second 1080x1920 30fps Reel Animation Frames
reel_cfg = cfg.get("reel_job")
if reel_cfg:
    frames_dir = Path(reel_cfg["frames_dir"])
    frames_dir.mkdir(parents=True, exist_ok=True)
    rw, rh = int(reel_cfg["width"]), int(reel_cfg["height"])
    n_frames = int(reel_cfg["n_frames"])
    fps = int(reel_cfg["fps"])
    _set_engine(scene, reel_cfg.get("engine", "BLENDER_EEVEE"), int(reel_cfg.get("samples", 8)))
    # Lift world ambient slightly during fast EEVEE reel so dark charcoal parts pop cleanly on mobile screens!
    if scene.world and scene.world.use_nodes and "Background" in scene.world.node_tree.nodes:
        scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.58
    # Speed up EEVEE significantly while keeping crisp key/rim modeling: disable shadow maps on Fill & Top lights!
    for lo, ld, _ldir, _en, _sz in lights:
        if lo.name in ("FillCool", "TopSoft") and hasattr(ld, "use_shadow"):
            ld.use_shadow = False
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.render.resolution_x = rw
    scene.render.resolution_y = rh

    # Compute assembled & exploded reference camera distances once for smooth zoom!
    # For wide horizontal props on a tall 9:16 phone screen, add a dramatic 18-deg camera bank!
    _set_explosion_factor(objs, 0.0)
    mn_a, mx_a = _compute_world_bounds(objs)
    ext_a = mx_a - mn_a
    is_wide_horiz = (ext_a.x > ext_a.z * 1.35)
    ctr_a, span_a, dist_a = _aim_camera_and_lights(scene, objs, cam_o, cam_d, lights, float(reel_cfg["base_azim"]), 18.0, rw, rh, pad_x=1.06 if is_wide_horiz else 1.18, pad_y=1.28)
    _set_explosion_factor(objs, 1.0)
    ctr_e, span_e, dist_e = _aim_camera_and_lights(scene, objs, cam_o, cam_d, lights, float(reel_cfg["base_azim"]), 22.0, rw, rh, pad_x=1.08 if is_wide_horiz else 1.20, pad_y=1.34)

    def _smoothstep(u):
        u = max(0.0, min(1.0, u))
        return u * u * (3.0 - 2.0 * u)

    def _ease_out_back(u):
        u = max(0.0, min(1.0, u))
        c1 = 1.35
        c3 = c1 + 1.0
        return 1.0 + c3 * ((u - 1.0) ** 3) + c1 * ((u - 1.0) ** 2)

    base_az = float(reel_cfg["base_azim"])
    tot_dur = n_frames / float(fps)
    t_hook_end = 1.35
    t_pull_end = 2.65
    t_orbit_end = max(4.6, tot_dur - 1.85)
    t_snap_end = max(5.3, tot_dur - 1.05)

    for f in range(n_frames):
        sec = f / float(fps)
        # Fast-hook pacing (6.5s default):
        # 0.00 - 1.35s : Hero assembled punch-in ("FREE ON MAKERWORLD")
        # 1.35 - 2.65s : Smooth cubic exploded pull-apart (t: 0 -> 1)
        # 2.65 - 4.65s : Exploded 3/4 turntable sweep (smooth 68 deg orbit + glowing guide lines!)
        # 4.65 - 5.45s : Crisp snap-back assembly (spring settle)
        # 5.45 - 6.50s : Assembled hero showcase + @CosplayDad3D CTA end-card
        if sec < t_hook_end:
            u = sec / t_hook_end
            t_exp = 0.0
            zoom_f = 1.06 - 0.12 * _smoothstep(u)
            az = base_az - 10.0 + 18.0 * _smoothstep(u)
            el = 14.0 + 5.0 * _smoothstep(u)
            show_guides = False
        elif sec < t_pull_end:
            u = (sec - t_hook_end) / max(0.1, t_pull_end - t_hook_end)
            t_exp = _smoothstep(u)
            zoom_f = 0.94 + 0.07 * t_exp
            az = base_az + 8.0 + 18.0 * u
            el = 19.0 + 5.0 * t_exp
            show_guides = t_exp > 0.35
        elif sec < t_orbit_end:
            u = (sec - t_pull_end) / max(0.1, t_orbit_end - t_pull_end)
            t_exp = 1.0
            zoom_f = 1.01
            az = base_az + 26.0 - 70.0 * _smoothstep(u)
            el = 24.0 - 4.0 * math.sin(math.pi * u)
            show_guides = True
        elif sec < t_snap_end:
            u = (sec - t_orbit_end) / max(0.1, t_snap_end - t_orbit_end)
            t_exp = max(0.0, 1.0 - _ease_out_back(u))
            zoom_f = 1.01 - 0.07 * _smoothstep(u)
            az = base_az - 44.0 + 36.0 * _smoothstep(u)
            el = 20.0 - 4.0 * _smoothstep(u)
            show_guides = t_exp > 0.35
        else:
            u = (sec - t_snap_end) / max(0.1, tot_dur - t_snap_end)
            t_exp = 0.0
            zoom_f = 0.94 + 0.04 * _smoothstep(u)
            az = base_az - 8.0 + 14.0 * _smoothstep(u)
            el = 16.0
            show_guides = False

        _set_explosion_factor(objs, t_exp)
        for g in guide_objs:
            g.hide_render = not show_guides

        ctr = ctr_a.lerp(ctr_e, min(1.0, t_exp))
        dist = (dist_a + (dist_e - dist_a) * min(1.0, t_exp)) * zoom_f
        az_r, el_r = math.radians(az), math.radians(el)
        cam_dir = Vector((math.cos(el_r) * math.sin(az_r), -math.cos(el_r) * math.cos(az_r), math.sin(el_r))).normalized()
        cam_d.shift_x = 0.0
        cam_d.shift_y = -0.02
        cam_o.location = ctr + cam_dir * dist
        rot_q = (ctr - cam_o.location).to_track_quat("-Z", "Y")
        if is_wide_horiz:
            # Subtle dynamic heroic diagonal tilt so horizontal props fill vertical 9:16 frames boldly!
            from mathutils import Quaternion
            rot_q = rot_q @ Quaternion((0.0, 0.0, 1.0), math.radians(-18.0))
        cam_o.rotation_euler = rot_q.to_euler()

        scene.render.filepath = str(frames_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)
'''


# ---------------------------------------------------------------------------
# Annotated Diagram Compositor (Zero-Crossing Leader Lines + Callouts + BOM)
# ---------------------------------------------------------------------------

def _make_studio_backdrop(w: int, h: int, theme_bg: Tuple[int, int, int], accent: Tuple[int, int, int]) -> Image.Image:
    """Rich dark radial gradient engineering studio backdrop."""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    radial = np.exp(-(((xx - 0.50) / 0.48) ** 2 + ((yy - 0.48) / 0.44) ** 2))
    base = np.array(theme_bg, dtype=np.float32)[None, None, :]
    glow = np.array(accent, dtype=np.float32)[None, None, :] * 0.14
    arr = base + glow * radial[..., None]
    # Subtle fine engineering grid lines at 3% opacity
    grid_step = max(48, w // 32)
    gx = (np.arange(w)[None, :] % grid_step) == 0
    gy = (np.arange(h)[:, None] % grid_step) == 0
    grid_mask = (gx | gy).astype(np.float32) * radial * 0.45
    arr += grid_mask[..., None] * np.array([18.0, 26.0, 36.0], dtype=np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _place_callout_badges_no_overlap(
    screen_boxes: Dict[str, Dict[str, float]],
    transforms: List[ExplodedPartTransform],
    w: int,
    h: int,
    header_bottom_y: int,
    legend_top_y: int,
    badge_radius: int,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Assign every part a circular numbered badge on the left or right clear perimeter rail,
    sorted strictly by projected Y coordinate so leader lines NEVER cross and badges NEVER overlap.
    """
    all_x0 = min(sb["x0"] for sb in screen_boxes.values())
    all_x1 = max(sb["x1"] for sb in screen_boxes.values())
    # Split left vs right using the anchor part's horizontal center (or visual span midpoint)
    # so parts on the left side of the main frame NEVER send leader lines across the main frame to the right!
    anchor_t = next((t for t in transforms if t.guide_parent_id is None), None)
    if anchor_t is not None and len(transforms) >= 6:
        cx_mid = float(screen_boxes[str(anchor_t.part_id)]["cx"]) + 10.0
    else:
        cx_mid = 0.5 * (all_x0 + all_x1)

    # Dynamic proximity rails leaving generous room for inline part-name pills on Web 4:3 while never touching meshes!
    min_rail_margin = w * (0.145 if w > h else 0.052)
    max_rail_margin = w * (0.855 if w > h else 0.948)
    left_rail_x = int(np.clip(all_x0 - badge_radius * 2.8, min_rail_margin, w * 0.28))
    right_rail_x = int(np.clip(all_x1 + badge_radius * 2.8, w * 0.72, max_rail_margin))
    # Guarantee rails stay strictly outside the outer mesh silhouette if mesh is extra wide
    if left_rail_x + badge_radius + 14 > all_x0:
        left_rail_x = max(int(w * 0.048), int(all_x0 - badge_radius - 20))
    if right_rail_x - badge_radius - 14 < all_x1:
        right_rail_x = min(int(w * 0.952), int(all_x1 + badge_radius + 20))

    left_items = []
    right_items = []
    center_items = []
    for t in transforms:
        sb = screen_boxes[str(t.part_id)]
        item = {
            "part_id": t.part_id,
            "name": t.display_name,
            "cx": sb["cx"],
            "cy": sb["cy"],
            "box": (sb["x0"], sb["y0"], sb["x1"], sb["y1"]),
            "color": t.color_rgb,
        }
        if anchor_t is not None and len(transforms) >= 6 and abs(sb["cx"] - cx_mid) <= 28.0:
            # Center-column parts (e.g. crown, frame, shackle, finial) are balanced cleanly across both rails!
            center_items.append(item)
        elif sb["cx"] < cx_mid:
            left_items.append(item)
        else:
            right_items.append(item)

    # Distribute center-column parts top-to-bottom to balance left & right rail density without crossings
    center_items.sort(key=lambda d: d["cy"])
    for item in center_items:
        (right_items if len(right_items) <= len(left_items) else left_items).append(item)

    # Balance rails slightly if one side has >70% of parts on a large kit
    if len(transforms) >= 6:
        if len(left_items) < len(transforms) // 3:
            right_items.sort(key=lambda d: d["cx"])
            need = (len(transforms) // 2) - len(left_items)
            left_items.extend(right_items[:need])
            right_items = right_items[need:]
        elif len(right_items) < len(transforms) // 3:
            left_items.sort(key=lambda d: d["cx"], reverse=True)
            need = (len(transforms) // 2) - len(right_items)
            right_items.extend(left_items[:need])
            left_items = left_items[need:]
    elif len(left_items) == 0 and len(right_items) > 1:
        right_items.sort(key=lambda d: d["cx"])
        move_n = len(right_items) // 2
        left_items = right_items[:move_n]
        right_items = right_items[move_n:]
    elif len(right_items) == 0 and len(left_items) > 1:
        left_items.sort(key=lambda d: d["cx"], reverse=True)
        move_n = len(left_items) // 2
        right_items = left_items[:move_n]
        left_items = left_items[move_n:]

    y_min = header_bottom_y + badge_radius + 18
    y_max = legend_top_y - badge_radius - 18
    min_gap = int(badge_radius * 2.55)

    def _layout_rail(items: List[Dict[str, Any]], rail_x: int, side: str) -> List[Dict[str, Any]]:
        if not items:
            return []
        # Precompute rail-facing anchor (ax, ay) first, then sort strictly by ay so lines NEVER cross!
        for d in items:
            x0, y0, x1, y1 = d["box"]
            d["ax"] = float(x0 + 0.20 * (x1 - x0) if side == "left" else x1 - 0.20 * (x1 - x0))
            d["ay"] = float(d["cy"])
        items.sort(key=lambda d: (d["ay"], d["ax"] if side == "left" else -d["ax"]))
        n = len(items)
        avail = max(1, y_max - y_min)
        eff_gap = min(min_gap, avail // max(1, n))
        ys = [float(np.clip(d["ay"], y_min, y_max)) for d in items]
        for _ in range(28):
            for k in range(1, n):
                if ys[k] - ys[k - 1] < eff_gap:
                    mid = 0.5 * (ys[k] + ys[k - 1])
                    ys[k - 1] = mid - 0.5 * eff_gap
                    ys[k] = mid + 0.5 * eff_gap
            if ys[0] < y_min:
                shift = y_min - ys[0]
                ys = [y + shift for y in ys]
            if ys[-1] > y_max:
                shift = ys[-1] - y_max
                ys = [y - shift for y in ys]
            ys = [float(np.clip(y, y_min, y_max)) for y in ys]

        placed = []
        for d, by in zip(items, ys):
            placed.append({
                "part_id": d["part_id"],
                "name": d["name"],
                "side": side,
                "bx": rail_x,
                "by": int(round(by)),
                "ax": d["ax"],
                "ay": d["ay"],
                "part_box": d["box"],
            })
        return placed

    placed_all = _layout_rail(left_items, left_rail_x, "left") + _layout_rail(right_items, right_rail_x, "right")

    # Verify badge-to-badge overlap & badge-to-mesh overlap
    badge_overlaps = 0
    mesh_overlaps = 0
    for i in range(len(placed_all)):
        bi = placed_all[i]
        for j in range(i + 1, len(placed_all)):
            bj = placed_all[j]
            dist = math.hypot(bi["bx"] - bj["bx"], bi["by"] - bj["by"])
            if dist < badge_radius * 2.0:
                badge_overlaps += 1
        # Check against all part boxes
        for t in transforms:
            sb = screen_boxes[str(t.part_id)]
            if (bi["bx"] + badge_radius > sb["x0"]) and (bi["bx"] - badge_radius < sb["x1"]) and \
               (bi["by"] + badge_radius > sb["y0"]) and (bi["by"] - badge_radius < sb["y1"]):
                mesh_overlaps += 1
                break

    # Check leader-line crossings within each side
    def _segments_intersect(p1, p2, p3, p4) -> bool:
        def ccw(a, b, c):
            return (c[1] - a[1]) * (b[0] - a[0]) > (b[1] - a[1]) * (c[0] - a[0])
        return ccw(p1, p3, p4) != ccw(p2, p3, p4) and ccw(p1, p2, p3) != ccw(p1, p2, p4)

    crossings = 0
    for i in range(len(placed_all)):
        for j in range(i + 1, len(placed_all)):
            a, b = placed_all[i], placed_all[j]
            if _segments_intersect((a["bx"], a["by"]), (a["ax"], a["ay"]), (b["bx"], b["by"]), (b["ax"], b["ay"])):
                crossings += 1

    return placed_all, {
        "badge_overlaps": badge_overlaps,
        "badge_mesh_overlaps": mesh_overlaps,
        "leader_crossings": crossings,
    }


def compose_annotated_diagram(
    render_rgba_path: Path,
    out_path: Path,
    cfg: ExplodedDiagramConfig,
    transforms: List[ExplodedPartTransform],
    screen_boxes: Dict[str, Dict[str, float]],
    layout_metrics: Dict[str, Any],
    mode: str = "web_4x3",
    is_cutaway: bool = False,
) -> Dict[str, Any]:
    """Compose studio backdrop + transparent 3D render + callouts + BOM legend + `3D CAD PREVIEW` badge."""
    theme = CATEGORY_THEMES[cfg.category]
    fg = Image.open(render_rgba_path).convert("RGBA")
    w, h = fg.size
    portrait = h > w

    bg = _make_studio_backdrop(w, h, theme.bg_tint_rgb, theme.pill_bg).convert("RGBA")
    comp = Image.alpha_composite(bg, fg)
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    # 1. Header Bar
    pad_x = int(w * 0.036)
    top_y = int(h * 0.028)
    f_badge = load_din(28 if not portrait else 24, 700, 86)
    f_cad = load_din(24 if not portrait else 22, 700, 88)
    f_title = load_din(66 if not portrait else 54, 700, 84)
    f_sub = load_din(30 if not portrait else 25, 600, 86)

    # Top-left category pill
    b_txt = "INTERNAL X-RAY CUTAWAY" if is_cutaway else cfg.badge_text
    bb = f_badge.getbbox(b_txt)
    bw, bh = bb[2] - bb[0] + 34, bb[3] - bb[1] + 16
    draw.rounded_rectangle([pad_x, top_y, pad_x + bw, top_y + bh], radius=bh // 2, fill=(*theme.pill_bg, 255))
    draw.text((pad_x + 17 - bb[0], top_y + 8 - bb[1]), b_txt, font=f_badge, fill=(*theme.pill_fg, 255))

    # Top-right MANDATORY "3D CAD PREVIEW" badge (required by cd3d audit!)
    cad_txt = "3D CAD PREVIEW"
    cb = f_cad.getbbox(cad_txt)
    cw, ch = cb[2] - cb[0] + 34, cb[3] - cb[1] + 16
    cx0 = w - pad_x - cw
    draw.rounded_rectangle(
        [cx0, top_y, cx0 + cw, top_y + ch],
        radius=ch // 2,
        fill=(14, 20, 30, 235),
        outline=(*theme.pill_bg, 255),
        width=3,
    )
    draw.text((cx0 + 17 - cb[0], top_y + 8 - cb[1]), cad_txt, font=f_cad, fill=(*theme.subtitle_rgb, 255))

    # Title + Subtitle
    title_y = top_y + bh + 12
    t_str = cfg.title.upper()
    while (f_title.getbbox(t_str)[2] - f_title.getbbox(t_str)[0]) > (w - 2 * pad_x) and f_title.size > 32:
        f_title = load_din(f_title.size - 3, 700, 84)
    tb = f_title.getbbox(t_str)
    draw.text((pad_x - tb[0], title_y - tb[1]), t_str, font=f_title, fill=(248, 251, 255, 255))
    sub_y = title_y + (tb[3] - tb[1]) + 8
    sub_str = f"{cfg.subtitle}  •  {layout_metrics['num_parts']} PARTS  •  {layout_metrics['num_plates']} PLATE(S)  •  ~{layout_metrics['total_est_grams']:.0f}g PLA"
    sb_box = f_sub.getbbox(sub_str)
    draw.text((pad_x - sb_box[0], sub_y - sb_box[1]), sub_str, font=f_sub, fill=(*theme.subtitle_rgb, 240))
    header_bottom_y = sub_y + (sb_box[3] - sb_box[1]) + 14

    # 2. Bottom Part-Count / BOM Legend Strip
    n_parts = len(transforms)
    cols = 4 if (not portrait and n_parts >= 7) else (2 if portrait else max(2, min(4, n_parts)))
    rows = (n_parts + cols - 1) // cols
    row_h = 34 if not portrait else 32
    leg_pad = 16
    leg_h = 40 + rows * row_h + leg_pad
    leg_y0 = h - leg_h - int(h * 0.020)

    draw.rounded_rectangle(
        [pad_x, leg_y0, w - pad_x, leg_y0 + leg_h],
        radius=16,
        fill=(10, 14, 22, 232),
        outline=(*theme.pill_bg, 160),
        width=2,
    )
    f_lhdr = load_din(21 if not portrait else 19, 700, 88)
    f_litem = load_din(22 if not portrait else 19, 600, 88)
    f_lnum = load_din(18 if not portrait else 16, 700, 88)
    draw.text(
        (pad_x + 18, leg_y0 + 10),
        f"ASSEMBLY BILL OF MATERIALS ({n_parts} PRINTED PARTS — ZERO GLUE REQUIRED WHERE KEYED)",
        font=f_lhdr,
        fill=(*theme.pill_bg, 255),
    )

    col_w = (w - 2 * pad_x - 36) // cols
    for idx, t in enumerate(transforms):
        r, c = divmod(idx, cols)
        ix = pad_x + 18 + c * col_w
        iy = leg_y0 + 40 + r * row_h
        # Small numbered pill
        draw.ellipse([ix, iy + 2, ix + 24, iy + 26], fill=(*theme.pill_bg, 255))
        nb = f_lnum.getbbox(str(t.part_id))
        draw.text(
            (ix + 12 - (nb[2] - nb[0]) // 2 - nb[0], iy + 14 - (nb[3] - nb[1]) // 2 - nb[1]),
            str(t.part_id),
            font=f_lnum,
            fill=(*theme.pill_fg, 255),
        )
        # Clean truncated display name + plate/grams tag
        lbl = f"{t.display_name} ({t.est_grams:.0f}g)"
        max_tw = col_w - 38
        while (f_litem.getbbox(lbl)[2] - f_litem.getbbox(lbl)[0]) > max_tw and len(lbl) > 10:
            lbl = lbl[:-4] + "..."
        draw.text((ix + 32, iy + 3), lbl, font=f_litem, fill=(236, 242, 250, 255))

    # 3. Callout Badges & Non-Crossing Elbow Leader Lines + Inline Part Name Tags (Web 4:3)
    callout_metrics = {"badge_overlaps": 0, "badge_mesh_overlaps": 0, "leader_crossings": 0}
    if not is_cutaway and screen_boxes:
        badge_r = 25 if not portrait else 20
        placed, callout_metrics = _place_callout_badges_no_overlap(
            screen_boxes, transforms, w, h, header_bottom_y, leg_y0, badge_r
        )
        f_num = load_din(27 if not portrait else 22, 700, 88)
        f_tag = load_din(22, 700, 86)
        all_mesh_x0 = min(sb["x0"] for sb in screen_boxes.values())
        all_mesh_x1 = max(sb["x1"] for sb in screen_boxes.values())

        for item in placed:
            bx, by = item["bx"], item["by"]
            ax, ay = item["ax"], item["ay"]
            elbow_x = bx + (badge_r + 30 if item["side"] == "left" else -(badge_r + 30))
            # Soft glowing leader line + elbow
            draw.line([(bx, by), (elbow_x, by), (ax, ay)], fill=(*theme.pill_bg, 228), width=3)
            # Target anchor ring on part
            draw.ellipse([ax - 7, ay - 7, ax + 7, ay + 7], fill=(255, 255, 255, 255), outline=(*theme.pill_bg, 255), width=3)

            # Inline engineering part-name pill beside badge on Web 4:3 when clean side margin fits!
            if not portrait:
                tag_txt = item["name"].upper()
                avail_w = (bx - badge_r - pad_x - 10) if item["side"] == "left" else (w - pad_x - (bx + badge_r) - 10)
                f_use = f_tag if avail_w >= 230 else load_din(18, 700, 84)
                if avail_w >= 135:
                    while (f_use.getbbox(tag_txt)[2] - f_use.getbbox(tag_txt)[0]) > (avail_w - 22) and len(tag_txt) > 8:
                        tag_txt = tag_txt[:-4] + "..."
                    tb = f_use.getbbox(tag_txt)
                    tw_tag = (tb[2] - tb[0]) + 24
                    th_tag = badge_r * 2 - 4
                    if item["side"] == "left":
                        tx0 = bx - badge_r - tw_tag + 10
                        tx1 = bx + 4
                        text_x = tx0 + 11 - tb[0]
                    else:
                        tx0 = bx - 4
                        tx1 = bx + badge_r + tw_tag - 10
                        text_x = bx + badge_r + 9 - tb[0]
                    if (item["side"] == "left" and tx0 >= pad_x - 8) or (item["side"] == "right" and tx1 <= w - pad_x + 8):
                        draw.rounded_rectangle(
                            [tx0, by - th_tag // 2, tx1, by + th_tag // 2],
                            radius=th_tag // 2,
                            fill=(12, 18, 28, 232),
                            outline=(*theme.pill_bg, 165),
                            width=2,
                        )
                        draw.text(
                            (text_x, by - (tb[3] - tb[1]) // 2 - tb[1]),
                            tag_txt,
                            font=f_use,
                            fill=(238, 246, 255, 255),
                        )

            # Numbered circular callout badge
            draw.ellipse(
                [bx - badge_r, by - badge_r, bx + badge_r, by + badge_r],
                fill=(*theme.pill_bg, 255),
                outline=(12, 18, 28, 255),
                width=3,
            )
            num_s = str(item["part_id"])
            nb = f_num.getbbox(num_s)
            draw.text(
                (bx - (nb[2] - nb[0]) // 2 - nb[0], by - (nb[3] - nb[1]) // 2 - nb[1]),
                num_s,
                font=f_num,
                fill=(*theme.pill_fg, 255),
            )

    final_img = Image.alpha_composite(comp, ov).convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() in (".jpg", ".jpeg"):
        final_img.save(out_path, "JPEG", quality=93, optimize=True)
    else:
        final_img.save(out_path)
    return callout_metrics


# ---------------------------------------------------------------------------
# Fast-Hook Reel Frame Overlay + FFmpeg MP4 Encoder + FFprobe Verifier
# ---------------------------------------------------------------------------

def _stamp_reel_overlays_and_encode(
    frames_dir: Path,
    out_mp4: Path,
    cfg: ExplodedDiagramConfig,
    layout_metrics: Dict[str, Any],
) -> Dict[str, Any]:
    """Burn crisp fast-hook typography, exploded status ticker, and @CosplayDad3D CTA end-card, then encode H.264 MP4."""
    theme = CATEGORY_THEMES[cfg.category]
    frame_files = sorted(frames_dir.glob("frame_*.jpg"))
    if not frame_files:
        raise RuntimeError(f"No rendered reel frames found in {frames_dir}")

    fps = cfg.reel_fps
    n_frames = len(frame_files)
    total_s = n_frames / float(fps)

    # Pre-render static alpha overlay layers once (blazing fast per-frame compositing!)
    w, h = 1080, 1920

    def _make_top_hook(pill_text: str, main_title: str, sub_line: str) -> Image.Image:
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        # Subtle top dark scrim
        for y in range(440):
            alpha = int(195 * ((1.0 - y / 440.0) ** 1.4))
            d.line([(0, y), (w, y)], fill=(8, 12, 18, alpha))
        f_p = load_din(36, 700, 86)
        pb = f_p.getbbox(pill_text)
        pw, ph = pb[2] - pb[0] + 54, pb[3] - pb[1] + 24
        px0 = (w - pw) // 2
        py0 = 96
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(*theme.pill_bg, 255))
        d.text((px0 + 27 - pb[0], py0 + 12 - pb[1]), pill_text, font=f_p, fill=(*theme.pill_fg, 255))

        f_t = load_din(82, 700, 84)
        t_up = main_title.upper()
        while (f_t.getbbox(t_up)[2] - f_t.getbbox(t_up)[0]) > w * 0.88 and f_t.size > 40:
            f_t = load_din(f_t.size - 4, 700, 84)
        tb = f_t.getbbox(t_up)
        tx = (w - (tb[2] - tb[0])) // 2 - tb[0]
        ty = py0 + ph + 24 - tb[1]
        d.text((tx + 4, ty + 4), t_up, font=f_t, fill=(0, 0, 0, 200))
        d.text((tx, ty), t_up, font=f_t, fill=(250, 252, 255, 255))

        f_s = load_din(36, 700, 86)
        sb = f_s.getbbox(sub_line)
        sx = (w - (sb[2] - sb[0])) // 2 - sb[0]
        sy = py0 + ph + 24 + (tb[3] - tb[1]) + 16 - sb[1]
        d.text((sx, sy), sub_line, font=f_s, fill=(*theme.subtitle_rgb, 255))
        return layer

    def _make_bottom_badge(left_txt: str, right_txt: str = "3D CAD PREVIEW") -> Image.Image:
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        f_b = load_din(28, 700, 86)
        # Bottom left status
        lb = f_b.getbbox(left_txt)
        lw, lh = lb[2] - lb[0] + 36, lb[3] - lb[1] + 18
        y0 = h - 185
        d.rounded_rectangle([48, y0, 48 + lw, y0 + lh], radius=lh // 2, fill=(12, 18, 28, 225), outline=(*theme.pill_bg, 230), width=3)
        d.text((66 - lb[0], y0 + 9 - lb[1]), left_txt, font=f_b, fill=(246, 250, 255, 255))
        # Bottom right 3D CAD PREVIEW pill
        rb = f_b.getbbox(right_txt)
        rw_b, rh_b = rb[2] - rb[0] + 36, rb[3] - rb[1] + 18
        rx0 = w - 48 - rw_b
        d.rounded_rectangle([rx0, y0, rx0 + rw_b, y0 + rh_b], radius=rh_b // 2, fill=(12, 18, 28, 225), outline=(*theme.subtitle_rgb, 220), width=2)
        d.text((rx0 + 18 - rb[0], y0 + 9 - rb[1]), right_txt, font=f_b, fill=(*theme.subtitle_rgb, 255))
        return layer

    def _make_endcard() -> Image.Image:
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        # Bottom rich CTA card keeping assembled prop gleaming above!
        for y in range(h - 620, h):
            alpha = int(235 * (((y - (h - 620)) / 620.0) ** 1.15))
            d.line([(0, y), (w, y)], fill=(8, 12, 20, alpha))
        f_h = load_din(68, 700, 84)
        f_c = load_din(44, 700, 86)
        f_s = load_din(32, 600, 88)
        t1 = "@COSPLAYDAD3D"
        b1 = f_h.getbbox(t1)
        d.text(((w - (b1[2] - b1[0])) // 2 - b1[0], h - 390 - b1[1]), t1, font=f_h, fill=(252, 254, 255, 255))
        t2 = "FREE STL + .3MF ON MAKERWORLD"
        b2 = f_c.getbbox(t2)
        pw, ph = b2[2] - b2[0] + 56, b2[3] - b2[1] + 24
        px0 = (w - pw) // 2
        py0 = h - 295
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(*theme.pill_bg, 255))
        d.text((px0 + 28 - b2[0], py0 + 12 - b2[1]), t2, font=f_c, fill=(*theme.pill_fg, 255))
        t3 = f"{layout_metrics['num_parts']} PARTS • {layout_metrics['num_plates']} PLATE(S) • 3D CAD PREVIEW"
        b3 = f_s.getbbox(t3)
        d.text(((w - (b3[2] - b3[0])) // 2 - b3[0], py0 + ph + 24 - b3[1]), t3, font=f_s, fill=(*theme.subtitle_rgb, 240))
        return layer

    ov_hook = _make_top_hook("FREE ON MAKERWORLD", cfg.title, f"{layout_metrics['num_parts']}-PART 3D PRINTABLE KIT")
    ov_expl = _make_top_hook("AUTO-EXPLODED CAD VIEW", cfg.title, f"{layout_metrics['num_parts']} PARTS • {layout_metrics['num_plates']} PLATE(S) • ~{layout_metrics['total_est_grams']:.0f}g PLA")
    ov_bot_hook = _make_bottom_badge("ASSEMBLED HERO")
    ov_bot_expl = _make_bottom_badge("EXPLODED ASSEMBLY")
    ov_end = _make_endcard()

    # Parallel Lanczos 1080x1920 upscale + overlay stamping piped straight into ffmpeg (zero disk spam, broadcast yuv420p!)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = shutil.which("ffmpeg")
    if not ffmpeg_exe:
        raise FileNotFoundError("ffmpeg not found on PATH")

    t_hook_end = 1.35
    t_snap_start = max(4.6, total_s - 1.85)
    t_end_start = max(5.3, total_s - 1.15)

    def _compose_frame(idx_fp: Tuple[int, Path]) -> bytes:
        idx, fp = idx_fp
        sec = idx / float(fps)
        im = Image.open(fp).convert("RGB")
        if im.size != (w, h):
            im = im.resize((w, h), Image.Resampling.LANCZOS)
        im = im.convert("RGBA")
        if sec < t_hook_end:
            # Subtle 0.25s crisp alpha fade-in on opening hook banner
            if sec < 0.25:
                sc = max(0.25, sec / 0.25)
                h_arr = np.asarray(ov_hook, dtype=np.float32).copy()
                h_arr[..., 3] *= sc
                im = Image.alpha_composite(im, Image.fromarray(h_arr.astype(np.uint8)))
            else:
                im = Image.alpha_composite(im, ov_hook)
            im = Image.alpha_composite(im, ov_bot_hook)
        elif sec < t_snap_start:
            im = Image.alpha_composite(im, ov_expl)
            im = Image.alpha_composite(im, ov_bot_expl)
        elif sec < t_end_start:
            im = Image.alpha_composite(im, ov_hook)
            im = Image.alpha_composite(im, ov_bot_hook)
        else:
            alpha_scale = min(1.0, (sec - t_end_start) / 0.30)
            im = Image.alpha_composite(im, ov_hook)
            if alpha_scale >= 0.99:
                im = Image.alpha_composite(im, ov_end)
            else:
                e_arr = np.asarray(ov_end, dtype=np.float32).copy()
                e_arr[..., 3] *= alpha_scale
                im = Image.alpha_composite(im, Image.fromarray(e_arr.astype(np.uint8)))

        # Sleek animated timeline progress accent bar along bottom edge (motion-graphics polish!)
        out_rgb = im.convert("RGB")
        bar_w = max(8, int(round(w * ((idx + 1) / float(max(1, n_frames))))))
        pd = ImageDraw.Draw(out_rgb)
        pd.rectangle([0, h - 10, w, h], fill=(16, 22, 32))
        pd.rectangle([0, h - 10, bar_w, h], fill=theme.pill_bg)
        return out_rgb.tobytes()

    from concurrent.futures import ThreadPoolExecutor

    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{w}x{h}",
        "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264",
        "-profile:v", "high",
        "-level", "4.1",
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709",
        "-color_primaries", "bt709",
        "-color_trc", "bt709",
        "-color_range", "tv",
        "-crf", "19",
        "-preset", "fast",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        with ThreadPoolExecutor(max_workers=6) as ex:
            for raw_bytes in ex.map(_compose_frame, list(enumerate(frame_files))):
                proc.stdin.write(raw_bytes)
        proc.stdin.close()
        _out, err = proc.communicate(timeout=180)
    except Exception:
        proc.kill()
        raise
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg encode failed:\n{err.decode('utf-8', errors='ignore')[-1000:]}")
    return probe_mp4(out_mp4)


def probe_mp4(mp4_path: Path) -> Dict[str, Any]:
    """Validate an MP4 reel programmatically using `ffprobe`."""
    ffprobe_exe = shutil.which("ffprobe")
    if not ffprobe_exe:
        raise FileNotFoundError("ffprobe not found on PATH")
    cmd = [
        ffprobe_exe,
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height,r_frame_rate,nb_frames,pix_fmt,duration",
        "-show_entries", "format=duration,size,bit_rate",
        "-of", "json",
        str(mp4_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {mp4_path}: {res.stderr}")
    data = json.loads(res.stdout)
    stream = (data.get("streams") or [{}])[0]
    fmt = data.get("format") or {}
    rfr = str(stream.get("r_frame_rate", "0/1"))
    num, den = (int(x) for x in rfr.split("/")) if "/" in rfr else (int(float(rfr)), 1)
    fps = round(num / max(1, den), 2)
    dur = float(stream.get("duration") or fmt.get("duration") or 0.0)
    return {
        "path": str(mp4_path),
        "valid": stream.get("codec_name") == "h264" and int(stream.get("width", 0)) == 1080 and int(stream.get("height", 0)) == 1920 and 5.5 <= dur <= 9.0,
        "codec": stream.get("codec_name"),
        "pix_fmt": stream.get("pix_fmt"),
        "width": int(stream.get("width", 0)),
        "height": int(stream.get("height", 0)),
        "fps": fps,
        "nb_frames": int(stream.get("nb_frames") or round(dur * fps)),
        "duration_s": round(dur, 2),
        "size_kb": round(int(fmt.get("size") or 0) / 1024.0, 1),
    }


def extract_reel_keyframe_strip(mp4_path: Path, out_strip_jpg: Path, timestamps_s: Sequence[float] = (0.5, 2.0, 3.8, 5.9)) -> Path:
    """Extract 4 representative keyframes from the MP4 reel into a compact 4-up pacing audit strip."""
    ffmpeg_exe = shutil.which("ffmpeg")
    if not ffmpeg_exe:
        raise FileNotFoundError("ffmpeg not found on PATH")
    with tempfile.TemporaryDirectory(prefix="reel_kf_") as td:
        td_p = Path(td)
        imgs = []
        for idx, ts in enumerate(timestamps_s):
            kp = td_p / f"kf_{idx}.jpg"
            subprocess.run(
                [ffmpeg_exe, "-y", "-ss", f"{ts:.2f}", "-i", str(mp4_path), "-frames:v", "1", "-q:v", "3", str(kp)],
                capture_output=True, text=True, timeout=30, check=True,
            )
            im = Image.open(kp).convert("RGB").resize((270, 480), Image.Resampling.LANCZOS)
            imgs.append((f"t={ts:.1f}s", im))
        from cosplaydad.cad.sheets import compose_horizontal_panels
        return compose_horizontal_panels(
            [im for _, im in imgs],
            out_strip_jpg,
            labels=[lbl for lbl, _ in imgs],
            hdr_h=28,
            font_size=14,
        )


# ---------------------------------------------------------------------------
# End-to-End Orchestrator
# ---------------------------------------------------------------------------

def generate_exploded_suite(
    source: Path,
    out_dir: Path,
    cfg: ExplodedDiagramConfig,
) -> Dict[str, Any]:
    """
    Full pipeline: extract parts -> solve assembly & zero-overlap explosion ->
    render 4:3 Web diagram, 9:16 Reel poster, optional X-Ray cutaway, and 7.5s 1080x1920 MP4 Reel!
    """
    source = Path(source)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    theme = CATEGORY_THEMES[cfg.category]

    parts = extract_parts(source)
    transforms, layout_metrics = solve_assembly_and_explosion(parts, cfg)

    with tempfile.TemporaryDirectory(prefix="exploded_studio_") as tmp:
        tmp_p = Path(tmp)
        bl_parts = []
        for p, t in zip(parts, transforms):
            mesh_exp = p.mesh
            # Optional decimation safeguard for super-dense Tripo meshes
            if len(mesh_exp.faces) > cfg.max_tris_per_part:
                try:
                    mesh_exp = mesh_exp.simplify_quadric_decimation(face_count=cfg.max_tris_per_part)
                except Exception:
                    pass
            sp = tmp_p / f"part_{t.part_id:02d}.stl"
            mesh_exp.export(str(sp))
            bl_parts.append({
                "part_id": t.part_id,
                "raw_name": t.raw_name,
                "stl_path": str(sp),
                "material_role": t.material_role,
                "color_rgb": t.color_rgb,
                "assembled_rot_deg": t.assembled_rot_deg,
                "assembled_pos_mm": t.assembled_pos_mm,
                "explosion_vec_mm": t.explosion_vec_mm,
                "guide_anchor_local_mm": t.guide_anchor_local_mm,
            })

        web_raw = tmp_p / "exploded_web_raw.png"
        reel_raw = tmp_p / "exploded_reel_raw.png"
        cut_raw = tmp_p / "cutaway_web_raw.png"
        screen_meta_p = tmp_p / "screen_meta.json"
        frames_dir = tmp_p / "reel_frames"

        # Adaptive horizontal framing: reserve clean left/right pill margins for wide horizontal assemblies!
        expl_pts = [np.array(t.assembled_pos_mm) + np.array(t.explosion_vec_mm) for t in transforms]
        expl_span = np.max(expl_pts, axis=0) - np.min(expl_pts, axis=0) if len(expl_pts) > 1 else np.array([100.0, 100.0, 100.0])
        is_horiz_wide = float(expl_span[0]) > float(expl_span[2]) * 1.25
        web_pad_x = 1.40 if is_horiz_wide else 1.24

        manifest: Dict[str, Any] = {
            "parts": bl_parts,
            "bg_rgb": [c / 255.0 for c in theme.bg_tint_rgb],
            "accent_rgb": [c / 255.0 for c in theme.pill_bg],
            "still_samples": cfg.still_samples,
            "screen_meta_path": str(screen_meta_p),
            "still_jobs": [
                {
                    "key": "web_4x3",
                    "out_path": str(web_raw),
                    "width": 2400,
                    "height": 1800,
                    "azim_deg": cfg.azim_deg,
                    "elev_deg": cfg.elev_deg,
                    "pad_x": web_pad_x,
                    "pad_y": 1.28,
                    "shift_y": -0.02,
                },
                {
                    "key": "reel_9x16",
                    "out_path": str(reel_raw),
                    "width": 1080,
                    "height": 1920,
                    "azim_deg": cfg.azim_deg,
                    "elev_deg": cfg.elev_deg,
                    "pad_x": 1.24,
                    "pad_y": 1.44,
                    "shift_y": -0.01,
                },
            ],
        }
        if cfg.render_cutaway:
            manifest["cutaway_job"] = {
                "out_path": str(cut_raw),
                "width": 2400,
                "height": 1800,
                "azim_deg": cfg.azim_deg + 8.0,
                "elev_deg": cfg.elev_deg - 4.0,
            }
        if cfg.render_reel:
            manifest["reel_job"] = {
                "frames_dir": str(frames_dir),
                "width": 720,
                "height": 1280,
                "fps": cfg.reel_fps,
                "n_frames": int(round(cfg.reel_duration_s * cfg.reel_fps)),
                "engine": cfg.reel_engine,
                "samples": 8,
                "base_azim": cfg.azim_deg,
            }

        man_p = tmp_p / "manifest.json"
        man_p.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        bl_py = tmp_p / "render_exploded.py"
        bl_py.write_text(_BLENDER_EXPLODED_SCRIPT, encoding="utf-8")

        blender_exe = find_blender_exe()
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [
                    blender_exe,
                    "--background",
                    "--factory-startup",
                    "--python-exit-code", "1",
                    "--python", str(bl_py),
                    "--", str(man_p),
                ],
                capture_output=True, text=True, timeout=600,
            )
        if res.returncode != 0:
            raise RuntimeError(f"Blender exploded studio failed (rc={res.returncode}):\n{res.stderr[-1800:]}")

        screen_meta = json.loads(screen_meta_p.read_text(encoding="utf-8"))

        # Compose annotated 4:3 Web Diagram & 9:16 Reel Poster
        web_out = out_dir / "01_Exploded_Diagram_Web_4x3_2400x1800.png"
        reel_poster_out = out_dir / "02_Exploded_Diagram_Reel_9x16_1080x1920.png"
        web_callouts = compose_annotated_diagram(
            web_raw, web_out, cfg, transforms, screen_meta["web_4x3"], layout_metrics, mode="web_4x3"
        )
        reel_callouts = compose_annotated_diagram(
            reel_raw, reel_poster_out, cfg, transforms, screen_meta["reel_9x16"], layout_metrics, mode="reel_9x16"
        )

        cutaway_out = None
        if cfg.render_cutaway and cut_raw.is_file():
            cutaway_out = out_dir / "03_Cutaway_XRay_Web_4x3_2400x1800.png"
            compose_annotated_diagram(
                cut_raw, cutaway_out, cfg, transforms, {}, layout_metrics, mode="web_4x3", is_cutaway=True
            )

        reel_probe = None
        reel_mp4_out = None
        reel_kf_strip = None
        if cfg.render_reel:
            reel_mp4_out = out_dir / "04_Exploded_FastHook_Reel_1080x1920_30fps.mp4"
            reel_probe = _stamp_reel_overlays_and_encode(frames_dir, reel_mp4_out, cfg, layout_metrics)
            reel_kf_strip = out_dir / "05_Reel_Keyframes_Audit_Strip.jpg"
            extract_reel_keyframe_strip(reel_mp4_out, reel_kf_strip)

    report = {
        "source": str(source),
        "title": cfg.title,
        "layout_metrics": layout_metrics,
        "web_callout_metrics": web_callouts,
        "reel_callout_metrics": reel_callouts,
        "transforms": [asdict(t) for t in transforms],
        "outputs": {
            "web_diagram_4x3": str(web_out),
            "reel_poster_9x16": str(reel_poster_out),
            "cutaway_4x3": str(cutaway_out) if cutaway_out else None,
            "reel_mp4": str(reel_mp4_out) if reel_mp4_out else None,
            "reel_keyframes": str(reel_kf_strip) if reel_kf_strip else None,
        },
        "reel_probe": reel_probe,
    }
    (out_dir / "exploded_studio_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def _cli(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="@CosplayDad3D Auto-Exploded Diagram & 8s Reel Studio")
    ap.add_argument("source", type=Path, help="Input .3mf file or folder of STLs")
    ap.add_argument("-o", "--out-dir", type=Path, required=True, help="Output directory")
    ap.add_argument("--title", required=True, help="Prop display title")
    ap.add_argument("--subtitle", default="MULTI-PART KEYED ASSEMBLY")
    ap.add_argument("--category", default="cosplay_props", choices=list(CATEGORY_THEMES.keys()))
    ap.add_argument("--no-reel", action="store_true", help="Skip 8s MP4 reel rendering")
    ap.add_argument("--no-cutaway", action="store_true", help="Skip X-Ray cutaway render")
    args = ap.parse_args(argv)

    cfg = ExplodedDiagramConfig(
        title=args.title,
        subtitle=args.subtitle,
        category=args.category,  # type: ignore[arg-type]
        render_reel=not args.no_reel,
        render_cutaway=not args.no_cutaway,
    )
    rep = generate_exploded_suite(args.source, args.out_dir, cfg)
    print(json.dumps(rep["layout_metrics"], indent=2))
    if rep["reel_probe"]:
        print("REEL PROBE:", json.dumps(rep["reel_probe"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
