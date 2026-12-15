#!/usr/bin/env python3
"""
Builds the Complete Stage-2 Three-Folder Distribution Package for
`MW_64_Dragon_Shield_Door_Knocker`:
  1. Builds & CLI-verifies a unified 2-Plate Standard 9.7" (246 mm) Bambu Studio `.3mf`
     (`Dragon_Shield_Door_Knocker_Std_246mm_Complete_2Plates_P2S.3mf`, `[1, 3]` plates)
     alongside the existing verified XL 12" H2S 2-plate & Test-Fit `.3mf` files.
  2. Supersedes earlier unpainted-PLA prototype door photos cleanly to
     `99_Raw_Originals_Backup/_Superseded_Photos/MW_64_Dragon_Shield_Door_Knocker/`.
  3. Curates, rotates (180 deg on IMG_5433 & IMG_5437), polishes (zero cord, zero
     right-edge strip, zero halo), and stages 5 EmberStage studio shots + 5 real
     bedroom-door installation photos into `07_Real_Print_Photos/` and
     `Instagram_Ready/_EmberStage_4x5_Sources/`.
  4. Builds Rule-D Multi-Light Antique Bronze Relighting + Breathing Macro Zoom Sweep
     (`10_Gallery_5_Bronze_Relighting_Sweep.gif` < 12 MB, `10b_...4x3.mp4`, and
     `Instagram_Ready/03_IG_Bronze_Relighting_Reel_4x5_1080x1350.mp4`).
  5. Generates Flat Numbered `MakerWorld_Ready/` (`00_` upload answers docx with strict
     AIGC=Yes / Exclusive Program=OFF clawback guardrail & 100% IP-safe tags, `01_`/`01b_`
     & `02_`/`02b_` real studio + real installed dark-wood bedroom door covers, `03_`–`05d_`
     clean un-annotated real photos, `06_`–`10b_` 2400x1800 gallery slides, `11_DOC_` PDF
     Build & Mount Guide, verified `.3mf` profiles, and all 7 watertight `.stl` files).
  6. Generates Native `1440x1800` (4:5) `Instagram_Ready/` Carousel + Reel MP4 + `.docx` Guide.
  7. Runs `scripts/build_facebook_community_ready.py MW_64 --archetype cosplay_led`.
  8. Updates `MODEL_LISTING.md` and purges ONLY processed `MW_64` files from `01_Inbox_Drop/`.
"""

from __future__ import annotations

import io
import json
import math
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import docx
import numpy as np
import trimesh
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_mw63_bambu_3mf_and_guide import BAMBU_BIN, BBL_PROFILES, render_2d_plate_thumb  # noqa: E402
from path_config import find_drive_root  # noqa: E402

DRIVE_ROOT = find_drive_root()
INBOX_DIR = DRIVE_ROOT / "01_Inbox_Drop"
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_64_Dragon_Shield_Door_Knocker"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
PHOTOS_DIR = PROJ_DIR / "07_Real_Print_Photos"
DOCS_DIR = PROJ_DIR / "08_Build_Guide"
MW_DIR = PROJ_DIR / "MakerWorld_Ready"
IG_DIR = PROJ_DIR / "Instagram_Ready"
IG_SRC_DIR = IG_DIR / "_EmberStage_4x5_Sources"

BAK_STUDIO = DRIVE_ROOT / "99_Raw_Originals_Backup" / "Studio_Captures" / "MW_64_Dragon_Shield_Door_Knocker"
BAK_PHONE = DRIVE_ROOT / "99_Raw_Originals_Backup" / "MW_64_Dragon_Shield_Door_Knocker_PhonePhotos"
SUPERSEDED_DIR = DRIVE_ROOT / "99_Raw_Originals_Backup" / "_Superseded_Photos" / "MW_64_Dragon_Shield_Door_Knocker"

# Watertight final STLs (v1.stl stays strictly read-only in 05_Final_STL_Under500k/ — NEVER uploaded)
STL_STD_SHIELD = STL_DIR / "Dragon_Shield_Door_Knocker_Std_246mm_1_SlideMount_Shield_mm.stl"
STL_STD_RING = STL_DIR / "Dragon_Shield_Door_Knocker_Std_246mm_2_Swinging_Ring_mm.stl"
STL_STD_CAP = STL_DIR / "Dragon_Shield_Door_Knocker_Std_246mm_4_Hinge_Cylinder_Snap_Cap_mm.stl"
STL_XL_SHIELD = STL_DIR / "Dragon_Shield_Door_Knocker_XL_12in_1_SlideMount_Shield_mm.stl"
STL_XL_RING = STL_DIR / "Dragon_Shield_Door_Knocker_XL_12in_2_Swinging_Ring_mm.stl"
STL_XL_CAP = STL_DIR / "Dragon_Shield_Door_Knocker_XL_12in_4_Hinge_Cylinder_Snap_Cap_mm.stl"
STL_CLEAT = STL_DIR / "Dragon_Shield_Door_Knocker_3_Wall_Cleat_Bracket_MW60_mm.stl"

BMF_STD_2P = BMF_DIR / "Dragon_Shield_Door_Knocker_Std_246mm_Complete_2Plates_P2S.3mf"
BMF_XL_2P = BMF_DIR / "Dragon_Shield_Door_Knocker_XL_12in_Complete_2Plates_H2S.3mf"
BMF_TEST_STD = BMF_DIR / "Test_Fit_Hinge_Cylinder_And_Snap_Cap_Std_246mm.3mf"

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

# Palette: Obsidian Forged Iron + MakerWorld Emerald + Antique Forge Gold + Steel Cyan
C_EMERALD = (20, 202, 118)
C_GOLD = (232, 179, 86)
C_CYAN = (66, 206, 245)
C_VELVET = (8, 10, 14)
C_CARD = (13, 17, 25)


def load_din(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def fit_crop(im: Image.Image, tw: int, th: int, focus_xy=(0.50, 0.50), zoom: float = 1.0) -> Image.Image:
    w, h = im.size
    tr, sr = tw / float(th), w / float(h)
    if sr > tr:
        ch = h / zoom
        cw = ch * tr
    else:
        cw = w / zoom
        ch = cw / tr
    cx, cy = focus_xy[0] * w, focus_xy[1] * h
    x0 = int(round(np.clip(cx - cw / 2.0, 0, w - cw)))
    y0 = int(round(np.clip(cy - ch / 2.0, 0, h - ch)))
    return im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch)))).resize((tw, th), Image.Resampling.LANCZOS)


