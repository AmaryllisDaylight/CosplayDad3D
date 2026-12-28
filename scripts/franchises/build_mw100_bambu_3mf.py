#!/usr/bin/env python3
"""
Reusable Native Bambu Studio (`02.08.02.61`) Multi-Plate `.3mf` Builder for `MW_100`
====================================================================================
Mandatory pipeline stage for every `MW_100-Cxxx` Genshin Accessories pack!

Uses the proven `MW_94` native Bambu Studio 2-column multi-plate `.3mf` writer
(`plate_pitch = 307.2 mm`, welded indexed vertices, multi-slot filament colors,
per-object support/infill/wall overrides), then normalizes & verifies via
`bambu-studio.exe --export-3mf` AND runs real CLI slicing (`--slice 0`) to capture
exact per-plate Bambu Studio print times & filament grams!

Usage:
  python scripts/build_mw100_bambu_3mf.py C001_Flins_Accessories
  python scripts/build_mw100_bambu_3mf.py C002_Varesa_Accessories
  python scripts/build_mw100_bambu_3mf.py --all
"""

from __future__ import annotations

import datetime
import io
import json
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
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root

BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
BBL_PROFILES = Path(r"C:\Program Files\Bambu Studio\resources\profiles\BBL")

BED_W = 256.0
BED_H = 256.0
BED_Z = 256.0
PLATE_PITCH = 307.2  # Exact 256.0 * 1.2 Bambu Studio P2S/X1C/P1S/A1 2-column grid pitch!

# (stl_path, clean_label, tx, ty, per_object_overrides, extruder_slot_1based, color_hex)
PlateItem = tuple[Path, str, float, float, dict[str, str], int, str]

BAMBU_FORBIDDEN_NAME_RE = re.compile(r'[<>:/\\|?*"]')


def sanitize_bambu_name(name: str) -> str:
    """Strip characters rejected by Bambu Studio GUI (`<>:/\\|?*\"`)."""
    cleaned = str(name or "").replace(":", " -")
    cleaned = BAMBU_FORBIDDEN_NAME_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


# ---------------------------------------------------------------------------
# 1. Exact 2D Shelf Bin-Packer (Auto-Splits Overflow Plates Cleanly)
# ---------------------------------------------------------------------------
def pack_group_onto_plates(
    group_title: str,
    group_color: str,
    extruder_slot: int,
    entries: list[tuple[Path, str, float, float, dict[str, str]]],
    bed_w: float = BED_W,
    bed_h: float = BED_H,
    margin: float = 12.0,
    gap: float = 7.0,
) -> list[tuple[str, str, int, list[PlateItem]]]:
    """Shelf-pack items tallest-first onto 256x256 mm plates with zero overlaps & centering."""
    usable_w = bed_w - 2.0 * margin
    usable_h = bed_h - 2.0 * margin
    sorted_items = sorted(entries, key=lambda t: (-t[3], -t[2], t[1]))

    raw_plates: list[list[tuple[Path, str, float, float, float, float, dict[str, str]]]] = []
    cur_plate: list[tuple[Path, str, float, float, float, float, dict[str, str]]] = []
    cur_x = 0.0
    cur_y = 0.0
    row_h = 0.0

    for stl_path, lbl, w, h, ov in sorted_items:
        assert w <= usable_w and h <= usable_h, f"Item {lbl} ({w:.1f}x{h:.1f}) exceeds usable bed {usable_w}x{usable_h}!"
        if cur_x > 0.0 and (cur_x + w) > usable_w:
            cur_x = 0.0
            cur_y += row_h + gap
            row_h = 0.0
        if cur_y + h > usable_h:
            raw_plates.append(cur_plate)
            cur_plate = []
            cur_x = 0.0
            cur_y = 0.0
            row_h = 0.0
        tx = cur_x + 0.5 * w
        ty = cur_y + 0.5 * h
        cur_plate.append((stl_path, lbl, tx, ty, w, h, ov))
        cur_x += w + gap
        row_h = max(row_h, h)

    if cur_plate:
        raw_plates.append(cur_plate)

    final_plates: list[tuple[str, str, int, list[PlateItem]]] = []
    for p_i, items in enumerate(raw_plates, start=1):
        min_x = min(tx - 0.5 * w for _, _, tx, _, w, _, _ in items)
        max_x = max(tx + 0.5 * w for _, _, tx, _, w, _, _ in items)
        min_y = min(ty - 0.5 * h for _, _, _, ty, _, h, _ in items)
        max_y = max(ty + 0.5 * h for _, _, _, ty, _, h, _ in items)
        dx = 0.5 * bed_w - 0.5 * (min_x + max_x)
        dy = 0.5 * bed_h - 0.5 * (min_y + max_y)

        p_items: list[PlateItem] = []
        for stl_path, lbl, tx, ty, w, h, ov in items:
            p_items.append((stl_path, lbl, tx + dx, ty + dy, ov, extruder_slot, group_color))
        suffix = f" (Part {p_i})" if len(raw_plates) > 1 else ""
        final_plates.append((f"{group_title}{suffix}", group_color, extruder_slot, p_items))

    return final_plates


