#!/usr/bin/env python3
"""
Builds and verifies TRUE 2-Color AMS Bambu Lab P2S `.3mf` files (plus split Cover/Pages STLs)
for MW_71 Sticker-Wrap Paged Mini Books `#21` (SlimTopLoop Keychain) and `#22` (Plain Mini Book).

Each book is a single clickable multi-part `<object>` composed of two mathematically exact,
zero-overlap Boolean-complement watertight parts:
  - Part 1 (`Extruder 1` — Book Cover, `#7B2D3B` Classic Burgundy):
      Outer smooth hardcover shell + rounded spine (+ SlimTopLoop on `#21`) (`Z = 0.000 .. 5.080 mm`)
  - Part 2 (`Extruder 2` — Book Pages, `#F4EFE2` Warm Cream):
      Recessed 5-groove closed-book page block + 45-deg upper support bevel (`Z = 0.864 .. 4.216 mm`)

Prints flat on `Z = 0` (`0.16 mm` layers, `0` supports, `0` brim, Prime Tower ON) so an ENTIRE
batch plate (12–24 books!) requires only ~21 filament swaps total across the page zone.

Outputs in `MW_71`:
  - `05_Final_STL_Under500k/21a_StickerWrap_Book_Keychain_SlimTopLoop_Paged_2Color_Cover.stl`
  - `05_Final_STL_Under500k/21b_StickerWrap_Book_Keychain_SlimTopLoop_Paged_2Color_Pages.stl`
  - `05_Final_STL_Under500k/22a_StickerWrap_Mini_Book_Plain_Paged_2Color_Cover.stl`
  - `05_Final_STL_Under500k/22b_StickerWrap_Mini_Book_Plain_Paged_2Color_Pages.stl`
  - `06_Bambu_3MF_Profile/MW_71_21_StickerWrap_Book_Keychain_SlimTopLoop_Paged_2Color_AMS_P2S.3mf`
  - `06_Bambu_3MF_Profile/MW_71_22_StickerWrap_Mini_Book_Plain_Paged_2Color_AMS_P2S.3mf`
  - `06_Bambu_3MF_Profile/MW_71_21_22_StickerWrap_Paged_Books_And_Keychains_2Color_AMS_P2S.3mf`
"""

from __future__ import annotations

import datetime
import json
import math
import re
import shutil
import subprocess
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import manifold3d as m3d
import numpy as np
import trimesh

from cosplaydad.config import find_bambu_studio_exe, find_drive_root

OPENSCAD_BIN = Path(r"C:\Tools\OpenSCAD-2026.11.29-x86-64\openscad.com")
LOCAL_SCAD = Path(__file__).resolve().parent / "cosplaydad_mini_book_studio.scad"

DRIVE_ROOT = find_drive_root()
MW71_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite"
STL_DIR = MW71_DIR / "05_Final_STL_Under500k"
PROFILE_DIR = MW71_DIR / "06_Bambu_3MF_Profile"

REF_2SLOT_P2S_3MF = (
    DRIVE_ROOT
    / "04_MakerWorld_Models"
    / "MW_59_Gators_Emblem_Pendant"
    / "06_Bambu_3MF_Profile"
    / "Gators_Emblem_Pendant_Profile.3mf"
)

BED_W = 256.0
BED_H = 256.0
PLATE_PITCH = 307.2  # Exact 256.0 * 1.2 Bambu Studio P2S/X1C/P1S/A1 plate grid pitch

# High-contrast boutique default colors (1-click swappable in Bambu Studio):
SLOT1_COVER_HEX = "#7B2D3B"  # Classic Hardcover Burgundy
SLOT2_PAGES_HEX = "#F4EFE2"  # Warm Cream Book Pages

# Safe prime tower coordinates (back-right corner of 256x256mm bed; all books stay at Y <= 165mm!)
WIPE_TOWER_X = "163.287"
WIPE_TOWER_Y = "209.48"


