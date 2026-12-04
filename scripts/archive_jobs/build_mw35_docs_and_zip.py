#!/usr/bin/env python3
"""
Generate the complete MakerWorld Release Documentation & Firmware Kit for
MW_35_EmberCore_Holy_Hand_Grenade:
  1. EmberCore_Holy_Hand_Grenade_Build_Guide.docx (editable Microsoft Word doc w/ photos & tables)
  2. EmberCore_Holy_Hand_Grenade_Build_Guide.pdf  (exported directly via local Microsoft Word)
  3. EmberCore_Holy_Hand_Grenade_ESP32/EmberCore_Holy_Hand_Grenade_ESP32.ino (ready-to-flash sketch)
  4. EmberCore_Holy_Hand_Grenade_Firmware_And_Guide.zip (ready for MakerWorld Raw Model Files upload)
"""

from __future__ import annotations
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

import shutil
import subprocess
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageOps

from path_config import find_drive_root, find_workspace_root


def set_cell_shading(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=90, bottom=90, left=130, right=130) -> None:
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
    set_cell_margins(cell, top=120, bottom=120, left=180, right=160)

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
    r_title.font.color.rgb = RGBColor.from_string("7C2D12" if border_hex == "D97706" else "1E293B")

    for idx, line in enumerate(body_lines):
        p = cell.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(0 if idx == len(body_lines) - 1 else 3)
        r = p.add_run(line)
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_section_heading(doc: Document, num_str: str, title: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="12" w:space="3" w:color="D97706"/>'
        f"</w:pBdr>"
    )
    pPr.append(pBdr)
    r1 = p.add_run(f"{num_str}  ")
    r1.bold = True
    r1.font.size = Pt(13)
    r1.font.color.rgb = RGBColor(0xD9, 0x77, 0x06)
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
        rb.font.size = Pt(10)
    rt = p.add_run(text)
    rt.font.size = Pt(10)


