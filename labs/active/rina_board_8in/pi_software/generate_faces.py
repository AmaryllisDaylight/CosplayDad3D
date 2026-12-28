"""
Generate 8 crisp 1024x768 Rina-chan Board PNG expressions perfectly framed inside the
Edition 1 8-inch HJ080IA-01E active aperture (157 x 117 mm M-eyebrow opening!).

Safe-zone mapping:
  - Active LCD: 162.05 x 121.54 mm -> 1024 x 768 px (6.319 px/mm)
  - Inner silver bezel hides outer ~2.5 mm perimeter AND top eyebrow V-dip down to y=+44.5 mm
    (so keep all eye tops below y=+34 mm -> pixel Y >= 170 px, and chin features above pixel Y <= 690 px!).
  - Full pure white (#FFFFFF) background fills 100% of 1024x768 so ZERO black rim can ever appear!
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parent / "faces"
OUT_DIR.mkdir(parents=True, exist_ok=True)

W, H = 1024, 768
WHITE = (255, 255, 255)
INK = (26, 28, 34)
PINK = (242, 74, 152)
PINK_SOFT = (255, 148, 198)
CYAN = (58, 188, 252)
YELLOW = (255, 204, 38)


def _pix_rect(d: ImageDraw.ImageDraw, gx: int, gy: int, px: int, color, ox=512, oy=420):
    x0 = ox + gx * px
    y0 = oy + gy * px
    d.rectangle([x0, y0, x0 + px - 2, y0 + px - 2], fill=color)


def _draw_blush(d: ImageDraw.ImageDraw, px=22, color=PINK, oy=425):
    for side in (-1, 1):
        base_x = side * 11
        for dx in (-1, 0, 1):
            _pix_rect(d, base_x + dx, 2, px, color, oy=oy)


def _draw_w_mouth(d: ImageDraw.ImageDraw, px=22, color=PINK, oy=430):
    pts = [
        (-6, 3), (-5, 4), (-4, 5), (-3, 6),
        (-2, 5), (-1, 4), (0, 3),
        (1, 4), (2, 5), (3, 6),
        (4, 5), (5, 4), (6, 3),
    ]
    for gx, gy in pts:
        _pix_rect(d, gx, gy, px, color, oy=oy)


def _make_base():
    img = Image.new("RGB", (W, H), WHITE)
    return img, ImageDraw.Draw(img)


def face_01_classic():
    img, d = _make_base()
    # Classic dark vertical pixel-bar eyes
    for side in (-1, 1):
        cx = 512 + side * 170
        d.rounded_rectangle([cx - 26, 275, cx + 26, 420], radius=10, fill=INK)
    _draw_blush(d)
    _draw_w_mouth(d)
    img.save(OUT_DIR / "01_classic_smile.png")


def face_02_happy_blush():
    img, d = _make_base()
    # ^ ^ happy arched pixel eyes
    px = 22
    for side in (-1, 1):
        cx = 512 + side * 175
        for gx, gy in [(-3, 0), (-2, -1), (-1, -2), (0, -3), (1, -2), (2, -1), (3, 0)]:
            _pix_rect(d, gx, gy, px, INK, ox=cx, oy=375)
    _draw_blush(d, color=PINK)
    # Extra rosy double blush
    for side in (-1, 1):
        for dx in (-1, 0, 1):
            _pix_rect(d, side * 11 + dx, 3, px, PINK_SOFT, oy=425)
    _draw_w_mouth(d)
    img.save(OUT_DIR / "02_happy_blush.png")


def face_03_excited_gtlt():
    img, d = _make_base()
    px = 22
    # > < eyes
    for gx, gy in [(-2, -2), (-1, -1), (0, 0), (-1, 1), (-2, 2)]:
        _pix_rect(d, gx, gy, px, PINK, ox=345, oy=345)
    for gx, gy in [(2, -2), (1, -1), (0, 0), (1, 1), (2, 2)]:
        _pix_rect(d, gx, gy, px, PINK, ox=679, oy=345)
    _draw_blush(d)
    # Big open happy D mouth
    d.pieslice([440, 470, 584, 595], start=0, end=180, fill=PINK)
    img.save(OUT_DIR / "03_excited_gtlt.png")


def face_04_shocked():
    img, d = _make_base()
    # Wide hollow O O eyes + sweatdrop
    for side in (-1, 1):
        cx = 512 + side * 172
        d.ellipse([cx - 52, 278, cx + 52, 412], outline=INK, width=20)
    # Cyan anime sweatdrop on upper right
    d.polygon([(755, 225), (788, 295), (722, 295)], fill=CYAN)
    d.ellipse([722, 270, 788, 330], fill=CYAN)
    # Tiny o mouth
    d.ellipse([484, 498, 540, 560], outline=PINK, width=14)
    img.save(OUT_DIR / "04_shocked.png")


def face_05_crying():
    img, d = _make_base()
    # T T eyes with cyan pixel tear streams
    for side in (-1, 1):
        cx = 512 + side * 172
        d.rectangle([cx - 64, 290, cx + 64, 318], fill=INK)
        d.rectangle([cx - 16, 318, cx + 16, 420], fill=INK)
        # Streaming tears
        d.rectangle([cx - 46, 322, cx - 22, 575], fill=CYAN)
        d.rectangle([cx + 22, 322, cx + 46, 575], fill=CYAN)
    # Wavy sad mouth
    d.arc([448, 505, 576, 595], start=190, end=350, fill=PINK, width=16)
    img.save(OUT_DIR / "05_crying.png")


def face_06_smug():
    img, d = _make_base()
    # Half-lidded smug eyes
    for side in (-1, 1):
        cx = 512 + side * 170
        d.rectangle([cx - 68, 305, cx + 68, 332], fill=INK)
        d.pieslice([cx - 42, 285, cx + 42, 385], start=0, end=180, fill=INK)
    _draw_blush(d)
    _draw_w_mouth(d)
    img.save(OUT_DIR / "06_smug.png")


def face_07_starry_eyes():
    img, d = _make_base()
    # Sparkly 4-point star eyes!
    for side in (-1, 1):
        cx, cy = 512 + side * 175, 345
        pts = [
            (cx, cy - 75), (cx + 22, cy - 22), (cx + 75, cy),
            (cx + 22, cy + 22), (cx, cy + 75), (cx - 22, cy + 22),
            (cx - 75, cy), (cx - 22, cy - 22),
        ]
        d.polygon(pts, fill=PINK)
        d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=YELLOW)
    _draw_blush(d)
    _draw_w_mouth(d)
    img.save(OUT_DIR / "07_starry_eyes.png")


def face_08_sleepy():
    img, d = _make_base()
    # Flat horizontal sleepy lines + little zZz
    for side in (-1, 1):
        cx = 512 + side * 170
        d.rounded_rectangle([cx - 62, 340, cx + 62, 368], radius=10, fill=INK)
    _draw_blush(d, color=PINK_SOFT)
    d.rounded_rectangle([472, 515, 552, 538], radius=8, fill=PINK)
    img.save(OUT_DIR / "08_sleepy.png")


def main():
    for fn in (
        face_01_classic, face_02_happy_blush, face_03_excited_gtlt, face_04_shocked,
        face_05_crying, face_06_smug, face_07_starry_eyes, face_08_sleepy,
    ):
        fn()
    print(f"Generated 8 Rina 1024x768 faces in {OUT_DIR}")


if __name__ == "__main__":
    main()
