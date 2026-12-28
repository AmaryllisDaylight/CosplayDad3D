#!/usr/bin/env python3
"""
Web Lead-Gen Blueprint, Firestore Rules Validator & Subscriber Export Helper
=============================================================================
Sprint: `fb_s2_c4_crosspost_and_web_leadgen` (Pack C — ForgeBlitz Stage 2).

Provides:
  1. Static & behavioral validator for `firestore_rules_leadgen_patch.rules`
     (verifies write-only public `create`, strictly forbidden public `get`/`list`/
     `update`/`delete`, exact schema parity with `drop_alert_widget.js`, and clean
     read-only merge check against live `firestore.rules`).
  2. Responsive DOM, accessibility (WCAG), zero-cookie, zero-PII, and Studio
     firewall auditor for `drop_alert_widget.html` + `drop_alert_widget.js`
     (including real `node --check` syntax verification).
  3. Idempotent preview splicer that reads `pwa_public/index.html` and
     `pwa_public/links.html` (100% READ-ONLY!) and writes staged Wave-B previews
     into `_local_blitz_staging/fb_s2_c4_crosspost_and_web_leadgen/web_preview/`.
  4. Subscriber JSON & RFC-4180 CSV exporter with lowercase-email deduplication,
     track merging, first-touch UTM cohort analytics, and Excel formula-injection
     protection.
"""

from __future__ import annotations

import csv
import io
import json
import re
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
WIDGET_HTML_PATH = HERE / "drop_alert_widget.html"
WIDGET_JS_PATH = HERE / "drop_alert_widget.js"
RULES_PATCH_PATH = HERE / "firestore_rules_leadgen_patch.rules"

ALLOWED_TRACKS: Tuple[str, ...] = (
    "cosplay_props_armor",
    "grimdad_tabletop_minis",
    "kinetic_mechanical",
)
TRACK_LABELS: Dict[str, str] = {
    "cosplay_props_armor": "Cosplay Props & Armor",
    "grimdad_tabletop_minis": "GrimDad Tabletop & Minis",
    "kinetic_mechanical": "Kinetic & Mechanical",
}

REQUIRED_FIELDS: Tuple[str, ...] = (
    "email",
    "tracks",
    "consent",
    "consent_version",
    "zero_cookie_ack",
    "status",
    "day",
    "created_at",
    "page_path",
)
OPTIONAL_FIELDS: Tuple[str, ...] = (
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_content",
    "landing_path",
    "source_bucket",
)
ALL_ALLOWED_FIELDS = frozenset(REQUIRED_FIELDS + OPTIONAL_FIELDS)

FIELD_MAX_LENGTHS: Dict[str, int] = {
    "email": 160,
    "consent_version": 24,
    "created_at": 40,
    "page_path": 120,
    "utm_source": 48,
    "utm_medium": 32,
    "utm_campaign": 64,
    "utm_content": 48,
    "landing_path": 120,
    "source_bucket": 32,
}

EMAIL_RULE_RE = re.compile(r"^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,24}$")
DAY_RULE_RE = re.compile(r"^20[2-9][0-9]-[01][0-9]-[0-3][0-9]$")

FORBIDDEN_PUBLIC_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("personal_name_kevin", re.compile(r"\bkevin\b", re.I)),
    ("personal_name_mckinney", re.compile(r"\bmckinney\b", re.I)),
    ("velvet_caliper", re.compile(r"velvet\s*caliper", re.I)),
    ("accessories_html", re.compile(r"accessories\.html", re.I)),
    ("cosplay_accessories_catalog", re.compile(r"cosplay_accessories_catalog", re.I)),
    ("cults3d", re.compile(r"cults\s*3d", re.I)),
    ("nora_brand", re.compile(r"\bnora\b", re.I)),
    ("mw_100_117", re.compile(r"\bMW_1(?:0\d|1[0-7])\b", re.I)),
)

MARKER_START = "<!-- CD3D-LEADGEN:WIDGET:START -->"
MARKER_END = "<!-- CD3D-LEADGEN:WIDGET:END -->"
SCRIPT_MARKER_START = "<!-- CD3D-LEADGEN:SCRIPT:START -->"
SCRIPT_MARKER_END = "<!-- CD3D-LEADGEN:SCRIPT:END -->"


