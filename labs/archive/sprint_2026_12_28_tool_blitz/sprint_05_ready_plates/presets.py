#!/usr/bin/env python3
"""
Built-In Ready-Plate Factory Presets (`presets.py`)
===================================================
Production parametric suites for `@CosplayDad3D` / `GrimDad`:
  1. `GRIMDAD_ROUND_BASES`     : 25 / 28.5 / 32 / 40 / 50 / 60 / 80 / 100 mm rounds
                                 compiled from real `01_universal_miniature_bases2026.scad`
  2. `GRIMDAD_CONVERTER_RINGS` : 25->28.5, 25->32, 32->40, 40->50 mm adapter rings
                                 compiled from real `03_base_size_converters.scad`
  3. `COSPLAY_STRAP_HARDWARE`  : Python `manifold3d` 20mm / 25mm / 38mm triglides,
                                 D-rings & quick-release buckles stamped with full
                                 `COSPLAY / DAD 3D` (>= 20mm) Primary Armorer's Shield!
  4. `GRIMDAD_MOVEMENT_TRAYS`  : Bonus squad trays from `02_parametric_movement_trays.scad`
"""

from __future__ import annotations

import functools
import tempfile
from pathlib import Path
from typing import List

import manifold3d as mf
import numpy as np
import trimesh
from shapely.geometry import Point, box
from shapely.ops import unary_union

from cosplaydad.cad.maker_mark import write_vgroove_cutter_stl
from cosplaydad.cad.mask_buckle import build_side_release_buckle, extrude_beveled_slab, rrect
from cosplaydad.config import find_drive_root

try:
    from .ready_plate_factory import PartSpec, PlateSpec, SuiteSpec
except ImportError:
    from ready_plate_factory import PartSpec, PlateSpec, SuiteSpec


# ---------------------------------------------------------------------------
# Read-Only Google Drive OpenSCAD Source Resolvers
# ---------------------------------------------------------------------------

def _tabletop_suite_dir() -> Path:
    return find_drive_root() / "07_Universal_Tabletop_Base_And_Tray_Suite"


def _bases_scad_path() -> Path:
    return _tabletop_suite_dir() / "01_Universal_Miniature_Bases" / "01_universal_miniature_bases2026.scad"


def _trays_scad_path() -> Path:
    return _tabletop_suite_dir() / "02_Parametric_Movement_Trays" / "02_parametric_movement_trays.scad"


def _converters_scad_path() -> Path:
    return _tabletop_suite_dir() / "03_Base_Size_Converters" / "03_base_size_converters.scad"


# ---------------------------------------------------------------------------
# Python `manifold3d` Parametric Cosplay Strap Hardware Builders
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=8)
def _cached_shield_cutter_manifold(shield_width_mm: float) -> mf.Manifold:
    """
    Generate and cache the full `COSPLAY / DAD 3D` Primary Armorer's Shield V-groove
    boolean cutter (`>= 20.0 mm`, NEVER retired `CD3D`).
    """
    if shield_width_mm < 20.0:
        raise ValueError(f"Foundry Maker's Mark shield must be >= 20.0 mm (got {shield_width_mm}).")
    with tempfile.TemporaryDirectory(prefix="cd3d_mark_") as td:
        c_stl = Path(td) / f"shield_{shield_width_mm:.1f}.stl"
        write_vgroove_cutter_stl(
            c_stl,
            kind="full",
            shield_width_mm=float(shield_width_mm),
            max_depth_mm=0.50,
            grid_step_mm=0.18,
        )
        tm = trimesh.load(str(c_stl), force="mesh")
        return mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            )
        )


def build_cosplay_triglide(strap_w_mm: float) -> mf.Manifold:
    """Heavy-duty flat-printable cosplay webbing triglide slider (0 supports, 45-deg chamfers)."""
    slot_w = strap_w_mm + 1.4
    bar_w = max(3.6, 0.14 * strap_w_mm)
    slot_t = max(4.2, 0.16 * strap_w_mm)
    wall = max(3.8, 0.15 * strap_w_mm)
    outer_w = slot_w + 2.0 * wall
    outer_l = 2.0 * slot_t + 3.0 * bar_w
    h = max(4.4, min(6.2, 3.6 + 0.06 * strap_w_mm))

    outer = rrect(0.0, 0.0, outer_l, outer_w, min(3.5, wall * 0.85))
    s_dx = 0.5 * (bar_w + slot_t)
    s1 = rrect(-s_dx, 0.0, slot_t, slot_w, min(1.4, slot_t * 0.35))
    s2 = rrect(+s_dx, 0.0, slot_t, slot_w, min(1.4, slot_t * 0.35))
    body_2d = outer.difference(s1).difference(s2)
    return extrude_beveled_slab(body_2d, 0.0, h, ch_bot=0.45, ch_top=0.45)


