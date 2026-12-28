#!/usr/bin/env python3
"""
Stage Direct-Hosted 3D Models for the @CosplayDad3D MakerWorld-Style Web Storefront
===================================================================================
Copies audited `.3mf` print profiles (including Multi-Color AMS, Zero-Waste Color Split,
and Single-Color profiles), packages raw STL `.zip` packs, optimizes 4:3 gallery images
and 720p faststart 360-degree MP4 loops, syncs PDF build guides, and emits:

    pwa_public/models_catalog.json

Run anytime you add or update a direct-hosted model on `https://cosplaydad3d.web.app`.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import zipfile
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageOps

from cosplaydad.config import find_drive_root, find_workspace_root

DRIVE = find_drive_root()
WS = find_workspace_root()
MW_ROOT = DRIVE / "04_MakerWorld_Models"
PWA = WS / "pwa_public"


def fmt_size(path: Path) -> str:
    b = path.stat().st_size
    if b >= 1024 * 1024:
        return f"{b / (1024 * 1024):.1f} MB"
    return f"{b / 1024:.0f} KB"


def save_web_jpg(
    src: Path,
    dst: Path,
    target_size: tuple[int, int] = (1440, 1080),
    mode: str = "fit",
    bg: tuple[int, int, int] = (14, 18, 26),
    quality: int = 86,
) -> Path:
    """Save a crisp web-optimized JPEG (`fit` preserves full image with dark letterbox if needed; `cover` crops cleanly to 4:3)."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    if mode == "cover":
        out = ImageOps.fit(im, target_size, method=Image.Resampling.LANCZOS)
    elif mode == "maxwidth":
        w, h = im.size
        max_w = target_size[0]
        if w > max_w:
            nh = int(round(h * (max_w / w)))
            out = im.resize((max_w, nh), Image.Resampling.LANCZOS)
        else:
            out = im
    else:
        im.thumbnail(target_size, Image.Resampling.LANCZOS)
        if im.size == target_size:
            out = im
        else:
            out = Image.new("RGB", target_size, bg)
            ox = (target_size[0] - im.width) // 2
            oy = (target_size[1] - im.height) // 2
            out.paste(im, (ox, oy))
    out.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)
    return dst