@dataclass
class RulesValidationReport:
    valid: bool
    balanced_braces: bool
    forbids_public_read: bool
    forbids_public_list: bool
    forbids_public_update_delete: bool
    allows_validated_create: bool
    merge_clean_with_live_rules: bool
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class WidgetAuditReport:
    passed: bool
    node_syntax_ok: bool
    node_stderr: str
    a11y_checks: Dict[str, bool] = field(default_factory=dict)
    privacy_checks: Dict[str, bool] = field(default_factory=dict)
    firewall_leaks: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# 1. Firestore Rules Static & Behavioral Simulator
# ---------------------------------------------------------------------------


def merge_rules_in_memory(base_rules_text: str, patch_text: str) -> str:
    """
    Merge `firestore_rules_leadgen_patch.rules` cleanly into `firestore.rules`
    immediately before the final default deny-all rule (in memory only!).
    """
    if "match /drop_subscribers/" in base_rules_text:
        return base_rules_text
    anchor = re.search(r"\n([ \t]*//\s*Default:.*?\n)?[ \t]*match\s+/\{document=\*\*\}", base_rules_text)
    if not anchor:
        raise ValueError("Could not locate default deny-all `match /{document=**}` anchor in firestore.rules")
    return base_rules_text[: anchor.start()] + "\n\n" + patch_text.rstrip() + "\n" + base_rules_text[anchor.start() :]


def _check_balanced_delimiters(text: str) -> bool:
    # Strip line comments first
    no_comments = re.sub(r"//[^\n]*", "", text)
    stack: List[str] = []
    pairs = {"{": "}", "(": ")", "[": "]"}
    in_quote: Optional[str] = None
    esc = False
    for ch in no_comments:
        if in_quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == in_quote:
                in_quote = None
            continue
        if ch in ("'", '"'):
            in_quote = ch
        elif ch in pairs:
            stack.append(pairs[ch])
        elif ch in pairs.values():
            if not stack or stack.pop() != ch:
                return False
    return not stack and in_quote is None


def validate_firestore_rules_patch(
    patch_path: Path = RULES_PATCH_PATH,
    live_rules_path: Optional[Path] = None,
) -> RulesValidationReport:
    """Static security & syntax audit of `firestore_rules_leadgen_patch.rules`."""
    patch_text = Path(patch_path).read_text(encoding="utf-8")
    errors: List[str] = []

    balanced = _check_balanced_delimiters(patch_text)
    if not balanced:
        errors.append("Unbalanced braces/parens/quotes in rules patch")

    has_match = bool(re.search(r"match\s+/drop_subscribers/\{subId\}", patch_text))
    if not has_match:
        errors.append("Missing `match /drop_subscribers/{subId}` block")

    # Public read / get / list must NEVER be `if true`
    public_read_leak = bool(re.search(r"allow\s+(?:read|get|list)\s*:\s*if\s+true\b", patch_text))
    forbids_public_read = (
        not public_read_leak
        and bool(re.search(r"allow\s+get\s*:\s*if\s+isWhitelisted\(\)\s*\|\|\s*hasValidAdminSig\(subId\)", patch_text))
    )
    forbids_public_list = (
        not public_read_leak
        and bool(re.search(r"allow\s+list\s*:\s*if\s+isWhitelisted\(\)", patch_text))
    )
    if not forbids_public_read:
        errors.append("Public `get` read is not restricted to whitelisted admins / admin sig")
    if not forbids_public_list:
        errors.append("Public `list` read is not restricted to whitelisted admins")

    forbids_public_update_delete = bool(
        re.search(r"allow\s+update,\s*delete\s*:\s*if\s+isWhitelisted\(\)\s*\|\|\s*hasValidAdminSig\(subId\)", patch_text)
    )
    if not forbids_public_update_delete:
        errors.append("Public `update, delete` is not restricted to admins")

    # Validate create clause enforces all required keys, email regex, tracks list, consent==true
    required_checks = [
        ("hasAll", r"keys\(\)\.hasAll\("),
        ("hasOnly", r"keys\(\)\.hasOnly\("),
        ("email_regex", r"email\.matches\("),
        ("tracks_hasOnly", r"tracks\.hasOnly\("),
        ("consent_true", r"consent\s*==\s*true"),
        ("zero_cookie_ack_true", r"zero_cookie_ack\s*==\s*true"),
        ("status_active", r"status\s*==\s*'active'"),
    ]
    allows_validated_create = True
    for name, pat in required_checks:
        if not re.search(pat, patch_text):
            allows_validated_create = False
            errors.append(f"Create rule missing check: {name}")

    for fkey in REQUIRED_FIELDS + OPTIONAL_FIELDS:
        if f"'{fkey}'" not in patch_text:
            allows_validated_create = False
            errors.append(f"Rules patch missing schema key '{fkey}'")

    merge_clean = True
    if live_rules_path and Path(live_rules_path).is_file():
        live_txt = Path(live_rules_path).read_text(encoding="utf-8")
        try:
            merged = merge_rules_in_memory(live_txt, patch_text)
            if not _check_balanced_delimiters(merged):
                merge_clean = False
                errors.append("Merged firestore.rules has unbalanced delimiters")
            if "rules_version = '2';" not in merged or "match /drop_subscribers/{subId}" not in merged:
                merge_clean = False
                errors.append("Merged firestore.rules missing expected declarations")
        except Exception as exc:
            merge_clean = False
            errors.append(f"Merge failed: {exc}")

    return RulesValidationReport(
        valid=(len(errors) == 0),
        balanced_braces=balanced,
        forbids_public_read=forbids_public_read,
        forbids_public_list=forbids_public_list,
        forbids_public_update_delete=forbids_public_update_delete,
        allows_validated_create=allows_validated_create,
        merge_clean_with_live_rules=merge_clean,
        errors=errors,
    )


