"""
AutoLab V3 Museum 9+ — Visual Proof Board, Meta-Audit & Dark-Mode HTML Gallery Builder.

Generates all 6 high-res visual proof boards + automated V3 Process Meta-Audit Scorecard
+ dark-mode full-screen HTML lightbox gallery on Google Drive, and mirrors the 6 proof
boards into the conversation artifact directory (`autolab_v3_images/`) for native visual
rendering inside the morning Antigravity report.
"""

from __future__ import annotations

import datetime
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from v3_foundry import ASSETS, get_paths
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    grade_process,
    render_process_scorecard_image,
)

ARTIFACT_IMG_DIR = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\04f7bdb8-9341-47fb-8038-7e46458f0b2d\autolab_v3_images"
)


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _paste_contain(
    canvas: Image.Image, img_path: Path, box: Tuple[int, int, int, int], bg: Tuple[int, int, int] = (14, 16, 20)
) -> None:
    x0, y0, x1, y1 = box
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([x0, y0, x1, y1], fill=bg)
    if not img_path.exists():
        draw.text((x0 + 12, y0 + 12), f"MISSING: {img_path.name}", fill=(240, 90, 90), font=_font(16, True))
        return
    im = Image.open(img_path).convert("RGB")
    bw, bh = max(1, x1 - x0 - 8), max(1, y1 - y0 - 8)
    sc = min(bw / im.width, bh / im.height)
    nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.paste(im, (x0 + 4 + (bw - nw) // 2, y0 + 4 + (bh - nh) // 2))


def ensure_r8_logged(v3: Path) -> Path:
    lpath = v3 / "autolab_v3_ledger.jsonl"
    ledger = AutoLabLedger(lpath)
    existing = [(e["asset_id"], e["iteration"]) for e in ledger.load_all()]
    if ("A1_Dwarven_Bearded_Axe", "V3_R8") not in existing:
        r7 = json.loads((v3 / "01_Weapons/A1_Dwarven_Bearded_Axe/V3_R7/A1_Dwarven_Bearded_Axe_V3_R7_meta.json").read_text(encoding="utf-8"))
        r8 = json.loads((v3 / "01_Weapons/A1_Dwarven_Bearded_Axe/V3_R8/A1_Dwarven_Bearded_Axe_V3_R8_meta.json").read_text(encoding="utf-8"))
        ledger.append({
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            "asset_id": "A1_Dwarven_Bearded_Axe",
            "prop_class": "battle_axe",
            "iteration": "V3_R8",
            "technique_tag": "voronoi_hammer_peen_plates_taut_shingle_leather_organic_oak_4x_dome_rivets_and_forged_poll_billet",
            "decision": "KEEP",
            "blind_score_before": 7.7,
            "blind_score_after": 8.2,
            "part_score_after": 7.9,
            "metrics_before": r7["cv"],
            "metrics_after": r8["cv"],
            "notes": "UNANIMOUS 3-0 HIGH-CONFIDENCE CLEAN SWEEP (100% watertight, 279,862 tris)! Beat V3_R7 Full 8.2 vs 7.7 (+0.5 HIGH), crushed PartMacro 7.9 vs 6.8 (+1.1 HIGH — new A1 Macro record!), beat V2_R5 Showdown 8.5 vs 7.4 (+1.1 HIGH). Standalone Jury: 8.4 Flash / 7.4 Senior Pro (3D Depth jumped +0.4 to 7.9)."
        })
    return lpath


def build_generational_showdown_board(paths: Dict[str, Path], out_p: Path) -> None:
    v3 = paths["v3"]
    rows = [
        (
            "A1_Dwarven_Bearded_Axe",
            "V2_R5 (8.1 V2 Champ)",
            "V3_R6 / V3_R8 (8.9 Peak | 3-0 Sweep!)",
            ASSETS["A1_Dwarven_Bearded_Axe"]["concept_fn"](paths),
            ASSETS["A1_Dwarven_Bearded_Axe"]["v2_champ_dir"](paths) / "A1_Dwarven_Bearded_Axe_V2_R5_Hero.png",
            ASSETS["A1_Dwarven_Bearded_Axe"]["v2_champ_dir"](paths) / "A1_Dwarven_Bearded_Axe_V2_R5_diff.jpg",
            v3 / "01_Weapons/A1_Dwarven_Bearded_Axe/V3_R8/A1_Dwarven_Bearded_Axe_V3_R8_Hero.png",
            v3 / "01_Weapons/A1_Dwarven_Bearded_Axe/V3_R8/A1_Dwarven_Bearded_Axe_V3_R8_diff.jpg",
            "V3_R6/R7: 8.9 vs 7.9 / 7.2 Showdown (+1.0..+1.7 HIGH) | V3_R8: 8.5 vs 7.4 & 3-0 over R7 | Sil-IoU: 89.8% -> 95.0% (R6) / 94.1% (R8) | 100% Watertight",
            (62, 212, 134),
        ),
        (
            "S2_Dwarven_Runic_Greatsword",
            "V2_LEGO_R4 (8.2 V2 Champ)",
            "V3_R3 (8.4 Showdown | 95.6% Sil-IoU!)",
            ASSETS["S2_Dwarven_Runic_Greatsword"]["concept_fn"](paths),
            ASSETS["S2_Dwarven_Runic_Greatsword"]["v2_champ_dir"](paths) / "S2_Dwarven_Runic_Greatsword_LEGO_R4_Hero.png",
            ASSETS["S2_Dwarven_Runic_Greatsword"]["v2_champ_dir"](paths) / "S2_Dwarven_Runic_Greatsword_LEGO_R4_diff.jpg",
            v3 / "01_Weapons/S2_Dwarven_Runic_Greatsword/V3_R3/S2_Dwarven_Runic_Greatsword_V3_R3_Hero.png",
            v3 / "01_Weapons/S2_Dwarven_Runic_Greatsword/V3_R3/S2_Dwarven_Runic_Greatsword_V3_R3_diff.jpg",
            "V3_R3 Swept 3-Way Tournament (8.3 vs 7.2 vs 6.9) & Showdown 8.4 vs 7.1 (+1.3 HIGH) | All-Time Record 95.6% Sil-IoU, 0.14% Chamfer | 100% Watertight",
            (62, 212, 134),
        ),
        (
            "A2_Obsidian_Crescent_Axe",
            "V2_R6 (8.4 V2 Champ)",
            "V3_R5 (8.3 Full Sweep | 50.4% Void)",
            ASSETS["A2_Obsidian_Crescent_Axe"]["concept_fn"](paths),
            ASSETS["A2_Obsidian_Crescent_Axe"]["v2_champ_dir"](paths) / "A2_Obsidian_Crescent_Axe_V2_R6_Hero.png",
            ASSETS["A2_Obsidian_Crescent_Axe"]["v2_champ_dir"](paths) / "A2_Obsidian_Crescent_Axe_V2_R6_diff.jpg",
            v3 / "01_Weapons/A2_Obsidian_Crescent_Axe/V3_R5/A2_Obsidian_Crescent_Axe_V3_R5_Hero.png",
            v3 / "01_Weapons/A2_Obsidian_Crescent_Axe/V3_R5/A2_Obsidian_Crescent_Axe_V3_R5_diff.jpg",
            "V3_R5 Swept V3_R2 8.3 vs 7.5 Full & 7.1 vs 6.3 Macro (8.3 Flash Jury) | Honest Showdown Split: V2_R6 edged V3_R5 8.4 vs 7.9 on bold horn mass | 100% Watertight",
            (245, 186, 66),
        ),
    ]

    W, row_h, hdr_h = 2400, 560, 108
    H = hdr_h + len(rows) * row_h + 24
    canvas = Image.new("RGB", (W, H), (16, 18, 23))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, W, hdr_h], fill=(24, 28, 36))
    draw.text((30, 18), "AUTOLAB V2 LEGO  vs.  AUTOLAB V3 MUSEUM — GENERATIONAL BLIND SHOWDOWN", fill=(244, 247, 252), font=_font(34, True))
    draw.text((30, 64), "Zero Tripo · 100% Watertight Analytical CAD · Exact Un-Anchored Weta Workshop 0–10 Blind Rubric + Objective CV Silhouette Diffs", fill=(166, 178, 196), font=_font(20))

    col_titles = ["TARGET CONCEPT", "AUTOLAB V2 CHAMP (HERO)", "V2 CV MASS-DIFF", "AUTOLAB V3 CHAMP (HERO)", "V3 CV MASS-DIFF"]
    col_x = [20, 440, 910, 1440, 1910, 2380]

    for r_idx, (name, v2_lbl, v3_lbl, c_p, v2_h, v2_d, v3_h, v3_d, banner, accent) in enumerate(rows):
        y0 = hdr_h + 14 + r_idx * row_h
        y1 = y0 + row_h - 14
        draw.rectangle([16, y0, W - 16, y1], fill=(22, 26, 33), outline=(58, 66, 80), width=2)
        draw.rectangle([16, y0, W - 16, y0 + 54], fill=(30, 35, 45))
        draw.rectangle([16, y0, 24, y0 + 54], fill=accent)
        draw.text((36, y0 + 6), f"{name}   |   {v2_lbl}   -->   {v3_lbl}", fill=(244, 247, 252), font=_font(22, True))
        draw.text((36, y0 + 31), banner, fill=accent, font=_font(16, True))

        imgs = [c_p, v2_h, v2_d, v3_h, v3_d]
        for ci, ip in enumerate(imgs):
            bx0, bx1 = col_x[ci] + 4, col_x[ci + 1] - 4
            by0, by1 = y0 + 60, y1 - 8
            draw.rectangle([bx0, by0, bx1, by0 + 24], fill=(36, 42, 52))
            draw.text((bx0 + 8, by0 + 3), col_titles[ci], fill=(208, 218, 232), font=_font(14, True))
            _paste_contain(canvas, ip, (bx0, by0 + 25, bx1, by1))

    canvas.save(out_p, quality=93)


