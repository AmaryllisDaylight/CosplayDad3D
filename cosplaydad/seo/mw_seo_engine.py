#!/usr/bin/env python3
"""
MakerWorld Search-First SEO Engine (`mw_seo_engine`)
====================================================
Production-grade SEO scorer, title/tag linter and smart rewriter built around
MakerWorld's 2025-2026 exact-match search behaviour:

  * Titles are the #1 ranking surface and MakerWorld truncates at 50 chars.
    Searchers type plain object nouns ("fidget spinner", "cosplay bracer",
    "scatter terrain"), so the real searchable noun must be front-loaded
    (inside the first 28 chars, the visible slice on mobile result cards).
  * Invented codenames (`HelixLock`, `FlexiWave`) and academic lead words
    (`Supine`, `Topological`) burn the front slot on words nobody searches.
  * Tags are matched as exact phrases: 10 slots, each must be a distinct
    phrase covering the 5-slot rubric (core / mid-tier niche / feature filter /
    buyer intent / brand). Stem-redundant tags and generic waste tags
    (`3d print`, `pla`, `stl`) are dead slots.
  * GrimDad (28-32mm tabletop) titles follow `[Searchable Words] [Scale] | GrimDad`.

Pure-Python, zero network, zero writes. 100% READ-ONLY with respect to Drive.

Public API
----------
score_title(title, *, is_grimdad=False, is_ip_safe_line=None) -> ComponentScore
suggest_title_rewrite(title, *, is_grimdad=False, tags=None, description=None) -> str
score_tags(tags, *, title="", is_grimdad=False, is_ip_safe_line=None) -> ComponentScore
suggest_tags(tags, *, title, is_grimdad=False, description=None, has_a1_mini_profile=None) -> list[str]
score_description(description, *, title="", is_grimdad=False, is_ip_safe_line=None) -> ComponentScore
score_listing_seo(title, tags=None, description=None, *, is_grimdad=None,
                  has_a1_mini_profile=None, is_ip_safe_line=None, package_name="") -> SeoAuditResult
"""

from __future__ import annotations

import difflib
import re
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

# ---------------------------------------------------------------------------
# Canonical studio red-lists (imported read-only; safe fallbacks if unavailable)
# ---------------------------------------------------------------------------

try:  # lightweight module (no cv2)
    from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS as _BANNED_IP_TOKENS
    from cosplaydad.publishing.ip_and_seo import fit_50 as _fit_50
except Exception:  # pragma: no cover - fallback only when package missing
    _BANNED_IP_TOKENS = [
        "arcane", "netflix", "fortiche", "warhammer", "warhammer 40k", "40k", "age of sigmar",
        "citadel miniatures", "citadel paint", "space marine", "kill team", "necromunda",
        "horus heresy", "dungeons and dragons", "dnd", "battletech", "disney", "star wars",
        "marvel", "nintendo", "pokemon",
    ]

    def _fit_50(candidate: str) -> str:
        s = re.sub(r"\s+", " ", candidate).strip()
        if len(s) <= 50:
            return s
        return s[:50].rsplit(" ", 1)[0].rstrip(" -:&,|/")

_FALLBACK_TERRAIN_EXTRA = {
    "games workshop", "gw", "aos", "d&d", "imperium", "astartes", "adeptus", "tyranid",
    "necron", "ork", "eldar", "aeldari", "chaos space marine", "promethium", "wtc",
}
_FALLBACK_NORA = (
    "velvetcaliper", "velvet caliper", "cults3d", "cults 3d", "vc_01", "vc_02", "vc_03",
    "vc_04", "vc_11", "vc_100", "vc_101", "vc_109",
)


def _load_audit_v2_lists() -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """Import TERRAIN_IP_REDLIST / COSPLAYDAD_FORBIDDEN_NORA_LEAKS from audit_rules_v2 (heavy: cv2)."""
    try:
        from cosplaydad.publishing.audit_rules_v2 import (  # noqa: WPS433
            COSPLAYDAD_FORBIDDEN_NORA_LEAKS,
            TERRAIN_IP_REDLIST,
        )

        return tuple(TERRAIN_IP_REDLIST), tuple(COSPLAYDAD_FORBIDDEN_NORA_LEAKS)
    except Exception:  # pragma: no cover
        return tuple(sorted(set(_BANNED_IP_TOKENS) | _FALLBACK_TERRAIN_EXTRA)), _FALLBACK_NORA


BANNED_IP_TOKENS: Tuple[str, ...] = tuple(_BANNED_IP_TOKENS)
TERRAIN_IP_REDLIST, COSPLAYDAD_FORBIDDEN_NORA_LEAKS = _load_audit_v2_lists()
# Extra Nora firewall tokens (VC_ codes of any number, accessories page)
NORA_LEAK_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"velvet\s*caliper", re.I),
    re.compile(r"cults\s*3d", re.I),
    re.compile(r"(?<![a-z0-9])vc_\d{1,3}", re.I),
    re.compile(r"accessories\.html", re.I),
    re.compile(r"cosplay_accessories_catalog", re.I),
)

GRIMDAD_COLLECTION_URL = "https://makerworld.com/en/collections/45271324-grimdad-tabletop"
TITLE_MAX = 50
FRONT_NOUN_WINDOW = 28
CODENAME_LEAD_WINDOW = 20
DESC_HOOK_WINDOW = 250

# ---------------------------------------------------------------------------
# Lexicons
# ---------------------------------------------------------------------------

# Invented product codenames observed in the catalog / R&D labs.
KNOWN_CODENAMES: Tuple[str, ...] = (
    "HelixLock", "FlexiWave", "HexaLotus", "VaultLock", "BaffleCore", "ShearLock", "HeliFlora",
    "CanForge", "FoldForge", "RatchetLock", "TwistCam", "CenterLock", "ColletLock", "DetentLock",
    "CanoeLock", "ChronoVortex", "TurboShift", "VortexFlip", "PolyOrbit", "TriFractal",
    "StarVortex", "MorphRing", "Citadel-Vault", "ScatterForge", "ArmorForge",
)
_KNOWN_CODENAME_RE = re.compile(
    r"(?<![A-Za-z0-9])(" + "|".join(re.escape(c) for c in KNOWN_CODENAMES) + r")(?![A-Za-z0-9])",
    re.I,
)
# Real brands / products / platform words allowed in CamelCase
CAMELCASE_ALLOWLIST: Set[str] = {
    "embercore", "grimdad", "cosplaydad", "cosplaydad3d", "cyberbrick", "makerworld", "bambulab",
    "youtube", "playstation", "gopro", "magsafe", "airtag", "airpods", "tiktok", "wifi",
    "powerpoint", "linkedin", "openscad", "macbook", "ipad", "iphone", "nintendo", "lego",
    "emberstage", "dnd", "mcdonald", "mcqueen", "macgyver", "deathknight",
}
_CAMEL_RE = re.compile(r"(?<![A-Za-z0-9])((?:[A-Z][a-z]+){2,}[0-9]*)(?![A-Za-z0-9])")

# Obscure academic / jargon lead words that searchers never type
ACADEMIC_LEAD_WORDS: Dict[str, str] = {
    "supine": "",
    "topological": "",
    "hyperboloid": "",
    "phyllotaxis": "Spiral",
    "quadrature": "",
    "epicyclic": "Planetary",
    "bi-radial": "",
    "biradial": "",
    "anisotropic": "",
    "parametric": "Custom",
    "compliant": "Flexible",
    "isohedral": "",
    "chiral": "",
}
_ACADEMIC_RE = re.compile(
    r"(?<![A-Za-z0-9])(" + "|".join(re.escape(w) for w in ACADEMIC_LEAD_WORDS) + r")(?![A-Za-z0-9])",
    re.I,
)

