#!/usr/bin/env python3
"""
Create ONE clean, flat, numbered `.jpg` review gallery folder so the user can open it
in Windows Explorer / Photos and press Right Arrow to scroll through all 18 FoldForge pieces
(12 new Expo FoldForge pieces E01-E12 + 6 hidden-hinge FoldForge v2 pieces V2_01-V2_06).
"""
import json
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

GRIM_DARK = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark")
R15 = GRIM_DARK / "15_Cycle6_Expo_FoldForge_12_Collection"
R13 = GRIM_DARK / "13_Cycle5_FoldForge_v2_BattleForged_Table"
OUT = GRIM_DARK / "00_REVIEW_GALLERY_FoldForge_All_18_Updated"

OUT.mkdir(parents=True, exist_ok=True)


def _save_jpg(src: Path, dst: Path):
    if src.suffix.lower() in (".jpg", ".jpeg"):
        shutil.copy2(src, dst)
    else:
        Image.open(src).convert("RGB").save(dst, "JPEG", quality=93)


def _compose_side_by_side(title: str, left_lbl: str, left_p: Path, right_lbl: str, right_p: Path, dst: Path):
    im_l = Image.open(left_p).convert("RGB")
    im_r = Image.open(right_p).convert("RGB")
    h = 900
    im_l = im_l.resize((int(im_l.width * h / im_l.height), h), Image.Resampling.LANCZOS)
    im_r = im_r.resize((int(im_r.width * h / im_r.height), h), Image.Resampling.LANCZOS)
    pad, hdr, sub = 18, 56, 36
    w = pad * 3 + im_l.width + im_r.width
    H = hdr + sub + h + pad
    canvas = Image.new("RGB", (w, H), (22, 24, 30))
    draw = ImageDraw.Draw(canvas)
    try:
        f_big = ImageFont.truetype("consolab.ttf", 26)
        f_sub = ImageFont.truetype("consola.ttf", 19)
    except Exception:
        f_big = ImageFont.load_default()
        f_sub = f_big
    draw.text((pad, 14), title, fill=(245, 225, 165), font=f_big)
    draw.rectangle([pad, hdr, pad + im_l.width, hdr + sub], fill=(34, 38, 48))
    draw.text((pad + 12, hdr + 8), left_lbl, fill=(230, 235, 245), font=f_sub)
    canvas.paste(im_l, (pad, hdr + sub))
    rx = pad * 2 + im_l.width
    draw.rectangle([rx, hdr, rx + im_r.width, hdr + sub], fill=(34, 38, 48))
    draw.text((rx + 12, hdr + 8), right_lbl, fill=(230, 235, 245), font=f_sub)
    canvas.paste(im_r, (rx, hdr + sub))
    canvas.save(dst, "JPEG", quality=93)


# 1. Overviews first (000 - 005)
overviews = [
    ("000_OVERVIEW_New_Expo12_All_Deployed.jpg", R15 / "EXPO_12_MASTER_DEPLOYED_4x3.jpg"),
    ("001_OVERVIEW_New_Expo12_All_Folded.jpg", R15 / "EXPO_12_MASTER_FOLDED_4x3.jpg"),
    ("002_OVERVIEW_New_Expo12_Concept_vs_Final.jpg", R15 / "EXPO_12_CONCEPT_VS_FINAL_4x6.jpg"),
    ("003_OVERVIEW_V2_6Ruins_All_Deployed.jpg", R13 / "FOLDFORGE_V2_MASTER_DEPLOYED_3x2.jpg"),
    ("004_OVERVIEW_V2_6Ruins_All_Folded.jpg", R13 / "FOLDFORGE_V2_MASTER_FOLDED_3x2.jpg"),
    ("005_OVERVIEW_V2_Footprint_Mats.jpg", R13 / "00_Footprint_Mats" / "FOOTPRINT_MATS_SHOWCASE_2x2.jpg"),
]
for name, src in overviews:
    if src.is_file():
        _save_jpg(src, OUT / name)

# 2. All 12 NEW Expo FoldForge pieces (01 - 12), 2 slides each:
#    a = Concept Art vs Final 3D vs Folded
#    b = All 6 Angles (including Rear Hidden Hinges, Open Shutters, Close-Up)
man15 = json.loads((R15 / "00_Print_Ready_3MFs" / "expo_12_3mf_manifest.json").read_text(encoding="utf-8"))
for idx, item in enumerate(man15["p2s_kits"], 1):
    kid = item["kit_id"]
    slug = item["slug"]
    cyc = item["cycle"]
    clean_name = slug.replace(f"{kid.lower()}_", "")
    cdir = R15 / slug / cyc
    _save_jpg(cdir / f"{kid}_{cyc}_vs_concept.jpg", OUT / f"{idx:02d}_{kid}_{clean_name}_A_Concept_Hero_Folded.jpg")
    _save_jpg(cdir / f"{kid}_{cyc}_audit_3x2.jpg", OUT / f"{idx:02d}_{kid}_{clean_name}_B_All_6_Views.jpg")

# 3. All 6 Hidden-Hinge FoldForge v2 pieces (13 - 18), 2 slides each:
#    a = Big Deployed Hero vs Folded Travel State
#    b = All 6 Angles (including Rear Hidden Hinges, Open Shutters, Close-Up)
v2_kits = [
    ("V2_01", "v2_01_gothic_corner_ruin", "Gothic Corner Ruin"),
    ("V2_02", "v2_02_cathedral_transept_accordion", "Cathedral Transept (Hidden Hinges)"),
    ("V2_03", "v2_03_reactor_corner_bunker", "Reactor Corner Bunker (Hidden Hinges)"),
    ("V2_04", "v2_04_urban_brick_corner", "Urban Brick Corner (Hidden Hinges)"),
    ("V2_05", "v2_05_brutalist_flak_redoubt", "Brutalist Flak Redoubt (Hidden Hinges)"),
    ("V2_06", "v2_06_barricade_defense_chain", "Barricade Defense Chain (Hidden Hinges)"),
]
for offset, (vid, slug, title) in enumerate(v2_kits, 13):
    kdir = R13 / slug
    # Pick highest round folder (r3 > r2 > r1)
    rounds = sorted([d for d in kdir.iterdir() if d.is_dir() and d.name.startswith("r") and d.name[1:].isdigit()], key=lambda d: int(d.name[1:]), reverse=True)
    rdir = rounds[0]
    rnd = rdir.name
    clean_name = slug.replace(f"{vid.lower()}_", "")
    _compose_side_by_side(
        f"{vid} — {title} ({rnd.upper()} Final)",
        "DEPLOYED HERO", rdir / "01_hero_34.png",
        "FOLDED FLAT", rdir / "04_folded_34.png",
        OUT / f"{offset:02d}_{vid}_{clean_name}_A_Hero_Folded.jpg",
    )
    _save_jpg(rdir / f"{vid}_{rnd}_audit_3x2.jpg", OUT / f"{offset:02d}_{vid}_{clean_name}_B_All_6_Views.jpg")

files = sorted(OUT.glob("*.jpg"))
print(f"Created {len(files)} numbered JPEGs in {OUT}")
for f in files[:10]:
    print(" ", f.name)
print("  ...")
for f in files[-4:]:
    print(" ", f.name)