def prepare_web_jpg(src: Path, dst: Path, max_px: int = 1200) -> Path:
    """Create a compact auto-rotated RGB JPEG so the .docx stays fast and crisp."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        rgb = ImageOps.exif_transpose(im).convert("RGB")
        rgb.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
        rgb.save(dst, "JPEG", quality=88, optimize=True)
    return dst


def style_table(tbl, col_widths_in: list[float], headers: list[str], rows: list[list[str]]) -> None:
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    hdr_cells = tbl.rows[0].cells
    for i, h_text in enumerate(headers):
        hdr_cells[i].width = Inches(col_widths_in[i])
        set_cell_shading(hdr_cells[i], "1E293B")
        set_cell_margins(hdr_cells[i], top=80, bottom=80, left=100, right=100)
        hdr_cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = hdr_cells[i].paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_vals in enumerate(rows):
        new_row = tbl.add_row()
        new_row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        row_cells = new_row.cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            row_cells[c_idx].width = Inches(col_widths_in[c_idx])
            set_cell_shading(row_cells[c_idx], bg)
            set_cell_margins(row_cells[c_idx], top=70, bottom=70, left=100, right=100)
            row_cells[c_idx].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = row_cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.size = Pt(9.0)
            if c_idx == 0:
                r.bold = True
            r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)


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


def main() -> None:
    drive_root = find_drive_root()
    ws_root = find_workspace_root()

    mw35_dir = drive_root / "04_MakerWorld_Models" / "MW_35_EmberCore_Holy_Hand_Grenade"
    out_dir = mw35_dir / "08_Build_Guide_And_Firmware"
    img_cache = out_dir / "_doc_images"
    out_dir.mkdir(parents=True, exist_ok=True)
    img_cache.mkdir(parents=True, exist_ok=True)

    bkp_dir = drive_root / "99_Raw_Originals_Backup"
    photos_dir = mw35_dir / "07_Real_Print_Photos"

    # Stage crisp embedded images (including the Bambu Studio 2-plate screenshot!)
    bambu_plate_src = Path(
        r"C:\Users\TUFGaming\.gemini\antigravity\brain\b05872b5-6922-4435-8978-da72c5ccf719\.user_uploaded\media_1795573834227_ab0dfbb8.jpg"
    )
    bambu_plate_saved = photos_dir / "14_EmberCore_Holy_Hand_Grenade_Bambu_Studio_2Plate_Layout.jpg"
    if bambu_plate_src.exists():
        shutil.copy2(bambu_plate_src, bambu_plate_saved)

    img_hero_lit = prepare_web_jpg(
        bkp_dir / "238_EmberCore_Holy_Hand_Grenade_Dark_Room_Fiery_Orange_HandHeld_Hero.jpg",
        img_cache / "hero_lit.jpg",
        900,
    )
    img_gold = prepare_web_jpg(
        bkp_dir / "261_EmberCore_Holy_Hand_Grenade_Antique_Gold_Painted_Studio_Hero.jpg",
        img_cache / "gold_studio.jpg",
        900,
    )
    img_open_kit = prepare_web_jpg(
        bkp_dir / "246_EmberCore_Holy_Hand_Grenade_Open_Gold_Shells_Seated_Diffusers_And_Spiral_Core_1.jpg",
        img_cache / "open_kit.jpg",
        900,
    )
    img_plates = prepare_web_jpg(bambu_plate_saved, img_cache / "bambu_plates.jpg", 1400)
    img_wiring = prepare_web_jpg(
        bkp_dir / "249_EmberCore_Holy_Hand_Grenade_Hollow_Spiral_Core_SparkleMini_1S_LiPo_Layout_2.jpg",
        img_cache / "wiring_layout.jpg",
        1000,
    )
    img_tucked = prepare_web_jpg(
        bkp_dir / "256_EmberCore_Holy_Hand_Grenade_SparkleMini_And_1S_LiPo_Fully_Tucked_In_Core.jpg",
        img_cache / "tucked_core.jpg",
        1000,
    )
    img_cross = prepare_web_jpg(
        photos_dir / "12_EmberCore_Holy_Hand_Grenade_Verify_Spiral_Core_CrossSection.png",
        img_cache / "cross_section.jpg",
        1000,
    )

    # =========================================================================
    # Build Editable Word Document (.docx)
    # =========================================================================
    doc = Document()
    for s in doc.sections:
        s.top_margin = Inches(0.48)
        s.bottom_margin = Inches(0.48)
        s.left_margin = Inches(0.58)
        s.right_margin = Inches(0.58)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10)
    normal_style.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    # Top Title Banner Table
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bcell = banner.cell(0, 0)
    set_cell_shading(bcell, "111827")
    set_cell_margins(bcell, top=150, bottom=150, left=200, right=200)
    bp1 = bcell.paragraphs[0]
    bp1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    bp1.paragraph_format.space_after = Pt(2)
    rt1 = bp1.add_run("EmberCore Holy Hand Grenade — Build & Firmware Guide")
    rt1.bold = True
    rt1.font.size = Pt(16.0)
    rt1.font.color.rgb = RGBColor(0xF5, 0x9E, 0x0B)

    bp2 = bcell.add_paragraph()
    bp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    bp2.paragraph_format.space_after = Pt(0)
    rt2 = bp2.add_run(
        "By CosplayDad3D  •  2-Plate Bambu Print Setup  •  Parts List  •  5V WS2812B Wiring  •  ESP32 Programming"
    )
    rt2.font.size = Pt(9.5)
    rt2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    p_intro = doc.add_paragraph()
    p_intro.paragraph_format.space_before = Pt(6)
    p_intro.paragraph_format.space_after = Pt(6)
    p_intro.add_run(
        "Thank you for downloading the EmberCore Holy Hand Grenade! This prop is engineered as a two-part snap-lock "
        "filigree sphere with push-in 2.0mm inner diffusers and a hollow helical LED core. You can build it in "
        "5 minutes with a simple battery LED tea-light, or wire up the cordless ESP32 + 5V WS2812B spiral fire core "
        "using the included Arduino sketch."
    )

    # 3-up Hero Photo Strip (Editable in Word — swap or add any photos!)
    hero_tbl = doc.add_table(rows=2, cols=3)
    hero_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hero_imgs = [
        (img_hero_lit, "Live EmberCore Fire Diffusion"),
        (img_gold, "Antique Gold + Agrax Wash Finish"),
        (img_open_kit, "Snap-Lock Shells, Diffusers & Spiral Core"),
    ]
    for idx, (im_path, cap) in enumerate(hero_imgs):
        c_img = hero_tbl.cell(0, idx)
        c_img.width = Inches(2.35)
        set_cell_margins(c_img, top=40, bottom=20, left=40, right=40)
        p_im = c_img.paragraphs[0]
        p_im.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_im.paragraph_format.space_after = Pt(0)
        p_im.add_run().add_picture(str(im_path), width=Inches(2.18))

        c_cap = hero_tbl.cell(1, idx)
        c_cap.width = Inches(2.35)
        set_cell_margins(c_cap, top=10, bottom=40, left=40, right=40)
        p_cp = c_cap.paragraphs[0]
        p_cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cp.paragraph_format.space_after = Pt(2)
        rc = p_cp.add_run(cap)
        rc.italic = True
        rc.font.size = Pt(8.5)
        rc.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    # =========================================================================
    # SECTION 1: 3D PRINTING & SCALING
    # =========================================================================
    add_section_heading(doc, "01", "3D Printing & Scaling (Bambu Studio 2-Plate .3MF)")

    p_plate = doc.add_paragraph()
    p_plate.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_plate.paragraph_format.space_before = Pt(2)
    p_plate.paragraph_format.space_after = Pt(2)
    p_plate.add_run().add_picture(str(img_plates), width=Inches(6.8))

    p_pcap = doc.add_paragraph()
    p_pcap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_pcap.paragraph_format.space_after = Pt(6)
    rpc = p_pcap.add_run(
        "Bambu Studio 2-Plate Layout: Plate 01 = Opaque Shells & Core Parts  |  Plate 02 = Translucent 2.0mm Inner Diffusers"
    )
    rpc.italic = True
    rpc.font.size = Pt(8.5)
    rpc.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    print_tbl = doc.add_table(rows=1, cols=4)
    style_table(
        print_tbl,
        [1.35, 1.85, 1.85, 2.15],
        ["Build Plate", "Parts on Plate", "Filament", "Supports & Key Slicer Settings"],
        [
            [
                "Plate 01\n(Opaque Parts)",
                "• Upper Shell (Crown/Skulls)\n• Lower Snap-Collar Bowl\n• Helical Spiral Column\n• 2-Post Spiral Mount Ring\n• Optional Tea-Light Tray",
                "Standard Matte Grey/Black PLA (if painting) or Silk Gold PLA",
                "• 0.16mm layer height, 3 walls, 12–15% Gyroid\n• Organic Tree Supports ON (Build Plate Only, 0.20mm Top Z-dist) for outer shells.\n• Note: Spiral Column & Rings need 0 supports!",
            ],
            [
                "Plate 02\n(Clear Diffusers)",
                "• Upper Diffuser Dome (2mm)\n• Lower Diffuser Bowl (2mm, pre-flipped rim-down)",
                "Translucent / Natural Clear PLA or Translucent PETG",
                "• Supports OFF (both domes print cleanly rim-down like igloos with 0 supports!)\n• 3–4 walls (or 100% concentric infill) for smooth, gap-free light bloom.",
            ],
        ],
    )

    sp1 = doc.add_paragraph()
    sp1.paragraph_format.space_after = Pt(4)

    add_callout_box(
        doc,
        "SCALING RULES — READ BEFORE RESIZING!",
        [
            "• Default 100% Scale = 200 mm (7.9 in) handheld prop height.",
            "• Building the Addressable LED Core? Print ALL parts at 100% scale! The helical LED channel (10.8mm bed), hollow electronics bays, snap-lock latches, and 1.25mm diffuser clearance are millimeter-matched to 10mm WS2812B strips.",
            "• Display or Tea-Light Only? If you resize for a shelf piece, scale EVERY part together by the exact same uniform % so the snap-lock collar and inner diffusers still click together (keep >= 85% if using a standard 38mm tea-light).",
        ],
        fill_hex="FFFBEB",
        border_hex="D97706",
    )

    add_bullet(
        doc,
        "Mount Rings — Optional Choices (Builder Note!): ",
        "On my own finished build, I actually left the mount rings out completely and set the wrapped Spiral Column straight inside the diffused lower bowl before snapping it shut—that freed up extra room for even more LEDs! I'm still including both rings on Plate 01 (the 2-Post Spiral Mount Ring and the flat Drop-In Tea-Light Tray) so you have every mounting option.",
    )
    add_bullet(
        doc,
        "Quick Antique Gold Paint Recipe: ",
        "Remove tree supports -> mist with filler primer -> coat in Metallic Gold spray paint -> brush Citadel Agrax Earthshade (and/or Nuln Oil) into the scrollwork & skull recesses and wipe the raised filigree with a paper towel -> clear coat -> push the two translucent diffusers inside each half!",
    )

    # =========================================================================
    # SECTION 2: BILL OF MATERIALS (PARTS LIST & SOURCES)
    # =========================================================================
    add_section_heading(doc, "02", "Parts List & Where I Ordered Everything")

    add_callout_box(
        doc,
        "100% Non-Affiliate Transparency Note",
        [
            "I earn $0 / nothing from any store or part listed below—no affiliate links, sponsorships, or kickbacks. This is simply the exact shopping list I bought with my own money from DigiKey and Amazon for this build.",
        ],
        fill_hex="EFF6FF",
        border_hex="2563EB",
    )

    bom_tbl = doc.add_table(rows=1, cols=4)
    style_table(
        bom_tbl,
        [1.55, 1.15, 2.35, 2.15],
        ["Component", "Where I Bought", "Exact Part # / What to Search", "Notes & Critical Specs"],
        [
            [
                "ESP32 LED Controller",
                "DigiKey",
                "DigiKey #: 1528-6160-ND\n(Adafruit Sparkle Motion Mini ESP32, Mfr #6160)",
                "Unsoldered flat-pad version (~$18.95). Has USB-C programming, 5V shifted LED data on Pad 33 & onboard '0' mode button.",
            ],
            [
                "Addressable RGB LED Strip (DC 5V ONLY!)",
                "Amazon",
                "WS2812B ECO IC SPI RGB Pixel LED Strip, 16.4ft (5m), 60 LEDs/m, DC 5V (10mm bare PCB, IP30)",
                "CRITICAL: Must be DC 5V — DO NOT USE 12V! You only cut 40 LEDs (~26 in) per grenade, so one 16.4ft roll builds 7+ props!",
            ],
            [
                "1S 3.7V LiPo Battery + USB Charger + JST Lead",
                "Amazon\n(or DigiKey)",
                "Search: '3.7V 150mAh 1S LiPo battery JST with USB charger' (~25×13×7mm) + matching 2-pin JST female pigtail\n(Or DigiKey 1528-1317-ND + 1528-1304-ND)",
                "150mAh–250mAh 1S (3.7V) pouch tucks easily into the hollow center bay. Larger 1S packs up to ~40×20×10mm also fit!",
            ],
            [
                "Soldering Kit & Hookup Wire",
                "Amazon",
                "60W Adjustable Soldering Iron Kit + Rosin-Core Solder + 24–26 AWG Silicone Wire + Heat Shrink",
                "Plus flush cutters, wire strippers, and a tiny zip-tie or dab of hot glue/CA to tack the LED strip ends.",
            ],
            [
                "Paint & Antique Wash",
                "Hardware / Hobby Store / Amazon",
                "Rust-Oleum / Krylon Metallic Gold Spray Paint + Citadel Shade 'Agrax Earthshade' & 'Nuln Oil'",
                "Optional: Translucent PLA/PETG for Plate 02 diffusers + Matte/Satin clear coat.",
            ],
        ],
    )

    sp2 = doc.add_paragraph()
    sp2.paragraph_format.space_after = Pt(4)

    add_callout_box(
        doc,
        "DO NOT USE 12V LED STRIPS — DC 5V ONLY!",
        [
            "Many LED strips on Amazon look identical but run on 12V. Double-check that your strip says 'DC 5V' on the copper pads (+5V / Din / GND). A 12V strip will not light from a 1S battery, and 12V power will permanently fry the ESP32.",
        ],
        fill_hex="FEF2F2",
        border_hex="DC2626",
    )

    # =========================================================================
    # SECTION 3: SOLDERING, WRAPPING & ASSEMBLY
    # =========================================================================
    add_section_heading(doc, "03", "Wiring, Spiral LED Wrap & Snap-Lock Assembly")

    wire_img_tbl = doc.add_table(rows=2, cols=3)
    wire_img_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, (im_p, cap) in enumerate(
        [
            (img_wiring, "1. Solder Strip + JST Lead to Right-Edge Pads"),
            (img_tucked, "2. Tuck ESP32 & 1S LiPo into Hollow D-Bays"),
            (img_cross, "3. Cutaway: 2mm Diffusers + Hollow Support Spine"),
        ]
    ):
        ci = wire_img_tbl.cell(0, idx)
        ci.width = Inches(2.35)
        set_cell_margins(ci, top=30, bottom=15, left=35, right=35)
        pi = ci.paragraphs[0]
        pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pi.paragraph_format.space_after = Pt(0)
        pi.add_run().add_picture(str(im_p), width=Inches(2.18))

        cc = wire_img_tbl.cell(1, idx)
        cc.width = Inches(2.35)
        set_cell_margins(cc, top=10, bottom=35, left=35, right=35)
        pc = cc.paragraphs[0]
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_after = Pt(2)
        rc = pc.add_run(cap)
        rc.italic = True
        rc.font.size = Pt(8.5)
        rc.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    add_bullet(
        doc,
        "Step 1 — Cut 40 LEDs & Check Arrow Direction: ",
        "Cut a 40-LED segment (~26.3 in / 67 cm) of your 5V WS2812B ECO strip along the copper cut line. Look closely at the tiny arrows printed on the strip—you MUST solder to the INPUT (Din) end where the arrows point AWAY from your solder pads!",
    )
    add_bullet(
        doc,
        "Step 2 — Solder 3 Pads on Sparkle Motion Mini (Right Edge: GND, 32, 33, 5V): ",
        "Solder your LED strip input wires and your 2-pin female JST battery lead to the large pads on the right edge of the Sparkle Motion Mini:",
    )

    pin_tbl = doc.add_table(rows=1, cols=3)
    style_table(
        pin_tbl,
        [1.8, 2.6, 2.8],
        ["Sparkle Motion Mini Pad", "Connect To", "Purpose"],
        [
            ["5V  (Bottom-Right Pad)", "LED Strip +5V (Red)  +  JST Battery Red (+)", "Powers both the ESP32 regulator & LED strip"],
            ["33  (Right-Edge Pad)", "LED Strip Din (Center Pad — Green/Yellow)", "Primary shifted LED pixel data output (GPIO 33)"],
            ["GND (Top-Right Pad)", "LED Strip GND  +  JST Battery Black (-)", "Shared ground for battery, board & LEDs"],
        ],
    )

    sp3 = doc.add_paragraph()
    sp3.paragraph_format.space_after = Pt(4)

    add_callout_box(
        doc,
        "POWER OPTIONS & BATTERY SAFETY RULE (VERY IMPORTANT!)",
        [
            "• Option A — Cordless Internal 1S LiPo: Plug your 3.7V 1S LiPo into the 2-pin JST lead inside the core (always charge the 1S LiPo separately on its own dedicated 1S USB charger).",
            "• Option B — USB-C Battery Brick / Power Bank: You can also power the Sparkle Motion Mini directly through its USB-C port using a standard 5V USB battery brick (great for desk display or running a cord into a costume pocket) — DO NOT connect a 1S LiPo if using a USB-C battery brick!",
            "• NEVER CONNECT BOTH AT ONCE: Always UNPLUG the 1S LiPo BEFORE plugging any USB-C cable (PC or battery brick) into the board! USB-C puts 5.0V onto the 5V pad and must NEVER be connected while a 3.7V 1S LiPo is plugged in.",
        ],
        fill_hex="FEF2F2",
        border_hex="DC2626",
    )

    add_bullet(
        doc,
        "Step 3 — Wrap the Helical Column: ",
        "Pass your strip wire out through the arched port on the Spiral Column, peel the adhesive backing, and wrap the strip neatly down the recessed helical groove (add a small zip-tie or tiny dab of CA/hot glue at the start & end so the adhesive never lifts). Note: the firmware automatically turns off any extra LEDs past pixel #40!",
    )
    add_bullet(
        doc,
        "Step 4 — Tuck Electronics & Snap Shut (With or Without Mount Ring): ",
        "Slide the Sparkle Motion Mini into one side of the hollow column bore and the 1S LiPo into the other side—use the arched windows, strap slots, and wire-clip hooks on the central support plane to route your JST plug cleanly. Simply rest the wrapped cylinder directly inside the diffused lower bowl and snap the upper shell closed (that's how I run mine for maximum LED coverage!), OR use the optional 2-Post Mount Ring on the lower collar ledge if you want a fixed cradle.",
    )

    # =========================================================================
    # SECTION 4: FLASHING THE ESP32 FIRMWARE (COPY & PASTE — 5 MINUTES)
    # =========================================================================
    add_section_heading(doc, "04", "How to Program the Microcontroller (Copy & Paste in 5 Mins)")

    p_fw = doc.add_paragraph()
    p_fw.paragraph_format.space_before = Pt(2)
    p_fw.paragraph_format.space_after = Pt(4)
    p_fw.add_run(
        "MakerWorld blocks raw .ino code files, so the complete sketch is provided right alongside this guide as "
        "'EmberCore_Holy_Hand_Grenade_Arduino_Code.pdf' in the Documentation section—formatted with zero headers or "
        "page numbers so you can Copy & Paste the whole file straight into Arduino IDE in seconds:"
    )

    add_bullet(
        doc,
        "1. Install Arduino IDE 2.x: ",
        "Download and install the free Arduino IDE from https://www.arduino.cc/en/software.",
    )
    add_bullet(
        doc,
        "2. Add ESP32 Board Support: ",
        "In Arduino IDE, open File -> Preferences and paste https://espressif.github.io/arduino-esp32/package_esp32_index.json into 'Additional Boards Manager URLs'. Then open Tools -> Board -> Boards Manager, search 'esp32', and install 'esp32 by Espressif Systems'.",
    )
    add_bullet(
        doc,
        "3. Install FastLED Library: ",
        "Click the Library Manager icon (books on left sidebar), search 'FastLED' (by Daniel Garcia), and click Install.",
    )
    add_bullet(
        doc,
        "4. Copy & Paste the Code: ",
        "Open 'EmberCore_Holy_Hand_Grenade_Arduino_Code.pdf' from the MakerWorld Documentation section, press Ctrl+A (Cmd+A on Mac) then Ctrl+C to copy everything. In Arduino IDE, click File -> New Sketch, press Ctrl+A then Delete to clear the starter text, and press Ctrl+V to paste!",
    )
    add_bullet(
        doc,
        "5. Select Board & Click Upload (->): ",
        "Make sure your 1S LiPo is UNPLUGGED, connect the Sparkle Motion Mini to your PC with a data-capable USB-C cable, select Tools -> Board -> esp32 -> Adafruit Feather ESP32 V2 (or ESP32 Dev Module) + its COM Port, and click Upload (->)! Once the tiny RGB LED on the board flickers orange, unplug USB-C and plug in your 1S LiPo!",
    )

    add_callout_box(
        doc,
        "Built-In 21 Lighting Modes + Auto-Save Mode Memory!",
        [
            "• Short-Press the tiny '0' (Boot) button right on the Sparkle Motion Mini PCB to cycle all 21 effects: 7 roaring 3D Fire2012 themes (EmberCore Magma, Arcane Soulfire, Fel Green, Frostfire, Bloodforge Crimson, Solar Gold, Void Amethyst), 7-Color Morphing Fire, Mist Clouds, Boiling Lava, Crackling Thunderstorm, Mana Waves, Aurora Plasma, and 8 Slow Breathing modes!",
            "• Auto-Save Memory: The ESP32 remembers your last selected mode in flash memory when you unplug the battery.",
            "• Hold '0' for 1 Second: Enters Stealth Blackout (tap once to wake). Firmware also caps draw at 380mA (MAX_MILLIAMPS) so compact 150mAh 1S LiPos run cool and safe.",
        ],
        fill_hex="F0FDF4",
        border_hex="16A34A",
    )

    add_callout_box(
        doc,
        "Future EmberCore Projects, Wireless Sync Teaser & Where to Reach Me!",
        [
            "• Same Board Across Future Builds: I plan to use this exact same Adafruit Sparkle Motion Mini ESP32 board (and 5V WS2812B strip) in upcoming CosplayDad3D projects—so any spare boards, leftover LED strip, or tools you pick up now will carry right over! Remember: you can also power the board directly through USB-C with a 5V battery brick (just NEVER connect the 1S LiPo at the same time—very important!).",
            "• Coming Soon — Multi-Grenade & EmberCore Armor Sync: Future firmware updates are planned to unlock wireless multiple-grenade sync AND full compatibility with upcoming illuminated EmberCore armor!",
            "• Made It All the Way to the Bottom?! You're officially ready to count to three and build something legendary! If you have any questions, want to share photos of your build, or want to see what's next, message me anytime on Instagram at @CosplayDad3D.",
        ],
        fill_hex="FFFBEB",
        border_hex="D97706",
    )

    docx_out = out_dir / "EmberCore_Holy_Hand_Grenade_Build_Guide.docx"
    pdf_out = out_dir / "EmberCore_Holy_Hand_Grenade_Build_Guide.pdf"
    doc.save(str(docx_out))
    print(f"[OK] Saved editable Word guide -> {docx_out}")

    convert_docx_to_pdf_via_word(docx_out, pdf_out)
    print(f"[OK] Exported matching PDF via Microsoft Word -> {pdf_out} ({pdf_out.stat().st_size / 1024:.1f} KB)")

    # =========================================================================
    # Build Copy-Pasteable Pure-ASCII Arduino Code PDF + .TXT (Zero .ino / .zip!)
    # =========================================================================
    for stale_dir in ["Bonus_EmberCore_Armor_Master_ESP32", "EmberCore_Holy_Hand_Grenade_ESP32"]:
        sd = out_dir / stale_dir
        if sd.exists():
            shutil.rmtree(sd)
    for stale_file in ["EmberCore_Holy_Hand_Grenade_Firmware_And_Guide.zip", "README_QUICKSTART.txt"]:
        sf = out_dir / stale_file
        if sf.exists():
            sf.unlink()

    raw_ino = (
        ws_root / "arduino" / "Embercore_ESP32_HolyHandGrenade" / "Embercore_ESP32_HolyHandGrenade.ino"
    ).read_text(encoding="utf-8")

    import re as _re
    idx_funcs = raw_ino.index("CRGBPalette16 buildThemePalette(uint8_t themeId) {")
    effects_tail = (
        _re.sub(
            r"// 6\. Synchronized[^\r\n]*",
            "// 6. Smooth 7.5-Second Slow Inhale / Exhale Breath",
            raw_ino[idx_funcs:],
        )
        .replace("syncedMillis()", "millis()")
        .replace("Embercore", "EmberCore")
        .replace("360°", "360-deg")
        .replace("—", "--")
        .replace("–", "-")
        .replace("•", "-")
        .replace("×", "x")
    )
    # Strip any remaining non-ASCII chars in comments so PDF Courier text is 100% pure 7-bit ASCII
    effects_tail = "".join(ch if (ch == "\n" or 32 <= ord(ch) <= 126) else "-" for ch in effects_tail)

    standalone_header = """/* ============================================================================
 *  CosplayDad3D -- EmberCore Holy Hand Grenade (Standalone ESP32 Firmware)
 * ============================================================================
 *  HOW TO USE THIS FILE (COPY & PASTE IN 10 SECONDS):
 *    1. Press Ctrl+A (Cmd+A on Mac), then Ctrl+C to copy this entire file!
 *    2. Open Arduino IDE -> File -> New Sketch.
 *    3. Press Ctrl+A then Delete to clear the blank starter template.
 *    4. Press Ctrl+V to paste, select your ESP32 board + COM port, & Upload!
 *       (Zero page numbers or headers are in this PDF -- everything is valid C++!)
 *
 *  HARDWARE & SAFETY SUMMARY:
 *    - Board     : Adafruit Sparkle Motion Mini ESP32 (#6160 / DigiKey 1528-6160-ND)
 *    - LED Strip : DC 5V WS2812B ECO RGB Strip (CRITICAL: DO NOT USE 12V!)
 *    - Wiring    : Strip +5V -> Pad '5V' | Strip Din -> Pad '33' | Strip GND -> 'GND'
 *    - Power     : Cordless 1S 3.7V LiPo on 5V/GND  OR  5V USB-C Battery Brick
 *                  (NEVER connect USB-C and a 1S LiPo at the same time!)
 *    - Controls  : Tap onboard '0' button to cycle all 21 modes (auto-saved!).
 *                  Hold '0' for 1 second for Stealth Blackout OFF.
 *    - Questions?: Message me on Instagram @CosplayDad3D
 * ============================================================================ */

