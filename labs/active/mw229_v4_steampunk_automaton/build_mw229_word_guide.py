#!/usr/bin/env python3
"""
Builds the Illustrated LEGO-Style Microsoft Word Build Guide (`.docx` + `.pdf`)
for `MW_229 v4 — Miss Zepp "Team Velocity" Victorian Steampunk Science Automaton`.

1. Overlays pinpoint-accurate vector action arrows, circled numbers, and clean
   plain-English callout badges onto all 9 Blender step renders using `anchors.json`.
2. Saves a 3x3 visual QA proof sheet (`_Guide_Steps_Proof_Sheet.jpg`) for visual sign-off.
3. Generates `MW_229_Miss_Zepp_Easy_Build_Guide.docx` (and exports `.pdf` via Word COM)
   enforcing 100% zero engineering jargon per `BUILD_GUIDE_WRITING_PLAYBOOK.md`.
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import json
import math
from pathlib import Path
import subprocess
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent.parent if (SUITE_DIR.parent.parent.parent / "scripts").exists() else SUITE_DIR.parent.parent
for _p in (REPO_ROOT, REPO_ROOT / "scripts", REPO_ROOT / "cosplaydad"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root

MODEL_DIR = find_drive_root() / "04_MakerWorld_Models" / "MW_229_Miss_Zepp_Clockwork_Velocity_Orrery_Desk_Station"
CONCEPT_DIR = MODEL_DIR / "02_Paint_And_Finish_Concepts"
GUIDE_DIR = MODEL_DIR / "08_Build_Guide"
RAW_DIR = GUIDE_DIR / "steps_raw"
STEPS_DIR = GUIDE_DIR / "steps"
STEPS_DIR.mkdir(parents=True, exist_ok=True)

FONT_UI = r"C:\Windows\Fonts\segoeui.ttf"
FONT_UI_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"

RGB_NAVY = RGBColor(0x16, 0x2C, 0x52)
RGB_GOLD_DARK = RGBColor(0x98, 0x66, 0x0C)
RGB_CHARCOAL = RGBColor(0x1F, 0x24, 0x2D)
RGB_RED = RGBColor(0xB8, 0x1D, 0x24)
RGB_GREEN = RGBColor(0x0E, 0x74, 0x42)

BANNED_GUIDE_JARGON = [
    "engineering manual",
    "interference verified",
    "0.0000",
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
    "per-object override",
    "arachne",
    "gyroid",
    "-y to +y",
    "topological",
    "mm³",
    "mm^3",
    "z =",
    "ø",
]


def f_ui(sz: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_UI_BOLD if bold else FONT_UI, sz)


# ==============================================================================
# 1. Crisp Vector Arrow, Number Circle & Callout Pill Overlay Engine
# ==============================================================================
def draw_bold_arrow(
    draw: ImageDraw.ImageDraw,
    p0: tuple[int, int],
    p1: tuple[int, int],
    color: tuple[int, int, int] = (14, 165, 233),
    width: int = 9,
    head_len: int = 24,
) -> None:
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 8.0:
        return
    ux, uy = dx / dist, dy / dist
    px, py = -uy, ux

    shaft_end = (int(p1[0] - ux * head_len * 0.7), int(p1[1] - uy * head_len * 0.7))
    draw.line([p0, shaft_end], fill=(255, 255, 255), width=width + 6)
    hw = head_len * 0.68
    wing_l = (int(p1[0] - ux * head_len + px * hw), int(p1[1] - uy * head_len + py * hw))
    wing_r = (int(p1[0] - ux * head_len - px * hw), int(p1[1] - uy * head_len - py * hw))
    tip_out = (int(p1[0] + ux * 4), int(p1[1] + uy * 4))
    wl_out = (int(wing_l[0] - ux * 3 + px * 4), int(wing_l[1] - uy * 3 + py * 4))
    wr_out = (int(wing_r[0] - ux * 3 - px * 4), int(wing_r[1] - uy * 3 - py * 4))
    draw.polygon([tip_out, wl_out, wr_out], fill=(255, 255, 255))

    draw.line([p0, shaft_end], fill=color, width=width)
    draw.polygon([p1, wing_l, wing_r], fill=color)


def draw_pill_label(
    draw: ImageDraw.ImageDraw,
    center_xy: tuple[int, int],
    text: str,
    target_xy: tuple[int, int] | None = None,
    bg: tuple[int, int, int] = (20, 38, 70),
    fg: tuple[int, int, int] = (255, 255, 255),
    border: tuple[int, int, int] = (242, 194, 78),
    font_sz: int = 19,
) -> None:
    font = f_ui(font_sz, bold=True)
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 13, 8
    half_w = tw // 2 + pad_x
    half_h = th // 2 + pad_y
    cx = max(14 + half_w, min(1440 - 14 - half_w, center_xy[0]))
    cy = max(76 + half_h, min(920 - 68 - half_h, center_xy[1]))
    x0, y0 = cx - half_w, cy - half_h
    x1, y1 = cx + half_w, cy + half_h

    if target_xy is not None:
        draw.line([(cx, cy), target_xy], fill=(255, 255, 255), width=6)
        draw.line([(cx, cy), target_xy], fill=border, width=3)
        r = 6
        draw.ellipse([target_xy[0] - r - 2, target_xy[1] - r - 2, target_xy[0] + r + 2, target_xy[1] + r + 2], fill=(255, 255, 255))
        draw.ellipse([target_xy[0] - r, target_xy[1] - r, target_xy[0] + r, target_xy[1] + r], fill=border)

    draw.rounded_rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], radius=12, fill=(255, 255, 255))
    draw.rounded_rectangle([x0, y0, x1, y1], radius=11, fill=bg, outline=border, width=3)
    draw.text((x0 + pad_x - bb[0], y0 + pad_y - bb[1]), text, font=font, fill=fg)


def stamp_header_and_footer(
    im: Image.Image,
    step_badge: str,
    title: str,
    footer_tip: str,
    no_glue_badge: bool = False,
) -> ImageDraw.ImageDraw:
    draw = ImageDraw.Draw(im)
    w, h = im.size
    draw.rectangle([0, 0, w, 66], fill=(18, 34, 62))
    draw.rectangle([0, 64, w, 68], fill=(232, 184, 68))

    f_b = f_ui(22, bold=True)
    bb = draw.textbbox((0, 0), step_badge, font=f_b)
    bw = bb[2] - bb[0] + 26
    draw.rounded_rectangle([16, 12, 16 + bw, 54], radius=9, fill=(232, 184, 68))
    draw.text((29 - bb[0], 17 - bb[1]), step_badge, font=f_b, fill=(16, 28, 52))

    f_t = f_ui(22, bold=True)
    draw.text((30 + bw, 17), title, font=f_t, fill=(255, 255, 255))

    if no_glue_badge:
        ng_txt = "DO NOT GLUE!"
        f_ng = f_ui(20, bold=True)
        nb = draw.textbbox((0, 0), ng_txt, font=f_ng)
        nw = nb[2] - nb[0] + 26
        draw.rounded_rectangle([w - nw - 18, 12, w - 18, 54], radius=9, fill=(194, 28, 36), outline=(255, 255, 255), width=2)
        draw.text((w - nw - 5 - nb[0], 18 - nb[1]), ng_txt, font=f_ng, fill=(255, 255, 255))

    draw.rectangle([0, h - 56, w, h], fill=(24, 32, 46))
    draw.rectangle([0, h - 58, w, h - 55], fill=(232, 184, 68))
    f_foot = f_ui(19, bold=True)
    fb = draw.textbbox((0, 0), footer_tip, font=f_foot)
    draw.text(((w - (fb[2] - fb[0])) // 2, h - 41), footer_tip, font=f_foot, fill=(245, 248, 252))
    return draw


def annotate_all_steps() -> tuple[dict[str, Path], Path]:
    anchors = json.loads((RAW_DIR / "anchors.json").read_text(encoding="utf-8"))
    out_paths: dict[str, Path] = {}

    # ---- STEP 0: Visual Parts Map ----
    im0 = Image.open(RAW_DIR / "Step_0_Parts_Map.jpg").convert("RGB")
    d0 = stamp_header_and_footer(
        im0,
        "PARTS MAP",
        "Match Your 3D-Printed Pieces Before Starting (Zero Metal Hardware!)",
        "4 One-Piece Brass Spinners  •  6 Chunky Brass Quarter-Turn Bolts  •  7 Wave Pistons  •  Separate Sign Frame!",
    )
    a0 = anchors["Step_0_Parts_Map"]
    draw_pill_label(d0, (285, 118), "Boiler Base (Bottom)", tuple(a0["p01"]), font_sz=17)
    draw_pill_label(d0, (820, 114), "Flat Top Deck", tuple(a0["p02a"]), font_sz=17)
    draw_pill_label(d0, (1245, 120), "Gearbox Hood", tuple(a0["p02b"]), font_sz=17)

    draw_pill_label(d0, (235, 345), "1-Piece Wave Camshaft", tuple(a0["cam_m"]), font_sz=17, bg=(140, 92, 14))
    draw_pill_label(d0, (555, 345), "1-Piece Crank Shaft", tuple(a0["crk_m"]), font_sz=17, bg=(140, 92, 14))
    draw_pill_label(d0, (865, 305), "Back Compound Gear + Atom Spindle", tuple(a0["comp_m"]), font_sz=16, bg=(140, 92, 14))
    draw_pill_label(d0, (1105, 290), "Sign Frame", tuple(a0["p03"]), font_sz=17)
    draw_pill_label(d0, (1305, 350), "Tesla Cellular Cup + Hub", tuple(a0["cage"]), font_sz=16)

    draw_pill_label(d0, (145, 815), "Victorian Crank Set", tuple(a0["crk_arm"]), font_sz=17)
    draw_pill_label(d0, (370, 520), "Brass Plate + 7 Pistons", tuple(a0["pistons_grp"]), font_sz=16, bg=(140, 92, 14))
    draw_pill_label(d0, (410, 815), "6 Quarter-Turn Brass Bolts", tuple(a0["bolts_grp"]), font_sz=17, bg=(140, 92, 14))
    draw_pill_label(d0, (685, 815), "Geared Atom + Open Cradle", tuple(a0["atom"]), font_sz=17)
    draw_pill_label(d0, (985, 815), "2 Skyline Gears + 2 Axles", tuple(a0["sky2"]), font_sz=17)
    draw_pill_label(d0, (1245, 815), "2 Banners + 2 Front Consoles", tuple(a0["con_14a"]), font_sz=16)
    p0 = STEPS_DIR / "Step_0_Parts_Map.jpg"
    im0.save(p0, quality=94)
    out_paths["Step_0"] = p0

    # ---- STEP 1: Drop 1-Piece Wave Camshaft + Slide In 2 Consoles + Place Twist-Lock Cup Hub ----
    im1 = Image.open(RAW_DIR / "Step_1_Wave_Camshaft.jpg").convert("RGB")
    d1 = stamp_header_and_footer(
        im1,
        "STEP 1",
        "Drop In the Wave Camshaft, 2 Front Consoles & Twist-Lock Cup Hub",
        "Zero Glue! Slide Both 2-Color Front Consoles & the Navy Cup Hub In Now — Step 2 Locks All 3 Forever!",
        no_glue_badge=True,
    )
    a1 = anchors["Step_1_Wave_Camshaft"]
    draw_bold_arrow(d1, tuple(a1["shaft_L"]), tuple(a1["saddle_L"]), color=(34, 211, 238), width=10)
    draw_bold_arrow(d1, tuple(a1["con_L_hi"]), tuple(a1["con_L_lo"]), color=(22, 198, 118), width=9)
    draw_bold_arrow(d1, tuple(a1["con_R_hi"]), tuple(a1["con_R_lo"]), color=(22, 198, 118), width=9)
    draw_bold_arrow(d1, tuple(a1["hub_hi"]), tuple(a1["hub_lo"]), color=(234, 179, 8), width=9)
    draw_pill_label(d1, (275, 175), "1. Drop 1-Piece Wave Camshaft Into 3 Round Cradles", tuple(a1["gear_18"]))
    draw_pill_label(d1, (1120, 175), "2. Set Twist-Lock Cup Hub on Right Shelf", tuple(a1["hub_hi"]))
    draw_pill_label(d1, (290, 755), "3. Slide Gear Window Console Down Left Slot", tuple(a1["con_L_lo"]))
    draw_pill_label(d1, (1120, 755), "4. Slide Gauge Console Down Right Slot", tuple(a1["con_R_lo"]))
    p1 = STEPS_DIR / "Step_1_Wave_Camshaft.jpg"
    im1.save(p1, quality=94)
    out_paths["Step_1"] = p1

    # ---- STEP 2: Lower Clamshell Deck & Twist 4 Brass Quarter-Turn Bolts 90° ----
    im2 = Image.open(RAW_DIR / "Step_2_Lock_Clamshell_Deck.jpg").convert("RGB")
    d2 = stamp_header_and_footer(
        im2,
        "STEP 2",
        "Lower the Flat Top Deck & Lock All 4 Brass Quarter-Turn Bolts",
        "The Deck Clamps the Camshaft, Both Front Consoles & the Twist-Lock Cup Hub 100% Captive!",
        no_glue_badge=True,
    )
    a2 = anchors["Step_2_Lock_Clamshell_Deck"]
    draw_bold_arrow(d2, tuple(a2["bolt1_hi"]), tuple(a2["bolt1_lo"]), color=(22, 198, 118), width=10)
    draw_bold_arrow(d2, tuple(a2["bolt2_hi"]), tuple(a2["bolt2_lo"]), color=(22, 198, 118), width=10)
    draw_pill_label(d2, (740, 155), "1. Lower Flat Top Deck (Clamps Wave Camshaft 360° Shut!)", tuple(a2["deck_mid"]))
    draw_pill_label(d2, (315, 250), "2. Drop 4 Brass Bolts In & Twist 90° Clockwise", tuple(a2["bolt1_hi"]))
    draw_pill_label(d2, (1120, 745), "Built-In Round Top Caps Make It Impossible to Fall Out!", tuple(a2["rim_L"]))
    p2 = STEPS_DIR / "Step_2_Lock_Clamshell_Deck.jpg"
    im2.save(p2, quality=94)
    out_paths["Step_2"] = p2

    # ---- STEP 3: Drop 1-Piece Main Crank Shaft & 1-Piece Compound Rear Gear ----
    im3 = Image.open(RAW_DIR / "Step_3_Upper_Rotors.jpg").convert("RGB")
    d3 = stamp_header_and_footer(
        im3,
        "STEP 3",
        "Drop In the 1-Piece Crank Shaft & 1-Piece Back Compound Gear",
        "Both Pieces Rest in Smooth Round Cradles on BOTH Ends — Zero Floating Pegs & Zero Loose Gears!",
        no_glue_badge=True,
    )
    a3 = anchors["Step_3_Upper_Rotors"]
    draw_bold_arrow(d3, tuple(a3["crk_mid"]), tuple(a3["saddle_crk"]), color=(34, 211, 238), width=10)
    draw_bold_arrow(d3, tuple(a3["comp_top"]), tuple(a3["saddle_sky"]), color=(22, 198, 118), width=10)
    draw_pill_label(d3, (310, 185), "1. Big 24-Tooth Gear Meshes Down Into Camshaft", tuple(a3["crk_24t"]))
    draw_pill_label(d3, (1085, 220), "2. 1-Piece Back Compound Gear (Supported Front & Back!)", tuple(a3["comp_top"]))
    draw_pill_label(d3, (960, 755), "Smooth Round Ends Rest Straight Inside the Tall Cradles", tuple(a3["saddle_crk"]))
    p3 = STEPS_DIR / "Step_3_Upper_Rotors.jpg"
    im3.save(p3, quality=94)
    out_paths["Step_3"] = p3

    # ---- STEP 4: Slide Atom Spindle Into Gearbox Hood & Twist 2 Hood Bolts ----
    im4 = Image.open(RAW_DIR / "Step_4_Gearbox_Hood.jpg").convert("RGB")
    d4 = stamp_header_and_footer(
        im4,
        "STEP 4",
        "Tuck the Atom Spindle Inside the Gearbox Hood & Lock 2 Brass Bolts",
        "Slide the Square Top Post Up Through the Hood Hole, Lower the Hood, & Twist 2 Brass Bolts 90°!",
        no_glue_badge=True,
    )
    a4 = anchors["Step_4_Gearbox_Hood"]
    draw_bold_arrow(d4, tuple(a4["hbolt1_hi"]), tuple(a4["hbolt1_lo"]), color=(22, 198, 118), width=10)
    draw_bold_arrow(d4, tuple(a4["hbolt2_hi"]), tuple(a4["hbolt2_lo"]), color=(22, 198, 118), width=10)
    draw_pill_label(d4, (285, 435), "1. Slide Atom Spindle Up Into Hood Ceiling", tuple(a4["spindle"]))
    draw_pill_label(d4, (560, 140), "2. Lower Gearbox Hood Over Both Upper Shafts", tuple(a4["hood_top"]))
    draw_pill_label(d4, (1120, 250), "3. Twist 2 Brass Hood Bolts 90° Clockwise", tuple(a4["hbolt2_hi"]))
    p4 = STEPS_DIR / "Step_4_Gearbox_Hood.jpg"
    im4.save(p4, quality=94)
    out_paths["Step_4"] = p4

    # ---- STEP 5: Click Hand-Crank, Drop 7 Pistons & Click 2 Skyline Gears Into Rear Bridge -> TEST CRANK! ----
    im5 = Image.open(RAW_DIR / "Step_5_Crank_And_Pistons.jpg").convert("RGB")
    d5 = stamp_header_and_footer(
        im5,
        "STEP 5",
        "Add Crank, 7 Wave Pistons & 2 Back Skyline Gears — Then TEST-CRANK!",
        "DO NOT GLUE!  Spin the Crank Right Now While Everything Is Wide Open — Pistons & Back Gears All Spin!",
        no_glue_badge=True,
    )
    a5 = anchors["Step_5_Crank_And_Pistons"]
    draw_bold_arrow(d5, tuple(a5["crk_pin"]), tuple(a5["crk_sock"]), color=(22, 198, 118), width=10)
    draw_bold_arrow(d5, tuple(a5["piston_mid_hi"]), tuple(a5["piston_mid_lo"]), color=(34, 211, 238), width=10)
    draw_bold_arrow(d5, tuple(a5["sky_pin_out"]), tuple(a5["sky_pin_in"]), color=(234, 179, 8), width=10)
    draw_pill_label(d5, (305, 195), "1. Slip Grip on Pin -> Click Into Crank -> Click Into Left Side", tuple(a5["crk_grp"]))
    draw_pill_label(d5, (975, 180), "2. Drop 24T & 20T Gears -> Click Short Pins Into Back Bridge!", tuple(a5["sky_pin_out"]))
    draw_pill_label(d5, (1015, 745), "3. Seat Brass Piston Plate & Drop 7 Pistons -> Crank to Test!", tuple(a5["piston_mid_hi"]))
    p5 = STEPS_DIR / "Step_5_Crank_And_Pistons.jpg"
    im5.save(p5, quality=94)
    out_paths["Step_5"] = p5

    # ---- STEP 6: Clean Drop-On Sign Assembly -> Drops Straight In Front of Spinning Skyline Gears! ----
    im6 = Image.open(RAW_DIR / "Step_6_DropOn_Sign.jpg").convert("RGB")
    d6 = stamp_header_and_footer(
        im6,
        "STEP 6",
        "Drop Both Name Banners Into the Sign Frame & Seat It on the Deck!",
        "Zero Gears Attached to the Sign! Just Drop In Both Banners & Slide Both Navy Legs Into the Deck!",
        no_glue_badge=True,
    )
    a6 = anchors["Step_6_DropOn_Sign"]
    draw_bold_arrow(d6, tuple(a6["pl_main_now"]), tuple(a6["pl_main_in"]), color=(22, 198, 118), width=10)
    draw_bold_arrow(d6, tuple(a6["leg_L_hi"]), tuple(a6["sock_L"]), color=(34, 211, 238), width=10)
    draw_bold_arrow(d6, tuple(a6["leg_R_hi"]), tuple(a6["sock_R"]), color=(34, 211, 238), width=10)
    draw_pill_label(d6, (340, 195), "1. Drop MISS ZEPP & TEAM VELOCITY Into Front Pockets", tuple(a6["pl_main_now"]))
    draw_pill_label(d6, (1085, 175), "Spinning Skyline Gears Stay Safely Locked on Back Bridge!", tuple(a6["sky_gears"]))
    draw_pill_label(d6, (1085, 745), "2. Drop Clean Sign Straight Down Into Both Deck Sockets!", tuple(a6["sock_R"]))
    p6 = STEPS_DIR / "Step_6_DropOn_Sign.jpg"
    im6.save(p6, quality=94)
    out_paths["Step_6"] = p6

    # ---- STEP 7: Twist-Lock Tesla Cellular Lab Pen Cup Onto Hub & Drop Navy Hex Liner Inside ----
    im7 = Image.open(RAW_DIR / "Step_7_Horology_Pen_Cup.jpg").convert("RGB")
    d7 = stamp_header_and_footer(
        im7,
        "STEP 7",
        "Twist-Lock the Tesla Cellular Lab Cup & Drop In the Navy Hex Liner",
        "Drop On at a Slight Angle, Twist Clockwise Until It Stops Dead-Front — Swappable for Any Subject!",
        no_glue_badge=True,
    )
    a7 = anchors["Step_7_Horology_Pen_Cup"]
    draw_bold_arrow(d7, (a7["cup_hi"][0], a7["cup_hi"][1] + 45), (a7["cage_mid"][0], a7["cage_mid"][1] - 25), color=(34, 211, 238), width=10)
    draw_bold_arrow(d7, (a7["cage_mid"][0], a7["cage_mid"][1] + 50), tuple(a7["seat_rim"]), color=(22, 198, 118), width=10)
    draw_pill_label(d7, (375, 185), "2. Drop Smooth Navy Hex Liner Inside (Tucks Below Brass Rim!)", tuple(a7["cup_hi"]))
    draw_pill_label(d7, (385, 465), "1. Lower Tesla Cellular Cage Over Hub & Twist Clockwise to Lock!", tuple(a7["cage_mid"]))
    p7 = STEPS_DIR / "Step_7_Horology_Pen_Cup.jpg"
    im7.save(p7, quality=94)
    out_paths["Step_7"] = p7

    # ---- STEP 8: Press Pierced Meridian Cradle Onto Post & Rest Geared Atom Pins! ----
    im8 = Image.open(RAW_DIR / "Step_8_Atom_Globe_Cradle.jpg").convert("RGB")
    d8 = stamp_header_and_footer(
        im8,
        "STEP 8",
        "Press On the Open Meridian Cradle & Rest the Geared Atom on Its Side Pins!",
        "DO NOT GLUE THE ATOM!  Its 2 Outer Brass Side Pins Rest Wide-Open So Miss Zepp Can Lift & Fidget!",
        no_glue_badge=True,
    )
    a8 = anchors["Step_8_Atom_Globe_Cradle"]
    draw_bold_arrow(d8, tuple(a8["cradle_bot"]), tuple(a8["post_tip"]), color=(34, 211, 238), width=10)
    draw_bold_arrow(d8, tuple(a8["pin_L"]), tuple(a8["yoke_L"]), color=(22, 198, 118), width=10)
    draw_pill_label(d8, (1015, 180), "2. Twist 4 Geared Rings Open & Rest Outer Side Pins in Saddles", tuple(a8["globe_ctr"]))
    draw_pill_label(d8, (1025, 485), "1. Press Open Meridian Cradle Straight Down Onto Square Tower Post", tuple(a8["post_tip"]))
    draw_pill_label(d8, (275, 425), "Outer Side Pins Sit Right Here!", tuple(a8["yoke_L"]))
    p8 = STEPS_DIR / "Step_8_Atom_Globe_Cradle.jpg"
    im8.save(p8, quality=94)
    out_paths["Step_8"] = p8

    # Build 3x3 Visual QA Proof Sheet (1440 x 918)
    tw, th = 480, 306
    proof = Image.new("RGB", (tw * 3, th * 3), (15, 20, 30))
    ordered_keys = ["Step_0", "Step_1", "Step_2", "Step_3", "Step_4", "Step_5", "Step_6", "Step_7", "Step_8"]
    for idx, k in enumerate(ordered_keys):
        tile = Image.open(out_paths[k]).resize((tw, th), Image.Resampling.LANCZOS)
        proof.paste(tile, ((idx % 3) * tw, (idx // 3) * th))
    proof_path = STEPS_DIR / "_Guide_Steps_Proof_Sheet.jpg"
    proof.save(proof_path, quality=92)
    return out_paths, proof_path


# ==============================================================================
# 2. Microsoft Word `.docx` + `.pdf` Assembly Guide Builder
# ==============================================================================
def set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=85, bottom=85, left=135, right=135) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_callout_box(doc: Document, title: str, lines: list[str], bg_hex: str = "EEF5FF", border_hex: str = "1B3664", title_rgb: RGBColor = RGB_NAVY) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(7.1)
    set_cell_bg(cell, bg_hex)
    set_cell_margins(cell, top=95, bottom=95, left=170, right=150)
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'  <w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        f'  <w:left w:val="single" w:sz="36" w:space="0" w:color="{border_hex}"/>'
        f"</w:tcBorders>"
    )
    cell._tc.get_or_add_tcPr().append(borders)

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    rt = p.add_run(title)
    rt.bold = True
    rt.font.size = Pt(10.3)
    rt.font.color.rgb = title_rgb

    for ln in lines:
        pl = cell.add_paragraph()
        pl.paragraph_format.space_before = Pt(1)
        pl.paragraph_format.space_after = Pt(2)
        rb = pl.add_run("•  " + ln)
        rb.font.size = Pt(9.3)
        rb.font.color.rgb = RGB_CHARCOAL


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths: list[float]) -> None:
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_i, h_txt in enumerate(headers):
        cell = tbl.cell(0, c_i)
        set_cell_bg(cell, "162C52")
        set_cell_margins(cell, top=72, bottom=72, left=105, right=105)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h_txt)
        r.bold = True
        r.font.size = Pt(9.4)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for r_i, row_vals in enumerate(rows):
        bg = "F5F7FB" if r_i % 2 == 1 else "FFFFFF"
        for c_i, val in enumerate(row_vals):
            cell = tbl.cell(r_i + 1, c_i)
            set_cell_bg(cell, bg)
            set_cell_margins(cell, top=62, bottom=62, left=105, right=105)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.size = Pt(9.0)
            if c_i == 0:
                r.bold = True
            r.font.color.rgb = RGB_CHARCOAL
    for row in tbl.rows:
        for idx, w in enumerate(col_widths):
            row.cells[idx].width = Inches(w)


def add_step_block(
    doc: Document,
    heading_text: str,
    img_path: Path,
    bullets: list[tuple[str, str]],
    page_break: bool = False,
    img_width_in: float = 4.50,
) -> None:
    h = doc.add_heading(heading_text, level=2)
    h.paragraph_format.page_break_before = page_break
    h.paragraph_format.space_before = Pt(4 if not page_break else 0)
    h.paragraph_format.space_after = Pt(3)
    h.runs[0].font.color.rgb = RGB_NAVY
    h.runs[0].font.size = Pt(12.2)

    pi = doc.add_paragraph()
    pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pi.paragraph_format.space_before = Pt(0)
    pi.paragraph_format.space_after = Pt(3.5)
    pi.add_run().add_picture(str(img_path), width=Inches(img_width_in))

    for lead, body in bullets:
        pb = doc.add_paragraph(style="List Bullet")
        pb.paragraph_format.space_before = Pt(0)
        pb.paragraph_format.space_after = Pt(2)
        rl = pb.add_run(lead)
        rl.bold = True
        rl.font.size = Pt(9.3)
        if "DO NOT GLUE" in lead or "NO GLUE" in lead:
            rl.font.color.rgb = RGB_RED
        rb = pb.add_run(body)
        rb.font.size = Pt(9.3)


def export_docx_to_pdf_word_com(docx_path: Path, pdf_path: Path) -> int:
    ps_script = f"""
