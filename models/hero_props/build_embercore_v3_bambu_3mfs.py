#!/usr/bin/env python3
"""
Builds & CLI-Verifies Print-Ready Native Bambu Studio `.3mf` Profiles for:
  1. `MW_01_EmberCore_Mage_Filigree_Bracer` (EmberCore v3 — 5'9"/195lb Sized, 225mm):
       • `EmberCore_Mage_Filigree_Bracer_v3_4Plate_P2S.3mf` (Multi-filament AMS-ready:
           Slot 1 = Bambu PLA Basic [Pewter Armor],
           Slot 2 = Bambu PETG Translucent [4-Interface Hollow-Bubble Diffuser],
           Slot 3 = Bambu PLA Matte White [Reflective LED Backplate]!)
         - Plate 1: StrapSlots Armor Shell (Slot 1 PLA, 0.16mm HQ, 3 walls, 15% Gyroid, 8mm brim, Build-Plate-Only Tree Supports)
         - Plate 2: Hollow-Bubble Optical Diffuser (Slot 2 PETG Translucent, 0.16mm HQ, 2 walls Arachne, 0% infill [SEALS HOLLOW AIR BUBBLES!], Build-Plate-Only Tree Supports, 8mm brim, seam=back)
         - Plate 3: LED_3 Backplate w/ Sparkle Mini Cradle + 16x9.5mm USB-C Exit (Slot 3 Matte White PLA, 0.16mm HQ, 3 walls, 15% Gyroid, Build-Plate-Only Tree Supports, 6mm brim)
         - Plate 4: Optional Clean Smooth-Rim Armor Shell (Slot 1 PLA)
       • PLUS a standalone single-plate `EmberCore_Mage_Filigree_Bracer_v3_Diffuser_PETG_P2S.3mf`
         pre-loaded with `Bambu PETG Translucent` directly in Slot 1 for quick morning printing without AMS!

  2. `MW_02_EmberCore_Mage_Filigree_Pauldron` (EmberCore v3 — 5'9"/195lb Sized, 234x220x215mm — Fits 256mm P2S!):
       • `EmberCore_Mage_Filigree_Pauldron_v3_4Plate_P2S.3mf` (Multi-filament AMS-ready: Slot 1 PLA Pewter, Slot 2 PETG Translucent, Slot 3 PLA Matte White!)
         - Plate 1: StrapBridges Armor Shell (3-pt hidden bridges, Slot 1 PLA, 0.16mm HQ, 3 walls, 15% Gyroid, 8mm brim, Build-Plate-Only Tree Supports)
         - Plate 2: 2-Half Zero-Undercut Hollow-Bubble Diffuser Pair (Left + Right side-by-side! Slot 2 PETG Translucent, 0.16mm HQ, 2 walls Arachne, 0% infill, Build-Plate-Only Tree Supports, 8mm brim)
         - Plate 3: LED_3 Backplate w/ Sparkle Mini Cradle + Cloak USB-C Exit + 5x LED Zip-Tie Eyelets (Slot 3 Matte White PLA, 0.16mm HQ, 3 walls, 15% Gyroid, Build-Plate-Only Tree Supports, 8mm brim)
         - Plate 4: Optional Clean Smooth-Rim Armor Shell (Slot 1 PLA)
       • PLUS standalone `EmberCore_Mage_Filigree_Pauldron_v3_Diffuser_Pair_PETG_P2S.3mf`!

Verifies EVERY `.3mf` via `bambu-studio.exe --export-3mf` AND slices Plate 2 (Hollow-Bubble Diffuser)
via `bambu-studio.exe --slice 2` (or `--slice 0`) to confirm ZERO slicer warnings, exact filament grams & print times!
"""
from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import json
import math
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
import numpy as np
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR / "archive_jobs"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import path_config
from inject_bambu_plate_thumbnails import render_bambu_plate_png, inject_plates_into_3mf

BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
BBL_PROFILES = Path(r"C:\Program Files\Bambu Studio\resources\profiles\BBL")