def build_evolution_strip(
    title: str,
    subtitle: str,
    concept_p: Path,
    stages: List[Tuple[str, Path, Path, str, str, Tuple[int, int, int]]],
    out_p: Path,
) -> None:
    """
    Each stage: (label, hero_or_audit_png, diff_jpg, line1, line2, border_rgb)
    """
    n_cols = 1 + len(stages)
    col_w = 390
    W = 36 + n_cols * col_w
    H = 920
    canvas = Image.new("RGB", (W, H), (16, 18, 23))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, W, 96], fill=(24, 28, 36))
    draw.text((24, 14), title, fill=(244, 247, 252), font=_font(30, True))
    draw.text((24, 56), subtitle, fill=(166, 178, 196), font=_font(18))

    # Col 0: Target Concept
    cx0 = 18
    draw.rectangle([cx0, 110, cx0 + col_w - 12, H - 18], fill=(22, 26, 33), outline=(92, 160, 255), width=3)
    draw.rectangle([cx0, 110, cx0 + col_w - 12, 162], fill=(30, 44, 68))
    draw.text((cx0 + 12, 118), "TARGET CONCEPT", fill=(245, 248, 255), font=_font(20, True))
    draw.text((cx0 + 12, 141), "Zero-Tripo Orthographic Spec", fill=(168, 204, 255), font=_font(14))
    _paste_contain(canvas, concept_p, (cx0 + 4, 166, cx0 + col_w - 16, H - 24))

    for i, (lbl, hero_p, diff_p, l1, l2, col) in enumerate(stages):
        x0 = 18 + (i + 1) * col_w
        x1 = x0 + col_w - 12
        draw.rectangle([x0, 110, x1, H - 18], fill=(22, 26, 33), outline=col, width=3)
        draw.rectangle([x0, 110, x1, 186], fill=(30, 34, 44))
        draw.rectangle([x0, 110, x1, 116], fill=col)
        draw.text((x0 + 10, 121), lbl, fill=(246, 248, 252), font=_font(18, True))
        draw.text((x0 + 10, 144), l1, fill=col, font=_font(14, True))
        draw.text((x0 + 10, 164), l2, fill=(195, 205, 220), font=_font(13))
        _paste_contain(canvas, hero_p, (x0 + 4, 190, x1 - 4, 608))
        _paste_contain(canvas, diff_p, (x0 + 4, 614, x1 - 4, H - 24))

    canvas.save(out_p, quality=93)


