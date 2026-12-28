#!/usr/bin/env python3
"""
@CosplayDad3D Static SEO Pre-Renderer & Technical SEO Compiler (`pwa_seo_compiler`)
===================================================================================
Deterministic, idempotent Static Site SEO Pre-Renderer for `https://cosplaydad3d.web.app`
(or any custom origin via `site_origin` / `CD3D_SITE_ORIGIN`).

Turns empty `"Loading Model..."` / `"Loading 3D models..."` JavaScript shells in
`pwa_public/` into rich, Google-crawlable static HTML + `robots.txt` + `sitemap.xml`
+ Schema.org JSON-LD structured data while preserving 100% of existing client-side
JS interactivity (`model.js` and `app.js`).

Wave A safety: accepts explicit `src_dir` (read-only `pwa_public/`) and `out_dir`
(staging preview directory) so source files are NEVER modified unless explicitly
targeted during integration.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup
from PIL import Image

from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS

DEFAULT_SITE_ORIGIN = "https://cosplaydad3d.web.app"
MAKERWORLD_PROFILE_URL = "https://makerworld.com/en/@cosplaydad3d"
INSTAGRAM_PROFILE_URL = "https://instagram.com/cosplaydad3d"

VOID_HTML_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)

# Personal name privacy scrubber patterns (public brand = @CosplayDad3D / GrimDad only)
_PRIVACY_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\s*\(\s*Kevin\s+McKinney\s*\)", re.I), ""),
    (re.compile(r"\bKevin\s+McKinney\b", re.I), "@CosplayDad3D"),
    (re.compile(r"\bMcKinney\b", re.I), "@CosplayDad3D"),
    (re.compile(r"\bKevin's\b", re.I), "@CosplayDad3D's"),
    (re.compile(r"\bKevin\b", re.I), "@CosplayDad3D"),
)

# Safe semantic replacements for catalog strings that happen to hit IP red-list tokens
_IP_SAFE_REPLACEMENTS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\barcane\s+glow\b", re.I), "mystic glow"),
    (re.compile(r"\barcane\b", re.I), "mystic"),
)

# Forbidden Nora / VelvetCaliper firewall tokens (never emitted in CosplayDad3D outputs)
VELVET_FIREWALL_TOKENS: Tuple[str, ...] = (
    "velvetcaliper",
    "velvet caliper",
    "accessories.html",
    "cosplay_accessories_catalog.json",
    "cults3d",
    "cults 3d",
    "vc_01",
    "vc_02",
    "vc_03",
    "vc_04",
    "vc_11",
    "vc_100",
    "vc_101",
    "vc_109",
)

# Workshop series cards mirrored from `app.js` for zero-blank static pre-rendering
WORKSHOP_SERIES_CARDS: Tuple[Dict[str, str], ...] = (
    {
        "badge": "3-KIT PROP ECOSYSTEM",
        "title": 'MW_60 Flinn\'s Lantern (Std, 19" XL & Hook)',
        "desc": '13.1" handheld carry, 19" Grand XL display, and slide-lock wall sconce with 1.64mm zero-grid diffusers & USB-C pass-through.',
        "img": "/images/showcase_lantern_family.jpg",
    },
    {
        "badge": "WEARABLE COSPLAY ARMOR",
        "title": "Forearm Bracers & Shoulder Pauldrons",
        "desc": "Watertight 5mm+ anatomical shells, flared wrist cuffs, recessed 1-inch bracer strap slots, and 3-point pauldron footman bridges.",
        "img": "/images/showcase_kraken_bracer.jpg",
    },
    {
        "badge": "ILLUMINATED PROPS",
        "title": "EmberCore 3-Layer LED Armor & Relics",
        "desc": "Millimeter-matched outer openwork shell + 0.8mm snap diffuser + 10mm optical air-gap backplate synced via ESP-NOW.",
        "img": "/images/showcase_grenade_glow.jpg",
    },
    {
        "badge": "MASKS, PROPS & DECOR",
        "title": "Cosplay Masks, Wig Clasps & Book Dragons",
        "desc": "Adult-contoured cosplay masks (Dottore, Dainsleif, Xiao) with wig-safe clasp rigs plus support-clean shelf perchers & book dragons.",
        "img": "/images/showcase_elven_bracer.jpg",
    },
    {
        "badge": "STUDIO HARDWARE",
        "title": "EmberStage Pi 5 + OAK-D Photo Rig",
        "desc": '3D-printed SK6812 RGBNW softboxes, weighted barn-door rim towers, Pi 5 7" console, and Sparkle Motion Mini #6160 DMA code.',
        "img": "/images/showcase_emberstage_rig.jpg",
    },
    {
        "badge": "PARAMETRIC & OPENSCAD",
        "title": "Tabletop Bases, Mini Books & Hype Chains",
        "desc": "Customizable GrimDad miniature bases, snap-fit converters, movement trays, mini book keychains, 4-in-1 chainmail & AMS team chains.",
        "img": "/images/showcase_tabletop_plinths.jpg",
    },
)

# Idempotent HTML marker block registry
def _marker_pair(block_name: str) -> Tuple[str, str]:
    key = block_name.upper()
    return f"<!-- CD3D-SEO:{key}:START -->", f"<!-- CD3D-SEO:{key}:END -->"


def strip_marked_block(doc: str, block_name: str) -> str:
    """Remove a previously spliced `CD3D-SEO:<NAME>` block cleanly without altering surrounding indentation."""
    start_m, end_m = _marker_pair(block_name)
    return re.sub(
        rf"[ \t]*{re.escape(start_m)}.*?{re.escape(end_m)}[ \t]*\n?",
        "",
        doc,
        flags=re.S,
    )


def format_marked_block(block_name: str, body: str, indent: str = "  ") -> str:
    """Wrap generated HTML snippet in deterministic idempotent start/end markers."""
    start_m, end_m = _marker_pair(block_name)
    return f"{indent}{start_m}\n{body.rstrip()}\n{indent}{end_m}\n"


def append_marked_block_in_element(
    doc: str,
    element_id: str,
    block_name: str,
    body: str,
    indent: str = "        ",
    closing_indent: str = "      ",
) -> str:
    """Idempotently splice a marked HTML block at the end of element `id == element_id`."""
    norm = strip_marked_block(doc.replace("\r\n", "\n"), block_name)
    finder = _ElementSpanFinder(norm, target_id=element_id)
    finder.feed(norm)
    if finder.found is None:
        raise ValueError(f"Element id={element_id!r} not found in HTML template")
    _, _, inner_e, _ = finder.found
    prefix = norm[:inner_e].rstrip(" \t\n")
    spliced = f"\n\n{format_marked_block(block_name, body, indent=indent)}{closing_indent}"
    return prefix + spliced + norm[inner_e:]


def insert_marked_block_after_pattern(
    doc: str,
    anchor_pattern: str,
    block_name: str,
    body: str,
    indent: str = "    ",
) -> str:
    """Idempotently splice a marked HTML block immediately after a regex anchor line."""
    norm = strip_marked_block(doc.replace("\r\n", "\n"), block_name)
    m = re.search(anchor_pattern, norm, flags=re.S | re.I)
    if not m:
        return norm
    prefix = norm[: m.end()].rstrip(" \t\n")
    suffix = norm[m.end() :].lstrip("\n")
    spliced = f"\n\n{format_marked_block(block_name, body, indent=indent)}\n"
    return prefix + spliced + suffix


def normalize_origin(site_origin: Optional[str] = None) -> str:
    """Resolve and normalize site origin (explicit arg > CD3D_SITE_ORIGIN env > default)."""
    raw = (site_origin or os.environ.get("CD3D_SITE_ORIGIN") or DEFAULT_SITE_ORIGIN).strip()
    if not raw:
        raw = DEFAULT_SITE_ORIGIN
    raw = raw.rstrip("/")
    if not re.match(r"^https?://[^/\s]+$", raw, re.I):
        raise ValueError(f"Invalid site_origin: {raw!r}")
    return raw


def scrub_privacy_text(text: str) -> str:
    """Remove personal real name from public website copy / JSON-LD."""
    out = str(text or "")
    for pat, repl in _PRIVACY_PATTERNS:
        out = pat.sub(repl, out)
    return out


def sanitize_public_text(text: str) -> str:
    """Apply both privacy scrubbing and IP-safe text normalization for public SEO output."""
    out = scrub_privacy_text(text)
    for pat, repl in _IP_SAFE_REPLACEMENTS:
        out = pat.sub(repl, out)
    return out


def is_velvet_firewalled(text: str) -> bool:
    """Return True if text contains any VelvetCaliper / Nora firewall token."""
    low = str(text or "").lower()
    return any(tok in low for tok in VELVET_FIREWALL_TOKENS)


def has_banned_ip_token(text: str) -> List[str]:
    """Return any `BANNED_IP_TOKENS` matches in text."""
    low = str(text or "").lower()
    hits: List[str] = []
    for tok in BANNED_IP_TOKENS:
        if re.search(rf"(?<![a-z0-9]){re.escape(tok.lower())}(?![a-z0-9])", low):
            hits.append(tok)
    return hits


def esc(text: Any) -> str:
    """HTML-escape text cleanly after scrubbing personal name & banned IP tokens."""
    return html.escape(sanitize_public_text(str(text or "")), quote=True)


def abs_url(site_origin: str, rel_or_abs: str) -> str:
    """Convert site-relative URL into absolute URL anchored at `site_origin`."""
    s = str(rel_or_abs or "").strip()
    if not s:
        return site_origin + "/"
    if re.match(r"^https?://", s, re.I):
        return s
    if not s.startswith("/"):
        s = "/" + s
    return f"{site_origin}{s}"


def safe_json_ld(payload: Dict[str, Any]) -> str:
    """Serialize JSON-LD safely for embedding inside `<script type="application/ld+json">`."""
    raw = json.dumps(payload, indent=2, ensure_ascii=False)
    raw = raw.replace("</", "<\\/")
    return raw


def parse_iso_duration(print_time: str) -> Optional[str]:
    """Parse human print durations like `2h 42m` or `~6.5 hrs` into ISO-8601 `PT...` for Schema.org HowTo."""
    s = str(print_time or "").strip().lower()
    if not s:
        return None
    # Match decimal hours BEFORE integer hours so `6.5 hrs` -> PT6H30M (not PT5H!)
    dec_h = re.search(r"(?<![\d.])(\d+\.\d+)\s*h(?:r|rs|our|ours)?\b", s)
    if dec_h:
        total_min = int(round(float(dec_h.group(1)) * 60))
        hours, mins = divmod(total_min, 60)
        if hours > 0 or mins > 0:
            return f"PT{hours}H{mins}M" if mins else f"PT{hours}H"
    hm = re.search(r"(?<![\d.])(\d+)\s*h(?:r|rs|our|ours)?\s*(?:(\d+)\s*m(?:in|ins)?)?", s)
    if hm:
        hours = int(hm.group(1))
        mins = int(hm.group(2)) if hm.group(2) else 0
        if hours > 0 or mins > 0:
            return f"PT{hours}H{mins}M" if mins else f"PT{hours}H"
    only_m = re.search(r"(?<![\d.])(\d+)\s*m(?:in|ins)?\b", s)
    if only_m:
        return f"PT{int(only_m.group(1))}M"
    return None


class _ImageDimCache:
    """Read real pixel `(width, height)` from disk once per image for zero-CLS HTML & OG tags."""

    def __init__(self, src_dir: Path) -> None:
        self.src_dir = src_dir
        self._cache: Dict[str, Optional[Tuple[int, int]]] = {}

    def get(self, rel_path: str) -> Optional[Tuple[int, int]]:
        key = str(rel_path or "").strip()
        if key in self._cache:
            return self._cache[key]
        if not key.startswith("/"):
            self._cache[key] = None
            return None
        local_p = self.src_dir / key.lstrip("/")
        if not local_p.is_file():
            self._cache[key] = None
            return None
        try:
            with Image.open(local_p) as im:
                dims = (int(im.width), int(im.height))
        except Exception:
            dims = None
        self._cache[key] = dims
        return dims

    def attrs(self, rel_path: str) -> str:
        dims = self.get(rel_path)
        if not dims:
            return ""
        return f' width="{dims[0]}" height="{dims[1]}"'


# ---------------------------------------------------------------------------
# Span-Accurate HTML5 Surgical DOM Editor (Preserves All Untouched Bytes)
# ---------------------------------------------------------------------------


def _build_line_offsets(doc: str) -> List[int]:
    offsets = [0]
    for i, ch in enumerate(doc):
        if ch == "\n":
            offsets.append(i + 1)
    return offsets


def _pos_to_index(line_offsets: List[int], lineno: int, col: int) -> int:
    return line_offsets[lineno - 1] + col


class _ElementSpanFinder(HTMLParser):
    """Find exact inner/outer character offsets for an element matching a predicate."""

    def __init__(self, doc: str, target_id: Optional[str] = None, target_tag: Optional[str] = None) -> None:
        super().__init__(convert_charrefs=False)
        self.doc = doc
        self.line_offsets = _build_line_offsets(doc)
        self.target_id = target_id
        self.target_tag = target_tag.lower() if target_tag else None
        self.found: Optional[Tuple[int, int, int, int]] = None
        self._capture_tag: Optional[str] = None
        self._depth = 0
        self._outer_start = -1
        self._inner_start = -1

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        if self.found is not None:
            return
        t = tag.lower()
        if self._capture_tag is not None:
            if t == self._capture_tag and t not in VOID_HTML_TAGS:
                self._depth += 1
            return

        matched = False
        if self.target_id is not None:
            for k, v in attrs:
                if k.lower() == "id" and v == self.target_id:
                    matched = True
                    break
        elif self.target_tag is not None and t == self.target_tag:
            matched = True

        if matched:
            lineno, col = self.getpos()
            start_idx = _pos_to_index(self.line_offsets, lineno, col)
            raw_tag = self.get_starttag_text() or ""
            end_open = start_idx + len(raw_tag)
            if t in VOID_HTML_TAGS:
                self.found = (start_idx, end_open, end_open, end_open)
            else:
                self._capture_tag = t
                self._depth = 1
                self._outer_start = start_idx
                self._inner_start = end_open

    def handle_startendtag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        if self.found is not None or self._capture_tag is not None:
            return
        t = tag.lower()
        matched = False
        if self.target_id is not None:
            for k, v in attrs:
                if k.lower() == "id" and v == self.target_id:
                    matched = True
                    break
        elif self.target_tag is not None and t == self.target_tag:
            matched = True
        if matched:
            lineno, col = self.getpos()
            start_idx = _pos_to_index(self.line_offsets, lineno, col)
            raw_tag = self.get_starttag_text() or ""
            end_idx = start_idx + len(raw_tag)
            self.found = (start_idx, end_idx, end_idx, end_idx)

    def handle_endtag(self, tag: str) -> None:
        if self.found is not None or self._capture_tag is None:
            return
        t = tag.lower()
        if t == self._capture_tag:
            self._depth -= 1
            if self._depth == 0:
                lineno, col = self.getpos()
                close_start = _pos_to_index(self.line_offsets, lineno, col)
                close_end = self.doc.find(">", close_start)
                if close_end == -1:
                    close_end = len(self.doc)
                else:
                    close_end += 1
                self.found = (self._outer_start, self._inner_start, close_start, close_end)
                self._capture_tag = None


def replace_element_inner_html(doc: str, element_id: str, new_inner_html: str) -> str:
    """Replace the inner HTML of element `id == element_id`, preserving its opening/closing tags."""
    norm = doc.replace("\r\n", "\n")
    finder = _ElementSpanFinder(norm, target_id=element_id)
    finder.feed(norm)
    if finder.found is None:
        raise ValueError(f"Element id={element_id!r} not found in HTML template")
    _, inner_s, inner_e, _ = finder.found
    return norm[:inner_s] + new_inner_html + norm[inner_e:]


def replace_element_attr(doc: str, element_id: str, attr_name: str, new_value: str) -> str:
    """Update or add an attribute on the opening tag of element `id == element_id`."""
    norm = doc.replace("\r\n", "\n")
    finder = _ElementSpanFinder(norm, target_id=element_id)
    finder.feed(norm)
    if finder.found is None:
        raise ValueError(f"Element id={element_id!r} not found in HTML template")
    outer_s, inner_s, _, _ = finder.found
    open_tag = norm[outer_s:inner_s]
    attr_re = re.compile(rf'(\b{re.escape(attr_name)}\s*=\s*)(["\'])(.*?)\2', re.I | re.S)
    safe_val = html.escape(new_value, quote=True)
    if attr_re.search(open_tag):
        new_open = attr_re.sub(lambda m: f'{m.group(1)}"{safe_val}"', open_tag, count=1)
    else:
        if open_tag.endswith("/>"):
            new_open = open_tag[:-2].rstrip() + f' {attr_name}="{safe_val}" />'
        else:
            new_open = open_tag[:-1].rstrip() + f' {attr_name}="{safe_val}">'
    return norm[:outer_s] + new_open + norm[inner_s:]


def ensure_dl_links_nofollow(doc: str) -> str:
    """Ensure every `<a ... href="/files/dl/...">` carries `rel="nofollow"` matching firebase.json X-Robots-Tag."""

    def _patch_anchor(match: re.Match[str]) -> str:
        tag = match.group(0)
        rel_m = re.search(r'(\brel\s*=\s*)(["\'])(.*?)\2', tag, flags=re.I)
        if rel_m:
            vals = rel_m.group(3).split()
            if "nofollow" not in [v.lower() for v in vals]:
                vals.append("nofollow")
                return tag[: rel_m.start()] + f'{rel_m.group(1)}"{" ".join(vals)}"' + tag[rel_m.end() :]
            return tag
        return tag[:-1].rstrip() + ' rel="nofollow">'

    return re.sub(
        r'<a\b[^>]*\bhref\s*=\s*["\']/files/dl/[^"\']+["\'][^>]*>',
        _patch_anchor,
        doc,
        flags=re.I,
    )


def strip_head_seo_tags(head_inner: str) -> str:
    """Remove previously-generated SEO head block and replaceable title/description/og/twitter/canonical tags."""
    cleaned = strip_marked_block(head_inner, "HEAD")
    patterns = [
        r"[ \t]*<title\b[^>]*>.*?</title>[ \t]*\n?",
        r'[ \t]*<meta\s+name=["\']description["\'][^>]*/?>[ \t]*\n?',
        r'[ \t]*<meta\s+name=["\']robots["\'][^>]*/?>[ \t]*\n?',
        r'[ \t]*<link\s+rel=["\']canonical["\'][^>]*/?>[ \t]*\n?',
        r'[ \t]*<meta\s+property=["\']og:[^"\']+["\'][^>]*/?>[ \t]*\n?',
        r'[ \t]*<meta\s+name=["\']twitter:[^"\']+["\'][^>]*/?>[ \t]*\n?',
        r'[ \t]*<script\s+type=["\']application/ld\+json["\'][^>]*>.*?</script>[ \t]*\n?',
    ]
    for pat in patterns:
        cleaned = re.sub(pat, "", cleaned, flags=re.I | re.S)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned


def inject_head_seo(doc: str, seo_head_block: str) -> str:
    """Replace SEO head metadata cleanly right after `<meta name="viewport"...>` (or start of `<head>`)."""
    norm = doc.replace("\r\n", "\n")
    finder = _ElementSpanFinder(norm, target_tag="head")
    finder.feed(norm)
    if finder.found is None:
        raise ValueError("<head> element not found in HTML template")
    _, inner_s, inner_e, _ = finder.found
    head_inner = strip_head_seo_tags(norm[inner_s:inner_e])

    wrapped_block = format_marked_block("HEAD", seo_head_block, indent="  ")
    vp_m = re.search(r'(<meta\s+name=["\']viewport["\'][^>]*/?>[ \t]*\n?)', head_inner, flags=re.I)
    if vp_m:
        insert_at = vp_m.end()
        new_head = head_inner[:insert_at] + wrapped_block + head_inner[insert_at:]
    else:
        new_head = "\n" + wrapped_block + head_inner
    return norm[:inner_s] + new_head + norm[inner_e:]


def _inject_content_image_dims(doc: str, img_dims: _ImageDimCache) -> str:
    """Backfill real `width` & `height` attributes on any static `/images/...` `<img>` missing them."""

    def _patch_img(match: re.Match[str]) -> str:
        tag = match.group(0)
        if re.search(r"\bwidth\s*=", tag, re.I) and re.search(r"\bheight\s*=", tag, re.I):
            return tag
        src_m = re.search(r'\bsrc\s*=\s*["\'](/images/[^"\']+)["\']', tag, re.I)
        if not src_m:
            return tag
        dim_attrs = img_dims.attrs(src_m.group(1))
        if not dim_attrs:
            return tag
        if tag.endswith("/>"):
            return tag[:-2].rstrip() + dim_attrs + " />"
        return tag[:-1].rstrip() + dim_attrs + ">"

    return re.sub(r"<img\b[^>]*>", _patch_img, doc, flags=re.I)


# ---------------------------------------------------------------------------
# Rich Static Renderers: Direct Model Pages
# ---------------------------------------------------------------------------


def _build_cover_alt(model: Dict[str, Any]) -> str:
    title = sanitize_public_text(model.get("title", ""))
    code = model.get("code", "")
    franchise = model.get("franchise", "")
    parts = [title]
    if franchise and franchise.lower() not in title.lower():
        parts.append(f"({franchise})")
    parts.append(f"— {code} free 3D printable cosplay model by @CosplayDad3D")
    return " ".join(p for p in parts if p).strip()


def _short_color_name(nm: str) -> str:
    clean = re.sub(r"\s*\([^)]*\)", "", str(nm or ""))
    clean = re.sub(r"\b(PLA\+?|Tough\+?|Basic|Matte|Silk|Satin)\b", "", clean, flags=re.I)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean or str(nm or "")


def _build_model_json_ld(model: Dict[str, Any], site_origin: str) -> Dict[str, Any]:
    slug = str(model["slug"]).strip("/")
    page_url = f"{site_origin}/{slug}/"
    title = sanitize_public_text(model.get("title", ""))
    short_title = sanitize_public_text(model.get("short_title", title))
    desc = sanitize_public_text(model.get("subtitle", ""))
    category = sanitize_public_text(model.get("category", "Cosplay Props"))
    pub_date = str(model.get("published_date") or dt.date.today().isoformat())
    cover_abs = abs_url(site_origin, model.get("cover_image", ""))

    gallery_imgs: List[str] = []
    seen_imgs: set[str] = set()
    if cover_abs:
        gallery_imgs.append(cover_abs)
        seen_imgs.add(cover_abs)
    for item in model.get("gallery", []):
        if item.get("type") == "image" and item.get("src"):
            u = abs_url(site_origin, item["src"])
            if u not in seen_imgs:
                gallery_imgs.append(u)
                seen_imgs.add(u)

    creator_obj = {
        "@type": "Person",
        "@id": f"{site_origin}/#creator",
        "name": "@CosplayDad3D",
        "url": f"{site_origin}/",
        "sameAs": [MAKERWORLD_PROFILE_URL, INSTAGRAM_PROFILE_URL],
    }

    publisher_obj = {
        "@type": "Organization",
        "@id": f"{site_origin}/#organization",
        "name": "@CosplayDad3D",
        "url": f"{site_origin}/",
    }

    keywords_list = [sanitize_public_text(t) for t in model.get("tags", []) if not is_velvet_firewalled(t)]

    # Associated public PDF Build Guides as Schema.org DigitalDocument `hasPart`
    pdf_parts: List[Dict[str, Any]] = []
    for ex in model.get("extra_downloads", []):
        url = str(ex.get("url", ""))
        if ex.get("kind") == "pdf" and url.startswith("/files/guides/"):
            pdf_parts.append(
                {
                    "@type": "DigitalDocument",
                    "name": sanitize_public_text(ex.get("label", "")),
                    "description": sanitize_public_text(ex.get("desc", "")),
                    "url": abs_url(site_origin, url),
                    "encodingFormat": "application/pdf",
                    "isAccessibleForFree": True,
                }
            )

    model_node: Dict[str, Any] = {
        "@type": ["3DModel", "CreativeWork"],
        "@id": f"{page_url}#3dmodel",
        "name": title,
        "alternateName": f"{model.get('code', '')} {short_title}".strip(),
        "description": desc,
        "url": page_url,
        "mainEntityOfPage": page_url,
        "image": gallery_imgs,
        "creator": creator_obj,
        "author": creator_obj,
        "publisher": publisher_obj,
        "datePublished": pub_date,
        "dateModified": pub_date,
        "genre": category,
        "license": sanitize_public_text(model.get("license", "Free for Personal Cosplay Use (Non-Commercial)")),
        "isAccessibleForFree": True,
        "encodingFormat": ["model/3mf", "model/stl"],
        "keywords": ", ".join(keywords_list),
        "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "USD",
            "availability": "https://schema.org/InStock",
            "url": page_url,
        },
    }
    if pdf_parts:
        model_node["hasPart"] = pdf_parts

    supplies = [
        {
            "@type": "HowToSupply",
            "name": sanitize_public_text(
                f"{row.get('item', '')} ({row.get('qty', '')})".strip()
                if row.get("qty")
                else row.get("item", "")
            ),
        }
        for row in model.get("bom", [])
        if row.get("item")
    ]
    steps = [
        {
            "@type": "HowToStep",
            "position": idx,
            "name": f"Step {idx}",
            "text": sanitize_public_text(step_text),
            "url": f"{page_url}#step-{idx}",
        }
        for idx, step_text in enumerate(model.get("quick_steps", []), start=1)
    ]
    howto_node: Dict[str, Any] = {
        "@type": "HowTo",
        "@id": f"{page_url}#howto",
        "name": f"How to 3D Print and Assemble {short_title}",
        "description": desc,
        "image": cover_abs,
        "supply": supplies,
        "tool": [
            {"@type": "HowToTool", "name": "3D Printer (Bambu Lab / FDM)"},
            {"@type": "HowToTool", "name": "Bambu Studio or OrcaSlicer"},
        ],
        "step": steps,
    }
    iso_dur = parse_iso_duration((model.get("summary_stats") or {}).get("print_time", ""))
    if iso_dur:
        howto_node["totalTime"] = iso_dur

    breadcrumb_node: Dict[str, Any] = {
        "@type": "BreadcrumbList",
        "@id": f"{page_url}#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{site_origin}/"},
            {"@type": "ListItem", "position": 2, "name": category, "item": f"{site_origin}/?tab=models"},
            {"@type": "ListItem", "position": 3, "name": title, "item": page_url},
        ],
    }

    graph: List[Dict[str, Any]] = [model_node, howto_node, breadcrumb_node]

    # Add VideoObject entries for any 360° turntable spin MP4s in gallery
    for idx, item in enumerate(model.get("gallery", []), start=1):
        if item.get("type") == "video" and item.get("src"):
            thumb_rel = item.get("poster") or model.get("cover_image", "")
            graph.append(
                {
                    "@type": "VideoObject",
                    "@id": f"{page_url}#video-{idx}",
                    "name": f"{short_title} — 360° Real Print Turntable Spin",
                    "description": sanitize_public_text(item.get("caption") or desc),
                    "thumbnailUrl": [abs_url(site_origin, thumb_rel)],
                    "contentUrl": abs_url(site_origin, item["src"]),
                    "embedUrl": page_url,
                    "encodingFormat": "video/mp4",
                    "uploadDate": f"{pub_date}T00:00:00Z",
                    "publisher": publisher_obj,
                }
            )

    return {
        "@context": "https://schema.org",
        "@graph": graph,
    }


def _render_model_thumbs_static(model: Dict[str, Any], img_dims: _ImageDimCache) -> str:
    """Render static gallery thumbnails with descriptive keyword alts (matching `model.js` `buildThumbs`)."""
    gallery = model.get("gallery", [])
    short_title = sanitize_public_text(model.get("short_title") or model.get("title", ""))
    buttons: List[str] = []
    for idx, item in enumerate(gallery):
        is_vid = item.get("type") == "video"
        thumb_src = str(item.get("poster") or model.get("cover_image", "")) if is_vid else str(item.get("src", ""))
        cap = sanitize_public_text(item.get("caption") or f"{short_title} view {idx + 1}")
        alt_txt = f"{short_title} — {cap}" if short_title.lower() not in cap.lower() else cap
        active_cls = " active" if idx == 0 else ""
        play_badge = '<span class="m-thumb-play">▶ 360°</span>' if is_vid else ""
        dims = img_dims.attrs(thumb_src)
        buttons.append(
            f'            <button class="m-thumb{active_cls}" onclick="jumpGallery({idx})" title="{esc(cap)}">'
            f'<img src="{esc(thumb_src)}" alt="{esc(alt_txt)}"{dims} loading="lazy" decoding="async" />'
            f"{play_badge}</button>"
        )
    return "\n" + "\n".join(buttons) + "\n          "


def _render_model_profiles_sidebar_static(
    model: Dict[str, Any],
    rec_prof: Optional[Dict[str, Any]],
    img_dims: _ImageDimCache,
) -> Tuple[str, str]:
    """Render static `#mProfilesList` and `#mSelectedSummary` matching `model.js` `renderProfilesSidebar`."""
    profiles = model.get("profiles", [])
    items_html: List[str] = []
    for p in profiles:
        is_sel = bool(rec_prof and p.get("id") == rec_prof.get("id"))
        sel_cls = " selected" if is_sel else ""
        tone = p.get("badge_tone") or "green"
        thumb_src = str(p.get("preview_img") or p.get("plate_audit_img") or model.get("cover_image", ""))
        dims = img_dims.attrs(thumb_src)
        plates = int(p.get("plates") or 1)
        plate_lbl = f"{plates} Plate" if plates == 1 else f"{plates} Plates"
        dots = "".join(
            f'<span class="m-swatch-pill"><span class="m-dot" style="background:{esc(c.get("hex", "#fff"))};margin-right:0;"></span>'
            f'{esc(_short_color_name(c.get("name", "")))}</span>'
            for c in (p.get("colors") or [])
        )
        items_html.append(
            f'            <button class="m-prof-item{sel_cls}" onclick="selectProfile(\'{esc(p.get("id", ""))}\')">\n'
            f'              <div class="m-prof-thumb"><img src="{esc(thumb_src)}" alt="{esc(p.get("name", ""))} preview"{dims} loading="lazy" decoding="async" /></div>\n'
            f"              <div>\n"
            f'                <span class="m-badge {esc(tone)}">{esc(p.get("badge") or ".3MF PROFILE")}</span>\n'
            f'                <div class="m-prof-name">{esc(p.get("name", ""))}</div>\n'
            f'                <div class="m-prof-meta"><span>{plate_lbl}</span><span>• {esc(p.get("layer_height", ""))}</span><span>• {esc(p.get("print_time", ""))}</span></div>\n'
            f'                <div class="m-swatch-row">{dots}</div>\n'
            f"              </div>\n"
            f"            </button>"
        )

    summary_html = ""
    if rec_prof:
        plates = int(rec_prof.get("plates") or 1)
        plate_lbl = f"{plates} Plate" if plates == 1 else f"{plates} Plates"
        audit_btn = ""
        if rec_prof.get("plate_audit_img"):
            audit_btn = (
                f'<div style="margin-top:8px;"><button type="button" class="m-btn" '
                f'style="padding:5px 10px;font-size:0.75rem;" '
                f'onclick="openModelLightbox(\'{esc(rec_prof["plate_audit_img"])}\')">🔍 Inspect 3D Build-Plate Audit</button></div>'
            )
        summary_html = (
            f'\n            <div><strong style="color:#fff;">Selected Profile Specs:</strong> '
            f"{plate_lbl} · {esc(rec_prof.get('objects', ''))} · {esc(rec_prof.get('layer_height', ''))} · "
            f"{esc(rec_prof.get('walls', ''))} · {esc(rec_prof.get('infill', ''))} · "
            f"Supports: <strong>{esc(rec_prof.get('supports', ''))}</strong></div>\n"
            f'            <div style="margin-top:6px;color:var(--muted);">{esc(rec_prof.get("notes", ""))}</div>\n'
            f"            {audit_btn}\n          "
        )

    return "\n" + "\n".join(items_html) + "\n          ", summary_html


def _render_model_secondary_btns_static(model: Dict[str, Any]) -> str:
    """Render static `#mSecondaryBtns` matching `model.js` `renderSecondaryActions`."""
    extras = model.get("extra_downloads") or []
    primary_zip = next((e for e in extras if e.get("kind") == "zip"), None)
    primary_pdf = (
        next(
            (
                e
                for e in extras
                if e.get("kind") == "pdf"
                and ("build_guide" in str(e.get("url", "")).lower() or "build guide" in str(e.get("label", "")).lower())
            ),
            None,
        )
        or next(
            (
                e
                for e in extras
                if e.get("kind") == "pdf"
                and "16_faces" not in str(e.get("url", "")).lower()
                and "python_code" not in str(e.get("url", "")).lower()
            ),
            None,
        )
        or next((e for e in extras if e.get("kind") == "pdf"), None)
    )
    faces_pdf = next((e for e in extras if "16_faces" in str(e.get("url", "")).lower()), None)

    btns: List[str] = []
    if primary_zip:
        btns.append(
            f'<a class="m-btn" href="{esc(primary_zip["url"])}" download rel="nofollow">📦 Raw STLs ({esc(primary_zip.get("size", ""))})</a>'
        )
    if primary_pdf:
        btns.append(
            f'<a class="m-btn" href="{esc(primary_pdf["url"])}" target="_blank" rel="noopener">📖 Build Guide (PDF)</a>'
        )
    if faces_pdf:
        btns.append(
            f'<a class="m-btn" style="grid-column:1/-1;border-color:rgba(244,72,152,0.55);color:#ff9ccc;" '
            f'href="{esc(faces_pdf["url"])}" target="_blank" rel="noopener">🎭 Open 16 Printable Faces PDF (100% Scale)</a>'
        )
    return "\n            " + "\n            ".join(btns) + "\n          " if btns else ""


def _render_model_tab_panel_static(model: Dict[str, Any]) -> str:
    """Render rich crawlable overview, BOM, steps, print profiles, PDF guides, and tags inside `#mTabPanel`."""
    highlights_li = "\n".join(f"          <li>{esc(h)}</li>" for h in model.get("highlights", []))
    fit_pills = "\n".join(
        f'          <span class="m-tag m-tag-fit">✓ {esc(f)}</span>' for f in model.get("printer_fit", [])
    )

    bom_rows_list: List[str] = []
    for row in model.get("bom", []):
        dot = (
            f'<span class="m-dot" style="background:{esc(row["color"])};"></span>'
            if row.get("color")
            else ""
        )
        bom_rows_list.append(
            f"              <tr>"
            f"<td>{dot}<strong>{esc(row.get('item', ''))}</strong></td>"
            f"<td>{esc(row.get('qty', ''))}</td>"
            f'<td style="color:var(--muted);">{esc(row.get("notes", ""))}</td>'
            f"</tr>"
        )
    bom_rows = "\n".join(bom_rows_list)

    steps_li = "\n".join(
        f'          <li id="step-{idx}">{esc(s)}</li>'
        for idx, s in enumerate(model.get("quick_steps", []), start=1)
    )

    profile_items: List[str] = []
    for p in model.get("profiles", []):
        plates = int(p.get("plates") or 1)
        plates_lbl = f"{plates} Plate" if plates == 1 else f"{plates} Plates"
        breakdown_li = "".join(f"<li>{esc(b)}</li>" for b in p.get("plate_breakdown", []))
        profile_items.append(
            f'          <div class="m-prof-detail-card">\n'
            f'            <div class="m-prof-detail-head">\n'
            f"              <div>\n"
            f'                <span class="m-badge {esc(p.get("badge_tone", "green"))}">{esc(p.get("badge", ".3MF"))}</span>\n'
            f'                <h4 style="margin:6px 0 4px;">{esc(p.get("name", ""))}</h4>\n'
            f'                <div style="font-size:0.8rem;color:var(--muted);">'
            f"{plates_lbl} · {esc(p.get('objects', ''))} · {esc(p.get('layer_height', ''))} · "
            f"{esc(p.get('walls', ''))} · {esc(p.get('infill', ''))} · "
            f"Supports: <strong>{esc(p.get('supports', ''))}</strong> · "
            f"{esc(p.get('print_time', ''))} · {esc(p.get('filament_g', ''))}</div>\n"
            f"              </div>\n"
            f"            </div>\n"
            f'            <p style="margin:0 0 8px;font-size:0.86rem;color:#cbd5e1;">{esc(p.get("notes", ""))}</p>\n'
            f'            <ul class="m-checklist" style="margin-bottom:0;">{breakdown_li}</ul>\n'
            f"          </div>"
        )
    profiles_html = "\n".join(profile_items)

    pdf_links: List[str] = []
    for ex in model.get("extra_downloads", []):
        url = str(ex.get("url", ""))
        if ex.get("kind") == "pdf" and url.startswith("/files/guides/"):
            pdf_links.append(
                f'          <div class="m-file-row">\n'
                f'            <div class="m-file-meta">\n'
                f'              <div class="m-file-name">{esc(ex.get("icon", "📖"))} {esc(ex.get("label", ""))}</div>\n'
                f'              <div class="m-file-desc">{esc(ex.get("desc", ""))} • {esc(ex.get("size", ""))}</div>\n'
                f"            </div>\n"
                f'            <a class="m-btn" href="{esc(url)}" target="_blank" rel="noopener">👁 Open PDF ({esc(ex.get("size", ""))})</a>\n'
                f"          </div>"
            )
    pdf_section = ""
    if pdf_links:
        pdf_section = "\n        <h3>📖 Illustrated PDF Build Guides</h3>\n" + "\n".join(pdf_links) + "\n"

    tags_html = "\n".join(
        f'          <span class="m-tag">#{esc(t)}</span>'
        for t in model.get("tags", [])
        if not is_velvet_firewalled(t)
    )

    return (
        f"\n        <h2>Model Overview</h2>\n"
        f'        <p style="margin:0 0 14px;color:#cbd5e1;font-size:0.93rem;">{esc(model.get("subtitle", ""))}</p>\n'
        f'        <ul class="m-checklist">\n{highlights_li}\n        </ul>\n\n'
        f"        <h3>🖨️ Printer Compatibility &amp; Dimensions</h3>\n"
        f'        <div style="font-size:0.86rem;color:var(--muted);margin-bottom:6px;">'
        f'Measured size: <strong style="color:var(--text);">{esc(model.get("dimensions_mm", ""))}</strong></div>\n'
        f'        <div class="m-pills-row">\n{fit_pills}\n        </div>\n\n'
        f"        <h3>🧵 Bill of Materials (Filaments &amp; Hardware)</h3>\n"
        f'        <div class="m-table-wrap">\n'
        f'          <table class="m-table">\n'
        f"            <thead><tr><th>Material / Part</th><th>Qty</th><th>Notes</th></tr></thead>\n"
        f"            <tbody>\n{bom_rows}\n            </tbody>\n"
        f"          </table>\n"
        f"        </div>\n\n"
        f"        <h3>🛠️ Quick-Start Print &amp; Assembly Steps</h3>\n"
        f'        <ol class="m-steps">\n{steps_li}\n        </ol>\n\n'
        f"        <h3>🖨️ Included Bambu Studio <code>.3mf</code> Print Profiles ({len(model.get('profiles', []))})</h3>\n"
        f"{profiles_html}\n"
        f"{pdf_section}"
        f"\n        <h3>🏷️ Tags</h3>\n"
        f'        <div class="m-pills-row">\n{tags_html}\n        </div>\n      '
    )


def compile_model_page(
    model_tpl_html: str,
    model: Dict[str, Any],
    all_models: Sequence[Dict[str, Any]],
    site_origin: str,
    img_dims: _ImageDimCache,
) -> str:
    """Compile a single direct-hosted model page (`/<slug>/index.html`) with full SSR content & JSON-LD."""
    slug = str(model["slug"]).strip("/")
    canonical_url = f"{site_origin}/{slug}/"
    title_text = sanitize_public_text(f"{model['title']} — @CosplayDad3D Free 3D Models")
    desc_text = sanitize_public_text(model.get("subtitle", ""))
    cover_rel = str(model.get("cover_image", ""))
    og_img = abs_url(site_origin, cover_rel)
    cover_alt = _build_cover_alt(model)
    og_dims = img_dims.get(cover_rel)
    json_ld_str = safe_json_ld(_build_model_json_ld(model, site_origin))

    og_dim_lines = (
        [
            f'  <meta property="og:image:width" content="{og_dims[0]}" />',
            f'  <meta property="og:image:height" content="{og_dims[1]}" />',
        ]
        if og_dims
        else []
    )

    verify_lines = [
        '  <meta name="p:domain_verify" content="6f5fa28e461b8ea6663dde1b9bc16885" />',
    ]
    gsc_token = os.environ.get("CD3D_GSC_VERIFICATION", "").strip()
    if gsc_token:
        verify_lines.append(f'  <meta name="google-site-verification" content="{html.escape(gsc_token, quote=True)}" />')

    seo_head = "\n".join(
        [
            f"  <title>{html.escape(title_text)}</title>",
            f'  <meta name="description" content="{html.escape(desc_text, quote=True)}" />',
            '  <meta name="robots" content="index, follow, max-image-preview:large" />',
            *verify_lines,
            f'  <link rel="canonical" href="{html.escape(canonical_url, quote=True)}" />',
            '  <meta property="og:site_name" content="@CosplayDad3D" />',
            '  <meta property="og:locale" content="en_US" />',
            '  <meta property="og:type" content="website" />',
            f'  <meta property="og:title" content="{html.escape(title_text, quote=True)}" />',
            f'  <meta property="og:description" content="{html.escape(desc_text, quote=True)}" />',
            f'  <meta property="og:image" content="{html.escape(og_img, quote=True)}" />',
            f'  <meta property="og:image:alt" content="{html.escape(cover_alt, quote=True)}" />',
            *og_dim_lines,
            f'  <meta property="og:url" content="{html.escape(canonical_url, quote=True)}" />',
            '  <meta name="twitter:card" content="summary_large_image" />',
            f'  <meta name="twitter:title" content="{html.escape(title_text, quote=True)}" />',
            f'  <meta name="twitter:description" content="{html.escape(desc_text, quote=True)}" />',
            f'  <meta name="twitter:image" content="{html.escape(og_img, quote=True)}" />',
            f'  <meta name="twitter:image:alt" content="{html.escape(cover_alt, quote=True)}" />',
            '  <script type="application/ld+json">',
            json_ld_str,
            "  </script>",
        ]
    )

    page = inject_head_seo(model_tpl_html, seo_head)

    page = replace_element_inner_html(page, "mBreadcrumbCat", esc(model.get("category", "Cosplay Props")))
    page = replace_element_inner_html(
        page,
        "mBreadcrumbTitle",
        esc(f"{model.get('code', '')} — {model.get('short_title', model.get('title', ''))}"),
    )
    page = replace_element_inner_html(page, "mModelTitle", esc(model.get("title", "")))

    badges_html = "".join(
        [f'<span class="m-badge">{esc(model.get("code", ""))}</span>']
        + [f'<span class="m-badge cyan">{esc(b)}</span>' for b in (model.get("badges") or [])]
    )
    page = replace_element_inner_html(page, "mModelBadges", badges_html)

    stage_img_html = (
        f'<img src="{esc(cover_rel)}" '
        f'alt="{esc(cover_alt)}"'
        f'{img_dims.attrs(cover_rel)} '
        f'loading="eager" fetchpriority="high" decoding="async" '
        f'onclick="openModelLightbox(\'{esc(cover_rel)}\')" />'
    )
    page = replace_element_inner_html(page, "mStageMedia", stage_img_html)

    gallery = model.get("gallery", [])
    first_caption = gallery[0].get("caption", model.get("title", "")) if gallery else model.get("title", "")
    page = replace_element_inner_html(page, "mCaption", esc(first_caption))
    page = replace_element_inner_html(page, "mCounter", f"1 / {max(1, len(gallery))}")
    page = replace_element_inner_html(page, "mThumbs", _render_model_thumbs_static(model, img_dims))
    page = replace_element_inner_html(page, "mTabPanel", _render_model_tab_panel_static(model))

    profiles = model.get("profiles", [])
    rec_prof = next((p for p in profiles if p.get("recommended")), profiles[0] if profiles else None)
    page = replace_element_inner_html(page, "mTabProfilesCount", str(len(profiles)))
    page = replace_element_inner_html(page, "mProfilesCountLabel", f"Print Profiles ({len(profiles)})")

    prof_list_html, sel_summary_html = _render_model_profiles_sidebar_static(model, rec_prof, img_dims)
    page = replace_element_inner_html(page, "mProfilesList", prof_list_html)
    page = replace_element_inner_html(page, "mSelectedSummary", sel_summary_html)
    page = replace_element_inner_html(page, "mSecondaryBtns", _render_model_secondary_btns_static(model))

    if rec_prof:
        page = replace_element_attr(page, "mPrimaryDlBtn", "href", str(rec_prof.get("download_url", "#")))
        page = replace_element_attr(page, "mPrimaryDlBtn", "rel", "nofollow")
        page = replace_element_inner_html(
            page, "mPrimaryDlBtn", f'⬇ Download Selected .3MF ({esc(rec_prof.get("size", ""))})'
        )
        page = replace_element_inner_html(page, "mDlFilename", esc(rec_prof.get("filename", "")))

    rel_id = model.get("related_model_id")
    rel_model = next((m for m in all_models if m.get("id") == rel_id), None) if rel_id else None
    if rel_model:
        rel_html = (
            '\n          <div style="font-size:0.72rem;font-weight:800;color:var(--cyan);letter-spacing:0.04em;'
            'text-transform:uppercase;margin-bottom:5px;">✨ Matching Release</div>\n'
            f'          <p>{esc(model.get("related_callout") or rel_model.get("subtitle", ""))}</p>\n'
            f'          <a class="m-btn" style="width:100%;border-color:rgba(56,189,248,0.5);color:#7dd3fc;" '
            f'href="{esc(rel_model.get("url", "/"))}">View {esc(rel_model.get("short_title", ""))} ({esc(rel_model.get("code", ""))}) →</a>\n        '
        )
        page = replace_element_attr(page, "mRelatedCard", "style", "display:block;")
        page = replace_element_inner_html(page, "mRelatedCard", rel_html)

    page = replace_element_inner_html(page, "mDimensionsSide", esc(model.get("dimensions_mm", "")))
    page = replace_element_inner_html(
        page, "mLicenseText", esc(model.get("license", "Free Personal Cosplay Use"))
    )

    model_id_script = f'  <script>window.CD3D_MODEL_ID = {json.dumps(model["id"])};</script>\n'
    page = re.sub(r'[ \t]*<script>window\.CD3D_MODEL_ID\s*=\s*.*?</script>\s*\n?', "", page)
    page = page.replace(
        '  <script src="/model.js" defer></script>',
        f'{model_id_script}  <script src="/model.js" defer></script>',
    )

    page = ensure_dl_links_nofollow(page)
    page = _inject_content_image_dims(page, img_dims)
    page = sanitize_public_text(page)
    return page


def compile_model_shell_noindex(model_tpl_html: str) -> str:
    """Sanitize fallback `model.html` shell (`noindex, follow`, zero personal name, zero Loading... placeholders)."""
    seo_head = "\n".join(
        [
            "  <title>3D Model Viewer — @CosplayDad3D</title>",
            '  <meta name="description" content="Direct 3D printable cosplay model viewer for @CosplayDad3D free .3MF print profiles and STLs." />',
            '  <meta name="robots" content="noindex, follow" />',
        ]
    )
    page = inject_head_seo(model_tpl_html, seo_head)
    page = replace_element_inner_html(page, "mBreadcrumbTitle", "3D Model Details")
    page = replace_element_inner_html(page, "mModelTitle", "@CosplayDad3D 3D Model Viewer")
    page = sanitize_public_text(page)
    return page


# ---------------------------------------------------------------------------
# Rich Static Renderers: Homepage (`index.html`) & Quick Links (`links.html`)
# ---------------------------------------------------------------------------


def _build_home_json_ld(
    direct_models: Sequence[Dict[str, Any]],
    site_origin: str,
) -> Dict[str, Any]:
    org_node = {
        "@type": "Organization",
        "@id": f"{site_origin}/#organization",
        "name": "@CosplayDad3D",
        "alternateName": ["CosplayDad3D", "GrimDad"],
        "url": f"{site_origin}/",
        "logo": {
            "@type": "ImageObject",
            "url": f"{site_origin}/icons/icon-192.png",
            "width": 192,
            "height": 192,
        },
        "brand": [
            {"@type": "Brand", "name": "@CosplayDad3D"},
            {
                "@type": "Brand",
                "name": "GrimDad",
                "description": "28-32mm support-free tabletop miniature bases, movement trays, plinths, and modular terrain by @CosplayDad3D.",
            },
        ],
        "sameAs": [MAKERWORLD_PROFILE_URL, INSTAGRAM_PROFILE_URL],
    }

    person_node = {
        "@type": "Person",
        "@id": f"{site_origin}/#creator",
        "name": "@CosplayDad3D",
        "url": f"{site_origin}/",
        "sameAs": [MAKERWORLD_PROFILE_URL, INSTAGRAM_PROFILE_URL],
    }

    website_node = {
        "@type": "WebSite",
        "@id": f"{site_origin}/#website",
        "url": f"{site_origin}/",
        "name": "@CosplayDad3D — Free 3D Models, Multi-Color .3MF Profiles & Cosplay Props",
        "description": (
            "Direct-hosted 3D printable cosplay props, ready-to-slice Multi-Color AMS .3MF profiles, "
            "raw STLs, GrimDad 28-32mm tabletop miniature utilities, and illustrated PDF build guides by @CosplayDad3D."
        ),
        "publisher": {"@id": f"{site_origin}/#organization"},
        "potentialAction": {
            "@type": "SearchAction",
            "target": {
                "@type": "EntryPoint",
                "urlTemplate": f"{site_origin}/?model={{search_term_string}}",
            },
            "query-input": "required name=search_term_string",
        },
    }

    item_list_node = {
        "@type": "ItemList",
        "@id": f"{site_origin}/#direct-models",
        "name": "@CosplayDad3D Direct-Hosted Free 3D Models",
        "numberOfItems": len(direct_models),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx,
                "url": f"{site_origin}/{str(m['slug']).strip('/')}/",
                "name": sanitize_public_text(m.get("title", "")),
                "image": abs_url(site_origin, m.get("cover_image", "")),
            }
            for idx, m in enumerate(direct_models, start=1)
        ],
    }

    return {
        "@context": "https://schema.org",
        "@graph": [website_node, org_node, person_node, item_list_node],
    }


def _render_home_direct_cards(direct_models: Sequence[Dict[str, Any]], img_dims: _ImageDimCache) -> str:
    """Render static `<article class="mw-card">` items matching `app.js`'s storefront grid."""
    sorted_models = sorted(direct_models, key=lambda m: int(m.get("featured_rank", 99)))
    cards: List[str] = []
    for idx, m in enumerate(sorted_models):
        slug = str(m["slug"]).strip("/")
        href = f"/{slug}/"
        badges = m.get("badges") or []
        primary_badge = badges[0] if badges else "FREE .3MF"
        colors = m.get("colors") or []
        swatches_html = ""
        if colors:
            dots = "".join(
                f'<span class="mw-swatch-dot" style="background:{esc(c.get("hex", "#fff"))};" title="{esc(c.get("name", ""))}"></span>'
                for c in colors[:4]
            )
            swatches_html = (
                f'<div class="mw-card-swatches" title="Filament colors included">'
                f'{dots}<span class="mw-swatch-label">{len(colors)}-Color</span></div>'
            )
        profiles = m.get("profiles") or []
        profile_chips = "".join(
            f'<span class="mw-chip">{esc(p.get("badge") or p.get("name", ""))}</span>'
            for p in profiles[:2]
        )
        stats = m.get("summary_stats") or {}
        prof_count = len(profiles)
        prof_suffix = "" if prof_count == 1 else "s"
        cover_rel = str(m.get("cover_image", ""))
        cover_alt = _build_cover_alt(m)
        dims = img_dims.attrs(cover_rel)
        prio = ' fetchpriority="high"' if idx < 2 else ""

        cards.append(
            f'        <article class="mw-card">\n'
            f'          <a href="{esc(href)}" style="display:flex;flex-direction:column;flex:1;text-decoration:none;color:inherit;">\n'
            f'            <div class="mw-card-media">\n'
            f'              <img src="{esc(cover_rel)}" alt="{esc(cover_alt)}"{dims} loading="eager"{prio} decoding="async" />\n'
            f"              {swatches_html}\n"
            f'              <span class="mw-badge-code mw-card-code-br">{esc(m.get("code", ""))}</span>\n'
            f"            </div>\n"
            f'            <div class="mw-card-body">\n'
            f'              <div class="mw-card-eyebrow-row">\n'
            f'                <span class="mw-card-franchise">{esc(m.get("franchise") or m.get("category") or "Cosplay Prop")}</span>\n'
            f'                <span class="mw-badge-green">{esc(primary_badge)}</span>\n'
            f"              </div>\n"
            f'              <h3 class="mw-card-title">{esc(m.get("title", ""))}</h3>\n'
            f'              <p class="mw-card-desc">{esc(m.get("subtitle", ""))}</p>\n'
            f'              <div class="mw-card-chips">\n'
            f"                {profile_chips}\n"
            f'                <span class="mw-chip">📖 PDF Guide</span>\n'
            f"              </div>\n"
            f'              <div class="mw-card-footer">\n'
            f'                <div class="mw-card-stats">\n'
            f'                  <span>⏱ {esc(stats.get("print_time", "Ready"))}</span>\n'
            f'                  <span>🧵 {esc(stats.get("filament_g", "PLA"))}</span>\n'
            f"                </div>\n"
            f'                <span class="mw-card-cta">{prof_count} .3MF{prof_suffix} →</span>\n'
            f"              </div>\n"
            f"            </div>\n"
            f"          </a>\n"
            f"        </article>"
        )
    return "\n" + "\n".join(cards) + "\n      "