def save_ams_panel_crop(src: Path, dst: Path, panel_idx: int, label: str = "") -> Path:
    """Crop, tight-frame, and upscale one of the 3 Bambu AMS preview panels so the hero fills ~78% of the 4:3 card."""
    from PIL import ImageDraw, ImageFont
    import numpy as np

    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGB")
    w, h = im.size
    pw = w // 3
    x0 = panel_idx * pw
    x1 = w if panel_idx == 2 else (panel_idx + 1) * pw
    # Strip the top 56px thin banner so we frame strictly on the 3D rendered objects
    crop = im.crop((x0, 56, x1, h))
    arr = np.array(crop)
    bg_rgb = tuple(int(v) for v in arr[-6, 6])
    diff = np.abs(arr.astype(np.int16) - np.array(bg_rgb, dtype=np.int16)).max(axis=2)
    ys, xs = np.where(diff > 10)
    if len(xs) > 20:
        pad = 22
        bx0 = max(0, int(xs.min()) - pad)
        by0 = max(0, int(ys.min()) - pad)
        bx1 = min(crop.width, int(xs.max()) + pad)
        by1 = min(crop.height, int(ys.max()) + pad)
        crop = crop.crop((bx0, by0, bx1, by1))

    # Scale up cleanly to fill ~78% of 1440x1080
    target_w, target_h = 1140, 820
    scale = min(target_w / max(1, crop.width), target_h / max(1, crop.height))
    nw, nh = max(1, int(round(crop.width * scale))), max(1, int(round(crop.height * scale)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", (1440, 1080), bg_rgb)
    ox = (1440 - nw) // 2
    oy = (1080 - nh) // 2 + 24
    canvas.paste(resized, (ox, oy))

    if label:
        draw = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 34)
        except Exception:
            font = ImageFont.load_default()
        bbox = draw.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        px, py = 28, 14
        rx0 = (1440 - (tw + 2 * px)) // 2
        ry0 = 44
        draw.rounded_rectangle(
            [rx0, ry0, rx0 + tw + 2 * px, ry0 + th + 2 * py],
            radius=28,
            fill=(16, 36, 28),
            outline=(20, 202, 118),
            width=3,
        )
        draw.text((rx0 + px, ry0 + py - 2), label, fill=(230, 255, 244), font=font)

    canvas.save(dst, "JPEG", quality=88, optimize=True, progressive=True)
    return dst


def transcode_web_mp4(src: Path, dst: Path) -> Path:
    """Transcode a 360-degree spin video to compact 720p H.264 faststart MP4 for smooth inline browser playback."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime and dst.stat().st_size > 100_000:
        return dst
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        shutil.copy2(src, dst)
        return dst
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(src),
        "-vf",
        "scale=960:720:force_original_aspect_ratio=decrease,pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v",
        "libx264",
        "-profile:v",
        "main",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "24",
        "-preset",
        "medium",
        "-an",
        "-movflags",
        "+faststart",
        str(dst),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return dst


def build_stl_zip(dst_zip: Path, folders_map: Dict[str, List[Path]]) -> Path:
    dst_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dst_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arc_folder, paths in folders_map.items():
            for p in paths:
                if p.exists():
                    arc = f"{arc_folder}/{p.name}" if arc_folder else p.name
                    zf.write(p, arc)
    return dst_zip


def stage_mw311a_rei() -> Dict[str, Any]:
    src = MW_ROOT / "MW_311A_Evangelion_Rei_Interface_Headset"
    mwr = src / "MakerWorld_Ready"
    p3 = src / "06_Bambu_3MF_Profile"
    stl_root = src / "05_Final_STL_Under500k"
    turn = src / "01_4Pose_Turnarounds"

    dl_dir = PWA / "files" / "dl" / "mw311a_rei"
    img_dir = PWA / "images" / "mw311a_rei"
    guide_dst = PWA / "files" / "guides" / "MW_311A_Rei_Interface_Headset_Build_Guide.pdf"
    dl_dir.mkdir(parents=True, exist_ok=True)
    img_dir.mkdir(parents=True, exist_ok=True)
    guide_dst.parent.mkdir(parents=True, exist_ok=True)

    # 1. Direct .3mf print profiles (including 3-Color AMS & Combined 4-Color AMS!)
    f_ams3 = dl_dir / "MW_311A_Rei_SinglePrint_3Color_AMS_Bambu_P2S.3mf"
    f_zw = dl_dir / "MW_311A_Rei_MultiPart_ZeroWaste_Bambu_P2S.3mf"
    f_sc = dl_dir / "MW_311A_Rei_SingleColor_1Plate_Bambu_P2S.3mf"
    f_combo = dl_dir / "MW_311_Combined_Rei_And_Asuka_4Color_AMS_Bambu_P2S.3mf"

    shutil.copy2(p3 / "MW_311A_Rei_Interface_Headset_SinglePrint_3Color_AMS_Bambu_P2S.3mf", f_ams3)
    shutil.copy2(p3 / "MW_311A_Rei_Interface_Headset_MultiPart_ZeroWaste_Bambu_P2S.3mf", f_zw)
    shutil.copy2(p3 / "MW_311A_Rei_Interface_Headset_SingleColor_1Plate_Bambu_P2S.3mf", f_sc)
    shutil.copy2(p3 / "MW_311_Combined_Rei_And_Asuka_SinglePrint_4Color_AMS_Bambu_P2S.3mf", f_combo)

    # 2. All-STLs ZIP (18 watertight STLs: 1-Piece + Zero-Waste Color Split + AMS Flush Sub-Parts)
    f_stls_zip = dl_dir / "MW_311A_Rei_All_18_STLs_Pack.zip"
    build_stl_zip(
        f_stls_zip,
        {
            "01_Fast_1Piece_Pair": sorted((stl_root / "03_Monolithic_PaintReady").glob("*.stl")),
            "02_NoAMS_ZeroWaste_ColorSplit": sorted((stl_root / "01_MultiPart_ZeroWaste").glob("*.stl")),
            "03_AMS_Flush_SubParts": sorted((stl_root / "02_AMS_SubParts_Flush").glob("*.stl")),
        },
    )

    # 3. Build Guide PDF
    shutil.copy2(mwr / "10_DOC_Easy_Build_And_Clip_Guide.pdf", guide_dst)

    # 4. Web-optimized gallery & plate audit previews
    save_web_jpg(mwr / "01_Cover_Web_4x3_2400x1800.jpg", img_dir / "01_cover.jpg", mode="cover")
    save_web_jpg(mwr / "03_RealLife_1_FinishedPair_FrontHero_4x3.jpg", img_dir / "02_real_front.jpg", mode="cover")
    save_web_jpg(mwr / "04_RealLife_2_FinishedPair_SideProfile_125deg_4x3.jpg", img_dir / "03_real_side.jpg", mode="cover")
    save_web_jpg(mwr / "05b_RealLife_4_FinishedPair_FrontNose_215deg_4x3.jpg", img_dir / "04_real_nose.jpg", mode="cover")
    save_ams_panel_crop(p3 / "MW_311_SinglePrint_AMS_Bambu_Color_Preview.jpg", img_dir / "05_ams_3color_preview.jpg", 0, "BAMBU AMS 3-COLOR .3MF PREVIEW • WHITE / BLACK / SILVER")
    save_ams_panel_crop(p3 / "MW_311_SinglePrint_AMS_Bambu_Color_Preview.jpg", img_dir / "05b_ams_combo_preview.jpg", 2, "BONUS 4-COLOR AMS .3MF • REI + ASUKA ALL 4 CLIPS IN 1 PRINT")
    save_web_jpg(turn / "MW_311A_Rei_Interface_Headset_MultiColor_Studio_Showcase.jpg", img_dir / "06_studio_exploded.jpg", mode="fit")
    save_web_jpg(mwr / "06_Gallery_1_Feature_Callouts_4x3.jpg", img_dir / "07_features.jpg", mode="cover")
    save_web_jpg(mwr / "07_Gallery_2_Universal_HairClip_Fitment_CAD_4x3.jpg", img_dir / "08_hairclip_fit.jpg", mode="cover")
    save_web_jpg(mwr / "05_RealLife_3_Bambu_PEI_BuildPlate_Overhead.jpg", img_dir / "09_buildplate_real.jpg", mode="cover")
    transcode_web_mp4(mwr / "08b_360_Spin_4x3.mp4", img_dir / "10_spin_360.mp4")

    # Plate audits
    save_web_jpg(p3 / "MW_311A_Rei_Interface_Headset_SinglePrint_3Color_AMS_Bambu_P2S_PlateAudit_3D.jpg", img_dir / "plate_ams_3color.jpg", (1440, 1080), mode="maxwidth")
    save_web_jpg(p3 / "MW_311A_Rei_Interface_Headset_MultiPart_ZeroWaste_Bambu_P2S_PlateAudit_3D.jpg", img_dir / "plate_zerowaste.jpg", (1440, 1080), mode="maxwidth")
    save_web_jpg(p3 / "MW_311A_Rei_Interface_Headset_SingleColor_1Plate_Bambu_P2S_PlateAudit_3D.jpg", img_dir / "plate_single.jpg", (1440, 1080), mode="maxwidth")
    save_web_jpg(p3 / "MW_311_Combined_Rei_And_Asuka_SinglePrint_4Color_AMS_Bambu_P2S_PlateAudit_3D.jpg", img_dir / "plate_combined_4color.jpg", (1440, 1080), mode="maxwidth")

    return {
        "id": "mw311a-rei-interface-headset",
        "code": "MW_311A",
        "slug": "rei",
        "url": "/rei/",
        "title": "Evangelion Rei Ayanami Interface Headset (Hair Clips Pair)",
        "short_title": "Rei Ayanami Interface Headset",
        "subtitle": "Anime-accurate left & right cosplay headset clips with built-in 45 mm alligator & 50 mm French barrette bay — includes 3-Color AMS, Zero-Waste Color-Split, Fast 1-Plate & Combined 4-Color AMS .3MF profiles!",
        "franchise": "Neon Genesis Evangelion",
        "category": "Anime Headsets & Hair Props",
        "filter_tags": ["ams", "anime", "real-print", "a1-mini"],
        "badges": ["🎨 3-COLOR AMS .3MF", "✅ REAL PRINT VERIFIED", "A1 MINI READY"],
        "featured_rank": 1,
        "published_date": "2026-12-26",
        "creator": "@CosplayDad3D",
        "license": "Free for Personal Cosplay Use (Non-Commercial)",
        "printer_fit": ["A1 Mini", "A1", "P1S", "P2S", "X1C", "H2D", "Any 180mm+"],
        "dimensions_mm": "38.6 × 76.0 × 28.8 mm per clip",
        "summary_stats": {
            "print_time": "2h 42m",
            "filament_g": "42.7 g",
            "profiles_count": 4,
            "hardware": "No screws (slide-in hair clip)",
        },
        "colors": [
            {"name": "Matte White PLA", "hex": "#F4F4F2"},
            {"name": "Matte Black PLA", "hex": "#1E2229"},
            {"name": "Silk Silver PLA", "hex": "#C4C9D0"},
        ],
        "cover_image": "/images/mw311a_rei/01_cover.jpg",
        "related_model_id": "mw311b-asuka-interface-headset",
        "related_callout": "Building both pilots? Check out the matching Asuka Langley Interface Headset (MW_311B) — or download the 4-Color Combined AMS .3MF right here to print ALL FOUR clips in one shot!",
        "gallery": [
            {"type": "image", "src": "/images/mw311a_rei/01_cover.jpg", "caption": "Real 3D-printed & finished Rei Ayanami Interface Headset pair (left + right)"},
            {"type": "image", "src": "/images/mw311a_rei/05_ams_3color_preview.jpg", "caption": "3-Color Single-Print AMS .3MF Preview — White, Matte Black & Silk Silver pre-colored in Bambu Studio!"},
            {"type": "video", "src": "/images/mw311a_rei/10_spin_360.mp4", "poster": "/images/mw311a_rei/02_real_front.jpg", "caption": "360° EmberStage Turntable Spin — real physical printed pair"},
            {"type": "image", "src": "/images/mw311a_rei/02_real_front.jpg", "caption": "Finished real print — crisp parabolic silver sensor dish & dark interface seam"},
            {"type": "image", "src": "/images/mw311a_rei/03_real_side.jpg", "caption": "Side profile — sweeping anime silhouette with hidden underside hair-clip bay"},
            {"type": "image", "src": "/images/mw311a_rei/06_studio_exploded.jpg", "caption": "Zero-Waste Multi-Part Color Split exploded view & underside clip-through bridge"},
            {"type": "image", "src": "/images/mw311a_rei/08_hairclip_fit.jpg", "caption": "Universal Hair-Clip Bay — fits standard 45 mm alligator wig clips OR 50 mm French barrettes with zero glue"},
            {"type": "image", "src": "/images/mw311a_rei/07_features.jpg", "caption": "Key engineering callouts & fit dimensions (38.6 × 76.0 × 28.8 mm per clip)"},
            {"type": "image", "src": "/images/mw311a_rei/05b_ams_combo_preview.jpg", "caption": "Bonus 4-Color AMS Combo .3MF — print BOTH Rei & Asuka pairs on a single build plate!"},
            {"type": "image", "src": "/images/mw311a_rei/09_buildplate_real.jpg", "caption": "Real print right on the Bambu Lab Textured PEI build plate"},
        ],
        "profiles": [
            {
                "id": "rei_ams_3color",
                "name": "3-Color Single-Print AMS Pair (White + Black + Silver)",
                "badge": "RECOMMENDED • AMS",
                "badge_tone": "green",
                "recommended": True,
                "filename": f_ams3.name,
                "download_url": f"/files/dl/mw311a_rei/{f_ams3.name}",
                "size": fmt_size(f_ams3),
                "plates": 1,
                "objects": "2 multi-color clips (L + R)",
                "layer_height": "0.16 mm",
                "nozzle": "0.4 mm",
                "walls": "3 walls",
                "infill": "15% Gyroid",
                "supports": "Tree Auto (Build Plate Only)",
                "brim": "5 mm outer",
                "print_time": "~4h 15m (AMS)",
                "filament_g": "~55 g (incl. purge)",
                "printer": "Bambu Lab P2S / X1C / P1S / A1 / A1 Mini + AMS",
                "colors": [
                    {"slot": 1, "name": "White PLA", "hex": "#F4F4F2"},
                    {"slot": 2, "name": "Matte Black PLA", "hex": "#1E2229"},
                    {"slot": 3, "name": "Silk Silver PLA", "hex": "#C4C9D0"},
                ],
                "plate_audit_img": "/images/mw311a_rei/plate_ams_3color.jpg",
                "preview_img": "/images/mw311a_rei/05_ams_3color_preview.jpg",
                "notes": "Open in Bambu Studio and hit Print! Both Left and Right Rei clips are pre-assembled from 4 flush color sub-parts (White Front Crown + White Rear Tail + Black Inner Chassis Seam + Silver Parabolic Sensor Dish). Zero painting, zero glue!",
                "plate_breakdown": [
                    "Plate 1: Rei Left & Right Clips — 3-Color AMS Single-Print Assembly (Slots 1 White, 2 Black, 3 Silver)"
                ],
            },
            {
                "id": "rei_zerowaste_multipart",
                "name": "Multi-Color Zero-Waste Split (3 Plates • NO AMS Needed!)",
                "badge": "NO AMS • ZERO WASTE",
                "badge_tone": "cyan",
                "recommended": False,
                "filename": f_zw.name,
                "download_url": f"/files/dl/mw311a_rei/{f_zw.name}",
                "size": fmt_size(f_zw),
                "plates": 3,
                "objects": "8 keyed parts (L + R)",
                "layer_height": "0.12 mm Fine",
                "nozzle": "0.4 mm",
                "walls": "3 walls",
                "infill": "15% Gyroid",
                "supports": "Tree Hybrid (Plates 1–2) / Zero (Plate 3)",
                "brim": "5 mm outer",
                "print_time": "~3h 10m total",
                "filament_g": "~51 g (0 purge waste!)",
                "printer": "ANY 3D Printer (No AMS required!)",
                "colors": [
                    {"slot": 1, "name": "White PLA (~23g)", "hex": "#F4F4F2"},
                    {"slot": 2, "name": "Matte Black PLA (~27g)", "hex": "#1E2229"},
                    {"slot": 3, "name": "Silk Silver PLA (~1g)", "hex": "#C4C9D0"},
                ],
                "plate_audit_img": "/images/mw311a_rei/plate_zerowaste.jpg",
                "preview_img": "/images/mw311a_rei/06_studio_exploded.jpg",
                "notes": "Crisp 3-color result on ANY single-extruder printer with zero filament poop! Prints White shells on Plate 1, Matte Black core on Plate 2, and support-free Silver parabolic dishes on Plate 3, then keys together cleanly with a drop of super glue.",
                "plate_breakdown": [
                    "Plate 1 (White): Front Crown L/R + Rear Tail L/R (4 parts)",
                    "Plate 2 (Matte Black): Inner Chassis Core & Seam L/R (2 parts)",
                    "Plate 3 (Silk Silver): Parabolic Sensor Dish Inserts L/R — Zero Supports (2 parts)",
                ],
            },
            {
                "id": "rei_singlecolor_fast",
                "name": "Fast 1-Plate Single-Color Pair (Paint-Ready)",
                "badge": "FASTEST • 2h 42m",
                "badge_tone": "amber",
                "recommended": False,
                "filename": f_sc.name,
                "download_url": f"/files/dl/mw311a_rei/{f_sc.name}",
                "size": fmt_size(f_sc),
                "plates": 1,
                "objects": "2 solid 1-piece clips (L + R)",
                "layer_height": "0.16 mm",
                "nozzle": "0.4 mm",
                "walls": "3 walls",
                "infill": "15% Gyroid",
                "supports": "Tree Hybrid (Build Plate Only)",
                "brim": "5 mm outer",
                "print_time": "2h 42m",
                "filament_g": "42.7 g",
                "printer": "Bambu Lab A1 Mini / A1 / P1S / P2S / X1C",
                "colors": [
                    {"slot": 1, "name": "White PLA Basic (42.7g)", "hex": "#F4F4F2"},
                ],
                "plate_audit_img": "/images/mw311a_rei/plate_single.jpg",
                "preview_img": "/images/mw311a_rei/02_real_front.jpg",
                "notes": "Exact print profile used for the real finished photos above! Prints both monolithic clips in 2h 42m using 42.7 g of White PLA, then touch up the recessed seam and sensor dish with black & silver acrylic paint pens.",
                "plate_breakdown": [
                    "Plate 1 (White): 1-Piece Left & Right Rei Headset Clips (2 solid parts)"
                ],
            },
            {
                "id": "mw311_combined_4color_ams",
                "name": "BONUS: Combined Rei + Asuka 4-Color Single-Print AMS Set",
                "badge": "4-COLOR COMBO • ALL 4 CLIPS",
                "badge_tone": "pink",
                "recommended": False,
                "filename": f_combo.name,
                "download_url": f"/files/dl/mw311a_rei/{f_combo.name}",
                "size": fmt_size(f_combo),
                "plates": 1,
                "objects": "4 multi-color clips (Rei L/R + Asuka L/R)",
                "layer_height": "0.16 mm",
                "nozzle": "0.4 mm",
                "walls": "3 walls",
                "infill": "15% Gyroid",
                "supports": "Tree Auto (Build Plate Only)",
                "brim": "5 mm outer",
                "print_time": "~6h 30m (4-Color AMS)",
                "filament_g": "~110 g total",
                "printer": "Bambu Lab P2S / X1C / P1S / A1 + 4-Slot AMS",
                "colors": [
                    {"slot": 1, "name": "White PLA", "hex": "#F4F4F2"},
                    {"slot": 2, "name": "Matte Black PLA", "hex": "#1E2229"},
                    {"slot": 3, "name": "Silk Silver PLA", "hex": "#C4C9D0"},
                    {"slot": 4, "name": "Crimson Red PLA", "hex": "#C61A22"},
                ],
                "plate_audit_img": "/images/mw311a_rei/plate_combined_4color.jpg",
                "preview_img": "/images/mw311a_rei/05b_ams_combo_preview.jpg",
                "notes": "Load White, Black, Silver, and Crimson Red into your 4-slot AMS and print BOTH Rei's AND Asuka's complete cosplay headset pairs in a single overnight job — splitting the filament purge across all 4 clips!",
                "plate_breakdown": [
                    "Plate 1: Rei Pair (White/Black/Silver) + Asuka Pair (Crimson Red/Black) — 4 Complete Clips"
                ],
            },
        ],
        "extra_downloads": [
            {
                "label": "All 18 Raw STLs Pack (.zip)",
                "desc": "Includes 1-Piece L/R, 8 Zero-Waste Color-Split STLs, and 8 AMS Flush Sub-Part STLs for any slicer.",
                "url": f"/files/dl/mw311a_rei/{f_stls_zip.name}",
                "size": fmt_size(f_stls_zip),
                "kind": "zip",
                "icon": "📦",
            },
            {
                "label": "Illustrated Easy Build & Hair-Clip Guide (.pdf)",
                "desc": "Step-by-step print tips, zero-waste glue order, and how to slide in 45 mm alligator clips or 50 mm barrettes.",
                "url": "/files/guides/MW_311A_Rei_Interface_Headset_Build_Guide.pdf",
                "size": fmt_size(guide_dst),
                "kind": "pdf",
                "icon": "📖",
            },
        ],
        "highlights": [
            "4 ready-to-slice Bambu Studio .3mf profiles: 3-Color AMS Single-Print, Zero-Waste No-AMS Color Split, Fast 2h 42m Single-Color Pair, AND Bonus 4-Color Rei + Asuka Combo!",
            "True left & right mirror geometry (38.6 × 76.0 × 28.8 mm per clip) with crisp parabolic top sensor dish and recessed dark neural-link seam.",
            "Built-in Universal Hair-Clip Bay underneath — slides straight onto standard 45 mm metal alligator wig clips OR 50 mm French spring barrettes with zero glue required.",
            "Fits every printer including Bambu Lab A1 Mini (180 mm) at full 100% scale with tons of room to spare.",
            "100% original native parametric CAD — zero AI mesh artifacts, watertight 2-manifold geometry verified with 0.00 mm³ part clashes.",
        ],
        "bom": [
            {"item": "White PLA (PLA Basic or PLA Tough+)", "color": "#F4F4F2", "qty": "~23–43 g", "notes": "Outer aerodynamic shells (or full 1-piece pair)"},
            {"item": "Matte Black PLA", "color": "#1E2229", "qty": "~27 g", "notes": "Inner chassis core & dark wrap seam (AMS or Zero-Waste split)"},
            {"item": "Silk Silver PLA", "color": "#C4C9D0", "qty": "~1–2 g", "notes": "Top parabolic sensor dish insert (AMS or Zero-Waste split)"},
            {"item": "45 mm Alligator Wig Clips OR 50 mm French Barrettes", "color": "", "qty": "2 pcs (optional)", "notes": "Hardware: NONE to print — slide standard clips right under the built-in center bridge to wear!"},
        ],
        "quick_steps": [
            "Pick your favorite .3mf profile on the right (3-Color AMS for hands-off color, Zero-Waste Split for non-AMS multi-color, or Fast 1-Plate for 2h 42m single-color).",
            "Open the .3mf in Bambu Studio or OrcaSlicer — layer height, walls, gyroid infill, 5 mm outer brim, and build-plate-only tree supports are already configured.",
            "Snap off the underside tree supports cleanly (all cosmetic top curves stay completely untouched!).",
            "If printing the Zero-Waste Color Split, dry-fit the Front Crown, Rear Tail, and Silver Parabolic Dish onto the Black Core and tack with a tiny drop of CA super glue.",
            "Slide a standard 45 mm metal alligator wig clip or 50 mm French barrette right under the underside bridge — clip into your wig and you're convention-ready!",
        ],
        "tags": ["evangelion", "rei ayanami", "interface headset", "ams multicolor", "cosplay", "hair clip", "wig clip", "anime cosplay", "3mf"],
    }


def stage_mw311b_asuka() -> Dict[str, Any]:
    src = MW_ROOT / "MW_311B_Evangelion_Asuka_Interface_Headset"
    mwr = src / "MakerWorld_Ready"
    p3 = src / "06_Bambu_3MF_Profile"
    stl_root = src / "05_Final_STL_Under500k"
    turn = src / "01_4Pose_Turnarounds"

    dl_dir = PWA / "files" / "dl" / "mw311b_asuka"
    img_dir = PWA / "images" / "mw311b_asuka"
    guide_dst = PWA / "files" / "guides" / "MW_311B_Asuka_Interface_Headset_Build_Guide.pdf"
    dl_dir.mkdir(parents=True, exist_ok=True)
    img_dir.mkdir(parents=True, exist_ok=True)
    guide_dst.parent.mkdir(parents=True, exist_ok=True)

    # 1. Direct .3mf print profiles (including 2-Color AMS & shared Combined 4-Color AMS!)
    f_ams2 = dl_dir / "MW_311B_Asuka_SinglePrint_2Color_AMS_Bambu_P2S.3mf"
    f_zw = dl_dir / "MW_311B_Asuka_MultiPart_ZeroWaste_Bambu_P2S.3mf"
    f_sc = dl_dir / "MW_311B_Asuka_SingleColor_1Plate_Bambu_P2S.3mf"
    f_combo_shared = PWA / "files" / "dl" / "mw311a_rei" / "MW_311_Combined_Rei_And_Asuka_4Color_AMS_Bambu_P2S.3mf"

    shutil.copy2(p3 / "MW_311B_Asuka_Interface_Headset_SinglePrint_2Color_AMS_Bambu_P2S.3mf", f_ams2)
    shutil.copy2(p3 / "MW_311B_Asuka_Interface_Headset_MultiPart_ZeroWaste_Bambu_P2S.3mf", f_zw)
    shutil.copy2(p3 / "MW_311B_Asuka_Interface_Headset_SingleColor_1Plate_Bambu_P2S.3mf", f_sc)

    # 2. All-STLs ZIP (14 watertight STLs)
    f_stls_zip = dl_dir / "MW_311B_Asuka_All_14_STLs_Pack.zip"
    build_stl_zip(
        f_stls_zip,
        {
            "01_Fast_1Piece_Pair": sorted((stl_root / "03_Monolithic_PaintReady").glob("*.stl")),
            "02_NoAMS_ZeroWaste_ColorSplit": sorted((stl_root / "01_MultiPart_ZeroWaste").glob("*.stl")),
            "03_AMS_Flush_SubParts": sorted((stl_root / "02_AMS_SubParts_Flush").glob("*.stl")),
        },
    )

    # 3. Build Guide PDF
    shutil.copy2(mwr / "10_DOC_Easy_Build_And_Clip_Guide.pdf", guide_dst)

    # 4. Web-optimized gallery & plate audit previews
    save_web_jpg(mwr / "01_Cover_Web_4x3_2400x1800.jpg", img_dir / "01_cover.jpg", mode="cover")
    save_web_jpg(mwr / "03_RealLife_1_FinishedPair_35deg_Hero_4x3.jpg", img_dir / "02_real_hero.jpg", mode="cover")
    save_web_jpg(mwr / "04_RealLife_2_FinishedPair_325deg_Stacked_4x3.jpg", img_dir / "03_real_stacked.jpg", mode="cover")
    save_web_jpg(mwr / "05_RealLife_3_Overhead_ChevronDetail_CloseUp_4x3.jpg", img_dir / "04_real_chevron.jpg", mode="cover")
    save_ams_panel_crop(p3 / "MW_311_SinglePrint_AMS_Bambu_Color_Preview.jpg", img_dir / "05_ams_2color_preview.jpg", 1, "BAMBU AMS 2-COLOR .3MF PREVIEW • CRIMSON RED / BLACK")
    save_web_jpg(turn / "MW_311B_Asuka_Interface_Headset_MultiColor_Studio_Showcase.jpg", img_dir / "06_studio_exploded.jpg", mode="fit")
    save_web_jpg(mwr / "06_Gallery_1_Feature_Callouts_4x3.jpg", img_dir / "07_features.jpg", mode="cover")
    save_web_jpg(mwr / "07_Gallery_2_Universal_HairClip_Fitment_CAD_4x3.jpg", img_dir / "08_hairclip_fit.jpg", mode="cover")
    save_web_jpg(mwr / "05c_RealLife_5_RawUnpaintedWhite_PrePaint_4x3.jpg", img_dir / "09_raw_prepaint.jpg", mode="cover")
    transcode_web_mp4(mwr / "08b_360_Spin_4x3.mp4", img_dir / "10_spin_360.mp4")

    # Plate audits
    save_web_jpg(p3 / "MW_311B_Asuka_Interface_Headset_SinglePrint_2Color_AMS_Bambu_P2S_PlateAudit_3D.jpg", img_dir / "plate_ams_2color.jpg", (1440, 1080), mode="maxwidth")
    save_web_jpg(p3 / "MW_311B_Asuka_Interface_Headset_MultiPart_ZeroWaste_Bambu_P2S_PlateAudit_3D.jpg", img_dir / "plate_zerowaste.jpg", (1440, 1080), mode="maxwidth")
    save_web_jpg(p3 / "MW_311B_Asuka_Interface_Headset_SingleColor_1Plate_Bambu_P2S_PlateAudit_3D.jpg", img_dir / "plate_single.jpg", (1440, 1080), mode="maxwidth")

    return {
        "id": "mw311b-asuka-interface-headset",
        "code": "MW_311B",
        "slug": "asuka",
        "url": "/asuka/",
        "title": "Evangelion Asuka Langley Interface Headset (Hair Clips Pair)",
        "short_title": "Asuka Langley Interface Headset",
        "subtitle": "Signature crimson & black chevron cosplay headset clips with built-in 45 mm alligator & 50 mm French barrette bay — includes 2-Color AMS, Zero-Waste Color-Split, Fast 1-Plate & Combined 4-Color AMS .3MF profiles!",
        "franchise": "Neon Genesis Evangelion",
        "category": "Anime Headsets & Hair Props",
        "filter_tags": ["ams", "anime", "real-print", "a1-mini"],
        "badges": ["🎨 2-COLOR AMS .3MF", "✅ REAL PRINT VERIFIED", "A1 MINI READY"],
        "featured_rank": 2,
        "published_date": "2026-12-26",
        "creator": "@CosplayDad3D",
        "license": "Free for Personal Cosplay Use (Non-Commercial)",
        "printer_fit": ["A1 Mini", "A1", "P1S", "P2S", "X1C", "H2D", "Any 180mm+"],
        "dimensions_mm": "37.6 × 78.0 × 31.2 mm per clip",
        "summary_stats": {
            "print_time": "2h 39m",
            "filament_g": "42.6 g",
            "profiles_count": 4,
            "hardware": "No screws (slide-in hair clip)",
        },
        "colors": [
            {"name": "Crimson Red PLA", "hex": "#C61A22"},
            {"name": "Matte Black PLA", "hex": "#1E2229"},
        ],
        "cover_image": "/images/mw311b_asuka/01_cover.jpg",
        "related_model_id": "mw311a-rei-interface-headset",
        "related_callout": "Want Unit-00 too? Check out the matching Rei Ayanami Interface Headset (MW_311A) — or grab the 4-Color Combined AMS .3MF right here to print ALL FOUR clips on one plate!",
        "gallery": [
            {"type": "image", "src": "/images/mw311b_asuka/01_cover.jpg", "caption": "Real 3D-printed & finished Asuka Langley Interface Headset pair in Crimson Red + Gloss Black seam"},
            {"type": "image", "src": "/images/mw311b_asuka/05_ams_2color_preview.jpg", "caption": "2-Color Single-Print AMS .3MF Preview — Crimson Red & Matte Black pre-colored in Bambu Studio!"},
            {"type": "video", "src": "/images/mw311b_asuka/10_spin_360.mp4", "poster": "/images/mw311b_asuka/02_real_hero.jpg", "caption": "360° EmberStage Turntable Spin — real physical printed crimson pair"},
            {"type": "image", "src": "/images/mw311b_asuka/02_real_hero.jpg", "caption": "Finished real print — sculpted crown & razor-clean chevron visor wrap"},
            {"type": "image", "src": "/images/mw311b_asuka/03_real_stacked.jpg", "caption": "Stacked angle showing sweeping anime curves and smooth top finish"},
            {"type": "image", "src": "/images/mw311b_asuka/04_real_chevron.jpg", "caption": "Overhead macro close-up of the recessed black chevron seam"},
            {"type": "image", "src": "/images/mw311b_asuka/06_studio_exploded.jpg", "caption": "Zero-Waste Multi-Part Color Split exploded assembly & underside hair-clip bridge"},
            {"type": "image", "src": "/images/mw311b_asuka/08_hairclip_fit.jpg", "caption": "Universal Hair-Clip Bay — fits standard 45 mm alligator wig clips OR 50 mm French barrettes"},
            {"type": "image", "src": "/images/mw311b_asuka/07_features.jpg", "caption": "Key engineering callouts & measured dimensions (37.6 × 78.0 × 31.2 mm per clip)"},
            {"type": "image", "src": "/images/mw311a_rei/05b_ams_combo_preview.jpg", "caption": "Bonus 4-Color AMS Combo .3MF — print BOTH Rei & Asuka pairs on one plate!"},
        ],
        "profiles": [
            {
                "id": "asuka_ams_2color",
                "name": "2-Color Single-Print AMS Pair (Crimson Red + Black)",
                "badge": "RECOMMENDED • AMS",
                "badge_tone": "green",
                "recommended": True,
                "filename": f_ams2.name,
                "download_url": f"/files/dl/mw311b_asuka/{f_ams2.name}",
                "size": fmt_size(f_ams2),
                "plates": 1,
                "objects": "2 multi-color clips (L + R)",
                "layer_height": "0.16 mm",
                "nozzle": "0.4 mm",
                "walls": "3 walls",
                "infill": "15% Gyroid",
                "supports": "Tree Auto (Build Plate Only)",
                "brim": "5 mm outer",
                "print_time": "~3h 55m (AMS)",
                "filament_g": "~52 g (incl. purge)",
                "printer": "Bambu Lab P2S / X1C / P1S / A1 / A1 Mini + AMS",
                "colors": [
                    {"slot": 1, "name": "Crimson Red PLA", "hex": "#C61A22"},
                    {"slot": 2, "name": "Matte Black PLA", "hex": "#1E2229"},
                ],
                "plate_audit_img": "/images/mw311b_asuka/plate_ams_2color.jpg",
                "preview_img": "/images/mw311b_asuka/05_ams_2color_preview.jpg",
                "notes": "Load Crimson Red in Slot 1 and Matte Black in Slot 2 and hit Print! Each clip is a flush 3-part AMS assembly (Lower Nose Cap Red + Upper Crown Tail Red + Matte Black Inner Chassis Seam) — zero painting and zero assembly!",
                "plate_breakdown": [
                    "Plate 1: Asuka Left & Right Clips — 2-Color AMS Single-Print Assembly (Slots 1 Crimson Red, 2 Matte Black)"
                ],
            },
            {
                "id": "asuka_zerowaste_multipart",
                "name": "Multi-Color Zero-Waste Split (2 Plates • NO AMS Needed!)",
                "badge": "NO AMS • ZERO WASTE",
                "badge_tone": "cyan",
                "recommended": False,
                "filename": f_zw.name,
                "download_url": f"/files/dl/mw311b_asuka/{f_zw.name}",
                "size": fmt_size(f_zw),
                "plates": 2,
                "objects": "6 keyed parts (L + R)",
                "layer_height": "0.12 mm Fine",
                "nozzle": "0.4 mm",
                "walls": "3 walls",
                "infill": "15% Gyroid",
                "supports": "Tree Hybrid (Build Plate Only)",
                "brim": "5 mm outer",
                "print_time": "~2h 55m total",
                "filament_g": "~59 g (0 purge waste!)",
                "printer": "ANY 3D Printer (No AMS required!)",
                "colors": [
                    {"slot": 1, "name": "Crimson Red PLA (~28g)", "hex": "#C61A22"},
                    {"slot": 2, "name": "Matte Black PLA (~31g)", "hex": "#1E2229"},
                ],
                "plate_audit_img": "/images/mw311b_asuka/plate_zerowaste.jpg",
                "preview_img": "/images/mw311b_asuka/06_studio_exploded.jpg",
                "notes": "Two-color factory-crisp seam with ZERO AMS filament waste! Plate 1 prints all 4 Crimson Red outer armor shells; Plate 2 prints both Matte Black inner cores with integral black chevron seam — snap and glue cleanly!",
                "plate_breakdown": [
                    "Plate 1 (Crimson Red): Lower Nose Cap L/R + Upper Crown Tail L/R (4 parts)",
                    "Plate 2 (Matte Black): Inner Chassis Core & Visor Seam L/R (2 parts)",
                ],
            },
            {
                "id": "asuka_singlecolor_fast",
                "name": "Fast 1-Plate Single-Color Pair (Paint-Ready)",
                "badge": "FASTEST • 2h 39m",
                "badge_tone": "amber",
                "recommended": False,
                "filename": f_sc.name,
                "download_url": f"/files/dl/mw311b_asuka/{f_sc.name}",
                "size": fmt_size(f_sc),
                "plates": 1,
                "objects": "2 solid 1-piece clips (L + R)",
                "layer_height": "0.16 mm",
                "nozzle": "0.4 mm",
                "walls": "3 walls",
                "infill": "15% Gyroid",
                "supports": "Tree Hybrid (Build Plate Only)",
                "brim": "5 mm outer",
                "print_time": "2h 39m",
                "filament_g": "42.6 g",
                "printer": "Bambu Lab A1 Mini / A1 / P1S / P2S / X1C",
                "colors": [
                    {"slot": 1, "name": "Crimson Red PLA (42.6g)", "hex": "#C61A22"},
                ],
                "plate_audit_img": "/images/mw311b_asuka/plate_single.jpg",
                "preview_img": "/images/mw311b_asuka/02_real_hero.jpg",
                "notes": "Exact print profile used for the real finished photos! Prints both 1-piece clips in 2h 39m (42.6 g Crimson Red PLA), then trace the recessed chevron channel with a glossy black acrylic paint pen.",
                "plate_breakdown": [
                    "Plate 1 (Crimson Red): 1-Piece Left & Right Asuka Headset Clips (2 solid parts)"
                ],
            },
            {
                "id": "mw311_combined_4color_ams",
                "name": "BONUS: Combined Rei + Asuka 4-Color Single-Print AMS Set",
                "badge": "4-COLOR COMBO • ALL 4 CLIPS",
                "badge_tone": "pink",
                "recommended": False,
                "filename": f_combo_shared.name,
                "download_url": f"/files/dl/mw311a_rei/{f_combo_shared.name}",
                "size": fmt_size(f_combo_shared),
                "plates": 1,
                "objects": "4 multi-color clips (Rei L/R + Asuka L/R)",
                "layer_height": "0.16 mm",
                "nozzle": "0.4 mm",
                "walls": "3 walls",
                "infill": "15% Gyroid",
                "supports": "Tree Auto (Build Plate Only)",
                "brim": "5 mm outer",
                "print_time": "~6h 30m (4-Color AMS)",
                "filament_g": "~110 g total",
                "printer": "Bambu Lab P2S / X1C / P1S / A1 + 4-Slot AMS",
                "colors": [
                    {"slot": 1, "name": "White PLA", "hex": "#F4F4F2"},
                    {"slot": 2, "name": "Matte Black PLA", "hex": "#1E2229"},
                    {"slot": 3, "name": "Silk Silver PLA", "hex": "#C4C9D0"},
                    {"slot": 4, "name": "Crimson Red PLA", "hex": "#C61A22"},
                ],
                "plate_audit_img": "/images/mw311a_rei/plate_combined_4color.jpg",
                "preview_img": "/images/mw311a_rei/05b_ams_combo_preview.jpg",
                "notes": "Print BOTH Asuka's AND Rei's complete cosplay pairs in one 4-color AMS job on a single build plate — great for duo cosplays and cutting per-clip filament purge in half!",
                "plate_breakdown": [
                    "Plate 1: Rei Pair (White/Black/Silver) + Asuka Pair (Crimson Red/Black) — 4 Complete Clips"
                ],
            },
        ],
        "extra_downloads": [
            {
                "label": "All 14 Raw STLs Pack (.zip)",
                "desc": "Includes 1-Piece L/R, 6 Zero-Waste Color-Split STLs, and 6 AMS Flush Sub-Part STLs for any slicer.",
                "url": f"/files/dl/mw311b_asuka/{f_stls_zip.name}",
                "size": fmt_size(f_stls_zip),
                "kind": "zip",
                "icon": "📦",
            },
            {
                "label": "Illustrated Easy Build & Hair-Clip Guide (.pdf)",
                "desc": "Step-by-step print tips, zero-waste assembly order, and 45 mm alligator / 50 mm barrette clip mounting.",
                "url": "/files/guides/MW_311B_Asuka_Interface_Headset_Build_Guide.pdf",
                "size": fmt_size(guide_dst),
                "kind": "pdf",
                "icon": "📖",
            },
        ],
        "highlights": [
            "4 ready-to-slice Bambu Studio .3mf profiles: 2-Color AMS Single-Print, Zero-Waste No-AMS Color Split, Fast 2h 39m Single-Color Pair, AND Bonus 4-Color Rei + Asuka Combo!",
            "Authentic Unit-02 silhouette — distinctly different geometry from Rei (smooth continuous domed crown without dish, sharper chevron wrap seam, 37.6 × 78.0 × 31.2 mm).",
            "Built-in Universal Hair-Clip Bay underneath — accepts standard 45 mm metal alligator wig clips OR 50 mm French barrettes with zero glue required.",
            "Fits every Bambu printer including A1 Mini (180 mm) at full 100% scale.",
            "100% original native parametric CAD — zero AI mesh noise, watertight 2-manifold geometry verified with 0.00 mm³ clashes.",
        ],
        "bom": [
            {"item": "Crimson Red PLA (PLA Basic or PLA Tough+)", "color": "#C61A22", "qty": "~28–43 g", "notes": "Outer aerodynamic shells (or full 1-piece pair)"},
            {"item": "Matte Black PLA", "color": "#1E2229", "qty": "~31 g", "notes": "Inner chassis core & chevron visor seam (AMS or Zero-Waste split)"},
            {"item": "45 mm Alligator Wig Clips OR 50 mm French Barrettes", "color": "", "qty": "2 pcs (optional)", "notes": "Hardware: NONE to print — slide standard clips right under the built-in center bridge to wear!"},
        ],
        "quick_steps": [
            "Pick your .3mf profile on the right (2-Color AMS for hands-off color, Zero-Waste Split for non-AMS multi-color, or Fast 1-Plate for 2h 39m single-color).",
            "Open in Bambu Studio or OrcaSlicer — layer height, walls, gyroid infill, 5 mm outer brim, and build-plate-only tree supports are ready to slice.",
            "Remove underside tree supports cleanly (every visible outer shell surface prints completely untouched).",
            "If printing the Zero-Waste Color Split, dry-fit the Lower Nose Cap and Upper Crown onto the Black Core and secure with a small drop of super glue.",
            "Slide a 45 mm alligator wig clip or 50 mm French barrette right under the underside bridge — clip into your wig and go!",
        ],
        "tags": ["evangelion", "asuka langley", "interface headset", "ams multicolor", "cosplay", "hair clip", "wig clip", "anime cosplay", "3mf"],
    }


def stage_mw312_rina() -> Dict[str, Any]:
    src = MW_ROOT / "MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask"
    p3 = src / "06_Bambu_3MF_Profile"
    dl_dir = PWA / "files" / "dl" / "rina_board_mw312"
    img_dir = PWA / "images" / "rina_mw312"
    dl_dir.mkdir(parents=True, exist_ok=True)
    img_dir.mkdir(parents=True, exist_ok=True)

    # Copy direct .3mf files right next to the existing ZIPs so visitors can 1-click download .3mf profiles too!
    f_e2_3mf = dl_dir / "MW_312_Rina_LowTech_Magnetic_PLA_Tough.3mf"
    f_e1_3mf = dl_dir / "MW_312_Rina_8in_LCD_Electronic_PLA_Tough.3mf"
    shutil.copy2(p3 / "MW_312_Rina_LowTech_Magnetic_PLA_Tough.3mf", f_e2_3mf)
    shutil.copy2(p3 / "MW_312_Rina_8in_LCD_Electronic_PLA_Tough.3mf", f_e1_3mf)

    # Copy web-sized plate audits
    save_web_jpg(p3 / "MW_312_Rina_LowTech_Magnetic_PLA_Tough_PlateAudit_3D.jpg", img_dir / "plate_lowtech.jpg", (1440, 1080), mode="maxwidth")
    save_web_jpg(p3 / "MW_312_Rina_8in_LCD_Electronic_PLA_Tough_PlateAudit_3D.jpg", img_dir / "plate_lcd.jpg", (1440, 1080), mode="maxwidth")

    f_e2_zip = dl_dir / "Rina_LowTech_Magnetic_Kit_STLs_3MF_16Faces.zip"
    f_e1_zip = dl_dir / "Rina_8in_LCD_Electronic_Kit_STLs_3MF_PiCode.zip"
    f_faces_docx = dl_dir / "Rina_16_Faces_Editable_Templates.docx"
    g_build = PWA / "files" / "guides" / "MW_312_Rina_Mask_Build_Guide_And_BOM.pdf"
    g_faces = PWA / "files" / "guides" / "MW_312_Rina_16_Faces_Printable_USLetter.pdf"
    g_code = PWA / "files" / "guides" / "MW_312_Rina_Pi_Zero_2W_Python_Code.pdf"

    return {
        "id": "mw312-rina-chan-board",
        "code": "MW_312",
        "slug": "rina",
        "url": "/rina/",
        "title": "Rina-chan Board Flip-Up Cosplay Mask (Low-Tech Magnetic + 8-Inch LCD)",
        "short_title": "Rina-chan Board Flip-Up Mask",
        "subtitle": "Two complete zero-support PLA Tough editions in one free drop: an easy ~$15 Low-Tech Magnetic Quick-Swap Mask (16 printable faces!) AND the full 8-Inch IPS LCD + Raspberry Pi Zero 2 W Electronic Edition!",
        "franchise": "Love Live! Nijigasaki",
        "category": "Cosplay Masks & LED Props",
        "filter_tags": ["masks", "anime", "electronics", "no-supports"],
        "badges": ["🎭 2 COMPLETE EDITIONS", "🚫 ZERO SUPPORTS", "16 FACES INCLUDED"],
        "featured_rank": 3,
        "published_date": "2026-12-25",
        "creator": "@CosplayDad3D",
        "license": "Free for Personal Cosplay Use (Non-Commercial)",
        "printer_fit": ["A1", "P1S", "P2S", "X1C", "H2D", "Any 256×256 mm"],
        "dimensions_mm": "Low-Tech: 174 × 152 mm | 8\" LCD: 197 × 163.4 mm",
        "summary_stats": {
            "print_time": "6–8 Plates",
            "filament_g": "214 g / 356 g",
            "profiles_count": 2,
            "hardware": "6×3 mm magnets / Optional 8\" LCD",
        },
        "colors": [
            {"name": "Satin Silver PLA Tough", "hex": "#C8CDD4"},
            {"name": "Matte White PLA Tough", "hex": "#F4F5F7"},
            {"name": "Matte Black PLA Tough", "hex": "#24262C"},
            {"name": "Hot Pink Accents", "hex": "#F44898"},
        ],
        "cover_image": "/images/rina_mw312/01_lowtech_hero.jpg",
        "related_model_id": "mw311a-rei-interface-headset",
        "related_callout": "Love anime cosplay electronics & props? Check out the Rei & Asuka Evangelion Interface Headsets (MW_311A / MW_311B) with ready-to-slice Multi-Color AMS .3MF profiles!",
        "gallery": [
            {"type": "image", "src": "/images/rina_mw312/01_lowtech_hero.jpg", "caption": "Edition 2 (Low-Tech Magnetic ~$15): Exact reference silhouette with 92° flip-up Rina headphones"},
            {"type": "image", "src": "/images/rina_mw312/04_16_faces_grid.jpg", "caption": "16 Iconic Rina Expressions — included as 1:1 US Letter PDF, Editable Word (.docx), AND 1024×768 LCD PNGs!"},
            {"type": "image", "src": "/images/rina_mw312/02_lowtech_exploded.jpg", "caption": "Edition 2 Exploded View — 1-second magnetic front bezel pops off to swap faces anytime"},
            {"type": "image", "src": "/images/rina_mw312/05_lcd_hero.jpg", "caption": "Edition 1 (8-Inch IPS LCD + Pi Zero 2 W): Zero black rim showing, hollow wire-safe 92° flip-up hinge"},
            {"type": "image", "src": "/images/rina_mw312/06_lcd_exploded.jpg", "caption": "Edition 1 Exploded View — HJ080IA-01E 8\" display pocket, vented Pi shroud, rear Anker battery counterweight"},
            {"type": "image", "src": "/images/rina_mw312/03_lowtech_parts.jpg", "caption": "Edition 2 All 10 Watertight Parts — ~214 g PLA Tough, 0 supports!"},
            {"type": "image", "src": "/images/rina_mw312/07_lcd_parts.jpg", "caption": "Edition 1 All 17 Watertight Parts — ~356 g PLA Tough, 0 supports!"},
            {"type": "image", "src": "/images/rina_mw312/08_bambu_plates.jpg", "caption": "Audited Bambu Studio multi-plate layouts — zero supports across every single plate!"},
        ],
        "profiles": [
            {
                "id": "rina_lowtech_3mf",
                "name": "Edition 2: Easy Low-Tech Magnetic Quick-Swap (~$15 Build)",
                "badge": "EASY ~$15 • ZERO SUPPORTS",
                "badge_tone": "pink",
                "recommended": True,
                "filename": f_e2_3mf.name,
                "download_url": f"/files/dl/rina_board_mw312/{f_e2_3mf.name}",
                "size": fmt_size(f_e2_3mf),
                "plates": 6,
                "objects": "11 separate parts (zero supports)",
                "layer_height": "0.20 mm Standard",
                "nozzle": "0.4 mm",
                "walls": "4 walls (PLA Tough)",
                "infill": "25% Gyroid",
                "supports": "NONE — 100% Zero Supports",
                "brim": "None",
                "print_time": "Approx. 6.5 hrs total (6 plates)",
                "filament_g": "~214 g PLA Tough",
                "printer": "Bambu Lab P2S / X1C / P1S / A1 (256×256 mm)",
                "colors": [
                    {"slot": 1, "name": "Satin Silver PLA Tough", "hex": "#C8CDD4"},
                    {"slot": 2, "name": "Matte White PLA Tough", "hex": "#F4F5F7"},
                    {"slot": 3, "name": "Matte Black PLA Tough", "hex": "#24262C"},
                ],
                "plate_audit_img": "/images/rina_mw312/plate_lowtech.jpg",
                "preview_img": "/images/rina_mw312/01_lowtech_hero.jpg",
                "notes": "Exact anime silhouette (174 × 152 mm), zero electronics, zero supports! Pop off the 6-magnet silver bezel, swap any of the 16 printable cardstock faces (or the included 3D-printed see-through starter plate), and snap back on in 1 second!",
                "plate_breakdown": [
                    "Plate 1 (Silver): Magnetic Front Bezel (Zero Supports)",
                    "Plate 2 (White): Rear Carrier Frame + Left & Right Clover Badges",
                    "Plate 3 (White): Classic See-Through Cut-Eye Starter Faceplate",
                    "Plate 4 (Black): Slim Headband Arch + Left & Right Earcups",
                    "Plate 5 (Black): Left & Right 92° Flip-Up Visor Arms",
                    "Plate 6 (White): Optional Blank DIY Faceplate",
                ],
            },
            {
                "id": "rina_8in_lcd_3mf",
                "name": "Edition 1: Full 8-Inch IPS LCD + Pi Zero 2 W Electronic Mask",
                "badge": "8\" IPS LCD • ZERO SUPPORTS",
                "badge_tone": "cyan",
                "recommended": False,
                "filename": f_e1_3mf.name,
                "download_url": f"/files/dl/rina_board_mw312/{f_e1_3mf.name}",
                "size": fmt_size(f_e1_3mf),
                "plates": 8,
                "objects": "18 separate parts (zero supports)",
                "layer_height": "0.20 mm Standard",
                "nozzle": "0.4 mm",
                "walls": "4 walls (PLA Tough)",
                "infill": "25% Gyroid",
                "supports": "NONE — 100% Zero Supports",
                "brim": "None",
                "print_time": "Approx. 11 hrs total (8 plates)",
                "filament_g": "~356 g PLA Tough",
                "printer": "Bambu Lab P2S / X1C / P1S / A1 (256×256 mm)",
                "colors": [
                    {"slot": 1, "name": "Satin Silver PLA Tough", "hex": "#C8CDD4"},
                    {"slot": 2, "name": "Matte Black PLA Tough", "hex": "#24262C"},
                    {"slot": 3, "name": "Matte White PLA Tough", "hex": "#F4F5F7"},
                ],
                "plate_audit_img": "/images/rina_mw312/plate_lcd.jpg",
                "preview_img": "/images/rina_mw312/05_lcd_hero.jpg",
                "notes": "Monolithic zero-black-rim sculpted bezel engineered around the HJ080IA-01E 8.0\" 4:3 IPS LCD, hollow wire-safe right coaxial pivot axle with bolted lock cap, 92° magnetic flip-up detents, rear Anker A1653 counterweight battery dock, and open-source Pi Zero 2 W Python switcher!",
                "plate_breakdown": [
                    "Plate 1 (Silver): Zero-Black-Rim 8-Inch Front Bezel",
                    "Plate 2 (Black): Rear LCD Cradle & 40-Pin FPC Channel",
                    "Plate 3 (Black): Vented Pi Zero 2 W Shroud + Left & Right Earcups",
                    "Plate 4 (Black): Left/Right Flip-Up Arms + Wire Cap + Hollow Pivot Lock Cap",
                    "Plate 5 (Black): 34° Swept Enclosed Wire-Channel Headband",
                    "Plate 6 (Black): Rear Occipital Anker A1653 Counterweight Battery Dock",
                    "Plate 7 (Black): Headband Wire Cover Cap",
                    "Plate 8 (White/Gunmetal): Clover Badges + 4 Corner Accent Bars",
                ],
            },
        ],
        "extra_downloads": [
            {
                "label": "Complete Low-Tech Kit ZIP (STLs + .3MF + 16 Faces PDF/Word)",
                "desc": "Everything needed for Edition 2 in one tidy zip archive.",
                "url": f"/files/dl/rina_board_mw312/{f_e2_zip.name}",
                "size": fmt_size(f_e2_zip),
                "kind": "zip",
                "icon": "📦",
            },
            {
                "label": "Complete 8-Inch LCD Kit ZIP (STLs + .3MF + Pi Python Code + 16 PNGs)",
                "desc": "Everything needed for Edition 1 including rina_face_os.py & 16 1024×768 LCD faces.",
                "url": f"/files/dl/rina_board_mw312/{f_e1_zip.name}",
                "size": fmt_size(f_e1_zip),
                "kind": "zip",
                "icon": "⚡",
            },
            {
                "label": "16 Printable Character Faces — 100% Scale US Letter (.pdf)",
                "desc": "Print at 100% Actual Size on cardstock, cut along guide lines, verify 50 mm ruler bar, and snap in!",
                "url": f"/files/guides/{g_faces.name}",
                "size": fmt_size(g_faces),
                "kind": "pdf",
                "icon": "🎭",
            },
            {
                "label": "16 Character Faces — Editable Word Templates (.docx)",
                "desc": "Draw your own custom pixel/doodle expressions inside the exact 1:1 silhouette frame.",
                "url": f"/files/dl/rina_board_mw312/{f_faces_docx.name}",
                "size": fmt_size(f_faces_docx),
                "kind": "docx",
                "icon": "📝",
            },
            {
                "label": "Illustrated Dual-Edition Build Guide & Hardware BOM (.pdf)",
                "desc": "Plain-English LEGO-style assembly manual covering BOTH editions, shopping links, and wiring.",
                "url": f"/files/guides/{g_build.name}",
                "size": fmt_size(g_build),
                "kind": "pdf",
                "icon": "📖",
            },
            {
                "label": "Pi Zero 2 W Python Face Switcher Code (.pdf)",
                "desc": "Pure copy-paste Python app (4 earcup buttons + local Wi-Fi phone remote, zero 3rd-party apps).",
                "url": f"/files/guides/{g_code.name}",
                "size": fmt_size(g_code),
                "kind": "pdf",
                "icon": "💻",
            },
        ],
        "highlights": [
            "Build Status: Designed and CAD-checked on a head mannequin, not yet print-tested — first builders please report fit.",
            "Two complete zero-support cosplay builds in one release: an ultra-accessible ~$15 Low-Tech Magnetic edition AND the full 8-Inch IPS LCD Raspberry Pi Zero 2 W edition.",
            "16 iconic Rina-chan expressions ready to go (1:1 US Letter cardstock PDF + editable Word .docx + 16× 1024×768 LCD PNGs).",
            "CAD-checked against a full 3D adult head mannequin with 0.00 mm³ static & 0°–92° flip-up sweep clashes, 15.8 mm nose clearance, and adult-IPD 13 mm eye windows.",
            "Engineered specifically for Bambu PLA Tough (4 walls, 25% gyroid, 100% zero supports across all plates).",
            "8-Inch LCD edition hides 100% of the black glass border inside a sculpted silver bezel and routes wires cleanly through the hollow right earcup axle.",
        ],
        "bom": [
            {"item": "Bambu PLA Tough (Silver, White, Matte Black)", "color": "#C8CDD4", "qty": "214 g (E2) / 356 g (E1)", "notes": "100% zero-support plates on any 256×256 mm printer"},
            {"item": "6×3 mm N52 Neodymium Magnets (Edition 2)", "color": "", "qty": "12 pcs", "notes": "6 pairs hold the magnetic front bezel (~48 N snap force)"},
            {"item": "8×3 mm N52 Magnets + M3 Screws (Flip-Up Hinge)", "color": "", "qty": "8 magnets + M3 kit", "notes": "Locks visor firmly UP at 92° or DOWN at 0°"},
            {"item": "Black Cosplay Eye Mesh + Cardstock (Edition 2)", "color": "#24262C", "qty": "1 sheet", "notes": "Drops into front recessed eye ledge for clear one-way vision"},
            {"item": "Optional Edition 1 Electronics (HJ080IA-01E 8\" LCD + Pi Zero 2 W + Anker A1653)", "color": "", "qty": "See Build Guide PDF", "notes": "Full part numbers, wiring diagram, and Python code included in PDF & ZIP"},
        ],
        "quick_steps": [
            "Choose Edition 2 (Easy ~$15 Low-Tech Magnetic) or Edition 1 (8-Inch IPS LCD Electronic) and download the .3mf or complete ZIP kit.",
            "Print all plates in Bambu PLA Tough with ZERO supports — every plate is pre-oriented flat and verified.",
            "For Edition 2: glue the 6×3 mm bezel magnets (check polarity first!), drop in black eye mesh, print any of the 16 faces at 100% scale on US Letter cardstock, and snap the silver bezel right over it!",
            "Assemble the flip-up headphone arms with M3 hardware and 8×3 mm detent magnets (or thread 3/4\" elastic through the hidden rear strap slots).",
            "For Edition 1: follow the Illustrated Build Guide PDF to mount the HJ080IA-01E panel, route wires through the hollow right axle, and flash rina_face_os.py onto the Pi Zero 2 W.",
        ],
        "tags": ["love live", "rina tennoji", "rina-chan board", "cosplay mask", "flip-up mask", "lcd mask", "raspberry pi", "zero supports", "3mf"],
    }


def build_mw305_hero_cover(showcase_src: Path, dst: Path) -> Path:
    """Compose a crisp 4:3 (1440x1080) dark-slate studio hero card matching the /rina/ storefront style."""
    from PIL import ImageDraw, ImageFont

    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(showcase_src).convert("RGB")
    w, h = im.size  # 1950 x 974 (2x2 showcase with dark header strip)

    # Extract individual clean image panels from the 2x2 showcase without embedded strip titles
    # Top row: y ~ 110..484; Bottom row: y ~ 570..954; Left col: x ~ 14..962; Right col: x ~ 988..1936
    p_full = im.crop((14, 108, 962, 486))
    p_star = im.crop((14, 566, 962, 954))
    p_heel = im.crop((988, 566, 1936, 954))

    canvas = Image.new("RGB", (1440, 1080), (11, 15, 23))
    draw = ImageDraw.Draw(canvas)

    def load_font(path: str, size: int):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            return ImageFont.load_default()

    f_title = load_font("C:/Windows/Fonts/segoeuib.ttf", 44)
    f_sub = load_font("C:/Windows/Fonts/segoeui.ttf", 22)
    f_badge = load_font("C:/Windows/Fonts/segoeuib.ttf", 19)
    f_cap = load_font("C:/Windows/Fonts/segoeuib.ttf", 18)
    f_pill = load_font("C:/Windows/Fonts/segoeuib.ttf", 18)

    # Top header matching /rina/ card style
    draw.text((48, 30), "PRESTIGE CRYSTAL ROSE CAITLYN RIFLE", fill=(248, 250, 252), font=f_title)
    draw.text(
        (48, 86),
        "52.8\" Full-Scale Analytical CAD • 7 Color-By-Part Plates • Travel Takedown Joint & LED Star Core",
        fill=(56, 189, 248),
        font=f_sub,
    )

    # Top-right cyan 3D CAD PREVIEW pill
    pill_txt = "3D CAD PREVIEW"
    pb = draw.textbbox((0, 0), pill_txt, font=f_badge)
    pw, ph = pb[2] - pb[0], pb[3] - pb[1]
    px0, py0 = 1440 - 48 - (pw + 34), 38
    pill_h = ph + 18
    draw.rounded_rectangle([px0, py0, px0 + pw + 34, py0 + pill_h], radius=18, fill=(14, 165, 233))
    draw.text((px0 + 17 - pb[0], py0 + (pill_h - ph) // 2 - pb[1]), pill_txt, fill=(11, 15, 23), font=f_badge)

    # Panel 1 (Top full-width elevation box)
    top_box = [48, 134, 1392, 560]
    draw.rounded_rectangle(top_box, radius=18, fill=(21, 27, 40), outline=(45, 58, 82), width=2)
    p1_fit = ImageOps.fit(p_full, (1316, 372), method=Image.Resampling.LANCZOS)
    canvas.paste(p1_fit, (62, 148))
    draw.text((66, 528), "FULL 52.8\" (1340.6 mm) COLOR-BY-PART ASSEMBLED PROFILE + REMOVABLE FLOATING CRYSTAL SHARDS", fill=(56, 189, 248), font=f_cap)

    # Bottom-left & bottom-right detail cards
    bot_left = [48, 582, 708, 982]
    bot_right = [732, 582, 1392, 982]
    draw.rounded_rectangle(bot_left, radius=18, fill=(21, 27, 40), outline=(45, 58, 82), width=2)
    draw.rounded_rectangle(bot_right, radius=18, fill=(21, 27, 40), outline=(45, 58, 82), width=2)

    p2_fit = ImageOps.fit(p_star, (632, 344), method=Image.Resampling.LANCZOS)
    p3_fit = ImageOps.fit(p_heel, (632, 344), method=Image.Resampling.LANCZOS)
    canvas.paste(p2_fit, (62, 596))
    canvas.paste(p3_fit, (746, 596))
    draw.text((66, 949), "HOLLOW LED CYAN STAR + 12-BLADE FEATHER WING", fill=(56, 189, 248), font=f_cap)
    draw.text((750, 949), "SAPPHIRE CRYSTAL HEEL + GOLD HALO SCROLLWORK", fill=(56, 189, 248), font=f_cap)

    # Bottom spec pills row (centered, matching /rina/ card)
    pills = [
        "52.8\" FULL SCALE",
        "8 PLATES • 25 STLS • NO AMS",
        "HEX TRAVEL TAKEDOWN",
        "1/2\" SPINE ROD BORE",
        "PDF BUILD GUIDE",
    ]
    pill_dims = []
    gap = 14
    for t in pills:
        bb = draw.textbbox((0, 0), t, font=f_pill)
        pill_dims.append((t, bb, bb[2] - bb[0] + 34, bb[3] - bb[1] + 20))
    total_w = sum(w_ for _, _, w_, _ in pill_dims) + gap * (len(pill_dims) - 1)
    cx = (1440 - total_w) // 2
    cy = 1006
    for t, bb, w_, h_ in pill_dims:
        draw.rounded_rectangle([cx, cy, cx + w_, cy + h_], radius=18, fill=(17, 24, 39), outline=(56, 189, 248), width=2)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        draw.text((cx + (w_ - tw) // 2 - bb[0], cy + (h_ - th) // 2 - bb[1]), t, fill=(226, 232, 240), font=f_pill)
        cx += w_ + gap

    canvas.save(dst, "JPEG", quality=88, optimize=True, progressive=True)
    return dst


def stage_mw305_caitlyn() -> Dict[str, Any]:
    src = MW_ROOT / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle"
    p3 = src / "06_Bambu_3MF_Profile"
    stl_root = src / "05_Final_STL_Under500k"
    turn = src / "01_4Pose_Turnarounds"
    guide_src = src / "08_Build_Guide" / "MW_305_Caitlyn_Crystal_Rose_Rifle_Build_Guide_And_BOM.pdf"

    dl_dir = PWA / "files" / "dl" / "mw305_caitlyn"
    img_dir = PWA / "images" / "mw305_caitlyn"
    guide_dst = PWA / "files" / "guides" / "MW_305_Caitlyn_Crystal_Rose_Rifle_Build_Guide_And_BOM.pdf"
    dl_dir.mkdir(parents=True, exist_ok=True)
    img_dir.mkdir(parents=True, exist_ok=True)
    guide_dst.parent.mkdir(parents=True, exist_ok=True)

    # 1. Verified 8-Plate .3MF profile
    f_kit_3mf = dl_dir / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle_Complete_Kit_256mm.3mf"
    shutil.copy2(p3 / f_kit_3mf.name, f_kit_3mf)

    # 2. All 25 Watertight STLs ZIP organized cleanly by color plate
    f_stls_zip = dl_dir / "MW_305_Caitlyn_Crystal_Rose_Rifle_All_25_STLs.zip"
    build_stl_zip(
        f_stls_zip,
        {
            "Plate1_PearlWhite": sorted(stl_root.glob("01*.stl")),
            "Plate2_SilkGold": sorted(stl_root.glob("02*.stl")),
            "Plate3_StarryIndigo": sorted(stl_root.glob("03*.stl")),
            "Plate4_IceBlue": sorted(stl_root.glob("04*.stl")),
            "Plate5_PastelWing": sorted(stl_root.glob("05*.stl")),
            "Plate6_7_TransCyan": sorted(stl_root.glob("06*.stl")),
            "Plate8_Sapphire": sorted(stl_root.glob("07*.stl")),
        },
    )

    # 3. Illustrated PDF Build Guide & BOM
    shutil.copy2(guide_src, guide_dst)

    # 4. Web-optimized 4:3 gallery + Plate Audit preview
    build_mw305_hero_cover(turn / "MW_305_V2_R04_Assembled_Color_Showcase.jpg", img_dir / "01_cover.jpg")
    save_web_jpg(turn / "MW_305_V2_R04_Assembled_Color_Showcase.jpg", img_dir / "02_assembled_4panel.jpg", mode="fit")
    save_web_jpg(turn / "MW_305_V2_Assembly_Exploded_ColorMap.jpg", img_dir / "03_exploded_colormap.jpg", mode="fit")
    save_web_jpg(turn / "MW_305_V2_R04_Champion_Studio_Clay_4Panel.jpg", img_dir / "04_studio_clay_4panel.jpg", mode="fit")
    save_web_jpg(src / "08_Build_Guide" / "MW_305_V2_FlatShaded_Surface_Audit_8Panel.jpg", img_dir / "05_surface_audit.jpg", mode="fit")
    save_web_jpg(turn / "00_MW305_Ortho_Clay_Concept_0deg.png", img_dir / "06_ortho_concept.jpg", mode="fit")
    save_web_jpg(turn / "MW_305_AutoLab_Evolution_Strip.jpg", img_dir / "07_evolution.jpg", mode="fit")
    save_web_jpg(
        p3 / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle_Complete_Kit_256mm_PlateAudit_3D.jpg",
        img_dir / "plate_complete_8plate.jpg",
        (1440, 1080),
        mode="maxwidth",
    )

    return {
        "id": "mw305-caitlyn-crystal-rose-rifle",
        "code": "MW_305",
        "slug": "caitlyn",
        "url": "/caitlyn/",
        "title": "Prestige Select Crystal Rose Caitlyn Rifle (52.8\" Full-Scale Cosplay Prop)",
        "short_title": "Crystal Rose Caitlyn Rifle (52.8\")",
        "subtitle": "Full-scale 52.8-inch (1340.6 mm) pure analytical cosplay sniper rifle kit — 8 color-by-part Bambu Studio plates (no AMS needed!), continuous 1/2\" spine rod bore, tool-free hex travel takedown joint, hollow LED star core & removable floating crystal shards!",
        "franchise": "League of Legends: Wild Rift",
        "category": "Cosplay Weapons & Hero Props",
        "filter_tags": ["weapons", "anime"],
        "badges": ["🎯 52.8\" FULL SCALE", "🎨 7 COLOR PLATES • NO AMS", "✈️ TRAVEL TAKEDOWN"],
        "featured_rank": 4,
        "published_date": "2026-12-27",
        "creator": "@CosplayDad3D",
        "license": "Free for Personal Cosplay Use (Non-Commercial)",
        "printer_fit": ["A1", "P1S", "P2S", "X1C", "H2D", "Any 256×256×256 mm"],
        "dimensions_mm": "1340.6 × 293.8 × 64.0 mm (~52.8\" long)",
        "summary_stats": {
            "print_time": "8 Plates",
            "filament_g": "~1.45 kg PLA",
            "profiles_count": 1,
            "hardware": "1/2\" rod + 3mm acrylic + LED",
        },
        "colors": [
            {"name": "Pearl White PLA", "hex": "#F4F5F7"},
            {"name": "Champagne Gold PLA+", "hex": "#D4AF37"},
            {"name": "Deep Starry Indigo PLA+", "hex": "#1B2A59"},
            {"name": "Sky / Ice Blue PLA+", "hex": "#6BC4E8"},
            {"name": "Iridescent Pastel Wing", "hex": "#D8C2E8"},
            {"name": "Translucent Ice Cyan", "hex": "#8EEBFF"},
            {"name": "Translucent Royal Sapphire", "hex": "#2563EB"},
        ],
        "cover_image": "/images/mw305_caitlyn/01_cover.jpg",
        "related_model_id": "mw312-rina-chan-board",
        "related_callout": "Looking for more free direct-hosted cosplay props not on MakerWorld? Check out the Rina-chan Board Flip-Up Cosplay Mask (MW_312) — zero supports in both Low-Tech Magnetic and 8-Inch LCD editions!",
        "gallery": [
            {"type": "image", "src": "/images/mw305_caitlyn/01_cover.jpg", "caption": "Prestige Select Crystal Rose Caitlyn Rifle — 52.8\" full-scale pure analytical CAD (3D CAD Preview)"},
            {"type": "image", "src": "/images/mw305_caitlyn/02_assembled_4panel.jpg", "caption": "4-Panel Full-Color Assembled Showcase — true color-by-part layers with zero vertical color stripes"},
            {"type": "image", "src": "/images/mw305_caitlyn/03_exploded_colormap.jpg", "caption": "Complete Color-Coded Exploded Assembly Map (01A–07A) — shows all 5 key pegs, hex takedown joint & 1/2\" spine rod"},
            {"type": "image", "src": "/images/mw305_caitlyn/04_studio_clay_4panel.jpg", "caption": "Neutral Studio Clay Sculpt Audit — glass-smooth swept-spline metalwork & 12-blade pastel feather wing"},
            {"type": "image", "src": "/images/mw305_caitlyn/05_surface_audit.jpg", "caption": "Flat-Shaded 8-Panel Surface Audit — watertight 2-manifold faceted crystals, halo frame & muzzle lily crown"},
            {"type": "image", "src": "/images/mw305_caitlyn/06_ortho_concept.jpg", "caption": "Reference Orthographic Elevation & Silhouette Proportion Lock (79.4% Sil-IoU / 81.6% Outer-IoU)"},
            {"type": "image", "src": "/images/mw305_caitlyn/07_evolution.jpg", "caption": "AutoLab Design Evolution — V1 relief trials to V2 Pure Analytical Swept-Spline CAD Champion"},
        ],
        "profiles": [
            {
                "id": "caitlyn_complete_8plate_3mf",
                "name": "Complete 8-Plate Color-By-Part Kit (256×256 mm • No AMS Needed)",
                "badge": "8 PLATES • 33 OBJECTS",
                "badge_tone": "cyan",
                "recommended": True,
                "filename": f_kit_3mf.name,
                "download_url": f"/files/dl/mw305_caitlyn/{f_kit_3mf.name}",
                "size": fmt_size(f_kit_3mf),
                "plates": 8,
                "objects": "33 separate clickable objects (25 unique STLs)",
                "layer_height": "0.20 mm Standard",
                "nozzle": "0.4 mm",
                "walls": "3–4 walls (5w/100% solid pegs & lock pin)",
                "infill": "10–15% Gyroid (0% optical diffusers)",
                "supports": "Plates 3, 4, 6, 7 ZERO • Plates 1, 2, 5, 8 Build-Plate Tree",
                "brim": "8 mm outer on tall parts (no brim on crystal plates)",
                "print_time": "Multi-plate (~1.45 kg total)",
                "filament_g": "~1.45 kg across 7 colors",
                "printer": "Bambu Lab P2S / P1S / X1C / A1 / H2D (256×256×256 mm)",
                "colors": [
                    {"slot": 1, "name": "Pearl White PLA (~400g)", "hex": "#F4F5F7"},
                    {"slot": 2, "name": "Champagne Gold PLA+ (~290g)", "hex": "#D4AF37"},
                    {"slot": 3, "name": "Deep Starry Indigo PLA+ (~280g)", "hex": "#1B2A59"},
                    {"slot": 4, "name": "Sky / Ice Blue PLA+ (~80g)", "hex": "#6BC4E8"},
                    {"slot": 5, "name": "Iridescent Pastel Wing (~210g)", "hex": "#D8C2E8"},
                    {"slot": 6, "name": "Translucent Ice Cyan (~45g)", "hex": "#8EEBFF"},
                    {"slot": 7, "name": "Translucent Royal Sapphire (~145g)", "hex": "#2563EB"},
                ],
                "plate_audit_img": "/images/mw305_caitlyn/plate_complete_8plate.jpg",
                "preview_img": "/images/mw305_caitlyn/01_cover.jpg",
                "notes": "Open in Bambu Studio or OrcaSlicer and print one color per plate — no AMS required! Includes per-part structural overrides: 100%-solid non-Silk Indigo alignment pegs (03D) & flat Gold takedown lock pin (02F), plus zero-support 4-wall 0%-infill optical LED diffuser shells (Plates 6–7).",
                "plate_breakdown": [
                    "Plate 1 (Pearl White): 01A Porcelain Stock, 01B Forend Dorsal Cowl, 01C Front Shroud, 01D Muzzle Lily Crown (4 parts)",
                    "Plate 2 (Champagne Gold): 02A Receiver Halo Frame, 02B Lower Rail, 02C Grip Arch, 02D Barrel Collar, 02E Battery Hatch, 02F 100%-Solid Lock Pin (6 parts)",
                    "Plate 3 (Deep Starry Indigo — ZERO SUPPORTS): 03A Grip Core, 03B Forend Rear, 03C Forend Front Hex Socket + 5× 03D 100%-Solid Alignment Key Pegs (8 parts)",
                    "Plate 4 (Sky / Ice Blue — ZERO SUPPORTS): 04A Barrel Rear Male Hex Spigot, 04B Barrel Front (2 parts)",
                    "Plate 5 (Iridescent Pastel Wing): 05A 12-Blade Wing Rear Plumes, 05B Wing Front Root w/ Keyed Dovetail Tenons (2 parts)",
                    "Plate 6 (Translucent Ice Cyan — ZERO SUPPORTS, 0% Infill): 06A/06B Hollow 1.70 mm LED Diffuser Star Clamshells + 2× 06C Dorsal Star Jewels (4 parts)",
                    "Plate 7 (Translucent Ice Cyan — ZERO SUPPORTS, 0% Infill): 2× 06D, 2× 06E, 2× 06F Floating Crystal Shard Halves w/ Ø3.25 mm Rod Grooves (6 parts)",
                    "Plate 8 (Translucent Royal Sapphire): 07A Planar-Faceted Sapphire Buttplate Crystal on 26° PEI Base (1 part)",
                ],
            },
        ],
        "extra_downloads": [
            {
                "label": "All 25 Raw Watertight STLs Pack (.zip)",
                "desc": "All 25 closed-manifold STLs (0/0/0/1) sorted into Plate 1–8 color folders for any 256 mm+ slicer.",
                "url": f"/files/dl/mw305_caitlyn/{f_stls_zip.name}",
                "size": fmt_size(f_stls_zip),
                "kind": "zip",
                "icon": "📦",
            },
            {
                "label": "Illustrated Build Guide, Exploded Map & Hardware BOM (.pdf)",
                "desc": "5-page plain-English cosplay build guide with shopping list, PVC vs 1/2\" rod warning, plate settings & assembly roadmap.",
                "url": f"/files/guides/{guide_dst.name}",
                "size": fmt_size(guide_dst),
                "kind": "pdf",
                "icon": "📖",
            },
        ],
        "highlights": [
            "Build Status: Fully CAD-verified, 3D build-plate audited (0 failures), and long-prop structurally checked, NOT yet physically test-printed (52.8\" is too large for @CosplayDad3D's print queue right now, so it is shared free directly here instead of MakerWorld) — first builders please dry-fit & report tolerances!",
            "True color-by-part layered architecture (0.22 mm Goldilocks glue clearances) — every gold rail, porcelain shroud, starry indigo spine, sky-blue barrel, 12-blade pastel feather wing, cyan crystal & sapphire buttplate prints in its own color with ZERO vertical color stripes and NO AMS required.",
            "Continuous 790 mm (31.1\") Ø13.25 mm internal spine tunnel runs 52 mm deep into the Receiver Halo through the Muzzle Crown for a 1/2\" (12.7 mm OD) aluminum tube or hardwood dowel (~1.45 kg / 3.2 lbs balanced convention carry).",
            "Tool-free mid-barrel Hexagonal Anti-Rotation Takedown Joint (X = 872 mm) locked with flat-printed Gold Lock Pin (02F) or M4 bolt — splits the 52.8\" rifle cleanly in half for car or suitcase travel!",
            "Hollow 1.70 mm optical diffuser 8-point cyan star clamshells (06A/06B, 4 walls / 0% infill) wired down an internal Ø3.6 mm channel to a hidden snap-hatch CR2032 battery pocket (02E).",
            "3 removable floating top crystal shards (06D–06F) mount onto 3 mm clear acrylic rods and slide friction-fit into dorsal sockets for photoshoots (pull out safely for transit).",
        ],
        "bom": [
            {"item": "7-Color PLA / PLA+ / Translucent PETG (see Plate list)", "color": "#6BC4E8", "qty": "~1.45 kg total", "notes": "Use tough non-Silk PLA+ for Plate 3 structural core & key pegs!"},
            {"item": "1/2\" (12.7 mm OD) 6061-T6 Aluminum Tube (0.049\" wall) OR 1/2\" Hardwood Dowel", "color": "", "qty": "1 pc — cut to 784 mm (30.85\")", "notes": "CRITICAL: Fits Ø13.25 mm bore. Do NOT buy nominal 1/2\" PVC pipe (actual OD is 21.34 mm and will NOT fit!)."},
            {"item": "3 mm (1/8\") Clear Acrylic Rod", "color": "", "qty": "1 rod (~160 mm total)", "notes": "Cut 3 short risers (~55 / 48 / 55 mm) for the 3 removable floating top crystal shards"},
            {"item": "CR2032 Micro-LED Fairy Light String (Ice Blue / Cool White)", "color": "#8EEBFF", "qty": "1 set", "notes": "Battery pack tucks inside 24 × 24 × 14 mm receiver pocket behind snap hatch 02E"},
            {"item": "2-Part 5-Minute Epoxy (or SCIGRIP 16) + Optional M4 × 35 mm Bolt", "color": "", "qty": "1 syringe", "notes": "Epoxy permanent joints only — leave the X = 872 mm hex takedown dry-fit!"},
        ],
        "quick_steps": [
            "Download the 8-Plate .3MF (or 25-STL ZIP) and the Illustrated 5-Page Build Guide PDF for the full color-coded part legend.",
            "Print Plates 1–8 one filament color per plate on any 256 × 256 × 256 mm printer (use tough non-Silk PLA+ for Plate 3's structural spine and 100%-solid key pegs!).",
            "Dry-fit your 784 mm (30.85\") 1/2\" aluminum tube or oak/maple dowel through the receiver, forend, and barrel bore before mixing epoxy.",
            "Scuff flat mating faces with 180-grit sandpaper and epoxy the rear stock (07A ↔ 01A ↔ 03A ↔ 02A + gold rails 02B/02C) using the Indigo octagonal key pegs (03D).",
            "Feed your CR2032 fairy-light wire up the Ø3.6 mm tunnel into the hollow star clamshells (06A/06B), test the LEDs, close the star, and snap the gold battery hatch (02E) shut.",
            "Assemble the Forend half (03B/03C + 01B/01C) and Detachable Barrel half (04A/04B/01D + collar 02D) — keep the mid-barrel hex joint (03C ↔ 04A) dry-fit and lock it with Gold Lock Pin (02F) or an M4 thumb-screw!",
            "Glue each floating crystal shard pair (06D–06F) onto its short 3 mm clear acrylic riser and pop them into the top spine sockets for convention photos.",
        ],
        "tags": ["league of legends", "wild rift", "caitlyn", "crystal rose", "cosplay rifle", "cosplay weapon", "full scale prop", "led prop", "travel takedown", "3mf"],
    }


def generate_pretty_model_pages(models: List[Dict[str, Any]]) -> None:
    """Stamp clean shareable `/<slug>/index.html` pages with static OpenGraph cards from `pwa_public/model.html`."""
    import html as html_lib

    tpl = (PWA / "model.html").read_text(encoding="utf-8")
    for m in models:
        slug = m["slug"].strip("/")
        out_dir = PWA / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        title_esc = html_lib.escape(f"{m['title']} — @CosplayDad3D Free 3D Models")
        desc_esc = html_lib.escape(m["subtitle"])
        og_img = f"https://cosplaydad3d.web.app{m['cover_image']}"
        og_url = f"https://cosplaydad3d.web.app/{slug}/"

        og_block = (
            f'  <title>{title_esc}</title>\n'
            f'  <meta name="description" content="{desc_esc}" />\n'
            f'  <meta property="og:type" content="website" />\n'
            f'  <meta property="og:title" content="{title_esc}" />\n'
            f'  <meta property="og:description" content="{desc_esc}" />\n'
            f'  <meta property="og:image" content="{og_img}" />\n'
            f'  <meta property="og:url" content="{og_url}" />\n'
            f'  <meta name="twitter:card" content="summary_large_image" />\n'
            f'  <meta name="twitter:image" content="{og_img}" />'
        )
        page = tpl.replace(
            '  <title>3D Model Details — @CosplayDad3D</title>\n'
            '  <meta name="description" content="Download free multi-color AMS .3MF profiles, zero-waste color splits, raw STLs, and illustrated PDF build guides from @CosplayDad3D." />',
            og_block,
        )
        page = page.replace(
            '  <script src="/model.js" defer></script>',
            f'  <script>window.CD3D_MODEL_ID = {json.dumps(m["id"])};</script>\n  <script src="/model.js" defer></script>',
        )
        (out_dir / "index.html").write_text(page, encoding="utf-8")


def main() -> None:
    models = [
        stage_mw311a_rei(),
        stage_mw311b_asuka(),
        stage_mw312_rina(),
        stage_mw305_caitlyn(),
    ]
    out = {
        "updated_at": "2026-12-28",
        "creator": {
            "handle": "@CosplayDad3D",
            "name": "@CosplayDad3D",
            "tagline": "Original Cosplay Props, Multi-Color AMS .3MF Print Profiles, LED Kits & Wearable Armor — Free Direct Downloads, Zero Gatekeeping.",
            "makerworld_url": "https://makerworld.com/en/@cosplaydad3d",
            "instagram_url": "https://instagram.com/cosplaydad3d",
        },
        "models": models,
    }
    catalog_path = PWA / "models_catalog.json"
    catalog_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    generate_pretty_model_pages(models)
    try:
        from cosplaydad.seo.pwa_seo_compiler import compile_pwa_seo

        compile_pwa_seo(PWA, PWA, write_sanitized_catalog=True)
    except Exception as exc:
        print(f"WARN: pwa_seo_compiler post-pass skipped: {exc}")

    print(f"Wrote {catalog_path} + stamped /{', /'.join(m['slug'] for m in models)}/ pages:")
    for m in models:
        print(f"  - {m['code']} ({m['url']}): {len(m['profiles'])} .3MF profiles, {len(m['gallery'])} gallery items, {len(m['extra_downloads'])} extra files")


if __name__ == "__main__":
    main()
