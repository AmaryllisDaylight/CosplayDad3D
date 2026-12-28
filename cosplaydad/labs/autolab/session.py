#!/usr/bin/env python3
"""
AutoLab Session Controller (`cosplaydad.labs.autolab.session`)
==============================================================
Thin, opt-in state & discipline controller that orchestrates standardized
AutoLab runs on Google Drive without hiding or locking out lower-level APIs:

  <session_dir>/
    00_Blueprint/           # concept_blueprint.json
    01_Rounds/<round_id>/   # STL, renders, sil diff, interior diff, metrics.json
    02_Blind_Judge/         # shuffled blind sheets, hidden keys, verdicts
    03_Champion/            # active winning STL + champion.json
    experiment_ledger.jsonl # append-only AutoLabLedger (canonical meta_grader schema)
"""

from __future__ import annotations

import json
import shutil
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional

from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl
from cosplaydad.labs.autolab.interior_diff import compare_interior_relief
from cosplaydad.labs.autolab.judge import (
    build_blind_judge_prompt,
    compose_blind_tournament_sheet,
    compose_evolution_strip,
    decide_dual_tier,
    unshuffle_and_decide,
)
from cosplaydad.labs.autolab.ledger import AutoLabLedger, route_next_bottleneck
from cosplaydad.labs.autolab.meta_grader import grade_process, render_process_scorecard_image
from cosplaydad.labs.autolab.pipelines import render_audit_bundle
from cosplaydad.labs.autolab.vision_diff import compare_stl_to_concept, extract_concept_blueprint


