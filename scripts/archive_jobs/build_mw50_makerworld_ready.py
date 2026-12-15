#!/usr/bin/env python3
"""
Builds the Complete Stage-2 Three-Folder Distribution Package for
`MW_50AL_Cyberpunk_SciFi_Circuit_Conduit_Bracer`:
  1. Verified Native Bambu Studio P2S 2-Plate `.3mf` Profile (`06_Bambu_3MF_Profile/`)
     - Plate 1: `Slim2p5mm_StrapSlots_mm.stl` (Built-In 1-Inch Strap Slots)
     - Plate 2: `Slim2p5mm_Clean_mm.stl` (Clean Smooth Rim)
     (Strictly READ-ONLY on all locked MW_50AL .stl files — zero mesh writes!)
  2. Illustrated 2-Page Sizing, 1-Inch Strapping & Print Guide (`.docx` + `.pdf` via Word COM)
     in `08_Build_Guide/` and copied into `MakerWorld_Ready/`.
  3. Flat Numbered `MakerWorld_Ready/` Folder (`00_` upload answers docx, `01_`–`02_` covers,
     `03_`–`05b_` clean un-annotated real photos, `06_`–`09_` 2400x1800 4:3 story/callout slides
     featuring the Blender Cycles forearm + 1-inch straps render, `10_` Rule-D optical-flow
     front show-face pendulum GIF + MP4, `11_DOC_` PDF Guide, `.3mf`, and read-only STL copies).
  4. Native `1440x1800` 4:5 `Instagram_Ready/` Carousel + Pendulum Reel MP4 + `.docx` Guide.
  5. Clean Un-Annotated `Facebook_And_Community_Ready/` Brag Kit via `build_facebook_community_ready.py`.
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
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_50AL_Cyberpunk_SciFi_Circuit_Conduit_Bracer"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
PHOTOS_DIR = PROJ_DIR / "07_Real_Print_Photos"
DOCS_DIR = PROJ_DIR / "08_Build_Guide"
RENDERS_DIR = PROJ_DIR / "04_Blender_Working" / "_mw50_mwr_renders"
MW_DIR = PROJ_DIR / "MakerWorld_Ready"
IG_DIR = PROJ_DIR / "Instagram_Ready"
IG_SRC_DIR = IG_DIR / "_EmberStage_4x5_Sources"

STL_SLOTS = STL_DIR / "Cyberpunk_SciFi_Circuit_Conduit_Bracer_Slim2p5mm_StrapSlots_mm.stl"
STL_CLEAN = STL_DIR / "Cyberpunk_SciFi_Circuit_Conduit_Bracer_Slim2p5mm_Clean_mm.stl"
OUT_3MF = BMF_DIR / "Cyberpunk_SciFi_Circuit_Conduit_Bracer_2Plate_P2S.3mf"

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

# Cyberpunk Titanium + MakerWorld Emerald + Warm Gold + Electric Cyan Palette
C_EMERALD = (20, 202, 118)
C_GOLD = (232, 179, 86)
C_CYAN = (66, 206, 245)
C_VELVET = (8, 10, 14)
C_CARD = (13, 17, 24)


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
        band = max(18, int(h * 0.07))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + dy] = bg * (1.0 - t) + arr[pt + dy] * t
    if pb > 0:
        band = max(18, int(h * 0.07))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + h - 1 - dy] = bg * (1.0 - t) + arr[pt + h - 1 - dy] * t
    if ps > 0:
        band_x = max(18, int(w * 0.06))
        for dx in range(band_x):
            t = dx / float(band_x)
            t = t * t * (3.0 - 2.0 * t)
            arr[:, ps + dx] = bg * (1.0 - t) + arr[:, ps + dx] * t
            arr[:, ps + w - 1 - dx] = bg * (1.0 - t) + arr[:, ps + w - 1 - dx] * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_top_scrim(im: Image.Image, frac=0.28, opacity=0.88) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((frac - yy) / (frac * 0.56), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[8.0, 10.0, 14.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_bottom_scrim(im: Image.Image, start_frac=0.84, opacity=0.84) -> Image.Image:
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
    top_scrim_frac: float = 0.27,
    pill_accent: tuple[int, int, int] = C_EMERALD,
) -> Image.Image:
    w, h = im.size
    work = apply_top_scrim(im, frac=top_scrim_frac, opacity=0.88)
    if bottom_pills:
        work = apply_bottom_scrim(work, start_frac=0.85, opacity=0.82)
    work = work.convert("RGBA")

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # Top safe margin >= 5.5% (MakerWorld UI badge clearance!)
    top_y = int(round(h * 0.056))
    is_tall = h > w

    # 1. Top Emerald Stadium Pill Badge
    b_sz = int(round(w * (0.024 if is_tall else 0.0175)))
    f_badge = load_din(b_sz, 700, 86)
    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(b_sz * 1.15), int(b_sz * 0.44)
    pw, ph = bw + 2 * pad_x, bh + 2 * pad_y
    px0 = (w - pw) // 2
    od.rounded_rectangle([px0, top_y, px0 + pw, top_y + ph], radius=ph // 2, fill=(*pill_accent, 255))
    od.text((px0 + pad_x - bb[0], top_y + pad_y - bb[1]), badge_text, font=f_badge, fill=(7, 22, 16, 255))

    # 2. Giant Pure-White Headline (auto-fit <= 89% width)
    t_sz = int(round(w * (0.076 if is_tall else 0.062)))
    while t_sz > 48:
        f_title = load_din(t_sz, 700, 82)
        tb = f_title.getbbox(title_text)
        if (tb[2] - tb[0]) <= int(w * 0.89):
            break
        t_sz -= 4
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    ty = top_y + ph + int(h * 0.016)
    tx = (w - tw) // 2 - tb[0]

    # Soft blurred drop shadow layer
    sh_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(sh_layer)
    sh_draw.text((tx, ty - tb[1] + 5), title_text, font=f_title, fill=(0, 0, 0, 210))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=9))
    work = Image.alpha_composite(work, sh_layer)
    od.text((tx, ty - tb[1]), title_text, font=f_title, fill=(250, 252, 255, 255))

    # 3. Gold Subheadline (auto-fit <= 89% width)
    s_sz = int(round(w * (0.032 if is_tall else 0.025)))
    while s_sz > 24:
        f_sub = load_din(s_sz, 700, 86)
        sb = f_sub.getbbox(sub_text)
        if (sb[2] - sb[0]) <= int(w * 0.89):
            break
        s_sz -= 2
    sw, sh_h = sb[2] - sb[0], sb[3] - sb[1]
    sy = ty + th + int(h * 0.014)
    sx = (w - sw) // 2 - sb[0]
    od.text((sx, sy - sb[1] + 2), sub_text, font=f_sub, fill=(0, 0, 0, 180))
    od.text((sx, sy - sb[1]), sub_text, font=f_sub, fill=(*C_GOLD, 255))

    # 4. Bottom Dark-Glass Feature Pills (safe >= 5.5% from bottom)
    if bottom_pills:
        p_sz = int(round(w * (0.023 if is_tall else 0.0175)))
        f_p = load_din(p_sz, 700, 86)
        gap = int(w * 0.016)
        specs = []
        total_w = 0
        for txt in bottom_pills:
            pb = f_p.getbbox(txt)
            pw_i = (pb[2] - pb[0]) + int(p_sz * 1.9)
            ph_i = (pb[3] - pb[1]) + int(p_sz * 0.95)
            specs.append((txt, pb, pw_i, ph_i))
            total_w += pw_i
        total_w += gap * (len(specs) - 1)
        cur_x = (w - total_w) // 2
        bot_y = int(round(h * 0.942)) - specs[0][3]
        for idx, (txt, pb, pw_i, ph_i) in enumerate(specs):
            bdr = C_EMERALD if idx == 0 else (C_CYAN if idx == 1 else C_GOLD)
            od.rounded_rectangle([cur_x, bot_y, cur_x + pw_i, bot_y + ph_i], radius=ph_i // 2, fill=(10, 14, 21, 224), outline=(*bdr, 235), width=3)
            od.text((cur_x + (pw_i - (pb[2] - pb[0])) // 2 - pb[0], bot_y + (ph_i - (pb[3] - pb[1])) // 2 - pb[1]), txt, font=f_p, fill=(244, 248, 255, 255))
            cur_x += pw_i + gap

    return Image.alpha_composite(work, ov).convert("RGB")


def draw_label_pill(
    im: Image.Image,
    cx: int,
    cy: int,
    text: str,
    border_rgb: tuple[int, int, int] = C_EMERALD,
    size: int = 30,
) -> Image.Image:
    work = im.convert("RGBA")
    ov = Image.new("RGBA", work.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    f = load_din(size, 700, 86)
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pw, ph = tw + int(size * 1.55), th + int(size * 0.78)
    x0, y0 = int(cx - pw // 2), int(cy - ph // 2)
    od.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph // 2, fill=(10, 14, 20, 236), outline=(*border_rgb, 248), width=3)
    od.text((x0 + (pw - tw) // 2 - bb[0], y0 + (ph - th) // 2 - bb[1]), text, font=f, fill=(246, 250, 255, 255))
    return Image.alpha_composite(work, ov).convert("RGB")


def draw_callout_cards(im: Image.Image, callouts: list[dict]) -> Image.Image:
    """
    Two-pass non-crossing radial callouts per MAKERWORLD_READY_PLAYBOOK:
      Pass 1: dogleg leader lines + target bullseyes
      Pass 2: rounded dark-glass callout cards
    Each callout dict: {target:(tx,ty), box:(x0,y0,x1,y1), elbow:(ex,ey), title:str, sub:str, accent:(r,g,b)}
    """
    w, h = im.size
    work = im.convert("RGBA")
    line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_t = load_din(30, 700, 84)
    f_s = load_din(22, 600, 88)

    for c in callouts:
        tx, ty = c["target"]
        x0, y0, x1, y1 = c["box"]
        ex, ey = c["elbow"]
        acc = c["accent"]
        # Anchor line on nearest vertical edge of box
        ax = x0 if tx < x0 else (x1 if tx > x1 else (x0 + x1) // 2)
        ay = (y0 + y1) // 2
        ld.line([(ax, ay), (ex, ey), (tx, ty)], fill=(0, 0, 0, 175), width=8)
        ld.line([(ax, ay), (ex, ey), (tx, ty)], fill=(*acc, 245), width=4)
        ld.ellipse([tx - 13, ty - 13, tx + 13, ty + 13], fill=(10, 14, 20, 235), outline=(*acc, 255), width=4)
        ld.ellipse([tx - 5, ty - 5, tx + 5, ty + 5], fill=(250, 252, 255, 255))

        pd.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(10, 14, 21, 238), outline=(*acc, 245), width=3)
        tb = f_t.getbbox(c["title"])
        sb = f_s.getbbox(c["sub"])
        pad_l = 20
        pd.text((x0 + pad_l - tb[0], y0 + 16 - tb[1]), c["title"], font=f_t, fill=(248, 251, 255, 255))
        pd.text((x0 + pad_l - sb[0], y0 + 54 - sb[1]), c["sub"], font=f_s, fill=(*acc, 255))

    work = Image.alpha_composite(work, line_layer)
    work = Image.alpha_composite(work, pill_layer)
    return work.convert("RGB")


# ==============================================================================
# 1. VERIFIED NATIVE BAMBU STUDIO P2S 2-PLATE .3MF PROFILE
# ==============================================================================
def build_mw50_bambu_3mf() -> Path:
    import trimesh

    BMF_DIR.mkdir(parents=True, exist_ok=True)
    bed_w, bed_h, bed_z = 256.0, 256.0, 256.0
    plate_stride_x = 311.55
    m_json = BBL_PROFILES / "machine" / "Bambu Lab P2S 0.4 nozzle.json"
    p_json = BBL_PROFILES / "process" / "0.16mm High Quality @BBL P2S.json"
    f_json = BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL P2S.json"

    plates_spec = [
        (
            "Plate 1 - 1-Inch Strap-Slots Bracer (215mm)",
            [(STL_SLOTS, "Cyberpunk_Circuit_Bracer_1Inch_StrapSlots_215mm", 128.0, 128.0, {})],
        ),
        (
            "Plate 2 - Clean Smooth-Rim Bracer (215mm)",
            [(STL_CLEAN, "Cyberpunk_Circuit_Bracer_Clean_Rim_215mm", 128.0, 128.0, {})],
        ),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        indexed_stls: list[Path] = []
        idx_target: dict[str, tuple[int, float, float, str]] = {}
        seq = 0
        for p_idx, (p_name, p_layout) in enumerate(plates_spec, start=1):
            for stl_path, clean_lbl, tx, ty, _ in p_layout:
                m = trimesh.load(stl_path, force="mesh")
                w = float(m.bounds[1][0] - m.bounds[0][0])
                h = float(m.bounds[1][1] - m.bounds[0][1])
                hz = float(m.bounds[1][2] - m.bounds[0][2])
                assert tx - w / 2 >= 3.0 and tx + w / 2 <= bed_w - 3.0
                assert ty - h / 2 >= 3.0 and ty + h / 2 <= bed_h - 3.0
                assert hz <= bed_z - 3.0
                key_name = f"item_{seq:02d}_{clean_lbl}.stl"
                cp_path = tmp / key_name
                cp_path.write_bytes(stl_path.read_bytes())
                indexed_stls.append(cp_path)
                idx_target[key_name] = (p_idx, tx, ty, clean_lbl)
                idx_target[cp_path.stem] = (p_idx, tx, ty, clean_lbl)
                seq += 1

        raw_3mf = tmp / "raw.3mf"
        print("[3MF] Launching bambu-studio --export-3mf (step 1)...", flush=True)
        subprocess.run(
            [
                str(BAMBU_BIN),
                "--load-settings", f"{m_json};{p_json}",
                "--load-filaments", str(f_json),
                "--export-3mf", str(raw_3mf),
                *[str(p) for p in indexed_stls],
            ],
            check=True, capture_output=True, text=True, timeout=60,
        )
        print("[3MF] Raw 3MF exported, injecting 2-plate native config...", flush=True)

        ET.register_namespace("", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
        ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
        ET.register_namespace("p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

        with zipfile.ZipFile(raw_3mf, "r") as zin:
            cfg = json.loads(zin.read("Metadata/project_settings.config").decode("utf-8"))
            cfg["curr_bed_type"] = "Textured PEI Plate"
            cfg["layer_height"] = "0.16"
            cfg["initial_layer_print_height"] = "0.2"
            cfg["wall_loops"] = "3"
            cfg["wall_generator"] = "arachne"
            cfg["detect_thin_wall"] = "1"
            cfg["brim_type"] = "outer_only"
            cfg["brim_width"] = "5"
            cfg["enable_support"] = "1"
            cfg["support_type"] = "tree(auto)"
            cfg["support_on_build_plate_only"] = "1"
            cfg["support_top_z_distance"] = "0.2"
            cfg["enable_prime_tower"] = "0"
            cfg["sparse_infill_density"] = "15%"
            cfg["sparse_infill_pattern"] = "gyroid"
            cfg["filament_colour"] = ["#6A7280"]
            cfg["filament_type"] = ["PLA"]

            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))
            oid_to_target: dict[str, tuple[int, float, float]] = {}
            for obj_el in ms_root.findall("object"):
                oid = obj_el.attrib["id"]
                clean_label = ""
                for md in obj_el.findall("metadata"):
                    if md.attrib.get("key") == "name":
                        p_idx, tx, ty, clean_label = idx_target[md.attrib["value"]]
                        md.set("value", clean_label)
                        oid_to_target[oid] = (p_idx, tx, ty)
                        break
                part_el = obj_el.find("part")
                if part_el is not None and clean_label:
                    for pmd in part_el.findall("metadata"):
                        if pmd.attrib.get("key") in ("name", "source_file"):
                            pmd.set("value", f"{clean_label}.stl")

            inst_by_oid: dict[str, ET.Element] = {}
            for pl in list(ms_root.findall("plate")):
                for inst in list(pl.findall("model_instance")):
                    for imd in inst.findall("metadata"):
                        if imd.attrib.get("key") == "object_id":
                            inst_by_oid[imd.attrib["value"]] = inst
                            break
                ms_root.remove(pl)

            asm_el = ms_root.find("assemble")
            asm_idx = list(ms_root).index(asm_el) if asm_el is not None else len(list(ms_root))
            for p_idx, (p_title, _) in enumerate(plates_spec, start=1):
                pl_el = ET.Element("plate")
                for mk, mv in [
                    ("plater_id", str(p_idx)),
                    ("plater_name", p_title),
                    ("locked", "false"),
                    ("filament_map_mode", "Auto For Flush"),
                    ("thumbnail_file", f"Metadata/plate_{p_idx}.png"),
                    ("thumbnail_no_light_file", f"Metadata/plate_no_light_{p_idx}.png"),
                    ("top_file", f"Metadata/top_{p_idx}.png"),
                    ("pick_file", f"Metadata/pick_{p_idx}.png"),
                ]:
                    ET.SubElement(pl_el, "metadata", {"key": mk, "value": mv})
                for oid, (t_pidx, _, _) in oid_to_target.items():
                    if t_pidx == p_idx and oid in inst_by_oid:
                        pl_el.append(inst_by_oid[oid])
                ms_root.insert(asm_idx + p_idx - 1, pl_el)

            if asm_el is None:
                asm_el = ET.SubElement(ms_root, "assemble")
            else:
                for child in list(asm_el):
                    asm_el.remove(child)

            root_xml = ET.fromstring(zin.read("3D/3dmodel.model").decode("utf-8"))
            for meta in root_xml.findall("m:metadata", ns):
                if meta.attrib.get("name") == "Title":
                    meta.text = "Cyberpunk Circuit Conduit Cosplay Bracer (215mm)"
                elif meta.attrib.get("name") == "Designer":
                    meta.text = "@CosplayDad3D"

            comp_offsets: dict[str, tuple[float, float, float]] = {}
            res_el = root_xml.find("m:resources", ns)
            for obj_el in res_el.findall("m:object", ns):
                oid = obj_el.attrib["id"]
                comp = obj_el.find("m:components/m:component", ns)
                if comp is not None and "transform" in comp.attrib:
                    tf = [float(x) for x in comp.attrib["transform"].split()]
                    comp_offsets[oid] = (tf[9], tf[10], tf[11])
                else:
                    comp_offsets[oid] = (0.0, 0.0, 0.0)

            for item in root_xml.findall("m:build/m:item", ns):
                oid = item.attrib["objectid"]
                p_idx, tx, ty = oid_to_target[oid]
                cx, cy, cz = comp_offsets[oid]
                wx = tx + (p_idx - 1) * plate_stride_x
                tf = [float(x) for x in item.attrib["transform"].split()]
                tz = tf[11] if len(tf) == 12 else 0.0
                item.set("transform", f"1 0 0 0 1 0 0 0 1 {wx - cx:.5f} {ty - cy:.5f} {tz:.5f}")
                item.set("printable", "1")
                ET.SubElement(
                    asm_el, "assemble_item",
                    {"object_id": oid, "instance_id": "0", "transform": f"1 0 0 0 1 0 0 0 1 {tx - cx:.5f} {ty - cy:.5f} {tz + cz:.5f}", "offset": "0 0 0"},
                )

            staged_3mf = tmp / "staged.3mf"
            fil_seq = {f"plate_{i}": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []} for i in (1, 2)}
            with zipfile.ZipFile(staged_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                zout.writestr("3D/3dmodel.model", ET.tostring(root_xml, encoding="utf-8", xml_declaration=True))
                zout.writestr("Metadata/model_settings.config", ET.tostring(ms_root, encoding="utf-8", xml_declaration=True))
                zout.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4).encode("utf-8"))
                zout.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq).encode("utf-8"))
                for p_idx, (_, p_layout) in enumerate(plates_spec, start=1):
                    p512 = render_2d_plate_thumb(p_layout, bed_w, bed_h, 512)
                    p128 = render_2d_plate_thumb(p_layout, bed_w, bed_h, 128)
                    zout.writestr(f"Metadata/plate_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/plate_no_light_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/top_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/pick_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/plate_{p_idx}_small.png", p128)
                skip = ("Metadata/plate_", "Metadata/plate_no_light_", "Metadata/top_", "Metadata/pick_")
                for info in zin.infolist():
                    fn = info.filename
                    if fn in ("3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/project_settings.config", "Metadata/filament_sequence.json") or fn.startswith(skip):
                        continue
                    zout.writestr(fn, zin.read(fn))

        verified_3mf = tmp / "verified.3mf"
        print("[3MF] Running bambu-studio CLI verification (step 2)...", flush=True)
        res = subprocess.run([str(BAMBU_BIN), "--export-3mf", str(verified_3mf), str(staged_3mf)], capture_output=True, text=True, timeout=60)
        assert res.returncode == 0 and verified_3mf.exists(), f"Bambu CLI verify failed: {res.returncode} {res.stderr}"
        with zipfile.ZipFile(verified_3mf, "r") as zv:
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            counts = [len(pl.findall("model_instance")) for pl in v_ms.findall("plate")]
            assert counts == [1, 1], f"Expected 2 plates [1, 1], got {counts}"

        shutil.copy2(staged_3mf, OUT_3MF)
    print(f"[3MF CLI VERIFIED] {OUT_3MF.name} ({OUT_3MF.stat().st_size / 1e6:.2f} MB, 2 plates [1, 1])", flush=True)
    return OUT_3MF


# ==============================================================================
# 2. RULE-D OPTICAL-FLOW FRONT SHOW-FACE PENDULUM SPIN (GIF <13.5MB + MP4s)
# ==============================================================================
def build_rule_d_pendulum_media() -> tuple[Path, Path, Path]:
    """
    Audited timeline of `06_EmberStage_360_Spin_4x3.mp4`:
      - t = 9.00s = dead-center 0° Front Hero!
      - t in [6.40s, 11.60s] = clean [-75° .. 0° Hero .. +75°] front/side metallic arc with ZERO dark back cavity!
    Builds a silky-smooth sinusoidal ease-in/ease-out pendulum cycle opening on Frame 1 at 0° Hero:
      - MakerWorld 4:3 GIF (<13.5 MB, 1 full pendulum cycle = ~6.4s @ 18 fps, 720x540)
      - MakerWorld 4:3 MP4 (2 full cycles = ~12.8s @ 30 fps, 1280x960)
      - Instagram 4:5 MP4  (2 full cycles = ~12.8s @ 30 fps, 1080x1350)
    """
    src_4x3 = PHOTOS_DIR / "06_EmberStage_360_Spin_4x3.mp4"
    src_4x5 = IG_SRC_DIR / "06_EmberStage_360_Spin_4x5.mp4"
    out_gif = MW_DIR / "10_Gallery_5_ShowFace_Pendulum_Spin.gif"
    out_mp4_mw = MW_DIR / "10b_ShowFace_Pendulum_Spin_4x3.mp4"
    out_mp4_ig = IG_DIR / "03_IG_ShowFace_Pendulum_Spin_4x5_1080x1350.mp4"

    t_start, t_end = 6.35, 11.65  # t_mid = 9.00s = dead-center 0° HERO!

    def make_pendulum(src_mp4: Path, dst_mp4: Path, dst_gif: Path | None, out_w: int, out_h: int) -> None:
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            arc_dir = tdp / "arc"
            seq_dir = tdp / "seq"
            arc_dir.mkdir()
            seq_dir.mkdir()
            # Extract smooth 60fps optical-flow arc frames across [t_start, t_end]
            subprocess.run(
                [
                    "ffmpeg", "-y", "-ss", f"{t_start:.2f}", "-to", f"{t_end:.2f}",
                    "-i", str(src_mp4),
                    "-vf", f"scale={out_w}:{out_h}:flags=lanczos,minterpolate=fps=36:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1",
                    "-q:v", "2",
                    str(arc_dir / "f_%05d.jpg"),
                ],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            arc_frames = sorted(arc_dir.glob("f_*.jpg"))
            n_arc = len(arc_frames)
            assert n_arc >= 30, f"Too few arc frames: {n_arc}"

            # Build 1 full sinusoidal pendulum cycle starting dead-center (phase=0 -> index=0.5 -> +1 -> 0 -> 0.5)
            # 1 cycle = 192 frames @ 30fps = 6.4s
            n_cycle = 192
            cycle_indices = []
            for k in range(n_cycle):
                u = 0.5 + 0.49 * math.sin(2.0 * math.pi * k / float(n_cycle))
                idx = int(round(u * (n_arc - 1)))
                idx = max(0, min(n_arc - 1, idx))
                cycle_indices.append(idx)

            # Write 2 seamless cycles for MP4 (~12.8s @ 30fps)
            frame_no = 1
            for _ in range(2):
                for idx in cycle_indices:
                    shutil.copy2(arc_frames[idx], seq_dir / f"s_{frame_no:05d}.jpg")
                    frame_no += 1

            subprocess.run(
                [
                    "ffmpeg", "-y", "-framerate", "30",
                    "-i", str(seq_dir / "s_%05d.jpg"),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart",
                    str(dst_mp4),
                ],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            print(f"[PENDULUM MP4] {dst_mp4.name} ({dst_mp4.stat().st_size / 1e6:.2f} MB)", flush=True)

            if dst_gif is not None:
                # 1 seamless cycle @ 18 fps, 680x510 palettegen/paletteuse (< 13.5 MB MakerWorld limit!)
                gif_dir = tdp / "gif"
                gif_dir.mkdir()
                n_gif = 114  # 114 / 18 = 6.33s seamless loop!
                for k in range(n_gif):
                    u = 0.5 + 0.49 * math.sin(2.0 * math.pi * k / float(n_gif))
                    idx = max(0, min(n_arc - 1, int(round(u * (n_arc - 1)))))
                    shutil.copy2(arc_frames[idx], gif_dir / f"g_{k + 1:05d}.jpg")

                pal = tdp / "pal.png"
                subprocess.run(
                    ["ffmpeg", "-y", "-framerate", "18", "-i", str(gif_dir / "g_%05d.jpg"),
                     "-vf", "scale=680:510:flags=lanczos,palettegen=max_colors=192:stats_mode=diff", str(pal)],
                    check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                )
                subprocess.run(
                    ["ffmpeg", "-y", "-framerate", "18", "-i", str(gif_dir / "g_%05d.jpg"), "-i", str(pal),
                     "-lavfi", "scale=680:510:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3",
                     str(dst_gif)],
                    check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                )
                print(f"[PENDULUM GIF] {dst_gif.name} ({dst_gif.stat().st_size / 1e6:.2f} MB)", flush=True)

    make_pendulum(src_4x3, out_mp4_mw, out_gif, 1280, 960)
    make_pendulum(src_4x5, out_mp4_ig, None, 1080, 1350)
    return out_gif, out_mp4_mw, out_mp4_ig


# ==============================================================================
# 3. MAKERWORLD GALLERY & COVER IMAGES + INSTAGRAM 4:5 CAROUSEL
# ==============================================================================
def extract_3mf_plate_image(bmf: Path, entry: str) -> Image.Image:
    with zipfile.ZipFile(bmf, "r") as zf:
        raw = Image.open(io.BytesIO(zf.read(entry))).convert("RGBA")
    bg = Image.new("RGBA", raw.size, (28, 33, 42, 255))
    bg.alpha_composite(raw)
    return bg.convert("RGB")


def build_makerworld_and_instagram_images() -> dict[str, Path]:
    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    # Load verified real EmberStage studio photos (already QA-passed!)
    real_hero_4x3 = Image.open(PHOTOS_DIR / "01_EmberStage_HERO_0deg_sculpted_obsidian_4x3_2400x1800.jpg").convert("RGB")
    real_moon_4x3 = Image.open(PHOTOS_DIR / "02_EmberStage_Shot02_0deg_moonlight_rim_4x3_2400x1800.jpg").convert("RGB")
    real_rake_4x3 = Image.open(PHOTOS_DIR / "03_EmberStage_Shot03_0deg_raking_right_4x3_2400x1800.jpg").convert("RGB")
    real_80_4x3   = Image.open(PHOTOS_DIR / "04_EmberStage_Shot04_80deg_sculpted_obsidian_4x3_2400x1800.jpg").convert("RGB")
    real_270_4x3  = Image.open(PHOTOS_DIR / "05_EmberStage_Shot05_270deg_teal_and_gold_4x3_2400x1800.jpg").convert("RGB")
    real_liq_4x3  = Image.open(PHOTOS_DIR / "07_EmberStage_Shot07_0deg_liquid_metal_3col_4x3_2400x1800.jpg").convert("RGB")
    real_int_4x3  = Image.open(PHOTOS_DIR / "09_EmberStage_Shot09_175deg_interior_channel_4x3_2400x1800.jpg").convert("RGB")

    real_hero_4x5 = Image.open(IG_SRC_DIR / "01_EmberStage_HERO_0deg_sculpted_obsidian_4x5_1440x1800.jpg").convert("RGB")
    real_rake_4x5 = Image.open(IG_SRC_DIR / "03_EmberStage_Shot03_0deg_raking_right_4x5_1440x1800.jpg").convert("RGB")

    # Load verified Blender 5.2 Cycles Forearm + 1-Inch Straps renders!
    r_front = Image.open(RENDERS_DIR / "01_Worn_Hero_FrontSide_1Inch_Straps_4x3.jpg").convert("RGB")
    r_rear  = Image.open(RENDERS_DIR / "02_Worn_RearSide_StrapSlots_Buckles_4x3.jpg").convert("RGB")
    r_side  = Image.open(RENDERS_DIR / "03_Worn_IG_Vertical_1Inch_Straps_4x5.jpg").convert("RGB")
    r_vars  = Image.open(RENDERS_DIR / "04_Variants_StrapSlots_Vs_Clean_4x3.jpg").convert("RGB")

    # Also copy the two clean worn-on-arm Cycles renders into 07_Real_Print_Photos/ for easy reference!
    shutil.copy2(RENDERS_DIR / "01_Worn_Hero_FrontSide_1Inch_Straps_4x3.jpg", PHOTOS_DIR / "11_MW50_Worn_On_Forearm_Front_1Inch_Straps_Render_4x3.jpg")
    shutil.copy2(RENDERS_DIR / "02_Worn_RearSide_StrapSlots_Buckles_4x3.jpg", PHOTOS_DIR / "12_MW50_Worn_On_Forearm_Rear_1Inch_Straps_Render_4x3.jpg")

    # --- 01_Cover_Web_4x3_2400x1800.jpg (Retouched REAL Titanium-PLA Hero Print — full chin clearance above pills!) ---
    c1_base = fit_crop(pad_dark_4side(real_hero_4x3, top_frac=0.23, bot_frac=0.14, side_frac=0.10), 2400, 1800, focus_xy=(0.50, 0.50))
    c1 = draw_header_and_pills(
        c1_base,
        badge_text='WEARABLE COSPLAY ARMOR  •  1" STRAP SLOTS  •  PDF GUIDE INCLUDED',
        title_text="CYBERPUNK CIRCUIT BRACER",
        sub_text="215MM ADULT FIT  •  2.5MM SLIM SHELL  •  2 STL VARIANTS",
        bottom_pills=['1-INCH (25.4MM) STRAP SLOTS', 'ZERO WRIST PINCH', '2-PLATE BAMBU .3MF'],
        top_scrim_frac=0.31,
    )
    p_c1 = MW_DIR / "01_Cover_Web_4x3_2400x1800.jpg"
    c1.save(p_c1, quality=94)

    # --- 02_Cover_App_3x4_1800x2400.jpg (Vertical Mobile Cover — ZERO clipping!) ---
    c2_base = fit_crop(pad_dark_4side(real_hero_4x5, top_frac=0.26, bot_frac=0.10, side_frac=0.05), 1800, 2400, focus_xy=(0.50, 0.50))
    c2 = draw_header_and_pills(
        c2_base,
        badge_text='WEARABLE COSPLAY  •  1" STRAP SLOTS  •  PDF GUIDE',
        title_text="CYBERPUNK BRACER",
        sub_text="215MM ADULT FIT  •  2.5MM SLIM SHELL  •  2 STLS",
        bottom_pills=['1" STRAP SLOTS', 'NO WRIST PINCH', '2-PLATE .3MF'],
        top_scrim_frac=0.30,
    )
    p_c2 = MW_DIR / "02_Cover_App_3x4_1800x2400.jpg"
    c2.save(p_c2, quality=94)

    # --- 03_–05b_ CLEAN UN-ANNOTATED REAL-LIFE PHOTOS (ZERO TEXT / ZERO LINES!) ---
    real_hero_4x3.save(MW_DIR / "03_RealLife_1_FrontHero_4x3.jpg", quality=95)
    real_80_4x3.save(MW_DIR / "04_RealLife_2_SideConduits_4x3.jpg", quality=95)
    real_int_4x3.save(MW_DIR / "05_RealLife_3_InteriorTunnel_And_Slots_4x3.jpg", quality=95)
    real_270_4x3.save(MW_DIR / "05b_RealLife_4_OppositeSide_4x3.jpg", quality=95)

    # --- 06_Gallery_1_Worn_On_Arm_1Inch_Straps_4x3.jpg (HERO FOREARM + 1-INCH STRAPS SHOWCASE!) ---
    # Generous padding on Panel 2 (`r_side`) so top/bottom pills NEVER touch mannequin top or fingertips!
    g6 = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d6 = ImageDraw.Draw(g6)
    p_w, p_h = 720, 1080
    y_pan = 450
    xs_pan = [72, 840, 1608]
    bg_cyc = (14, 18, 25)
    t_front = fit_crop(r_front, p_w, p_h, focus_xy=(0.50, 0.50), zoom=1.12)
    t_side  = fit_crop(pad_dark_4side(r_side, top_frac=0.14, bot_frac=0.14, side_frac=0.06, bg_rgb=bg_cyc), p_w, p_h, focus_xy=(0.50, 0.50), zoom=1.0)
    t_rear  = fit_crop(pad_dark_4side(r_rear, top_frac=0.06, bot_frac=0.06, side_frac=0.0, bg_rgb=bg_cyc), p_w, p_h, focus_xy=(0.50, 0.50), zoom=1.14)

    for x0, tile, bdr in [
        (xs_pan[0], t_front, C_CYAN),
        (xs_pan[1], t_side,  C_EMERALD),
        (xs_pan[2], t_rear,  C_GOLD),
    ]:
        g6.paste(tile, (x0, y_pan))
        d6.rectangle([x0, y_pan, x0 + p_w, y_pan + p_h], outline=bdr, width=4)

    g6 = draw_header_and_pills(
        g6,
        badge_text='WEARABLE FIT & STRAPPING GUIDE  •  FITS STANDARD 1-INCH (25.4MM) STRAPS',
        title_text='WORN ON ARM WITH 1" STRAPS',
        sub_text="4 BUILT-IN 45° SUPPORT-FREE SLOTS  •  215MM ADULT FOREARM  •  NYLON / VELCRO / LEATHER",
        bottom_pills=['STRAPS: 1-INCH (25.4MM) WIDE', 'SLOTS: 25.8 × 3.8MM', 'SMOOTH 2.5MM CONCAVE SHELL'],
        top_scrim_frac=0.25,
    )
    g6 = draw_label_pill(g6, xs_pan[0] + p_w // 2, y_pan + 44, "1. TOP-FRONT WORN PROFILE", border_rgb=C_CYAN, size=27)
    g6 = draw_label_pill(g6, xs_pan[1] + p_w // 2, y_pan + 44, '2. 1-INCH (25.4MM) SIDE SLOTS', border_rgb=C_EMERALD, size=27)
    g6 = draw_label_pill(g6, xs_pan[2] + p_w // 2, y_pan + 44, '3. REAR 1" STRAPS & BUCKLES', border_rgb=C_GOLD, size=27)
    g6 = draw_label_pill(g6, xs_pan[1] + p_w // 2, y_pan + p_h - 44, 'THREADS STRAIGHT THRU BUILT-IN LOOPS', border_rgb=C_EMERALD, size=22)
    g6 = draw_label_pill(g6, xs_pan[2] + p_w // 2, y_pan + p_h - 44, 'USE 1" VELCRO ONE-WRAP OR BUCKLES', border_rgb=C_GOLD, size=22)
    p_g6 = MW_DIR / "06_Gallery_1_Worn_On_Arm_1Inch_Straps_4x3.jpg"
    g6.save(p_g6, quality=94)

    # --- 07_Gallery_2_StrapSlots_Vs_Clean_Variants_4x3.jpg (Precision Zero-Cross Radial Callouts!) ---
    g7_base = fit_crop(pad_dark_4side(r_vars, top_frac=0.20, bot_frac=0.06, side_frac=0.06, bg_rgb=(14, 18, 25)), 2400, 1800, focus_xy=(0.50, 0.48))
    g7 = draw_header_and_pills(
        g7_base,
        badge_text="2 WATERTIGHT STLS INCLUDED  •  CHOOSE YOUR STRAPPING STYLE",
        title_text="STRAP-SLOTS VS. CLEAN RIM",
        sub_text="SLIMMED 2.5MM CONCAVE WALL  •  OPEN UN-PINCHED WRIST  •  UNDER 260K TRIS",
        bottom_pills=['BOTH FIT 256×256 BED', '1" STRAP-SLOTS VARIANT', 'CLEAN GLUE-IN VARIANT'],
        top_scrim_frac=0.25,
    )
    g7 = draw_callout_cards(
        g7,
        [
            {
                # Points directly onto the front-left 1-inch slot bridge opening (ZERO crossing!)
                "target": (804, 1088),
                "elbow": (595, 965),
                "box": (68, 912, 560, 1016),
                "title": '4× BUILT-IN 1" STRAP SLOTS',
                "sub": "25.8 × 3.8mm • 45° support-free",
                "accent": C_EMERALD,
            },
            {
                # Points cleanly up-right into the smooth curved concave inner arm wall (ZERO crossing!)
                "target": (955, 1300),
                "elbow": (595, 1300),
                "box": (68, 1246, 560, 1350),
                "title": "SMOOTH CONCAVE TUNNEL",
                "sub": "2.5mm slim wall • Zero wrist pinch",
                "accent": C_CYAN,
            },
            {
                # Placed in open center-top valley pointing short & clean down-right onto the CPU chip!
                "target": (1460, 905),
                "elbow": (1320, 622),
                "box": (950, 505, 1425, 609),
                "title": "CRISP CIRCUIT & CPU RELIEF",
                "sub": "Catches metallic washes & dry-brush",
                "accent": C_GOLD,
            },
            {
                # Points directly to the smooth clean outer armor edge on right bracer (ZERO crossing!)
                "target": (1845, 1140),
                "elbow": (1865, 1140),
                "box": (1880, 1086, 2332, 1190),
                "title": "CLEAN SMOOTH-RIM OPTION",
                "sub": "For adhesive Velcro / EVA pads",
                "accent": C_CYAN,
            },
        ],
    )
    p_g7 = MW_DIR / "07_Gallery_2_StrapSlots_Vs_Clean_Variants_4x3.jpg"
    g7.save(p_g7, quality=94)

    # --- 08_Gallery_3_RealPrint_Lighting_Finish_Ideas_4x3.jpg (3 Real Studio Lighting Looks!) ---
    g8 = Image.new("RGB", (2400, 1800), (10, 13, 19))
    d8 = ImageDraw.Draw(g8)
    for x0, img_src, lbl, bdr in [
        (72,   real_moon_4x3, "STEEL MOONLIGHT",     C_CYAN),
        (840,  real_rake_4x3, "CYAN / AMBER SPLIT",  C_GOLD),
        (1608, real_liq_4x3,  "LIQUID METAL 3-COL",  C_EMERALD),
    ]:
        t = fit_crop(img_src, 720, 1080, focus_xy=(0.50, 0.50), zoom=1.06)
        g8.paste(t, (x0, 450))
        d8.rectangle([x0, 450, x0 + 720, 1530], outline=bdr, width=4)
        g8 = draw_label_pill(g8, x0 + 360, 1485, lbl, border_rgb=bdr, size=26)
        d8 = ImageDraw.Draw(g8)
    g8 = draw_header_and_pills(
        g8,
        badge_text="REAL TITANIUM-PLA PHYSICAL PRINT  •  ZERO POST-PROCESSING",
        title_text="DEEP RELIEF FOR PAINT & WASHES",
        sub_text="SHARP CIRCUIT TRACES, BOLTS & CONDUITS STRAIGHT OFF THE BUILD PLATE",
        bottom_pills=["0.16MM LAYER DETAIL", "DRY-BRUSH READY", "NO AMS REQUIRED"],
        top_scrim_frac=0.25,
    )
    p_g8 = MW_DIR / "08_Gallery_3_RealPrint_Lighting_Finish_Ideas_4x3.jpg"
    g8.save(p_g8, quality=94)

    # --- 09_Gallery_4_Sizing_Chart_And_Bambu_2Plate_4x3.jpg (Rich 2-Plate Visuals + Clean ASCII Sizing Chart!) ---
    def make_rich_plate_card(base_thumb: Image.Image, preview_3d: Image.Image, w_px: int, h_px: int, dim_str: str, accent) -> Image.Image:
        card = Image.new("RGB", (w_px, h_px), (22, 27, 36))
        cd = ImageDraw.Draw(card)
        # Subtle 256x256 PEI grid lines
        step = max(32, w_px // 10)
        for gx in range(step, w_px, step):
            cd.line([(gx, 0), (gx, h_px)], fill=(30, 37, 48), width=1)
        for gy in range(step, h_px, step):
            cd.line([(0, gy), (w_px, gy)], fill=(30, 37, 48), width=1)
        # Crisp 3D upright render preview centered inside the build-plate card!
        pv = fit_crop(preview_3d, int(w_px * 0.72), int(h_px * 0.72), focus_xy=(0.50, 0.50), zoom=1.06)
        card.paste(pv, ((w_px - pv.width) // 2, int(h_px * 0.08)))
        # Small top-right 256x256 bed-footprint badge
        fp = base_thumb.resize((126, 126), Image.Resampling.LANCZOS)
        card.paste(fp, (w_px - 144, 18))
        cd.rectangle([w_px - 144, 18, w_px - 18, 144], outline=accent, width=2)
        cd.text((22, 18), "256×256MM BED", font=load_din(22, 700, 86), fill=accent)
        cd.text((22, 46), dim_str, font=load_din(20, 600, 88), fill=(210, 222, 238))
        return card

    g9 = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d9 = ImageDraw.Draw(g9)
    left_3d_crop = r_vars.crop((220, 180, 1220, 1680))
    right_3d_crop = r_vars.crop((1180, 180, 2180, 1680))
    pl1 = make_rich_plate_card(extract_3mf_plate_image(OUT_3MF, "Metadata/plate_1.png"), left_3d_crop, 640, 640, "122.7 × 97.8 × 215mm", C_EMERALD)
    pl2 = make_rich_plate_card(extract_3mf_plate_image(OUT_3MF, "Metadata/plate_2.png"), right_3d_crop, 640, 640, "122.7 × 87.2 × 215mm", C_CYAN)
    g9.paste(pl1, (84, 460))
    g9.paste(pl2, (764, 460))
    d9.rectangle([84, 460, 724, 1100], outline=C_EMERALD, width=4)
    d9.rectangle([764, 460, 1404, 1100], outline=C_CYAN, width=4)

    # Bottom-left Print Settings Card
    d9.rounded_rectangle([84, 1132, 1404, 1540], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    f_h = load_din(36, 700, 84)
    f_b = load_din(28, 600, 88)
    d9.text((118, 1160), "INCLUDED BAMBU STUDIO .3MF PRINT SETTINGS (256×256MM)", font=f_h, fill=C_GOLD)
    for i, ln in enumerate([
        "• Orientation: Standing upright on wrist rim (zero supports on outer sculpted artwork!)",
        "• Quality: 0.16mm Optimal Layer Height  •  3 Wall Loops (Arachne)  •  15% Gyroid Infill",
        "• Supports: Organic Tree Supports (Auto, Build Plate Only, 0.20mm Top Z)  •  5mm Outer Brim",
        "• Built-In 1-Inch Slots: 45° self-supporting diamond ceilings — clean off the plate!",
    ]):
        d9.text((118, 1226 + i * 70), ln, font=f_b, fill=(238, 244, 252))

    # Right Side: Forearm Scaling Cheat Sheet Card (pure ASCII — zero missing star glyph!)
    d9.rounded_rectangle([1444, 460, 2316, 1540], radius=22, fill=(16, 22, 32), outline=C_EMERALD, width=3)
    d9.text((1482, 492), "FOREARM SIZING & SCALE CHART", font=load_din(40, 700, 84), fill=C_EMERALD)
    d9.text((1482, 548), "Uniform scale in Bambu Studio to fit any cosplayer:", font=load_din(25, 600, 88), fill=(195, 208, 226))
    rows_sz = [
        ("SCALE", "LENGTH", "WRIST WIDTH", "FIT PROFILE"),
        ("88%",   "189 mm", "~61 mm",      "Petite / Youth"),
        ("94%",   "202 mm", "~66 mm",      "Small Adult"),
        ("100%",  "215 mm", "~70 mm",      "Standard (Default)"),
        ("107%",  "230 mm", "~75 mm",      "Large / Jacket"),
        ("114%",  "245 mm", "~80 mm",      "XL / Heavy Sleeve"),
    ]
    ry = 615
    for idx_r, (c0, c1, c2, c3) in enumerate(rows_sz):
        is_hdr = idx_r == 0
        is_std = idx_r == 3
        bg_c = (24, 58, 44) if is_std else ((26, 34, 48) if is_hdr else (19, 25, 36))
        d9.rounded_rectangle([1476, ry, 2284, ry + 78], radius=12, fill=bg_c, outline=C_EMERALD if is_std else (46, 58, 76), width=2)
        ff = load_din(27 if not is_hdr else 24, 700 if (is_hdr or is_std) else 600, 86)
        col_txt = C_GOLD if is_hdr else (C_EMERALD if is_std else (240, 246, 255))
        d9.text((1498, ry + 22), c0, font=ff, fill=col_txt)
        d9.text((1628, ry + 22), c1, font=ff, fill=col_txt)
        d9.text((1788, ry + 22), c2, font=ff, fill=col_txt)
        d9.text((1988, ry + 22), c3, font=ff, fill=col_txt)
        ry += 92

    # Strap & PDF Guide Callout inside right card bottom
    d9.rounded_rectangle([1476, 1190, 2284, 1506], radius=16, fill=(13, 30, 26), outline=C_EMERALD, width=3)
    d9.text((1504, 1214), '1-INCH (25.4MM) STRAP HARDWARE BOM', font=load_din(31, 700, 84), fill=C_EMERALD)
    for i, ln in enumerate([
        '• 2× 1" (25.4mm) Straps — Velcro One-Wrap or Nylon',
        '• Optional: 2× 1" Tri-Glide / Side-Release Buckles',
        '• Optional: 2mm EVA Foam Strip for Con-Day Comfort',
        '• Full Illustrated PDF Sizing & Strapping Guide Included!',
    ]):
        d9.text((1504, 1270 + i * 56), ln, font=load_din(25, 600, 88), fill=(242, 248, 255))

    g9 = draw_header_and_pills(
        g9,
        badge_text="PRE-SLICED BAMBU STUDIO .3MF  •  ILLUSTRATED PDF GUIDE INCLUDED",
        title_text="2-PLATE LAYOUT & SIZING CHART",
        sub_text="FITS P2S / X1C / P1S / A1 (256×256MM)  •  BOTH STRAP-SLOTS & CLEAN PLATES",
        bottom_pills=["0.16MM OPTIMAL", "ZERO OUTER SUPPORTS", "PDF STRAPPING GUIDE"],
        top_scrim_frac=0.24,
    )
    g9 = draw_label_pill(g9, 404, 1054, 'PLATE 1: 1" STRAP-SLOTS', border_rgb=C_EMERALD, size=26)
    g9 = draw_label_pill(g9, 1084, 1054, "PLATE 2: CLEAN SMOOTH RIM", border_rgb=C_CYAN, size=26)
    p_g9 = MW_DIR / "09_Gallery_4_Sizing_Chart_And_Bambu_2Plate_4x3.jpg"
    g9.save(p_g9, quality=94)

    # ==========================================================================
    # COMPANION NATIVE 4:5 (1440x1800) INSTAGRAM_READY CAROUSEL!
    # ==========================================================================
    # Slide 1: Real Titanium-PLA Hero Cover (4:5 — clean chin clearance above bottom pills!)
    ig1_base = fit_crop(pad_dark_4side(real_hero_4x5, top_frac=0.22, bot_frac=0.12, side_frac=0.06), 1440, 1800, focus_xy=(0.50, 0.50))
    ig1 = draw_header_and_pills(
        ig1_base,
        badge_text='FREE COSPLAY STL + .3MF  •  1" STRAP SLOTS  •  PDF GUIDE',
        title_text="CYBERPUNK BRACER",
        sub_text="215MM ADULT FIT  •  2.5MM SLIM SHELL  •  ZERO PINCH",
        bottom_pills=['1" STRAP SLOTS', '2 STL VARIANTS', 'BAMBU .3MF'],
        top_scrim_frac=0.29,
    )
    p_ig1 = IG_DIR / "01_IG_Hero_Cover_4x5_1440x1800.jpg"
    ig1.save(p_ig1, quality=93)

    # Slide 2: Native 4:5 Worn-On-Arm with 1-Inch Straps (clean space above arm top!)
    ig2 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d2 = ImageDraw.Draw(ig2)
    t_s2_l = fit_crop(pad_dark_4side(r_side, top_frac=0.14, bot_frac=0.06, side_frac=0.06, bg_rgb=bg_cyc), 660, 1140, focus_xy=(0.50, 0.50), zoom=1.0)
    t_s2_r = fit_crop(pad_dark_4side(r_rear, top_frac=0.06, bot_frac=0.04, side_frac=0.0, bg_rgb=bg_cyc), 660, 1140, focus_xy=(0.50, 0.50), zoom=1.18)
    ig2.paste(t_s2_l, (48, 435))
    ig2.paste(t_s2_r, (732, 435))
    d2.rectangle([48, 435, 708, 1575], outline=C_EMERALD, width=4)
    d2.rectangle([732, 435, 1392, 1575], outline=C_GOLD, width=4)
    ig2 = draw_header_and_pills(
        ig2,
        badge_text='BUILT-IN 45° SUPPORT-FREE SLOTS  •  215MM ADULT FOREARM',
        title_text='FITS 1-INCH (25.4MM) STRAPS',
        sub_text="NYLON WEBBING  •  VELCRO ONE-WRAP  •  LEATHER BUCKLES",
        bottom_pills=['25.8 × 3.8MM SLOTS', '2.5MM SLIM WALL', 'CON-DAY READY'],
        top_scrim_frac=0.24,
    )
    ig2 = draw_label_pill(ig2, 378, 480, 'SIDE 1" SLOT THREADING', border_rgb=C_EMERALD, size=24)
    ig2 = draw_label_pill(ig2, 1062, 480, 'REAR 1" STRAPS & BUCKLES', border_rgb=C_GOLD, size=24)
    p_ig2 = IG_DIR / "02_IG_Worn_On_Arm_1Inch_Straps_4x5_1440x1800.jpg"
    ig2.save(p_ig2, quality=93)

    # Slide 4 (Slide 3 is 03_IG_ShowFace_Pendulum_Spin_4x5_1080x1350.mp4!): Real Print Cyberpunk Split + Dual-STL Variants
    ig4 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d4 = ImageDraw.Draw(ig4)
    top_v = fit_crop(r_vars, 1344, 620, focus_xy=(0.50, 0.50), zoom=1.08)
    ig4.paste(top_v, (48, 420))
    d4.rectangle([48, 420, 1392, 1040], outline=C_CYAN, width=4)
    bl_i = fit_crop(real_rake_4x5, 656, 520, focus_xy=(0.50, 0.48), zoom=1.06)
    br_i = fit_crop(real_int_4x3,  656, 520, focus_xy=(0.50, 0.50), zoom=1.06)
    ig4.paste(bl_i, (48, 1068))
    ig4.paste(br_i, (736, 1068))
    d4.rectangle([48, 1068, 704, 1588], outline=C_GOLD, width=4)
    d4.rectangle([736, 1068, 1392, 1588], outline=C_EMERALD, width=4)
    ig4 = draw_header_and_pills(
        ig4,
        badge_text="2 WATERTIGHT STLS INCLUDED  •  REAL PHYSICAL TEST PRINT",
        title_text="STRAP-SLOTS OR CLEAN RIM",
        sub_text="SMOOTH CONCAVE ARM TUNNEL  •  CRISP CIRCUIT & CONDUIT DETAIL",
        bottom_pills=["UNDER 260K TRIS", "NO AMS NEEDED", "DRY-BRUSH READY"],
        top_scrim_frac=0.24,
    )
    ig4 = draw_label_pill(ig4, 376, 1544, "REAL TITANIUM-PLA PRINT", border_rgb=C_GOLD, size=23)
    ig4 = draw_label_pill(ig4, 1064, 1544, "REAL SMOOTH INTERIOR TUNNEL", border_rgb=C_EMERALD, size=23)
    p_ig4 = IG_DIR / "04_IG_Variants_And_RealPrint_Detail_4x5_1440x1800.jpg"
    ig4.save(p_ig4, quality=93)

    # Slide 5: 2-Plate Bambu .3MF + Forearm Sizing Guide (4:5 — rich 3D plate cards!)
    ig5 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d5 = ImageDraw.Draw(ig5)
    ig5.paste(make_rich_plate_card(extract_3mf_plate_image(OUT_3MF, "Metadata/plate_1.png"), left_3d_crop, 656, 560, "122.7 × 97.8 × 215mm", C_EMERALD), (48, 425))
    ig5.paste(make_rich_plate_card(extract_3mf_plate_image(OUT_3MF, "Metadata/plate_2.png"), right_3d_crop, 656, 560, "122.7 × 87.2 × 215mm", C_CYAN), (736, 425))
    d5.rectangle([48, 425, 704, 985], outline=C_EMERALD, width=4)
    d5.rectangle([736, 425, 1392, 985], outline=C_CYAN, width=4)

    d5.rounded_rectangle([48, 1015, 1392, 1585], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d5.text((84, 1044), "ADULT FOREARM SIZING & 1-INCH STRAP GUIDE (PDF INCLUDED)", font=load_din(36, 700, 84), fill=C_GOLD)
    for i, ln in enumerate([
        "• Standard 100% Scale = 215mm Length (~70mm Wrist / ~95mm Upper Forearm)",
        "• Quick Uniform Scale: 88% Petite (189mm) • 94% Small • 107% Large • 114% XL",
        '• Strap Spec: Uses standard 1-Inch (25.4mm) Nylon Webbing, Velcro One-Wrap, or Leather',
        "• Print Spec: 0.16mm • 3 Walls • 15% Gyroid • Tree Supports (Build Plate Only)",
        "• Includes 2-Page Illustrated PDF Sizing, Strapping BOM & Weathering Guide!",
    ]):
        d5.text((84, 1118 + i * 86), ln, font=load_din(29, 600, 88), fill=(242, 248, 255))

    ig5 = draw_header_and_pills(
        ig5,
        badge_text="PRE-SLICED BAMBU STUDIO .3MF  •  FITS 256×256MM BEDS",
        title_text="2-PLATE .3MF + PDF GUIDE",
        sub_text="ZERO OUTER SUPPORTS  •  SCALE TO FIT ANY COSPLAYER",
        bottom_pills=["P2S / X1C / P1S / A1", "0.16MM OPTIMAL", "2-PAGE PDF GUIDE"],
        top_scrim_frac=0.24,
    )
    ig5 = draw_label_pill(ig5, 376, 940, 'PLATE 1: 1" STRAP-SLOTS', border_rgb=C_EMERALD, size=24)
    ig5 = draw_label_pill(ig5, 1064, 940, "PLATE 2: CLEAN RIM", border_rgb=C_CYAN, size=24)
    p_ig5 = IG_DIR / "05_IG_2Plate_3MF_And_Sizing_Guide_4x5_1440x1800.jpg"
    ig5.save(p_ig5, quality=93)

    # Slide 6: MakerWorld Download CTA End-Card (4:5)
    ig6_bg = fit_crop(pad_dark_4side(real_hero_4x5, top_frac=0.14, bot_frac=0.14), 1440, 1800)
    ig6 = Image.fromarray((np.asarray(ig6_bg, dtype=np.float32) * 0.30).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)).convert("RGBA")
    ov6 = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od6 = ImageDraw.Draw(ov6)
    od6.rounded_rectangle([90, 195, 1350, 1605], radius=42, fill=(10, 15, 22, 236), outline=(*C_EMERALD, 245), width=5)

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

    y = c_txt(od6, 376, "ARMOR UP YOUR", 78, (250, 252, 255, 255))
    c_txt(od6, y + 14, "CYBERPUNK COSPLAY!", 112, (*C_GOLD, 255))

    s6_rgb = Image.alpha_composite(ig6, ov6).convert("RGB")
    th_l = fit_crop(real_hero_4x3, 520, 440, focus_xy=(0.50, 0.50), zoom=1.08)
    th_r = fit_crop(r_rear,        520, 440, focus_xy=(0.50, 0.50), zoom=1.22)
    s6_rgb.paste(th_l, (175, 650))
    s6_rgb.paste(th_r, (745, 650))
    d6r = ImageDraw.Draw(s6_rgb)
    d6r.rounded_rectangle([171, 646, 699, 1094], radius=14, outline=C_CYAN, width=4)
    d6r.rounded_rectangle([741, 646, 1269, 1094], radius=14, outline=C_GOLD, width=4)

    s6_fin = s6_rgb.convert("RGBA")
    ov6b = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od6b = ImageDraw.Draw(ov6b)
    y2 = c_txt(od6b, 1165, 'COMMENT "BRACER" OR TAP LINK IN BIO', 52, (250, 252, 255, 255))
    y2 = c_txt(od6b, y2 + 24, '2-PLATE .3MF  •  2 STLS  •  1-INCH STRAP SLOTS  •  PDF GUIDE', 35, (*C_EMERALD, 255))
    c_txt(od6b, y2 + 24, "215MM ADULT FIT  •  ZERO WRIST PINCH  •  256×256 BED READY", 33, (*C_GOLD, 255))
    c_txt(od6b, 1485, "@COSPLAYDAD3D  ON MAKERWORLD", 44, (220, 228, 238, 255))
    p_ig6 = IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg"
    Image.alpha_composite(s6_fin, ov6b).convert("RGB").save(p_ig6, quality=93)

    # Copy read-only .3mf + engineered STLs into MakerWorld_Ready/ for 1-folder upload convenience
    shutil.copy2(OUT_3MF, MW_DIR / OUT_3MF.name)
    shutil.copy2(STL_SLOTS, MW_DIR / STL_SLOTS.name)
    shutil.copy2(STL_CLEAN, MW_DIR / STL_CLEAN.name)

    return {
        "c1": p_c1, "c2": p_c2, "g6": p_g6, "g7": p_g7, "g8": p_g8, "g9": p_g9,
        "ig1": p_ig1, "ig2": p_ig2, "ig4": p_ig4, "ig5": p_ig5, "ig6": p_ig6,
    }


# ==============================================================================
# 4. ILLUSTRATED 2-PAGE SIZING, 1-INCH STRAPPING & PRINT GUIDE (.DOCX -> .PDF)
# ==============================================================================
def set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def build_strapping_guide_pdf() -> Path:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    docx_path = DOCS_DIR / "Cyberpunk_Bracer_Sizing_Strapping_And_Print_Guide.docx"
    pdf_path = DOCS_DIR / "Cyberpunk_Bracer_Sizing_Strapping_And_Print_Guide.pdf"
    mw_pdf_path = MW_DIR / "11_DOC_Cyberpunk_Bracer_Sizing_Strapping_And_Print_Guide.pdf"

    # Build a crisp compact dual-view diagram image for Page 1 of the PDF (Front Worn + Rear 1-Inch Straps)
    r_front = Image.open(RENDERS_DIR / "01_Worn_Hero_FrontSide_1Inch_Straps_4x3.jpg").convert("RGB")
    r_side  = Image.open(RENDERS_DIR / "03_Worn_IG_Vertical_1Inch_Straps_4x5.jpg").convert("RGB")
    r_rear  = Image.open(RENDERS_DIR / "02_Worn_RearSide_StrapSlots_Buckles_4x3.jpg").convert("RGB")
    banner = Image.new("RGB", (1800, 620), (14, 18, 26))
    bd = ImageDraw.Draw(banner)
    for x0, src, lbl, col in [
        (16,   fit_crop(r_front, 578, 550, focus_xy=(0.50, 0.50), zoom=1.10), "FRONT WORN FIT", C_CYAN),
        (611,  fit_crop(r_side,  578, 550, focus_xy=(0.50, 0.50), zoom=1.08), '1" (25.4mm) SIDE SLOTS', C_EMERALD),
        (1206, fit_crop(r_rear,  578, 550, focus_xy=(0.50, 0.50), zoom=1.16), 'REAR 1" STRAPS & BUCKLES', C_GOLD),
    ]:
        banner.paste(src, (x0, 14))
        bd.rectangle([x0, 14, x0 + 578, 564], outline=col, width=3)
        f_l = load_din(24, 700, 86)
        bb = f_l.getbbox(lbl)
        bd.text((x0 + (578 - (bb[2] - bb[0])) // 2 - bb[0], 576 - bb[1]), lbl, font=f_l, fill=col)
    diag_img = DOCS_DIR / "_guide_worn_1inch_straps_banner.jpg"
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

    h1 = doc.add_heading("CYBERPUNK CIRCUIT CONDUIT BRACER — SIZING, 1-INCH STRAPPING & PRINT GUIDE", level=1)
    h1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.runs[0].font.size = Pt(14)
    h1.runs[0].font.color.rgb = RGBColor(16, 128, 82)

    sub = doc.add_paragraph("By @CosplayDad3D (MW_50AL)  •  215 mm Adult Scale  •  Slim 2.5 mm Concave Shell  •  Built-In 1-Inch (25.4 mm) Strap Slots")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].italic = True
    sub.runs[0].font.color.rgb = RGBColor(80, 90, 105)

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(diag_img), width=Inches(7.2))

    # Section 1: Sizing & Uniform Scaling Table
    h2a = doc.add_heading("1. Adult Forearm Sizing & Uniform Scaling Chart", level=2)
    h2a.runs[0].font.size = Pt(11.5)
    h2a.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    p_sz = doc.add_paragraph(
        "Measure your forearm length (wrist crease to ~25 mm below inner elbow) and your wrist width across the bony flats. "
        "At 100% scale, the bracer is 215 mm long with a smooth, un-pinched concave arm tunnel (~70 mm wrist / ~95 mm upper forearm). "
        "Scale uniformly (X/Y/Z locked) in Bambu Studio if needed—note that 1-inch (25.4 mm) strap slots still fit standard 1\" straps from 92%–114% scale!"
    )

    t_sz = doc.add_table(rows=6, cols=5)
    t_sz.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sz.style = "Table Grid"
    sz_data = [
        ("Bambu Scale", "Bracer Length", "Inner Wrist Width", "Upper Forearm Width", "Recommended Cosplayer Fit"),
        ("88%", "189 mm", "~61 mm", "~84 mm", "Petite / Youth (use 3/4\" or 1\" trim-fit straps)"),
        ("94%", "202 mm", "~66 mm", "~90 mm", "Small Adult / Slim Bare Forearm"),
        ("100% (Default)", "215 mm", "~70 mm", "~95 mm", "Standard Adult Bare Forearm or Thin Sleeve"),
        ("107%", "230 mm", "~75 mm", "~102 mm", "Large Adult / Padded Jacket or Cosplay Sleeve"),
        ("114%", "245 mm", "~80 mm", "~108 mm", "XL Adult / Heavy Armor Undersleeve + EVA Foam"),
    ]
    for r_i, row in enumerate(sz_data):
        for c_i, val in enumerate(row):
            cell = t_sz.rows[r_i].cells[c_i]
            cell.text = val
            p = cell.paragraphs[0]
            p.runs[0].font.size = Pt(8.5)
            if r_i == 0:
                set_cell_bg(cell, "16263A")
                p.runs[0].bold = True
                p.runs[0].font.color.rgb = RGBColor(255, 255, 255)
            elif r_i == 3:
                set_cell_bg(cell, "E6F8EE")
                p.runs[0].bold = True

    # Section 2: 1-Inch Strap Hardware BOM (100% Non-Affiliate)
    h2b = doc.add_heading("2. Strapping & Comfort Bill of Materials (Non-Affiliate — 1-Inch / 25.4 mm Standard)", level=2)
    h2b.runs[0].font.size = Pt(11.5)
    h2b.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    t_bom = doc.add_table(rows=5, cols=4)
    t_bom.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_bom.style = "Table Grid"
    bom_data = [
        ("Item", "Exact Size / Spec", "Qty (Per Bracer)", "Amazon / Craft-Store Search String"),
        ("Option A (Easiest — No-Sew!)", '1-inch (25 mm) Double-Sided Hook & Loop', "2× ~34 cm strips", '"VELCRO Brand ONE-WRAP 1 inch black roll"'),
        ("Option B (Tactical Buckles)", '1-inch (25 mm) Black Nylon Webbing', "2× ~38 cm strips", '"1 inch heavyweight black nylon webbing strap"'),
        ("Tri-Glide / Side-Release Buckles", '1-inch (25 mm) Metal or Acetal Hardware', "2× buckles", '"1 inch tactical tri-glide buckle black"'),
        ("Interior Comfort Liner (Optional)", "2 mm High-Density EVA Craft Foam", "1× 16×10 cm pad", '"2mm black EVA craft foam sheet cosplay"'),
    ]
    for r_i, row in enumerate(bom_data):
        for c_i, val in enumerate(row):
            cell = t_bom.rows[r_i].cells[c_i]
            cell.text = val
            p = cell.paragraphs[0]
            p.runs[0].font.size = Pt(8.5)
            if r_i == 0:
                set_cell_bg(cell, "107A50")
                p.runs[0].bold = True
                p.runs[0].font.color.rgb = RGBColor(255, 255, 255)
            elif c_i == 0:
                p.runs[0].bold = True

    doc.add_page_break()

    # Page 2: Step-by-Step Strap Threading, Print Settings & Painting
    h2c = doc.add_heading("3. Step-by-Step 1-Inch (25.4 mm) Strap Threading Instructions", level=2)
    h2c.runs[0].font.size = Pt(11.5)
    h2c.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    steps_txt = [
        ("Choose Your Variant: ", "Plate 1 (StrapSlots_mm.stl) includes 4 built-in 25.8 × 3.8 mm slots with 45° self-supporting diamond roofs on the rear side flanges—zero glue required! Plate 2 (Clean_mm.stl) omits the rear loops if you prefer gluing 1\" adhesive Velcro directly inside the cuff."),
        ("Option A — 60-Second No-Sew Velcro One-Wrap (Recommended for Fast Con Dressing): ", "Cut two 34 cm (13.5\") lengths of 1-inch (25 mm) black VELCRO ONE-WRAP. Thread one end from the inside out through the left slot, fold 4 cm back onto itself to lock cleanly around the slot bar, wrap snugly across the back of your forearm, thread through the right slot, and press flat back onto itself!"),
        ("Option B — Tactical 1-Inch Nylon Webbing + Tri-Glide / Side-Release Buckle: ", "Heat-seal cut ends of 1-inch black nylon webbing with a lighter (1 second) to stop fraying. Anchor one end around the left slot bar (sew, Chicago screw, or fold-over Velcro), pass across the underside of your forearm through a 1-inch tri-glide or side-release buckle, and anchor the opposite end around the right slot bar."),
        ("Optional 2 mm EVA Comfort Pad: ", "Contact-cement a single 2 mm black EVA foam strip along the inside spine of the bracer so it stays cool, padded, and slip-free during 10-hour convention days."),
    ]
    for bold_lead, body in steps_txt:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(bold_lead).bold = True
        p.add_run(body)

    h2d = doc.add_heading("4. Recommended Bambu Studio Print Settings (Included 2-Plate .3MF)", level=2)
    h2d.runs[0].font.size = Pt(11.5)
    h2d.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    t_pr = doc.add_table(rows=6, cols=2)
    t_pr.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_pr.style = "Table Grid"
    pr_rows = [
        ("Parameter", "Verified Setting (Bambu Lab P2S / X1C / P1S / A1 — 256×256 mm)"),
        ("Layer Height & Walls", "0.16 mm Optimal  •  3 Wall Loops (Arachne wall generator)  •  15% Gyroid Infill"),
        ("Orientation & Brim", "Standing upright on wrist rim (Z = 0)  •  5 mm Outer Brim on Textured PEI Plate"),
        ("Supports", "Organic Tree Supports (Auto, Build Plate Only, 0.20 mm Top Z-Distance) — ZERO scars on outer face!"),
        ("Strap-Slot Bridges", "45° self-supporting diamond ceilings — print cleanly without needing internal support cleanup"),
        ("Recommended Filament", "Matte Charcoal, Titanium Silk/Satin PLA, or PETG (PETG ideal for hot outdoor conventions)"),
    ]
    for r_i, (k, v) in enumerate(pr_rows):
        c0, c1 = t_pr.rows[r_i].cells
        c0.text, c1.text = k, v
        for c in (c0, c1):
            c.paragraphs[0].runs[0].font.size = Pt(9)
        if r_i == 0:
            set_cell_bg(c0, "16263A")
            set_cell_bg(c1, "16263A")
            c0.paragraphs[0].runs[0].bold = True
            c1.paragraphs[0].runs[0].bold = True
            c0.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
            c1.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        else:
            c0.paragraphs[0].runs[0].bold = True

    h2e = doc.add_heading("5. Pro Cyberpunk Metallic Weathering Recipe (Zero Airbrush Needed!)", level=2)
    h2e.runs[0].font.size = Pt(11.5)
    h2e.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    for b, t in [
        ("1. Base Coat: ", "Print directly in satin titanium/gunmetal PLA (or prime matte black + dust gunmetal spray) for an instant machined-alloy sheen."),
        ("2. Deep Circuit Wash: ", "Flood the recessed CPU core, rivets, and conduit channels with diluted black/brown acrylic wash (or Nuln Oil / Agrax Earthshade) and wipe raised armor flats clean with a damp paper towel."),
        ("3. Edge Dry-Brush & Neon Accents: ", "Lightly dry-brush bright silver along beveled edges, then drop tiny touches of electric cyan or amber acrylic into the central processor core grooves before sealing with satin clear coat!"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(b).bold = True
        p.add_run(t)

    p_ft = doc.add_paragraph()
    p_ft.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_ft = p_ft.add_run("\nQuestions or want to show off your painted build? Tag @CosplayDad3D on Instagram or post a Make on MakerWorld!")
    r_ft.italic = True
    r_ft.font.color.rgb = RGBColor(16, 128, 82)

    doc.save(docx_path)
    print(f"[DOCX] Saved {docx_path.name}", flush=True)

    # Convert .docx -> crisp vector .pdf via Microsoft Word COM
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
# 5. MAKERWORLD UPLOAD ANSWERS WORD DOC (`00_MAKERWORLD_UPLOAD_ANSWERS.docx`)
# ==============================================================================
def build_upload_answers_docx() -> Path:
    out_path = MW_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading("MW_50AL — MakerWorld Upload Answers (Copy-Paste Guide)", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 128, 82)

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "STAGE 2 COMPLETE — 100% READY TO PUBLISH! Every file you need (covers, clean real studio print photos, "
        "worn-on-arm 1-inch strap renders, Rule-D pendulum GIF, 2-Page PDF Strapping Guide, verified 2-plate Bambu .3mf, "
        "and both engineered STLs) is staged right inside this single MakerWorld_Ready/ folder."
    ).bold = True

    # SECTION 1
    doc.add_heading("Section 1 — Top Upload & Raw File Settings", level=2)
    for k, v in [
        ("Model Type Radio: ", "Original"),
        ("Raw Model File(s) to Drag In: ", "Upload BOTH engineered watertight STLs from this folder (never upload _v1.stl or 03_Tripo_Raw_90MB/):"),
        ("  • File 1: ", "Cyberpunk_SciFi_Circuit_Conduit_Bracer_Slim2p5mm_StrapSlots_mm.stl — Note: \"Wearable 215mm bracer with 4 built-in support-free 1-inch (25.4mm) strap slots\""),
        ("  • File 2: ", "Cyberpunk_SciFi_Circuit_Conduit_Bracer_Slim2p5mm_Clean_mm.stl — Note: \"Wearable 215mm bracer with clean smooth rims for glue-in Velcro/foam pads\""),
        ("Documentation PDF to Upload: ", "11_DOC_Cyberpunk_Bracer_Sizing_Strapping_And_Print_Guide.pdf  (Slot: Assembly Guide / Documentation)"),
        ("* Does this model include a Laser & Cut model?: ", "No"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # SECTION 2
    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=2)
    map_rows = [
        ("* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg  (Real titanium-PLA print hero with cover stack)"),
        ("App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg  (Vertical mobile cover)"),
        ("* Real life photos (Upload 4 clean photos)", "03_RealLife_1_FrontHero_4x3.jpg, 04_RealLife_2_SideConduits_4x3.jpg, 05_RealLife_3_InteriorTunnel_And_Slots_4x3.jpg, 05b_RealLife_4_OppositeSide_4x3.jpg  (ZERO text/lines — 100% genuine camera photos!)"),
        ("Model Pictures (Public Swipe Carousel)", "Select in order: 06_Gallery_1_Worn_On_Arm_1Inch_Straps_4x3.jpg, 10_Gallery_5_ShowFace_Pendulum_Spin.gif, 07_Gallery_2_StrapSlots_Vs_Clean_Variants_4x3.jpg, 08_Gallery_3_RealPrint_Lighting_Finish_Ideas_4x3.jpg, 09_Gallery_4_Sizing_Chart_And_Bambu_2Plate_4x3.jpg (+ 03_, 04_, 05_)"),
        ("Documentation (Assembly Guide)", "11_DOC_Cyberpunk_Bracer_Sizing_Strapping_And_Print_Guide.pdf"),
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
        'Cyberpunk Circuit Cosplay Bracer (1" Strap Slots)',
        "Sci-Fi Tech Circuit Forearm Bracer — Cosplay",
        'Wearable Sci-Fi Conduit Bracer (1" Straps, 215mm)',
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"
    p_t = doc.add_paragraph()
    p_t.add_run("* Model Name (STRICT <= 50-char hard limit — 3 SEO options):").bold = True
    for i, t in enumerate(titles, 1):
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(f"Option {i} [{len(t)}/50 chars]: ").bold = True
        p.add_run(t)

    # 100% IP-safe tags (ZERO CDPR / Cyberpunk 2077 / Marvel / GW / Star Wars trademarks!)
    tags_list = [
        "cosplay", "cosplay armor", "bracer", "gauntlet", "vambrace", "forearm armor",
        "scifi", "sci-fi armor", "cyberpunk", "techwear", "futuristic", "mech armor",
        "wearable", "cosplay prop", "armor", "circuit", "conduit", "larp", "costume",
        "strap slots", "no supports", "bambulab", "cosplaydad3d", "halloween", "comic con",
    ]
    tags_str = ", ".join(tags_list)

    for k, v in [
        ("* Category: ", "Hobby & DIY > Cosplay  (or Art & Sculptures > Props)"),
        ("Tags (100% IP-Safe — copy-paste comma list): ", tags_str),
        ("* License -> Standard Digital File License: ", "Allow adaptations: No  |  Allow commercial uses: No  |  Allow sharing/redistribution: No  |  Bambu Handy only: No (CRITICAL: must be No so PC Bambu Studio users can scale & slice!)"),
        ("* Visibility: ", "Public"),
        ("⚠️ CRITICAL — Exclusive Model Program & AIGC Guardrail: ",
         "Leave 'Join the Exclusive Model Program' -> OFF / Unchecked, and check 'AI-Generated (AIGC)' -> Yes if prompted! "
         "Because MW_50AL started from a raw Tripo mesh (03_Tripo_Raw_90MB/) before full Blender ergonomic engineering, wrist un-pinching, "
         "and physical test printing, keeping Exclusive OFF guarantees 100% of your normal Download & Boost points with ZERO point-clawback risk."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # SECTION 4 — Rich-Text Copy-Paste Description
    doc.add_heading("Section 4 — Copy-Paste Rich-Text Description & Boost Me Copy", level=2)
    doc.add_paragraph("--- START COPY ---")

    doc.add_heading("Cyberpunk Circuit & Conduit Wearable Cosplay Bracer — Built-In 1-Inch Strap Slots + PDF Guide Included!", level=2)
    p_d1 = doc.add_paragraph()
    p_d1.add_run("PDF SIZING & 1-INCH STRAPPING GUIDE + 2-PLATE BAMBU .3MF INCLUDED! ").bold = True
    p_d1.add_run(
        "Upgrade your sci-fi, techwear, or dystopian cosplay with a sleek, hard-surface armored forearm gauntlet featuring "
        "a recessed processor core, bolted center armor belt, and exposed high-relief power conduits engineered specifically for real-world convention wear."
    )

    doc.add_heading("Engineered for Real-World Cosplay Comfort", level=3)
    for b, txt in [
        ('Built-In 1-Inch (25.4 mm) Strap Slots (Zero Glue Needed): ',
         'Plate 1 (StrapSlots variant) features 4 recessed, 45° self-supporting diamond-ceiling side slots (25.8 × 3.8 mm) '
         'sized for standard 1-inch (25.4 mm) wide nylon webbing, VELCRO ONE-WRAP, elastic, or leather buckle straps—flush with the inner cuff and completely outside the sculpted front artwork.'),
        ("2 Watertight STL Variants Included: ",
         "Choose Plate 1 (Built-In 1-Inch Strap Slots) for instant no-sew strapping, or Plate 2 (Clean Smooth Rim) if you prefer gluing adhesive Velcro or EVA pads inside the shell."),
        ("Slimmed 2.5 mm Shell & Zero Wrist Pinch: ",
         "Ergonomically hollowed to a lightweight, sleek 2.5 mm concave base wall at true 215 mm adult forearm length with an open, un-pinched wrist cuff—no clunky oversized stove-pipe look!"),
        ("Illustrated 2-Page PDF Guide Included: ",
         "Open the attached PDF under Documentation for the forearm measuring & Bambu Studio scaling chart (88% Petite to 114% XL), non-affiliate 1-inch strap BOM, step-by-step strap threading tips, and metallic dry-brush weathering guide."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(b).bold = True
        p.add_run(txt)

    doc.add_heading("Quick Specifications & Print Settings", level=3)
    t_sp = doc.add_table(rows=7, cols=2)
    t_sp.style = "Table Grid"
    for r_i, (sk, sv) in enumerate([
        ("Standard Scale (100%)", "215 mm forearm length (122.7 × 97.8 × 215.0 mm) — fits 256×256 mm beds (P2S / X1C / P1S / A1)"),
        ("Strap Width Compatibility", 'Standard 1-inch (25.4 mm) wide nylon webbing, Velcro One-Wrap, elastic, or leather straps'),
        ("Recommended Layer / Walls", "0.16 mm Optimal • 3 Wall Loops (Arachne) • 15% Gyroid Infill"),
        ("Orientation & Supports", "Standing upright on wrist rim • Organic Tree Supports (Build Plate Only, 0.20 mm Top Z) • 5 mm Brim"),
        ("Filament Recommendation", "Satin Titanium / Charcoal PLA for easy dry-brushing, or PETG for hot outdoor conventions"),
        ("Files Included", "2-Plate Bambu Studio .3MF + StrapSlots & Clean watertight STLs + 2-Page Illustrated PDF Guide"),
    ]):
        t_sp.rows[r_i].cells[0].text = sk
        t_sp.rows[r_i].cells[0].paragraphs[0].runs[0].bold = True
        t_sp.rows[r_i].cells[1].text = sv

    p_end = doc.add_paragraph()
    p_end.add_run(
        "\nPost a Make showing your paint scheme & strap setup — and drop a comment telling me which sci-fi or fantasy armor piece "
        "I should engineer next! — Kevin (@CosplayDad3D)"
    ).italic = True

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy (Purple Rocket Button)", level=3)
    b_title = "Upgraded Your Sci-Fi Cosplay? Toss a Boost!"
    b_msg = (
        "Slimming the shell to 2.5mm, un-pinching the wrist entry, engineering 4 support-free 1-inch strap slots, "
        "test-printing on Bambu, and writing the sizing & strapping PDF took real bench hours so you can strap up and hit the con floor fast. "
        "A free Boost fuels the next wearable armor drop!"
    )
    assert len(b_title) <= 60
    p1 = doc.add_paragraph(style="List Bullet")
    p1.add_run(f"Boost Title ({len(b_title)}/60 chars): ").bold = True
    p1.add_run(b_title)
    p2 = doc.add_paragraph(style="List Bullet")
    p2.add_run("Boost Message: ").bold = True
    p2.add_run(b_msg)

    # SECTION 5
    doc.add_heading("Section 5 — Step 3: Add Print Profile (.3MF)", level=2)
    prof_name = '0.16mm 2-Plate (1" Strap Slots + Clean Rim)'
    assert len(prof_name) <= 50
    for k, v in [
        (".3MF File to Upload: ", f"{OUT_3MF.name}  (right inside MakerWorld_Ready/)"),
        ("Print Profile Name: ", f"{prof_name}  [{len(prof_name)}/50 chars]"),
        ("Print Profile Cover Photo: ", "05_RealLife_3_InteriorTunnel_And_Slots_4x3.jpg  (clean real-print photo!)"),
        ("Print Profile Description: ",
         'Pre-oriented 2-plate Bambu Studio profile (256×256 mm P2S / X1C / P1S / A1 — no AMS required). '
         'Plate 1 prints the 215mm Bracer with 4 built-in support-free 1-inch (25.4mm) strap slots; Plate 2 prints the Clean Smooth-Rim variant. '
         '0.16mm layers, 3 Arachne walls, 15% Gyroid infill, 5mm outer brim, and Build-Plate-Only Organic Tree Supports (0.20mm Top Z) so outer armor relief stays 100% scar-free.'),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(out_path)
    print(f"[DOCX] Saved {out_path.name}", flush=True)
    return out_path


# ==============================================================================
# 6. INSTAGRAM POST & AD INSTRUCTIONS WORD DOC
# ==============================================================================
def build_instagram_docx() -> Path:
    out_path = IG_DIR / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading("MW_50AL — Instagram 4:5 Carousel, Reel & Meta Ad Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All 6 native 4:5 carousel files (5× 1440×1800 JPGs + 1× 1080×1350 Rule-D front show-face pendulum MP4) "
        "are ready in exact swipe order right inside Instagram_Ready/ (pro tip: also post Slide 3 standalone as a Reel!):"
    ).bold = True

    for s in [
        "01_IG_Hero_Cover_4x5_1440x1800.jpg  (Slide 1 — Real titanium-PLA EmberStage Hero cover)",
        "02_IG_Worn_On_Arm_1Inch_Straps_4x5_1440x1800.jpg  (Slide 2 — Worn on forearm showing 1-inch 25.4mm straps & buckles threading through built-in slots!)",
        "03_IG_ShowFace_Pendulum_Spin_4x5_1080x1350.mp4  (Slide 3 — 12.8s silky front show-face metallic pendulum spin — zero dark cavity!)",
        "04_IG_Variants_And_RealPrint_Detail_4x5_1440x1800.jpg  (Slide 4 — Built-in 1-inch Strap-Slots vs Clean Rim + real interior tunnel proof)",
        "05_IG_2Plate_3MF_And_Sizing_Guide_4x5_1440x1800.jpg  (Slide 5 — 2-Plate Bambu .3MF + Adult Forearm Scaling Chart + 2-page PDF Guide)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA End-Card)",
    ]:
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "Hate cosplay bracers that pinch your wrist or require messy hot-glued Velcro that peels off mid-con? 🤖⚡\n\n"
        "I engineered this Cyberpunk Circuit & Conduit Forearm Bracer (MW_50AL) with a slim 2.5mm concave tunnel "
        "and 4 built-in, support-free strap slots sized for standard 1-inch (25.4mm) wide nylon webbing, VELCRO ONE-WRAP, or leather buckle straps!\n\n"
        "• True 215mm adult forearm scale (plus a quick 88%–114% scaling chart in the included PDF guide)\n"
        "• 2 watertight STLs + 2-plate Bambu Studio .3mf (Strap-Slots OR Clean smooth rim)\n"
        "• Printed upright on a 256×256 bed with zero supports touching the sculpted circuit relief!\n\n"
        "💬 Comment BRACER (or tap the link in bio @cosplaydad3d) for the free MakerWorld download — mobile tip: "
        "tap Collect / Save on MakerWorld so it's waiting right in Bambu Studio on your PC!\n\n"
        "Would you finish this in weathered titanium silver, matte tactical black, or neon synthwave accents? 👇\n\n"
        "#3dprinting #cosplayarmor #bambulab #makerworld #cyberpunkcosplay #scificosplay #3dprintedarmor #cosplayprop "
        "#bracer #techwear #cosplaywip #makersgonnamake #cosplaydad3d"
    )
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Desktop Meta Ads Manager & Story Funnel Notes", level=2)
    for b, t in [
        ("Comment-to-DM Keyword: ", "BRACER  (after publishing on MakerWorld, run stamp_makerworld_url.py MW_50AL <LIVE_URL> --dm-keyword BRACER)"),
        ("Meta Ads Manager Audience: ", "Desktop Ads Manager ONLY (avoids 30% iOS Boost fee) • Interests: 3D Printing AND (Cosplay OR Cyberpunk OR Props) • $5/day Traffic campaign -> Live MakerWorld URL"),
        ("Story Link Sticker Label: ", 'FREE CYBERPUNK BRACER STL'),
    ]:
        p2 = doc.add_paragraph(style="List Bullet")
        p2.add_run(b).bold = True
        p2.add_run(t)

    doc.save(out_path)
    print(f"[DOCX] Saved {out_path.name}", flush=True)
    return out_path


# ==============================================================================
# 7. UPDATE MW_50AL MODEL_LISTING.md & RENDER PDF PREVIEW PAGES FOR QA
# ==============================================================================
def update_model_listing() -> None:
    md_path = PROJ_DIR / "MODEL_LISTING.md"
    md_path.write_text(
        """# Cyberpunk / Sci-Fi Tech-Armor Circuit & Conduit Forearm Bracer (`MW_50AL`)