def _render_home_external_cards(catalog_models: Sequence[Dict[str, Any]], limit: int = 12) -> str:
    """Render static featured MakerWorld cards inside `#mwExternalGrid` (zero VelvetCaliper)."""
    live = [m for m in catalog_models if m.get("has_direct_mw_url") and not is_velvet_firewalled(json.dumps(m))]
    cards: List[str] = []
    for m in live[:limit]:
        pdfs = m.get("guide_pdfs") or []
        pdf_btn = ""
        if pdfs:
            pdf_btn = (
                f' <a class="btn btn-sm" href="{esc(pdfs[0].get("url", ""))}" '
                f'target="_blank" rel="noopener">📄 PDF Guide</a>'
            )
        cards.append(
            f'          <div class="mw-ext-card">\n'
            f'            <div class="mw-ext-top">\n'
            f'              <span class="mw-ext-cat">{esc(m.get("category", "3D Model"))}</span>\n'
            f'              <span class="mw-badge-code">{esc(m.get("code", ""))}</span>\n'
            f"            </div>\n"
            f'            <h3 class="mw-ext-title">{esc(m.get("title", ""))}</h3>\n'
            f'            <div class="mw-ext-actions">\n'
            f'              <a class="btn btn-sm" style="border-color:var(--mw-green-border);color:#7bf5b8;" '
            f'data-model="{esc(m.get("folder") or m.get("code", ""))}" '
            f'href="{esc(m.get("makerworld_url", MAKERWORLD_PROFILE_URL))}" '
            f'target="_blank" rel="noopener">🟢 MakerWorld ↗</a>{pdf_btn}\n'
            f"            </div>\n"
            f"          </div>"
        )
    return "\n" + "\n".join(cards) + "\n        "


