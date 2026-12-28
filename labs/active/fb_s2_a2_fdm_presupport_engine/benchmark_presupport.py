#!/usr/bin/env python3
"""
Benchmark Suite for FDM Presupport Engine v1 (`benchmark_presupport.py`)
========================================================================
Builds 3 realistic procedural 28-32 mm GrimDad test miniatures that intentionally
contain real floating islands & steep overhangs (FAILING Bambu Studio CLI unsupported):
  1. `lantern_warden_hero` : Hooded lantern-warden with outstretched hanging lantern arm,
                             flowing cape with drooping hem, broadsword & pauldrons.
  2. `swamp_horror`        : Hunched swamp horror with forward-jutting jaw overhang,
                             drooping claws & rear mossy dorsal spines.
  3. `dual_weapon_scout`   : Dynamic lunging dual-weapon scout with reverse-grip dagger,
                             outstretched saber, billowing scarf & hip quiver.

Runs `fdm_presupport_forge.presupport_miniature()` on all 3, proves:
  - 3/3 FAIL real Bambu Studio CLI unsupported
  - 3/3 PASS real Bambu Studio CLI presupported (`enable_support=0`, 0 floating warnings!)
  - 0 contacts & 0 tree segments inside face/front keep-out zones
  - All meshes watertight `0/0/0/1`
  - Computes exact objective composite score `S` (0-100) + `floor_pass`
  - Exports 4-panel orthographic contact-map diagnostic PNGs and benchmark summary JSON.
"""

from __future__ import annotations

import json
import math
import re
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np

# Allow running both as module and standalone script
THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from cosplaydad.ops.forgeblitz_breaker import heartbeat

from fdm_presupport_forge import (
    PresupportConfig,
    PresupportResult,
    _make_frustum,
    presupport_miniature,
    safe_audit_stl_bambu,
)


STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a2_fdm_presupport_engine")

# GrimDad IP & VelvetCaliper firewall patterns (strictly forbidden in any generated text/JSON)
FORBIDDEN_FIREWALL_PATTERNS = [
    r"\bvelvetcaliper\b",
    r"\bcults3d\b",
    r"\bwarhammer\b",
    r"\b40k\b",
    r"\bgames\s*workshop\b",
    r"\bone\s*page\s*rules\b",
    r"\btrench\s*crusade\b",
    r"\bmork\s*borg\b",
    r"\bdungeons\s*&\s*dragons\b",
    r"\bd&d\b",
]


# ---------------------------------------------------------------------------
# 1. Realistic Procedural Miniature Builders (Watertight manifold3d)
# ---------------------------------------------------------------------------

def _limb(p0: Tuple[float, float, float], p1: Tuple[float, float, float], r0: float, r1: float, segs: int = 18) -> mf.Manifold:
    return _make_frustum(np.array(p0, dtype=np.float64), np.array(p1, dtype=np.float64), r0, r1, segs=segs, cap_start=True, cap_end=True)


def _sculpted_round_base(diameter_mm: float = 28.0, height_mm: float = 2.6) -> mf.Manifold:
    r_bot = 0.5 * diameter_mm
    r_top = r_bot - 0.85
    base = mf.Manifold.cylinder(height_mm, r_bot, r_top, 44)
    # Subtle stone rim detail on top of base
    cobble_1 = mf.Manifold.cylinder(0.65, 3.8, 3.2, 12).translate([-4.0, 2.5, height_mm - 0.15])
    cobble_2 = mf.Manifold.cylinder(0.55, 3.2, 2.8, 12).translate([4.5, -2.0, height_mm - 0.15])
    return base + cobble_1 + cobble_2


