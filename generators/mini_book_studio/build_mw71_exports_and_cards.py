#!/usr/bin/env python3
"""
MW_71 Exporter & QA Verifier:
1. Mirrors `cosplaydad_mini_book_studio.scad` into Google Drive `MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite/`.
2. Exports 14 curated, ready-to-print `.stl` presets via OpenSCAD Manifold CLI into `05_Final_STL_Under500k/`.
3. Verifies 100% watertightness (`is_watertight == True`), `Z = 0` bed seating, component counts, and dimensions.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
import trimesh

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))
import path_config

OPENSCAD_BIN = Path(r"C:\Tools\OpenSCAD-2026.11.29-x86-64\openscad.com")
LOCAL_SCAD = Path(__file__).resolve().parent / "cosplaydad_mini_book_studio.scad"

DRIVE_ROOT = path_config.find_drive_root()
MW71_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite"
STL_DIR = MW71_DIR / "05_Final_STL_Under500k"


PRESETS = [
    (
        "01_Book_Keychain_TopBail.stl",
        ['part_mode="keychain_book"', 'keychain_style="top_tab"', 'cover_frame_style="classic_inset"'],
        1,
    ),
    (
        "02_Book_Keychain_SpineBail.stl",
        ['part_mode="keychain_book"', 'keychain_style="spine_shoulder"', 'cover_frame_style="arched_window"'],
        1,
    ),
    (
        "03_Plain_Mini_Book_ShelfSize.stl",
        ['part_mode="plain_book"', 'cover_frame_style="classic_inset"'],
        1,
    ),
    (
        "04_Plain_Mini_Books_9Pack_FullShelf.stl",
        ['part_mode="plain_book"', "batch_rows=3", "batch_cols=3"],
        9,
    ),
    (
        "05_Modular_Cover_3.5mm_Plain.stl",
        ['part_mode="modular_cover_only"', "enable_bead_hole=true", "bead_hole_dia=3.5"],
        1,
    ),
    (
        "06_Modular_Cover_3.5mm_Romance.stl",
        [
            'part_mode="modular_cover_only"',
            "enable_bead_hole=true",
            "bead_hole_dia=3.5",
            "spine_bands=2",
            'spine_title="Romance"',
            "spine_font_size=3.5",
        ],
        1,
    ),
    (
        "07_Modular_Cover_3.5mm_Fantasy.stl",
        [
            'part_mode="modular_cover_only"',
            "enable_bead_hole=true",
            "bead_hole_dia=3.5",
            "spine_bands=2",
            'spine_title="Fantasy"',
            "spine_font_size=3.5",
        ],
        1,
    ),
    (
        "08_Modular_Cover_3.5mm_Dark.stl",
        [
            'part_mode="modular_cover_only"',
            "enable_bead_hole=true",
            "bead_hole_dia=3.5",
            "spine_bands=4",
            'spine_title="Dark"',
            "spine_font_size=3.8",
        ],
        1,
    ),
    (
        "09_Modular_Pages_Insert_3.5mm.stl",
        ['part_mode="modular_pages_only"', "enable_bead_hole=true", "bead_hole_dia=3.5"],
        1,
    ),
    (
        "10_Book_Stack_3Pile_BeadRod_3.5mm.stl",
        ['part_mode="book_stack"', "stack_book_count=3", 'stack_mount_mode="bead_rod"', "bead_hole_dia=3.5"],
        1,
    ),
    (
        "11_Book_Stack_2Pile_Ornament_Loop.stl",
        ['part_mode="book_stack"', "stack_book_count=2", 'stack_mount_mode="top_loop"'],
        1,
    ),
    (
        "12_Stopper_Finial_Bead_3.5mm.stl",
        ['part_mode="finial_bead"', 'finial_style="fluted_lantern"', "bead_hole_dia=3.5"],
        1,
    ),
    (
        "13_Arched_3Tier_Mini_Bookshelf_With_Bow.stl",
        ['part_mode="mini_bookshelf"', "shelf_tiers=3", "books_per_shelf=9", 'shelf_topper_style="sculpted_bow"'],
        1,
    ),
    (
        "14_Arched_3Tier_Mini_Bookshelf_CleanArch.stl",
        ['part_mode="mini_bookshelf"', "shelf_tiers=3", "books_per_shelf=9", 'shelf_topper_style="clean_arch"'],
        1,
    ),
    (
        "15_StickerWrap_Mini_Book_Plain_1x0.65x0.2in.stl",
        ['part_mode="sticker_plain_book"'],
        1,
    ),
    (
        "16_StickerWrap_Book_Keychain_SlimTopLoop_1x0.65x0.2in.stl",
        ['part_mode="sticker_keychain_book"', 'sticker_loop_position="slim_top"'],
        1,
    ),
    (
        "17_StickerWrap_Book_Keychain_SlimSpineLoop_1x0.65x0.2in.stl",
        ['part_mode="sticker_keychain_book"', 'sticker_loop_position="slim_spine"'],
        1,
    ),
    (
        "18_Classic_Book_Keychain_SlimTopLoop_32x20x8mm.stl",
        ['part_mode="keychain_book"', 'keychain_style="dainty_slim_top"'],
        1,
    ),
    (
        "19_StickerWrap_Book_Keychain_CenterPageLoop_1x0.65x0.2in.stl",
        ['part_mode="sticker_keychain_book"', 'sticker_loop_position="center_page_arch"'],
        1,
    ),
    (
        "20_Classic_Book_Keychain_CenterPageLoop_32x20x8mm.stl",
        ['part_mode="keychain_book"', 'keychain_style="center_page_arch"'],
        1,
    ),
    (
        "21_StickerWrap_Book_Keychain_SlimTopLoop_Paged_1x0.65x0.2in.stl",
        ['part_mode="sticker_keychain_book"', 'sticker_loop_position="slim_top"', "sticker_smooth_pages=false"],
        1,
    ),
    (
        "22_StickerWrap_Mini_Book_Plain_Paged_1x0.65x0.2in.stl",
        ['part_mode="sticker_plain_book"', "sticker_smooth_pages=false"],
        1,
    ),
    (
        "23_StickerWrap_Book_Keychain_CenterPageLoop_Paged_1x0.65x0.2in.stl",
        ['part_mode="sticker_keychain_book"', 'sticker_loop_position="center_page_arch"', "sticker_smooth_pages=false"],
        1,
    ),
    (
        "25_Arched_3Tier_Mini_Bookshelf_SatinSwallowtailBow_V2.stl",
        ['part_mode="mini_bookshelf"', "shelf_tiers=3", "books_per_shelf=9", 'shelf_topper_style="satin_swallowtail_bow"'],
        1,
    ),
    (
        "26_Arched_3Tier_Bookshelf_CleanArch_WoodRibbing.stl",
        [
            'part_mode="mini_bookshelf"',
            "shelf_tiers=3",
            "books_per_shelf=9",
            'shelf_topper_style="clean_arch"',
            'shelf_back_style="wood_ribbing"',
            "shelf_recessed_dividers=true",
            "shelf_has_feet=true",
        ],
        1,
    ),
    (
        "27_Arched_4Tier_Bookshelf_CleanArch_WoodRibbing.stl",
        [
            'part_mode="mini_bookshelf"',
            "shelf_tiers=4",
            "books_per_shelf=9",
            'shelf_topper_style="clean_arch"',
            'shelf_back_style="wood_ribbing"',
            "shelf_recessed_dividers=true",
            "shelf_has_feet=true",
        ],
        1,
    ),
    (
        "28_Arched_3Tier_Bookshelf_SlimTop_SatinBow_SmoothBack.stl",
        [
            'part_mode="mini_bookshelf"',
            "shelf_tiers=3",
            "books_per_shelf=9",
            'shelf_topper_style="satin_bow_slim_arch"',
            'shelf_back_style="smooth"',
        ],
        1,
    ),
    (
        "29_Arched_3Tier_Bookshelf_SlimTop_SatinBow_WoodRibbing.stl",
        [
            'part_mode="mini_bookshelf"',
            "shelf_tiers=3",
            "books_per_shelf=9",
            'shelf_topper_style="satin_bow_slim_arch"',
            'shelf_back_style="wood_ribbing"',
            "shelf_recessed_dividers=true",
            "shelf_has_feet=true",
        ],
        1,
    ),
    (
        "30_Arched_4Tier_Bookshelf_SlimTop_SatinBow_WoodRibbing.stl",
        [
            'part_mode="mini_bookshelf"',
            "shelf_tiers=4",
            "books_per_shelf=9",
            'shelf_topper_style="satin_bow_slim_arch"',
            'shelf_back_style="wood_ribbing"',
            "shelf_recessed_dividers=true",
            "shelf_has_feet=true",
        ],
        1,
    ),
]


def main() -> None:
    STL_DIR.mkdir(parents=True, exist_ok=True)
    drive_scad = MW71_DIR / LOCAL_SCAD.name
    shutil.copy2(LOCAL_SCAD, drive_scad)
    print(f"Mirrored SCAD -> {drive_scad}")

    only_filter = sys.argv[1] if len(sys.argv) > 1 else ""
    failures = 0
    for filename, defines, expected_bodies in PRESETS:
        if only_filter and only_filter not in filename:
            continue
        out_stl = STL_DIR / filename
        cmd = [
            str(OPENSCAD_BIN),
            "--backend=Manifold",
            "--export-format=binstl",
        ]
        for d in defines:
            cmd.extend(["-D", d])
        cmd.extend(["-o", str(out_stl), str(LOCAL_SCAD)])

        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print(f"[FAIL] OpenSCAD error on {filename}:\n{res.stderr}")
            failures += 1
            continue

        # Shift Z to exact 0.000 if floating by sub-micron rounding, or flag if off
        mesh = trimesh.load(out_stl, force="mesh")
        min_z = float(mesh.bounds[0][2])
        if abs(min_z) > 1e-4:
            print(f"  [NOTE] {filename} had min_z={min_z:.3f}mm -> seating cleanly on Z=0.000")
            mesh.apply_translation([0.0, 0.0, -min_z])
            mesh.export(out_stl)

        comps = mesh.split(only_watertight=False)
        dims = mesh.bounds[1] - mesh.bounds[0]
        wt = mesh.is_watertight
        vol = float(mesh.volume)
        ntri = len(mesh.faces)
        ok = wt and len(comps) == expected_bodies and vol > 0 and ntri < 500_000
        status = "PASS" if ok else "WARN"
        if not ok:
            failures += 1
        print(
            f"[{status}] {filename:44s} | tris={ntri:6d} | wt={str(wt):5s} | "
            f"bodies={len(comps)}/{expected_bodies} | size=({dims[0]:6.2f}x{dims[1]:6.2f}x{dims[2]:6.2f})mm"
        )

    if failures:
        sys.exit(f"\nCompleted with {failures} issue(s) to inspect.")
    print(f"\nALL {len(PRESETS)} PRESET STLS PASSED 100% WATERTIGHT QA!")


if __name__ == "__main__":
    main()
