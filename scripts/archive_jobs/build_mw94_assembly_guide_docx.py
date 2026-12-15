#!/usr/bin/env python3
"""
Generates the Illustrated Step-by-Step Microsoft Word Assembly Manual (.docx)
for `MW_94_Kinetic_Blooming_Lotus_Tea_Lamp` (`MW_94_Kinetic_Blooming_Lotus_Assembly_Guide.docx`).
"""

from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root

# Brand Palette
RGB_FOREST = RGBColor(0x1E, 0x3A, 0x24)
RGB_BRONZE = RGBColor(0x9A, 0x63, 0x1E)
RGB_CHARCOAL = RGBColor(0x22, 0x25, 0x2A)
RGB_MUTED = RGBColor(0x55, 0x5B, 0x62)
HEX_FOREST = "1E3A24"
HEX_SAGE_BG = "EEF4EE"
HEX_AMBER_BG = "FDF6EC"
HEX_BRONZE_BORDER = "B87A28"
HEX_FOREST_BORDER = "2C5E36"
HEX_ROW_ALT = "F6F8F6"


def set_cell_shading(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_callout_left_border(cell, hex_color: str, sz_eighths: int = 36) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'  <w:top w:val="none"/>'
        f'  <w:left w:val="single" w:sz="{sz_eighths}" w:space="0" w:color="{hex_color}"/>'
        f'  <w:bottom w:val="none"/>'
        f'  <w:right w:val="none"/>'
        f"</w:tcBorders>"
    )
    tcPr.append(borders)


def add_callout_box(doc: Document, title: str, body_text: str, kind: str = "check") -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.5)
    bg = HEX_SAGE_BG if kind == "check" else HEX_AMBER_BG
    bd = HEX_FOREST_BORDER if kind == "check" else HEX_BRONZE_BORDER
    title_rgb = RGB_FOREST if kind == "check" else RGB_BRONZE
    set_cell_shading(cell, bg)
    set_callout_left_border(cell, bd, 36)
    set_cell_margins(cell, top=120, bottom=120, left=200, right=180)

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    r_t = p.add_run(title + "\n")
    r_t.bold = True
    r_t.font.name = "Segoe UI"
    r_t.font.size = Pt(10.5)
    r_t.font.color.rgb = title_rgb

    r_b = p.add_run(body_text)
    r_b.font.name = "Segoe UI"
    r_b.font.size = Pt(9.8)
    r_b.font.color.rgb = RGB_CHARCOAL

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(6)


