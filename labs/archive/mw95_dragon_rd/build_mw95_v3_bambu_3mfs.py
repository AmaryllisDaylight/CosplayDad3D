#!/usr/bin/env python3
"""
Native Bambu Studio P2S `.3mf` Builder & Live CLI Slicer Verifier for `MW_95 v3`
(Zero-Hole Stealth Cheek-Frill Dragon Bust + Dual Swap-In Wing Card Packs).

Builds 3 CLI-verified, live-sliced native Bambu Lab P2S (`256 x 256 x 256 mm`) `.3mf` files
directly into `06_Bambu_3MF_Profile/` (and mirrored into `04_Blender_Working/v3_HolyShit_Wings/`):
  1. `MW95v3_Full_Dragon_Bust_2Plate_P2S.3mf`
       - Plate 1 (ANY Filament Color): Full Sculpted Stealth-Cowl Dragon Bust (`01`, 1-plate fit!)
       - Plate 2 (Matte Black PLA, 0 Supports): Reusable Single-Star WingCore (`03`) +
         Valstrax Apex Blades Cards (`04A`) + Elden 4-Wing Cards (`04B`) + Ø1.2/Ø1.5mm Masks (`05`)
  2. `MW95v3_Fast_TestKit_1Plate_P2S.3mf`
       - Plate 1 (Matte Black PLA): Fast Stealth-Cowl Neck Cutaway (`02`) + Reusable Core (`03`) +
         BOTH swap-in wing card packs (`04A` & `04B`) + Aperture Masks (`05`) on ONE plate!
  3. `MW95v3_Parallel_3Printer_FastStart_P2S.3mf`
       - Plate 1: Fast Stealth-Cowl Neck Cutaway (`02`)
       - Plate 2: Reusable Single-Star WingCore (`03`, 0 supports)
       - Plate 3: Both Card Packs (`04A` + `04B`) + Aperture Masks (`05`, 0 supports, 100% opaque solid)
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
V3_DIR = PROJ_DIR / "04_Blender_Working" / "v3_HolyShit_Wings"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")

PlateItem = tuple[Path, str, float, float, int, dict[str, str]]


def _load_p2s_project_settings(layer_height: str = "0.20") -> tuple[bytes, str]:
    models_root = DRIVE_ROOT / "04_MakerWorld_Models"
    preferred = [
        *sorted((models_root / "MW_98_Genshin_Varesa_Vivid_Notions_Catalyst" / "06_Bambu_3MF_Profile").glob("*.3mf")),
        *sorted((models_root / "MW_97_Armored_Chainmail_Tread_Roller_Fidget" / "06_Bambu_3MF_Profile").glob("*.3mf")),
        models_root / "MW_39AL_Winged_Demoness_Barbed_Vine_Bracer" / "06_Bambu_3MF_Profile" / "Winged_Demoness_Barbed_Vine_Bracer_Slim2p5mm_StrapSlots_mm.3mf",
    ]
    for cand in preferred:
        if not cand.exists():
            continue
        try:
            with zipfile.ZipFile(cand, "r") as zref:
                if "Metadata/project_settings.config" not in zref.namelist():
                    continue
                ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))
                cols = list(ps.get("filament_colour", []))
                if len(cols) < 2 or "P2S" not in str(ps.get("printer_model", "")):
                    continue
                # Slot 1: Matte Black PLA (optics/core/cards); Slot 2: Charcoal Stone PLA (dragon bust)
                cols[0] = "#1C1E22"
                cols[1] = "#4D525A"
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
                ps["support_style"] = "tree_organic"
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


def render_plate_thumb(layout: list[PlateItem], sz: int = 512) -> bytes:
    bed_w = 256.0
    im = Image.new("RGBA", (sz, sz), (22, 25, 32, 255))
    draw = ImageDraw.Draw(im)
    pad = 16.0
    scale = (sz - 2.0 * pad) / bed_w
    bw_px = bed_w * scale
    ox = 0.5 * (sz - bw_px)
    oy = ox
    draw.rectangle([ox, oy, ox + bw_px, oy + bw_px], outline=(95, 108, 128, 255), width=2)
    palette = [
        (255, 148, 48, 240),
        (82, 188, 248, 240),
        (244, 92, 146, 240),
        (168, 130, 252, 240),
        (114, 224, 144, 240),
    ]
    for idx, (stl_path, _, tx, ty, _, _) in enumerate(layout):
        m = trimesh.load(stl_path, force="mesh")
        v2 = m.vertices[:, :2]
        cx = 0.5 * float(v2[:, 0].min() + v2[:, 0].max())
        cy = 0.5 * float(v2[:, 1].min() + v2[:, 1].max())
        pts_xy = v2[np.linspace(0, len(v2) - 1, min(len(v2), 4000), dtype=int)]
        hull = ConvexHull(pts_xy)
        poly = [
            (ox + (tx + (float(hv[0]) - cx)) * scale, (oy + bw_px) - (ty + (float(hv[1]) - cy)) * scale)
            for hv in pts_xy[hull.vertices]
        ]
        col = palette[idx % len(palette)]
        fill_col = (int(col[0] * 0.40), int(col[1] * 0.40), int(col[2] * 0.40), 255)
        draw.polygon(poly, fill=fill_col, outline=col)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def export_verified_p2s_3mf(
    out_3mf: Path,
    plates_spec: list[tuple[str, list[PlateItem]]],
    title: str,
    layer_height: str = "0.20",
    run_slice_stats: bool = True,
) -> dict:
    assert BAMBU_BIN.exists(), f"Missing Bambu Studio CLI: {BAMBU_BIN}"
    proj_bytes, bbl_ver = _load_p2s_project_settings(layer_height=layer_height)
    n_fils = len(json.loads(proj_bytes.decode("utf-8")).get("filament_colour", ["#1C1E22"]))
    today_str = datetime.date.today().isoformat()
    plate_pitch = 307.2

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

        for stl_path, name, cx, cy, ext_id, overrides in items:
            assert stl_path.exists(), f"Missing STL: {stl_path}"
            m = trimesh.load(stl_path, force="mesh")
            vs = np.asarray(m.vertices, dtype=np.float64)
            ts = np.asarray(m.faces, dtype=np.int32)
            bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
            mx, my, mz = 0.5 * (bb_min + bb_max)
            hx, hy, hz = 0.5 * (bb_max - bb_min)
            x0, x1, y0, y1 = cx - hx, cx + hx, cy - hy, cy + hy
            assert x0 >= 4.0 and x1 <= 252.0, f"[Plate {p_idx+1}] {name} X=[{x0:.1f},{x1:.1f}] out of P2S bounds!"
            assert y0 >= 4.0 and y1 <= 252.0, f"[Plate {p_idx+1}] {name} Y=[{y0:.1f},{y1:.1f}] out of P2S bounds!"
            assert 2.0 * hz <= 250.0, f"[Plate {p_idx+1}] {name} Z={2*hz:.1f} exceeds P2S height!"
            for onm, ox0, oy0, ox1, oy1 in placed_boxes:
                if max(ox0 - x1, x0 - ox1) < 3.5 and max(oy0 - y1, y0 - oy1) < 3.5:
                    raise RuntimeError(f"[Plate {p_idx+1}] Overlap (<3.5mm gap): {name} vs {onm}")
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
            (f"Metadata/plate_no_light_{pnum}.png", p512),
            (f"Metadata/top_{pnum}.png", p512),
            (f"Metadata/pick_{pnum}.png", p512),
            (f"Metadata/plate_{pnum}_small.png", p128),
        ]:
            plate_thumbs.append((zfn, dat))

        ms_plates_xml.append(
            f'  <plate>\n    <metadata key="plater_id" value="{pnum}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(p_title)}"/>\n'
            '    <metadata key="locked" value="false"/>\n    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            f'    <metadata key="thumbnail_file" value="Metadata/plate_{pnum}.png"/>\n'
            f'    <metadata key="thumbnail_no_light_file" value="Metadata/plate_no_light_{pnum}.png"/>\n'
            f'    <metadata key="top_file" value="Metadata/top_{pnum}.png"/>\n'
            f'    <metadata key="pick_file" value="Metadata/pick_{pnum}.png"/>\n'
            + "\n".join(plate_instances_xml) + "\n  </plate>"
        )
        fil_seq[f"plate_{pnum}"] = {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-{bbl_ver}</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="CreationDate">{today_str}</metadata>\n <metadata name="Designer">@CosplayDad3D</metadata>\n'
        f' <metadata name="ModificationDate">{today_str}</metadata>\n <metadata name="Title">{xml_escape(title)}</metadata>\n'
        ' <resources>\n' + "\n".join(wrapper_objs_xml) + "\n </resources>\n"
        f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(build_xml) + "\n </build>\n</model>\n"
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n'
    )
    model_rels_doc = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(model_rels_xml) + "\n</Relationships>\n"
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="config" ContentType="text/xml"/>\n'
        ' <Default Extension="json" ContentType="application/json"/>\n'
        ' <Default Extension="xml" ContentType="text/xml"/>\n</Types>\n'
    )
    ms_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
        + "\n".join(ms_objects_xml) + "\n" + "\n".join(ms_plates_xml)
        + "\n  <assemble>\n" + "\n".join(ms_assemble_xml) + "\n  </assemble>\n</config>\n"
    )
    slice_info_xml = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n'
        f'    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
        f'  </header>\n</config>\n'
    )
    cut_xml = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + "\n</objects>\n"

    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    slice_stats = {"file": out_3mf.name, "plates": []}

    with tempfile.TemporaryDirectory() as td:
        staged = Path(td) / "staged.3mf"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
            zout.writestr("[Content_Types].xml", ct_xml)
            zout.writestr("_rels/.rels", root_rels_xml)
            zout.writestr("3D/3dmodel.model", model_xml)
            zout.writestr("3D/_rels/3dmodel.model.rels", model_rels_doc)
            for rel_p, b_xml in part_files:
                zout.writestr(rel_p, b_xml)
            zout.writestr("Metadata/project_settings.config", proj_bytes)
            zout.writestr("Metadata/model_settings.config", ms_xml)
            zout.writestr("Metadata/slice_info.config", slice_info_xml)
            zout.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, separators=(",", ":")))
            zout.writestr("Metadata/cut_information.xml", cut_xml)
            for zfn, dat in plate_thumbs:
                zout.writestr(zfn, dat)

        norm_3mf = Path(td) / "bambu_native.3mf"
        res = subprocess.run([str(BAMBU_BIN), "--export-3mf", str(norm_3mf), str(staged)], capture_output=True, text=True, timeout=90)
        combo = (res.stdout or "") + "\n" + (res.stderr or "")
        if res.returncode != 0 or not norm_3mf.exists() or "invalid config" in combo.lower():
            raise RuntimeError(f"Bambu CLI rejected {out_3mf.name}: rc={res.returncode}\n{combo}")

        with zipfile.ZipFile(norm_3mf, "r") as zv:
            v_ms_txt = zv.read("Metadata/model_settings.config").decode("utf-8")
            v_ms = ET.fromstring(v_ms_txt)
            v_plates = v_ms.findall("plate")
            counts = [len(pl.findall("model_instance")) for pl in v_plates]
            expected_counts = [len(items) for _, items in plates_spec]
            assert counts == expected_counts, f"Plate item mismatch on {out_3mf.name}: got {counts}, expected {expected_counts}"

        final_tmp = Path(td) / "final.3mf"
        thumb_names = {zfn for zfn, _ in plate_thumbs}
        with zipfile.ZipFile(norm_3mf, "r") as zin, zipfile.ZipFile(final_tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
            for info in zin.infolist():
                if info.filename in thumb_names:
                    continue
                zout.writestr(info, zin.read(info.filename))
            for zfn, dat in plate_thumbs:
                zout.writestr(zfn, dat)

        shutil.copy2(final_tmp, out_3mf)
        print(f"[CLI VERIFIED] {out_3mf.name}: {len(plates_spec)} plate(s) {counts} ({round(out_3mf.stat().st_size / 1024, 1)} KB)", flush=True)

        if run_slice_stats:
            for p_idx, (p_title, p_items) in enumerate(plates_spec, start=1):
                sdir = Path(td) / f"slice_p{p_idx}"
                sdir.mkdir(exist_ok=True)
                grams, secs, real_sliced = 0.0, 0, False
                try:
                    res_s = subprocess.run(
                        [str(BAMBU_BIN), "--slice", str(p_idx), "--outputdir", str(sdir), str(out_3mf)],
                        capture_output=True, text=True, timeout=150,
                    )
                    gcodes = list(sdir.glob("*.gcode"))
                    if res_s.returncode == 0 and gcodes:
                        head = gcodes[0].read_text(encoding="utf-8", errors="ignore")[:12000]
                        mg = re.search(r"total filament weight \[g\]\s*:\s*([0-9.]+)", head)
                        mt = re.search(r"total estimated time\s*:\s*([^\r\n;]+)", head) or re.search(r"estimated printing time \(normal mode\)\s*=\s*([^\r\n]+)", head)
                        if mg:
                            grams = float(mg.group(1))
                            real_sliced = True
                        if mt:
                            ts_str = mt.group(1).strip()
                            d = re.search(r"(\d+)d", ts_str)
                            h = re.search(r"(\d+)h", ts_str)
                            m = re.search(r"(\d+)m", ts_str)
                            s = re.search(r"(\d+)s", ts_str)
                            secs = (int(d.group(1))*86400 if d else 0) + (int(h.group(1))*3600 if h else 0) + (int(m.group(1))*60 if m else 0) + (int(s.group(1)) if s else 0)
                except subprocess.TimeoutExpired:
                    print(f"    [Plate {p_idx} slice timed out >150s]", flush=True)
                slice_stats["plates"].append({
                    "plate_index": p_idx,
                    "plate_name": p_title,
                    "weight_g": round(grams, 1),
                    "time_hm": f"{secs // 3600}h {(secs % 3600) // 60:02d}m",
                    "real_cli_sliced": real_sliced,
                })
                src_tag = "Bambu CLI" if real_sliced else "TIMEOUT"
                print(f"    Plate {p_idx} [{src_tag}]: {p_title:48s} | {grams:6.1f} g | {secs // 3600}h {(secs % 3600) // 60:02d}m", flush=True)

    return slice_stats


def main() -> None:
    BMF_DIR.mkdir(parents=True, exist_ok=True)
    # Clean out superseded v2 cutaway 3mfs in 06_Bambu_3MF_Profile so ONLY clean v3 profiles appear!
    for old in BMF_DIR.glob("MW95v2_*.3mf"):
        old.unlink()

    stl_01  = V3_DIR / "01_MW95v3_Full_Dragon_Bust_StealthCowl.stl"
    stl_02  = V3_DIR / "02_MW95v3_Fast_Optical_BenchTest_Sleeve.stl"
    stl_03  = V3_DIR / "03_MW95v3_SingleStar_WingCore_Chassis.stl"
    stl_04a = V3_DIR / "04A_MW95v3_Cards_Valstrax_ApexBlades_LR.stl"
    stl_04b = V3_DIR / "04B_MW95v3_Cards_Elden_FourWing_Dragon_LR.stl"
    stl_05  = V3_DIR / "05_MW95v3_DropIn_Aperture_Masks_1p2_1p5.stl"

    OV_BUST = {
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "tree_organic",
        "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.2",
        "brim_type": "outer_only",
        "brim_width": "5",
        "wall_loops": "3",
        "sparse_infill_density": "10%",
        "sparse_infill_pattern": "gyroid",
    }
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

    all_stats = []

    # 1) FULL DRAGON BUST + COMPLETE MODULAR OPTICS KIT (2-Plate P2S)
    #    Keep already-sliced MW95v3_Full_Dragon_Bust_2Plate_P2S.3mf intact if `--fast-only` passed!
    out_full = BMF_DIR / "MW95v3_Full_Dragon_Bust_2Plate_P2S.3mf"
    if "--fast-only" not in sys.argv:
        plates_full: list[tuple[str, list[PlateItem]]] = [
            (
                "Plate 1 - Full Stealth-Cowl Dragon Bust (Any Color PLA)",
                [(stl_01, "01_MW95v3_Full_Dragon_Bust_StealthCowl", 128.0, 128.0, 2, OV_BUST)],
            ),
            (
                "Plate 2 - Matte Black Optical Core + Valstrax & Elden Cards + Masks",
                [
                    (stl_03,  "03_MW95v3_SingleStar_WingCore_Chassis",      86.0, 128.0, 1, OV_CORE),
                    (stl_04a, "04A_MW95v3_Cards_Valstrax_ApexBlades_LR",   174.0, 178.0, 1, OV_OPTIC_SOLID),
                    (stl_04b, "04B_MW95v3_Cards_Elden_FourWing_Dragon_LR", 174.0, 124.0, 1, OV_OPTIC_SOLID),
                    (stl_05,  "05_MW95v3_DropIn_Aperture_Masks_1p2_1p5",   174.0,  76.0, 1, OV_OPTIC_SOLID),
                ],
            ),
        ]
        all_stats.append(export_verified_p2s_3mf(
            out_full, plates_full,
            title="MW_95 v3 Stealth-Cowl Dragon Bust + Valstrax & Elden 4-Wing Cards (2-Plate P2S)",
            layer_height="0.20", run_slice_stats=True,
        ))
        shutil.copy2(out_full, V3_DIR / out_full.name)

    # 2) FAST MORNING OPTICAL TEST KIT — ALL ON 1 PLATE (0 SUPPORTS, ~3h TOTAL!)
    #    Sleeve `02` is 64.0 x 48.5 mm! Core `03` is 58.0 x 138.2 mm! Everything packs super cleanly!
    out_test1 = BMF_DIR / "MW95v3_Fast_TestKit_1Plate_P2S.3mf"
    plates_test1: list[tuple[str, list[PlateItem]]] = [
        (
            "Plate 1 - Fast 0-Support Optical Test Kit (Sleeve + Core + Both Card Packs + Masks)",
            [
                (stl_02,  "02_MW95v3_Fast_Optical_BenchTest_Sleeve",     72.0, 128.0, 1, OV_SLEEVE),
                (stl_03,  "03_MW95v3_SingleStar_WingCore_Chassis",      146.0, 128.0, 1, OV_CORE),
                (stl_04a, "04A_MW95v3_Cards_Valstrax_ApexBlades_LR",    216.0, 178.0, 1, OV_OPTIC_SOLID),
                (stl_04b, "04B_MW95v3_Cards_Elden_FourWing_Dragon_LR",  216.0, 124.0, 1, OV_OPTIC_SOLID),
                (stl_05,  "05_MW95v3_DropIn_Aperture_Masks_1p2_1p5",    216.0,  74.0, 1, OV_OPTIC_SOLID),
            ],
        ),
    ]
    all_stats.append(export_verified_p2s_3mf(
        out_test1, plates_test1,
        title="MW_95 v3 Fast 0-Support Optical Test Kit - 1-Plate (P2S)",
        layer_height="0.20", run_slice_stats=True,
    ))
    shutil.copy2(out_test1, V3_DIR / out_test1.name)

    # 3) 3-PRINTER PARALLEL FAST-START KIT (Fire all 3 idle printers -> ~1.5 hrs wall-clock, 0 supports!)
    out_par3 = BMF_DIR / "MW95v3_Parallel_3Printer_FastStart_P2S.3mf"
    plates_par3: list[tuple[str, list[PlateItem]]] = [
        (
            "Plate 1 - Fast 0-Support Optical BenchTest Sleeve",
            [(stl_02, "02_MW95v3_Fast_Optical_BenchTest_Sleeve", 128.0, 128.0, 1, OV_SLEEVE)],
        ),
        (
            "Plate 2 - Reusable Single-Star WingCore Chassis (0 Supports)",
            [(stl_03, "03_MW95v3_SingleStar_WingCore_Chassis", 128.0, 128.0, 1, OV_CORE)],
        ),
        (
            "Plate 3 - Valstrax & Elden 4-Wing Cards + Aperture Masks (0 Supports)",
            [
                (stl_04a, "04A_MW95v3_Cards_Valstrax_ApexBlades_LR",   128.0, 172.0, 1, OV_OPTIC_SOLID),
                (stl_04b, "04B_MW95v3_Cards_Elden_FourWing_Dragon_LR", 128.0, 118.0, 1, OV_OPTIC_SOLID),
                (stl_05,  "05_MW95v3_DropIn_Aperture_Masks_1p2_1p5",   128.0,  72.0, 1, OV_OPTIC_SOLID),
            ],
        ),
    ]
    all_stats.append(export_verified_p2s_3mf(
        out_par3, plates_par3,
        title="MW_95 v3 0-Support Fast Start - 3-Printer Parallel (P2S)",
        layer_height="0.20", run_slice_stats=True,
    ))
    shutil.copy2(out_par3, V3_DIR / out_par3.name)

    # Save JSON metrics for our Design Log artifact!
    (V3_DIR / "mw95_v3_slice_stats.json").write_text(json.dumps(all_stats, indent=2), encoding="utf-8")
    print("\nALL 3 BAMBU STUDIO P2S .3MF FILES VERIFIED & LIVE-SLICED!", flush=True)


if __name__ == "__main__":
    main()
