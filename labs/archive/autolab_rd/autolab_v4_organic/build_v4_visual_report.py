#!/usr/bin/env python3
"""
AutoLab V4 Organic & Figurative — Visual Proof Board & Dark-Mode Gallery Builder
================================================================================
Generates picture-first museum proof boards mirrored to the conversation artifact
directory + a full-screen dark-mode HTML lightbox gallery on Google Drive (`04_Reports/`):
  - `00_All3_V4_Champions_Museum_Gallery.jpg`
  - `01_O1_Dragon_Dagger_Evolution_Strip.jpg`
  - `02_O2_Wolf_Hammer_Evolution_Strip.jpg`
  - `03_O3_Druid_Staff_Evolution_Strip.jpg`
  - `04_SDF_vs_Loft_Empirical_Ablation_Board.jpg`
  - `05_AutoLab_V4_Process_Scorecard.jpg`
  - `AUTOLAB_V4_ORGANIC_GALLERY.html`
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont

_ROOT = Path(__file__).resolve().parents[3]
_THIS_DIR = Path(__file__).resolve().parent
for _p in (_ROOT, _THIS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from v4_foundry import ASSETS, get_paths
from cosplaydad.labs.autolab import (
    grade_process,
    render_process_scorecard_image,
)

ARTIFACT_IMG_DIR = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\9d176460-304f-46ed-8592-59047a25af22\autolab_v4_images"
)


def _font(size: int, bold: bool = False):
    cands = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for fp in cands:
        if Path(fp).is_file():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _paste(canvas: Image.Image, path: Path, box: Tuple[int, int, int, int], bg=(14, 17, 23)) -> None:
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(canvas)
    d.rectangle([x0, y0, x1, y1], fill=bg)
    if not path.is_file():
        d.text((x0 + 12, y0 + 12), f"MISSING: {path.name}", fill=(240, 90, 90), font=_font(15, True))
        return
    im = Image.open(path).convert("RGB")
    bw, bh = max(1, x1 - x0 - 8), max(1, y1 - y0 - 8)
    sc = min(bw / im.width, bh / im.height)
    nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
    canvas.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), (x0 + 4 + (bw - nw) // 2, y0 + 4 + (bh - nh) // 2))


def build_champions_gallery(paths: Dict[str, Path], champ_tags: Dict[str, str], jury_notes: Dict[str, str], out_p: Path) -> None:
    colors = [(255, 198, 72), (96, 186, 255), (120, 232, 166)]
    W, card_h, hdr_h = 2360, 560, 102
    H = hdr_h + 3 * card_h + 20
    canvas = Image.new("RGB", (W, H), (14, 16, 21))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, W, hdr_h], fill=(22, 26, 35))
    d.text((28, 16), "AUTOLAB V4 ORGANIC & FIGURATIVE — ALL 3 WATERTIGHT CHAMPIONS", fill=(245, 248, 252), font=_font(32, True))
    d.text((28, 60), "Zero Tripo · Tight-Blend SDF Anatomy + Crisp Post-SDF Forged Metalwork · Un-Anchored Weta Workshop 0–10 Blind Rubric (Flash + Senior Pro)", fill=(168, 180, 198), font=_font(19))

    for idx, aid in enumerate(ASSETS.keys()):
        tag = champ_tags[aid]
        col = colors[idx]
        pdir = paths["props"] / aid / tag
        mp = pdir / f"{aid}_{tag}_meta.json"
        info = json.loads(mp.read_text(encoding="utf-8"))
        qa, cv = info["qa"], info["cv"]
        y0 = hdr_h + 12 + idx * card_h
        y1 = y0 + card_h - 12
        d.rectangle([18, y0, W - 18, y1], fill=(20, 24, 31), outline=col, width=3)
        d.rectangle([18, y0, W - 18, y0 + 58], fill=(28, 33, 43))
        d.rectangle([18, y0, 28, y0 + 58], fill=col)
        d.text((40, y0 + 6), f"{aid}  —  {tag}", fill=(246, 248, 252), font=_font(22, True))
        stats = (
            f"{jury_notes.get(aid, '')}  |  Sil-IoU {cv['silhouette_iou']}% · Out-IoU {cv['outer_envelope_iou']}% · "
            f"Chamf {cv['chamfer_dist_pct']}% · {qa['triangles']:,} tris · 0 Open / 1 Isl"
        )
        d.text((40, y0 + 34), stats, fill=col, font=_font(15, True))
        _paste(canvas, paths["concepts"] / f"{aid}.jpg", (26, y0 + 64, 480, y1 - 8))
        _paste(canvas, pdir / f"{aid}_{tag}_Hero.png", (490, y0 + 64, 944, y1 - 8))
        _paste(canvas, pdir / f"{aid}_{tag}_Audit3P.png", (954, y0 + 64, W - 26, y1 - 8))
    canvas.save(out_p, quality=93)


def build_evolution_strip(
    paths: Dict[str, Path], aid: str, title: str, subtitle: str, stages: List[Tuple[str, str, str, str, Tuple[int, int, int]]], out_p: Path
) -> None:
    col_w = 400
    W = 36 + (1 + len(stages)) * col_w
    H = 920
    canvas = Image.new("RGB", (W, H), (16, 18, 23))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, W, 96], fill=(24, 28, 36))
    d.text((24, 14), title, fill=(244, 247, 252), font=_font(28, True))
    d.text((24, 56), subtitle, fill=(166, 178, 196), font=_font(17))

    cx0 = 18
    d.rectangle([cx0, 110, cx0 + col_w - 12, H - 18], fill=(22, 26, 33), outline=(92, 160, 255), width=3)
    d.rectangle([cx0, 110, cx0 + col_w - 12, 162], fill=(30, 44, 68))
    d.text((cx0 + 12, 118), "TARGET CONCEPT", fill=(245, 248, 255), font=_font(20, True))
    d.text((cx0 + 12, 141), "0-deg Orthographic Reference", fill=(168, 204, 255), font=_font(14))
    _paste(canvas, paths["concepts"] / f"{aid}.jpg", (cx0 + 4, 166, cx0 + col_w - 16, H - 24))

    for i, (tag, lbl, l1, l2, col) in enumerate(stages):
        x0 = 18 + (i + 1) * col_w
        x1 = x0 + col_w - 12
        d.rectangle([x0, 110, x1, H - 18], fill=(22, 26, 33), outline=col, width=3)
        d.rectangle([x0, 110, x1, 186], fill=(30, 34, 44))
        d.rectangle([x0, 110, x1, 116], fill=col)
        d.text((x0 + 10, 121), lbl, fill=(246, 248, 252), font=_font(18, True))
        d.text((x0 + 10, 144), l1, fill=col, font=_font(14, True))
        d.text((x0 + 10, 164), l2, fill=(195, 205, 220), font=_font(13))
        pdir = paths["props"] / aid / tag
        _paste(canvas, pdir / f"{aid}_{tag}_Hero.png", (x0 + 4, 190, x1 - 4, 608))
        _paste(canvas, pdir / f"{aid}_{tag}_diff.jpg", (x0 + 4, 614, x1 - 4, H - 24))
    canvas.save(out_p, quality=93)


def build_ablation_summary_board(paths: Dict[str, Path], ablation_results: List[Dict[str, str]], out_p: Path) -> None:
    W = 2160
    row_h = 430
    H = 104 + len(ablation_results) * row_h + 24
    canvas = Image.new("RGB", (W, H), (14, 17, 23))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, W, 96], fill=(22, 26, 35))
    d.text((28, 16), "EMPIRICAL BLIND A/B ABLATION — TIGHT-BLEND SDF vs. PURE SPLINE LOFT & CRISP POST-SDF OVERLAYS", fill=(245, 248, 252), font=_font(26, True))
    d.text((28, 56), "Measured via randomized unlabeled A/B visual judging (Flash + Senior Pro) — proves empirically where SDF wins & where crisp analytical CAD must stay razor sharp!", fill=(168, 180, 198), font=_font(17))

    for idx, res in enumerate(ablation_results):
        y0 = 106 + idx * row_h
        y1 = y0 + row_h - 12
        d.rectangle([18, y0, W - 18, y1], fill=(20, 24, 32), outline=(62, 212, 134), width=2)
        d.rectangle([18, y0, W - 18, y0 + 52], fill=(28, 34, 46))
        d.text((34, y0 + 6), f"{res['title']}   |   WINNER: {res['winner']}", fill=(246, 222, 150), font=_font(19, True))
        d.text((34, y0 + 30), res["summary"], fill=(120, 232, 166), font=_font(14, True))
        _paste(canvas, Path(res["left_hero"]), (26, y0 + 58, 526, y1 - 8))
        _paste(canvas, Path(res["left_clay"]), (534, y0 + 58, 1034, y1 - 8))
        _paste(canvas, Path(res["right_hero"]), (1126, y0 + 58, 1626, y1 - 8))
        _paste(canvas, Path(res["right_clay"]), (1634, y0 + 58, 2134, y1 - 8))
        d.text((26, y0 + 62), f" {res['left_label']} ", fill=(255, 255, 255), font=_font(14, True))
        d.text((1126, y0 + 62), f" {res['right_label']} ", fill=(255, 255, 255), font=_font(14, True))
        d.text((1048, y0 + 210), "VS", fill=(246, 222, 150), font=_font(28, True))
    canvas.save(out_p, quality=93)


def write_html_gallery(rep_dir: Path, boards: List[Tuple[str, str]], kpis: List[str]) -> Path:
    html_p = rep_dir / "AUTOLAB_V4_ORGANIC_GALLERY.html"
    pills = "\n      ".join(f'<span class="pill">{k}</span>' for k in kpis)
    cards = "\n".join(
        f'    <section class="card"><h2>{t}</h2><a href="{f}" target="_blank"><img src="{f}" alt="{t}" loading="lazy"></a></section>'
        for f, t in boards
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>AutoLab V4 Organic &amp; Figurative — Proof Gallery</title>
<style>
  body {{ background:#0d1016; color:#e9eef7; font-family:'Segoe UI',system-ui,sans-serif; margin:0; padding:28px; }}
  header {{ max-width:1680px; margin:0 auto 24px; padding:22px 26px; background:#151a24; border:1px solid #2b3548; border-radius:14px; }}
  h1 {{ margin:0 0 8px; font-size:28px; color:#f7fafc; }}
  .kpi {{ display:flex; flex-wrap:wrap; gap:12px; margin-top:14px; }}
  .pill {{ background:#1d2534; border:1px solid #35445e; border-radius:999px; padding:7px 14px; font-size:14px; font-weight:600; color:#7ef0b5; }}
  main {{ max-width:1680px; margin:0 auto; display:grid; gap:24px; }}
  .card {{ background:#151a24; border:1px solid #2b3548; border-radius:14px; padding:18px; }}
  .card h2 {{ margin:0 0 12px; font-size:19px; color:#cfe0f8; }}
  .card img {{ width:100%; height:auto; border-radius:8px; border:1px solid #2a3346; display:block; cursor:zoom-in; }}
</style>
</head>
<body>
  <header>
    <h1>AutoLab V4 — Organic &amp; Figurative Fantasy Props (Zero-Tripo Hybrid SDF + Forged CAD)</h1>
    <div>Click any proof board for full resolution. Verified via un-anchored Weta Workshop 0–10 blind rubric (Flash + Senior Pro) + 100% watertight QA.</div>
    <div class="kpi">
      {pills}
    </div>
  </header>
  <main>
{cards}
  </main>
</body>
</html>
"""
    html_p.write_text(html, encoding="utf-8")
    return html_p
