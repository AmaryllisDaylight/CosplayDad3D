#!/usr/bin/env python3
"""
SEO-Upgraded @CosplayDad3D Bio Link Hub Compiler (`links_hub_seo.py`)
=====================================================================
Sprint: `seo_sprint_03_links_hub` (Wave A, isolated R&D; promote via `seo_sprint_07_integrate`
to `cosplaydad/publishing/links_hub_seo.py`).

Fixes the real production bugs in `pwa_public/links.html` / `url_stamper.py`:

* `url_stamper._card_meta_for_specs()` derives the card tag from the coarse `archetype`
  field, so `MW_265` Cat Butt Coasters became "Wearable Cosplay STL" and `MW_93` Kitsune
  became "Workshop Utility Suite".  -> `classify_model_for_hub()` maps every live model
  deterministically into the 8 approved MakerWorld Collections.
* The hub was a flat list of 65 cards with no `<meta name="description">`, canonical,
  Open Graph, Twitter Card or JSON-LD.  -> `render_links_hub_html()` emits a semantic,
  categorized, crawlable page with full metadata + `CollectionPage` / `ItemList` JSON-LD.
* Future `stamp_makerworld_url` runs must never regress.  -> `upgrade_existing_links_html()`
  and `card_meta_from_specs()` are drop-in hooks for `url_stamper.py`.
* Kevin's 3-minute Google Search Console kit -> `generate_gsc_checklist()`.

Studio guardrails enforced in code: VelvetCaliper / `accessories.html` firewall, private /
legacy listings (Doughboy pool plug) excluded, zero personal full-name leakage, zero banned
IP tokens, GrimDad tabletop branding, MakerWorld Exclusive never mentioned/flipped.

Google Drive is READ-ONLY for this module: it only ever *reads*
`live_makerworld_links.json` and `catalog_master.json`.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import re
from dataclasses import dataclass, field, asdict
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

SPRINT_ID = "seo_sprint_03_links_hub"
SITE_ORIGIN = "https://cosplaydad3d.web.app"
MW_PROFILE_URL = "https://makerworld.com/en/@CosplayDad3D"
OG_IMAGE_URL = f"{SITE_ORIGIN}/images/og_share_banner.jpg"
ANALYTICS_SCRIPT_TAG = '<script src="/analytics.js" defer></script>'
GSC_META_NAME = "google-site-verification"
PINTEREST_VERIFY_META = '<meta name="p:domain_verify" content="6f5fa28e461b8ea6663dde1b9bc16885" />'

HERE = Path(__file__).resolve().parent
FIXTURE_SNAPSHOT = HERE / "fixtures" / "live_sources_snapshot.json"

# ---------------------------------------------------------------------------
# 1. The 8 approved MakerWorld Collections (SHARED_STATE.md, Dec 27 2026)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HubCollection:
    key: str
    name: str            # exact approved MakerWorld collection name
    pill: str            # short quick-jump pill label
    section_id: str      # `<section id="...">`
    emoji: str
    tag_line: str        # concise human card tag line
    blurb: str           # SEO section intro copy
    mw_collection_url: str
    pinned: Optional[int] = None


COLLECTIONS: Tuple[HubCollection, ...] = (
    HubCollection(
        "start_here", "Start Here - Best Of", "Start Here", "cat-start-here", "⭐",
        "Start Here • Best Of",
        "Our most-printed, most-collected free models. New here? Start with these.",
        "https://makerworld.com/en/collections/46526196-start-here-best-of", 1,
    ),
    HubCollection(
        "grimdad", "GrimDad Tabletop", "GrimDad Tabletop", "cat-grimdad-tabletop", "🎲",
        "GrimDad • 28–32mm Tabletop",
        "GrimDad is the @CosplayDad3D tabletop line: parametric miniature bases, movement trays, "
        "base converters, display plinths and support-free 28–32mm scatter terrain.",
        "https://makerworld.com/en/collections/45271324-grimdad-tabletop", 3,
    ),
    HubCollection(
        "armor", "Cosplay Armor & Bracers", "Cosplay Armor", "cat-cosplay-armor", "🛡️",
        "Wearable Cosplay Armor",
        "Wearable 3D printed cosplay bracers, pauldrons, chainmail and battle props with "
        "1-inch strap slots and ready-to-slice Bambu Studio profiles.",
        "https://makerworld.com/en/collections/45271289-cosplay-armor-bracers", 2,
    ),
    HubCollection(
        "embercore", "EmberCore & Lanterns", "EmberCore LED", "cat-embercore-led", "🔥",
        "EmberCore LED Prop",
        "EmberCore LED cosplay props, glowing lanterns and lamps with illustrated build guides.",
        "https://makerworld.com/en/collections/45271284-embercore-lanterns", 4,
    ),
    HubCollection(
        "masks", "Masks & Headsets", "Masks", "cat-masks", "🎭",
        "Cosplay Mask & Headset",
        "Wearable cosplay masks, anime interface headsets and wig-safe hair accessories.",
        "https://makerworld.com/en/collections/46526283-masks-headsets",
    ),
    HubCollection(
        "shelf", "Shelf Sitters & Book Nooks", "Shelf Sitters", "cat-shelf-sitters", "📚",
        "Bookshelf Edge Sitter",
        "Cozy bookshelf edge sitters, book nooks and shelf dioramas that print in one piece.",
        "https://makerworld.com/en/collections/45271305-shelf-sitters-book-nooks",
    ),
    HubCollection(
        "functional", "Functional & Gifts", "Functional", "cat-functional", "🎁",
        "Functional & Home Decor",
        "Useful prints and quick gifts: coasters, ornaments, desk docks, door knockers and customizers.",
        "https://makerworld.com/en/collections/45271328-functional-gifts",
    ),
    HubCollection(
        "fidgets", "Fidgets", "Fidgets", "cat-fidgets", "🌀",
        "Print-in-Place Fidget",
        "Support-free print-in-place fidget spinners, spiral cones and twist boxes with zero TPU.",
        "https://makerworld.com/en/collections/45271300-fidgets",
    ),
)
COLLECTIONS_BY_KEY: Dict[str, HubCollection] = {c.key: c for c in COLLECTIONS}
CATEGORY_KEYS: Tuple[str, ...] = tuple(c.key for c in COLLECTIONS if c.key != "start_here")
PRIVATE_KEY = "PRIVATE"

# Featured `Start Here - Best Of` pins (an overlay: models keep their primary collection too).
FEATURED_START_HERE: Tuple[str, ...] = (
    "MW_60_XL", "MW_35", "MW_52AL", "MW_37AL", "MW_61", "MW_311A", "MW_311B",
    "MW_304B", "MW_93", "MW_88", "SCAD_01", "MW_502", "MW_201", "MW_265",
)

# Direct-web exclusives (site graph discovery strip).  Labels may be refined from the live
# `pwa_public/<slug>/index.html` <title> (read-only).
DIRECT_WEB_EXCLUSIVES: Tuple[Dict[str, str], ...] = (
    {"path": "/rina/", "emoji": "🎭", "label": "Rina-chan Board Flip-Up Cosplay Mask",
     "note": "Web exclusive • Magnetic + 8-inch LCD editions"},
    {"path": "/caitlyn/", "emoji": "🌹", "label": "Crystal Rose Rifle 52.8in Full-Scale Cosplay Prop",
     "note": "Web exclusive • 8-plate full-scale kit + PDF guide"},
    {"path": "/rei/", "emoji": "🎧", "label": "Evangelion Rei Ayanami Interface Headset",
     "note": "Direct download • AMS .3MF profiles"},
    {"path": "/asuka/", "emoji": "🎧", "label": "Evangelion Asuka Langley Interface Headset",
     "note": "Direct download • AMS .3MF profiles"},
    {"path": "/", "emoji": "🏠", "label": "Full @CosplayDad3D Library",
     "note": "Every model, guide & multi-color .3MF profile"},
)

# ---------------------------------------------------------------------------
# 2. Firewalls (VelvetCaliper, private pool, personal name, IP)
# ---------------------------------------------------------------------------

FIREWALL_PATTERNS: Tuple[str, ...] = (
    r"velvet\s*caliper", r"\bvc_\d*", r"accessories\.html", r"cosplay_accessories_catalog",
    r"\bnora\b", r"cults3d",
)
PRIVATE_PATTERNS: Tuple[str, ...] = (
    r"pool[\s_-]*plug", r"doughboy", r"3565617", r"99_private", r"private[\s_]*gift",
    r"do_not_upload", r"\blegacy_pool",
)
PRIVATE_STATUSES = frozenset({"PRIVATE", "LEGACY", "WITHDRAWN", "SHELVED", "PRIVATE_GIFT", "DRAFT", "RESTRICTED"})
# Public identity is @CosplayDad3D / GrimDad only.
PERSONAL_NAME_PATTERNS: Tuple[str, ...] = (r"mc\s*kinney", r"\bkevin\b")

_FALLBACK_BANNED_IP: Tuple[str, ...] = (
    "arcane", "netflix", "fortiche", "warhammer", "40k", "age of sigmar", "citadel miniatures",
    "citadel paint", "space marine", "kill team", "necromunda", "horus heresy",
    "dungeons and dragons", "dnd", "battletech", "disney", "star wars", "marvel", "nintendo",
    "pokemon", "games workshop", "adeptus", "astartes", "tyranid", "necron", "aeldari", "eldar",
)


def banned_ip_tokens() -> Tuple[str, ...]:
    """`ip_and_seo.BANNED_IP_TOKENS` + `audit_rules_v2.TERRAIN_IP_REDLIST` (fallback if not importable)."""
    toks = set(_FALLBACK_BANNED_IP)
    try:
        from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS  # type: ignore

        toks.update(t.lower() for t in BANNED_IP_TOKENS)
    except Exception:  # pragma: no cover - fallback path
        pass
    try:
        from cosplaydad.publishing.audit_rules_v2 import TERRAIN_IP_REDLIST  # type: ignore

        toks.update(t.lower() for t in TERRAIN_IP_REDLIST)
    except Exception:  # pragma: no cover
        pass
    return tuple(sorted(toks))


def _any_match(patterns: Iterable[str], text: str) -> Optional[str]:
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return m.group(0)
    return None


def find_ip_hits(text: str, tokens: Optional[Sequence[str]] = None) -> List[str]:
    low = text.lower()
    hits = []
    for tok in tokens or banned_ip_tokens():
        if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", low):
            hits.append(tok)
    return hits


def is_firewalled(*texts: str) -> bool:
    return _any_match(FIREWALL_PATTERNS, " ".join(t or "" for t in texts)) is not None


def is_private(*texts: str) -> bool:
    return _any_match(PRIVATE_PATTERNS, " ".join(t or "" for t in texts)) is not None


# ---------------------------------------------------------------------------
# 3. Deterministic 8-Collection classifier
# ---------------------------------------------------------------------------

_TABLETOP_KEY_TO_CODE = {
    "01_Universal_Miniature_Bases": "SCAD_01",
    "02_Parametric_Movement_Trays": "SCAD_02",
    "03_Base_Size_Converters": "SCAD_03",
    "04_Display_Plinths_And_Flight_Stands": "SCAD_04",
    "01_Hype_Chains_And_Warriors_Vault": "SUITE_01",
}

# Verified live MakerWorld collection overrides (keep web links.html 1:1 with MakerWorld).
# Checked live Dec 28, 2026 by Cooper: MW_70 (3792443) is filed in Cosplay Armor & Bracers only.
VERIFIED_MW_COLLECTION_OVERRIDES: Dict[str, str] = {
    "MW_70": "armor",
}

# Ordered rule cascade.  Each rule: (collection_key, field, regex).  `field` is "title"
# (MakerWorld title only) or "all" (title + folder words + code + series band).
_RULES: Tuple[Tuple[str, str, str], ...] = (
    ("grimdad", "all", r"grimdad|\btabletop[_ ]suite\b|\btabletop[_ ]terrain\b|miniature bases|movement trays|"
                       r"base size converters?|display plinths?|flight stands?|scatter pack|\b(28|32)\s?mm\b|"
                       r"wargaming|\bterrain\b"),
    ("armor", "all", r"bracer|pauldron|chain\s?mail|gauntlet|greaves?\b|vambrace|breastplate|\barmou?r\b|"
                     r"chest\s?plate|shoulder"),
    ("masks", "all", r"\bmasks?\b|headset|helmet|visor|hair\s?(clips?|feathers?|flowers?|crest|pins?)|\bwig\b|"
                     r"tiara|circlet|crown"),
    ("embercore", "title", r"embercore|lantern|\blamp\b|\bled\b|sconce|night\s?light"),
    ("armor", "title", r"(battle|war)\s+hammer|cosplay\s+(weapon|prop)\b|"
                       r"\b(sword|axe|hammer|spear|staff|rifle|blaster|shield)\s+prop\b"),
    ("fidgets", "all", r"fidget|spinner|twist\s+iris|iris\s+(vault|box)|passthrough|squish|clicker|"
                       r"infinity\s+cube|eversion"),
    ("shelf", "all", r"\bshelf\b|shelf-edge|bookshelf|book\s?nook|sitter|book\s+(holder|cradle)|bookend|"
                     r"diorama|\bledge\b|\btbr\b|library"),
)


@dataclass
class HubClassification:
    collection_key: str
    collection_name: str
    emoji: str
    tag_line: str
    section_id: str
    code: str
    featured: bool = False
    public: bool = True
    rule: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


def canonical_code(record: Mapping[str, Any]) -> str:
    """Stable studio code (`MW_93`, `MW_60_XL`, `SCAD_01`, `SUITE_01`, `MW_304B`)."""
    key = str(record.get("key") or record.get("folder") or record.get("id") or "")
    if key in _TABLETOP_KEY_TO_CODE:
        return _TABLETOP_KEY_TO_CODE[key]
    if key.startswith("MW_60_Flinns_Lantern_XL"):
        return "MW_60_XL"
    if key.startswith("MW_60_Flins_Lantern_Wall_Hook"):
        return "MW_60_HOOK"
    m = re.match(r"(MW_\d+[A-Z]*)(?=_|$)", key)
    if m:
        return m.group(1)
    short = str(record.get("short_id") or record.get("code") or "").strip()
    return short or key or "UNKNOWN"


def classify_model_for_hub(record: Mapping[str, Any]) -> HubClassification:
    """
    Deterministically map one live model record into exactly one of the 7 primary approved
    Collections (+ the `Start Here - Best Of` featured overlay), or `PRIVATE` (excluded).

    Accepts registry entries (`mw_title`, `short_id`, `archetype`), catalog rows
    (`title`, `code`, `series_band`, `publish_status`) or merged dicts; `key`/`folder`
    is the Drive folder key (`data-model`).
    """
    key = str(record.get("key") or record.get("folder") or record.get("id") or "")
    title = str(record.get("mw_title") or record.get("title") or "")
    code = canonical_code(record)
    status = str(record.get("publish_status") or record.get("status") or "").upper()
    url = str(record.get("url") or record.get("makerworld_url") or "")
    series = str(record.get("series_band") or "")

    blob_all = " ".join([title, key.replace("_", " "), code, series.replace("_", " ")]).lower()
    blob_title = title.lower()

    if status in PRIVATE_STATUSES or is_private(key, title, url, code) or is_firewalled(key, title, url, code):
        return HubClassification(PRIVATE_KEY, "PRIVATE (excluded)", "", "", "", code, False, False, "private")

    chosen = "functional"
    rule_hit = "default"
    if code in VERIFIED_MW_COLLECTION_OVERRIDES:
        chosen, rule_hit = VERIFIED_MW_COLLECTION_OVERRIDES[code], f"verified_mw_override:{code}"
    elif re.match(r"MW_5\d\d", code):
        chosen, rule_hit = "grimdad", "code_band_MW_5xx"
    else:
        for coll_key, fld, pat in _RULES:
            hay = blob_title if fld == "title" else blob_all
            m = re.search(pat, hay, re.IGNORECASE)
            if m:
                chosen, rule_hit = coll_key, f"{coll_key}:{m.group(0)}"
                break

    coll = COLLECTIONS_BY_KEY[chosen]
    return HubClassification(
        collection_key=coll.key,
        collection_name=coll.name,
        emoji=coll.emoji,
        tag_line=coll.tag_line,
        section_id=coll.section_id,
        code=code,
        featured=code in FEATURED_START_HERE,
        public=True,
        rule=rule_hit,
    )


# ---------------------------------------------------------------------------
# 4. Data loading (Drive READ-ONLY) + public model assembly
# ---------------------------------------------------------------------------


@dataclass
class HubModel:
    key: str
    code: str
    title: str
    url: str
    desc: str
    collection_key: str
    emoji: str
    tag_line: str
    featured: bool = False
    mw_id: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


_MW_ID_RE = re.compile(r"/models/(\d+)")
_CHAR_COUNT_JUNK_RE = re.compile(r"\s*\[\d+\s*/\s*\d+\s*chars?\]\s*", re.IGNORECASE)


def mw_numeric_id(url: str) -> int:
    m = _MW_ID_RE.search(url or "")
    return int(m.group(1)) if m else 0


# Generic slicer boilerplate that `url_stamper` stamps when a model has no file note.  It is
# thin duplicate content (14 cards shared one line) and often factually wrong (coasters,
# fidgets and gift cards do not need "Organic Tree Supports").
GENERIC_DESC_RE = re.compile(
    r"^\s*(?:0\.\d+\s*mm(?:\s*[–-]\s*0\.\d+\s*mm)?\s*•\s*(?:organic\s+tree\s+supports.*|zero\s+supports|tree.*)|"
    r"1-piece print ready to slice and print at 0\.\d+ mm layers.*)\s*$",
    re.IGNORECASE,
)

# Curated, title-grounded card copy (no invented print specs) for models whose registry
# desc is generic boilerplate.  Keyed by canonical code.
CURATED_CARD_COPY: Dict[str, str] = {
    "MW_37AL": "Many-eyed eldritch tyrant & writhing tentacles sculpted around a wearable forearm bracer.",
    "MW_44AL": "Ghostly void wraith & swirling runic smoke wrapped around a wearable forearm bracer.",
    "MW_52AL": "Elven openwork filigree with gem settings on a lightweight wearable forearm bracer.",
    "MW_51AL": "Striking skeletal cobra coiled around a wearable forearm bracer, fangs bared.",
    "MW_49AL": "Living bark, mushrooms & creeping vines for forest druid and ranger cosplay.",
    "MW_43AL": "Dwarven forge anvil & hammer relief bracer for blacksmith and dwarf cosplay.",
    "MW_28": "Demonic skull battle hammer with runic engraving, sized as a cosplay prop.",
    "MW_31": "Flexible print-in-place European 4-in-1 chainmail sheet, no ring assembly needed.",
    "MW_35": "Holy hand grenade cosplay prop with an EmberCore LED glow core.",
    "MW_304B": "Theatrical Freak Circus jester mask for cosplay, conventions & stage.",
    "MW_86": "Chubby baby pygmy hippo that lounges on the edge of a bookshelf, printed in one piece.",
    "MW_226": "Sleeping cat draped over a shelf ledge: a cozy one-piece bookshelf sitter.",
    "MW_265": "Cheeky cat butt filigree coasters with a matching fluted caddy, a gag gift for cat people.",
    "MW_258": "Fantasy sword-shaped pick that clears lint out of phone charging ports.",
    "MW_262": "Two-tool kit that slips festival wristbands off so you can keep them as keepsakes.",
    "MW_263": "Customizable 4-color AMS gift card for gifting digital cash in style.",
    "SUITE_01": "Live customizer: type your team words to generate hype chains & award medallions.",
    "MW_259": "Squishy accordion torus fidget that flexes like rubber with no TPU needed.",
}


def title_core(title: str) -> str:
    core = re.split(r"\s+[-—|]\s+|\s+\(", str(title or ""))[0].strip()
    return core or str(title or "").strip()


def card_desc_for(code: str, title: str, raw_desc: str, collection_key: str) -> str:
    """Specific, non-boilerplate card copy: registry desc > curated copy > title-grounded template."""
    coll = COLLECTIONS_BY_KEY.get(collection_key, COLLECTIONS_BY_KEY["functional"])
    desc = sanitize_public_text(raw_desc, fallback="")
    if desc and not GENERIC_DESC_RE.match(desc):
        return desc
    if code in CURATED_CARD_COPY:
        return CURATED_CARD_COPY[code]
    return f"{title_core(title)}: free {coll.tag_line.split('•')[-1].strip().lower()} STL with a ready-to-slice Bambu Studio .3mf."


def sanitize_public_text(text: str, fallback: str = "") -> str:
    """Strip copy-desk junk (`[43/50 chars]`) and refuse any firewalled / personal-name text."""
    t = _CHAR_COUNT_JUNK_RE.sub(" ", str(text or ""))
    t = " ".join(t.split())
    if not t:
        return fallback
    if _any_match(PERSONAL_NAME_PATTERNS, t) or is_firewalled(t) or is_private(t):
        return fallback
    return t


def _resolve_drive_root(drive_root: Optional[Path]) -> Optional[Path]:
    if drive_root:
        return Path(drive_root)
    try:
        from cosplaydad.config import find_drive_root  # type: ignore

        return Path(find_drive_root())
    except Exception:
        return None


def load_registry_models(registry_path: Path) -> Dict[str, Dict[str, Any]]:
    """Read `live_makerworld_links.json` -> `{folder_key: entry}` (read-only, tolerant)."""
    p = Path(registry_path)
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}
    models = data.get("models") if isinstance(data, dict) else None
    return dict(models) if isinstance(models, dict) else {}


def load_hub_sources(drive_root: Optional[Path] = None, *, allow_snapshot: bool = True) -> Dict[str, Any]:
    """
    Load `{"registry": {...}, "catalog": [...], "source": "drive"|"snapshot"}`.
    Google Drive is read-only here.  Falls back to the hermetic fixture snapshot.
    """
    root = _resolve_drive_root(drive_root)
    if root is not None:
        reg_p = root / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json"
        cat_p = root / "catalog_master.json"
        if reg_p.is_file():
            registry = load_registry_models(reg_p)
            catalog: List[Dict[str, Any]] = []
            if cat_p.is_file():
                try:
                    catalog = list(json.loads(cat_p.read_text(encoding="utf-8")).get("models", []))
                except Exception:
                    catalog = []
            return {"registry": registry, "catalog": catalog, "source": "drive", "registry_path": str(reg_p)}
    if allow_snapshot and FIXTURE_SNAPSHOT.is_file():
        snap = json.loads(FIXTURE_SNAPSHOT.read_text(encoding="utf-8"))
        return {"registry": snap["registry"], "catalog": snap["catalog"], "source": "snapshot",
                "registry_path": str(FIXTURE_SNAPSHOT)}
    raise FileNotFoundError("No live_makerworld_links.json on Drive and no fixture snapshot available.")


def write_fixture_snapshot(sources: Mapping[str, Any], path: Path = FIXTURE_SNAPSHOT) -> Path:
    """Persist a slim hermetic snapshot (inside the sprint fence) for offline tests."""
    keep = ("id", "code", "title", "publish_status", "series_band", "makerworld_url", "stage")
    cat = [{k: m.get(k) for k in keep} for m in sources.get("catalog", [])
           if m.get("publish_status") or m.get("makerworld_url")]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"registry": sources["registry"], "catalog": cat}, indent=1,
                               ensure_ascii=False), encoding="utf-8")
    return path


def build_public_models(
    registry: Mapping[str, Mapping[str, Any]],
    catalog: Sequence[Mapping[str, Any]] = (),
    *,
    extra_candidates: Sequence[Mapping[str, Any]] = (),
    require_catalog_live: bool = True,
) -> Tuple[List[HubModel], List[Dict[str, Any]]]:
    """
    Merge registry (URL source of truth) + catalog (status source of truth) into the public
    hub list.  Returns `(public_models, excluded)`; excluded rows carry a `reason`.
    """
    cat_by_id = {str(m.get("id")): m for m in catalog}
    public: List[HubModel] = []
    excluded: List[Dict[str, Any]] = []

    candidates: List[Dict[str, Any]] = []
    for key, entry in registry.items():
        rec = dict(entry)
        rec["key"] = key
        cat = cat_by_id.get(key)
        if cat:
            rec.setdefault("series_band", cat.get("series_band"))
            rec["publish_status"] = cat.get("publish_status") or rec.get("publish_status", "")
            rec["_in_catalog"] = True
        candidates.append(rec)
    for extra in extra_candidates:
        rec = dict(extra)
        rec.setdefault("key", rec.get("folder") or rec.get("id") or rec.get("short_id") or "EXTRA")
        candidates.append(rec)

    seen_keys = set()
    for rec in candidates:
        key = rec["key"]
        url = str(rec.get("url") or rec.get("makerworld_url") or "")
        title = str(rec.get("mw_title") or rec.get("title") or "")
        cls = classify_model_for_hub(rec)
        if not cls.public:
            excluded.append({"key": key, "title": title, "url": url, "reason": "private_or_firewalled"})
            continue
        status = str(rec.get("publish_status") or "").upper()
        if require_catalog_live and catalog and rec.get("_in_catalog") and status not in ("LIVE", ""):
            excluded.append({"key": key, "title": title, "url": url, "reason": f"catalog_status_{status}"})
            continue
        if not re.match(r"^https://(www\.)?makerworld\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?models/\d+", url):
            excluded.append({"key": key, "title": title, "url": url, "reason": "no_live_model_url"})
            continue
        if key in seen_keys:
            continue
        seen_keys.add(key)
        coll = COLLECTIONS_BY_KEY[cls.collection_key]
        public.append(HubModel(
            key=key,
            code=cls.code,
            title=sanitize_public_text(title, fallback=cls.code),
            url=url,
            desc=card_desc_for(cls.code, title, rec.get("desc_line", ""), cls.collection_key),
            collection_key=cls.collection_key,
            emoji=cls.emoji,
            tag_line=cls.tag_line,
            featured=cls.featured,
            mw_id=mw_numeric_id(url),
        ))
    return sort_models(_dedupe_descs(public)), excluded


def _dedupe_descs(models: List[HubModel]) -> List[HubModel]:
    """Guarantee unique card copy: any later duplicate falls back to the title-grounded template."""
    seen: Dict[str, str] = {}
    for m in sorted(models, key=lambda x: (-x.mw_id, x.key)):
        if m.desc in seen:
            coll = COLLECTIONS_BY_KEY[m.collection_key]
            m.desc = (f"{title_core(m.title)}: free {coll.tag_line.split('•')[-1].strip().lower()} "
                      f"STL with a ready-to-slice Bambu Studio .3mf.")
        seen[m.desc] = m.key
    return models


def sort_models(models: Sequence[HubModel]) -> List[HubModel]:
    """Collection order, then newest MakerWorld listing first (higher numeric ID), then key."""
    order = {k: i for i, k in enumerate(CATEGORY_KEYS)}
    return sorted(models, key=lambda m: (order.get(m.collection_key, 99), -m.mw_id, m.key))


def load_direct_web_exclusives(pwa_root: Optional[Path] = None) -> List[Dict[str, str]]:
    """Direct-web exclusive strip; reads live page titles from `pwa_public/` read-only when present."""
    out: List[Dict[str, str]] = []
    for item in DIRECT_WEB_EXCLUSIVES:
        it = dict(item)
        if pwa_root is not None and it["path"] != "/":
            idx = Path(pwa_root) / it["path"].strip("/") / "index.html"
            if idx.is_file():
                m = re.search(r"<title>(.*?)</title>", idx.read_text(encoding="utf-8", errors="ignore"), re.S | re.I)
                if m:
                    t = html.unescape(m.group(1)).split(" — @CosplayDad3D")[0].split(" | @CosplayDad3D")[0].strip()
                    t = re.sub(r"^Prestige Select\s+", "", t)
                    if t and not find_ip_hits(t) and not _any_match(PERSONAL_NAME_PATTERNS, t) and len(t) <= 80:
                        it["label"] = t
        out.append(it)
    return out


# ---------------------------------------------------------------------------
# 5. SEO HTML renderer
# ---------------------------------------------------------------------------

_CSS = """
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html { scroll-behavior: smooth; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top, #162231 0%, #0b0f16 70%);
      color: #f8fafc; min-height: 100vh; padding: 28px 16px 48px;
    }
    .wrap { max-width: 520px; margin: 0 auto; }
    header.hero { text-align: center; }
    .badge {
      display: inline-block; background: #14ca76; color: #061a10;
      font-weight: 800; font-size: 12px; letter-spacing: 0.06em;
      padding: 6px 14px; border-radius: 999px; margin-bottom: 12px;
    }
    h1 { font-size: 28px; font-weight: 800; margin-bottom: 6px; }
    p.sub { color: #cbd5e1; font-size: 14px; line-height: 1.45; margin-bottom: 18px; }
    .tip {
      background: rgba(232, 179, 86, 0.12); border: 1px solid rgba(232, 179, 86, 0.45);
      color: #f6d28b; font-size: 12.5px; border-radius: 12px; padding: 10px 12px; margin-bottom: 16px; text-align: center;
    }
    nav.pills {
      position: sticky; top: 0; z-index: 5; display: flex; gap: 8px; overflow-x: auto;
      padding: 10px 2px; margin: 0 -2px 14px; background: rgba(11, 15, 22, 0.92);
      -webkit-overflow-scrolling: touch; scrollbar-width: none;
    }
    nav.pills::-webkit-scrollbar { display: none; }
    nav.pills a {
      flex: 0 0 auto; text-decoration: none; color: #e2e8f0; font-size: 12.5px; font-weight: 700;
      background: #121924; border: 1px solid #243244; border-radius: 999px; padding: 7px 12px; white-space: nowrap;
    }
    nav.pills a:hover, nav.pills a:focus { border-color: #14ca76; color: #14ca76; }
    nav.webx {
      background: linear-gradient(135deg, rgba(56, 189, 248, 0.10) 0%, rgba(20, 202, 118, 0.08) 100%);
      border: 1px solid rgba(56, 189, 248, 0.40); border-radius: 14px; padding: 12px; margin-bottom: 22px;
    }
    nav.webx h2 { font-size: 13px; letter-spacing: 0.06em; text-transform: uppercase; color: #7dd3fc; margin-bottom: 8px; }
    nav.webx ul { list-style: none; display: grid; gap: 6px; }
    nav.webx a { display: block; text-decoration: none; color: #f8fafc; font-size: 14px; font-weight: 700; }
    nav.webx a span { display: block; color: #94a3b8; font-size: 12px; font-weight: 500; }
    section.cat { margin: 26px 0 8px; scroll-margin-top: 64px; }
    section.cat h2 { font-size: 19px; font-weight: 800; margin-bottom: 4px; display: flex; align-items: center; gap: 8px; }
    section.cat h2 .count { font-size: 12px; color: #061a10; background: #14ca76; border-radius: 999px; padding: 2px 8px; }
    p.sec-desc { color: #94a3b8; font-size: 13px; line-height: 1.45; margin-bottom: 6px; }
    a.sec-link { display: inline-block; color: #14ca76; font-size: 12.5px; font-weight: 700; text-decoration: none; margin-bottom: 12px; }
    a.btn {
      display: block; text-decoration: none; text-align: left;
      background: #121924; border: 2px solid #243244; border-radius: 16px;
      padding: 15px 18px; margin-bottom: 12px; transition: transform 0.12s, border-color 0.12s;
    }
    a.btn:hover, a.btn:focus { transform: translateY(-2px); border-color: #14ca76; }
    a.btn.primary { border-color: #14ca76; background: linear-gradient(135deg, #112620 0%, #121924 100%); }
    .btn-tag { font-size: 11px; font-weight: 800; color: #14ca76; text-transform: uppercase; letter-spacing: 0.05em; }
    .btn-title { font-size: 16.5px; font-weight: 800; color: #ffffff; margin: 3px 0; }
    .btn-desc { font-size: 13px; color: #94a3b8; }
    .top { display: inline-block; color: #64748b; font-size: 12px; text-decoration: none; margin-top: 2px; }
    footer { text-align: center; color: #64748b; font-size: 12px; margin-top: 30px; line-height: 1.6; }
    footer a { color: #94a3b8; }
"""


def _e(s: Any) -> str:
    return html.escape(str(s), quote=True)


def _card_html(m: HubModel, *, featured_copy: bool = False) -> str:
    feat_attr = ' data-featured="true"' if featured_copy else ""
    return (
        f'      <a class="btn" data-model="{_e(m.key)}" data-collection="{_e(m.collection_key)}"{feat_attr} '
        f'href="{_e(m.url)}" target="_blank" rel="noopener">\n'
        f'        <div class="btn-tag">{_e(m.tag_line)}</div>\n'
        f'        <div class="btn-title">{m.emoji} {_e(m.title)}</div>\n'
        f'        <div class="btn-desc">{_e(m.desc)}</div>\n'
        f'      </a>\n'
    )


def build_meta_description(models: Sequence[HubModel]) -> str:
    n = len(models)
    desc = (f"All {n} free @CosplayDad3D 3D prints in one hub: cosplay armor, EmberCore LED props, masks, "
            f"GrimDad 28–32mm tabletop, shelf sitters, fidgets & gifts.")
    return desc if len(desc) <= 160 else desc[:157].rsplit(" ", 1)[0] + "..."


PAGE_TITLE = "@CosplayDad3D Links | Free Cosplay & GrimDad 3D Prints"


def build_jsonld(models: Sequence[HubModel], direct_web: Sequence[Mapping[str, str]],
                 site_origin: str = SITE_ORIGIN, description: str = "") -> Dict[str, Any]:
    canonical = f"{site_origin}/links.html"
    org_id = f"{site_origin}/#organization"
    site_id = f"{site_origin}/#website"
    list_id = f"{canonical}#models"
    web_list_id = f"{canonical}#direct-web"
    coll_list_id = f"{canonical}#collections"
    items = []
    for i, m in enumerate(models, start=1):
        items.append({
            "@type": "ListItem",
            "position": i,
            "url": m.url,
            "name": m.title,
            "item": {
                "@type": "CreativeWork",
                "@id": m.url,
                "name": m.title,
                "url": m.url,
                "description": m.desc,
                "genre": COLLECTIONS_BY_KEY[m.collection_key].name,
                "isAccessibleForFree": True,
                "creator": {"@id": org_id},
            },
        })
    web_items = [
        {"@type": "ListItem", "position": i, "url": f"{site_origin}{w['path']}", "name": w["label"]}
        for i, w in enumerate(direct_web, start=1)
    ]
    coll_items = [
        {"@type": "ListItem", "position": i, "url": c.mw_collection_url, "name": c.name}
        for i, c in enumerate(COLLECTIONS, start=1)
    ]
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "@id": org_id,
                "name": "@CosplayDad3D",
                "alternateName": ["CosplayDad3D", "GrimDad"],
                "url": f"{site_origin}/",
                "logo": f"{site_origin}/icons/icon-512.png",
                "sameAs": [MW_PROFILE_URL],
            },
            {
                "@type": "WebSite",
                "@id": site_id,
                "name": "@CosplayDad3D Free 3D Models",
                "url": f"{site_origin}/",
                "publisher": {"@id": org_id},
                "inLanguage": "en",
            },
            {
                "@type": "CollectionPage",
                "@id": canonical,
                "url": canonical,
                "name": PAGE_TITLE,
                "description": description,
                "inLanguage": "en",
                "isPartOf": {"@id": site_id},
                "publisher": {"@id": org_id},
                "primaryImageOfPage": {"@type": "ImageObject", "url": OG_IMAGE_URL},
                "mainEntity": {"@id": list_id},
                "hasPart": [{"@id": web_list_id}, {"@id": coll_list_id}],
                "relatedLink": [f"{site_origin}{w['path']}" for w in direct_web],
            },
            {
                "@type": "ItemList",
                "@id": list_id,
                "name": "Free @CosplayDad3D & GrimDad MakerWorld models",
                "itemListOrder": "https://schema.org/ItemListUnordered",
                "numberOfItems": len(items),
                "itemListElement": items,
            },
            {
                "@type": "ItemList",
                "@id": web_list_id,
                "name": "Direct web exclusives on cosplaydad3d.web.app",
                "numberOfItems": len(web_items),
                "itemListElement": web_items,
            },
            {
                "@type": "ItemList",
                "@id": coll_list_id,
                "name": "Approved @CosplayDad3D MakerWorld Collections",
                "numberOfItems": len(coll_items),
                "itemListElement": coll_items,
            },
        ],
    }


def render_links_hub_html(
    models: Sequence[HubModel],
    *,
    site_origin: str = SITE_ORIGIN,
    direct_web: Optional[Sequence[Mapping[str, str]]] = None,
    gsc_verification_token: Optional[str] = None,
) -> str:
    """Render the categorized, SEO-complete, mobile-first `links.html` (deterministic output)."""
    site_origin = site_origin.rstrip("/")
    models = sort_models([m for m in models if not is_firewalled(m.key, m.title, m.url)
                          and not is_private(m.key, m.title, m.url)])
    direct_web = list(direct_web if direct_web is not None else DIRECT_WEB_EXCLUSIVES)
    canonical = f"{site_origin}/links.html"
    desc = build_meta_description(models)
    jsonld = build_jsonld(models, direct_web, site_origin, desc)
    jsonld_txt = json.dumps(jsonld, ensure_ascii=False, indent=1).replace("</", "<\\/")

    by_coll: Dict[str, List[HubModel]] = {k: [] for k in CATEGORY_KEYS}
    for m in models:
        by_coll.setdefault(m.collection_key, []).append(m)
    featured = [m for code in FEATURED_START_HERE for m in models if m.code == code]

    if gsc_verification_token:
        gsc_line = f'  <meta name="{GSC_META_NAME}" content="{_e(gsc_verification_token)}" />\n'
    else:
        gsc_line = f'  <!-- {GSC_META_NAME}: pass gsc_verification_token=... to render_links_hub_html() -->\n'

    out: List[str] = []
    a = out.append
    a("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n")
    a('  <meta charset="utf-8" />\n')
    a('  <meta name="viewport" content="width=device-width, initial-scale=1" />\n')
    a(f"  <title>{_e(PAGE_TITLE)}</title>\n")
    a(f'  <meta name="description" content="{_e(desc)}" />\n')
    a('  <meta name="robots" content="index, follow, max-image-preview:large" />\n')
    a(f'  {PINTEREST_VERIFY_META}\n')
    a(f'  <link rel="canonical" href="{_e(canonical)}" />\n')
    a(gsc_line)
    a('  <meta name="theme-color" content="#0b0f16" />\n')
    a('  <link rel="manifest" href="/manifest.webmanifest" />\n')
    a('  <link rel="icon" type="image/png" sizes="192x192" href="/icons/icon-192.png" />\n')
    a('  <link rel="apple-touch-icon" href="/icons/apple-touch-icon.png" />\n')
    a('  <meta property="og:type" content="website" />\n')
    a('  <meta property="og:site_name" content="@CosplayDad3D" />\n')
    a('  <meta property="og:locale" content="en_US" />\n')
    a(f'  <meta property="og:title" content="{_e(PAGE_TITLE)}" />\n')
    a(f'  <meta property="og:description" content="{_e(desc)}" />\n')
    a(f'  <meta property="og:url" content="{_e(canonical)}" />\n')
    a(f'  <meta property="og:image" content="{_e(OG_IMAGE_URL)}" />\n')
    a('  <meta property="og:image:alt" content="@CosplayDad3D free 3D printable cosplay props and GrimDad tabletop models" />\n')
    a('  <meta name="twitter:card" content="summary_large_image" />\n')
    a(f'  <meta name="twitter:title" content="{_e(PAGE_TITLE)}" />\n')
    a(f'  <meta name="twitter:description" content="{_e(desc)}" />\n')
    a(f'  <meta name="twitter:image" content="{_e(OG_IMAGE_URL)}" />\n')
    a(f'  <script type="application/ld+json">\n{jsonld_txt}\n  </script>\n')
    a(f"  <style>{_CSS}  </style>\n</head>\n<body>\n")
    a('  <div class="wrap">\n')
    a('    <header class="hero">\n')
    a('      <div class="badge">100% FREE ON MAKERWORLD</div>\n')
    a("      <h1>@CosplayDad3D</h1>\n")
    a('      <p class="sub">Free 3D printable cosplay armor, EmberCore LED props, masks, GrimDad 28–32mm tabletop '
      'bases &amp; terrain, bookshelf sitters, fidgets &amp; gifts. Every model ships with ready-to-slice Bambu '
      'Studio .3mf profiles.</p>\n')
    a('      <div class="tip">📱 <strong>On your phone?</strong> Tap any model below &amp; hit <strong>Collect / Save</strong> '
      "on MakerWorld so it's waiting in Bambu Studio on your PC!</div>\n")
    a(f'      <a class="btn primary" href="{_e(MW_PROFILE_URL)}" target="_blank" rel="noopener">\n')
    a('        <div class="btn-tag">All Models &amp; Customizers</div>\n')
    a('        <div class="btn-title">🚀 Visit @CosplayDad3D on MakerWorld</div>\n')
    a(f'        <div class="btn-desc">{len(models)} free models across 8 collections: armor, LED props, masks, GrimDad tabletop &amp; more</div>\n')
    a("      </a>\n")
    a("    </header>\n")

    # Quick-jump pill bar
    a('    <nav class="pills" aria-label="Jump to collection">\n')
    a('      <a href="#all">All</a>\n')
    for k in CATEGORY_KEYS:
        c = COLLECTIONS_BY_KEY[k]
        a(f'      <a href="#{c.section_id}">{_e(c.pill)}</a>\n')
    a("    </nav>\n")

    # Direct web exclusives strip
    a('    <nav class="webx" aria-labelledby="webx-h">\n')
    a('      <h2 id="webx-h">🌐 Direct Web Exclusives</h2>\n      <ul>\n')
    for w in direct_web:
        a(f'        <li><a href="{_e(w["path"])}">{w.get("emoji", "")} {_e(w["label"])}<span>{_e(w.get("note", ""))}</span></a></li>\n')
    a("      </ul>\n    </nav>\n")

    a('    <main id="all">\n')
    sections: List[Tuple[HubCollection, List[HubModel], bool]] = []
    if featured:
        sections.append((COLLECTIONS_BY_KEY["start_here"], featured, True))
    for k in CATEGORY_KEYS:
        if by_coll.get(k):
            sections.append((COLLECTIONS_BY_KEY[k], by_coll[k], False))
    for coll, items, is_feat in sections:
        hid = f"h-{coll.section_id}"
        a(f'    <section class="cat" id="{coll.section_id}" aria-labelledby="{hid}">\n')
        a(f'      <h2 id="{hid}">{coll.emoji} {_e(coll.name)} <span class="count">{len(items)}</span></h2>\n')
        a(f'      <p class="sec-desc">{_e(coll.blurb)}</p>\n')
        a(f'      <a class="sec-link" href="{_e(coll.mw_collection_url)}" target="_blank" rel="noopener">'
          f'View the {_e(coll.name)} collection on MakerWorld →</a>\n')
        for m in items:
            a(_card_html(m, featured_copy=is_feat))
        a('      <a class="top" href="#all">↑ Back to all collections</a>\n')
        a("    </section>\n")
    a("    </main>\n")

    a("    <footer>\n")
    a(f'      <p>© @CosplayDad3D • GrimDad tabletop line • '
      f'<a href="/">Home</a> • <a href="{_e(MW_PROFILE_URL)}" target="_blank" rel="noopener">MakerWorld</a></p>\n')
    a("      <p>Free to print for personal use. Fan-made cosplay designs; all trademarks belong to their owners.</p>\n")
    a("    </footer>\n")
    a("  </div>\n")
    a(f"  {ANALYTICS_SCRIPT_TAG}\n")
    a("</body>\n</html>\n")
    return "".join(out)


def inject_gsc_verification_meta(html_text: str, token: str) -> str:
    """Idempotently insert/replace `<meta name="google-site-verification">` in any page `<head>`."""
    tag = f'<meta name="{GSC_META_NAME}" content="{_e(token)}" />'
    existing = re.compile(rf'<meta\s+name="{GSC_META_NAME}"[^>]*>', re.I)
    placeholder = re.compile(rf"<!--\s*{GSC_META_NAME}:.*?-->", re.I | re.S)
    if existing.search(html_text):
        return existing.sub(tag, html_text, count=1)
    if placeholder.search(html_text):
        return placeholder.sub(tag, html_text, count=1)
    return re.sub(r"(<head[^>]*>)", r"\1\n  " + tag.replace("\\", "\\\\"), html_text, count=1, flags=re.I)


# ---------------------------------------------------------------------------
# 6. Drop-in hooks for `cosplaydad/publishing/url_stamper.py`
# ---------------------------------------------------------------------------

_CARD_RE = re.compile(r'<a\s+class="btn(?P<primary>\s+primary)?"(?P<attrs>[^>]*)>(?P<body>.*?)</a\s*>',
                      re.IGNORECASE | re.DOTALL)
_ATTR_RE = re.compile(r'([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*"([^"]*)"')
_DIV_RE = re.compile(r'<div\s+class="btn-(tag|title|desc)"\s*>(.*?)</div>', re.IGNORECASE | re.DOTALL)


def parse_hub_cards(html_text: str) -> List[Dict[str, str]]:
    """Extract model cards (`<a class="btn" data-model=...>`) from any legacy or upgraded hub HTML."""
    cards: List[Dict[str, str]] = []
    for m in _CARD_RE.finditer(html_text):
        if m.group("primary"):
            continue
        attrs = {k.lower(): html.unescape(v) for k, v in _ATTR_RE.findall(m.group("attrs"))}
        divs = {k.lower(): html.unescape(re.sub(r"<[^>]+>", "", v)).strip() for k, v in _DIV_RE.findall(m.group("body"))}
        title = re.sub(r"^[^\w\"'(\[]+", "", divs.get("title", "")).strip()
        cards.append({
            "key": attrs.get("data-model", ""),
            "url": attrs.get("href", ""),
            "title": title,
            "desc": divs.get("desc", ""),
            "tag": divs.get("tag", ""),
            "featured": attrs.get("data-featured", ""),
        })
    return cards


def upgrade_existing_links_html(
    html_text: str,
    *,
    registry_models: Optional[Mapping[str, Mapping[str, Any]]] = None,
    add_missing_from_registry: bool = False,
    site_origin: str = SITE_ORIGIN,
    direct_web: Optional[Sequence[Mapping[str, str]]] = None,
    gsc_verification_token: Optional[str] = None,
) -> str:
    """
    Drop-in for `url_stamper` (`_mirror_hub_html_to_pwa` / `update_bio_link_hub_html`):
    re-render any flat legacy hub (or an already-upgraded hub with a freshly prepended card)
    into the categorized SEO hub.  Card membership comes from the HTML (so
    `remove_bio_link_hub_card` still works); the registry is the URL/title source of truth
    (fixes stale URLs).  Idempotent: `upgrade(upgrade(x)) == upgrade(x)`.
    """
    registry_models = registry_models or {}
    existing_token = None
    m_tok = re.search(rf'<meta\s+name="{GSC_META_NAME}"\s+content="([^"]+)"', html_text, re.I)
    if m_tok:
        existing_token = html.unescape(m_tok.group(1))
    records: Dict[str, Dict[str, Any]] = {}
    for card in parse_hub_cards(html_text):
        key = card["key"]
        if not key or key in records:
            continue  # generic profile duplicates / featured copies
        reg = registry_models.get(key)
        rec: Dict[str, Any] = {"key": key, "mw_title": card["title"], "url": card["url"], "desc_line": card["desc"]}
        if reg:
            rec.update({k: v for k, v in reg.items() if k in ("mw_title", "url", "desc_line", "short_id", "archetype") and v})
        records[key] = rec
    if add_missing_from_registry:
        for key, reg in registry_models.items():
            if key not in records:
                rec = dict(reg)
                rec["key"] = key
                records[key] = rec
    models, _excluded = build_public_models(records, catalog=(), require_catalog_live=False)
    return render_links_hub_html(
        models,
        site_origin=site_origin,
        direct_web=direct_web,
        gsc_verification_token=gsc_verification_token or existing_token,
    )


def card_meta_for_model(folder_name: str, mw_title: str, *, short_id: str = "", desc_line: str = "",
                        archetype: str = "") -> Tuple[str, str, str]:
    """Return `(emoji, tag_line, desc_line)` from the deterministic hub classifier."""
    cls = classify_model_for_hub({"key": folder_name, "mw_title": mw_title, "short_id": short_id,
                                  "archetype": archetype})
    coll = COLLECTIONS_BY_KEY.get(cls.collection_key, COLLECTIONS_BY_KEY["functional"])
    desc = sanitize_public_text(desc_line, fallback=coll.blurb.split(".")[0] + ".")
    if len(desc) > 92:
        desc = desc[:89].rsplit(" ", 1)[0] + "..."
    return coll.emoji, coll.tag_line, desc


def card_meta_from_specs(specs: Any, dm_keyword: str = "", folder_name: str = "") -> Tuple[str, str, str]:
    """
    Drop-in replacement for `url_stamper._card_meta_for_specs(specs, dm_keyword)`.
    `specs` is a `facebook_community` ModelSpecs-like object (duck-typed).
    """
    desc_src = (getattr(specs, "file_note", "") or getattr(specs, "profile_summary", "")
                or f"{getattr(specs, 'layer_height', '')} • {getattr(specs, 'supports', '')}".strip(" •"))
    folder = folder_name or str(getattr(specs, "folder_name", "") or getattr(specs, "short_id", ""))
    return card_meta_for_model(
        folder,
        str(getattr(specs, "mw_title", "") or ""),
        short_id=str(getattr(specs, "short_id", "") or ""),
        desc_line=desc_src,
        archetype=str(getattr(specs, "archetype", "") or ""),
    )


# ---------------------------------------------------------------------------
# 7. Validation helpers (HTML5 structure + JSON-LD)
# ---------------------------------------------------------------------------

_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class _StructParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: List[str] = []
        self.errors: List[str] = []
        self.ids: Dict[str, int] = {}
        self.tag_counts: Dict[str, int] = {}
        self.hash_links: List[str] = []
        self.anchors: List[Dict[str, str]] = []
        self.html_lang = ""
        self.metas: List[Dict[str, str]] = []
        self.links: List[Dict[str, str]] = []
        self.scripts: List[Dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        ad = {k: (v or "") for k, v in attrs}
        self.tag_counts[tag] = self.tag_counts.get(tag, 0) + 1
        if "id" in ad:
            self.ids[ad["id"]] = self.ids.get(ad["id"], 0) + 1
        if tag == "html":
            self.html_lang = ad.get("lang", "")
        if tag == "meta":
            self.metas.append(ad)
        if tag == "link":
            self.links.append(ad)
        if tag == "script":
            self.scripts.append(ad)
        if tag == "a":
            self.anchors.append(ad)
            if ad.get("href", "").startswith("#"):
                self.hash_links.append(ad["href"][1:])
        if tag in _VOID:
            return
        # Implicitly-closed <p> / <li> are not used by our compiler; keep strict.
        self.stack.append(tag)

    def handle_startendtag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        if tag not in _VOID:
            self.errors.append(f"self-closing non-void <{tag}/>")
        self.handle_starttag(tag, attrs)
        if tag not in _VOID and self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_endtag(self, tag: str) -> None:
        if tag in _VOID:
            return
        if not self.stack:
            self.errors.append(f"stray </{tag}>")
            return
        if self.stack[-1] == tag:
            self.stack.pop()
            return
        self.errors.append(f"mismatched </{tag}> (open: <{self.stack[-1]}>)")
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.stack.pop()
            self.stack.pop()


def validate_html5(html_text: str) -> Dict[str, Any]:
    """Strict structural HTML5 validation for compiler output.  Returns `{ok, errors, parser}`."""
    errors: List[str] = []
    if not html_text.lstrip().lower().startswith("<!doctype html>"):
        errors.append("missing <!DOCTYPE html>")
    p = _StructParser()
    p.feed(html_text)
    p.close()
    errors.extend(p.errors)
    if p.stack:
        errors.append(f"unclosed tags: {p.stack}")
    if not p.html_lang:
        errors.append("<html> missing lang")
    for tag, want in (("html", 1), ("head", 1), ("body", 1), ("title", 1), ("h1", 1), ("main", 1)):
        if p.tag_counts.get(tag, 0) != want:
            errors.append(f"expected exactly {want} <{tag}>, got {p.tag_counts.get(tag, 0)}")
    dup = [i for i, n in p.ids.items() if n > 1]
    if dup:
        errors.append(f"duplicate ids: {dup}")
    dangling = [h for h in p.hash_links if h and h not in p.ids]
    if dangling:
        errors.append(f"dangling #anchors: {sorted(set(dangling))}")
    if not any(m.get("charset", "").lower() == "utf-8" for m in p.metas):
        errors.append("missing <meta charset=utf-8>")
    if not any(m.get("name") == "viewport" for m in p.metas):
        errors.append("missing viewport meta")
    for a_ in p.anchors:
        if a_.get("target") == "_blank" and "noopener" not in a_.get("rel", ""):
            errors.append(f"target=_blank without rel=noopener: {a_.get('href')}")
    return {"ok": not errors, "errors": errors, "parser": p}


def extract_jsonld(html_text: str) -> List[Any]:
    blocks = re.findall(r'<script\s+type="application/ld\+json"\s*>(.*?)</script>', html_text, re.S | re.I)
    return [json.loads(b.replace("<\\/", "</")) for b in blocks]


def validate_jsonld(html_text: str, expected_urls: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    errors: List[str] = []
    try:
        blocks = extract_jsonld(html_text)
    except Exception as exc:
        return {"ok": False, "errors": [f"JSON-LD parse error: {exc}"], "item_urls": []}
    if not blocks:
        return {"ok": False, "errors": ["no JSON-LD"], "item_urls": []}
    graph: List[Dict[str, Any]] = []
    for b in blocks:
        if isinstance(b, dict) and b.get("@context") not in ("https://schema.org", "http://schema.org", "https://schema.org/"):
            errors.append("bad @context")
        graph.extend(b.get("@graph", [b]) if isinstance(b, dict) else [])
    types = [g.get("@type") for g in graph]
    if "CollectionPage" not in types:
        errors.append("missing CollectionPage")
    lists = [g for g in graph if g.get("@type") == "ItemList"]
    if not lists:
        errors.append("missing ItemList")
    ids = {g.get("@id") for g in graph if g.get("@id")}
    cp = next((g for g in graph if g.get("@type") == "CollectionPage"), {})
    if cp:
        me = (cp.get("mainEntity") or {}).get("@id")
        if me not in ids:
            errors.append("CollectionPage.mainEntity does not resolve")
        if not str(cp.get("url", "")).endswith("/links.html"):
            errors.append("CollectionPage.url is not canonical links.html")
    main_list = next((g for g in lists if g.get("@id") == (cp.get("mainEntity") or {}).get("@id")), lists[0] if lists else {})
    item_urls: List[str] = []
    for lst in lists:
        elems = lst.get("itemListElement", [])
        if lst.get("numberOfItems") != len(elems):
            errors.append(f"numberOfItems mismatch in {lst.get('@id')}")
        positions = [e.get("position") for e in elems]
        if positions != list(range(1, len(elems) + 1)):
            errors.append(f"non-sequential positions in {lst.get('@id')}")
        for e in elems:
            if e.get("@type") != "ListItem" or not e.get("url") or not e.get("name"):
                errors.append(f"bad ListItem in {lst.get('@id')}")
                break
    item_urls = [e.get("url") for e in main_list.get("itemListElement", [])]
    if expected_urls is not None:
        exp = set(expected_urls)
        if set(item_urls) != exp:
            errors.append(f"ItemList URLs differ from expected ({len(set(item_urls) ^ exp)} diffs)")
    return {"ok": not errors, "errors": errors, "item_urls": item_urls, "graph_types": types}


# ---------------------------------------------------------------------------
# 8. Google Search Console 3-minute kit
# ---------------------------------------------------------------------------

GSC_DAY1_URLS: Tuple[str, ...] = ("/", "/rina/", "/caitlyn/", "/links.html", "/rei/")


def gsc_html_verification_file(token_filename: str) -> Tuple[str, str]:
    """
    Return `(filename, content)` for Google's HTML-file verification method.
    Accepts `google1a2b3c4d5e6f7a8b.html`, `google1a2b3c4d5e6f7a8b` or the bare hex id.
    Google's file body is exactly `google-site-verification: googleXXXX.html`.
    """
    t = token_filename.strip()
    t = t[:-5] if t.lower().endswith(".html") else t
    if not t.startswith("google"):
        t = "google" + t
    if not re.fullmatch(r"google[0-9a-zA-Z]+", t):
        raise ValueError(f"Not a Google verification filename: {token_filename!r}")
    fname = f"{t}.html"
    return fname, f"google-site-verification: {fname}\n"


def write_gsc_html_verification_file(token_filename: str, out_dir: Path) -> Path:
    """Write Google's verification file into `out_dir` (staging now; `pwa_public/` at integration)."""
    fname, body = gsc_html_verification_file(token_filename)
    out = Path(out_dir) / fname
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    return out


def render_sitemap_preview(site_origin: str = SITE_ORIGIN, lastmod: Optional[str] = None) -> str:
    """Fallback sitemap for the core site graph (seo_sprint_02 may emit the full one)."""
    lastmod = lastmod or dt.date.today().isoformat()
    paths = ["/", "/links.html", "/rina/", "/caitlyn/", "/rei/", "/asuka/"]
    rows = "".join(
        f"  <url><loc>{site_origin}{p}</loc><lastmod>{lastmod}</lastmod>"
        f"<priority>{'1.0' if p == '/' else '0.8'}</priority></url>\n" for p in paths)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + rows + "</urlset>\n")


def render_robots_preview(site_origin: str = SITE_ORIGIN) -> str:
    return ("User-agent: *\nAllow: /\nDisallow: /files/dl/\n\n"
            f"Sitemap: {site_origin}/sitemap.xml\n")


def generate_gsc_checklist(out_dir: Path, *, site_origin: str = SITE_ORIGIN,
                           public_model_count: Optional[int] = None) -> Path:
    """Emit Kevin's plain-English `GOOGLE_SEARCH_CONSOLE_3MIN_CHECKLIST.md`."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    so = site_origin.rstrip("/")
    n_txt = f" ({public_model_count} public models)" if public_model_count else ""
    day1 = "\n".join(f"   {i}. `{so}{p}`" for i, p in enumerate(GSC_DAY1_URLS, start=1))
    md = f"""# Google Search Console: 3-Minute Verification & Sitemap Checklist

**Site:** `{so}/` &nbsp;•&nbsp; **Sitemap:** `{so}/sitemap.xml` &nbsp;•&nbsp; **Links hub:** `{so}/links.html`{n_txt}

> Kevin: this is 3 short clicks-only steps. You never need to touch DNS. Antigravity handles the files.
> Public identity stays `@CosplayDad3D` / `GrimDad` (no personal name anywhere on the site).

---

## 0. Pre-flight (20 seconds)
- [ ] Open `{so}/sitemap.xml` in a browser. It must show XML (not a 404 page).
  - If it 404s: tell Antigravity "deploy the sitemap". The integration sprint (`seo_sprint_07_integrate`)
    copies the generated `sitemap.xml` + `robots.txt` into `pwa_public/` and runs `firebase deploy --only hosting`
    (only after your OK). A ready fallback lives at `_local_blitz_staging/seo_sprint_03_links_hub/sitemap_preview.xml`.
- [ ] Open `{so}/links.html` and confirm the new category pills show at the top.

## 1. Add the property (40 seconds)
1. Go to **https://search.google.com/search-console** and sign in with the studio Google account.
2. Top-left property dropdown -> **+ Add property**.
3. Pick the **right-hand box: "URL prefix"** (NOT "Domain"; `web.app` addresses can't add DNS records).
4. Type exactly: `{so}/` -> click **Continue**.

## 2. Verify ownership (60 seconds) - pick ONE option

### Option A (recommended): HTML file
1. In the "Verify ownership" popup, the top method is **HTML file**. Click the download button
   (file looks like `google1a2b3c4d5e6f.html`).
2. Drop that file in `11_Muse_Antigravity_Exchange/` (or paste the filename to Antigravity). Antigravity runs
   `write_gsc_html_verification_file("<filename>", pwa_public/)` so it lands at the site root, then
   `firebase deploy --only hosting` (with your OK).
3. Open `{so}/google1a2b3c4d5e6f.html` (your real filename): it should show one line of text.
4. Back in Search Console click **VERIFY** -> "Ownership verified". Done.

### Option B: HTML meta tag
1. Expand **HTML tag** and copy only the `content="..."` value from
   `<meta name="google-site-verification" content="XXXX" />`.
2. Paste the value to Antigravity. Our compiler slot is
   `render_links_hub_html(..., gsc_verification_token="XXXX")` and, for the homepage,
   `inject_gsc_verification_meta(index_html, "XXXX")`. Google checks the **homepage** (`{so}/`), so the tag must be
   in `pwa_public/index.html` (the integration sprint applies it), then deploy.
3. Click **VERIFY**.

> Keep the file / tag forever. Google re-checks it; deleting it un-verifies the site.

## 3. Submit the sitemap (30 seconds)
1. Left menu -> **Indexing -> Sitemaps**.
2. Under "Add a new sitemap" the box already shows `{so}/`. Type `sitemap.xml` -> **SUBMIT**.
3. Expect status **Success**. "Couldn't fetch" in the first hours is normal: re-check tomorrow.

## 4. Day 1: Request Indexing on exactly these 5 URLs (60 seconds)
For each URL: paste it in the **top search bar** ("Inspect any URL in ...") -> wait for the result ->
click **REQUEST INDEXING** -> wait ~1 minute for "Indexing requested" -> next.
{day1}

> Google allows roughly 10 manual requests per day, so stop at these 5. `/asuka/` can go on Day 2.

## 5. Later (no action today)
- Day 3-7: **Indexing -> Pages** shows which pages are indexed; **Performance** shows search clicks.
- Every new MakerWorld drop already lands on `/links.html` via the URL stamper; no re-submission needed
  (the sitemap is re-read automatically).

## Guardrails
- Do not change any other Search Console setting (no removals, no change-of-address, no international targeting).
- MakerWorld Exclusive stays OFF; nothing here touches MakerWorld listings.
"""
    out = out_dir / "GOOGLE_SEARCH_CONSOLE_3MIN_CHECKLIST.md"
    out.write_text(md, encoding="utf-8")
    return out


# ---------------------------------------------------------------------------
# 9. One-shot compile
# ---------------------------------------------------------------------------


def compile_links_hub(
    out_dir: Path,
    *,
    drive_root: Optional[Path] = None,
    pwa_root: Optional[Path] = None,
    gsc_verification_token: Optional[str] = None,
    extra_candidates: Sequence[Mapping[str, Any]] = (),
) -> Dict[str, Any]:
    """Compile `preview_links.html` + GSC kit + sitemap/robots previews into `out_dir` (staging only)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    src = load_hub_sources(drive_root)
    models, excluded = build_public_models(src["registry"], src["catalog"], extra_candidates=extra_candidates)
    direct_web = load_direct_web_exclusives(pwa_root)
    page = render_links_hub_html(models, direct_web=direct_web, gsc_verification_token=gsc_verification_token)
    preview = out_dir / "preview_links.html"
    preview.write_text(page, encoding="utf-8")
    checklist = generate_gsc_checklist(out_dir, public_model_count=len(models))
    (out_dir / "sitemap_preview.xml").write_text(render_sitemap_preview(), encoding="utf-8")
    (out_dir / "robots_preview.txt").write_text(render_robots_preview(), encoding="utf-8")
    audit_rows = [
        {"key": m.key, "code": m.code, "collection": COLLECTIONS_BY_KEY[m.collection_key].name,
         "tag_line": m.tag_line, "featured": m.featured, "url": m.url, "title": m.title}
        for m in models
    ]
    (out_dir / "classification_audit.json").write_text(
        json.dumps({"source": src["source"], "public": audit_rows, "excluded": excluded}, indent=1, ensure_ascii=False),
        encoding="utf-8")
    return {"preview": preview, "checklist": checklist, "models": models, "excluded": excluded,
            "source": src["source"], "registry": src["registry"], "html": page}


if __name__ == "__main__":  # pragma: no cover
    import argparse

    ap = argparse.ArgumentParser(description="Compile the SEO-upgraded @CosplayDad3D links hub preview (staging only).")
    ap.add_argument("--out", default=str(Path(r"c:\P\CosplayDad3D\_local_blitz_staging") / SPRINT_ID))
    ap.add_argument("--gsc-token", default=None)
    args = ap.parse_args()
    ws = HERE.parents[1]
    res = compile_links_hub(Path(args.out), pwa_root=ws / "pwa_public", gsc_verification_token=args.gsc_token)
    print(f"[OK] {len(res['models'])} public models ({res['source']}) -> {res['preview']}")
    print(f"[OK] GSC checklist -> {res['checklist']}")
