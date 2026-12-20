#!/usr/bin/env python3
"""
Native Bambu Studio P2S/X1C/P1S/A1 (256x256x256 mm) `.3mf` Packager & Live CLI Slicer
for `MW_35_EmberCore_Holy_Hand_Grenade` — `LED_8` Ornate Gothic Reliquary Display Stand.

Builds & live-slices:
  - `06_Bambu_3MF_Profile/EmberCore_Holy_Hand_Grenade_Gothic_Reliquary_Stand_P2S_016mm.3mf`
  - Copies verified STL & `.3mf` into `MakerWorld_Ready_2/` alongside `LED_1`..`LED_7`.
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_mw225_bambu_3mfs import BAMBU_BIN, export_verified_3mf
from path_config import find_drive_root

DRIVE_ROOT = find_drive_root()
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_35_EmberCore_Holy_Hand_Grenade"
WORK_DIR = PROJ_DIR / "04_Blender_Working"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
MWR_DIR = PROJ_DIR / "MakerWorld_Ready_2"

STAND_STL = STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_8_Gothic_Reliquary_Stand_mm.stl"
OUT_3MF = BMF_DIR / "EmberCore_Holy_Hand_Grenade_Gothic_Reliquary_Stand_P2S_016mm.3mf"


def _patch_filament_gold(tmf_path: Path) -> None:
    """Sets Slot 1 preview color in project_settings.config to Antique Bronze-Gold (#B8934A)."""
    with tempfile.TemporaryDirectory(prefix="mw35_col_") as td:
        tmp_zip = Path(td) / "patched.3mf"
        with zipfile.ZipFile(tmf_path, "r") as zin, zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "Metadata/project_settings.config":
                    ps = json.loads(data.decode("utf-8"))
                    n_s = max(1, len(ps.get("filament_colour", ["#B8934A"])))
                    cols = ["#B8934A", "#23262E", "#D6B25E", "#F43F8E"]
                    ps["filament_colour"] = [cols[i % len(cols)] for i in range(n_s)]
                    ps["enable_support"] = "0"
                    ps["brim_type"] = "no_brim"
                    ps["brim_width"] = "0"
                    ps["wall_loops"] = "3"
                    ps["sparse_infill_density"] = "15%"
                    ps["sparse_infill_pattern"] = "gyroid"
                    ps["layer_height"] = "0.16"
                    ps["initial_layer_print_height"] = "0.20"
                    data = json.dumps(ps, indent=4).encode("utf-8")
                zout.writestr(item, data)
        shutil.copy2(tmp_zip, tmf_path)


def main() -> None:
    assert STAND_STL.exists(), f"Missing stand STL: {STAND_STL}"
    BMF_DIR.mkdir(parents=True, exist_ok=True)

    # Single-plate support-free profile centered cleanly on 256x256 Textured PEI bed (128, 128)
    plates_spec = [
        (
            "Gothic Reliquary Display Stand (0 Supports)",
            [
                (
                    STAND_STL,
                    "Holy_Hand_Grenade_Gothic_Reliquary_Stand",
                    128.0,
                    128.0,
                    1,
                    0.0,
                    {
                        "enable_support": "0",
                        "brim_type": "no_brim",
                        "brim_width": "0",
                        "wall_loops": "3",
                        "sparse_infill_density": "15%",
                        "sparse_infill_pattern": "gyroid",
                    },
                )
            ],
        )
    ]

    stats = export_verified_3mf(
        OUT_3MF,
        plates_spec=plates_spec,
        title="EmberCore Holy Hand Grenade — Ornate Gothic Reliquary Display Stand",
        layer_height="0.16",
        run_slice_stats=True,
    )
    _patch_filament_gold(OUT_3MF)

    # Re-run Bambu Studio CLI export-3mf after color tweak so zip integrity is 100% native!
    with tempfile.TemporaryDirectory(prefix="mw35_resave_") as td:
        resaved = Path(td) / "native.3mf"
        subprocess.run(["taskkill", "/F", "/IM", "bambu-studio.exe"], capture_output=True)
        res = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(resaved), str(OUT_3MF)],
            capture_output=True, text=True, timeout=180,
        )
        assert res.returncode == 0 and resaved.exists(), f"Resave failed:\n{res.stdout}\n{res.stderr}"
        shutil.copy2(resaved, OUT_3MF)

    # Copy companion STL & verified 3MF into MakerWorld_Ready_2 alongside LED_1..LED_7!
    if MWR_DIR.exists():
        shutil.copy2(STAND_STL, MWR_DIR / STAND_STL.name)
        shutil.copy2(OUT_3MF, MWR_DIR / OUT_3MF.name)
        print(f"Copied companion STL & 3MF -> {MWR_DIR}", flush=True)

    stats_path = WORK_DIR / "mw35_stand_slice_stats.json"
    stats_path.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print("\n=== LIVE BAMBU STUDIO SLICE STATS ===", flush=True)
    print(json.dumps(stats, indent=2), flush=True)


if __name__ == "__main__":
    main()