def _compact_metrics(round_metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Extract the compact CV dictionary expected by `judge.py` and `meta_grader.py`."""
    qa = round_metrics.get("qa") or {}
    return {
        "silhouette_iou": round(float(round_metrics.get("silhouette_iou") or 0.0), 2),
        "outer_envelope_iou": round(float(round_metrics.get("outer_envelope_iou") or 0.0), 2),
        "void_match_score": round(float(round_metrics.get("void_match_score") or 0.0), 2),
        "width_profile_mae": round(float(round_metrics.get("width_profile_mae") or 0.0), 4),
        "chamfer_dist_pct": round(float(round_metrics.get("chamfer_dist_pct") or 0.0), 3),
        "relief_contrast": round(float(round_metrics.get("relief_contrast") or 0.0), 2),
        "cliff_area_pct": round(float(qa.get("cliff_area_pct") or 0.0), 2),
        "composite_interior_score": (
            round(float(round_metrics["composite_interior_score"]), 2)
            if round_metrics.get("composite_interior_score") is not None
            else None
        ),
    }


def _round_qa_gate(round_metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize `audit_prop_stl` output to `{"qa_pass": bool, ...}` for fail-closed judging."""
    qa = dict(round_metrics.get("qa") or {})
    surface_clean = bool(qa.get("surface_clean", True))
    if "qa_pass" not in qa:
        qa["qa_pass"] = bool(
            qa.get("is_closed_manifold", False)
            and int(qa.get("islands", 0)) == 1
            and surface_clean
        )
    elif not surface_clean:
        # Fail closed: jagged heightmap cliff spikes must NEVER pass champion promotion!
        qa["qa_pass"] = False

    # Opt-in Wave-1 Ferrari fail-closed gate (100% no-op when `ferrari` is absent)
    ferrari = round_metrics.get("ferrari")
    if isinstance(ferrari, dict) and ferrari.get("strict_gate", True) and not ferrari.get("qa_pass", False):
        qa["qa_pass"] = False
        qa["ferrari_qa_pass"] = False
        qa["ferrari_failures"] = list(ferrari.get("failures") or [])

    # Opt-in Stage-2 3-Axis orthographic CV fail-closed gate (100% no-op when `three_axis` is absent)
    three_axis = round_metrics.get("three_axis")
    if isinstance(three_axis, dict) and not three_axis.get("passed", True):
        qa["qa_pass"] = False
        qa["three_axis_qa_pass"] = False
        qa["three_axis_failures"] = list(three_axis.get("failures") or [])
    return qa


class AutoLabSession:
    """Thin stateful controller for a single AutoLab asset sprint."""

    def __init__(
        self,
        session_dir: Path,
        asset_id: str,
        concept_img: Path,
        domain: str = "weapon",
        target_height_mm: float = 380.0,
        ledger_path: Optional[Path] = None,
    ):
        self.root = Path(session_dir)
        self.asset_id = str(asset_id)
        self.concept_img = Path(concept_img)
        self.domain = str(domain).lower().strip()
        self.target_height_mm = float(target_height_mm)

        self.blueprint_dir = self.root / "00_Blueprint"
        self.rounds_dir = self.root / "01_Rounds"
        self.blind_dir = self.root / "02_Blind_Judge"
        self.champion_dir = self.root / "03_Champion"
        for d in (self.blueprint_dir, self.rounds_dir, self.blind_dir, self.champion_dir):
            d.mkdir(parents=True, exist_ok=True)

        self.ledger = AutoLabLedger(ledger_path or (self.root / "experiment_ledger.jsonl"))
        self._champion_state_path = self.champion_dir / "champion.json"

    def round_dir(self, round_id: str) -> Path:
        d = self.rounds_dir / str(round_id)
        d.mkdir(parents=True, exist_ok=True)
        return d

    def get_champion(self) -> Optional[Dict[str, Any]]:
        if not self._champion_state_path.is_file():
            return None
        return json.loads(self._champion_state_path.read_text(encoding="utf-8"))

    def set_champion(self, round_id: str, stl_path: Path, metrics: Dict[str, Any]) -> Dict[str, Any]:
        stl_path = Path(stl_path)
        champ_stl = self.champion_dir / f"{self.asset_id}_CHAMPION.stl"
        if stl_path.is_file() and stl_path.resolve() != champ_stl.resolve():
            shutil.copy2(stl_path, champ_stl)
        state = {
            "asset_id": self.asset_id,
            "round_id": round_id,
            "source_stl": str(stl_path),
            "champion_stl": str(champ_stl),
            "silhouette_iou": metrics.get("silhouette_iou"),
            "composite_interior_score": metrics.get("composite_interior_score"),
            "audit_sheet": metrics.get("audit_sheet"),
            "ortho_clay": metrics.get("ortho_clay"),
            "diff_sil": metrics.get("diff_sil"),
            "diff_interior": metrics.get("diff_interior"),
        }
        self._champion_state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        return state

    def extract_blueprint(self) -> Dict[str, Any]:
        bp_json = self.blueprint_dir / "concept_blueprint.json"
        if bp_json.is_file():
            return json.loads(bp_json.read_text(encoding="utf-8"))
        return extract_concept_blueprint(
            self.concept_img,
            out_json=bp_json,
            target_height_mm=self.target_height_mm,
        )

    def evaluate_round(
        self,
        round_id: str,
        stl_path: Path,
        bed_stl_path: Optional[Path] = None,
        render_samples: int = 36,
        skip_render: bool = False,
        existing_ortho_clay: Optional[Path] = None,
        existing_audit_sheet: Optional[Path] = None,
        concept_override: Optional[Path] = None,
        allow_mirror_x: bool = True,
    ) -> Dict[str, Any]:
        """
        Run the complete objective evaluation suite for one AutoLab round:
          1. Watertight + surface-spike QA (`audit_prop_stl`) + printability QA (`audit_dfam_part`)
          2. Studio audit sheet + 0-deg ortho clay render + grazing macro (unless `skip_render=True`)
          3. Silhouette CV diff (`compare_stl_to_concept`; pass `allow_mirror_x=False` on asymmetric props!)
          4. Interior Relief CV diff (`compare_interior_relief` when ortho clay exists)
          5. Error-Budget Bottleneck Routing (`route_next_bottleneck`)
        """
        rdir = self.round_dir(round_id)
        stl_path = Path(stl_path)
        concept_ref = Path(concept_override) if concept_override else self.concept_img

        qa = audit_prop_stl(stl_path)
        if not qa.get("surface_clean", True):
            warnings.warn(
                f"{self.asset_id} {round_id}: surface spike audit FAILED "
                f"(cliff_area_pct={qa.get('cliff_area_pct')}% > 3.5%). "
                "Inspect grazing close-up; champion promotion will fail closed.",
                RuntimeWarning,
                stacklevel=2,
            )
        dfam = audit_dfam_part(Path(bed_stl_path) if bed_stl_path else stl_path)

        render_info: Dict[str, Any] = {}
        ortho_clay = Path(existing_ortho_clay) if existing_ortho_clay else None
        audit_sheet = Path(existing_audit_sheet) if existing_audit_sheet else None

        if not skip_render and (ortho_clay is None or audit_sheet is None):
            render_info = render_audit_bundle(
                stl_path,
                out_dir=rdir,
                domain=self.domain,
                stem=f"{self.asset_id}_{round_id}",
                title=f"{self.asset_id} — {round_id}",
                samples=render_samples,
            )
            if ortho_clay is None:
                ortho_clay = Path(render_info["ortho_clay"])
            if audit_sheet is None:
                audit_sheet = Path(render_info["audit_sheet"])

        # Always measure relief_contrast on clean ortho_clay when available (avoids 2x2 title/border pollution!)
        clay_for_contrast = ortho_clay if (ortho_clay and ortho_clay.is_file()) else audit_sheet
        diff_sil = rdir / f"{round_id}_diff_sil.jpg"
        sil_metrics = compare_stl_to_concept(
            stl_path,
            concept_ref,
            out_diff_img=diff_sil,
            clay_render_path=clay_for_contrast if (clay_for_contrast and clay_for_contrast.is_file()) else None,
            title=f"{self.asset_id} {round_id} — Silhouette Diff",
            allow_mirror_x=allow_mirror_x,
        )

        interior_metrics: Optional[Dict[str, Any]] = None
        diff_int: Optional[Path] = None
        if ortho_clay is not None and ortho_clay.is_file():
            diff_int = rdir / f"{round_id}_diff_interior.jpg"
            interior_metrics = compare_interior_relief(
                ortho_clay,
                concept_ref,
                out_diagnostic_img=diff_int,
                title=f"{self.asset_id} {round_id} — Interior Relief Diff",
            )

        stalls = self.ledger.consecutive_stalls(self.asset_id)
        bottleneck = route_next_bottleneck(
            sil_metrics,
            consecutive_stalls=stalls,
            interior_metrics=interior_metrics,
        )

        result: Dict[str, Any] = {
            "asset_id": self.asset_id,
            "round_id": round_id,
            "domain": self.domain,
            "stl": str(stl_path),
            "bed_stl": str(bed_stl_path) if bed_stl_path else None,
            "concept_ref": str(concept_ref),
            "qa": qa,
            "dfam": dfam,
            "ortho_clay": str(ortho_clay) if ortho_clay else None,
            "audit_sheet": str(audit_sheet) if audit_sheet else None,
            "grazing_macro": render_info.get("grazing_macro"),
            "panel_description": render_info.get("panel_description", ""),
            "strip_header_px": int(render_info.get("strip_header_px", 42)),
            "diff_sil": str(diff_sil),
            "diff_interior": str(diff_int) if diff_int else None,
            "silhouette": sil_metrics,
            "interior": interior_metrics,
            "bottleneck": bottleneck,
            "silhouette_iou": sil_metrics.get("silhouette_iou"),
            "outer_envelope_iou": sil_metrics.get("outer_envelope_iou"),
            "void_match_score": sil_metrics.get("void_match_score"),
            "width_profile_mae": sil_metrics.get("width_profile_mae"),
            "chamfer_dist_pct": sil_metrics.get("chamfer_dist_pct"),
            "relief_contrast": sil_metrics.get("relief_contrast"),
            "mirrored_x": bool(sil_metrics.get("mirrored_x", False)),
            "cliff_area_pct": float(qa.get("cliff_area_pct", 0.0)),
            "surface_clean": bool(qa.get("surface_clean", True)),
            "composite_interior_score": (
                interior_metrics.get("composite_interior_score") if interior_metrics else None
            ),
        }
        (rdir / "metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result

    def compose_blind_ab(
        self,
        tag: str,
        cand_a_id: str,
        cand_a_metrics: Dict[str, Any],
        cand_b_id: str,
        cand_b_metrics: Dict[str, Any],
        seed: int = 42,
        include_diff: bool = True,
        concept_override: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Compose an un-anchored, header-stripped blind shuffled A/B comparison sheet."""
        return self.compose_blind_tournament(
            tag=tag,
            candidates_map={cand_a_id: cand_a_metrics, cand_b_id: cand_b_metrics},
            seed=seed,
            include_diff=include_diff,
            concept_override=concept_override,
        )

    def compose_blind_tournament(
        self,
        tag: str,
        candidates_map: Dict[str, Dict[str, Any]],
        seed: int = 42,
        include_diff: bool = False,
        concept_override: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Compose an un-anchored multi-option (2-3 way) blind shuffled tournament sheet."""
        suffix = "blind_ab.jpg" if len(candidates_map) == 2 else "blind_tournament.jpg"
        sheet_p = self.blind_dir / f"{tag}_{suffix}"
        key_p = self.blind_dir / f"{tag}_blind_key.json"
        concept_ref = Path(concept_override) if concept_override else self.concept_img

        packed: Dict[str, Dict[str, Optional[Path]]] = {}
        panel_desc: Optional[str] = None
        strip_px = 0
        has_diff = False
        for cid, m in candidates_map.items():
            raw_img = m.get("audit_sheet") or m.get("ortho_clay")
            if not raw_img:
                raise ValueError(f"Candidate {cid!r} has neither 'audit_sheet' nor 'ortho_clay' render path")
            audit_p = Path(raw_img)
            diff_p = Path(m["diff_sil"]) if (include_diff and m.get("diff_sil")) else None
            if diff_p is not None and diff_p.is_file():
                has_diff = True
            else:
                diff_p = None
            if not panel_desc and m.get("panel_description"):
                panel_desc = str(m["panel_description"])
            if m.get("strip_header_px") is not None:
                strip_px = int(m["strip_header_px"])
            packed[cid] = {"audit_img": audit_p, "diff_img": diff_p}

        key = compose_blind_tournament_sheet(
            candidates=packed,
            target_concept_img=concept_ref,
            out_path=sheet_p,
            seed=seed,
            key_out_path=key_p,
            strip_header_px=strip_px,
            panel_caption=panel_desc,
        )
        prompt = build_blind_judge_prompt(
            sheet_path=sheet_p,
            num_options=len(packed),
            prop_class=self.domain,
            panel_description=panel_desc,
            has_diff_overlay=has_diff,
        )
        return {
            "sheet_path": str(sheet_p),
            "key_path": str(key_p),
            "key": key,
            "prompt": prompt,
        }

    def record_baseline(
        self,
        round_id: str,
        metrics: Dict[str, Any],
        technique: str,
        hypothesis: str = "Initial AutoLab baseline build from 2D concept",
        judge_score: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Register the initial baseline round as starting champion and append to ledger."""
        self.set_champion(round_id, Path(metrics["stl"]), metrics)
        comp = _compact_metrics(metrics)
        return self.ledger.append(
            {
                "asset_id": self.asset_id,
                "prop_class": self.domain,
                "iteration": round_id,
                "round_id": round_id,
                "hypothesis": hypothesis,
                "technique_tag": technique,
                "decision": "BASE",
                "reason": "BASELINE_ESTABLISHED",
                "metrics_before": comp,
                "metrics_after": comp,
                "blind_score_before": judge_score,
                "blind_score_after": judge_score,
                "bottleneck_stage": metrics.get("bottleneck", {}).get("stage"),
                "watertight": bool(metrics.get("qa", {}).get("is_closed_manifold")),
                "surface_clean": bool(metrics.get("qa", {}).get("surface_clean", True)),
                "cliff_area_pct": metrics.get("qa", {}).get("cliff_area_pct"),
                "dfam_pass": bool(metrics.get("dfam", {}).get("qa_pass")),
            }
        )

    def record_duel_decision(
        self,
        round_id: str,
        challenger_metrics: Dict[str, Any],
        champion_metrics: Dict[str, Any],
        blind_key: Dict[str, Any],
        flash_verdict: Dict[str, Any],
        pro_verdict: Optional[Dict[str, Any]],
        hypothesis: str,
        technique: str,
        challenger_id: Optional[str] = None,
        champion_id: Optional[str] = None,
        extra_candidates_metrics: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Execute fail-closed Keep-or-Revert gating, promote champion ONLY on `KEEP`,
        and append full metrics + blind verdicts to `experiment_ledger.jsonl` in canonical
        `meta_grader.py` schema.
        """
        ch_id = challenger_id or round_id
        cp_id = champion_id or champion_metrics.get("round_id", "champion")

        all_metrics_raw: Dict[str, Dict[str, Any]] = {cp_id: champion_metrics, ch_id: challenger_metrics}
        if extra_candidates_metrics:
            all_metrics_raw.update(extra_candidates_metrics)

        m_before = _compact_metrics(champion_metrics)
        m_after = _compact_metrics(challenger_metrics)
        metrics_by_id = {cid: _compact_metrics(m) for cid, m in all_metrics_raw.items()}
        qa_by_id = {cid: _round_qa_gate(m) for cid, m in all_metrics_raw.items()}

        if pro_verdict is not None:
            gate = decide_dual_tier(
                flash_json=flash_verdict,
                pro_json=pro_verdict,
                ab_key=blind_key,
                metrics_by_id=metrics_by_id,
                qa_by_id=qa_by_id,
                champion_id=cp_id,
            )
            scores_map = (
                gate.get("combined_scores_by_id")
                or (gate.get("pro_verdict") or {}).get("scores_by_id")
                or (gate.get("flash_verdict") or {}).get("scores_by_id")
                or {}
            )
        else:
            gate = unshuffle_and_decide(
                judge_json=flash_verdict,
                ab_key=blind_key,
                metrics_by_id=metrics_by_id,
                qa_by_id=qa_by_id,
                champion_id=cp_id,
            )
            scores_map = gate.get("scores_by_id") or {}

        winner_id = gate.get("new_champion") or ch_id
        winner_metrics = all_metrics_raw.get(winner_id, challenger_metrics)
        score_before = scores_map.get(cp_id)
        score_after = scores_map.get(winner_id if gate["decision"] == "KEEP" else ch_id)

        if gate["decision"] == "KEEP" and winner_id in all_metrics_raw:
            self.set_champion(winner_id, Path(winner_metrics["stl"]), winner_metrics)

        entry = self.ledger.append(
            {
                "asset_id": self.asset_id,
                "prop_class": self.domain,
                "iteration": round_id,
                "round_id": round_id,
                "hypothesis": hypothesis,
                "technique_tag": technique,
                "decision": gate["decision"],
                "reason": gate["reason"],
                "metrics_before": m_before,
                "metrics_after": _compact_metrics(winner_metrics) if gate["decision"] == "KEEP" else m_after,
                "blind_score_before": score_before,
                "blind_score_after": score_after,
                "bottleneck_stage": challenger_metrics.get("bottleneck", {}).get("stage"),
                "watertight": bool(challenger_metrics.get("qa", {}).get("is_closed_manifold")),
                "surface_clean": bool(challenger_metrics.get("qa", {}).get("surface_clean", True)),
                "cliff_area_pct": challenger_metrics.get("qa", {}).get("cliff_area_pct"),
                "dfam_pass": bool(challenger_metrics.get("dfam", {}).get("qa_pass")),
                "gate": gate,
            }
        )
        return {"gate": gate, "ledger_entry": entry}

    def compose_evolution(self, stages: List[Dict[str, Any]], out_path: Optional[Path] = None) -> Path:
        out = Path(out_path) if out_path else (self.root / f"{self.asset_id}_Evolution.jpg")
        return compose_evolution_strip(
            self.concept_img,
            stages=stages,
            out_path=out,
            title=f"AUTOLAB EVOLUTION — {self.asset_id}",
        )

    def grade(self, out_png: Optional[Path] = None) -> Dict[str, Any]:
        report = grade_process(self.ledger.path)
        if out_png is not None:
            render_process_scorecard_image(report, Path(out_png))
            report["scorecard_img"] = str(out_png)
        return report

    def evaluate_round_ferrari(
        self,
        round_id: str,
        stl_path: Path,
        *,
        bed_stl_path: Optional[Path] = None,
        ferrari_cfg: Optional[Any] = None,
        ferrari_target: Optional[Any] = None,
        skip_base_cv: bool = False,
        **evaluate_round_kwargs: Any,
    ) -> Dict[str, Any]:
        """Opt-in Wave-1 CAD Ferrari domain + Bambu slicer-in-the-loop round evaluator."""
        from cosplaydad.labs.autolab.ferrari_bridge import evaluate_round_ferrari as _eval_ferrari

        return _eval_ferrari(
            self,
            round_id,
            stl_path,
            bed_stl_path=bed_stl_path,
            ferrari_cfg=ferrari_cfg,
            ferrari_target=ferrari_target,
            skip_base_cv=skip_base_cv,
            **evaluate_round_kwargs,
        )

    def build_and_verify_kit(
        self,
        stl_path: Optional[Path] = None,
        out_dir: Optional[Path] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Compile & verify dual-printer (P2S + A1 Mini) `.3mf` print kits for a round or champion STL."""
        from cosplaydad.labs.autolab.ferrari_bridge import build_and_verify_kit as _build_kit

        champ = self.get_champion() if stl_path is None else None
        src = Path(stl_path) if stl_path is not None else Path((champ or {})["champion_stl"])
        return _build_kit(
            src,
            Path(out_dir) if out_dir is not None else (self.root / "04_Print_Kits"),
            name=self.asset_id,
            domain=self.domain,
            **kwargs,
        )

    def evaluate_round_3axis(
        self,
        round_id: str,
        stl_path: Path,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Opt-in Stage-2 True 3-Axis Orthographic CV Diff round evaluator."""
        from cosplaydad.labs.autolab.autolab_v10_autopilot import AutoLabV10Mixin

        return AutoLabV10Mixin.evaluate_round_3axis(self, round_id, stl_path, **kwargs)

    def run_v10_autopilot(
        self,
        stl_path: Optional[Path] = None,
        out_dir: Optional[Path] = None,
        **kwargs: Any,
    ) -> Any:
        """Opt-in Stage-2 AutoLab V10 Unified Concept-to-Kit Autopilot."""
        from cosplaydad.labs.autolab.autolab_v10_autopilot import AutoLabV10Mixin

        return AutoLabV10Mixin.run_v10_autopilot(self, stl_path=stl_path, out_dir=out_dir, **kwargs)


__all__ = ["AutoLabSession"]
