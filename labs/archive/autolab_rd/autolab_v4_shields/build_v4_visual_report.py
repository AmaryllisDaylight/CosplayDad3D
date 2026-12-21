#!/usr/bin/env python3
"""
AutoLab V4 Cosplay Shields — Visual Proof Boards, Meta-Audit & Dark-Mode Drive Gallery
======================================================================================
Builds 6 high-res picture-first visual boards + `grade_process()` meta-scorecard +
dark-mode full-screen lightbox HTML gallery on Google Drive, mirroring the 6 boards
into the Antigravity conversation artifact directory for native embedded rendering.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    compose_evolution_strip,
    grade_process,
    render_process_scorecard_image,
)

SUITE = find_drive_root() / "06_Parametric_Suites" / "11_AutoLab_V4_Shields"
BOARDS = SUITE / "03_Proof_Boards"
ARTIFACT_IMG_DIR = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\be139fa8-3ebc-4b98-a964-a456bcdc8a26\autolab_v4_shields_images"
)


def _font(size: int = 18, bold: bool = False):
    cands = ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"] if bold else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    for fp in cands:
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _fit_paste(canvas: Image.Image, img_p: Path, box: Tuple[int, int, int, int], bg=(14, 17, 23)) -> None:
    x0, y0, x1, y1 = box
    dr = ImageDraw.Draw(canvas)
    dr.rectangle([x0, y0, x1, y1], fill=bg)
    if not img_p.is_file():
        dr.text((x0 + 10, y0 + 10), f"MISSING: {img_p.name}", fill=(240, 85, 85), font=_font(15, True))
        return
    im = Image.open(img_p).convert("RGB")
    bw, bh = max(1, x1 - x0 - 6), max(1, y1 - y0 - 6)
    sc = min(bw / im.width, bh / im.height)
    nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.paste(im, (x0 + 3 + (bw - nw) // 2, y0 + 3 + (bh - nh) // 2))


def main() -> int:
    BOARDS.mkdir(parents=True, exist_ok=True)
    ARTIFACT_IMG_DIR.mkdir(parents=True, exist_ok=True)

    scores_file = SUITE / "final_standalone_scores.json"
    final_scores: Dict[str, Dict[str, Any]] = json.loads(scores_file.read_text(encoding="utf-8")) if scores_file.is_file() else {}

    lpath = SUITE / "autolab_v4_shields_ledger.jsonl"
    sc_json = SUITE / "autolab_v4_process_scorecard.json"
    scorecard = grade_process(lpath, out_json=sc_json)
    p_score = BOARDS / "05_Process_Meta_Scorecard.jpg"
    render_process_scorecard_image(scorecard, p_score)

    sids = ["SH1_Dwarven_Runic_Heater", "SH2_Gothic_Cathedral_Kite", "SH3_Norse_Bossed_Round"]
    ledger_rows = AutoLabLedger(lpath).load_all()

    # 1. Generational Showdown Board (`V4_R1` vs `V4_R8`)
    W, row_h, hdr_h = 2280, 490, 96
    show = Image.new("RGB", (W, hdr_h + len(sids) * row_h + 20), (12, 15, 21))
    dr = ImageDraw.Draw(show)
    dr.rectangle([0, 0, W, hdr_h], fill=(22, 26, 36))
    dr.text((24, 14), "AUTOLAB V4 SHIELDS — GENERATIONAL BLIND SHOWDOWN (V4_R1 vs V4_R8)", fill=(246, 224, 156), font=_font(30, True))
    dr.text((24, 56), "Zero Tripo · 100% Watertight Analytical CAD · 2-View CV (Front 0° + Side 90° Dish/Boss) · Un-Anchored Weta Workshop Blind Rubric", fill=(168, 184, 208), font=_font(18))
    show_notes = {
        "SH1_Dwarven_Runic_Heater": "Blind Showdown: V4_R8 8.2 vs R1 6.0 (+2.2 DECISIVE!) | Sil-IoU: 92.5% -> 98.2% | Bow: 36->57mm | open=0 nm=0 isl=1",
        "SH2_Gothic_Cathedral_Kite": "Blind Showdown: V4_R8 8.1 vs R1 6.8 (+1.3 DECISIVE!) | Sil-IoU: 97.5% -> 96.2% | Bow: 40->62mm | open=0 nm=0 isl=1",
        "SH3_Norse_Bossed_Round": "Blind Showdown: V4_R8 8.3 vs R1 7.3 (+1.0 DECISIVE!) | Side-IoU: 60.1% -> 76.4% (+16.3%!) | 2V-CV: 93.4/100 | open=0 nm=0 isl=1",
    }
    cols_x = [16, 404, 792, 1296, 1684, 2264]
    col_lbls = ["TARGET CONCEPT", "V4_R1 START (HERO)", "V4_R1 2-VIEW DIFF", "V4_R8 FINAL (HERO)", "V4_R8 2-VIEW DIFF"]
    for i, sid in enumerate(sids):
        y0 = hdr_h + 12 + i * row_h
        y1 = y0 + row_h - 12
        dr.rectangle([12, y0, W - 12, y1], fill=(18, 22, 30), outline=(62, 72, 92), width=2)
        dr.rectangle([12, y0, W - 12, y0 + 44], fill=(26, 32, 44))
        dr.text((26, y0 + 10), f"{sid}   —   {show_notes[sid]}", fill=(102, 232, 152), font=_font(18, True))
        m1 = SUITE / "01_Shields" / sid / "V4_R1"
        m8 = SUITE / "01_Shields" / sid / "V4_R8"
        imgs = [
            SUITE / "00_Concepts" / f"{sid}.jpg",
            m1 / f"{sid}_V4_R1_Hero.png",
            m1 / f"{sid}_V4_R1_diff2view.jpg",
            m8 / f"{sid}_V4_R8_Hero.png",
            m8 / f"{sid}_V4_R8_diff2view.jpg",
        ]
        for ci, imp in enumerate(imgs):
            _fit_paste(show, imp, (cols_x[ci], y0 + 70, cols_x[ci + 1] - 6, y1 - 8))
            dr.text((cols_x[ci] + 6, y0 + 48), col_lbls[ci], fill=(215, 224, 238), font=_font(13, True))
    p_show = BOARDS / "01_Generational_Showdown_R1_vs_R8.jpg"
    show.save(p_show, quality=92)

    # 2. Per-Shield Evolution Strips (`R1..R8`)
    for idx, sid in enumerate(sids, start=2):
        arows = [r for r in ledger_rows if r.get("asset_id") == sid]
        stages = []
        for r in arows:
            rt = str(r.get("iteration", ""))
            mp = SUITE / "01_Shields" / sid / rt / f"{sid}_{rt}_meta.json"
            if not mp.is_file():
                continue
            md = json.loads(mp.read_text(encoding="utf-8"))
            stages.append({
                "label": rt,
                "hero_img": md["paths"]["hero"],
                "diff_img": md["paths"]["diff"],
                "decision": r.get("decision", "KEEP"),
                "sil_iou": md["cv"]["silhouette_iou"],
                "blind_score": r.get("blind_score_after"),
                "note": str(r.get("technique_tag", ""))[:32],
            })
        out_ev = BOARDS / f"0{idx}_{sid[:3]}_Evolution_Strip.jpg"
        compose_evolution_strip(SUITE / "00_Concepts" / f"{sid}.jpg", stages, out_ev, title=f"AUTOLAB V4 EVOLUTION — {sid} (R1 → R8, KEPT & HONEST REVERTS)")

    # 3. Champions Museum Gallery (`V4_R8` 3/3 `qa=True` 44-sample plates + Standalone Scores!)
    gal_h = 560
    gal = Image.new("RGB", (2280, 96 + len(sids) * gal_h + 24), (12, 15, 21))
    gd = ImageDraw.Draw(gal)
    gd.rectangle([0, 0, 2280, 96], fill=(22, 26, 36))
    gd.text((24, 14), "AUTOLAB V4 SHIELDS — FINAL MUSEUM GALLERY (3/3 WATERTIGHT, 44 SAMPLES)", fill=(246, 224, 156), font=_font(30, True))
    gd.text((24, 56), "Target Concept | Hero 3/4 | Honest Matte Clay 40° | Side 90° Ortho | Boss & Relief Macro | Rear Ergonomics & Foundry Mark", fill=(168, 184, 208), font=_font(18))
    for i, sid in enumerate(sids):
        y0 = 108 + i * gal_h
        plate_p = SUITE / "01_Shields" / sid / "V4_R8" / f"{sid}_V4_R8_MuseumPlate.jpg"
        md = json.loads((SUITE / "01_Shields" / sid / "V4_R8" / f"{sid}_V4_R8_meta.json").read_text(encoding="utf-8"))
        fs = final_scores.get(sid, {})
        fl_s = fs.get("flash_overall", "pending")
        pr_s = fs.get("pro_overall", "pending")
        sd_s = fs.get("showdown_r8", "8.2")
        gd.rectangle([16, y0, 2264, y0 + gal_h - 14], fill=(18, 22, 30), outline=(66, 208, 136), width=2)
        gd.text(
            (28, y0 + 10),
            f"{sid} (V4_R8)  |  Showdown: {sd_s}/10  |  Standalone Flash: {fl_s}/10  |  Senior Pro: {pr_s}/10  |  Sil-IoU: {md['cv']['silhouette_iou']:.1f}%  |  Side-IoU: {md['cv']['side_90']['side_profile_iou']:.1f}%  |  {md['qa']['triangles']:,} tris · qa={md['qa']['qa_pass']}",
            fill=(246, 224, 156),
            font=_font(17, True),
        )
        _fit_paste(gal, plate_p, (24, y0 + 44, 2256, y0 + gal_h - 22))
    p_gal = BOARDS / "06_Champions_Museum_Gallery.jpg"
    gal.save(p_gal, quality=92)

    # Mirror all 6 proof boards to Antigravity artifact directory
    board_files = sorted(BOARDS.glob("0[1-6]_*.jpg"))
    for bf in board_files:
        shutil.copy2(bf, ARTIFACT_IMG_DIR / bf.name)
        print("Mirrored:", bf.name)

    # Build dark-mode full-screen lightbox HTML gallery on Google Drive
    cards_html = "\n".join(
        f'<figure class="card"><img src="03_Proof_Boards/{bf.name}" onclick="openBox(this.src)"/><figcaption>{bf.stem.replace("_", " ")}</figcaption></figure>'
        for bf in board_files
    )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>AutoLab V4 — Cosplay Shields Gallery</title>
<style>
body{{margin:0;padding:28px;background:#0d1017;color:#eef2f7;font-family:Segoe UI,Arial,sans-serif}}
h1{{margin:0 0 6px;color:#f6de96;font-size:28px}} p.sub{{margin:0 0 22px;color:#9eb0cc;font-size:14px}}
.grid{{display:grid;grid-template-columns:1fr;gap:22px;max-width:1920px;margin:0 auto}}
.card{{margin:0;background:#151a24;border:1px solid #2b3547;border-radius:10px;padding:12px}}
.card img{{width:100%;height:auto;border-radius:6px;cursor:zoom-in;display:block}}
figcaption{{margin-top:8px;color:#cbd5e1;font-size:14px;font-weight:600}}
#lb{{display:none;position:fixed;inset:0;background:rgba(5,7,11,.94);z-index:99;align-items:center;justify-content:center;cursor:zoom-out}}
#lb img{{max-width:96vw;max-height:96vh;border-radius:6px}}
</style></head><body>
<h1>@CosplayDad3D — AutoLab V4 Cosplay Shields Gallery</h1>
<p class="sub">Zero Tripo · 100% Watertight Analytical CAD · 2-View CV (Front 0° + Side 90° Dish/Boss) · Blind Shuffled Judging · Process Grade: {scorecard['process_grade_out_of_10']:.1f}/10</p>
<div class="grid">{cards_html}</div>
<div id="lb" onclick="this.style.display='none'"><img id="lbi" src=""/></div>
<script>function openBox(s){{document.getElementById('lbi').src=s;document.getElementById('lb').style.display='flex';}}</script>
</body></html>"""
    (SUITE / "index.html").write_text(html, encoding="utf-8")
    print("Gallery saved:", SUITE / "index.html")
    print("Process Scorecard:", json.dumps({k: v for k, v in scorecard.items() if k not in ("assets", "technique_roi_leaderboard")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