def _render_home_pdf_guides(guides: Sequence[Dict[str, Any]]) -> str:
    """Render static `.pdf-card` build guide entries inside `#pdfGuidesGrid`."""
    cards: List[str] = []
    for g in guides:
        if is_velvet_firewalled(json.dumps(g)):
            continue
        url = str(g.get("pdf_url", ""))
        if not url.startswith("/files/guides/"):
            continue
        cards.append(
            f'        <article class="pdf-card">\n'
            f'          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">\n'
            f'            <span class="pill pill-cat">{esc(g.get("category", "Build Guide"))}</span>\n'
            f'            <span style="font-size:0.74rem;color:var(--muted);">PDF • {esc(g.get("size_kb", ""))} KB</span>\n'
            f"          </div>\n"
            f'          <h3>{esc(g.get("title", ""))}</h3>\n'
            f'          <p>{esc(g.get("summary", ""))}</p>\n'
            f'          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:4px;">\n'
            f'            <a class="btn btn-primary btn-sm" href="{esc(url)}" target="_blank" rel="noopener">📄 Open / Download PDF</a>\n'
            f"          </div>\n"
            f"        </article>"
        )
    return "\n" + "\n".join(cards) + "\n      "


def _render_visible_pdf_guides_summary_body(guides: Sequence[Dict[str, Any]]) -> str:
    """Render inner HTML body for the visible PDF Build Guides summary block on the default homepage tab."""
    links: List[str] = []
    for g in guides:
        if is_velvet_firewalled(json.dumps(g)):
            continue
        url = str(g.get("pdf_url", ""))
        if not url.startswith("/files/guides/"):
            continue
        links.append(
            f'            <a class="btn btn-sm" href="{esc(url)}" target="_blank" rel="noopener" '
            f'title="{esc(g.get("summary", ""))}">{esc(g.get("title", ""))}</a>'
        )
    return (
        f'        <div class="mw-guides-summary" style="margin-top:26px;padding-top:20px;border-top:1px solid var(--border);">\n'
        f'          <div class="mw-section-head" style="margin-bottom:10px;">\n'
        f"            <div>\n"
        f"              <h2>📖 Official Free PDF Build Guides &amp; BOM Manuals ({len(links)})</h2>\n"
        f"              <span>Direct browser-viewable assembly manuals, wiring pinouts, and printable templates</span>\n"
        f"            </div>\n"
        f'            <button type="button" class="btn btn-sm" onclick="switchTab(\'guides\')">All Guides &amp; Sizing Calc →</button>\n'
        f"          </div>\n"
        f'          <div style="display:flex;flex-wrap:wrap;gap:8px;">\n'
        + "\n".join(links)
        + "\n          </div>\n"
        f"        </div>"
    )


