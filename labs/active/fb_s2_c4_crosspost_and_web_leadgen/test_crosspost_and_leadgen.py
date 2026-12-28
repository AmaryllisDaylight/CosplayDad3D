"""
Pytest Suite for ForgeBlitz Stage 2 Sprint `fb_s2_c4_crosspost_and_web_leadgen`.
Validates:
  1. Real staged Printables & Thangs cross-post compilation for MW_64, MW_501, MW_304B.
  2. Zero MakerWorld jargon, zero personal-name leaks, zero VelvetCaliper/IP leaks.
  3. Adversarial hard-blocking of VelvetCaliper, MW_100-117, SHELVED/WITHDRAWN/PRIVATE_GIFT,
     and GrimDad 3rd-party tabletop IP (GW, Warhammer, 40k, OPR, Trench Crusade, MORK BORG, D&D).
  4. Drop Alert HTML/JS WCAG accessibility, zero-cookie/zero-localStorage-PII, `node --check`,
     Node.js behavioral execution, and UTM round-trip with `pwa_public/analytics.js`.
  5. Firestore security rules validation (write-only public create, forbidden public read/list/mutate)
     + CSV/JSON subscriber export with deduplication and Excel formula-injection protection.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]
STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "fb_s2_c4_crosspost_and_web_leadgen"
DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
MODELS_DIR = DRIVE_ROOT / "04_MakerWorld_Models"

if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import crosspost_packager as cp
import web_leadgen_blueprint as wlb


# ---------------------------------------------------------------------------
# 1. Cross-Post Packager on 3 Real Drive Models (Drive READ-ONLY)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "folder,expected_stls,is_grimdad",
    [
        ("MW_64_Dragon_Shield_Door_Knocker", 7, False),
        ("MW_501_Wilds_And_Trench_10pc_Scatter_Pack", 10, True),
        ("MW_304B_Jester_Mask_Only", 2, False),
    ],
)
def test_crosspost_real_drive_models(tmp_path: Path, folder: str, expected_stls: int, is_grimdad: bool) -> None:
    mdir = MODELS_DIR / folder
    assert mdir.is_dir(), f"Expected read-only Drive model dir: {mdir}"

    res = cp.package_model_for_crosspost(
        mdir,
        tmp_path,
        drive_root=DRIVE_ROOT,
        copy_photos=True,
    )
    assert res.is_grimdad is is_grimdad
    assert res.code in ("MW_64", "MW_501", "MW_304B")
    assert res.stl_count == expected_stls
    assert res.leaks_found == [], f"Unexpected leaks: {res.leaks_found}"
    assert res.bom_rows >= 2
    assert len(res.thangs_title) <= 80

    p_dir = Path(res.printables_dir)
    t_dir = Path(res.thangs_dir)
    for d in (p_dir, t_dir):
        assert (d / "DESCRIPTION.md").is_file()
        assert (d / "METADATA.json").is_file()
        assert (d / "STL_MANIFEST.json").is_file()
        assert (d / "UPLOAD_CHECKLIST.md").is_file()

    p_meta = json.loads((p_dir / "METADATA.json").read_text(encoding="utf-8"))
    t_meta = json.loads((t_dir / "METADATA.json").read_text(encoding="utf-8"))
    stl_man = json.loads((p_dir / "STL_MANIFEST.json").read_text(encoding="utf-8"))

    # No raw v1 static meshes
    assert not any(f["filename"].lower().endswith("_v1.stl") for f in stl_man["files"])
    assert stl_man["all_binary_stl"] is True
    assert stl_man["all_mm_units"] is True

    # License aligned with Exclusive = OFF
    assert p_meta["license"]["crosspost_eligible"] is True
    assert p_meta["license"]["commercial_use"] is False
    assert "CC-BY-NC-SA" in p_meta["license"]["spdx"]

    # GrimDad tag + brand preservation
    if is_grimdad:
        assert "grimdad" in p_meta["tags"]
        assert "GrimDad" in t_meta["title"]

    # UTM attribution links present in both descriptions with zero double-rewritten URLs
    p_desc = (p_dir / "DESCRIPTION.md").read_text(encoding="utf-8")
    t_desc = (t_dir / "DESCRIPTION.md").read_text(encoding="utf-8")
    assert "utm_source=printables" in p_desc
    assert "utm_source=thangs" in t_desc
    assert "cosplaydad3d.web.app" in p_desc
    assert "cosplaydad3d.web.app" in t_desc
    assert ".html?utm_source=" not in p_desc.split("#cat-grimdad-tabletop")[-1] if "#cat-grimdad-tabletop" in p_desc else True
    if folder.startswith("MW_304B"):
        assert "8 mm" in p_meta["printer_specs"]["brim"]
        assert "tree" in p_meta["printer_specs"]["supports"].lower()
    if folder.startswith("MW_64"):
        assert "0.16" in p_meta["printer_specs"]["layer_height_mm"]
        assert "tree" in p_meta["printer_specs"]["supports"].lower()
        assert "15%" in p_meta["printer_specs"]["infill"]
        assert any("Standard 9.7" in r["material"] for r in p_meta["bom"])
        assert any("Grand XL 12.0" in r["material"] for r in p_meta["bom"])
    if folder.startswith("MW_501"):
        assert "support-free" in p_meta["printer_specs"]["supports"].lower()

    # Clean 4:3 EXIF-stripped photos with clean non-duplicated filenames
    photos = sorted((p_dir / "photos").glob("*.jpg"))
    assert len(photos) >= 5
    for ph in photos:
        assert "_4x3_4x3" not in ph.name
        with Image.open(ph) as im:
            w, h = im.size
            assert abs((w / float(h)) - (4.0 / 3.0)) < 0.02
            assert len(im.getexif()) == 0


# ---------------------------------------------------------------------------
# 2. Strict Safety Gate & MakerWorld Jargon Sanitizer
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "model_id,status,band,blobs",
    [
        ("MW_100_Genshin_Hairpin", "", "franchise_collection", []),
        ("MW_109_HSR_Brooch", "LIVE", "hero_cosplay", []),
        ("MW_117_Valve_Accessory", "", "hero_cosplay", []),
        ("VC_04_VelvetCaliper_Pack", "", "", ["Cults3D paid release"]),
        ("MW_80_Public_Prop", "", "", ["See accessories.html for more"]),
        ("MW_96_Giant_Lollipop", "SHELVED", "hero_cosplay", []),
        ("MW_304A_Jester_Mask", "WITHDRAWN", "hero_cosplay", []),
        ("MW_99_Family_Gift", "PRIVATE_GIFT", "hero_cosplay", []),
        ("MW_07_Doughboy_Pool_Plug", "", "viral_utility", ["3565617"]),
        ("MW_505_Ruins_28mm", "LIVE", "tabletop_terrain", ["Perfect for Warhammer 40k terrain"]),
        ("MW_506_Bunker_28mm", "LIVE", "tabletop_terrain", ["Proxy for GW Citadel scatter"]),
        ("MW_507_Trench_28mm", "LIVE", "tabletop_terrain", ["Playable in Trench Crusade and OPR"]),
        ("MW_508_Crypt_28mm", "LIVE", "tabletop_terrain", ["MORK BORG and D&D skirmish scenery"]),
    ],
)
def test_safety_gate_hard_blocks_forbidden_models(
    model_id: str, status: str, band: str, blobs: list[str]
) -> None:
    gate = cp.evaluate_safety_gate(model_id, status=status, series_band=band, text_blobs=blobs)
    assert gate.allowed is False
    assert len(gate.reasons) >= 1


def test_package_raises_safety_gate_error_without_writing_output(tmp_path: Path) -> None:
    fake_dir = tmp_path / "src" / "MW_105_VelvetCaliper_Brooch"
    fake_dir.mkdir(parents=True)
    (fake_dir / "MODEL_LISTING.md").write_text("# VelvetCaliper paid Cults3D hairpin\n", encoding="utf-8")
    out_root = tmp_path / "out"

    with pytest.raises(cp.SafetyGateError):
        cp.package_model_for_crosspost(fake_dir, out_root, copy_photos=False)

    assert not (out_root / fake_dir.name).exists()


def test_jargon_and_personal_name_sanitizer_zero_leaks() -> None:
    dirty = (
        "Created by Kevin McKinney (@CosplayDad3D). Maker's Mark: CD3D.\n"
        "AIGC = Yes | Exclusive Model Program = OFF\n"
        "Use Bambu Handy 1-Tap Solo Picker on MakerWorld (https://makerworld.com/en/@CosplayDad3D)!\n"
        "Share your print in the Makes tab and toss a free Boost!\n"
        "Boost Me Popup Copy (Purple Rocket Button)\n"
        "Boost Title: Toss a Boost!\n"
        "Boost Message: Every Boost helps!\n"
        "Layer height: 0.20 mm, 3 walls, 15% Gyroid, Hardware: NONE.\n"
    )
    utm = cp.build_utm_url("thangs", "MW_501_Test", is_grimdad=True)
    clean = cp.sanitize_for_crosspost(dirty, platform="thangs", utm_url=utm, is_grimdad=True)
    leaks = cp.scan_crosspost_leaks(clean, is_grimdad=True)
    assert leaks == []
    assert "0.20 mm" in clean
    assert "Hardware: NONE" in clean
    assert utm in clean


# ---------------------------------------------------------------------------
# 3. Web Lead-Gen Widget, JS Syntax, Accessibility & Firestore Security Rules
# ---------------------------------------------------------------------------


def test_widget_html_and_js_audit_passes() -> None:
    audit = wlb.audit_widget_html_and_js()
    assert audit.node_syntax_ok is True, audit.node_stderr
    assert audit.firewall_leaks == []
    assert all(audit.a11y_checks.values()), audit.a11y_checks
    assert all(audit.privacy_checks.values()), audit.privacy_checks
    assert audit.passed is True, audit.errors


def test_firestore_rules_patch_security_and_merge() -> None:
    rep = wlb.validate_firestore_rules_patch(live_rules_path=REPO_ROOT / "firestore.rules")
    assert rep.valid is True, rep.errors
    assert rep.forbids_public_read is True
    assert rep.forbids_public_list is True
    assert rep.forbids_public_update_delete is True
    assert rep.allows_validated_create is True
    assert rep.merge_clean_with_live_rules is True

    # Behavioral allow/deny checks
    valid_payload = {
        "email": "maker@example.com",
        "tracks": ["cosplay_props_armor", "grimdad_tabletop_minis"],
        "consent": True,
        "consent_version": "gdpr_v1_2026_12",
        "zero_cookie_ack": True,
        "status": "active",
        "day": "2026-12-28",
        "created_at": "2026-12-28T18:00:00.000Z",
        "page_path": "/links.html",
        "utm_source": "printables",
        "utm_medium": "model_listing",
        "utm_campaign": "mw_501_wilds",
        "utm_content": "description",
        "landing_path": "/links.html",
        "source_bucket": "printables",
    }
    assert wlb.simulate_drop_subscriber_rule("create", valid_payload)[0] is True
    assert wlb.simulate_drop_subscriber_rule("get")[0] is False
    assert wlb.simulate_drop_subscriber_rule("list")[0] is False
    assert wlb.simulate_drop_subscriber_rule("update", valid_payload)[0] is False
    assert wlb.simulate_drop_subscriber_rule("delete")[0] is False
    assert wlb.simulate_drop_subscriber_rule("get", is_whitelisted=True)[0] is True
    assert wlb.simulate_drop_subscriber_rule("list", is_whitelisted=True)[0] is True
    assert wlb.simulate_drop_subscriber_rule("create", {**valid_payload, "consent": False})[0] is False
    assert wlb.simulate_drop_subscriber_rule("create", {**valid_payload, "tracks": []})[0] is False
    assert wlb.simulate_drop_subscriber_rule("create", {**valid_payload, "tracks": ["bad_track"]})[0] is False
    assert wlb.simulate_drop_subscriber_rule("create", {**valid_payload, "email": "BAD"})[0] is False
    assert wlb.simulate_drop_subscriber_rule("create", {**valid_payload, "extra": "hack"})[0] is False


def test_node_js_runtime_and_analytics_utm_roundtrip() -> None:
    widget_js = str(LAB_DIR / "drop_alert_widget.js").replace("\\", "\\\\")
    script = f"""