def annotate_step_images(steps_dir: Path) -> tuple[dict[str, Path], Path]:
    """
    Adds crisp top header badges + bottom non-overlapping part/color legends onto the 7 Blender
    step renders and builds a single 1280px 4x2 visual QA proof sheet.
    """
    font_b = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 26)
    font_s = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 20)
    font_tag = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22)

    specs = [
        (
            "Step_0_Parts_Map.png",
            "FIG 1  -  COMPLETE PARTS IDENTIFICATION MAP (01-10)",
            "Back (L->R): [01] Base | [02] Twist Ring | [03] Gallery | [04] Crown    ||    Front (L->R): [05] Outer Petal | [06] Inner Petal | [07] Sun | [08] Planet | [09] Y-Link | [10] Pin Jig",
            [
                (230, 175, "01 Base (x1)"),
                (555, 175, "02 Twist Ring (x1)"),
                (920, 175, "03 Gallery (x1)"),
                (1255, 175, "04 Crown (x1)"),
                (205, 845, "05 Outer (x6)"),
                (445, 845, "06 Inner (x6)"),
                (675, 845, "07 Sun (x1)"),
                (875, 845, "08 Planet (x6)"),
                (1060, 845, "09 Y-Link (x12)"),
                (1295, 845, "10 Pin Jig (x1)"),
            ],
        ),
        (
            "Step_1_Pin_Jig.png",
            "STEP 1 OF 6  -  SNIP 42x EXACT 10.20 mm BRONZE FILAMENT PINS",
            "Push raw 1.75 mm Silk Bronze filament into left tunnel until visible in top sight hole -> Snip dead-flush against flat left face!",
            [
                (260, 565, "1. Push 1.75mm Filament In"),
                (485, 235, "Flush-Snip Face (10.20 mm Stop)"),
                (815, 290, "2. Flush-Press Dimple Pad"),
                (1065, 195, "3. Service Push-Out Drift Pin"),
                (765, 725, "Finished 10.20 mm Pins (Make 42x)"),
            ],
        ),
        (
            "Step_2_Twist_Ring.png",
            "STEP 2 OF 6  -  SEAT KNURLED TWIST RING (02) AT CLOSED-BUD STOP",
            "Drop [02] Knurled Twist Ring onto [01] Base Foot's 45-deg conical bearing seat and twist CLOCKWISE (CW) until it hits the solid stop.",
            [
                (675, 165, "02 Knurled Twist Ring (Drop Down & Twist CW to Stop)"),
                (675, 765, "01 Stationary Base Foot (Central Hex Post + 6 Planet Axles)"),
            ],
        ),
        (
            "Step_3_Gears_Crown.png",
            "STEP 3 OF 6  -  INSTALL SUN GEAR (07), RISING CROWN (04) & 6 PLANETS (08)",
            "Thread [07] Sun Gear onto [04] Rising Crown stem -> Slide hex bore down onto central hex post -> Drop all 6x [08] Planet Gears onto axles.",
            [
                (675, 115, "04 Rising Tea-Light Crown (Slide Hex Bore Down to Bottom)"),
                (960, 420, "08 Bronze Planet Gear x6 (Flat Down, Boss Up)"),
                (675, 775, "07 Bronze Sun Gear (Threaded onto Crown Stem)"),
            ],
        ),
        (
            "Step_4_Gallery_Lock.png",
            "STEP 4 OF 6  -  LOCK MOVEMENT CAGE WITH GALLERY FRAME (03) & 6 PINS",
            "Flip [03] Gallery Frame right-side-up (6 outer clevises pointing DOWN between gears), seat onto 6 D-tenons & press 6x bronze pins flush!",
            [
                (675, 165, "03 Gallery Clevis Frame (Flipped Right-Side-Up onto 6 Axles)"),
                (780, 755, "Press 6x 10.20mm Bronze Lock Pins Flush into Tenon Bosses"),
            ],
        ),
        (
            "Step_5_Links_Inner.png",
            "STEP 5 OF 6  -  PIN 6 INNER Y-LINKAGES (09) & 6 INNER PETALS (06) FIRST!",
            "IMPORTANT ORDER: Pin the 6x INNER [09] Y-Linkages (tongue DOWN, Y-fork UP) -> Then pin all 6x [06] INNER Petals BEFORE Outer tier!",
            [
                (675, 115, "Install All 6x [06] Inner Filigree Petals FIRST (Wide Finger Access!)"),
                (675, 815, "6x Inner [09] Bronze Y-Linkages (Single Tongue Down, Y-Fork Up)"),
            ],
        ),
        (
            "Step_6_Outer_Complete.png",
            "STEP 6 OF 6  -  PIN 6 OUTER LINKAGES + PETALS (05), ADD LED TEA LIGHT!",
            "Pin remaining 6x OUTER [09] Y-Linkages + 6x [05] Outer Petals -> Drop dia 38mm LED Tea Light into cup -> Twist 180-deg CCW to bloom!",
            [
                (675, 105, "Drop Standard 38mm / Bambu KC007 LED Tea Light into Cup"),
                (295, 285, "Pin Remaining 6x [09] Linkages + 6x [05] Outer Petals Last"),
                (675, 825, "Twist Knurled Base 180-deg Counter-Clockwise (CCW) to Bloom!"),
            ],
        ),
    ]

    out_map: dict[str, Path] = {}
    thumbs: list[Image.Image] = []

    for fname, header, footer, tags in specs:
        im = Image.open(steps_dir / fname).convert("RGB")
        W, H = im.size
        canvas = Image.new("RGB", (W, H + 54), (28, 34, 30))
        canvas.paste(im, (0, 0))
        draw = ImageDraw.Draw(canvas)

        # Top pill badge
        tw = int(draw.textlength(header, font=font_b)) + 44
        draw.rounded_rectangle([18, 16, 18 + tw, 62], radius=10, fill=(30, 58, 36), outline=(196, 142, 58), width=2)
        draw.text((38, 25), header, fill=(252, 246, 232), font=font_b)

        # Clean floating pill tags (positioned in clean negative space / margins without messy crossing lines)
        for tx, ty, tlabel in tags:
            lw = int(draw.textlength(tlabel, font=font_tag)) + 24
            x0 = max(12, min(W - lw - 12, int(tx - lw // 2)))
            y0 = max(72, min(H - 44, int(ty - 17)))
            draw.rounded_rectangle([x0, y0, x0 + lw, y0 + 34], radius=8, fill=(255, 255, 255), outline=(44, 94, 54), width=2)
            draw.text((x0 + 12, y0 + 6), tlabel, fill=(28, 42, 32), font=font_tag)

        # Bottom caption bar
        draw.rectangle([0, H, W, H + 54], fill=(28, 36, 31))
        draw.line([(0, H), (W, H)], fill=(184, 122, 40), width=3)
        draw.text((22, H + 15), footer, fill=(242, 238, 228), font=font_s)

        out_jpg = steps_dir / (Path(fname).stem + "_Annotated.jpg")
        canvas.save(out_jpg, quality=92)
        out_map[fname] = out_jpg
        thumbs.append(canvas.resize((640, 420), Image.Resampling.LANCZOS))

    # Build single 1280x1680 2x4 visual QA proof sheet of all annotated manual diagrams
    proof = Image.new("RGB", (1280, 1680), (20, 22, 24))
    for i, th in enumerate(thumbs):
        proof.paste(th, ((i % 2) * 640, (i // 2) * 420))
    proof_path = steps_dir / "MW_94_Assembly_Manual_Diagrams_Proof_1280.jpg"
    proof.save(proof_path, quality=85)
    return out_map, proof_path


def build_docx(proj_dir: Path, annotated: dict[str, Path]) -> Path:
    doc = Document()

    # Configure narrow-clean 0.75" margins for spacious, modern technical manual layout
    for sec in doc.sections:
        sec.top_margin = Inches(0.65)
        sec.bottom_margin = Inches(0.65)
        sec.left_margin = Inches(0.75)
        sec.right_margin = Inches(0.75)

        # Header & Footer
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rh = hdr.add_run("@CosplayDad3D  •  MW_94 Kinetic Blooming Lotus Tea Lamp — Official Assembly Manual")
        rh.font.name = "Segoe UI"
        rh.font.size = Pt(8.5)
        rh.font.color.rgb = RGB_MUTED

        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rf = ftr.add_run("0 Supports  •  0 Metal Screws  •  0 Glue  •  Watchmaker's 1.75 mm Filament Pin System  •  LED Tea Lights Only")
        rf.font.name = "Segoe UI"
        rf.font.size = Pt(8.5)
        rf.font.color.rgb = RGB_MUTED

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Segoe UI"
    normal_style.font.size = Pt(10)
    normal_style.font.color.rgb = RGB_CHARCOAL

    # =========================================================================
    # COVER / TITLE HEADER + HERO PHOTO
    # =========================================================================
    p_kicker = doc.add_paragraph()
    p_kicker.paragraph_format.space_before = Pt(0)
    p_kicker.paragraph_format.space_after = Pt(2)
    rk = p_kicker.add_run("@COSPLAYDAD3D HOROLOGICAL BUILD GUIDE  •  MODEL MW_94")
    rk.bold = True
    rk.font.size = Pt(9.5)
    rk.font.color.rgb = RGB_BRONZE

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(4)
    rt = p_title.add_run("Kinetic Blooming Lotus Tea Lamp")
    rt.bold = True
    rt.font.size = Pt(22)
    rt.font.color.rgb = RGB_FOREST

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(8)
    rs = p_sub.add_run(
        "Step-by-Step Illustrated Assembly Guide — Star-Planetary Clockwork Geartrain (60 : 15 : 30), "
        "Self-Locking Helical Tea-Light Elevator & Zero-Slop 1.75 mm Filament Rivet Pin System"
    )
    rs.italic = True
    rs.font.size = Pt(10.5)
    rs.font.color.rgb = RGB_MUTED

    hero_img = proj_dir / "02_Paint_And_Finish_Concepts" / "MW_94_Hero_Studio_Scene.jpg"
    if hero_img.exists():
        ph = doc.add_paragraph()
        ph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ph.paragraph_format.space_after = Pt(8)
        ph.add_run().add_picture(str(hero_img), width=Inches(6.85))

    # Quick-Specs Summary Strip Table
    spec_tbl = doc.add_table(rows=1, cols=4)
    spec_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    quick_specs = [
        ("SLICER SUPPORTS", "NONE (0 Supports)"),
        ("HARDWARE / GLUE", "0 Screws • 0 Glue"),
        ("FILAMENT PINS", "42× (10.20 mm Cut)"),
        ("BLOOM ACTION", "180° Click-Lock Detents"),
    ]
    for idx, (k_lbl, v_lbl) in enumerate(quick_specs):
        c = spec_tbl.cell(0, idx)
        set_cell_shading(c, HEX_SAGE_BG)
        set_cell_margins(c, top=80, bottom=80, left=100, right=100)
        cp = c.paragraphs[0]
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_after = Pt(0)
        r1 = cp.add_run(k_lbl + "\n")
        r1.bold = True
        r1.font.size = Pt(8)
        r1.font.color.rgb = RGB_BRONZE
        r2 = cp.add_run(v_lbl)
        r2.bold = True
        r2.font.size = Pt(9.5)
        r2.font.color.rgb = RGB_FOREST

    add_callout_box(
        doc,
        "🔥 LED TEA LIGHTS ONLY — FIRE SAFETY & SHADOW PROJECTION TIP",
        "Always use an LED tea light (standard Ø37–38 mm puck or Bambu Lab KC007 LED Flame Tea Light Set) inside the Ø39.4 mm cup. "
        "NEVER place a real burning wax flame inside PLA or PETG petals! For razor-sharp radial leaf-vein shadows across your table, "
        "use a clear-lens warm white point-source LED tea light (frosted plastic domes soften shadows into a gentle ambient glow).",
        kind="warn",
    )

    # =========================================================================
    # SECTION 1: PARTS IDENTIFICATION MAP & BILL OF MATERIALS
    # =========================================================================
    h1 = doc.add_paragraph()
    h1.paragraph_format.keep_with_next = True
    h1.paragraph_format.space_before = Pt(6)
    h1.paragraph_format.space_after = Pt(4)
    rh1 = h1.add_run("1. Parts Identification Map & Bill of Materials")
    rh1.bold = True
    rh1.font.size = Pt(14.5)
    rh1.font.color.rgb = RGB_FOREST

    p_map = doc.add_paragraph()
    p_map.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_map.paragraph_format.space_after = Pt(6)
    p_map.add_run().add_picture(str(annotated["Step_0_Parts_Map.png"]), width=Inches(6.85))

    bom_rows = [
        ("01", "01_Stationary_Base_Foot_x1.stl", "1", "Plate 1 (Matte Body)", "Flat on Z=0; central hex column & 6 planet axles"),
        ("02", "02_Knurled_Twist_Ring_x1.stl", "1", "Plate 1 (Matte Body)", "Ø104 mm diamond-knurled ring; 60T internal gear"),
        ("03", "03_Gallery_Clevis_Frame_x1.stl", "1", "Plate 1 (Matte Body)", "Prints upside-down (0 supports); flip over to assemble!"),
        ("04", "04_Rising_TeaLight_Crown_x1.stl", "1", "Plate 1 (Matte Body)", "2-start lead-screw stem, 12 upper clevises & Ø39.4mm cup"),
        ("05", "05_Outer_Filigree_Petal_x6.stl", "6", "Plate 2 (Matte Petals)", "Larger outer tier (upright on keel; optional 5 mm outer brim)"),
        ("06", "06_Inner_Filigree_Petal_x6.stl", "6", "Plate 2 (Matte Petals)", "Smaller inner tier (install FIRST; optional 5 mm outer brim)"),
        ("07", "07_Bronze_Sun_LeadScrew_Gear_x1.stl", "1", "Plate 3 (Silk Bronze)", "30T gear + extended 2-start 51° self-locking chimney nut"),
        ("08", "08_Bronze_Planet_Gear_x6.stl", "6", "Plate 3 (Silk Bronze)", "15T clockwork pinions (flat down; +2.4–4.0 mm top air gap)"),
        ("09", "09_Bronze_Y_Linkage_x12.stl", "12", "Plate 3 (Silk Bronze)", "100% identical universal 37.8 mm Y-wishbone struts"),
        ("10", "10_Watchmakers_Filament_Pin_Jig_x1.stl", "1", "Plate 3 (Silk Bronze)", "3-in-1 10.20 mm snip tunnel, press pad & drift pin"),
        ("—", "Raw 1.75 mm Silk Bronze Filament", "~45 cm", "Off Your Spool (< 1.5 g)", "Snipped into 42× identical 10.20 mm flush hinge pins"),
        ("—", "Ø37–38 mm LED Tea Light (KC007)", "1", "Store / Bambu KC007", "Drops into central Ø39.4 mm cup (LED ONLY)"),
    ]

    btbl = doc.add_table(rows=len(bom_rows) + 1, cols=5)
    btbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    col_widths = [Inches(0.45), Inches(2.45), Inches(0.55), Inches(1.35), Inches(2.10)]
    headers = ["ID", "STL File / Component", "Qty", "Plate / Color", "Orientation & Assembly Role"]
    for ci, htxt in enumerate(headers):
        cell = btbl.cell(0, ci)
        cell.width = col_widths[ci]
        set_cell_shading(cell, HEX_FOREST)
        set_cell_margins(cell, top=70, bottom=70, left=80, right=80)
        cp = cell.paragraphs[0]
        cp.paragraph_format.space_after = Pt(0)
        rr = cp.add_run(htxt)
        rr.bold = True
        rr.font.size = Pt(8.8)
        rr.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for ri, row_data in enumerate(bom_rows, start=1):
        bg_hex = HEX_ROW_ALT if (ri % 2 == 0) else "FFFFFF"
        for ci, val in enumerate(row_data):
            cell = btbl.cell(ri, ci)
            cell.width = col_widths[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, bg_hex)
            set_cell_margins(cell, top=55, bottom=55, left=80, right=80)
            cp = cell.paragraphs[0]
            cp.paragraph_format.space_after = Pt(0)
            if ci in (0, 2):
                cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            rr = cp.add_run(val)
            rr.font.size = Pt(8.5)
            if ci == 0:
                rr.bold = True
                rr.font.color.rgb = RGB_FOREST

    doc.add_page_break()

    # =========================================================================
    # SECTION 2: STEP-BY-STEP ILLUSTRATED ASSEMBLY (STEPS 1 - 6)
    # =========================================================================
    h2 = doc.add_paragraph()
    h2.paragraph_format.keep_with_next = True
    h2.paragraph_format.space_before = Pt(2)
    h2.paragraph_format.space_after = Pt(6)
    rh2 = h2.add_run("2. Step-by-Step Illustrated Assembly")
    rh2.bold = True
    rh2.font.size = Pt(15)
    rh2.font.color.rgb = RGB_FOREST

    assembly_steps = [
        (
            "Step 1 of 6 — Cut 42× Precision 10.20 mm Pins with the Watchmaker's Jig (Part 10)",
            "Step_1_Pin_Jig.png",
            [
                "Unspool ~50 cm of straight 1.75 mm Silk Bronze/Gold PLA filament (matching your gears and linkages). Straighten any strong spool curve gently between your fingers.",
                "Push the filament end into the hole on the flat left shear face of [10] Watchmaker's Pin Jig until you see the tip hit the hard stop at the end of the top sight window (exact 10.20 mm depth).",
                "Hold your flush cutters flat against the vertical left face of the jig (flat side of the cutter blades against the jig!) and snip cleanly.",
                "Repeat to make 42 identical 10.20 mm pins (6 for the Gallery Frame lock + 12 for lower Gallery clevises + 12 for upper Crown clevises + 12 for Petal-to-Linkage Y-forks). Every clevis on the entire lamp uses this one universal 10.40 mm clevis / 10.20 mm pin standard!",
            ],
            "✓ WHY IT NEVER LOOKS SLOPPY: Every clevis measures 10.40 mm wide while every jig-cut pin measures 10.20 mm. Pressing a pin home with the circular dimple pad on top of the jig seats BOTH ends 0.10 mm uniformly recessed inside the sculpted bevel collars—and every pin corridor is 100% clear from both left and right sides!",
        ),
        (
            "Step 2 of 6 — Seat the Knurled Twist Ring (Part 02) at the Closed-Bud Hard Stop",
            "Step_2_Twist_Ring.png",
            [
                "Place [01] Stationary Base Foot flat on your workbench (@cosplaydad3d shield facing down against the table).",
                "Lower [02] Knurled Twist Ring (internal gear teeth at the top rim, smooth 45° conical bearing at the bottom) straight down over the 6 stationary axles until it seats smoothly onto the conical bearing.",
                "CRITICAL TIMING SYNC: Rotate [02] Knurled Twist Ring CLOCKWISE (↻, viewed from above) until you feel it rest solidly against its internal rotary hard-stop key. Leave it resting at this Clockwise stop (= Closed Bud 0° home position) through Step 4!",
            ],
            "✓ WATCHMAKER'S CHECK: Spin the Knurled Twist Ring counter-clockwise (↺) and back clockwise (↻)—it should glide effortlessly through exactly 180° between two crisp, solid internal stops while hovering 0.45 mm above the tabletop.",
        ),
        (
            "Step 3 of 6 — Install Sun Nut Gear (Part 07), Rising Crown (Part 04) & 6 Planet Gears (Part 08)",
            "Step_3_Gears_Crown.png",
            [
                "Hold [07] Bronze Sun Lead-Screw Gear (gear teeth at the bottom, smooth cylindrical barrel collar at the top) and thread it 2–3 turns onto the bottom helical screw stem of [04] Rising Tea-Light Crown.",
                "Align the rounded hexagonal bore inside [04] Rising Crown with the central hexagonal column of [01] Base Foot, and slide it straight down while rotating [07] Sun Gear until the Sun Gear seats flat on its central thrust ring and the Crown stem bottoms out gently in the center well (lowest Closed-Bud height).",
                "Double-check that [02] Knurled Twist Ring is still turned all the way CLOCKWISE (↻) against its Closed-Bud hard stop!",
                "Drop all 6× [08] Bronze Planet Gears onto the 6 stationary vertical axles (100% flat gear face DOWN, raised center hub ring UP), wiggling slightly by half a tooth so each planet meshes cleanly with BOTH the central Sun Gear and the outer Twist Ring!",
            ],
            "✓ WATCHMAKER'S CHECK: Before locking the top frame on, twist [02] Knurled Ring ~30° counter-clockwise (↺) and back clockwise (↻) to its stop. You should see all 6 bronze planet gears spin smoothly in unison and watch the central Tea-Light Crown begin to rise straight up without rotating!",
        ),
        (
            "Step 4 of 6 — Flip Gallery Clevis Frame (Part 03) Right-Side-Up & Lock with 6 Pins",
            "Step_4_Gallery_Lock.png",
            [
                "Take [03] Gallery Clevis Frame off the print plate and FLIP IT 180° OVER so its smooth flat ring faces UP and its 6 long outer clevis forks point DOWNWARD.",
                "IMPORTANT ALIGNMENT TIP (DO NOT USE THE 6 ROUND TOP HOLES!): The 6 round holes visible on the top face of [03] are decorative viewing cutouts — NOT axle holes! Flip [03] over to see the 6 actual blind D-shaped shaft sockets tucked directly underneath the 6 SHORT inner forks.",
                "Rotate [03] so the 6 SHORT inner forks sit directly OVER the 6 planet gear shafts and the 6 LONG outer forks drop cleanly down into the open gaps BETWEEN the 6 bronze gears, then press [03] firmly down flush onto all 6 axle shoulders.",
                "Push 6× 10.20 mm Bronze Filament Pins horizontally through the 6 sculpted pin-highway channels into the 6 tenon bosses, then press each pin flush using the dimple press pad on [10] Watchmaker's Jig.",
            ],
            "✓ WATCHMAKER'S CHECK: Pick the base assembly up and shake it gently upside down—the Knurled Twist Ring, 6 Planet Gears, Sun Gear, and Rising Crown are now 100% mechanically captive in one rigid clockwork movement!",
        ),
        (
            "Step 5 of 6 — Pin All 12 Universal Y-Linkages (Part 09) & 6 Inner Petals (Part 06) FIRST",
            "Step_5_Links_Inner.png",
            [
                "Every single one of the 12× [09] Bronze Y-Linkages is 100% identical (37.8 mm pin-to-pin — zero chance of mixing them up!). Orient each linkage with its single narrow eye DOWN, its wide wishbone Y-fork UP, and its stepped waist facing OUTWARD.",
                "INSTALL INNER TIER FIRST (keeps your outer pin corridors 100% wide open!): Pin 6× [09] Bronze Y-Linkages into the 6 upper inner clevises on [03] Gallery Frame (directly above the 6 bronze planet gears) using 6× 10.20 mm bronze pins.",
                "Twist the Knurled Ring ~60° counter-clockwise (click detent #1, raising the Crown ~3.5 mm) for extra finger room.",
                "Pin all 6× smaller [06] INNER Petals into the 6 higher, inboard Crown clevises (inboard hole -> Crown clevis with 1× pin; then swing the inner Y-linkage fork onto the long protruding outboard heel tab with 1× pin). Repeat for all 6 Inner Petals before touching the outer tier.",
            ],
            "✓ WHY INNER PETALS GO ON FIRST: Putting the 6 Inner Petals on before the 6 Outer Petals gives you completely unobstructed side access to every inner clevis ear with your fingers and the press jig!",
        ),
        (
            "Step 6 of 6 — Pin the 6 Outer Petals (Part 05), Add Your LED Tea Light & Bloom!",
            "Step_6_Outer_Complete.png",
            [
                "Pin the remaining 6× [09] Bronze Y-Linkages into the 6 lower outer clevises around the rim of [03] Gallery Frame (6× 10.20 mm pins).",
                "Now install the 6× larger [05] Outer Filigree Petals into the 6 outer Crown clevises (nestled cleanly between the inner petals): pin the inboard pivot hole to the Crown clevis first, then swing the outer bronze Y-linkage fork onto the long protruding outboard heel tab behind the leaf and insert the pin. Verify all 42 pin ends sit flush using the dimple press pad on [10] Watchmaker's Jig.",
                "Switch on a standard Ø37–38 mm LED Tea Light (or Bambu Lab KC007 LED Flame Tea Light) and drop it into the Ø39.4 mm central chalice (3 scalloped finger notches make lifting it back out effortless).",
                "Twist the Knurled Base Ring 180° COUNTER-CLOCKWISE (CCW) across its 4 gentle watch-bezel click-detents (0° Closed Bud, 60°, 120°, 180° Full Bloom) — positive vertical brick-wall stops keep the lamp locked inside travel!",
            ],
            "✓ NEED TO SWAP COLORS OR SERVICE A PART LATER? Never pry on a clevis! Simply place the Ø1.44 mm vertical drift pin on [10] Watchmaker's Jig against any bronze filament pin end and push firmly to slide the pin right back out.",
        ),
    ]

    for idx, (stitle, simg, bullets, check_note) in enumerate(assembly_steps):
        if idx in (2, 4):
            doc.add_page_break()

        ps = doc.add_paragraph()
        ps.paragraph_format.keep_with_next = True
        ps.paragraph_format.space_before = Pt(6)
        ps.paragraph_format.space_after = Pt(4)
        rs_h = ps.add_run(stitle)
        rs_h.bold = True
        rs_h.font.size = Pt(12.2)
        rs_h.font.color.rgb = RGB_FOREST

        pi = doc.add_paragraph()
        pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pi.paragraph_format.keep_with_next = True
        pi.paragraph_format.space_after = Pt(5)
        pi.add_run().add_picture(str(annotated[simg]), width=Inches(6.55))

        for b_idx, btxt in enumerate(bullets, start=1):
            pb = doc.add_paragraph()
            pb.paragraph_format.left_indent = Inches(0.22)
            pb.paragraph_format.first_line_indent = Inches(-0.22)
            pb.paragraph_format.space_before = Pt(1)
            pb.paragraph_format.space_after = Pt(2.5)
            rn = pb.add_run(f"{b_idx}.  ")
            rn.bold = True
            rn.font.color.rgb = RGB_BRONZE
            rb = pb.add_run(btxt)
            rb.font.size = Pt(9.6)

        add_callout_box(doc, "WATCHMAKER'S VERIFICATION", check_note, kind="check")

    # =========================================================================
    # SECTION 3: INTERNAL 180° CUTAWAY & TROUBLESHOOTING REFERENCE
    # =========================================================================
    doc.add_page_break()
    h3 = doc.add_paragraph()
    h3.paragraph_format.keep_with_next = True
    h3.paragraph_format.space_before = Pt(4)
    h3.paragraph_format.space_after = Pt(4)
    rh3 = h3.add_run("3. Internal X-Ray Cutaway & Fine-Tuning Reference")
    rh3.bold = True
    rh3.font.size = Pt(14.5)
    rh3.font.color.rgb = RGB_FOREST

    cutaway_img = proj_dir / "02_Paint_And_Finish_Concepts" / "MW_94_Engineering_Cutaway_4Panel.jpg"
    if cutaway_img.exists():
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_after = Pt(8)
        pc.add_run().add_picture(str(cutaway_img), width=Inches(6.65))

    tips = [
        (
            "Petals Don't Close All the Way When Twist Ring Hits Clockwise (↻) Stop",
            "In Step 2–3, the Sun Gear wasn't turned all the way down while the Knurled Ring rested at its clockwise (↻) stop. "
            "Fix in 30 seconds: Push out the 6 Gallery Frame lock pins using the Jig's drift pin, lift the Gallery Frame slightly, "
            "turn the Knurled Ring all the way clockwise (↻), press the Crown all the way down by turning the Sun Gear, and re-seat!",
        ),
        (
            "Filament Pin Feels Slightly Snug on First Entry (Silk PLA Expansion)",
            "Some heavily pigmented Silk Bronze filaments measure Ø1.78–1.80 mm instead of Ø1.75 mm. Snip the filament tip at a tiny "
            "bevel or roll the cut pin edge once against your flush cutters to remove any snip burr, then press straight in using "
            "the flat dimple pad on [10] Watchmaker's Jig.",
        ),
        (
            "Ultra-Silky 'Camera Lens' Twist Damping",
            "Dry PLA-on-PLA already runs smoothly after 5–10 break-in cycles. For a velvet horological feel, touch a tiny pinpoint "
            "of PTFE dry lube or clear silicone grease (Super Lube) onto the 2-start helical screw stem during Step 3.",
        ),
    ]
    for t_head, t_body in tips:
        add_callout_box(doc, "🛠️ " + t_head, t_body, kind="warn")

    out_docx = proj_dir / "MW_94_v3_Kinetic_Blooming_Lotus_Assembly_Guide.docx"
    work_docx = proj_dir / "04_Blender_Working" / "MW_94_v3_Kinetic_Blooming_Lotus_Assembly_Guide_Latest.docx"
    doc.save(str(work_docx))
    try:
        doc.save(str(out_docx))
    except PermissionError:
        out_docx = work_docx
    for legacy_name in ("MW_94_Kinetic_Blooming_Lotus_Assembly_Guide_v2.docx", "MW_94_Kinetic_Blooming_Lotus_Assembly_Guide.docx"):
        try:
            doc.save(str(proj_dir / legacy_name))
        except PermissionError:
            pass
    return out_docx


def main() -> None:
    drive = find_drive_root()
    proj_dir = drive / "04_MakerWorld_Models" / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp"
    steps_dir = proj_dir / "04_Blender_Working" / "Assembly_Steps"

    print("[DocxBuilder] Annotating 7 step-by-step assembly diagrams...")
    annotated, proof_path = annotate_step_images(steps_dir)
    print(f"[DocxBuilder] Proof sheet saved: {proof_path}")

    print("[DocxBuilder] Building formatted Word document (.docx)...")
    out_docx = build_docx(proj_dir, annotated)
    print(f"[DocxBuilder] Word Assembly Guide ready: {out_docx} ({out_docx.stat().st_size:,d} bytes)")


if __name__ == "__main__":
    main()
