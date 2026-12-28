#!/usr/bin/env python3
"""
MW_307 Production Split, Keyed Alignment Kit, Foundry Shield Mark & Bambu 3MF Packer
====================================================================================
Miss Fortune — Broken Covenant Prestige Pistol (370.0 mm Adult Cosplay Scale)

Takes the unanimously winning AutoLab R05 Champion (`95.15% Sil-IoU`, `96.08% Outer-IoU`,
`0/0/0/1` closed watertight manifold) and engineers the print-ready Bambu 256×256 kit:
  1. Machines a subtle flat oval maker's pad on the hidden underside of the flared bell
     pommel and debosses the official Primary Armorer's Shield (`COSPLAY / DAD 3D`,
     22.0 mm width, 0.72 mm deep) via `apply_foundry_mark_to_flat_face`.
  2. Splits cleanly at architectural shoulder `gx = 148.0 mm` (ONLY ONE seam on the
     entire 370 mm pistol; leaves barrel, cowl, trefoil drum, trigger guard, and curved
     grip 100% seamless!).
  3. Carves DUAL Goldilocks-clearance self-centering hex anti-twist sockets (`+0.19 mm/side`
     XY slip gap, `+0.28 mm` Z end gap, `1.0 mm` lead-in chamfer) with TWO horizontal-grain
     printable hex alignment keys (`20 mm` main core + `10 mm` upper anti-twist key).
  4. Audits every part (`0/0/0/1` watertight + DfAM + CoM stability + `0.0000 mm³` key clash).
  5. Packs native Bambu Studio `.3mf` (`MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol.3mf`)
     with all 4 separate clickable `<object>` parts fitting cleanly on ONE 256×256 plate
     (print Plate 1 twice for Miss Fortune's dual-wield pair!) and runs `plate_audit` + 3D render.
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

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.print_assembly import (
    apply_foundry_mark_to_flat_face,
    pack_and_audit_3mf,
    split_manifold_localized,
)
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_watertight_stl
from cosplaydad.config import find_drive_root

from pistol_engine import PistolSculptConfig, _grip_station_tables, build_pistol_manifold_gun_frame


SPLIT_GX_MM = 148.0


def _rigid_transform_4x4(m: mf.Manifold, mat4: np.ndarray) -> mf.Manifold:
    return m.transform(mat4[:3, :4].tolist())


def _apply_pommel_foundry_mark(gun_m: mf.Manifold) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Machine a subtle flat oval maker's pad on the hidden underside crown of the flared
    bell pommel and deboss the official `COSPLAY / DAD 3D` Primary Armorer's Shield (22 mm).
    """
    # Compute exact pommel bottom tangent plane from _grip_station_tables()
    top_arr, bot_arr, _ = _grip_station_tables()
    last_top = top_arr[-1]
    last_bot = bot_arr[-1]
    c_end = 0.5 * (last_top + last_bot)
    d_end = last_top - last_bot
    u_xz = d_end / max(1e-9, float(np.linalg.norm(d_end)))  # points toward backstrap-rear-up
    # Outward normal pointing DOWN-RIGHT along pommel cap axis
    out_xz = np.array([u_xz[1], -u_xz[0]], dtype=np.float64)
    if out_xz[1] > 0.0:
        out_xz = -out_xz
    out_xz /= max(1e-9, float(np.linalg.norm(out_xz)))

    # Build orthonormal frame (X_loc = u_xz, Y_loc = +Y_gun, Z_loc = -out_xz [pointing INTO grip])
    # Check handedness: u_xz x Y_gun -> in XZ plane: (u_x, 0, u_z) x (0, 1, 0) = (-u_z, 0, u_x)
    x_ax = np.array([u_xz[0], 0.0, u_xz[1]], dtype=np.float64)
    y_ax = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    z_ax = np.cross(x_ax, y_ax)  # points INTO grip (opposite out_xz)!
    if np.dot(z_ax, np.array([out_xz[0], 0.0, out_xz[1]])) > 0.0:
        x_ax = -x_ax
        z_ax = np.cross(x_ax, y_ax)
    z_ax /= max(1e-9, float(np.linalg.norm(z_ax)))

    # Map gun -> local frame where pommel outward face points along -Z_loc
    R = np.vstack([x_ax, y_ax, z_ax])  # rows are local axes in gun coords -> p_loc = R @ (p_gun - origin)
    origin = np.array([c_end[0], 0.0, c_end[1]], dtype=np.float64)
    T_gun_to_loc = np.eye(4, dtype=np.float64)
    T_gun_to_loc[:3, :3] = R
    T_gun_to_loc[:3, 3] = -(R @ origin)
    T_loc_to_gun = np.linalg.inv(T_gun_to_loc)

    m_loc = _rigid_transform_4x4(gun_m, T_gun_to_loc)

    # Measure actual pommel bottom extent in local frame (points near x_loc in [-30..30], y_loc in [-28..28])
    mesh_loc = m_loc.to_mesh()
    vl = np.asarray(mesh_loc.vert_properties[:, :3], dtype=np.float64)
    near_pom = (np.abs(vl[:, 0]) < 32.0) & (np.abs(vl[:, 1]) < 28.0) & (vl[:, 2] < 12.0)
    z_min_pom = float(vl[near_pom, 2].min())

    # Slice off ONLY the bottom 2.2 mm dome tip locally (inside pommel box) to form a crisp flat oval pad!
    z_pad = z_min_pom + 2.2
    pad_slice_verts = vl[near_pom & (vl[:, 2] <= z_pad + 0.6)]
    pad_w_x = float(pad_slice_verts[:, 0].max() - pad_slice_verts[:, 0].min()) if len(pad_slice_verts) > 10 else 0.0
    pad_w_y = float(pad_slice_verts[:, 1].max() - pad_slice_verts[:, 1].min()) if len(pad_slice_verts) > 10 else 0.0
    pad_cx = float(0.5 * (pad_slice_verts[:, 0].max() + pad_slice_verts[:, 0].min())) if len(pad_slice_verts) > 10 else 0.0

    # Ensure flat pad easily fits 22.0 mm shield (inscribed radius >= 13.4 mm -> min dim >= 27.5 mm)
    if min(pad_w_x, pad_w_y) < 28.0:
        z_pad = z_min_pom + 3.2
        pad_slice_verts = vl[near_pom & (vl[:, 2] <= z_pad + 0.6)]
        pad_w_x = float(pad_slice_verts[:, 0].max() - pad_slice_verts[:, 0].min())
        pad_w_y = float(pad_slice_verts[:, 1].max() - pad_slice_verts[:, 1].min())
        pad_cx = float(0.5 * (pad_slice_verts[:, 0].max() + pad_slice_verts[:, 0].min()))

    print(f"Pommel flat maker's pad: z_min={z_min_pom:.2f}, z_pad={z_pad:.2f}, oval={pad_w_x:.1f} x {pad_w_y:.1f} mm, cx={pad_cx:.2f}")

    # Trim only the tiny crown below z_pad inside the local pommel box
    trim_box = mf.Manifold.cube([75.0, 65.0, 12.0], center=True).translate([pad_cx, 0.0, z_pad - 6.0])
    m_loc_flat = m_loc - trim_box

    # Deboss official Primary Armorer's Shield (`COSPLAY / DAD 3D`, 22.0 mm, 0.72 mm deep)
    shield_w = 22.0
    m_loc_marked = apply_foundry_mark_to_flat_face(
        m_loc_flat,
        center_xyz=(pad_cx, 0.0, z_pad),
        face_normal="-z",
        shield_width_mm=shield_w,
        max_depth_mm=0.72,
        grid_step_mm=0.15,
    )
    gun_marked = _rigid_transform_4x4(m_loc_marked, T_loc_to_gun)
    return gun_marked, {
        "location": "hidden_pommel_buttcap_flat_oval_pad",
        "shield_width_mm": shield_w,
        "deboss_depth_mm": 0.72,
        "pad_dims_mm": [round(pad_w_x, 2), round(pad_w_y, 2)],
    }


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
        # Flat hex sides on top/bottom (±Z) so printing flat along Z=0 has maximal bed contact!
        angs = np.deg2rad([0.0, 60.0, 120.0, 180.0, 240.0, 300.0])
        return np.column_stack([np.full(6, x_val), r_circ * np.cos(angs), r_circ * np.sin(angs)])

    # Printable key: 4 clean lofted rings -> 0 degenerate triangles guaranteed!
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

    # Matching Goldilocks mortise cutter with +0.19 mm/side XY slip gap, +0.28 mm Z tip gap,
    # and self-centering lead-in flare right at split plane x = 0!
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
        # Already oriented along X with flat hex faces on ±Z -> horizontal filament grain on PEI!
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

    print("=== 1. Building Locked Ergonomic V6 Champion Manifold (370.0 mm Adult Cosplay Scale) ===")
    cfg = PistolSculptConfig(version=6)
    gun_raw = build_pistol_manifold_gun_frame(cfg)
    gb0 = gun_raw.bounding_box()
    print(f"Raw champion gun bbox: {[round(float(x), 2) for x in gb0]}")

    print("\n=== 2. Applying Official Primary Armorer's Shield (COSPLAY / DAD 3D, 22 mm) ===")
    gun_marked, mark_info = _apply_pommel_foundry_mark(gun_raw)
    print("Foundry Mark Info:", json.dumps(mark_info, indent=2))

    # Export full assembled single-piece reference STL (upright resting cleanly on Z=0 for reference/resin!)
    full_ref_stl = stl_dir / "00_Full_Assembled_Display_Reference.stl"
    export_watertight_stl(_place_on_bed_z0(gun_marked), full_ref_stl)
    qa_full = audit_prop_stl(full_ref_stl)
    print("Full Assembled Reference QA:", json.dumps(qa_full, indent=2))
    assert qa_full["qa_pass"], "Full assembled reference failed watertight QA!"

    print(f"\n=== 3. Splitting at Architectural Shoulder gx = {SPLIT_GX_MM:.1f} mm + Carving Dual Hex Alignment Sockets ===")
    front_raw, rear_raw = split_manifold_localized(gun_marked, axis="x", cut_pos=SPLIT_GX_MM, keep_largest_each=True)

    # Dual Goldilocks-clearance self-centering hex alignment keys (asymmetric placement = impossible to assemble upside-down!):
    #   Key 1: Heavy-duty main core hex key (AF=20 mm, half_len=26 mm -> 52 mm long) at barrel core (148, 0, -2.5)
    #   Key 2: Upper anti-twist dorsal hex key (AF=10 mm, half_len=18 mm -> 36 mm long) at dorsal bridge (148, 0, +24.5)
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

    # Verify ZERO clash (0.0000 mm³) between installed world keys and both socketed parts!
    clash_f1 = (front_socketed ^ key1["key_world"]).volume()
    clash_r1 = (rear_socketed ^ key1["key_world"]).volume()
    clash_f2 = (front_socketed ^ key2["key_world"]).volume()
    clash_r2 = (rear_socketed ^ key2["key_world"]).volume()
    print(f"Key clash check (must be 0.0000 mm³): F1={clash_f1:.6f}, R1={clash_r1:.6f}, F2={clash_f2:.6f}, R2={clash_r2:.6f}")
    assert max(clash_f1, clash_r1, clash_f2, clash_r2) < 1e-4, "Key clash detected!"

    # Orient ALL 4 parts cleanly onto Bambu PEI Z=0 bed!
    #   Part 1 (Front Barrel, gx: 0 -> 148): rotate +90° around Y -> (gx, gy, gz) -> (gz, gy, -gx)
    #     so gx = 148.0 flat cut plane lies dead-flat on Z = 0, and muzzle gx = 0.0 points straight UP (+Z = 148 mm)!
    p1_bed = _place_on_bed_z0(front_socketed.rotate([0.0, 90.0, 0.0]))

    #   Part 2 (Rear Receiver + Trefoil Drum + Trigger Guard + Curved Grip, gx: 148 -> 370):
    #     rotate -90° around Y -> (gx, gy, gz) -> (-gz, gy, gx)
    #     so gx = 148.0 flat cut plane lies dead-flat on Z = 0, and grip pommel points UP (+Z = 222 mm)!
    #     Both sculpted trefoil medallions stand strictly VERTICAL (zero top/bottom stair-stepping)!
    p2_bed = _place_on_bed_z0(rear_socketed.rotate([0.0, -90.0, 0.0]))

    #   Keys 1 & 2: flat hex face down on PEI bed (horizontal grain = 5x shear strength!)
    #   Rotate 90 deg around Z so long axis lies along Y (clean compact placement next to P1/P2)
    k1_bed = _place_on_bed_z0(key1["key_local_printable"].rotate([0.0, 0.0, 90.0]))
    k2_bed = _place_on_bed_z0(key2["key_local_printable"].rotate([0.0, 0.0, 90.0]))

    parts_out = [
        ("01_Front_Muzzle_Barrel.stl", p1_bed),
        ("02_Rear_Receiver_Drum_Grip.stl", p2_bed),
        ("03_Main_Hex_Alignment_Key.stl", k1_bed),
        ("04_Upper_AntiTwist_Hex_Key.stl", k2_bed),
    ]

    print("\n=== 4. Exporting & Auditing All 4 Bambu-Oriented Print STLs ===")
    part_reports: Dict[str, Any] = {}
    stl_paths: Dict[str, Path] = {}
    for fname, mani in parts_out:
        p = stl_dir / fname
        export_watertight_stl(mani, p)
        shutil.copy2(p, kit_dir / fname)
        qa = audit_prop_stl(p)
        dfam = audit_dfam_part(p)
        tm = trimesh.load_mesh(str(p), force="mesh", process=False)
        com = [round(float(x), 2) for x in tm.center_mass]
        # Compute Z0 contact bounding box so we verify CoM sits cleanly over base polygon!
        z0_verts = tm.vertices[tm.vertices[:, 2] <= 0.15]
        z0_x_range = [round(float(z0_verts[:, 0].min()), 1), round(float(z0_verts[:, 0].max()), 1)] if len(z0_verts) else [0, 0]
        z0_y_range = [round(float(z0_verts[:, 1].min()), 1), round(float(z0_verts[:, 1].max()), 1)] if len(z0_verts) else [0, 0]
        part_reports[fname] = {
            "qa": qa,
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
            f"watertight={is_wt} (0/0/0/1) | Z0_area={z0_area:.0f}mm² | "
            f"CoM_XY=({com[0]:+.1f},{com[1]:+.1f}) in Z0 X={z0_x_range} Y={z0_y_range}"
        )
        assert is_wt, f"{fname} failed 0/0/0/1 watertight QA: {qa}"

    print("\n=== 5. Packing Native Bambu Studio 3MF & Running Mandatory 3D Plate Audit ===")
    # Check XY dims of all 4 parts so they pack cleanly on ONE single 256×256 plate with >= 16 mm gap!
    d1 = part_reports["01_Front_Muzzle_Barrel.stl"]["qa"]["dims_mm"]
    d2 = part_reports["02_Rear_Receiver_Drum_Grip.stl"]["qa"]["dims_mm"]
    d3 = part_reports["03_Main_Hex_Alignment_Key.stl"]["qa"]["dims_mm"]
    d4 = part_reports["04_Upper_AntiTwist_Hex_Key.stl"]["qa"]["dims_mm"]
    print(f"Plate footprint check: P1={d1[:2]}, P2={d2[:2]}, K1={d3[:2]}, K2={d4[:2]}")

    # Rotate P2 by 90 deg around Z if needed so P1 (116x116) & P2 (66x146) sit side-by-side cleanly!
    if d2[0] > d2[1]:
        p2_bed_rot = _place_on_bed_z0(p2_bed.rotate([0.0, 0.0, 90.0]))
        export_watertight_stl(p2_bed_rot, stl_paths["02_Rear_Receiver_Drum_Grip.stl"])
        shutil.copy2(stl_paths["02_Rear_Receiver_Drum_Grip.stl"], kit_dir / "02_Rear_Receiver_Drum_Grip.stl")
        qa2r = audit_prop_stl(stl_paths["02_Rear_Receiver_Drum_Grip.stl"])
        dfam2r = audit_dfam_part(stl_paths["02_Rear_Receiver_Drum_Grip.stl"])
        part_reports["02_Rear_Receiver_Drum_Grip.stl"]["qa"] = qa2r
        part_reports["02_Rear_Receiver_Drum_Grip.stl"]["dfam"] = dfam2r
        d2 = qa2r["dims_mm"]
        print(f"  Rotated P2 90° around Z for ultra-clean single-plate side-by-side layout: dims={d2}")

    # Coordinates on 256×256 Bambu plate (origin 0..256, 128=center):
    #   Left column (X = 72):
    #     - P1 Front Barrel (~116 × 116 mm) centered at (70.0, 74.0) -> X:[12..128], Y:[16..132]
    #     - K1 Main Hex Key (~23 × 52 mm) centered at (52.0, 184.0) -> X:[40..64], Y:[158..210]
    #     - K2 Upper Hex Key (~12 × 36 mm) centered at (96.0, 184.0) -> X:[90..102], Y:[166..202]
    #   Right column (X = 192):
    #     - P2 Rear Receiver + Grip (~67 × 147 mm) centered at (190.0, 128.0) -> X:[156..224], Y:[54..202]
    # Minimum gap between P1 (X max ~128) and P2 (X min ~156) = 28 mm! Edge margin >= 12 mm everywhere!
    ov_barrel = {
        "layer_height": "0.16",
        "wall_loops": "3",
        "sparse_infill_density": "12%",
        "sparse_infill_pattern": "gyroid",
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
    }
    ov_rear = {
        "layer_height": "0.16",
        "wall_loops": "3",
        "sparse_infill_density": "12%",
        "sparse_infill_pattern": "gyroid",
        "brim_type": "outer_only",
        "brim_width": "10",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
    }
    ov_keys = {
        "layer_height": "0.16",
        "wall_loops": "4",
        "sparse_infill_density": "25%",
        "sparse_infill_pattern": "gyroid",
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
        title="MW_307 Miss Fortune Broken Covenant Prestige Pistol (370mm Adult Cosplay)",
        audit_out_dir=prof_dir,
        render_3d=True,
    )
    shutil.copy2(out_3mf, kit_dir / out_3mf.name)

    summary = {
        "asset_id": "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol",
        "champion_round": "R05",
        "target_length_mm": 370.0,
        "split_plane_gx_mm": SPLIT_GX_MM,
        "foundry_mark": mark_info,
        "alignment_keys": [key1["specs"], key2["specs"]],
        "parts": part_reports,
        "out_3mf": str(out_3mf),
        "plate_audit": audit_rep if isinstance(audit_rep, dict) else {"result": audit_rep},
    }
    (kit_dir / "mw307_print_kit_report.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print("\n=== PRINT KIT & 3MF AUDIT COMPLETE ===")
    print("  3MF:", out_3mf)
    print("  Plate Audit Result:", json.dumps(audit_rep, indent=2, default=str))


if __name__ == "__main__":
    main()
