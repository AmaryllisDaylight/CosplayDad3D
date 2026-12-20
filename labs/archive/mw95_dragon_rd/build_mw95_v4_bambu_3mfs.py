#!/usr/bin/env python3
"""
Native Bambu Studio H2S (340x320x340) & P2S (256x256x256) `.3mf` Builder & Live CLI Slicer Verifier
for `MW_95 v4` (Zero-Gap Sculpted Scale-Umbrella Dragon — BOTH 1-Light & 2-Light Dual-Color Editions!).

Builds & LIVE-SLICES 6 native printer-matched `.3mf` packages directly into `06_Bambu_3MF_Profile/`:
  [2-LIGHT DUAL-COLOR — FLAGSHIP]
    1. `MW95v4_2Light_H2S_LARGE_2Plate.3mf`           (H2S 340x320: Giant 12.5" Bust + Dual Core + All 3 Dual-Color Packs + 2x Masks)
    2. `MW95v4_2Light_H2S_FastTest_2Plate.3mf`        (H2S 340x320: 0-Support Fast Test Sleeve + Dual Core + All 3 Card Packs + 2x Masks)
    3. `MW95v4_2Light_P2S_Compact_2Plate.3mf`         (P2S 256x256: Compact 9.6" Bust + Dual Core + All 3 Dual-Color Packs + 2x Masks)
    4. `MW95v4_2Light_P2S_3Printer_FastStart.3mf`     (P2S 256x256: 3-Plate 0-Support Fast Test across 3 idle printers!)
  [1-LIGHT ZERO-GAP SCALE-UMBRELLA]
    5. `MW95v4_1Light_H2S_LARGE_2Plate.3mf`           (H2S 340x320: Giant 12.5" 1-Light Bust + Core + Valstrax & Elden Cards + Masks)
    6. `MW95v4_1Light_P2S_Compact_2Plate.3mf`         (P2S 256x256: Compact 9.6" 1-Light Bust + Core + Valstrax & Elden Cards + Masks)
"""

from __future__ import annotations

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
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_95_Dragon_Wing_Projection_Wall_Bust"
V4_DIR = PROJ_DIR / "04_Blender_Working" / "v4_ScaleUmbrella_DualLight"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")

# PlateItem = (stl_path, name, cx, cy, ext_id, rot_z_deg, overrides)
PlateItem = tuple[Path, str, float, float, int, float, dict[str, str]]

PRINTER_BED = {
    "P2S": (256.0, 256.0, 256.0),
    "H2S": (340.0, 320.0, 340.0),
}