def _render_home_series_cards(img_dims: _ImageDimCache) -> str:
    """Pre-render the 6 Workshop Series cards inside `#seriesGrid` matching `app.js`."""
    cards: List[str] = []
    for idx, c in enumerate(WORKSHOP_SERIES_CARDS):
        dims = img_dims.attrs(c["img"])
        cards.append(
            f'          <article class="series-card">\n'
            f'            <div class="series-media" onclick="openLightbox(\'{esc(c["img"])}\')">\n'
            f'              <span class="series-badge">{esc(c["badge"])}</span>\n'
            f'              <img src="{esc(c["img"])}" alt="{esc(c["title"])} — @CosplayDad3D 3D printable series"{dims} loading="lazy" decoding="async" />\n'
            f"            </div>\n"
            f'            <div class="series-body">\n'
            f'              <h3>{esc(c["title"])}</h3>\n'
            f'              <p>{esc(c["desc"])}</p>\n'
            f'              <div class="series-actions">\n'
            f'                <button class="btn btn-sm" onclick="filterToSeries({idx})">📖 Filter Q&amp;A</button>\n'
            f'                <button class="btn btn-sm" onclick="quickFindFromSeries({idx})">🔎 Specs &amp; PDFs</button>\n'
            f'                <button class="btn btn-primary btn-sm" onclick="askForSeries({idx})">➕ Ask Help</button>\n'
            f"              </div>\n"
            f"            </div>\n"
            f"          </article>"
        )
    return "\n" + "\n".join(cards) + "\n        "