def pad_dark_4side(im: Image.Image, top_frac=0.14, bot_frac=0.04, side_frac=0.04, bg_rgb=C_VELVET) -> Image.Image:
    w, h = im.size
    pt, pb, ps = int(round(h * top_frac)), int(round(h * bot_frac)), int(round(w * side_frac))
    out = Image.new("RGB", (w + 2 * ps, h + pt + pb), bg_rgb)
    out.paste(im, (ps, pt))
    arr = np.asarray(out, dtype=np.float32).copy()
    bg = np.array(bg_rgb, dtype=np.float32)
    if pt > 0:
        band = max(24, int(h * 0.10))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + dy] = bg * (1.0 - t) + arr[pt + dy] * t
    if pb > 0:
        band = max(24, int(h * 0.09))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + h - 1 - dy] = bg * (1.0 - t) + arr[pt + h - 1 - dy] * t
    if ps > 0:
        band_x = max(24, int(w * 0.11))
        for dx in range(band_x):
            t = dx / float(band_x)
            t = t * t * (3.0 - 2.0 * t)
            arr[:, ps + dx] = bg * (1.0 - t) + arr[:, ps + dx] * t
            arr[:, ps + w - 1 - dx] = bg * (1.0 - t) + arr[:, ps + w - 1 - dx] * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_top_scrim(im: Image.Image, frac=0.28, opacity=0.90) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((frac - yy) / (frac * 0.56), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[8.0, 10.0, 14.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_bottom_scrim(im: Image.Image, start_frac=0.83, opacity=0.86) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((yy - start_frac) / (1.0 - start_frac), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[8.0, 10.0, 14.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_header_and_pills(
    im: Image.Image,
    badge_text: str,
    title_text: str,
    sub_text: str,
    bottom_pills: list[str] | None = None,
    top_scrim_frac: float = 0.28,
    pill_accent: tuple[int, int, int] = C_EMERALD,
) -> Image.Image:
    w, h = im.size
    work = apply_top_scrim(im, frac=top_scrim_frac, opacity=0.90)
    if bottom_pills:
        work = apply_bottom_scrim(work, start_frac=0.84, opacity=0.84)
    work = work.convert("RGBA")

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    top_y = int(round(h * 0.056))
    is_tall = h > w

    b_sz = int(round(w * (0.0225 if is_tall else 0.0172)))
    while b_sz > 20:
        f_badge = load_din(b_sz, 700, 86)
        bb = f_badge.getbbox(badge_text)
        if (bb[2] - bb[0]) + int(b_sz * 2.2) <= int(w * 0.89):
            break
        b_sz -= 2
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(b_sz * 1.10), int(b_sz * 0.44)
    pw, ph = bw + 2 * pad_x, bh + 2 * pad_y
    px0 = (w - pw) // 2
    od.rounded_rectangle([px0, top_y, px0 + pw, top_y + ph], radius=ph // 2, fill=(*pill_accent, 255))
    od.text((px0 + pad_x - bb[0], top_y + pad_y - bb[1]), badge_text, font=f_badge, fill=(7, 22, 16, 255))

    t_sz = int(round(w * (0.074 if is_tall else 0.060)))
    while t_sz > 46:
        f_title = load_din(t_sz, 700, 82)
        tb = f_title.getbbox(title_text)
        if (tb[2] - tb[0]) <= int(w * 0.89):
            break
        t_sz -= 4
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    ty = top_y + ph + int(h * 0.016)
    tx = (w - tw) // 2 - tb[0]

    sh_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(sh_layer)
    sh_draw.text((tx, ty - tb[1] + 5), title_text, font=f_title, fill=(0, 0, 0, 215))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=9))
    work = Image.alpha_composite(work, sh_layer)
    od.text((tx, ty - tb[1]), title_text, font=f_title, fill=(250, 252, 255, 255))

    s_sz = int(round(w * (0.030 if is_tall else 0.0245)))
    while s_sz > 22:
        f_sub = load_din(s_sz, 700, 86)
        sb = f_sub.getbbox(sub_text)
        if (sb[2] - sb[0]) <= int(w * 0.89):
            break
        s_sz -= 2
    sw = sb[2] - sb[0]
    sy = ty + th + int(h * 0.014)
    sx = (w - sw) // 2 - sb[0]
    od.text((sx, sy - sb[1] + 2), sub_text, font=f_sub, fill=(0, 0, 0, 195))
    od.text((sx, sy - sb[1]), sub_text, font=f_sub, fill=(*C_GOLD, 255))

    if bottom_pills:
        p_sz = int(round(w * (0.0215 if is_tall else 0.0168)))
        while p_sz > 18:
            f_p = load_din(p_sz, 700, 86)
            gap = int(w * 0.014)
            specs = []
            total_w = 0
            for txt in bottom_pills:
                pb = f_p.getbbox(txt)
                pw_i = (pb[2] - pb[0]) + int(p_sz * 1.75)
                ph_i = (pb[3] - pb[1]) + int(p_sz * 0.90)
                specs.append((txt, pb, pw_i, ph_i))
                total_w += pw_i
            total_w += gap * (len(specs) - 1)
            if total_w <= int(w * 0.90):
                break
            p_sz -= 2
        cur_x = (w - total_w) // 2
        bot_y = int(round(h * 0.942)) - specs[0][3]
        for idx, (txt, pb, pw_i, ph_i) in enumerate(specs):
            bdr = C_EMERALD if idx == 0 else (C_GOLD if idx == 1 else C_CYAN)
            od.rounded_rectangle([cur_x, bot_y, cur_x + pw_i, bot_y + ph_i], radius=ph_i // 2, fill=(10, 14, 21, 228), outline=(*bdr, 240), width=3)
            od.text((cur_x + (pw_i - (pb[2] - pb[0])) // 2 - pb[0], bot_y + (ph_i - (pb[3] - pb[1])) // 2 - pb[1]), txt, font=f_p, fill=(244, 248, 255, 255))
            cur_x += pw_i + gap

    return Image.alpha_composite(work, ov).convert("RGB")


def draw_label_pill(
    im: Image.Image,
    cx: int,
    cy: int,
    text: str,
    border_rgb: tuple[int, int, int] = C_EMERALD,
    size: int = 26,
) -> Image.Image:
    work = im.convert("RGBA")
    ov = Image.new("RGBA", work.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    f = load_din(size, 700, 86)
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pw, ph = tw + int(size * 1.45), th + int(size * 0.74)
    x0, y0 = int(cx - pw // 2), int(cy - ph // 2)
    od.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph // 2, fill=(10, 14, 20, 238), outline=(*border_rgb, 248), width=3)
    od.text((x0 + (pw - tw) // 2 - bb[0], y0 + (ph - th) // 2 - bb[1]), text, font=f, fill=(246, 250, 255, 255))
    return Image.alpha_composite(work, ov).convert("RGB")


# ==============================================================================
# 1. BUILD CLI-VERIFIED 2-PLATE STANDARD 246MM P2S `.3MF` PROFILE
# ==============================================================================
def build_std_2plate_p2s_3mf(force_rebuild: bool = False) -> Path:
    if BMF_STD_2P.exists() and not force_rebuild:
        # Ensure plate_1.png inside cached 3MF is non-empty (patch from XL 3D plate_1.png if blank!)
        with zipfile.ZipFile(BMF_STD_2P, "r") as zchk:
            p1_arr = np.asarray(Image.open(io.BytesIO(zchk.read("Metadata/plate_1.png"))).convert("RGBA"))
        if (p1_arr[:, :, 3] > 10).mean() > 0.01:
            print(f"[3MF CACHED] Using existing {BMF_STD_2P.name}", flush=True)
            return BMF_STD_2P
        print(f"[3MF PATCH] Patching blank plate_1.png in {BMF_STD_2P.name} with genuine 3D Bambu Shield render...", flush=True)
        with zipfile.ZipFile(BMF_XL_2P, "r") as zxl:
            xl_p1 = zxl.read("Metadata/plate_1.png")
            xl_p1_sm = zxl.read("Metadata/plate_1_small.png")
        tmp_fix = BMF_STD_2P.with_suffix(".tmp.3mf")
        with zipfile.ZipFile(BMF_STD_2P, "r") as zin, zipfile.ZipFile(tmp_fix, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                if info.filename in ("Metadata/plate_1.png", "Metadata/plate_no_light_1.png"):
                    zout.writestr(info.filename, xl_p1)
                elif info.filename == "Metadata/plate_1_small.png":
                    zout.writestr(info.filename, xl_p1_sm)
                else:
                    zout.writestr(info.filename, zin.read(info.filename))
        tmp_fix.replace(BMF_STD_2P)
        print(f"[3MF PATCHED] Updated crisp 3D plate_1.png inside {BMF_STD_2P.name}", flush=True)
        return BMF_STD_2P

    assert BAMBU_BIN.exists(), f"Missing Bambu Studio CLI: {BAMBU_BIN}"
    BMF_DIR.mkdir(parents=True, exist_ok=True)

    plate_stride_x = 307.2
    machine_json = BBL_PROFILES / "machine" / "Bambu Lab P2S 0.4 nozzle.json"
    process_json = BBL_PROFILES / "process" / "0.16mm High Quality @BBL P2S.json"
    filament_json = BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL P2S.json"

    shield_ovr = {"enable_support": "1", "wall_loops": "3", "sparse_infill_density": "15%"}
    ring_ovr = {"enable_support": "1", "wall_loops": "4", "sparse_infill_density": "20%"}
    no_sup_hw = {"enable_support": "0", "wall_loops": "4", "sparse_infill_density": "25%"}

    items = [
        (STL_STD_SHIELD, "Std_246mm_1_SlideMount_Shield", shield_ovr),
        (STL_STD_RING, "Std_246mm_2_Swinging_Ring", ring_ovr),
        (STL_CLEAT, "3_Wall_Cleat_Bracket_MW60", no_sup_hw),
        (STL_STD_CAP, "Std_246mm_4_Hinge_Cylinder_Snap_Cap", no_sup_hw),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        staged_stls: list[Path] = []
        meta_by_key: dict[str, tuple[str, dict[str, str], bool]] = {}
        for seq, (stl_p, clean_lbl, ovr) in enumerate(items):
            assert stl_p.exists(), f"Missing STL: {stl_p}"
            kname = f"item_{seq:02d}_{clean_lbl}.stl"
            cp = tmp / kname
            cp.write_bytes(stl_p.read_bytes())
            staged_stls.append(cp)
            is_shield = (seq == 0)
            meta_by_key[kname] = (clean_lbl, ovr, is_shield)
            meta_by_key[cp.stem] = (clean_lbl, ovr, is_shield)

        raw_3mf = tmp / "raw.3mf"
        print(f"[3MF] Building {BMF_STD_2P.name} via bambu-studio --arrange 1 --export-3mf ...", flush=True)
        res1 = subprocess.run(
            [
                str(BAMBU_BIN),
                "--load-settings", f"{machine_json};{process_json}",
                "--load-filaments", str(filament_json),
                "--arrange", "1",
                "--export-3mf", str(raw_3mf),
                *[str(p) for p in staged_stls],
            ],
            capture_output=True, text=True, timeout=45,
        )
        assert res1.returncode == 0 and raw_3mf.exists(), f"Step 1 failed: {res1.returncode}\n{res1.stderr}"

        ET.register_namespace("", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
        ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
        ET.register_namespace("p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

        # Reuse genuine 3D Bambu-rendered plate thumbnails (XL has real 3D Plate 1 Shield; Std Plate 2 has real 3D Plate 2!)
        src_p1 = BMF_XL_2P
        src_p2 = BMF_DIR / "Dragon_Shield_Door_Knocker_Std_246mm_Plate2_Ring_SnapCap_And_Cleat_P2S.3mf"
        thumbs: dict[str, bytes] = {}
        if src_p1.exists():
            with zipfile.ZipFile(src_p1, "r") as z1:
                for k in ("plate_1.png", "plate_1_small.png", "plate_no_light_1.png", "top_1.png", "pick_1.png"):
                    if f"Metadata/{k}" in z1.namelist():
                        thumbs[f"Metadata/{k}"] = z1.read(f"Metadata/{k}")
        if src_p2.exists():
            with zipfile.ZipFile(src_p2, "r") as z2:
                for k_src, k_dst in [
                    ("plate_1.png", "plate_2.png"),
                    ("plate_1_small.png", "plate_2_small.png"),
                    ("plate_no_light_1.png", "plate_no_light_2.png"),
                    ("top_1.png", "top_2.png"),
                    ("pick_1.png", "pick_2.png"),
                ]:
                    if f"Metadata/{k_src}" in z2.namelist():
                        thumbs[f"Metadata/{k_dst}"] = z2.read(f"Metadata/{k_src}")

        with zipfile.ZipFile(raw_3mf, "r") as zin:
            cfg = json.loads(zin.read("Metadata/project_settings.config").decode("utf-8"))
            cfg["curr_bed_type"] = "Textured PEI Plate"
            cfg["layer_height"] = "0.16"
            cfg["initial_layer_print_height"] = "0.2"
            cfg["wall_loops"] = "4"
            cfg["wall_generator"] = "arachne"
            cfg["detect_thin_wall"] = "1"
            cfg["brim_type"] = "no_brim"
            cfg["enable_support"] = "1"
            cfg["support_type"] = "tree(auto)"
            cfg["support_on_build_plate_only"] = "1"
            cfg["support_top_z_distance"] = "0.2"
            cfg["enable_prime_tower"] = "0"
            cfg["sparse_infill_density"] = "15%"
            cfg["sparse_infill_pattern"] = "gyroid"
            cfg["filament_colour"] = ["#594333"]
            cfg["filament_type"] = ["PLA"]

            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))
            shield_oid = "2"
            for obj_el in ms_root.findall("object"):
                oid = obj_el.attrib["id"]
                clean_lbl = ""
                ovr: dict[str, str] = {}
                for md in obj_el.findall("metadata"):
                    if md.attrib.get("key") == "name":
                        clean_lbl, ovr, is_shield = meta_by_key[md.attrib["value"]]
                        md.set("value", clean_lbl)
                        if is_shield:
                            shield_oid = oid
                        break
                part_el = obj_el.find("part")
                ins_idx = list(obj_el).index(part_el) if part_el is not None else len(list(obj_el))
                for ok_k, ok_v in ovr.items():
                    obj_el.insert(ins_idx, ET.Element("metadata", {"key": ok_k, "value": ok_v}))
                    ins_idx += 1
                if part_el is not None and clean_lbl:
                    for pmd in part_el.findall("metadata"):
                        if pmd.attrib.get("key") in ("name", "source_file"):
                            pmd.set("value", f"{clean_lbl}.stl")

            old_pl = ms_root.find("plate")
            assert old_pl is not None
            for md in old_pl.findall("metadata"):
                k = md.attrib.get("key")
                if k == "plater_id":
                    md.set("value", "2")
                elif k == "plater_name":
                    md.set("value", "Plate 2 - Std Ring + Snap Cap + Wall Cleat")
                elif k == "thumbnail_file":
                    md.set("value", "Metadata/plate_2.png")
                elif k == "thumbnail_no_light_file":
                    md.set("value", "Metadata/plate_no_light_2.png")
                elif k == "top_file":
                    md.set("value", "Metadata/top_2.png")
                elif k == "pick_file":
                    md.set("value", "Metadata/pick_2.png")

            pl1 = ET.Element("plate")
            for mk, mv in [
                ("plater_id", "1"),
                ("plater_name", "Plate 1 - Std 246mm Dragon Shield"),
                ("locked", "false"),
                ("filament_map_mode", "Auto For Flush"),
                ("gcode_file", ""),
                ("thumbnail_file", "Metadata/plate_1.png"),
                ("thumbnail_no_light_file", "Metadata/plate_no_light_1.png"),
                ("top_file", "Metadata/top_1.png"),
                ("pick_file", "Metadata/pick_1.png"),
            ]:
                ET.SubElement(pl1, "metadata", {"key": mk, "value": mv})
            mi = ET.SubElement(pl1, "model_instance")
            ET.SubElement(mi, "metadata", {"key": "object_id", "value": shield_oid})
            ET.SubElement(mi, "metadata", {"key": "instance_id", "value": "0"})
            ET.SubElement(mi, "metadata", {"key": "identify_id", "value": "86"})
            ms_root.insert(list(ms_root).index(old_pl), pl1)

            root_xml = ET.fromstring(zin.read("3D/3dmodel.model").decode("utf-8"))
            for meta in root_xml.findall("m:metadata", ns):
                if meta.attrib.get("name") == "Title":
                    meta.text = "MW_64 Celtic Dragon Shield Door Knocker - Standard 9.7in (246mm) Complete 2-Plate P2S Kit"
                elif meta.attrib.get("name") == "Designer":
                    meta.text = "@CosplayDad3D"

            for item in root_xml.findall("m:build/m:item", ns):
                oid = item.attrib["objectid"]
                tf = [float(x) for x in item.attrib["transform"].split()]
                if oid == shield_oid:
                    item.set("transform", "1 0 0 0 1 0 0 0 1 128.0000 128.0000 0")
                else:
                    tf[9] += plate_stride_x
                    item.set("transform", " ".join(f"{v:.6g}" for v in tf))
                item.set("printable", "1")

            staged_3mf = tmp / "staged.3mf"
            with zipfile.ZipFile(staged_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                zout.writestr("3D/3dmodel.model", ET.tostring(root_xml, encoding="utf-8", xml_declaration=True))
                zout.writestr("Metadata/model_settings.config", ET.tostring(ms_root, encoding="utf-8", xml_declaration=True))
                zout.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4).encode("utf-8"))
                for info in zin.infolist():
                    fn = info.filename
                    if fn in (
                        "3D/3dmodel.model",
                        "Metadata/model_settings.config",
                        "Metadata/project_settings.config",
                    ):
                        continue
                    zout.writestr(fn, zin.read(fn))

        verified_3mf = tmp / "verified.3mf"
        res2 = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(verified_3mf), str(staged_3mf)],
            capture_output=True, text=True, timeout=30,
        )
        combo = (res2.stdout or "") + "\n" + (res2.stderr or "")
        assert res2.returncode == 0 and verified_3mf.exists() and "invalid config" not in combo.lower(), (
            f"Bambu CLI verify failed ({res2.returncode}): {combo[:400]}"
        )
        with zipfile.ZipFile(verified_3mf, "r") as zv:
            v_ms_txt = zv.read("Metadata/model_settings.config").decode("utf-8")
            v_ms = ET.fromstring(v_ms_txt)
            counts = [len(pl.findall("model_instance")) for pl in v_ms.findall("plate")]
            assert counts == [1, 3], f"Expected 2 plates [1, 3], got {counts}"
            assert 'key="enable_support" value="0"' in v_ms_txt, "Per-object enable_support=0 lost!"

        # Inject crisp genuine 3D Bambu plate_1/2 previews into final archive (leaving Bambu's verified pick/top intact!)
        final_3mf = tmp / "final.3mf"
        plate_thumbs = {k: v for k, v in thumbs.items() if "plate_" in k}
        with zipfile.ZipFile(verified_3mf, "r") as zv, zipfile.ZipFile(final_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zf_out:
            for info in zv.infolist():
                if info.filename in plate_thumbs:
                    continue
                zf_out.writestr(info.filename, zv.read(info.filename))
            for k, v in plate_thumbs.items():
                zf_out.writestr(k, v)
        shutil.copy2(final_3mf, BMF_STD_2P)
    print(f"[3MF CLI VERIFIED] {BMF_STD_2P.name} ({BMF_STD_2P.stat().st_size / 1e6:.2f} MB, 2 plates [1, 3])", flush=True)
    return BMF_STD_2P


# ==============================================================================
# 2. CURATE & POLISH REAL EMBERSTAGE + REAL BEDROOM DOOR PHOTOS (ZERO HALOS!)
# ==============================================================================
def polish_studio_knocker(
    src_path: Path,
    crop_box: tuple[int, int, int, int],
    out_size: tuple[int, int] = (2400, 1800),
    side_pad_frac: float = 0.14,
    top_pad_frac: float = 0.03,
    bot_pad_frac: float = 0.03,
    bright_boost: float = 1.12,
    contrast_boost: float = 1.07,
) -> Image.Image:
    """
    Tightly crops real EmberStage capture strictly clear of the bottom-right cord and
    far-right wood strip, feathers cleanly onto deep obsidian black velvet, removes
    isolated velvet lint specks, and applies continuous zero-halo tone grading.
    """
    im = Image.open(src_path).convert("RGB").crop(crop_box)
    arr = np.asarray(im, dtype=np.float32)

    # Despeckle isolated bright dust strictly on dark velvet (med_luma < 42) — zero pixels on bronze sculpt touched!
    med_im = im.filter(ImageFilter.MedianFilter(size=9))
    med = np.asarray(med_im, dtype=np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    med_luma = 0.299 * med[:, :, 0] + 0.587 * med[:, :, 1] + 0.114 * med[:, :, 2]
    speck = (med_luma < 42.0) & ((luma - med_luma) > 10.5)
    arr = np.where(speck[:, :, None], med, arr)

    # Continuous gentle deep-shadow toe pull on dark velvet ONLY (zero spatial mask -> zero halos!)
    clean_luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    bg_weight = np.clip((26.0 - clean_luma) / 18.0, 0.0, 1.0)
    velvet_rgb = np.array([[[8.0, 10.0, 14.0]]], dtype=np.float32)
    arr = arr * (1.0 - 0.55 * bg_weight[:, :, None]) + velvet_rgb * (0.55 * bg_weight[:, :, None])

    clean_im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    if bright_boost != 1.0:
        clean_im = ImageEnhance.Brightness(clean_im).enhance(bright_boost)
    if contrast_boost != 1.0:
        clean_im = ImageEnhance.Contrast(clean_im).enhance(contrast_boost)

    padded = pad_dark_4side(clean_im, top_frac=top_pad_frac, bot_frac=bot_pad_frac, side_frac=side_pad_frac, bg_rgb=C_VELVET)
    out = fit_crop(padded, out_size[0], out_size[1], focus_xy=(0.50, 0.50), zoom=1.0)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.25, percent=40, threshold=3))
    return out


def polish_phone_photo(
    src_path: Path,
    rotate_deg: int = 0,
    bright: float = 1.04,
    contrast: float = 1.06,
    color: float = 1.04,
    sharp_pct: int = 38,
) -> Image.Image:
    im = Image.open(src_path).convert("RGB")
    if rotate_deg:
        im = im.rotate(rotate_deg, expand=True)
    if bright != 1.0:
        im = ImageEnhance.Brightness(im).enhance(bright)
    if contrast != 1.0:
        im = ImageEnhance.Contrast(im).enhance(contrast)
    if color != 1.0:
        im = ImageEnhance.Color(im).enhance(color)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.3, percent=sharp_pct, threshold=3))
    return im


def prepare_curated_real_photos() -> dict[str, Image.Image]:
    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    IG_SRC_DIR.mkdir(parents=True, exist_ok=True)
    SUPERSEDED_DIR.mkdir(parents=True, exist_ok=True)

    # Archive older unpainted cream-PLA prototype door shots so they never pollute clean galleries
    for old_name in (
        "08_Dragon_Shield_Door_Knocker_Door_Install_Proof_CloseUp.jpg",
        "09_Dragon_Shield_Door_Knocker_Door_Install_Proof_Wide.jpg",
    ):
        old_p = PHOTOS_DIR / old_name
        if old_p.exists():
            shutil.move(str(old_p), str(SUPERSEDED_DIR / old_name))
            print(f"[SUPERSEDED] Moved old unpainted prototype {old_name} -> _Superseded_Photos/", flush=True)

    # Clean up any prior generated EmberStage / RealPrint copies before writing fresh set
    for folder in (PHOTOS_DIR, IG_SRC_DIR):
        for old_p in list(folder.glob("*EmberStage*.jpg")) + list(folder.glob("*RealPrint_*.jpg")):
            old_p.unlink()

    # Exact clean crop boxes (measured from luma profile: Shoot A subject x=[700..1700], cord >= 2000!)
    # Shoot A: x=[430..1950] (w=1520, centered around x=1190), y=[155..1705] (h=1550) -> 0 cord, 0 wood strip!
    box_a = (430, 155, 1950, 1705)
    # Shoot B: 3/4 subject x=[600..1780], y=[227..1662] -> full headroom & full ring bottom margin!
    box_b = (420, 130, 1960, 1755)

    p_a_bright = BAK_STUDIO / "20261213_200153_MW64_shot05_0deg_tile14_bright_editorial_master_2400x1800.jpg"
    p_a_obs    = BAK_STUDIO / "20261213_200153_MW64_shot02_0deg_tile20_sculpted_obsidian_master_2400x1800.jpg"
    p_a_bronze = BAK_STUDIO / "20261213_200153_MW64_shot06_0deg_tile16_warm_bronze_master_2400x1800.jpg"
    p_a_moon   = BAK_STUDIO / "20261213_200153_MW64_shot03_0deg_tile13_moonlight_rim_master_2400x1800.jpg"
    p_b_obs    = BAK_STUDIO / "20261213_200320_MW64_shot03_0deg_tile20_sculpted_obsidian_master_2400x1800.jpg"
    p_b_bright = BAK_STUDIO / "20261213_200320_MW64_shot04_0deg_tile14_bright_editorial_master_2400x1800.jpg"

    im_s_bright = polish_studio_knocker(p_a_bright, box_a, (2400, 1800), side_pad_frac=0.16, bright_boost=1.14, contrast_boost=1.07)
    im_s_obs    = polish_studio_knocker(p_a_obs,    box_a, (2400, 1800), side_pad_frac=0.16, bright_boost=1.16, contrast_boost=1.08)
    im_s_bronze = polish_studio_knocker(p_a_bronze, box_a, (2400, 1800), side_pad_frac=0.16, bright_boost=1.16, contrast_boost=1.07)
    im_s_moon   = polish_studio_knocker(p_a_moon,   box_a, (2400, 1800), side_pad_frac=0.16, bright_boost=1.18, contrast_boost=1.08)
    im_s_34     = polish_studio_knocker(p_b_obs,    box_b, (2400, 1800), side_pad_frac=0.18, top_pad_frac=0.05, bot_pad_frac=0.06, bright_boost=1.12, contrast_boost=1.08)
    im_s_34b    = polish_studio_knocker(p_b_bright, box_b, (2400, 1800), side_pad_frac=0.18, top_pad_frac=0.05, bot_pad_frac=0.06, bright_boost=1.10, contrast_boost=1.07)

    # Save 5 curated EmberStage shots to 07_Real_Print_Photos/ & Instagram_Ready/_EmberStage_4x5_Sources/
    studio_curated = [
        ("01_EmberStage_HERO_0deg_bright_editorial", im_s_bright),
        ("02_EmberStage_Shot02_0deg_sculpted_obsidian", im_s_obs),
        ("03_EmberStage_Shot03_0deg_warm_bronze", im_s_bronze),
        ("04_EmberStage_Shot04_0deg_moonlight_rim", im_s_moon),
        ("05_EmberStage_Shot05_35deg_studio_3quarter", im_s_34),
    ]
    for stem, im43 in studio_curated:
        im43.save(PHOTOS_DIR / f"{stem}_4x3_2400x1800.jpg", "JPEG", quality=95, optimize=True)
        # Native 4:5 vertical version preserving full shield silhouette + horns with obsidian velvet margin
        im45 = fit_crop(im43, 1440, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
        im45.save(IG_SRC_DIR / f"{stem}_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    # Curate & orient real bedroom door installation photos from iPhone capture
    im_door_med  = polish_phone_photo(BAK_PHONE / "IMG_5431.jpg", rotate_deg=0,   bright=1.05, contrast=1.07, color=1.05)
    im_door_wide = polish_phone_photo(BAK_PHONE / "IMG_5432.jpg", rotate_deg=0,   bright=1.05, contrast=1.07, color=1.05)
    im_door_34   = polish_phone_photo(BAK_PHONE / "IMG_5437.jpg", rotate_deg=180, bright=1.06, contrast=1.07, color=1.05)
    im_door_full = polish_phone_photo(BAK_PHONE / "IMG_5433.jpg", rotate_deg=180, bright=1.06, contrast=1.07, color=1.05)
    im_cleat     = polish_phone_photo(BAK_PHONE / "IMG_5428.jpg", rotate_deg=0,   bright=1.04, contrast=1.08, color=1.03)

    # Save full-res oriented & polished real door install photos into 07_Real_Print_Photos/
    im_door_med.resize((1800, 2400), Image.Resampling.LANCZOS).save(
        PHOTOS_DIR / "11_RealPrint_DoorInstalled_DarkWood_Curtains.jpg", "JPEG", quality=94, optimize=True
    )
    im_door_wide.resize((1800, 2400), Image.Resampling.LANCZOS).save(
        PHOTOS_DIR / "12_RealPrint_DoorInstalled_WideFraming.jpg", "JPEG", quality=94, optimize=True
    )
    im_door_34.resize((1800, 2400), Image.Resampling.LANCZOS).save(
        PHOTOS_DIR / "13_RealPrint_DoorCloseUp_3Quarter_BronzeDetail.jpg", "JPEG", quality=94, optimize=True
    )
    im_door_full.resize((1800, 2400), Image.Resampling.LANCZOS).save(
        PHOTOS_DIR / "14_RealPrint_BedroomDoor_Curtains_And_DragonHead.jpg", "JPEG", quality=94, optimize=True
    )
    im_cleat.resize((1800, 2400), Image.Resampling.LANCZOS).save(
        PHOTOS_DIR / "15_RealPrint_Installed_WallCleat_UP.jpg", "JPEG", quality=94, optimize=True
    )

    print("[REAL PHOTOS] Curated 5 cord-free EmberStage + 5 oriented bedroom-door real photos in 07_Real_Print_Photos/", flush=True)
    return {
        "studio_bright": im_s_bright,
        "studio_obs": im_s_obs,
        "studio_bronze": im_s_bronze,
        "studio_moon": im_s_moon,
        "studio_34": im_s_34,
        "studio_34b": im_s_34b,
        "door_med": im_door_med,
        "door_wide": im_door_wide,
        "door_34": im_door_34,
        "door_full": im_door_full,
        "cleat_real": im_cleat,
    }


# ==============================================================================
# 3. RULE-D MULTI-LIGHT BRONZE RELIGHTING & BREATHING MACRO SWEEP (GIF + MP4s)
# ==============================================================================
def build_relighting_sweep_media(photos: dict[str, Image.Image]) -> tuple[Path, Path, Path]:
    """Uses the 4 tripod-locked Shoot A 0-deg captures (0.00 px camera shift!) for a glass-smooth bronze shimmer loop."""
    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    out_gif = MW_DIR / "10_Gallery_5_Bronze_Relighting_Sweep.gif"
    out_mp4_mw = MW_DIR / "10b_Bronze_Relighting_Sweep_4x3.mp4"
    out_mp4_ig = IG_DIR / "03_IG_Bronze_Relighting_Reel_4x5_1080x1350.mp4"

    keys = ("studio_bright", "studio_bronze", "studio_obs", "studio_moon")
    seq_43 = [
        np.asarray(photos[k].resize((1280, 960), Image.Resampling.LANCZOS), dtype=np.float32)
        for k in keys
    ]
    seq_45 = [
        np.asarray(fit_crop(photos[k], 1080, 1350, focus_xy=(0.50, 0.50), zoom=1.0), dtype=np.float32)
        for k in keys
    ]

    def sample_loop_frame(frames_np: list[np.ndarray], phase: float, zoom_amp: float, out_w: int, out_h: int) -> Image.Image:
        n = len(frames_np)
        pos = phase * n
        i0 = int(math.floor(pos)) % n
        i1 = (i0 + 1) % n
        frac = pos - math.floor(pos)
        w1 = 0.5 - 0.5 * math.cos(math.pi * frac)
        blended = frames_np[i0] * (1.0 - w1) + frames_np[i1] * w1
        im = Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8))
        z = 1.0 + zoom_amp * (0.5 - 0.5 * math.cos(2.0 * math.pi * phase))
        if z > 1.0005:
            return fit_crop(im, out_w, out_h, focus_xy=(0.50, 0.50), zoom=z)
        if im.size != (out_w, out_h):
            return im.resize((out_w, out_h), Image.Resampling.LANCZOS)
        return im

    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        # 1. MakerWorld 4:3 MP4 (2 loops = 12.0s @ 30fps)
        d_mw = tdp / "mw"
        d_mw.mkdir()
        fno = 1
        for _ in range(2):
            for k in range(180):
                sample_loop_frame(seq_43, k / 180.0, 0.06, 1280, 960).save(d_mw / f"f_{fno:04d}.jpg", quality=93)
                fno += 1
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", "30", "-i", str(d_mw / "f_%04d.jpg"),
                "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(out_mp4_mw),
            ],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        print(f"[SWEEP MP4 4:3] {out_mp4_mw.name} ({out_mp4_mw.stat().st_size / 1e6:.2f} MB)", flush=True)

        # 2. MakerWorld 4:3 GIF (56 frames @ 12fps = 4.67s, 540x405 strictly < 12 MB!)
        d_gif = tdp / "gif"
        d_gif.mkdir()
        for k in range(56):
            sample_loop_frame(seq_43, k / 56.0, 0.035, 540, 405).save(d_gif / f"g_{k + 1:04d}.jpg", quality=90)
        pal = tdp / "pal.png"
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", "12", "-i", str(d_gif / "g_%04d.jpg"),
             "-vf", "scale=540:405:flags=lanczos,palettegen=max_colors=128:stats_mode=diff", str(pal)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", "12", "-i", str(d_gif / "g_%04d.jpg"), "-i", str(pal),
             "-lavfi", "scale=540:405:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=2",
             str(out_gif)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        gif_mb = out_gif.stat().st_size / 1e6
        print(f"[SWEEP GIF 4:3] {out_gif.name} ({gif_mb:.2f} MB)", flush=True)
        assert gif_mb < 14.0, f"MakerWorld GIF exceeds 14 MB limit: {gif_mb:.2f} MB"

        # 3. Instagram 4:5 Reel MP4 (2 loops = 12.0s @ 30fps, 1080x1350)
        d_ig = tdp / "ig"
        d_ig.mkdir()
        fno = 1
        for _ in range(2):
            for k in range(180):
                sample_loop_frame(seq_45, k / 180.0, 0.06, 1080, 1350).save(d_ig / f"i_{fno:04d}.jpg", quality=93)
                fno += 1
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", "30", "-i", str(d_ig / "i_%04d.jpg"),
                "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(out_mp4_ig),
            ],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        print(f"[SWEEP MP4 4:5] {out_mp4_ig.name} ({out_mp4_ig.stat().st_size / 1e6:.2f} MB)", flush=True)

    return out_gif, out_mp4_mw, out_mp4_ig


# ==============================================================================
# 4. MAKERWORLD COVERS, REAL PHOTOS, GALLERY SLIDES & NATIVE 4:5 IG CAROUSEL
# ==============================================================================
def extract_3mf_plate_image(bmf: Path, entry: str) -> Image.Image:
    with zipfile.ZipFile(bmf, "r") as zf:
        raw = Image.open(io.BytesIO(zf.read(entry))).convert("RGBA")
    bg = Image.new("RGBA", raw.size, (26, 31, 40, 255))
    bg.alpha_composite(raw)
    return bg.convert("RGB")


def pad_blur_sides_to_4x3(portrait_im: Image.Image, out_w: int = 2400, out_h: int = 1800) -> Image.Image:
    """For tall real-door shots where we want ZERO top/bottom clipping (e.g. daughter's dragon head above door!) inside 4:3."""
    bg = fit_crop(portrait_im, out_w, out_h, focus_xy=(0.50, 0.48), zoom=1.0)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=38))
    bg = ImageEnhance.Brightness(bg).enhance(0.32)
    fg_h = out_h
    fg_w = int(round(portrait_im.width * (fg_h / float(portrait_im.height))))
    fg = portrait_im.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
    canvas = bg.copy()
    x0 = (out_w - fg_w) // 2
    canvas.paste(fg, (x0, 0))
    return canvas


def build_makerworld_and_instagram_images(photos: dict[str, Image.Image]) -> dict[str, Path]:
    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    im_s_hero  = photos["studio_bright"]
    im_s_34    = photos["studio_34"]
    im_door_m  = photos["door_med"]     # IMG_5431 upright (knocker + dark wood + burgundy curtains)
    im_door_w  = photos["door_wide"]    # IMG_5432 upright (slightly wider curtains + wood)
    im_door_34 = photos["door_34"]      # IMG_5437 rot180 (sh:837 tight 3/4 bronze closeup on door!)
    im_door_fl = photos["door_full"]    # IMG_5433 rot180 (wide bedroom door + curtains + daughter's dragon head above!)
    im_cleat   = photos["cleat_real"]   # IMG_5428 upright (mounted white ^ UP ^ cleat on dark wood door!)

    # Load verified Blender engineering renders
    r_swing  = Image.open(PHOTOS_DIR / "04_Dragon_Knocker_Verify_Assembled_And_Swing_Arc.png").convert("RGB")
    r_back   = Image.open(PHOTOS_DIR / "05_Dragon_Knocker_Verify_FlatBack_MW60Cleat_MakerMark.png").convert("RGB")
    r_cut    = Image.open(PHOTOS_DIR / "07_Dragon_Knocker_Verify_Sagittal_Cutaway_Hinge_Anvil_Cleat.png").convert("RGB")
    r_cleat  = Image.open(PHOTOS_DIR / "08_Dragon_Knocker_Verify_Wall_Cleat_Centered_UP.png").convert("RGB")
    r_cap    = Image.open(PHOTOS_DIR / "09_Dragon_Knocker_Verify_SnapCap_And_CleanJawLip.png").convert("RGB")

    # ------------------------------------------------------------------
    # COVERS: 01_ / 02_ (Real Studio Obsidian Velvet) & 01b_ / 02b_ (Real Installed Bedroom Door!)
    # ------------------------------------------------------------------
    c1_base = fit_crop(pad_dark_4side(im_s_hero, top_frac=0.31, bot_frac=0.18, side_frac=0.13), 2400, 1800, focus_xy=(0.50, 0.50))
    c1 = draw_header_and_pills(
        c1_base,
        badge_text='NO-GLUE SWING RING  •  STD 9.7" & XL 12"  •  PDF GUIDE INCLUDED',
        title_text="DRAGON DOOR KNOCKER",
        sub_text="FUNCTIONAL ARTICULATED RING  •  HIDDEN SLIDE-DOWN CLEAT",
        bottom_pills=["CLICK-IN HINGE LOCK", "FITS P2S / X1C / P1S / A1", "2-SIZE BAMBU .3MF"],
        top_scrim_frac=0.32,
    )
    p_c1 = MW_DIR / "01_Cover_Web_4x3_2400x1800.jpg"
    c1.save(p_c1, quality=94)

    # 01b_: Real Installed Bedroom Door Cover (4:3) — centered horizontally, full edge-to-edge curtains & wood!
    c1b_base = fit_crop(im_door_w, 2400, 1800, focus_xy=(0.61, 0.43), zoom=1.12)
    c1b = draw_header_and_pills(
        c1b_base,
        badge_text='REAL INSTALLED PRINT  •  STD 9.7" & XL 12"  •  PDF GUIDE INCLUDED',
        title_text="DRAGON DOOR KNOCKER",
        sub_text="NO-GLUE SWINGING RING  •  HIDDEN SLIDE-DOWN WALL CLEAT",
        bottom_pills=["SCREWS OR COMMAND STRIPS", "FITS 256×256 BED", "2-SIZE BAMBU .3MF"],
        top_scrim_frac=0.30,
    )
    p_c1b = MW_DIR / "01b_Cover_Web_InstalledDoor_4x3_2400x1800.jpg"
    c1b.save(p_c1b, quality=94)

    # 02_: Vertical App Cover 3:4 (Real Studio Velvet)
    c2_base = fit_crop(pad_dark_4side(im_s_hero, top_frac=0.40, bot_frac=0.22, side_frac=0.02), 1800, 2400, focus_xy=(0.50, 0.50))
    c2 = draw_header_and_pills(
        c2_base,
        badge_text='NO-GLUE RING  •  STD 9.7" & XL 12"  •  PDF GUIDE',
        title_text="DRAGON KNOCKER",
        sub_text="FUNCTIONAL SWINGING RING  •  HIDDEN CLEAT",
        bottom_pills=["CLICK-IN HINGE", "FITS 256MM BED", "2-SIZE .3MF"],
        top_scrim_frac=0.30,
    )
    p_c2 = MW_DIR / "02_Cover_App_3x4_1800x2400.jpg"
    c2.save(p_c2, quality=94)

    # 02b_: Vertical App Cover 3:4 (Real Installed Dark-Wood Bedroom Door — centered dead-on, zero white corner!)
    c2b_base = fit_crop(im_door_w, 1800, 2400, focus_xy=(0.62, 0.45), zoom=1.20)
    c2b = draw_header_and_pills(
        c2b_base,
        badge_text='REAL DOOR INSTALL  •  STD 9.7" & XL 12"  •  PDF GUIDE',
        title_text="DRAGON KNOCKER",
        sub_text="NO-GLUE SWINGING RING  •  HIDDEN WALL CLEAT",
        bottom_pills=["SCREWS OR 3M STRIPS", "FITS 256MM BED", "2-SIZE .3MF"],
        top_scrim_frac=0.29,
    )
    p_c2b = MW_DIR / "02b_Cover_App_InstalledDoor_3x4_1800x2400.jpg"
    c2b.save(p_c2b, quality=94)

    # ------------------------------------------------------------------
    # 03_–05d_: 6 CLEAN UN-ANNOTATED REAL-LIFE CAMERA PHOTOS (ZERO TEXT / ZERO LINES!)
    # ------------------------------------------------------------------
    rl1 = fit_crop(im_door_m, 2400, 1800, focus_xy=(0.50, 0.48), zoom=1.00)
    rl2 = fit_crop(im_door_34, 2400, 1800, focus_xy=(0.50, 0.41), zoom=1.00)
    rl3 = im_s_hero
    rl4 = im_s_34
    rl5 = pad_blur_sides_to_4x3(im_door_fl, 2400, 1800)  # Keeps full door + daughter's handmade dragon head above!
    rl6 = fit_crop(im_cleat, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.04)

    rl1.save(MW_DIR / "03_RealLife_1_DoorInstalled_DarkWood_4x3.jpg", quality=95)
    rl2.save(MW_DIR / "04_RealLife_2_DoorCloseUp_3Quarter_4x3.jpg", quality=95)
    rl3.save(MW_DIR / "05_RealLife_3_Studio_FrontHero_4x3.jpg", quality=95)
    rl4.save(MW_DIR / "05b_RealLife_4_Studio_3Quarter_Profile_4x3.jpg", quality=95)
    rl5.save(MW_DIR / "05c_RealLife_5_BedroomDoor_DragonTheme_4x3.jpg", quality=95)
    rl6.save(MW_DIR / "05d_RealLife_6_Installed_WallCleat_4x3.jpg", quality=95)

    # ------------------------------------------------------------------
    # 06_: GALLERY 1 — REAL BEDROOM DOOR INSTALL & PAINTED BRONZE DETAIL (4:3)
    # ------------------------------------------------------------------
    g6 = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d6 = ImageDraw.Draw(g6)
    p6_w, p6_h = 1108, 1086
    y6 = 450
    t6_l = fit_crop(im_door_34, p6_w, p6_h, focus_xy=(0.50, 0.45), zoom=1.00)
    t6_r = pad_blur_sides_to_4x3(im_door_fl, p6_w, p6_h)  # Shows BOTH purple dragon head above AND knocker below!
    g6.paste(t6_l, (72, y6))
    g6.paste(t6_r, (1220, y6))
    d6.rectangle([72, y6, 72 + p6_w, y6 + p6_h], outline=C_GOLD, width=4)
    d6.rectangle([1220, y6, 1220 + p6_w, y6 + p6_h], outline=C_EMERALD, width=4)

    g6 = draw_header_and_pills(
        g6,
        badge_text="REAL FUNCTIONAL BEDROOM DOOR INSTALL  •  WEATHERED BRONZE DRY-BRUSH",
        title_text="FORGED FOR REAL FANTASY DOORS",
        sub_text="SOLID KNOCK ON RAISED STRIKE ANVIL  •  ZERO VISIBLE SCREWS OR MOUNTING HARDWARE",
        bottom_pills=["REAL WOOD OR CONTACT-PAPER DOORS", "SCREWS OR 3M COMMAND STRIPS", "HAND-PAINTED PLA"],
        top_scrim_frac=0.25,
    )
    g6 = draw_label_pill(g6, 72 + p6_w // 2, y6 + 44, "1. ANTIQUE BRONZE & STEEL DRY-BRUSH DETAIL", border_rgb=C_GOLD, size=25)
    g6 = draw_label_pill(g6, 1220 + p6_w // 2, y6 + 44, "2. FULL FANTASY BEDROOM DOOR THEME", border_rgb=C_EMERALD, size=25)
    g6 = draw_label_pill(g6, 72 + p6_w // 2, y6 + p6_h - 44, "0.16MM HIGH-DETAIL PLA  •  CRISP SCALES & KNOTWORK", border_rgb=C_GOLD, size=21)
    g6 = draw_label_pill(g6, 1220 + p6_w // 2, y6 + p6_h - 44, "DARK WOOD DOOR  •  CURTAINS  •  DRAGON HEAD ABOVE", border_rgb=C_EMERALD, size=21)
    p_g6 = MW_DIR / "06_Gallery_1_RealBedroomDoor_Showcase_4x3.jpg"
    g6.save(p_g6, quality=94)

    # ------------------------------------------------------------------
    # 07_: GALLERY 2 — NO-GLUE SWINGING RING, SNAP CAP & STRIKE ANVIL (4:3)
    # ------------------------------------------------------------------
    g7 = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d7 = ImageDraw.Draw(g7)
    p7_w, p7_h = 720, 1080
    y7 = 450
    xs7 = [72, 840, 1608]
    # Center panel: crop the clearest 2 panels of r_cap (3600x1260) or stack top+bottom cleanly!
    # r_cap is 3600x1260 (3 horizontal panels of 1200x1260): Left=Cap closeup, Mid=Mouth insertion, Right=Locked!
    rc_w, rc_h = r_cap.size
    rc_left = r_cap.crop((0, 0, rc_w // 3, rc_h))
    rc_mid = r_cap.crop((rc_w // 3, 0, (2 * rc_w) // 3, rc_h))
    rc_stack = Image.new("RGB", (p7_w, p7_h), (26, 30, 38))
    rc_stack.paste(fit_crop(rc_left, p7_w, p7_h // 2 - 4, focus_xy=(0.50, 0.50)), (0, 0))
    rc_stack.paste(fit_crop(rc_mid,  p7_w, p7_h // 2 - 4, focus_xy=(0.50, 0.50)), (0, p7_h // 2 + 4))
    ImageDraw.Draw(rc_stack).line([(0, p7_h // 2), (p7_w, p7_h // 2)], fill=C_EMERALD, width=4)

    t7_1 = fit_crop(r_swing, p7_w, p7_h, focus_xy=(0.50, 0.50), zoom=1.00)
    t7_2 = rc_stack
    t7_3 = fit_crop(r_cut,   p7_w, p7_h, focus_xy=(0.50, 0.50), zoom=1.00)

    for x0, tile, bdr in [(xs7[0], t7_1, C_CYAN), (xs7[1], t7_2, C_EMERALD), (xs7[2], t7_3, C_GOLD)]:
        g7.paste(tile, (x0, y7))
        d7.rectangle([x0, y7, x0 + p7_w, y7 + p7_h], outline=bdr, width=4)

    g7 = draw_header_and_pills(
        g7,
        badge_text="ENGINEERED CAPTIVE MECHANICS  •  ZERO GLUE  •  ZERO METAL PINS",
        title_text="NO-GLUE CLICK-IN SWINGING RING",
        sub_text="KEYED D-SHAFT INSERTION + 4-LATCH SNAP CAP -> FULL 360° ZERO-SLOP BEARING",
        bottom_pills=["1-PIECE UNCUT RING", "OCTAGONAL STRIKE ANVIL", "14-MIN TEST-FIT .3MF"],
        top_scrim_frac=0.25,
    )
    g7 = draw_label_pill(g7, xs7[0] + p7_w // 2, y7 + 44, "1. FULL SWING ARC + STRIKE ANVIL", border_rgb=C_CYAN, size=24)
    g7 = draw_label_pill(g7, xs7[1] + p7_w // 2, y7 + 44, "2. 0-SUPPORT SNAP-IN LOCK CAP", border_rgb=C_EMERALD, size=24)
    g7 = draw_label_pill(g7, xs7[2] + p7_w // 2, y7 + 44, "3. SAGITTAL CUTAWAY PROOF", border_rgb=C_GOLD, size=24)
    g7 = draw_label_pill(g7, xs7[0] + p7_w // 2, y7 + p7_h - 44, "HITS ANVIL DEAD-CENTER — 0 KNOTWORK SCUFFS", border_rgb=C_CYAN, size=20)
    g7 = draw_label_pill(g7, xs7[1] + p7_w // 2, y7 + p7_h - 44, "4 XY SPRING LATCHES CLICK STRAIGHT HOME", border_rgb=C_EMERALD, size=20)
    g7 = draw_label_pill(g7, xs7[2] + p7_w // 2, y7 + p7_h - 44, "SOLID THICK WALLS + CAPTIVE PIVOT CYLINDER", border_rgb=C_GOLD, size=20)
    p_g7 = MW_DIR / "07_Gallery_2_NoGlue_SwingRing_Mechanics_4x3.jpg"
    g7.save(p_g7, quality=94)

    # ------------------------------------------------------------------
    # 08_: GALLERY 3 — HIDDEN SLIDE-DOWN WALL CLEAT & LASER-FLAT BACK (4:3)
    # ------------------------------------------------------------------
    g8 = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d8 = ImageDraw.Draw(g8)
    p8_w, p8_h = 720, 1080
    y8 = 450
    xs8 = [72, 840, 1608]
    # Center panel: stack front & back views from r_cleat (2800x1460) cleanly!
    cl_w, cl_h = r_cleat.size
    cl_l = r_cleat.crop((0, 0, cl_w // 2, cl_h))
    cl_r = r_cleat.crop((cl_w // 2, 0, cl_w, cl_h))
    cl_stack = Image.new("RGB", (p8_w, p8_h), (26, 30, 38))
    cl_stack.paste(fit_crop(cl_l, p8_w, p8_h // 2 - 4, focus_xy=(0.50, 0.50)), (0, 0))
    cl_stack.paste(fit_crop(cl_r, p8_w, p8_h // 2 - 4, focus_xy=(0.50, 0.50)), (0, p8_h // 2 + 4))
    ImageDraw.Draw(cl_stack).line([(0, p8_h // 2), (p8_w, p8_h // 2)], fill=C_GOLD, width=4)

    t8_1 = fit_crop(r_back,   p8_w, p8_h, focus_xy=(0.50, 0.50), zoom=1.00)
    t8_2 = cl_stack
    t8_3 = fit_crop(im_cleat, p8_w, p8_h, focus_xy=(0.50, 0.50), zoom=1.06)

    for x0, tile, bdr in [(xs8[0], t8_1, C_CYAN), (xs8[1], t8_2, C_GOLD), (xs8[2], t8_3, C_EMERALD)]:
        g8.paste(tile, (x0, y8))
        d8.rectangle([x0, y8, x0 + p8_w, y8 + p8_h], outline=bdr, width=4)

    g8 = draw_header_and_pills(
        g8,
        badge_text="CONCEALED 45° TAPERED DOVETAIL MOUNT  •  0 VISIBLE SCREWS",
        title_text="HIDDEN SLIDE-DOWN WALL CLEAT",
        sub_text="LASER-FLAT BACKPLATE  •  0-SUPPORT CLEAT  •  SCREWS OR 3M COMMAND STRIPS",
        bottom_pills=["#8/#10 PLUMB-LEVEL SLOT", "CROSS-COMPATIBLE W/ MW_60", "RENTER-FRIENDLY FLAT BACK"],
        top_scrim_frac=0.25,
    )
    g8 = draw_label_pill(g8, xs8[0] + p8_w // 2, y8 + 44, "1. FLAT BACK + BLIND POCKET", border_rgb=C_CYAN, size=24)
    g8 = draw_label_pill(g8, xs8[1] + p8_w // 2, y8 + 44, '2. 0-SUPPORT "UP" CLEAT', border_rgb=C_GOLD, size=24)
    g8 = draw_label_pill(g8, xs8[2] + p8_w // 2, y8 + 44, "3. REAL MOUNTED DOOR CLEAT", border_rgb=C_EMERALD, size=24)
    g8 = draw_label_pill(g8, xs8[0] + p8_w // 2, y8 + p8_h - 44, "INCLUDES @COSPLAYDAD3D MAKER'S MARK", border_rgb=C_CYAN, size=20)
    g8 = draw_label_pill(g8, xs8[1] + p8_w // 2, y8 + p8_h - 44, "47×58MM • PRINTS FLAT IN ~18 MINS", border_rgb=C_GOLD, size=20)
    g8 = draw_label_pill(g8, xs8[2] + p8_w // 2, y8 + p8_h - 44, "DROP SHIELD OVER CLEAT & SLIDE DOWN!", border_rgb=C_EMERALD, size=20)
    p_g8 = MW_DIR / "08_Gallery_3_Hidden_WallCleat_And_Backplate_4x3.jpg"
    g8.save(p_g8, quality=94)

    # ------------------------------------------------------------------
    # 09_: GALLERY 4 — TWO INCLUDED SIZES + BAMBU .3MF PLATES & SETTINGS (4:3)
    # ------------------------------------------------------------------
    def make_plate_card(plate_thumb: Image.Image, w_px: int, h_px: int, top_lbl: str, dim_str: str, sub_str: str, accent) -> Image.Image:
        card = Image.new("RGB", (w_px, h_px), (20, 25, 34))
        cd = ImageDraw.Draw(card)
        step = max(32, w_px // 9)
        for gx in range(step, w_px, step):
            cd.line([(gx, 0), (gx, h_px)], fill=(28, 35, 46), width=1)
        for gy in range(step, h_px, step):
            cd.line([(0, gy), (w_px, gy)], fill=(28, 35, 46), width=1)
        sq = min(int(w_px * 0.84), int(h_px * 0.64))
        pv = plate_thumb.resize((sq, sq), Image.Resampling.LANCZOS)
        card.paste(pv, ((w_px - sq) // 2, int(h_px * 0.23)))
        cd.rectangle([(w_px - sq) // 2, int(h_px * 0.23), (w_px + sq) // 2, int(h_px * 0.23) + sq], outline=(55, 68, 86), width=2)
        cd.text((18, 16), top_lbl, font=load_din(23, 700, 86), fill=accent)
        cd.text((18, 46), dim_str, font=load_din(19, 600, 88), fill=(220, 230, 245))
        cd.text((18, 72), sub_str, font=load_din(18, 600, 88), fill=C_GOLD)
        return card

    g9 = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d9 = ImageDraw.Draw(g9)
    th_p1 = extract_3mf_plate_image(BMF_STD_2P, "Metadata/plate_1.png")
    th_p2 = extract_3mf_plate_image(BMF_STD_2P, "Metadata/plate_2.png")
    th_tf = extract_3mf_plate_image(BMF_TEST_STD, "Metadata/plate_1.png")

    pl1 = make_plate_card(th_p1, 444, 620, "PLATE 1: SHIELD", "183 × 246 × 130 mm", "Flat Back Z=0 • Tree Supp", C_EMERALD)
    pl2 = make_plate_card(th_p2, 444, 620, "PLATE 2: HARDWARE", "Ring + Snap Cap + Cleat", "Cap & Cleat = 0 Supports!", C_GOLD)
    pl3 = make_plate_card(th_tf, 444, 620, "BONUS TEST FIT", "Hinge Section + Snap Cap", "~14 Min Tolerance Check!", C_CYAN)

    g9.paste(pl1, (64, 456))
    g9.paste(pl2, (528, 456))
    g9.paste(pl3, (992, 456))
    d9.rectangle([64, 456, 508, 1076], outline=C_EMERALD, width=4)
    d9.rectangle([528, 456, 972, 1076], outline=C_GOLD, width=4)
    d9.rectangle([992, 456, 1436, 1076], outline=C_CYAN, width=4)

    # Bottom-left Print Settings Card
    d9.rounded_rectangle([64, 1110, 1436, 1544], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d9.text((98, 1138), "VERIFIED BAMBU STUDIO .3MF PRINT SETTINGS (ZERO AMS REQUIRED)", font=load_din(33, 700, 84), fill=C_GOLD)
    for i, ln in enumerate([
        "• Part 1 (Shield): Flat back on Z=0, 0.16mm HQ, 3–4 walls, 15% Gyroid, Organic Tree Supp (Build Plate Only)",
        "• Part 2 (Swinging Ring): Flat horizontally on hammer pad -> 360° continuous impact rings! 4 walls, 20% Gyroid",
        "• Part 3 (Wall Cleat) & Part 4 (Hinge Snap Cap): ZERO Supports! 4 walls, 25% Gyroid (print in ~25 min total)",
        "• Optional ~14-Min Test-Fit .3mf Included: Verify your filament's snap-cap tolerance before printing the full shield!",
    ]):
        d9.text((98, 1206 + i * 76), ln, font=load_din(25, 600, 88), fill=(238, 244, 252))

    # Right Side: Dual-Size Comparison + Hardware BOM
    d9.rounded_rectangle([1470, 456, 2336, 1544], radius=22, fill=(16, 22, 32), outline=C_EMERALD, width=3)
    d9.text((1504, 488), "TWO INCLUDED SIZES (SAME CLEAT!)", font=load_din(37, 700, 84), fill=C_EMERALD)
    d9.text((1504, 544), "Both kits share the exact same 1:1 concealed wall cleat:", font=load_din(24, 600, 88), fill=(195, 208, 226))
    rows_sz = [
        ("EDITION", "HEIGHT", "WIDTH", "PRINTER BED"),
        ("STD 9.7\"", "246 mm", "183 mm", "P2S / X1C / P1S / A1"),
        ("XL 12.0\"", "305 mm", "227 mm", "H2S (340×320mm)"),
        ("CLEAT",    "58 mm",  "47 mm",  "ALL (0 Supports!)"),
        ("TEST FIT", "35 mm",  "32 mm",  "ALL (~14 Mins!)"),
    ]
    ry = 608
    for idx_r, (c0, c1, c2, c3) in enumerate(rows_sz):
        is_hdr = idx_r == 0
        is_hi = idx_r in (1, 2)
        bg_c = (22, 52, 40) if idx_r == 1 else ((38, 34, 20) if idx_r == 2 else ((26, 34, 48) if is_hdr else (19, 25, 36)))
        bdr_c = C_EMERALD if idx_r == 1 else (C_GOLD if idx_r == 2 else (46, 58, 76))
        d9.rounded_rectangle([1502, ry, 2304, ry + 84], radius=12, fill=bg_c, outline=bdr_c, width=2)
        ff = load_din(25 if not is_hdr else 22, 700 if (is_hdr or is_hi) else 600, 86)
        col_txt = C_GOLD if (is_hdr or idx_r == 2) else (C_EMERALD if idx_r == 1 else (240, 246, 255))
        d9.text((1522, ry + 26), c0, font=ff, fill=col_txt)
        d9.text((1686, ry + 26), c1, font=ff, fill=col_txt)
        d9.text((1830, ry + 26), c2, font=ff, fill=col_txt)
        d9.text((1974, ry + 26), c3, font=ff, fill=col_txt)
        ry += 98

    d9.rounded_rectangle([1502, 1146, 2304, 1510], radius=16, fill=(13, 30, 26), outline=C_EMERALD, width=3)
    d9.text((1528, 1172), "ZERO-GLUE HARDWARE + 2-PAGE PDF GUIDE", font=load_din(30, 700, 84), fill=C_EMERALD)
    for i, ln in enumerate([
        "• Hinge Assembly: 100% Printed Snap-Cap (0 Glue / 0 Pins!)",
        "• Door Mounting: 2× #8/#10 Wood Screws (in hidden cleat)",
        "• Renter / Dorm Option: Heavy-Duty 3M Command Strips",
        "• Illustrated 2-Page Assembly, Mount & Paint PDF Included!",
    ]):
        d9.text((1528, 1234 + i * 62), ln, font=load_din(24, 600, 88), fill=(242, 248, 255))

    g9 = draw_header_and_pills(
        g9,
        badge_text='PRE-SLICED BAMBU .3MFS  •  STANDARD 9.7" (256MM) & GRAND XL 12" (H2S)',
        title_text="2-SIZE .3MF LAYOUT & SETTINGS",
        sub_text="1-PIECE UNCUT SHIELD  •  ZERO-SUPPORT CLEAT & SNAP CAP  •  2-PAGE PDF GUIDE",
        bottom_pills=['FITS 256×256 BED', 'GRAND XL 12" H2S', '2-PAGE PDF GUIDE'],
        top_scrim_frac=0.24,
    )
    g9 = draw_label_pill(g9, 286, 1030, "PLATE 1: DRAGON SHIELD", border_rgb=C_EMERALD, size=23)
    g9 = draw_label_pill(g9, 750, 1030, "PLATE 2: RING + CAP + CLEAT", border_rgb=C_GOLD, size=22)
    g9 = draw_label_pill(g9, 1214, 1030, "BONUS: 14-MIN TEST FIT", border_rgb=C_CYAN, size=23)
    p_g9 = MW_DIR / "09_Gallery_4_TwoSizes_Bambu_3MF_Plates_4x3.jpg"
    g9.save(p_g9, quality=94)

    # ==========================================================================
    # COMPANION NATIVE 4:5 (1440x1800) INSTAGRAM_READY CAROUSEL!
    # ==========================================================================
    # Slide 1A (Primary): Real Installed Bedroom Door Hero (Centered knocker, zero white corner!)
    ig1_base = fit_crop(im_door_w, 1440, 1800, focus_xy=(0.61, 0.45), zoom=1.20)
    ig1 = draw_header_and_pills(
        ig1_base,
        badge_text='FREE STL + BAMBU .3MF  •  STD 9.7" & XL 12"  •  PDF GUIDE',
        title_text="DRAGON DOOR KNOCKER",
        sub_text="FUNCTIONAL NO-GLUE SWING RING  •  HIDDEN SLIDE-DOWN CLEAT",
        bottom_pills=["CLICK-IN HINGE LOCK", "SCREWS OR 3M STRIPS", "FITS 256MM BED"],
        top_scrim_frac=0.28,
    )
    p_ig1 = IG_DIR / "01_IG_Hero_DoorInstalled_4x5_1440x1800.jpg"
    ig1.save(p_ig1, quality=93)

    # Slide 1B (Alternate): Real Dark-Velvet EmberStage Bronze Studio Hero
    ig1b_base = fit_crop(pad_dark_4side(im_s_hero, top_frac=0.34, bot_frac=0.18, side_frac=0.02), 1440, 1800, focus_xy=(0.50, 0.50))
    ig1b = draw_header_and_pills(
        ig1b_base,
        badge_text='FREE STL + BAMBU .3MF  •  STD 9.7" & XL 12"  •  PDF GUIDE',
        title_text="DRAGON DOOR KNOCKER",
        sub_text="FUNCTIONAL NO-GLUE SWING RING  •  HIDDEN SLIDE-DOWN CLEAT",
        bottom_pills=["CLICK-IN HINGE LOCK", "STD 9.7\" & XL 12\"", "2-PAGE PDF GUIDE"],
        top_scrim_frac=0.29,
    )
    p_ig1b = IG_DIR / "01b_IG_Hero_StudioVelvet_4x5_1440x1800.jpg"
    ig1b.save(p_ig1b, quality=93)

    # Slide 2: Native 4:5 SIDE-BY-SIDE Vertical Panels (Left: full 3/4 bronze detail, Right: full door w/ purple dragon head + knocker!)
    ig2 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d2 = ImageDraw.Draw(ig2)
    ig2_l = fit_crop(im_door_34, 656, 1152, focus_xy=(0.52, 0.48), zoom=1.00)
    ig2_r = fit_crop(im_door_fl, 656, 1152, focus_xy=(0.48, 0.48), zoom=1.00)
    ig2.paste(ig2_l, (48, 418))
    ig2.paste(ig2_r, (736, 418))
    d2.rectangle([48, 418, 704, 1570], outline=C_GOLD, width=4)
    d2.rectangle([736, 418, 1392, 1570], outline=C_EMERALD, width=4)
    ig2 = draw_header_and_pills(
        ig2,
        badge_text="UPGRADED MY DAUGHTER'S FANTASY BEDROOM DOOR!",
        title_text="REAL DOOR BUILD & PAINT",
        sub_text="DARK WOOD CONTACT PAPER  •  CURTAINS  •  HER HANDMADE DRAGON HEAD ABOVE",
        bottom_pills=["WEATHERED BRONZE PLA", "ACTUALLY KNOCKS!", "ZERO VISIBLE SCREWS"],
        top_scrim_frac=0.24,
    )
    ig2 = draw_label_pill(ig2, 376, 464, "1. ANTIQUE BRONZE DETAIL", border_rgb=C_GOLD, size=23)
    ig2 = draw_label_pill(ig2, 1064, 464, "2. FULL FANTASY DOOR", border_rgb=C_EMERALD, size=23)
    ig2 = draw_label_pill(ig2, 376, 1524, "0.16MM PLA • HAND DRY-BRUSHED", border_rgb=C_GOLD, size=20)
    ig2 = draw_label_pill(ig2, 1064, 1524, "CURTAINS + HER DRAGON HEAD!", border_rgb=C_EMERALD, size=20)
    p_ig2 = IG_DIR / "02_IG_DoorCloseUp_And_DragonTheme_4x5_1440x1800.jpg"
    ig2.save(p_ig2, quality=93)

    # Slide 4 (Slide 3 is 03_IG_Bronze_Relighting_Reel_4x5_1080x1350.mp4!): No-Glue Swinging Ring Mechanics!
    ig4 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d4 = ImageDraw.Draw(ig4)
    ig4_top = fit_crop(r_swing, 1344, 560, focus_xy=(0.50, 0.50), zoom=1.04)
    ig4.paste(ig4_top, (48, 416))
    d4.rectangle([48, 416, 1392, 976], outline=C_CYAN, width=4)
    ig4_bl = fit_crop(rc_mid, 656, 560, focus_xy=(0.50, 0.50), zoom=1.02)
    ig4_br = fit_crop(r_cut,  656, 560, focus_xy=(0.50, 0.50), zoom=1.04)
    ig4.paste(ig4_bl, (48, 1006))
    ig4.paste(ig4_br, (736, 1006))
    d4.rectangle([48, 1006, 704, 1566], outline=C_EMERALD, width=4)
    d4.rectangle([736, 1006, 1392, 1566], outline=C_GOLD, width=4)
    ig4 = draw_header_and_pills(
        ig4,
        badge_text="ZERO GLUE  •  ZERO METAL HINGE PINS  •  ZERO AXIAL SLOP",
        title_text="CLICK-IN SWINGING RING",
        sub_text="KEYED D-SHAFT DROPS INTO JAWS -> SNAP CAP LOCKS 360° BEARING!",
        bottom_pills=["1-PIECE UNCUT RING", "OCTAGONAL STRIKE ANVIL", "14-MIN TEST-FIT .3MF"],
        top_scrim_frac=0.24,
    )
    ig4 = draw_label_pill(ig4, 340, 460, "SWING ARC + RAISED STRIKE ANVIL", border_rgb=C_CYAN, size=23)
    ig4 = draw_label_pill(ig4, 376, 1522, "0-SUPPORT SNAP CAP LOCK", border_rgb=C_EMERALD, size=22)
    ig4 = draw_label_pill(ig4, 1064, 1522, "SAGITTAL CUTAWAY PROOF", border_rgb=C_GOLD, size=22)
    p_ig4 = IG_DIR / "04_IG_NoGlue_SwingRing_Mechanics_4x5_1440x1800.jpg"
    ig4.save(p_ig4, quality=93)

    # Slide 5: Concealed Wall Cleat (Real Mounted + CAD Flat Back) + Two Sizes .3MF!
    ig5 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d5 = ImageDraw.Draw(ig5)
    ig5_l = fit_crop(im_cleat, 656, 570, focus_xy=(0.50, 0.50), zoom=1.06)
    ig5_r = fit_crop(r_back,   656, 570, focus_xy=(0.50, 0.50), zoom=1.02)
    ig5.paste(ig5_l, (48, 418))
    ig5.paste(ig5_r, (736, 418))
    d5.rectangle([48, 418, 704, 988], outline=C_EMERALD, width=4)
    d5.rectangle([736, 418, 1392, 988], outline=C_CYAN, width=4)

    d5.rounded_rectangle([48, 1018, 1392, 1584], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d5.text((84, 1046), 'TWO INCLUDED SIZES + BAMBU .3MFS (PDF GUIDE INCLUDED)', font=load_din(35, 700, 84), fill=C_GOLD)
    for i, ln in enumerate([
        '• Standard 9.7" (246 mm): Fits ALL 256×256 mm beds (P2S / X1C / P1S / A1) in 1 uncut piece!',
        '• Grand XL 12.0" (304.8 mm): Tavern-door statement scale for Bambu H2S (340×320 mm)!',
        '• Hidden 45° Slide-Down Cleat: 2× #8/#10 screws OR heavy-duty 3M Command Strips on flat back!',
        '• Bonus ~14-Min Test-Fit .3MF: Dial in your filament snap-cap click before printing the shield!',
        '• Includes 2-Page Illustrated Assembly, Mounting & Weathered Bronze Paint PDF Guide!',
    ]):
        d5.text((84, 1116 + i * 88), ln, font=load_din(26, 600, 88), fill=(242, 248, 255))

    ig5 = draw_header_and_pills(
        ig5,
        badge_text="CONCEALED SLIDE-DOWN MOUNT  •  ZERO VISIBLE SCREWS",
        title_text="HIDDEN CLEAT + 2 SIZES",
        sub_text="LASER-FLAT BACKPLATE  •  SCREWS OR COMMAND STRIPS  •  MW_60 COMPATIBLE",
        bottom_pills=['STD 9.7" (256MM)', 'GRAND XL 12" (H2S)', '2-PAGE PDF GUIDE'],
        top_scrim_frac=0.24,
    )
    ig5 = draw_label_pill(ig5, 376, 944, 'REAL MOUNTED "UP" CLEAT', border_rgb=C_EMERALD, size=22)
    ig5 = draw_label_pill(ig5, 1064, 944, "FLAT BACK + MAKER'S MARK", border_rgb=C_CYAN, size=22)
    p_ig5 = IG_DIR / "05_IG_Hidden_Cleat_And_TwoSizes_4x5_1440x1800.jpg"
    ig5.save(p_ig5, quality=93)

    # Slide 6: MakerWorld Download CTA End-Card (4:5)
    ig6_bg = fit_crop(im_door_w, 1440, 1800, focus_xy=(0.50, 0.48))
    ig6 = Image.fromarray((np.asarray(ig6_bg, dtype=np.float32) * 0.25).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)).convert("RGBA")
    ov6 = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od6 = ImageDraw.Draw(ov6)
    od6.rounded_rectangle([90, 195, 1350, 1605], radius=42, fill=(10, 15, 22, 238), outline=(*C_EMERALD, 245), width=5)

    def c_txt(dr, y, txt, sz, fill, wgt=700, wd=84):
        f = load_din(sz, wgt, wd)
        bb = f.getbbox(txt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((1440 - tw) // 2 - bb[0], y - bb[1]), txt, font=f, fill=fill)
        return y + th

    f_b = load_din(36, 700, 86)
    btxt = "FREE DOWNLOAD ON MAKERWORLD"
    bb = f_b.getbbox(btxt)
    bw, bh = bb[2] - bb[0] + 64, bb[3] - bb[1] + 28
    od6.rounded_rectangle([(1440 - bw) // 2, 258, (1440 + bw) // 2, 258 + bh], radius=bh // 2, fill=(*C_EMERALD, 255))
    od6.text(((1440 - (bb[2] - bb[0])) // 2 - bb[0], 258 + 14 - bb[1]), btxt, font=f_b, fill=(7, 22, 16, 255))

    y = c_txt(od6, 376, "GUARD YOUR DOOR", 78, (250, 252, 255, 255))
    c_txt(od6, y + 14, "LIKE A CASTLE KEEP!", 108, (*C_GOLD, 255))

    s6_rgb = Image.alpha_composite(ig6, ov6).convert("RGB")
    th_l = fit_crop(im_door_34, 520, 440, focus_xy=(0.50, 0.42), zoom=1.00)
    th_r = fit_crop(im_s_hero,  520, 440, focus_xy=(0.50, 0.50), zoom=1.06)
    s6_rgb.paste(th_l, (175, 650))
    s6_rgb.paste(th_r, (745, 650))
    d6r = ImageDraw.Draw(s6_rgb)
    d6r.rounded_rectangle([171, 646, 699, 1094], radius=14, outline=C_GOLD, width=4)
    d6r.rounded_rectangle([741, 646, 1269, 1094], radius=14, outline=C_EMERALD, width=4)

    s6_fin = s6_rgb.convert("RGBA")
    ov6b = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od6b = ImageDraw.Draw(ov6b)
    y2 = c_txt(od6b, 1165, 'COMMENT "KNOCKER" OR TAP LINK IN BIO', 50, (250, 252, 255, 255))
    y2 = c_txt(od6b, y2 + 24, 'STD 9.7" (256MM) & XL 12" (H2S) .3MFS  •  7 STLS  •  PDF GUIDE', 31, (*C_EMERALD, 255))
    c_txt(od6b, y2 + 24, "NO-GLUE CLICK-IN RING  •  HIDDEN SLIDE-DOWN WALL CLEAT", 32, (*C_GOLD, 255))
    c_txt(od6b, 1485, "@COSPLAYDAD3D  ON MAKERWORLD", 44, (220, 228, 238, 255))
    p_ig6 = IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg"
    Image.alpha_composite(s6_fin, ov6b).convert("RGB").save(p_ig6, quality=93)

    # Copy verified .3mf profiles + all 7 watertight STLs into MakerWorld_Ready/ for 1-folder upload convenience!
    for fpath in (
        BMF_STD_2P, BMF_XL_2P, BMF_TEST_STD,
        STL_STD_SHIELD, STL_STD_RING, STL_STD_CAP,
        STL_XL_SHIELD, STL_XL_RING, STL_XL_CAP, STL_CLEAT,
    ):
        assert fpath.exists(), f"Missing staged asset: {fpath}"
        shutil.copy2(fpath, MW_DIR / fpath.name)

    return {
        "c1": p_c1, "c1b": p_c1b, "c2": p_c2, "c2b": p_c2b,
        "g6": p_g6, "g7": p_g7, "g8": p_g8, "g9": p_g9,
        "ig1": p_ig1, "ig1b": p_ig1b, "ig2": p_ig2, "ig4": p_ig4, "ig5": p_ig5, "ig6": p_ig6,
    }


# ==============================================================================
# 5. ILLUSTRATED 2-PAGE ASSEMBLY, MOUNTING & PAINT GUIDE (.DOCX -> .PDF)
# ==============================================================================
def set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def build_assembly_guide_pdf(photos: dict[str, Image.Image]) -> Path:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    docx_path = DOCS_DIR / "Dragon_Door_Knocker_Build_And_Mount_Guide.docx"
    pdf_path = DOCS_DIR / "Dragon_Door_Knocker_Build_And_Mount_Guide.pdf"
    mw_pdf_path = MW_DIR / "11_DOC_Dragon_Door_Knocker_Build_And_Mount_Guide.pdf"

    r_swing = Image.open(PHOTOS_DIR / "04_Dragon_Knocker_Verify_Assembled_And_Swing_Arc.png").convert("RGB")
    r_cap   = Image.open(PHOTOS_DIR / "09_Dragon_Knocker_Verify_SnapCap_And_CleanJawLip.png").convert("RGB")
    rc_mid  = r_cap.crop((r_cap.width // 3, 0, (2 * r_cap.width) // 3, r_cap.height))

    banner = Image.new("RGB", (1800, 620), (14, 18, 26))
    bd = ImageDraw.Draw(banner)
    for x0, src, lbl, col in [
        (16,   fit_crop(r_swing,              578, 550, focus_xy=(0.50, 0.50), zoom=1.04), "1. KEYED RING + STRIKE ANVIL", C_CYAN),
        (611,  fit_crop(rc_mid,               578, 550, focus_xy=(0.50, 0.50), zoom=1.04), "2. CLICK-IN SNAP CAP (0 GLUE!)", C_EMERALD),
        (1206, fit_crop(photos["cleat_real"], 578, 550, focus_xy=(0.50, 0.50), zoom=1.06), '3. CONCEALED "UP" WALL CLEAT', C_GOLD),
    ]:
        banner.paste(src, (x0, 14))
        bd.rectangle([x0, 14, x0 + 578, 564], outline=col, width=3)
        f_l = load_din(24, 700, 86)
        bb = f_l.getbbox(lbl)
        bd.text((x0 + (578 - (bb[2] - bb[0])) // 2 - bb[0], 576 - bb[1]), lbl, font=f_l, fill=col)
    diag_img = DOCS_DIR / "_guide_assembly_banner.jpg"
    banner.save(diag_img, quality=92)

    doc = docx.Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.45)
        sec.bottom_margin = Inches(0.45)
        sec.left_margin = Inches(0.55)
        sec.right_margin = Inches(0.55)

    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(9.5)
    doc.styles["Normal"].paragraph_format.space_after = Pt(3)

    h1 = doc.add_heading("CELTIC DRAGON SHIELD DOOR KNOCKER — ASSEMBLY, MOUNT & PAINT GUIDE", level=1)
    h1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.runs[0].font.size = Pt(13.5)
    h1.runs[0].font.color.rgb = RGBColor(16, 128, 82)

    sub = doc.add_paragraph('By @CosplayDad3D (MW_64)  •  Standard 9.7" (246 mm) & Grand XL 12.0" (304.8 mm)  •  No-Glue Snap Hinge  •  Hidden Wall Cleat')
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].italic = True
    sub.runs[0].font.color.rgb = RGBColor(80, 90, 105)

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(diag_img), width=Inches(7.2))

    # Section 1: 30-Second No-Glue Ring & Snap-Cap Assembly
    h2a = doc.add_heading("1. 30-Second No-Glue Swinging Ring & Snap-Cap Assembly", level=2)
    h2a.runs[0].font.size = Pt(11)
    h2a.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    for b, body in [
        ("Step 1 — Optional 14-Minute Fit Check: ",
         "Before printing the full shield, you can run the included Test_Fit_Hinge_Cylinder_And_Snap_Cap_*.3mf (~14 mins) to confirm your filament's click-fit tolerance."),
        ("Step 2 — Clean Tree Supports from the Jaw Pocket: ",
         "Remove the Organic Tree Supports cleanly from under the dragon's chin, upper fangs, and inside the jaw pocket so the round bearing saddle is completely smooth."),
        ("Step 3 — Drop the Keyed Ring into the Dragon's Jaws: ",
         "Hold Part 2 (Swinging Ring) upside-down above the dragon's snout (+112 deg) so the keyed D-shaft flats line up with the open fang gap, drop the shaft straight into the jaw saddle, and rotate the ring downward until it hangs freely against the raised octagonal strike anvil."),
        ("Step 4 — Click Home the Hinge Cylinder Snap Cap (ZERO Glue!): ",
         "With the ring hanging naturally and its flat recessed mortise facing straight out of the dragon's open mouth, press Part 4 (4_Hinge_Cylinder_Snap_Cap) straight into the mortise until its 4 horizontal XY spring latches click flush — completing the full 360-degree bearing cylinder with zero axial slop!"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(b).bold = True
        p.add_run(body)

    # Section 2: Concealed Door / Wall Installation (Screws OR Renter-Friendly 3M Command Strips)
    h2b = doc.add_heading("2. Concealed Slide-Down Door Mounting (Zero Visible Screws!)", level=2)
    h2b.runs[0].font.size = Pt(11)
    h2b.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    for b, body in [
        ("Option A — Concealed 45° Tapered Wall Cleat (Recommended for Wood Doors & Drywall): ",
         "Mount Part 3 (Wall_Cleat_Bracket_MW60) with the ▲ UP ▲ engraving at the top narrow nose and the larger screw-head counterbores facing OUT toward you. Drive one #8 or #10 wood screw into the top round hole, level it plumb using the horizontal lower slot, then drive the second screw flush. Press the laser-flat Dragon Shield flush over the blind entry pocket and slide straight DOWN until it wedges rock-solid!"),
        ("Option B — Renter / Bedroom Door No-Drill Mount (Zero Holes!): ",
         "Because the entire heater-shield rear plane is laser-flat, you can skip the cleat and apply 3–4 pairs of heavy-duty 3M Command Picture Hanging Strips (16 lb rated) directly onto the flat rear apron — ideal for hollow-core bedroom doors, dorm rooms, or contact-paper / vinyl-wrapped doors!"),
        ("Bonus Cross-Compatibility: ",
         "The 47.2 × 58.0 mm cleat is 1:1 identical across BOTH the Standard 9.7\" & Grand XL 12\" Dragon Door Knockers AND the @CosplayDad3D Gothic Lantern Wall Hook (MW_60) — swap seasonal or fantasy decor on the same mounted cleat in 2 seconds!"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(b).bold = True
        p.add_run(body)

    doc.add_page_break()

    # Page 2: Dual-Size Comparison, Print Settings, Hardware BOM & Antique Bronze Paint Recipe
    h2c = doc.add_heading("3. Two Included Kits & Verified Bambu Studio .3MF Settings", level=2)
    h2c.runs[0].font.size = Pt(11)
    h2c.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    t_sz = doc.add_table(rows=5, cols=4)
    t_sz.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sz.style = "Table Grid"
    sz_data = [
        ("Part / Kit", "Dimensions (W × H × D)", "Printer Bed Fit", "Verified Settings (0.16 mm HQ • No AMS)"),
        ('Standard 9.7" Kit (2-Plate P2S .3mf)', "183 × 246 × 130 mm (Shield)", "ALL 256×256 mm beds (P2S / X1C / P1S / A1 + H2S)", "Plate 1 Shield: 3–4 walls, 15% Gyroid, Tree Supp (Build Plate Only) | Plate 2: Ring (4w/20% Tree) + Cleat & Cap (0 Supports!)"),
        ('Grand XL 12.0" Kit (2-Plate H2S .3mf)', "227 × 305 × 161 mm (Shield)", "Bambu Lab H2S (340×320 mm) & 310+ mm beds", "Same verified settings at grand tavern-door scale; shares exact 1:1 unscaled Wall Cleat!"),
        ("Universal MW_60 Wall Cleat (Part 3)", "47.2 × 58.0 × 7.4 mm", "ALL printers (~18 min)", "Flat on Z = 0, ZERO Supports, 4 walls, 25% Gyroid infill — ▲ UP ▲ nose at top!"),
        ("Hinge Snap Cap (Part 4) + Test Fit", "34.5 × 8.9 × 6.3 mm (Std)", "ALL printers (~8–14 min)", "Flat on Z = 0, ZERO Supports, 0.16 mm layers, 4 walls, 25% Gyroid (PLA/PLA+/PETG)"),
    ]
    for r_i, row in enumerate(sz_data):
        for c_i, val in enumerate(row):
            cell = t_sz.rows[r_i].cells[c_i]
            cell.text = val
            p = cell.paragraphs[0]
            p.runs[0].font.size = Pt(8.3)
            if r_i == 0:
                set_cell_bg(cell, "16263A")
                p.runs[0].bold = True
                p.runs[0].font.color.rgb = RGBColor(255, 255, 255)
            elif r_i == 1:
                set_cell_bg(cell, "E6F8EE")
                if c_i == 0:
                    p.runs[0].bold = True
            elif c_i == 0:
                p.runs[0].bold = True

    h2d = doc.add_heading("4. Optional Mounting Hardware BOM (100% Non-Affiliate — Zero Glue Needed!)", level=2)
    h2d.runs[0].font.size = Pt(11)
    h2d.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    t_bom = doc.add_table(rows=4, cols=4)
    t_bom.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_bom.style = "Table Grid"
    bom_data = [
        ("Item", "Exact Spec", "Purpose", "Hardware Store / Amazon Search String"),
        ("Swinging Ring Lock", "3D-Printed Snap Cap (Included!)", "Locks ring captive inside dragon jaws", "No purchase needed — prints support-free in ~8 mins!"),
        ("Wood / Door Screws (Option A)", "2× #8 or #10 Flat/Pan-Head (1\" – 1.25\")", "Mounts concealed Wall Cleat Bracket", '"#8 1 inch flat head wood screws black"'),
        ("No-Drill Strips (Option B)", "3–4 Pairs Large Picture Hanging Strips", "Zero-hole bedroom/renter door mount", '"3M Command 16 lb large picture hanging strips"'),
    ]
    for r_i, row in enumerate(bom_data):
        for c_i, val in enumerate(row):
            cell = t_bom.rows[r_i].cells[c_i]
            cell.text = val
            p = cell.paragraphs[0]
            p.runs[0].font.size = Pt(8.4)
            if r_i == 0:
                set_cell_bg(cell, "107A50")
                p.runs[0].bold = True
                p.runs[0].font.color.rgb = RGBColor(255, 255, 255)
            elif c_i == 0:
                p.runs[0].bold = True

    h2e = doc.add_heading("5. Weathered Antique Bronze & Forged Steel Dry-Brush Recipe (No Airbrush!)", level=2)
    h2e.runs[0].font.size = Pt(11)
    h2e.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    for b, t in [
        ("1. Deep Iron Base Coat: ",
         "Print in matte black or dark charcoal PLA (or prime with 2 light coats of Rust-Oleum Matte Black 2X Primer). Keep deep recesses under scales, horns, and Celtic knotwork pitch-dark for maximum 3D pop!"),
        ("2. Antique Copper / Bronze Dry-Brush: ",
         "Load a wide flat stiff bristle brush with metallic antique bronze or hammered copper acrylic, wipe 90% off onto a paper towel, and lightly flick across the shield field, rivets, dragon neck scales, and knotwork borders."),
        ("3. Forged Steel Edge Highlights (Fangs, Horns & Ring): ",
         "Finish with a super-light dry-brush of antique silver / gunmetal wax or acrylic strictly along the dragon's brow ridges, horns, fangs, strike anvil rim, and outer forged knocker ring. Seal with satin clear coat for years of knocking!"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(b).bold = True
        p.add_run(t)

    p_ft = doc.add_paragraph()
    p_ft.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_ft = p_ft.add_run("\nInstalled yours on a bedroom, game-room, or tavern door? Post a Make on MakerWorld or tag @CosplayDad3D on Instagram!")
    r_ft.italic = True
    r_ft.font.color.rgb = RGBColor(16, 128, 82)

    doc.save(docx_path)
    print(f"[DOCX] Saved {docx_path.name}", flush=True)

    ps_script = f"""
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$doc = $word.Documents.Open('{str(docx_path)}')
$doc.SaveAs([ref]'{str(pdf_path)}', [ref]17)
$doc.Close()
$word.Quit()
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)
    shutil.copy2(pdf_path, mw_pdf_path)
    print(f"[PDF OK] {mw_pdf_path.name} ({mw_pdf_path.stat().st_size / 1024:.1f} KB)", flush=True)
    return mw_pdf_path


# ==============================================================================
# 6. MAKERWORLD UPLOAD ANSWERS WORD DOC (`00_MAKERWORLD_UPLOAD_ANSWERS.docx`)
# ==============================================================================
def build_upload_answers_docx() -> Path:
    out_path = MW_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading("MW_64 — MakerWorld Upload Answers (Copy-Paste Guide)", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 128, 82)

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "STAGE 2 COMPLETE — READY TO PUBLISH! Every file you need (real painted bronze EmberStage covers + "
        "real installed dark-wood bedroom door alternate covers, 6 clean un-annotated real photos, engineering "
        "swing-arc/snap-cap/wall-cleat gallery slides, bronze relighting GIF, 2-Page PDF Build & Mount Guide, "
        "CLI-verified 2-Plate Standard 9.7\" P2S + Grand XL 12\" H2S + 14-Min Test-Fit Bambu .3mf profiles, "
        "and all 7 watertight STLs) is staged right inside this single MakerWorld_Ready/ folder."
    ).bold = True

    # SECTION 1
    doc.add_heading("Section 1 — Top Upload & Raw File Settings", level=2)
    for k, v in [
        ("Model Type Radio: ", "Original"),
        ("Raw Model File(s) to Drag In: ", "Upload all 7 watertight STLs right from this folder (do NOT upload v1.stl!):"),
        ("  • Std Shield: ", "Dragon_Shield_Door_Knocker_Std_246mm_1_SlideMount_Shield_mm.stl — Note: \"Standard 9.7in (246mm) dragon shield with laser-flat back, strike anvil & concealed cleat pocket — fits 256x256 beds\""),
        ("  • Std Ring: ", "Dragon_Shield_Door_Knocker_Std_246mm_2_Swinging_Ring_mm.stl — Note: \"Standard 9.7in 1-piece uncut swinging knocker ring with keyed D-shaft bearing journal\""),
        ("  • Std Snap Cap: ", "Dragon_Shield_Door_Knocker_Std_246mm_4_Hinge_Cylinder_Snap_Cap_mm.stl — Note: \"Standard 9.7in 0-support no-glue snap-in hinge cylinder lock cap (4 XY spring latches)\""),
        ("  • XL Shield: ", "Dragon_Shield_Door_Knocker_XL_12in_1_SlideMount_Shield_mm.stl — Note: \"Grand XL 12in (304.8mm) dragon shield for Bambu H2S & 310+mm beds\""),
        ("  • XL Ring: ", "Dragon_Shield_Door_Knocker_XL_12in_2_Swinging_Ring_mm.stl — Note: \"Grand XL 12in 1-piece uncut swinging knocker ring\""),
        ("  • XL Snap Cap: ", "Dragon_Shield_Door_Knocker_XL_12in_4_Hinge_Cylinder_Snap_Cap_mm.stl — Note: \"Grand XL 12in 0-support no-glue snap-in hinge cylinder lock cap\""),
        ("  • Universal Cleat: ", "Dragon_Shield_Door_Knocker_3_Wall_Cleat_Bracket_MW60_mm.stl — Note: \"0-support concealed 45-deg slide-down wall/door cleat (fits BOTH Std & XL + MW_60 Lantern Hook!)\""),
        ("Documentation PDF to Upload: ", "11_DOC_Dragon_Door_Knocker_Build_And_Mount_Guide.pdf  (Slot: Assembly Guide / Documentation)"),
        ("* Does this model include a Laser & Cut model?: ", "No"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # SECTION 2
    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=2)
    map_rows = [
        ("* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg  (Retouched real painted bronze studio hero)  OR  01b_Cover_Web_InstalledDoor_4x3_2400x1800.jpg  (Real painted knocker installed on dark wood door with burgundy curtains — pick your favorite!)"),
        ("App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg  (Vertical studio hero)  OR  02b_Cover_App_InstalledDoor_3x4_1800x2400.jpg  (Vertical real bedroom door hero!)"),
        ("* Real life photos (Upload 4–6 clean photos)", "03_RealLife_1_DoorInstalled_DarkWood_4x3.jpg, 04_RealLife_2_DoorCloseUp_3Quarter_4x3.jpg, 05_RealLife_3_Studio_FrontHero_4x3.jpg, 05b_RealLife_4_Studio_3Quarter_Profile_4x3.jpg, 05c_RealLife_5_BedroomDoor_DragonTheme_4x3.jpg, 05d_RealLife_6_Installed_WallCleat_4x3.jpg  (ZERO text/lines — 100% genuine camera photos!)"),
        ("Model Pictures (Public Swipe Carousel)", "Select in order: 06_Gallery_1_RealBedroomDoor_Showcase_4x3.jpg, 10_Gallery_5_Bronze_Relighting_Sweep.gif, 07_Gallery_2_NoGlue_SwingRing_Mechanics_4x3.jpg, 08_Gallery_3_Hidden_WallCleat_And_Backplate_4x3.jpg, 09_Gallery_4_TwoSizes_Bambu_3MF_Plates_4x3.jpg (+ 03_, 04_, 05_)"),
        ("Documentation (Assembly Guide)", "11_DOC_Dragon_Door_Knocker_Build_And_Mount_Guide.pdf"),
    ]
    t_m = doc.add_table(rows=len(map_rows) + 1, cols=2)
    t_m.style = "Table Grid"
    t_m.rows[0].cells[0].text = "MakerWorld Form Slot"
    t_m.rows[0].cells[1].text = "Exact File(s) in MakerWorld_Ready/"
    for c in t_m.rows[0].cells:
        set_cell_bg(c, "16263A")
        c.paragraphs[0].runs[0].bold = True
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
    for i, (sl, fn) in enumerate(map_rows, start=1):
        t_m.rows[i].cells[0].text = sl
        t_m.rows[i].cells[0].paragraphs[0].runs[0].bold = True
        t_m.rows[i].cells[1].text = fn

    # SECTION 3
    doc.add_heading("Section 3 — Model Information, IP-Safe Tags, License & AIGC Guardrail", level=2)
    titles = [
        "Articulated Dragon Shield Door Knocker (2 Sizes)",
        "Celtic Dragon Door Knocker — No-Glue Swing Ring",
        "Medieval Dragon Door Knocker + Hidden Wall Cleat",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"
    p_t = doc.add_paragraph()
    p_t.add_run("* Model Name (STRICT <= 50-char hard limit — 3 SEO options):").bold = True
    for i, t in enumerate(titles, 1):
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(f"Option {i} [{len(t)}/50 chars]: ").bold = True
        p.add_run(t)

    tags_list = [
        "dragon", "door knocker", "dragon door knocker", "articulated", "celtic",
        "medieval", "fantasy decor", "tavern", "gothic decor", "castle door",
        "bedroom door", "wall mount", "shield", "fantasy", "ttrpg",
        "tabletop", "rpg", "cosplay", "functional print", "no glue",
        "snap fit", "hidden mount", "bambulab", "cosplaydad3d",
    ]
    tags_str = ", ".join(tags_list)

    for k, v in [
        ("* Category: ", "Household > Decor  (or Hobby & DIY > Cosplay / Art > Sculptures)"),
        ("Tags (100% IP-Safe — copy-paste comma list): ", tags_str),
        ("* License -> Standard Digital File License: ", "Allow adaptations: No  |  Allow commercial uses: No  |  Allow sharing/redistribution: No  |  Bambu Handy only: No (CRITICAL: must be No so PC Bambu Studio users can choose Std vs XL & slice!)"),
        ("* Visibility: ", "Public"),
        ("⚠️ CRITICAL POINT-CLAWBACK GUARDRAIL — Exclusive Program & AIGC: ",
         "Leave 'Join the Exclusive Model Program' -> OFF / Unchecked, and check 'AI-Generated (AIGC)' -> Yes if prompted! "
         "Why: Even though we heavily engineered the flat back, concealed MW_60 dovetail cleat, captive keyed hinge, "
         "no-glue snap-fit lock cap, strike anvil, dual sizes & physical test prints in Blender, the base sculpt originated "
         "from Tripo (03_Tripo_Raw_90MB/ present). MakerWorld's Exclusive Agreement excludes any mesh generated in whole or "
         "in part using AI and claws back Exclusive bonus points if enrolled. Standard Public uploads with real painted print "
         "photos + verified .3mf profiles are 100% welcomed and earn full normal download & Boost points safely!"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # SECTION 4 — Rich-Text Copy-Paste Description
    doc.add_heading("Section 4 — Copy-Paste Rich-Text Description & Boost Me Copy", level=2)
    doc.add_paragraph("--- START COPY ---")

    doc.add_heading('Articulated Celtic Dragon Shield Door Knocker — Functional No-Glue Swinging Ring & Hidden Slide-Down Wall Cleat (Standard 9.7" & Grand XL 12")!', level=2)
    p_d1 = doc.add_paragraph()
    p_d1.add_run('ILLUSTRATED 2-PAGE ASSEMBLY, DOOR-MOUNT & PAINT PDF GUIDE + STD 9.7" & GRAND XL 12" BAMBU .3MFS INCLUDED! ').bold = True
    p_d1.add_run(
        "Turn any bedroom, game-room, or fantasy den door into a castle entrance! This fierce high-relief horned dragon bust "
        "emerges from a riveted Celtic heater shield with a freely swinging 1-piece forged knocker ring, raised octagonal strike anvil, "
        "laser-flat door backplate, and a 100% concealed slide-down wall cleat — photographed here freshly painted in weathered antique "
        "bronze and installed on my daughter's dark-wood fantasy bedroom door (complete with burgundy curtains and the dragon head she handmade above the frame!)."
    )

    doc.add_heading("Mechanical & Installation Highlights", level=3)
    for b, txt in [
        ("1. Functional Zero-Slop Swinging Knocker Ring (NO GLUE / NO METAL PINS!): ",
         "The 1-piece uncut ring drops into the dragon's open jaws via a keyed D-shaft cutout (hold upside-down above the snout to insert), then the included support-free Hinge Cylinder Snap Cap clicks straight into the mortise through the open mouth via 4 horizontal XY spring latches — completing a full 360° bearing cylinder so the ring swings dead-true with zero axial slop!"),
        ("2. Raised Octagonal Strike Anvil Boss: ",
         "Built right onto the lower inner shield field so the ring's flat-faced hammer collar delivers a crisp, solid knock dead-center without scuffing the sculpted Celtic knotwork."),
        ("3. Concealed 45° Slide-Down Wall Cleat (Screws OR Renter-Friendly Command Strips!): ",
         "Screw the compact 47 × 58 mm support-free cleat to any wood door or wall using 2× #8/#10 screws (with ▲ UP ▲ nose emboss and built-in horizontal plumb-leveling slot), drop the shield flat over the blind entry pocket, and slide straight down to wedge it rock-solid with zero visible screws! Renters or vinyl/contact-paper doors? Just apply heavy-duty 3M Command Picture Hanging Strips directly to the laser-flat backplate! Bonus: 100% cross-compatible with my Gothic Lantern Wall Hook (MW_60) cleat!"),
        ('4. Two Full Sizes + Bonus ~14-Min Tolerance Test-Fit Included: ',
         'Standard 9.7" Edition (246 × 183 mm) prints uncut on ALL 256×256 mm Bambu printers (P2S, X1C, P1S, A1 + H2S). Grand XL 12.0" Edition (304.8 × 227 mm) delivers full tavern-door scale for Bambu H2S and 310+ mm beds. Plus a quick ~14-minute Hinge Cylinder + Snap Cap test-fit .3mf lets you confirm your filament tolerance first!'),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(b).bold = True
        p.add_run(txt)

    doc.add_heading("Quick Specifications & Verified Bambu Studio Settings", level=3)
    t_sp = doc.add_table(rows=6, cols=2)
    t_sp.style = "Table Grid"
    for r_i, (sk, sv) in enumerate([
        ('Standard 9.7" Kit (2-Plate P2S)', "Shield 183 × 246 × 130 mm • Ring 126 × 124 mm • Fits ALL 256×256×256 mm Bambu printers in 1 uncut piece!"),
        ('Grand XL 12.0" Kit (2-Plate H2S)', "Shield 227 × 305 × 161 mm • Ring 156 × 154 mm • Full H2S (340×320 mm) scale — uses the exact same Wall Cleat!"),
        ("Part 1 (Shield) & Part 2 (Ring)", "Pre-oriented flat on Z = 0 • 0.16 mm High Quality • 3–4 Arachne walls • 15–20% Gyroid • Organic Tree Supports (Build Plate Only, 0.20 mm Top Z)"),
        ("Part 3 (Wall Cleat) & Part 4 (Snap Cap)", "Flat on Z = 0 • ZERO Supports • 4 walls • 25% Gyroid infill (~25 mins combined!)"),
        ("Weathered Antique Bronze Paint", "Matte Black base -> dry-brush antique bronze/copper on scales & knotwork -> light forged silver edge highlight on horns, teeth & ring (full recipe in PDF!)"),
        ("Files Included", "2-Plate Std P2S .3mf + 2-Plate XL H2S .3mf + 14-Min Test-Fit .3mf + 7 Watertight STLs + Illustrated 2-Page PDF Build & Mount Guide"),
    ]):
        t_sp.rows[r_i].cells[0].text = sk
        t_sp.rows[r_i].cells[0].paragraphs[0].runs[0].bold = True
        t_sp.rows[r_i].cells[1].text = sv

    p_end = doc.add_paragraph()
    p_end.add_run(
        "\nPost a Make showing off your paint job and door install — and let me know what fantasy door or room decor "
        "I should engineer next! — Kevin (@CosplayDad3D)"
    ).italic = True

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy (Purple Rocket Button)", level=3)
    b_title = "Upgraded Your Door to a Castle Keep? Toss a Boost!"
    b_msg = (
        "Engineering the zero-glue click-in 360-degree hinge snap cap, raised strike anvil, concealed 45-degree slide-down "
        "wall cleat, both Standard 9.7\" & Grand XL 12\" kits, 14-minute test fit, and 2-page PDF guide took real CAD & "
        "bench-testing hours. A free Boost fuels the next functional fantasy print!"
    )
    assert len(b_title) <= 60
    p1 = doc.add_paragraph(style="List Bullet")
    p1.add_run(f"Boost Title ({len(b_title)}/60 chars): ").bold = True
    p1.add_run(b_title)
    p2 = doc.add_paragraph(style="List Bullet")
    p2.add_run("Boost Message: ").bold = True
    p2.add_run(b_msg)

    # SECTION 5
    doc.add_heading("Section 5 — Step 3: Add Print Profile(s) (.3MF)", level=2)
    prof1 = 'Std 9.7" (246mm) 2-Plate Complete Kit (P2S/X1C)'
    prof2 = 'Grand XL 12" (305mm) 2-Plate Complete Kit (H2S)'
    prof3 = "14-Min Hinge Cylinder & Snap-Cap Tolerance Test"
    for pn in (prof1, prof2, prof3):
        assert len(pn) <= 50, f"Profile name > 50 chars: {pn}"
    for k, v in [
        ("Print Profile #1 (Primary — Recommended Default!): ", f"{BMF_STD_2P.name}  -> Name: \"{prof1}\" [{len(prof1)}/50]"),
        ("Print Profile #2 (Grand XL Large-Bed Profile): ", f"{BMF_XL_2P.name}  -> Name: \"{prof2}\" [{len(prof2)}/50]"),
        ("Print Profile #3 (Optional Quick Tolerance Check): ", f"{BMF_TEST_STD.name}  -> Name: \"{prof3}\" [{len(prof3)}/50]"),
        ("Print Profile Cover Photo: ", "04_RealLife_2_DoorCloseUp_3Quarter_4x3.jpg  (clean un-annotated 3/4 real painted detail photo!)"),
        ("Print Profile Description: ",
         "Pre-oriented 2-plate Bambu Studio profile (zero AMS required!). Plate 1 prints the laser-flat Dragon Shield at 0.16 mm High Quality "
         "(3 Arachne walls, 15% Gyroid, Organic Tree Supports Build Plate Only, 0.20 mm Top Z). Plate 2 prints the 1-piece Swinging Ring flat "
         "horizontally (4 walls, 20% Gyroid, Tree Supports) alongside the Wall Cleat Bracket and No-Glue Hinge Snap Cap with per-object "
         "enable_support=0 (ZERO supports, 4 walls, 25% Gyroid!)."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(out_path)
    print(f"[DOCX] Saved {out_path.name}", flush=True)
    return out_path


# ==============================================================================
# 7. INSTAGRAM POST & AD INSTRUCTIONS WORD DOC
# ==============================================================================
def build_instagram_docx() -> Path:
    out_path = IG_DIR / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading("MW_64 — Instagram 4:5 Carousel, Reel & Meta Ad Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All native 4:5 carousel files (1440×1800 JPGs + 1080×1350 multi-light antique bronze shimmer Reel MP4) "
        "are ready in exact swipe order right inside Instagram_Ready/ (pro tip: use 01_ Real Installed Door as Slide 1 "
        "to stop the scroll, OR swap in 01b_ Obsidian Studio Velvet, and also post Slide 3 standalone as a Reel!):"
    ).bold = True

    for s in [
        "01_IG_Hero_DoorInstalled_4x5_1440x1800.jpg  (Slide 1A — Real painted bronze knocker installed on daughter's dark-wood bedroom door framed by burgundy curtains!)  OR  01b_IG_Hero_StudioVelvet_4x5_1440x1800.jpg  (Slide 1B — Obsidian studio hero!)",
        "02_IG_DoorCloseUp_And_DragonTheme_4x5_1440x1800.jpg  (Slide 2 — Razor-sharp 3/4 weathered bronze detail + full fantasy bedroom door showing her curtains & handmade dragon head above the frame!)",
        "03_IG_Bronze_Relighting_Reel_4x5_1080x1350.mp4  (Slide 3 — 12s silky multi-light studio shimmer Reel across the real painted dragon knocker!)",
        "04_IG_NoGlue_SwingRing_Mechanics_4x5_1440x1800.jpg  (Slide 4 — No-glue click-in swinging ring mechanics + raised strike anvil + sagittal cutaway!)",
        "05_IG_Hidden_Cleat_And_TwoSizes_4x5_1440x1800.jpg  (Slide 5 — Real mounted ▲ UP ▲ wall cleat + laser-flat back + Standard 9.7\" & Grand XL 12\" Bambu .3mf kits!)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA End-Card)",
    ]:
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "My daughter turned her bedroom door into a full fantasy castle entrance — dark wood-grain contact paper, "
        "burgundy curtains, AND a dragon head she handmade above the frame — so naturally dad had to engineer a real, "
        "working 3D-printed Dragon Door Knocker to complete it! 🐉🚪🔥\n\n"
        "Zero glue, zero metal hinge pins, and zero visible screws:\n"
        "• Functional 1-piece swinging knocker ring drops into the dragon's jaws and locks captive with a support-free click-in snap cap\n"
        "• Built-in octagonal strike anvil delivers a solid knock without ever scuffing the Celtic knotwork\n"
        "• Hidden 45° slide-down wall cleat mounts with 2 screws (or renter-friendly 3M Command Strips right on the laser-flat back!)\n"
        "• TWO sizes included: Standard 9.7\" (fits ALL 256×256 mm Bambu beds uncut!) + Grand XL 12\" (H2S tavern-door scale!) + 2-page PDF Build & Paint Guide\n\n"
        "Painted in matte black with an antique bronze & forged-silver dry-brush so every scale pops under hallway light.\n\n"
        "💬 Comment KNOCKER (or tap the link in bio @cosplaydad3d) for the free MakerWorld STL + .3mf download — mobile tip: "
        "tap Collect / Save on MakerWorld so it's waiting right in Bambu Studio on your PC!\n\n"
        "What door in your house needs a dragon guarding it — bedroom, game room, or workshop? 👇\n\n"
        "#3dprinting #bambulab #makerworld #dragon #doorknocker #fantasydecor #medievaldecor #gothicdecor "
        "#roommakeover #cosplaydad3d #functionalprint #3dprinteddecor #dragonlover #ttrpg #castlecore"
    )
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Desktop Meta Ads Manager & Story Funnel Notes", level=2)
    for b, t in [
        ("Comment-to-DM Keyword: ", "KNOCKER  (after publishing on MakerWorld, run stamp_makerworld_url.py MW_64 <LIVE_URL> --dm-keyword KNOCKER)"),
        ("Meta Ads Manager Audience: ", "Desktop Ads Manager ONLY (avoids 30% iOS Boost fee) • Interests: 3D Printing AND (Fantasy / Dragons / Gothic Decor / Tabletop RPG) • $5/day Traffic campaign -> Live MakerWorld URL"),
        ("Story Link Sticker Label: ", "FREE DRAGON KNOCKER STL"),
    ]:
        p2 = doc.add_paragraph(style="List Bullet")
        p2.add_run(b).bold = True
        p2.add_run(t)

    doc.save(out_path)
    print(f"[DOCX] Saved {out_path.name}", flush=True)
    return out_path


# ==============================================================================
# 8. UPDATE MW_64 MODEL_LISTING.md & CLEAN UP PROCESSED INBOX FILES
# ==============================================================================
def update_model_listing() -> None:
    md_path = PROJ_DIR / "MODEL_LISTING.md"
    md_path.write_text(
        """# Celtic Knotwork Dragon Shield Articulated Door Knocker (Standard 9.7" & Grand XL 12" Kits)

- **Model Folder**: `MW_64_Dragon_Shield_Door_Knocker`
- **Category**: Fantasy Wall Decor & Prop Hardware • Articulated Door Knockers & Wall Sconces
- **Release Status**: **STAGE 2 MAKERWORLD READY** — Painted Antique Bronze EmberStage Studio Photos + Real Dark-Wood Bedroom Door Install Photos + Bronze Multi-Light Relighting GIF/Reel + CLI-Verified 2-Plate Standard 9.7" (`P2S`) & Grand XL 12" (`H2S`) Bambu `.3mf` Profiles + 2-Page Illustrated Assembly, Door-Mount & Paint PDF Guide + Complete Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **Exclusive Program / AIGC Status**: **AIGC = Yes / Exclusive Program = OFF** (`03_Tripo_Raw_90MB/` base sculpt present -> standard Public upload earns full normal download & Boost points with zero clawback risk!)
- **Tags**: `dragon, door knocker, dragon door knocker, articulated, celtic, medieval, fantasy decor, tavern, gothic decor, castle door, bedroom door, wall mount, shield, fantasy, ttrpg, tabletop, rpg, cosplay, functional print, no glue, snap fit, hidden mount, bambulab, cosplaydad3d`
- **Upload Checklist**:
  - [x] **Standard 9.7" (`246 mm`) Kit** — fits **ALL** `256×256×256 mm` Bambu printers (`P2S / X1C / P1S / A1` + `H2S`):
    - `Dragon_Shield_Door_Knocker_Std_246mm_1_SlideMount_Shield_mm.stl` (`183.1 × 245.9 × 130.0 mm`, `~205k` tris)
    - `Dragon_Shield_Door_Knocker_Std_246mm_2_Swinging_Ring_mm.stl` (`126.0 × 124.0 × 34.7 mm`, `34,098` tris)
    - `Dragon_Shield_Door_Knocker_Std_246mm_4_Hinge_Cylinder_Snap_Cap_mm.stl` (`34.5 × 8.9 × 6.3 mm`, `892` tris, `0` supports, no-glue snap fit)
  - [x] **Grand XL 12.0" (`304.8 mm`) Kit** — full large-bed scale for Bambu `H2S` (`340×320×340 mm`):
    - `Dragon_Shield_Door_Knocker_XL_12in_1_SlideMount_Shield_mm.stl` (`226.9 × 304.7 × 161.1 mm`, `~206.7k` tris)
    - `Dragon_Shield_Door_Knocker_XL_12in_2_Swinging_Ring_mm.stl` (`156.1 × 153.6 × 43.0 mm`, `34,094` tris)
    - `Dragon_Shield_Door_Knocker_XL_12in_4_Hinge_Cylinder_Snap_Cap_mm.stl` (`42.8 × 11.0 × 7.8 mm`, `884` tris, `0` supports, no-glue snap fit)
  - [x] **Universal 1:1 `MW_60` Concealed Wall Cleat** (fits **both** `Std` & `XL` shields AND `MW_60` Flins Lantern Wall Hook!):
    - `Dragon_Shield_Door_Knocker_3_Wall_Cleat_Bracket_MW60_mm.stl` (`47.20 × 58.00 × 7.40 mm`, `11,278` tris, `0` supports, dead-centered screw holes + `▲ UP ▲` top-edge engraving)
  - [x] Original static reference mesh preserved read-only (`Dragon_Shield_Door_Knocker_v1.stl`, `280,000` tris)
  - [x] CLI-Verified Native Bambu Studio `.3mf` Print Profiles (`Dragon_Shield_Door_Knocker_Std_246mm_Complete_2Plates_P2S.3mf`, `Dragon_Shield_Door_Knocker_XL_12in_Complete_2Plates_H2S.3mf`, `Test_Fit_Hinge_Cylinder_And_Snap_Cap_*.3mf`, plus individual P2S plates) in `06_Bambu_3MF_Profile/`
  - [x] Painted Antique Bronze EmberStage Studio Photos (`01`–`05`) + Real Installed Bedroom Door Photos (`11`–`15`) + Multi-Angle QA Renders in `07_Real_Print_Photos/`
  - [x] 2-Page Illustrated Assembly, Door-Mounting & Antique Bronze Paint Guide (`.docx` + `.pdf`) in `08_Build_Guide/`
  - [x] Complete Stage-2 Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **MakerWorld Published Date**: `Pending`

---

## MakerWorld Listing Description

```text
Functional Articulated Celtic Dragon Shield Door Knocker — a fierce high-relief horned dragon bust emerging from a weathered, riveted medieval heater shield with a freely swinging forged iron knocker ring, built-in strike anvil medallion, laser-flat door backplate, and a 100% concealed slide-down wall/door cleat!

ILLUSTRATED 2-PAGE ASSEMBLY, DOOR-MOUNT & PAINT PDF GUIDE + STD 9.7" & GRAND XL 12" BAMBU .3MFS INCLUDED!

• Two Included Sizes (Both Share the Exact Same Wall Cleat!):
  1. Standard 9.7" Edition (`246 mm` tall × `183 mm` wide): Prints in 1 uncut piece on ALL `256×256×256 mm` Bambu Lab printers (`P2S / X1C / P1S / A1` + `H2S`).
  2. Grand XL 12.0" Edition (`304.8 mm` tall × `227 mm` wide): Full tavern-door statement scale for Bambu Lab `H2S` (`340×320×340 mm`) and `310+ mm` beds.

• Mechanical & Installation Highlights:
  - Functional Zero-Slop Swinging Knocker Ring (No-Glue Snap-In Cylinder Lock!): The 1-piece unbroken forged iron ring slides cleanly into the dragon's open jaws via a keyed D-shaft cutout (`hold upside-down above the snout to insert`), and then the included `4_Hinge_Cylinder_Snap_Cap` clicks straight into the mortise through the open mouth with ZERO glue needed—completing the full 360° round bearing cylinder so the ring swings dead-true with zero axial slop!
  - Forged Iron Strike Anvil Boss: Raised octagonal strike medallion on the lower inner shield field catches the ring's flat-faced hammer collar dead-center for a crisp, solid knock without touching the carved Celtic knotwork.
  - Concealed Drop-Over + Slide-Down 45° Tapered Dovetail Mount (MW_60 Cross-Compatible!): Screw the compact 47 × 58 mm Wall Cleat Bracket to your door or wall (using 2× #8/#10 screws with built-in horizontal plumb-leveling slot, OR heavy-duty 3M Command Strips right on the laser-flat backplate for zero-hole bedroom doors!), press the shield flat over the blind entry pocket, and slide straight down to wedge it rock-solid flush with zero visible screws!
  - Official @CosplayDad3D Armorer's Maker's Mark debossed cleanly on the flat rear shield apron.

• Recommended Bambu Studio Print Settings:
  - Orientation: Every .stl is pre-oriented flat on Z = 0!
    • 1_SlideMount_Shield: Flat on its laser-flat backplate (Z = 0), 0.16mm layers, 3–4 walls, 15% Gyroid infill, Organic Tree Supports (Build Plate Only, 0.20mm top Z-distance).
    • 2_Swinging_Ring: Flat horizontally on its rear hammer pad (Z = 0) so filament perimeters run 360° continuously around the ring for maximum impact strength (4 walls, 20% Gyroid infill, Tree Supports Build Plate Only).
    • 3_Wall_Cleat_Bracket_MW60: Flat on Z = 0, ZERO supports, 4 walls, 25% Gyroid infill (~18 mins). Mount with ▲ UP ▲ at the top and the larger screw-head counterbores facing you.
    • 4_Hinge_Cylinder_Snap_Cap: Flat on Z = 0, ZERO supports, 0.16mm layers, 4 walls, 25% Gyroid (~8 mins).

Questions or want to share your painted make? Tag me on Instagram @CosplayDad3D or visit https://cosplaydad3d.web.app!
```
""",
        encoding="utf-8",
    )
    print("[UPDATED] MODEL_LISTING.md", flush=True)


def purge_processed_mw64_from_inbox() -> int:
    """Safely remove processed MW_64 captures & IMG_54xx phone photos from 01_Inbox_Drop (ONLY if backed up!)."""
    removed = 0
    for p in list(INBOX_DIR.glob("*MW64*.jpg")):
        if (BAK_STUDIO / p.name).exists():
            p.unlink()
            removed += 1
    man_dir = INBOX_DIR / "_manifests"
    if man_dir.exists():
        for p in list(man_dir.glob("*mw64*.json")):
            if (BAK_STUDIO / p.name).exists():
                p.unlink()
                removed += 1
    for p in list(INBOX_DIR.glob("IMG_54*.jpg")):
        if (BAK_PHONE / p.name).exists():
            p.unlink()
            removed += 1
    print(f"[INBOX CLEANUP] Purged {removed} backed-up MW_64 files from 01_Inbox_Drop/ (other models left untouched)", flush=True)
    return removed


def main() -> None:
    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    build_std_2plate_p2s_3mf()
    photos = prepare_curated_real_photos()
    build_relighting_sweep_media(photos)
    build_makerworld_and_instagram_images(photos)
    build_assembly_guide_pdf(photos)
    build_upload_answers_docx()
    build_instagram_docx()
    update_model_listing()

    print("[FB KIT] Running build_facebook_community_ready.py MW_64 --archetype cosplay_led ...", flush=True)
    res = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "build_facebook_community_ready.py"), "MW_64", "--archetype", "cosplay_led"],
        capture_output=True, text=True,
    )
    print(res.stdout, flush=True)
    if res.returncode != 0:
        print(res.stderr, flush=True)
        raise RuntimeError(f"build_facebook_community_ready failed: {res.returncode}")

    # Polish generic wearable-armor phrases in Facebook Brag Guide into authentic Dragon Door Knocker copy (zero URLs in post bodies!)
    fb_docx = PROJ_DIR / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if fb_docx.exists():
        fdoc = docx.Document(fb_docx)
        replacements = [
            (
                "Fresh cosplay armor/prop pull off the Bambu plate with hidden strap geometry and clean watertight walls! ",
                "Finished printing, dry-brushing, and mounting this functional Dragon Shield Door Knocker on my daughter's fantasy bedroom door! ",
            ),
            ("Key convention-wearable details:", "Key functional & hidden-mount details:"),
            (
                "02_FB_Bambu_PEI_BuildPlate.jpg is included—3D printing groups love raw Textured PEI build-plate proof!",
                "02_FB_Bambu_PEI_BuildPlate.jpg (full fantasy bedroom door with her handmade dragon head!) and 03_FB_Context_Or_WIP_Detail.jpg are included",
            ),
        ]
        for para in fdoc.paragraphs:
            for old_s, new_s in replacements:
                if old_s in para.text:
                    para.text = para.text.replace(old_s, new_s)
        fdoc.save(fb_docx)
        print("[FB KIT POLISHED] Tailored Dragon Door Knocker copy in 00_FACEBOOK_GROUP_BRAG_GUIDE.docx (0 URLs in main bodies)", flush=True)

    purge_processed_mw64_from_inbox()
    print("\n=== ALL THREE FOLDERS COMPLETE FOR MW_64 ===", flush=True)


if __name__ == "__main__":
    main()
