#!/usr/bin/env python3
"""Pytest verification suite for AutoLab `domain="media"` (`media_cover_autolab.py`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Tuple

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFilter

from cosplaydad.labs.autolab.ferrari_verifiers import DomainVerifierRegistry
from cosplaydad.media.cover_style_engine import load_din
from cosplaydad.media.grimdad_lockup import apply_grimdad_cover_lockup, default_wordmark_png_path

from labs.active.fb_s2_c1_media_cover_autolab.media_cover_autolab import (
    APP_CANVAS_SIZE,
    REEL_CANVAS_SIZE,
    VARIANT_STYLES,
    WEB_CANVAS_SIZE,
    MediaCoverBrief,
    AutoLabMediaSession,
    extract_studio_hero,
    generate_cover_variants,
    generate_reel_hook_variants,
    media_cover_cli,
    register_media_domain,
    relative_luminance_rgb,
    run_cover_tournament,
    score_cover_candidate,
    score_reel_hook_candidate,
    wcag_contrast_ratio,
)

DRIVE_MW501_DIR = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_501_Wilds_And_Trench_10pc_Scatter_Pack\07_Real_Print_Photos"
)
DRIVE_MW304B_HERO = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\07_Real_Print_Photos\01_EmberStage_HERO_0deg_painted_sculpted_3_4_4x3_2400x1800.jpg"
)
DRIVE_MW94_HERO = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_94_Kinetic_Blooming_Lotus_Tea_Lamp\MakerWorld_Ready\03_RealLife_1_OpenBloom_Studio_4x3.jpg"
)


def _make_studio_prop_photo(path: Path, size: Tuple[int, int] = (1600, 1200), prop_box: Tuple[int, int, int, int] = (460, 180, 1140, 1020)) -> Path:
    im = Image.new("RGB", size, (8, 10, 14))
    d = ImageDraw.Draw(im)
    # Simulated grey felt turntable underneath prop (must be excluded from hero bbox!)
    d.ellipse([160, 760, 1440, 1180], fill=(64, 66, 68))
    x0, y0, x1, y1 = prop_box
    d.rounded_rectangle([x0, y0, x1, y1], radius=70, fill=(224, 218, 208), outline=(170, 162, 152), width=6)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    for r in range(50, min(x1 - x0, y1 - y0) // 2 - 20, 55):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(85, 95, 110), width=10)
    im.save(path, "JPEG", quality=92)
    return path


def test_wcag_relative_luminance_and_ratio_math():
    white = float(relative_luminance_rgb(np.array([255, 255, 255])))
    black = float(relative_luminance_rgb(np.array([0, 0, 0])))
    assert pytest.approx(white, abs=1e-4) == 1.0
    assert pytest.approx(black, abs=1e-4) == 0.0
    assert pytest.approx(wcag_contrast_ratio(white, black), abs=0.05) == 21.0
    # Dark gray on near-black must be < 3:1
    dg = float(relative_luminance_rgb(np.array([42, 46, 52])))
    nb = float(relative_luminance_rgb(np.array([12, 16, 22])))
    assert wcag_contrast_ratio(dg, nb) < 3.0


def test_turntable_aware_hero_extraction_excludes_grey_felt(tmp_path: Path):
    src = _make_studio_prop_photo(tmp_path / "prop.jpg")
    hero = extract_studio_hero(src, suppress_turntable=True)
    x0, y0, x1, y1 = hero.hero_bbox
    # True prop is (460, 180, 1140, 1020); felt turntable extends to x=160..1440, y=1180
    assert abs(x0 - 460) <= 25
    assert abs(x1 - 1140) <= 25
    assert abs(y0 - 180) <= 25
    assert abs(y1 - 1020) <= 25


def test_generate_and_score_3_distinct_cosplaydad_variants(tmp_path: Path):
    src = _make_studio_prop_photo(tmp_path / "hero.jpg")
    brief = MediaCoverBrief(
        model_id="MW_TEST_PROP",
        title_text="ARCANE RELIC MASK",
        badge_text="COSPLAY WEARABLE",
        sub_text="ADULT SCALE • 1-PLATE PRINT",
        hero_photo=src,
        category="cosplay_props",
        brand="cosplaydad",
        callout_pills=["NO SUPPORTS", "1-PLATE P2S"],
    )
    res = run_cover_tournament(brief, tmp_path / "tourney", include_reel_hooks=True)
    assert res.status == "WINNER_SELECTED"
    assert res.winner_variant in VARIANT_STYLES
    assert res.diversity_metrics["structurally_distinct"] is True
    assert Path(res.blind_sheet_path).is_file()
    assert Path(res.scored_audit_sheet_path).is_file()
    assert Path(res.report_json_path).is_file()
    # Proof sheet compact <= 1600px wide
    assert Image.open(res.blind_sheet_path).width <= 1600
    assert Image.open(res.scored_audit_sheet_path).width <= 1600
    # Winning covers exact dimensions, 75-85% hero height, >= 7:1 WCAG, 0% overlap
    w_sc = res.scores_by_variant[res.winner_variant]["web"]
    a_sc = res.scores_by_variant[res.winner_variant]["app"]
    assert tuple(w_sc["canvas_size"]) == WEB_CANVAS_SIZE
    assert tuple(a_sc["canvas_size"]) == APP_CANVAS_SIZE
    assert 0.745 <= w_sc["hero_height_frac"] <= 0.855
    assert 0.745 <= a_sc["hero_height_frac"] <= 0.855
    assert w_sc["headline_wcag_ratio"] >= 7.0
    assert a_sc["headline_wcag_ratio"] >= 7.0
    assert w_sc["text_hero_overlap_pct"] <= 1.0
    assert a_sc["text_hero_overlap_pct"] <= 1.0
    # Reel hooks passed + compact <=1600px reel contact sheet created
    assert res.reel_hook_summary is not None
    assert res.reel_hook_summary["all_passed"] is True
    assert Path(res.reel_hook_summary["sheet_path"]).is_file()
    assert Image.open(res.reel_hook_summary["sheet_path"]).width <= 1600


@pytest.mark.skipif(not default_wordmark_png_path().is_file(), reason="GrimDad wordmark PNG not available")
def test_grimdad_brand_blue_only_and_8_8_lockup(tmp_path: Path):
    src = _make_studio_prop_photo(tmp_path / "terrain.jpg", prop_box=(280, 200, 1320, 1020))
    brief = MediaCoverBrief(
        model_id="MW_599_TEST",
        title_text="TRENCH SCATTER PACK",
        badge_text="10PC TABLETOP SET",
        sub_text="28-32MM • SUPPORT FREE",
        hero_photo=src,
        brand="grimdad",
        callout_pills=["10 PIECES", "SUPPORT FREE"],
    )
    res = run_cover_tournament(brief, tmp_path / "gd_tourney")
    assert res.status == "WINNER_SELECTED"
    wv = res.winner_variant
    assert wv is not None
    for role in ("web", "app"):
        sc = res.scores_by_variant[wv][role]
        assert sc["floor_pass"] is True
        assert sc["brand_rules_ok"] is True
        assert sc["grimdad_orange_pct"] <= 0.35
        assert 0.068 <= sc["grimdad_lockup_height_frac"] <= 0.095


def test_adversarial_traps_fail_closed(tmp_path: Path):
    f_big = load_din(120, 700, 84)
    f_sub = load_din(48, 700, 86)

    # 1. Wrong size
    im_ws = Image.new("RGB", (1200, 900), (10, 14, 22))
    rep_ws = score_cover_candidate(im_ws, canvas_role="web_4x3", brand="cosplaydad")
    assert rep_ws.floor_pass is False
    assert rep_ws.dimensions_ok is False

    # 2. Clipped hero
    im_clip = Image.new("RGB", WEB_CANVAS_SIZE, (10, 14, 22))
    ImageDraw.Draw(im_clip).rectangle([1200, 0, 2400, 1500], fill=(220, 224, 230))
    ImageDraw.Draw(im_clip).text((80, 600), "CLIPPED", font=f_big, fill=(252, 254, 255))
    rep_clip = score_cover_candidate(im_clip, canvas_role="web_4x3", brand="cosplaydad", text_bboxes_hint={"headline": (80, 595, 620, 725)})
    assert rep_clip.floor_pass is False
    assert rep_clip.edge_clipped is True

    # 3. Low-contrast text (ZERO HINT!)
    im_lc = Image.new("RGB", WEB_CANVAS_SIZE, (10, 14, 22))
    ImageDraw.Draw(im_lc).rounded_rectangle([1050, 180, 2250, 1620], radius=50, fill=(220, 224, 230))
    ImageDraw.Draw(im_lc).text((80, 520), "GHOST TEXT", font=f_big, fill=(44, 50, 62))
    rep_lc = score_cover_candidate(im_lc, canvas_role="web_4x3", brand="cosplaydad")
    assert rep_lc.floor_pass is False
    assert rep_lc.wcag_ok is False

    # 4. Overlapping title directly over hero (ZERO HINT!)
    im_ov = Image.new("RGB", WEB_CANVAS_SIZE, (10, 14, 22))
    ImageDraw.Draw(im_ov).rounded_rectangle([550, 180, 1850, 1620], radius=50, fill=(220, 224, 230))
    ImageDraw.Draw(im_ov).text((700, 720), "OVERLAP TITLE", font=f_big, fill=(10, 12, 16))
    rep_ov = score_cover_candidate(im_ov, canvas_role="web_4x3", brand="cosplaydad")
    assert rep_ov.floor_pass is False
    assert rep_ov.text_overlap_ok is False

    # 5. GrimDad orange badge violation (ZERO HINT!)
    if default_wordmark_png_path().is_file():
        im_org = Image.new("RGB", WEB_CANVAS_SIZE, (8, 12, 20))
        d = ImageDraw.Draw(im_org)
        d.rounded_rectangle([980, 120, 2240, 1520], radius=50, fill=(215, 220, 225))
        d.rounded_rectangle([80, 240, 540, 325], radius=40, fill=(245, 115, 16))
        d.text((115, 258), "ORANGE", font=f_sub, fill=(12, 6, 2))
        d.text((80, 420), "GRIMDAD", font=f_big, fill=(252, 254, 255))
        im_org, _ = apply_grimdad_cover_lockup(im_org, lockup_height_frac=0.088)
        rep_org = score_cover_candidate(im_org, canvas_role="web_4x3", brand="grimdad")
        assert rep_org.floor_pass is False
        assert rep_org.brand_rules_ok is False
        assert rep_org.grimdad_orange_pct > 0.35

    # 6. VelvetCaliper firewall leak
    im_fw = Image.new("RGB", WEB_CANVAS_SIZE, (10, 14, 22))
    ImageDraw.Draw(im_fw).rounded_rectangle([1050, 180, 2250, 1620], radius=50, fill=(220, 224, 230))
    ImageDraw.Draw(im_fw).text((80, 520), "TITLE", font=f_big, fill=(252, 254, 255))
    rep_fw = score_cover_candidate(im_fw, canvas_role="web_4x3", brand="cosplaydad", hero_bbox_hint=(1050, 180, 2250, 1620), text_bboxes_hint={"headline": (80, 515, 520, 645)}, metadata_text="VelvetCaliper MW_102")
    assert rep_fw.floor_pass is False
    assert rep_fw.firewall_ok is False


def test_blind_judge_qa_fail_closed_and_autolab_registry(tmp_path: Path):
    src = _make_studio_prop_photo(tmp_path / "hero2.jpg")
    brief = MediaCoverBrief(
        model_id="MW_TEST_REG",
        title_text="SOLAR CROWN",
        badge_text="COSPLAY PROP",
        sub_text="SUPPORT FREE • 1-PLATE",
        hero_photo=src,
        category="ornaments",
        brand="cosplaydad",
    )
    res = run_cover_tournament(brief, tmp_path / "reg_t", blind_judge_verdict={"winner": "OPTION B"})
    assert res.status == "WINNER_SELECTED"
    assert res.winner_variant == res.blind_mapping["B"]

    # Register domain="media" on DomainVerifierRegistry and verify!
    reg = DomainVerifierRegistry()
    register_media_domain(reg)
    assert "media" in reg.domains
    suite = reg.verify("media", res, run_slicer=False)
    assert suite.qa_pass is True
    assert suite.ferrari_score >= 80.0

    # Also verify AutoLabMediaSession monotonic champion & append-only ledger
    sess = AutoLabMediaSession(tmp_path / "media_session", asset_id="MW_TEST_REG")
    r_out = sess.run_round("R0", brief, include_reel_hooks=True)
    assert r_out["decision"] == "KEEP"
    champ = sess.get_champion()
    assert champ is not None
    assert Path(champ["champion_web"]).is_file()
    assert Path(champ["champion_app"]).is_file()
    assert sess.ledger_path.is_file()


@pytest.mark.skipif(not default_wordmark_png_path().is_file(), reason="GrimDad wordmark PNG not available")
def test_grimdad_oversized_lockup_rejected_zerohint():
    im = Image.new("RGB", WEB_CANVAS_SIZE, (8, 12, 20))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1040, 80, 2260, 1440], radius=50, fill=(215, 220, 225))
    d.text((80, 400), "HUGE LOCKUP", font=load_din(120, 700, 84), fill=(250, 253, 255))
    wm = Image.open(default_wordmark_png_path()).convert("RGBA")
    big_h = int(1800 * 0.135)
    big_w = int(big_h * wm.width / float(wm.height))
    im_rgba = im.convert("RGBA")
    im_rgba.alpha_composite(wm.resize((big_w, big_h), Image.Resampling.LANCZOS), (55, 1800 - 36 - big_h))
    rep = score_cover_candidate(im_rgba.convert("RGB"), canvas_role="web_4x3", brand="grimdad")
    assert rep.floor_pass is False
    assert rep.grimdad_lockup_ok is False
    assert rep.grimdad_lockup_height_frac > 0.098


def test_cli_and_fail_closed_firewall_block_in_tournament(tmp_path: Path):
    src = _make_studio_prop_photo(tmp_path / "cli_hero.jpg")
    rc = media_cover_cli([
        "--model-id", "MW_CLI_OK",
        "--title", "FORGED CROWN",
        "--photo", str(src),
        "--out-dir", str(tmp_path / "cli_out"),
        "--reel-hooks",
    ])
    assert rc == 0
    assert (tmp_path / "cli_out" / "tournament_report.json").is_file()
    assert (tmp_path / "cli_out" / "WINNER_01_Cover_Web_4x3_2400x1800.jpg").is_file()

    # Firewalled VelvetCaliper metadata MUST force tournament to fail closed (BLOCKED, rc=1)!
    rc_bad = media_cover_cli([
        "--model-id", "MW_105_VELVETCALIPER",
        "--title", "VELVETCALIPER ACCESSORY",
        "--photo", str(src),
        "--out-dir", str(tmp_path / "cli_blocked"),
    ])
    assert rc_bad == 1
    rep = json.loads((tmp_path / "cli_blocked" / "tournament_report.json").read_text(encoding="utf-8"))
    assert rep["status"] == "BLOCKED"
    assert rep["winner_variant"] is None


@pytest.mark.skipif(not (DRIVE_MW501_DIR.is_dir() and DRIVE_MW304B_HERO.is_file() and DRIVE_MW94_HERO.is_file()), reason="Drive benchmarks unavailable")
def test_real_drive_3model_benchmarks_pass_all_floor_gates(tmp_path: Path):
    briefs = [
        MediaCoverBrief(
            model_id="MW_501",
            title_text="WILDS & TRENCH SCATTER",
            badge_text="10PC TABLETOP PACK",
            sub_text="28-32MM • SUPPORT FREE",
            hero_photo=DRIVE_MW501_DIR,
            brand="grimdad",
            callout_pills=["10 PIECES", "SUPPORT FREE"],
        ),
        MediaCoverBrief(
            model_id="MW_304B",
            title_text="HORNED JESTER MASK",
            badge_text="COSPLAY WEARABLE",
            sub_text="ADULT SCALE • 1-PLATE PRINT",
            hero_photo=DRIVE_MW304B_HERO,
            category="cosplay_props",
            brand="cosplaydad",
            callout_pills=["ADULT FIT", "1-PLATE P2S"],
        ),
        MediaCoverBrief(
            model_id="MW_94",
            title_text="BLOOMING LOTUS LAMP",
            badge_text="KINETIC CLOCKWORK",
            sub_text="TWIST-TO-BLOOM • NO SCREWS",
            hero_photo=DRIVE_MW94_HERO,
            category="lamps_led",
            brand="cosplaydad",
            callout_pills=["NO SCREWS", "LED TEA LIGHT"],
        ),
    ]
    for b in briefs:
        res = run_cover_tournament(b, tmp_path / b.model_id)
        assert res.status == "WINNER_SELECTED", f"{b.model_id} blocked: {res.winner_rationale}"
        wv = res.winner_variant
        assert wv is not None
        for role in ("web", "app"):
            sc = res.scores_by_variant[wv][role]
            assert sc["floor_pass"] is True, f"{b.model_id} {role} failed: {sc['failures']}"
            assert 0.745 <= sc["hero_height_frac"] <= 0.855
            assert sc["headline_wcag_ratio"] >= 7.0
            assert sc["text_hero_overlap_pct"] <= 1.0
