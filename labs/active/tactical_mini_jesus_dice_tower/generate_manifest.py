#!/usr/bin/env python3
"""
Generate the native multi-plate Bambu Studio JSON manifest for `cosplaydad.cad.pack_3mf`
(zero hardcoded drive letters, zero merged blobs — every single clip, foot, panel, baffle,
sled, crown, tray, core, and topper is its own separate clickable `<object>`!).
"""

from __future__ import annotations

import json
from pathlib import Path

import cosplaydad  # noqa: F401
from cosplaydad.config import find_drive_root


def write_manifest() -> Path:
    root = find_drive_root() / "04_MakerWorld_Models" / "MW_264_Tactical_Mini_Jesus_ESP32_Dice_Tower"
    stls = root / "05_Final_STL_Under500k"
    out_3mf = root / "06_Bambu_3MF_Profile" / "MW_264_Tactical_Mini_Jesus_ESP32_Dice_Tower_NoAMS_MultiPlate.3mf"
    manifest_path = root / "06_Bambu_3MF_Profile" / "plate_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    # 16 separate clickable Tan Latch Clips + 4 separate clickable Tan Corner Bumper Feet
    tan_objects = []
    clip_xs = [56.0, 86.0, 116.0, 146.0]
    clip_ys = [66.0, 100.0, 134.0, 168.0]
    idx = 1
    for y in clip_ys:
        for x in clip_xs:
            tan_objects.append(
                {
                    "stl": str(stls / "19_Tactical_Latch_Clip_Tan.stl"),
                    "name": f"19_Tactical_Latch_Clip_Tan_{idx:02d}",
                    "x": x,
                    "y": y,
                }
            )
            idx += 1
    for i, y in enumerate([66.0, 100.0, 134.0, 168.0], start=1):
        tan_objects.append(
            {
                "stl": str(stls / "20_Corner_Bumper_Foot_Tan.stl"),
                "name": f"20_Corner_Bumper_Foot_Tan_{i:02d}",
                "x": 196.0,
                "y": y,
            }
        )

    plates = [
        {
            "name": "Plate 1 - Black Core & ESP32 Sleds (Printer 1)",
            "color": "#222428",
            "filament_idx": 1,
            "preset": "zero_support",
            "overrides": {
                "sparse_infill_density": "12%",
                "sparse_infill_pattern": "gyroid",
                "wall_loops": "2",
            },
            "objects": [
                {
                    "stl": str(stls / "01_Tower_Core_Chassis_Black.stl"),
                    "name": "01_Tower_Core_Chassis_Black",
                    "x": 90.0,
                    "y": 128.0,
                },
                {
                    "stl": str(stls / "02_ESP32_Sled_SparkleMini_Black.stl"),
                    "name": "02_ESP32_Sled_SparkleMini_Black",
                    "x": 190.0,
                    "y": 95.0,
                },
                {
                    "stl": str(stls / "03_ESP32_Sled_DevKit30Pin_Black.stl"),
                    "name": "03_ESP32_Sled_DevKit30Pin_Black",
                    "x": 190.0,
                    "y": 160.0,
                },
            ],
        },
        {
            "name": "Plate 2A - Olive Battlement Crown, Tray & Side Armor (Printer 2)",
            "color": "#556340",
            "filament_idx": 2,
            "preset": "zero_support",
            "overrides": {
                "sparse_infill_density": "15%",
                "wall_loops": "3",
            },
            "objects": [
                {
                    "stl": str(stls / "05_Top_Picatinny_Battlement_Crown_Olive.stl"),
                    "name": "05_Top_Picatinny_Battlement_Crown_Olive",
                    "x": 72.0,
                    "y": 72.0,
                },
                {
                    "stl": str(stls / "06_Front_Tactical_Dice_Tray_Olive.stl"),
                    "name": "06_Front_Tactical_Dice_Tray_Olive",
                    "x": 192.0,
                    "y": 72.0,
                },
                {
                    "stl": str(stls / "07B_Armor_Side_Panel_Left_Lower_Olive.stl"),
                    "name": "07B_Armor_Side_Panel_Left_Lower_Olive",
                    "x": 52.0,
                    "y": 164.0,
                },
                {
                    "stl": str(stls / "10B_Armor_Rear_Panel_Lower_Olive.stl"),
                    "name": "10B_Armor_Rear_Panel_Lower_Olive",
                    "x": 52.0,
                    "y": 214.0,
                },
                {
                    "stl": str(stls / "07_Armor_Side_Panel_Left_Olive.stl"),
                    "name": "07_Armor_Side_Panel_Left_Olive",
                    "x": 132.0,
                    "y": 188.0,
                },
                {
                    "stl": str(stls / "08_Armor_Side_Panel_Right_Upper_Olive.stl"),
                    "name": "08_Armor_Side_Panel_Right_Upper_Olive",
                    "x": 210.0,
                    "y": 188.0,
                },
            ],
        },
        {
            "name": "Plate 2B - Olive Front/Rear Armor, Blank Bay & D20 Cupola",
            "color": "#556340",
            "filament_idx": 2,
            "preset": "zero_support",
            "overrides": {
                "sparse_infill_density": "15%",
                "wall_loops": "3",
            },
            "objects": [
                {
                    "stl": str(stls / "09_Armor_Front_Upper_Panel_Olive.stl"),
                    "name": "09_Armor_Front_Upper_Panel_Olive",
                    "x": 80.0,
                    "y": 82.0,
                },
                {
                    "stl": str(stls / "10_Armor_Rear_Panel_Olive.stl"),
                    "name": "10_Armor_Rear_Panel_Olive",
                    "x": 176.0,
                    "y": 82.0,
                },
                {
                    "stl": str(stls / "11_Blank_Bay_Cover_Olive.stl"),
                    "name": "11_Blank_Bay_Cover_Olive",
                    "x": 80.0,
                    "y": 178.0,
                },
                {
                    "stl": str(stls / "12_Blank_Cupola_Topper_Olive.stl"),
                    "name": "12_Blank_Cupola_Topper_Olive",
                    "x": 176.0,
                    "y": 178.0,
                },
            ],
        },
        {
            "name": "Plate 3 - Glow-In-The-Dark / Translucent Diffuser Core (Printer 3)",
            "color": "#58F2C0",
            "filament_idx": 3,
            "preset": "petg_diffuser",
            "objects": [
                {
                    "stl": str(stls / "13_Glowing_Stair_Baffle_Exit_Glow.stl"),
                    "name": "13_Glowing_Stair_Baffle_Exit_Glow",
                    "x": 48.0,
                    "y": 62.0,
                },
                {
                    "stl": str(stls / "16_Glowing_Halo_Diffuser_Ring_Glow.stl"),
                    "name": "16_Glowing_Halo_Diffuser_Ring_Glow",
                    "x": 114.0,
                    "y": 72.0,
                },
                {
                    "stl": str(stls / "17_Tray_Glow_Accent_Liner_Glow.stl"),
                    "name": "17_Tray_Glow_Accent_Liner_Glow",
                    "x": 198.0,
                    "y": 72.0,
                },
                {
                    "stl": str(stls / "18_Turret_Rim_Glow_Gasket_Glow.stl"),
                    "name": "18_Turret_Rim_Glow_Gasket_Glow",
                    "x": 68.0,
                    "y": 184.0,
                },
                {
                    "stl": str(stls / "14_Glowing_Baffle_Mid_Glow.stl"),
                    "name": "14_Glowing_Baffle_Mid_Glow",
                    "x": 180.0,
                    "y": 158.0,
                },
                {
                    "stl": str(stls / "15_Glowing_Baffle_Upper_Glow.stl"),
                    "name": "15_Glowing_Baffle_Upper_Glow",
                    "x": 180.0,
                    "y": 210.0,
                },
            ],
        },
        {
            "name": "Plate 4 - Desert Tan Tactical Clips (16x) & Corner Feet (4x)",
            "color": "#C9B38C",
            "filament_idx": 4,
            "preset": "zero_support",
            "overrides": {
                "brim_type": "outer_only",
                "brim_width": "4",
                "wall_loops": "3",
                "sparse_infill_density": "25%",
            },
            "objects": tan_objects,
        },
    ]

    # Add Plate 5 for Tactical Mini Jesus Topper once sculpted & grafted!
    jesus_stl = stls / "21_Tactical_Mini_Jesus_Topper.stl"
    if jesus_stl.is_file():
        plates.append(
            {
                "name": "Plate 5 - Tactical Mini Jesus Topper (Tree Supports)",
                "color": "#E6D6B8",
                "filament_idx": 5,
                "preset": "armor_tree_brim",
                "overrides": {
                    "layer_height": "0.16",
                    "wall_loops": "3",
                    "sparse_infill_density": "15%",
                },
                "objects": [
                    {
                        "stl": str(jesus_stl),
                        "name": "21_Tactical_Mini_Jesus_Topper",
                        "x": 128.0,
                        "y": 128.0,
                    }
                ],
            }
        )

    manifest = {
        "title": "No-AMS ESP32 Glow Tactical Mini Jesus Dice Tower (@CosplayDad3D)",
        "output": str(out_3mf),
        "filaments": ["#222428", "#556340", "#58F2C0", "#C9B38C", "#E6D6B8"],
        "audit": True,
        "plates": plates,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[Manifest] Wrote {len(plates)}-plate manifest -> {manifest_path}")
    return manifest_path


def upgrade_3mf_to_standard_020_speeds(tmf_path: Path) -> None:
    """
    Replace legacy jewelry 0.12mm/60mms defaults from base template with crisp
    0.20mm Standard Bambu P2S/P1S speeds (nearly 3x faster print time!) while
    preserving per-plate 0.16mm override on Plate 6 Tactical Mini Jesus.
    """
    import zipfile

    tmp_path = tmf_path.with_suffix(".tmp.3mf")
    with zipfile.ZipFile(tmf_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            raw = zin.read(item.filename)
            if item.filename == "Metadata/project_settings.config":
                ps = json.loads(raw.decode("utf-8"))

                def _set_like(key: str, val: str) -> None:
                    cur = ps.get(key)
                    if isinstance(cur, list):
                        ps[key] = [val] * max(1, len(cur))
                    else:
                        ps[key] = val

                ps["layer_height"] = "0.2"
                ps["initial_layer_print_height"] = "0.2"
                ps["print_settings_id"] = "0.20mm Standard @BBL P2S"
                _set_like("outer_wall_speed", "200")
                _set_like("inner_wall_speed", "300")
                _set_like("sparse_infill_speed", "270")
                _set_like("internal_solid_infill_speed", "250")
                _set_like("top_surface_speed", "200")
                _set_like("default_acceleration", "10000")
                _set_like("outer_wall_acceleration", "5000")
                _set_like("inner_wall_acceleration", "10000")
                _set_like("top_surface_acceleration", "2000")
                raw = json.dumps(ps, indent=4).encode("utf-8")
            zout.writestr(item, raw)
    tmp_path.replace(tmf_path)
    print(f"[SpeedTune] Upgraded {tmf_path.name} -> 0.20mm Standard (180/250/270 mm/s)")


if __name__ == "__main__":
    import sys

    mp = write_manifest()
    if "--pack" in sys.argv:
        from cosplaydad.cad import pack_3mf, plate_audit

        out = pack_3mf.pack_from_manifest(mp, run_audit_override=False)
        upgrade_3mf_to_standard_020_speeds(out)
        rc = plate_audit.audit_3mf(out)
        if isinstance(rc, dict) and rc.get("failures"):
            raise SystemExit(1)
        if isinstance(rc, int) and rc != 0:
            raise SystemExit(rc)
