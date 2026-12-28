#!/usr/bin/env python3
"""
Step 2: Build ALL FIVE filled-plate MakerWorld .3mf profiles for
Universal Miniature Bases (Profiles A, B, C, D, E) + the Movement Trays
A1 Mini proposal .3mf, using:
  - 100% pure Standard Bambu presets (`0.20mm Standard @BBL P2S` / `@BBL A1M`,
    `Bambu PLA Basic @BBL P2S` / `@BBL A1M`, Black `#000000`, 2 walls, 15% grid,
    0 supports, no brim)
  - Native Bambu `<item>` multi-instance cloning with globally unique `part_id`
    and `object_id` per unique STL mesh (every single base is individually
    clickable, `islands == 1`, compact file size)
  - REAL Bambu Studio CLI slicing (`--slice 0 --export-3mf`) to verify every
    plate's exact object count, filament weight (g), print time, `outside=false`,
    and `support_used=false`.
"""

from __future__ import annotations

import datetime
import json
import math
import re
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
MODELS_ROOT = DRIVE_ROOT / "04_MakerWorld_Models"
SUITE_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
BASES_DIR = SUITE_DIR / "01_Universal_Miniature_Bases"
TRAYS_DIR = SUITE_DIR / "02_Parametric_Movement_Trays"

STL_DIR = BASES_DIR / "stls_rebuild_2026"
TRAY_STL_DIR = TRAYS_DIR / "stls_a1mini_2026"
MWR_DIR = BASES_DIR / "MakerWorld_Ready"

P2S_TEMPLATE_3MF = (
    MODELS_ROOT
    / "MW_01_EmberCore_Mage_Filigree_Bracer"
    / "04_Blender_Working"
    / "_Superseded_Tests"
    / "PreV3_EmberCore_Mage_Bracer_v1.3mf"
)
A1M_TEMPLATE_3MF = (
    MODELS_ROOT
    / "MW_92_Standing_Highland_Cow_And_Wooden_Fence"
    / "06_Bambu_3MF_Profile"
    / "Standing_Highland_Cow_And_Wooden_Fence_2Plate_A1Mini.3mf"
)

BAMBU_FORBIDDEN_NAME_RE = re.compile(r'[<>:/\\|?*"]')
META_JSON_KEYS = {
    "type", "name", "from", "instantiation", "inherits",
    "setting_id", "compatible_printers", "compatible_printers_condition",
    "compatible_prints", "compatible_prints_condition", "description", "url",
}