def decode_firestore_value(v: Mapping[str, Any]) -> Any:
    """Decode one Firestore REST API typed value into native Python."""
    if "stringValue" in v:
        return v["stringValue"]
    if "booleanValue" in v:
        return bool(v["booleanValue"])
    if "integerValue" in v:
        return int(v["integerValue"])
    if "doubleValue" in v:
        return float(v["doubleValue"])
    if "arrayValue" in v:
        vals = v["arrayValue"].get("values", [])
        return [decode_firestore_value(x) for x in vals]
    if "nullValue" in v:
        return None
    return v


def decode_firestore_doc(doc: Mapping[str, Any]) -> Dict[str, Any]:
    """Decode a Firestore REST API document (`{"fields": {...}}`) or pass through a plain dict."""
    if "fields" in doc and isinstance(doc["fields"], Mapping):
        return {k: decode_firestore_value(v) for k, v in doc["fields"].items()}
    return dict(doc)


def simulate_drop_subscriber_rule(
    operation: str,
    payload: Optional[Mapping[str, Any]] = None,
    *,
    is_whitelisted: bool = False,
    has_admin_sig: bool = False,
) -> Tuple[bool, str]:
    """
    Exact Python mirror of `firestore_rules_leadgen_patch.rules` for deterministic
    allow/deny verification against real JS-emitted payloads and attack vectors.
    """
    op = operation.lower().strip()
    if op == "get":
        return (is_whitelisted or has_admin_sig, "admin_only_get")
    if op == "list":
        return (is_whitelisted, "whitelisted_only_list")
    if op in ("update", "delete"):
        return (is_whitelisted or has_admin_sig, "admin_only_mutate")
    if op != "create":
        return (False, "unknown_operation")

    if has_admin_sig:
        return (True, "admin_sig_create")

    if not payload:
        return (False, "empty_payload")
    data = decode_firestore_doc(payload)
    keys = set(data.keys())

    missing = set(REQUIRED_FIELDS) - keys
    if missing:
        return (False, f"missing_required:{sorted(missing)}")
    extra = keys - ALL_ALLOWED_FIELDS
    if extra:
        return (False, f"disallowed_keys:{sorted(extra)}")

    email = data.get("email")
    if not isinstance(email, str) or not (5 <= len(email) <= 160) or not EMAIL_RULE_RE.match(email):
        return (False, "invalid_email")

    tracks = data.get("tracks")
    if (
        not isinstance(tracks, list)
        or not (1 <= len(tracks) <= 3)
        or not all(isinstance(t, str) and t in ALLOWED_TRACKS for t in tracks)
    ):
        return (False, "invalid_tracks")

    if data.get("consent") is not True:
        return (False, "consent_must_be_true")
    if data.get("zero_cookie_ack") is not True:
        return (False, "zero_cookie_ack_must_be_true")
    if data.get("status") != "active":
        return (False, "status_must_be_active")

    cv = data.get("consent_version")
    if not isinstance(cv, str) or not (1 <= len(cv) <= 24):
        return (False, "invalid_consent_version")

    day = data.get("day")
    if not isinstance(day, str) or not DAY_RULE_RE.match(day):
        return (False, "invalid_day")

    created_at = data.get("created_at")
    if not isinstance(created_at, str) or not (10 <= len(created_at) <= 40):
        return (False, "invalid_created_at")

    page_path = data.get("page_path")
    if not isinstance(page_path, str) or not (1 <= len(page_path) <= 120):
        return (False, "invalid_page_path")

    for opt_k in OPTIONAL_FIELDS:
        if opt_k in data:
            val = data[opt_k]
            if not isinstance(val, str) or len(val) > FIELD_MAX_LENGTHS[opt_k]:
                return (False, f"invalid_optional:{opt_k}")

    return (True, "allowed_validated_create")


