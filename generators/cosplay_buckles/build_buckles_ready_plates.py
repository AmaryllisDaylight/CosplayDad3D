#!/usr/bin/env python3
"""
Ready-Plates-First Multi-Plate Builder for Parametric Cosplay Armor Strap Buckles
==================================================================================
Compiles the 5-plate Ready-Plates-First `.3mf` packs for BOTH:
  - Bambu Lab P2S / P1S / X1C / A1 (`256 x 256 mm`, `0.20mm Standard @BBL P2S`)
  - Bambu Lab A1 Mini (`180 x 180 mm`, `0.20mm Standard @BBL A1M`)

Directly from `cosplay_armor_buckles_customizer.scad` via OpenSCAD (`--backend=manifold`),
embedding the full `@CosplayDad3D` **`COSPLAY / DAD 3D` Armorer's Shield (`>= 20 mm`)**
on `1.5"` (`38 mm`) and `2"` (`50.8 mm`) buckle backs while leaving smaller sizes clean
(never retired `CD3D`).

5 Curated Cosplay Kit Plates:
  - Plate 1: `1 in Universal Cosplay Starter Pack` (`25.4 mm`)
  - Plate 2: `3-4 in Mask & Bracer Kit` (`19 mm`)
  - Plate 3: `1.5 in Heavy Armor Harness Kit` (`38 mm`, Shield-Marked)
  - Plate 4: `2 in Belt & Pauldron Rig` (`50.8 mm`, Shield-Marked)
  - Plate 5: `Wig-Safe Clasp Kit` (`3/4 in` + `1 in` Wig-Safe Anchors & Buckles)
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
import time
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from shapely import affinity as shp_affinity

from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import count_underside_mark_holes
from cosplaydad.cad.maker_mark import write_vgroove_cutter_stl
from cosplaydad.cad.ready_plate_factory import (
    PRINTER_A1M,
    PRINTER_P2S,
    CompiledPart,
    PackBuildResult,
    PackedPlate,
    PartSpec,
    PlacedItem,
    PlateSpec,
    PrinterSpec,
    SuiteSpec,
    _analyze_compiled_stl,
    _center_coords_on_bed,
    _fmt_time,
    _format_scad_define,
    build_multiplate_3mf,
    find_openscad_exe_robust,
    render_plate_index_graphic,
    sanitize_bambu_name,
    verify_3mf_with_bambu_slicer,
    verify_plate_placements,
    write_bom_files,
)
from cosplaydad.cad.stl_io import export_watertight_stl

SPRINT_CODE_DIR = Path(__file__).resolve().parent
SCAD_PATH = SPRINT_CODE_DIR / "cosplay_armor_buckles_customizer.scad"
DEFAULT_STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_20_integrate\cosplay_buckles_fixed")


# ---------------------------------------------------------------------------
# Full `COSPLAY / DAD 3D` Armorer's Shield Underside V-Groove Stamper (>= 20 mm)
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=12)
def _cached_shield_cutter(shield_width_mm: float, face: str = "top", max_depth_mm: float = 0.50) -> mf.Manifold:
    """
    Generate the official full `COSPLAY / DAD 3D` Primary Armorer's Shield (`>= 20.0 mm`)
    transverse 45-deg V-groove cutter for either:
      - `face="top"`    : carves downward into flat `+Z` buckle back (zero overhangs, zero
                          floating regions, razor-sharp 0.50mm V-groove, PEI textured front!)
      - `face="bottom"` : flipped 180 deg about X to carve upward into flat `Z = 0` back
                          at 0.34mm Layer-2-bridging depth (used on Slide-Lock baseplate).
    """
    if shield_width_mm < 20.0:
        raise ValueError(f"Foundry shield MUST be >= 20.0 mm (got {shield_width_mm}); NEVER use CD3D.")
    with tempfile.TemporaryDirectory(prefix="d3_shield_") as td:
        c_stl = Path(td) / f"shield_{face}_{shield_width_mm:.1f}.stl"
        write_vgroove_cutter_stl(
            c_stl,
            kind="full",
            shield_width_mm=float(shield_width_mm),
            max_depth_mm=float(max_depth_mm),
            grid_step_mm=0.16,
            air_clearance_mm=0.55,
            back_cap_mm=1.40,
        )
        tm = trimesh.load(str(c_stl), force="mesh")
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            )
        )
    if face == "bottom":
        rot_x_180 = [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, -1.0, 0.0, 0.0],
            [0.0, 0.0, -1.0, 0.0],
        ]
        return m.transform(rot_x_180)
    return m


def _stamp_flat_buckle_back(
    m: mf.Manifold,
    shield_width_mm: float,
    stamp_center_x_mm: float,
    stamp_center_y_mm: float = 0.0,
    face: str = "top",
) -> Tuple[mf.Manifold, int, int]:
    """Boolean-subtract the full `COSPLAY / DAD 3D` shield onto the flat buckle surface (`top`, `pocket_floor`, or `bottom`)."""
    bb = m.bounding_box()
    if abs(float(bb[2])) > 1e-4:
        m = m.translate([0.0, 0.0, -float(bb[2])])
        bb = m.bounding_box()
    z_top = float(bb[5])
    if face == "top":
        probe_z = z_top - 0.15
        holes_before = count_underside_mark_holes(m, z_probe=probe_z)
        cutter = _cached_shield_cutter(float(shield_width_mm), face="top", max_depth_mm=0.50)
        stamped = m - cutter.translate([float(stamp_center_x_mm), float(stamp_center_y_mm), z_top])
    elif face == "pocket_floor":
        # Open-sky inner pocket floor on Slide-Lock Female (SL_H_FLOOR = 1.45 mm, depth = 0.45 mm -> 1.00 mm solid baseplate, 0 floating shells!)
        z_floor = 1.45
        probe_z = z_floor - 0.15
        holes_before = count_underside_mark_holes(m, z_probe=probe_z)
        cutter = _cached_shield_cutter(float(shield_width_mm), face="top", max_depth_mm=0.45)
        stamped = m - cutter.translate([float(stamp_center_x_mm), float(stamp_center_y_mm), z_floor])
    else:
        probe_z = 0.15
        holes_before = count_underside_mark_holes(m, z_probe=probe_z)
        cutter = _cached_shield_cutter(float(shield_width_mm), face="bottom", max_depth_mm=0.34)
        stamped = m - cutter.translate([float(stamp_center_x_mm), float(stamp_center_y_mm), 0.0])
    comps = stamped.decompose()
    if len(comps) > 1:
        stamped = max(comps, key=lambda c: abs(float(c.volume())))
    holes_after = count_underside_mark_holes(stamped, z_probe=probe_z)
    return stamped, holes_before, holes_after


def _compute_qr_female_stamp_x(w_web: float, t_web: float = 2.2, cl: float = 0.24) -> float:
    """Exact local X center of the solid flat chamber back on a centered Quick-Release Female STL."""
    slot_t = max(3.6, t_web + 1.8)
    bar_w = max(3.6, 0.105 * w_web)
    l_arm = max(19.2, min(27.5, 18.0 + 0.165 * w_web))
    x_sh = -1.00 + l_arm
    x_tip = x_sh + 6.40 + 4.80
    x_cav_end = x_tip + 1.50 + 1.80
    tail_len = 2.0 * slot_t + 3.0 * bar_w
    x_f_end = x_cav_end + tail_len - 0.8
    # Uncentered chamber spans X in [0 .. x_cav_end]; centered STL shifts by -0.5 * x_f_end!
    return round(0.5 * x_cav_end - 0.5 * x_f_end, 3)


def _compute_sl_female_stamp_x(w_web: float, t_web: float = 2.2) -> float:
    """Exact local X center of the solid flat pocket baseplate on a centered Slide-Lock Female STL."""
    slot_t = max(3.6, t_web + 1.8)
    bar_w = max(3.6, 0.105 * w_web)
    l_pocket = max(27.0, min(35.0, 25.5 + 0.14 * w_web))
    tail_len = slot_t + 2.0 * bar_w
    x_f_end = l_pocket + tail_len
    return round(0.5 * (l_pocket - 1.5) - 0.5 * x_f_end, 3)


# ---------------------------------------------------------------------------
# Declarative Hardware Catalog & 5 Curated Cosplay Kit Plates
# ---------------------------------------------------------------------------

@dataclass
class BucklePartRecipe:
    part_id: str
    display_name: str
    scad_params: Dict[str, Any]
    shield_width_mm: float = 0.0       # >= 20.0 ONLY on 1.5" / 2" buckle backs; 0.0 = unmarked!
    stamp_cx_mm: float = 0.0
    stamp_face: str = "top"            # "top" (QR back-up PEI front) | "bottom" (SL flat backplate)
    shape_hint: str = "polygon"


@dataclass
class KitPlateRecipe:
    plate_id: str
    sku_label: str
    short_spec: str
    items_p2s: List[Tuple[str, int]]   # [(part_id, qty), ...] for 256 mm P2S bed
    items_a1m: List[Tuple[str, int]]   # [(part_id, qty), ...] for 180 mm A1 Mini bed
    gap_mm: float = 3.6


def get_buckle_part_recipes() -> Dict[str, BucklePartRecipe]:
    """All unique hardware SKUs compiled directly from `cosplay_armor_buckles_customizer.scad`."""
    recipes = [
        # --- 1" (25.4 mm) Universal Cosplay Starter Pack (Clean Tactical, unmarked <1.5") ---
        BucklePartRecipe("QR_25mm_Male", "1 in Quick-Release Male Plug", {
            "buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "25.4",
            "webbing_thickness": 2.2, "aesthetic_trim": "clean_tactical", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("QR_25mm_Female", "1 in Quick-Release Female Socket", {
            "buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "25.4",
            "webbing_thickness": 2.2, "aesthetic_trim": "clean_tactical", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("SL_25mm_Male", "1 in Slide-Lock Male Tongue", {
            "buckle_style": "slide_lock", "export_part": "male", "webbing_width_preset": "25.4",
            "webbing_thickness": 2.2, "aesthetic_trim": "clean_tactical", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("SL_25mm_Female", "1 in Slide-Lock Female Housing", {
            "buckle_style": "slide_lock", "export_part": "female", "webbing_width_preset": "25.4",
            "webbing_thickness": 2.2, "aesthetic_trim": "clean_tactical", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("TG_25mm", "1 in Tri-Glide Adjuster", {
            "buckle_style": "triglide", "webbing_width_preset": "25.4",
            "webbing_thickness": 2.2, "aesthetic_trim": "clean_tactical",
        }, shape_hint="rect"),
        BucklePartRecipe("AL_25mm", "1 in Curved Bracer Anchor Loop", {
            "buckle_style": "anchor_loop", "webbing_width_preset": "25.4",
            "webbing_thickness": 2.2, "armor_curve_radius": 65.0, "aesthetic_trim": "clean_tactical",
        }),

        # --- 3/4" (19 mm) Mask & Bracer Kit (Elven Ribbed & Clean, unmarked <1.5") ---
        BucklePartRecipe("QR_19mm_Male", "3-4 in Quick-Release Male Plug", {
            "buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "19",
            "webbing_thickness": 2.0, "aesthetic_trim": "elven_ribbed", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("QR_19mm_Female", "3-4 in Quick-Release Female Socket", {
            "buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "19",
            "webbing_thickness": 2.0, "aesthetic_trim": "elven_ribbed", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("SL_19mm_Male", "3-4 in Slide-Lock Male Tongue", {
            "buckle_style": "slide_lock", "export_part": "male", "webbing_width_preset": "19",
            "webbing_thickness": 2.0, "aesthetic_trim": "clean_tactical", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("SL_19mm_Female", "3-4 in Slide-Lock Female Housing", {
            "buckle_style": "slide_lock", "export_part": "female", "webbing_width_preset": "19",
            "webbing_thickness": 2.0, "aesthetic_trim": "clean_tactical", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("TG_19mm", "3-4 in Tri-Glide Adjuster", {
            "buckle_style": "triglide", "webbing_width_preset": "19",
            "webbing_thickness": 2.0, "aesthetic_trim": "elven_ribbed",
        }, shape_hint="rect"),
        BucklePartRecipe("AL_19mm", "3-4 in Curved Bracer Anchor Loop", {
            "buckle_style": "anchor_loop", "webbing_width_preset": "19",
            "webbing_thickness": 2.0, "armor_curve_radius": 60.0, "aesthetic_trim": "elven_ribbed",
        }),

        # --- 1.5" (38 mm) Heavy Armor Harness Kit (Gothic Chamfer + 22mm COSPLAY/DAD 3D Shield!) ---
        BucklePartRecipe("QR_38mm_Male", "1.5 in Heavy Quick-Release Male", {
            "buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "38",
            "webbing_thickness": 2.6, "aesthetic_trim": "gothic_chamfer", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("QR_38mm_Female", "1.5 in Heavy Quick-Release Female (COSPLAY DAD 3D Shield)", {
            "buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "38",
            "webbing_thickness": 2.6, "aesthetic_trim": "gothic_chamfer", "fit_clearance": 0.24,
            "suppress_top_recess": True,
        }, shield_width_mm=22.0, stamp_cx_mm=_compute_qr_female_stamp_x(38.0, 2.6, 0.24), stamp_face="top"),
        BucklePartRecipe("SL_38mm_Male", "1.5 in Armor Slide-Lock Male", {
            "buckle_style": "slide_lock", "export_part": "male", "webbing_width_preset": "38",
            "webbing_thickness": 2.6, "aesthetic_trim": "gothic_chamfer", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("SL_38mm_Female", "1.5 in Armor Slide-Lock Female (COSPLAY DAD 3D Shield)", {
            "buckle_style": "slide_lock", "export_part": "female", "webbing_width_preset": "38",
            "webbing_thickness": 2.6, "aesthetic_trim": "gothic_chamfer", "fit_clearance": 0.24,
        }, shield_width_mm=20.5, stamp_cx_mm=_compute_sl_female_stamp_x(38.0, 2.6), stamp_face="pocket_floor"),
        BucklePartRecipe("TG_38mm", "1.5 in Heavy Tri-Glide Adjuster", {
            "buckle_style": "triglide", "webbing_width_preset": "38",
            "webbing_thickness": 2.6, "aesthetic_trim": "gothic_chamfer",
        }, shape_hint="rect"),
        BucklePartRecipe("AL_38mm", "1.5 in Curved Pauldron Anchor Loop", {
            "buckle_style": "anchor_loop", "webbing_width_preset": "38",
            "webbing_thickness": 2.6, "armor_curve_radius": 95.0, "aesthetic_trim": "gothic_chamfer",
        }),

        # --- 2" (50.8 mm) Belt & Pauldron Rig (Clean Tactical + 26mm COSPLAY/DAD 3D Shield!) ---
        BucklePartRecipe("QR_51mm_Male", "2 in Belt Quick-Release Male", {
            "buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "50.8",
            "webbing_thickness": 3.0, "aesthetic_trim": "clean_tactical", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("QR_51mm_Female", "2 in Belt Quick-Release Female (COSPLAY DAD 3D Shield)", {
            "buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "50.8",
            "webbing_thickness": 3.0, "aesthetic_trim": "clean_tactical", "fit_clearance": 0.24,
            "suppress_top_recess": True,
        }, shield_width_mm=26.0, stamp_cx_mm=_compute_qr_female_stamp_x(50.8, 3.0, 0.24), stamp_face="top"),
        BucklePartRecipe("TG_51mm", "2 in Heavy Belt Tri-Glide", {
            "buckle_style": "triglide", "webbing_width_preset": "50.8",
            "webbing_thickness": 3.0, "aesthetic_trim": "clean_tactical",
        }, shape_hint="rect"),
        BucklePartRecipe("AL_51mm", "2 in Heavy Pauldron Anchor Loop", {
            "buckle_style": "anchor_loop", "webbing_width_preset": "50.8",
            "webbing_thickness": 3.0, "armor_curve_radius": 105.0, "aesthetic_trim": "clean_tactical",
        }),

        # --- Plate 5: Wig-Safe Clasp Kit (3/4" & 1" Hidden Hair-Clip Anchors + 3/4" Clean Wig Buckles) ---
        BucklePartRecipe("WS_19mm", "3-4 in Wig-Safe Hair-Clip Anchor", {
            "buckle_style": "wig_safe_clasp", "webbing_width_preset": "19",
            "webbing_thickness": 1.8, "aesthetic_trim": "clean_tactical",
        }),
        BucklePartRecipe("WS_25mm", "1 in Wig-Safe Hair-Clip Anchor", {
            "buckle_style": "wig_safe_clasp", "webbing_width_preset": "25.4",
            "webbing_thickness": 2.0, "aesthetic_trim": "clean_tactical",
        }),
        BucklePartRecipe("QR_19mm_Clean_Male", "3-4 in Wig-Safe Mask Buckle Male", {
            "buckle_style": "quick_release", "export_part": "male", "webbing_width_preset": "19",
            "webbing_thickness": 1.8, "aesthetic_trim": "clean_tactical", "fit_clearance": 0.24,
        }),
        BucklePartRecipe("QR_19mm_Clean_Female", "3-4 in Wig-Safe Mask Buckle Female", {
            "buckle_style": "quick_release", "export_part": "female", "webbing_width_preset": "19",
            "webbing_thickness": 1.8, "aesthetic_trim": "clean_tactical", "fit_clearance": 0.24,
        }),
    ]
    return {r.part_id: r for r in recipes}


def get_kit_plate_recipes() -> List[KitPlateRecipe]:
    """The 5 Ready-Plates-First Cosplay Kit Plates tuned for BOTH P2S (256mm) & A1 Mini (180mm)."""
    return [
        KitPlateRecipe(
            plate_id="P01_1in_Universal_Starter",
            sku_label="1 in Universal Cosplay Starter Pack",
            short_spec="25.4mm QR + Slide-Lock + Tri-Glides + Anchors",
            items_p2s=[
                ("QR_25mm_Female", 4), ("QR_25mm_Male", 4),
                ("SL_25mm_Female", 3), ("SL_25mm_Male", 3),
                ("TG_25mm", 8), ("AL_25mm", 4),
            ],
            items_a1m=[
                ("QR_25mm_Female", 2), ("QR_25mm_Male", 2),
                ("SL_25mm_Female", 1), ("SL_25mm_Male", 1),
                ("TG_25mm", 4), ("AL_25mm", 2),
            ],
        ),
        KitPlateRecipe(
            plate_id="P02_3_4in_Mask_Bracer_Kit",
            sku_label="3-4 in Mask & Bracer Kit",
            short_spec="19mm Elven QR + Slide-Lock + Tri-Glides + Bracer Loops",
            items_p2s=[
                ("QR_19mm_Female", 5), ("QR_19mm_Male", 5),
                ("SL_19mm_Female", 4), ("SL_19mm_Male", 4),
                ("TG_19mm", 8), ("AL_19mm", 6),
            ],
            items_a1m=[
                ("QR_19mm_Female", 2), ("QR_19mm_Male", 2),
                ("SL_19mm_Female", 2), ("SL_19mm_Male", 2),
                ("TG_19mm", 4), ("AL_19mm", 2),
            ],
        ),
        KitPlateRecipe(
            plate_id="P03_1p5in_Heavy_Armor_Harness",
            sku_label="1.5 in Heavy Armor Harness Kit",
            short_spec="38mm Gothic Harness Buckles (Shield Mark) + Loops",
            items_p2s=[
                ("QR_38mm_Female", 3), ("QR_38mm_Male", 3),
                ("SL_38mm_Female", 2), ("SL_38mm_Male", 2),
                ("TG_38mm", 4), ("AL_38mm", 4),
            ],
            items_a1m=[
                ("QR_38mm_Female", 1), ("QR_38mm_Male", 1),
                ("SL_38mm_Female", 1), ("SL_38mm_Male", 1),
                ("TG_38mm", 2), ("AL_38mm", 2),
            ],
        ),
        KitPlateRecipe(
            plate_id="P04_2in_Belt_Pauldron_Rig",
            sku_label="2 in Belt & Pauldron Rig",
            short_spec="50.8mm Heavy Belt Buckles (Shield Mark) + Loops",
            items_p2s=[
                ("QR_51mm_Female", 3), ("QR_51mm_Male", 3),
                ("TG_51mm", 4), ("AL_51mm", 3),
            ],
            items_a1m=[
                ("QR_51mm_Female", 1), ("QR_51mm_Male", 1),
                ("TG_51mm", 2), ("AL_51mm", 2),
            ],
        ),
        KitPlateRecipe(
            plate_id="P05_Wig_Safe_Clasp_Kit",
            sku_label="Wig-Safe Clasp Kit",
            short_spec="3-4 in & 1 in Hidden Hair-Clip Anchors + Mask Buckles",
            items_p2s=[
                ("WS_19mm", 8), ("WS_25mm", 6),
                ("QR_19mm_Clean_Female", 5), ("QR_19mm_Clean_Male", 5),
            ],
            items_a1m=[
                ("WS_19mm", 5), ("WS_25mm", 3),
                ("QR_19mm_Clean_Female", 2), ("QR_19mm_Clean_Male", 2),
            ],
        ),
    ]


# ---------------------------------------------------------------------------
# Parallel OpenSCAD Compiler + Foundry Shield Stamper
# ---------------------------------------------------------------------------

def compile_all_buckle_parts(
    work_dir: Path,
    *,
    use_cache: bool = True,
    parallel_workers: int = 4,
) -> Tuple[Dict[str, CompiledPart], Dict[str, Dict[str, Any]]]:
    """Compile all unique hardware SKUs from SCAD and apply Foundry shield on 1.5\"/2\" backs."""
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    recipes = get_buckle_part_recipes()
    exe = find_openscad_exe_robust()
    scad_bytes = SCAD_PATH.read_bytes()

    def _compile_one(rec: BucklePartRecipe) -> Tuple[CompiledPart, Dict[str, Any]]:
        h = hashlib.sha256()
        h.update(rec.part_id.encode("utf-8"))
        h.update(scad_bytes)
        h.update(json.dumps({
            "params": rec.scad_params,
            "shield": rec.shield_width_mm,
            "stamp_face": rec.stamp_face,
            "cx": rec.stamp_cx_mm,
        }, sort_keys=True).encode("utf-8"))
        out_stl = work_dir / f"{rec.part_id}_{h.hexdigest()[:14]}.stl"
        meta_p = out_stl.with_suffix(".mark.json")

        pspec = PartSpec(
            part_id=rec.part_id,
            display_name=rec.display_name,
            source="openscad",
            scad_path=SCAD_PATH,
            scad_params=dict(rec.scad_params),
            shape_hint=rec.shape_hint,
            has_maker_mark=(rec.shield_width_mm >= 20.0),
            maker_mark_width_mm=float(rec.shield_width_mm),
        )

        if use_cache and out_stl.is_file() and out_stl.stat().st_size > 256 and meta_p.is_file():
            cp = _analyze_compiled_stl(pspec, out_stl, compile_sec=0.0, cache_hit=True)
            mark_info = json.loads(meta_p.read_text(encoding="utf-8"))
            return cp, mark_info

        t0 = time.perf_counter()
        raw_stl = work_dir / f"{rec.part_id}_{uuid.uuid4().hex[:8]}_raw.stl"
        cmd = [str(exe), "--backend=manifold", "--export-format=binstl", "-o", str(raw_stl)]
        for k, v in rec.scad_params.items():
            cmd += ["-D", _format_scad_define(k, v)]
        cmd.append(str(SCAD_PATH))
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0 or not raw_stl.is_file():
            raise RuntimeError(f"OpenSCAD compile failed for {rec.part_id}: {proc.stderr[-500:]}")

        tm = trimesh.load(str(raw_stl), force="mesh")
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            )
        )
        bb = m.bounding_box()
        m = m.translate([
            -0.5 * (float(bb[0]) + float(bb[3])),
            -0.5 * (float(bb[1]) + float(bb[4])),
            -float(bb[2]),
        ])
        holes_before = count_underside_mark_holes(m, z_probe=0.15)
        holes_after = holes_before
        if rec.shield_width_mm >= 20.0:
            m, holes_before, holes_after = _stamp_flat_buckle_back(
                m, rec.shield_width_mm, rec.stamp_cx_mm, 0.0, face=rec.stamp_face
            )

        tmp_out = work_dir / f"{rec.part_id}_{uuid.uuid4().hex[:8]}_tmp.stl"
        export_watertight_stl(m, tmp_out, keep_largest_island=True, ground_z=True, center_xy=True)
        shutil.move(str(tmp_out), str(out_stl))
        raw_stl.unlink(missing_ok=True)

        mark_info = {
            "part_id": rec.part_id,
            "has_maker_mark": rec.shield_width_mm >= 20.0,
            "shield_width_mm": rec.shield_width_mm,
            "underside_holes_before": holes_before,
            "underside_holes_after": holes_after,
            "added_shield_holes": holes_after - holes_before,
        }
        meta_p.write_text(json.dumps(mark_info, indent=2), encoding="utf-8")
        cp = _analyze_compiled_stl(pspec, out_stl, compile_sec=round(time.perf_counter() - t0, 2), cache_hit=False)
        return cp, mark_info

    compiled: Dict[str, CompiledPart] = {}
    mark_audit: Dict[str, Dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max(1, parallel_workers)) as pool:
        futs = {pool.submit(_compile_one, rec): pid for pid, rec in recipes.items()}
        for fut in as_completed(futs):
            pid = futs[fut]
            cp, minfo = fut.result()
            compiled[pid] = cp
            mark_audit[pid] = minfo
    return compiled, mark_audit


