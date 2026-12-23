"""
Unbiased Blind Shuffled A/B & Multi-Branch Tournament Harness (`judge.py`)
==========================================================================
Eliminates score inflation, round-number anchoring, and leading-prompt bias:
  - Randomly shuffles (Previous Champion, New Candidate[, Branch B]) into unlabeled
    `OPTION A`, `OPTION B`[, `OPTION C`] slots using a logged seed saved ONLY in the
    hidden ground-truth key.
  - Displays the Target Concept + Red/Blue Error Maps side-by-side so the judge sees
    exact spatial fidelity WITHOUT knowing which CAD build is older or newer.
  - Enforces a strict Keep-or-Revert gate when unshuffling the judge's blind vote.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

from cosplaydad.cad.sheets import (
    fit_tile as _fit_tile,
    load_font as _load_font,
    strip_header_bar as _strip_header_bar,
)


def _crop_diff_overlay_only(diff_img: Image.Image) -> Image.Image:
    """Extract only the Red/Blue error map (left panel) without header metrics so blind judge stays un-anchored!"""
    w, h = diff_img.size
    # In vision_diff._render_diff_diagnostic_image, left overlay is x=[0..540], y=[54..774]
    overlay_w = min(540, int(w * 0.60))
    return diff_img.crop((0, 54, overlay_w, max(60, h - 46)))


def compose_blind_tournament_sheet(
    candidates: Dict[str, Dict[str, Any]],
    target_concept_img: Path,
    out_path: Path,
    flip_concept_v: bool = False,
    seed: Optional[int] = None,
    key_out_path: Optional[Path] = None,
    strip_header_px: int = 0,
    panel_caption: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Create a 100% blind, randomly shuffled comparison sheet for 2 or 3 candidates:
      - `candidates`: mapping `internal_id -> {"audit_img": Path, "diff_img": Optional[Path]}`
      - Strips ALL version numbers, round tags, and CV metric numbers from the image!
      - Optional `strip_header_px` crops off top title bars from input audit sheets automatically.
      - Dynamically omits the right Diff column when no candidate provides a `diff_img`.
    Returns the hidden ground-truth mapping `{"A": internal_id, "B": ..., "seed": ...}`.
    """
    rng = random.Random(seed)
    ids = list(candidates.keys())
    if not (2 <= len(ids) <= 3):
        raise ValueError(f"Blind tournament expects 2 or 3 candidates, got {len(ids)}")
    shuffled = list(ids)
    rng.shuffle(shuffled)
    letters = ["A", "B", "C"][: len(shuffled)]
    mapping = {ltr: cid for ltr, cid in zip(letters, shuffled)}

    has_any_diff = any(
        bool(spec.get("diff_img")) and Path(spec["diff_img"]).is_file()
        for spec in candidates.values()
    )

    # Geometry of clean high-res sheet (adapt width cleanly when diff column is absent!)
    row_h = 440
    audit_w = 960 if has_any_diff else 1240
    diff_w = 320 if has_any_diff else 0
    concept_w = 420
    hdr_h = 46
    pad = 12

    total_w = concept_w + pad + audit_w + (pad + diff_w if has_any_diff else 0) + pad * 2
    total_h = hdr_h + len(letters) * (row_h + pad) + pad
    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    draw = ImageDraw.Draw(sheet)

    f_hdr = _load_font(20)
    f_lbl = _load_font(18)
    f_sm = _load_font(13)

    draw.text(
        (16, 12),
        f"BLIND UNLABELED COMPARISON — WHICH OPTION BEST MATCHES TARGET CONCEPT? ({' vs '.join(letters)})",
        fill=(246, 222, 150),
        font=f_hdr,
    )

    # Target Concept Reference Column (left, spanning full height)
    c_im = Image.open(target_concept_img).convert("RGB")
    if flip_concept_v:
        c_im = c_im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    c_box_h = total_h - hdr_h - pad * 2 - 34
    c_tile = _fit_tile(c_im, concept_w - 12, c_box_h, bg=(18, 21, 28))
    draw.rectangle([pad, hdr_h, pad + concept_w, total_h - pad], outline=(218, 178, 92), width=2)
    draw.text((pad + 12, hdr_h + 8), "TARGET CONCEPT REFERENCE", fill=(246, 222, 150), font=f_lbl)
    sheet.paste(c_tile, (pad + 6, hdr_h + 34))

    default_caption = (
        "Studio Multi-View & Honest Matte Clay Audit"
        + ("          |          Mass Diff (Grn=Match, Red=Miss, Blu=Excess, Yel=Filled Void)" if has_any_diff else "")
    )
    cap_txt = panel_caption if panel_caption is not None else default_caption

    # Candidate Rows (OPTION A, B[, C])
    for idx, ltr in enumerate(letters):
        cid = mapping[ltr]
        spec = candidates[cid]
        ry = hdr_h + idx * (row_h + pad)
        rx = pad + concept_w + pad

        draw.rectangle([rx, ry, total_w - pad, ry + row_h], fill=(17, 21, 29), outline=(72, 84, 106), width=2)
        badge_col = (80, 185, 255) if ltr == "A" else ((255, 165, 80) if ltr == "B" else (185, 125, 255))
        draw.rectangle([rx, ry, rx + 145, ry + 32], fill=badge_col)
        draw.text((rx + 18, ry + 6), f"OPTION {ltr}", fill=(12, 15, 21), font=f_lbl)
        draw.text((rx + 160, ry + 9), cap_txt, fill=(178, 192, 214), font=f_sm)

        a_im = _strip_header_bar(spec["audit_img"], strip_px=strip_header_px)
        a_tile = _fit_tile(a_im, audit_w - 8, row_h - 40, bg=(16, 19, 25))
        sheet.paste(a_tile, (rx + 4, ry + 36))

        if has_any_diff and spec.get("diff_img") and Path(spec["diff_img"]).is_file():
            d_raw = Image.open(spec["diff_img"]).convert("RGB")
            d_crop = _crop_diff_overlay_only(d_raw)
            d_tile = _fit_tile(d_crop, diff_w - 8, row_h - 40, bg=(14, 17, 23))
            sheet.paste(d_tile, (rx + audit_w + pad, ry + 36))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)

    key = {
        "sheet_path": str(out_path),
        "seed": seed,
        "options": mapping,
        "reverse": {v: k for k, v in mapping.items()},
        "has_diff_overlay": has_any_diff,
    }
    if key_out_path is not None:
        kp = Path(key_out_path)
        kp.parent.mkdir(parents=True, exist_ok=True)
        kp.write_text(json.dumps(key, indent=2), encoding="utf-8")
    return key


