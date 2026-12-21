#!/usr/bin/env python3
"""
Shared QA, Export, Compositing & Drive Storage Utilities for the Cosplay Dagger Forge Lab
=========================================================================================
All heavy binaries (concept PNGs, STLs, Cycles studio renders, evolution boards) are stored
strictly on Google Drive (`!cosplaydad3d/06_Parametric_Suites/07_Cosplay_Dagger_Forge_Lab`),
discovered dynamically via `cosplaydad.config.find_drive_root()`.
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.config import find_drive_root


def get_lab_drive_dir() -> Path:
    root = find_drive_root() / "06_Parametric_Suites" / "07_Cosplay_Dagger_Forge_Lab"
    for sub in ("Concepts_10", "Dev_Rounds_R01_R07", "New_Daggers_10", "STLs", "Flipbook"):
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


def _write_binary_stl(verts: np.ndarray, tris: np.ndarray, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    v = np.asarray(verts, dtype=np.float32)
    f = np.asarray(tris, dtype=np.int64)
    p0 = v[f[:, 0]]
    p1 = v[f[:, 1]]
    p2 = v[f[:, 2]]
    nrm = np.cross(p1 - p0, p2 - p0)
    lens = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.divide(nrm, np.maximum(lens, 1e-12)).astype(np.float32)

    rec = np.zeros(len(f), dtype=np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("a", "<u2")]))
    rec["n"] = nrm
    rec["v"][:, 0, :] = p0
    rec["v"][:, 1, :] = p1
    rec["v"][:, 2, :] = p2
    with open(out_path, "wb") as fp:
        hdr = b"CosplayDad3D Programmatic Dagger Forge STL".ljust(80, b"\x00")[:80]
        fp.write(hdr)
        fp.write(struct.pack("<I", len(f)))
        fp.write(rec.tobytes())


def export_manifold_stl(
    m: mf.Manifold,
    out_path: Path,
    keep_largest_island: bool = True,
    max_tris: int = 460_000,
) -> Path:
    """
    Export a `manifold3d.Manifold` to binary STL grounded at `Z=0`, centered in `XY`,
    with optional largest-island enforcement, quadric decimation if `> max_tris`,
    and PyMeshLab fallback cleanup if float32 quantization creates a degenerate/pinch edge.
    """
    if keep_largest_island:
        comps = m.decompose()
        if len(comps) > 1:
            comps.sort(key=lambda c: c.volume(), reverse=True)
            m = comps[0]

    bb = m.bounding_box()  # (xmin, ymin, zmin, xmax, ymax, zmax)
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    zmin = bb[2]
    m = m.translate([-cx, -cy, -zmin])

    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)

    # Drop any exact degenerate triangles before writing
    p0, p1, p2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    areas2 = np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    good = (
        (tris[:, 0] != tris[:, 1])
        & (tris[:, 1] != tris[:, 2])
        & (tris[:, 2] != tris[:, 0])
        & (areas2 > 1e-10)
    )
    tris = tris[good]
    _write_binary_stl(verts, tris, out_path)

    topo = audit_stl_watertight(out_path)
    needs_clean = (not topo["is_closed_manifold"]) or (topo["triangles"] > max_tris)
    if needs_clean:
        import pymeshlab

        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(str(out_path))
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_duplicate_faces()
        ms.meshing_remove_null_faces()
        try:
            ms.meshing_merge_close_vertices(threshold=pymeshlab.PureValue(0.0005))
        except Exception:
            pass
        ms.meshing_remove_null_faces()
        ms.meshing_repair_non_manifold_edges()
        ms.meshing_repair_non_manifold_vertices()
        if keep_largest_island:
            try:
                ms.meshing_remove_connected_component_by_diameter(
                    mincomponentdiag=pymeshlab.PercentageValue(25.0)
                )
            except Exception:
                pass
        try:
            ms.meshing_close_holes(maxholesize=60)
        except Exception:
            pass
        if ms.current_mesh().face_number() > max_tris:
            ms.meshing_decimation_quadric_edge_collapse(
                targetfacenum=int(max_tris * 0.92),
                preserveboundary=True,
                preservenormal=True,
                preservetopology=True,
                qualitythr=0.5,
            )
            ms.meshing_repair_non_manifold_edges()
            ms.meshing_remove_null_faces()
            try:
                ms.meshing_close_holes(maxholesize=60)
            except Exception:
                pass
        ms.save_current_mesh(str(out_path), binary=True)
    return out_path


def audit_dagger_stl(stl_path: Path) -> Dict[str, Any]:
    """Full topological, dimensional, ergonomic, and printability audit for a cosplay dagger STL."""
    topo = audit_stl_watertight(stl_path)
    mesh_raw = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    try:
        mesh_w = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
        n_islands = len(mesh_w.split(only_watertight=False))
    except Exception:
        n_islands = -1

    bounds = mesh_raw.bounds
    dims = bounds[1] - bounds[0]
    vol_cm3 = float(abs(mesh_raw.volume)) / 1000.0
    pla_g_solid = vol_cm3 * 1.24
    # Typical cosplay dagger print: 3 walls + 15% gyroid infill (~0.58 of solid density)
    pla_g_print = pla_g_solid * 0.58

    length_mm = float(dims[2])
    width_mm = float(dims[0])
    thick_mm = float(dims[1])
    # Adult cosplay dagger standard: 290..440 mm total length, <= 480k tris, 1 watertight island
    ergonomic_ok = (280.0 <= length_mm <= 450.0) and (55.0 <= width_mm <= 185.0) and (16.0 <= thick_mm <= 85.0)
    qa_pass = (
        topo["is_closed_manifold"]
        and n_islands == 1
        and topo["triangles"] <= 500_000
        and ergonomic_ok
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
        "dims_mm": [round(width_mm, 1), round(thick_mm, 1), round(length_mm, 1)],
        "volume_cm3": round(vol_cm3, 1),
        "est_pla_g_print": round(pla_g_print, 1),
        "ergonomic_ok": bool(ergonomic_ok),
        "qa_pass": bool(qa_pass),
    }


def build_5x2_gallery_board(
    items: Sequence[Tuple[str, str, Path]],
    out_path: Path,
    title: str,
    subtitle: str = "",
) -> Path:
    """Create a crisp 5x2 labeled contact sheet for 10 concepts OR 10 final 3D daggers."""
    cols, rows = 5, 2
    tw, th = 420, 580
    hdr_h = 74 if subtitle else 56
    lbl_h = 40
    canvas = Image.new("RGB", (cols * tw, hdr_h + rows * th), (13, 15, 21))
    draw = ImageDraw.Draw(canvas)
    f_hdr = _load_font(24)
    f_sub = _load_font(15)
    f_lbl = _load_font(15)

    draw.rectangle([0, 0, cols * tw, hdr_h], fill=(20, 24, 34))
    draw.text((20, 14), title, fill=(246, 216, 146), font=f_hdr)
    if subtitle:
        draw.text((20, 46), subtitle, fill=(182, 194, 214), font=f_sub)

    for idx, (cid, name, path) in enumerate(items[:10]):
        c = idx % cols
        r = idx // cols
        x0 = c * tw
        y0 = hdr_h + r * th
        if path.is_file():
            with Image.open(path) as im:
                rgb = im.convert("RGB")
                rgb.thumbnail((tw - 14, th - lbl_h - 14), Image.Resampling.LANCZOS)
                ox = x0 + (tw - rgb.width) // 2
                oy = y0 + lbl_h + (th - lbl_h - rgb.height) // 2
                canvas.paste(rgb, (ox, oy))
        draw.rectangle([x0, y0, x0 + tw, y0 + lbl_h], fill=(25, 30, 42))
        draw.text((x0 + 10, y0 + 11), f"{cid}: {name[:32]}", fill=(242, 234, 210), font=f_lbl)
        draw.rectangle([x0, y0, x0 + tw - 1, y0 + th - 1], outline=(56, 64, 82), width=2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="JPEG", quality=92, optimize=True)
    return out_path


def compose_concept_vs_cad_sheet(
    concept_img: Optional[Path],
    audit_3panel_img: Path,
    label: str,
    qa: Dict[str, Any],
    out_path: Path,
    flip_concept_v: bool = False,
) -> Path:
    """
    Side-by-side audit strip for visual critique:
      [Optional Target Concept] | [1. Hero Bronze | 2. Honest Clay | 3. Hilt Macro]
    with full watertight & dimension telemetry header.
    """
    with Image.open(audit_3panel_img) as im_a:
        audit_rgb = im_a.convert("RGB")
    aw, ah = audit_rgb.size

    bar_h = 46
    if concept_img is not None and concept_img.is_file():
        with Image.open(concept_img) as im_c:
            c_rgb = im_c.convert("RGB")
            if flip_concept_v:
                c_rgb = c_rgb.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            cw = int(round(c_rgb.width * (ah / c_rgb.height)))
            c_rgb = c_rgb.resize((cw, ah), Image.Resampling.LANCZOS)
        total_w = cw + aw + 6
    else:
        c_rgb = None
        cw = 0
        total_w = aw

    sheet = Image.new("RGB", (total_w, bar_h + ah), (14, 17, 23))
    draw = ImageDraw.Draw(sheet)
    f_hdr = _load_font(18)
    f_sub = _load_font(15)

    if c_rgb is not None:
        sheet.paste(c_rgb, (0, bar_h))
        sheet.paste(audit_rgb, (cw + 6, bar_h))
        draw.line([(cw + 3, bar_h), (cw + 3, bar_h + ah)], fill=(215, 175, 95), width=4)
        draw.rectangle([0, bar_h, cw, bar_h + 32], fill=(28, 32, 44))
        draw.text((12, bar_h + 7), "TARGET CONCEPT REFERENCE", fill=(246, 212, 135), font=f_sub)
    else:
        sheet.paste(audit_rgb, (0, bar_h))

    dims = qa["dims_mm"]
    hdr_txt = (
        f"{label} | {dims[0]}x{dims[1]}x{dims[2]}mm | {qa['triangles']:,} tris | "
        f"open={qa['open_edges']} nm={qa['nonmanifold_edges']} deg={qa['degenerate_tris']} "
        f"isl={qa['islands']} | ~{qa['est_pla_g_print']}g PLA"
    )
    draw.rectangle([0, 0, total_w, bar_h], fill=(20, 24, 34))
    draw.text((14, 13), hdr_txt, fill=(242, 245, 252), font=f_hdr)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="JPEG", quality=92, optimize=True)
    return out_path


def stack_review_strips(strip_paths: Sequence[Path], out_path: Path, title: str) -> Path:
    """Vertically stack multiple review strips into ONE compact round inspection sheet."""
    imgs = [Image.open(p).convert("RGB") for p in strip_paths if p.is_file()]
    if not imgs:
        raise ValueError("No strips provided to stack")
    target_w = min(max(im.width for im in imgs), 2100)
    resized = []
    for im in imgs:
        if im.width != target_w:
            nh = int(round(im.height * (target_w / im.width)))
            im = im.resize((target_w, nh), Image.Resampling.LANCZOS)
        resized.append(im)

    hdr_h = 54
    gap = 10
    total_h = hdr_h + sum(im.height for im in resized) + gap * (len(resized) - 1)
    canvas = Image.new("RGB", (target_w, total_h), (12, 14, 19))
    draw = ImageDraw.Draw(canvas)
    f_hdr = _load_font(22)
    draw.rectangle([0, 0, target_w, hdr_h], fill=(22, 26, 36))
    draw.text((18, 15), title, fill=(246, 218, 150), font=f_hdr)

    y = hdr_h
    for im in resized:
        canvas.paste(im, (0, y))
        y += im.height + gap

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="JPEG", quality=90, optimize=True)
    return out_path


def build_evolution_board(
    rows_spec: Sequence[Tuple[str, Optional[Path], Sequence[Tuple[str, float, Path]]]],
    out_path: Path,
    title: str = "7-ROUND PROGRAMMATIC DAGGER EVOLUTION (CONCEPT -> R01..R07)",
) -> Path:
    """
    Build a horizontal multi-row evolution board where each row is one benchmark dagger:
      [Concept] -> [R01] -> [R02] -> ... -> [R07]
    """
    n_cols = 8  # Concept + R01..R07
    n_rows = len(rows_spec)
    tw, th = 300, 430
    hdr_h = 60
    lbl_h = 30
    sheet = Image.new("RGB", (n_cols * tw, hdr_h + n_rows * th), (14, 17, 23))
    draw = ImageDraw.Draw(sheet)
    f_hdr = _load_font(24)
    f_lbl = _load_font(14)

    draw.rectangle([0, 0, n_cols * tw, hdr_h], fill=(22, 26, 36))
    draw.text((20, 16), title, fill=(246, 218, 150), font=f_hdr)

    for r_idx, (row_name, concept_p, round_imgs) in enumerate(rows_spec):
        tiles: List[Tuple[str, Optional[Path]]] = [(f"{row_name} CONCEPT", concept_p)]
        for rc, sc, p in round_imgs:
            tiles.append((f"{rc} ({sc:.1f}/10)", p))
        for c_idx, (lbl, p) in enumerate(tiles[:n_cols]):
            x0 = c_idx * tw
            y0 = hdr_h + r_idx * th
            if p is not None and p.is_file():
                with Image.open(p) as im:
                    rgb = im.convert("RGB")
                    rgb.thumbnail((tw - 10, th - lbl_h - 10), Image.Resampling.LANCZOS)
                    ox = x0 + (tw - rgb.width) // 2
                    oy = y0 + lbl_h + (th - lbl_h - rgb.height) // 2
                    sheet.paste(rgb, (ox, oy))
            bg_c = (46, 38, 22) if c_idx == 0 else (26, 31, 42)
            draw.rectangle([x0, y0, x0 + tw, y0 + lbl_h], fill=bg_c)
            draw.text((x0 + 8, y0 + 7), lbl[:34], fill=(242, 238, 226), font=f_lbl)
            draw.rectangle([x0, y0, x0 + tw - 1, y0 + th - 1], outline=(55, 63, 80), width=1)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="JPEG", quality=92, optimize=True)
    return out_path
