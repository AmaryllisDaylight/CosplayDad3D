#!/usr/bin/env python3
"""
ForgeBlitz Stage 2 Benchmark Runner — `fb_s2_c4_crosspost_and_web_leadgen`
==========================================================================
Runs real staged cross-post compilation across `MW_64`, `MW_501`, and `MW_304B`,
tests adversarial firewall & jargon cases, executes Node.js syntax + behavioral +
`analytics.js` UTM round-trip harnesses, validates Firestore rules & CSV/JSON export,
checks Wave-B preview idempotency & repo fence cleanliness, and computes the exact
objective composite score `S` (0-100) + `floor_pass`.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image

REPO_ROOT = Path(r"c:\P\CosplayDad3D")
LAB_DIR = REPO_ROOT / "labs" / "active" / "fb_s2_c4_crosspost_and_web_leadgen"
STAGING_DIR = REPO_ROOT / "_local_blitz_staging" / "fb_s2_c4_crosspost_and_web_leadgen"
DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
MODELS_DIR = DRIVE_ROOT / "04_MakerWorld_Models"

TARGET_MODELS = [
    ("MW_64_Dragon_Shield_Door_Knocker", 7, False),
    ("MW_501_Wilds_And_Trench_10pc_Scatter_Pack", 10, True),
    ("MW_304B_Jester_Mask_Only", 2, False),
]

if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import crosspost_packager as cp
import web_leadgen_blueprint as wlb


def _run_node_harness(utm_samples: List[Dict[str, str]]) -> Dict[str, Any]:
    """Execute drop_alert_widget.js + pwa_public/analytics.js in Node.js for real runtime tests."""
    widget_js = str(LAB_DIR / "drop_alert_widget.js").replace("\\", "\\\\")
    analytics_js = str(REPO_ROOT / "pwa_public" / "analytics.js").replace("\\", "\\\\")
    samples_json = json.dumps(utm_samples)

    script = f"""
const fs = require('fs');
const vm = require('vm');
const widget = require('{widget_js}');

// Load CD3DSeoTelemetry IIFE cleanly from pwa_public/analytics.js (first block before browser-only DOM hook)
const analyticsSrc = fs.readFileSync('{analytics_js}', 'utf8');
const splitMarker = '// --- Merged pwa_public/analytics.js';
const seoPart = analyticsSrc.includes(splitMarker) ? analyticsSrc.split(splitMarker)[0] : analyticsSrc;
const seoCtxObj = {{ URL, URLSearchParams }};
vm.runInNewContext(seoPart, seoCtxObj);
const seoApi = seoCtxObj.CD3DSeoTelemetry;

const out = {{
  valid_payloads: [],
  validation_checks: {{}},
  utm_roundtrips: [],
  submit_mock_ok: false,
  submit_honeypot_drop: false,
}};

// 1. Valid payload tests (1, 2, 3 tracks)
const now = new Date('2026-12-28T18:30:00.000Z');
for (const tracks of [
  ['cosplay_props_armor'],
  ['cosplay_props_armor', 'grimdad_tabletop_minis'],
  ['cosplay_props_armor', 'grimdad_tabletop_minis', 'kinetic_mechanical'],
]) {{
  const attr = widget.captureAttribution({{
    search: '?utm_source=printables&utm_medium=model_listing&utm_campaign=mw_501_wilds&utm_content=description',
    pathname: '/links.html',
    referrer: 'https://www.printables.com/model/12345',
    seoTelemetry: seoApi,
  }});
  const built = widget.buildSubscriberPayload({{
    email: '  Builder.Test+1@Example.COM  ',
    tracks,
    consent: true,
    honeypot: '',
    attribution: attr,
  }}, now);
  out.valid_payloads.push(built);
}}

