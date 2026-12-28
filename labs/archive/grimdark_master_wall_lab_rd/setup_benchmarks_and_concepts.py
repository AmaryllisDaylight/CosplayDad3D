#!/usr/bin/env python3
"""
1. Collect the 10 distinct AI master-sculpt Gothic wall concepts (`AI_01`..`AI_10`) into
   `17_Cycle8_Master_Gothic_Wall_Lab/01_AI_10_Concepts/` and compose a crisp 5x2 contact sheet.
2. Render the real sculpted OpenForge competitor STLs (`OpenForge_CutStone_ArchedWindow.stl`,
   `OpenForge_CutStone_ArchedDoor.stl`, `OpenForge_RoughStone_Wall4x1.stl`) AND our current
   `V2_02 r8` front wall baseline under the EXACT SAME flat-shaded Bambu Studio Slicer camera!
"""
import shutil
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_wall_dual import render_wall_dual_sheets

BRAIN = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\c601f768-6227-4a4f-840f-0f06c10e31b1")
LAB = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark\17_Cycle8_Master_Gothic_Wall_Lab")
COMP = LAB / "00_Competition_Benchmark"
CONC = LAB / "01_AI_10_Concepts"
CONC.mkdir(parents=True, exist_ok=True)

AI_10 = [
    ("AI_01", "T01a Ulvheim Cathedral Ashlar", BRAIN / "gothic_cathedral_ruin_master_sculpt_1798379715549.jpg"),
    ("AI_02", "T01b Ulvheim Plinth + Spalled Brick", BRAIN / "gothic_cathedral_ruin_master_sculpt_v2_1798379743814.jpg"),
    ("AI_03", "T02 High-Gothic Deluxe Arcading", BRAIN / "gothic_cathedral_wall_t02_sculpt_refined_1798379731011.jpg"),
    ("AI_04", "T03 Peeling Stucco Over Brick Core", BRAIN / "t03_gothic_cathedral_wall_sculpt_v2_1798379744343.jpg"),
    ("AI_05", "T04 Rusticated Fortress Cathedral", BRAIN / "gothic_wall_t04_master_sculpt_1798379718418.jpg"),
    ("AI_06", "T05 Grimdark Reinforced Cathedral", BRAIN / "gothic_cathedral_wall_t05_sculpt_v2_1798379735481.jpg"),
    ("AI_07", "T06 Ancient Eroded Limestone", BRAIN / "gothic_cathedral_ruin_sculpt_t06_1798379801193.jpg"),
    ("AI_08", "T07 Flemish Stone & Fine Brick", BRAIN / "gothic_cathedral_wall_t07_refined_1798379826982.jpg"),
    ("AI_09", "T10a Ultimate FDM Master v2", BRAIN / "gothic_cathedral_wall_master_sculpt_v2_1798379776319.jpg"),
    ("AI_10", "T10b Ultimate FDM Master v3", BRAIN / "gothic_cathedral_wall_master_sculpt_v3_1798379800389.jpg"),
]

copied = []
for aid, lbl, src in AI_10:
    dst = CONC / f"{aid}_{lbl.replace(' ', '_').replace('+', 'and').replace('&', 'and')}.jpg"
    shutil.copy2(src, dst)
    copied.append((aid, lbl, dst))

# Compose 5x2 Contact Sheet (3100 x 1360)
tw, th, pad, hdr, bar = 600, 600, 14, 58, 32
grid = Image.new("RGB", (pad * 6 + tw * 5, hdr + pad * 3 + (th + bar) * 2), (18, 20, 26))
draw = ImageDraw.Draw(grid)
try:
    fh = ImageFont.truetype("consolab.ttf", 26)
    fb = ImageFont.truetype("consolab.ttf", 16)
except Exception:
    fh = fb = ImageFont.load_default()
draw.text((pad, 14), "CYCLE 8: 10 AI MASTER-SCULPT GOTHIC WALL TARGETS (AI_01 - AI_10) — GRADE & PICK #1 NORTH STAR", fill=(250, 225, 145), font=fh)
for i, (aid, lbl, p) in enumerate(copied):
    c, r = i % 5, i // 5
    x0 = pad + c * (tw + pad)
    y0 = hdr + pad + r * (th + bar + pad)
    draw.rectangle([x0, y0, x0 + tw, y0 + bar], fill=(32, 36, 46))
    draw.text((x0 + 8, y0 + 7), f"{aid}: {lbl}", fill=(235, 240, 250), font=fb)
    im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
    grid.paste(im, (x0, y0 + bar))
grid_p = CONC / "00_AI_10_CONCEPTS_GRID_5x2.jpg"
grid.save(grid_p, "JPEG", quality=93)
print("Saved 10-concept grid:", grid_p)

# Render 2 OpenForge sculpted competitor wall STLs at EXACT matching flat-shaded Bambu Slicer camera!
for fname, tag in [
    ("OpenForge_CutStone_ArchedWindow.stl", "COMP_OpenForge_ArchedWindow"),
    ("OpenForge_CutStone_ArchedDoor.stl", "COMP_OpenForge_ArchedDoor"),
    ("OpenForge_RoughStone_Wall4x1.stl", "COMP_OpenForge_RoughStone"),
]:
    sp = COMP / fname
    tm = trimesh.load(str(sp), force="mesh")
    ex = [round(float(x), 1) for x in tm.extents]
    print(f"Competitor {fname}: tris={len(tm.faces):,}, extents={ex}")
    ov, mc = render_wall_dual_sheets(
        stl_path=sp,
        out_dir=COMP / "renders",
        prefix=tag,
        title=f"COMPETITOR: {fname}",
        banner=f"tris={len(tm.faces):,} | dims={ex[0]}x{ex[1]}x{ex[2]}mm",
        front_is_pos_y=False,
        samples=20,
        macros=[
            {"fx": 0.25, "fz": 0.25, "az": 16.0, "el": 12.0, "dist_scale": 0.52},
            {"fx": 0.50, "fz": 0.55, "az": 8.0,  "el": 10.0, "dist_scale": 0.52},
            {"fx": 0.75, "fz": 0.45, "az": -16.0,"el": 12.0, "dist_scale": 0.52},
            {"fx": 0.50, "fz": 0.80, "az": 12.0, "el": 14.0, "dist_scale": 0.52},
        ],
    )
    print(f"  Rendered competitor -> {ov.name}, {mc.name}")