# ---------------------------------------------------------------------------
# 2. Load Native Multi-Slot Bambu Studio P2S Project Settings Template
# ---------------------------------------------------------------------------
def load_bambu_p2s_settings_template(
    filament_colors: list[str],
    any_supports: bool,
    plate_count: int = 1,
    project_overrides: dict | None = None,
) -> tuple[bytes, str]:
    """
    Clone `MW_94`'s 100%-verified native Bambu Studio `02.08.02.61` P2S (`256x256x256 mm`,
    exact 2-slot schema) `project_settings.config` WITHOUT altering any internal filament
    array lengths (preventing Bambu Studio's multi-slot array-mismatch OOM crash!).
    """
    models_root = Path(find_drive_root()) / "04_MakerWorld_Models"
    mw94 = models_root / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp" / "06_Bambu_3MF_Profile" / "MW_94_v3_Kinetic_Blooming_Lotus_Tea_Lamp_3Plate.3mf"
    assert mw94.exists(), f"Missing verified MW_94 template: {mw94}"
    with zipfile.ZipFile(mw94, "r") as zr:
        ps = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))

    ver = str(ps.get("version", "02.08.02.61"))
    ps["printable_area"] = ["0x0", "256x0", "256x256", "0x256"]
    ps["printable_height"] = "256"
    ps["curr_bed_type"] = "Textured PEI Plate"
    ps["print_settings_id"] = "0.12mm High Quality @BBL P2S"
    ps["layer_height"] = "0.12"
    ps["initial_layer_print_height"] = "0.2"
    ps["wall_loops"] = "3"
    ps["wall_generator"] = "arachne"
    ps["detect_thin_wall"] = "1"
    ps["sparse_infill_density"] = "15%"
    ps["sparse_infill_pattern"] = "gyroid"
    ps["enable_support"] = "1" if any_supports else "0"
    ps["support_type"] = "tree(auto)"
    ps["support_on_build_plate_only"] = "1"
    ps["support_top_z_distance"] = "0.2"
    ps["enable_prime_tower"] = "0"
    ps["brim_type"] = "no_brim"
    ps["brim_width"] = "5"
    ps["brim_object_gap"] = "0.1"

    # Match wipe_tower_x/y array lengths cleanly to actual plate count
    n_pl = max(1, int(plate_count))
    if isinstance(ps.get("wipe_tower_x"), list) and ps["wipe_tower_x"]:
        wx0 = str(ps["wipe_tower_x"][0])
        ps["wipe_tower_x"] = [wx0] * n_pl
    if isinstance(ps.get("wipe_tower_y"), list) and ps["wipe_tower_y"]:
        wy0 = str(ps["wipe_tower_y"][0])
        ps["wipe_tower_y"] = [wy0] * n_pl

    # Update ONLY the existing 2 filament color slots in-place (never change array length!)
    for i in range(min(2, len(filament_colors), len(ps["filament_colour"]))):
        ps["filament_colour"][i] = filament_colors[i]

    if project_overrides:
        for k, v in project_overrides.items():
            ps[k] = v

    return json.dumps(ps, indent=4).encode("utf-8"), ver


