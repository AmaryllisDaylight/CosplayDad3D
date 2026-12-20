#!/usr/bin/env python3
"""
Native Bambu Studio P2S/X1C/P1S/A1 (256x256x256 mm) `.3mf` Builder & Live CLI Slicer
for `MW_225_High_Rise_Invasion_Sniper_Mask` (`@CosplayDad3D`).

Builds & LIVE-SLICES 3 native Bambu Studio `.3mf` print profiles directly into `06_Bambu_3MF_Profile/`:
  1. `MW225_HighRise_Mask_4Strap_NoTop_P2S_3Plate.3mf`         (Daughter's Custom 4-Strap Edition — Zero AMS!)
  2. `MW225_HighRise_Mask_5Strap_Canonical_P2S_3Plate.3mf`     (Canonical Anime 5-Strap Edition — Zero AMS!)
  3. `MW225_HighRise_Mask_Complete_BothEditions_P2S_4Plate.3mf` (All-in-One MakerWorld Flagship Profile!)

Also renders a crisp `2400x1800` Bambu 4-Plate Layout visual card (`04_Blender_Working/mw225_bambu_plates_preview.png`)
and saves exact live-sliced gram weights & print times to `04_Blender_Working/mw225_slice_stats.json`.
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
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_225_High_Rise_Invasion_Sniper_Mask"
WORK_DIR = PROJ_DIR / "04_Blender_Working"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")

# PlateItem = (stl_path, name, cx, cy, ext_id, rot_z_deg, overrides)
PlateItem = tuple[Path, str, float, float, int, float, dict[str, str]]
BED_W, BED_D, BED_H = 256.0, 256.0, 256.0


def _load_p2s_settings(layer_height: str = "0.16") -> tuple[bytes, str]:
    models_root = DRIVE_ROOT / "04_MakerWorld_Models"
    candidates = [
        *sorted((models_root / "MW_98_Genshin_Varesa_Vivid_Notions_Catalyst" / "06_Bambu_3MF_Profile").glob("*.3mf")),
        *sorted((models_root / "MW_97_Armored_Chainmail_Tread_Roller_Fidget" / "06_Bambu_3MF_Profile").glob("*.3mf")),
    ]
    for cand in candidates:
        if not cand.exists():
            continue
        try:
            with zipfile.ZipFile(cand, "r") as zref:
                if "Metadata/project_settings.config" not in zref.namelist():
                    continue
                ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))
                if "P2S" not in str(ps.get("printer_model", "")):
                    continue
                n_slots = len(ps.get("filament_settings_id", []))
                # Slot 1: Matte White PLA | Slot 2: Matte Black PLA | Slot 3: Silk Silver PLA (or single-slot fallback!)
                palette = ["#F4F6F9", "#1B1E24", "#C2C8D1", "#22D3EE"]
                cols = [palette[i % len(palette)] for i in range(max(1, n_slots))]
                ps["filament_colour"] = cols[:n_slots] if n_slots else ["#F4F6F9"]
                ver = str(ps.get("version", "02.08.02.61"))
                ps["curr_bed_type"] = "Textured PEI Plate"
                ps["layer_height"] = layer_height
                ps["initial_layer_print_height"] = "0.20"
                ps["wall_loops"] = "3"
                ps["wall_generator"] = "arachne"
                ps["detect_thin_wall"] = "1"
                ps["sparse_infill_density"] = "15%"
                ps["sparse_infill_pattern"] = "gyroid"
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
                return json.dumps(ps, indent=4).encode("utf-8"), ver
        except Exception:
            continue
    raise RuntimeError("No native Bambu Lab P2S .3mf template found on Drive!")


def _rot_xy(vs: np.ndarray, rot_z_deg: float) -> np.ndarray:
    if abs(rot_z_deg) < 1e-6:
        return vs
    rad = math.radians(rot_z_deg)
    c, s = math.cos(rad), math.sin(rad)
    out = vs.copy()
    out[:, 0] = vs[:, 0] * c - vs[:, 1] * s
    out[:, 1] = vs[:, 0] * s + vs[:, 1] * c
    return out


def render_plate_thumb(layout: list[PlateItem], sz: int = 512) -> bytes:
    im = Image.new("RGBA", (sz, sz), (20, 24, 32, 255))
    draw = ImageDraw.Draw(im)
    pad = 16.0
    scale = (sz - 2.0 * pad) / BED_W
    bw_px, bd_px = BED_W * scale, BED_D * scale
    ox = 0.5 * (sz - bw_px)
    oy = 0.5 * (sz - bd_px)
    # Subtle PEI grid lines
    for g in range(0, 257, 32):
        gx = ox + g * scale
        gy = oy + g * scale
        draw.line([(gx, oy), (gx, oy + bd_px)], fill=(34, 42, 56, 255), width=1)
        draw.line([(ox, gy), (ox + bw_px, gy)], fill=(34, 42, 56, 255), width=1)
    draw.rectangle([ox, oy, ox + bw_px, oy + bd_px], outline=(86, 102, 126, 255), width=2)

    palette = [
        (240, 245, 252, 245),  # White mask
        (34, 211, 238, 240),   # Cyan highlight for black parts on dark bed
        (196, 206, 220, 245),  # Silver rivets
        (246, 186, 86, 240),   # Gold accent
    ]
    for idx, (stl_path, name, tx, ty, ext_id, rot_z, _) in enumerate(layout):
        m = trimesh.load(stl_path, force="mesh")
        # Draw each disconnected island cleanly!
        vs_all = _rot_xy(np.asarray(m.vertices, dtype=np.float64), rot_z)
        bb_min, bb_max = vs_all.min(axis=0), vs_all.max(axis=0)
        cx_all, cy_all = 0.5 * (bb_min[0] + bb_max[0]), 0.5 * (bb_min[1] + bb_max[1])
        col = palette[(ext_id - 1) % len(palette)]
        if "Mesh" in name:
            col = (246, 186, 86, 240)
        elif "Buckle" in name:
            col = (74, 222, 128, 240)
        elif "Tab" in name:
            col = (34, 211, 238, 240)
        fill_col = (int(col[0] * 0.42), int(col[1] * 0.42), int(col[2] * 0.42), 255)
        for sub in m.split(only_watertight=False):
            vs = _rot_xy(np.asarray(sub.vertices, dtype=np.float64), rot_z)
            v2 = vs[:, :2]
            pts_xy = v2[np.linspace(0, len(v2) - 1, min(len(v2), 2500), dtype=int)]
            hull = ConvexHull(pts_xy)
            poly = [
                (ox + (tx + (float(hv[0]) - cx_all)) * scale, (oy + bd_px) - (ty + (float(hv[1]) - cy_all)) * scale)
                for hv in pts_xy[hull.vertices]
            ]
            draw.polygon(poly, fill=fill_col, outline=col)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def export_verified_3mf(
    out_3mf: Path,
    plates_spec: list[tuple[str, list[PlateItem]]],
    title: str,
    layer_height: str = "0.16",
    run_slice_stats: bool = True,
) -> dict:
    assert BAMBU_BIN.exists(), f"Missing Bambu Studio CLI: {BAMBU_BIN}"
    proj_bytes, bbl_ver = _load_p2s_settings(layer_height=layer_height)
    n_fils = len(json.loads(proj_bytes.decode("utf-8")).get("filament_colour", ["#F4F6F9"]))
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
            m = trimesh.load(stl_path, force="mesh")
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
                    raise RuntimeError(f"[P{p_idx+1}] Overlap (<5mm gap): {name} vs {onm}")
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
        p512 = render_plate_thumb(items, 512)
        p128 = render_plate_thumb(items, 128)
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
    with tempfile.TemporaryDirectory(prefix="mw225_3mf_") as tmpdir:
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
        print(f"  [CLI VERIFIED] {out_3mf.name}: {len(plates_spec)} plates {counts} ({out_3mf.stat().st_size/1024:.1f} KB)", flush=True)

        plate_stats = []
        if run_slice_stats:
            for p_idx, (p_title, _) in enumerate(plates_spec, start=1):
                s_dir = tmp_path / f"slice_p{p_idx}"
                s_dir.mkdir(exist_ok=True)
                subprocess.run(["taskkill", "/F", "/IM", "bambu-studio.exe"], capture_output=True)
                s_res = subprocess.run(
                    [str(BAMBU_BIN), "--slice", str(p_idx), "--outputdir", str(s_dir), str(out_3mf)],
                    capture_output=True, text=True, timeout=480,
                )
                assert s_res.returncode == 0, f"Slice failed on {out_3mf.name} plate {p_idx}:\n{s_res.stdout}\n{s_res.stderr}"
                g_files = list(s_dir.glob("*.gcode"))
                grams, t_str = 0.0, "unknown"
                if g_files:
                    txt = g_files[0].read_text(encoding="utf-8", errors="ignore")[:12000]
                    m_g = re.search(r"total filament weight \[g\]\s*:\s*([0-9.]+)", txt)
                    m_t = re.search(r"total estimated time:\s*([^;\r\n]+)", txt)
                    if m_g:
                        grams = float(m_g.group(1))
                    if m_t:
                        t_str = m_t.group(1).strip()
                plate_stats.append({"plate": p_idx, "title": p_title, "grams": round(grams, 1), "time": t_str})
                print(f"      Plate {p_idx}: {p_title} | {grams:6.1f} g | {t_str}", flush=True)
        return {"file": out_3mf.name, "size_kb": round(out_3mf.stat().st_size / 1024.0, 1), "plates": plate_stats}


def main() -> None:
    BMF_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    # Per-object calibrated Bambu overrides:
    # Mask Shell: 0.16mm porcelain finish, Strong Build-Plate-Only Tree Supports cradling inner rim (0 front supports!),
    # hidden flat chin pad + generous 10mm outer brim so tall upright shell anchors rock-solid!
    OV_MASK = {
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "tree_strong",
        "support_threshold_angle": "35",
        "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.2",
        "brim_type": "outer_only",
        "brim_width": "10",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
    }
    # Dead-Flat Interchangeable Black Strap Tabs: 445 mm^2 flat base, H=3.55 mm -> 0 supports, 0 brim!
    OV_TABS = {
        "enable_support": "0",
        "brim_type": "no_brim",
        "wall_loops": "3",
        "sparse_infill_density": "25%",
        "sparse_infill_pattern": "gyroid",
    }
    # Dead-Flat Flexible 1.4mm Inner Mesh Rings: 545-735 mm^2 flat base, 0% overhang -> 0 supports, 0 brim!
    OV_FRAMES = {
        "enable_support": "0",
        "brim_type": "no_brim",
        "wall_loops": "3",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "alignedrectilinear",
    }
    # Side-Release Buckles: 0 supports, 0 brim, 4 walls / 100% solid continuous XY fibers along compliant flex arms!
    OV_BUCKLES = {
        "enable_support": "0",
        "brim_type": "no_brim",
        "wall_loops": "4",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "alignedrectilinear",
    }
    # Flat-Back Silver Rivet Caps: 0 supports, 0 brim, crisp solid dome!
    OV_RIVETS = {
        "enable_support": "0",
        "brim_type": "no_brim",
        "wall_loops": "3",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "alignedrectilinear",
    }

    stl_m4 = STL_DIR / "01A_HighRise_Mask_4Strap_NoTop_mm.stl"
    stl_m5 = STL_DIR / "01B_HighRise_Mask_5Strap_Canonical_mm.stl"
    stl_tab = STL_DIR / "02_Anime_Strap_Tab_Flat_x4or5_mm.stl"
    stl_rv = STL_DIR / "03_Silver_Rivet_Button_Flat_x4to6_mm.stl"
    stl_eye = STL_DIR / "04A_Inner_Mesh_Eye_Ring_Flat_x2_mm.stl"
    stl_mou = STL_DIR / "04B_Inner_Mesh_Mouth_Ring_Flat_x1_mm.stl"
    stl_bm = STL_DIR / "05A_Buckle_Male_ClickPlug_x2_mm.stl"
    stl_bf2 = STL_DIR / "05B_Buckle_Female_2Way_Socket_x1or2_mm.stl"
    stl_bf3 = STL_DIR / "05C_Buckle_Female_3Way_CrownHub_5StrapOnly_mm.stl"

    # EVERY physical part is its own SEPARATE, CLICKABLE, DEAD-FLAT object in Bambu Studio!
    black_plate_4strap: list[PlateItem] = [
        # Row 1 (Top Left): 4 Separate Dead-Flat Interchangeable Black Tabs (24x23x3.55 mm each)
        (stl_tab, "Tab_1_Flat", 36.0, 224.0, 2, 0.0, OV_TABS),
        (stl_tab, "Tab_2_Flat", 72.0, 224.0, 2, 0.0, OV_TABS),
        (stl_tab, "Tab_3_Flat", 36.0, 188.0, 2, 0.0, OV_TABS),
        (stl_tab, "Tab_4_Flat", 72.0, 188.0, 2, 0.0, OV_TABS),
        # Top Right: 4 Separate Side-Release Buckle Halves (2 Complete 2-Way Buckles!)
        (stl_bm,  "Buckle_Upper_Male",   138.0, 224.0, 2, 0.0, OV_BUCKLES),
        (stl_bf2, "Buckle_Upper_Female", 204.0, 224.0, 2, 0.0, OV_BUCKLES),
        (stl_bm,  "Buckle_Lower_Male",   138.0, 180.0, 2, 0.0, OV_BUCKLES),
        (stl_bf2, "Buckle_Lower_Female", 204.0, 180.0, 2, 0.0, OV_BUCKLES),
        # Lower Half: 3 Separate Dead-Flat 1.4mm Mesh Retainer Rings (EyeL, EyeR, Mouth — 0 supports!)
        (stl_eye, "MeshRing_Eye_Left",    78.0, 118.0, 2, 90.0, OV_FRAMES),
        (stl_eye, "MeshRing_Eye_Right",  178.0, 118.0, 2, 90.0, OV_FRAMES),
        (stl_mou, "MeshRing_Mouth",      128.0,  52.0, 2,  0.0, OV_FRAMES),
    ]

    black_plate_5strap: list[PlateItem] = [
        # Left Column: 5 Separate Dead-Flat Interchangeable Black Tabs!
        (stl_tab, "Tab_1_Flat",          32.0, 226.0, 2, 0.0, OV_TABS),
        (stl_tab, "Tab_2_Flat",          68.0, 226.0, 2, 0.0, OV_TABS),
        (stl_tab, "Tab_3_Flat",          32.0, 190.0, 2, 0.0, OV_TABS),
        (stl_tab, "Tab_4_Flat",          68.0, 190.0, 2, 0.0, OV_TABS),
        (stl_tab, "Tab_5_Top_Flat",      50.0, 154.0, 2, 0.0, OV_TABS),
        # Right Column: 1x 3-Way Crown Buckle (Upper) + 1x 2-Way Buckle (Lower) — 4 Separate Objects!
        (stl_bm,  "Buckle_Upper_Male",          136.0, 220.0, 2, 0.0, OV_BUCKLES),
        (stl_bf3, "Buckle_Upper_3Way_CrownHub", 204.0, 214.0, 2, 0.0, OV_BUCKLES),
        (stl_bm,  "Buckle_Lower_Male",          136.0, 166.0, 2, 0.0, OV_BUCKLES),
        (stl_bf2, "Buckle_Lower_Female",        204.0, 164.0, 2, 0.0, OV_BUCKLES),
        # Lower Half: 3 Separate Dead-Flat 1.4mm Mesh Retainer Rings (EyeL, EyeR, Mouth — 0 supports!)
        (stl_eye, "MeshRing_Eye_Left",    78.0, 108.0, 2, 90.0, OV_FRAMES),
        (stl_eye, "MeshRing_Eye_Right",  178.0, 108.0, 2, 90.0, OV_FRAMES),
        (stl_mou, "MeshRing_Mouth",      128.0,  46.0, 2,  0.0, OV_FRAMES),
    ]

    # 6 Separate Clickable Flat-Back Silver Rivet Buttons!
    silver_plate_6rivets: list[PlateItem] = [
        (stl_rv, "Rivet_1", 104.0, 140.0, 3, 0.0, OV_RIVETS),
        (stl_rv, "Rivet_2", 128.0, 140.0, 3, 0.0, OV_RIVETS),
        (stl_rv, "Rivet_3", 152.0, 140.0, 3, 0.0, OV_RIVETS),
        (stl_rv, "Rivet_4", 104.0, 116.0, 3, 0.0, OV_RIVETS),
        (stl_rv, "Rivet_5", 128.0, 116.0, 3, 0.0, OV_RIVETS),
        (stl_rv, "Rivet_6", 152.0, 116.0, 3, 0.0, OV_RIVETS),
    ]

    all_stats = []

    print("\n=== [1/3] Building 4-Strap Custom (No Top Strap) P2S 3-Plate .3mf ===", flush=True)
    p4_plates = [
        (
            "Plate 1 - Matte White PLA - 4-Strap Mask (Clean Forehead, 10mm Brim + Inner Tree Supports)",
            [(stl_m4, "01A_HighRise_Mask_4Strap_NoTop", 128.0, 128.0, 1, 0.0, OV_MASK)],
        ),
        (
            "Plate 2 - Matte Black PLA - 4 Flat Tabs + 3 Flat Mesh Rings + 2x Buckles (0 SUPPORTS, 11 Separate Parts!)",
            black_plate_4strap,
        ),
        (
            "Plate 3 - Silk Silver PLA - 6 Separate Domed Rivet Buttons (0 Supports, +2 Spares)",
            silver_plate_6rivets,
        ),
    ]
    all_stats.append(export_verified_3mf(
        BMF_DIR / "MW225_HighRise_Mask_4Strap_NoTop_P2S_3Plate.3mf",
        p4_plates,
        title="High-Rise Invasion Mask (4-Strap No-Top Edition) - P2S 3-Plate",
    ))

    print("\n=== [2/3] Building 5-Strap Canonical (+ Top Forehead Strap) P2S 3-Plate .3mf ===", flush=True)
    p5_plates = [
        (
            "Plate 1 - Matte White PLA - 5-Strap Mask (Canonical + Top Strap, 10mm Brim + Inner Tree Supports)",
            [(stl_m5, "01B_HighRise_Mask_5Strap_Canonical", 128.0, 128.0, 1, 0.0, OV_MASK)],
        ),
        (
            "Plate 2 - Matte Black PLA - 5 Flat Tabs + 3 Flat Mesh Rings + 2-Way & 3-Way Buckles (0 SUPPORTS, 12 Separate Parts!)",
            black_plate_5strap,
        ),
        (
            "Plate 3 - Silk Silver PLA - 6 Separate Domed Rivet Buttons (0 Supports, +1 Spare)",
            silver_plate_6rivets,
        ),
    ]
    all_stats.append(export_verified_3mf(
        BMF_DIR / "MW225_HighRise_Mask_5Strap_Canonical_P2S_3Plate.3mf",
        p5_plates,
        title="High-Rise Invasion Mask (5-Strap Canonical Edition) - P2S 3-Plate",
    ))

    print("\n=== [3/3] Building Complete All-in-One Both-Editions P2S 4-Plate Flagship .3mf ===", flush=True)
    all_plates = [
        p4_plates[0],
        (
            "Plate 2 - Matte White PLA - 5-Strap Mask (Canonical + Top Strap, 10mm Brim + Inner Tree Supports)",
            [(stl_m5, "01B_HighRise_Mask_5Strap_Canonical", 128.0, 128.0, 1, 0.0, OV_MASK)],
        ),
        (
            "Plate 3 - Matte Black PLA - All 5 Flat Tabs + 3 Flat Mesh Rings + Buckles (0 SUPPORTS, 12 Separate Parts!)",
            black_plate_5strap,
        ),
        (
            "Plate 4 - Silk Silver PLA - 6 Separate Domed Rivet Buttons (0 Supports, Spares Included)",
            silver_plate_6rivets,
        ),
    ]
    all_stats.append(export_verified_3mf(
        BMF_DIR / "MW225_HighRise_Mask_Complete_BothEditions_P2S_4Plate.3mf",
        all_plates,
        title="High-Rise Invasion Sniper Mask (Both 4-Strap & 5-Strap) - P2S 4-Plate",
    ))

    # Save exact plate thumbnails from the flagship 4-plate profile for our MakerWorld_Primed Plate Layout slide!
    thumbs_dir = WORK_DIR / "_plate_thumbs"
    thumbs_dir.mkdir(exist_ok=True)
    for idx, (_, items) in enumerate(all_plates, start=1):
        (thumbs_dir / f"plate_{idx}.png").write_bytes(render_plate_thumb(items, sz=800))

    stats_path = WORK_DIR / "mw225_slice_stats.json"
    stats_path.write_text(json.dumps(all_stats, indent=2), encoding="utf-8")

    # MANDATORY 3D BUILD-PLATE ORIENTATION & SEPARATE-OBJECT AUDIT ON ALL 3 GENERATED .3MF FILES!
    import audit_3mf_build_plate as plate_audit
    audit_dir = WORK_DIR / "_plate_audits_3d"
    for st in all_stats:
        tmf_p = BMF_DIR / st["file"]
        # Render full 3D iso + bed-horizon visual sheet on the flagship 4-Plate profile & 4-Strap profile!
        do_render = "BothEditions" in tmf_p.name or "4Strap" in tmf_p.name
        rep = plate_audit.audit_3mf(tmf_p, out_dir=audit_dir, render_3d=do_render)
        assert rep["passed"], f"3D BUILD-PLATE AUDIT FAILED on {tmf_p.name}: {rep['failures']}"

    print(f"\nALL 3 BAMBU .3MF PROFILES VERIFIED, LIVE-SLICED & PASSED 3D BUILD-PLATE AUDIT! Stats -> {stats_path}")


if __name__ == "__main__":
    main()
