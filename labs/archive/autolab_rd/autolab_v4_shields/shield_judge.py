#!/usr/bin/env python3
"""
AutoLab V4 — 2-View Blind Shuffled Shield Judge Sheets (`shield_judge.py`)
==========================================================================
Strictly un-anchored blind shuffled A/B & 3-way tournament sheet builders that include
**Side 90° Orthographic Dish/Boss Profile** inside EVERY candidate row so judges
audit BOTH front silhouette/relief AND 3D dome curvature/boss depth!
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, Optional

from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int = 18) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in ("C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _fit_tile(im: Image.Image, tw: int, th: int, bg=(15, 18, 24)) -> Image.Image:
    im = im.convert("RGB")
    sc = min(tw / im.width, th / im.height)
    nw, nh = max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    tile = Image.new("RGB", (tw, th), bg)
    tile.paste(r, ((tw - nw) // 2, (th - nh) // 2))
    return tile


def compose_shield_blind_sheet(
    candidates: Dict[str, Dict[str, Any]],
    target_concept_img: Path,
    out_path: Path,
    seed: Optional[int] = None,
    key_out_path: Optional[Path] = None,
    macro_only: bool = False,
) -> Dict[str, Any]:
    """
    Create a 100% blind, randomly shuffled 2-View comparison sheet (no round numbers, no scores!).
      - Full mode (`macro_only=False`): each row shows `[Hero | Clay 40° | Side 90° Ortho | Macro | Rear]`
        plus cropped unlabeled `[2-View Diff Map]`!
      - Macro mode (`macro_only=True`): each row shows `[Macro Steel | Clay 40° | Side 90° Ortho]` large!
    """
    rng = random.Random(seed)
    ids = list(candidates.keys())
    if not (2 <= len(ids) <= 3):
        raise ValueError(f"Expected 2 or 3 candidates, got {len(ids)}")
    shuffled = list(ids)
    rng.shuffle(shuffled)
    letters = ["A", "B", "C"][: len(shuffled)]
    mapping = {ltr: cid for ltr, cid in zip(letters, shuffled)}

    pad = 12
    hdr_h = 46
    concept_w = 380
    row_h = 370 if not macro_only else 470
    if macro_only:
        panel_ws = [("BOSS / ORNAMENT MACRO", "macro", 460), ("HONEST CLAY 40°", "clay", 390), ("SIDE 90° ORTHO", "side90", 300)]
    else:
        panel_ws = [
            ("HERO 3/4", "hero", 265),
            ("CLAY 40°", "clay", 265),
            ("SIDE 90°", "side90", 205),
            ("MACRO", "macro", 265),
            ("REAR", "rear", 240),
            ("2-VIEW DIFF (NO NUMS)", "diff_strip", 315),
        ]

    right_w = sum(w for _, _, w in panel_ws) + pad * (len(panel_ws) - 1)
    total_w = pad + concept_w + pad + right_w + pad
    total_h = hdr_h + len(letters) * (row_h + pad) + pad

    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    draw = ImageDraw.Draw(sheet)
    f_hdr = _load_font(20)
    f_lbl = _load_font(17)
    f_sm = _load_font(12)

    mode_lbl = "PART-MACRO & SIDE-DEPTH" if macro_only else "FULL 2-VIEW (FRONT + SIDE 90° DOME DEPTH)"
    draw.text((16, 12), f"BLIND UNLABELED SHIELD COMPARISON — {mode_lbl} ({' vs '.join(letters)})", fill=(246, 222, 150), font=f_hdr)

    # Left Target Concept column
    c_im = Image.open(target_concept_img).convert("RGB")
    draw.rectangle([pad, hdr_h, pad + concept_w, total_h - pad], outline=(224, 182, 92), width=2)
    draw.text((pad + 12, hdr_h + 8), "TARGET CONCEPT REFERENCE", fill=(246, 222, 150), font=f_lbl)
    sheet.paste(_fit_tile(c_im, concept_w - 12, total_h - hdr_h - pad * 2 - 36), (pad + 6, hdr_h + 34))

    for ridx, ltr in enumerate(letters):
        cid = mapping[ltr]
        spec = candidates[cid]
        ry = hdr_h + ridx * (row_h + pad)
        rx = pad + concept_w + pad
        draw.rectangle([rx, ry, total_w - pad, ry + row_h], fill=(17, 21, 29), outline=(72, 84, 106), width=2)
        bcol = (80, 185, 255) if ltr == "A" else ((255, 165, 80) if ltr == "B" else (185, 125, 255))
        draw.rectangle([rx, ry, rx + 138, ry + 30], fill=bcol)
        draw.text((rx + 16, ry + 6), f"OPTION {ltr}", fill=(12, 15, 21), font=f_lbl)

        cx = rx
        for lbl, key_name, pw in panel_ws:
            draw.text((cx + 150 if cx == rx else cx + 6, ry + 8), lbl if cx != rx else " | ".join(p[0] for p in panel_ws[:3]), fill=(178, 192, 214), font=f_sm)
            p_path = spec.get(key_name)
            if key_name == "diff_strip":
                p_path = spec.get("diff_img")
            if p_path and Path(p_path).is_file():
                im = Image.open(p_path).convert("RGB")
                if key_name == "diff_strip":
                    # Strip top metrics header and bottom legend so blind judge sees ZERO numbers!
                    w0, h0 = im.size
                    left_ov = im.crop((0, 54, min(540, int(w0 * 0.45)), max(60, h0 - 46)))
                    right_sd = im.crop((int(w0 * 0.68), 54, w0, max(60, h0 - 46)))
                    comb = Image.new("RGB", (left_ov.width + right_sd.width + 6, max(left_ov.height, right_sd.height)), (14, 17, 23))
                    comb.paste(left_ov, (0, 0))
                    comb.paste(right_sd, (left_ov.width + 6, 0))
                    im = comb
                sheet.paste(_fit_tile(im, pw - 6, row_h - 40), (cx + 3, ry + 34))
            cx += pw + pad

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)

    key = {
        "sheet_path": str(out_path),
        "seed": seed,
        "options": mapping,
        "reverse": {v: k for k, v in mapping.items()},
    }
    if key_out_path is not None:
        kp = Path(key_out_path)
        kp.parent.mkdir(parents=True, exist_ok=True)
        kp.write_text(json.dumps(key, indent=2), encoding="utf-8")
    return key