const w = require('{widget_js}');
const now = new Date('2026-12-28T19:00:00.000Z');
const attr = w.captureAttribution({{
  search: '?utm_source=printables&utm_medium=model_listing&utm_campaign=mw_64_dragon&utm_content=description',
  pathname: '/',
  referrer: 'https://www.printables.com/model/1',
}});
const built = w.buildSubscriberPayload({{
  email: 'TestUser@Example.com',
  tracks: ['cosplay_props_armor', 'kinetic_mechanical'],
  consent: true,
  honeypot: '',
  attribution: attr,
}}, now);
console.log(JSON.stringify({{ attr, built }}));
"""
    proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=15)
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["attr"]["source_bucket"] == "printables"
    assert data["built"]["ok"] is True
    ok_rule, reason = wlb.simulate_drop_subscriber_rule("create", data["built"]["payload"])
    assert ok_rule is True, reason


def test_subscriber_export_dedupe_and_csv_formula_guard(tmp_path: Path) -> None:
    docs = [
        {
            "fields": {
                "email": {"stringValue": "fan@example.com"},
                "tracks": {"arrayValue": {"values": [{"stringValue": "cosplay_props_armor"}]}},
                "consent": {"booleanValue": True},
                "consent_version": {"stringValue": "gdpr_v1_2026_12"},
                "zero_cookie_ack": {"booleanValue": True},
                "status": {"stringValue": "active"},
                "day": {"stringValue": "2026-12-28"},
                "created_at": {"stringValue": "2026-12-28T12:00:00Z"},
                "page_path": {"stringValue": "/"},
                "utm_source": {"stringValue": "printables"},
                "utm_campaign": {"stringValue": "=HYPERLINK(\"http://evil\")"},
                "source_bucket": {"stringValue": "printables"},
            }
        },
        {
            "email": "FAN@EXAMPLE.COM",
            "tracks": ["grimdad_tabletop_minis"],
            "consent": True,
            "status": "active",
            "created_at": "2026-12-29T12:00:00Z",
            "utm_source": "thangs",
            "source_bucket": "thangs",
        },
    ]
    js_out = wlb.export_subscribers_json(docs, tmp_path / "subs.json")
    assert js_out["summary"]["total_unique_subscribers"] == 1
    assert js_out["subscribers"][0]["tracks"] == ["cosplay_props_armor", "grimdad_tabletop_minis"]
    assert js_out["subscribers"][0]["utm_source"] == "printables"

    csv_txt = wlb.export_subscribers_csv(docs, tmp_path / "subs.csv")
    assert "'=HYPERLINK" in csv_txt


def test_studio_catalog_wide_dry_run_safety_audit() -> None:
    audit = cp.audit_catalog_crosspost_eligibility(DRIVE_ROOT)
    assert audit["total_catalog_models"] >= 200
    assert audit["live_crosspost_eligible_count"] >= 50
    blocked_ids = {b["id"] for b in audit["blocked"]}
    assert "MW_304A_Jester_Mask_The_Freak_Circus" in blocked_ids
    assert "MW_96_Theater_Performer_Giant_Lollipop_Figurine" in blocked_ids


def test_node_js_dom_widget_submit_lifecycle() -> None:
    widget_js = str(LAB_DIR / "drop_alert_widget.js").replace("\\", "\\\\")
    script = f"""
