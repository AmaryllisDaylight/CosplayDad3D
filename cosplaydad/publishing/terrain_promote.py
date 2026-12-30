#!/usr/bin/env python3
"""
Tabletop Terrain Vault & `MW_500–599` Promotion Engine (`cosplaydad.publishing.terrain_promote`)
================================================================================================
Manages the 2-stage workflow separating R&D Terrain Vault (`!cosplaydad3d/Grim Dark/`)
from the active `@CosplayDad3D` Publishing Queue (`!cosplaydad3d/04_MakerWorld_Models/MW_500–599`):

  Stage 1 — Vault (`Grim Dark/`):
      Unlimited R&D generation (Wave 2 `K01–K15`, Cycle 2 Iron Mire `T1–T3`,
      FoldForge `F01–F15`, plus any future AutoLab `--domain terrain` builds).
      Tracked in `Grim Dark/terrain_vault_index.json` and `Grim Dark/TERRAIN_VAULT_STATUS.md`.

  Stage 2 — Publishing Queue (`04_MakerWorld_Models/MW_5XX_<Clean_Title>/`):
      ONLY kits the creator explicitly promotes (e.g. after a successful physical test print)
      receive a sequential `MW_5XX` ID (`tabletop_terrain` band) with:
        - `05_Final_STL_Under500k/`  (bed-ready printable part STLs ONLY — exact 1:1 with `.3mf`)
        - `06_Bambu_3MF_Profile/`    (verified 1-plate `.3mf` + `*_PlateAudit_3D.jpg`)
        - `07_Real_Print_Photos/`    (clean EMPTY folder — NEVER polluted with CAD clay renders!)
        - `08_CAD_Previews/`         (3x2 audit sheets, 2x2 kinematic proofs, showcase reference)
        - `MODEL_LISTING.md`         (IP-clean <=50-char title, exact 10 tags, measured STL dims,
                                      real per-object `.3mf` overrides, mandatory BOM table)
        - `TERRAIN_SOURCE.json`      (permanent provenance back-link to `Grim Dark/` kit ID)
      Then runs `cd3d sync` so `MW_5XX` immediately appears in `catalog_master.json`,
      `MAKERWORLD_STATUS_TRACKER.md`, `cd3d status`, and Pi 5 `cosplaydad_models.json`.

CLI:
    cd3d terrain-vault [--queue KIT_ID] [--archive KIT_ID] [--unqueue KIT_ID] [--json]
    cd3d terrain-promote <KIT_ID> [--mw-id MW_500] [--title "..."] [--no-sync] [--json]
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import trimesh

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.terrain_audit import audit_terrain_ip_metadata
from cosplaydad.config import find_drive_root
from cosplaydad.publishing.filename_hygiene import (
    check_promoted_filename_hygiene,
    sanitize_3mf_internal_metadata,
    sanitize_promoted_filename,
    strip_internal_lab_prefix,
)
from cosplaydad.publishing.reality_audit import BRAND_WASTE_TAGS, parse_3mf_truth

SERIES_MIN = 500
SERIES_MAX = 599
GRIMDAD_COLLECTION_URL = "https://makerworld.com/en/collections/45271324-grimdad-tabletop"
GRIMDAD_TITLE_SUFFIX = " | GrimDad"
_MW5XX_RE = re.compile(r"^MW_((5\d\d)[A-Z]?)(?:_|$)", re.IGNORECASE)
_ROUND_RE = re.compile(r"^r(\d+)$", re.IGNORECASE)


def format_grimdad_title(raw_title: str, max_chars: int = 50) -> str:
    """Apply Kevin's locked GrimDad title formula (`[searchable words] | GrimDad`, <=50 chars)."""
    clean = re.sub(r"\s*\|\s*grimdad\s*$", "", str(raw_title or "").strip(), flags=re.I)
    clean = re.sub(r"\s+by\s+grimdad\s*$", "", clean, flags=re.I).strip(" -|")
    budget = max_chars - len(GRIMDAD_TITLE_SUFFIX)
    if len(clean) > budget:
        words = clean.split()
        acc = ""
        for w in words:
            cand = f"{acc} {w}".strip()
            if len(cand) <= budget:
                acc = cand
            else:
                break
        clean = acc or clean[:budget].rstrip(" -|")
    return f"{clean}{GRIMDAD_TITLE_SUFFIX}"


def ensure_grimdad_tags(tags: Sequence[str]) -> List[str]:
    """Guarantee `grimdad` is included in the exact 10-tag list for MW_5XX tabletop listings."""
    out = [str(t).strip() for t in tags if str(t).strip()]
    if not any(t.lower() == "grimdad" for t in out):
        if len(out) >= 10:
            out[-1] = "grimdad"
        else:
            out.append("grimdad")
    return out[:10]

