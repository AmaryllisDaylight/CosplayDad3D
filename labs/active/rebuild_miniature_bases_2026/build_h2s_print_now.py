#!/usr/bin/env python3
"""
Build a dedicated, 100% native Bambu Lab H2S (340x320mm) 2-plate `.3mf`
for Kevin to print RIGHT NOW in Black PLA Basic without waiting for P2S:
  - Plate 1: `32mm Round x36` (exact 6x6 grid matching Profile A Plate 3!)
  - Plate 2: `Sampler - one of each style` (optional 25-min print for black
    50mm magnet+penny underside + 40mm lipped+arcs + 31.75mm hex!)

Also cleans `gcode_file=""` inside `Metadata/model_settings.config` on all 5
rebuilt MakerWorld_Ready `.3mf` profiles (plus Movement Trays A1 Mini) so
Bambu Studio never references stripped `.gcode` entries on load.
"""

from __future__ import annotations

import datetime
import json
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import numpy as np
import trimesh

from cosplaydad.config import find_drive_root

BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
BBL_PROFILES = Path(r"C:\Program Files\Bambu Studio\resources\profiles\BBL")

DRIVE_ROOT = find_drive_root()
SUITE_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
BASES_DIR = SUITE_DIR / "01_Universal_Miniature_Bases"
TRAYS_DIR = SUITE_DIR / "02_Parametric_Movement_Trays"
STL_DIR = BASES_DIR / "stls_rebuild_2026"
MWR_DIR = BASES_DIR / "MakerWorld_Ready"

H2S_TEMPLATE_3MF = TRAYS_DIR / "02_movement_trays_wargame_sampler.3mf"
META_JSON_KEYS = {
    "type", "name", "from", "instantiation", "inherits",
    "setting_id", "compatible_printers", "compatible_printers_condition",
    "compatible_prints", "compatible_prints_condition", "description", "url",
}


def resolve_bbl_json(kind: str, name: str) -> dict:
    p = BBL_PROFILES / kind / f"{name}.json"
    if not p.exists():
        return {}
    d = json.loads(p.read_text(encoding="utf-8"))
    parent = d.get("inherits")
    if parent:
        base = resolve_bbl_json(kind, parent)
        base.update(d)
        return base
    return d


def load_h2s_project_settings(plate_count: int = 2) -> tuple[bytes, str]:
    assert H2S_TEMPLATE_3MF.exists(), f"Missing H2S template: {H2S_TEMPLATE_3MF}"
    with zipfile.ZipFile(H2S_TEMPLATE_3MF, "r") as zr:
        ps = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))

    # Keep exact 4-slot H2S template array lengths intact (avoid OOM!), set Slot 1 to Bambu PLA Basic @BBL H2S Black!
    ver = str(ps.get("version", "02.08.02.61"))
    ps["printer_model"] = "Bambu Lab H2S"
    ps["printer_settings_id"] = "Bambu Lab H2S 0.4 nozzle"
    ps["print_settings_id"] = "0.20mm Standard @BBL H2S"
    ps["printable_area"] = ["0x0", "340x0", "340x320", "0x320"]
    ps["printable_height"] = "340"
    ps["curr_bed_type"] = "Textured PEI Plate"

    # Update slot 0 (extruder 1) to official Bambu PLA Basic @BBL H2S Black (#000000)
    if isinstance(ps.get("filament_settings_id"), list) and ps["filament_settings_id"]:
        ps["filament_settings_id"][0] = "Bambu PLA Basic @BBL H2S"
    if isinstance(ps.get("filament_type"), list) and ps["filament_type"]:
        ps["filament_type"][0] = "PLA"
    if isinstance(ps.get("filament_vendor"), list) and ps["filament_vendor"]:
        ps["filament_vendor"][0] = "Bambu Lab"
    if isinstance(ps.get("filament_ids"), list) and ps["filament_ids"]:
        ps["filament_ids"][0] = "GFA00"
    if isinstance(ps.get("filament_density"), list) and ps["filament_density"]:
        ps["filament_density"][0] = "1.26"
    if isinstance(ps.get("filament_colour"), list) and ps["filament_colour"]:
        ps["filament_colour"][0] = "#000000"

    ps["layer_height"] = "0.2"
    ps["initial_layer_print_height"] = "0.2"
    ps["wall_loops"] = "2"
    ps["top_shell_layers"] = "5"
    ps["bottom_shell_layers"] = "3"
    ps["sparse_infill_density"] = "15%"
    ps["sparse_infill_pattern"] = "grid"
    ps["enable_support"] = "0"
    ps["brim_type"] = "no_brim"
    ps["enable_prime_tower"] = "0"
    ps["different_settings_to_system"] = ["brim_type", "", ""]

    if isinstance(ps.get("wipe_tower_x"), list) and ps["wipe_tower_x"]:
        ps["wipe_tower_x"] = [str(ps["wipe_tower_x"][0])] * plate_count
    if isinstance(ps.get("wipe_tower_y"), list) and ps["wipe_tower_y"]:
        ps["wipe_tower_y"] = [str(ps["wipe_tower_y"][0])] * plate_count

    return json.dumps(ps, indent=4).encode("utf-8"), ver


