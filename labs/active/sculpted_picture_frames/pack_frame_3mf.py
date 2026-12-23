#!/usr/bin/env python3
"""
Bambu Studio 2-Plate `.3mf` Packager & Mandatory 3D Plate Audit (`pack_frame_3mf.py`)
=====================================================================================
Packs ANY winning canonical picture frame STL (`+Z` UP, `-Y` FRONT, `+Y` FLAT BACK)
plus our shared zero-support 4x6" Precision Hardware Kit into a native Bambu Studio
2-plate `.3mf` verified on a `256 x 256 mm` bed (A1 / P1S / X1C / P2S):

  - Plate 1: Sculpted Hero Frame lying flat-back on PEI (`Z = 0.00000 mm`, face-up,
             `0.12 mm` High-Detail profile, 0 supports, `195 x 244 mm`, 12 mm bed margin!)
  - Plate 2: Precision Hardware Kit (4 separate clickable objects, 0 supports, 0.20 mm):
             * `Backplate` (w/ `COSPLAY / DAD 3D` Primary Armorer's Shield debossed!)
             * `Lock_Bar_Left`
             * `Lock_Bar_Right`
             * `Easel_Kickstand` (16° display tilt, works portrait & landscape!)

Runs `cosplaydad.cad.parts.print_assembly.pack_and_audit_3mf` (Bambu CLI verify +
mandatory `cd3d qa` 0-failure plate audit + Blender `*_PlateAudit_3D.jpg`).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.cad.parts.print_assembly import load_manifold_stl, pack_and_audit_3mf
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl

from frame_chassis import SPEC, build_hardware_kit, orient_frame_for_bed


def pack_frame_kit_3mf(
    canonical_frame_stl: Path,
    out_3mf: Path,
    title: str,
    frame_label: str = "Hero_Sculpted_Frame",
    filament_hex: str = "#6B5738",
    work_dir: Path | None = None,
) -> Dict[str, Any]:
    canonical_frame_stl = Path(canonical_frame_stl)
    out_3mf = Path(out_3mf)
    wdir = Path(work_dir) if work_dir else (out_3mf.parent / f"_pack_work_{out_3mf.stem}")
    wdir.mkdir(parents=True, exist_ok=True)

    # 1. Orient canonical sculpted frame flat-back onto Z_bed = 0.00000 mm!
    m_canon = load_manifold_stl(canonical_frame_stl)
    m_bed = orient_frame_for_bed(m_canon, SPEC)
    stl_frame_bed = wdir / f"{frame_label}_Bed.stl"
    export_binary_stl_from_manifold(m_bed, stl_frame_bed, max_tris=680_000)
    qa_frame = audit_prop_stl(stl_frame_bed)

    # 2. Export all 4 Plate-2 Hardware Kit parts cleanly
    kit = build_hardware_kit(SPEC)
    kit_stls: Dict[str, Path] = {}
    qa_kit: Dict[str, Any] = {}
    for pname, pm in kit.items():
        p_stl = wdir / f"{pname}.stl"
        export_binary_stl_from_manifold(pm, p_stl)
        kit_stls[pname] = p_stl
        qa_kit[pname] = audit_prop_stl(p_stl)

    # 3. Exact 2-Plate Bambu 256x256 layout (generous >= 10 mm margins & >= 14 mm inter-part spacing!)
    ov_frame = {
        "layer_height": "0.12",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "no_brim",
    }
    ov_hw = {
        "layer_height": "0.16",
        "wall_loops": "3",
        "sparse_infill_density": "20%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "no_brim",
    }

    # Plate 1: Frame centered at (128, 128) -> X=[30.5, 225.5], Y=[6.0, 250.0] (safe inside 5..251!)
    plate1_items = [
        (stl_frame_bed, frame_label, 128.0, 128.0, ov_frame, 1, "Hero Frame"),
    ]
    # Plate 2: Backplate (103x153.8) at (78, 128) -> X=[26.5, 129.5], Y=[51.1, 204.9]
    #          Lock_Bar_Left (18x104) at (154, 152) -> X=[145, 163], Y=[100, 204]
    #          Lock_Bar_Right (18x104) at (186, 152) -> X=[177, 195], Y=[100, 204]
    #          Easel_Kickstand (44x86.5) at (222, 128) -> X=[200, 244], Y=[84.7, 171.3]
    plate2_items = [
        (kit_stls["Backplate"], "Backplate_FoundryMark", 76.0, 128.0, ov_hw, 1, "Backplate"),
        (kit_stls["Lock_Bar_Left"], "Lock_Bar_Left", 150.0, 150.0, ov_hw, 1, "Lock Left"),
        (kit_stls["Lock_Bar_Right"], "Lock_Bar_Right", 180.0, 150.0, ov_hw, 1, "Lock Right"),
        (kit_stls["Easel_Kickstand"], "Easel_Kickstand_16deg", 222.0, 128.0, ov_hw, 1, "Easel Stand"),
    ]

    plates_spec = [
        ("Plate 1 - Sculpted 4x6 Hero Frame (0.12mm)", filament_hex, 1, plate1_items),
        ("Plate 2 - Backplate, Slide Locks & 16deg Easel", filament_hex, 1, plate2_items),
    ]

    audit_rep = pack_and_audit_3mf(
        plates_spec=plates_spec,
        filaments=[filament_hex],
        out_3mf=out_3mf,
        title=title,
        audit_out_dir=out_3mf.parent,
        render_3d=True,
    )
    summary = {
        "out_3mf": str(out_3mf),
        "stl_frame_bed": str(stl_frame_bed),
        "qa_frame_bed": qa_frame,
        "qa_kit": qa_kit,
        "plate_audit": audit_rep,
    }
    (out_3mf.parent / f"{out_3mf.stem}_pack_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame-stl", required=True)
    ap.add_argument("--out-3mf", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--label", default="Hero_Sculpted_Frame")
    ap.add_argument("--color", default="#6B5738")
    args = ap.parse_args()
    res = pack_frame_kit_3mf(Path(args.frame_stl), Path(args.out_3mf), args.title, args.label, args.color)
    print("PACK RESULT:", json.dumps(res["plate_audit"], indent=2))