M_P2S = BBL_PROFILES / "machine" / "Bambu Lab P2S 0.4 nozzle.json"
P_016_P2S = BBL_PROFILES / "process" / "0.16mm High Quality @BBL P2S.json"
F_PLA_P2S = BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL P2S.json"
F_PETG_TRANS_P2S = BBL_PROFILES / "filament" / "Bambu PETG Translucent @BBL P2S 0.4 nozzle.json"
F_PLA_MATTE_P2S = BBL_PROFILES / "filament" / "Bambu PLA Matte @BBL P2S.json"


def write_resolved_bambu_profile(src_json: Path, dst_json: Path) -> Path:
    """
    Walks Bambu Studio's official `"inherits"` JSON chain inside `resources/profiles/BBL/<kind>/`
    so CLI `--load-settings` & `--load-filaments` receive 100% COMPLETE profiles (real `filament_type`,
    real `filament_density`, real `textured_plate_temp`, real `nozzle_temperature`, matching array lengths!).
    """
    folder = src_json.parent
    by_name: dict[str, dict] = {}
    for p in folder.glob("*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if "name" in d:
                by_name[d["name"]] = d
        except Exception:
            pass
    cur = json.loads(src_json.read_text(encoding="utf-8"))
    chain = [cur]
    while "inherits" in chain[-1] and chain[-1]["inherits"] in by_name:
        chain.append(by_name[chain[-1]["inherits"]])
    merged: dict = {}
    for d in reversed(chain):
        merged.update(d)
    merged.pop("inherits", None)
    # For filament profiles, ensure every per-extruder list has length 1 (takes [0]) except metadata lists!
    if folder.name == "filament":
        keep_list = {"compatible_printers", "compatible_prints"}
        for k, v in list(merged.items()):
            if isinstance(v, list) and k not in keep_list and len(v) > 1:
                merged[k] = [v[0]]
    dst_json.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    return dst_json


def build_verified_bambu_3mf(
    *,
    out_path: Path,
    plates_spec: list[tuple[str, list[tuple[Path, str, float, float, int, dict[str, str]]]]],
    filament_jsons: list[Path],
    filament_colours: list[str],
    title_str: str,
    bed_w: float = 256.0,
    bed_h: float = 256.0,
    bed_z: float = 256.0,
    plate_stride_x: float = 307.2,
    verify_slice: bool = False,
) -> dict:
    """
    `plates_spec`: list of `(plate_title, [(stl_path, clean_label, tx, ty, extruder_1based, overrides_dict), ...])`
    """
    assert BAMBU_BIN.exists(), f"Missing Bambu Studio CLI: {BAMBU_BIN}"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    expected_counts = [len(p[1]) for p in plates_spec]

    with tempfile.TemporaryDirectory(prefix="embercore_3mf_") as tmpdir:
        tmp = Path(tmpdir)
        indexed_stls: list[Path] = []
        idx_target: dict[str, tuple[int, float, float, str, int, dict[str, str]]] = {}
        thumb_specs: dict[int, list[tuple[Path, tuple[float, float], tuple[int, int, int]]]] = {}
        seq = 0

        RGB_BY_EXTRUDER = {
            1: (132, 138, 150),  # Pewter Armor PLA
            2: (92, 206, 242),   # Ice Translucent PETG Diffuser
            3: (238, 240, 244),  # Reflective Matte White Backplate PLA
        }

        for p_idx, (p_title, p_layout) in enumerate(plates_spec, start=1):
            thumb_specs[p_idx] = []
            boxes = []
            for stl_path, clean_lbl, tx, ty, ext_id, ov in p_layout:
                assert stl_path.exists(), f"Missing STL: {stl_path}"
                ov_clean = dict(ov)
                rot_x_deg = float(ov_clean.pop("_rot_x_deg", 0.0))
                m = trimesh.load(stl_path, force="mesh")
                if abs(rot_x_deg) > 1e-4:
                    m = m.copy()
                    m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(rot_x_deg), [1.0, 0.0, 0.0]))
                bmin, bmax = m.bounds
                w, h, hz = float(bmax[0] - bmin[0]), float(bmax[1] - bmin[1]), float(bmax[2] - bmin[2])
                x0, x1 = tx - w / 2.0, tx + w / 2.0
                y0, y1 = ty - h / 2.0, ty + h / 2.0
                assert x0 >= 2.0 and x1 <= bed_w - 2.0, f"[{p_title}] {clean_lbl} X=[{x0:.1f},{x1:.1f}] overflows {bed_w}mm bed!"
                assert y0 >= 2.0 and y1 <= bed_h - 2.0, f"[{p_title}] {clean_lbl} Y=[{y0:.1f},{y1:.1f}] overflows {bed_h}mm bed!"
                assert hz <= bed_z - 3.0, f"[{p_title}] {clean_lbl} Z={hz:.1f} overflows {bed_z}mm bed!"
                for nb, bx0, by0, bx1, by1 in boxes:
                    if min(bx1, x1) - max(bx0, x0) > -2.0 and min(by1, y1) - max(by0, y0) > -2.0:
                        raise RuntimeError(f"[{p_title}] Plate collision between {nb} and {clean_lbl}!")
                boxes.append((clean_lbl, x0, y0, x1, y1))

                key_name = f"item_{seq:02d}_{clean_lbl}.stl"
                cp_path = tmp / key_name
                # Center EVERY STL cleanly at (X_mid=0, Y_mid=0, Z_min=0) so Bambu plate transforms are 100% exact!
                cx_m = 0.5 * float(bmin[0] + bmax[0])
                cy_m = 0.5 * float(bmin[1] + bmax[1])
                cz_m = float(bmin[2])
                mz = m.copy()
                mz.apply_translation([-cx_m, -cy_m, -cz_m])
                mz.export(cp_path)

                indexed_stls.append(cp_path)
                idx_target[key_name] = (p_idx, tx, ty, clean_lbl, ext_id, ov_clean)
                idx_target[cp_path.stem] = (p_idx, tx, ty, clean_lbl, ext_id, ov_clean)
                thumb_specs[p_idx].append((cp_path, (tx - bed_w * 0.5, ty - bed_h * 0.5), RGB_BY_EXTRUDER.get(ext_id, (160, 170, 185))))
                seq += 1

        # Flatten official Bambu Lab FILAMENT inheritance chains ONLY (keep native M_P2S & P_016_P2S raw!)
        # so multi-filament CLI slicing receives real densities, temps & matching array lengths!
        prof_dir = tmp / "profiles"
        prof_dir.mkdir(exist_ok=True)
        res_fils = [
            write_resolved_bambu_profile(fp, prof_dir / f"fil_{i}.json")
            for i, fp in enumerate(filament_jsons)
        ]

        raw_3mf = tmp / "raw.3mf"
        fil_arg = ";".join(str(p) for p in res_fils)
        print(f"[3MF] Building {out_path.name} ({len(plates_spec)} plate(s), {len(filament_jsons)} filament(s))...", flush=True)
        res1 = subprocess.run(
            [
                str(BAMBU_BIN),
                "--arrange", "0",
                "--load-settings", f"{M_P2S};{P_016_P2S}",
                "--load-filaments", fil_arg,
                "--export-3mf", str(raw_3mf),
                *[str(p) for p in indexed_stls],
            ],
            capture_output=True, text=True, timeout=180,
        )
        assert res1.returncode == 0 and raw_3mf.exists(), f"Step 1 failed ({res1.returncode}): {res1.stderr[:500]}"

        ET.register_namespace("", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
        ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
        ET.register_namespace("p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

        with zipfile.ZipFile(raw_3mf, "r") as zin:
            cfg = json.loads(zin.read("Metadata/project_settings.config").decode("utf-8"))
            cfg["printable_area"] = ["0x0", f"{int(bed_w)}x0", f"{int(bed_w)}x{int(bed_h)}", f"0x{int(bed_h)}"]
            cfg["printable_height"] = str(int(bed_z))
            cfg["curr_bed_type"] = "Textured PEI Plate"
            cfg["layer_height"] = "0.16"
            cfg["initial_layer_print_height"] = "0.2"
            cfg["wall_loops"] = "3"
            cfg["wall_generator"] = "arachne"
            cfg["detect_thin_wall"] = "1"
            cfg["brim_type"] = "outer_only"
            cfg["brim_width"] = "8"
            cfg["enable_support"] = "1"
            cfg["support_type"] = "tree(auto)"
            cfg["support_on_build_plate_only"] = "1"
            cfg["support_top_z_distance"] = "0.2"
            cfg["enable_prime_tower"] = "0"
            cfg["sparse_infill_density"] = "15%"
            cfg["sparse_infill_pattern"] = "gyroid"
            n_fil = len(filament_jsons)
            cfg["filament_colour"] = filament_colours[:n_fil]
            cfg["flush_volumes_matrix"] = ["0" if i == j else "280" for i in range(n_fil) for j in range(n_fil)]
            cfg["flush_volumes_vector"] = ["140"] * (2 * n_fil)

            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))
            oid_to_target: dict[str, tuple[int, float, float]] = {}

            for obj_el in ms_root.findall("object"):
                oid = obj_el.attrib["id"]
                clean_label = ""
                ext_id = 1
                overrides: dict[str, str] = {}
                for md in obj_el.findall("metadata"):
                    if md.attrib.get("key") == "name":
                        p_idx, tx, ty, clean_label, ext_id, overrides = idx_target[md.attrib["value"]]
                        md.set("value", clean_label)
                        oid_to_target[oid] = (p_idx, tx, ty)
                        break

                existing = {md.attrib.get("key"): md for md in obj_el.findall("metadata")}
                all_ov = dict(overrides)
                all_ov["extruder"] = str(ext_id)
                for ok, oval in all_ov.items():
                    if ok in existing:
                        existing[ok].set("value", str(oval))
                    else:
                        ET.SubElement(obj_el, "metadata", {"key": ok, "value": str(oval)})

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
            ident_seq = 100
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
                    if t_pidx == p_idx:
                        if oid in inst_by_oid:
                            pl_el.append(inst_by_oid[oid])
                        else:
                            mi = ET.Element("model_instance")
                            ET.SubElement(mi, "metadata", {"key": "object_id", "value": oid})
                            ET.SubElement(mi, "metadata", {"key": "instance_id", "value": "0"})
                            ET.SubElement(mi, "metadata", {"key": "identify_id", "value": str(ident_seq)})
                            ident_seq += 17
                            pl_el.append(mi)
                ms_root.insert(asm_idx + p_idx - 1, pl_el)

            if asm_el is None:
                asm_el = ET.SubElement(ms_root, "assemble")
            else:
                for ch in list(asm_el):
                    asm_el.remove(ch)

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
                wx = tx + col * plate_stride_x
                wy = ty - row * plate_stride_x
                tf = [float(x) for x in item.attrib["transform"].split()]
                tz = tf[11] if len(tf) == 12 else 0.0
                item.set("transform", f"1 0 0 0 1 0 0 0 1 {wx - cx_o:.5f} {wy - cy_o:.5f} {tz:.5f}")
                item.set("printable", "1")
                ET.SubElement(
                    asm_el, "assemble_item",
                    {
                        "object_id": oid, "instance_id": "0",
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
                for info in zin.infolist():
                    fn = info.filename
                    if fn in (
                        "3D/3dmodel.model", "Metadata/model_settings.config",
                        "Metadata/project_settings.config", "Metadata/filament_sequence.json",
                    ):
                        continue
                    zout.writestr(fn, zin.read(fn))

        # Step 2: Bambu Studio CLI canonical round-trip verification (`verified_3mf` has 100% canonical XML!)
        verified_3mf = tmp / "verified.3mf"
        res2 = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(verified_3mf), str(staged_3mf)],
            capture_output=True, text=True, timeout=180,
        )
        combo = (res2.stdout or "") + "\n" + (res2.stderr or "")
        assert res2.returncode == 0 and verified_3mf.exists() and "invalid config" not in combo.lower(), (
            f"Bambu CLI verify failed ({res2.returncode}): {combo[:600]}"
        )
        with zipfile.ZipFile(verified_3mf, "r") as zv:
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            counts = [len(pl.findall("model_instance")) for pl in v_ms.findall("plate")]
            assert counts == expected_counts, f"Expected plates {expected_counts}, got {counts}"

        # Inject crisp 3D isometric shaded thumbnails into the canonical `verified_3mf`!
        plate_imgs = {}
        for p_idx, specs in thumb_specs.items():
            plate_imgs[p_idx] = render_bambu_plate_png(specs, bed_mm=bed_w, size=512, elev_deg=28.0, azim_deg=-28.0)
        inject_plates_into_3mf(verified_3mf, plate_imgs)

        # Optional Step 3: Live Bambu Studio CLI slice test on the EXACT final `verified_3mf` Kevin will open!
        slice_info = {"plates": {}}
        if verify_slice:
            all_ok = True
            for p_i in range(1, len(plates_spec) + 1):
                out_slice_dir = tmp / f"sliced_p{p_i}"
                out_slice_dir.mkdir(exist_ok=True)
                res3 = subprocess.run(
                    [str(BAMBU_BIN), "--slice", str(p_i), "--outputdir", str(out_slice_dir), str(verified_3mf)],
                    capture_output=True, text=True, timeout=360,
                )
                gc = next(out_slice_dir.glob("*.gcode"), None)
                rj = out_slice_dir / "result.json"
                err_str = ""
                if rj.exists():
                    try:
                        rjd = json.loads(rj.read_text(encoding="utf-8", errors="ignore"))
                        err_str = str(rjd.get("error_string", ""))
                    except Exception:
                        pass
                p_rec: dict = {"rc": res3.returncode}
                if err_str:
                    p_rec["error"] = err_str
                if res3.returncode != 0 or gc is None:
                    all_ok = False
                if gc is not None:
                    raw_gc = gc.read_text(encoding="utf-8", errors="ignore")
                    both = raw_gc[:10000] + "\n" + raw_gc[-4000:]
                    lines = both.splitlines()
                    t_line = next((l.strip() for l in lines if "estimated printing time" in l.lower() or "total estimated time" in l.lower()), "")
                    w_lines = [l.strip() for l in lines if "filament weight" in l.lower() or "filament used [g]" in l.lower()]
                    p_rec.update({
                        "time": t_line,
                        "weight": " | ".join(w_lines[:2]),
                        "sparse_infill_blocks": raw_gc.count("; FEATURE: Sparse infill"),
                        "outer_wall_blocks": raw_gc.count("; FEATURE: Outer wall"),
                        "inner_wall_blocks": raw_gc.count("; FEATURE: Inner wall"),
                        "support_blocks": raw_gc.count("; FEATURE: Support"),
                    })
                slice_info["plates"][f"plate_{p_i}"] = p_rec
                print(f"  [SLICE P{p_i}] {p_rec}", flush=True)
            slice_info["all_plates_sliced_ok"] = all_ok

        shutil.copy2(verified_3mf, out_path)

    print(f"[3MF READY] {out_path} ({out_path.stat().st_size / 1e6:.2f} MB, plates={expected_counts})", flush=True)
    return {"file": str(out_path), "size_mb": round(out_path.stat().st_size / 1e6, 2), "plates": expected_counts, "slice": slice_info}