def sanitize_bambu_name(name: str) -> str:
    cleaned = str(name or "").replace(":", " -")
    cleaned = re.sub(r'[<>:/\\|?*"]', " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def export_and_verify_split_stls() -> dict[str, tuple[Path, Path]]:
    """Mirror SCAD, export 21a/21b & 22a/22b watertight split STLs, and verify 0.000mm3 clash."""
    assert OPENSCAD_BIN.exists(), f"Missing OpenSCAD CLI: {OPENSCAD_BIN}"
    STL_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(LOCAL_SCAD, MW71_DIR / LOCAL_SCAD.name)

    exports = [
        (
            "21a_StickerWrap_Book_Keychain_SlimTopLoop_Paged_2Color_Cover.stl",
            [
                'part_mode="sticker_keychain_book"',
                'sticker_loop_position="slim_top"',
                "sticker_smooth_pages=false",
                'sticker_color_part="cover_only"',
            ],
        ),
        (
            "21b_StickerWrap_Book_Keychain_SlimTopLoop_Paged_2Color_Pages.stl",
            [
                'part_mode="sticker_keychain_book"',
                'sticker_loop_position="slim_top"',
                "sticker_smooth_pages=false",
                'sticker_color_part="pages_only"',
            ],
        ),
        (
            "22a_StickerWrap_Mini_Book_Plain_Paged_2Color_Cover.stl",
            [
                'part_mode="sticker_plain_book"',
                "sticker_smooth_pages=false",
                'sticker_color_part="cover_only"',
            ],
        ),
        (
            "22b_StickerWrap_Mini_Book_Plain_Paged_2Color_Pages.stl",
            [
                'part_mode="sticker_plain_book"',
                "sticker_smooth_pages=false",
                'sticker_color_part="pages_only"',
            ],
        ),
    ]

    meshes: dict[str, trimesh.Trimesh] = {}
    paths: dict[str, Path] = {}
    for fn, defs in exports:
        out_stl = STL_DIR / fn
        cmd = [str(OPENSCAD_BIN), "--backend=Manifold", "--export-format=binstl"]
        for d in defs:
            cmd.extend(["-D", d])
        cmd.extend(["-o", str(out_stl), str(LOCAL_SCAD)])
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"OpenSCAD error on {fn}:\n{res.stderr}")
        tm = trimesh.load(out_stl, force="mesh")
        comps = tm.split(only_watertight=False)
        assert tm.is_watertight, f"Non-watertight STL: {fn}"
        assert len(comps) == 1, f"Expected 1 solid body in {fn}, got {len(comps)}"
        assert float(tm.volume) > 0.0, f"Zero volume in {fn}"
        meshes[fn[:3]] = tm
        paths[fn[:3]] = out_stl
        print(
            f"[STL OK] {fn:66s} | tris={len(tm.faces):4d} | wt=True | "
            f"vol={tm.volume:7.2f} mm3 | z=[{tm.bounds[0][2]:.4f}, {tm.bounds[1][2]:.4f}]"
        )

    # Verify exact 0.000000 mm3 overlap between Cover & Pages for both #21 and #22
    def _to_m3d(tm: trimesh.Trimesh) -> m3d.Manifold:
        return m3d.Manifold(
            m3d.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            )
        )

    for num in ("21", "22"):
        mc = _to_m3d(meshes[f"{num}a"])
        mp = _to_m3d(meshes[f"{num}b"])
        clash = float((mc ^ mp).volume())
        assert clash < 1e-4, f"Cover/Pages overlap detected on #{num}: {clash:.6f} mm3"
        assert abs(float(meshes[f"{num}a"].bounds[0][2])) < 1e-4, f"Cover #{num} not at Z=0"
        print(
            f"[PAIR #{num} OK] clash={clash:.6f} mm3 | "
            f"cover={mc.volume():.2f} mm3 + pages={mp.volume():.2f} mm3 = {mc.volume()+mp.volume():.2f} mm3"
        )

    return {
        "21": (paths["21a"], paths["21b"]),
        "22": (paths["22a"], paths["22b"]),
    }