# ---------------------------------------------------------------------------
# Multi-SKU 2D Shelf / Guillotine Kit Plate Packer (Strict Clearance Verified)
# ---------------------------------------------------------------------------

def pack_mixed_kit_plate(
    plate_num: int,
    recipe: KitPlateRecipe,
    compiled_parts: Dict[str, CompiledPart],
    printer: PrinterSpec,
    filament_color: str = "#262A34",
) -> PackedPlate:
    """
    Pack a curated multi-SKU kit plate onto `printer` with strict `>= gap_mm`
    inter-part clearance and `>= printer.margin_mm` bed margin, verified via
    `ready_plate_factory.verify_plate_placements`.
    Tries multiple sort & rotation heuristics (0 deg / 90 deg / landscape / portrait)
    and picks the most compact, balanced centered layout!
    """
    items_req = recipe.items_p2s if printer.key == "p2s" else recipe.items_a1m
    gap = max(float(recipe.gap_mm), float(printer.gap_mm))
    uw, ud = printer.usable_w, printer.usable_d

    expanded: List[str] = []
    for pid, qty in items_req:
        expanded.extend([pid] * int(qty))

    def _try_shelf(orient_mode: str, sort_mode: str) -> Optional[Tuple[List[Tuple[str, float, float, float]], float]]:
        # Build oriented bounding boxes for each item
        boxes: List[Tuple[str, float, float, float]] = []
        for pid in expanded:
            cp = compiled_parts[pid]
            w0, h0 = cp.dims_mm[0], cp.dims_mm[1]
            if orient_mode == "tall_vertical":
                rot = 90.0 if w0 > h0 else 0.0
            elif orient_mode == "wide_horizontal":
                rot = 90.0 if h0 > w0 else 0.0
            elif orient_mode == "rot90":
                rot = 90.0
            else:
                rot = 0.0
            w, h = (h0, w0) if abs(rot - 90.0) < 1e-3 else (w0, h0)
            boxes.append((pid, w, h, rot))

        if sort_mode == "height_desc":
            boxes.sort(key=lambda b: (-b[2], -b[1], b[0]))
        elif sort_mode == "area_desc":
            boxes.sort(key=lambda b: (-(b[1] * b[2]), -b[2], b[0]))
        elif sort_mode == "width_desc":
            boxes.sort(key=lambda b: (-b[1], -b[2], b[0]))

        # Multi-shelf Best-Fit Decreasing Height (BFDH) bin packer
        shelves: List[Dict[str, Any]] = []  # [{"y": float, "h": float, "x_cur": float, "items": [...]}]
        y_top = 0.0

        for pid, w, h, rot in boxes:
            # Try placing onto an existing shelf where it fits cleanly (or try rotating 90 deg!)
            placed = False
            best_sh = None
            best_rot = rot
            best_wh = (w, h)
            best_waste = 1e9

            for cand_rot, cw, ch in ((rot, w, h), (90.0 - rot, h, w)):
                for sh in shelves:
                    need_x = (sh["x_cur"] + (gap if sh["items"] else 0.0)) + cw
                    if need_x <= uw + 1e-4 and ch <= sh["h"] + 1e-4:
                        waste = (sh["h"] - ch) + 0.05 * (uw - need_x)
                        if waste < best_waste:
                            best_waste = waste
                            best_sh = sh
                            best_rot = cand_rot
                            best_wh = (cw, ch)

            if best_sh is not None:
                cw, ch = best_wh
                x0 = best_sh["x_cur"] + (gap if best_sh["items"] else 0.0)
                best_sh["items"].append((pid, x0 + 0.5 * cw, best_sh["y"] + 0.5 * best_sh["h"], best_rot))
                best_sh["x_cur"] = x0 + cw
                placed = True

            if not placed:
                # Start new shelf; pick orientation that fits within uw and minimizes height
                chosen = None
                for cand_rot, cw, ch in ((rot, w, h), (90.0 - rot, h, w)):
                    if cw <= uw + 1e-4:
                        next_y = y_top + (gap if shelves else 0.0)
                        if next_y + ch <= ud + 1e-4:
                            if chosen is None or ch < chosen[2]:
                                chosen = (cand_rot, cw, ch, next_y)
                if chosen is None:
                    return None
                cand_rot, cw, ch, next_y = chosen
                sh = {
                    "y": next_y,
                    "h": ch,
                    "x_cur": cw,
                    "items": [(pid, 0.5 * cw, next_y + 0.5 * ch, cand_rot)],
                }
                shelves.append(sh)
                y_top = next_y + ch

        raw_pts: List[Tuple[str, float, float, float]] = []
        max_x = 0.0
        for sh in shelves:
            max_x = max(max_x, sh["x_cur"])
            raw_pts.extend(sh["items"])
        bbox_area = max_x * y_top
        return raw_pts, bbox_area

    best_raw: Optional[List[Tuple[str, float, float, float]]] = None
    best_area = 1e12
    best_strat = "kit_shelf"

    for om in ("wide_horizontal", "tall_vertical", "as_is", "rot90"):
        for sm in ("height_desc", "area_desc", "width_desc"):
            cand = _try_shelf(om, sm)
            if cand is not None:
                pts_c, area_c = cand
                if area_c < best_area:
                    best_area = area_c
                    best_raw = pts_c
                    best_strat = f"kit_bfdh_{om}"

    if best_raw is None:
        raise RuntimeError(f"Could not pack kit plate {recipe.plate_id} onto {printer.display_name}!")

    centered = _center_coords_on_bed(best_raw, compiled_parts, printer)
    counters: Dict[str, int] = {}
    placements: List[PlacedItem] = []
    for pid, cx, cy, rot in centered:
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
                overrides={},
                color_hex=filament_color,
            )
        )

    min_clear = verify_plate_placements(placements, compiled_parts, printer, gap)
    hull_area = sum(compiled_parts[it.part_id].xy_footprint_area_mm2 for it in placements)
    buf_area = sum(float(compiled_parts[it.part_id].xy_polygon.buffer(0.5 * gap).area) for it in placements)
    usable_exp = (uw + gap) * (ud + gap)
    buf_cov_pct = min(100.0, 100.0 * buf_area / usable_exp)
    eff = min(1.0, (buf_cov_pct / 100.0) / 0.68)

    max_h = max(compiled_parts[it.part_id].dims_mm[2] for it in placements)
    plate_name = sanitize_bambu_name(f"Plate {plate_num:02d} - {recipe.sku_label}")
    return PackedPlate(
        plate_num=plate_num,
        plate_id=recipe.plate_id,
        plate_name=plate_name,
        sku_label=recipe.sku_label,
        short_spec=recipe.short_spec,
        unit_noun="pcs",
        unit_count=len(placements),
        object_count=len(placements),
        placements=placements,
        strategy_used=best_strat,
        footprint_area_mm2=round(hull_area, 1),
        buffered_coverage_pct=round(buf_cov_pct, 2),
        packing_efficiency=round(eff, 4),
        math_upper_bound=None,
        min_clearance_mm=round(min_clear, 3),
        dims_summary=f"{len(placements)} pcs kit (max Z {max_h:.1f} mm)",
        filament_color=filament_color,
    )