def compose_blind_ab_sheet(
    prev_audit_img: Path,
    curr_audit_img: Path,
    target_concept_img: Path,
    out_path: Path,
    prev_diff_img: Optional[Path] = None,
    curr_diff_img: Optional[Path] = None,
    flip_concept_v: bool = False,
    seed: Optional[int] = None,
    key_out_path: Optional[Path] = None,
    strip_header_px: int = 0,
    panel_caption: Optional[str] = None,
) -> Dict[str, Any]:
    """Convenience 2-way blind shuffled A/B sheet comparing `prev` vs `curr` against `target`."""
    return compose_blind_tournament_sheet(
        candidates={
            "prev": {"audit_img": prev_audit_img, "diff_img": prev_diff_img},
            "curr": {"audit_img": curr_audit_img, "diff_img": curr_diff_img},
        },
        target_concept_img=target_concept_img,
        out_path=out_path,
        flip_concept_v=flip_concept_v,
        seed=seed,
        key_out_path=key_out_path,
        strip_header_px=strip_header_px,
        panel_caption=panel_caption,
    )


def build_blind_judge_prompt(
    sheet_path: Path,
    num_options: int = 2,
    prop_class: str = "cosplay prop",
    panel_description: Optional[str] = None,
    has_diff_overlay: bool = True,
) -> str:
    """
    Strictly un-anchored, zero-bias judge prompt.
    Never reveals round number, prior scores, or what code changed!
    """
    opts = ["A", "B"] if num_options == 2 else ["A", "B", "C"]
    opt_str = " vs ".join(f"OPTION {o}" for o in opts)
    score_schema = ", ".join(f'"{o}": 0.0' for o in opts)
    pdesc = panel_description or "multi-view studio renders including Honest Matte Clay"
    diff_clause = (
        " plus a Red/Blue/Yellow Mass Diff Overlay "
        "(Green=match, Red=missing concept mass, Blue=excess CAD mass, Yellow=concept void wrongly left solid)"
        if has_diff_overlay
        else ""
    )
    return (
        f"You are an UNBIASED, BRUTALLY HONEST Weta Workshop / Collector-Prop Blind Visual Judge.\n"
        f"Inspect ONLY this single image:\n`{sheet_path}`\n\n"
        f"On the LEFT is the TARGET CONCEPT REFERENCE ({prop_class}).\n"
        f"On the RIGHT are {num_options} unlabeled 3D CAD candidates ({opt_str}). Each row shows "
        f"{pdesc}{diff_clause}.\n\n"
        f"CRITICAL RULES:\n"
        f"- You do NOT know which option is older or newer. Judge PURELY by visual fidelity to the Target Concept, "
        f"3D sculptural crispness in the Honest Matte Clay view, negative-space accuracy, and collector-prop beauty.\n"
        f"- Use this FIXED absolute 0–10 anchor scale:\n"
        f"    3.0–4.9 = blocky primitive CAD stick, poor silhouette match\n"
        f"    5.0–6.4 = recognizable toy prop, big proportion/silhouette or negative-space gaps vs target\n"
        f"    6.5–7.7 = solid cosplay prop, decent silhouette, still missing signature sculptural architecture or crisp relief\n"
        f"    7.8–8.7 = genuinely impressive collector-prop metalwork closely capturing the Target Concept\n"
        f"    8.8–9.6 = museum/Weta masterpiece nearly indistinguishable from the Target Concept in 3D\n"
        f"- Be ruthless. If neither option truly matches the Target Concept silhouette, score both low!\n\n"
        f"Return STRICT JSON ONLY (no markdown prose outside the JSON block):\n"
        f"{{\n"
        f'  "winner": "{" | ".join(opts)} | TIE",\n'
        f'  "margin": "DECISIVE | SLIGHT | NONE",\n'
        f'  "scores": {{{score_schema}}},\n'
        f'  "why_winner_won": "1–2 concrete visual sentences comparing {opt_str}",\n'
        f'  "winner_bottleneck_stage": 1 | 2 | 3 | 4,\n'
        f'  "bottleneck_label": "1_SILHOUETTE_PROPORTIONS | 2_ARCHITECTURE_VOIDS | 3_RELIEF_DEPTH | 4_MICRO_POLISH",\n'
        f'  "top_3_defects_of_winner_vs_target": [\n'
        f'    "Defect 1 (exact geometric gap vs Target Concept)",\n'
        f'    "Defect 2",\n'
        f'    "Defect 3"\n'
        f"  ]\n"
        f"}}\n"
    )