def build_cosplay_dring(strap_w_mm: float) -> mf.Manifold:
    """Heavy-duty flat-back cosplay armor D-ring (0 supports, 45-deg chamfers)."""
    inner_w = strap_w_mm + 1.6
    wall = max(4.2, 0.16 * strap_w_mm)
    h = max(4.6, min(6.6, 3.8 + 0.065 * strap_w_mm))
    r_in = 0.5 * inner_w
    r_out = r_in + wall
    straight_d = max(5.0, 0.24 * strap_w_mm)

    arch_out = Point(0.0, 0.0).buffer(r_out, quad_segs=32).intersection(
        box(0.0, -r_out - 1.0, r_out + 1.0, r_out + 1.0)
    )
    outer = unary_union([arch_out, box(-straight_d, -r_out, 0.5, r_out)]).buffer(-1.2, quad_segs=12).buffer(+1.2, quad_segs=12)

    arch_in = Point(0.0, 0.0).buffer(r_in, quad_segs=32).intersection(
        box(0.0, -r_in - 1.0, r_in + 1.0, r_in + 1.0)
    )
    inner = unary_union([arch_in, box(-(straight_d - wall), -r_in, 0.5, r_in)]).buffer(-0.6, quad_segs=10).buffer(+0.6, quad_segs=10)

    body_2d = outer.difference(inner)
    return extrude_beveled_slab(body_2d, 0.0, h, ch_bot=0.45, ch_top=0.45)


def build_cosplay_buckle_male(strap_slot_mm: float) -> mf.Manifold:
    """Compliant long-lever Fastex quick-release buckle Male Plug (from studio `mask_buckle` v2.0)."""
    res = build_side_release_buckle(strap_w=strap_slot_mm, top_strap_hub=False)
    return res["male_print"]


def build_cosplay_buckle_female_stamped(strap_slot_mm: float, shield_width_mm: float) -> mf.Manifold:
    """
    Compliant quick-release buckle Female Socket with full `COSPLAY / DAD 3D`
    Primary Armorer's Shield (`>= 20.0 mm`) V-groove debossed cleanly onto the flat roof!
    """
    res = build_side_release_buckle(strap_w=strap_slot_mm, top_strap_hub=False)
    fem: mf.Manifold = res["female_print"]
    fbb = fem.bounding_box()
    cutter = _cached_shield_cutter_manifold(float(shield_width_mm))
    # Female solid roof covers X=[0..31.4], Y=[-11..+11] (for 20mm+) -> centered cleanly at X=15.2, Y=0
    return fem - cutter.translate([15.2, 0.0, float(fbb[5])])


# ---------------------------------------------------------------------------
# Suite 1: GRIMDAD_ROUND_BASES (8 Standard Wargaming Diameters)
# ---------------------------------------------------------------------------

