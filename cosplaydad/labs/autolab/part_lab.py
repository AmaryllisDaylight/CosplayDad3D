"""
AutoLab V2 Component-Isolated Part Macro Judging (`part_lab.py`)
================================================================
Upgrade ONE LEGO part at a time (e.g. Pommel, Socket, Crossguard/Head, Ricasso, Grip)
against the EXACT matching zoomed region of the Target Concept using unlabeled Blind
Shuffled A/B — eliminating whole-weapon thrashing & promoting 9.0+ parts straight into
`cosplaydad.cad.parts`!
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int = 18):
    for fp in ("C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _fit_tile(im: Image.Image, tw: int, th: int, bg=(14, 17, 23)) -> Image.Image:
    im = im.convert("RGB")
    s = min(tw / im.width, th / im.height)
    nw, nh = max(1, int(round(im.width * s))), max(1, int(round(im.height * s)))
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    t = Image.new("RGB", (tw, th), bg)
    t.paste(r, ((tw - nw) // 2, (th - nh) // 2))
    return t


def _crop_vertical_band(im: Image.Image, z_frac_range: Tuple[float, float]) -> Image.Image:
    """
    Crop a tight vertical window `z_frac_range=(z_lo, z_hi)` where `0.0=bottom, 1.0=top`
    around the foreground object in a studio concept or hero render.
    """
    import numpy as np

    arr = np.asarray(im.convert("RGB"), dtype=np.int16)
    h, w, _ = arr.shape
    bg = np.median(arr[:12, :12].reshape(-1, 3), axis=0)
    fg = np.linalg.norm(arr - bg, axis=2) > 18.0
    ys, xs = np.where(fg)
    if len(ys) < 50:
        y0, y1, x0, x1 = 0, h, 0, w
    else:
        y0, y1 = int(ys.min()), int(ys.max())
        x0, x1 = int(xs.min()), int(xs.max())
    bh = max(1, y1 - y0)
    zlo, zhi = z_frac_range
    # Convert z_frac (0=bottom -> y1, 1=top -> y0) into image y rows
    cy0 = max(0, int(round(y1 - zhi * bh)) - 14)
    cy1 = min(h, int(round(y1 - zlo * bh)) + 14)
    cx0 = max(0, x0 - 18)
    cx1 = min(w, x1 + 18)
    return im.crop((cx0, cy0, cx1, cy1))


def compose_part_macro_blind_ab(
    part_name: str,
    prev_audit_img: Path,
    curr_audit_img: Path,
    target_concept_img: Path,
    z_frac_range: Tuple[float, float],
    out_path: Path,
    flip_concept_v: bool = False,
    seed: Optional[int] = None,
    key_out_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Create a zoomed **Part-Level Blind Shuffled A/B Sheet** focusing ONLY on one
    target LEGO component (e.g. `Socket+Poll`, `Crossguard+Ricasso`, `Pommel`):
      - Left : Zoomed crop of the Target Concept (`z_frac_range`)
      - Right: OPTION A vs OPTION B showing zoomed Bronze + zoomed Honest Clay + Detail Macro!
    """
    rng = random.Random(seed)
    order = ["prev", "curr"]
    rng.shuffle(order)
    mapping = {"A": order[0], "B": order[1]}

    c_im = Image.open(target_concept_img).convert("RGB")
    if flip_concept_v:
        c_im = c_im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    c_crop = _crop_vertical_band(c_im, z_frac_range)

    # Extract panels from 3-panel audit sheets (Bronze | Honest Clay | Macro)
    def _extract_part_trio(audit_p: Path) -> Tuple[Image.Image, Image.Image, Image.Image]:
        im = Image.open(audit_p).convert("RGB")
        w, h = im.size
        pw = w // 3
        p0 = _crop_vertical_band(im.crop((0, 36, pw, h)), z_frac_range)
        p1 = _crop_vertical_band(im.crop((pw, 36, 2 * pw, h)), z_frac_range)
        p2 = im.crop((2 * pw, 36, w, h))  # native Blender macro!
        return p0, p1, p2

    src_map = {"prev": prev_audit_img, "curr": curr_audit_img}
    tw, th = 350, 360
    hdr_h, pad = 48, 12
    total_w = tw + pad + 3 * tw + pad * 3
    total_h = hdr_h + 2 * (th + 36 + pad) + pad
    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    dr = ImageDraw.Draw(sheet)
    f_h = _load_font(20)
    f_l = _load_font(17)

    dr.text((16, 12), f"BLIND PART-MACRO A/B — {part_name.upper()} (WHICH OPTION BETTER MATCHES TARGET?)", fill=(246, 222, 150), font=f_h)

    # Target Zoom Column
    dr.rectangle([pad, hdr_h, pad + tw, total_h - pad], outline=(224, 182, 92), width=2)
    dr.text((pad + 10, hdr_h + 8), f"TARGET ZOOM: {part_name}", fill=(246, 222, 150), font=f_l)
    sheet.paste(_fit_tile(c_crop, tw - 12, total_h - hdr_h - 48, bg=(18, 21, 28)), (pad + 6, hdr_h + 36))

    for idx, ltr in enumerate(("A", "B")):
        cid = mapping[ltr]
        p0, p1, p2 = _extract_part_trio(src_map[cid])
        ry = hdr_h + idx * (th + 36 + pad)
        rx = pad + tw + pad
        bcol = (80, 185, 255) if ltr == "A" else (255, 165, 80)
        dr.rectangle([rx, ry, total_w - pad, ry + th + 36], fill=(17, 21, 29), outline=(70, 82, 104), width=2)
        dr.rectangle([rx, ry, rx + 135, ry + 32], fill=bcol)
        dr.text((rx + 16, ry + 6), f"OPTION {ltr}", fill=(12, 15, 21), font=f_l)
        dr.text((rx + 150, ry + 8), "Zoomed Hero Bronze        |        Zoomed Honest Clay        |        Studio Macro", fill=(182, 196, 218), font=_load_font(14))
        for j, pim in enumerate((p0, p1, p2)):
            sheet.paste(_fit_tile(pim, tw - 6, th - 4, bg=(15, 18, 25)), (rx + 4 + j * tw, ry + 36))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    key = {"sheet_path": str(out_path), "part": part_name, "seed": seed, "options": mapping}
    if key_out_path is not None:
        kp = Path(key_out_path)
        kp.parent.mkdir(parents=True, exist_ok=True)
        kp.write_text(json.dumps(key, indent=2), encoding="utf-8")
    return key