def compile_home_page(
    index_tpl_html: str,
    models_catalog: Dict[str, Any],
    catalog: Dict[str, Any],
    site_origin: str,
    img_dims: _ImageDimCache,
) -> str:
    """Compile `index.html` with pre-rendered storefront cards, PDF build guides, canonical & JSON-LD."""
    direct_models = [m for m in models_catalog.get("models", []) if not is_velvet_firewalled(json.dumps(m))]
    cat_models = [m for m in catalog.get("models", []) if not is_velvet_firewalled(json.dumps(m))]
    guides = [g for g in catalog.get("guides", []) if not is_velvet_firewalled(json.dumps(g))]

    canonical_url = f"{site_origin}/"
    title_text = "@CosplayDad3D — Free 3D Models, Multi-Color .3MF Profiles & Cosplay Props"
    desc_text = (
        "Direct-hosted 3D printable cosplay props, ready-to-slice Multi-Color AMS .3MF profiles, "
        "raw STLs, GrimDad 28-32mm tabletop miniature suites, and illustrated PDF build guides by @CosplayDad3D."
    )
    og_rel = "/images/og_share_banner.jpg"
    og_img = abs_url(site_origin, og_rel)
    og_dims = img_dims.get(og_rel)
    og_img_alt = "@CosplayDad3D Free 3D Printable Cosplay Props, Multi-Color AMS .3MF Profiles & Build Guides"
    json_ld_str = safe_json_ld(_build_home_json_ld(direct_models, site_origin))

    og_dim_lines = (
        [
            f'  <meta property="og:image:width" content="{og_dims[0]}" />',
            f'  <meta property="og:image:height" content="{og_dims[1]}" />',
        ]
        if og_dims
        else []
    )

    verify_lines = [
        '  <meta name="p:domain_verify" content="6f5fa28e461b8ea6663dde1b9bc16885" />',
    ]
    gsc_token = os.environ.get("CD3D_GSC_VERIFICATION", "").strip()
    if gsc_token:
        verify_lines.append(f'  <meta name="google-site-verification" content="{html.escape(gsc_token, quote=True)}" />')

    seo_head = "\n".join(
        [
            f"  <title>{html.escape(title_text)}</title>",
            f'  <meta name="description" content="{html.escape(desc_text, quote=True)}" />',
            '  <meta name="robots" content="index, follow, max-image-preview:large" />',
            *verify_lines,
            f'  <link rel="canonical" href="{html.escape(canonical_url, quote=True)}" />',
            '  <meta property="og:site_name" content="@CosplayDad3D" />',
            '  <meta property="og:locale" content="en_US" />',
            '  <meta property="og:type" content="website" />',
            f'  <meta property="og:title" content="{html.escape(title_text, quote=True)}" />',
            f'  <meta property="og:description" content="{html.escape(desc_text, quote=True)}" />',
            f'  <meta property="og:image" content="{html.escape(og_img, quote=True)}" />',
            f'  <meta property="og:image:alt" content="{html.escape(og_img_alt, quote=True)}" />',
            *og_dim_lines,
            f'  <meta property="og:url" content="{html.escape(canonical_url, quote=True)}" />',
            '  <meta name="twitter:card" content="summary_large_image" />',
            f'  <meta name="twitter:title" content="{html.escape(title_text, quote=True)}" />',
            f'  <meta name="twitter:description" content="{html.escape(desc_text, quote=True)}" />',
            f'  <meta name="twitter:image" content="{html.escape(og_img, quote=True)}" />',
            f'  <meta name="twitter:image:alt" content="{html.escape(og_img_alt, quote=True)}" />',
            '  <script type="application/ld+json">',
            json_ld_str,
            "  </script>",
        ]
    )

    page = inject_head_seo(index_tpl_html, seo_head)

    page = replace_element_inner_html(page, "mwDirectGrid", _render_home_direct_cards(direct_models, img_dims))
    page = replace_element_inner_html(page, "mwExternalGrid", _render_home_external_cards(cat_models, limit=12))
    page = replace_element_inner_html(page, "pdfGuidesGrid", _render_home_pdf_guides(guides))
    page = replace_element_inner_html(page, "seriesGrid", _render_home_series_cards(img_dims))

    # Idempotently splice visible PDF build guides summary at the end of `#mwExternalSection`
    page = append_marked_block_in_element(
        page,
        "mwExternalSection",
        "GUIDES-STRIP",
        _render_visible_pdf_guides_summary_body(guides),
        indent="        ",
        closing_indent="      ",
    )

    total_profiles = sum(len(m.get("profiles") or []) for m in direct_models)
    live_mw_count = sum(1 for m in cat_models if m.get("has_direct_mw_url"))
    page = replace_element_inner_html(page, "mwDirectCount", str(len(direct_models)))
    page = replace_element_inner_html(page, "mwProfileCount", str(total_profiles))
    page = replace_element_inner_html(page, "mwGuideCountTop", str(len(guides)))
    page = replace_element_inner_html(page, "mwLiveCatalogCount", str(live_mw_count))
    page = replace_element_inner_html(page, "pdfCountBadge", str(len(guides)))
    page = replace_element_inner_html(page, "totalModelsCount", str(len(cat_models)))

    if live_mw_count > 12:
        page = replace_element_inner_html(
            page,
            "mwExternalMoreWrap",
            f'<button class="btn" onclick="mwExternalLimit += 24; renderMakerWorldExternalGrid();">'
            f"Show More MakerWorld Releases ({live_mw_count - 12} remaining)</button>",
        )

    page = replace_element_inner_html(
        page,
        "threadList",
        '\n          <div style="padding:24px;text-align:center;color:var(--muted);">'
        "Browse pinned @CosplayDad3D slicer specs, LED wiring guides, and builder Q&amp;A threads — "
        'or open the <a href="/?tab=guides" style="color:var(--accent);">PDF Build Guides</a>.</div>\n        ',
    )
    page = replace_element_inner_html(
        page,
        "requestList",
        '\n        <div style="padding:24px;text-align:center;color:var(--muted);">'
        "Community 3D model wishlist and upvote board for upcoming @CosplayDad3D cosplay props, wearable armor, and GrimDad tabletop utilities.</div>\n      ",
    )

    page = ensure_dl_links_nofollow(page)
    page = _inject_content_image_dims(page, img_dims)
    page = sanitize_public_text(page)
    return page


