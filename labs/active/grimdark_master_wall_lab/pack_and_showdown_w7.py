#!/usr/bin/env python3
"""
Pack `Master_Gothic_Wall_w7.stl` into a support-unlockable 1-Plate Bambu Lab P2S `.3mf`,
run mandatory `plate_audit.audit_3mf(..., render_3d=True)` + XML check, and compose ONE
ultra-clean flat Head-to-Head Showdown folder (`00_REVIEW_MASTER_GOTHIC_WALL_SHOWDOWN`)!
"""
import json
import shutil
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import manifold3d as mf
import numpy as np
import trimesh

import cosplaydad  # noqa: F401
from cosplaydad.cad import plate_audit
from cosplaydad.cad.pack_3mf import pack_plates
from cosplaydad.cad.parts.terrain_forge import box_xyz, clamp_z0_flat
from cosplaydad.cad.stl_io import export_watertight_stl

GD = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark")
LAB = GD / "17_Cycle8_Master_Gothic_Wall_Lab"
W7_DIR = LAB / "02_Wall_Iterations" / "w7"
COMP = LAB / "00_Competition_Benchmark"
OUT = GD / "00_REVIEW_MASTER_GOTHIC_WALL_SHOWDOWN"
OUT.mkdir(parents=True, exist_ok=True)

STL_W7_RAW = W7_DIR / "Master_Gothic_Wall_w7.stl"
STL_W7 = W7_DIR / "Master_Gothic_Wall_w7_TestStand.stl"
TMF_W7 = OUT / "Master_Gothic_Wall_w7_TEST_PRINT_P2S.3mf"

# Add two subtle rear beveled stone stabilizer buttress feet strictly behind the outer piers
# so this standalone 164mm-tall single wall stands rock-solid on both PEI bed & desk (ratio 4.1 <= 4.5, 0 brim)!
tm_raw = trimesh.load(str(STL_W7_RAW), force="mesh")
m_raw = mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm_raw.vertices, dtype=np.float32), tri_verts=np.asarray(tm_raw.faces, dtype=np.uint32)))
bb = m_raw.bounding_box()
x0, y0, z0, x1, y1, z1 = [float(v) for v in bb]
y_foot_back = y0 + 40.0  # Total base depth = 40.0 mm -> H/base = 164.4 / 40.0 = 4.11 <= 4.5!
feet = []
for fx0, fx1 in ((x0 + 1.5, x0 + 16.5), (x1 - 16.5, x1 - 1.5)):
    # Stepped 45-deg beveled rear stone plinth foot (0% overhang!)
    feet.append(box_xyz(fx0, fx1, y1 - 3.0, y_foot_back, 0.0, 10.0))
    feet.append(box_xyz(fx0 + 1.0, fx1 - 1.0, y1 - 3.0, y_foot_back - 5.5, 9.5, 16.5))
m_stand = clamp_z0_flat(m_raw + feet[0] + feet[1])
export_watertight_stl(m_stand, STL_W7, keep_largest_island=True, ground_z=True)

# 1. Pack Support-Unlockable 1-Plate P2S `.3mf` (`3w / 10% Gyroid / Precise Outer Wall`, ZERO per-object support lock!)
part_ov = {
    "brim_type": "no_brim",
    "wall_loops": "3",
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
    "precise_outer_wall": "1",
}
pack_plates(
    [("Plate 1 - Master Gothic Wall w7 (63.7g Support-Free Test)", "#7D8085", 1, [(STL_W7, "master_gothic_wall_w7", 128.0, 128.0, part_ov, 1, "#7D8085")])],
    filaments=["#7D8085"],
    out_path=TMF_W7,
    title="Master Gothic Wall w7 (Cycle 8 Craft Benchmark — 0.30% ov52)",
    run_audit=False,
    project_overrides={
        "enable_support": "0",
        "precise_outer_wall": "1",
        "wall_loops": "3",
        "sparse_infill_density": "10%",
        "sparse_infill_pattern": "gyroid",
    },
    quality="standard_020",
)
with zipfile.ZipFile(TMF_W7, "r") as zf:
    assert 'key="enable_support"' not in zf.read("Metadata/model_settings.config").decode("utf-8"), "Per-object support lock leaked!"

res = plate_audit.audit_3mf(TMF_W7, out_dir=OUT, allow_pip=False, render_3d=True)
assert res["passed"], f"Plate audit FAILED: {res['failures']}"
print(f"3MF PASS: {TMF_W7.name} | audit={res['visual_audit_sheet']}")


