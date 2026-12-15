#!/usr/bin/env python3
"""
Builds and CLI-verifies Native Bambu Studio `.3mf` Profiles for:
  1. `MW_01_EmberCore_Mage_Filigree_Bracer` -> 4-Plate P2S/X1C/P1S/A1 `.3mf`:
       - Plate 1: StrapSlots Armor Shell (215mm tall, 0.16mm HQ, 3 walls, 15% Gyroid, 8mm brim, Tree Supports)
       - Plate 2: LED_2 Optical Diffuser (0.8mm curved shell seated at Z=0, 4 walls, 0% infill, 6mm brim)
       - Plate 3: LED_3A (Sleeve Wire) + LED_3B (Onboard Battery) Backplates seated side-by-side at Z=0
       - Plate 4: Clean Smooth-Rim Armor Shell (optional glue/EVA-liner edition)
  2. `MW_92_Standing_Highland_Cow_And_Wooden_Fence` -> 2-Plate A1 Mini No-AMS `.3mf` (180x180mm):
       - Plate 1: Part1_Standing_Highland_Cow (141.0x81.9x103.9mm)
       - Plate 2: Part2_Split_Rail_Wooden_Fence_Pasture_Base (175.5x87.6x62.4mm)
  3. Round-trip CLI-verifies existing `.3mf` files in `MW_87`, `MW_88`, and `MW_92`.

Strictly READ-ONLY on all `05_Final_STL_Under500k/*.stl` files!
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_mw63_bambu_3mf_and_guide import BAMBU_BIN, BBL_PROFILES, render_2d_plate_thumb  # noqa: E402
from path_config import find_drive_root  # noqa: E402

DRIVE_ROOT = find_drive_root()
MW_DIR = DRIVE_ROOT / "04_MakerWorld_Models"

MW01_DIR = MW_DIR / "MW_01_EmberCore_Mage_Filigree_Bracer"
MW01_OUT_3MF = MW01_DIR / "06_Bambu_3MF_Profile" / "EmberCore_Mage_Filigree_Bracer_4Plate_P2S.3mf"

MW92_DIR = MW_DIR / "MW_92_Standing_Highland_Cow_And_Wooden_Fence"
MW92_OUT_A1M = MW92_DIR / "06_Bambu_3MF_Profile" / "Standing_Highland_Cow_And_Wooden_Fence_2Plate_A1Mini.3mf"


def build_multiplate_3mf(
    *,
    out_path: Path,
    plates_spec: list[tuple[str, list[tuple[Path, str, float, float, dict[str, str]]]]],
    bed_w: float,
    bed_h: float,
    bed_z: float,
    plate_stride_x: float,
    machine_json: Path,
    process_json: Path,
    filament_json: Path,
    title_str: str,
    filament_hex: str = "#5A606A",
    default_brim: str = "6",
    default_infill: str = "15%",
) -> dict:
    assert BAMBU_BIN.exists(), f"Missing Bambu Studio CLI: {BAMBU_BIN}"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    expected_counts = [len(p[1]) for p in plates_spec]
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        indexed_stls: list[Path] = []
        idx_target: dict[str, tuple[int, float, float, str, dict[str, str]]] = {}
        thumb_plates_spec: list[tuple[str, list[tuple[Path, str, float, float, dict[str, str]]]]] = []
        seq = 0

        for p_idx, (p_title, p_layout) in enumerate(plates_spec, start=1):
            t_layout = []
            for stl_path, clean_lbl, tx, ty, ov in p_layout:
                m = trimesh.load(stl_path, force="mesh")
                bmin, bmax = m.bounds
                w, h, hz = float(bmax[0] - bmin[0]), float(bmax[1] - bmin[1]), float(bmax[2] - bmin[2])
                assert tx - w / 2 >= 2.0 and tx + w / 2 <= bed_w - 2.0, f"{clean_lbl} X overflow on {bed_w}mm bed: w={w:.1f}, tx={tx:.1f}"
                assert ty - h / 2 >= 2.0 and ty + h / 2 <= bed_h - 2.0, f"{clean_lbl} Y overflow on {bed_h}mm bed: h={h:.1f}, ty={ty:.1f}"
                assert hz <= bed_z - 3.0, f"{clean_lbl} Z overflow on {bed_z}mm bed: z={hz:.1f}"

                # Drop mesh cleanly onto Z=0 in temp staging copy (leaves original STL untouched!)
                key_name = f"item_{seq:02d}_{clean_lbl}.stl"
                cp_path = tmp / key_name
                if abs(float(bmin[2])) > 0.05:
                    m_zero = m.copy()
                    m_zero.apply_translation([0.0, 0.0, -float(bmin[2])])
                    m_zero.export(cp_path)
                else:
                    cp_path.write_bytes(stl_path.read_bytes())

                indexed_stls.append(cp_path)
                idx_target[key_name] = (p_idx, tx, ty, clean_lbl, ov)
                idx_target[cp_path.stem] = (p_idx, tx, ty, clean_lbl, ov)
                t_layout.append((cp_path, clean_lbl, tx, ty, ov))
                seq += 1
            thumb_plates_spec.append((p_title, t_layout))

        raw_3mf = tmp / "raw.3mf"
        print(f"[3MF] Building {out_path.name} via bambu-studio --export-3mf (step 1)...", flush=True)
        res1 = subprocess.run(
            [
                str(BAMBU_BIN),
                "--load-settings", f"{machine_json};{process_json}",
                "--load-filaments", str(filament_json),
                "--export-3mf", str(raw_3mf),
                *[str(p) for p in indexed_stls],
            ],
            capture_output=True, text=True, timeout=120,
        )
        assert res1.returncode == 0 and raw_3mf.exists(), f"Step 1 failed: {res1.returncode}\n{res1.stderr}"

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
            cfg["brim_width"] = default_brim
            cfg["enable_support"] = "1"
            cfg["support_type"] = "tree(auto)"
            cfg["support_on_build_plate_only"] = "1"
            cfg["support_top_z_distance"] = "0.2"
            cfg["enable_prime_tower"] = "0"
            cfg["sparse_infill_density"] = default_infill
            cfg["sparse_infill_pattern"] = "gyroid"
            if isinstance(cfg.get("filament_colour"), list) and cfg["filament_colour"]:
                cfg["filament_colour"][0] = filament_hex
            else:
                cfg["filament_colour"] = [filament_hex]

            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))
            oid_to_target: dict[str, tuple[int, float, float]] = {}
            for obj_el in ms_root.findall("object"):
                oid = obj_el.attrib["id"]
                clean_label = ""
                overrides: dict[str, str] = {}
                for md in obj_el.findall("metadata"):
                    if md.attrib.get("key") == "name":
                        p_idx, tx, ty, clean_label, overrides = idx_target[md.attrib["value"]]
                        md.set("value", clean_label)
                        oid_to_target[oid] = (p_idx, tx, ty)
                        break
                existing_keys = {md.attrib.get("key"): md for md in obj_el.findall("metadata")}
                for ok, ov_val in overrides.items():
                    if ok in existing_keys:
                        existing_keys[ok].set("value", str(ov_val))
                    else:
                        ET.SubElement(obj_el, "metadata", {"key": ok, "value": str(ov_val)})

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
                    meta.text = title_str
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
                cx_o, cy_o, cz_o = comp_offsets[oid]
                col = (p_idx - 1) % 2
                row = (p_idx - 1) // 2
                ox_p = col * plate_stride_x
                oy_p = -row * plate_stride_x
                wx = tx + ox_p
                wy = ty + oy_p
                tf = [float(x) for x in item.attrib["transform"].split()]
                tz = tf[11] if len(tf) == 12 else 0.0
                item.set("transform", f"1 0 0 0 1 0 0 0 1 {wx - cx_o:.5f} {wy - cy_o:.5f} {tz:.5f}")
                item.set("printable", "1")
                ET.SubElement(
                    asm_el, "assemble_item",
                    {
                        "object_id": oid,
                        "instance_id": "0",
                        "transform": f"1 0 0 0 1 0 0 0 1 {wx - cx_o:.5f} {wy - cy_o:.5f} {tz + cz_o:.5f}",
                        "offset": "0 0 0",
                    },
                )

            staged_3mf = tmp / "staged.3mf"
            fil_seq = {f"plate_{i}": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []} for i in range(1, len(plates_spec) + 1)}
            with zipfile.ZipFile(staged_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                zout.writestr("3D/3dmodel.model", ET.tostring(root_xml, encoding="utf-8", xml_declaration=True))
                zout.writestr("Metadata/model_settings.config", ET.tostring(ms_root, encoding="utf-8", xml_declaration=True))
                zout.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4).encode("utf-8"))
                zout.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq).encode("utf-8"))
                for p_idx, (_, t_layout) in enumerate(thumb_plates_spec, start=1):
                    p512 = render_2d_plate_thumb(t_layout, bed_w, bed_h, 512)
                    p128 = render_2d_plate_thumb(t_layout, bed_w, bed_h, 128)
                    zout.writestr(f"Metadata/plate_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/plate_no_light_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/top_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/pick_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/plate_{p_idx}_small.png", p128)
                skip = ("Metadata/plate_", "Metadata/plate_no_light_", "Metadata/top_", "Metadata/pick_")
                for info in zin.infolist():
                    fn = info.filename
                    if fn in (
                        "3D/3dmodel.model", "Metadata/model_settings.config",
                        "Metadata/project_settings.config", "Metadata/filament_sequence.json",
                    ) or fn.startswith(skip):
                        continue
                    zout.writestr(fn, zin.read(fn))

        verified_3mf = tmp / "verified.3mf"
        print(f"[3MF] Running bambu-studio CLI verification on {out_path.name} (step 2)...", flush=True)
        res2 = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(verified_3mf), str(staged_3mf)],
            capture_output=True, text=True, timeout=120,
        )
        combo = (res2.stdout or "") + "\n" + (res2.stderr or "")
        assert res2.returncode == 0 and verified_3mf.exists() and "invalid config" not in combo.lower(), (
            f"Bambu CLI verify failed ({res2.returncode}): {combo[:500]}"
        )
        with zipfile.ZipFile(verified_3mf, "r") as zv:
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            counts = [len(pl.findall("model_instance")) for pl in v_ms.findall("plate")]
            assert counts == expected_counts, f"Expected plates {expected_counts}, got {counts}"

        shutil.copy2(staged_3mf, out_path)

    print(f"[3MF CLI VERIFIED] {out_path.name} ({out_path.stat().st_size / 1e6:.2f} MB, plates={expected_counts})", flush=True)
    return {"file": out_path.name, "size_mb": round(out_path.stat().st_size / 1e6, 2), "plates": expected_counts}


def cli_verify_existing_3mf(bmf_path: Path) -> dict:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "v.3mf"
        res = subprocess.run([str(BAMBU_BIN), "--export-3mf", str(out), str(bmf_path)], capture_output=True, text=True, timeout=120)
        combo = (res.stdout or "") + "\n" + (res.stderr or "")
        assert res.returncode == 0 and out.exists() and "invalid config" not in combo.lower(), f"Verify failed on {bmf_path.name}: {combo[:400]}"
        with zipfile.ZipFile(out, "r") as zv:
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            counts = [len(pl.findall("model_instance")) for pl in v_ms.findall("plate")]
    print(f"[EXISTING 3MF VERIFIED] {bmf_path.name} ({bmf_path.stat().st_size / 1e6:.2f} MB, plates={counts})", flush=True)
    return {"file": bmf_path.name, "size_mb": round(bmf_path.stat().st_size / 1e6, 2), "plates": counts}


def build_all() -> dict:
    # 1. MW_01 4-Plate EmberCore Mage Filigree Bracer (P2S / X1C / P1S / A1 256x256x256)
    s1 = MW01_DIR / "05_Final_STL_Under500k"
    mw01_plates = [
        (
            "Plate 1 - Mage Filigree Bracer (1-Inch Strap Slots)",
            [(s1 / "EmberCore_Mage_Filigree_Bracer_StrapSlots_mm.stl", "EmberCore_Mage_Bracer_StrapSlots_215mm", 128.0, 128.0, {
                "wall_loops": "3", "sparse_infill_density": "15%", "brim_width": "8",
                "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
            })],
        ),
        (
            "Plate 2 - LED_2 Translucent Optical Diffuser (0.8mm)",
            [(s1 / "EmberCore_Mage_Filigree_Bracer_LED_2_Diffuser_0p8mm.stl", "EmberCore_Mage_Bracer_LED_2_Diffuser", 128.0, 128.0, {
                "wall_loops": "4", "sparse_infill_density": "0%", "brim_width": "6",
                "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
            })],
        ),
        (
            "Plate 3 - LED_3A Sleeve-Wire & LED_3B Battery Backplates",
            [
                (s1 / "EmberCore_Mage_Filigree_Bracer_LED_3A_Backplate_SleeveWire_mm.stl", "EmberCore_Mage_LED_3A_SleeveWire", 72.0, 128.0, {
                    "wall_loops": "3", "sparse_infill_density": "15%", "brim_width": "6",
                }),
                (s1 / "EmberCore_Mage_Filigree_Bracer_LED_3B_Backplate_OnboardBattery_mm.stl", "EmberCore_Mage_LED_3B_OnboardBattery", 184.0, 128.0, {
                    "wall_loops": "3", "sparse_infill_density": "15%", "brim_width": "6",
                }),
            ],
        ),
        (
            "Plate 4 - Clean Smooth-Rim Armor Shell (Optional)",
            [(s1 / "EmberCore_Mage_Filigree_Bracer_Clean_mm.stl", "EmberCore_Mage_Bracer_Clean_215mm", 128.0, 128.0, {
                "wall_loops": "3", "sparse_infill_density": "15%", "brim_width": "8",
            })],
        ),
    ]
    r_mw01 = build_multiplate_3mf(
        out_path=MW01_OUT_3MF,
        plates_spec=mw01_plates,
        bed_w=256.0, bed_h=256.0, bed_z=256.0, plate_stride_x=307.2,
        machine_json=BBL_PROFILES / "machine" / "Bambu Lab P2S 0.4 nozzle.json",
        process_json=BBL_PROFILES / "process" / "0.16mm High Quality @BBL P2S.json",
        filament_json=BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL P2S.json",
        title_str="EmberCore Mage Filigree Bracer — 4-Plate LED & Cosplay Armor Kit",
        filament_hex="#5A606A", default_brim="8", default_infill="15%",
    )

    # 2. MW_92 2-Plate A1 Mini No-AMS .3mf (180x180mm — unlocks A1 Mini badge + 2-color No-AMS!)
    s92 = MW92_DIR / "05_Final_STL_Under500k"
    mw92_plates = [
        (
            "Plate 1 - Standing Shaggy Highland Cow",
            [(s92 / "Part1_Standing_Highland_Cow_Clean_mm.stl", "Part1_Standing_Highland_Cow", 90.0, 90.0, {
                "wall_loops": "3", "sparse_infill_density": "10%", "brim_width": "4",
                "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
            })],
        ),
        (
            "Plate 2 - Split-Rail Wooden Fence & Pasture Base",
            [(s92 / "Part2_Split_Rail_Wooden_Fence_Pasture_Base_Clean_mm.stl", "Part2_Split_Rail_Wooden_Fence_Base", 90.0, 90.0, {
                "wall_loops": "3", "sparse_infill_density": "10%", "brim_width": "4",
                "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
            })],
        ),
    ]
    r_mw92_a1m = build_multiplate_3mf(
        out_path=MW92_OUT_A1M,
        plates_spec=mw92_plates,
        bed_w=180.0, bed_h=180.0, bed_z=180.0, plate_stride_x=216.0,
        machine_json=BBL_PROFILES / "machine" / "Bambu Lab A1 mini 0.4 nozzle.json",
        process_json=BBL_PROFILES / "process" / "0.16mm High Quality @BBL A1M.json",
        filament_json=BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL A1M.json",
        title_str="Standing Highland Cow & Split-Rail Fence — 2-Plate No-AMS Kit (A1 Mini)",
        filament_hex="#E8DFD0", default_brim="4", default_infill="10%",
    )

    # 3. CLI-verify existing .3mf files on MW_87, MW_88, MW_92
    r_mw87 = cli_verify_existing_3mf(MW_DIR / "MW_87_Sleepy_Shelf_Edge_Baby_Otter" / "06_Bambu_3MF_Profile" / "Sleepy_Shelf_Edge_Baby_Otter_Clean_mm.3mf")
    r_mw88 = cli_verify_existing_3mf(MW_DIR / "MW_88_Prowling_Alert_Baby_Dragon" / "06_Bambu_3MF_Profile" / "Prowling_Alert_Baby_Dragon_Clean_mm.3mf")
    r_mw92_p2s = cli_verify_existing_3mf(MW92_DIR / "06_Bambu_3MF_Profile" / "Standing_Highland_Cow_And_Wooden_Fence_Kit.3mf")
    return {"mw01": r_mw01, "mw92_a1mini": r_mw92_a1m, "mw87": r_mw87, "mw88": r_mw88, "mw92_p2s": r_mw92_p2s}


if __name__ == "__main__":
    print(json.dumps(build_all(), indent=2))
