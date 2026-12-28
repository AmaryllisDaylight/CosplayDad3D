#!/usr/bin/env python3
"""
Pack `Master_Gothic_Wall_w10.stl` (Path A OpenVDB Hybrid) into a support-unlockable
1-Plate Bambu Lab P2S `.3mf`, run mandatory `plate_audit.audit_3mf(..., render_3d=True)`
+ XML check, and update `00_REVIEW_MASTER_GOTHIC_WALL_SHOWDOWN` in place!
"""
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
from cosplaydad.cad.geom_utils import batch_union
from cosplaydad.cad.parts.terrain_forge import box_xyz, clamp_z0_flat, keep_main_island
from cosplaydad.cad.stl_io import export_watertight_stl

GD = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark")
LAB = GD / "17_Cycle8_Master_Gothic_Wall_Lab"
W_ID = "w12"
W_DIR = LAB / "02_Wall_Iterations" / W_ID
COMP = LAB / "00_Competition_Benchmark"
OUT = GD / "00_REVIEW_MASTER_GOTHIC_WALL_SHOWDOWN"
OUT.mkdir(parents=True, exist_ok=True)

STL_RAW = W_DIR / f"Master_Gothic_Wall_{W_ID}.stl"
STL_STAND = W_DIR / f"Master_Gothic_Wall_{W_ID}_TestStand.stl"
TMF_OUT = OUT / f"Master_Gothic_Wall_{W_ID}_PATH_A_TEST_PRINT_P2S.3mf"

# Add two subtle rear beveled stone stabilizer buttress feet strictly behind the outer piers
# embedded deeply (`y1 - 6.0 mm`) into the rear plinth so `isl == 1` guaranteed (H/base = 4.11 <= 4.5, 0 brim)!
tm_raw = trimesh.load(str(STL_RAW), force="mesh")
m_raw = mf.Manifold(
    mf.Mesh(
        vert_properties=np.asarray(tm_raw.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm_raw.faces, dtype=np.uint32),
    )
)
bb = m_raw.bounding_box()
x0, y0, z0, x1, y1, z1 = [float(v) for v in bb]
y_foot_back = y0 + 40.0  # Total base depth = 40.0 mm -> H/base = 164.4 / 40.0 = 4.11 <= 4.5!
feet = []
for fx0, fx1 in ((x0 + 2.0, x0 + 17.0), (x1 - 17.0, x1 - 2.0)):
    feet.append(box_xyz(fx0, fx1, y1 - 6.0, y_foot_back, 0.0, 10.0))
    feet.append(box_xyz(fx0 + 1.0, fx1 - 1.0, y1 - 6.0, y_foot_back - 5.5, 9.5, 16.5))
m_stand = keep_main_island(clamp_z0_flat(batch_union([m_raw, *feet])))
export_watertight_stl(m_stand, STL_STAND, keep_largest_island=True, ground_z=True)

# 1. Pack Support-Unlockable 1-Plate P2S `.3mf` (`0.20mm Standard`, `3w / 10% Gyroid / Precise Outer Wall`,
#    ZERO per-object support lock; Studio Easy-Peel Tree Support defaults ready if user ticks Supports ON!)
part_ov = {
    "brim_type": "no_brim",
    "wall_loops": "3",
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
    "precise_outer_wall": "1",
}
pack_plates(
    [(f"Plate 1 - Master Gothic Wall {W_ID} Path A (63.6g Support-Free)", "#7D8085", 1, [(STL_STAND, f"master_gothic_wall_{W_ID}_path_a", 128.0, 128.0, part_ov, 1, "#7D8085")])],
    filaments=["#7D8085"],
    out_path=TMF_OUT,
    title=f"Master Gothic Wall {W_ID} Path A OpenVDB (Support-Free)",
    run_audit=False,
    project_overrides={
        "enable_support": "0",
        "support_style": "tree_slim",
        "tree_support_wall_count": "1",
        "support_top_z_distance": "0.3",
        "support_bottom_z_distance": "0.3",
        "support_object_xy_distance": "0.7",
        "support_threshold_angle": "42",
        "support_interface_top_layers": "2",
        "precise_outer_wall": "1",
        "wall_loops": "3",
        "sparse_infill_density": "10%",
        "sparse_infill_pattern": "gyroid",
    },
    quality="standard_020",
)
with zipfile.ZipFile(TMF_OUT, "r") as zf:
    assert 'key="enable_support"' not in zf.read("Metadata/model_settings.config").decode("utf-8"), "Per-object support lock leaked!"

