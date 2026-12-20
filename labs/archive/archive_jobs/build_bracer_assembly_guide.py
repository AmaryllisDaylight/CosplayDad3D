#!/usr/bin/env python3
"""
EmberCore Cyber-Greeble EVA Foam Bracer v1 — LEGO-Style Illustrated Assembly Guide
==================================================================================
Generates BOTH:
  1. EmberCore_Cyber_Greeble_Bracer_v1_Assembly_Guide.docx  (Microsoft Word)
  2. EmberCore_Cyber_Greeble_Bracer_v1_Assembly_Guide.pdf   (Print-Ready PDF)

in:
  G:\My Drive\!cosplaydad3d\LASER\EmberCore_Greeble_Bracer_v1\05_Assembly_Guide\
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Flowable,
    Image as RLImage,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib.units import mm as rl_mm
import json

ROOT = Path(r"G:\My Drive\!cosplaydad3d\LASER\EmberCore_Greeble_Bracer_v1")
DIR_3D = ROOT / "04_Blender_3D_Verification"
DIR_BP = DIR_3D / "sheet_blueprints"
DIR_GUIDE = ROOT / "05_Assembly_Guide"

DOCX_PATH = DIR_GUIDE / "EmberCore_Cyber_Greeble_Bracer_v2_Assembly_Guide.docx"
PDF_PATH = DIR_GUIDE / "EmberCore_Cyber_Greeble_Bracer_v2_Assembly_Guide.pdf"


# ============================================================================
# SHARED MANUAL CONTENT (v2 CONSOLIDATED 14-PIECE + CORDLESS BATTERY & USB!)
# ============================================================================
BOM_ROWS = [
    ("5 mm Black EVA Foam", "2 sheets (300 x 240 mm)", "Hobby Lobby / Michaels EVA roll — Sheet 1A & Sheet 1B (choose USB or Cordless Battery version!)"),
    ("2 mm Black EVA Foam", "2 sheets (300 x 240 mm)", "Hobby Lobby high-density 2 mm black EVA — Sheet 2A (3 pcs) & Sheet 2B (9 pcs + T1 Swatch)"),
    ("Frosted Diffuser Sheet", "1 piece (170 x 65 mm)", "0.3-0.8 mm frosted PP binder divider, vellum, parchment, or 1 mm white EVA (D1)"),
    ("Option A — 5V USB LED Strip", "1 strip (~200 mm)", "5-8 mm wide 5V USB orange/red COB LED strip + pocket USB power bank (uses Sheet 1A/1B_USB)"),
    ("Option B — Cordless Battery LED", "1 switch pack (~24x34x5mm)", "2xCR2032 6V coin-cell switch holder w/ orange fairy/micro-COB LEDs OR slim 5V LiPo + slide switch (uses Sheet 1A/1B_Battery — ZERO CORD!)"),
    ("Contact Cement", "1 small jar/tube", "Barge Cement or DAP Weldwood Contact Cement (flexible permanent bond for EVA foam)"),
    ("1-Inch Nylon Webbing + Buckles", "2 straps (~280 mm ea.)", "25 mm matte black nylon webbing + two 1-inch side-release tactical buckles (or Velcro)"),
    ("Heat Gun", "Standard craft gun", "For gently pre-curving the 5 mm EVA shells and sealing foam pores"),
]

LASER_LAYERS = [
    ("C01 (Blue)", "Hidden Alignment Score", "10-12% @ 160 mm/s (CO2)", "LaserLineEngrave (Ultra-Low)", "100% covered once next foam layer is glued!"),
    ("C02 (Red)",  "Detail / Hex Halos / Cooling Rake", "11-14% @ 130 mm/s (CO2)", "LaserLineEngrave (Low)", "Micro-hex mesh, hex border halos on E4, slot outlines & delta grooves"),
    ("C00 (Black)", "Cut Through — 5 mm EVA", "22-32% @ 45 mm/s (CO2)", "LaserLineCut (5 mm EVA)", "Clean single pass; air assist ON, exhaust ON"),
    ("C00 (Black)", "Cut Through — 2 mm EVA", "15-22% @ 75 mm/s (CO2)", "LaserLineCut (2 mm EVA)", "Fast crisp cut on biomechanical spine E1 & framed greebles"),
    ("T1 (Green)", "300 x 240 mm Sheet Frame", "Output OFF (Tool Layer)", "Reference Only (Hide)", "Verifies exact 1:1 scale & fits Bambu H2D/H2C/R1"),
]

SHEET_INVENTORY = [
    ("Sheet 1A (USB or Battery)", "5 mm Black EVA", "A1_USB or A1_BAT (1 pc)", "Inner Base Shell with 4 tear-proof strap slots; Battery version adds a press-fit 26x34 mm underside elbow access hatch", DIR_BP / "Sheet1A_5mm_EVA_BaseShell_Battery_Blueprint.png"),
    ("Sheet 1B (USB or Battery)", "5 mm Black EVA", "B1_USB or B1_BAT (1 pc)", "EmberCore 5 mm LED Chamber Spacer; Battery version encloses a 28x35 mm switch/battery bay with ZERO external seams or cords", DIR_BP / "Sheet1B_5mm_EVA_LEDSpacer_Battery_Blueprint.png"),
    ("Sheet 2A (Layer 2)", "2 mm Black EVA", "C1, C2L, C2R (ONLY 3 pcs!)", "Consolidated Main Dorsal Deck (w/ laser-scored cooling rake) + Unified Left/Right Side Shells (w/ micro-hex pods)", DIR_BP / "Sheet2A_2mm_EVA_ArmorDeck_Blueprint.png"),
    ("Sheet 2B (Layer 3)", "2 mm Black EVA", "E1, E3, E4, E5L/R, E6L/R, E7L/R + T1 (9 pcs)", "1-Pc Biomech Spine Exoskeleton E1, 1-Pc Framed Elbow Grille E3, Hex-Scored Emitter E4 & Framed Wrist Fin Collars E7L/R", DIR_BP / "Sheet2B_2mm_EVA_HeroGreebles_Blueprint.png"),
]

LEGO_STEPS = [
    {
        "num": 1,
        "title": "Choose Power Mode (Cordless or USB), Laser-Cut & Heat-Curve Base",
        "parts": "A1_BAT (Cordless w/ Underside Hatch) OR A1_USB (5 mm EVA) + T1 Swatch",
        "img": DIR_3D / "LEGO_Step1_BaseShell_Curve.png",
        "bullets": [
            "Pick your power edition before cutting Sheet 1A & 1B: Option B (Cordless Battery — recommended!) uses Sheet1A/1B_Battery for a 100% self-contained bracer with ZERO cords; Option A (5V USB) uses Sheet1A/1B_USB for a pocket power bank.",
            "Test-cut the T1 Calibration Swatch on scrap 2 mm EVA first to dial in crisp cutting without over-melting the hex halos or micro-hex mesh (Exhaust + Air Assist ON).",
            "Warm Base Shell A1 evenly with a heat gun (~15 sec) and gently curve it into a C-shape around your forearm or a 3-inch pipe. Hold until cool.",
            "If cutting the Cordless Battery version (A1_BAT), SAVE the rectangular 26 x 34 mm foam cutout piece from the elbow hatch — it pops right back in as your flush press-fit battery door!",
        ],
        "tip": "HIDDEN MARKS CHECK: The cyan dashed outline and LED centerline lightly scored onto the top of A1 guide Step 2 and vanish 100% underneath B1!",
    },
    {
        "num": 2,
        "title": "Bond the 5 mm EmberCore LED Chamber Spacer",
        "parts": "Sub-Assembly A1 + B1_BAT (Cordless Bay) OR B1_USB (5 mm EVA)",
        "img": DIR_3D / "LEGO_Step2_LEDSpacer_Drop.png",
        "bullets": [
            "Pre-curve Spacer Frame B1 gently with a heat gun to match the exact forearm curve of Base Shell A1.",
            "Brush a thin even coat of Contact Cement onto the mating faces of A1 and B1 (stay outside the LED cavity, outside the elbow battery bay, and clear of A1's 4 strap slots).",
            "Wait 3-5 minutes until tacky-dry, then drop B1 directly onto the hidden scored perimeter outline on A1 while holding the gentle curve.",
            "Verify the underside elbow battery hatch on A1_BAT lines up cleanly inside B1_BAT's 28 x 35 mm recessed elbow bay.",
        ],
        "tip": "TRUE CONICAL CURVATURE: B1 is mathematically unrolled at R + 7.5 mm so its outer edges lock razor-flush when bonded in a gentle curve!",
    },
    {
        "num": 3,
        "title": "Install EmberCore LEDs (Option B: Cordless Battery Pack) & Diffuser",
        "parts": "CR2032/LiPo Micro-Switch Pack + Orange LEDs (or 5V USB Strip) + Diffuser D1",
        "img": DIR_3D / "LEGO_Step3B_Cordless_Battery.png",
        "bullets": [
            "Stick your orange-red COB/micro-LED strip along the hidden centerline inside the 5 mm cavity (looping an extra cluster inside the wrist hex pocket for bright even glow).",
            "CORDLESS OPTION (B1_BAT): Tuck the slim 2xCR2032 switch pack (or 5V LiPo + mini slide switch) neatly into the 28 x 35 mm recessed elbow bay — accessible anytime from the inside hatch with ZERO external cords!",
            "USB OPTION (B1_USB): Route the braided 5V USB lead cleanly out B1_USB's 6 mm diagonal elbow exit slot (see Step 3A reference below).",
            "Flip ON for a 5-second light test, then tack Frosted Diffuser Strip D1 directly onto the hidden scored ledge around B1's cavity.",
        ],
        "tip": "ZERO VISIBLE WIRES: On the Cordless Battery edition, the outer armor shell is 100% solid and unbroken — simply pop the inner elbow foam plug out to flip the switch or swap coin cells!",
    },
    {
        "num": 4,
        "title": "Attach Consolidated Layer 2 Armor (ONLY 3 Pieces!)",
        "parts": "C1 (Main Deck + Cooling Rake) + C2L & C2R (Unified Left/Right Side Shells)",
        "img": DIR_3D / "LEGO_Step4_ArmorDeck_Drop.png",
        "bullets": [
            "Glue Main Dorsal Armor Deck C1 (2 mm EVA) straight onto B1, aligning the dorsal spine slot and wrist hex window over the glowing chamber — C1 clamps Diffuser D1 rock-solid and completely seals the top of the elbow battery bay!",
            "Drop the Unified Left Side Shell (C2L) and Right Side Shell (C2R) directly onto their single hidden 'C2L' / 'C2R' outlines on B1. Merging the upper pod, mid-flank, and wrist cheek into ONE continuous piece per side cuts assembly time in half!",
            "Admire the laser-scored micro-hex pods on C2L/C2R and the parallel cooling-fin rake grooves flanking C1's spine — every hidden guide on B1 is now 100% invisible.",
        ],
        "tip": "FAST & FOOLPROOF: Only 3 pieces complete the entire Layer 2 armor shell — zero juggling 6 separate side plates!",
    },
    {
        "num": 5,
        "title": "Mount Layer 3 Biomech Spine Exoskeleton & Framed Greebles (9 Pieces!)",
        "parts": "E1 (1-Pc Spine Exoskeleton), E3 (1-Pc Elbow Grille), E4 (Scored Hex Emitter), E5L/R, E6L/R, E7L/R",
        "img": DIR_3D / "LEGO_Step5_HeroGreebles_Drop.png",
        "bullets": [
            "Centerpiece Exoskeleton (E1): Apply contact cement lightly to the underside of the 1-piece Cyber-Vertebrae Spine + Eyelet Rails + Articulated Claw Wings (E1) and drop it straight onto C1's hidden rail guides! All 7 sculpted vertebrae, 20 cut-through eyelets, and 14 swept linkage arms lock in ONE single move.",
            "Framed Elbow Grille (E3) & Scored Hex Emitter (E4): Drop the 1-piece Framed Elbow Louver Grille (E3) onto its 'E3' guide above the spine, and drop the Hex-Halo Scored Wrist Emitter (E4) cleanly over the wrist glow window.",
            "Side Pod Bezels (E5L/R), 4-Slot Vents (E6L/R) & Framed Twin Wrist Fin Collars (E7L/R): Drop each self-aligning framed piece straight onto its matching hidden outline ('E5', 'E6', 'E7') on C2L and C2R!",
        ],
        "tip": "FRAMED PRECISION: Because E3 (elbow louvers) and E7L/R (twin diagonal wrist fins) are surrounded by chamfered borders, every blade & louver stays dead-parallel automatically!",
    },
    {
        "num": 6,
        "title": "Thread Tactical Webbing Straps, Pop In Hatch & Ignite EmberCore!",
        "parts": "Two 1-Inch Nylon Webbing Straps + Tactical Buckles + Press-Fit Battery Plug",
        "img": DIR_3D / "LEGO_Step6_Straps_And_PowerOn.png",
        "bullets": [
            "Thread two 1-inch (25 mm) matte black nylon webbing straps through A1's 4 tear-proof flank slots and attach matte black side-release buckles (or Velcro).",
            "Cordless Battery Edition: Flip the micro-switch ON inside the elbow hatch and press your saved 5 mm EVA foam cutout plug back in flush (your forearm naturally locks it snugly in place when worn!).",
            "Optional Finish: Raw Hobby Lobby matte charcoal EVA already looks wicked straight off the laser — or lightly dry-brush metallic gunmetal across the 2 mm biomech vertebrae and scored hex halos.",
            "Ready for MakerWorld (.lac): Import the 300 x 240 mm SVGs from 03_MakerWorld_BambuSuite_SVGs/ into Bambu Suite, assign official Bambu presets, save as .lac, and pair with real EmberStage photos of your OMTech-cut build!",
        ],
        "tip": "14 PIECES TOTAL, ZERO VISIBLE MARKS: Every hidden blue alignment line is completely buried, leaving crisp laser-scored hex halos, micro-hex pods, and molten glowing vertebrae!",
    },
]


# ============================================================================
# 1. WORD (.docx) BUILDER
# ============================================================================
def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_callout_box_docx(doc: docx.Document, title: str, body: str, fill_hex: str = "FFF7ED", border_hex: str = "EA580C") -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, fill_hex)
    set_cell_margins(cell, 100, 100, 160, 140)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>'
        f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r1 = p.add_run(title + "  ")
    r1.bold = True
    r1.font.size = Pt(9.5)
    r1.font.color.rgb = RGBColor.from_string(border_hex)
    r2 = p.add_run(body)
    r2.font.size = Pt(9.5)
    r2.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)


def build_docx() -> None:
    doc = docx.Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.55)
        sec.bottom_margin = Inches(0.55)
        sec.left_margin = Inches(0.60)
        sec.right_margin = Inches(0.60)

    style_normal = doc.styles["Normal"]
    style_normal.font.name = "Segoe UI"
    style_normal.font.size = Pt(10)
    style_normal.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    # --- COVER HEADER BANNER ---
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = banner.cell(0, 0)
    set_cell_shading(bc, "0F172A")
    set_cell_margins(bc, 160, 160, 200, 200)
    bp = bc.paragraphs[0]
    bp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_brand = bp.add_run("@COSPLAYDAD3D  |  LASER & CUT WORKSHOP SERIES\n")
    r_brand.bold = True
    r_brand.font.size = Pt(9.5)
    r_brand.font.color.rgb = RGBColor(0xFB, 0x92, 0x3C)
    r_title = bp.add_run("EMBERCORE CYBER-GREEBLE EVA FOAM BRACER (v2)\n")
    r_title.bold = True
    r_title.font.size = Pt(20)
    r_title.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    r_sub = bp.add_run("Consolidated 14-Piece Edition  •  Cordless Battery & 5V USB Options  •  5 mm + 2 mm Black EVA Foam")
    r_sub.font.size = Pt(10.5)
    r_sub.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # Hero 3/4 Blender Render
    p_hero = doc.add_paragraph()
    p_hero.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_hero.add_run().add_picture(str(DIR_3D / "Hero_01_3Quarter_Studio.png"), width=Inches(6.6))

    # Orthographic Pair (Dorsal + Side)
    ortho_tbl = doc.add_table(rows=1, cols=2)
    ortho_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, (fn, cap) in enumerate([
        ("Hero_02_Dorsal_Top.png", "Dorsal Top Verification (3D Wrapped Cut Files)"),
        ("Hero_03_Side_Profile.png", "Outer Side Profile Verification (14 mm Layered Stack)"),
    ]):
        c = ortho_tbl.cell(0, idx)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(DIR_3D / fn), width=Inches(3.25))
        p2 = c.add_paragraph(cap)
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.runs[0].font.size = Pt(8.5)
        p2.runs[0].font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # Quick Spec Strip
    spec_tbl = doc.add_table(rows=2, cols=4)
    spec_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    specs = [
        ("TOTAL PARTS", "14 Foam + 1 Diffuser"),
        ("POWER OPTIONS", "Cordless OR 5V USB"),
        ("ASSEMBLY TIME", "~25-35 Minutes"),
        ("SHEET SIZE", "<= 300 x 240 mm"),
    ]
    for col, (k, v) in enumerate(specs):
        c0 = spec_tbl.cell(0, col)
        c1 = spec_tbl.cell(1, col)
        set_cell_shading(c0, "EA580C")
        set_cell_shading(c1, "F1F5F9")
        set_cell_margins(c0, 60, 60, 80, 80)
        set_cell_margins(c1, 70, 70, 80, 80)
        p0 = c0.paragraphs[0]; p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r0 = p0.add_run(k); r0.bold = True; r0.font.size = Pt(8.5); r0.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        p1 = c1.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p1.add_run(v); r1.bold = True; r1.font.size = Pt(9.5); r1.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    doc.add_page_break()

    # --- PAGE 2: BOM, SAFETY & LASER CUT SETTINGS ---
    h = doc.add_heading("1. Bill of Materials & Tools", level=1)
    h.runs[0].font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    bom_tbl = doc.add_table(rows=1 + len(BOM_ROWS), cols=3)
    bom_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Item", "Qty / Size", "Notes & Sourcing"]
    for j, htxt in enumerate(headers):
        cell = bom_tbl.cell(0, j)
        set_cell_shading(cell, "0F172A")
        set_cell_margins(cell, 70, 70, 100, 100)
        r = cell.paragraphs[0].add_run(htxt)
        r.bold = True; r.font.size = Pt(9); r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, row in enumerate(BOM_ROWS, start=1):
        bg = "F8FAFC" if i % 2 else "FFFFFF"
        for j, val in enumerate(row):
            cell = bom_tbl.cell(i, j)
            set_cell_shading(cell, bg)
            set_cell_margins(cell, 60, 60, 100, 100)
            r = cell.paragraphs[0].add_run(val)
            r.font.size = Pt(9)
            if j == 0:
                r.bold = True

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    add_callout_box_docx(
        doc,
        "LASER SAFETY WARNING — EVA FOAM ONLY:",
        "Use ONLY verified closed-cell EVA cosplay foam (Ethylene-Vinyl Acetate — e.g. Hobby Lobby black EVA rolls). "
        "NEVER cut PVC, vinyl, or mystery craft foams — chlorine gas destroys laser optics and is toxic. "
        "Always run your exhaust fan and Air Assist ON, and never leave a laser unattended while cutting foam.",
        fill_hex="FEF2F2", border_hex="DC2626",
    )

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    h2 = doc.add_heading("2. Laser Layer Key & Starter Cut Settings", level=1)
    h2.runs[0].font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    l_tbl = doc.add_table(rows=1 + len(LASER_LAYERS), cols=5)
    l_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    l_headers = ["Layer", "Operation", "OMTech 2028 (60-80W CO2)", "Bambu Suite (.lac)", "Purpose"]
    for j, htxt in enumerate(l_headers):
        cell = l_tbl.cell(0, j)
        set_cell_shading(cell, "0F172A")
        set_cell_margins(cell, 60, 60, 70, 70)
        r = cell.paragraphs[0].add_run(htxt)
        r.bold = True; r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, row in enumerate(LASER_LAYERS, start=1):
        bg = "F8FAFC" if i % 2 else "FFFFFF"
        for j, val in enumerate(row):
            cell = l_tbl.cell(i, j)
            set_cell_shading(cell, bg)
            set_cell_margins(cell, 55, 55, 70, 70)
            r = cell.paragraphs[0].add_run(val)
            r.font.size = Pt(8.5)
            if j == 0:
                r.bold = True

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    add_callout_box_docx(
        doc,
        "FILE FORMAT GUIDE:",
        "For LightBurn (OMTech 2028): open the .lbrn2 files directly in 02_LightBurn_Files/ (layers & cut order are pre-assigned). "
        "For MakerWorld (.lac): open the matching 300 x 240 mm .svg sheets from 03_MakerWorld_BambuSuite_SVGs/ inside Bambu Suite, "
        "assign official Bambu cutting/engraving presets, and Save As .lac.",
        fill_hex="EFF6FF", border_hex="2563EB",
    )

    doc.add_page_break()

    # --- PAGES 3-4: SHEET BLUEPRINTS & PART MAPS ---
    h3 = doc.add_heading("3. Cut Sheet Blueprints & Part ID Maps", level=1)
    h3.runs[0].font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    p_inv = doc.add_paragraph("Every sheet fits strictly inside 300 x 240 mm (standard 12x12\" EVA sheets, OMTech 2028, and Bambu H2D/H2C/R1).")
    p_inv.runs[0].font.size = Pt(9.5)

    for idx, (sname, mat, pids, desc, img_p) in enumerate(SHEET_INVENTORY):
        if idx == 2:
            doc.add_page_break()
        p_t = doc.add_paragraph()
        p_t.paragraph_format.space_before = Pt(4)
        p_t.paragraph_format.space_after = Pt(2)
        rt = p_t.add_run(f"{sname} — {mat}  |  Parts: {pids}")
        rt.bold = True; rt.font.size = Pt(10.5); rt.font.color.rgb = RGBColor(0xEA, 0x58, 0x0C)
        p_d = doc.add_paragraph(desc)
        p_d.paragraph_format.space_after = Pt(3)
        p_d.runs[0].font.size = Pt(9)
        p_im = doc.add_paragraph()
        p_im.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_im.paragraph_format.space_after = Pt(6)
        p_im.add_run().add_picture(str(img_p), width=Inches(5.35))

    # --- PAGES 5-10: LEGO-STYLE VISUAL STEPS 1..6 ---
    for st in LEGO_STEPS:
        doc.add_page_break()
        # Step Header Banner
        hdr = doc.add_table(rows=1, cols=2)
        hdr.alignment = WD_TABLE_ALIGNMENT.CENTER
        c_num = hdr.cell(0, 0)
        c_ttl = hdr.cell(0, 1)
        c_num.width = Inches(1.25)
        c_ttl.width = Inches(6.05)
        set_cell_shading(c_num, "EA580C")
        set_cell_shading(c_ttl, "0F172A")
        set_cell_margins(c_num, 100, 100, 100, 100)
        set_cell_margins(c_ttl, 100, 100, 140, 120)
        pn = c_num.paragraphs[0]; pn.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rn = pn.add_run(f"STEP {st['num']}"); rn.bold = True; rn.font.size = Pt(16); rn.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        pt = c_ttl.paragraphs[0]
        rt = pt.add_run(st["title"] + "\n"); rt.bold = True; rt.font.size = Pt(13); rt.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        rp = pt.add_run("Parts Needed: " + st["parts"]); rp.font.size = Pt(9); rp.font.color.rgb = RGBColor(0xFD, 0xBA, 0x74)

        doc.add_paragraph().paragraph_format.space_after = Pt(4)

        # Big 3D LEGO Visual
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(st["img"]), width=Inches(6.35))

        # Step bullets
        for btxt in st["bullets"]:
            pb = doc.add_paragraph(style="List Bullet")
            pb.paragraph_format.space_before = Pt(2)
            pb.paragraph_format.space_after = Pt(3)
            rb = pb.add_run(btxt)
            rb.font.size = Pt(9.8)

        doc.add_paragraph().paragraph_format.space_after = Pt(4)
        add_callout_box_docx(doc, "PRO BUILD TIP:", st["tip"])

    doc.save(str(DOCX_PATH))
    print(f"SAVED WORD GUIDE -> {DOCX_PATH}")


# ============================================================================
# 2. PRINT-READY PDF BUILDER (REPORTLAB PLATYPUS)
# ============================================================================
def build_pdf() -> None:
    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=letter,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.50 * inch,
        bottomMargin=0.50 * inch,
        title="EmberCore Cyber-Greeble EVA Foam Bracer v1 — Assembly Manual",
        author="@cosplaydad3d",
    )

    styles = getSampleStyleSheet()
    st_h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=14, textColor=colors.HexColor("#0F172A"), spaceBefore=4, spaceAfter=6)
    st_body = ParagraphStyle("Body", parent=styles["Normal"], fontName="Helvetica", fontSize=9.3, leading=13, textColor=colors.HexColor("#1E293B"))
    st_small = ParagraphStyle("Small", parent=styles["Normal"], fontName="Helvetica", fontSize=8.3, leading=11, textColor=colors.HexColor("#334155"))
    st_center = ParagraphStyle("Center", parent=st_small, alignment=TA_CENTER)
    st_bullet = ParagraphStyle("Bul", parent=st_body, leftIndent=14, bulletIndent=4, spaceBefore=2, spaceAfter=3)
    st_tbl_h = ParagraphStyle("TH", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=8.4, textColor=colors.white)
    st_tbl_c = ParagraphStyle("TC", parent=styles["Normal"], fontName="Helvetica", fontSize=8.3, leading=10.8, textColor=colors.HexColor("#1E293B"))
    st_tbl_b = ParagraphStyle("TB", parent=st_tbl_c, fontName="Helvetica-Bold")

    story = []
    usable_w = letter[0] - 1.10 * inch  # 7.40 in

    def rl_img(path: Path, max_w_in: float, max_h_in: float) -> RLImage:
        from PIL import Image as PILImage
        with PILImage.open(path) as im:
            iw, ih = im.size
        aspect = iw / ih
        w = max_w_in * inch
        h = w / aspect
        if h > max_h_in * inch:
            h = max_h_in * inch
            w = h * aspect
        return RLImage(str(path), width=w, height=h)

    def callout_box(title: str, body: str, bg_hex="#FFF7ED", accent_hex="#EA580C") -> Table:
        p = Paragraph(f'<font color="{accent_hex}"><b>{title}</b></font>  {body}', st_body)
        t = Table([[p]], colWidths=[usable_w])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg_hex)),
            ("LINEBEFORE", (0, 0), (0, -1), 4, colors.HexColor(accent_hex)),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ]))
        return t

    # --- PAGE 1: COVER ---
    cov_title = Paragraph(
        '<font color="#FB923C" size="9"><b>@COSPLAYDAD3D  |  LASER &amp; CUT WORKSHOP SERIES</b></font><br/>'
        '<font color="#FFFFFF" size="18"><b>EMBERCORE CYBER-GREEBLE EVA FOAM BRACER (v2)</b></font><br/>'
        '<font color="#CBD5E1" size="9.5">Consolidated 14-Piece Edition  •  Cordless Battery &amp; 5V USB Options  •  5 mm + 2 mm Black EVA</font>',
        ParagraphStyle("Cov", alignment=TA_CENTER, leading=19),
    )
    t_cov = Table([[cov_title]], colWidths=[usable_w])
    t_cov.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))
    story.append(t_cov)
    story.append(Spacer(1, 8))

    story.append(rl_img(DIR_3D / "Hero_01_3Quarter_Studio.png", 6.8, 4.35))
    story.append(Spacer(1, 6))

    ortho_row = [[
        rl_img(DIR_3D / "Hero_02_Dorsal_Top.png", 3.55, 2.35),
        rl_img(DIR_3D / "Hero_03_Side_Profile.png", 3.55, 2.35),
    ], [
        Paragraph("Dorsal Top Verification (3D Wrapped Cut Files)", st_center),
        Paragraph("Outer Side Profile Verification (14 mm Layered Stack)", st_center),
    ]]
    t_ortho = Table(ortho_row, colWidths=[usable_w * 0.5, usable_w * 0.5])
    t_ortho.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(t_ortho)
    story.append(Spacer(1, 8))

    spec_data = [
        [Paragraph(f"<b>{k}</b>", ParagraphStyle("SK", alignment=TA_CENTER, fontSize=8, textColor=colors.white))
         for k in ["TOTAL PARTS", "POWER OPTIONS", "ASSEMBLY TIME", "SHEET SIZE"]],
        [Paragraph(f"<b>{v}</b>", ParagraphStyle("SV", alignment=TA_CENTER, fontSize=9.2, textColor=colors.HexColor("#0F172A")))
         for v in ["14 Foam + 1 Diffuser", "Cordless OR 5V USB", "~25-35 Minutes", "<= 300 x 240 mm"]],
    ]
    t_spec = Table(spec_data, colWidths=[usable_w * 0.25] * 4)
    t_spec.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EA580C")),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F1F5F9")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t_spec)
    story.append(PageBreak())

    # --- PAGE 2: BOM & LASER SETTINGS ---
    story.append(Paragraph("1. Bill of Materials & Tools", st_h1))
    bom_data = [[Paragraph(h, st_tbl_h) for h in ["Item", "Qty / Size", "Notes & Sourcing"]]]
    for a, b, c in BOM_ROWS:
        bom_data.append([Paragraph(a, st_tbl_b), Paragraph(b, st_tbl_c), Paragraph(c, st_tbl_c)])
    t_bom = Table(bom_data, colWidths=[1.85 * inch, 1.55 * inch, 4.0 * inch])
    t_bom.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t_bom)
    story.append(Spacer(1, 10))

    story.append(callout_box(
        "LASER SAFETY WARNING — EVA FOAM ONLY:",
        "Use ONLY verified closed-cell EVA cosplay foam (e.g. Hobby Lobby black EVA rolls). "
        "NEVER cut PVC, vinyl, or unknown foams (chlorine gas damages optics and is toxic). "
        "Keep Exhaust + Air Assist ON and never leave the laser unattended.",
        bg_hex="#FEF2F2", accent_hex="#DC2626",
    ))
    story.append(Spacer(1, 12))

    story.append(Paragraph("2. Laser Layer Key & Starter Cut Settings", st_h1))
    l_data = [[Paragraph(h, st_tbl_h) for h in ["Layer", "Operation", "OMTech 2028 CO2", "Bambu Suite (.lac)", "Purpose"]]]
    for row in LASER_LAYERS:
        l_data.append([Paragraph(row[0], st_tbl_b)] + [Paragraph(x, st_tbl_c) for x in row[1:]])
    t_las = Table(l_data, colWidths=[0.95 * inch, 1.35 * inch, 1.45 * inch, 1.45 * inch, 2.20 * inch])
    t_las.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t_las)
    story.append(Spacer(1, 10))

    story.append(callout_box(
        "LIGHTBURN & MAKERWORLD WORKFLOW:",
        "Open the native .lbrn2 files in 02_LightBurn_Files/ directly in LightBurn (OMTech 2028) — layers are pre-ordered so Hidden Marks & Micro-Hex score BEFORE outer cuts drop parts. "
        "For MakerWorld (.lac), import the 300 x 240 mm SVGs from 03_MakerWorld_BambuSuite_SVGs/ into Bambu Suite, assign official Bambu material presets, and save as .lac.",
        bg_hex="#EFF6FF", accent_hex="#2563EB",
    ))
    story.append(PageBreak())

    # --- PAGES 3-4: SHEET BLUEPRINTS ---
    story.append(Paragraph("3. Cut Sheet Blueprints & Part ID Maps", st_h1))
    story.append(Paragraph("All sheets fit inside 300 x 240 mm (fits OMTech 2028, standard 12x12\" EVA sheets, and Bambu H2D / H2C / R1).", st_body))
    story.append(Spacer(1, 6))

    for idx, (sname, mat, pids, desc, img_p) in enumerate(SHEET_INVENTORY):
        if idx == 2:
            story.append(PageBreak())
        block = [
            Paragraph(f'<font color="#EA580C"><b>{sname} — {mat}</b></font>  |  <b>Parts:</b> {pids}', st_body),
            Paragraph(desc, st_small),
            Spacer(1, 3),
            rl_img(img_p, 6.4, 3.75),
            Spacer(1, 8),
        ]
        story.append(KeepTogether(block))

    # --- PAGES 5-10: LEGO-STYLE VISUAL STEPS 1..6 ---
    for st in LEGO_STEPS:
        story.append(PageBreak())
        hdr = Table([[
            Paragraph(f"<b>STEP {st['num']}</b>", ParagraphStyle("SN", alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=15, textColor=colors.white)),
            Paragraph(
                f'<font color="#FFFFFF" size="12"><b>{st["title"]}</b></font><br/>'
                f'<font color="#FDBA74" size="8.8"><b>Parts Needed:</b> {st["parts"]}</font>',
                ParagraphStyle("ST", leading=14),
            ),
        ]], colWidths=[1.25 * inch, usable_w - 1.25 * inch])
        hdr.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#EA580C")),
            ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#0F172A")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (1, 0), (1, 0), 10),
        ]))
        story.append(hdr)
        story.append(Spacer(1, 8))

        story.append(rl_img(st["img"], 6.75, 4.75))
        story.append(Spacer(1, 8))

        for btxt in st["bullets"]:
            story.append(Paragraph(btxt, st_bullet, bulletText="•"))
        story.append(Spacer(1, 6))
        story.append(callout_box("PRO BUILD TIP:", st["tip"]))

    # --- BONUS PAGE 11: EXACT 1:1 PRINTABLE SCISSOR TEMPLATE FOR DIFFUSER D1 ---
    story.append(PageBreak())
    story.append(Paragraph("Bonus: 1:1 Full-Scale Printable Template — Frosted Diffuser Strip (D1)", st_h1))
    story.append(Paragraph(
        "Prefer not to laser-cut translucent plastic? Print THIS PAGE at <b>100% / Actual Size</b> (verify the 50 mm scale bar with a ruler), "
        "tape it over frosted polypropylene binder divider, heavy vellum, baking parchment, or 1 mm white craft foam, and scissor-cut along the solid outline!",
        st_body,
    ))
    story.append(Spacer(1, 12))

    # Load exact D1 flat outline from Sheet3_Diffuser_Strip.svg
    import xml.etree.ElementTree as ET
    d1_svg = ROOT / "03_MakerWorld_BambuSuite_SVGs" / "Sheet3_Diffuser_Strip.svg"
    d1_pts_mm: List[Tuple[float, float]] = []
    if d1_svg.exists():
        tree = ET.parse(d1_svg)
        for el in tree.iter():
            if el.tag.endswith("g") and el.attrib.get("id") == "C00_Cut_Through":
                for p_el in el:
                    d_attr = p_el.attrib.get("d", "")
                    toks = d_attr.replace("M ", "").replace("L ", "").replace(" Z", "").split()
                    pts = [(float(toks[i]), float(toks[i + 1])) for i in range(0, len(toks) - 1, 2)]
                    if len(pts) > len(d1_pts_mm):
                        d1_pts_mm = pts

    class ExactDiffuserTemplate(Flowable):
        def __init__(self, pts: List[Tuple[float, float]]):
            super().__init__()
            self.pts = pts
            if pts:
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                self.minx, self.maxx = min(xs), max(xs)
                self.miny, self.maxy = min(ys), max(ys)
                self.w_mm = self.maxx - self.minx
                self.h_mm = self.maxy - self.miny
            else:
                self.minx = self.miny = 0.0
                self.w_mm, self.h_mm = 166.0, 62.0
            self.width = max(self.w_mm + 16.0, 175.0) * rl_mm
            self.height = (self.h_mm + 34.0) * rl_mm

        def draw(self):
            c = self.canv
            ox = 8.0 * rl_mm
            oy = 22.0 * rl_mm
            # Exact 50mm Calibration Ruler at bottom
            c.setStrokeColor(colors.HexColor("#0F172A"))
            c.setFillColor(colors.HexColor("#0F172A"))
            c.setLineWidth(1.2)
            c.rect(ox, 4.0 * rl_mm, 50.0 * rl_mm, 5.0 * rl_mm, stroke=1, fill=0)
            for t_mm in range(0, 51, 10):
                c.line(ox + t_mm * rl_mm, 4.0 * rl_mm, ox + t_mm * rl_mm, 10.5 * rl_mm)
            c.setFont("Helvetica-Bold", 8.5)
            c.drawString(ox + 53.0 * rl_mm, 5.2 * rl_mm, "50.0 mm EXACT SCALE CHECK (Print at 100% — Do Not Shrink to Fit)")

            if self.pts:
                p = c.beginPath()
                x0, y0 = self.pts[0]
                p.moveTo(ox + (x0 - self.minx) * rl_mm, oy + (self.maxy - y0) * rl_mm)
                for x, y in self.pts[1:]:
                    p.lineTo(ox + (x - self.minx) * rl_mm, oy + (self.maxy - y) * rl_mm)
                p.close()
                c.setFillColor(colors.HexColor("#FFF7ED"))
                c.setStrokeColor(colors.HexColor("#0F172A"))
                c.setLineWidth(1.4)
                c.drawPath(p, stroke=1, fill=1)
                c.setFillColor(colors.HexColor("#EA580C"))
                c.setFont("Helvetica-Bold", 11)
                c.drawCentredString(
                    ox + self.w_mm * 0.5 * rl_mm,
                    oy + self.h_mm * 0.5 * rl_mm,
                    f"D1 — EMBERCORE DIFFUSER STRIP ({self.w_mm:.1f} x {self.h_mm:.1f} mm)",
                )

    story.append(ExactDiffuserTemplate(d1_pts_mm))

    doc.build(story)
    print(f"SAVED PDF GUIDE  -> {PDF_PATH}")


def main() -> None:
    DIR_GUIDE.mkdir(parents=True, exist_ok=True)
    build_docx()
    build_pdf()


if __name__ == "__main__":
    main()
