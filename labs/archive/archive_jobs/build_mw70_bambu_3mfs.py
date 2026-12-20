#!/usr/bin/env python3
"""
Builds official Bambu Lab P2S (`256x256 mm`) `.3mf` print profiles for `MW_70`:
  1. `MW70_Complete_Suite_All_2_Plates.3mf` — ONE multi-plate `.3mf` containing BOTH Plate 1
     (8 cradles: Crowns #01-#03, 2x #04 Low Saddles, #08 Wedge, #10 Helmet Pedestal, #11 Blade Stand)
     AND Plate 2 (5 cradles: #12 180mm Turntable Lock-Rail + 2 Sliding Jaws, #05 Medium Saddle,
     #06 Tall Hero Riser, #07 Heavy Hammer Block, #09 30deg Mask/Plaque Easel) as individual
     selectable objects (`0.20mm`, `3` walls, `15%` Gyroid, `0` supports, Matte Black PLA)!
  2. `MW70_Plate1_Ornaments_Spheres_And_Small_Props.3mf` — Standalone Plate 1 `.3mf`.
  3. `MW70_Plate2_Weapons_Easel_And_Turntable_Rail.3mf` — Standalone Plate 2 `.3mf`.

Verified end-to-end by round-tripping through `bambu-studio.exe --export-3mf`.
"""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import trimesh
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR.parent))
from path_config import find_drive_root  # noqa: E402

BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
DRIVE_ROOT = find_drive_root()
MW70_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite"
STL_DIR = MW70_DIR / "05_Final_STL_Under500k"
OUT_3MF_DIR = MW70_DIR / "06_Bambu_3MF_Profile"
REF_P2S_3MF = (
    DRIVE_ROOT
    / "04_MakerWorld_Models"
    / "MW_69_Parametric_Filigree_Snowflake_Generator"
    / "06_Bambu_3MF_Profile"
    / "Snowflake_Ornaments_6Pack_85mm_Bambu_P2S.3mf"
)


PLATE1_LAYOUT: list[tuple[Path, str, float, float]] = [
    (STL_DIR / "03_Ornament_And_Bowl_Crown_Large_68mm.stl", "03_Crown_Large_68mm", 70.0, 192.0),
    (STL_DIR / "02_Ornament_And_Sphere_Crown_Medium_44mm.stl", "02_Crown_Medium_44mm", 190.0, 200.0),
    (STL_DIR / "04_Stealth_V_Saddle_Low_18mm_Shafts.stl", "04a_Low_V_Saddle_18mm", 48.0, 114.0),
    (STL_DIR / "04_Stealth_V_Saddle_Low_18mm_Shafts.stl", "04b_Low_V_Saddle_18mm", 112.0, 114.0),
    (STL_DIR / "11_Flat_Ornament_And_Blade_Slotted_Stand_2_3_4mm.stl", "11_Slotted_Blade_Stand", 196.0, 134.0),
    (STL_DIR / "08_Angled_Hero_Wedge_15deg_Medallions_And_Props.stl", "08_Angled_Wedge_15deg", 54.0, 52.0),
    (STL_DIR / "01_Ornament_And_Sphere_Crown_Small_28mm.stl", "01_Crown_Small_28mm", 124.0, 52.0),
    (STL_DIR / "10_Helmet_And_Mask_Tri_Post_Pedestal_88mm.stl", "10_Helmet_Tri_Pedestal_88mm", 202.0, 58.0),
]

PLATE2_LAYOUT: list[tuple[Path, str, float, float]] = [
    (STL_DIR / "12_Turntable_Lock_Rail_180mm_With_2x_Sliding_Jaws.stl", "12_Turntable_Lock_Rail_180mm_And_Jaws", 62.0, 154.0),
    (STL_DIR / "05_Warhammer_Saddle_Medium_28mm_Shafts.stl", "05_Warhammer_Saddle_Medium_28mm", 76.0, 34.0),
    (STL_DIR / "06_Warhammer_Hero_Riser_Tall_48mm_Shafts.stl", "06_Warhammer_Hero_Riser_Tall_48mm", 184.0, 212.0),
    (STL_DIR / "07_Heavy_Head_Wide_Cradle_62mm_Warhammer_Block.stl", "07_Heavy_Head_Wide_Cradle_62mm", 184.0, 138.0),
    (STL_DIR / "09_Angled_Easel_Stand_30deg_Plaques_And_Masks.stl", "09_Angled_Easel_Stand_30deg", 184.0, 56.0),
]