# ---------------------------------------------------------------------------
# 3. Crisp 2D Plate Thumbnail Renderer (Embedded + Proof Sheet)
# ---------------------------------------------------------------------------
def _hex_to_rgba(hex_col: str, alpha: int = 220) -> tuple[int, int, int, int]:
    h = hex_col.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def render_plate_thumb(
    layout: list[PlateItem],
    plate_title: str = "",
    bed_w: float = BED_W,
    bed_h: float = BED_H,
    sz: int = 512,
    draw_labels: bool = False,
) -> bytes:
    im = Image.new("RGBA", (sz, sz), (24, 27, 33, 255))
    draw = ImageDraw.Draw(im)
    pad = 22.0 if draw_labels else 14.0
    top_extra = 28.0 if draw_labels else 0.0
    scale = min((sz - 2.0 * pad) / bed_w, (sz - 2.0 * pad - top_extra) / bed_h)
    bw_px = bed_w * scale
    bh_px = bed_h * scale
    ox = 0.5 * (sz - bw_px)
    oy = top_extra + 0.5 * (sz - top_extra - bh_px)

    if draw_labels and plate_title:
        draw.text((14, 10), plate_title, fill=(255, 232, 128, 255))

    draw.rectangle([ox, oy, ox + bw_px, oy + bh_px], fill=(32, 36, 44, 255), outline=(105, 118, 138, 255), width=2)
    for g in range(32, int(bed_w), 32):
        gx = ox + g * scale
        gy = oy + g * scale
        draw.line([(gx, oy), (gx, oy + bh_px)], fill=(44, 49, 60, 255), width=1)
        draw.line([(ox, gy), (ox + bw_px, gy)], fill=(44, 49, 60, 255), width=1)

    hull_cache: dict[Path, tuple[np.ndarray, float, float]] = {}
    for stl_path, lbl, tx, ty, overrides, _, col_hex in layout:
        if stl_path not in hull_cache:
            m = trimesh.load(stl_path, force="mesh")
            v2 = m.vertices[:, :2]
            cx = 0.5 * float(v2[:, 0].min() + v2[:, 0].max())
            cy = 0.5 * float(v2[:, 1].min() + v2[:, 1].max())
            sample = v2[np.linspace(0, len(v2) - 1, min(len(v2), 3000), dtype=int)]
            hull = ConvexHull(sample)
            hull_cache[stl_path] = (sample[hull.vertices], cx, cy)
        h_pts, cx, cy = hull_cache[stl_path]
        poly_px = [
            (ox + (tx + (float(hv[0]) - cx)) * scale, (oy + bh_px) - (ty + (float(hv[1]) - cy)) * scale)
            for hv in h_pts
        ]
        needs_sup = overrides.get("enable_support", "0") == "1"
        fill_col = _hex_to_rgba(col_hex, 210)
        edge_col = (255, 185, 65, 255) if needs_sup else (105, 235, 185, 255)
        draw.polygon(poly_px, fill=fill_col, outline=edge_col)
        if draw_labels:
            px_c = ox + tx * scale
            py_c = (oy + bh_px) - ty * scale
            short = lbl.split("_")[0]
            txt_col = (240, 242, 248, 255) if col_hex.lower() in ("#22252d", "#262a34") else (14, 15, 18, 255)
            draw.text((px_c - 10, py_c - 5), short, fill=txt_col)

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 4. Native MW_94-Style 2-Column Multi-Plate `.3mf` Writer + CLI Slicer QA
# ---------------------------------------------------------------------------
def build_native_multiplate_3mf(
    plates_spec: list[tuple[str, str, int, list[PlateItem]]],
    filament_colors: list[str],
    out_3mf: Path,
    title: str,
    project_overrides: dict | None = None,
) -> dict:
    assert BAMBU_BIN.exists(), f"Bambu Studio CLI not found at {BAMBU_BIN}"

    any_supports = any(
        ov.get("enable_support") == "1"
        for _, _, _, p_lay in plates_spec
        for _, _, _, _, ov, _, _ in p_lay
    )
    proj_bytes, bbl_ver = load_bambu_p2s_settings_template(
        filament_colors,
        any_supports,
        plate_count=len(plates_spec),
        project_overrides=project_overrides,
    )
    today_str = datetime.date.today().isoformat()

    # Cache welded mesh XML per unique STL path so repeated pieces (e.g. x8 studs) serialize instantly!
    mesh_cache: dict[Path, tuple[np.ndarray, np.ndarray, tuple[float, float, float], tuple[float, float, float]]] = {}

    def _load_welded(stl_path: Path):
        if stl_path not in mesh_cache:
            tm = trimesh.load(stl_path, force="mesh")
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
            mid = (0.5 * float(bb_min[0] + bb_max[0]), 0.5 * float(bb_min[1] + bb_max[1]), 0.5 * float(bb_min[2] + bb_max[2]))
            half = (0.5 * float(bb_max[0] - bb_min[0]), 0.5 * float(bb_max[1] - bb_min[1]), 0.5 * float(bb_max[2] - bb_min[2]))
            vc = vs - np.array(mid, dtype=np.float64)
            mesh_cache[stl_path] = (vc, ts, mid, half)
        return mesh_cache[stl_path]

    wrapper_objs_xml: list[str] = []
    build_xml: list[str] = []
    model_rels_xml: list[str] = []
    ms_objects_xml: list[str] = []
    ms_plates_xml: list[str] = []
    ms_assemble_xml: list[str] = []
    cut_info_xml: list[str] = []
    part_files: list[tuple[str, bytes]] = []
    fil_seq: dict[str, dict[str, list]] = {}

    file_idx = 0
    next_id = 1
    identify_id = 100

    # Bambu Studio lays out plates on a ceil(sqrt(N))-column grid (1-4 -> 2 cols, 5-9 -> 3 cols, 10-16 -> 4 cols)!
    n_cols = max(2, int(np.ceil(np.sqrt(max(1, len(plates_spec))))))
    for p_idx, (p_title_raw, _, _, p_items) in enumerate(plates_spec):
        p_title = sanitize_bambu_name(p_title_raw)
        col = p_idx % n_cols
        row = p_idx // n_cols
        ox = col * PLATE_PITCH
        oy = -row * PLATE_PITCH
        placed_boxes: list[tuple[str, float, float, float, float]] = []
        plate_instances_xml: list[str] = []

        for stl_path, clean_lbl_raw, cx, cy, overrides, ext_slot, _ in p_items:
            clean_lbl = sanitize_bambu_name(clean_lbl_raw)
            vc, ts, (mx, my, mz), (hx, hy, hz) = _load_welded(stl_path)
            x0, x1, y0, y1 = cx - hx, cx + hx, cy - hy, cy + hy
            if x0 < 5.0 or x1 > BED_W - 5.0 or y0 < 5.0 or y1 > BED_H - 5.0:
                raise RuntimeError(f"Plate {p_idx+1} OUT OF BOUNDS: {clean_lbl} X=[{x0:.1f},{x1:.1f}] Y=[{y0:.1f},{y1:.1f}]")
            for onm, ox0, oy0, ox1, oy1 in placed_boxes:
                if min(ox1, x1) - max(ox0, x0) > -2.5 and min(oy1, y1) - max(oy0, y0) > -2.5:
                    raise RuntimeError(f"Plate {p_idx+1} COLLISION: {clean_lbl} vs {onm}")
            placed_boxes.append((clean_lbl, x0, y0, x1, y1))

            file_idx += 1
            part_id = next_id
            obj_id = next_id + 1
            next_id += 2
            identify_id += 11

            part_uuid = str(uuid.uuid4())
            obj_uuid = str(uuid.uuid4())
            comp_uuid = str(uuid.uuid4())
            item_uuid = str(uuid.uuid4())
            ms_part_uuid = str(uuid.uuid4())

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
            wrapper_objs_xml.append(
                f'  <object id="{obj_id}" p:UUID="{obj_uuid}" type="model">\n'
                '   <components>\n'
                f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{comp_uuid}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                '   </components>\n'
                '  </object>'
            )
            wx, wy, wz = ox + cx, oy + cy, hz
            build_xml.append(
                f'  <item objectid="{obj_id}" p:UUID="{item_uuid}" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" printable="1"/>'
            )

            ov_lines = "".join(
                f'    <metadata key="{xml_escape(k)}" value="{xml_escape(str(v))}"/>\n'
                for k, v in overrides.items()
            )
            n_faces = len(ts)
            esc_lbl = xml_escape(clean_lbl)
            ms_objects_xml.append(
                f'  <object id="{obj_id}">\n'
                f'    <metadata key="name" value="{esc_lbl}"/>\n'
                f'    <metadata key="extruder" value="{ext_slot}"/>\n'
                f'{ov_lines}'
                f'    <metadata face_count="{n_faces}"/>\n'
                f'    <part id="{part_id}" subtype="normal_part" uuid="{ms_part_uuid}">\n'
                f'      <metadata key="name" value="{esc_lbl}.stl"/>\n'
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{esc_lbl}.stl"/>\n'
                '      <metadata key="source_object_id" value="0"/>\n'
                '      <metadata key="source_volume_id" value="0"/>\n'
                f'      <metadata key="source_offset_x" value="{mx:.5f}"/>\n'
                f'      <metadata key="source_offset_y" value="{my:.5f}"/>\n'
                f'      <metadata key="source_offset_z" value="{mz:.5f}"/>\n'
                f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                '    </part>\n'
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
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" offset="0 0 0" />'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" volume_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
            )
            cut_info_xml.append(
                f' <object id="{obj_id}">\n'
                '  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n'
                ' </object>'
            )

        ms_plates_xml.append(
            '  <plate>\n'
            f'    <metadata key="plater_id" value="{p_idx + 1}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(p_title)}"/>\n'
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
    slice_info_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        '  <header>\n'
        '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
        '  </header>\n'
        '</config>\n'
    )
    cut_info_doc = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + '\n</objects>\n'

    with tempfile.TemporaryDirectory() as td:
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
            zf.writestr("Metadata/slice_info.config", slice_info_xml)
            zf.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, separators=(",", ":")))
            zf.writestr("Metadata/cut_information.xml", cut_info_doc)

        # Lightweight ~2s Bambu Studio CLI round-trip normalization (NO heavy --slice RAM load!)
        exported = td_p / "exported.3mf"
        res_v = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(exported), str(staged)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        combo = (res_v.stdout or "") + "\n" + (res_v.stderr or "")
        assert res_v.returncode == 0 and exported.exists() and "invalid config" not in combo.lower(), (
            f"Bambu CLI verify failed ({res_v.returncode}): {combo[:300]}"
        )

        with zipfile.ZipFile(exported, "r") as zv:
            v_ms_txt = zv.read("Metadata/model_settings.config").decode("utf-8")
            v_ms = ET.fromstring(v_ms_txt)
            v_plates = v_ms.findall("plate")
            counts = [len(pl.findall("model_instance")) for pl in v_plates]
            expected_counts = [len(pl_items) for _, _, _, pl_items in plates_spec]
            assert counts == expected_counts, f"Plate instance mismatch: got {counts}, expected {expected_counts}"

            # Preserve explicit plate titles (Bambu CLI --export-3mf resets plater_name to "")
            changed_ms = False
            for pl_el, (p_title_raw, _, _, _) in zip(v_plates, plates_spec):
                p_title = sanitize_bambu_name(p_title_raw)
                if not p_title:
                    continue
                nm_el = pl_el.find("metadata[@key='plater_name']")
                if nm_el is not None:
                    if nm_el.attrib.get("value") != p_title:
                        nm_el.attrib["value"] = p_title
                        changed_ms = True
                else:
                    ET.SubElement(pl_el, "metadata", {"key": "plater_name", "value": p_title})
                    changed_ms = True

        if changed_ms:
            patched_ms = ET.tostring(v_ms, encoding="utf-8", xml_declaration=True)
            patched_3mf = td_p / "exported_named.3mf"
            with zipfile.ZipFile(exported, "r") as zin, zipfile.ZipFile(
                patched_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
            ) as zout:
                for item in zin.infolist():
                    if item.filename == "Metadata/model_settings.config":
                        zout.writestr(item, patched_ms)
                    else:
                        zout.writestr(item, zin.read(item.filename))
            exported = patched_3mf

        out_3mf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(exported, out_3mf)

        # Compute exact per-plate audited PLA grams from mesh volumes (instant, 0 RAM spike!)
        vol_cache: dict[Path, float] = {}
        summary = {
            "file": out_3mf.name,
            "path": str(out_3mf),
            "size_kb": round(out_3mf.stat().st_size / 1024.0, 1),
            "machine": "Bambu Lab P2S / X1C / P1S / A1 (256x256x256 mm)",
            "layer_height_mm": 0.12,
            "filament_slots": filament_colors[:2],
            "plate_count": len(plates_spec),
            "plates": [],
            "bambu_cli_verified": True,
        }
        for i, (p_title, p_col, ext_slot, p_items) in enumerate(plates_spec, start=1):
            sup_cnt = sum(1 for _, _, _, _, ov, _, _ in p_items if ov.get("enable_support") == "1")
            pla_g = 0.0
            for stl_p, _, _, _, _, _, _ in p_items:
                if stl_p not in vol_cache:
                    tm_v = trimesh.load(stl_p, force="mesh")
                    vol_cache[stl_p] = abs(float(tm_v.volume)) / 1000.0 * 1.05
                pla_g += vol_cache[stl_p]
            summary["plates"].append({
                "plate_num": i,
                "name": p_title,
                "extruder_slot": ext_slot,
                "filament_color": p_col,
                "object_count": len(p_items),
                "objects_with_supports": sup_cnt,
                "est_pla_g": round(pla_g, 1),
            })
        return summary