# ---------------------------------------------------------------------------
# 2. Widget DOM, Accessibility, Privacy & JS Syntax Auditor
# ---------------------------------------------------------------------------


def audit_widget_html_and_js(
    html_path: Path = WIDGET_HTML_PATH,
    js_path: Path = WIDGET_JS_PATH,
) -> WidgetAuditReport:
    """Run real `node --check`, WCAG DOM audit, zero-cookie check, and firewall sweep."""
    html_txt = Path(html_path).read_text(encoding="utf-8")
    js_txt = Path(js_path).read_text(encoding="utf-8")
    errors: List[str] = []

    # 1. Real `node --check` on JS
    proc = subprocess.run(
        ["node", "--check", str(js_path)],
        capture_output=True,
        text=True,
        timeout=15,
    )
    node_ok = proc.returncode == 0
    if not node_ok:
        errors.append(f"node --check failed: {proc.stderr.strip()}")

    # 2. DOM & WCAG accessibility checks
    soup = BeautifulSoup(html_txt, "html.parser")
    section = soup.find("section", id="cd3dDropAlert")
    form = soup.find("form", id="cd3dDropAlertForm")
    fieldset = soup.find("fieldset")
    legend = fieldset.find("legend") if fieldset else None
    email_inp = soup.find("input", id="cd3dDropEmail")
    email_lbl = soup.find("label", attrs={"for": "cd3dDropEmail"})
    consent_inp = soup.find("input", id="cd3dDropConsent")
    consent_lbl = soup.find("label", attrs={"for": "cd3dDropConsent"})
    status_el = soup.find(id="cd3dDropStatus")
    hp_wrap = soup.find(class_="cd3d-drop-hp")
    track_inputs = soup.find_all("input", attrs={"name": "tracks", "type": "checkbox"})
    track_values = [inp.get("value") for inp in track_inputs]

    a11y_checks = {
        "has_landmark_section_labelledby": bool(section and section.get("aria-labelledby")),
        "has_form": bool(form),
        "has_fieldset_and_legend": bool(fieldset and legend),
        "all_3_tracks_present": set(track_values) == set(ALLOWED_TRACKS),
        "email_label_and_input_bound": bool(email_inp and email_lbl and email_inp.get("type") == "email"),
        "consent_checkbox_required_and_labeled": bool(consent_inp and consent_lbl and consent_inp.has_attr("required")),
        "aria_live_status_region": bool(status_el and status_el.get("aria-live") == "polite" and status_el.get("role") == "status"),
        "honeypot_aria_hidden": bool(hp_wrap and hp_wrap.get("aria-hidden") == "true"),
        "responsive_media_query": "@media" in html_txt and "grid-template-columns: 1fr" in html_txt,
        "focus_visible_style": ":focus-visible" in html_txt and ":focus" in html_txt,
    }
    for k, ok in a11y_checks.items():
        if not ok:
            errors.append(f"a11y_check_failed:{k}")

    # 3. Privacy & zero-cookie checks on executable JS (strip JS comments so privacy docstrings don't false-positive)
    js_code_only = re.sub(r"/\*.*?\*/", "", js_txt, flags=re.S)
    js_code_only = re.sub(r"//[^\n]*", "", js_code_only)
    privacy_checks = {
        "zero_document_cookie": "document.cookie" not in js_code_only and "document.cookie" not in html_txt,
        "zero_localstorage_usage": "localStorage" not in js_code_only,
        "auto_id_post_no_get": 'method: "POST"' in js_code_only and 'method: "GET"' not in js_code_only,
        "gdpr_notice_present": "gdpr" in html_txt.lower() and "zero cookies" in html_txt.lower(),
        "utm_capture_present": "utm_source" in js_code_only and "utm_campaign" in js_code_only and "printables" in js_code_only and "thangs" in js_code_only,
    }
    for k, ok in privacy_checks.items():
        if not ok:
            errors.append(f"privacy_check_failed:{k}")

    # 4. Studio firewall & personal-name sweep
    firewall_leaks: List[str] = []
    for fname, content in ((html_path.name, html_txt), (js_path.name, js_txt)):
        for pat_name, pat in FORBIDDEN_PUBLIC_PATTERNS:
            m = pat.search(content)
            if m:
                firewall_leaks.append(f"{fname}:{pat_name} -> '{m.group(0)}'")
    if firewall_leaks:
        errors.append(f"firewall_leaks:{len(firewall_leaks)}")

    return WidgetAuditReport(
        passed=(len(errors) == 0),
        node_syntax_ok=node_ok,
        node_stderr=proc.stderr.strip(),
        a11y_checks=a11y_checks,
        privacy_checks=privacy_checks,
        firewall_leaks=firewall_leaks,
        errors=errors,
    )