def compile_links_page(
    links_tpl_html: str,
    direct_models: Sequence[Dict[str, Any]],
    site_origin: str,
    img_dims: _ImageDimCache,
) -> str:
    """Compile `links.html` with canonical, OG/Twitter, CollectionPage/ItemList JSON-LD, and internal home link."""
    # If `links.html` was already compiled by `links_hub_seo` (categorized 8-Collection hub with full SEO),
    # preserve its rich categorized sections & JSON-LD cleanly while honoring `site_origin`.
    if 'id="cat-grimdad"' in links_tpl_html and 'rel="canonical"' in links_tpl_html and 'application/ld+json' in links_tpl_html:
        clean_origin = site_origin.rstrip("/")
        preserved = links_tpl_html.replace("https://cosplaydad3d.web.app", clean_origin)
        return sanitize_public_text(preserved) if "Kevin McKinney" in preserved else preserved

    canonical_url = f"{site_origin}/links.html"
    title_text = "@CosplayDad3D — Free MakerWorld 3D Models, GrimDad Tabletop & Quick Links"
    desc_text = (
        "Quick-access directory of free @CosplayDad3D cosplay 3D models, Bambu Studio .3MF profiles, "
        "LED props, and GrimDad 28-32mm tabletop miniature generators on MakerWorld."
    )
    og_rel = "/images/og_share_banner.jpg"
    og_img = abs_url(site_origin, og_rel)
    og_dims = img_dims.get(og_rel)
    og_alt = "@CosplayDad3D and GrimDad Free 3D Models & MakerWorld Quick Links"

    # Extract existing MakerWorld model links from `links.html` for Schema.org ItemList
    soup = BeautifulSoup(links_tpl_html, "html.parser")
    items: List[Dict[str, Any]] = []
    pos = 1
    for m in direct_models:
        slug = str(m["slug"]).strip("/")
        items.append(
            {
                "@type": "ListItem",
                "position": pos,
                "name": sanitize_public_text(m.get("title", "")),
                "url": f"{site_origin}/{slug}/",
            }
        )
        pos += 1
    for a in soup.find_all("a", class_="btn", href=True):
        href = str(a["href"]).strip()
        if "makerworld.com/en/models/" not in href or is_velvet_firewalled(href):
            continue
        t_el = a.find(class_="btn-title")
        name = sanitize_public_text(t_el.get_text(" ", strip=True) if t_el else a.get_text(" ", strip=True))
        if name:
            items.append({"@type": "ListItem", "position": pos, "name": name, "url": href})
            pos += 1

    json_ld_payload = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": f"{canonical_url}#webpage",
                "url": canonical_url,
                "name": title_text,
                "description": desc_text,
                "isPartOf": {"@id": f"{site_origin}/#website"},
                "mainEntity": {"@id": f"{canonical_url}#itemlist"},
            },
            {
                "@type": "ItemList",
                "@id": f"{canonical_url}#itemlist",
                "name": "@CosplayDad3D & GrimDad Free 3D Model Directory",
                "numberOfItems": len(items),
                "itemListElement": items,
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{canonical_url}#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{site_origin}/"},
                    {"@type": "ListItem", "position": 2, "name": "Quick Links", "item": canonical_url},
                ],
            },
        ],
    }

    og_dim_lines = (
        [
            f'  <meta property="og:image:width" content="{og_dims[0]}" />',
            f'  <meta property="og:image:height" content="{og_dims[1]}" />',
        ]
        if og_dims
        else []
    )

    verify_lines = [
        '  <meta name="p:domain_verify" content="6f5fa28e461b8ea6663dde1b9bc16885" />',
    ]
    gsc_token = os.environ.get("CD3D_GSC_VERIFICATION", "").strip()
    if gsc_token:
        verify_lines.append(f'  <meta name="google-site-verification" content="{html.escape(gsc_token, quote=True)}" />')

    seo_head = "\n".join(
        [
            f"  <title>{html.escape(title_text)}</title>",
            f'  <meta name="description" content="{html.escape(desc_text, quote=True)}" />',
            '  <meta name="robots" content="index, follow, max-image-preview:large" />',
            *verify_lines,
            f'  <link rel="canonical" href="{html.escape(canonical_url, quote=True)}" />',
            '  <meta property="og:site_name" content="@CosplayDad3D" />',
            '  <meta property="og:locale" content="en_US" />',
            '  <meta property="og:type" content="website" />',
            f'  <meta property="og:title" content="{html.escape(title_text, quote=True)}" />',
            f'  <meta property="og:description" content="{html.escape(desc_text, quote=True)}" />',
            f'  <meta property="og:image" content="{html.escape(og_img, quote=True)}" />',
            f'  <meta property="og:image:alt" content="{html.escape(og_alt, quote=True)}" />',
            *og_dim_lines,
            f'  <meta property="og:url" content="{html.escape(canonical_url, quote=True)}" />',
            '  <meta name="twitter:card" content="summary_large_image" />',
            f'  <meta name="twitter:title" content="{html.escape(title_text, quote=True)}" />',
            f'  <meta name="twitter:description" content="{html.escape(desc_text, quote=True)}" />',
            f'  <meta name="twitter:image" content="{html.escape(og_img, quote=True)}" />',
            f'  <meta name="twitter:image:alt" content="{html.escape(og_alt, quote=True)}" />',
            '  <script type="application/ld+json">',
            safe_json_ld(json_ld_payload),
            "  </script>",
        ]
    )

    page = inject_head_seo(links_tpl_html, seo_head)

    # Idempotently splice clean internal link card back to Direct Model Library `/`
    direct_nav_body = (
        '    <a class="btn primary" href="/">\n'
        '      <div class="btn-tag">Direct Hosted • Free .3MF &amp; PDF Guides</div>\n'
        '      <div class="btn-title">🟢 Browse @CosplayDad3D Direct 3D Model Library</div>\n'
        '      <div class="btn-desc">Download Rei, Asuka, Rina-chan Board &amp; Caitlyn Rifle .3MF profiles + 14 PDF build guides</div>\n'
        "    </a>"
    )
    page = insert_marked_block_after_pattern(
        page,
        r'<div class="tip">.*?</div>',
        "LINKS-NAV",
        direct_nav_body,
        indent="    ",
    )
    page = sanitize_public_text(page)
    return page


