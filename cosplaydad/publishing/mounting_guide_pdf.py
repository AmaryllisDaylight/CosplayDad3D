#!/usr/bin/env python3
r"""
@CosplayDad3D — 2-Page Printable Universal Cosplay Mounting & Finishing Guide PDF
=================================================================================
Builds a crisp, 2-page US Letter ReportLab workbench reference sheet matching the
visual design language of `build_makerworld_primed.py` (Charcoal Navy `#111827`,
Ember Gold `#E8B356`, MakerWorld Emerald `#14CA76`, Segoe UI typography, and
crisp vector ReportLab schematics).

Default Output:
  G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\00_Portfolio_Showcases\00_UNIVERSAL_COSPLAY_MOUNTING_GUIDE.pdf

Strict Safety Guardrails:
  - Never touches `MW_01`–`MW_117` or `00_SPECIALTY_*` files.
  - Zero binary files written inside `c:\P\CosplayDad3D`.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors as rl_colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from path_config import find_drive_root  # noqa: E402


# ---------------------------------------------------------------------------
# Fonts & Palette (Exact Match to `build_makerworld_primed.py`)
# ---------------------------------------------------------------------------

FONT_SEGOE = r"C:\Windows\Fonts\segoeui.ttf"
FONT_SEGOE_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SEGOE_SEMI = r"C:\Windows\Fonts\seguisb.ttf"
FONT_CONSOLA = r"C:\Windows\Fonts\consola.ttf"

HEX_NAVY = "#111827"
HEX_SLATE_DARK = "#0F172A"
HEX_NAVY_MID = "#1E3A5F"
HEX_BODY = "#1E293B"
HEX_MUTED = "#475569"
HEX_GOLD = "#E8B356"
HEX_GOLD_BRIGHT = "#F6CE7E"
HEX_EMERALD = "#14CA76"
HEX_BORDER = "#CBD5E1"
HEX_ROW_ALT = "#F8FAFC"

_FONTS_REGISTERED = False


def register_fonts() -> None:
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    pdfmetrics.registerFont(TTFont("SegoeUI", FONT_SEGOE))
    pdfmetrics.registerFont(TTFont("SegoeUI-Bold", FONT_SEGOE_BOLD))
    pdfmetrics.registerFont(TTFont("SegoeUI-Semi", FONT_SEGOE_SEMI))
    pdfmetrics.registerFont(TTFont("Consola", FONT_CONSOLA))
    pdfmetrics.registerFontFamily(
        "SegoeUI",
        normal="SegoeUI",
        bold="SegoeUI-Bold",
        italic="SegoeUI",
        boldItalic="SegoeUI-Bold",
    )
    _FONTS_REGISTERED = True


def assert_safe_output_path(path: Path) -> None:
    resolved = path.resolve()
    if resolved.name.upper().startswith("00_SPECIALTY_"):
        raise PermissionError(f"SAFETY GUARD: Refusing write to Track 8 file: {resolved}")
    for part in resolved.parts:
        if re.match(r"^MW_\d+", part, re.IGNORECASE):
            raise PermissionError(f"SAFETY GUARD: Refusing write inside model folder '{part}': {resolved}")


class WorkbenchNumberedCanvas(rl_canvas.Canvas):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(num_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages: int) -> None:
        w, h = letter
        self.saveState()
        if self._pageNumber > 1:
            self.setFillColor(rl_colors.HexColor(HEX_NAVY))
            self.rect(0, h - 0.46 * inch, w, 0.46 * inch, stroke=0, fill=1)
            self.setFillColor(rl_colors.HexColor(HEX_GOLD))
            self.rect(0, h - 0.485 * inch, w, 0.025 * inch, stroke=0, fill=1)
            self.setFont("SegoeUI-Bold", 8.4)
            self.setFillColor(rl_colors.HexColor("#F8FAFC"))
            self.drawString(
                0.50 * inch,
                h - 0.30 * inch,
                "@COSPLAYDAD3D  •  UNIVERSAL COSPLAY HARDWARE, MOUNTING & FINISHING BENCH SHEET",
            )
            self.setFont("SegoeUI-Semi", 8.2)
            self.setFillColor(rl_colors.HexColor(HEX_GOLD))
            self.drawRightString(w - 0.50 * inch, h - 0.30 * inch, "cosplaydad3d.web.app/guide.html")

        self.setStrokeColor(rl_colors.HexColor(HEX_BORDER))
        self.setLineWidth(0.6)
        self.line(0.50 * inch, 0.44 * inch, w - 0.50 * inch, 0.44 * inch)
        self.setFont("SegoeUI", 7.4)
        self.setFillColor(rl_colors.HexColor("#64748B"))
        self.drawString(
            0.50 * inch,
            0.29 * inch,
            "@CosplayDad3D  •  Universal Cosplay Mounting Guide  •  100% Parametric FDM (Zero Tripo 3D)  •  cosplaydad3d.web.app/accessories.html",
        )
        self.setFont("SegoeUI-Bold", 7.8)
        self.setFillColor(rl_colors.HexColor("#334155"))
        self.drawRightString(w - 0.50 * inch, 0.29 * inch, f"Page {self._pageNumber} of {total_pages}")
        self.restoreState()


# ---------------------------------------------------------------------------
# Crisp Vector Technical Schematics (ReportLab Drawings)
# ---------------------------------------------------------------------------

def draw_page1_schematic(width_pt: float) -> Drawing:
    """Side-by-side vector schematic: (A) Magnetic Fabric Sandwich + (B) 25-32mm Bar Pin Mechanical Bond."""
    h = 136.0
    d = Drawing(width_pt, h)
    half = (width_pt - 10.0) / 2.0

    # --- Panel A: Magnetic Fabric Sandwiching ---
    d.add(Rect(0, 0, half, h, rx=6, ry=6, fillColor=rl_colors.HexColor("#0F172A"), strokeColor=rl_colors.HexColor("#334155"), strokeWidth=0.9))
    d.add(String(half / 2, h - 14, "A. ZERO-HOLE MAGNETIC FABRIC SANDWICH", fontName="SegoeUI-Bold", fontSize=7.6, fillColor=rl_colors.HexColor("#F6CE7E"), textAnchor="middle"))

    cx = half / 2.0
    # PLA Brooch with recessed rear pocket
    brooch_pts = [
        cx - 88, 108, cx + 88, 108,
        cx + 96, 96, cx + 96, 72,
        cx + 50, 72, cx + 50, 87,
        cx - 50, 87, cx - 50, 72,
        cx - 96, 72, cx - 96, 96,
    ]
    d.add(Polygon(brooch_pts, fillColor=rl_colors.HexColor("#E8B356"), strokeColor=rl_colors.HexColor("#FEF3C7"), strokeWidth=0.8))
    d.add(String(cx, 95, "3D PRINTED PLA BROOCH (FRONT UP)", fontName="SegoeUI-Bold", fontSize=6.7, fillColor=rl_colors.HexColor("#160C02"), textAnchor="middle"))

    # Glue strip + Seated N52 Magnet #1
    d.add(Rect(cx - 48, 83, 96, 4, fillColor=rl_colors.HexColor("#38BDF8"), strokeWidth=0))
    d.add(Rect(cx - 47, 71, 94, 12, rx=1.5, ry=1.5, fillColor=rl_colors.HexColor("#CBD5E1"), strokeColor=rl_colors.HexColor("#F8FAFC"), strokeWidth=0.7))
    d.add(String(cx, 74.5, "N52 #1 (N) Ø6 / Ø8×2", fontName="SegoeUI-Bold", fontSize=6.0, fillColor=rl_colors.HexColor("#0F172A"), textAnchor="middle"))

    # Fabric layer (zero holes!)
    d.add(Rect(20, 46, half - 40, 14, rx=3, ry=3, fillColor=rl_colors.HexColor("#1D4ED8"), strokeColor=rl_colors.HexColor("#60A5FA"), strokeWidth=0.8))
    d.add(String(cx, 50.5, "SATIN / PLEATHER FABRIC (ZERO PIN HOLES)", fontName="SegoeUI-Bold", fontSize=6.2, fillColor=rl_colors.white, textAnchor="middle"))

    # Flux arrows
    for ax in (cx - 22, cx + 22):
        d.add(Line(ax, 70, ax, 61, strokeColor=rl_colors.HexColor("#14CA76"), strokeWidth=1.2))
        d.add(Line(ax, 35, ax, 45, strokeColor=rl_colors.HexColor("#14CA76"), strokeWidth=1.2))

    # Backing magnet #2
    d.add(Rect(cx - 47, 23, 94, 12, rx=1.5, ry=1.5, fillColor=rl_colors.HexColor("#CBD5E1"), strokeColor=rl_colors.HexColor("#14CA76"), strokeWidth=1.0))
    d.add(String(cx, 26.5, "BACKING N52 #2 (S) INSIDE", fontName="SegoeUI-Bold", fontSize=5.8, fillColor=rl_colors.HexColor("#0F172A"), textAnchor="middle"))

    d.add(String(cx, 8.5, "Pocket Ø6.2 / Ø8.2mm • Dot stack polarity w/ Sharpie first!", fontName="SegoeUI-Semi", fontSize=6.2, fillColor=rl_colors.HexColor("#7DD3FC"), textAnchor="middle"))

    # --- Panel B: 25-32mm Locking Bar Pin Mechanical Bond ---
    x0 = half + 10.0
    cx2 = x0 + half / 2.0
    d.add(Rect(x0, 0, half, h, rx=6, ry=6, fillColor=rl_colors.HexColor("#0F172A"), strokeColor=rl_colors.HexColor("#334155"), strokeWidth=0.9))
    d.add(String(cx2, h - 14, "B. 25–32mm BAR PIN MECHANICAL RIVET BOND", fontName="SegoeUI-Bold", fontSize=7.6, fillColor=rl_colors.HexColor("#F6CE7E"), textAnchor="middle"))

    # Rear of PLA badge
    d.add(Rect(x0 + 28, 36, half - 56, 74, rx=9, ry=9, fillColor=rl_colors.HexColor("#1E293B"), strokeColor=rl_colors.HexColor("#E8B356"), strokeWidth=1.1))
    d.add(String(cx2, 99, "REAR PLA BAY — SCUFF BOTH SIDES W/ 220-GRIT", fontName="SegoeUI-Semi", fontSize=5.9, fillColor=rl_colors.HexColor("#94A3B8"), textAnchor="middle"))
    # Recessed pin channel
    d.add(Rect(cx2 - 74, 54, 148, 36, rx=5, ry=5, fillColor=rl_colors.HexColor("#0B1222"), strokeColor=rl_colors.HexColor("#38BDF8"), strokeWidth=0.9))
    # E6000 / CA Fillet bed
    d.add(Rect(cx2 - 64, 61, 128, 22, rx=4, ry=4, fillColor=rl_colors.HexColor("#0284C7"), strokeColor=rl_colors.HexColor("#7DD3FC"), strokeWidth=0.6))
    # Metal bar pin
    d.add(Rect(cx2 - 58, 65, 116, 14, rx=2.5, ry=2.5, fillColor=rl_colors.HexColor("#E2E8F0"), strokeColor=rl_colors.white, strokeWidth=0.7))
    # Mushroom glue rivet holes
    d.add(Circle(cx2 - 30, 72, 3.8, fillColor=rl_colors.HexColor("#38BDF8"), strokeColor=rl_colors.HexColor("#0F172A"), strokeWidth=0.8))
    d.add(Circle(cx2 + 30, 72, 3.8, fillColor=rl_colors.HexColor("#38BDF8"), strokeColor=rl_colors.HexColor("#0F172A"), strokeWidth=0.8))
    # Pin needle + rotary safety clasp
    d.add(Line(cx2 - 48, 72, cx2 + 46, 72, strokeColor=rl_colors.HexColor("#1E293B"), strokeWidth=1.8))
    d.add(Circle(cx2 + 48, 72, 4.8, fillColor=rl_colors.HexColor("#94A3B8"), strokeColor=rl_colors.HexColor("#0F172A"), strokeWidth=0.9))

    d.add(String(cx2, 22, "Squeeze E6000 or Gel CA + Baking Soda through 2 holes = rivet!", fontName="SegoeUI-Semi", fontSize=6.2, fillColor=rl_colors.HexColor("#7DD3FC"), textAnchor="middle"))
    d.add(String(cx2, 8.5, "Mount horizontally 1/3 down from top edge (prevents forward flop)", fontName="SegoeUI-Semi", fontSize=6.2, fillColor=rl_colors.HexColor("#6EE7B7"), textAnchor="middle"))

    return d


def draw_page2_schematic(width_pt: float) -> Drawing:
    """Side-by-side vector schematic: (C) Invisible Floating Halo Rig + (D) 60°C Warm-Water PLA Heat-Forming."""
    h = 132.0
    d = Drawing(width_pt, h)
    half = (width_pt - 10.0) / 2.0

    # --- Panel C: Invisible Floating Halo Rig ---
    d.add(Rect(0, 0, half, h, rx=6, ry=6, fillColor=rl_colors.HexColor("#0F172A"), strokeColor=rl_colors.HexColor("#334155"), strokeWidth=0.9))
    d.add(String(half / 2, h - 14, "C. INVISIBLE WIG-SAFE FLOATING HALO RIG", fontName="SegoeUI-Bold", fontSize=7.6, fillColor=rl_colors.HexColor("#7DD3FC"), textAnchor="middle"))

    # Head/wig profile silhouette
    d.add(Circle(72, 48, 30, fillColor=rl_colors.HexColor("#1E293B"), strokeColor=rl_colors.HexColor("#475569"), strokeWidth=1.0))
    d.add(String(72, 44, "WIG +", fontName="SegoeUI-Bold", fontSize=6.2, fillColor=rl_colors.HexColor("#94A3B8"), textAnchor="middle"))
    d.add(String(72, 35, "CROWN", fontName="SegoeUI-Bold", fontSize=6.2, fillColor=rl_colors.HexColor("#94A3B8"), textAnchor="middle"))

    # Thin headband clip hidden under wig parting
    d.add(Rect(72, 74, 18, 9, rx=2, ry=2, fillColor=rl_colors.HexColor("#E8B356"), strokeColor=rl_colors.HexColor("#FEF3C7"), strokeWidth=0.7))
    # Clear acrylic rod angled back-up to halo socket
    d.add(Line(84, 83, 126, 98, strokeColor=rl_colors.HexColor("#BAE6FD"), strokeWidth=3.6))
    d.add(Line(84, 83, 126, 98, strokeColor=rl_colors.white, strokeWidth=1.0))
    # Floating Halo Ring
    d.add(Rect(102, 95, 76, 12, rx=6, ry=6, fillColor=rl_colors.HexColor("#0F172A"), strokeColor=rl_colors.HexColor("#38BDF8"), strokeWidth=2.6))
    d.add(Rect(121, 90, 12, 9, rx=1.5, ry=1.5, fillColor=rl_colors.HexColor("#E8B356"), strokeWidth=0))

    # Labels right side of Panel C
    d.add(String(188, 102, "Halo Socket Bore:", fontName="SegoeUI-Bold", fontSize=6.3, fillColor=rl_colors.HexColor("#F6CE7E")))
    d.add(String(188, 92, "• 5.2mm -> Ø5mm rod", fontName="SegoeUI", fontSize=6.0, fillColor=rl_colors.HexColor("#E2E8F0")))
    d.add(String(188, 82, "• 3.25mm -> Ø3mm rod", fontName="SegoeUI", fontSize=6.0, fillColor=rl_colors.HexColor("#E2E8F0")))
    d.add(String(188, 67, "Heat-Gun Micro-Bend:", fontName="SegoeUI-Bold", fontSize=6.3, fillColor=rl_colors.HexColor("#7DD3FC")))
    d.add(String(188, 57, "~120°C / 15s curve", fontName="SegoeUI", fontSize=6.0, fillColor=rl_colors.HexColor("#E2E8F0")))
    d.add(String(188, 42, "Wig Parting Anchor:", fontName="SegoeUI-Bold", fontSize=6.3, fillColor=rl_colors.HexColor("#6EE7B7")))
    d.add(String(188, 32, "10mm headband +", fontName="SegoeUI", fontSize=6.0, fillColor=rl_colors.HexColor("#E2E8F0")))
    d.add(String(188, 22, "X-crossed bobby pins", fontName="SegoeUI", fontSize=6.0, fillColor=rl_colors.HexColor("#E2E8F0")))
    d.add(String(half / 2, 7.5, "Print halos & clips at 100% infill / 4 walls (PLA+ or PETG)", fontName="SegoeUI-Semi", fontSize=6.1, fillColor=rl_colors.HexColor("#BAE6FD"), textAnchor="middle"))

    # --- Panel D: 60°C Warm-Water Forming + 5-Stage Metallic Stack ---
    x0 = half + 10.0
    cx2 = x0 + half / 2.0
    d.add(Rect(x0, 0, half, h, rx=6, ry=6, fillColor=rl_colors.HexColor("#0F172A"), strokeColor=rl_colors.HexColor("#334155"), strokeWidth=0.9))
    d.add(String(cx2, h - 14, "D. 60°C PLA FORMING & RUB 'N BUFF STACK", fontName="SegoeUI-Bold", fontSize=7.6, fillColor=rl_colors.HexColor("#F6CE7E"), textAnchor="middle"))

    # Top mini strip: 60°C Warm-Water Forming callout
    d.add(Rect(x0 + 10, 72, half - 20, 40, rx=5, ry=5, fillColor=rl_colors.HexColor("#10223D"), strokeColor=rl_colors.HexColor("#38BDF8"), strokeWidth=0.8))
    d.add(Rect(x0 + 16, 79, 62, 26, rx=4, ry=4, fillColor=rl_colors.HexColor("#2A1B0E"), strokeColor=rl_colors.HexColor("#F97316"), strokeWidth=0.9))
    d.add(String(x0 + 47, 94, "60°C / 140°F", fontName="SegoeUI-Bold", fontSize=7.2, fillColor=rl_colors.HexColor("#FDE68A"), textAnchor="middle"))
    d.add(String(x0 + 47, 83, "12–20s DIP", fontName="SegoeUI-Bold", fontSize=5.9, fillColor=rl_colors.HexColor("#FDBA74"), textAnchor="middle"))
    d.add(String(x0 + 84, 98, "Warm-Water PLA Contour Micro-Tuning:", fontName="SegoeUI-Bold", fontSize=6.3, fillColor=rl_colors.white))
    d.add(String(x0 + 84, 88, "Dip curved tiara/bracer 15s -> flex over thin towel", fontName="SegoeUI", fontSize=5.7, fillColor=rl_colors.HexColor("#CBD5E1")))
    d.add(String(x0 + 84, 78, "-> hold 20s to cool. NEVER use 100°C boiling water!", fontName="SegoeUI-Semi", fontSize=5.7, fillColor=rl_colors.HexColor("#FDA4AF")))

    # Bottom mini strip: 4-Stage Metallic Finish Pipeline
    stages = [
        ("1. P2S PLA", "0.16mm HQ", "#1E293B", "#38BDF8"),
        ("2. PRIMER", "2x + 400g", "#263244", "#94A3B8"),
        ("3. BLK BASE", "Gloss Enamel", "#0B0E14", "#64748B"),
        ("4. RUB BUFF", "Gold/Silver", "#31220C", "#E8B356"),
        ("5. SEAL", "Satin Acrylic", "#0B291E", "#14CA76"),
    ]
    sw = (half - 24 - 16) / 5.0
    for idx, (st_t, st_s, bg_c, bd_c) in enumerate(stages):
        bx = x0 + 12 + idx * (sw + 4.0)
        d.add(Rect(bx, 22, sw, 40, rx=4, ry=4, fillColor=rl_colors.HexColor(bg_c), strokeColor=rl_colors.HexColor(bd_c), strokeWidth=0.9))
        d.add(String(bx + sw / 2, 47, st_t, fontName="SegoeUI-Bold", fontSize=5.8, fillColor=rl_colors.white, textAnchor="middle"))
        d.add(String(bx + sw / 2, 33, st_s, fontName="SegoeUI", fontSize=5.5, fillColor=rl_colors.HexColor("#CBD5E1"), textAnchor="middle"))

    d.add(String(cx2, 7.5, "Fast Path: Print Silk Gold/Silver at 50mm/s outer wall + dark V-groove wash!", fontName="SegoeUI-Semi", fontSize=6.1, fillColor=rl_colors.HexColor("#6EE7B7"), textAnchor="middle"))

    return d


# ---------------------------------------------------------------------------
# Build 2-Page PDF Document
# ---------------------------------------------------------------------------

def build_mounting_guide_pdf(out_path: Path) -> Path:
    assert_safe_output_path(out_path)
    register_fonts()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    page_w, _page_h = letter
    margin_lr = 0.50 * inch
    usable_w = page_w - 2 * margin_lr

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=letter,
        leftMargin=margin_lr,
        rightMargin=margin_lr,
        topMargin=0.60 * inch,
        bottomMargin=0.56 * inch,
        title="@CosplayDad3D Universal Cosplay Hardware, Mounting & Finishing Field Guide",
        author="@CosplayDad3D (Kevin McKinney)",
    )

    styles = getSampleStyleSheet()
    st_sec = ParagraphStyle(
        "CDSec",
        parent=styles["Heading2"],
        fontName="SegoeUI-Bold",
        fontSize=10.8,
        leading=13.5,
        textColor=rl_colors.HexColor(HEX_SLATE_DARK),
        spaceBefore=5,
        spaceAfter=3,
    )
    st_body = ParagraphStyle(
        "CDBody",
        parent=styles["Normal"],
        fontName="SegoeUI",
        fontSize=8.1,
        leading=11.0,
        textColor=rl_colors.HexColor(HEX_BODY),
        spaceAfter=3,
    )
    st_bullet = ParagraphStyle(
        "CDBullet",
        parent=st_body,
        leftIndent=10,
        firstLineIndent=-8,
        spaceAfter=2.2,
    )
    st_cell = ParagraphStyle(
        "CDCell",
        parent=styles["Normal"],
        fontName="SegoeUI",
        fontSize=7.4,
        leading=9.6,
        textColor=rl_colors.HexColor(HEX_BODY),
    )
    st_cell_b = ParagraphStyle("CDCellB", parent=st_cell, fontName="SegoeUI-Bold")
    st_hdr = ParagraphStyle(
        "CDHdr",
        parent=st_cell,
        fontName="SegoeUI-Bold",
        fontSize=7.5,
        textColor=rl_colors.HexColor(HEX_GOLD_BRIGHT),
    )
    st_kpi_num = ParagraphStyle(
        "CDKpiN",
        parent=styles["Normal"],
        fontName="SegoeUI-Bold",
        fontSize=11.0,
        leading=13.0,
        alignment=TA_CENTER,
        textColor=rl_colors.HexColor(HEX_SLATE_DARK),
    )
    st_kpi_lbl = ParagraphStyle(
        "CDKpiL",
        parent=styles["Normal"],
        fontName="SegoeUI-Semi",
        fontSize=6.8,
        leading=8.6,
        alignment=TA_CENTER,
        textColor=rl_colors.HexColor(HEX_MUTED),
    )

    def make_styled_table(headers: list[str], rows: list[list[str]], widths: list[float]) -> Table:
        data = [[Paragraph(h, st_hdr) for h in headers]]
        for r in rows:
            data.append([Paragraph(r[0], st_cell_b)] + [Paragraph(c, st_cell) for c in r[1:]])
        tbl = Table(data, colWidths=widths, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor(HEX_NAVY)),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor(HEX_ROW_ALT)]),
                    ("GRID", (0, 0), (-1, -1), 0.45, rl_colors.HexColor(HEX_BORDER)),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        return tbl

    def make_callout(title: str, body_html: str, bg_hex: str, bar_hex: str, title_hex: str) -> Table:
        tbl = Table(
            [
                [
                    Paragraph(
                        f'<font name="SegoeUI-Bold" color="{title_hex}">{title}:</font> {body_html}',
                        st_cell,
                    )
                ]
            ],
            colWidths=[usable_w],
        )
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor(bg_hex)),
                    ("LINEBEFORE", (0, 0), (0, -1), 3.0, rl_colors.HexColor(bar_hex)),
                    ("BOX", (0, 0), (-1, -1), 0.5, rl_colors.HexColor(HEX_BORDER)),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return tbl

    story: list[Any] = []

    # ======================================================================
    # PAGE 1: Header Banner + KPIs + Schematic A/B + Magnets & Pin-Backs + Tolerance Table
    # ======================================================================
    cover_tbl = Table(
        [
            [
                Paragraph(
                    '<font name="SegoeUI-Bold" size="8.0" color="#14CA76">'
                    "@COSPLAYDAD3D  •  PRINTABLE WORKBENCH REFERENCE SHEET  •  18 FRANCHISES · 497 KITS"
                    "</font>",
                    st_body,
                )
            ],
            [
                Paragraph(
                    '<font name="SegoeUI-Bold" size="15.5" color="#FFFFFF">'
                    "Universal Cosplay Hardware, Mounting &amp; Finishing Field Guide"
                    "</font>",
                    ParagraphStyle("CvT", leading=19, spaceAfter=1),
                )
            ],
            [
                Paragraph(
                    '<font name="SegoeUI-Semi" size="8.6" color="#E8B356">'
                    "Zero-Hole Magnet Sandwiching • 25–32mm Locking Bar Pins • Wig-Safe Floating Halos • 60°C PLA Forming • Bambu P2S Finish"
                    "</font>",
                    ParagraphStyle("CvS", leading=11),
                )
            ],
        ],
        colWidths=[usable_w],
    )
    cover_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor(HEX_NAVY)),
                ("LINEBELOW", (0, -1), (-1, -1), 2.4, rl_colors.HexColor(HEX_GOLD)),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (0, 0), 9),
                ("BOTTOMPADDING", (0, -1), (0, -1), 9),
                ("TOPPADDING", (0, 1), (-1, -1), 1.5),
                ("BOTTOMPADDING", (0, 0), (-1, -2), 1.5),
            ]
        )
    )
    story.append(cover_tbl)
    story.append(Spacer(1, 0.09 * inch))

    kpi_tbl = Table(
        [
            [
                Paragraph("Ø6×2 / Ø8×2mm", st_kpi_num),
                Paragraph("25–32mm Pins", st_kpi_num),
                Paragraph("Ø3 / Ø5mm Rod", st_kpi_num),
                Paragraph("60°C (140°F)", st_kpi_num),
            ],
            [
                Paragraph("N52 MAGNET SANDWICH", st_kpi_lbl),
                Paragraph("220-GRIT + E6000 / CA", st_kpi_lbl),
                Paragraph("CLEAR ACRYLIC HALO RIG", st_kpi_lbl),
                Paragraph("WARM-WATER PLA FORM", st_kpi_lbl),
            ],
        ],
        colWidths=[usable_w / 4.0] * 4,
    )
    kpi_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor(HEX_ROW_ALT)),
                ("BOX", (0, 0), (-1, -1), 0.6, rl_colors.HexColor(HEX_BORDER)),
                ("LINEBEFORE", (1, 0), (-1, -1), 0.5, rl_colors.HexColor(HEX_BORDER)),
                ("TOPPADDING", (0, 0), (-1, 0), 5),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
                ("TOPPADDING", (0, 1), (-1, 1), 1),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 5),
            ]
        )
    )
    story.append(kpi_tbl)
    story.append(Spacer(1, 0.10 * inch))

    # Vector Schematic 1 (A & B)
    story.append(draw_page1_schematic(usable_w))
    story.append(Spacer(1, 0.08 * inch))

    # Section 1: Magnetic Fabric Sandwiching
    story.append(Paragraph("1. Magnetic Fabric Sandwiching (Ø6×2mm &amp; Ø8×2mm N52 Neodymium)", st_sec))
    for btxt in (
        "• <b>Polarity Stack Check:</b> Keep N52 magnets in one stick; dot the top face with a black Sharpie, slide it off, and repeat. Always glue <b>dot-side DOWN</b> into the recessed rear PLA pocket (Ø6.2mm or Ø8.2mm) so every badge shares uniform polarity.",
        "• <b>Flush Bonding (CA Gel vs. E6000):</b> Lightly score the pocket floor with a hobby blade tip. Apply 1 drop of <b>Gel CA superglue</b> (30s lock) or thin <b>E6000</b> (shock-resistant flexible bond, 24h cure). Press flush with a wooden stick — never a steel screwdriver!",
        "• <b>Zero-Hole Satin / Pleather Wear:</b> Once fully cured, hold the badge outside your garment and snap a loose backing N52 magnet inside the lining. Use <b>Ø6×2mm</b> for light trims (&lt;25g) and <b>Ø8×2mm</b> (or 2× stacked backing discs) for heavy brooches &amp; velvet cloaks.",
    ):
        story.append(Paragraph(btxt, st_bullet))

    # Section 2: Pin-Back & Safety Clasp Mounting
    story.append(Paragraph("2. Pin-Back &amp; Safety Clasp Mounting (25mm–32mm Flat-Back Bar Pins)", st_sec))
    for btxt in (
        "• <b>Mandatory 220-Grit Scuff Prep:</b> Smooth PEI-face PLA and shiny nickel pin backs resist glue. Cross-hatch sand BOTH the recessed PLA pin bay and the metal backplate with <b>220-grit sandpaper</b>, then wipe with <b>91% IPA</b>.",
        "• <b>Upper-Third Placement &amp; Rivet Mushroom:</b> Glue the bar pin horizontally 1/3 down from the top edge so heavy medallions hang flat without tipping forward. Squeeze adhesive up through the 2 backplate holes (away from the hinge/clasp) to form a cured mechanical rivet.",
    ):
        story.append(Paragraph(btxt, st_bullet))
    story.append(Spacer(1, 0.04 * inch))

    story.append(
        make_styled_table(
            ["Adhesive Method", "Full Cure", "Impact & Con Durability", "When to Choose"],
            [
                [
                    "E6000 Industrial Craft",
                    "24 hours (clamp 2h)",
                    "Flexible rubbery bond absorbs drops &amp; luggage flex",
                    "Gold standard for all permanent metal pin backs &amp; armor mounts",
                ],
                [
                    "5-Min Gel CA + Baking Soda",
                    "10s lock / 5m wear",
                    "Rigid instant acrylic rivet through 2 pin holes",
                    "Night-before-con emergency mount &amp; quick on-site repairs",
                ],
            ],
            [1.45 * inch, 1.15 * inch, 2.35 * inch, usable_w - 4.95 * inch],
        )
    )
    story.append(Spacer(1, 0.08 * inch))

    # Universal Hardware Clearances & Quick-Reference BOM Table
    story.append(Paragraph("Universal @CosplayDad3D CAD Clearances &amp; Hardware Quick-Reference Matrix", st_sec))
    story.append(
        make_styled_table(
            ["CAD Feature", "Printed Clearance", "Exact Off-the-Shelf Hardware", "Best Costume Zone"],
            [
                ["Flush Magnet Pocket", "Ø6.2mm / Ø8.2mm × 2.2mm", "Ø6×2mm or Ø8×2mm N52 Neodymium Discs (2× for sandwich)", "Satin capes, collars, chest brooches"],
                ["Recessed Pin Bay", "26–33mm × 6.5mm slot", "25mm / 28mm / 32mm Flat-Back Locking Bar Pins", "Lapels, berets, coats, sashes"],
                ["Floating Halo Socket", "Ø3.25mm (kit) / Ø5.2mm (XL)", "Ø3.0mm or Ø5.0mm Clear Cast Acrylic Rod + 10mm Headband", "Blue Archive, HSR &amp; Sankta halos"],
                ["Wig-Safe Clip Bridge", "3.2mm slot / 10.4mm span", "45mm Flat-Top Alligator Clips (3mm), French Combs, Bobby Pins", "Hair flowers, ribbons, side bows"],
                ["Mask / Armor Bridges", "12–15mm / 26–27.8mm", "10–15mm Soft Braided Elastic / 1-Inch (25mm) Nylon Webbing", "IPD64 masks, pauldrons, bracers"],
            ],
            [1.38 * inch, 1.48 * inch, 2.58 * inch, usable_w - 5.44 * inch],
        )
    )

    story.append(PageBreak())

    # ======================================================================
    # PAGE 2: Schematic C/D + Floating Halos + Hairpins/Eyewear/60°C + Bambu P2S Finishing
    # ======================================================================
    story.append(Spacer(1, 0.04 * inch))
    story.append(draw_page2_schematic(usable_w))
    story.append(Spacer(1, 0.09 * inch))

    # Section 3: Invisible Wig-Safe Floating Halo Rig
    story.append(Paragraph("3. Invisible Wig-Safe Floating Halo Rig (Clear Acrylic Rod System)", st_sec))
    for btxt in (
        "• <b>Match Rod to Socket Bore:</b> Standard lightweight halo kits use a <b>3.25mm</b> socket for a featherweight <b>Ø3.0mm</b> clear acrylic rod; heavy/XL halos use a <b>5.2mm</b> socket for a rigid <b>Ø5.0mm</b> rod. Cut rod to <b>140–180mm</b> with a fine hacksaw.",
        "• <b>Epoxy Lock &amp; Heat-Gun Curve:</b> Lightly scuff the rod's bottom 10mm, lock into the halo socket with <b>2-part clear epoxy</b> (or thick Gel CA), and cure upright. Wearing gloves, warm the lower third gently with a heat gun (~120°C for 15s, keep moving!) to curve smoothly behind the wig crown.",
        "• <b>Zero-Visibility Wig Anchor:</b> Snap the printed C-clip onto a thin matte-black <b>10–12mm metal headband</b>. Part a horizontal row across the back crown of your wig, tuck the headband flush against the wig cap, lock with X-crossed bobby pins through the clip eyelets, and comb top fibers back over the clear stem!",
    ):
        story.append(Paragraph(btxt, st_bullet))

    # Section 4: Hairpins, Ear Clips, Open Eyewear & 60°C Forming
    story.append(Paragraph("4. Hairpins, Ear Clips, Open-Aperture Eyewear &amp; the 60°C PLA Forming Trick", st_sec))
    for btxt in (
        "• <b>Zero-Glue Hair Clips &amp; Ear Cuffs:</b> Slide standard <b>3mm flat alligator clips</b>, French hair combs, or salon bobby pins directly through printed <b>3.2mm clip slots</b> and <b>10.4mm wig-safe bridges</b>. Attach 6–8mm jump rings or silicone clip-on ear converters to integrated ear bails.",
        "• <b>Open-Aperture Eyewear Comfort (IPD = 64mm):</b> Stick two small pads of <b>2mm adhesive EVA craft foam</b> onto the inner nose bridge to eliminate pinch and sliding. Thread 10–12mm soft black elastic through the concealed underside temple bridges.",
        "• <b>The 60°C (140°F) Warm-Water PLA Heat-Forming Trick:</b> Need a curved tiara, eyewear bridge, or bracer cuff 5–10% wider or narrower? Mix tap + kettle water to exactly <b>60°C (140°F)</b> (verify with a kitchen thermometer — <b>NEVER boiling 100°C</b>!). Dip ONLY the curved band for <b>12–20 seconds</b>, press gently onto your forehead/wrist over a thin towel, and hold 20 seconds while cooling for a permanent custom contour!",
    ):
        story.append(Paragraph(btxt, st_bullet))

    story.append(Spacer(1, 0.05 * inch))

    # Section 5: Bambu Lab P2S Print & Metallic Finishing Recipe
    story.append(Paragraph("5. Bambu Lab P2S Slicer Profile &amp; Pro Metallic Finishing Recipe", st_sec))
    story.append(
        make_styled_table(
            ["Part Category", "Bambu P2S Layer / Walls / Infill", "Orientation &amp; Supports", "Pro Finishing Shortcut"],
            [
                [
                    "Flat Hardware (Z = 0)<br/>Brooches, Buckles, Clips",
                    "0.16mm High Quality (0.12mm filigree)<br/>3 Wall Loops (Arachne) • 15% Gyroid",
                    "Flat Z = 0 on Textured PEI (55°C)<br/>Supports: OFF (Zero post-cleanup!)",
                    "Print Silk Gold/Silver at 50mm/s outer wall + thinned black acrylic wash in V-grooves",
                ],
                [
                    "Curved Ergonomic Heroes<br/>Masks, Pauldrons, Crowns",
                    "0.16mm High Quality<br/>3 Wall Loops (Arachne) • 15% Gyroid",
                    "Face-UP (+Z) so 0 supports touch face<br/>Tree (Auto) • On build plate only + 5mm brim",
                    "2× Filler Primer (400g wet sand) -> Gloss Black Base -> Rub 'n Buff Antique Gold/Silver",
                ],
                [
                    "Floating Halos, Eyewear &amp;<br/>Spring Headband Clips",
                    "0.16mm High Quality<br/>4 Wall Loops • 100% Infill (PLA+ / PETG)",
                    "Flat Z = 0 on Textured PEI<br/>Supports: OFF (Max socket strength)",
                    "Direct-from-plate Cyan/Ivory/Matte Black PLA + water-based satin clear coat",
                ],
            ],
            [1.48 * inch, 1.85 * inch, 1.98 * inch, usable_w - 5.31 * inch],
        )
    )
    story.append(Spacer(1, 0.09 * inch))

    story.append(
        make_callout(
            "RUB 'N BUFF SEALER WARNING",
            "Always seal carnauba wax metallics (Rub 'n Buff Antique Gold / Silver Leaf) with a <b>water-based acrylic satin clear coat</b> (Vallejo Satin Varnish or water-based polyurethane) after 24h buffing — solvent lacquers dull the metallic luster, and unsealed wax can smudge white satin cosplay fabric!",
            bg_hex="#FFFBEB",
            bar_hex="#D97706",
            title_hex="#92400E",
        )
    )
    story.append(Spacer(1, 0.08 * inch))

    story.append(
        make_callout(
            "INTERACTIVE HARDWARE CALCULATOR &amp; 497-KIT COSPLAY FINDER",
            "Calculate exact magnet, bar-pin, rod, and adhesive quantities online at <b>https://cosplaydad3d.web.app/guide.html</b> • Browse all 497 parametric character kits across 18 gaming franchises (3,954 watertight STLs) at <b>https://cosplaydad3d.web.app/accessories.html</b> • Free MakerWorld profiles: <b>makerworld.com/en/@CosplayDad3D</b>",
            bg_hex="#ECFDF5",
            bar_hex="#059669",
            title_hex="#065F46",
        )
    )

    doc.build(story, canvasmaker=WorkbenchNumberedCanvas)
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build @CosplayDad3D 2-Page Universal Cosplay Mounting Guide PDF")
    parser.add_argument("--output", type=str, default=None, help="Override PDF output path")
    args = parser.parse_args(argv)

    drive_root = find_drive_root()
    default_out = (
        drive_root
        / "04_MakerWorld_Models"
        / "00_Portfolio_Showcases"
        / "00_UNIVERSAL_COSPLAY_MOUNTING_GUIDE.pdf"
    )
    out_path = Path(args.output) if args.output else default_out
    built = build_mounting_guide_pdf(out_path)
    print(f"[OK] Built 2-page PDF: {built} ({built.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
