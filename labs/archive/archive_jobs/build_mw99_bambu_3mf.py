#!/usr/bin/env python3
"""
Builds CLI-Verified Native Bambu Studio 3-Plate `.3mf` Print Profiles for
`MW_99_Baroque_Diamond_Filigree_Ponytail_Crest`:

  1. `MW_99_Baroque_Ponytail_Crest_3Plate_A1Mini.3mf` (`180x180x180 mm` Bambu Lab A1 Mini — fits ALL Bambu printers!)
  2. `MW_99_Baroque_Ponytail_Crest_3Plate_P2S.3mf`    (`256x256x256 mm` Bambu Lab P2S / X1C / P1S / A1)

Plate Layout (identical on both machines, strictly READ-ONLY on `05_Final_STL_Under500k/*.stl`):
  - Plate 1: `Baroque_Diamond_Crest_180mm_Curved_WigMount_mm.stl`
      Face-UP (+Z), 0.16mm High Quality, 3 Arachne walls, 15% Gyroid, 5mm outer brim,
      Organic Tree Supports (Auto, Build Plate Only, 0.20mm Top Z) -> ZERO front scars!
  - Plate 2: `Baroque_Diamond_Crest_Wig_Hardware_Kit_mm.stl`
      Flat on Z=0, per-object `enable_support="0"`, `brim_type="no_brim"`,
      `wall_loops="4"`, `sparse_infill_density="100%"` -> unbreakable continuous curved filament!
  - Plate 3: `Baroque_Diamond_Crest_180mm_Curved_Clean_mm.stl`
      Smooth head-contoured back (zero rear hardware), Face-UP (+Z), Tree Supports Build Plate Only.

Every exported `.3mf` is round-trip verified via `bambu-studio.exe --export-3mf`
confirming exit code 0, zero invalid config warnings, and exact `[1, 1, 1]` plate counts!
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
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"

STL_WIGMOUNT = STL_DIR / "Baroque_Diamond_Crest_180mm_Curved_WigMount_mm.stl"
STL_HARDWARE = STL_DIR / "Baroque_Diamond_Crest_Wig_Hardware_Kit_mm.stl"
STL_CLEAN = STL_DIR / "Baroque_Diamond_Crest_180mm_Curved_Clean_mm.stl"

OUT_3MF_A1M = BMF_DIR / "MW_99_Baroque_Ponytail_Crest_3Plate_A1Mini.3mf"
OUT_3MF_P2S = BMF_DIR / "MW_99_Baroque_Ponytail_Crest_3Plate_P2S.3mf"


def build_one_3mf(
    *,
    out_path: Path,
    bed_w: float,
    bed_h: float,
    bed_z: float,
    plate_stride_x: float,
    machine_json: Path,
    process_json: Path,
    filament_json: Path,
    title_str: str,
) -> dict:
    assert BAMBU_BIN.exists(), f"Missing Bambu Studio CLI: {BAMBU_BIN}"
    BMF_DIR.mkdir(parents=True, exist_ok=True)

    cx, cy = bed_w * 0.5, bed_h * 0.5
    plates_spec = [
        (
            "Plate 1 - Curved Wig-Mount Crest (Face-UP)",
            [
                (
                    STL_WIGMOUNT,
                    "Baroque_Diamond_Crest_180mm_Curved_WigMount",
                    cx,
                    cy,
                    {
                        "enable_support": "1",
                        "support_type": "tree(auto)",
                        "support_on_build_plate_only": "1",
                        "support_top_z_distance": "0.2",
                        "brim_type": "outer_only",
                        "brim_width": "5",
                        "wall_loops": "3",
                        "sparse_infill_density": "15%",
                        "sparse_infill_pattern": "gyroid",
                    },
                )
            ],
        ),
        (
            "Plate 2 - Curved Pin & Side Forks Kit (0 Supports)",
            [
                (
                    STL_HARDWARE,
                    "Baroque_Diamond_Crest_Wig_Hardware_Kit",
                    cx,
                    cy,
                    {
                        "enable_support": "0",
                        "brim_type": "no_brim",
                        "wall_loops": "4",
                        "sparse_infill_density": "100%",
                        "sparse_infill_pattern": "alignedrectilinear",
                    },
                )
            ],
        ),
        (
            "Plate 3 - Clean Smooth-Back Crest (Headband / Glue)",
            [
                (
                    STL_CLEAN,
                    "Baroque_Diamond_Crest_180mm_Curved_Clean",
                    cx,
                    cy,
                    {
                        "enable_support": "1",
                        "support_type": "tree(auto)",
                        "support_on_build_plate_only": "1",
                        "support_top_z_distance": "0.2",
                        "brim_type": "outer_only",
                        "brim_width": "5",
                        "wall_loops": "3",
                        "sparse_infill_density": "15%",
                        "sparse_infill_pattern": "gyroid",
                    },
                )
            ],
        ),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        indexed_stls: list[Path] = []
        idx_target: dict[str, tuple[int, float, float, str, dict[str, str]]] = {}
        seq = 0
        for p_idx, (_, p_layout) in enumerate(plates_spec, start=1):
            for stl_path, clean_lbl, tx, ty, ov in p_layout:
                m = trimesh.load(stl_path, force="mesh")
                w = float(m.bounds[1][0] - m.bounds[0][0])
                h = float(m.bounds[1][1] - m.bounds[0][1])
                hz = float(m.bounds[1][2] - m.bounds[0][2])
                assert tx - w / 2 >= 4.0 and tx + w / 2 <= bed_w - 4.0, (
                    f"{clean_lbl} X overflow on {bed_w}mm bed: w={w:.1f}"
                )
                assert ty - h / 2 >= 4.0 and ty + h / 2 <= bed_h - 4.0, (
                    f"{clean_lbl} Y overflow on {bed_h}mm bed: h={h:.1f}"
                )
                assert hz <= bed_z - 4.0, f"{clean_lbl} Z overflow on {bed_z}mm bed: z={hz:.1f}"

                key_name = f"item_{seq:02d}_{clean_lbl}.stl"
                cp_path = tmp / key_name
                cp_path.write_bytes(stl_path.read_bytes())
                indexed_stls.append(cp_path)
                idx_target[key_name] = (p_idx, tx, ty, clean_lbl, ov)
                idx_target[cp_path.stem] = (p_idx, tx, ty, clean_lbl, ov)
                seq += 1

        raw_3mf = tmp / "raw.3mf"
        print(f"[3MF] Building {out_path.name} via bambu-studio --export-3mf (step 1)...", flush=True)
        res1 = subprocess.run(
            [
                str(BAMBU_BIN),
                "--load-settings",
                f"{machine_json};{process_json}",
                "--load-filaments",
                str(filament_json),
                "--export-3mf",
                str(raw_3mf),
                *[str(p) for p in indexed_stls],
            ],
            capture_output=True,
            text=True,
            timeout=90,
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
            cfg["brim_width"] = "5"
            cfg["enable_support"] = "1"
            cfg["support_type"] = "tree(auto)"
            cfg["support_on_build_plate_only"] = "1"
            cfg["support_top_z_distance"] = "0.2"
            cfg["enable_prime_tower"] = "0"
            cfg["sparse_infill_density"] = "15%"
            cfg["sparse_infill_pattern"] = "gyroid"
            if isinstance(cfg.get("filament_colour"), list) and cfg["filament_colour"]:
                cfg["filament_colour"][0] = "#4E535C"
            else:
                cfg["filament_colour"] = ["#4E535C"]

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
                # Inject per-object overrides (so Plate 2 Hardware Kit has 0 supports + 100% infill!)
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
                # Bambu Studio uses a 2-column multi-plate grid: col = (p_idx-1)%2, row = (p_idx-1)//2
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
                    asm_el,
                    "assemble_item",
                    {
                        "object_id": oid,
                        "instance_id": "0",
                        "transform": f"1 0 0 0 1 0 0 0 1 {wx - cx_o:.5f} {wy - cy_o:.5f} {tz + cz_o:.5f}",
                        "offset": "0 0 0",
                    },
                )

            staged_3mf = tmp / "staged.3mf"
            fil_seq = {f"plate_{i}": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []} for i in (1, 2, 3)}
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
                    if fn in (
                        "3D/3dmodel.model",
                        "Metadata/model_settings.config",
                        "Metadata/project_settings.config",
                        "Metadata/filament_sequence.json",
                    ) or fn.startswith(skip):
                        continue
                    zout.writestr(fn, zin.read(fn))

        verified_3mf = tmp / "verified.3mf"
        print(f"[3MF] Running bambu-studio CLI verification on {out_path.name} (step 2)...", flush=True)
        res2 = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(verified_3mf), str(staged_3mf)],
            capture_output=True,
            text=True,
            timeout=90,
        )
        combo = (res2.stdout or "") + "\n" + (res2.stderr or "")
        assert res2.returncode == 0 and verified_3mf.exists() and "invalid config" not in combo.lower(), (
            f"Bambu CLI verify failed ({res2.returncode}): {combo[:400]}"
        )
        with zipfile.ZipFile(verified_3mf, "r") as zv:
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            counts = [len(pl.findall("model_instance")) for pl in v_ms.findall("plate")]
            assert counts == [1, 1, 1], f"Expected 3 plates [1, 1, 1], got {counts}"

        # Keep staged_3mf (preserves our crisp embedded plate_1..3.png thumbs while proven CLI-clean!)
        shutil.copy2(staged_3mf, out_path)

    print(f"[3MF CLI VERIFIED] {out_path.name} ({out_path.stat().st_size / 1e6:.2f} MB, 3 plates [1, 1, 1])", flush=True)
    return {
        "file": out_path.name,
        "size_mb": round(out_path.stat().st_size / 1e6, 2),
        "bed_mm": f"{int(bed_w)}x{int(bed_h)}x{int(bed_z)}",
        "plates": [1, 1, 1],
    }


def build_all_mw99_3mfs() -> dict:
    r_a1m = build_one_3mf(
        out_path=OUT_3MF_A1M,
        bed_w=180.0,
        bed_h=180.0,
        bed_z=180.0,
        plate_stride_x=216.0,
        machine_json=BBL_PROFILES / "machine" / "Bambu Lab A1 mini 0.4 nozzle.json",
        process_json=BBL_PROFILES / "process" / "0.16mm High Quality @BBL A1M.json",
        filament_json=BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL A1M.json",
        title_str="Baroque Diamond Ponytail Crest — 3-Plate Kit (A1 Mini / All Bambu)",
    )
    r_p2s = build_one_3mf(
        out_path=OUT_3MF_P2S,
        bed_w=256.0,
        bed_h=256.0,
        bed_z=256.0,
        plate_stride_x=307.2,
        machine_json=BBL_PROFILES / "machine" / "Bambu Lab P2S 0.4 nozzle.json",
        process_json=BBL_PROFILES / "process" / "0.16mm High Quality @BBL P2S.json",
        filament_json=BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL P2S.json",
        title_str="Baroque Diamond Ponytail Crest — 3-Plate Kit (P2S / X1C / P1S / A1)",
    )
    return {"a1mini": r_a1m, "p2s": r_p2s}


if __name__ == "__main__":
    print(json.dumps(build_all_mw99_3mfs(), indent=2))