# ---------------------------------------------------------------------------
# Technical SEO Generators: `robots.txt` & `sitemap.xml`
# ---------------------------------------------------------------------------


def generate_robots_txt(models: Sequence[Dict[str, Any]], site_origin: str) -> str:
    """Generate clean Google-compliant `robots.txt` matching `firebase.json` headers."""
    lines = [
        "# @CosplayDad3D Technical SEO robots.txt",
        "User-agent: *",
        "Allow: /",
        "Allow: /links.html",
    ]
    seen_slugs: set[str] = set()
    for m in models:
        slug = str(m.get("slug", "")).strip("/")
        if slug and slug not in seen_slugs and not is_velvet_firewalled(slug):
            lines.append(f"Allow: /{slug}/")
            seen_slugs.add(slug)
    lines.extend(
        [
            "Allow: /files/guides/",
            "Disallow: /files/dl/",
            "Disallow: /forge_assets/",
            "",
            f"Sitemap: {site_origin}/sitemap.xml",
            "",
        ]
    )
    return "\n".join(lines)


def _file_lastmod(path: Path, fallback: Optional[str] = None) -> str:
    if path.is_file():
        return dt.datetime.fromtimestamp(path.stat().st_mtime, tz=dt.timezone.utc).date().isoformat()
    return fallback or dt.date.today().isoformat()


