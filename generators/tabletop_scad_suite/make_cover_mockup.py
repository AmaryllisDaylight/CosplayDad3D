#!/usr/bin/env python3
"""
Reusable MakerWorld High-CTR Cover Overlay Generator (1600x1200 4:3)
Applies studio top gradient, mobile-legible headline typography, callout pointer,
and safe-zone feature pills over any lightbox photo.
"""

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAW_IMG = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\d6be8024-7c29-4de5-b305-ba4ba1b9fca7\scratch\hero_01_raw.png")
OUT_MOCKUP = Path(r"c:\P\MakerWorld\tabletop_scad_suite\examples\01_universal_miniature_bases\images\00_makerworld_cover_mockup.png")
OUT_MOBILE_PREVIEW = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\d6be8024-7c29-4de5-b305-ba4ba1b9fca7\scratch\01_mobile_feed_preview.png")


def pick_font(candidates: list[str], size: int):
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font,
    bg_rgba: tuple[int, int, int, int],
    fg_rgba: tuple[int, int, int, int],
    border_rgba: tuple[int, int, int, int] | None = None,
    pad_x: int = 20,
    pad_y: int = 10,
    radius: int = 12,
    shadow: bool = True,
) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pw = tw + pad_x * 2
    ph = th + pad_y * 2

    if shadow:
        draw.rounded_rectangle([x + 3, y + 4, x + pw + 3, y + ph + 4], radius=radius, fill=(0, 0, 0, 55))
    draw.rounded_rectangle(
        [x, y, x + pw, y + ph],
        radius=radius,
        fill=bg_rgba,
        outline=border_rgba,
        width=2 if border_rgba else 0,
    )
    draw.text((x + pad_x - bbox[0], y + pad_y - bbox[1]), text, font=font, fill=fg_rgba)
    return pw, ph


def main():
    base = Image.open(RAW_IMG).convert("RGBA").resize((1600, 1200), Image.Resampling.LANCZOS)
    W, H = base.size

    # 1. Subtle dark slate top studio header gradient (top 31% of frame) so bold white/amber text pops 10x harder!
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    top_band_h = 370
    for y in range(top_band_h):
        t = y / top_band_h
        # Smooth cubic falloff from rich slate charcoal to transparent
        alpha = int(232 * ((1.0 - t) ** 1.65))
        gdraw.line([(0, y), (W, y)], fill=(18, 24, 34, alpha))

    # Subtle bottom-left gradient for badge legibility
    for y in range(H - 160, H):
        t = (y - (H - 160)) / 160.0
        alpha = int(115 * (t ** 1.5))
        gdraw.line([(0, y), (W, y)], fill=(18, 24, 34, alpha))

    img = Image.alpha_composite(base, grad)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Fonts (Windows Segoe UI Black / Bold)
    font_kicker = pick_font([r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"], 25)
    font_title  = pick_font([r"C:\Windows\Fonts\seguibl.ttf", r"C:\Windows\Fonts\arialbd.ttf"], 88)
    font_sub    = pick_font([r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\segoeui.ttf"], 33)
    font_badge  = pick_font([r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"], 25)
    font_call   = pick_font([r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"], 22)

    left_x = 54

    # 2. Top Kicker Pill (Bambu/MakerWorld vibrant green-emerald accent!)
    draw_pill(
        draw,
        x=left_x,
        y=36,
        text="CUSTOMIZABLE .SCAD  •  AUTO MULTI-PLATE .3MF",
        font=font_kicker,
        bg_rgba=(0, 174, 66, 245),   # Crisp Bambu-green eye magnet!
        fg_rgba=(255, 255, 255, 255),
        pad_x=18,
        pad_y=8,
        radius=10,
    )

    # 3. Giant Mobile-Readable Headline
    headline = "UNIVERSAL MINI BASES"
    tb = draw.textbbox((0, 0), headline, font=font_title)
    title_y = 98 - tb[1]
    # Soft drop shadow under headline
    draw.text((left_x + 4, title_y + 5), headline, font=font_title, fill=(0, 0, 0, 130))
    draw.text((left_x, title_y), headline, font=font_title, fill=(255, 255, 255, 255))

    # 4. Crisp Amber-Highlighted Sub-Headline
    sub_text = "15–170mm  •  Round  •  Oval  •  Square  •  Rect  •  Hex"
    sb = draw.textbbox((0, 0), sub_text, font=font_sub)
    sub_y = 205 - sb[1]
    draw.text((left_x + 2, sub_y + 3), sub_text, font=font_sub, fill=(0, 0, 0, 110))
    draw.text((left_x, sub_y), sub_text, font=font_sub, fill=(255, 209, 102, 255))

    # 5. Bottom-Left Feature Pills (Inset safely away from bottom-right MakerWorld UI icons!)
    badges = [
        ("MAGNET + PENNY SLOTS", (24, 32, 44, 238), (255, 212, 102, 255), (255, 212, 102, 140)),
        ("PEI TEXTURED TOP",     (24, 32, 44, 238), (248, 250, 252, 255), (255, 255, 255, 75)),
        ("NO SUPPORTS",          (24, 32, 44, 238), (110, 231, 183, 255), (110, 231, 183, 120)),
    ]
    bx = left_x
    by = H - 86
    for txt, bg_c, fg_c, brd_c in badges:
        pw, _ = draw_pill(
            draw,
            x=bx,
            y=by,
            text=txt,
            font=font_badge,
            bg_rgba=bg_c,
            fg_rgba=fg_c,
            border_rgba=brd_c,
            pad_x=20,
            pad_y=11,
            radius=12,
        )
        bx += pw + 16

    final = Image.alpha_composite(img, overlay).convert("RGB")
    OUT_MOCKUP.parent.mkdir(parents=True, exist_ok=True)
    final.save(OUT_MOCKUP, format="PNG", optimize=True)
    print(f"[MOCKUP SAVED] {OUT_MOCKUP}")

    # Also save a 280x210 simulated mobile feed card preview so we can verify readability at tiny scale!
    card = final.resize((320, 240), Image.Resampling.LANCZOS)
    OUT_MOBILE_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    card.save(OUT_MOBILE_PREVIEW, format="PNG")
    print(f"[MOBILE CARD PREVIEW SAVED] {OUT_MOBILE_PREVIEW}")


if __name__ == "__main__":
    main()