$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {{
    $doc = $word.Documents.Open("{str(docx_path)}")
    $pages = $doc.ComputeStatistics(2)
    Write-Output "WORD_PAGES=$pages"
    $doc.SaveAs([ref]"{str(pdf_path)}", [ref]17)
    $doc.Close()
}} finally {{
    $word.Quit()
}}
"""
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, text=True, timeout=90)
    assert res.returncode == 0 and pdf_path.exists(), f"Word COM PDF export failed:\n{res.stdout}\n{res.stderr}"
    print(res.stdout.strip())
    return 0


def build_word_guide(step_imgs: dict[str, Path]) -> tuple[Path, Path]:
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.38)
        sec.bottom_margin = Inches(0.38)
        sec.left_margin = Inches(0.55)
        sec.right_margin = Inches(0.55)

    norm = doc.styles["Normal"]
    norm.font.name = "Segoe UI"
    norm.font.size = Pt(9.3)
    norm.font.color.rgb = RGB_CHARCOAL

    # ---- PAGE 1: Header Banner + Hero Showcase + 4-Plate Print Table ----
    hdr = doc.add_table(rows=1, cols=1)
    hdr.alignment = WD_TABLE_ALIGNMENT.CENTER
    hc = hdr.cell(0, 0)
    hc.width = Inches(7.1)
    set_cell_bg(hc, "14284B")
    set_cell_margins(hc, top=115, bottom=115, left=150, right=150)
    hp1 = hc.paragraphs[0]
    hp1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp1.paragraph_format.space_after = Pt(2)
    r1 = hp1.add_run("HOW TO BUILD: MISS ZEPP'S VICTORIAN STEAMPUNK SCIENCE STATION")
    r1.bold = True
    r1.font.size = Pt(14.0)
    r1.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    hp2 = hc.add_paragraph()
    hp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp2.paragraph_format.space_after = Pt(0)
    r2 = hp2.add_run("Team Velocity • 7th Grade Science  |  Zero Metal Screws • Zero Glue • Locked Round Bearings  |  @CosplayDad3D")
    r2.bold = True
    r2.font.size = Pt(9.5)
    r2.font.color.rgb = RGBColor(0xF5, 0xCB, 0x5C)

    p_welcome = doc.add_paragraph()
    p_welcome.paragraph_format.space_before = Pt(6)
    p_welcome.paragraph_format.space_after = Pt(4)
    p_welcome.add_run(
        "Turn the vintage S-curve brass hand-crank on the left and watch a full Victorian classroom science machine come to life! "
        "A wide-open front exhibition window puts all seven golden wave cams on display while seven brass pistons ripple up through a "
        "countersunk riveted brass rail, a pointed Gothic arch reveals the angled bevel gears beneath the spinning 4-Ring Atom Globe, "
        "and a twist-lock hexagonal Tesla Cellular Lab pen cup crowns the right side! Every spinning shaft is pre-built as ONE solid piece "
        "and locked 360° shut inside smooth round bearings by six chunky brass quarter-turn bolts — nothing can ever wobble loose or fall out!"
    )

    p_hero = doc.add_paragraph()
    p_hero.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_hero.paragraph_format.space_after = Pt(4)
    p_hero.add_run().add_picture(str(CONCEPT_DIR / "MW_229_Hero_Studio_Showcase.jpg"), width=Inches(4.40))

    h_pl = doc.add_heading("What's on the 4 Print Plates (Tuned for Bambu Lab PLA Tough)", level=2)
    h_pl.paragraph_format.space_before = Pt(2)
    h_pl.paragraph_format.space_after = Pt(3)
    h_pl.runs[0].font.color.rgb = RGB_NAVY
    h_pl.runs[0].font.size = Pt(11.5)

    add_styled_table(
        doc,
        ["Plate", "Filament Color", "What Prints on This Plate"],
        [
            ["Plate 1", "Midnight Navy PLA Tough", "Open-Window Riveted Boiler Base + Flat Top Bearing Deck (printed upside-down so the top desk face comes out glass-smooth!)."],
            ["Plate 2", "Midnight Navy PLA Tough", "Gothic-Arch Left Gearbox Hood (build-plate tree supports already enabled), Flat-Back Sign Frame, Smooth Navy Hex Cup Liner, & Twist-Lock Cup Hub."],
            ["Plate 3", "Brass Gold PLA Tough", "All 4 one-piece spinning rotors, 6 chunky quarter-turn brass bolts, Countersunk Brass Piston Plate, 7 wave pistons, Victorian crank kit, Geared Atom + Cradle, 2 Skyline gears + axles, & Tesla Cellular Lab Cup Cage."],
            ["Plate 4", "Navy -> Brass (1 Swap at 3.6 mm)", "All 4 flat two-tone showcase panels in ONE swap: MISS ZEPP banner, TEAM VELOCITY banner, Left Exposed Gear Window Console, & Right Pressure Gauge Console!"],
        ],
        col_widths=[0.85, 1.95, 4.30],
    )

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_after = Pt(2)
    add_callout_box(
        doc,
        "Quick 10-Second Prep Tip Before You Start",
        [
            "Snap off the light build-plate tree supports from just 3 pieces (Gearbox Hood, Back Compound Gear, & Open Meridian Cradle) plus the 2 built-in easy-snap strips under the Atom's outer side pins (the 4 inner Atom rings & the Atom Spindle print 100% support-free!).",
            "Count your two easy matching sets: 7 identical Golden Wave Pistons and 6 identical Chunky Brass Quarter-Turn Bolts.",
            "Leave the glue in the drawer! Every gear box clamps shut with quarter-turn brass bolts so Miss Zepp can unlock the top anytime to show her 7th graders how the clockwork works.",
        ],
        bg_hex="FFF8E7",
        border_hex="D49B27",
        title_rgb=RGB_GOLD_DARK,
    )

    # ---- PAGE 2: Visual Parts Map + Step 1 ----
    add_step_block(
        doc,
        "Before You Start — Match Your Pieces to the Parts Map",
        step_imgs["Step_0"],
        [
            ("Spread your pieces out like the photo above: ", "Notice how clean the parts count is — all four spinning shafts already come out of the printer as solid one-piece units with their gears and cams built right in!"),
            ("Zero tiny loose washers or loose hex rods: ", "Every shaft spins on smooth round ends captured inside closed round Navy bearings."),
        ],
        page_break=True,
        img_width_in=4.60,
    )

    add_step_block(
        doc,
        "Step 1 — Drop In the Wave Camshaft, 2 Front Consoles & Cup Hub",
        step_imgs["Step_1"],
        [
            ("Drop the 1-Piece Wave Camshaft into the 3 round front cradles (18-Tooth Gear on the LEFT): ", "All 7 golden wave cams shine straight through the wide-open front viewing gallery — zero timing work needed!"),
            ("DO NOT GLUE — Slide the two 2-color front consoles straight down into the front slots: ", "Slide the Brass Gear Window Console into the left front slot and the Brass Pressure Gauge Console into the right front slot, then rest the Navy Twist-Lock Cup Hub flat on the solid right shelf!"),
        ],
        page_break=False,
        img_width_in=4.45,
    )

    # ---- PAGE 3: Step 2 & Step 3 ----
    add_step_block(
        doc,
        "Step 2 — Lower the Flat Top Deck & Lock 4 Brass Quarter-Turn Bolts",
        step_imgs["Step_2"],
        [
            ("Lower the Flat Top Deck straight down onto the Boiler Base: ", "In one motion, the deck wraps 360° over the Wave Camshaft, locks BOTH front 2-color consoles captive under its front cornice brow, and traps the Navy Twist-Lock Cup Hub poking up on the right!"),
            ("Lock all 4 corner Quarter-Turn Brass Bolts (NO GLUE!): ", "Line up each bolt's two side wings with the keyhole slot in each corner, push the brass gear head flat against the deck, and twist 90° clockwise with your fingers (or a coin) until you feel the solid stop!"),
            ("Quick finger spin check: ", "Peek through the wide-open front gallery and flick the 18-Tooth Gear — all 7 golden cams spin silky-smooth right in front of your eyes!"),
        ],
        page_break=True,
        img_width_in=4.50,
    )

    add_step_block(
        doc,
        "Step 3 — Drop In the 1-Piece Crank Shaft & 1-Piece Back Compound Gear",
        step_imgs["Step_3"],
        [
            ("Drop the 1-Piece Main Crank Shaft into the tall upper cradles: ", "Put its big 24-Tooth Gear on the LEFT so it meshes right down into the 18-Tooth Camshaft Gear below it, with both smooth round shaft sections resting neatly inside the tall round cradles."),
            ("DO NOT GLUE — Drop the 1-Piece Back Compound Gear into the rear cradles: ", "Its angled cone gear points FORWARD toward the Crank Shaft and its flat 16-Tooth gear sits in the back slot, supported by smooth round bearings on BOTH its front and back ends!"),
        ],
        page_break=False,
        img_width_in=4.50,
    )

    # ---- PAGE 4: Step 4 & Step 5 ----
    add_step_block(
        doc,
        "Step 4 — Tuck In the Atom Spindle & Lock the Left Gearbox Hood",
        step_imgs["Step_4"],
        [
            ("Slide the 1-Piece Atom Spindle up into the underside of the Gearbox Hood: ", "Push its split square top post straight up through the round top hole on the Left Tower until its angled cone gear rests inside the dome. (Pro Tip: you can click the Open Meridian Cradle onto that top post right now if you want them locked together in your hand before lowering the Hood, or wait until Step 8!)"),
            ("Lower the Gearbox Hood straight down over both upper shafts: ", "Its built-in upper bearing caps clamp the Crank Shaft and Back Compound Gear 360° shut!"),
            ("DO NOT GLUE — Lock the last 2 Brass Quarter-Turn Bolts: ", "Drop the remaining 2 brass bolts into the front-left and mid-right hood tabs and twist each one 90° clockwise until snug."),
        ],
        page_break=True,
        img_width_in=4.50,
    )

    add_step_block(
        doc,
        "Step 5 — Add the Hand-Crank, 7 Pistons & 2 Back Skyline Gears — Then TEST!",
        step_imgs["Step_5"],
        [
            ("Click the Victorian Hand-Crank together & push into the left side: ", "Slip the contoured Turned Brass Grip onto the long Captive Handle Pin, click the pin into the outer end of the S-Curve Crank, then push the crank's square click-tip straight into the left side of the gearbox until it snaps snug."),
            ("DO NOT GLUE — Click the 2 Back Skyline Gears onto the Gearbox Hood's Rear Bridge: ", "Hold the BIG 24-Tooth Gear against the left bridge hole and push a short Captive Brass Axle Pin straight through from the front until it clicks behind the bridge. Repeat on the right bridge hole with the MEDIUM 20-Tooth Gear — impossible to sag or fall out!"),
            ("Seat the Countersunk Brass Piston Plate, drop in all 7 Golden Wave Pistons & TEST-CRANK! ", "Drop the riveted brass base plate flush into the countersunk front deck recess, drop all 7 flat-bottom pistons straight through its 7 turned brass collars, and crank! Watch the cams turn in the open gallery, the bevel gears mesh inside the Gothic arch, and all 7 pistons ripple smoothly!"),
        ],
        page_break=False,
        img_width_in=4.45,
    )

    # ---- PAGE 5: Step 6 & Step 7 ----
    add_step_block(
        doc,
        "Step 6 — Drop Both Name Banners Into the Sign & Seat It on the Deck!",
        step_imgs["Step_6"],
        [
            ("Lay the Riveted Navy Sign Frame flat on its back on your desk: ", "Drop the MISS ZEPP banner into the tall upper pocket and TEAM VELOCITY / 7TH GRADE SCIENCE into the lower pocket — zero fighting with tight tracks! (Add one tiny drop of glue behind each banner if you want them permanent, or leave them swappable.)"),
            ("Drop the clean finished Sign straight down into the two deck sockets: ", "Both chunky Navy legs slide smoothly into the deck right in front of the already-spinning brass Skyline gears, framing their golden teeth cleanly above MISS ZEPP!"),
        ],
        page_break=True,
        img_width_in=4.45,
    )

    add_step_block(
        doc,
        "Step 7 — Twist-Lock the Tesla Cellular Lab Pen Cup on the Right",
        step_imgs["Step_7"],
        [
            ("Twist-lock the Brass Tesla Cellular Lab Cage onto the Navy Hub: ", "Lower the hexagonal brass cage straight over the 3-lug Navy Twist-Lock Hub rotated slightly counterclockwise until it seats flat on the deck, then twist clockwise until it hits the crisp stop with a flat cellular window facing dead-front! (You can twist it right off anytime to swap in other subject cups!)"),
            ("NO GLUE NEEDED — Drop the Smooth Midnight Navy Hex Liner straight inside: ", "It seats neatly inside the brass cage and tucks invisibly beneath the single beveled hexagonal brass crown rim so deep navy glows cleanly through every organic science cell!"),
        ],
        page_break=False,
        img_width_in=4.45,
    )

    # ---- PAGE 6: Step 8 + Classroom Demo Celebration Box ----
    add_step_block(
        doc,
        "Step 8 — Add the Open Meridian Cradle & Rest the Geared Atom Globe!",
        step_imgs["Step_8"],
        [
            ("Click-lock the Open Brass Meridian Cradle straight down onto the Left Tower post: ", "Line up the square socket underneath the pedestal with the split square brass post sticking out of the Left Tower and push down firmly until you hear a crisp CLICK! That internal snap-lock permanently holds both the Cradle AND the Atom Spindle captive right on the smooth Navy collar ring so neither can ever slip or fall out!"),
            ("Gently fan open the 4 Geared Atom Rings: ", "Twist each nested inner ring a quarter-turn by hand until the flat piece opens into a full 3D orbital atom sphere with tiny gear teeth and beads all around the outer ring."),
            ("DO NOT GLUE THE ATOM GLOBE! ", "Simply set its two outer brass side pins right down into the two open U-shaped pillow saddles on the Meridian Cradle! It stays rock-steady while spinning AND Miss Zepp can lift it right off anytime as a handheld fidget spinner!"),
        ],
        page_break=True,
        img_width_in=5.00,
    )

    p_sp2 = doc.add_paragraph()
    p_sp2.paragraph_format.space_after = Pt(4)
    add_callout_box(
        doc,
        "Mission Accomplished! Show Miss Zepp Her 4-Action Classroom Science Automaton:",
        [
            "1. Silky Victorian S-Curve Hand-Crank: Elevated over a full inch above the desk with a chunky turned free-spinning brass grip — smooth enough for 7th graders to crank all day long!",
            "2. Open Exhibition Cam Gallery & Countersunk Brass Piston Rail: All 7 golden wave cams turn in full daylight behind the wide-open front gallery while 7 pistons dance up through the countersunk riveted brass rail, flanked by snap-in 2-color Gear Window & Pressure Gauge consoles!",
            "3. Gothic Bevel-Gear Arch, Geared Side-Pinned Atom & Twist-Lock Tesla Cellular Cup: Watch the 45° golden bevel gears drive the wide-open Atom through the pointed Gothic window while the ribbed hexagonal Tesla Cellular Lab cup locks firmly on the right!",
            "4. 100% Tool-Free Quarter-Turn Brass Clamshell: Twist the 6 chunky brass bolts a quarter-turn anytime to peek inside the real clockwork gearbox — Merry Christmas to Miss Zepp from Mags!  (Support: https://cosplaydad3d.web.app)",
        ],
        bg_hex="F0FBF5",
        border_hex="0E7442",
        title_rgb=RGB_GREEN,
    )

    # Mandatory Zero-Jargon Self-Check
    full_txt = "\n".join(p.text for p in doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                full_txt += "\n" + c.text
    low = full_txt.lower()
    for bad in BANNED_GUIDE_JARGON:
        if bad in low:
            raise ValueError(f"Banned jargon '{bad}' detected in Word Build Guide!")
    print("[MW_229 v4] Zero-jargon playbook audit PASSED (0 banned terms)!")

    docx_path = GUIDE_DIR / "MW_229_Miss_Zepp_Easy_Build_Guide.docx"
    pdf_path = GUIDE_DIR / "MW_229_Miss_Zepp_Easy_Build_Guide.pdf"
    doc.save(docx_path)
    export_docx_to_pdf_word_com(docx_path, pdf_path)
    print(f"[MW_229 v4] Saved Word Build Guide -> {docx_path}")
    print(f"[MW_229 v4] Saved PDF Build Guide  -> {pdf_path}")
    return docx_path, pdf_path


if __name__ == "__main__":
    imgs, proof = annotate_all_steps()
    build_word_guide(imgs)
    print(f"[MW_229 v4] Visual QA Proof Sheet -> {proof}")