def generate_sitemap_xml(
    src_dir: Path,
    models_catalog: Dict[str, Any],
    site_origin: str,
) -> str:
    """
    Generate valid XML Sitemap (`sitemap/0.9` + `sitemap-image/1.1`) indexing:
      - `/`
      - `/links.html`
      - Every direct model page `/<slug>/` with `<image:image>` gallery photos verified on disk
      - Every public PDF in `src_dir/files/guides/*.pdf`
    Strictly excludes `/files/dl/`, `model.html`, `forge.html`, `/forge_assets/`, and VelvetCaliper paths.
    """
    ns_sm = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ns_img = "http://www.google.com/schemas/sitemap-image/1.1"
    ET.register_namespace("", ns_sm)
    ET.register_namespace("image", ns_img)

    urlset = ET.Element(f"{{{ns_sm}}}urlset")
    urlset.set("xmlns:image", ns_img)

    def _add_image(parent: ET.Element, rel_src: str, caption: str, title: str = "") -> None:
        rel = str(rel_src or "").strip()
        if not rel.startswith("/"):
            return
        local_p = src_dir / rel.lstrip("/")
        if not local_p.is_file():
            return
        img_el = ET.SubElement(parent, f"{{{ns_img}}}image")
        loc_el = ET.SubElement(img_el, f"{{{ns_img}}}loc")
        loc_el.text = abs_url(site_origin, rel)
        if title:
            t_el = ET.SubElement(img_el, f"{{{ns_img}}}title")
            t_el.text = sanitize_public_text(title)
        if caption:
            c_el = ET.SubElement(img_el, f"{{{ns_img}}}caption")
            c_el.text = sanitize_public_text(caption)

    # 1. Homepage `/`
    home_url = ET.SubElement(urlset, f"{{{ns_sm}}}url")
    ET.SubElement(home_url, f"{{{ns_sm}}}loc").text = f"{site_origin}/"
    ET.SubElement(home_url, f"{{{ns_sm}}}lastmod").text = str(
        models_catalog.get("updated_at") or _file_lastmod(src_dir / "index.html")
    )[:10]
    ET.SubElement(home_url, f"{{{ns_sm}}}changefreq").text = "weekly"
    ET.SubElement(home_url, f"{{{ns_sm}}}priority").text = "1.0"
    _add_image(
        home_url,
        "/images/og_share_banner.jpg",
        "@CosplayDad3D Free 3D Models & Multi-Color AMS .3MF Library",
        "@CosplayDad3D 3D Model Library",
    )

    # 2. `/links.html`
    links_p = src_dir / "links.html"
    if links_p.is_file():
        u_links = ET.SubElement(urlset, f"{{{ns_sm}}}url")
        ET.SubElement(u_links, f"{{{ns_sm}}}loc").text = f"{site_origin}/links.html"
        ET.SubElement(u_links, f"{{{ns_sm}}}lastmod").text = _file_lastmod(links_p)
        ET.SubElement(u_links, f"{{{ns_sm}}}changefreq").text = "weekly"
        ET.SubElement(u_links, f"{{{ns_sm}}}priority").text = "0.8"

    # 3. Direct model pages `/<slug>/`
    for m in models_catalog.get("models", []):
        if is_velvet_firewalled(json.dumps(m)):
            continue
        slug = str(m.get("slug", "")).strip("/")
        if not slug:
            continue
        u_mod = ET.SubElement(urlset, f"{{{ns_sm}}}url")
        ET.SubElement(u_mod, f"{{{ns_sm}}}loc").text = f"{site_origin}/{slug}/"
        ET.SubElement(u_mod, f"{{{ns_sm}}}lastmod").text = str(
            m.get("published_date") or models_catalog.get("updated_at") or dt.date.today().isoformat()
        )[:10]
        ET.SubElement(u_mod, f"{{{ns_sm}}}changefreq").text = "monthly"
        ET.SubElement(u_mod, f"{{{ns_sm}}}priority").text = "0.9"

        seen_rel: set[str] = set()
        cover = str(m.get("cover_image", ""))
        if cover:
            seen_rel.add(cover)
            _add_image(u_mod, cover, _build_cover_alt(m), m.get("title", ""))
        for g in m.get("gallery", []):
            if g.get("type") == "image" and g.get("src"):
                rel = str(g["src"])
                if rel not in seen_rel:
                    seen_rel.add(rel)
                    _add_image(u_mod, rel, g.get("caption", ""), m.get("short_title", ""))

    # 4. Public PDF Build Guides in `files/guides/*.pdf`
    guides_dir = src_dir / "files" / "guides"
    if guides_dir.is_dir():
        for pdf_p in sorted(guides_dir.glob("*.pdf"), key=lambda p: p.name.lower()):
            if is_velvet_firewalled(pdf_p.name):
                continue
            u_pdf = ET.SubElement(urlset, f"{{{ns_sm}}}url")
            ET.SubElement(u_pdf, f"{{{ns_sm}}}loc").text = f"{site_origin}/files/guides/{pdf_p.name}"
            ET.SubElement(u_pdf, f"{{{ns_sm}}}lastmod").text = _file_lastmod(pdf_p)
            ET.SubElement(u_pdf, f"{{{ns_sm}}}changefreq").text = "monthly"
            ET.SubElement(u_pdf, f"{{{ns_sm}}}priority").text = "0.7"

    ET.indent(urlset, space="  ")
    xml_bytes = ET.tostring(urlset, encoding="utf-8", xml_declaration=True)
    xml_str = xml_bytes.decode("utf-8")
    xml_str = re.sub(
        r'(\sxmlns:image="http://www\.google\.com/schemas/sitemap-image/1\.1")\1',
        r"\1",
        xml_str,
    )
    return xml_str + "\n"


# ---------------------------------------------------------------------------
# Main Compilation Orchestrator & `stage_web_models.py` Drop-In Hook
# ---------------------------------------------------------------------------


@dataclass
class CompileResult:
    site_origin: str
    src_dir: Path
    out_dir: Path
    written_files: List[Path] = field(default_factory=list)
    model_slugs: List[str] = field(default_factory=list)
    pdf_guides_indexed: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "site_origin": self.site_origin,
            "src_dir": str(self.src_dir),
            "out_dir": str(self.out_dir),
            "written_files": [str(p) for p in self.written_files],
            "model_slugs": self.model_slugs,
            "pdf_guides_indexed": self.pdf_guides_indexed,
        }


def compile_pwa_seo(
    src_dir: Path,
    out_dir: Path,
    site_origin: Optional[str] = None,
    *,
    write_sanitized_catalog: bool = False,
) -> CompileResult:
    """Compile all SEO-enhanced PWA static pages + `robots.txt` + `sitemap.xml` into `out_dir`."""
    origin = normalize_origin(site_origin)
    src = Path(src_dir).resolve()
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    img_dims = _ImageDimCache(src)
    models_catalog = json.loads((src / "models_catalog.json").read_text(encoding="utf-8"))
    catalog = json.loads((src / "catalog.json").read_text(encoding="utf-8"))
    index_tpl = (src / "index.html").read_text(encoding="utf-8")
    model_tpl = (src / "model.html").read_text(encoding="utf-8")

    result = CompileResult(site_origin=origin, src_dir=src, out_dir=out)

    # 1. Homepage `index.html`
    home_html = compile_home_page(index_tpl, models_catalog, catalog, origin, img_dims)
    home_out = out / "index.html"
    home_out.write_text(home_html, encoding="utf-8")
    result.written_files.append(home_out)

    # 2. Direct model pages `/<slug>/index.html`
    models_list = [
        m for m in models_catalog.get("models", []) if not is_velvet_firewalled(json.dumps(m))
    ]
    for m in models_list:
        slug = str(m["slug"]).strip("/")
        m_dir = out / slug
        m_dir.mkdir(parents=True, exist_ok=True)
        m_html = compile_model_page(model_tpl, m, models_list, origin, img_dims)
        m_out = m_dir / "index.html"
        m_out.write_text(m_html, encoding="utf-8")
        result.written_files.append(m_out)
        result.model_slugs.append(slug)

    # 3. Fallback `model.html` shell (`noindex, follow`, privacy-scrubbed, zero Loading...)
    model_shell_out = out / "model.html"
    model_shell_out.write_text(compile_model_shell_noindex(model_tpl), encoding="utf-8")
    result.written_files.append(model_shell_out)

    # 4. Quick-links directory `links.html` (if present in src)
    links_src = src / "links.html"
    if links_src.is_file():
        links_html = compile_links_page(links_src.read_text(encoding="utf-8"), models_list, origin, img_dims)
        links_out = out / "links.html"
        links_out.write_text(links_html, encoding="utf-8")
        result.written_files.append(links_out)

    # 5. `robots.txt`
    robots_out = out / "robots.txt"
    robots_out.write_text(generate_robots_txt(models_list, origin), encoding="utf-8")
    result.written_files.append(robots_out)

    # 6. `sitemap.xml`
    sitemap_xml = generate_sitemap_xml(src, models_catalog, origin)
    sitemap_out = out / "sitemap.xml"
    sitemap_out.write_text(sitemap_xml, encoding="utf-8")
    result.written_files.append(sitemap_out)

    # 7. Optional privacy-scrubbed public `models_catalog.json`
    if write_sanitized_catalog:
        san_cat = sanitize_public_models_catalog(models_catalog)
        cat_out = out / "models_catalog.json"
        cat_out.write_text(json.dumps(san_cat, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        result.written_files.append(cat_out)

    guides_dir = src / "files" / "guides"
    if guides_dir.is_dir():
        result.pdf_guides_indexed = sum(
            1 for p in guides_dir.glob("*.pdf") if not is_velvet_firewalled(p.name)
        )

    return result


def sanitize_public_models_catalog(models_catalog: Dict[str, Any]) -> Dict[str, Any]:
    """Return a privacy-scrubbed, VelvetCaliper-filtered copy of `models_catalog.json` safe for public hosting."""
    cleaned = json.loads(json.dumps(models_catalog))
    creator = cleaned.get("creator")
    if isinstance(creator, dict):
        creator["handle"] = "@CosplayDad3D"
        creator["name"] = "@CosplayDad3D"
        if "tagline" in creator:
            creator["tagline"] = sanitize_public_text(creator["tagline"])
    safe_models: List[Dict[str, Any]] = []
    for m in cleaned.get("models", []):
        if is_velvet_firewalled(json.dumps(m)):
            continue
        if isinstance(m.get("highlights"), list):
            m["highlights"] = [sanitize_public_text(h) for h in m["highlights"]]
        if "subtitle" in m:
            m["subtitle"] = sanitize_public_text(m["subtitle"])
        safe_models.append(m)
    cleaned["models"] = safe_models
    return cleaned


def generate_pretty_model_pages(
    models: Sequence[Dict[str, Any]],
    pwa_dir: Path,
    *,
    out_dir: Optional[Path] = None,
    site_origin: Optional[str] = None,
) -> CompileResult:
    """
    Drop-in replacement for `scripts/stage_web_models.py:generate_pretty_model_pages`
    that compiles all direct model pages, homepage, links.html, noindex model.html,
    robots.txt, and sitemap.xml cleanly.
    """
    _ = models  # Full catalog is read deterministically from `pwa_dir/models_catalog.json`
    target_out = out_dir if out_dir is not None else pwa_dir
    return compile_pwa_seo(pwa_dir, target_out, site_origin=site_origin)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="@CosplayDad3D PWA Static SEO Pre-Renderer & Compiler")
    ap.add_argument("--src", required=True, help="Read-only source pwa_public directory")
    ap.add_argument("--out", required=True, help="Output directory for compiled HTML/robots/sitemap")
    ap.add_argument(
        "--origin",
        default=None,
        help="Canonical site origin (default: CD3D_SITE_ORIGIN or https://cosplaydad3d.web.app)",
    )
    ap.add_argument(
        "--sanitize-catalog",
        action="store_true",
        help="Also emit a privacy-scrubbed public models_catalog.json into --out",
    )
    ap.add_argument(
        "--verify",
        action="store_true",
        help="Run seo_html_validator immediately after compilation and exit non-zero on any floor failure",
    )
    args = ap.parse_args(argv)

    res = compile_pwa_seo(
        Path(args.src),
        Path(args.out),
        site_origin=args.origin,
        write_sanitized_catalog=args.sanitize_catalog,
    )
    payload: Dict[str, Any] = {"compile": res.to_dict()}
    if args.verify:
        from cosplaydad.seo.pwa_seo_validator import validate_compiled_pwa

        rep = validate_compiled_pwa(Path(args.src), Path(args.out), res.site_origin)
        payload["validation"] = rep.to_dict()
        print(json.dumps(payload, indent=2))
        return 0 if rep.floor_pass else 1
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
