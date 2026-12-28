#!/usr/bin/env python3
"""
Catalog SEO Rescuer (`seo_sprint_04_catalog_rescue`)
====================================================
Read-only SEO audit of ALL 65 live @CosplayDad3D MakerWorld models (64 public + the
private legacy pool plug) plus a Cooper-ready Top-15 MakerWorld SEO Rescue Batch.

Pipeline
--------
1. **Load (100% read-only):** `catalog_master.json`, `live_makerworld_links.json`,
   `SHARED_STATE.md` (private legacy row), `CosplayDad3D_Social_Tracking_Log.xlsx`
   (`Latest_Models` performance snapshot), and every model's `MODEL_LISTING.md` +
   `MakerWorld_Ready/00_MAKERWORLD_UPLOAD_ANSWERS.docx`.
2. **Before-title truth resolution:** the registry title can disagree with the live
   page when a planned rename was never applied. The URL slug + the scraped tracking
   sheet title are used as tie-breaking evidence; conflicts are surfaced for Cooper.
3. **Audit every model:** lane, title / tag / description findings, health score,
   protection status, performance leak signal, SEO upside.
4. **Winner Protection Shield:** proven winners + fresh GrimDad retrofits are
   `PROTECTED_DO_NOT_CHURN`; data-proven performers are `PROTECTED_PERFORMER`;
   the private legacy pool plug is `PRIVATE_LEGACY_EXCLUDED`; just-published models
   are `TOO_NEW_HOLD`.
5. **Top-15 rescue:** rank by upside, build Before -> After titles (<=50 chars, core
   noun in the first 25 chars, zero invented-word leads), exact 10 evidence-backed tags,
   and a 2-line search-first hook validated for voice / IP / firewall / privacy.
6. **Export (staging only):** `live_65_audit.json`, `cooper_seo_rescue_batch.json`,
   `COOPER_SEO_RESCUE_BATCH.md`, `COOPER_SEO_RESCUE_BATCH.docx`.

Guardrails: never writes outside the sprint staging dir (`_safe_out`), snapshots every
Drive file it reads before/after (`drive_unchanged`), MakerWorld Exclusive stays OFF,
VelvetCaliper firewall enforced, no personal names in public copy.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
STAGING = REPO / "_local_blitz_staging" / "seo_sprint_04_catalog_rescue"
BANK_PATH = HERE / "data" / "keyword_bank.json"
BRIEFS_PATH = HERE / "data" / "rescue_briefs.json"
SPRINT01_ENGINE = HERE / "mw_seo_engine.py"

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

# ---------------------------------------------------------------------------
# Canonical studio red-lists (imported read-only; fallbacks keep the lab runnable)
# ---------------------------------------------------------------------------
try:
    from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS as _BANNED
except Exception:  # pragma: no cover
    _BANNED = ["arcane", "netflix", "warhammer", "40k", "dungeons and dragons", "dnd", "disney",
               "star wars", "marvel", "nintendo", "pokemon"]
try:
    from cosplaydad.publishing.audit_rules_v2 import (  # type: ignore
        COSPLAYDAD_FORBIDDEN_NORA_LEAKS as _NORA,
        TERRAIN_IP_REDLIST as _TERRAIN,
    )
except Exception:  # pragma: no cover
    _TERRAIN = tuple(sorted(set(_BANNED) | {"games workshop", "gw", "aos", "d&d", "imperium", "astartes",
                                             "adeptus", "tyranid", "necron", "ork", "eldar", "aeldari"}))
    _NORA = ("velvetcaliper", "velvet caliper", "cults3d", "cults 3d")

BANNED_IP_TOKENS: Tuple[str, ...] = tuple(_BANNED)
TERRAIN_IP_REDLIST: Tuple[str, ...] = tuple(_TERRAIN)
# Strictest union: IP-safe priority applies to every rescued listing, not only GrimDad.
IP_REDLIST: Tuple[str, ...] = tuple(sorted(set(BANNED_IP_TOKENS) | set(TERRAIN_IP_REDLIST) | {"worldofwarcraft", "world of warcraft"}))
NORA_TOKENS: Tuple[str, ...] = tuple(sorted(set(_NORA) | {"velvetcaliper", "velvet caliper", "accessories.html", "nora"}))
_NORA_RE = re.compile(r"(?<![a-z0-9])(?:" + "|".join(re.escape(t) for t in NORA_TOKENS) + r")(?![a-z0-9])|\bvc_\d+", re.I)
_IP_RE = re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(t) for t in sorted(IP_REDLIST, key=len, reverse=True)) + r")(?![a-z0-9])", re.I)

PROFILE_URL = "https://makerworld.com/en/@CosplayDad3D"
MW_URL_RE = re.compile(r"^https://makerworld\.com/en/models/(\d{6,8})(?:-[a-z0-9-]+)?$")

# Explicit Winner Protection Shield (folder keys from live_makerworld_links.json)
PROTECTED_WINNERS: Dict[str, Dict[str, str]] = {
    "MW_31_Octagonal_European_4in1_Chainmail_Full_Plate": {
        "label": "MW_31 Chainmail", "reason": "#1 all-time download winner (89 dl / 157 collects); never churn the title that ranks."},
    "MW_64_Dragon_Shield_Door_Knocker": {
        "label": "MW_64 Dragon Door Knocker", "reason": "#2 winner with Boosts (46 dl, highest dl/day) + viral Reddit proof; protect ranking."},
    "MW_19_Cat_Butt_Christmas_Ornament_Bauble": {
        "label": "MW_19 Cat Butt Bauble", "reason": "Most-printed model (25 prints); seasonal winner, leave it alone through January."},
    "MW_304B_Jester_Mask_Only": {
        "label": "MW_304B Jester Mask", "reason": "Freak Circus rename just cleared verifying 2026-12-28; re-editing restarts verifying."},
    "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack": {
        "label": "MW_502 Pipes & Drums", "reason": "GrimDad pilot retrofit cleared 2026-12-27; brand formula already applied."},
    "01_Universal_Miniature_Bases": {
        "label": "SCAD_01 Miniature Bases", "reason": "GrimDad retrofit cleared 2026-12-27.",
        "additive_only": "ADDITIVE ONLY: Ready-Plates profile upgrade (pre-filled size plates as the front door). NEVER title churn."},
    "02_Parametric_Movement_Trays": {
        "label": "SCAD_02 Movement Trays", "reason": "GrimDad retrofit cleared 2026-12-27.",
        "additive_only": "ADDITIVE ONLY: Ready-Plates profile upgrade (pre-filled tray plates + A1 Mini). NEVER title churn."},
    "03_Base_Size_Converters": {
        "label": "SCAD_03 Base Converters", "reason": "GrimDad retrofit cleared 2026-12-27; best of the 3 generators (20 dl).",
        "additive_only": "ADDITIVE ONLY: Ready-Plates profile upgrade (common converter sizes pre-filled). NEVER title churn."},
    "04_Display_Plinths_And_Flight_Stands": {
        "label": "SCAD_04 Display Plinths", "reason": "GrimDad retrofit cleared 2026-12-27 (last of 5/5); do not churn."},
}
PRIVATE_LEGACY_KEY = "LEGACY_POOL_PLUG"
PERFORMER_MIN_DOWNLOADS = 10
TOO_NEW_DAYS = 3.0
TOP_N = 15
AS_OF = dt.datetime(2026, 12, 28, 8, 0)
CHRISTMAS_ONLY = re.compile(r"christmas|bauble|santa|xmas", re.I)

LANE_DEMAND = {
    "pip_fidgets_decor": 1.10,
    "bambu_functional_desk": 1.10,
    "embercore_led_props": 1.05,
    "cosplay_armor_masks": 1.00,
    "grimdad_tabletop": 1.00,
}

CAMEL_ALLOW = {"embercore", "grimdad", "cosplaydad", "cosplaydad3d", "cyberbrick", "makerworld", "openscad",
               "bambulab", "usb-c", "esp32", "wifi"}
SHOUT_ALLOW = {"LED", "USB-C", "USB", "AMS", "PLA", "TPU", "PDF", "TBR", "EDC", "ESP32", "DIY", "XL", "A1", "MH001",
               "PETG", "LARP", "PEI", "TF2", "SCAD"}
_CAMEL_RE = re.compile(r"(?<![A-Za-z0-9])((?:[A-Z][a-z]+){2,}[0-9]*)(?![A-Za-z0-9])")
_UNSPACED_NUM_WORD = re.compile(r"\b\d+[A-Za-z]{3,}\b")
_DASHES = ("\u2014", "\u2013")
_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\-]*")


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _safe_out(path: Path) -> Path:
    """Write guard: every artifact must land inside the sprint staging dir."""
    p = Path(path).resolve()
    root = STAGING.resolve()
    if root not in p.parents and p != root:
        raise PermissionError(f"Refusing to write outside sprint staging: {p}")
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def load_bank(path: Path = BANK_PATH) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_briefs(path: Path = BRIEFS_PATH) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def find_drive_root() -> Path:
    try:
        from cosplaydad.config import find_drive_root as _fdr  # read-only helper
        r = _fdr()
        if r and Path(r).is_dir():
            return Path(r)
    except Exception:
        pass
    return Path(r"G:\My Drive\!cosplaydad3d")


def norm_tag(tag: str) -> str:
    return re.sub(r"\s+", " ", str(tag).strip().lower().replace("-", " ")).strip(" .,;")


def _stem(w: str) -> str:
    w = w.lower()
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def tag_key(tag: str) -> Tuple[str, ...]:
    return tuple(sorted(_stem(t) for t in norm_tag(tag).split()))


def ip_hits(text: str) -> List[str]:
    return sorted({m.group(1).lower() for m in _IP_RE.finditer(text or "")})


def nora_hits(text: str) -> List[str]:
    return sorted({m.group(0).lower() for m in _NORA_RE.finditer(text or "")})


def is_valid_mw_url(url: str) -> bool:
    return bool(MW_URL_RE.match(str(url or "").strip()))


def model_id_from_url(url: str) -> str:
    m = re.search(r"/models/(\d{6,8})", str(url or ""))
    return m.group(1) if m else ""


def slug_words(url: str) -> List[str]:
    m = re.search(r"/models/\d+-([a-z0-9-]+)$", str(url or ""))
    return [w for w in m.group(1).split("-") if w] if m else []


def title_words(title: str) -> List[str]:
    return [w.lower() for w in re.findall(r"[A-Za-z0-9]+", title or "")]


def slug_similarity(url: str, title: str) -> Optional[float]:
    s = set(slug_words(url))
    if not s:
        return None
    t = set(title_words(title))
    return round(len(s & t) / max(1, len(s | t)), 3)


# ---------------------------------------------------------------------------
# Drive (read-only) source loading
# ---------------------------------------------------------------------------
class DriveReader:
    """Read-only accessor that stat-snapshots every Drive file it touches."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.touched: Dict[str, Tuple[int, float]] = {}

    def _note(self, p: Path) -> None:
        try:
            st = p.stat()
            self.touched[str(p)] = (st.st_size, st.st_mtime)
        except OSError:
            pass

    def read_text(self, p: Path) -> str:
        self._note(p)
        return p.read_text(encoding="utf-8", errors="ignore")

    def read_json(self, p: Path) -> Any:
        return json.loads(self.read_text(p))

    def read_docx_text(self, p: Path) -> str:
        self._note(p)
        try:
            import docx  # python-docx
            d = docx.Document(str(p))
        except Exception:
            return ""
        lines = [para.text for para in d.paragraphs]
        for t in d.tables:
            for row in t.rows:
                lines.append(" | ".join(c.text for c in row.cells))
        return "\n".join(lines)

    def read_xlsx_rows(self, p: Path, sheet: str) -> List[Tuple[Any, ...]]:
        self._note(p)
        try:
            import openpyxl
            wb = openpyxl.load_workbook(str(p), read_only=True, data_only=True)
            rows = list(wb[sheet].iter_rows(values_only=True))
            wb.close()
            return rows
        except Exception:
            return []

    def drive_unchanged(self) -> Tuple[bool, List[str]]:
        changed: List[str] = []
        for path, (size, mtime) in self.touched.items():
            try:
                st = Path(path).stat()
                if st.st_size != size or abs(st.st_mtime - mtime) > 1e-6:
                    changed.append(path)
            except OSError:
                changed.append(path)
        return (not changed), changed


