"""
`ArmorDNA`, `StaffDNA`, `SuitDNA` & `ForgeItemSpec` Unified Schemas
====================================================================
Unifies BOTH asset sources under one clean contract for the Forge Engine & PWA:
  - `programmatic` : Parametric V3–V8 Armor, Multi-Slot Pauldron/Cuirass/Greave/Helmet,
                     and `MW_42` Modular EmberCore Staffs.
  - `mesh`         : Strictly read-only processed catalog meshes (`MW_01`–`MW_225`)
                     with segmented anatomical refitting & un-deformed hardware bores.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import random
from typing import Any, Dict, List, Optional, Tuple


# Canonical 8 Equipment Dock Slots
EQUIPMENT_SLOTS: Tuple[str, ...] = (
    "helmet",
    "shoulders",
    "chest",
    "bracers",
    "belt",
    "greaves",
    "right_hand",
    "left_hand",
)


# 15 Curated Programmatic Style Themes wired to existing V5/V6/V7/V8/V11/V14/V15 SDKs
THEME_REGISTRY: Dict[str, Dict[str, Any]] = {
    "v8_parry_fin": {
        "label": "V8 Parry-Fin",
        "family": "V8 Non-Planar",
        "engine": "v8",
        "supports_embercore": True,
        "default_embercore": False,
        "accent": "#38bdf8",
        "summary": "Asymmetric soaring saber parry-wing with parabolic deflection ribs & blind inner-bore straps.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet"],
        "defaults": {"flare": 0.72, "openwork": 0.25, "clay_melt": 0.0, "tier_count": 1},
    },
    "v8_lobster_lames": {
        "label": "V8 Lobster Lames",
        "family": "V8 Non-Planar",
        "engine": "v8",
        "supports_embercore": True,
        "default_embercore": False,
        "accent": "#60a5fa",
        "summary": "Stepped overlapping gothic ogee armor lames, serrated cusp fangs & diamond spine keel.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet"],
        "defaults": {"flare": 0.60, "openwork": 0.20, "clay_melt": 0.0, "tier_count": 3},
    },
    "v8_gothic_trident": {
        "label": "V8 Gothic Trident",
        "family": "V8 Non-Planar",
        "engine": "v8",
        "supports_embercore": True,
        "default_embercore": True,
        "accent": "#f97316",
        "summary": "3-prong Gothic trident crown, pinched bat-wing waist, sunken concave fullers & knuckle pike.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet"],
        "defaults": {"flare": 0.80, "openwork": 0.35, "clay_melt": 0.0, "tier_count": 2},
    },
    "v7_celtic_plait": {
        "label": "V7 Celtic Plait",
        "family": "V7 Celtic Weave",
        "engine": "v7",
        "supports_embercore": True,
        "default_embercore": False,
        "accent": "#10b981",
        "summary": "Endless double-grooved ±45° Darboux basket-plait weave framed by peaked V-chevron clamping straps.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet"],
        "defaults": {"flare": 0.45, "openwork": 0.28, "clay_melt": 0.0, "tier_count": 2},
    },
    "v7_triquetra_lames": {
        "label": "V7 Triquetra Lames",
        "family": "V7 Celtic Weave",
        "engine": "v7",
        "supports_embercore": True,
        "default_embercore": True,
        "accent": "#34d399",
        "summary": "Pointed Gothic escutcheon crown with ringed Irish Triquetra trinity knots across shingled V-lames.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet"],
        "defaults": {"flare": 0.55, "openwork": 0.38, "clay_melt": 0.0, "tier_count": 3},
    },
    "v5_druid_heartwood": {
        "label": "V5 Druid Heartwood",
        "family": "V5 Organic",
        "engine": "v6_druid",
        "supports_embercore": True,
        "default_embercore": False,
        "accent": "#84cc16",
        "summary": "Carved split-timber cheek planks, braided Y-trunk, Mycena toadstools & oak/fern crown.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet"],
        "defaults": {"flare": 0.50, "openwork": 0.30, "clay_melt": 0.35, "tier_count": 1},
    },
    "v5_abyssal_kraken": {
        "label": "V5 Abyssal Kraken",
        "family": "V5 Organic",
        "engine": "v5",
        "supports_embercore": True,
        "default_embercore": True,
        "accent": "#06b6d4",
        "summary": "Rippled abyssal sea-stone with sweeping cephalopod ribs & hollow suction-cup relief.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves"],
        "defaults": {"flare": 0.65, "openwork": 0.42, "clay_melt": 0.40, "tier_count": 2},
    },
    "v5_striking_cobra": {
        "label": "V5 Striking Cobra",
        "family": "V5 Organic",
        "engine": "v5",
        "supports_embercore": True,
        "default_embercore": False,
        "accent": "#eab308",
        "summary": "Recessed scale-mail armor channels crowned by a flared dorsal cobra hood ridge.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves"],
        "defaults": {"flare": 0.62, "openwork": 0.25, "clay_melt": 0.25, "tier_count": 2},
    },
    "v5_crystal_shaman": {
        "label": "V5 Crystal Shaman",
        "family": "V5 Organic",
        "engine": "v5",
        "supports_embercore": True,
        "default_embercore": True,
        "accent": "#a78bfa",
        "summary": "Quartz crystal spires emerging from carved basalt clefts with backlit EmberCore seams.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet"],
        "defaults": {"flare": 0.70, "openwork": 0.44, "clay_melt": 0.15, "tier_count": 2},
    },
    "v5_necro_ossuary": {
        "label": "V5 Necro Ossuary",
        "family": "V5 Organic",
        "engine": "v5",
        "supports_embercore": True,
        "default_embercore": True,
        "accent": "#f43f5e",
        "summary": "Sunken rib-arch ossuary vaulting, bone-ridge spine keels & glowing soul-ember slits.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet"],
        "defaults": {"flare": 0.68, "openwork": 0.40, "clay_melt": 0.30, "tier_count": 2},
    },
    "v5_yggdrasil_runic": {
        "label": "V5 Yggdrasil Runic",
        "family": "V5 Organic",
        "engine": "v5",
        "supports_embercore": True,
        "default_embercore": True,
        "accent": "#22d3ee",
        "summary": "Nordic world-tree boughs with chiseled Elder Futhark rune bands & Voronoi hammer-peen.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet", "right_hand"],
        "defaults": {"flare": 0.55, "openwork": 0.34, "clay_melt": 0.10, "tier_count": 2},
    },
    "v6_carian_cathedral": {
        "label": "Carian Cathedral",
        "family": "Gothic / Spire",
        "engine": "gothic",
        "supports_embercore": True,
        "default_embercore": True,
        "accent": "#93c5fd",
        "summary": "Pointed lancet rose-window filigree, flying buttress ribs & steep gravity-safe keels.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet", "right_hand"],
        "defaults": {"flare": 0.64, "openwork": 0.45, "clay_melt": 0.0, "tier_count": 2},
    },
    "v6_draconic_furnace": {
        "label": "Draconic Furnace",
        "family": "Gothic / Spire",
        "engine": "gothic",
        "supports_embercore": True,
        "default_embercore": True,
        "accent": "#fb923c",
        "summary": "Overlapping volcanic dragon-scale lames & furnace vents glowing with molten amber.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet", "right_hand"],
        "defaults": {"flare": 0.78, "openwork": 0.40, "clay_melt": 0.0, "tier_count": 3},
    },
    "v14_scifi_mecha": {
        "label": "Sci-Fi Mecha",
        "family": "Hard-Surface",
        "engine": "scifi",
        "supports_embercore": True,
        "default_embercore": True,
        "accent": "#38bdf8",
        "summary": "Concentric CNC armor panels, cryo-fin vents, hex-bolt chamfers & plasma conduit slits.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet", "right_hand"],
        "defaults": {"flare": 0.48, "openwork": 0.36, "clay_melt": 0.0, "tier_count": 2},
    },
    "v11_steampunk_clockwork": {
        "label": "Steampunk Clockwork",
        "family": "Hard-Surface",
        "engine": "steampunk",
        "supports_embercore": True,
        "default_embercore": True,
        "accent": "#d97706",
        "summary": "Riveted brass boiler plates, involute gear medallions, copper conduit ribs & pressure bezels.",
        "slot_support": ["bracers", "shoulders", "chest", "greaves", "helmet", "right_hand"],
        "defaults": {"flare": 0.52, "openwork": 0.32, "clay_melt": 0.0, "tier_count": 2},
    },
}


@dataclass
class ArmorDNA:
    """Complete parametric recipe for a single programmatic wearable armor piece."""

    slot: str = "bracers"
    theme: str = "v8_parry_fin"
    embercore_mode: bool = False
    silhouette_flare: float = 0.72       # 0.0..1.0
    openwork_glow: float = 0.35          # 0.0..0.55
    clay_melt: float = 0.0               # 0.0..1.0 (OpenVDB smoothing pass)
    tier_count: int = 2                  # 1..3 overlapping armor tiers/lames
    seed: int = 42
    mirror_side: str = "right"           # right | left | both
    locked: bool = False
    staff_recipe: Optional[Dict[str, Any]] = None

    def clamped(self) -> "ArmorDNA":
        slot = self.slot if self.slot in EQUIPMENT_SLOTS else "bracers"
        theme = self.theme if self.theme in THEME_REGISTRY else "v8_parry_fin"
        side = self.mirror_side if self.mirror_side in ("right", "left", "both") else "right"
        return ArmorDNA(
            slot=slot,
            theme=theme,
            embercore_mode=bool(self.embercore_mode),
            silhouette_flare=max(0.0, min(1.0, float(self.silhouette_flare))),
            openwork_glow=max(0.0, min(0.55, float(self.openwork_glow))),
            clay_melt=max(0.0, min(1.0, float(self.clay_melt))),
            tier_count=max(1, min(3, int(round(self.tier_count)))),
            seed=max(0, min(999999, int(self.seed))),
            mirror_side=side,
            locked=bool(self.locked),
            staff_recipe=dict(self.staff_recipe) if isinstance(self.staff_recipe, dict) else None,
        )

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self.clamped())
        d["silhouette_flare"] = round(d["silhouette_flare"], 3)
        d["openwork_glow"] = round(d["openwork_glow"], 3)
        d["clay_melt"] = round(d["clay_melt"], 3)
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ArmorDNA":
        valid = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in (data or {}).items() if k in valid}).clamped()


@dataclass
class StaffDNA:
    """Parametric recipe for a modular `MW_42` EmberCore staff scaled to wearer height."""

    theme: str = "v6_carian_cathedral"
    embercore_mode: bool = True
    grip_safe: bool = True
    section_count: int = 5
    crown_style: str = "lancet_spire"    # lancet_spire | orb_cage | crescent_halberd | druid_antler
    seed: int = 108

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SuitDNA:
    """Complete multi-slot outfit state stored in Firestore Vault."""

    name: str = "Custom EmberCore Loadout"
    slots: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "slots": self.slots}


@dataclass
class ForgeItemSpec:
    """Unified catalog card schema for BOTH Programmatic & Processed Mesh items."""

    id: str
    title: str
    source_type: str                     # "programmatic" | "mesh"
    category: str                        # "Armor" | "Staffs" | "Weapons" | "Masks" | "EmberCore"
    slot: str
    badge: str                           # e.g. "V8" | "MW_46AL"
    summary: str
    theme: Optional[str] = None
    mw_code: Optional[str] = None
    preview_glb: Optional[str] = None
    preview_thumb: Optional[str] = None
    supports_embercore: bool = True
    locked_readonly: bool = False
    default_dna: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def randomize_dna(
    slot: str = "bracers",
    seed: Optional[int] = None,
    locks: Optional[Dict[str, Any]] = None,
    current: Optional[ArmorDNA] = None,
) -> ArmorDNA:
    """
    Generate a tasteful, printable `ArmorDNA` obeying V5/V6/V7/V8 Sweetspot Laws:
      - Keeps quiet framing rest zones (caps `openwork_glow` <= 0.48)
      - Matches valid themes to slot
      - Preserves any user-locked fields (`theme`, `embercore_mode`, `mirror_side`, etc.)
    """
    rng = random.Random(seed if seed is not None else random.randint(1000, 999999))
    locks = locks or {}
    base = current.clamped() if current else ArmorDNA(slot=slot)

    eligible_themes = [
        k for k, v in THEME_REGISTRY.items()
        if slot in v.get("slot_support", [])
    ] or list(THEME_REGISTRY.keys())

    theme = base.theme if locks.get("theme") else rng.choice(eligible_themes)
    meta = THEME_REGISTRY[theme]
    ember = base.embercore_mode if locks.get("embercore_mode") else rng.choice([True, False, bool(meta["default_embercore"])])
    flare = base.silhouette_flare if locks.get("silhouette_flare") else round(rng.uniform(0.32, 0.90), 2)
    openwork = base.openwork_glow if locks.get("openwork_glow") else (round(rng.uniform(0.22, 0.46), 2) if ember else round(rng.uniform(0.08, 0.24), 2))
    clay_melt = base.clay_melt if locks.get("clay_melt") else (round(rng.uniform(0.10, 0.45), 2) if meta["engine"] in ("v5", "v6_druid") else 0.0)
    tiers = base.tier_count if locks.get("tier_count") else rng.choice([1, 2, 3])
    new_seed = seed if seed is not None else rng.randint(1, 999999)

    return ArmorDNA(
        slot=slot,
        theme=theme,
        embercore_mode=ember,
        silhouette_flare=flare,
        openwork_glow=openwork,
        clay_melt=clay_melt,
        tier_count=tiers,
        seed=new_seed,
        mirror_side=base.mirror_side,
        locked=base.locked,
    ).clamped()