// 2. Negative validation tests
out.validation_checks.reject_bad_email = !widget.buildSubscriberPayload({{
  email: 'not-an-email', tracks: ['cosplay_props_armor'], consent: true
}}, now).ok;
out.validation_checks.reject_double_dot = !widget.buildSubscriberPayload({{
  email: 'bad..mail@example.com', tracks: ['cosplay_props_armor'], consent: true
}}, now).ok;
out.validation_checks.reject_empty_tracks = !widget.buildSubscriberPayload({{
  email: 'ok@example.com', tracks: [], consent: true
}}, now).ok;
out.validation_checks.reject_unknown_track = !widget.buildSubscriberPayload({{
  email: 'ok@example.com', tracks: ['unknown_hack'], consent: true
}}, now).ok;
out.validation_checks.reject_no_consent = !widget.buildSubscriberPayload({{
  email: 'ok@example.com', tracks: ['kinetic_mechanical'], consent: false
}}, now).ok;

// 3. Honeypot drop test
const hpBuilt = widget.buildSubscriberPayload({{
  email: 'spam@bot.com', tracks: ['cosplay_props_armor'], consent: true, honeypot: 'http://spam.example'
}}, now);
out.validation_checks.honeypot_silent_drop = (!hpBuilt.ok && hpBuilt.silentDrop === true);

