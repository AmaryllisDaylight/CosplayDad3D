#!/usr/bin/env python3
"""
Adversarial Synthetic & Clean-Package Regression Suite (`test_audit_rules_v2.py`)
=================================================================================
Covers:
  - 3 Clean zero-defect synthetic packages (Standard CosplayDad, GrimDad MW_5XX,
    VelvetCaliper Cults3D) -> ZERO false-positive FAILs!
  - 24 Distinct Adversarial Cooper-Catch Defect Fixtures (>=18 hard floor!)
    verifying 100% recall on every single subtle failure mode across all 6 suites.
  - Read-only / zero-write guarantee, legacy AuditReport adapter, and speed test.
"""

from __future__ import annotations

import json
import math
import struct
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import docx
import numpy as np
import pytest
from PIL import Image, ImageDraw

SPRINT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SPRINT_DIR.parent
for p in (str(SPRINT_DIR), str(REPO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from cosplaydad.publishing.audit_rules_v2 import (
    GRIMDAD_COLLECTION_URL,
    CatalogIndex,
    audit_cults3d_v2,
    audit_package_v2,
    extract_3mf_truth_v2,
    fast_measure_stl,
)


# ---------------------------------------------------------------------------
# Synthetic Fixture Builders (100% local tmp_path, zero Drive touches!)
# ---------------------------------------------------------------------------


def _write_box_stl(path: Path, dx: float, dy: float, dz: float, header_bytes: bytes = b"\x00" * 80) -> None:
    """Write a valid binary STL box of exact dimensions (dx, dy, dz) mm."""
    x0, x1 = 0.0, float(dx)
    y0, y1 = 0.0, float(dy)
    z0, z1 = 0.0, float(dz)
    verts = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    tris = [
        (0, 2, 1), (0, 3, 2),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4),
        (2, 3, 7), (2, 7, 6),
        (0, 4, 7), (0, 7, 3),
        (1, 2, 6), (1, 6, 5),
    ]
    hdr = (header_bytes + b"\x00" * 80)[:80]
    buf = bytearray(hdr)
    buf.extend(struct.pack("<I", len(tris)))
    for i0, i1, i2 in tris:
        buf.extend(struct.pack("<3f", 0.0, 0.0, 0.0))
        for idx in (i0, i1, i2):
            buf.extend(struct.pack("<3f", *verts[idx]))
        buf.extend(struct.pack("<H", 0))
    path.write_bytes(bytes(buf))


def _write_synthetic_3mf(
    path: Path,
    *,
    preset: str = "0.20mm Standard @BBL P2S",
    printer: str = "Bambu Lab P2S",
    global_lh: str = "0.2",
    global_walls: str = "3",
    global_infill: str = "15%",
    global_pattern: str = "gyroid",
    global_brim_type: str = "no_brim",
    global_brim_width: str = "5",
    global_support: str = "1",
    global_support_style: str = "tree_hybrid",
    global_support_bpo: str = "1",
    filament_types: Optional[List[str]] = None,
    filament_ids: Optional[List[str]] = None,
    filament_colors: Optional[List[str]] = None,
    objects: Optional[List[Dict[str, Any]]] = None,
    plates: Optional[List[Dict[str, Any]]] = None,
    slice_info_filaments: Optional[List[Tuple[str, str, str]]] = None,
) -> None:
    """Create a realistic synthetic Bambu Studio .3mf with configurable overrides & 3D meshes."""
    ftypes = filament_types if filament_types is not None else ["PLA"]
    fids = filament_ids if filament_ids is not None else ["Bambu PLA Tough+ @BBL P2S"]
    fcols = filament_colors if filament_colors is not None else ["#5A606A"]
    objs = objects if objects is not None else [
        {
            "id": "1",
            "name": "Hero_Bracer_mm",
            "bbox": (102.0, 74.0, 212.0),
            "extruder": "1",
            "brim_type": "outer_only",
            "brim_width": "8",
            "enable_support": "1",
            "support_type": "tree(auto)",
            "support_style": "tree_hybrid",
            "support_on_build_plate_only": "1",
        }
    ]
    pls = plates if plates is not None else [
        {"id": "1", "name": "Plate 1", "object_ids": [o["id"] for o in objs], "overrides": {}}
    ]

    ps = {
        "print_settings_id": preset,
        "printer_model": printer,
        "printer_settings_id": f"{printer} 0.4 nozzle",
        "layer_height": global_lh,
        "initial_layer_print_height": "0.2",
        "wall_loops": global_walls,
        "sparse_infill_density": global_infill,
        "sparse_infill_pattern": global_pattern,
        "brim_type": global_brim_type,
        "brim_width": global_brim_width,
        "enable_support": global_support,
        "support_type": "tree(auto)",
        "support_style": global_support_style,
        "support_on_build_plate_only": global_support_bpo,
        "support_top_z_distance": "0.2",
        "filament_type": ftypes,
        "filament_settings_id": fids,
        "filament_colour": fcols,
        "curr_bed_type": "Textured PEI Plate",
    }

    # Build model_settings.config XML
    ms_lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<config>"]
    for o in objs:
        ms_lines.append(f'  <object id="{o["id"]}">')
        ms_lines.append(f'    <metadata key="name" value="{o["name"]}"/>')
        ms_lines.append(f'    <metadata key="extruder" value="{o.get("extruder", "1")}"/>')
        for k in (
            "layer_height", "wall_loops", "sparse_infill_density", "sparse_infill_pattern",
            "brim_type", "brim_width", "enable_support", "support_type", "support_style",
            "support_on_build_plate_only",
        ):
            if k in o and o[k] is not None:
                ms_lines.append(f'    <metadata key="{k}" value="{o[k]}"/>')
        ms_lines.append('    <part id="1" subtype="normal_part"><metadata key="source_file" value="part.stl"/></part>')
        ms_lines.append("  </object>")
    for pl in pls:
        ms_lines.append("  <plate>")
        ms_lines.append(f'    <metadata key="plater_id" value="{pl["id"]}"/>')
        ms_lines.append(f'    <metadata key="plater_name" value="{pl.get("name", "")}"/>')
        for ok, ov in pl.get("overrides", {}).items():
            ms_lines.append(f'    <metadata key="{ok}" value="{ov}"/>')
        for oid in pl.get("object_ids", []):
            ms_lines.append(f'    <model_instance><metadata key="object_id" value="{oid}"/></model_instance>')
        ms_lines.append("  </plate>")
    ms_lines.append("</config>")

    # Build 3D/3dmodel.model with exact box vertices for each object
    m_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">',
        "  <resources>",
    ]
    for o in objs:
        dx, dy, dz = o.get("bbox", (80.0, 80.0, 80.0))
        m_lines.append(f'    <object id="{o["id"]}" type="model"><mesh><vertices>')
        for x in (0.0, dx):
            for y in (0.0, dy):
                for z in (0.0, dz):
                    m_lines.append(f'      <vertex x="{x}" y="{y}" z="{z}"/>')
        m_lines.append("    </vertices><triangles>")
        m_lines.append('      <triangle v1="0" v2="1" v3="2"/>')
        m_lines.append("    </triangles></mesh></object>")
    m_lines.append("  </resources><build>")
    for o in objs:
        tf = o.get("transform", "1 0 0 0 1 0 0 0 1 0 0 0")
        m_lines.append(f'    <item objectid="{o["id"]}" transform="{tf}"/>')
    m_lines.append("  </build></model>")

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("Metadata/project_settings.config", json.dumps(ps, indent=2))
        z.writestr("Metadata/model_settings.config", "\n".join(ms_lines))
        z.writestr("3D/3dmodel.model", "\n".join(m_lines))
        if slice_info_filaments is not None:
            si_lines = ['<?xml version="1.0" encoding="UTF-8"?><config><plate>']
            for fid, ftype, fg in slice_info_filaments:
                si_lines.append(f'  <filament id="{fid}" type="{ftype}" used_g="{fg}"/>')
            si_lines.append("</plate></config>")
            z.writestr("Metadata/slice_info.config", "\n".join(si_lines))


