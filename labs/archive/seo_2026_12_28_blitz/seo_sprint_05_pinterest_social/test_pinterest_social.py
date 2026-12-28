#!/usr/bin/env python3
"""
Verification Suite for `seo_sprint_05_pinterest_social` (`test_pinterest_social.py`)
====================================================================================
Enforces all hard floor gates:
  - Exactly 12 pins generated at exact `1000 x 1500` px (RGB / sRGB) from real photos
  - Automated optical QA pass (WCAG text contrast >= 7.0:1, 120px thumbnail sharpness,
    zero edge clipping, GrimDad 7-9% ice-blue lockup + 0 warm/orange brand pixels)
  - Valid 8-column `pinterest_upload_pack.csv` with verified live URLs & canonical UTM params
  - Direct-Web-Only enforcement (`MW_312` -> `cosplaydad3d.web.app/rina/`, never MakerWorld)
  - `MW_311A` -> `/rei/`, `MW_311B` -> `/asuka/`
  - Zero banned IP tokens (strict GrimDad red-list on GrimDad items & Reddit playbook)
  - Zero VelvetCaliper / Nora firewall leaks anywhere
  - Zero personal name leaks anywhere
  - Zero designer-speak clichés in copy/playbooks
  - Complete 5-board Pinterest Launch Kit (6-day cadence) + 5-subreddit Reddit SEO Playbook
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from PIL import Image

SPRINT_DIR = Path(__file__).resolve().parent
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\seo_sprint_05_pinterest_social")
if str(SPRINT_DIR) not in sys.path:
    sys.path.insert(0, str(SPRINT_DIR))

from pin_catalog import (
    PINTEREST_BOARDS,
    find_designer_speak_violations,
    find_firewall_violations,
    find_ip_violations,
    find_privacy_violations,
    get_pin_specs,
    load_live_makerworld_links,
    resolve_base_url,
    resolve_hero_photo,
)
from pinterest_pin_factory import PIN_H, PIN_W
from social_seo_copygen import CSV_COLUMNS, REQUIRED_SUBREDDITS, validate_copy_and_outputs


@pytest.fixture(scope="module")
def specs():
    return get_pin_specs()


@pytest.fixture(scope="module")
def latest_benchmark():
    files = sorted(STAGING_DIR.glob("benchmark_R*.json"))
    assert files, f"No benchmark_R*.json found in {STAGING_DIR} — run benchmark_pins.py first!"
    return json.loads(files[-1].read_text(encoding="utf-8"))


def test_exactly_12_evergreen_specs_and_unique_ids(specs):
    assert len(specs) == 12
    assert len({s.pin_id for s in specs}) == 12
    assert len({s.model_code for s in specs}) == 12
    assert len({s.image_filename for s in specs}) == 12
    assert len({s.utm_campaign for s in specs}) == 12


def test_all_12_source_photos_exist_and_are_readonly_assets(specs):
    for spec in specs:
        p = resolve_hero_photo(spec)
        assert p.is_file(), f"Missing hero photo for {spec.model_code}: {p}"
        with Image.open(p) as im:
            assert im.width >= 1000 and im.height >= 900, f"Low-res source for {spec.model_code}: {im.size}"


def test_all_12_pins_exist_at_exact_1000x1500_srgb(specs):
    pins_dir = STAGING_DIR / "pins"
    for spec in specs:
        p = pins_dir / spec.image_filename
        assert p.is_file(), f"Missing generated pin: {p}"
        assert p.stat().st_size >= 60_000, f"Pin too small/corrupt: {p}"
        with Image.open(p) as im:
            assert im.size == (PIN_W, PIN_H), f"{spec.model_code}: expected 1000x1500, got {im.size}"
            assert im.mode == "RGB", f"{spec.model_code}: expected RGB sRGB, got {im.mode}"


def test_optical_qa_passes_for_all_12_pins(latest_benchmark):
    audits = latest_benchmark["pin_audits"]
    assert len(audits) == 12
    for a in audits:
        code = a["model_code"]
        assert a["exact_size_ok"], f"{code}: exact_size_ok failed"
        assert a["contrast_pass"], f"{code}: text contrast failed ({a['min_text_contrast_ratio']}:1 < 7.0:1)"
        assert a["thumb120_pass"], f"{code}: 120px thumb failed (sharp={a['thumb120_sharpness']}, rms={a['thumb120_rms_contrast']})"
        assert a["framing_pass"], f"{code}: framing failed (hero_h={a['hero_height_frac']}, clipped={a['hero_clipped_edges']})"
        assert a["brand_pass"], f"{code}: brand audit failed ({a['notes']})"


def test_grimdad_pins_have_approved_lockup_and_zero_orange_brand_pixels(latest_benchmark):
    gd = [a for a in latest_benchmark["pin_audits"] if a["model_code"] in ("MW_502", "SCAD_01")]
    assert len(gd) == 2
    for a in gd:
        assert a["grimdad_lockup_frac"] is not None
        assert 0.070 <= a["grimdad_lockup_frac"] <= 0.090, f"{a['model_code']}: lockup frac {a['grimdad_lockup_frac']} out of 7-9% spec"
        assert a["grimdad_orange_pixels"] == 0, f"{a['model_code']}: found {a['grimdad_orange_pixels']} warm/orange pixels in GrimDad brand regions!"


def test_contact_sheet_exists_and_is_compact_1600px(latest_benchmark):
    sheet = Path(latest_benchmark["contact_sheet"])
    assert sheet.is_file(), f"Missing contact sheet: {sheet}"
    with Image.open(sheet) as im:
        assert im.width == 1600, f"Expected 1600px wide contact sheet, got {im.width}px"
        assert im.mode == "RGB"


def test_csv_schema_live_urls_and_utm_tracking(specs):
    csv_path = STAGING_DIR / "pinterest_upload_pack.csv"
    assert csv_path.is_file()
    live_links = load_live_makerworld_links()

    with open(csv_path, "r", encoding="utf-8", newline="") as fp:
        reader = csv.DictReader(fp)
        assert reader.fieldnames == CSV_COLUMNS
        rows = list(reader)

    assert len(rows) == 12
    spec_by_code = {s.model_code: s for s in specs}

    for r in rows:
        code = r["model_code"]
        spec = spec_by_code[code]
        assert r["pin_id"] == spec.pin_id
        assert r["board_name"] in PINTEREST_BOARDS
        assert r["image_filename"] == spec.image_filename
        assert (STAGING_DIR / "pins" / r["image_filename"]).is_file()
        assert 20 <= len(r["pin_title"]) <= 100, f"{code}: pin_title len {len(r['pin_title'])} > 100"
        assert 180 <= len(r["pin_description"]) <= 500, f"{code}: pin_description len {len(r['pin_description'])} > 500 Pinterest cap"
        assert 60 <= len(r["alt_text"]) <= 500, f"{code}: alt_text len {len(r['alt_text'])} > 500"

        url = r["destination_url_with_utm"]
        parsed = urlparse(url)
        qs = parse_qs(parsed.query)
        assert parsed.scheme == "https"
        assert qs.get("utm_source") == ["pinterest"]
        assert qs.get("utm_medium") == ["pin"]
        assert qs.get("utm_campaign") == [spec.utm_campaign]

        base = url.split("?")[0]
        expected = resolve_base_url(spec, live_links=live_links)
        assert base == expected, f"{code}: URL mismatch {base!r} != {expected!r}"

        # Explicit Direct-Web destination checks from mission spec
        if code == "MW_311A":
            assert base == "https://cosplaydad3d.web.app/rei/"
        elif code == "MW_311B":
            assert base == "https://cosplaydad3d.web.app/asuka/"
        elif code == "MW_312":
            assert base == "https://cosplaydad3d.web.app/rina/"
            assert "makerworld" not in r["pin_description"].lower()
            assert "makerworld" not in r["pin_title"].lower()


def test_zero_ip_firewall_privacy_and_designer_speak_leaks(specs):
    csv_path = STAGING_DIR / "pinterest_upload_pack.csv"
    kit_path = STAGING_DIR / "PINTEREST_LAUNCH_KIT.md"
    red_path = STAGING_DIR / "REDDIT_GOOGLE_SEO_PLAYBOOK.md"
    assert kit_path.is_file() and red_path.is_file()

    rep = validate_copy_and_outputs(specs, csv_path, kit_path, red_path)
    assert rep.ip_violations == [], f"IP violations: {rep.ip_violations}"
    assert rep.firewall_violations == [], f"VelvetCaliper firewall leaks: {rep.firewall_violations}"
    assert rep.privacy_violations == [], f"Personal name leaks: {rep.privacy_violations}"
    assert rep.designer_speak_violations == [], f"Designer-speak leaks: {rep.designer_speak_violations}"
    assert rep.floor_pass is True


def test_all_5_boards_and_5_subreddits_and_6day_cadence():
    kit_txt = (STAGING_DIR / "PINTEREST_LAUNCH_KIT.md").read_text(encoding="utf-8")
    red_txt = (STAGING_DIR / "REDDIT_GOOGLE_SEO_PLAYBOOK.md").read_text(encoding="utf-8")

    for board in PINTEREST_BOARDS:
        assert board in kit_txt, f"Missing board in Launch Kit: {board}"
    for day in range(1, 7):
        assert f"Day {day}" in kit_txt, f"Missing Day {day} in 6-day cadence"

    for sub in REQUIRED_SUBREDDITS:
        assert sub in red_txt, f"Missing subreddit in Reddit Playbook: {sub}"
    assert "MakerWorld Exclusive" in kit_txt and "OFF" in kit_txt
    assert "14-day" in red_txt


def test_grimdad_titles_follow_brand_architecture():
    csv_path = STAGING_DIR / "pinterest_upload_pack.csv"
    with open(csv_path, "r", encoding="utf-8", newline="") as fp:
        rows = list(csv.DictReader(fp))
    for r in rows:
        if r["model_code"] in ("MW_502", "SCAD_01"):
            assert "| GrimDad" in r["pin_title"], f"{r['model_code']}: GrimDad title missing '| GrimDad'"
            assert "#grimdad" in r["pin_description"].lower()
            assert find_ip_violations(r["pin_title"] + " " + r["pin_description"], strict_grimdad=True) == []
