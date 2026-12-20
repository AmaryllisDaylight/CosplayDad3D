#!/usr/bin/env python3
"""
@CosplayDad3D — Realistic MakerWorld UI & Catalog Mockup Renderer
=================================================================
Generates realistic visual mockups of how the `@CosplayDad3D` MakerWorld
catalog looks BEFORE vs. AFTER the Cover System v2.0 refresh, using the
real MakerWorld model titles, download/like/print counts, Customizer flags,
existing live v1 covers, and staged v2 covers:

  1. `01_Desktop_MakerWorld_Profile_BEFORE.jpg`  (Full 24-model MakerWorld Web profile UI — current live)
  2. `02_Desktop_MakerWorld_Profile_AFTER.jpg`   (Full 24-model MakerWorld Web profile UI — new v2 covers)
  3. `03_Desktop_Profile_SideBySide_Compare.jpg` (Direct side-by-side MakerWorld viewport comparison)
  4. `04_Mobile_BambuHandy_3x4_Feed_BEFORE_vs_AFTER.jpg` (2 realistic phone mockups comparing 3:4 App feeds)
  5. `05_Large_Comparison_P1_Baubles_And_P2_Sitters.jpg` (Large MakerWorld card Before/After for P1 & P2)
  6. `06_Large_Comparison_P3_Tabletop_And_P4_All.jpg`    (Large MakerWorld card Before/After for P3 & P4)
  7. `07_MakerWorld_Category_Rows_Showcase.jpg`          (4 category rows showing accent color + sibling pop)
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import path_config  # noqa: E402
from cover_style_engine import CATEGORY_THEMES  # noqa: E402
from refresh_makerworld_covers_v2 import STAGING_ROOT, build_catalog_entries, TT03_HERO_DEFAULT  # noqa: E402

ROOT = path_config.find_drive_root()
FONT_BAHNSCHRIFT = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_SEGOE = r"C:\Windows\Fonts\segoeui.ttf"
FONT_SEGOE_B = r"C:\Windows\Fonts\segoeuib.ttf"

# Real MakerWorld titles & latest Dec 15 snapshot metrics from CosplayDad3D_Social_Tracking_Log.xlsx
LIVE_META: dict[str, dict[str, Any]] = {
    "MW_31": {"title": "Print-in-Place European 4-in-1 Chainmail Sheet", "dl": 54, "likes": 26, "prints": 5, "customizer": False, "cat_tag": "Cosplay"},
    "MW_18": {"title": "Botanical Filigree Christmas Tree Bauble Ornament", "dl": 25, "likes": 12, "prints": 15, "customizer": False, "cat_tag": "Ornaments"},
    "MW_19": {"title": "Cat Butt Filigree Christmas Bauble - Tree Prank!", "dl": 15, "likes": 7, "prints": 11, "customizer": False, "cat_tag": "Ornaments"},
    "TT_03": {"title": "Parametric Miniature Base Size Converters & Rings", "dl": 12, "likes": 5, "prints": 7, "customizer": True, "cat_tag": "Mini Utility"},
    "PAR_01": {"title": "Custom Word Hype Chain & Award Medallion Maker", "dl": 8, "likes": 4, "prints": 3, "customizer": True, "cat_tag": "Parametric"},
    "TT_04": {"title": "Custom Miniature Display Plinths & Flight Stands", "dl": 6, "likes": 2, "prints": 4, "customizer": True, "cat_tag": "Mini Utility"},
    "MW_30": {"title": "Sneaky Middle Finger Filigree Christmas Bauble!", "dl": 5, "likes": 2, "prints": 3, "customizer": False, "cat_tag": "Ornaments"},
    "TT_02": {"title": "1.Parametric Wargaming Movement Trays (15-170mm)", "dl": 4, "likes": 0, "prints": 2, "customizer": True, "cat_tag": "Mini Utility"},
    "TT_01": {"title": "Universal Miniature Bases Generator (15-170mm)", "dl": 3, "likes": 1, "prints": 0, "customizer": True, "cat_tag": "Mini Utility"},
    "MW_71": {"title": "Mini TBR Arched Bookshelf & Sticker Book Keychains", "dl": 2, "likes": 0, "prints": 0, "customizer": True, "cat_tag": "Parametric"},
    "MW_78": {"title": "Happy Baby Dragon on Back - Bookshelf Book Cradle", "dl": 2, "likes": 2, "prints": 0, "customizer": False, "cat_tag": "Shelf Sitter"},
    "MW_74": {"title": "Baby Dragon Nest in Book - Carved Tome Book Nook", "dl": 1, "likes": 2, "prints": 0, "customizer": False, "cat_tag": "Shelf Sitter"},
    "MW_50AL": {"title": "Cyberpunk Circuit Cosplay Bracer (1\" Strap Slots)", "dl": 1, "likes": 4, "prints": 0, "customizer": False, "cat_tag": "Cosplay"},
    "MW_64": {"title": "Medieval Dragon Door Knocker + Hidden Wall Cleat", "dl": 1, "likes": 0, "prints": 0, "customizer": False, "cat_tag": "Cosplay/Prop"},
    "MW_66": {"title": "Lumine Inteyvat Hair Flowers - 5-in-1 Wig Mount", "dl": 1, "likes": 1, "prints": 0, "customizer": False, "cat_tag": "Cosplay"},
    "MW_35": {"title": "EmberCore Holy Hand Grenade - LED Cosplay Prop", "dl": 1, "likes": 2, "prints": 1, "customizer": False, "cat_tag": "LED Prop"},
    "MW_28": {"title": "Demonic Skull Runic Battle Hammer Prop", "dl": 1, "likes": 2, "prints": 0, "customizer": False, "cat_tag": "Cosplay"},
    "MW_91": {"title": "Curled-Tentacle Shelf Octopus - Ledge Sitter", "dl": 0, "likes": 2, "prints": 0, "customizer": False, "cat_tag": "Shelf Sitter"},
    "MW_94": {"title": "Kinetic Blooming Lotus Tea Lamp - Planetary Gears", "dl": 0, "likes": 0, "prints": 0, "customizer": False, "cat_tag": "Lamps / LED"},
    "MW_99": {"title": "Baroque Ponytail Hair Crest — Curved Wig Pin Rig", "dl": 0, "likes": 1, "prints": 0, "customizer": False, "cat_tag": "Cosplay"},
    "MW_70": {"title": "Studio Prop, Weapon & Ornament Cradle Suite", "dl": 0, "likes": 0, "prints": 0, "customizer": True, "cat_tag": "Parametric"},
    "MW_69": {"title": "Customizable Snowflake Ornament Generator + 6Pack", "dl": 0, "likes": 0, "prints": 0, "customizer": True, "cat_tag": "Ornaments"},
    "MW_82": {"title": "Sleeping Shelf Highland Cow - Ledge Sitter", "dl": 0, "likes": 1, "prints": 0, "customizer": False, "cat_tag": "Shelf Sitter"},
    "MW_83": {"title": "Floppy-Eared Basset Hound Pup - Shelf Sitter", "dl": 0, "likes": 1, "prints": 0, "customizer": False, "cat_tag": "Shelf Sitter"},
}

# Realistic MakerWorld "Newest First" profile display order (matching actual upload timeline!)
PROFILE_ORDER = [
    "MW_83", "MW_82", "MW_99", "MW_64",
    "MW_50AL", "MW_66", "MW_94", "MW_70",
    "MW_91", "MW_78", "MW_74", "MW_71",
    "MW_69", "MW_30", "MW_19", "MW_18",
    "TT_03", "TT_04", "TT_02", "PAR_01",
    "TT_01", "MW_35", "MW_28", "MW_31",
]


def load_ui_font(sz: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_SEGOE_B if bold else FONT_SEGOE
    try:
        return ImageFont.truetype(path, sz)
    except Exception:
        return ImageFont.truetype(FONT_BAHNSCHRIFT, sz)


def load_din(sz: int, weight: int = 700, width: int = 86) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_BAHNSCHRIFT, sz)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def fit_rounded(img_path: Path, w: int, h: int, radius: int = 12) -> Image.Image:
    im = ImageOps.exif_transpose(Image.open(img_path)).convert("RGB")
    fitted = ImageOps.fit(im, (w, h), Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w, h], radius=radius, fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(fitted, (0, 0), mask)
    return out


def truncate_text(text: str, font: ImageFont.FreeTypeFont, max_w: int) -> str:
    if (font.getbbox(text)[2] - font.getbbox(text)[0]) <= max_w:
        return text
    out = text
    while len(out) > 4 and (font.getbbox(out + "...")[2] - font.getbbox(out + "...")[0]) > max_w:
        out = out[:-1]
    return out.rstrip() + "..."


def build_model_map() -> dict[str, dict[str, Any]]:
    entries = build_catalog_entries(TT03_HERO_DEFAULT)
    prio_names = {
        1: "P1_Ornaments_Baubles",
        2: "P2_Shelf_Book_Sitters",
        3: "P3_Miniature_Utility",
        4: "P4_Everything_Else",
    }
    m: dict[str, dict[str, Any]] = {}
    for e in entries:
        mid = e["model_id"]
        meta = LIVE_META[mid]
        before_web = Path(e["before_web"])
        if e["changed"]:
            p_dir = STAGING_ROOT / prio_names[e["priority"]] / mid
            after_web = p_dir / "01_Cover_Web_4x3_2400x1800.jpg"
            after_app = p_dir / "02_Cover_App_3x4_1800x2400.jpg"
            before_app = Path(e["target_app"])
        else:
            after_web = before_web
            after_app = before_web
            before_app = before_web

        m[mid] = {
            **e,
            "mw_title": meta["title"],
            "dl": meta["dl"],
            "likes": meta["likes"],
            "prints": meta["prints"],
            "customizer": meta["customizer"],
            "cat_tag": meta["cat_tag"],
            "before_web": before_web,
            "after_web": after_web,
            "before_app": before_app,
            "after_app": after_app,
        }
    return m


def draw_mw_card(
    canvas: Image.Image,
    x: int,
    y: int,
    card_w: int,
    img_path: Path,
    item: dict[str, Any],
    aspect_h_ratio: float = 0.75,
    dark_mode: bool = False,
    show_cat_pill: bool = False,
) -> int:
    """Draws a realistic MakerWorld model card (image + badges + title + author/metrics) and returns total card height."""
    img_h = int(round(card_w * aspect_h_ratio))
    rad = max(8, int(card_w * 0.032))
    text_pad_x = max(8, int(card_w * 0.03))
    footer_h = max(62, int(card_w * 0.22))
    total_h = img_h + footer_h

    draw = ImageDraw.Draw(canvas)
    bg_card = (28, 31, 38) if dark_mode else (255, 255, 255)
    bdr_card = (46, 51, 62) if dark_mode else (228, 232, 238)
    title_col = (242, 246, 252) if dark_mode else (24, 28, 36)
    sub_col = (146, 156, 172) if dark_mode else (108, 118, 134)

    # Card container
    draw.rounded_rectangle([x, y, x + card_w, y + total_h], radius=rad, fill=bg_card, outline=bdr_card, width=1)

    # Cover image clipped to top rounded corners
    if img_path.exists():
        thumb = fit_rounded(img_path, card_w, img_h, radius=rad)
        # Flatten bottom corners of thumbnail slightly so card footer joins flush
        raw_fit = ImageOps.fit(ImageOps.exif_transpose(Image.open(img_path)).convert("RGB"), (card_w, img_h), Image.Resampling.LANCZOS)
        canvas.paste(thumb, (x, y), thumb)
        canvas.paste(raw_fit.crop((0, img_h - rad, card_w, img_h)), (x, y + img_h - rad))

    # Realistic MakerWorld overlay badges (tiny green Customize icon in bottom-left of image if .scad!)
    if item["customizer"]:
        f_b = load_ui_font(max(10, int(card_w * 0.036)), bold=True)
        b_txt = "Customize"
        bb = f_b.getbbox(b_txt)
        bw = (bb[2] - bb[0]) + 14
        bh = (bb[3] - bb[1]) + 8
        bx0, by0 = x + 8, y + img_h - bh - 8
        draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=bh // 2, fill=(0, 174, 66))
        draw.text((bx0 + 7 - bb[0], by0 + 4 - bb[1]), b_txt, font=f_b, fill=(255, 255, 255))

    # Optional subtle category accent indicator dot (used in category review sheets)
    if show_cat_pill:
        theme = CATEGORY_THEMES[item["category"]]
        f_b = load_ui_font(max(10, int(card_w * 0.036)), bold=True)
        c_txt = theme.accent_name.upper()
        bb = f_b.getbbox(c_txt)
        bw = (bb[2] - bb[0]) + 14
        bh = (bb[3] - bb[1]) + 8
        bx0, by0 = x + card_w - bw - 8, y + img_h - bh - 8
        draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=bh // 2, fill=theme.pill_bg)
        draw.text((bx0 + 7 - bb[0], by0 + 4 - bb[1]), c_txt, font=f_b, fill=theme.pill_fg)

    # Title + metrics footer
    f_title = load_ui_font(max(12, int(card_w * 0.044)), bold=True)
    f_meta = load_ui_font(max(11, int(card_w * 0.036)), bold=False)

    t_str = truncate_text(item["mw_title"], f_title, card_w - 2 * text_pad_x)
    draw.text((x + text_pad_x, y + img_h + int(footer_h * 0.14)), t_str, font=f_title, fill=title_col)

    # Author + Download/Like/Print metrics line (real MakerWorld card layout)
    meta_y = y + img_h + int(footer_h * 0.56)
    draw.ellipse([x + text_pad_x, meta_y + 1, x + text_pad_x + 14, meta_y + 15], fill=(22, 163, 74))
    draw.text((x + text_pad_x + 19, meta_y), "@CosplayDad3D", font=f_meta, fill=sub_col)

    stats_str = f"DL {item['dl']}   Like {item['likes']}"
    sb = f_meta.getbbox(stats_str)
    sw = sb[2] - sb[0]
    draw.text((x + card_w - text_pad_x - sw, meta_y), stats_str, font=f_meta, fill=sub_col)

    return total_h


def render_desktop_profile(
    models: dict[str, dict[str, Any]],
    mode: str,  # "BEFORE" or "AFTER"
    out_path: Path,
) -> Path:
    """Render a realistic full-width 4-column MakerWorld Desktop profile page mockup."""
    W = 1920
    pad_x = 64
    cols = 4
    gap_x = 24
    gap_y = 26
    card_w = (W - 2 * pad_x - (cols - 1) * gap_x) // cols
    img_h = int(round(card_w * 0.75))
    footer_h = max(62, int(card_w * 0.22))
    card_h = img_h + footer_h

    nav_h = 64
    banner_h = 205
    tabs_h = 54
    rows = (len(PROFILE_ORDER) + cols - 1) // cols
    H = nav_h + banner_h + tabs_h + rows * (card_h + gap_y) + 60

    # Authentic MakerWorld clean light-grey page canvas (#F4F6F9) so dark covers pop just like on real MakerWorld!
    canvas = Image.new("RGB", (W, H), (244, 246, 249))
    draw = ImageDraw.Draw(canvas)

    # 1. Top MakerWorld Navbar
    draw.rectangle([0, 0, W, nav_h], fill=(255, 255, 255))
    draw.line([(0, nav_h - 1), (W, nav_h - 1)], fill=(226, 230, 236), width=1)
    draw.rounded_rectangle([pad_x, 16, pad_x + 32, 48], radius=8, fill=(0, 174, 66))
    draw.text((pad_x + 9, 18), "M", font=load_ui_font(20, bold=True), fill=(255, 255, 255))
    draw.text((pad_x + 42, 18), "MakerWorld", font=load_ui_font(22, bold=True), fill=(22, 26, 34))
    # Search bar
    draw.rounded_rectangle([320, 14, 960, 50], radius=18, fill=(241, 244, 248), outline=(222, 226, 234))
    draw.text((344, 22), "Search 3D models, @CosplayDad3D...", font=load_ui_font(15), fill=(130, 138, 152))

    # Mode Status Badge (top-right of navbar so BEFORE vs AFTER is unmistakable)
    is_after = mode == "AFTER"
    pill_c = (0, 174, 66) if is_after else (196, 62, 62)
    pill_t = "AFTER — NEW COVER SYSTEM v2.0 (21 UPDATED + 3 OUTLIERS)" if is_after else "BEFORE — CURRENT LIVE MAKERWORLD PROFILE (24 MODELS)"
    f_pill = load_ui_font(15, bold=True)
    pb = f_pill.getbbox(pill_t)
    pw = (pb[2] - pb[0]) + 28
    draw.rounded_rectangle([W - pad_x - pw, 15, W - pad_x, 49], radius=17, fill=pill_c)
    draw.text((W - pad_x - pw + 14, 22), pill_t, font=f_pill, fill=(255, 255, 255))

    # 2. Creator Profile Header Banner (dark studio gradient band)
    by0 = nav_h
    draw.rectangle([0, by0, W, by0 + banner_h], fill=(20, 24, 33))
    # Subtle accent bar at bottom of banner
    draw.rectangle([0, by0 + banner_h - 4, W, by0 + banner_h], fill=(0, 174, 66) if is_after else (56, 72, 92))
    # Avatar circle
    ax, ay, ar = pad_x + 56, by0 + 100, 52
    draw.ellipse([ax - ar, ay - ar, ax + ar, ay + ar], fill=(20, 202, 118), outline=(255, 255, 255), width=3)
    draw.text((ax - 30, ay - 20), "CD3D", font=load_din(30, 700, 84), fill=(7, 24, 15))

    # Profile Name & Bio
    draw.text((pad_x + 132, by0 + 44), "@CosplayDad3D", font=load_ui_font(34, bold=True), fill=(250, 252, 255))
    draw.rounded_rectangle([pad_x + 410, by0 + 52, pad_x + 505, by0 + 82], radius=14, fill=(38, 46, 62), outline=(245, 206, 87), width=2)
    draw.text((pad_x + 426, by0 + 57), "Level 13", font=load_ui_font(15, bold=True), fill=(245, 206, 87))
    draw.text(
        (pad_x + 132, by0 + 94),
        "Cosplay armor & LED props, parametric tabletop utilities, shelf companions & heirloom holiday ornaments.",
        font=load_ui_font(17),
        fill=(182, 192, 210),
    )

    # Stats row
    stats = [("24", "Models"), ("142+", "Downloads"), ("75+", "Likes"), ("51+", "Prints"), ("10", "Followers")]
    sx = pad_x + 132
    for val, lbl in stats:
        draw.text((sx, by0 + 132), val, font=load_ui_font(22, bold=True), fill=(250, 252, 255))
        vw = load_ui_font(22, bold=True).getbbox(val)[2]
        draw.text((sx + vw + 8, by0 + 138), lbl, font=load_ui_font(16), fill=(150, 162, 180))
        sx += vw + 120

    # Category color legend on right side of AFTER banner
    if is_after:
        lx = W - pad_x - 620
        draw.text((lx, by0 + 46), "CATEGORY ACCENT SYSTEM v2.0", font=load_ui_font(14, bold=True), fill=(168, 178, 196))
        cx = lx
        cy = by0 + 76
        for idx, k in enumerate(["ornaments", "shelf_sitters", "mini_utility", "cosplay_props", "lamps_led"]):
            th = CATEGORY_THEMES[k]
            row_i, col_i = divmod(idx, 3)
            px = lx + col_i * 206
            py = cy + row_i * 38
            draw.rounded_rectangle([px, py, px + 194, py + 28], radius=14, fill=(32, 37, 48), outline=th.pill_bg, width=2)
            draw.ellipse([px + 10, py + 8, px + 22, py + 20], fill=th.pill_bg)
            draw.text((px + 30, py + 5), f"{th.label.split('/')[0].strip()}", font=load_ui_font(13, bold=True), fill=(238, 242, 250))

    # 3. Profile Sub-Tabs
    ty0 = by0 + banner_h
    draw.rectangle([0, ty0, W, ty0 + tabs_h], fill=(255, 255, 255))
    draw.line([(0, ty0 + tabs_h - 1), (W, ty0 + tabs_h - 1)], fill=(224, 228, 234), width=1)
    tabs = [("Models (24)", True), ("Collections", False), ("Makes", False), ("About", False)]
    tx = pad_x
    for tname, active in tabs:
        ft = load_ui_font(17, bold=active)
        draw.text((tx, ty0 + 15), tname, font=ft, fill=(0, 174, 66) if active else (100, 110, 126))
        tw = ft.getbbox(tname)[2]
        if active:
            draw.rectangle([tx, ty0 + tabs_h - 3, tx + tw, ty0 + tabs_h], fill=(0, 174, 66))
        tx += tw + 42

    # 4. 4-Column MakerWorld Model Card Grid
    grid_y0 = ty0 + tabs_h + 26
    for i, mid in enumerate(PROFILE_ORDER):
        item = models[mid]
        r, c = divmod(i, cols)
        cx = pad_x + c * (card_w + gap_x)
        cy = grid_y0 + r * (card_h + gap_y)
        img_p = item["after_web"] if is_after else item["before_web"]
        draw_mw_card(canvas, cx, cy, card_w, img_p, item, aspect_h_ratio=0.75, dark_mode=False)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "JPEG", quality=92, optimize=True)
    print(f"Saved {out_path.name} ({W}x{H})")
    return out_path


def render_side_by_side_desktop(before_path: Path, after_path: Path, out_path: Path) -> Path:
    """Side-by-side realistic desktop MakerWorld profile comparison."""
    b_im = Image.open(before_path).convert("RGB")
    a_im = Image.open(after_path).convert("RGB")
    col_w = 1140
    scale = col_w / float(b_im.width)
    col_h = int(round(b_im.height * scale))
    b_rs = b_im.resize((col_w, col_h), Image.Resampling.LANCZOS)
    a_rs = a_im.resize((col_w, col_h), Image.Resampling.LANCZOS)

    pad = 30
    hdr = 74
    W = pad * 3 + col_w * 2
    H = hdr + col_h + pad
    canvas = Image.new("RGB", (W, H), (18, 21, 28))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 18), "MAKERWORLD DESKTOP PROFILE — SIDE-BY-SIDE BEFORE vs. AFTER (ALL 24 MODELS)", font=load_din(34, 700, 86), fill=(246, 249, 255))

    canvas.paste(b_rs, (pad, hdr))
    canvas.paste(a_rs, (pad * 2 + col_w, hdr))
    draw.rectangle([pad, hdr, pad + col_w, hdr + col_h], outline=(196, 72, 72), width=3)
    draw.rectangle([pad * 2 + col_w, hdr, pad * 2 + col_w * 2, hdr + col_h], outline=(20, 202, 118), width=3)

    canvas.save(out_path, "JPEG", quality=92, optimize=True)
    print(f"Saved {out_path.name} ({W}x{H})")
    return out_path


def render_mobile_bambu_handy(models: dict[str, dict[str, Any]], out_path: Path) -> Path:
    """Two side-by-side iPhone / Bambu Handy TRUE 3:4 App feed mockups (BEFORE vs. AFTER)."""
    # 6 flagship models in a 2-col TRUE 3:4 (1.333) mobile feed (3 baubles, Basset, Cow, Knight Converters)
    feed_ids = ["MW_19", "MW_18", "MW_30", "MW_83", "MW_82", "TT_03"]
    phone_w, phone_h = 840, 1980
    pad = 50
    hdr_h = 84
    W = pad * 3 + phone_w * 2
    H = hdr_h + phone_h + pad

    canvas = Image.new("RGB", (W, H), (16, 19, 26))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 20), "BAMBU HANDY MOBILE APP (TRUE 3:4 VERTICAL COVERS) — BEFORE vs. AFTER", font=load_din(36, 700, 86), fill=(246, 249, 255))

    for p_idx, (mode, border_c, badge_txt) in enumerate([
        ("BEFORE", (196, 72, 72), "CURRENT MOBILE FEED (3:4)"),
        ("AFTER", (20, 202, 118), "NEW v2 MOBILE FEED (3:4)"),
    ]):
        px = pad + p_idx * (phone_w + pad)
        py = hdr_h
        draw.rounded_rectangle([px, py, px + phone_w, py + phone_h], radius=54, fill=(28, 32, 42), outline=border_c, width=4)
        sx0, sy0, sw, sh = px + 22, py + 22, phone_w - 44, phone_h - 44
        draw.rounded_rectangle([sx0, sy0, sx0 + sw, sy0 + sh], radius=38, fill=(245, 247, 250))

        draw.rounded_rectangle([sx0 + sw // 2 - 72, sy0 + 12, sx0 + sw // 2 + 72, sy0 + 38], radius=13, fill=(14, 16, 20))
        draw.text((sx0 + 34, sy0 + 16), "9:41", font=load_ui_font(16, bold=True), fill=(24, 28, 36))

        draw.text((sx0 + 26, sy0 + 56), "@CosplayDad3D", font=load_ui_font(26, bold=True), fill=(20, 24, 32))
        f_b = load_ui_font(14, bold=True)
        bb = f_b.getbbox(badge_txt)
        bw = (bb[2] - bb[0]) + 22
        draw.rounded_rectangle([sx0 + sw - 26 - bw, sy0 + 58, sx0 + sw - 26, sy0 + 88], radius=15, fill=border_c)
        draw.text((sx0 + sw - 26 - bw + 11, sy0 + 64), badge_txt, font=f_b, fill=(255, 255, 255))

        g_pad = 22
        g_gap = 18
        cw = (sw - 2 * g_pad - g_gap) // 2
        cur_y = sy0 + 108
        last_h = 0
        for idx, mid in enumerate(feed_ids):
            r, c = divmod(idx, 2)
            cx = sx0 + g_pad + c * (cw + g_gap)
            if c == 0 and r > 0:
                cur_y += last_h + 18
            item = models[mid]
            img_p = item["after_app"] if mode == "AFTER" else item["before_app"]
            # TRUE 3:4 vertical aspect ratio (4/3 = 1.333) so 100% of header + hero + bottom pills show!
            last_h = draw_mw_card(canvas, cx, cur_y, cw, img_p, item, aspect_h_ratio=4.0 / 3.0, dark_mode=False)

    canvas.save(out_path, "JPEG", quality=92, optimize=True)
    print(f"Saved {out_path.name} ({W}x{H})")
    return out_path


def render_large_before_after_cards(
    models: dict[str, dict[str, Any]],
    sections: list[tuple[str, list[str]]],
    out_path: Path,
    page_title: str,
) -> Path:
    """Large, crystal-clear MakerWorld card Before -> After visual comparison sheet."""
    card_w = 400
    img_h = int(round(card_w * 0.75))
    footer_h = max(62, int(card_w * 0.22))
    card_h = img_h + footer_h

    pad = 40
    info_w = 470
    arrow_w = 64
    row_gap = 24
    sec_hdr_h = 54
    top_hdr_h = 80

    # Two-column layout if total items > 10, else single wide showcase column with big 420px cards!
    total_items = sum(len(ids) for _, ids in sections)
    if total_items <= 9:
        card_w = 420
        img_h = int(round(card_w * 0.75))
        footer_h = max(66, int(card_w * 0.22))
        card_h = img_h + footer_h
        W = pad * 2 + info_w + card_w + arrow_w + card_w
        H = top_hdr_h + len(sections) * (sec_hdr_h + 12) + total_items * (card_h + row_gap) + pad
        canvas = Image.new("RGB", (W, H), (242, 245, 249))
        draw = ImageDraw.Draw(canvas)

        draw.rectangle([0, 0, W, top_hdr_h], fill=(20, 24, 33))
        draw.text((pad, 20), page_title, font=load_din(34, 700, 86), fill=(248, 250, 255))

        y = top_hdr_h + 18
        for sec_title, ids in sections:
            draw.rounded_rectangle([pad, y, W - pad, y + 42], radius=10, fill=(30, 36, 48))
            draw.text((pad + 18, y + 9), sec_title, font=load_din(22, 700, 86), fill=(245, 206, 87))
            # Clean column labels right-aligned in the section header bar (never covering the artwork!)
            bx_col = pad + info_w
            ax_col = bx_col + card_w + arrow_w
            draw.rounded_rectangle([bx_col, y + 7, bx_col + 190, y + 35], radius=14, fill=(196, 62, 62))
            draw.text((bx_col + 24, y + 12), "BEFORE (LIVE v1)", font=load_ui_font(13, bold=True), fill=(255, 255, 255))
            draw.rounded_rectangle([ax_col, y + 7, ax_col + 210, y + 35], radius=14, fill=(0, 174, 66))
            draw.text((ax_col + 22, y + 12), "AFTER (PROPOSED v2)", font=load_ui_font(13, bold=True), fill=(255, 255, 255))
            y += sec_hdr_h

            for mid in ids:
                item = models[mid]
                th = CATEGORY_THEMES[item["category"]]
                # Left info panel
                draw.rounded_rectangle([pad, y, pad + info_w - 24, y + card_h], radius=14, fill=(255, 255, 255), outline=(224, 228, 236))
                draw.rounded_rectangle([pad, y, pad + 12, y + card_h], radius=6, fill=th.pill_bg)

                # Accent pill
                f_cat = load_ui_font(13, bold=True)
                ct = f"{th.label.upper()}  •  {th.accent_name.upper()}"
                cb = f_cat.getbbox(ct)
                draw.rounded_rectangle([pad + 26, y + 20, pad + 26 + (cb[2] - cb[0]) + 20, y + 48], radius=14, fill=th.pill_bg)
                draw.text((pad + 36, y + 25), ct, font=f_cat, fill=th.pill_fg)

                draw.text((pad + 26, y + 62), f"{mid}: {item['short_name']}", font=load_ui_font(24, bold=True), fill=(20, 24, 32))
                draw.text((pad + 26, y + 98), truncate_text(item["mw_title"], load_ui_font(15), info_w - 64), font=load_ui_font(15), fill=(88, 98, 114))

                # Composition details
                spec = item["spec"]
                bullets = [
                    ("Layout:", f"{spec.layout.replace('_', ' ').title()} (~{spec.hero_scale_pct}% hero scale)"),
                    ("Lighting:", item["comp_summary"]),
                    ("Visual Fix:", item["comp_summary_2"]),
                    ("Stats:", f"{item['dl']} Downloads  •  {item['likes']} Likes  •  {item['prints']} Prints"),
                ]
                by = y + 142
                for k, v in bullets:
                    draw.text((pad + 26, by), k, font=load_ui_font(14, bold=True), fill=(36, 44, 58))
                    draw.text((pad + 110, by), truncate_text(v, load_ui_font(14), info_w - 146), font=load_ui_font(14), fill=(72, 82, 98))
                    by += 32

                # BEFORE Card (100% unobstructed artwork!)
                bx = pad + info_w
                draw_mw_card(canvas, bx, y, card_w, item["before_web"], item, aspect_h_ratio=0.75, dark_mode=False)

                # Arrow
                ax = bx + card_w + 14
                ay = y + card_h // 2
                draw.text((ax + 6, ay - 20), "->", font=load_din(34, 700, 84), fill=th.pill_bg)

                # AFTER Card (100% unobstructed artwork!)
                ax_card = bx + card_w + arrow_w
                draw_mw_card(canvas, ax_card, y, card_w, item["after_web"], item, aspect_h_ratio=0.75, dark_mode=False)
                draw.rounded_rectangle([ax_card, y, ax_card + card_w, y + card_h], radius=13, outline=th.pill_bg, width=3)

                y += card_h + row_gap
    else:
        # Compact 2-column paired grid for P3+P4 (13 items) so file height stays crisp and scannable!
        card_w = 340
        img_h = int(round(card_w * 0.75))
        footer_h = max(58, int(card_w * 0.22))
        card_h = img_h + footer_h
        info_w = 360
        arrow_w = 48
        W = pad * 2 + info_w + card_w + arrow_w + card_w
        H = top_hdr_h + len(sections) * (sec_hdr_h + 12) + total_items * (card_h + row_gap) + pad
        canvas = Image.new("RGB", (W, H), (242, 245, 249))
        draw = ImageDraw.Draw(canvas)

        draw.rectangle([0, 0, W, top_hdr_h], fill=(20, 24, 33))
        draw.text((pad, 20), page_title, font=load_din(32, 700, 86), fill=(248, 250, 255))

        y = top_hdr_h + 18
        for sec_title, ids in sections:
            draw.rounded_rectangle([pad, y, W - pad, y + 42], radius=10, fill=(30, 36, 48))
            draw.text((pad + 18, y + 9), sec_title, font=load_din(20, 700, 86), fill=(20, 202, 118))
            bx_col = pad + info_w
            ax_col = bx_col + card_w + arrow_w
            draw.rounded_rectangle([bx_col, y + 7, bx_col + 150, y + 35], radius=14, fill=(196, 62, 62))
            draw.text((bx_col + 16, y + 12), "BEFORE (LIVE)", font=load_ui_font(12, bold=True), fill=(255, 255, 255))
            draw.rounded_rectangle([ax_col, y + 7, ax_col + 170, y + 35], radius=14, fill=(0, 174, 66))
            draw.text((ax_col + 16, y + 12), "AFTER (NEW v2)", font=load_ui_font(12, bold=True), fill=(255, 255, 255))
            y += sec_hdr_h

            for mid in ids:
                item = models[mid]
                th = CATEGORY_THEMES[item["category"]]
                draw.rounded_rectangle([pad, y, pad + info_w - 20, y + card_h], radius=14, fill=(255, 255, 255), outline=(224, 228, 236))
                draw.rounded_rectangle([pad, y, pad + 10, y + card_h], radius=5, fill=th.pill_bg)

                f_cat = load_ui_font(12, bold=True)
                ct = f"{th.accent_name.upper()}  •  {th.label.split('/')[0].strip().upper()}"
                cb = f_cat.getbbox(ct)
                draw.rounded_rectangle([pad + 22, y + 18, pad + 22 + (cb[2] - cb[0]) + 18, y + 42], radius=12, fill=th.pill_bg)
                draw.text((pad + 31, y + 22), ct, font=f_cat, fill=th.pill_fg)

                draw.text((pad + 22, y + 54), f"{mid}: {item['short_name']}", font=load_ui_font(20, bold=True), fill=(20, 24, 32))
                draw.text((pad + 22, y + 84), truncate_text(item["mw_title"], load_ui_font(13), info_w - 52), font=load_ui_font(13), fill=(92, 102, 118))

                spec = item["spec"]
                by = y + 118
                for k, v in [
                    ("Layout:", f"{spec.layout.replace('_', ' ').title()} (~{spec.hero_scale_pct}%)"),
                    ("Change:", item["comp_summary"]),
                    ("Detail:", item["comp_summary_2"]),
                    ("Live:", f"{item['dl']} DLs  •  {item['likes']} Likes"),
                ]:
                    draw.text((pad + 22, by), k, font=load_ui_font(13, bold=True), fill=(36, 44, 58))
                    draw.text((pad + 86, by), truncate_text(v, load_ui_font(13), info_w - 118), font=load_ui_font(13), fill=(72, 82, 98))
                    by += 28

                bx = pad + info_w
                draw_mw_card(canvas, bx, y, card_w, item["before_web"], item, aspect_h_ratio=0.75, dark_mode=False)

                draw.text((bx + card_w + 10, y + card_h // 2 - 18), "->", font=load_din(28, 700, 84), fill=th.pill_bg)

                ax_card = bx + card_w + arrow_w
                draw_mw_card(canvas, ax_card, y, card_w, item["after_web"], item, aspect_h_ratio=0.75, dark_mode=False)
                draw.rounded_rectangle([ax_card, y, ax_card + card_w, y + card_h], radius=12, outline=th.pill_bg, width=3)

                y += card_h + row_gap

    canvas.save(out_path, "JPEG", quality=91, optimize=True)
    print(f"Saved {out_path.name} ({W}x{H})")
    return out_path


def render_category_rows(models: dict[str, dict[str, Any]], out_path: Path) -> Path:
    """Shows the 5 categories grouped in rows (as shoppers browse by collection/category) proving brand cohesion + sibling separation."""
    groups = [
        ("ornaments", "ORNAMENTS & BAUBLES — HEIRLOOM GOLD (#F5CE57)", ["MW_19", "MW_18", "MW_30", "MW_69"]),
        ("shelf_sitters", "SHELF & BOOK SITTERS — WARM AMBER (#EB7A14)", ["MW_83", "MW_82", "MW_91", "MW_74", "MW_78"]),
        ("mini_utility", "MINIATURE UTILITY & PARAMETRIC — EMERALD GREEN (#14CA76)", ["TT_01", "TT_03", "TT_02", "TT_04", "MW_71"]),
        ("cosplay_props", "COSPLAY ARMOR, PROPS & LED LAMPS — CYAN (#22D3EE) + MAGENTA (#F43F8E) + REAL-PHOTO OUTLIERS", ["MW_50AL", "MW_66", "MW_99", "MW_64", "MW_94"]),
    ]
    W = 1920
    pad = 48
    max_cols = 5
    gap = 20
    card_w = (W - 2 * pad - (max_cols - 1) * gap) // max_cols
    card_h = int(round(card_w * 0.75)) + max(62, int(card_w * 0.22))
    row_hdr = 44
    top_hdr = 74
    H = top_hdr + len(groups) * (row_hdr + card_h + 28) + 28

    canvas = Image.new("RGB", (W, H), (22, 25, 34))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 18), "CATEGORY COLLECTION VIEW — BRAND COHESION + ZERO SIBLING COLLISION (AFTER v2.0)", font=load_din(34, 700, 86), fill=(246, 249, 255))

    y = top_hdr + 10
    for cat_key, title, ids in groups:
        th = CATEGORY_THEMES[cat_key]
        draw.rounded_rectangle([pad, y + 6, pad + 14, y + 32], radius=4, fill=th.pill_bg)
        draw.text((pad + 24, y + 4), title, font=load_din(24, 700, 86), fill=th.subtitle_rgb)
        y += row_hdr
        for i, mid in enumerate(ids):
            cx = pad + i * (card_w + gap)
            item = models[mid]
            draw_mw_card(canvas, cx, y, card_w, item["after_web"], item, aspect_h_ratio=0.75, dark_mode=True, show_cat_pill=True)
        y += card_h + 28

    canvas.save(out_path, "JPEG", quality=92, optimize=True)
    print(f"Saved {out_path.name} ({W}x{H})")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Render realistic MakerWorld profile & card mockups")
    parser.add_argument("--artifact-dir", type=Path, required=True, help="Artifact directory to save renders into")
    args = parser.parse_args()

    out_art = args.artifact_dir / "mockup_renders"
    out_drive = STAGING_ROOT / "MakerWorld_Visual_Mockups" / "mockup_renders"
    out_art.mkdir(parents=True, exist_ok=True)
    out_drive.mkdir(parents=True, exist_ok=True)

    models = build_model_map()

    p1 = render_desktop_profile(models, "BEFORE", out_art / "01_Desktop_MakerWorld_Profile_BEFORE.jpg")
    p2 = render_desktop_profile(models, "AFTER", out_art / "02_Desktop_MakerWorld_Profile_AFTER.jpg")
    p3 = render_side_by_side_desktop(p1, p2, out_art / "03_Desktop_Profile_SideBySide_Compare.jpg")
    p4 = render_mobile_bambu_handy(models, out_art / "04_Mobile_BambuHandy_3x4_Feed_BEFORE_vs_AFTER.jpg")
    p5 = render_large_before_after_cards(
        models,
        [
            ("PRIORITY 1 — 3 FILIGREE BAUBLES", ["MW_19", "MW_18", "MW_30"]),
            ("PRIORITY 2 — 5 SHELF & BOOK SITTERS", ["MW_83", "MW_82", "MW_91", "MW_74", "MW_78"]),
        ],
        out_art / "05_Large_Comparison_P1_Baubles_And_P2_Sitters.jpg",
        "MAKERWORLD CARDS — PRIORITY 1 (BAUBLES) & PRIORITY 2 (SHELF SITTERS)",
    )
    p6 = render_large_before_after_cards(
        models,
        [
            ("PRIORITY 3 — 4 MINIATURE UTILITY", ["TT_01", "TT_03", "TT_02", "TT_04"]),
            ("PRIORITY 4 — 9 REMAINING MODELS", ["MW_69", "MW_70", "MW_71", "PAR_01", "MW_50AL", "MW_66", "MW_99", "MW_64", "MW_94"]),
        ],
        out_art / "06_Large_Comparison_P3_Tabletop_And_P4_All.jpg",
        "MAKERWORLD CARDS — PRIORITY 3 & PRIORITY 4 (13 MODELS)",
    )
    p7 = render_category_rows(models, out_art / "07_MakerWorld_Category_Rows_Showcase.jpg")

    for f in (p1, p2, p3, p4, p5, p6, p7):
        shutil.copy2(f, out_drive / f.name)

    print(f"\nAll 7 MakerWorld mockup renders saved to:\n  {out_art}\n  {out_drive}")


if __name__ == "__main__":
    main()