def _normalize_blind_winner(raw_winner: Any, opt_map: Dict[str, str]) -> Tuple[str, str]:
    """
    Parse and validate a blind judge winner strictly against `opt_map`.
    Accepts exact option letters (`"A"`, `"B"`, `"C"`), `"OPTION A"` / `"Option B"`,
    or `"TIE"`. Any missing, empty, or unknown value returns `("INVALID", "INVALID")`
    so malformed judge output ALWAYS fails closed (`REVERT`).
    """
    if not isinstance(raw_winner, str):
        return "INVALID", "INVALID"
    tok = raw_winner.strip().upper()
    if not tok:
        return "INVALID", "INVALID"
    if tok == "TIE":
        return "TIE", "TIE"
    if tok in opt_map:
        return tok, opt_map[tok]
    if tok.startswith("OPTION"):
        rest = tok[len("OPTION") :].lstrip(" :#-").strip()
        if rest in opt_map:
            return rest, opt_map[rest]
    return tok, "INVALID"


def unshuffle_and_decide(
    judge_json: Dict[str, Any],
    ab_key: Dict[str, Any],
    metrics_by_id: Dict[str, Dict[str, Any]],
    qa_by_id: Dict[str, Dict[str, Any]],
    champion_id: str = "prev",
) -> Dict[str, Any]:
    """
    Unshuffle blind `A/B[/C]` verdict back to real candidate IDs and enforce the
    HARD FAIL-CLOSED KEEP-OR-REVERT GATE.
    """
    opt_map: Dict[str, str] = {str(k).strip().upper(): v for k, v in ab_key["options"].items()}
    jj: Dict[str, Any] = judge_json if isinstance(judge_json, dict) else {}
    raw_winner_orig = jj.get("winner")
    winner_letter, winner_id = _normalize_blind_winner(raw_winner_orig, opt_map)
    margin = str(jj.get("margin", "NONE") or "NONE").strip().upper()
    raw_scores = jj.get("scores", {})

    norm_scores: Dict[str, Any] = {}
    if isinstance(raw_scores, dict):
        for k, v in raw_scores.items():
            ks = str(k).strip().upper()
            if ks.startswith("OPTION"):
                ks = ks[len("OPTION") :].lstrip(" :#-").strip()
            norm_scores[ks] = v

    scores_by_id: Dict[str, float] = {}
    for ltr, cid in opt_map.items():
        try:
            scores_by_id[cid] = round(float(norm_scores.get(ltr, 0.0)), 2)
        except Exception:
            scores_by_id[cid] = 0.0

    # Enforce fail-closed watertight QA gate on all challengers (missing QA entry => FAIL!)
    challengers = [cid for cid in opt_map.values() if cid != champion_id]
    valid_challengers = [cid for cid in challengers if bool(qa_by_id.get(cid, {}).get("qa_pass", False))]

    decision = "REVERT"
    new_champion = champion_id
    reason = ""

    if winner_id == "INVALID":
        decision = "REVERT"
        new_champion = champion_id
        reason = f"Malformed/missing blind judge winner {raw_winner_orig!r} (fail-closed) — REVERTED"
    elif winner_id in valid_challengers:
        decision = "KEEP"
        new_champion = winner_id
        reason = f"Blind {margin} WIN by `{winner_id}` ({scores_by_id.get(winner_id)} vs champ {scores_by_id.get(champion_id)})"
    elif winner_id == "TIE":
        # On explicit blind TIE, keep challenger ONLY if objective Silhouette IoU jumped >= +1.5%
        # OR Interior CV jumped >= +2.0 without regressing Silhouette IoU > 0.5%
        champ_m = metrics_by_id.get(champion_id, {})
        champ_iou = float(champ_m.get("silhouette_iou", 0.0))
        champ_int = champ_m.get("composite_interior_score")
        best_c = None
        best_gain = -999.0
        best_reason = ""
        for cid in valid_challengers:
            cm = metrics_by_id.get(cid, {})
            iou_gain = float(cm.get("silhouette_iou", 0.0)) - champ_iou
            int_val = cm.get("composite_interior_score")
            int_gain = (float(int_val) - float(champ_int)) if (int_val is not None and champ_int is not None) else 0.0
            if iou_gain >= 1.5 and iou_gain > best_gain:
                best_gain = iou_gain
                best_c = cid
                best_reason = f"Blind TIE broken by objective Silhouette IoU +{iou_gain:.2f}% (`{cid}`)"
            elif int_gain >= 2.0 and iou_gain >= -0.5 and int_gain > best_gain:
                best_gain = int_gain
                best_c = cid
                best_reason = (
                    f"Blind TIE broken by objective Interior CV +{int_gain:.2f} "
                    f"(Sil-IoU {iou_gain:+.2f}%, `{cid}`)"
                )
        if best_c is not None:
            decision = "KEEP"
            new_champion = best_c
            reason = best_reason
        else:
            decision = "REVERT"
            new_champion = champion_id
            reason = "Blind TIE with insufficient objective CV gain (< +1.5% Sil-IoU / < +2.0 Interior CV) — REVERTED"
    else:
        if winner_id in challengers and winner_id not in valid_challengers:
            missing_qa = winner_id not in qa_by_id
            tag = "MISSING" if missing_qa else "FAILED"
            reason = f"`{winner_id}` won visually but {tag} watertight QA (fail-closed) — REVERTED"
        else:
            reason = (
                f"Champion `{champion_id}` held blind {margin} ({scores_by_id.get(champion_id)} vs "
                f"{ {c: scores_by_id.get(c) for c in challengers} }) — REVERTED"
            )

    try:
        bottleneck_stage = int(jj.get("winner_bottleneck_stage", 1))
    except Exception:
        bottleneck_stage = 1

    return {
        "blind_winner_letter": winner_letter,
        "blind_winner_id": winner_id,
        "margin": margin,
        "scores_by_id": scores_by_id,
        "decision": decision,
        "new_champion": new_champion,
        "reason": reason,
        "bottleneck_stage": bottleneck_stage,
        "bottleneck_label": str(jj.get("bottleneck_label", "") or ""),
        "why_winner_won": str(jj.get("why_winner_won", "") or ""),
        "top_3_defects": list(
            jj.get("top_3_defects_vs_target")
            or jj.get("top_3_defects_of_winner_vs_target")
            or []
        ),
    }