_TAGS_LINE_RE = re.compile(r"^\s*[\*\-]*\s*\**Tags\**\b[^:\n]{0,120}:\s*(.+)$", re.I | re.M)


def parse_tag_list(raw: str) -> List[str]:
    raw = raw.strip().strip("`").strip()
    raw = re.sub(r"\s*\|\s*.*$", "", raw) if raw.count(",") < 2 else raw
    parts = [norm_tag(x.strip("`* ")) for x in raw.split(",")]
    return [p for p in parts if p and len(p) <= 40]


def extract_tags(docx_text: str, listing_text: str) -> Tuple[List[str], str]:
    for source, text in (("upload_answers_docx", docx_text), ("model_listing_md", listing_text)):
        for m in _TAGS_LINE_RE.finditer(text or ""):
            tags = parse_tag_list(m.group(1))
            if len(tags) >= 5:
                return tags, source
    return [], "none"


def extract_desc_head(docx_text: str, listing_text: str) -> str:
    if docx_text:
        lines = [l.strip() for l in docx_text.splitlines() if l.strip()]
        for i, l in enumerate(lines):
            if "START COPY" in l.upper():
                return " / ".join(lines[i + 1:i + 3])[:600]
    if listing_text:
        m = re.search(r"Listing Description[^\n]*\n+```(?:text)?\n(.+?)```", listing_text, re.S | re.I)
        if m:
            lines = [l.strip() for l in m.group(1).splitlines() if l.strip()]
            return " / ".join(lines[:2])[:600]
        m = re.search(r"^>\s*(.+)$", listing_text, re.M)
        if m:
            return m.group(1).strip()[:600]
    return ""


def parse_private_legacy(shared_state: str) -> Optional[Dict[str, Any]]:
    for line in shared_state.splitlines():
        if line.startswith(PRIVATE_LEGACY_KEY):
            cols = [c.strip() for c in line.split("|")]
            mid = re.search(r"`?(\d{7})`?", line)
            return {
                "key": PRIVATE_LEGACY_KEY,
                "title": cols[1] if len(cols) > 1 else "Pool Plug",
                "status": cols[2] if len(cols) > 2 else "LIVE",
                "rel_path": (cols[3] if len(cols) > 3 else "").replace("!cosplaydad3d/", ""),
                "model_id": mid.group(1) if mid else "",
                "notes": cols[4] if len(cols) > 4 else "",
            }
    return None


def load_stats(reader: DriveReader, drive: Path) -> Dict[str, Dict[str, Any]]:
    p = drive / "10_Muse_social_media_tracking" / "CosplayDad3D_Social_Tracking_Log.xlsx"
    rows = reader.read_xlsx_rows(p, "Latest_Models") if p.is_file() else []
    out: Dict[str, Dict[str, Any]] = {}
    if not rows:
        return out
    hdr = [str(h or "") for h in rows[0]]
    for r in rows[1:]:
        rec = dict(zip(hdr, r))
        mid = model_id_from_url(str(rec.get("MakerWorld link") or ""))
        if not mid:
            continue
        out[mid] = {
            "sheet_title": str(rec.get("Model") or ""),
            "age_days_dec24": rec.get("Age (days)"),
            "downloads": rec.get("Downloads"),
            "prints": rec.get("Prints"),
            "collects": rec.get("Collects"),
            "views": rec.get("Views"),
            "downloads_per_day": rec.get("Downloads/day"),
            "snapshot": "2026-12-24 Latest_Models",
        }
    return out


def _canonical_code(key: str, lk: Dict[str, Any], cm: Dict[str, Any]) -> str:
    explicit = {
        "01_Universal_Miniature_Bases": "SCAD_01",
        "02_Parametric_Movement_Trays": "SCAD_02",
        "03_Base_Size_Converters": "SCAD_03",
        "04_Display_Plinths_And_Flight_Stands": "SCAD_04",
        "01_Hype_Chains_And_Warriors_Vault": "SUITE_01",
        "MW_60_Flinns_Lantern_XL_19in": "MW_60_XL",
        "MW_60_Flins_Lantern_Wall_Hook": "MW_60_HOOK",
    }
    if key in explicit:
        return explicit[key]
    m = re.match(r"^(MW_\d+[A-Z]{0,2})(?:_|$)", key)
    if m:
        return m.group(1)
    sid = str(lk.get("short_id") or "")
    if sid and not sid.isdigit() and len(sid) <= 18:
        return sid
    return str(cm.get("code") or key[:18])