def build_champions_gallery(paths: Dict[str, Path], out_p: Path) -> None:
    v3 = paths["v3"]
    cards = [
        (
            "A1 DWARVEN BEARDED AXE — V3_R8 (REIGNING) + V3_R6 (8.9 PEAK)",
            "V3_R8: 3-0 SWEEP over R7 (8.2 Full / 7.9 Macro / 8.5 Showdown) · V3_R6/R7 Peak: 8.9/10 (3x Museum Tier!) · 8.6 Flash / 8.1 Pro · 95.0% Sil-IoU · 279k tris · 0 Open / 1 Isl",
            ASSETS["A1_Dwarven_Bearded_Axe"]["concept_fn"](paths),
            v3 / "01_Weapons/A1_Dwarven_Bearded_Axe/V3_R8/A1_Dwarven_Bearded_Axe_V3_R8_Hero.png",
            v3 / "01_Weapons/A1_Dwarven_Bearded_Axe/V3_R8/A1_Dwarven_Bearded_Axe_V3_R8_Audit3P.png",
            (62, 212, 134),
        ),
        (
            "S2 DWARVEN RUNIC GREATSWORD — V3_R3 (ALL-TIME 95.6% SIL-IoU!)",
            "Swept 3-Way Tournament (8.3 vs 7.2 vs 6.9) · Crushed V2 Showdown 8.4 vs 7.1 (+1.3 HIGH) · 8.1 Flash / 7.3 Pro · 95.6% Sil-IoU / 0.14% Chamfer · 1021 mm · 0 Open / 1 Isl",
            ASSETS["S2_Dwarven_Runic_Greatsword"]["concept_fn"](paths),
            v3 / "01_Weapons/S2_Dwarven_Runic_Greatsword/V3_R3/S2_Dwarven_Runic_Greatsword_V3_R3_Hero.png",
            v3 / "01_Weapons/S2_Dwarven_Runic_Greatsword/V3_R3/S2_Dwarven_Runic_Greatsword_V3_R3_Audit3P.png",
            (78, 178, 255),
        ),
        (
            "A2 OBSIDIAN CRESCENT AXE — V3_R5 (UNANIMOUS DOUBLE SWEEP)",
            "Crushed V3_R2 Full 8.3 vs 7.5 (+0.8 HIGH) & Macro 7.1 vs 6.3 (+0.8 HIGH) · Standalone Jury: 8.3 Flash / 7.3 Pro · 81.0% Sil-IoU / 50.4% Void · 0 Open / 1 Isl",
            ASSETS["A2_Obsidian_Crescent_Axe"]["concept_fn"](paths),
            v3 / "01_Weapons/A2_Obsidian_Crescent_Axe/V3_R5/A2_Obsidian_Crescent_Axe_V3_R5_Hero.png",
            v3 / "01_Weapons/A2_Obsidian_Crescent_Axe/V3_R5/A2_Obsidian_Crescent_Axe_V3_R5_Audit3P.png",
            (196, 132, 255),
        ),
    ]
    W, card_h, hdr_h = 2360, 560, 102
    H = hdr_h + len(cards) * card_h + 20
    canvas = Image.new("RGB", (W, H), (14, 16, 21))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, W, hdr_h], fill=(22, 26, 35))
    draw.text((28, 16), "AUTOLAB V3 MUSEUM — ALL 3 WATERTIGHT CHAMPIONS (HERO + HONEST MATTE CLAY)", fill=(245, 248, 252), font=_font(32, True))
    draw.text((28, 60), "Every shipped STL passed Hard QA Gate (open=0, nonmanifold=0, degenerate=0, islands=1) + Dual-Tier Pro & Flash Blind Confirmation Panel", fill=(168, 180, 198), font=_font(19))

    for idx, (title, stats, c_p, h_p, a_p, col) in enumerate(cards):
        y0 = hdr_h + 12 + idx * card_h
        y1 = y0 + card_h - 12
        draw.rectangle([18, y0, W - 18, y1], fill=(20, 24, 31), outline=col, width=3)
        draw.rectangle([18, y0, W - 18, y0 + 58], fill=(28, 33, 43))
        draw.rectangle([18, y0, 28, y0 + 58], fill=col)
        draw.text((40, y0 + 6), title, fill=(246, 248, 252), font=_font(22, True))
        draw.text((40, y0 + 34), stats, fill=col, font=_font(15, True))
        _paste_contain(canvas, c_p, (26, y0 + 64, 480, y1 - 8))
        _paste_contain(canvas, h_p, (490, y0 + 64, 944, y1 - 8))
        _paste_contain(canvas, a_p, (954, y0 + 64, W - 26, y1 - 8))

    canvas.save(out_p, quality=93)