def sanitize_bambu_name(name: str) -> str:
    cleaned = str(name or "").replace(":", " -")
    cleaned = BAMBU_FORBIDDEN_NAME_RE.sub(" ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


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


def _overlay_resolved(ps: dict, resolved: dict) -> None:
    """Safely overlay resolved official BBL JSON keys matching existing schema types/lengths."""
    for k, v in resolved.items():
        if k in META_JSON_KEYS or k not in ps:
            continue
        cur = ps[k]
        if isinstance(cur, list):
            if isinstance(v, list):
                if len(cur) == 1 and len(v) >= 1:
                    ps[k] = [str(v[0])]
                elif len(v) == len(cur):
                    ps[k] = [str(x) for x in v]
            else:
                ps[k] = [str(v)] * len(cur)
        else:
            if isinstance(v, list) and v:
                ps[k] = str(v[0])
            elif not isinstance(v, (dict, list)):
                ps[k] = str(v)


def load_standard_project_settings(machine: str, plate_count: int) -> tuple[bytes, str]:
    """
    Build 100% pure Standard Bambu Studio `project_settings.config`
    (ZERO custom printer/filament presets, official Bambu PLA Basic Black,
    0.20mm Standard, 2 walls, 15% grid infill, 0 supports, no brim).
    """
    if machine == "256":
        tpl = P2S_TEMPLATE_3MF
        assert tpl.exists(), f"Missing P2S 1-slot template: {tpl}"
        with zipfile.ZipFile(tpl, "r") as zr:
            ps = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))
        # Overlay official resolved 0.20mm Standard @BBL P2S + Bambu PLA Basic @BBL P2S
        _overlay_resolved(ps, resolve_bbl_json("process", "0.20mm Standard @BBL P2S"))
        _overlay_resolved(ps, resolve_bbl_json("filament", "Bambu PLA Basic @BBL P2S"))
        ps["printer_model"] = "Bambu Lab P2S"
        ps["printer_settings_id"] = "Bambu Lab P2S 0.4 nozzle"
        ps["print_settings_id"] = "0.20mm Standard @BBL P2S"
        ps["printable_area"] = ["0x0", "256x0", "256x256", "0x256"]
        ps["printable_height"] = "256"
        ps["filament_settings_id"] = ["Bambu PLA Basic @BBL P2S"]
    elif machine == "180":
        tpl = A1M_TEMPLATE_3MF
        assert tpl.exists(), f"Missing A1M 1-slot template: {tpl}"
        with zipfile.ZipFile(tpl, "r") as zr:
            ps = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))
        # Overlay official resolved A1 mini machine + 0.20mm Standard @BBL A1M + Bambu PLA Basic @BBL A1M
        _overlay_resolved(ps, resolve_bbl_json("machine", "Bambu Lab A1 mini 0.4 nozzle"))
        _overlay_resolved(ps, resolve_bbl_json("process", "0.20mm Standard @BBL A1M"))
        _overlay_resolved(ps, resolve_bbl_json("filament", "Bambu PLA Basic @BBL A1M"))
        ps["printer_model"] = "Bambu Lab A1 mini"
        ps["printer_settings_id"] = "Bambu Lab A1 mini 0.4 nozzle"
        ps["print_settings_id"] = "0.20mm Standard @BBL A1M"
        ps["printable_area"] = ["0x0", "180x0", "180x180", "0x180"]
        ps["printable_height"] = "180"
        ps["filament_settings_id"] = ["Bambu PLA Basic @BBL A1M"]
    else:
        raise ValueError(f"Unknown machine {machine}")

    ver = str(ps.get("version", "02.08.02.61"))
    ps["curr_bed_type"] = "Textured PEI Plate"
    ps["filament_type"] = ["PLA"]
    ps["filament_vendor"] = ["Bambu Lab"]
    ps["filament_ids"] = ["GFA00"]
    ps["filament_density"] = ["1.26"]
    ps["filament_cost"] = ["19.99"]
    ps["filament_colour"] = ["#000000"]

    # Standard 0.20mm, 2 walls, 15% grid infill, zero supports, no brim
    ps["layer_height"] = "0.2"
    ps["initial_layer_print_height"] = "0.2"
    ps["wall_loops"] = "2"
    ps["top_shell_layers"] = "5"
    ps["bottom_shell_layers"] = "3"
    ps["sparse_infill_density"] = "15%"
    ps["sparse_infill_pattern"] = "grid"
    ps["enable_support"] = "0"
    ps["support_type"] = "tree(auto)"
    ps["support_on_build_plate_only"] = "1"
    ps["brim_type"] = "no_brim"
    ps["brim_width"] = "5"
    ps["enable_prime_tower"] = "0"
    ps["different_settings_to_system"] = ["brim_type", "", ""]

    n_pl = max(1, int(plate_count))
    if isinstance(ps.get("wipe_tower_x"), list) and ps["wipe_tower_x"]:
        ps["wipe_tower_x"] = [str(ps["wipe_tower_x"][0])] * n_pl
    if isinstance(ps.get("wipe_tower_y"), list) and ps["wipe_tower_y"]:
        ps["wipe_tower_y"] = [str(ps["wipe_tower_y"][0])] * n_pl

    return json.dumps(ps, indent=4).encode("utf-8"), ver