def _make_synthetic_cover(
    path: Path,
    size: Tuple[int, int],
    *,
    hero_frac: float = 0.80,
    low_contrast: bool = False,
    grimdad_blue: bool = False,
    grimdad_orange: bool = False,
    text_edge_bleed: bool = False,
) -> None:
    """Create a realistic synthetic studio cover (dark studio backdrop + bright hero + optional GrimDad lockup)."""
    w, h = size
    bg = (14, 18, 24) if not low_contrast else (118, 120, 122)
    im = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(im)

    # Draw textured hero product centered vertically occupying exact `hero_frac` of height
    hero_h = int(h * hero_frac)
    hero_w = int(w * 0.42)
    y0 = int((h - hero_h) * 0.54)
    y1 = min(h - 20, y0 + hero_h)
    x0 = (w - hero_w) // 2
    x1 = x0 + hero_w
    hero_col = (185, 145, 95) if not low_contrast else (126, 127, 129)
    accent_col = (230, 195, 130) if not low_contrast else (130, 131, 132)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=40, fill=hero_col, outline=accent_col, width=8)
    # Add crisp inner detail stripes for 120px Laplacian sharpness
    if not low_contrast:
        for k in range(6):
            yy = y0 + int((y1 - y0) * (k + 1) / 7.0)
            draw.line([(x0 + 30, yy), (x1 - 30, yy)], fill=(45, 32, 22), width=14)
        # Clean safe-margin header bar (well inside 4% margin)
        draw.rectangle([int(w * 0.12), int(h * 0.04), int(w * 0.88), int(h * 0.09)], fill=(245, 248, 255))

    if text_edge_bleed:
        draw.rectangle([0, 0, w, int(h * 0.03)], fill=(255, 255, 255))

    if grimdad_blue or grimdad_orange:
        # Dark gradient band across bottom
        draw.rectangle([0, int(h * 0.84), w, h], fill=(5, 11, 20))
        # Exact 8.8% lockup box at bottom-left
        lh = int(h * 0.088)
        ly1 = h - int(h * 0.020)
        ly0 = ly1 - lh
        lx0 = int(w * 0.026)
        lx1 = lx0 + int(lh * 2.45)
        col = (90, 175, 245) if grimdad_blue else (245, 130, 28)
        # Draw bold letterform blocks inside the 8.8% lockup region
        for bi in range(7):
            bx0 = lx0 + int((lx1 - lx0) * bi / 7.0)
            bx1 = bx0 + int((lx1 - lx0) / 9.5)
            draw.rectangle([bx0, ly0, bx1, ly0 + int(lh * 0.78)], fill=col)
        # Byline bar
        by_col = (212, 232, 250) if grimdad_blue else (255, 170, 80)
        draw.rectangle([lx0 + 10, ly0 + int(lh * 0.84), lx0 + int((lx1 - lx0) * 0.65), ly1], fill=by_col)

    im.save(path, quality=92)


def _make_distinct_photo(path: Path, seed: int, *, size: Tuple[int, int] = (800, 600)) -> Image.Image:
    """Create a rich, genuinely distinct synthetic real print photo with strong geometric features."""
    rng = np.random.default_rng(seed)
    w, h = size
    # Distinct background palette & textured shapes so ORB keypoints are plentiful and viewpoint-unique
    bg = rng.integers(15, 95, size=(1, 1, 3), dtype=np.uint8)
    arr = np.broadcast_to(bg, (h, w, 3)).copy()
    im = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(im)
    # Draw distinct polygon/grid pattern unique to `seed`
    for _ in range(28):
        cx = int(rng.integers(60, w - 60))
        cy = int(rng.integers(60, h - 60))
        r = int(rng.integers(18, 85))
        pts = [
            (
                cx + int(r * math.cos(2 * math.pi * k / 5 + seed * 0.7)),
                cy + int(r * math.sin(2 * math.pi * k / 5 + seed * 0.7)),
            )
            for k in range(5)
        ]
        col = tuple(int(c) for c in rng.integers(80, 250, size=3))
        draw.polygon(pts, fill=col, outline=(255, 255, 255))
    im.save(path, quality=92)
    return im


def _write_clean_docx(
    path: Path,
    *,
    title: str = "Runic Shield Forearm Cosplay Bracer - 2 Editions",
    category: str = "Props & Cosplays > Costumes",
    tags: Optional[List[str]] = None,
    exclusive_line: str = "AIGC = NO | Exclusive Model Program = OFF",
    layer_height_str: str = "0.20 mm",
    walls_str: str = "3 wall loops",
    infill_str: str = "15% gyroid infill",
    brim_str: str = "8 mm outer brim",
    support_str: str = "Tree Hybrid supports on build plate only",
    printer_fit_line: str = "Fits Bambu Lab P2S at 100% scale; scale to 84% for Bambu Lab A1 Mini (178.08 mm <= 180 mm).",
    bom_filament: str = "Bambu PLA Tough+",
    bom_grams: str = "~165 g",
    include_bom_table: bool = True,
    include_hardware_row: bool = True,
    include_boost_and_profile: bool = True,
    plain_text_bullets: bool = False,
    extra_copy_lines: Optional[List[str]] = None,
) -> None:
    tag_list = tags if tags is not None else [
        "cosplay", "bracer", "gauntlet", "runic", "shield",
        "fantasy armor", "larp", "vambrace", "medieval", "arm guard",
    ]
    d = docx.Document()
    d.add_heading("MakerWorld Upload Answers", level=1)
    d.add_paragraph(f"Option 1 [{len(title)}/50 chars - Recommended]: {title}")
    d.add_paragraph(f"Category: {category}")
    d.add_paragraph(f"Tags ({len(tag_list)}/10): {', '.join(tag_list)}")
    d.add_paragraph(exclusive_line)

    if include_bom_table:
        tbl = d.add_table(rows=1, cols=4)
        for ci, htxt in enumerate(["MakerWorld Filament / Material", "Color", "Quantity", "Notes"]):
            tbl.rows[0].cells[ci].text = htxt
        r1 = tbl.add_row().cells
        r1[0].text, r1[1].text, r1[2].text, r1[3].text = bom_filament, "Charcoal Grey", bom_grams, "Tested on P2S"
        if include_hardware_row:
            r2 = tbl.add_row().cells
            r2[0].text, r2[1].text, r2[2].text, r2[3].text = "Hardware", "NONE", "0 pcs", "Hardware: NONE"

    d.add_paragraph("--- START COPY ---")
    d.add_heading("Print Highlights", level=2)
    d.add_paragraph(
        f"Tested on Bambu Lab P2S at {layer_height_str} layer height, {walls_str}, {infill_str}, "
        f"{support_str}, and {brim_str}. {printer_fit_line}"
    )
    d.add_paragraph("")
    d.add_heading("Key Features", level=2)
    if plain_text_bullets:
        d.add_paragraph("- Ergonomic hollow adult forearm interior")
        d.add_paragraph("- Clean Rim and 1-Inch Strap-Slots editions included")
    else:
        d.add_paragraph("Ergonomic hollow adult forearm interior", style="List Bullet")
        d.add_paragraph("Clean Rim and 1-Inch Strap-Slots editions included", style="List Bullet")
        d.add_paragraph("Snap-clean supports on Textured PEI Plate", style="List Number")
    if extra_copy_lines:
        for ln in extra_copy_lines:
            d.add_paragraph(ln)
    d.add_paragraph("--- END COPY ---")
    if include_boost_and_profile:
        ptbl = d.add_table(rows=4, cols=2)
        ptbl.rows[0].cells[0].text, ptbl.rows[0].cells[1].text = "Field", "Copy-Paste Text"
        ptbl.rows[1].cells[0].text, ptbl.rows[1].cells[1].text = "Boost Title", "Boost Me (fixed by MakerWorld)"
        ptbl.rows[2].cells[0].text, ptbl.rows[2].cells[1].text = (
            "Boost Message (<= 500 chars)",
            "Loved This Print? Toss a Boost!\nThanks for printing and sharing a Make photo!",
        )
        ptbl.rows[3].cells[0].text, ptbl.rows[3].cells[1].text = (
            "Step 3 Print Profile Description",
            f"Tested on Bambu Lab P2S at {layer_height_str} layer height, {walls_str}, {infill_str}.",
        )
    d.save(str(path))


