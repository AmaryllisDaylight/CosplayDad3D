"""Pytest suite for the MakerWorld SEO engine + audit v2 plugin (seo_sprint_01_mw_scorer)."""

from __future__ import annotations

import inspect
import os
import sys
from pathlib import Path

import pytest

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]
for _p in (str(LAB_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import mw_seo_engine as eng  # noqa: E402
import seo_audit_plugin as plug  # noqa: E402
from seo_fixtures import (  # noqa: E402
    ADVERSARIAL,
    CLEAN_CONTROLS,
    CONTROL_FORBIDDEN,
    GOLD,
    generated_adversarial,
)

from cosplaydad.publishing.audit_rules_v2 import AuditReportV2  # noqa: E402


def _report(name="t"):
    return AuditReportV2(package_path=f"<test>/{name}", package_name=name, platform="makerworld")


def _run(fx):
    rep = _report(fx.get("package_name") or fx["id"])
    res = plug.run_seo_checks_v2(
        rep, title=fx["title"], tags=fx.get("tags"), description=fx.get("description"),
        is_grimdad=fx.get("is_grimdad"), has_a1_mini_profile=fx.get("has_a1_mini_profile"),
        is_ip_safe_line=fx.get("is_ip_safe_line"), package_name=fx.get("package_name", ""),
    )
    return rep, res


# ---------------------------------------------------------------------------
# Fixture-driven recall / gold
# ---------------------------------------------------------------------------

ALL_ADV = ADVERSARIAL + generated_adversarial()


def test_fixture_counts():
    assert len(ADVERSARIAL) >= 25
    assert len(ALL_ADV) >= 80
    assert {g["id"] for g in GOLD} >= {"SCAD_01", "MW_31", "MW_64", "MW_304B", "MW_502", "MW_48AL", "MW_61"}


@pytest.mark.parametrize("fx", ALL_ADV, ids=[f["id"] for f in ALL_ADV])
def test_adversarial_detected(fx):
    rep, res = _run(fx)
    got = {f.rule_id for f in rep.findings} | res.rule_ids
    for rule in fx["expect"]:
        assert rule in got, f"{fx['id']}: expected {rule}, got {sorted(got)}"
    if fx.get("expect_fail"):
        assert set(fx["expect"]) & {f.rule_id for f in rep.fails}, f"{fx['id']} must FAIL"


@pytest.mark.parametrize("fx", GOLD, ids=[g["id"] for g in GOLD])
def test_gold_zero_false_positive_fail_and_high_score(fx):
    rep, res = _run(fx)
    assert rep.fails == [], [f.rule_id for f in rep.fails]
    assert res.score_0_100 >= 85, (res.score_0_100, [f.rule_id for f in res.findings])
    rep2 = _report(fx["id"])
    res2 = plug.run_seo_checks_v2(rep2, title=fx["title"], tags=None, description=None, package_name=fx["package_name"])
    assert rep2.fails == []
    assert res2.score_0_100 >= 85


@pytest.mark.parametrize("c", CLEAN_CONTROLS, ids=[c["title"][:30] for c in CLEAN_CONTROLS])
def test_clean_controls_no_title_false_positives(c):
    sc = eng.score_title(c["title"], is_grimdad=bool(c.get("grim")))
    bad = {f.rule_id for f in sc.findings} & set(CONTROL_FORBIDDEN)
    assert not bad, (c["title"], bad)


# ---------------------------------------------------------------------------
# Title analyzer unit tests
# ---------------------------------------------------------------------------


def test_title_length_boundary():
    t50 = "A" * 0 + "Kraken Octopus Tentacle Cosplay Forearm Bracer Kit"
    assert len(t50) == 50
    assert not eng.score_title(t50).hard_fails
    assert eng.score_title(t50 + "s").hard_fails[0].rule_id == "seo_title_length"


def test_front_noun_found_and_position():
    assert eng.first_searchable_noun("Jester Mask - The Freak Circus Cosplay")[0] == "jester"
    assert eng.first_searchable_noun("Majestic Ethereal Swirling Elegance") is None


def test_known_codename_case_insensitive_and_allowlist():
    assert eng.find_codenames("helixlock spinner")
    assert not eng.find_codenames("EmberCore Holy Hand Grenade")
    assert not eng.find_codenames("GrimDad CyberBrick OpenSCAD MakerWorld")
    assert eng.find_codenames("GyroNexus Fidget")[0][2] == "camelcase_invented"


def test_codename_late_is_minor_not_lead():
    sc = eng.score_title("Fidget Spinner Toy - HelixLock Edition")
    ids = {f.rule_id for f in sc.findings}
    assert "seo_title_codename" in ids and "seo_title_codename_lead" not in ids


def test_grimdad_formula_ok():
    sc = eng.score_title("Gothic Ruin Scatter Pack 28-32mm | GrimDad", is_grimdad=True)
    assert sc.score >= 95 and not [f for f in sc.findings if f.severity in ("major", "critical")]


def test_ip_word_boundaries_no_false_hits():
    # 'ork' must not match 'work', 'gw' must not match 'gwen', 'aos' not 'chaos'
    assert eng.find_ip_hits("Workbench Gwen Chaos Theory", eng.TERRAIN_IP_REDLIST) == []
    assert "ork" in eng.find_ip_hits("Ork Barricade", eng.TERRAIN_IP_REDLIST)


def test_non_ip_safe_line_franchise_is_warn_only():
    rep = _report()
    plug.run_seo_checks_v2(rep, title="Pokemon Trainer Cosplay Belt Buckle", tags=None, description=None,
                           is_grimdad=False, package_name="MW_350_X")
    assert not rep.fails
    assert any(f.rule_id == "seo_title_ip_warn" and f.status == "WARN" for f in rep.findings)


def test_nora_leak_patterns():
    assert eng.find_nora_leaks("see VC_7 and velvet caliper")
    assert eng.find_nora_leaks("") == []
    assert eng.find_nora_leaks("Velvet ribbon calipers") == []


# ---------------------------------------------------------------------------
# Rewrite tests
# ---------------------------------------------------------------------------

REWRITE_CASES = [
    ("HelixLock 12-Fin Star Passthrough Fidget Spinner", False),
    ("FlexiWave Squishy Accordion Torus Fidget (No TPU)", False),
    ("HexaLotus 6-Layer Two-Way Spiral Cone Fidget", False),
    ("Supine Baby Book Dragon - 4-Paw Book Holder Stand", False),
    ("Topological Truss Clamp Headphone Dock", False),
    ("Triple Counter-Vortex Spire - 3-Stage Fidget Cone", False),
    ("GrimDad Gothic Ruin Scatter Pack", True),
    ("Gothic Ruin Scatter Pack by GrimDad", True),
    ("Warhammer 40k Gothic Ruin Scatter Pack 28mm | GrimDad", True),
    ("Elven Openwork Gem Filigree Cosplay Bracer With LED Channels And Strap Slots", False),
    ("EmberCore Mage Filigree Bracer (`MW_01`)", False),
    ("EPIC DRAGON MASK FOR COSPLAY!!!", False),
]


@pytest.mark.parametrize("title,grim", REWRITE_CASES, ids=[c[0][:28] for c in REWRITE_CASES])
def test_rewrite_valid_and_improves(title, grim):
    old = eng.score_title(title, is_grimdad=grim)
    new_t = eng.suggest_title_rewrite(title, is_grimdad=grim)
    new = eng.score_title(new_t, is_grimdad=grim)
    assert len(new_t) <= 50
    assert not new.hard_fails
    assert new.score >= old.score
    if old.score < 80:
        assert new.score >= old.score + 5, (title, new_t, old.score, new.score)
    if grim:
        assert new_t.endswith("| GrimDad")
    lead = {f.rule_id for f in new.findings}
    assert "seo_title_codename_lead" not in lead and "seo_title_academic_lead" not in lead


def test_rewrite_keeps_already_optimal_title():
    t = "Jester Mask - The Freak Circus Cosplay"
    assert eng.suggest_title_rewrite(t) == t


def test_rewrite_never_invents_features():
    new_t = eng.suggest_title_rewrite("HelixLock 12-Fin Star Passthrough Fidget Spinner")
    assert set(eng.detect_hooks(new_t)) <= set(eng.detect_hooks("HelixLock 12-Fin Star Passthrough Fidget Spinner"))


def test_rewrite_preserves_phrase_level_repeats():
    # 'Book Holder Stand' is a searchable phrase even though 'Book' appears earlier
    new_t = eng.suggest_title_rewrite("Supine Baby Book Dragon - 4-Paw Book Holder Stand")
    assert "Book Holder" in new_t and not new_t.lower().startswith("supine")


def test_ip_overlapping_tokens_reported():
    hits = eng.find_ip_hits("Warhammer 40k ruins", eng.TERRAIN_IP_REDLIST)
    assert "warhammer 40k" in hits and "40k" in hits


# ---------------------------------------------------------------------------
# Tags
# ---------------------------------------------------------------------------


def test_tag_classification_slots():
    assert eng.classify_tag("grimdad")["primary"] == "brand"
    assert eng.classify_tag("3d print")["primary"] == "waste"
    assert "feature_filter" in eng.classify_tag("print in place")["credits"]
    assert "feature_filter" in eng.classify_tag("printinplace")["credits"]
    assert "buyer_intent" in eng.classify_tag("christmas gift")["credits"]
    assert "core" in eng.classify_tag("cosplay bracer")["credits"]


def test_near_duplicate_clusters():
    cl = eng.find_near_duplicates(["fidget", "fidget toy", "fidget spinner", "desk toy"])
    assert any(set(c) >= {"fidget", "fidget toy", "fidget spinner"} for c in cl)
    assert eng.find_near_duplicates(["cosplay bracer", "bracer cosplay"])
    assert eng.find_near_duplicates(["wearable mask", "theatrical mask"])
    # strong distinct long-tail phrases are NOT duplicates
    assert not eng.find_near_duplicates(["tabletop terrain", "scatter terrain", "28mm terrain", "grimdark terrain"])
    assert not eng.find_near_duplicates(["28mm terrain", "32mm terrain"])


def test_suggest_tags_ten_unique_truthful():
    tags = ["cosplay bracer", "bracer cosplay", "3d print", "pla", "stl", "cosplaydad3d", "kraken"]
    out = eng.suggest_tags(tags, title="Kraken Octopus Tentacle Cosplay Bracer", description="Kraken bracer.")
    assert len(out) == 10 and len(set(out)) == 10
    assert not set(out) & eng.WASTE_TAGS
    assert "cosplaydad3d" not in out
    assert "print in place" not in out and "no supports" not in out  # never invent features
    sc = eng.score_tags(out, title="Kraken Octopus Tentacle Cosplay Bracer")
    assert not sc.hard_fails


def test_suggest_tags_grimdad_has_brand():
    out = eng.suggest_tags(["scatter terrain", "terrain", "warhammer"], title="Gothic Ruin Scatter 28mm | GrimDad",
                           is_grimdad=True, description="support free gothic ruin, 28mm")
    assert "grimdad" in out and "warhammer" not in out and len(out) == 10
    assert not eng.score_tags(out, title="Gothic Ruin Scatter 28mm | GrimDad", is_grimdad=True).hard_fails


def test_tags_none_is_skipped_not_failed():
    sc = eng.score_tags(None)
    assert sc.details.get("skipped") and not sc.hard_fails


# ---------------------------------------------------------------------------
# Listing / plugin contract
# ---------------------------------------------------------------------------


def test_listing_result_shape():
    g = GOLD[4]
    res = eng.score_listing_seo(g["title"], g["tags"], g["description"], has_a1_mini_profile=True,
                                package_name=g["package_name"])
    d = res.to_dict()
    for k in ("score_0_100", "grade", "findings", "suggested_title", "suggested_tags"):
        assert k in d
    assert res.details["is_grimdad"] is True


def test_plugin_signature_matches_spec():
    params = set(inspect.signature(plug.run_seo_checks_v2).parameters)
    assert {"report", "title", "tags", "description", "is_grimdad", "has_a1_mini_profile",
            "is_ip_safe_line", "package_name"} <= params


def test_plugin_status_contract_and_serializers():
    rep = _report("contract")
    plug.run_seo_checks_v2(rep, title="HelixLock 12-Fin Star Passthrough Fidget Spinner",
                           tags=["fidget", "fidget toy", "fidget spinner", "3d print", "pla", "stl", "desk toy",
                                 "print in place", "gift", "toy"],
                           description="Fidget spinner.", is_grimdad=False, has_a1_mini_profile=False,
                           is_ip_safe_line=False, package_name="MW_201_X")
    assert {f.status for f in rep.findings} <= {"PASS", "WARN", "FAIL"}
    assert rep.fails == []  # only optimization hints -> WARN
    assert "seo" in rep.metrics and rep.metrics["seo"]["suggested_title"]
    assert rep.to_legacy_report() is not None
    assert "seo_" in rep.to_markdown()
    assert rep.to_dict()["verdict"] == "READY"


def test_plugin_fail_set_is_restricted():
    allowed = plug._HARD_FAIL_RULES
    for fx in ALL_ADV + GOLD:
        rep, _ = _run(fx)
        assert {f.rule_id for f in rep.fails} <= allowed


def test_extract_listing_fields():
    txt = ("# X\n- **Tags (10/10)**: `a, b, c`\n## Title Options\n- **Primary [46/50 chars]**: `Industrial Pipes & Drums`\n"
           "## Overview\nA 10-piece pack.\n## Key Features\n- x\n")
    f = plug.extract_listing_fields(txt)
    assert f["title"] == "Industrial Pipes & Drums" and f["tags"] == ["a", "b", "c"]
    assert f["description"].startswith("A 10-piece")


def test_package_runner_missing_listing(tmp_path):
    rep = _report()
    assert plug.run_seo_checks_from_package(rep, tmp_path) is None
    assert rep.findings[-1].status == "WARN"


def test_package_runner_on_tmp_package(tmp_path):
    pkg = tmp_path / "MW_599_Test_Pack"
    (pkg / "MakerWorld_Ready").mkdir(parents=True)
    (pkg / "MakerWorld_Ready" / "MW_599_A1_Mini_Plates.3mf").write_bytes(b"")
    (pkg / "MODEL_LISTING.md").write_text(
        "- **Tags (10/10)**: `" + ", ".join(GOLD[4]["tags"]) + "`\n- **Primary [40/50]**: `Pipes & Drums Scatter Pack 28mm | GrimDad`\n"
        "## Overview\n" + GOLD[4]["description"] + "\n", encoding="utf-8")
    rep = _report(pkg.name)
    res = plug.run_seo_checks_from_package(rep, pkg)
    assert res is not None and res.details["is_grimdad"] and rep.fails == []
    assert plug.detect_a1_mini_profile(pkg) is True


def test_runtime_budget():
    import time

    t0 = time.perf_counter()
    for fx in GOLD * 10:
        _run(fx)
    per_ms = (time.perf_counter() - t0) * 1000 / (len(GOLD) * 10)
    assert per_ms < 25.0


# ---------------------------------------------------------------------------
# Live catalog sweep (read-only; skipped when Drive is not mounted)
# ---------------------------------------------------------------------------


def _drive_root():
    try:
        from cosplaydad.config import find_drive_root

        p = Path(find_drive_root())
        return p if (p / "catalog_master.json").is_file() else None
    except Exception:
        return None


@pytest.mark.skipif(_drive_root() is None, reason="Google Drive not mounted")
def test_live_sweep_read_only_and_separates():
    import benchmark_mw_seo as bm

    res = bm.bench_live(_drive_root(), write_outputs=False)
    assert res["drive_unchanged"] is True
    assert res["count"] >= 60
    assert res["auc_gold_vs_weak"] >= 0.9
    assert res["rewrite_validity_rate"] >= 0.9
    # No live title should hard-FAIL purely on title (all live titles are <=50 chars)
    assert all(len(r["title"]) <= 50 for r in res["rows"]) or res["live_title_fail_rows"]


def test_staging_guard_refuses_drive_writes():
    import benchmark_mw_seo as bm

    with pytest.raises(PermissionError):
        bm._safe_out(Path(os.environ.get("SystemDrive", "C:") + "/not_staging/x.json"))
