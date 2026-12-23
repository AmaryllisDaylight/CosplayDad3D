"""
Shared Pillow Visual Audit & Contact Sheet Composer (`cosplaydad.cad.sheets`)
=============================================================================
Single canonical home for Pillow font loading, aspect-preserving tile fitting,
header-bar stripping (for zero-leak blind judging), horizontal multi-panel
audit sheets, and MxN visual review grids across `cosplaydad.cad` and
`cosplaydad.labs.autolab`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence, Tuple, Union

from PIL import Image, ImageDraw, ImageFont

ImageInput = Union[Path, str, Image.Image]

_FONT_CANDIDATES = (
    "C:/Windows/Fonts/consolab.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)


def load_font(size: int = 16) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a crisp bold monospace/sans font with graceful fallback."""
    for fp in _FONT_CANDIDATES:
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()


def open_rgb(src: ImageInput) -> Image.Image:
    """Accept a `Path`, `str`, or `PIL.Image.Image` and return an RGB `Image`."""
    if isinstance(src, Image.Image):
        return src.convert("RGB")
    with Image.open(src) as im:
        return im.convert("RGB")


def fit_tile(
    src: ImageInput,
    tw: int,
    th: int,
    bg: Tuple[int, int, int] = (14, 17, 23),
) -> Image.Image:
    """Resize `src` isotropically to fit inside `(tw, th)` centered on `bg`."""
    im = open_rgb(src)
    scale = min(tw / max(1, im.width), th / max(1, im.height))
    nw = max(1, int(round(im.width * scale)))
    nh = max(1, int(round(im.height * scale)))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    tile = Image.new("RGB", (tw, th), bg)
    tile.paste(resized, ((tw - nw) // 2, (th - nh) // 2))
    return tile


def strip_header_bar(src: ImageInput, strip_px: int = 0) -> Image.Image:
    """
    Strip top header pixels from an audit sheet so round numbers / labels never
    leak into blind A/B or tournament sheets.
    """
    im = open_rgb(src)
    px = max(0, int(strip_px))
    if px <= 0 or px >= im.height - 16:
        return im
    return im.crop((0, px, im.width, im.height))


def compose_horizontal_panels(
    panels: Sequence[ImageInput],
    out_path: Path,
    labels: Optional[Sequence[str]] = None,
    label_colors: Optional[Sequence[Tuple[int, int, int]]] = None,
    hdr_h: int = 36,
    bg: Tuple[int, int, int] = (15, 18, 24),
    divider_color: Tuple[int, int, int] = (56, 66, 82),
    font_size: int = 15,
    quality: int = 93,
) -> Path:
    """
    Stitch 1..N rendered panels left-to-right into a single labeled horizontal
    audit strip (used by `render.py`, `edge_audit_render.py`, and AutoLab).
    """
    if not panels:
        raise ValueError("compose_horizontal_panels requires at least 1 panel")
    imgs = [open_rgb(p) for p in panels]
    ph = max(im.height for im in imgs)
    tot_w = sum(im.width for im in imgs)
    use_hdr = hdr_h if labels else 0

    sheet = Image.new("RGB", (tot_w, ph + use_hdr), bg)
    draw = ImageDraw.Draw(sheet)
    font = load_font(font_size)

    x = 0
    for idx, im in enumerate(imgs):
        y_off = use_hdr + (ph - im.height) // 2
        sheet.paste(im, (x, y_off))
        if labels and idx < len(labels):
            col = (
                label_colors[idx]
                if (label_colors and idx < len(label_colors))
                else (238, 242, 248)
            )
            draw.text((x + 10, max(4, (use_hdr - font_size) // 2)), str(labels[idx]), fill=col, font=font)
        if idx > 0:
            draw.line([(x, 0), (x, ph + use_hdr)], fill=divider_color, width=2)
        x += im.width

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() in (".jpg", ".jpeg"):
        sheet.save(out_path, quality=quality)
    else:
        sheet.save(out_path)
    return out_path


def compose_grid_sheet(
    panels: Sequence[Tuple[str, ImageInput] | Tuple[str, ImageInput, Tuple[int, int, int]]],
    out_path: Path,
    cols: int = 2,
    tile_size: Tuple[int, int] = (560, 440),
    title: Optional[str] = None,
    subtitle: Optional[str] = None,
    bg: Tuple[int, int, int] = (12, 15, 21),
    pad: int = 10,
    lbl_h: int = 30,
    quality: int = 92,
) -> Path:
    """
    Compose an arbitrary MxN labeled audit board (2x2, 3x2, 4x2, etc.) with
    isotropic tile fitting and optional header title/subtitle.
    """
    if not panels:
        raise ValueError("compose_grid_sheet requires at least 1 panel")
    cols = max(1, int(cols))
    rows = (len(panels) + cols - 1) // cols
    tw, th = int(tile_size[0]), int(tile_size[1])

    hdr_h = 0
    if title:
        hdr_h = 62 if subtitle else 44

    total_w = cols * tw + (cols + 1) * pad
    total_h = hdr_h + rows * (th + lbl_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (total_w, total_h), bg)
    draw = ImageDraw.Draw(sheet)

    if title:
        draw.text((pad + 4, 10), str(title), fill=(246, 222, 150), font=load_font(20))
        if subtitle:
            draw.text((pad + 4, 36), str(subtitle), fill=(185, 204, 228), font=load_font(14))

    f_lbl = load_font(15)
    for idx, entry in enumerate(panels):
        lbl = str(entry[0])
        src = entry[1]
        col_accent = entry[2] if len(entry) >= 3 else (228, 236, 248)  # type: ignore[misc]
        c = idx % cols
        r = idx // cols
        x = pad + c * (tw + pad)
        y = hdr_h + pad + r * (th + lbl_h + pad)
        draw.rectangle([x, y, x + tw, y + lbl_h], fill=(22, 27, 37))
        draw.text((x + 10, y + 6), lbl, fill=col_accent, font=f_lbl)
        sheet.paste(fit_tile(src, tw, th, bg=(16, 19, 26)), (x, y + lbl_h))
        draw.rectangle([x, y, x + tw, y + lbl_h + th], outline=(62, 74, 96), width=2)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() in (".jpg", ".jpeg"):
        sheet.save(out_path, quality=quality)
    else:
        sheet.save(out_path)
    return out_path


__all__ = [
    "compose_grid_sheet",
    "compose_horizontal_panels",
    "fit_tile",
    "load_font",
    "open_rgb",
    "strip_header_bar",
]