def compute_filled_plate_coords(
    w: float,
    h: float,
    bed: float,
    shape: str = "round",
    spacing: float = 3.0,
) -> list[tuple[float, float]]:
    """
    Pack identical (w x h) items to capacity on a `bed x bed` build plate.
    Respects safe outer margins AND clears the P1S/X1C front-left exclusion
    zone [0..18] x [0..28] on 256mm beds so every 256mm Bambu printer
    (P2S, P1S, X1C, A1) slices cleanly with zero warnings.
    """
    if bed >= 250.0:
        margin_xy = 6.0
        # 130mm round fits 2 diagonally with 15.5mm margins & 4.35mm gap!
        if shape == "round" and 125.0 <= w <= 135.0 and abs(w - h) < 0.5:
            return [(80.5, 175.5), (175.5, 80.5)]

        # 120x92 oval fits 2x2 = 4 cleanly (242.5 x 187 mm, Y_min=34.5 > 28)
        if shape == "oval" and 118.0 <= w <= 122.0 and 90.0 <= h <= 94.0:
            gap_x, gap_y = 2.5, 3.0
            span_x = 2 * w + gap_x
            span_y = 2 * h + gap_y
            x0 = 0.5 * (bed - span_x) + 0.5 * w
            y0 = 0.5 * (bed - span_y) + 0.5 * h
            return [
                (round(x0, 3), round(y0, 3)),
                (round(x0 + w + gap_x, 3), round(y0, 3)),
                (round(x0, 3), round(y0 + h + gap_y, 3)),
                (round(x0 + w + gap_x, 3), round(y0 + h + gap_y, 3)),
            ]

        # Standard generator-matched capacity on 256mm bed (bed_safe = 238 x 232)
        safe_x, safe_y = 238.0, 232.0
        cols = max(1, math.floor((safe_x + spacing) / (w + spacing)))
        rows = max(1, math.floor((safe_y + spacing) / (h + spacing)))

        gap = spacing
        span_x = cols * w + (cols - 1) * gap
        span_y = rows * h + (rows - 1) * gap

        x_start = 0.5 * (bed - span_x) + 0.5 * w
        y_start = 0.5 * (bed - span_y) + 0.5 * h
        min_x = x_start - 0.5 * w
        min_y = y_start - 0.5 * h

        # Clear P1S/X1C front-left exclusion zone [0..18] x [0..28]
        if min_x < 19.0 and min_y < 29.0:
            if 29.5 + span_y <= bed - margin_xy:
                y_start = 29.5 + 0.5 * h
            elif 19.5 + span_x <= bed - margin_xy:
                x_start = 19.5 + 0.5 * w
            else:
                gap = 2.5
                span_x = cols * w + (cols - 1) * gap
                span_y = rows * h + (rows - 1) * gap
                if 19.5 + span_x <= bed - margin_xy:
                    x_start = 19.5 + 0.5 * w
                    y_start = 0.5 * (bed - span_y) + 0.5 * h
                elif 29.5 + span_y <= bed - margin_xy:
                    x_start = 0.5 * (bed - span_x) + 0.5 * w
                    y_start = 29.5 + 0.5 * h

        pts = []
        for r in range(rows):
            for c in range(cols):
                pts.append((round(x_start + c * (w + gap), 3), round(y_start + r * (h + gap), 3)))
        return pts

    else:
        # 180x180 A1 Mini bed
        if w > 174.0 or h > 174.0:
            return []
        safe_x, safe_y = 168.0, 168.0
        cols = max(1, math.floor((safe_x + spacing) / (w + spacing))) if w <= safe_x else 1
        rows = max(1, math.floor((safe_y + spacing) / (h + spacing))) if h <= safe_y else 1
        gap = spacing
        span_x = cols * w + (cols - 1) * gap
        span_y = rows * h + (rows - 1) * gap
        x_start = 0.5 * (bed - span_x) + 0.5 * w
        y_start = 0.5 * (bed - span_y) + 0.5 * h
        pts = []
        for r in range(rows):
            for c in range(cols):
                pts.append((round(x_start + c * (w + gap), 3), round(y_start + r * (h + gap), 3)))
        return pts


