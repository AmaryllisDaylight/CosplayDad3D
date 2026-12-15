#!/usr/bin/env python3
"""
Generate Complete Illustrated Build & BOM Guides (.docx + .pdf) and Copy-Pasteable
Pure-ASCII Arduino Code PDFs for the Entire MW_60 Lightkeeper Lantern Ecosystem:
  1. `MW_60_Flinns_Lantern_XL_19in` (19.0" / 482.6 mm, 8-Wrap / 60 LEDs / 1.00m, 12× Ø6×3mm magnets)
  2. `MW_60_Flinns_Lantern`         (13.1" / 333.0 mm, 5-Wrap / 30 LEDs / 0.50m, 10× Ø6×2mm magnets)
  3. `MW_60_Flins_Lantern_Wall_Hook` (9.7" / 246.0 mm Concealed Slide-Down Wall Sconce Bracket)

Modeled directly on `build_mw35_docs_and_zip.py` (editable Word `.docx` exported to crisp `.pdf`
via local Microsoft Word COM, plus zero-header pure-ASCII `Courier` Arduino Code `.pdf` via ReportLab).
"""

from __future__ import annotations
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root, find_workspace_root


def set_cell_shading(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=85, bottom=85, left=120, right=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_callout_box(doc: Document, title: str, body_lines: list[str], fill_hex: str = "FFF4E5", border_hex: str = "D97706") -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, fill_hex)
    set_cell_margins(cell, top=110, bottom=110, left=170, right=150)

    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f"</w:tcBorders>"
    )
    tcPr.append(borders)

    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(3)
    r_title = p0.add_run(title)
    r_title.bold = True
    r_title.font.size = Pt(10.5)
    color_map = {"D97706": "7C2D12", "DC2626": "991B1B", "16A34A": "14532D", "2563EB": "1E3A8A"}
    r_title.font.color.rgb = RGBColor.from_string(color_map.get(border_hex, "1E293B"))

    for idx, line in enumerate(body_lines):
        p = cell.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(0 if idx == len(body_lines) - 1 else 2.5)
        r = p.add_run(line)
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(3)


def add_section_heading(doc: Document, num_str: str, title: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="12" w:space="3" w:color="0284C7"/>'
        f"</w:pBdr>"
    )
    pPr.append(pBdr)
    r1 = p.add_run(f"{num_str}  ")
    r1.bold = True
    r1.font.size = Pt(13)
    r1.font.color.rgb = RGBColor(0x02, 0x84, 0xC7)
    r2 = p.add_run(title)
    r2.bold = True
    r2.font.size = Pt(13)
    r2.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)


def add_bullet(doc: Document, lead_bold: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(2.5)
    if lead_bold:
        rb = p.add_run(lead_bold)
        rb.bold = True
        rb.font.size = Pt(9.8)
    rt = p.add_run(text)
    rt.font.size = Pt(9.8)


def prepare_web_jpg(src: Path, dst: Path, max_px: int = 1280) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        rgb = ImageOps.exif_transpose(im).convert("RGB")
        rgb.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
        rgb.save(dst, "JPEG", quality=90, optimize=True)
    return dst


def style_table(tbl, col_widths_in: list[float], headers: list[str], rows: list[list[str]]) -> None:
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    hdr_cells = tbl.rows[0].cells
    for i, h_text in enumerate(headers):
        hdr_cells[i].width = Inches(col_widths_in[i])
        set_cell_shading(hdr_cells[i], "0F172A")
        set_cell_margins(hdr_cells[i], top=75, bottom=75, left=95, right=95)
        hdr_cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = hdr_cells[i].paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(9.2)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_vals in enumerate(rows):
        new_row = tbl.add_row()
        new_row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        row_cells = new_row.cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            row_cells[c_idx].width = Inches(col_widths_in[c_idx])
            set_cell_shading(row_cells[c_idx], bg)
            set_cell_margins(row_cells[c_idx], top=65, bottom=65, left=95, right=95)
            row_cells[c_idx].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = row_cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.size = Pt(8.9)
            if c_idx == 0:
                r.bold = True
            r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)