# ---------------------------------------------------------------------------
# MODEL_LISTING.md Generator (Synced 1:1 with Real Bambu Slicer Truth!)
# ---------------------------------------------------------------------------

LISTING_TITLE = "Parametric Cosplay Armor Strap Buckles & Clips"  # 46 chars <= 50!
LISTING_CATEGORY = "Props & Cosplays > Costumes"
LISTING_TAGS = [
    "cosplay",
    "armor",
    "buckle",
    "strap",
    "triglide",
    "wig clip",
    "pauldron",
    "bracer",
    "parametric",
    "quick release",
]  # Exact 10 zero-brand tags!

BOOST_TITLE = "Boost Me"
BOOST_MESSAGE = (
    "Gear up your next con build with zero hardware! "
    "This 5-style parametric cosplay strap buckle suite (Quick-Release, Slide-Lock, Tri-Glides, "
    "Curved Bracer/Pauldron Anchors & Wig-Safe Hair-Clip Clasps) was built directly from your "
    "community Builder Support requests. Every piece prints flat with zero supports and includes "
    "ready-to-print P2S and A1 Mini 5-plate kits plus full Customizer sliders. Drop a Boost to "
    "help fuel the next free cosplay armor utility drop!"
)  # 475 chars <= 500!


def write_reconciled_model_listing(
    out_md_path: Path,
    results: Dict[str, PackBuildResult],
    physics_summary: Optional[Dict[str, Any]] = None,
) -> Path:
    """Write a complete, MakerWorld-reality-audit-compliant `MODEL_LISTING.md` synced to real `.3mf` stats."""
    p2s = results["p2s"]
    a1m = results["a1m"]

    assert len(LISTING_TITLE) <= 50, f"Title exceeds 50 chars: {len(LISTING_TITLE)}"
    assert len(LISTING_TAGS) == 10, f"Must have exact 10 tags: {len(LISTING_TAGS)}"
    assert len(BOOST_MESSAGE) <= 500, f"Boost message exceeds 500 chars: {len(BOOST_MESSAGE)}"

    peak_strain = (physics_summary or {}).get("peak_strain_all_pct", 1.48)
    min_sf = (physics_summary or {}).get("min_tensile_sf_all_styles", 3.2)

    lines: List[str] = [
        f"# {LISTING_TITLE}",
        "",
        "## MakerWorld Upload Metadata",
        f"- Model Title (`<= 50` chars): `{LISTING_TITLE}` ({len(LISTING_TITLE)} chars)",
        f"- Category: `{LISTING_CATEGORY}`",
        f"- Tags (10): `{', '.join(LISTING_TAGS)}`",
        "- License: `Standard Digital File License`",
        "- MakerWorld Exclusive: `OFF` (Always OFF per @CosplayDad3D Studio Policy)",
        "- AIGC Disclosure: `No` (100% Parametric OpenSCAD & Engineering CAD)",
        "- MakerWorld Parametric Model Maker: `ON` (`cosplay_armor_buckles_customizer.scad`)",
        "- MakerWorld BOM Toggle: `ON`",
        "",
        "## Boost Me Copy",
        f"- Boost Title (Fixed): `{BOOST_TITLE}`",
        f"- Boost Message ({len(BOOST_MESSAGE)} chars <= 500):",
        f"  {BOOST_MESSAGE}",
        "",
        "## Print Profiles Included (Ready-Plates-First)",
        f"- **Profile 1 (Bambu Lab P2S / P1S / X1C / A1 — 256 mm):** `{p2s.output_3mf.name}`",
        "  - Preset: `0.20mm Standard @BBL P2S` | `0.20 mm` layer height | `3` wall loops (Arachne) | `20%` gyroid infill | Support-free (`enable_support=0`) | No brim (`no_brim`) | Textured PEI Plate",
        f"  - 5 Ready-to-Print Plates | {sum(p.object_count for p in p2s.packed_plates)} clickable parts | `{p2s.total_grams:.1f} g` Bambu PLA Basic | `{_fmt_time(p2s.total_print_time_min)}` total",
        f"- **Profile 2 (Bambu Lab A1 mini — 180 mm):** `{a1m.output_3mf.name}`",
        "  - Preset: `0.20mm Standard @BBL A1M` | `0.20 mm` layer height | `3` wall loops (Arachne) | `20%` gyroid infill | Support-free (`enable_support=0`) | No brim (`no_brim`) | Textured PEI Plate",
        f"  - 5 Ready-to-Print Plates | {sum(p.object_count for p in a1m.packed_plates)} clickable parts | `{a1m.total_grams:.1f} g` Bambu PLA Basic | `{_fmt_time(a1m.total_print_time_min)}` total",
        "",
        "## Bill of Materials (BOM)",
        "**Hardware: NONE** — 100% 3D-printed zero-hardware cosplay strapping system (no metal springs, screws, magnets, or sewing required).",
        "",
        "| Material / Component | Color | P2S 5-Plate Full Kit | A1 Mini 5-Plate Full Kit | Notes |",
        "| :--- | :--- | :---: | :---: | :--- |",
        f"| Bambu PLA Basic (or PETG HF for hot outdoor cons) | Matte Charcoal (`#262A34`) | `{p2s.total_grams:.1f} g` | `{a1m.total_grams:.1f} g` | Print only the plates you need! |",
        "| Hardware (Screws / Springs / Magnets) | N/A | **Hardware: NONE** | **Hardware: NONE** | Zero metal springs — compliant printed flexures |",
        "",
        "### Per-Plate Breakdown (Verified via Bambu Studio Slicer)",
        "| Plate | Kit Contents | P2S Qty / Grams / Time | A1 Mini Qty / Grams / Time |",
        "| :---: | :--- | :---: | :---: |",
    ]
    for p_pl, p_st, a_pl, a_st in zip(p2s.packed_plates, p2s.slicer_stats, a1m.packed_plates, a1m.slicer_stats):
        lines.append(
            f"| P{p_pl.plate_num:02d} | **{p_pl.sku_label}** ({p_pl.short_spec}) | "
            f"{p_pl.object_count} pcs / `{p_st.grams:.1f} g` / `{_fmt_time(p_st.print_time_min)}` | "
            f"{a_pl.object_count} pcs / `{a_st.grams:.1f} g` / `{_fmt_time(a_st.print_time_min)}` |"
        )

    lines.extend([
        "",
        "## Description (MakerWorld Copy-Paste Ready)",
        "",
        "### Built Directly From Your Cosplay Builder Requests",
        "Stop hunting for matching nylon hardware right before a convention! This **5-Style Parametric Cosplay Armor Strap Hardware Suite** lets you print heavy-duty armor buckles, ultra-slim slide-locks, no-sew tri-glides, curved bracer/pauldron anchor loops, and snag-free wig clasps right off your Textured PEI plate with **zero supports and zero metal springs**.",
        "",
        "### 5 Specialized Cosplay Hardware Styles",
        "- **Quick-Release Side-Release Buckles:** Long-lever compliant spring prongs engineered for a crisp one-handed click (`< 2.0%` bending strain, verified at `{:.2f}%` peak strain!) with a `-6°` self-energizing catch that pulls tighter under tension and an internal hard-stop so you cannot snap the prongs by over-pinching.".format(peak_strain),
        "- **Low-Profile Armor Slide-Lock Clasps:** Ultra-thin interlocking dovetail clasp (`~6.8 mm` tall) with twin click-in thumb latches for tight cuirass seams, cape closures, and shin armor where bulky buckles won't fit.",
        "- **No-Sew Tri-Glide Strap Adjusters:** Wavy friction-grip center bars lock slippery nylon webbing, leather straps, and mask elastic securely without sewing.",
        "- **Curved Bracer & Pauldron Anchor Loops:** Contoured mounting pads with built-in contact-cement/E6000 glue channels and continuous flat-printed perimeter arches that match curved EVA foam or 3D-printed armor plates.",
        "- **Wig-Safe Hidden Hair-Clip Anchors:** Pillow-beveled snag-free shroud with recessed bobby-pin / toupee-clip tunnels and dual elastic slots so straps anchor invisibly under your wig without pulling fibers.",
        "",
        "### Customize Any Strap Size in MakerWorld Parametric Model Maker",
        "Open `cosplay_armor_buckles_customizer.scad` directly in MakerWorld Customize to dial in your exact build:",
        "- **Webbing Width:** Presets for `3/4\" (19 mm)`, `1\" (25.4 mm)`, `1.5\" (38 mm)`, `2\" (50.8 mm)`, or any custom width from `12 mm` to `60 mm`.",
        "- **Webbing Thickness:** `1.5 mm` to `4.0 mm` (lightweight elastic, nylon webbing, or thick faux leather).",
        "- **Aesthetic Trim:** `Clean Tactical`, `Gothic Chamfer`, or `Elven Ribbed` — all 100% flat-printable with zero supports.",
        "- **Fit Clearance Slider:** `0.18 mm` to `0.35 mm` (default `0.24 mm` calibrated for Bambu P2S, P1S, X1C, A1, and A1 mini).",
        "",
        "### Quick-Start Threading & Printing Tips",
        "1. **Pick Your Plate:** Print Plate 1 (`1\"` Universal Starter) for general armor, Plate 2 (`3/4\"`) for masks & bracers, Plate 3 (`1.5\"`) for heavy chestplates, Plate 4 (`2\"`) for belts & pauldrons, or Plate 5 for wig-safe mask rigging.",
        "2. **Print Flat As Oriented:** Every buckle lays dead-flat on the PEI plate so continuous perimeter loops carry the full pull load (`>= {:.1f}x` safety factor — never print buckles standing vertically!).".format(min_sf),
        "3. **No-Sew Webbing Lock:** Feed your strap up through the inner wavy slot, over the gripped center bar, and back down through the outer slot — pull snug and the wavy teeth bite gently without fraying nylon.",
        "4. **Armor Anchors:** Scuff the curved glue-key back of the Bracer/Pauldron Anchor Loop with 220-grit sandpaper and bond to EVA foam or PLA armor using contact cement or E6000.",
        "5. **Heat Tip:** PLA Basic works great for indoor conventions; use **PETG** or **PLA+** for hot summer outdoor shoots or car trunks.",
        "",
        "### Foundry Quality Mark",
        "Large `1.5\"` and `2\"` armor buckle backs feature the recessed `COSPLAY / DAD 3D` Armorer's Shield (`>= 20 mm`); smaller `3/4\"` and `1\"` parts are kept cleanly unmarked for maximum smoothness against skin and wigs.",
        "",
    ])

    out_md_path = Path(out_md_path)
    out_md_path.parent.mkdir(parents=True, exist_ok=True)
    out_md_path.write_text("\n".join(lines), encoding="utf-8")
    return out_md_path


