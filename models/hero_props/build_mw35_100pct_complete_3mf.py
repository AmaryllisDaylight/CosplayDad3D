#!/usr/bin/env python3
"""
True 100% Scale (200 mm Full Prop Height) Native Bambu Lab P2S `.3mf` Packager & Live CLI Slicer
for `MW_35_EmberCore_Holy_Hand_Grenade` (`@CosplayDad3D`).

Replaces the legacy accidental 60%-scaled (`0.60`) `.3mf` with a verified true `100%` (`1.00`)
scale 3-Plate Bambu Studio profile matching all raw STLs, the Build Guide (`200 mm` height,
`10.8 mm` WS2812B helical channel, `2.0 mm` translucent diffusers), AND the `140 mm` Gothic
Reliquary Display Stand (`LED_8`):

  - **Plate 1 — Outer Filigree Shells & Spiral LED Core (Opaque PLA, 100% Scale)**:
      * `LED_1_Upper_Shell` (`122.9 × 126.5 × 173.4 mm`): Tree Supports ON (Build Plate Only, 0.20mm Top Z), `8 mm` outer brim.
      * `LED_2_Lower_Bowl_SnapCollar` (`109.3 × 110.4 × 55.6 mm`): Tree Supports ON (Build Plate Only, 0.20mm Top Z), `8 mm` outer brim.
      * `LED_6_Spiral_Column_SparkleMini` (`59.6 × 52.5 × 54.0 mm`): `0` supports, `0` brim.
      * `LED_7_Spiral_Mount_Ring` (`92.6 × 87.9 × 14.4 mm`): `0` supports, `0` brim.
  - **Plate 2 — Translucent 2.0mm Inner Glow Diffusers (Translucent PETG/PLA, 100% Scale, 0 Supports)**:
      * `LED_4_Upper_Diffuser_Dome` (`95.8 × 91.5 × 47.6 mm`): `0` supports, `0` brim, `5` concentric walls (zero sparse-infill lattice!).
      * `LED_5_Lower_Diffuser_Bowl` (`91.4 × 86.7 × 39.8 mm`): `0` supports, `0` brim, `5` concentric walls.
  - **Plate 3 — Ornate Gothic Reliquary Display Stand + Optional Tea-Light Tray (Opaque PLA, 100% Scale, 0 Supports)**:
      * `LED_8_Gothic_Reliquary_Stand` (`140.2 × 140.2 × 69.4 mm`): `0` supports, `0` brim, `3` walls, `15%` gyroid.
      * `LED_3_DropIn_LED_Tray` (`92.9 × 88.1 × 4.2 mm`): `0` supports, `0` brim.

Also archives the legacy 60%-scaled `.3mf` safely into `04_Blender_Working/_Superseded_60pct_3MF/`.
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import datetime
import io
import json
import math
import re
import shutil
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
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from path_config import find_drive_root

DRIVE_ROOT = find_drive_root()
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_35_EmberCore_Holy_Hand_Grenade"
WORK_DIR = PROJ_DIR / "04_Blender_Working"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
MWR_DIR = PROJ_DIR / "MakerWorld_Ready_2"
LEGACY_BACKUP_DIR = WORK_DIR / "_Superseded_60pct_3MF"
BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")

BED_W, BED_D, BED_H = 256.0, 256.0, 256.0
PlateItem = tuple[Path, str, float, float, int, float, dict[str, str]]

TEMPLATE_3MF = MWR_DIR / "EmberCore_Holy_Hand_Grenade_Complete_2Plate_Profile.3mf"
OUT_3MF_BMF = BMF_DIR / "EmberCore_Holy_Hand_Grenade_100pct_200mm_Complete_3Plate_P2S.3mf"
OUT_3MF_MWR = MWR_DIR / "EmberCore_Holy_Hand_Grenade_100pct_200mm_Complete_3Plate_P2S.3mf"


def _load_mw35_p2s_template() -> tuple[bytes, str]:
    """Loads Kevin's native Bambu Lab P2S 2-filament project_settings.config directly from MW_35."""
    src = TEMPLATE_3MF if TEMPLATE_3MF.exists() else (LEGACY_BACKUP_DIR / TEMPLATE_3MF.name)
    assert src.exists(), f"Missing MW_35 P2S template: {src}"
    with zipfile.ZipFile(src, "r") as zref:
        ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))
    ver = str(ps.get("version", "02.08.02.61"))
    ps["curr_bed_type"] = "Textured PEI Plate"
    ps["layer_height"] = "0.16"
    ps["initial_layer_print_height"] = "0.20"
    ps["wall_loops"] = "3"
    ps["wall_generator"] = "arachne"
    ps["detect_thin_wall"] = "1"
    ps["sparse_infill_density"] = "15%"
    ps["sparse_infill_pattern"] = "gyroid"
    # Global default: supports OFF; enabled explicitly per-object ONLY on LED_1 & LED_2!
    ps["enable_support"] = "0"
    ps["support_type"] = "tree(auto)"
    ps["support_style"] = "default"
    ps["support_threshold_angle"] = "28"
    ps["support_on_build_plate_only"] = "1"
    ps["support_top_z_distance"] = "0.2"
    ps["brim_type"] = "no_brim"
    ps["brim_width"] = "0"
    ps["enable_prime_tower"] = "0"
    ps["printable_area"] = ["0x0", "256x0", "256x256", "0x256"]
    ps["printable_height"] = "256"
    ps["bed_exclude_area"] = []
    # Preserve Kevin's 2-filament setup: Slot 1 = Opaque PLA Tough+ (#B8934A Antique Gold preview), Slot 2 = Translucent PETG (#DCE8F5)
    n_fils = max(2, len(ps.get("filament_settings_id", [])))
    cols = ["#B8934A", "#DCE8F5", "#23262E", "#F43F8E"]
    ps["filament_colour"] = [cols[i % len(cols)] for i in range(n_fils)]
    return json.dumps(ps, indent=4).encode("utf-8"), ver