def _load_printer_settings(printer: str, layer_height: str = "0.20") -> tuple[bytes, str]:
    printer = printer.upper()
    models_root = DRIVE_ROOT / "04_MakerWorld_Models"
    if printer == "H2S":
        candidates = [
            models_root / "MW_64_Dragon_Shield_Door_Knocker" / "06_Bambu_3MF_Profile" / "Dragon_Shield_Door_Knocker_XL_12in_Complete_2Plates_H2S.3mf",
            models_root / "MW_63_Dainsleif_Half_Mask" / "06_Bambu_3MF_Profile" / "Dainsleif_Half_Mask_Complete_2Plates_H2S.3mf",
        ]
    else:
        candidates = [
            *sorted((models_root / "MW_98_Genshin_Varesa_Vivid_Notions_Catalyst" / "06_Bambu_3MF_Profile").glob("*.3mf")),
            *sorted((models_root / "MW_97_Armored_Chainmail_Tread_Roller_Fidget" / "06_Bambu_3MF_Profile").glob("*.3mf")),
        ]

    bed_w, bed_d, bed_h = PRINTER_BED[printer]
    for cand in candidates:
        if not cand.exists():
            continue
        try:
            with zipfile.ZipFile(cand, "r") as zref:
                if "Metadata/project_settings.config" not in zref.namelist():
                    continue
                ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))
                if printer not in str(ps.get("printer_model", "")):
                    continue
                n_slots = len(ps.get("filament_settings_id", []))
                cols = list(ps.get("filament_colour", ["#1C1E22"]))[:n_slots]
                if len(cols) >= 1:
                    cols[0] = "#1C1E22"  # Slot 1: Matte Black PLA
                if len(cols) >= 2:
                    cols[1] = "#4D525A"  # Slot 2: Charcoal / Any Color PLA (when AMS template has >=2 slots)
                ps["filament_colour"] = cols
                ver = str(ps.get("version", "02.08.02.61"))
                ps["curr_bed_type"] = "Textured PEI Plate"
                ps["layer_height"] = layer_height
                ps["initial_layer_print_height"] = "0.20"
                ps["wall_loops"] = "3"
                ps["wall_generator"] = "arachne"
                ps["detect_thin_wall"] = "1"
                ps["sparse_infill_density"] = "10%"
                ps["sparse_infill_pattern"] = "gyroid"
                ps["enable_support"] = "0"
                ps["support_type"] = "tree(auto)"
                ps["support_style"] = "default"
                ps["support_threshold_angle"] = "25"
                ps["support_on_build_plate_only"] = "1"
                ps["support_top_z_distance"] = "0.2"
                ps["brim_type"] = "no_brim"
                ps["brim_width"] = "0"
                ps["enable_prime_tower"] = "0"
                ps["printable_area"] = ["0x0", f"{int(bed_w)}x0", f"{int(bed_w)}x{int(bed_d)}", f"0x{int(bed_d)}"]
                ps["printable_height"] = str(int(bed_h))
                ps["bed_exclude_area"] = []
                return json.dumps(ps, indent=4).encode("utf-8"), ver
        except Exception:
            continue
    raise RuntimeError(f"No native Bambu Lab {printer} .3mf template found on Drive!")


def _rot_xy(vs: np.ndarray, rot_z_deg: float) -> np.ndarray:
    if abs(rot_z_deg) < 1e-6:
        return vs
    rad = math.radians(rot_z_deg)
    c, s = math.cos(rad), math.sin(rad)
    out = vs.copy()
    out[:, 0] = vs[:, 0] * c - vs[:, 1] * s
    out[:, 1] = vs[:, 0] * s + vs[:, 1] * c
    return out