# Real searchable object/category/subject nouns (singular stems)
SEARCHABLE_NOUNS: Set[str] = set(
    """
    bracer gauntlet vambrace pauldron armor armour chainmail maille mask helmet visor crown tiara
    circlet headset headband horn ear wing cape belt buckle cosplay costume prop wig hair feather
    flower clip pin crest jewelry earring necklace pendant ring brooch choker gorget greave shield
    sword dagger axe hammer staff wand scepter spear blade bow gun pistol rifle blaster grenade
    lantern lamp light sconce candle knocker hook cleat door ornament bauble snowflake christmas
    tree vase planter pot coaster caddy frame sign plaque sculpture statue figurine bust diorama
    bookend bookshelf shelf nook book sitter holder stand cradle rack display plinth base tray
    converter box vault chest case organizer dock clamp mount hanger keychain medallion medal chain
    card coin badge token dice tower fidget spinner toy puzzle cone spiral clicker slider gear clock
    kit tool pick remover opener wristband dragon cat dog hound pup puppy bunny rabbit owl otter hippo
    mouse goblin octopus kraken tentacle cow fox kitsune fairy skull skeleton cobra serpent snake
    demon demoness wraith knight druid elf elven dwarf dwarven jester bear wolf unicorn mushroom
    lotus rose yggdrasil rune runic celtic gothic filigree steampunk cyberpunk viking medieval
    fantasy circus clown angel eye terrain scatter ruin barricade crate barrel drum pipe wall bunker
    tank trap objective marker miniature bases wargaming tabletop scenery building house spool filament
    headphone cable charger stylus phone tablet desk planter bowl cup mug bottle bag purse wallet
    bookmark lithophane night nightlight tealight hourglass mandala coaster flower bonsai torii
    wreath stocking menorah pumpkin halloween ghost bat spider witch cauldron
    """.split()
)

# High-CTR MakerWorld filter / hook terms (title + description detection)
FEATURE_HOOK_PATTERNS: Dict[str, re.Pattern[str]] = {
    "No-AMS": re.compile(r"\bno[\s-]?ams\b|\bsingle[\s-]colou?r\b", re.I),
    "Print-in-Place": re.compile(r"(?i:\bprint[\s-]?in[\s-]?place\b)|\bPIP\b"),
    "No Supports": re.compile(r"\bno[\s-]?(?:screws\s*/\s*)?supports?\b|\bsupport[\s-]?free\b|\bsupportless\b", re.I),
    "A1 Mini": re.compile(r"\ba1[\s-]?mini\b", re.I),
    "MH001": re.compile(r"\bmh[\s-]?001\b", re.I),
    "Clock Kit 011": re.compile(r"\bclock\s*kit\s*0?11\b", re.I),
    "CyberBrick": re.compile(r"\bcyber[\s-]?brick\b", re.I),
    "Ready Plates": re.compile(r"\b(?:ready|filled|pre[\s-]?filled)[\s-]?plates?\b", re.I),
    "Fit-Ring": re.compile(r"\bfit[\s-]?rings?\b", re.I),
    "P2S": re.compile(r"\bp2s\b", re.I),
    "H2S": re.compile(r"\bh2s\b", re.I),
    "No TPU": re.compile(r"\bno[\s-]?tpu\b", re.I),
    "Customizable": re.compile(r"\bcustomi[sz]able\b|\bcustomizer\b|\bgenerator\b", re.I),
    "Multi-Size": re.compile(r"\b\d+\s*sizes\b", re.I),
    "4-Color AMS": re.compile(r"\b\d[\s-]?colou?r\s*ams\b", re.I),
    "No Glue": re.compile(r"\bno[\s-]?glue\b|\bsnap[\s-]?fit\b", re.I),
}
HOOK_TO_TAG: Dict[str, str] = {
    "No-AMS": "no ams",
    "Print-in-Place": "print in place",
    "No Supports": "no supports",
    "A1 Mini": "a1 mini",
    "MH001": "mh001",
    "Clock Kit 011": "clock kit 011",
    "CyberBrick": "cyberbrick",
    "Ready Plates": "ready to print",
    "Fit-Ring": "fit ring",
    "No TPU": "no tpu",
    "Customizable": "customizable",
    "4-Color AMS": "multicolor",
    "No Glue": "snap fit",
}

# ---- Tag slot rubric lexicons ---------------------------------------------

BRAND_TAGS: Set[str] = {"grimdad", "embercore", "cosplaydad3d", "cosplaydad"}
WASTE_TAGS: Set[str] = {
    "3d print", "3d printing", "3d printed", "3dprint", "3dprinting", "3dprinted", "3d printable",
    "printable", "bambu", "bambulab", "bambu lab", "pla", "petg", "stl", "stl file", "stls",
    "model", "3d model", "3d", "cool", "awesome", "free", "makerworld", "print", "new", "best",
    "nice", "fun", "art", "design", "file", "files", "printing", "maker",
}
FEATURE_FILTER_TAGS: Set[str] = {
    "no supports", "no support", "support free", "supportless", "print in place", "printinplace",
    "pip", "no ams", "single color", "a1 mini", "a1mini", "mh001", "clock kit 011", "cyberbrick",
    "customizable", "customizer", "parametric", "openscad", "multicolor", "multi color", "ams",
    "no tpu", "snap fit", "no glue", "ready to print", "fit ring", "articulated", "flexi",
    "glow in the dark", "led", "no screws", "easy print", "beginner friendly",
}
CORE_TAGS: Set[str] = {
    # tabletop
    "terrain", "tabletop terrain", "wargaming terrain", "scatter terrain", "miniature terrain",
    "miniatures", "miniature", "miniature bases", "bases", "movement trays", "wargaming",
    # cosplay
    "cosplay", "cosplay armor", "cosplay prop", "cosplay props", "cosplay bracer", "cosplay mask",
    "bracer", "armor", "mask", "helmet", "pauldron", "chainmail", "costume", "prop", "props",
    "shield", "sword", "hammer", "weapon", "wig", "hair clip", "hair accessory", "headband",
    # decor / toys
    "fidget", "fidget toy", "fidget spinner", "toy", "ornament", "christmas ornament", "christmas",
    "dragon", "cat", "lamp", "lantern", "keychain", "bookshelf", "shelf sitter", "book nook",
    "figurine", "sculpture", "coaster", "coasters", "jewelry", "box", "puzzle box", "door knocker",
    "home decor", "decor", "vase", "planter", "medal", "medallion", "chain", "gift card",
    "bookend", "jester mask", "pauldron armor", "shoulder armor", "desk organizer",
}
_BUYER_RE = re.compile(
    r"\bgift|\bdecor\b|\bdesk\b|\boffice\b|\broom\b|\bparty\b|\bhalloween\b|\bstocking|\bbirthday\b|"
    r"\bwedding\b|\bcostume\b|\bconvention\b|\bwargaming\b|\btabletop gaming\b|\brpg\b|\bkids?\b|"
    r"\bteacher\b|\bbook lover\b|\bfor (?:him|her|dad|mom|gamers?)\b|\blarp\b|\bfaire\b|\bhousewarming\b|"
    r"\bcollector\b|\bnursery\b|\bclassroom\b|\bstress relief\b|\bmasquerade\b|\bcosplayer\b|\bdisplay\b",
    re.I,
)
WEAK_MODIFIERS: Set[str] = {
    "wearable", "theatrical", "decorative", "cool", "cute", "custom", "printable", "3d", "printed",
    "unique", "awesome", "beautiful", "fun", "handmade", "ornamental", "fancy", "amazing", "epic",
    "nice", "simple", "small", "big", "large", "mini", "great", "pretty", "stylish", "modern",
}
UNSPACED_COMPOUNDS: Dict[str, str] = {
    "printinplace": "print in place",
    "a1mini": "a1 mini",
    "nosupports": "no supports",
    "supportfree": "support free",
    "noams": "no ams",
    "fidgettoy": "fidget toy",
    "cosplayprop": "cosplay prop",
    "catarmor": "cat armor",
    "christmasornament": "christmas ornament",
    "tabletopterrain": "tabletop terrain",
    "homedecor": "home decor",
}
EXTERNAL_MARKETPLACES: Tuple[str, ...] = (
    "thingiverse", "printables", "myminifactory", "etsy", "patreon", "gumroad", "cgtrader", "thangs",
)