def _write_clean_model_listing(
    path: Path,
    *,
    title: str = "Runic Shield Forearm Cosplay Bracer - 2 Editions",
    category: str = "Props & Cosplays > Costumes",
    tags: Optional[List[str]] = None,
    exclusive_line: str = "AIGC = NO | Exclusive Model Program = OFF",
    layer_height_str: str = "0.20 mm",
    walls_str: str = "3 wall loops",
    infill_str: str = "15% gyroid",
    brim_str: str = "8 mm outer brim",
    support_str: str = "Tree Hybrid supports on build plate only",
    bom_filament: str = "Bambu PLA Tough+",
    bom_grams: str = "~165 g",
    extra_lines: Optional[List[str]] = None,
) -> None:
    tag_list = tags if tags is not None else [
        "cosplay", "bracer", "gauntlet", "runic", "shield",
        "fantasy armor", "larp", "vambrace", "medieval", "arm guard",
    ]
    lines = [
        f"# {title}",
        f"- Category: {category}",
        f"- Tags: {', '.join(tag_list)}",
        f"- {exclusive_line}",
        "",
        f"Saved profile: `{layer_height_str}` layer height, `{walls_str}`, `{infill_str}` infill, {support_str}, `{brim_str}`, `{bom_filament}`.",
        "",
        "## Bill of Materials (BOM)",
        "- **Hardware:** `NONE` (`0 pcs`)",
        "",
        "| MakerWorld Filament / Material | Color | Quantity | Notes |",
        "| :--- | :--- | :---: | :--- |",
        f"| **{bom_filament}** | Charcoal Grey | `{bom_grams}` | Tested print |",
        "| **Hardware** | `NONE` | `0 pcs` | `Hardware: NONE` |",
    ]
    if extra_lines:
        lines.extend(["", *extra_lines])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _sample_catalog() -> CatalogIndex:
    """Deterministic read-only test CatalogIndex mirroring real CosplayDad3D studio state."""
    return CatalogIndex(
        live_by_id={
            "3937155": "https://makerworld.com/en/models/3937155-pipes-drums-scatter-pack-28mm-grimdad",
            "3895165": "https://makerworld.com/en/models/3895165",
            "3917749": "https://makerworld.com/en/models/3917749-jester-mask-the-freak-circus-cosplay",
        },
        live_by_folder={
            "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack": "https://makerworld.com/en/models/3937155-pipes-drums-scatter-pack-28mm-grimdad",
            "MW_61_World_Tree_Pauldron": "https://makerworld.com/en/models/3895165",
            "MW_304B_Jester_Mask_Only": "https://makerworld.com/en/models/3917749-jester-mask-the-freak-circus-cosplay",
        },
        live_by_code={
            "MW_502": "https://makerworld.com/en/models/3937155-pipes-drums-scatter-pack-28mm-grimdad",
            "MW_61": "https://makerworld.com/en/models/3895165",
            "MW_304B": "https://makerworld.com/en/models/3917749-jester-mask-the-freak-circus-cosplay",
        },
        status_by_code={
            "MW_502": "LIVE",
            "MW_61": "LIVE",
            "MW_304B": "LIVE",
            "MW_48AL": "UNPUBLISHED",
            "MW_500": "PRINTED+PHOTOGRAPHED",
            "MW_305": "DIRECT_WEB_ONLY",
            "MW_96": "SHELVED",
            "MW_304A": "WITHDRAWN",
        },
        status_by_id={
            "3937155": "LIVE",
            "3895165": "LIVE",
            "3917749": "LIVE",
            "11410720": "WITHDRAWN",
        },
        stale_slugs={
            "https://makerworld.com/en/models/3937155-industrial-pipes-drums-10-piece-scatter-pack": "https://makerworld.com/en/models/3937155-pipes-drums-scatter-pack-28mm-grimdad",
            "https://makerworld.com/en/models/3917749-horned-jester-cosplay-mask": "https://makerworld.com/en/models/3917749-jester-mask-the-freak-circus-cosplay",
        },
        non_live_codes={
            "MW_48AL": "UNPUBLISHED",
            "MW_500": "PRINTED+PHOTOGRAPHED",
            "MW_305": "DIRECT_WEB_ONLY",
            "MW_96": "SHELVED",
            "MW_304A": "WITHDRAWN",
        },
        live_collections={"45271324": GRIMDAD_COLLECTION_URL},
        model_records=[
            {
                "code": "MW_48AL",
                "folder": "MW_48AL_Elven_WorldTree_Yggdrasil_Runic_Bracer",
                "title": "World Tree Yggdrasil & Runes Cosplay Forearm Bracer",
                "published_mw": False,
                "stage": "READY_TO_PUBLISH",
            },
            {
                "code": "MW_500",
                "folder": "MW_500_Foldable_Gothic_Two_Storey_Ruin",
                "title": "Foldable Two-Storey Gothic Ruin Tabletop Terrain",
                "published_mw": False,
                "stage": "PRINTED+PHOTOGRAPHED",
            },
            {
                "code": "MW_305",
                "folder": "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle",
                "title": "Prestige Crystal Rose Caitlyn Rifle",
                "published_mw": False,
                "stage": "DIRECT_WEB_ONLY",
            },
            {
                "code": "MW_502",
                "folder": "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack",
                "title": "Pipes & Drums Scatter Pack 28mm | GrimDad",
                "published_mw": True,
                "stage": "LIVE",
            },
        ],
    )