def render_plate_thumb(layout: list[PlateItem], printer: str, sz: int = 512) -> bytes:
    bed_w, bed_d, _ = PRINTER_BED[printer]
    im = Image.new("RGBA", (sz, sz), (22, 25, 32, 255))
    draw = ImageDraw.Draw(im)
    pad = 16.0
    scale = (sz - 2.0 * pad) / max(bed_w, bed_d)
    bw_px, bd_px = bed_w * scale, bed_d * scale
    ox = 0.5 * (sz - bw_px)
    oy = 0.5 * (sz - bd_px)
    draw.rectangle([ox, oy, ox + bw_px, oy + bd_px], outline=(95, 108, 128, 255), width=2)
    palette = [
        (255, 148, 48, 240),
        (82, 188, 248, 240),
        (244, 92, 146, 240),
        (168, 130, 252, 240),
        (114, 224, 144, 240),
        (250, 220, 90, 240),
    ]
    for idx, (stl_path, _, tx, ty, _, rot_z, _) in enumerate(layout):
        m = trimesh.load(stl_path, force="mesh")
        vs = _rot_xy(np.asarray(m.vertices, dtype=np.float64), rot_z)
        v2 = vs[:, :2]
        cx = 0.5 * float(v2[:, 0].min() + v2[:, 0].max())
        cy = 0.5 * float(v2[:, 1].min() + v2[:, 1].max())
        pts_xy = v2[np.linspace(0, len(v2) - 1, min(len(v2), 4000), dtype=int)]
        hull = ConvexHull(pts_xy)
        poly = [
            (ox + (tx + (float(hv[0]) - cx)) * scale, (oy + bd_px) - (ty + (float(hv[1]) - cy)) * scale)
            for hv in pts_xy[hull.vertices]
        ]
        col = palette[idx % len(palette)]
        fill_col = (int(col[0] * 0.40), int(col[1] * 0.40), int(col[2] * 0.40), 255)
        draw.polygon(poly, fill=fill_col, outline=col)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def export_verified_3mf(
    out_3mf: Path,
    printer: str,
    plates_spec: list[tuple[str, list[PlateItem]]],
    title: str,
    layer_height: str = "0.20",
    run_slice_stats: bool = True,
) -> dict:
    assert BAMBU_BIN.exists(), f"Missing Bambu Studio CLI: {BAMBU_BIN}"
    printer = printer.upper()
    bed_w, bed_d, bed_h = PRINTER_BED[printer]
    proj_bytes, bbl_ver = _load_printer_settings(printer, layer_height=layer_height)
    n_fils = len(json.loads(proj_bytes.decode("utf-8")).get("filament_colour", ["#1C1E22"]))
    today_str = datetime.date.today().isoformat()
    plate_pitch = max(bed_w, bed_d) * 1.20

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
            m = trimesh.load(stl_path, force="mesh")
            vs = _rot_xy(np.asarray(m.vertices, dtype=np.float64), rot_z)
            ts = np.asarray(m.faces, dtype=np.int32)
            bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
            mx, my, mz = 0.5 * (bb_min + bb_max)
            hx, hy, hz = 0.5 * (bb_max - bb_min)
            x0, x1, y0, y1 = cx - hx, cx + hx, cy - hy, cy + hy
            assert x0 >= 3.0 and x1 <= bed_w - 3.0, f"[{printer} P{p_idx+1}] {name} X=[{x0:.1f},{x1:.1f}] out of {bed_w}mm!"
            assert y0 >= 3.0 and y1 <= bed_d - 3.0, f"[{printer} P{p_idx+1}] {name} Y=[{y0:.1f},{y1:.1f}] out of {bed_d}mm!"
            assert 2.0 * hz <= bed_h - 4.0, f"[{printer} P{p_idx+1}] {name} Z={2*hz:.1f} exceeds {bed_h}mm!"
            for onm, ox0, oy0, ox1, oy1 in placed_boxes:
                if max(ox0 - x1, x0 - ox1) < 3.0 and max(oy0 - y1, y0 - oy1) < 3.0:
                    raise RuntimeError(f"[{printer} P{p_idx+1}] Overlap (<3mm gap): {name} vs {onm}")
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
        p512 = render_plate_thumb(items, printer, 512)
        p128 = render_plate_thumb(items, printer, 128)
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
        f' <metadata name="Title">{xml_escape(title)}</metadata>\n'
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
    with tempfile.TemporaryDirectory(prefix="mw95v4_3mf_") as tmpdir:
        tmp_path = Path(tmpdir)
        raw_3mf = tmp_path / "raw_input.3mf"
        resaved_3mf = tmp_path / "resaved_native.3mf"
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

        subprocess.run(["taskkill", "/F", "/IM", "bambu-studio.exe"], capture_output=True)
        res = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(resaved_3mf), str(raw_3mf)],
            capture_output=True, text=True, timeout=240,
        )
        combined = (res.stdout or "") + "\n" + (res.stderr or "")
        assert res.returncode == 0 and resaved_3mf.exists(), f"Bambu CLI failed on {out_3mf.name}:\n{combined}"
        assert "invalid" not in combined.lower() and "error" not in combined.lower(), f"CLI warning/error:\n{combined}"

        with zipfile.ZipFile(resaved_3mf, "r") as zchk:
            root_el = ET.fromstring(zchk.read("Metadata/model_settings.config").decode("utf-8"))
            plates_el = root_el.findall("plate")
            counts = [len(p.findall("model_instance")) for p in plates_el]
            assert len(plates_el) == len(plates_spec), f"Plate count mismatch: {len(plates_el)} vs {len(plates_spec)}"

        shutil.copy2(resaved_3mf, out_3mf)
        print(f"  [CLI VERIFIED] {out_3mf.name} ({printer}): {len(plates_spec)} plate(s) {counts} ({out_3mf.stat().st_size/1024:.1f} KB)", flush=True)

        plate_stats = []
        if run_slice_stats:
            for p_idx, (p_title, _) in enumerate(plates_spec, start=1):
                s_dir = tmp_path / f"slice_p{p_idx}"
                s_dir.mkdir(exist_ok=True)
                subprocess.run(["taskkill", "/F", "/IM", "bambu-studio.exe"], capture_output=True)
                s_res = subprocess.run(
                    [str(BAMBU_BIN), "--slice", str(p_idx), "--outputdir", str(s_dir), str(out_3mf)],
                    capture_output=True, text=True, timeout=600,
                )
                assert s_res.returncode == 0, f"Slice failed on {out_3mf.name} plate {p_idx}:\n{s_res.stdout}\n{s_res.stderr}"
                g_files = list(s_dir.glob("*.gcode"))
                grams, t_str = 0.0, "unknown"
                if g_files:
                    txt = g_files[0].read_text(encoding="utf-8", errors="ignore")[:10000]
                    m_g = re.search(r"total filament weight \[g\]\s*:\s*([0-9.]+)", txt)
                    m_t = re.search(r"total estimated time:\s*([^;\r\n]+)", txt)
                    if m_g:
                        grams = float(m_g.group(1))
                    if m_t:
                        t_str = m_t.group(1).strip()
                plate_stats.append({"plate": p_idx, "title": p_title, "grams": round(grams, 1), "time": t_str})
                print(f"      Plate {p_idx} [Bambu CLI {printer}]: {p_title} | {grams:6.1f} g | {t_str}", flush=True)
        return {"file": out_3mf.name, "printer": printer, "plates": plate_stats}


