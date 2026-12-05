#!/usr/bin/env python3
"""
EmberStage Studio Rig -> CosplayDad3D Auto-Ingest & Stage Polish Pipeline
=========================================================================
Bridges Raspberry Pi 5 + Luxonis OAK-D `Studio_YYYYMMDD_*` capture folders in
`01_Inbox_Drop/` directly into `04_MakerWorld_Models/` (or Parametric Suites)
and `02_Ready_To_Post/`.

Features:
- Reads `shoot_manifest.json` (`model_id`, `subject_tag`, `project_target`, OpenCV metrics).
- Pure PIL + NumPy stage polish (zero OpenCV C-extension dependency):
    * Optional stage-frame crop (trims peripheral light-tower edges while preserving aspect).
    * Velvet lint despeckle (removes tiny isolated bright dust specks on dark velvet cloth
      without touching the 3D print or colored rim-light halo).
    * Exports crisp MakerWorld Web 4:3 (`2400x1800`), App 3:4 (`1800x2400`), and IG 4:5 (`1440x1800`).
- Archives raw `Studio_*` session + telemetry into `99_Raw_Originals_Backup/Studio_Captures/`.
- Exports `cosplaydad_models.json` into `09_EmberStage_Studio_Lighting_Rig/` so the Pi 5
  touchscreen console can populate a `model_id` project picker dropdown.
"""

from __future__ import annotations

import argparse
import datetime
import difflib
import json
import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from path_config import find_drive_root

DRIVE_ROOT = find_drive_root()
INBOX_DIR = DRIVE_ROOT / "01_Inbox_Drop"
MW_MODELS_DIR = DRIVE_ROOT / "04_MakerWorld_Models"
PARAMETRIC_DIR = DRIVE_ROOT / "06_Parametric_Suites"
TABLETOP_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
EMBERSTAGE_DIR = DRIVE_ROOT / "09_EmberStage_Studio_Lighting_Rig"
READY_DIR = DRIVE_ROOT / "02_Ready_To_Post"
STUDIO_BACKUP_DIR = DRIVE_ROOT / "99_Raw_Originals_Backup" / "Studio_Captures"


def list_all_project_targets() -> List[Dict[str, object]]:
    """Collect all valid MakerWorld & Parametric targets with STL/photo readiness for Pi 5 Start Screen."""
    targets: List[Dict[str, object]] = []
    img_exts = {".jpg", ".jpeg", ".png", ".webp"}

    if MW_MODELS_DIR.exists():
        for d in sorted(MW_MODELS_DIR.iterdir()):
            if d.is_dir() and d.name.startswith("MW_"):
                parts = d.name.split("_", 2)
                code = f"{parts[0]}_{parts[1]}" if len(parts) >= 2 else d.name
                label = parts[2].replace("_", " ") if len(parts) >= 3 else d.name
                stl_dir = d / "05_Final_STL_Under500k"
                stl_count = len(list(stl_dir.glob("*.stl"))) if stl_dir.exists() else 0
                rp_dir = d / "07_Real_Print_Photos"
                real_photos = []
                has_emberstage_shot = False
                if rp_dir.exists():
                    for p in rp_dir.iterdir():
                        if p.is_file() and p.suffix.lower() in img_exts:
                            if "emberstage" in p.name.lower():
                                has_emberstage_shot = True
                            if "MatCap_Clay_Render" not in p.name and not p.name.startswith(("08_", "09_")):
                                real_photos.append(p)
                targets.append(
                    {
                        "id": d.name,
                        "code": code,
                        "title": label,
                        "group": "MakerWorld Models",
                        "rel_path": f"04_MakerWorld_Models/{d.name}",
                        "photos_rel": f"04_MakerWorld_Models/{d.name}/07_Real_Print_Photos",
                        "stl_ready": stl_count > 0,
                        "stl_count": stl_count,
                        "real_photo_count": len(real_photos),
                        "shot_on_emberstage": has_emberstage_shot,
                        "needs_shoot": (stl_count > 0) and (not has_emberstage_shot),
                    }
                )

    if TABLETOP_DIR.exists():
        for d in sorted(TABLETOP_DIR.iterdir()):
            if d.is_dir() and re.match(r"^\d{2}_", d.name) and not d.name.startswith("00_"):
                rp_dir = d / "Real_Print_Photos"
                has_es = rp_dir.exists() and any("emberstage" in p.name.lower() for p in rp_dir.iterdir() if p.is_file())
                targets.append(
                    {
                        "id": f"Tabletop_{d.name}",
                        "code": f"TT_{d.name[:2]}",
                        "title": d.name[3:].replace("_", " "),
                        "group": "Tabletop Suite",
                        "rel_path": f"07_Universal_Tabletop_Base_And_Tray_Suite/{d.name}",
                        "photos_rel": f"07_Universal_Tabletop_Base_And_Tray_Suite/{d.name}/Real_Print_Photos",
                        "stl_ready": True,
                        "stl_count": len(list(d.rglob("*.stl"))) + len(list(d.rglob("*.scad"))),
                        "real_photo_count": 1,
                        "shot_on_emberstage": has_es,
                        "needs_shoot": not has_es,
                    }
                )

    if EMBERSTAGE_DIR.exists():
        targets.append(
            {
                "id": "EmberStage_Rig",
                "code": "RIG_09",
                "title": "EmberStage Studio Lighting Rig",
                "group": "Studio Hardware",
                "rel_path": "09_EmberStage_Studio_Lighting_Rig",
                "photos_rel": "09_EmberStage_Studio_Lighting_Rig/02_CAD_Renders_And_Diagrams",
                "stl_ready": True,
                "stl_count": len(list((EMBERSTAGE_DIR / "01_Printable_STLs").rglob("*.stl"))) if (EMBERSTAGE_DIR / "01_Printable_STLs").exists() else 4,
                "real_photo_count": 1,
                "shot_on_emberstage": False,
                "needs_shoot": True,
            }
        )
    return targets


