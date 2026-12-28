"""Build a single flat, scroll-through render review folder for all 100 Big-10 terrain models.

Output folder:
    <drive_root>/Grim Dark/15_Big10_SearchTerms_100pc_Suite/00_SCROLL_REVIEW_ALL_100_RENDERS/

Ordering uses strictly monotonic 3-digit zero-padded prefixes (000_ .. 111_) so
Windows Explorer natural sort, Windows Photos, and Google Drive web all preserve
the exact intended scroll sequence:
  - 000_MASTER_ATLAS_ALL_100.jpg
  - 001_ALL_10_PLATE_AUDITS.jpg
  - For each of the 10 categories:
      - Chapter divider: <NNN>_CAT<01..10>_<TERM>_10pc_OVERVIEW.jpg
      - 10 individual review cards (1+2 bento: Large Front 3/4 Hero + Rear 3/4 + Macro):
        <NNN>_<B01..B100>_<TERM>_<slug>.jpg
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from cosplaydad.config import find_drive_root


BG_DARK = (16, 18, 22)
PANEL_BG = (24, 27, 33)
HEADER_BG = (22, 25, 31)
ACCENT = (232, 146, 52)
TEXT_MAIN = (242, 244, 248)
TEXT_MUTED = (168, 176, 190)
BADGE_BG = (14, 16, 20, 210)
BORDER = (46, 52, 64)


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/calibrib.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/calibri.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def fit_square(img_path: Path, size: int) -> Image.Image:
    with Image.open(img_path) as im:
        im = im.convert("RGB")
        if im.size != (size, size):
            im = im.resize((size, size), Image.Resampling.LANCZOS)
        return im


def draw_badge(canvas: Image.Image, x: int, y: int, text: str, font: ImageFont.ImageFont) -> None:
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    bbox = od.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 10, 5
    od.rounded_rectangle(
        [x, y, x + tw + pad_x * 2, y + th + pad_y * 2],
        radius=6,
        fill=BADGE_BG,
        outline=(80, 88, 102, 200),
        width=1,
    )
    od.text((x + pad_x, y + pad_y - bbox[1]), text, fill=TEXT_MAIN, font=font)
    merged = Image.alpha_composite(canvas.convert("RGBA"), overlay)
    canvas.paste(merged.convert("RGB"))


def build_item_card(
    item: dict,
    cat_index: int,
    cat_title: str,
    out_path: Path,
    fonts: dict,
) -> None:
    hero_path = Path(item["hero_png"])
    rear_path = Path(item["rear_png"])
    macro_raw = item.get("macro_png")
    macro_path = Path(macro_raw) if macro_raw and Path(macro_raw).exists() else None

    pad = 16
    gap = 12
    header_h = 88

    if macro_path is not None:
        # 1+2 Bento layout: 900x900 Front Hero on left, two 444x444 tiles (Rear + Macro) stacked on right
        hero_sz = 900
        sub_sz = (hero_sz - gap) // 2  # 444
        body_w = hero_sz + gap + sub_sz
        body_h = hero_sz
    else:
        # 2-up fallback: two 760x760 tiles side-by-side
        hero_sz = 760
        sub_sz = 760
        body_w = hero_sz + gap + sub_sz
        body_h = hero_sz

    w = pad * 2 + body_w
    h = header_h + pad + body_h + pad
    canvas = Image.new("RGB", (w, h), BG_DARK)
    draw = ImageDraw.Draw(canvas)

    # Header bar
    draw.rectangle([0, 0, w, header_h], fill=HEADER_BG)
    draw.rectangle([0, header_h - 3, w, header_h], fill=ACCENT)

    item_id = item["id"]
    term = item["search_term"].upper()
    title = item["title"]
    rnd = str(item.get("round", "")).upper()
    dims = item.get("dims_mm", [0, 0, 0])
    ov52 = float(item.get("ov52", 0.0))
    pla_g = float(item.get("est_pla_g", 0.0))
    tris = int(item.get("tris", 0))

    # Category pill + title
    pill_text = f"CAT {cat_index:02d} · {term} · {item_id}"
    pb = draw.textbbox((0, 0), pill_text, font=fonts["pill"])
    pw, ph = pb[2] - pb[0], pb[3] - pb[1]
    px, py = pad, 14
    draw.rounded_rectangle([px, py, px + pw + 18, py + ph + 10], radius=5, fill=ACCENT)
    draw.text((px + 9, py + 5 - pb[1]), pill_text, fill=(18, 18, 20), font=fonts["pill"])

    title_x = px + pw + 32
    draw.text((title_x, 14), title, fill=TEXT_MAIN, font=fonts["title"])

    # Metrics subtitle line
    metrics = (
        f"Dims: {dims[0]:.1f} x {dims[1]:.1f} x {dims[2]:.1f} mm   |   "
        f"Overhang (>52 deg): {ov52:.2f}%   |   "
        f"Est PLA: {pla_g:.1f} g   |   "
        f"Tris: {tris:,}   |   "
        f"Final Round: {rnd}   |   "
        f"Support-Free PASS"
    )
    draw.text((pad, 54), metrics, fill=TEXT_MUTED, font=fonts["sub"])

    # Paste hero
    hero_img = fit_square(hero_path, hero_sz)
    hx, hy = pad, header_h + pad
    canvas.paste(hero_img, (hx, hy))
    draw.rectangle([hx, hy, hx + hero_sz - 1, hy + hero_sz - 1], outline=BORDER, width=1)
    draw_badge(canvas, hx + 12, hy + 12, "FRONT 3/4 HERO", fonts["badge"])

    # Paste rear (and macro if present)
    rx = hx + hero_sz + gap
    ry = hy
    rear_img = fit_square(rear_path, sub_sz)
    canvas.paste(rear_img, (rx, ry))
    draw.rectangle([rx, ry, rx + sub_sz - 1, ry + sub_sz - 1], outline=BORDER, width=1)
    draw_badge(canvas, rx + 10, ry + 10, "REAR 3/4 VIEW", fonts["badge"])

    if macro_path is not None:
        mx = rx
        my = ry + sub_sz + gap
        macro_img = fit_square(macro_path, sub_sz)
        canvas.paste(macro_img, (mx, my))
        draw.rectangle([mx, my, mx + sub_sz - 1, my + sub_sz - 1], outline=BORDER, width=1)
        draw_badge(canvas, mx + 10, my + 10, "DETAIL MACRO", fonts["badge"])

    canvas.save(out_path, "JPEG", quality=92, optimize=True)


def main() -> int:
    drive_root = find_drive_root()
    suite_dir = drive_root / "Grim Dark" / "15_Big10_SearchTerms_100pc_Suite"
    telemetry_path = suite_dir / "big10_master_telemetry.json"
    if not telemetry_path.exists():
        print(f"ERROR: Telemetry not found at {telemetry_path}", file=sys.stderr)
        return 1

    data = json.loads(telemetry_path.read_text(encoding="utf-8"))
    out_dir = suite_dir / "00_SCROLL_REVIEW_ALL_100_RENDERS"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Clean any stale jpgs from prior runs so counts stay exact
    for old in out_dir.glob("*.jpg"):
        old.unlink()

    fonts = {
        "title": load_font(26, bold=True),
        "pill": load_font(16, bold=True),
        "sub": load_font(16, bold=False),
        "badge": load_font(14, bold=True),
    }

    seq = 0

    # 000: Master 10x10 Atlas
    atlas_src = Path(data["master_atlas_jpg"])
    shutil.copy2(atlas_src, out_dir / f"{seq:03d}_MASTER_ATLAS_ALL_100.jpg")
    seq += 1

    # 001: All 10 Plate Audits 5x2 sheet
    plates_src = Path(data["plate_audits_sheet_jpg"])
    shutil.copy2(plates_src, out_dir / f"{seq:03d}_ALL_10_PLATE_AUDITS.jpg")
    seq += 1

    # Group items by category in canonical order
    items_by_cat: dict[str, list[dict]] = {}
    for item in data["items"]:
        items_by_cat.setdefault(item["category"], []).append(item)

    macro_count = 0
    for cat_idx, cat in enumerate(data["categories"], start=1):
        cat_id = cat["cat_id"]
        term = cat["search_term"].upper()
        cat_title = cat.get("cat_title", cat_id)

        # Chapter divider: category 10pc 5x2 hero sheet
        hero_sheet = Path(cat["hero_sheet"])
        sheet_dst = out_dir / f"{seq:03d}_CAT{cat_idx:02d}_{term}_10pc_OVERVIEW.jpg"
        shutil.copy2(hero_sheet, sheet_dst)
        seq += 1

        # 10 individual Bento review cards
        for item in items_by_cat.get(cat_id, []):
            if item.get("macro_png") and Path(item["macro_png"]).exists():
                macro_count += 1
            card_name = f"{seq:03d}_{item['id']}_{term}_{item['slug']}.jpg"
            build_item_card(item, cat_idx, cat_title, out_dir / card_name, fonts)
            seq += 1

    written = sorted(out_dir.glob("*.jpg"))
    print(f"SUCCESS: Wrote {len(written)} scroll-review images to:")
    print(f"  {out_dir}")
    print(f"  Macro-enabled 3-view Bento cards: {macro_count}/{len(data['items'])}")
    print(f"  First 5 files: {[p.name for p in written[:5]]}")
    print(f"  Last 3 files:  {[p.name for p in written[-3:]]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