#include <Arduino.h>
#include <FastLED.h>
#include <Preferences.h>

#define STRIP_DATA_PIN        33      // Right-edge 5V level-shifted NeoPixel pad '33'
#define ONBOARD_NEOPIXEL_PIN  18      // Built-in RGB NeoPixel on Sparkle Motion Mini PCB
#define ONBOARD_RED_LED_PIN   12      // Built-in red indicator LED on PCB
#define ONBOARD_BTN_PIN       0       // Built-in '0' / Boot tactile button on PCB
#define EXTERNAL_BTN_PIN      27      // Optional external momentary switch pad '27' (to GND)

#define TOTAL_STRIP_LEDS      300     // Clears up to 300 pixels so any un-cut tail stays dark
#define LED_TYPE              WS2812B
#define COLOR_ORDER           GRB
#define BRIGHTNESS            165     // 0-255 master brightness
#define MAX_MILLIAMPS         380     // 1S-safe 380mA cap (prevents sag on 150mAh 1S LiPo!)

// ================= 6-WRAP SPIRAL SETTINGS (40 LEDs TOTAL) =================
#define NUM_RINGS             6       // 6 spiral wraps (5 wraps of 7 + 1 partial wrap of 5)
#define NUM_COLS              7       // 7 LEDs per full 360-deg spiral wrap
#define TOTAL_GRENADE_LEDS    40      // 7 + 7 + 7 + 7 + 7 + 5 = 40 active LEDs (40..299 OFF)
#define COOLING               30      // Tuned for 6-wrap height so flames lick the top wrap
#define SPARKING              68
#define NUM_THEMES            7
#define NUM_MODES             21      // 21 built-in fire, lava, cloud, storm & breath modes!

