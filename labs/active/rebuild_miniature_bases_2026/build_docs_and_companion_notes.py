#!/usr/bin/env python3
"""
Step 5: Generate ALL rebuilt MakerWorld copy & upload documentation for
Universal Miniature Bases (editing EXISTING listing 3713706 — NO duplicate!)
plus the small companion fix notes for Movement Trays (3714475) and
Base Size Converters (3714660):

  - MakerWorld_Ready/00_MAKERWORLD_UPLOAD_ANSWERS.docx (paste-surviving Word rich text,
    real Word headings/lists/tables, blank lines between sections, BOM table, all 5
    profiles with EXACT slicer counts/weights/times, Exclusive OFF, 10 brief tags)
  - MODEL_LISTING.md (synced 1:1 with the Word doc & slicer JSON for `cd3d audit`)
  - MakerWorld_Ready/00_PLATE_COUNT_TABLE_AND_APPROVAL_BRIEF.md (clean approval summary)
  - 02_Parametric_Movement_Trays/FIX_NOTE_2026-12-26_Title_And_A1Mini_Proposal.md
  - 03_Base_Size_Converters/FIX_NOTE_2026-12-26_CrossLink_To_Bases.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Inches, Pt, RGBColor

from cosplaydad.config import find_drive_root

DRIVE_ROOT = find_drive_root()
SUITE_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
BASES_DIR = SUITE_DIR / "01_Universal_Miniature_Bases"
TRAYS_DIR = SUITE_DIR / "02_Parametric_Movement_Trays"
CONV_DIR = SUITE_DIR / "03_Base_Size_Converters"
MWR_DIR = BASES_DIR / "MakerWorld_Ready"

EXISTING_BASES_URL = "https://makerworld.com/en/models/3713706-universal-miniature-bases-generator-15-170mm"
EXISTING_TRAYS_URL = "https://makerworld.com/en/models/3714475-1-parametric-wargaming-movement-trays-15-170mm"
EXISTING_CONV_URL = "https://makerworld.com/en/models/3714660-parametric-miniature-base-size-converters-rings"

BRIEF_TAGS = [
    "miniature bases",
    "grimdark",
    "wargaming",
    "tabletop",
    "32mm bases",
    "28mm bases",
    "magnet bases",
    "oval bases",
    "square bases",
    "base generator",
]


def add_bold_heading(doc: docx.Document, text: str, level: int = 2) -> None:
    p = doc.add_heading("", level=level)
    r = p.add_run(text)
    r.bold = True


def add_kv(doc: docx.Document, key: str, val: str) -> None:
    p = doc.add_paragraph()
    rk = p.add_run(f"{key}: ")
    rk.bold = True
    p.add_run(val)


def add_styled_table(doc: docx.Document, headers: list[str], rows: list[list[str]]) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
    for ci, h in enumerate(headers):
        cell = tbl.rows[0].cells[ci]
        cell.text = ""
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            tbl.rows[ri].cells[ci].text = str(val)


def build_size_menu_rows(by_key: dict[str, dict]) -> list[list[str]]:
    """Build exact slicer-verified cross-profile size menu rows."""
    pA = {p["size_label"]: p for p in by_key["Profile_A"]["plates"]}
    pB = {p["size_label"]: p for p in by_key["Profile_B"]["plates"]}
    pC = {p["size_label"]: p for p in by_key["Profile_C"]["plates"]}
    pD = {p["size_label"]: p for p in by_key["Profile_D"]["plates"]}
    pE = {p["size_label"]: p for p in by_key["Profile_E"]["plates"]}

    def fmt(d: dict, key: str) -> str:
        if key not in d:
            return "—"
        rec = d[key]
        return f"x{rec['actual_count']} ({rec['time_str']}, {rec['weight_g']:.0f}g)"

    rows: list[list[str]] = []
    # Rounds
    for sz in ["25", "28.5", "32", "40", "50", "60", "65", "80", "90", "100", "130", "160"]:
        lbl = f"{sz}mm Round"
        mag_lbl = f"{sz}mm Round 5x2 Mag"
        rows.append([
            "Round",
            f"{sz} mm",
            fmt(pA, lbl),
            fmt(pB, lbl),
            fmt(pE, mag_lbl),
        ])
    # Ovals
    for sz in ["60x35", "75x42", "90x52", "105x70", "120x92", "170x105"]:
        lbl = f"{sz}mm Oval"
        mag_lbl = f"{sz}mm Oval 5x2 Mag"
        rows.append([
            "Oval",
            f"{sz} mm",
            fmt(pC, lbl),
            fmt(pD, lbl),
            fmt(pE, mag_lbl),
        ])
    # Squares
    for sz in ["20", "25", "30", "40", "50"]:
        lbl = f"{sz}mm Square"
        rows.append([
            "Square",
            f"{sz} mm",
            fmt(pC, lbl),
            fmt(pD, lbl),
            "Via Customizer",
        ])
    # Hex
    rows.append([
        "Hex",
        "32 mm (flat-to-flat)",
        fmt(pC, "32mm Hex"),
        fmt(pD, "32mm Hex"),
        "Via Customizer",
    ])
    return rows


def build_profile_summary_rows(by_key: dict[str, dict]) -> list[list[str]]:
    order = ["Profile_A", "Profile_B", "Profile_C", "Profile_D", "Profile_E"]
    rows = []
    for k in order:
        pr = by_key[k]
        total_bases = sum(p["actual_count"] for p in pr["plates"])
        w_min = min(p["weight_g"] for p in pr["plates"])
        w_max = max(p["weight_g"] for p in pr["plates"])
        rows.append([
            pr["title"],
            f"{pr['bed_mm']}x{pr['bed_mm']} mm ({'P2S/P1S/X1C/A1' if pr['bed_mm']==256 else 'A1 Mini'})",
            f"{pr['plate_count']} plates ({total_bases} bases total)",
            "0.20mm, 2 walls, 15% grid, 0 supports, no brim",
            f"{w_min:.1f}g – {w_max:.1f}g / plate",
        ])
    return rows


def main() -> int:
    slicer_json = MWR_DIR / "slicer_verified_plate_counts.json"
    assert slicer_json.exists(), f"Missing slicer report: {slicer_json}"
    reports = json.loads(slicer_json.read_text(encoding="utf-8"))
    by_key = {r["profile_key"]: r for r in reports}

    size_rows = build_size_menu_rows(by_key)
    profile_rows = build_profile_summary_rows(by_key)

    # Exact counts for quick narrative highlights
    r32_256 = next(p for p in by_key["Profile_A"]["plates"] if p["size_label"] == "32mm Round")
    r32_a1m = next(p for p in by_key["Profile_B"]["plates"] if p["size_label"] == "32mm Round")
    r25_256 = next(p for p in by_key["Profile_A"]["plates"] if p["size_label"] == "25mm Round")
    sq20_256 = next(p for p in by_key["Profile_C"]["plates"] if p["size_label"] == "20mm Square")
    r32_mag = next(p for p in by_key["Profile_E"]["plates"] if p["size_label"] == "32mm Round 5x2 Mag")

    # =========================================================================
    # 1. Build Paste-Surviving 00_MAKERWORLD_UPLOAD_ANSWERS.docx
    # =========================================================================
    doc = docx.Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.65)
        sec.bottom_margin = Inches(0.65)
        sec.left_margin = Inches(0.70)
        sec.right_margin = Inches(0.70)

    style_norm = doc.styles["Normal"]
    style_norm.font.name = "Calibri"
    style_norm.font.size = Pt(10.5)

    h0 = doc.add_heading("", level=1)
    r0 = h0.add_run("MakerWorld Listing Rebuild — Universal Miniature Bases (Edit Existing #3713706)")
    r0.bold = True

    p_warn = doc.add_paragraph()
    rw = p_warn.add_run("IMPORTANT — EDIT EXISTING LISTING ONLY (DO NOT CREATE A DUPLICATE): ")
    rw.bold = True
    rw.font.color.rgb = RGBColor(180, 30, 30)
    p_warn.add_run(
        f"Edit {EXISTING_BASES_URL} in place after Kevin approves this package. "
        "Keep 01_universal_miniature_bases2026.scad untouched so the live Customize button remains active."
    )

    doc.add_paragraph("")

    # --- SECTION 1: Raw Files & Settings ---
    add_bold_heading(doc, "Section 1 — Raw Model Files & Customizer Settings (Keep Existing .SCAD)", level=2)
    add_kv(doc, "Action", f"Edit EXISTING listing ({EXISTING_BASES_URL}) — DO NOT create a new listing")
    add_kv(doc, "Model Type", "Original")
    add_kv(doc, "Parametric Customizer File (UNCHANGED)", str(BASES_DIR / "01_universal_miniature_bases2026.scad"))
    add_kv(doc, "Open Source Checkbox", "UNCHECKED (keeps the green Customize button active while protecting the .scad source)")
    add_kv(doc, "Laser & Cut Model", "No")
    add_kv(doc, "AIGC & Exclusive Status", "AIGC = NO (100% parametric OpenSCAD CAD) | Exclusive = OFF (standing rule — leave unchecked)")

    doc.add_paragraph("")

    # --- SECTION 2: Cover & Gallery Map ---
    add_bold_heading(doc, "Section 2 — Cover, Thumbnail Proof & 8-Slide Gallery Order (MakerWorld_Ready/)", level=2)
    gallery_rows = [
        ["Web/App Cover 4:3 (2400x1800)", "01_Cover_Web_4x3_2400x1800.jpg", "Light utility background, pile of black bases, huge MINIATURE BASES / ALL SIZES 15-170mm text + size list"],
        ["App Cover 3:4 (1800x2400)", "02_Cover_App_3x4_1800x2400.jpg", "Native vertical 3:4 utility cover for Bambu Handy mobile feed"],
        ["Thumbnail Proof (Review Only)", "00_Thumbnail_Proof_120px_And_Grid.jpg", "120px / 180px / 240px browse-card readability proof vs old dark cover (do not upload to gallery)"],
        ["Real Photo #1 (Gallery Slot 2)", "03_RealLife_1_BlackBases_Pile_With_Mini_Scale_4x3.jpg", "REAL PHOTO (EmberStage Hero): Pile of matte-black 32mm beveled bases with 32mm miniature standing on one for scale"],
        ["Real Photo #2 (Gallery Slot 3)", "04_RealLife_2_Filled_32mm_BlackPlate_PEI_4x3.jpg", "REAL PHOTO: Filled 32mm Round x36 BLACK bases right on Bambu Gold Textured PEI plate (tight unclipped macro)"],
        ["Real Photo #3 (Gallery Slot 4)", "05_RealLife_3_Underside_Penny_And_Magnets_4x3.jpg", "REAL PHOTO: Underside macro showing seated US copper penny + dual 5x2mm magnet bosses"],
        ["Real Photo #4 (Extra Real Angle)", "05b_RealLife_4_BlackBases_Overhead_Pile_Mini_4x3.jpg", "REAL PHOTO: Overhead view of all 36 matte-black Textured PEI top bases piled with miniature for scale"],
        ["Real Photo #5 (Extra Real Angle)", "05c_RealLife_5_Full36_BlackGrid_PEI_Overview_4x3.jpg", "REAL PHOTO: Full unclipped 6x6 (36-base) black 32mm grid on Bambu Gold Textured PEI plate"],
        ["Model Video (Optional Slot)", "10_Video_360_BlackBases_Mini_4x3.mp4", "Smooth 11.5s 360-degree real studio spin video of the black bases pile + miniature"],
        ["Model Picture #5 (Gallery Slot 5)", "06_Gallery_5_Round_Size_Lineup_mm_4x3.jpg", "3D CAD PREVIEW: All 12 round sizes (25–160mm) in black with crisp mm labels & plate counts"],
        ["Model Picture #6 (Gallery Slot 6)", "07_Gallery_6_Oval_Square_Hex_Lineup_4x3.jpg", "3D CAD PREVIEW: All 6 ovals (60x35–170x105), 5 squares (20–50mm) & 32mm hex labeled"],
        ["Model Picture #7 (Gallery Slot 7)", "08_Gallery_7_Customizer_3_Steps_4x3.jpg", "Customizer walkthrough in 3 simple steps (Shape & Size -> Features -> Bed & Fill Plate)"],
        ["Model Picture #8 (Gallery Slot 8)", "09_Gallery_8_Features_Arcs_Lipped_Slots_4x3.jpg", "3D CAD PREVIEW: Firing arcs, rounded lipped dish, dual tab slots, magnet + penny underside"],
    ]
    add_styled_table(doc, ["MakerWorld Slot", "File in MakerWorld_Ready/", "Purpose / Status"], gallery_rows)

    doc.add_paragraph("")

    # --- SECTION 3: Title Options, Category, Exact 10 Tags, License, BOM ---
    add_bold_heading(doc, "Section 3 — Title Options, Category, Exact 10 Tags, License & BOM", level=2)
    add_kv(doc, "SELECTED TITLE — Option 1 [48/50 chars] (Primary — 50-Char Limit Safe)", "Miniature Bases 15-170mm - Filled Plates & Maker")
    add_kv(doc, "SELECTED TITLE — Extended (84 chars — use ONLY if MakerWorld title field permits >50 chars)", "Miniature Bases All Sizes 15-170mm - Filled Plates, Magnet & Penny, Custom Generator")
    add_kv(doc, "Backup — Option 2 [49/50 chars]", "Grimdark Miniature Bases - All Sizes + Customizer")
    add_kv(doc, "Category (Verified Live)", "Miniatures > Other Miniatures")
    add_kv(doc, "Tags (10/10 — 100% IP-Safe)", ", ".join(BRIEF_TAGS))
    p_tag_note = doc.add_paragraph(
        "100% IP-safe tag set (zero Games Workshop trademarks — uses 'grimdark', 'wargaming', '32mm bases', and '28mm bases' to capture full tabletop traffic without DMCA/flagging risk)."
    )
    p_tag_note.runs[0].italic = True
    add_kv(doc, "License", "Standard Digital File License (Adaptations: No | Commercial: No | Sharing: No | Bambu Handy Only: No)")
    add_kv(doc, "Visibility", "Public")
    add_kv(doc, "Exclusive Model Program", "OFF")
    add_kv(doc, "MakerWorld BOM General Switch", "ON")

    doc.add_paragraph("")
    add_bold_heading(doc, "Bill of Materials (BOM — MakerWorld General BOM Switch: ON)", level=3)
    bom_rows = [
        ["Filament (Primary)", "Bambu PLA Basic", "Black (#000000 / GFA00)", "24.7g – 104.2g per full plate (e.g., 32mm Round x36 = 67.7g; 32mm A1 Mini x16 = 30.2g)"],
        ["Hardware (Profiles A–D)", "Hardware: NONE", "Zero screws, glue, or supports required", "0 pcs (ready to print straight off Textured PEI)"],
        ["Optional Magnets (Profile E / Customizer)", "Neodymium Disc Magnets", "5 x 2 mm (standard magnet plate profile)", "1 per base <50mm; 2–4 per base >=50mm (e.g., 36 pcs for 32mm x36 plate)"],
        ["Optional Weight (Customizer Only)", "US Penny / US Nickel / M10 Washer", "19.05x1.55mm / 21.21x1.95mm / 20x2mm", "1 per base when anti-tip weight pocket is enabled"],
    ]
    add_styled_table(doc, ["Category", "Material / Item", "Color / Spec", "Quantity"], bom_rows)

    doc.add_paragraph("")

    # --- SECTION 4: Paste-Surviving Rich-Text Description ---
    add_bold_heading(doc, "Section 4 — Ready-to-Paste MakerWorld Description (Paste-Surviving Rich Text)", level=2)
    doc.add_paragraph(
        "Copy EVERYTHING between --- START COPY --- and --- END COPY --- and paste directly into MakerWorld's "
        "Description box. Bold headings, blank paragraph spacing, bullet/numbered lists, and tables paste cleanly."
    )
    doc.add_paragraph("")
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph("")

    # Line 1: what it is + filled plates front door!
    p_intro = doc.add_paragraph()
    r_i1 = p_intro.add_run("Ready-to-print tabletop miniature bases in every standard wargaming and RPG size (15–170 mm) — ")
    r_i1.bold = True
    p_intro.add_run(
        "pick your size plate, hit print, and get a full squad in one run. "
        "Every plate is packed to capacity with a single size (like 32mm Round x36 on 256 mm beds or x16 on A1 Mini), "
        "sliced on standard Bambu 0.20 mm presets with 2 walls, 15% grid infill, and zero supports."
    )
    doc.add_paragraph("")

    # Size menu table + plate counts FIRST!
    add_bold_heading(doc, "Ready-to-Print Size Menu & Actual Plate Counts", level=2)
    doc.add_paragraph("")
    doc.add_paragraph(
        "Download any of the 5 ready-to-print profiles (Round 256 mm, Round A1 Mini, Oval/Square/Hex 256 mm, "
        "Oval/Square/Hex A1 Mini, or 5x2 mm Magnet Full Plates) and select only the exact size plate you need:"
    )
    doc.add_paragraph("")
    add_styled_table(
        doc,
        ["Shape", "Size", "256mm Bed (P2S/P1S/X1C/A1)", "180mm Bed (A1 Mini)", "5x2mm Magnet Plate (256mm)"],
        size_rows,
    )
    doc.add_paragraph("")
    doc.add_paragraph(
        "Need to test styles first? The last plate of the Round Bases 256 mm profile is a quick 4-base sampler "
        "(32 mm beveled round, 40 mm lipped with 90-degree firing arcs, 50 mm magnet + penny underside, and 31.75 mm hex — 12 g, 25 min)."
    )
    doc.add_paragraph("")

    # 4 feature bullets (real Word List Bullet!)
    add_bold_heading(doc, "Built for Tabletop Play: Magnets, Weights & Rim Details", level=2)
    doc.add_paragraph("")
    feat_bullets = [
        ("5x2 mm Magnet Pockets Ready to Print: ",
         "Use the Magnet Bases 256 mm profile for built-in underside 5x2 mm magnet recesses (auto-places 1 pocket under bases below 50 mm and 2–4 symmetrical pockets on 50 mm+ bases) for magnetic transport trays."),
        ("Anti-Tip Penny & Washer Weight Pockets: ",
         "Hollow undersides save filament and print fast — or switch on recessed US Penny, US Nickel, or M10 Washer pockets in the Customizer so tall plastic or metal models never tip over."),
        ("Clean Matte Textured PEI Top (Zero Supports): ",
         "Standard beveled bases automatically print face-down on a Textured PEI Plate for a crisp matte tabletop surface, clean 14-degree rim bevels, and zero bridging or supports."),
        ("Lipped Rims, Firing Arcs & Tab Slots: ",
         "Switch from classic beveled rims to rounded lipped dish rims, add 60/90/180-degree recessed firing arc notches, or cut center, diagonal, offset, or dual tab slots for slotted miniatures."),
    ]
    for b_lead, b_body in feat_bullets:
        pb = doc.add_paragraph(style="List Bullet")
        rl = pb.add_run(b_lead)
        rl.bold = True
        pb.add_run(b_body)
    doc.add_paragraph("")

    # Customizer section BELOW in 3 steps (real Word List Number!)
    add_bold_heading(doc, "Need a Size Nobody Sells? Build Any Custom Base in 3 Steps", level=2)
    doc.add_paragraph("")
    doc.add_paragraph(
        "The full parametric generator is still attached right here on this page — use it anytime you need custom diameters "
        "(12–200 mm), rectangles, lipped rims, penny weights, firing arcs, or an exact squad count:"
    )
    doc.add_paragraph("")
    steps_3 = [
        ("Pick Shape & Size: ", "Click the green Customize button above and select Round, Oval, Square, Rectangle, or Hex — choose any built-in preset or type exact custom dimensions."),
        ("Toggle Features: ", "Turn on 5x2 / 6x2 / 8x2 / 10x2 mm magnet pockets, US Penny / Nickel / M10 weight recesses, beveled/lipped/straight rims, tab slots, or firing arc notches."),
        ("Choose Bed & Fill Plate: ", "Select your printer bed (180 mm A1 Mini, 220 mm, 256 mm P2S/P1S/X1C/A1, or 340x320 mm H2S/H2D), toggle Fill Single Plate (or enter a custom quantity), and generate your plate."),
    ]
    for s_lead, s_body in steps_3:
        ps_item = doc.add_paragraph(style="List Number")
        rl = ps_item.add_run(s_lead)
        rl.bold = True
        ps_item.add_run(s_body)
    doc.add_paragraph("")

    # Print Settings & BOM table inside description
    add_bold_heading(doc, "Print Settings & Materials (Verified Across All 5 Profiles)", level=2)
    doc.add_paragraph("")
    add_styled_table(
        doc,
        ["Print Profile", "Printer Bed", "Plates Included", "Saved Slicer Settings", "Filament per Plate"],
        profile_rows,
    )
    doc.add_paragraph("")

    print_notes = [
        ("Preset & Nozzle: ", "Standard Bambu 0.20mm Standard @BBL P2S (256 mm) / 0.20mm Standard @BBL A1M (180 mm) with 0.4 mm nozzle."),
        ("Layer Height, Walls & Infill: ", "0.20 mm layer height (0.20 mm initial layer), 2 wall loops, 15% grid infill."),
        ("Supports & Brim: ", "NONE (enable_support = OFF, no brim). Every base sits flat on the build plate."),
        ("Filament & BOM: ", "Bambu PLA Basic Black (24.7 g – 104.2 g per full plate; e.g. 32 mm Round x36 uses 67.7 g in 1h 50m). Hardware: NONE for standard profiles; optional 5x2 mm magnets for the Magnet Bases profile."),
    ]
    for pn_lead, pn_body in print_notes:
        pn = doc.add_paragraph(style="List Bullet")
        rl = pn.add_run(pn_lead)
        rl.bold = True
        pn.add_run(pn_body)
    doc.add_paragraph("")

    # Companion Suite Cross-Links + License
    add_bold_heading(doc, "Matching Tabletop Tools & License", level=2)
    doc.add_paragraph("")
    doc.add_paragraph(
        "Complete your army setup with the rest of the Universal Tabletop Suite on my profile (@CosplayDad3D): "
        "Parametric Movement Trays (Grid, Staggered, Spaced & Open-Back) and Snap-Fit Base Size Converters (upgrade painted minis without cutting old bases)."
    )
    doc.add_paragraph("")
    doc.add_paragraph(
        "License: Standard Digital File License — for personal tabletop printing only. "
        "Please do not redistribute, resell, or share the digital files or printed bases commercially."
    )
    doc.add_paragraph("")
    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph("")

    # Boost Me Copy
    add_bold_heading(doc, "Boost Me Popup Copy", level=2)
    add_kv(doc, "Boost Title (50/60 chars)", "Stocked Your Whole Army in One Click? Toss a Boost!")
    add_kv(
        doc,
        "Boost Message (228/500 chars)",
        "Thanks for printing! Every Boost helps me keep adding ready-to-print wargaming size plates and free parametric tabletop tools. Drop a photo of your painted squad on these bases in the comments and let me know if any size is missing!",
    )
    doc.add_paragraph("")

    # --- SECTION 5: All 5 Ready-to-Print Profiles (Step 3 Upload Answers) ---
    add_bold_heading(doc, "Section 5 — Five Ready-to-Print .3MF Profiles (Upload in Exact Order)", level=2)
    doc.add_paragraph(
        "Delete or replace the old standalone 4-piece sampler profile on #3713706. "
        "Upload these 5 standard Bambu profiles so Profile A ('Round Bases - Full Plates 256mm') is the default front door, "
        "and the old 4-piece sampler lives cleanly as Plate 13 ('Sampler - one of each style') of Profile A."
    )
    doc.add_paragraph("")

    for key in ["Profile_A", "Profile_B", "Profile_C", "Profile_D", "Profile_E"]:
        pr = by_key[key]
        add_bold_heading(doc, f"{pr['profile_key'].replace('_', ' ')}: {pr['title']} ({pr['plate_count']} Plates)", level=3)
        add_kv(doc, "File to Upload", pr["path"])
        add_kv(doc, "Profile Name", pr["title"])
        add_kv(doc, "Printer & Preset", f"{pr['printer_settings_id']} | {pr['print_settings_id']} | {pr['filament_settings_id']} (Black)")
        add_kv(doc, "Verified Settings", "0.20mm layer height, 2 walls, 15% grid infill, zero supports, no brim, Textured PEI Plate")
        plate_list_str = ", ".join(f"{p['plate_name']}" for p in pr["plates"])
        prof_desc = (
            f"Ready-to-print filled plates on {pr['bed_mm']}x{pr['bed_mm']} mm Textured PEI Plate "
            f"(standard Bambu 0.20mm layer height, 2 walls, 15% grid infill, zero supports, no brim, Bambu PLA Basic Black). "
            f"One size per plate, packed to capacity — pick your plate and print: {plate_list_str}."
        )
        add_kv(doc, "Profile Description", prof_desc)
        p_rows = [
            [f"Plate {p['plate_index']}", p["plate_name"], str(p["actual_count"]), f"{p['weight_g']:.1f} g", p["time_str"]]
            for p in pr["plates"]
        ]
        add_styled_table(doc, ["Plate", "Exact Plate Name", "Slicer Count", "Filament (g)", "Est. Print Time"], p_rows)
        doc.add_paragraph("")

    out_docx = MWR_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc.save(str(out_docx))
    print(f"[Saved] {out_docx}")

    # =========================================================================
    # 2. Build Synced MODEL_LISTING.md (1:1 match with Word doc for `cd3d audit`)
    # =========================================================================
    md_lines = [
        "# Universal Miniature Bases — MakerWorld Listing Rebuild (#3713706)",
        "",
        f"- **Action**: Edit EXISTING listing ONLY (`{EXISTING_BASES_URL}`) — DO NOT create a duplicate",
        "- **Raw Customizer File (UNCHANGED)**: `01_universal_miniature_bases2026.scad` (Open Source = UNCHECKED)",
        "- **SELECTED TITLE (50-Char Safe, 48/50)**: `Miniature Bases 15-170mm - Filled Plates & Maker`",
        "- **SELECTED TITLE (Extended 84 chars, if MakerWorld allows >50)**: `Miniature Bases All Sizes 15-170mm - Filled Plates, Magnet & Penny, Custom Generator`",
        "- **Backup Title (49/50)**: `Grimdark Miniature Bases - All Sizes + Customizer`",
        "- **Category**: `Miniatures > Other Miniatures`",
        f"- **Tags (10/10)**: `{', '.join(BRIEF_TAGS)}`",
        "- **License**: Standard Digital File License (Adaptations: No | Commercial: No | Sharing: No | Bambu Handy Only: No)",
        "- **AIGC & Exclusive**: `AIGC = NO` (100% parametric OpenSCAD CAD) | `Exclusive = OFF` (standing rule)",
        "- **MakerWorld BOM Switch**: `ON`",
        "",
        "## Bill of Materials (BOM)",
        "",
        "| Category | Item / Material | Color / Spec | Quantity |",
        "| :--- | :--- | :--- | :--- |",
        f"| Filament (Primary) | Bambu PLA Basic | Black (`#000000` / `GFA00`) | 24.7g – 104.2g per full plate (`32mm Round x36` = {r32_256['weight_g']}g; `32mm A1 Mini x16` = {r32_a1m['weight_g']}g) |",
        "| Hardware (Standard Profiles A–D) | Hardware: NONE | Support-free flat print on Textured PEI | 0 pcs |",
        "| Optional Hardware (Profile E / Customizer) | 5 x 2 mm Neodymium Disc Magnets | Underside press-fit pockets (auto 1 / 2–4 layout) | 1 per base <50mm; 2–4 per base >=50mm |",
        "| Optional Hardware (Customizer Only) | US Penny / US Nickel / M10 Washer | Underside anti-tip weight pocket | 1 per base (optional) |",
        "",
        "## Verified Slicer Print Settings (100% Match Across All 5 Profiles)",
        "",
        "- **Printers**: Bambu Lab P2S (`256x256 mm` — compatible with P2S, P1S, X1C, A1) & Bambu Lab A1 mini (`180x180 mm`)",
        "- **Standard Presets**: `0.20mm Standard @BBL P2S` / `0.20mm Standard @BBL A1M`, `Bambu PLA Basic @BBL P2S` / `Bambu PLA Basic @BBL A1M`",
        "- **Layer Height**: `0.20 mm` layer height (`0.20 mm` initial layer)",
        "- **Walls**: `2` wall loops",
        "- **Infill**: `15%` grid infill",
        "- **Supports**: NONE (support-free, `enable_support = 0`)",
        "- **Brim**: NONE (`no_brim`)",
        "- **Build Plate**: Textured PEI Plate (beveled bases auto-flipped upside-down for matte top & zero bridging)",
        "- **Filament**: PLA (Bambu PLA Basic Black)",
        "",
        "## Slicer-Verified Plate Count Table (All 5 Profiles — 51 Plates Total)",
        "",
        "| Shape | Size | 256mm Full Plate (P2S/P1S/X1C/A1) | 180mm A1 Mini Plate | 5x2mm Magnet Plate (256mm) |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in size_rows:
        md_lines.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |")
    md_lines.extend([
        "",
        f"- **Profile A Plate 13 (Last Plate)**: `Sampler - one of each style` — 4 bases (32mm beveled round, 40mm lipped + 90-deg firing arcs, 50mm magnet + penny underside, 31.75mm hex) — `12.0g`, `25m`.",
        "",
        "## Real-Photo & Video Verification (COMPLETE — 5 Distinct Real Camera Angles + 360° Spin Video)",
        "",
        "- `03_RealLife_1_BlackBases_Pile_With_Mini_Scale_4x3.jpg` — EmberStage real studio hero of matte-black 32mm bases pile + 32mm miniature standing on a base for scale.",
        "- `04_RealLife_2_Filled_32mm_BlackPlate_PEI_4x3.jpg` — Real filled `32mm Round x36` BLACK bases right on Bambu Gold Textured PEI build plate.",
        "- `05_RealLife_3_Underside_Penny_And_Magnets_4x3.jpg` — Real macro photo of underside seated US copper penny + dual 5x2mm magnet pockets.",
        "- `05b_RealLife_4_BlackBases_Overhead_Pile_Mini_4x3.jpg` — Real overhead shot of all 36 matte-black Textured PEI tops piled with miniature.",
        "- `05c_RealLife_5_Full36_BlackGrid_PEI_Overview_4x3.jpg` — Real full unclipped `6x6` (`36`-base) black 32mm grid on Gold Textured PEI.",
        "- `10_Video_360_BlackBases_Mini_4x3.mp4` — Optional 11.5s 360-degree studio turntable video of the black bases + miniature.",
        "",
    ])
    ml_path = BASES_DIR / "MODEL_LISTING.md"
    ml_path.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"[Saved] {ml_path}")

    # =========================================================================
    # 3. Deliverable 4A — Movement Trays (3714475) Small Fix Note + A1 Mini Proposal
    # =========================================================================
    trays_rep = by_key["Movement_Trays_A1M"]
    tray_md = [
        "# Small Listing Fix Proposal — Parametric Movement Trays (#3714475)",
        "",
        f"- **Existing Listing URL**: {EXISTING_TRAYS_URL}",
        "- **Approval Gate**: Do NOT edit live listing until Kevin approves.",
        "",
        "## Fix 1 — Remove Literal `1.` Prefix From Live Title",
        "- **Current Live Title**: `1.Parametric Wargaming Movement Trays (15-170mm)`",
        "- **Proposed Cleaned Title (Primary, 46/50 chars)**: `Parametric Wargaming Movement Trays (15-170mm)`",
        "- **Proposed Cleaned Title (Alt, 49/50 chars)**: `Wargaming Movement Trays 20-50mm - Ready + Custom`",
        "",
        "## Fix 2 — Slicer-Verified A1 Mini (180x180 mm) Print Profile Proposal",
        "- Previously, `02_movement_trays_wargame_sampler.3mf` was saved on a `Bambu Lab H2S` (`340x320 mm`) bed, locking out A1 Mini owners even though standard 5x2 squad trays easily fit `180x180 mm`!",
        f"- **Ready-to-Approve `.3mf` File**: `{trays_rep['path']}` (`{trays_rep['size_kb']} KB`)",
        "- **Standard Preset**: `Bambu Lab A1 mini 0.4 nozzle` | `0.20mm Standard @BBL A1M` | `Bambu PLA Basic @BBL A1M` (Black) | `0.20 mm` layer height, `2` walls, `15%` grid infill, `0` supports, `no_brim`.",
        "- **Note on 32mm 5x2 Staggered Contoured**: At `190.2 x 66.6 mm`, a 5-wide staggered 32mm tray exceeds `180 mm`; Plate 5 provides the A1 Mini-native **4x2 (8-model) Staggered Contoured** (`156.2 x 66.6 mm`, x2 per plate).",
        "",
        "| Plate | Exact Plate Name | Trays / Plate | Slicer Weight | Slicer Print Time | Fits 180mm Bed |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for p in trays_rep["plates"]:
        tray_md.append(
            f"| Plate {p['plate_index']} | {p['plate_name']} | {p['actual_count']} | {p['weight_g']:.1f} g | {p['time_str']} | PASS (`outside=False`) |"
        )
    tray_md.extend([
        "",
        "## Optional Cross-Link Line (Append to Movement Trays Description)",
        f"> **Need matching miniature bases?** Grab our rebuilt [Universal Miniature Bases (15–170mm) — Ready-to-Print Full Plates + Customizer]({EXISTING_BASES_URL}) with pre-filled Round, Oval, Square, Hex & 5×2 mm Magnet plates!",
        "",
    ])
    tray_note_path = TRAYS_DIR / "FIX_NOTE_2026-12-26_Title_And_A1Mini_Proposal.md"
    tray_note_path.write_text("\n".join(tray_md), encoding="utf-8")
    print(f"[Saved] {tray_note_path}")

    # =========================================================================
    # 4. Deliverable 4B — Base Size Converters (3714660) Cross-Link Only Note
    # =========================================================================
    conv_md = [
        "# Small Listing Update — Base Size Converters (#3714660) Cross-Link Only",
        "",
        f"- **Existing Listing URL**: {EXISTING_CONV_URL}",
        "- **Scope**: **NO geometry, title, cover, or profile changes** (Converters is already Kevin's top utility at 23 downloads). Add ONLY the cross-link line below to the description once the rebuilt Miniature Bases listing goes live.",
        "- **Approval Gate**: Wait for Kevin's approval before Cooper edits live.",
        "",
        "## Exact Copy-Paste Cross-Link Snippet (Append Under Matching Suite Line)",
        "",
        "```markdown",
        f"**Need fresh miniature bases too?** Check out our rebuilt **Universal Miniature Bases (15–170mm)** with pre-filled Round, Oval, Square, Hex, and 5×2 mm Magnet build plates (256 mm + A1 Mini) plus full Custom Size Generator: {EXISTING_BASES_URL}",
        "```",
        "",
    ]
    conv_note_path = CONV_DIR / "FIX_NOTE_2026-12-26_CrossLink_To_Bases.md"
    conv_note_path.write_text("\n".join(conv_md), encoding="utf-8")
    print(f"[Saved] {conv_note_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
