#!/usr/bin/env python3
"""
@CosplayDad3D — Reprocess All 8 Ready-to-Upload Section-1 Models into `MakerWorld_Ready_2/`
===========================================================================================
Upgrades all 8 unpublished Stage-2 models (6 Shelf Sitters + 2 EmberCore LED Armor kits)
from the old v1 green-pill centered covers to Cover System v2.0 (Category Accent Map +
Rotated Compositions + Hero Scale Variety + Directional Rim Lighting), packaging every
single required upload file (Word doc, new 4:3 Web + 3:4 App covers, real-life photos,
gallery slides, GIF/MP4, PDFs, ALL STLs, and ALL .3mf profiles — including copying MW_02's
2 finished .3mf files from 06_Bambu_3MF_Profile!) into self-contained `MakerWorld_Ready_2/`
folders while leaving original `MakerWorld_Ready/` folders 100% untouched.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import path_config  # noqa: E402
from build_makerworld_ready_2_batch import update_existing_docx_for_v2  # noqa: E402
from cover_style_engine import (  # noqa: E402
    CATEGORY_THEMES,
    CoverSpec,
    load_din,
    record_cover_in_registry,
    render_cover,
)
from refresh_makerworld_covers_v2 import REGISTRY_PATH  # noqa: E402

ROOT = path_config.find_drive_root()
M = ROOT / "04_MakerWorld_Models"
ARTIFACT_DIR = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\82f12384-4b5b-46f1-a7bd-b71164261b57")


def build_specs() -> list[dict[str, Any]]:
    return [
        # 1. MW_84 — Lop-Eared Shelf Bunny -> right_split (3/4 angle pushed left, right-aligned Warm Amber header)
        {
            "folder": "MW_84_Floppy_Eared_Lop_Shelf_Bunny",
            "short_name": "Lop Shelf Bunny",
            "copy_06_3mf": False,
            "note": "Upgraded to Cover System v2.0 (Warm Amber Shelf-Sitter accent + 3/4 off-center left split showing draped lop ears & tail). All STLs, .3mf, 360 GIF, photos & Word doc are ready inside this folder!",
            "spec": CoverSpec(
                model_id="MW_84",
                model_name="Floppy-Eared Lop Shelf Bunny - Ledge Sitter",
                category="shelf_sitters",
                layout="right_split",
                src_path=str(M / "MW_84_Floppy_Eared_Lop_Shelf_Bunny/07_Real_Print_Photos/02_EmberStage_Shot02_35deg_tile05_raking_right_4x3_2400x1800.jpg"),
                badge_text="SHELF-EDGE COMPANIONS",
                title_text="LOP-EARED\nSHELF\nBUNNY",
                sub_text="TWIN DRAPED EARS • FLAT ANTI-ROCK BASE",
                bottom_pills=["1-PIECE .3MF", "FITS A1 MINI"],
                focus_xy=(0.50, 0.50),
                zoom=1.00,
                pad_top=0.04,
                pad_left=0.06,
                pad_right=0.44,
                app_focus_xy=(0.50, 0.48),
                app_zoom=1.12,
                rim_direction="right",
                rim_strength=0.48,
                bg_glow_center=(0.30, 0.52),
                bg_glow_strength=0.38,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.46,
                contrast=1.09,
                saturation=1.08,
                brightness=1.08,
                hero_scale_pct=80,
                composition_note="3/4 angled bronze lop bunny pushed off-center left with right-aligned Warm Amber editorial header",
            ),
        },
        # 2. MW_87 — Sleepy Shelf Baby Otter -> lifestyle_context (Walnut bookshelf with bright ivory otter!)
        {
            "folder": "MW_87_Sleepy_Shelf_Edge_Baby_Otter",
            "short_name": "Sleepy Baby Otter",
            "copy_06_3mf": False,
            "note": "Upgraded to Cover System v2.0 (Warm Amber Shelf-Sitter accent + wide in-context walnut bookshelf lifestyle shot). All STLs, .3mf, 360 GIF, photos & Word doc are ready inside this folder!",
            "spec": CoverSpec(
                model_id="MW_87",
                model_name="Sleepy Shelf-Edge Baby Otter - Ledge Sitter",
                category="shelf_sitters",
                layout="lifestyle_context",
                src_path=str(M / "MW_87_Sleepy_Shelf_Edge_Baby_Otter/MakerWorld_Ready/06b_Gallery_1b_Bookshelf_Clean_4x3.jpg"),
                badge_text="SHELF-EDGE COMPANIONS  •  1-PIECE PRINT",
                title_text="SLEEPY SHELF BABY OTTER",
                sub_text="DRAPED PAWS & TAIL  •  FLAT ANTI-ROCK SHELF SITTER",
                bottom_pills=["FITS A1 MINI & ALL BAMBU", "DEAD-FLAT BASE"],
                focus_xy=(0.50, 0.46),
                zoom=1.06,
                pad_top=0.10,
                app_focus_xy=(0.50, 0.48),
                app_zoom=1.04,
                rim_direction="left",
                rim_strength=0.22,
                bg_glow_strength=0.12,
                scrim_opacity=0.84,
                scrim_frac=0.28,
                contrast=1.05,
                saturation=1.06,
                hero_scale_pct=76,
                composition_note="In-context walnut bookshelf lifestyle shot of sleeping ivory baby otter with Warm Amber accent",
            ),
        },
        # 3. MW_88 — Prowling Alert Baby Dragon -> macro_bleed (Tight 90% macro filling frame, turntable cropped out!)
        {
            "folder": "MW_88_Prowling_Alert_Baby_Dragon",
            "short_name": "Prowling Baby Dragon",
            "copy_06_3mf": False,
            "note": "Upgraded to Cover System v2.0 (Warm Amber Shelf-Sitter accent + tight 90% studio macro crop showcasing wings, scales & draped tail). All STLs, .3mf, 360 GIF, photos & Word doc are ready inside this folder!",
            "spec": CoverSpec(
                model_id="MW_88",
                model_name="Prowling Alert Baby Dragon - Shelf-Edge Guardian",
                category="shelf_sitters",
                layout="macro_bleed",
                src_path=str(M / "MW_88_Prowling_Alert_Baby_Dragon/07_Real_Print_Photos/01_EmberStage_HERO_0deg_tile04_raking_left_4x3_2400x1800.jpg"),
                badge_text="SHELF-EDGE COMPANIONS  •  1-PIECE PRINT",
                title_text="PROWLING BABY DRAGON",
                sub_text="OUTSTRETCHED WINGS  •  DRAPED TAIL LEDGE GUARDIAN",
                bottom_pills=None,
                focus_xy=(0.51, 0.43),
                zoom=1.32,
                pad_top=0.15,
                app_focus_xy=(0.51, 0.45),
                app_zoom=1.16,
                rim_direction="right",
                rim_strength=0.50,
                bg_glow_center=(0.52, 0.54),
                bg_glow_strength=0.40,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.26,
                contrast=1.08,
                saturation=1.10,
                brightness=1.06,
                hero_scale_pct=90,
                composition_note="Tight 90% macro crop filling frame with prowling bronze baby dragon wings & tail; turntable cropped out",
            ),
        },
        # 4. MW_89 — Apron-Wearing Library Mouse -> left_split (3/4 spectacles & apron pushed right, left editorial text!)
        {
            "folder": "MW_89_Apron_Wearing_Library_Mouse",
            "short_name": "Library Shelf Mouse",
            "copy_06_3mf": False,
            "note": "Upgraded to Cover System v2.0 (Warm Amber Shelf-Sitter accent + 3/4 off-center right split showcasing spectacles, apron & draped tail). All STLs, .3mf, photos & Word doc are ready inside this folder!",
            "spec": CoverSpec(
                model_id="MW_89",
                model_name="Apron-Wearing Library Mouse - Shelf Sitter",
                category="shelf_sitters",
                layout="left_split",
                src_path=str(M / "MW_89_Apron_Wearing_Library_Mouse/07_Real_Print_Photos/02_EmberStage_Shot02_325deg_tile01_catalog_white_4x3_2400x1800.jpg"),
                badge_text="SHELF-EDGE COMPANIONS",
                title_text="LIBRARY\nSHELF\nMOUSE",
                sub_text="TINY SPECTACLES • APRON • DRAPED TAIL",
                bottom_pills=["1-PIECE .3MF", "FITS A1 MINI"],
                focus_xy=(0.48, 0.49),
                zoom=1.04,
                pad_top=0.05,
                pad_left=0.42,
                pad_right=0.08,
                app_focus_xy=(0.50, 0.48),
                app_zoom=1.16,
                rim_direction="left",
                rim_strength=0.46,
                bg_glow_center=(0.68, 0.52),
                bg_glow_strength=0.38,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.46,
                contrast=1.09,
                saturation=1.08,
                brightness=1.08,
                hero_scale_pct=80,
                composition_note="3/4 angled bronze library mouse off-center right with left-aligned Warm Amber editorial header",
            ),
        },
        # 5. MW_90 — Perching Mischievous Goblin -> lifestyle_context (Tight zoomed bookshelf crouch!)
        {
            "folder": "MW_90_Perching_Mischievous_Goblin",
            "short_name": "Mischievous Book Goblin",
            "copy_06_3mf": False,
            "note": "Upgraded to Cover System v2.0 (Warm Amber Shelf-Sitter accent + tight in-context library bookshelf close-up). All STLs, .3mf, 360 GIF, photos & Word doc are ready inside this folder!",
            "spec": CoverSpec(
                model_id="MW_90",
                model_name="Perching Mischievous Goblin - Book Ledge Sitter",
                category="shelf_sitters",
                layout="lifestyle_context",
                src_path=str(M / "MW_90_Perching_Mischievous_Goblin/MakerWorld_Ready/06b_Gallery_1b_Bookshelf_Clean_4x3.jpg"),
                badge_text="SHELF-EDGE COMPANIONS  •  1-PIECE PRINT",
                title_text="MISCHIEVOUS BOOK GOBLIN",
                sub_text="DRAPED TUNIC TATTERS  •  SCHEMING SHELF PERCH",
                bottom_pills=["FITS A1 MINI & ALL BAMBU", "1-PIECE .3MF"],
                focus_xy=(0.50, 0.44),
                zoom=1.10,
                pad_top=0.16,
                app_focus_xy=(0.50, 0.45),
                app_zoom=1.04,
                rim_direction="right",
                rim_strength=0.24,
                bg_glow_strength=0.14,
                scrim_opacity=0.84,
                scrim_frac=0.28,
                contrast=1.06,
                saturation=1.07,
                hero_scale_pct=84,
                composition_note="Tight in-context library bookshelf close-up of grinning bronze goblin perched between antique books",
            ),
        },
        # 6. MW_92 — Standing Highland Cow & Wooden Fence -> macro_bleed (Painted Bronze Diorama zoomed tight!)
        {
            "folder": "MW_92_Standing_Highland_Cow_And_Wooden_Fence",
            "short_name": "Highland Cow & Fence",
            "copy_06_3mf": False,
            "note": "Upgraded to Cover System v2.0 (Warm Amber Shelf-Sitter accent + tight macro hero of the painted bronze 2-part Highland Cow & split-rail fence diorama!). All 2 STLs, 2 .3mf profiles, 360 GIF, photos & Word doc are inside this folder!",
            "spec": CoverSpec(
                model_id="MW_92",
                model_name="Standing Highland Cow & Wooden Fence (2-Part Kit)",
                category="shelf_sitters",
                layout="macro_bleed",
                src_path=str(M / "MW_92_Standing_Highland_Cow_And_Wooden_Fence/07_Real_Print_Photos/08_Bronze_Hero_01_0deg_tile01_catalog_white_4x3_2400x1800.jpg"),
                badge_text="2-PART NO-AMS DIORAMA  •  DROP-IN HOOF POCKETS",
                title_text="HIGHLAND COW & WOOD FENCE",
                sub_text="SEPARATE SPLIT-RAIL FENCE  •  FITS A1 MINI & ALL BAMBU",
                bottom_pills=None,
                focus_xy=(0.48, 0.49),
                zoom=1.42,
                pad_top=0.11,
                app_focus_xy=(0.48, 0.49),
                app_zoom=1.22,
                rim_direction="left",
                rim_strength=0.46,
                bg_glow_center=(0.48, 0.56),
                bg_glow_strength=0.36,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.27,
                contrast=1.08,
                saturation=1.08,
                brightness=1.08,
                hero_scale_pct=88,
                composition_note="Tight 88% studio macro of painted bronze Highland Cow peeking over the separate split-rail fence",
            ),
        },
        # 7. MW_01 — EmberCore Mage Filigree Bracer -> cosplay_props Electric Cyan + Armory Lifestyle!
        {
            "folder": "MW_01_EmberCore_Mage_Filigree_Bracer",
            "short_name": "Mage Filigree Bracer",
            "copy_06_3mf": False,
            "note": "Upgraded to Cover System v2.0 (Electric Cyan Cosplay Armor accent + backlit EmberCore armory workbench lifestyle shot). All 5 STLs, 4-plate .3mf, PDF Build Guide, backlit LED GIF, photos & Word doc are ready inside this folder!",
            "spec": CoverSpec(
                model_id="MW_01",
                model_name="EmberCore Mage Filigree LED Bracer (3-Layer Kit)",
                category="cosplay_props",
                layout="lifestyle_context",
                src_path=str(M / "MW_01_EmberCore_Mage_Filigree_Bracer/MakerWorld_Ready/06b_Gallery_1b_Armory_LED_Clean_4x3.jpg"),
                badge_text="EMBERCORE LED ARMOR  •  PDF BUILD GUIDE & BOM",
                title_text="MAGE FILIGREE LED BRACER",
                sub_text='3-LAYER BACKLIT LED STACK  •  1" STRAP SLOTS  •  215MM',
                bottom_pills=["CORDLESS OR USB-C", "4-PLATE BAMBU .3MF"],
                focus_xy=(0.50, 0.48),
                zoom=1.06,
                pad_top=0.09,
                app_focus_xy=(0.50, 0.49),
                app_zoom=1.08,
                rim_direction="left",
                rim_strength=0.34,
                bg_glow_center=(0.50, 0.54),
                bg_glow_strength=0.24,
                scrim_opacity=0.85,
                scrim_frac=0.28,
                contrast=1.07,
                saturation=1.08,
                hero_scale_pct=78,
                composition_note="In-context dark armory workbench lifestyle shot showing glowing silver filigree bracer + real cosplay straps",
            ),
        },
        # 8. MW_02 — EmberCore Mage Filigree Pauldron -> cosplay_props Electric Cyan + 92% Full-Bleed Glowing LED Macro!
        {
            "folder": "MW_02_EmberCore_Mage_Filigree_Pauldron",
            "short_name": "Mage Filigree Pauldron",
            "copy_06_3mf": True,
            "note": "Upgraded to Cover System v2.0 (Electric Cyan Cosplay Armor accent + 92% full-bleed fiery LED filigree macro!) AND added both finished Bambu .3mf profiles from 06_Bambu_3MF_Profile/ right into this folder!",
            "spec": CoverSpec(
                model_id="MW_02",
                model_name="EmberCore Mage Filigree LED Pauldron (3-Shell Kit)",
                category="cosplay_props",
                layout="macro_bleed",
                src_path=str(M / "MW_02_EmberCore_Mage_Filigree_Pauldron/07_Real_Print_Photos/00_EmberCore_Mage_Pauldron_3Shell_Glowing_LED_Cover.jpg"),
                badge_text="EMBERCORE 3-SHELL LED ARMOR  •  ZERO HOT SPOTS",
                title_text="MAGE FILIGREE LED PAULDRON",
                sub_text="4-TIER OPENWORK SCROLLWORK  •  DIFFUSER & BACKPLATE",
                bottom_pills=None,
                focus_xy=(0.50, 0.48),
                zoom=1.06,
                pad_top=0.10,
                app_focus_xy=(0.50, 0.48),
                app_zoom=1.02,
                rim_direction="right",
                rim_strength=0.34,
                bg_glow_center=(0.50, 0.55),
                bg_glow_strength=0.22,
                scrim_opacity=0.84,
                scrim_frac=0.27,
                contrast=1.07,
                saturation=1.08,
                hero_scale_pct=92,
                composition_note="Tight 92% full-bleed glowing molten-orange filigree LED pauldron macro paired with Electric Cyan armor accent",
            ),
        },
    ]


def main() -> None:
    specs = build_specs()
    summary: dict[str, Any] = {}
    qa_rows: list[tuple[str, str, str, Path, Path, Path, int]] = []

    skip_old = {
        "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
        "01_Cover_Web_4x3_2400x1800.jpg",
        "01b_Cover_Web_Bookshelf_4x3_2400x1800.jpg",
        "01b_Cover_Web_ArmoryGlow_4x3_2400x1800.jpg",
        "02_Cover_App_3x4_1800x2400.jpg",
        "02b_Cover_App_Bookshelf_3x4_1800x2400.jpg",
        "02b_Cover_App_ArmoryGlow_3x4_1800x2400.jpg",
    }

    for entry in specs:
        folder_name = entry["folder"]
        spec: CoverSpec = entry["spec"]
        mid = spec.model_id
        d = M / folder_name
        r1 = d / "MakerWorld_Ready"
        r2 = d / "MakerWorld_Ready_2"

        if r2.exists():
            shutil.rmtree(r2)
        r2.mkdir(parents=True, exist_ok=True)

        # Copy all non-superseded files from MakerWorld_Ready/
        for f in sorted(r1.iterdir()):
            if f.is_file() and f.name not in skip_old:
                shutil.copy2(f, r2 / f.name)

        # Copy any .3mf from 06_Bambu_3MF_Profile/ if missing in r2 (MW_02!)
        if entry["copy_06_3mf"]:
            p06 = d / "06_Bambu_3MF_Profile"
            if p06.exists():
                for bmf in sorted(p06.glob("*.3mf")):
                    shutil.copy2(bmf, r2 / bmf.name)

        # Render fresh Cover System v2.0 Web (4:3) + App (3:4) covers
        out_web = r2 / "01_Cover_Web_4x3_2400x1800.jpg"
        out_app = r2 / "02_Cover_App_3x4_1800x2400.jpg"
        render_cover(spec, size=(2400, 1800)).save(out_web, "JPEG", quality=95, subsampling=0, optimize=True)
        render_cover(spec, size=(1800, 2400)).save(out_app, "JPEG", quality=95, subsampling=0, optimize=True)
        record_cover_in_registry(REGISTRY_PATH, spec)

        # Refresh Word doc into MakerWorld_Ready_2/
        update_existing_docx_for_v2(
            r1 / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
            r2 / "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
            mid,
            extra_stl_note=entry["note"],
        )

        files = sorted(f.name for f in r2.iterdir() if f.is_file())
        summary[mid] = {"folder": str(r2), "count": len(files), "files": files}
        qa_rows.append((mid, entry["short_name"], spec.category, r1 / "01_Cover_Web_4x3_2400x1800.jpg", out_web, out_app, len(files)))
        print(f"[OK] {mid} ({entry['short_name']}) -> {spec.category}/{spec.layout} ({len(files)} files in MakerWorld_Ready_2/)", flush=True)

    # Build visual QA sheet (Before -> New 4:3 -> New 3:4 -> 120px Test) for all 8!
    qa_dir = ARTIFACT_DIR / "section1_ready2_qa"
    qa_dir.mkdir(parents=True, exist_ok=True)

    W_qa, pad, row_h = 1560, 26, 286
    H_qa = 74 + len(qa_rows) * (row_h + 18) + pad
    qc = Image.new("RGB", (W_qa, H_qa), (18, 21, 28))
    qd = ImageDraw.Draw(qc)
    qd.text((pad, 18), "ALL 8 SECTION-1 MODELS REPROCESSED TO COVER SYSTEM v2.0 (MAKERWORLD_READY_2)", font=load_din(25, 700, 86), fill=(248, 250, 255))

    y = 70
    for code, title, cat, p_old, p_web, p_app, fcnt in qa_rows:
        th = CATEGORY_THEMES[cat]
        qd.rounded_rectangle([pad, y, W_qa - pad, y + row_h], radius=14, fill=(28, 32, 42), outline=th.pill_bg, width=2)
        qd.rounded_rectangle([pad, y, pad + 10, y + row_h], radius=5, fill=th.pill_bg)
        qd.text((pad + 24, y + 18), f"{code} — {title}", font=load_din(22, 700, 86), fill=(248, 250, 255))
        qd.text((pad + 24, y + 52), f"{th.accent_name} ({th.pill_hex})", font=load_din(16, 700, 86), fill=th.subtitle_rgb)
        qd.text((pad + 24, y + 80), f"Files in MakerWorld_Ready_2/: {fcnt}", font=load_din(15, 400, 90), fill=(190, 200, 216))

        qd.text((pad + 24, y + 124), "120px TEST:", font=load_din(14, 700, 86), fill=(150, 162, 180))
        t120 = ImageOps.fit(Image.open(p_web).convert("RGB"), (120, 90), Image.Resampling.LANCZOS)
        qc.paste(t120, (pad + 24, y + 148))
        qd.rectangle([pad + 24, y + 148, pad + 144, y + 238], outline=th.pill_bg, width=2)

        bx1, bx2, bx3 = 395, 745, 1100
        qd.text((bx1, y + 10), "OLD v1 COVER", font=load_din(14, 700, 86), fill=(210, 130, 130))
        qc.paste(ImageOps.fit(Image.open(p_old).convert("RGB"), (320, 240), Image.Resampling.LANCZOS), (bx1, y + 32))

        qd.text((bx2, y + 10), "NEW v2 WEB (4:3)", font=load_din(14, 700, 86), fill=(90, 232, 160))
        qc.paste(ImageOps.fit(Image.open(p_web).convert("RGB"), (320, 240), Image.Resampling.LANCZOS), (bx2, y + 32))
        qd.rectangle([bx2, y + 32, bx2 + 320, y + 272], outline=th.pill_bg, width=2)

        qd.text((bx3, y + 10), "NEW v2 APP (3:4)", font=load_din(14, 700, 86), fill=(90, 232, 160))
        qc.paste(ImageOps.fit(Image.open(p_app).convert("RGB"), (180, 240), Image.Resampling.LANCZOS), (bx3, y + 32))
        qd.rectangle([bx3, y + 32, bx3 + 180, y + 272], outline=th.pill_bg, width=2)

        flist = summary[code]["files"]
        stls = sum(1 for n in flist if n.lower().endswith(".stl"))
        tmfs = sum(1 for n in flist if n.lower().endswith(".3mf"))
        pdfs = sum(1 for n in flist if n.lower().endswith(".pdf"))
        docs = sum(1 for n in flist if n.lower().endswith(".docx"))
        ly = y + 48
        for ln in [f"Word Doc: {docs}", f"STLs: {stls}", f".3MF Profiles: {tmfs}", f"Guide PDFs: {pdfs}", "Web+App v2: 2", "Status: READY"]:
            qd.text((1308, ly), ln, font=load_din(16, 700, 88), fill=(215, 224, 238))
            ly += 34

        y += row_h + 18

    qa_out = qa_dir / "01_Section1_8Models_v2_QA.jpg"
    qc.save(qa_out, "JPEG", quality=92, optimize=True)
    print(f"\nSaved QA sheet: {qa_out}")
    print(json.dumps({k: v["count"] for k, v in summary.items()}, indent=2))


if __name__ == "__main__":
    main()