// 4. Async submitSubscription with mocked fetch
(async () => {{
  let fetchCalls = 0;
  let lastUrl = '';
  let lastMethod = '';
  const mockFetch = async (url, init) => {{
    fetchCalls += 1;
    lastUrl = url;
    lastMethod = init.method;
    return {{ ok: true, status: 200 }};
  }};
  const resOk = await widget.submitSubscription({{
    email: 'cosplayer@example.org',
    tracks: ['cosplay_props_armor', 'kinetic_mechanical'],
    consent: true,
    honeypot: '',
    attribution: widget.captureAttribution({{
      search: '?utm_source=thangs&utm_medium=model_listing&utm_campaign=mw_64&utm_content=description',
      pathname: '/',
      referrer: 'https://thangs.com/designer/CosplayDad3D',
      seoTelemetry: seoApi,
    }})
  }}, {{ fetch: mockFetch, now }});
  out.submit_mock_ok = Boolean(resOk.ok && fetchCalls === 1 && lastMethod === 'POST' && lastUrl.endsWith('/drop_subscribers'));

  const resHp = await widget.submitSubscription({{
    email: 'bot@example.org',
    tracks: ['cosplay_props_armor'],
    consent: true,
    honeypot: 'buy-cheap-stuff',
  }}, {{ fetch: mockFetch, now }});
  out.submit_honeypot_drop = Boolean(!resHp.ok && resHp.silentDrop && fetchCalls === 1);

  // 5. Real UTM URL roundtrip with both drop_alert_widget.js AND pwa_public/analytics.js
  const samples = {samples_json};
  for (const s of samples) {{
    const u = new URL(s.url);
    const ref = s.platform === 'printables' ? 'https://www.printables.com/model/999' : 'https://thangs.com/m/999';
    const wAttr = widget.captureAttribution({{
      search: u.search,
      pathname: u.pathname,
      referrer: ref,
      seoTelemetry: seoApi,
    }});
    const seoRes = seoApi.captureSessionSeoContext({{
      search: u.search,
      pathname: u.pathname,
      referrer: ref,
      sessionStorage: null,
    }});
    const enriched = seoApi.enrichFirestoreFields({{
      event: {{ stringValue: 'pageview' }},
      target: {{ stringValue: '' }},
      source: {{ stringValue: 'direct' }},
    }}, seoRes, {{ extendedSchema: false }});
    out.utm_roundtrips.push({{
      model: s.model,
      platform: s.platform,
      widget_attr: wAttr,
      seo_ctx: seoRes,
      analytics_target: enriched.target.stringValue,
      analytics_target_len: enriched.target.stringValue.length,
    }});
  }}

  console.log(JSON.stringify(out));
}})();
"""
    proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=20)
    if proc.returncode != 0:
        raise RuntimeError(f"Node harness failed (rc={proc.returncode}): {proc.stderr}")
    return json.loads(proc.stdout)


def _check_dangling_headings(md_text: str) -> List[str]:
    """Detect empty dangling headings carried over from DOCX when Word tables sat outside paragraphs."""
    dangling: List[str] = []
    lines = [ln.strip() for ln in md_text.splitlines()]
    known_empty_heads = re.compile(
        r"^(?:Quick\s+Specifications.*|Verified\s+Print\s+Settings.*|Print\s+Settings\s*\(.*\)|Bill\s+of\s+Materials\s*\(BOM\))$",
        re.I,
    )
    for i, ln in enumerate(lines):
        if known_empty_heads.match(ln):
            # Look ahead to next non-empty line
            nxt = ""
            for j in range(i + 1, min(len(lines), i + 4)):
                if lines[j]:
                    nxt = lines[j]
                    break
            # If next non-empty line is another heading/section or has no table/bullet, it's dangling!
            if not nxt or nxt.startswith("#") or known_empty_heads.match(nxt) or nxt.startswith("Quick ") or nxt.startswith("Post a Make"):
                dangling.append(ln)
    return dangling


def _check_fence_integrity() -> Tuple[bool, List[str]]:
    """
    Verify ZERO forbidden repo files were modified AFTER our sprint initialized
    (`sprint_meta.json["started_at"]`), ignoring pre-existing workspace dirtiness.
    """
    import datetime as dt

    meta_p = STAGING_DIR / "sprint_meta.json"
    started_ts = 0.0
    if meta_p.is_file():
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        if meta.get("started_at"):
            started_ts = dt.datetime.fromisoformat(meta["started_at"]).timestamp()

    proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=15,
    )
    forbidden_prefixes = (
        "cosplaydad/", "pwa_public/", "scripts/", "models/", "generators/",
        "forge_studio/", "tests/", "AGENTS.md", "firestore.rules", "labs/active/README.md",
    )
    violations: List[str] = []
    for line in proc.stdout.splitlines():
        if len(line) < 4:
            continue
        rel = line[3:].strip().replace("\\", "/")
        if rel.startswith(forbidden_prefixes):
            p = REPO_ROOT / rel
            if not p.exists() or (started_ts > 0 and p.stat().st_mtime >= started_ts):
                violations.append(line.strip())
    return (len(violations) == 0, violations)


def run_benchmark() -> Dict[str, Any]:
    out_crosspost = STAGING_DIR / "crosspost_out"
    out_preview = STAGING_DIR / "web_preview"
    out_export = STAGING_DIR / "leadgen_exports"

    # ------------------------------------------------------------------
    # Component 1 (Weight 35): Printables & Thangs Packager on 3 Real Models
    # ------------------------------------------------------------------
    model_results: List[Dict[str, Any]] = []
    utm_samples: List[Dict[str, str]] = []
    all_packager_leaks: List[str] = []
    c1_subscores: List[float] = []

    for model_name, expected_stls, expected_grimdad in TARGET_MODELS:
        mdir = MODELS_DIR / model_name
        res = cp.package_model_for_crosspost(
            mdir,
            out_crosspost,
            drive_root=DRIVE_ROOT,
            copy_photos=True,
        )
        all_packager_leaks.extend(res.leaks_found)
        utm_samples.append({"model": model_name, "platform": "printables", "url": res.utm_printables})
        utm_samples.append({"model": model_name, "platform": "thangs", "url": res.utm_thangs})

        p_dir = Path(res.printables_dir)
        t_dir = Path(res.thangs_dir)
        p_desc = (p_dir / "DESCRIPTION.md").read_text(encoding="utf-8")
        t_desc = (t_dir / "DESCRIPTION.md").read_text(encoding="utf-8")
        p_meta = json.loads((p_dir / "METADATA.json").read_text(encoding="utf-8"))
        t_meta = json.loads((t_dir / "METADATA.json").read_text(encoding="utf-8"))
        stl_man = json.loads((p_dir / "STL_MANIFEST.json").read_text(encoding="utf-8"))

        # Inspect generated 4:3 photos
        p_photos = sorted((p_dir / "photos").glob("*.jpg"))
        photos_all_4x3 = bool(p_photos)
        photos_exif_clean = bool(p_photos)
        for ph in p_photos:
            with Image.open(ph) as im:
                w, h = im.size
                if abs((w / float(h)) - (4.0 / 3.0)) > 0.02:
                    photos_all_4x3 = False
                if len(im.getexif()) > 0:
                    photos_exif_clean = False

        # Check for dangling headings, glued .3mf extensions, or double-rewritten URLs
        p_dangling = _check_dangling_headings(p_desc)
        t_dangling = _check_dangling_headings(t_desc)
        has_glued_ext = bool(re.search(r"[A-Za-z0-9]\.3mf\b", p_desc, re.I))
        has_raw_bambu_only_note = bool(re.search(r"Bambu\s+Lab\s+P2S\s+\.3mf\s+Profile", p_desc, re.I))
        has_v1_stl = any(f["filename"].lower().endswith("_v1.stl") for f in stl_man["files"])
        thangs_title_ok = (15 <= len(t_meta["title"]) <= 80) and (
            ("grimdad" in t_meta["title"].lower()) if expected_grimdad else ("cosplaydad3d" in t_meta["title"].lower())
        )
        bom_ok = len(p_meta["bom"]) >= 2 and all(r.get("material") and r.get("quantity") for r in p_meta["bom"])
        # Verify BOM has per-kit breakdown or explicit verified grams (never naive double-counting of Std+XL!)
        bom_has_real_spec = not any("estimated from" in r.get("quantity", "").lower() for r in p_meta["bom"])
        # Verify per-object 3MF truth accuracy (MW_304B 8mm outer brim; MW_64 hero Tree Supports + 0.16mm + 15% infill!)
        specs_accurate = True
        if model_name.startswith("MW_304B"):
            specs_accurate = "8" in str(p_meta["printer_specs"].get("brim", "")) and "tree" in str(p_meta["printer_specs"].get("supports", "")).lower()
        elif model_name.startswith("MW_64"):
            specs_accurate = (
                "0.16" in str(p_meta["printer_specs"].get("layer_height_mm", ""))
                and any(w in str(p_meta["printer_specs"].get("walls", "")) for w in ("3", "4"))
                and "tree" in str(p_meta["printer_specs"].get("supports", "")).lower()
                and "15%" in str(p_meta["printer_specs"].get("infill", ""))
            )
        elif model_name.startswith("MW_501"):
            specs_accurate = "support-free" in str(p_meta["printer_specs"].get("supports", "")).lower()

        clean_photo_names = all(
            "_4x3_4x3" not in ph.name and not re.match(r"^\d+_\d+[a-z]?_", ph.name)
            for ph in p_photos
        )

        checks = {
            "stl_count_exact": res.stl_count == expected_stls and not has_v1_stl,
            "stl_manifest_valid": stl_man["all_binary_stl"] and stl_man["all_mm_units"] and stl_man["total_triangles"] > 0,
            "photos_ge_5_and_4x3": len(p_photos) >= 5 and photos_all_4x3 and clean_photo_names,
            "photos_exif_stripped": photos_exif_clean,
            "printables_category_and_tags": bool(p_meta["category"]["primary"]) and 4 <= len(p_meta["tags"]) <= 20 and (
                ("grimdad" in p_meta["tags"]) if expected_grimdad else True
            ),
            "license_exclusive_off_aligned": "CC-BY-NC-SA" in p_meta["license"]["spdx"] and p_meta["license"]["crosspost_eligible"] is True,
            "thangs_title_search_first": thangs_title_ok,
            "bom_present_and_clean": bom_ok,
            "bom_explicit_grams_or_hardware": bom_has_real_spec,
            "zero_dangling_headings": (len(p_dangling) == 0 and len(t_dangling) == 0),
            "platform_neutral_print_prose": (not has_raw_bambu_only_note and not has_glued_ext),
            "per_object_3mf_specs_accurate": specs_accurate,
            "zero_leaks": len(res.leaks_found) == 0,
        }
        m_score = sum(1.0 for v in checks.values() if v) / len(checks)
        c1_subscores.append(m_score)
        model_results.append({
            "model": model_name,
            "score": round(m_score, 4),
            "checks": checks,
            "dangling_headings": p_dangling,
            "printables_title": res.printables_title,
            "thangs_title": res.thangs_title,
            "stl_count": res.stl_count,
            "photo_count": len(p_photos),
            "leaks": res.leaks_found,
        })

    c1_ratio = sum(c1_subscores) / len(c1_subscores)

    # ------------------------------------------------------------------
    # Component 2 (Weight 25): Firewall & Jargon Sanitizer Precision
    # ------------------------------------------------------------------
    firewall_cases = [
        ("MW_101_Honkai_Star_Rail_Brooch", "", "franchise_collection", [], False),
        ("MW_117_Valve_Portal_Prop", "", "hero_cosplay", [], False),
        ("VelvetCaliper_VC_04_Hairpin", "", "", ["VelvetCaliper Cults3D"], False),
        ("MW_96_Theater_Performer", "SHELVED", "hero_cosplay", [], False),
        ("MW_304A_Jester_Mask", "WITHDRAWN", "hero_cosplay", [], False),
        ("MW_88_Custom_Family_Plaque", "PRIVATE_GIFT", "hero_cosplay", [], False),
        ("MW_12_Doughboy_Pool_Plug", "", "viral_utility", ["3565617"], False),
        ("MW_509_Ruined_Wall_28mm", "LIVE", "tabletop_terrain", ["Great for Warhammer 40k games"], False),
        ("MW_510_Trench_Bunker_28mm", "LIVE", "tabletop_terrain", ["Compatible with Trench Crusade & OPR"], False),
        ("MW_511_Crypt_Pillars_28mm", "LIVE", "tabletop_terrain", ["Built for MORK BORG and D&D tables"], False),
        ("MW_512_Goth_Arch_28mm", "LIVE", "tabletop_terrain", ["Proxy for GW Citadel terrain"], False),
        ("MW_513_Clean_Scatter_28mm", "LIVE", "tabletop_terrain", ["GrimDad 28-32mm support-free tabletop terrain"], True),
        ("MW_64_Clean_Dragon_Knocker", "LIVE", "hero_cosplay", ["Functional articulated fantasy door knocker"], True),
    ]
    fw_passed = 0
    fw_failures: List[str] = []
    for mid, st, band, blobs, expect_allow in firewall_cases:
        g = cp.evaluate_safety_gate(mid, status=st, series_band=band, text_blobs=blobs)
        if g.allowed == expect_allow:
            fw_passed += 1
        else:
            fw_failures.append(f"{mid}: expected allowed={expect_allow}, got {g.allowed} ({g.reasons})")

    # Adversarial jargon + personal name sanitizer stress test
    nasty_sample = (
        "Created by Kevin McKinney (@CosplayDad3D) using CD3D mark.\n"
        "AIGC = Yes | Exclusive Model Program = OFF | Bambu Handy Only: No\n"
        "Check out my MakerWorld collection at https://makerworld.com/en/collections/45271324-grimdad-tabletop\n"
        "Two Ready-to-Print MakerWorld Profiles including A1 Mini & Handy 1-Tap Solo Picker for Bambu Handy phone users.\n"
        "Post your photo in the Makes tab and toss a free Boost!\n"
        "Boost Me Popup Copy (Purple Rocket Button)\n"
        "Boost Title: Loved this? Toss a Boost!\n"
        "Boost Message: Every Boost fuels the next print!\n"
        "Keep real engineering: 0.20 mm layers, 3 walls, 15% Gyroid, Hardware: NONE.\n"
    )
    sanitized_sample = cp.sanitize_for_crosspost(
        nasty_sample,
        platform="printables",
        utm_url=cp.build_utm_url("printables", "MW_501_Test", is_grimdad=True),
        is_grimdad=True,
    )
    nasty_leaks = cp.scan_crosspost_leaks(sanitized_sample, is_grimdad=True, label="stress_test")
    preserves_engineering = ("0.20 mm layers" in sanitized_sample) and ("Hardware: NONE" in sanitized_sample)

    # Studio-wide read-only dry-run audit over all 235 catalog_master.json entries
    catalog_audit = cp.audit_catalog_crosspost_eligibility(DRIVE_ROOT)
    blocked_ids = {b["id"] for b in catalog_audit["blocked"]}
    catalog_blocks_known_bad = (
        "MW_304A_Jester_Mask_The_Freak_Circus" in blocked_ids
        and "MW_96_Theater_Performer_Giant_Lollipop_Figurine" in blocked_ids
    )
    catalog_zero_velvet_eligible = all(
        not any(p.search(e["id"]) for p in cp.VELVET_BLOCK_PATTERNS)
        for e in catalog_audit["eligible_sample"]
    )

    c2_ratio = (
        0.45 * (fw_passed / len(firewall_cases))
        + 0.25 * (1.0 if len(all_packager_leaks) == 0 else 0.0)
        + 0.15 * (1.0 if len(nasty_leaks) == 0 else 0.0)
        + 0.05 * (1.0 if preserves_engineering else 0.0)
        + 0.10 * (1.0 if (catalog_blocks_known_bad and catalog_zero_velvet_eligible) else 0.0)
    )

    # ------------------------------------------------------------------
    # Component 3 (Weight 25): Web Lead-Gen Widget, JS & Firestore Rules
    # ------------------------------------------------------------------
    widget_audit = wlb.audit_widget_html_and_js()
    rules_audit = wlb.validate_firestore_rules_patch(live_rules_path=REPO_ROOT / "firestore.rules")
    node_res = _run_node_harness(utm_samples)

    # Validate every JS-generated valid payload against our Firestore rules simulator
    js_payloads_accepted = all(
        b.get("ok") and wlb.simulate_drop_subscriber_rule("create", b["payload"])[0]
        for b in node_res["valid_payloads"]
    )

    # Firestore rules adversarial security matrix
    sample_valid_doc = node_res["valid_payloads"][0]["payload"]
    rule_matrix = [
        ("public_get_denied", wlb.simulate_drop_subscriber_rule("get")[0] is False),
        ("public_list_denied", wlb.simulate_drop_subscriber_rule("list")[0] is False),
        ("public_update_denied", wlb.simulate_drop_subscriber_rule("update", sample_valid_doc)[0] is False),
        ("public_delete_denied", wlb.simulate_drop_subscriber_rule("delete")[0] is False),
        ("admin_get_allowed", wlb.simulate_drop_subscriber_rule("get", is_whitelisted=True)[0] is True),
        ("admin_list_allowed", wlb.simulate_drop_subscriber_rule("list", is_whitelisted=True)[0] is True),
        ("valid_create_allowed", wlb.simulate_drop_subscriber_rule("create", sample_valid_doc)[0] is True),
        ("spoof_extra_field_denied", wlb.simulate_drop_subscriber_rule(
            "create", {**wlb.decode_firestore_doc(sample_valid_doc), "is_admin": True}
        )[0] is False),
        ("consent_false_denied", wlb.simulate_drop_subscriber_rule(
            "create", {**wlb.decode_firestore_doc(sample_valid_doc), "consent": False}
        )[0] is False),
        ("bad_track_denied", wlb.simulate_drop_subscriber_rule(
            "create", {**wlb.decode_firestore_doc(sample_valid_doc), "tracks": ["velvet_secret"]}
        )[0] is False),
        ("bad_email_denied", wlb.simulate_drop_subscriber_rule(
            "create", {**wlb.decode_firestore_doc(sample_valid_doc), "email": "not_an_email"}
        )[0] is False),
        ("oversized_utm_denied", wlb.simulate_drop_subscriber_rule(
            "create", {**wlb.decode_firestore_doc(sample_valid_doc), "utm_source": "x" * 60}
        )[0] is False),
    ]
    rule_matrix_ratio = sum(1.0 for _, ok in rule_matrix if ok) / len(rule_matrix)

    # Test JSON & CSV export helper (dedupe + track merge + Excel formula injection guard)
    raw_sub_fixtures = [
        node_res["valid_payloads"][0]["payload"],
        {
            "email": "builder.test+1@example.com",
            "tracks": ["kinetic_mechanical"],
            "consent": True,
            "consent_version": "gdpr_v1_2026_12",
            "zero_cookie_ack": True,
            "status": "active",
            "day": "2026-12-29",
            "created_at": "2026-12-29T10:00:00.000Z",
            "page_path": "/",
            "utm_source": "thangs",
            "source_bucket": "thangs",
        },
        {
            "email": "grimfan@example.net",
            "tracks": ["grimdad_tabletop_minis"],
            "consent": True,
            "consent_version": "gdpr_v1_2026_12",
            "zero_cookie_ack": True,
            "status": "active",
            "day": "2026-12-28",
            "created_at": "2026-12-28T19:00:00.000Z",
            "page_path": "/links.html",
            "utm_source": "printables",
            "utm_campaign": "=CMD|' /C calc'!A0",
            "source_bucket": "printables",
        },
    ]
    exp_json = wlb.export_subscribers_json(raw_sub_fixtures, out_export / "subscribers_export.json")
    exp_csv = wlb.export_subscribers_csv(raw_sub_fixtures, out_export / "subscribers_export.csv")
    export_ok = (
        exp_json["summary"]["total_unique_subscribers"] == 2
        and len(exp_json["subscribers"][0]["tracks"]) == 2
        and exp_json["subscribers"][0]["utm_source"] == "printables"  # preserved first-touch!
        and "'=CMD" in exp_csv  # formula injection neutralized!
    )

    node_val_ratio = sum(1.0 for v in node_res["validation_checks"].values() if v) / len(node_res["validation_checks"])
    a11y_ratio = sum(1.0 for v in widget_audit.a11y_checks.values() if v) / len(widget_audit.a11y_checks)
    priv_ratio = sum(1.0 for v in widget_audit.privacy_checks.values() if v) / len(widget_audit.privacy_checks)

    c3_ratio = (
        0.20 * (1.0 if widget_audit.node_syntax_ok else 0.0)
        + 0.15 * a11y_ratio
        + 0.15 * priv_ratio
        + 0.20 * (1.0 if (rules_audit.valid and js_payloads_accepted) else 0.0)
        + 0.15 * rule_matrix_ratio
        + 0.10 * ((node_val_ratio + (1.0 if node_res["submit_mock_ok"] and node_res["submit_honeypot_drop"] else 0.0)) / 2.0)
        + 0.05 * (1.0 if export_ok else 0.0)
    )

    # ------------------------------------------------------------------
    # Component 4 (Weight 15): UTM Attribution & Wave-B Cleanliness
    # ------------------------------------------------------------------
    utm_ok_count = 0
    for rt in node_res["utm_roundtrips"]:
        wa = rt["widget_attr"]
        sc = rt["seo_ctx"]
        ok_rt = (
            wa["utm_source"] == rt["platform"]
            and wa["source_bucket"] == rt["platform"]
            and wa["utm_medium"] == "model_listing"
            and bool(wa["utm_campaign"])
            and sc["utm_source"] == rt["platform"]
            and rt["analytics_target_len"] <= 180
            and f"utm_s={rt['platform']}" in rt["analytics_target"]
        )
        if ok_rt:
            utm_ok_count += 1
    utm_ratio = utm_ok_count / max(1, len(node_res["utm_roundtrips"]))

    # Render Wave-B previews & verify idempotency + zero leaks
    previews = wlb.render_integrated_previews(REPO_ROOT / "pwa_public", out_preview)
    idx_once = Path(previews["index.html"]).read_text(encoding="utf-8")
    idx_twice = wlb.splice_widget_into_html(idx_once, wlb.WIDGET_HTML_PATH.read_text(encoding="utf-8"))
    links_once = Path(previews["links.html"]).read_text(encoding="utf-8")
    links_twice = wlb.splice_widget_into_html(links_once, wlb.WIDGET_HTML_PATH.read_text(encoding="utf-8"))

    preview_idempotent = (idx_once == idx_twice) and (links_once == links_twice)
    preview_preserves_seo = ('"@type": "WebSite"' in idx_once) and ('"@type": "CollectionPage"' in links_once)
    preview_zero_leaks = True
    for txt in (idx_once, links_once):
        for pat_name, pat in wlb.FORBIDDEN_PUBLIC_PATTERNS:
            if pat.search(txt):
                preview_zero_leaks = False

    fence_clean, fence_violations = _check_fence_integrity()

    c4_ratio = (
        0.40 * utm_ratio
        + 0.25 * (1.0 if preview_idempotent else 0.0)
        + 0.15 * (1.0 if preview_preserves_seo else 0.0)
        + 0.10 * (1.0 if preview_zero_leaks else 0.0)
        + 0.10 * (1.0 if fence_clean else 0.0)
    )

    score = round(35.0 * c1_ratio + 25.0 * c2_ratio + 25.0 * c3_ratio + 15.0 * c4_ratio, 3)

    # Hard Floor Gates (pytest check is added by caller or checked here via subprocess)
    pytest_proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(LAB_DIR), "-q"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    pytest_ok = pytest_proc.returncode == 0

    floor_details = {
        "pytest_100pct_green": pytest_ok,
        "node_check_0_errors": widget_audit.node_syntax_ok,
        "zero_velvet_or_private_leaks": (fw_passed == len(firewall_cases)) and len(widget_audit.firewall_leaks) == 0 and preview_zero_leaks,
        "zero_makerworld_jargon_leaks": len(all_packager_leaks) == 0 and len(nasty_leaks) == 0,
        "firestore_rules_valid": rules_audit.valid and js_payloads_accepted and rule_matrix_ratio == 1.0,
        "drive_and_pwa_untouched": fence_clean,
    }
    floor_pass = all(floor_details.values())

    report = {
        "score": score,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "components": {
            "c1_packager_3_real_models_35": round(35.0 * c1_ratio, 3),
            "c2_firewall_and_sanitizer_25": round(25.0 * c2_ratio, 3),
            "c3_widget_js_and_rules_25": round(25.0 * c3_ratio, 3),
            "c4_utm_and_wave_b_15": round(15.0 * c4_ratio, 3),
        },
        "ratios": {
            "c1": round(c1_ratio, 4),
            "c2": round(c2_ratio, 4),
            "c3": round(c3_ratio, 4),
            "c4": round(c4_ratio, 4),
        },
        "models": model_results,
        "firewall_failures": fw_failures,
        "nasty_sanitizer_leaks": nasty_leaks,
        "widget_audit": widget_audit.to_dict(),
        "rules_audit": rules_audit.to_dict(),
        "rule_matrix": dict(rule_matrix),
        "utm_roundtrips": node_res["utm_roundtrips"],
        "fence_violations": fence_violations,
        "pytest_summary": pytest_proc.stdout.strip().splitlines()[-1] if pytest_proc.stdout.strip() else pytest_proc.stderr.strip(),
    }

    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    (STAGING_DIR / "benchmark_latest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_benchmark()
    print(json.dumps({
        "score": rep["score"],
        "floor_pass": rep["floor_pass"],
        "floor_details": rep["floor_details"],
        "components": rep["components"],
        "models": [
            {
                "model": m["model"],
                "score": m["score"],
                "failed_checks": [k for k, v in m["checks"].items() if not v],
                "dangling_headings": m["dangling_headings"],
                "thangs_title": m["thangs_title"],
            }
            for m in rep["models"]
        ],
        "pytest_summary": rep["pytest_summary"],
    }, indent=2))