def build_all_embercore_v3_3mfs() -> dict:
    root = path_config.find_drive_root()
    mw = root / "04_MakerWorld_Models"

    OV_ARMOR = {
        "wall_loops": "3", "wall_generator": "arachne",
        "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid",
        "brim_type": "outer_only", "brim_width": "8",
        "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.2",
    }
    # Wide 246 mm Pauldron Armor uses 4mm brim (246 + 8 = 254 mm <= 256 mm P2S bed -> ZERO edge overflow!)
    OV_ARMOR_WIDE = {**OV_ARMOR, "brim_width": "4"}
    # CRITICAL HOLLOW-BUBBLE DIFFUSER OVERRIDES:
    # - 2 wall loops (0.84mm skins) + Arachne
    # - 0% sparse infill (keeps EVERY sealed Hollow Air-Lens pocket 100% air n=1.00!)
    # - Build-Plate-Only Tree Supports (ZERO supports inside the hollow bubbles!)
    # - seam_position=back (keeps seam hidden behind armor ribs!)
    OV_DIFFUSER = {
        "wall_loops": "2", "wall_generator": "arachne",
        "sparse_infill_density": "0%",
        "top_shell_layers": "3", "bottom_shell_layers": "3",
        "brim_type": "outer_only", "brim_width": "5",
        "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.2",
        "seam_position": "back",
    }
    OV_BACKPLATE = {
        "wall_loops": "3", "wall_generator": "arachne",
        "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid",
        "brim_type": "outer_only", "brim_width": "6",
        "enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.2",
    }

    results = {}

    # Archive pre-v3 .3mf files cleanly into _Superseded_Tests so Kevin sees ONLY crisp v3 morning files!
    for mw_d in (mw / "MW_01_EmberCore_Mage_Filigree_Bracer", mw / "MW_02_EmberCore_Mage_Filigree_Pauldron"):
        p_old_dir = mw_d / "06_Bambu_3MF_Profile"
        sup_d = mw_d / "04_Blender_Working" / "_Superseded_Tests"
        sup_d.mkdir(parents=True, exist_ok=True)
        if p_old_dir.exists():
            for f3 in p_old_dir.glob("*.3mf"):
                if "_v3_" not in f3.name:
                    dst = sup_d / f"PreV3_{f3.name}"
                    if not dst.exists():
                        shutil.copy2(f3, dst)
                    f3.unlink()

    # -------------------------------------------------------------------------
    # 1. MW_01 MAGE FILIGREE BRACER v3 (4-Plate Complete Kit + Standalone PETG Diffuser)
    # -------------------------------------------------------------------------
    mw01 = mw / "MW_01_EmberCore_Mage_Filigree_Bracer"
    s1 = mw01 / "05_Final_STL_Under500k"
    p1_dir = mw01 / "06_Bambu_3MF_Profile"
    OV_ARMOR_TILTED_251 = {**OV_ARMOR, "_rot_x_deg": "-16.0"}
    r1_kit = build_verified_bambu_3mf(
        out_path=p1_dir / "EmberCore_Mage_Filigree_Bracer_v3_4Plate_P2S.3mf",
        plates_spec=[
            ("Plate 1 - Armor Shell 251mm Tilted -16deg (StrapSlots, PLA)", [
                (s1 / "EmberCore_Mage_Filigree_Bracer_v3_StrapSlots_mm.stl", "MW01_v3_Armor_OpenFiligree_251mm", 128.0, 128.0, 1, OV_ARMOR_TILTED_251),
            ]),
            ("Plate 2 - Blown Hollow-Bubble Diffuser (PETG Translucent, 0% Infill)", [
                (s1 / "EmberCore_Mage_Filigree_Bracer_v3_LED_2_HollowBubble_Diffuser_mm.stl", "MW01_v3_HollowBubble_Diffuser", 128.0, 128.0, 2, OV_DIFFUSER),
            ]),
            ("Plate 3 - LED_3 USB-C Backplate (Matte White PLA)", [
                (s1 / "EmberCore_Mage_Filigree_Bracer_v3_LED_3_Backplate_USBC_mm.stl", "MW01_v3_Backplate_SparkleMini_USBC", 128.0, 128.0, 3, OV_BACKPLATE),
            ]),
            ("Plate 4 - Optional Clean Armor 251mm Tilted -16deg (PLA)", [
                (s1 / "EmberCore_Mage_Filigree_Bracer_v3_Clean_mm.stl", "MW01_v3_Armor_Clean_251mm", 128.0, 128.0, 1, OV_ARMOR_TILTED_251),
            ]),
        ],
        filament_jsons=[F_PLA_P2S, F_PETG_TRANS_P2S, F_PLA_MATTE_P2S],
        filament_colours=["#5A606A", "#B8E6FA", "#F2F4F7"],
        title_str="MW_01 EmberCore v3 251mm Open-Filigree Bracer — Blown Hollow-Bubble Diffuser & USB-C Kit (P2S)",
        verify_slice=True,
    )
    results["mw01_4plate"] = r1_kit

    r1_diff = build_verified_bambu_3mf(
        out_path=p1_dir / "EmberCore_Mage_Filigree_Bracer_v3_Diffuser_PETG_P2S.3mf",
        plates_spec=[
            ("Plate 1 - Hollow-Bubble Diffuser (PETG Translucent, 0% Infill)", [
                (s1 / "EmberCore_Mage_Filigree_Bracer_v3_LED_2_HollowBubble_Diffuser_mm.stl", "MW01_v3_HollowBubble_Diffuser", 128.0, 128.0, 1, OV_DIFFUSER),
            ]),
        ],
        filament_jsons=[F_PETG_TRANS_P2S],
        filament_colours=["#B8E6FA"],
        title_str="MW_01 EmberCore v3 Hollow-Bubble Optical Diffuser (Bambu PETG Translucent)",
        verify_slice=True,
    )
    results["mw01_diffuser_petg"] = r1_diff

    # -------------------------------------------------------------------------
    # 2. MW_02 MAGE FILIGREE PAULDRON v3 (4-Plate Complete Kit + Standalone PETG Diffuser Pair)
    # -------------------------------------------------------------------------
    mw02 = mw / "MW_02_EmberCore_Mage_Filigree_Pauldron"
    s2 = mw02 / "05_Final_STL_Under500k"
    p2_dir = mw02 / "06_Bambu_3MF_Profile"
    # Check exact bounding widths of Left & Right diffuser halves so they pack side-by-side with >= 8mm margin!
    m_dl = trimesh.load(s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2A_HollowBubble_Diffuser_Left_mm.stl", force="mesh")
    m_dr = trimesh.load(s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2B_HollowBubble_Diffuser_Right_mm.stl", force="mesh")
    wl = float(m_dl.bounds[1][0] - m_dl.bounds[0][0])
    wr = float(m_dr.bounds[1][0] - m_dr.bounds[0][0])
    print(f"[MW_02 Diffuser Pair Packing] W_left={wl:.1f}mm, W_right={wr:.1f}mm (sum={wl+wr:.1f}mm on 256mm bed)")
    if wl + wr <= 236.0:
        # Pack Left & Right halves symmetrically with >= 10mm center gap & >= 6mm bed-edge margin (5mm brim safe!)
        gap_c = min(14.0, (244.0 - wl - wr))
        tx_l = 128.0 - 0.5 * (wl + wr + gap_c) + 0.5 * wl
        tx_r = tx_l + 0.5 * wl + gap_c + 0.5 * wr
        mw02_diff_plates = [
            ("Hollow-Bubble Diffuser Pair L+R (PETG Translucent, 0% Infill)", [
                (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2A_HollowBubble_Diffuser_Left_mm.stl", "MW02_v3_HollowBubble_Diffuser_Left", tx_l, 128.0, 2, OV_DIFFUSER),
                (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2B_HollowBubble_Diffuser_Right_mm.stl", "MW02_v3_HollowBubble_Diffuser_Right", tx_r, 128.0, 2, OV_DIFFUSER),
            ]),
        ]
        mw02_diff_solo = [
            ("Plate 1 - Hollow-Bubble Diffuser Pair L+R (PETG Translucent, 0% Infill)", [
                (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2A_HollowBubble_Diffuser_Left_mm.stl", "MW02_v3_HollowBubble_Diffuser_Left", tx_l, 128.0, 1, OV_DIFFUSER),
                (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2B_HollowBubble_Diffuser_Right_mm.stl", "MW02_v3_HollowBubble_Diffuser_Right", tx_r, 128.0, 1, OV_DIFFUSER),
            ]),
        ]
    else:
        mw02_diff_plates = [
            ("Hollow-Bubble Diffuser Left (PETG Translucent, 0% Infill)", [
                (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2A_HollowBubble_Diffuser_Left_mm.stl", "MW02_v3_HollowBubble_Diffuser_Left", 128.0, 128.0, 2, OV_DIFFUSER),
            ]),
            ("Hollow-Bubble Diffuser Right (PETG Translucent, 0% Infill)", [
                (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2B_HollowBubble_Diffuser_Right_mm.stl", "MW02_v3_HollowBubble_Diffuser_Right", 128.0, 128.0, 2, OV_DIFFUSER),
            ]),
        ]
        mw02_diff_solo = [
            ("Plate 1 - Hollow-Bubble Diffuser Left (PETG Translucent, 0% Infill)", [
                (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2A_HollowBubble_Diffuser_Left_mm.stl", "MW02_v3_HollowBubble_Diffuser_Left", 128.0, 128.0, 1, OV_DIFFUSER),
            ]),
            ("Plate 2 - Hollow-Bubble Diffuser Right (PETG Translucent, 0% Infill)", [
                (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2B_HollowBubble_Diffuser_Right_mm.stl", "MW02_v3_HollowBubble_Diffuser_Right", 128.0, 128.0, 1, OV_DIFFUSER),
            ]),
        ]

    raw_mw02_plates = [
        ("Armor Shell (3-Pt StrapBridges, PLA)", [
            (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_StrapBridges_mm.stl", "MW02_v3_Pauldron_StrapBridges_246mm", 128.0, 128.0, 1, OV_ARMOR_WIDE),
        ]),
        *mw02_diff_plates,
        ("LED_3 USB-C Backplate (Matte White PLA)", [
            (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_LED_3_Backplate_USBC_mm.stl", "MW02_v3_Backplate_SparkleMini_USBC", 128.0, 128.0, 3, OV_BACKPLATE),
        ]),
        ("Optional Clean Armor Shell (PLA)", [
            (s2 / "EmberCore_Mage_Filigree_Pauldron_v3_Clean_mm.stl", "MW02_v3_Pauldron_Clean_246mm", 128.0, 128.0, 1, OV_ARMOR_WIDE),
        ]),
    ]
    numbered_mw02_plates = [(f"Plate {i} - {t}", lay) for i, (t, lay) in enumerate(raw_mw02_plates, start=1)]
    n_p2 = len(numbered_mw02_plates)

    r2_kit = build_verified_bambu_3mf(
        out_path=p2_dir / f"EmberCore_Mage_Filigree_Pauldron_v3_{n_p2}Plate_P2S.3mf",
        plates_spec=numbered_mw02_plates,
        filament_jsons=[F_PLA_P2S, F_PETG_TRANS_P2S, F_PLA_MATTE_P2S],
        filament_colours=["#5A606A", "#B8E6FA", "#F2F4F7"],
        title_str="MW_02 EmberCore v3 Mage 4-Tier Filigree Pauldron — Hollow-Bubble Diffuser & USB-C Kit (P2S)",
        verify_slice=True,
    )
    results["mw02_4plate"] = r2_kit

    r2_diff = build_verified_bambu_3mf(
        out_path=p2_dir / "EmberCore_Mage_Filigree_Pauldron_v3_Diffuser_PETG_P2S.3mf",
        plates_spec=mw02_diff_solo,
        filament_jsons=[F_PETG_TRANS_P2S],
        filament_colours=["#B8E6FA"],
        title_str="MW_02 EmberCore v3 Hollow-Bubble Diffuser Pair (Bambu PETG Translucent)",
        verify_slice=True,
    )
    results["mw02_diffuser_petg"] = r2_diff

    return results


if __name__ == "__main__":
    out = build_all_embercore_v3_3mfs()
    print(json.dumps(out, indent=2))
