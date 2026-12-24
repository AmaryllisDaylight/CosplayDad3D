#!/usr/bin/env python3
"""
Pack 4-Plate Native Bambu Studio `.3mf` Master Kit for Jester Mask (`labs/active/jester_mask/`)
===============================================================================================
Uses canonical `cosplaydad.cad.pack_3mf` + mandatory `cd3d qa` 3D build-plate audit!
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cosplaydad  # noqa: F401
from cosplaydad.cad import pack_3mf
from cosplaydad.config import find_drive_root


def pack_round(round_tag: str = "R03") -> Path:
    base = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Jester_Mask" / round_tag
    stl_dir = base / "print_stl"
    out_3mf = base / "Jester_Mask_Complete_Kit_256mm.3mf"

    manifest = {
        "title": "Jester Mask (The Freak Circus) - Complete Kit (256mm P2S/X1C/P1S/A1/H2S)",
        "output": str(out_3mf),
        "filaments": ["#F4F4F4", "#1C1E22"],
        "audit": True,
        "plates": [
            {
                "name": "Plate 1 - Edition B Detachable-Horn Mask Base (White)",
                "color": "#F4F4F4",
                "filament_idx": 1,
                "preset": "armor_tree_brim",
                "objects": [
                    {"stl": str(stl_dir / "01B_Jester_Mask_DetachableBase_mm.stl"), "name": "01B_Jester_Mask_DetachableBase", "x": 128.0, "y": 128.0},
                ],
            },
            {
                "name": "Plate 2 - Edition B Detachable Horns & Poka-Yoke Keys (Zero Support, White)",
                "color": "#F4F4F4",
                "filament_idx": 1,
                "preset": "brim_only",
                "objects": [
                    {"stl": str(stl_dir / "02A_Jester_Horn_Right_Detachable_mm.stl"), "name": "02A_Horn_Right", "x": 76.0, "y": 112.0},
                    {"stl": str(stl_dir / "02B_Jester_Horn_Left_Detachable_mm.stl"), "name": "02B_Horn_Left", "x": 180.0, "y": 112.0},
                    {"stl": str(stl_dir / "02C_Jester_HornKey_Right_Flat_mm.stl"), "name": "02C_HornKey_Right", "x": 106.0, "y": 186.0, "overrides": {"brim_type": "no_brim", "enable_support": "0"}},
                    {"stl": str(stl_dir / "02D_Jester_HornKey_Left_Flat_mm.stl"), "name": "02D_HornKey_Left", "x": 150.0, "y": 186.0, "overrides": {"brim_type": "no_brim", "enable_support": "0"}},
                ],
            },
            {
                "name": "Plate 3 - Edition A Integrated-Horn Mask 256mm Diag (White)",
                "color": "#F4F4F4",
                "filament_idx": 1,
                "preset": "armor_tree_brim",
                "objects": [
                    {"stl": str(stl_dir / "01A_Jester_Mask_IntegratedHorns_256BedDiag_mm.stl"), "name": "01A_Jester_Mask_Integrated_256Diag", "x": 128.0, "y": 128.0},
                ],
            },
            {
                "name": "Plate 4 - Flat Mesh Retainers & v2.0 Side-Release Buckles (Zero Support, Black)",
                "color": "#1C1E22",
                "filament_idx": 2,
                "preset": "zero_support",
                "objects": [
                    {"stl": str(stl_dir / "04A_Buckle_Male_ClickPlug_x2_mm.stl"), "name": "04A_Buckle_Male_1", "x": 82.0, "y": 48.0},
                    {"stl": str(stl_dir / "04B_Buckle_Female_2Way_Socket_x2_mm.stl"), "name": "04B_Buckle_Female_1", "x": 174.0, "y": 48.0},
                    {"stl": str(stl_dir / "03C_Inner_Mesh_MouthBreathable_Flat_mm.stl"), "name": "03C_Inner_Mesh_Mouth", "x": 128.0, "y": 118.0},
                    {"stl": str(stl_dir / "03A_Inner_Mesh_EyeRight_Flat_mm.stl"), "name": "03A_Inner_Mesh_EyeR", "x": 82.0, "y": 184.0},
                    {"stl": str(stl_dir / "03B_Inner_Mesh_EyeLeft_Flat_mm.stl"), "name": "03B_Inner_Mesh_EyeL", "x": 174.0, "y": 184.0},
                    {"stl": str(stl_dir / "04A_Buckle_Male_ClickPlug_x2_mm.stl"), "name": "04A_Buckle_Male_2", "x": 82.0, "y": 228.0},
                    {"stl": str(stl_dir / "04B_Buckle_Female_2Way_Socket_x2_mm.stl"), "name": "04B_Buckle_Female_2", "x": 174.0, "y": 228.0},
                ],
            },
        ],
    }

    man_path = base / "jester_mask_3mf_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return pack_3mf.pack_from_manifest(man_path)


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "R03"
    pack_round(tag)