def load_sources(drive: Optional[Path] = None) -> Tuple[List[Dict[str, Any]], DriveReader, Dict[str, Any]]:
    drive = Path(drive) if drive else find_drive_root()
    reader = DriveReader(drive)
    catalog = reader.read_json(drive / "catalog_master.json")
    links = reader.read_json(drive / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json")
    shared = reader.read_text(drive / "11_Muse_Antigravity_Exchange" / "SHARED_STATE.md")
    stats = load_stats(reader, drive)
    cat_by_id = {m["id"]: m for m in catalog.get("models", [])}

    records: List[Dict[str, Any]] = []
    for key, lk in links.get("models", {}).items():
        cm = cat_by_id.get(key, {})
        folder = drive / cm["drive_rel_path"] if cm.get("drive_rel_path") else None
        listing_text, docx_text = "", ""
        if folder and folder.is_dir():
            lp = folder / "MODEL_LISTING.md"
            if lp.is_file():
                listing_text = reader.read_text(lp)
            dp = folder / "MakerWorld_Ready" / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
            if not dp.is_file():
                nested = sorted(folder.glob("*/MakerWorld_Ready/00_MAKERWORLD_UPLOAD_ANSWERS.docx"))
                if nested:
                    dp = nested[0]
            if dp.is_file():
                docx_text = reader.read_docx_text(dp)
        tags, tag_src = extract_tags(docx_text, listing_text)
        url = str(lk.get("url") or cm.get("makerworld_url") or "")
        mid = model_id_from_url(url)
        records.append({
            "key": key,
            "code": _canonical_code(key, lk, cm),
            "registry_title": str(lk.get("mw_title") or ""),
            "catalog_title": str(cm.get("title") or ""),
            "url": url,
            "model_id": mid,
            "visibility": "PUBLIC",
            "publish_status": cm.get("publish_status") or "LIVE",
            "publish_date": str(cm.get("publish_date") or ""),
            "archetype": lk.get("archetype", ""),
            "series_band": cm.get("series_band", ""),
            "drive_rel_path": cm.get("drive_rel_path", ""),
            "has_listing": bool(listing_text),
            "has_docx": bool(docx_text),
            "source_tags": tags,
            "tags_source": tag_src,
            "desc_head": extract_desc_head(docx_text, listing_text),
            "evidence_text": (listing_text + "\n" + docx_text).lower(),
            "listing_ip_hits": ip_hits(listing_text + "\n" + docx_text),
            "stats": stats.get(mid, {}),
        })

    legacy = parse_private_legacy(shared)
    if legacy:
        url = f"https://makerworld.com/en/models/{legacy['model_id']}" if legacy["model_id"] else ""
        records.append({
            "key": PRIVATE_LEGACY_KEY,
            "code": PRIVATE_LEGACY_KEY,
            "registry_title": legacy["title"],
            "catalog_title": legacy["title"],
            "url": url,
            "model_id": legacy["model_id"],
            "visibility": "PRIVATE",
            "publish_status": "LIVE_PRIVATE",
            "publish_date": "",
            "archetype": "utility_legacy",
            "series_band": "legacy",
            "drive_rel_path": legacy["rel_path"],
            "has_listing": False,
            "has_docx": False,
            "source_tags": [],
            "tags_source": "none",
            "desc_head": "",
            "evidence_text": "",
            "listing_ip_hits": [],
            "stats": stats.get(legacy["model_id"], {}),
        })
    meta = {
        "drive_root": str(drive),
        "catalog_live_count": sum(1 for m in catalog.get("models", []) if m.get("publish_status") == "LIVE"),
        "links_count": len(links.get("models", {})),
        "links_updated_at": links.get("updated_at"),
        "profile_url": links.get("profile_url") or PROFILE_URL,
        "stats_rows": len(stats),
        "private_legacy_found": bool(legacy),
    }
    return records, reader, meta


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------
_LANE_RULES: Sequence[Tuple[str, re.Pattern[str]]] = (
    ("grimdad_tabletop", re.compile(r"\|\s*grimdad\b|\bminiature bases\b|\bmovement tray|\bbase size|\bplinth|\bscatter\b|\bterrain\b|\bwargam", re.I)),
    ("cosplay_armor_masks", re.compile(r"\bbracer\b|\bpauldron\b|\bmask\b|\bheadset\b|\bhair\b|\bwig\b|\bcrest\b|\bfeathers\b|\bflowers\b|\bhammer\b", re.I)),
    ("embercore_led_props", re.compile(r"\bembercore\b|\blantern\b|\btea lamp\b|\btea light\b|\blamp\b|\bled\b|\bgrenade\b", re.I)),
    ("bambu_functional_desk", re.compile(r"\bdesk\b|\bclamp\b|\bheadphone\b|\bcable\b|\bwristband\b|\bport\b|\bgift card\b|\bcradle\b|\bdisplay stand|\bphoto stand|\bdoor knocker\b|\bknocker\b|\bplug\b", re.I)),
    ("pip_fidgets_decor", re.compile(r"\bfidget\b|\bpassthrough\b|\bspiral\b|\bchainmail\b|\biris\b|\bornament\b|\bbauble\b|\bsnowflake\b|\bshelf\b|\bbookshelf\b|\bbook\b|\bcoaster|\bdiorama\b|\bplanter\b|\bmedallion\b|\bhype chain\b", re.I)),
)


def classify_lane(rec: Dict[str, Any]) -> str:
    if rec["key"] in {"01_Universal_Miniature_Bases", "02_Parametric_Movement_Trays", "03_Base_Size_Converters",
                      "04_Display_Plinths_And_Flight_Stands"} or re.match(r"^MW_5\d\d_", rec["key"]):
        return "grimdad_tabletop"
    hay = f"{rec['registry_title']} {rec['key'].replace('_', ' ')}"
    for lane, rx in _LANE_RULES:
        if rx.search(hay):
            return lane
    return "pip_fidgets_decor"


def all_jargon_leads(bank: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for lane in bank["lanes"].values():
        out.extend(x.lower() for x in lane.get("banned_jargon_leads", []))
    return sorted(set(out))


def tag_slot_index(bank: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
    idx: Dict[str, Dict[str, str]] = {}
    slots = (("high_volume_cores", "core"), ("mid_tier_niche_tags", "niche"),
             ("feature_filter_tags", "feature"), ("buyer_intent_tags", "buyer"))
    for lane_name, lane in bank["lanes"].items():
        m: Dict[str, str] = {}
        for field, slot in slots:
            for t in lane.get(field, []):
                m.setdefault(norm_tag(t), slot)
        if lane.get("brand_tag"):
            m[norm_tag(lane["brand_tag"])] = "brand"
        idx[lane_name] = m
    return idx


def slot_for(tag: str, lane: str, idx: Dict[str, Dict[str, str]]) -> str:
    t = norm_tag(tag)
    if t in idx.get(lane, {}):
        return idx[lane][t]
    for other in idx.values():
        if t in other:
            return other[t]
    return "niche"


def feature_tag_set(bank: Dict[str, Any]) -> set:
    s: set = set()
    for lane in bank["lanes"].values():
        s |= {norm_tag(t) for t in lane.get("feature_filter_tags", [])}
    return s


# ---------------------------------------------------------------------------
# Before-title truth resolution
# ---------------------------------------------------------------------------
def resolve_before_title(rec: Dict[str, Any]) -> Dict[str, Any]:
    reg = rec["registry_title"]
    sheet = rec.get("stats", {}).get("sheet_title", "")
    sim_reg = slug_similarity(rec["url"], reg)
    sim_sheet = slug_similarity(rec["url"], sheet) if sheet else None
    chosen, evidence, conflict = reg, "live_makerworld_links.json registry title", False
    if sheet and norm_tag(sheet) != norm_tag(reg):
        conflict = True
        if sim_reg is not None and sim_sheet is not None and sim_sheet > sim_reg + 0.15:
            chosen = sheet
            evidence = ("URL slug matches the 2026-12-24 scraped tracking-sheet title better than the registry title "
                        f"(slug overlap {sim_sheet:.2f} vs {sim_reg:.2f}); planned rename likely never applied")
        else:
            evidence = ("registry title kept (URL slug agrees with it or slug missing); tracking-sheet title is an older "
                        "snapshot")
    return {"before_title": chosen, "before_title_evidence": evidence, "title_conflict": conflict,
            "registry_title": reg, "sheet_title": sheet, "slug_overlap_registry": sim_reg, "slug_overlap_sheet": sim_sheet}


# ---------------------------------------------------------------------------
# Title / tag / hook rules
# ---------------------------------------------------------------------------
def first_noun_index(title: str, nouns: Iterable[str]) -> Optional[Tuple[str, int]]:
    low = title.lower()
    best: Optional[Tuple[str, int]] = None
    for n in nouns:
        m = re.search(rf"(?<![a-z0-9]){re.escape(n.lower())}s?(?![a-z0-9])", low)
        if m and (best is None or m.start() < best[1]):
            best = (n, m.start())
    return best


def coined_words(title: str) -> List[str]:
    return [w for w in _CAMEL_RE.findall(title or "") if w.lower() not in CAMEL_ALLOW]


def leading_jargon(title: str, jargon: Sequence[str]) -> List[str]:
    words = [w.lower().strip(",.:;!()") for w in (title or "").split()][:2]
    lead2 = " ".join(words)
    hits = [j for j in jargon if j and (j in words or lead2.startswith(j))]
    return hits


def title_violations(title: str, *, core_noun: str, before: str, bank: Dict[str, Any], lane: str) -> List[str]:
    v: List[str] = []
    rules = bank["tag_rules"]
    t = title or ""
    if len(t) > rules["title_max_chars"]:
        v.append(f"title_length:{len(t)}")
    if len(t) < 20:
        v.append(f"title_too_short:{len(t)}")
    idx = t.lower().find(core_noun.lower()) if core_noun else -1
    if idx < 0 or idx >= rules["core_noun_window_chars"]:
        v.append(f"core_noun_not_in_first_{rules['core_noun_window_chars']}:{core_noun}@{idx}")
    noun = first_noun_index(t, bank["searchable_core_nouns"])
    if noun is None or noun[1] >= rules["core_noun_window_chars"]:
        v.append("no_searchable_noun_in_window")
    if coined_words(t):
        v.append(f"coined_word:{coined_words(t)}")
    lj = leading_jargon(t, all_jargon_leads(bank))
    if lj:
        v.append(f"jargon_lead:{lj}")
    if any(d in t for d in _DASHES):
        v.append("em_or_en_dash")
    if _UNSPACED_NUM_WORD.search(t):
        v.append("unspaced_number_word")
    if "|" in t and lane != "grimdad_tabletop":
        v.append("pipe_outside_grimdad")
    if lane == "grimdad_tabletop" and not t.endswith("| GrimDad"):
        v.append("grimdad_formula")
    shouts = [w for w in re.findall(r"[A-Za-z0-9\-]+", t) if len(w) > 3 and w.isupper() and w not in SHOUT_ALLOW]
    if shouts:
        v.append(f"shouting:{shouts}")
    if t.rstrip().endswith("!"):
        v.append("exclamation")
    if ip_hits(t):
        v.append(f"ip:{ip_hits(t)}")
    if nora_hits(t):
        v.append(f"nora:{nora_hits(t)}")
    if re.search(r"\bMW_?\d|\bSCAD_\d", t):
        v.append("internal_code")
    if before and norm_tag(before) == norm_tag(t):
        v.append("unchanged_from_before")
    return v


def is_near_dupe(a: str, b: str) -> bool:
    ka, kb = set(tag_key(a)), set(tag_key(b))
    if ka == kb:
        return True
    small, big = (ka, kb) if len(ka) <= len(kb) else (kb, ka)
    return len(small) == 1 and small < big and len(big) == 2 and list(small)[0] in big and \
        any(_stem(w) in {"toy", "s"} for w in big - small)


def feature_is_proven(tag: str, evidence_text: str, briefs: Dict[str, Any]) -> Tuple[bool, str]:
    """Verify a feature tag has positive package evidence and no contradicting evidence."""
    t = norm_tag(tag)
    pats = briefs.get("feature_evidence_patterns", {})
    contras = briefs.get("feature_contradiction_patterns", {})
    if t in contras and any(c in evidence_text for c in contras[t]):
        return False, "contradicted by package support/print requirements"
    if t in pats and not any(p in evidence_text for p in pats[t]):
        return False, "feature not proven by package files"
    return True, ""


def tag_violations(tags: Sequence[str], *, lane: str, bank: Dict[str, Any], evidence_text: str = "",
                   briefs: Optional[Dict[str, Any]] = None) -> List[str]:
    v: List[str] = []
    rules = bank["tag_rules"]
    idx = tag_slot_index(bank)
    waste = {norm_tag(w) for w in bank["global_waste_tags"]}
    feats = feature_tag_set(bank)
    if len(tags) != rules["exact_tag_count"]:
        v.append(f"tag_count:{len(tags)}")
    normed = [norm_tag(t) for t in tags]
    if len(set(normed)) != len(normed):
        v.append("duplicate_tag")
    for i in range(len(normed)):
        for j in range(i + 1, len(normed)):
            if is_near_dupe(normed[i], normed[j]):
                v.append(f"near_duplicate:{normed[i]}~{normed[j]}")
    for t in normed:
        if t in waste:
            v.append(f"waste_tag:{t}")
        if " " not in t and t in bank.get("unspaced_compound_fixes", {}):
            v.append(f"unspaced_compound:{t}")
        if ip_hits(t):
            v.append(f"ip_tag:{t}")
        if nora_hits(t):
            v.append(f"nora_tag:{t}")
        if t != str(t).lower():
            v.append(f"not_lowercase:{t}")
    if evidence_text and briefs is not None:
        for t in normed:
            if t in feats:
                ok, why = feature_is_proven(t, evidence_text, briefs)
                if not ok:
                    v.append(f"unproven_feature:{t}:{why}")
    slots = [slot_for(t, lane, idx) for t in normed]
    mins = rules["slot_minimums"]
    for slot, need in mins.items():
        if slots.count(slot) < need:
            v.append(f"slot_short:{slot}:{slots.count(slot)}<{need}")
    if lane in rules.get("brand_tag_required_lanes", []):
        brand = bank["lanes"][lane]["brand_tag"]
        if brand not in normed:
            v.append(f"brand_tag_missing:{brand}")
    return v


def hook_violations(lines: Sequence[str], *, core_noun: str, bank: Dict[str, Any]) -> List[str]:
    v: List[str] = []
    if len(lines) != 2:
        v.append(f"hook_line_count:{len(lines)}")
    text = " ".join(lines)
    low = text.lower()
    for i, line in enumerate(lines):
        if not (60 <= len(line) <= 200):
            v.append(f"hook_line{i + 1}_length:{len(line)}")
        if not line.rstrip().endswith((".", "!", "?")):
            v.append(f"hook_line{i + 1}_no_terminal_punct")
    if lines and core_noun and core_noun.lower() not in lines[0][:70].lower():
        v.append("hook_core_noun_not_upfront")
    for w in bank["designer_speak_banned"]:
        if re.search(rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])", low):
            v.append(f"designer_speak:{w}")
    for name in bank["personal_name_tokens"]:
        if re.search(rf"\b{re.escape(name)}\b", low):
            v.append(f"personal_name:{name}")
    if re.search(r"\bexclusive\b", low):
        v.append("mentions_exclusive")
    if re.search(r"\b(ai|aigc|chatgpt|gemini)\b", low):
        v.append("ai_mention")
    if any(d in text for d in _DASHES):
        v.append("em_or_en_dash")
    if ip_hits(text):
        v.append(f"ip:{ip_hits(text)}")
    if nora_hits(text):
        v.append(f"nora:{nora_hits(text)}")
    if coined_words(text):
        v.append(f"coined_word:{coined_words(text)}")
    shouts = [w for w in re.findall(r"[A-Za-z0-9\-]+", text) if len(w) > 3 and w.isupper() and w not in SHOUT_ALLOW]
    if shouts:
        v.append(f"shouting:{shouts}")
    if re.search(r"https?://|#\w", text):
        v.append("url_or_hashtag")
    return v


# ---------------------------------------------------------------------------
# Current-listing audit (health score 0-100)
# ---------------------------------------------------------------------------
def audit_current(rec: Dict[str, Any], before: str, lane: str, bank: Dict[str, Any]) -> Dict[str, Any]:
    findings: List[Dict[str, Any]] = []

    def add(rule: str, sev: str, pts: int, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "deduction": pts, "message": msg})

    jargon = all_jargon_leads(bank)
    t = before or ""
    # --- title (50 pts)
    if len(t) > 50:
        add("title_over_50", "critical", 30, f"{len(t)} chars, truncates in search")
    cw = coined_words(t)
    lj = leading_jargon(t, jargon)
    lead_cw = [w for w in cw if t.find(w) < 12]
    if lead_cw:
        add("coined_word_lead", "critical", 25, f"invented word leads the title: {lead_cw}")
    elif cw:
        add("coined_word", "major", 10, f"invented word in title: {cw}")
    if lj and not lead_cw:
        add("jargon_lead", "major", 15, f"jargon/academic/filler lead: {lj}")
    noun = first_noun_index(t, bank["searchable_core_nouns"])
    if noun is None:
        add("no_searchable_noun", "major", 15, "no searchable buyer noun in title")
    elif noun[1] >= 25:
        add("noun_late", "major", 10, f"first searchable noun '{noun[0]}' starts at char {noun[1]}")
    if any(d in t for d in _DASHES):
        add("title_em_dash", "minor", 4, "em/en dash in title")
    if _UNSPACED_NUM_WORD.search(t) or "/" in t:
        add("title_glyph_noise", "minor", 3, "unspaced number-word or slash in title")
    if re.match(r"^\d+\.", t):
        add("title_list_prefix", "major", 8, "literal list-number prefix")
    if ip_hits(t):
        add("title_ip", "critical", 25, f"IP token in live title: {ip_hits(t)}")
    if lane == "grimdad_tabletop" and not t.endswith("| GrimDad"):
        add("grimdad_formula", "major", 10, "GrimDad title formula missing")
    sim = slug_similarity(rec["url"], t)
    if sim is not None and sim < 0.35:
        add("slug_drift", "minor", 3, f"URL slug shares only {sim:.0%} of title words (old name still in URL)")

    # --- tags (35 pts)
    tags = rec.get("source_tags", [])
    live10 = tags[:10]
    waste = {norm_tag(w) for w in bank["global_waste_tags"]}
    if not tags:
        add("tags_unknown", "major", 8, "no tag list found in package (live tags unverified)")
    else:
        if len(tags) > 10:
            add("tags_overflow", "minor", 3, f"package lists {len(tags)} tags; Cooper hand-trimmed to 10 (live set unverified)")
        elif len(tags) < 10:
            add("tags_short", "major", 6, f"only {len(tags)} tags")
        ip10 = sorted({h for t_ in live10 for h in ip_hits(t_)})
        ip_rest = sorted({h for t_ in tags[10:] for h in ip_hits(t_)})
        if ip10:
            add("tags_ip_live", "critical", 20, f"banned IP token in first-10 tags: {ip10}")
        if ip_rest:
            add("tags_ip_overflow", "major", 6, f"banned IP token in overflow tags (verify live): {ip_rest}")
        wt = [x for x in live10 if x in waste]
        if wt:
            add("tags_waste", "major", min(12, 3 * len(wt)), f"waste tags: {wt}")
        uc = [x for x in live10 if " " not in x and x in bank.get("unspaced_compound_fixes", {})]
        if uc:
            add("tags_unspaced", "minor", min(8, 2 * len(uc)), f"unspaced compounds: {uc}")
        nd = [(a, b) for i, a in enumerate(live10) for b in live10[i + 1:] if is_near_dupe(a, b)]
        if nd:
            add("tags_near_dupe", "minor", 2 * len(nd), f"near-duplicate tags: {nd}")
        single = [x for x in live10 if " " not in x]
        if len(single) >= 6:
            add("tags_generic_heads", "minor", 4, f"{len(single)} single-word head tags (low long-tail reach)")
    # --- description head (15 pts)
    dh = rec.get("desc_head", "")
    if not dh:
        add("desc_unknown", "minor", 3, "description opening not found in package")
    else:
        head = dh[:250]
        if coined_words(head):
            add("desc_codename", "minor", 4, f"codename in opening: {coined_words(head)[:3]}")
        if re.search(r"\b(?:Meet the|Meet)\s+[A-Z]", head):
            add("desc_meet_the", "minor", 2, "'Meet X' product-pitch opener")
        caps = [w for w in re.findall(r"[A-Za-z]+", head) if len(w) > 3 and w.isupper() and w not in SHOUT_ALLOW]
        if len(caps) >= 4:
            add("desc_shouting", "minor", 4, "all-caps banner opener")
        if any(d in head for d in _DASHES):
            add("desc_em_dash", "minor", 2, "em/en dash in opening")
        ds = [w for w in bank["designer_speak_banned"] if re.search(rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])", dh.lower())]
        if ds:
            add("desc_designer_speak", "minor", min(6, 2 * len(ds)), f"designer-speak: {ds[:4]}")
    if rec.get("listing_ip_hits"):
        add("package_text_ip", "minor", 3, f"IP tokens somewhere in package text/filenames: {rec['listing_ip_hits'][:5]}")
    score = max(0, 100 - sum(f["deduction"] for f in findings))
    return {"health_score": score, "findings": findings, "assumed_live_tags": live10}


# ---------------------------------------------------------------------------
# Protection, performance & upside
# ---------------------------------------------------------------------------
def age_days(rec: Dict[str, Any]) -> Optional[float]:
    m = re.match(r"(\d{4}-\d{2}-\d{2})", rec.get("publish_date") or "")
    if m:
        d = dt.datetime.strptime(m.group(1), "%Y-%m-%d")
        return round((AS_OF - d).total_seconds() / 86400.0, 1)
    a = rec.get("stats", {}).get("age_days_dec24")
    if isinstance(a, (int, float)):
        return round(float(a) + 4.0, 1)
    return None


def protection_status(rec: Dict[str, Any], age: Optional[float]) -> Tuple[str, str, str]:
    if rec["key"] == PRIVATE_LEGACY_KEY or rec.get("visibility") == "PRIVATE":
        return "PRIVATE_LEGACY_EXCLUDED", "Private legacy pool plug: audited for completeness, never in a public rescue batch.", ""
    if rec["key"] in PROTECTED_WINNERS:
        w = PROTECTED_WINNERS[rec["key"]]
        return "PROTECTED_DO_NOT_CHURN", w["reason"], w.get("additive_only", "")
    dl = rec.get("stats", {}).get("downloads")
    if isinstance(dl, (int, float)) and dl >= PERFORMER_MIN_DOWNLOADS:
        return "PROTECTED_PERFORMER", f"Data-proven performer ({int(dl)} downloads in the 2026-12-24 snapshot); do not churn the ranking title.", ""
    if age is not None and age < TOO_NEW_DAYS:
        return "TOO_NEW_HOLD", f"Only {age:.1f} days live; let MakerWorld index it before any edit.", ""
    return "ELIGIBLE", "", ""


def leak_signal(rec: Dict[str, Any], age: Optional[float]) -> Tuple[float, str]:
    st = rec.get("stats", {})
    views, dl = st.get("views"), st.get("downloads")
    if not isinstance(views, (int, float)):
        return 5.0, "no performance snapshot (published after 2026-12-24); neutral"
    dl = float(dl or 0)
    conv = dl / views if views else 0.0
    if views >= 100 and conv < 0.015:
        return 18.0, f"{int(views)} views / {int(dl)} downloads: page gets traffic but does not convert"
    if views >= 60 and conv < 0.02:
        return 12.0, f"{int(views)} views / {int(dl)} downloads: weak conversion"
    a = age or 1.0
    if views / max(a, 1.0) < 12:
        return 8.0, f"{int(views)} views in ~{a:.0f} days: low search impressions"
    return 2.0, f"{int(views)} views / {int(dl)} downloads: healthy for its age"


def compute_upside(health: int, leak: float, lane: str, title: str, watchlisted: bool) -> float:
    season = 0.85 if CHRISTMAS_ONLY.search(title or "") else 1.0
    prior = 12.0 if watchlisted else 0.0
    return round(((100 - health) + leak + prior) * LANE_DEMAND.get(lane, 1.0) * season, 2)


# ---------------------------------------------------------------------------
# Rescue builders
# ---------------------------------------------------------------------------
def build_tags(priority: Sequence[str], *, lane: str, bank: Dict[str, Any], evidence_text: str,
               briefs: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Filter + slot-balance a tag priority list to exactly 10. Returns (tags, dropped_notes)."""
    idx = tag_slot_index(bank)
    waste = {norm_tag(w) for w in bank["global_waste_tags"]}
    fixes = bank.get("unspaced_compound_fixes", {})
    feats = feature_tag_set(bank)
    dropped: List[str] = []
    cands: List[str] = []
    pool = list(priority)
    brand = bank["lanes"][lane].get("brand_tag", "")
    if lane in bank["tag_rules"].get("brand_tag_required_lanes", []) and brand:
        pool = [brand] + pool
    for raw in pool:
        t = norm_tag(raw)
        if " " not in t and t in fixes:
            fixed = fixes[t]
            if fixed.startswith("("):
                dropped.append(f"{t}: franchise compound removed")
                continue
            t = fixed
        if t in waste:
            dropped.append(f"{t}: waste tag")
            continue
        if ip_hits(t) or nora_hits(t):
            dropped.append(f"{t}: IP/firewall token")
            continue
        if t in feats:
            ok, why = feature_is_proven(t, evidence_text, briefs)
            if not ok:
                dropped.append(f"{t}: {why}")
                continue
        if any(t == c or is_near_dupe(t, c) for c in cands):
            dropped.append(f"{t}: duplicate/near-duplicate")
            continue
        cands.append(t)
    picked = cands[:10]
    rest = cands[10:]
    mins = bank["tag_rules"]["slot_minimums"]
    # Swap in missing slots from the remaining candidates, evicting surplus slots from the tail.
    for slot, need in mins.items():
        while [slot_for(x, lane, idx) for x in picked].count(slot) < need:
            sub = next((r for r in rest if slot_for(r, lane, idx) == slot), None)
            if sub is None:
                break
            counts = {s: [slot_for(x, lane, idx) for x in picked].count(s) for s in ("core", "niche", "feature", "buyer", "brand")}
            victim = next((x for x in reversed(picked)
                           if slot_for(x, lane, idx) != "brand" and counts[slot_for(x, lane, idx)] > mins.get(slot_for(x, lane, idx), 0)
                           and slot_for(x, lane, idx) != slot), None)
            if victim is None:
                break
            picked[picked.index(victim)] = sub
            rest.remove(sub)
            dropped.append(f"{victim}: swapped out to satisfy {slot} slot")
    # Cap feature filters at 3 so filters never crowd out buyer terms.
    feats_in = [x for x in picked if slot_for(x, lane, idx) == "feature"]
    while len(feats_in) > 3 and rest:
        sub = next((r for r in rest if slot_for(r, lane, idx) != "feature"), None)
        if sub is None:
            break
        victim = feats_in.pop()
        picked[picked.index(victim)] = sub
        rest.remove(sub)
        dropped.append(f"{victim}: feature cap (max 3 filters)")
    for r in rest:
        dropped.append(f"{r}: lower priority (10-tag cap)")
    return picked, dropped


def auto_title_draft(before: str, bank: Dict[str, Any]) -> str:
    """Fallback for non-batch models: strip coined/jargon leads and em dashes, keep <=50."""
    t = before.replace("\u2014", "-").replace("\u2013", "-")
    t = re.sub(r"\s*\|\s*GrimDad$", "", t)
    jargon = set(all_jargon_leads(bank))
    words = t.split()
    while words and (words[0].lower().strip(",") in jargon or _CAMEL_RE.fullmatch(words[0] or "")):
        words.pop(0)
    t = " ".join(words) or before
    if len(t) > 50:
        t = t[:50].rsplit(" ", 1)[0].rstrip(" -:&,|/")
    return t


def _load_sprint01():
    try:
        from cosplaydad.seo import mw_seo_engine as _eng

        return _eng
    except Exception:
        if not SPRINT01_ENGINE.is_file():
            return None
        spec = importlib.util.spec_from_file_location("_s01_mw_seo_engine", SPRINT01_ENGINE)
        mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
        sys.modules["_s01_mw_seo_engine"] = mod
        spec.loader.exec_module(mod)  # type: ignore[union-attr]
        return mod


def cross_check(engine: Any, title: str, tags: Sequence[str], desc: str) -> Optional[Dict[str, Any]]:
    if engine is None:
        return None
    try:
        r = engine.score_listing_seo(title, list(tags) if tags else None, desc or None, is_grimdad=False,
                                     is_ip_safe_line=True)
        return {"score": int(r.score_0_100), "grade": r.grade, "hard_fails": [f.rule_id for f in r.hard_fails],
                "components": dict(r.component_scores)}
    except Exception as exc:  # pragma: no cover
        return {"error": repr(exc)}


def build_rescue(rec: Dict[str, Any], before: str, lane: str, bank: Dict[str, Any], briefs: Dict[str, Any],
                 engine: Any = None) -> Dict[str, Any]:
    brief = briefs["briefs"].get(rec["key"])
    if brief is None:
        raise KeyError(f"No rescue brief for {rec['key']}")
    core = brief["core_noun"]
    tried: List[Dict[str, Any]] = []
    chosen = None
    for cand in brief["title_candidates"]:
        v = title_violations(cand, core_noun=core, before=before, bank=bank, lane=lane)
        tried.append({"title": cand, "chars": len(cand), "violations": v})
        if not v and chosen is None:
            chosen = cand
    if chosen is None:
        chosen = auto_title_draft(before, bank)
    tags, dropped = build_tags(brief["tag_priority"], lane=lane, bank=bank, evidence_text=rec["evidence_text"],
                               briefs=briefs)
    hook = list(brief["hook"])
    idx = tag_slot_index(bank)
    out = {
        "after_title": chosen,
        "after_title_chars": len(chosen),
        "core_noun": core,
        "core_noun_index": chosen.lower().find(core.lower()),
        "title_candidates_scored": tried,
        "after_tags": tags,
        "tag_slots": {t: slot_for(t, lane, idx) for t in tags},
        "tags_dropped": dropped,
        "hook_lines": hook,
        "why": brief.get("why", ""),
        "feature_note": brief.get("feature_note", ""),
        "violations": {
            "title": title_violations(chosen, core_noun=core, before=before, bank=bank, lane=lane),
            "tags": tag_violations(tags, lane=lane, bank=bank, evidence_text=rec["evidence_text"], briefs=briefs),
            "hook": hook_violations(hook, core_noun=core, bank=bank),
        },
    }
    out["compliant"] = not any(out["violations"].values())
    if engine is not None:
        out["sprint01_before"] = cross_check(engine, before, rec.get("source_tags", [])[:10], rec.get("desc_head", ""))
        out["sprint01_after"] = cross_check(engine, chosen, tags, "\n".join(hook))
    return out


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def run_audit(drive: Optional[Path] = None, *, use_sprint01: bool = True) -> Dict[str, Any]:
    bank = load_bank()
    briefs = load_briefs()
    records, reader, meta = load_sources(drive)
    watch = set(briefs.get("known_leak_watchlist", []))
    engine = _load_sprint01() if use_sprint01 else None

    audited: List[Dict[str, Any]] = []
    for rec in records:
        lane = classify_lane(rec)
        bt = resolve_before_title(rec)
        cur = audit_current(rec, bt["before_title"], lane, bank)
        age = age_days(rec)
        status, reason, additive = protection_status(rec, age)
        leak, leak_msg = leak_signal(rec, age)
        upside = compute_upside(cur["health_score"], leak, lane, bt["before_title"], rec["key"] in watch)
        audited.append({
            "key": rec["key"], "code": rec["code"], "lane": lane, "visibility": rec["visibility"],
            "url": rec["url"], "url_valid": is_valid_mw_url(rec["url"]), "model_id": rec["model_id"],
            **bt,
            "before_title_chars": len(bt["before_title"]),
            "tags_source": rec["tags_source"], "source_tag_count": len(rec["source_tags"]),
            "source_tags": rec["source_tags"], "assumed_live_tags": cur["assumed_live_tags"],
            "desc_head": rec["desc_head"][:300],
            "has_listing": rec["has_listing"], "has_docx": rec["has_docx"],
            "health_score": cur["health_score"], "findings": cur["findings"],
            "age_days": age, "stats": rec["stats"],
            "leak_signal": leak, "leak_note": leak_msg,
            "status": status, "status_reason": reason, "additive_only_note": additive,
            "upside": upside if status == "ELIGIBLE" else 0.0,
            "raw_upside": upside,
            "auto_title_draft": auto_title_draft(bt["before_title"], bank),
            "_rec": rec,
        })

    eligible = sorted([a for a in audited if a["status"] == "ELIGIBLE"], key=lambda a: (-a["upside"], a["key"]))
    top = [a for a in eligible if a["key"] in briefs["briefs"]][:TOP_N]
    if len(top) < TOP_N:  # pragma: no cover - fill from ranked order if briefs run short
        top += [a for a in eligible if a not in top][: TOP_N - len(top)]
    top_keys = [a["key"] for a in top]
    runners_up = [a for a in eligible if a["key"] not in top_keys][:10]

    batch: List[Dict[str, Any]] = []
    for rank, a in enumerate(top, start=1):
        a["status"] = "RESCUE_TOP15"
        rescue = build_rescue(a["_rec"], a["before_title"], a["lane"], bank, briefs, engine)
        batch_no = 1 + (rank - 1) // 5
        batch.append({
            "rank": rank,
            "batch": batch_no,
            "batch_label": {1: "Batch 1: Highest Impact 5", 2: "Batch 2: Next 5", 3: "Batch 3: Final 5"}[batch_no],
            "key": a["key"], "code": a["code"], "lane": a["lane"],
            "live_url": a["url"], "url_valid": a["url_valid"], "model_id": a["model_id"],
            "before_title": a["before_title"], "before_title_chars": a["before_title_chars"],
            "before_title_evidence": a["before_title_evidence"], "title_conflict": a["title_conflict"],
            "registry_title": a["registry_title"], "sheet_title": a["sheet_title"],
            "before_tags_assumed_live": a["assumed_live_tags"], "before_tags_source": a["tags_source"],
            "before_health": a["health_score"], "upside": a["upside"], "leak_note": a["leak_note"],
            "key_findings": [f["message"] for f in sorted(a["findings"], key=lambda f: -f["deduction"])[:4]],
            **rescue,
        })
    for a in runners_up:
        a["status"] = "RESCUE_CANDIDATE_NEXT"

    unchanged, changed = reader.drive_unchanged()
    for a in audited:
        a.pop("_rec", None)
    summary = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "as_of": AS_OF.isoformat(),
        **meta,
        "audited_count": len(audited),
        "public_count": sum(1 for a in audited if a["visibility"] == "PUBLIC"),
        "private_count": sum(1 for a in audited if a["visibility"] == "PRIVATE"),
        "status_counts": {s: sum(1 for a in audited if a["status"] == s) for s in sorted({a["status"] for a in audited})},
        "lane_counts": {l: sum(1 for a in audited if a["lane"] == l) for l in sorted({a["lane"] for a in audited})},
        "title_conflicts": [a["key"] for a in audited if a["title_conflict"] and a["before_title"] != a["registry_title"]],
        "ip_live_tag_hits": [a["key"] for a in audited if any(f["rule"] == "tags_ip_live" for f in a["findings"])],
        "drive_files_read": len(reader.touched),
        "drive_unchanged": unchanged,
        "drive_changed_files": changed,
        "sprint01_crosscheck": engine is not None,
        "guardrails": {
            "makerworld_exclusive": "OFF (never flip ON)",
            "velvetcaliper_firewall": "enforced (zero cross-links)",
            "personal_name_in_public_copy": "none",
            "ip_redlist": "BANNED_IP_TOKENS + TERRAIN_IP_REDLIST",
        },
    }
    return {"summary": summary, "audit": audited, "batch": batch,
            "runners_up": [{"key": a["key"], "code": a["code"], "before_title": a["before_title"], "upside": a["upside"],
                            "health": a["health_score"], "auto_title_draft": a["auto_title_draft"],
                            "top_finding": (sorted(a["findings"], key=lambda f: -f["deduction"]) or [{"message": ""}])[0]["message"]}
                           for a in runners_up],
            "protected": [{"key": a["key"], "code": a["code"], "status": a["status"], "title": a["before_title"],
                           "url": a["url"], "reason": a["status_reason"], "additive_only": a["additive_only_note"]}
                          for a in audited if a["status"].startswith("PROTECTED") or a["status"] == "PRIVATE_LEGACY_EXCLUDED"]}


# ---------------------------------------------------------------------------
# Exporters (staging only)
# ---------------------------------------------------------------------------
def _batch_payload(result: Dict[str, Any]) -> Dict[str, Any]:
    keep = ("rank", "batch", "batch_label", "key", "code", "lane", "live_url", "before_title", "before_title_chars",
            "before_title_evidence", "title_conflict", "registry_title", "after_title", "after_title_chars", "core_noun",
            "before_tags_assumed_live", "after_tags", "tag_slots", "hook_lines", "why", "feature_note", "key_findings",
            "before_health", "upside", "leak_note", "compliant", "violations", "sprint01_before", "sprint01_after",
            "tags_dropped")
    return {
        "title": "Cooper SEO Rescue Batch: Top-15 MakerWorld Listing Fixes (@CosplayDad3D)",
        "generated_at": result["summary"]["generated_at"],
        "profile_url": result["summary"]["profile_url"],
        "instructions": [
            "Edit ONE batch at a time; wait until Publish Manager shows Verifying = 0 before starting the next batch.",
            "Open the Live URL first and confirm the Before title matches the page; if not, stop and note it in the publish log.",
            "Paste the After title, replace ALL tags with the exact 10 below, and paste the 2-line hook as the first 2 lines of the description (keep the rest).",
            "MakerWorld Exclusive stays OFF. Do not touch files, profiles or covers in this pass.",
            "Log each edit same-turn in MakerWorld_Publish_Log.md and re-stamp live_makerworld_links.json if the URL slug changes.",
        ],
        "batches": {lbl: [b["key"] for b in result["batch"] if b["batch_label"] == lbl]
                    for lbl in ("Batch 1: Highest Impact 5", "Batch 2: Next 5", "Batch 3: Final 5")},
        "models": [{k: b.get(k) for k in keep} for b in result["batch"]],
        "protected_do_not_touch": result["protected"],
        "runners_up_next_wave": result["runners_up"],
    }


def render_markdown(result: Dict[str, Any]) -> str:
    s = result["summary"]
    L: List[str] = []
    L.append("# Cooper SEO Rescue Batch: Top-15 MakerWorld Listing Fixes")
    L.append("")
    L.append(f"Generated {s['generated_at']} from a read-only audit of **{s['audited_count']} live models** "
             f"({s['public_count']} public + {s['private_count']} private legacy) on {s['profile_url']}.")
    L.append("")
    L.append("## How to run this (read first)")
    for i, line in enumerate(_batch_payload(result)["instructions"], 1):
        L.append(f"{i}. {line}")
    L.append("")
    L.append("## Batch plan")
    L.append("")
    L.append("| # | Batch | Model | Before (chars) | After (chars) |")
    L.append("| --- | --- | --- | --- | --- |")
    for b in result["batch"]:
        L.append(f"| {b['rank']} | {b['batch']} | {b['code']} | {b['before_title']} ({b['before_title_chars']}) | "
                 f"**{b['after_title']}** ({b['after_title_chars']}) |")
    for lbl in ("Batch 1: Highest Impact 5", "Batch 2: Next 5", "Batch 3: Final 5"):
        L.append("")
        L.append(f"## {lbl}")
        for b in [x for x in result["batch"] if x["batch_label"] == lbl]:
            L.append("")
            L.append(f"### {b['rank']}. {b['code']}: {b['after_title']}")
            L.append("")
            L.append(f"- **Live URL:** {b['live_url']}")
            L.append(f"- **Before title ({b['before_title_chars']} chars):** {b['before_title']}")
            if b["title_conflict"] and b["before_title"] != b["registry_title"]:
                L.append(f"- **Heads up:** registry says `{b['registry_title']}` but the live slug points to the title above. "
                         "Confirm on the live page before editing.")
            L.append(f"- **After title ({b['after_title_chars']} chars):** **{b['after_title']}**")
            L.append(f"- **Why:** {b['why']}")
            if b.get("feature_note"):
                L.append(f"- **Note:** {b['feature_note']}")
            L.append("")
            L.append("**Exact 10 tags (paste into the Tags box):**")
            L.append("")
            L.append("```text")
            L.append(", ".join(b["after_tags"]))
            L.append("```")
            L.append("")
            L.append("**Description opening (first 2 lines, keep the rest of the description):**")
            L.append("")
            L.append("```text")
            L.extend(b["hook_lines"])
            L.append("```")
            if b.get("sprint01_before") and b.get("sprint01_after") and "score" in (b["sprint01_after"] or {}):
                L.append("")
                L.append(f"_Independent Sprint 01 SEO scorer: {b['sprint01_before'].get('score')} -> "
                         f"{b['sprint01_after'].get('score')}._")
    L.append("")
    L.append("## Protected: do NOT churn")
    L.append("")
    L.append("| Model | Status | Why | Allowed |")
    L.append("| --- | --- | --- | --- |")
    for p in result["protected"]:
        L.append(f"| {p['code']} {p['title']} | {p['status']} | {p['reason']} | {p['additive_only'] or 'nothing this pass'} |")
    L.append("")
    L.append("## Next wave (runners-up, not in this batch)")
    L.append("")
    L.append("| Model | Live title | Upside | Top issue |")
    L.append("| --- | --- | --- | --- |")
    for r in result["runners_up"]:
        L.append(f"| {r['code']} | {r['before_title']} | {r['upside']} | {r['top_finding']} |")
    L.append("")
    L.append("_Guardrails: MakerWorld Exclusive OFF; keep franchise/anime names Kevin chose in titles (no generic rename); "
             "zero red-listed tabletop trademark tokens; exact 10 tags per listing (MakerWorld cap); tabletop line stays under "
             "the GrimDad formula; public identity is @CosplayDad3D only._")
    return "\n".join(L) + "\n"


def _shade(cell_or_par: Any, hex_fill: str) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    el = cell_or_par._tc.get_or_add_tcPr() if hasattr(cell_or_par, "_tc") else cell_or_par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    el.append(shd)


def _copy_block(doc: Any, lines: Sequence[str]) -> None:
    from docx.shared import Pt
    for line in lines:
        p = doc.add_paragraph()
        run = p.add_run(line)
        run.font.name = "Consolas"
        run.font.size = Pt(10)
        _shade(p, "EEF2F7")
        p.paragraph_format.space_after = Pt(2)


def render_docx(result: Dict[str, Any], out_path: Path) -> Path:
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt, RGBColor

    out_path = _safe_out(out_path)
    s = result["summary"]
    d = docx.Document()
    st = d.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)

    d.add_heading("Cooper SEO Rescue Batch", level=0)
    p = d.add_paragraph()
    p.add_run("Top-15 MakerWorld listing fixes for @CosplayDad3D. ").bold = True
    p.add_run(f"Built from a read-only audit of {s['audited_count']} live models "
              f"({s['public_count']} public + {s['private_count']} private legacy). Generated {s['generated_at']}.")

    d.add_heading("How to run this", level=1)
    for line in _batch_payload(result)["instructions"]:
        d.add_paragraph(line, style="List Number")

    d.add_heading("Batch plan", level=1)
    t = d.add_table(rows=1, cols=5)
    t.style = "Light Grid Accent 1"
    for i, h in enumerate(("#", "Batch", "Model", "Before title", "After title")):
        c = t.rows[0].cells[i]
        c.text = ""
        c.paragraphs[0].add_run(h).bold = True
    for b in result["batch"]:
        row = t.add_row().cells
        row[0].text = str(b["rank"])
        row[1].text = str(b["batch"])
        row[2].text = b["code"]
        row[3].text = f"{b['before_title']} ({b['before_title_chars']})"
        row[4].text = ""
        row[4].paragraphs[0].add_run(f"{b['after_title']} ({b['after_title_chars']})").bold = True

    for lbl in ("Batch 1: Highest Impact 5", "Batch 2: Next 5", "Batch 3: Final 5"):
        d.add_heading(lbl, level=1)
        for b in [x for x in result["batch"] if x["batch_label"] == lbl]:
            d.add_heading(f"{b['rank']}. {b['code']}: {b['after_title']}", level=2)
            kt = d.add_table(rows=0, cols=2)
            kt.style = "Light List Accent 1"
            rows = [
                ("Live URL", b["live_url"]),
                (f"Before title ({b['before_title_chars']} chars)", b["before_title"]),
                (f"After title ({b['after_title_chars']} chars)", b["after_title"]),
                ("Why", b["why"]),
            ]
            if b["title_conflict"] and b["before_title"] != b["registry_title"]:
                rows.insert(2, ("Heads up", f"Registry says '{b['registry_title']}' but the live slug points to the "
                                            "Before title. Confirm on the live page first."))
            if b.get("feature_note"):
                rows.append(("Note", b["feature_note"]))
            for k, v in rows:
                r = kt.add_row().cells
                r[0].text = ""
                r[0].paragraphs[0].add_run(k).bold = True
                r[1].text = ""
                run = r[1].paragraphs[0].add_run(v)
                if k.startswith("After title"):
                    run.bold = True
                    run.font.color.rgb = RGBColor(0x0B, 0x5C, 0x2E)
            hp = d.add_paragraph()
            hp.add_run("Exact 10 tags (paste into the Tags box):").bold = True
            _copy_block(d, [", ".join(b["after_tags"])])
            hp = d.add_paragraph()
            hp.add_run("Description opening (first 2 lines, keep the rest):").bold = True
            _copy_block(d, b["hook_lines"])

    d.add_heading("Protected: do NOT churn", level=1)
    pt = d.add_table(rows=1, cols=4)
    pt.style = "Light Grid Accent 1"
    for i, h in enumerate(("Model", "Status", "Why", "Allowed this pass")):
        pt.rows[0].cells[i].text = ""
        pt.rows[0].cells[i].paragraphs[0].add_run(h).bold = True
    for pr in result["protected"]:
        r = pt.add_row().cells
        r[0].text = f"{pr['code']} {pr['title']}"
        r[1].text = pr["status"]
        r[2].text = pr["reason"]
        r[3].text = pr["additive_only"] or "Nothing this pass"

    d.add_heading("Next wave (runners-up)", level=1)
    rt = d.add_table(rows=1, cols=4)
    rt.style = "Light Grid Accent 1"
    for i, h in enumerate(("Model", "Live title", "Upside", "Top issue")):
        rt.rows[0].cells[i].text = ""
        rt.rows[0].cells[i].paragraphs[0].add_run(h).bold = True
    for ru in result["runners_up"]:
        r = rt.add_row().cells
        r[0].text = ru["code"]
        r[1].text = ru["before_title"]
        r[2].text = f"{ru['upside']}"
        r[3].text = ru["top_finding"]

    g = d.add_paragraph()
    g.alignment = WD_ALIGN_PARAGRAPH.LEFT
    g.add_run("Guardrails: ").bold = True
    g.add_run("MakerWorld Exclusive stays OFF. Keep franchise/anime names Kevin chose in titles (no generic rename). "
              "Zero red-listed tabletop trademark tokens in titles/tags. Exact 10 tags per listing (MakerWorld cap). "
              "Tabletop listings keep the GrimDad formula. Public identity is @CosplayDad3D only.")
    d.save(str(out_path))
    return out_path


def export_all(result: Dict[str, Any], out_dir: Path = STAGING) -> Dict[str, str]:
    out_dir = Path(out_dir)
    paths = {
        "audit_json": _safe_out(out_dir / "live_65_audit.json"),
        "batch_json": _safe_out(out_dir / "cooper_seo_rescue_batch.json"),
        "batch_md": _safe_out(out_dir / "COOPER_SEO_RESCUE_BATCH.md"),
        "batch_docx": out_dir / "COOPER_SEO_RESCUE_BATCH.docx",
    }
    paths["audit_json"].write_text(json.dumps({"summary": result["summary"], "models": result["audit"]}, indent=2,
                                              ensure_ascii=False, default=str), encoding="utf-8")
    paths["batch_json"].write_text(json.dumps(_batch_payload(result), indent=2, ensure_ascii=False, default=str),
                                   encoding="utf-8")
    paths["batch_md"].write_text(render_markdown(result), encoding="utf-8")
    render_docx(result, paths["batch_docx"])
    return {k: str(v) for k, v in paths.items()}


def main(argv: Optional[Sequence[str]] = None) -> int:
    result = run_audit()
    paths = export_all(result)
    s = result["summary"]
    print(json.dumps({"audited": s["audited_count"], "status_counts": s["status_counts"],
                      "drive_unchanged": s["drive_unchanged"], "top15": [(b["code"], b["after_title"], b["compliant"])
                                                                         for b in result["batch"]],
                      "paths": paths}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
