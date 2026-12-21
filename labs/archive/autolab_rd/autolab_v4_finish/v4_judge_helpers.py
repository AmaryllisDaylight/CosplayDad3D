"""
Un-Anchored Weta Workshop Blind Jury & Standalone Museum Plate Compositor (`v4_judge_helpers.py`)
================================================================================================
Strictly enforces zero-bias visual evaluation:
  - Identical un-anchored `0-10` Weta Workshop rubric across BOTH `Flash` AND `Senior Pro`.
  - ZERO round numbers, ZERO version strings, ZERO "before/after" hints, ZERO code descriptions.
  - Standalone Confirmation Plate `(2480, 980)` includes Target Concept | Hero Bronze | 4-Panel
    Audit (Hero 3/4 | Honest Matte Clay 3/4 | True Edge-On Distal Taper | Forged Steel Macro).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont


def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    cands = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for fp in cands:
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _fit(im: Image.Image, tw: int, th: int, bg: Tuple[int, int, int] = (14, 17, 23)) -> Image.Image:
    im = im.convert("RGB")
    sc = min(tw / max(1, im.width), th / max(1, im.height))
    nw, nh = max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    tile = Image.new("RGB", (tw, th), bg)
    tile.paste(r, ((tw - nw) // 2, (th - nh) // 2))
    return tile


def compose_standalone_museum_plate(
    concept_img: Path,
    hero_img: Path,
    audit4_img: Path,
    out_path: Path,
    prop_title: str,
) -> Path:
    """
    Create a 100% blind, un-labeled (no round/version/score!) `(2480, 980)` Standalone
    Museum Confirmation Plate suitable for independent Flash & Senior Pro judging!
    """
    W, H = 2480, 980
    hdr_h = 54
    sub_h = 30
    pad = 12
    canvas = Image.new("RGB", (W, H), (13, 16, 22))
    draw = ImageDraw.Draw(canvas)

    draw.rectangle([0, 0, W, hdr_h], fill=(22, 26, 35))
    draw.text((20, 12), f"STANDALONE MUSEUM CONFIRMATION PLATE — {prop_title.upper()}", fill=(244, 247, 252), font=_font(24, True))

    cols = [
        (pad, 430, "TARGET CONCEPT REFERENCE", concept_img),
        (pad * 2 + 430, 420, "METALLIC HERO RENDER (STL)", hero_img),
        (pad * 3 + 850, W - (pad * 4 + 850), "4-PANEL AUDIT (BRONZE | HONEST CLAY | EDGE-ON DISTAL TAPER | STEEL MACRO)", audit4_img),
    ]
    y_top = hdr_h + pad
    box_h = H - y_top - pad
    for cx, cw, label, ip in cols:
        draw.rectangle([cx, y_top, cx + cw, y_top + box_h], fill=(17, 20, 27), outline=(66, 76, 94), width=2)
        draw.rectangle([cx, y_top, cx + cw, y_top + sub_h], fill=(28, 33, 44))
        draw.text((cx + 10, y_top + 6), label, fill=(214, 222, 236), font=_font(14, True))
        tile = _fit(Image.open(ip), cw - 12, box_h - sub_h - 12, bg=(14, 17, 23))
        canvas.paste(tile, (cx + 6, y_top + sub_h + 6))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=93)
    return out_path


def standalone_museum_prompt(plate_path: Path, prop_class_desc: str) -> str:
    """EXACT un-anchored Weta Workshop 0-10 rubric used across V3 & V4 Confirmation Panels."""
    return (
        f"You are an UNBIASED, RUTHLESS Weta Workshop / Collector-Prop Museum Panel Judge.\n"
        f"Inspect ONLY this single image:\n`{plate_path}`\n\n"
        f"This plate shows a 3D-printable single-piece weapon STL ({prop_class_desc}):\n"
        f"- LEFT: Target Concept Reference Artwork\n"
        f"- CENTER: Metallic Hero Render of the actual STL\n"
        f"- RIGHT: 4-Panel Audit (1. Forged Bronze 3/4 | 2. Honest Matte Clay 3/4 | 3. True Edge-On Distal Taper View in Matte Clay | 4. Forged Steel Macro)\n\n"
        f"IMPORTANT: Judge PURELY what you see in the 3D geometry (especially the Honest Matte Clay, "
        f"Edge-On Distal Taper, and Steel Macro panels). Do NOT inflate scores!\n\n"
        f"FIXED EXTERNAL 0–10 WETA WORKSHOP RUBRIC:\n"
        f"  3.0–4.9 = blocky primitive CAD stick, poor silhouette match\n"
        f"  5.0–6.4 = recognizable toy prop, major proportion/silhouette or negative-space gaps\n"
        f"  6.5–7.7 = solid cosplay prop, decent silhouette, still sterile/flat CAD planes or missing craft\n"
        f"  7.8–8.7 = genuinely impressive collector metalwork closely matching concept w/ strong sculpted relief\n"
        f"  8.8–9.6 = museum / Weta Workshop masterpiece nearly indistinguishable from concept craft in 3D "
        f"(crisp bevels + authentic forged/cast/organic surface breakup + clean distal taper + zero sterile CAD look)\n\n"
        f"Score all 5 dimensions honestly (0–10, 1 decimal place) and return STRICT JSON ONLY:\n"
        f"{{\n"
        f'  "overall_score": 0.0,\n'
        f'  "silhouette_fidelity": 0.0,\n'
        f'  "relief_3d_depth": 0.0,\n'
        f'  "surface_authenticity_non_cad": 0.0,\n'
        f'  "distal_taper_and_edge_crispness": 0.0,\n'
        f'  "museum_tier": "BELOW_7_8 | COLLECTOR_7_8_8_7 | MUSEUM_8_8_PLUS | MASTERPIECE_9_0_PLUS",\n'
        f'  "strengths": ["...", "..."],\n'
        f'  "top_3_blocking_defects_below_9_2": ["...", "...", "..."]\n'
        f"}}\n"
    )


def blind_ab_before_after_prompt(sheet_path: Path, prop_class_desc: str, is_macro: bool = False) -> str:
    """Strictly un-anchored blind shuffled A vs B comparison prompt (zero hints of raw vs finished!)."""
    view_desc = "zoomed Part-Macro comparison" if is_macro else "full 4-panel audit (incl. Edge-On Distal Taper) + Mass Diff overlay"
    return (
        f"You are an UNBIASED, RUTHLESS Weta Workshop / Collector-Prop Blind Visual Judge.\n"
        f"Inspect ONLY this single image:\n`{sheet_path}`\n\n"
        f"This is a blind unlabeled {view_desc} comparing OPTION A vs OPTION B for a {prop_class_desc} "
        f"against the Target Concept Reference on the left. You do NOT know which option was modified or which is newer.\n"
        f"Examine surface craft (forged metal breakup, micro-chamfered fillets, wood/leather realism), "
        f"razor cutting bevel crispness, knotwork/relief sharpness, edge-on distal taper, and silhouette fidelity.\n\n"
        f"FIXED EXTERNAL 0–10 WETA WORKSHOP ANCHORS:\n"
        f"  3.0–4.9 = blocky primitive CAD\n"
        f"  5.0–6.4 = recognizable toy prop\n"
        f"  6.5–7.7 = solid cosplay prop (sterile flat CAD planes or missing micro-craft)\n"
        f"  7.8–8.7 = collector metalwork closely matching concept\n"
        f"  8.8–9.6 = museum / Weta masterpiece\n\n"
        f"Return STRICT JSON ONLY:\n"
        f"{{\n"
        f'  "winner": "A | B | TIE",\n'
        f'  "margin": "DECISIVE | SLIGHT | NONE",\n'
        f'  "scores": {{"A": 0.0, "B": 0.0}},\n'
        f'  "did_surface_finish_help_without_blurring_edges": "YES_A | YES_B | NEITHER | UNCLEAR",\n'
        f'  "why_winner_won": "2 concrete visual sentences comparing A vs B in clay, edge-on taper & macro",\n'
        f'  "top_3_defects_of_winner_vs_target": ["...", "...", "..."]\n'
        f"}}\n"
    )


def compose_v4_macro_blind_ab(
    prev_audit4: Path,
    curr_audit4: Path,
    concept_img: Path,
    out_path: Path,
    seed: int = 42,
    key_out_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Clean zero-clipping Macro Blind A/B specifically designed for 4-panel V4 Audit plates
    (`Bronze 0-25% | Clay 25-50% | Edge-On 50-70% | Steel Macro 70-100%`).
    Shows full unclipped Steel Macro + zoomed Clay crop + Edge-On Taper side-by-side!
    """
    import random

    rng = random.Random(seed)
    order = ["prev", "curr"]
    rng.shuffle(order)
    mapping = {"A": order[0], "B": order[1]}

    def _split4(p: Path):
        im = Image.open(p).convert("RGB")
        w, h = im.size
        hdr = 36
        body = im.crop((0, hdr, w, h))
        bw, bh = body.size
        w0, w1, w2 = int(bw * 0.25), int(bw * 0.25), int(bw * 0.20)
        return (
            body.crop((0, 0, w0, bh)),
            body.crop((w0, 0, w0 + w1, bh)),
            body.crop((w0 + w1, 0, w0 + w1 + w2, bh)),
            body.crop((w0 + w1 + w2, 0, bw, bh)),
        )

    src = {"prev": _split4(prev_audit4), "curr": _split4(curr_audit4)}
    W, row_h, hdr_h, pad = 1760, 480, 48, 12
    cw = 360
    H = hdr_h + 2 * (row_h + pad) + pad
    sheet = Image.new("RGB", (W, H), (12, 15, 21))
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 12), "BLIND MACRO COMPARISON — SURFACE CRAFT, EDGE CRISPNESS & DISTAL TAPER (A vs B)", fill=(246, 222, 150), font=_font(20, True))
    draw.rectangle([pad, hdr_h, pad + cw, H - pad], outline=(218, 178, 92), width=2)
    draw.text((pad + 12, hdr_h + 8), "TARGET CONCEPT", fill=(246, 222, 150), font=_font(16, True))
    sheet.paste(_fit(Image.open(concept_img), cw - 12, H - hdr_h - pad * 2 - 36, (18, 21, 28)), (pad + 6, hdr_h + 34))

    rx0 = pad + cw + pad
    rw = W - rx0 - pad
    for idx, ltr in enumerate(["A", "B"]):
        cid = mapping[ltr]
        p_br, p_cl, p_ed, p_mc = src[cid]
        ry = hdr_h + idx * (row_h + pad)
        bcol = (80, 185, 255) if ltr == "A" else (255, 165, 80)
        draw.rectangle([rx0, ry, W - pad, ry + row_h], fill=(17, 21, 29), outline=(72, 84, 106), width=2)
        draw.rectangle([rx0, ry, rx0 + 135, ry + 30], fill=bcol)
        draw.text((rx0 + 16, ry + 5), f"OPTION {ltr}", fill=(12, 15, 21), font=_font(16, True))
        draw.text((rx0 + 150, ry + 7), "Honest Matte Clay (Full)  |  Edge-On Distal Taper  |  High-Res Steel Macro (Full Unclipped)", fill=(182, 196, 216), font=_font(13, True))
        th = row_h - 40
        tiles = [(p_cl, int(rw * 0.28)), (p_ed, int(rw * 0.22)), (p_mc, rw - int(rw * 0.50) - 20)]
        tx = rx0 + 6
        for ti, tw in tiles:
            sheet.paste(_fit(ti, tw, th, (15, 18, 24)), (tx, ry + 35))
            tx += tw + 5

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=93)
    key = {"sheet_path": str(out_path), "seed": seed, "options": mapping, "reverse": {v: k for k, v in mapping.items()}}
    if key_out_path is not None:
        Path(key_out_path).write_text(json.dumps(key, indent=2), encoding="utf-8")
    return key

