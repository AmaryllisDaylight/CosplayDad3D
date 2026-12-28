#!/usr/bin/env python3
"""
Stage 6 Champion Packager — Evangelion Interface Headsets (`MW_311A` Rei & `MW_311B` Asuka)
===========================================================================================
Exports converged AutoLab Champion (`R03`) Left + Right mirrored pairs into Google Drive:
  1. `05_Final_STL_Under500k/`:
       - `01_MultiPart_ZeroWaste/` (Separated-by-Color snap/glue assembly, 0.20mm Goldilocks slip)
       - `02_AMS_SubParts_Flush/`  (0.00mm flush multi-color sub-bodies for AMS/MMU)
       - `03_Monolithic_PaintReady/` (Single-piece Left & Right pair for resin or painting)
  2. `06_Bambu_3MF_Profile/`:
       - `<id>_MultiPart_ZeroWaste_Bambu_P2S.3mf` (Canonical `pack_3mf`, 0.12mm High Quality,
         color-grouped plates, 0 failures in strict `plate_audit` + 3D PlateAudit sheet!)
       - `<id>_AMS_PreColored_Unibody_Bambu_P2S.3mf` (True pre-colored multi-extruder Bambu AMS
         `.3mf` where Left & Right clips are single unified multi-material objects!)
  3. `01_4Pose_Turnarounds/`:
       - Multi-color Cycles studio showcase board (Assembled Hero Pair + Exploded Assembly!)
  4. `build_summary.json` (Measured extents, volumes, PLA mass, watertight & QA verdicts)

Usage:
    python labs/active/evangelion_interface_headsets/pack_eva_deliverables.py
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

import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw

# Allow sibling import
THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import build_eva_headsets as bh
from cosplaydad.cad import bambu_thumbnails, plate_audit
from cosplaydad.cad.geom_utils import mirror_x
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.pack_3mf import PLATE_PRESETS, QUALITY_PROFILES, pack_plates
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_blender_exe, find_drive_root, find_workspace_root


# ==============================================================================
# Native Multi-Extruder Pre-Colored Bambu Studio AMS `.3mf` Builder
# ==============================================================================
def build_native_ams_unibody_3mf(
    ams_objects: Sequence[Dict[str, Any]],
    filaments: Sequence[str],
    out_3mf: Path,
    title: str,
    plate_name: str = "Plate 1 - Pre-Colored AMS Unibody Pair",
    quality: str = "high_012",
) -> Path:
    """
    Build a true pre-colored Bambu Studio multi-material AMS `.3mf` where each wearable clip
    is ONE clickable `<object>` composed of multiple flush `<component>` color sub-parts, each
    assigned its own `<metadata key="extruder" value="1|2|3"/>` slot in `model_settings.config`.
    """
    fr_dir = find_workspace_root() / "scripts" / "franchises"
    if str(fr_dir) not in sys.path:
        sys.path.insert(0, str(fr_dir))
    import build_mw100_bambu_3mf as bm  # type: ignore

    bambu_bin = Path(bm.BAMBU_BIN)
    assert bambu_bin.exists(), f"Bambu Studio CLI not found: {bambu_bin}"

    proj_overrides = dict(QUALITY_PROFILES[quality])
    proj_overrides.update({
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
        "brim_type": "outer_only",
        "brim_width": "5",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "enable_prime_tower": "1",
    })
    proj_bytes, bbl_ver = bm.load_bambu_p2s_settings_template(
        list(filaments),
        any_supports=True,
        plate_count=1,
        project_overrides=proj_overrides,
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
    identify_id = 200

    for obj_spec in ams_objects:
        obj_name = bm.sanitize_bambu_name(obj_spec["name"])
        cx, cy = float(obj_spec["x"]), float(obj_spec["y"])
        subparts = obj_spec["subparts"]  # list of (stl_path, sub_name, extruder_1based)

        # Load all subparts in their shared common coordinate frame so they lock flush!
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
        identify_id += 13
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
                f'      <metadata key="source_object_id" value="0"/>\n'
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
            f'    <metadata key="extruder" value="1"/>\n'
            '    <metadata key="enable_support" value="1"/>\n'
            '    <metadata key="support_type" value="tree(auto)"/>\n'
            '    <metadata key="support_on_build_plate_only" value="1"/>\n'
            '    <metadata key="brim_type" value="outer_only"/>\n'
            '    <metadata key="brim_width" value="5"/>\n'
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
    with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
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

    # Validate cleanly via Bambu Studio CLI load & re-export test in temp dir!
    with tempfile.TemporaryDirectory(prefix="ams_validate_") as tmp:
        chk_out = Path(tmp) / "validated.3mf"
        res = subprocess.run(
            [str(bambu_bin), "--export-3mf", str(chk_out), str(out_3mf)],
            capture_output=True, text=True, timeout=90,
        )
        if res.returncode != 0 or not chk_out.is_file():
            raise RuntimeError(f"Bambu Studio CLI failed to validate AMS 3MF ({res.returncode}): {res.stderr[:400]}")
        print(f"  [BAMBU CLI VALIDATED] {out_3mf.name} -> clean load & export ({chk_out.stat().st_size//1024} KB)")

    # Inject crisp 3D color thumbnails into the AMS .3mf too
    try:
        bambu_thumbnails.inject_thumbnails(out_3mf)
    except Exception as exc:
        print(f"  [WARN] Thumbnail injection skipped on AMS 3MF: {exc}")

    return out_3mf


# ==============================================================================
# Multi-Color Blender Cycles Studio Hero + Exploded Assembly Renderer
# ==============================================================================
def render_multicolor_showcase(
    char: str,
    ams_dir: Path,
    out_jpg: Path,
    title: str,
) -> Path:
    """
    Render a 2x2 multi-color studio Cycles showcase in Blender 5.2 under `acquire_blender_gpu_lock()`:
      [TL] Assembled Left + Right Pair (Hero 3/4)
      [TR] Assembled Dorsal Top-Down View (Exact Canon Read)
      [BL] Exploded Multi-Color Assembly (Shows Zero-Waste Snap-Fit Architecture!)
      [BR] Underside Mounting Bay & Side Profile (Shows French Barrette Bosses + Skull Arch)
    """
    blender_bin = Path(find_blender_exe())
    if char == "rei":
        # (filename, rgba, metallic, roughness, explode_dz, explode_dy)
        parts_cfg = [
            ("AMS_01_Front_Crown_White_R_mm.stl", (0.94, 0.94, 0.93, 1.0), 0.02, 0.20, 14.0, -4.0),
            ("AMS_02_Rear_Tail_White_R_mm.stl", (0.94, 0.94, 0.93, 1.0), 0.02, 0.20, 14.0, 11.0),
            ("AMS_03_Inner_Chassis_Black_R_mm.stl", (0.04, 0.045, 0.055, 1.0), 0.05, 0.42, 0.0, 0.0),
            ("AMS_04_Parabolic_Dish_Silver_R_mm.stl", (0.76, 0.79, 0.84, 1.0), 0.85, 0.18, 32.0, -5.0),
        ]
    else:
        parts_cfg = [
            ("AMS_01_Lower_Nose_Red_R_mm.stl", (0.74, 0.045, 0.055, 1.0), 0.04, 0.18, 12.0, -10.0),
            ("AMS_02_Upper_Crown_Tail_Red_R_mm.stl", (0.74, 0.045, 0.055, 1.0), 0.04, 0.18, 16.0, 6.0),
            ("AMS_03_Inner_Chassis_Black_R_mm.stl", (0.04, 0.045, 0.055, 1.0), 0.05, 0.42, 0.0, 0.0),
        ]

    with tempfile.TemporaryDirectory(prefix="eva_showcase_") as tmp:
        tmp_p = Path(tmp)
        spec_json = tmp_p / "spec.json"
        spec_json.write_text(json.dumps({
            "ams_dir": str(ams_dir),
            "out_dir": str(tmp_p),
            "parts": parts_cfg,
        }), encoding="utf-8")

        bscript = tmp_p / "render_showcase.py"
        bscript.write_text(r'''
import bpy, json, math
from pathlib import Path
from mathutils import Vector

spec = json.loads(Path(r"''' + str(spec_json) + r'''").read_text(encoding="utf-8"))
ams_dir = Path(spec["ams_dir"])
out_dir = Path(spec["out_dir"])
parts = spec["parts"]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"
prefs.get_devices()
for d in prefs.devices:
    d.use = True
scene.cycles.device = "GPU"
scene.cycles.samples = 40
scene.cycles.use_denoising = True
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.view_settings.view_transform = "AgX"

# Clean studio dark slate background
world = bpy.data.worlds.new("Studio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.045, 0.052, 0.068, 1.0)
bg.inputs["Strength"].default_value = 0.65

def add_area_light(name, loc, target, energy, size, color=(1,1,1)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    d = Vector(target) - Vector(loc)
    lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

add_area_light("Key", (-120, -110, 155), (0, 0, 14), 52000, 120, (1.0, 0.98, 0.95))
add_area_light("Fill", (130, -80, 90), (0, 0, 14), 22000, 140, (0.86, 0.92, 1.0))
add_area_light("Rim", (20, 140, 120), (0, 0, 14), 32000, 110, (0.95, 0.97, 1.0))

def make_mat(name, rgba, met, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = met
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs and met < 0.2 and rough < 0.25:
        bsdf.inputs["Coat Weight"].default_value = 0.45
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    return m

def import_stl(path, mat, loc=(0,0,0), rot=(0,0,0), mirror=False):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    # Preserve razor-sharp machined panel seam creases & dish bores without Phong shading ripples!
    es = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es.use_edge_angle = True
    es.split_angle = math.radians(32.0)
    if mirror:
        obj.scale = (-1.0, 1.0, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    obj.location = loc
    obj.rotation_euler = rot
    return obj

mats = [make_mat(f"Mat_{i}", p[1], p[2], p[3]) for i, p in enumerate(parts)]

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 68.0
cam = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

def aim_cam(loc, target):
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

def clear_meshes():
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)

# Subtle matte studio pedestal floor
def add_floor(z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, z))
    fl = bpy.context.active_object
    m = make_mat("Floor", (0.035, 0.04, 0.052, 1.0), 0.0, 0.72)
    fl.data.materials.append(m)

# 1. Hero 3/4 Pair (Left + Right angled naturally!)
clear_meshes(); add_floor(-0.1)
for i, p in enumerate(parts):
    fp = ams_dir / p[0]
    import_stl(fp, mats[i], loc=(-27, 0, 0), rot=(0, 0, math.radians(-12)), mirror=True)
    import_stl(fp, mats[i], loc=( 27, 0, 0), rot=(0, 0, math.radians( 12)), mirror=False)
aim_cam((0, -145, 108), (0, 2, 12))
scene.render.filepath = str(out_dir / "v1_hero_pair.png")
bpy.ops.render.render(write_still=True)

# 2. Dorsal Top-Down Pair
aim_cam((0, -14, 175), (0, 0, 12))
scene.render.filepath = str(out_dir / "v2_top_pair.png")
bpy.ops.render.render(write_still=True)

# 3. Exploded Multi-Color Zero-Waste Assembly (Single Master Pod)
clear_meshes(); add_floor(-0.1)
for i, p in enumerate(parts):
    fp = ams_dir / p[0]
    import_stl(fp, mats[i], loc=(0, p[5], p[4]), rot=(0, 0, 0), mirror=False)
aim_cam((105, -92, 82), (0, 2, 22))
scene.render.filepath = str(out_dir / "v3_exploded.png")
bpy.ops.render.render(write_still=True)

# 4. Side Profile + Tilted Underside Clip-Through Bridge Bay
clear_meshes(); add_floor(-0.1)
for i, p in enumerate(parts):
    fp = ams_dir / p[0]
    # Front: clean side profile upright
    import_stl(fp, mats[i], loc=(0, -24, 0), rot=(0, 0, math.radians(90)), mirror=False)
    # Rear: tilted upside-down facing camera to clearly reveal twin clip-through bridges & M2 bosses!
    import_stl(fp, mats[i], loc=(0,  18, 22), rot=(math.radians(145), 0, math.radians(90)), mirror=False)
aim_cam((0, -145, 92), (0, -2, 13))
scene.render.filepath = str(out_dir / "v4_side_under.png")
bpy.ops.render.render(write_still=True)

# 5. Macro Close-Up of Machined Seam Edge (verify butter-smooth zero-jaggy edge!)
clear_meshes(); add_floor(-0.1)
for i, p in enumerate(parts):
    fp = ams_dir / p[0]
    import_stl(fp, mats[i], loc=(0, 0, 0), rot=(0, 0, 0), mirror=False)
aim_cam((28, -58, 36), (0, -16, 15))
scene.render.filepath = str(out_dir / "m1_seam_macro.png")
bpy.ops.render.render(write_still=True)

# 6. Macro Close-Up of Exploded Pegged Dish (Rei) / Exploded Visor Seam (Asuka)
clear_meshes(); add_floor(-0.1)
for i, p in enumerate(parts):
    fp = ams_dir / p[0]
    import_stl(fp, mats[i], loc=(0, p[5], p[4]), rot=(0, 0, 0), mirror=False)
aim_cam((68, -62, 54), (0, -6, 26))
scene.render.filepath = str(out_dir / "m2_exploded_macro.png")
bpy.ops.render.render(write_still=True)

# 7. Macro Direct Underside View (Twin Clip-Through Bridges + M2 Screw Bosses — bright interior fill!)
clear_meshes()
# Bright interior underside inspection light so black clip bridges read crystal clear!
add_area_light("UnderFill", (0, -40, 140), (0, 0, 16), 75000, 90, (1.0, 1.0, 1.0))
for i, p in enumerate(parts):
    fp = ams_dir / p[0]
    # Use dark satin charcoal on Black Core for underside inspection readability
    mat_use = mats[i]
    if "Black" in p[0]:
        mat_use = make_mat(f"CharcoalInspect_{i}", (0.14, 0.15, 0.17, 1.0), 0.05, 0.35)
    import_stl(fp, mat_use, loc=(0, 0, 29), rot=(math.radians(180), 0, 0), mirror=False)
aim_cam((22, -44, 108), (0, 0, 22))
scene.render.filepath = str(out_dir / "m3_underside_macro.png")
bpy.ops.render.render(write_still=True)

# 8. Low-Angle Underside Tunnel Check (shows the 2.8mm slide-through gap beneath both bridges!)
aim_cam((62, -62, 46), (0, 0, 22))
scene.render.filepath = str(out_dir / "m4_tunnel_angle.png")
bpy.ops.render.render(write_still=True)
''', encoding="utf-8")

        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [str(blender_bin), "--background", "--python", str(bscript)],
                capture_output=True, text=True, timeout=240,
            )
            if res.returncode != 0:
                raise RuntimeError(f"Blender showcase render failed: {res.stderr[-500:]}")

        def _compose_2x2(tile_list, dst_path, board_title):
            tw, th = 720, 720
            hdr = 52
            lbl_h = 34
            canvas = Image.new("RGB", (2 * tw, hdr + 2 * (th + lbl_h)), (20, 23, 28))
            draw = ImageDraw.Draw(canvas)
            draw.rectangle([0, 0, canvas.width, hdr], fill=(30, 34, 42))
            draw.text((22, 16), board_title, fill=(245, 245, 245))
            for idx, (lbl, tp) in enumerate(tile_list):
                r, c = divmod(idx, 2)
                x0 = c * tw
                y0 = hdr + r * (th + lbl_h)
                im = Image.open(tp).convert("RGB").resize((tw, th), Image.LANCZOS)
                draw.rectangle([x0, y0, x0 + tw - 1, y0 + lbl_h], fill=(36, 40, 48))
                draw.text((x0 + 14, y0 + 9), lbl, fill=(230, 235, 242))
                canvas.paste(im, (x0, y0 + lbl_h))
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            canvas.save(dst_path, quality=94)

        _compose_2x2(
            [
                ("1. ASSEMBLED HERO PAIR (3/4 STUDIO)", tmp_p / "v1_hero_pair.png"),
                ("2. CANON DORSAL TOP-DOWN VIEW", tmp_p / "v2_top_pair.png"),
                ("3. EXPLODED ZERO-WASTE MULTI-COLOR ASSEMBLY", tmp_p / "v3_exploded.png"),
                ("4. SIDE PROFILE & UNDERSIDE CLIP-THROUGH BAY", tmp_p / "v4_side_under.png"),
            ],
            out_jpg,
            title,
        )
        macro_jpg = out_jpg.with_name(out_jpg.stem.replace("MultiColor_Studio_Showcase", "Macro_Seam_Peg_And_ClipBay") + ".jpg")
        _compose_2x2(
            [
                ("1. 4x SEAM EDGE MACRO (SMOOTHNESS CHECK)", tmp_p / "m1_seam_macro.png"),
                ("2. EXPLODED PEGGED DISH / SEAM DETAIL", tmp_p / "m2_exploded_macro.png"),
                ("3. UNDERSIDE TWIN CLIP-THROUGH BRIDGES & M2 BOSSES", tmp_p / "m3_underside_macro.png"),
                ("4. LOW-ANGLE SLIDE-THROUGH CLIP TUNNEL CHECK", tmp_p / "m4_tunnel_angle.png"),
            ],
            macro_jpg,
            title.replace("3D CAD PREVIEW", "MACRO ENGINEERING VERIFICATION"),
        )
        print(f"  [SHOWCASE RENDER] {out_jpg}")
        print(f"  [MACRO VERIFY]    {macro_jpg}")
        return out_jpg


# ==============================================================================
# Main Stage 6 Packaging Orchestrator
# ==============================================================================
def package_character(char: str, round_id: str = "R03") -> Dict[str, Any]:
    cfg = bh.make_rei_config(round_id) if char == "rei" else bh.make_asuka_config(round_id)
    drive_root = find_drive_root()
    mw_dir = drive_root / "04_MakerWorld_Models" / cfg.mw_folder
    stl_root = mw_dir / "05_Final_STL_Under500k"
    mp_out = stl_root / "01_MultiPart_ZeroWaste"
    ams_out = stl_root / "02_AMS_SubParts_Flush"
    mono_out = stl_root / "03_Monolithic_PaintReady"
    tmf_dir = mw_dir / "06_Bambu_3MF_Profile"
    turn_dir = mw_dir / "01_4Pose_Turnarounds"
    for d in (mp_out, ams_out, mono_out, tmf_dir, turn_dir):
        d.mkdir(parents=True, exist_ok=True)

    print(f"\n==================================================================")
    print(f"  STAGE 6 HANDOFF PACKAGING: {cfg.asset_id} (Champion {round_id})")
    print(f"==================================================================")
    kit = bh.build_headset_kit(cfg)

    def _bed_center(m: mf.Manifold) -> mf.Manifold:
        bb = m.bounding_box()
        return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    # 1. Export Left & Right Mirrored Pairs (MultiPart, AMS Flush, Monolithic) + Watertight Audit!
    mp_files: Dict[str, Path] = {}
    qa_report: Dict[str, Any] = {}
    for pname, pm_r in kit["multipart_master"].items():
        pm_l = _bed_center(mirror_x(pm_r))
        for side, m_s in (("L", pm_l), ("R", pm_r)):
            fn = f"{pname}_{side}_mm.stl"
            fp = mp_out / fn
            export_binary_stl_from_manifold(m_s, fp)
            qa = audit_prop_stl(fp, height_range_mm=(1.0, 200.0), min_depth_mm=1.0)
            assert qa["is_closed_manifold"] and qa["islands"] == 1 and qa["surface_clean"], f"QA FAIL on {fn}: {qa}"
            mp_files[f"{pname}_{side}"] = fp
            qa_report[fn] = {
                "closed": qa["is_closed_manifold"], "islands": qa["islands"],
                "cliff_pct": qa["cliff_area_pct"], "dims_mm": qa["dims_mm"], "vol_cm3": qa["volume_cm3"],
            }
            print(f"  [STL-MP]   {fn:38s} | 0/0/0/1 PASS | cliff={qa['cliff_area_pct']:.2f}% | dims={qa['dims_mm']}")

    ams_files_L: List[Tuple[Path, str, int]] = []
    ams_files_R: List[Tuple[Path, str, int]] = []
    # Map AMS part prefix -> 1-based extruder slot
    for pname, pm_r in kit["ams_master"].items():
        if "Black" in pname:
            slot = 2
        elif "Silver" in pname:
            slot = 3
        else:
            slot = 1
        # Mirror across X while preserving the EXACT shared common AMS bounding-box origin!
        pm_l = mirror_x(pm_r)
        for side, m_s, target_list in (("L", pm_l, ams_files_L), ("R", pm_r, ams_files_R)):
            fn = f"{pname}_{side}_mm.stl"
            fp = ams_out / fn
            export_binary_stl_from_manifold(m_s, fp)
            qa = audit_prop_stl(fp, height_range_mm=(1.0, 200.0), min_depth_mm=1.0)
            assert qa["is_closed_manifold"] and qa["islands"] == 1, f"AMS QA FAIL on {fn}: {qa}"
            target_list.append((fp, f"{pname}_{side}", slot))

    mono_r = kit["eval_bed"]
    mono_l = _bed_center(mirror_x(mono_r))
    for side, m_s in (("L", mono_l), ("R", mono_r)):
        fn = f"{cfg.asset_id}_Monolithic_PaintReady_{side}_mm.stl"
        fp = mono_out / fn
        export_binary_stl_from_manifold(m_s, fp)
        qa = audit_prop_stl(fp, height_range_mm=(10.0, 200.0))
        assert qa["is_closed_manifold"] and qa["islands"] == 1 and qa["surface_clean"], f"MONO QA FAIL on {fn}: {qa}"
        print(f"  [STL-MONO] {fn:52s} | 0/0/0/1 PASS | dims={qa['dims_mm']}")

    # 2. Pack Primary Multi-Part Zero-Waste Bambu P2S `.3mf` (`0.12mm High Quality`, strict `plate_audit`!)
    ov_shell_sup = {
        "brim_type": "outer_only",
        "brim_width": "5",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
    }
    ov_flat_zero = {
        **PLATE_PRESETS["zero_support"],
        "wall_loops": "4",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "rectilinear",
    }

    if char == "rei":
        filaments = ["#F4F4F2", "#1E2229", "#C4C9D0"]  # 1: White, 2: Matte Black, 3: Silk Silver
        plates = [
            (
                "Plate 1 - Outer White Armor Shells Left and Right",
                "#F4F4F2",
                1,
                [
                    (mp_files["01_Front_Crown_White_L"], "01A_Rei_Front_Crown_White_L", 92.0, 92.0, ov_shell_sup, 1, "#F4F4F2"),
                    (mp_files["01_Front_Crown_White_R"], "01B_Rei_Front_Crown_White_R", 164.0, 92.0, ov_shell_sup, 1, "#F4F4F2"),
                    (mp_files["02_Rear_Tail_White_L"], "02A_Rei_Rear_Tail_White_L", 92.0, 170.0, ov_shell_sup, 1, "#F4F4F2"),
                    (mp_files["02_Rear_Tail_White_R"], "02B_Rei_Rear_Tail_White_R", 164.0, 170.0, ov_shell_sup, 1, "#F4F4F2"),
                ],
            ),
            (
                "Plate 2 - Matte Black Inner Chassis Cores and Seam",
                "#1E2229",
                2,
                [
                    (mp_files["03_Inner_Chassis_Core_Black_L"], "03A_Rei_Inner_Chassis_Black_L", 94.0, 128.0, ov_shell_sup, 2, "#1E2229"),
                    (mp_files["03_Inner_Chassis_Core_Black_R"], "03B_Rei_Inner_Chassis_Black_R", 162.0, 128.0, ov_shell_sup, 2, "#1E2229"),
                ],
            ),
            (
                "Plate 3 - Metallic Silver Parabolic Dish Inserts Zero Supports",
                "#C4C9D0",
                3,
                [
                    (mp_files["04_Parabolic_Dish_Silver_L"], "04A_Rei_Parabolic_Dish_Silver_L", 112.0, 128.0, ov_flat_zero, 3, "#C4C9D0"),
                    (mp_files["04_Parabolic_Dish_Silver_R"], "04B_Rei_Parabolic_Dish_Silver_R", 144.0, 128.0, ov_flat_zero, 3, "#C4C9D0"),
                ],
            ),
        ]
        mp_3mf = tmf_dir / "MW_311A_Rei_Interface_Headset_MultiPart_ZeroWaste_Bambu_P2S.3mf"
        ams_3mf = tmf_dir / "MW_311A_Rei_Interface_Headset_AMS_PreColored_Bambu_P2S.3mf"
        mp_title = "MW_311A Rei Ayanami Interface Headset Zero-Waste Multi-Part Kit"
        ams_title = "MW_311A Rei Ayanami Interface Headset Pre-Colored AMS Unibody Pair"
        ams_objs = [
            {"name": "Rei_Interface_Clip_Left_AMS", "x": 92.0, "y": 128.0, "subparts": ams_files_L},
            {"name": "Rei_Interface_Clip_Right_AMS", "x": 164.0, "y": 128.0, "subparts": ams_files_R},
        ]
    else:
        filaments = ["#C61A22", "#1E2229"]  # 1: Crimson Red, 2: Matte Black
        plates = [
            (
                "Plate 1 - Outer Crimson Red Armor Shells Left and Right",
                "#C61A22",
                1,
                [
                    (mp_files["01_Lower_Nose_Cap_Red_L"], "01A_Asuka_Lower_Nose_Red_L", 92.0, 84.0, ov_shell_sup, 1, "#C61A22"),
                    (mp_files["01_Lower_Nose_Cap_Red_R"], "01B_Asuka_Lower_Nose_Red_R", 164.0, 84.0, ov_shell_sup, 1, "#C61A22"),
                    (mp_files["02_Upper_Crown_Tail_Red_L"], "02A_Asuka_Upper_Crown_Tail_Red_L", 92.0, 168.0, ov_shell_sup, 1, "#C61A22"),
                    (mp_files["02_Upper_Crown_Tail_Red_R"], "02B_Asuka_Upper_Crown_Tail_Red_R", 164.0, 168.0, ov_shell_sup, 1, "#C61A22"),
                ],
            ),
            (
                "Plate 2 - Matte Black Inner Chassis Cores and Visor Seam",
                "#1E2229",
                2,
                [
                    (mp_files["03_Inner_Chassis_Core_Black_L"], "03A_Asuka_Inner_Chassis_Black_L", 94.0, 128.0, ov_shell_sup, 2, "#1E2229"),
                    (mp_files["03_Inner_Chassis_Core_Black_R"], "03B_Asuka_Inner_Chassis_Black_R", 162.0, 128.0, ov_shell_sup, 2, "#1E2229"),
                ],
            ),
        ]
        mp_3mf = tmf_dir / "MW_311B_Asuka_Interface_Headset_MultiPart_ZeroWaste_Bambu_P2S.3mf"
        ams_3mf = tmf_dir / "MW_311B_Asuka_Interface_Headset_AMS_PreColored_Bambu_P2S.3mf"
        mp_title = "MW_311B Asuka Langley Interface Headset Zero-Waste Multi-Part Kit"
        ams_title = "MW_311B Asuka Langley Interface Headset Pre-Colored AMS Unibody Pair"
        ams_objs = [
            {"name": "Asuka_Interface_Clip_Left_AMS", "x": 92.0, "y": 128.0, "subparts": ams_files_L},
            {"name": "Asuka_Interface_Clip_Right_AMS", "x": 164.0, "y": 128.0, "subparts": ams_files_R},
        ]

    # Pack Primary Multi-Part 3MF + Strict Mandatory 3D Plate Audit!
    pack_plates(
        plates=plates,
        filaments=filaments,
        out_path=mp_3mf,
        title=mp_title,
        run_audit=True,
        quality="high_012",
    )

    # Pack Pre-Colored AMS Unibody 3MF + 3D Plate Audit (`allow_pip=True` for multi-material color volumes!)
    build_native_ams_unibody_3mf(
        ams_objects=ams_objs,
        filaments=filaments,
        out_3mf=ams_3mf,
        title=ams_title,
        quality="high_012",
    )
    ams_audit = plate_audit.audit_3mf(ams_3mf, allow_pip=True, render_3d=True)
    if not ams_audit["passed"]:
        raise RuntimeError(f"AMS 3MF Plate Audit FAILED: {ams_audit['failures']}")

    # 3. Render Multi-Color Studio Hero + Exploded Assembly Showcase & Macro Verification Boards!
    showcase_jpg = turn_dir / f"{cfg.asset_id}_MultiColor_Studio_Showcase.jpg"
    render_multicolor_showcase(
        char=char,
        ams_dir=ams_out,
        out_jpg=showcase_jpg,
        title=f"@CosplayDad3D - {cfg.asset_id} (AutoLab Champion {round_id} - 3D CAD PREVIEW)",
    )

    # 4. Write build_summary.json
    summary = {
        "asset_id": cfg.asset_id,
        "character": char,
        "champion_round": round_id,
        "dimensions_mm": {
            "length": cfg.length_mm,
            "width": cfg.max_width_mm,
            "height": cfg.max_height_mm,
        },
        "clashes_mm3": kit["clashes_mm3"],
        "estimated_mass_per_clip_g": round(kit["monolithic_vol_cm3"] * 1.24 * 0.45, 1),
        "filaments": filaments,
        "multipart_3mf": str(mp_3mf),
        "multipart_plate_audit_img": str(tmf_dir / f"{mp_3mf.stem}_PlateAudit_3D.jpg"),
        "ams_3mf": str(ams_3mf),
        "ams_plate_audit_img": str(tmf_dir / f"{ams_3mf.stem}_PlateAudit_3D.jpg"),
        "showcase_render": str(showcase_jpg),
        "multipart_stl_qa": qa_report,
    }
    (mw_dir / "build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    for ch in ("rei", "asuka"):
        summary = package_character(ch, round_id="R05")
        print(f"  [CLASH VERIFY {ch.upper()}] {summary['clashes_mm3']}")
        assert all(abs(v) < 1e-4 for v in summary["clashes_mm3"].values()), f"CLASH DETECTED: {summary['clashes_mm3']}"
    print("\nALL STAGE 6 DELIVERABLES PACKED & AUDITED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
