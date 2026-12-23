#!/usr/bin/env python3
"""
Pack the final R12 `Shogun's Moonlit Torii Sakura Bonsai` into a verified 9-Plate NO-AMS
Bambu Studio `.3mf` (1 filament color per plate, 36 separate clickable objects, zero AMS!)
using canonical `cosplaydad.cad.pack_3mf` + `cosplaydad.cad.plate_audit`.
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import trimesh

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.parts.arcane_botanical import transform_manifold
from cosplaydad.cad.parts.print_assembly import load_manifold_stl
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root


def _orient_and_ground(
    src_stl: Path,
    dst_stl: Path,
    rx_deg: float = 0.0,
    ry_deg: float = 0.0,
    rz_deg: float = 0.0,
) -> List[float]:
    """Rotate STL onto its optimal flat PEI build-plate face, center XY at (0, 0), ground min-Z to 0.0."""
    m = load_manifold_stl(src_stl)
    if rx_deg or ry_deg or rz_deg:
        m = transform_manifold(m, rx_deg=rx_deg, ry_deg=ry_deg, rz_deg=rz_deg)
    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    m = m.translate([-cx, -cy, -bb[2]])
    dst_stl.parent.mkdir(parents=True, exist_ok=True)
    export_binary_stl_from_manifold(m, dst_stl, keep_largest_island=True, max_tris=400_000)
    topo = audit_stl_watertight(dst_stl)
    if not topo["is_closed_manifold"] or topo["open_edges"] > 0 or topo["nonmanifold_edges"] > 0:
        raise RuntimeError(f"Oriented STL failed watertight check: {dst_stl.name} -> {topo}")
    bb2 = m.bounding_box()
    ext = [round(float(bb2[3] - bb2[0]), 2), round(float(bb2[4] - bb2[1]), 2), round(float(bb2[5] - bb2[2]), 2)]
    print(f"  [BED-READY] {dst_stl.name:30s} | extents={ext} mm | tris={topo['triangles']:,} | watertight=OK")
    return ext


def main() -> int:
    drive_lab = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "Sakura_Torii_Bonsai_Lab"
    r12_dir = drive_lab / "R12"
    stl_in = r12_dir / "stls"
    bed_dir = r12_dir / "print_ready_stls"
    bed_dir.mkdir(parents=True, exist_ok=True)

    print("[NO-AMS 3MF] Orienting & grounding all parts cleanly onto Z = 0.00 mm PEI build-plate faces...")
    # Architectural & Trunk pieces (oriented flat onto optimal zero-support bed faces!)
    _orient_and_ground(stl_in / "Pot_Obsidian_Seigaiha.stl", bed_dir / "Pot_Obsidian_Seigaiha.stl")
    _orient_and_ground(stl_in / "Cliff_Slate_Stairs.stl", bed_dir / "Cliff_Slate_Stairs.stl")
    # Lay Crescent Moon flat on its 100% flat back face (+Y -> -Z via rx = +90 deg? Check: +90 maps (x,y,z)->(x,-z,y), -90 maps (x,y,z)->(x,z,-y) so +Y_max becomes -Z_min!)
    _orient_and_ground(stl_in / "Crescent_Moon_Arch.stl", bed_dir / "Crescent_Moon_Arch.stl", rx_deg=-90.0)
    # Lay Torii Gate flat on its flat back face (+Y_max -> -Z_min via rx = -90 deg!)
    _orient_and_ground(stl_in / "Torii_Gate_Red.stl", bed_dir / "Torii_Gate_Red.stl", rx_deg=-90.0)
    # Keep Kasagi cap upright (`rx = 0`) with build-plate tree support so its smooth curved roof prints stair-step-free!
    _orient_and_ground(stl_in / "Torii_Kasagi_Cap_Black.stl", bed_dir / "Torii_Kasagi_Cap_Black.stl", rx_deg=0.0)
    _orient_and_ground(stl_in / "Torii_Nemaki_Shoe_L.stl", bed_dir / "Torii_Nemaki_Shoe_L.stl")
    _orient_and_ground(stl_in / "Torii_Nemaki_Shoe_R.stl", bed_dir / "Torii_Nemaki_Shoe_R.stl")
    _orient_and_ground(stl_in / "Toro_Lantern_Stone.stl", bed_dir / "Toro_Lantern_Stone.stl")
    _orient_and_ground(stl_in / "Bonsai_Trunk_Espresso.stl", bed_dir / "Bonsai_Trunk_Espresso.stl")

    # Foliage Pod Families (already flat-seated at Z = 0.00 mm; ground & verify cleanly)
    for sz in ("S", "MA", "MB", "LA", "LB"):
        for prefix in ("Leaf_Rosette", "Bud_Ring", "Sakura_Cloud"):
            fn = f"{prefix}_{sz}.stl"
            _orient_and_ground(stl_in / fn, bed_dir / fn)

    # Full 9-pod canopy roster (3x3 well-spaced grid on 256 x 256 mm P2S plate)
    # Canopy needs: 1x S, 2x MA, 2x MB, 2x LA, 2x LB = 9 complete 3-layer snap-on pods!
    pod_grid_9 = [
        ("S",  "Pod4_InnerDepth_S",   48.0,  50.0),
        ("MA", "Pod1_FarLeft_MA",    128.0,  50.0),
        ("MA", "Pod5_UpperRight_MA", 208.0,  50.0),
        ("MB", "Pod2_UpperLeft_MB",   48.0, 128.0),
        ("MB", "Pod8_LowerRight_MB", 128.0, 128.0),
        ("LA", "Pod3_ApexHero_LA",   208.0, 128.0),
        ("LA", "Pod7_OuterRight_LA",  48.0, 206.0),
        ("LB", "Pod6_MidRight_LB",   128.0, 206.0),
        ("LB", "Pod9_CascadeTip_LB", 208.0, 206.0),
    ]

    filaments = [
        "#1E222B",  # 1: Obsidian Charcoal Black
        "#686E7C",  # 2: Basalt Slate Grey
        "#D8A245",  # 3: Satin Gold
        "#D4261C",  # 4: Shrine Vermilion Red
        "#9A948A",  # 5: Warm Temple Stone
        "#4E2F1B",  # 6: Ancient Espresso Wood
        "#3D7F4F",  # 7: Sage Emerald Green
        "#D6245C",  # 8: Cherry Rose
        "#FF9EBB",  # 9: Blush Sakura Pink
    ]

    # Slim build-plate-only tree support preset for organic cantilevered outer petals/leaves (`Z=0` snap sockets remain 100% clean!)
    tree_bp_only = {
        "brim_type": "no_brim",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
        "support_threshold_angle": "30",
    }
    small_part_bp = {
        "brim_type": "outer_only",
        "brim_width": "6",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
    }

    out_3mf = r12_dir / "Shoguns_Moonlit_Torii_Sakura_Bonsai_NO_AMS_P2S.3mf"
    manifest = {
        "title": "Shogun's Moonlit Torii Sakura Bonsai (NO-AMS Snap-On Kit)",
        "output": str(out_3mf),
        "filaments": filaments,
        "audit": False,
        "plates": [
            {
                "name": "Plate 1 - Obsidian Black (Seigaiha Pot & Torii Cap/Shoes)",
                "color": filaments[0],
                "filament_idx": 1,
                "preset": "zero_support",
                "objects": [
                    {"stl": str(bed_dir / "Pot_Obsidian_Seigaiha.stl"), "name": "Pot_Obsidian_Seigaiha", "x": 128.0, "y": 90.0},
                    {"stl": str(bed_dir / "Torii_Kasagi_Cap_Black.stl"), "name": "Torii_Kasagi_Cap_Black", "x": 128.0, "y": 208.0, "overrides": small_part_bp},
                    {"stl": str(bed_dir / "Torii_Nemaki_Shoe_L.stl"), "name": "Torii_Nemaki_Shoe_L", "x": 76.0, "y": 208.0, "overrides": small_part_bp},
                    {"stl": str(bed_dir / "Torii_Nemaki_Shoe_R.stl"), "name": "Torii_Nemaki_Shoe_R", "x": 180.0, "y": 208.0, "overrides": small_part_bp},
                ],
            },
            {
                "name": "Plate 2 - Slate Grey (Sculpted Basalt Cliff & Stairs)",
                "color": filaments[1],
                "filament_idx": 2,
                "preset": "zero_support",
                "objects": [
                    {"stl": str(bed_dir / "Cliff_Slate_Stairs.stl"), "name": "Cliff_Slate_Stairs", "x": 128.0, "y": 128.0},
                ],
            },
            {
                "name": "Plate 3 - Satin Gold (Crescent Moon Arch - Flat Print)",
                "color": filaments[2],
                "filament_idx": 3,
                "preset": "zero_support",
                "objects": [
                    {"stl": str(bed_dir / "Crescent_Moon_Arch.stl"), "name": "Crescent_Moon_Arch", "x": 128.0, "y": 128.0},
                ],
            },
            {
                "name": "Plate 4 - Vermilion Red (Torii Gate - Flat Back Print)",
                "color": filaments[3],
                "filament_idx": 4,
                "preset": "armor_tree_brim",
                "objects": [
                    {"stl": str(bed_dir / "Torii_Gate_Red.stl"), "name": "Torii_Gate_Red", "x": 128.0, "y": 128.0},
                ],
            },
            {
                "name": "Plate 5 - Warm Stone (Toro Stone Lantern)",
                "color": filaments[4],
                "filament_idx": 5,
                "preset": "armor_tree_brim",
                "objects": [
                    {"stl": str(bed_dir / "Toro_Lantern_Stone.stl"), "name": "Toro_Lantern_Stone", "x": 128.0, "y": 128.0},
                ],
            },
            {
                "name": "Plate 6 - Espresso Wood (Gnarled Bonsai Trunk & 9 Snap Studs)",
                "color": filaments[5],
                "filament_idx": 6,
                "preset": "armor_tree_brim",
                "objects": [
                    {"stl": str(bed_dir / "Bonsai_Trunk_Espresso.stl"), "name": "Bonsai_Trunk_Espresso", "x": 128.0, "y": 128.0},
                ],
            },
            {
                "name": "Plate 7 - Sage Green (9x Snap-On Cherry Leaf Rosettes)",
                "color": filaments[6],
                "filament_idx": 7,
                "overrides": tree_bp_only,
                "objects": [
                    {"stl": str(bed_dir / f"Leaf_Rosette_{sz}.stl"), "name": f"Leaf_{label}", "x": x, "y": y}
                    for sz, label, x, y in pod_grid_9
                ],
            },
            {
                "name": "Plate 8 - Cherry Rose (9x Captive Keyed Bud Cores)",
                "color": filaments[7],
                "filament_idx": 8,
                "preset": "zero_support",
                "objects": [
                    {"stl": str(bed_dir / f"Bud_Ring_{sz}.stl"), "name": f"Bud_{label}", "x": x, "y": y}
                    for sz, label, x, y in pod_grid_9
                ],
            },
            {
                "name": "Plate 9 - Blush Sakura Pink (9x Snap-On Sakura Clouds)",
                "color": filaments[8],
                "filament_idx": 9,
                "overrides": tree_bp_only,
                "objects": [
                    {"stl": str(bed_dir / f"Sakura_Cloud_{sz}.stl"), "name": f"Sakura_{label}", "x": x, "y": y}
                    for sz, label, x, y in pod_grid_9
                ],
            },
        ],
    }

    manifest_path = r12_dir / "bonsai_no_ams_3mf_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[NO-AMS 3MF] Packing 9-plate native Bambu Studio .3mf -> {out_3mf}")
    pack_3mf.pack_from_manifest(manifest_path, run_audit_override=False)

    print(f"[NO-AMS 3MF] Running mandatory 3D build-plate QA audit (`plate_audit.audit_3mf`)...")
    res = plate_audit.audit_3mf(out_3mf)
    print(f"[NO-AMS 3MF] Audit result: {res}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