- **Model Folder**: `MW_50AL_Cyberpunk_SciFi_Circuit_Conduit_Bracer` *(STLs Approved & Hard-Locked)*
- **Category**: Sci-Fi & Cyberpunk Armor • Wearable Hard-Surface Cosplay Bracer
- **Release Status**: **STAGE 2 MAKERWORLD READY** — Real Titanium-PLA EmberStage Photos + Forearm 1-Inch Strap Renders + Verified 2-Plate Bambu Studio `.3mf` + 2-Page Illustrated PDF Guide + Three-Folder Distribution Kit (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **Tags**: `cosplay, cosplay armor, bracer, gauntlet, vambrace, forearm armor, scifi, cyberpunk, techwear, futuristic, wearable, cosplay prop, strap slots, bambulab, CosplayDad3D`
- **Upload Checklist**:
  - [x] Wearable `2.5 mm` Slimmed & Un-Pinched **1-Inch Strap-Slots** `.stl` (`Cyberpunk_SciFi_Circuit_Conduit_Bracer_Slim2p5mm_StrapSlots_mm.stl`, `215 mm` forearm length, `4×` support-free `25.8 × 3.8 mm` slots for **1-inch / `25.4 mm`** wide straps) in `05_Final_STL_Under500k/`
  - [x] Wearable `2.5 mm` Slimmed & Un-Pinched **Clean Smooth-Rim** `.stl` (`Cyberpunk_SciFi_Circuit_Conduit_Bracer_Slim2p5mm_Clean_mm.stl`, `215 mm` forearm length) in `05_Final_STL_Under500k/`
  - [x] Original Decimated `.stl` (`Cyberpunk_SciFi_Circuit_Conduit_Bracer_v1.stl`) preserved read-only in `05_Final_STL_Under500k/`
  - [x] CLI-Verified Native Bambu Studio 2-Plate `.3mf` Print Profile (`Cyberpunk_SciFi_Circuit_Conduit_Bracer_2Plate_P2S.3mf`) in `06_Bambu_3MF_Profile/`
  - [x] Real Physical Titanium-PLA EmberStage Studio Photos (`01`–`10`) & Worn-On-Forearm 1-Inch Strap Cycles Renders (`11`–`12`) in `07_Real_Print_Photos/`
  - [x] 2-Page Illustrated Sizing, 1-Inch Strapping & Print Guide (`.docx` + `.pdf`) in `08_Build_Guide/`
  - [x] Complete Three-Folder Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **MakerWorld Published Date**: `Pending`

---

## MakerWorld Listing Description

```text
Cyberpunk Circuit & Conduit Wearable Cosplay Bracer — Built-In 1-Inch (25.4 mm) Strap Slots + 2-Page Illustrated PDF Guide & 2-Plate Bambu .3MF Included!

• Two True-Scale Wearable STL Variants Included (`215 mm` Adult Forearm Length, Sleek `2.5 mm` Concave Shell):
  1. `Cyberpunk_SciFi_Circuit_Conduit_Bracer_Slim2p5mm_StrapSlots_mm.stl` — Features 4 built-in, 45° self-supporting rear side slots (`25.8 × 3.8 mm`) sized for standard 1-inch (25.4 mm) wide nylon webbing, VELCRO ONE-WRAP, elastic, or leather buckle straps! 100% flush with the smooth inner arm tunnel and 100% outside the front sculpted artwork.
  2. `Cyberpunk_SciFi_Circuit_Conduit_Bracer_Slim2p5mm_Clean_mm.stl` — Clean smooth side rims if you prefer adhesive Velcro or EVA comfort pads inside the shell.
  - Uniformly scale in Bambu Studio (`88%` Petite `189 mm` → `100%` Standard `215 mm` → `114%` XL `245 mm`) using the included PDF sizing chart!

• Included Verified 2-Plate Bambu Studio `.3mf` Settings (`256 × 256 mm` P2S / X1C / P1S / A1):
  - Filament: Satin Titanium / Charcoal PLA or PETG
  - Layer Height: `0.16 mm` Optimal, `3` wall loops (Arachne), `15%` Gyroid infill, `5 mm` outer brim
  - Orientation & Supports: Standing upright on wrist rim with Organic Tree Supports (Build Plate Only, `0.20 mm` Top Z-distance) so supports never scar the sculpted outer face.

Questions or want to share your painted make? Message me on Instagram @CosplayDad3D!
```
""",
        encoding="utf-8",
    )
    print("[UPDATED] MODEL_LISTING.md", flush=True)


def main() -> None:
    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)
    if not OUT_3MF.exists():
        build_mw50_bambu_3mf()
    else:
        print(f"[3MF CACHED] Using verified {OUT_3MF.name} ({OUT_3MF.stat().st_size / 1e6:.2f} MB)", flush=True)
    build_rule_d_pendulum_media()
    build_makerworld_and_instagram_images()
    build_strapping_guide_pdf()
    build_upload_answers_docx()
    build_instagram_docx()
    update_model_listing()

    # Build companion Facebook_And_Community_Ready/ folder via official playbook script!
    print("[FB KIT] Running build_facebook_community_ready.py MW_50AL --archetype cosplay_led ...", flush=True)
    res = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "build_facebook_community_ready.py"), "MW_50AL", "--archetype", "cosplay_led"],
        capture_output=True, text=True,
    )
    print(res.stdout, flush=True)
    if res.returncode != 0:
        print(res.stderr, flush=True)
        raise RuntimeError(f"build_facebook_community_ready failed: {res.returncode}")

    print("\n=== ALL THREE FOLDERS COMPLETE FOR MW_50AL ===", flush=True)


if __name__ == "__main__":
    main()
