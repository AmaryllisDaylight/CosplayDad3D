"""
GrimDad 375+-Token Mini IP Firewall, Tier T/D QA Gate & Provenance Logger
=========================================================================
Foundational GrimDad tabletop IP safety, Tier-T vs Tier-D acceptance QA, and
clean-room provenance logging engine designed for Wave-B graduation into:
  - `cosplaydad/publishing/ip_and_seo.py`
  - `cosplaydad/publishing/audit_rules_v2.py`

Studio Standing Rules Enforced (Kevin Locked 2026-12-28):
  - ZERO third-party game names anywhere (GW, Warhammer, 40k, OPR, Trench Crusade,
    MORK BORG / MÖRK BORG, D&D, Space Marine, WotC Product Identity, etc.).
  - MakerWorld free only, **Exclusive = OFF** always.
  - **VelvetCaliper / Nora strictly firewalled** (zero `velvetcaliper` / `cults3d` /
    `MW_100`–`MW_117` bleed in any public CosplayDad3D or GrimDad package).
  - Title format: `[Searchable Words] [Scale] | GrimDad` (`<= 50` chars), exact `10`
    tags including `grimdad`, zero brand-waste tags.
  - Tier T (`Supportless`) vs Tier D (`FDM`/`0.2mm`) QA gate:
      * Tier D forbids `Supportless` in title/tags, requires `<= 5.0 min` support
        removal, `0` front/face/hand/sigil scars, `0` feature breakage, `printer_tested`,
        on-bed photo with supports attached, VST-01 silhouette clearance, and
        valid before/after SHA-256 provenance hashes.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union

from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS

# ---------------------------------------------------------------------------
# Constants & Canonical Spec Location
# ---------------------------------------------------------------------------

BUNDLED_SPEC_PATH = Path(__file__).resolve().parent / "data" / "grimdad_mini_ip_firewall_spec_v1_2.json"
DEFAULT_CONTEXT_WINDOW_WORDS: int = 4

GRIMDAD_COLLECTION_URL = "https://makerworld.com/en/collections/45271324-grimdad-tabletop"

VELVETCALIPER_FORBIDDEN_TOKENS: Tuple[str, ...] = (
    "velvetcaliper",
    "velvet caliper",
    "cults3d",
    "cults 3d",
    "nora",
)
VELVETCALIPER_MW_RANGE_RE = re.compile(r"\bmw[_\s-]?1(?:0\d|1[0-7])(?:[a-z_]|$)", re.I)

BRAND_WASTE_TAGS: Set[str] = {
    "cosplaydad3d",
    "cosplaydad",
    "bambulab",
    "bambu",
    "makerworld",
}

FORBIDDEN_FILENAME_WORDS: Set[str] = {"proxy", "proxies", "counts", "alt"}

VALID_FACTION_CODES: Set[str] = {"LMP", "RWK", "BWC", "MRB", "FAM", "GEN"}
VALID_SUPPORT_METHODS: Set[str] = {
    "tilted_tree",
    "painted_tree_3mf",
    "split_kit",
    "presupported_fdm",
    "hybrid",
}
TIER_D_FORBIDDEN_TITLE_WORDS_RE = re.compile(
    r"\b(?:supportless|support[\s-]?free|no[\s-]?supports?)\b", re.I
)
TIER_D_REQUIRED_TITLE_WORDS_RE = re.compile(r"\b(?:fdm|0\.2\s*mm)\b", re.I)
TIER_T_EXPECTED_TITLE_WORDS_RE = re.compile(r"\b(?:supportless|support[\s-]?free)\b", re.I)
STL_FILENAME_RE = re.compile(
    r"^GD_(LMP|RWK|BWC|MRB|FAM|GEN)_[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*_(25|28|32|40|50|60|75|100)mm(?:_v\d+)?\.stl$"
)
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")

# Homoglyph map (Cyrillic / Greek lookalikes -> ASCII Latin) to defeat confusable evasions
_HOMOGLYPH_TABLE = str.maketrans(
    {
        "\u0430": "a", "\u0410": "A",  # Cyrillic a
        "\u0435": "e", "\u0415": "E",  # Cyrillic e
        "\u043e": "o", "\u041e": "O",  # Cyrillic o
        "\u0440": "p", "\u0420": "P",  # Cyrillic p
        "\u0441": "c", "\u0421": "C",  # Cyrillic c
        "\u0445": "x", "\u0425": "X",  # Cyrillic x
        "\u0443": "y", "\u0423": "Y",  # Cyrillic y
        "\u043a": "k", "\u041a": "K",  # Cyrillic k
        "\u0456": "i", "\u0406": "I",  # Cyrillic i
        "\u0455": "s", "\u0405": "S",  # Cyrillic s
        "\u043c": "m", "\u041c": "M",  # Cyrillic m
        "\u0442": "t", "\u0422": "T",  # Cyrillic t
        "\u043d": "h", "\u041d": "H",  # Cyrillic h
        "\u0432": "b", "\u0412": "B",  # Cyrillic b
        "\u03b1": "a", "\u0391": "A",  # Greek alpha
        "\u03bf": "o", "\u039f": "O",  # Greek omicron
        "\u03b5": "e", "\u0395": "E",  # Greek epsilon
        "\u03c1": "p", "\u03a1": "P",  # Greek rho
        "\u03ba": "k", "\u039a": "K",  # Greek kappa
        "\u03c4": "t", "\u03a4": "T",  # Greek tau
    }
)
_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff\u00ad]")
_APOSTROPHE_RE = re.compile(r"['\u2019\u2018`]")
_CAMEL_LOWER_UPPER_RE = re.compile(r"([a-z])([A-Z])")
_CAMEL_ACRONYM_WORD_RE = re.compile(r"([A-Z]+)([A-Z][a-z])")
_SEP_RUN_RE = re.compile(r"[-_./|+:,;()\[\]{}?!*\"~\\]+")
_WHITESPACE_RE = re.compile(r"\s+")

# Measurement/hardware tokens exempt from leetspeak conversion (never distort `32mm`, `P2S`, `A1M`, `MW_501`, `S07`, `0.2mm`)
_LEET_SAFE_EXEMPT_RE = re.compile(
    r"^(?:"
    r"\d+(?:\.\d+)?(?:mm|cm|m|g|kg|h|s|min|hr|pc|pcs|x|k|deg|px|w|v\d+)"
    r"|mw_?\d+[a-z]*"
    r"|s\d{1,3}"
    r"|v\d+(?:\.\d+)?"
    r"|x\d+"
    r"|p[12][sp]"
    r"|x1[ce]?"
    r"|a1m?"
    r"|h2[dsc]"
    r"|e\d"
    r"|0\d[a-z]?"
    r"|\d+x\d+(?:mm)?"
    r"|\d+h\d+m"
    r"|\d+pc"
    r"|\d+mm"
    r")$",
    re.I,
)

# High-specificity unmistakable trademark stems eligible for lowercase compound-embedded detection
# (e.g. `megachainsword`, `warhammerboss`, `spacemarineguy`, `tyranidhunter`, `morkborgskull`)
COMPOUND_EMBEDDED_BLOCK_STEMS: Tuple[str, ...] = (
    "warhammer",
    "warhammer40k",
    "wh40k",
    "spacemarine",
    "gamesworkshop",
    "astartes",
    "tyranid",
    "necron",
    "aeldari",
    "drukhari",
    "custodes",
    "mechanicus",
    "sororitas",
    "militarum",
    "genestealer",
    "hormagaunt",
    "termagant",
    "zoanthrope",
    "gorkamorka",
    "necromunda",
    "mordheim",
    "skitarii",
    "chainsword",
    "bolter",
    "boltgun",
    "lasgun",
    "meltagun",
    "killteam",
    "forgeworld",
    "trenchcrusade",
    "morkborg",
    "onepagerules",
    "grimdarkfuture",
    "deathkorps",
    "beholder",
    "mindflayer",
    "illithid",
    "displacerbeast",
    "githyanki",
    "githzerai",
    "umberhulk",
    "ageofsigmar",
    "horusheresy",
    "stormcast",
    "primaris",
    "intercessor",
    "hellblaster",
    "baneblade",
    "thunderhawk",
    "dreadfleet",
    "eisenhorn",
    "guilliman",
    "mortarion",
    "sanguinius",
    "perturabo",
    "nurgle",
    "khorne",
    "tzeentch",
    "slaanesh",
    "skaven",
    "bloodthirster",
    "daemonette",
    "wraithlord",
    "wraithguard",
    "velvetcaliper",
    "cults3d",
)

# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------


@dataclass
class FirewallHit:
    severity: str  # "BLOCK" | "REVIEW"
    rule_type: str  # "BLOCK_TOKEN" | "CONTEXT_RULE" | "RISKY_COMPOUND" | "REVIEW_TOKEN" | "VELVETCALIPER_FIREWALL" | "FILENAME_POLICY"
    token_or_rule: str
    matched_text: str
    surface: str
    category: str = ""
    reason: str = ""
    safe_substitute: str = ""
    normalized_view: str = "standard"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CompiledFirewall:
    spec_version: str
    domain: str
    raw_block_token_count: int
    block_tokens: Dict[str, str]  # normalized_token -> category
    block_patterns: List[Tuple[str, str, re.Pattern[str]]]  # (token, category, regex)
    despaced_block_patterns: List[Tuple[str, str, re.Pattern[str]]]
    compound_stem_patterns: List[Tuple[str, re.Pattern[str]]]
    context_rules: List[Dict[str, Any]]
    risky_compounds: List[Dict[str, Any]]
    review_patterns: List[Tuple[str, re.Pattern[str]]]
    review_collision_notes: Dict[str, str]
    phrase_masks: List[re.Pattern[str]]
    token_overrides: Set[str]
    safe_substitutes: Dict[str, Any]
    context_window_words: int
    raw_spec: Dict[str, Any]


@dataclass
class FileHashEntry:
    path: str
    sha256: str
    bytes: int = 0
    role: str = ""  # "before_cleanup" | "after_cleanup" | "final_stl" | "shipped_3mf"


@dataclass
class GrimDadMiniProvenance:
    model_id: str
    title: str
    faction_code: str
    scale_mm: int
    print_tier: str  # "T" | "D"
    created_date: str = field(default_factory=lambda: dt.date.today().isoformat())
    ai_assisted: bool = False
    ai_tool: str = ""
    prompts_used: List[str] = field(default_factory=list)
    reference_sources: List[str] = field(default_factory=list)
    before_cleanup_files: List[Dict[str, Any]] = field(default_factory=list)
    after_cleanup_files: List[Dict[str, Any]] = field(default_factory=list)
    vst01_passed: bool = False
    vst01_reviewer: str = ""
    vst01_reviewer_answer: str = ""
    vst01_silhouette_images: List[str] = field(default_factory=list)
    visual_red_flags_cleared: bool = False
    printer_tested: bool = False
    tested_printer: str = ""
    tested_nozzle_mm: float = 0.4
    tested_profiles: List[str] = field(default_factory=list)
    # Tier D fields
    support_method: str = ""  # tilted_tree | painted_tree_3mf | split_kit | presupported_fdm | hybrid
    support_removal_minutes: Optional[float] = None
    front_face_scars_count: Optional[int] = None
    feature_breakage_count: Optional[int] = None
    is_split_kit: bool = False
    kit_fit_test_passed: Optional[bool] = None
    on_bed_supports_photo: str = ""
    support_settings: Dict[str, Any] = field(default_factory=dict)
    # Tier T fields
    supports_enabled: bool = False
    on_bed_supportless_photo: str = ""
    # Brand & policy fields
    exclusive_program: bool = False
    maker_mark_kind: str = "grimdad"  # "grimdad" | "unmarked" (NEVER "gd" or "cd3d")
    maker_mark_width_mm: Optional[float] = None
    maker_mark_nozzle_mm: Optional[float] = None
    maker_mark_magnet_clearance_mm: Optional[float] = None
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GrimDadMiniProvenance":
        valid_fields = set(cls.__dataclass_fields__.keys())
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)

    @classmethod
    def from_json_file(cls, path: Union[str, Path]) -> "GrimDadMiniProvenance":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


# ---------------------------------------------------------------------------
# Normalization Engine (Multi-View Adversarial Defense)
# ---------------------------------------------------------------------------


def _fold_unicode(text: str) -> str:
    """NFKD normalize, fold Cyrillic/Greek homoglyphs, strip zero-width & combining diacritics."""
    s = _ZERO_WIDTH_RE.sub("", text)
    s = s.translate(_HOMOGLYPH_TABLE)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s


def _normalize_token_key(token: str) -> str:
    """Canonical normalized form of a dictionary token (preserving `d&d` -> `d&d`)."""
    s = _fold_unicode(token)
    s = _APOSTROPHE_RE.sub("", s)
    s = s.lower()
    # Preserve `d&d` specifically while turning other punctuation/separators into spaces
    s = re.sub(r"\bd\s*&\s*d\b", " d&d ", s)
    s = s.replace("&", " ")
    s = _SEP_RUN_RE.sub(" ", s)
    s = _WHITESPACE_RE.sub(" ", s).strip()
    return s


def _deleet_word(word: str, *, one_as: str = "i") -> str:
    """De-obfuscate leetspeak ONLY on mixed letter+leet tokens (never dimensions/printers)."""
    if _LEET_SAFE_EXEMPT_RE.match(word):
        return word
    # Must contain at least one letter and one leet char, and at least 3 chars total
    if len(word) < 3:
        return word
    has_alpha = any(c.isalpha() for c in word)
    has_leet = any(c in "013457@$!" for c in word)
    if not (has_alpha and has_leet):
        return word
    # Do not distort canonical literal tokens like `40k`, `wh40k`, `w40k`, `wh40`, `t-800`, `t800`, `343`, `5e`, `40000`
    low = word.lower()
    if re.match(r"^(?:w?h?40k?|40000|t\d+|s\d+|mw\d+)$", low):
        return word
    table = str.maketrans({"0": "o", "1": one_as, "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "i"})
    return low.translate(table)


def _collapse_spaced_letters(norm_text: str) -> str:
    """Collapse runs of `>= 4` single ASCII letters separated by spaces (e.g. `w a r h a m m e r`)."""
    def _join(m: re.Match[str]) -> str:
        return m.group(0).replace(" ", "")

    return re.sub(r"(?<![a-z0-9])(?:[a-z]\s+){3,}[a-z](?![a-z0-9])", _join, norm_text)


def normalize_for_ip_scan(
    text: str,
    *,
    is_filename: bool = False,
    split_camel: bool = False,
) -> str:
    """
    Canonical spec-compliant normalization:
      - NFKD + homoglyph folding + strip zero-width & combining marks (`Faerûn == Faerun`, `MÖRK == MORK`)
      - Delete apostrophes (`T'au -> tau`, `El'Jonson -> eljonson`)
      - Optional CamelCase splitting (`SpaceMarine_Captain -> space marine captain`)
      - Preserve `d&d` token, replace separator runs with single space, lowercase.
    """
    s = _fold_unicode(text or "")
    s = _APOSTROPHE_RE.sub("", s)
    if is_filename or split_camel:
        s = _CAMEL_LOWER_UPPER_RE.sub(r"\1 \2", s)
        s = _CAMEL_ACRONYM_WORD_RE.sub(r"\1 \2", s)
    s = s.lower()
    s = re.sub(r"\bd\s*&\s*d\b", " d&d ", s)
    s = s.replace("&", " ")
    s = _SEP_RUN_RE.sub(" ", s)
    s = _WHITESPACE_RE.sub(" ", s).strip()
    return s


def _build_scan_views(
    text: str,
    *,
    is_filename: bool,
    phrase_masks: Sequence[re.Pattern[str]],
) -> List[Tuple[str, str]]:
    """
    Generate deduplicated normalized views for thorough adversarial coverage:
      1. `standard`: standard normalized text (with allowlist phrase masks applied first)
      2. `camel_split`: CamelCase-split normalized text (always checked for filenames & mixed-case tokens)
      3. `leet_i` / `leet_l`: smart leetspeak-decoded views for mixed letter+digit/symbol tokens
      4. `de_spaced_letters`: collapses `w a r h a m m e r` / `w.a.r.h.a.m.m.e.r` obfuscations
      5. `alpha_digit_split`: splits `WH40kSquad` / `40kHero` boundaries (only as supplemental view)
    """
    def _mask_allowlist(s: str) -> str:
        out = s
        for pat in phrase_masks:
            out = pat.sub(" __allowlisted__ ", out)
        return _WHITESPACE_RE.sub(" ", out).strip()

    std = _mask_allowlist(normalize_for_ip_scan(text, is_filename=False, split_camel=False))
    views: List[Tuple[str, str]] = [("standard", std)]
    seen: Set[str] = {std}

    # View 2: CamelCase split (catches SpaceMarine_Captain, KillTeamPack, TrenchCrusadeHero everywhere!)
    camel = _mask_allowlist(normalize_for_ip_scan(text, is_filename=True, split_camel=True))
    if camel and camel not in seen:
        views.append(("camel_split", camel))
        seen.add(camel)

    # View 3: Alpha<->digit boundary split (catches `40kHero`, `Hero40k`, `Warhammer40kSquad`)
    raw_ad = _fold_unicode(text or "")
    raw_ad = _APOSTROPHE_RE.sub("", raw_ad)
    raw_ad = _CAMEL_LOWER_UPPER_RE.sub(r"\1 \2", raw_ad)
    raw_ad = _CAMEL_ACRONYM_WORD_RE.sub(r"\1 \2", raw_ad)
    # Split `warhammer40k` -> `warhammer 40k`, `40khero` -> `40k hero`
    raw_ad = re.sub(r"([a-zA-Z]+)(40k\b|40000\b)", r"\1 \2", raw_ad, flags=re.I)
    raw_ad = re.sub(r"\b(40k|wh40k|w40k|40000)([a-zA-Z]+)", r"\1 \2", raw_ad, flags=re.I)
    ad_norm = _mask_allowlist(normalize_for_ip_scan(raw_ad, is_filename=True, split_camel=True))
    if ad_norm and ad_norm not in seen:
        views.append(("alpha_digit_split", ad_norm))
        seen.add(ad_norm)

    # View 4: Smart leetspeak decoding (both 1->i and 1->l)
    # Preserve @ and $ temporarily before separator cleanup so `w@rhammer` and `cru$ade` decode!
    raw_leet = _fold_unicode(text or "")
    raw_leet = _APOSTROPHE_RE.sub("", raw_leet)
    raw_leet = _CAMEL_LOWER_UPPER_RE.sub(r"\1 \2", raw_leet)
    raw_leet = _SEP_RUN_RE.sub(" ", raw_leet)
    raw_tokens = raw_leet.split()
    for label, one_char in (("leet_i", "i"), ("leet_l", "l")):
        decoded_tokens = [_deleet_word(tok, one_as=one_char) for tok in raw_tokens]
        if decoded_tokens != raw_tokens:
            leet_norm = _mask_allowlist(normalize_for_ip_scan(" ".join(decoded_tokens), split_camel=True))
            if leet_norm and leet_norm not in seen:
                views.append((label, leet_norm))
                seen.add(leet_norm)

    # View 5: Spaced-letter & short dotted/separated acronym de-obfuscation
    # Catches `w a r h a m m e r`, `4 0 k`, `40-k`, `40.k`, `G.W.`, `O.P.R.`, `D.n.D`, `A.o.S`, `W.T.C.`
    collapsed = _collapse_spaced_letters(std)
    collapsed = re.sub(r"(?<![a-z0-9])w\s+h\s+4\s*0\s*k(?![a-z0-9])", "wh40k", collapsed)
    collapsed = re.sub(r"(?<![a-z0-9])4\s*0\s+k(?![a-z0-9])", "40k", collapsed)
    collapsed = re.sub(r"(?<![a-z0-9])g\s+w(?![a-z0-9])", "gw", collapsed)
    collapsed = re.sub(r"(?<![a-z0-9])d\s+n\s+d(?![a-z0-9])", "dnd", collapsed)
    collapsed = re.sub(r"(?<![a-z0-9])a\s+o\s+s(?![a-z0-9])", "aos", collapsed)
    collapsed = re.sub(r"(?<![a-z0-9])o\s+p\s+r(?![a-z0-9])", "opr", collapsed)
    collapsed = re.sub(r"(?<![a-z0-9])w\s+t\s+c(?![a-z0-9])", "wtc", collapsed)
    collapsed = re.sub(r"(?<![a-z0-9])m\s+t\s+g(?![a-z0-9])", "mtg", collapsed)
    if collapsed and collapsed not in seen:
        views.append(("de_spaced_letters", collapsed))
        seen.add(collapsed)

    # View 6: Intra-token punctuation-joined view (NEVER joins across spaces!)
    # Catches deliberate split-trademark evasion like `War_hammer`, `War-hammer`,
    # `Velvet_Caliper`, `40-k`, `40.k`, `O.P.R.`, `D.n.D`, `A.o.S` without altering normal prose!
    raw_pj = _fold_unicode(text or "")
    raw_pj = _APOSTROPHE_RE.sub("", raw_pj)
    if re.search(r"[A-Za-z0-9][._-][A-Za-z0-9]", raw_pj):
        def _join_punct_tok(m: re.Match[str]) -> str:
            tok = m.group(0)
            # Keep decimal dimensions/scales like `0.2mm`, `28.5mm`, `6.2mm`, `102.3` intact
            if re.match(r"^\d+\.\d+(?:[a-z]+)?$", tok, re.I):
                return tok
            return re.sub(r"[._-]+", "", tok)

        pj_str = re.sub(r"[A-Za-z0-9]+(?:[._-][A-Za-z0-9]+)+", _join_punct_tok, raw_pj)
        pj_norm = _mask_allowlist(normalize_for_ip_scan(pj_str, is_filename=False, split_camel=False))
        if pj_norm and pj_norm not in seen:
            views.append(("punct_joined", pj_norm))
            seen.add(pj_norm)

    return views


# ---------------------------------------------------------------------------
# Spec Loading & Compilation
# ---------------------------------------------------------------------------


def _build_token_regex(norm_tok: str) -> re.Pattern[str]:
    """Compile word-boundary regex with spec plural tolerance (`(?:s|es)?`)."""
    esc = re.escape(norm_tok)
    # Short acronyms / numeric / punctuation tokens should allow optional `s` only (not `es` if ends in digit)
    if norm_tok.endswith("y") and len(norm_tok) >= 4:
        stem = re.escape(norm_tok[:-1])
        pat = rf"(?<![a-z0-9])(?:{esc}s?|{stem}ies)(?![a-z0-9])"
    elif norm_tok.endswith(("s", "x", "z", "sh", "ch")):
        pat = rf"(?<![a-z0-9]){esc}(?:es)?(?![a-z0-9])"
    elif len(norm_tok) <= 3 or any(ch.isdigit() for ch in norm_tok):
        pat = rf"(?<![a-z0-9]){esc}s?(?![a-z0-9])"
    else:
        pat = rf"(?<![a-z0-9]){esc}(?:s|es)?(?![a-z0-9])"
    return re.compile(pat, re.I)


def _lookup_substitute(token: str, safe_substitutes: Dict[str, Any]) -> str:
    low = token.lower().strip()
    for key, vals in safe_substitutes.items():
        if key == "approved_title_vocabulary" or not isinstance(vals, list):
            continue
        parts = [p.strip().lower() for p in key.split("/")]
        if low in parts or any(low in p or p in low for p in parts if len(p) >= 3):
            return "; ".join(str(v) for v in vals[:3])
    return "Use original GrimDad universe naming (Lamplit Wardens, Rustwake Divers, Mirebrood, Bellwrought Choir) and generic tabletop descriptors."


@lru_cache(maxsize=8)
def load_firewall_spec(
    domain: str = "grimdad_minis",
    spec_path: Optional[Union[str, Path]] = None,
) -> CompiledFirewall:
    """
    Load and compile the versioned GrimDad Mini IP Firewall spec (`v1.2.0`),
    merging inherited `BANNED_IP_TOKENS` + `TERRAIN_IP_REDLIST` minus domain
    `allowlist_overrides` (`token_override` for `arcane`; `phrase_mask` for
    `ultramarine blue`, `white dwarf star`, `bolt action rifle`).
    """
    sp = Path(spec_path) if spec_path is not None else BUNDLED_SPEC_PATH
    raw = json.loads(sp.read_text(encoding="utf-8"))

    # Allowlist overrides for this domain
    token_overrides: Set[str] = set()
    phrase_masks: List[re.Pattern[str]] = []
    for ov in raw.get("allowlist_overrides", []):
        ov_dom = str(ov.get("domain", ""))
        if ov_dom and ov_dom != domain and domain != "grimdad_minis":
            continue
        phrase = _normalize_token_key(str(ov.get("phrase", "")))
        if not phrase:
            continue
        mode = str(ov.get("mode", "phrase_mask"))
        if mode == "token_override":
            token_overrides.add(phrase)
        else:
            phrase_masks.append(re.compile(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", re.I))

    # Collect BLOCK tokens: spec categories + inherited BANNED_IP_TOKENS (minus token_overrides)
    raw_tokens_seen: Set[str] = set()
    block_tokens: Dict[str, str] = {}
    for cat_name, cat_obj in raw.get("banned_tokens", {}).items():
        for tok in cat_obj.get("tokens", []):
            raw_tokens_seen.add(str(tok).strip().lower())
            nt = _normalize_token_key(tok)
            if nt and nt not in token_overrides:
                block_tokens.setdefault(nt, cat_name)

    for legacy_tok in BANNED_IP_TOKENS:
        if legacy_tok.strip().lower() not in token_overrides:
            raw_tokens_seen.add(legacy_tok.strip().lower())
        nt = _normalize_token_key(legacy_tok)
        if nt and nt not in token_overrides:
            block_tokens.setdefault(nt, "inherited_banned_ip_tokens")

    block_patterns: List[Tuple[str, str, re.Pattern[str]]] = []
    despaced_block_patterns: List[Tuple[str, str, re.Pattern[str]]] = []
    seen_despaced: Set[str] = set()

    for nt, cat in sorted(block_tokens.items(), key=lambda kv: (-len(kv[0]), kv[0])):
        block_patterns.append((nt, cat, _build_token_regex(nt)))
        if " " in nt:
            ds = nt.replace(" ", "")
            # Avoid despacing ultra-short or ambiguous phrases like `d and d` -> `dandd` is fine (>= 5 chars)
            if len(ds) >= 5 and ds not in block_tokens and ds not in seen_despaced:
                seen_despaced.add(ds)
                despaced_block_patterns.append((nt, f"{cat}:despaced", _build_token_regex(ds)))

    # High-specificity lowercase compound-embedded stems
    compound_stem_patterns = [
        (stem, re.compile(re.escape(stem), re.I)) for stem in COMPOUND_EMBEDDED_BLOCK_STEMS
    ]

    # Context rules
    compiled_ctx: List[Dict[str, Any]] = []
    for rule in raw.get("context_rules", []):
        term_norm = _normalize_token_key(rule["term"])
        ctx_terms = [_normalize_token_key(ct) for ct in rule.get("context_terms", []) if _normalize_token_key(ct)]
        compiled_ctx.append(
            {
                "id": rule["id"],
                "term": term_norm,
                "term_words": term_norm.split(),
                "term_re": _build_token_regex(term_norm),
                "context_terms": ctx_terms,
                "context_res": [_build_token_regex(ct) for ct in ctx_terms],
                "severity": rule.get("severity", "BLOCK"),
                "safe_substitute": rule.get("safe_substitute", ""),
            }
        )

    # Risky compound regexes
    compiled_risky: List[Dict[str, Any]] = []
    for rc in raw.get("risky_compounds", []):
        compiled_risky.append(
            {
                "pattern_str": rc["pattern"],
                "regex": re.compile(rc["pattern"], re.I),
                "severity": rc.get("severity", "BLOCK"),
                "reason": rc.get("reason", ""),
                "safe_substitute": rc.get("safe_substitute", ""),
            }
        )

    # Review tokens
    review_block = raw.get("review_tokens", {})
    review_patterns: List[Tuple[str, re.Pattern[str]]] = []
    for rt in review_block.get("tokens", []):
        nrt = _normalize_token_key(rt)
        if nrt and nrt not in block_tokens:
            review_patterns.append((nrt, _build_token_regex(nrt)))
    review_notes = {
        _normalize_token_key(k): str(v) for k, v in review_block.get("collision_notes", {}).items()
    }

    ctx_win = int(raw.get("integration", {}).get("matching", {}).get("context_window_words", DEFAULT_CONTEXT_WINDOW_WORDS))

    return CompiledFirewall(
        spec_version=str(raw.get("version", "1.2.0")),
        domain=domain,
        raw_block_token_count=len(raw_tokens_seen),
        block_tokens=block_tokens,
        block_patterns=block_patterns,
        despaced_block_patterns=despaced_block_patterns,
        compound_stem_patterns=compound_stem_patterns,
        context_rules=compiled_ctx,
        risky_compounds=compiled_risky,
        review_patterns=review_patterns,
        review_collision_notes=review_notes,
        phrase_masks=phrase_masks,
        token_overrides=token_overrides,
        safe_substitutes=raw.get("safe_substitutes", {}),
        context_window_words=ctx_win,
        raw_spec=raw,
    )


# ---------------------------------------------------------------------------
# Core Scanning API
# ---------------------------------------------------------------------------


def _scan_context_rule(rule: Dict[str, Any], norm_text: str, window_words: int) -> Optional[Tuple[str, str]]:
    """Return `(matched_term, matched_context_term)` if `term` appears within `±window_words` of any `context_term`."""
    if not rule["term_re"].search(norm_text):
        return None
    words = norm_text.split()
    t_len = len(rule["term_words"])
    for idx in range(len(words)):
        chunk = " ".join(words[idx : idx + t_len])
        if not rule["term_re"].fullmatch(chunk):
            continue
        lo = max(0, idx - window_words)
        hi = min(len(words), idx + t_len + window_words)
        # Exclude the term span itself when scanning context window
        left_ctx = " ".join(words[lo:idx])
        right_ctx = " ".join(words[idx + t_len : hi])
        neighborhood = f"{left_ctx} {right_ctx}".strip()
        if not neighborhood:
            continue
        for ct, cre in zip(rule["context_terms"], rule["context_res"]):
            if cre.search(neighborhood):
                return chunk, ct
    return None


def scan_ip_firewall(
    text: str,
    surface: str = "generic",
    *,
    domain: str = "grimdad_minis",
    is_filename: Optional[bool] = None,
    check_velvetcaliper_firewall: bool = True,
    spec_path: Optional[Union[str, Path]] = None,
) -> List[Dict[str, Any]]:
    """
    Scan text across ALL 375+ BLOCK tokens, 25 context rules, 17 risky compound
    regexes, 76 review tokens, and VelvetCaliper firewall guardrails.

    Returns a deduplicated list of hit dicts (`severity`, `rule_type`, `token_or_rule`,
    `matched_text`, `surface`, `category`, `reason`, `safe_substitute`, `normalized_view`).
    """
    if not text or not str(text).strip():
        return []

    fw = load_firewall_spec(domain=domain, spec_path=spec_path)
    is_fn = (
        bool(is_filename)
        if is_filename is not None
        else any(k in surface.lower() for k in ("file", "stl", "3mf_object", "3mf_part", "3mf_member"))
    )

    views = _build_scan_views(text, is_filename=is_fn, phrase_masks=fw.phrase_masks)
    hits: List[FirewallHit] = []
    seen_keys: Set[Tuple[str, str, str]] = set()

    def _add(hit: FirewallHit) -> None:
        k = (hit.severity, hit.rule_type, hit.token_or_rule)
        if k not in seen_keys:
            seen_keys.add(k)
            hits.append(hit)

    # 1. VelvetCaliper / Nora Firewall (ALWAYS BLOCK on public CosplayDad3D / GrimDad surfaces)
    if check_velvetcaliper_firewall:
        for view_name, vtxt in views:
            for vc_tok in VELVETCALIPER_FORBIDDEN_TOKENS:
                if re.search(rf"(?<![a-z0-9]){re.escape(vc_tok)}(?![a-z0-9])", vtxt, re.I):
                    _add(
                        FirewallHit(
                            severity="BLOCK",
                            rule_type="VELVETCALIPER_FIREWALL",
                            token_or_rule=vc_tok,
                            matched_text=vc_tok,
                            surface=surface,
                            category="velvetcaliper_firewall",
                            reason="VelvetCaliper / Nora / Cults3D brands are strictly firewalled from CosplayDad3D & GrimDad.",
                            safe_substitute="Remove all VelvetCaliper, Nora, Cults3D, and MW_100-MW_117 references.",
                            normalized_view=view_name,
                        )
                    )
        m_mw1 = VELVETCALIPER_MW_RANGE_RE.search(text)
        if m_mw1:
            _add(
                FirewallHit(
                    severity="BLOCK",
                    rule_type="VELVETCALIPER_FIREWALL",
                    token_or_rule="MW_100-MW_117",
                    matched_text=m_mw1.group(0),
                    surface=surface,
                    category="velvetcaliper_firewall",
                    reason="MW_100-MW_117 cosplay accessory codes belong strictly to Nora (VelvetCaliper) Cults3D.",
                    safe_substitute="Remove MW_100-MW_117 references from GrimDad / CosplayDad3D copy.",
                    normalized_view="raw",
                )
            )

    # 2. BLOCK tokens + despaced multi-word BLOCK tokens across all normalized views
    for view_name, vtxt in views:
        for tok, cat, pat in fw.block_patterns:
            m = pat.search(vtxt)
            if m:
                _add(
                    FirewallHit(
                        severity="BLOCK",
                        rule_type="BLOCK_TOKEN",
                        token_or_rule=tok,
                        matched_text=m.group(0),
                        surface=surface,
                        category=cat,
                        reason=f"Banned IP/proxy token ({cat}).",
                        safe_substitute=_lookup_substitute(tok, fw.safe_substitutes),
                        normalized_view=view_name,
                    )
                )
        for tok, cat, pat in fw.despaced_block_patterns:
            m = pat.search(vtxt)
            if m:
                _add(
                    FirewallHit(
                        severity="BLOCK",
                        rule_type="BLOCK_TOKEN",
                        token_or_rule=tok,
                        matched_text=m.group(0),
                        surface=surface,
                        category=cat,
                        reason=f"Despaced banned IP token ({cat}).",
                        safe_substitute=_lookup_substitute(tok, fw.safe_substitutes),
                        normalized_view=view_name,
                    )
                )
        # High-specificity compound-embedded trademarks (e.g., `megachainsword`, `warhammerhero`)
        for stem, pat in fw.compound_stem_patterns:
            m = pat.search(vtxt)
            if m:
                _add(
                    FirewallHit(
                        severity="BLOCK",
                        rule_type="BLOCK_TOKEN",
                        token_or_rule=stem,
                        matched_text=m.group(0),
                        surface=surface,
                        category="compound_embedded_trademark",
                        reason=f"Embedded franchise trademark stem '{stem}' inside compound word/identifier.",
                        safe_substitute=_lookup_substitute(stem, fw.safe_substitutes),
                        normalized_view=view_name,
                    )
                )

    # 3. Context rules (windowed co-occurrence across views)
    for view_name, vtxt in views:
        for rule in fw.context_rules:
            ctx_hit = _scan_context_rule(rule, vtxt, fw.context_window_words)
            if ctx_hit is not None:
                m_term, m_ctx = ctx_hit
                _add(
                    FirewallHit(
                        severity=rule["severity"],
                        rule_type="CONTEXT_RULE",
                        token_or_rule=rule["id"],
                        matched_text=f"{m_term} + {m_ctx}",
                        surface=surface,
                        category="context_rule",
                        reason=f"Context rule {rule['id']}: '{m_term}' within {fw.context_window_words} words of '{m_ctx}'.",
                        safe_substitute=rule["safe_substitute"],
                        normalized_view=view_name,
                    )
                )

    # 4. Risky compound regexes (checked on folded raw lowercase [for #hashtags & punctuation] AND normalized views)
    raw_folded_low = _fold_unicode(text).lower()
    for mask_pat in fw.phrase_masks:
        raw_folded_low = mask_pat.sub(" __allowlisted__ ", raw_folded_low)
    rc_targets = [("raw_folded", raw_folded_low)] + views
    for rc in fw.risky_compounds:
        for view_name, target_s in rc_targets:
            m = rc["regex"].search(target_s)
            if m:
                _add(
                    FirewallHit(
                        severity=rc["severity"],
                        rule_type="RISKY_COMPOUND",
                        token_or_rule=rc["pattern_str"],
                        matched_text=m.group(0),
                        surface=surface,
                        category="risky_compound",
                        reason=rc["reason"],
                        safe_substitute=rc["safe_substitute"],
                        normalized_view=view_name,
                    )
                )
                break

    # 5. Filename-specific extra forbidden standalone tokens (`proxy`, `counts`, `alt`)
    # Note: photographic media filenames (`04_RealLife_2_AltAngle.jpg`) legitimately use "AltAngle"
    # for alternate camera angles, so `alt` is enforced on 3D model / archive / object identifiers.
    if is_fn:
        is_media_photo = bool(re.search(r"\.(?:jpe?g|png|webp|gif|mp4|mov)$", text.strip(), re.I))
        fn_words = (FORBIDDEN_FILENAME_WORDS - {"alt"}) if is_media_photo else FORBIDDEN_FILENAME_WORDS
        for view_name, vtxt in views[:2]:
            for fword in fn_words:
                m = re.search(rf"(?<![a-z0-9]){re.escape(fword)}(?![a-z0-9])", vtxt, re.I)
                if m:
                    _add(
                        FirewallHit(
                            severity="BLOCK",
                            rule_type="FILENAME_POLICY",
                            token_or_rule=fword,
                            matched_text=m.group(0),
                            surface=surface,
                            category="forbidden_filename_word",
                            reason=f"Forbidden filename/object word '{fword}' (proxy/alt coding).",
                            safe_substitute="Use canonical GrimDad filename `GD_<FACTION>_<UnitName>_<Scale>mm.stl`.",
                            normalized_view=view_name,
                        )
                    )

    # 6. Review tokens (WARN severity — surfaced clearly, never masks BLOCK hits)
    for view_name, vtxt in views[:2]:
        for rtok, rpat in fw.review_patterns:
            m = rpat.search(vtxt)
            if m:
                note = fw.review_collision_notes.get(rtok, "GW/franchise-coded phrasing; prefer GrimDad substitute.")
                _add(
                    FirewallHit(
                        severity="REVIEW",
                        rule_type="REVIEW_TOKEN",
                        token_or_rule=rtok,
                        matched_text=m.group(0),
                        surface=surface,
                        category="review_token",
                        reason=note,
                        safe_substitute=_lookup_substitute(rtok, fw.safe_substitutes),
                        normalized_view=view_name,
                    )
                )

    return [h.to_dict() for h in hits]


def assert_grimdad_ip_safe(
    text: str,
    surface: str = "generic",
    *,
    domain: str = "grimdad_minis",
    is_filename: Optional[bool] = None,
    spec_path: Optional[Union[str, Path]] = None,
) -> List[Dict[str, Any]]:
    """
    Scan `text` and raise `ValueError` on ANY `BLOCK` hit (including CONTEXT
    and VelvetCaliper firewall hits). Returns any remaining `REVIEW` warnings.
    """
    hits = scan_ip_firewall(text, surface=surface, domain=domain, is_filename=is_filename, spec_path=spec_path)
    block_hits = [h for h in hits if h["severity"] == "BLOCK"]
    if block_hits:
        summary = "; ".join(
            f"[{h['rule_type']}] {h['token_or_rule']} (matched={h['matched_text']!r})" for h in block_hits[:6]
        )
        raise ValueError(f"GrimDad IP Firewall BLOCKED ({surface}): {summary}")
    return [h for h in hits if h["severity"] == "REVIEW"]


# ---------------------------------------------------------------------------
# .3mf Internal Object / Part / Metadata Scanner (Strictly Read-Only)
# ---------------------------------------------------------------------------


def scan_3mf_for_ip(
    threemf_path: Union[str, Path],
    *,
    domain: str = "grimdad_minis",
    spec_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """
    Read-only inspection of a `.3mf` archive for IP leaks across:
      1. Archive filename itself
      2. All zip member paths inside the `.3mf`
      3. `Metadata/model_settings.config`: every `<object>` name, `<part>` name &
         `source_file`, and `<plate>` `plater_name`
      4. `3D/3dmodel.model`: `<metadata>` Title/Designer/Description/Copyright &
         `<object name="...">` attributes.
    """
    p = Path(threemf_path)
    all_hits: List[Dict[str, Any]] = []
    scanned_items: List[Tuple[str, str, bool]] = [(f"3mf_filename:{p.name}", p.name, True)]

    with zipfile.ZipFile(p, "r") as z:
        names = z.namelist()
        for mem in names:
            if mem.lower().endswith((".stl", ".model", ".png", ".jpg")):
                scanned_items.append((f"3mf_member:{mem}", Path(mem).stem, True))

        if "Metadata/model_settings.config" in names:
            root = ET.fromstring(z.read("Metadata/model_settings.config"))
            for obj_el in root.findall("object"):
                oid = obj_el.attrib.get("id", "?")
                for m in obj_el.findall("metadata"):
                    if m.attrib.get("key") in ("name", "source_file"):
                        scanned_items.append(
                            (f"3mf_object:{p.name}:obj_{oid}:{m.attrib['key']}", m.attrib.get("value", ""), True)
                        )
                for part_el in obj_el.findall("part"):
                    pid = part_el.attrib.get("id", "?")
                    for pm in part_el.findall("metadata"):
                        if pm.attrib.get("key") in ("name", "source_file"):
                            scanned_items.append(
                                (
                                    f"3mf_part:{p.name}:obj_{oid}_part_{pid}:{pm.attrib['key']}",
                                    pm.attrib.get("value", ""),
                                    True,
                                )
                            )
            for pl_el in root.findall("plate"):
                pl_id = "?"
                for pm in pl_el.findall("metadata"):
                    if pm.attrib.get("key") == "plater_id":
                        pl_id = pm.attrib.get("value", "?")
                for pm in pl_el.findall("metadata"):
                    if pm.attrib.get("key") == "plater_name":
                        scanned_items.append(
                            (f"3mf_plate:{p.name}:plate_{pl_id}", pm.attrib.get("value", ""), False)
                        )

        if "3D/3dmodel.model" in names:
            raw_m = z.read("3D/3dmodel.model")
            # Lightweight XML metadata & object-name extraction (never parses huge triangle bodies!)
            head_slice = raw_m[: min(len(raw_m), 120_000)].decode("utf-8", "replace")
            for mm in re.finditer(r'<metadata\s+name="([^"]+)"[^>]*>(.*?)</metadata>', head_slice, re.S | re.I):
                m_name, m_val = mm.group(1), mm.group(2).strip()
                if m_val:
                    scanned_items.append((f"3mf_metadata:{p.name}:{m_name}", m_val, False))
            for om in re.finditer(r'<object\b[^>]*\bname="([^"]+)"', head_slice, re.I):
                scanned_items.append((f"3mf_model_object:{p.name}", om.group(1), True))

    for surf, txt, is_fn in scanned_items:
        all_hits.extend(
            scan_ip_firewall(txt, surface=surf, domain=domain, is_filename=is_fn, spec_path=spec_path)
        )

    blocks = [h for h in all_hits if h["severity"] == "BLOCK"]
    reviews = [h for h in all_hits if h["severity"] == "REVIEW"]
    return {
        "file": p.name,
        "surfaces_scanned": len(scanned_items),
        "passed": len(blocks) == 0,
        "block_count": len(blocks),
        "review_count": len(reviews),
        "block_hits": blocks,
        "review_hits": reviews,
    }


def scan_docx_for_ip(
    docx_path: Union[str, Path],
    *,
    domain: str = "grimdad_minis",
    spec_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Read-only full-text IP firewall scan of a `.docx` file (paragraphs + tables)."""
    import docx

    p = Path(docx_path)
    doc = docx.Document(str(p))
    parts: List[str] = [para.text for para in doc.paragraphs if para.text.strip()]
    for tbl in doc.tables:
        for row in tbl.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    full_text = "\n".join(parts)
    hits = scan_ip_firewall(full_text, surface=f"docx:{p.name}", domain=domain, spec_path=spec_path)
    blocks = [h for h in hits if h["severity"] == "BLOCK"]
    reviews = [h for h in hits if h["severity"] == "REVIEW"]
    return {
        "file": p.name,
        "passed": len(blocks) == 0,
        "block_count": len(blocks),
        "review_count": len(reviews),
        "block_hits": blocks,
        "review_hits": reviews,
    }