def build_mini_lantern_warden_hero() -> mf.Manifold:
    """
    Mini 1: Hooded Lantern-Warden Hero (~36 mm tall on 28 mm base, facing -Y).
    Real floating islands:
      - Outstretched right arm holding a hanging Gothic lantern (hangs down to Z ~ 15.5 mm!)
      - Left arm wielding a broadsword with pommel & extended angled blade tip
      - Billowing rear hooded cloak with twin drooping hem tips at Z ~ 7.5 mm
      - Wide shoulder pauldrons & raised cowl hood
    """
    parts: List[mf.Manifold] = []
    parts.append(_sculpted_round_base(28.0, 2.6))

    # Boots & armored legs
    parts.append(_limb((-3.2, 0.5, 2.2), (-3.0, 0.2, 13.5), 2.2, 1.9))
    parts.append(_limb((3.2, -0.5, 2.2), (3.0, -0.2, 13.5), 2.2, 1.9))
    # Foot toes facing -Y
    parts.append(_limb((-3.2, 0.5, 3.3), (-3.5, -2.6, 3.0), 1.7, 1.3))
    parts.append(_limb((3.2, -0.5, 3.3), (3.5, -3.4, 3.0), 1.7, 1.3))

    # Waist & heavy armored cuirass torso (Z=13..25)
    parts.append(mf.Manifold.cylinder(11.5, 3.9, 4.7, 24).scale([1.15, 0.82, 1.0]).translate([0.0, 0.0, 13.0]))
    # Chest armor gorget & belt buckle (front -Y detail to protect!)
    parts.append(mf.Manifold.sphere(3.6, 20).scale([1.15, 0.72, 1.05]).translate([0.0, -1.0, 20.5]))
    parts.append(mf.Manifold.cylinder(1.8, 4.4, 4.5, 24).scale([1.12, 0.86, 1.0]).translate([0.0, 0.0, 13.2]))

    # Head & deep Gothic hood facing -Y (Z=25..34.5)
    parts.append(mf.Manifold.cylinder(2.2, 2.0, 1.9, 18).translate([0.0, 0.0, 24.2]))
    parts.append(mf.Manifold.sphere(3.2, 24).translate([0.0, -0.5, 28.8]))
    # Hood outer cowl sweeping slightly back & peaked at top
    parts.append(_limb((0.0, 0.6, 25.5), (0.0, 2.2, 33.8), 4.1, 1.4, segs=22))
    parts.append(mf.Manifold.sphere(3.7, 22).scale([1.05, 1.0, 1.15]).translate([0.0, 0.5, 29.2]))

    # Wide shoulder pauldrons
    parts.append(mf.Manifold.sphere(2.9, 20).scale([1.15, 1.05, 0.85]).translate([-5.8, 0.2, 23.6]))
    parts.append(mf.Manifold.sphere(2.9, 20).scale([1.15, 1.05, 0.85]).translate([5.8, -0.2, 23.6]))

    # RIGHT ARM (+X): Outstretched sideways & slightly forward holding a HANGING GOTHIC LANTERN!
    parts.append(_limb((5.5, -0.2, 23.0), (10.5, -2.5, 22.8), 1.65, 1.35))
    parts.append(_limb((10.5, -2.5, 22.8), (14.2, -4.2, 24.2), 1.35, 1.15))
    # Fist + lantern bail hook
    parts.append(mf.Manifold.sphere(1.45, 16).translate([14.4, -4.3, 24.2]))
    parts.append(_limb((14.4, -4.3, 24.0), (14.6, -4.5, 20.6), 0.72, 0.72))
    # Hanging Gothic Lantern body (HUGE REAL FLOATING ISLAND at Z=14.8..21.0!)
    parts.append(mf.Manifold.cylinder(1.5, 2.4, 1.2, 6).translate([14.6, -4.5, 19.6]))  # lantern roof
    parts.append(mf.Manifold.cylinder(3.6, 2.0, 2.2, 6).translate([14.6, -4.5, 16.1]))  # lantern cage
    parts.append(mf.Manifold.cylinder(1.4, 0.8, 2.1, 6).translate([14.6, -4.5, 14.8]))  # bottom finial tip!

    # LEFT ARM (-X): Outstretched wielding a heavy broadsword pointing out-and-down
    parts.append(_limb((-5.5, 0.2, 23.0), (-9.8, -1.0, 20.5), 1.65, 1.35))
    parts.append(_limb((-9.8, -1.0, 20.5), (-12.8, -3.0, 19.5), 1.35, 1.15))
    parts.append(mf.Manifold.sphere(1.45, 16).translate([-13.0, -3.1, 19.5]))
    # Sword pommel (hanging down below hand -> floating island!)
    parts.append(_limb((-13.0, -3.1, 19.5), (-12.5, -2.4, 15.8), 0.75, 0.95))
    # Sword crossguard & thick heroic blade extending outward & upward-forward
    parts.append(_limb((-14.6, -2.2, 20.4), (-11.2, -4.2, 20.4), 0.75, 0.75))
    parts.append(_limb((-13.0, -3.1, 20.2), (-16.8, -6.5, 28.8), 1.15, 0.65))

    # FLOWING REAR CAPE (+Y): Billows backward with drooping hem lobes hanging at Z=7.2 mm!
    parts.append(_limb((0.0, 3.0, 24.5), (0.0, 8.8, 13.5), 4.6, 5.8, segs=22).scale([1.2, 0.45, 1.0]).translate([0.0, 3.2, 0.0]))
    # Twin dramatic cape hem tails (floating islands at Z ~ 7.5 mm!)
    parts.append(_limb((-3.8, 7.6, 15.5), (-6.0, 10.6, 8.0), 2.4, 1.25))
    parts.append(_limb((3.8, 7.6, 15.5), (6.0, 10.6, 8.2), 2.4, 1.25))
    parts.append(_limb((0.0, 7.8, 15.0), (0.0, 11.4, 7.2), 2.8, 1.35))

    mini = mf.Manifold.batch_boolean(parts, mf.OpType.Add)
    zclip = mf.Manifold.cube([200.0, 200.0, 200.0]).translate([-100.0, -100.0, 0.0])
    mini = mini ^ zclip
    comps = mini.decompose()
    return max(comps, key=lambda c: abs(float(c.volume())))