def verify_plate_layout(layout: list[tuple[Path, str, float, float]], label: str) -> None:
    boxes = []
    for stl_path, clean_lbl, tx, ty in layout:
        assert stl_path.exists(), f"Missing STL: {stl_path}"
        m = trimesh.load(stl_path, force="mesh")
        bmin, bmax = m.bounds
        w = float(bmax[0] - bmin[0])
        h = float(bmax[1] - bmin[1])
        x0, x1 = tx - w / 2.0, tx + w / 2.0
        y0, y1 = ty - h / 2.0, ty + h / 2.0
        assert x0 >= 8.0 and x1 <= 248.0, f"[{label}] {clean_lbl} X=[{x0:.1f},{x1:.1f}] out of 256mm bounds!"
        assert y0 >= 10.0 and y1 <= 248.0, f"[{label}] {clean_lbl} Y=[{y0:.1f},{y1:.1f}] out of 256mm bounds!"
        assert not (x0 < 20.0 and y0 < 28.0), f"[{label}] {clean_lbl} hits front-left keep-out!"
        boxes.append((clean_lbl, x0, y0, x1, y1))

    min_gap = 999.0
    min_pair = ("", "")
    for i in range(len(boxes)):
        na, ax0, ay0, ax1, ay1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            nb, bx0, by0, bx1, by1 = boxes[j]
            ox = min(ax1, bx1) - max(ax0, bx0)
            oy = min(ay1, by1) - max(ay0, by0)
            if ox > 0 and oy > 0:
                raise RuntimeError(f"[{label}] COLLISION between {na} and {nb} ({ox:.1f}x{oy:.1f}mm)!")
            gx = max(0.0, max(ax0 - bx1, bx0 - ax1))
            gy = max(0.0, max(ay0 - by1, by0 - ay1))
            g = (gx**2 + gy**2) ** 0.5
            if g < min_gap:
                min_gap = g
                min_pair = (na, nb)
    print(f"[LAYOUT OK] {label}: {len(boxes)} items, min gap = {min_gap:.1f} mm ({min_pair[0]} <-> {min_pair[1]})")


