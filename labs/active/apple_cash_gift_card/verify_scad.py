#!/usr/bin/env python3
"""Render & compile-verify Digital_Gift_Card_Customizer.scad across 4 brand/occasion presets."""
import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image
from cosplaydad.config import find_drive_root

OSC = r"C:\tools\OpenSCAD-2026.11.29-x86-64\openscad.com"
SCAD = Path(__file__).resolve().parent / "Digital_Gift_Card_Customizer.scad"
OUT_DIR = find_drive_root() / "_Labs" / "apple_cash_gift_card"
OUT_DIR.mkdir(parents=True, exist_ok=True)
shutil.copy2(SCAD, OUT_DIR / SCAD.name)

presets = [
    ("scad_01_apple_xmas", {}),
    (
        "scad_02_greenlight_bday",
        {
            "Card_Brand": "Greenlight",
            "Occasion": "Happy Birthday",
            "Amount": "$50",
            "To_Name": "Emma",
            "From_Name": "Dad",
        },
    ),
    (
        "scad_03_venmo_congrats_blank",
        {
            "Card_Brand": "Venmo",
            "Occasion": "Congrats!",
            "Amount": "$75",
            "To_Name": "",
            "From_Name": "",
        },
    ),
    (
        "scad_04_giftcard_mom",
        {
            "Card_Brand": "Gift Card",
            "Occasion": "Thank You",
            "Amount": "$25",
            "To_Name": "",
            "From_Name": "Mom",
        },
    ),
]

pngs = []
for name, params in presets:
    png = OUT_DIR / f"{name}.png"
    dargs = []
    for k, v in params.items():
        dargs.extend(["-D", f"{k}={json.dumps(v)}"])
    cmd = [
        OSC,
        "--backend=Manifold",
        "--projection=ortho",
        "--camera=0,0,0,0,0,0,225",
        "--imgsize=1100,720",
        "--colorscheme=Tomorrow",
        "-o",
        str(png),
    ] + dargs + [str(SCAD)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(f"[{name}] rc={r.returncode} | {r.stderr.strip()[:240]}")
    if png.exists():
        pngs.append(png)

if len(pngs) == 4:
    ims = [Image.open(p) for p in pngs]
    w, h = ims[0].size
    grid = Image.new("RGB", (2 * w, 2 * h), (240, 240, 242))
    grid.paste(ims[0], (0, 0))
    grid.paste(ims[1], (w, 0))
    grid.paste(ims[2], (0, h))
    grid.paste(ims[3], (w, h))
    grid.save(OUT_DIR / "04_OpenSCAD_Customizer_4Brand_ProofGrid.jpg", quality=95)
    for p in pngs:
        p.unlink()
    print("[OpenSCAD Proof] Saved 04_OpenSCAD_Customizer_4Brand_ProofGrid.jpg")

# Full Manifold CSG 3MF export test (both upright & face-down!)
for mode_nm, fd in [("upright", "false"), ("facedown", "true")]:
    t3 = OUT_DIR / f"_verify_scad_{mode_nm}.3mf"
    r3 = subprocess.run(
        [OSC, "--backend=Manifold", "--export-format=3mf", "-D", f"Print_Face_Down={fd}", "-o", str(t3), str(SCAD)],
        capture_output=True,
        text=True,
    )
    kb = round(t3.stat().st_size / 1024, 1) if t3.exists() else 0
    print(f"[OpenSCAD 3MF {mode_nm}] rc={r3.returncode} | {kb} KB | {r3.stderr.strip()[:240]}")
    if t3.exists():
        t3.unlink()