res = plate_audit.audit_3mf(TMF_OUT, out_dir=OUT, allow_pip=False, render_3d=True)
assert res["passed"], f"Plate audit FAILED: {res['failures']}"
print(f"3MF PASS: {TMF_OUT.name} | audit={res['visual_audit_sheet']}")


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


# 2. Drop all w12 Path A Showdown Images cleanly into `00_REVIEW_MASTER_GOTHIC_WALL_SHOWDOWN` (overwrite in place!)
shutil.copy2(W_DIR / f"MasterWall_{W_ID}_03_BAMBU_3ZONES_BEFORE_AFTER.jpg", OUT / "00_BEFORE_AFTER_W7_vs_W12_PATH_A_3ZONES_CLOSEUP.jpg")
shutil.copy2(W_DIR / f"MasterWall_{W_ID}_01_OVERALL.jpg", OUT / "01_OUR_MASTER_WALL_w12_PATH_A_OVERALL.jpg")
shutil.copy2(W_DIR / f"MasterWall_{W_ID}_02_ZOOMED_MACRO.jpg", OUT / "02_OUR_MASTER_WALL_w12_PATH_A_4x_ZOOMED_MACRO.jpg")

_compose_row(
    f"PROGRESSION: OLD V2_02 (REJECTED)  ->  #1 AI NORTH STAR (AI_10)  ->  OUR {W_ID.upper()} PATH A OPENVDB",
    [
        ("OLD V2_02 r8 (BEFORE)", GD / "16_Cycle7_FoldForge_v3_HQ_4Hero_Rebuild" / "v2_02_hq_cathedral_transept" / "r8" / "st_01_slicer_hero.png"),
        ("#1 AI NORTH STAR (AI_10, 9.4/10)", LAB / "01_AI_10_Concepts" / "AI_10_T10b_Ultimate_FDM_Master_v3.jpg"),
        (f"OUR NEW 3D STL: {W_ID.upper()} PATH A OPENVDB", W_DIR / f"MasterWall_{W_ID}_raw_overall_34.png"),
    ],
    OUT / f"03_SHOWDOWN_Old_vs_AI10_vs_Our_{W_ID.upper()}_PATH_A.jpg",
)

_compose_row(
    "4x EXTREME MACRO TEXTURE SHOWDOWN (EXACT SAME FLAT-SHADED BAMBU SLICER SHADER!)",
    [
        (f"OUR {W_ID.upper()} PATH A — PLINTH, QUOINS & SHUTTER", W_DIR / f"MasterWall_{W_ID}_raw_macro_1.png"),
        (f"OUR {W_ID.upper()} PATH A — VOUSSOIRS & CENTRAL ARCH", W_DIR / f"MasterWall_{W_ID}_raw_macro_2.png"),
        (f"OUR {W_ID.upper()} PATH A — SHATTERED GABLE & ROSE", W_DIR / f"MasterWall_{W_ID}_raw_macro_4.png"),
        ("COMPETITOR: OpenForge CutStone (545k tris)", COMP / "renders" / "COMP_OpenForge_ArchedWindow_raw_macro_4.png"),
        ("COMPETITOR: OpenForge RoughStone (345k tris)", COMP / "renders" / "COMP_OpenForge_RoughStone_raw_macro_3.png"),
    ],
    OUT / f"04_SHOWDOWN_4x_MACRO_Ours_{W_ID.upper()}_vs_OpenForge_Competitors.jpg",
    h=720,
)

# Remove stale failed w10 3mf/audit files if present so folder stays clean!
for stale in (
    OUT / "Master_Gothic_Wall_w10_PATH_A_TEST_PRINT_P2S.3mf",
    OUT / "Master_Gothic_Wall_w10_PATH_A_TEST_PRINT_P2S_PlateAudit_3D.jpg",
    OUT / "Master_Gothic_Wall_w10_PATH_A_TEST_PRINT_P2S_PlateAudit_3D.json",
):
    if stale.exists():
        try:
            stale.unlink()
        except Exception:
            pass

print("Showdown gallery updated:", sorted(p.name for p in OUT.iterdir()))