def _load_welded_pair(
    cover_stl: Path,
    pages_stl: Path,
) -> tuple[
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    tuple[float, float, float],
    tuple[float, float, float],
]:
    """Load & weld Cover + Pages STLs into a shared assembly center (Cover Z in [-hz, +hz])."""
    def _weld(stl_p: Path) -> tuple[np.ndarray, np.ndarray]:
        tm = trimesh.load(stl_p, force="mesh")
        vs_raw = np.asarray(tm.vertices, dtype=np.float64)
        ts_raw = np.asarray(tm.faces, dtype=np.int32)
        vq = np.round(vs_raw * 100000.0).astype(np.int64)
        uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
        vs = uniq_vq.astype(np.float64) / 100000.0
        ts = inv[ts_raw].astype(np.int32)
        keep = (ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])
        return vs, ts[keep]

    vc_raw, tc = _weld(cover_stl)
    vp_raw, tp = _weld(pages_stl)
    bb_min = vc_raw.min(axis=0)
    bb_max = vc_raw.max(axis=0)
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
    mid_arr = np.array(mid, dtype=np.float64)
    return vc_raw - mid_arr, tc, vp_raw - mid_arr, tp, mid, half


def build_2color_p2s_project_settings(n_plates: int) -> tuple[dict, str]:
    """Clone verified 2-filament Bambu Studio P2S project_settings.config with 0.16mm + Prime Tower."""
    assert REF_2SLOT_P2S_3MF.exists(), f"Missing 2-slot P2S reference: {REF_2SLOT_P2S_3MF}"
    with zipfile.ZipFile(REF_2SLOT_P2S_3MF, "r") as zref:
        ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))

    ver = str(ps.get("version", "02.08.02.61"))
    ps["printer_model"] = "Bambu Lab P2S"
    ps["printer_settings_id"] = "Bambu Lab P2S 0.4 nozzle"
    ps["print_settings_id"] = "0.16mm High Quality @BBL P2S"
    ps["curr_bed_type"] = "Textured PEI Plate"
    ps["printable_area"] = ["0x0", "256x0", "256x256", "0x256"]
    ps["printable_height"] = "256"
    ps["layer_height"] = "0.16"
    ps["initial_layer_print_height"] = "0.2"
    ps["wall_loops"] = "3"
    ps["top_shell_layers"] = "5"
    ps["bottom_shell_layers"] = "5"
    ps["wall_generator"] = "arachne"
    ps["detect_thin_wall"] = "1"
    ps["sparse_infill_density"] = "15%"
    ps["sparse_infill_pattern"] = "gyroid"
    ps["brim_type"] = "no_brim"
    ps["enable_support"] = "0"
    ps["enable_prime_tower"] = "1"
    ps["wipe_tower_x"] = [WIPE_TOWER_X] * max(1, n_plates)
    ps["wipe_tower_y"] = [WIPE_TOWER_Y] * max(1, n_plates)
    # Match BOTH filament slots cleanly to Bambu PLA Basic @BBL P2S (slot 0) while setting our 2 colors!
    for fk in (
        "counter_coef_2",
        "counter_coef_3",
        "counter_limit_max",
        "counter_limit_min",
        "filament_change_length",
        "filament_cost",
        "filament_density",
        "filament_ids",
        "filament_prime_volume",
        "filament_scarf_gap",
        "filament_settings_id",
        "filament_vendor",
        "hole_coef_2",
        "hole_coef_3",
        "hole_limit_max",
        "hole_limit_min",
        "impact_strength_z",
        "slow_down_layer_time",
        "supertack_plate_temp",
        "supertack_plate_temp_initial_layer",
    ):
        if isinstance(ps.get(fk), list) and len(ps[fk]) == 2:
            ps[fk][1] = ps[fk][0]

    ps["filament_colour"][0] = SLOT1_COVER_HEX
    ps["filament_colour"][1] = SLOT2_PAGES_HEX
    if isinstance(ps.get("filament_multi_colour"), list) and len(ps["filament_multi_colour"]) == 2:
        ps["filament_multi_colour"][0] = SLOT1_COVER_HEX
        ps["filament_multi_colour"][1] = SLOT2_PAGES_HEX
    # Keep verified 2-slot flush matrix: 519 mm3 dark cover -> cream pages, 275 mm3 cream -> dark cover
    ps["flush_volumes_matrix"] = ["0", "519", "275", "0"]
    ps["flush_multiplier"] = ["1"]
    return ps, ver


