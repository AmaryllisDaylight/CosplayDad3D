#!/usr/bin/env python3
"""Extract exact mm Front 0° blueprints + Side 90° target profiles for all 3 shields."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import extract_concept_blueprint
from shield_cv_2view import build_target_side_profile

SUITE = find_drive_root() / "06_Parametric_Suites" / "11_AutoLab_V4_Shields"
CONCEPTS = SUITE / "00_Concepts"
BP_DIR = SUITE / "00_Blueprints"
BP_DIR.mkdir(parents=True, exist_ok=True)

SPECS = {
    "SH1_Dwarven_Runic_Heater": {
        "target_height_mm": 670.0,
        "side": {
            "height_mm": 670.0,
            "dome_x_mm": 60.0,
            "dome_z_mm": 22.0,
            "thickness_mm": 12.5,
            "boss_v_offset_mm": 24.0,
            "boss_radius_mm": 92.0,
            "boss_protrusion_mm": 52.0,
            "rear_grip_depth_mm": 44.0,
            "radial_dome": False,
        },
    },
    "SH2_Gothic_Cathedral_Kite": {
        "target_height_mm": 760.0,
        "side": {
            "height_mm": 760.0,
            "dome_x_mm": 68.0,
            "dome_z_mm": 30.0,
            "thickness_mm": 12.0,
            "boss_v_offset_mm": 126.0,
            "boss_radius_mm": 84.0,
            "boss_protrusion_mm": 24.0,
            "rear_grip_depth_mm": 44.0,
            "radial_dome": False,
        },
    },
    "SH3_Norse_Bossed_Round": {
        "target_height_mm": 600.0,
        "side": {
            "height_mm": 600.0,
            "dome_x_mm": 44.0,
            "dome_z_mm": 44.0,
            "thickness_mm": 13.0,
            "boss_v_offset_mm": 0.0,
            "boss_radius_mm": 100.0,
            "boss_protrusion_mm": 58.0,
            "rear_grip_depth_mm": 40.0,
            "radial_dome": True,
        },
    },
}

tiles = []
for sid, cfg in SPECS.items():
    img_p = CONCEPTS / f"{sid}.jpg"
    bp = extract_concept_blueprint(
        img_p,
        target_height_mm=cfg["target_height_mm"],
        flip_v=False,
        n_stations=41,
        out_json=BP_DIR / f"{sid}_blueprint.json",
        out_preview_img=BP_DIR / f"{sid}_bp_preview.jpg",
    )
    bp["side_target"] = build_target_side_profile(**cfg["side"])
    (BP_DIR / f"{sid}_blueprint.json").write_text(json.dumps(bp, indent=2), encoding="utf-8")
    print(f"[{sid}] H={bp['target_height_mm']} W={bp['target_width_mm']} aspect={bp['aspect_ratio']} peak_z={bp['peak_width_z_mm']} void_r={bp['void_ratio']}")
    # Quick compact 3-up board
    im = Image.open(img_p).convert("RGB")
    sc = min(560 / im.width, 640 / im.height)
    r = im.resize((int(im.width * sc), int(im.height * sc)), Image.Resampling.LANCZOS)
    t = Image.new("RGB", (580, 690), (16, 19, 25))
    t.paste(r, ((580 - r.width) // 2, (640 - r.height) // 2))
    d = ImageDraw.Draw(t)
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 16)
    except Exception:
        f = ImageFont.load_default()
    d.text((16, 652), f"{sid} ({bp['target_width_mm']:.0f}x{bp['target_height_mm']:.0f}mm)", fill=(246, 224, 156), font=f)
    tiles.append(t)

board = Image.new("RGB", (580 * 3 + 32, 740), (12, 15, 21))
dr = ImageDraw.Draw(board)
try:
    fh = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 22)
except Exception:
    fh = ImageFont.load_default()
dr.text((18, 12), "AUTOLAB V4 SHIELDS — 3 MUSEUM TARGET CONCEPTS (DEAD-ON 0° ORTHO)", fill=(246, 222, 150), font=fh)
for i, t in enumerate(tiles):
    board.paste(t, (8 + i * (580 + 8), 46))
out_b = CONCEPTS / "00_Target_Concepts_3Up.jpg"
board.save(out_b, quality=92)
print("Saved board:", out_b)