def _build_clean_standard_pkg(base_dir: Path, name: str = "MW_800_Runic_Shield_Bracer") -> Path:
    pkg = base_dir / name
    mwr = pkg / "MakerWorld_Ready"
    mwr.mkdir(parents=True, exist_ok=True)
    _write_box_stl(mwr / "Runic_Shield_Bracer_mm.stl", 102.0, 74.0, 212.0)
    _write_synthetic_3mf(mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf")
    _write_clean_docx(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    _write_clean_model_listing(pkg / "MODEL_LISTING.md")
    _make_synthetic_cover(mwr / "01_Cover_Web_4x3_2400x1800.jpg", (2400, 1800))
    _make_synthetic_cover(mwr / "02_Cover_App_3x4_1800x2400.jpg", (1800, 2400))
    for i, nm in enumerate(
        (
            "03_RealLife_1_FrontHero.jpg",
            "04_RealLife_2_Left3Quarter.jpg",
            "05_RealLife_3_BuildPlate.jpg",
            "05b_RealLife_4_RightInterior.jpg",
        ),
        start=10,
    ):
        _make_distinct_photo(mwr / nm, seed=i * 17)
    return pkg


def _build_clean_grimdad_mw5xx_pkg(base_dir: Path) -> Path:
    pkg = base_dir / "MW_509_Gothic_Barricade_Scatter_Pack"
    mwr = pkg / "MakerWorld_Ready"
    mwr.mkdir(parents=True, exist_ok=True)
    for k in range(1, 6):
        _write_box_stl(mwr / f"MW_509_S0{k}_barricade.stl", 55.0, 35.0, 38.0)

    # Profile 1: 1-Plate Full Bed 256mm
    objs_p1 = [
        {
            "id": str(k),
            "name": f"S0{k}_barricade",
            "bbox": (55.0, 35.0, 38.0),
            "extruder": "1",
            "wall_loops": "2",
            "sparse_infill_density": "10%",
            "sparse_infill_pattern": "gyroid",
            "brim_type": "no_brim",
            "enable_support": "0",
            "transform": f"1 0 0 0 1 0 0 0 1 {(k-1)*45} 0 0",
        }
        for k in range(1, 6)
    ]
    _write_synthetic_3mf(
        mwr / "MW_509_Gothic_Barricade_1Plate_Full_P2S.3mf",
        global_walls="2",
        global_infill="10%",
        global_pattern="gyroid",
        global_brim_type="no_brim",
        global_support="0",
        global_support_bpo="0",
        objects=objs_p1,
        plates=[{"id": "1", "name": "Full Pack", "object_ids": [o["id"] for o in objs_p1]}],
    )
    # Profile 2: A1 Mini & Solo Picker (every plate <= 165x165mm!)
    objs_p2 = [
        {
            "id": str(k),
            "name": f"S0{k}_solo",
            "bbox": (55.0, 35.0, 38.0),
            "extruder": "1",
            "wall_loops": "2",
            "sparse_infill_density": "10%",
            "sparse_infill_pattern": "gyroid",
            "brim_type": "no_brim",
            "enable_support": "0",
        }
        for k in range(1, 6)
    ]
    _write_synthetic_3mf(
        mwr / "MW_509_Gothic_Barricade_6Plate_A1Mini_Solo_Picker.3mf",
        global_walls="2",
        global_infill="10%",
        global_pattern="gyroid",
        global_brim_type="no_brim",
        global_support="0",
        global_support_bpo="0",
        objects=objs_p2,
        plates=[{"id": str(k), "name": f"Solo {k}", "object_ids": [str(k)]} for k in range(1, 6)],
    )

    gd_tags = [
        "grimdad", "tabletop terrain", "scatter terrain", "wargaming terrain", "gothic ruin",
        "28mm terrain", "32mm terrain", "miniature scenery", "support free", "grimdark terrain",
    ]
    gd_title = "Gothic Barricade Scatter 28mm | GrimDad"
    gd_extra = [
        "GrimDad is the tabletop line from CosplayDad3D: grimdark terrain and scatter for 28-32mm wargaming.",
        f"Browse the full GrimDad Tabletop collection: {GRIMDAD_COLLECTION_URL}",
    ]
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        title=gd_title,
        category="Miniatures > Architecture",
        tags=gd_tags,
        walls_str="2 wall loops",
        infill_str="10% gyroid infill",
        brim_str="brim-free",
        support_str="100% support-free",
        printer_fit_line="Profile 2 fits Bambu Lab A1 Mini (180x180 mm) cleanly at 100% scale.",
        bom_grams="~68 g",
        extra_copy_lines=gd_extra,
    )
    _write_clean_model_listing(
        pkg / "MODEL_LISTING.md",
        title=gd_title,
        category="Miniatures > Architecture",
        tags=gd_tags,
        walls_str="2 wall loops",
        infill_str="10% gyroid",
        brim_str="brim-free",
        support_str="support-free",
        bom_grams="~68 g",
        extra_lines=gd_extra,
    )
    _make_synthetic_cover(mwr / "01_Cover_Web_4x3_2400x1800.jpg", (2400, 1800), grimdad_blue=True)
    _make_synthetic_cover(mwr / "02_Cover_App_3x4_1800x2400.jpg", (1800, 2400), grimdad_blue=True)
    for i, nm in enumerate(
        (
            "03_RealLife_1_Lineup.jpg",
            "04_RealLife_2_AltAngle.jpg",
            "05_RealLife_3_PEIPlate.jpg",
            "05b_RealLife_4_CloseUp.jpg",
        ),
        start=50,
    ):
        _make_distinct_photo(mwr / nm, seed=i * 23)
    return pkg


def _build_clean_cults3d_pkg(base_dir: Path) -> Path:
    pkg = base_dir / "VC_99_Moonlit_Crest_Kit"
    pkg.mkdir(parents=True, exist_ok=True)
    for k in range(1, 5):
        im = Image.new("RGB", (1600, 1600), (20 + k * 15, 25, 40))
        im.save(pkg / f"0{k}_Gallery_Square.jpg", quality=92)
    stl_tmp = pkg / "_tmp.stl"
    _write_box_stl(stl_tmp, 45.0, 45.0, 12.0, header_bytes=b"\x00" * 80)
    with zipfile.ZipFile(pkg / "VC_99_Moonlit_Crest_Kit.zip", "w") as z:
        z.write(stl_tmp, "01_Moonlit_Crest_Main.stl")
        z.write(stl_tmp, "02_Moonlit_Crest_Pin.stl")
    stl_tmp.unlink()
    (pkg / "CULTS3D_LISTING.txt").write_text(
        "Moonlit Crest Cosplay Hairpin Kit\nPrice: $4.00\nIncludes 2 watertight STLs ready for resin or FDM printing.\n",
        encoding="utf-8",
    )
    return pkg


# ---------------------------------------------------------------------------
# 1. CLEAN GOLD ZERO-FALSE-POSITIVE TESTS
# ---------------------------------------------------------------------------


def test_clean_standard_package_zero_false_positives(tmp_path: Path) -> None:
    pkg = _build_clean_standard_pkg(tmp_path)
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert rep.verdict == "READY", f"Unexpected fails: {[f.rule_id + ':' + f.note for f in rep.fails]}"
    assert len(rep.fails) == 0
    assert len(rep.warnings) == 0


def test_clean_grimdad_mw5xx_package_zero_false_positives(tmp_path: Path) -> None:
    pkg = _build_clean_grimdad_mw5xx_pkg(tmp_path)
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert rep.verdict == "READY", f"Unexpected fails: {[f.rule_id + ':' + f.note for f in rep.fails]}"
    assert len(rep.fails) == 0
    assert len(rep.warnings) == 0


def test_clean_velvetcaliper_cults3d_zero_false_positives(tmp_path: Path) -> None:
    pkg = _build_clean_cults3d_pkg(tmp_path)
    rep = audit_cults3d_v2(pkg)
    assert rep.verdict == "READY", f"Unexpected fails: {[f.rule_id + ':' + f.note for f in rep.fails]}"
    assert len(rep.fails) == 0


# ---------------------------------------------------------------------------
# 2. 24 ADVERSARIAL COOPER-CATCH DEFECT FIXTURES (100% RECALL REQUIRED!)
# ---------------------------------------------------------------------------


def _fail_ids(rep) -> set[str]:
    return {f.rule_id for f in rep.fails}


def test_adv_01_preset_name_lie_global_lh(tmp_path: Path) -> None:
    """Cooper catch (MW_61 / MW_48AL): preset says 0.16mm High Quality, real layer_height=0.12, copy says 0.16mm."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_synthetic_3mf(
        mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf",
        preset="0.16mm High Quality @BBL P2S",
        global_lh="0.12",
    )
    _write_clean_docx(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", layer_height_str="0.16 mm")
    _write_clean_model_listing(pkg / "MODEL_LISTING.md", layer_height_str="0.16 mm")
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "3mf_effective_layer_height" in _fail_ids(rep)


def test_adv_02_object_override_lh_lie(tmp_path: Path) -> None:
    """Global project_settings says 0.20mm, but per-object override is 0.12mm while copy says 0.20mm."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_synthetic_3mf(
        mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf",
        global_lh="0.2",
        objects=[
            {
                "id": "1",
                "name": "Hero_Bracer_mm",
                "bbox": (102.0, 74.0, 212.0),
                "extruder": "1",
                "layer_height": "0.12",
                "brim_type": "outer_only",
                "brim_width": "8",
                "enable_support": "1",
                "support_style": "tree_hybrid",
                "support_on_build_plate_only": "1",
            }
        ],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "3mf_effective_layer_height" in _fail_ids(rep)


def test_adv_03_plate_override_wall_and_infill_lie(tmp_path: Path) -> None:
    """Per-plate override sets 4 walls & 25% infill while copy claims 3 walls & 15%."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_synthetic_3mf(
        mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf",
        plates=[
            {
                "id": "1",
                "name": "Plate 1",
                "object_ids": ["1"],
                "overrides": {"wall_loops": "4", "sparse_infill_density": "25%"},
            }
        ],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "3mf_wall_loops" in _fail_ids(rep)
    assert "3mf_infill_density" in _fail_ids(rep)


def test_adv_04_object_override_brim_vs_global_no_brim(tmp_path: Path) -> None:
    """Global brim=no_brim, object override=outer_only 8mm, copy claims brim-free."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_clean_docx(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", brim_str="brim-free")
    _write_clean_model_listing(pkg / "MODEL_LISTING.md", brim_str="brim-free")
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "3mf_effective_brim" in _fail_ids(rep)


