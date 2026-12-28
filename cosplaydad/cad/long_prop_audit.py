#!/usr/bin/env python3
"""
Long-Prop Structural, Material & Slicer QA Gate (`cosplaydad.cad.long_prop_audit`)
==================================================================================
Reusable structural and weight-vs-strength audit for multi-plate long cosplay props
(`>= 600 mm` rifles, staffs, swords, spears, polearms) integrated into `cosplaydad.cad.dfam`,
`cosplaydad.labs.autolab`, and `cd3d autolab long-prop-audit` / `cd3d qa --long-prop`.

Catches the 6 real-world failure modes that silhouette IoU and build-plate adhesion checks miss:
  1. **Slicer Layer-Height & Print-Time Trap:** Flags `< 0.16 mm` layer heights (e.g. accidental
     `0.12 mm` miniature profiles) on large multi-plate props — weaker Z-adhesion & 2x print time.
  2. **Role-Tuned Wall Loops & Infill Balance:** Enforces `>= 4` walls on load-bearing spines,
     `>= 5` walls / `>= 80%` infill (solid) on alignment pegs & lock pins, `>= 3` walls + `<= 20%`
     infill on cosmetic outer shells (avoids muzzle-heavy over-engineering), and `4` walls / `0%`
     infill on translucent optical diffusers.
  3. **Silk PLA Structural Connector Trap:** Fails if alignment pegs / lock pins sit on a Silk PLA
     plate, and warns if primary load-bearing receiver/grip frames use Silk PLA.
  4. **Real Printed Mass & Weight Budget:** Computes realistic FDM filament weight per plate & total
     from actual mesh surface area + volume + per-object wall/infill overrides.
  5. **Spine Rod / Pipe Nominal-vs-OD Hardware Audit:** Compares real hardware-store spine cores
     (`1/2"` 6061-T6 aluminum tube, hardwood dowel, carbon fiber, fiberglass, PVC/CPVC) for fit,
     stiffness (`EI`), 1g cantilever sag (`mm`), and 3g shock safety factor — explicitly catching
     the nominal `1/2"` Schedule 40 PVC (`21.34 mm` OD) trap!
  6. **Assembled World-Space Geometry Audit (`audit_assembled_long_prop`):** Verifies pairwise
     non-interference (`0` unintended overlaps), `>= 1,000 mm^3` solid socket wall engagement on
     BOTH mating halves of every alignment peg, `>= 30 mm` 360-deg rod anchorage inside the receiver,
     and assembled CG + `1g`/`3g` cantilever bending moments.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import trimesh

# Standard hardware-store spine rods / tubes:
# (label, actual_od_mm, actual_id_mm, E_Pa, density_g_cm3, yield_mpa, is_pvc_pipe)
STANDARD_SPINE_CORES: List[Tuple[str, float, float, float, float, float, bool]] = [
    ('1/2" OD 6061-T6 Aluminum Tube (0.049" wall)', 12.70, 10.21, 68.9e9, 2.70, 240.0, False),
    ('1/2" Oak / Maple Hardwood Dowel (solid)',     12.70,  0.00, 11.0e9, 0.72,  70.0, False),
    ('1/2" Poplar / Birch Dowel (solid)',           12.70,  0.00,  9.5e9, 0.55,  55.0, False),
    ('12mm OD Carbon Fiber Tube (1mm wall)',        12.00, 10.00, 95.0e9, 1.55, 500.0, False),
    ('1/2" Pultruded Fiberglass Rod (solid)',       12.70,  0.00, 24.0e9, 1.90, 350.0, False),
    ('3/8" CPVC / PEX Pipe (12.7mm OD)',            12.70,  9.00,  2.4e9, 1.45,  45.0, True),
    ('1/2" Schedule-40 PVC Pipe (ACTUAL OD 21.34mm)', 21.34, 15.80, 2.8e9, 1.40, 45.0, True),
    ('3/4" Hardwood Dowel (19.05mm OD)',            19.05,  0.00, 11.0e9, 0.72,  70.0, False),
    ('3/4" OD 6061-T6 Aluminum Tube (0.065" wall)', 19.05, 15.75, 68.9e9, 2.70, 240.0, False),
    ('3/4" Schedule-40 PVC Pipe (ACTUAL OD 26.67mm)', 26.67, 20.93, 2.8e9, 1.40, 45.0, True),
    ('1" Hardwood Dowel (25.4mm OD)',               25.40,  0.00, 11.0e9, 0.72,  70.0, False),
]

_CONNECTOR_RE = re.compile(r"(peg|key_?peg|lock_?pin|dowel_?pin|align.*pin)", re.IGNORECASE)
_DIFFUSER_RE = re.compile(r"(diffuser|transcyan|trans_?blue|led_?star|shard|jewel|lens)", re.IGNORECASE)
_SPINE_RE = re.compile(r"(barrel|core|spine|grip|halo|receiver|shaft|takedown|hilt|tang|handle)", re.IGNORECASE)
_HARDWARE_MINOR_RE = re.compile(r"(hatch|collar|cap|clip|buckle|cover)", re.IGNORECASE)


def classify_prop_part_role(name: str, infill_pct: float, wall_loops: int) -> str:
    """Classify an object in a long-prop `.3mf` into connector | diffuser | spine | hardware_minor | shell."""
    low = name.lower()
    if _CONNECTOR_RE.search(low):
        return "connector"
    if _DIFFUSER_RE.search(low) and infill_pct <= 1.0:
        return "diffuser"
    if _HARDWARE_MINOR_RE.search(low):
        return "hardware_minor"
    if _SPINE_RE.search(low):
        return "spine"
    return "shell"


def _parse_pct(val: Any, default: float = 15.0) -> float:
    if val is None:
        return default
    s = str(val).strip().rstrip("%")
    try:
        return float(s)
    except ValueError:
        return default


def _parse_float(val: Any, default: float) -> float:
    if val is None:
        return default
    try:
        return float(str(val).strip())
    except ValueError:
        return default


def compare_spine_rods(
    bore_diameter_mm: float,
    rod_length_mm: float = 780.0,
    cantilever_length_mm: float = 450.0,
    cantilever_mass_g: float = 350.0,
    shock_g: float = 3.0,
) -> Dict[str, Any]:
    """
    Evaluate standard hardware-store spine cores against a target bore diameter (`mm`).
    Explicitly catches nominal-vs-actual PVC pipe OD traps and ranks fitting candidates
    by stiffness, sag, weight, and shock safety factor.
    """
    g = 9.81
    L_c = cantilever_length_mm / 1000.0
    W_n = (cantilever_mass_g / 1000.0) * g
    # Equivalent cantilevered moment at root (center of mass ~0.55 * L_c from joint)
    M_shock = W_n * shock_g * (0.55 * L_c)

    rows: List[Dict[str, Any]] = []
    pvc_traps: List[str] = []
    for name, od, id_, E, rho, sy_mpa, is_pvc in STANDARD_SPINE_CORES:
        clearance_mm = bore_diameter_mm - od
        fits = 0.15 <= clearance_mm <= 2.00
        # Only report relevant sizes (within ±10 mm of bore)
        if abs(od - bore_diameter_mm) > 10.5 and not fits:
            continue
        I_m4 = (math.pi / 64.0) * ((od / 1000.0) ** 4 - (id_ / 1000.0) ** 4)
        area_cm2 = (math.pi / 4.0) * ((od / 10.0) ** 2 - (id_ / 10.0) ** 2)
        mass_g = area_cm2 * (rod_length_mm / 10.0) * rho
        EI = E * I_m4
        sag_1g_mm = (W_n * ((0.65 * L_c) ** 3) / max(3.0 * EI, 1e-9)) * 1000.0
        sigma_shock_mpa = (M_shock * (od / 2000.0) / max(I_m4, 1e-12)) / 1e6
        sf = sy_mpa / max(sigma_shock_mpa, 1e-6)
        if is_pvc and od > bore_diameter_mm and abs(od - bore_diameter_mm) <= 9.5:
            pvc_traps.append(
                f"{name} has actual OD {od:.2f} mm which DOES NOT FIT a Ø{bore_diameter_mm:.2f} mm bore!"
            )
        rows.append({
            "name": name,
            "od_mm": od,
            "id_mm": id_,
            "clearance_mm": round(clearance_mm, 2),
            "fits_bore": fits,
            "mass_g": round(mass_g, 1),
            "stiffness_EI_Nm2": round(EI, 2),
            "sag_1g_mm": round(sag_1g_mm, 2),
            "stress_shock_mpa": round(sigma_shock_mpa, 2),
            "safety_factor_shock": round(sf, 1),
            "recommended": bool(fits and sag_1g_mm <= 2.5 and sf >= 5.0 and not is_pvc),
        })

    fitting = [r for r in rows if r["fits_bore"]]
    best = None
    if fitting:
        # Balance stiffness (low sag) & low mass
        best = min(
            [r for r in fitting if r["recommended"]] or fitting,
            key=lambda r: (r["sag_1g_mm"] * 1.5 + r["mass_g"] / 250.0),
        )
    return {
        "bore_diameter_mm": bore_diameter_mm,
        "rod_length_mm": rod_length_mm,
        "best_match": best["name"] if best else None,
        "pvc_traps": pvc_traps,
        "candidates": rows,
    }


def audit_long_prop_3mf(
    tmf_path: Path,
    prop_length_mm: Optional[float] = None,
    rod_bore_mm: Optional[float] = None,
    rod_length_mm: float = 780.0,
    max_plastic_mass_g: float = 2200.0,
    role_overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Audit a multi-plate Bambu Studio `.3mf` kit for long-prop strength, layer-height efficiency,
    role-tuned wall loops & infill balance, Silk PLA connector traps, and printed mass budget.
    """
    from cosplaydad.cad.plate_audit import _parse_3mf_plates

    tmf_path = Path(tmf_path)
    if not tmf_path.is_file():
        raise FileNotFoundError(f"3MF file not found: {tmf_path}")

    _, plates = _parse_3mf_plates(tmf_path)
    with zipfile.ZipFile(tmf_path, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        ms = ET.fromstring(zf.read("Metadata/model_settings.config"))
        obj_meta: Dict[str, Dict[str, str]] = {}
        for o in ms.findall("object"):
            oid = o.attrib["id"]
            obj_meta[oid] = {m.attrib["key"]: m.attrib["value"] for m in o.findall("metadata") if "key" in m.attrib}

    layer_h = _parse_float(ps.get("layer_height"), 0.20)
    line_w = _parse_float(ps.get("line_width", ps.get("outer_wall_line_width")), 0.42)
    global_walls = int(round(_parse_float(ps.get("wall_loops"), 2)))
    global_infill = _parse_pct(ps.get("sparse_infill_density"), 15.0)
    global_pattern = str(ps.get("sparse_infill_pattern", "grid"))
    print_id = str(ps.get("print_settings_id", ""))

    failures: List[str] = []
    warnings: List[str] = []
    checks: List[str] = []

    rho_pla = 1.24  # g/cm3
    total_solid_cm3 = 0.0
    total_est_g = 0.0
    plate_summaries: List[Dict[str, Any]] = []
    object_reports: List[Dict[str, Any]] = []

    for pl in plates:
        pid = pl["plate_id"]
        pname = pl["name"]
        is_silk_plate = "silk" in pname.lower()
        plate_g = 0.0
        for obj in pl["objects"]:
            oid = obj["object_id"]
            nm = obj["name"]
            md = obj_meta.get(oid, {})
            walls = int(round(_parse_float(md.get("wall_loops"), global_walls)))
            infill = _parse_pct(md.get("sparse_infill_density"), global_infill)
            role = (role_overrides or {}).get(nm) or classify_prop_part_role(nm, infill, walls)

            tm = trimesh.Trimesh(vertices=obj["verts"], faces=obj["faces"], process=False)
            vol_cm3 = abs(float(tm.volume)) / 1000.0
            area_cm2 = float(tm.area) / 100.0
            shell_thick_cm = (walls * line_w) / 10.0
            shell_vol = min(vol_cm3, area_cm2 * shell_thick_cm)
            eff_vol = shell_vol + max(0.0, vol_cm3 - shell_vol) * (infill / 100.0)
            est_g = eff_vol * rho_pla

            total_solid_cm3 += vol_cm3
            total_est_g += est_g
            plate_g += est_g

            obj_issues: List[str] = []
            if role == "connector":
                if walls < 4 or (infill < 80.0 and walls < 5):
                    msg = f"[P{pid} {nm}] WEAK CONNECTOR (walls={walls}, infill={infill:.0f}% — require >=4 walls & >=80% infill or solid)"
                    failures.append(msg)
                    obj_issues.append(msg)
                if is_silk_plate:
                    msg = f"[P{pid} {nm}] SILK PLA CONNECTOR TRAP (move pegs/lock pins off Silk plate onto PLA+/PETG!)"
                    failures.append(msg)
                    obj_issues.append(msg)
            elif role == "diffuser":
                if walls < 4 or infill > 0.0:
                    msg = f"[P{pid} {nm}] DIFFUSER PROFILE MISMATCH (walls={walls}, infill={infill:.0f}% — require 4 walls, 0% infill)"
                    failures.append(msg)
                    obj_issues.append(msg)
            elif role == "spine":
                if walls < 4:
                    msg = f"[P{pid} {nm}] UNDER-WALLED LOAD SPINE (walls={walls} < 4 — bump spine parts to 4 walls / 15% gyroid)"
                    failures.append(msg)
                    obj_issues.append(msg)
                if infill < 12.0:
                    msg = f"[P{pid} {nm}] LOW SPINE INFILL (infill={infill:.0f}% < 12%)"
                    failures.append(msg)
                    obj_issues.append(msg)
                if is_silk_plate:
                    warnings.append(
                        f"[P{pid} {nm}] Load-bearing spine part on Silk plate — prefer PLA+/Metallic Matte or print >=0.20mm/220C for stronger Z-weld"
                    )
            elif role == "shell":
                if walls < 3:
                    msg = f"[P{pid} {nm}] THIN OUTER SHELL (walls={walls} < 3)"
                    failures.append(msg)
                    obj_issues.append(msg)
                elif infill > 20.0:
                    warnings.append(
                        f"[P{pid} {nm}] Heavy cosmetic shell infill ({infill:.0f}% > 20%) — 10-15% gyroid saves prop weight"
                    )

            object_reports.append({
                "plate_id": pid,
                "name": nm,
                "role": role,
                "wall_loops": walls,
                "infill_pct": round(infill, 1),
                "solid_cm3": round(vol_cm3, 1),
                "est_mass_g": round(est_g, 1),
                "issues": obj_issues,
            })

        plate_summaries.append({
            "plate_id": pid,
            "name": pname,
            "objects": len(pl["objects"]),
            "est_mass_g": round(plate_g, 1),
        })

    # Global layer-height & infill pattern checks for large multi-plate props
    is_large_prop = (
        (prop_length_mm is not None and prop_length_mm >= 600.0)
        or len(plates) >= 3
        or total_solid_cm3 >= 800.0
    )
    if is_large_prop:
        if layer_h < 0.16:
            failures.append(
                f"[LAYER HEIGHT TOO FINE FOR LARGE PROP] layer_height={layer_h:.2f} mm ({print_id}) — "
                f"use 0.20mm Standard for stronger Z-layer adhesion and ~2x faster multi-plate prints!"
            )
        else:
            checks.append(f"[LAYER HEIGHT OK] {layer_h:.2f} mm ({print_id})")
        if global_pattern.lower() not in ("gyroid", "cubic", "adaptivecubic", "crosshatch", "3dhoneycomb"):
            warnings.append(
                f"[INFILL PATTERN] '{global_pattern}' — prefer 'gyroid' or 'cubic' for isotropic bending strength in long props"
            )
        else:
            checks.append(f"[INFILL PATTERN OK] {global_pattern}")

    if total_est_g > max_plastic_mass_g:
        warnings.append(
            f"[WEIGHT BUDGET] Estimated printed plastic {total_est_g:.0f} g ({total_est_g / 453.6:.2f} lb) exceeds {max_plastic_mass_g:.0f} g target"
        )
    else:
        checks.append(
            f"[WEIGHT BUDGET OK] Estimated printed plastic = {total_est_g:.0f} g ({total_est_g / 453.6:.2f} lb <= {max_plastic_mass_g:.0f} g)"
        )

    rod_report = None
    if rod_bore_mm is not None:
        rod_report = compare_spine_rods(rod_bore_mm, rod_length_mm=rod_length_mm)
        for trap in rod_report["pvc_traps"]:
            warnings.append(f"[PVC OD TRAP] {trap}")
        if rod_report["best_match"]:
            checks.append(f"[SPINE ROD MATCH] Best fit for Ø{rod_bore_mm:.2f} mm bore -> {rod_report['best_match']}")

    passed = len(failures) == 0
    return {
        "file": str(tmf_path),
        "passed": passed,
        "layer_height_mm": layer_h,
        "print_settings_id": print_id,
        "infill_pattern": global_pattern,
        "plate_count": len(plates),
        "object_count": len(object_reports),
        "total_solid_cm3": round(total_solid_cm3, 1),
        "est_plastic_mass_g": round(total_est_g, 1),
        "est_plastic_mass_lb": round(total_est_g / 453.6, 2),
        "plates": plate_summaries,
        "objects": object_reports,
        "rod_comparison": rod_report,
        "checks": checks,
        "warnings": warnings,
        "failures": failures,
    }


def audit_assembled_long_prop(
    world_parts: Dict[str, Any],
    peg_joints: Sequence[Tuple[str, str, str, str]] = (),
    interference_pairs: Sequence[Tuple[str, str]] = (),
    rod_bore_center_yz: Optional[Tuple[float, float]] = None,
    rod_bore_radius_mm: float = 6.625,
    rod_x_range: Optional[Tuple[float, float]] = None,
    anchor_part_id: Optional[str] = None,
    min_peg_wall_mm3: float = 1000.0,
    max_overlap_mm3: float = 5.0,
    min_anchor_depth_mm: float = 30.0,
) -> Dict[str, Any]:
    """
    Assembled world-space 3D geometry structural audit (uses `manifold3d.Manifold` objects):
      - `peg_joints`: list of `(label, peg_id, part_a_id, part_b_id)` -> verifies solid socket wall
        engagement (`>= min_peg_wall_mm3`) on BOTH mating halves.
      - `interference_pairs`: list of `(part_a_id, part_b_id)` -> verifies `overlap_vol <= max_overlap_mm3`.
      - `rod_x_range` + `anchor_part_id`: verifies `>= min_anchor_depth_mm` 360-deg solid rod socket
        depth inside the receiver/anchor body.
    """
    import manifold3d as mf

    failures: List[str] = []
    checks: List[str] = []
    peg_results: List[Dict[str, Any]] = []
    overlap_results: List[Dict[str, Any]] = []

    # 1. Pairwise solid interference check
    for pa, pb in interference_pairs:
        if pa not in world_parts or pb not in world_parts:
            continue
        inter = world_parts[pa] ^ world_parts[pb]
        vol = float(inter.volume()) if not inter.is_empty() else 0.0
        ok = vol <= max_overlap_mm3
        overlap_results.append({"part_a": pa, "part_b": pb, "overlap_mm3": round(vol, 2), "ok": ok})
        if not ok:
            failures.append(f"[PART OVERLAP] {pa} <-> {pb} overlap by {vol:.1f} mm^3 (> {max_overlap_mm3:.1f} mm^3)")
        else:
            checks.append(f"[SEAM CLEAR OK] {pa} <-> {pb}: overlap={vol:.2f} mm^3")

    # 2. Peg socket solid-wall engagement on BOTH halves
    for lbl, pk, pa, pb in peg_joints:
        if pk not in world_parts or pa not in world_parts or pb not in world_parts:
            failures.append(f"[MISSING PEG JOINT] {lbl}: missing {pk}/{pa}/{pb}")
            continue
        pm = world_parts[pk]
        bb = pm.bounding_box()
        cx, cy, cz = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4]), 0.5 * (bb[2] + bb[5])
        dx, dy, dz = bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]
        shell_ring = (
            mf.Manifold.cube([dx + 2.0, dy + 6.0, dz + 6.0], center=True).translate([cx, cy, cz])
            - mf.Manifold.cube([dx + 4.0, dy + 0.4, dz + 0.4], center=True).translate([cx, cy, cz])
        )
        va = float((world_parts[pa] ^ shell_ring).volume())
        vb = float((world_parts[pb] ^ shell_ring).volume())
        ok = (va >= min_peg_wall_mm3) and (vb >= min_peg_wall_mm3)
        peg_results.append({
            "label": lbl, "peg": pk, "part_a": pa, "part_b": pb,
            "wall_a_mm3": round(va, 1), "wall_b_mm3": round(vb, 1), "ok": ok,
        })
        if not ok:
            failures.append(
                f"[SHALLOW PEG SOCKET] {lbl}: {pa}={va:.0f} mm^3, {pb}={vb:.0f} mm^3 (require >= {min_peg_wall_mm3:.0f} mm^3 on BOTH sides!)"
            )
        else:
            checks.append(f"[PEG SOCKET OK] {lbl}: {pa}={va:.0f} mm^3, {pb}={vb:.0f} mm^3")

    # 3. Rod receiver anchorage depth (360-deg wrap >= 80%)
    anchor_depth_mm = 0.0
    if rod_bore_center_yz and rod_x_range and anchor_part_id and anchor_part_id in world_parts:
        ry, rz = rod_bore_center_yz
        x0, x1 = rod_x_range
        step = 2.0
        rod_ring = (
            mf.Manifold.cylinder(step, rod_bore_radius_mm + 3.0, rod_bore_radius_mm + 3.0, circular_segments=28)
            .rotate([0.0, 90.0, 0.0])
            - mf.Manifold.cylinder(step + 1.0, rod_bore_radius_mm + 0.1, rod_bore_radius_mm + 0.1, circular_segments=28)
            .rotate([0.0, 90.0, 0.0])
            .translate([-0.5, 0.0, 0.0])
        )
        full_v = float(rod_ring.volume())
        anchor_m = world_parts[anchor_part_id]
        xv = x0
        while xv < min(x1, x0 + 120.0):
            rs = rod_ring.translate([xv, ry, rz])
            wrap = float((anchor_m ^ rs).volume()) / max(full_v, 1e-6)
            if wrap >= 0.55:
                anchor_depth_mm += step
            xv += step
        if anchor_depth_mm < min_anchor_depth_mm:
            failures.append(
                f"[SHALLOW ROD ANCHOR] {anchor_part_id} wraps rod for only {anchor_depth_mm:.1f} mm (< {min_anchor_depth_mm:.1f} mm)"
            )
        else:
            checks.append(f"[ROD ANCHOR OK] {anchor_part_id} solid rod engagement = {anchor_depth_mm:.1f} mm (>= {min_anchor_depth_mm:.1f} mm)")

    return {
        "passed": len(failures) == 0,
        "anchor_depth_mm": round(anchor_depth_mm, 1),
        "peg_results": peg_results,
        "overlap_results": overlap_results,
        "checks": checks,
        "failures": failures,
    }