# ---------------------------------------------------------------------------
# 3. Idempotent Wave-B Preview Splicer (pwa_public/ strictly READ-ONLY!)
# ---------------------------------------------------------------------------


def splice_widget_into_html(
    page_html: str,
    widget_html: str,
    *,
    script_src: str = "/drop_alert_widget.js",
) -> str:
    """
    Idempotently splice the Drop Alert widget before `</main>` / `<footer>` and
    its deferred `<script>` tag before `</body>`. Running 1x or Nx yields byte-identical output.
    """
    norm = page_html.replace("\r\n", "\n")
    norm = re.sub(
        rf"\n*[ \t]*{re.escape(MARKER_START)}.*?{re.escape(MARKER_END)}[ \t]*\n?",
        "\n",
        norm,
        flags=re.S,
    )
    norm = re.sub(
        rf"\n*[ \t]*{re.escape(SCRIPT_MARKER_START)}.*?{re.escape(SCRIPT_MARKER_END)}[ \t]*\n?",
        "\n",
        norm,
        flags=re.S,
    )

    wrapped_widget = f"  {MARKER_START}\n{widget_html.strip()}\n  {MARKER_END}\n"
    wrapped_script = (
        f"  {SCRIPT_MARKER_START}\n"
        f'  <script src="{script_src}" defer></script>\n'
        f"  {SCRIPT_MARKER_END}\n"
    )

    if "</main>" in norm:
        norm = re.sub(r"\n?([ \t]*)</main>", lambda m: f"\n{wrapped_widget}{m.group(1)}</main>", norm, count=1)
    elif "<footer" in norm:
        norm = re.sub(r"\n?([ \t]*)<footer", lambda m: f"\n{wrapped_widget}{m.group(1)}<footer", norm, count=1)
    elif "</body>" in norm:
        norm = re.sub(r"\n?([ \t]*)</body>", lambda m: f"\n{wrapped_widget}{m.group(1)}</body>", norm, count=1)

    if "</body>" in norm:
        norm = re.sub(r"\n?([ \t]*)</body>", lambda m: f"\n{wrapped_script}{m.group(1)}</body>", norm, count=1)

    return norm