def _rot_xy(vs: np.ndarray, rot_z_deg: float) -> np.ndarray:
    if abs(rot_z_deg) < 1e-6:
        return vs
    rad = math.radians(rot_z_deg)
    c, s = math.cos(rad), math.sin(rad)
    out = vs.copy()
    out[:, 0] = vs[:, 0] * c - vs[:, 1] * s
    out[:, 1] = vs[:, 0] * s + vs[:, 1] * c
    return out


def _render_plate_thumb(layout: list[PlateItem], sz: int = 512) -> bytes:
    im = Image.new("RGBA", (sz, sz), (20, 24, 32, 255))
    draw = ImageDraw.Draw(im)
    pad = 16.0
    scale = (sz - 2.0 * pad) / BED_W
    bw_px, bd_px = BED_W * scale, BED_D * scale
    ox = 0.5 * (sz - bw_px)
    oy = 0.5 * (sz - bd_px)
    for g in range(0, 257, 32):
        gx = ox + g * scale
        gy = oy + g * scale
        draw.line([(gx, oy), (gx, oy + bd_px)], fill=(34, 42, 56, 255), width=1)
        draw.line([(ox, gy), (ox + bw_px, gy)], fill=(34, 42, 56, 255), width=1)
    draw.rectangle([ox, oy, ox + bw_px, oy + bd_px], outline=(86, 102, 126, 255), width=2)

    for stl_path, name, tx, ty, ext_id, rot_z, _ in layout:
        m = trimesh.load(str(stl_path), force="mesh")
        vs = _rot_xy(np.asarray(m.vertices, dtype=np.float64), rot_z)
        bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
        cx_all, cy_all = 0.5 * (bb_min[0] + bb_max[0]), 0.5 * (bb_min[1] + bb_max[1])
        col = (232, 188, 92, 245) if ext_id == 1 else (168, 224, 252, 245)
        fill_col = (int(col[0] * 0.42), int(col[1] * 0.42), int(col[2] * 0.42), 255)
        v2 = vs[:, :2]
        pts_xy = v2[np.linspace(0, len(v2) - 1, min(len(v2), 3000), dtype=int)]
        hull = ConvexHull(pts_xy)
        poly = [
            (ox + (tx + (float(hv[0]) - cx_all)) * scale, (oy + bd_px) - (ty + (float(hv[1]) - cy_all)) * scale)
            for hv in pts_xy[hull.vertices]
        ]
        draw.polygon(poly, fill=fill_col, outline=col)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def build_and_slice_100pct_3mf(out_3mf: Path, plates_spec: list[tuple[str, list[PlateItem]]]) -> dict:
    assert BAMBU_BIN.exists(), f"Missing Bambu Studio CLI: {BAMBU_BIN}"
    proj_bytes, bbl_ver = _load_mw35_p2s_template()
    n_fils = len(json.loads(proj_bytes.decode("utf-8")).get("filament_colour", ["#B8934A", "#DCE8F5"]))
    today_str = datetime.date.today().isoformat()
    plate_pitch = BED_W * 1.20

    wrapper_objs_xml, build_xml, model_rels_xml = [], [], []
    ms_objects_xml, ms_plates_xml, ms_assemble_xml, cut_info_xml = [], [], [], []
    part_files: list[tuple[str, bytes]] = []
    plate_thumbs: list[tuple[str, bytes]] = []
    fil_seq: dict = {}

    file_idx, next_id, identify_id = 0, 1, 100
    cols = max(1, math.ceil(math.sqrt(len(plates_spec))))
    for p_idx, (p_title, items) in enumerate(plates_spec):
        ox = (p_idx % cols) * plate_pitch
        oy = -(p_idx // cols) * plate_pitch
        placed_boxes, plate_instances_xml = [], []

        for stl_path, name, cx, cy, ext_id, rot_z, overrides in items:
            assert stl_path.exists(), f"Missing STL: {stl_path}"
            m = trimesh.load(str(stl_path), force="mesh")
            vs = _rot_xy(np.asarray(m.vertices, dtype=np.float64), rot_z)
            ts = np.asarray(m.faces, dtype=np.int32)
            bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
            mx, my, mz = 0.5 * (bb_min + bb_max)
            hx, hy, hz = 0.5 * (bb_max - bb_min)
            x0, x1, y0, y1 = cx - hx, cx + hx, cy - hy, cy + hy
            assert x0 >= 4.0 and x1 <= BED_W - 4.0, f"[P{p_idx+1}] {name} X=[{x0:.1f},{x1:.1f}] out of 256mm!"
            assert y0 >= 4.0 and y1 <= BED_D - 4.0, f"[P{p_idx+1}] {name} Y=[{y0:.1f},{y1:.1f}] out of 256mm!"
            assert 2.0 * hz <= BED_H - 4.0, f"[P{p_idx+1}] {name} Z={2*hz:.1f} exceeds 256mm!"
            for onm, ox0, oy0, ox1, oy1 in placed_boxes:
                if max(ox0 - x1, x0 - ox1) < 5.0 and max(oy0 - y1, y0 - oy1) < 5.0:
                    raise RuntimeError(f"[P{p_idx+1}] Bounding-box overlap (<5mm gap): {name} vs {onm}")
            placed_boxes.append((name, x0, y0, x1, y1))

            file_idx += 1
            part_id, obj_id = next_id, next_id + 1
            next_id += 2
            identify_id += 11
            part_uuid, obj_uuid, comp_uuid, item_uuid, ms_part_uuid = [str(uuid.uuid4()) for _ in range(5)]

            vc = vs - np.array([mx, my, mz], dtype=np.float64)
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
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
                f'  <object id="{part_id}" p:UUID="{part_uuid}" type="model">\n   <mesh>\n'
                '    <vertices>\n' + "\n".join(v_lines) + '\n    </vertices>\n'
                '    <triangles>\n' + "\n".join(t_lines) + '\n    </triangles>\n'
                '   </mesh>\n  </object>\n </resources>\n</model>\n'
            )
            part_files.append((rel_path.lstrip("/"), part_xml.encode("utf-8")))
            model_rels_xml.append(
                f' <Relationship Target="{rel_path}" Id="rel-{file_idx}" '
                'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            )
            wrapper_objs_xml.append(
                f'  <object id="{obj_id}" p:UUID="{obj_uuid}" type="model">\n   <components>\n'
                f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{comp_uuid}" '
                'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>'
            )
            # EXACT 1.000 SCALE (1 0 0  0 1 0  0 0 1)!
            wx, wy, wz = ox + cx, oy + cy, hz
            build_xml.append(
                f'  <item objectid="{obj_id}" p:UUID="{item_uuid}" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" printable="1"/>'
            )

            eff_ext = min(ext_id, n_fils)
            extra_meta = "".join([f'    <metadata key="{xml_escape(k)}" value="{xml_escape(v)}"/>\n' for k, v in overrides.items()])
            n_faces = len(ts)
            ms_objects_xml.append(
                f'  <object id="{obj_id}">\n'
                f'    <metadata key="name" value="{xml_escape(name)}"/>\n'
                f'    <metadata key="extruder" value="{eff_ext}"/>\n{extra_meta}'
                f'    <metadata face_count="{n_faces}"/>\n'
                f'    <part id="{part_id}" subtype="normal_part" uuid="{ms_part_uuid}">\n'
                f'      <metadata key="name" value="{xml_escape(name)}.stl"/>\n'
                f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{xml_escape(name)}.stl"/>\n'
                f'      <metadata key="source_object_id" value="0"/>\n      <metadata key="source_volume_id" value="0"/>\n'
                f'      <metadata key="source_offset_x" value="{mx:.5f}"/>\n'
                f'      <metadata key="source_offset_y" value="{my:.5f}"/>\n'
                f'      <metadata key="source_offset_z" value="{mz:.5f}"/>\n'
                f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" '
                'facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                '    </part>\n  </object>'
            )
            plate_instances_xml.append(
                f'    <model_instance>\n      <metadata key="object_id" value="{obj_id}"/>\n'
                f'      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="{identify_id}"/>\n    </model_instance>'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" instance_id="0" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" offset="0 0 0" />'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" volume_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
            )
            cut_info_xml.append(f' <object id="{obj_id}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>')

        pnum = p_idx + 1
        p512 = _render_plate_thumb(items, 512)
        p128 = _render_plate_thumb(items, 128)
        for zfn, dat in [
            (f"Metadata/plate_{pnum}.png", p512),
            (f"Metadata/plate_{pnum}_small.png", p128),
            (f"Metadata/plate_no_light_{pnum}.png", p512),
            (f"Metadata/top_{pnum}.png", p512),
            (f"Metadata/pick_{pnum}.png", p512),
        ]:
            plate_thumbs.append((zfn, dat))
        if pnum == 1:
            plate_thumbs.append(("Auxiliaries/.thumbnails/thumbnail_3mf.png", p512))
            plate_thumbs.append(("Auxiliaries/.thumbnails/thumbnail_middle.png", p128))
        ms_plates_xml.append(
            f'  <plate>\n'
            f'    <metadata key="plater_id" value="{pnum}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(p_title)}"/>\n'
            f'    <metadata key="locked" value="false"/>\n'
            f'    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            f'    <metadata key="filament_maps" value="1"/>\n'
            f'    <metadata key="thumbnail_file" value="Metadata/plate_{pnum}.png"/>\n'
            f'    <metadata key="thumbnail_no_light_file" value="Metadata/plate_no_light_{pnum}.png"/>\n'
            f'    <metadata key="top_file" value="Metadata/top_{pnum}.png"/>\n'
            f'    <metadata key="pick_file" value="Metadata/pick_{pnum}.png"/>\n'
            + "\n".join(plate_instances_xml)
            + '\n  </plate>'
        )
        fil_seq[f"plate_{pnum}"] = {"sequence": []}

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="config" ContentType="text/xml"/>\n'
        ' <Default Extension="json" ContentType="application/json"/>\n'
        '</Types>\n'
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        ' <Relationship Target="/Metadata/plate_1.png" Id="rel-2" '
        'Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>\n'
        '</Relationships>\n'
    )
    model_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(model_rels_xml) + "\n</Relationships>\n"
    )
    main_model_xml = (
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
        ' <metadata name="Title">EmberCore Holy Hand Grenade — True 100% Scale (200mm) + Gothic Reliquary Stand</metadata>\n'
        ' <resources>\n' + "\n".join(wrapper_objs_xml) + '\n </resources>\n'
        f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(build_xml) + '\n </build>\n</model>\n'
    )
    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
        + "\n".join(ms_objects_xml) + "\n"
        + "\n".join(ms_plates_xml) + "\n  <assemble>\n"
        + "\n".join(ms_assemble_xml) + "\n  </assemble>\n</config>\n"
    )
    cut_info_doc = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + "\n</objects>\n"

    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mw35_100pct_") as tmpdir:
        tmp_path = Path(tmpdir)
        raw_3mf = tmp_path / "raw_100pct.3mf"
        resaved_3mf = tmp_path / "native_100pct.3mf"
        with zipfile.ZipFile(raw_3mf, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            zf.writestr("[Content_Types].xml", content_types_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("3D/3dmodel.model", main_model_xml)
            zf.writestr("3D/_rels/3dmodel.model.rels", model_rels)
            for p_fn, p_dat in part_files:
                zf.writestr(p_fn, p_dat)
            zf.writestr("Metadata/model_settings.config", model_settings_xml)
            zf.writestr("Metadata/project_settings.config", proj_bytes)
            zf.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, indent=2))
            zf.writestr("Metadata/cut_information.xml", cut_info_doc)
            zf.writestr("Metadata/slice_info.config", '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n    <header_item key="X-BBL-Client-Type" value="slicer"/>\n  </header>\n</config>\n')
            for t_fn, t_dat in plate_thumbs:
                zf.writestr(t_fn, t_dat)

        print("Exporting native Bambu Studio .3mf...", flush=True)
        subprocess.run(["taskkill", "/F", "/IM", "bambu-studio.exe"], capture_output=True)
        res = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(resaved_3mf), str(raw_3mf)],
            capture_output=True, text=True, timeout=300,
        )
        assert res.returncode == 0 and resaved_3mf.exists(), f"Bambu export failed:\n{res.stdout}\n{res.stderr}"
        shutil.copy2(resaved_3mf, out_3mf)
        print(f"  [CLI VERIFIED] {out_3mf.name} ({out_3mf.stat().st_size/1024:.1f} KB)", flush=True)

        # Live-slice ALL 3 plates to confirm zero slicer errors + get exact grams & print times!
        plate_stats = []
        for p_idx, (p_title, _) in enumerate(plates_spec, start=1):
            s_dir = tmp_path / f"slice_p{p_idx}"
            s_dir.mkdir(exist_ok=True)
            subprocess.run(["taskkill", "/F", "/IM", "bambu-studio.exe"], capture_output=True)
            print(f"  Live-slicing Plate {p_idx}: {p_title}...", flush=True)
            s_res = subprocess.run(
                [str(BAMBU_BIN), "--slice", str(p_idx), "--outputdir", str(s_dir), str(out_3mf)],
                capture_output=True, text=True, timeout=600,
            )
            assert s_res.returncode == 0, f"Slice failed Plate {p_idx}:\n{s_res.stdout}\n{s_res.stderr}"
            g_files = list(s_dir.glob("*.gcode"))
            grams, t_str = 0.0, "unknown"
            if g_files:
                txt = g_files[0].read_text(encoding="utf-8", errors="ignore")[:16000]
                m_g = re.search(r"total filament weight \[g\]\s*:\s*([0-9.]+)", txt)
                m_t = re.search(r"total estimated time:\s*([^\r\n;]+)", txt)
                if m_g:
                    grams = float(m_g.group(1))
                if m_t:
                    t_str = m_t.group(1).strip()
            print(f"    -> Plate {p_idx}: {grams:.1f} g | {t_str}", flush=True)
            plate_stats.append({"plate": p_idx, "title": p_title, "grams": round(grams, 1), "time": t_str})

    return {"file": out_3mf.name, "size_kb": round(out_3mf.stat().st_size / 1024.0, 1), "plates": plate_stats}


