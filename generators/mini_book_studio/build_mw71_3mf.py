#!/usr/bin/env python3
"""
Builds two official Bambu Lab P2S `.3mf` build plates in `MW_71/06_Bambu_3MF_Profile/`:
  1. `MW_71_Complete_34_Model_Suite_P2S.3mf` — ALL 34 unique `.stl` models across MW_71
     (Original Hardcover Books, New 1x0.65x0.2in Smooth Sticker-Wrap Books with Slim Loops,
      2 Arched Bookshelves, and all 18 Focal/Spacer/Stopper Beads) on ONE 256x256mm plate!
  2. `MW_71_StickerWrap_Books_12Pack_P2S.3mf` — Dedicated ready-to-print 12-book batch plate
     of the 1.00" x 0.65" x 0.20" Smooth Sticker-Wrap Books (4 Slim Top-Loop Keychains +
     4 Slim Spine-Loop Keychains + 4 Plain Mini Books)!
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
import trimesh
from PIL import Image, ImageDraw

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))
import path_config

BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
DRIVE_ROOT = path_config.find_drive_root()
MW71_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite"
STL_DIR = MW71_DIR / "05_Final_STL_Under500k"
BEAD_STL_DIR = STL_DIR / "Focal_And_Spacer_Beads"
PROFILE_DIR = MW71_DIR / "06_Bambu_3MF_Profile"

REF_P2S_3MF = (
    DRIVE_ROOT
    / "04_MakerWorld_Models"
    / "MW_59_Gators_Emblem_Pendant"
    / "06_Bambu_3MF_Profile"
    / "Gators_Emblem_Pendant_Profile.3mf"
)


# Master 39-Model Single-Plate Layout on 256x256mm P2S Bed
MASTER_39_LAYOUT: list[tuple[Path, float, float]] = [
    # --- ZONE A (Back-Left): Two 3-Tier Arched Mini Bookshelves ---
    (STL_DIR / "13_Arched_3Tier_Mini_Bookshelf_With_Bow.stl", 50.0, 161.0),
    (STL_DIR / "14_Arched_3Tier_Mini_Bookshelf_CleanArch.stl", 137.5, 161.0),
    # --- ZONE B (Right 3-Column Book Strip, X=193..241): All 19 Unique Book Models! ---
    (STL_DIR / "01_Book_Keychain_TopBail.stl", 193.0, 224.0),
    (STL_DIR / "02_Book_Keychain_SpineBail.stl", 216.5, 224.0),
    (STL_DIR / "18_Classic_Book_Keychain_SlimTopLoop_32x20x8mm.stl", 239.5, 224.0),
    (STL_DIR / "20_Classic_Book_Keychain_CenterPageLoop_32x20x8mm.stl", 193.0, 183.0),
    (STL_DIR / "03_Plain_Mini_Book_ShelfSize.stl", 216.5, 183.0),
    (STL_DIR / "09_Modular_Pages_Insert_3.5mm.stl", 239.5, 183.0),
    (STL_DIR / "05_Modular_Cover_3.5mm_Plain.stl", 193.0, 157.0),
    (STL_DIR / "06_Modular_Cover_3.5mm_Romance.stl", 216.5, 157.0),
    (STL_DIR / "07_Modular_Cover_3.5mm_Fantasy.stl", 239.5, 157.0),
    (STL_DIR / "08_Modular_Cover_3.5mm_Dark.stl", 193.0, 143.0),
    (STL_DIR / "15_StickerWrap_Mini_Book_Plain_1x0.65x0.2in.stl", 216.5, 136.0),
    (STL_DIR / "19_StickerWrap_Book_Keychain_CenterPageLoop_1x0.65x0.2in.stl", 239.5, 136.0),
    (STL_DIR / "10_Book_Stack_3Pile_BeadRod_3.5mm.stl", 201.0, 99.0),
    (STL_DIR / "11_Book_Stack_2Pile_Ornament_Loop.stl", 234.0, 99.0),
    (STL_DIR / "16_StickerWrap_Book_Keychain_SlimTopLoop_1x0.65x0.2in.stl", 201.0, 60.0),
    (STL_DIR / "17_StickerWrap_Book_Keychain_SlimSpineLoop_1x0.65x0.2in.stl", 234.0, 60.0),
    (STL_DIR / "21_StickerWrap_Book_Keychain_SlimTopLoop_Paged_1x0.65x0.2in.stl", 193.0, 27.0),
    (STL_DIR / "22_StickerWrap_Mini_Book_Plain_Paged_1x0.65x0.2in.stl", 216.0, 27.0),
    (STL_DIR / "23_StickerWrap_Book_Keychain_CenterPageLoop_Paged_1x0.65x0.2in.stl", 239.0, 27.0),
    # --- ZONE C (Front-Left Rows): All 18 Focal, Cube, Finial & Spacer Beads ---
    (BEAD_STL_DIR / "01_Focal_House_With_Chimney_3.5mm.stl", 20.0, 68.0),
    (BEAD_STL_DIR / "02_Focal_House_Cottage_NoChimney_3.5mm.stl", 45.5, 68.0),
    (BEAD_STL_DIR / "03_Focal_Star_Recessed_3.5mm.stl", 72.5, 68.0),
    (BEAD_STL_DIR / "04_Focal_Star_OpenCutout_3.5mm.stl", 100.0, 68.0),
    (BEAD_STL_DIR / "08_Focal_Heart_Vertical_3.5mm.stl", 125.5, 68.0),
    (BEAD_STL_DIR / "09_Focal_Heart_JauntyTilt_3.5mm.stl", 150.0, 68.0),
    (BEAD_STL_DIR / "11_Focal_Paw_Print_3.5mm.stl", 174.0, 68.0),
    (BEAD_STL_DIR / "05_Focal_Smiley_Coin_3.5mm.stl", 24.0, 41.0),
    (BEAD_STL_DIR / "10_Focal_Boho_Rainbow_3.5mm.stl", 48.0, 41.0),
    (BEAD_STL_DIR / "12_Focal_Crescent_Moon_3.5mm.stl", 72.5, 41.0),
    (BEAD_STL_DIR / "06_Focal_Rounded_Cube_Plain_3.5mm.stl", 95.0, 41.0),
    (BEAD_STL_DIR / "07_Focal_Rounded_Cube_Letter_R_3.5mm.stl", 114.0, 41.0),
    (STL_DIR / "12_Stopper_Finial_Bead_3.5mm.stl", 132.0, 41.0),
    (BEAD_STL_DIR / "13_Spacer_Round_Smooth_3.5mm.stl", 151.0, 41.0),
    (BEAD_STL_DIR / "14_Spacer_Vertical_Fluted_3.5mm.stl", 171.0, 41.0),
    (BEAD_STL_DIR / "15_Spacer_Spiral_Swirl_3.5mm.stl", 126.0, 20.0),
    (BEAD_STL_DIR / "16_Spacer_Daisy_Gear_3.5mm.stl", 148.0, 20.0),
    (BEAD_STL_DIR / "17_Spacer_Smooth_Rondelle_3.5mm.stl", 170.0, 20.0),
]


# Dedicated 12-Pack of SlimTopLoop WITH CRISP PAGES (#21 + #22, 0 supports needed!)
SLIMTOP_PAGED_12PACK_LAYOUT: list[tuple[Path, float, float]] = [
    *[
        (STL_DIR / "21_StickerWrap_Book_Keychain_SlimTopLoop_Paged_1x0.65x0.2in.stl", 65.5 + c * 25.0, 148.0)
        for c in range(6)
    ],
    *[
        (STL_DIR / "22_StickerWrap_Mini_Book_Plain_Paged_1x0.65x0.2in.stl", 65.5 + c * 25.0, 108.0)
        for c in range(6)
    ],
]


def verify_plate_layout(layout: list[tuple[Path, float, float]], label: str) -> None:
    boxes = []
    for stl_path, tx, ty in layout:
        assert stl_path.exists(), f"Missing STL: {stl_path}"
        m = trimesh.load(stl_path, force="mesh")
        bmin, bmax = m.bounds
        w = float(bmax[0] - bmin[0])
        h = float(bmax[1] - bmin[1])
        x0, x1 = tx - w / 2.0, tx + w / 2.0
        y0, y1 = ty - h / 2.0, ty + h / 2.0
        assert x0 >= 7.0 and x1 <= 250.0, f"[{label}] {stl_path.name} X=[{x0:.1f},{x1:.1f}] out of 256mm bounds!"
        assert y0 >= 12.0 and y1 <= 246.0, f"[{label}] {stl_path.name} Y=[{y0:.1f},{y1:.1f}] out of 256mm bounds!"
        assert not (x0 < 20.0 and y0 < 28.0), f"[{label}] {stl_path.name} hits front-left keep-out!"
        boxes.append((stl_path.name, x0, y0, x1, y1))

    min_gap = 999.0
    min_pair = ("", "")
    for i in range(len(boxes)):
        na, ax0, ay0, ax1, ay1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            nb, bx0, by0, bx1, by1 = boxes[j]
            ox = min(ax1, bx1) - max(ax0, bx0)
            oy = min(ay1, by1) - max(ay0, by0)
            if ox > 0 and oy > 0:
                raise RuntimeError(f"[{label}] COLLISION between {na} and {nb} (overlap {ox:.2f}x{oy:.2f}mm)!")
            gx = max(0.0, max(ax0 - bx1, bx0 - ax1))
            gy = max(0.0, max(ay0 - by1, by0 - ay1))
            g = (gx**2 + gy**2) ** 0.5
            if g < min_gap:
                min_gap = g
                min_pair = (na, nb)
    print(f"[LAYOUT OK] {label}: {len(boxes)} items, min pairwise gap = {min_gap:.2f} mm ({min_pair[0]} <-> {min_pair[1]})")


def render_2d_plate_thumb(layout: list[tuple[Path, float, float]], sz: int = 512) -> bytes:
    im = Image.new("RGBA", (sz, sz), (40, 43, 48, 255))
    draw = ImageDraw.Draw(im)
    scale = (sz - 24) / 256.0
    pad = 12.0
    draw.rectangle([pad, pad, sz - pad, sz - pad], outline=(110, 118, 130, 255), width=2)
    for stl_path, tx, ty in layout:
        m = trimesh.load(stl_path, force="mesh")
        w = float(m.bounds[1][0] - m.bounds[0][0])
        h = float(m.bounds[1][1] - m.bounds[0][1])
        x0 = pad + (tx - w / 2.0) * scale
        x1 = pad + (tx + w / 2.0) * scale
        y0 = sz - (pad + (ty + h / 2.0) * scale)
        y1 = sz - (pad + (ty - h / 2.0) * scale)
        col = (232, 178, 186, 255) if "StickerWrap" in stl_path.name else (238, 232, 220, 255)
        draw.rectangle([x0, y0, x1, y1], fill=col, outline=(60, 65, 75, 255), width=1)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def build_single_plate_p2s_3mf(
    layout: list[tuple[Path, float, float]],
    out_3mf: Path,
    title: str,
    enable_center_loop_support: bool = False,
    layer_h: str = "0.16",
) -> None:
    verify_plate_layout(layout, out_3mf.name)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        # Copy each item with a unique temp filename `item_00_...stl` so even repeated STLs (like 12-pack)
        # map 1-to-1 deterministically by exact filename!
        indexed_stls: list[Path] = []
        idx_target: dict[str, tuple[float, float, str]] = {}
        for idx, (stl_path, tx, ty) in enumerate(layout):
            key_name = f"item_{idx:02d}_{stl_path.name}"
            cp_path = tmp / key_name
            cp_path.write_bytes(stl_path.read_bytes())
            indexed_stls.append(cp_path)
            idx_target[key_name] = (tx, ty, stl_path.stem)
            idx_target[cp_path.stem] = (tx, ty, stl_path.stem)

        raw_3mf = tmp / "raw.3mf"
        subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(raw_3mf), *[str(p) for p in indexed_stls]],
            check=True,
            capture_output=True,
            text=True,
        )

        with zipfile.ZipFile(REF_P2S_3MF, "r") as zref:
            p2s_cfg = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))

        p2s_cfg["printer_model"] = "Bambu Lab P2S"
        p2s_cfg["printer_settings_id"] = "Bambu Lab P2S 0.4 nozzle"
        p2s_cfg["print_settings_id"] = "0.20mm Standard @BBL P2S"
        p2s_cfg["curr_bed_type"] = "Textured PEI Plate"
        p2s_cfg["printable_area"] = ["0x0", "256x0", "256x256", "0x256"]
        p2s_cfg["printable_height"] = "256"
        p2s_cfg["layer_height"] = layer_h
        p2s_cfg["initial_layer_print_height"] = "0.2"
        p2s_cfg["wall_loops"] = "4"
        p2s_cfg["wall_generator"] = "arachne"
        p2s_cfg["detect_thin_wall"] = "1"
        p2s_cfg["brim_type"] = "no_brim"
        p2s_cfg["enable_support"] = "1" if enable_center_loop_support else "0"
        p2s_cfg["support_type"] = "normal(auto)"
        p2s_cfg["support_on_build_plate_only"] = "1"
        p2s_cfg["support_top_z_distance"] = "0.2"
        p2s_cfg["enable_prime_tower"] = "0"
        p2s_cfg["sparse_infill_density"] = "15%"
        p2s_cfg["sparse_infill_pattern"] = "gyroid"
        p2s_cfg["filament_settings_id"] = ["Bambu PLA Matte @BBL P2S"]
        p2s_cfg["filament_colour"] = ["#F4EEE1"]
        p2s_cfg["filament_type"] = ["PLA"]

        ET.register_namespace("", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
        ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
        ET.register_namespace("p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

        with zipfile.ZipFile(raw_3mf, "r") as zin:
            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))
            oid_to_target: dict[str, tuple[float, float]] = {}
            for obj_el in ms_root.findall("object"):
                oid = obj_el.attrib["id"]
                raw_nm = ""
                for md in obj_el.findall("metadata"):
                    if md.attrib.get("key") == "name":
                        raw_nm = md.attrib["value"]
                        tx, ty, clean_label = idx_target[raw_nm]
                        md.set("value", clean_label)
                        oid_to_target[oid] = (tx, ty)
                        break
                part_el = obj_el.find("part")
                if part_el is not None and raw_nm in idx_target:
                    _, _, clean_label = idx_target[raw_nm]
                    for pmd in part_el.findall("metadata"):
                        if pmd.attrib.get("key") in ("name", "source_file"):
                            pmd.set("value", f"{clean_label}.stl")

            plates = ms_root.findall("plate")
            all_insts = []
            for pl in plates:
                for inst in list(pl.findall("model_instance")):
                    all_insts.append(inst)
                    pl.remove(inst)
            for inst in all_insts:
                plates[0].append(inst)
            for extra in plates[1:]:
                ms_root.remove(extra)
            updated_ms_xml = ET.tostring(ms_root, encoding="utf-8", xml_declaration=True)

            root = ET.fromstring(zin.read("3D/3dmodel.model").decode("utf-8"))
            for meta in root.findall("m:metadata", ns):
                if meta.attrib.get("name") == "Title":
                    meta.text = title
                elif meta.attrib.get("name") == "Designer":
                    meta.text = "@CosplayDad3D"

            comp_offsets: dict[str, tuple[float, float]] = {}
            res_el = root.find("m:resources", ns)
            for obj_el in res_el.findall("m:object", ns):
                oid = obj_el.attrib["id"]
                comp = obj_el.find("m:components/m:component", ns)
                if comp is not None and "transform" in comp.attrib:
                    tf = [float(x) for x in comp.attrib["transform"].split()]
                    comp_offsets[oid] = (tf[9], tf[10])
                else:
                    comp_offsets[oid] = (0.0, 0.0)

            items = root.findall("m:build/m:item", ns)
            assert len(items) == len(layout)
            for item in items:
                oid = item.attrib["objectid"]
                tx, ty = oid_to_target[oid]
                cx, cy = comp_offsets[oid]
                item.set("transform", f"1 0 0 0 1 0 0 0 1 {tx - cx:.5f} {ty - cy:.5f} 0")
                item.set("printable", "1")

            updated_model_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)

            p512 = render_2d_plate_thumb(layout, 512)
            p128 = render_2d_plate_thumb(layout, 128)

            if out_3mf.exists():
                out_3mf.unlink()
            with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                zout.writestr("3D/3dmodel.model", updated_model_xml)
                zout.writestr("Metadata/model_settings.config", updated_ms_xml)
                zout.writestr("Metadata/project_settings.config", json.dumps(p2s_cfg, indent=4).encode("utf-8"))
                slice_cfg = (
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    "<config>\n  <header>\n"
                    '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
                    '    <header_item key="X-BBL-Client-Version" value="02.08.02.61"/>\n'
                    "  </header>\n</config>\n"
                )
                zout.writestr("Metadata/slice_info.config", slice_cfg.encode("utf-8"))
                zout.writestr("Metadata/plate_1.png", p512)
                zout.writestr("Metadata/plate_no_light_1.png", p512)
                zout.writestr("Metadata/top_1.png", p512)
                zout.writestr("Metadata/plate_1_small.png", p128)

                for info in zin.infolist():
                    fn = info.filename
                    if fn in (
                        "3D/3dmodel.model",
                        "Metadata/model_settings.config",
                        "Metadata/project_settings.config",
                        "Metadata/slice_info.config",
                        "Metadata/filament_sequence.json",
                        "Metadata/plate_1.png",
                        "Metadata/plate_no_light_1.png",
                        "Metadata/top_1.png",
                        "Metadata/plate_1_small.png",
                    ) or any(fn.endswith(f"_{k}.png") for k in ("2", "3", "4")):
                        continue
                    zout.writestr(fn, zin.read(fn))

    print(f"[SUCCESS] Built {out_3mf.name} ({out_3mf.stat().st_size // 1024} KB)")


def main() -> None:
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    for old_f in (
        "MW_71_Complete_30_Model_Suite_P2S.3mf",
        "MW_71_Complete_34_Model_Suite_P2S.3mf",
        "MW_71_Complete_36_Model_Suite_P2S.3mf",
    ):
        p_old = PROFILE_DIR / old_f
        if p_old.exists():
            p_old.unlink()

    build_single_plate_p2s_3mf(
        MASTER_39_LAYOUT,
        PROFILE_DIR / "MW_71_Complete_39_Model_Suite_P2S.3mf",
        "MW_71 Complete 39-Model Mini Book, Sticker Book, Bookshelf & Bead Suite",
        enable_center_loop_support=True,
        layer_h="0.16",
    )
    build_single_plate_p2s_3mf(
        SLIMTOP_PAGED_12PACK_LAYOUT,
        PROFILE_DIR / "MW_71_StickerWrap_SlimTopLoop_Paged_12Pack_P2S.3mf",
        "MW_71 Smooth Sticker-Wrap Paged Books 12-Pack (6 SlimTopLoop Paged + 6 Plain Paged)",
        enable_center_loop_support=False,
        layer_h="0.16",
    )


if __name__ == "__main__":
    main()
