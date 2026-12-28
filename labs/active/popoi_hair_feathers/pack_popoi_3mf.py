#!/usr/bin/env python3
"""
Bambu Studio Multi-Plate `.3mf` Packager & Mandatory 3D Plate Audit — Popoi Hair Feathers (MW_302)
==================================================================================================
Streamlined 2-Option Kit (R09+):
  - Plate 1 (Matte Black / Dark Red PLA Tough, ZERO supports, ZERO brim):
      * `01_Popoi_Hidden_Headband` (2x rear-widened 10.6->21.2mm crown stabilizer, dead-flat Z=0!)
  - Plate 2 (Primary Build — Matte White PLA Tough, 10 mm brim + build-plate-only tree supports):
      * `02A_Feather_Hollow3D_1` & `02B_Feather_Hollow3D_2` (100% symmetrical 50mm x 160mm, 19.0g/ea!)
  - Plate 3 (Optional Pro Cosplayer Build — 2 mm EVA Foam Sandwich Kit):
      * `03A_EVA_Sandwich_Core_1` & `03B_EVA_Sandwich_Core_2` (6.4g/ea, 8 mm brim + tree supports)
      * `04_EVA_Foam_Cutting_Template` (10.7g, flat Z=0, ZERO supports, ZERO brim — 1:1 tracing & stripe stencil!)

Usage:
    python labs/active/popoi_hair_feathers/pack_popoi_3mf.py R09
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cosplaydad  # noqa: F401
import trimesh

from cosplaydad.cad.pack_3mf import PLATE_PRESETS, pack_plates
from cosplaydad.cad import plate_audit
from cosplaydad.config import find_drive_root

DRIVE_ROOT = find_drive_root()
LAB_OUT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Popoi_Hair_Feathers"


def _extents(stl_path: Path) -> tuple[float, float, float]:
    m = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    e = m.extents
    return float(e[0]), float(e[1]), float(e[2])


def pack_round_3mf(round_id: str, out_3mf_override: Path | None = None, mode: str = "3d_only") -> Path:
    rid = round_id.upper()
    rdir = LAB_OUT_DIR / "rounds" / rid
    pdir = rdir / "print_oriented"
    out_dir = out_3mf_override.parent if out_3mf_override else (LAB_OUT_DIR / "deliverables")
    out_dir.mkdir(parents=True, exist_ok=True)

    stls = {
        "hb": pdir / "01_Popoi_Hidden_Headband_mm.stl",
        "hL": pdir / "02A_Feather_Hollow3D_Left_mm.stl",
        "hR": pdir / "02B_Feather_Hollow3D_Right_mm.stl",
    }
    if mode != "3d_only":
        stls.update({
            "st": pdir / "05_EVA_Foam_Cutting_Template_mm.stl",
            "cL": pdir / "03A_EVA_Sandwich_Core_Left_mm.stl",
            "cR": pdir / "03B_EVA_Sandwich_Core_Right_mm.stl",
        })
    for k, p in stls.items():
        if not p.is_file():
            raise FileNotFoundError(f"Missing print-oriented STL ({k}): {p}")
        ex, ey, ez = _extents(p)
        print(f"  {p.name:42s} extents = ({ex:5.1f} x {ey:5.1f} x {ez:5.1f} mm)")

    ov_flat = {
        **PLATE_PRESETS["zero_support"],
        "wall_loops": "4",
        "sparse_infill_density": "20%",
        "sparse_infill_pattern": "gyroid",
    }
    ov_hollow = {
        **PLATE_PRESETS["armor_tree_brim"],
        "brim_width": "8",
        "wall_loops": "3",
        "sparse_infill_density": "0%",
        "layer_height": "0.16",
    }
    ov_core = {
        **PLATE_PRESETS["armor_tree_brim"],
        "brim_width": "8",
        "wall_loops": "3",
        "sparse_infill_density": "25%",
        "sparse_infill_pattern": "gyroid",
    }
    ov_stencil = {
        **PLATE_PRESETS["zero_support"],
        "wall_loops": "3",
        "sparse_infill_density": "20%",
        "sparse_infill_pattern": "gyroid",
    }

    # Plate 1: Shared Snug Spring Hidden Headband (2x Rear-Widened Crown + Wide 16x8.4mm Blade Sockets, flat Z=0!)
    plate_1 = (
        "Plate 1 - Hidden Under-Wig Headband (Zero Supports)",
        "#1E2229",
        1,
        [
            (stls["hb"], "01_Popoi_Hidden_Headband", 128.0, 128.0, ov_flat, 1, "#1E2229"),
        ],
    )

    # Plate 2: Primary Build - Left & Right Iconic Hollow 3D Popoi Plumes (195 x 84 mm, PLA Tough White)
    # Left (84.9x63.0) at x=72 -> [30..114]; Right at x=184 -> [142..226] (>= 27 mm gap, >= 29 mm margin!)
    plate_2 = (
        "Plate 2 - Hollow 3D Popoi Plumes Left and Right",
        "#F2F0EB",
        2,
        [
            (stls["hL"], "02A_Feather_Hollow3D_Left", 72.0, 128.0, ov_hollow, 2, "#F2F0EB"),
            (stls["hR"], "02B_Feather_Hollow3D_Right", 184.0, 128.0, ov_hollow, 2, "#F2F0EB"),
        ],
    )

    if mode == "3d_only":
        plates = [plate_1, plate_2]
        filaments = ["#1E2229", "#F2F0EB"]
        out_3mf = out_3mf_override or (out_dir / f"Popoi_Hair_Feathers_3DPrint_2Plate_{rid}_Bambu_P2S.3mf")
        title = f"MW_302 Popoi Hair Feathers 3D Print Kit ({rid} - 2 Plates)"
    else:
        plate_3 = (
            "Plate 3 - Optional EVA Build - 2mm Sandwich Cores and 1to1 Stencil",
            "#D9531E",
            3,
            [
                (stls["st"], "04_EVA_Foam_Cutting_Template", 64.0, 128.0, ov_stencil, 3, "#D9531E"),
                (stls["cL"], "03A_EVA_Sandwich_Core_Left", 184.0, 82.0, ov_core, 3, "#D9531E"),
                (stls["cR"], "03B_EVA_Sandwich_Core_Right", 184.0, 174.0, ov_core, 3, "#D9531E"),
            ],
        )
        plates = [plate_1, plate_2, plate_3]
        filaments = ["#1E2229", "#F2F0EB", "#D9531E"]
        out_3mf = out_3mf_override or (out_dir / f"Popoi_Hair_Feathers_Complete_Kit_{rid}_Bambu_P2S.3mf")
        title = f"MW_302 Popoi Hair Feathers Complete Kit ({rid} - Iconic 195x84mm Hollow 3D and 2mm EVA Sandwich)"

    pack_plates(
        plates=plates,
        filaments=filaments,
        out_path=out_3mf,
        title=title,
        run_audit=False,
        project_overrides={
            "layer_height": "0.16",
            "initial_layer_print_height": "0.20",
        },
    )
    print(f"Packed native Bambu .3mf ({mode}): {out_3mf}")

    audit_res = plate_audit.audit_3mf(out_3mf, out_dir=out_dir)
    print("Plate Audit Result:", json.dumps(audit_res, indent=2) if isinstance(audit_res, dict) else audit_res)
    if isinstance(audit_res, dict) and audit_res.get("failures"):
        raise RuntimeError(f"3MF plate audit failed: {audit_res['failures']}")
    return out_3mf


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("round_id", nargs="?", default="R11")
    parser.add_argument("--mode", choices=("3d_only", "complete"), default="3d_only")
    args = parser.parse_args()
    pack_round_3mf(args.round_id, mode=args.mode)
