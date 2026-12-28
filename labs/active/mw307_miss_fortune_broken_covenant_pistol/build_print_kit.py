#!/usr/bin/env python3
"""
MW_307 Production Split, Keyed Alignment Kit & Bambu 3MF Packer (V7 Clean Unmarked)
===================================================================================
Miss Fortune — Broken Covenant Prestige Pistol (370.0 mm Adult Cosplay Scale)

Takes the V7 Class-A Surface-Craft Pistol (`0/0/0/1` closed watertight manifold,
ZERO exterior maker mark, ZERO sawtooth pixel texture, ZERO coarse faceting) and
engineers the print-ready Bambu 256×256 single-plate kit:
  1. Preserves the full, silky-smooth UNMARKED convex baroque bell pommel dome
     (NO maker's mark on the outside of the prop!).
  2. Splits cleanly at architectural shoulder `gx = 148.0 mm` (lower cradle begins at
     `gx = 150.5 mm`, so `01_Front_Muzzle_Barrel` has a 100% clean flat circular PEI
     foot with ZERO hanging split-seam slivers!).
  3. Carves DUAL Goldilocks-clearance self-centering hex anti-twist sockets (`+0.19 mm/side`
     XY slip gap, `+0.28 mm` Z end gap, `1.0 mm` lead-in chamfer) with TWO horizontal-grain
     printable hex alignment keys (`20 mm` main core + `10 mm` upper anti-twist key).
  4. Audits every part (`0/0/0/1` watertight + `audit_surface_spikes` + DfAM + CoM stability
     + `0.0000 mm³` key clash).
  5. Packs native Bambu Studio `.3mf` (`0.20mm Standard @BBL P2S` with Studio Easy-Peel
     Single-Wall Slim Tree Supports: `tree_slim`, `tree_support_wall_count=1`,
     `support_top_z_distance=0.3`, `support_object_xy_distance=0.7`, `42°` threshold)
     and runs BOTH `plate_audit` (3D visual plate check) AND real Bambu Studio CLI
     slicer QA (`cosplaydad.cad.bambu_slice_qa`)!
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings
from cosplaydad.cad.geom_utils import batch_union, loft_rings_manifold
from cosplaydad.cad.parts.print_assembly import pack_and_audit_3mf, split_manifold_localized
from cosplaydad.cad.stl_io import (
    audit_dfam_part,
    audit_prop_stl,
    audit_surface_spikes,
    export_watertight_stl,
)
from cosplaydad.config import find_drive_root

from pistol_engine import PistolSculptConfig, build_pistol_manifold_gun_frame

SPLIT_GX_MM = 148.0


def _build_goldilocks_hex_key_x(
    across_flats_mm: float,
    half_length_mm: float,
    center: Tuple[float, float, float],
    xy_clearance_per_side_mm: float = 0.19,
    z_end_clearance_mm: float = 0.28,
    chamfer_mm: float = 1.4,
    lead_in_chamfer_mm: float = 1.0,
) -> Dict[str, Any]:
    """
    Build a pristine, zero-degenerate-triangle Goldilocks-clearance double-ended
    hexagonal anti-twist alignment key (along gun X axis) + matching self-centering
    mortise cutter with flared split-plane lead-in chamfer.
    """

    def _hex_ring_x(x_val: float, af: float) -> np.ndarray:
        r_circ = af / math.sqrt(3.0)
        angs = np.deg2rad([0.0, 60.0, 120.0, 180.0, 240.0, 300.0])
        return np.column_stack([np.full(6, x_val), r_circ * np.cos(angs), r_circ * np.sin(angs)])

    af_k = across_flats_mm
    hl_k = half_length_mm
    key_local_x = loft_rings_manifold(
        [
            _hex_ring_x(-hl_k, max(2.0, af_k - 2.0 * chamfer_mm)),
            _hex_ring_x(-(hl_k - chamfer_mm), af_k),
            _hex_ring_x(+(hl_k - chamfer_mm), af_k),
            _hex_ring_x(+hl_k, max(2.0, af_k - 2.0 * chamfer_mm)),
        ],
        cap_start=True,
        cap_end=True,
    )

    af_m = af_k + 2.0 * xy_clearance_per_side_mm
    hl_m = hl_k + z_end_clearance_mm
    af_mouth = af_m + 2.0 * lead_in_chamfer_mm
    mort_local_x = loft_rings_manifold(
        [
            _hex_ring_x(-hl_m, max(2.0, af_m - 1.2)),
            _hex_ring_x(-(hl_m - 0.6), af_m),
            _hex_ring_x(-lead_in_chamfer_mm, af_m),
            _hex_ring_x(0.0, af_mouth),
            _hex_ring_x(+lead_in_chamfer_mm, af_m),
            _hex_ring_x(+(hl_m - 0.6), af_m),
            _hex_ring_x(+hl_m, max(2.0, af_m - 1.2)),
        ],
        cap_start=True,
        cap_end=True,
    )

    cx, cy, cz = center
    return {
        "key_world": key_local_x.translate([cx, cy, cz]),
        "key_local_printable": key_local_x,
        "mortise_cutter": mort_local_x.translate([cx, cy, cz]),
        "specs": {
            "across_flats_mm": af_k,
            "half_length_mm": hl_k,
            "total_length_mm": 2.0 * hl_k,
            "total_xy_clearance_mm": round(2.0 * xy_clearance_per_side_mm, 3),
            "z_end_clearance_mm": z_end_clearance_mm,
            "center": [cx, cy, cz],
        },
    }


def _place_on_bed_z0(m: mf.Manifold) -> mf.Manifold:
    """Center X/Y at origin and set min Z strictly to 0.0000 mm."""
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def main() -> None:
    drive = Path(find_drive_root())
    mw_dir = drive / "04_MakerWorld_Models" / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol"
    stl_dir = mw_dir / "04_Final_STL"
    prof_dir = mw_dir / "06_Bambu_3MF_Profile"
    session_dir = drive / "05_Concept_Vault_And_Lookbooks" / "MW_307_Miss_Fortune_Pistol_AutoLab"
    kit_dir = session_dir / "04_Print_Kit"
    for d in (stl_dir, prof_dir, kit_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("=== 1. Building V7 Class-A Surface-Craft Pistol (370.0 mm, UNMARKED Exterior) ===")
    cfg = PistolSculptConfig(version=7)
    gun_clean = build_pistol_manifold_gun_frame(cfg)
    gb0 = gun_clean.bounding_box()
    print(f"V7 gun bbox: {[round(float(x), 2) for x in gb0]} | raw_tris={gun_clean.num_tri():,}")

    # Export full assembled single-piece reference STL (upright resting cleanly on Z=0, NO external mark!)
    full_ref_stl = stl_dir / "00_Full_Assembled_Display_Reference.stl"
    export_watertight_stl(_place_on_bed_z0(gun_clean), full_ref_stl, max_tris=480_000)
    qa_full = audit_prop_stl(full_ref_stl)
    sp_full = audit_surface_spikes(full_ref_stl)
    print("Full Assembled Reference QA:", json.dumps(qa_full, indent=2))
    print("Full Assembled Surface Spikes:", json.dumps(sp_full, indent=2))
    assert qa_full["qa_pass"] and sp_full["surface_clean"], "Full assembled reference failed QA!"

    print(f"\n=== 2. Splitting at Architectural Shoulder gx = {SPLIT_GX_MM:.1f} mm + Carving Dual Hex Alignment Sockets ===")
    front_raw, rear_raw = split_manifold_localized(gun_clean, axis="x", cut_pos=SPLIT_GX_MM, keep_largest_each=True)

    # Dual Goldilocks-clearance self-centering hex alignment keys (asymmetric = impossible to assemble upside-down!)
    key1 = _build_goldilocks_hex_key_x(
        across_flats_mm=20.0,
        half_length_mm=26.0,
        center=(SPLIT_GX_MM, 0.0, -2.5),
        xy_clearance_per_side_mm=0.19,
        z_end_clearance_mm=0.28,
        chamfer_mm=1.4,
        lead_in_chamfer_mm=1.0,
    )
    key2 = _build_goldilocks_hex_key_x(
        across_flats_mm=10.0,
        half_length_mm=18.0,
        center=(SPLIT_GX_MM, 0.0, 24.5),
        xy_clearance_per_side_mm=0.19,
        z_end_clearance_mm=0.28,
        chamfer_mm=1.0,
        lead_in_chamfer_mm=0.8,
    )

    mortises = batch_union([key1["mortise_cutter"], key2["mortise_cutter"]])
    front_socketed = front_raw - mortises
    rear_socketed = rear_raw - mortises

    clash_f1 = (front_socketed ^ key1["key_world"]).volume()
    clash_r1 = (rear_socketed ^ key1["key_world"]).volume()
    clash_f2 = (front_socketed ^ key2["key_world"]).volume()
    clash_r2 = (rear_socketed ^ key2["key_world"]).volume()
    print(f"Key clash check (must be 0.0000 mm³): F1={clash_f1:.6f}, R1={clash_r1:.6f}, F2={clash_f2:.6f}, R2={clash_r2:.6f}")
    assert max(clash_f1, clash_r1, clash_f2, clash_r2) < 1e-4, "Key clash detected!"

    # Orient ALL 4 parts cleanly onto Bambu PEI Z=0 bed!
    p1_bed = _place_on_bed_z0(front_socketed.rotate([0.0, 90.0, 0.0]))
    p2_bed = _place_on_bed_z0(rear_socketed.rotate([0.0, -90.0, 0.0]))
    # Ensure P2 fits cleanly side-by-side in right column (narrower X, longer Y)
    bb2 = p2_bed.bounding_box()
    if (bb2[3] - bb2[0]) > (bb2[4] - bb2[1]):
        p2_bed = _place_on_bed_z0(p2_bed.rotate([0.0, 0.0, 90.0]))
    k1_bed = _place_on_bed_z0(key1["key_local_printable"].rotate([0.0, 0.0, 90.0]))
    k2_bed = _place_on_bed_z0(key2["key_local_printable"].rotate([0.0, 0.0, 90.0]))

    parts_out = [
        ("01_Front_Muzzle_Barrel.stl", p1_bed, 260_000),
        ("02_Rear_Receiver_Drum_Grip.stl", p2_bed, 340_000),
        ("03_Main_Hex_Alignment_Key.stl", k1_bed, 50_000),
        ("04_Upper_AntiTwist_Hex_Key.stl", k2_bed, 50_000),
    ]

    print("\n=== 3. Exporting & Auditing All 4 Bambu-Oriented Print STLs ===")
    part_reports: Dict[str, Any] = {}
    stl_paths: Dict[str, Path] = {}
    for fname, mani, tri_cap in parts_out:
        p = stl_dir / fname
        export_watertight_stl(mani, p, max_tris=tri_cap)
        shutil.copy2(p, kit_dir / fname)
        qa = audit_prop_stl(p)
        sp = audit_surface_spikes(p)
        dfam = audit_dfam_part(p)
        tm = trimesh.load_mesh(str(p), force="mesh", process=False)
        com = [round(float(x), 2) for x in tm.center_mass]
        z0_verts = tm.vertices[tm.vertices[:, 2] <= 0.15]
        z0_x_range = [round(float(z0_verts[:, 0].min()), 1), round(float(z0_verts[:, 0].max()), 1)] if len(z0_verts) else [0, 0]
        z0_y_range = [round(float(z0_verts[:, 1].min()), 1), round(float(z0_verts[:, 1].max()), 1)] if len(z0_verts) else [0, 0]
        part_reports[fname] = {
            "qa": qa,
            "surface_spikes": sp,
            "dfam": dfam,
            "center_of_mass_mm": com,
            "z0_base_x_mm": z0_x_range,
            "z0_base_y_mm": z0_y_range,
        }
        stl_paths[fname] = p
        z0_area = float(dfam.get("z0_area_mm2") or dfam.get("bed_contact_area_mm2") or dfam.get("z0_contact_area_mm2") or 0.0)
        is_wt = bool(
            qa["is_closed_manifold"]
            and qa["open_edges"] == 0
            and qa["nonmanifold_edges"] == 0
            and qa["degenerate_tris"] == 0
            and qa["islands"] == 1
        )
        print(
            f"  {fname:34s} | dims={qa['dims_mm']} | tris={qa['triangles']:6d} | "
            f"cliff={sp['cliff_area_pct']:.2f}% | watertight={is_wt} | Z0_area={z0_area:.0f}mm² | "
            f"CoM_XY=({com[0]:+.1f},{com[1]:+.1f})"
        )
        assert is_wt and sp["surface_clean"], f"{fname} failed QA: {qa} / {sp}"

    print("\n=== 4. Packing Native Bambu Studio 3MF (0.20mm Standard + Easy-Peel Single-Wall Tree Supports) ===")
    # Mandatory Studio Easy-Peel Single-Wall Slim Tree Support Standard (`prop-qa-gate`):
    easy_peel_tree = {
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "tree_slim",
        "tree_support_wall_count": "1",
        "support_on_build_plate_only": "1",
        "support_threshold_angle": "42",
        "support_top_z_distance": "0.3",
        "support_bottom_z_distance": "0.3",
        "support_object_xy_distance": "0.7",
        "support_interface_top_layers": "2",
        "support_interface_bottom_layers": "2",
    }
    ov_barrel = {
        "wall_loops": "3",
        "sparse_infill_density": "12%",
        "sparse_infill_pattern": "gyroid",
        "brim_type": "outer_only",
        "brim_width": "8",
        **easy_peel_tree,
    }
    ov_rear = {
        "wall_loops": "3",
        "sparse_infill_density": "12%",
        "sparse_infill_pattern": "gyroid",
        "brim_type": "outer_only",
        "brim_width": "10",
        **easy_peel_tree,
    }
    ov_keys = {
        "wall_loops": "5",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "rectilinear",
        "brim_type": "no_brim",
        "brim_width": "0",
        "enable_support": "0",
    }

    filaments = ["#E8E4DC"]  # Paint-ready Matte Ivory / Neutral Light Clay PLA
    plates_spec = [
        (
            "Plate 1 - Full Pistol Kit (Print 2x for Dual-Wield Pair)",
            "#E8E4DC",
            1,
            [
                (stl_paths["01_Front_Muzzle_Barrel.stl"], "01_Front_Muzzle_Barrel", 68.0, 72.0, ov_barrel, 1, "#E8E4DC"),
                (stl_paths["02_Rear_Receiver_Drum_Grip.stl"], "02_Rear_Receiver_Drum_Grip", 194.0, 132.0, ov_rear, 1, "#E8E4DC"),
                (stl_paths["03_Main_Hex_Alignment_Key.stl"], "03_Main_Hex_Alignment_Key", 48.0, 198.0, ov_keys, 1, "#E8E4DC"),
                (stl_paths["04_Upper_AntiTwist_Hex_Key.stl"], "04_Upper_AntiTwist_Hex_Key", 96.0, 198.0, ov_keys, 1, "#E8E4DC"),
            ],
        )
    ]

    out_3mf = prof_dir / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol.3mf"
    audit_rep = pack_and_audit_3mf(
        plates_spec=plates_spec,
        filaments=filaments,
        out_3mf=out_3mf,
        title="MW_307 Miss Fortune Broken Covenant Prestige Pistol (370mm Adult Cosplay V7)",
        audit_out_dir=prof_dir,
        render_3d=True,
    )
    shutil.copy2(out_3mf, kit_dir / out_3mf.name)

    print("\n=== 5. Running Real Bambu Studio CLI Slicer QA (`bambu_slice_qa`) ===")
    slicer_rep = audit_3mf_bambu_warnings(out_3mf, plate=0, timeout=240)
    print("Bambu Studio Slicer QA:", json.dumps(slicer_rep, indent=2, default=str))

    summary = {
        "asset_id": "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol",
        "version": "V7_ClassA_SurfaceCraft_Unmarked",
        "target_length_mm": 370.0,
        "split_plane_gx_mm": SPLIT_GX_MM,
        "foundry_mark": "NONE (intentionally removed per user directive — no external mark on prop)",
        "alignment_keys": [key1["specs"], key2["specs"]],
        "parts": part_reports,
        "out_3mf": str(out_3mf),
        "plate_audit": audit_rep if isinstance(audit_rep, dict) else {"result": audit_rep},
        "bambu_slicer_qa": slicer_rep,
    }
    (kit_dir / "mw307_print_kit_report.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print("\n=== PRINT KIT, 3MF PLATE AUDIT & BAMBU SLICER QA COMPLETE ===")
    print("  3MF:", out_3mf)


if __name__ == "__main__":
    main()
