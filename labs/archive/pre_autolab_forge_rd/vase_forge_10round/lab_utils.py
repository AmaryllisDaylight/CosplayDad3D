#!/usr/bin/env python3
"""
Shared QA, Compositing & Storage Utilities for the 10-Round Sculptural Vase Forge Lab
=====================================================================================
Heavy binaries (concepts, STLs, Cycles PNGs) live strictly on Google Drive (`!cosplaydad3d`)
discovered via `cosplaydad.config.find_drive_root()`.
"""

from __future__ import annotations

import json
import math
import shutil
import struct
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
import trimesh

from cosplaydad.config import find_drive_root
from cosplaydad.cad.mesh_qa import audit_stl_watertight


def get_lab_drive_dir() -> Path:
    root = find_drive_root() / "06_Parametric_Suites" / "06_Sculptural_Vase_Forge_Lab"
    for sub in ("Concepts_10", "STLs", "Pictures", "Flipbook"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def _load_font(size: int = 20) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_concept_jury_sheet(concept_paths: Sequence[Tuple[str, str, Path]], out_path: Path) -> Path:
    """Create a crisp 5x2 labeled contact sheet (`C01..C10`) for AI Jury evaluation."""
    cols, rows = 5, 2
    tw, th = 420, 560
    hdr_h = 56
    title_bar = 36
    canvas = Image.new("RGB", (cols * tw, hdr_h + rows * th), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    f_hdr = _load_font(24)
    f_lbl = _load_font(16)

    draw.rectangle([0, 0, cols * tw, hdr_h], fill=(22, 26, 36))
    draw.text(
        (20, 15),
        "COSPLAYDAD3D — 10 SCULPTURAL SINGLE-PRINT ART VASE CONCEPTS (AI JURY BOARD)",
        fill=(242, 245, 252),
        font=f_hdr,
    )

    for idx, (cid, title, path) in enumerate(concept_paths[:10]):
        c = idx % cols
        r = idx // cols
        x0 = c * tw
        y0 = hdr_h + r * th
        if path.is_file():
            with Image.open(path) as im:
                rgb = im.convert("RGB")
                rgb.thumbnail((tw - 14, th - title_bar - 14), Image.Resampling.LANCZOS)
                ox = x0 + (tw - rgb.width) // 2
                oy = y0 + title_bar + (th - title_bar - rgb.height) // 2
                canvas.paste(rgb, (ox, oy))
        draw.rectangle([x0, y0, x0 + tw, y0 + title_bar], fill=(26, 31, 42))
        draw.text((x0 + 10, y0 + 9), f"{cid}: {title[:28]}", fill=(246, 215, 145), font=f_lbl)
        draw.rectangle([x0, y0, x0 + tw - 1, y0 + th - 1], outline=(58, 66, 84), width=2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="JPEG", quality=92, optimize=True)
    return out_path


def audit_vase_stl(stl_path: Path) -> Dict[str, Any]:
    """
    Comprehensive watertightness, single-island, bed-adhesion, mass, and overhang audit
    for single-print support-free sculptural vases.
    """
    topo = audit_stl_watertight(stl_path)
    mesh = trimesh.load_mesh(str(stl_path), force="mesh", process=False)

    # Connected component islands via trimesh vertex-welded split
    try:
        mesh_w = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
        comps = mesh_w.split(only_watertight=False)
        n_islands = len(comps)
    except Exception:
        n_islands = -1

    bounds = mesh.bounds
    dims = bounds[1] - bounds[0]
    min_z = float(bounds[0][2])
    max_z = float(bounds[1][2])

    # Volume & PLA mass
    vol_mm3 = float(abs(mesh.volume))
    vol_cm3 = vol_mm3 / 1000.0
    pla_grams = vol_cm3 * 1.24

    # Face-normal overhang analysis (angle from vertical: 0=vertical, 45=45deg overhang, 90=flat ceiling)
    normals = mesh.face_normals
    areas = mesh.area_faces
    centroids = mesh.triangles_center
    total_area = float(areas.sum()) + 1e-9

    # Base bed-contact footprint (faces at bottom pointing down, z <= min_z + 0.35 mm)
    is_bed = (centroids[:, 2] <= min_z + 0.35) & (normals[:, 2] < -0.95)
    bed_area_mm2 = float(areas[is_bed].sum())

    # Printable overhang check: ignore bed contact faces (z <= min_z + 0.5 mm)
    non_bed_down = (centroids[:, 2] > min_z + 0.50) & (normals[:, 2] < -1e-4)
    if np.any(non_bed_down):
        nz_d = np.clip(-normals[non_bed_down, 2], 0.0, 1.0)
        ang_deg = np.degrees(np.arcsin(nz_d))
        a_d = areas[non_bed_down]
        over_45_area = float(a_d[ang_deg > 45.0].sum())
        over_50_area = float(a_d[ang_deg > 50.0].sum())
        over_55_area = float(a_d[ang_deg > 55.0].sum())
        pct_over_45 = 100.0 * over_45_area / total_area
        pct_over_50 = 100.0 * over_50_area / total_area
        pct_over_55 = 100.0 * over_55_area / total_area
        p99_oh_deg = float(np.percentile(ang_deg, 99.0))
        max_oh_deg = float(ang_deg.max())
    else:
        pct_over_45 = pct_over_50 = pct_over_55 = 0.0
        p99_oh_deg = max_oh_deg = 0.0

    support_free_pass = (pct_over_50 < 0.8) and (pct_over_55 < 0.25)
    easy_print_pass = (
        topo["is_closed_manifold"]
        and n_islands == 1
        and abs(min_z) <= 0.15
        and bed_area_mm2 >= 1800.0
        and float(dims[2]) <= 245.0
        and support_free_pass
    )

    return {
        "stl": stl_path.name,
        "triangles": int(topo["triangles"]),
        "open_edges": int(topo["open_edges"]),
        "nonmanifold_edges": int(topo["nonmanifold_edges"]),
        "degenerate_tris": int(topo["degenerate_tris"]),
        "flipped_edges": int(topo["flipped_edges"]),
        "is_closed_manifold": bool(topo["is_closed_manifold"]),
        "islands": int(n_islands),
        "dims_mm": [round(float(dims[0]), 2), round(float(dims[1]), 2), round(float(dims[2]), 2)],
        "min_z_mm": round(min_z, 3),
        "max_z_mm": round(max_z, 2),
        "bed_area_mm2": round(bed_area_mm2, 1),
        "volume_cm3": round(vol_cm3, 1),
        "est_pla_g_solid": round(pla_grams, 1),
        "est_pla_g_print": round(pla_grams * 0.78, 1),  # ~3-wall gyroid/sparse typical print
        "pct_area_over_45deg": round(pct_over_45, 3),
        "pct_area_over_50deg": round(pct_over_50, 3),
        "pct_area_over_55deg": round(pct_over_55, 3),
        "p99_overhang_deg": round(p99_oh_deg, 1),
        "max_overhang_deg": round(max_oh_deg, 1),
        "support_free_pass": bool(support_free_pass),
        "easy_print_pass": bool(easy_print_pass),
    }


def compose_round_review_sheet(
    concept_img: Path,
    audit_3panel_img: Path,
    round_code: str,
    qa: Dict[str, Any],
    out_path: Path,
) -> Path:
    """
    Composes a single compact inspection sheet for the AI Grader:
    Left: Target 2D Concept Reference | Right: 3-Panel Studio Cycles Render + QA telemetry bar.
    """
    with Image.open(audit_3panel_img) as im_a:
        audit_rgb = im_a.convert("RGB")
    aw, ah = audit_rgb.size

    # Scale concept to match height of audit strip
    with Image.open(concept_img) as im_c:
        c_rgb = im_c.convert("RGB")
        cw = int(round(c_rgb.width * (ah / c_rgb.height)))
        c_rgb = c_rgb.resize((cw, ah), Image.Resampling.LANCZOS)

    bar_h = 46
    total_w = cw + aw + 6
    sheet = Image.new("RGB", (total_w, bar_h + ah), (14, 17, 23))
    draw = ImageDraw.Draw(sheet)
    f_hdr = _load_font(19)
    f_sub = _load_font(15)

    sheet.paste(c_rgb, (0, bar_h))
    sheet.paste(audit_rgb, (cw + 6, bar_h))
    draw.line([(cw + 3, bar_h), (cw + 3, bar_h + ah)], fill=(215, 175, 95), width=4)

    dims = qa["dims_mm"]
    hdr_txt = (
        f"{round_code} | {dims[0]}x{dims[1]}x{dims[2]}mm | {qa['triangles']:,} tris | "
        f"open={qa['open_edges']} nm={qa['nonmanifold_edges']} isl={qa['islands']} | "
        f"OH>45°={qa['pct_area_over_45deg']}% OH>50°={qa['pct_area_over_50deg']}% | "
        f"Bed={qa['bed_area_mm2']}mm² | ~{qa['est_pla_g_print']}g PLA"
    )
    draw.rectangle([0, 0, total_w, bar_h], fill=(20, 24, 34))
    draw.text((14, 13), hdr_txt, fill=(242, 245, 252), font=f_hdr)
    draw.rectangle([0, bar_h, cw, bar_h + 32], fill=(28, 32, 44))
    draw.text((12, bar_h + 7), "TARGET CONCEPT REFERENCE", fill=(246, 212, 135), font=f_sub)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="JPEG", quality=92, optimize=True)
    return out_path


def build_evolution_board(
    concept_img: Path,
    round_hero_imgs: Sequence[Tuple[str, float, Path]],
    out_path: Path,
    title: str = "10-CYCLE PROGRAMMATIC VASE EVOLUTION (CONCEPT -> R01..R10)",
) -> Path:
    """Build a crisp 6x2 visual evolution board (Target Concept + R01..R10 + Finale Badge)."""
    cols, rows = 6, 2
    tw, th = 400, 520
    hdr_h = 62
    lbl_h = 34
    sheet = Image.new("RGB", (cols * tw, hdr_h + rows * th), (15, 18, 24))
    draw = ImageDraw.Draw(sheet)
    f_hdr = _load_font(24)
    f_lbl = _load_font(17)

    draw.rectangle([0, 0, cols * tw, hdr_h], fill=(22, 26, 36))
    draw.text((20, 17), title, fill=(246, 218, 150), font=f_hdr)

    tiles: List[Tuple[str, Path]] = [("TARGET CONCEPT", concept_img)]
    for rc, score, p in round_hero_imgs:
        tiles.append((f"{rc} — AI {score:.1f}/10", p))

    for idx, (lbl, p) in enumerate(tiles[: cols * rows]):
        c = idx % cols
        r = idx // cols
        x0 = c * tw
        y0 = hdr_h + r * th
        if p.is_file():
            with Image.open(p) as im:
                rgb = im.convert("RGB")
                rgb.thumbnail((tw - 14, th - lbl_h - 14), Image.Resampling.LANCZOS)
                ox = x0 + (tw - rgb.width) // 2
                oy = y0 + lbl_h + (th - lbl_h - rgb.height) // 2
                sheet.paste(rgb, (ox, oy))
        bg_bar = (44, 34, 20) if idx in (0, len(tiles) - 1) else (24, 30, 42)
        draw.rectangle([x0, y0, x0 + tw, y0 + lbl_h], fill=bg_bar)
        draw.text((x0 + 12, y0 + 8), lbl, fill=(244, 246, 250), font=f_lbl)
        draw.rectangle([x0, y0, x0 + tw - 1, y0 + th - 1], outline=(58, 66, 84), width=2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="JPEG", quality=93, optimize=True)
    return out_path