# Archetype pools for tag suggestion (never claims unproven features)
ARCHETYPE_POOLS: Dict[str, Dict[str, List[str]]] = {
    "grimdad": {
        "core": ["tabletop terrain", "scatter terrain", "wargaming terrain", "miniature bases"],
        "mid": ["28mm terrain", "32mm terrain", "grimdark terrain", "miniature scenery"],
        "buyer": ["wargaming", "tabletop gaming"],
    },
    "cosplay": {
        "core": ["cosplay", "cosplay armor", "cosplay prop"],
        "mid": ["fantasy cosplay", "larp armor", "renaissance faire"],
        "buyer": ["costume", "halloween costume", "convention"],
    },
    "fidget": {
        "core": ["fidget toy", "fidget spinner"],
        "mid": ["desk toy", "kinetic toy", "stress relief"],
        "buyer": ["desk gift", "stocking stuffer"],
    },
    "shelf": {
        "core": ["shelf sitter", "bookshelf"],
        "mid": ["book nook", "bookshelf decor", "cottagecore"],
        "buyer": ["book lover gift", "bookshelf decor"],
    },
    "holiday": {
        "core": ["christmas ornament", "christmas"],
        "mid": ["tree ornament", "filigree ornament"],
        "buyer": ["christmas gift", "stocking stuffer"],
    },
    "utility": {
        "core": ["desk organizer", "home decor"],
        "mid": ["cable management", "desk accessory"],
        "buyer": ["office gift", "desk gift"],
    },
}

_SCALE_RE = re.compile(
    r"\b\d{1,3}(?:\s?[-–/]\s?\d{1,3})?\s?mm\b|\bheroic\b|\b1[:/]\d{2,3}\b|\bscale\b|\bsizes?\b",
    re.I,
)
_INTERNAL_CODE_RE = re.compile(r"`|\bMW_\d|\bSCAD_\d|\b[A-Z]{2,4}_\d{2,3}\b")
_FILLER_LEAD: Set[str] = {"the", "a", "an", "ultimate", "epic", "awesome", "cool", "amazing", "best", "new", "my", "super"}
_WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9']*")


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

SEVERITY_DEDUCTION: Dict[str, int] = {"critical": 45, "major": 15, "minor": 4, "info": 0}


@dataclass
class SeoFinding:
    rule_id: str
    component: str  # title | tags | description | profile | collection
    severity: str  # critical | major | minor | info
    message: str
    evidence: str = ""
    remediation: str = ""
    hard_fail: bool = False
    deduction: int = 0


@dataclass
class ComponentScore:
    component: str
    score: int
    findings: List[SeoFinding] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)

    @property
    def hard_fails(self) -> List[SeoFinding]:
        return [f for f in self.findings if f.hard_fail]


@dataclass
class SeoAuditResult:
    package_name: str
    title: str
    score_0_100: int
    grade: str
    findings: List[SeoFinding]
    suggested_title: str
    suggested_tags: List[str]
    component_scores: Dict[str, int] = field(default_factory=dict)
    details: Dict[str, Any] = field(default_factory=dict)

    @property
    def hard_fails(self) -> List[SeoFinding]:
        return [f for f in self.findings if f.hard_fail]

    @property
    def rule_ids(self) -> Set[str]:
        return {f.rule_id for f in self.findings}

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["hard_fail_count"] = len(self.hard_fails)
        return d


def _grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def _mk(
    findings: List[SeoFinding],
    rule_id: str,
    component: str,
    severity: str,
    message: str,
    evidence: str = "",
    remediation: str = "",
    hard_fail: bool = False,
    deduction: Optional[int] = None,
) -> None:
    findings.append(
        SeoFinding(
            rule_id=rule_id,
            component=component,
            severity=severity,
            message=message,
            evidence=evidence,
            remediation=remediation,
            hard_fail=hard_fail,
            deduction=SEVERITY_DEDUCTION[severity] if deduction is None else int(deduction),
        )
    )


def _component(component: str, findings: List[SeoFinding], bonus: int = 0, details: Optional[Dict[str, Any]] = None) -> ComponentScore:
    score = 100 - sum(f.deduction for f in findings) + bonus
    score = max(0, min(100, score))
    if any(f.hard_fail for f in findings):
        score = min(score, 55)
    return ComponentScore(component=component, score=int(score), findings=findings, details=details or {})


# ---------------------------------------------------------------------------
# Token / text helpers
# ---------------------------------------------------------------------------


@lru_cache(maxsize=8192)
def _stem(word: str) -> str:
    w = word.lower().strip("'")
    if len(w) > 4 and w.endswith(("xes", "ches", "shes", "sses")):
        return w[:-2]
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is", "as")):
        return w[:-1]
    return w


def _split_camel(word: str) -> List[str]:
    return re.findall(r"[A-Z][a-z0-9]*|[a-z0-9]+", word)


def _title_tokens(title: str) -> List[Tuple[str, int]]:
    """(stem, char_start) for each word; hyphenated words split, camelCase kept whole."""
    out: List[Tuple[str, int]] = []
    for m in re.finditer(r"[A-Za-z0-9']+", title):
        out.append((_stem(m.group(0)), m.start()))
    return out


def _contains_token(text: str, token: str) -> bool:
    return _token_re(token.lower()).search(text.lower()) is not None


@lru_cache(maxsize=4096)
def _token_re(token: str) -> "re.Pattern[str]":
    return re.compile(rf"(?<![a-z0-9]){re.escape(token)}(?![a-z0-9])")


@lru_cache(maxsize=64)
def _redlist_re(redlist: Tuple[str, ...]) -> "re.Pattern[str]":
    toks = sorted({t.lower() for t in redlist if t}, key=len, reverse=True)
    return re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(t) for t in toks) + r")(?![a-z0-9])")


def find_ip_hits(text: str, redlist: Iterable[str]) -> List[str]:
    """Word-boundary red-list matcher (one precompiled alternation per red-list, longest-first)."""
    low = (text or "").lower()
    if not low:
        return []
    rx = _redlist_re(tuple(redlist) if not isinstance(redlist, tuple) else redlist)
    hits: Set[str] = set()
    pos = 0
    while True:
        m = rx.search(low, pos)
        if not m:
            break
        hits.add(m.group(1))
        pos = m.start() + 1  # overlapping scan so 'warhammer 40k' also reports 'warhammer'/'40k'
    return sorted(hits)


def find_nora_leaks(text: str) -> List[str]:
    if not text:
        return []
    low = text.lower()
    hits = set(find_ip_hits(low, COSPLAYDAD_FORBIDDEN_NORA_LEAKS))
    for pat in NORA_LEAK_PATTERNS:
        m = pat.search(text)
        if m:
            hits.add(m.group(0).lower())
    return sorted(hits)


def detect_hooks(text: str) -> List[str]:
    return [name for name, pat in FEATURE_HOOK_PATTERNS.items() if pat.search(text or "")]


def find_codenames(title: str) -> List[Tuple[str, int, str]]:
    """Return (word, char_start, kind) for invented codenames (known list + generic CamelCase)."""
    hits: Dict[int, Tuple[str, int, str]] = {}
    for m in _KNOWN_CODENAME_RE.finditer(title):
        hits[m.start()] = (m.group(1), m.start(), "known_codename")
    for m in _CAMEL_RE.finditer(title):
        w = m.group(1)
        if m.start() in hits:
            continue
        if w.lower() in CAMELCASE_ALLOWLIST or w.lower().rstrip("0123456789") in CAMELCASE_ALLOWLIST:
            continue
        hits[m.start()] = (w, m.start(), "camelcase_invented")
    return [hits[k] for k in sorted(hits)]


def find_academic(title: str) -> List[Tuple[str, int]]:
    return [(m.group(1), m.start()) for m in _ACADEMIC_RE.finditer(title)]


# Nouns too generic to count as "what the item is" when shielding a codename
WEAK_LEAD_NOUNS: Set[str] = {"kit", "tool", "light", "case", "set", "pack", "base", "stand", "holder"}


def first_searchable_noun(title: str, *, strong: bool = False) -> Optional[Tuple[str, int]]:
    for stem, pos in _title_tokens(title):
        if stem in SEARCHABLE_NOUNS and not (strong and stem in WEAK_LEAD_NOUNS):
            return stem, pos
    return None