def build_and_slice_profile(
    profile_key: str,
    title: str,
    machine: str,
    plates_def: list[dict],
    out_3mf: Path,
) -> dict:
    """
    Build native multi-plate Bambu Studio .3mf using true Bambu `<item>`
    multi-instance cloning (1 welded submodel per unique STL with globally
    unique `part_id` and `object_id`, N clickable `<item>`/`<model_instance>`
    entries per plate), slice EVERY plate via `bambu-studio.exe --slice 0`,
    verify exact slicer counts/weights/times/bounds, patch exact plate names,
    keep plate thumbnails, strip bulky gcode, and return full verified report.
    """
    assert BAMBU_BIN.exists(), f"Missing Bambu Studio CLI: {BAMBU_BIN}"
    bed = 256.0 if machine == "256" else 180.0
    plate_pitch = bed * 1.2  # 307.2 for 256mm, 216.0 for 180mm

    proj_bytes, bbl_ver = load_standard_project_settings(machine, plate_count=len(plates_def))
    today_str = datetime.date.today().isoformat()

    # Load and weld each unique STL ONCE with globally unique part_id & obj_id!
    mesh_registry: dict[Path, dict] = {}
    part_files: list[tuple[str, bytes]] = []
    model_rels_xml: list[str] = []
    wrapper_objs_xml: list[str] = []
    ms_objects_xml: list[str] = []
    cut_info_xml: list[str] = []

    next_id = 1
    file_idx = 0

    def register_unique_stl(stl_path: Path, base_obj_name: str) -> dict:
        nonlocal next_id, file_idx
        if stl_path in mesh_registry:
            return mesh_registry[stl_path]

        tm = trimesh.load(str(stl_path), force="mesh")
        vs_raw = np.asarray(tm.vertices, dtype=np.float64)
        ts_raw = np.asarray(tm.faces, dtype=np.int32)
        vq = np.round(vs_raw * 100000.0).astype(np.int64)
        uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
        vs = uniq_vq.astype(np.float64) / 100000.0
        ts = inv[ts_raw].astype(np.int32)
        keep = (ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])
        ts = ts[keep]
        bb_min = vs.min(axis=0)
        bb_max = vs.max(axis=0)
        mid = (
            0.5 * float(bb_min[0] + bb_max[0]),
            0.5 * float(bb_min[1] + bb_max[1]),
            0.5 * float(bb_min[2] + bb_max[2]),
        )
        half = (
            0.5 * float(bb_max[0] - bb_min[0]),
            0.5 * float(bb_max[1] - bb_min[1]),
            0.5 * float(bb_max[2] - bb_min[2]),
        )
        vc = vs - np.array(mid, dtype=np.float64)

        file_idx += 1
        part_id = next_id
        obj_id = next_id + 1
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
        wrapper_objs_xml.append(
            f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
            '   <components>\n'
            f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
            '   </components>\n'
            '  </object>'
        )

        clean_lbl = sanitize_bambu_name(base_obj_name)
        esc_lbl = xml_escape(clean_lbl)
        n_faces = int(len(ts))
        ms_objects_xml.append(
            f'  <object id="{obj_id}">\n'
            f'    <metadata key="name" value="{esc_lbl}"/>\n'
            '    <metadata key="extruder" value="1"/>\n'
            f'    <metadata face_count="{n_faces}"/>\n'
            f'    <part id="{part_id}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
            f'      <metadata key="name" value="{esc_lbl}.stl"/>\n'
            '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
            f'      <metadata key="source_file" value="{esc_lbl}.stl"/>\n'
            '      <metadata key="source_object_id" value="0"/>\n'
            '      <metadata key="source_volume_id" value="0"/>\n'
            f'      <metadata key="source_offset_x" value="{mid[0]:.5f}"/>\n'
            f'      <metadata key="source_offset_y" value="{mid[1]:.5f}"/>\n'
            f'      <metadata key="source_offset_z" value="{mid[2]:.5f}"/>\n'
            f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
            '    </part>\n'
            '  </object>'
        )
        cut_info_xml.append(
            f' <object id="{obj_id}">\n'
            '  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n'
            ' </object>'
        )

        info = {
            "obj_id": obj_id,
            "part_id": part_id,
            "mid": mid,
            "half": half,
            "n_faces": n_faces,
            "next_inst": 0,
        }
        mesh_registry[stl_path] = info
        return info

    build_xml: list[str] = []
    ms_plates_xml: list[str] = []
    ms_assemble_xml: list[str] = []
    fil_seq: dict[str, dict[str, list]] = {}

    identify_id = 100
    n_cols = max(2, int(math.ceil(math.sqrt(max(1, len(plates_def))))))
    expected_plate_counts: list[int] = []

    for p_idx, pdef in enumerate(plates_def):
        col = p_idx % n_cols
        row = p_idx // n_cols
        ox = col * plate_pitch
        oy = -row * plate_pitch

        plate_instances_xml: list[str] = []
        items = pdef["items"]  # list of (stl_path, obj_group_name, cx, cy)
        expected_plate_counts.append(len(items))

        for stl_path, obj_group_name, cx, cy in items:
            mi = register_unique_stl(stl_path, obj_group_name)
            hx, hy, hz = mi["half"]
            x0, x1, y0, y1 = cx - hx, cx + hx, cy - hy, cy + hy
            if x0 < 2.5 or x1 > bed - 2.5 or y0 < 2.5 or y1 > bed - 2.5:
                raise RuntimeError(
                    f"[{profile_key} P{p_idx+1}] OUT OF BOUNDS: {obj_group_name} X=[{x0:.1f},{x1:.1f}] Y=[{y0:.1f},{y1:.1f}] on {bed}mm bed"
                )

            obj_id = mi["obj_id"]
            inst_id = mi["next_inst"]
            mi["next_inst"] += 1
            identify_id += 11

            wx, wy, wz = ox + cx, oy + cy, hz
            build_xml.append(
                f'  <item objectid="{obj_id}" p:UUID="{uuid.uuid4()}" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" printable="1"/>'
            )
            plate_instances_xml.append(
                '    <model_instance>\n'
                f'      <metadata key="object_id" value="{obj_id}"/>\n'
                f'      <metadata key="instance_id" value="{inst_id}"/>\n'
                f'      <metadata key="identify_id" value="{identify_id}"/>\n'
                '    </model_instance>'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" instance_id="{inst_id}" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" offset="0 0 0" />'
            )

        p_name_init = sanitize_bambu_name(pdef["name_template"].format(count=len(items)))
        ms_plates_xml.append(
            '  <plate>\n'
            f'    <metadata key="plater_id" value="{p_idx + 1}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(p_name_init)}"/>\n'
            '    <metadata key="locked" value="false"/>\n'
            '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            + "\n".join(plate_instances_xml) + '\n'
            '  </plate>'
        )
        fil_seq[f"plate_{p_idx + 1}"] = {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}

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
        f' <metadata name="Title">{xml_escape(sanitize_bambu_name(title))}</metadata>\n'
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
    model_rels_doc = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(model_rels_xml) + '\n'
        '</Relationships>\n'
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n'
        '</Types>\n'
    )
    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        + "\n".join(ms_objects_xml) + '\n'
        + "\n".join(ms_plates_xml) + '\n'
        '  <assemble>\n'
        + "\n".join(ms_assemble_xml) + '\n'
        '  </assemble>\n'
        '</config>\n'
    )
    minimal_slice_info_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        '  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
        '  </header>\n'
        '</config>\n'
    )
    cut_info_doc = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + '\n</objects>\n'

    with tempfile.TemporaryDirectory(prefix=f"slice_{profile_key}_") as td:
        td_p = Path(td)
        staged = td_p / "staged.3mf"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            zf.writestr("[Content_Types].xml", ct_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("3D/3dmodel.model", model_xml)
            zf.writestr("3D/_rels/3dmodel.model.rels", model_rels_doc)
            for rel_p, payload in part_files:
                zf.writestr(rel_p, payload)
            zf.writestr("Metadata/project_settings.config", proj_bytes)
            zf.writestr("Metadata/model_settings.config", model_settings_xml)
            zf.writestr("Metadata/slice_info.config", minimal_slice_info_xml)
            zf.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, separators=(",", ":")))
            zf.writestr("Metadata/cut_information.xml", cut_info_doc)

        # REAL Bambu Studio CLI slicing across ALL plates (--slice 0)!
        sliced = td_p / "sliced.3mf"
        print(f"\n=== Slicing {profile_key}: {title} ({len(plates_def)} plates, {int(bed)}mm bed) ===")
        res = subprocess.run(
            [str(BAMBU_BIN), "--slice", "0", "--export-3mf", str(sliced), str(staged)],
            capture_output=True,
            text=True,
            timeout=360,
        )
        combo = (res.stdout or "") + "\n" + (res.stderr or "")
        if res.returncode != 0 or not sliced.exists():
            raise RuntimeError(f"Bambu CLI slice FAILED for {profile_key} (rc={res.returncode}):\n{combo[-1500:]}")
        if "invalid config" in combo.lower():
            raise RuntimeError(f"Bambu CLI reported invalid config for {profile_key}:\n{combo[-1500:]}")

        plate_telemetry: list[dict] = []
        with zipfile.ZipFile(sliced, "r") as zs:
            si_root = ET.fromstring(zs.read("Metadata/slice_info.config"))
            sliced_plates = si_root.findall("plate")
            assert len(sliced_plates) == len(plates_def), (
                f"{profile_key}: expected {len(plates_def)} sliced plates, got {len(sliced_plates)}"
            )

            for idx, (sp_el, pdef) in enumerate(zip(sliced_plates, plates_def), start=1):
                md = {m.attrib["key"]: m.attrib["value"] for m in sp_el.findall("metadata") if "key" in m.attrib}
                objs = sp_el.findall("object")
                active_objs = [o for o in objs if o.attrib.get("skipped", "false").lower() != "true"]
                actual_count = len(active_objs)
                outside = md.get("outside", "false").lower() == "true"
                support_used = md.get("support_used", "false").lower() == "true"
                weight_g = float(md.get("weight", "0") or 0)
                pred_sec = int(float(md.get("prediction", "0") or 0))
                mins = pred_sec // 60
                hrs, rem_m = divmod(mins, 60)
                time_str = f"{hrs}h {rem_m:02d}m" if hrs else f"{rem_m}m"

                assert not outside, f"{profile_key} Plate {idx} sliced OUTSIDE bed!"
                assert not support_used, f"{profile_key} Plate {idx} unexpectedly used supports!"
                assert weight_g > 1.0, f"{profile_key} Plate {idx} reported suspicious weight={weight_g}g!"
                assert actual_count == expected_plate_counts[idx - 1], (
                    f"{profile_key} Plate {idx}: placed {expected_plate_counts[idx - 1]}, slicer saw {actual_count}!"
                )

                final_plate_name = sanitize_bambu_name(pdef["name_template"].format(count=actual_count))
                rec = {
                    "plate_index": idx,
                    "plate_name": final_plate_name,
                    "size_label": pdef["size_label"],
                    "shape": pdef["shape"],
                    "actual_count": actual_count,
                    "weight_g": round(weight_g, 2),
                    "prediction_sec": pred_sec,
                    "time_str": time_str,
                    "outside": outside,
                    "support_used": support_used,
                }
                plate_telemetry.append(rec)
                print(
                    f"  [P{idx:02d}] {final_plate_name:32s} | count={actual_count:3d} | "
                    f"weight={weight_g:6.1f}g | time={time_str:7s} | outside={outside} | sup={support_used}"
                )

            # Re-patch exact plate names into Metadata/model_settings.config & keep clean Standard presets
            ms_root = ET.fromstring(zs.read("Metadata/model_settings.config"))
            ms_plates = ms_root.findall("plate")
            assert len(ms_plates) == len(plate_telemetry)
            for pl_el, rec in zip(ms_plates, plate_telemetry):
                nm_el = pl_el.find("metadata[@key='plater_name']")
                if nm_el is not None:
                    nm_el.attrib["value"] = rec["plate_name"]
                else:
                    ET.SubElement(pl_el, "metadata", {"key": "plater_name", "value": rec["plate_name"]})
            patched_ms = ET.tostring(ms_root, encoding="utf-8", xml_declaration=True)

            out_ps = json.loads(zs.read("Metadata/project_settings.config").decode("utf-8"))
            out_ps["filament_vendor"] = ["Bambu Lab"]
            out_ps["filament_ids"] = ["GFA00"]
            out_ps["filament_density"] = ["1.26"]
            out_ps["filament_cost"] = ["19.99"]
            out_ps["filament_colour"] = ["#000000"]
            out_ps["filament_type"] = ["PLA"]
            out_ps["filament_settings_id"] = [
                "Bambu PLA Basic @BBL P2S" if machine == "256" else "Bambu PLA Basic @BBL A1M"
            ]
            out_ps["print_settings_id"] = (
                "0.20mm Standard @BBL P2S" if machine == "256" else "0.20mm Standard @BBL A1M"
            )
            out_ps["layer_height"] = "0.2"
            out_ps["wall_loops"] = "2"
            out_ps["sparse_infill_density"] = "15%"
            out_ps["sparse_infill_pattern"] = "grid"
            out_ps["enable_support"] = "0"
            out_ps["brim_type"] = "no_brim"
            out_ps["different_settings_to_system"] = ["brim_type", "", ""]
            patched_ps = json.dumps(out_ps, indent=4).encode("utf-8")

            out_3mf.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
                for item in zs.infolist():
                    fn = item.filename
                    if fn.endswith(".gcode") or fn.endswith(".gcode.md5") or (fn.startswith("Metadata/plate_") and fn.endswith(".json")):
                        continue
                    if fn == "Metadata/model_settings.config":
                        zout.writestr(item, patched_ms)
                    elif fn == "Metadata/project_settings.config":
                        zout.writestr(item, patched_ps)
                    elif fn == "Metadata/slice_info.config":
                        zout.writestr(item, minimal_slice_info_xml)
                    else:
                        zout.writestr(item, zs.read(fn))

    # Post-strip round-trip verify with Bambu Studio CLI
    with tempfile.TemporaryDirectory() as tv:
        v_out = Path(tv) / "verify.3mf"
        rv = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(v_out), str(out_3mf)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert rv.returncode == 0 and v_out.exists(), f"Post-strip verify failed for {out_3mf.name}: {rv.stderr[:400]}"

    total_g = round(sum(p["weight_g"] for p in plate_telemetry), 1)
    size_kb = round(out_3mf.stat().st_size / 1024.0, 1)
    print(f"  -> SAVED {out_3mf.name} ({size_kb} KB | {len(plate_telemetry)} plates | total={total_g}g PLA Basic Black)")
    return {
        "profile_key": profile_key,
        "title": title,
        "file": out_3mf.name,
        "path": str(out_3mf),
        "size_kb": size_kb,
        "bed_mm": int(bed),
        "printer_settings_id": "Bambu Lab P2S 0.4 nozzle" if machine == "256" else "Bambu Lab A1 mini 0.4 nozzle",
        "print_settings_id": "0.20mm Standard @BBL P2S" if machine == "256" else "0.20mm Standard @BBL A1M",
        "filament_settings_id": "Bambu PLA Basic @BBL P2S" if machine == "256" else "Bambu PLA Basic @BBL A1M",
        "layer_height_mm": 0.20,
        "wall_loops": 2,
        "infill": "15% grid",
        "supports": False,
        "brim": "none",
        "plate_count": len(plate_telemetry),
        "total_weight_g": total_g,
        "plates": plate_telemetry,
    }