def generate_analytics_crosspost_patch_spec() -> Dict[str, Any]:
    """
    Wave-B integration blueprint for adding native `printables` source bucketing
    and non-PII `drop_subscribe` conversion event to `pwa_public/analytics.js`.
    """
    return {
        "target_file": "pwa_public/analytics.js",
        "utm_aliases_additions": {
            "printables": "printables",
            "printables_com": "printables",
            "prusa": "printables",
        },
        "referrer_host_rule": 'if (hostMatches(host, "printables.com")) return "printables";',
        "optional_allowed_event": "drop_subscribe",
        "privacy_guarantee": "Zero PII — never passes email into analytics events; only track bucket & source.",
    }


def render_integrated_previews(
    pwa_public_dir: Path,
    preview_out_dir: Path,
    *,
    widget_html_path: Path = WIDGET_HTML_PATH,
    widget_js_path: Path = WIDGET_JS_PATH,
) -> Dict[str, str]:
    """
    Read `pwa_public/index.html` and `pwa_public/links.html` READ-ONLY and write
    integrated Wave-B staging previews into `preview_out_dir`.
    """
    src_dir = Path(pwa_public_dir)
    out_dir = Path(preview_out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    widget_html = Path(widget_html_path).read_text(encoding="utf-8")
    widget_js = Path(widget_js_path).read_text(encoding="utf-8")

    # Copy JS into preview dir for local inspection
    js_out = out_dir / "drop_alert_widget.js"
    js_out.write_text(widget_js, encoding="utf-8")

    outputs: Dict[str, str] = {"widget_js": str(js_out)}
    for name in ("index.html", "links.html"):
        src_p = src_dir / name
        if src_p.is_file():
            raw = src_p.read_text(encoding="utf-8")
            spliced = splice_widget_into_html(raw, widget_html)
            dst_p = out_dir / name
            dst_p.write_text(spliced, encoding="utf-8")
            outputs[name] = str(dst_p)
    return outputs


# ---------------------------------------------------------------------------
# 4. Subscriber Deduplication & Safe JSON / CSV Export Helper
# ---------------------------------------------------------------------------


def _csv_formula_guard(value: str) -> str:
    """Neutralize CSV/Excel formula injection (`=`, `+`, `-`, `@`, tab, CR)."""
    s = str(value or "")
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


def normalize_firestore_subscribers(
    raw_records: Sequence[Mapping[str, Any]],
    *,
    track_filter: Optional[str] = None,
    active_only: bool = True,
) -> List[Dict[str, Any]]:
    """
    Normalize and deduplicate Firestore `drop_subscribers` records by lowercase email:
      - Merges opted-in tracks across repeat signups (union, canonical order).
      - Preserves earliest `created_at` and first-touch UTM attribution.
      - Drops malformed emails or non-consented rows.
    """
    merged: Dict[str, Dict[str, Any]] = {}

    for raw in raw_records:
        doc = decode_firestore_doc(raw)
        email = str(doc.get("email") or "").strip().lower()
        if not email or not EMAIL_RULE_RE.match(email):
            continue
        if doc.get("consent") is not True:
            continue
        status = str(doc.get("status") or "active").strip().lower()
        if active_only and status != "active":
            continue

        tracks = [t for t in (doc.get("tracks") or []) if isinstance(t, str) and t in ALLOWED_TRACKS]
        if not tracks:
            continue

        created_at = str(doc.get("created_at") or "").strip()
        day = str(doc.get("day") or created_at[:10]).strip()

        if email not in merged:
            merged[email] = {
                "email": email,
                "tracks": list(dict.fromkeys(tracks)),
                "status": status,
                "consent": True,
                "consent_version": str(doc.get("consent_version") or ""),
                "day": day,
                "created_at": created_at,
                "page_path": str(doc.get("page_path") or "/"),
                "landing_path": str(doc.get("landing_path") or doc.get("page_path") or "/"),
                "utm_source": str(doc.get("utm_source") or ""),
                "utm_medium": str(doc.get("utm_medium") or ""),
                "utm_campaign": str(doc.get("utm_campaign") or ""),
                "utm_content": str(doc.get("utm_content") or ""),
                "source_bucket": str(doc.get("source_bucket") or "direct"),
                "submissions": 1,
            }
        else:
            existing = merged[email]
            existing["submissions"] += 1
            # Union tracks in canonical order
            combined_tracks = set(existing["tracks"]) | set(tracks)
            existing["tracks"] = [t for t in ALLOWED_TRACKS if t in combined_tracks]
            # Preserve earliest first-touch timestamp & UTM
            if created_at and (not existing["created_at"] or created_at < existing["created_at"]):
                existing["created_at"] = created_at
                existing["day"] = day
                if doc.get("utm_source"):
                    existing["utm_source"] = str(doc.get("utm_source") or "")
                    existing["utm_medium"] = str(doc.get("utm_medium") or "")
                    existing["utm_campaign"] = str(doc.get("utm_campaign") or "")
                    existing["utm_content"] = str(doc.get("utm_content") or "")
                    existing["source_bucket"] = str(doc.get("source_bucket") or existing["source_bucket"])

    rows = sorted(merged.values(), key=lambda r: (r["created_at"], r["email"]))
    if track_filter:
        tf = track_filter.strip().lower()
        rows = [r for r in rows if tf in r["tracks"]]
    return rows


def summarize_subscriber_cohorts(subscribers: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Compute cohort breakdown by release track and attribution source bucket."""
    by_track = {t: 0 for t in ALLOWED_TRACKS}
    by_source: Dict[str, int] = {}
    by_campaign: Dict[str, int] = {}
    for sub in subscribers:
        for t in sub.get("tracks", []):
            if t in by_track:
                by_track[t] += 1
        src = str(sub.get("source_bucket") or sub.get("utm_source") or "direct")
        by_source[src] = by_source.get(src, 0) + 1
        camp = str(sub.get("utm_campaign") or "")
        if camp:
            by_campaign[camp] = by_campaign.get(camp, 0) + 1
    return {
        "total_unique_subscribers": len(subscribers),
        "by_track": by_track,
        "by_source": dict(sorted(by_source.items(), key=lambda kv: (-kv[1], kv[0]))),
        "by_campaign": dict(sorted(by_campaign.items(), key=lambda kv: (-kv[1], kv[0]))),
    }


def export_subscribers_json(
    raw_records: Sequence[Mapping[str, Any]],
    out_path: Optional[Path] = None,
    *,
    track_filter: Optional[str] = None,
) -> Dict[str, Any]:
    subs = normalize_firestore_subscribers(raw_records, track_filter=track_filter)
    payload = {
        "schema_version": "cd3d_drop_subscribers_export_v1",
        "track_filter": track_filter,
        "summary": summarize_subscriber_cohorts(subs),
        "subscribers": subs,
    }
    if out_path is not None:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def export_subscribers_csv(
    raw_records: Sequence[Mapping[str, Any]],
    out_path: Optional[Path] = None,
    *,
    track_filter: Optional[str] = None,
) -> str:
    subs = normalize_firestore_subscribers(raw_records, track_filter=track_filter)
    fieldnames = [
        "email",
        "tracks",
        "track_labels",
        "status",
        "consent_version",
        "day",
        "created_at",
        "source_bucket",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_content",
        "landing_path",
        "page_path",
        "submissions",
    ]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    for sub in subs:
        row = {
            "email": _csv_formula_guard(sub["email"]),
            "tracks": "|".join(sub["tracks"]),
            "track_labels": ", ".join(TRACK_LABELS.get(t, t) for t in sub["tracks"]),
            "status": _csv_formula_guard(sub["status"]),
            "consent_version": _csv_formula_guard(sub["consent_version"]),
            "day": _csv_formula_guard(sub["day"]),
            "created_at": _csv_formula_guard(sub["created_at"]),
            "source_bucket": _csv_formula_guard(sub["source_bucket"]),
            "utm_source": _csv_formula_guard(sub["utm_source"]),
            "utm_medium": _csv_formula_guard(sub["utm_medium"]),
            "utm_campaign": _csv_formula_guard(sub["utm_campaign"]),
            "utm_content": _csv_formula_guard(sub["utm_content"]),
            "landing_path": _csv_formula_guard(sub["landing_path"]),
            "page_path": _csv_formula_guard(sub["page_path"]),
            "submissions": str(sub["submissions"]),
        }
        writer.writerow(row)
    csv_text = buf.getvalue()
    if out_path is not None:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(csv_text, encoding="utf-8")
    return csv_text
