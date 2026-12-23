"""
AutoLab Experiment Ledger & Error-Budget Bottleneck Router (`ledger.py`)
========================================================================
Records every mutation, parallel branch, Keep/Revert gate decision, CV metric delta,
and blind A/B score in an append-only JSONL ledger so the Process Meta-Grader can
audit & improve the lab methodology itself.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any, Dict, List, Optional


class AutoLabLedger:
    """Append-only structured experiment log for any AutoLab run."""

    def __init__(self, ledger_path: Path):
        self.path = Path(ledger_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, record: Dict[str, Any]) -> Dict[str, Any]:
        entry = {
            "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
            **record,
        }
        with open(self.path, "a", encoding="utf-8") as fp:
            fp.write(json.dumps(entry) + "\n")
        return entry

    def load_all(self) -> List[Dict[str, Any]]:
        if not self.path.is_file():
            return []
        rows = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
        return rows

    def consecutive_stalls(self, asset_id: str) -> int:
        rows = [r for r in self.load_all() if r.get("asset_id") == asset_id]
        stalls = 0
        for r in reversed(rows):
            if r.get("decision") == "REVERT":
                stalls += 1
            elif r.get("decision") == "KEEP":
                break
        return stalls


def route_next_bottleneck(
    metrics: Dict[str, Any],
    judge_feedback: Optional[Dict[str, Any]] = None,
    consecutive_stalls: int = 0,
    interior_metrics: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Error-Budget Router: strictly prioritizes the #1 largest visual error!
      Stage 1: Macro Silhouette & Proportions (BANS micro-detailing until outline matches!)
      Stage 2: Primary Structural Architecture & True Negative-Space Voids
      Stage 3: Secondary Surface Relief, Interior Fidelity (`interior_diff`), Depth & Craft
      Stage 4: Micro-Ornament & Collector Finish
    Automatically escalates to `PARALLEL_BRANCH_PIVOT` whenever an asset stalls!
    """
    sil_iou = float(metrics.get("silhouette_iou", 0.0))
    outer_iou = float(metrics.get("outer_envelope_iou", 0.0))
    w_mae = float(metrics.get("width_profile_mae", 1.0))
    void_filled = float(metrics.get("void_filled_pct", 0.0))
    void_match = float(metrics.get("void_match_score", 100.0))
    relief = metrics.get("relief_contrast")

    # Pull interior_diff metrics either from explicit arg or merged `metrics` dict
    im = interior_metrics if interior_metrics is not None else metrics
    int_score = im.get("composite_interior_score")
    int_edge_f1 = im.get("edge_f1_pct")
    int_ncc = im.get("cavity_ncc_pct")
    int_worst = im.get("worst_band") if isinstance(im.get("worst_band"), dict) else None

    reg_mae = metrics.get("regional_width_mae", {})
    reg_bias = metrics.get("regional_width_bias", {})
    worst_band = max(reg_mae.items(), key=lambda kv: kv[1])[0] if reg_mae else "Q2_LowerMid_25_50"
    worst_bias = float(reg_bias.get(worst_band, 0.0))
    bias_dir = "TOO WIDE (trim Blue)" if worst_bias > 0 else "TOO NARROW (add Red)"

    judge_stage = int((judge_feedback or {}).get("bottleneck_stage", 1))
    defects = list((judge_feedback or {}).get("top_3_defects", []))

    interior_weak = (
        (int_score is not None and float(int_score) < 62.0)
        or (int_edge_f1 is not None and float(int_edge_f1) < 55.0)
    )

    # Hard Stage-1 Gate: forbid micro-polish while outer silhouette/proportions are off!
    if outer_iou < 73.0 or sil_iou < 66.0 or w_mae > 0.048:
        stage = 1
        stage_name = "STAGE_1_MACRO_SILHOUETTE_AND_PROPORTIONS"
        directive = (
            f"LOCK SILHOUETTE FIRST (Sil-IoU={sil_iou:.1f}%, Outer-IoU={outer_iou:.1f}%, W-MAE={w_mae:.3f}). "
            f"Worst band: {worst_band} is {bias_dir} ({worst_bias*100:+.1f}%H). "
            f"DO NOT polish micro-filigree yet — fix outer curve, guard/head span, and mass distribution directly against blueprint!"
        )
    elif void_filled > 2.8 or void_match < 55.0 or judge_stage == 2:
        stage = 2
        stage_name = "STAGE_2_ARCHITECTURE_AND_NEGATIVE_SPACE"
        directive = (
            f"CARVE TRUE ARCHITECTURE & VOIDS (Void-Match={void_match:.1f}%, Filled-Void={void_filled:.1f}%). "
            f"Open true light-passing cutouts/windows/ribs/sockets and sculpt primary 3D structural cross-sections."
        )
    elif interior_weak or (relief is not None and float(relief) < 7.5) or judge_stage == 3:
        stage = 3
        stage_name = "STAGE_3_SECONDARY_RELIEF_AND_CRAFT"
        if int_score is not None:
            wb_lbl = (
                f"{int_worst.get('band')} ({int_worst.get('score', 0):.1f}/100)"
                if int_worst and int_worst.get("band")
                else "interior"
            )
            directive = (
                f"ELEVATE 3D INTERIOR RELIEF (Interior={float(int_score):.1f}/100, "
                f"EdgeF1={float(int_edge_f1 or 0):.1f}%, CavityNCC={float(int_ncc or 0):.1f}%). "
                f"Priority interior zone: {wb_lbl}. Deepen cavities, sharpen step ridges, and align sculptural ribs to concept!"
            )
        else:
            directive = (
                f"ELEVATE 3D RELIEF & SURFACE CRAFT (Clay Relief={relief}). "
                f"Add crisp proud sculptural layers, bevels, fullers, carved runes, weaves, or multi-Z parallax frames."
            )
    else:
        stage = 4
        stage_name = "STAGE_4_MICRO_ORNAMENT_AND_COLLECTOR_POLISH"
        directive = "Execute collector-grade micro-chamfers, finials, fasteners, and silhouette edge crispness."

    pivot_mode = "PARALLEL_BRANCH_PIVOT" if consecutive_stalls >= 1 else "SINGLE_TARGETED_SURGERY"
    return {
        "stage": stage,
        "stage_name": stage_name,
        "mode": pivot_mode,
        "consecutive_stalls": consecutive_stalls,
        "worst_band": (int_worst.get("band") if (stage == 3 and int_worst and int_worst.get("band")) else worst_band),
        "worst_band_bias": round(worst_bias, 4),
        "interior_score": round(float(int_score), 2) if int_score is not None else None,
        "directive": directive,
        "judge_defects": defects,
    }
