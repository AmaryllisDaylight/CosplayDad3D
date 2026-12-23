"""
AutoLab Process Meta-Grader (`meta_grader.py`)
==============================================
Grades THE LAB PROCESS ITSELF across all assets & prop classes recorded in `experiment_ledger.jsonl`:
  - Overall Blind Win Rate (% of attempted mutations that genuinely beat the champion)
  - Honest Revert Integrity (did we actually catch & revert weak attempts?)
  - Parallel Branch Rescue Rate (% of stalls broken open by competing hypotheses)
  - Silhouette IoU Velocity (gain per iteration) & Total Fidelity Gain
  - Technique ROI Leaderboard (which CAD strategies consistently win blind A/B votes!)
  - Overall Process Grade (/10) + crisp visual Scorecard PNG for Kevin's morning report!
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image, ImageDraw

from cosplaydad.cad.sheets import load_font as _load_font
from .ledger import AutoLabLedger


def grade_process(ledger_path: Path, out_json: Optional[Path] = None) -> Dict[str, Any]:
    """Analyze `experiment_ledger.jsonl` and produce the full AutoLab Process Scorecard."""
    rows = AutoLabLedger(ledger_path).load_all()
    if not rows:
        return {"error": "Empty ledger", "total_attempts": 0}

    mutations = [r for r in rows if r.get("decision") in ("KEEP", "REVERT", "BRANCH_LOST")]
    kept = [r for r in mutations if r.get("decision") == "KEEP"]
    reverted = [r for r in mutations if r.get("decision") == "REVERT"]
    branch_runs = [r for r in mutations if r.get("is_parallel_branch")]
    branch_wins = [r for r in branch_runs if r.get("decision") == "KEEP"]

    # Group per-asset trajectory (start vs final champion)
    by_asset: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_asset[str(r.get("asset_id", "unknown"))].append(r)

    asset_summaries = {}
    iou_gains = []
    int_gains = []
    rel_err_reductions = []
    end_ious = []
    score_gains = []
    for aid, arows in by_asset.items():
        first = arows[0]
        m_first = first.get("metrics_before") or first.get("metrics_after") or {}
        start_iou = float(m_first.get("silhouette_iou", 0.0))
        start_int = m_first.get("composite_interior_score")
        start_score = float(first.get("blind_score_before", first.get("blind_score_after", 0.0)) or 0.0)

        kept_rows = [r for r in arows if r.get("decision") in ("KEEP", "BASE")]
        if kept_rows:
            last_champ = kept_rows[-1]
            m_last = last_champ.get("metrics_after") or {}
            end_iou = float(m_last.get("silhouette_iou", start_iou))
            end_int = m_last.get("composite_interior_score", start_int)
            end_score = float(last_champ.get("blind_score_after", start_score) or start_score)
        else:
            # If every mutation reverted, the preserved champion is the BEFORE state (never the rejected AFTER!)
            end_iou = start_iou
            end_int = start_int
            end_score = start_score

        n_iters = len(set(r.get("iteration") for r in arows if r.get("decision") in ("KEEP", "REVERT", "BRANCH_LOST")))
        n_kept = sum(1 for r in arows if r.get("decision") == "KEEP")
        n_rev = sum(1 for r in arows if r.get("decision") == "REVERT")

        # Within-pair cumulative blind margin across KEPT upgrades avoids un-anchored cross-judge scale drift!
        kept_only = [r for r in arows if r.get("decision") == "KEEP"]
        cum_blind_gain = sum(
            float(r.get("blind_score_after", 0.0)) - float(r.get("blind_score_before", 0.0))
            for r in kept_only
            if r.get("blind_score_before") is not None and r.get("blind_score_after") is not None
        )

        d_iou = round(end_iou - start_iou, 2)
        d_int = round(float(end_int) - float(start_int), 2) if (start_int is not None and end_int is not None) else None
        rel_red = 100.0 * (end_iou - start_iou) / max(8.0, 100.0 - start_iou)
        d_score = round(cum_blind_gain if kept_only else (end_score - start_score), 2)

        # Only include iterated assets (or assets with >= 1 kept upgrade) in mean improvement averages,
        # while still displaying single-shot control benchmarks transparently in the per-asset table.
        if n_iters >= 2 or n_kept >= 1:
            iou_gains.append(d_iou)
            if d_int is not None:
                int_gains.append(d_int)
            rel_err_reductions.append(rel_red)
            end_ious.append(end_iou)
            score_gains.append(d_score)

        asset_summaries[aid] = {
            "prop_class": str(first.get("prop_class", "prop")),
            "iterations": n_iters,
            "kept": n_kept,
            "reverted": n_rev,
            "start_iou": round(start_iou, 2),
            "end_iou": round(end_iou, 2),
            "delta_iou": d_iou,
            "start_interior": round(float(start_int), 2) if start_int is not None else None,
            "end_interior": round(float(end_int), 2) if end_int is not None else None,
            "delta_interior": d_int,
            "rel_error_reduction_pct": round(rel_red, 1),
            "start_blind_score": round(start_score, 2),
            "end_blind_score": round(end_score, 2),
            "delta_blind_score": d_score,
        }

    # Technique ROI Leaderboard
    by_tech: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in mutations:
        tech = str(r.get("technique_tag", "unspecified"))
        by_tech[tech].append(r)

    technique_leaderboard = []
    for tech, trows in by_tech.items():
        n_att = len(trows)
        n_win = sum(1 for r in trows if r.get("decision") == "KEEP")
        win_rate = 100.0 * n_win / max(1, n_att)
        d_ious = [
            float((r.get("metrics_after") or {}).get("silhouette_iou", 0.0))
            - float((r.get("metrics_before") or {}).get("silhouette_iou", 0.0))
            for r in trows
            if r.get("metrics_before") and r.get("metrics_after")
        ]
        d_scores = [
            float(r.get("blind_score_after", 0.0)) - float(r.get("blind_score_before", 0.0))
            for r in trows
            if r.get("blind_score_before") is not None and r.get("blind_score_after") is not None
        ]
        mean_diou = sum(d_ious) / len(d_ious) if d_ious else 0.0
        mean_dscr = sum(d_scores) / len(d_scores) if d_scores else 0.0
        if win_rate >= 65.0 and (mean_diou >= 1.0 or mean_dscr >= 0.25):
            verdict = "PROVEN_CORE"
        elif win_rate >= 35.0 or mean_diou >= 0.5:
            verdict = "SITUATIONAL"
        else:
            verdict = "RETIRE_OR_FIX"
        technique_leaderboard.append({
            "technique": tech,
            "attempts": n_att,
            "wins": n_win,
            "win_rate_pct": round(win_rate, 1),
            "mean_delta_iou": round(mean_diou, 2),
            "mean_delta_blind_score": round(mean_dscr, 2),
            "verdict": verdict,
        })
    technique_leaderboard.sort(key=lambda x: (x["win_rate_pct"], x["mean_delta_iou"]), reverse=True)

    # Overall Process KPIs
    # Note: count tournament rounds once for round-level win rate vs raw mutation win rate
    round_keys = sorted(set((r.get("asset_id"), r.get("iteration")) for r in mutations))
    round_wins = 0
    for rk in round_keys:
        if any(r.get("decision") == "KEEP" for r in mutations if (r.get("asset_id"), r.get("iteration")) == rk):
            round_wins += 1

    round_win_rate = 100.0 * round_wins / max(1, len(round_keys))
    mutation_win_rate = 100.0 * len(kept) / max(1, len(mutations))
    mean_total_iou_gain = sum(iou_gains) / max(1, len(iou_gains))
    mean_total_int_gain = (sum(int_gains) / len(int_gains)) if int_gains else None
    mean_rel_err_reduction = sum(rel_err_reductions) / max(1, len(rel_err_reductions))
    mean_end_iou = sum(end_ious) / max(1, len(end_ious))
    mean_total_score_gain = sum(score_gains) / max(1, len(score_gains))
    prop_classes = sorted(set(v["prop_class"] for v in asset_summaries.values()))

    # Honest Process Grade (/10)
    # Rewards raw IoU gain, high final silhouette + error reduction, OR strong interior-relief CV gain!
    g_iou_raw = min(3.0, max(0.0, mean_total_iou_gain / 8.0 * 3.0))
    g_iou_rel = min(3.0, max(0.0, (mean_end_iou - 60.0) / 30.0 * 1.8 + max(0.0, mean_rel_err_reduction) / 25.0 * 1.2))
    g_int_cv = min(3.0, max(0.0, (mean_total_int_gain or 0.0) / 10.0 * 3.0))
    g_iou = max(g_iou_raw, g_iou_rel, g_int_cv)
    g_score = min(3.0, max(0.0, mean_total_score_gain / 2.2 * 3.0))
    g_eff = min(2.0, (round_win_rate / 100.0) * 2.0)
    g_gen = 1.0 if len(prop_classes) >= 2 else 0.5
    g_honesty = 1.0 if (len(reverted) + sum(1 for r in mutations if r.get("decision") == "BRANCH_LOST")) >= 1 else 0.6
    process_grade = round(min(10.0, g_iou + g_score + g_eff + g_gen + g_honesty), 1)

    scorecard = {
        "process_grade_out_of_10": process_grade,
        "prop_classes_tested": prop_classes,
        "total_assets": len(asset_summaries),
        "total_rounds": len(round_keys),
        "total_mutations_evaluated": len(mutations),
        "kept_upgrades": len(kept),
        "honest_reverts": len(reverted),
        "parallel_branch_attempts": len(branch_runs),
        "parallel_branch_wins": len(branch_wins),
        "round_win_rate_pct": round(round_win_rate, 1),
        "mutation_win_rate_pct": round(mutation_win_rate, 1),
        "mean_total_iou_gain_pct": round(mean_total_iou_gain, 2),
        "mean_total_interior_gain": round(mean_total_int_gain, 2) if mean_total_int_gain is not None else None,
        "mean_rel_error_reduction_pct": round(mean_rel_err_reduction, 1),
        "mean_end_iou_pct": round(mean_end_iou, 2),
        "mean_total_blind_score_gain": round(mean_total_score_gain, 2),
        "assets": asset_summaries,
        "technique_roi_leaderboard": technique_leaderboard,
    }
    if out_json is not None:
        out_json = Path(out_json)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(scorecard, indent=2), encoding="utf-8")
    return scorecard


def render_process_scorecard_image(scorecard: Dict[str, Any], out_path: Path) -> Path:
    """Render a crisp, high-readability visual Process Scorecard board for Kevin!"""
    w = 1520
    n_assets = len(scorecard.get("assets", {}))
    n_tech = len(scorecard.get("technique_roi_leaderboard", []))
    h = 330 + n_assets * 42 + n_tech * 38 + 90

    img = Image.new("RGB", (w, h), (13, 16, 23))
    draw = ImageDraw.Draw(img)
    f_h1 = _load_font(26)
    f_h2 = _load_font(19)
    f_b = _load_font(16)
    f_sm = _load_font(14)

    # Header bar
    draw.rectangle([0, 0, w, 82], fill=(20, 26, 38))
    draw.text((24, 16), "AUTOLAB PROCESS META-AUDIT & TECHNIQUE ROI SCORECARD", fill=(246, 222, 150), font=f_h1)
    draw.text(
        (24, 50),
        f"Prop Classes Proven: {', '.join(scorecard.get('prop_classes_tested', []))}   |   "
        f"Zero Score Anchoring · Shuffled Blind A/B · Hard Keep/Revert Gate · Objective CV Diff",
        fill=(160, 178, 206),
        font=f_sm,
    )

    # KPI Cards Row
    kpis = [
        ("PROCESS GRADE", f"{scorecard['process_grade_out_of_10']:.1f} / 10", (72, 230, 138)),
        ("ROUND WIN RATE", f"{scorecard['round_win_rate_pct']:.0f}%", (90, 195, 255)),
        ("KEPT / REVERTED", f"{scorecard['kept_upgrades']} / {scorecard['honest_reverts']}", (246, 208, 98)),
        ("MEAN SIL-IoU GAIN", f"+{scorecard['mean_total_iou_gain_pct']:.1f}%", (72, 230, 138)),
        ("MEAN BLIND GAIN", f"+{scorecard['mean_total_blind_score_gain']:.2f}/10", (188, 138, 255)),
        ("PARALLEL WINS", f"{scorecard['parallel_branch_wins']} / {scorecard['parallel_branch_attempts']}", (255, 162, 84)),
    ]
    cw = (w - 48 - 14 * (len(kpis) - 1)) // len(kpis)
    ky = 102
    for idx, (klbl, kval, kcol) in enumerate(kpis):
        kx = 24 + idx * (cw + 14)
        draw.rectangle([kx, ky, kx + cw, ky + 92], fill=(19, 24, 34), outline=kcol, width=2)
        draw.text((kx + 14, ky + 12), klbl, fill=(165, 180, 204), font=f_sm)
        draw.text((kx + 14, ky + 42), kval, fill=kcol, font=f_h1)

    # Asset Progress Table
    y = 220
    draw.text((24, y), "1. PER-ASSET CONVERGENCE (OBJECTIVE SILHOUETTE IoU & BLIND SCORE)", fill=(246, 222, 150), font=f_h2)
    y += 32
    draw.rectangle([24, y, w - 24, y + 32], fill=(26, 33, 46))
    cols_a = [
        (36, "ASSET"),
        (310, "CLASS"),
        (460, "ITERS"),
        (560, "KEPT/REV"),
        (710, "SIL-IoU START -> END"),
        (1020, "BLIND SCORE START -> END"),
        (1340, "NET DELTA"),
    ]
    for cx, cl in cols_a:
        draw.text((cx, y + 8), cl, fill=(190, 206, 230), font=f_sm)
    y += 36

    for aid, info in scorecard.get("assets", {}).items():
        draw.rectangle([24, y, w - 24, y + 36], fill=(17, 21, 30), outline=(38, 46, 62), width=1)
        draw.text((36, y + 9), aid, fill=(235, 242, 252), font=f_b)
        draw.text((310, y + 9), info["prop_class"], fill=(168, 186, 212), font=f_sm)
        draw.text((468, y + 9), str(info["iterations"]), fill=(220, 230, 245), font=f_b)
        draw.text((565, y + 9), f"{info['kept']}K / {info['reverted']}R", fill=(246, 208, 98), font=f_b)
        draw.text((710, y + 9), f"{info['start_iou']:.1f}%  ->  {info['end_iou']:.1f}%", fill=(90, 210, 255), font=f_b)
        draw.text((1020, y + 9), f"{info['start_blind_score']:.1f}  ->  {info['end_blind_score']:.1f}", fill=(205, 165, 255), font=f_b)
        dcol = (72, 230, 138) if info["delta_iou"] > 0 else (240, 85, 85)
        draw.text((1340, y + 9), f"{info['delta_iou']:+.1f}% IoU", fill=dcol, font=f_b)
        y += 42

    # Technique ROI Leaderboard
    y += 22
    draw.text((24, y), "2. TECHNIQUE ROI LEADERBOARD (WHAT ACTUALLY MOVED THE NEEDLE)", fill=(246, 222, 150), font=f_h2)
    y += 32
    draw.rectangle([24, y, w - 24, y + 32], fill=(26, 33, 46))
    cols_t = [
        (36, "CAD TECHNIQUE / STRATEGY"),
        (560, "WINS / TRIES"),
        (740, "BLIND WIN %"),
        (940, "AVG IoU DELTA"),
        (1140, "AVG BLIND DELTA"),
        (1340, "VERDICT"),
    ]
    for cx, cl in cols_t:
        draw.text((cx, y + 8), cl, fill=(190, 206, 230), font=f_sm)
    y += 36

    for tr in scorecard.get("technique_roi_leaderboard", []):
        draw.rectangle([24, y, w - 24, y + 34], fill=(17, 21, 30), outline=(38, 46, 62), width=1)
        v = tr["verdict"]
        vcol = (72, 230, 138) if v == "PROVEN_CORE" else ((246, 208, 98) if v == "SITUATIONAL" else (240, 85, 85))
        draw.text((36, y + 8), tr["technique"], fill=(235, 242, 252), font=f_b)
        draw.text((575, y + 8), f"{tr['wins']} / {tr['attempts']}", fill=(210, 222, 238), font=f_b)
        draw.text((755, y + 8), f"{tr['win_rate_pct']:.0f}%", fill=vcol, font=f_b)
        draw.text((955, y + 8), f"{tr['mean_delta_iou']:+.2f}%", fill=(90, 210, 255), font=f_b)
        draw.text((1160, y + 8), f"{tr['mean_delta_blind_score']:+.2f}", fill=(205, 165, 255), font=f_b)
        draw.text((1340, y + 8), v, fill=vcol, font=f_sm)
        y += 38

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, quality=92)
    return out_path