def leading_hook_span(title: str) -> int:
    """Char length of feature-hook phrases that open the title (e.g. 'Print-in-Place ', 'No-AMS Single Color ')."""
    pos = 0
    t = title or ""
    progressed = True
    while progressed:
        progressed = False
        for pat in FEATURE_HOOK_PATTERNS.values():
            m = pat.match(t, pos)
            if m and m.end() > pos:
                pos = m.end()
                while pos < len(t) and t[pos] in " -,:":
                    pos += 1
                progressed = True
    return pos


def detect_is_grimdad(package_name: str = "", title: str = "", tags: Optional[Sequence[str]] = None) -> bool:
    if re.search(r"(?:^|[_\s])MW_5\d\d[A-Z]?(?:[_\s]|$)", package_name or "", re.I):
        return True
    if re.search(r"\|\s*grimdad\s*$", title or "", re.I):
        return True
    if tags and any(t.strip().lower() == "grimdad" for t in tags):
        return True
    return False


def detect_archetype(title: str, tags: Optional[Sequence[str]] = None, is_grimdad: bool = False) -> str:
    if is_grimdad:
        return "grimdad"
    blob = (title + " " + " ".join(tags or [])).lower()
    if re.search(r"fidget|spinner|passthrough|clicker|vortex", blob):
        return "fidget"
    if re.search(r"shelf|bookshelf|book nook|sitter|bookend", blob):
        return "shelf"
    if re.search(r"christmas|bauble|ornament|snowflake|halloween", blob):
        return "holiday"
    if re.search(r"cosplay|bracer|mask|pauldron|armor|armour|helmet|wig|hair|prop|chainmail|sword|hammer", blob):
        return "cosplay"
    return "utility"


# ---------------------------------------------------------------------------
# 1. Title Search-First Analyzer
# ---------------------------------------------------------------------------


def score_title(title: str, *, is_grimdad: bool = False, is_ip_safe_line: Optional[bool] = None) -> ComponentScore:
    t = (title or "").strip()
    ip_safe = is_grimdad if is_ip_safe_line is None else bool(is_ip_safe_line)
    f: List[SeoFinding] = []
    details: Dict[str, Any] = {"length": len(t)}

    if not t:
        _mk(f, "seo_title_missing", "title", "critical", "Title is empty", "", "Write a <=50-char search-first title.", hard_fail=True)
        return _component("title", f, details=details)

    # Hard length contract
    if len(t) > TITLE_MAX:
        _mk(f, "seo_title_length", "title", "critical", f"Title is {len(t)} chars (> {TITLE_MAX} MakerWorld cap; truncates in search)",
            t, "Cut to <=50 chars keeping the searchable noun first.", hard_fail=True)
    elif len(t) < 18:
        _mk(f, "seo_title_short", "title", "minor", f"Title is only {len(t)} chars; wasting exact-match search surface", t,
            "Add a second searchable phrase or feature hook (e.g. 'No Supports').")

    # Internal code leak
    if _INTERNAL_CODE_RE.search(t):
        _mk(f, "seo_title_internal_code", "title", "major", "Internal studio code / markdown leaked into public title",
            _INTERNAL_CODE_RE.search(t).group(0), "Strip `MW_xx` codes and backticks from the MakerWorld title.")

    # Front-loaded searchable noun
    noun = first_searchable_noun(t)
    details["first_noun"] = noun
    window = FRONT_NOUN_WINDOW + leading_hook_span(t)
    if noun is None or noun[1] >= window:
        _mk(f, "seo_title_no_front_noun", "title", "major",
            f"No real searchable object/category noun in the first {FRONT_NOUN_WINDOW} chars"
            + (f" (first noun '{noun[0]}' at char {noun[1]})" if noun else ""),
            t[:FRONT_NOUN_WINDOW], "Lead with what the item IS (e.g. 'Fidget Spinner', 'Cosplay Bracer').", deduction=18)

    # Invented codenames (only a STRONG noun before the codename shields it)
    strong = first_searchable_noun(t, strong=True)
    noun_pos = strong[1] if strong else 10**6
    for word, pos, kind in find_codenames(t):
        if pos < CODENAME_LEAD_WINDOW and pos < noun_pos:
            _mk(f, "seo_title_codename_lead", "title", "major",
                f"Invented codename '{word}' leads the title ahead of the searchable noun (nobody searches it)",
                word, "Move the codename out of the first 20 chars or drop it; lead with the object noun.", deduction=20)
        else:
            _mk(f, "seo_title_codename", "title", "minor", f"Invented codename '{word}' spends title characters", word,
                "Consider replacing the codename with a searchable descriptor.")
    # Academic lead words
    for word, pos in find_academic(t):
        if pos < CODENAME_LEAD_WINDOW and pos < noun_pos + 1:
            _mk(f, "seo_title_academic_lead", "title", "major",
                f"Obscure academic lead word '{word}' in the first 20 chars (zero search volume)", word,
                "Replace with plain buyer language (e.g. 'Sleeping', 'Spiral', 'Planetary').", deduction=15)
        elif pos < CODENAME_LEAD_WINDOW:
            _mk(f, "seo_title_academic", "title", "minor", f"Academic jargon '{word}' near the front", word,
                "Prefer plain buyer language.")

    # Filler lead / shouting
    first_word = (re.findall(r"[A-Za-z']+", t) or [""])[0].lower()
    if first_word in _FILLER_LEAD:
        _mk(f, "seo_title_filler_lead", "title", "minor", f"Filler lead word '{first_word}' wastes the most valuable slot",
            first_word, "Start with the object noun.")
    letters = [c for c in t if c.isalpha()]
    if (len(letters) >= 8 and sum(c.isupper() for c in letters) / len(letters) > 0.6) or "!!" in t:
        _mk(f, "seo_title_shouting", "title", "minor", "ALL-CAPS / repeated punctuation reads as spam", t,
            "Use Title Case without '!!'.")

    # GrimDad formula
    low = t.lower()
    if is_grimdad:
        if re.search(r"\|\s*grimdad\s*$", low):
            pass
        elif re.search(r"\bby\s+grimdad\b", low):
            _mk(f, "seo_grimdad_by_brand", "title", "major", "Uses forbidden 'by GrimDad' instead of '| GrimDad'", t,
                "End the title with ' | GrimDad'.", deduction=18)
        elif "grimdad" in low:
            _mk(f, "seo_grimdad_brand_last", "title", "major", "GrimDad brand must go LAST ('... | GrimDad')", t,
                "Move brand to the end: '[Searchable Words] [Scale] | GrimDad'.", deduction=18)
        else:
            _mk(f, "seo_grimdad_brand_missing", "title", "major", "GrimDad line title missing ' | GrimDad' suffix", t,
                "Append ' | GrimDad' (10 chars) after the searchable words + scale.", deduction=18)
        if not _SCALE_RE.search(t):
            _mk(f, "seo_grimdad_scale", "title", "major", "GrimDad title has no scale/size signal (28mm / 32mm / 15-170mm / sizes)",
                t, "Insert the scale before the brand, e.g. '28-32mm | GrimDad'.", deduction=10)

    # IP / DMCA safety
    if ip_safe:
        hits = find_ip_hits(t, TERRAIN_IP_REDLIST)
        if hits:
            _mk(f, "seo_ip_banned", "title", "critical", f"Banned trademark/IP token(s) in IP-safe title: {hits}", t,
                "Replace with generic IP-safe words (grimdark, gothic, sci-fi).", hard_fail=True)
    else:
        hits = find_ip_hits(t, BANNED_IP_TOKENS)
        if hits:
            _mk(f, "seo_title_ip_warn", "title", "major", f"Studio-banned IP token(s) in title: {hits}", t,
                "Remove red-listed franchise names from the title.")
    leaks = find_nora_leaks(t)
    if leaks:
        _mk(f, "seo_nora_leak", "title", "critical", f"VelvetCaliper/Nora firewall leak in title: {leaks}", t,
            "Remove every VelvetCaliper / Cults3D / VC_ reference.", hard_fail=True)

    # Feature hooks (bonus, never a penalty)
    hooks = detect_hooks(t)
    details["hooks"] = hooks
    bonus = 3 if hooks else 0
    if hooks:
        _mk(f, "seo_title_hook", "title", "info", f"High-CTR filter hook(s) present: {hooks}", ", ".join(hooks))
    return _component("title", f, bonus=bonus, details=details)


