#!/usr/bin/env python3
"""
`@CosplayDad3D` Multi-Franchise Strict Canonical Reference Puller (`MW_101`–`MW_117`)
=====================================================================================
Pulls verified canonical outfit & hardware flat-lay references from:
  1. DokiDoki Cosplay (`dokidokicos.com`) public Shopify `products.json` (gallery + `body_html` flat-lay strips)
  2. Uwowo Cosplay (`uwowocosplay.com`) public Shopify `products.json` (gallery + `body_html` flat-lay strips)
  3. Public MediaWiki `api.php` endpoints (Fandom / Wiki.gg / Blue Archive / League / Touhou / Hollow Knight)
  4. Explicit verified `direct_urls` fallback

Strict Guardrails:
  - Priority: `DokiDoki-SSR/SR > DokiDoki-R > Uwowo > DokiDoki-N`.
  - Rejects alt-skins (swimsuit, maid, bunny, Xmas, wedding, streetwear, Arcane/Netflix, etc.)
    and non-costume listings (wigs, shoes, weapons, plush, standees) unless explicitly whitelisted
    via `query.allow_keywords` for a character's canonical default outfit.
  - Disk catalog cache in `%TEMP%\\cosplay_ref_cache\\` (12-hour TTL, atomic `.tmp -> os.replace()`).
  - ZERO-EMPTY-FOLDER GUARANTEE: verifies bytes in RAM (`>= 6 KB`, Pillow decode, `min_dim >= 280 px`,
    SHA-256 dedup) BEFORE creating any `Cxxx_<Slug>_Accessories/` folder!
  - Logs misses into `<SERIES_ROOT>/MISSING_REFERENCES_LOG.md` under `series_index_lock()`.
  - Zero CAPTCHA bypass; fails gracefully on HTTP 403/404/429 or timeouts.
"""

from __future__ import annotations

import datetime
import hashlib
import html
import io
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_series_engine import (
    STAGE_DIRS,
    SeriesConfig,
    assert_writable_series_path,
    atomic_write_text,
    get_series_config,
    get_series_root,
    series_index_lock,
)

ALT_SKIN_DENYLIST: tuple[str, ...] = (
    "maid", "bunny", "swimsuit", "bikini", "summer", "beach", "christmas", "xmas", "santa",
    "halloween", "wedding", "bride", "pajama", "sleepwear", "cafe", "concert", "idol",
    "collab", "kfc", "lawson", "pizza", "modern", "casual", "streetwear", "valentine",
    "nurse", "cheerleader", "kimono", "yukata", "cheongsam", "qipao", "lolita", "race queen",
    "winter", "ballroom", "gala", "festival", "school uniform", "tracksuit", "sportswear",
    "arcane", "netflix",  # Hard IP guard for League of Legends!
)

NON_COSTUME_DENYLIST: tuple[str, ...] = (
    "cosplay wig", "wig only", "shoes", "boots", "footwear", "weapon", "sword", "staff",
    "gun prop", "prop only", "plush", "acrylic", "standee", "keychain", "badge only",
    "socks", "stockings", "tights", "earrings only", "contact lens", "phone case",
)

SHOPIFY_STORES: dict[str, str] = {
    "dokidoki": "https://dokidokicos.com",
    "uwowo": "https://uwowocosplay.com",
}

CACHE_DIR = Path(tempfile.gettempdir()) / "cosplay_ref_cache"
CACHE_TTL_S = 12 * 3600  # 12 hours
MIN_IMAGE_BYTES = 6 * 1024  # 6 KB
MIN_IMAGE_DIM = 280  # px

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json,text/html,image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
}

WIKI_HEADERS = {
    "User-Agent": "CosplayDad3D-ReferenceCatalog/1.0 (non-commercial cosplay research; Python urllib)",
    "Accept": "application/json",
}


@dataclass
class CharacterRefQuery:
    code: str                            # "C001"
    slug: str                            # "Castorice"
    name: str                            # "Castorice (Amphoreus)"
    search_terms: list[str]              # ["castorice"]
    allow_keywords: list[str] = field(default_factory=list)   # Overrides denylist for canonical outfit
    extra_deny: list[str] = field(default_factory=list)       # Character-specific skin exclusions
    wiki_titles: list[str] = field(default_factory=list)      # Fallback MediaWiki page titles / File: names
    direct_urls: list[tuple[str, str]] = field(default_factory=list)  # Verified direct canonical image URLs


