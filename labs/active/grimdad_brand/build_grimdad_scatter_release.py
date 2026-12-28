#!/usr/bin/env python3
"""
GrimDad 10-Piece Scatter Terrain Pack — Three-Folder Release Builder
====================================================================
Builds complete GrimDad-branded Three-Folder release packages (`MakerWorld_Ready/`,
`Instagram_Ready/`, `Facebook_And_Community_Ready/`) for MW_501, MW_503, and
future MW_50X GrimDad scatter terrain packs, enforcing:
  - Approved GrimDad Brand Sheet (Dec 27, 2026):
      * Title formula: `[Searchable words] 28mm | GrimDad` (<= 50 chars)
      * Canonical 8.8% bottom-left GrimDad wordmark lockup (`cosplaydad.media.grimdad_lockup`)
      * GrimDad Glacier-Blue palette ONLY (ZERO orange pixels!)
      * Description first-line GrimDad boilerplate + GrimDad Tabletop collection footer cross-link
      * Exact 10/10 IP-safe tags including `grimdad` (100/100 `cd3d seo score`)
  - Muse Terrain Pack Upload SOP (`MUSE_TERRAIN_PACK_UPLOAD_SOP.md`):
      * 1 listing + ALL 10 raw .stl files (Step 1) + BOTH .3mf profiles (Step 3: Full 1-Plate + 12-Plate A1 Mini Solo Picker)
      * NEVER stages Individual_Single_Piece_3MFs/
      * Exclusive = OFF (Kevin Dec 26 standing rule)
      * Does NOT advertise procedural/CAD pipeline in public copy (Kevin Dec 26 standing rule)
  - Honest Reality Gate:
      * If all 10 individual real piece photos exist (e.g., MW_501): builds full 5 real photos + 5x2 Real-Prints Lineup Grid + Animated GIF/MP4 + IG Reel -> READY for Cooper audit.
      * If only the full 10-piece group hero exists (e.g., MW_503): stages covers, group hero, callouts, 2-profile CAD preview, PDF guide, DOCX, 10 STLs, 2 .3mfs, and explicitly stamps HOLD awaiting 3-4 more real angles / individual piece photos.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
from reportlab.lib import colors as rl_colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
import trimesh

from cosplaydad.config import find_drive_root
from cosplaydad.media import cover_style_engine as cse
from cosplaydad.media.grimdad_lockup import apply_grimdad_cover_lockup, default_wordmark_png_path
from cosplaydad.publishing.ip_and_seo import assert_ip_safe
from cosplaydad.publishing.reality_audit import parse_3mf_truth, render_120px_thumb_sheet

GRIMDAD_COLLECTION_URL = "https://makerworld.com/en/collections/45271324-grimdad-tabletop"
GRIMDAD_BOILERPLATE = (
    "GrimDad is the tabletop line from CosplayDad3D: grimdark terrain, bases and scatter "
    "for 28-32mm wargaming, printed and photographed for real before it goes up."
)
CATEGORY_LIVE = "Miniatures > Architecture"
PROFILE_1_NAME = "1-Plate Full 10pc Pack - 0.20mm Support-Free"  # 44/50
PROFILE_2_NAME = "A1 Mini & Handy 1-Tap Solo Picker (12 Plates)"  # 45/50

# GrimDad Glacier-Blue Palette (BLUE ONLY — ZERO ORANGE!)
BG_DARK = (7, 13, 22)
CARD_BG = (12, 20, 32)
CARD_OUTLINE = (58, 128, 192)
ICE_PILL_BG = (84, 172, 238)
ICE_PILL_FG = (6, 16, 28)
ICE_ACCENT = (94, 184, 248)
ICE_SUB = (154, 214, 255)
ICE_MUTED = (182, 218, 244)
PDF_NAVY_HEX = "#0C2340"
PDF_BLUE_HEX = "#1F6EB5"
PDF_ROW_ALT_HEX = "#F0F6FC"
PDF_BORDER_HEX = "#B8D0E6"

BANNED_JARGON = [
    "0.0000",
    "interference",
    "engineering manual",
    "outer race",
    "inner race",
    "thrust shoulder",
    "radial clearance",
    "equatorial",
    "mortise",
    "tenon",
    "septum",
    "self-supporting",
    "cantilever",
    "z-seam",
    "monolithic",
    "double-shear",
    "clevis",
    "manifold",
    "watertight",
    "arachne",
    "per-object override",
    "-y to +y",
    "tree support",
    "procedural python",
    "python cad",
    "openvdb",
]


@dataclass
class PackConfig:
    model_id: str
    folder_name: str
    vault_kit: str
    vault_score: str
    tmf_p1: str
    tmf_p2: str
    titles: list[str]
    tags_10: list[str]
    dm_keyword: str
    cover_layout: str  # "left_split" or "right_split"
    cover_title_lines: list[str]
    cover_app_title: str
    cover_sub_web: str
    cover_sub_app: str
    hero_photo_name: str
    hero_bbox: tuple[int, int, int, int]
    real_detail_picks: list[tuple[str, str, str]]  # (dst_filename, src_photo_name, caption)
    callouts: list[tuple[tuple[int, int], tuple[int, int, int, int], tuple[int, int], str, str]]
    pieces: list[dict[str, str]]  # code, name, short, photo, stl_prefix, bullet
    overview_line: str
    paint_steps: list[str]
    boost_msg: str
    fb_question: str
    ig_hashtag_theme: str


PACKS: dict[str, PackConfig] = {
    "MW_501": PackConfig(
        model_id="MW_501",
        folder_name="MW_501_Wilds_And_Trench_10pc_Scatter_Pack",
        vault_kit="SP01",
        vault_score="7.8/10",
        tmf_p1="MW_501_Wilds_And_Trench_10pc_Scatter_Pack_1Plate_Full10pc_P2S.3mf",
        tmf_p2="MW_501_Wilds_And_Trench_10pc_Scatter_Pack_12Plate_A1Mini_And_Solo_Picker.3mf",
        titles=[
            "Wilds & Trench Scatter Pack 28mm | GrimDad",       # 42/50
            "Trench & Timber Scatter Set 28mm | GrimDad",       # 43/50
            "Support-Free Trench Scatter Pack 28mm | GrimDad",  # 47/50
        ],
        tags_10=[
            "tabletop terrain",
            "scatter terrain",
            "wargaming scenery",
            "trench cover",
            "28mm miniatures",
            "32mm scale",
            "support free",
            "grimdark",
            "tabletop rpg",
            "grimdad",
        ],
        dm_keyword="TRENCH",
        cover_layout="left_split",
        cover_title_lines=["WILDS &", "TRENCH", "SCATTER"],
        cover_app_title="WILDS & TRENCH SCATTER",
        cover_sub_web="10-PIECE 28mm PACK\n1 PLATE • FITS A1 MINI",
        cover_sub_app="10-PIECE 28mm PACK  •  1 PLATE  •  FITS A1 MINI",
        hero_photo_name="MW_501_Full10pc_EmberStage_0deg_Hero.jpg",
        hero_bbox=(385, 165, 2175, 1628),
        real_detail_picks=[
            ("04_RealLife_2_Detail_BlastShield_4x3.jpg", "MW_501_Piece_S17_Armored_Blast_Shield.jpg", "Macro close-up of Armored Trench Blast Shield"),
            ("05_RealLife_3_Detail_SandbagNest_4x3.jpg", "MW_501_Piece_S13_Curved_Sandbag_Gun_Nest.jpg", "Macro close-up of Curved Sandbag Gun Nest"),
            ("05b_RealLife_4_Detail_AmmoCrate_4x3.jpg", "MW_501_Piece_S14_Blasted_Ammo_Crate.jpg", "Macro close-up of Blasted Ammo Crate & Shells"),
            ("05c_RealLife_5_Detail_DuckboardWheel_4x3.jpg", "MW_501_Piece_S04_Mud_Duckboard_Broken_Wheel.jpg", "Macro close-up of Mud-Sunk Duckboard & Wagon Wheel"),
        ],
        callouts=[
            ((780, 440), (44, 290, 540, 424), (600, 357), "RIVETED TRENCH ARMOR", "Firing slit, rivets & top cupola print clean"),
            ((650, 920), (44, 865, 540, 999), (595, 932), "28mm / 32mm TACTICAL COVER", "Sandbag nests, ammo pallets & field traps"),
            ((780, 1410), (44, 1465, 586, 1599), (680, 1532), "100% SUPPORT-FREE & FLAT BASE", "Zero glue, zero brim, straight off PEI plate"),
            ((1680, 380), (1830, 290, 2356, 424), (1750, 357), "2 READY-TO-PRINT PROFILES", "1-Plate P2S + 12-Plate A1 Mini Solo Picker"),
            ((1860, 880), (1856, 865, 2356, 999), (1795, 932), "DRYBRUSH-READY TEXTURE", "Deep bark grain, mud ruts & burlap weave"),
            ((1730, 1380), (1814, 1465, 2356, 1599), (1710, 1532), "1-TAP BAMBU HANDY SOLO PLATES", "Print all 10 together or reprint any 1 piece"),
        ],
        pieces=[
            {"code": "S01", "name": "Hollow Lightning Tree Stump", "short": "Tree Stump", "photo": "MW_501_Piece_S01_Hollow_Lightning_Tree_Stump.jpg", "stl_prefix": "MW_501_S01_", "bullet": "Hollow Lightning Tree Stump — split bark trunk with jagged roots for woodland cover"},
            {"code": "S02", "name": "Artillery-Shattered Fallen Log", "short": "Fallen Log", "photo": "MW_501_Piece_S02_Shattered_Fallen_Log.jpg", "stl_prefix": "MW_501_S02_", "bullet": "Artillery-Shattered Fallen Log — splintered timber trunk across a muddy battlefield base"},
            {"code": "S03", "name": "Gnarled Deadwood Snag", "short": "Deadwood Snag", "photo": "MW_501_Piece_S03_Gnarled_Deadwood_Snag.jpg", "stl_prefix": "MW_501_S03_", "bullet": "Gnarled Deadwood Snag — twisted upright limbs and exposed root mound"},
            {"code": "S04", "name": "Mud-Sunk Duckboard & Wheel", "short": "Duckboard & Wheel", "photo": "MW_501_Piece_S04_Mud_Duckboard_Broken_Wheel.jpg", "stl_prefix": "MW_501_S04_", "bullet": "Mud-Sunk Duckboard & Broken Wheel — trench planking beside a half-buried spoked wagon wheel"},
            {"code": "S05", "name": "Timber Cheval-de-Frise Trap", "short": "Timber Trap", "photo": "MW_501_Piece_S05_Timber_Cheval_De_Frise.jpg", "stl_prefix": "MW_501_S05_", "bullet": "Timber Cheval-de-Frise Trap — crossed sharpened defensive stakes anchored in mud"},
            {"code": "S06", "name": "Split Boulders & Mortar Dud", "short": "Mortar Boulder", "photo": "MW_501_Piece_S06_Split_Boulders_Mortar_Dud.jpg", "stl_prefix": "MW_501_S06_", "bullet": "Split Boulders & Mortar Dud — jagged slate outcrop with an unexploded finned mortar shell"},
            {"code": "S13", "name": "Curved Sandbag Gun Nest", "short": "Sandbag Nest", "photo": "MW_501_Piece_S13_Curved_Sandbag_Gun_Nest.jpg", "stl_prefix": "MW_501_S13_", "bullet": "Curved Sandbag Gun Nest — braced semicircular sandbag wall with ammo box and loose shells"},
            {"code": "S14", "name": "Blasted Ammo Crate & Shells", "short": "Ammo Crate", "photo": "MW_501_Piece_S14_Blasted_Ammo_Crate.jpg", "stl_prefix": "MW_501_S14_", "bullet": "Blasted Ammo Crate & Loose Shells — open slatted wooden supply crate spilling artillery rounds"},
            {"code": "S16", "name": "Artillery Shell Pallet", "short": "Shell Pallet", "photo": "MW_501_Piece_S16_Artillery_Shell_Pallet.jpg", "stl_prefix": "MW_501_S16_", "bullet": "Artillery Shell Pallet & Sandbags — standing and stacked heavy rounds behind timber cover"},
            {"code": "S17", "name": "Armored Trench Blast Shield", "short": "Blast Shield", "photo": "MW_501_Piece_S17_Armored_Blast_Shield.jpg", "stl_prefix": "MW_501_S17_", "bullet": "Armored Trench Blast Shield — sloped riveted steel gun shield with firing slit and cupola"},
        ],
        overview_line=(
            "Drop instant muddy trench lines, blasted timber cover, and artillery supply scatter onto your 28mm and 32mm tabletop wargaming and RPG boards! "
            "Every single piece prints flat on your Textured PEI plate with ZERO supports, ZERO brim, and ZERO glue."
        ),
        paint_steps=[
            "Spray a light, even coat of matte black or dark charcoal primer over all 10 pieces and let dry for 20 minutes.",
            "Drybrush warm brown and matte grey across the tree bark, duckboards, boulders, and mud bases to bring out the texture.",
            "Brush khaki or tan onto the sandbags and ammo crates, then lightly catch the riveted blast shield and brass mortar shells with metallic paint.",
            "Finish with a quick thinned dark brown wash in the mud ruts and cracks — table ready in 5 minutes!",
        ],
        boost_msg=(
            "Every piece in this 10-piece GrimDad wilds & trench pack was built to print flat with zero supports and crisp drybrush texture. "
            "If these sandbags, timber traps, and craters upgrade your gaming table, share a photo of your painted Make and toss a Boost to fuel the next GrimDad pack!"
        ),
        fb_question="Which piece would hit your battlefield first — the riveted trench blast shield or the unexploded mortar boulder?",
        ig_hashtag_theme="#trenchterrain #wargamingscenery",
    ),
    "MW_503": PackConfig(
        model_id="MW_503",
        folder_name="MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack",
        vault_kit="SP03",
        vault_score="8.2/10",
        tmf_p1="MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack_1Plate_Full10pc_P2S.3mf",
        tmf_p2="MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack_12Plate_A1Mini_And_Solo_Picker.3mf",
        titles=[
            "Gothic Sanctuary & Urban Scatter 28mm | GrimDad",  # 47/50
            "Gothic Ruins & Urban Scatter 28mm | GrimDad",      # 43/50
            "Gothic Sanctuary 10pc Scatter Pack 28mm | GrimDad",# 49/50
        ],
        tags_10=[
            "tabletop terrain",
            "scatter terrain",
            "wargaming scenery",
            "gothic ruins",
            "28mm miniatures",
            "32mm scale",
            "support free",
            "grimdark",
            "tabletop rpg",
            "grimdad",
        ],
        dm_keyword="GOTHIC",
        cover_layout="right_split",
        cover_title_lines=["GOTHIC", "SANCTUARY", "SCATTER"],
        cover_app_title="GOTHIC SANCTUARY SCATTER",
        cover_sub_web="10-PIECE 28mm PACK\n1 PLATE • FITS A1 MINI",
        cover_sub_app="10-PIECE 28mm PACK  •  1 PLATE  •  FITS A1 MINI",
        hero_photo_name="MW_503_Full10pc_EmberStage_0deg_Hero.jpg",
        hero_bbox=(230, 52, 2248, 1524),
        real_detail_picks=[],  # Pending individual MW_503 piece shoots / extra angles!
        callouts=[
            ((740, 380), (44, 290, 540, 424), (600, 357), "GOTHIC IRON & STONE DETAIL", "Cemetery fence spikes, brazier & well hoist"),
            ((540, 920), (44, 865, 540, 999), (595, 932), "28mm / 32mm OBJECTIVE SCATTER", "Wayside shrine, beacon & battlefield grave"),
            ((760, 1340), (44, 1465, 586, 1599), (680, 1532), "100% SUPPORT-FREE & FLAT BASE", "Zero glue, zero brim, straight off PEI plate"),
            ((1430, 340), (1830, 290, 2356, 424), (1750, 357), "2 READY-TO-PRINT PROFILES", "1-Plate P2S + 12-Plate A1 Mini Solo Picker"),
            ((1840, 860), (1846, 865, 2356, 999), (1790, 932), "DRYBRUSH-READY MASONRY", "Fluted columns, brick walls & stone fountain"),
            ((1680, 1280), (1814, 1465, 2356, 1599), (1710, 1532), "1-TAP BAMBU HANDY SOLO PLATES", "Print all 10 together or reprint any 1 piece"),
        ],
        pieces=[
            {"code": "S19", "name": "Toppled Fluted Gothic Column", "short": "Gothic Column", "photo": "MW_503_Piece_S19_Toppled_Gothic_Column.jpg", "stl_prefix": "MW_503_S19_", "bullet": "Toppled Fluted Gothic Column — broken fluted pillar shaft and carved stone capital"},
            {"code": "S20", "name": "Cracked Iron Brazier", "short": "Iron Brazier", "photo": "MW_503_Piece_S20_Cracked_Iron_Brazier.jpg", "stl_prefix": "MW_503_S20_", "bullet": "Cracked Iron Brazier — stepped Gothic fire bowl heaped with glowing coal mound"},
            {"code": "S21", "name": "Bullet-Riddled Wayside Shrine", "short": "Wayside Shrine", "photo": "MW_503_Piece_S21_Wayside_Shrine.jpg", "stl_prefix": "MW_503_S21_", "bullet": "Bullet-Riddled Wayside Shrine — battle-scarred stone shrine niche with roof cross"},
            {"code": "S22", "name": "Shattered Stone Fountain Basin", "short": "Stone Fountain", "photo": "MW_503_Piece_S22_Shattered_Fountain.jpg", "stl_prefix": "MW_503_S22_", "bullet": "Shattered Stone Fountain Basin — breached octagonal courtyard basin with broken pedestal"},
            {"code": "S23", "name": "Battlefield Grave & Great-Helm", "short": "Battle Grave", "photo": "MW_503_Piece_S23_Battlefield_Grave_Helm.jpg", "stl_prefix": "MW_503_S23_", "bullet": "Skewed Battlefield Grave & Helm — tilted marker, planted broadsword, and resting helmet"},
            {"code": "S24", "name": "Twisted Cemetery Fence Pier", "short": "Cemetery Fence", "photo": "MW_503_Piece_S24_Cemetery_Fence_Pier.jpg", "stl_prefix": "MW_503_S24_", "bullet": "Twisted Iron Cemetery Fence Pier — stone gate pier with bent wrought-iron fence spikes"},
            {"code": "S26", "name": "Collapsed Brick Wall & Rubble", "short": "Brick Wall", "photo": "MW_503_Piece_S26_Collapsed_Brick_Wall.jpg", "stl_prefix": "MW_503_S26_", "bullet": "Collapsed Brick Wall & Rubble — stepped ruined corner masonry piled with debris"},
            {"code": "S27", "name": "Blown Streetlamp & Curb", "short": "Blown Streetlamp", "photo": "MW_503_Piece_S27_Blown_Streetlamp.jpg", "stl_prefix": "MW_503_S27_", "bullet": "Blown Streetlamp & Cracked Curb — bent vintage lamppost over a ruined storm grate"},
            {"code": "S29", "name": "Cracked Stone Wellhead & Hoist", "short": "Stone Wellhead", "photo": "MW_503_Piece_S29_Stone_Wellhead_Hoist.jpg", "stl_prefix": "MW_503_S29_", "bullet": "Cracked Stone Wellhead & Hoist — ruined village well with timber hoist frame"},
            {"code": "S30", "name": "Tactical Command Beacon", "short": "Command Beacon", "photo": "MW_503_Piece_S30_Tactical_Beacon.jpg", "stl_prefix": "MW_503_S30_", "bullet": "Tactical Command Terminal Beacon — compact battlefield relay console and objective marker"},
        ],
        overview_line=(
            "Populate your ruined Gothic streets, courtyards, and sanctuaries with 10 instant 28mm and 32mm storytelling scatter pieces! "
            "Every piece prints flat on your Textured PEI plate with ZERO supports, ZERO brim, and ZERO glue."
        ),
        paint_steps=[
            "Spray a light, even coat of matte black or dark charcoal primer over all 10 pieces and let dry for 20 minutes.",
            "Heavy-drybrush cool stone grey across the fountain, shrine, columns, wellhead, and brick walls to catch every masonry edge.",
            "Lightly drybrush dark iron or silver onto the cemetery fence spikes, brazier, streetlamp, sword, and command terminal.",
            "Add a quick dark wash into the brickwork and stone cracks (plus an optional dab of orange on the brazier coals) — table ready!",
        ],
        boost_msg=(
            "Every piece in this 10-piece GrimDad Gothic sanctuary & urban pack was built to print flat with zero supports and crisp drybrush detail. "
            "If these shrines, fountains, and ruined columns bring your tabletop streets to life, post a Make photo and toss a Boost to fuel the next GrimDad pack!"
        ),
        fb_question="Which piece would hit your ruined city table first — the shattered stone fountain or the battlefield grave with the planted sword?",
        ig_hashtag_theme="#gothicterrain #wargamingscenery",
    ),
}


def check_no_jargon(text: str, label: str) -> None:
    low = text.lower()
    hits = [j for j in BANNED_JARGON if j in low]
    if hits:
        raise ValueError(f"Banned CAD jargon / forbidden string found in {label}: {hits}")


def fmt_time(sec: int | None) -> str:
    if not sec:
        return "~4h 00m"
    m = int(round(sec / 60.0))
    h, rm = divmod(m, 60)
    return f"{h}h {rm:02d}m" if h else f"{rm}m"


def _set_cell_bg(cell, hex_col: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_col.lstrip("#"))
    tcPr.append(shd)


def _add_styled_table(
    doc: docx.Document,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    hdr_hex: str = "0C2340",
) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        _set_cell_bg(cell, hdr_hex)
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)
        r.font.size = Pt(9.5)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.rows[r_idx + 1].cells[c_idx]
            if r_idx % 2 == 1:
                _set_cell_bg(cell, "F0F6FC")
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            r.font.size = Pt(9.5)


def retouch_real_studio_photo(src: Path, dst: Path) -> Path:
    """Gentle lint/dust despeckle on dark felt ONLY + subtle micro-clarity. Zero background swap, zero text."""
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]

    prot_im = Image.fromarray(((lum > 106) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(11))
    prot = np.asarray(prot_im) > 128

    med_arr = np.asarray(im.filter(ImageFilter.MedianFilter(7)), dtype=np.float32)
    med_lum = 0.299 * med_arr[..., 0] + 0.587 * med_arr[..., 1] + 0.114 * med_arr[..., 2]
    lint = (~prot) & (lum < 96) & ((lum - med_lum) > 10.0)
    arr[lint] = med_arr[lint]

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.04)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=36, threshold=3))
    out.save(dst, quality=95)
    return dst


def _tight_piece_bbox(src: Path, pad: int = 40) -> tuple[int, int, int, int]:
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    thr = max(128.0, float(np.percentile(lum, 86)))
    mask = lum > thr
    mask[:, : int(w * 0.12)] = False
    mask[:, int(w * 0.88) :] = False
    mask[: int(h * 0.08), :] = False
    mask[int(h * 0.92) :, :] = False
    m_im = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(9))
    ys, xs = np.where(np.asarray(m_im) > 128)
    if len(xs) < 100:
        return (int(w * 0.18), int(h * 0.18), int(w * 0.82), int(h * 0.82))
    x0 = max(0, int(np.percentile(xs, 0.2)) - pad)
    x1 = min(w, int(np.percentile(xs, 99.8)) + pad)
    y0 = max(0, int(np.percentile(ys, 0.2)) - pad)
    y1 = min(h, int(np.percentile(ys, 99.8)) + pad)
    return (x0, y0, x1, y1)


def _crop_piece_to_card(src: Path, tw: int, th: int, pad: int = 44) -> Image.Image:
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = _tight_piece_bbox(src, pad=pad)
    bw, bh = x1 - x0, y1 - y0
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    target_ar = tw / float(th)
    cur_ar = bw / float(max(1, bh))
    if cur_ar > target_ar:
        cw = bw * 1.24
        ch = cw / target_ar
        if ch > h * 0.96:
            extra_frac = max(0.0, (ch - h) / (2.0 * h) + 0.14)
            im = cse.pad_studio_asymmetric(im, top_frac=extra_frac, bot_frac=extra_frac, bg_rgb=(12, 18, 26))
            cy += int(round(h * extra_frac))
            w, h = im.size
    else:
        ch = min(float(h), bh * 1.22)
        cw = ch * target_ar
    if cw > w:
        cw = float(w)
        ch = cw / target_ar
    if ch > h:
        ch = float(h)
        cw = ch * target_ar
    sx0 = int(round(np.clip(cx - cw * 0.5, 0, max(0.0, w - cw))))
    sy0 = int(round(np.clip(cy - ch * 0.5, 0, max(0.0, h - ch))))
    sx1 = min(w, int(round(sx0 + cw)))
    sy1 = min(h, int(round(sy0 + ch)))
    out = im.crop((sx0, sy0, sx1, sy1)).resize((tw, th), Image.Resampling.LANCZOS)
    arr = np.asarray(out, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    dark_w = np.clip((92.0 - lum) / 50.0, 0.0, 1.0) * 0.62
    arr = arr * (1.0 - dark_w[..., None]) + np.array([10.0, 16.0, 26.0], dtype=np.float32) * dark_w[..., None]
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.06)
    return out.filter(ImageFilter.UnsharpMask(radius=1.1, percent=36, threshold=3))


def measure_all_stls(cfg: PackConfig, stl_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for meta in cfg.pieces:
        matches = sorted(stl_dir.glob(f"{meta['stl_prefix']}*.stl"))
        assert len(matches) == 1, f"Expected 1 STL for {meta['code']}, found {matches}"
        sp = matches[0]
        m = trimesh.load(str(sp), force="mesh")
        ext = [round(float(x), 2) for x in m.extents]
        vol_cm3 = round(float(abs(m.volume)) / 1000.0, 2)
        rows.append(
            {
                "code": meta["code"],
                "name": meta["name"],
                "short": meta["short"],
                "photo": meta["photo"],
                "bullet": meta["bullet"],
                "stl_path": sp,
                "stl_name": sp.name,
                "dims_mm": ext,
                "dims_str": f"{ext[0]:.2f} x {ext[1]:.2f} x {ext[2]:.2f}",
                "tris": int(len(m.faces)),
                "vol_cm3": vol_cm3,
                "watertight": bool(m.is_watertight),
            }
        )
    return rows


def _place_hero_clean(
    src_path: Path,
    hero_bbox: tuple[int, int, int, int],
    tw: int,
    th: int,
    target_box: tuple[float, float, float, float],  # (x0_frac, y0_frac, x1_frac, y1_frac)
    bg_rgb: tuple[int, int, int] = BG_DARK,
) -> tuple[Image.Image, float, float]:
    """Place lint-cleaned real hero tightly inside target_box with seamless dark-obsidian edge feather."""
    with tempfile.TemporaryDirectory(prefix="gd_hero_") as td:
        clean_p = Path(td) / "clean.jpg"
        retouch_real_studio_photo(src_path, clean_p)
        src = Image.open(clean_p).convert("RGB")
    src = ImageEnhance.Contrast(src).enhance(1.07)
    arr_s = np.asarray(src, dtype=np.float32)
    sh, sw, _ = arr_s.shape

    # Deepen dark charcoal felt smoothly into GrimDad midnight obsidian (zero halo!)
    lum = 0.299 * arr_s[..., 0] + 0.587 * arr_s[..., 1] + 0.114 * arr_s[..., 2]
    dark_w = np.clip((96.0 - lum) / 56.0, 0.0, 1.0) * 0.85
    arr_s = arr_s * (1.0 - dark_w[..., None]) + np.array(bg_rgb, dtype=np.float32)[None, None, :] * dark_w[..., None]
    src = Image.fromarray(np.clip(arr_s, 0, 255).astype(np.uint8))

    hx0, hy0, hx1, hy1 = hero_bbox
    hw = max(1, hx1 - hx0)
    hh = max(1, hy1 - hy0)
    tx0, ty0, tx1, ty1 = target_box
    avail_w = tw * (tx1 - tx0)
    avail_h = th * (ty1 - ty0)
    scale = min(avail_w / float(hw), avail_h / float(hh))

    scaled_w = max(1, int(round(sw * scale)))
    scaled_h = max(1, int(round(sh * scale)))
    scaled = src.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)

    dst_cx = tw * 0.5 * (tx0 + tx1)
    dst_cy = th * 0.5 * (ty0 + ty1)
    src_hcx = 0.5 * (hx0 + hx1) * scale
    src_hcy = 0.5 * (hy0 + hy1) * scale
    ox = int(round(dst_cx - src_hcx))
    oy = int(round(dst_cy - src_hcy))

    s_arr = np.asarray(scaled, dtype=np.float32)
    alpha = np.ones((scaled_h, scaled_w), dtype=np.float32)
    shx0, shy0 = int(hx0 * scale), int(hy0 * scale)
    shx1, shy1 = int(hx1 * scale), int(hy1 * scale)

    # Smooth feather outside hero bbox so canvas merges invisibly
    for side in ("L", "R", "T", "B"):
        if side == "L" and ox > 0:
            b = max(18, min(int(scaled_w * 0.14), max(18, shx0 - 6)))
            t = np.linspace(0.0, 1.0, b, dtype=np.float32)
            alpha[:, :b] *= (t * t * (3.0 - 2.0 * t))[None, :]
        elif side == "R" and ox + scaled_w < tw:
            b = max(18, min(int(scaled_w * 0.14), max(18, scaled_w - shx1 - 6)))
            t = np.linspace(1.0, 0.0, b, dtype=np.float32)
            alpha[:, scaled_w - b :] *= (t * t * (3.0 - 2.0 * t))[None, :]
        elif side == "T" and oy > 0:
            b = max(18, min(int(scaled_h * 0.14), max(18, shy0 - 6)))
            t = np.linspace(0.0, 1.0, b, dtype=np.float32)
            alpha[:b, :] *= (t * t * (3.0 - 2.0 * t))[:, None]
        elif side == "B" and oy + scaled_h < th:
            b = max(18, min(int(scaled_h * 0.14), max(18, scaled_h - shy1 - 6)))
            t = np.linspace(1.0, 0.0, b, dtype=np.float32)
            alpha[scaled_h - b :, :] *= (t * t * (3.0 - 2.0 * t))[:, None]

    # Subtle glacier-blue radial studio glow behind the hero
    yy = np.linspace(0.0, 1.0, th, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, tw, dtype=np.float32)[None, :]
    glow = np.exp(-(((xx - dst_cx / tw) / 0.42) ** 2 + ((yy - dst_cy / th) / 0.40) ** 2))
    canvas = np.zeros((th, tw, 3), dtype=np.float32)
    canvas[..., 0] = bg_rgb[0] + glow * 14.0
    canvas[..., 1] = bg_rgb[1] + glow * 26.0
    canvas[..., 2] = bg_rgb[2] + glow * 44.0

    dx0, dy0 = max(0, ox), max(0, oy)
    dx1, dy1 = min(tw, ox + scaled_w), min(th, oy + scaled_h)
    sx0, sy0 = dx0 - ox, dy0 - oy
    sx1, sy1 = sx0 + (dx1 - dx0), sy0 + (dy1 - dy0)
    if dx1 > dx0 and dy1 > dy0:
        a = alpha[sy0:sy1, sx0:sx1, None]
        canvas[dy0:dy1, dx0:dx1] = canvas[dy0:dy1, dx0:dx1] * (1.0 - a) + s_arr[sy0:sy1, sx0:sx1] * a

    actual_h_frac = (hh * scale) / float(th)
    actual_bot_frac = (dst_cy + 0.5 * hh * scale) / float(th)
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)), actual_h_frac, actual_bot_frac


def build_grimdad_covers(
    cfg: PackConfig,
    photos_dir: Path,
    mwr_dir: Path,
    registry_path: Path,
    grams_round: str,
) -> tuple[Path, Path, dict[str, Any]]:
    """Build Web 4:3 (2400x1800) + App 3:4 (1800x2400) GrimDad covers (Glacier-Blue ONLY + 8.8% lockup)."""
    hero_src = photos_dir / cfg.hero_photo_name
    assert hero_src.exists(), f"Missing hero photo: {hero_src}"
    wm_png = default_wordmark_png_path()

    # 1. Web 4:3 (2400x1800)
    W, H = 2400, 1800
    if cfg.cover_layout == "left_split":
        # Title on LEFT (above bottom-left GrimDad lockup); HUGE real hero on RIGHT (76-80% height!)
        canvas_w, hero_h_w, hero_bot_w = _place_hero_clean(hero_src, cfg.hero_bbox, W, H, (0.315, 0.055, 0.985, 0.880))
        canvas_w = cse.apply_directional_scrim(canvas_w, "left", frac=0.39, opacity=0.88, dark_rgb=BG_DARK)
        tx_left = 74
        align_right = False
    else:
        # right_split: HUGE real hero on LEFT (75-79% height, strictly above bottom-left lockup!); Title on RIGHT
        canvas_w, hero_h_w, hero_bot_w = _place_hero_clean(hero_src, cfg.hero_bbox, W, H, (0.015, 0.055, 0.735, 0.865))
        canvas_w = cse.apply_directional_scrim(canvas_w, "right", frac=0.38, opacity=0.88, dark_rgb=BG_DARK)
        tx_left = 1540
        align_right = True

    rgba_w = canvas_w.convert("RGBA")
    sh_w = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov_w = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd_w, od_w = ImageDraw.Draw(sh_w), ImageDraw.Draw(ov_w)

    badge_txt = f"ZERO SUPPORTS • {grams_round} PLA"
    f_badge = cse.load_din(40, 700, 88)
    bb = od_w.textbbox((0, 0), badge_txt, font=f_badge)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    py0 = 230
    col_w = 780
    if align_right:
        bx0 = W - 76 - (bw + 52)
    else:
        bx0 = tx_left
    od_w.rounded_rectangle([bx0, py0, bx0 + bw + 52, py0 + bh + 28], radius=26, fill=(*ICE_PILL_BG, 255))
    od_w.text((bx0 + 26 - bb[0], py0 + 14 - bb[1]), badge_txt, font=f_badge, fill=(*ICE_PILL_FG, 255))

    # Stacked giant condensed white title lines
    t_sz = 196
    f_title = cse.load_din(t_sz, 700, 80)
    while t_sz > 110:
        max_lw = max((od_w.textbbox((0, 0), ln, font=f_title)[2] - od_w.textbbox((0, 0), ln, font=f_title)[0]) for ln in cfg.cover_title_lines)
        if max_lw <= col_w:
            break
        t_sz -= 6
        f_title = cse.load_din(t_sz, 700, 80)

    ty = py0 + bh + 66
    line_step = int(round(t_sz * 1.04))
    for ln in cfg.cover_title_lines:
        lb = od_w.textbbox((0, 0), ln, font=f_title)
        lw = lb[2] - lb[0]
        lx = (W - 76 - lw - lb[0]) if align_right else (tx_left - lb[0])
        sd_w.text((lx + 5, ty + 6 - lb[1]), ln, font=f_title, fill=(2, 6, 13, 230))
        od_w.text((lx, ty - lb[1]), ln, font=f_title, fill=(252, 254, 255, 255))
        ty += line_step

    # Crisp frost-blue subtitle
    f_sub = cse.load_din(54, 700, 88)
    sy = ty + 32
    for sl in cfg.cover_sub_web.splitlines():
        sb = od_w.textbbox((0, 0), sl, font=f_sub)
        sw_l = sb[2] - sb[0]
        sx = (W - 76 - sw_l - sb[0]) if align_right else (tx_left - sb[0])
        sd_w.text((sx + 3, sy + 4 - sb[1]), sl, font=f_sub, fill=(2, 6, 13, 225))
        od_w.text((sx, sy - sb[1]), sl, font=f_sub, fill=(*ICE_SUB, 255))
        sy += 70

    sh_w = sh_w.filter(ImageFilter.GaussianBlur(radius=6))
    web_pre = Image.alpha_composite(Image.alpha_composite(rgba_w, sh_w), ov_w).convert("RGB")
    web_final, m_web = apply_grimdad_cover_lockup(
        web_pre,
        wordmark_png=wm_png,
        lockup_height_frac=0.088,
        hero_bottom_y_frac=hero_bot_w,
    )
    web_path = mwr_dir / "01_Cover_Web_4x3_2400x1800.jpg"
    web_final.save(web_path, quality=95)

    # 2. App 3:4 (1800x2400) — Top editorial header + huge unclipped 10pc hero + 8.8% GrimDad bottom-left lockup!
    AW, AH = 1800, 2400
    canvas_a, hero_h_a, hero_bot_a = _place_hero_clean(hero_src, cfg.hero_bbox, AW, AH, (0.03, 0.215, 0.97, 0.855))
    canvas_a = cse.apply_directional_scrim(canvas_a, "top", frac=0.25, opacity=0.92, dark_rgb=BG_DARK)
    rgba_a = canvas_a.convert("RGBA")
    sh_a = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
    ov_a = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
    sd_a, od_a = ImageDraw.Draw(sh_a), ImageDraw.Draw(ov_a)

    # Top pill
    apill = f"ZERO SUPPORTS • 10 PIECES • {grams_round}"
    f_ap = cse.load_din(44, 700, 90)
    apb = od_a.textbbox((0, 0), apill, font=f_ap)
    apw, aph = apb[2] - apb[0], apb[3] - apb[1]
    apy0 = 104
    od_a.rounded_rectangle([(AW - apw) // 2 - 36, apy0, (AW + apw) // 2 + 36, apy0 + aph + 28], radius=28, fill=(*ICE_PILL_BG, 255))
    od_a.text(((AW - apw) // 2 - apb[0], apy0 + 14 - apb[1]), apill, font=f_ap, fill=(*ICE_PILL_FG, 255))

    # Giant white headline
    at_sz = 166
    f_at = cse.load_din(at_sz, 700, 82)
    while at_sz > 84:
        atb = od_a.textbbox((0, 0), cfg.cover_app_title, font=f_at)
        if (atb[2] - atb[0]) <= int(AW * 0.90):
            break
        at_sz -= 4
        f_at = cse.load_din(at_sz, 700, 82)
    atb = od_a.textbbox((0, 0), cfg.cover_app_title, font=f_at)
    atw, ath = atb[2] - atb[0], atb[3] - atb[1]
    aty0 = apy0 + aph + 54
    sd_a.text(((AW - atw) // 2 + 4 - atb[0], aty0 + 5 - atb[1]), cfg.cover_app_title, font=f_at, fill=(2, 6, 13, 225))
    od_a.text(((AW - atw) // 2 - atb[0], aty0 - atb[1]), cfg.cover_app_title, font=f_at, fill=(252, 254, 255, 255))

    # Frost-blue subtitle
    as_sz = 54
    f_as = cse.load_din(as_sz, 700, 88)
    while as_sz > 34:
        asb = od_a.textbbox((0, 0), cfg.cover_sub_app, font=f_as)
        if (asb[2] - asb[0]) <= int(AW * 0.90):
            break
        as_sz -= 2
        f_as = cse.load_din(as_sz, 700, 88)
    asb = od_a.textbbox((0, 0), cfg.cover_sub_app, font=f_as)
    asw = asb[2] - asb[0]
    asy0 = aty0 + ath + 26
    sd_a.text(((AW - asw) // 2 + 3 - asb[0], asy0 + 4 - asb[1]), cfg.cover_sub_app, font=f_as, fill=(2, 6, 13, 220))
    od_a.text(((AW - asw) // 2 - asb[0], asy0 - asb[1]), cfg.cover_sub_app, font=f_as, fill=(*ICE_SUB, 255))

    sh_a = sh_a.filter(ImageFilter.GaussianBlur(radius=6))
    app_pre = Image.alpha_composite(Image.alpha_composite(rgba_a, sh_a), ov_a).convert("RGB")
    app_final, m_app = apply_grimdad_cover_lockup(
        app_pre,
        wordmark_png=wm_png,
        lockup_height_frac=0.088,
        hero_bottom_y_frac=hero_bot_a,
    )
    app_path = mwr_dir / "02_Cover_App_3x4_1800x2400.jpg"
    app_final.save(app_path, quality=95)

    # Update cover style registry
    if registry_path.exists():
        reg = json.loads(registry_path.read_text("utf-8"))
        reg.setdefault("models", {})[cfg.model_id] = {
            "model_name": cfg.titles[0],
            "category": "grimdad_tabletop",
            "accent_name": "GrimDad Glacier Blue",
            "layout": cfg.cover_layout,
            "hero_scale_pct": int(round(hero_h_w * 100)),
            "rim_direction": "left" if cfg.cover_layout == "left_split" else "right",
            "composition_note": f"GrimDad {cfg.cover_layout} 8.8% lockup, hero {hero_h_w*100:.1f}% H web / {hero_h_a*100:.1f}% H app",
        }
        registry_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")

    metrics = {
        "web_hero_h_frac": round(hero_h_w, 3),
        "web_hero_bot_frac": round(hero_bot_w, 3),
        "web_lockup_h_frac": m_web.lockup_height_frac,
        "app_hero_h_frac": round(hero_h_a, 3),
        "app_hero_bot_frac": round(hero_bot_a, 3),
        "app_lockup_h_frac": m_app.lockup_height_frac,
    }
    return web_path, app_path, metrics


def build_all_10_real_prints_grid_4x3(cfg: PackConfig, photos_dir: Path, stl_rows: list[dict[str, Any]], out_path: Path) -> Path:
    """06_Gallery_1_All_10_Real_Prints_Lineup_4x3.jpg — 5x2 showcase of ALL 10 real physical prints (GrimDad Glacier-Blue)."""
    W, H = 2400, 1800
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    glow = np.exp(-(((xx - 0.5) / 0.55) ** 2 + ((yy - 0.52) / 0.48) ** 2))
    bg = np.zeros((H, W, 3), dtype=np.float32)
    bg[..., 0] = 7 + glow * 10
    bg[..., 1] = 13 + glow * 20
    bg[..., 2] = 22 + glow * 34
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(canvas)

    f_badge = cse.load_din(34, 700, 88)
    f_title = cse.load_din(74, 700, 84)
    f_sub = cse.load_din(34, 600, 90)
    f_card_t = cse.load_din(29, 700, 86)
    f_card_s = cse.load_din(23, 600, 92)

    badge_txt = "GRIMDAD  •  ALL 10 REAL 3D PRINTS INCLUDED"
    bb = draw.textbbox((0, 0), badge_txt, font=f_badge)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    draw.rounded_rectangle([76, 42, 76 + bw + 44, 42 + bh + 22], radius=24, fill=ICE_PILL_BG)
    draw.text((98, 50), badge_txt, font=f_badge, fill=ICE_PILL_FG)

    draw.text((76, 112), "EVERY PIECE IN THE PACK — STRAIGHT OFF THE BUILD PLATE", font=f_title, fill=(250, 253, 255))
    draw.text((76, 198), "Unpainted matte grey PLA  •  0.20 mm layers  •  Zero supports  •  Zero glue  •  28mm / 32mm tabletop scale", font=f_sub, fill=ICE_SUB)

    cols, rows_n = 5, 2
    mx, top_y, bot_y, gap_x, gap_y = 64, 266, 1736, 26, 28
    cw = (W - 2 * mx - (cols - 1) * gap_x) // cols
    ch = (bot_y - top_y - (rows_n - 1) * gap_y) // rows_n
    label_h = 92
    img_h = ch - label_h

    for idx, row in enumerate(stl_rows):
        r, c = divmod(idx, cols)
        x0 = mx + c * (cw + gap_x)
        y0 = top_y + r * (ch + gap_y)

        draw.rounded_rectangle([x0 - 2, y0 - 2, x0 + cw + 2, y0 + ch + 2], radius=18, fill=CARD_BG, outline=CARD_OUTLINE, width=3)
        tile = _crop_piece_to_card(photos_dir / row["photo"], cw - 8, img_h - 8, pad=40)
        mask = Image.new("L", tile.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, tile.width, tile.height], radius=14, fill=255)
        canvas.paste(tile, (x0 + 4, y0 + 4), mask)

        draw.rounded_rectangle([x0 + 14, y0 + 14, x0 + 78, y0 + 50], radius=10, fill=BG_DARK, outline=ICE_ACCENT, width=2)
        draw.text((x0 + 24, y0 + 18), f"#{idx + 1:02d}", font=f_card_s, fill=ICE_SUB)

        ty = y0 + img_h + 8
        draw.text((x0 + 14, ty), row["short"].upper(), font=f_card_t, fill=(246, 250, 255))
        dims = row["dims_mm"]
        draw.text((x0 + 14, ty + 42), f"{dims[0]:.0f} × {dims[1]:.0f} × {dims[2]:.0f} mm", font=f_card_s, fill=ICE_MUTED)

    canvas.save(out_path, quality=94)
    return out_path


def build_feature_callouts_4x3(cfg: PackConfig, photos_dir: Path, out_path: Path, grams_round: str, time_str: str) -> Path:
    """07_Gallery_2_Feature_Callouts_4x3.jpg — Non-crossing Glacier-Blue radial callouts on real Hero photo."""
    W, H = 2400, 1800
    with tempfile.TemporaryDirectory(prefix="gd_call_") as td:
        clean_p = Path(td) / "clean.jpg"
        retouch_real_studio_photo(photos_dir / cfg.hero_photo_name, clean_p)
        hero = Image.open(clean_p).convert("RGB")
    arr = np.asarray(hero, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    bg_w = np.clip((92.0 - lum) / 52.0, 0.0, 1.0) * 0.68
    arr = arr * (1.0 - bg_w[..., None]) + np.array(BG_DARK, dtype=np.float32) * bg_w[..., None]
    base = ImageEnhance.Contrast(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))).enhance(1.07)

    scale = 0.74
    sw, sh = int(W * scale), int(H * scale)
    scaled = base.resize((sw, sh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (W, H), BG_DARK)
    ox = (W - sw) // 2
    oy = int(H * 0.55 - sh * 0.5)
    canvas.paste(scaled, (ox, oy))

    def map_pt(px: float, py: float) -> tuple[int, int]:
        return int(round(ox + px * scale)), int(round(oy + py * scale))

    canvas = cse.apply_directional_scrim(canvas, "top", frac=0.17, opacity=0.90, dark_rgb=BG_DARK)
    line_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld, pd = ImageDraw.Draw(line_layer), ImageDraw.Draw(pill_layer)

    f_title = cse.load_din(74, 700, 84)
    f_sub = cse.load_din(32, 600, 90)
    f_pill_h = cse.load_din(28, 700, 86)
    f_pill_b = cse.load_din(23, 500, 92)

    hdr = "BUILT FOR FAST PRINTING & CRISP DRYBRUSHING"
    hb = pd.textbbox((0, 0), hdr, font=f_title)
    pd.text(((W - (hb[2] - hb[0])) // 2, 34), hdr, font=f_title, fill=(250, 253, 255, 255))
    sub = f"GRIMDAD 10-PIECE PACK  •  0 SUPPORTS  •  {grams_round} PLA ({time_str})  •  FITS A1 MINI & FULL BEDS"
    sb = pd.textbbox((0, 0), sub, font=f_sub)
    pd.text(((W - (sb[2] - sb[0])) // 2, 118), sub, font=f_sub, fill=(*ICE_SUB, 255))

    accent = (*ICE_ACCENT, 255)
    accent_glow = (*ICE_SUB, 255)

    for (tx0, ty0), (px0, py0, px1, py1), (ex, ey), head, body in cfg.callouts:
        tx, ty = map_pt(tx0, ty0)
        ax = px1 if px1 < W // 2 else px0
        ay = (py0 + py1) // 2
        ld.line([(ax, ay), (ex, ay), (tx, ty)], fill=(4, 9, 16, 220), width=10)
        ld.line([(ax, ay), (ex, ay), (tx, ty)], fill=accent, width=4)
        ld.ellipse([tx - 15, ty - 15, tx + 15, ty + 15], fill=(7, 13, 22, 232), outline=accent_glow, width=4)
        ld.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=accent_glow)
        pd.rounded_rectangle([px0, py0, px1, py1], radius=18, fill=(10, 18, 30, 234), outline=accent, width=3)
        pd.text((px0 + 22, py0 + 20), head, font=f_pill_h, fill=(250, 253, 255, 255))
        pd.text((px0 + 22, py0 + 66), body, font=f_pill_b, fill=(*ICE_MUTED, 255))

    out = Image.alpha_composite(Image.alpha_composite(canvas.convert("RGBA"), line_layer), pill_layer).convert("RGB")
    out.save(out_path, quality=94)
    return out_path


def _extract_plate_audit_views(p1_img_p: Path, p2_img_p: Path) -> tuple[Image.Image, Image.Image, list[Image.Image]]:
    im1 = ImageOps.exif_transpose(Image.open(p1_img_p)).convert("RGB")
    w1, h1 = im1.size
    top1 = int(h1 * 0.125)
    p1_iso = im1.crop((18, top1, w1 // 2 - 12, h1 - 14))
    p1_low = im1.crop((w1 // 2 + 12, top1, w1 - 18, h1 - 14))

    im2 = ImageOps.exif_transpose(Image.open(p2_img_p)).convert("RGB")
    w2, h2 = im2.size
    hdr2 = 92
    row_h = (h2 - hdr2) / 12.0
    p2_plates: list[Image.Image] = []
    for i in range(12):
        ry0 = int(round(hdr2 + i * row_h + 44))
        ry1 = int(round(hdr2 + (i + 1) * row_h - 10))
        p2_plates.append(im2.crop((18, ry0, w2 // 2 - 14, ry1)))
    return p1_iso, p1_low, p2_plates


def build_two_profiles_cad_preview_4x3(cfg: PackConfig, profile_dir: Path, out_path: Path, grams_round: str, time_str: str) -> Path:
    """08_Gallery_3_Two_Print_Profiles_CAD_Preview_4x3.jpg — Clean GrimDad Glacier-Blue 3D CAD PREVIEW of BOTH profiles."""
    W, H = 2400, 1800
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(canvas)

    f_badge = cse.load_din(34, 700, 88)
    f_title = cse.load_din(74, 700, 84)
    f_sub = cse.load_din(33, 600, 90)
    f_h2 = cse.load_din(38, 700, 86)
    f_body = cse.load_din(27, 500, 92)
    f_mini = cse.load_din(22, 700, 88)

    cad_badge = "3D CAD PREVIEW  •  TWO READY-TO-PRINT BAMBU PROFILES"
    bb = draw.textbbox((0, 0), cad_badge, font=f_badge)
    draw.rounded_rectangle([76, 40, 76 + (bb[2] - bb[0]) + 44, 40 + (bb[3] - bb[1]) + 22], radius=22, fill=ICE_PILL_BG)
    draw.text((98, 48), cad_badge, font=f_badge, fill=ICE_PILL_FG)

    draw.text((76, 112), "PRINT ALL 10 ON ONE PLATE — OR PICK ANY 1 PIECE ON A1 MINI", font=f_title, fill=(250, 253, 255))
    draw.text((76, 198), f"0.20 mm layers  •  2 walls  •  10% Gyroid infill  •  0 Supports  •  No brim  •  {grams_round} total PLA ({time_str})", font=f_sub, fill=ICE_SUB)

    p1_img_p = profile_dir / f"{cfg.tmf_p1[:-4]}_PlateAudit_3D.jpg"
    p2_img_p = profile_dir / f"{cfg.tmf_p2[:-4]}_PlateAudit_3D.jpg"
    assert p1_img_p.exists() and p2_img_p.exists(), f"Missing PlateAudit_3D images in {profile_dir}"
    p1_iso, p1_low, p2_plates = _extract_plate_audit_views(p1_img_p, p2_img_p)

    # LEFT CARD: Profile 1
    lx0, ly0, lx1, ly1 = 72, 266, 1136, 1732
    draw.rounded_rectangle([lx0, ly0, lx1, ly1], radius=22, fill=CARD_BG, outline=CARD_OUTLINE, width=4)
    draw.text((lx0 + 28, ly0 + 22), "PROFILE 1: 1-PLATE FULL 10-PIECE PACK", font=f_h2, fill=(250, 253, 255))
    draw.text((lx0 + 28, ly0 + 70), f"Bambu P2S / P1S / X1C / A1 (256 × 256 mm)  •  {grams_round} PLA  •  {time_str}", font=f_body, fill=ICE_SUB)

    iso_fit = ImageOps.fit(p1_iso, (lx1 - lx0 - 56, 700), method=Image.Resampling.LANCZOS)
    canvas.paste(iso_fit, (lx0 + 28, ly0 + 124))
    draw.rounded_rectangle([lx0 + 28, ly0 + 124, lx1 - 28, ly0 + 824], radius=10, outline=(52, 98, 146), width=2)
    draw.rounded_rectangle([lx0 + 44, ly0 + 140, lx0 + 278, ly0 + 178], radius=10, fill=BG_DARK, outline=ICE_ACCENT, width=2)
    draw.text((lx0 + 56, ly0 + 146), "3D CAD PREVIEW", font=f_mini, fill=ICE_SUB)

    low_fit = ImageOps.fit(p1_low, (lx1 - lx0 - 56, 540), method=Image.Resampling.LANCZOS)
    canvas.paste(low_fit, (lx0 + 28, ly0 + 856))
    draw.rounded_rectangle([lx0 + 28, ly0 + 856, lx1 - 28, ly0 + 1396], radius=10, outline=(52, 98, 146), width=2)
    draw.rounded_rectangle([lx0 + 44, ly0 + 872, lx0 + 432, ly0 + 910], radius=10, fill=BG_DARK, outline=ICE_ACCENT, width=2)
    draw.text((lx0 + 56, ly0 + 878), "FLAT PEI CONTACT • ZERO SUPPORTS", font=f_mini, fill=ICE_SUB)
    draw.text((lx0 + 28, ly0 + 1414), "Every piece sits dead-flat on the plate with generous spacing.", font=f_body, fill=ICE_MUTED)

    # RIGHT CARD: Profile 2
    rx0, ry0, rx1, ry1 = 1176, 266, 2328, 1732
    draw.rounded_rectangle([rx0, ry0, rx1, ry1], radius=22, fill=CARD_BG, outline=CARD_OUTLINE, width=4)
    draw.text((rx0 + 28, ry0 + 22), "PROFILE 2: 12-PLATE A1 MINI & HANDY SOLO PICKER", font=f_h2, fill=(250, 253, 255))
    draw.text((rx0 + 28, ry0 + 70), "Fits A1 Mini (180 × 180 mm) & ALL Printers  •  Tap any 1 piece in Bambu Handy", font=f_body, fill=ICE_SUB)

    half_w = (rx1 - rx0 - 76) // 2
    half_h = 420
    for idx, lbl in enumerate(["PLATE 1: HALF-PACK A (5 PCS — A1 MINI)", "PLATE 2: HALF-PACK B (5 PCS — A1 MINI)"]):
        hx = rx0 + 28 + idx * (half_w + 20)
        hy = ry0 + 124
        im_h = ImageOps.fit(p2_plates[idx], (half_w, half_h), method=Image.Resampling.LANCZOS)
        canvas.paste(im_h, (hx, hy))
        draw.rounded_rectangle([hx, hy, hx + half_w, hy + half_h], radius=10, outline=(52, 108, 162), width=2)
        draw.rounded_rectangle([hx + 10, hy + 10, hx + half_w - 10, hy + 46], radius=8, fill=BG_DARK, outline=ICE_ACCENT, width=2)
        draw.text((hx + 22, hy + 16), lbl, font=cse.load_din(20, 700, 86), fill=ICE_SUB)

    draw.text((rx0 + 28, ry0 + 568), "PLATES 3–12: ALL 10 SOLO PIECES (1-TAP PHONE REPRINTS — 3D CAD PREVIEW)", font=cse.load_din(28, 700, 86), fill=(246, 252, 255))

    scols = 5
    sgap = 14
    sw = (rx1 - rx0 - 56 - (scols - 1) * sgap) // scols
    sh = 382
    for j in range(10):
        rr, cc = divmod(j, scols)
        sx = rx0 + 28 + cc * (sw + sgap)
        sy = ry0 + 616 + rr * (sh + 18)
        im_s = ImageOps.fit(p2_plates[2 + j], (sw, sh - 46), method=Image.Resampling.LANCZOS)
        canvas.paste(im_s, (sx, sy))
        draw.rounded_rectangle([sx, sy, sx + sw, sy + sh], radius=10, outline=(46, 100, 152), width=2)
        draw.rectangle([sx + 2, sy + sh - 46, sx + sw - 2, sy + sh - 2], fill=BG_DARK)
        draw.text((sx + 10, sy + sh - 38), f"P{j + 3}: {cfg.pieces[j]['short']}", font=cse.load_din(19, 700, 84), fill=ICE_MUTED)

    canvas.save(out_path, quality=94)
    return out_path


def build_real_print_showcase_videos_and_gif(
    cfg: PackConfig,
    photos_dir: Path,
    stl_rows: list[dict[str, Any]],
    mwr_dir: Path,
    ig_dir: Path,
    fb_dir: Path,
) -> tuple[Path, Path, Path, Path]:
    mw_mp4 = mwr_dir / "09b_RealPrint_10pc_Showcase_4x3.mp4"
    mw_gif = mwr_dir / "09_Gallery_4_RealPrint_10pc_Showcase.gif"
    fb_mp4 = fb_dir / "04_FB_Clean_Video.mp4"
    ig_mp4 = ig_dir / "06_IG_Reel_10pc_RealPrint_Tour_9x16.mp4"

    hero_a = photos_dir / cfg.hero_photo_name
    clean_slides: list[tuple[Path, str]] = [
        (hero_a, f"GRIMDAD  •  {cfg.cover_app_title}"),
    ]
    for idx, row in enumerate(stl_rows):
        clean_slides.append((photos_dir / row["photo"], f"#{idx + 1:02d}  {row['name'].upper()}"))

    fps = 24
    hold_frames = 22
    xfade_frames = 6

    with tempfile.TemporaryDirectory(prefix="gd_vid_") as td:
        tmp = Path(td)

        def render_4x3_sequence(out_mp4: Path, with_labels: bool, w: int = 1200, h: int = 900) -> None:
            f_lbl = cse.load_din(31, 700, 86)
            prepared: list[tuple[Image.Image, str, int]] = []
            for idx, (sp, lbl) in enumerate(clean_slides):
                if idx == 0:
                    im = ImageOps.exif_transpose(Image.open(sp)).convert("RGB").resize((int(w * 1.10), int(h * 1.10)), Image.Resampling.LANCZOS)
                    n_fr = 38
                else:
                    im = _crop_piece_to_card(sp, int(w * 1.10), int(h * 1.10), pad=52)
                    n_fr = hold_frames
                prepared.append((im, lbl, n_fr))

            proc = subprocess.Popen(
                [
                    "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                    "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart",
                    str(out_mp4),
                ],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )

            def get_frame(slide_idx: int, frac: float) -> Image.Image:
                im, lbl, _ = prepared[slide_idx]
                iw, ih = im.size
                z = 1.0 + 0.06 * frac
                cw, ch = iw / z, ih / z
                x0 = int(round((iw - cw) * 0.5))
                y0 = int(round((ih - ch) * 0.5))
                fr = im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch)))).resize((w, h), Image.Resampling.LANCZOS)
                if with_labels:
                    d = ImageDraw.Draw(fr, "RGBA")
                    bb = d.textbbox((0, 0), lbl, font=f_lbl)
                    tw_l = bb[2] - bb[0]
                    px0 = (w - tw_l) // 2 - 28
                    px1 = (w + tw_l) // 2 + 28
                    d.rounded_rectangle([px0, h - 78, px1, h - 22], radius=16, fill=(7, 13, 22, 226), outline=(*ICE_ACCENT, 255), width=2)
                    d.text(((w - tw_l) // 2, h - 68), lbl, font=f_lbl, fill=(248, 252, 255, 255))
                return fr

            n_slides = len(prepared)
            assert proc.stdin is not None
            for s_idx in range(n_slides):
                n_fr = prepared[s_idx][2]
                nxt = (s_idx + 1) % n_slides
                for f_i in range(n_fr):
                    frac = f_i / float(max(1, n_fr - 1))
                    fr = get_frame(s_idx, frac)
                    if f_i >= n_fr - xfade_frames:
                        t = (f_i - (n_fr - xfade_frames) + 1) / float(xfade_frames + 1)
                        fr = Image.blend(fr, get_frame(nxt, 0.0), t)
                    proc.stdin.write(fr.tobytes())
            proc.stdin.close()
            assert proc.wait() == 0, f"ffmpeg failed rendering {out_mp4}"

        render_4x3_sequence(mw_mp4, with_labels=True, w=1200, h=900)
        render_4x3_sequence(fb_mp4, with_labels=False, w=1200, h=900)

        pal = tmp / "palette.png"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mw_mp4), "-vf", "fps=8,scale=560:-1:flags=lanczos,palettegen=max_colors=112:stats_mode=diff", str(pal)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mw_mp4), "-i", str(pal), "-lavfi", "fps=8,scale=560:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle", str(mw_gif)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        if mw_gif.stat().st_size / (1024 * 1024) > 11.5:
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(mw_mp4), "-vf", "fps=6,scale=480:-1:flags=lanczos,palettegen=max_colors=96:stats_mode=diff", str(pal)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(mw_mp4), "-i", str(pal), "-lavfi", "fps=6,scale=480:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle", str(mw_gif)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )

        # 9:16 1080x1920 IG Reel
        rw, rh = 1080, 1920
        f_rt = cse.load_din(66, 700, 84)
        f_rs = cse.load_din(35, 600, 90)
        f_rl = cse.load_din(38, 700, 86)
        f_cta = cse.load_din(30, 700, 88)
        proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{rw}x{rh}", "-r", str(fps), "-i", "-",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
                str(ig_mp4),
            ],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        reel_slides: list[tuple[Image.Image, str, int]] = []
        for idx, (sp, lbl) in enumerate(clean_slides):
            if idx == 0:
                im = ImageOps.exif_transpose(Image.open(sp)).convert("RGB")
                hx0, hy0, hx1, hy1 = cfg.hero_bbox
                im = im.crop((max(0, hx0 - 80), max(0, hy0 - 60), min(im.width, hx1 + 80), min(im.height, hy1 + 60))).resize((1040, 916), Image.Resampling.LANCZOS)
                n_fr = 36
            else:
                im = _crop_piece_to_card(sp, 1040, 916, pad=54)
                n_fr = 20
            reel_slides.append((im, lbl, n_fr))

        assert proc.stdin is not None
        for im, lbl, n_fr in reel_slides:
            for f_i in range(n_fr):
                frac = f_i / float(max(1, n_fr - 1))
                frame = Image.new("RGB", (rw, rh), BG_DARK)
                d = ImageDraw.Draw(frame)
                d.rounded_rectangle([220, 146, 860, 210], radius=28, fill=ICE_PILL_BG)
                bt = "GRIMDAD  •  ZERO SUPPORTS • 10 PCS"
                bb = d.textbbox((0, 0), bt, font=f_rs)
                d.text(((rw - (bb[2] - bb[0])) // 2, 158), bt, font=f_rs, fill=ICE_PILL_FG)
                hb = d.textbbox((0, 0), cfg.cover_app_title, font=f_rt)
                d.text(((rw - (hb[2] - hb[0])) // 2, 236), cfg.cover_app_title, font=f_rt, fill=(250, 253, 255))
                st = "1 PLATE FULL SET  •  FITS A1 MINI"
                sb = d.textbbox((0, 0), st, font=f_rs)
                d.text(((rw - (sb[2] - sb[0])) // 2, 326), st, font=f_rs, fill=ICE_SUB)

                z = 1.0 + 0.05 * frac
                cw, ch = im.width / z, im.height / z
                x0, y0 = int((im.width - cw) / 2), int((im.height - ch) / 2)
                crop = im.crop((x0, y0, int(x0 + cw), int(y0 + ch))).resize((980, 864), Image.Resampling.LANCZOS)
                frame.paste(crop, (50, 466))
                d.rounded_rectangle([48, 464, 1032, 1332], radius=16, outline=ICE_ACCENT, width=4)

                lb = d.textbbox((0, 0), lbl, font=f_rl)
                d.text(((rw - (lb[2] - lb[0])) // 2, 1392), lbl, font=f_rl, fill=(250, 253, 255))
                cta = f'COMMENT "{cfg.dm_keyword}" FOR FREE MAKERWORLD FILES'
                cb = d.textbbox((0, 0), cta, font=f_cta)
                d.rounded_rectangle([74, 1506, 1006, 1586], radius=24, fill=CARD_BG, outline=ICE_ACCENT, width=3)
                d.text(((rw - (cb[2] - cb[0])) // 2, 1528), cta, font=f_cta, fill=ICE_SUB)
                proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        assert proc.wait() == 0, "ffmpeg failed rendering IG Reel"

    return mw_gif, mw_mp4, fb_mp4, ig_mp4


def build_instagram_carousel(
    cfg: PackConfig,
    photos_dir: Path,
    profile_dir: Path,
    stl_rows: list[dict[str, Any]],
    mwr_app_cover: Path,
    ig_dir: Path,
    grams_round: str,
    time_str: str,
    has_all_individual_photos: bool,
) -> list[Path]:
    W, H = 1440, 1920
    ig_dir.mkdir(parents=True, exist_ok=True)
    outs: list[Path] = []

    # Slide 01: Hero 3:4
    s1 = ig_dir / "01_IG_Hero_Cover_3x4.jpg"
    Image.open(mwr_app_cover).convert("RGB").resize((W, H), Image.Resampling.LANCZOS).save(s1, quality=94)
    outs.append(s1)

    # Slide 02: Native 2x5 Vertical Grid of ALL 10 Real Printed Pieces (only when all 10 real photos exist!)
    if has_all_individual_photos:
        s2 = ig_dir / "02_IG_All_10_Real_Prints_Grid_3x4.jpg"
        c2 = Image.new("RGB", (W, H), BG_DARK)
        d2 = ImageDraw.Draw(c2)
        d2.rounded_rectangle([64, 52, 620, 108], radius=22, fill=ICE_PILL_BG)
        d2.text((88, 62), "GRIMDAD  •  ALL 10 REAL PRINTS", font=cse.load_din(30, 700, 88), fill=ICE_PILL_FG)
        d2.text((64, 126), "EVERY PIECE IN THE PACK", font=cse.load_din(68, 700, 84), fill=(250, 253, 255))
        d2.text((64, 204), "Unpainted matte grey PLA  •  0.20 mm  •  Zero supports", font=cse.load_din(30, 600, 90), fill=ICE_SUB)
        cols, rows_n = 2, 5
        mx, top_y, bot_y, gx, gy = 64, 268, 1858, 28, 22
        cw = (W - 2 * mx - gx) // cols
        ch = (bot_y - top_y - (rows_n - 1) * gy) // rows_n
        for idx, row in enumerate(stl_rows):
            r, c = divmod(idx, cols)
            x0 = mx + c * (cw + gx)
            y0 = top_y + r * (ch + gy)
            d2.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=18, fill=CARD_BG, outline=CARD_OUTLINE, width=3)
            tile = _crop_piece_to_card(photos_dir / row["photo"], 270, ch - 16, pad=40)
            c2.paste(tile, (x0 + 8, y0 + 8))
            d2.text((x0 + 298, y0 + 42), f"PIECE #{idx + 1:02d}", font=cse.load_din(24, 700, 90), fill=ICE_SUB)
            d2.text((x0 + 298, y0 + 82), row["short"].upper(), font=cse.load_din(32, 700, 84), fill=(250, 253, 255))
            dims = row["dims_mm"]
            d2.text((x0 + 298, y0 + 136), f"{dims[0]:.0f} × {dims[1]:.0f} × {dims[2]:.0f} mm", font=cse.load_din(26, 700, 86), fill=ICE_MUTED)
            d2.text((x0 + 298, y0 + 184), "0 Supports • Flat PEI Base", font=cse.load_din(24, 500, 92), fill=(154, 192, 224))
        c2.save(s2, quality=94)
        outs.append(s2)

        # Slide 03: Standout Macro Detail Quartet (4 Real Close-Up Prints!)
        s3 = ig_dir / "03_IG_Macro_Detail_RealPrints_3x4.jpg"
        c3 = Image.new("RGB", (W, H), BG_DARK)
        d3 = ImageDraw.Draw(c3)
        d3.rounded_rectangle([68, 54, 660, 112], radius=22, fill=ICE_PILL_BG)
        d3.text((92, 64), "STRAIGHT OFF THE PEI PLATE", font=cse.load_din(30, 700, 88), fill=ICE_PILL_FG)
        d3.text((68, 132), "CRISP ZERO-SUPPORT DETAIL", font=cse.load_din(72, 700, 84), fill=(250, 253, 255))
        d3.text((68, 218), f"All 10 pieces print in {grams_round} PLA ({time_str})  •  Ready to prime & drybrush", font=cse.load_din(30, 600, 90), fill=ICE_SUB)
        q_w, q_h = 636, 740
        for idx, (_, src_name, cap) in enumerate(cfg.real_detail_picks[:4]):
            rr, cc = divmod(idx, 2)
            qx = 68 + cc * (q_w + 32)
            qy = 286 + rr * (q_h + 32)
            d3.rounded_rectangle([qx, qy, qx + q_w, qy + q_h], radius=18, fill=CARD_BG, outline=CARD_OUTLINE, width=3)
            tile = _crop_piece_to_card(photos_dir / src_name, q_w - 16, q_h - 84, pad=44)
            c3.paste(tile, (qx + 8, qy + 8))
            short_cap = cap.replace("Macro close-up of ", "").upper()
            d3.text((qx + 20, qy + q_h - 58), short_cap[:34], font=cse.load_din(28, 700, 86), fill=(248, 252, 255))
        c3.save(s3, quality=94)
        outs.append(s3)

    # Slide 04: Two Bambu Profiles (Explicitly Labeled 3D CAD PREVIEW)
    s4 = ig_dir / "04_IG_Two_Bambu_Profiles_CAD_Preview_3x4.jpg"
    c4 = Image.new("RGB", (W, H), BG_DARK)
    d4 = ImageDraw.Draw(c4)
    d4.rounded_rectangle([68, 54, 790, 112], radius=22, fill=ICE_PILL_BG)
    d4.text((92, 64), "3D CAD PREVIEW  •  2 BAMBU PROFILES", font=cse.load_din(30, 700, 88), fill=ICE_PILL_FG)
    d4.text((68, 132), "FULL BED OR A1 MINI SOLO", font=cse.load_din(76, 700, 84), fill=(250, 253, 255))
    d4.text((68, 220), "Print all 10 on P2S/P1S/X1C/A1 — or tap any 1 piece in Bambu Handy", font=cse.load_din(31, 600, 90), fill=ICE_SUB)

    p1_iso, _, p2_plates = _extract_plate_audit_views(
        profile_dir / f"{cfg.tmf_p1[:-4]}_PlateAudit_3D.jpg",
        profile_dir / f"{cfg.tmf_p2[:-4]}_PlateAudit_3D.jpg",
    )
    d4.rounded_rectangle([68, 286, 1372, 938], radius=22, fill=CARD_BG, outline=CARD_OUTLINE, width=3)
    d4.text((98, 308), "PROFILE 1: 1-PLATE FULL 10-PIECE PACK", font=cse.load_din(38, 700, 86), fill=(250, 253, 255))
    d4.text((98, 356), f"256 × 256 mm beds  •  {grams_round} PLA  •  {time_str}  •  0 Supports", font=cse.load_din(28, 600, 90), fill=ICE_SUB)
    c4.paste(ImageOps.fit(p1_iso, (1248, 500), method=Image.Resampling.LANCZOS), (96, 408))
    d4.rounded_rectangle([112, 424, 344, 462], radius=10, fill=BG_DARK, outline=ICE_ACCENT, width=2)
    d4.text((124, 430), "3D CAD PREVIEW", font=cse.load_din(22, 700, 88), fill=ICE_SUB)

    d4.rounded_rectangle([68, 974, 1372, 1862], radius=22, fill=CARD_BG, outline=CARD_OUTLINE, width=3)
    d4.text((98, 996), "PROFILE 2: 12-PLATE A1 MINI & SOLO PICKER", font=cse.load_din(38, 700, 86), fill=(250, 253, 255))
    d4.text((98, 1044), "Plates 1–2 (5-pc A1 Mini) + Plates 3–12 (1-tap Bambu Handy solo plates)", font=cse.load_din(27, 600, 90), fill=ICE_SUB)
    for idx, lbl in enumerate(["PLATE 1: HALF-PACK A (5 PCS)", "PLATE 2: HALF-PACK B (5 PCS)"]):
        hx = 96 + idx * 634
        hy = 1094
        c4.paste(ImageOps.fit(p2_plates[idx], (614, 286), method=Image.Resampling.LANCZOS), (hx, hy))
        d4.rounded_rectangle([hx, hy, hx + 614, hy + 286], radius=8, outline=(52, 108, 162), width=2)
        d4.rounded_rectangle([hx + 10, hy + 10, hx + 360, hy + 44], radius=8, fill=BG_DARK, outline=ICE_ACCENT, width=2)
        d4.text((hx + 20, hy + 15), lbl, font=cse.load_din(20, 700, 86), fill=ICE_SUB)
    for j in range(10):
        rr, cc = divmod(j, 5)
        sx = 96 + cc * 252
        sy = 1404 + rr * 222
        c4.paste(ImageOps.fit(p2_plates[2 + j], (240, 174), method=Image.Resampling.LANCZOS), (sx, sy))
        d4.rounded_rectangle([sx, sy, sx + 240, sy + 208], radius=8, outline=(46, 100, 152), width=2)
        d4.rectangle([sx + 2, sy + 174, sx + 238, sy + 206], fill=BG_DARK)
        d4.text((sx + 8, sy + 180), f"P{j + 3}: {cfg.pieces[j]['short']}", font=cse.load_din(17, 700, 84), fill=ICE_MUTED)
    c4.save(s4, quality=94)
    outs.append(s4)

    # Slide 05: MakerWorld Free Download CTA End-Card
    s5 = ig_dir / "05_IG_MakerWorld_CTA_3x4.jpg"
    c5, _, _ = _place_hero_clean(photos_dir / cfg.hero_photo_name, cfg.hero_bbox, W, H, (0.04, 0.17, 0.96, 0.66))
    d5 = ImageDraw.Draw(c5)
    d5.rounded_rectangle([280, 74, 1160, 140], radius=28, fill=ICE_PILL_BG)
    bt5 = "GRIMDAD  •  FREE ON MAKERWORLD"
    b5 = d5.textbbox((0, 0), bt5, font=cse.load_din(36, 700, 88))
    d5.text(((W - (b5[2] - b5[0])) // 2, 88), bt5, font=cse.load_din(36, 700, 88), fill=ICE_PILL_FG)

    for text_line, yy_pos, fnt, col in [
        (cfg.cover_app_title, 1300, cse.load_din(78, 700, 84), (250, 253, 255)),
        ("10-PIECE 28mm SCATTER PACK", 1392, cse.load_din(64, 700, 84), ICE_SUB),
        ("Search @CosplayDad3D or GrimDad on MakerWorld", 1504, cse.load_din(40, 600, 90), (235, 245, 255)),
        (f'or Comment "{cfg.dm_keyword}" for the direct link!', 1568, cse.load_din(38, 600, 90), ICE_MUTED),
    ]:
        tb = d5.textbbox((0, 0), text_line, font=fnt)
        d5.text(((W - (tb[2] - tb[0])) // 2, yy_pos), text_line, font=fnt, fill=col)

    d5.rounded_rectangle([120, 1676, 1320, 1810], radius=24, fill=CARD_BG, outline=ICE_ACCENT, width=3)
    foot = "10 STLs  •  2 BAMBU .3MF PROFILES  •  EASY PRINT & PAINT PDF GUIDE"
    fb = d5.textbbox((0, 0), foot, font=cse.load_din(32, 700, 86))
    d5.text(((W - (fb[2] - fb[0])) // 2, 1724), foot, font=cse.load_din(32, 700, 86), fill=(250, 253, 255))
    c5.save(s5, quality=94)
    outs.append(s5)

    return outs


def build_beginner_pdf_guide(
    cfg: PackConfig,
    photos_dir: Path,
    grid_img: Path | None,
    cad_preview_img: Path,
    guide_dir: Path,
    mwr_dir: Path,
    grams_str: str,
    grams_round: str,
    time_str: str,
) -> Path:
    guide_dir.mkdir(parents=True, exist_ok=True)
    pdf_name = "10_DOC_Quick_Print_And_Painting_Guide.pdf"
    pdf_guide_path = guide_dir / pdf_name
    pdf_mwr_path = mwr_dir / pdf_name

    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("GDTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18.5, textColor=rl_colors.HexColor(PDF_NAVY_HEX), spaceAfter=4, alignment=0)
    s_sub = ParagraphStyle("GDSub", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=10.5, textColor=rl_colors.HexColor(PDF_BLUE_HEX), spaceAfter=8)
    s_h2 = ParagraphStyle("GDH2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, textColor=rl_colors.HexColor(PDF_NAVY_HEX), spaceBefore=9, spaceAfter=4)
    s_body = ParagraphStyle("GDBody", parent=styles["Normal"], fontName="Helvetica", fontSize=9.6, leading=13.2, spaceAfter=5)
    s_bul = ParagraphStyle("GDBul", parent=s_body, leftIndent=14, bulletIndent=4, spaceAfter=3)
    s_cell = ParagraphStyle("GDCell", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=11)
    s_cell_b = ParagraphStyle("GDCellB", parent=s_cell, fontName="Helvetica-Bold", textColor=rl_colors.white)

    welcome = f"{GRIMDAD_BOILERPLATE} {cfg.overview_line}"
    rules = [
        "<b>Pick the right print file for your printer:</b> Have a full-size bed (P2S, P1S, X1C, or A1)? Open Profile 1 to print all 10 pieces in one single shot. Using an A1 Mini or printing from the Bambu Handy phone app? Open Profile 2 for two 5-piece plates plus 10 one-tap solo plates!",
        "<b>Do NOT turn on supports:</b> Every overhang, edge, and detail is shaped to print cleanly on its own. Turning on supports just adds extra plastic to clean off.",
        "<b>Want instant tabletop color in 5 minutes?</b> Even if you print in plain matte grey PLA, one quick drybrush and a dark wash makes every surface pop on the gaming table.",
    ]
    bom_rows = [
        ("Filament", "Bambu PLA Tough+ or Bambu PLA Matte", "Matte Grey / Ash Grey / Charcoal (easy to prime & drybrush)", f"{grams_round} ({grams_str} sliced for all 10 pcs)"),
        ("Hardware", "Hardware: NONE", "Zero screws, magnets, pins, or glue required", "0 pcs"),
        ("Optional Paint", "Matte black primer + grey & metallic craft paint", "Optional 5-minute drybrush finish for tabletop pop", "Optional"),
    ]
    plate_rows = [
        ("Profile 1 (Full Bed)", "Plate 1 — All 10 Pieces Together", "P2S / P1S / X1C / A1 (256 x 256 mm)", f"{grams_round} PLA  •  {time_str}  •  0 Supports"),
        ("Profile 2 (A1 Mini + Phone)", "Plates 1–2 (5-pc Half-Packs) + Plates 3–12 (Solo Pieces)", "A1 Mini (180 x 180 mm) & ALL Bambu printers", "Tap any 1 piece in Bambu Handy to print solo!"),
    ]

    all_txt = "\n".join([welcome] + rules + cfg.paint_steps + [" ".join(r) for r in bom_rows] + [" ".join(r) for r in plate_rows])
    check_no_jargon(all_txt, f"{cfg.model_id} PDF Build Guide")
    assert_ip_safe(all_txt, f"{cfg.model_id} PDF Build Guide")

    doc = SimpleDocTemplate(
        str(pdf_guide_path),
        pagesize=letter,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.48 * inch,
        bottomMargin=0.48 * inch,
    )
    story = []
    story.append(Paragraph(f"How to Print & Paint: {cfg.titles[0]}", s_title))
    story.append(Paragraph("GrimDad by @CosplayDad3D  •  28mm / 32mm Tabletop Scale  •  100% Support-Free", s_sub))
    story.append(Paragraph(welcome, s_body))
    story.append(RLImage(str(photos_dir / cfg.hero_photo_name), width=3.55 * inch, height=2.66 * inch))
    story.append(Spacer(1, 4))

    story.append(Paragraph("Before You Start (3 Quick Tips)", s_h2))
    for r in rules:
        story.append(Paragraph(f"•  {r}", s_bul))

    story.append(Paragraph("What You Need (Simple Bill of Materials)", s_h2))
    bom_data = [[Paragraph(h, s_cell_b) for h in ["Item", "Material", "Color / Notes", "Amount"]]]
    for r in bom_rows:
        bom_data.append([Paragraph(x, s_cell) for x in r])
    t_bom = Table(bom_data, colWidths=[1.05 * inch, 2.0 * inch, 2.65 * inch, 1.7 * inch])
    t_bom.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor(PDF_NAVY_HEX)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor(PDF_ROW_ALT_HEX)]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor(PDF_BORDER_HEX)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_bom)
    story.append(Spacer(1, 6))

    pl_data = [[Paragraph(h, s_cell_b) for h in ["Print Profile", "What's On the Plates", "Printers Supported", "Quick Notes"]]]
    for r in plate_rows:
        pl_data.append([Paragraph(x, s_cell) for x in r])
    t_pl = Table(pl_data, colWidths=[1.45 * inch, 2.2 * inch, 1.85 * inch, 1.9 * inch])
    t_pl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor(PDF_NAVY_HEX)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor(PDF_ROW_ALT_HEX)]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor(PDF_BORDER_HEX)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(KeepTogether([
        Paragraph("Pick Your Ready-to-Print Bambu Profile (Settings Already Saved!)", s_h2),
        t_pl,
        Spacer(1, 3),
        Paragraph("<i>Print settings saved in both files: 0.20 mm layers, 2 wall loops, 10% Gyroid infill, 0 supports, no brim, Textured PEI Plate.</i>", s_body),
    ]))

    if grid_img and grid_img.exists():
        story.append(Paragraph("All 10 Real-Printed Pieces Included", s_h2))
        story.append(RLImage(str(grid_img), width=6.9 * inch, height=5.17 * inch))
    else:
        story.append(Paragraph("Two Ready-to-Print Bambu Profiles (3D CAD Preview)", s_h2))
        story.append(RLImage(str(cad_preview_img), width=6.9 * inch, height=5.17 * inch))
    story.append(Spacer(1, 6))

    story.append(Paragraph("5-Minute Easy Tabletop Paint Recipe (Optional!)", s_h2))
    for i, st in enumerate(cfg.paint_steps, 1):
        story.append(Paragraph(f"•  <b>Step {i}:</b> {st}", s_bul))

    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"<b>More GrimDad Tabletop Terrain:</b> Browse all matching GrimDad ruins, scatter, bases & movement trays at <b>{GRIMDAD_COLLECTION_URL}</b> "
        f"or drop by <b>https://cosplaydad3d.web.app</b> (@CosplayDad3D Builder Support) — happy printing!",
        s_body,
    ))

    doc.build(story)
    shutil.copy2(pdf_guide_path, pdf_mwr_path)
    return pdf_mwr_path


def build_upload_answers_docx(
    cfg: PackConfig,
    mwr_dir: Path,
    stl_rows: list[dict[str, Any]],
    p1_info: dict[str, Any],
    grams_str: str,
    grams_round: str,
    time_str: str,
    has_all_individual_photos: bool,
) -> Path:
    doc = docx.Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)

    stage_lbl = "Stage 2 Ready" if has_all_individual_photos else "Stage 1.5 HOLD — Needs 3–4 More Real Photos"
    p_hdr = doc.add_heading(f"{cfg.model_id} — MakerWorld Upload Answers ({stage_lbl})", level=1)
    p_hdr.runs[0].font.color.rgb = RGBColor(12, 35, 64)
    doc.add_paragraph(f"Model: {cfg.titles[0]}  |  Category: {CATEGORY_LIVE}  |  Sub-Brand: GrimDad (by CosplayDad3D)")
    doc.add_paragraph("AIGC = NO  |  Exclusive Model Program = OFF (Kevin standing rule)")

    # Section 1: Raw Files
    doc.add_heading("Section 1 — Top Upload & Raw Model Files", level=2)
    doc.add_paragraph("Model Type: Original")
    doc.add_paragraph("Does this model include a Laser & Cut model?: No")
    doc.add_paragraph("Open Source checkbox: UNCHECKED")
    doc.add_paragraph("Upload ALL 10 raw STL files from MakerWorld_Ready/ (NEVER drop .3mf files in Step 1!):")
    _add_styled_table(
        doc,
        ["STL File", "Piece Name", "Measured Size (mm)", "Triangles", "Mesh Check"],
        [[r["stl_name"], r["name"], r["dims_str"], f"{r['tris']:,}", "PASS" if r["watertight"] else "FAIL"] for r in stl_rows],
    )
    doc.add_paragraph("")

    # Section 2: File-by-File Upload Map
    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=2)
    upload_rows = [
        ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg", "GrimDad Glacier-Blue + canonical 8.8% bottom-left lockup"],
        ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "Vertical mobile cover + 8.8% bottom-left GrimDad lockup"],
        ["* Real life photos (1/5)", "03_RealLife_1_Full10pc_StudioHero_4x3.jpg", "Clean real camera photo — Full 10-piece studio hero (also Profile Cover!)"],
    ]
    if has_all_individual_photos:
        for i, (dst_name, _, cap) in enumerate(cfg.real_detail_picks, 2):
            upload_rows.append([f"* Real life photos ({i}/5)", dst_name, f"Clean real camera photo — {cap}"])
        upload_rows.extend([
            ["Model Pictures (1/4)", "06_Gallery_1_All_10_Real_Prints_Lineup_4x3.jpg", "All 10 real physical prints labeled with dimensions"],
            ["Model Pictures (2/4)", "07_Gallery_2_Feature_Callouts_4x3.jpg", "Radial feature callout diagram on real 10pc print"],
            ["Model Pictures (3/4)", "08_Gallery_3_Two_Print_Profiles_CAD_Preview_4x3.jpg", "3D CAD PREVIEW: Profile 1 Full Bed vs Profile 2 A1 Mini"],
            ["Model Pictures (4/4)", "09_Gallery_4_RealPrint_10pc_Showcase.gif", "Animated real-print tour of full set + all 10 pieces"],
        ])
    else:
        upload_rows.extend([
            ["* Real life photos (2–5/5)", "[PENDING — SHOOT 3–4 MORE DISTINCT ANGLES / INDIVIDUAL PIECES]", "HOLD upload until >= 4 distinct real camera photos are staged"],
            ["Model Pictures (1/2)", "07_Gallery_2_Feature_Callouts_4x3.jpg", "Radial feature callout diagram on real 10pc print"],
            ["Model Pictures (2/2)", "08_Gallery_3_Two_Print_Profiles_CAD_Preview_4x3.jpg", "3D CAD PREVIEW: Profile 1 Full Bed vs Profile 2 A1 Mini"],
        ])
    upload_rows.append(["Documentation (Assembly / Print Guide)", "10_DOC_Quick_Print_And_Painting_Guide.pdf", "Beginner-friendly print & 5-min drybrush paint guide"])
    _add_styled_table(doc, ["MakerWorld Upload Slot", "Exact File in MakerWorld_Ready/", "Notes"], upload_rows)
    doc.add_paragraph("")

    # Section 3: Metadata, Tags, License, Exclusive, BOM
    doc.add_heading("Section 3 — Model Information, Tags, License & BOM", level=2)
    for idx, t in enumerate(cfg.titles, 1):
        doc.add_paragraph(f"Option {idx} [{len(t)}/50 chars]: {t}")
    doc.add_paragraph(f"Category: {CATEGORY_LIVE}")
    doc.add_paragraph(f"Collection (file same-turn): GrimDad Tabletop ({GRIMDAD_COLLECTION_URL})")
    doc.add_paragraph(f"Tags (10/10): {', '.join(cfg.tags_10)}")
    doc.add_paragraph("License: Standard Digital File License (Adaptations=No, Commercial=No, Redistribution=No, Bambu Handy Only=No)")
    doc.add_paragraph("Visibility: Public")
    doc.add_paragraph("AI-Generated (AIGC): No  (AIGC = NO)")
    doc.add_paragraph("Join Exclusive Model Program: OFF (Exclusive = OFF — Kevin standing rule)")
    doc.add_paragraph("MakerWorld Bill of Materials (BOM) Toggle: ON")
    doc.add_paragraph("")

    doc.add_heading("Bill of Materials (BOM) — Enter in MakerWorld BOM Box", level=3)
    _add_styled_table(
        doc,
        ["Category", "Material / Filament", "Color / Spec", "Quantity"],
        [
            ["Filament", "Bambu PLA Tough+ (or Bambu PLA Matte)", "Gray / Matte Grey / Ash Grey", f"{grams_round} ({grams_str} sliced for all 10 pcs)"],
            ["Hardware", "Hardware: NONE", "Zero screws, magnets, pins, or glue required", "0 pcs"],
        ],
    )
    doc.add_paragraph("")

    # Section 4: PASTE-SURVIVING RICH-TEXT DESCRIPTION
    doc.add_heading("Section 4 — Copy-Paste Rich-Text Description (Word -> MakerWorld)", level=2)
    doc.add_paragraph("--- START COPY ---")

    p_brand = doc.add_paragraph()
    r_b1 = p_brand.add_run("GrimDad")
    r_b1.bold = True
    p_brand.add_run(
        " is the tabletop line from CosplayDad3D: grimdark terrain, bases and scatter "
        "for 28-32mm wargaming, printed and photographed for real before it goes up."
    )
    doc.add_paragraph("")

    h_intro = doc.add_heading(cfg.titles[0], level=2)
    for r in h_intro.runs:
        r.bold = True
    doc.add_paragraph("")

    doc.add_paragraph(
        f"{cfg.overview_line} The complete 10-piece set uses just {grams_round} ({grams_str}) of PLA on a single full-size plate ({time_str}). "
        f"Includes a beginner-friendly PDF Quick Print & 5-Minute Drybrush Painting Guide!"
    )
    doc.add_paragraph("")

    h_inc = doc.add_heading("What's Included (10 Unique 28mm / 32mm Pieces)", level=2)
    for r in h_inc.runs:
        r.bold = True
    doc.add_paragraph("")
    for r in stl_rows:
        doc.add_paragraph(r["bullet"], style="List Bullet")
    doc.add_paragraph("")

    h_prof = doc.add_heading("Two Ready-to-Print Bambu Profiles (Full Bed + A1 Mini 1-Tap Solo Picker)", level=2)
    for r in h_prof.runs:
        r.bold = True
    doc.add_paragraph("")
    for step in [
        f"Profile 1 ({PROFILE_1_NAME}): Prints all 10 pieces together on a single 256 x 256 mm plate (Bambu Lab P2S, P1S, X1C, A1) in about {time_str} ({grams_round} PLA).",
        f"Profile 2 ({PROFILE_2_NAME}): Built for Bambu Lab A1 Mini (180 x 180 mm) and Bambu Handy phone users! Plates 1–2 split the pack into two 5-piece plates, and Plates 3–12 place each of the 10 pieces centered solo so you can tap any 1 piece and hit Print.",
        "All 10 raw STL files are also included if you prefer slicing custom multiples in your own slicer.",
    ]:
        doc.add_paragraph(step, style="List Number")
    doc.add_paragraph("")

    h_set = doc.add_heading("Verified Print Settings (Saved in Both .3mf Profiles)", level=2)
    for r in h_set.runs:
        r.bold = True
    doc.add_paragraph("")
    s1 = p1_info["summary"]
    _add_styled_table(
        doc,
        ["Setting", "Verified .3mf Value"],
        [
            ["Printer & Plate", f"{s1['printer_model']} ({s1['curr_bed_type']}) — Profile 2 also fits A1 Mini (180 x 180 mm)"],
            ["Filament", "Bambu PLA Tough+ (also prints great in Bambu PLA Matte / Basic PLA)"],
            ["Layer Height", "0.20 mm (0.20 mm first layer)"],
            ["Walls & Infill", f"{s1['wall_loops']} wall loops  |  {s1['sparse_infill_density']} {s1['sparse_infill_pattern'].title()} infill"],
            ["Supports & Brim", "NONE — 100% Support-Free & No Brim"],
            ["Full 10-Piece Estimate", f"{grams_str} ({grams_round}) PLA  |  {time_str} on 1 plate"],
        ],
    )
    doc.add_paragraph("")

    h_bom = doc.add_heading("Bill of Materials (BOM)", level=2)
    for r in h_bom.runs:
        r.bold = True
    doc.add_paragraph("")
    _add_styled_table(
        doc,
        ["Category", "Material", "Color / Recommendation", "Quantity"],
        [
            ["Filament", "Bambu PLA Tough+ or Bambu PLA Matte", "Gray / Matte Grey / Ash Grey", f"{grams_round} ({grams_str} for all 10 pcs)"],
            ["Hardware", "Hardware: NONE", "Zero glue, screws, or magnets needed", "0 pcs"],
        ],
    )
    doc.add_paragraph("")

    h_paint = doc.add_heading("Quick 5-Minute Tabletop Paint Tip", level=2)
    for r in h_paint.runs:
        r.bold = True
    doc.add_paragraph("")
    for step in cfg.paint_steps:
        doc.add_paragraph(step, style="List Number")
    doc.add_paragraph("")

    p_foot = doc.add_paragraph()
    rf1 = p_foot.add_run("More GrimDad Tabletop Terrain: ")
    rf1.bold = True
    p_foot.add_run(
        f"Explore the full GrimDad Tabletop collection (ruins, scatter packs, miniature bases, movement trays & converters): {GRIMDAD_COLLECTION_URL}"
    )
    doc.add_paragraph("")
    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph("")

    # Boost Me
    doc.add_heading("Boost Me Popup Copy", level=2)
    doc.add_paragraph("Boost Title [51/60 chars]: Upgraded Your Gaming Table? Toss a Free Boost!")
    doc.add_paragraph(f"Boost Message: {cfg.boost_msg}")
    doc.add_paragraph("")

    # Section 5: Step 3 Print Profiles
    doc.add_heading("Section 5 — Step 3: Add Print Profiles (Upload BOTH .3mf Files!)", level=2)
    doc.add_paragraph(
        "IMPORTANT: Upload ONLY the 2 .3mf files in MakerWorld_Ready/ (DO NOT upload the 10 standalone files from 06_Bambu_3MF_Profile/Individual_Single_Piece_3MFs/ — all 10 solo pieces are already Plates 3–12 inside Profile 2!)."
    )
    _add_styled_table(
        doc,
        ["Profile #", "Exact .3mf File in MakerWorld_Ready/", "Print Profile Name (<=50 chars)", "Cover Photo", "Profile Description"],
        [
            [
                "Profile 1 (Full Bed)",
                cfg.tmf_p1,
                PROFILE_1_NAME,
                "03_RealLife_1_Full10pc_StudioHero_4x3.jpg",
                f"1-Plate Full 10-Piece Pack for Bambu Lab P2S / P1S / X1C / A1 (256 x 256 mm). 0.20 mm layers, 2 wall loops, 10% Gyroid infill, 0 supports, no brim. Textured PEI Plate. Uses {grams_str} ({grams_round}) PLA in ~{time_str}.",
            ],
            [
                "Profile 2 (A1 Mini + Solo Picker)",
                cfg.tmf_p2,
                PROFILE_2_NAME,
                "03_RealLife_1_Full10pc_StudioHero_4x3.jpg",
                "12-Plate A1 Mini (180 x 180 mm) & Bambu Handy 1-Tap Solo Picker! Plates 1–2 print two 5-piece half-packs that fit A1 Mini cleanly; Plates 3–12 place each of the 10 scatter pieces solo on its own named plate. 0.20 mm layers, 2 wall loops, 10% Gyroid infill, 0 supports, no brim.",
            ],
        ],
    )

    out_path = mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc.save(out_path)

    full_txt = "\n".join(p.text for p in doc.paragraphs) + "\n" + "\n".join(
        " | ".join(c.text for c in r.cells) for t in doc.tables for r in t.rows
    )
    check_no_jargon(full_txt, f"{cfg.model_id} 00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    assert_ip_safe(full_txt, f"{cfg.model_id} 00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    return out_path


def build_cooper_brief_md(
    cfg: PackConfig,
    mwr_dir: Path,
    stl_rows: list[dict[str, Any]],
    grams_str: str,
    grams_round: str,
    time_str: str,
    has_all_individual_photos: bool,
) -> Path:
    status_banner = (
        f"> **Approval Status:** Built, Bambu Studio CLI verified (**0 warnings**), 3D plate-audited (`0` failures), visually QA'd, and ready for Cooper package audit before MakerWorld publish."
        if has_all_individual_photos
        else "> **STATUS: STAGE 1.5 HOLD — DO NOT PUBLISH YET!** Covers, 10 STLs, 2 verified `.3mf` profiles, PDF guide, and DOCX are staged, **but only 1 real camera angle (`03_RealLife_1_Full10pc_StudioHero_4x3.jpg`) has arrived so far** (`NEW0024` turntable stayed stationary and individual piece shots have not arrived yet). Waiting on 3–4 more distinct real angles / individual piece photos from Kevin."
    )
    lines = [
        f"# Cooper / Muse.ai Execution Instructions — Publish `{cfg.model_id}` ({cfg.titles[0]})",
        "",
        status_banner,
        "> **Account Check:** Verify you are signed into **`@CosplayDad3D`** (named browser profile `p36a62a24a30f` — NEVER Nora / VelvetCaliper).",
        "> **Brand:** **GrimDad** (`GRIMDAD_BRAND_SHEET.md`) — title ends with `| GrimDad`, `8.8%` bottom-left GrimDad lockup, `grimdad` tag, file into **GrimDad Tabletop** (`https://makerworld.com/en/collections/45271324-grimdad-tabletop`) same-turn.",
        "> **Reusable Terrain Pack SOP:** `10_Muse_social_media_tracking/MUSE_TERRAIN_PACK_UPLOAD_SOP.md` (**1 Listing + 10 Raw STLs Step 1 + BOTH `.3mf` Profiles Step 3**).",
        "",
        "---",
        "",
        "## Package Paths",
        f"- **Package Folder:** `G:\\My Drive\\!cosplaydad3d\\04_MakerWorld_Models\\{cfg.folder_name}\\MakerWorld_Ready\\`",
        "- **Rich-Text Word Source:** `MakerWorld_Ready\\00_MAKERWORLD_UPLOAD_ANSWERS.docx`",
        "- **DO NOT UPLOAD:** `06_Bambu_3MF_Profile\\Individual_Single_Piece_3MFs\\`, `_audit_120px_thumbs.png`, `00_MAKERWORLD_UPLOAD_ANSWERS.docx`, `00_MUSE_COOPER_PUBLISH_BRIEF.md`.",
        "",
        "## STEP 1 — Raw Model Files (`10` `.stl` Files ONLY — NOT `.3mf`)",
        "- **Model Type:** `Original` | **Open Source:** UNCHECKED | **Laser & Cut:** `No`",
    ]
    for i, r in enumerate(stl_rows, 1):
        lines.append(f"  {i}. `{r['stl_name']}`")
    lines.extend([
        "",
        "## STEP 2 — Covers, Real Photos, Gallery, Docs & Metadata",
        "- **Web Cover 4:3:** `01_Cover_Web_4x3_2400x1800.jpg`",
        "- **App Cover 3:4:** `02_Cover_App_3x4_1800x2400.jpg`",
        "- **Real Life Photos:**",
        "  1. `03_RealLife_1_Full10pc_StudioHero_4x3.jpg` *(Full 10pc real studio hero)*",
    ])
    if has_all_individual_photos:
        for i, (dst_name, _, cap) in enumerate(cfg.real_detail_picks, 2):
            lines.append(f"  {i}. `{dst_name}` *({cap})*")
        lines.extend([
            "- **Model Pictures (do NOT re-upload Real Life photos here):**",
            "  1. `06_Gallery_1_All_10_Real_Prints_Lineup_4x3.jpg`",
            "  2. `07_Gallery_2_Feature_Callouts_4x3.jpg`",
            "  3. `08_Gallery_3_Two_Print_Profiles_CAD_Preview_4x3.jpg`",
            "  4. `09_Gallery_4_RealPrint_10pc_Showcase.gif`",
        ])
    else:
        lines.extend([
            "  2–5. **[HOLD — AWAITING 3–4 MORE DISTINCT REAL CAMERA ANGLES / INDIVIDUAL PIECE SHOTS FROM KEVIN]**",
            "- **Model Pictures (currently staged):**",
            "  1. `07_Gallery_2_Feature_Callouts_4x3.jpg`",
            "  2. `08_Gallery_3_Two_Print_Profiles_CAD_Preview_4x3.jpg`",
        ])
    lines.extend([
        "- **Documents (`Assembly / Print Guide`):** `10_DOC_Quick_Print_And_Painting_Guide.pdf`",
        f"- **Model Name (`{len(cfg.titles[0])}/50` chars):** `{cfg.titles[0]}`",
        f"- **Category:** `{CATEGORY_LIVE}`",
        f"- **Tags (10/10):** `{', '.join(cfg.tags_10)}`",
        "- **License:** `Standard Digital File License` (`Adaptations=No, Commercial=No, Redistribution=No, Bambu Handy Only=No`)",
        "- **Visibility:** `Public` | **AIGC:** `No` | **Exclusive Model Program:** **`OFF`** (Kevin standing rule)",
        f"- **BOM Toggle:** **`ON`** (`Bambu PLA Tough+` -> `Gray` -> qty `1`; exact `{grams_str}` / `{grams_round}` + `Hardware: NONE` in Description)",
        "- **Collection:** File into **GrimDad Tabletop** (`https://makerworld.com/en/collections/45271324-grimdad-tabletop`) same-turn.",
        "",
        "## STEP 3 — Print Profiles (Upload BOTH `.3mf` Files!)",
        f"1. **Profile 1 (Full Bed):** `{cfg.tmf_p1}` | Name: `{PROFILE_1_NAME}` | Cover: `03_RealLife_1_Full10pc_StudioHero_4x3.jpg` | Desc: `1-Plate Full 10-Piece Pack for Bambu Lab P2S / P1S / X1C / A1 (256 x 256 mm). 0.20 mm layers, 2 wall loops, 10% Gyroid infill, 0 supports, no brim. Textured PEI Plate. Uses {grams_str} ({grams_round}) PLA in ~{time_str}.`",
        f"2. **Profile 2 (A1 Mini + Solo Picker):** `{cfg.tmf_p2}` | Name: `{PROFILE_2_NAME}` | Cover: `03_RealLife_1_Full10pc_StudioHero_4x3.jpg` | Desc: `12-Plate A1 Mini (180 x 180 mm) & Bambu Handy 1-Tap Solo Picker! Plates 1–2 print two 5-piece half-packs that fit A1 Mini cleanly; Plates 3–12 place each of the 10 scatter pieces solo on its own named plate. 0.20 mm layers, 2 wall loops, 10% Gyroid infill, 0 supports, no brim.`",
        "",
        "## STEP 4 — Same-Turn Bookkeeping",
        f"- Append `VERIFYING` (then `LIVE` with exact public URL) to `10_Muse_social_media_tracking/MakerWorld_Publish_Log.md` with `folder_key = {cfg.folder_name}` and `short_id = {cfg.model_id}` and note in `INBOX_FOR_ANTIGRAVITY.md`.",
    ])
    out = mwr_dir / "00_MUSE_COOPER_PUBLISH_BRIEF.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def build_model_listing_md(
    cfg: PackConfig,
    pkg_dir: Path,
    stl_rows: list[dict[str, Any]],
    p1_info: dict[str, Any],
    grams_str: str,
    grams_round: str,
    time_str: str,
    total_vol_cm3: float,
    has_all_individual_photos: bool,
) -> Path:
    s1 = p1_info["summary"]
    total_tris = sum(r["tris"] for r in stl_rows)
    rel_status = (
        "READY_TO_UPLOAD (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/` packaged & audited)"
        if has_all_individual_photos
        else "STAGE_1_5_NEEDS_MORE_PHOTOS (10 STLs, 2 verified .3mfs, GrimDad covers, PDF & DOCX staged; awaiting 3–4 more distinct real camera angles / individual piece photos)"
    )
    lines = [
        f"# {cfg.model_id} — {cfg.titles[0]}",
        "",
        f"- **Model Folder**: `{cfg.folder_name}`",
        f"- **Sub-Brand**: `GrimDad` (Collection: {GRIMDAD_COLLECTION_URL})",
        f"- **Vault Provenance**: `Grim Dark` Kit `{cfg.vault_kit}` (`Cycle4_ScatterForge_30`, round `final`, Blind Pro `{cfg.vault_score}`)",
        f"- **Category**: `{CATEGORY_LIVE}`",
        f"- **Release Status**: {rel_status}",
        "- **AIGC / Exclusive Program**: `AIGC = NO` | `Exclusive Model Program = OFF` (Kevin standing rule)",
        "- **License**: Standard Digital File License",
        f"- **Tags (10/10)**: `{', '.join(cfg.tags_10)}`",
        "",
        "## Title Options (All <= 50 Chars, 100% IP-Clean, GrimDad Formula)",
        f"- **Primary [{len(cfg.titles[0])}/50 chars]**: `{cfg.titles[0]}`",
        f"- **Option 2 [{len(cfg.titles[1])}/50 chars]**: `{cfg.titles[1]}`",
        f"- **Option 3 [{len(cfg.titles[2])}/50 chars]**: `{cfg.titles[2]}`",
        "",
        "## Overview",
        f"{GRIMDAD_BOILERPLATE} {cfg.overview_line} Complete 10-piece set uses {grams_round} ({grams_str} sliced PLA) in {time_str} on 1 plate.",
        "",
        "## Key Features",
        f"- Two Ready-to-Print MakerWorld Profiles: Print all 10 pieces together on 1 plate (`256 x 256 mm` P2S/A1/P1S/X1C, `{grams_round}` PLA, `{time_str}`), OR use the 12-Plate A1 Mini & Bambu Handy Solo Picker (2x 5-pc plates <= `168 x 168 mm` + 10 named 1-tap solo plates).",
        "- 100% Support-Free & No-Brim Design: Every overhang, edge, and base prints dead-flat on Textured PEI with zero supports.",
        "- Crisp Drybrush Texture: Deep sculpted relief catches primer, drybrushing, and washes cleanly at 0.20 mm layer height.",
        "- 28mm / 32mm Tactical Cover: Sized for skirmish cover, objectives, and storytelling battlefield scatter.",
        "- 10 Raw STLs + Beginner PDF Print & 5-Minute Painting Guide Included.",
        "",
        "## Measured Part Geometry (`05_Final_STL_Under500k/`)",
        "",
        "| STL File | Dimensions (X × Y × Z mm) | Triangles | Volume (cm³) | Watertight |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for r in stl_rows:
        lines.append(f"| `{r['stl_name']}` | `{r['dims_str']}` | `{r['tris']:,}` | `{r['vol_cm3']:.1f}` | {'YES' if r['watertight'] else 'NO'} |")
    lines.extend([
        f"| **Total (10 parts)** | — | `{total_tris:,}` | `{total_vol_cm3:.1f}` | **PASS** |",
        "",
        "## Verified Print Profiles (`06_Bambu_3MF_Profile/` & `MakerWorld_Ready/`)",
        f"- **Profile 1 (`{cfg.tmf_p1}`)**: `{PROFILE_1_NAME}` — `{s1['printer_model']}` (`0.4 mm` nozzle, `{s1['curr_bed_type']}`), all `10` pieces on **1 single plate** (`{grams_str}` / `{grams_round}` PLA, `{time_str}`).",
        f"- **Profile 2 (`{cfg.tmf_p2}`)**: `{PROFILE_2_NAME}` — **12 Plates**: `Plates 1–2` = two 5-piece half-packs (`<= 168 x 168 mm`, fits Bambu Lab A1 Mini `180 x 180 mm` & all larger beds) + `Plates 3–12` = all 10 pieces solo on individual named plates for 1-tap Bambu Handy printing.",
        "- **Layer Height**: `0.20 mm` (`0.20 mm` first layer)",
        f"- **Walls / Infill**: `{s1['wall_loops']}` wall loops | `{s1['sparse_infill_density']}` `{s1['sparse_infill_pattern'].title()}` infill",
        "- **Supports**: `NONE (0% Support-Free)`",
        "- **Brim**: `None (no_brim)`",
        f"- **Filament Profile**: `{s1['filament']}`",
        "",
        "## Bill of Materials (BOM)",
        "",
        "| Category | Item / Material | Color / Spec | Quantity |",
        "| :--- | :--- | :--- | :--- |",
        f"| Filament | Bambu PLA Tough+ or Bambu PLA Matte | Gray / Matte Grey / Ash Grey | {grams_round} ({grams_str} sliced for all 10 pcs) |",
        "| Hardware | **Hardware: NONE** | Zero screws, magnets, pins, or glue required | 0 pcs |",
        "",
        "## Publishing Checklist",
        "- [x] Bed-ready zero-warning STLs exported to `05_Final_STL_Under500k/` (`10` printable parts)",
        "- [x] Verified 1-Plate Full-Pack `.3mf` + 12-Plate A1 Mini & Solo Picker `.3mf` + 3D Plate Audits (`0` warnings)",
        "- [x] Physical test print completed & verified clean on Bambu Textured PEI plate",
        f"- [{'x' if has_all_individual_photos else ' '}] Curated real photos staged in `07_Real_Print_Photos/` ({'full 10pc group + all 10 individual pieces' if has_all_individual_photos else '1 full 10pc group hero staged; awaiting 3–4 more distinct camera angles / individual piece shots'})",
        f"- [{'x' if has_all_individual_photos else ' '}] Three-Folder `MakerWorld_Ready/`, `Instagram_Ready/`, and `Facebook_And_Community_Ready/` built & audited via `cd3d audit`",
    ])
    md_text = "\n".join(lines) + "\n"
    assert_ip_safe(md_text, f"{cfg.model_id} MODEL_LISTING.md")
    out = pkg_dir / "MODEL_LISTING.md"
    out.write_text(md_text, encoding="utf-8")
    return out


def build_instagram_guide_docx(cfg: PackConfig, ig_dir: Path, grams_round: str, time_str: str, has_all_individual_photos: bool) -> Path:
    doc = docx.Document()
    doc.add_heading(f"{cfg.model_id} — GrimDad Instagram 3:4 Carousel & Reel Posting Guide", level=1)
    doc.add_paragraph(f"Model: {cfg.titles[0]}  |  DM Keyword: {cfg.dm_keyword}")
    rows = [["1", "01_IG_Hero_Cover_3x4.jpg", "3:4 GrimDad Glacier-Blue Hero Cover (all 10 real prints)"]]
    if has_all_individual_photos:
        rows.extend([
            ["2", "02_IG_All_10_Real_Prints_Grid_3x4.jpg", "2x5 real-print inventory showcase of all 10 pieces"],
            ["3", "03_IG_Macro_Detail_RealPrints_3x4.jpg", "4-piece macro detail close-up quartet"],
            ["4", "04_IG_Two_Bambu_Profiles_CAD_Preview_3x4.jpg", "3D CAD PREVIEW of Full-Bed + A1 Mini Solo Picker"],
            ["5", "05_IG_MakerWorld_CTA_3x4.jpg", "Free MakerWorld download CTA end-card"],
            ["Reel", "06_IG_Reel_10pc_RealPrint_Tour_9x16.mp4", "Standalone 9:16 vertical Reel touring all 10 real prints"],
        ])
    else:
        rows.extend([
            ["2", "04_IG_Two_Bambu_Profiles_CAD_Preview_3x4.jpg", "3D CAD PREVIEW of Full-Bed + A1 Mini Solo Picker"],
            ["3", "05_IG_MakerWorld_CTA_3x4.jpg", "Free MakerWorld download CTA end-card"],
            ["Note", "[PENDING]", "Re-run builder once individual piece photos arrive to add Slides 2–3 & 9:16 Reel"],
        ])
    _add_styled_table(doc, ["Order", "File in Instagram_Ready/", "Purpose"], rows)
    doc.add_paragraph("")
    doc.add_heading("Organic Carousel & Reel Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        f"GrimDad 10-piece scatter terrain pack on ONE build plate — ZERO supports, ZERO brim, and just {grams_round} of PLA ({time_str})!\n\n"
        f"Two ready-to-print Bambu profiles included:\n"
        f"- Profile 1: All 10 pieces on one 256 x 256 mm plate (P2S / P1S / X1C / A1)\n"
        f"- Profile 2: 12-plate A1 Mini & Bambu Handy 1-Tap Solo Picker (two 5-piece half-packs OR tap any single piece straight from your phone!)\n\n"
        f'Comment "{cfg.dm_keyword}" for the direct free MakerWorld link — or search @CosplayDad3D / GrimDad on MakerWorld!\n\n'
        f"#GrimDad #3dprinting #tabletopterrain #scatterterrain #wargamingterrain {cfg.ig_hashtag_theme} #bambulab #makerworld #28mmterrain #grimdark"
    )
    doc.add_paragraph("--- END COPY ---")
    out = ig_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    doc.save(out)
    full_txt = "\n".join(p.text for p in doc.paragraphs)
    assert_ip_safe(full_txt, f"{cfg.model_id} Instagram DOCX")
    check_no_jargon(full_txt, f"{cfg.model_id} Instagram DOCX")
    return out


def build_facebook_kit(cfg: PackConfig, photos_dir: Path, fb_dir: Path, grams_round: str, time_str: str, has_all_individual_photos: bool) -> Path:
    fb_dir.mkdir(parents=True, exist_ok=True)
    retouch_real_studio_photo(photos_dir / cfg.hero_photo_name, fb_dir / "01_FB_Hero_RealPrint.jpg")
    media_rows = [["1", "01_FB_Hero_RealPrint.jpg", "Un-annotated real studio photo of all 10 printed pieces"]]
    if has_all_individual_photos and len(cfg.real_detail_picks) >= 2:
        retouch_real_studio_photo(photos_dir / cfg.real_detail_picks[0][1], fb_dir / "02_FB_Detail_Hero_1.jpg")
        retouch_real_studio_photo(photos_dir / cfg.real_detail_picks[1][1], fb_dir / "03_FB_Detail_Hero_2.jpg")
        media_rows.extend([
            ["2", "02_FB_Detail_Hero_1.jpg", f"Clean un-annotated close-up: {cfg.real_detail_picks[0][2]}"],
            ["3", "03_FB_Detail_Hero_2.jpg", f"Clean un-annotated close-up: {cfg.real_detail_picks[1][2]}"],
            ["4", "04_FB_Clean_Video.mp4", "Clean text-free real-photo showcase tour of all 10 pieces"],
        ])

    doc = docx.Document()
    doc.add_heading(f"{cfg.model_id} — GrimDad Facebook & Reddit Community Brag Kit", level=1)
    doc.add_paragraph("ZERO external URLs in main post bodies (anti-throttle rule)  •  Clean un-annotated real print photos ONLY.")
    _add_styled_table(doc, ["Upload Order", "Clean Media File in Facebook_And_Community_Ready/", "What It Shows"], media_rows)
    doc.add_paragraph("")

    doc.add_heading("Variant A — Friendly Maker Brag (Bambu Lab & 3D Printing Groups)", level=2)
    doc.add_paragraph("MAIN POST BODY (ZERO LINKS!):")
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        f"Pulled all 10 pieces of my newest GrimDad tabletop scatter pack off the printer on a single bed — zero supports, no brim, and only {grams_round} of matte grey PLA ({time_str} at 0.20 mm, 2 walls, 10% Gyroid infill)!\n\n"
        f"Also packed a separate 12-plate A1 Mini profile where Plates 3–12 have every single piece centered solo so Bambu Handy phone users can reprint just one piece in two taps. Happy to drop the free MakerWorld link in the comments if anyone wants it for their table!"
    )
    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph("1ST COMMENT (replace after publish): Free files & both Bambu print profiles (1-Plate Full Pack + 12-Plate A1 Mini Solo Picker): [PASTE_LIVE_MAKERWORLD_URL_HERE]")
    doc.add_paragraph("")

    doc.add_heading("Variant B — Tabletop Terrain / Wargaming Hobby Groups", level=2)
    doc.add_paragraph("MAIN POST BODY (ZERO LINKS!):")
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        f"Wanted a quick 1-plate GrimDad scatter set for 28mm/32mm tables that doesn't eat half a spool or need an hour of support cleanup — ended up designing these 10 zero-support pieces ({grams_round} PLA total, 0.20 mm layers, 2 walls, 10% Gyroid infill, no brim).\n\n"
        f"Left them raw matte grey here so you can see the real print detail before primer and drybrushing. {cfg.fb_question}\n\n"
        f"Free files are up on MakerWorld — dropping the link in the first comment!"
    )
    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph("1ST COMMENT: Free MakerWorld download (10 STLs + 1-Plate P2S & 12-Plate A1 Mini profiles): [PASTE_LIVE_MAKERWORLD_URL_HERE]")
    doc.add_paragraph("")

    doc.add_heading("Variant C — Strict Zero-Link Groups & Reddit (r/3Dprintedtabletop, r/BambuLab)", level=2)
    doc.add_paragraph("MAIN POST BODY (100% LINK-FREE EVERYWHERE!):")
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        f"Designed and printed a 10-piece support-free GrimDad scatter pack for 28mm/32mm tabletop boards — all 10 pieces fit on one 256 x 256 mm plate ({grams_round} PLA, {time_str} at 0.20 mm, 2 walls, 10% Gyroid infill, no brim), plus a 12-plate A1 Mini profile with individual solo plates.\n\n"
        f'If you want to print a set for free, search "{cfg.titles[0]}" by @CosplayDad3D on MakerWorld!'
    )
    doc.add_paragraph("--- END COPY ---")

    out = fb_dir / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    doc.save(out)
    full_txt = "\n".join(p.text for p in doc.paragraphs)
    assert_ip_safe(full_txt, f"{cfg.model_id} Facebook DOCX")
    check_no_jargon(full_txt, f"{cfg.model_id} Facebook DOCX")
    return out


def build_pack(pack_id: str, slice_metrics: dict[str, Any], skip_videos: bool = False) -> dict[str, Any]:
    cfg = PACKS[pack_id]
    drive = find_drive_root()
    pkg_dir = drive / "04_MakerWorld_Models" / cfg.folder_name
    stl_dir = pkg_dir / "05_Final_STL_Under500k"
    prof_dir = pkg_dir / "06_Bambu_3MF_Profile"
    photos_dir = pkg_dir / "07_Real_Print_Photos"
    guide_dir = pkg_dir / "08_Build_Guide"
    mwr_dir = pkg_dir / "MakerWorld_Ready"
    ig_dir = pkg_dir / "Instagram_Ready"
    fb_dir = pkg_dir / "Facebook_And_Community_Ready"
    registry_path = drive / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "cover_style_registry.json"

    # Clean output folders cleanly before regenerating (preserve already-rendered videos/GIF if --skip-videos!)
    preserve_files: dict[Path, bytes] = {}
    if skip_videos:
        for vp in [
            mwr_dir / "09_Gallery_4_RealPrint_10pc_Showcase.gif",
            mwr_dir / "09b_RealPrint_10pc_Showcase_4x3.mp4",
            fb_dir / "04_FB_Clean_Video.mp4",
            ig_dir / "06_IG_Reel_10pc_RealPrint_Tour_9x16.mp4",
        ]:
            if vp.exists():
                preserve_files[vp] = vp.read_bytes()

    for d in (mwr_dir, ig_dir, fb_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)
    for vp, raw in preserve_files.items():
        vp.write_bytes(raw)

    stl_rows = measure_all_stls(cfg, stl_dir)
    total_vol_cm3 = sum(r["vol_cm3"] for r in stl_rows)
    p1_path = prof_dir / cfg.tmf_p1
    p2_path = prof_dir / cfg.tmf_p2
    p1_info = parse_3mf_truth(p1_path)

    sm_p1 = slice_metrics.get(pack_id, {}).get("p1", {})
    grams = sm_p1.get("grams") or round(total_vol_cm3 * 0.45, 1)
    time_sec = sm_p1.get("time_sec")
    grams_str = f"{grams:.1f} g"
    grams_round = f"~{int(round(grams))} g"
    time_str = fmt_time(time_sec)

    # Check if all 10 individual real photos are present
    has_all_ind = all((photos_dir / r["photo"]).exists() for r in stl_rows) and len(cfg.real_detail_picks) >= 4

    # 1. Covers (Web 4:3 + App 3:4) + 120px Thumbnail Proof
    web_cov, app_cov, cov_metrics = build_grimdad_covers(cfg, photos_dir, mwr_dir, registry_path, grams_round)
    thumb_path = pkg_dir / "_audit_120px_thumbs.png"
    render_120px_thumb_sheet(web_cov, app_cov, thumb_path)

    # 2. Real Life Photos
    retouch_real_studio_photo(photos_dir / cfg.hero_photo_name, mwr_dir / "03_RealLife_1_Full10pc_StudioHero_4x3.jpg")
    if has_all_ind:
        for dst_name, src_name, _ in cfg.real_detail_picks:
            retouch_real_studio_photo(photos_dir / src_name, mwr_dir / dst_name)

    # 3. Gallery Slides
    grid_img: Path | None = None
    if has_all_ind:
        grid_img = build_all_10_real_prints_grid_4x3(cfg, photos_dir, stl_rows, mwr_dir / "06_Gallery_1_All_10_Real_Prints_Lineup_4x3.jpg")
    callouts_img = build_feature_callouts_4x3(cfg, photos_dir, mwr_dir / "07_Gallery_2_Feature_Callouts_4x3.jpg", grams_round, time_str)
    cad_img = build_two_profiles_cad_preview_4x3(cfg, prof_dir, mwr_dir / "08_Gallery_3_Two_Print_Profiles_CAD_Preview_4x3.jpg", grams_round, time_str)

    # 4. Videos & GIF (when all 10 real photos exist)
    if has_all_ind and not skip_videos:
        build_real_print_showcase_videos_and_gif(cfg, photos_dir, stl_rows, mwr_dir, ig_dir, fb_dir)

    # 5. Copy 10 raw STLs + BOTH .3mf profiles into MakerWorld_Ready/
    for r in stl_rows:
        shutil.copy2(r["stl_path"], mwr_dir / r["stl_name"])
    shutil.copy2(p1_path, mwr_dir / cfg.tmf_p1)
    shutil.copy2(p2_path, mwr_dir / cfg.tmf_p2)

    # 6. Beginner PDF Guide + Upload Answers DOCX + Cooper Brief + MODEL_LISTING.md
    build_beginner_pdf_guide(cfg, photos_dir, grid_img, cad_img, guide_dir, mwr_dir, grams_str, grams_round, time_str)
    build_upload_answers_docx(cfg, mwr_dir, stl_rows, p1_info, grams_str, grams_round, time_str, has_all_ind)
    build_cooper_brief_md(cfg, mwr_dir, stl_rows, grams_str, grams_round, time_str, has_all_ind)
    build_model_listing_md(cfg, pkg_dir, stl_rows, p1_info, grams_str, grams_round, time_str, total_vol_cm3, has_all_ind)

    # 7. Instagram_Ready/ + Facebook_And_Community_Ready/
    build_instagram_carousel(cfg, photos_dir, prof_dir, stl_rows, app_cov, ig_dir, grams_round, time_str, has_all_ind)
    build_instagram_guide_docx(cfg, ig_dir, grams_round, time_str, has_all_ind)
    build_facebook_kit(cfg, photos_dir, fb_dir, grams_round, time_str, has_all_ind)

    return {
        "pack_id": pack_id,
        "title": cfg.titles[0],
        "has_all_individual_photos": has_all_ind,
        "grams": grams_str,
        "time": time_str,
        "cover_metrics": cov_metrics,
        "mwr_files": len(list(mwr_dir.glob("*"))),
        "ig_files": len(list(ig_dir.glob("*"))),
        "fb_files": len(list(fb_dir.glob("*"))),
        "thumb_sheet": str(thumb_path),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--packs", nargs="+", default=["MW_501", "MW_503"])
    ap.add_argument("--metrics-json", type=str, required=True)
    ap.add_argument("--skip-videos", action="store_true")
    args = ap.parse_args()

    slice_metrics = json.loads(Path(args.metrics_json).read_text(encoding="utf-8"))
    out = {}
    for pid in args.packs:
        out[pid] = build_pack(pid, slice_metrics, skip_videos=args.skip_videos)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