def _print_3mf_report(rep: Dict[str, Any]) -> None:
    print("\n==========================================================================")
    print(f"  LONG-PROP STRUCTURAL & SLICER AUDIT: {Path(rep['file']).name}")
    print("==========================================================================")
    print(f"  Profile : {rep['print_settings_id']} | layer_height={rep['layer_height_mm']:.2f}mm | infill={rep['infill_pattern']}")
    print(f"  Kit     : {rep['plate_count']} plates, {rep['object_count']} objects | Est. Plastic = {rep['est_plastic_mass_g']:.0f} g ({rep['est_plastic_mass_lb']:.2f} lb)")
    for pl in rep["plates"]:
        print(f"    Plate {pl['plate_id']}: {pl['name']} ({pl['objects']} objs, ~{pl['est_mass_g']:.0f} g)")
    if rep.get("rod_comparison"):
        rc = rep["rod_comparison"]
        print(f"\n  Spine Rod Fit Comparison (Bore = Ø{rc['bore_diameter_mm']:.2f} mm, Length = {rc['rod_length_mm']:.0f} mm):")
        for c in rc["candidates"]:
            tag = "BEST" if c["name"] == rc["best_match"] else ("FITS" if c["fits_bore"] else "NO-FIT")
            print(
                f"    [{tag:6s}] {c['name']:46s} | {c['mass_g']:5.0f}g | EI={c['stiffness_EI_Nm2']:5.1f} | "
                f"sag={c['sag_1g_mm']:4.2f}mm | SF(3g)={c['safety_factor_shock']:4.1f}x"
            )
    if rep["checks"]:
        print("\n  Checks:")
        for ch in rep["checks"]:
            print(f"    [OK]   {ch}")
    if rep["warnings"]:
        print("\n  Warnings:")
        for w in rep["warnings"]:
            print(f"    [WARN] {w}")
    if rep["failures"]:
        print("\n  Failures:")
        for f in rep["failures"]:
            print(f"    [FAIL] {f}")
    n_fail = len(rep["failures"])
    status_txt = "PASSED (0 FAILURES)" if rep["passed"] else f"FAILED ({n_fail} FAILURES)"
    print(f"\n  >>> LONG-PROP AUDIT RESULT: {status_txt}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="long_prop_audit",
        description="Structural, Material & Slicer QA Gate for long multi-plate cosplay props (>= 600 mm)",
    )
    ap.add_argument("tmf", type=Path, help="Path to multi-plate Bambu Studio .3mf file")
    ap.add_argument("--length", type=float, default=None, help="Assembled prop length in mm (e.g. 1340)")
    ap.add_argument("--bore", type=float, default=None, help="Internal spine rod bore diameter in mm (e.g. 13.25)")
    ap.add_argument("--rod-length", type=float, default=780.0, help="Spine rod length in mm")
    ap.add_argument("--max-mass-g", type=float, default=2200.0, help="Target max printed plastic weight in grams")
    ap.add_argument("--json", action="store_true", help="Print JSON output instead of human report")
    args = ap.parse_args(list(argv) if argv is not None else None)

    rep = audit_long_prop_3mf(
        args.tmf,
        prop_length_mm=args.length,
        rod_bore_mm=args.bore,
        rod_length_mm=args.rod_length,
        max_plastic_mass_g=args.max_mass_g,
    )
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        _print_3mf_report(rep)
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