def make_grimdad_round_bases_suite() -> SuiteSpec:
    scad = _bases_scad_path()
    diameters = [
        ("25", "25mm"),
        ("28.5", "28.5mm"),
        ("32", "32mm"),
        ("40", "40mm"),
        ("50", "50mm"),
        ("60", "60mm"),
        ("80", "80mm"),
        ("100", "100mm"),
    ]
    plates: List[PlateSpec] = []
    for preset_str, lbl in diameters:
        d_val = float(preset_str)
        pid = f"Base_Round_{lbl.replace('.', 'p')}"
        plates.append(
            PlateSpec(
                plate_id=pid,
                sku_label=f"{lbl} Round Bases",
                short_spec=f"Dia {lbl} x 3.8mm H (PEI Top)",
                unit_noun="pcs",
                parts=[
                    PartSpec(
                        part_id=pid,
                        display_name=f"{lbl} Beveled Round Base",
                        source="openscad",
                        scad_path=scad,
                        scad_params={
                            "cli_preview": True,
                            "quantity": 1,
                            "base_shape": "round",
                            "round_preset": preset_str,
                            "rim_style": "beveled",
                            "hollow_underside": True,
                            "print_orientation": "auto_pei",
                            "curve_resolution": 72,
                        },
                        shape_hint="circle",
                        nominal_diameter_mm=d_val,
                    )
                ],
            )
        )
    return SuiteSpec(
        suite_id="GRIMDAD_ROUND_BASES",
        title="GrimDad Round Bases Pack",
        subtitle="8 Ready-to-Print Wargaming Sizes (25mm - 100mm) • Hollow Beveled • Zero Supports",
        brand="grimdad",
        filament_color="#2F353B",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


# ---------------------------------------------------------------------------
# Suite 2: GRIMDAD_CONVERTER_RINGS (4 Classic Tabletop Base Size Upgrades)
# ---------------------------------------------------------------------------

def make_grimdad_converter_rings_suite() -> SuiteSpec:
    scad = _converters_scad_path()
    conversions = [
        ("u_25_285", "25to28p5", "25->28.5mm", "25 to 28.5mm", 28.5),
        ("u_25_32",  "25to32",   "25->32mm",   "25 to 32mm",   32.0),
        ("u_32_40",  "32to40",   "32->40mm",   "32 to 40mm",   40.0),
        ("u_40_50",  "40to50",   "40->50mm",   "40 to 50mm",   50.0),
    ]
    plates: List[PlateSpec] = []
    for preset_key, slug, short_lbl, clean_lbl, outer_d in conversions:
        pid = f"Converter_{slug}"
        plates.append(
            PlateSpec(
                plate_id=pid,
                sku_label=f"{clean_lbl} Adapter Rings",
                short_spec=f"Upgrade {short_lbl} (Flush Open Ring)",
                unit_noun="pcs",
                parts=[
                    PartSpec(
                        part_id=pid,
                        display_name=f"{clean_lbl} Base Converter Ring",
                        source="openscad",
                        scad_path=scad,
                        scad_params={
                            "cli_preview": True,
                            "quantity": 1,
                            "conversion_mode": "round_to_round",
                            "upgrade_preset": preset_key,
                            "converter_style": "open_ring",
                            "fit_tolerance": 0.25,
                            "curve_resolution": 72,
                        },
                        shape_hint="circle",
                        nominal_diameter_mm=outer_d,
                    )
                ],
            )
        )
    return SuiteSpec(
        suite_id="GRIMDAD_CONVERTER_RINGS",
        title="GrimDad Base Converter Rings",
        subtitle="4 Popular Army Upgrade Sizes (25->28.5, 25->32, 32->40, 40->50mm) • Zero Supports",
        brand="grimdad",
        filament_color="#3B4252",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


# ---------------------------------------------------------------------------
# Suite 3: COSPLAY_STRAP_HARDWARE (Python manifold3d 20mm / 25mm / 38mm)
# ---------------------------------------------------------------------------

def make_cosplay_strap_hardware_suite() -> SuiteSpec:
    sizes = [
        (20, '3/4"', 21.4, 20.0),
        (25, '1"',   26.6, 20.5),
        (38, '1.5"', 39.6, 24.0),
    ]
    plates: List[PlateSpec] = []

    # Plates 1-3: Triglide Sliders
    for sw, inch_lbl, _, _ in sizes:
        pid = f"Triglide_{sw}mm"
        plates.append(
            PlateSpec(
                plate_id=pid,
                sku_label=f"{sw}mm Triglide Sliders",
                short_spec=f"{sw}mm ({inch_lbl}) Heavy-Duty Strap Slider",
                unit_noun="pcs",
                parts=[
                    PartSpec(
                        part_id=pid,
                        display_name=f"{sw}mm Triglide Slider",
                        source="callable",
                        builder=functools.partial(build_cosplay_triglide, float(sw)),
                        builder_params={"kind": "triglide", "strap_w_mm": sw},
                        shape_hint="rect",
                    )
                ],
            )
        )

    # Plates 4-6: Armor D-Rings
    for sw, inch_lbl, _, _ in sizes:
        pid = f"DRing_{sw}mm"
        plates.append(
            PlateSpec(
                plate_id=pid,
                sku_label=f"{sw}mm Armor D-Rings",
                short_spec=f"{sw}mm ({inch_lbl}) Flat-Back Armor D-Ring",
                unit_noun="pcs",
                parts=[
                    PartSpec(
                        part_id=pid,
                        display_name=f"{sw}mm Armor D-Ring",
                        source="callable",
                        builder=functools.partial(build_cosplay_dring, float(sw)),
                        builder_params={"kind": "dring", "strap_w_mm": sw},
                        shape_hint="polygon",
                    )
                ],
            )
        )

    # Plates 7-9: Quick-Release Buckle Pairs (Male + Female Stamped with Full COSPLAY/DAD 3D >=20mm Shield!)
    for sw, inch_lbl, slot_w, shield_w in sizes:
        pid_m = f"Buckle_{sw}mm_Male"
        pid_f = f"Buckle_{sw}mm_Female"
        plates.append(
            PlateSpec(
                plate_id=f"Buckle_{sw}mm_Pairs",
                sku_label=f"{sw}mm Quick-Release Buckles",
                short_spec=f"{sw}mm ({inch_lbl}) Side-Release Pairs • Shield Mark",
                is_paired_set=True,
                unit_noun="pairs",
                parts=[
                    PartSpec(
                        part_id=pid_m,
                        display_name=f"{sw}mm Buckle Male Plug",
                        source="callable",
                        builder=functools.partial(build_cosplay_buckle_male, float(slot_w)),
                        builder_params={"kind": "buckle_male", "strap_slot_mm": slot_w},
                        shape_hint="polygon",
                    ),
                    PartSpec(
                        part_id=pid_f,
                        display_name=f"{sw}mm Buckle Female Socket (COSPLAY/DAD 3D Shield)",
                        source="callable",
                        builder=functools.partial(build_cosplay_buckle_female_stamped, float(slot_w), float(shield_w)),
                        builder_params={"kind": "buckle_female", "strap_slot_mm": slot_w, "shield_w_mm": shield_w},
                        shape_hint="polygon",
                        has_maker_mark=True,
                        maker_mark_width_mm=float(shield_w),
                    ),
                ],
            )
        )

    return SuiteSpec(
        suite_id="COSPLAY_STRAP_HARDWARE",
        title="Cosplay Strap Hardware Armory",
        subtitle="20mm / 25mm / 38mm Triglides, D-Rings & Compliant Buckles • COSPLAY / DAD 3D Shield",
        brand="cosplaydad",
        filament_color="#262A34",
        plates=plates,
        default_wall_loops=3,
        default_infill_pct=20,
        default_infill_pattern="gyroid",
    )


# ---------------------------------------------------------------------------
# Bonus Suite 4: GRIMDAD_MOVEMENT_TRAYS (from `02_parametric_movement_trays.scad`)
# ---------------------------------------------------------------------------

def make_grimdad_movement_trays_suite() -> SuiteSpec:
    scad = _trays_scad_path()
    configs = [
        ("Tray_25mm_5x2", "25mm 10-Model Squad Trays", "r25", 2, 5),
        ("Tray_32mm_5x2", "32mm 10-Model Squad Trays", "r32", 2, 5),
        ("Tray_40mm_3x1", "40mm 3-Model Elite Trays",  "r40", 1, 3),
    ]
    plates: List[PlateSpec] = []
    for pid, lbl, preset_key, rows, cols in configs:
        plates.append(
            PlateSpec(
                plate_id=pid,
                sku_label=lbl,
                short_spec=f"{rows}x{cols} {preset_key[1:]}mm Staggered Tray",
                unit_noun="pcs",
                parts=[
                    PartSpec(
                        part_id=pid,
                        display_name=lbl,
                        source="openscad",
                        scad_path=scad,
                        scad_params={
                            "cli_preview": True,
                            "tray_quantity": 1,
                            "include_matching_bases": False,
                            "slot_shape": "round",
                            "size_preset": preset_key,
                            "layout_mode": "staggered",
                            "tray_rows": rows,
                            "tray_cols": cols,
                            "curve_resolution": 64,
                        },
                        shape_hint="polygon",
                    )
                ],
            )
        )
    return SuiteSpec(
        suite_id="GRIMDAD_MOVEMENT_TRAYS",
        title="GrimDad Squad Movement Trays",
        subtitle="Staggered Skirmish Trays (25mm / 32mm / 40mm) • Zero Supports",
        brand="grimdad",
        filament_color="#2F353B",
        plates=plates,
        default_wall_loops=2,
        default_infill_pct=15,
        default_infill_pattern="gyroid",
    )


GRIMDAD_ROUND_BASES = make_grimdad_round_bases_suite()
GRIMDAD_CONVERTER_RINGS = make_grimdad_converter_rings_suite()
COSPLAY_STRAP_HARDWARE = make_cosplay_strap_hardware_suite()
GRIMDAD_MOVEMENT_TRAYS = make_grimdad_movement_trays_suite()

ALL_BENCHMARK_SUITES: List[SuiteSpec] = [
    GRIMDAD_ROUND_BASES,
    GRIMDAD_CONVERTER_RINGS,
    COSPLAY_STRAP_HARDWARE,
]