const w = require('{widget_js}');
const listeners = {{}};
const attrs = {{}};
const classes = new Set();
const emailEl = {{
  value: 'bad-email',
  setAttribute: (k, v) => {{ attrs[k] = v; }},
  removeAttribute: (k) => {{ delete attrs[k]; }},
  focus: () => {{ attrs._focused = true; }},
}};
const consentEl = {{ checked: true }};
const hpEl = {{ value: '' }};
const submitBtn = {{ disabled: false }};
const statusEl = {{
  textContent: '',
  classList: {{
    add: (c) => classes.add(c),
    remove: (...cs) => cs.forEach((c) => classes.delete(c)),
  }},
}};
const form = {{
  dataset: {{}},
  reset: () => {{}},
  addEventListener: (ev, fn) => {{ listeners[ev] = fn; }},
  querySelector: (sel) => ({{
    '#cd3dDropEmail': emailEl,
    '#cd3dDropConsent': consentEl,
    '#cd3dDropWebsite': hpEl,
    '#cd3dDropSubmitBtn': submitBtn,
    '#cd3dDropStatus': statusEl,
  }}[sel] || null),
  querySelectorAll: () => [{{ value: 'cosplay_props_armor' }}, {{ value: 'grimdad_tabletop_minis' }}],
}};
const mockDoc = {{ querySelector: (sel) => (sel === '#cd3dDropAlertForm' ? form : null) }};
let fetchCalls = 0;
w.initDropAlertWidget(mockDoc, {{
  fetch: async () => {{ fetchCalls += 1; return {{ ok: true, status: 200 }}; }},
  attributionOpts: {{ search: '?utm_source=thangs&utm_medium=model_listing&utm_campaign=mw_501', pathname: '/links.html', referrer: 'https://thangs.com/m/1' }},
}});