def decide_dual_tier(
    flash_json: Dict[str, Any],
    pro_json: Dict[str, Any],
    ab_key: Dict[str, Any],
    metrics_by_id: Dict[str, Dict[str, Any]],
    qa_by_id: Dict[str, Dict[str, Any]],
    champion_id: str = "prev",
    allow_pro_decisive_override: bool = True,
) -> Dict[str, Any]:
    """
    Dual-Tier Blind Consensus Gate (`Flash` + `Senior Pro`) enforcing fail-closed QA & parsing:
      - Either judge returns malformed/missing winner -> `REVERT` (`INVALID_JUDGE_REVERT`)
      - Unanimous visual KEEP for the same valid challenger -> `KEEP` (`UNANIMOUS_KEEP`)
      - Dual explicit visual TIE broken by objective CV -> `KEEP` (`DUAL_TIE_CV_KEEP`)
      - Senior Pro DECISIVE/CLEAR visual win + Flash TIE -> `KEEP` (`PRO_DECISIVE_OVER_FLASH_TIE`)
      - Senior Pro DECISIVE/CLEAR visual win + Flash split -> `KEEP` ONLY if
        `allow_pro_decisive_override=True` AND objective CV confirms (`sil_iou_delta >= +1.5%`
        or `interior_delta >= +2.5` with non-regressing silhouette); otherwise `REVERT` (`SPLIT_REVERT`).
      - Flash-only win (Senior Pro holds champion) -> `REVERT` (`SPLIT_REVERT`).
    """
    fv = unshuffle_and_decide(flash_json, ab_key, metrics_by_id, qa_by_id, champion_id=champion_id)
    pv = unshuffle_and_decide(pro_json, ab_key, metrics_by_id, qa_by_id, champion_id=champion_id)

    all_ids = list(ab_key["options"].values())
    combined_scores: Dict[str, float] = {}
    for cid in all_ids:
        fs = float(fv["scores_by_id"].get(cid, 0.0))
        ps = float(pv["scores_by_id"].get(cid, 0.0))
        # Weight Senior Pro slightly higher (0.60 Pro / 0.40 Flash)
        combined_scores[cid] = round(0.60 * ps + 0.40 * fs, 2)

    decision = "REVERT"
    new_champion = champion_id
    consensus = "UNANIMOUS_REVERT"
    reason = ""

    pro_decisive = pv["margin"] in ("DECISIVE", "CLEAR")
    flash_visual_win = fv["decision"] == "KEEP" and fv["blind_winner_id"] == fv["new_champion"]
    pro_visual_win = pv["decision"] == "KEEP" and pv["blind_winner_id"] == pv["new_champion"]

    if fv["blind_winner_id"] == "INVALID" or pv["blind_winner_id"] == "INVALID":
        decision = "REVERT"
        new_champion = champion_id
        consensus = "INVALID_JUDGE_REVERT"
        reason = f"Malformed/missing blind judge output (fail-closed) — Pro: {pv['reason']}; Flash: {fv['reason']}"
    elif flash_visual_win and pro_visual_win and fv["new_champion"] == pv["new_champion"]:
        decision = "KEEP"
        new_champion = pv["new_champion"]
        consensus = "UNANIMOUS_KEEP"
        reason = (
            f"Unanimous Dual-Tier KEEP for `{new_champion}` "
            f"(Pro {pv['scores_by_id'].get(new_champion)} / Flash {fv['scores_by_id'].get(new_champion)})"
        )
    elif fv["blind_winner_id"] == "TIE" and pv["blind_winner_id"] == "TIE" and fv["decision"] == "KEEP" and pv["decision"] == "KEEP" and fv["new_champion"] == pv["new_champion"]:
        decision = "KEEP"
        new_champion = pv["new_champion"]
        consensus = "DUAL_TIE_CV_KEEP"
        reason = (
            f"Dual-Tier visual TIE broken by objective CV for `{new_champion}` "
            f"(Pro {pv['scores_by_id'].get(new_champion)} / Flash {fv['scores_by_id'].get(new_champion)})"
        )
    elif pro_visual_win and pro_decisive and fv["blind_winner_id"] == "TIE":
        decision = "KEEP"
        new_champion = pv["new_champion"]
        consensus = "PRO_DECISIVE_OVER_FLASH_TIE"
        reason = (
            f"Senior Pro {pv['margin']} win for `{new_champion}` over Flash TIE "
            f"(Pro {pv['scores_by_id'].get(new_champion)} / Flash {fv['scores_by_id'].get(new_champion)})"
        )
    elif pro_visual_win and fv["blind_winner_id"] == "TIE" and fv["decision"] == "KEEP" and fv["new_champion"] == pv["new_champion"]:
        decision = "KEEP"
        new_champion = pv["new_champion"]
        consensus = "PRO_WIN_FLASH_TIE_CV_KEEP"
        reason = (
            f"Senior Pro win + Flash TIE confirmed by objective CV for `{new_champion}` "
            f"(Pro {pv['scores_by_id'].get(new_champion)} / Flash {fv['scores_by_id'].get(new_champion)})"
        )
    elif flash_visual_win and pv["blind_winner_id"] == "TIE" and pv["decision"] == "KEEP" and fv["new_champion"] == pv["new_champion"]:
        decision = "KEEP"
        new_champion = fv["new_champion"]
        consensus = "FLASH_WIN_PRO_TIE_CV_KEEP"
        reason = (
            f"Flash visual win + Senior Pro TIE confirmed by objective CV for `{new_champion}` "
            f"(Pro {pv['scores_by_id'].get(new_champion)} / Flash {fv['scores_by_id'].get(new_champion)})"
        )
    elif pro_visual_win:
        cid = pv["new_champion"]
        champ_m = metrics_by_id.get(champion_id, {})
        cand_m = metrics_by_id.get(cid, {})
        iou_delta = float(cand_m.get("silhouette_iou", 0.0)) - float(champ_m.get("silhouette_iou", 0.0))
        c_int = champ_m.get("composite_interior_score")
        n_int = cand_m.get("composite_interior_score")
        int_delta = (float(n_int) - float(c_int)) if (c_int is not None and n_int is not None) else 0.0
        cv_confirms = (iou_delta >= 1.5) or (int_delta >= 2.5 and iou_delta >= -0.5)
        if allow_pro_decisive_override and pro_decisive and cv_confirms:
            decision = "KEEP"
            new_champion = cid
            consensus = "PRO_DECISIVE_CV_CONFIRMED"
            reason = (
                f"Senior Pro {pv['margin']} win for `{cid}` confirmed by objective CV "
                f"(Sil-IoU {iou_delta:+.2f}%, Interior {int_delta:+.2f}) despite Flash split"
            )
        else:
            decision = "REVERT"
            new_champion = champion_id
            consensus = "SPLIT_REVERT"
            reason = (
                f"Dual-Tier SPLIT (Pro favored `{cid}`, Flash favored `{fv['blind_winner_id']}`) "
                f"without decisive Pro+CV confirmation — REVERTED"
            )
    elif fv["decision"] == "KEEP" or pv["decision"] == "KEEP":
        decision = "REVERT"
        new_champion = champion_id
        consensus = "SPLIT_REVERT"
        reason = (
            f"Dual-Tier SPLIT (Pro: {pv['reason']}; Flash: {fv['reason']}) — REVERTED"
        )
    else:
        decision = "REVERT"
        new_champion = champion_id
        consensus = "UNANIMOUS_REVERT"
        reason = f"Unanimous Dual-Tier REVERT (Pro: {pv['reason']}; Flash: {fv['reason']})"

    # Merge defects preferring Senior Pro first, then unique Flash items
    merged_defects: List[str] = []
    for d in list(pv["top_3_defects"]) + list(fv["top_3_defects"]):
        if d and d not in merged_defects:
            merged_defects.append(d)

    return {
        "decision": decision,
        "new_champion": new_champion,
        "consensus": consensus,
        "reason": reason,
        "combined_scores_by_id": combined_scores,
        "flash_verdict": fv,
        "pro_verdict": pv,
        "bottleneck_stage": pv["bottleneck_stage"],
        "bottleneck_label": pv["bottleneck_label"] or fv["bottleneck_label"],
        "top_3_defects": merged_defects[:5],
    }