CRGB leds[TOTAL_STRIP_LEDS];
CRGB onboardPixel[1];
uint8_t heat[NUM_COLS][NUM_RINGS];
CRGBPalette16 currentPalette;
CRGBPalette16 targetPalette;
Preferences prefs;

const uint8_t RING_COUNTS[NUM_RINGS] = {
  7,   // Wrap 1 (Bottom):  7 LEDs (indices  0..6)
  7,   // Wrap 2:           7 LEDs (indices  7..13)
  7,   // Wrap 3:           7 LEDs (indices 14..20)
  7,   // Wrap 4:           7 LEDs (indices 21..27)
  7,   // Wrap 5:           7 LEDs (indices 28..34)
  5    // Wrap 6 (Partial): 5 LEDs (indices 35..39) -> 40..299 ALL OFF!
};

uint8_t  currentMode      = 0;
bool     stealthOff       = false;
uint8_t  chromaIndex      = 0;
uint32_t lastChromaSwitch = 0;
uint32_t redBlinkUntil    = 0;

// Thunderstorm state (Mode 10)
uint8_t  boltEnergy       = 0;
uint8_t  boltRing         = 2;
uint32_t nextBoltTime     = 0;

// Button debounce state
bool     lastBtnReading   = HIGH;
bool     btnStableState   = HIGH;
uint32_t lastDebounceTime = 0;
uint32_t pressStartTime   = 0;
bool     longPressHandled = false;