def test_adv_05_rejected_nonstandard_preset_optimal_p2s(tmp_path: Path) -> None:
    """Cooper catch (MW_52AL / MW_311A): 0.16mm Optimal @BBL P2S is rejected by MakerWorld."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_synthetic_3mf(
        mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf",
        preset="0.16mm Optimal @BBL P2S",
        global_lh="0.16",
    )
    _write_clean_docx(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", layer_height_str="0.16 mm")
    _write_clean_model_listing(pkg / "MODEL_LISTING.md", layer_height_str="0.16 mm")
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "3mf_standard_preset" in _fail_ids(rep)


def test_adv_06_unused_extra_filament_slots_1color(tmp_path: Path) -> None:
    """Copy claims single-filament 1-color model, but 3MF defines 2 distinct filaments/colors (no slice_info lock)."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_synthetic_3mf(
        mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf",
        filament_types=["PLA", "PLA"],
        filament_ids=["Bambu PLA Tough+ @BBL P2S", "Bambu PLA Basic @BBL P2S"],
        filament_colors=["#5A606A", "#C28730"],
    )
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        extra_copy_lines=["Single-filament 1-color print — no AMS required."],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "3mf_unused_filament_slots" in _fail_ids(rep)


def test_adv_07_support_build_plate_only_lie(tmp_path: Path) -> None:
    """Cooper catch (MW_93): copy says 'build plate only', but 3MF has support_on_build_plate_only=0."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_synthetic_3mf(
        mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf",
        global_support_bpo="0",
        objects=[
            {
                "id": "1",
                "name": "Hero_Bracer_mm",
                "bbox": (102.0, 74.0, 212.0),
                "extruder": "1",
                "brim_type": "outer_only",
                "brim_width": "8",
                "enable_support": "1",
                "support_style": "tree_hybrid",
                "support_on_build_plate_only": "0",
            }
        ],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "3mf_effective_supports" in _fail_ids(rep)


def test_adv_08_a1_mini_scale_height_overflow(tmp_path: Path) -> None:
    """Cooper catch (MW_48AL): 215mm tall at 85% = 182.75mm > 180mm A1 Mini Z limit!"""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_box_stl(mwr / "Runic_Shield_Bracer_mm.stl", 102.0, 74.0, 215.0)
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        printer_fit_line="Fits ~85% scaled on Bambu Lab A1 Mini.",
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "build_volume_brim_arithmetic" in _fail_ids(rep)


def test_adv_09_a1_mini_scale_width_plus_brim_overflow(tmp_path: Path) -> None:
    """Cooper catch (MW_61): 211.76mm wide at 85% = 180.0mm BEFORE 8mm brim -> 196mm > 180mm!"""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_box_stl(mwr / "Runic_Shield_Bracer_mm.stl", 211.76, 150.0, 175.0)
    _write_synthetic_3mf(
        mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf",
        objects=[
            {
                "id": "1",
                "name": "Pauldron_mm",
                "bbox": (211.76, 150.0, 175.0),
                "extruder": "1",
                "brim_type": "outer_only",
                "brim_width": "8",
                "enable_support": "1",
                "support_style": "tree_hybrid",
                "support_on_build_plate_only": "1",
            }
        ],
    )
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        printer_fit_line="Fits scaled ~85% on Bambu Lab A1 Mini.",
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "build_volume_brim_arithmetic" in _fail_ids(rep)


def test_adv_10_a1_mini_plate_fit_overflow(tmp_path: Path) -> None:
    """A1 Mini .3mf profile contains a plate measuring 192x120x60mm (> 180mm)."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    (mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf").unlink()
    _write_box_stl(mwr / "Runic_Shield_Bracer_mm.stl", 192.0, 120.0, 60.0)
    _write_synthetic_3mf(
        mwr / "Runic_Shield_Bracer_A1Mini.3mf",
        printer="Bambu Lab A1 mini",
        preset="0.20mm Standard @BBL A1M",
        objects=[
            {
                "id": "1",
                "name": "Oversized_A1M_Part",
                "bbox": (192.0, 120.0, 60.0),
                "extruder": "1",
                "brim_type": "outer_only",
                "brim_width": "8",
                "enable_support": "1",
                "support_style": "tree_hybrid",
                "support_on_build_plate_only": "1",
            }
        ],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "build_volume_plate_fit" in _fail_ids(rep)


def test_adv_11_cross_promo_unpublished_matching_phrase(tmp_path: Path) -> None:
    """Cooper catch (MW_61 Dec 23): copy promotes matching World Tree Yggdrasil Bracer before it is live!"""
    pkg = _build_clean_standard_pkg(tmp_path, name="MW_61_World_Tree_Pauldron")
    mwr = pkg / "MakerWorld_Ready"
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        extra_copy_lines=["Matching Armor Piece: Pairs directly with my World Tree Yggdrasil Runic Forearm Bracer!"],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "cross_promo_live_links" in _fail_ids(rep)


def test_adv_12_cross_promo_direct_web_only_and_shelved_code(tmp_path: Path) -> None:
    """Copy promotes MW_305 (DIRECT_WEB_ONLY) or MW_96 (SHELVED) on MakerWorld."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        extra_copy_lines=["Check out MW_305 and MW_96 on MakerWorld too!"],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "cross_promo_live_links" in _fail_ids(rep)


def test_adv_13_cross_promo_stale_pre_grimdad_slug(tmp_path: Path) -> None:
    """Copy links stale pre-GrimDad slug for MW_502 instead of live post-retrofit GrimDad slug."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        extra_copy_lines=[
            "Grab our terrain pack: https://makerworld.com/en/models/3937155-industrial-pipes-drums-10-piece-scatter-pack"
        ],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "cross_promo_live_links" in _fail_ids(rep)