def compose_evolution_strip(
    target_concept_img: Path,
    stages: Sequence[Dict[str, Any]],
    out_path: Path,
    title: str = "AUTOLAB EVOLUTION",
    flip_concept_v: bool = False,
) -> Path:
    """
    Build a high-impact horizontal evolution strip showing:
      [TARGET CONCEPT] | [Stage 1 .. Stage N with KEPT / REVERTED badges & Sil-IoU%] | [Final Red/Blue Diff]
    Each stage dict has: `label`, `hero_img`, `decision` ("BASE"|"KEEP"|"REVERT"), `sil_iou`, `blind_score`, optional `diff_img`.
    """
    tile_w, tile_h = 340, 460
    hdr_h = 52
    cap_h = 62
    pad = 10

    final_diff = None
    for st in reversed(stages):
        if st.get("decision") in ("KEEP", "BASE") and st.get("diff_img") and Path(st["diff_img"]).is_file():
            final_diff = Path(st["diff_img"])
            break

    n_cols = 1 + len(stages) + (1 if final_diff else 0)
    total_w = n_cols * tile_w + (n_cols + 1) * pad
    total_h = hdr_h + tile_h + cap_h + pad * 2
    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    draw = ImageDraw.Draw(sheet)

    f_hdr = _load_font(22)
    f_lbl = _load_font(16)
    f_sm = _load_font(13)
    draw.text((16, 13), title, fill=(246, 222, 150), font=f_hdr)

    # Col 0: Target Concept
    c_im = Image.open(target_concept_img).convert("RGB")
    if flip_concept_v:
        c_im = c_im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    x = pad
    y = hdr_h
    sheet.paste(_fit_tile(c_im, tile_w, tile_h, bg=(18, 21, 28)), (x, y))
    draw.rectangle([x, y, x + tile_w, y + tile_h + cap_h], outline=(224, 182, 92), width=3)
    draw.text((x + 12, y + tile_h + 10), "TARGET CONCEPT", fill=(246, 222, 150), font=f_lbl)
    draw.text((x + 12, y + tile_h + 34), "Ground-Truth Visual Goal", fill=(165, 178, 198), font=f_sm)

    # Cols 1..N: Iterations
    for idx, st in enumerate(stages):
        x = pad + (idx + 1) * (tile_w + pad)
        dec = str(st.get("decision", "KEEP")).upper()
        border_col = (56, 210, 120) if dec == "KEEP" else ((235, 68, 68) if dec == "REVERT" else (110, 165, 240))
        img_ref = st.get("hero_img") or st.get("audit_img") or st.get("img")
        im = Image.open(img_ref).convert("RGB")
        sheet.paste(_fit_tile(im, tile_w, tile_h, bg=(18, 21, 28)), (x, y))
        draw.rectangle([x, y, x + tile_w, y + tile_h + cap_h], outline=border_col, width=3)

        # Corner decision pill
        pill_txt = "KEPT" if dec == "KEEP" else ("REVERTED" if dec == "REVERT" else "START")
        draw.rectangle([x + tile_w - 104, y + 6, x + tile_w - 6, y + 32], fill=border_col)
        draw.text((x + tile_w - 94, y + 11), pill_txt, fill=(10, 12, 18), font=f_sm)

        draw.text((x + 10, y + tile_h + 8), str(st.get("label", "")), fill=(235, 242, 252), font=f_lbl)
        sil_v = st.get("sil_iou") if st.get("sil_iou") is not None else st.get("iou")
        bs_v = st.get("blind_score") if st.get("blind_score") is not None else st.get("score")
        iou_s = f"IoU {float(sil_v):.1f}%" if sil_v is not None else ""
        bs_s = f"Blind {float(bs_v):.1f}/10" if bs_v is not None else ""
        tech_s = str(st.get("note", ""))[:36]
        draw.text((x + 10, y + tile_h + 30), f"{iou_s}  |  {bs_s}", fill=border_col, font=f_sm)
        if tech_s:
            draw.text((x + 10, y + tile_h + 46), tech_s, fill=(165, 178, 198), font=f_sm)

    # Last col: Final Red/Blue Error Map
    if final_diff is not None:
        x = pad + (len(stages) + 1) * (tile_w + pad)
        d_raw = Image.open(final_diff).convert("RGB")
        d_crop = _crop_diff_overlay_only(d_raw)
        sheet.paste(_fit_tile(d_crop, tile_w, tile_h, bg=(14, 17, 23)), (x, y))
        draw.rectangle([x, y, x + tile_w, y + tile_h + cap_h], outline=(90, 195, 255), width=3)
        draw.text((x + 10, y + tile_h + 10), "FINAL MASS DIFF MAP", fill=(115, 210, 255), font=f_lbl)
        draw.text((x + 10, y + tile_h + 34), "Grn=Match Red=Miss Blu=Excs", fill=(165, 178, 198), font=f_sm)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path