def main() -> None:
    BMF_DIR.mkdir(parents=True, exist_ok=True)
    skip_existing = "--skip-existing" in sys.argv
    stats_path = V4_DIR / "mw95_v4_slice_stats.json"
    all_stats = json.loads(stats_path.read_text(encoding="utf-8")) if (skip_existing and stats_path.exists()) else []
    done_files = {s["file"] for s in all_stats}

    if not skip_existing:
        for old in list(BMF_DIR.glob("MW95v3_*.3mf")):
            old.unlink()
            print("Cleaned superseded v3 .3mf from 06_Bambu_3MF_Profile (preserved in v3_HolyShit_Wings):", old.name)

    def run_job(out_3mf: Path, printer: str, plates_spec, title: str):
        if skip_existing and out_3mf.exists() and (out_3mf.name in done_files or out_3mf.stat().st_size > 10000):
            print(f"  [SKIP EXISTING] {out_3mf.name} ({out_3mf.stat().st_size/1024:.1f} KB)", flush=True)
            return
        st = export_verified_3mf(out_3mf, printer, plates_spec, title=title)
        all_stats[:] = [s for s in all_stats if s["file"] != out_3mf.name] + [st]
        stats_path.write_text(json.dumps(all_stats, indent=2), encoding="utf-8")

    OV_BUST_H2S = {
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "default",
        "support_threshold_angle": "25",
        "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.2",
        "brim_type": "outer_only",
        "brim_width": "5",
        "wall_loops": "3",
        "sparse_infill_density": "10%",
        "sparse_infill_pattern": "gyroid",
    }
    OV_BUST_P2S = dict(OV_BUST_H2S, brim_width="4")
    OV_SLEEVE = {
        "enable_support": "0",
        "brim_type": "outer_only",
        "brim_width": "5",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
    }
    OV_CORE = {
        "enable_support": "0",
        "brim_type": "no_brim",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
    }
    OV_OPTIC_SOLID = {
        "enable_support": "0",
        "brim_type": "no_brim",
        "wall_loops": "4",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "alignedrectilinear",
    }

    d2_h2s = V4_DIR / "2Light_H2S"
    d2_p2s = V4_DIR / "2Light_P2S"
    d1_h2s = V4_DIR / "1Light_H2S"
    d1_p2s = V4_DIR / "1Light_P2S"

    # 1) 2-LIGHT DUAL-COLOR — H2S LARGE FLAGSHIP (`340x320x340`, 90° rotated bust -> 12.5" single-piece!)
    run_job(
        BMF_DIR / "MW95v4_2Light_H2S_LARGE_2Plate.3mf", "H2S",
        [
            (
                "Plate 1 - H2S LARGE 12.5in Dual-Light Dragon Bust (Any Color PLA)",
                [(d2_h2s / "01_MW95v4_2L_H2S_DragonBust_DualLight_ScaleUmbrellas.stl", "01_H2S_DualLight_DragonBust", 170.0, 160.0, 2, 90.0, OV_BUST_H2S)],
            ),
            (
                "Plate 2 - H2S Matte Black Dual-LED Core + ALL 3 Dual-Color Card Packs + 2x Masks",
                [
                    (d2_h2s / "03_MW95v4_2L_H2S_DualStar_WingCore_Chassis.stl",           "03_H2S_DualStar_WingCore",        52.0, 160.0, 1, 0.0, OV_CORE),
                    (d2_h2s / "04A_MW95v4_2L_H2S_Cards_Frostfire_Valstrax_LR.stl",        "04A_Frostfire_Valstrax_LR",      212.0, 260.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s / "04B_MW95v4_2L_H2S_Cards_Elden_TwinElement_4Wing_LR.stl",   "04B_Elden_TwinElement_4Wing_LR", 212.0, 190.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s / "04C_MW95v4_2L_H2S_Cards_Mecha_Magma_Matrix_LR.stl",        "04C_Mecha_Magma_Matrix_LR",      212.0, 120.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s / "05_MW95v4_2L_H2S_DropIn_ApertureMasks_1p2_1p5_x2.stl",     "05_Masks_LED1_1p2_1p5",          156.0,  54.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s / "05_MW95v4_2L_H2S_DropIn_ApertureMasks_1p2_1p5_x2.stl",     "05_Masks_LED2_1p2_1p5",          232.0,  54.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v4 2-Light Dual-Color Dragon Bust - H2S LARGE 12.5in (2-Plate)",
    )

    # 2) 2-LIGHT DUAL-COLOR — H2S FAST BENCH TEST (0 SUPPORTS!)
    run_job(
        BMF_DIR / "MW95v4_2Light_H2S_FastTest_2Plate.3mf", "H2S",
        [
            (
                "Plate 1 - H2S 0-Support Fast Test Sleeve + Dual-LED WingCore (Matte Black)",
                [
                    (d2_h2s / "02_MW95v4_2L_H2S_Fast_DualLight_BenchTest_Sleeve.stl", "02_H2S_Fast_DualLight_Sleeve", 112.0, 160.0, 1, 0.0, OV_SLEEVE),
                    (d2_h2s / "03_MW95v4_2L_H2S_DualStar_WingCore_Chassis.stl",       "03_H2S_DualStar_WingCore",     224.0, 160.0, 1, 0.0, OV_CORE),
                ],
            ),
            (
                "Plate 2 - H2S ALL 3 Dual-Color Swap-In Card Packs + 2x Masks (0 Supports)",
                [
                    (d2_h2s / "04A_MW95v4_2L_H2S_Cards_Frostfire_Valstrax_LR.stl",      "04A_Frostfire_Valstrax_LR",      170.0, 260.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s / "04B_MW95v4_2L_H2S_Cards_Elden_TwinElement_4Wing_LR.stl", "04B_Elden_TwinElement_4Wing_LR", 170.0, 190.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s / "04C_MW95v4_2L_H2S_Cards_Mecha_Magma_Matrix_LR.stl",      "04C_Mecha_Magma_Matrix_LR",      170.0, 120.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s / "05_MW95v4_2L_H2S_DropIn_ApertureMasks_1p2_1p5_x2.stl",   "05_Masks_LED1_1p2_1p5",          132.0,  54.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s / "05_MW95v4_2L_H2S_DropIn_ApertureMasks_1p2_1p5_x2.stl",   "05_Masks_LED2_1p2_1p5",          208.0,  54.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v4 2-Light Dual-Color Fast Bench Test - H2S (0 Supports)",
    )

    # 3) 2-LIGHT DUAL-COLOR — P2S COMPACT TROPHY (`256x256x256`)
    run_job(
        BMF_DIR / "MW95v4_2Light_P2S_Compact_2Plate.3mf", "P2S",
        [
            (
                "Plate 1 - P2S Compact 9.6in Dual-Light Dragon Bust (Any Color PLA)",
                [(d2_p2s / "01_MW95v4_2L_P2S_DragonBust_DualLight_ScaleUmbrellas.stl", "01_P2S_DualLight_DragonBust", 128.0, 128.0, 2, 0.0, OV_BUST_P2S)],
            ),
            (
                "Plate 2 - P2S Matte Black Dual-LED Core + ALL 3 Dual-Color Card Packs + 2x Masks",
                [
                    (d2_p2s / "03_MW95v4_2L_P2S_DualStar_WingCore_Chassis.stl",           "03_P2S_DualStar_WingCore",        40.0, 128.0, 1, 0.0, OV_CORE),
                    (d2_p2s / "04A_MW95v4_2L_P2S_Cards_Frostfire_Valstrax_LR.stl",        "04A_Frostfire_Valstrax_LR",      162.0, 214.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s / "04B_MW95v4_2L_P2S_Cards_Elden_TwinElement_4Wing_LR.stl",   "04B_Elden_TwinElement_4Wing_LR", 162.0, 158.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s / "04C_MW95v4_2L_P2S_Cards_Mecha_Magma_Matrix_LR.stl",        "04C_Mecha_Magma_Matrix_LR",      162.0, 102.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s / "05_MW95v4_2L_P2S_DropIn_ApertureMasks_1p2_1p5_x2.stl",     "05_Masks_LED1_1p2_1p5",          124.0,  46.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s / "05_MW95v4_2L_P2S_DropIn_ApertureMasks_1p2_1p5_x2.stl",     "05_Masks_LED2_1p2_1p5",          196.0,  46.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v4 2-Light Dual-Color Dragon Bust - P2S Compact (2-Plate)",
    )

    # 4) 2-LIGHT DUAL-COLOR — P2S 3-PRINTER PARALLEL FAST START (0 SUPPORTS, ~2.5h WALL CLOCK!)
    run_job(
        BMF_DIR / "MW95v4_2Light_P2S_3Printer_FastStart.3mf", "P2S",
        [
            (
                "Plate 1 - P2S 0-Support Fast Dual-Light Bench Sleeve",
                [(d2_p2s / "02_MW95v4_2L_P2S_Fast_DualLight_BenchTest_Sleeve.stl", "02_P2S_Fast_DualLight_Sleeve", 128.0, 128.0, 1, 0.0, OV_SLEEVE)],
            ),
            (
                "Plate 2 - P2S 0-Support Reusable Dual-Star WingCore",
                [(d2_p2s / "03_MW95v4_2L_P2S_DualStar_WingCore_Chassis.stl", "03_P2S_DualStar_WingCore", 128.0, 128.0, 1, 0.0, OV_CORE)],
            ),
            (
                "Plate 3 - P2S ALL 3 Dual-Color Card Packs + 2x Masks (0 Supports)",
                [
                    (d2_p2s / "04A_MW95v4_2L_P2S_Cards_Frostfire_Valstrax_LR.stl",      "04A_Frostfire_Valstrax_LR",      128.0, 214.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s / "04B_MW95v4_2L_P2S_Cards_Elden_TwinElement_4Wing_LR.stl", "04B_Elden_TwinElement_4Wing_LR", 128.0, 158.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s / "04C_MW95v4_2L_P2S_Cards_Mecha_Magma_Matrix_LR.stl",      "04C_Mecha_Magma_Matrix_LR",      128.0, 102.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s / "05_MW95v4_2L_P2S_DropIn_ApertureMasks_1p2_1p5_x2.stl",   "05_Masks_LED1_1p2_1p5",           92.0,  46.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s / "05_MW95v4_2L_P2S_DropIn_ApertureMasks_1p2_1p5_x2.stl",   "05_Masks_LED2_1p2_1p5",          164.0,  46.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v4 2-Light Dual-Color 3-Printer Fast Start - P2S (0 Supports)",
    )

    # 5) 1-LIGHT ZERO-GAP SCALE-UMBRELLA — H2S LARGE (`340x320x340`)
    run_job(
        BMF_DIR / "MW95v4_1Light_H2S_LARGE_2Plate.3mf", "H2S",
        [
            (
                "Plate 1 - H2S LARGE 12.5in 1-Light Scale-Umbrella Dragon Bust (Any Color PLA)",
                [(d1_h2s / "01_MW95v4_1L_H2S_DragonBust_ScaleUmbrellas.stl", "01_H2S_1Light_DragonBust", 170.0, 160.0, 2, 90.0, OV_BUST_H2S)],
            ),
            (
                "Plate 2 - H2S Matte Black 1-Light Core + Valstrax & Elden Zero-Gap Cards + Masks",
                [
                    (d1_h2s / "03_MW95v4_1L_H2S_SingleStar_WingCore.stl",           "03_H2S_SingleStar_WingCore",   96.0, 160.0, 1, 0.0, OV_CORE),
                    (d1_h2s / "04A_MW95v4_1L_H2S_Cards_Valstrax_ZeroGap_LR.stl",    "04A_Valstrax_ZeroGap_LR",     225.0, 232.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d1_h2s / "04B_MW95v4_1L_H2S_Cards_Elden4Wing_ZeroGap_LR.stl",  "04B_Elden4Wing_ZeroGap_LR",   225.0, 156.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d1_h2s / "05_MW95v4_1L_H2S_DropIn_ApertureMasks_1p2_1p5.stl",  "05_Masks_1p2_1p5",            225.0,  86.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v4 1-Light Zero-Gap Scale-Umbrella Dragon - H2S LARGE 12.5in",
    )

    # 6) 1-LIGHT ZERO-GAP SCALE-UMBRELLA — P2S COMPACT (`256x256x256`)
    run_job(
        BMF_DIR / "MW95v4_1Light_P2S_Compact_2Plate.3mf", "P2S",
        [
            (
                "Plate 1 - P2S Compact 9.6in 1-Light Scale-Umbrella Dragon Bust (Any Color PLA)",
                [(d1_p2s / "01_MW95v4_1L_P2S_DragonBust_ScaleUmbrellas.stl", "01_P2S_1Light_DragonBust", 128.0, 128.0, 2, 0.0, OV_BUST_P2S)],
            ),
            (
                "Plate 2 - P2S Matte Black 1-Light Core + Valstrax & Elden Zero-Gap Cards + Masks",
                [
                    (d1_p2s / "03_MW95v4_1L_P2S_SingleStar_WingCore.stl",          "03_P2S_SingleStar_WingCore",   66.0, 128.0, 1, 0.0, OV_CORE),
                    (d1_p2s / "04A_MW95v4_1L_P2S_Cards_Valstrax_ZeroGap_LR.stl",   "04A_Valstrax_ZeroGap_LR",     174.0, 186.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d1_p2s / "04B_MW95v4_1L_P2S_Cards_Elden4Wing_ZeroGap_LR.stl", "04B_Elden4Wing_ZeroGap_LR",   174.0, 126.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d1_p2s / "05_MW95v4_1L_P2S_DropIn_ApertureMasks_1p2_1p5.stl", "05_Masks_1p2_1p5",            174.0,  72.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v4 1-Light Zero-Gap Scale-Umbrella Dragon - P2S Compact",
    )

    # Mirror summary JSON & clean temp _tmp_*.stl files in v4 subfolders
    (V4_DIR / "mw95_v4_slice_stats.json").write_text(json.dumps(all_stats, indent=2), encoding="utf-8")
    for sub in (d1_p2s, d1_h2s, d2_p2s, d2_h2s):
        for tmp in sub.glob("_tmp_*.stl"):
            tmp.unlink()
    print("\nALL 6 BAMBU STUDIO H2S & P2S .3MF FILES CLI-VERIFIED & LIVE-SLICED!", flush=True)


if __name__ == "__main__":
    main()