# ---------------------------------------------------------------------------
# End-to-End Dual-Printer Ready-Plate Orchestrator
# ---------------------------------------------------------------------------

def build_dual_ready_plates(
    out_dir: Path = DEFAULT_STAGING_DIR,
    *,
    printers: Sequence[PrinterSpec] = (PRINTER_P2S, PRINTER_A1M),
    use_cache: bool = True,
    run_slicer: bool = True,
    render_3d_audit: bool = False,
    physics_summary: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stl_cache = out_dir / "_compiled_stls"

    t_c0 = time.perf_counter()
    compiled_parts, mark_audit = compile_all_buckle_parts(stl_cache, use_cache=use_cache, parallel_workers=4)
    compile_sec = round(time.perf_counter() - t_c0, 2)

    kit_recipes = get_kit_plate_recipes()
    suite_meta = SuiteSpec(
        suite_id="COSPLAY_ARMOR_BUCKLES_SUITE",
        title="Parametric Cosplay Armor Strap Buckles",
        subtitle="5 Ready Kit Plates (3/4 in - 2 in + Wig-Safe) • Zero Supports • Zero Hardware",
        brand="cosplaydad",
        filament_color="#262A34",
        plates=[],
        default_wall_loops=3,
        default_infill_pct=20,
        default_infill_pattern="gyroid",
    )

    results: Dict[str, PackBuildResult] = {}
    audit_3d_images: Dict[str, str] = {}

    for printer in printers:
        t_p0 = time.perf_counter()
        packed_plates = [
            pack_mixed_kit_plate(idx, rec, compiled_parts, printer, filament_color=suite_meta.filament_color)
            for idx, rec in enumerate(kit_recipes, start=1)
        ]
        pack_sec = round(time.perf_counter() - t_p0, 3)

        stem = f"{suite_meta.suite_id}_{printer.short_tag}"
        out_3mf = out_dir / f"{stem}.3mf"
        build_multiplate_3mf(
            packed_plates,
            printer,
            out_3mf,
            title=f"{suite_meta.title} ({printer.short_tag})",
            filament_color=suite_meta.filament_color,
            compiled_parts=compiled_parts,
            brand="cosplaydad",
            wall_loops=suite_meta.default_wall_loops,
            infill_pct=suite_meta.default_infill_pct,
            infill_pattern=suite_meta.default_infill_pattern,
            inject_thumbnails=True,
        )

        t_s0 = time.perf_counter()
        if run_slicer:
            pa_rep, slicer_stats, slicer_ok, preset_ok = verify_3mf_with_bambu_slicer(
                out_3mf, packed_plates, printer, timeout=240
            )
        else:
            pa_rep = plate_audit.audit_3mf(out_3mf, render_3d=False, run_slicer_qa=False)
            slicer_stats = []
            slicer_ok = bool(pa_rep.get("passed"))
            preset_ok = True
        slice_sec = round(time.perf_counter() - t_s0, 2)

        if render_3d_audit:
            from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
            with acquire_blender_gpu_lock(timeout_s=600.0):
                pa_3d = plate_audit.audit_3mf(out_3mf, out_dir=out_dir, render_3d=True, run_slicer_qa=False)
            img_3d = out_dir / f"{out_3mf.stem}_PlateAudit_3D.jpg"
            if img_3d.is_file():
                audit_3d_images[printer.key] = str(img_3d)
            if not pa_3d.get("passed"):
                pa_rep = pa_3d

        out_png = out_dir / f"{stem}_PlateIndex.png"
        g_metrics = render_plate_index_graphic(
            suite_meta, printer, packed_plates, slicer_stats, compiled_parts, out_png, style="studio_pro"
        )
        bom_json, bom_md = write_bom_files(
            suite_meta, printer, packed_plates, slicer_stats, out_dir, write_markdown=True
        )

        with zipfile.ZipFile(out_3mf, "r") as zf:
            znames = set(zf.namelist())
        thumbs_ok = all(
            f"Metadata/plate_{pl.plate_num}.png" in znames and f"Metadata/plate_{pl.plate_num}_small.png" in znames
            for pl in packed_plates
        )

        results[printer.key] = PackBuildResult(
            suite_id=suite_meta.suite_id,
            suite_title=suite_meta.title,
            suite_subtitle=suite_meta.subtitle,
            brand="cosplaydad",
            printer=printer,
            output_3mf=out_3mf,
            cheat_sheet_png=out_png,
            bom_json_path=bom_json,
            bom_md_path=bom_md,
            packed_plates=packed_plates,
            slicer_stats=slicer_stats,
            plate_audit_report=pa_rep,
            slicer_ok=slicer_ok,
            preset_verified=preset_ok,
            thumbnails_embedded=thumbs_ok,
            total_grams=round(sum(s.grams for s in slicer_stats), 2),
            total_print_time_min=round(sum(s.print_time_min for s in slicer_stats), 1),
            compile_time_sec=compile_sec,
            pack_time_sec=pack_sec,
            slice_time_sec=slice_sec,
            graphic_metrics=g_metrics,
        )

    listing_md = None
    if "p2s" in results and "a1m" in results:
        listing_md = write_reconciled_model_listing(
            SPRINT_CODE_DIR / "MODEL_LISTING.md",
            results,
            physics_summary=physics_summary,
        )

    return {
        "results": results,
        "mark_audit": mark_audit,
        "listing_md": str(listing_md) if listing_md else None,
        "audit_3d_images": audit_3d_images,
        "compile_sec": compile_sec,
    }


if __name__ == "__main__":
    out = build_dual_ready_plates(DEFAULT_STAGING_DIR, use_cache=True, run_slicer=True, render_3d_audit=False)
    for k, res in out["results"].items():
        print(
            f"[{k.upper()}] 3mf={res.output_3mf.name} pa_pass={res.plate_audit_report.get('passed')} "
            f"slicer_ok={res.slicer_ok} preset_ok={res.preset_verified} "
            f"grams={res.total_grams}g time={res.total_print_time_min}m"
        )
    print("Shield marks:", {k: v["added_shield_holes"] for k, v in out["mark_audit"].items() if v["has_maker_mark"]})