# Curated high-converting, IP-clean (<=50 chars) titles & folder slugs for flagship vault kits.
# All titles pass `audit_terrain_ip_metadata` (zero third-party tabletop trademarks, <=50 chars).
CURATED_KIT_METADATA: Dict[str, Dict[str, Any]] = {
    "K15": {
        "folder_slug": "Foldable_Gothic_Two_Storey_Ruin",
        "title": "Foldable Two-Storey Gothic Ruin Tabletop Terrain",
        "alt_titles": [
            "Print-in-Place Folding Gothic Ruin 28mm Terrain",
            "Support-Free Folding Gothic Tabletop Ruin 28mm",
        ],
        "tags": [
            "tabletop terrain",
            "wargaming terrain",
            "gothic ruin",
            "foldable terrain",
            "print in place",
            "28mm terrain",
            "32mm terrain",
            "miniature scenery",
            "support free",
            "tabletop rpg",
        ],
        "special_3mf": "00_PRINT_TONIGHT_1Plate_Foldable_Gothic_Ruin.3mf",
        "special_audit_jpg": "00_PRINT_TONIGHT_1Plate_Foldable_Gothic_Ruin_PlateAudit_3D.jpg",
        "special_extra_previews": ["00_PRINT_TONIGHT_Balcony_Underside_Verify.png"],
        "printed_verified": True,
        "summary_blurb": (
            "A support-free, print-in-place folding two-storey gothic tabletop ruin engineered for "
            "28mm and 32mm skirmish and wargaming boards. Both ruined stone wings pivot cleanly on "
            "an integrated 5-knuckle living hinge to fold flat for transport, then lock rigid at 90 "
            "degrees when the solid dead-flat second-storey balcony floor drops into its sculpted "
            "interior corbel ledges."
        ),
        "design_highlights": [
            "Print-in-Place 5-Knuckle Corner Hinge: Prints upright in one piece with zero supports and folds flat for compact travel storage.",
            "Solid Dead-Flat Drop-In 2nd-Floor Balcony: Friction-fits onto interior stone ledges at 76.2 mm (3.0 in) vertical gaming height, sized cleanly for 40 mm+ miniature bases.",
            "Zero Glue, Zero Hardware, Zero Supports: Solid PEI bed contact on both parts with 0.20 mm layers, 2 walls, and 8% Lightning infill.",
            "Tournament-Ready Blocking & Sightlines: Ground-floor lancet bays block true ground sightlines while the open upper ruin deck provides clear elevated firing lines.",
            "Original Sculpted Details: Gothic buttresses, weathered ashlar stonework, rubble floor scatter, lancet tracery, and an authentic underside maker's shield.",
        ],
    },
    "SP01": {
        "folder_slug": "Wilds_And_Trench_10pc_Scatter_Pack",
        "title": "Wilds & Trench 10-Piece Tabletop Scatter Pack",
        "alt_titles": [
            "10-Piece Ruined Wilds & Trench 28mm Scatter Set",
            "Support-Free Frontline Trench & Timber Scatter",
        ],
        "tags": [
            "tabletop terrain",
            "scatter terrain",
            "wargaming terrain",
            "trench terrain",
            "28mm terrain",
            "32mm terrain",
            "miniature scenery",
            "support free",
            "grimdark terrain",
            "tabletop rpg",
        ],
        "printed_verified": False,
        "summary_blurb": (
            "A 10-piece, 100% support-free 28mm/32mm grimdark wilds and frontline trench scatter "
            "terrain pack engineered for fast FDM printing (~62 g total PLA). Includes lightning-split "
            "tree stumps, shattered oak log, gnarled deadwood snag, mud-sunk duckboard with broken "
            "wagon wheel, timber cheval-de-frise, cleaved slate boulders with mortar dud, curved "
            "sandbag gun nest, blasted ammo crate, artillery shell pallet, and armored trench blast shield."
        ),
        "design_highlights": [
            "Two Ready-to-Print MakerWorld Profiles: Print all 10 pieces together on 1 plate (256x256 mm P2S/A1/P1S/X1C), OR use the 12-Plate A1 Mini & Bambu Handy Picker (2x 5-pc plates <= 168x168 mm + 10 named 1-tap solo plates).",
            "100% Support-Free & Brim-Free: Every overhanging root, sandbag, shell, and armor bevel is engineered under 42 deg for clean Textured PEI printing (~62 g PLA total).",
            "Feathered Battlefield Aprons: Low-profile organic earth & rubble bases blend cleanly onto battle mats while embedding an underside foundry maker's shield.",
            "Hybrid Sculpt-Preserve Detail: Organic mud, bark, and slate are deeply sculpted while iron collars, woven burlap sandbags, and artillery rounds stay razor crisp for drybrushing.",
            "10 Raw STLs + 10 Standalone Single-Piece 3MFs Included: Easy slicing on any FDM or resin printer.",
        ],
    },
    "SP02": {
        "folder_slug": "Industrial_Pipes_And_Drums_10pc_Scatter_Pack",
        "title": "Industrial Pipes & Drums 10-Piece Scatter Pack",
        "alt_titles": [
            "10-Piece Industrial Factory 28mm Scatter Set",
            "Support-Free Pipes Drums & Ruins Scatter Pack",
        ],
        "tags": [
            "tabletop terrain",
            "scatter terrain",
            "wargaming terrain",
            "industrial terrain",
            "28mm terrain",
            "32mm terrain",
            "miniature scenery",
            "support free",
            "grimdark terrain",
            "scifi terrain",
        ],
        "printed_verified": False,
        "summary_blurb": (
            "A 10-piece, 100% support-free 28mm/32mm industrial and sci-fi battlefield scatter pack "
            "(~67 g total PLA) built for crisp drybrushing and zero supports. Includes burst flanged "
            "steam pipe with sludge spill, double valve manifold, crushed leaking fuel drum trio, "
            "storm-drain culvert outfall, blown sewer manhole grate, shattered transformer coil box, "
            "riveted anti-tank hedgehog, field comms relay, shell-breached Jersey barrier, and crashed drop hatch crater."
        ),
        "design_highlights": [
            "Two Ready-to-Print MakerWorld Profiles: Print all 10 pieces together on 1 plate (256x256 mm P2S/A1/P1S/X1C), OR use the 12-Plate A1 Mini & Bambu Handy Picker (2x 5-pc plates <= 168x168 mm + 10 named 1-tap solo plates).",
            "Zero-Support Industrial Engineering: Self-supporting teardrop pipe bores, <= 40 deg ceramic insulator skirts, recessed bolted flanges, and grounded rubble aprons (~67 g PLA total).",
            "Crisp Drybrush Mechanical Detail: Hex bolt rings, spoked cast-iron valve wheels, louvered transformer vents, buckled drum ribs, and sheared rebar catch washes and metallic highlights effortlessly.",
            "28mm / 32mm Tactical Cover: Scaled for skirmish line-of-sight blocking, objective markers, and scatter cover across factory, hive, and urban boards.",
            "10 Raw STLs + 10 Standalone Single-Piece 3MFs Included: Ready for any slicer or single-piece print.",
        ],
    },
    "SP03": {
        "folder_slug": "Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack",
        "title": "Gothic Sanctuary & Urban 10-Piece Scatter Pack",
        "alt_titles": [
            "10-Piece Gothic Ruins & Urban 28mm Scatter Set",
            "Support-Free Sanctuary & City 28mm Scatter",
        ],
        "tags": [
            "tabletop terrain",
            "scatter terrain",
            "wargaming terrain",
            "gothic terrain",
            "28mm terrain",
            "32mm terrain",
            "miniature scenery",
            "support free",
            "grimdark terrain",
            "tabletop rpg",
        ],
        "printed_verified": False,
        "summary_blurb": (
            "A 10-piece, 100% support-free 28mm/32mm gothic sanctuary and ruined city scatter pack "
            "(~55 g total PLA) packed with storytelling tabletop detail. Includes toppled fluted column "
            "with curling acanthus capital, riveted iron coal brazier, bullet-riddled wayside shrine, "
            "shattered octagonal stone fountain, battlefield grave with broadsword and great-helm, "
            "blast-twisted cemetery fence pier, collapsed red-brick wall, toppled Victorian streetlamp, "
            "cracked stone wellhead with hoist, and tactical command beacon objective marker."
        ),
        "design_highlights": [
            "Two Ready-to-Print MakerWorld Profiles: Print all 10 pieces together on 1 plate (256x256 mm P2S/A1/P1S/X1C), OR use the 12-Plate A1 Mini & Bambu Handy Picker (2x 5-pc plates <= 168x168 mm + 10 named 1-tap solo plates).",
            "100% Support-Free Gothic Ironwork & Stone: Pointed-keel horizontal fence bars, faceted coal beds, fine English-bond brick courses, and battle-scarred stone print cleanly at 0.20 mm (~55 g PLA total).",
            "Storytelling Diorama Pieces: Works seamlessly as skirmish cover, narrative objective markers, or ruin infill alongside MW_500 Foldable Gothic Ruin.",
            "Zero Glue, Zero Hardware, Zero Supports: Solid flat PEI adhesion with feathered rubble aprons and underside maker's shields.",
            "10 Raw STLs + 10 Standalone Single-Piece 3MFs Included: Drop straight into any printer or slicer.",
        ],
    },
    "IB02": {
        "folder_slug": "IronBastion_3Story_Gothic_Ruin",
        "title": "Stackable 3-Story Gothic Ruin 28mm",
        "alt_titles": [
            "3-Story Modular Gothic Ruin 28mm Terrain",
            "Support-Free 3-Tier Gothic Ruin 28mm",
        ],
        "tags": [
            "tabletop terrain", "wargaming terrain", "gothic ruin", "modular terrain",
            "28mm terrain", "32mm terrain", "miniature scenery", "support free",
            "grimdark terrain", "grimdad",
        ],
        "champion_cycle": "c4",
        "pro_score": 8.3,
        "flash_score": 8.6,
        "canonical_recipe": "models/terrain/build_mw510_ib02_gothic_ruin.py",
        "summary_blurb": (
            "A support-free 3-story stackable gothic industrial corner ruin engineered for 28mm and "
            "32mm tabletop wargaming boards. Features Drop-Lock interlocking upper walls, removable "
            "dead-flat 3-inch and 6-inch battle-scarred decks (up to 87 mm base fit), board-formed "
            "concrete fracture, riveted ironwork, and an underside GrimDad maker's mark."
        ),
        "design_highlights": [
            "True 3-Story Modular Stack (2 Plates P2S): Ground L-walls, Drop-Lock upper story walls, plus two removable flat decks at 3.0 in (76.2 mm) and 6.0 in (152.4 mm).",
            "100% Support-Free & Brim-Free: All gothic arches, corbels, and riveted steel bands stay support-free (< 1.2% >52 deg) on Textured PEI.",
            "Oversized Playable Decks: Fits up to 87 mm bases on Floor 2 and 72 mm bases on Floor 3 with zero extraction clash.",
            "Two-Stream Sculpt Detail: Deep board-formed ferrocrete fracture paired with razor-crisp hex bolts, pipework, and recessed gothic tracery.",
            "Zero Glue, Zero Hardware: Toolless Drop-Lock alignment bosses snap cleanly for fast table setup and flat storage.",
        ],
    },
    "IB03": {
        "folder_slug": "IronBastion_Foundry_Fortress",
        "title": "U-Shaped Foundry Fortress 28mm",
        "alt_titles": [
            "U-Shaped Industrial Foundry Ruin 28mm",
            "Support-Free Foundry Fortress Ruin 28mm",
        ],
        "tags": [
            "tabletop terrain", "wargaming terrain", "industrial terrain", "gothic ruin",
            "28mm terrain", "32mm terrain", "miniature scenery", "support free",
            "grimdark terrain", "grimdad",
        ],
        "champion_cycle": "c4",
        "pro_score": 8.6,
        "flash_score": 9.1,
        "canonical_recipe": "models/terrain/build_mw510_ib03_foundry_fortress.py",
        "summary_blurb": (
            "A heavy U-shaped ruined industrial foundry fortress with interlocking side wings, rear "
            "bulkhead wall, and a removable 3-inch elevated catwalk deck (58 mm base fit). Built "
            "100% support-free with riveted armor plating, manway hatches, pressure gauges, exposed "
            "corrugated rebar, and weathered ferrocrete fracture."
        ),
        "design_highlights": [
            "Heavy U-Shaped Courtyard Fortress (2 Plates P2S): Interlocking Left Wing, Right Wing, Rear Bulkhead Wall, and removable 3.0 in Catwalk Deck.",
            "100% Support-Free Printing: Every buttress, pipe manifold, and arch prints cleanly with zero supports (< 0.8% >52 deg) and zero brim.",
            "Removable 3.0 in Playable Catwalk: Lift-out flat deck gives unobstructed hand access to ground-floor miniatures.",
            "Crisp Drybrush Hardware: Riveted armored plates, pressure gauges, spoked valve wheels, and board-formed concrete catch washes effortlessly.",
            "Zero Glue Assembly: Precision dovetail wall locks and Drop-Lock deck bosses assemble in seconds.",
        ],
    },
    "IB04": {
        "folder_slug": "IronBastion_Defense_Wall",
        "title": "Armored Defense Wall 10in 28mm",
        "alt_titles": [
            "10-Inch Armored Defense Barricade 28mm",
            "Support-Free Bastion Defense Wall 28mm",
        ],
        "tags": [
            "tabletop terrain", "wargaming terrain", "scatter terrain", "barricade terrain",
            "28mm terrain", "32mm terrain", "miniature scenery", "support free",
            "grimdark terrain", "grimdad",
        ],
        "champion_cycle": "c7",
        "pro_score": 8.0,
        "flash_score": 8.5,
        "printer_suffix": "_A1M.3mf",
        "canonical_recipe": "models/terrain/build_mw510_ib04_defense_wall.py",
        "summary_blurb": (
            "A 10 x 2.5 inch two-piece interlocking armored linear defense wall engineered to fit "
            "even on a Bambu Lab A1 Mini (1-plate, ~112 g PLA). Features weathered ferrocrete "
            "bastions, battle-scarred armor plates, bolted manway hatches, twin pressure gauges, "
            "recessed firing embrasures, and cleaved rubble footing."
        ),
        "design_highlights": [
            "A1 Mini & Universal 1-Plate Ready: Both interlocking halves print together on a single 180 x 180 mm A1 Mini plate (~112 g PLA, fits all 16 Bambu printers).",
            "100% Support-Free & Brim-Free: Grounded low-profile rubble footing adheres cleanly to Textured PEI with zero supports.",
            "Tactical Line-of-Sight Cover: 10 x 2.5 inch tournament-friendly footprint blocks lower sightlines while letting infantry shoot over the parapet.",
            "Macro-Craft Mechanical Detail: Precision hex bolts, recessed firing slits, pressure dials, and cleaved concrete fracture.",
            "Zero Hardware Interlock: Center keyway aligns both halves cleanly without magnets or glue.",
        ],
    },
    "IB08": {
        "folder_slug": "IronBastion_Obsidian_Obelisk_Ruin",
        "title": "Obsidian Stepped Obelisk Ruin 28mm",
        "alt_titles": [
            "Stepped Monolith Corner Ruin 28mm Terrain",
            "Support-Free Obelisk Corner Ruin 28mm",
        ],
        "tags": [
            "tabletop terrain", "wargaming terrain", "gothic ruin", "scifi terrain",
            "28mm terrain", "32mm terrain", "miniature scenery", "support free",
            "grimdark terrain", "grimdad",
        ],
        "champion_cycle": "c6",
        "pro_score": 8.3,
        "flash_score": 9.1,
        "summary_blurb": (
            "A towering stepped monolith corner ruin blending dark brutalist geometry with weathered "
            "battlefield ferrocrete, armored trim plates, recessed vertical light-slits, and a "
            "removable 3-inch upper deck. Prints support-free on a single 256 mm P2S plate (~287 g PLA)."
        ),
        "design_highlights": [
            "1-Plate 256 mm P2S Build: Both the stepped monolith corner walls and flat-printed 3.0 in removable deck fit on one plate (~287 g PLA).",
            "Ultra-Clean Support-Free Overhangs: 0.38% >52 deg overhang area on the main structure with zero supports and zero brim.",
            "Zero-Clash Removable 3.0 in Deck: Drops smoothly onto vaulted interior corbels with Drop-Lock alignment bosses.",
            "Distinctive Brutalist Silhouette: Stepped angled buttresses, beveled stone blocks, bolted armor trim, and fractured rubble footings.",
            "Original GrimDad Design: Underside GrimDad wordmark with zero third-party emblems.",
        ],
    },
    "IB09": {
        "folder_slug": "IronBastion_Boiler_Stack_Corner",
        "title": "Industrial Boiler Stack Ruin 28mm",
        "alt_titles": [
            "Factory Boiler & Pipe Corner Ruin 28mm",
            "Support-Free Industrial Boiler Ruin 28mm",
        ],
        "tags": [
            "tabletop terrain", "wargaming terrain", "industrial terrain", "factory ruin",
            "28mm terrain", "32mm terrain", "miniature scenery", "support free",
            "grimdark terrain", "grimdad",
        ],
        "champion_cycle": "c5",
        "pro_score": 8.5,
        "flash_score": 9.0,
        "summary_blurb": (
            "A ruined industrial factory corner dominated by a tall riveted vertical pressure boiler "
            "stack, sweeping 90-degree flanged wall pipeline, spoked valve manifolds, and a removable "
            "two-tier steel grating balcony deck wrapping cleanly around the boiler drum."
        ),
        "design_highlights": [
            "Hero Riveted Boiler & Flanged Pipeline (2 Plates P2S): Silky high-segment vertical boiler stack, pressure gauges, hazard firebox hatch, and bolted 90-deg pipe riser.",
            "Two-Tier Factory Steel Grating Deck: Flat-printed 3.0 in removable grating wraps around the boiler via a bolted circular deck curb (50 mm base fit, 0.000 mm3 clash).",
            "Ultra-Clean Support-Free Geometry: Just 0.29% >52 deg overhangs on the walls/boiler assembly — zero supports, zero brim.",
            "Two-Stream Industrial Craft: Chipped board-formed ferrocrete walls contrasted against crisp hex-bolted rolled steel hardware.",
            "Original GrimDad Foundry Series: Underside GrimDad wordmark and full compatibility with the IronBastion industrial sector.",
        ],
    },
    "IB10": {
        "folder_slug": "IronBastion_Vault_Gatehouse",
        "title": "Foundry Vault Bulkhead Ruin 28mm",
        "alt_titles": [
            "Industrial Vault Door Gatehouse 28mm",
            "Support-Free Factory Bulkhead Ruin 28mm",
        ],
        "tags": [
            "tabletop terrain", "wargaming terrain", "industrial terrain", "factory ruin",
            "28mm terrain", "32mm terrain", "miniature scenery", "support free",
            "grimdark terrain", "grimdad",
        ],
        "champion_cycle": "c3",
        "pro_score": 8.2,
        "flash_score": 8.8,
        "summary_blurb": (
            "A compact 1-plate ruined industrial factory gatehouse featuring a heavy riveted capsule "
            "vault bulkhead door with central locking wheel and overhead conduit, multi-pane factory "
            "windows, breaker switchbox, and a wide 65 mm removable steel grating balcony."
        ),
        "design_highlights": [
            "1-Plate 256 mm P2S Kit (~194 g PLA): Entire vaulted gatehouse corner and removable 3.0 in grating deck print together on one plate.",
            "Hero Capsule Vault Bulkhead Door: Concentric stepped cast-iron frame, barrel hinges, clamping dogs, rotary locking wheel, and armored viewport.",
            "Generous 65.5 mm Upper Deck Fit: Removable flat two-tier steel grating balcony easily seats 50-60 mm monster/walker bases.",
            "100% Support-Free Multi-Pane Windows: Shattered and intact industrial factory sash frames with deep-V transoms print cleanly with zero supports.",
            "Zero Glue, Zero Hardware: Toolless Drop-Lock deck alignment and crisp drybrush-ready rivets throughout.",
        ],
    },
    "IB11": {
        "folder_slug": "IronBastion_Tri_Boiler_Furnace",
        "title": "Tri-Boiler Furnace Wall 28mm",
        "alt_titles": [
            "Triple Boiler Factory Wall 28mm Terrain",
            "Support-Free Furnace Manifold Wall 28mm",
        ],
        "tags": [
            "tabletop terrain", "wargaming terrain", "industrial terrain", "factory ruin",
            "28mm terrain", "32mm terrain", "miniature scenery", "support free",
            "grimdark terrain", "grimdad",
        ],
        "champion_cycle": "c3",
        "pro_score": 8.2,
        "flash_score": 8.9,
        "summary_blurb": (
            "A dramatic ruined industrial furnace facade lined with three heavy riveted pressure "
            "boilers feeding sweeping 90-degree gooseneck manifolds into the wall below shattered "
            "multi-pane factory windows, paired with a removable rear steel grating catwalk (~281 g PLA)."
        ),
        "design_highlights": [
            "1-Plate 256 mm P2S Build (~281 g PLA): Complete tri-boiler furnace facade and removable rear 3.0 in grating catwalk fit on one plate.",
            "Triple Riveted Boilers & Gooseneck Manifolds: Three distinct boilers with hazard firebox hatches, side sight-glass gauges, and bolted wall escutcheons.",
            "Elevated Rear Grating Catwalk: Flat-printed two-tier steel grating deck drops onto vaulted interior corbels (50 mm base fit, 0.000 mm3 clash).",
            "100% Support-Free Architecture: All gooseneck throats, circular exhaust fans, fluted pilasters, and window bars print cleanly without supports.",
            "High-Impact Line-of-Sight Blocker: Ideal mid-board industrial centerpiece with deep recessed drybrush texture.",
        ],
    },
    "IB12": {
        "folder_slug": "IronBastion_Gantry_Roof_Hall",
        "title": "Gantry Hall Ribbed Roof Ruin 28mm",
        "alt_titles": [
            "Industrial Gantry & Ribbed Roof Ruin 28mm",
            "Support-Free Factory Roof Hall Ruin 28mm",
        ],
        "tags": [
            "tabletop terrain", "wargaming terrain", "industrial terrain", "factory ruin",
            "28mm terrain", "32mm terrain", "miniature scenery", "support free",
            "grimdark terrain", "grimdad",
        ],
        "champion_cycle": "c8",
        "pro_score": 7.7,
        "flash_score": 8.6,
        "summary_blurb": (
            "A two-story ruined industrial gantry hall crowned by a 44-degree support-free standing-seam "
            "ribbed sheet-metal roof remnant, riveted X-brace parapet railings, walk-through armored "
            "doorway, twin bolted exhaust elbows, and a removable 64 mm girder-framed grating balcony."
        ),
        "design_highlights": [
            "44-Degree Support-Free Standing-Seam Roof (2 Plates P2S): Dramatic ribbed sheet-metal roof remnant and open-web bolted trusses print cleanly with 0.53% >52 deg overhangs.",
            "Riveted C-Channel Girder & Steel Grating Deck: Removable 3.0 in two-tier grating balcony (64.5 mm base fit) framed with riveted C-channel fascia and open-web I-beam stubs.",
            "Complete Industrial Hardware: Walk-through bolted doorway with inner rabbet frame, X-brace safety guardrails, bolted mid-bend exhaust elbows, radial fans, and interior manway.",
            "Zero-Clash Lift & Slide Access: Verified 0.000 mm3 vertical lift and horizontal slide-out clearance beneath the sloped roof.",
            "Weathered Concrete & Rebar Fracture: Board-formed ferrocrete walls, vaulted interior corbels, and print-rugged corrugated rebar.",
        ],
    },
    "IB13": {
        "folder_slug": "IronBastion_Silo_Exchanger_Yard",
        "title": "Armored Silo & Exchanger Cover 28mm",
        "alt_titles": [
            "Industrial Silo Tank & Pipe Scatter 28mm",
            "4-Piece Factory Tank & Crates Cover 28mm",
        ],
        "tags": [
            "tabletop terrain", "wargaming terrain", "scatter terrain", "industrial terrain",
            "28mm terrain", "32mm terrain", "miniature scenery", "support free",
            "grimdark terrain", "grimdad",
        ],
        "champion_cycle": "c3",
        "pro_score": 8.3,
        "flash_score": 9.1,
        "summary_blurb": (
            "A 4-piece 1-plate heavy industrial cover yard (~214 g PLA total) featuring a horizontal "
            "riveted pressure silo tank in bolted octagonal cradles, a matching 9-tube domed heat "
            "exchanger module, a 3-barrel fuel drum cluster, and a bolted armored supply crate."
        ),
        "design_highlights": [
            "4 Heavy Industrial Cover Pieces on 1 Plate (~214 g PLA): Horizontal Armored Tank, 9-Tube Heat Exchanger, 3-Barrel Fuel Drum Cluster, and Bolted Supply Crate.",
            "Ultra-Clean Support-Free Printing: Every piece prints flat on Textured PEI with 0.07-0.93% >52 deg overhangs — zero supports, zero brim.",
            "Silky High-Segment Industrial Curves: 144-segment tank hull, lofted torispherical exchanger domes, spoked valve wheels, precision pressure gauges, and cog end-caps.",
            "Tactical Mid-Board Cover: Ideal line-of-sight blocking scatter and objective markers pairing seamlessly with IronBastion factory ruins.",
            "Original GrimDad Foundry Series: Underside GrimDad maker's marks on the hero tank and exchanger modules with zero third-party emblems.",
        ],
    },
}

