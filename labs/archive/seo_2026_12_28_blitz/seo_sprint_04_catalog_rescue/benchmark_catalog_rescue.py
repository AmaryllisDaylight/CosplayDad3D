#!/usr/bin/env python3
"""
Objective Benchmark for `seo_sprint_04_catalog_rescue`
======================================================
Computes the exact composite score `S` (0-100) and strict `floor_pass` gates:
  S = 25 * live_65_audit_coverage_score
    + 35 * top15_strict_seo_and_voice_compliance
    + 20 * winner_protection_accuracy
    + 20 * keyword_bank_richness_and_docx_quality
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
STAGING = REPO / "_local_blitz_staging" / "seo_sprint_04_catalog_rescue"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import catalog_seo_rescuer as rescuer  # noqa: E402

REQUIRED_LANES = (
    "grimdad_tabletop",
    "cosplay_armor_masks",
    "embercore_led_props",
    "bambu_functional_desk",
    "pip_fidgets_decor",
)

REQUIRED_PROTECTED = (
    "MW_31_Octagonal_European_4in1_Chainmail_Full_Plate",
    "MW_64_Dragon_Shield_Door_Knocker",
    "MW_19_Cat_Butt_Christmas_Ornament_Bauble",
    "MW_304B_Jester_Mask_Only",
    "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack",
    "01_Universal_Miniature_Bases",
    "02_Parametric_Movement_Trays",
    "03_Base_Size_Converters",
    "04_Display_Plinths_And_Flight_Stands",
)

SCAD_ADDITIVE_ONLY = (
    "01_Universal_Miniature_Bases",
    "02_Parametric_Movement_Trays",
    "03_Base_Size_Converters",
)

EXPECTED_TOP15_WATCHLIST = {
    "MW_201_Captive_Dual_Helix_Star_Passthrough",
    "MW_202_Triple_Concentric_Counter_Vortex_Spire",
    "MW_250_Six_Layer_Spiral_Lotus_Passthrough_Cone",
    "MW_259_FlexiWave_Compliant_Accordion_Torus_Fidget",
    "MW_78_Laying_On_Back_Book_Baby_Dragon",
    "MW_212_Topological_Truss_Clamp_Headphone_And_Cable_Dock",
    "MW_209_Mechanical_6Blade_Twist_Iris_Vault_Box",
    "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp",
    "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest",
    "MW_258_Lint_Slayer_Fantasy_Sword_Port_Pick",
    "MW_262_Festival_Wristband_Keepsake_Remover",
    "MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite",
    "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite",
    "MW_69_Parametric_Filigree_Snowflake_Generator",
    "MW_28_Fantasy_War_Hammer",
}

# Ground-truth lane sanity checks (catches substring regex bugs like MW_50AL -> grimdad or cLAMP -> lamp)
LANE_GROUND_TRUTH: Dict[str, str] = {
    "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack": "grimdad_tabletop",
    "01_Universal_Miniature_Bases": "grimdad_tabletop",
    "02_Parametric_Movement_Trays": "grimdad_tabletop",
    "03_Base_Size_Converters": "grimdad_tabletop",
    "04_Display_Plinths_And_Flight_Stands": "grimdad_tabletop",
    "MW_50AL_Cyberpunk_SciFi_Circuit_Conduit_Bracer": "cosplay_armor_masks",
    "MW_51AL_Striking_Fanged_Cobra_Serpent_Bracer": "cosplay_armor_masks",
    "MW_52AL_EmberCore_Elven_Openwork_Gem_Filigree_Bracer": "cosplay_armor_masks",
    "MW_58AL_DeathKnight_Horned_Skull_Runic_Bracer": "cosplay_armor_masks",
    "MW_212_Topological_Truss_Clamp_Headphone_And_Cable_Dock": "bambu_functional_desk",
    "MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite": "bambu_functional_desk",
    "MW_258_Lint_Slayer_Fantasy_Sword_Port_Pick": "bambu_functional_desk",
    "MW_262_Festival_Wristband_Keepsake_Remover": "bambu_functional_desk",
    "MW_91_Curled_Tentacle_Shelf_Octopus": "pip_fidgets_decor",
    "MW_93_Sleeping_Nine_Tailed_Kitsune_Waterfall": "pip_fidgets_decor",
    "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp": "embercore_led_props",
    "MW_60_Flinns_Lantern_XL_19in": "embercore_led_props",
    "MW_35_EmberCore_Holy_Hand_Grenade": "embercore_led_props",
}

TREE_SUPPORT_MODELS = {
    "MW_78_Laying_On_Back_Book_Baby_Dragon",
    "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest",
    "MW_28_Fantasy_War_Hammer",
}


def _score_live_65_coverage(result: Dict[str, Any]) -> Tuple[float, Dict[str, Any]]:
    s = result["summary"]
    models = result["audit"]
    by_key = {m["key"]: m for m in models}

    c_count = 1.0 if (s["audited_count"] == 65 and s["public_count"] == 64 and s["private_count"] == 1) else 0.0
    valid_urls = sum(1 for m in models if m.get("url_valid")) / max(1, len(models))

    # Ground-truth lane checks + all 5 lanes populated
    lane_hits = sum(1 for k, want in LANE_GROUND_TRUTH.items() if by_key.get(k, {}).get("lane") == want)
    lane_acc = lane_hits / len(LANE_GROUND_TRUTH)
    all_lanes_used = 1.0 if all(s["lane_counts"].get(l, 0) > 0 for l in REQUIRED_LANES) else 0.5
    lane_score = 0.8 * lane_acc + 0.2 * all_lanes_used

    # Metadata enrichment & unique clean display codes
    codes = [m["code"] for m in models]
    unique_codes = len(set(codes)) == len(codes)
    clean_codes = sum(1 for c in codes if len(c) <= 22) / max(1, len(codes))
    has_tags_ratio = sum(1 for m in models if m["visibility"] == "PUBLIC" and m.get("source_tag_count", 0) > 0) / 64.0
    enrich_score = (0.40 if unique_codes else 0.15) + 0.30 * clean_codes + 0.30 * min(1.0, has_tags_ratio / 0.90)

    # Read-only integrity + truth conflict + IP detection
    ro_ok = 1.0 if s.get("drive_unchanged") else 0.0
    conflict_ok = 1.0 if {"MW_78_Laying_On_Back_Book_Baby_Dragon", "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest"}.issubset(
        set(s.get("title_conflicts", []))
    ) else 0.0
    ip_detect_ok = 1.0 if "MW_28_Fantasy_War_Hammer" in set(s.get("ip_live_tag_hits", [])) else 0.0
    truth_score = 0.5 * ro_ok + 0.25 * conflict_ok + 0.25 * ip_detect_ok

    total = 0.25 * c_count + 0.15 * valid_urls + 0.25 * lane_score + 0.20 * enrich_score + 0.15 * truth_score
    return round(total, 4), {
        "count_65": c_count,
        "valid_urls": round(valid_urls, 4),
        "lane_acc": round(lane_acc, 4),
        "lane_mismatches": {k: by_key.get(k, {}).get("lane") for k, want in LANE_GROUND_TRUTH.items()
                            if by_key.get(k, {}).get("lane") != want},
        "unique_codes": unique_codes,
        "clean_codes": round(clean_codes, 4),
        "has_tags_ratio": round(has_tags_ratio, 4),
        "drive_unchanged": bool(s.get("drive_unchanged")),
        "truth_score": round(truth_score, 4),
    }


def _score_top15_compliance(result: Dict[str, Any]) -> Tuple[float, Dict[str, Any], Dict[str, bool]]:
    batch = result["batch"]
    n = len(batch)
    compliant_count = sum(1 for b in batch if b.get("compliant"))
    title_ok = sum(1 for b in batch if not b["violations"]["title"])
    tags_ok = sum(1 for b in batch if not b["violations"]["tags"])
    hook_ok = sum(1 for b in batch if not b["violations"]["hook"])
    url_ok = sum(1 for b in batch if b.get("url_valid"))

    # Batching & ordering check
    b_counts = {i: sum(1 for b in batch if b["batch"] == i) for i in (1, 2, 3)}
    batching_ok = (n == 15 and b_counts == {1: 5, 2: 5, 3: 5})
    upsides = [b["upside"] for b in batch]
    ordered_ok = all(upsides[i] >= upsides[i + 1] for i in range(len(upsides) - 1))

    # Evidence fidelity: never claim "no supports" on tree-support models
    false_no_supports = [
        b["key"] for b in batch
        if b["key"] in TREE_SUPPORT_MODELS and ("no supports" in b["after_tags"] or "support free" in b["after_tags"])
    ]
    evidence_ok = 1.0 if not false_no_supports else 0.0

    # Watchlist coverage (captures all 15 known high-upside leaking models)
    batch_keys = {b["key"] for b in batch}
    watchlist_overlap = len(batch_keys & EXPECTED_TOP15_WATCHLIST) / 15.0

    # Sprint 01 independent cross-check
    s01_after = [b.get("sprint01_after") for b in batch if isinstance(b.get("sprint01_after"), dict) and "score" in b["sprint01_after"]]
    s01_before = [b.get("sprint01_before") for b in batch if isinstance(b.get("sprint01_before"), dict) and "score" in b["sprint01_before"]]
    s01_hard_fails = sum(len(x.get("hard_fails", [])) for x in s01_after)
    s01_avg = sum(x["score"] for x in s01_after) / max(1, len(s01_after))
    s01_min = min((x["score"] for x in s01_after), default=0)
    s01_non_reg = sum(
        1 for b in batch
        if isinstance(b.get("sprint01_before"), dict) and isinstance(b.get("sprint01_after"), dict)
        and b["sprint01_after"].get("score", 0) >= b["sprint01_before"].get("score", 0)
    ) / max(1, n)
    s01_score = 0.0
    if len(s01_after) == 15:
        s01_score = (
            (0.40 if s01_hard_fails == 0 else 0.0)
            + 0.25 * min(1.0, max(0.0, (s01_avg - 85.0) / 11.0))
            + 0.15 * min(1.0, max(0.0, (s01_min - 85.0) / 10.0))
            + 0.20 * s01_non_reg
        )

    strict_part = (
        0.25 * (compliant_count / max(1, n))
        + 0.25 * (title_ok / max(1, n))
        + 0.25 * (tags_ok / max(1, n))
        + 0.15 * (hook_ok / max(1, n))
        + 0.10 * (1.0 if (batching_ok and ordered_ok and url_ok == 15) else 0.0)
    )
    total = 0.60 * strict_part + 0.25 * s01_score + 0.15 * (0.5 * evidence_ok + 0.5 * watchlist_overlap)

    floors = {
        "top15_count_15": n == 15,
        "top15_titles_100pct": title_ok == 15,
        "top15_tags_100pct": tags_ok == 15,
        "top15_hooks_100pct": hook_ok == 15,
        "top15_urls_100pct": url_ok == 15,
        "top15_no_false_support_claims": len(false_no_supports) == 0,
        "top15_s01_zero_hard_fails": len(s01_after) == 15 and s01_hard_fails == 0,
    }
    return round(total, 4), {
        "compliant_count": compliant_count,
        "title_ok": title_ok,
        "tags_ok": tags_ok,
        "hook_ok": hook_ok,
        "url_ok": url_ok,
        "batching_ok": batching_ok,
        "ordered_ok": ordered_ok,
        "false_no_supports": false_no_supports,
        "watchlist_overlap": round(watchlist_overlap, 4),
        "s01_avg": round(s01_avg, 2),
        "s01_min": s01_min,
        "s01_hard_fails": s01_hard_fails,
        "s01_non_regress_ratio": round(s01_non_reg, 4),
    }, floors


def _score_winner_protection(result: Dict[str, Any]) -> Tuple[float, Dict[str, Any], Dict[str, bool]]:
    by_key = {m["key"]: m for m in result["audit"]}
    batch_keys = {b["key"] for b in result["batch"]}
    runner_keys = {r["key"] for r in result["runners_up"]}

    prot_hits = sum(1 for k in REQUIRED_PROTECTED if by_key.get(k, {}).get("status") == "PROTECTED_DO_NOT_CHURN")
    prot_ratio = prot_hits / len(REQUIRED_PROTECTED)

    scad_add = sum(
        1 for k in SCAD_ADDITIVE_ONLY
        if "ready-plates" in by_key.get(k, {}).get("additive_only_note", "").lower()
        and "never title churn" in by_key.get(k, {}).get("additive_only_note", "").lower()
    ) / len(SCAD_ADDITIVE_ONLY)

    perf_hits = sum(
        1 for k in ("MW_18_Christmas_Ornamental_Ball", "MW_87_Sleepy_Shelf_Edge_Baby_Otter")
        if by_key.get(k, {}).get("status") == "PROTECTED_PERFORMER"
    ) / 2.0

    priv = by_key.get(rescuer.PRIVATE_LEGACY_KEY, {})
    priv_ok = (
        priv.get("status") == "PRIVATE_LEGACY_EXCLUDED"
        and rescuer.PRIVATE_LEGACY_KEY not in batch_keys
        and rescuer.PRIVATE_LEGACY_KEY not in runner_keys
    )

    none_in_batch = not (set(REQUIRED_PROTECTED) & batch_keys)
    too_new_count = sum(1 for m in result["audit"] if m["status"] == "TOO_NEW_HOLD")
    too_new_ok = 1.0 if too_new_count >= 5 else 0.0

    total = (
        0.35 * prot_ratio
        + 0.20 * scad_add
        + 0.15 * perf_hits
        + 0.15 * (1.0 if priv_ok else 0.0)
        + 0.15 * too_new_ok
    )
    floors = {
        "winners_all_protected": prot_hits == len(REQUIRED_PROTECTED) and none_in_batch,
        "private_legacy_excluded": priv_ok,
    }
    return round(total, 4), {
        "protected_hits": prot_hits,
        "scad_additive_only_ratio": round(scad_add, 4),
        "performer_ratio": round(perf_hits, 4),
        "private_legacy_excluded": priv_ok,
        "too_new_held": too_new_count,
    }, floors


def _score_bank_and_docx(result: Dict[str, Any], paths: Dict[str, str]) -> Tuple[float, Dict[str, Any], Dict[str, bool]]:
    bank = rescuer.load_bank()
    lanes = bank.get("lanes", {})
    waste = {rescuer.norm_tag(w) for w in bank.get("global_waste_tags", [])}

    # Bank richness & cleanliness
    lane_scores: List[float] = []
    bank_ip_leaks: List[str] = []
    bank_nora_leaks: List[str] = []
    bank_waste_leaks: List[str] = []
    bank_dupes: List[str] = []

    for lname in REQUIRED_LANES:
        ld = lanes.get(lname)
        if not ld:
            lane_scores.append(0.0)
            continue
        cores = ld.get("high_volume_cores", [])
        niches = ld.get("mid_tier_niche_tags", [])
        feats = ld.get("feature_filter_tags", [])
        buyers = ld.get("buyer_intent_tags", [])
        jargon = ld.get("banned_jargon_leads", [])
        depth = (
            0.25 * min(1.0, len(cores) / 10.0)
            + 0.25 * min(1.0, len(niches) / 18.0)
            + 0.20 * min(1.0, len(feats) / 8.0)
            + 0.20 * min(1.0, len(buyers) / 8.0)
            + 0.10 * min(1.0, len(jargon) / 6.0)
        )
        lane_scores.append(depth)
        pos_tags = list(cores) + list(niches) + list(feats) + list(buyers)
        if ld.get("brand_tag"):
            pos_tags.append(ld["brand_tag"])
        seen = set()
        for t in pos_tags:
            nt = rescuer.norm_tag(t)
            if nt in seen:
                bank_dupes.append(f"{lname}:{nt}")
            seen.add(nt)
            if rescuer.ip_hits(nt):
                bank_ip_leaks.append(f"{lname}:{nt}")
            if rescuer.nora_hits(nt):
                bank_nora_leaks.append(f"{lname}:{nt}")
            if nt in waste:
                bank_waste_leaks.append(f"{lname}:{nt}")

    bank_clean = (not bank_ip_leaks and not bank_nora_leaks and not bank_waste_leaks and not bank_dupes)
    bank_score = (sum(lane_scores) / len(REQUIRED_LANES)) * (1.0 if bank_clean else 0.5)

    # Export & docx checks
    import docx
    all_exist = all(Path(p).is_file() for p in paths.values())
    docx_p = Path(paths["batch_docx"])
    md_p = Path(paths["batch_md"])
    bj_p = Path(paths["batch_json"])
    doc = docx.Document(str(docx_p)) if docx_p.is_file() else None

    docx_pars = [p.text for p in doc.paragraphs] if doc else []
    docx_tbl_text = [c.text for t in doc.tables for r in t.rows for c in r.cells] if doc else []
    docx_all = "\n".join(docx_pars + docx_tbl_text)
    md_text = md_p.read_text(encoding="utf-8") if md_p.is_file() else ""
    bj_text = bj_p.read_text(encoding="utf-8") if bj_p.is_file() else ""

    h1_count = sum(1 for p in doc.paragraphs if p.style and p.style.name == "Heading 1") if doc else 0
    h2_count = sum(1 for p in doc.paragraphs if p.style and p.style.name == "Heading 2") if doc else 0
    tbl_count = len(doc.tables) if doc else 0
    list_count = sum(1 for p in doc.paragraphs if p.style and "List Number" in p.style.name) if doc else 0
    shaded_blocks = sum(1 for p in doc.paragraphs if "w:shd" in p._p.xml) if doc else 0

    urls_in_docx = sum(1 for b in result["batch"] if b["live_url"] in docx_all)
    titles_in_docx = sum(1 for b in result["batch"] if b["after_title"] in docx_all)
    tags_in_docx = sum(1 for b in result["batch"] if ", ".join(b["after_tags"]) in docx_all)
    hooks_in_docx = sum(1 for b in result["batch"] if all(ln in docx_all for ln in b["hook_lines"]))

    # Zero leaks across all exported artifacts (Nora firewall + personal names)
    combined_exports = docx_all + "\n" + md_text + "\n" + bj_text
    export_nora = rescuer.nora_hits(combined_exports)
    personal_hits = [
        nm for nm in bank.get("personal_name_tokens", [])
        if re.search(rf"\b{re.escape(nm)}\b", combined_exports, re.I)
    ]

    docx_struct = (
        (0.20 if all_exist else 0.0)
        + (0.15 if (h1_count >= 6 and h2_count >= 15) else 0.0)
        + (0.15 if tbl_count >= 18 else 0.0)
        + (0.10 if (list_count >= 4 and shaded_blocks >= 30) else 0.0)
        + 0.10 * (urls_in_docx / 15.0)
        + 0.10 * (titles_in_docx / 15.0)
        + 0.10 * (tags_in_docx / 15.0)
        + 0.10 * (hooks_in_docx / 15.0)
    )
    if export_nora or personal_hits:
        docx_struct *= 0.4

    total = 0.50 * bank_score + 0.50 * docx_struct
    floors = {
        "bank_clean": bank_clean,
        "all_exports_exist": all_exist,
        "docx_parses_cleanly": doc is not None and tbl_count >= 18 and h2_count >= 15 and urls_in_docx == 15,
        "zero_export_nora_or_personal_leaks": (not export_nora) and (not personal_hits),
    }
    return round(total, 4), {
        "bank_score": round(bank_score, 4),
        "bank_ip_leaks": bank_ip_leaks,
        "bank_nora_leaks": bank_nora_leaks,
        "bank_waste_leaks": bank_waste_leaks,
        "bank_dupes": bank_dupes,
        "docx_struct": round(docx_struct, 4),
        "h1_count": h1_count,
        "h2_count": h2_count,
        "tbl_count": tbl_count,
        "shaded_blocks": shaded_blocks,
        "export_nora": export_nora,
        "personal_hits": personal_hits,
    }, floors


def run_benchmark() -> Dict[str, Any]:
    result = rescuer.run_audit()
    paths = rescuer.export_all(result)

    c_cov, d_cov = _score_live_65_coverage(result)
    c_top, d_top, f_top = _score_top15_compliance(result)
    c_win, d_win, f_win = _score_winner_protection(result)
    c_bnk, d_bnk, f_bnk = _score_bank_and_docx(result, paths)

    composite = round(25.0 * c_cov + 35.0 * c_top + 20.0 * c_win + 20.0 * c_bnk, 3)
    floors = {
        "drive_unchanged": bool(result["summary"].get("drive_unchanged")),
        "audited_65": result["summary"].get("audited_count") == 65,
        **f_top,
        **f_win,
        **f_bnk,
    }
    floor_pass = all(floors.values())
    return {
        "score": composite,
        "floor_pass": floor_pass,
        "components": {
            "live_65_audit_coverage_score": c_cov,
            "top15_strict_seo_and_voice_compliance": c_top,
            "winner_protection_accuracy": c_win,
            "keyword_bank_richness_and_docx_quality": c_bnk,
        },
        "weighted": {
            "coverage_25": round(25.0 * c_cov, 3),
            "top15_35": round(35.0 * c_top, 3),
            "protection_20": round(20.0 * c_win, 3),
            "bank_docx_20": round(20.0 * c_bnk, 3),
        },
        "floors": floors,
        "details": {
            "coverage": d_cov,
            "top15": d_top,
            "protection": d_win,
            "bank_docx": d_bnk,
        },
        "paths": paths,
    }


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