def build_mini_swamp_horror() -> mf.Manifold:
    """
    Mini 2: Hunched Swamp Horror (~37 mm tall on 32 mm base, facing -Y).
    Real floating islands & critical orientation test:
      - Forward-jutting monstrous JAW / SNOUT overhang facing -Y (Z=21..27 mm):
        severe front overhang at 0 deg, becomes self-supporting when tilted 35-45 deg back!
      - Two heavy drooping clawed forelimbs extending out/down to Z ~ 9.5 mm (massive floating islands!)
      - Hunched spiny bog-carapace with overhanging mossy dorsal ridge
    """
    parts: List[mf.Manifold] = []
    parts.append(_sculpted_round_base(32.0, 2.8))

    # Squat muscular hind legs
    parts.append(_limb((-5.0, 2.2, 2.3), (-5.5, 1.5, 12.0), 2.9, 2.6))
    parts.append(_limb((5.0, 2.2, 2.3), (5.5, 1.5, 12.0), 2.9, 2.6))
    parts.append(_limb((-5.2, 2.0, 3.5), (-6.0, -1.8, 3.2), 2.1, 1.5))
    parts.append(_limb((5.2, 2.0, 3.5), (6.0, -1.8, 3.2), 2.1, 1.5))

    # Hunched bulbous torso leaning forward toward -Y (Z=10..33)
    parts.append(mf.Manifold.sphere(7.2, 26).scale([1.08, 1.15, 1.18]).translate([0.0, 1.8, 19.5]))
    # Massive upper shoulder hump (tallest point ~36.5 mm)
    parts.append(mf.Manifold.sphere(6.6, 26).scale([1.15, 1.18, 1.12]).translate([0.0, 3.4, 27.5]))
    # Lower belly / haunches bridging cleanly to hips
    parts.append(_limb((-4.8, 1.5, 11.5), (0.0, 1.8, 17.5), 2.9, 5.2))
    parts.append(_limb((4.8, 1.5, 11.5), (0.0, 1.8, 17.5), 2.9, 5.2))

    # FORWARD-JUTTING MONSTROUS HEAD & JAW OVERHANG (facing -Y, Z=21..28 mm!)
    # Upper cranium jutting forward
    parts.append(_limb((0.0, 1.5, 26.2), (0.0, -6.4, 25.0), 4.4, 3.0))
    # Prominent lower jaw overhang (creates real front overhang at 0 deg; clears at 35-45 deg tilt!)
    parts.append(_limb((0.0, -0.5, 22.8), (0.0, -7.2, 22.6), 3.6, 2.1))
    # Brow horns sweeping up-back
    parts.append(_limb((-2.2, -3.2, 27.5), (-4.0, -1.5, 32.2), 1.1, 0.55))
    parts.append(_limb((2.2, -3.2, 27.5), (4.0, -1.5, 32.2), 1.1, 0.55))

    # DROOPING CLAWED ARMS (MASSIVE REAL FLOATING ISLANDS!)
    # Left drooping arm (-X) reaching out & hanging down to Z ~ 9.8 mm
    parts.append(_limb((-5.8, 0.8, 25.5), (-11.8, -2.5, 21.0), 2.7, 2.2))
    parts.append(_limb((-11.8, -2.5, 21.0), (-13.6, -5.2, 13.5), 2.1, 1.7))
    # Three hanging scythe talons on left hand (floating island tips at Z ~ 9.2 mm!)
    parts.append(_limb((-13.6, -5.2, 13.5), (-15.0, -6.2, 9.4), 1.0, 0.55))
    parts.append(_limb((-13.6, -5.2, 13.5), (-12.2, -6.8, 9.8), 1.0, 0.55))

    # Right drooping arm (+X) reaching out & hanging down to Z ~ 10.2 mm
    parts.append(_limb((5.8, 0.8, 25.5), (12.2, -1.8, 22.0), 2.7, 2.2))
    parts.append(_limb((12.2, -1.8, 22.0), (13.8, -4.5, 14.0), 2.1, 1.7))
    parts.append(_limb((13.8, -4.5, 14.0), (15.2, -5.5, 10.0), 1.0, 0.55))
    parts.append(_limb((13.8, -4.5, 14.0), (12.4, -6.2, 10.4), 1.0, 0.55))

    # Rear overhanging bog-tendrils / carapace plates (+Y)
    parts.append(_limb((0.0, 7.5, 23.0), (0.0, 12.0, 14.5), 2.8, 1.3))
    parts.append(_limb((-3.5, 7.0, 24.5), (-5.2, 11.2, 16.5), 1.9, 1.0))
    parts.append(_limb((3.5, 7.0, 24.5), (5.2, 11.2, 16.5), 1.9, 1.0))

    mini = mf.Manifold.batch_boolean(parts, mf.OpType.Add)
    zclip = mf.Manifold.cube([200.0, 200.0, 200.0]).translate([-100.0, -100.0, 0.0])
    mini = mini ^ zclip
    comps = mini.decompose()
    return max(comps, key=lambda c: abs(float(c.volume())))