# ---------------------------------------------------------------------------
# Smart Suggested Rewrite
# ---------------------------------------------------------------------------

_SEP_SPLIT_RE = re.compile(r"\s+[-–—|:]\s+|\s*\|\s*")


def _clean_title(t: str) -> str:
    s = re.sub(r"\(\s*`?MW_[^)]*\)", "", t)
    s = s.replace("`", "")
    s = re.sub(r"\bMW_\w+\b", "", s)
    s = re.sub(r"!{2,}", "", s)
    s = re.sub(r"\s+", " ", s).strip(" -–—|:,")
    letters = [c for c in s if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.6 and len(letters) >= 8:
        s = " ".join(w if re.fullmatch(r"[A-Z0-9]{1,4}", w) and any(ch.isdigit() for ch in w) else w.capitalize() for w in s.split())
    return s


def _drop_front_junk(s: str) -> str:
    """Remove invented codenames / academic words positioned before the first searchable noun."""
    noun = first_searchable_noun(s)
    noun_pos = noun[1] if noun else len(s)
    spans: List[Tuple[int, int, str]] = []
    for word, pos, _kind in find_codenames(s):
        if pos < max(CODENAME_LEAD_WINDOW, noun_pos) and pos < noun_pos:
            spans.append((pos, pos + len(word), ""))
    for word, pos in find_academic(s):
        if pos <= noun_pos:
            spans.append((pos, pos + len(word), ACADEMIC_LEAD_WORDS.get(word.lower(), "")))
    for start, end, repl in sorted(spans, reverse=True):
        s = s[:start] + repl + s[end:]
    s = re.sub(r"\s+", " ", s).strip(" -–—|:,&")
    # Remove now-dangling leading separators / conjunctions
    s = re.sub(r"^(?:&|and|-|–|—)\s+", "", s, flags=re.I)
    return s


def _dedupe_words(s: str) -> str:
    """Drop only IMMEDIATELY repeated words created by edits ('Fidget Fidget'); keep phrase-level repeats
    like 'Book Dragon - Book Holder' because each is part of a distinct searchable phrase."""
    out: List[str] = []
    prev = ""
    for w in s.split(" "):
        key = _stem(re.sub(r"[^A-Za-z0-9]", "", w))
        if key and key == prev:
            continue
        if key:
            prev = key
        out.append(w)
    return re.sub(r"\s+", " ", " ".join(out)).strip()


def _fit(s: str, budget: int) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) <= budget:
        return s.strip(" -–—|:,&/")
    cut = s[:budget]
    if " " in cut and not s[budget:budget + 1].isspace():
        cut = cut.rsplit(" ", 1)[0]
    cut = re.sub(r"[\s\-–—|:,&/(]+$", "", cut)
    # drop unbalanced parenthesis
    if cut.count("(") > cut.count(")"):
        cut = cut[: cut.rfind("(")].rstrip(" -–—|:,&/")
    return cut


def _move_noun_phrase_front(s: str) -> str:
    noun = first_searchable_noun(s)
    if not noun or noun[1] < 18:
        return s
    segs = re.split(r"(\s+[-–—|:]\s+)", s)
    first = segs[0]
    if noun[1] >= len(first):
        # noun lives in a later segment: promote that segment
        acc = 0
        parts = [p for p in re.split(r"\s+[-–—|:]\s+", s) if p.strip()]
        for i, p in enumerate(parts):
            idx = s.find(p, acc)
            if idx <= noun[1] < idx + len(p):
                rest = parts[:i] + parts[i + 1 :]
                return " - ".join([p] + rest)
            acc = idx + len(p)
        return s
    np_text = first[noun[1]:].strip()
    head = first[: noun[1]].strip(" -–—|:,&")
    tail = "".join(segs[1:])
    out = np_text
    if head:
        out += " - " + head
    out += tail
    return re.sub(r"\s+", " ", out).strip()


def suggest_title_rewrite(
    title: str,
    *,
    is_grimdad: bool = False,
    tags: Optional[Sequence[str]] = None,
    description: Optional[str] = None,
    is_ip_safe_line: Optional[bool] = None,
) -> str:
    """Produce a clean <=50-char search-first rewrite (returns original if already optimal)."""
    original = (title or "").strip()
    base_score = score_title(original, is_grimdad=is_grimdad, is_ip_safe_line=is_ip_safe_line)
    s = _clean_title(original)
    suffix = ""
    if is_grimdad:
        s = re.sub(r"\s*\|?\s*\bby\s+grimdad\b", "", s, flags=re.I)
        s = re.sub(r"\s*\|\s*grimdad\b", "", s, flags=re.I)
        s = re.sub(r"\bgrimdad\b\s*[-–—|:]?\s*", "", s, flags=re.I)
        s = re.sub(r"\s+", " ", s).strip(" -–—|:,")
        suffix = " | GrimDad"
    # IP scrub on IP-safe lines
    ip_safe = is_grimdad if is_ip_safe_line is None else bool(is_ip_safe_line)
    redlist = TERRAIN_IP_REDLIST if ip_safe else BANNED_IP_TOKENS
    for tok in sorted(redlist, key=len, reverse=True):
        s = re.sub(rf"(?<![A-Za-z0-9]){re.escape(tok)}(?![A-Za-z0-9])", "", s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip(" -–—|:,&")
    s = _drop_front_junk(s)

    context = " ".join([original, " ".join(tags or []), description or ""])
    hooks_in_title = set(detect_hooks(s))
    extra_hooks = [h for h in detect_hooks(context) if h not in hooks_in_title and h in ("Print-in-Place", "No Supports", "No-AMS", "A1 Mini")]

    scale = ""
    if is_grimdad and not _SCALE_RE.search(s):
        m = re.search(r"\b(28\s?[-–/]\s?32\s?mm|28\s?mm|32\s?mm|\d{2,3}\s?[-–]\s?\d{2,3}\s?mm)\b", context, re.I)
        scale = re.sub(r"\s+", "", m.group(1)).replace("–", "-") if m else "28-32mm"

    variants: List[str] = []
    bases = [s, _move_noun_phrase_front(s)]
    budget = TITLE_MAX - len(suffix)
    for b in bases:
        core = _dedupe_words(b)
        if is_grimdad:
            core_body = _fit(core, budget - (len(scale) + 1 if scale else 0))
            cand = (core_body + (" " + scale if scale else "")).strip() + suffix
            variants.append(cand)
            if extra_hooks:
                hook = extra_hooks[0]
                room = budget - (len(scale) + 1 if scale else 0) - len(hook) - 1
                if room >= 12:
                    variants.append((_fit(core, room) + " " + hook + (" " + scale if scale else "")).strip() + suffix)
        else:
            variants.append(_fit(core, budget))
            for hook in extra_hooks[:2]:
                if len(core) + 3 + len(hook) <= budget:
                    variants.append(core + " - " + hook)
                else:
                    room = budget - 3 - len(hook)
                    if room >= 18:
                        variants.append(_fit(core, room) + " - " + hook)

    best = original
    best_key = (base_score.score if len(original) <= TITLE_MAX else -1, 1.0)
    for v in variants:
        v = re.sub(r"\s+", " ", v).strip()
        if not v or len(v) > TITLE_MAX or len(v) < 12:
            continue
        sc = score_title(v, is_grimdad=is_grimdad, is_ip_safe_line=is_ip_safe_line)
        if sc.hard_fails:
            continue
        key = (sc.score, difflib.SequenceMatcher(None, original.lower(), v.lower()).ratio())
        if key > best_key:
            best, best_key = v, key
    if len(best) > TITLE_MAX:  # never return an over-length title
        best = _fit(best, TITLE_MAX)
    return best


# ---------------------------------------------------------------------------
# 2. 10-Tag Slot Rubric Analyzer
# ---------------------------------------------------------------------------


def normalize_tag(tag: str) -> str:
    t = re.sub(r"[#`\"]", "", tag or "").strip().lower()
    t = re.sub(r"[_\s]+", " ", t)
    return t


@lru_cache(maxsize=8192)
def _tag_tokens(tag: str) -> Tuple[str, ...]:
    return tuple(_stem(w) for w in re.findall(r"[a-z0-9&]+", tag))


_CORE_TOKEN_KEYS: Set[str] = {" ".join(_tag_tokens(c)) for c in CORE_TAGS}


@lru_cache(maxsize=4096)
def _classify_cached(t: str) -> Tuple[str, Tuple[str, ...], bool]:
    spaced = UNSPACED_COMPOUNDS.get(t, t)
    credits: List[str] = []
    if spaced in BRAND_TAGS:
        return "brand", ("brand",), t != spaced
    if spaced in WASTE_TAGS:
        return "waste", (), t != spaced
    if spaced in FEATURE_FILTER_TAGS:
        credits.append("feature_filter")
    if spaced in CORE_TAGS or " ".join(_tag_tokens(spaced)) in _CORE_TOKEN_KEYS:
        credits.append("core")
    if _BUYER_RE.search(spaced):
        credits.append("buyer_intent")
    if not credits:
        credits.append("mid_tier_niche")
    elif credits == ["buyer_intent"] and len(spaced.split()) >= 2:
        credits.append("mid_tier_niche")
    return credits[0], tuple(credits[:2]), t != spaced


def classify_tag(tag: str) -> Dict[str, Any]:
    """Return primary slot + credit set for a normalized tag."""
    t = normalize_tag(tag)
    primary, credits, compound = _classify_cached(t)
    return {"tag": t, "primary": primary, "credits": list(credits), "compound": compound}


def find_near_duplicates(tags: Sequence[str]) -> List[List[str]]:
    """Cluster stem-redundant / order-swapped / weak-modifier-synonym tags."""
    norm = [UNSPACED_COMPOUNDS.get(normalize_tag(t), normalize_tag(t)) for t in tags]
    toks = [_tag_tokens(t) for t in norm]
    n = len(norm)
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int) -> None:
        parent[find(i)] = find(j)

    for i in range(n):
        for j in range(i + 1, n):
            a, b = toks[i], toks[j]
            if not a or not b:
                continue
            sa, sb = set(a), set(b)
            if norm[i] in BRAND_TAGS or norm[j] in BRAND_TAGS:
                continue
            if sorted(a) == sorted(b):
                union(i, j)
                continue
            if sa < sb or sb < sa:
                small = sa if len(sa) < len(sb) else sb
                # A bare scale/number tag is not a stem duplicate
                if not all(re.fullmatch(r"\d+mm|\d+", x) for x in small):
                    union(i, j)
                continue
            if len(a) == 2 and len(b) == 2 and a[-1] == b[-1] and a[0] in WEAK_MODIFIERS and b[0] in WEAK_MODIFIERS:
                union(i, j)
                continue
            if len(a) == 2 and len(b) == 2 and a[-1] == b[-1] and (a[0] in WEAK_MODIFIERS) != (b[0] in WEAK_MODIFIERS):
                # one weak modifier + strong modifier: weak one is redundant against the head
                weak = a if a[0] in WEAK_MODIFIERS else b
                if weak[0] in {"wearable", "theatrical", "decorative", "custom", "printable", "printed", "3d"}:
                    union(i, j)
    clusters: Dict[int, List[str]] = {}
    for i in range(n):
        clusters.setdefault(find(i), []).append(tags[i])
    return [c for c in clusters.values() if len(c) > 1]


