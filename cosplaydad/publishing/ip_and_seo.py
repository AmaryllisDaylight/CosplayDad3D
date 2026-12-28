"""
IP Safety Guardrails & MakerWorld SEO Text Utilities (`cosplaydad.publishing.ip_and_seo`)
=========================================================================================
Extracted from `primed_builder.py` so every MakerWorld publisher, showcase
generator, and social formatter shares ONE canonical IP red-list and title fitter.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# Forbidden IP red-list terms (never permitted in titles, tags, or descriptions)
BANNED_IP_TOKENS: list[str] = [
    "arcane",
    "netflix",
    "fortiche",
    "warhammer",
    "warhammer 40k",
    "40k",
    "age of sigmar",
    "citadel miniatures",
    "citadel paint",
    "space marine",
    "kill team",
    "necromunda",
    "horus heresy",
    "dungeons and dragons",
    "dnd",
    "battletech",
    "disney",
    "star wars",
    "marvel",
    "nintendo",
    "pokemon",
]


def strip_md(text: str) -> str:
    """Remove inline markdown emphasis/code formatting and normalize whitespace."""
    t = re.sub(r"`([^`]+)`", r"\1", text)
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    t = re.sub(r"\*([^*]+)\*", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def pretty_part_name(stl_filename: str, part_id: str = "") -> str:
    """Turn `MW101_C001_H01_Butterfly_DeathFlower_Chest_Brooch_x1_mm.stl` into a readable name."""
    stem = Path(stl_filename).stem
    m = re.match(r"^MW\d+_[A-Z]\d+_[A-Za-z0-9]+_(.+)$", stem)
    core = m.group(1) if m else stem
    core = re.sub(r"_x\d+_mm$", "", core, flags=re.I)
    core = re.sub(r"_mm$", "", core, flags=re.I)
    tokens = core.split("_")
    cleaned: list[str] = []
    for tok in tokens:
        if not tok:
            continue
        if tok in ("HEV", "GLaDOS", "MOLLE", "LED", "USB", "V", "A", "II", "III", "33", "S6"):
            cleaned.append(tok)
        elif re.match(r"^[A-Z][a-z]+[A-Z]", tok):
            parts = re.findall(r"[A-Z][a-z0-9]*|[a-z0-9]+", tok)
            cleaned.extend(parts)
        else:
            cleaned.append(tok)
    return " ".join(cleaned).strip()


def resolve_specific_franchise(manifest: dict[str, Any]) -> tuple[str, str, str]:
    """Return `(game_specific, game_short, rights_holder_clean)` cleanly for combo series."""
    game = str(manifest.get("game", "")).strip()
    char = str(manifest.get("character", "")).strip()
    rights = str(manifest.get("rights_holder", "")).strip()
    sc = str(manifest.get("series_code", "")).strip()

    if sc == "MW_112":
        if "Cyberpunk" in char or "V (" in char or manifest.get("slug") == "V_Cyberpunk":
            return "Cyberpunk 2077", "Cyberpunk 2077", "CD Projekt Red"
        if "Witcher" in char or "Geralt" in char:
            return "The Witcher 3: Wild Hunt", "Witcher 3", "CD Projekt Red"
    if sc == "MW_117":
        if "Half-Life" in char or "Gordon" in char or "Alyx" in char:
            return "Half-Life 2", "Half-Life 2", "Valve"
        if "Portal" in char or "GLaDOS" in char or "Wheatley" in char:
            return "Portal / Portal 2", "Portal 2", "Valve"
        if "TF2" in char or "Team Fortress" in char:
            return "Team Fortress 2", "TF2", "Valve"
        if "Warframe" in char:
            return "Warframe", "Warframe", "Digital Extremes"
    if sc == "MW_114":
        if "Silksong" in char:
            return "Hollow Knight: Silksong", "Silksong", "Team Cherry"
        return "Hollow Knight", "Hollow Knight", "Team Cherry"
    if sc == "MW_113":
        if "Hades II" in char:
            return "Hades II", "Hades II", "Supergiant Games"
        return "Hades", "Hades", "Supergiant Games"

    short_map = {
        "Honkai: Star Rail": "HSR",
        "Blue Archive": "Blue Archive",
        "Zenless Zone Zero": "ZZZ",
        "Wuthering Waves": "WuWa",
        "Arknights & Arknights: Endfield": "Arknights",
        "Honkai Impact 3rd": "HI3",
        "Clair Obscur: Expedition 33": "Expedition 33",
        "Goddess of Victory: NIKKE": "NIKKE",
        "Azur Lane (Default Naval Uniforms Only)": "Azur Lane",
        "Azur Lane (Naval/Oath Default)": "Azur Lane",
        "Hollow Knight & Silksong": "Hollow Knight",
        "Limbus Company": "Limbus Co",
        "Touhou Project": "Touhou",
        "Warframe & Valve (TF2 / Portal)": "Warframe/Valve",
        "Valorant": "Valorant",
        "League of Legends (Game Canon)": "LoL",
        "League of Legends": "LoL",
    }
    return game, short_map.get(game, game), rights


def clean_character_short(character_full: str, slug: str) -> str:
    base = re.sub(r"\s*\([^)]*\)\s*$", "", character_full).strip()
    if base == "V":
        return "V (Cyberpunk 2077)"
    if base == "Cartethyia / Fleurdelys":
        return "Cartethyia & Fleurdelys"
    return base or slug.replace("_", " ")


def assert_ip_safe(text: str, context_label: str) -> None:
    low = text.lower()
    for banned in BANNED_IP_TOKENS:
        if re.search(rf"(?<![a-z0-9]){re.escape(banned)}(?![a-z0-9])", low):
            raise ValueError(f"Forbidden IP token '{banned}' detected in {context_label}: {text}")


def fit_50(candidate: str) -> str:
    s = re.sub(r"\s+", " ", candidate).strip()
    if len(s) <= 50:
        return s
    cut = s[:50].rsplit(" ", 1)[0].rstrip(" -:&,|/")
    return cut


_GRIMDAD_FIREWALL_EXPORTS = frozenset(
    {
        "GrimDadMiniProvenance",
        "assert_grimdad_ip_safe",
        "load_firewall_spec",
        "normalize_for_ip_scan",
        "run_grimdad_audit_v2_plugin",
        "scan_3mf_for_ip",
        "scan_docx_for_ip",
        "scan_ip_firewall",
        "scan_package_directory_for_ip",
        "validate_tier_qa",
    }
)


def __getattr__(name: str) -> Any:
    if name in _GRIMDAD_FIREWALL_EXPORTS:
        from cosplaydad.publishing import grimdad_ip_firewall as _gif

        val = getattr(_gif, name)
        globals()[name] = val
        return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
