#!/usr/bin/env python3
"""
AutoLab V4 Arcane Botanical — Blind A/B, Weta Confirmation Panel & Dark-Mode Gallery
====================================================================================
Provides:
  1. `make_blind_ab(asset_id, prev_tag, curr_tag, seed)` — Shuffled unlabeled A/B sheet
     with hidden key saved strictly to `*_key.json` + zero-bias judge prompt.
  2. `record_decision(asset_id, prev_tag, curr_tag, technique, judge_json, key_path)` —
     Unshuffles blind vote, enforces Hard Keep-or-Revert gate, appends to `AutoLabLedger`.
  3. `build_evolution_and_gallery()` — Builds per-prop Evolution Strips, Process Scorecard,
     and a gorgeous responsive Dark-Mode HTML Museum Gallery in Drive suite root.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    build_blind_judge_prompt,
    compose_blind_ab_sheet,
    compose_evolution_strip,
    grade_process,
    render_process_scorecard_image,
    unshuffle_and_decide,
)


SUITE_DIR = find_drive_root() / "06_Parametric_Suites" / "17_AutoLab_V4_Arcane_Botanical"
LEDGER_PATH = SUITE_DIR / "autolab_v4_botanical_ledger.jsonl"

ASSET_TITLES = {
    "P1_StaffHead": "Gnarled Root-Claw Arcane Crystal Staff Head (EmberCore 32/38mm)",
    "P2_ElvenLantern": "Elven Twisting-Vine & Moon-Crystal Hanging Lantern",
    "P3_AstralScepter": "Runic Floating-Ring Astral Scepter (EmberCore 32/38mm)",
}


def _round_metrics(tag: str) -> Dict[str, Any]:
    p = SUITE_DIR / "rounds" / tag / f"metrics_{tag}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def make_blind_ab(asset_id: str, prev_tag: str, curr_tag: str, seed: int) -> Dict[str, Any]:
    ab_dir = SUITE_DIR / "blind_ab"
    ab_dir.mkdir(parents=True, exist_ok=True)
    pm = _round_metrics(prev_tag)[asset_id]
    cm = _round_metrics(curr_tag)[asset_id]
    prev_aud = SUITE_DIR / "rounds" / prev_tag / f"{asset_id}_{prev_tag}_Audit3P.png"
    curr_aud = SUITE_DIR / "rounds" / curr_tag / f"{asset_id}_{curr_tag}_Audit3P.png"
    sheet_p = ab_dir / f"AB_{asset_id}_{prev_tag}_vs_{curr_tag}.png"
    key_p = ab_dir / f"AB_{asset_id}_{prev_tag}_vs_{curr_tag}_key.json"
    key = compose_blind_ab_sheet(
        prev_audit_img=prev_aud,
        curr_audit_img=curr_aud,
        target_concept_img=Path(cm["concept_img"]),
        out_path=sheet_p,
        prev_diff_img=Path(pm["diff_img"]),
        curr_diff_img=Path(cm["diff_img"]),
        seed=seed,
        key_out_path=key_p,
    )
    prompt = build_blind_judge_prompt(sheet_p, num_options=2, prop_class="arcane fantasy collector prop")
    prompt_p = ab_dir / f"AB_{asset_id}_{prev_tag}_vs_{curr_tag}_prompt.txt"
    prompt_p.write_text(prompt, encoding="utf-8")
    return {"sheet": str(sheet_p), "key": str(key_p), "prompt_file": str(prompt_p), "options": key["options"]}


def record_decision(
    asset_id: str,
    prev_tag: str,
    curr_tag: str,
    technique: str,
    stage: int,
    judge_json: Dict[str, Any],
    key_path: Path,
) -> Dict[str, Any]:
    ab_key = json.loads(Path(key_path).read_text(encoding="utf-8"))
    pm = _round_metrics(prev_tag)[asset_id]
    cm = _round_metrics(curr_tag)[asset_id]
    metrics_by_id = {"prev": pm["cv"], "curr": cm["cv"]}
    qa_by_id = {"prev": pm["qa_body"], "curr": cm["qa_body"]}
    dec = unshuffle_and_decide(judge_json, ab_key, metrics_by_id, qa_by_id, champion_id="prev")

    ledger = AutoLabLedger(LEDGER_PATH)
    entry = ledger.append({
        "asset_id": asset_id,
        "round_label": f"{prev_tag}->{curr_tag}",
        "stage": stage,
        "technique": technique,
        "decision": dec["decision"],
        "winner_id": dec["blind_winner_id"],
        "margin": dec["margin"],
        "prev_score": dec["scores_by_id"].get("prev"),
        "curr_score": dec["scores_by_id"].get("curr"),
        "score_delta": round((dec["scores_by_id"].get("curr", 0.0) - dec["scores_by_id"].get("prev", 0.0)), 2),
        "prev_iou": pm["cv"].get("silhouette_iou"),
        "curr_iou": cm["cv"].get("silhouette_iou"),
        "iou_delta": round(float(cm["cv"].get("silhouette_iou", 0.0)) - float(pm["cv"].get("silhouette_iou", 0.0)), 2),
        "chamfer_pct": cm["cv"].get("chamfer_dist_pct"),
        "qa_pass": bool(cm["qa_body"].get("qa_pass", False)),
        "reason": dec["reason"],
        "bottleneck_stage": dec["bottleneck_stage"],
        "bottleneck_label": dec["bottleneck_label"],
        "top_3_defects": dec["top_3_defects"],
        "why_winner_won": dec["why_winner_won"],
    })
    return entry


def build_evolution_and_gallery(champion_tags: Dict[str, str], round_history: Dict[str, List[Dict[str, Any]]], panel_scores: Dict[str, Any]) -> Dict[str, str]:
    out_dir = SUITE_DIR / "gallery"
    out_dir.mkdir(parents=True, exist_ok=True)
    strips: Dict[str, str] = {}

    for aid, stages in round_history.items():
        concept = SUITE_DIR / "concepts" / f"{aid}_Concept.jpg"
        strip_p = out_dir / f"{aid}_Evolution_Strip.png"
        compose_evolution_strip(
            target_concept_img=concept,
            stages=stages,
            out_path=strip_p,
            title=f"AUTOLAB V4 ARCANE BOTANICAL — {aid}",
        )
        strips[aid] = str(strip_p)

    scorecard_path = None
    if LEDGER_PATH.is_file():
        meta = grade_process(LEDGER_PATH)
        (SUITE_DIR / "process_meta_grade.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        sc_p = out_dir / "Process_Scorecard.png"
        render_process_scorecard_image(meta, sc_p)
        scorecard_path = str(sc_p)

    # Dark-mode responsive Museum Gallery HTML
    cards_html = []
    for aid, ctag in champion_tags.items():
        m = _round_metrics(ctag)[aid]
        qb = m["qa_body"]
        qd = m["qa_diffuser"]
        cv = m["cv"]
        ps = panel_scores.get(aid, {})
        rel_hero = f"rounds/{ctag}/{aid}_{ctag}_Hero.png"
        rel_clay4 = f"rounds/{ctag}/{aid}_{ctag}_Clay4View.png"
        rel_plate = f"rounds/{ctag}/{aid}_{ctag}_StandalonePlate.png"
        rel_diff = f"rounds/{ctag}/{aid}_{ctag}_CVDiff.png"
        rel_strip = f"gallery/{aid}_Evolution_Strip.png"
        rel_conc = f"concepts/{aid}_Concept.jpg"

        f_sc = ps.get("flash_score", "—")
        p_sc = ps.get("pro_score", "—")
        avg_sc = ps.get("mean_score", "—")
        cards_html.append(f"""
        <section class="prop-card">
          <div class="prop-hdr">
            <div>
              <h2>{html.escape(ASSET_TITLES.get(aid, aid))}</h2>
              <div class="meta">Champion: <b>{ctag}</b> &bull; Body QA: <span class="ok">{"PASS" if qb['qa_pass'] else "FAIL"}</span> ({qb['triangles']:,} tris, isl={qb['islands']}, open={qb['open_edges']}) &bull; 1.64mm Diffuser: <span class="ok">{"PASS" if qd['qa_pass'] else "FAIL"}</span> ({qd['triangles']:,} tris)</div>
            </div>
            <div class="score-badges">
              <div class="badge"><small>Flash Blind</small><strong>{f_sc}</strong></div>
              <div class="badge"><small>Senior Pro</small><strong>{p_sc}</strong></div>
              <div class="badge gold"><small>Panel Mean</small><strong>{avg_sc}</strong></div>
              <div class="badge blue"><small>Sil-IoU</small><strong>{cv.get('silhouette_iou', 0):.1f}%</strong></div>
            </div>
          </div>
          <div class="plate-row">
            <figure><img src="{rel_plate}" alt="{aid} Standalone Plate"><figcaption>Apples-to-Apples Weta Confirmation Plate (Concept | Backlit Hero | Front / Side / Top Matte Clay)</figcaption></figure>
          </div>
          <div class="grid-4">
            <figure><img src="{rel_conc}" alt="Concept"><figcaption>Target Concept (0° Ortho)</figcaption></figure>
            <figure><img src="{rel_hero}" alt="Hero"><figcaption>Backlit EmberCore Hero</figcaption></figure>
            <figure><img src="{rel_clay4}" alt="Clay 4-View"><figcaption>4-Angle Honest Matte Clay</figcaption></figure>
            <figure><img src="{rel_diff}" alt="CV Diff"><figcaption>CV Silhouette Diff ({cv.get('silhouette_iou', 0):.1f}% IoU, {cv.get('chamfer_dist_pct', 0):.2f}% Ch)</figcaption></figure>
          </div>
          <figure class="strip"><img src="{rel_strip}" alt="Evolution Strip"><figcaption>{aid} Blind Keep-or-Revert Evolution Strip</figcaption></figure>
        </section>
        """)

    sc_html = (
        f'<section class="prop-card"><h2>AutoLab Process Meta-Grade Scorecard</h2><img src="gallery/Process_Scorecard.png" alt="Scorecard"></section>'
        if scorecard_path
        else ""
    )

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>AutoLab V4 — Twisted Botanical Sculpting & Arcane EmberCore Museum Gallery</title>
<style>
  :root {{ --bg:#0b0e14; --card:#131823; --border:#273145; --txt:#e8eef7; --muted:#95a4bc; --gold:#f0c975; --ok:#4ade80; --blue:#60a5fa; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; padding:28px; background:var(--bg); color:var(--txt); font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
  header {{ max-width:1520px; margin:0 auto 28px; padding-bottom:18px; border-bottom:1px solid var(--border); }}
  h1 {{ margin:0 0 6px; font-size:28px; color:var(--gold); letter-spacing:0.3px; }}
  .sub {{ color:var(--muted); margin:0; }}
  .prop-card {{ max-width:1520px; margin:0 auto 30px; background:var(--card); border:1px solid var(--border); border-radius:14px; padding:20px; }}
  .prop-hdr {{ display:flex; justify-content:space-between; align-items:center; gap:16px; flex-wrap:wrap; margin-bottom:14px; }}
  h2 {{ margin:0 0 4px; font-size:20px; }}
  .meta {{ color:var(--muted); font-size:13px; }}
  .ok {{ color:var(--ok); font-weight:600; }}
  .score-badges {{ display:flex; gap:10px; }}
  .badge {{ background:#1b2333; border:1px solid var(--border); border-radius:10px; padding:8px 14px; text-align:center; min-width:86px; }}
  .badge small {{ display:block; font-size:11px; color:var(--muted); text-transform:uppercase; }}
  .badge strong {{ font-size:19px; }}
  .badge.gold {{ border-color:var(--gold); }} .badge.gold strong {{ color:var(--gold); }}
  .badge.blue {{ border-color:var(--blue); }} .badge.blue strong {{ color:var(--blue); }}
  .grid-4 {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-top:12px; }}
  figure {{ margin:0; background:#0d111a; border:1px solid var(--border); border-radius:10px; overflow:hidden; }}
  img {{ width:100%; display:block; height:auto; }}
  figcaption {{ padding:8px 10px; font-size:12px; color:var(--muted); }}
  .strip {{ margin-top:12px; }}
</style>
</head>
<body>
  <header>
    <h1>AutoLab V4 — Twisted Botanical Sculpting, Faceted Crystal Cradles &amp; Arcane EmberCore Lighting</h1>
    <p class="sub">100% Zero-Tripo programmatic CAD (`cosplaydad/cad/parts/arcane_botanical.py`) &bull; Watertight STLs + 1.64 mm Printable Diffuser Shells &bull; Un-anchored Weta Blind Rubric (Flash + Senior Pro)</p>
  </header>
  {''.join(cards_html)}
  {sc_html}
</body>
</html>"""

    gal_p = SUITE_DIR / "gallery.html"
    gal_p.write_text(page, encoding="utf-8")
    return {"gallery_html": str(gal_p), "scorecard": scorecard_path or "", **strips}