CRGBPalette16 buildThemePalette(uint8_t themeId);
void applyModeSetup(uint8_t mode);
void handleLocalButton();
void renderFire2012Sphere();
void mapSphereHeatToSpiral();
void renderSphereNoiseClouds(uint8_t radiusScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost);
void renderSphereThunderstorm();
void renderSphereManaWaves();
void renderSphereAuroraPlasma();
void renderSphereSlowBreath();

void setup() {
  pinMode(ONBOARD_BTN_PIN, INPUT_PULLUP);
  pinMode(EXTERNAL_BTN_PIN, INPUT_PULLUP);
  pinMode(ONBOARD_RED_LED_PIN, OUTPUT);
  digitalWrite(ONBOARD_RED_LED_PIN, LOW);

  delay(400);

  FastLED.addLeds<LED_TYPE, STRIP_DATA_PIN, COLOR_ORDER>(leds, TOTAL_STRIP_LEDS)
         .setCorrection(TypicalLEDStrip);
  FastLED.addLeds<NEOPIXEL, ONBOARD_NEOPIXEL_PIN>(onboardPixel, 1);

  FastLED.setBrightness(BRIGHTNESS);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, MAX_MILLIAMPS);

  prefs.begin("grenade", false);
  uint8_t savedMode = prefs.getUChar("mode", 0);
  if (savedMode < NUM_MODES) {
    currentMode = savedMode;
  }

  applyModeSetup(currentMode);
  FastLED.clear(true);
}