# ---------------------------------------------------------------------------
# 1. HTML Flat-Lay Image Extractor & Term Matching Helpers
# ---------------------------------------------------------------------------
class _ImgSrcExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "img":
            return
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        for key in ("data-src", "data-original", "src"):
            val = attr_map.get(key, "").strip()
            if val and not val.startswith("data:"):
                self.urls.append(html.unescape(val))
                break


def _normalize_img_url(url: str) -> str:
    u = html.unescape(str(url).strip())
    if u.startswith("//"):
        u = "https:" + u
    return u


def _extract_body_html_images(body_html: str) -> list[str]:
    """Extract deduplicated `<img>` URLs from Shopify product `body_html` (hardware flat-lay detail strips)."""
    if not body_html:
        return []
    parser = _ImgSrcExtractor()
    try:
        parser.feed(body_html)
    except Exception:
        pass
    out: list[str] = []
    seen: set[str] = set()
    for raw in parser.urls:
        u = _normalize_img_url(raw)
        if not u.startswith(("http://", "https://")):
            continue
        ul = u.lower()
        # Skip tracking pixels, icons, gifs, svgs, size-chart logos if obvious
        if any(ext in ul.split("?")[0] for ext in (".svg", ".gif", ".ico")):
            continue
        if any(skip in ul for skip in ("spacer", "pixel", "1x1", "emoji", "smiley", "trustbadge")):
            continue
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def _contains_term(haystack: str, term: str) -> bool:
    t = term.strip().lower()
    if not t:
        return False
    return re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", haystack.lower()) is not None