def export_pi_model_catalog() -> Optional[Path]:
    """Write `cosplaydad_models.json` into 09_EmberStage_Studio_Lighting_Rig for Pi 5 dropdown sync."""
    pi_data_dir = EMBERSTAGE_DIR / "04_Pi5_Studio_Server_And_PWA_Data"
    if not EMBERSTAGE_DIR.exists():
        return None
    pi_data_dir.mkdir(parents=True, exist_ok=True)
    targets = list_all_project_targets()
    out_path = pi_data_dir / "cosplaydad_models.json"
    payload = {
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "count": len(targets),
        "models": targets,
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path


def suggest_target_for_manifest(manifest: Dict, folder_name: str) -> Optional[Dict[str, str]]:
    """Match explicit `model_id` first, then fuzzy-match `subject_tag` against project catalog."""
    targets = list_all_project_targets()
    by_id = {t["id"].lower(): t for t in targets}

    explicit_id = str(manifest.get("model_id") or "").strip().lower()
    if explicit_id and explicit_id in by_id:
        return by_id[explicit_id]

    tag = str(manifest.get("subject_tag") or folder_name).lower().replace("_", " ")
    if "emberstage" in tag or "ringlight" in tag:
        return by_id.get("emberstage_rig")
    if "plinth" in tag or "champion" in tag or "flight" in tag:
        for t in targets:
            if "Display_Plinths" in t["id"]:
                return t

    best_score = 0.0
    best_target = None
    for t in targets:
        cand = f"{t['code']} {t['title']}".lower()
        score = difflib.SequenceMatcher(None, tag, cand).ratio()
        for word in tag.split():
            if len(word) >= 4 and word in cand:
                score += 0.28
        if score > best_score:
            best_score = score
            best_target = t

    return best_target if best_score >= 0.45 else None


def despeckle_dark_velvet(im: Image.Image, luma_ceiling: float = 52.0, spike_delta: float = 12.0) -> Image.Image:
    """
    Remove isolated bright lint/dust specks and short cloth fibers sitting on dark
    velvet cloth using a 9x9 MedianFilter + NumPy shadow-mask blend, preserving 100%
    of the 3D print details and smooth colored rim-light gradients.
    """
    rgb = im.convert("RGB")
    arr = np.asarray(rgb, dtype=np.float32)
    median_im = rgb.filter(ImageFilter.MedianFilter(size=9))
    med = np.asarray(median_im, dtype=np.float32)

    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    med_luma = 0.299 * med[:, :, 0] + 0.587 * med[:, :, 1] + 0.114 * med[:, :, 2]

    # Velvet dust speck / fiber: neighborhood median is dark cloth (< luma_ceiling)
    # AND pixel spikes above its 9x9 neighborhood median.
    speck_mask = (med_luma < luma_ceiling) & ((luma - med_luma) > spike_delta)

    # Protect bright subject pixels (where local neighborhood itself is bright >= luma_ceiling)
    cleaned = np.where(speck_mask[:, :, None], med, arr)

    # Gentle deep-black toe crush (luma < 12 -> crisp studio black floor)
    clean_luma = 0.299 * cleaned[:, :, 0] + 0.587 * cleaned[:, :, 1] + 0.114 * cleaned[:, :, 2]
    toe_scale = np.clip((clean_luma - 4.0) / np.maximum(clean_luma, 1e-4), 0.25, 1.0)
    deep_shadow = clean_luma < 13.0
    cleaned = np.where(deep_shadow[:, :, None], cleaned * toe_scale[:, :, None], cleaned)

    return Image.fromarray(np.clip(cleaned, 0, 255).astype(np.uint8), mode="RGB")


def smart_subject_stage_crop(im: Image.Image, roi: Optional[List[float]] = None) -> Image.Image:
    """
    Crop cleanly inside the EmberStage stage ROI (between desktop rim towers),
    auto-centering on the illuminated 3D print inside the stage corridor.
    """
    w, h = im.size
    rx0, ry0, rx1, ry1 = roi if (roi and len(roi) == 4) else [0.22, 0.14, 0.72, 0.88]
    # Keep slightly tighter inner bounds so desktop towers at x~0.73 never enter frame
    sx0 = int(w * max(0.18, rx0 - 0.04))
    sx1 = int(w * min(0.70, rx1 - 0.04))
    sy0 = int(h * max(0.10, ry0))
    sy1 = int(h * min(0.92, ry1))

    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    sub = arr[sy0:sy1, sx0:sx1]
    luma = 0.299 * sub[:, :, 0] + 0.587 * sub[:, :, 1] + 0.114 * sub[:, :, 2]
    p92 = float(np.percentile(luma, 92))
    bright = luma >= max(45.0, p92 * 0.65)
    if np.any(bright):
        ys, xs = np.nonzero(bright)
        cx = sx0 + int(np.median(xs))
        cy = sy0 + int(np.median(ys))
    else:
        cx = (sx0 + sx1) // 2
        cy = (sy0 + sy1) // 2

    # Build widest clean 4:3 window around (cx, cy) that stays inside [sx0..sx1]
    half_w = min(cx - sx0, sx1 - cx, int(w * 0.28))
    half_w = max(half_w, int(w * 0.20))
    crop_w = half_w * 2
    crop_h = int(round(crop_w * 3 / 4))
    left = max(0, min(w - crop_w, cx - half_w))
    top = max(0, min(h - crop_h, cy - int(crop_h * 0.54)))
    return im.crop((left, top, left + crop_w, top + crop_h))


def polish_emberstage_image(
    src_path: Path,
    crop_stage: bool = True,
    roi: Optional[List[float]] = None,
    velvet_cleanup: bool = True,
) -> Dict[str, Image.Image]:
    """
    Produce polished MakerWorld Web (4:3 2400x1800), MakerWorld App (3:4 1800x2400),
    and Instagram (4:5 1440x1800) images from a raw EmberStage capture.
    """
    with Image.open(src_path) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")

    if velvet_cleanup:
        im = despeckle_dark_velvet(im)

    if crop_stage:
        im = smart_subject_stage_crop(im, roi=roi)

    # Subtle micro-sharpen for crisp layer-line / sculptural clarity after upscale
    outputs: Dict[str, Image.Image] = {}
    targets: List[Tuple[str, int, int]] = [
        ("mw_4x3", 2400, 1800),
        ("mw_3x4", 1800, 2400),
        ("ig_4x5", 1440, 1800),
    ]
    cw, ch = im.size
    for key, tw, th in targets:
        target_ratio = tw / th
        cur_ratio = cw / ch
        if cur_ratio > target_ratio:
            nw = int(round(ch * target_ratio))
            left = (cw - nw) // 2
            cropped = im.crop((left, 0, left + nw, ch))
        else:
            nh = int(round(cw / target_ratio))
            top = (ch - nh) // 2
            cropped = im.crop((0, top, cw, top + nh))
        resized = cropped.resize((tw, th), Image.Resampling.LANCZOS)
        resized = ImageEnhance.Sharpness(resized).enhance(1.08)
        outputs[key] = resized

    return outputs


def scan_inbox_studio_shoots() -> List[Dict]:
    """Discover all `Studio_*` folders currently waiting in `01_Inbox_Drop/`."""
    shoots: List[Dict] = []
    if not INBOX_DIR.exists():
        return shoots

    for d in sorted(INBOX_DIR.iterdir()):
        if not d.is_dir() or not d.name.startswith("Studio_"):
            continue
        manifest_path = d / "shoot_manifest.json"
        manifest: Dict = {}
        if manifest_path.exists():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except Exception:
                manifest = {}

        imgs = sorted(
            [p for p in d.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
        )
        suggestion = suggest_target_for_manifest(manifest, d.name)
        metrics = manifest.get("metrics") or {}
        shoots.append(
            {
                "folder": d.name,
                "path": str(d),
                "created_at": manifest.get("created_at", ""),
                "subject_tag": manifest.get("subject_tag", d.name),
                "model_id": manifest.get("model_id", ""),
                "project_target": manifest.get("project_target", "both"),
                "image_count": len(imgs),
                "images": [p.name for p in imgs],
                "prop_color": metrics.get("prop_color_name", ""),
                "glare_pct": metrics.get("glare_pct", 0.0),
                "subject_luma": metrics.get("subject_luma", 0.0),
                "diagnostics": metrics.get("diagnostics", []),
                "suggested_target": suggestion,
            }
        )
    return shoots


def ingest_studio_shoot(
    shoot_folder_name: str,
    target_id: Optional[str] = None,
    crop_towers: bool = True,
    velvet_cleanup: bool = True,
    archive_raw: bool = True,
) -> Dict[str, object]:
    """
    Polish and route an EmberStage `Studio_*` folder into its target project's
    `07_Real_Print_Photos/` (or suite photos dir) and back up the raw capture.
    """
    shoot_dir = INBOX_DIR / shoot_folder_name
    if not shoot_dir.exists():
        raise FileNotFoundError(f"Studio shoot not found in Inbox: {shoot_dir}")

    manifest_path = shoot_dir / "shoot_manifest.json"
    manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest_path.exists()
        else {}
    )

    targets = {t["id"].lower(): t for t in list_all_project_targets()}
    chosen = None
    if target_id:
        chosen = targets.get(target_id.lower())
        if not chosen:
            # Allow partial prefix e.g. "MW_60_Flinns_Lantern" or "MW_38"
            for t in targets.values():
                if t["id"].lower().startswith(target_id.lower()):
                    chosen = t
                    break
    if not chosen:
        chosen = suggest_target_for_manifest(manifest, shoot_folder_name)
    if not chosen:
        raise ValueError(
            f"Could not auto-resolve target model for '{shoot_folder_name}'. Pass --target <MW_XX_...>."
        )

    photos_dir = DRIVE_ROOT / chosen["photos_rel"]
    photos_dir.mkdir(parents=True, exist_ok=True)

    # Pick master 4:3 capture (prefer *_makerworld_1600x1200.jpg)
    jpgs = sorted(
        [p for p in shoot_dir.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
    )
    if not jpgs:
        raise RuntimeError(f"No images found inside {shoot_dir}")

    master_src = jpgs[0]
    for p in jpgs:
        if "makerworld" in p.name.lower() or "1600x1200" in p.name.lower():
            master_src = p
            break

    roi = (manifest.get("metrics") or {}).get("roi")
    polished = polish_emberstage_image(
        master_src,
        crop_stage=crop_towers,
        roi=roi,
        velvet_cleanup=velvet_cleanup,
    )

    tag_slug = re.sub(r"[^a-zA-Z0-9]+", "_", str(manifest.get("subject_tag") or "EmberStage")).strip("_")
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_4x3 = photos_dir / f"01_EmberStage_{tag_slug}_4x3_2400x1800.jpg"
    out_3x4 = photos_dir / f"02_EmberStage_{tag_slug}_3x4_1800x2400.jpg"
    out_ig = photos_dir / f"03_EmberStage_{tag_slug}_IG_4x5_1440x1800.jpg"

    # Avoid overwriting if multiple looks are shot for the same model
    if out_4x3.exists():
        out_4x3 = photos_dir / f"EmberStage_{tag_slug}_{stamp}_4x3_2400x1800.jpg"
        out_3x4 = photos_dir / f"EmberStage_{tag_slug}_{stamp}_3x4_1800x2400.jpg"
        out_ig = photos_dir / f"EmberStage_{tag_slug}_{stamp}_IG_4x5_1440x1800.jpg"

    polished["mw_4x3"].save(out_4x3, "JPEG", quality=94, optimize=True)
    polished["mw_3x4"].save(out_3x4, "JPEG", quality=94, optimize=True)
    polished["ig_4x5"].save(out_ig, "JPEG", quality=94, optimize=True)

    archived_to = ""
    if archive_raw:
        STUDIO_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        bk_dst = STUDIO_BACKUP_DIR / shoot_folder_name
        if bk_dst.exists():
            shutil.rmtree(bk_dst)
        shutil.move(str(shoot_dir), str(bk_dst))
        archived_to = str(bk_dst)

    return {
        "shoot": shoot_folder_name,
        "target_id": chosen["id"],
        "photos_dir": str(photos_dir),
        "saved_files": [out_4x3.name, out_3x4.name, out_ig.name],
        "archived_raw_to": archived_to,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="EmberStage Studio Shoot Ingest & Polish")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("scan", help="Scan 01_Inbox_Drop for Studio_* shoots and sync Pi model catalog")
    sub.add_parser("sync-catalog", help="Export cosplaydad_models.json to 09_EmberStage_Studio_Lighting_Rig")

    ing = sub.add_parser("ingest", help="Polish and route a Studio_* shoot to its target project")
    ing.add_argument("--shoot", required=True, help="Studio_* folder name inside 01_Inbox_Drop")
    ing.add_argument("--target", default=None, help="Explicit target ID (e.g. MW_60_Flinns_Lantern)")
    ing.add_argument("--no-crop-towers", action="store_true", help="Keep full uncropped OAK-D frame")
    ing.add_argument("--no-velvet-clean", action="store_true", help="Skip dark-velvet lint despeckle")
    ing.add_argument("--keep-in-inbox", action="store_true", help="Copy without moving raw shoot to backup")

    args = parser.parse_args()
    if args.cmd == "sync-catalog":
        out = export_pi_model_catalog()
        print(f"[EmberStage] Synced model catalog -> {out}")
    elif args.cmd == "scan":
        cat = export_pi_model_catalog()
        if cat:
            print(f"[EmberStage] Updated Pi 5 model picker catalog ({cat.name})")
        shoots = scan_inbox_studio_shoots()
        if not shoots:
            print("[EmberStage] No Studio_* capture folders waiting in 01_Inbox_Drop.")
            return
        print(f"[EmberStage] Found {len(shoots)} Studio capture session(s) in 01_Inbox_Drop:")
        for s in shoots:
            sug = s["suggested_target"]["id"] if s["suggested_target"] else "UNMATCHED (pass --target)"
            diag = "; ".join(s["diagnostics"]) if s["diagnostics"] else "Exposure OK"
            print(
                f"  • {s['folder']} ({s['image_count']} imgs, color={s['prop_color'] or 'n/a'}, "
                f"luma={s['subject_luma']}, glare={s['glare_pct']}%) -> Suggested: {sug} [{diag}]"
            )
    elif args.cmd == "ingest":
        res = ingest_studio_shoot(
            args.shoot,
            target_id=args.target,
            crop_towers=not args.no_crop_towers,
            velvet_cleanup=not args.no_velvet_clean,
            archive_raw=not args.keep_in_inbox,
        )
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