(async () => {{
  // 1. Invalid email -> aria-invalid + focus + 0 fetches
  await listeners.submit({{ preventDefault: () => {{}} }});
  const invalidCheck = attrs['aria-invalid'] === 'true' && attrs._focused === true && fetchCalls === 0 && classes.has('is-err');

  // 2. Valid email -> POST once + aria-invalid removed + is-ok + email cleared
  emailEl.value = 'valid.maker@example.org';
  await listeners.submit({{ preventDefault: () => {{}} }});
  const validCheck = !('aria-invalid' in attrs) && fetchCalls === 1 && classes.has('is-ok') && emailEl.value === '';

  console.log(JSON.stringify({{ invalidCheck, validCheck }}));
}})();
"""
    proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=15)
    assert proc.returncode == 0, proc.stderr
    res = json.loads(proc.stdout)
    assert res["invalidCheck"] is True
    assert res["validCheck"] is True


def test_wave_b_preview_splicing_is_idempotent_and_clean(tmp_path: Path) -> None:
    outputs = wlb.render_integrated_previews(REPO_ROOT / "pwa_public", tmp_path)
    widget_html = wlb.WIDGET_HTML_PATH.read_text(encoding="utf-8")
    spec = wlb.generate_analytics_crosspost_patch_spec()
    assert spec["utm_aliases_additions"]["printables"] == "printables"
    for name in ("index.html", "links.html"):
        first = Path(outputs[name]).read_text(encoding="utf-8")
        second = wlb.splice_widget_into_html(first, widget_html)
        assert first == second
        assert 'id="cd3dDropAlert"' in first
        for _, pat in wlb.FORBIDDEN_PUBLIC_PATTERNS:
            assert not pat.search(first)