def _atomic_write_cache(cache_path: Path, payload: dict[str, Any]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    try:
        tmp.write_text(json.dumps(payload), encoding="utf-8")
        os.replace(tmp, cache_path)
    except OSError:
        pass
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


# ---------------------------------------------------------------------------
# 2. Shopify Public Collection Catalog Fetcher (12h Atomic Disk Cache)
# ---------------------------------------------------------------------------
def fetch_shopify_collection_catalog(
    store: str,
    handle: str,
    max_pages: int = 6,
    *,
    force_refresh: bool = False,
) -> list[dict]:
    """
    Fetch & cache public Shopify `products.json` for `'dokidoki'` or `'uwowo'`.
    Parses BOTH gallery `images` AND `body_html` `<img>` flat-lay detail strips!
    Disk cache lives at `%TEMP%\\cosplay_ref_cache\\<store>_<handle>.json` (TTL 12 hours).
    """
    store_key = store.strip().lower()
    if store_key not in SHOPIFY_STORES:
        raise ValueError(f"Unsupported Shopify store '{store}'. Expected one of {sorted(SHOPIFY_STORES)}")
    base_url = SHOPIFY_STORES[store_key]
    safe_handle = re.sub(r"[^A-Za-z0-9_-]+", "_", handle.strip().lower())
    cache_path = CACHE_DIR / f"{store_key}_{safe_handle}.json"

    if not force_refresh and cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            ts = float(cached.get("fetched_at", 0.0))
            if (time.time() - ts) < CACHE_TTL_S and isinstance(cached.get("products"), list):
                return cached["products"]
        except Exception:
            pass

    products: list[dict] = []
    seen_ids: set[Any] = set()
    for page in range(1, max(1, int(max_pages)) + 1):
        url = f"{base_url}/collections/{urllib.parse.quote(handle.strip())}/products.json?limit=250&page={page}"
        try:
            req = urllib.request.Request(url, headers=HTTP_HEADERS)
            with urllib.request.urlopen(req, timeout=25) as resp:
                raw_data = resp.read()
            payload = json.loads(raw_data.decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            print(f"  [CATALOG WARN] {store_key}/{handle} page={page}: HTTP {exc.code}", flush=True)
            break
        except Exception as exc:
            print(f"  [CATALOG WARN] {store_key}/{handle} page={page}: {exc}", flush=True)
            break

        batch = payload.get("products", [])
        if not batch:
            break

        for p in batch:
            pid = p.get("id")
            if pid in seen_ids:
                continue
            seen_ids.add(pid)

            gallery_urls: list[str] = []
            seen_g: set[str] = set()
            for img in p.get("images", []) or []:
                src = _normalize_img_url(img.get("src", ""))
                if src and src.startswith(("http://", "https://")) and src not in seen_g:
                    seen_g.add(src)
                    gallery_urls.append(src)

            detail_urls = [u for u in _extract_body_html_images(p.get("body_html", "") or "") if u not in seen_g]
            tags_raw = p.get("tags", [])
            if isinstance(tags_raw, str):
                tags_list = [t.strip() for t in tags_raw.split(",") if t.strip()]
            else:
                tags_list = [str(t).strip() for t in (tags_raw or []) if str(t).strip()]

            p_handle = str(p.get("handle", "")).strip()
            products.append({
                "store": store_key,
                "collection_handle": handle,
                "id": pid,
                "title": str(p.get("title", "")).strip(),
                "handle": p_handle,
                "url": f"{base_url}/products/{p_handle}" if p_handle else base_url,
                "vendor": str(p.get("vendor", "")).strip(),
                "product_type": str(p.get("product_type", "")).strip(),
                "tags": tags_list,
                "gallery_images": gallery_urls,
                "detail_images": detail_urls,
            })

        if len(batch) < 250:
            break

    if products:
        _atomic_write_cache(cache_path, {
            "store": store_key,
            "handle": handle,
            "fetched_at": time.time(),
            "count": len(products),
            "products": products,
        })
    return products


# ---------------------------------------------------------------------------
# 3. Canonical Product Scorer & Strict Alt-Skin / Non-Costume Filter
# ---------------------------------------------------------------------------
def score_and_filter_product(prod: dict, query: CharacterRefQuery) -> tuple[int, str]:
    """
    Score a Shopify product dict against `CharacterRefQuery`.
    Returns `(score, reason)`:
      - Negative score => REJECTED (character mismatch, alt-skin, or non-costume)
      - Positive score => ACCEPTED with tier priority:
          DokiDoki-SSR (+110) > DokiDoki-SR (+100) > DokiDoki-R (+80) > Uwowo (+60) > DokiDoki-N (+35)
    """
    title = str(prod.get("title", "")).strip()
    handle = str(prod.get("handle", "")).strip().replace("-", " ")
    ptype = str(prod.get("product_type", "")).strip()
    store = str(prod.get("store", "")).strip().lower()
    tags_s = " ".join(str(t) for t in prod.get("tags", []))

    title_l = title.lower()
    title_and_handle = f"{title_l} {handle.lower()}"
    allow_set = {k.strip().lower() for k in query.allow_keywords if k.strip()}

    # 1. Must match at least one character search term in title or handle
    matched_term = None
    for st in query.search_terms:
        if _contains_term(title_l, st) or _contains_term(handle.lower(), st):
            matched_term = st
            break
    if matched_term is None:
        return (-100, "character_mismatch")

    # 2. Strict NON-COSTUME rejection (wigs, shoes, weapons, plush, acrylics, etc.)
    for nc in NON_COSTUME_DENYLIST:
        if nc in allow_set:
            continue
        if _contains_term(title_l, nc) or _contains_term(ptype.lower(), nc):
            return (-80, f"non_costume:{nc}")

    # Extra guard: standalone wig / shoe / prop listings that omit "cosplay wig"
    has_costume_word = any(
        _contains_term(title_l, w)
        for w in ("costume", "cosplay", "outfit", "uniform", "suit", "dress", "coat", "armor", "set")
    )
    if not _contains_term(title_l, "costume"):
        for solo_bad in ("wig", "wigs", "shoe", "boot", "heel", "sandal", "dagger", "katana", "bow", "lance", "spear", "rifle", "pistol", "prop"):
            if solo_bad in allow_set:
                continue
            if _contains_term(title_l, solo_bad) or _contains_term(ptype.lower(), solo_bad):
                return (-82, f"non_costume_solo:{solo_bad}")

    # 3. Strict ALT-SKIN rejection (global ALT_SKIN_DENYLIST + query.extra_deny)
    for deny in tuple(ALT_SKIN_DENYLIST) + tuple(query.extra_deny):
        dl = deny.strip().lower()
        if not dl or dl in allow_set:
            continue
        if _contains_term(title_and_handle, dl):
            return (-90, f"alt_skin:{dl}")

    # 4. Quality Tier Scoring (DokiDoki-SSR > DokiDoki-SR > DokiDoki-R > Uwowo > DokiDoki-N)
    score = 20
    tier_label = "generic"

    if store == "dokidoki" or "dokidoki" in title_l:
        if re.search(r"dokidoki[\s_-]*ssr\b", title_l) or _contains_term(tags_s, "dokidoki-ssr"):
            score += 110
            tier_label = "dokidoki_ssr"
        elif re.search(r"dokidoki[\s_-]*sr\b", title_l) or _contains_term(tags_s, "dokidoki-sr"):
            score += 100
            tier_label = "dokidoki_sr"
        elif re.search(r"dokidoki[\s_-]*r\b", title_l) or _contains_term(tags_s, "dokidoki-r"):
            score += 80
            tier_label = "dokidoki_r"
        elif re.search(r"dokidoki[\s_-]*n\b", title_l) or _contains_term(tags_s, "dokidoki-n"):
            score += 35
            tier_label = "dokidoki_n"
        else:
            score += 45
            tier_label = "dokidoki_std"
    elif store == "uwowo" or "uwowo" in title_l:
        score += 60
        tier_label = "uwowo"
    else:
        score += 40
        tier_label = store or "other"

    if has_costume_word:
        score += 8
    if _contains_term(title_l, "costume"):
        score += 6
    if prod.get("detail_images"):
        score += 10
    if any(_contains_term(title_l, k) for k in ("default", "original", "classic", "standard")):
        score += 5

    n_total_imgs = len(prod.get("gallery_images", [])) + len(prod.get("detail_images", []))
    if n_total_imgs == 0:
        return (-60, "no_images")
    if ("pre-sale" in title_l or "deposit" in title_l) and n_total_imgs < 2:
        score -= 15

    return (score, tier_label)


# ---------------------------------------------------------------------------
# 4. Public MediaWiki API Canonical Image Puller (Zero CAPTCHA Bypass)
# ---------------------------------------------------------------------------
_WIKI_SKIP_TOKENS = (
    "icon", "skill", "talent", "constellation", "eidolon", "trace", "avatar",
    "emote", "sticker", "chibi", "sd_", "emoji", "badge", "logo", "symbol",
    "rarity", "star", "element", "weapon", "item_", "ui_", "button", "stub",
    "map", "banner", "thumb", "favicon", "wiki", "placeholder", "flag",
)

_WIKI_BOOST_TOKENS = (
    "full", "splash", "portrait", "standing", "character", "card", "render",
    "default", "original", "costume", "outfit", "model", "turnaround", "concept",
    "artwork", "illust", "drip", "official", "sheet", "front",
)


def _wiki_api_get(api_url: str, params: dict[str, Any], timeout: int = 20) -> dict | None:
    qs = urllib.parse.urlencode(params)
    sep = "&" if "?" in api_url else "?"
    full_url = f"{api_url}{sep}{qs}"
    try:
        req = urllib.request.Request(full_url, headers=WIKI_HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
        return json.loads(raw.decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        print(f"  [WIKI WARN] {api_url} HTTP {exc.code} (skipping gracefully)", flush=True)
        return None
    except Exception as exc:
        print(f"  [WIKI WARN] {api_url} failed: {exc}", flush=True)
        return None


def fetch_wiki_canonical_images(
    api_url: str,
    page_titles: list[str],
    max_images: int = 4,
    *,
    allow_keywords: list[str] | None = None,
) -> list[tuple[str, str]]:
    """
    Query public MediaWiki `api.php` for canonical character turnaround/portrait images.
    Zero CAPTCHA bypass; fails gracefully on HTTP 403/429 or timeouts.
    Returns `[(suggested_filename, image_url), ...]`.
    """
    if not api_url or not page_titles or max_images <= 0:
        return []

    allow_set = {k.strip().lower() for k in (allow_keywords or []) if k.strip()}
    results: list[tuple[str, str]] = []
    seen_urls: set[str] = set()

    direct_files: list[str] = []
    article_titles: list[str] = []
    for t in page_titles:
        ts = str(t).strip()
        if not ts:
            continue
        if ts.lower().startswith("file:"):
            direct_files.append(ts)
        else:
            article_titles.append(ts)

    def _add_url(fname: str, url: str) -> None:
        u = _normalize_img_url(url)
        if not u.startswith(("http://", "https://")) or u in seen_urls:
            return
        seen_urls.add(u)
        clean_fn = re.sub(r"[^A-Za-z0-9._-]+", "_", fname).strip("_")[:64] or "wiki_ref.png"
        results.append((clean_fn, u))

    def _resolve_file_titles(file_titles: list[str]) -> None:
        if not file_titles or len(results) >= max_images:
            return
        for i in range(0, len(file_titles), 20):
            if len(results) >= max_images:
                break
            chunk = file_titles[i : i + 20]
            data = _wiki_api_get(api_url, {
                "action": "query",
                "format": "json",
                "titles": "|".join(chunk),
                "prop": "imageinfo",
                "iiprop": "url|size|mime",
            })
            if not data:
                continue
            pages = (data.get("query") or {}).get("pages") or {}
            # Preserve ranked order of `chunk`
            by_norm: dict[str, dict] = {}
            for page in pages.values():
                ttl = str(page.get("title", ""))
                infos = page.get("imageinfo") or []
                if infos:
                    by_norm[ttl.lower()] = infos[0]
            for ft in chunk:
                if len(results) >= max_images:
                    break
                info = by_norm.get(ft.lower())
                if not info:
                    continue
                mime = str(info.get("mime", "")).lower()
                if mime not in ("image/jpeg", "image/png", "image/webp"):
                    continue
                w = int(info.get("width", 0) or 0)
                h = int(info.get("height", 0) or 0)
                if min(w, h) < MIN_IMAGE_DIM:
                    continue
                url = str(info.get("url", ""))
                if url:
                    base_fn = ft.split(":", 1)[-1]
                    _add_url(base_fn, url)

    # 1. Explicit File: titles first
    if direct_files:
        _resolve_file_titles(direct_files)

    # 2. Article pageimages + ranked page images
    for title in article_titles:
        if len(results) >= max_images:
            break
        data = _wiki_api_get(api_url, {
            "action": "query",
            "format": "json",
            "titles": title,
            "prop": "pageimages|images",
            "piprop": "original|thumbnail",
            "pithumbsize": 1200,
            "imlimit": 50,
            "redirects": 1,
        })
        if not data:
            continue
        pages = (data.get("query") or {}).get("pages") or {}
        scored_files: list[tuple[int, str]] = []
        title_slug_tokens = [tok for tok in re.split(r"[^a-z0-9]+", title.lower()) if len(tok) >= 3]

        for page in pages.values():
            if page.get("missing") is not None:
                continue
            # Page main image (canonical infobox portrait!)
            orig = page.get("original") or {}
            if orig.get("source"):
                ow = int(orig.get("width", 0) or 0)
                oh = int(orig.get("height", 0) or 0)
                if ow == 0 or min(ow, oh) >= MIN_IMAGE_DIM:
                    src = str(orig["source"])
                    fn = Path(urllib.parse.urlparse(src).path).name or f"{title}_portrait.png"
                    _add_url(fn, src)
            elif (page.get("thumbnail") or {}).get("source"):
                th = page["thumbnail"]
                if min(int(th.get("width", 0) or 0), int(th.get("height", 0) or 0)) >= MIN_IMAGE_DIM:
                    src = str(th["source"])
                    fn = Path(urllib.parse.urlparse(src).path).name or f"{title}_thumb.png"
                    _add_url(fn, src)

            for im_entry in page.get("images") or []:
                ft = str(im_entry.get("title", ""))
                fl = ft.lower()
                if not fl.endswith((".png", ".jpg", ".jpeg", ".webp")):
                    continue
                if any(bad in fl for bad in _WIKI_SKIP_TOKENS):
                    continue
                if any(deny not in allow_set and _contains_term(fl.replace("_", " "), deny) for deny in ALT_SKIN_DENYLIST):
                    continue
                sc = 10
                if any(tok in fl for tok in title_slug_tokens):
                    sc += 25
                for boost in _WIKI_BOOST_TOKENS:
                    if boost in fl:
                        sc += 12
                scored_files.append((sc, ft))

        scored_files.sort(key=lambda pair: (-pair[0], pair[1]))
        _resolve_file_titles([ft for _, ft in scored_files[:18]])

    return results[:max_images]


# ---------------------------------------------------------------------------
# 5. RAM-Verified Image Download & Zero-Empty-Folder Batch Puller
# ---------------------------------------------------------------------------
def _download_and_verify_image_ram(url: str, timeout: int = 25) -> tuple[bytes, int, int, str] | None:
    """
    Download an image strictly into RAM, validate `>= 6 KB`, Pillow decode, and `min(w, h) >= 280 px`.
    Normalizes `.webp` -> `.jpg` (quality 92) so all downstream Pillow/reporting stages stay universal.
    Returns `(final_bytes, width, height, ext)` or `None`.
    """
    try:
        req = urllib.request.Request(url, headers=HTTP_HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except Exception:
        return None

    if len(raw) < MIN_IMAGE_BYTES:
        return None

    try:
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
            w, h = im.size
            fmt = (im.format or "").upper()
            if min(w, h) < MIN_IMAGE_DIM:
                return None
            if fmt == "PNG":
                return (raw, w, h, ".png")
            if fmt in ("JPEG", "JPG"):
                return (raw, w, h, ".jpg")
            # Normalize WEBP/other decoded images cleanly to JPEG with proper alpha compositing!
            buf = io.BytesIO()
            if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
                rgba = im.convert("RGBA")
                bg = Image.new("RGB", rgba.size, (242, 244, 248))
                bg.paste(rgba, mask=rgba.split()[3])
                out_im = bg
            else:
                out_im = im.convert("RGB")
            out_im.save(buf, format="JPEG", quality=92)
            out_bytes = buf.getvalue()
            if len(out_bytes) < MIN_IMAGE_BYTES:
                return None
            return (out_bytes, w, h, ".jpg")
    except Exception:
        return None


def _update_missing_references_log(series_root: Path, cfg: SeriesConfig, misses: list[dict[str, str]]) -> Path:
    """Idempotently upsert missing-reference entries into `<SERIES_ROOT>/MISSING_REFERENCES_LOG.md` under lock."""
    assert_writable_series_path(series_root)
    series_root.mkdir(parents=True, exist_ok=True)
    log_path = series_root / "MISSING_REFERENCES_LOG.md"

    with series_index_lock(cfg.series_code):
        existing_rows: dict[str, str] = {}
        if log_path.exists():
            for line in log_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                m = re.match(r"^\|\s*`?(C\d+)`?\s*\|", line.strip())
                if m:
                    existing_rows[m.group(1)] = line.strip()

        today = datetime.date.today().isoformat()
        for miss in misses:
            code = miss["code"]
            existing_rows[code] = (
                f"| `{code}` | `{miss['slug']}` | {miss['name']} | {miss['reason']} | {today} |"
            )

        lines = [
            f"# {cfg.series_code} - Missing Canonical References Log (`{cfg.game_name}`)",
            "",
            "> **Zero-Empty-Folder Policy**: Characters listed below had 0 verified canonical default-outfit reference images "
            "(either unavailable in live catalogs or only alt-skins/non-costumes found). No empty Drive folders were created.",
            "",
            "| Code | Slug | Character | Skip Reason | Date |",
            "| :-: | :--- | :--- | :--- | :-: |",
            *[existing_rows[k] for k in sorted(existing_rows)],
        ]
        atomic_write_text(log_path, "\n".join(lines) + "\n")
        return log_path


def pull_series_references(
    series: SeriesConfig | str,
    queries: list[CharacterRefQuery],
    proof_out: Path | None = None,
    max_imgs_per_char: int = 6,
    append_missing_log: bool = True,
    *,
    series_root_override: Path | None = None,
) -> dict[str, dict]:
    """
    Strict Zero-Empty-Folder canonical reference puller:
      1. Queries DokiDoki -> Uwowo -> MediaWiki -> direct_urls (skipping alt-skins & non-costumes).
      2. Downloads bytes into RAM first; verifies >= 6 KB, Pillow decode, min_dim >= 280 px, SHA-256 dedup.
      3. ONLY creates `<SERIES_ROOT>/Cxxx_<Slug>_Accessories/` + 6 stage dirs if >= 1 valid image succeeds.
      4. Saves `reference_sources.json` inside `01_Reference_Photos/`.
      5. Logs failures into `<SERIES_ROOT>/MISSING_REFERENCES_LOG.md` under `series_index_lock()`.
      6. Builds a `1280px` contact proof sheet if `proof_out` is provided.
    """
    cfg = get_series_config(series)
    series_root = Path(series_root_override) if series_root_override is not None else get_series_root(cfg)
    assert_writable_series_path(series_root)

    # Pre-fetch storefront catalogs once (shared 12h disk cache!)
    catalog_products: list[dict] = []
    for h in cfg.dd_handles:
        catalog_products.extend(fetch_shopify_collection_catalog("dokidoki", h))
    for h in cfg.uw_handles:
        catalog_products.extend(fetch_shopify_collection_catalog("uwowo", h))

    results: dict[str, dict] = {}
    misses: list[dict[str, str]] = []
    tiles: list[tuple[str, Path]] = []

    for q in queries:
        # 1. Rank matching canonical storefront listings
        scored_prods: list[tuple[int, str, dict]] = []
        rejected_reasons: list[str] = []
        for prod in catalog_products:
            sc, reason = score_and_filter_product(prod, q)
            if sc > 0:
                scored_prods.append((sc, reason, prod))
            elif reason != "character_mismatch":
                rejected_reasons.append(f"{reason} ({prod.get('title', '')[:40]})")
        scored_prods.sort(key=lambda t: (-t[0], t[2].get("title", "")))

        # Assemble candidate URL queue: (source_tag, kind, url, product_meta)
        candidates: list[tuple[str, str, str]] = []
        selected_products_meta: list[dict[str, Any]] = []
        for sc, tier, prod in scored_prods[:2]:
            selected_products_meta.append({
                "store": prod["store"],
                "tier": tier,
                "score": sc,
                "title": prod["title"],
                "url": prod["url"],
            })
            # Balance main gallery shots (front/full costume) + body_html flat-lay detail strips!
            for u in prod.get("gallery_images", [])[:3]:
                candidates.append((tier, "gallery", u))
            for u in prod.get("detail_images", [])[:4]:
                candidates.append((tier, "flatlay", u))

        # 2. Fallback / supplement with MediaWiki canonical images if needed
        if len(candidates) < max_imgs_per_char and cfg.wiki_apis:
            wiki_titles = list(q.wiki_titles) if q.wiki_titles else [q.slug.replace("_", " ")]
            for api_url in cfg.wiki_apis:
                if len(candidates) >= max_imgs_per_char + 3:
                    break
                w_imgs = fetch_wiki_canonical_images(
                    api_url,
                    wiki_titles,
                    max_images=max(2, max_imgs_per_char - len(candidates) + 2),
                    allow_keywords=q.allow_keywords,
                )
                for fn, u in w_imgs:
                    candidates.append(("wiki", f"wiki_{Path(fn).stem[:24]}", u))

        # 3. Verified direct URLs fallback
        for lbl, u in q.direct_urls:
            candidates.append(("direct", re.sub(r"[^A-Za-z0-9_-]+", "_", lbl)[:24] or "direct", _normalize_img_url(u)))

        # 4. RAM-first download + verification + SHA-256 deduplication
        verified_ram: list[dict[str, Any]] = []
        seen_sha: set[str] = set()
        seen_url: set[str] = set()
        for src_tag, kind, url in candidates:
            if len(verified_ram) >= max_imgs_per_char:
                break
            if url in seen_url:
                continue
            seen_url.add(url)
            res_img = _download_and_verify_image_ram(url)
            if res_img is None:
                continue
            data, w, h, ext = res_img
            sha = hashlib.sha256(data).hexdigest()
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            idx_num = len(verified_ram) + 1
            slug_l = re.sub(r"[^a-z0-9]+", "_", q.slug.lower()).strip("_")
            fname = f"{idx_num:02d}_{slug_l}_{src_tag}_{kind}{ext}"
            verified_ram.append({
                "file": fname,
                "bytes": data,
                "source": src_tag,
                "kind": kind,
                "w": w,
                "h": h,
                "kb": round(len(data) / 1024.0, 1),
                "sha256": sha,
                "url": url,
            })

        # 5. ZERO-EMPTY-FOLDER GUARANTEE!
        if not verified_ram:
            reason_str = (
                f"0 canonical images verified (rejected: {', '.join(rejected_reasons[:3])})"
                if rejected_reasons
                else "0 canonical storefront/wiki matches found"
            )
            print(f"  [MISS] {cfg.series_code}-{q.code} {q.slug}: {reason_str} -> ZERO Drive folder created!", flush=True)
            misses.append({"code": q.code, "slug": q.slug, "name": q.name, "reason": reason_str})
            results[q.code] = {
                "status": "MISSING",
                "code": q.code,
                "slug": q.slug,
                "name": q.name,
                "downloaded": 0,
                "reason": reason_str,
            }
            continue

        # 6. Only NOW create character folder + 6 stage dirs and write verified bytes!
        folder_name = f"{q.code}_{q.slug}_Accessories"
        char_dir = series_root / folder_name
        assert_writable_series_path(char_dir)
        for sd in STAGE_DIRS:
            (char_dir / sd).mkdir(parents=True, exist_ok=True)
        ref_dir = char_dir / "01_Reference_Photos"

        saved_meta: list[dict[str, Any]] = []
        for item in verified_ram:
            dst = ref_dir / item["file"]
            dst.write_bytes(item["bytes"])
            saved_meta.append({
                "file": item["file"],
                "source": item["source"],
                "kind": item["kind"],
                "w": item["w"],
                "h": item["h"],
                "kb": item["kb"],
                "sha256": item["sha256"],
                "url": item["url"],
            })

        src_payload = {
            "code": f"{cfg.series_code}-{q.code}",
            "series_code": cfg.series_code,
            "game": cfg.game_name,
            "character": q.name,
            "slug": q.slug,
            "allow_keywords": list(q.allow_keywords),
            "product_title": selected_products_meta[0]["title"] if selected_products_meta else "",
            "product_url": selected_products_meta[0]["url"] if selected_products_meta else "",
            "selected_products": selected_products_meta,
            "fetched_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "images": saved_meta,
        }
        atomic_write_text(ref_dir / "reference_sources.json", json.dumps(src_payload, indent=2))
        print(
            f"  [OK] {cfg.series_code}-{q.code} {q.slug:18s} -> {len(saved_meta)} verified ref images in {folder_name}",
            flush=True,
        )
        results[q.code] = {
            "status": "FOUND",
            "code": q.code,
            "slug": q.slug,
            "name": q.name,
            "folder": str(char_dir),
            "downloaded": len(saved_meta),
            "selected_products": selected_products_meta,
            "images": saved_meta,
        }

        for sm in saved_meta[:2]:
            tiles.append((f"{q.code} {q.slug} | {sm['source']} ({sm['w']}x{sm['h']})", ref_dir / sm["file"]))

    # 7. Log missing-ref skips atomically under series_index_lock()
    if append_missing_log and misses:
        _update_missing_references_log(series_root, cfg, misses)

    # 8. Build compact 1280px contact proof sheet for visual canonical verification
    if proof_out is not None and tiles:
        proof_path = Path(proof_out)
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        tw, th = 320, 320  # 4 * 320 = 1280 px wide!
        hdr = 42
        canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (18, 20, 26))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(32, 36, 52))
        draw.text(
            (12, 12),
            f"{cfg.series_code} ({cfg.game_name}) Canonical Reference Proof | {sum(1 for r in results.values() if r['status']=='FOUND')} Found, {len(misses)} Skipped",
            fill=(255, 232, 128),
        )
        for i, (lbl, imp) in enumerate(tiles):
            r, c = divmod(i, cols)
            im = Image.open(imp).convert("RGB")
            if im.height > im.width * 2.2:
                im = im.crop((0, 0, im.width, min(im.height, int(im.width * 1.4))))
            im.thumbnail((tw - 10, th - 26), Image.Resampling.LANCZOS)
            canvas.paste(im, (c * tw + (tw - im.width) // 2, hdr + r * th + 22 + (th - 26 - im.height) // 2))
            draw.text((c * tw + 6, hdr + r * th + 4), lbl[:44], fill=(255, 232, 120))
        proof_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(proof_path, quality=88)
        print(f"  [PROOF] Saved 1280px reference contact sheet: {proof_path}", flush=True)

    return results


if __name__ == "__main__":
    print(
        f"cosplay_ref_puller.py OK | ALT_SKIN_DENYLIST={len(ALT_SKIN_DENYLIST)} terms | "
        f"NON_COSTUME_DENYLIST={len(NON_COSTUME_DENYLIST)} terms | cache={CACHE_DIR}"
    )