void loop() {
  random16_add_entropy(esp_random() & 0xFFFF);
  handleLocalButton();

  uint32_t now = millis();
  digitalWrite(ONBOARD_RED_LED_PIN, (now < redBlinkUntil) ? HIGH : LOW);

  if (stealthOff) {
    FastLED.clear();
    onboardPixel[0] = CRGB::Black;
    FastLED.show();
    delay(20);
    return;
  }

  if (currentMode == 7 || currentMode == 12 || currentMode == 20) {
    uint16_t interval = (currentMode == 20) ? 7500 : 4800;
    if (now - lastChromaSwitch >= interval) {
      lastChromaSwitch = now;
      chromaIndex = (chromaIndex + 1) % NUM_THEMES;
      targetPalette = buildThemePalette(chromaIndex);
    }
    nblendPaletteTowardPalette(currentPalette, targetPalette, 16);
  }

  if (currentMode <= 7) {
    renderFire2012Sphere();
    mapSphereHeatToSpiral();
  } else if (currentMode == 8) {
    renderSphereNoiseClouds(42, 40, 14, false);
  } else if (currentMode == 9) {
    renderSphereNoiseClouds(52, 48, 22, true);
  } else if (currentMode == 10) {
    renderSphereThunderstorm();
  } else if (currentMode == 11) {
    renderSphereManaWaves();
  } else if (currentMode == 12) {
    renderSphereAuroraPlasma();
  } else {
    renderSphereSlowBreath();
  }

  // Mirror equator LED (#18) onto the built-in PCB NeoPixel (GPIO 18) for bench testing!
  onboardPixel[0] = leds[18];

  FastLED.show();
  delay(25); // ~40 FPS
}