def score_tags(
    tags: Optional[Sequence[str]],
    *,
    title: str = "",
    is_grimdad: bool = False,
    is_ip_safe_line: Optional[bool] = None,
) -> ComponentScore:
    f: List[SeoFinding] = []
    if tags is None:
        _mk(f, "seo_tags_unknown", "tags", "info", "Tags not provided; tag rubric skipped")
        return ComponentScore("tags", 0, f, {"skipped": True})
    raw = [t for t in (str(x).strip() for x in tags) if t]
    ip_safe = is_grimdad if is_ip_safe_line is None else bool(is_ip_safe_line)
    n = len(raw)
    details: Dict[str, Any] = {"count": n}

    if n > 10:
        _mk(f, "seo_tags_count", "tags", "critical", f"{n} tags exceeds MakerWorld's hard 10-tag cap", ", ".join(raw),
            "Trim to the best 10 (drop waste + near-duplicates first).", hard_fail=True)
    elif n < 8:
        _mk(f, "seo_tags_count", "tags", "critical", f"Only {n} tags (< 8): leaving search slots empty", ", ".join(raw),
            "Fill all 10 tag slots using the 5-slot rubric.", hard_fail=True)
    elif n < 10:
        _mk(f, "seo_tags_unused_slots", "tags", "minor", f"{n}/10 tags: {10 - n} free exact-match slot(s) unused", ", ".join(raw),
            "Fill the remaining slots with mid-tier niche or buyer-intent phrases.", deduction=4 * (10 - n))

    low = [normalize_tag(t) for t in raw]
    exact_dups = sorted({t for t in low if low.count(t) > 1})
    if exact_dups:
        _mk(f, "seo_tags_exact_duplicate", "tags", "major", f"Exact duplicate tags: {exact_dups}", ", ".join(exact_dups),
            "Remove duplicates.")

    classes = [classify_tag(t) for t in raw]
    details["classes"] = {c["tag"]: c["credits"] or [c["primary"]] for c in classes}
    waste = [c["tag"] for c in classes if c["primary"] == "waste"]
    if waste:
        _mk(f, "seo_tags_waste", "tags", "major", f"Ultra-generic waste tag(s) burn slots: {waste}", ", ".join(waste),
            "Replace with specific niche or buyer-intent phrases.", deduction=min(30, 7 * len(waste)))
    compounds = [c["tag"] for c in classes if c["compound"]]
    if compounds:
        _mk(f, "seo_tags_unspaced_compound", "tags", "minor",
            f"Un-spaced compound tag(s) miss exact-match phrase search: {compounds}", ", ".join(compounds),
            "Use spaced phrases: " + ", ".join(UNSPACED_COMPOUNDS[c] for c in compounds), deduction=2 * len(compounds))

    clusters = find_near_duplicates([t for t in raw if normalize_tag(t) not in exact_dups])
    if clusters:
        wasted = sum(len(c) - 1 for c in clusters)
        _mk(f, "seo_tags_near_duplicate", "tags", "major",
            f"Near-duplicate / stem-redundant tag clusters waste {wasted} slot(s): {clusters}",
            "; ".join(" + ".join(c) for c in clusters), "Keep the strongest phrase per cluster; reuse slots for new phrases.",
            deduction=min(30, 6 * wasted))

    # Head-noun saturation (diversity)
    heads: Dict[str, int] = {}
    for t in low:
        tk = _tag_tokens(UNSPACED_COMPOUNDS.get(t, t))
        if len(tk) >= 2:
            heads[tk[-1]] = heads.get(tk[-1], 0) + 1
    sat = {h: c for h, c in heads.items() if c >= 6}
    if sat:
        _mk(f, "seo_tags_head_saturation", "tags", "minor", f"Head-noun saturation {sat}: low phrase diversity", str(sat),
            "Swap 1-2 of the saturated phrases for buyer-intent or feature tags.", deduction=3)

    # 5-slot rubric coverage
    cov = {"core": 0, "mid_tier_niche": 0, "feature_filter": 0, "buyer_intent": 0, "brand": 0}
    for c in classes:
        for cr in c["credits"]:
            cov[cr] = cov.get(cr, 0) + 1
    details["slot_coverage"] = cov
    archetype = detect_archetype(title, raw, is_grimdad)
    brand_expected = "grimdad" if is_grimdad else ("embercore" if "embercore" in title.lower() else None)
    if cov["core"] < 2:
        _mk(f, "seo_tags_slot_core", "tags", "major", f"Core slot {cov['core']}/2: missing high-volume head terms", "",
            "Add 2 head terms buyers search (e.g. " + ", ".join(ARCHETYPE_POOLS[archetype]["core"][:2]) + ").",
            deduction=8 * (2 - cov["core"]))
    if cov["mid_tier_niche"] < 2:
        _mk(f, "seo_tags_slot_mid", "tags", "minor", f"Mid-tier niche slot {cov['mid_tier_niche']}/2", "",
            "Add 2 specific long-tail phrases.", deduction=4 * (2 - cov["mid_tier_niche"]))
    if cov["feature_filter"] < 1:
        _mk(f, "seo_tags_slot_feature", "tags", "major", "Feature-filter slot 0/1 (no supports / print in place / a1 mini / no ams)",
            "", "Add one truthful feature filter tag.", deduction=8)
    if cov["buyer_intent"] < 1:
        _mk(f, "seo_tags_slot_buyer", "tags", "minor", "Buyer-intent slot 0/1 (gift / decor / costume / wargaming)", "",
            "Add one buyer-intent phrase.", deduction=6)
    brand_tags = [c["tag"] for c in classes if c["primary"] == "brand"]
    if len(brand_tags) > 1:
        _mk(f, "seo_tags_brand_multi", "tags", "major", f"{len(brand_tags)} brand tags waste slots: {brand_tags}", ", ".join(brand_tags),
            "Keep exactly one brand tag (grimdad / embercore).", deduction=6 * (len(brand_tags) - 1))
    if brand_expected == "embercore" and "embercore" not in low:
        _mk(f, "seo_tags_brand_missing", "tags", "minor", "EmberCore listing missing 'embercore' brand tag", "",
            "Add 'embercore' as the single brand tag.", deduction=4)

    # GrimDad hard contract
    if is_grimdad and "grimdad" not in low:
        _mk(f, "seo_tags_grimdad_missing", "tags", "critical", "GrimDad/MW_5XX listing missing required 'grimdad' tag", ", ".join(raw),
            "Replace the weakest tag (never a category/scale tag) with 'grimdad'.", hard_fail=True)

    # IP + Nora
    joined = " , ".join(raw)
    if ip_safe:
        ip_hits = sorted({h for t in raw for h in find_ip_hits(t, TERRAIN_IP_REDLIST)})
        if ip_hits:
            _mk(f, "seo_tags_ip", "tags", "critical", f"Banned IP token(s) in tags on IP-safe line: {ip_hits}", joined,
                "Remove trademarked terms from tags.", hard_fail=True)
    else:
        ip_hits = sorted({h for t in raw for h in find_ip_hits(t, BANNED_IP_TOKENS)})
        if ip_hits:
            _mk(f, "seo_tags_ip_warn", "tags", "major", f"Studio-banned IP token(s) in tags: {ip_hits}", joined,
                "Remove red-listed franchise tags.")
    leaks = find_nora_leaks(joined)
    if leaks:
        _mk(f, "seo_nora_leak", "tags", "critical", f"VelvetCaliper/Nora firewall leak in tags: {leaks}", joined,
            "Remove every VelvetCaliper / Cults3D / VC_ reference.", hard_fail=True)
    return _component("tags", f, details=details)


