#!/usr/bin/env python3
"""
AutoLab Terrain v2.0 — Any-Photo-to-Terrain Blueprint Compiler (`cosplaydad.labs.autolab.terrain_compiler`)
===========================================================================================================
Upgrades `cd3d autolab build <any_photo> --domain terrain --archetype auto` from hardcoded archetype
selection into an intelligent zero-GPU CV architectural blueprint compiler!

Pipeline:
  1. Extracts a rich zero-GPU OpenCV/NumPy visual signature from ANY reference photo:
       - Foreground aspect ratio (W/H), fill compactness, top-heavy mass distribution
       - Skyline jaggedness, peak count, left-vs-right asymmetry
       - Gradient orientation spectrum (orthogonal 0/90 industrial vs diagonal 35-55 Gothic/organic)
       - Internal pierced void ratio (arches/windows/grates) & Laplacian texture roughness
       - Optional color material cues (warm earth/mud vs neutral stone vs metallic rust)
  2. Scores every archetype in the 20+ Grimdark Terrain Registry (`TERRAIN_ARCHETYPES`) using
     transparent multi-feature similarity + optional user text hint (`--hint`), ranking top-3 matches.
  3. Compiles a deterministic `TerrainBlueprint`:
       - Target archetype, Bambu bed profile (`a1_mini` / `standard`), multi-body flag
       - Gameplay balcony audit spec (`expected_balcony_z_mm`, `min_balcony_base_mm`)
       - C++ Surface Weathering material & amplitude (`limestone` / `cast_ferrocrete` /
         `weathered_timber` / `battle_mud` / `none`) calibrated from image roughness
       - Recommended Bambu `.3mf` print profile (`terrain_standard`, `terrain_fuzzy_concrete`, etc.)
       - IP-firewall clean metadata check (`audit_terrain_ip_metadata`)
  4. Optionally verifies carved underside Foundry Shield geometry (`COSPLAY / DAD 3D`) directly
     on the exported STL (`verify_underside_foundry_shield`).
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np

from cosplaydad.cad.concept_mask import extract_concept_mask
from cosplaydad.cad.parts.terrain_forge import TERRAIN_ARCHETYPES
from cosplaydad.cad.parts.terrain_kits import TERRAIN_KIT_CATALOG
from cosplaydad.cad.terrain_audit import audit_terrain_ip_metadata


@dataclass(frozen=True)
class ArchetypeProfile:
    slug: str
    title: str
    genre: str
    bed: str
    allow_multi_body: bool
    balcony_z_mm: Optional[float]
    min_base_mm: float
    # Visual prototype vector targets:
    aspect_target: float           # W / H
    fill_target: float             # foreground fill inside bbox
    top_heavy_target: float        # upper / lower mass
    jagged_target: float           # skyline roughness [0..1]
    ortho_target: float            # orthogonal 0/90 edge fraction [0..1]
    void_target: float             # internal pierced hole ratio [0..0.35]
    default_weathering: str        # none | limestone | cast_ferrocrete | weathered_timber | battle_mud
    pre_weathered: bool            # True if kit already runs its own C++ sculpting pass
    print_profile: str             # pack_3mf profile name
    keywords: Tuple[str, ...]


# Complete calibrated feature table covering ALL Wave 1 + Wave 2 (20 archetypes!)
ARCHETYPE_PROFILES: Dict[str, ArchetypeProfile] = {
    "two_storey_corner": ArchetypeProfile(
        "two_storey_corner", "Two-Storey Gothic Corner Ruin", "gothic_ruin", "a1_mini", False, 76.2, 40.0,
        1.15, 0.56, 0.48, 0.36, 0.56, 0.12, "limestone", False, "terrain_standard",
        ("corner", "two storey", "two-storey", "2 storey", "ruin", "l-ruin", "building", "gothic"),
    ),
    "single_storey_corners": ArchetypeProfile(
        "single_storey_corners", "Single-Storey Ruined Corner Set", "gothic_ruin", "a1_mini", True, None, 32.0,
        1.75, 0.42, 0.42, 0.40, 0.52, 0.14, "limestone", False, "terrain_standard",
        ("single storey", "single-storey", "1 storey", "low ruin", "ruin pair", "broken wall"),
    ),
    "tombstone_pack": ArchetypeProfile(
        "tombstone_pack", "Weathered Graveyard Tombstone Pack", "scatter", "a1_mini", True, None, 25.0,
        2.10, 0.50, 0.55, 0.28, 0.58, 0.02, "limestone", False, "terrain_scatter_fine",
        ("tombstone", "grave", "gravestone", "headstone", "cemetery", "crypt", "spooky"),
    ),
    "scrap_substation": ArchetypeProfile(
        "scrap_substation", "Industrial Scrap Arc-Capacitor Substation", "industrial", "a1_mini", False, None, 32.0,
        1.05, 0.54, 0.42, 0.34, 0.62, 0.04, "none", False, "terrain_standard",
        ("substation", "generator", "tesla", "coil", "power", "scrap", "reactor", "pylon"),
    ),
    "armored_cargo_container": ArchetypeProfile(
        "armored_cargo_container", "Armored Grimdark Cargo Container", "industrial", "a1_mini", False, None, 50.0,
        1.75, 0.78, 0.85, 0.10, 0.74, 0.01, "none", False, "terrain_standard",
        ("container", "shipping", "cargo", "crate", "box", "freight", "munitorum"),
    ),
    "shell_impact_crater": ArchetypeProfile(
        "shell_impact_crater", "Artillery Shell Impact Crater", "trench_earth", "a1_mini", False, None, 50.0,
        2.45, 0.56, 0.25, 0.30, 0.24, 0.01, "battle_mud", True, "terrain_standard",
        ("crater", "shell", "blast", "impact", "bomb", "explosion", "mud hole"),
    ),
    "broken_monolith_cross": ArchetypeProfile(
        "broken_monolith_cross", "Shattered Gothic Monolith Cross", "gothic_scatter", "a1_mini", False, None, 32.0,
        0.65, 0.38, 0.62, 0.44, 0.46, 0.06, "limestone", False, "terrain_standard",
        ("cross", "monolith", "shrine", "statue", "crucifix", "obelisk", "memorial"),
    ),
    "defensive_bastion_barricades": ArchetypeProfile(
        "defensive_bastion_barricades", "Defensive Bastion Platform & Barricades", "fortification", "standard", True, None, 50.0,
        1.85, 0.54, 0.36, 0.24, 0.58, 0.03, "cast_ferrocrete", False, "terrain_fuzzy_concrete",
        ("barricade", "barrier", "aegis", "sandbag", "defense", "defence", "bastion", "jersey"),
    ),
    "octagonal_watchtower": ArchetypeProfile(
        "octagonal_watchtower", "Stackable Octagonal Gothic Watchtower", "tower", "a1_mini", True, 152.4, 40.0,
        0.72, 0.68, 0.78, 0.22, 0.60, 0.08, "limestone", False, "terrain_standard",
        ("tower", "watchtower", "turret", "octagon", "keep", "bunker tower", "stackable"),
    ),
    "siege_firing_platform": ArchetypeProfile(
        "siege_firing_platform", "Brutalist Concrete Siege Firing Platform", "fortification", "a1_mini", False, 34.0, 50.0,
        1.65, 0.72, 0.52, 0.16, 0.68, 0.02, "cast_ferrocrete", False, "terrain_fuzzy_concrete",
        ("platform", "firing", "artillery", "gun emplacement", "bunker", "concrete", "pillbox", "pad"),
    ),
    "cathedral_gothic_alpha_ruin": ArchetypeProfile(
        "cathedral_gothic_alpha_ruin", "Grand Gothic Cathedral Corner Ruin", "gothic_ruin", "standard", False, 76.2, 50.0,
        0.94, 0.50, 0.44, 0.48, 0.48, 0.18, "limestone", False, "terrain_standard",
        ("cathedral", "church", "abbey", "basilica", "grand ruin", "flying buttress", "spire", "alpha"),
    ),
    "ruined_brick_killzone_wall": ArchetypeProfile(
        "ruined_brick_killzone_wall", "Urban Ruined Brick Killzone Wall", "urban_ruin", "a1_mini", False, None, 32.0,
        1.55, 0.52, 0.40, 0.46, 0.62, 0.09, "limestone", False, "terrain_standard",
        ("brick", "stucco", "urban", "killzone", "city wall", "rubble wall", "rebar"),
    ),
    "ruined_medieval_stone_arch": ArchetypeProfile(
        "ruined_medieval_stone_arch", "Forgotten Fieldstone Gateway Arch", "gothic_ruin", "a1_mini", False, None, 32.0,
        1.08, 0.52, 0.50, 0.38, 0.42, 0.18, "limestone", True, "terrain_standard",
        ("arch", "archway", "gateway", "gate", "medieval", "fieldstone", "stone arch", "forgotten"),
    ),
    "modular_trench_block_tile": ArchetypeProfile(
        "modular_trench_block_tile", "6x6 Modular Trench Block Tile", "trench", "a1_mini", False, None, 50.0,
        1.48, 0.68, 0.46, 0.24, 0.44, 0.02, "battle_mud", True, "terrain_standard",
        ("trench", "duckboard", "trench block", "ww1", "wwi", "mud trench", "parapet", "fire step"),
    ),
    "openlock_trench_dugout": ArchetypeProfile(
        "openlock_trench_dugout", "6x6 OpenLOCK Trench Dugout & Breastwork", "trench", "a1_mini", False, None, 50.0,
        1.45, 0.66, 0.48, 0.28, 0.40, 0.04, "battle_mud", True, "terrain_standard",
        ("dugout", "openlock trench", "trench bunker", "breastwork", "elephant iron", "foxhole"),
    ),
    "hive_zone_walls_and_doors": ArchetypeProfile(
        "hive_zone_walls_and_doors", "Industrial Bulkhead Walls & Blast Door", "industrial_zone", "standard", True, None, 32.0,
        1.90, 0.56, 0.66, 0.18, 0.78, 0.06, "none", False, "terrain_standard",
        ("bulkhead", "blast door", "hive", "corridor", "boarding", "sci-fi wall", "zone", "door"),
    ),
    "tileable_industrial_floor_grid": ArchetypeProfile(
        "tileable_industrial_floor_grid", "Tileable Industrial Grate Deck Grid", "floor_grid", "standard", True, None, 50.0,
        1.95, 0.78, 0.76, 0.08, 0.84, 0.05, "none", False, "terrain_standard",
        ("floor", "grid", "tile", "grate", "deck", "tileable", "boarding floor", "walkway"),
    ),
    "gothic_bridge_tower_arch": ArchetypeProfile(
        "gothic_bridge_tower_arch", "Monumental Gothic Spanning Bridge & Tower", "gothic_bridge", "standard", False, 76.2, 50.0,
        1.12, 0.50, 0.46, 0.42, 0.46, 0.20, "limestone", True, "terrain_standard",
        ("bridge", "viaduct", "gatehouse", "aqueduct", "overpass", "span", "melassa", "tower arch"),
    ),
    "foldable_wtc_two_storey_ruin": ArchetypeProfile(
        "foldable_wtc_two_storey_ruin", "Print-In-Place Foldable Tournament Ruin", "tournament_ruin", "a1_mini", True, 76.2, 40.0,
        1.10, 0.52, 0.46, 0.34, 0.54, 0.14, "limestone", True, "terrain_standard",
        ("foldable", "folding", "hinge", "hinged", "wtc", "tournament", "collapsible", "travel"),
    ),
    "trench_90deg_corner_tile": ArchetypeProfile(
        "trench_90deg_corner_tile", "6x6 Modular 90-Deg Trench Corner & MG Pillbox", "trench", "a1_mini", False, None, 50.0,
        1.46, 0.68, 0.50, 0.25, 0.46, 0.03, "cast_ferrocrete", True, "terrain_standard",
        ("trench corner", "90 deg trench", "pillbox", "mg bunker", "traverse", "corner trench"),
    ),
    "trench_t_junction_strongpoint": ArchetypeProfile(
        "trench_t_junction_strongpoint", "6x6 Modular Trench T-Junction Strongpoint", "trench", "a1_mini", False, None, 60.0,
        1.46, 0.66, 0.48, 0.26, 0.44, 0.04, "battle_mud", True, "terrain_standard",
        ("t-junction", "t junction", "mortar pit", "strongpoint", "command trench", "intersection"),
    ),
    "trench_assault_bridge_tile": ArchetypeProfile(
        "trench_assault_bridge_tile", "6x6 Trench Culvert & Drop-In Assault Bridge", "trench", "a1_mini", True, 50.0, 50.0,
        1.48, 0.67, 0.52, 0.22, 0.56, 0.05, "cast_ferrocrete", True, "terrain_standard",
        ("trench bridge", "assault bridge", "culvert", "crossing", "bridge tile"),
    ),
    # FoldForge 15-Series (F01-F15) Print-In-Place Foldable Single-Plate Archetypes
    "foldable_cathedral_transept_accordion": ArchetypeProfile(
        "foldable_cathedral_transept_accordion", "3-Wing Z-Fold Gothic Cathedral Transept", "foldable_gothic", "standard", True, 76.2, 40.0,
        1.05, 0.50, 0.48, 0.42, 0.50, 0.18, "limestone", True, "terrain_standard",
        ("z-fold", "accordion cathedral", "transept", "foldable cathedral", "rose window"),
    ),
    "foldable_gothic_belltower_4wall": ArchetypeProfile(
        "foldable_gothic_belltower_4wall", "4-Wall Collapsible Gothic Belfry Tower", "foldable_gothic", "standard", True, 152.4, 40.0,
        0.62, 0.68, 0.80, 0.22, 0.60, 0.10, "limestone", True, "terrain_standard",
        ("foldable tower", "collapsible tower", "4-wall tower", "belfry", "watchtower"),
    ),
    "foldable_ossarium_arch_gate": ArchetypeProfile(
        "foldable_ossarium_arch_gate", "Clamshell Folding Ossuary Gateway Arch", "foldable_gothic", "standard", True, None, 40.0,
        1.55, 0.48, 0.46, 0.36, 0.46, 0.20, "limestone", True, "terrain_standard",
        ("clamshell", "ossuary gate", "foldable arch", "foldable gate", "archway"),
    ),
    "foldable_reactor_manifold_bunker": ArchetypeProfile(
        "foldable_reactor_manifold_bunker", "Hex-Wrap Folding Reactor Bastion Bunker", "foldable_industrial", "standard", True, 52.0, 40.0,
        1.82, 0.64, 0.56, 0.16, 0.72, 0.04, "none", True, "terrain_standard",
        ("foldable bunker", "reactor bastion", "hex-wrap", "manifold bunker"),
    ),
    "foldable_promethium_gantry_bridge": ArchetypeProfile(
        "foldable_promethium_gantry_bridge", "3-Span Folding Industrial Gantry Bridge", "foldable_industrial", "standard", True, 76.2, 40.0,
        2.35, 0.46, 0.54, 0.22, 0.76, 0.16, "none", True, "terrain_standard",
        ("foldable bridge", "gantry", "catwalk", "pipe bridge", "overpass"),
    ),
    "foldable_armored_cargo_depot": ArchetypeProfile(
        "foldable_armored_cargo_depot", "Pop-Open Hinged Armored Cargo Depot", "foldable_industrial", "standard", True, 60.0, 50.0,
        1.85, 0.76, 0.80, 0.10, 0.78, 0.02, "none", True, "terrain_standard",
        ("pop-open", "hinged container", "foldable container", "cargo depot", "command vault"),
    ),
    "foldable_trench_firebay_zigzag": ArchetypeProfile(
        "foldable_trench_firebay_zigzag", "3-Panel Zig-Zag Folding Trench Parapet", "foldable_trench", "standard", True, None, 32.0,
        2.15, 0.54, 0.42, 0.28, 0.48, 0.03, "battle_mud", True, "terrain_standard",
        ("zig-zag trench", "foldable trench", "trench parapet", "accordion trench"),
    ),
    "foldable_artillery_gun_pit": ArchetypeProfile(
        "foldable_artillery_gun_pit", "4-Wall Folding Concrete Artillery Gun Pit", "foldable_trench", "standard", True, None, 60.0,
        2.10, 0.62, 0.44, 0.22, 0.54, 0.04, "cast_ferrocrete", True, "terrain_standard",
        ("gun pit", "artillery pit", "howitzer", "foldable pit", "turntable"),
    ),
    "foldable_trench_bunker_gatehouse": ArchetypeProfile(
        "foldable_trench_bunker_gatehouse", "Bi-Fold Elephant-Iron Trench Redoubt", "foldable_trench", "standard", True, 56.0, 50.0,
        1.75, 0.66, 0.54, 0.24, 0.56, 0.05, "cast_ferrocrete", True, "terrain_standard",
        ("trench redoubt", "foldable dugout", "elephant iron bunker", "bi-fold bunker"),
    ),
    "foldable_shattered_brick_corner": ArchetypeProfile(
        "foldable_shattered_brick_corner", "Bi-Fold Urban Ruined Brick Corner", "foldable_urban", "standard", True, 76.2, 50.0,
        1.02, 0.48, 0.44, 0.44, 0.64, 0.14, "limestone", True, "terrain_standard",
        ("foldable brick", "downspout", "urban corner", "apartment ruin"),
    ),
    "foldable_brutalist_flak_redoubt": ArchetypeProfile(
        "foldable_brutalist_flak_redoubt", "Twin-Wing Folding Brutalist Flak Bunker", "foldable_urban", "standard", True, 76.2, 50.0,
        1.92, 0.68, 0.58, 0.16, 0.72, 0.05, "cast_ferrocrete", True, "terrain_standard",
        ("flak bunker", "flak tower", "brutalist bunker", "aa deck", "twin-wing"),
    ),
    "foldable_sewer_sluice_overpass": ArchetypeProfile(
        "foldable_sewer_sluice_overpass", "Hinged Urban Sluice Culvert Overpass", "foldable_urban", "standard", True, 60.0, 50.0,
        1.95, 0.58, 0.52, 0.24, 0.58, 0.14, "limestone", True, "terrain_standard",
        ("sewer", "sluice", "cobbled overpass", "culvert bridge", "canal"),
    ),
    "foldable_obsidian_obelisk_shrine": ArchetypeProfile(
        "foldable_obsidian_obelisk_shrine", "Triptych Folding Gothic Monolith Shrine", "foldable_wildcard", "standard", True, None, 40.0,
        0.78, 0.44, 0.52, 0.46, 0.46, 0.12, "limestone", True, "terrain_standard",
        ("triptych", "obelisk", "reliquary shrine", "monolith shrine", "altarpiece"),
    ),
    "foldable_fortified_barricade_chain": ArchetypeProfile(
        "foldable_fortified_barricade_chain", "4-Link Serpentine Folding Defense Wall", "foldable_wildcard", "standard", True, None, 32.0,
        2.65, 0.44, 0.42, 0.28, 0.56, 0.03, "none", True, "terrain_standard",
        ("serpentine", "barricade chain", "folding wall", "defense line", "4-link"),
    ),
    "foldable_double_deck_gothic_bastion": ArchetypeProfile(
        "foldable_double_deck_gothic_bastion", "Bi-Fold Dual-Deck Gothic Bastion Ruin", "foldable_wildcard", "standard", True, 76.2, 50.0,
        0.62, 0.46, 0.46, 0.46, 0.52, 0.18, "limestone", True, "terrain_standard",
        ("dual-deck", "double deck", "3-storey", "tall foldable ruin", "bastion ruin"),
    ),
}


@dataclass
class TerrainBlueprint:
    source_image: str
    archetype: str
    title: str
    genre: str
    confidence: float
    bed: str
    allow_multi_body: bool
    expected_balcony_z_mm: Optional[float]
    min_balcony_base_mm: float
    weathering_material: str
    weathering_amp_mm: float
    apply_post_weathering: bool
    recommended_3mf_profile: str
    hint_text: str = ""
    top_candidates: List[Dict[str, Any]] = field(default_factory=list)
    visual_signature: Dict[str, Any] = field(default_factory=dict)
    ip_audit: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def extract_terrain_visual_signature(img_path: Path) -> Dict[str, Any]:
    """
    Fast zero-GPU CV architectural feature extractor for ANY tabletop terrain photo.
    Works on studio renders, painted tabletop photos, and MakerWorld cover thumbnails!
    """
    img_path = Path(img_path)
    bgr = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise FileNotFoundError(f"Could not load image: {img_path}")

    # Resize gently for uniform scale-invariant feature statistics
    h0, w0 = bgr.shape[:2]
    scale = min(1.0, 640.0 / max(1, max(h0, w0)))
    if scale < 1.0:
        bgr = cv2.resize(bgr, (max(32, int(round(w0 * scale))), max(32, int(round(h0 * scale)))), interpolation=cv2.INTER_AREA)
    h, w = bgr.shape[:2]

    cm = extract_concept_mask(img_path)
    mask_raw = cm["outer_mask"] if isinstance(cm, dict) else cm
    mask = cv2.resize(mask_raw, (w, h), interpolation=cv2.INTER_NEAREST) > 127

    ys, xs = np.where(mask)
    if len(xs) < 60:
        # Fallback to full center crop if background segmentation failed on busy tabletop photo
        x0, x1 = int(w * 0.08), int(w * 0.92)
        y0, y1 = int(h * 0.08), int(h * 0.92)
        mask = np.zeros((h, w), dtype=bool)
        mask[y0:y1, x0:x1] = True
    else:
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())

    bw = max(1, x1 - x0 + 1)
    bh = max(1, y1 - y0 + 1)
    crop_mask = mask[y0 : y1 + 1, x0 : x1 + 1]
    crop_bgr = bgr[y0 : y1 + 1, x0 : x1 + 1]
    crop_gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)

    aspect = bw / float(bh)
    fill_ratio = float(crop_mask.mean())
    upper_mass = float(crop_mask[: max(1, bh // 2), :].mean())
    lower_mass = float(crop_mask[max(1, bh // 2) :, :].mean())
    top_heavy = upper_mass / max(1e-4, lower_mass)

    # 32-column skyline profile
    n_cols = 32
    skyline: List[float] = []
    for i in range(n_cols):
        cx0 = int(round(i * bw / n_cols))
        cx1 = max(cx0 + 1, int(round((i + 1) * bw / n_cols)))
        rows = np.where(crop_mask[:, cx0:cx1].any(axis=1))[0]
        if len(rows) > 0:
            skyline.append(float(1.0 - (int(rows.min()) / max(1.0, float(bh - 1)))))
        else:
            skyline.append(0.0)
    sky_arr = np.asarray(skyline, dtype=np.float32)
    sky_diff = np.abs(np.diff(sky_arr))
    jaggedness = float(np.clip(np.mean(sky_diff) * 4.5 + np.std(sky_arr) * 0.85, 0.0, 1.0))
    # Count prominent skyline peaks
    peaks = 0
    for i in range(1, len(sky_arr) - 1):
        if sky_arr[i] > 0.25 and sky_arr[i] >= sky_arr[i - 1] + 0.04 and sky_arr[i] >= sky_arr[i + 1] + 0.04:
            peaks += 1

    # Internal pierced voids (arches / windows) via flood-fill difference
    u8_mask = (crop_mask.astype(np.uint8)) * 255
    contours, hier = cv2.findContours(u8_mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    void_area = 0.0
    if hier is not None:
        for idx, cnt in enumerate(contours):
            if hier[0][idx][3] >= 0:  # hole contour
                void_area += float(cv2.contourArea(cnt))
    # Also detect dark arch/window interior pockets inside foreground grayscale
    fg_vals = crop_gray[crop_mask]
    dark_thresh = float(np.percentile(fg_vals, 14)) if len(fg_vals) > 20 else 45.0
    dark_voids = float(np.mean((crop_gray < max(28.0, min(72.0, dark_thresh))) & crop_mask))
    internal_void_ratio = float(np.clip(void_area / max(1.0, float(bw * bh)) + 0.35 * dark_voids, 0.0, 0.45))

    # Gradient orientation spectrum (orthogonal 0/90 vs diagonal 30-60)
    gx = cv2.Sobel(crop_gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(crop_gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(np.abs(gy), np.abs(gx))) % 90.0)
    strong = (mag > float(np.percentile(mag[crop_mask], 65)) if np.any(crop_mask) else mag > 20.0) & crop_mask
    if np.any(strong):
        ang_s = ang[strong]
        mag_s = mag[strong]
        is_ortho = (ang_s <= 14.0) | (ang_s >= 76.0)
        is_diag = (ang_s >= 26.0) & (ang_s <= 64.0)
        ortho_ratio = float(np.sum(mag_s[is_ortho]) / max(1e-6, float(np.sum(mag_s))))
        diag_ratio = float(np.sum(mag_s[is_diag]) / max(1e-6, float(np.sum(mag_s))))
    else:
        ortho_ratio, diag_ratio = 0.5, 0.35

    # Laplacian texture roughness inside foreground
    lap = np.abs(cv2.Laplacian(crop_gray, cv2.CV_32F, ksize=3))
    roughness = float(np.clip(float(np.mean(lap[crop_mask])) / 42.0, 0.0, 1.0)) if np.any(crop_mask) else 0.4

    # Color/material hints (HSV)
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
    if np.any(crop_mask):
        h_fg = hsv[:, :, 0][crop_mask]
        s_fg = hsv[:, :, 1][crop_mask]
        warm_earth = float(np.mean((s_fg > 35) & (h_fg >= 6) & (h_fg <= 32)))
        neutral_stone = float(np.mean(s_fg <= 38))
    else:
        warm_earth, neutral_stone = 0.2, 0.6

    return {
        "image_wh": [int(w0), int(h0)],
        "aspect_w_over_h": round(aspect, 3),
        "fill_ratio": round(fill_ratio, 3),
        "top_heavy_ratio": round(top_heavy, 3),
        "skyline_jaggedness": round(jaggedness, 3),
        "skyline_peaks": int(peaks),
        "internal_void_ratio": round(internal_void_ratio, 3),
        "ortho_edge_ratio": round(ortho_ratio, 3),
        "diag_edge_ratio": round(diag_ratio, 3),
        "texture_roughness": round(roughness, 3),
        "warm_earth_ratio": round(warm_earth, 3),
        "neutral_stone_ratio": round(neutral_stone, 3),
        "skyline_norm": [round(float(v), 3) for v in sky_arr],
    }


def _tokenize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def compile_terrain_blueprint(
    img_path: Path,
    hint_text: Optional[str] = None,
    bed: str = "auto",
    weathering: str = "auto",
    out_json: Optional[Path] = None,
) -> TerrainBlueprint:
    """
    Compile ANY unseen terrain photo (+ optional plain-English hint) into an actionable,
    IP-clean AutoLab `TerrainBlueprint` selecting the best archetype, bed, weathering preset,
    and Bambu `.3mf` profile!
    """
    img_path = Path(img_path)
    sig = extract_terrain_visual_signature(img_path)

    # Combine explicit hint + filename cues (only if meaningful non-generic words appear)
    combined_hint = _tokenize(f"{hint_text or ''} {img_path.stem}")

    scored: List[Tuple[float, ArchetypeProfile, Dict[str, float]]] = []
    for slug, prof in ARCHETYPE_PROFILES.items():
        if slug not in TERRAIN_ARCHETYPES:
            continue
        # Normalized visual feature distance (lower = better match)
        d_aspect = min(2.0, abs(math.log((sig["aspect_w_over_h"] + 0.05) / (prof.aspect_target + 0.05))) / 0.55)
        d_fill = abs(sig["fill_ratio"] - prof.fill_target) / 0.26
        d_top = abs(sig["top_heavy_ratio"] - prof.top_heavy_target) / 0.32
        d_jag = abs(sig["skyline_jaggedness"] - prof.jagged_target) / 0.24
        d_ortho = abs(sig["ortho_edge_ratio"] - prof.ortho_target) / 0.24
        d_void = abs(sig["internal_void_ratio"] - prof.void_target) / 0.14

        vis_dist = (
            0.24 * d_aspect
            + 0.16 * d_fill
            + 0.14 * d_top
            + 0.16 * d_jag
            + 0.18 * d_ortho
            + 0.12 * d_void
        )
        vis_sim = math.exp(-0.85 * vis_dist)

        # Gentle material-color affinity bonus (helps trenches/craters vs grey gothic stone)
        color_bonus = 0.0
        if prof.genre in ("trench", "trench_earth") and sig["warm_earth_ratio"] > 0.30:
            color_bonus += 0.08
        if prof.genre in ("gothic_ruin", "gothic_bridge", "tower") and sig["neutral_stone_ratio"] > 0.50:
            color_bonus += 0.05

        # Semantic keyword match (when user passes --hint OR descriptive reference filename!)
        kw_hits = 0
        for kw in prof.keywords:
            if kw in combined_hint:
                kw_hits += 1
        kw_bonus = min(0.55, kw_hits * 0.24) if kw_hits > 0 else 0.0

        # Bed filter preference (soft penalty if user explicitly requested a1_mini)
        bed_pen = 0.12 if (bed == "a1_mini" and prof.bed != "a1_mini") else 0.0

        total_score = float(vis_sim + color_bonus + kw_bonus - bed_pen)
        scored.append(
            (
                total_score,
                prof,
                {
                    "visual_sim": round(vis_sim, 3),
                    "color_bonus": round(color_bonus, 3),
                    "keyword_bonus": round(kw_bonus, 3),
                    "total_score": round(total_score, 3),
                },
            )
        )

    scored.sort(key=lambda item: item[0], reverse=True)
    best_score, best_prof, _ = scored[0]
    top3 = [
        {
            "archetype": p.slug,
            "title": p.title,
            "genre": p.genre,
            "bed": p.bed,
            **bd,
        }
        for _, p, bd in scored[:3]
    ]

    # Calibrate weathering material & amplitude
    eff_bed = best_prof.bed if bed == "auto" else bed
    if weathering == "auto":
        w_mat = best_prof.default_weathering
        apply_post = (w_mat != "none") and (not best_prof.pre_weathered)
    elif weathering == "none":
        w_mat = "none"
        apply_post = False
    else:
        w_mat = weathering
        apply_post = True

    w_amp = round(float(np.clip(0.38 + 0.26 * sig["texture_roughness"], 0.38, 0.62)), 3)
    ip_rep = audit_terrain_ip_metadata(best_prof.title, description=f"Original programmatic {best_prof.genre} tabletop terrain")

    # Confidence in [0, 1] combining top score and margin over #2
    margin = (best_score - scored[1][0]) if len(scored) > 1 else 0.25
    conf = round(float(np.clip(0.55 * min(1.0, best_score) + 0.45 * min(1.0, 0.45 + margin * 2.2), 0.10, 0.99)), 3)

    bp = TerrainBlueprint(
        source_image=str(img_path),
        archetype=best_prof.slug,
        title=best_prof.title,
        genre=best_prof.genre,
        confidence=conf,
        bed=eff_bed,
        allow_multi_body=best_prof.allow_multi_body,
        expected_balcony_z_mm=best_prof.balcony_z_mm,
        min_balcony_base_mm=best_prof.min_base_mm,
        weathering_material=w_mat,
        weathering_amp_mm=w_amp,
        apply_post_weathering=apply_post,
        recommended_3mf_profile=best_prof.print_profile,
        hint_text=str(hint_text or ""),
        top_candidates=top3,
        visual_signature=sig,
        ip_audit=ip_rep,
    )
    if out_json is not None:
        out_p = Path(out_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(bp.to_dict(), indent=2), encoding="utf-8")
    return bp


def verify_underside_foundry_shield(stl_path: Path, z_lo: float = 0.04, z_hi: float = 1.05) -> Dict[str, Any]:
    """
    Programmatically verify that a terrain STL carries carved underside Foundry Shield geometry
    (`COSPLAY / DAD 3D`) in the shallow `Z ∈ [0.04, 1.05 mm]` underside band without manual guessing!
    """
    import trimesh

    mesh = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    v = np.asarray(mesh.vertices, dtype=np.float64)
    f = np.asarray(mesh.faces, dtype=np.int64)
    if len(v) == 0 or len(f) == 0:
        return {"verified": False, "carved_faces": 0, "carved_area_mm2": 0.0}
    z_min = float(v[:, 2].min())
    zc = v[f, 2].mean(axis=1) - z_min
    fn = np.asarray(mesh.face_normals, dtype=np.float64)
    # Recessed V-groove faces inside the underside band point downward/obliquely (nz < -0.10)
    in_band = (zc >= z_lo) & (zc <= z_hi) & (fn[:, 2] < -0.10)
    carved_faces = int(np.sum(in_band))
    areas = np.asarray(mesh.area_faces, dtype=np.float64)
    carved_area = float(np.sum(areas[in_band]))
    return {
        "verified": bool(carved_faces >= 180 and carved_area >= 40.0),
        "carved_faces": carved_faces,
        "carved_area_mm2": round(carved_area, 2),
        "z_min_mm": round(z_min, 4),
    }


__all__ = [
    "ARCHETYPE_PROFILES",
    "TerrainBlueprint",
    "compile_terrain_blueprint",
    "extract_terrain_visual_signature",
    "verify_underside_foundry_shield",
]