def build_mini_dual_weapon_scout() -> mf.Manifold:
    """
    Mini 3: Dynamic Dual-Weapon Scout (~33 mm tall on 25 mm base, facing -Y).
    Real floating islands:
      - Outstretched right arm with reverse-grip curved dagger pointing down & out (floating tip at Z ~ 12.5 mm!)
      - Outstretched left arm with forward-swept saber & hanging knuckle pommel (floating tip at Z ~ 15.0 mm!)
      - Billowing side-swept scout scarf/cloak streaming backward (+Y/+X) with drooping tail tip
      - Rear hip quiver & dynamic lunging stance
    """
    parts: List[mf.Manifold] = []
    parts.append(_sculpted_round_base(25.0, 2.4))

    # Dynamic lunging legs (front left foot planted forward, rear right foot bracing back)
    parts.append(_limb((-2.8, -3.5, 2.1), (-2.5, -1.2, 12.8), 1.9, 1.75))
    parts.append(_limb((3.2, 3.8, 2.1), (2.2, 1.2, 12.8), 1.9, 1.75))
    parts.append(_limb((-2.8, -3.5, 3.0), (-3.0, -6.0, 2.8), 1.45, 1.1))

    # Athletic leaning torso (Z=12..23.5)
    parts.append(_limb((0.0, 0.2, 12.2), (0.0, -0.8, 23.2), 3.2, 3.8))
    parts.append(mf.Manifold.sphere(3.1, 20).scale([1.15, 0.78, 1.0]).translate([0.0, -1.0, 19.8]))

    # Scout head + hooded mask/bandana facing -Y (Z=24..31.8)
    parts.append(mf.Manifold.cylinder(2.0, 1.6, 1.55, 16).translate([0.0, -0.8, 23.0]))
    parts.append(mf.Manifold.sphere(2.85, 22).translate([0.0, -1.0, 27.6]))
    # Sleek forward visor/hood peak
    parts.append(_limb((0.0, 0.2, 28.0), (0.0, 2.2, 31.2), 3.1, 1.4))

    # RIGHT ARM (+X): Swept outward holding a REVERSE-GRIP DAGGER pointing down-back!
    parts.append(_limb((3.6, -0.6, 22.0), (8.6, 1.2, 20.6), 1.45, 1.2))
    parts.append(_limb((8.6, 1.2, 20.6), (12.2, 0.2, 19.6), 1.2, 1.05))
    parts.append(mf.Manifold.sphere(1.25, 16).translate([12.4, 0.1, 19.6]))
    # Reverse-grip dagger blade hanging down to Z ~ 12.2 mm (SHARP FLOATING ISLAND!)
    parts.append(_limb((12.4, 0.1, 19.6), (14.4, 2.6, 12.4), 1.05, 0.55))
    # Upper pommel stub
    parts.append(_limb((12.4, 0.1, 19.6), (11.6, -0.6, 21.8), 0.75, 0.65))

    # LEFT ARM (-X): Extended outward-forward holding a SABER with hanging guard/pommel!
    parts.append(_limb((-3.6, -0.8, 22.0), (-8.5, -2.2, 21.5), 1.45, 1.2))
    parts.append(_limb((-8.5, -2.2, 21.5), (-12.5, -4.5, 21.2), 1.2, 1.05))
    parts.append(mf.Manifold.sphere(1.25, 16).translate([-12.6, -4.6, 21.2]))
    # Hanging saber pommel + guard knuckle (floating island at Z ~ 16.5 mm!)
    parts.append(_limb((-12.6, -4.6, 21.2), (-12.2, -3.8, 16.8), 0.85, 0.85))
    # Forward-outward curved saber blade
    parts.append(_limb((-12.6, -4.6, 21.6), (-16.8, -8.5, 25.4), 1.0, 0.55))

    # BILLOWING SCOUT SCARF / CLOAK streaming to +Y/+X (floating tail tip at Z ~ 11.2 mm!)
    parts.append(_limb((0.5, 1.8, 24.0), (5.5, 7.8, 17.8), 2.6, 2.1))
    parts.append(_limb((5.5, 7.8, 17.8), (8.8, 11.6, 11.5), 2.1, 1.15))

    # Rear hip quiver (+Y/-X overhang)
    parts.append(_limb((-2.2, 2.8, 15.5), (-5.2, 6.2, 11.8), 1.5, 1.2))
    parts.append(_limb((-2.2, 2.8, 15.5), (-0.8, 4.4, 21.5), 1.4, 1.4))

    mini = mf.Manifold.batch_boolean(parts, mf.OpType.Add)
    zclip = mf.Manifold.cube([200.0, 200.0, 200.0]).translate([-100.0, -100.0, 0.0])
    mini = mini ^ zclip
    comps = mini.decompose()
    return max(comps, key=lambda c: abs(float(c.volume())))