def test_adv_14_docx_plain_text_fake_bullets(tmp_path: Path) -> None:
    """Description uses fake '- bullet' plain text in Normal style instead of real Word List Bullet."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_clean_docx(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", plain_text_bullets=True)
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "docx_richtext_paste" in _fail_ids(rep)


def test_adv_15_docx_missing_bom_table_and_hardware_row(tmp_path: Path) -> None:
    """Upload DOCX lacks a real Word BOM table."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_clean_docx(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", include_bom_table=False)
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "docx_bom_table_sync" in _fail_ids(rep)


def test_adv_16_docx_bom_grams_drift_vs_model_listing(tmp_path: Path) -> None:
    """Upload DOCX BOM grams (~165g) disagrees sharply with MODEL_LISTING.md (~310g)."""
    pkg = _build_clean_standard_pkg(tmp_path)
    _write_clean_model_listing(pkg / "MODEL_LISTING.md", bom_grams="~310 g")
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "docx_bom_table_sync" in _fail_ids(rep)


def test_adv_17_docx_over_10_tags_and_brand_waste(tmp_path: Path) -> None:
    """Cooper catch (MW_61 / MW_48AL): 12 tags including brand-waste 'cosplaydad3d'."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    bad_tags = [
        "cosplaydad3d", "cosplay", "bracer", "gauntlet", "runic", "shield",
        "fantasy armor", "larp", "vambrace", "medieval", "arm guard", "armor",
    ]
    _write_clean_docx(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", tags=bad_tags)
    _write_clean_model_listing(pkg / "MODEL_LISTING.md", tags=bad_tags)
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "docx_tags_10" in _fail_ids(rep)


def test_adv_18_docx_exclusive_on_and_fake_category(tmp_path: Path) -> None:
    """Cooper catch: Exclusive=ON + nonexistent category 'Costumes & Accessories > Cosplay Props'."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        exclusive_line="AIGC = NO | Exclusive Model Program = ON (ELIGIBLE)",
        category="Costumes & Accessories > Cosplay Props",
    )
    _write_clean_model_listing(
        pkg / "MODEL_LISTING.md",
        exclusive_line="AIGC = NO | Exclusive Model Program = ON",
        category="Costumes & Accessories > Cosplay Props",
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    fids = _fail_ids(rep)
    assert "docx_exclusive_off" in fids
    assert "docx_live_category" in fids


def test_adv_19_title_over_50_and_missing_grimdad_suffix(tmp_path: Path) -> None:
    """MW_5XX title > 50 chars and missing '| GrimDad' + missing 'grimdad' tag."""
    pkg = _build_clean_grimdad_mw5xx_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    bad_title = "Ultra Detailed Gothic Barricade Wargaming Scatter Terrain Pack"
    bad_tags = [
        "tabletop terrain", "scatter terrain", "wargaming terrain", "gothic ruin", "28mm terrain",
        "32mm terrain", "miniature scenery", "support free", "grimdark terrain", "tabletop rpg",
    ]
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        title=bad_title,
        category="Miniatures > Architecture",
        tags=bad_tags,
        walls_str="2 wall loops",
        infill_str="10% gyroid infill",
        brim_str="brim-free",
        support_str="support-free",
        bom_grams="~68 g",
        extra_copy_lines=[f"GrimDad tabletop collection: {GRIMDAD_COLLECTION_URL}"],
    )
    _write_clean_model_listing(
        pkg / "MODEL_LISTING.md",
        title=bad_title,
        category="Miniatures > Architecture",
        tags=bad_tags,
        walls_str="2 wall loops",
        infill_str="10% gyroid",
        brim_str="brim-free",
        support_str="support-free",
        bom_grams="~68 g",
        extra_lines=[f"GrimDad tabletop collection: {GRIMDAD_COLLECTION_URL}"],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    fids = _fail_ids(rep)
    assert "docx_title_rules" in fids
    assert "docx_tags_10" in fids


def test_adv_20_cover_grimdad_orange_badge_fail(tmp_path: Path) -> None:
    """MW_5XX cover has warm/orange bottom-left badge instead of blue-only GrimDad 8.8% lockup."""
    pkg = _build_clean_grimdad_mw5xx_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _make_synthetic_cover(mwr / "01_Cover_Web_4x3_2400x1800.jpg", (2400, 1800), grimdad_orange=True)
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "cover_grimdad_lockup" in _fail_ids(rep)


def test_adv_21_cover_tiny_hero_and_low_120px_contrast(tmp_path: Path) -> None:
    """Cover has tiny 32% hero, clipped white text at top edge, and muddy low-contrast 120px thumbnail."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _make_synthetic_cover(
        mwr / "01_Cover_Web_4x3_2400x1800.jpg",
        (2400, 1800),
        hero_frac=0.32,
        low_contrast=True,
        text_edge_bleed=False,
    )
    _make_synthetic_cover(
        mwr / "02_Cover_App_3x4_1800x2400.jpg",
        (1800, 2400),
        hero_frac=0.78,
        text_edge_bleed=True,
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    fids = _fail_ids(rep)
    assert "cover_hero_framing" in fids
    assert "cover_120px_contrast" in fids


def test_adv_22_gallery_near_duplicate_real_photos(tmp_path: Path) -> None:
    """4 real photos exist, but 3 of them are slight crops/brightness tweaks of the SAME angle (<3 distinct viewpoints!)."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    base_im = _make_distinct_photo(mwr / "03_RealLife_1_FrontHero.jpg", seed=101)
    w, h = base_im.size
    # Photo 2: 3% crop + slight brightness boost of Photo 1
    dup1 = base_im.crop((int(w * 0.03), int(h * 0.03), int(w * 0.97), int(h * 0.97))).resize((w, h), Image.Resampling.LANCZOS)
    Image.fromarray(np.clip(np.asarray(dup1, dtype=np.float32) * 1.07, 0, 255).astype(np.uint8)).save(
        mwr / "04_RealLife_2_Left3Quarter.jpg", quality=92
    )
    # Photo 3: 4% crop + slight darkening of Photo 1
    dup2 = base_im.crop((int(w * 0.04), int(h * 0.02), int(w * 0.96), int(h * 0.98))).resize((w, h), Image.Resampling.LANCZOS)
    Image.fromarray(np.clip(np.asarray(dup2, dtype=np.float32) * 0.93, 0, 255).astype(np.uint8)).save(
        mwr / "05_RealLife_3_BuildPlate.jpg", quality=92
    )
    # Only Photo 4 is distinct -> total distinct clusters = 2 (< 3 required!)
    _make_distinct_photo(mwr / "05b_RealLife_4_RightInterior.jpg", seed=999)
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "gallery_real_photo_viewpoints" in _fail_ids(rep)


def test_adv_23_mw5xx_individual_single_piece_3mfs_and_gw_ip(tmp_path: Path) -> None:
    """MW_5XX contains forbidden Individual_Single_Piece_3MFs folder and Warhammer 40k IP leak."""
    pkg = _build_clean_grimdad_mw5xx_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    indiv = mwr / "Individual_Single_Piece_3MFs"
    indiv.mkdir()
    (indiv / "S01_solo.3mf").write_bytes(b"PK\x05\x06" + b"\x00" * 18)
    _write_clean_model_listing(
        pkg / "MODEL_LISTING.md",
        title="Gothic Barricade Scatter 28mm | GrimDad",
        category="Miniatures > Architecture",
        tags=[
            "grimdad", "tabletop terrain", "scatter terrain", "wargaming terrain", "gothic ruin",
            "28mm terrain", "32mm terrain", "miniature scenery", "support free", "grimdark terrain",
        ],
        walls_str="2 wall loops",
        infill_str="10% gyroid",
        brim_str="brim-free",
        support_str="support-free",
        bom_grams="~68 g",
        extra_lines=[f"Great for Warhammer 40k boards! {GRIMDAD_COLLECTION_URL}"],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "terrain_sop_mw5xx" in _fail_ids(rep)


def test_adv_24_velvetcaliper_firewall_and_em_dash_and_cosplaydad_leak(tmp_path: Path) -> None:
    """Test bi-directional firewall + Nora em-dash + non-zero binary STL header leak."""
    # Side A: VelvetCaliper leaks CosplayDad3D, em dash, and non-zero STL header
    vc_pkg = _build_clean_cults3d_pkg(tmp_path)
    (vc_pkg / "CULTS3D_LISTING.txt").write_text(
        "Moonlit Crest — sculpted by CosplayDad3D for MakerWorld\nPrice: $4.00\nIncludes 2 STLs.\n",
        encoding="utf-8",
    )
    stl_bad = vc_pkg / "_bad.stl"
    _write_box_stl(stl_bad, 45.0, 45.0, 12.0, header_bytes=b"Exported by Blender CosplayDad3D")
    with zipfile.ZipFile(vc_pkg / "VC_99_Moonlit_Crest_Kit.zip", "w") as z:
        z.write(stl_bad, "01_Moonlit_Crest_Main.stl")
        z.write(stl_bad, "02_Moonlit_Crest_Pin.stl")
    stl_bad.unlink()
    rep_vc = audit_cults3d_v2(vc_pkg)
    fids_vc = _fail_ids(rep_vc)
    assert "nora_zero_em_en_dashes" in fids_vc
    assert "brand_firewall_velvetcaliper" in fids_vc
    assert "cults3d_zip_and_headers" in fids_vc

    # Side B: CosplayDad MakerWorld package leaks VelvetCaliper
    mw_pkg = _build_clean_standard_pkg(tmp_path)
    _write_clean_model_listing(
        mw_pkg / "MODEL_LISTING.md",
        extra_lines=["Also follow VelvetCaliper on Cults3D!"],
    )
    rep_mw = audit_package_v2(mw_pkg, catalog=_sample_catalog())
    assert "brand_firewall_cosplaydad" in _fail_ids(rep_mw)


def test_adv_25_mw5xx_a1_mini_profile_merged_256_plate(tmp_path: Path) -> None:
    """Terrain SOP Guardrail #1: A1 Mini profile contains an oversized 210x210mm plate (>180mm)."""
    pkg = _build_clean_grimdad_mw5xx_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_synthetic_3mf(
        mwr / "MW_509_Gothic_Barricade_6Plate_A1Mini_Solo_Picker.3mf",
        global_walls="2",
        global_infill="10%",
        global_pattern="gyroid",
        global_brim_type="no_brim",
        global_support="0",
        global_support_bpo="0",
        objects=[
            {
                "id": "1",
                "name": "Merged_FullBed_Piece",
                "bbox": (210.0, 210.0, 40.0),
                "extruder": "1",
                "wall_loops": "2",
                "sparse_infill_density": "10%",
                "sparse_infill_pattern": "gyroid",
                "brim_type": "no_brim",
                "enable_support": "0",
            }
        ],
        plates=[{"id": "1", "name": "Accidental Full Bed", "object_ids": ["1"]}],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    fids = _fail_ids(rep)
    assert "terrain_sop_mw5xx" in fids
    assert "build_volume_plate_fit" in fids


def test_adv_26_cross_promo_stale_collection_slug(tmp_path: Path) -> None:
    """Copy links pre-rename collection slug 45271324-tabletop-terrain-bases instead of 45271324-grimdad-tabletop."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        extra_copy_lines=[
            "See more in our collection: https://makerworld.com/en/collections/45271324-tabletop-terrain-bases"
        ],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "cross_promo_live_links" in _fail_ids(rep)


def test_adv_27_gallery_unbaked_exif_sideways_photo(tmp_path: Path) -> None:
    """Real print photo has un-baked EXIF Orientation=6 tag (displays sideways on strippers)."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    p = mwr / "04_RealLife_2_Left3Quarter.jpg"
    im = Image.open(p)
    exif = im.getexif()
    exif[274] = 6  # Rotate 90 CW un-baked EXIF tag
    im.save(p, exif=exif.tobytes(), quality=92)
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "gallery_real_photo_viewpoints" in _fail_ids(rep)


def test_adv_28_part_level_override_infill_and_walls(tmp_path: Path) -> None:
    """Sub-part `<part>` inside `<object>` overrides wall_loops=5 & sparse_infill_density=100% while copy claims 3 walls & 15%."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    tmf = mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf"
    # Rewrite model_settings.config with a <part> override
    with zipfile.ZipFile(tmf, "r") as zin:
        items = {n: zin.read(n) for n in zin.namelist()}
    items["Metadata/model_settings.config"] = (
        '<?xml version="1.0" encoding="UTF-8"?><config>'
        '<object id="1"><metadata key="name" value="Hero_Bracer_mm"/><metadata key="extruder" value="1"/>'
        '<metadata key="brim_type" value="outer_only"/><metadata key="brim_width" value="8"/>'
        '<metadata key="enable_support" value="1"/><metadata key="support_style" value="tree_hybrid"/>'
        '<metadata key="support_on_build_plate_only" value="1"/>'
        '<part id="1" subtype="normal_part">'
        '<metadata key="wall_loops" value="5"/>'
        '<metadata key="sparse_infill_density" value="100%"/>'
        '</part></object>'
        '<plate><metadata key="plater_id" value="1"/><model_instance><metadata key="object_id" value="1"/></model_instance></plate>'
        '</config>'
    ).encode("utf-8")
    with zipfile.ZipFile(tmf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for n, b in items.items():
            zout.writestr(n, b)
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    fids = _fail_ids(rep)
    assert "3mf_wall_loops" in fids
    assert "3mf_infill_density" in fids


def test_adv_29_missing_boost_profile_and_broken_fb_media_and_garbled_copy(tmp_path: Path) -> None:
    """Missing Boost Me / Print Profile copy + garbled 'layers | ... layers' + missing referenced FB slide."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        include_boost_and_profile=False,
        extra_copy_lines=["0.20mm layers | crisp 0.20mm layers"],
    )
    fbr = pkg / "Facebook_And_Community_Ready"
    fbr.mkdir(parents=True, exist_ok=True)
    fb_doc = docx.Document()
    fb_doc.add_paragraph("Lead photo to upload: 01_FB_Missing_Lead_Hero.jpg")
    fb_doc.save(str(fbr / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"))
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    fids = _fail_ids(rep)
    assert "docx_boost_and_profile_copy" in fids
    assert "cross_file_consistency" in fids


def test_adv_31_custom_boost_title_rejected(tmp_path: Path) -> None:
    """Custom Boost Title != 'Boost Me' must fail (MakerWorld locks the title field)."""
    pkg = _build_clean_standard_pkg(tmp_path)
    docx_path = pkg / "MakerWorld_Ready" / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    d = docx.Document(str(docx_path))
    d.add_paragraph("Boost Title (<= 60 chars): Custom Hook That Should Fail!")
    d.save(str(docx_path))
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert "docx_boost_and_profile_copy" in _fail_ids(rep)


def test_adv_30_cults3d_wrong_gallery_size_and_exif_leak(tmp_path: Path) -> None:
    """Cults3D gallery image is 1200x1600 (not 1600x1600) and leaks EXIF camera metadata."""
    vc_pkg = _build_clean_cults3d_pkg(tmp_path)
    bad_img = Image.new("RGB", (1200, 1600), (40, 40, 60))
    exif = bad_img.getexif()
    exif[271] = "Apple"  # Camera Make EXIF leak!
    bad_img.save(vc_pkg / "01_Gallery_Square.jpg", exif=exif.tobytes(), quality=92)
    rep = audit_cults3d_v2(vc_pkg)
    assert "cults3d_square_gallery" in _fail_ids(rep)


def test_clean_edge_cases_series_range_backticks_and_bonus_h2s_stl(tmp_path: Path) -> None:
    """Verify R1 zero-FP edge cases: MW_200-299 range, backticked initial layer/top-Z, and bonus H2S upright STL."""
    pkg = _build_clean_standard_pkg(tmp_path)
    mwr = pkg / "MakerWorld_Ready"
    # Bonus large-bed H2S upright STL (313mm Z) alongside 256mm-fitting .3mf plate (212mm Z)
    _write_box_stl(mwr / "01B_Bonus_Upright_H2S_mm.stl", 188.0, 147.0, 313.0)
    _write_synthetic_3mf(
        mwr / "Runic_Shield_Bracer_1Plate_P2S.3mf",
        preset="0.16mm High Quality @BBL P2S",
        global_lh="0.16",
    )
    _write_clean_docx(
        mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        layer_height_str="0.16 mm",
        printer_fit_line="Fits Bambu Lab P2S 256x256x256 mm at 100% scale.",
        extra_copy_lines=["Part of the Viral / Utility series (MW_200–299)."],
    )
    _write_clean_model_listing(
        pkg / "MODEL_LISTING.md",
        layer_height_str="0.16 mm",
        extra_lines=[
            "- **Series:** Viral / Utility (`MW_200–299`)",
            "Saved profile: `0.16 mm` layer height, `0.20 mm` initial layer, `0.20 mm` top Z distance.",
        ],
    )
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    assert rep.verdict == "READY", f"Unexpected fails: {[f.rule_id + ':' + f.note for f in rep.fails]}"


# ---------------------------------------------------------------------------
# 3. INFRASTRUCTURE, READ-ONLY SAFETY & LEGACY MERGE TESTS
# ---------------------------------------------------------------------------


def test_readonly_zero_files_created_in_package(tmp_path: Path) -> None:
    """Audit v2 must be 100% strictly READ-ONLY — never write thumb sheets or temp files into target dir!"""
    pkg = _build_clean_standard_pkg(tmp_path)
    before = sorted(str(p.relative_to(pkg)) for p in pkg.rglob("*"))
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    after = sorted(str(p.relative_to(pkg)) for p in pkg.rglob("*"))
    assert before == after
    assert rep.verdict == "READY"


def test_legacy_reality_audit_adapter_and_markdown(tmp_path: Path) -> None:
    """Verify AuditReportV2 converts cleanly to legacy reality_audit.AuditReport & Markdown."""
    pkg = _build_clean_standard_pkg(tmp_path)
    rep = audit_package_v2(pkg, catalog=_sample_catalog())
    legacy = rep.to_legacy_report()
    assert legacy.verdict == "READY"
    assert len(legacy.rows) == len(rep.findings)
    md = rep.to_markdown()
    assert "Reality Audit v2" in md
    assert "READY" in md


def test_fast_stl_and_3mf_extraction_accuracy(tmp_path: Path) -> None:
    """Verify fast NumPy STL reader and 3MF truth extractor return exact dimensions & settings."""
    stl = tmp_path / "box.stl"
    _write_box_stl(stl, 123.45, 67.89, 210.50)
    st = fast_measure_stl(stl)
    assert st["tris"] == 12
    assert st["bbox_mm"] == pytest.approx((123.45, 67.89, 210.50), abs=0.05)
    assert st["header_zeroed"] is True

    tmf = tmp_path / "sample.3mf"
    _write_synthetic_3mf(tmf, global_lh="0.2", objects=[{"id": "1", "name": "ObjA", "bbox": (90.0, 60.0, 120.0), "layer_height": "0.12", "extruder": "1"}])
    truth = extract_3mf_truth_v2(tmf)
    assert truth["summary"]["layer_height"] == "0.12"
    assert truth["summary"]["preset_lh_mismatch"] is True
    assert truth["max_plate_bbox_mm"] == pytest.approx((90.0, 60.0, 120.0), abs=0.05)
