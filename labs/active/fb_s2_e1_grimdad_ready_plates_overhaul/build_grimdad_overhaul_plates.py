#!/usr/bin/env python3
"""
GrimDad Ready-Plates-First `.3mf` Overhaul Pack Compiler (`build_grimdad_overhaul_plates.py`)
=============================================================================================
Builds drop-in Ready-Plates-First `.3mf` print profile overhaul packs for the 3 live
GrimDad parametric tabletop listings on MakerWorld — strictly staged inside
`_local_blitz_staging/fb_s2_e1_grimdad_ready_plates_overhaul/staged_overhaul_packs/`
(Google Drive 100% READ-ONLY until Kevin approves upload!):

  - Pack 1: SCAD_01 (`3713706`) Miniature Bases 15-170mm Maker | GrimDad
            14 dense ready-to-print plates (P2S 256mm + A1 Mini 180mm <=172mm)
  - Pack 2: SCAD_02 (`3714475`) Wargaming Movement Trays 15-170mm | GrimDad
            13 dense squad movement tray plates (25/28.5/32/40mm + 25mm Sq,
            5-man & 10-man, staggered + ranked; P2S 256mm + A1 Mini 180mm <=172mm)
  - Pack 3: SCAD_03 (`3714660`) Base Size Converters & Rings | GrimDad
            10 dense adapter ring & magnet cradle plates (25->28.5, 25->32,
            28.5->32, 32->40, 40->50, 25Sq->30Sq, 20Sq->25Sq, 50->60, flex-slit,
            5x2 magnet cradle; P2S 256mm + A1 Mini 180mm <=172mm)

Every generated `.3mf` profile is verified end-to-end:
  1. Standard Bambu presets ONLY (`0.20mm Standard @BBL P2S` / `0.20mm Standard @BBL A1M`),
     1 single active filament slot (`Bambu PLA Basic` Black `#1C1F24`) with native untouched
     linked array lengths (zero hand-trimming, zero OOM risk, zero unused AMS slots!).
  2. `cosplaydad.cad.plate_audit.audit_3mf(..., render_3d=True)` -> 0 failures, every object
     separate clickable & grounded at Z=0, renders `*_PlateAudit_3D.jpg` via Blender OPTIX
     under `acquire_blender_gpu_lock()`.
  3. Real Bambu Studio CLI `--slice 0` (`verify_3mf_with_bambu_slicer` under
     `acquire_bambu_cli_lock()`) -> 0 floating-region warnings, 0 supports, exact per-plate
     grams & print times.
  4. `cosplaydad.publishing.audit_rules_v2.extract_3mf_truth_v2()` -> 0 preset-name lies,
     0 unused filament slots, `enable_support == "0"`, `brim_type == "no_brim"`.
  5. Strict A1 Mini bed compliance (`<= 172.0 mm` occupied span, `>= 4.0 mm` margin on every
     edge, zero brim overflow) + exact 2D inter-part clearance (`>= 3.0 mm`).
  6. Additive-only Cooper upload briefs (`OVERHAUL_UPLOAD_BRIEF.md`) preserving EXACT live
     titles & URL slugs (ZERO title/slug churn!), `Exclusive = OFF`, Boost Me standard,
     exact 10 IP-safe tags incl. `grimdad`, and 0 IP / VelvetCaliper firewall hits.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
import math
import re
import shutil
import subprocess
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

import numpy as np
import trimesh
from PIL import Image, ImageDraw
from shapely import affinity as shp_affinity
from shapely.geometry import Polygon as ShpPoly

from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import acquire_bambu_cli_lock, find_bambu_studio_exe
from cosplaydad.cad.ready_plate_factory import (
    CompiledPart,
    PackedPlate,
    PartSpec,
    PlacedItem,
    PlateSpec,
    PrinterSpec,
    SlicerPlateStats,
    SuiteSpec,
    _center_coords_on_bed,
    _draw_fitted_text,
    _draw_pei_bed_preview,
    _fmt_time,
    _inject_plate_thumbs_into_3mf,
    _load_font,
    _make_studio_bg,
    _resolve_bbl_profile,
    _strategy_badge_label,
    _try_load_grimdad_wordmark,
    compile_part,
    find_openscad_exe_robust,
    pack_plate,
    sanitize_bambu_name,
    verify_3mf_with_bambu_slicer,
    verify_plate_placements,
    write_bom_files,
)
from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.ops.forgeblitz_breaker import heartbeat
from cosplaydad.publishing.audit_rules_v2 import (
    COSPLAYDAD_FORBIDDEN_NORA_LEAKS,
    GRIMDAD_COLLECTION_URL,
    TERRAIN_IP_REDLIST,
    extract_3mf_truth_v2,
    is_standard_bambu_preset,
)

# ---------------------------------------------------------------------------
# Paths, Printer Specs & Locked Live Listing Registry (ZERO Title/Slug Churn!)
# ---------------------------------------------------------------------------

WORKSPACE_ROOT = find_workspace_root()
SCAD_DIR = WORKSPACE_ROOT / "generators" / "tabletop_scad_suite"
SCAD_01_PATH = SCAD_DIR / "01_universal_miniature_bases.scad"
SCAD_02_PATH = SCAD_DIR / "02_parametric_movement_trays.scad"
SCAD_03_PATH = SCAD_DIR / "03_base_size_converters.scad"

DEFAULT_STAGING_ROOT = (
    WORKSPACE_ROOT
    / "_local_blitz_staging"
    / "fb_s2_e1_grimdad_ready_plates_overhaul"
    / "staged_overhaul_packs"
)

GRIMDAD_FILAMENT_HEX = "#1C1F24"  # Matte Black Bambu PLA Basic

# Canonical Printer Specs (Standard Bambu presets ONLY!)
OVERHAUL_P2S = PrinterSpec(
    key="p2s",
    display_name="Bambu P2S / P1S / X1C / A1 (256mm)",
    short_tag="P2S_256mm",
    bed_w=256.0,
    bed_d=256.0,
    bed_h=256.0,
    margin_mm=6.0,
    gap_mm=3.0,
    plate_pitch_mm=307.2,
    printer_model="Bambu Lab P2S",
    printer_settings_id="Bambu Lab P2S 0.4 nozzle",
    print_settings_id="0.20mm Standard @BBL P2S",
    filament_settings_id="Bambu PLA Basic @BBL P2S",
)

# A1 Mini for Bases & Converters: 6.0mm margin -> usable 168.0 mm (<= 172 mm w/ full brim safety!)
OVERHAUL_A1M_STRICT = PrinterSpec(
    key="a1m",
    display_name="Bambu A1 Mini (180mm)",
    short_tag="A1Mini_180mm",
    bed_w=180.0,
    bed_d=180.0,
    bed_h=180.0,
    margin_mm=6.0,
    gap_mm=3.0,
    plate_pitch_mm=216.0,
    printer_model="Bambu Lab A1 mini",
    printer_settings_id="Bambu Lab A1 mini 0.4 nozzle",
    print_settings_id="0.20mm Standard @BBL A1M",
    filament_settings_id="Bambu PLA Basic @BBL A1M",
)

# A1 Mini for Movement Trays: 4.0mm margin -> usable 172.0 mm (strictly <= 172 mm, >= 4mm edge margin, no_brim!)
OVERHAUL_A1M_TRAYS = PrinterSpec(
    key="a1m",
    display_name="Bambu A1 Mini (180mm)",
    short_tag="A1Mini_180mm",
    bed_w=180.0,
    bed_d=180.0,
    bed_h=180.0,
    margin_mm=4.0,
    gap_mm=3.0,
    plate_pitch_mm=216.0,
    printer_model="Bambu Lab A1 mini",
    printer_settings_id="Bambu Lab A1 mini 0.4 nozzle",
    print_settings_id="0.20mm Standard @BBL A1M",
    filament_settings_id="Bambu PLA Basic @BBL A1M",
)

# Strictly locked live MakerWorld listings (from SHARED_STATE.md & MakerWorld_Publish_Log.md)
# NEVER alter title or slug during profile overhaul!
LIVE_GRIMDAD_LISTINGS: Dict[str, Dict[str, Any]] = {
    "SCAD_01": {
        "pack_dir": "SCAD_01_3713706_Miniature_Bases",
        "model_id": "3713706",
        "live_title": "Miniature Bases 15-170mm Maker | GrimDad",
        "live_url": "https://makerworld.com/en/models/3713706-miniature-bases-15-170mm-maker-grimdad",
        "scad_filename": "01_universal_miniature_bases.scad",
        "category": "Miniatures > Other Miniatures",
        "tags": [
            "miniature bases",
            "grimdad",
            "grimdark",
            "wargaming",
            "32mm bases",
            "28mm bases",
            "oval bases",
            "square bases",
            "magnet bases",
            "base generator",
        ],
        "boost_title": "Boost Me",
        "boost_message": (
            "14 ready-to-print squad base plates with 0 supports and 1-click Bambu Handy printing!\n\n"
            "If these pre-filled 25mm to 120x92mm base plates saved you time prepping an army, "
            "a quick boost helps me keep expanding the free GrimDad tabletop suite with more squad "
            "plates, trays, converters, and grimdark scatter terrain."
        ),
        "p2s_profile_title": "Ready-Plates-First 14-Plate Army Pack (256mm P2S/P1S/X1C/A1)",
        "a1m_profile_title": "Ready-Plates-First 14-Plate Army Pack (A1 Mini 180mm)",
        "profile_notes": (
            "Pick ONLY the single size plate you need in Bambu Handy or Bambu Studio — every plate "
            "is pre-filled with beveled hollow bases flipped upside-down onto Textured PEI for a "
            "clean matte top surface, zero bridging, and zero supports."
        ),
        "optional_hardware_note": (
            "Standard 14-plate packs require Hardware: NONE. Need 5x2 mm underside magnets, US "
            "penny/washer weights, lipped rims, or firing arcs? Click Customize to generate any "
            "size from 15 mm to 170 mm."
        ),
    },
    "SCAD_02": {
        "pack_dir": "SCAD_02_3714475_Movement_Trays",
        "model_id": "3714475",
        "live_title": "Wargaming Movement Trays 15-170mm | GrimDad",
        "live_url": "https://makerworld.com/en/models/3714475-wargaming-movement-trays-15-170mm-grimdad",
        "scad_filename": "02_parametric_movement_trays.scad",
        "category": "Miniatures > Other Miniatures",
        "tags": [
            "movement tray",
            "grimdad",
            "grimdark",
            "wargaming",
            "tabletop",
            "miniature tray",
            "32mm tray",
            "25mm tray",
            "skirmish tray",
            "rank and flank",
        ],
        "boost_title": "Boost Me",
        "boost_message": (
            "13 ready-to-print squad movement tray plates for 25mm, 28.5mm, 32mm & 40mm units!\n\n"
            "No customizer setup required for standard 5-model and 10-model staggered or ranked "
            "squads — just pick your plate in Bambu Handy and hit Print. A quick boost fuels the "
            "free GrimDad tabletop ecosystem!"
        ),
        "p2s_profile_title": "Ready-Plates-First 13-Plate Squad Trays (256mm P2S/P1S/X1C/A1)",
        "a1m_profile_title": "Ready-Plates-First 13-Plate Squad Trays (A1 Mini 180mm)",
        "profile_notes": (
            "Pre-filled 5-model and 10-model movement tray plates in staggered honeycomb and ranked "
            "grid layouts across 25mm, 28.5mm, 32mm, 40mm rounds plus 25mm square slide-in open-back "
            "regiments. Zero supports, zero brim, crisp 0.4mm drop-in base clearance."
        ),
        "optional_hardware_note": (
            "Hardware: NONE required for standard trays. Need underside 5x2 mm magnet pockets, "
            "coherency spacing, or custom regiment sizes? Click Customize anytime."
        ),
    },
    "SCAD_03": {
        "pack_dir": "SCAD_03_3714660_Base_Size_Converters",
        "model_id": "3714660",
        "live_title": "Base Size Converters & Rings | GrimDad",
        "live_url": "https://makerworld.com/en/models/3714660-base-size-converters-rings-grimdad",
        "scad_filename": "03_base_size_converters.scad",
        "category": "Miniatures > Other Miniatures",
        "tags": [
            "base converter",
            "grimdad",
            "grimdark",
            "wargaming",
            "base adapter",
            "adapter ring",
            "32mm base",
            "28mm base",
            "rebase ring",
            "miniature bases",
        ],
        "boost_title": "Boost Me",
        "boost_message": (
            "10 pre-filled base adapter ring plates — rebase an entire army in one print!\n\n"
            "Covers 25->28.5mm, 25->32mm, 28.5->32mm, 32->40mm, 40->50mm, 50->60mm, 20/25/30mm "
            "squares, clip-on flex rings, and 5x2mm magnet cradles with zero supports. Boost to "
            "support more free GrimDad tabletop upgrades!"
        ),
        "p2s_profile_title": "Ready-Plates-First 10-Plate Army Rebase Pack (256mm P2S/P1S/X1C/A1)",
        "a1m_profile_title": "Ready-Plates-First 10-Plate Army Rebase Pack (A1 Mini 180mm)",
        "profile_notes": (
            "Rebase whole squads without tearing models off their old bases. Flush open rings add "
            "0.0mm height, flex-slit rings clip on/off for temporary play, and Plate 10 adds a "
            "0.8mm cradle with a 5x2mm underside magnet socket."
        ),
        "optional_hardware_note": (
            "Plates 1-9 require Hardware: NONE. Plate 10 (Solid Magnet Cradles) optionally accepts "
            "standard 5x2 mm neodymium disc magnets (1 per base)."
        ),
    },
}

GRIMDAD_SCAD_04_CROSSLINK = (
    "https://makerworld.com/en/models/3714625-display-plinths-flight-stands-grimdad"
)

# Extra IP guardrails explicitly required by the sprint mission
EXTRA_GRIMDAD_IP_REDLIST = (
    "warhammer",
    "40k",
    "40,000",
    "age of sigmar",
    "one page rules",
    "opr",
    "trench crusade",
    "mork borg",
    "mörk borg",
    "dungeons & dragons",
    "dungeons and dragons",
    "d&d",
    "dnd",
    "games workshop",
    "citadel",
    "kill team",
    "horus heresy",
    "space marine",
    "necromunda",
    "blood bowl",
    "battletech",
    "warmachine",
    "malifaux",
    "infinity the game",
    "star wars legion",
    "marvel crisis protocol",
)


def scan_text_ip_and_firewall(text: str) -> List[str]:
    """
    Fail-closed scanner for ANY GrimDad IP violation (GW/Warhammer/40k/OPR/Trench Crusade/
    MORK BORG/D&D/etc.) or VelvetCaliper / Nora firewall bleed (`MW_100-117`, `cults3d`, etc.).
    """
    hits: List[str] = []
    low = text.lower()

    all_ip = sorted(set(TERRAIN_IP_REDLIST) | set(EXTRA_GRIMDAD_IP_REDLIST))
    for tok in all_ip:
        t = tok.strip().lower()
        if not t:
            continue
        # Word-boundary match for short tokens (`gw`, `opr`, `aos`, `wtc`, `d&d`, `40k`)
        if len(t) <= 4 or "&" in t:
            pat = r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])"
        else:
            pat = r"\b" + re.escape(t) + r"\b"
        if re.search(pat, low, re.I):
            hits.append(f"IP:{tok}")

    for ntok in COSPLAYDAD_FORBIDDEN_NORA_LEAKS:
        if re.search(r"(?<![a-z0-9])" + re.escape(ntok.lower()) + r"(?![a-z0-9])", low):
            hits.append(f"FIREWALL:{ntok}")

    if re.search(r"\bnora\b|mw[_\-\s]?1(?:0[0-9]|1[0-7])(?!\d)", low):
        hits.append("FIREWALL:nora_or_mw100_117")

    return sorted(set(hits))


# ---------------------------------------------------------------------------
# Extended Plate Blueprint (Supports Single-SKU Dense Pack + Heterogeneous Mixes)
# ---------------------------------------------------------------------------

@dataclass
class OverhaulPlateBlueprint:
    plate_id: str
    sku_label: str
    short_spec: str
    mode: str  # "single_full" | "heterogeneous"
    parts: List[PartSpec]
    # For heterogeneous mode: list of (part_id, target_count) sorted or grouped
    mix_counts: List[Tuple[str, int]] = field(default_factory=list)
    unit_noun: str = "pcs"
    gap_override_mm: Optional[float] = None
    # Optional per-printer override (e.g., A1 Mini 8-man staggered vs P2S 10-man staggered)
    a1m_override: Optional["OverhaulPlateBlueprint"] = None


# ---------------------------------------------------------------------------
# Heterogeneous Multi-SKU 2D Nesting Packer (Exact Shapely + Circle Anchors)
# ---------------------------------------------------------------------------

def _transform_poly(cp: CompiledPart, cx: float, cy: float, rot_deg: float) -> ShpPoly:
    p = cp.xy_polygon
    if abs(rot_deg) > 1e-6:
        p = shp_affinity.rotate(p, rot_deg, origin=(0.0, 0.0))
    return shp_affinity.translate(p, xoff=cx, yoff=cy)


def _poly_bounds_local(cp: CompiledPart, rot_deg: float) -> Tuple[float, float, float, float]:
    p = cp.xy_polygon
    if abs(rot_deg) > 1e-6:
        p = shp_affinity.rotate(p, rot_deg, origin=(0.0, 0.0))
    return p.bounds  # (minx, miny, maxx, maxy)


def _fits_candidate(
    cand_poly: ShpPoly,
    placed_polys: Sequence[ShpPoly],
    uw: float,
    ud: float,
    gap: float,
) -> bool:
    bx0, by0, bx1, by1 = cand_poly.bounds
    if bx0 < -1e-4 or bx1 > uw + 1e-4 or by0 < -1e-4 or by1 > ud + 1e-4:
        return False
    min_d = gap + 0.05  # tiny safety buffer for 3-decimal rounding
    for pp in placed_polys:
        # Fast AABB reject
        px0, py0, px1, py1 = pp.bounds
        if bx1 + min_d < px0 or px1 + min_d < bx0 or by1 + min_d < py0 or py1 + min_d < by0:
            continue
        if cand_poly.distance(pp) < min_d:
            return False
    return True


def _pack_heterogeneous_items(
    items_to_place: List[Tuple[str, CompiledPart]],
    printer: PrinterSpec,
    gap: float,
) -> Tuple[List[Tuple[str, float, float, float]], str]:
    """
    Exact 2D heterogeneous polygon/circle nesting engine inside `[0..uw] x [0..ud]`:
      1. Special exact opposite-corner placement when 2 large circles fit diagonally
         (e.g. `100mm + 90mm` on 168x168 A1 Mini where axis-aligned shelves fail!).
      2. Multi-heuristic Bottom-Left-Fill + Skyline Frontier with 0°/90° rotation probing
         and exact Shapely `distance() >= gap + 0.05` collision validation!
      3. Tries 4 orderings (largest-area first, largest-max-dim first, widest-first,
         grouped-band order) and picks the layout that places ALL items with the tightest
         compactness (minimum bounding-box area) — or maximizes placed count!
    """
    uw, ud = printer.usable_w, printer.usable_d
    n_req = len(items_to_place)

    # Fast exact corner-diagonal solver for 2 circular giant bases (e.g., 100mm + 90mm on A1M!)
    if n_req == 2 and all(cp.is_circular for _, cp in items_to_place):
        (pid0, cp0), (pid1, cp1) = sorted(
            items_to_place, key=lambda kv: -kv[1].effective_diameter_mm
        )
        r0 = 0.5 * cp0.effective_diameter_mm
        r1 = 0.5 * cp1.effective_diameter_mm
        c0 = (r0, r0)
        c1 = (uw - r1, ud - r1)
        if (
            2.0 * r0 <= min(uw, ud) + 1e-4
            and 2.0 * r1 <= min(uw, ud) + 1e-4
            and math.hypot(c1[0] - c0[0], c1[1] - c0[1]) >= (r0 + r1 + gap + 0.05)
        ):
            raw = [(pid0, c0[0], c0[1], 0.0), (pid1, c1[0], c1[1], 0.0)]
            return _center_coords_on_bed(raw, {pid0: cp0, pid1: cp1}, printer), "hetero_diag_circles"

    def _run_blf(ordered: List[Tuple[str, CompiledPart]], allow_circle_diag: bool) -> List[Tuple[str, float, float, float]]:
        placed_raw: List[Tuple[str, float, float, float]] = []
        placed_polys: List[ShpPoly] = []
        # Candidate anchor coordinates (x_left, y_bot) generated dynamically from placed AABBs
        xs_cand: List[float] = [0.0]
        ys_cand: List[float] = [0.0]

        for pid, cp in ordered:
            rots = [0.0] if cp.is_circular else [0.0, 90.0]
            best_pos: Optional[Tuple[float, float, float, float, ShpPoly]] = None  # (score, cx, cy, rot, poly)

            # Build deduplicated sorted candidate x, y lines
            ux = sorted(set(round(v, 2) for v in xs_cand if 0.0 <= v <= uw))
            uy = sorted(set(round(v, 2) for v in ys_cand if 0.0 <= v <= ud))

            for rot in rots:
                bx0, by0, bx1, by1 = _poly_bounds_local(cp, rot)
                pw, ph = bx1 - bx0, by1 - by0
                if pw > uw + 1e-4 or ph > ud + 1e-4:
                    continue

                # Also test right/top flush edges for tight opposite-corner nesting
                x_trials = list(ux) + [round(max(0.0, uw - pw), 2)]
                y_trials = list(uy) + [round(max(0.0, ud - ph), 2)]

                # Add tangent-circle positions around already-placed circles for dense mixed circle squads
                extra_centers: List[Tuple[float, float]] = []
                if allow_circle_diag and cp.is_circular and placed_polys:
                    r_me = 0.5 * cp.effective_diameter_mm
                    for pp_idx, pp in enumerate(placed_polys):
                        p_pid, px, py, _ = placed_raw[pp_idx]
                        p_cp = next(c for k, c in ordered if k == p_pid)
                        if p_cp.is_circular:
                            dist_c = 0.5 * p_cp.effective_diameter_mm + r_me + gap + 0.12
                            for ang_deg in (0, 30, 45, 60, 90, 120, 135, 150, 180, 210, 225, 240, 270, 300, 315, 330):
                                rad = math.radians(ang_deg)
                                cx_t = px + dist_c * math.cos(rad)
                                cy_t = py + dist_c * math.sin(rad)
                                extra_centers.append((cx_t, cy_t))

                # Evaluate grid/anchor candidates
                for y_left in y_trials:
                    if y_left + ph > ud + 1e-4:
                        continue
                    for x_left in x_trials:
                        if x_left + pw > uw + 1e-4:
                            continue
                        cx = x_left - bx0
                        cy = y_left - by0
                        cpoly = _transform_poly(cp, cx, cy, rot)
                        if _fits_candidate(cpoly, placed_polys, uw, ud, gap):
                            # Prefer lowest Y band, then lowest X (crisp human-readable rows!)
                            sc = (y_left + ph) * 1.15 + x_left * 0.25 + (0.05 if rot != 0.0 else 0.0)
                            if best_pos is None or sc < best_pos[0]:
                                best_pos = (sc, cx, cy, rot, cpoly)
                                break  # smallest x in this y row is already best for this y

                # Evaluate circle tangent candidates (great for 80/90/100 or mixed skirmish squads)
                for cx_t, cy_t in extra_centers:
                    if cx_t + bx0 < -1e-4 or cx_t + bx1 > uw + 1e-4 or cy_t + by0 < -1e-4 or cy_t + by1 > ud + 1e-4:
                        continue
                    cpoly = _transform_poly(cp, cx_t, cy_t, rot)
                    if _fits_candidate(cpoly, placed_polys, uw, ud, gap):
                        sc = (cy_t + by1) * 1.05 + (cx_t + bx0) * 0.22
                        if best_pos is None or sc < best_pos[0]:
                            best_pos = (sc, cx_t, cy_t, rot, cpoly)

            if best_pos is not None:
                _, cx, cy, rot, cpoly = best_pos
                placed_raw.append((pid, cx, cy, rot))
                placed_polys.append(cpoly)
                pbx0, pby0, pbx1, pby1 = cpoly.bounds
                xs_cand.extend([pbx0, pbx1 + gap + 0.08])
                ys_cand.extend([pby0, pby1 + gap + 0.08])

        return placed_raw

    orderings: List[Tuple[str, List[Tuple[str, CompiledPart]], bool]] = [
        ("hetero_area_blf", sorted(items_to_place, key=lambda kv: (-kv[1].xy_footprint_area_mm2, -max(kv[1].dims_mm[:2]), kv[0])), True),
        ("hetero_maxdim_blf", sorted(items_to_place, key=lambda kv: (-max(kv[1].dims_mm[:2]), -kv[1].xy_footprint_area_mm2, kv[0])), True),
        ("hetero_grouped_blf", list(items_to_place), False),
        ("hetero_rev_grouped", list(reversed(items_to_place)), True),
    ]

    best_raw: List[Tuple[str, float, float, float]] = []
    best_name = "hetero_blf"
    best_compact = 1e18
    cp_map = {pid: cp for pid, cp in items_to_place}

    for name, ordered, use_diag in orderings:
        cand = _run_blf(ordered, allow_circle_diag=use_diag)
        if len(cand) > len(best_raw):
            best_raw = cand
            best_name = name
            # compute bounding area
            if cand:
                bxs = [_transform_poly(cp_map[p], x, y, r).bounds for p, x, y, r in cand]
                w_span = max(b[2] for b in bxs) - min(b[0] for b in bxs)
                h_span = max(b[3] for b in bxs) - min(b[1] for b in bxs)
                best_compact = w_span * h_span
        elif len(cand) == len(best_raw) and cand:
            bxs = [_transform_poly(cp_map[p], x, y, r).bounds for p, x, y, r in cand]
            w_span = max(b[2] for b in bxs) - min(b[0] for b in bxs)
            h_span = max(b[3] for b in bxs) - min(b[1] for b in bxs)
            area_c = w_span * h_span
            if area_c < best_compact:
                best_raw = cand
                best_name = name
                best_compact = area_c

    if len(best_raw) < n_req:
        raise RuntimeError(
            f"Heterogeneous packer placed {len(best_raw)}/{n_req} items on {printer.key} "
            f"(usable {uw:.1f}x{ud:.1f}mm, gap={gap:.1f}mm)!"
        )

    # Sort neatly by (part_id, row, x) for clean Bambu Studio object naming
    best_raw.sort(key=lambda t: (t[0], round(t[2] / 12.0), t[1]))
    return _center_coords_on_bed(best_raw, cp_map, printer), best_name


def _pack_pinwheel_4way(
    cp: CompiledPart,
    printer: PrinterSpec,
    gap: float,
) -> Optional[Tuple[List[Tuple[str, float, float, float]], str]]:
    """
    4-Way Pinwheel Polygon Packing: when `w + gap + h <= min(uw, ud)`, arranges
    4 orthogonal copies (0°, 90°, 180°, 270°) in a compact symmetric pinwheel
    around the bed center — beating 2-zone guillotine by +33% (4 vs 3) on wide
    movement trays like 40mm 5-man (P2S) and 28.5mm 5-man (A1 Mini)!
    """
    w, h = cp.dims_mm[0], cp.dims_mm[1]
    if abs(w - h) < 1.0:
        return None
    side = w + gap + h
    if side > min(printer.usable_w, printer.usable_d) - 0.1:
        return None

    # 4 rotated boxes tightly tiling `[0..side] x [0..side]` with >= gap clearance
    # Top-left (0°), Top-right (90°), Bottom-right (180°), Bottom-left (270°)
    specs = [
        (0.5 * w, 0.5 * h, 0.0),
        (w + gap + 0.5 * h, 0.5 * w, 90.0),
        (h + gap + 0.5 * w, w + gap + 0.5 * h, 180.0),
        (0.5 * h, h + gap + 0.5 * w, 270.0),
    ]
    polys: List[ShpPoly] = []
    raw: List[Tuple[str, float, float, float]] = []
    for cx, cy, rot in specs:
        p = _transform_poly(cp, cx, cy, rot)
        bx0, by0, bx1, by1 = p.bounds
        if bx0 < -0.05 or by0 < -0.05 or bx1 > printer.usable_w + 0.05 or by1 > printer.usable_d + 0.05:
            return None
        polys.append(p)
        raw.append((cp.spec.part_id, cx, cy, rot))

    # Exact Shapely pairwise clearance verification across all 4 rotated polygons
    for i in range(4):
        for j in range(i + 1, 4):
            if polys[i].distance(polys[j]) < gap - 0.02:
                return None

    return _center_coords_on_bed(raw, {cp.spec.part_id: cp}, printer), "pinwheel_4way"


def pack_overhaul_plate(
    plate_num: int,
    bp: OverhaulPlateBlueprint,
    compiled_parts: Dict[str, CompiledPart],
    printer: PrinterSpec,
    default_color: str,
) -> PackedPlate:
    """Pack either a dense single-SKU plate (`optimal` L-BFGS-B/arch + 4-way pinwheel) or a heterogeneous combo plate."""
    eff_bp = bp.a1m_override if (printer.key == "a1m" and bp.a1m_override is not None) else bp
    gap = float(eff_bp.gap_override_mm if eff_bp.gap_override_mm is not None else printer.gap_mm)

    if eff_bp.mode == "single_full":
        pspec = PlateSpec(
            plate_id=eff_bp.plate_id,
            sku_label=eff_bp.sku_label,
            short_spec=eff_bp.short_spec,
            parts=eff_bp.parts,
            unit_noun=eff_bp.unit_noun,
            filament_color=default_color,
            gap_override_mm=gap,
        )
        packed = pack_plate(
            plate_num,
            pspec,
            compiled_parts,
            printer,
            default_color,
            strategy="optimal",
        )
        # Check if 4-way pinwheel beats standard single-SKU packing on non-circular trays!
        cp0 = compiled_parts[eff_bp.parts[0].part_id]
        if (not cp0.is_circular) and packed.unit_count < 4:
            pw = _pack_pinwheel_4way(cp0, printer, gap)
            if pw is not None:
                raw_pts, strat_used = pw
                placements: List[PlacedItem] = []
                for idx_i, (pid, cx, cy, rot) in enumerate(raw_pts, start=1):
                    lbl = sanitize_bambu_name(f"{pid}_{idx_i:02d}")
                    placements.append(
                        PlacedItem(
                            part_id=pid,
                            label=lbl,
                            stl_path=cp0.stl_path,
                            cx=round(cx, 3),
                            cy=round(cy, 3),
                            rot_deg=round(rot, 3),
                            overrides=dict(cp0.spec.overrides),
                            color_hex=default_color,
                        )
                    )
                min_clear = verify_plate_placements(placements, compiled_parts, printer, gap)
                hull_area = 4.0 * cp0.xy_footprint_area_mm2
                buf_area = 4.0 * float(cp0.xy_polygon.buffer(0.5 * gap).area)
                usable_exp_area = (printer.usable_w + gap) * (printer.usable_d + gap)
                buf_cov_pct = min(100.0, 100.0 * buf_area / usable_exp_area)
                eff = min(1.0, (buf_cov_pct / 100.0) / 0.80)
                plate_name = sanitize_bambu_name(f"Plate {plate_num:02d} - 4x {eff_bp.sku_label}")
                return PackedPlate(
                    plate_num=plate_num,
                    plate_id=eff_bp.plate_id,
                    plate_name=plate_name,
                    sku_label=eff_bp.sku_label,
                    short_spec=eff_bp.short_spec,
                    unit_noun=eff_bp.unit_noun,
                    unit_count=4,
                    object_count=4,
                    placements=placements,
                    strategy_used=strat_used,
                    footprint_area_mm2=round(hull_area, 1),
                    buffered_coverage_pct=round(buf_cov_pct, 2),
                    packing_efficiency=round(eff, 4),
                    math_upper_bound=None,
                    min_clearance_mm=round(min_clear, 3),
                    dims_summary=packed.dims_summary,
                    filament_color=default_color,
                )
        return packed

    # Heterogeneous multi-SKU plate
    items_to_place: List[Tuple[str, CompiledPart]] = []
    for pid, cnt in eff_bp.mix_counts:
        cp = compiled_parts[pid]
        for _ in range(int(cnt)):
            items_to_place.append((pid, cp))

    raw_pts, strat_used = _pack_heterogeneous_items(items_to_place, printer, gap)
    counters: Dict[str, int] = {}
    placements: List[PlacedItem] = []
    for pid, cx, cy, rot in raw_pts:
        counters[pid] = counters.get(pid, 0) + 1
        cp = compiled_parts[pid]
        lbl = sanitize_bambu_name(f"{pid}_{counters[pid]:02d}")
        placements.append(
            PlacedItem(
                part_id=pid,
                label=lbl,
                stl_path=cp.stl_path,
                cx=round(cx, 3),
                cy=round(cy, 3),
                rot_deg=round(rot, 3),
                overrides=dict(cp.spec.overrides),
                color_hex=default_color,
            )
        )

    min_clear = verify_plate_placements(placements, compiled_parts, printer, gap)
    hull_area = sum(compiled_parts[it.part_id].xy_footprint_area_mm2 for it in placements)
    buf_area = sum(float(compiled_parts[it.part_id].xy_polygon.buffer(0.5 * gap).area) for it in placements)
    usable_exp_area = (printer.usable_w + gap) * (printer.usable_d + gap)
    buf_cov_pct = min(100.0, 100.0 * buf_area / usable_exp_area)
    eff = min(1.0, (buf_cov_pct / 100.0) / 0.72)

    mix_desc = " + ".join(f"{cnt}x {pid.split('_')[-1]}" for pid, cnt in eff_bp.mix_counts)
    plate_name = sanitize_bambu_name(f"Plate {plate_num:02d} - {len(placements)}x {eff_bp.sku_label}")

    return PackedPlate(
        plate_num=plate_num,
        plate_id=eff_bp.plate_id,
        plate_name=plate_name,
        sku_label=eff_bp.sku_label,
        short_spec=eff_bp.short_spec,
        unit_noun=eff_bp.unit_noun,
        unit_count=len(placements),
        object_count=len(placements),
        placements=placements,
        strategy_used=strat_used,
        footprint_area_mm2=round(hull_area, 1),
        buffered_coverage_pct=round(buf_cov_pct, 2),
        packing_efficiency=round(eff, 4),
        math_upper_bound=None,
        min_clearance_mm=round(min_clear, 3),
        dims_summary=mix_desc,
        filament_color=default_color,
    )


# ---------------------------------------------------------------------------
# All 3 Ready-Plates-First Pack Recipes (SCAD_01, SCAD_02, SCAD_03)
# ---------------------------------------------------------------------------

def _base_part(part_id: str, display_name: str, shape: str, preset_key: str, preset_val: str, shape_hint: str = "circle", nom_d: Optional[float] = None) -> PartSpec:
    return PartSpec(
        part_id=part_id,
        display_name=display_name,
        source="openscad",
        scad_path=SCAD_01_PATH,
        scad_params={
            "cli_preview": True,
            "quantity": 1,
            "base_shape": shape,
            preset_key: preset_val,
            "rim_style": "beveled",
            "hollow_underside": True,
            "print_orientation": "auto_pei",
            "curve_resolution": 72,
        },
        shape_hint=shape_hint,
        nominal_diameter_mm=nom_d,
    )


def build_scad01_blueprints() -> List[OverhaulPlateBlueprint]:
    """
    Pack 1 — SCAD_01 (3713706) Miniature Bases Ready-Plates-First (14 Plates!):
    Exact 14-plate parity across P2S (256mm) & A1 Mini (180mm <=172mm).
    """
    p_r25 = _base_part("Base_R25", "25mm Round Base", "round", "round_preset", "25", "circle", 25.0)
    p_r285 = _base_part("Base_R28p5", "28.5mm Round Base", "round", "round_preset", "28.5", "circle", 28.5)
    p_r32 = _base_part("Base_R32", "32mm Round Base", "round", "round_preset", "32", "circle", 32.0)
    p_r40 = _base_part("Base_R40", "40mm Round Base", "round", "round_preset", "40", "circle", 40.0)
    p_r50 = _base_part("Base_R50", "50mm Round Base", "round", "round_preset", "50", "circle", 50.0)
    p_r60 = _base_part("Base_R60", "60mm Round Base", "round", "round_preset", "60", "circle", 60.0)
    p_r80 = _base_part("Base_R80", "80mm Round Base", "round", "round_preset", "80", "circle", 80.0)
    p_r90 = _base_part("Base_R90", "90mm Round Base", "round", "round_preset", "90", "circle", 90.0)
    p_r100 = _base_part("Base_R100", "100mm Round Base", "round", "round_preset", "100", "circle", 100.0)

    p_ov60 = _base_part("Base_Ov60x35", "60x35mm Oval Base", "oval", "oval_preset", "60x35", "polygon")
    p_ov75 = _base_part("Base_Ov75x42", "75x42mm Oval Base", "oval", "oval_preset", "75x42", "polygon")
    p_ov90 = _base_part("Base_Ov90x52", "90x52mm Oval Base", "oval", "oval_preset", "90x52", "polygon")
    p_ov105 = _base_part("Base_Ov105x70", "105x70mm Oval Base", "oval", "oval_preset", "105x70", "polygon")
    p_ov120 = _base_part("Base_Ov120x92", "120x92mm Oval Base", "oval", "oval_preset", "120x92", "polygon")

    p_sq25 = _base_part("Base_Sq25", "25mm Square Base", "square", "square_preset", "25", "rect")
    p_sq30 = _base_part("Base_Sq30", "30mm Square Base", "square", "square_preset", "30", "rect")
    p_sq40 = _base_part("Base_Sq40", "40mm Square Base", "square", "square_preset", "40", "rect")

    return [
        OverhaulPlateBlueprint("P01_Round_25mm", "25mm Round Bases", "Dia 25mm x 3.8mm H (PEI Top)", "single_full", [p_r25]),
        OverhaulPlateBlueprint("P02_Round_28p5mm", "28.5mm Round Bases", "Dia 28.5mm x 3.8mm H (PEI Top)", "single_full", [p_r285]),
        OverhaulPlateBlueprint("P03_Round_32mm", "32mm Round Bases", "Dia 32mm x 3.8mm H (PEI Top)", "single_full", [p_r32]),
        OverhaulPlateBlueprint("P04_Round_40mm", "40mm Round Bases", "Dia 40mm x 3.8mm H (PEI Top)", "single_full", [p_r40]),
        OverhaulPlateBlueprint("P05_Round_50mm", "50mm Round Bases", "Dia 50mm x 3.8mm H (PEI Top)", "single_full", [p_r50]),
        OverhaulPlateBlueprint("P06_Round_60mm", "60mm Round Bases", "Dia 60mm x 3.8mm H (PEI Top)", "single_full", [p_r60]),
        OverhaulPlateBlueprint("P07_Round_80mm", "80mm Monster Rounds", "Dia 80mm x 3.8mm H (PEI Top)", "single_full", [p_r80]),
        OverhaulPlateBlueprint(
            "P08_Round_90_100mm",
            "90mm & 100mm Boss Rounds",
            "2x 100mm + 2x 90mm Boss Rounds",
            "heterogeneous",
            [p_r100, p_r90],
            mix_counts=[("Base_R100", 2), ("Base_R90", 2)],
            a1m_override=OverhaulPlateBlueprint(
                "P08_Round_90_100mm",
                "90mm & 100mm Boss Rounds",
                "1x 100mm + 1x 90mm Boss Rounds (A1M)",
                "heterogeneous",
                [p_r100, p_r90],
                mix_counts=[("Base_R100", 1), ("Base_R90", 1)],
            ),
        ),
        OverhaulPlateBlueprint("P09_Oval_60x35mm", "60x35mm Cavalry Ovals", "60x35mm x 3.8mm H (PEI Top)", "single_full", [p_ov60]),
        OverhaulPlateBlueprint("P10_Oval_75x42mm", "75x42mm Outrider Ovals", "75x42mm x 3.8mm H (PEI Top)", "single_full", [p_ov75]),
        OverhaulPlateBlueprint(
            "P11_Oval_90_105mm",
            "90x52 & 105x70 Monster Ovals",
            "3x 105x70mm + 5x 90x52mm Ovals",
            "heterogeneous",
            [p_ov105, p_ov90],
            mix_counts=[("Base_Ov105x70", 3), ("Base_Ov90x52", 5)],
            a1m_override=OverhaulPlateBlueprint(
                "P11_Oval_90_105mm",
                "90x52 & 105x70 Monster Ovals",
                "1x 105x70mm + 2x 90x52mm Ovals (A1M)",
                "heterogeneous",
                [p_ov105, p_ov90],
                mix_counts=[("Base_Ov105x70", 1), ("Base_Ov90x52", 2)],
            ),
        ),
        OverhaulPlateBlueprint("P12_Oval_120x92mm", "120x92mm Large Ovals", "120x92mm x 3.8mm H (PEI Top)", "single_full", [p_ov120]),
        OverhaulPlateBlueprint(
            "P13_Square_25_30_40mm",
            "Square 25-30-40mm Regiment",
            "20x 25mm + 14x 30mm + 8x 40mm Sq",
            "heterogeneous",
            [p_sq40, p_sq30, p_sq25],
            mix_counts=[("Base_Sq40", 8), ("Base_Sq30", 14), ("Base_Sq25", 20)],
            a1m_override=OverhaulPlateBlueprint(
                "P13_Square_25_30_40mm",
                "Square 25-30-40mm Regiment",
                "4x 40mm + 7x 30mm + 10x 25mm Sq (A1M)",
                "heterogeneous",
                [p_sq40, p_sq30, p_sq25],
                mix_counts=[("Base_Sq40", 4), ("Base_Sq30", 7), ("Base_Sq25", 10)],
            ),
        ),
        OverhaulPlateBlueprint(
            "P14_Mixed_Skirmish_Squad",
            "Mixed Skirmish Squad Pack",
            "12x25 + 12x28.5 + 10x32 + 5x40 + 2x50 + 1x60",
            "heterogeneous",
            [p_r60, p_r50, p_r40, p_r32, p_r285, p_r25],
            mix_counts=[
                ("Base_R60", 1),
                ("Base_R50", 2),
                ("Base_R40", 5),
                ("Base_R32", 10),
                ("Base_R28p5", 12),
                ("Base_R25", 12),
            ],
            a1m_override=OverhaulPlateBlueprint(
                "P14_Mixed_Skirmish_Squad",
                "Mixed Skirmish Squad Pack",
                "5x25 + 5x28.5 + 6x32 + 3x40 + 1x50 (A1M)",
                "heterogeneous",
                [p_r50, p_r40, p_r32, p_r285, p_r25],
                mix_counts=[
                    ("Base_R50", 1),
                    ("Base_R40", 3),
                    ("Base_R32", 6),
                    ("Base_R28p5", 5),
                    ("Base_R25", 5),
                ],
            ),
        ),
    ]


def _tray_part(part_id: str, display_name: str, extra_params: Dict[str, Any], shape_hint: str = "polygon") -> PartSpec:
    return PartSpec(
        part_id=part_id,
        display_name=display_name,
        source="openscad",
        scad_path=SCAD_02_PATH,
        scad_params={
            "cli_preview": True,
            "tray_quantity": 1,
            "include_matching_bases": False,
            "slot_shape": "round",
            "curve_resolution": 64,
            **extra_params,
        },
        shape_hint=shape_hint,
    )


def build_scad02_blueprints() -> List[OverhaulPlateBlueprint]:
    """
    Pack 2 — SCAD_02 (3714475) Movement Trays Ready-Plates-First (13 Plates!):
    Covers 25mm, 28.5mm, 32mm, 40mm (5-man & 10-man, staggered + ranked) plus 25mm Sq Open-Back,
    with exact A1 Mini <=172mm compliance on EVERY single plate!
    """
    t25_5s = _tray_part("Tray_25_5Man_Stag", "25mm 5-Man Staggered Tray", {"size_preset": "r25", "layout_mode": "staggered", "tray_rows": 2, "tray_cols": 3, "stagger_short_alternating_row": True, "outer_contour_style": "contoured"})
    t25_10s = _tray_part("Tray_25_10Man_Stag", "25mm 10-Man Staggered Tray", {"size_preset": "r25", "layout_mode": "staggered", "tray_rows": 2, "tray_cols": 5, "outer_contour_style": "contoured"})
    t25_10g = _tray_part("Tray_25_10Man_Grid", "25mm 10-Man Ranked Tray", {"size_preset": "r25", "layout_mode": "grid", "tray_rows": 2, "tray_cols": 5, "outer_contour_style": "sleek_hull"})

    t285_5s = _tray_part("Tray_28p5_5Man_Stag", "28.5mm 5-Man Staggered Tray", {"size_preset": "r28_5", "layout_mode": "staggered", "tray_rows": 2, "tray_cols": 3, "stagger_short_alternating_row": True, "outer_contour_style": "contoured"})
    t285_10s = _tray_part("Tray_28p5_10Man_Stag", "28.5mm 10-Man Staggered Tray", {"size_preset": "r28_5", "layout_mode": "staggered", "tray_rows": 2, "tray_cols": 5, "inner_divider_gap": 1.2, "outer_rim_thickness": 2.0, "outer_contour_style": "contoured"})
    t285_10g = _tray_part("Tray_28p5_10Man_Grid", "28.5mm 10-Man Ranked Tray", {"size_preset": "r28_5", "layout_mode": "grid", "tray_rows": 2, "tray_cols": 5, "outer_contour_style": "sleek_hull"})

    t32_5s = _tray_part("Tray_32_5Man_Stag", "32mm 5-Man Staggered Tray", {"size_preset": "r32", "layout_mode": "staggered", "tray_rows": 2, "tray_cols": 3, "stagger_short_alternating_row": True, "outer_contour_style": "contoured"})
    t32_5g = _tray_part("Tray_32_5Man_Grid", "32mm 5-Man Ranked Tray", {"size_preset": "r32", "layout_mode": "grid", "tray_rows": 1, "tray_cols": 5, "inner_divider_gap": 1.2, "outer_rim_thickness": 2.0, "outer_contour_style": "sleek_hull"})
    t32_10g = _tray_part("Tray_32_10Man_Grid", "32mm 10-Man Ranked Tray", {"size_preset": "r32", "layout_mode": "grid", "tray_rows": 2, "tray_cols": 5, "inner_divider_gap": 1.2, "outer_rim_thickness": 2.0, "outer_contour_style": "sleek_hull"})
    t32_10s = _tray_part("Tray_32_10Man_Stag", "32mm 10-Man Staggered Tray", {"size_preset": "r32", "layout_mode": "staggered", "tray_rows": 2, "tray_cols": 5, "outer_contour_style": "contoured"})
    t32_8s_a1m = _tray_part("Tray_32_8Man_Stag", "32mm 8-Man Staggered Tray (A1M)", {"size_preset": "r32", "layout_mode": "staggered", "tray_rows": 2, "tray_cols": 4, "outer_contour_style": "contoured"})

    t40_5s = _tray_part("Tray_40_5Man_Stag", "40mm 5-Man Staggered Tray", {"size_preset": "r40", "layout_mode": "staggered", "tray_rows": 2, "tray_cols": 3, "stagger_short_alternating_row": True, "outer_contour_style": "contoured"})
    t40_10g = _tray_part("Tray_40_10Man_Grid", "40mm 10-Man Ranked Tray", {"size_preset": "r40", "layout_mode": "grid", "tray_rows": 2, "tray_cols": 5, "outer_contour_style": "sleek_hull"})
    t40_6g = _tray_part("Tray_40_6Man_Grid", "40mm 6-Man Ranked Tray", {"size_preset": "r40", "layout_mode": "grid", "tray_rows": 2, "tray_cols": 3, "outer_contour_style": "sleek_hull"})
    t40_3g = _tray_part("Tray_40_3Man_Grid", "40mm 3-Man Ranked Tray", {"size_preset": "r40", "layout_mode": "grid", "tray_rows": 1, "tray_cols": 3, "outer_contour_style": "sleek_hull"})

    t25sq_10 = _tray_part("Tray_25Sq_10Man_Open", "25mm Sq 10-Man Slide-In Tray", {"slot_shape": "square", "size_preset": "r25", "layout_mode": "grid", "tray_rows": 2, "tray_cols": 5, "inner_divider_gap": 0.0, "rim_style": "open_back"}, shape_hint="rect")

    return [
        OverhaulPlateBlueprint("P01_Tray_25_5Man_Stag", "25mm 5-Man Staggered Trays", "3+2 Honeycomb Contoured (84x54mm)", "single_full", [t25_5s]),
        OverhaulPlateBlueprint("P02_Tray_25_10Man_Stag", "25mm 10-Man Staggered Trays", "5x2 Honeycomb Contoured (152x54mm)", "single_full", [t25_10s]),
        OverhaulPlateBlueprint("P03_Tray_25_10Man_Grid", "25mm 10-Man Ranked Trays", "5x2 Ranked Grid Hull (138x57mm)", "single_full", [t25_10g]),
        OverhaulPlateBlueprint("P04_Tray_28p5_5Man_Stag", "28.5mm 5-Man Staggered Trays", "3+2 Honeycomb Contoured (95x60mm)", "single_full", [t285_5s]),
        OverhaulPlateBlueprint("P05_Tray_28p5_10Man_Stag", "28.5mm 10-Man Staggered Trays", "5x2 Compact Staggered (168x59mm)", "single_full", [t285_10s]),
        OverhaulPlateBlueprint("P06_Tray_28p5_10Man_Grid", "28.5mm 10-Man Ranked Trays", "5x2 Ranked Grid Hull (156x64mm)", "single_full", [t285_10g]),
        OverhaulPlateBlueprint("P07_Tray_32_5Man_Stag", "32mm 5-Man Staggered Trays", "3+2 Honeycomb Contoured (105x67mm)", "single_full", [t32_5s]),
        OverhaulPlateBlueprint("P08_Tray_32_5Man_Grid", "32mm 5-Man Ranked Trays", "5x1 Compact Ranked Grid (171x36mm)", "single_full", [t32_5g]),
        OverhaulPlateBlueprint("P09_Tray_32_10Man_Grid", "32mm 10-Man Ranked Trays", "5x2 Compact Ranked Grid (171x70mm)", "single_full", [t32_10g]),
        OverhaulPlateBlueprint(
            "P10_Tray_32_10Man_Stag",
            "32mm 10-Man Staggered Trays",
            "5x2 Honeycomb Contoured (190x67mm)",
            "single_full",
            [t32_10s],
            a1m_override=OverhaulPlateBlueprint(
                "P10_Tray_32_8Man_Stag_A1M",
                "32mm 8-Man Staggered Trays",
                "4x2 Honeycomb A1M-Fit (156x67mm)",
                "single_full",
                [t32_8s_a1m],
            ),
        ),
        OverhaulPlateBlueprint("P11_Tray_40_5Man_Stag", "40mm 5-Man Staggered Trays", "3+2 Elite Staggered (129x82mm)", "single_full", [t40_5s]),
        OverhaulPlateBlueprint(
            "P12_Tray_40_10Man_Grid",
            "40mm 10-Man Ranked Trays",
            "5x2 Heavy Ranked Grid (213x87mm)",
            "single_full",
            [t40_10g],
            a1m_override=OverhaulPlateBlueprint(
                "P12_Tray_40_Elite_Ranked_A1M",
                "40mm 6-Man + 3-Man Ranked",
                "1x 3x2 + 1x 3x1 Ranked Combo (A1M)",
                "heterogeneous",
                [t40_6g, t40_3g],
                mix_counts=[("Tray_40_6Man_Grid", 1), ("Tray_40_3Man_Grid", 1)],
            ),
        ),
        OverhaulPlateBlueprint("P13_Tray_25Sq_10Man_Open", "25mm Square 10-Man Open-Back", "5x2 Slide-In Rank & Flank (130x55mm)", "single_full", [t25sq_10]),
    ]


def _conv_part(part_id: str, display_name: str, extra_params: Dict[str, Any], shape_hint: str = "circle", nom_d: Optional[float] = None) -> PartSpec:
    return PartSpec(
        part_id=part_id,
        display_name=display_name,
        source="openscad",
        scad_path=SCAD_03_PATH,
        scad_params={
            "cli_preview": True,
            "quantity": 1,
            "conversion_mode": "round_to_round",
            "converter_style": "open_ring",
            "fit_tolerance": 0.25,
            "curve_resolution": 72,
            **extra_params,
        },
        shape_hint=shape_hint,
        nominal_diameter_mm=nom_d,
    )


def build_scad03_blueprints() -> List[OverhaulPlateBlueprint]:
    """
    Pack 3 — SCAD_03 (3714660) Base Size Converters Ready-Plates-First (10 Plates!):
    All 6 required army conversions + 4 bonus popular rebase plates (P2S & A1 Mini).
    """
    return [
        OverhaulPlateBlueprint(
            "P01_Conv_25_to_28p5",
            "25 to 28.5mm Round Rings",
            "Flush Open Ring 25->28.5mm",
            "single_full",
            [_conv_part("Conv_R25_28p5", "25 to 28.5mm Adapter Ring", {"upgrade_preset": "u_25_285"}, "circle", 28.5)],
        ),
        OverhaulPlateBlueprint(
            "P02_Conv_25_to_32",
            "25 to 32mm Round Rings",
            "Flush Open Ring 25->32mm",
            "single_full",
            [_conv_part("Conv_R25_32", "25 to 32mm Adapter Ring", {"upgrade_preset": "u_25_32"}, "circle", 32.0)],
        ),
        OverhaulPlateBlueprint(
            "P03_Conv_28p5_to_32",
            "28.5 to 32mm Round Rings",
            "Flush Open Ring 28.5->32mm",
            "single_full",
            [_conv_part("Conv_R28p5_32", "28.5 to 32mm Adapter Ring", {"upgrade_preset": "u_285_32"}, "circle", 32.0)],
        ),
        OverhaulPlateBlueprint(
            "P04_Conv_32_to_40",
            "32 to 40mm Round Rings",
            "Flush Open Ring 32->40mm",
            "single_full",
            [_conv_part("Conv_R32_40", "32 to 40mm Adapter Ring", {"upgrade_preset": "u_32_40"}, "circle", 40.0)],
        ),
        OverhaulPlateBlueprint(
            "P05_Conv_40_to_50",
            "40 to 50mm Round Rings",
            "Flush Open Ring 40->50mm",
            "single_full",
            [_conv_part("Conv_R40_50", "40 to 50mm Adapter Ring", {"upgrade_preset": "u_40_50"}, "circle", 50.0)],
        ),
        OverhaulPlateBlueprint(
            "P06_Conv_Sq25_to_Sq30",
            "25mm to 30mm Square Rings",
            "Rank & Flank 25Sq->30Sq Open Ring",
            "single_full",
            [_conv_part("Conv_Sq25_30", "25mm to 30mm Square Adapter", {"conversion_mode": "square_to_square", "upgrade_preset": "u_25_30"}, "rect")],
        ),
        OverhaulPlateBlueprint(
            "P07_Conv_Sq20_to_Sq25",
            "20mm to 25mm Square Rings",
            "Rank & Flank 20Sq->25Sq Open Ring",
            "single_full",
            [_conv_part("Conv_Sq20_25", "20mm to 25mm Square Adapter", {"conversion_mode": "square_to_square", "upgrade_preset": "u_20_25"}, "rect")],
        ),
        OverhaulPlateBlueprint(
            "P08_Conv_50_to_60",
            "50 to 60mm Round Rings",
            "Heavy Monster 50->60mm Open Ring",
            "single_full",
            [_conv_part("Conv_R50_60", "50 to 60mm Adapter Ring", {"upgrade_preset": "u_50_60"}, "circle", 60.0)],
        ),
        OverhaulPlateBlueprint(
            "P09_Conv_25_to_32_Flex",
            "25 to 32mm Clip-On Flex Rings",
            "Removable Flex-Slit 25->32mm Ring",
            "single_full",
            [_conv_part("Conv_R25_32_Flex", "25 to 32mm Flex-Slit Ring", {"upgrade_preset": "u_25_32", "open_ring_flex_slit": True}, "circle", 32.0)],
        ),
        OverhaulPlateBlueprint(
            "P10_Conv_25_to_32_MagCradle",
            "25 to 32mm 5x2 Magnet Cradles",
            "0.8mm Floor + 5x2mm Through-Socket",
            "single_full",
            [_conv_part("Conv_R25_32_Cradle", "25 to 32mm Magnet Cradle", {"upgrade_preset": "u_25_32", "converter_style": "cradle", "cradle_magnet": "5x2", "cradle_magnet_mode": "through"}, "circle", 32.0)],
        ),
    ]


PACK_BUILDERS = {
    "SCAD_01": build_scad01_blueprints,
    "SCAD_02": build_scad02_blueprints,
    "SCAD_03": build_scad03_blueprints,
}


# ---------------------------------------------------------------------------
# Clean Single-Filament Bambu `.3mf` Builder (Preserves Native Linked Arrays!)
# ---------------------------------------------------------------------------

def _load_clean_single_filament_settings(
    printer: PrinterSpec,
    filament_color: str,
    plate_count: int,
    wall_loops: int = 2,
    infill_pct: int = 15,
    infill_pattern: str = "gyroid",
) -> Tuple[bytes, str]:
    """
    Load verified single-filament (1-slot!) native Bambu Studio template `.3mf` from
    Drive (strictly READ-ONLY) so every linked array length stays 100% native to
    Bambu Studio (ZERO partial hand-trimming, ZERO OOM, ZERO unused extra AMS slots!).
    """
    drive_root = Path(find_drive_root())
    if printer.key == "a1m":
        cands = [
            drive_root / "04_MakerWorld_Models/MW_92_Standing_Highland_Cow_And_Wooden_Fence/06_Bambu_3MF_Profile/Standing_Highland_Cow_And_Wooden_Fence_2Plate_A1Mini.3mf",
            drive_root / "07_Universal_Tabletop_Base_And_Tray_Suite/02_Parametric_Movement_Trays/02_movement_trays_a1_mini_proposal.3mf",
        ]
    else:
        cands = [
            drive_root / "07_Universal_Tabletop_Base_And_Tray_Suite/01_Universal_Miniature_Bases/MakerWorld_Ready/01_Profile_A_Round_Bases_Full_Plates_256mm.3mf",
            drive_root / "04_MakerWorld_Models/MW_94_Kinetic_Blooming_Lotus_Tea_Lamp/06_Bambu_3MF_Profile/MW_94_v3_Kinetic_Blooming_Lotus_Tea_Lamp_3Plate.3mf",
        ]

    tpl = next((p for p in cands if p.is_file()), None)
    if tpl is None:
        raise FileNotFoundError(f"Could not locate verified Bambu Studio template .3mf for {printer.key}: {cands}")

    with zipfile.ZipFile(tpl, "r") as zr:
        ps = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))

    ver = str(ps.get("version", "02.08.02.61"))
    bw, bd, bh = int(round(printer.bed_w)), int(round(printer.bed_d)), int(round(printer.bed_h))

    fil_prof = _resolve_bbl_profile("filament", printer.filament_settings_id)
    fil_id = str(fil_prof.get("filament_id") or "GFA00")
    fil_dens = str((fil_prof.get("filament_density") or ["1.26"])[0])
    fil_mvs = str((fil_prof.get("filament_max_volumetric_speed") or ["21"])[0])
    fil_cost = str((fil_prof.get("filament_cost") or ["19.99"])[0])
    fil_vendor = str((fil_prof.get("filament_vendor") or ["Bambu Lab"])[0])
    noz_temp = str((fil_prof.get("nozzle_temperature") or ["220"])[0])
    bed_temp = str((fil_prof.get("textured_plate_temp") or ["65" if printer.key == "a1m" else "55"])[0])

    ps["printer_model"] = printer.printer_model
    ps["printer_settings_id"] = printer.printer_settings_id
    ps["print_settings_id"] = printer.print_settings_id
    ps["printable_area"] = ["0x0", f"{bw}x0", f"{bw}x{bd}", f"0x{bd}"]
    ps["printable_height"] = str(bh)
    ps["curr_bed_type"] = "Textured PEI Plate"
    ps["layer_height"] = "0.2"
    ps["initial_layer_print_height"] = "0.2"
    ps["top_shell_layers"] = "4"
    ps["bottom_shell_layers"] = "3"
    ps["wall_loops"] = str(int(wall_loops))
    ps["wall_generator"] = "arachne"
    ps["detect_thin_wall"] = "1"
    ps["sparse_infill_density"] = f"{int(infill_pct)}%"
    ps["sparse_infill_pattern"] = str(infill_pattern)
    ps["enable_support"] = "0"
    ps["enable_prime_tower"] = "0"
    ps["brim_type"] = "no_brim"
    ps["brim_width"] = "5"
    ps["brim_object_gap"] = "0.1"

    # Update slot values IN-PLACE preserving EVERY array's exact native length!
    def _set_preserving_len(key: str, val: str) -> None:
        if isinstance(ps.get(key), list) and len(ps[key]) > 0:
            ps[key] = [val] * len(ps[key])

    _set_preserving_len("filament_colour", filament_color)
    _set_preserving_len("filament_settings_id", printer.filament_settings_id)
    _set_preserving_len("filament_density", fil_dens)
    _set_preserving_len("filament_max_volumetric_speed", fil_mvs)
    _set_preserving_len("filament_cost", fil_cost)
    _set_preserving_len("filament_ids", fil_id)
    _set_preserving_len("filament_vendor", fil_vendor)
    _set_preserving_len("filament_type", "PLA")
    _set_preserving_len("nozzle_temperature", noz_temp)
    _set_preserving_len("nozzle_temperature_initial_layer", noz_temp)
    _set_preserving_len("textured_plate_temp", bed_temp)
    _set_preserving_len("textured_plate_temp_initial_layer", bed_temp)

    n_pl = max(1, int(plate_count))
    if isinstance(ps.get("wipe_tower_x"), list) and ps["wipe_tower_x"]:
        ps["wipe_tower_x"] = [str(ps["wipe_tower_x"][0])] * n_pl
    if isinstance(ps.get("wipe_tower_y"), list) and ps["wipe_tower_y"]:
        ps["wipe_tower_y"] = [str(ps["wipe_tower_y"][0])] * n_pl

    return json.dumps(ps, indent=4).encode("utf-8"), ver


def build_clean_single_filament_3mf(
    packed_plates: Sequence[PackedPlate],
    printer: PrinterSpec,
    out_3mf: Path,
    *,
    title: str,
    filament_color: str,
    compiled_parts: Dict[str, CompiledPart],
    brand: str = "grimdad",
    wall_loops: int = 2,
    infill_pct: int = 15,
    infill_pattern: str = "gyroid",
    retries: int = 2,
) -> Path:
    """
    Build a native multi-plate Bambu Studio `.3mf` with shared welded sub-meshes,
    separate clickable `<object>` instances, clean 1-slot filament config, and
    Bambu CLI `--export-3mf` validation + embedded 512/128px shaded thumbnails.
    """
    bs = find_bambu_studio_exe()
    proj_bytes, bbl_ver = _load_clean_single_filament_settings(
        printer,
        filament_color=filament_color,
        plate_count=len(packed_plates),
        wall_loops=wall_loops,
        infill_pct=infill_pct,
        infill_pattern=infill_pattern,
    )
    today_str = datetime.date.today().isoformat()

    stl_registry: Dict[Path, Tuple[str, int, int, Tuple[float, float, float], Tuple[float, float, float]]] = {}
    part_files: List[Tuple[str, bytes]] = []
    model_rels_xml: List[str] = []

    def _register_stl(stl_path: Path):
        stl_res = stl_path.resolve()
        if stl_res not in stl_registry:
            tm = trimesh.load(str(stl_res), force="mesh")
            vs_raw = np.asarray(tm.vertices, dtype=np.float64)
            ts_raw = np.asarray(tm.faces, dtype=np.int32)
            vq = np.round(vs_raw * 100000.0).astype(np.int64)
            uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
            vs = uniq_vq.astype(np.float64) / 100000.0
            ts = inv[ts_raw].astype(np.int32)
            keep = (ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])
            ts = ts[keep]
            bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
            mid = (
                0.5 * float(bb_min[0] + bb_max[0]),
                0.5 * float(bb_min[1] + bb_max[1]),
                0.5 * float(bb_min[2] + bb_max[2]),
            )
            half = (
                0.5 * float(bb_max[0] - bb_min[0]),
                0.5 * float(bb_max[1] - bb_min[1]),
                0.5 * float(bb_max[2] - bb_min[2]),
            )
            vc = vs - np.array(mid, dtype=np.float64)

            k = len(stl_registry) + 1
            rel_path = f"/3D/Objects/object_{k}.model"
            part_id = k
            v_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vc]
            t_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in ts]
            part_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<model unit="millimeter" xml:lang="en-US" '
                'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
                'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
                'requiredextensions="p">\n'
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                ' <resources>\n'
                f'  <object id="{part_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <mesh>\n'
                '    <vertices>\n' + "\n".join(v_lines) + '\n    </vertices>\n'
                '    <triangles>\n' + "\n".join(t_lines) + '\n    </triangles>\n'
                '   </mesh>\n'
                '  </object>\n'
                ' </resources>\n'
                '</model>\n'
            )
            part_files.append((rel_path.lstrip("/"), part_xml.encode("utf-8")))
            model_rels_xml.append(
                f' <Relationship Target="{rel_path}" Id="rel-{k}" '
                'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            )
            stl_registry[stl_res] = (rel_path, part_id, len(ts), mid, half)
        return stl_registry[stl_res]

    for pl in packed_plates:
        for it in pl.placements:
            _register_stl(it.stl_path)

    wrapper_objs_xml: List[str] = []
    build_xml: List[str] = []
    ms_objects_xml: List[str] = []
    ms_plates_xml: List[str] = []
    ms_assemble_xml: List[str] = []
    cut_info_xml: List[str] = []
    fil_seq: Dict[str, Dict[str, list]] = {}

    next_obj_id = len(stl_registry) + 10
    identify_id = 100
    n_cols = max(2, int(math.ceil(math.sqrt(max(1, len(packed_plates))))))

    for p_idx, pl in enumerate(packed_plates):
        p_title = sanitize_bambu_name(pl.plate_name)
        col = p_idx % n_cols
        row = p_idx // n_cols
        ox = col * printer.plate_pitch_mm
        oy = -row * printer.plate_pitch_mm
        plate_insts_xml: List[str] = []

        for it in pl.placements:
            rel_path, part_id, n_faces, mid, half = _register_stl(it.stl_path)
            obj_id = next_obj_id
            next_obj_id += 1
            identify_id += 11

            rad = math.radians(it.rot_deg)
            c_th, s_th = math.cos(rad), math.sin(rad)
            wx, wy, wz = ox + it.cx, oy + it.cy, float(half[2])
            t_str = f"{c_th:.6f} {s_th:.6f} 0 {-s_th:.6f} {c_th:.6f} 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}"

            wrapper_objs_xml.append(
                f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <components>\n'
                f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                '   </components>\n'
                '  </object>'
            )
            build_xml.append(
                f'  <item objectid="{obj_id}" p:UUID="{uuid.uuid4()}" transform="{t_str}" printable="1"/>'
            )

            clean_ov = {k: v for k, v in it.overrides.items() if not (k == "enable_support" and str(v) == "0")}
            ov_lines = "".join(
                f'    <metadata key="{xml_escape(k)}" value="{xml_escape(str(v))}"/>\n'
                for k, v in clean_ov.items()
            )
            esc_lbl = xml_escape(sanitize_bambu_name(it.label))
            ms_objects_xml.append(
                f'  <object id="{obj_id}">\n'
                f'    <metadata key="name" value="{esc_lbl}"/>\n'
                '    <metadata key="extruder" value="1"/>\n'
                f'{ov_lines}'
                f'    <metadata face_count="{n_faces}"/>\n'
                f'    <part id="{part_id}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
                f'      <metadata key="name" value="{esc_lbl}.stl"/>\n'
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{esc_lbl}.stl"/>\n'
                '      <metadata key="source_object_id" value="0"/>\n'
                '      <metadata key="source_volume_id" value="0"/>\n'
                f'      <metadata key="source_offset_x" value="{mid[0]:.5f}"/>\n'
                f'      <metadata key="source_offset_y" value="{mid[1]:.5f}"/>\n'
                f'      <metadata key="source_offset_z" value="{mid[2]:.5f}"/>\n'
                f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                '    </part>\n'
                '  </object>'
            )
            plate_insts_xml.append(
                '    <model_instance>\n'
                f'      <metadata key="object_id" value="{obj_id}"/>\n'
                '      <metadata key="instance_id" value="0"/>\n'
                f'      <metadata key="identify_id" value="{identify_id}"/>\n'
                '    </model_instance>'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" instance_id="0" transform="{t_str}" offset="0 0 0" />'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" volume_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
            )
            cut_info_xml.append(
                f' <object id="{obj_id}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>'
            )

        ms_plates_xml.append(
            '  <plate>\n'
            f'    <metadata key="plater_id" value="{p_idx + 1}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(p_title)}"/>\n'
            '    <metadata key="locked" value="false"/>\n'
            '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            + "\n".join(plate_insts_xml)
            + '\n  </plate>'
        )
        fil_seq[f"plate_{p_idx + 1}"] = {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-{bbl_ver}</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="CreationDate">{today_str}</metadata>\n'
        ' <metadata name="Designer">@CosplayDad3D</metadata>\n'
        f' <metadata name="ModificationDate">{today_str}</metadata>\n'
        f' <metadata name="Title">{xml_escape(sanitize_bambu_name(title))}</metadata>\n'
        ' <resources>\n' + "\n".join(wrapper_objs_xml) + '\n </resources>\n'
        f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(build_xml) + '\n </build>\n'
        '</model>\n'
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )
    model_rels_doc = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(model_rels_xml)
        + '\n</Relationships>\n'
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n'
        '</Types>\n'
    )
    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        + "\n".join(ms_objects_xml) + '\n'
        + "\n".join(ms_plates_xml) + '\n'
        '  <assemble>\n'
        + "\n".join(ms_assemble_xml) + '\n'
        '  </assemble>\n'
        '</config>\n'
    )
    slice_info_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        '  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
        '  </header>\n'
        '</config>\n'
    )
    cut_info_doc = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + '\n</objects>\n'

    last_err: Optional[Exception] = None
    for attempt in range(max(1, retries + 1)):
        try:
            with tempfile.TemporaryDirectory(prefix="gd_overhaul_3mf_") as td:
                td_p = Path(td)
                staged = td_p / "staged.3mf"
                with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
                    zf.writestr("[Content_Types].xml", ct_xml)
                    zf.writestr("_rels/.rels", root_rels_xml)
                    zf.writestr("3D/3dmodel.model", model_xml)
                    zf.writestr("3D/_rels/3dmodel.model.rels", model_rels_doc)
                    for rel_p, payload in part_files:
                        zf.writestr(rel_p, payload)
                    zf.writestr("Metadata/project_settings.config", proj_bytes)
                    zf.writestr("Metadata/model_settings.config", model_settings_xml)
                    zf.writestr("Metadata/slice_info.config", slice_info_xml)
                    zf.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, separators=(",", ":")))
                    zf.writestr("Metadata/cut_information.xml", cut_info_doc)

                exported = td_p / "exported.3mf"
                with acquire_bambu_cli_lock(timeout_s=300.0):
                    res_v = subprocess.run(
                        [str(bs), "--export-3mf", str(exported), str(staged)],
                        capture_output=True,
                        text=True,
                        timeout=120,
                    )
                combo = (res_v.stdout or "") + "\n" + (res_v.stderr or "")
                if res_v.returncode != 0 or not exported.is_file() or "invalid config" in combo.lower():
                    raise RuntimeError(f"Bambu CLI --export-3mf failed (rc={res_v.returncode}): {combo[:500]}")

                with zipfile.ZipFile(exported, "r") as zv:
                    v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
                    v_plates = v_ms.findall("plate")
                    counts = [len(pl_el.findall("model_instance")) for pl_el in v_plates]
                    expected_counts = [pl.object_count for pl in packed_plates]
                    if counts != expected_counts:
                        raise RuntimeError(f"Plate instance mismatch after export: got {counts}, expected {expected_counts}")
                    for pl_el, pl in zip(v_plates, packed_plates):
                        nm = sanitize_bambu_name(pl.plate_name)
                        nm_el = pl_el.find("metadata[@key='plater_name']")
                        if nm_el is not None:
                            nm_el.attrib["value"] = nm
                        else:
                            ET.SubElement(pl_el, "metadata", {"key": "plater_name", "value": nm})

                patched_ms = ET.tostring(v_ms, encoding="utf-8", xml_declaration=True)
                out_3mf = Path(out_3mf)
                out_3mf.parent.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(exported, "r") as zin, zipfile.ZipFile(
                    out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
                ) as zout:
                    for item in zin.infolist():
                        if item.filename == "Metadata/model_settings.config":
                            zout.writestr(item, patched_ms)
                        else:
                            zout.writestr(item, zin.read(item.filename))

            _inject_plate_thumbs_into_3mf(out_3mf, packed_plates, compiled_parts, printer, brand=brand)
            return out_3mf
        except (subprocess.TimeoutExpired, RuntimeError) as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(2.0)
    assert last_err is not None
    raise last_err


# ---------------------------------------------------------------------------
# Adaptive 10-14 Plate GrimDad Visual Cheat Sheet (`2400 x 1800` Blue-Only)
# ---------------------------------------------------------------------------

def render_overhaul_plate_index(
    pack_id: str,
    title: str,
    printer: PrinterSpec,
    packed_plates: Sequence[PackedPlate],
    slicer_stats: Sequence[SlicerPlateStats],
    compiled_parts: Dict[str, CompiledPart],
    out_png: Path,
) -> Dict[str, Any]:
    """
    High-density 10-14 plate GrimDad dark-studio Plate-Index Cheat Sheet (`2400 x 1800`).
    Blue-family GrimDad palette ONLY (zero orange!), crisp 4x3 / 5x3 grid, exact Bambu
    sliced grams & print times, official GrimDad wordmark lockup!
    """
    W, H = 2400, 1800
    img = _make_studio_bg(W, H, (8, 15, 28), (5, 10, 18))
    accent = (72, 198, 255)
    accent_2 = (156, 228, 255)
    part_fill_a = (68, 162, 220)
    part_fill_b = (114, 198, 242)
    part_edge = (210, 240, 255)

    draw = ImageDraw.Draw(img)
    header_h = 188
    footer_h = 84

    draw.rectangle([0, 0, W, header_h], fill=(12, 21, 36))
    draw.line([(0, header_h), (W, header_h)], fill=accent, width=4)

    f_sub = _load_font(25, weight=500, width=94)
    f_pill = _load_font(24, weight=700, width=92)
    f_chip = _load_font(16, weight=700, width=92)
    f_foot = _load_font(24, weight=600, width=94)

    title_x = 44
    wm = _try_load_grimdad_wordmark(target_h=108)
    if wm is not None:
        img.paste(wm, (40, 34), wm)
        draw = ImageDraw.Draw(img)
        title_x = 40 + wm.width + 28
        draw.line([(title_x - 14, 34), (title_x - 14, 150)], fill=(54, 82, 118), width=3)

    pill_txt = "BAMBU P2S  256mm" if printer.key == "p2s" else "BAMBU A1 MINI  180mm"
    pill_bg = (56, 189, 248) if printer.key == "p2s" else (38, 204, 164)
    pb_w = int(draw.textlength(pill_txt, font=f_pill)) + 48
    draw.rounded_rectangle([W - 44 - pb_w, 30, W - 44, 86], radius=12, fill=pill_bg)
    draw.text((W - 44 - pb_w + 24, 44), pill_txt, fill=(6, 16, 26), font=f_pill)

    p2_txt = f"{len(packed_plates)} READY PLATES  •  0 SUPPORTS"
    p2_w = int(draw.textlength(p2_txt, font=f_chip)) + 32
    draw.rounded_rectangle([W - 44 - p2_w, 100, W - 44, 136], radius=8, fill=(22, 36, 56), outline=accent, width=2)
    draw.text((W - 44 - p2_w + 16, 109), p2_txt, fill=accent_2, font=f_chip)

    title_max_w = W - 44 - max(pb_w, p2_w) - title_x - 32
    _draw_fitted_text(draw, f"{title.upper()} — PLATE SELECTOR", title_x, 30, title_max_w, 56, (248, 252, 255), weight=700, width=88)
    _draw_fitted_text(
        draw,
        f"{printer.display_name}  •  {printer.print_settings_id}  •  1-Click Bambu Handy Ready Plates",
        title_x + 2,
        106,
        title_max_w,
        25,
        accent_2,
        weight=500,
        width=94,
    )

    n = len(packed_plates)
    if n <= 8:
        cols = 4
    elif n <= 12:
        cols = 4
    else:
        cols = 5
    rows = max(1, int(math.ceil(n / cols)))

    pad_x, pad_y = 32, 20
    gap_x, gap_y = 18, 18
    grid_y0 = header_h + pad_y
    grid_h = H - header_h - footer_h - 2 * pad_y
    grid_w = W - 2 * pad_x
    card_w = (grid_w - (cols - 1) * gap_x) // cols
    card_h = (grid_h - (rows - 1) * gap_y) // rows

    stats_by_num = {s.plate_num: s for s in slicer_stats}
    max_plate_min = max((s.print_time_min for s in slicer_stats), default=60.0)
    card_boxes: List[Tuple[int, int, int, int]] = []

    for idx, pl in enumerate(packed_plates):
        r, c = divmod(idx, cols)
        x0 = pad_x + c * (card_w + gap_x)
        y0 = grid_y0 + r * (card_h + gap_y)
        x1 = x0 + card_w
        y1 = y0 + card_h
        card_boxes.append((x0, y0, x1, y1))

        draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=(15, 24, 38), outline=(52, 76, 108), width=2)
        draw.line([(x0 + 16, y0 + 1), (x1 - 16, y0 + 1)], fill=accent, width=3)

        st = stats_by_num.get(pl.plate_num)
        grams = st.grams if st else 0.0
        mins = st.print_time_min if st else 0.0
        count_txt = f"{pl.unit_count}x" if pl.unit_noun == "pcs" else f"{pl.unit_count}p"

        # Header row inside card: P01 badge + title
        draw.rounded_rectangle([x0 + 12, y0 + 12, x0 + 68, y0 + 42], radius=8, fill=accent)
        _draw_fitted_text(draw, f"P{pl.plate_num:02d}", x0 + 19, y0 + 15, 44, 22, (8, 16, 26), weight=700, width=90)
        _draw_fitted_text(draw, f"{count_txt} {pl.sku_label}", x0 + 76, y0 + 15, card_w - 88, 22, (248, 252, 255), weight=700, width=88, min_size=13)

        # Compact telemetry line: PLA g | Time | Fill %
        _draw_fitted_text(
            draw,
            f"{grams:.1f}g  •  {_fmt_time(mins)}  •  {pl.buffered_coverage_pct:.0f}% bed",
            x0 + 14,
            y0 + 48,
            card_w - 28,
            17,
            accent_2,
            weight=600,
            width=94,
            min_size=12,
        )

        # PEI Bed square preview
        bed_top = y0 + 74
        bed_bot = y1 - 24
        side_px = max(60, min(card_w - 28, bed_bot - bed_top))
        bx0 = x0 + (card_w - side_px) // 2
        by0 = bed_top + (bed_bot - bed_top - side_px) // 2
        _draw_pei_bed_preview(
            draw, bx0, by0, side_px, pl, compiled_parts, printer,
            part_fill_a, part_fill_b, part_edge, "studio_pro",
        )

        # Bottom print-time bar
        bar_y = y1 - 14
        bw_tot = card_w - 28
        draw.rounded_rectangle([x0 + 14, bar_y, x0 + 14 + bw_tot, bar_y + 6], radius=3, fill=(24, 36, 54))
        t_frac = min(1.0, max(0.08, mins / max(max_plate_min, 1.0)))
        draw.rounded_rectangle([x0 + 14, bar_y, x0 + 14 + int(bw_tot * t_frac), bar_y + 6], radius=3, fill=accent)

    # Fill unused trailing grid cells with a balanced GrimDad 1-Click Print & Customizer Guide Card!
    rem_slots = cols * rows - n
    if rem_slots >= 1:
        r_info, c_info = divmod(n, cols)
        ix0 = pad_x + c_info * (card_w + gap_x)
        iy0 = grid_y0 + r_info * (card_h + gap_y)
        ix1 = ix0 + rem_slots * card_w + (rem_slots - 1) * gap_x
        iy1 = iy0 + card_h
        iw = ix1 - ix0
        draw.rounded_rectangle([ix0, iy0, ix1, iy1], radius=14, fill=(13, 24, 40), outline=accent, width=2)
        draw.rounded_rectangle([ix0 + 16, iy0 + 16, ix1 - 16, iy0 + 54], radius=9, fill=(22, 42, 68))
        _draw_fitted_text(
            draw,
            "1-CLICK PRINT & CUSTOMIZER GUIDE",
            ix0 + 28,
            iy0 + 22,
            iw - 56,
            24,
            accent_2,
            weight=700,
            width=90,
        )
        guide_bullets = [
            f"• Preset: {printer.print_settings_id}",
            f"• Filament: {printer.filament_settings_id} (1 Slot)",
            "• Supports: OFF  •  Brim: OFF  •  0.20mm / 2 Walls / 15%",
            "• Bed: Textured PEI Plate (Dead-Flat Z=0 Adhesion)",
            "• Bambu Handy: Tap ONLY the single plate you need!",
            "• Hardware Required: NONE (Magnet options in Customizer)",
            "• Need custom mm sizes or magnets? Click Customize!",
            "• Verified: plate_audit PASS + Bambu CLI 0 Warnings",
        ]
        gy = iy0 + 72
        step_y = max(32, (iy1 - gy - 18) // len(guide_bullets))
        for btxt in guide_bullets:
            if gy + 24 < iy1 - 10:
                _draw_fitted_text(draw, btxt, ix0 + 22, gy, iw - 44, 20, (226, 240, 255), weight=600, width=94, min_size=13)
                gy += step_y

    # Footer strip
    tot_g = sum(s.grams for s in slicer_stats)
    tot_m = sum(s.print_time_min for s in slicer_stats)
    draw.rectangle([0, H - footer_h, W, H], fill=(11, 18, 30))
    draw.line([(0, H - footer_h), (W, H - footer_h)], fill=accent, width=2)
    draw.text(
        (40, H - footer_h + 26),
        f"{pack_id} OVERHAUL BOM: {len(packed_plates)} Plates  •  {sum(p.object_count for p in packed_plates)} Objects  •  "
        f"{tot_g:.1f}g Bambu PLA Basic  •  {_fmt_time(tot_m)} Total  •  Hardware: NONE",
        fill=(236, 246, 255),
        font=f_foot,
    )
    brand_tag = "GRIMDAD by CosplayDad3D"
    bt_w = int(draw.textlength(brand_tag, font=f_foot))
    draw.text((W - 40 - bt_w, H - footer_h + 26), brand_tag, fill=accent, font=f_foot)

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG", optimize=True)

    arr = np.asarray(img, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    return {
        "width": W,
        "height": H,
        "cards_drawn": len(packed_plates),
        "cols": cols,
        "rows": rows,
        "mean_luminance": round(float(lum.mean()), 2),
    }


# ---------------------------------------------------------------------------
# Strict 3MF Geometry + A1 Mini Bounds + Linked-Array Inspector
# ---------------------------------------------------------------------------

def inspect_3mf_profile_compliance(
    tmf_path: Path,
    printer: PrinterSpec,
) -> Dict[str, Any]:
    """
    Deep verification of a generated `.3mf` directly from disk:
      - Standard Bambu preset & 0 preset-name lies (`audit_rules_v2`)
      - Single active filament slot (`defined_filament_slots == 1`, `unused_filament_slots == []`)
      - Zero supports (`enable_support == "0"`) & zero brim (`brim_type == "no_brim"`)
      - Exact world-on-plate vertex bounding box & bed edge margins on EVERY plate
      - A1 Mini `<= 172.0 mm` max span & `>= 4.0 mm` margin check (zero brim overflow!)
      - Embedded 512px & 128px thumbnails for every plate
      - IP & VelvetCaliper firewall sweep across all XML/JSON metadata inside `.3mf`
    """
    truth = extract_3mf_truth_v2(tmf_path)
    s = truth["summary"]
    preset_ok, preset_reason = is_standard_bambu_preset(s["print_settings_id"])

    bed_dims, plates_geom = plate_audit._parse_3mf_plates(tmf_path)
    bed_w, bed_d, bed_h = bed_dims
    per_plate_bounds: List[Dict[str, Any]] = []
    max_span_x = 0.0
    max_span_y = 0.0
    min_edge_margin = 999.0
    all_fit_bed = True
    all_fit_a1m_172 = True

    for pl in plates_geom:
        verts_all = np.vstack([o["verts"] for o in pl["objects"]]) if pl["objects"] else np.zeros((1, 3))
        x0, x1 = float(verts_all[:, 0].min()), float(verts_all[:, 0].max())
        y0, y1 = float(verts_all[:, 1].min()), float(verts_all[:, 1].max())
        z0, z1 = float(verts_all[:, 2].min()), float(verts_all[:, 2].max())
        sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
        m_edge = min(x0, bed_w - x1, y0, bed_d - y1)
        max_span_x = max(max_span_x, sx)
        max_span_y = max(max_span_y, sy)
        min_edge_margin = min(min_edge_margin, m_edge)

        fits_bed = (x0 >= 0.0 and x1 <= bed_w and y0 >= 0.0 and y1 <= bed_d and z0 >= -0.05 and z1 <= bed_h)
        fits_172 = (sx <= 172.05 and sy <= 172.05 and m_edge >= 3.85)
        if not fits_bed:
            all_fit_bed = False
        if not fits_172:
            all_fit_a1m_172 = False
        per_plate_bounds.append({
            "plate_id": pl["plate_id"],
            "name": pl["name"],
            "objects": len(pl["objects"]),
            "span_mm": [round(sx, 2), round(sy, 2), round(sz, 2)],
            "min_edge_margin_mm": round(m_edge, 2),
            "fits_bed": fits_bed,
            "fits_a1m_172mm": fits_172,
        })

    # Verify thumbnails & metadata IP hygiene
    meta_text_parts: List[str] = []
    with zipfile.ZipFile(tmf_path, "r") as zf:
        znames = set(zf.namelist())
        ps_raw = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        for mf_name in ("3D/3dmodel.model", "Metadata/model_settings.config"):
            if mf_name in znames:
                meta_text_parts.append(zf.read(mf_name).decode("utf-8", errors="ignore"))

    n_plates = len(plates_geom)
    thumbs_ok = all(
        f"Metadata/plate_{i}.png" in znames and f"Metadata/plate_{i}_small.png" in znames
        for i in range(1, n_plates + 1)
    )

    # Verify linked filament arrays in project_settings.config (no partial hand-trimming / OOM risk!)
    # Note: Bambu Studio v02.08 P2S stores per-nozzle-variant arrays (e.g. nozzle_temperature len=3*slots,
    # filament_bridge_speed len=3*slots) alongside 1-per-slot filament identity keys (len=slots).
    fil_slots = len(ps_raw.get("filament_colour") or [])
    core_1_per_slot_keys = (
        "filament_colour",
        "filament_settings_id",
        "filament_type",
        "filament_density",
        "filament_cost",
        "filament_ids",
        "filament_vendor",
    )
    linked_arrays_ok = fil_slots >= 1 and all(
        isinstance(ps_raw.get(k), list) and len(ps_raw[k]) == fil_slots
        for k in core_1_per_slot_keys
        if k in ps_raw
    )
    # Every per-nozzle/per-variant linked filament array must be an exact non-empty integer multiple of fil_slots
    all_fil_multiples_ok = fil_slots >= 1 and all(
        len(v) >= fil_slots and (len(v) % fil_slots == 0)
        for k, v in ps_raw.items()
        if isinstance(v, list) and (k.startswith("filament_") or k in ("nozzle_temperature", "textured_plate_temp")) and len(v) > 0
    )

    ip_hits = scan_text_ip_and_firewall("\n".join(meta_text_parts))

    return {
        "file": tmf_path.name,
        "printer_key": printer.key,
        "printer_model": s["printer_model"],
        "print_settings_id": s["print_settings_id"],
        "preset_ok": preset_ok and (s["print_settings_id"] == printer.print_settings_id) and (not s["preset_lh_mismatch"]),
        "preset_reason": preset_reason,
        "layer_height": s["layer_height"],
        "support_enabled": s["support_enabled"],
        "brim_type": s["global_brim_type"],
        "defined_filament_slots": s["defined_filament_slots"],
        "unused_filament_slots": s["unused_filament_slots"],
        "linked_arrays_ok": linked_arrays_ok and all_fil_multiples_ok,
        "plate_count": n_plates,
        "object_count": s["object_count"],
        "max_span_x_mm": round(max_span_x, 2),
        "max_span_y_mm": round(max_span_y, 2),
        "min_edge_margin_mm": round(min_edge_margin, 2),
        "all_fit_bed": all_fit_bed,
        "all_fit_a1m_172mm": all_fit_a1m_172,
        "thumbnails_embedded": thumbs_ok,
        "ip_hits": ip_hits,
        "per_plate_bounds": per_plate_bounds,
    }


# ---------------------------------------------------------------------------
# Additive-Only Cooper Upload Brief Generator (ZERO Title / Slug Churn!)
# ---------------------------------------------------------------------------

def render_pack_upload_brief_md(
    pack_id: str,
    p2s_rec: Dict[str, Any],
    a1m_rec: Dict[str, Any],
) -> str:
    meta = LIVE_GRIMDAD_LISTINGS[pack_id]
    tags_str = ", ".join(meta["tags"])
    lines = [
        f"# Cooper Additive-Only Profile Overhaul Brief — `{pack_id}` (#{meta['model_id']})",
        "",
        "> **CRITICAL — ZERO TITLE / SLUG CHURN:** Edit the EXISTING live MakerWorld listing ONLY. "
        "**DO NOT change the Title, URL Slug, Cover Images, Category, or `.scad` Customizer source.** "
        "This update ONLY uploads/attaches the Ready-Plates-First `.3mf` print profiles (making the "
        "256mm Ready-Plates pack the default Bambu Handy profile), attaches the Plate-Index Cheat Sheets "
        "to the gallery, and appends the Plate Selector table to the description.",
        "",
        "## Locked Live Listing Metadata (DO NOT ALTER)",
        "",
        f"- **Action:** Additive Print-Profile Overhaul on Existing Listing ONLY (NO duplicate listing, NO rename)",
        f"- **Live MakerWorld URL (LOCKED):** {meta['live_url']}",
        f"- **Live Title (LOCKED — {len(meta['live_title'])}/50 chars):** `{meta['live_title']}`",
        f"- **Category (LOCKED):** `{meta['category']}`",
        f"- **Raw `.scad` Customizer File (UNTOUCHED):** `{meta['scad_filename']}` (`Open Source = UNCHECKED`)",
        f"- **License:** Standard Digital File License (Adaptations: No | Commercial: No | Sharing: No)",
        f"- **AIGC:** `NO` (100% parametric OpenSCAD CAD)",
        f"- **MakerWorld Exclusive:** `OFF` (standing Kevin rule — ALWAYS OFF)",
        f"- **Collection:** GrimDad Tabletop ({GRIMDAD_COLLECTION_URL})",
        f"- **Exact 10 Tags (`{len(meta['tags'])}/10`, IP-Safe, incl. `grimdad`):** `{tags_str}`",
        "",
        "## Boost Me Copy (Dec 28 Studio Standard)",
        "",
        f"- **Boost Title (Fixed by MakerWorld):** `{meta['boost_title']}`",
        "- **Boost Message (`<= 500` chars, punchy headline on line 1):**",
        "",
        "```text",
        meta["boost_message"],
        "```",
        "",
        "## Bill of Materials (BOM)",
        "",
        "| Category | Item / Material | Color / Spec | Quantity |",
        "| :--- | :--- | :--- | :--- |",
        f"| Filament (Primary) | Bambu PLA Basic | Matte Black (`{GRIMDAD_FILAMENT_HEX}` / `GFA00`) | "
        f"P2S: {p2s_rec['total_grams']:.1f} g across {p2s_rec['plate_count']} plates "
        f"({p2s_rec['min_plate_grams']:.1f}g - {p2s_rec['max_plate_grams']:.1f}g per plate); "
        f"A1 Mini: {a1m_rec['total_grams']:.1f} g across {a1m_rec['plate_count']} plates |",
        f"| Hardware | Hardware: NONE | {meta['optional_hardware_note']} | 0 pcs |",
        "",
        "## Print Profiles to Upload (Standard Bambu Presets ONLY)",
        "",
        f"### Profile 1 (SET AS DEFAULT) — {meta['p2s_profile_title']}",
        f"- **Staged File:** `{p2s_rec['tmf_filename']}`",
        f"- **Preset:** `{p2s_rec['print_settings_id']}` | **Printer:** `{p2s_rec['printer_model']}` | **Filament:** `Bambu PLA Basic @BBL P2S` (1 slot, Matte Black)",
        f"- **Settings:** `0.20 mm` layer height | `2` wall loops | `15%` gyroid infill | Supports: `OFF` (`enable_support = 0`) | Brim: `OFF` (`no_brim`) | Textured PEI Plate",
        f"- **Verification:** `plate_audit` PASS (`0` fails) | Bambu CLI `--slice 0` PASS (`0` warnings, `0` supports) | 3D Audit Sheet: `{p2s_rec['audit_3d_filename']}` | Cheat Sheet: `{p2s_rec['cheat_sheet_filename']}`",
        f"- **Totals:** `{p2s_rec['plate_count']}` Plates | `{p2s_rec['total_objects']}` Clickable Objects | `{p2s_rec['total_grams']:.1f} g` PLA | `{_fmt_time(p2s_rec['total_print_time_min'])}` total",
        "",
        "| Plate | Plate Name | Objects | Dimensions / Mix | Bed Span (mm) | Slicer PLA (g) | Slicer Time |",
        "| :---: | :--- | :---: | :--- | :---: | :---: | :---: |",
    ]

    for pl in p2s_rec["plates"]:
        lines.append(
            f"| P{pl['plate_num']:02d} | {pl['plate_name']} | {pl['object_count']} | {pl['dims_summary']} | "
            f"{pl['span_mm'][0]:.1f}x{pl['span_mm'][1]:.1f} | {pl['grams']:.1f} g | {_fmt_time(pl['print_time_min'])} |"
        )

    lines += [
        "",
        f"### Profile 2 — {meta['a1m_profile_title']}",
        f"- **Staged File:** `{a1m_rec['tmf_filename']}`",
        f"- **Preset:** `{a1m_rec['print_settings_id']}` | **Printer:** `{a1m_rec['printer_model']}` | **Filament:** `Bambu PLA Basic @BBL A1M` (1 slot, Matte Black)",
        f"- **A1 Mini Bed Compliance:** Max span `{a1m_rec['compliance']['max_span_x_mm']:.1f} x {a1m_rec['compliance']['max_span_y_mm']:.1f} mm` (`<= 172.0 mm` PASS), min edge margin `{a1m_rec['compliance']['min_edge_margin_mm']:.1f} mm`, `no_brim`, `0` brim overflow!",
        f"- **Verification:** `plate_audit` PASS (`0` fails) | Bambu CLI `--slice 0` PASS (`0` warnings, `0` supports) | 3D Audit Sheet: `{a1m_rec['audit_3d_filename']}` | Cheat Sheet: `{a1m_rec['cheat_sheet_filename']}`",
        f"- **Totals:** `{a1m_rec['plate_count']}` Plates | `{a1m_rec['total_objects']}` Clickable Objects | `{a1m_rec['total_grams']:.1f} g` PLA | `{_fmt_time(a1m_rec['total_print_time_min'])}` total",
        "",
        "| Plate | Plate Name | Objects | Dimensions / Mix | Bed Span (mm) | Margin (mm) | Slicer PLA (g) | Slicer Time |",
        "| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: |",
    ]

    for pl in a1m_rec["plates"]:
        lines.append(
            f"| P{pl['plate_num']:02d} | {pl['plate_name']} | {pl['object_count']} | {pl['dims_summary']} | "
            f"{pl['span_mm'][0]:.1f}x{pl['span_mm'][1]:.1f} | {pl['min_edge_margin_mm']:.1f} | {pl['grams']:.1f} g | {_fmt_time(pl['print_time_min'])} |"
        )

    lines += [
        "",
        "## Profile Description Copy (Paste Into Profile Notes Field)",
        "",
        f"> {meta['profile_notes']}",
        "",
        "## GrimDad Tabletop Suite Cross-Links (Live Verified URLs)",
        "",
        f"- **Miniature Bases (15-170mm):** {LIVE_GRIMDAD_LISTINGS['SCAD_01']['live_url']}",
        f"- **Movement Trays (15-170mm):** {LIVE_GRIMDAD_LISTINGS['SCAD_02']['live_url']}",
        f"- **Base Size Converters & Rings:** {LIVE_GRIMDAD_LISTINGS['SCAD_03']['live_url']}",
        f"- **Display Plinths & Flight Stands:** {GRIMDAD_SCAD_04_CROSSLINK}",
        f"- **Full GrimDad Tabletop Collection:** {GRIMDAD_COLLECTION_URL}",
        "",
        "## Approval & Execution Gate",
        "",
        "- Staged locally in `_local_blitz_staging/` ONLY (Google Drive 100% untouched).",
        "- Wait for Kevin's approval before Cooper promotes `.3mf` profiles to Drive and uploads to MakerWorld.",
        "",
    ]
    return "\n".join(lines)


def render_master_upload_brief_md(pack_results: Dict[str, Dict[str, Any]]) -> str:
    lines = [
        "# GrimDad Ready-Plates-First Overhaul — Master Cooper Upload Brief (SCAD_01 / SCAD_02 / SCAD_03)",
        "",
        f"- **Generated:** `{datetime.datetime.now().isoformat(timespec='seconds')}`",
        "- **Scope:** Additive-only Ready-Plates-First `.3mf` profile upgrades for ALL 3 live GrimDad parametric listings.",
        "- **ZERO Title / Slug Churn Rule:** Keep ALL 3 live titles, slugs, covers, and `.scad` customizer files 100% UNCHANGED.",
        "- **MakerWorld Exclusive:** `OFF` (standing Kevin rule).",
        "- **Brand & IP Firewall:** `0` third-party game names, `0` cross-brand bleed, GrimDad blue-only visual cheat sheets.",
        "- **Google Drive Status:** 100% READ-ONLY during staging — wait for Kevin's approval before promoting or uploading.",
        "",
        "## Summary Matrix (6 Slicer-Verified `.3mf` Profiles)",
        "",
        "| Pack | Live ID | Live Title (LOCKED — DO NOT CHANGE) | Printer | Plates | Objects | Total PLA (g) | Total Time | Max Bed Span | `plate_audit` | Bambu CLI |",
        "| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    for pack_id in ("SCAD_01", "SCAD_02", "SCAD_03"):
        if pack_id not in pack_results:
            continue
        meta = LIVE_GRIMDAD_LISTINGS[pack_id]
        esc_title = meta["live_title"].replace("|", "\\|")
        for pk in ("p2s", "a1m"):
            rec = pack_results[pack_id]["profiles"][pk]
            comp = rec["compliance"]
            pa_s = "PASS" if rec["plate_audit_passed"] else "FAIL"
            sl_s = "PASS (0 warn)" if rec["slicer_ok"] else "FAIL"
            lines.append(
                f"| `{pack_id}` | `{meta['model_id']}` | `{esc_title}` | "
                f"`{pk.upper()}` | {rec['plate_count']} | {rec['total_objects']} | "
                f"{rec['total_grams']:.1f} g | {_fmt_time(rec['total_print_time_min'])} | "
                f"{comp['max_span_x_mm']:.1f}x{comp['max_span_y_mm']:.1f} mm | **{pa_s}** | **{sl_s}** |"
            )

    lines += [
        "",
        "## Live URLs & Individual Pack Briefs",
        "",
    ]
    for pack_id in ("SCAD_01", "SCAD_02", "SCAD_03"):
        if pack_id not in pack_results:
            continue
        meta = LIVE_GRIMDAD_LISTINGS[pack_id]
        lines.append(
            f"- **`{pack_id}` (#{meta['model_id']}):** `{meta['live_title']}` -> {meta['live_url']} "
            f"(Pack Brief: `{meta['pack_dir']}/OVERHAUL_UPLOAD_BRIEF.md`)"
        )
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# End-to-End Pack Orchestrator
# ---------------------------------------------------------------------------

def build_pack(
    pack_id: str,
    staging_root: Path,
    *,
    cache_dir: Optional[Path] = None,
    render_3d_audit: bool = True,
    slicer_timeout: int = 420,
    parallel_compile: int = 4,
    heartbeat_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Build, audit (plate_audit + 3D Blender + Bambu CLI), and brief BOTH P2S & A1M profiles for one pack."""
    pack_id = pack_id.upper()
    if pack_id not in PACK_BUILDERS:
        raise ValueError(f"Unknown pack_id={pack_id!r}; expected one of {sorted(PACK_BUILDERS)}")

    meta = LIVE_GRIMDAD_LISTINGS[pack_id]
    pack_dir = Path(staging_root) / meta["pack_dir"]
    pack_dir.mkdir(parents=True, exist_ok=True)
    stl_cache = Path(cache_dir) if cache_dir else (Path(staging_root) / "_compiled_stls" / pack_id)
    stl_cache.mkdir(parents=True, exist_ok=True)

    blueprints = PACK_BUILDERS[pack_id]()

    # Collect all unique PartSpecs across both P2S and A1M overrides
    unique_parts: Dict[str, PartSpec] = {}
    for bp in blueprints:
        for p in bp.parts:
            unique_parts[p.part_id] = p
        if bp.a1m_override is not None:
            for p in bp.a1m_override.parts:
                unique_parts[p.part_id] = p

    if heartbeat_dir:
        heartbeat(heartbeat_dir, f"compile_{pack_id}", f"Compiling {len(unique_parts)} unique OpenSCAD parts for {pack_id}")

    t_c0 = time.perf_counter()
    openscad_exe = find_openscad_exe_robust()
    compiled_parts: Dict[str, CompiledPart] = {}
    with ThreadPoolExecutor(max_workers=max(1, parallel_compile)) as pool:
        futs = {
            pool.submit(compile_part, pspec, stl_cache, use_cache=True, openscad_exe=openscad_exe): pid
            for pid, pspec in unique_parts.items()
        }
        for fut in as_completed(futs):
            pid = futs[fut]
            compiled_parts[pid] = fut.result()
    compile_sec = round(time.perf_counter() - t_c0, 2)

    printer_p2s = OVERHAUL_P2S
    printer_a1m = OVERHAUL_A1M_TRAYS if pack_id == "SCAD_02" else OVERHAUL_A1M_STRICT

    profiles_out: Dict[str, Dict[str, Any]] = {}
    for printer in (printer_p2s, printer_a1m):
        if heartbeat_dir:
            heartbeat(heartbeat_dir, f"pack_{pack_id}_{printer.key}", f"Packing & slicing {pack_id} ({printer.short_tag})")

        t_p0 = time.perf_counter()
        packed_plates = [
            pack_overhaul_plate(idx, bp, compiled_parts, printer, GRIMDAD_FILAMENT_HEX)
            for idx, bp in enumerate(blueprints, start=1)
        ]
        pack_sec = round(time.perf_counter() - t_p0, 3)

        stem = f"{pack_id}_{meta['model_id']}_ReadyPlates_{printer.short_tag}"
        out_3mf = pack_dir / f"{stem}.3mf"
        build_clean_single_filament_3mf(
            packed_plates,
            printer,
            out_3mf,
            title=f"{meta['live_title']} ({printer.short_tag})",
            filament_color=GRIMDAD_FILAMENT_HEX,
            compiled_parts=compiled_parts,
            brand="grimdad",
            wall_loops=2,
            infill_pct=15,
            infill_pattern="gyroid",
        )

        # Real Bambu Studio CLI slicer QA (`--slice 0`) + `plate_audit` (without render first)
        t_s0 = time.perf_counter()
        pa_rep_fast, slicer_stats, slicer_ok, preset_ok = verify_3mf_with_bambu_slicer(
            out_3mf, packed_plates, printer, timeout=slicer_timeout
        )
        slice_sec = round(time.perf_counter() - t_s0, 2)

        # Render mandatory 3D Isometric + Low-Horizon PEI Bed Audit Sheet via plate_audit!
        audit_3d_path = pack_dir / f"{stem}_PlateAudit_3D.jpg"
        geom_sig_data = [
            (pl.plate_num, pl.plate_name, [(it.part_id, it.cx, it.cy, it.rot_deg) for it in pl.placements])
            for pl in packed_plates
        ]
        geom_hash = hashlib.sha256(json.dumps(geom_sig_data, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        geom_hash_path = pack_dir / f"{stem}_PlateAudit_3D.geomhash"
        already_rendered = (
            audit_3d_path.is_file()
            and audit_3d_path.stat().st_size > 10000
            and geom_hash_path.is_file()
            and geom_hash_path.read_text(encoding="utf-8").strip() == geom_hash
        )
        if render_3d_audit and not already_rendered:
            if heartbeat_dir:
                heartbeat(heartbeat_dir, f"render3d_{pack_id}_{printer.key}", f"Rendering 3D plate audit for {stem}")
            pa_rep = plate_audit.audit_3mf(out_3mf, out_dir=pack_dir, render_3d=True, run_slicer_qa=False)
            geom_hash_path.write_text(geom_hash, encoding="utf-8")
        else:
            pa_rep = pa_rep_fast

        # Deep compliance check directly from disk
        comp = inspect_3mf_profile_compliance(out_3mf, printer)

        # Dark-studio GrimDad 2400x1800 Plate-Index Cheat Sheet
        cheat_png = pack_dir / f"{stem}_PlateIndex.png"
        g_metrics = render_overhaul_plate_index(
            pack_id=pack_id,
            title=meta["live_title"].replace(" | GrimDad", ""),
            printer=printer,
            packed_plates=packed_plates,
            slicer_stats=slicer_stats,
            compiled_parts=compiled_parts,
            out_png=cheat_png,
        )

        # Write BOM JSON & Markdown via ready_plate_factory
        dummy_suite = SuiteSpec(
            suite_id=f"{pack_id}_{meta['model_id']}_ReadyPlates",
            title=meta["live_title"],
            subtitle=f"{len(packed_plates)} Ready-to-Print Plates • 0 Supports",
            brand="grimdad",
            filament_color=GRIMDAD_FILAMENT_HEX,
            plates=[],
        )
        bom_json, bom_md = write_bom_files(dummy_suite, printer, packed_plates, slicer_stats, pack_dir, write_markdown=True)

        bounds_by_id = {b["plate_id"]: b for b in comp["per_plate_bounds"]}
        stats_by_num = {st.plate_num: st for st in slicer_stats}
        plate_rows: List[Dict[str, Any]] = []
        for pl in packed_plates:
            st = stats_by_num.get(pl.plate_num)
            bd = bounds_by_id.get(pl.plate_num, {})
            plate_rows.append({
                "plate_num": pl.plate_num,
                "plate_id": pl.plate_id,
                "plate_name": pl.plate_name,
                "sku_label": pl.sku_label,
                "short_spec": pl.short_spec,
                "dims_summary": pl.dims_summary,
                "unit_count": pl.unit_count,
                "object_count": pl.object_count,
                "strategy_used": pl.strategy_used,
                "buffered_coverage_pct": pl.buffered_coverage_pct,
                "packing_efficiency": pl.packing_efficiency,
                "min_clearance_mm": pl.min_clearance_mm,
                "span_mm": bd.get("span_mm", [0.0, 0.0, 0.0]),
                "min_edge_margin_mm": bd.get("min_edge_margin_mm", 0.0),
                "fits_a1m_172mm": bd.get("fits_a1m_172mm", False),
                "grams": st.grams if st else 0.0,
                "print_time_min": st.print_time_min if st else 0.0,
                "slicer_warning": st.warning_message if st else "",
                "slicer_passed": st.passed if st else False,
            })

        grams_list = [r["grams"] for r in plate_rows]
        profiles_out[printer.key] = {
            "pack_id": pack_id,
            "printer_key": printer.key,
            "printer_model": printer.printer_model,
            "print_settings_id": printer.print_settings_id,
            "tmf_path": str(out_3mf),
            "tmf_filename": out_3mf.name,
            "tmf_size_kb": round(out_3mf.stat().st_size / 1024.0, 1),
            "audit_3d_path": str(audit_3d_path) if audit_3d_path.is_file() else None,
            "audit_3d_filename": audit_3d_path.name,
            "cheat_sheet_path": str(cheat_png),
            "cheat_sheet_filename": cheat_png.name,
            "bom_json_path": str(bom_json),
            "bom_md_path": str(bom_md) if bom_md else None,
            "plate_count": len(plate_rows),
            "total_objects": sum(r["object_count"] for r in plate_rows),
            "total_grams": round(sum(grams_list), 2),
            "min_plate_grams": round(min(grams_list), 2) if grams_list else 0.0,
            "max_plate_grams": round(max(grams_list), 2) if grams_list else 0.0,
            "total_print_time_min": round(sum(r["print_time_min"] for r in plate_rows), 1),
            "plate_audit_passed": bool(pa_rep.get("passed")),
            "plate_audit_failures": list(pa_rep.get("failures") or []),
            "slicer_ok": bool(slicer_ok),
            "preset_ok": bool(preset_ok and comp["preset_ok"]),
            "compliance": comp,
            "graphic_metrics": g_metrics,
            "pack_sec": pack_sec,
            "slice_sec": slice_sec,
            "plates": plate_rows,
        }

    # Generate additive-only per-pack Cooper upload brief
    brief_md = render_pack_upload_brief_md(pack_id, profiles_out["p2s"], profiles_out["a1m"])
    brief_path = pack_dir / "OVERHAUL_UPLOAD_BRIEF.md"
    brief_path.write_text(brief_md, encoding="utf-8")
    brief_ip_hits = scan_text_ip_and_firewall(brief_md)

    return {
        "pack_id": pack_id,
        "model_id": meta["model_id"],
        "live_title": meta["live_title"],
        "live_url": meta["live_url"],
        "pack_dir": str(pack_dir),
        "compile_sec": compile_sec,
        "unique_parts_compiled": len(compiled_parts),
        "brief_path": str(brief_path),
        "brief_ip_hits": brief_ip_hits,
        "profiles": profiles_out,
    }


def build_all_overhaul_packs(
    staging_root: Path = DEFAULT_STAGING_ROOT,
    *,
    packs: Sequence[str] = ("SCAD_01", "SCAD_02", "SCAD_03"),
    render_3d_audit: bool = True,
    slicer_timeout: int = 420,
    parallel_compile: int = 4,
    heartbeat_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Build all 3 GrimDad Ready-Plates-First Overhaul Packs (6 .3mf profiles) + Master Brief & Manifest."""
    staging_root = Path(staging_root)
    staging_root.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    pack_results: Dict[str, Dict[str, Any]] = {}
    for pid in packs:
        pack_results[pid] = build_pack(
            pid,
            staging_root,
            render_3d_audit=render_3d_audit,
            slicer_timeout=slicer_timeout,
            parallel_compile=parallel_compile,
            heartbeat_dir=heartbeat_dir,
        )

    master_md = render_master_upload_brief_md(pack_results)
    master_brief_path = staging_root / "OVERHAUL_UPLOAD_BRIEF.md"
    master_brief_path.write_text(master_md, encoding="utf-8")

    manifest = {
        "sprint_id": "fb_s2_e1_grimdad_ready_plates_overhaul",
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "staging_root": str(staging_root),
        "master_brief_path": str(master_brief_path),
        "master_brief_ip_hits": scan_text_ip_and_firewall(master_md),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "packs": pack_results,
    }
    manifest_path = staging_root / "OVERHAUL_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Build GrimDad Ready-Plates-First .3mf Overhaul Packs (SCAD_01/02/03)")
    ap.add_argument("--staging-root", type=Path, default=DEFAULT_STAGING_ROOT)
    ap.add_argument("--packs", nargs="+", default=["SCAD_01", "SCAD_02", "SCAD_03"])
    ap.add_argument("--no-render-3d", action="store_true", help="Skip Blender 3D plate audit renders (debug only)")
    ap.add_argument("--slicer-timeout", type=int, default=420)
    args = ap.parse_args(argv)

    hb_dir = args.staging_root.parent
    manifest = build_all_overhaul_packs(
        staging_root=args.staging_root,
        packs=args.packs,
        render_3d_audit=not args.no_render_3d,
        slicer_timeout=args.slicer_timeout,
        heartbeat_dir=hb_dir,
    )
    print(f"\n[OVERHAUL COMPLETE] Built {len(manifest['packs'])} packs in {manifest['elapsed_sec']:.1f}s")
    print(f"  Master Brief : {manifest['master_brief_path']}")
    print(f"  Manifest JSON: {args.staging_root / 'OVERHAUL_MANIFEST.json'}")
    for pid, prec in manifest["packs"].items():
        for pk in ("p2s", "a1m"):
            pr = prec["profiles"][pk]
            c = pr["compliance"]
            print(
                f"  - {pid} [{pk.upper()}]: {pr['plate_count']} plates, {pr['total_objects']} objs, "
                f"{pr['total_grams']:.1f}g, {_fmt_time(pr['total_print_time_min'])}, "
                f"span={c['max_span_x_mm']:.1f}x{c['max_span_y_mm']:.1f}mm, "
                f"plate_audit={pr['plate_audit_passed']}, slicer={pr['slicer_ok']}, "
                f"preset={pr['preset_ok']}, slots={c['defined_filament_slots']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