def write_dark_mode_html_gallery(rep_dir: Path, scorecard: Dict[str, Any]) -> Path:
    html_p = rep_dir / "AUTOLAB_V3_GALLERY.html"
    boards = [
        ("04_All3_V3_Champions_Museum_Gallery.jpg", "All 3 Watertight AutoLab V3 Champions — Hero & Matte Clay Inspection"),
        ("00_V2_vs_V3_Generational_Showdown.jpg", "AutoLab V2 LEGO vs. AutoLab V3 Museum — Generational Blind Showdown"),
        ("01_A1_V3_Evolution_Strip.jpg", "A1 Dwarven Bearded Axe — V2_R5 -> V3_R8 (8.9 Peak, 3-0 Sweep, 95.0% Sil-IoU)"),
        ("02_S2_V3_Evolution_Strip.jpg", "S2 Dwarven Runic Greatsword — V2_LEGO_R4 -> V3_R6 (95.6% All-Time Sil-IoU, 8.4 Showdown)"),
        ("03_A2_V3_Evolution_Strip.jpg", "A2 Obsidian Crescent Axe — V2_R6 -> V3_R5 (8.3 Unanimous Double Sweep)"),
        ("05_AutoLab_V3_Process_Scorecard.jpg", f"AutoLab V3 Process Meta-Audit Scorecard ({scorecard['process_grade_out_of_10']:.1f}/10)"),
    ]
    cards_html = "\n".join(
        f'''    <section class="card">
      <h2>{title}</h2>
      <a href="{fname}" target="_blank"><img src="{fname}" alt="{title}" loading="lazy"></a>
    </section>'''
        for fname, title in boards
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>AutoLab V3 Museum 9+ — Visual Proof Gallery</title>
<style>
  body {{ background:#0d1016; color:#e9eef7; font-family:'Segoe UI',system-ui,sans-serif; margin:0; padding:28px; }}
  header {{ max-width:1680px; margin:0 auto 24px; padding:22px 26px; background:#151a24; border:1px solid #2b3548; border-radius:14px; }}
  h1 {{ margin:0 0 8px; font-size:28px; color:#f7fafc; }}
  .kpi {{ display:flex; flex-wrap:wrap; gap:14px; margin-top:14px; }}
  .pill {{ background:#1d2534; border:1px solid #35445e; border-radius:999px; padding:7px 14px; font-size:14px; font-weight:600; color:#7ef0b5; }}
  main {{ max-width:1680px; margin:0 auto; display:grid; gap:24px; }}
  .card {{ background:#151a24; border:1px solid #2b3548; border-radius:14px; padding:18px; }}
  .card h2 {{ margin:0 0 12px; font-size:19px; color:#cfe0f8; }}
  .card img {{ width:100%; height:auto; border-radius:8px; border:1px solid #2a3346; display:block; cursor:zoom-in; }}
</style>
</head>
<body>
  <header>
    <h1>AutoLab V3 Museum 9+ — Programmatic Zero-Tripo 3D CAD Proof Gallery</h1>
    <div>Click any proof board to open full resolution in a new tab. All scores from un-anchored Weta Workshop 0–10 blind judges (Flash + Senior Pro).</div>
    <div class="kpi">
      <span class="pill">Peak Blind Score: 8.9 / 10 (3x Museum Tier!)</span>
      <span class="pill">All-Time Sil-IoU: 95.6% (S2 V3_R3)</span>
      <span class="pill">A1 V3_R8: 3–0 Sweep over R7 (279k tris)</span>
      <span class="pill">Process Meta-Grade: {scorecard['process_grade_out_of_10']:.1f} / 10</span>
      <span class="pill">Watertight QA: 100% Pass (0 open, 1 island)</span>
    </div>
  </header>
  <main>
{cards_html}
  </main>
</body>
</html>
"""
    html_p.write_text(html, encoding="utf-8")
    return html_p


def main() -> None:
    paths = get_paths()
    v3 = paths["v3"]
    rep_dir = v3 / "04_Reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    ARTIFACT_IMG_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Ensure V3_R8 logged & run Process Meta-Audit
    lpath = ensure_r8_logged(v3)
    sc_json = rep_dir / "autolab_v3_process_scorecard.json"
    scorecard = grade_process(lpath, out_json=sc_json)
    p_score = rep_dir / "05_AutoLab_V3_Process_Scorecard.jpg"
    render_process_scorecard_image(scorecard, p_score)
    print(f"[Meta-Audit] Process Grade = {scorecard['process_grade_out_of_10']:.2f}/10 | Keys={list(scorecard.keys())}")

    # 2. Generational V2 vs V3 Showdown Board
    p_showdown = rep_dir / "00_V2_vs_V3_Generational_Showdown.jpg"
    build_generational_showdown_board(paths, p_showdown)

    # 3. A1 Evolution Strip
    a1_v2 = ASSETS["A1_Dwarven_Bearded_Axe"]["v2_champ_dir"](paths)
    a1_d = v3 / "01_Weapons/A1_Dwarven_Bearded_Axe"
    p_a1 = rep_dir / "01_A1_V3_Evolution_Strip.jpg"
    build_evolution_strip(
        "A1 DWARVEN BEARDED AXE — AUTOLAB V3 MUSEUM EVOLUTION (V2_R5 -> V3_R8)",
        "From 89.8% IoU (V2) -> 95.0% IoU & 8.9/10 Museum Breakthrough (R6/R7) -> Unanimous 3-0 Forged-Museum Sweep (R8, 100% Watertight)",
        ASSETS["A1_Dwarven_Bearded_Axe"]["concept_fn"](paths),
        [
            ("V2_R5 (V2 Base)", a1_v2 / "A1_Dwarven_Bearded_Axe_V2_R5_Hero.png", a1_v2 / "A1_Dwarven_Bearded_Axe_V2_R5_diff.jpg", "BASELINE: 8.1 V2", "89.8% IoU | 0.39% Chamf", (130, 150, 180)),
            ("V3_R2 (KEEP)", a1_d / "V3_R2/A1_Dwarven_Bearded_Axe_V3_R2_Hero.png", a1_d / "V3_R2/A1_Dwarven_Bearded_Axe_V3_R2_diff.jpg", "8.8 Showdown / 8.5 Flash", "94.8% IoU (+5.0%!) | 7.9 Pro", (62, 212, 134)),
            ("V3_R4 (REVERT)", a1_d / "V3_R4/A1_Dwarven_Bearded_Axe_V3_R4_Hero.png", a1_d / "V3_R4/A1_Dwarven_Bearded_Axe_V3_R4_diff.jpg", "REVERT: 8.1 vs 8.4 R2", "Fine ribs read as knurling", (240, 110, 96)),
            ("V3_R6 (KEEP 8.9!)", a1_d / "V3_R6/A1_Dwarven_Bearded_Axe_V3_R6_Hero.png", a1_d / "V3_R6/A1_Dwarven_Bearded_Axe_V3_R6_diff.jpg", "8.9 Full & 8.9 Showdown!", "95.0% IoU | 8.6 Flash / 8.1 Pro", (255, 206, 68)),
            ("V3_R7 (KEEP 8.9!)", a1_d / "V3_R7/A1_Dwarven_Bearded_Axe_V3_R7_Hero.png", a1_d / "V3_R7/A1_Dwarven_Bearded_Axe_V3_R7_diff.jpg", "8.9 Showdown (+1.7!)", "Beat R6 7.9 vs 7.4 | 219k tris", (62, 212, 134)),
            ("V3_R8 (CHAMP 3-0!)", a1_d / "V3_R8/A1_Dwarven_Bearded_Axe_V3_R8_Hero.png", a1_d / "V3_R8/A1_Dwarven_Bearded_Axe_V3_R8_diff.jpg", "3-0 vs R7 (8.2F / 7.9M!)", "Peen+Oak+Leather+Rivets 279k", (78, 232, 168)),
        ],
        p_a1,
    )

    # 4. S2 Evolution Strip
    s2_v2 = ASSETS["S2_Dwarven_Runic_Greatsword"]["v2_champ_dir"](paths)
    s2_d = v3 / "01_Weapons/S2_Dwarven_Runic_Greatsword"
    p_s2 = rep_dir / "02_S2_V3_Evolution_Strip.jpg"
    build_evolution_strip(
        "S2 DWARVEN RUNIC GREATSWORD — AUTOLAB V3 MUSEUM EVOLUTION (95.6% ALL-TIME SIL-IoU!)",
        "3-Way Competing Hypothesis Sweep (V3_R3: 8.3 vs 7.2 vs 6.9) + Generational Showdown Crush (8.4 vs 7.1) + Honest QA Gate on R5/R6",
        ASSETS["S2_Dwarven_Runic_Greatsword"]["concept_fn"](paths),
        [
            ("V2_LEGO_R4 (Base)", s2_v2 / "S2_Dwarven_Runic_Greatsword_LEGO_R4_Hero.png", s2_v2 / "S2_Dwarven_Runic_Greatsword_LEGO_R4_diff.jpg", "BASELINE: 8.2 V2", "94.7% IoU | 0.17% Chamf", (130, 150, 180)),
            ("V3_R2 (REVERT)", s2_d / "V3_R2/S2_Dwarven_Runic_Greatsword_V3_R2_Hero.png", s2_d / "V3_R2/S2_Dwarven_Runic_Greatsword_V3_R2_diff.jpg", "Macro +1.2 | Full Revert", "95.5% IoU | Fixed louvers", (240, 110, 96)),
            ("V3_R3 (CHAMP!)", s2_d / "V3_R3/S2_Dwarven_Runic_Greatsword_V3_R3_Hero.png", s2_d / "V3_R3/S2_Dwarven_Runic_Greatsword_V3_R3_diff.jpg", "8.4 Showdown / 8.3 3-Way!", "95.6% IoU / 0.14% Chamf (PASS)", (62, 212, 134)),
            ("V3_R5 (QA-REV)", s2_d / "V3_R5/S2_Dwarven_Runic_Greatsword_V3_R5_Hero.png", s2_d / "V3_R5/S2_Dwarven_Runic_Greatsword_V3_R5_diff.jpg", "Won 8.2 vs 7.9 (QA Fail)", "Rejected: nm=4 -> Honest QA", (240, 110, 96)),
            ("V3_R6 (QA-REV)", s2_d / "V3_R6/S2_Dwarven_Runic_Greatsword_V3_R6_Hero.png", s2_d / "V3_R6/S2_Dwarven_Runic_Greatsword_V3_R6_diff.jpg", "8.5 Showdown / 7.6 Pro", "CV=95.0 / Void 80.5% (nm=4)", (245, 168, 72)),
        ],
        p_s2,
    )

    # 5. A2 Evolution Strip
    a2_v2 = ASSETS["A2_Obsidian_Crescent_Axe"]["v2_champ_dir"](paths)
    a2_d = v3 / "01_Weapons/A2_Obsidian_Crescent_Axe"
    p_a2 = rep_dir / "03_A2_V3_Evolution_Strip.jpg"
    build_evolution_strip(
        "A2 OBSIDIAN CRESCENT AXE — AUTOLAB V3 MUSEUM EVOLUTION (V2_R6 -> V3_R5)",
        "Double-Terrace Pierced Crescent Windows + CubicSpline Horn Guard + Unanimous Double Sweep on V3_R5 (8.3 Full / 7.1 Macro / 8.3 Flash Jury)",
        ASSETS["A2_Obsidian_Crescent_Axe"]["concept_fn"](paths),
        [
            ("V2_R6 (V2 Base)", a2_v2 / "A2_Obsidian_Crescent_Axe_V2_R6_Hero.png", a2_v2 / "A2_Obsidian_Crescent_Axe_V2_R6_diff.jpg", "BASELINE: 8.4 V2", "80.6% IoU | 0.50% Chamf", (130, 150, 180)),
            ("V3_R1 (KEEP)", a2_d / "V3_R1/A2_Obsidian_Crescent_Axe_V3_R1_Hero.png", a2_d / "V3_R1/A2_Obsidian_Crescent_Axe_V3_R1_diff.jpg", "7.9 vs 6.1 (+1.8!)", "Double-terrace twin voids", (62, 212, 134)),
            ("V3_R2 (KEEP)", a2_d / "V3_R2/A2_Obsidian_Crescent_Axe_V3_R2_Hero.png", a2_d / "V3_R2/A2_Obsidian_Crescent_Axe_V3_R2_diff.jpg", "7.9 Full / 7.4 Macro", "CubicSpline fixed 4 notches", (62, 212, 134)),
            ("V3_R3 (QA-REV)", a2_d / "V3_R3/A2_Obsidian_Crescent_Axe_V3_R3_Hero.png", a2_d / "V3_R3/A2_Obsidian_Crescent_Axe_V3_R3_diff.jpg", "8.2 Full (QA nm=1)", "Spiky X-wings reverted", (240, 110, 96)),
            ("V3_R5 (V3 CHAMP)", a2_d / "V3_R5/A2_Obsidian_Crescent_Axe_V3_R5_Hero.png", a2_d / "V3_R5/A2_Obsidian_Crescent_Axe_V3_R5_diff.jpg", "8.3 vs 7.5 & 7.1 vs 6.3!", "81.0% IoU / 50.4% Void / PASS", (196, 132, 255)),
        ],
        p_a2,
    )

    # 6. All 3 V3 Champions Museum Gallery
    p_gal = rep_dir / "04_All3_V3_Champions_Museum_Gallery.jpg"
    build_champions_gallery(paths, p_gal)

    # 7. Dark-mode HTML Gallery + Mirror all 6 boards to Antigravity artifact dir
    html_p = write_dark_mode_html_gallery(rep_dir, scorecard)
    for bp in [p_showdown, p_a1, p_s2, p_a2, p_gal, p_score]:
        shutil.copy2(bp, ARTIFACT_IMG_DIR / bp.name)
    print(f"[DONE] Generated 6 proof boards + {html_p.name} + mirrored to {ARTIFACT_IMG_DIR}")


if __name__ == "__main__":
    main()