def scan_package_directory_for_ip(
    pkg_dir: Union[str, Path],
    *,
    domain: str = "grimdad_minis",
    spec_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """
    One-call read-only multi-surface IP firewall scan across an entire GrimDad
    package directory (`MODEL_LISTING.md`, `00_MAKERWORLD_UPLOAD_ANSWERS.docx`,
    all filenames inside `MakerWorld_Ready/`, all `.3mf` internal objects &
    metadata, and `provenance.json` if present).
    """
    pkg = Path(pkg_dir)
    mwr = pkg / "MakerWorld_Ready"
    blocks: List[Dict[str, Any]] = []
    reviews: List[Dict[str, Any]] = []
    surfaces_scanned = 0

    def _absorb(hits: List[Dict[str, Any]]) -> None:
        for h in hits:
            if h["severity"] == "BLOCK":
                blocks.append(h)
            else:
                reviews.append(h)

    ml = pkg / "MODEL_LISTING.md"
    if ml.is_file():
        surfaces_scanned += 1
        _absorb(scan_ip_firewall(ml.read_text(encoding="utf-8", errors="replace"), surface="MODEL_LISTING.md", domain=domain, spec_path=spec_path))

    scan_root = mwr if mwr.is_dir() else pkg
    for fp in sorted(scan_root.rglob("*")):
        if not fp.is_file():
            continue
        surfaces_scanned += 1
        _absorb(scan_ip_firewall(fp.name, surface=f"filename:{fp.name}", domain=domain, is_filename=True, spec_path=spec_path))
        suf = fp.suffix.lower()
        if suf == ".3mf":
            r3 = scan_3mf_for_ip(fp, domain=domain, spec_path=spec_path)
            blocks.extend(r3["block_hits"])
            reviews.extend(r3["review_hits"])
            surfaces_scanned += r3["surfaces_scanned"]
        elif suf == ".docx":
            rd = scan_docx_for_ip(fp, domain=domain, spec_path=spec_path)
            blocks.extend(rd["block_hits"])
            reviews.extend(rd["review_hits"])

    prov_p = pkg / "provenance.json"
    if prov_p.is_file():
        surfaces_scanned += 1
        _absorb(scan_ip_firewall(prov_p.read_text(encoding="utf-8", errors="replace"), surface="provenance.json", domain=domain, spec_path=spec_path))

    return {
        "package": pkg.name,
        "surfaces_scanned": surfaces_scanned,
        "passed": len(blocks) == 0,
        "block_count": len(blocks),
        "review_count": len(reviews),
        "block_hits": blocks,
        "review_hits": reviews,
    }


# ---------------------------------------------------------------------------
# GrimDad Title, Tag & Filename Validators
# ---------------------------------------------------------------------------


def validate_grimdad_title(
    title: str,
    *,
    tier: Optional[str] = None,
    domain: str = "grimdad_minis",
) -> Dict[str, Any]:
    """
    Validate a GrimDad title against standing Kevin rules:
      - `<= 50` chars
      - Format: `[Searchable Words] [Scale] | GrimDad` (ends with `| GrimDad`)
      - Tier D: FORBIDS `Supportless` / `Support-Free` / `No Supports`, expects `FDM` or `0.2mm`
      - Tier T: expects `Supportless` or `Support-Free`
      - Zero BLOCK / CONTEXT IP hits.
    """
    t = str(title or "").strip()
    errors: List[str] = []
    warnings: List[str] = []

    if not t:
        errors.append("Title is empty.")
    if len(t) > 50:
        errors.append(f"Title length {len(t)} exceeds 50-char MakerWorld limit.")
    if not t.endswith("| GrimDad"):
        errors.append("Title must follow `[Searchable Words] [Scale] | GrimDad` format (ending with `| GrimDad`).")

    hits = scan_ip_firewall(t, surface="title", domain=domain)
    blocks = [h for h in hits if h["severity"] == "BLOCK"]
    reviews = [h for h in hits if h["severity"] == "REVIEW"]
    if blocks:
        errors.append(f"Title IP Firewall BLOCK hits: {[h['token_or_rule'] for h in blocks]}")
    if reviews:
        warnings.append(f"Title IP Firewall REVIEW hits: {[h['token_or_rule'] for h in reviews]}")

    if tier is not None:
        tr = str(tier).strip().upper()
        if tr == "D":
            if TIER_D_FORBIDDEN_TITLE_WORDS_RE.search(t):
                errors.append("Tier D (Detail / engineered supports) title MUST NOT contain 'Supportless' or 'Support-Free'.")
            if not TIER_D_REQUIRED_TITLE_WORDS_RE.search(t):
                errors.append("Tier D title must include 'FDM' or '0.2mm'.")
        elif tr == "T":
            if not TIER_T_EXPECTED_TITLE_WORDS_RE.search(t):
                warnings.append("Tier T (Table / support-free) title should include 'Supportless' or 'Support-Free'.")

    return {
        "title": t,
        "length": len(t),
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "ip_block_hits": blocks,
        "ip_review_hits": reviews,
    }


def validate_grimdad_tags(
    tags: Sequence[str],
    *,
    tier: Optional[str] = None,
    domain: str = "grimdad_minis",
) -> Dict[str, Any]:
    """Enforce exact 10 tags, `grimdad` included, zero brand-waste tags, zero IP hits."""
    cleaned = [str(x).strip().lower() for x in tags if str(x).strip()]
    errors: List[str] = []
    warnings: List[str] = []

    if len(cleaned) != 10:
        errors.append(f"MakerWorld requires exact 10 tags, found {len(cleaned)}.")
    if len(set(cleaned)) != len(cleaned):
        errors.append("Duplicate tags detected.")
    if "grimdad" not in cleaned:
        errors.append("Missing mandatory `grimdad` tag.")
    waste = [t for t in cleaned if t in BRAND_WASTE_TAGS]
    if waste:
        errors.append(f"Brand-waste tags forbidden: {waste}")

    if tier is not None and str(tier).strip().upper() == "D":
        bad_tier_tags = [t for t in cleaned if TIER_D_FORBIDDEN_TITLE_WORDS_RE.search(t)]
        if bad_tier_tags:
            errors.append(f"Tier D listing MUST NOT use supportless tags: {bad_tier_tags}")

    joined = ", ".join(cleaned)
    hits = scan_ip_firewall(joined, surface="tags", domain=domain)
    blocks = [h for h in hits if h["severity"] == "BLOCK"]
    reviews = [h for h in hits if h["severity"] == "REVIEW"]
    if blocks:
        errors.append(f"Tags IP Firewall BLOCK hits: {[h['token_or_rule'] for h in blocks]}")
    if reviews:
        warnings.append(f"Tags IP Firewall REVIEW hits: {[h['token_or_rule'] for h in reviews]}")

    return {
        "tags": cleaned,
        "count": len(cleaned),
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "ip_block_hits": blocks,
        "ip_review_hits": reviews,
    }


def validate_mini_stl_filename(
    filename: str,
    *,
    domain: str = "grimdad_minis",
) -> Dict[str, Any]:
    """Validate canonical `GD_<FACTION>_<UnitName>_<Scale>mm[_vN].stl` pattern + IP safety."""
    name = Path(filename).name
    errors: List[str] = []
    if not STL_FILENAME_RE.match(name):
        errors.append(
            f"Filename '{name}' does not match canonical GrimDad mini pattern "
            f"`GD_(LMP|RWK|BWC|MRB|FAM|GEN)_<Name>_(25|28|32|40|50|60|75|100)mm[_vN].stl`."
        )
    hits = scan_ip_firewall(name, surface="stl_filename", domain=domain, is_filename=True)
    blocks = [h for h in hits if h["severity"] == "BLOCK"]
    if blocks:
        errors.append(f"Filename IP Firewall BLOCK hits: {[h['token_or_rule'] for h in blocks]}")
    return {"filename": name, "passed": len(errors) == 0, "errors": errors, "ip_block_hits": blocks}


# ---------------------------------------------------------------------------
# Clean-Room Provenance Logger (Before / After SHA-256) & Tier T / D QA Gate
# ---------------------------------------------------------------------------


def compute_file_sha256(path: Union[str, Path]) -> Dict[str, Any]:
    """Compute exact SHA-256 hex digest and file byte size (strictly read-only)."""
    p = Path(path)
    h = hashlib.sha256()
    size = 0
    with open(p, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
            size += len(chunk)
    return {"path": str(p.name), "sha256": h.hexdigest(), "bytes": size}


def create_provenance_record(
    *,
    model_id: str,
    title: str,
    faction_code: str,
    scale_mm: int,
    print_tier: str,
    before_files: Sequence[Union[str, Path]] = (),
    after_files: Sequence[Union[str, Path]] = (),
    **kwargs: Any,
) -> GrimDadMiniProvenance:
    """Build a `GrimDadMiniProvenance` record, hashing any real files on disk automatically."""
    before_entries = [compute_file_sha256(p) for p in before_files]
    after_entries = [compute_file_sha256(p) for p in after_files]
    return GrimDadMiniProvenance(
        model_id=model_id,
        title=title,
        faction_code=faction_code.upper(),
        scale_mm=int(scale_mm),
        print_tier=print_tier.upper(),
        before_cleanup_files=before_entries,
        after_cleanup_files=after_entries,
        **kwargs,
    )


def validate_tier_qa(
    provenance: Union[GrimDadMiniProvenance, Dict[str, Any]],
    *,
    title: Optional[str] = None,
    tags: Optional[Sequence[str]] = None,
    shipped_3mf_names: Optional[Sequence[str]] = None,
    base_dir: Optional[Union[str, Path]] = None,
    verify_files_on_disk: bool = False,
) -> Dict[str, Any]:
    """
    Enforce Tier T (`Supportless`) vs Tier D (`FDM` / `0.2mm`) QA acceptance gates
    and clean-room provenance schema integrity (per `GRIMDAD_MINIS_YEAR_PLAN.md` §2.6 & §3).

    Tier D Hard Gates:
      - `support_removal_minutes <= 5.0`
      - `front_face_scars_count == 0`
      - `feature_breakage_count == 0`
      - `printer_tested == True` (and every shipped `.3mf` profile tested)
      - `on_bed_supports_photo` present (real photo on bed with supports attached)
      - `Supportless` / `Support-Free` FORBIDDEN in title and tags
      - `kit_fit_test_passed == True` when `is_split_kit == True`
      - Valid before/after SHA-256 provenance hashes (distinct when `ai_assisted == True`)
      - `vst01_passed == True` and `visual_red_flags_cleared == True`
      - `exclusive_program == False` (Kevin standing rule)
      - `maker_mark_kind` strictly `"grimdad"` or `"unmarked"` (NEVER `"gd"` or `"cd3d"`!)
    """
    prov = (
        provenance
        if isinstance(provenance, GrimDadMiniProvenance)
        else GrimDadMiniProvenance.from_dict(provenance)
    )
    eff_title = title if title is not None else prov.title
    tier = str(prov.print_tier or "").strip().upper()
    errors: List[str] = []
    warnings: List[str] = []
    checks: List[Dict[str, Any]] = []

    def _chk(cid: str, ok: bool, detail: str, *, warn_only: bool = False) -> None:
        status = "PASS" if ok else ("WARN" if warn_only else "FAIL")
        checks.append({"check_id": cid, "status": status, "detail": detail})
        if not ok:
            if warn_only:
                warnings.append(f"{cid}: {detail}")
            else:
                errors.append(f"{cid}: {detail}")

    # 1. Core Identity & Standing Guardrails
    _chk("tier_valid", tier in ("T", "D"), f"print_tier={tier!r} (must be 'T' or 'D')")
    _chk(
        "faction_code_valid",
        prov.faction_code in VALID_FACTION_CODES,
        f"faction_code={prov.faction_code!r} (valid: {sorted(VALID_FACTION_CODES)})",
    )
    _chk(
        "exclusive_off",
        prov.exclusive_program is False,
        "MakerWorld Exclusive Program MUST be OFF (Kevin standing rule 2026-12-28).",
    )
    mk_low = str(prov.maker_mark_kind or "").strip().lower()
    _chk(
        "maker_mark_policy",
        mk_low in ("grimdad", "grimdad_wordmark", "unmarked"),
        f"maker_mark_kind={prov.maker_mark_kind!r} (ONLY full 'grimdad' wordmark or 'unmarked' allowed; NEVER 'gd' or 'cd3d'!).",
    )
    if mk_low in ("grimdad", "grimdad_wordmark") and prov.maker_mark_width_mm is not None:
        _chk(
            "maker_mark_min_width",
            float(prov.maker_mark_width_mm) >= 18.0,
            f"maker_mark_width_mm={prov.maker_mark_width_mm} < 18.0 mm hard floor.",
        )

    # 2. Title & Tags Validation (with Tier enforcement)
    t_res = validate_grimdad_title(eff_title, tier=tier if tier in ("T", "D") else None)
    _chk("title_and_tier_copy", t_res["passed"], "; ".join(t_res["errors"]) if t_res["errors"] else f"OK ({t_res['length']}/50)")
    if tags is not None:
        tag_res = validate_grimdad_tags(tags, tier=tier if tier in ("T", "D") else None)
        _chk("tags_policy", tag_res["passed"], "; ".join(tag_res["errors"]) if tag_res["errors"] else "10/10 tags clean")

    # 3. IP Firewall on Prompts & Reference Sources
    prompt_blob = "\n".join(prov.prompts_used)
    ref_blob = "\n".join(prov.reference_sources)
    p_hits = [h for h in scan_ip_firewall(prompt_blob, surface="ai_prompts") if h["severity"] == "BLOCK"] if prompt_blob else []
    r_hits = [h for h in scan_ip_firewall(ref_blob, surface="reference_sources") if h["severity"] == "BLOCK"] if ref_blob else []
    _chk(
        "clean_room_prompts_and_refs",
        not p_hits and not r_hits,
        "Clean" if (not p_hits and not r_hits) else f"BLOCK hits in prompts/refs: {[h['token_or_rule'] for h in p_hits + r_hits]}",
    )

    # 4. VST-01 Silhouette Test & Visual Red Flags
    _chk(
        "vst01_silhouette_test",
        bool(prov.vst01_passed and prov.vst01_reviewer.strip()),
        f"vst01_passed={prov.vst01_passed}, reviewer={prov.vst01_reviewer!r}",
    )
    _chk(
        "visual_red_flags_cleared",
        bool(prov.visual_red_flags_cleared),
        f"visual_red_flags_cleared={prov.visual_red_flags_cleared}",
    )

    # 5. Before / After SHA-256 Provenance Hashes
    def _validate_hash_entries(entries: List[Dict[str, Any]], label: str) -> Tuple[bool, Set[str], str]:
        if not entries:
            return False, set(), f"{label} list is empty"
        hashes: Set[str] = set()
        for e in entries:
            sha = str(e.get("sha256", "")).strip().lower()
            p_str = str(e.get("path", "")).strip()
            if not p_str or not SHA256_HEX_RE.match(sha):
                return False, hashes, f"{label} entry missing valid path or 64-hex sha256: {e}"
            if verify_files_on_disk and base_dir is not None:
                fp = Path(base_dir) / p_str
                if not fp.is_file():
                    return False, hashes, f"{label} file missing on disk: {fp}"
                actual_sha = compute_file_sha256(fp)["sha256"]
                if actual_sha != sha:
                    return False, hashes, f"{label} SHA-256 mismatch on {p_str}: logged={sha[:12]} vs disk={actual_sha[:12]}"
            hashes.add(sha)
        return True, hashes, f"{len(entries)} file(s) hashed cleanly"

    after_ok, after_hashes, after_msg = _validate_hash_entries(prov.after_cleanup_files, "after_cleanup_files")
    _chk("provenance_after_sha256", after_ok, after_msg)

    if prov.ai_assisted:
        before_ok, before_hashes, before_msg = _validate_hash_entries(prov.before_cleanup_files, "before_cleanup_files")
        _chk("provenance_before_sha256", before_ok, before_msg)
        if before_ok and after_ok:
            distinct = len(after_hashes - before_hashes) > 0
            _chk(
                "provenance_human_cleanup_diff",
                distinct,
                "Before/after SHA-256 hashes differ (proves human cleanup/re-sculpting)"
                if distinct
                else "After-cleanup SHA-256 identical to raw AI before-cleanup output! Raw AI output requires human cleanup/authorship.",
            )
    elif prov.before_cleanup_files:
        before_ok, _, before_msg = _validate_hash_entries(prov.before_cleanup_files, "before_cleanup_files")
        _chk("provenance_before_sha256", before_ok, before_msg)

    # 6. Physical Printer Verification
    _chk(
        "printer_tested",
        bool(prov.printer_tested and prov.tested_printer.strip()),
        f"printer_tested={prov.printer_tested}, printer={prov.tested_printer!r}, nozzle={prov.tested_nozzle_mm}mm",
    )
    if shipped_3mf_names:
        tested_norm = {Path(x).name.lower() for x in prov.tested_profiles}
        untested = [Path(x).name for x in shipped_3mf_names if Path(x).name.lower() not in tested_norm]
        _chk(
            "all_shipped_profiles_tested",
            len(untested) == 0,
            "All shipped .3mf profiles tested" if not untested else f"Untested shipped .3mf profile(s): {untested}",
        )

    # 7. Tier-Specific Acceptance Gates
    if tier == "D":
        _chk(
            "tier_d_support_method",
            prov.support_method in VALID_SUPPORT_METHODS,
            f"support_method={prov.support_method!r} (valid: {sorted(VALID_SUPPORT_METHODS)})",
        )
        rem_ok = prov.support_removal_minutes is not None and 0.0 <= float(prov.support_removal_minutes) <= 5.0
        _chk(
            "tier_d_support_removal_time",
            rem_ok,
            f"support_removal_minutes={prov.support_removal_minutes} (must be <= 5.0 min)",
        )
        scars_ok = prov.front_face_scars_count is not None and int(prov.front_face_scars_count) == 0
        _chk(
            "tier_d_zero_front_face_scars",
            scars_ok,
            f"front_face_scars_count={prov.front_face_scars_count} (must be 0 on face/hands/sigils/front armor)",
        )
        brk_ok = prov.feature_breakage_count is not None and int(prov.feature_breakage_count) == 0
        _chk(
            "tier_d_zero_feature_breakage",
            brk_ok,
            f"feature_breakage_count={prov.feature_breakage_count} (must be 0)",
        )
        photo_ok = bool(prov.on_bed_supports_photo and prov.on_bed_supports_photo.strip())
        if photo_ok and verify_files_on_disk and base_dir is not None:
            photo_ok = (Path(base_dir) / prov.on_bed_supports_photo).is_file()
        _chk(
            "tier_d_on_bed_supports_photo",
            photo_ok,
            f"on_bed_supports_photo={prov.on_bed_supports_photo!r} (real photo with supports attached on bed is REQUIRED)",
        )
        if prov.is_split_kit:
            _chk(
                "tier_d_kit_fit_test",
                prov.kit_fit_test_passed is True,
                f"kit_fit_test_passed={prov.kit_fit_test_passed} (required True for split kits)",
            )
        # Optional volumetric speed check for 0.2mm nozzle
        mvs = prov.support_settings.get("max_volumetric_speed_mm3s")
        if mvs is not None and abs(float(prov.tested_nozzle_mm) - 0.2) < 0.03:
            _chk(
                "tier_d_02mm_volumetric_speed",
                float(mvs) <= 2.0 + 1e-6,
                f"max_volumetric_speed={mvs} mm3/s (Bambu 0.2mm FAQ requires <= 2.0 mm3/s)",
            )
    elif tier == "T":
        _chk(
            "tier_t_no_supports",
            prov.supports_enabled is False,
            f"supports_enabled={prov.supports_enabled} (Tier T MUST be 100% support-free)",
        )
        if not prov.on_bed_supportless_photo:
            _chk(
                "tier_t_on_bed_photo",
                False,
                "Recommended: include raw on-bed supportless proof photo.",
                warn_only=True,
            )

    return {
        "passed": len(errors) == 0,
        "tier": tier,
        "model_id": prov.model_id,
        "checks": checks,
        "errors": errors,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# Drop-In Plugin Hook for `cosplaydad/publishing/audit_rules_v2.py`
# ---------------------------------------------------------------------------


def run_grimdad_audit_v2_plugin(
    report: Any,
    pkg_dir: Path,
    mwr: Path,
    all_copy: str,
    stls: Sequence[Path],
    parsed_3mfs: Sequence[Dict[str, Any]],
    *,
    category: str = "auto",
    provenance_path: Optional[Path] = None,
    title: Optional[str] = None,
    tags: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Drop-in plugin hook for `cosplaydad/publishing/audit_rules_v2.py` (duck-typed
    against `AuditReportV2.add(rule_id, domain, check, copy_claims, actual_value,
    status, note, remediation)`).

    Replaces the legacy inline `TERRAIN_IP_REDLIST` scan on MW_5XX packages with
    the full 375+-token GrimDad IP Firewall + `.3mf` internal object scan +
    optional Tier T/D QA & Provenance check.
    """
    pkg_dir = Path(pkg_dir)
    mwr = Path(mwr)

    all_hits: List[Dict[str, Any]] = []
    # 1. Scan listing & social copy
    all_hits.extend(scan_ip_firewall(all_copy, surface="package_copy"))
    # 2. Scan all package filenames in MakerWorld_Ready/
    if mwr.is_dir():
        for fp in sorted(mwr.rglob("*")):
            if fp.is_file():
                all_hits.extend(scan_ip_firewall(fp.name, surface=f"filename:{fp.name}", is_filename=True))
    # 3. Scan STL filenames
    for sp in stls:
        all_hits.extend(scan_ip_firewall(sp.name, surface=f"stl_filename:{sp.name}", is_filename=True))
    # 4. Scan parsed .3mf object names AND raw .3mf files if on disk
    for t in parsed_3mfs:
        t_path = Path(t["path"]) if t.get("path") else None
        if t_path is not None and t_path.is_file():
            res_3mf = scan_3mf_for_ip(t_path)
            all_hits.extend(res_3mf["block_hits"])
            all_hits.extend(res_3mf["review_hits"])
        else:
            for obj in t.get("objects", []):
                all_hits.extend(
                    scan_ip_firewall(
                        str(obj.get("name", "")),
                        surface=f"3mf_object:{t.get('file', '?')}",
                        is_filename=True,
                    )
                )

    blocks = [h for h in all_hits if h["severity"] == "BLOCK"]
    reviews = [h for h in all_hits if h["severity"] == "REVIEW"]

    if blocks:
        blk_summary = "; ".join(
            f"{h['surface']}:{h['token_or_rule']}({h['matched_text']})" for h in blocks[:8]
        )
        remediation = blocks[0].get("safe_substitute") or "Replace all flagged third-party IP tokens with original GrimDad naming."
        report.add(
            "grimdad_mini_ip_firewall",
            "firewall_sop",
            "GrimDad 375-token IP Firewall (copy, filenames, .3mf objects)",
            "Zero BLOCK/CONTEXT IP hits across all surfaces",
            f"{len(blocks)} BLOCK hit(s), {len(reviews)} REVIEW hit(s): {blk_summary}",
            "FAIL",
            blk_summary,
            remediation,
        )
    elif reviews:
        rev_summary = "; ".join(f"{h['token_or_rule']}({h['matched_text']})" for h in reviews[:6])
        remediation = reviews[0].get("safe_substitute") or "Swap REVIEW terms for safe GrimDad substitutes or get Cooper sign-off."
        report.add(
            "grimdad_mini_ip_firewall",
            "firewall_sop",
            "GrimDad 375-token IP Firewall (copy, filenames, .3mf objects)",
            "Zero BLOCK/CONTEXT IP hits across all surfaces",
            f"0 BLOCK, {len(reviews)} REVIEW warning(s): {rev_summary}",
            "WARN",
            rev_summary,
            remediation,
        )
    else:
        report.add(
            "grimdad_mini_ip_firewall",
            "firewall_sop",
            "GrimDad 375-token IP Firewall (copy, filenames, .3mf objects)",
            "Zero BLOCK/CONTEXT IP hits across all surfaces",
            "0 BLOCK, 0 REVIEW hits (100% IP-clean)",
            "PASS",
        )

    # 5. Tier T / Tier D QA & Provenance check if mini category or provenance.json present
    prov_p = provenance_path or (pkg_dir / "provenance.json")
    is_mini = (category == "mini") or prov_p.is_file() or bool(re.search(r"\bmini(?:ature)?s?\b", pkg_dir.name, re.I))
    tier_res: Optional[Dict[str, Any]] = None
    if is_mini and prov_p.is_file():
        prov = GrimDadMiniProvenance.from_json_file(prov_p)
        shipped = [t.get("file", "") for t in parsed_3mfs if t.get("file")]
        tier_res = validate_tier_qa(
            prov,
            title=title or prov.title,
            tags=tags,
            shipped_3mf_names=shipped,
            base_dir=pkg_dir,
            verify_files_on_disk=False,
        )
        report.add(
            "grimdad_mini_tier_qa",
            "firewall_sop",
            f"GrimDad Tier {tier_res['tier']} QA & Provenance Gate",
            "Tier acceptance checks + VST-01 + before/after SHA-256 + Exclusive OFF",
            "PASS" if tier_res["passed"] else "; ".join(tier_res["errors"]),
            "PASS" if tier_res["passed"] else "FAIL",
            "; ".join(tier_res["errors"]),
            "Resolve all Tier QA / provenance blockers before publishing." if not tier_res["passed"] else "",
        )

    return {
        "block_count": len(blocks),
        "review_count": len(reviews),
        "block_hits": blocks,
        "review_hits": reviews,
        "tier_qa": tier_res,
    }


def _cli(argv: Optional[Sequence[str]] = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(
        prog="grimdad_ip_firewall",
        description="GrimDad 375+-Token IP Firewall, .3mf/Package Scanner & Tier T/D QA Gate",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_txt = sub.add_parser("scan-text", help="Scan a text string for GrimDad IP violations")
    p_txt.add_argument("text")
    p_txt.add_argument("--surface", default="cli")
    p_txt.add_argument("--filename", action="store_true")

    p_3mf = sub.add_parser("scan-3mf", help="Scan a .3mf archive's internal objects/parts/metadata")
    p_3mf.add_argument("path")

    p_pkg = sub.add_parser("scan-pkg", help="Scan an entire GrimDad package directory (read-only)")
    p_pkg.add_argument("path")

    p_prov = sub.add_parser("validate-tier", help="Validate a provenance.json against Tier T/D QA gates")
    p_prov.add_argument("path")

    args = ap.parse_args(argv)
    if args.cmd == "scan-text":
        hits = scan_ip_firewall(args.text, surface=args.surface, is_filename=args.filename)
        blocks = [h for h in hits if h["severity"] == "BLOCK"]
        res = {"passed": len(blocks) == 0, "block_count": len(blocks), "hits": hits}
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.cmd == "scan-3mf":
        res = scan_3mf_for_ip(args.path)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.cmd == "scan-pkg":
        res = scan_package_directory_for_ip(args.path)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    prov = GrimDadMiniProvenance.from_json_file(args.path)
    res = validate_tier_qa(prov)
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(_cli())