DEFAULT_TERRAIN_TAGS: List[str] = [
    "tabletop terrain",
    "wargaming terrain",
    "grimdark terrain",
    "28mm terrain",
    "32mm terrain",
    "miniature scenery",
    "support free",
    "modular terrain",
    "tabletop rpg",
    "scatter terrain",
]

FOLDABLE_TERRAIN_TAGS: List[str] = [
    "tabletop terrain",
    "wargaming terrain",
    "foldable terrain",
    "print in place",
    "28mm terrain",
    "32mm terrain",
    "miniature scenery",
    "support free",
    "grimdark terrain",
    "tabletop rpg",
]


def _safe_load_json(path: Path) -> Dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _clean_slug_tokens(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")
    cleaned = re.sub(r"_+", "_", cleaned)
    return cleaned or "Tabletop_Terrain_Kit"


def _make_ip_clean_title(raw_title: str, kit_id: str, foldable: bool = False) -> str:
    """Build a guaranteed IP-clean <=50-char MakerWorld title from a vault kit title."""
    # Strip any vault-internal prefixes or banned words defensively
    t = re.sub(r"\bWTC\b", "Tournament", raw_title, flags=re.IGNORECASE)
    t = re.sub(r"\bCitadel\b", "Bastion", t, flags=re.IGNORECASE)
    t = re.sub(r"\bPromethium\b", "Fuel", t, flags=re.IGNORECASE)
    t = re.sub(r"\s+", " ", t).strip()

    suffix = " Foldable Terrain" if (foldable and "fold" not in t.lower()) else " Tabletop Terrain"
    if "terrain" not in t.lower() and len(t) + len(suffix) <= 50:
        t = f"{t}{suffix}"
    elif "terrain" not in t.lower() and len(t) + len(" Terrain") <= 50:
        t = f"{t} Terrain"

    if len(t) > 50:
        t = t[:50].rsplit(" ", 1)[0].strip(" -:,")
    chk = audit_terrain_ip_metadata(title=t)
    if not chk["ip_clean"]:
        raise ValueError(f"Generated title for {kit_id} failed IP check: {chk['violations']}")
    return t


def _highest_round_dir(kit_dir: Path) -> Optional[Path]:
    best_n = -1
    best_dir: Optional[Path] = None
    if not kit_dir.is_dir():
        return None
    for child in kit_dir.iterdir():
        if child.is_dir():
            m = _ROUND_RE.match(child.name)
            if m:
                n = int(m.group(1))
                if n > best_n:
                    best_n = n
                    best_dir = child
    return best_dir


def _discover_promoted_mw5xx(drive_root: Path) -> Dict[str, Dict[str, Any]]:
    """Scan `04_MakerWorld_Models/MW_5*` to discover promoted kits by `TERRAIN_SOURCE.json`."""
    mw_root = drive_root / "04_MakerWorld_Models"
    promoted: Dict[str, Dict[str, Any]] = {}
    if not mw_root.is_dir():
        return promoted
    for d in sorted(mw_root.iterdir()):
        if not d.is_dir():
            continue
        m = _MW5XX_RE.match(d.name)
        if not m:
            continue
        mw_id = f"MW_{m.group(1)}"
        src = _safe_load_json(d / "TERRAIN_SOURCE.json")
        kit_id = str(src.get("kit_id") or "").upper()
        if kit_id:
            promoted[kit_id] = {
                "mw_id": mw_id,
                "mw_folder": d.name,
                "mw_path": str(d),
                "promoted_at": src.get("promoted_at", ""),
            }
    return promoted


def _find_next_open_mw5xx(drive_root: Path) -> str:
    """Return next unused MW_5XX ID in 500..599."""
    mw_root = drive_root / "04_MakerWorld_Models"
    used: set[int] = set()
    if mw_root.is_dir():
        for d in mw_root.iterdir():
            if d.is_dir():
                m = _MW5XX_RE.match(d.name)
                if m:
                    used.add(int(m.group(2)))
    for num in range(SERIES_MIN, SERIES_MAX + 1):
        if num not in used:
            return f"MW_{num}"
    raise RuntimeError(f"All terrain series IDs MW_{SERIES_MIN}..MW_{SERIES_MAX} are occupied!")


def scan_terrain_vault(drive_root: Optional[Path] = None) -> Dict[str, Any]:
    """
    Scan `Grim Dark/` across all waves (Wave 2 K01-K15, Cycle 2 Trench T1-T3, FoldForge F01-F15),
    reconcile with `terrain_vault_index.json` and `04_MakerWorld_Models/MW_5*`, and return the
    unified vault ledger dict.
    """
    droot = Path(drive_root) if drive_root else find_drive_root()
    gd = droot / "Grim Dark"
    index_path = gd / "terrain_vault_index.json"
    existing_idx = _safe_load_json(index_path)
    existing_by_id: Dict[str, Dict[str, Any]] = {
        str(item.get("id", "")).upper(): item
        for item in (existing_idx.get("kits") or [])
        if isinstance(item, dict) and item.get("id")
    }
    promoted_live = _discover_promoted_mw5xx(droot)

    kits: List[Dict[str, Any]] = []

    def _merge_status(kit_id: str, rec: Dict[str, Any]) -> Dict[str, Any]:
        prev = existing_by_id.get(kit_id, {})
        live_promo = promoted_live.get(kit_id)
        if live_promo:
            rec["status"] = "PROMOTED"
            rec["mw_id"] = live_promo["mw_id"]
            rec["mw_folder"] = live_promo["mw_folder"]
            rec["promoted_at"] = live_promo.get("promoted_at") or prev.get("promoted_at", "")
        else:
            prev_status = str(prev.get("status") or "VAULT").upper()
            rec["status"] = prev_status if prev_status in ("VAULT", "PRINT_QUEUE", "ARCHIVED") else "VAULT"
            rec["mw_id"] = ""
            rec["mw_folder"] = ""
            rec["promoted_at"] = ""
        if prev.get("notes"):
            rec["notes"] = prev["notes"]
        return rec

    # 1. Wave 2 15-Kit Expansion (`K01`–`K15`)
    w2_dir = gd / "07_Wave2_15Kit_StressTest"
    w2_tel = _safe_load_json(w2_dir / "wave2_15kit_master_telemetry.json")
    for k in w2_tel.get("kits") or []:
        kid = str(k.get("id", "")).upper()
        slug = str(k.get("slug", ""))
        rname = str(k.get("round", "r3"))
        kit_dir = w2_dir / f"{kid}_{slug}"
        rdir = kit_dir / rname if (kit_dir / rname).is_dir() else _highest_round_dir(kit_dir)
        curated = CURATED_KIT_METADATA.get(kid, {})
        tmf_path = ""
        audit_3d = ""
        if curated.get("special_3mf"):
            cand = gd / curated["special_3mf"]
            if cand.is_file():
                tmf_path = str(cand)
        if curated.get("special_audit_jpg"):
            cand_jpg = gd / curated["special_audit_jpg"]
            if cand_jpg.is_file():
                audit_3d = str(cand_jpg)
        rec = {
            "id": kid,
            "series": "Wave2_Grimdark",
            "slug": slug,
            "title": curated.get("title") or str(k.get("title", slug)),
            "genre": "Foldable Gothic" if "fold" in slug else "Grimdark",
            "foldable": bool("fold" in slug or "fold" in str(k.get("title", "")).lower()),
            "round": rdir.name if rdir else rname,
            "pro_score": float(k.get("pro", 0.0)),
            "bed": str(k.get("bed", "Standard")),
            "dims_mm": k.get("dims_mm") or [],
            "pla_g": float(k.get("pla_g", 0.0)),
            "n_parts": int(k.get("n_parts", 1)),
            "shield_faces": int(k.get("shield_faces", 0)),
            "kit_dir": str(kit_dir),
            "round_dir": str(rdir) if rdir else "",
            "standalone_3mf": tmf_path,
            "plate_audit_3d_jpg": audit_3d,
            "audit_sheet_3x2": str(k.get("audit_sheet") or ""),
        }
        kits.append(_merge_status(kid, rec))

    # 2. Cycle 2 Iron Mire Trench Tiles (`T1`–`T3`)
    c2_dir = gd / "08_Cycle2_AutoLab_v2_KillZone"
    if c2_dir.is_dir():
        for tdir in sorted(c2_dir.glob("T*_*")):
            if not tdir.is_dir():
                continue
            m = re.match(r"^(T\d+)_(.+)$", tdir.name)
            if not m:
                continue
            tid, slug = m.group(1).upper(), m.group(2)
            rdir = _highest_round_dir(tdir)
            summ_files = list(rdir.glob("*_summary.json")) if rdir else []
            summ = _safe_load_json(summ_files[0]) if summ_files else {}
            kmeta = summ.get("kit") if isinstance(summ.get("kit"), dict) else {}
            saud = summ.get("showcase_audit") if isinstance(summ.get("showcase_audit"), dict) else {}
            ind_stls = summ.get("individual_stls") if isinstance(summ.get("individual_stls"), dict) else {}
            audit_3x2 = list(rdir.glob("*_terrain_audit_3x2.jpg")) if rdir else []
            rec = {
                "id": tid,
                "series": "Cycle2_IronMire_Trench",
                "slug": slug,
                "title": str(kmeta.get("title") or slug.replace("_", " ").title()),
                "genre": "Trench",
                "foldable": False,
                "round": rdir.name if rdir else "",
                "pro_score": float(summ.get("pro_score", 8.5)),
                "bed": "A1 Mini" if str(kmeta.get("bed", "")).lower() == "a1_mini" else "Standard",
                "dims_mm": saud.get("dims_mm") or [],
                "pla_g": float(saud.get("est_terrain_pla_g", 0.0)),
                "n_parts": max(1, len(ind_stls)),
                "shield_faces": 0,
                "kit_dir": str(tdir),
                "round_dir": str(rdir) if rdir else "",
                "standalone_3mf": "",
                "plate_audit_3d_jpg": "",
                "audit_sheet_3x2": str(audit_3x2[0]) if audit_3x2 else "",
            }
            kits.append(_merge_status(tid, rec))

    # 3. FoldForge 15-Series (`F01`–`F15`)
    ff_dir = gd / "09_FoldForge_15_Series"
    ff_tel = _safe_load_json(ff_dir / "foldforge_15_master_telemetry.json")
    for k in ff_tel.get("kits") or []:
        fid = str(k.get("id", "")).upper()
        slug = str(k.get("slug", ""))
        rname = str(k.get("round", "r3"))
        # Locate kit dir even if slug was renamed (e.g. F15 citadel -> bastion)
        matches = list(ff_dir.glob(f"{fid}_*"))
        kit_dir = matches[0] if matches else (ff_dir / f"{fid}_{slug}")
        rdir = kit_dir / rname if (kit_dir / rname).is_dir() else _highest_round_dir(kit_dir)
        rec = {
            "id": fid,
            "series": "FoldForge_15",
            "slug": slug,
            "title": str(k.get("title", slug)),
            "genre": str(k.get("genre", "Foldable")),
            "foldable": True,
            "round": rdir.name if rdir else rname,
            "pro_score": float(k.get("final_pro", 0.0)),
            "bed": "Standard (1-Plate P2S)",
            "dims_mm": k.get("dims_mm") or [],
            "pla_g": float(k.get("pla_g", 0.0)),
            "folded_thick_mm": float(k.get("folded_thick_mm", 0.0)),
            "n_parts": int(k.get("n_parts", 1)),
            "shield_faces": int(k.get("shield_faces", 0)),
            "kit_dir": str(kit_dir),
            "round_dir": str(rdir) if rdir else "",
            "standalone_3mf": str(k.get("tmf_path") or ""),
            "plate_audit_3d_jpg": str(k.get("plate_audit_3d_jpg") or ""),
            "audit_sheet_3x2": str(k.get("audit_sheet_3x2") or ""),
            "kinematic_sheet_2x2": str(k.get("kinematic_sheet_2x2") or ""),
        }
        kits.append(_merge_status(fid, rec))

    # 4. Cycle 4 ScatterForge 30-Piece Starter Packs (`SP01`–`SP03`)
    sf_dir = gd / "11_Cycle4_ScatterForge_30_Suite"
    sf_tel = _safe_load_json(sf_dir / "scatterforge_30_master_telemetry.json")
    for sp in sf_tel.get("starter_packs") or []:
        spid = str(sp.get("id", "")).upper()
        slug = str(sp.get("slug", ""))
        rec = {
            "id": spid,
            "series": "Cycle4_ScatterForge_30",
            "slug": slug,
            "title": str(sp.get("title", slug)),
            "genre": str(sp.get("genre", "Scatter Terrain")),
            "foldable": False,
            "round": "final",
            "pro_score": float(sp.get("pro_mean", 0.0)),
            "bed": "Standard (1-Plate P2S, 10 pcs)",
            "dims_mm": sp.get("plate_footprint_mm") or [256.0, 256.0, 62.0],
            "pla_g": float(sp.get("total_pla_g", 0.0)),
            "n_parts": int(sp.get("n_parts", 10)),
            "shield_faces": 0,
            "kit_dir": str(sf_dir),
            "round_dir": str(sf_dir / "00_Final_30_STLs"),
            "part_stl_paths": list(sp.get("stl_paths") or []),
            "standalone_3mf": str(sp.get("tmf_path") or ""),
            "plate_audit_3d_jpg": str(sp.get("plate_audit_3d_jpg") or ""),
            "handy_12plate_3mf": str(sp.get("handy_12plate_3mf") or ""),
            "handy_12plate_audit_jpg": str(sp.get("handy_12plate_audit_jpg") or ""),
            "individual_3mf_paths": list(sp.get("individual_3mf_paths") or []),
            "extra_cad_previews": list(sp.get("extra_cad_previews") or []),
            "audit_sheet_3x2": str(sf_tel.get("master_showcase_jpg") or ""),
        }
        kits.append(_merge_status(spid, rec))

    # 5. IronBastion Tournament Sector Suite (`IB02`, `IB03`, `IB04`, `IB08`–`IB13`)
    ib_root = gd / "20_IronBastion_Tournament_Sector_Suite"
    if ib_root.is_dir():
        ib_m3f_dir = ib_root / "05_Print_Ready_3MFs"
        ib_gal_dirs = [
            droot / "04_MakerWorld_Models" / "_Collections_And_QA" / "IronBastion_MW510_Preview_Gallery",
            droot / "04_MakerWorld_Models" / "MW_510_IronBastion_Tournament_Sector_Suite" / "00_PREVIEW_GALLERY",
            ib_root / "00_PREVIEW_GALLERY",
        ]
        ib_candidates: List[Path] = []
        for sub_name in ("99_Graduated_Lab_Archive", "04_AutoLab_Builds"):
            sub_p = ib_root / sub_name
            if sub_p.is_dir():
                ib_candidates.extend(sorted(p for p in sub_p.glob("IB*_*") if p.is_dir()))
        seen_ib: set[str] = set()
        for kdir in ib_candidates:
            m_ib = re.match(r"^(IB\d{2})_(.+)$", kdir.name, re.IGNORECASE)
            if not m_ib:
                continue
            ibid = m_ib.group(1).upper()
            if ibid in seen_ib:
                continue
            seen_ib.add(ibid)
            slug = m_ib.group(2)
            curated = CURATED_KIT_METADATA.get(ibid, {})
            # Pick curated champion cycle directory (or highest IBXX_cN directory)
            c_pref = curated.get("champion_cycle")
            cdir: Optional[Path] = None
            if c_pref and (kdir / f"{ibid}_{c_pref}").is_dir():
                cdir = kdir / f"{ibid}_{c_pref}"
            else:
                best_c = -1
                for ch in kdir.iterdir():
                    mc = re.match(rf"^{re.escape(ibid)}_c(\d+)$", ch.name, re.IGNORECASE)
                    if ch.is_dir() and mc and int(mc.group(1)) > best_c:
                        best_c = int(mc.group(1))
                        cdir = ch
            if cdir is None:
                continue
            part_stls = sorted(
                p for p in cdir.glob("*.stl")
                if "assembled" not in p.name.lower() and "showcase" not in p.name.lower() and not p.name.startswith("_")
            )
            if not part_stls:
                continue
            summ_files = sorted(cdir.glob("*_summary.json"))
            summ = _safe_load_json(summ_files[0]) if summ_files else {}
            m3f_matches = sorted(ib_m3f_dir.glob(f"{ibid}_*.3mf")) if ib_m3f_dir.is_dir() else []
            tmf_path = str(m3f_matches[0]) if m3f_matches else ""
            audit_3d = str(m3f_matches[0]).replace(".3mf", "_PlateAudit_3D.jpg") if m3f_matches else ""
            if audit_3d and not Path(audit_3d).is_file():
                audit_3d = ""

            # Collect clean assembled/macro CAD previews (NEVER build-plate heatmaps or raw A/B sheets!)
            extra_prevs: List[str] = []
            for p_sh in sorted(cdir.glob("*Assembled*Showcase*.stl")):
                extra_prevs.append(str(p_sh))
            for gdir in ib_gal_dirs:
                if gdir.is_dir():
                    found_g = sorted(gdir.glob(f"{ibid}_0[123]_*.jpg"))
                    if found_g:
                        extra_prevs.extend(str(p) for p in found_g)
                        break
            if not any(p.endswith(".jpg") for p in extra_prevs):
                for p_m in sorted(cdir.glob("*_MACRO_6UP.jpg")):
                    extra_prevs.append(str(p_m))

            rec = {
                "id": ibid,
                "series": "IronBastion_Sector_Suite",
                "slug": slug,
                "title": curated.get("title") or slug.replace("_", " "),
                "genre": "Industrial Foundry" if int(ibid[2:]) >= 9 else "Gothic Industrial",
                "foldable": False,
                "round": cdir.name.split("_")[-1],
                "pro_score": float(curated.get("pro_score") or summ.get("pro_score") or 8.2),
                "bed": "A1 Mini (180mm)" if curated.get("printer_suffix") == "_A1M.3mf" else "Standard (P2S 256mm)",
                "dims_mm": [],
                "pla_g": float(summ.get("total_pla_g") or summ.get("pla_g") or 0.0),
                "n_parts": len(part_stls),
                "shield_faces": 0,
                "kit_dir": str(kdir),
                "round_dir": str(cdir),
                "part_stl_paths": [str(p) for p in part_stls],
                "standalone_3mf": tmf_path,
                "plate_audit_3d_jpg": audit_3d,
                "extra_cad_previews": extra_prevs,
                "audit_sheet_3x2": "",
            }
            kits.append(_merge_status(ibid, rec))

    by_status: Dict[str, int] = {}
    for k in kits:
        st = k["status"]
        by_status[st] = by_status.get(st, 0) + 1

    return {
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "series_band": f"MW_{SERIES_MIN}–MW_{SERIES_MAX} (tabletop_terrain)",
        "next_open_mw_id": _find_next_open_mw5xx(droot),
        "total_vault_kits": len(kits),
        "by_status": by_status,
        "kits": kits,
    }


def write_terrain_vault_status(
    drive_root: Optional[Path] = None,
    vault_data: Optional[Dict[str, Any]] = None,
) -> Tuple[Path, Path]:
    """Write `Grim Dark/terrain_vault_index.json` and `Grim Dark/TERRAIN_VAULT_STATUS.md`."""
    droot = Path(drive_root) if drive_root else find_drive_root()
    gd = droot / "Grim Dark"
    gd.mkdir(parents=True, exist_ok=True)
    data = vault_data if vault_data is not None else scan_terrain_vault(droot)

    idx_path = gd / "terrain_vault_index.json"
    idx_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    kits = data.get("kits", [])
    promoted = [k for k in kits if k["status"] == "PROMOTED"]
    queued = [k for k in kits if k["status"] == "PRINT_QUEUE"]
    vault_only = [k for k in kits if k["status"] == "VAULT"]
    archived = [k for k in kits if k["status"] == "ARCHIVED"]

    lines: List[str] = [
        "# Grim Dark Tabletop Terrain Vault & `MW_500–599` Promotion Ledger",
        "",
        f"- **Updated**: `{data['updated_at']}`",
        f"- **Reserved MakerWorld Series Band**: `MW_500–MW_599` (`tabletop_terrain`)",
        f"- **Next Open Model ID**: `{data['next_open_mw_id']}`",
        f"- **Vault Totals**: `{data['total_vault_kits']}` kits — "
        f"`{len(promoted)}` Promoted (`MW_5XX`) | `{len(queued)}` Print Queue | "
        f"`{len(vault_only)}` Ready in Vault | `{len(archived)}` Archived",
        "",
        "## Workflow Commands",
        "```powershell",
        "cd3d terrain-vault                      # Refresh this ledger & list all vault kits",
        "cd3d terrain-vault --queue F01          # Flag a kit as next up to print",
        "cd3d terrain-promote F01                # Promote a printed winner -> next MW_5XX folder + cd3d sync",
        "```",
        "",
        "## 1. Promoted to Active Publishing Queue (`04_MakerWorld_Models/MW_500–599`)",
        "",
    ]

    if promoted:
        lines += [
            "| MW ID | Kit | Title | Parts | Est. PLA | MakerWorld Folder | Promoted |",
            "| :--- | :--- | :--- | :---: | :---: | :--- | :--- |",
        ]
        for k in sorted(promoted, key=lambda x: x.get("mw_id", "")):
            lines.append(
                f"| **{k['mw_id']}** | `{k['id']}` | {k['title']} | {k['n_parts']} | "
                f"~{k['pla_g']:.0f} g | `{k['mw_folder']}` | {k.get('promoted_at', '')[:10]} |"
            )
    else:
        lines.append("_No kits promoted yet. Run `cd3d terrain-promote <KIT_ID>` after your first test print._")

    lines += ["", "## 2. Print Queue (Next Up on the Printer)", ""]
    if queued:
        lines += [
            "| Kit | Series | Title | Pro | Parts | Est. PLA | 1-Plate `.3mf` Ready |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
        ]
        for k in queued:
            has_3mf = "YES" if k.get("standalone_3mf") and Path(k["standalone_3mf"]).is_file() else "Auto-pack on promote"
            lines.append(
                f"| `{k['id']}` | {k['series']} | {k['title']} | {k['pro_score']:.1f} | "
                f"{k['n_parts']} | ~{k['pla_g']:.0f} g | {has_3mf} |"
            )
    else:
        lines.append("_Queue empty. Flag favorites with `cd3d terrain-vault --queue F01`._")

    lines += ["", "## 3. Ready in Vault (`Grim Dark/` — Verified 100% SHIP)", ""]
    lines += [
        "| Kit | Series | Genre | Title | Pro | Parts | Est. PLA | 1-Plate `.3mf` |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for k in vault_only:
        has_3mf = "YES" if k.get("standalone_3mf") and Path(k["standalone_3mf"]).is_file() else "Auto-pack"
        lines.append(
            f"| `{k['id']}` | {k['series']} | {k['genre']} | {k['title']} | "
            f"{k['pro_score']:.1f} | {k['n_parts']} | ~{k['pla_g']:.0f} g | {has_3mf} |"
        )

    if archived:
        lines += ["", "## 4. Archived", ""]
        for k in archived:
            lines.append(f"- `{k['id']}` — {k['title']}")

    md_path = gd / "TERRAIN_VAULT_STATUS.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return idx_path, md_path


def _measure_stls(stl_paths: Sequence[Path]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for p in stl_paths:
        m = trimesh.load(str(p), force="mesh")
        ext = [round(float(x), 2) for x in m.extents]
        vol_cm3 = abs(float(m.volume)) / 1000.0
        est_g = round(vol_cm3 * 1.24 * 0.28, 1)
        rows.append(
            {
                "filename": p.name,
                "faces": int(len(m.faces)),
                "dims_mm": ext,
                "volume_cm3": round(vol_cm3, 1),
                "est_pla_g": est_g,
                "watertight": bool(m.is_watertight),
            }
        )
    return rows


def _auto_pack_single_plate_3mf(
    kit: Dict[str, Any],
    part_stls: Sequence[Path],
    out_3mf: Path,
    title: str,
) -> Tuple[Path, Path]:
    """Pack bed-ready part STLs onto a verified single Bambu Lab P2S plate (zero supports, no brim)."""
    # Simple non-overlapping row placement centered on 256x256 P2S plate
    placed: List[Dict[str, Any]] = []
    boxes: List[Tuple[Path, float, float]] = []
    for p in part_stls:
        m = trimesh.load(str(p), force="mesh")
        boxes.append((p, float(m.extents[0]), float(m.extents[1])))

    gap = 12.0
    total_w = sum(w for _, w, _ in boxes) + gap * max(0, len(boxes) - 1)
    if total_w <= 238.0:
        cur_x = 128.0 - total_w / 2.0
        for p, w, _h in boxes:
            placed.append(
                {
                    "stl": str(p),
                    "name": p.stem,
                    "x": round(cur_x + w / 2.0, 2),
                    "y": 128.0,
                }
            )
            cur_x += w + gap
    else:
        # 2-row fallback inside 256x256
        coords = [(72.0, 74.0), (184.0, 74.0), (72.0, 182.0), (184.0, 182.0)]
        for i, (p, _w, _h) in enumerate(boxes):
            cx, cy = coords[i % len(coords)]
            placed.append({"stl": str(p), "name": p.stem, "x": cx, "y": cy})

    manifest = {
        "title": f"{title} (1-Plate P2S)",
        "output": str(out_3mf),
        "filaments": ["#7D8085"],
        "quality": "standard_020",
        "audit": True,
        "project_overrides": {"enable_support": "0"},
        "plates": [
            {
                "name": f"Plate 1 - {kit['id']} Complete Kit",
                "color": "#7D8085",
                "filament_idx": 1,
                "preset": "zero_support",
                "overrides": {
                    "wall_loops": "2",
                    "sparse_infill_density": "8%",
                    "sparse_infill_pattern": "lightning",
                    "brim_type": "no_brim",
                },
                "objects": placed,
            }
        ],
    }
    manifest_path = out_3mf.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    try:
        pack_3mf.pack_from_manifest(manifest_path, run_audit_override=False)
    finally:
        manifest_path.unlink(missing_ok=True)
    audit_res = plate_audit.audit_3mf(out_3mf, allow_pip=bool(kit.get("foldable")))
    if audit_res.get("failures"):
        raise RuntimeError(f"Auto-packed .3mf failed plate_audit: {audit_res['failures']}")
    audit_jpg = Path(str(out_3mf).replace(".3mf", "_PlateAudit_3D.jpg"))
    return out_3mf, audit_jpg


def _build_model_listing_md(
    *,
    mw_id: str,
    folder_name: str,
    kit: Dict[str, Any],
    title: str,
    alt_titles: Sequence[str],
    tags: Sequence[str],
    part_metrics: Sequence[Dict[str, Any]],
    tmf_name: str,
    tmf_truth: Dict[str, Any],
    printed_verified: bool,
    handy_tmf_name: str = "",
    individual_3mf_count: int = 0,
) -> str:
    """Generate a studio-compliant, IP-clean `MODEL_LISTING.md` with measured geometry & mandatory BOM."""
    s = tmf_truth.get("summary") or {}
    total_pla_g = round(sum(float(p["est_pla_g"]) for p in part_metrics), 1)
    total_vol_cm3 = round(sum(float(p["volume_cm3"]) for p in part_metrics), 1)
    max_x = max((p["dims_mm"][0] for p in part_metrics), default=0.0)
    max_y = max((p["dims_mm"][1] for p in part_metrics), default=0.0)
    max_z = max((p["dims_mm"][2] for p in part_metrics), default=0.0)
    fits_a1_single_part = bool(max_x <= 180.0 and max_y <= 180.0 and max_z <= 180.0)

    printer_model = s.get("printer_model") or "Bambu Lab P2S"
    layer_h = s.get("layer_height") or "0.2"
    init_layer_h = s.get("initial_layer_print_height") or "0.2"
    walls = s.get("wall_loops") or "2"
    infill_pct = s.get("sparse_infill_density") or "8%"
    infill_pat = str(s.get("sparse_infill_pattern") or "lightning").capitalize()
    sup_on = str(s.get("enable_support") or "0") == "1"
    sup_label = "Tree (Auto)" if sup_on else "NONE (0% Support-Free)"
    brim_raw = s.get("object_brim_type") or s.get("global_brim_type") or "no_brim"
    brim_label = "None (`no_brim`)" if brim_raw == "no_brim" else brim_raw
    filament_str = s.get("filament") or "PLA (Bambu PLA Tough+ / Matte Charcoal or Stone Grey)"

    curated = CURATED_KIT_METADATA.get(kit["id"], {})
    blurb = curated.get("summary_blurb") or (
        f"Support-free 28mm/32mm grimdark tabletop terrain piece (`{kit['id']}`) engineered for "
        f"crisp FDM printing straight on a Textured PEI plate with zero glue, zero hardware, and "
        f"game-ready miniature base clearances."
    )
    highlights = curated.get("design_highlights") or [
        "100% Support-Free FDM Geometry: Zero tree supports and zero brim needed on Textured PEI.",
        "28mm / 32mm Tabletop Scale: Engineered with clean flat miniature base clearances and authentic battle-damaged stonework.",
        "Fast, Light Terrain Profile: Prints cleanly at 0.20 mm layer height, 2 walls, and 8% Lightning infill.",
        "100% Original Procedural CAD: Built from scratch with zero third-party IP trademarks or AI mesh generation.",
    ]

    status_str = (
        "PRINTED_NEEDS_PHOTOS (Physical test print verified clean; awaiting 4-5 real camera photos in `07_Real_Print_Photos/` before `makerworld_ready`)"
        if printed_verified
        else "PROMOTED_NEEDS_PRINT_AND_PHOTOS (Awaiting physical test print & 4-5 real camera photos before `makerworld_ready`)"
    )

    a1_note = (
        f"Each individual part fits on Bambu Lab A1 Mini (`<= 180 mm` max part `{max_x:.1f} × {max_y:.1f} × {max_z:.1f} mm`, split across 2 plates); "
        f"on P2S / P1S / X1C / A1 (`256 × 256 mm`), all `{len(part_metrics)}` parts print together on **1 single plate**."
        if fits_a1_single_part
        else f"Designed for standard `256 × 256 mm` plates (P2S / P1S / X1C / A1); largest part `{max_x:.1f} × {max_y:.1f} × {max_z:.1f} mm`."
    )

    title = format_grimdad_title(title)
    alt_titles = [format_grimdad_title(t) for t in alt_titles]
    tags = ensure_grimdad_tags(tags)

    lines: List[str] = [
        f"# {mw_id} — {title}",
        "",
        f"- **Model Folder**: `{folder_name}`",
        f"- **Sub-Brand**: **GrimDad** (by `@CosplayDad3D` — cover lockup via `cosplaydad.media.grimdad_lockup` / `brand=\"grimdad\"`, collection: {GRIMDAD_COLLECTION_URL})",
        f"- **Vault Provenance**: `Grim Dark` Kit `{kit['id']}` (`{kit['series']}`, round `{kit['round']}`, Blind Pro `{kit['pro_score']:.1f}/10`)",
        f"- **Category**: `Miniatures > Architecture` _(secondary option: `Toys & Games > Board Games`)_",
        f"- **Release Status**: {status_str}",
        "- **AIGC / Exclusive Program**: `AIGC = NO` (100% Original Procedural Python CAD — zero AI 3D mesh generation) | `Exclusive Model Program = OFF` (Standing Studio Rule — Kevin Dec 26)",
        "- **License**: Standard Digital File License",
        f"- **Tags ({len(tags)}/10)**: `{', '.join(tags)}`",
        "",
        "## Title Options (All <= 50 Chars, GrimDad Brand Formula, 100% IP-Clean)",
        f"- **Primary [{len(title)}/50 chars]**: `{title}`",
    ]
    for i, alt in enumerate(alt_titles, 2):
        lines.append(f"- **Option {i} [{len(alt)}/50 chars]**: `{alt}`")

    lines += [
        "",
        "## Overview",
        "**Part of the GrimDad tabletop terrain & miniature line by @CosplayDad3D.**",
        "",
        blurb,
        "",
        f"Browse the full GrimDad Tabletop collection (terrain, bases, trays & scatter): {GRIMDAD_COLLECTION_URL}",
        "",
        "## Key Features",
    ]
    for h in highlights:
        lines.append(f"- {h}")

    lines += [
        "",
        "## Measured Part Geometry (`05_Final_STL_Under500k/`)",
        "",
        "| STL File | Dimensions (X × Y × Z mm) | Triangles | Volume (cm³) | Est. PLA (g) | Watertight |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for pm in part_metrics:
        dx, dy, dz = pm["dims_mm"]
        lines.append(
            f"| `{pm['filename']}` | `{dx:.2f} × {dy:.2f} × {dz:.2f}` | "
            f"`{pm['faces']:,}` | `{pm['volume_cm3']:.1f}` | `~{pm['est_pla_g']:.1f} g` | "
            f"{'YES' if pm['watertight'] else 'NO'} |"
        )
    lines.append(
        f"| **Total ({len(part_metrics)} part{'s' if len(part_metrics) != 1 else ''})** | — | "
        f"`{sum(p['faces'] for p in part_metrics):,}` | `{total_vol_cm3:.1f}` | **`~{total_pla_g:.1f} g`** | **PASS** |"
    )

    lines += [
        "",
        f"## Verified Print Profile (`06_Bambu_3MF_Profile/{tmf_name}`)",
        f"- **Printer**: `{printer_model}` (`0.4 mm` nozzle, Textured PEI Plate) — {a1_note}",
        f"- **Layer Height**: `{layer_h} mm` (`{init_layer_h} mm` first layer)",
        f"- **Walls / Infill**: `{walls}` wall loops | `{infill_pct}` `{infill_pat}` infill (verified per-object `.3mf` overrides)",
        f"- **Supports**: `{sup_label}`",
        f"- **Brim**: {brim_label}",
        f"- **Filament Profile**: `{filament_str}`",
    ]
    if handy_tmf_name:
        lines += [
            f"- **MakerWorld Profile 2 (A1 Mini + Bambu Handy Solo Picker)**: `06_Bambu_3MF_Profile/{handy_tmf_name}` — **12 Plates**: `Plate 1–2` = two 5-piece half-packs (`<= 168 × 168 mm`, fits A1 Mini `180 × 180 mm` & all larger beds!) + `Plates 3–12` = each of the 10 pieces centered solo on its own named plate for 1-tap Bambu Handy phone printing!",
        ]
    if individual_3mf_count > 0:
        lines += [
            f"- **Internal Archive (`Individual_Single_Piece_3MFs/`)**: `{individual_3mf_count}` standalone single-piece `.3mf` files archived locally ONLY — **NEVER upload these to MakerWorld** per standing `MUSE_TERRAIN_PACK_UPLOAD_SOP` (upload 10 STLs in Step 1 + the 2 pack `.3mf` profiles in Step 3 only).",
        ]
    # Build clean Boost Me popup copy (fixed title "Boost Me" + punchy first-line headline per Kevin Dec 28)
    n_plates = max(1, len(tmf_truth.get("plates") or []))
    plate_str = f"{n_plates}-plate"
    boost_msg = (
        f"Want More Support-Free GrimDad 28mm Terrain? Drop a Free Boost!\n"
        f"Every GrimDad ruin and industrial cover kit is engineered 100% support-free and brim-free "
        f"for crisp drybrushing right off the PEI plate. A free MakerWorld Boost helps fund more free "
        f"modular tabletop ruins and wargaming scatter kits!\n\n"
        f"More GrimDad Tabletop Terrain: {GRIMDAD_COLLECTION_URL}"
    )

    lines += [
        "",
        "## Bill of Materials (BOM)",
        "",
        "| Category | Item / Material | Color / Spec | Quantity |",
        "| :--- | :--- | :--- | :--- |",
        f"| Filament | Bambu PLA Tough+ or Bambu PLA Matte | Matte Charcoal / Ash Grey / Stone Grey | ~{total_pla_g:.0f} g (~{total_vol_cm3:.1f} cm³ solid CAD volume) |",
        "| Hardware | **Hardware: NONE** | Zero screws, magnets, pins, or glue required (100% support-free / friction-fit) | 0 pcs |",
        "",
        "## Boost Me Popup Copy",
        "- **Boost Title:** `Boost Me` _(fixed by MakerWorld)_",
        f"- **Boost Message (`{len(boost_msg)}/500` chars):**",
    ]
    for bl in boost_msg.splitlines():
        lines.append(f"  {bl}" if bl else "")
    lines += [
        "",
        "## Publishing Checklist",
        f"- [x] Bed-ready watertight STLs exported to `05_Final_STL_Under500k/` (`{len(part_metrics)}` printable part{'s' if len(part_metrics) != 1 else ''})",
        f"- [x] Verified {plate_str} Bambu Studio `.3mf` + 3D Plate Audit in `06_Bambu_3MF_Profile/` (`{tmf_name}`)",
        f"- [{'x' if printed_verified else ' '}] Physical test print completed and verified clean on Bambu PEI plate",
        "- [ ] Drop 4-5 real camera photos spanning >= 3 distinct angles (deployed hero, alternate side, miniature base on balcony, fresh PEI plate) into `07_Real_Print_Photos/`",
        "- [ ] Run `makerworld_ready` + `cd3d audit` to generate `MakerWorld_Ready/`, `Instagram_Ready/`, and `Facebook_And_Community_Ready/`",
        "",
    ]

    md_text = "\n".join(lines)
    # Fail-closed IP firewall over title, tags, and entire listing body
    ip_res = audit_terrain_ip_metadata(
        title=title,
        tags=tags,
        description=md_text,
        filenames=[folder_name, tmf_name] + [p["filename"] for p in part_metrics],
    )
    if not ip_res["ip_clean"]:
        raise ValueError(f"Generated MODEL_LISTING.md failed IP firewall: {ip_res['violations']}")
    return md_text


def promote_terrain_kit(
    kit_id: str,
    *,
    drive_root: Optional[Path] = None,
    mw_id: Optional[str] = None,
    title_override: Optional[str] = None,
    printed_verified: Optional[bool] = None,
    run_sync: bool = True,
    overwrite: bool = False,
) -> Dict[str, Any]:
    """
    Promote a verified kit from `Grim Dark/` into `04_MakerWorld_Models/MW_5XX_<Clean_Title>/`,
    update `Grim Dark/terrain_vault_index.json` + `TERRAIN_VAULT_STATUS.md`, and run `cd3d sync`.
    """
    droot = Path(drive_root) if drive_root else find_drive_root()
    gd = droot / "Grim Dark"
    vault = scan_terrain_vault(droot)
    kid = kit_id.strip().upper()

    matches = [k for k in vault["kits"] if k["id"].upper() == kid]
    if not matches:
        known = ", ".join(k["id"] for k in vault["kits"])
        raise KeyError(f"Terrain kit {kid!r} not found in Grim Dark vault. Available: {known}")
    kit = matches[0]

    if kit["status"] == "PROMOTED" and not overwrite:
        raise FileExistsError(
            f"Kit {kid} is already promoted as {kit['mw_id']} ({kit['mw_folder']}). "
            f"Pass --overwrite to refresh its files in place."
        )

    curated = CURATED_KIT_METADATA.get(kid, {})
    target_mw_id = (mw_id or kit.get("mw_id") or _find_next_open_mw5xx(droot)).strip().upper()
    m_id = _MW5XX_RE.match(target_mw_id)
    if not m_id:
        raise ValueError(f"Terrain promotions must use MW_500..MW_599 series IDs, got {target_mw_id!r}")

    title = title_override or curated.get("title") or _make_ip_clean_title(kit["title"], kid, foldable=bool(kit.get("foldable")))
    alt_titles = list(curated.get("alt_titles") or [])
    tags = list(curated.get("tags") or (FOLDABLE_TERRAIN_TAGS if kit.get("foldable") else DEFAULT_TERRAIN_TAGS))
    if len(tags) != 10:
        raise ValueError(f"MakerWorld requires exactly 10 tags, got {len(tags)}")
    for tg in tags:
        if tg.lower() in BRAND_WASTE_TAGS:
            raise ValueError(f"Brand-waste tag prohibited: {tg!r}")

    # Validate title & tags upfront before touching Drive
    ip_pre = audit_terrain_ip_metadata(title=title, tags=tags)
    if not ip_pre["ip_clean"]:
        raise ValueError(f"Metadata failed IP firewall: {ip_pre['violations']}")

    raw_folder_slug = curated.get("folder_slug") or _clean_slug_tokens(title)
    folder_slug = strip_internal_lab_prefix(raw_folder_slug)
    folder_name = kit.get("mw_folder") if (overwrite and kit.get("mw_folder")) else f"{target_mw_id}_{folder_slug}"
    mw_dir = droot / "04_MakerWorld_Models" / folder_name

    stl_dir = mw_dir / "05_Final_STL_Under500k"
    prof_dir = mw_dir / "06_Bambu_3MF_Profile"
    photos_dir = mw_dir / "07_Real_Print_Photos"
    cad_dir = mw_dir / "08_CAD_Previews"
    for d in (stl_dir, prof_dir, photos_dir, cad_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Copy bed-ready printable part STLs into 05_Final_STL_Under500k/
    explicit_stls = [Path(p) for p in (kit.get("part_stl_paths") or []) if Path(p).is_file()]
    round_dir = Path(kit["round_dir"]) if kit.get("round_dir") else None
    if explicit_stls:
        src_part_stls = explicit_stls
    else:
        if not round_dir or not round_dir.is_dir():
            raise FileNotFoundError(f"Missing round directory for {kid}: {kit.get('round_dir')}")
        parts_src_dir = round_dir / "parts"
        src_part_stls = sorted(parts_src_dir.glob("*.stl")) if parts_src_dir.is_dir() else []
        if not src_part_stls:
            # Single-piece kit without parts/ subfolder
            src_part_stls = sorted(p for p in round_dir.glob("*.stl") if not p.name.startswith("_"))
    if not src_part_stls:
        raise FileNotFoundError(f"No printable STLs found in {round_dir}")

    copied_stls: List[Path] = []
    for src in src_part_stls:
        dest_name = sanitize_promoted_filename(src.name, target_mw_id)
        dest = stl_dir / dest_name
        shutil.copy2(src, dest)
        copied_stls.append(dest)

    # 2. Copy or auto-pack verified `.3mf` + optional 12-plate Handy `.3mf` + solo `.3mf`s
    src_handy_tmf = Path(kit["handy_12plate_3mf"]) if kit.get("handy_12plate_3mf") else None
    src_handy_audit = Path(kit["handy_12plate_audit_jpg"]) if kit.get("handy_12plate_audit_jpg") else None
    has_handy = bool(src_handy_tmf and src_handy_tmf.is_file())

    primary_suffix = "_1Plate_Full10pc_P2S.3mf" if has_handy else str(curated.get("printer_suffix") or "_P2S.3mf")
    dest_tmf = prof_dir / f"{folder_name}{primary_suffix}"
    dest_audit_jpg = prof_dir / f"{dest_tmf.stem}_PlateAudit_3D.jpg"
    src_tmf = Path(kit["standalone_3mf"]) if kit.get("standalone_3mf") else None
    src_audit_jpg = Path(kit["plate_audit_3d_jpg"]) if kit.get("plate_audit_3d_jpg") else None

    if src_tmf and src_tmf.is_file():
        sanitize_3mf_internal_metadata(
            src_tmf,
            dest_tmf,
            mw_id=target_mw_id,
            title=f"{target_mw_id} - {format_grimdad_title(title)}",
            lab_id=kid,
        )
        if src_audit_jpg and src_audit_jpg.is_file():
            shutil.copy2(src_audit_jpg, dest_audit_jpg)
        else:
            audit_res = plate_audit.audit_3mf(dest_tmf, allow_pip=bool(kit.get("foldable")))
            if audit_res.get("failures"):
                raise RuntimeError(f"Existing .3mf failed plate_audit: {audit_res['failures']}")
    else:
        _auto_pack_single_plate_3mf(kit, copied_stls, dest_tmf, title)

    dest_handy_tmf: Optional[Path] = None
    dest_handy_audit: Optional[Path] = None
    if has_handy and src_handy_tmf is not None:
        dest_handy_tmf = prof_dir / f"{folder_name}_12Plate_A1Mini_And_Solo_Picker.3mf"
        shutil.copy2(src_handy_tmf, dest_handy_tmf)
        if src_handy_audit and src_handy_audit.is_file():
            dest_handy_audit = prof_dir / f"{dest_handy_tmf.stem}_PlateAudit_3D.jpg"
            shutil.copy2(src_handy_audit, dest_handy_audit)

    copied_solo_3mfs: List[str] = []
    solo_src_paths = [Path(p) for p in (kit.get("individual_3mf_paths") or []) if Path(p).is_file()]
    if solo_src_paths:
        solo_dir = prof_dir / "Individual_Single_Piece_3MFs"
        solo_dir.mkdir(parents=True, exist_ok=True)
        for sp_src in solo_src_paths:
            sp_dst = solo_dir / sanitize_promoted_filename(sp_src.name, target_mw_id)
            shutil.copy2(sp_src, sp_dst)
            copied_solo_3mfs.append(sp_dst.name)

    # Fail-closed promoted filename hygiene gate (blocks leaked R&D prefixes, wrong MW_XXX codes, or dead umbrella)
    fn_issues = check_promoted_filename_hygiene(mw_dir)
    if fn_issues:
        raise ValueError(
            f"Promoted filename hygiene check FAILED for {folder_name}: {'; '.join(fn_issues)}"
        )

    # Verify the final copied .3mf passes plate_audit (0 failures)
    tmf_truth = parse_3mf_truth(dest_tmf)

    # 3. Copy CAD proof sheets & showcase reference STL into 08_CAD_Previews/ (NEVER into 07_Real_Print_Photos/!)
    copied_previews: List[str] = []
    preview_candidates: List[Path] = []
    if kit.get("audit_sheet_3x2"):
        preview_candidates.append(Path(kit["audit_sheet_3x2"]))
    if kit.get("kinematic_sheet_2x2"):
        preview_candidates.append(Path(kit["kinematic_sheet_2x2"]))
    for extra_p in kit.get("extra_cad_previews") or []:
        preview_candidates.append(Path(extra_p))
    if round_dir and round_dir.is_dir():
        for pat in ("*_terrain_audit_3x2.jpg", "*_kinematic_verify_2x2.jpg", "*_01_hero_34_fl.png"):
            preview_candidates.extend(sorted(round_dir.glob(pat)))
    for extra_rel in curated.get("special_extra_previews") or []:
        preview_candidates.append(gd / extra_rel)

    seen_prev: set[str] = set()
    for p in preview_candidates:
        if p.is_file():
            clean_prev_name = sanitize_promoted_filename(p.name, target_mw_id)
            if clean_prev_name not in seen_prev:
                shutil.copy2(p, cad_dir / clean_prev_name)
                copied_previews.append(clean_prev_name)
                seen_prev.add(clean_prev_name)

    # 4. Measure copied STLs & write MODEL_LISTING.md + TERRAIN_SOURCE.json
    part_metrics = _measure_stls(copied_stls)
    is_printed = bool(printed_verified) if printed_verified is not None else bool(curated.get("printed_verified", False))
    listing_md = _build_model_listing_md(
        mw_id=target_mw_id,
        folder_name=folder_name,
        kit=kit,
        title=title,
        alt_titles=alt_titles,
        tags=tags,
        part_metrics=part_metrics,
        tmf_name=dest_tmf.name,
        tmf_truth=tmf_truth,
        printed_verified=is_printed,
        handy_tmf_name=dest_handy_tmf.name if dest_handy_tmf else "",
        individual_3mf_count=len(copied_solo_3mfs),
    )
    listing_path = mw_dir / "MODEL_LISTING.md"
    listing_path.write_text(listing_md, encoding="utf-8")

    now_iso = datetime.datetime.now().isoformat(timespec="seconds")
    source_meta = {
        "mw_id": target_mw_id,
        "folder_name": folder_name,
        "kit_id": kid,
        "series": kit["series"],
        "slug": kit["slug"],
        "round": kit["round"],
        "pro_score": kit["pro_score"],
        "source_round_dir": str(round_dir),
        "source_3mf": str(src_tmf) if (src_tmf and src_tmf.is_file()) else "auto_packed",
        "printed_verified": is_printed,
        "promoted_at": now_iso,
        "parts": part_metrics,
    }
    (mw_dir / "TERRAIN_SOURCE.json").write_text(json.dumps(source_meta, indent=2), encoding="utf-8")

    # 5. Refresh Grim Dark vault ledger (`terrain_vault_index.json` + `TERRAIN_VAULT_STATUS.md`)
    idx_path, status_md_path = write_terrain_vault_status(droot)

    # 6. Run studio-wide `cd3d sync` so catalog_master.json, tracker & Pi 5 pick up MW_5XX immediately
    sync_res: Optional[Dict[str, Any]] = None
    if run_sync:
        from cosplaydad.catalog.exporters import sync_all

        sync_res = sync_all(drive_root=None if drive_root is None else droot)

    return {
        "mw_id": target_mw_id,
        "folder_name": folder_name,
        "mw_dir": str(mw_dir),
        "kit_id": kid,
        "title": title,
        "stls": [p.name for p in copied_stls],
        "tmf": str(dest_tmf),
        "plate_audit_3d_jpg": str(dest_audit_jpg) if dest_audit_jpg.is_file() else "",
        "cad_previews": copied_previews,
        "real_photos_dir": str(photos_dir),
        "listing_md": str(listing_path),
        "vault_index": str(idx_path),
        "vault_status_md": str(status_md_path),
        "est_total_pla_g": round(sum(float(p["est_pla_g"]) for p in part_metrics), 1),
        "sync": sync_res,
    }


def _set_vault_status(kit_id: str, new_status: str, drive_root: Optional[Path] = None) -> Dict[str, Any]:
    droot = Path(drive_root) if drive_root else find_drive_root()
    data = scan_terrain_vault(droot)
    kid = kit_id.strip().upper()
    found = False
    for k in data["kits"]:
        if k["id"].upper() == kid:
            if k["status"] == "PROMOTED":
                raise RuntimeError(f"{kid} is already PROMOTED as {k['mw_id']} — status cannot be overwritten.")
            k["status"] = new_status
            found = True
            break
    if not found:
        raise KeyError(f"Kit {kid!r} not found in Grim Dark vault.")
    # 5. IronBastion Tournament Sector Suite (`IB02`, `IB03`, `IB04`, `IB08`–`IB13`)
    ib_root = gd / "20_IronBastion_Tournament_Sector_Suite"
    if ib_root.is_dir():
        ib_m3f_dir = ib_root / "05_Print_Ready_3MFs"
        ib_gal_dirs = [
            droot / "04_MakerWorld_Models" / "_Collections_And_QA" / "IronBastion_MW510_Preview_Gallery",
            droot / "04_MakerWorld_Models" / "MW_510_IronBastion_Tournament_Sector_Suite" / "00_PREVIEW_GALLERY",
            ib_root / "00_PREVIEW_GALLERY",
        ]
        ib_candidates: List[Path] = []
        for sub_name in ("99_Graduated_Lab_Archive", "04_AutoLab_Builds"):
            sub_p = ib_root / sub_name
            if sub_p.is_dir():
                ib_candidates.extend(sorted(p for p in sub_p.glob("IB*_*") if p.is_dir()))
        seen_ib: set[str] = set()
        for kdir in ib_candidates:
            m_ib = re.match(r"^(IB\d{2})_(.+)$", kdir.name, re.IGNORECASE)
            if not m_ib:
                continue
            ibid = m_ib.group(1).upper()
            if ibid in seen_ib:
                continue
            seen_ib.add(ibid)
            slug = m_ib.group(2)
            curated = CURATED_KIT_METADATA.get(ibid, {})
            # Pick curated champion cycle directory (or highest IBXX_cN directory)
            c_pref = curated.get("champion_cycle")
            cdir: Optional[Path] = None
            if c_pref and (kdir / f"{ibid}_{c_pref}").is_dir():
                cdir = kdir / f"{ibid}_{c_pref}"
            else:
                best_c = -1
                for ch in kdir.iterdir():
                    mc = re.match(rf"^{re.escape(ibid)}_c(\d+)$", ch.name, re.IGNORECASE)
                    if ch.is_dir() and mc and int(mc.group(1)) > best_c:
                        best_c = int(mc.group(1))
                        cdir = ch
            if cdir is None:
                continue
            part_stls = sorted(
                p for p in cdir.glob("*.stl")
                if "assembled" not in p.name.lower() and "showcase" not in p.name.lower() and not p.name.startswith("_")
            )
            if not part_stls:
                continue
            summ_files = sorted(cdir.glob("*_summary.json"))
            summ = _safe_load_json(summ_files[0]) if summ_files else {}
            m3f_matches = sorted(ib_m3f_dir.glob(f"{ibid}_*.3mf")) if ib_m3f_dir.is_dir() else []
            tmf_path = str(m3f_matches[0]) if m3f_matches else ""
            audit_3d = str(m3f_matches[0]).replace(".3mf", "_PlateAudit_3D.jpg") if m3f_matches else ""
            if audit_3d and not Path(audit_3d).is_file():
                audit_3d = ""

            # Collect clean assembled/macro CAD previews (NEVER build-plate heatmaps or raw A/B sheets!)
            extra_prevs: List[str] = []
            for p_sh in sorted(cdir.glob("*Assembled*Showcase*.stl")):
                extra_prevs.append(str(p_sh))
            for gdir in ib_gal_dirs:
                if gdir.is_dir():
                    found_g = sorted(gdir.glob(f"{ibid}_0[123]_*.jpg"))
                    if found_g:
                        extra_prevs.extend(str(p) for p in found_g)
                        break
            if not any(p.endswith(".jpg") for p in extra_prevs):
                for p_m in sorted(cdir.glob("*_MACRO_6UP.jpg")):
                    extra_prevs.append(str(p_m))

            rec = {
                "id": ibid,
                "series": "IronBastion_Sector_Suite",
                "slug": slug,
                "title": curated.get("title") or slug.replace("_", " "),
                "genre": "Industrial Foundry" if int(ibid[2:]) >= 9 else "Gothic Industrial",
                "foldable": False,
                "round": cdir.name.split("_")[-1],
                "pro_score": float(curated.get("pro_score") or summ.get("pro_score") or 8.2),
                "bed": "A1 Mini (180mm)" if curated.get("printer_suffix") == "_A1M.3mf" else "Standard (P2S 256mm)",
                "dims_mm": [],
                "pla_g": float(summ.get("total_pla_g") or summ.get("pla_g") or 0.0),
                "n_parts": len(part_stls),
                "shield_faces": 0,
                "kit_dir": str(kdir),
                "round_dir": str(cdir),
                "part_stl_paths": [str(p) for p in part_stls],
                "standalone_3mf": tmf_path,
                "plate_audit_3d_jpg": audit_3d,
                "extra_cad_previews": extra_prevs,
                "audit_sheet_3x2": "",
            }
            kits.append(_merge_status(ibid, rec))

    by_status: Dict[str, int] = {}
    for k in data["kits"]:
        by_status[k["status"]] = by_status.get(k["status"], 0) + 1
    data["by_status"] = by_status
    write_terrain_vault_status(droot, data)
    return data


def _cli_vault(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="cd3d terrain-vault", description="List and manage Grim Dark Terrain Vault status.")
    ap.add_argument("--queue", metavar="KIT_ID", help="Mark a vault kit as PRINT_QUEUE (next to test-print)")
    ap.add_argument("--unqueue", metavar="KIT_ID", help="Reset a PRINT_QUEUE kit back to VAULT")
    ap.add_argument("--archive", metavar="KIT_ID", help="Mark a vault kit as ARCHIVED")
    ap.add_argument("--json", action="store_true", help="Print JSON output")
    args = ap.parse_args(argv)

    if args.queue:
        data = _set_vault_status(args.queue, "PRINT_QUEUE")
    elif args.unqueue:
        data = _set_vault_status(args.unqueue, "VAULT")
    elif args.archive:
        data = _set_vault_status(args.archive, "ARCHIVED")
    else:
        data = scan_terrain_vault()
        write_terrain_vault_status(vault_data=data)

    if args.json:
        print(json.dumps(data, indent=2))
        return 0

    print("============================================================")
    print(f"  Grim Dark Terrain Vault ({data['total_vault_kits']} kits | Next ID: {data['next_open_mw_id']})")
    print("============================================================")
    for st in ("PROMOTED", "PRINT_QUEUE", "VAULT", "ARCHIVED"):
        cnt = data["by_status"].get(st, 0)
        print(f"  {st:<12}: {cnt:>3}")
    print("\n  Promoted (`04_MakerWorld_Models/MW_500–599`):")
    prom = [k for k in data["kits"] if k["status"] == "PROMOTED"]
    if prom:
        for k in prom:
            print(f"    * {k['mw_id']} <- {k['id']} | {k['title']} ({k['mw_folder']})")
    else:
        print("    (none yet)")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if raw and raw[0] == "vault":
        return _cli_vault(raw[1:])

    ap = argparse.ArgumentParser(
        prog="cd3d terrain-promote",
        description="Promote a Grim Dark vault kit into 04_MakerWorld_Models/MW_5XX_<Clean_Title>/",
    )
    ap.add_argument("kit_id", help="Vault kit ID (e.g. K15, F01, T1)")
    ap.add_argument("--mw-id", default=None, help="Explicit MW_5XX ID (defaults to next open MW_500..MW_599)")
    ap.add_argument("--title", default=None, help="Override MakerWorld title (<=50 chars, IP-clean)")
    ap.add_argument("--printed", action="store_true", help="Mark physical test print as verified clean")
    ap.add_argument("--overwrite", action="store_true", help="Refresh an already-promoted MW_5XX folder")
    ap.add_argument("--no-sync", action="store_true", help="Skip running cd3d sync afterwards")
    ap.add_argument("--json", action="store_true", help="Emit JSON result")
    args = ap.parse_args(raw)

    res = promote_terrain_kit(
        args.kit_id,
        mw_id=args.mw_id,
        title_override=args.title,
        printed_verified=True if args.printed else None,
        run_sync=not args.no_sync,
        overwrite=args.overwrite,
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print("============================================================")
        print(f"  PROMOTED {res['kit_id']} -> {res['mw_id']} ({res['folder_name']})")
        print("============================================================")
        print(f"  Folder   : {res['mw_dir']}")
        print(f"  Title    : {res['title']} ({len(res['title'])}/50 chars)")
        print(f"  STLs     : {', '.join(res['stls'])}")
        print(f"  3MF      : {Path(res['tmf']).name}")
        print(f"  Est. PLA : ~{res['est_total_pla_g']:.1f} g")
        print(f"  Previews : {len(res['cad_previews'])} CAD sheets in 08_CAD_Previews/")
        print(f"  Photos   : {res['real_photos_dir']} (ready for 4-5 real print photos)")
        print(f"  Vault MD : {res['vault_status_md']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
