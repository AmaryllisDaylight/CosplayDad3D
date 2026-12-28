#!/usr/bin/env python3
"""
Fast 1-Plate Single-Color Monolithic `.3mf` Builder for MW_311A (Rei) & MW_311B (Asuka)
=======================================================================================
Uses canonical `cosplaydad.cad.pack_3mf.pack_plates` + real Bambu Studio CLI slice verification
+ mandatory 3D `plate_audit` so the user can print ONE single plate in any single filament
(zero assembly, zero spool changes!) to publish cleanly on MakerWorld.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from cosplaydad.cad import plate_audit
from cosplaydad.cad.pack_3mf import pack_plates
from cosplaydad.config import find_drive_root, find_workspace_root

fr_dir = find_workspace_root() / "scripts" / "franchises"
if str(fr_dir) not in sys.path:
    sys.path.insert(0, str(fr_dir))
import build_mw100_bambu_3mf as bm  # type: ignore


def build_one(mw_folder: str, asset_id: str, label: str, color_hex: str) -> None:
    mw_dir = find_drive_root() / "04_MakerWorld_Models" / mw_folder
    mono_dir = mw_dir / "05_Final_STL_Under500k" / "03_Monolithic_PaintReady"
    out_3mf = mw_dir / "06_Bambu_3MF_Profile" / f"{asset_id}_SingleColor_1Plate_Bambu_P2S.3mf"

    stl_l = mono_dir / f"{asset_id}_Monolithic_PaintReady_L_mm.stl"
    stl_r = mono_dir / f"{asset_id}_Monolithic_PaintReady_R_mm.stl"
    assert stl_l.is_file() and stl_r.is_file(), f"Missing monolithic STLs in {mono_dir}"

    ov_sup = {
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
        "brim_type": "outer_only",
        "brim_width": "5",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
    }
    plates = [
        (
            f"Plate 1 - {label} Pair Single Color 1-Plate",
            color_hex,
            1,
            [
                (stl_l, f"{label}_Interface_Clip_Left", 96.0, 128.0, ov_sup, 1, color_hex),
                (stl_r, f"{label}_Interface_Clip_Right", 160.0, 128.0, ov_sup, 1, color_hex),
            ],
        )
    ]

    pack_plates(
        plates=plates,
        filaments=[color_hex, "#1E2229"],
        out_path=out_3mf,
        title=f"{asset_id} Single-Color 1-Plate Pair",
        run_audit=True,
        quality="fine_016",
    )

    # Verify exact print time & filament grams via real Bambu Studio CLI slice!
    with tempfile.TemporaryDirectory(prefix="sc1p_") as td:
        sliced = Path(td) / "sliced.3mf"
        r = subprocess.run(
            [str(bm.BAMBU_BIN), "--slice", "0", "--export-3mf", str(sliced), str(out_3mf)],
            capture_output=True, text=True, timeout=120,
        )
        if r.returncode != 0 or not sliced.is_file():
            raise RuntimeError(f"Bambu CLI slice failed on {out_3mf.name}: {r.stdout[-400:]} {r.stderr[-400:]}")
        with zipfile.ZipFile(sliced, "r") as zr:
            si = ET.fromstring(zr.read("Metadata/slice_info.config"))
            pl = si.find("plate")
            pred_s = 0
            weight_g = 0.0
            if pl is not None:
                for md in pl.findall("metadata"):
                    if md.attrib.get("key") == "prediction":
                        pred_s = int(float(md.attrib["value"]))
                    elif md.attrib.get("key") == "weight":
                        weight_g = float(md.attrib["value"])
        print(
            f"  [VERIFIED 1-PLATE SINGLE-COLOR] {out_3mf.name} | "
            f"Time: {pred_s//3600}h {(pred_s%3600)//60:02d}m ({pred_s/60:.0f} min) | "
            f"Filament: {weight_g:.1f} g",
            flush=True,
        )


def main() -> None:
    build_one(
        mw_folder="MW_311A_Evangelion_Rei_Interface_Headset",
        asset_id="MW_311A_Rei_Interface_Headset",
        label="Rei",
        color_hex="#F4F4F2",
    )
    build_one(
        mw_folder="MW_311B_Evangelion_Asuka_Interface_Headset",
        asset_id="MW_311B_Asuka_Interface_Headset",
        label="Asuka",
        color_hex="#C61A22",
    )


if __name__ == "__main__":
    main()
