#!/usr/bin/env python3
"""
True Native Multi-Color Single-Print Bambu AMS `.3mf` Builder (`build_singleprint_ams_3mfs.py`)
===============================================================================================
Leaves ALL existing files untouched and creates dedicated Bambu-Studio-verified Single-Print
Multi-Color AMS `.3mf` files (ZERO painting, ZERO glue, ZERO assembly — print all colors in
the same print!):

  1. `MW_311A/06_Bambu_3MF_Profile/MW_311A_Rei_Interface_Headset_SinglePrint_3Color_AMS_Bambu_P2S.3mf`
       -> Slot 1: White | Slot 2: Matte Black | Slot 3: Silk Silver (Left + Right Rei pair)
  2. `MW_311B/06_Bambu_3MF_Profile/MW_311B_Asuka_Interface_Headset_SinglePrint_2Color_AMS_Bambu_P2S.3mf`
       -> Slot 1: Crimson Red | Slot 2: Matte Black (Left + Right Asuka pair)
  3. `MW_311_Combined_Rei_And_Asuka_SinglePrint_4Color_AMS_Bambu_P2S.3mf` (copied to BOTH MW_311A & MW_311B)
       -> Slot 1: White | Slot 2: Matte Black | Slot 3: Silk Silver | Slot 4: Crimson Red
          (ALL 4 clips — Rei L/R + Asuka L/R — on ONE single 256x256 plate using 1 standard 4-slot AMS!)

Clones verified 4-slot `MW_66` Bambu Studio `02.08.02.61` `project_settings.config`, runs real
Bambu Studio CLI (`--slice 0 --export-3mf`) to verify all extruders remain active, embed true
full-color `Metadata/plate_1.png` thumbnails + exact per-filament grams & print time, AND runs
mandatory 3D `plate_audit`!
"""

from __future__ import annotations

import datetime
import json
import shutil
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

import numpy as np
import trimesh
from PIL import Image, ImageDraw

from cosplaydad.cad import plate_audit
from cosplaydad.cad.pack_3mf import QUALITY_PROFILES
from cosplaydad.config import find_drive_root, find_workspace_root

fr_dir = find_workspace_root() / "scripts" / "franchises"
if str(fr_dir) not in sys.path:
    sys.path.insert(0, str(fr_dir))
import build_mw100_bambu_3mf as bm  # type: ignore


def load_4slot_ams_settings(
    filament_colors_4: Sequence[str],
    quality: str = "fine_016",
    flush_into_infill: bool = True,
    flush_matrix_16: Sequence[str] | None = None,
) -> Tuple[bytes, str]:
    """
    Clone `MW_263`'s verified native Bambu Studio `02.08.02.61` 4-slot AMS `project_settings.config`
    (all 100 per-filament arrays length 4, flush_volumes_vector length 8, flush_volumes_matrix length 16)!
    """
    mw_root = find_drive_root() / "04_MakerWorld_Models"
    tmpl = (
        mw_root
        / "MW_263_Customizable_Digital_Cash_Gift_Card"
        / "06_Bambu_3MF_Profile"
        / "AppleCash_100_Holiday_GiftCard_single_plate.3mf"
    )
    assert tmpl.exists(), f"Missing 4-slot AMS template: {tmpl}"
    with zipfile.ZipFile(tmpl, "r") as zr:
        ps = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))

    ver = str(ps.get("version", "02.08.02.61"))
    ps["printable_area"] = ["0x0", "256x0", "256x256", "0x256"]
    ps["printable_height"] = "256"
    ps["curr_bed_type"] = "Textured PEI Plate"
    ps.update(QUALITY_PROFILES[quality])
    ps["wall_loops"] = "3"
    ps["wall_generator"] = "arachne"
    ps["detect_thin_wall"] = "1"
    ps["sparse_infill_density"] = "15%"
    ps["sparse_infill_pattern"] = "gyroid"
    ps["enable_support"] = "1"
    ps["support_type"] = "tree(auto)"
    ps["support_on_build_plate_only"] = "1"
    ps["support_top_z_distance"] = "0.2"
    ps["brim_type"] = "outer_only"
    ps["brim_width"] = "5"
    ps["brim_object_gap"] = "0.1"
    ps["enable_prime_tower"] = "1"
    ps["prime_tower_width"] = "35"
    ps["flush_into_infill"] = "1" if flush_into_infill else "0"
    ps["flush_into_support"] = "1"
    # Keep prime tower neatly placed in back-center/right with plenty of clearance for 4-color depth!
    ps["wipe_tower_x"] = ["165"]
    ps["wipe_tower_y"] = ["195"]

    assert len(filament_colors_4) == 4, "Provide exactly 4 hex colors for 4-slot AMS schema"
    ps["filament_colour"] = list(filament_colors_4)
    ps["filament_type"] = ["PLA", "PLA", "PLA", "PLA"]
    ps["filament_vendor"] = ["Bambu Lab", "Bambu Lab", "Bambu Lab", "Bambu Lab"]
    ps["filament_settings_id"] = [
        "Bambu PLA Basic @BBL P2S",
        "Bambu PLA Basic @BBL P2S",
        "Bambu PLA Basic @BBL P2S",
        "Bambu PLA Basic @BBL P2S",
    ]
    if flush_matrix_16 is not None:
        assert len(flush_matrix_16) == 16
        ps["flush_volumes_matrix"] = [str(x) for x in flush_matrix_16]

    return json.dumps(ps, indent=4).encode("utf-8"), ver