def add_3up_strip(doc: Document, items: list[tuple[Path, str]]) -> None:
    tbl = doc.add_table(rows=2, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, (im_p, cap) in enumerate(items):
        ci = tbl.cell(0, idx)
        ci.width = Inches(2.38)
        set_cell_margins(ci, top=30, bottom=15, left=30, right=30)
        pi = ci.paragraphs[0]
        pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pi.paragraph_format.space_after = Pt(0)
        pi.add_run().add_picture(str(im_p), width=Inches(2.26))

        cc = tbl.cell(1, idx)
        cc.width = Inches(2.38)
        set_cell_margins(cc, top=8, bottom=30, left=30, right=30)
        pc = cc.paragraphs[0]
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_after = Pt(2)
        rc = pc.add_run(cap)
        rc.italic = True
        rc.font.size = Pt(8.3)
        rc.font.color.rgb = RGBColor(0x47, 0x55, 0x69)


def convert_docx_to_pdf_via_word(docx_path: Path, pdf_path: Path) -> None:
    ps_script = f"""
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {{
    $doc = $word.Documents.Open('{str(docx_path.resolve())}', $false, $true)
    $doc.ExportAsFixedFormat('{str(pdf_path.resolve())}', 17)
    $doc.Close($false)
}} finally {{
    $word.Quit()
}}
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)


def render_pure_ascii_code_pdf(ino_path: Path, txt_out: Path, pdf_out: Path, doc_title: str) -> None:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas as rl_canvas

    raw_text = ino_path.read_text(encoding="utf-8")
    clean_ascii = (
        raw_text.replace("—", "--")
        .replace("–", "-")
        .replace("•", "-")
        .replace("×", "x")
        .replace("°", "-deg")
        .replace("\r\n", "\n")
    )
    clean_ascii = "".join(ch if (ch == "\n" or 32 <= ord(ch) <= 126) else "-" for ch in clean_ascii)
    txt_out.write_text(clean_ascii, encoding="utf-8")

    page_w, page_h = letter
    c = rl_canvas.Canvas(str(pdf_out), pagesize=letter)
    c.setTitle(doc_title)
    c.setAuthor("CosplayDad3D")
    c.setFont("Courier", 7.6)

    y = page_h - 30.0
    pages = 1
    for ln in clean_ascii.splitlines():
        if y < 26.0:
            c.showPage()
            pages += 1
            c.setFont("Courier", 7.6)
            y = page_h - 30.0
        c.drawString(28.0, y, ln)
        y -= 9.4
    c.save()
    print(f"[OK] Saved Pure-ASCII Copy-Paste Code PDF ({pages} pages) -> {pdf_out.name}")


def build_lantern_guide(mw_dir: Path, ws_root: Path, is_xl: bool) -> tuple[Path, Path]:
    proj_name = "MW_60_Flinns_Lantern_XL_19in" if is_xl else "MW_60_Flinns_Lantern"
    proj_dir = mw_dir / proj_name
    out_dir = proj_dir / "08_Build_Guide"
    photos_dir = proj_dir / "07_Real_Print_Photos"
    img_cache = out_dir / "_doc_images"
    out_dir.mkdir(parents=True, exist_ok=True)
    img_cache.mkdir(parents=True, exist_ok=True)

    scale_in = '19.0" XL (482.6 mm)' if is_xl else '13.1" Standard (333.0 mm)'
    wraps_str = "8-Wrap / 60 LEDs (1.00 meter)" if is_xl else "5-Wrap / 30 LEDs (0.50 meter)"
    mag_spec = "12 × Ø6×3 mm" if is_xl else "10 × Ø6×2 mm"
    mag_short = "Ø6×3 mm" if is_xl else "Ø6×2 mm"
    code_pdf_name = "Flinns_Lantern_XL_19in_Arduino_Code.pdf" if is_xl else "Flinns_Lantern_Arduino_Code.pdf"
    guide_stem = "Flinns_Lantern_XL_19in_Build_Guide" if is_xl else "Flinns_Lantern_Build_Guide"

    # Prepare crisp embedded images from our V3 Story & QA renders
    im_exploded = prepare_web_jpg(photos_dir / "20_MW_Story_1_Exploded_Architecture_4x3.jpg", img_cache / "s1_exploded.jpg", 1300)
    im_xray = prepare_web_jpg(photos_dir / "21_MW_Story_2_XRay_EmberCore_Electronics_4x3.jpg", img_cache / "s2_xray.jpg", 1100)
    im_action = prepare_web_jpg(photos_dir / "22_MW_Story_3_Articulated_Handle_And_Finial_4x3.jpg", img_cache / "s3_action.jpg", 1100)
    im_access = prepare_web_jpg(photos_dir / "23_MW_Story_4_Magnetic_Rear_Access_4x3.jpg", img_cache / "s4_access.jpg", 1100)
    p_plate_src = photos_dir / ("24_MW_Story_5_MultiPlate_Bambu_PEI_Layout_4x3.jpg" if is_xl else "24_MW_Story_5_TwoPlate_Bambu_PEI_Layout_4x3.jpg")
    im_plates = prepare_web_jpg(p_plate_src, img_cache / "s5_plates.jpg", 1400)
    im_family = prepare_web_jpg(photos_dir / "25_MW_Story_6_Prop_Family_And_Wall_Sconce_4x3.jpg", img_cache / "s6_family.jpg", 1100)

    doc = Document()
    for s in doc.sections:
        s.top_margin = Inches(0.46)
        s.bottom_margin = Inches(0.46)
        s.left_margin = Inches(0.55)
        s.right_margin = Inches(0.55)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(9.8)
    normal_style.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    # Top Title Banner
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bcell = banner.cell(0, 0)
    set_cell_shading(bcell, "0F172A")
    set_cell_margins(bcell, top=140, bottom=140, left=190, right=190)
    bp1 = bcell.paragraphs[0]
    bp1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    bp1.paragraph_format.space_after = Pt(2)
    rt1 = bp1.add_run(f"Soulfire Lightkeeper Lantern ({scale_in}) — Complete Build, BOM & ESP32 Guide")
    rt1.bold = True
    rt1.font.size = Pt(15.0)
    rt1.font.color.rgb = RGBColor(0x38, 0xBD, 0xF8)

    bp2 = bcell.add_paragraph()
    bp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    bp2.paragraph_format.space_after = Pt(0)
    rt2 = bp2.add_run(
        f"By @CosplayDad3D  •  Bambu 256mm Setup  •  Non-Affiliate BOM  •  {wraps_str} 5V WS2812B Wiring  •  21-Mode Fire2012 Code"
    )
    rt2.font.size = Pt(9.2)
    rt2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    p_intro = doc.add_paragraph()
    p_intro.paragraph_format.space_before = Pt(5)
    p_intro.paragraph_format.space_after = Pt(5)
    p_intro.add_run(
        f"Thank you for downloading the {scale_in} Lightkeeper Lantern! Every component is engineered so you can paint "
        f"all opaque metal cage parts FIRST with zero masking tape, then drop in the crystal-clear 1.64mm optical pear "
        f"diffusers, {wraps_str} helical ESP32 soulfire core, and magnetic rear access door—powering it either cordlessly "
        f"on a 1S 3.7V LiPo at conventions or 24/7 via a USB-C cord on your desk or wall sconce."
    )

    add_3up_strip(
        doc,
        [
            (im_exploded, "1. Paint Metal First • Drop Glass & Core In Last"),
            (im_action, "2. 180° Rotating Handle & Swinging Finial"),
            (im_family, "3. 13.1\" Prop, 19.0\" XL & Concealed Wall Sconce"),
        ],
    )

    # =========================================================================
    # SECTION 1: BAMBU 256×256mm MULTI-PLATE PRINT SETUP
    # =========================================================================
    add_section_heading(doc, "01", f"3D Printing Setup — Fits All 256×256×256mm Bambu Printers ({'3 Plates' if is_xl else '2 Plates'})")

    p_pl = doc.add_paragraph()
    p_pl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_pl.paragraph_format.space_before = Pt(2)
    p_pl.paragraph_format.space_after = Pt(4)
    p_pl.add_run().add_picture(str(im_plates), width=Inches(6.9))

    if is_xl:
        plate_rows = [
            [
                "Plate 01\n(Opaque Metal Frame)",
                "• LED_1_Main_Body_Frame (245.5mm tall!)\n• LED_2_Rear_Magnetic_Cage_Door\n• LED_8_Rotating_Bail_Handle\n• LED_9_Bail_Hinge_Pins_x2 (full 360° head!)",
                "Matte Grey / Charcoal PLA or PETG (ideal for metallic painting)",
                "• 0.16–0.20mm layers, 3–4 walls (4–5 walls on Pins!), 15% Gyroid infill\n• Organic Tree Supports ON (Build Plate Only, 0.20mm Top Z-distance) for Frame, Door, Handle & hidden underside of Pin heads.",
            ],
            [
                "Plate 02\n(Zero-Support Hardware & Core)",
                "• LED_7_Top_Chimney_Crown (keyed plug)\n• LED_6_Spiral_8Wrap_60LED_Core\n• LED_3A_Bottom_Shackle_Mount\n• LED_3B_Swinging_Finial (vertical!)",
                "Matte Grey / Black PLA or PETG",
                "• LED_6 Spiral, LED_3A Shackle & LED_3B Vertical Finial print with ZERO SUPPORTS!\n• Minimal build-plate tree support under LED_7 Chimney brim only.",
            ],
            [
                "Plate 03\n(Clear Optical Diffusers)",
                "• LED_4_TightFit_Front_Diffuser (1.64mm)\n• LED_5_TightFit_Rear_Diffuser (1.64mm)",
                "Natural Clear / Ice-Blue Translucent PLA or Translucent PETG",
                "• SUPPORTS OFF (0 supports upright!)\n• CRITICAL: Set Wall Loops = 4 and Sparse Infill = 0%! Eliminates internal diamond infill shadow lines!",
            ],
        ]
    else:
        plate_rows = [
            [
                "Plate 01\n(Opaque Metal & Core)",
                "• LED_1_Main_Frame (201.7mm 1-piece!)\n• LED_2_Rear_Magnetic_Cage_Door\n• LED_3A_Shackle & LED_3B_Vertical_Finial\n• LED_6_Spiral_Core, LED_7_Handle & LED_8_Pins",
                "Matte Grey / Charcoal PLA or PETG (ideal for metallic painting)",
                "• 0.16–0.20mm layers, 3–4 walls (4–5 walls on Pins!), 15% Gyroid infill\n• Organic Tree Supports ON (Build Plate Only) for Frame, Door, Handle & hidden underside of Pin heads. Spiral Core, Shackle & Vertical Finial need 0 supports!",
            ],
            [
                "Plate 02\n(Clear Optical Diffusers)",
                "• LED_4_TightFit_Front_Diffuser (1.64mm)\n• LED_5_TightFit_Rear_Diffuser (1.64mm)",
                "Natural Clear / Ice-Blue Translucent PLA or Translucent PETG",
                "• SUPPORTS OFF (0 supports upright!)\n• CRITICAL: Set Wall Loops = 4 and Sparse Infill = 0%! Eliminates internal diamond infill shadow lines!",
            ],
        ]

    pt_tbl = doc.add_table(rows=1, cols=4)
    style_table(pt_tbl, [1.35, 2.05, 1.65, 2.15], ["Build Plate", "Parts on Plate", "Recommended Filament", "Supports & Critical Slicer Rules"], plate_rows)

    sp_a = doc.add_paragraph()
    sp_a.paragraph_format.space_after = Pt(3)

    add_callout_box(
        doc,
        "PRO SLICER TIP — WHY 4 WALL LOOPS & 0% INFILL ON THE CLEAR DIFFUSERS?",
        [
            "• Both LED_4 and LED_5 diffusers are engineered to an exact 1.64 mm optical wall thickness (= 4 concentric 0.41 mm nozzle walls).",
            "• Setting 'Wall Loops: 4' and 'Sparse Infill: 0%' forces Bambu Studio to print 100% pure concentric glass-like rings with ZERO criss-cross infill lattice shadows inside the glowing pear!",
            "• DO NOT RESCALE if building the LED Core: the 10.8mm helical LED channel, magnet pockets, and ESP32 bay are 1:1 millimeter-matched to real hardware.",
        ],
        fill_hex="FFFBEB",
        border_hex="D97706",
    )

    # =========================================================================
    # SECTION 2: COMPLETE NON-AFFILIATE BILL OF MATERIALS (BOM)
    # =========================================================================
    add_section_heading(doc, "02", "Complete Bill of Materials (BOM) & Exact Part Numbers")

    add_callout_box(
        doc,
        "100% Non-Affiliate Transparency Note",
        [
            "I earn $0 from any store or part listed below—zero affiliate links or kickbacks. These are simply the exact components I use on my own bench across the @CosplayDad3D EmberCore Armory (same controller & strip as the EmberCore Holy Hand Grenade!).",
        ],
        fill_hex="EFF6FF",
        border_hex="2563EB",
    )

    led_cut_note = (
        "Cut EXACTLY 60 LEDs (1.00 meter / 39.4 in) for the 8-turn XL spool! One 5m roll builds 5 XL lanterns. MUST BE DC 5V (NEVER 12V)!"
        if is_xl
        else "Cut EXACTLY 30 LEDs (0.50 meter / 19.7 in) for the 5-turn spool! One 5m roll builds 10 lanterns. MUST BE DC 5V (NEVER 12V)!"
    )
    mag_note = (
        "8 magnets for Rear Door (4 in Frame + 4 in Door) + 2 in Bottom Shackle Dovetail + 2 in Top Keyed Chimney Plug."
        if is_xl
        else "8 magnets for Rear Door (4 in Frame + 4 in Door) + 2 in Bottom Shackle Dovetail."
    )

    bom_tbl = doc.add_table(rows=1, cols=4)
    style_table(
        bom_tbl,
        [1.50, 1.05, 2.35, 2.30],
        ["Component", "Source", "Exact Part # / Search Term", "Quantity & Critical Builder Notes"],
        [
            [
                "ESP32 LED Controller",
                "DigiKey /\nAdafruit",
                "DigiKey #: 1528-6160-ND\nAdafruit Sparkle Motion Mini ESP32 (#6160)",
                "Qty: 1 (~$18.95). Built-in USB-C port, 5V shifted NeoPixel output on Pad '33', and onboard '0' mode button.",
            ],
            [
                "Addressable RGB LED Strip (DC 5V ONLY!)",
                "Amazon",
                "WS2812B ECO RGB Pixel LED Strip, 60 LEDs/m, DC 5V, 10mm bare white/black PCB (IP30 non-waterproof)",
                led_cut_note,
            ],
            [
                f"Neodymium Disc Magnets ({mag_short})",
                "Amazon /\nBambu Store",
                f"Search: '{mag_short} round neodymium disc magnets'",
                f"Qty: {mag_spec}. {mag_note} Use medium CA superglue; verify polarity before gluing!",
            ],
            [
                "Power Option A (Cordless Cosplay) OR Option B (24/7 USB-C)",
                "Amazon /\nDigiKey",
                "Option A: 3.7V 1S LiPo (500mAh–2000mAh XL / 150–500mAh Reg) + 2-pin JST pigtail\nOption B: Braided USB-C Cable + 5V USB wall/power bank",
                "For 24/7 desk/wall sconce mode, just plug a USB-C cord straight into the ESP32 and route out the rear notch—no battery needed!",
            ],
            [
                "Paint & Weathering (Optional)",
                "Hobby / Hardware Store",
                "Filler Primer + Dark Gunmetal / Pewter Metallic Spray + Silver Rub 'n Buff + Black/Umber Acrylic Wash",
                "Paint all opaque cage parts BEFORE installing the clear diffusers—zero masking tape needed!",
            ],
        ],
    )

    sp_b = doc.add_paragraph()
    sp_b.paragraph_format.space_after = Pt(3)

    # =========================================================================
    # SECTION 3: 3-WIRE SOLDERING, WIDE USB-C PASS-THROUGH & PAINTING ASSEMBLY
    # =========================================================================
    add_section_heading(doc, "03", "Step-by-Step Wiring, Helical LED Wrap & Mechanical Assembly")

    add_3up_strip(
        doc,
        [
            (im_xray, "1. Internal X-Ray: Helical Core + 1.64mm Diffusers"),
            (im_access, "2. 1-Second Magnetic Rear Access & Mode Button '0'"),
            (im_exploded, "3. Modular Assembly Order (Zero Visible Screws!)"),
        ],
    )

    pin_tbl = doc.add_table(rows=1, cols=3)
    style_table(
        pin_tbl,
        [1.75, 2.65, 2.80],
        ["Sparkle Motion Mini Pad", "Solder Connection", "Function"],
        [
            ["5V  (Bottom-Right Pad)", "LED Strip '+5V' (Red)  [+ Optional 1S JST Red (+)]", "5V power bus for LED strip (or 1S LiPo input when cordless)"],
            ["33  (Right-Edge Pad)", "LED Strip 'Din' (Center Data Pad — check arrow!)", "Built-in 5V level-shifted NeoPixel data signal (GPIO 33)"],
            ["GND (Top-Right Pad)", "LED Strip 'GND' (White/Black)  [+ Optional JST Black (-)]", "Common ground shared by ESP32, LED strip, and battery"],
        ],
    )

    sp_c = doc.add_paragraph()
    sp_c.paragraph_format.space_after = Pt(3)

    add_callout_box(
        doc,
        "CRITICAL SAFETY RULE — NEVER CONNECT USB-C AND A 1S LIPO AT THE SAME TIME!",
        [
            "• Verify your LED strip says 'DC 5V' on the copper cut pads (NEVER use 12V strips!), and solder to the INPUT (Din) end where the tiny printed arrows point AWAY from your solder joints!",
            "• NEVER leave a 3.7V 1S LiPo plugged into the 5V/GND pads while plugging a USB-C cable into the ESP32! USB-C puts 5.0V directly onto the 5V rail. Always unplug the 1S LiPo before connecting USB-C for programming or 24/7 desk/wall power.",
        ],
        fill_hex="FEF2F2",
        border_hex="DC2626",
    )

    add_bullet(
        doc,
        "Step 1 — Paint & Weather Opaque Metal Parts First: ",
        "Sand/prime and paint LED_1 Main Frame, LED_2 Rear Door, LED_3A/3B Shackle & Finial, Rotating Bail Handle, and Hinge Pins (+ LED_7 Chimney Crown on XL) before touching the clear diffusers. Dry-brush silver on the gothic bevels for forged Nod-Krai iron!",
    )
    add_bullet(
        doc,
        f"Step 2 — Glue {mag_spec} Magnets (Check Polarity Twice!): ",
        "Glue 4 magnets into LED_1's rear doorway and 4 matching magnets into LED_2 Rear Door (stack each Door magnet onto its already-glued Frame mate, mark the back with Sharpie, and press into the Door so polarity never fights!). Add the click-home magnet pair in LED_3A's bottom dovetail"
        + (" and the center pull-down magnet pair in XL LED_7's keyed chimney plug." if is_xl else "."),
    )
    add_bullet(
        doc,
        f"Step 3 — Wrap {wraps_str} & Slide ESP32 + USB-C Through the Wide Rear Channel: ",
        "Feed your soldered 3-wire pigtail out the lower side arch of LED_6 Spiral Core, peel the 3M backing, and wrap the strip up the 45°-ribbed helical channel (add a tiny dab of CA/hot glue at both ends). Because LED_6 features a wide full-height open rear pass-through channel, you can plug your braided USB-C cable straight into the Sparkle Motion Mini and push BOTH the board and USB-C connector cleanly into the hollow core with zero cutting!",
    )
    add_bullet(
        doc,
        "Step 4 — Seat TightFit Diffusers & Magnetic Rear Door: ",
        "Slide LED_4 Front Diffuser forward into the main frame (its subtle inner cradles self-index rotationally onto the 4 cage ribs!), drop LED_6 Spiral Core into the bottom socket & upper U-cradle, set LED_5 Rear Diffuser over the shiplap seam (routing any USB-C cord through the bottom pointed-arch notch), and click LED_2 Magnetic Door shut!",
    )
    if is_xl:
        add_bullet(
            doc,
            "Step 5 — Drop In 360° Keyed Chimney Cap (LED_7) & Press In Double-Shear Hinge Pins: ",
            "Drop LED_7 Top Chimney Crown straight down from above into LED_1's unbroken 360° collar socket (the oval-octagon plug self-aligns to 0° and clicks onto the center magnet—or add 1 drop of CA glue for permanent display). Position LED_8 Rotating Bail Handle over the clevis slots and press both LED_9 Octagonal Gothic Rivet Pins through the outer lugs into the blind inner collar sockets!",
        )
    else:
        add_bullet(
            doc,
            "Step 5 — Install 180° Rotating Bail Handle with Double-Shear Rivet Pins: ",
            "Position LED_7 Rotating Bail Handle over the shoulder clevis slots on LED_1 and press both LED_8 Octagonal Gothic Rivet Pins through the outer shoulder lugs, through the handle knuckles, and firmly into the blind inner collar sockets—zero visible screws!",
        )
    add_bullet(
        doc,
        "Step 6 — Slide Bottom Shackle Home & Thumb-Snap Vertical Finial: ",
        "Slide LED_3A Bottom Shackle Mount forward (-Y to +Y) into the bottom pedestal dovetail until flush, then flex the wishbone tips of LED_3B Swinging Finial ~1–1.5 mm apart by thumb to snap onto the 45° conical trunnions so it swings freely front-to-back!",
    )

    # =========================================================================
    # SECTION 4: 5-MINUTE COPY & PASTE ESP32 PROGRAMMING
    # =========================================================================
    add_section_heading(doc, "04", f"Programming the ESP32 in 5 Minutes (Copy & Paste '{code_pdf_name}')")

    add_bullet(doc, "1. Install Arduino IDE 2.x: ", "Download free from https://www.arduino.cc/en/software.")
    add_bullet(
        doc,
        "2. Install ESP32 Boards & FastLED Library: ",
        "In Tools -> Board -> Boards Manager, install 'esp32 by Espressif Systems'. In Library Manager (left books icon), install 'FastLED by Daniel Garcia'.",
    )
    add_bullet(
        doc,
        f"3. Copy & Paste '{code_pdf_name}': ",
        f"Open '{code_pdf_name}' from the MakerWorld Documentation files, press Ctrl+A (Cmd+A) then Ctrl+C, paste into a blank Arduino IDE sketch (Ctrl+A -> Delete -> Ctrl+V), select Board 'Adafruit Sparkle Motion Mini' (or 'Adafruit Feather ESP32 V2') + COM port (with any 1S LiPo UNPLUGGED!), and click Upload (->)!",
    )

    add_callout_box(
        doc,
        "21 Built-In Lighting Effects + Auto-Save Memory (Default Mode 0 = Blue Electro-Soulfire!)",
        [
            "• Boots out-of-the-box into Flinn's signature roaring Blue/Violet/Ice-White Electro-Soulfire (3D helical Fire2012 simulation)!",
            "• Pop off the Magnetic Rear Door anytime and tap button '0' on the ESP32 to cycle 21 modes ( Frostfire, Arcane Violet, EmberCore Magma Orange, Fel Emerald, Bloodforge Crimson, Golden Tavern Flame, Thunderstorm, Aurora Plasma & Slow Breath — auto-saved in flash!). Hold '0' for 1 second for Stealth Blackout OFF.",
            "• Questions or want to show off your finished lantern? Tag or message me anytime on Instagram @CosplayDad3D!",
        ],
        fill_hex="F0FDF4",
        border_hex="16A34A",
    )

    docx_out = out_dir / f"{guide_stem}.docx"
    pdf_out = out_dir / f"{guide_stem}.pdf"
    doc.save(str(docx_out))
    convert_docx_to_pdf_via_word(docx_out, pdf_out)
    print(f"[OK] Saved {guide_stem}.docx & .pdf ({pdf_out.stat().st_size / 1024:.1f} KB)")

    # Refresh pure-ASCII copy-pasteable Arduino Code PDF too!
    ino_src = (
        ws_root / "arduino" / "Flinns_Lantern_XL_19in_ESP32" / "Flinns_Lantern_XL_19in_ESP32.ino"
        if is_xl
        else ws_root / "arduino" / "Flinns_Lantern_ESP32" / "Flinns_Lantern_ESP32.ino"
    )
    txt_dst = out_dir / ("Flinns_Lantern_XL_19in_ESP32_Code.txt" if is_xl else "Flinns_Lantern_ESP32_Code.txt")
    code_pdf_dst = out_dir / code_pdf_name
    render_pure_ascii_code_pdf(
        ino_src,
        txt_dst,
        code_pdf_dst,
        f"Soulfire Lightkeeper Lantern {'XL 19in' if is_xl else '13.1in'} - ESP32 Code",
    )
    return pdf_out, code_pdf_dst


def build_wall_hook_guide(mw_dir: Path) -> Path:
    hook_dir = mw_dir / "MW_60_Flins_Lantern_Wall_Hook"
    out_dir = hook_dir / "08_Build_Guide"
    photos_dir = hook_dir / "07_Real_Print_Photos"
    img_cache = out_dir / "_doc_images"
    out_dir.mkdir(parents=True, exist_ok=True)
    img_cache.mkdir(parents=True, exist_ok=True)

    im_cleat = prepare_web_jpg(photos_dir / "20_MW_Story_1_Concealed_Cleat_Exploded_And_Cutaway_4x3.jpg", img_cache / "cleat.jpg", 1350)
    im_fam = prepare_web_jpg(photos_dir / "21_MW_Story_2_Prop_Family_And_Wall_Sconce_4x3.jpg", img_cache / "fam.jpg", 1350)

    doc = Document()
    for s in doc.sections:
        s.top_margin = Inches(0.48)
        s.bottom_margin = Inches(0.48)
        s.left_margin = Inches(0.58)
        s.right_margin = Inches(0.58)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10)

    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bcell = banner.cell(0, 0)
    set_cell_shading(bcell, "0F172A")
    set_cell_margins(bcell, top=135, bottom=135, left=180, right=180)
    bp1 = bcell.paragraphs[0]
    bp1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt1 = bp1.add_run('Gothic Lantern Wall Sconce Hook (9.7" / 246mm) — Print & Concealed-Cleat Mounting Guide')
    rt1.bold = True
    rt1.font.size = Pt(14.0)
    rt1.font.color.rgb = RGBColor(0xEA, 0xB3, 0x08)

    add_section_heading(doc, "01", "Zero-Support Flat Bed Printing & Hardware BOM")
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.add_run().add_picture(str(im_cleat), width=Inches(6.6))

    tbl = doc.add_table(rows=1, cols=3)
    style_table(
        tbl,
        [1.85, 2.35, 3.00],
        ["Part / Hardware", "Specification", "Print & Mounting Notes"],
        [
            [
                "1_SlideMount_Sconce_mm.stl\n+ 2_Wall_Cleat_Bracket_mm.stl",
                "9.7 in (246 mm) tall • Laser-flat backplane at Z = 0",
                "• SUPPORTS OFF (0 supports flat on Textured PEI!)\n• Use 4–5 Wall Loops & 25% Gyroid infill for heavy lantern carry strength.",
            ],
            [
                "2 × #8 Countersunk Wall Screws",
                "#8 × 1.5 in Wood Screws (into stud) OR #8 Heavy-Duty Drywall Anchors (50+ lb rated)",
                "Screw the compact Wall Cleat Bracket horizontally/vertically level to your wall first—zero screws are ever visible once the sconce slides down!",
            ],
        ],
    )

    add_section_heading(doc, "02", "30-Second Drop-Over & Slide-Down Installation")
    add_bullet(doc, "Step 1 — Mount Cleat Bracket: ", "Hold the tapered Wall Cleat against your wall (wide dovetail face pointing OUT from wall, narrow taper at bottom), level the two countersunk holes, and drive two #8 screws into a wall stud or drywall anchors.")
    add_bullet(doc, "Step 2 — Drop Over & Slide Down: ", "Place the blind rear entry pocket of the Gothic Wall Sconce over the cleat and slide straight down ~12 mm until the 45° dovetail wedges dead-flush against the wall!")
    add_bullet(doc, "Step 3 — Hang Your Illuminated Lantern: ", "Hang either the 13.1\" Standard or 19.0\" XL Lightkeeper Lantern on the hook cradle (route a discreet USB-C cable down the wall for a permanent 24/7 glowing room sconce!).")

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_before = Pt(6)
    p2.add_run().add_picture(str(im_fam), width=Inches(5.8))

    docx_out = out_dir / "Flins_Lantern_Wall_Hook_Install_Guide.docx"
    pdf_out = out_dir / "Flins_Lantern_Wall_Hook_Install_Guide.pdf"
    doc.save(str(docx_out))
    convert_docx_to_pdf_via_word(docx_out, pdf_out)
    print(f"[OK] Saved {pdf_out.name} ({pdf_out.stat().st_size / 1024:.1f} KB)")
    return pdf_out


def main() -> None:
    drive_root = find_drive_root()
    ws_root = find_workspace_root()
    mw_dir = drive_root / "04_MakerWorld_Models"

    build_lantern_guide(mw_dir, ws_root, is_xl=True)
    build_lantern_guide(mw_dir, ws_root, is_xl=False)
    build_wall_hook_guide(mw_dir)


if __name__ == "__main__":
    main()