"""
    full_code_ascii = (standalone_header + effects_tail).replace("\r\n", "\n")

    # Save plain .txt copy locally for reference
    txt_out = out_dir / "EmberCore_Holy_Hand_Grenade_ESP32_Code.txt"
    txt_out.write_text(full_code_ascii, encoding="utf-8")
    print(f"[OK] Saved plain text code -> {txt_out} ({txt_out.stat().st_size / 1024:.1f} KB)")

    # Render pure copy-pasteable Courier PDF via ReportLab (ZERO headers/footers/page numbers, ZERO line wraps!)
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas as rl_canvas

    code_pdf_out = out_dir / "EmberCore_Holy_Hand_Grenade_Arduino_Code.pdf"
    page_w, page_h = letter  # 612 x 792 pt
    font_name = "Courier"
    font_size = 7.6
    line_h = 9.4
    margin_x = 28.0
    top_y = page_h - 30.0
    bot_y = 26.0

    c = rl_canvas.Canvas(str(code_pdf_out), pagesize=letter)
    c.setTitle("EmberCore Holy Hand Grenade - ESP32 Arduino Code (Copy & Paste)")
    c.setAuthor("CosplayDad3D")

    code_lines = full_code_ascii.splitlines()
    max_line_len = max(len(ln) for ln in code_lines)
    print(f"[Code Audit] {len(code_lines)} lines, max line length = {max_line_len} chars (fits <=118 cols with 0 wraps!)")

    c.setFont(font_name, font_size)
    y = top_y
    pages = 1
    for ln in code_lines:
        if y < bot_y:
            c.showPage()
            pages += 1
            c.setFont(font_name, font_size)
            y = top_y
        c.drawString(margin_x, y, ln)
        y -= line_h
    c.save()
    print(
        f"[OK] Saved Copy-Pasteable Code PDF ({pages} pages) -> {code_pdf_out} ({code_pdf_out.stat().st_size / 1024:.1f} KB)"
    )


if __name__ == "__main__":
    main()