def main() -> None:
    BMF_DIR.mkdir(parents=True, exist_ok=True)
    LEGACY_BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    # Archive legacy 60%-scaled 3MF safely before replacing!
    for legacy_p in [
        STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_1_Upper_Shell_mm.3mf",
        MWR_DIR / "EmberCore_Holy_Hand_Grenade_Complete_2Plate_Profile.3mf",
    ]:
        if legacy_p.exists():
            dst = LEGACY_BACKUP_DIR / legacy_p.name
            if not dst.exists():
                shutil.copy2(legacy_p, dst)
                print(f"Archived legacy 60% 3MF backup -> {dst}", flush=True)

    plates_spec: list[tuple[str, list[PlateItem]]] = [
        (
            "Plate 1 - 100% Shells + Spiral LED Core (Opaque PLA)",
            [
                (
                    STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_1_Upper_Shell_mm.stl",
                    "LED_1_Upper_Shell_100pct",
                    186.0, 184.0, 1, 0.0,
                    {
                        "enable_support": "1",
                        "support_type": "tree(auto)",
                        "support_on_build_plate_only": "1",
                        "support_top_z_distance": "0.2",
                        "brim_type": "outer_only",
                        "brim_width": "8",
                        "wall_loops": "3",
                    },
                ),
                (
                    STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_2_Lower_Bowl_SnapCollar_mm.stl",
                    "LED_2_Lower_Bowl_SnapCollar_100pct",
                    64.0, 64.0, 1, 0.0,
                    {
                        "enable_support": "1",
                        "support_type": "tree(auto)",
                        "support_on_build_plate_only": "1",
                        "support_top_z_distance": "0.2",
                        "brim_type": "outer_only",
                        "brim_width": "8",
                        "wall_loops": "3",
                    },
                ),
                (
                    (WORK_DIR / "_sealed_for_3mf" / "EmberCore_Holy_Hand_Grenade_LED_6_Spiral_Column_SparkleMini_mm.stl")
                    if (WORK_DIR / "_sealed_for_3mf" / "EmberCore_Holy_Hand_Grenade_LED_6_Spiral_Column_SparkleMini_mm.stl").exists()
                    else (STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_6_Spiral_Column_SparkleMini_mm.stl"),
                    "LED_6_Spiral_Column_SparkleMini_100pct",
                    52.0, 198.0, 1, 0.0,
                    {
                        "enable_support": "0",
                        "brim_type": "no_brim",
                        "brim_width": "0",
                        "wall_loops": "3",
                    },
                ),
                (
                    (WORK_DIR / "_sealed_for_3mf" / "EmberCore_Holy_Hand_Grenade_LED_7_Spiral_Mount_Ring_mm.stl")
                    if (WORK_DIR / "_sealed_for_3mf" / "EmberCore_Holy_Hand_Grenade_LED_7_Spiral_Mount_Ring_mm.stl").exists()
                    else (STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_7_Spiral_Mount_Ring_mm.stl"),
                    "LED_7_Spiral_Mount_Ring_100pct",
                    196.0, 56.0, 1, 0.0,
                    {
                        "enable_support": "0",
                        "brim_type": "no_brim",
                        "brim_width": "0",
                        "wall_loops": "3",
                    },
                ),
            ],
        ),
        (
            "Plate 2 - 100% Frosted 2mm Diffusers (Translucent PETG/PLA)",
            [
                (
                    STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_4_Upper_Diffuser_Dome_mm.stl",
                    "LED_4_Upper_Diffuser_Dome_100pct",
                    72.0, 168.0, 2, 0.0,
                    {
                        "enable_support": "0",
                        "brim_type": "no_brim",
                        "brim_width": "0",
                        "wall_loops": "5",
                        "sparse_infill_density": "0%",
                    },
                ),
                (
                    STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_5_Lower_Diffuser_Bowl_mm.stl",
                    "LED_5_Lower_Diffuser_Bowl_100pct",
                    184.0, 88.0, 2, 0.0,
                    {
                        "enable_support": "0",
                        "brim_type": "no_brim",
                        "brim_width": "0",
                        "wall_loops": "5",
                        "sparse_infill_density": "0%",
                    },
                ),
            ],
        ),
        (
            "Plate 3 - 100% Gothic Reliquary Stand + Tea-Light Tray (0 Supports)",
            [
                (
                    STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_8_Gothic_Reliquary_Stand_mm.stl",
                    "LED_8_Gothic_Reliquary_Stand_100pct",
                    80.0, 80.0, 1, 0.0,
                    {
                        "enable_support": "0",
                        "brim_type": "no_brim",
                        "brim_width": "0",
                        "wall_loops": "3",
                        "sparse_infill_density": "15%",
                        "sparse_infill_pattern": "gyroid",
                    },
                ),
                (
                    (WORK_DIR / "_sealed_for_3mf" / "EmberCore_Holy_Hand_Grenade_LED_3_DropIn_LED_Tray_mm.stl")
                    if (WORK_DIR / "_sealed_for_3mf" / "EmberCore_Holy_Hand_Grenade_LED_3_DropIn_LED_Tray_mm.stl").exists()
                    else (STL_DIR / "EmberCore_Holy_Hand_Grenade_LED_3_DropIn_LED_Tray_mm.stl"),
                    "LED_3_DropIn_LED_Tray_Optional_100pct",
                    200.0, 202.0, 1, 0.0,
                    {
                        "enable_support": "0",
                        "brim_type": "no_brim",
                        "brim_width": "0",
                        "wall_loops": "3",
                    },
                ),
            ],
        ),
    ]

    stats = build_and_slice_100pct_3mf(OUT_3MF_BMF, plates_spec)
    shutil.copy2(OUT_3MF_BMF, OUT_3MF_MWR)
    # Remove the old mis-scaled 60% 3MF from MakerWorld_Ready_2 so it can NEVER accidentally be printed/uploaded again!
    old_mwr = MWR_DIR / "EmberCore_Holy_Hand_Grenade_Complete_2Plate_Profile.3mf"
    if old_mwr.exists():
        old_mwr.unlink()
        print(f"Removed superseded 60% 3MF from MakerWorld_Ready_2 (archived safely in {LEGACY_BACKUP_DIR})", flush=True)

    stats_path = WORK_DIR / "mw35_100pct_3plate_slice_stats.json"
    stats_path.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print("\n=== TRUE 100% SCALE (200mm) 3-PLATE LIVE SLICE SUMMARY ===", flush=True)
    print(json.dumps(stats, indent=2), flush=True)


if __name__ == "__main__":
    main()
