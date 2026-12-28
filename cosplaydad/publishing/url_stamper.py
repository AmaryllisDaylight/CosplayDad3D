#!/usr/bin/env python3
"""
Post-Publish Live MakerWorld URL Stamper (`stamp_makerworld_url.py`)
====================================================================
Because `MakerWorld_Ready/`, `Instagram_Ready/`, and `Facebook_And_Community_Ready/`
are generated *before* hitting Publish on MakerWorld, run this lightweight CLI right
after publishing to idempotently stamp the live `/en/models/...` URL everywhere:

    python scripts/stamp_makerworld_url.py <MODEL_FOLDER_OR_ID> <LIVE_MAKERWORLD_MODEL_URL> [--dm-keyword KEYWORD]

Idempotent Actions:
1. Validates that the URL is a genuine MakerWorld model page (`https://makerworld.com/.../models/...`),
   never a raw `.scad`, `.stl`, `.3mf`, or file-download link.
2. Injects/updates the exact live MakerWorld URL inside
   `Facebook_And_Community_Ready/00_FACEBOOK_GROUP_BRAG_GUIDE.docx` (status box + Variant A & B
   1st-comment blocks) while keeping all main post bodies 100% URL-free.
3. Injects/updates a clean `"$5/Day Desktop Meta Ads Manager & Story Checklist"` table inside
   `Instagram_Ready/00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx` (Learn More URL + PC Ads Manager
   reminder avoiding Apple's 30% iOS fee, Story Link Sticker URL + label, and Comment-to-DM
   keyword + mobile `Collect / Save` reply copy).
4. Prepends or updates the model card at the top of
   `08_Instagram_Advertising_And_MakerWorld_Funnel/MakerWorld_Bio_Link_Hub_Preview.html`
   (and syncs `c:\P\CosplayDad3D\pwa_public\links.html`), plus logs the live URL in
   `08_Instagram_Advertising_And_MakerWorld_Funnel/live_makerworld_links.json`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import shutil
import sys
from pathlib import Path

import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Pt, RGBColor

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.publishing.facebook_community import (
    URL_DETECTOR_RE,
    URL_PLACEHOLDER,
    build_facebook_ready,
    extract_model_specs,
    resolve_model_folder,
)
from cosplaydad.seo.links_hub_seo import (
    card_meta_from_specs,
    load_registry_models,
    upgrade_existing_links_html,
)

MAKERWORLD_MODEL_URL_RE = re.compile(
    r"^https://(?:www\.)?makerworld\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?models/\d+[^\s]*$",
    re.IGNORECASE,
)

RAW_FILE_EXT_RE = re.compile(
    r"\.(?:scad|stl|3mf|step|stp|obj|zip|gcode|ino|pdf)(?:$|[?#])",
    re.IGNORECASE,
)

EXISTING_MW_URL_OR_TOKEN_RE = re.compile(
    r"(?:\[PASTE_LIVE_MAKERWORLD_URL_HERE\]|https://(?:www\.)?makerworld\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?models/[^\s)]+)",
    re.IGNORECASE,
)

IG_CHECKLIST_HEADING = "$5/Day Desktop Meta Ads Manager & Story Checklist (Live Post-Publish Links)"
IG_TABLE_HEADER_TAG = "Channel / Funnel Step"

DEFAULT_KEYWORDS: dict[str, str] = {
    "MW_18": "BAUBLE",
    "MW_19": "CATBUTT",
    "MW_30": "ORNAMENT",
    "MW_35": "GRENADE",
    "MW_60": "LANTERN",
    "MW_69": "SNOWFLAKE",
    "MW_70": "CRADLE",
    "01_Universal_Miniature_Bases": "BASES",
    "02_Parametric_Movement_Trays": "TRAYS",
    "03_Base_Size_Converters": "REBASE",
    "04_Display_Plinths_And_Flight_Stands": "PLINTH",
    "Hype_Chain_Bail": "CHAIN",
}


def validate_makerworld_model_url(raw_url: str) -> str:
    """Validate and normalize a live MakerWorld model page URL."""
    url = raw_url.strip()
    if url.lower().startswith("http://"):
        url = "https://" + url[7:]

    if RAW_FILE_EXT_RE.search(url) or "/download" in url.lower() or "/api/" in url.lower():
        raise ValueError(
            f"Rejected raw file / download URL: '{raw_url}'.\n"
            "Always link to the MakerWorld model page (https://makerworld.com/en/models/<ID>-<slug>), "
            "never a raw .scad/.stl/.3mf file!"
        )

    if not MAKERWORLD_MODEL_URL_RE.match(url):
        raise ValueError(
            f"Invalid MakerWorld model page URL: '{raw_url}'.\n"
            "Expected format: https://makerworld.com/en/models/<numeric_id>-<slug>"
        )
    return url


def infer_dm_keyword(short_id: str, folder_name: str, existing_kw: str | None = None) -> str:
    if existing_kw:
        return existing_kw.strip().upper()
    if folder_name in DEFAULT_KEYWORDS:
        return DEFAULT_KEYWORDS[folder_name]
    if short_id in DEFAULT_KEYWORDS:
        return DEFAULT_KEYWORDS[short_id]

    cleaned = re.sub(r"^MW_\d+[A-Z]*_", "", folder_name, flags=re.IGNORECASE)
    words = [w.upper() for w in re.split(r"[^A-Za-z0-9]+", cleaned) if len(w) >= 3]
    stop = {"THE", "AND", "FOR", "WITH", "KIT", "SET", "PARAMETRIC", "UNIVERSAL", "CHRISTMAS"}
    meaningful = [w for w in words if w not in stop]
    return (meaningful[0] if meaningful else short_id.replace("_", ""))[:14]


def load_or_init_registry(funnel_dir: Path) -> tuple[Path, dict]:
    """Load `live_makerworld_links.json`, pre-seeding known live models on initial creation."""
    funnel_dir.mkdir(parents=True, exist_ok=True)
    reg_path = funnel_dir / "live_makerworld_links.json"
    if reg_path.exists():
        try:
            data = json.loads(reg_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("models"), dict):
                return reg_path, data
        except Exception:
            pass

    seeded = {
        "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "profile_url": "https://makerworld.com/en/@CosplayDad3D",
        "models": {
            "01_Universal_Miniature_Bases": {
                "short_id": "TABLETOP_01",
                "mw_title": "Universal Miniature Bases (15–170mm)",
                "url": "https://makerworld.com/en/models/3713706-universal-miniature-bases-generator-15-170mm",
                "dm_keyword": "BASES",
                "archetype": "utility_parametric",
                "tag_line": "Part 01 • Live Customizer",
                "desc_line": "Round, Oval, Square, Rect & Hex + Penny Weight & Magnet Pockets",
                "emoji": "🎲",
                "updated_at": "2026-12-05T00:00:00",
            },
            "03_Base_Size_Converters": {
                "short_id": "TABLETOP_03",
                "mw_title": "Snap-Fit Base Size Converters (15–160mm)",
                "url": "https://makerworld.com/en/models/3714660-parametric-miniature-base-size-converters-rings",
                "dm_keyword": "REBASE",
                "archetype": "utility_parametric",
                "tag_line": "Part 03 • Live Customizer",
                "desc_line": "Upgrade or cross-convert painted minis without ripping bases off!",
                "emoji": "🔧",
                "updated_at": "2026-12-05T00:00:00",
            },
        },
    }
    reg_path.write_text(json.dumps(seeded, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return reg_path, seeded


def _replace_url_in_paragraph(para, live_url: str) -> bool:
    full_txt = para.text
    if not EXISTING_MW_URL_OR_TOKEN_RE.search(full_txt):
        return False
    new_txt = EXISTING_MW_URL_OR_TOKEN_RE.sub(live_url, full_txt)
    if new_txt == full_txt:
        return False
    # Preserve simple formatting by updating run text if single-run or rebuilding cleanly
    if len(para.runs) == 1:
        para.runs[0].text = new_txt
    else:
        replaced_in_run = False
        for r in para.runs:
            if EXISTING_MW_URL_OR_TOKEN_RE.search(r.text):
                r.text = EXISTING_MW_URL_OR_TOKEN_RE.sub(live_url, r.text)
                replaced_in_run = True
        if not replaced_in_run:
            para.text = new_txt
    return True


def update_facebook_brag_docx(model_dir: Path, live_url: str, drive_root: Path) -> Path:
    """Idempotently inject/update `live_url` in `Facebook_And_Community_Ready/00_FACEBOOK_GROUP_BRAG_GUIDE.docx`."""
    fb_docx = model_dir / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if not fb_docx.exists():
        # Auto-build Facebook kit (which reads the newly saved registry URL!)
        res = build_facebook_ready(model_dir, drive_root=drive_root)
        return Path(res["docx_path"])

    doc = docx.Document(fb_docx)
    for para in doc.paragraphs:
        _replace_url_in_paragraph(para, live_url)

    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    _replace_url_in_paragraph(para, live_url)

    # Verify zero URLs leaked into any MAIN POST BODY block
    paras = [p.text.strip() for p in doc.paragraphs]
    i = 0
    while i < len(paras):
        if "MAIN POST BODY" in paras[i]:
            # Find next `--- START COPY ---` .. `--- END COPY ---`
            j = i + 1
            while j < len(paras) and paras[j] != "--- START COPY ---":
                j += 1
            k = j + 1
            body_chunks: list[str] = []
            while k < len(paras) and paras[k] != "--- END COPY ---":
                body_chunks.append(paras[k])
                k += 1
            joined_body = "\n".join(body_chunks)
            m = URL_DETECTOR_RE.search(joined_body)
            if m:
                raise RuntimeError(f"Safety check failed: URL '{m.group(0)}' found inside FB Main Post Body!")
            i = k
        i += 1

    doc.save(fb_docx)
    return fb_docx


def _shade_cell(cell, hex_fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    for old in list(tc_pr.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}shd")):
        tc_pr.remove(old)
    tc_pr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_fill}"/>'))


def update_instagram_instructions_docx(
    model_dir: Path,
    short_id: str,
    mw_title: str,
    live_url: str,
    dm_keyword: str,
) -> Path:
    """
    Idempotently adds or updates the `"$5/Day Desktop Meta Ads Manager & Story Checklist"`
    box inside `Instagram_Ready/00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx`.
    """
    ig_dir = model_dir / "Instagram_Ready"
    ig_dir.mkdir(parents=True, exist_ok=True)
    ig_docx = ig_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"

    if ig_docx.exists():
        doc = docx.Document(ig_docx)
    else:
        doc = docx.Document()
        norm = doc.styles["Normal"]
        norm.font.name = "Calibri"
        norm.font.size = Pt(11)
        h1 = doc.add_heading(f"{short_id} — Instagram Post, Story & $5/Day Ad Guide", level=1)
        h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    short_sticker_title = mw_title.split(" - ")[0].split(" — ")[0].strip().upper()
    if len(short_sticker_title) > 28:
        short_sticker_title = short_sticker_title[:28].rsplit(" ", 1)[0]
    sticker_label = f"FREE {short_sticker_title} STL"

    dm_reply_copy = (
        f"Here is the direct link to the free {mw_title} STL + Bambu Studio .3mf profile on MakerWorld:\n"
        f"{live_url}\n\n"
        f"📱 Scrolling on your phone? Tap 'Collect / Save' on MakerWorld so it syncs automatically "
        f"and is waiting in Bambu Studio when you sit down at your PC!"
    )

    checklist_rows = [
        (
            "1. $5/Day Paid Ad ('Use Existing Post -> Learn More' URL)",
            f"Destination URL: {live_url}\n"
            "• CRITICAL PC RULE: Always launch in Chrome/Edge on PC Meta Ads Manager (adsmanager.facebook.com) — "
            "NEVER tap 'Boost Post' inside the iOS Instagram app (avoids Apple's 30% App Store fee AND unlocks "
            "'Define Further: AND Must Also Match -> 3D printing / Bambu Lab' targeting!).\n"
            "• Setup: Traffic -> Landing Page Views -> Ad Setup: 'Use Existing Post' -> CTA Button: 'Learn More'.",
        ),
        (
            "2. Instagram Story Link Sticker",
            f"Sticker URL: {live_url}\n"
            f"Custom Sticker Text: {sticker_label}\n"
            "• Share your Reel or Carousel Slide 01 to Stories, tap Sticker -> Link, paste the URL & custom label above, "
            "and pin to a Profile Highlight!",
        ),
        (
            f"3. Comment-to-DM Keyword ('{dm_keyword}') & Reply Copy",
            f"Trigger Keyword: {dm_keyword}   (Tell viewers: \"Comment '{dm_keyword}' and I'll DM you the direct MakerWorld link!\")\n\n"
            f"--- START COPY ---\n{dm_reply_copy}\n--- END COPY ---",
        ),
    ]

    # Check if our checklist table already exists for idempotent in-place update
    target_tbl = None
    for tbl in doc.tables:
        if tbl.rows and len(tbl.rows[0].cells) >= 2:
            if tbl.rows[0].cells[0].text.strip() == IG_TABLE_HEADER_TAG:
                target_tbl = tbl
                break

    if target_tbl is None:
        has_heading = any("$5/Day Desktop Meta Ads Manager" in p.text for p in doc.paragraphs)
        if not has_heading:
            h2 = doc.add_heading(IG_CHECKLIST_HEADING, level=2)
            h2.runs[0].font.color.rgb = RGBColor(193, 53, 132)
        target_tbl = doc.add_table(rows=1 + len(checklist_rows), cols=2)
        target_tbl.style = "Table Grid"
    else:
        while len(target_tbl.rows) < 1 + len(checklist_rows):
            target_tbl.add_row()

    # Populate header row
    hdr_cells = target_tbl.rows[0].cells
    hdr_cells[0].text = IG_TABLE_HEADER_TAG
    hdr_cells[1].text = "Exact Live MakerWorld Link, Label & Copy-Paste Settings"
    for c in hdr_cells:
        _shade_cell(c, "FCE7F3")
        for r in c.paragraphs[0].runs:
            r.bold = True

    # Populate data rows
    for idx, (col0, col1) in enumerate(checklist_rows, start=1):
        rc = target_tbl.rows[idx].cells
        _shade_cell(rc[0], "FFFBFD")
        _shade_cell(rc[1], "FFFFFF")
        rc[0].text = col0
        rc[0].paragraphs[0].runs[0].bold = True
        rc[1].text = col1

    doc.save(ig_docx)
    return ig_docx


def _card_meta_for_specs(specs, dm_keyword: str, folder_name: str = "") -> tuple[str, str, str]:
    """Return `(emoji, tag_line, desc_line)` via the deterministic 8-Collection hub classifier."""
    return card_meta_from_specs(specs, dm_keyword, folder_name=folder_name)


ANALYTICS_SCRIPT_TAG = '<script src="/analytics.js" defer></script>'

_RETIRED_ACCESSORIES_CARD_RE = re.compile(
    r'\n?\s*<a\b[^>]*href=["\'][^"\']*accessories\.html["\'][^>]*>.*?</a>\s*',
    re.IGNORECASE | re.DOTALL,
)


def _strip_retired_velvetcaliper_cards(html_text: str) -> str:
    """Enforce VelvetCaliper paid-catalog firewall: never allow retired accessories.html links in bio hub."""
    return _RETIRED_ACCESSORIES_CARD_RE.sub("\n\n    ", html_text)


def _seo_upgrade_hub_html(html_text: str, funnel_dir: Path) -> str:
    """Re-render the hub as the categorized 8-Collection SEO page (canonical, OG, JSON-LD)."""
    reg_path = Path(funnel_dir) / "live_makerworld_links.json"
    if not reg_path.is_file():
        return html_text
    reg_models = load_registry_models(reg_path)
    if not reg_models:
        return html_text
    return upgrade_existing_links_html(html_text, registry_models=reg_models)


def _mirror_hub_html_to_pwa(hub_path: Path, workspace_root: Path) -> Path | None:
    """Mirror `MakerWorld_Bio_Link_Hub_Preview.html` into `pwa_public/links.html` with analytics enabled."""
    pwa_dir = workspace_root / "pwa_public"
    if not pwa_dir.exists():
        return None
    pwa_links = pwa_dir / "links.html"
    content = _seo_upgrade_hub_html(
        _strip_retired_velvetcaliper_cards(hub_path.read_text(encoding="utf-8")),
        hub_path.parent,
    )
    if "/analytics.js" not in content:
        if "</body>" in content:
            content = content.replace("</body>", f"  {ANALYTICS_SCRIPT_TAG}\n</body>", 1)
        else:
            content = content + f"\n{ANALYTICS_SCRIPT_TAG}\n"
    pwa_links.write_text(content, encoding="utf-8")
    return pwa_links


def update_bio_link_hub_html(
    funnel_dir: Path,
    workspace_root: Path,
    folder_name: str,
    mw_title: str,
    live_url: str,
    emoji: str,
    tag_line: str,
    desc_line: str,
) -> list[Path]:
    """
    Idempotently prepends or updates the card for `folder_name` right at the top of
    `MakerWorld_Bio_Link_Hub_Preview.html` (right below the primary profile card)
    and mirrors it to `pwa_public/links.html`.
    """
    hub_path = funnel_dir / "MakerWorld_Bio_Link_Hub_Preview.html"
    if not hub_path.exists():
        raise FileNotFoundError(f"Bio Link Hub HTML not found at {hub_path}")

    raw_html = hub_path.read_text(encoding="utf-8")

    # Remove any existing card for this `data-model="<folder_name>"` OR matching `href="<live_url>"`
    card_pattern = re.compile(
        r"\s*<a\s+class=\"btn\"[^>]*>(?:(?!</a\s*>).)*?</a\s*>",
        re.IGNORECASE | re.DOTALL,
    )

    def _should_remove(match: re.Match) -> bool:
        block = match.group(0)
        if f'data-model="{folder_name}"' in block:
            return True
        if f'href="{live_url}"' in block:
            return True
        if html.escape(mw_title) in block:
            return True
        return False

    cleaned_html = card_pattern.sub(lambda m: "" if _should_remove(m) else m.group(0), raw_html)

    new_card = (
        f'\n\n    <a class="btn" data-model="{html.escape(folder_name)}" '
        f'href="{html.escape(live_url)}" target="_blank" rel="noopener">\n'
        f'      <div class="btn-tag">{html.escape(tag_line)}</div>\n'
        f'      <div class="btn-title">{emoji} {html.escape(mw_title)}</div>\n'
        f'      <div class="btn-desc">{html.escape(desc_line)}</div>\n'
        f'    </a>'
    )

    # Insert right after `<a class="btn primary" ...>...</a>` so newest release sits right at the top!
    primary_re = re.compile(
        r"(<a\s+class=\"btn\s+primary\"[^>]*>.*?</a\s*>)",
        re.IGNORECASE | re.DOTALL,
    )
    if primary_re.search(cleaned_html):
        updated_html = primary_re.sub(r"\1" + new_card.replace("\\", "\\\\"), cleaned_html, count=1)
    else:
        updated_html = cleaned_html.replace("</div>\n</body>", f"{new_card}\n  </div>\n</body>")

    hub_path.write_text(_seo_upgrade_hub_html(updated_html, funnel_dir), encoding="utf-8")
    updated_paths = [hub_path]

    # Sync deploy-ready mirror into `pwa_public/links.html` for `https://cosplaydad3d.web.app/links.html`
    pwa_links = _mirror_hub_html_to_pwa(hub_path, workspace_root)
    if pwa_links is not None:
        updated_paths.append(pwa_links)

    return updated_paths


def remove_bio_link_hub_card(
    funnel_dir: Path,
    workspace_root: Path,
    folder_name: str,
    stale_url: str | None = None,
) -> list[Path]:
    """
    Idempotently remove a model card from `MakerWorld_Bio_Link_Hub_Preview.html`
    (e.g. when a listing is marked RESTRICTED/VERIFYING) and mirror to `pwa_public/links.html`.
    """
    hub_path = funnel_dir / "MakerWorld_Bio_Link_Hub_Preview.html"
    if not hub_path.exists():
        return []

    raw_html = hub_path.read_text(encoding="utf-8")
    card_pattern = re.compile(
        r"\s*<a\s+class=\"btn\"[^>]*>(?:(?!</a\s*>).)*?</a\s*>",
        re.IGNORECASE | re.DOTALL,
    )

    def _should_remove(match: re.Match) -> bool:
        block = match.group(0)
        if f'data-model="{folder_name}"' in block:
            return True
        if stale_url and stale_url in block:
            return True
        return False

    cleaned_html = card_pattern.sub(lambda m: "" if _should_remove(m) else m.group(0), raw_html)
    updated_paths: list[Path] = []
    if cleaned_html != raw_html:
        hub_path.write_text(_seo_upgrade_hub_html(cleaned_html, funnel_dir), encoding="utf-8")
        updated_paths.append(hub_path)

    pwa_dir = workspace_root / "pwa_public"
    if pwa_dir.exists():
        pwa_links = pwa_dir / "links.html"
        if updated_paths or (pwa_links.exists() and (folder_name in pwa_links.read_text(encoding="utf-8", errors="ignore") or (stale_url and stale_url in pwa_links.read_text(encoding="utf-8", errors="ignore")))):
            mirrored = _mirror_hub_html_to_pwa(hub_path, workspace_root)
            if mirrored is not None:
                updated_paths.append(mirrored)

    return updated_paths


def scrub_url_from_guides(model_dir: Path, stale_url: str) -> list[Path]:
    """Replace an invalidated/restricted URL in FB & IG `.docx` guides back to placeholder."""
    if not stale_url:
        return []
    touched: list[Path] = []
    for rel in (
        Path("Facebook_And_Community_Ready") / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx",
        Path("Instagram_Ready") / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx",
    ):
        dp = model_dir / rel
        if not dp.is_file():
            continue
        try:
            doc = docx.Document(dp)
        except Exception:
            continue
        changed = False
        for para in doc.paragraphs:
            if stale_url in para.text:
                if len(para.runs) == 1:
                    para.runs[0].text = para.runs[0].text.replace(stale_url, URL_PLACEHOLDER)
                else:
                    hit = False
                    for r in para.runs:
                        if stale_url in r.text:
                            r.text = r.text.replace(stale_url, URL_PLACEHOLDER)
                            hit = True
                    if not hit:
                        para.text = para.text.replace(stale_url, URL_PLACEHOLDER)
                changed = True
        for tbl in doc.tables:
            for row in tbl.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        if stale_url in para.text:
                            if len(para.runs) == 1:
                                para.runs[0].text = para.runs[0].text.replace(stale_url, URL_PLACEHOLDER)
                            else:
                                hit = False
                                for r in para.runs:
                                    if stale_url in r.text:
                                        r.text = r.text.replace(stale_url, URL_PLACEHOLDER)
                                        hit = True
                                if not hit:
                                    para.text = para.text.replace(stale_url, URL_PLACEHOLDER)
                            changed = True
        if changed:
            doc.save(dp)
            touched.append(dp)
    return touched


def stamp_makerworld_url(
    target: str,
    raw_url: str,
    dm_keyword: str | None = None,
    drive_root: Path | None = None,
    workspace_root: Path | None = None,
    short_id_override: str | None = None,
    title_override: str | None = None,
    publish_date: str | None = None,
    publish_notes: str | None = None,
    run_downstream_sync: bool = True,
) -> dict[str, object]:
    root = drive_root or find_drive_root()
    ws_root = workspace_root or find_workspace_root()
    live_url = validate_makerworld_model_url(raw_url)
    model_dir = resolve_model_folder(target, drive_root=root)

    funnel_dir = root / "08_Instagram_Advertising_And_MakerWorld_Funnel"
    reg_path, reg_data = load_or_init_registry(funnel_dir)

    existing_entry = reg_data["models"].get(model_dir.name, {})
    specs = extract_model_specs(model_dir, drive_root=root)
    final_short_id = (short_id_override or "").strip() or specs.short_id
    final_title = (title_override or "").strip() or specs.mw_title
    final_kw = infer_dm_keyword(
        final_short_id,
        model_dir.name,
        existing_kw=dm_keyword or existing_entry.get("dm_keyword"),
    )
    emoji, tag_line, desc_line = _card_meta_for_specs(specs, final_kw, folder_name=model_dir.name)

    now_iso = dt.datetime.now().isoformat(timespec="seconds")
    reg_data["updated_at"] = now_iso
    reg_data["models"][model_dir.name] = {
        "short_id": final_short_id,
        "mw_title": final_title,
        "url": live_url,
        "dm_keyword": final_kw,
        "archetype": specs.archetype,
        "tag_line": tag_line,
        "desc_line": desc_line,
        "emoji": emoji,
        "updated_at": now_iso,
    }
    reg_path.write_text(json.dumps(reg_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fb_docx = update_facebook_brag_docx(model_dir, live_url, drive_root=root)
    ig_docx = update_instagram_instructions_docx(
        model_dir=model_dir,
        short_id=specs.short_id,
        mw_title=final_title,
        live_url=live_url,
        dm_keyword=final_kw,
    )
    html_paths: list[Path] = []
    if (funnel_dir / "MakerWorld_Bio_Link_Hub_Preview.html").exists():
        html_paths = update_bio_link_hub_html(
            funnel_dir=funnel_dir,
            workspace_root=ws_root,
            folder_name=model_dir.name,
            mw_title=final_title,
            live_url=live_url,
            emoji=emoji,
            tag_line=tag_line,
            desc_line=desc_line,
        )

    # Keep pipeline_state.json, MAKERWORLD_STATUS_TRACKER.md, and cosplaydad_models.json in sync!
    state_path = root / "pipeline_state.json"
    if state_path.exists():
        try:
            st_data = json.loads(state_path.read_text(encoding="utf-8"))
            st_models = st_data.setdefault("models", {})
            entry = st_models.setdefault(model_dir.name, {})
            entry["completed"] = True
            entry["published_mw"] = True
            entry["publish_status"] = "LIVE"
            entry["printed"] = True
            entry["shot_emberstage"] = True
            entry.setdefault("completed_date", publish_date or dt.date.today().isoformat())
            if publish_date:
                entry["publish_date"] = publish_date
            if publish_notes:
                entry["publish_notes"] = publish_notes
            entry["makerworld_url"] = live_url
            entry["makerworld_title"] = final_title
            st_data["updated_at"] = dt.datetime.now().isoformat(timespec="seconds")
            state_path.write_text(json.dumps(st_data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception as exc:
            print(f"[WARN] Could not update pipeline_state.json: {exc}")

    if run_downstream_sync:
        try:
            from cosplaydad.ops.command_center import export_makerworld_tracker_md
            export_makerworld_tracker_md()
        except Exception:
            pass

        try:
            from cosplaydad.media.emberstage_ingest import sync_catalog_to_emberstage
            sync_catalog_to_emberstage()
        except Exception:
            pass

        # Keep pwa_public/catalog.json in sync with newly stamped MakerWorld URLs
        try:
            from cosplaydad.catalog.sync_support import sync_catalog
            sync_catalog()
        except Exception:
            pass

    return {
        "model_dir": model_dir,
        "short_id": specs.short_id,
        "mw_title": final_title,
        "live_url": live_url,
        "dm_keyword": final_kw,
        "fb_docx": fb_docx,
        "ig_docx": ig_docx,
        "registry_path": reg_path,
        "html_paths": html_paths,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Idempotently stamp a live MakerWorld model page URL across FB Guide, IG Guide, Bio Link Hub HTML, and JSON registry."
    )
    parser.add_argument(
        "model",
        help="Model folder or short ID (e.g. MW_19, MW_60, MW_69, MW_70)",
    )
    parser.add_argument(
        "url",
        help="Live MakerWorld model URL (https://makerworld.com/en/models/...)",
    )
    parser.add_argument(
        "--dm-keyword",
        default=None,
        help="Optional Comment-to-DM trigger keyword (e.g. CATBUTT, LANTERN, SNOWFLAKE)",
    )
    args = parser.parse_args()

    res = stamp_makerworld_url(args.model, args.url, dm_keyword=args.dm_keyword)
    print(f"[OK] Stamped live MakerWorld URL for {res['model_dir'].name}")
    print(f"     Live URL   : {res['live_url']}")
    print(f"     DM Keyword : {res['dm_keyword']}")
    print(f"     FB Guide   : {res['fb_docx']}")
    print(f"     IG Guide   : {res['ig_docx']}")
    print(f"     Registry   : {res['registry_path']}")
    for hp in res["html_paths"]:
        print(f"     Bio Hub    : {hp}")


if __name__ == "__main__":
    main()
