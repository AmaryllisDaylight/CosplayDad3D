#!/usr/bin/env python3
"""
Reusable Reference Pack Downloader & Contact Sheet Verifier for MW_100_Genshin_Accessories.
Downloads CDN reference images for a batch JSON, validates real image bytes via Pillow,
ONLY creates `MW_100_Genshin_Accessories/Cxxx_<Name>_Accessories/` folders if >= 1 valid
reference image succeeds, and builds a compact 1-image contact proof sheet for visual QA!
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root

STAGE_DIRS = [
    "01_Reference_Photos",
    "02_Paint_And_Finish_Concepts",
    "04_Blender_Working",
    "05_Final_STL_Under500k",
    "06_Bambu_3MF_Profile",
    "07_Real_Print_Photos",
]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def download_batch(spec_json: Path, proof_out: Path) -> dict:
    spec = json.loads(spec_json.read_text(encoding="utf-8"))
    mw_root = Path(find_drive_root()) / "04_MakerWorld_Models" / "MW_100_Genshin_Accessories"
    results = {}
    tiles = []

    for entry in spec:
        code = entry["code"]          # e.g. C003
        slug = entry["slug"]          # e.g. Furina
        folder_name = f"{code}_{slug}_Accessories"
        urls = entry["images"]        # list of [filename, url]

        # Download into memory first so we NEVER create an empty Google Drive folder on failure!
        good_files = []
        for fn, url in urls:
            try:
                req = urllib.request.Request(url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=25) as r:
                    data = r.read()
                if len(data) < 4000:
                    raise ValueError(f"too small ({len(data)} bytes)")
                good_files.append((fn, data, url))
            except Exception as e:
                print(f"  [WARN] {code} {slug} {fn}: {e}")

        if not good_files:
            print(f"  [MISS] {code} {slug}: 0 valid reference images downloaded -> SKIPPED Drive folder!")
            results[slug] = {"status": "MISSING", "downloaded": 0}
            continue

        char_dir = mw_root / folder_name
        for sd in STAGE_DIRS:
            (char_dir / sd).mkdir(parents=True, exist_ok=True)
        ref_dir = char_dir / "01_Reference_Photos"

        saved_meta = []
        for fn, data, url in good_files:
            dst = ref_dir / fn
            dst.write_bytes(data)
            try:
                with Image.open(dst) as im:
                    im.verify()
                with Image.open(dst) as im2:
                    w, h = im2.size
                    saved_meta.append({"file": fn, "w": w, "h": h, "kb": len(data) // 1024, "url": url})
            except Exception as e:
                print(f"  [BAD_IMG] {fn}: {e}")
                dst.unlink(missing_ok=True)

        if not saved_meta:
            # Remove empty folder cleanly if all bytes failed verify
            import shutil
            shutil.rmtree(char_dir, ignore_errors=True)
            results[slug] = {"status": "MISSING", "downloaded": 0}
            continue

        # Save source metadata JSON inside 01_Reference_Photos
        (ref_dir / "reference_sources.json").write_text(
            json.dumps({"code": f"MW_100-{code}", "character": entry["name"], "product_url": entry.get("product_url", ""), "images": saved_meta}, indent=2),
            encoding="utf-8",
        )
        print(f"  [OK] MW_100-{code} {slug:16s} -> {len(saved_meta)} verified ref images in {folder_name}")
        results[slug] = {"status": "FOUND", "folder": str(char_dir), "downloaded": len(saved_meta), "images": saved_meta}

        # Pick top 2 images per character for compact batch contact proof sheet
        for sm in saved_meta[:2]:
            im_p = ref_dir / sm["file"]
            tiles.append((f"{code} {slug} | {sm['file'][:24]}", im_p))

    if tiles:
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        tw, th = 320, 320
        canvas = Image.new("RGB", (cols * tw, rows * th), (18, 20, 26))
        draw = ImageDraw.Draw(canvas)
        for i, (lbl, imp) in enumerate(tiles):
            r, c = divmod(i, cols)
            im = Image.open(imp).convert("RGB")
            # Crop top square if huge vertical strip
            if im.height > im.width * 2.5:
                im = im.crop((0, 0, im.width, min(im.height, int(im.width * 1.4))))
            im.thumbnail((tw - 10, th - 26), Image.Resampling.LANCZOS)
            canvas.paste(im, (c * tw + (tw - im.width) // 2, r * th + 22 + (th - 26 - im.height) // 2))
            draw.text((c * tw + 6, r * th + 4), lbl, fill=(255, 232, 120))
        proof_out.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(proof_out, quality=88)
        print("Saved contact proof:", proof_out)
    return results


if __name__ == "__main__":
    download_batch(Path(sys.argv[1]), Path(sys.argv[2]))