BENCHMARK_MINIS = [
    ("lantern_warden_hero", build_mini_lantern_warden_hero, "#5B6B7C"),
    ("swamp_horror", build_mini_swamp_horror, "#5A6E58"),
    ("dual_weapon_scout", build_mini_dual_weapon_scout, "#6E655A"),
]


# ---------------------------------------------------------------------------
# 2. Objective Composite Score `S` (0-100) + Hard Floor Gate Evaluator
# ---------------------------------------------------------------------------

def _check_3mf_integrity(path_3mf: Path) -> Tuple[bool, List[str]]:
    """Verify standard Bambu preset, supports OFF, and intact linked filament-slot arrays."""
    issues: List[str] = []
    if not path_3mf or not path_3mf.exists():
        return False, ["3mf_missing"]
    with zipfile.ZipFile(path_3mf, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        if str(ps.get("enable_support", "1")) != "0":
            issues.append(f"enable_support={ps.get('enable_support')!r} != '0'")
        preset = str(ps.get("print_settings_id", ""))
        if "0.20mm Standard @BBL" not in preset:
            issues.append(f"non_standard_preset={preset!r}")
        # Linked filament array length invariant (Bambu Studio 02.08.02.61 schema — prevents OOM!)
        fc = ps.get("filament_colour", [])
        n_fil = len(fc) if isinstance(fc, list) else 0
        if n_fil < 1:
            issues.append("filament_colour_empty")
        for key in (
            "filament_type",
            "filament_vendor",
            "filament_ids",
            "filament_settings_id",
            "nozzle_temperature_range_high",
            "nozzle_temperature_range_low",
        ):
            arr = ps.get(key)
            if isinstance(arr, list) and len(arr) != n_fil:
                issues.append(f"filament_slot_array_mismatch:{key}({len(arr)}!={n_fil})")
        fsi = ps.get("filament_self_index", [])
        n_var = len(fsi) if isinstance(fsi, list) else 0
        if n_var > 0:
            if n_fil > 0 and (n_var % n_fil != 0):
                issues.append(f"filament_self_index_not_multiple:{n_var}%{n_fil}")
            for key in ("nozzle_temperature", "filament_flow_ratio", "filament_max_volumetric_speed"):
                arr = ps.get(key)
                if isinstance(arr, list) and len(arr) != n_var:
                    issues.append(f"filament_variant_array_mismatch:{key}({len(arr)}!={n_var})")
    return len(issues) == 0, issues


def _check_firewall_clean(text: str) -> List[str]:
    hits = []
    for pat in FORBIDDEN_FIREWALL_PATTERNS:
        if re.search(pat, text, flags=re.IGNORECASE):
            hits.append(pat)
    return hits


def evaluate_benchmark_suite(
    out_dir: Path = STAGING_DIR,
    config: PresupportConfig | None = None,
) -> Dict[str, Any]:
    """
    Run full end-to-end benchmark across all 3 procedural miniatures and compute
    the exact objective composite score `S` (0-100) and `floor_pass`.
    """
    cfg = config or PresupportConfig()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    per_mini_reports: List[Dict[str, Any]] = []

    bambu_pass_flags: List[float] = []
    front_scores: List[float] = []
    tree_scores: List[float] = []
    mass_brace_scores: List[float] = []
    dual_diag_scores: List[float] = []

    floor_failures: List[str] = []

    for mini_name, builder_fn, col_hex in BENCHMARK_MINIS:
        heartbeat(out_dir, f"benchmark_{mini_name}", f"Building & auditing {mini_name}")
        mini_m = builder_fn()

        # Run full presupport pipeline
        mini_out_dir = out_dir / mini_name
        res: PresupportResult = presupport_miniature(
            mini_m,
            name=mini_name,
            out_dir=mini_out_dir,
            config=cfg,
            filament_hex=col_hex,
        )

        # Verify UNSUPPORTED STL genuinely FAILS real Bambu Studio CLI!
        assert res.unsupported_stl is not None
        unsup_warn = safe_audit_stl_bambu(res.unsupported_stl, label=f"{mini_name}_unsup", timeout=45, retries=2)
        unsup_failed_as_expected = bool(unsup_warn) and (not unsup_warn.startswith("SLICER_TIMEOUT"))

        presup_passed_bambu = bool(res.bambu_presupported_ok)
        sup_only_passed_bambu = bool(res.bambu_supports_only_ok)

        # Watertight 0/0/0/1 check on BOTH unsupported & presupported STLs
        wt_p = res.watertight_presupported or {}
        wt_u = res.watertight_unsupported or {}
        wt_p_ok = (
            bool(wt_p.get("is_closed_manifold"))
            and int(wt_p.get("open_edges", 1)) == 0
            and int(wt_p.get("nonmanifold_edges", 1)) == 0
            and int(wt_p.get("degenerate_tris", 1)) == 0
            and int(wt_p.get("islands", 0)) == 1
        )
        wt_u_ok = (
            bool(wt_u.get("is_closed_manifold"))
            and int(wt_u.get("open_edges", 1)) == 0
            and int(wt_u.get("nonmanifold_edges", 1)) == 0
            and int(wt_u.get("degenerate_tris", 1)) == 0
            and int(wt_u.get("islands", 0)) == 1
        )

        # Hard floor gate checks
        if not unsup_failed_as_expected:
            floor_failures.append(f"{mini_name}: unsupported STL did NOT fail Bambu CLI (must have real floating islands!)")
        if not presup_passed_bambu:
            floor_failures.append(f"{mini_name}: presupported .3mf FAILED Bambu CLI ({res.bambu_presupported_warnings})")
        if res.tree.contacts_in_keepout > 0 or res.tree.tree_segments_in_keepout > 0:
            floor_failures.append(
                f"{mini_name}: keep-out violation (contacts={res.tree.contacts_in_keepout}, segs={res.tree.tree_segments_in_keepout})"
            )
        if not wt_p_ok or not wt_u_ok:
            floor_failures.append(f"{mini_name}: watertight 0/0/0/1 fail (presup={wt_p}, unsup={wt_u})")
        if res.tree.support_mass_ratio >= cfg.max_support_mass_ratio:
            floor_failures.append(f"{mini_name}: support_mass_ratio={res.tree.support_mass_ratio:.3f} >= 0.35")

        # --- Sub-score 1: bambu_slicer_zero_floating_pass_rate (weight 30) ---
        b_score = 1.0 if (unsup_failed_as_expected and presup_passed_bambu) else 0.0
        bambu_pass_flags.append(b_score)

        # --- Sub-score 2: face_front_zero_scar_protection_score (weight 25) ---
        if res.tree.contacts_in_keepout > 0 or res.tree.tree_segments_in_keepout > 0:
            f_score = 0.0
        else:
            oh_b = res.tilt.front_overhang_before_mm2
            oh_a = res.tilt.front_overhang_after_mm2
            elim = 1.0 if oh_a <= 0.10 else max(0.0, 1.0 - oh_a / max(oh_b, 1e-6))
            clr_s = min(1.0, res.tree.min_keepout_clearance_mm / 1.50)
            f_score = 0.60 + 0.25 * elim + 0.15 * clr_s
        front_scores.append(f_score)

        # --- Sub-score 3: tree_printability_and_overhang_compliance (weight 20) ---
        angled = [s for s in res.tree.segments if s.kind in ("trunk", "branch", "brace")]
        seg_ang_ok_frac = (
            sum(1 for s in angled if s.angle_from_vertical_deg <= 42.0) / len(angled)
            if angled
            else 1.0
        )
        mesh_oh_s = max(0.0, 1.0 - (res.support_mesh_overhang_gt45_pct / 15.0))
        tree_slicer_s = 1.0 if (sup_only_passed_bambu and bool(res.plate_audit_ok)) else (0.5 if sup_only_passed_bambu or res.plate_audit_ok else 0.0)
        t_score = 0.40 * seg_ang_ok_frac + 0.35 * mesh_oh_s + 0.25 * tree_slicer_s
        tree_scores.append(t_score)

        # --- Sub-score 4: support_mass_efficiency_and_bracing_score (weight 15) ---
        mr = res.tree.support_mass_ratio
        if mr >= 0.35:
            mass_s = 0.0
        elif mr <= 0.22:
            mass_s = 1.0
        else:
            mass_s = 1.0 - 0.70 * ((mr - 0.22) / 0.13)

        n_tall = len(res.tree.tall_trunk_ids)
        n_braced_tall = sum(1 for tid in res.tree.tall_trunk_ids if tid in res.tree.braced_trunk_ids)
        brace_s = (n_braced_tall / n_tall) if n_tall > 0 else 1.0
        mb_score = 0.55 * mass_s + 0.45 * brace_s
        mass_brace_scores.append(mb_score)

        # --- Sub-score 5: dual_output_3mf_and_diagnostics_score (weight 10) ---
        tmf_ok, tmf_issues = _check_3mf_integrity(res.presupported_3mf)
        png_ok = bool(res.contact_map_png and res.contact_map_png.exists() and res.contact_map_png.stat().st_size > 20_000)
        rep_text = res.report_json.read_text(encoding="utf-8") if (res.report_json and res.report_json.exists()) else ""
        fw_hits = _check_firewall_clean(rep_text)
        if fw_hits:
            floor_failures.append(f"{mini_name}: IP/VelvetCaliper firewall hit: {fw_hits}")
        d_score = (
            (0.25 if wt_u_ok else 0.0)
            + (0.25 if (wt_p_ok and tmf_ok and bool(res.plate_audit_ok)) else 0.0)
            + (0.25 if png_ok else 0.0)
            + (0.25 if (bool(rep_text) and len(fw_hits) == 0) else 0.0)
        )
        dual_diag_scores.append(d_score)

        per_mini_reports.append(
            {
                "name": mini_name,
                "optimal_tilt_deg": res.tilt.optimal_tilt_deg,
                "unsupported_bambu_warning": unsup_warn,
                "unsupported_failed_as_expected": unsup_failed_as_expected,
                "presupported_bambu_ok": presup_passed_bambu,
                "presupported_bambu_warnings": res.bambu_presupported_warnings,
                "supports_only_bambu_ok": sup_only_passed_bambu,
                "plate_audit_ok": res.plate_audit_ok,
                "plate_audit_failures": res.plate_audit_failures,
                "watertight_presupported_ok": wt_p_ok,
                "watertight_unsupported_ok": wt_u_ok,
                "contacts_total": len(res.tree.contacts),
                "contacts_in_keepout": res.tree.contacts_in_keepout,
                "tree_segments_in_keepout": res.tree.tree_segments_in_keepout,
                "min_keepout_clearance_mm": res.tree.min_keepout_clearance_mm,
                "front_overhang_before_mm2": res.tilt.front_overhang_before_mm2,
                "front_overhang_after_mm2": res.tilt.front_overhang_after_mm2,
                "max_tree_angle_deg": res.tree.max_tree_angle_deg,
                "support_mesh_overhang_gt45_pct": res.support_mesh_overhang_gt45_pct,
                "support_mass_ratio": res.tree.support_mass_ratio,
                "tall_trunks_count": n_tall,
                "braced_tall_trunks_count": n_braced_tall,
                "adaptive_passes_used": res.adaptive_passes_used,
                "tmf_integrity_ok": tmf_ok,
                "tmf_issues": tmf_issues,
                "contact_map_png": str(res.contact_map_png),
                "presupported_3mf": str(res.presupported_3mf),
                "unsupported_stl": str(res.unsupported_stl),
                "subscores": {
                    "bambu_pass": round(b_score, 4),
                    "front_protection": round(f_score, 4),
                    "tree_printability": round(t_score, 4),
                    "mass_and_bracing": round(mb_score, 4),
                    "dual_output_and_diag": round(d_score, 4),
                },
            }
        )

    c1 = float(np.mean(bambu_pass_flags))
    c2 = float(np.mean(front_scores))
    c3 = float(np.mean(tree_scores))
    c4 = float(np.mean(mass_brace_scores))
    c5 = float(np.mean(dual_diag_scores))

    S = round(30.0 * c1 + 25.0 * c2 + 20.0 * c3 + 15.0 * c4 + 10.0 * c5, 3)

    summary = {
        "composite_score_S": S,
        "floor_pass_benchmark": len(floor_failures) == 0,
        "floor_failures": floor_failures,
        "components": {
            "bambu_slicer_zero_floating_pass_rate": round(c1, 4),
            "face_front_zero_scar_protection_score": round(c2, 4),
            "tree_printability_and_overhang_compliance": round(c3, 4),
            "support_mass_efficiency_and_bracing_score": round(c4, 4),
            "dual_output_3mf_and_diagnostics_score": round(c5, 4),
        },
        "weighted_points": {
            "bambu_30": round(30.0 * c1, 2),
            "front_25": round(25.0 * c2, 2),
            "tree_20": round(20.0 * c3, 2),
            "mass_brace_15": round(15.0 * c4, 2),
            "dual_diag_10": round(10.0 * c5, 2),
        },
        "minis": per_mini_reports,
    }
    summary_path = out_dir / "benchmark_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    rep = evaluate_benchmark_suite(STAGING_DIR)
    print(json.dumps(rep, indent=2))
    sys.exit(0 if rep["floor_pass_benchmark"] else 1)