def build_2color_multiplate_3mf(
    plates_spec: list[tuple[str, list[tuple[str, Path, Path, float, float]]]],
    out_3mf: Path,
    title: str,
    run_slice_verify: bool = True,
) -> dict:
    """
    Construct a native Bambu Studio 2-color multi-part multi-plate `.3mf` where EVERY book
    is a clickable grouped `<object>` with:
      - Sub-part 1 (`extruder="1"`): `1_Book_Cover` (Slot 1 `#7B2D3B`)
      - Sub-part 2 (`extruder="2"`): `2_Book_Pages` (Slot 2 `#F4EFE2`)
    Passes through Bambu Studio CLI (`--export-3mf`) and optional real slice check (`--slice 0`).
    """
    bambu_bin = find_bambu_studio_exe()
    n_plates = len(plates_spec)
    ps_cfg, bbl_ver = build_2color_p2s_project_settings(n_plates)
    proj_bytes = json.dumps(ps_cfg, indent=4).encode("utf-8")
    today_str = datetime.date.today().isoformat()

    pair_cache: dict[tuple[Path, Path], tuple] = {}
    def _get_pair(c_stl: Path, p_stl: Path):
        key = (c_stl, p_stl)
        if key not in pair_cache:
            pair_cache[key] = _load_welded_pair(c_stl, p_stl)
        return pair_cache[key]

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
    total_objects = 0

    n_cols = max(2, int(math.ceil(math.sqrt(max(1, n_plates)))))
    for p_idx, (p_title_raw, p_items) in enumerate(plates_spec):
        p_title = sanitize_bambu_name(p_title_raw)
        col = p_idx % n_cols
        row = p_idx // n_cols
        ox = col * PLATE_PITCH
        oy = -row * PLATE_PITCH

        placed_boxes: list[tuple[str, float, float, float, float]] = []
        plate_instances_xml: list[str] = []

        for clean_lbl_raw, cover_stl, pages_stl, cx, cy in p_items:
            clean_lbl = sanitize_bambu_name(clean_lbl_raw)
            vc, tc, vp, tp, _, (hx, hy, hz) = _get_pair(cover_stl, pages_stl)

            x0, x1, y0, y1 = cx - hx, cx + hx, cy - hy, cy + hy
            assert x0 >= 8.0 and x1 <= BED_W - 8.0, f"Plate {p_idx+1} X out of bounds: {clean_lbl} [{x0:.1f},{x1:.1f}]"
            assert y0 >= 12.0 and y1 <= BED_H - 12.0, f"Plate {p_idx+1} Y out of bounds: {clean_lbl} [{y0:.1f},{y1:.1f}]"
            # Keep clear of Prime Tower zone in back-right (x >= 135 and y >= 180)
            assert not (x1 > 135.0 and y1 > 180.0), (
                f"Plate {p_idx+1} PRIME TOWER RISK: {clean_lbl} X=[{x0:.1f},{x1:.1f}] Y=[{y0:.1f},{y1:.1f}]"
            )
            for onm, ox0, oy0, ox1, oy1 in placed_boxes:
                if min(ox1, x1) - max(ox0, x0) > -2.5 and min(oy1, y1) - max(oy0, y0) > -2.5:
                    raise RuntimeError(f"Plate {p_idx+1} COLLISION: {clean_lbl} vs {onm}")
            placed_boxes.append((clean_lbl, x0, y0, x1, y1))

            file_idx += 1
            total_objects += 1
            cover_id = next_id
            pages_id = next_id + 1
            top_oid = next_id + 2
            next_id += 3
            identify_id += 11

            rel_path = f"/3D/Objects/object_{file_idx}.model"
            vc_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vc]
            tc_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in tc]
            vp_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vp]
            tp_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in tp]

            sub_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<model unit="millimeter" xml:lang="en-US" '
                'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
                'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
                'requiredextensions="p">\n'
                ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                ' <resources>\n'
                f'  <object id="{cover_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <mesh>\n'
                '    <vertices>\n' + "\n".join(vc_lines) + '\n    </vertices>\n'
                '    <triangles>\n' + "\n".join(tc_lines) + '\n    </triangles>\n'
                '   </mesh>\n'
                '  </object>\n'
                f'  <object id="{pages_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <mesh>\n'
                '    <vertices>\n' + "\n".join(vp_lines) + '\n    </vertices>\n'
                '    <triangles>\n' + "\n".join(tp_lines) + '\n    </triangles>\n'
                '   </mesh>\n'
                '  </object>\n'
                ' </resources>\n'
                '</model>\n'
            )
            part_files.append((rel_path.lstrip("/"), sub_xml.encode("utf-8")))
            model_rels_xml.append(
                f' <Relationship Target="{rel_path}" Id="rel-{file_idx}" '
                'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            )

            wrapper_objs_xml.append(
                f'  <object id="{top_oid}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <components>\n'
                f'    <component p:path="{rel_path}" objectid="{cover_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                f'    <component p:path="{rel_path}" objectid="{pages_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                '   </components>\n'
                '  </object>'
            )

            wx, wy, wz = ox + cx, oy + cy, hz
            build_xml.append(
                f'  <item objectid="{top_oid}" p:UUID="{uuid.uuid4()}" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" printable="1"/>'
            )

            esc_lbl = xml_escape(clean_lbl)
            tot_faces = len(tc) + len(tp)
            ms_objects_xml.append(
                f'  <object id="{top_oid}">\n'
                f'    <metadata key="name" value="{esc_lbl}"/>\n'
                '    <metadata key="extruder" value="1"/>\n'
                f'    <metadata face_count="{tot_faces}"/>\n'
                f'    <part id="{cover_id}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
                f'      <metadata key="name" value="1_Book_Cover"/>\n'
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{xml_escape(cover_stl.name)}"/>\n'
                f'      <metadata key="source_object_id" value="{file_idx - 1}"/>\n'
                '      <metadata key="source_volume_id" value="0"/>\n'
                '      <metadata key="source_offset_x" value="0"/>\n'
                '      <metadata key="source_offset_y" value="0"/>\n'
                '      <metadata key="source_offset_z" value="0"/>\n'
                '      <metadata key="extruder" value="1"/>\n'
                f'      <mesh_stat face_count="{len(tc)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                '    </part>\n'
                f'    <part id="{pages_id}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
                f'      <metadata key="name" value="2_Book_Pages"/>\n'
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{xml_escape(pages_stl.name)}"/>\n'
                f'      <metadata key="source_object_id" value="{file_idx - 1}"/>\n'
                '      <metadata key="source_volume_id" value="1"/>\n'
                '      <metadata key="source_offset_x" value="0"/>\n'
                '      <metadata key="source_offset_y" value="0"/>\n'
                '      <metadata key="source_offset_z" value="0"/>\n'
                '      <metadata key="extruder" value="2"/>\n'
                f'      <mesh_stat face_count="{len(tp)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                '    </part>\n'
                '  </object>'
            )

            plate_instances_xml.append(
                '    <model_instance>\n'
                f'      <metadata key="object_id" value="{top_oid}"/>\n'
                '      <metadata key="instance_id" value="0"/>\n'
                f'      <metadata key="identify_id" value="{identify_id}"/>\n'
                '    </model_instance>'
            )

            ms_assemble_xml.append(
                f'   <assemble_item object_id="{top_oid}" instance_id="0" '
                f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" offset="0 0 0" />'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{top_oid}" volume_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
            )
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{top_oid}" volume_id="1" transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
            )
            cut_info_xml.append(
                f' <object id="{top_oid}">\n'
                '  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n'
                ' </object>'
            )

        ms_plates_xml.append(
            '  <plate>\n'
            f'    <metadata key="plater_id" value="{p_idx + 1}"/>\n'
            f'    <metadata key="plater_name" value="{xml_escape(p_title)}"/>\n'
            '    <metadata key="locked" value="false"/>\n'
            '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
            '    <metadata key="filament_maps" value="1 1"/>\n'
            '    <metadata key="filament_volume_maps" value="0 0"/>\n'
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

    with tempfile.TemporaryDirectory(prefix="mw71_2c_") as td:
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

        exported = td_p / "exported.3mf"
        res_v = subprocess.run(
            [str(bambu_bin), "--export-3mf", str(exported), str(staged)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        combo = (res_v.stdout or "") + "\n" + (res_v.stderr or "")
        assert res_v.returncode == 0 and exported.exists() and "invalid config" not in combo.lower(), (
            f"Bambu CLI --export-3mf failed ({res_v.returncode}):\n{combo[-1500:]}"
        )

        # Verify plate counts + extruder=2 preservation, and re-apply clean plate names + P2S project_settings
        with zipfile.ZipFile(exported, "r") as zv:
            v_ms_txt = zv.read("Metadata/model_settings.config").decode("utf-8")
            v_ms = ET.fromstring(v_ms_txt)
            v_plates = v_ms.findall("plate")
            counts = [len(pl.findall("model_instance")) for pl in v_plates]
            expected_counts = [len(pl_items) for _, pl_items in plates_spec]
            assert counts == expected_counts, f"Plate instance mismatch: got {counts}, expected {expected_counts}"

            ext2_cnt = v_ms_txt.count('<metadata key="extruder" value="2"/>')
            assert ext2_cnt == total_objects, (
                f"Expected {total_objects} extruder=2 page sub-parts, got {ext2_cnt}!"
            )

            for pl_el, (p_title_raw, _) in zip(v_plates, plates_spec):
                p_title = sanitize_bambu_name(p_title_raw)
                nm_el = pl_el.find("metadata[@key='plater_name']")
                if nm_el is not None:
                    nm_el.attrib["value"] = p_title
                else:
                    ET.SubElement(pl_el, "metadata", {"key": "plater_name", "value": p_title})

            patched_ms = ET.tostring(v_ms, encoding="utf-8", xml_declaration=True)
            out_3mf.parent.mkdir(parents=True, exist_ok=True)
            if out_3mf.exists():
                out_3mf.unlink()
            with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
                for info in zv.infolist():
                    if info.filename == "Metadata/model_settings.config":
                        zout.writestr(info, patched_ms)
                    elif info.filename == "Metadata/project_settings.config":
                        zout.writestr(info, proj_bytes)
                    else:
                        zout.writestr(info, zv.read(info.filename))

        slice_stats: list[dict] = []
        if run_slice_verify:
            slice_dir = td_p / "slice_out"
            slice_dir.mkdir(exist_ok=True)
            sliced_name = "sliced_check.3mf"
            sliced_3mf = slice_dir / sliced_name
            res_s = subprocess.run(
                [
                    str(bambu_bin),
                    "--slice",
                    "0",
                    "--outputdir",
                    str(slice_dir),
                    "--export-3mf",
                    sliced_name,
                    str(out_3mf),
                ],
                capture_output=True,
                text=True,
                timeout=240,
            )
            result_json_p = slice_dir / "result.json"
            assert result_json_p.exists(), (
                f"Bambu CLI --slice 0 produced no result.json ({res_s.returncode}) on {out_3mf.name}"
            )
            rjson = json.loads(result_json_p.read_text(encoding="utf-8"))
            assert rjson.get("return_code") == 0 and sliced_3mf.exists(), (
                f"Bambu CLI --slice 0 failed on {out_3mf.name}: {rjson.get('error_string')} (rc={rjson.get('return_code')})"
            )

            for pl in rjson.get("sliced_plates", []):
                warn = pl.get("warning_message", "")
                assert not warn, f"Bambu slice warning on {out_3mf.name} P{pl.get('id')}: {warn}"
                pred_s = int(round(float(pl.get("total_predication", 0) or 0)))
                fils = []
                tot_g = 0.0
                model_g = 0.0
                for f_el in pl.get("filaments", []):
                    ug = float(f_el.get("total_used_g", 0) or 0)
                    mg = float(f_el.get("main_used_g", 0) or 0)
                    tot_g += ug
                    model_g += mg
                    fid = int(f_el.get("id", 1))
                    fils.append({
                        "id": fid,
                        "color": SLOT1_COVER_HEX if fid == 1 else SLOT2_PAGES_HEX,
                        "main_used_g": round(mg, 2),
                        "total_used_g": round(ug, 2),
                    })
                assert len(fils) == 2 and all(f["main_used_g"] > 0 for f in fils), (
                    f"Expected both extruders active on {out_3mf.name} P{pl.get('id')}, got {fils}"
                )
                slice_stats.append({
                    "plate": int(pl.get("id", 1)),
                    "prediction_sec": pred_s,
                    "prediction_hm": f"{pred_s // 3600}h {(pred_s % 3600) // 60}m",
                    "model_g": round(model_g, 2),
                    "total_g": round(tot_g, 2),
                    "filaments": fils,
                    "filament_swaps": int(pl.get("filament_change_times", 0)),
                })

            # Refresh thumbnails from Bambu's freshly sliced 3mf while keeping clean unsliced project size
            with zipfile.ZipFile(sliced_3mf, "r") as zs:
                thumb_map = {
                    info.filename: zs.read(info.filename)
                    for info in zs.infolist()
                    if (info.filename.startswith("Metadata/plate_") or info.filename.startswith("Metadata/top_"))
                    and info.filename.endswith(".png")
                }
            if thumb_map:
                tmp_final = td_p / "final_with_thumbs.3mf"
                with zipfile.ZipFile(out_3mf, "r") as zin, zipfile.ZipFile(
                    tmp_final, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
                ) as zout:
                    written = set()
                    for info in zin.infolist():
                        if info.filename in thumb_map:
                            zout.writestr(info.filename, thumb_map[info.filename])
                            written.add(info.filename)
                        else:
                            zout.writestr(info, zin.read(info.filename))
                    for k, v in thumb_map.items():
                        if k not in written:
                            zout.writestr(k, v)
                shutil.copy2(tmp_final, out_3mf)

    print(f"[3MF OK] {out_3mf.name} ({out_3mf.stat().st_size // 1024} KB) | plates={n_plates} | objs={total_objects}")
    for st in slice_stats:
        f_desc = ", ".join(
            f"Slot{f['id']}({f['color']})={f['main_used_g']:.2f}g model/{f['total_used_g']:.2f}g tot"
            for f in st["filaments"]
        )
        print(
            f"   [SLICE P{st['plate']}] time={st['prediction_hm']} | model={st['model_g']:.2f}g | "
            f"total={st['total_g']:.2f}g | swaps={st['filament_swaps']} | {f_desc}"
        )
    return {
        "file": str(out_3mf),
        "plates": n_plates,
        "objects": total_objects,
        "slice_stats": slice_stats,
    }


def make_grid(
    prefix: str,
    cover_stl: Path,
    pages_stl: Path,
    cols: int,
    rows: int,
    pitch_x: float,
    pitch_y: float,
    y_start: float,
) -> list[tuple[str, Path, Path, float, float]]:
    """Build a centered XY grid keeping Y well clear of the back-right Prime Tower (Y <= 165mm)."""
    items = []
    span_x = (cols - 1) * pitch_x
    x_start = 0.5 * BED_W - 0.5 * span_x
    idx = 0
    for r in range(rows):
        for c in range(cols):
            idx += 1
            items.append((f"{prefix}_{idx:02d}", cover_stl, pages_stl, x_start + c * pitch_x, y_start + r * pitch_y))
    return items


def main() -> None:
    pairs = export_and_verify_split_stls()
    c21, p21 = pairs["21"]
    c22, p22 = pairs["22"]

    PROFILE_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Model #21 Dedicated 2-Color AMS .3mf (Plate 1: 12-Pack Batch | Plate 2: Single Keychain)
    m21_3mf = PROFILE_DIR / "MW_71_21_StickerWrap_Book_Keychain_SlimTopLoop_Paged_2Color_AMS_P2S.3mf"
    build_2color_multiplate_3mf(
        plates_spec=[
            (
                "Plate 1 - 12-Pack 2-Color Keychains (#21 SlimTopLoop Paged)",
                make_grid("21_Book_Keychain_2Color", c21, p21, cols=6, rows=2, pitch_x=24.0, pitch_y=38.0, y_start=90.0),
            ),
            (
                "Plate 2 - Single 2-Color Keychain (#21 SlimTopLoop Paged)",
                [("21_Book_Keychain_2Color_Single", c21, p21, 128.0, 118.0)],
            ),
        ],
        out_3mf=m21_3mf,
        title="MW_71 #21 Sticker-Wrap Paged Book Keychain (2-Color AMS Cover + Pages)",
        run_slice_verify=True,
    )

    # 2. Model #22 Dedicated 2-Color AMS .3mf (Plate 1: 14-Pack Shelf Tier | Plate 2: Single Book)
    m22_3mf = PROFILE_DIR / "MW_71_22_StickerWrap_Mini_Book_Plain_Paged_2Color_AMS_P2S.3mf"
    build_2color_multiplate_3mf(
        plates_spec=[
            (
                "Plate 1 - 14-Pack 2-Color Shelf Books (#22 Plain Paged)",
                make_grid("22_Mini_Book_2Color", c22, p22, cols=7, rows=2, pitch_x=24.0, pitch_y=36.0, y_start=92.0),
            ),
            (
                "Plate 2 - Single 2-Color Shelf Book (#22 Plain Paged)",
                [("22_Mini_Book_2Color_Single", c22, p22, 128.0, 118.0)],
            ),
        ],
        out_3mf=m22_3mf,
        title="MW_71 #22 Sticker-Wrap Paged Plain Mini Book (2-Color AMS Cover + Pages)",
        run_slice_verify=True,
    )

    # 3. Combined 2-Color Suite .3mf (Plate 1: Mixed 12-Pack | Plate 2: 24 Plain Books | Plate 3: 24 Keychains)
    combo_3mf = PROFILE_DIR / "MW_71_21_22_StickerWrap_Paged_Books_And_Keychains_2Color_AMS_P2S.3mf"
    mixed_12 = (
        make_grid("22_Mini_Book_2Color", c22, p22, cols=6, rows=1, pitch_x=24.0, pitch_y=36.0, y_start=88.0)
        + make_grid("21_Book_Keychain_2Color", c21, p21, cols=6, rows=1, pitch_x=24.0, pitch_y=36.0, y_start=128.0)
    )
    build_2color_multiplate_3mf(
        plates_spec=[
            ("Plate 1 - Mixed 12-Pack (6 Keychains #21 + 6 Books #22)", mixed_12),
            (
                "Plate 2 - 24-Pack 2-Color Plain Books (#22)",
                make_grid("22_Mini_Book_2Color", c22, p22, cols=6, rows=4, pitch_x=24.0, pitch_y=32.0, y_start=42.0),
            ),
            (
                "Plate 3 - 24-Pack 2-Color Keychains (#21)",
                make_grid("21_Book_Keychain_2Color", c21, p21, cols=6, rows=4, pitch_x=24.0, pitch_y=36.0, y_start=38.0),
            ),
        ],
        out_3mf=combo_3mf,
        title="MW_71 #21 & #22 Sticker-Wrap Paged Books & Keychains (2-Color AMS Suite)",
        run_slice_verify=True,
    )

    print("\nALL 2-COLOR STLS AND BAMBU STUDIO SLICED .3MF FILES COMPLETE!")


if __name__ == "__main__":
    main()