def compose_showdown_board(
    rows: Sequence[Dict[str, Any]],
    out_path: Path,
    title: str = "OLD LAB R07 vs AUTOLAB FINAL — BLIND HEAD-TO-HEAD SHOWDOWN",
    old_label: str = "OLD LAB (R07)",
    new_label: str = "AUTOLAB FINAL",
) -> Path:
    """
    Side-by-side proof board for Kevin:
      [TARGET CONCEPT] | [OLD + Diff] | [NEW + Diff] | [BLIND VERDICT]
    """
    tile_w, tile_h = 330, 440
    hdr_h = 56
    cap_h = 54
    pad = 12
    # 5 columns: Target | Old Hero | Old Diff | New Hero | New Diff
    total_w = 5 * tile_w + 6 * pad
    row_tot_h = tile_h + cap_h + 36
    total_h = hdr_h + len(rows) * (row_tot_h + pad) + pad

    sheet = Image.new("RGB", (total_w, total_h), (12, 15, 21))
    draw = ImageDraw.Draw(sheet)
    f_hdr = _load_font(22)
    f_lbl = _load_font(16)
    f_sm = _load_font(13)

    draw.text((16, 15), title, fill=(246, 222, 150), font=f_hdr)

    for ridx, row in enumerate(rows):
        ry = hdr_h + ridx * (row_tot_h + pad)
        draw.rectangle([pad, ry, total_w - pad, ry + row_tot_h], fill=(17, 21, 29), outline=(65, 76, 98), width=2)
        draw.text((pad + 12, ry + 8), row["row_title"], fill=(245, 224, 158), font=f_lbl)

        cols = [
            ("TARGET CONCEPT", row["concept_img"], row.get("flip_v", False), (224, 182, 92), False, row.get("target_note", "")),
            (row.get("old_label", old_label), row["old_hero"], False, (220, 120, 95), False, row.get("old_stats", "")),
            (f"{row.get('old_label', old_label).split()[0]} DIFF", row["old_diff"], False, (220, 120, 95), True, "Grn=Match | Red=Miss | Blu=Excs"),
            (row.get("new_label", new_label), row["new_hero"], False, (60, 218, 125), False, row.get("new_stats", "")),
            (f"{row.get('new_label', new_label).split()[0]} DIFF", row["new_diff"], False, (60, 218, 125), True, row.get("verdict_note", "")),
        ]
        y_img = ry + 34
        for cidx, (clbl, img_p, fv, bcol, is_diff, csub) in enumerate(cols):
            cx = pad + cidx * (tile_w + pad)
            im = Image.open(img_p).convert("RGB")
            if fv:
                im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            if is_diff:
                im = _crop_diff_overlay_only(im)
            sheet.paste(_fit_tile(im, tile_w, tile_h, bg=(15, 18, 25)), (cx, y_img))
            draw.rectangle([cx, y_img, cx + tile_w, y_img + tile_h + cap_h], outline=bcol, width=2)
            draw.text((cx + 10, y_img + tile_h + 7), clbl, fill=bcol, font=f_lbl)
            draw.text((cx + 10, y_img + tile_h + 29), str(csub)[:44], fill=(208, 218, 232), font=f_sm)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path