def suggest_tags(
    tags: Optional[Sequence[str]],
    *,
    title: str,
    is_grimdad: bool = False,
    description: Optional[str] = None,
    has_a1_mini_profile: Optional[bool] = None,
    is_ip_safe_line: Optional[bool] = None,
) -> List[str]:
    """Return an optimized 10-tag list (only truthful feature tags evidenced by title/description/profile)."""
    raw = [normalize_tag(t) for t in (tags or []) if str(t).strip()]
    ip_safe = is_grimdad if is_ip_safe_line is None else bool(is_ip_safe_line)
    redlist = TERRAIN_IP_REDLIST if ip_safe else BANNED_IP_TOKENS
    keep: List[str] = []
    for t in raw:
        t2 = UNSPACED_COMPOUNDS.get(t, t)
        if t2 in WASTE_TAGS or find_ip_hits(t2, redlist) or find_nora_leaks(t2):
            continue
        if t2 in BRAND_TAGS and t2 not in ("grimdad", "embercore"):
            continue
        if t2 in keep:
            continue
        keep.append(t2)
    # collapse near-duplicate clusters to the longest (most specific) phrase
    for cl in find_near_duplicates(keep):
        best = max(cl, key=lambda x: (len(x.split()), len(x)))
        for t in cl:
            if t != best and t in keep:
                keep.remove(t)
    # brand
    brands = [t for t in keep if t in BRAND_TAGS]
    want_brand = "grimdad" if is_grimdad else ("embercore" if "embercore" in title.lower() else None)
    for b in brands:
        if b != want_brand:
            keep.remove(b)
    archetype = detect_archetype(title, raw, is_grimdad)
    pool = ARCHETYPE_POOLS[archetype]
    context = " ".join([title, description or ""])
    feature_cands = [HOOK_TO_TAG[h] for h in detect_hooks(context) if h in HOOK_TO_TAG]
    if has_a1_mini_profile:
        feature_cands.append("a1 mini")

    def cov() -> Dict[str, int]:
        c = {"core": 0, "mid_tier_niche": 0, "feature_filter": 0, "buyer_intent": 0, "brand": 0}
        for t in keep:
            for cr in classify_tag(t)["credits"]:
                c[cr] += 1
        return c

    def try_add(cands: Iterable[str]) -> None:
        for cnd in cands:
            if cnd in keep:
                continue
            trial = keep + [cnd]
            if find_near_duplicates(trial) and any(cnd in cl for cl in find_near_duplicates(trial)):
                continue
            keep.append(cnd)
            return

    reserve = 1 if want_brand and want_brand not in keep else 0
    c = cov()
    if c["feature_filter"] < 1 and feature_cands and len(keep) < 10 - reserve:
        try_add(feature_cands)
    c = cov()
    for _ in range(max(0, 2 - c["core"])):
        if len(keep) < 10 - reserve:
            try_add(pool["core"])
    c = cov()
    if c["buyer_intent"] < 1 and len(keep) < 10 - reserve:
        try_add(pool["buyer"])
    # title-derived niche bigrams
    words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'-]+", title) if w.lower() not in _FILLER_LEAD]
    bigrams = [f"{a} {b}" for a, b in zip(words, words[1:]) if _stem(b) in SEARCHABLE_NOUNS and a not in {"and", "&", "with", "for", "the", "of", "in"} and b != "grimdad"]
    while len(keep) < 10 - reserve:
        before = len(keep)
        try_add([bg for bg in bigrams if not find_ip_hits(bg, redlist)] + pool["mid"] + pool["core"] + pool["buyer"])
        if len(keep) == before:
            break
    if want_brand and want_brand not in keep:
        if len(keep) >= 10:
            keep = keep[:9]
        keep.append(want_brand)
    if len(keep) > 10:
        protected = {want_brand} if want_brand else set()
        # drop lowest value (mid-only) tags first
        mids = [t for t in keep if classify_tag(t)["credits"] == ["mid_tier_niche"] and t not in protected]
        while len(keep) > 10 and mids:
            keep.remove(mids.pop())
        keep = keep[:10]
    return keep


# ---------------------------------------------------------------------------
# 3. Description / Profile / Collection analyzers
# ---------------------------------------------------------------------------


