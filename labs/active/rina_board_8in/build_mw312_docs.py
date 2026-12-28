"""
MW_312 Rina-chan Board — Plain-English Illustrated Build Guide (PDF + DOCX),
Pure-ASCII Pi Python Code PDF, Stage-1 MakerWorld Upload Answers DOCX & MODEL_LISTING.md
========================================================================================
Strictly enforces `docs/playbooks/BUILD_GUIDE_WRITING_PLAYBOOK.md`:
  - Warm "Kitchen Table Dad" LEGO-style instructions for a 14-year-old or first-time cosplayer
  - Automated BANNED JARGON SCAN asserts 0 hits before saving customer-facing Build Guides!
  - Paste-surviving real Word formatting (bold headings, blank paragraphs, List Number, List Bullet,
    real Word tables) inside `00_MAKERWORLD_UPLOAD_ANSWERS.docx`!
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import List

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from cosplaydad.config import find_drive_root

LAB_DIR = Path(__file__).resolve().parent
DRIVE = find_drive_root()
MW_DIR = DRIVE / "04_MakerWorld_Models" / "MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask"
MWR_DIR = MW_DIR / "MakerWorld_Ready"
GUIDE_DIR = MW_DIR / "08_Build_Guide"
THREEMF_DIR = MW_DIR / "06_Bambu_3MF_Profile"
FACES_DIR = LAB_DIR / "lowtech_templates" / "printable_sheets_16"

for d in (MWR_DIR, GUIDE_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Strictly BANNED engineering jargon in customer-facing Build Guides (BUILD_GUIDE_WRITING_PLAYBOOK.md)
BANNED_JARGON = [
    "0.0000 mm", "interference verified", "engineering manual",
    "outer race", "inner race", "thrust shoulder", "radial clearance",
    "equatorial", "girdle", "mortise", "tenon", "septum", "plunge",
    "self-supporting 45", "cantilever", "z-seam", "monolithic",
    "double-shear", "clevis", "manifold", "watertight", "arachne",
    "-y to +y", "along +x", "z =", "ø22.54", "0.24 mm/side",
]


def assert_zero_jargon(text: str, doc_label: str):
    low = text.lower()
    hits = [term for term in BANNED_JARGON if term in low]
    assert not hits, f"BANNED JARGON FOUND in {doc_label}: {hits}"


def _copy_16_faces_pack():
    src_pdf = FACES_DIR / "Rina_16_Faces_Printable_USLetter_100pct.pdf"
    src_docx = FACES_DIR / "Rina_16_Faces_Editable_Templates.docx"
    for dst_dir in (GUIDE_DIR, MWR_DIR):
        shutil.copy2(src_pdf, dst_dir / "13_DOC_Rina_16_Faces_Printable_USLetter.pdf")
        shutil.copy2(src_docx, dst_dir / "14_DOC_Rina_16_Faces_Editable.docx")
    print("Copied 16-Face PDF & Editable DOCX into 08_Build_Guide/ and MakerWorld_Ready/.")


def build_pure_ascii_python_code_pdf():
    """Export pure 7-bit ASCII Courier PDF with ZERO headers/footers/page numbers for Ctrl+A -> Ctrl+C!"""
    src_py = LAB_DIR / "pi_software" / "rina_face_os.py"
    raw = src_py.read_text(encoding="utf-8")
    # Guarantee pure 7-bit ASCII
    ascii_txt = raw.encode("ascii", errors="replace").decode("ascii")

    pdf_out = GUIDE_DIR / "15_DOC_Pi_Zero_2W_Python_Code.pdf"
    doc = SimpleDocTemplate(
        str(pdf_out),
        pagesize=letter,
        leftMargin=0.45 * inch,
        rightMargin=0.45 * inch,
        topMargin=0.45 * inch,
        bottomMargin=0.45 * inch,
    )
    style = ParagraphStyle(
        "CodeAscii",
        fontName="Courier",
        fontSize=7.4,
        leading=9.0,
        textColor=colors.black,
    )
    story = []
    for line in ascii_txt.splitlines():
        esc = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(" ", "&nbsp;")
        story.append(Paragraph(esc if esc else "&nbsp;", style))
    doc.build(story)
    shutil.copy2(pdf_out, MWR_DIR / pdf_out.name)
    print("Built pure-ASCII Pi Python Code PDF:", pdf_out)


def build_plain_english_build_guide():
    """
    Build the friendly, illustrated, plain-English Step-by-Step Build Guide (BOTH .pdf AND .docx)
    covering Edition 2 (Low-Tech Magnetic Quick-Swap) AND Edition 1 (8-Inch LCD + Pi Zero 2 W).
    """
    img_lt_hero = MWR_DIR / "06_Gallery_1_LowTech_Hero_And_FlipUp_CAD_4x3.jpg"
    img_lt_exp = MWR_DIR / "07_Gallery_2_LowTech_Exploded_Magnetic_Swap_CAD_4x3.jpg"
    img_lt_knoll = MWR_DIR / "08_Gallery_3_LowTech_All_Parts_Knolling_CAD_4x3.jpg"
    img_faces = MWR_DIR / "11_Gallery_7_16_Character_Faces_Pack_4x3.jpg"
    img_lcd_hero = MWR_DIR / "09_Gallery_4_8in_LCD_Hero_And_FlipUp_CAD_4x3.jpg"
    img_lcd_exp = MWR_DIR / "10_Gallery_5_8in_LCD_Exploded_Electronics_CAD_4x3.jpg"
    img_plates = MWR_DIR / "11b_Gallery_8_Bambu_Build_Plates_CAD_4x3.jpg"

    all_text_chunks: List[str] = []

    def track(s: str) -> str:
        all_text_chunks.append(s)
        return s

    # --- Structured Plain-English Content ---
    intro = track(
        "Don't let the pile of pieces intimidate you — this mask goes together like a big LEGO kit! "
        "We included TWO complete ways to build it: the Easy Low-Tech Magnetic Version (about $15, zero soldering, "
        "swap 16 printed paper or 3D faces in one second!) and the Full 8-Inch Glowing LCD Version "
        "(real Raspberry Pi screen that shows any art or animation you want). Pick your favorite version below and take it one easy step at a time."
    )

    rules = [
        track("Test-fit every piece dry first (no glue!) so you see how it lines up before picking up super glue."),
        track("NEVER glue the spinning flip-up hinges — watch for the DO NOT GLUE reminders below so your mask flips up smoothly!"),
        track("Double-check your magnet poles before gluing! Stack two magnets together, mark the touching sides with a Sharpie, and glue the marked sides facing each other."),
        track("Already set up for you in the print files: both Bambu Studio .3mf profiles are pre-oriented with zero supports needed. Just pick Bambu PLA Tough (or sturdy PLA+), slice, and print!"),
    ]

    lt_supplies = [
        ["Item", "How Many", "What It's For"],
        ["Filament (PLA Tough)", "~214 g total", "Satin Silver (frame), Matte White (back frame, clovers, starter faces), Matte Black (headphones & arms)"],
        ["6 x 3 mm round magnets", "12 magnets", "6 in the silver front frame + 6 in the white back frame (snaps faces flat!)"],
        ["8 x 3 mm round magnets", "6 magnets", "Makes the flip-up hinge click crisply in the Down and Up positions"],
        ["Black cosplay eye mesh", "1 small square", "Glues behind the open eye window so you can see right out through the black eye bars!"],
        ["110 lb white cardstock", "1 small pack", "Print the included 16-Face PDF at 100% scale to make unlimited swap faces"],
        ["Small screws & locknuts", "4x M3 inserts, 6x M3 bolts, 2x M4 bolts + locknuts + washers", "Holds the arms, headband, and smooth flip-up hinge tension together"],
        ["Super glue gel", "1 small bottle", "Holds magnets, clover badges, and black eye mesh cleanly in place"],
    ]

    lt_steps = [
        ("Step 1 — Glue In the 12 Little Frame Magnets", [
            track("Grab the silver front frame (Piece 01) and the white back frame (Piece 02)."),
            track("Put one tiny dab of super glue gel in each of the 6 round magnet pockets on the back of the silver frame and push 6 magnets in flat."),
            track("Let them dry, stack the matching 6 magnets on top, mark the top of each magnet with a Sharpie, then glue those 6 magnets (Sharpie side DOWN!) into the matching 6 pockets on the white back frame."),
            track("Test it: the two little bumps on the white back frame should drop right into the tiny holes on the silver frame with a crisp magnetic SNAP!"),
        ]),
        ("Step 2 — Add the See-Through Black Eye Mesh", [
            track("Cut one small piece of black cosplay eye mesh (or black window screen / tulle) just big enough to cover the recessed eye-window ledge on the front of the white back frame."),
            track("Run a thin ring of super glue gel or hot glue right along that recessed ledge and press the black mesh tight and flat."),
            track("Now any face with cut-out black eye bars lets you see straight out clearly while looking solid dark black from the front!"),
        ]),
        ("Step 3 — Print & Cut Your 16 Character Faces (1-Second Swaps!)", [
            track("Open the included 16-Face Printable PDF (or the editable Word .docx) and print your favorite pages at 100% Actual Size on thick 110 lb white cardstock."),
            track("Measure the 50 mm scale bar at the top with a ruler to make sure your printer didn't shrink the page."),
            track("Cut along the light grey outline with scissors — don't worry if your cut isn't museum-perfect, because the silver magnetic frame hides the outer rim completely!"),
            track("For open-eye faces (like Classic Smile, Wink, Shocked, or Deadpan), carefully cut out the black eye bars with a craft knife so you can see right through the black mesh."),
            track("Drop the paper sheet (or the included 3D-printed Classic Faceplate!) onto the recessed front ledge of the white back frame and SNAP the silver frame right over it!"),
        ]),
        ("Step 4 — Build the Flip-Up Headphones (DO NOT GLUE THE HINGES!)", [
            track("Glue the 6 larger 8 x 3 mm magnets into the earcup hinge shoulders (2 per earcup: one at the bottom Down spot, one at the front Up spot) and 1 matching magnet into each flip-up arm (check polarity first!)."),
            track("Snap and glue the white clover badges into the outer cups of the black left and right earcups (Pieces 07 & 08)."),
            track("Slide the slim black headband arch (Piece 10) into the top stepped notch of both earcups and bolt each side snug with two M3 screws."),
            track("Bolt the left and right flip-up arms (Pieces 05 & 06) onto the sides of the white back frame using two M3 screws per side."),
            track("DO NOT GLUE the earcup pivot! Put one nylon or soft TPU washer on each side of the arm's big round end, slide it onto the earcup peg, and tighten an M4 bolt and nylon locknut until the mask flips up smoothly and stays put overhead without flopping down."),
            track("Thread one short M3 screw into the little stop-pin hole on each arm so it pokes gently into the curved slot on the earcup — that gives your mask a solid stop at Down and Flipped-Up!"),
        ]),
        ("Optional Headphone-Free Mode", [
            track("Want to wear just the mask without the headphones? Thread a simple 3/4-inch elastic strap through the two hidden vertical strap slots on the back of the white carrier frame!"),
        ]),
    ]

    lcd_supplies = [
        ["Item", "Exact Part to Search", "What It's For"],
        ["Filament (PLA Tough)", "~356 g total", "Satin Silver (bezel), Matte Black (cradle, shroud, headphones, battery dock), White (clovers), Gunmetal (4 corner accents)"],
        ["8-inch 4:3 IPS Screen Kit", "HJ080IA-01E 1024x768 5V HDMI Kit", "Fills the entire white mask face edge-to-edge with zero black rim showing!"],
        ["Mini Computer + SD Card", "Raspberry Pi Zero 2 W + 32 GB microSD", "Runs our included open-source Python switcher (no 3rd-party app needed!)"],
        ["Cables & Anti-Glare Film", "10-15 cm flat Mini-HDMI ribbon + 5V USB-C Y-splitter + 8\" matte screen film", "Connects screen to Pi, shares one battery, and removes mirror glare + protects glass"],
        ["Counterweight Battery", "Anker Nano 5,000 mAh (A1653) OR slim 10,000 mAh pack", "Snaps into the rear skull dock to balance the front screen weight cleanly!"],
        ["Flexible Hinge Wire & Controls", "22 AWG silicone wire + 4x 6x6 mm tactile buttons + 1x mini rocker switch", "Super-soft silicone wire twists gently inside the hollow right pivot without breaking"],
        ["Magnets & Bolts", "6x 8x3 mm magnets, 12x M3 inserts, 14x M3 bolts, 4x M4 inserts/bolts, 1x M4 locknut, 2x M2.5 screws", "Bolts the whole mask together cleanly with zero glue on the screen or electronics"],
    ]

    lcd_steps = [
        ("Step 1 — Prep the 8-Inch Screen & Sandwich the Front Bezel", [
            track("Stick the cut-to-size matte anti-glare protector film onto the front of the 8-inch LCD screen. This makes the glowing screen look like matte anime white plastic and keeps glass safe in front of your eyes."),
            track("Press the 4 tiny dark-gunmetal corner accent bars into the corner slots on the front of the silver bezel (Piece 01), and heat-set the 8 brass M3 inserts into the back of the silver bezel."),
            track("Set the 8-inch LCD screen face-down into the black rear cradle (Piece 03), feeding the flat ribbon cable gently through the bottom slot — DO NOT crease the ribbon sharply!"),
            track("Lay the silver bezel over the front and bolt the rear cradle to the silver bezel using 8 M3 screws from the back. Look from the front: ONLY clean silver frame and white screen — zero black rim!"),
        ]),
        ("Step 2 — Mount the Raspberry Pi Zero 2 W & Vented Rear Cover", [
            track("Mount your Raspberry Pi Zero 2 W onto the 4 built-in screw posts inside the vented black rear cover (Piece 04) using four M2.5 screws."),
            track("Stick the small HDMI driver board onto the lower standoff rails with thin double-sided foam tape, plug in the screen's flat ribbon cable and the short Mini-HDMI ribbon cable, and route your thin 22 AWG silicone wire bundle (power + 4 button wires) out the right side slot."),
            track("Bolt the vented rear cover onto the back of the cradle using 4 M3 screws — leave the top and bottom vent slots clear so warm air escapes easily!"),
        ]),
        ("Step 3 — Route the Silicone Wires Through the Hollow Right Pivot (Zero Kinks!)", [
            track("Press the 6 large 8 x 3 mm magnets into both earcups and flip-up arms (check polarity!), glue in the white clover caps AFTER wiring the right earcup, and bolt both arms onto the sides of the cradle with two M4 bolts per side."),
            track("Tuck the silicone wire bundle neatly inside the channel along the right arm (Piece 06) and snap the wire cover cap (Piece 06B) over it."),
            track("Feed the silicone wire bundle straight through the big hollow center hole of the right earcup pivot into the right earcup cavity, leaving a small relaxed U-shaped slack loop inside the earcup so flipping the mask up and down never pulls on the wires!"),
            track("DO NOT GLUE the pivots! On the right side, add one thin soft TPU washer and bolt the round retainer cap (Piece 08B) onto the end of the hollow peg with two M2.5 screws. On the left side, assemble with an M4 bolt, two washers, and a nylon locknut."),
        ]),
        ("Step 4 — Wire the 4 Earcup Buttons, Headband & Rear Battery Dock", [
            track("Snap the 4 little tactile buttons and the mini rocker power switch into the lower rim of the right earcup (Piece 08), solder the button wires to Pi GPIO pins 17, 27, 22, and 23 (sharing one Ground wire), then snap the white clover cap on to seal the cup cleanly!"),
            track("Bolt the black headband arch (Piece 10) into the top stepped notches of both earcups, run your power cord inside the headband wire groove (or straight along the rear battery arm), and snap the headband wire cap (Piece 11) shut."),
            track("Bolt the curved rear battery dock (Piece 12) onto the back tabs of both earcups with two M3 screws, slide your Anker Nano A1653 power bank into the top (or strap a 10,000 mAh pack with 20 mm velcro for extra balance!), and plug in the 5V Y-splitter!"),
        ]),
        ("Step 5 — Load the Free Python Face Switcher on Your Pi Zero 2 W", [
            track("Flash Raspberry Pi OS Lite onto a 32 GB microSD card, copy the included rina_face_os.py file (or copy-paste it from our included Code PDF!) and the 16 included 1024x768 face PNGs into /home/pi/rina_board/faces/."),
            track("Tap the hidden buttons on your right headphone earcup to flip through all 16 faces instantly — or open http://rina.local:8080 on your phone browser for a full picture-grid remote with ZERO third-party apps!"),
        ]),
    ]

    closing = track(
        "Need a hand with printing, magnets, or Raspberry Pi setup? Drop by https://cosplaydad3d.web.app "
        "(@CosplayDad3D Builder Support) anytime — happy building, and have an amazing time at your next con!"
    )

    # Mandatory automated banned-jargon scan!
    assert_zero_jargon("\n".join(all_text_chunks), "MW_312 Build Guide")
    print("JARGON CHECK PASSED: 0 banned engineering terms in customer Build Guide!")

    # =========================================================================
    # A. Export Illustrated ReportLab PDF (`12_DOC_Rina_Mask_Build_Guide_And_BOM.pdf`)
    # =========================================================================
    pdf_path = GUIDE_DIR / "12_DOC_Rina_Mask_Build_Guide_And_BOM.pdf"
    doc_pdf = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("T", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, textColor=colors.HexColor("#181C24"), spaceAfter=4)
    s_sub = ParagraphStyle("Sub", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11, textColor=colors.HexColor("#D83284"), spaceAfter=10)
    s_h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=14, textColor=colors.HexColor("#0E7490"), spaceBefore=12, spaceAfter=6)
    s_h3 = ParagraphStyle("H3", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=11.5, textColor=colors.HexColor("#181C24"), spaceBefore=8, spaceAfter=4)
    s_body = ParagraphStyle("B", parent=styles["Normal"], fontName="Helvetica", fontSize=9.8, leading=13.5, spaceAfter=5)
    s_bul = ParagraphStyle("Bul", parent=s_body, leftIndent=14, bulletIndent=4, spaceAfter=4)

    def _rl_img(p: Path, max_w_in: float = 7.2, max_h_in: float = 4.2):
        from PIL import Image as PILImg
        im = PILImg.open(p)
        aspect = im.width / im.height
        w = max_w_in
        h = w / aspect
        if h > max_h_in:
            h = max_h_in
            w = h * aspect
        return RLImage(str(p), width=w * inch, height=h * inch)

    def _rl_table(rows: List[List[str]], col_widths_in: List[float]):
        cell_s = ParagraphStyle("TC", parent=s_body, fontSize=8.6, leading=11.0, spaceAfter=0)
        hdr_s = ParagraphStyle("TH", parent=cell_s, fontName="Helvetica-Bold", textColor=colors.white)
        data = []
        for r_i, row in enumerate(rows):
            st = hdr_s if r_i == 0 else cell_s
            data.append([Paragraph(str(c), st) for c in row])
        t = Table(data, colWidths=[w * inch for w in col_widths_in], repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#182230")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        return t

    story = [
        Paragraph("How to Build: Rina-chan Board Cosplay Mask (Both Editions)", s_title),
        Paragraph("@CosplayDad3D Easy Step-by-Step Guide  |  Low-Tech Magnetic Edition + 8-Inch LCD Edition", s_sub),
        Paragraph(intro, s_body),
        Spacer(1, 4),
    ]
    if img_lt_hero.exists():
        story.append(_rl_img(img_lt_hero, 7.2, 3.3))
        story.append(Spacer(1, 6))

    story.append(Paragraph("Before You Start (4 Quick Rules)", s_h2))
    for r in rules:
        story.append(Paragraph(f"• {r}", s_bul))

    story.append(PageBreak())
    story.append(Paragraph("PART 1 — Easy Low-Tech Magnetic Quick-Swap Edition (~$15 Weekend Build)", s_h2))
    story.append(Paragraph("What You Need (Low-Tech Edition)", s_h3))
    story.append(_rl_table(lt_supplies, [1.7, 1.5, 4.1]))
    story.append(Spacer(1, 8))
    if img_lt_exp.exists():
        story.append(_rl_img(img_lt_exp, 7.2, 3.2))
        story.append(Spacer(1, 6))

    for title, bullets in lt_steps:
        story.append(Paragraph(title, s_h3))
        for b in bullets:
            story.append(Paragraph(f"• {b}", s_bul))

    story.append(PageBreak())
    story.append(Paragraph("Included 16 Printable Character Faces & All Low-Tech Parts", s_h2))
    if img_faces.exists():
        story.append(_rl_img(img_faces, 7.2, 3.6))
        story.append(Spacer(1, 6))
    if img_lt_knoll.exists():
        story.append(_rl_img(img_lt_knoll, 7.2, 3.6))

    story.append(PageBreak())
    story.append(Paragraph("PART 2 — Full 8-Inch 4:3 IPS LCD Electronic Edition (Raspberry Pi Zero 2 W)", s_h2))
    story.append(Paragraph("What You Need (8-Inch LCD Electronic Edition)", s_h3))
    story.append(_rl_table(lcd_supplies, [1.6, 2.2, 3.5]))
    story.append(Spacer(1, 8))
    if img_lcd_exp.exists():
        story.append(_rl_img(img_lcd_exp, 7.2, 3.2))
        story.append(Spacer(1, 6))

    for title, bullets in lcd_steps:
        story.append(Paragraph(title, s_h3))
        for b in bullets:
            story.append(Paragraph(f"• {b}", s_bul))

    story.append(PageBreak())
    story.append(Paragraph("8-Inch LCD Preview & Pre-Packed Bambu Studio Print Plates", s_h2))
    if img_lcd_hero.exists():
        story.append(_rl_img(img_lcd_hero, 7.2, 3.5))
        story.append(Spacer(1, 6))
    if img_plates.exists():
        story.append(_rl_img(img_plates, 7.2, 3.6))
        story.append(Spacer(1, 8))
    story.append(Paragraph("Need a Hand?", s_h2))
    story.append(Paragraph(closing, s_body))

    doc_pdf.build(story)
    shutil.copy2(pdf_path, MWR_DIR / pdf_path.name)
    print("Built illustrated plain-English Build Guide PDF:", pdf_path)

    # =========================================================================
    # B. Export Matching Editable Word `.docx` Build Guide (`08_Build_Guide/`)
    # =========================================================================
    wdoc = Document()
    h = wdoc.add_heading("How to Build: Rina-chan Board Cosplay Mask (Both Editions)", level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    wdoc.add_paragraph(intro)
    if img_lt_hero.exists():
        wdoc.add_picture(str(img_lt_hero), width=Inches(6.5))

    wdoc.add_heading("Before You Start (4 Quick Rules)", level=1)
    for r in rules:
        wdoc.add_paragraph(r, style="List Bullet")

    wdoc.add_heading("Part 1 — Easy Low-Tech Magnetic Quick-Swap Edition (~$15)", level=1)
    t1 = wdoc.add_table(rows=len(lt_supplies), cols=3, style="Table Grid")
    for ri, row in enumerate(lt_supplies):
        for ci, val in enumerate(row):
            p = t1.cell(ri, ci).paragraphs[0]
            run = p.add_run(val)
            if ri == 0:
                run.bold = True
    wdoc.add_paragraph("")
    if img_lt_exp.exists():
        wdoc.add_picture(str(img_lt_exp), width=Inches(6.5))
    for title, bullets in lt_steps:
        wdoc.add_heading(title, level=2)
        for b in bullets:
            wdoc.add_paragraph(b, style="List Bullet")

    wdoc.add_page_break()
    wdoc.add_heading("Part 2 — Full 8-Inch 4:3 IPS LCD Electronic Edition (Pi Zero 2 W)", level=1)
    t2 = wdoc.add_table(rows=len(lcd_supplies), cols=3, style="Table Grid")
    for ri, row in enumerate(lcd_supplies):
        for ci, val in enumerate(row):
            p = t2.cell(ri, ci).paragraphs[0]
            run = p.add_run(val)
            if ri == 0:
                run.bold = True
    wdoc.add_paragraph("")
    if img_lcd_exp.exists():
        wdoc.add_picture(str(img_lcd_exp), width=Inches(6.5))
    for title, bullets in lcd_steps:
        wdoc.add_heading(title, level=2)
        for b in bullets:
            wdoc.add_paragraph(b, style="List Bullet")

    wdoc.add_heading("Need a Hand?", level=1)
    wdoc.add_paragraph(closing)
    docx_out = GUIDE_DIR / "12_DOC_Rina_Mask_Build_Guide_And_BOM.docx"
    wdoc.save(str(docx_out))
    print("Built editable Build Guide DOCX:", docx_out)


def build_makerworld_upload_answers_and_listing():
    """
    Build Stage-1 `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (with paste-surviving real Word formatting,
    <=50 char titles, exact 10 IP-safe zero-brand tags, verified category, BOM table, real .3mf overrides)
    AND matching `MODEL_LISTING.md`!
    """
    titles = [
        "Flip-Up Pixel Emotion Cosplay Mask - 2 Editions",   # 47 chars
        "Magnetic Quick-Swap & 8in LCD Cosplay Face Board",  # 48 chars
        "Rina-chan Board Flip-Up Mask - Magnetic & 8in LCD", # 49 chars
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars: {t} ({len(t)})"

    # Exactly 10 zero-brand, high-traffic tags
    tags = [
        "cosplay mask", "anime cosplay", "flip up mask", "magnetic mask",
        "idol cosplay", "pixel face", "lcd mask", "raspberry pi",
        "cosplay prop", "no supports",
    ]
    assert len(tags) == 10 and len(set(tags)) == 10

    bom_rows = [
        ["Material / Part", "Exact Color / Spec", "Edition 2 (Low-Tech)", "Edition 1 (8-Inch LCD)"],
        ["Bambu PLA Tough", "Satin Silver", "26 g", "55 g"],
        ["Bambu PLA Tough", "Matte White", "105 g", "5 g"],
        ["Bambu PLA Tough", "Matte Black", "83 g", "295 g"],
        ["Bambu PLA Tough", "Dark Gunmetal Grey", "0 g", "1 g"],
        ["Neodymium Magnets (6 x 3 mm)", "N52 round", "12 pcs", "0 pcs"],
        ["Neodymium Magnets (8 x 3 mm)", "N52 round", "6 pcs", "6 pcs"],
        ["Black Cosplay Eye Mesh", "120 x 45 mm swatch", "1 pc", "0 pcs"],
        ["110 lb White Cardstock", "US Letter (16-Face PDF)", "16 sheets", "0 pcs"],
        ["8.0\" 4:3 IPS LCD HDMI Kit", "Innolux HJ080IA-01E (1024x768)", "None", "1 kit"],
        ["Raspberry Pi Zero 2 W + 32GB SD", "Runs included Python switcher", "None", "1 kit"],
        ["Anker Nano 5,000 mAh (A1653)", "Rear counterweight power bank", "None", "1 pc"],
        ["22 AWG Silicone Wire + Switches", "4x 6x6mm tactile + 1x KCD11 rocker", "None", "1 set"],
        ["M3 / M4 / M2.5 Metric Fasteners", "Heat-set inserts, screws, M4 locknuts", "12 pcs", "38 pcs"],
    ]

    plate_rows = [
        ["Profile (.3mf)", "Plates & Colors", "Saved .3mf Print Settings (Per-Plate Overrides)"],
        ["MW_312_Rina_LowTech_Magnetic_PLA_Tough.3mf", "6 Single-Color Plates (~214g)", "0.20mm Standard @BBL P2S | 4 walls | 25% Gyroid (Plates 1,2,4,5) / 3 walls 100% Rectilinear (Plates 3,6) | 0 Supports | No Brim"],
        ["MW_312_Rina_8in_LCD_Electronic_PLA_Tough.3mf", "8 Single-Color Plates (~356g)", "0.20mm Standard @BBL P2S | 4 walls | 25% Gyroid (structural shells & arms) / 5 walls 100% Rectilinear (wire/pivot caps & accents) | 0 Supports | No Brim"],
    ]

    # Build paste-surviving Word doc (`00_MAKERWORLD_UPLOAD_ANSWERS.docx`)
    doc = Document()
    doc.add_heading("MW_312 — MakerWorld Upload Answers (STAGE 1: Awaiting Real Print Photos)", level=0)
    p_warn = doc.add_paragraph()
    rw = p_warn.add_run(
        "STAGE 1 STATUS (BLOCKED FOR MAKERWORLD PUBLISH): All CAD STLs, audited Bambu Studio .3mf profiles, "
        "3D CAD PREVIEW gallery slides (06-11b), Build Guide PDF, 16-Face PDF/DOCX pack, and Pi Zero 2 W Python Code PDF "
        "are COMPLETE. Before publishing on MakerWorld, print the kit and add 4-5 real camera photos (3+ distinct angles) "
        "for slots 01_Cover_Web, 02_Cover_App, and 03_-05b_RealLife_Photos!"
    )
    rw.bold = True; rw.font.color.rgb = RGBColor(190, 30, 60)

    doc.add_heading("Section 1 — Upload Settings & Category", level=1)
    for line in [
        f"Model Type: Original (100% hand-coded parametric build123d CAD — NO AI 3D mesh!)",
        f"Title Option 1 (Recommended) [{len(titles[0])}/50]: {titles[0]}",
        f"Title Option 2 [{len(titles[1])}/50]: {titles[1]}",
        f"Title Option 3 [{len(titles[2])}/50]: {titles[2]}",
        "Category: Props & Cosplays > Masks & Helmets",
        f"Tags: {', '.join(tags)}",
        "License: Standard Digital File License (Adaptations: No | Commercial: No | Redistribute: No | Handy-Only: No)",
        "Visibility: Public",
        "AIGC = NO (100% hand-coded parametric build123d CAD — zero AI 3D mesh!)",
        "Exclusive = OFF (Hosted on cosplaydad3d.web.app as well — keep Exclusive OFF to stay 100% compliant with MakerWorld Exclusive terms!)",
        "Bill of Materials (BOM) Toggle: ON",
    ]:
        doc.add_paragraph(line, style="List Bullet")

    doc.add_heading("Section 2 — MakerWorld Upload File Map (MakerWorld_Ready/)", level=1)
    for line in [
        "01_Cover_Web_4x3_2400x1800.jpg -> [STAGE 2 PENDING: Retouched Real Print Hero Cover]",
        "02_Cover_App_3x4_1800x2400.jpg -> [STAGE 2 PENDING: Retouched Real Print Vertical Cover]",
        "03_RealLife_1 .. 05b_RealLife_4 -> [STAGE 2 PENDING: 4-5 Clean Real Camera Photos, >=3 Distinct Angles]",
        "06_Gallery_1_LowTech_Hero_And_FlipUp_CAD_4x3.jpg -> Model Pictures (Labeled 3D CAD PREVIEW)",
        "07_Gallery_2_LowTech_Exploded_Magnetic_Swap_CAD_4x3.jpg -> Model Pictures (Labeled 3D CAD PREVIEW)",
        "08_Gallery_3_LowTech_All_Parts_Knolling_CAD_4x3.jpg -> Model Pictures (Labeled 3D CAD PREVIEW)",
        "09_Gallery_4_8in_LCD_Hero_And_FlipUp_CAD_4x3.jpg -> Model Pictures (Labeled 3D CAD PREVIEW)",
        "10_Gallery_5_8in_LCD_Exploded_Electronics_CAD_4x3.jpg -> Model Pictures (Labeled 3D CAD PREVIEW)",
        "10b_Gallery_6_8in_LCD_All_Parts_Knolling_CAD_4x3.jpg -> Model Pictures (Labeled 3D CAD PREVIEW)",
        "11_Gallery_7_16_Character_Faces_Pack_4x3.jpg -> Model Pictures (16 Included Character Faces!)",
        "11b_Gallery_8_Bambu_Build_Plates_CAD_4x3.jpg -> Model Pictures (Pre-Packed Multi-Plate Layouts)",
        "12_DOC_Rina_Mask_Build_Guide_And_BOM.pdf -> Documentation (Assembly Guide)",
        "13_DOC_Rina_16_Faces_Printable_USLetter.pdf -> Documentation (16 Printable Cardstock Faces)",
        "15_DOC_Pi_Zero_2W_Python_Code.pdf -> Documentation (Copy-Paste Pi Zero 2 W Code)",
    ]:
        doc.add_paragraph(line, style="List Bullet")

    doc.add_heading("Section 3 — Paste-Surviving Rich-Text Description", level=1)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph("")

    h1 = doc.add_heading("Two Ways to Build the Ultimate Flip-Up Pixel Emotion Cosplay Mask!", level=2)
    h1.runs[0].bold = True
    doc.add_paragraph("")
    doc.add_paragraph(
        "PDF BUILD GUIDE • FULL BOM • 16 PRINTABLE CHARACTER FACES (PDF + WORD) • RASPBERRY PI PYTHON CODE ALL INCLUDED! "
        "Whether you want a quick ~$15 weekend cosplay mask or a glowing 8-inch digital LCD centerpiece with zero third-party apps, "
        "both complete kits are included and ready to slice on any 256 x 256 mm build plate with zero supports."
    )
    doc.add_paragraph("")

    h2 = doc.add_heading("Edition 1: Easy Low-Tech Magnetic Quick-Swap (~$15 Build)", level=2)
    h2.runs[0].bold = True
    doc.add_paragraph("")
    for b in [
        "1-Second Face Swapping: 6 hidden magnets clamp thick printed cardstock sheets OR 3D-printed rigid faceplates dead-flat behind the sculpted silver frame.",
        "16 Expressive Character Faces Included: Print our ready-to-cut 300 DPI US Letter PDF (or edit the Word template) for Classic Smile, Happy Blush, Excited, Wink, Starry, Heart Eyes, Shocked, Crying, Smug, Pouty, Dizzy, Loading, Sleepy, Deadpan, and a Blank DIY canvas.",
        "Clear Convention Vision: Open binocular eye window with a recessed front ledge for black cosplay eye mesh — cut out the eye bars on open-eye faces to see right through!",
        "Featherlight Flip-Up Headphones (~214g PLA Tough) + hidden optional 3/4-inch elastic strap slots if you want to wear the mask without headphones.",
    ]:
        doc.add_paragraph(b, style="List Bullet")
    doc.add_paragraph("")

    h3 = doc.add_heading("Edition 2: Full 8-Inch 4:3 IPS LCD Electronic Build (Raspberry Pi Zero 2 W)", level=2)
    h3.runs[0].bold = True
    doc.add_paragraph("")
    for b in [
        "Zero Black Rim Showing: Sculpted silver front bezel hides 100% of the 8-inch HJ080IA-01E screen border so all anyone sees is the metallic frame and pure glowing white face.",
        "Zero-Kink Flip-Up Hinge (92° Overhead Lock): Soft silicone wires route cleanly through the center of the hollow right earcup axle with a bolted outer clamp cap, 8 x 3 mm magnetic detents, and steel hard-stop pins.",
        "Balanced & Vented for PLA Tough: Rear occipital counterweight dock fits an Anker Nano 5,000 mAh power bank (or velcro-strapped 10,000 mAh pack) and the Pi cover is vented top and bottom.",
        "Zero Third-Party App Lock-In: Includes open-source Python code supporting 4 hidden earcup buttons AND a local phone browser remote — just drop any 1024 x 768 PNG or GIF into the faces folder!",
    ]:
        doc.add_paragraph(b, style="List Bullet")
    doc.add_paragraph("")

    h4 = doc.add_heading("Bill of Materials (BOM — Both Editions)", level=2)
    h4.runs[0].bold = True
    doc.add_paragraph("")
    tb = doc.add_table(rows=len(bom_rows), cols=4, style="Table Grid")
    for ri, row in enumerate(bom_rows):
        for ci, val in enumerate(row):
            r = tb.cell(ri, ci).paragraphs[0].add_run(val)
            if ri == 0:
                r.bold = True
    doc.add_paragraph("")
    doc.add_paragraph(
        "Hardware: Low-Tech Edition uses 12x 6x3mm magnets, 6x 8x3mm magnets, M3/M4 screws & inserts, black eye mesh, and cardstock; "
        "8-Inch LCD Edition adds Innolux HJ080IA-01E screen kit, Raspberry Pi Zero 2 W, Anker A1653 power bank, 22 AWG silicone wire, and switches."
    )
    doc.add_paragraph("")

    h5 = doc.add_heading("Pre-Packed Bambu Studio .3mf Print Settings", level=2)
    h5.runs[0].bold = True
    doc.add_paragraph("")
    tp = doc.add_table(rows=len(plate_rows), cols=3, style="Table Grid")
    for ri, row in enumerate(plate_rows):
        for ci, val in enumerate(row):
            r = tp.cell(ri, ci).paragraphs[0].add_run(val)
            if ri == 0:
                r.bold = True
    doc.add_paragraph("")

    h6 = doc.add_heading("Quick Assembly Overview (Full Illustrated PDF Included)", level=2)
    h6.runs[0].bold = True
    doc.add_paragraph("")
    for step in [
        "Print your chosen .3mf profile in Bambu PLA Tough (0.20mm Standard, 4 walls, 25% Gyroid, zero supports).",
        "Test-fit all pieces dry before gluing magnets or black eye mesh — always mark matching magnet poles first!",
        "Assemble the flip-up earcup hinges with nylon or TPU friction washers and M4 locknuts (DO NOT GLUE moving pivots!).",
        "Snap in your favorite printed cardstock face (Low-Tech) or flash the included Python face switcher onto your Pi Zero 2 W (8-Inch LCD).",
    ]:
        doc.add_paragraph(step, style="List Number")
    doc.add_paragraph("")
    doc.add_paragraph("Need help with assembly, scaling, or Raspberry Pi setup? Visit https://cosplaydad3d.web.app (@CosplayDad3D Builder Support) anytime!")
    doc.add_paragraph("")
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Section 4 — Boost Me & Print Profile Copy", level=1)
    doc.add_paragraph("Boost Title (<=60 chars): Saved You Hours of CAD & Wiring? Toss a Boost!")
    doc.add_paragraph(
        "Boost Message: Both the ~$15 Low-Tech Magnetic edition AND the full 8-Inch LCD Raspberry Pi edition "
        "(plus 16 printable faces & step-by-step PDF guide!) are free to download. If this made your cosplay con-ready, "
        "a Boost helps fund more free multi-part cosplay builds — drop a photo of your Make in the comments!"
    )
    doc.add_paragraph("Print Profile 1 Name: Low-Tech Magnetic Quick-Swap - Zero Supports (PLA Tough)")
    doc.add_paragraph("Print Profile 1 Description: 6 single-color plates (~214g PLA Tough, 0.20mm Standard, 4 walls, 25% Gyroid, zero supports, zero AMS needed). Pause Plate 3 at 1.0mm for an easy pink pixel smile swap!")
    doc.add_paragraph("Print Profile 2 Name: 8-Inch LCD Electronic Edition - Zero Supports (PLA Tough)")
    doc.add_paragraph("Print Profile 2 Description: 8 single-color plates (~356g PLA Tough, 0.20mm Standard, 4 walls, 25% Gyroid, zero supports, fits 256x256mm plates). Built for the Innolux HJ080IA-01E 8-inch 4:3 IPS screen & Raspberry Pi Zero 2 W.")

    ans_path = MWR_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc.save(str(ans_path))
    print("Built Stage-1 MakerWorld Upload Answers DOCX:", ans_path)

    # Copy both audited .3mf profiles into MakerWorld_Ready/ so everything is in one flat upload folder
    for mf in sorted(THREEMF_DIR.glob("MW_312_*.3mf")):
        shutil.copy2(mf, MWR_DIR / mf.name)

    # Matching MODEL_LISTING.md in MW_312 root
    bom_md = "\n".join(
        ["| " + " | ".join(bom_rows[0]) + " |", "| :--- | :--- | :--- | :--- |"]
        + ["| " + " | ".join(r) + " |" for r in bom_rows[1:]]
    )
    plates_md = "\n".join(
        ["| " + " | ".join(plate_rows[0]) + " |", "| :--- | :--- | :--- |"]
        + ["| " + " | ".join(r) + " |" for r in plate_rows[1:]]
    )
    listing_md = f"""# MW_312 — {titles[0]}

Status: STAGE 1 COMPLETE (CAD, .3mf, 16-Face Pack, Build Guide & Web Bundle Ready) — MakerWorld Public Publish BLOCKED pending 4-5 real print photos (01_-05b_)
Title: {titles[0]}
Category: Props & Cosplays > Masks & Helmets
Tags: {', '.join(tags)}
License: Standard Digital File License (Handy-Only: No)
AIGC = NO
Exclusive = OFF (Also shared on cosplaydad3d.web.app)
Build Volume Fit: All 24 STLs fit <= 202.2 x 163.7 mm on standard 256 x 256 x 256 mm plates (0 supports, 0 brim).

## Bill of Materials (BOM — MakerWorld BOM Toggle: ON)

{bom_md}

Hardware: Low-Tech Edition uses 12x 6x3mm magnets, 6x 8x3mm magnets, M3/M4 screws & inserts, black eye mesh, and cardstock; 8-Inch LCD Edition adds Innolux HJ080IA-01E screen kit, Raspberry Pi Zero 2 W, Anker A1653 power bank, 22 AWG silicone wire, and switches.

## Pre-Packed Bambu Studio .3mf Print Settings (Synced 1:1 to Saved Overrides)

{plates_md}

## Included Documentation & Character Face Packs
1. `MakerWorld_Ready/12_DOC_Rina_Mask_Build_Guide_And_BOM.pdf` (Plain-English Illustrated Guide)
2. `MakerWorld_Ready/13_DOC_Rina_16_Faces_Printable_USLetter.pdf` (16-Page 300 DPI Exact 1:1 Cardstock Pack)
3. `MakerWorld_Ready/14_DOC_Rina_16_Faces_Editable.docx` (Editable Word 16-Face Pack)
4. `MakerWorld_Ready/15_DOC_Pi_Zero_2W_Python_Code.pdf` (Pure-ASCII Copy-Paste Pi Zero 2 W Switcher Code)
"""
    (MW_DIR / "MODEL_LISTING.md").write_text(listing_md, encoding="utf-8")
    print("Wrote MODEL_LISTING.md:", MW_DIR / "MODEL_LISTING.md")


def main():
    _copy_16_faces_pack()
    build_pure_ascii_python_code_pdf()
    build_plain_english_build_guide()
    build_makerworld_upload_answers_and_listing()


if __name__ == "__main__":
    main()