def make_filled_plate(stl_path: Path, size_label: str, shape: str, bed: float, name_template: str) -> dict | None:
    tm = trimesh.load(str(stl_path), force="mesh")
    w = float(tm.extents[0])
    h = float(tm.extents[1])
    coords = compute_filled_plate_coords(w, h, bed=bed, shape=shape, spacing=3.0)
    if not coords:
        return None
    slug = sanitize_bambu_name(size_label).replace(" ", "_")
    items = [(stl_path, slug, cx, cy) for cx, cy in coords]
    return {
        "size_label": size_label,
        "shape": shape,
        "name_template": name_template,
        "items": items,
    }


def main() -> int:
    MWR_DIR.mkdir(parents=True, exist_ok=True)
    all_reports: list[dict] = []

    # --- PROFILE A: Round Bases - Full Plates 256mm (+ Sampler as LAST plate) ---
    prof_a_plates = []
    for sz in ["25", "28.5", "32", "40", "50", "60", "65", "80", "90", "100", "130", "160"]:
        stl = STL_DIR / f"round_{sz.replace('.', '_')}mm_beveled.stl"
        prof_a_plates.append(
            make_filled_plate(stl, f"{sz}mm Round", "round", 256.0, f"{sz}mm Round x{{count}}")
        )
    # LAST PLATE: old 4-piece sampler, renamed "Sampler - one of each style"
    sampler_items = [
        (STL_DIR / "sampler_01_round_32mm_beveled.stl", "32mm_Beveled_Round", 95.0, 155.0),
        (STL_DIR / "sampler_02_round_40mm_lipped_arcs.stl", "40mm_Lipped_FiringArcs", 160.0, 155.0),
        (STL_DIR / "sampler_03_round_50mm_magnet_penny.stl", "50mm_Magnet_Penny_Underside", 95.0, 95.0),
        (STL_DIR / "sampler_04_hex_31_75mm_beveled.stl", "31_75mm_Beveled_Hex", 160.0, 95.0),
    ]
    prof_a_plates.append({
        "size_label": "4-Style Sampler (32/40/50/31.75 Hex)",
        "shape": "sampler",
        "name_template": "Sampler - one of each style",
        "items": sampler_items,
    })
    all_reports.append(
        build_and_slice_profile(
            "Profile_A",
            "Round Bases - Full Plates 256mm",
            "256",
            prof_a_plates,
            MWR_DIR / "01_Profile_A_Round_Bases_Full_Plates_256mm.3mf",
        )
    )

    # --- PROFILE B: Round Bases - A1 Mini Plates (180mm bed) ---
    prof_b_plates = []
    for sz in ["25", "28.5", "32", "40", "50", "60"]:
        stl = STL_DIR / f"round_{sz.replace('.', '_')}mm_beveled.stl"
        prof_b_plates.append(
            make_filled_plate(stl, f"{sz}mm Round", "round", 180.0, f"{sz}mm Round x{{count}}")
        )
    all_reports.append(
        build_and_slice_profile(
            "Profile_B",
            "Round Bases - A1 Mini Plates",
            "180",
            prof_b_plates,
            MWR_DIR / "02_Profile_B_Round_Bases_A1_Mini_180mm.3mf",
        )
    )

    # --- PROFILE C: Oval, Square & Hex - Full Plates 256mm ---
    osh_specs = [
        ("oval", "60x35", "60x35mm Oval", "oval_60x35mm_beveled.stl"),
        ("oval", "75x42", "75x42mm Oval", "oval_75x42mm_beveled.stl"),
        ("oval", "90x52", "90x52mm Oval", "oval_90x52mm_beveled.stl"),
        ("oval", "105x70", "105x70mm Oval", "oval_105x70mm_beveled.stl"),
        ("oval", "120x92", "120x92mm Oval", "oval_120x92mm_beveled.stl"),
        ("oval", "170x105", "170x105mm Oval", "oval_170x105mm_beveled.stl"),
        ("square", "20", "20mm Square", "square_20mm_beveled.stl"),
        ("square", "25", "25mm Square", "square_25mm_beveled.stl"),
        ("square", "30", "30mm Square", "square_30mm_beveled.stl"),
        ("square", "40", "40mm Square", "square_40mm_beveled.stl"),
        ("square", "50", "50mm Square", "square_50mm_beveled.stl"),
        ("hex", "32", "32mm Hex", "hex_32mm_beveled.stl"),
    ]
    prof_c_plates = [
        make_filled_plate(STL_DIR / fn, lbl, sh, 256.0, f"{lbl} x{{count}}")
        for sh, _, lbl, fn in osh_specs
    ]
    all_reports.append(
        build_and_slice_profile(
            "Profile_C",
            "Oval, Square & Hex - Full Plates 256mm",
            "256",
            prof_c_plates,
            MWR_DIR / "03_Profile_C_Oval_Square_Hex_Full_Plates_256mm.3mf",
        )
    )

    # --- PROFILE D: Oval, Square & Hex - A1 Mini Plates (180mm bed) ---
    prof_d_plates = []
    for sh, _, lbl, fn in osh_specs:
        pl = make_filled_plate(STL_DIR / fn, lbl, sh, 180.0, f"{lbl} x{{count}}")
        if pl is not None:
            prof_d_plates.append(pl)
    all_reports.append(
        build_and_slice_profile(
            "Profile_D",
            "Oval, Square & Hex - A1 Mini Plates",
            "180",
            prof_d_plates,
            MWR_DIR / "04_Profile_D_Oval_Square_Hex_A1_Mini_180mm.3mf",
        )
    )

    # --- PROFILE E: Magnet Bases - Full Plates 256mm (5x2mm pockets, auto layout) ---
    mag_specs = [
        ("round", "25mm Round 5x2 Mag", "round_25mm_mag5x2.stl"),
        ("round", "28.5mm Round 5x2 Mag", "round_28_5mm_mag5x2.stl"),
        ("round", "32mm Round 5x2 Mag", "round_32mm_mag5x2.stl"),
        ("round", "40mm Round 5x2 Mag", "round_40mm_mag5x2.stl"),
        ("round", "50mm Round 5x2 Mag", "round_50mm_mag5x2.stl"),
        ("round", "60mm Round 5x2 Mag", "round_60mm_mag5x2.stl"),
        ("oval", "60x35mm Oval 5x2 Mag", "oval_60x35mm_mag5x2.stl"),
        ("oval", "90x52mm Oval 5x2 Mag", "oval_90x52mm_mag5x2.stl"),
    ]
    prof_e_plates = [
        make_filled_plate(STL_DIR / fn, lbl, sh, 256.0, f"{lbl} x{{count}}")
        for sh, lbl, fn in mag_specs
    ]
    all_reports.append(
        build_and_slice_profile(
            "Profile_E",
            "Magnet Bases - Full Plates 256mm",
            "256",
            prof_e_plates,
            MWR_DIR / "05_Profile_E_Magnet_Bases_5x2_Full_Plates_256mm.3mf",
        )
    )

    # --- BONUS PROPOSAL (Deliverable 4): Movement Trays A1 Mini 180mm Plates ---
    tray_plates = [
        {
            "size_label": "32mm Round 5x2 Grid Tray",
            "shape": "tray",
            "name_template": "32mm Round 5x2 Grid x{count}",
            "items": [
                (TRAY_STL_DIR / "tray_32mm_round_5x2_grid.stl", "32mm_Round_5x2_Grid", 90.0, 52.0),
                (TRAY_STL_DIR / "tray_32mm_round_5x2_grid.stl", "32mm_Round_5x2_Grid", 90.0, 128.0),
            ],
        },
        {
            "size_label": "25mm Round 5x2 Grid + Magnets",
            "shape": "tray",
            "name_template": "25mm Round 5x2 Magnet x{count}",
            "items": [
                (TRAY_STL_DIR / "tray_25mm_round_5x2_grid_mag.stl", "25mm_Round_5x2_Mag", 90.0, 58.0),
                (TRAY_STL_DIR / "tray_25mm_round_5x2_grid_mag.stl", "25mm_Round_5x2_Mag", 90.0, 122.0),
            ],
        },
        {
            "size_label": "25mm Square 5x2 Open Back",
            "shape": "tray",
            "name_template": "25mm Square 5x2 Open Back x{count}",
            "items": [
                (TRAY_STL_DIR / "tray_25mm_square_5x2_openback.stl", "25mm_Sq_5x2_OpenBack", 90.0, 59.0),
                (TRAY_STL_DIR / "tray_25mm_square_5x2_openback.stl", "25mm_Sq_5x2_OpenBack", 90.0, 121.0),
            ],
        },
        {
            "size_label": "20mm Square 5x2 Spaced 25mm",
            "shape": "tray",
            "name_template": "20mm Sq Spaced 25mm x{count}",
            "items": [
                (TRAY_STL_DIR / "tray_20mm_square_5x2_spaced25.stl", "20mm_Sq_Spaced25", 90.0, 61.0),
                (TRAY_STL_DIR / "tray_20mm_square_5x2_spaced25.stl", "20mm_Sq_Spaced25", 90.0, 119.0),
            ],
        },
        {
            "size_label": "32mm Round 4x2 Staggered",
            "shape": "tray",
            "name_template": "32mm Round 4x2 Staggered x{count}",
            "items": [
                (TRAY_STL_DIR / "tray_32mm_round_4x2_staggered.stl", "32mm_Round_4x2_Stag", 90.0, 53.0),
                (TRAY_STL_DIR / "tray_32mm_round_4x2_staggered.stl", "32mm_Round_4x2_Stag", 90.0, 127.0),
            ],
        },
    ]
    all_reports.append(
        build_and_slice_profile(
            "Movement_Trays_A1M",
            "Movement Trays - A1 Mini Plates",
            "180",
            tray_plates,
            TRAYS_DIR / "02_movement_trays_a1_mini_proposal.3mf",
        )
    )

    rep_path = MWR_DIR / "slicer_verified_plate_counts.json"
    rep_path.write_text(json.dumps(all_reports, indent=2), encoding="utf-8")
    print(f"\nALL 6 PROFILES BUILT & SLICED BY BAMBU STUDIO CLI! Report -> {rep_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