def _strip_md(text: str) -> str:
    t = re.sub(r"`([^`]*)`", r"\1", text or "")
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    t = re.sub(r"^#+\s*", "", t, flags=re.M)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def score_description(
    description: Optional[str],
    *,
    title: str = "",
    is_grimdad: bool = False,
    is_ip_safe_line: Optional[bool] = None,
) -> ComponentScore:
    f: List[SeoFinding] = []
    if description is None:
        _mk(f, "seo_desc_unknown", "description", "info", "Description not provided; description checks skipped")
        return ComponentScore("description", 0, f, {"skipped": True})
    ip_safe = is_grimdad if is_ip_safe_line is None else bool(is_ip_safe_line)
    text = _strip_md(description)
    head = text[:DESC_HOOK_WINDOW]
    head_low = head.lower()
    details: Dict[str, Any] = {"length": len(text)}
    if len(text) < 40:
        _mk(f, "seo_desc_missing", "description", "major", f"Description is {len(text)} chars: no search hook", text,
            "Write a first paragraph naming the object, its key feature and printer fit.", deduction=25)
    else:
        title_nouns = {s for s, _ in _title_tokens(title) if s in SEARCHABLE_NOUNS}
        head_nouns = {s for s, _ in _title_tokens(head) if s in SEARCHABLE_NOUNS}
        if (title_nouns and not (title_nouns & head_nouns)) or (not title_nouns and not head_nouns):
            _mk(f, "seo_desc_hook", "description", "major",
                f"First {DESC_HOOK_WINDOW} chars never name the searchable object ({sorted(title_nouns)[:4]})", head[:120],
                "Open with the exact object noun + main hook in the first sentence.", deduction=15)
        spec = detect_hooks(head) or re.search(r"\b\d+(?:\.\d+)?\s?(?:mm|g|h|hours?|min|plates?|pieces?|pcs|parts?)\b", head_low)
        if not spec:
            _mk(f, "seo_desc_no_spec", "description", "minor", "First 250 chars carry no feature hook or concrete spec", head[:120],
                "Add one concrete hook (No Supports, A1 Mini plate, print time, piece count).", deduction=5)
        if re.match(r"^(?:welcome|hello|hi|hey)\b", head_low):
            _mk(f, "seo_desc_filler_open", "description", "minor", "Description opens with greeting filler", head[:60],
                "Lead with the object + hook instead of a greeting.")
    if is_grimdad and "grimdad" not in head_low:
        _mk(f, "seo_desc_grimdad_boilerplate", "description", "minor", "GrimDad boilerplate first line missing", head[:80],
            "Open with: 'GrimDad is the tabletop line from CosplayDad3D: ...'", deduction=5)
    # IP / Nora / personal name / external marketplaces
    low = (description or "").lower()
    if ip_safe:
        hard = find_ip_hits(low, BANNED_IP_TOKENS)
        soft = [h for h in find_ip_hits(low, TERRAIN_IP_REDLIST) if h not in hard]
        if hard:
            _mk(f, "seo_desc_ip", "description", "critical", f"Banned IP token(s) in IP-safe description: {hard}", ", ".join(hard),
                "Remove trademarked names.", hard_fail=True)
        if soft:
            _mk(f, "seo_desc_ip_redlist", "description", "major", f"Terrain red-list token(s) in description: {soft}", ", ".join(soft),
                "Swap for generic grimdark wording.")
    leaks = find_nora_leaks(description or "")
    if leaks:
        _mk(f, "seo_nora_leak", "description", "critical", f"VelvetCaliper/Nora firewall leak in description: {leaks}", ", ".join(leaks),
            "Remove every VelvetCaliper / Cults3D / VC_ reference.", hard_fail=True)
    if re.search(r"(?<![a-z])kevin(?![a-z])", low):
        _mk(f, "seo_desc_personal_name", "description", "major", "Personal first name in public copy (use @CosplayDad3D only)", "kevin",
            "Replace with 'CosplayDad3D' / 'I'.")
    ext = [m for m in EXTERNAL_MARKETPLACES if m in low]
    if ext:
        _mk(f, "seo_collection_external", "collection", "major", f"External marketplace link(s) in MakerWorld copy: {ext}", ", ".join(ext),
            "Remove off-platform marketplace links; cross-link MakerWorld collections instead.")
    return _component("description", f, details=details)


def score_profile_and_collection(
    *,
    description: Optional[str],
    is_grimdad: bool,
    has_a1_mini_profile: Optional[bool],
) -> ComponentScore:
    f: List[SeoFinding] = []
    details: Dict[str, Any] = {}
    if has_a1_mini_profile is False:
        _mk(f, "seo_profile_a1_mini", "profile", "major", "No A1 Mini .3mf profile: invisible in MakerWorld's A1 Mini printer filter",
            "", "Add a scaled/split A1 Mini (180 mm) plate profile if the parts fit.", deduction=35)
    elif has_a1_mini_profile is None:
        _mk(f, "seo_profile_unknown", "profile", "info", "A1 Mini profile presence unknown")
    if description is not None:
        low = description.lower()
        if is_grimdad and GRIMDAD_COLLECTION_URL not in low and "grimdad tabletop" not in low:
            _mk(f, "seo_collection_link", "collection", "major", "GrimDad listing missing GrimDad Tabletop collection cross-link", "",
                f"Footer: link {GRIMDAD_COLLECTION_URL}", deduction=30)
        mw_links = re.findall(r"https?://makerworld\.com/[^\s)\]]+", description)
        details["makerworld_links"] = len(mw_links)
        bad = [u for u in mw_links if re.search(r"velvet|cults", u, re.I)]
        if bad:
            _mk(f, "seo_nora_leak", "collection", "critical", f"Cross-link to firewalled account: {bad}", ", ".join(bad),
                "Remove.", hard_fail=True)
    return _component("profile", f, details=details)


# ---------------------------------------------------------------------------
# 4. Listing-level orchestrator
# ---------------------------------------------------------------------------

COMPONENT_WEIGHTS: Dict[str, float] = {"title": 0.45, "tags": 0.30, "description": 0.15, "profile": 0.10}


def score_listing_seo(
    title: str,
    tags: Optional[Sequence[str]] = None,
    description: Optional[str] = None,
    *,
    is_grimdad: Optional[bool] = None,
    has_a1_mini_profile: Optional[bool] = None,
    is_ip_safe_line: Optional[bool] = None,
    package_name: str = "",
) -> SeoAuditResult:
    grim = detect_is_grimdad(package_name, title, tags) if is_grimdad is None else bool(is_grimdad)
    t_sc = score_title(title, is_grimdad=grim, is_ip_safe_line=is_ip_safe_line)
    g_sc = score_tags(tags, title=title, is_grimdad=grim, is_ip_safe_line=is_ip_safe_line)
    d_sc = score_description(description, title=title, is_grimdad=grim, is_ip_safe_line=is_ip_safe_line)
    p_sc = score_profile_and_collection(description=description, is_grimdad=grim, has_a1_mini_profile=has_a1_mini_profile)

    comps = {"title": t_sc, "tags": g_sc, "description": d_sc, "profile": p_sc}
    active = {k: v for k, v in comps.items() if not v.details.get("skipped")}
    if has_a1_mini_profile is None and description is None:
        active.pop("profile", None)
    wsum = sum(COMPONENT_WEIGHTS[k] for k in active) or 1.0
    overall = sum(COMPONENT_WEIGHTS[k] * v.score for k, v in active.items()) / wsum
    findings = [fd for v in comps.values() for fd in v.findings]
    if any(fd.hard_fail for fd in findings):
        overall = min(overall, 59.0)
    score = int(round(overall))

    sugg_title = title
    if t_sc.score < 88 or t_sc.hard_fails:
        sugg_title = suggest_title_rewrite(title, is_grimdad=grim, tags=tags, description=description, is_ip_safe_line=is_ip_safe_line)
    sugg_tags = list(tags or [])
    if tags is not None and (g_sc.score < 90 or g_sc.hard_fails):
        sugg_tags = suggest_tags(tags, title=sugg_title, is_grimdad=grim, description=description,
                                 has_a1_mini_profile=has_a1_mini_profile, is_ip_safe_line=is_ip_safe_line)
    return SeoAuditResult(
        package_name=package_name,
        title=title,
        score_0_100=score,
        grade=_grade(score),
        findings=findings,
        suggested_title=sugg_title,
        suggested_tags=sugg_tags,
        component_scores={k: v.score for k, v in comps.items() if k in active},
        details={
            "is_grimdad": grim,
            "title": t_sc.details,
            "tags": g_sc.details,
            "description": d_sc.details,
            "archetype": detect_archetype(title, tags, grim),
        },
    )


def _cli() -> int:  # pragma: no cover - convenience
    import argparse
    import json

    ap = argparse.ArgumentParser(description="MakerWorld Search-First SEO scorer")
    ap.add_argument("title")
    ap.add_argument("--tags", default=None, help="comma-separated tags")
    ap.add_argument("--desc", default=None)
    ap.add_argument("--grimdad", action="store_true")
    ap.add_argument("--a1mini", choices=["yes", "no"], default=None)
    a = ap.parse_args()
    tags = [t.strip() for t in a.tags.split(",")] if a.tags is not None else None
    res = score_listing_seo(a.title, tags, a.desc, is_grimdad=a.grimdad or None,
                            has_a1_mini_profile=None if a.a1mini is None else a.a1mini == "yes")
    print(json.dumps(res.to_dict(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(_cli())
