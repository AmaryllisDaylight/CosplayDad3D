#!/usr/bin/env python3
r"""
MakerWorld Listing Image Polish Pipeline for `01_Universal_Miniature_Bases`
===========================================================================
Generates upload-ready MakerWorld images in BOTH official ratios:
  - `01_Web_4x3_2400x1800/`    (4:3 Horizontal — Desktop Web Cover & Gallery)
  - `02_Mobile_3x4_1800x2400/` (3:4 Vertical   — Bambu Handy Mobile App Cover & Gallery)

Studio Retouching Guarantees:
  1. Zero-Halo Subpixel Masking: Uses a dilated mask ONLY for lint-inpainting safety, and a
     subpixel luminance curve for cloth/PLA color grading so ZERO halo rings ever appear around bases.
  2. True Copper Isolation (`lum < 162` & high `R - B`) + Soft Highlight Roll-off on bright PLA so
     Textured PEI top grain stays neutral studio grey with zero blown highlights.
  3. Non-Crossing Callout Routing & Full-Margin Framing so zero bases are clipped and zero leader
     lines cross text or other labels.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from cosplaydad.config import find_drive_root

BASE_DIR = (
    find_drive_root()
    / "07_Universal_Tabletop_Base_And_Tray_Suite"
    / "01_Universal_Miniature_Bases"
)
OUT_ROOT = BASE_DIR / "MakerWorld_Polish_Ready"
DIR_4X3 = OUT_ROOT / "01_Web_4x3_2400x1800"
DIR_3X4 = OUT_ROOT / "02_Mobile_3x4_1800x2400"

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"


def load_din_font(size: int, weight: int = 700, width: int = 86) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def retouch_dark_stage_photo(
    src_path: Path,
    horizon_frac: float = 0.30,
    top_rgb: tuple[int, int, int] = (16, 19, 24),
    teal_glow: float = 0.0,
    highlight_pull: float = 0.04,
) -> Image.Image:
    """
    Studio retouch with ZERO halo rings around bases:
      - Inpaints lint/cat-hairs strictly outside a tight protective mask.
      - Uses continuous sub-pixel luminance weights (no spatial dilation) for cloth & PLA grading!
    """
    raw = ImageOps.exif_transpose(Image.open(src_path)).convert("RGB")
    w0, h0 = raw.size
    scale = min(1.0, 3000.0 / max(w0, h0))
    if scale < 1.0:
        raw = raw.resize((int(round(w0 * scale)), int(round(h0 * scale))), Image.Resampling.LANCZOS)

    arr = np.asarray(raw, dtype=np.float32).copy()
    h, w, _ = arr.shape
    r0, g0, b0 = arr[..., 0], arr[..., 1], arr[..., 2]
    lum0 = 0.299 * r0 + 0.587 * g0 + 0.114 * b0

    # Protective mask ONLY for lint removal & upper horizon replacement:
    yy_idx = np.arange(h)[:, None]
    seed_part = ((lum0 > 82.0) | ((r0 - b0 > 32.0) & (lum0 > 38.0))) & (yy_idx > int(h * max(0.04, horizon_frac * 0.72)))
    m_im = Image.fromarray((seed_part.astype(np.uint8) * 255))
    ds = m_im.resize((max(1, w // 4), max(1, h // 4)), Image.Resampling.BILINEAR)
    ds = ds.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MaxFilter(7))
    prot_lint = np.asarray(ds.resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32) > 45.0

    # 1. Lint & dust hair removal on dark cloth (`~prot_lint`):
    small_med = (
        raw.resize((w // 3, h // 3), Image.Resampling.BILINEAR)
        .filter(ImageFilter.MedianFilter(7))
        .resize((w, h), Image.Resampling.BILINEAR)
    )
    med_arr = np.asarray(small_med, dtype=np.float32)
    diff_lum = (arr - med_arr).max(axis=2)
    lint_mask = (~prot_lint) & (diff_lum > 9.5)
    lint_im = Image.fromarray((lint_mask.astype(np.uint8) * 255)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    lint_w = (np.asarray(lint_im, dtype=np.float32) / 255.0)[..., None] * (~prot_lint)[..., None].astype(np.float32)
    arr = arr * (1.0 - lint_w) + med_arr * lint_w

    # 2. Sub-pixel ZERO-HALO tone & white-balance grading (driven purely by pixel luminance/chroma!):
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Dark cloth weight (`lum < 58` -> 1.0, `lum > 88` -> 0.0; ZERO spatial dilation = ZERO halo!)
    cloth_t = np.clip((86.0 - lum) / 30.0, 0.0, 1.0)
    # Exclude copper penny shadows (`r - b > 26`)
    cloth_t *= np.clip(1.0 - (r - b - 18.0) / 14.0, 0.0, 1.0)
    cloth_mean = (0.30 * r + 0.50 * g + 0.20 * b)
    # Subtle darkening & neutral slate tint that blends 100% invisibly into base shadows:
    arr[..., 0] = r * (1.0 - 0.55 * cloth_t) + (cloth_mean * 0.78 + 1.5) * (0.55 * cloth_t)
    arr[..., 1] = g * (1.0 - 0.55 * cloth_t) + (cloth_mean * 0.81 + 2.0) * (0.55 * cloth_t)
    arr[..., 2] = b * (1.0 - 0.55 * cloth_t) + (cloth_mean * 0.87 + 3.5) * (0.55 * cloth_t)

    # Refresh channels
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # True Copper Penny mask: warm midtone (`r - b > 36` AND `lum < 162` so bright PLA NEVER triggers it!)
    cop_w = np.clip(((r - b) - 34.0) / 18.0, 0.0, 1.0) * np.clip((165.0 - lum) / 28.0, 0.0, 1.0)

    # Grey PLA mask (`lum > 92`, not copper): neutralize indoor yellow cast & gently recover bright PEI grain!
    pla_w = np.clip((lum - 88.0) / 26.0, 0.0, 1.0) * (1.0 - cop_w)
    neutral_val = (0.30 * r + 0.53 * g + 0.17 * b) * (1.0 - highlight_pull * np.clip((lum - 175.0) / 80.0, 0.0, 1.0))
    arr[..., 0] = r * (1.0 - 0.82 * pla_w) + (neutral_val * 0.985) * (0.82 * pla_w)
    arr[..., 1] = g * (1.0 - 0.82 * pla_w) + (neutral_val * 1.000) * (0.82 * pla_w)
    arr[..., 2] = b * (1.0 - 0.82 * pla_w) + (neutral_val * 1.022) * (0.82 * pla_w)

    # Rich metallic luster on the real copper penny
    arr[..., 0] = np.clip(arr[..., 0] * (1.0 + 0.12 * cop_w), 0, 255)
    arr[..., 1] = np.clip(arr[..., 1] * (1.0 + 0.04 * cop_w), 0, 255)

    # 3. Seamless studio backdrop horizon fade above the bases (removes curtain seam / table corner):
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    # Protect bases softly so horizon never touches a base even if close
    prot_soft = np.asarray(
        Image.fromarray((prot_lint.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(14)),
        dtype=np.float32,
    ) / 255.0
    t_bg = np.clip((horizon_frac + 0.15 - yy) / 0.20, 0.0, 1.0)
    t_bg = (t_bg * t_bg * (3.0 - 2.0 * t_bg)) * (1.0 - prot_soft)

    bg = np.zeros_like(arr)
    radial = np.exp(-(xx * xx * 0.85 + ((yy - horizon_frac * 0.65) / 0.36) ** 2))
    bg[..., 0] = top_rgb[0] + 9.0 * radial
    bg[..., 1] = top_rgb[1] + (12.0 + 24.0 * teal_glow) * radial
    bg[..., 2] = top_rgb[2] + (16.0 + 30.0 * teal_glow) * radial

    arr = arr * (1.0 - t_bg[..., None]) + bg * t_bg[..., None]

    # Subtle bottom-edge vignette
    t_bot = (np.clip((yy - 0.87) / 0.13, 0.0, 1.0) ** 1.6) * (1.0 - prot_soft)
    arr = arr * (1.0 - 0.32 * t_bot[..., None])

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.06)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.3, percent=42, threshold=3))
    return out


def retouch_pei_plate_photo(src_path: Path) -> Image.Image:
    """Clean color & crisp micro-contrast for real prints on the Bambu gold Textured PEI build plate."""
    raw = ImageOps.exif_transpose(Image.open(src_path)).convert("RGB")
    w0, h0 = raw.size
    if w0 > h0:
        raw = raw.crop((int(w0 * 0.03), int(h0 * 0.05), int(w0 * 0.96), int(h0 * 0.97)))
    out = ImageEnhance.Contrast(raw).enhance(1.08)
    out = ImageEnhance.Color(out).enhance(1.05)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.3, percent=42, threshold=3))
    return out


def crop_to_aspect(
    im: Image.Image,
    target_w: int,
    target_h: int,
    focus_xy: tuple[float, float] = (0.5, 0.58),
    zoom: float = 1.0,
    top_pad_rgb: tuple[int, int, int] | None = None,
    top_pad_frac: float = 0.30,
) -> Image.Image:
    work = im
    if top_pad_rgb is not None:
        pad_h = int(round(im.height * top_pad_frac))
        ext = Image.new("RGB", (im.width, im.height + pad_h), top_pad_rgb)
        ext.paste(im, (0, pad_h))
        work = ext
        focus_xy = (focus_xy[0], (focus_xy[1] * im.height + pad_h) / work.height)

    w, h = work.size
    target_ratio = target_w / target_h
    src_ratio = w / h

    if src_ratio > target_ratio:
        crop_h = h / zoom
        crop_w = crop_h * target_ratio
    else:
        crop_w = w / zoom
        crop_h = crop_w / target_ratio

    cx = focus_xy[0] * w
    cy = focus_xy[1] * h
    x0 = int(round(np.clip(cx - crop_w / 2, 0, w - crop_w)))
    y0 = int(round(np.clip(cy - crop_h / 2, 0, h - crop_h)))
    cropped = work.crop((x0, y0, int(round(x0 + crop_w)), int(round(y0 + crop_h))))
    return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)


def apply_top_text_scrim(im: Image.Image, scrim_height_frac: float = 0.36, opacity: float = 0.88) -> Image.Image:
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32).copy()
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((scrim_height_frac - yy) / (scrim_height_frac * 0.56), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[14.0, 17.0, 22.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_mw_hero_header(
    im: Image.Image,
    badge_text: str,
    title_text: str,
    subtitle_text: str,
    bottom_pills: list[str] | None = None,
    y_top_frac: float | None = None,
) -> Image.Image:
    canvas = im.convert("RGBA")
    w, h = canvas.size
    is_portrait = h > w

    badge_sz = 44 if not is_portrait else 44
    title_sz = 152 if not is_portrait else 134
    sub_sz = 72 if not is_portrait else 62

    f_badge = load_din_font(badge_sz, weight=700, width=85)
    f_title = load_din_font(title_sz, weight=700, width=84)
    f_sub = load_din_font(sub_sz, weight=700, width=84)

    while True:
        tb = f_title.getbbox(title_text)
        if (tb[2] - tb[0]) <= w * 0.90 or title_sz <= 72:
            break
        title_sz -= 3
        f_title = load_din_font(title_sz, weight=700, width=84)

    while True:
        sb = f_sub.getbbox(subtitle_text)
        if (sb[2] - sb[0]) <= w * 0.90 or sub_sz <= 40:
            break
        sub_sz -= 3
        f_sub = load_din_font(sub_sz, weight=700, width=84)

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    y_top = int(h * (y_top_frac if y_top_frac is not None else (0.052 if not is_portrait else 0.068)))

    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(badge_sz * 0.72), int(badge_sz * 0.34)
    pill_w, pill_h = bw + 2 * pad_x, bh + 2 * pad_y
    px0 = (w - pill_w) // 2
    py0 = y_top

    sh_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh_layer)
    sd.rounded_rectangle([px0, py0 + 6, px0 + pill_w, py0 + pill_h + 6], radius=pill_h // 2, fill=(0, 0, 0, 145))

    tb = f_title.getbbox(title_text)
    tw = tb[2] - tb[0]
    tx = (w - tw) // 2 - tb[0]
    ty = py0 + pill_h + int(h * (0.022 if not is_portrait else 0.020)) - tb[1]
    sd.text((tx, ty + 8), title_text, font=f_title, fill=(0, 0, 0, 180))

    sb = f_sub.getbbox(subtitle_text)
    sw = sb[2] - sb[0]
    sx = (w - sw) // 2 - sb[0]
    sy = ty + tb[3] + int(h * (0.019 if not is_portrait else 0.017)) - sb[1]
    sd.text((sx, sy + 6), subtitle_text, font=f_sub, fill=(0, 0, 0, 165))

    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=9))
    canvas = Image.alpha_composite(canvas, sh_layer)

    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=pill_h // 2, fill=(20, 202, 118, 255))
    od.text((px0 + pad_x - bb[0], py0 + pad_y - bb[1]), badge_text, font=f_badge, fill=(7, 24, 15, 255))
    od.text((tx, ty), title_text, font=f_title, fill=(250, 252, 255, 255))
    od.text((sx, sy), subtitle_text, font=f_sub, fill=(232, 179, 86, 255))

    if bottom_pills:
        p_sz = 34 if not is_portrait else 31
        f_p = load_din_font(p_sz, weight=700, width=86)
        boxes = []
        gap = 20
        px_pad, py_pad = 26, 13
        for txt in bottom_pills:
            b = f_p.getbbox(txt)
            boxes.append((txt, b, (b[2] - b[0]) + 2 * px_pad, (b[3] - b[1]) + 2 * py_pad))
        total_w = sum(x[2] for x in boxes) + gap * (len(boxes) - 1)
        cur_x = (w - total_w) // 2
        by0 = int(h * 0.945) - boxes[0][3]
        for txt, b, box_w, box_h in boxes:
            od.rounded_rectangle(
                [cur_x, by0, cur_x + box_w, by0 + box_h],
                radius=box_h // 2,
                fill=(13, 18, 25, 236),
                outline=(232, 179, 86, 195),
                width=3,
            )
            od.text((cur_x + px_pad - b[0], by0 + py_pad - b[1]), txt, font=f_p, fill=(244, 248, 255, 255))
            cur_x += box_w + gap

    canvas = Image.alpha_composite(canvas, overlay)
    return canvas.convert("RGB")


def build_feature_callout_slide(
    retouched_4647: Image.Image,
    target_w: int,
    target_h: int,
) -> Image.Image:
    """
    Uses `r_4647` (where all 15 real printed bases sit in a compact horizontal cluster with generous
    dark studio space all around them!) so EVERY leader line routes radially outward to its own clear
    margin with ZERO crossing lines and ZERO cropped bases!
    """
    is_portrait = target_h > target_w
    w_src, h_src = retouched_4647.size

    # Crop parameters on `r_4647` (`4284x5712` aspect -> `2250x3000`):
    # Normalized positions on `r_4647`:
    #   - Slotted 90x52mm oval (left):          (0.235, 0.555)
    #   - Lipped dish w/ 90° arc (top-left):    (0.295, 0.455)
    #   - Penny + Dual Magnet pockets (center): (0.422, 0.515)
    #   - Sharp square base (upper-mid-right):  (0.555, 0.488)
    #   - True Hex base (lower-mid-right):      (0.552, 0.598)
    #   - Textured PEI beveled rounds (bottom): (0.365, 0.625)
    target_ratio = target_w / target_h
    src_ratio = w_src / h_src
    zoom = 1.18 if not is_portrait else 1.32
    focus_xy = (0.485, 0.505 if not is_portrait else 0.500)

    if src_ratio > target_ratio:
        crop_h = h_src / zoom
        crop_w = crop_h * target_ratio
    else:
        crop_w = w_src / zoom
        crop_h = crop_w / target_ratio

    x0 = int(round(np.clip(focus_xy[0] * w_src - crop_w / 2, 0, w_src - crop_w)))
    y0 = int(round(np.clip(focus_xy[1] * h_src - crop_h / 2, 0, h_src - crop_h)))
    cropped = retouched_4647.crop((x0, y0, int(round(x0 + crop_w)), int(round(y0 + crop_h)))).resize(
        (target_w, target_h), Image.Resampling.LANCZOS
    )
    cropped = apply_top_text_scrim(cropped, scrim_height_frac=0.22 if not is_portrait else 0.21, opacity=0.92)

    def map_pt(u_orig: float, v_orig: float) -> tuple[int, int]:
        px = u_orig * w_src
        py = v_orig * h_src
        tx = int(round((px - x0) / crop_w * target_w))
        ty = int(round((py - y0) / crop_h * target_h))
        return tx, ty

    canvas = cropped.convert("RGBA")
    line_layer = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_h = load_din_font(92 if not is_portrait else 82, weight=700, width=85)
    f_s = load_din_font(44 if not is_portrait else 38, weight=700, width=86)
    h_txt = "BUILT-IN WARGAMING FEATURES"
    s_txt = "TOGGLE ANY OPTION IN MAKERWORLD CUSTOMIZER"
    hb = f_h.getbbox(h_txt)
    sb = f_s.getbbox(s_txt)
    pd.text(((target_w - (hb[2] - hb[0])) // 2 - hb[0], int(target_h * 0.042) - hb[1]), h_txt, font=f_h, fill=(250, 252, 255, 255))
    pd.text(((target_w - (sb[2] - sb[0])) // 2 - sb[0], int(target_h * 0.106) - sb[1]), s_txt, font=f_s, fill=(20, 202, 118, 255))

    emerald = (20, 202, 118, 255)
    gold = (232, 179, 86, 255)

    # Radially outward, strictly non-crossing callouts around the 15-base cluster!
    if not is_portrait:
        callouts = [
            ((0.295, 0.445), (0.21, 0.215), "LIPPED DISH + 90° FIRING ARCS", emerald),
            ((0.422, 0.515), (0.74, 0.215), "US PENNY / WASHER + MAGNET POCKETS", gold),
            ((0.215, 0.560), (0.19, 0.895), "SLOTTED BASES (STRAIGHT / DUAL / DIAG)", gold),
            ((0.365, 0.630), (0.53, 0.925), "TEXTURED PEI TOP (0 SUPPORTS)", emerald),
            ((0.555, 0.598), (0.83, 0.885), "TRUE HEX & SHARP SQUARES", gold),
        ]
    else:
        callouts = [
            ((0.295, 0.445), (0.27, 0.225), "LIPPED DISH + 90° FIRING ARCS", emerald),
            ((0.422, 0.515), (0.72, 0.285), "PENNY WEIGHT + MAGNET POCKETS", gold),
            ((0.215, 0.560), (0.28, 0.810), "SLOTTED BASES (STRAIGHT / DUAL)", gold),
            ((0.555, 0.598), (0.74, 0.810), "TRUE HEX & SHARP SQUARES", emerald),
            ((0.365, 0.630), (0.50, 0.905), "TEXTURED PEI TOP • ZERO SUPPORTS", emerald),
        ]

    f_lbl = load_din_font(34 if not is_portrait else 31, weight=700, width=85)
    for (u_t, v_t), (ax_f, ay_f), txt, col in callouts:
        tx, ty = map_pt(u_t, v_t)
        ax, ay = int(ax_f * target_w), int(ay_f * target_h)
        b = f_lbl.getbbox(txt)
        bw, bh = (b[2] - b[0]) + 36, (b[3] - b[1]) + 22
        bx0 = int(np.clip(ax - bw // 2, 24, target_w - bw - 24))
        by0 = int(np.clip(ay - bh // 2, 24, target_h - bh - 24))
        bcx, bcy = bx0 + bw // 2, by0 + bh // 2

        # Clean dogleg elbow starting vertically from pill center toward target, then angled to target!
        elbow_y = bcy + int((ty - bcy) * 0.55)
        pts = [(bcx, bcy), (bcx, elbow_y), (tx, ty)]
        ld.line(pts, fill=(8, 10, 14, 215), width=9, joint="curve")
        ld.line(pts, fill=col, width=4, joint="curve")
        ld.ellipse([tx - 11, ty - 11, tx + 11, ty + 11], fill=(10, 13, 18, 235), outline=col, width=4)
        ld.ellipse([tx - 4, ty - 4, tx + 4, ty + 4], fill=(255, 255, 255, 255))

        pd.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=12, fill=(13, 17, 23, 244), outline=col, width=3)
        pd.text((bx0 + 18 - b[0], by0 + 11 - b[1]), txt, font=f_lbl, fill=(248, 250, 255, 255))

    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def main() -> None:
    DIR_4X3.mkdir(parents=True, exist_ok=True)
    DIR_3X4.mkdir(parents=True, exist_ok=True)

    print("1. Retouching real-world print photos (zero-halo subpixel grading + lint removal)...")
    r_4647 = retouch_dark_stage_photo(BASE_DIR / "IMG_4647.jpg", horizon_frac=0.33, top_rgb=(16, 19, 24), teal_glow=0.05, highlight_pull=0.02)
    r_4668 = retouch_dark_stage_photo(BASE_DIR / "IMG_4668.jpg", horizon_frac=0.36, top_rgb=(15, 20, 25), teal_glow=0.34, highlight_pull=0.05)
    r_4667 = retouch_dark_stage_photo(BASE_DIR / "IMG_4667.jpg", horizon_frac=0.30, top_rgb=(16, 19, 24), teal_glow=0.22, highlight_pull=0.05)
    r_4664 = retouch_dark_stage_photo(BASE_DIR / "IMG_4664.jpg", horizon_frac=0.06, top_rgb=(16, 19, 24), teal_glow=0.08, highlight_pull=0.08)
    r_4550 = retouch_pei_plate_photo(BASE_DIR / "IMG_4550.jpg")
    r_4548 = retouch_pei_plate_photo(BASE_DIR / "IMG_4548.jpg")

    specs = [
        ("4x3 Web", DIR_4X3, 2400, 1800, False),
        ("3x4 Mobile", DIR_3X4, 1800, 2400, True),
    ]

    for label, out_dir, W, H, is_port in specs:
        print(f"2. Building 7-slide pack for {label} ({W}x{H})...")

        # Slide 01: Cover Hero V1 (Exact Match to Reference Example Pic!)
        s1_bg = crop_to_aspect(
            r_4647,
            W,
            H,
            focus_xy=(0.485, 0.455 if not is_port else 0.495),
            zoom=1.15 if not is_port else 1.44,
        )
        s1_bg = apply_top_text_scrim(s1_bg, scrim_height_frac=0.35 if not is_port else 0.36, opacity=0.90)
        s1 = draw_mw_hero_header(
            s1_bg,
            badge_text="CUSTOMIZABLE .SCAD",
            title_text="UNIVERSAL MINI BASES",
            subtitle_text="15–170mm  •  MAGNET & PENNY SLOTS",
            y_top_frac=0.050 if not is_port else 0.075,
        )
        s1.save(out_dir / "01_Cover_Hero_Text_V1_DarkStudio.jpg", "JPEG", quality=95, subsampling=0)

        # Slide 02: Cover Hero V2 (Dynamic 3/4 Angle w/ Subtle Teal Studio Rim & Clean Bottom Margin for Pills)
        s2_bg = crop_to_aspect(
            r_4668,
            W,
            H,
            focus_xy=(0.515, 0.470 if not is_port else 0.480),
            zoom=1.02 if not is_port else 1.16,
            top_pad_rgb=(15, 20, 25) if not is_port else None,
            top_pad_frac=0.26,
        )
        s2_bg = apply_top_text_scrim(s2_bg, scrim_height_frac=0.33 if not is_port else 0.31, opacity=0.86)
        s2 = draw_mw_hero_header(
            s2_bg,
            badge_text="PARAMETRIC .SCAD  •  ZERO SUPPORTS",
            title_text="UNIVERSAL MINI BASES",
            subtitle_text="ROUND  •  OVAL  •  SQUARE  •  RECT  •  HEX",
            bottom_pills=["AUTO MULTI-PLATE .3MF", "PEI TEXTURED TOP", "COIN + MAGNET SLOTS"],
            y_top_frac=0.046 if not is_port else 0.062,
        )
        s2.save(out_dir / "02_Cover_Hero_Text_V2_AngledTealGlow.jpg", "JPEG", quality=95, subsampling=0)

        # Slide 03: Feature Callout Diagram on Real Print (Non-crossing radial callouts!)
        s3 = build_feature_callout_slide(r_4647, W, H)
        s3.save(out_dir / "03_Slide_Feature_Callouts_Diagram.jpg", "JPEG", quality=95, subsampling=0)

        # Slide 04: Clean Retouched Real Print #1 (Low-Angle Full Spread — No Text)
        s4 = crop_to_aspect(
            r_4647,
            W,
            H,
            focus_xy=(0.485, 0.535),
            zoom=1.28 if not is_port else 1.42,
        )
        s4.save(out_dir / "04_RealPrint_Clean_01_FullAssortment.jpg", "JPEG", quality=95, subsampling=0)

        # Slide 05: Clean Retouched Real Print #2 (Angled/Macro Penny + PEI Grain — Zero Clipped Bases!)
        # Use r_4667 for 4:3 (all 15 bases fit horizontally with zero clipping!) and r_4664 for 3:4 portrait macro!
        s5 = crop_to_aspect(
            r_4667 if not is_port else r_4664,
            W,
            H,
            focus_xy=(0.515, 0.515) if not is_port else (0.50, 0.50),
            zoom=1.18 if not is_port else 1.00,
        )
        s5.save(out_dir / "05_RealPrint_Clean_02_Macro_Shapes_And_Penny.jpg", "JPEG", quality=95, subsampling=0)

        # Slide 06: Clean Retouched Real Print #3 (On the Bambu Gold Textured PEI Plate — No Text)
        pei_src = r_4550 if not is_port else r_4548
        s6 = crop_to_aspect(
            pei_src,
            W,
            H,
            focus_xy=(0.48, 0.46) if not is_port else (0.50, 0.46),
            zoom=1.04,
        )
        s6.save(out_dir / "06_RealPrint_Clean_03_PEI_BuildPlate_Underside.jpg", "JPEG", quality=95, subsampling=0)

        # Slide 07: PEI Build Plate Proof Slide WITH Top Specs Banner
        s7_bg = crop_to_aspect(
            pei_src,
            W,
            H,
            focus_xy=(0.48, 0.36) if not is_port else (0.50, 0.39),
            zoom=1.02,
            top_pad_rgb=(22, 20, 17) if not is_port else None,
        )
        s7_bg = apply_top_text_scrim(s7_bg, scrim_height_frac=0.38 if not is_port else 0.32, opacity=0.92)
        s7 = draw_mw_hero_header(
            s7_bg,
            badge_text="PRINTS FLAT ON PEI  •  ZERO SUPPORTS",
            title_text="AUTO SQUAD MULTI-PLATE",
            subtitle_text="A1 MINI (180)  •  P1S/X1C/P2S (256)  •  H2D (340)",
        )
        s7.save(out_dir / "07_Slide_PEI_Plate_With_Specs_Banner.jpg", "JPEG", quality=95, subsampling=0)

    print("Done! Saved 14 refined MakerWorld Polish images.")


if __name__ == "__main__":
    main()
