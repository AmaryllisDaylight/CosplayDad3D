#!/usr/bin/env python3
"""
@CosplayDad3D — Illustrated PDF & DOCX Assembly Guide Generator for MW_302
===========================================================================
Generates publication-grade, matching `.pdf` (ReportLab) and `.docx` (python-docx)
Assembly & Fabrication Guides for:
  **MW_302 — Popoi (Secret of Mana) Cosplay Hair Feathers (Streamlined 2-Option Kit)**
    - Primary Build: Ultra-Light Hollow 3D-Printed Feathers (PLA Tough, 19.0 g/ea)
    - Optional Cosplayer Pro Build: 2 mm EVA Foam Sandwich Feathers (~9.0 g/ea, bump-proof)
    - Shared Under-Wig Headband: 2x Rear-Widened Crown Stabilizer (10.6 -> 21.2 mm, 0 supports)

Writes cleanly into:
  MW_302_Popoi_Secret_Of_Mana_Cosplay_Hair_Feathers/08_Build_Guide/
    - MW_302_Popoi_Hair_Feathers_Assembly_Guide.pdf
    - MW_302_Popoi_Hair_Feathers_Assembly_Guide.docx
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Sequence, Tuple

from PIL import Image as PILImage
from reportlab.lib import colors as rl_colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    Image as RLImage,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from cosplaydad.config import find_drive_root

# Studio Palette
HEX_NAVY = "#111827"
HEX_SLATE = "#1E293B"
HEX_MUTED = "#475569"
HEX_GOLD = "#E8B356"
HEX_POPOI = "#E04820"
HEX_LIGHT = "#F8FAFC"
HEX_BORDER = "#CBD5E1"
HEX_TIP_BG = "#FEF3C7"
HEX_TIP_BD = "#D97706"
HEX_OK_BG = "#ECFDF5"
HEX_OK_BD = "#10B981"

FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SEMI = r"C:\Windows\Fonts\seguisb.ttf"
_FONTS_DONE = False


def _reg_fonts() -> None:
    global _FONTS_DONE
    if _FONTS_DONE:
        return
    pdfmetrics.registerFont(TTFont("SegoeUI", FONT_REG))
    pdfmetrics.registerFont(TTFont("SegoeUI-Bold", FONT_BOLD))
    pdfmetrics.registerFont(TTFont("SegoeUI-Semi", FONT_SEMI))
    pdfmetrics.registerFontFamily("SegoeUI", normal="SegoeUI", bold="SegoeUI-Bold", italic="SegoeUI", boldItalic="SegoeUI-Bold")
    _FONTS_DONE = True


def _rl_img(path: Path, max_w_in: float, max_h_in: float) -> RLImage:
    with PILImage.open(path) as im:
        w, h = im.size
    aspect = w / max(1.0, h)
    tw = max_w_in * inch
    th = tw / aspect
    if th > max_h_in * inch:
        th = max_h_in * inch
        tw = th * aspect
    img = RLImage(str(path), width=tw, height=th)
    img.hAlign = "CENTER"
    return img


class StudioCanvas(rl_canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._pages: list = []

    def showPage(self):
        self._pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        n = len(self._pages)
        for idx, state in enumerate(self._pages, 1):
            self.__dict__.update(state)
            self._draw_chrome(idx, n)
            super().showPage()
        super().save()

    def _draw_chrome(self, page_no: int, total: int):
        w, h = letter
        # Top thin studio accent bar
        self.saveState()
        self.setFillColor(rl_colors.HexColor(HEX_NAVY))
        self.rect(0, h - 18, w, 18, stroke=0, fill=1)
        self.setFillColor(rl_colors.HexColor(HEX_GOLD))
        self.rect(0, h - 20.5, w, 2.5, stroke=0, fill=1)
        self.setFont("SegoeUI-Bold", 7.8)
        self.setFillColor(rl_colors.white)
        self.drawString(0.55 * inch, h - 12.5, "@CosplayDad3D  |  MW_302 — Popoi (Secret of Mana) Hair Feathers Assembly Guide")
        self.setFillColor(rl_colors.HexColor(HEX_GOLD))
        self.drawRightString(w - 0.55 * inch, h - 12.5, "Iconic 195 × 84 mm Popoi Plume Kit (R11)")

        # Footer
        self.setStrokeColor(rl_colors.HexColor(HEX_BORDER))
        self.setLineWidth(0.6)
        self.line(0.55 * inch, 0.48 * inch, w - 0.55 * inch, 0.48 * inch)
        self.setFont("SegoeUI", 7.8)
        self.setFillColor(rl_colors.HexColor(HEX_MUTED))
        self.drawString(0.55 * inch, 0.30 * inch, "Hollow 3D PLA Tough Primary Build  +  2 mm EVA Foam Sandwich Cosplayer Build  +  Under-Wig Mounting")
        self.drawRightString(w - 0.55 * inch, 0.30 * inch, f"Page {page_no} of {total}")
        self.restoreState()


def build_pdf_guide(out_pdf: Path, imgs: dict[str, Path]) -> None:
    _reg_fonts()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=letter,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.58 * inch,
        bottomMargin=0.62 * inch,
        title="MW_302 Popoi Hair Feathers Assembly Guide",
        author="@CosplayDad3D",
    )

    s_title = ParagraphStyle("Title", fontName="SegoeUI-Bold", fontSize=18, leading=22, textColor=rl_colors.white)
    s_sub = ParagraphStyle("Sub", fontName="SegoeUI", fontSize=9.5, leading=13, textColor=rl_colors.HexColor("#E2E8F0"))
    s_h1 = ParagraphStyle("H1", fontName="SegoeUI-Bold", fontSize=12.0, leading=15, textColor=rl_colors.HexColor(HEX_NAVY), spaceBefore=7, spaceAfter=3)
    s_h2 = ParagraphStyle("H2", fontName="SegoeUI-Bold", fontSize=10.2, leading=13, textColor=rl_colors.HexColor(HEX_POPOI), spaceBefore=6, spaceAfter=2.5)
    s_body = ParagraphStyle("Body", fontName="SegoeUI", fontSize=8.9, leading=12.4, textColor=rl_colors.HexColor(HEX_SLATE), spaceAfter=3.5)
    s_step = ParagraphStyle("Step", fontName="SegoeUI", fontSize=8.45, leading=11.3, textColor=rl_colors.HexColor(HEX_SLATE), leftIndent=10, spaceAfter=2.0)
    s_cap = ParagraphStyle("Cap", fontName="SegoeUI", fontSize=7.8, leading=10.0, textColor=rl_colors.HexColor(HEX_MUTED), alignment=TA_CENTER, spaceAfter=4)
    s_tbl_h = ParagraphStyle("TblH", fontName="SegoeUI-Bold", fontSize=8.3, leading=10.5, textColor=rl_colors.white)
    s_tbl_c = ParagraphStyle("TblC", fontName="SegoeUI", fontSize=8.2, leading=10.5, textColor=rl_colors.HexColor(HEX_SLATE))

    def _callout(title: str, body: str, bg_hex: str, bd_hex: str) -> Table:
        p = Paragraph(f"<b>{title}</b><br/>{body}", s_body)
        t = Table([[p]], colWidths=[7.4 * inch])
        t.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor(bg_hex)),
                ("LINEBEFORE", (0, 0), (0, -1), 3.5, rl_colors.HexColor(bd_hex)),
                ("BOX", (0, 0), (-1, -1), 0.5, rl_colors.HexColor(bd_hex)),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ])
        )
        return t

    story: list = []

    # Hero Banner
    banner = Table(
        [[Paragraph("MW_302 — Popoi (Secret of Mana) Hair Feathers", s_title)],
         [Paragraph("Complete Print, 2 mm EVA Foam Sandwich Fabrication & Under-Wig Assembly Guide  ·  160 mm × 50 mm Symmetrical Plumes", s_sub)]],
        colWidths=[7.4 * inch],
    )
    banner.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor(HEX_NAVY)),
            ("LINEBELOW", (0, -1), (-1, -1), 3.0, rl_colors.HexColor(HEX_POPOI)),
            ("LEFTPADDING", (0, 0), (-1, -1), 14),
            ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ("TOPPADDING", (0, 0), (-1, 0), 11),
            ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
        ])
    )
    story.append(banner)
    story.append(Spacer(1, 8))

    # Section 1: Kit Overview & Choosing Your Build
    story.append(Paragraph("1. Streamlined 2-Option Kit Overview (One Shared Under-Wig Headband)", s_h1))
    story.append(
        Paragraph(
            "Both feather builds clip interchangeably into the <b>exact same plain hidden under-wig headband</b> using wide, zero-wobble "
            "<b>16 × 8.4 mm</b> poka-yoke D-key blade sockets locked with a 16 mm snip of raw 1.75 mm filament (zero screws or magnets). "
            "Sized to Popoi's true iconic anime proportions (<b>195 mm arc × 84 mm wide</b> with a plump wig-flush base, forward-facing "
            "splay, cheeky outward tip flick, and 3 bold chevron bands) so the plumes never disappear under a puffy red wig.",
            s_body,
        )
    )

    kit_rows = [
        [Paragraph(h, s_tbl_h) for h in ("Bambu Plate", "Included Parts", "Filament & Settings", "Weight", "Best For")],
        [
            Paragraph("<b>Plate 1</b><br/>(Required)", s_tbl_c),
            Paragraph("1× Snug Spring Headband (138 mm inner, 2× rear crown + wide 16×8.4 mm sockets)", s_tbl_c),
            Paragraph("Matte Black or Dark Red <b>PLA Tough</b> · 0.16 mm · 4 walls · 20% gyroid · <b>0 supports, no brim</b>", s_tbl_c),
            Paragraph("34.8 g", s_tbl_c),
            Paragraph("Shared base for BOTH builds (snug elastic spring fit for 134–160+ mm heads)", s_tbl_c),
        ],
        [
            Paragraph("<b>Plate 2</b><br/>(Option A:<br/>3D-Printed)", s_tbl_c),
            Paragraph("2× Iconic Hollow 3D Plumes (Left + Right mirror pair, 0.50 mm 3-band V-grooves)", s_tbl_c),
            Paragraph("Matte White <b>PLA Tough</b> · 0.16 mm · 3 walls · 0% infill · 8 mm brim · build-plate tree supports", s_tbl_c),
            Paragraph("57.6 g / ea<br/>(150 g kit)", s_tbl_c),
            Paragraph("Fastest build — print, paint Pink/Yellow/Blue chevrons (or 4-color AMS), wear!", s_tbl_c),
        ],
        [
            Paragraph("<b>Plate 3</b><br/>(Option B:<br/>2 mm EVA)", s_tbl_c),
            Paragraph("2× 2 mm EVA Sandwich Cores (Left + Right, 6 windows) + 1× Curved 1:1 Stencil", s_tbl_c),
            Paragraph("Any <b>PLA Tough</b> · 0.16 mm · 3 walls · 25% gyroid · Cores: 8 mm brim + tree sup; Stencil: 0 sup", s_tbl_c),
            Paragraph("20.7 g / core<br/>(~81 g kit)", s_tbl_c),
            Paragraph("Ultra-soft, bump-proof, crowd-safe convention foam feathers (0% visible plastic)", s_tbl_c),
        ],
    ]
    t_kit = Table(kit_rows, colWidths=[0.85 * inch, 1.85 * inch, 2.05 * inch, 0.85 * inch, 1.80 * inch])
    t_kit.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor(HEX_NAVY)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor(HEX_LIGHT)]),
            ("GRID", (0, 0), (-1, -1), 0.45, rl_colors.HexColor(HEX_BORDER)),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(t_kit)
    story.append(Spacer(1, 8))

    if imgs.get("mannequin") and imgs["mannequin"].is_file():
        story.append(_rl_img(imgs["mannequin"], 7.2, 3.05))
        story.append(Paragraph("Figure 1: Verified 6-angle adult head mannequin fit showing iconic 195 × 84 mm forward-facing Popoi plumes, plump wig-flush bases, wide blade sockets & 3-band chevrons.", s_cap))

    story.append(PageBreak())

    # Page 2: Option B — 2 mm EVA Foam Sandwich Assembly (Primary Focus!)
    story.append(Paragraph("2. Option B: 2 mm EVA Foam Sandwich Fabrication (Step-by-Step)", s_h1))
    story.append(
        Paragraph(
            "This hybrid technique sandwiches the rigid 20.7 g 3D-printed arched core strictly <b>inside</b> two layers of 2 mm EVA foam. "
            "Because the core stops <b>8.5 mm inside the edges</b> and <b>18 mm shy of the tip</b>, the front and back foam skins glue permanently "
            "<b>foam-to-foam around the entire perimeter AND right through the 6 truss glue windows</b> — locking Popoi's exact flicked curve in place "
            "forever while leaving ultra-light, soft, convention-safe foam edges and zero visible plastic.",
            s_body,
        )
    )

    # BOM Table for EVA
    bom_rows = [
        [Paragraph(h, s_tbl_h) for h in ("Material / Tool", "Recommended Spec", "Notes")],
        [Paragraph("<b>EVA Foam</b>", s_tbl_c), Paragraph("2 mm High-Density Craft / Cosplay EVA (white or grey)", s_tbl_c), Paragraph("One 12×18\" sheet (or two 9×12\" sheets) cuts all 4 skins (2 Left + 2 Right)", s_tbl_c)],
        [Paragraph("<b>Adhesive</b>", s_tbl_c), Paragraph("Barge Cement or Weldwood Contact Cement (Original)", s_tbl_c), Paragraph("Creates an instant flexible foam-to-foam & foam-to-PLA bond", s_tbl_c)],
        [Paragraph("<b>Cutting & Shaping</b>", s_tbl_c), Paragraph("Fresh sharp utility / X-Acto blade + 220 & 400 grit sanding sponge", s_tbl_c), Paragraph("Optional: rotary tool (Dremel) with fine sanding drum for fast edge bevels", s_tbl_c)],
        [Paragraph("<b>Sealing & Paint</b>", s_tbl_c), Paragraph("Heat gun + Plasti Dip / Flexbond + Matte White + Pink / Yellow / Sky-Blue acrylic", s_tbl_c), Paragraph("Seal finished paint with matte acrylic clear spray", s_tbl_c)],
        [Paragraph("<b>Lock Pins</b>", s_tbl_c), Paragraph("2× 16 mm snips of standard 1.75 mm PLA filament", s_tbl_c), Paragraph("Zero screws or magnets required — slides straight through wide collar Ø2.15 mm bore", s_tbl_c)],
    ]
    t_bom = Table(bom_rows, colWidths=[1.3 * inch, 2.9 * inch, 3.2 * inch])
    t_bom.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor(HEX_NAVY)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor(HEX_LIGHT)]),
            ("GRID", (0, 0), (-1, -1), 0.45, rl_colors.HexColor(HEX_BORDER)),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ])
    )
    story.append(t_bom)
    story.append(Spacer(1, 4))

    if imgs.get("symmetry") and imgs["symmetry"].is_file():
        story.append(_rl_img(imgs["symmetry"], 7.2, 1.18))
        story.append(Paragraph("Figure 2: Single-plume Front & Side verification — curved geodesic profile wraps flat 2 mm EVA with zero wrinkles; wide integral 46 mm C2 root eliminates any skinny post.", s_cap))

    eva_steps = [
        ("Step 1 — Print & Prep Plate 3:",
         "Print <b>Plate 3</b> (Left & Right Sandwich Cores + 1× Reversible Curved 1:1 Tracing Stencil) in PLA Tough. Remove tree supports cleanly from the lower cheeks. Lightly scuff both flat faces of each core with 220-grit sandpaper and wipe with rubbing alcohol so contact cement grips tenaciously."),
        ("Step 2 — Trace & Cut 2 Left + 2 Right 2 mm EVA Skins:",
         "Lay the rigid 3D-printed <b>1:1 Tracing Stencil</b> (or the included 1:1 US Letter PDF — verify its 50 mm scale bar first!) onto 2 mm EVA foam. Trace <b>2 outlines face-up (Left)</b>, then <b>flip the stencil face-down and trace 2 mirror outlines (Right)</b>, marking the bottom centerline notch on each piece. Cut squarely at 90° with a freshly snapped utility blade."),
        ("Step 3 — Dry-Fit Before Glue:",
         "Hold one foam skin against the curved front face of its matching Left or Right core, aligning the bottom centerline tick right above the flat wide collar shoulder. Confirm that ~8.5 mm of foam extends evenly past both rails and ~18 mm past the flicked tip with zero wrinkling."),
        ("Step 4 — Contact-Cement the Front & Back Skins (The 6-Window Weld!):",
         "Brush a thin, even layer of contact cement across the inside of <b>two matching foam skins</b> (1 front + 1 back) AND both faces of <b>one 3D-printed core</b> (keep glue off the wide D-key blade tenon!). Wait 3–5 minutes until tacky-dry. Press the <b>Front Skin</b> smoothly from root to tip, then align the <b>Back Skin</b> and <b>press firmly through all 6 truss windows AND around the entire 8.5 mm outer rim & 18 mm tip</b> so both EVA layers weld permanently foam-to-foam. Repeat for the mirror feather."),
        ("Step 5 — Trim Root Seam & Sand Pillowy Bevel Edges:",
         "Trim the bottom foam neatly flush around the wide 46 mm integral root shoulder so the flat collar seat stays clear. Use 220 → 400 grit sandpaper (or a Dremel fine sanding drum at low RPM) to round off the perimeter seam into a lush, pillowy anime feather edge."),
        ("Step 6 — Heat-Seal, Prime & Paint the 3 Iconic Popoi Chevrons:",
         "Pass a heat gun briskly over both sides to seal foam pores. Apply 2–3 thin coats of flexible primer (Plasti Dip or Flexbond), then base-coat <b>Matte White</b>. Lay the <b>1:1 Stencil</b> over each dried feather (flipping for the mirror side), trace through the <b>3 pierced V-chevron slots</b>, paint <b>Coral-Pink (#E85A6B) → Golden Yellow (#F2C94C) → Sky-Blue (#38AEE0)</b> (leaving the flicked tip white!), and finish with matte clear coat."),
    ]
    for lead, txt in eva_steps:
        story.append(Paragraph(f"<b>{lead}</b> {txt}", s_step))

    story.append(Spacer(1, 4))
    story.append(
        _callout(
            "Pro Tip — Ultra-Clean Foam Seam:",
            "Before rolling the Back Skin onto the core, pinch the outer 8.5 mm foam edges together around the perimeter first, then press into the 6 windows with the rounded end of a Sharpie cap. Any tiny seam line disappears completely after 30 seconds with a 400-grit sanding sponge + Plasti Dip!",
            HEX_TIP_BG,
            HEX_TIP_BD,
        )
    )

    story.append(PageBreak())

    # Page 3: Option A (Hollow 3D) + Under-Wig Mounting + Build-Plate Audit
    story.append(Paragraph("3. Option A: Quick Hollow 3D-Printed Build (PLA Tough)", s_h1))
    hollow_steps = [
        ("Step 1 — Print Plate 2 in Matte White PLA Tough:",
         "Use the pre-configured <b>.3mf</b> profile (0.16 mm layers, 3 walls, 0% sparse infill, 8 mm brim, build-plate-only tree supports). The 1.38 mm hollow monocoque walls save 67% weight versus solid, keeping each giant 195 × 84 mm plume at just <b>57.6 g</b>."),
        ("Step 2 — Remove Supports & Paint 3 Rainbow Chevrons:",
         "Snap off the build-plate tree supports from the lower hidden base cheeks. Each plume features razor-crisp boolean-carved <b>0.50 mm V-groove boundaries</b> on both front and back faces for Popoi's 3 iconic bands — brush <b>Coral-Pink, Golden Yellow, and Sky-Blue</b> acrylic straight up to the grooves with zero tape bleed, or use Bambu Studio's <b>Paint Bucket (Smart Fill)</b> for effortless 4-color AMS printing!"),
    ]
    for lead, txt in hollow_steps:
        story.append(Paragraph(f"<b>{lead}</b> {txt}", s_step))

    story.append(Paragraph("4. Under-Wig Mounting & Zero-Hardware Lock-Pin Assembly (Both Builds)", s_h1))
    mount_steps = [
        ("Step 1 — Orient the 2× Rear-Widened Crown Toward the BACK of the Head:",
         "Look at the headband profile: the flat bed-side (<b>10.6 mm</b>) faces <b>FORWARD</b> toward your forehead, while the smoothly widened <b>21.2 mm</b> crown bridge faces <b>BACKWARD</b> over the crown to neutralize feather torque while behind-ear tips stay slim (10.6 mm)."),
        ("Step 2 — Route the Low-Profile Wide Collars Through Your Red Wig:",
         "Put the Matte Black/Dark Red headband on first under your wig cap (or weave it inside the wig lining), then part the red wig curls around the two low-profile wide crown collars (±40°) so the hair completely conceals the headband and collars."),
        ("Step 3 — Drop In Left & Right Plumes & Lock With 1.75 mm Filament:",
         "Match Left and Right plumes so the playful tips flick <b>OUTWARD</b> (flat D-key chamfer always faces <b>FORWARD</b> — impossible to insert backward). Slide the wide 15.6 × 8.0 mm blade tenon fully into the collar until the plump white base nests flush against the hair, then push a <b>16 mm snip of raw 1.75 mm PLA filament</b> through the Ø2.15 mm cross-bore to lock it tight. Pull the pins anytime for flat travel!"),
    ]
    for lead, txt in mount_steps:
        story.append(Paragraph(f"<b>{lead}</b> {txt}", s_step))

    story.append(Spacer(1, 4))
    story.append(
        _callout(
            "Cosplay Convention Security Tip (Heavy Long Wigs):",
            "Because the snug spring headband (138 mm resting width, 114 mm behind-ear tips, supple 2.6 mm PLA Tough legs) hugs behind your ears with rounded inner grip teeth and spreads load across the 21.2 mm rear crown pad, it stays put naturally. For high-energy posing or windy outdoor shoots, slide 2 black bobby pins over the headband legs right behind the ears into your wig cap!",
            HEX_OK_BG,
            HEX_OK_BD,
        )
    )
    story.append(Spacer(1, 5))

    if imgs.get("plate_audit") and imgs["plate_audit"].is_file():
        story.append(
            KeepTogether([
                _rl_img(imgs["plate_audit"], 6.3, 3.55),
                Paragraph("Figure 3: Verified 3-plate Bambu Studio layout (0 failures) — Plate 1 Headband (0 sup), Plate 2 Hollow 3D Feathers, Plate 3 2 mm EVA Sandwich Cores + 1:1 Stencil.", s_cap),
            ])
        )

    doc.build(story, canvasmaker=StudioCanvas)
    print(f"Saved PDF assembly guide: {out_pdf}")


# ---------------------------------------------------------------------------
# Matching Editable Word Document (`.docx`)
# ---------------------------------------------------------------------------

def _set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color.lstrip("#")}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m_name, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m_name}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def build_docx_guide(out_docx: Path, imgs: dict[str, Path]) -> None:
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()

    for sec in doc.sections:
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)
        # Header & Footer
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hdr.add_run("@CosplayDad3D  |  MW_302 Popoi Hair Feathers Assembly Guide (R11)")
        hr.font.name = "Segoe UI"
        hr.font.size = Pt(8.5)
        hr.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr = ftr.add_run("Streamlined 2-Option Kit: Ultra-Light Hollow 3D PLA Tough  +  2 mm EVA Foam Sandwich")
        fr.font.name = "Segoe UI"
        fr.font.size = Pt(8.5)
        fr.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10)
    normal.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    # Hero Title Banner Table
    btbl = doc.add_table(rows=1, cols=1)
    btbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    bcell = btbl.cell(0, 0)
    _set_cell_bg(bcell, HEX_NAVY)
    _set_cell_margins(bcell, top=160, bottom=160, left=180, right=180)
    bp = bcell.paragraphs[0]
    r1 = bp.add_run("MW_302 — Popoi (Secret of Mana) Cosplay Hair Feathers\n")
    r1.bold = True
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(16)
    r1.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    r2 = bp.add_run("Print, 2 mm EVA Foam Sandwich Fabrication & Under-Wig Assembly Guide  ·  160 × 50 mm Symmetrical Plumes")
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(9.5)
    r2.font.color.rgb = RGBColor(0xE8, 0xB3, 0x56)

    def _add_h1(text: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(11)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        run.bold = True
        run.font.name = "Segoe UI"
        run.font.size = Pt(13)
        run.font.color.rgb = RGBColor(0x11, 0x18, 0x27)

    def _add_step(lead: str, body: str):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.18)
        p.paragraph_format.space_after = Pt(4)
        rl = p.add_run(lead + " ")
        rl.bold = True
        rl.font.name = "Segoe UI"
        rl.font.size = Pt(9.5)
        rl.font.color.rgb = RGBColor(0xE0, 0x48, 0x20)
        rb = p.add_run(body)
        rb.font.name = "Segoe UI"
        rb.font.size = Pt(9.5)

    def _add_callout(title: str, body: str, bg: str):
        ct = doc.add_table(rows=1, cols=1)
        ct.alignment = WD_TABLE_ALIGNMENT.CENTER
        cc = ct.cell(0, 0)
        _set_cell_bg(cc, bg)
        _set_cell_margins(cc, top=100, bottom=100, left=150, right=150)
        p = cc.paragraphs[0]
        r_t = p.add_run(title + "\n")
        r_t.bold = True
        r_t.font.name = "Segoe UI"
        r_t.font.size = Pt(9.5)
        r_b = p.add_run(body)
        r_b.font.name = "Segoe UI"
        r_b.font.size = Pt(9.2)
        doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def _add_table(headers: Sequence[str], rows: Sequence[Sequence[str]]):
        tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.style = "Table Grid"
        for j, h in enumerate(headers):
            c = tbl.cell(0, j)
            _set_cell_bg(c, HEX_NAVY)
            _set_cell_margins(c, top=80, bottom=80, left=90, right=90)
            p = c.paragraphs[0]
            r = p.add_run(h)
            r.bold = True
            r.font.name = "Segoe UI"
            r.font.size = Pt(8.8)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for i, row in enumerate(rows, 1):
            bg = "#FFFFFF" if i % 2 == 1 else HEX_LIGHT
            for j, val in enumerate(row):
                c = tbl.cell(i, j)
                _set_cell_bg(c, bg)
                _set_cell_margins(c, top=70, bottom=70, left=90, right=90)
                p = c.paragraphs[0]
                r = p.add_run(val)
                r.font.name = "Segoe UI"
                r.font.size = Pt(8.6)
                if j == 0:
                    r.bold = True

    def _add_img(path: Path, width_in: float, caption: str):
        if not path or not path.is_file():
            return
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(str(path), width=Inches(width_in))
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_after = Pt(6)
        rc = pc.add_run(caption)
        rc.italic = True
        rc.font.name = "Segoe UI"
        rc.font.size = Pt(8.3)
        rc.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    # Section 1
    _add_h1("1. Streamlined 2-Option Kit Overview (Shared Hidden Under-Wig Headband)")
    doc.add_paragraph(
        "Both feather builds mount interchangeably onto the exact same plain hidden under-wig headband using wide, zero-wobble "
        "16 × 8.4 mm poka-yoke D-key blade sockets locked with a 16 mm snip of raw 1.75 mm filament (zero screws or magnets). "
        "Sized to Popoi's iconic 195 × 84 mm forward-facing anime proportions with a plump wig-flush base and cheeky outward tip flick."
    )
    _add_table(
        ["Bambu Plate", "Included Parts", "Recommended Filament & Settings", "Weight", "Best For"],
        [
            ["Plate 1 (Required)", "1× Snug Spring Headband (138 mm inner, 2× rear crown + wide 16×8.4 mm sockets)", "Matte Black / Dark Red PLA Tough · 0.16 mm · 4 walls · 20% gyroid · 0 supports, no brim", "34.8 g", "Shared snug elastic spring base for BOTH builds (134–160+ mm heads)"],
            ["Plate 2 (Option A)", "2× Iconic Hollow 3D Plumes (Left + Right mirror pair, 0.50 mm 3-band V-grooves)", "Matte White PLA Tough · 0.16 mm · 3 walls · 0% infill · 8 mm brim · build-plate tree sup", "57.6 g / ea (150 g kit)", "Fastest print-and-wear build (hand-paint or 4-color AMS)"],
            ["Plate 3 (Option B)", "2× 2 mm EVA Sandwich Cores (Left + Right, 6 windows) + 1× Curved 1:1 Stencil", "Any PLA Tough · 0.16 mm · 3 walls · 25% gyroid · Cores: 8 mm brim + tree sup; Stencil: 0 sup", "20.7 g / core (~81 g kit)", "Ultra-light, soft, bump-proof convention EVA foam plumes"],
        ],
    )
    _add_img(imgs.get("mannequin"), 6.4, "Figure 1: Verified 6-angle adult head mannequin fit showing iconic 195 × 84 mm forward-facing Popoi plumes, plump wig-flush bases, wide blade sockets & 3-band chevrons.")

    doc.add_page_break()

    # Section 2: EVA Foam Assembly
    _add_h1("2. Option B: 2 mm EVA Foam Sandwich Fabrication (Step-by-Step)")
    doc.add_paragraph(
        "This hybrid method sandwiches the rigid 20.7 g 3D-printed arched core completely inside two sheets of 2 mm EVA foam. "
        "Because the core stops 8.5 mm inside the edges and 18 mm shy of the tip, the front and back foam skins weld permanently "
        "foam-to-foam around the entire perimeter AND right through the 6 truss glue windows — locking Popoi's exact flicked curve "
        "in place forever with soft, bump-proof edges and zero visible plastic."
    )
    _add_table(
        ["Material / Tool", "Recommended Specification", "Notes"],
        [
            ["EVA Foam", "2 mm High-Density Craft / Cosplay EVA (white or grey)", "One 12×18\" sheet (or two 9×12\" sheets) cuts all 4 skins (2 Left + 2 Right)"],
            ["Contact Cement", "Barge Cement or Weldwood Original Contact Cement", "Creates a permanent flexible foam-to-foam & foam-to-PLA bond"],
            ["Cutting & Sanding", "Fresh utility / X-Acto blade + 220 & 400 grit sanding sponge", "Optional Dremel fine sanding drum speeds up edge beveling"],
            ["Seal, Prime & Paint", "Heat gun + Plasti Dip / Flexbond + Matte White + Pink / Yellow / Sky-Blue", "Finish with matte acrylic clear spray"],
            ["Lock Pins", "2× 16 mm snips of standard 1.75 mm PLA filament", "Slides directly through wide collar Ø2.15 mm bore (zero hardware)"],
        ],
    )
    _add_img(imgs.get("symmetry"), 6.6, "Figure 2: Single-plume Front & Side verification — curved geodesic profile wraps flat 2 mm EVA with zero wrinkles; wide integral 46 mm C2 root eliminates any skinny post.")

    for lead, body in [
        ("Step 1 — Print & Prep Plate 3:", "Print Plate 3 (Left & Right Sandwich Cores + 1× Reversible Curved 1:1 Stencil) in PLA Tough. Remove tree supports cleanly from the lower cheeks. Lightly scuff both flat faces of each core with 220-grit sandpaper and wipe clean with rubbing alcohol."),
        ("Step 2 — Trace & Cut 2 Left + 2 Right 2 mm EVA Skins:", "Lay the rigid 3D-printed 1:1 Tracing Stencil (or the companion 1:1 US Letter PDF after checking its 50 mm scale bar) on 2 mm EVA foam. Trace 2 outlines face-up (Left), flip the stencil face-down to trace 2 mirror outlines (Right), and mark the bottom centerline notch. Cut cleanly at 90° with a fresh sharp blade."),
        ("Step 3 — Dry-Fit Before Applying Cement:", "Hold one foam skin over the curved front face of its matching Left or Right core, aligning the bottom notch right above the wide collar landing shoulder. Verify ~8.5 mm of foam extends past both rails and ~18 mm past the tip with zero wrinkling."),
        ("Step 4 — Contact-Cement Sandwich & 6-Window Weld:", "Brush a thin, even layer of contact cement onto the inside of two matching foam skins AND both faces of one core (keep cement off the wide D-key blade tenon!). Wait 3–5 minutes until tacky-dry. Roll the Front Skin smoothly from root to tip, then align the Back Skin and press firmly right through all 6 truss windows AND all around the 8.5 mm outer rim & 18 mm tip so both EVA layers weld foam-to-foam. Repeat for the mirror feather."),
        ("Step 5 — Trim Root Seam & Sand Pillowy Bevel Edges:", "Trim any tiny excess foam cleanly around the wide 46 mm integral root shoulder so the flat collar seat stays exposed. Gently round off the outer foam seam with 220 → 400 grit sandpaper (or low-RPM sanding drum) into a smooth pillowed anime feather edge."),
        ("Step 6 — Heat-Seal, Prime & Paint 3 Iconic Popoi Chevrons:", "Pass a heat gun briskly over both sides to close foam pores. Apply 2–3 thin coats of flexible primer (Plasti Dip / Flexbond), then base-coat Matte White. Lay the 1:1 Stencil over each dried feather (flipping for the mirror side), trace through the 3 pierced V-chevron slots, paint Coral-Pink (#E85A6B), Golden Yellow (#F2C94C), and Sky-Blue (#38AEE0), leave the flicked tip white, and seal with matte clear coat."),
    ]:
        _add_step(lead, body)

    _add_callout(
        "Pro Tip — Seamless Edges Every Time:",
        "Pinch the 8.5 mm outer foam rim shut first, then press firmly inside all 6 glue windows with the rounded cap of a Sharpie. Thirty seconds with a 400-grit sanding sponge + Plasti Dip erases the foam seam completely.",
        HEX_TIP_BG,
    )

    doc.add_page_break()

    # Section 3 & 4
    _add_h1("3. Option A: Quick Hollow 3D-Printed Build (PLA Tough)")
    _add_step("Step 1 — Print Plate 2 in Matte White PLA Tough:", "Use the pre-configured .3mf profile (0.16 mm layers, 3 walls, 0% infill, 8 mm brim, build-plate-only tree supports). The 1.38 mm hollow walls save 67% weight vs solid, keeping each giant 195 × 84 mm plume at 57.6 g.")
    _add_step("Step 2 — Clean Supports & Paint 3 Chevrons:", "Snap off the lower base tree supports. Paint Coral-Pink, Golden Yellow, and Sky-Blue acrylic straight up to the razor-crisp boolean-carved 0.50 mm V-groove boundaries (both faces!) with zero tape bleed, or use Bambu Studio's Smart Fill Paint Bucket for 4-color AMS.")

    _add_h1("4. Under-Wig Mounting & Filament Lock-Pin Assembly (Both Builds)")
    _add_step("Step 1 — Orient the 2× Wider Crown Toward the BACK of the Head:", "The flat bed-side (10.6 mm) faces FORWARD toward your forehead; the smoothly widened 21.2 mm crown pad extends BACKWARD over the crown to neutralize torque while keeping behind-ear tips slim (10.6 mm).")
    _add_step("Step 2 — Weave Wide Collars Through Your Red Wig:", "Put the hidden headband on under your wig cap or weave the two low-profile wide crown collars (±40°) cleanly through small partings in your red wig curls so the band and collars disappear completely.")
    _add_step("Step 3 — Lock With 1.75 mm Filament Pins:", "Match Left & Right plumes so the tips flick OUTWARD (flat D-key chamfer always faces FORWARD). Slide the wide 15.6 × 8.0 mm blade tenon fully into the collar and push a 16 mm snip of raw 1.75 mm filament through the Ø2.15 mm cross-bore to lock tight. Pull the pins anytime for flat travel!")

    _add_callout(
        "All-Day Convention Security Tip:",
        "For active posing or windy outdoor shoots under a heavy long wig, slide two black bobby pins over the slim headband legs just behind your ears into your wig cap.",
        HEX_OK_BG,
    )
    _add_img(imgs.get("plate_audit"), 6.1, "Figure 3: Verified 3-plate Bambu Studio build-plate layout (0 failures) — Plate 1 Headband (0 sup), Plate 2 Hollow 3D Feathers, Plate 3 2 mm EVA Sandwich Kit.")

    doc.save(str(out_docx))
    print(f"Saved DOCX assembly guide: {out_docx}")


def main() -> None:
    drive = find_drive_root()
    mw_dir = drive / "04_MakerWorld_Models" / "MW_302_Popoi_Secret_Of_Mana_Cosplay_Hair_Feathers"
    guide_dir = mw_dir / "08_Build_Guide"
    guide_dir.mkdir(parents=True, exist_ok=True)

    imgs = {
        "mannequin": mw_dir / "01_4Pose_Turnarounds" / "MW_302_Mannequin_Fit_6Angle_R11.jpg",
        "symmetry": mw_dir / "01_4Pose_Turnarounds" / "MW_302_Symmetry_Check_R11.jpg",
        "plate_audit": mw_dir / "06_Bambu_3MF_Profile" / "MW_302_Popoi_Hair_Feathers_Complete_Kit_Bambu_P2S_PlateAudit_3D.jpg",
    }
    build_pdf_guide(guide_dir / "MW_302_Popoi_Hair_Feathers_Assembly_Guide.pdf", imgs)
    build_docx_guide(guide_dir / "MW_302_Popoi_Hair_Feathers_Assembly_Guide.docx", imgs)


if __name__ == "__main__":
    main()