def clear_gcode_refs_in_3mf(tmf_path: Path) -> None:
    """Clear stale `gcode_file` metadata values after gcode stripping."""
    if not tmf_path.exists():
        return
    with zipfile.ZipFile(tmf_path, "r") as zin:
        ms_root = ET.fromstring(zin.read("Metadata/model_settings.config"))
        changed = False
        for pl in ms_root.findall("plate"):
            gf = pl.find("metadata[@key='gcode_file']")
            if gf is not None and gf.attrib.get("value"):
                gf.attrib["value"] = ""
                changed = True
        if not changed:
            return
        patched_ms = ET.tostring(ms_root, encoding="utf-8", xml_declaration=True)
        tmp_out = tmf_path.with_suffix(".3mf.tmp")
        with zipfile.ZipFile(tmp_out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
            for item in zin.infolist():
                if item.filename == "Metadata/model_settings.config":
                    zout.writestr(item, patched_ms)
                else:
                    zout.writestr(item, zin.read(item.filename))
    tmp_out.replace(tmf_path)
    print(f"[Cleaned gcode_file] {tmf_path.name}")


def build_h2s_print_now() -> Path:
    out_3mf = BASES_DIR / "Print_Now_H2S_32mm_x36_And_Sampler.3mf"
    proj_bytes, bbl_ver = load_h2s_project_settings(plate_count=2)
    today_str = datetime.date.today().isoformat()

    # H2S bed: 340 x 320 mm -> center = (170, 160), plate 2 pitch_x = 340 * 1.2 = 408.0 mm!
    bed_w, bed_d = 340.0, 320.0
    pitch_x = bed_w * 1.2  # 408.0 mm

    # Plate 1: 6x6 = 36 of 32mm Round centered cleanly at (170, 160) with 3mm gap (207x207 mm total)
    stl_32 = STL_DIR / "round_32mm_beveled.stl"
    gap = 3.0
    span = 6 * 32.0 + 5 * gap  # 207.0 mm
    x0 = 0.5 * (bed_w - span) + 16.0
    y0 = 0.5 * (bed_d - span) + 16.0
    p1_items = []
    for r in range(6):
        for c in range(6):
            p1_items.append((stl_32, "32mm_Round", round(x0 + c * 35.0, 3), round(y0 + r * 35.0, 3)))

    # Plate 2: 4-piece Sampler centered cleanly at (170, 160) on Plate 2 (ox = 408.0)
    p2_items = [
        (STL_DIR / "sampler_01_round_32mm_beveled.stl", "32mm_Beveled_Round", 138.0, 190.0),
        (STL_DIR / "sampler_02_round_40mm_lipped_arcs.stl", "40mm_Lipped_FiringArcs", 204.0, 190.0),
        (STL_DIR / "sampler_03_round_50mm_magnet_penny.stl", "50mm_Magnet_Penny_Underside", 138.0, 130.0),
        (STL_DIR / "sampler_04_hex_31_75mm_beveled.stl", "31_75mm_Beveled_Hex", 204.0, 130.0),
    ]

    plates_def = [
        ("32mm Round x36", 0.0, 0.0, p1_items),
        ("Sampler - one of each style", pitch_x, 0.0, p2_items),
    ]

    mesh_reg: dict[Path, dict] = {}
    part_files: list[tuple[str, bytes]] = []
    model_rels_xml: list[str] = []
    wrapper_objs_xml: list[str] = []
    ms_objects_xml: list[str] = []
    cut_info_xml: list[str] = []
    next_id = 1
    file_idx = 0

    def reg(stl_path: Path, name: str) -> dict:
        nonlocal next_id, file_idx
        if stl_path in mesh_reg:
            return mesh_reg[stl_path]
        tm = trimesh.load(str(stl_path), force="mesh")
        vs_raw = np.asarray(tm.vertices, dtype=np.float64)
        ts_raw = np.asarray(tm.faces, dtype=np.int32)
        vq = np.round(vs_raw * 100000.0).astype(np.int64)
        uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
        vs = uniq_vq.astype(np.float64) / 100000.0
        ts = inv[ts_raw].astype(np.int32)
        keep = (ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])
        ts = ts[keep]
        bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
        mid = tuple(0.5 * float(bb_min[i] + bb_max[i]) for i in range(3))
        half = tuple(0.5 * float(bb_max[i] - bb_min[i]) for i in range(3))
        vc = vs - np.array(mid, dtype=np.float64)

        file_idx += 1
        part_id, obj_id = next_id, next_id + 1
        next_id += 2
        rel_path = f"/3D/Objects/object_{file_idx}.model"
        v_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vc]
        t_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in ts]
        part_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<model unit="millimeter" xml:lang="en-US" '
            'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
            'requiredextensions="p">\n'
            ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
            ' <resources>\n'
            f'  <object id="{part_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
            '   <mesh>\n    <vertices>\n' + "\n".join(v_lines) + '\n    </vertices>\n'
            '    <triangles>\n' + "\n".join(t_lines) + '\n    </triangles>\n   </mesh>\n  </object>\n'
            ' </resources>\n</model>\n'
        )
        part_files.append((rel_path.lstrip("/"), part_xml.encode("utf-8")))
        model_rels_xml.append(
            f' <Relationship Target="{rel_path}" Id="rel-{file_idx}" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        )
        wrapper_objs_xml.append(
            f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n'
            f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
            '   </components>\n  </object>'
        )
        n_faces = int(len(ts))
        esc = xml_escape(name)
        ms_objects_xml.append(
            f'  <object id="{obj_id}">\n    <metadata key="name" value="{esc}"/>\n'
            '    <metadata key="extruder" value="1"/>\n'
            f'    <metadata face_count="{n_faces}"/>\n'
            f'    <part id="{part_id}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
            f'      <metadata key="name" value="{esc}.stl"/>\n'
            '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
            f'      <metadata key="source_file" value="{esc}.stl"/>\n'
            '      <metadata key="source_object_id" value="0"/>\n'
            '      <metadata key="source_volume_id" value="0"/>\n'
            f'      <metadata key="source_offset_x" value="{mid[0]:.5f}"/>\n'
            f'      <metadata key="source_offset_y" value="{mid[1]:.5f}"/>\n'
            f'      <metadata key="source_offset_z" value="{mid[2]:.5f}"/>\n'
            f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
            '    </part>\n  </object>'
        )
        cut_info_xml.append(f' <object id="{obj_id}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>')
        info = {"obj_id": obj_id, "half": half, "next_inst": 0}
        mesh_reg[stl_path] = info
        return info

    build_xml, ms_plates_xml, ms_assemble_xml = [], [], []
    fil_seq = {}
    ident = 100
    for p_idx, (pname, ox, oy, items) in enumerate(plates_def, start=1):
        insts_xml = []
        for stl_p, nm, cx, cy in items:
            mi = reg(stl_p, nm)
            oid = mi["obj_id"]
            iid = mi["next_inst"]
            mi["next_inst"] += 1
            ident += 11
            wx, wy, wz = ox + cx, oy + cy, mi["half"][2]
            build_xml.append(
                f'  <item objectid="{oid}" p:UUID="{uuid.uuid4()}" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" printable="1"/>'
            )
            insts_xml.append(
                f'    <model_instance>\n      <metadata key="object_id" value="{oid}"/>\n'
                f'      <metadata key="instance_id" value="{iid}"/>\n'
                f'      <metadata key="identify_id" value="{ident}"/>\n    </model_instance>'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{oid}" instance_id="{iid}" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" offset="0 0 0" />'
            )
        ms_plates_xml.append(
            f'  <plate>\n    <metadata key="plater_id" value="{p_idx}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(pname)}"/>\n'
            '    <metadata key="locked" value="false"/>\n'
            '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            + "\n".join(insts_xml) + '\n  </plate>'
        )
        fil_seq[f"plate_{p_idx}"] = {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}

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
        ' <metadata name="Title">Print Now H2S - 32mm Round x36 and Sampler</metadata>\n'
        ' <resources>\n' + "\n".join(wrapper_objs_xml) + '\n </resources>\n'
        f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(build_xml) + '\n </build>\n</model>\n'
    )
    minimal_si = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
        '  </header>\n</config>\n'
    )

    with tempfile.TemporaryDirectory(prefix="h2s_now_") as td:
        td_p = Path(td)
        staged = td_p / "staged.3mf"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
                ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
                ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
                ' <Default Extension="png" ContentType="image/png"/>\n'
                ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
            zf.writestr("_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
                ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
            zf.writestr("3D/3dmodel.model", model_xml)
            zf.writestr("3D/_rels/3dmodel.model.rels",
                '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
                + "\n".join(model_rels_xml) + '\n</Relationships>\n')
            for rp, pl in part_files:
                zf.writestr(rp, pl)
            zf.writestr("Metadata/project_settings.config", proj_bytes)
            zf.writestr("Metadata/model_settings.config",
                '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(ms_objects_xml) + "\n"
                + "\n".join(ms_plates_xml) + '\n  <assemble>\n' + "\n".join(ms_assemble_xml) + '\n  </assemble>\n</config>\n')
            zf.writestr("Metadata/slice_info.config", minimal_si)
            zf.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, separators=(",", ":")))
            zf.writestr("Metadata/cut_information.xml", '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + '\n</objects>\n')

        sliced = td_p / "sliced.3mf"
        r = subprocess.run([str(BAMBU_BIN), "--slice", "0", "--export-3mf", str(sliced), str(staged)], capture_output=True, text=True, timeout=180)
        assert r.returncode == 0 and sliced.exists(), f"H2S slice failed: {r.stderr[:800]}"

        with zipfile.ZipFile(sliced, "r") as zs:
            si = ET.fromstring(zs.read("Metadata/slice_info.config"))
            for idx, (sp, (pname, _, _, _)) in enumerate(zip(si.findall("plate"), plates_def), start=1):
                md = {m.attrib["key"]: m.attrib["value"] for m in sp.findall("metadata")}
                cnt = len([o for o in sp.findall("object") if o.attrib.get("skipped", "false") != "true"])
                sec = int(float(md.get("prediction", "0") or 0))
                h, m = divmod(sec // 60, 60)
                print(f"  [H2S P{idx}] {pname:30s} | count={cnt:2d} | weight={float(md.get('weight','0')):.1f}g | time={h}h {m:02d}m | outside={md.get('outside')} | sup={md.get('support_used')}")
                assert md.get("outside") == "false"

            ms_root = ET.fromstring(zs.read("Metadata/model_settings.config"))
            for pl_el, (pname, _, _, _) in zip(ms_root.findall("plate"), plates_def):
                nm_el = pl_el.find("metadata[@key='plater_name']")
                if nm_el is not None:
                    nm_el.attrib["value"] = pname
                gf_el = pl_el.find("metadata[@key='gcode_file']")
                if gf_el is not None:
                    gf_el.attrib["value"] = ""
            patched_ms = ET.tostring(ms_root, encoding="utf-8", xml_declaration=True)

            with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
                for item in zs.infolist():
                    fn = item.filename
                    if fn.endswith(".gcode") or fn.endswith(".gcode.md5") or (fn.startswith("Metadata/plate_") and fn.endswith(".json")):
                        continue
                    if fn == "Metadata/model_settings.config":
                        zout.writestr(item, patched_ms)
                    elif fn == "Metadata/slice_info.config":
                        zout.writestr(item, minimal_si)
                    else:
                        zout.writestr(item, zs.read(fn))

    print(f"-> SAVED NATIVE H2S 3MF: {out_3mf} ({out_3mf.stat().st_size/1024:.1f} KB)")
    return out_3mf


def main() -> int:
    build_h2s_print_now()
    for tmf in sorted(MWR_DIR.glob("*.3mf")):
        clear_gcode_refs_in_3mf(tmf)
    clear_gcode_refs_in_3mf(TRAYS_DIR / "02_movement_trays_a1_mini_proposal.3mf")
    return 0


if __name__ == "__main__":
    sys.exit(main())
