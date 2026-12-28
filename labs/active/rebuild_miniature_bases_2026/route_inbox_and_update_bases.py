#!/usr/bin/env python3
"""
Route all 2026-12-26 inbox photos & EmberStage NEW0020 shoot cleanly out of
`01_Inbox_Drop/` to their verified target folders, update
`01_Universal_Miniature_Bases/MakerWorld_Ready/` with the brand-new BLACK
32mm base real photos + 360-spin video, and build a single 5-up verification strip.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageOps

from cosplaydad.config import find_drive_root

DRIVE_ROOT = find_drive_root()
INBOX = DRIVE_ROOT / "01_Inbox_Drop"
MW_MODELS = DRIVE_ROOT / "04_MakerWorld_Models"
BASES_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite" / "01_Universal_Miniature_Bases"
MWR_DIR = BASES_DIR / "MakerWorld_Ready"
QA_DIR = BASES_DIR / "qa_plate_audits_2026"


def move_files(paths: list[Path], dst_dir: Path) -> list[str]:
    dst_dir.mkdir(parents=True, exist_ok=True)
    moved = []
    for p in paths:
        if p.exists():
            target = dst_dir / p.name
            shutil.move(str(p), str(target))
            moved.append(p.name)
    return moved


def stage_clean_4x3(src: Path, dst: Path, crop_frac: tuple[float, float, float, float] | None = None, enhance: bool = True) -> None:
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    if crop_frac is not None:
        w, h = im.size
        x0, y0, x1, y1 = crop_frac
        im = im.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
    w, h = im.size
    target_ar = 4.0 / 3.0
    if w / h > target_ar + 0.002:
        nw = int(round(h * target_ar))
        ox = (w - nw) // 2
        im = im.crop((ox, 0, ox + nw, h))
    elif w / h < target_ar - 0.002:
        nh = int(round(w / target_ar))
        oy = (h - nh) // 2
        im = im.crop((0, oy, w, oy + nh))
    if im.size != (2400, 1800):
        im = im.resize((2400, 1800), Image.Resampling.LANCZOS)
    if enhance:
        im = ImageEnhance.Contrast(im).enhance(1.05)
        im = ImageEnhance.Sharpness(im).enhance(1.10)
    im.save(dst, quality=95)
    print(f"  [Staged 4:3] {src.name} -> {dst.name}")


def main() -> int:
    # 1. Route MW_500 Foldable Gothic Two-Storey Ruin (IMG_6078-6082; move blurry IMG_6080 to _culled)
    mw500_dir = MW_MODELS / "MW_500_Foldable_Gothic_Two_Storey_Ruin" / "07_Real_Print_Photos"
    m500 = move_files([INBOX / f"IMG_{n}.jpg" for n in (6078, 6079, 6081, 6082)], mw500_dir)
    m500_cull = move_files([INBOX / "IMG_6080.jpg"], mw500_dir / "_culled_blurry")
    print(f"[MW_500] Moved {len(m500)} sharp photos (+{len(m500_cull)} blurry culled) -> {mw500_dir}")

    # 2. Route MW_265 Stealth Feline Filigree Coasters & Caddy (IMG_6087-6091)
    mw265_dir = MW_MODELS / "MW_265_Stealth_Feline_Filigree_Coasters_And_Caddy" / "07_Real_Print_Photos"
    m265 = move_files([INBOX / f"IMG_{n}.jpg" for n in range(6087, 6092)], mw265_dir)
    print(f"[MW_265] Moved {len(m265)} real print photos -> {mw265_dir}")

    # 3. Route MW_502 Industrial Pipes & Drums 10pc Scatter Pack (IMG_6102-6106)
    mw502_dir = MW_MODELS / "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack" / "07_Real_Print_Photos"
    m502 = move_files([INBOX / f"IMG_{n}.jpg" for n in range(6102, 6107)], mw502_dir)
    print(f"[MW_502] Moved {len(m502)} real print photos -> {mw502_dir}")

    # 4. Route BLACK Miniature Bases (NEW0020 EmberStage shoot + IMG_6098-6101 + IMG_6107-6121)
    bases_raw_dir = BASES_DIR / "07_Real_Print_Photos" / "20261226_Black_32mm_H2S_Shoot"
    bases_inbox_files = (
        sorted(INBOX.glob("*NEW0020*"))
        + [INBOX / f"IMG_{n}.jpg" for n in range(6098, 6102)]
        + [INBOX / f"IMG_{n}.jpg" for n in range(6107, 6122)]
    )
    mbases = move_files(bases_inbox_files, bases_raw_dir)
    print(f"[01_Universal_Miniature_Bases] Moved {len(mbases)} raw files -> {bases_raw_dir}")

    # 5. Update MakerWorld_Ready/ with the 5 FINAL clean un-annotated real photos + 360° video!
    # Remove superseded grey placeholders (keeping 05_RealLife_3_Underside_Penny_And_Magnets_4x3.jpg!)
    for old_name in [
        "03_RealLife_1_Assortment_Oblique3Q_4x3.jpg",
        "04_RealLife_2_PEI_BuildPlate_TopDown_4x3.jpg",
        "05b_RealLife_4_PEI_Underside_Pockets_Low3Q_4x3.jpg",
    ]:
        old_p = MWR_DIR / old_name
        if old_p.exists():
            old_p.unlink()
            print(f"  [Replaced old grey placeholder] {old_name}")

    # Slot 2 (RealLife_1): EmberStage NEW0020 HERO — matte black 32mm pile + 32mm miniature for scale (native 2400x1800!)
    stage_clean_4x3(
        bases_raw_dir / "20261226_210428_NEW0020_shot01_HERO_0deg_tile02_sculpted_3_4_master_2400x1800.jpg",
        MWR_DIR / "03_RealLife_1_BlackBases_Pile_With_Mini_Scale_4x3.jpg",
        enhance=False,
    )
    # Slot 3 (RealLife_2): Tight razor-sharp macro of filled 32mm BLACK bases on Bambu Gold Textured PEI!
    stage_clean_4x3(
        bases_raw_dir / "IMG_6111.jpg",
        MWR_DIR / "04_RealLife_2_Filled_32mm_BlackPlate_PEI_4x3.jpg",
    )
    # Slot 4 (RealLife_3): 05_RealLife_3_Underside_Penny_And_Magnets_4x3.jpg stays intact!
    assert (MWR_DIR / "05_RealLife_3_Underside_Penny_And_Magnets_4x3.jpg").exists()

    # Extra Angle 4 (RealLife_4): Crisp high-angle overhead of all 36 black textured-PEI tops + mini!
    stage_clean_4x3(
        bases_raw_dir / "IMG_6120.jpg",
        MWR_DIR / "05b_RealLife_4_BlackBases_Overhead_Pile_Mini_4x3.jpg",
        crop_frac=(0.02, 0.14, 0.98, 0.72),
    )
    # Extra Angle 5 (RealLife_5): Full unclipped 6x6 (36 bases) black grid overview on Bambu Gold Textured PEI!
    stage_clean_4x3(
        bases_raw_dir / "IMG_6099.jpg",
        MWR_DIR / "05c_RealLife_5_Full36_BlackGrid_PEI_Overview_4x3.jpg",
        crop_frac=(0.0, 0.24, 1.0, 0.86),
    )

    # Bonus Real 360° Spin Video (4:3 MakerWorld format, 5.4 MB)
    vid_src = bases_raw_dir / "20261226_210428_NEW0020_video_new0020_360_spin_4x3_MW.mp4"
    vid_dst = MWR_DIR / "10_Video_360_BlackBases_Mini_4x3.mp4"
    if vid_src.exists():
        shutil.copy2(vid_src, vid_dst)
        print(f"  [Staged 360 Video] {vid_dst.name} ({vid_dst.stat().st_size/1024/1024:.2f} MB)")

    # Build single compact 5-up visual check strip for direct AI QA!
    final_reals = [
        MWR_DIR / "03_RealLife_1_BlackBases_Pile_With_Mini_Scale_4x3.jpg",
        MWR_DIR / "04_RealLife_2_Filled_32mm_BlackPlate_PEI_4x3.jpg",
        MWR_DIR / "05_RealLife_3_Underside_Penny_And_Magnets_4x3.jpg",
        MWR_DIR / "05b_RealLife_4_BlackBases_Overhead_Pile_Mini_4x3.jpg",
        MWR_DIR / "05c_RealLife_5_Full36_BlackGrid_PEI_Overview_4x3.jpg",
    ]
    sheet = Image.new("RGB", (1560, 840), (18, 22, 30))
    d = ImageDraw.Draw(sheet)
    for i, fp in enumerate(final_reals):
        im = Image.open(fp).convert("RGB").resize((500, 375), Image.Resampling.LANCZOS)
        r, c = divmod(i, 3)
        x0, y0 = 15 + c * 515, 15 + r * 410
        sheet.paste(im, (x0, y0 + 24))
        d.text((x0 + 4, y0 + 4), fp.name[:52], fill=(130, 240, 190))
    out_strip = QA_DIR / "_final_5_real_photos_check.jpg"
    sheet.save(out_strip, quality=90)
    print(f"[QA Strip] Saved {out_strip}")

    # Report anything remaining in 01_Inbox_Drop
    rem = [p.name for p in sorted(INBOX.iterdir()) if p.is_file()]
    print(f"[Inbox Remaining Files]: {rem}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