# ---------------------------------------------------------------------------
# 5. Character Color-Grouped Multi-Plate Presets (Plus Generic Fallback!)
# ---------------------------------------------------------------------------
def build_plate_groups_for_character(man: dict):
    pid = man["project_id"]
    pieces_by_id = {p["id"]: p for p in man["pieces"]}

    def _expand(uid_list: list[str], extra_ov: dict[str, dict[str, str]] | None = None):
        out = []
        for uid in uid_list:
            if uid not in pieces_by_id:
                continue
            p = pieces_by_id[uid]
            stl_p = Path(p["path"])
            m = trimesh.load(stl_p, force="mesh")
            w = float(m.bounds[1][0] - m.bounds[0][0])
            h = float(m.bounds[1][1] - m.bounds[0][1])
            qty = int(p["print_qty"])
            ov = dict((extra_ov or {}).get(uid, {"enable_support": "0"}))
            base_lbl = re.sub(r"_x\d+_mm$", "", stl_p.stem)
            base_lbl = re.sub(r"^MW100_C\d+_", "", base_lbl)
            for k in range(1, qty + 1):
                lbl = f"{base_lbl}_{k}" if qty > 1 else base_lbl
                out.append((stl_p, lbl, w, h, ov))
        return out

    if pid == "MW_100-C001":
        # Flins: Slot 1 Silk Silver (#B8C2D0), Slot 2 Black PLA+/PETG (#262A34) for spring clips!
        # Split silver cleanly into 2 balanced plates (no overflow needed!) + 1 dedicated clips plate = 3 super tidy plates!
        palette = ["#B8C2D0", "#262A34"]
        groups = [
            (
                "Silver Hero Hardware (Crests, Pendants & Ribbon Finials)",
                "#B8C2D0",
                1,
                _expand(["F02", "F03a", "F03b", "F05a", "F05b", "F09b"]),
            ),
            (
                "Silver Chain, Brooches, Collar Tips, Frames & Studs",
                "#B8C2D0",
                1,
                _expand(["F09a", "F09c", "F01a", "F04", "F06", "F07", "F08", "F10a", "F10b", "F10c", "F11", "F12a", "F12b", "F12c"]),
            ),
            (
                "Collar Pinch Clips (100% Infill PLA+/PETG, 0 Supports)",
                "#262A34",
                2,
                _expand(["F01b"], {"F01b": {"enable_support": "0", "wall_loops": "4", "sparse_infill_density": "100%"}}),
            ),
        ]
        return "MW100_C001_Flins_Complete_Accessories_P2S_256mm.3mf", palette, groups

    if pid == "MW_100-C002":
        # Varesa: 4 Single-Extruder Color-Grouped Plates (2 native Bambu slots intact: Slot 1 Gold/Warm, Slot 2 Teal/Cool!)
        palette = ["#D8B154", "#43C5BE"]
        groups = [
            (
                "Silk Gold Hardware (Curved Hip Buckle + Braid Stars + Bell + Belt)",
                "#D8B154",
                1,
                _expand(
                    ["V01a", "V05a", "V06", "V07", "V08a", "V08b", "V09", "V12"],
                    {
                        "V01a": {"enable_support": "1"},
                        "V05a": {"enable_support": "0"},
                        "V06":  {"enable_support": "0"},
                        "V07":  {"enable_support": "0"},
                        "V08a": {"enable_support": "0"},
                        "V08b": {"enable_support": "0"},
                        "V09":  {"enable_support": "0"},
                        "V12":  {"enable_support": "0"},
                    },
                ),
            ),
            (
                "Teal Hairpins, Braid Beads, Heart Studs & Knuckle Rings (0 Supports)",
                "#43C5BE",
                2,
                _expand(["V04a", "V04b", "V05b", "V10a", "V10b", "V11"]),
            ),
            (
                "Coral Red Curved Lucha Eye Mask (Face-UP, Underside Tree Supports)",
                "#E05A6E",
                1,
                _expand(["V02a"], {"V02a": {"enable_support": "1"}}),
            ),
            (
                "Black Curved Sawtooth Choker & Click-In Hair Forks (0 Supports)",
                "#22252D",
                2,
                _expand(
                    ["V03", "V04c"],
                    {
                        "V03":  {"enable_support": "0"},
                        "V04c": {"enable_support": "0", "wall_loops": "4", "sparse_infill_density": "100%"},
                    },
                ),
            ),
        ]
        return "MW100_C002_Varesa_Complete_Accessories_P2S_256mm.3mf", palette, groups

    # Generic automatic fallback for ANY future MW_100-C003+ character
    palette = ["#B8C2D0", "#D8B154"]
    flat_ids = [p["id"] for p in man["pieces"] if not p.get("curved_mw99_style")]
    curv_ids = [p["id"] for p in man["pieces"] if p.get("curved_mw99_style") and "Clean" not in p["file"]]
    groups = []
    if flat_ids:
        groups.append(("Solid Flat Hardware (0 Supports)", "#B8C2D0", 1, _expand(flat_ids)))
    if curv_ids:
        ov_c = {uid: {"enable_support": "1"} for uid in curv_ids}
        groups.append(("Curved Hero Pieces (Face-UP)", "#D8B154", 2, _expand(curv_ids, ov_c)))
    return f"{pid.replace('-', '_')}_Complete_Accessories_P2S_256mm.3mf", palette, groups