def render_2d_plate_thumb(layout: list[tuple[Path, str, float, float]], sz: int = 512) -> bytes:
    im = Image.new("RGBA", (sz, sz), (28, 31, 36, 255))
    draw = ImageDraw.Draw(im)
    scale = (sz - 24) / 256.0
    pad = 12.0
    draw.rectangle([pad, pad, sz - pad, sz - pad], outline=(90, 98, 112, 255), width=2)
    for stl_path, _, tx, ty in layout:
        m = trimesh.load(stl_path, force="mesh")
        w = float(m.bounds[1][0] - m.bounds[0][0])
        h = float(m.bounds[1][1] - m.bounds[0][1])
        x0 = pad + (tx - w / 2.0) * scale
        x1 = pad + (tx + w / 2.0) * scale
        y0 = sz - (pad + (ty + h / 2.0) * scale)
        y1 = sz - (pad + (ty - h / 2.0) * scale)
        draw.rounded_rectangle([x0, y0, x1, y1], radius=4, fill=(58, 64, 74, 255), outline=(20, 202, 118, 220), width=2)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def build_multiplate_p2s_3mf(
    plates_spec: list[tuple[str, list[tuple[Path, str, float, float]]]],
    out_3mf: Path,
    title: str,
) -> None:
    for p_name, p_layout in plates_spec:
        verify_plate_layout(p_layout, p_name)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        indexed_stls: list[Path] = []
        # key -> (plate_idx_1based, tx, ty, clean_label)
        idx_target: dict[str, tuple[int, float, float, str]] = {}

        seq = 0
        for p_idx, (_, p_layout) in enumerate(plates_spec, start=1):
            for stl_path, clean_lbl, tx, ty in p_layout:
                key_name = f"item_{seq:02d}_{stl_path.name}"
                cp_path = tmp / key_name
                cp_path.write_bytes(stl_path.read_bytes())
                indexed_stls.append(cp_path)
                idx_target[key_name] = (p_idx, tx, ty, clean_lbl)
                idx_target[cp_path.stem] = (p_idx, tx, ty, clean_lbl)
                seq += 1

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
        p2s_cfg["layer_height"] = "0.2"
        p2s_cfg["initial_layer_print_height"] = "0.2"
        p2s_cfg["wall_loops"] = "3"
        p2s_cfg["wall_generator"] = "arachne"
        p2s_cfg["detect_thin_wall"] = "1"
        p2s_cfg["brim_type"] = "no_brim"
        p2s_cfg["enable_support"] = "0"
        p2s_cfg["enable_prime_tower"] = "0"
        p2s_cfg["sparse_infill_density"] = "15%"
        p2s_cfg["sparse_infill_pattern"] = "gyroid"
        p2s_cfg["filament_settings_id"] = ["Bambu PLA Matte @BBL P2S"]
        p2s_cfg["filament_colour"] = ["#1A1D22"]
        p2s_cfg["filament_type"] = ["PLA"]

        ET.register_namespace("", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
        ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
        ET.register_namespace("p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

        with zipfile.ZipFile(raw_3mf, "r") as zin:
            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))
            oid_to_target: dict[str, tuple[int, float, float]] = {}

            for obj_el in ms_root.findall("object"):
                oid = obj_el.attrib["id"]
                raw_nm = ""
                for md in obj_el.findall("metadata"):
                    if md.attrib.get("key") == "name":
                        raw_nm = md.attrib["value"]
                        p_idx, tx, ty, clean_label = idx_target[raw_nm]
                        md.set("value", clean_label)
                        oid_to_target[oid] = (p_idx, tx, ty)
                        break
                part_el = obj_el.find("part")
                if part_el is not None and raw_nm in idx_target:
                    _, _, _, clean_label = idx_target[raw_nm]
                    for pmd in part_el.findall("metadata"):
                        if pmd.attrib.get("key") in ("name", "source_file"):
                            pmd.set("value", f"{clean_label}.stl")

            # Collect all model_instance nodes by object_id
            inst_by_oid: dict[str, ET.Element] = {}
            for pl in list(ms_root.findall("plate")):
                for inst in list(pl.findall("model_instance")):
                    for imd in inst.findall("metadata"):
                        if imd.attrib.get("key") == "object_id":
                            inst_by_oid[imd.attrib["value"]] = inst
                            break
                ms_root.remove(pl)

            # Insert clean `<plate>` elements right before `<assemble>`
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
                    m_el = ET.SubElement(pl_el, "metadata")
                    m_el.set("key", mk)
                    m_el.set("value", mv)

                for oid, (t_pidx, _, _) in oid_to_target.items():
                    if t_pidx == p_idx and oid in inst_by_oid:
                        pl_el.append(inst_by_oid[oid])
                ms_root.insert(asm_idx + p_idx - 1, pl_el)

            # Update `<assemble_item>` coordinates (plate-local X, Y)
            if asm_el is not None:
                for ai in asm_el.findall("assemble_item"):
                    oid = ai.attrib.get("object_id", "")
                    if oid in oid_to_target and "instance_id" in ai.attrib:
                        _, tx, ty = oid_to_target[oid]
                        tf = ai.attrib.get("transform", "1 0 0 0 1 0 0 0 1 0 0 0").split()
                        if len(tf) == 12:
                            tf[9] = f"{tx:.5f}"
                            tf[10] = f"{ty:.5f}"
                            ai.set("transform", " ".join(tf))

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

            for item in root.findall("m:build/m:item", ns):
                oid = item.attrib["objectid"]
                p_idx, tx, ty = oid_to_target[oid]
                cx, cy = comp_offsets[oid]
                # Bambu Studio world X stride per plate is 311.55 mm (256mm bed + 55.55mm gutter)
                wx = tx + (p_idx - 1) * 311.55
                tf = [float(x) for x in item.attrib["transform"].split()]
                tz = tf[11] if len(tf) == 12 else 0.0
                item.set("transform", f"1 0 0 0 1 0 0 0 1 {wx - cx:.5f} {ty - cy:.5f} {tz:.5f}")
                item.set("printable", "1")

            updated_model_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)

            staged_3mf = tmp / "staged.3mf"
            fil_seq = {
                f"plate_{i}": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}
                for i in range(1, len(plates_spec) + 1)
            }
            with zipfile.ZipFile(staged_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                zout.writestr("3D/3dmodel.model", updated_model_xml)
                zout.writestr("Metadata/model_settings.config", updated_ms_xml)
                zout.writestr("Metadata/project_settings.config", json.dumps(p2s_cfg, indent=4).encode("utf-8"))
                zout.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq).encode("utf-8"))
                slice_cfg = (
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    "<config>\n  <header>\n"
                    '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
                    '    <header_item key="X-BBL-Client-Version" value="02.08.02.61"/>\n'
                    "  </header>\n</config>\n"
                )
                zout.writestr("Metadata/slice_info.config", slice_cfg.encode("utf-8"))

                for p_idx, (_, p_layout) in enumerate(plates_spec, start=1):
                    p512 = render_2d_plate_thumb(p_layout, 512)
                    p128 = render_2d_plate_thumb(p_layout, 128)
                    zout.writestr(f"Metadata/plate_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/plate_no_light_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/top_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/pick_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/plate_{p_idx}_small.png", p128)

                skip_prefixes = (
                    "Metadata/plate_",
                    "Metadata/plate_no_light_",
                    "Metadata/top_",
                    "Metadata/pick_",
                )
                for info in zin.infolist():
                    fn = info.filename
                    if fn in (
                        "3D/3dmodel.model",
                        "Metadata/model_settings.config",
                        "Metadata/project_settings.config",
                        "Metadata/slice_info.config",
                        "Metadata/filament_sequence.json",
                    ) or fn.startswith(skip_prefixes):
                        continue
                    zout.writestr(fn, zin.read(fn))

        # Final round-trip verification through Bambu Studio CLI!
        verified_3mf = tmp / "verified.3mf"
        res = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(verified_3mf), str(staged_3mf)],
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0 and verified_3mf.exists(), f"Bambu CLI verify failed: {res.returncode} {res.stderr}"

        with zipfile.ZipFile(verified_3mf, "r") as zv:
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            v_plates = v_ms.findall("plate")
            print(f"[CLI VERIFIED] {out_3mf.name}: {len(v_plates)} plate(s), {[len(pl.findall('model_instance')) for pl in v_plates]} items/plate")

        OUT_3MF_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(staged_3mf, out_3mf)
        print(f"[SAVED] {out_3mf} ({round(out_3mf.stat().st_size / 1024, 1)} KB)")


def main() -> None:
    build_multiplate_p2s_3mf(
        [
            ("Plate 1 - Ornaments, Spheres & Masks", PLATE1_LAYOUT),
            ("Plate 2 - Weapons, Easel & Turntable Rail", PLATE2_LAYOUT),
        ],
        OUT_3MF_DIR / "MW70_Complete_Suite_All_2_Plates.3mf",
        "MW_70 Complete 12-Piece Studio Prop & Ornament Cradle Suite (2 Plates)",
    )
    build_multiplate_p2s_3mf(
        [("Plate 1 - Ornaments, Spheres & Masks", PLATE1_LAYOUT)],
        OUT_3MF_DIR / "MW70_Plate1_Ornaments_Spheres_And_Small_Props.3mf",
        "MW_70 Plate 1 - Ornaments, Spheres, Masks & Small Props",
    )
    build_multiplate_p2s_3mf(
        [("Plate 2 - Weapons, Easel & Turntable Rail", PLATE2_LAYOUT)],
        OUT_3MF_DIR / "MW70_Plate2_Weapons_Easel_And_Turntable_Rail.3mf",
        "MW_70 Plate 2 - Weapons, Warhammers, Easel & 180mm Turntable Lock-Rail",
    )


if __name__ == "__main__":
    main()
