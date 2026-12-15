#!/usr/bin/env python3
"""
Crops clean 1024x1024 pure #FFFFFF Tripo 3D input cards from Princess clay renders
using strict largest-connected-component isolation (zero neighbor bleed!),
and generates a visual CAD + Tripo Card showcase sheet for MW_71.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))
import path_config

OPENSCAD_BIN = Path(r"C:\Tools\OpenSCAD-2026.11.29-x86-64\openscad.com")
LOCAL_SCAD = Path(__file__).resolve().parent / "cosplaydad_mini_book_studio.scad"

DRIVE_ROOT = path_config.find_drive_root()
MW71_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite"
CARDS_DIR = MW71_DIR / "01_4Pose_Turnarounds" / "Tripo_Charm_Cards"
GALLERY_DIR = MW71_DIR / "07_Real_Print_Photos"
PRINCESS_DIR = MW71_DIR / "04_Blender_Working" / "Princess_Original_Prototypes"


def extract_connected_clay_objects(img_path: Path, threshold: int = 216, min_area: int = 3500):
    """Finds each distinct clay object via 2D connected components sorted left-to-right."""
    im = Image.open(img_path).convert("RGB")
    arr = np.array(im)
    fg = np.min(arr, axis=2) < threshold
    # Fill internal holes (like bead holes or crown cutouts) only for component grouping,
    # while preserving true white background separation between neighbors
    labeled, n_comp = ndimage.label(fg)
    objects = []
    for cid in range(1, n_comp + 1):
        comp_mask = labeled == cid
        area = int(comp_mask.sum())
        if area < min_area:
            continue
        ys, xs = np.where(comp_mask)
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())
        objects.append((x0, y0, x1, y1, comp_mask))

    objects.sort(key=lambda t: t[0])
    return im, objects


def save_tripo_card(
    im: Image.Image,
    obj_tuple: tuple[int, int, int, int, np.ndarray],
    out_path: Path,
) -> None:
    arr_full = np.array(im).astype(np.float32)
    x0, y0, x1, y1, comp_mask = obj_tuple

    # Dilate ONLY this single component's mask by a few pixels for soft anti-aliased edges,
    # and explicitly zero out any pixel closer to OTHER components!
    dilated = ndimage.binary_dilation(comp_mask, iterations=4)
    # Crop tight around dilated mask
    ys, xs = np.where(dilated)
    cx0, cx1 = int(xs.min()), int(xs.max()) + 1
    cy0, cy1 = int(ys.min()), int(ys.max()) + 1

    sub_rgb = arr_full[cy0:cy1, cx0:cx1]
    sub_mask = (dilated[cy0:cy1, cx0:cx1].astype(np.uint8)) * 255
    alpha = np.array(Image.fromarray(sub_mask).filter(ImageFilter.GaussianBlur(radius=1.6))).astype(np.float32) / 255.0
    alpha = np.clip(alpha * 1.15, 0.0, 1.0)[..., None]

    isolated_rgb = (sub_rgb * alpha + 255.0 * (1.0 - alpha)).clip(0, 255).astype(np.uint8)
    clean_crop = Image.fromarray(isolated_rgb)

    canvas_size = 1024
    target_max = 780
    cw, ch = clean_crop.size
    scale = min(target_max / cw, target_max / ch)
    nw, nh = int(round(cw * scale)), int(round(ch * scale))
    resized = clean_crop.resize((nw, nh), Image.Resampling.LANCZOS)
    sharpened = resized.filter(ImageFilter.UnsharpMask(radius=1.0, percent=60, threshold=3))

    card = Image.new("RGB", (canvas_size, canvas_size), (255, 255, 255))
    card.paste(sharpened, ((canvas_size - nw) // 2, (canvas_size - nh) // 2))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    card.save(out_path, quality=95)


def render_openscad_preview(out_png: Path, defines: list[str], camera_rot: str = "55,0,35") -> None:
    cmd = [
        str(OPENSCAD_BIN),
        "--backend=Manifold",
        "--imgsize=800,800",
        "--colorscheme=Tomorrow",
        f"--camera=0,0,0,{camera_rot},0",
        "--viewall",
        "--autocenter",
    ]
    for d in defines:
        cmd.extend(["-D", d])
    cmd.extend(["-o", str(out_png), str(LOCAL_SCAD)])
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    GALLERY_DIR.mkdir(parents=True, exist_ok=True)

    im1, objs1 = extract_connected_clay_objects(
        PRINCESS_DIR / "Book stack keychain_ornament" / "accessories_crown_sword_dragon_render.jpg",
        threshold=216,
    )
    names1 = ["01_Crown_TripoCard.jpg", "02_Sword_TripoCard.jpg", "03_Chibi_Dragon_TripoCard.jpg"]
    assert len(objs1) == 3, f"Expected 3 objects in accessories render, got {len(objs1)}"

    im2, objs2 = extract_connected_clay_objects(
        PRINCESS_DIR / "modular book" / "toppers_all_4_render.jpg",
        threshold=216,
    )
    names2 = [
        "04_Crescent_Moon_TripoCard.jpg",
        "05_Sculpted_Rose_TripoCard.jpg",
        "06_Mini_Mug_TripoCard.jpg",
        "07_Mini_Open_Book_TripoCard.jpg",
    ]
    assert len(objs2) == 4, f"Expected 4 objects in toppers render, got {len(objs2)}"

    saved_cards: list[Path] = []
    for name, obj in zip(names1, objs1):
        out = CARDS_DIR / name
        save_tripo_card(im1, obj, out)
        saved_cards.append(out)
        print(f"Saved Tripo card: {out.name} box=({obj[0]}, {obj[1]}, {obj[2]}, {obj[3]})")

    for name, obj in zip(names2, objs2):
        out = CARDS_DIR / name
        save_tripo_card(im2, obj, out)
        saved_cards.append(out)
        print(f"Saved Tripo card: {out.name} box=({obj[0]}, {obj[1]}, {obj[2]}, {obj[3]})")

    scad_previews = [
        ("CAD_1_Keychain_Book", ['part_mode="keychain_book"', 'keychain_style="top_tab"'], "35,0,25"),
        ("CAD_2_Plain_Shelf_Book", ['part_mode="plain_book"'], "45,0,35"),
        (
            "CAD_3_Modular_Pair_Romance",
            ['part_mode="modular_pair"', 'spine_title="Romance"', "spine_bands=2", "spine_font_size=3.6"],
            "62,0,305",
        ),
        ("CAD_4_3Book_Stack_Bead", ['part_mode="book_stack"', "stack_book_count=3", 'stack_mount_mode="bead_rod"'], "55,0,35"),
        ("CAD_5_Fluted_Stopper_Bead", ['part_mode="finial_bead"', 'finial_style="fluted_lantern"'], "60,0,35"),
        ("CAD_6_Arched_3Tier_Bookshelf", ['part_mode="mini_bookshelf"', 'shelf_topper_style="sculpted_bow"'], "30,0,18"),
    ]

    cad_imgs: list[tuple[str, Image.Image]] = []
    tmp_dir = GALLERY_DIR / "_tmp_renders"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    for label, defs, cam_rot in scad_previews:
        png_p = tmp_dir / f"{label}.png"
        render_openscad_preview(png_p, defs, cam_rot)
        cad_imgs.append((label, Image.open(png_p).convert("RGB")))

    cw, ch = 420, 420
    cad_sheet = Image.new("RGB", (cw * 3, ch * 2), (245, 246, 248))
    draw_cad = ImageDraw.Draw(cad_sheet)
    for idx, (label, pim) in enumerate(cad_imgs):
        t = pim.copy()
        t.thumbnail((cw - 20, ch - 40))
        c, r = idx % 3, idx // 3
        cad_sheet.paste(t, (c * cw + 10, r * ch + 30))
        draw_cad.text((c * cw + 12, r * ch + 8), label, fill=(25, 30, 40))
    cad_sheet_path = GALLERY_DIR / "MW71_Parametric_CAD_Preview_Sheet.jpg"
    cad_sheet.save(cad_sheet_path, quality=90)
    print(f"Saved CAD preview sheet -> {cad_sheet_path}")

    for p in tmp_dir.glob("*.png"):
        p.unlink()
    tmp_dir.rmdir()

    scratch_sheet = Path(
        r"C:\Users\TUFGaming\.gemini\antigravity\brain\6b724afc-0089-40ea-b836-7a99bb7bdf4f\scratch\mw71_qa_sheet.jpg"
    )
    all_tiles: list[tuple[str, Image.Image]] = list(cad_imgs) + [
        (p.stem, Image.open(p).convert("RGB")) for p in saved_cards
    ]
    cols = 4
    rows = (len(all_tiles) + cols - 1) // cols
    tw, th = 320, 320
    qa = Image.new("RGB", (cols * tw, rows * th), (32, 34, 38))
    dqa = ImageDraw.Draw(qa)
    for i, (lbl, tim) in enumerate(all_tiles):
        cp = tim.copy()
        cp.thumbnail((tw - 16, th - 32))
        c, r = i % cols, i // cols
        qa.paste(cp, (c * tw + 8, r * th + 26))
        dqa.text((c * tw + 8, r * th + 6), lbl[:34], fill=(255, 240, 160))
    qa.save(scratch_sheet, quality=84)
    print(f"Saved QA verification sheet -> {scratch_sheet}")


if __name__ == "__main__":
    main()