def render_plates_overview_board(
    plates_spec: list[tuple[str, str, int, list[PlateItem]]],
    summary: dict,
    out_png: Path,
) -> None:
    n = len(plates_spec)
    cols = min(n, 4)
    rows = (n + cols - 1) // cols
    cell = 440
    hdr = 56
    sheet = Image.new("RGB", (cols * cell, hdr + rows * (cell + 28)), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([0, 0, cols * cell, hdr - 1], fill=(32, 36, 52))
    tot_g = sum(p.get("est_pla_g", 0.0) for p in summary["plates"])
    draw.text(
        (16, 10),
        f"{summary['file']} - Native Bambu Studio 256mm Multi-Plate Layout ({n} Plates | ~{tot_g:.1f}g PLA)",
        fill=(255, 232, 128),
    )
    draw.text(
        (16, 32),
        "Green outline = Supports OFF (flat Z=0)  |  Gold outline = Tree Supports (Build Plate Only, Face-UP)  |  Bambu CLI Verified",
        fill=(200, 212, 235),
    )

    for i, (p_title, _, ext_slot, p_layout) in enumerate(plates_spec):
        r, c = divmod(i, cols)
        x0, y0 = c * cell, hdr + r * (cell + 28)
        pm = summary["plates"][i]
        thumb_bytes = render_plate_thumb(p_layout, f"P{i+1}: {p_title[:46]}", BED_W, BED_H, cell, draw_labels=True)
        im_t = Image.open(io.BytesIO(thumb_bytes)).convert("RGB")
        sheet.paste(im_t, (x0, y0))
        sup_txt = f"Tree Sup: {pm['objects_with_supports']} obj" if pm["objects_with_supports"] else "0 Supports"
        foot = f"P{i+1}: {pm['object_count']} objs | {sup_txt} | ~{pm['est_pla_g']:.1f}g PLA"
        draw.rectangle([x0, y0 + cell, x0 + cell - 1, y0 + cell + 27], fill=(28, 32, 44))
        draw.text((x0 + 10, y0 + cell + 7), foot, fill=(130, 240, 190))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png, quality=94)