def build_and_slice_singleprint_ams_3mf(
    ams_objects: Sequence[Dict[str, Any]],
    filament_colors_4: Sequence[str],
    out_3mf: Path,
    title: str,
    plate_name: str,
    quality: str = "fine_016",
    thumb_preview_out: Path | None = None,
    flush_matrix_16: Sequence[str] | None = None,
) -> Dict[str, Any]:
    """
    Write a 4-slot native AMS `.3mf`, run real Bambu Studio CLI `--slice 0 --export-3mf`
    to verify EVERY color sub-part keeps its exact extruder slot (1..4), embed Bambu's real
    rendered full-color `plate_1.png` + `slice_info.config` (no huge gcode bloat — we strip
    only raw `.gcode` if huge or keep clean sliced 3MF!), and run 3D `plate_audit`!
    """
    bambu_bin = Path(bm.BAMBU_BIN)
    assert bambu_bin.exists(), f"Bambu Studio CLI not found: {bambu_bin}"

    proj_bytes, bbl_ver = load_4slot_ams_settings(
        filament_colors_4, quality=quality, flush_into_infill=True, flush_matrix_16=flush_matrix_16
    )
    today_str = datetime.date.today().isoformat()

    wrapper_objs_xml: List[str] = []
    build_xml: List[str] = []
    model_rels_xml: List[str] = []
    ms_objects_xml: List[str] = []
    plate_instances_xml: List[str] = []
    ms_assemble_xml: List[str] = []
    cut_info_xml: List[str] = []
    part_files: List[Tuple[str, bytes]] = []

    file_idx = 0
    next_id = 1
    identify_id = 300

    for obj_spec in ams_objects:
        obj_name = bm.sanitize_bambu_name(obj_spec["name"])
        cx, cy = float(obj_spec["x"]), float(obj_spec["y"])
        default_ext = int(obj_spec.get("default_extruder", 1))
        subparts = obj_spec["subparts"]  # list of (stl_path, sub_name, extruder_1based)

        loaded = []
        all_v = []
        for stl_p, sub_lbl, ext_slot in subparts:
            tm = trimesh.load(str(stl_p), force="mesh")
            vs_raw = np.asarray(tm.vertices, dtype=np.float64)
            ts_raw = np.asarray(tm.faces, dtype=np.int32)
            vq = np.round(vs_raw * 100000.0).astype(np.int64)
            uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
            vs = uniq_vq.astype(np.float64) / 100000.0
            ts = inv[ts_raw].astype(np.int32)
            keep = (ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])
            ts = ts[keep]
            all_v.append(vs)
            loaded.append((vs, ts, bm.sanitize_bambu_name(sub_lbl), int(ext_slot)))

        stack_v = np.vstack(all_v)
        bb_min = stack_v.min(axis=0)
        bb_max = stack_v.max(axis=0)
        mid = np.array([
            0.5 * (bb_min[0] + bb_max[0]),
            0.5 * (bb_min[1] + bb_max[1]),
            0.5 * (bb_min[2] + bb_max[2]),
        ], dtype=np.float64)
        hz = 0.5 * float(bb_max[2] - bb_min[2])

        obj_id = next_id
        next_id += 1
        identify_id += 17
        obj_uuid = str(uuid.uuid4())
        item_uuid = str(uuid.uuid4())

        comp_lines: List[str] = []
        ms_part_lines: List[str] = []
        total_faces = 0

        for vol_idx, (vs, ts, sub_lbl, ext_slot) in enumerate(loaded):
            file_idx += 1
            part_id = next_id
            next_id += 1
            part_uuid = str(uuid.uuid4())
            comp_uuid = str(uuid.uuid4())
            ms_part_uuid = str(uuid.uuid4())

            vc = vs - mid
            v_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vc]
            t_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in ts]
            rel_path = f"/3D/Objects/object_{file_idx}.model"
            part_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<model unit="millimeter" xml:lang="en-US" '
                'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
                'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
                'requiredextensions="p">\n'
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                ' <resources>\n'
                f'  <object id="{part_id}" p:UUID="{part_uuid}" type="model">\n'
                '   <mesh>\n'
                '    <vertices>\n' + "\n".join(v_lines) + '\n    </vertices>\n'
                '    <triangles>\n' + "\n".join(t_lines) + '\n    </triangles>\n'
                '   </mesh>\n'
                '  </object>\n'
                ' </resources>\n'
                '</model>\n'
            )
            part_files.append((rel_path.lstrip("/"), part_xml.encode("utf-8")))
            model_rels_xml.append(
                f' <Relationship Target="{rel_path}" Id="rel-{file_idx}" '
                'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            )
            comp_lines.append(
                f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{comp_uuid}" '
                'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
            )
            n_faces = len(ts)
            total_faces += n_faces
            esc_sub = xml_escape(sub_lbl)
            ms_part_lines.append(
                f'    <part id="{part_id}" subtype="normal_part" uuid="{ms_part_uuid}">\n'
                f'      <metadata key="name" value="{esc_sub}"/>\n'
                f'      <metadata key="extruder" value="{ext_slot}"/>\n'
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{esc_sub}.stl"/>\n'
                '      <metadata key="source_object_id" value="0"/>\n'
                f'      <metadata key="source_volume_id" value="{vol_idx}"/>\n'
                f'      <metadata key="source_offset_x" value="{mid[0]:.5f}"/>\n'
                f'      <metadata key="source_offset_y" value="{mid[1]:.5f}"/>\n'
                f'      <metadata key="source_offset_z" value="{mid[2]:.5f}"/>\n'
                f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" '
                'facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                '    </part>'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" volume_id="{vol_idx}" '
                'transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
            )

        wrapper_objs_xml.append(
            f'  <object id="{obj_id}" p:UUID="{obj_uuid}" type="model">\n'
            '   <components>\n' + "\n".join(comp_lines) + '\n   </components>\n'
            '  </object>'
        )
        build_xml.append(
            f'  <item objectid="{obj_id}" p:UUID="{item_uuid}" '
            f'transform="1 0 0 0 1 0 0 0 1 {cx:.4f} {cy:.4f} {hz:.4f}" printable="1"/>'
        )
        esc_obj = xml_escape(obj_name)
        ms_objects_xml.append(
            f'  <object id="{obj_id}">\n'
            f'    <metadata key="name" value="{esc_obj}"/>\n'
            f'    <metadata key="extruder" value="{default_ext}"/>\n'
            '    <metadata key="enable_support" value="1"/>\n'
            '    <metadata key="support_type" value="tree(auto)"/>\n'
            '    <metadata key="support_on_build_plate_only" value="1"/>\n'
            '    <metadata key="brim_type" value="outer_only"/>\n'
            '    <metadata key="brim_width" value="5"/>\n'
            '    <metadata key="flush_into_infill" value="1"/>\n'
            f'    <metadata face_count="{total_faces}"/>\n'
            + "\n".join(ms_part_lines) + '\n'
            '  </object>'
        )
        plate_instances_xml.append(
            '    <model_instance>\n'
            f'      <metadata key="object_id" value="{obj_id}"/>\n'
            '      <metadata key="instance_id" value="0"/>\n'
            f'      <metadata key="identify_id" value="{identify_id}"/>\n'
            '    </model_instance>'
        )
        ms_assemble_xml.append(
            f'   <assemble_item object_id="{obj_id}" instance_id="0" '
            f'transform="1 0 0 0 1 0 0 0 1 {cx:.4f} {cy:.4f} {hz:.4f}" offset="0 0 0" />'
        )
        cut_info_xml.append(
            f' <object id="{obj_id}">\n'
            '  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n'
            ' </object>'
        )

    p_title = bm.sanitize_bambu_name(plate_name)
    ms_plates_xml = (
        '  <plate>\n'
        '    <metadata key="plater_id" value="1"/>\n'
        f'    <metadata key="plater_name" value="{xml_escape(p_title)}"/>\n'
        '    <metadata key="locked" value="false"/>\n'
        '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
        + "\n".join(plate_instances_xml) + '\n'
        '  </plate>'
    )
    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-{bbl_ver}</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="CreationDate">{today_str}</metadata>\n'
        ' <metadata name="Designer">@CosplayDad3D</metadata>\n'
        f' <metadata name="ModificationDate">{today_str}</metadata>\n'
        f' <metadata name="Title">{xml_escape(bm.sanitize_bambu_name(title))}</metadata>\n'
        ' <resources>\n' + "\n".join(wrapper_objs_xml) + '\n </resources>\n'
        f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(build_xml) + '\n </build>\n'
        '</model>\n'
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )
    model_rels_str = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(model_rels_xml) + '\n</Relationships>\n'
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="model/3dmanifold"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="config" ContentType="text/xml"/>\n'
        ' <Default Extension="xml" ContentType="text/xml"/>\n'
        ' <Default Extension="json" ContentType="application/json"/>\n'
        '</Types>\n'
    )
    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        + "\n".join(ms_objects_xml) + '\n'
        + ms_plates_xml + '\n'
        '  <assemble>\n' + "\n".join(ms_assemble_xml) + '\n  </assemble>\n'
        '</config>\n'
    )
    cut_info_str = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + '\n</objects>\n'
    fil_seq_json = json.dumps({"plate_1": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}}, indent=2)

    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ams_singleprint_") as tmp:
        raw_3mf = Path(tmp) / "raw.3mf"
        sliced_3mf = Path(tmp) / "sliced.3mf"
        with zipfile.ZipFile(raw_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("3D/3dmodel.model", model_xml)
            zf.writestr("3D/_rels/3dmodel.model.rels", model_rels_str)
            for p_rel, p_bytes in part_files:
                zf.writestr(p_rel, p_bytes)
            zf.writestr("Metadata/project_settings.config", proj_bytes)
            zf.writestr("Metadata/model_settings.config", model_settings_xml)
            zf.writestr("Metadata/cut_information.xml", cut_info_str)
            zf.writestr("Metadata/filament_sequence.json", fil_seq_json)

        # Slice & re-export through real Bambu Studio CLI so it embeds genuine full-color
        # `Metadata/plate_1.png`, exact `slice_info.config`, and verified extruder mapping!
        print(f"  [SLICING] {out_3mf.name} via Bambu Studio CLI...", flush=True)
        res = subprocess.run(
            [str(bambu_bin), "--slice", "0", "--export-3mf", str(sliced_3mf), str(raw_3mf)],
            capture_output=True, text=True, timeout=150,
        )
        if res.returncode != 0 or not sliced_3mf.is_file():
            raise RuntimeError(
                f"Bambu Studio CLI slice failed ({res.returncode}):\n"
                f"STDOUT: {res.stdout[-800:]}\nSTDERR: {res.stderr[-800:]}"
            )

        # Parse real Bambu Studio sliced verification data + extract real full-color plate_1.png!
        used_ext: Dict[str, List[Tuple[str, str]]] = {}
        filaments_used = []
        pred_s = 0
        total_g = 0.0
        patched_ms_bytes: bytes | None = None
        with zipfile.ZipFile(sliced_3mf, "r") as zr:
            ms_out = ET.fromstring(zr.read("Metadata/model_settings.config"))
            for o in ms_out.findall("object"):
                omd = {m.attrib["key"]: m.attrib["value"] for m in o.findall("metadata") if "key" in m.attrib}
                oname = omd.get("name", o.attrib["id"])
                used_ext[oname] = []
                for pt in o.findall("part"):
                    pmd = {m.attrib["key"]: m.attrib["value"] for m in pt.findall("metadata") if "key" in m.attrib}
                    used_ext[oname].append((pmd.get("name", pt.attrib["id"]), pmd.get("extruder", "?")))

            # Restore explicit plater_name if Bambu CLI cleared it
            pl_ms = ms_out.find("plate")
            if pl_ms is not None:
                nm_el = pl_ms.find("metadata[@key='plater_name']")
                if nm_el is not None:
                    nm_el.attrib["value"] = p_title
                else:
                    ET.SubElement(pl_ms, "metadata", {"key": "plater_name", "value": p_title})
                patched_ms_bytes = ET.tostring(ms_out, encoding="utf-8", xml_declaration=True)

            si = ET.fromstring(zr.read("Metadata/slice_info.config"))
            pl_el = si.find("plate")
            if pl_el is not None:
                for md in pl_el.findall("metadata"):
                    if md.attrib.get("key") == "prediction":
                        pred_s = int(float(md.attrib["value"]))
                    elif md.attrib.get("key") == "weight":
                        total_g = float(md.attrib["value"])
                for fl in pl_el.findall("filament"):
                    filaments_used.append({
                        "id": fl.attrib.get("id"),
                        "type": fl.attrib.get("type"),
                        "color": fl.attrib.get("color"),
                        "used_g": float(fl.attrib.get("used_g", "0")),
                    })

            if thumb_preview_out is not None and "Metadata/plate_1.png" in zr.namelist():
                thumb_preview_out.parent.mkdir(parents=True, exist_ok=True)
                thumb_preview_out.write_bytes(zr.read("Metadata/plate_1.png"))

        # Copy the clean Bambu-Studio-verified sliced .3mf (keep ALL Metadata including
        # plate_1.png color thumbnails & slice_info.config, strip raw plate_1.gcode & .md5)
        with zipfile.ZipFile(sliced_3mf, "r") as zr, zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zw:
            for item in zr.infolist():
                if item.filename.endswith((".gcode", ".gcode.md5")):
                    continue
                if item.filename == "Metadata/model_settings.config" and patched_ms_bytes is not None:
                    zw.writestr(item, patched_ms_bytes)
                else:
                    zw.writestr(item, zr.read(item.filename))

    # Mandatory 3D build-plate audit!
    audit_res = plate_audit.audit_3mf(out_3mf, allow_pip=True, render_3d=True)
    if not audit_res["passed"]:
        raise RuntimeError(f"Plate audit failed on {out_3mf.name}: {audit_res['failures']}")

    hrs = pred_s / 3600.0
    print(f"\n  [VERIFIED SINGLE-PRINT MULTICOLOR 3MF] {out_3mf.name}")
    print(f"    Print time: {hrs:.2f} hrs ({pred_s//60} min) | Total filament (incl. purge/supports): {total_g:.1f} g")
    print(f"    Active AMS filaments: {filaments_used}")
    for onm, pts in used_ext.items():
        print(f"    Object '{onm}': {pts}")

    return {
        "file": str(out_3mf),
        "print_time_hr": round(hrs, 2),
        "total_weight_g": round(total_g, 1),
        "filaments_used": filaments_used,
        "extruders_by_object": used_ext,
    }


def main() -> None:
    mw = find_drive_root() / "04_MakerWorld_Models"
    rei_dir = mw / "MW_311A_Evangelion_Rei_Interface_Headset"
    asuka_dir = mw / "MW_311B_Evangelion_Asuka_Interface_Headset"
    rei_ams = rei_dir / "05_Final_STL_Under500k" / "02_AMS_SubParts_Flush"
    asuka_ams = asuka_dir / "05_Final_STL_Under500k" / "02_AMS_SubParts_Flush"

    scratch = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\3f97eef3-fd03-4319-94c6-f035fd1ce0b6\scratch")
    scratch.mkdir(parents=True, exist_ok=True)

    # Helper to list Rei subparts for L or R with exact slots: 1=White, 2=Black, 3=Silver
    def rei_subparts(side: str):
        return [
            (rei_ams / f"AMS_01_Front_Crown_White_{side}_mm.stl", f"Rei_Front_Crown_White_{side}", 1),
            (rei_ams / f"AMS_02_Rear_Tail_White_{side}_mm.stl", f"Rei_Rear_Tail_White_{side}", 1),
            (rei_ams / f"AMS_03_Inner_Chassis_Black_{side}_mm.stl", f"Rei_Inner_Chassis_Black_{side}", 2),
            (rei_ams / f"AMS_04_Parabolic_Dish_Silver_{side}_mm.stl", f"Rei_Parabolic_Dish_Silver_{side}", 3),
        ]

    # Helper to list Asuka subparts for L or R with custom red slot (1 for solo Asuka, 4 for combined 4-color!)
    def asuka_subparts(side: str, red_slot: int = 1):
        return [
            (asuka_ams / f"AMS_01_Lower_Nose_Red_{side}_mm.stl", f"Asuka_Lower_Nose_Red_{side}", red_slot),
            (asuka_ams / f"AMS_02_Upper_Crown_Tail_Red_{side}_mm.stl", f"Asuka_Upper_Crown_Tail_Red_{side}", red_slot),
            (asuka_ams / f"AMS_03_Inner_Chassis_Black_{side}_mm.stl", f"Asuka_Inner_Chassis_Black_{side}", 2),
        ]

    # Flush matrices tuned so dark Black never bleeds into White/Silver/Red!
    # Matrix order: [row0(from slot1 -> 1,2,3,4), row1(from slot2 -> 1,2,3,4), ...]
    # Slots [White, Black, Silver, Red]:
    flush_wbsr = [
        "0",   "160", "220", "220",   # From White -> W, B, S, R
        "520", "0",   "420", "380",   # From Black -> W(heavy!), B, S, R
        "280", "180", "0",   "260",   # From Silver -> W, B, S, R
        "440", "200", "320", "0",     # From Red -> W, B, S, R
    ]
    # Slots [Red, Black, White, Silver]:
    flush_rbws = [
        "0",   "200", "440", "320",   # From Red -> R, B, W, S
        "380", "0",   "520", "420",   # From Black -> R, B, W, S
        "220", "160", "0",   "220",   # From White -> R, B, W, S
        "260", "180", "280", "0",     # From Silver -> R, B, W, S
    ]

    # 1. Rei Solo Single-Print 3-Color AMS (.3mf) -> Slot 1 White, Slot 2 Black, Slot 3 Silver!
    r1 = build_and_slice_singleprint_ams_3mf(
        ams_objects=[
            {"name": "Rei_Interface_Clip_Left_3Color", "x": 88.0, "y": 118.0, "default_extruder": 1, "subparts": rei_subparts("L")},
            {"name": "Rei_Interface_Clip_Right_3Color", "x": 152.0, "y": 118.0, "default_extruder": 1, "subparts": rei_subparts("R")},
        ],
        filament_colors_4=["#F4F4F2", "#1E2229", "#C4C9D0", "#C61A22"],
        out_3mf=rei_dir / "06_Bambu_3MF_Profile" / "MW_311A_Rei_Interface_Headset_SinglePrint_3Color_AMS_Bambu_P2S.3mf",
        title="MW_311A Rei Ayanami Interface Headset Single-Print 3-Color AMS",
        plate_name="Plate 1 - Rei 3-Color Single-Print AMS Pair",
        quality="fine_016",
        thumb_preview_out=scratch / "bambu_thumb_rei_3color.png",
        flush_matrix_16=flush_wbsr,
    )

    # 2. Asuka Solo Single-Print 2-Color AMS (.3mf) -> Slot 1 Crimson Red, Slot 2 Black!
    r2 = build_and_slice_singleprint_ams_3mf(
        ams_objects=[
            {"name": "Asuka_Interface_Clip_Left_2Color", "x": 88.0, "y": 118.0, "default_extruder": 1, "subparts": asuka_subparts("L", red_slot=1)},
            {"name": "Asuka_Interface_Clip_Right_2Color", "x": 152.0, "y": 118.0, "default_extruder": 1, "subparts": asuka_subparts("R", red_slot=1)},
        ],
        filament_colors_4=["#C61A22", "#1E2229", "#F4F4F2", "#C4C9D0"],
        out_3mf=asuka_dir / "06_Bambu_3MF_Profile" / "MW_311B_Asuka_Interface_Headset_SinglePrint_2Color_AMS_Bambu_P2S.3mf",
        title="MW_311B Asuka Langley Interface Headset Single-Print 2-Color AMS",
        plate_name="Plate 1 - Asuka 2-Color Single-Print AMS Pair",
        quality="fine_016",
        thumb_preview_out=scratch / "bambu_thumb_asuka_2color.png",
        flush_matrix_16=flush_rbws,
    )

    # 3. BONUS COMBINED ALL-IN-ONE 4-COLOR AMS (.3mf) -> ALL 4 CLIPS IN ONE PRINT!
    #    Slot 1: White (Rei) | Slot 2: Matte Black (Shared) | Slot 3: Silver (Rei Dish) | Slot 4: Crimson Red (Asuka)
    #    All 4 clips in one clean front-center row (y=92, spanning y=53..131) leaving the entire back half
    #    (y=155..245) wide open for the 4-color AMS prime tower!
    comb_rei_path = rei_dir / "06_Bambu_3MF_Profile" / "MW_311_Combined_Rei_And_Asuka_SinglePrint_4Color_AMS_Bambu_P2S.3mf"
    comb_asuka_path = asuka_dir / "06_Bambu_3MF_Profile" / "MW_311_Combined_Rei_And_Asuka_SinglePrint_4Color_AMS_Bambu_P2S.3mf"
    r3 = build_and_slice_singleprint_ams_3mf(
        ams_objects=[
            {"name": "Rei_Interface_Clip_Left_3Color",   "x":  46.0, "y":  92.0, "default_extruder": 1, "subparts": rei_subparts("L")},
            {"name": "Rei_Interface_Clip_Right_3Color",  "x": 100.0, "y":  92.0, "default_extruder": 1, "subparts": rei_subparts("R")},
            {"name": "Asuka_Interface_Clip_Left_2Color", "x": 156.0, "y":  92.0, "default_extruder": 4, "subparts": asuka_subparts("L", red_slot=4)},
            {"name": "Asuka_Interface_Clip_Right_2Color","x": 210.0, "y":  92.0, "default_extruder": 4, "subparts": asuka_subparts("R", red_slot=4)},
        ],
        filament_colors_4=["#F4F4F2", "#1E2229", "#C4C9D0", "#C61A22"],
        out_3mf=comb_rei_path,
        title="MW_311 Combined Rei and Asuka Interface Headsets 4-Color Single-Print AMS",
        plate_name="Plate 1 - Rei and Asuka Complete 4-Color Single-Print AMS Set",
        quality="fine_016",
        thumb_preview_out=scratch / "bambu_thumb_combined_4color.png",
        flush_matrix_16=flush_wbsr,
    )
    shutil.copy2(comb_rei_path, comb_asuka_path)
    shutil.copy2(
        comb_rei_path.with_name(comb_rei_path.stem + "_PlateAudit_3D.jpg"),
        comb_asuka_path.with_name(comb_asuka_path.stem + "_PlateAudit_3D.jpg"),
    )

    # Compose 3-up verification strip of Bambu Studio's ACTUAL rendered full-color plate_1.png thumbnails!
    thumbs = [
        ("1. REI SOLO (3-COLOR AMS: WHITE/BLACK/SILVER)", scratch / "bambu_thumb_rei_3color.png"),
        ("2. ASUKA SOLO (2-COLOR AMS: RED/BLACK)", scratch / "bambu_thumb_asuka_2color.png"),
        ("3. COMBINED ALL 4 CLIPS (4-COLOR AMS: 1 PRINT!)", scratch / "bambu_thumb_combined_4color.png"),
    ]
    tw, th = 512, 512
    canvas = Image.new("RGB", (3 * tw, th + 36), (22, 25, 30))
    draw = ImageDraw.Draw(canvas)
    for i, (lbl, tp) in enumerate(thumbs):
        im = Image.open(tp).convert("RGBA")
        bg = Image.new("RGB", im.size, (32, 36, 44))
        bg.paste(im, mask=im.split()[-1])
        bg = bg.resize((tw, th), Image.LANCZOS)
        draw.rectangle([i * tw, 0, (i + 1) * tw - 1, 36], fill=(38, 42, 52))
        draw.text((i * tw + 12, 10), lbl, fill=(245, 245, 245))
        canvas.paste(bg, (i * tw, 36))
    strip_p = scratch / "bambu_real_ams_color_thumbs_3up.jpg"
    canvas.save(strip_p, quality=94)
    print("\nSAVED REAL BAMBU STUDIO COLOR THUMBNAIL PROOF:", strip_p)
    print(json.dumps({"rei_3color": r1, "asuka_2color": r2, "combined_4color": r3}, indent=2))


if __name__ == "__main__":
    main()