def _compose_row(title: str, items, dst: Path, h: int = 860):
    imgs = []
    for lbl, p in items:
        im = Image.open(p).convert("RGB")
        imgs.append((lbl, im.resize((int(im.width * h / im.height), h), Image.Resampling.LANCZOS)))
    pad, hdr, bar = 16, 56, 34
    W = pad * (len(imgs) + 1) + sum(im.width for _, im in imgs)
    H = hdr + bar + h + pad * 2
    canvas = Image.new("RGB", (W, H), (18, 20, 26))
    draw = ImageDraw.Draw(canvas)
    try:
        fh = ImageFont.truetype("consolab.ttf", 24)
        fb = ImageFont.truetype("consola.ttf", 17)
    except Exception:
        fh = fb = ImageFont.load_default()
    draw.text((pad, 14), title, fill=(250, 225, 145), font=fh)
    cx = pad
    for lbl, im in imgs:
        draw.rectangle([cx, hdr, cx + im.width, hdr + bar], fill=(32, 36, 46))
        draw.text((cx + 10, hdr + 7), lbl, fill=(235, 240, 250), font=fb)
        canvas.paste(im, (cx, hdr + bar))
        cx += im.width + pad
    canvas.save(dst, "JPEG", quality=93)


# 2. Build the 7-image clean Showdown Scroll Gallery!
shutil.copy2(W7_DIR / "MasterWall_w7_01_OVERALL.jpg", OUT / "01_OUR_MASTER_WALL_w7_OVERALL.jpg")
shutil.copy2(W7_DIR / "MasterWall_w7_02_ZOOMED_MACRO.jpg", OUT / "02_OUR_MASTER_WALL_w7_4x_ZOOMED_MACRO.jpg")

_compose_row(
    "PROGRESSION: OLD V2_02 (REJECTED)  ->  #1 AI NORTH STAR (AI_10)  ->  OUR NEW MASTER WALL (W7, 0.30% ov52)",
    [
        ("OLD V2_02 r8 (BEFORE)", GD / "16_Cycle7_FoldForge_v3_HQ_4Hero_Rebuild" / "v2_02_hq_cathedral_transept" / "r8" / "st_01_slicer_hero.png"),
        ("#1 AI NORTH STAR (AI_10, 9.4/10)", LAB / "01_AI_10_Concepts" / "AI_10_T10b_Ultimate_FDM_Master_v3.jpg"),
        ("OUR NEW 3D STL: MASTER WALL W7 (826k TRIS)", W7_DIR / "MasterWall_w7_raw_overall_34.png"),
    ],
    OUT / "03_SHOWDOWN_Old_vs_AI10_vs_Our_W7.jpg",
)

_compose_row(
    "4x EXTREME MACRO TEXTURE SHOWDOWN (EXACT SAME FLAT-SHADED BAMBU SLICER SHADER!)",
    [
        ("OUR MASTER WALL W7 — WINDOWS & VOUSSOIRS", W7_DIR / "MasterWall_w7_raw_macro_2.png"),
        ("OUR MASTER WALL W7 — FIELD, SPALLED BRICK & ARCADE", W7_DIR / "MasterWall_w7_raw_macro_3.png"),
        ("COMPETITOR: OpenForge CutStone (545k tris)", COMP / "renders" / "COMP_OpenForge_ArchedWindow_raw_macro_4.png"),
    ],
    OUT / "04_SHOWDOWN_4x_MACRO_Ours_W7_vs_OpenForge_Competitor.jpg",
)

shutil.copy2(COMP / "renders" / "COMP_OpenForge_ArchedWindow_01_OVERALL.jpg", OUT / "05_COMPETITOR_OpenForge_Overall_and_RedArch.jpg")

_compose_row(
    "MAKERWORLD TOP-DOWNLOADED COMPETITORS (@TwoGoblins, @Wargame_Terrain, Ulvheim)",
    [
        ("@TwoGoblins (3,700 DLs)", COMP / "05_TwoGoblins_Imperial_Sector_L_Shaped_Ruins.jpg"),
        ("@Wargame_Terrain #1 (4,700 DLs)", COMP / "01_Wargame_Terrain_Wargame_terrain_ruin_Grimdark_Gothic_Alpha.jpg"),
        ("Ulvheim Ruins (Stone Benchmark)", COMP / "02_user_2797259828_Ulvheim_building_and_ruins_A.jpg"),
    ],
    OUT / "06_COMPETITOR_MakerWorld_Top_3_Photos.jpg",
    h=700,
)

shutil.copy2(LAB / "01_AI_10_Concepts" / "00_AI_10_CONCEPTS_GRID_5x2.jpg", OUT / "07_ALL_10_AI_WALL_CONCEPTS_5x2.jpg")
print("Showdown gallery complete:", sorted(p.name for p in OUT.iterdir()))