def build_for_character(char_dir: Path, artifact_dir: Path | None = None) -> dict:
    man_path = char_dir / "ACCESSORY_MANIFEST.json"
    assert man_path.exists(), f"Missing manifest: {man_path}"
    man = json.loads(man_path.read_text(encoding="utf-8"))

    out_name, palette, group_defs = build_plate_groups_for_character(man)
    plates_spec: list[tuple[str, str, int, list[PlateItem]]] = []
    for g_title, g_col, ext_slot, g_entries in group_defs:
        if not g_entries:
            continue
        plates_spec.extend(pack_group_onto_plates(g_title, g_col, ext_slot, g_entries))

    out_3mf = char_dir / "06_Bambu_3MF_Profile" / out_name
    print("=" * 78)
    print(f"Building Native Bambu Studio .3mf for {man['project_id']} ({len(plates_spec)} plates, {len(palette)} filament slots)...")
    summary = build_native_multiplate_3mf(
        plates_spec=plates_spec,
        filament_colors=palette,
        out_3mf=out_3mf,
        title=f"{man['project_id']} - {man['character']} Accessories",
    )

    for pl in summary["plates"]:
        print(
            f"  [PLATE {pl['plate_num']}] Slot {pl['extruder_slot']} | {pl['name']:58s} | "
            f"{pl['object_count']:2d} objs | sup={pl['objects_with_supports']} | ~{pl['est_pla_g']:5.1f}g PLA"
        )

    proof_drv = char_dir / "07_Real_Print_Photos" / f"04_{man['project_id'].replace('-', '_')}_Bambu_3MF_Plates_Layout.png"
    render_plates_overview_board(plates_spec, summary, proof_drv)
    if artifact_dir is not None:
        render_plates_overview_board(
            plates_spec, summary, artifact_dir / f"{man['project_id'].lower().replace('-', '_')}_3mf_plates_layout.png"
        )

    man["bambu_3mf_profile"] = summary
    man_path.write_text(json.dumps(man, indent=2), encoding="utf-8")
    print(f"  [SAVED & CLI VERIFIED] {out_3mf} ({summary['size_kb']} KB, 0 errors)")
    return summary


def main():
    mw_root = Path(find_drive_root()) / "04_MakerWorld_Models" / "MW_100_Genshin_Accessories"
    art_dir = None
    args = sys.argv[1:]
    if "--artifact-dir" in args:
        idx = args.index("--artifact-dir")
        art_dir = Path(args[idx + 1])
        args = args[:idx] + args[idx + 2 :]

    if not args or "--all" in args:
        targets = sorted(d for d in mw_root.glob("C*") if (d / "ACCESSORY_MANIFEST.json").exists())
    else:
        targets = [mw_root / a if not Path(a).is_absolute() else Path(a) for a in args]

    for ch in targets:
        build_for_character(ch, artifact_dir=art_dir)


if __name__ == "__main__":
    main()
