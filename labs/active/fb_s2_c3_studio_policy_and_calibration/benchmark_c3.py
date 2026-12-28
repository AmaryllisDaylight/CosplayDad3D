#!/usr/bin/env python3
"""
Objective Benchmark Suite for ForgeBlitz Stage 2 — Pack C3
(`studio_policy` + `printback_calibration`)
==========================================================
Computes the exact composite score `S` (0-100) + hard floor gates (`floor_pass`):
  S = 30 * (policy_schema_completeness_and_validation)
    + 25 * (live_repo_drift_audit_accuracy)
    + 25 * (printback_calibration_convergence_and_safety)
    + 20 * (stage1_scheduler_compatibility_and_docs)

Strictly read-only on `c:\P\CosplayDad3D` and Google Drive. All scratch artifacts
are written strictly inside `_local_blitz_staging/fb_s2_c3_studio_policy_and_calibration/`.
"""

from __future__ import annotations

import copy
import datetime as dt
import json
import math
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import yaml

SPRINT_CODE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SPRINT_CODE_DIR.parents[2]
STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "fb_s2_c3_studio_policy_and_calibration"

if str(SPRINT_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_CODE_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import printback_calibration as pcal  # noqa: E402
import studio_policy as sp  # noqa: E402


# ---------------------------------------------------------------------------
# 1. Policy Schema Completeness & Validation (Weight = 30)
# ---------------------------------------------------------------------------


def eval_policy_schema_and_validation() -> Tuple[float, Dict[str, Any]]:
    pol = sp.load_policy()
    raw = yaml.safe_load(sp.DEFAULT_POLICY_PATH.read_text(encoding="utf-8"))

    # 1A. Mandatory standing rules coverage checklist (20 items)
    checks = {
        "exclusive_off": pol.makerworld.exclusive_allowed is False,
        "title_50": pol.makerworld.title_max_chars == 50,
        "tags_10": pol.makerworld.exact_tag_count == 10,
        "boost_title_locked": pol.makerworld.boost_title_locked == "Boost Me",
        "boost_msg_500": pol.makerworld.boost_message_max_chars == 500,
        "presets_std_p2s_a1m": (
            "0.20mm Standard @BBL P2S" in pol.presets.allowed_standard
            and "0.20mm Standard @BBL A1M" in pol.presets.allowed_standard
        ),
        "presets_mini_02mm": (
            abs(pol.presets.mini_tier_02mm.nozzle_mm - 0.2) < 1e-6
            and len(pol.presets.mini_tier_02mm.allowed_presets) >= 2
        ),
        "presets_linked_arrays": pol.presets.preserve_linked_filament_arrays is True,
        "mark_cd3d_shield": (
            pol.maker_marks.cosplaydad3d.allowed_mark == "COSPLAY / DAD 3D"
            and pol.maker_marks.cosplaydad3d.min_width_mm == 20.0
            and "CD3D" in pol.maker_marks.cosplaydad3d.banned_marks
        ),
        "mark_grimdad_wordmark": (
            pol.maker_marks.grimdad.allowed_mark == "GrimDad"
            and pol.maker_marks.grimdad.nozzle_04_width_mm == (24.0, 40.0)
            and pol.maker_marks.grimdad.nozzle_02_width_mm == (18.0, 22.0)
            and "GD" in pol.maker_marks.grimdad.banned_marks
        ),
        "grimdad_title_formula": pol.grimdad.title_formula == "[Searchable Words] [Scale] | GrimDad",
        "grimdad_lockup_8_8_blue": (
            abs(pol.grimdad.lockup.height_frac_target - 0.088) < 1e-5
            and pol.grimdad.lockup.placement == "bottom_left"
            and pol.grimdad.lockup.blue_only is True
            and pol.grimdad.lockup.orange_allowed is False
        ),
        "grimdad_tag_and_free": pol.grimdad.required_tag == "grimdad" and pol.grimdad.makerworld_free_only is True,
        "grimdad_ip_games": all(
            g in {x.lower() for x in pol.grimdad.banned_third_party_game_names}
            for g in ("gw", "warhammer", "40k", "opr", "trench crusade", "mork borg", "d&d")
        ),
        "firewall_paths": any("MW_100" in p for p in pol.firewall.velvetcaliper.blocked_paths)
        and any("MW_117" in p for p in pol.firewall.velvetcaliper.blocked_paths)
        and "!VelvetCaliper" in pol.firewall.velvetcaliper.blocked_paths,
        "firewall_tokens": all(
            t in {x.lower() for x in pol.firewall.velvetcaliper.blocked_tokens}
            for t in ("velvetcaliper", "nora", "cults3d", "accessories.html")
        ),
        "covers_dims": (
            pol.covers.web_size_px == (2400, 1800)
            and pol.covers.app_size_px == (1800, 2400)
            and pol.covers.instagram_size_px == (1440, 1920)
        ),
        "covers_hero_and_photos": (
            abs(pol.covers.hero_height_frac_min - 0.75) < 1e-6
            and abs(pol.covers.hero_height_frac_max - 0.85) < 1e-6
            and pol.covers.min_real_photos == 4
            and pol.covers.min_distinct_viewpoints == 3
        ),
        "ports_canonical": (
            pol.ports.command_center == 5055
            and pol.ports.forge_studio == 5056
            and pol.ports.gem_image_studio == 5050
        ),
        "ops_guardrails": (
            pol.operations.stl_al_hard_lock is True
            and pol.operations.zenkaikon_ai_disclosure_allowed is False
            and pol.operations.require_blender_gpu_lock is True
            and pol.operations.require_bambu_cli_lock is True
        ),
    }
    cov_frac = sum(1 for v in checks.values() if v) / float(len(checks))

    # 1B. Round-trip fidelity (YAML + JSON)
    dumped_yaml = sp.dump_policy_yaml(pol)
    reloaded_yaml = yaml.safe_load(dumped_yaml)
    pol_from_yaml = sp.validate_policy_dict(reloaded_yaml)
    dumped_json = sp.dump_policy_json(pol)
    pol_from_json = sp.validate_policy_dict(json.loads(dumped_json))
    yaml_rt_ok = (reloaded_yaml == raw) and (pol_from_yaml == pol)
    json_rt_ok = pol_from_json == pol
    rt_frac = (0.5 if yaml_rt_ok else 0.0) + (0.5 if json_rt_ok else 0.0)

    # 1C. Adversarial invalid policy rejection (14 cases)
    def _mut(fn):
        c = copy.deepcopy(raw)
        fn(c)
        return c

    invalid_cases = [
        ("exclusive_true", _mut(lambda c: c["makerworld"].__setitem__("exclusive_allowed", True))),
        ("title_max_60", _mut(lambda c: c["makerworld"].__setitem__("title_max_chars", 60))),
        ("tags_12", _mut(lambda c: c["makerworld"].__setitem__("exact_tag_count", 12))),
        ("custom_boost", _mut(lambda c: c["makerworld"].__setitem__("boost_title_locked", "Support My Prints"))),
        ("boost_600", _mut(lambda c: c["makerworld"].__setitem__("boost_message_max_chars", 600))),
        ("cd3d_unbanned", _mut(lambda c: c["maker_marks"]["cosplaydad3d"].__setitem__("banned_marks", ["foo"]))),
        ("gd_unbanned", _mut(lambda c: c["maker_marks"]["grimdad"].__setitem__("banned_marks", ["foo"]))),
        ("grimdad_orange", _mut(lambda c: c["grimdad"]["lockup"].__setitem__("orange_allowed", True))),
        ("grimdad_lockup_12pct", _mut(lambda c: c["grimdad"]["lockup"].__setitem__("height_frac_target", 0.12))),
        ("missing_opr_ip", _mut(lambda c: c["grimdad"].__setitem__("banned_third_party_game_names", ["warhammer", "40k"]))),
        ("bad_web_cover", _mut(lambda c: c["covers"].__setitem__("web_size_px", [1920, 1080]))),
        ("bad_forge_port", _mut(lambda c: c["ports"].__setitem__("forge_studio", 8080))),
        ("missing_nora_token", _mut(lambda c: c["firewall"]["velvetcaliper"].__setitem__("blocked_tokens", ["foo", "bar", "baz", "qux"]))),
        ("unknown_root_key", _mut(lambda c: c.__setitem__("mystery_section", {"a": 1}))),
    ]
    rejected = 0
    missed_invalid: List[str] = []
    for name, bad_dict in invalid_cases:
        try:
            sp.validate_policy_dict(bad_dict)
            missed_invalid.append(name)
        except sp.PolicyValidationError:
            rejected += 1
    neg_frac = rejected / float(len(invalid_cases))

    # 1D. Runtime policy validators (14 positive + negative assertions)
    rt_checks = [
        len(sp.validate_title("Gothic Ruin Scatter Pack 28-32mm | GrimDad", is_grimdad=True, policy=pol)) == 0,
        len(sp.validate_title("Warhammer 40k Ruin 28mm | GrimDad", is_grimdad=True, policy=pol)) > 0,
        len(sp.validate_title("Gothic Ruin by GrimDad", is_grimdad=True, policy=pol)) > 0,
        len(sp.validate_title("X" * 51, is_grimdad=False, policy=pol)) > 0,
        len(sp.validate_tags(["terrain", "scatter terrain", "28mm terrain", "32mm terrain", "gothic ruin", "no supports", "a1 mini", "wargaming", "tabletop", "grimdad"], is_grimdad=True, policy=pol)) == 0,
        len(sp.validate_tags(["terrain", "scatter terrain", "28mm terrain", "32mm terrain", "gothic ruin", "no supports", "a1 mini", "wargaming", "tabletop", "ruins"], is_grimdad=True, policy=pol)) > 0,
        len(sp.validate_boost("Boost Me", "Free Grimdark Scatter!\nTested on P2S and A1 Mini.", policy=pol)) == 0,
        len(sp.validate_boost("Custom Title", "Body", policy=pol)) > 0,
        len(sp.validate_preset("0.20mm Standard @BBL P2S", policy=pol)) == 0,
        len(sp.validate_preset("0.16mm Optimal @BBL P2S", policy=pol)) > 0,
        len(sp.validate_maker_mark("cosplaydad3d", "CD3D", 16.0, policy=pol)) > 0,
        len(sp.validate_maker_mark("grimdad", "GD", 12.0, nozzle_mm=0.4, policy=pol)) > 0,
        len(sp.validate_maker_mark("grimdad", "GrimDad", 32.0, nozzle_mm=0.4, policy=pol)) == 0,
        len(sp.check_firewall_text("Check out VelvetCaliper on Cults3D!", policy=pol)) >= 2,
    ]
    rv_frac = sum(1 for x in rt_checks if x) / float(len(rt_checks))

    score_01 = 0.30 * cov_frac + 0.20 * rt_frac + 0.30 * neg_frac + 0.20 * rv_frac
    return score_01, {
        "score_01": round(score_01, 4),
        "coverage_frac": round(cov_frac, 4),
        "missing_coverage": [k for k, v in checks.items() if not v],
        "yaml_roundtrip_ok": yaml_rt_ok,
        "json_roundtrip_ok": json_rt_ok,
        "negative_rejection": f"{rejected}/{len(invalid_cases)}",
        "missed_invalid": missed_invalid,
        "runtime_validators": f"{sum(rt_checks)}/{len(rt_checks)}",
    }


# ---------------------------------------------------------------------------
# 2. Live Repo Drift Audit Accuracy (Weight = 25)
# ---------------------------------------------------------------------------


def _write_clean_synthetic_repo(root: Path) -> None:
    """Create a 100% policy-compliant miniature studio repo tree for F1 precision/recall tests."""
    files = {
        "forge_studio/server.py": (
            'import os\n'
            'FORGE_PORT = int(os.environ.get("FORGE_PORT", "5056"))\n'
        ),
        "cosplaydad/ops/command_center.py": (
            'import os\n'
            'port = int(os.environ.get("COSPLAYDAD_HUB_PORT", "5055"))\n'
        ),
        "gem_image_studio/app.py": (
            'def run():\n'
            '    app.run(host="0.0.0.0", port=5050, debug=False)\n'
        ),
        "cosplaydad/media/grimdad_lockup.py": (
            '"""GrimDad lockup (default 8.8%)."""\n'
            'DEFAULT_LOCKUP_HEIGHT_FRAC: float = 0.088\n'
            'MIN_LOCKUP_HEIGHT_FRAC: float = 0.070\n'
            'MAX_LOCKUP_HEIGHT_FRAC: float = 0.090\n'
            'BAND_DARK_RGB = (5, 11, 20)\n'
            'BYLINE_RGB = (212, 232, 250)\n'
        ),
        "cosplaydad/media/cover_style_engine.py": (
            'HERO_HEIGHT_MIN_FRAC: float = 0.75\n'
            'HERO_HEIGHT_MAX_FRAC: float = 0.85\n'
            'HERO_HEIGHT_TARGET_FRAC: float = 0.80\n'
        ),
        "cosplaydad/seo/mw_seo_engine.py": (
            'TITLE_MAX = 50\n'
            'EXACT_TAG_COUNT = 10\n'
            'GRIMDAD_COLLECTION_URL = "https://makerworld.com/en/collections/45271324-grimdad-tabletop"\n'
        ),
        "cosplaydad/cad/maker_mark.py": (
            'MIN_SHIELD_WIDTH_MM = 20.0\n'
            'def write_vgroove_cutter_stl(out_stl, kind="full", shield_width_mm=30.0):\n'
            '    if kind != "full":\n'
            '        raise ValueError("CD3D retired")\n'
            '    if shield_width_mm is not None and float(shield_width_mm) < 20.0:\n'
            '        raise ValueError("Minimum 20.0 mm required")\n'
        ),
        "cosplaydad/cad/pack_3mf.py": (
            'QUALITY_PROFILES = {\n'
            '    "standard_020": {"print_settings_id": "0.20mm Standard @BBL P2S"},\n'
            '    "fine_016": {"print_settings_id": "0.16mm High Quality @BBL P2S"},\n'
            '    "fine_012": {"print_settings_id": "0.12mm Fine @BBL P2S"},\n'
            '}\n'
        ),
        "cosplaydad/publishing/audit_rules_v2.py": (
            'GRIMDAD_COLLECTION_URL = "https://makerworld.com/en/collections/45271324-grimdad-tabletop"\n'
            'COSPLAYDAD_FORBIDDEN_NORA_LEAKS = ("velvetcaliper", "velvet caliper", "nora", "cults3d", "accessories.html")\n'
            'TERRAIN_IP_REDLIST = ("games workshop", "gw", "warhammer", "40k", "opr", "one page rules", "trench crusade", "mork borg", "d&d")\n'
            'def check():\n'
            '    web = (2400, 1800)\n'
            '    app = (1800, 2400)\n'
            '    if len(tags) != 10: pass\n'
            '    if len(t) > 50: pass\n'
            '    if excl_on or not excl_off: pass\n'
            '    if val_clean != "boost me": pass\n'
            '    if len(v) > 500: pass\n'
            '    if len(real_photos) < 4: pass\n'
            '    if clusters < 3: pass\n'
        ),
        "cosplaydad/publishing/primed_builder.py": (
            'def build_ip_safe_tags():\n'
            '    out = []\n'
            '    return out[:10]\n'
        ),
        "cosplaydad/publishing/reality_audit.py": (
            'WEB_COVER = (2400, 1800)\n'
            'APP_COVER = (1800, 2400)\n'
            'BOOST_TITLE_LOCKED = "Boost Me"\n'
            'if len(tags) != 10: pass\n'
            'if len(t) > 50: pass\n'
        ),
        "cosplaydad/ops/scheduler/schemas.py": (
            'STANDARD_PRESET_P2S = "0.20mm Standard @BBL P2S"\n'
            'STANDARD_PRESET_A1M = "0.20mm Standard @BBL A1M"\n'
            'def default_printer_fleet():\n'
            '    return {"p2s_1": {}, "p2s_2": {}, "h2s": {}}\n'
        ),
    }
    for rel, content in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


def eval_drift_audit_accuracy() -> Tuple[float, Dict[str, Any]]:
    pol = sp.load_policy()
    t0 = time.perf_counter()
    live_rep = sp.audit_repo_policy_drift(REPO_ROOT, pol)
    elapsed = time.perf_counter() - t0

    # 2A. Live repo module coverage (12 canonical studio modules)
    target_modules = {
        "cosplaydad/publishing/audit_rules_v2.py",
        "cosplaydad/cad/maker_mark.py",
        "cosplaydad/media/grimdad_lockup.py",
        "cosplaydad/seo/mw_seo_engine.py",
        "forge_studio/server.py",
        "cosplaydad/cad/pack_3mf.py",
        "cosplaydad/publishing/primed_builder.py",
        "cosplaydad/publishing/reality_audit.py",
        "cosplaydad/ops/command_center.py",
        "gem_image_studio/app.py",
        "cosplaydad/media/cover_style_engine.py",
        "cosplaydad/ops/scheduler/schemas.py",
    }
    scanned_set = set(live_rep.files_scanned)
    mod_cov = len(target_modules & scanned_set) / float(len(target_modules))

    # 2B. Synthetic precision & recall across 12 injected drifts
    with tempfile.TemporaryDirectory(prefix="c3_synth_repo_") as td:
        sroot = Path(td)
        _write_clean_synthetic_repo(sroot)
        clean_rep = sp.audit_repo_policy_drift(sroot, pol)
        clean_fps = len([f for f in clean_rep.findings if f.severity in ("error", "warning")])

        injections = [
            ("forge_port_5059", "forge_studio/server.py", '5056', '5059'),
            ("hub_port_5099", "cosplaydad/ops/command_center.py", '5055', '5099'),
            ("gem_port_5051", "gem_image_studio/app.py", '5050', '5051'),
            ("grimdad_lockup_11pct", "cosplaydad/media/grimdad_lockup.py", '0.088', '0.110'),
            ("grimdad_orange_rgb", "cosplaydad/media/grimdad_lockup.py", '(5, 11, 20)', '(250, 120, 20)'),
            ("seo_title_60", "cosplaydad/seo/mw_seo_engine.py", 'TITLE_MAX = 50', 'TITLE_MAX = 60'),
            ("pack3mf_rejected_preset", "cosplaydad/cad/pack_3mf.py", '0.12mm Fine @BBL P2S', '0.12mm High Quality @BBL P2S'),
            ("maker_mark_cd3d_fn", "cosplaydad/cad/maker_mark.py", 'MIN_SHIELD_WIDTH_MM = 20.0', 'def make_mini_stamp_mask():\n    return "CD3D"'),
            ("maker_mark_no_20mm_guard", "cosplaydad/cad/maker_mark.py", 'float(shield_width_mm) < 20.0', 'False'),
            ("audit_v2_missing_opr", "cosplaydad/publishing/audit_rules_v2.py", '"opr", "one page rules", "trench crusade", "mork borg", ', ''),
            ("audit_v2_missing_boost", "cosplaydad/publishing/audit_rules_v2.py", 'val_clean != "boost me"', 'val_clean != "custom title"'),
            ("primed_22_tags", "cosplaydad/publishing/primed_builder.py", 'out[:10]', 'out[:22]'),
        ]

        tp = 0
        fn_list: List[str] = []
        for inj_name, rel_path, old_s, new_s in injections:
            p = sroot / rel_path
            orig = p.read_text(encoding="utf-8")
            p.write_text(orig.replace(old_s, new_s), encoding="utf-8")
            rep = sp.audit_repo_policy_drift(sroot, pol)
            p.write_text(orig, encoding="utf-8")
            hit = any(f.file == rel_path and f.severity in ("error", "warning") for f in rep.findings)
            if hit:
                tp += 1
            else:
                fn_list.append(inj_name)

        recall = tp / float(len(injections))
        precision = tp / float(max(1, tp + clean_fps))
        f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    speed_ok = 1.0 if elapsed < 2.0 else max(0.0, 1.0 - (elapsed - 2.0) / 5.0)
    score_01 = 0.35 * mod_cov + 0.45 * f1 + 0.20 * speed_ok
    return score_01, {
        "score_01": round(score_01, 4),
        "live_elapsed_sec": round(elapsed, 3),
        "live_files_scanned": len(live_rep.files_scanned),
        "live_module_coverage": round(mod_cov, 4),
        "live_checks_passed": len(live_rep.checks_passed),
        "live_findings_total": len(live_rep.findings),
        "live_errors": live_rep.error_count,
        "live_warnings": live_rep.warning_count,
        "synthetic_clean_fps": clean_fps,
        "synthetic_tp": tp,
        "synthetic_total": len(injections),
        "synthetic_recall": round(recall, 4),
        "synthetic_precision": round(precision, 4),
        "synthetic_f1": round(f1, 4),
        "synthetic_missed": fn_list,
        "live_report": live_rep.to_dict(),
    }


# ---------------------------------------------------------------------------
# 3. Printback Calibration Convergence & Safety (Weight = 25)
# ---------------------------------------------------------------------------


def _simulate_multiweek_feedback(seed: int = 20261228) -> Tuple[List[Dict[str, Any]], Dict[Tuple[str, float, str], Dict[str, float]]]:
    """Generate realistic 6-week (60 prints) synthetic studio print-back telemetry."""
    rng = random.Random(seed)
    truth = {
        ("p2s", 0.4, "PLA Basic"): {"time": 1.09, "grams": 1.04, "clr": 0.015},
        ("p2s", 0.4, "PLA Silk"): {"time": 1.14, "grams": 1.06, "clr": 0.065},
        ("p2s", 0.4, "PLA Matte"): {"time": 1.05, "grams": 1.02, "clr": -0.025},
        ("p2s", 0.4, "PETG"): {"time": 1.18, "grams": 1.07, "clr": 0.075},
        ("h2s", 0.4, "PLA Basic"): {"time": 0.96, "grams": 1.03, "clr": 0.005},
        ("p2s", 0.2, "PLA Basic"): {"time": 1.22, "grams": 1.05, "clr": -0.010},
    }
    buckets = list(truth.keys())
    start_dt = dt.datetime(2026, 11, 15, 9, 0, 0)
    records: List[Dict[str, Any]] = []
    for i in range(60):
        b = buckets[i % len(buckets)]
        tr = truth[b]
        ts = start_dt + dt.timedelta(hours=16 * i)
        pid = f"{b[0]}_{1 + (i % 2)}" if b[0] == "p2s" else b[0]
        est_h = rng.uniform(1.5, 9.0)
        est_g = rng.uniform(45.0, 280.0)
        act_h = est_h * max(0.7, rng.gauss(tr["time"], 0.035))
        act_g = est_g * max(0.8, rng.gauss(tr["grams"], 0.025))
        clr_obs = rng.gauss(tr["clr"], 0.012)
        joint = ["dovetail", "press_fit", "thread", "hinge_pip"][i % 4]
        sign = "+" if clr_obs >= 0 else "-"
        word = "tight" if clr_obs >= 0 else "loose"
        records.append(
            {
                "timestamp": ts.isoformat(timespec="seconds"),
                "model_id": f"MW_{500 + i}",
                "printer_id": pid,
                "nozzle_mm": b[1],
                "material": b[2],
                "series_band": "tabletop_terrain" if i % 2 == 0 else "hero_cosplay",
                "est_hours": round(est_h, 3),
                "actual_hours": round(act_h, 3),
                "est_grams": round(est_g, 2),
                "actual_grams": round(act_g, 2),
                "fit_note": f"{b[2]} {joint} {sign}{abs(clr_obs):.3f}mm {word}",
                "success": True,
            }
        )
    return records, truth


def eval_calibration_convergence_and_safety() -> Tuple[float, Dict[str, Any]]:
    # 3A. Multi-week convergence accuracy
    records, truth = _simulate_multiweek_feedback()
    eng_w1 = pcal.PrintbackCalibrationEngine().fit(records[:12])
    eng_w6 = pcal.PrintbackCalibrationEngine().fit(records)

    def _mae_for_engine(eng) -> Tuple[float, float, float]:
        te, ge, ce = [], [], []
        for (pfam, noz, mat), tr in truth.items():
            b = eng.get_bucket(pfam, noz, mat)
            te.append(abs(b.time_multiplier - tr["time"]))
            ge.append(abs(b.grams_multiplier - tr["grams"]))
            ce.append(abs(b.clearance_offset_mm - tr["clr"]))
        return sum(te) / len(te), sum(ge) / len(ge), sum(ce) / len(ce)

    uncal_t = sum(abs(1.0 - tr["time"]) for tr in truth.values()) / len(truth)
    uncal_c = sum(abs(0.0 - tr["clr"]) for tr in truth.values()) / len(truth)
    w1_t, w1_g, w1_c = _mae_for_engine(eng_w1)
    w6_t, w6_g, w6_c = _mae_for_engine(eng_w6)

    conv_t_score = max(0.0, min(1.0, 1.0 - max(0.0, w6_t - 0.015) / 0.07))
    conv_g_score = max(0.0, min(1.0, 1.0 - max(0.0, w6_g - 0.012) / 0.05))
    conv_c_score = max(0.0, min(1.0, 1.0 - max(0.0, w6_c - 0.008) / 0.035))
    monotone_bonus = 1.0 if (w6_t < w1_t and w6_c <= w1_c + 1e-4 and w6_t < uncal_t) else 0.5
    conv_score = 0.35 * conv_t_score + 0.25 * conv_g_score + 0.30 * conv_c_score + 0.10 * monotone_bonus

    # 3B. Outlier resistance (20% extreme corruption + aborted prints!)
    rng = random.Random(42)
    base_dt = dt.datetime(2026, 12, 1, 10, 0, 0)
    corrupt_rows: List[Dict[str, Any]] = []
    true_t, true_g, true_c = 1.10, 1.05, 0.055
    for i in range(25):
        ts = base_dt + dt.timedelta(days=i)
        is_outlier = i in (3, 9, 14, 19, 23)  # 20% severe outliers
        if is_outlier:
            ah = 2.0 * (8.5 if i % 2 == 0 else 0.15)
            ag = 100.0 * (4.2 if i % 2 == 0 else 0.20)
            c_note = f"PLA Silk dovetail {'+0.95mm tight' if i % 2 == 0 else '-0.80mm loose'}"
        else:
            ah = 2.0 * rng.gauss(true_t, 0.025)
            ag = 100.0 * rng.gauss(true_g, 0.020)
            c_val = rng.gauss(true_c, 0.008)
            c_note = f"PLA Silk dovetail +{abs(c_val):.3f}mm tight"
        corrupt_rows.append(
            {
                "timestamp": ts.isoformat(timespec="seconds"),
                "model_id": f"MW_O{i}",
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Silk",
                "est_hours": 2.0,
                "actual_hours": round(ah, 3),
                "est_grams": 100.0,
                "actual_grams": round(ag, 2),
                "fit_note": c_note,
                "success": True,
            }
        )
    # Add 4 failed/aborted prints (must NEVER drag time ratio down!)
    for j in range(4):
        corrupt_rows.append(
            {
                "timestamp": (base_dt + dt.timedelta(days=26 + j)).isoformat(timespec="seconds"),
                "model_id": f"MW_FAIL{j}",
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Silk",
                "est_hours": 5.0,
                "actual_hours": 0.3,
                "est_grams": 150.0,
                "actual_grams": 12.0,
                "success": False,
            }
        )
    eng_out = pcal.PrintbackCalibrationEngine().fit(corrupt_rows)
    b_out = eng_out.get_bucket("p2s", 0.4, "PLA Silk")
    out_err_t = abs(b_out.time_multiplier - true_t)
    out_err_g = abs(b_out.grams_multiplier - true_g)
    out_err_c = abs(b_out.clearance_offset_mm - true_c)
    out_score = (
        0.35 * max(0.0, min(1.0, 1.0 - max(0.0, out_err_t - 0.025) / 0.12))
        + 0.30 * max(0.0, min(1.0, 1.0 - max(0.0, out_err_g - 0.025) / 0.10))
        + 0.35 * max(0.0, min(1.0, 1.0 - max(0.0, out_err_c - 0.012) / 0.05))
    )

    # 3C. Regime-shift adaptation (EWMA tracking after nozzle/batch change)
    shift_rows: List[Dict[str, Any]] = []
    t_start = dt.datetime(2026, 9, 1, 8, 0, 0)
    # Old regime (20 prints, days 0..59): time=1.22, clr=+0.02mm
    for i in range(20):
        shift_rows.append(
            {
                "timestamp": (t_start + dt.timedelta(days=3 * i)).isoformat(timespec="seconds"),
                "model_id": f"MW_OLD{i}",
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Silk",
                "est_hours": 4.0,
                "actual_hours": 4.0 * 1.22,
                "est_grams": 100.0,
                "actual_grams": 102.0,
                "fit_note": "PLA Silk dovetail +0.020mm tight",
                "success": True,
            }
        )
    # New regime (10 prints, days 70..88): time=0.95, clr=+0.09mm
    for i in range(10):
        shift_rows.append(
            {
                "timestamp": (t_start + dt.timedelta(days=70 + 2 * i)).isoformat(timespec="seconds"),
                "model_id": f"MW_NEW{i}",
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Silk",
                "est_hours": 4.0,
                "actual_hours": 4.0 * 0.95,
                "est_grams": 100.0,
                "actual_grams": 102.0,
                "fit_note": "PLA Silk dovetail +0.090mm tight",
                "success": True,
            }
        )
    eng_shift = pcal.PrintbackCalibrationEngine().fit(shift_rows)
    b_shift = eng_shift.get_bucket("p2s", 0.4, "PLA Silk")
    shift_err_t = abs(b_shift.time_multiplier - 0.95)
    shift_err_c = abs(b_shift.clearance_offset_mm - 0.090)
    # Unweighted mean would sit at ~1.13 (err=0.18) and ~0.043 (err=0.047)
    shift_score = (
        0.5 * max(0.0, min(1.0, 1.0 - max(0.0, shift_err_t - 0.03) / 0.14))
        + 0.5 * max(0.0, min(1.0, 1.0 - max(0.0, shift_err_c - 0.012) / 0.035))
    )

    # 3D. Empirical overhang/min-wall limits + deterministic clamping invariants
    limit_rows = [
        {
            "timestamp": "2026-12-20T10:00:00",
            "model_id": "MW_CAL_OH1",
            "printer_id": "p2s",
            "nozzle_mm": 0.4,
            "material": "PETG",
            "overhang_tested_deg": 50.0,
            "overhang_passed": False,
            "min_wall_tested_mm": 0.90,
            "min_wall_passed": False,
            "fit_note": "PETG 50 deg overhang drooped; 0.90mm wall cracked",
            "success": False,
        },
        {
            "timestamp": "2026-12-21T10:00:00",
            "model_id": "MW_CAL_OH2",
            "printer_id": "p2s",
            "nozzle_mm": 0.4,
            "material": "PETG",
            "overhang_tested_deg": 40.0,
            "overhang_passed": True,
            "min_wall_tested_mm": 1.40,
            "min_wall_passed": True,
            "success": True,
        },
    ]
    eng_lim = pcal.PrintbackCalibrationEngine().fit(limit_rows)
    b_lim = eng_lim.get_bucket("p2s", 0.4, "PETG")
    b_lim_prior = pcal.PrintbackCalibrationEngine().get_bucket("p2s", 0.4, "PETG")
    oh_learned = b_lim.overhang_safe_deg < b_lim_prior.overhang_safe_deg and 35.0 <= b_lim.overhang_safe_deg <= 46.0
    mw_learned = b_lim.min_wall_mm > b_lim_prior.min_wall_mm and 1.20 < b_lim.min_wall_mm <= 2.40

    # Clamping & small-sample safety
    extreme_eng = pcal.PrintbackCalibrationEngine().fit(
        [
            {
                "timestamp": "2026-12-22T10:00:00",
                "printer_id": "p2s",
                "nozzle_mm": 0.4,
                "material": "PLA Silk",
                "est_hours": 1.0,
                "actual_hours": 50.0,
                "est_grams": 10.0,
                "actual_grams": 500.0,
                "clearance_delta_mm": 5.0,
                "success": True,
            }
        ]
        * 20
    )
    b_ext = extreme_eng.get_bucket("p2s", 0.4, "PLA Silk")
    clamp_ok = (
        pcal.TIME_MULT_CLAMP[0] <= b_ext.time_multiplier <= pcal.TIME_MULT_CLAMP[1]
        and pcal.GRAMS_MULT_CLAMP[0] <= b_ext.grams_multiplier <= pcal.GRAMS_MULT_CLAMP[1]
        and pcal.CLEARANCE_OFFSET_CLAMP_MM[0] <= b_ext.clearance_offset_mm <= pcal.CLEARANCE_OFFSET_CLAMP_MM[1]
        and pcal.FINAL_CLEARANCE_CLAMP_MM[0]
        <= extreme_eng.get_calibrated_clearance(0.20, "p2s", "PLA Silk", "dovetail")
        <= pcal.FINAL_CLEARANCE_CLAMP_MM[1]
    )
    # 1-sample shrinkage restraint: 1 noisy print (+0.20mm) should NOT move more than 50% of distance from prior
    one_eng = pcal.PrintbackCalibrationEngine().fit(
        [{"timestamp": "2026-12-22T10:00:00", "printer_id": "p2s", "nozzle_mm": 0.4, "material": "PLA Basic", "est_hours": 2.0, "actual_hours": 3.0, "clearance_delta_mm": 0.15, "success": True}]
    )
    b_one = one_eng.get_bucket("p2s", 0.4, "PLA Basic")
    shrink_ok = (1.0 < b_one.time_multiplier < 1.25) and (0.0 < b_one.clearance_offset_mm < 0.075)
    nozzle_floor_ok = pcal.PrintbackCalibrationEngine().get_bucket("p2s", 0.6, "PLA Basic").min_wall_mm >= 1.2

    lim_checks = [oh_learned, mw_learned, clamp_ok, shrink_ok, nozzle_floor_ok]
    lim_score = sum(1 for x in lim_checks if x) / float(len(lim_checks))

    score_01 = 0.30 * conv_score + 0.25 * out_score + 0.20 * shift_score + 0.25 * lim_score
    return score_01, {
        "score_01": round(score_01, 4),
        "convergence": {
            "score": round(conv_score, 4),
            "uncal_time_mae": round(uncal_t, 4),
            "w1_time_mae": round(w1_t, 4),
            "w6_time_mae": round(w6_t, 4),
            "w6_grams_mae": round(w6_g, 4),
            "uncal_clr_mae_mm": round(uncal_c, 4),
            "w1_clr_mae_mm": round(w1_c, 4),
            "w6_clr_mae_mm": round(w6_c, 4),
        },
        "outlier_resistance": {
            "score": round(out_score, 4),
            "time_err": round(out_err_t, 4),
            "grams_err": round(out_err_g, 4),
            "clearance_err_mm": round(out_err_c, 4),
            "est_time_mult": b_out.time_multiplier,
            "est_clr_offset": b_out.clearance_offset_mm,
        },
        "regime_shift_ewma": {
            "score": round(shift_score, 4),
            "time_err": round(shift_err_t, 4),
            "clearance_err_mm": round(shift_err_c, 4),
            "est_time_mult": b_shift.time_multiplier,
            "est_clr_offset": b_shift.clearance_offset_mm,
        },
        "empirical_limits_and_clamping": {
            "score": round(lim_score, 4),
            "overhang_learned": oh_learned,
            "min_wall_learned": mw_learned,
            "clamp_ok": clamp_ok,
            "shrink_ok": shrink_ok,
            "nozzle_floor_ok": nozzle_floor_ok,
            "petg_overhang_after": b_lim.overhang_safe_deg,
            "petg_min_wall_after": b_lim.min_wall_mm,
        },
    }


# ---------------------------------------------------------------------------
# 4. Stage-1 Scheduler Compatibility & Docs (Weight = 20)
# ---------------------------------------------------------------------------


def eval_stage1_compatibility_and_docs() -> Tuple[float, Dict[str, Any]]:
    from cosplaydad.ops.scheduler import (
        CalibrationSummary,
        IdlePrinterScheduler,
        PrintCandidate,
        QueueSnapshot,
        SchedulerStateStore,
    )

    # 4A. Real Stage-1 SchedulerStateStore -> print_feedback.jsonl -> PrintbackCalibrationEngine -> CalibrationSummary
    with tempfile.TemporaryDirectory(prefix="c3_s1_compat_") as td:
        store = SchedulerStateStore(state_dir=Path(td))
        t0 = dt.datetime(2026, 12, 20, 10, 0, 0)
        for i in range(6):
            mid = f"MW_51{i}"
            store.mark_started(mid, "p2s", est_hours=2.0, est_grams=80.0, material="PLA Silk", now=t0 + dt.timedelta(days=i))
            store.mark_done(
                mid,
                printer_id="p2s",
                est_hours=2.0,
                actual_hours=2.3,
                est_grams=80.0,
                actual_grams=86.0,
                material="PLA Silk",
                fit_note="Silk PLA dovetail +0.05mm tight",
                now=t0 + dt.timedelta(days=i, hours=2, minutes=18),
            )
        eng = pcal.PrintbackCalibrationEngine().ingest_jsonl(store.feedback_path)
        summary = eng.to_calibration_summary()
        s1_summary_ok = (
            isinstance(summary, CalibrationSummary)
            and summary.sample_count == 6
            and summary.global_time_ratio > 1.05
            and "PLA Silk" in summary.clearance_offsets_mm
        )

        # 4B. End-to-end IdlePrinterScheduler + optional CalibratedStateStoreAdapter
        cand = PrintCandidate(
            model_id="MW_520_Gothic_Ruin",
            code="MW_520",
            title="Gothic Ruin 28-32mm | GrimDad",
            stage="needs_print",
            series_band="tabletop_terrain",
            roi_score=88.0,
            tmf_path="dummy.3mf",
            est_hours=3.0,
            est_grams=110.0,
            filaments=["PLA Silk Gold"],
            material_family="PLA",
            max_obj_dims_mm=(120.0, 120.0, 90.0),
            plate_footprint_mm=(120.0, 120.0, 90.0),
        )
        snap = QueueSnapshot(candidates=[cand], fast_wins=[])
        has_adapter = hasattr(pcal, "CalibratedStateStoreAdapter")
        if has_adapter:
            adapter = pcal.CalibratedStateStoreAdapter(store)
            sched = IdlePrinterScheduler(snap, state_store=adapter)
        else:
            sched = IdlePrinterScheduler(snap, state_store=store)
            sched.calibration = summary

        rec_out = sched.recommend_next(window="daytime", printer_id="p2s", now=t0 + dt.timedelta(days=10))
        recs = rec_out.get("recommendations", [])
        s1_e2e_ok = (
            len(recs) == 1
            and recs[0]["job_hours"] > 3.05
            and recs[0]["est_grams"] > 110.0
            and len(recs[0]["clearance_advisories"]) >= 1
        )
        e2e_score = (0.7 if s1_e2e_ok else 0.0) + (0.3 if has_adapter else 0.0)

    # 4C. dfam / printcraft_optimizer clearance API
    c_silk = pcal.get_calibrated_clearance(0.20, printer="p2s", material="PLA Silk", joint_type="dovetail")
    c_matte = pcal.get_calibrated_clearance(0.20, printer="p2s", material="PLA Matte", joint_type="dovetail")
    t_cal = pcal.get_calibrated_print_time(4.0, printer="p2s")
    has_dfam_prof = hasattr(pcal, "dfam_clearance_profile")
    dfam_prof_ok = False
    if has_dfam_prof:
        prof = pcal.dfam_clearance_profile(printer="p2s", material="PLA Silk", nozzle_mm=0.4)
        dfam_prof_ok = all(k in prof for k in ("dovetail", "press_fit", "slip_fit", "snap_fit", "thread", "hinge_pip", "magnet_pocket"))
    api_checks = [c_silk > c_matte, t_cal > 0.0, has_dfam_prof, dfam_prof_ok]
    api_score = sum(1 for x in api_checks if x) / float(len(api_checks))

    # 4D. CLI & module contract check
    cli_pol = subprocess.run(
        [sys.executable, str(SPRINT_CODE_DIR / "studio_policy.py"), "--audit-drift"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    cli_pol_ok = cli_pol.returncode == 0 and '"policy_version"' in cli_pol.stdout
    cli_cal = subprocess.run(
        [sys.executable, str(SPRINT_CODE_DIR / "printback_calibration.py"), "--json"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    cli_cal_ok = cli_cal.returncode == 0 and "time_multiplier" in cli_cal.stdout
    all_exports_ok = hasattr(sp, "__all__") and hasattr(pcal, "__all__")
    docs_score = (0.4 if cli_pol_ok else 0.0) + (0.4 if cli_cal_ok else 0.0) + (0.2 if all_exports_ok else 0.0)

    score_01 = 0.35 * (1.0 if s1_summary_ok else 0.0) + 0.30 * e2e_score + 0.20 * api_score + 0.15 * docs_score
    return score_01, {
        "score_01": round(score_01, 4),
        "s1_summary_ok": s1_summary_ok,
        "s1_e2e_ok": s1_e2e_ok,
        "has_adapter": has_adapter,
        "c_silk_mm": c_silk,
        "c_matte_mm": c_matte,
        "has_dfam_profile": has_dfam_prof,
        "dfam_profile_ok": dfam_prof_ok,
        "cli_policy_ok": cli_pol_ok,
        "cli_calibration_ok": cli_cal_ok,
        "all_exports_ok": all_exports_ok,
    }


def run_benchmark(*, run_pytest_gate: bool = True) -> Dict[str, Any]:
    t_start = time.perf_counter()

    pytest_passed = 0
    pytest_failed = 0
    pytest_ok = True
    if run_pytest_gate:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", str(SPRINT_CODE_DIR), "-q"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        pytest_ok = proc.returncode == 0
        out = proc.stdout + "\n" + proc.stderr
        import re as _re

        mp = _re.search(r"(\d+)\s+passed", out)
        mf = _re.search(r"(\d+)\s+failed", out)
        pytest_passed = int(mp.group(1)) if mp else 0
        pytest_failed = int(mf.group(1)) if mf else (0 if pytest_ok else 1)

    s_pol, d_pol = eval_policy_schema_and_validation()
    s_drift, d_drift = eval_drift_audit_accuracy()
    s_cal, d_cal = eval_calibration_convergence_and_safety()
    s_s1, d_s1 = eval_stage1_compatibility_and_docs()

    composite = round(30.0 * s_pol + 25.0 * s_drift + 25.0 * s_cal + 20.0 * s_s1, 3)

    floor_details = {
        "pytest_100_green": pytest_ok and pytest_failed == 0 and (pytest_passed > 0 if run_pytest_gate else True),
        "policy_yaml_roundtrip_and_schema": d_pol["yaml_roundtrip_ok"] and d_pol["json_roundtrip_ok"] and d_pol["coverage_frac"] == 1.0,
        "drift_scanner_live_zero_crashes": d_drift["live_files_scanned"] >= 5,
        "calibration_clamp_and_shrink_invariants": d_cal["empirical_limits_and_clamping"]["clamp_ok"]
        and d_cal["empirical_limits_and_clamping"]["shrink_ok"]
        and d_cal["empirical_limits_and_clamping"]["nozzle_floor_ok"],
    }
    floor_pass = all(floor_details.values())

    payload = {
        "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
        "elapsed_sec": round(time.perf_counter() - t_start, 3),
        "score": composite,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "pytest": {"ok": pytest_ok, "passed": pytest_passed, "failed": pytest_failed},
        "components": {
            "policy_schema_completeness_and_validation": {"weight": 30, "raw_01": round(s_pol, 4), "pts": round(30.0 * s_pol, 3), "details": d_pol},
            "live_repo_drift_audit_accuracy": {"weight": 25, "raw_01": round(s_drift, 4), "pts": round(25.0 * s_drift, 3), "details": d_drift},
            "printback_calibration_convergence_and_safety": {"weight": 25, "raw_01": round(s_cal, 4), "pts": round(25.0 * s_cal, 3), "details": d_cal},
            "stage1_scheduler_compatibility_and_docs": {"weight": 20, "raw_01": round(s_s1, 4), "pts": round(20.0 * s_s1, 3), "details": d_s1},
        },
    }

    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    (STAGING_DIR / "benchmark_latest.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (STAGING_DIR / "live_repo_drift_report.json").write_text(
        json.dumps(d_drift["live_report"], indent=2), encoding="utf-8"
    )
    live_md = sp.audit_repo_policy_drift(REPO_ROOT, sp.load_policy()).to_markdown()
    (STAGING_DIR / "live_repo_drift_report.md").write_text(live_md, encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = run_benchmark(run_pytest_gate="--no-pytest" not in sys.argv)
    summary = {
        "score": res["score"],
        "floor_pass": res["floor_pass"],
        "floor_details": res["floor_details"],
        "pytest": res["pytest"],
        "pts": {k: v["pts"] for k, v in res["components"].items()},
    }
    print(json.dumps(summary, indent=2))
