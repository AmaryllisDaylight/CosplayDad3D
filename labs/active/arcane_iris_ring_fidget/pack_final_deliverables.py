#!/usr/bin/env python3
"""
Package Final Working Deliverables for Eclipse Astrolabe Expanding Ring Fidget (R13)
====================================================================================
Builds and verifies ALL production files in:
  G:\My Drive\!cosplaydad3d\_Labs\arcane_iris_ring_fidget\FINAL_Eclipse_Astrolabe_Ring_Fidget\

Deliverables:
  1. Eclipse_Astrolabe_Expanding_Ring_Fidget.stl
       Full 20-link watertight print-in-place STL (Z=0, centered, zero supports/brim).
  2. Eclipse_Astrolabe_Expanding_Ring_Fidget_SingleColor.3mf
       Native Bambu Studio 3MF (0.20mm exact layer grid, 3 walls, Arachne, 15% gyroid,
       0 supports, no brim, slow first layer 30mm/s, 25mm/s bridge speed, 0.12mm EFC).
  3. Eclipse_Astrolabe_Expanding_Ring_Fidget_1Swap_DualColor_RECOMMENDED.3mf
       Native 2-part Bambu Studio Assembly 3MF (Arcane Teal Z=0..7.40mm on Extruder 1 +
       Burnished Gold Z=7.40..9.40mm on Extruder 2 -> EXACTLY 1 filament swap, zero waste!).
  4. Eclipse_Astrolabe_Expanding_Ring_Fidget_AMS_TopBot_DualColor.3mf
       Native 2-part Bambu Studio AMS Assembly 3MF (10 Bottom Blades Extruder 1 +
       10 Top Blades Extruder 2, matching the reference DUAL COLOR 3MF architecture!).
  5. Evolution_Board_R01_to_R13.jpg + R13 Audit Sheet + R13 Blueprint + R13 QA JSON.

All 3MF archives are round-trip verified via `bambu-studio.exe --export-3mf` AND audited
via `cosplaydad.cad.plate_audit.audit_3mf(..., allow_pip=True, render_3d=True)`!
"""

from __future__ import annotations

import datetime
import json
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE = Path(r"c:\P\CosplayDad3D")
FR_DIR = WORKSPACE / "scripts" / "franchises"
for _p in (SCRIPT_DIR, WORKSPACE, FR_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_mw100_bambu_3mf as bm
from build_eclipse_iris import (
    EclipseIrisSpec,
    batch_union,
    build_full_assembly,
    export_multi_island_stl,
    get_z_swap_mm,
)
import manifold3d as mf
from cosplaydad.cad import bambu_thumbnails, plate_audit
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock

BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
LAB_ROOT = Path(r"G:\My Drive\!cosplaydad3d\_Labs\arcane_iris_ring_fidget")
R13_DIR = LAB_ROOT / "R13"
OUT_DIR = LAB_ROOT / "FINAL_Eclipse_Astrolabe_Ring_Fidget"

# Tuned Arcane Teal + Burnished Gold Bambu Filament Hex Colors
COL_TEAL = "#1A7088"
COL_GOLD = "#D9A840"


def _load_font(size: int = 20):
    for fp in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/consolab.ttf",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _load_bambu_fidget_settings(filament_colors: list[str], enable_prime_tower: bool = False) -> tuple[bytes, str]:
    """Clone studio-verified Bambu Studio 02.08.02.61 P2S schema tuned for exact 0.20mm PIP fidget printing."""
    raw_bytes, ver = bm.load_bambu_p2s_settings_template(filament_colors, any_supports=False)
    ps = json.loads(raw_bytes.decode("utf-8"))

    # EXACT 0.20 mm Layer-Grid Settings matching R13 CAD Z-planes (4.40 / 5.00 / 6.00 / 7.00 / 7.40 / 8.40 / 9.40 mm!)
    ps["layer_height"] = "0.2"
    ps["initial_layer_print_height"] = "0.2"
    ps["wall_loops"] = "3"
    ps["wall_generator"] = "arachne"
    ps["detect_thin_wall"] = "1"
    ps["sparse_infill_density"] = "15%"
    ps["sparse_infill_pattern"] = "gyroid"
    ps["top_shell_layers"] = "5"
    ps["bottom_shell_layers"] = "4"
    ps["enable_support"] = "0"
    ps["brim_type"] = "no_brim"
    ps["brim_width"] = "0"
    ps["enable_prime_tower"] = "1" if enable_prime_tower else "0"
    # Print-in-place precision tuning (40 Layer-1 Ø5.44mm pin feet + crisp 45° vaulted bridges)
    ps["elefant_foot_compensation"] = "0.12"
    ps["initial_layer_speed"] = "30"
    ps["initial_layer_infill_speed"] = "60"
    ps["bridge_speed"] = "25"
    ps["bridge_flow"] = "0.9"
    ps["wall_sequence"] = "inner wall/outer wall"
    ps["seam_position"] = "aligned"
    ps["curr_bed_type"] = "Textured PEI Plate"

    for i in range(min(len(filament_colors), len(ps.get("filament_colour", [])))):
        ps["filament_colour"][i] = filament_colors[i]

    return json.dumps(ps, indent=4).encode("utf-8"), ver


def _weld_stl(stl_path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Load STL and weld coincident vertices cleanly, returning (verts_world, faces, bb_min, bb_max)."""
    tm = trimesh.load(stl_path, force="mesh")
    vs_raw = np.asarray(tm.vertices, dtype=np.float64)
    ts_raw = np.asarray(tm.faces, dtype=np.int32)
    vq = np.round(vs_raw * 100000.0).astype(np.int64)
    uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
    vs = uniq_vq.astype(np.float64) / 100000.0
    ts = inv[ts_raw].astype(np.int32)
    keep = (ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])
    ts = ts[keep]
    return vs, ts, vs.min(axis=0), vs.max(axis=0)


def build_native_assembly_3mf(
    parts: list[tuple[Path, str, int]],  # [(stl_path, part_name, extruder_1based), ...]
    filament_colors: list[str],
    out_3mf: Path,
    title: str,
    assembly_name: str,
    plate_name: str,
    enable_prime_tower: bool = False,
) -> dict:
    """
    Build a native Bambu Studio single-plate multi-part Assembly `.3mf` (1 clickable PIP `<object>`
    containing 1 or 2 aligned sub-`<part>` meshes with per-part extruder assignments), round-trip
    normalized & verified via `bambu-studio.exe --export-3mf`!
    """
    assert BAMBU_BIN.exists(), f"Bambu Studio CLI not found at {BAMBU_BIN}"
    proj_bytes, bbl_ver = _load_bambu_fidget_settings(filament_colors, enable_prime_tower=enable_prime_tower)
    today_str = datetime.date.today().isoformat()

    loaded_parts = []
    all_mins = []
    all_maxs = []
    for stl_p, p_name, ext_slot in parts:
        vs, ts, bmin, bmax = _weld_stl(stl_p)
        loaded_parts.append((stl_p, p_name, ext_slot, vs, ts, bmin, bmax))
        all_mins.append(bmin)
        all_maxs.append(bmax)

    glob_min = np.min(np.vstack(all_mins), axis=0)
    glob_max = np.max(np.vstack(all_maxs), axis=0)
    # Common assembly center in STL coordinates (preserving exact relative registration between parts!)
    asm_mid = 0.5 * (glob_min + glob_max)
    asm_half = 0.5 * (glob_max - glob_min)

    # Place assembly centered at (128.0, 128.0) on 256x256 bed with exact bottom Z = 0.000!
    wx, wy, wz = 128.0, 128.0, float(asm_half[2])

    part_files: list[tuple[str, bytes]] = []
    model_rels_xml: list[str] = []
    comp_xml: list[str] = []
    ms_parts_xml: list[str] = []
    ms_assemble_xml: list[str] = []

    obj_id = len(loaded_parts) + 1
    obj_uuid = str(uuid.uuid4())
    item_uuid = str(uuid.uuid4())
    total_faces = 0

    for idx, (stl_p, p_name, ext_slot, vs, ts, bmin, bmax) in enumerate(loaded_parts, start=1):
        # Local mesh coordinates relative to common assembly center `asm_mid`
        vc = vs - asm_mid
        total_faces += len(ts)
        p_uuid = str(uuid.uuid4())
        c_uuid = str(uuid.uuid4())
        ms_p_uuid = str(uuid.uuid4())

        v_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vc]
        t_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in ts]
        rel_path = f"/3D/Objects/object_{idx}.model"
        part_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<model unit="millimeter" xml:lang="en-US" '
            'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
            'requiredextensions="p">\n'
            ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
            ' <resources>\n'
            f'  <object id="{idx}" p:UUID="{p_uuid}" type="model">\n'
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
            f' <Relationship Target="{rel_path}" Id="rel-{idx}" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        )
        comp_xml.append(
            f'    <component p:path="{rel_path}" objectid="{idx}" p:UUID="{c_uuid}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
        )
        esc_p = xml_escape(p_name)
        ms_parts_xml.append(
            f'    <part id="{idx}" subtype="normal_part" uuid="{ms_p_uuid}">\n'
            f'      <metadata key="name" value="{esc_p}"/>\n'
            '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
            f'      <metadata key="extruder" value="{ext_slot}"/>\n'
            f'      <metadata key="source_file" value="{xml_escape(stl_p.name)}"/>\n'
            '      <metadata key="source_object_id" value="0"/>\n'
            '      <metadata key="source_volume_id" value="0"/>\n'
            f'      <metadata key="source_offset_x" value="{asm_mid[0]:.5f}"/>\n'
            f'      <metadata key="source_offset_y" value="{asm_mid[1]:.5f}"/>\n'
            f'      <metadata key="source_offset_z" value="{asm_mid[2]:.5f}"/>\n'
            f'      <mesh_stat face_count="{len(ts)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
            '    </part>'
        )
        ms_assemble_xml.append(
            f'   <assemble_item object_id="{obj_id}" volume_id="{idx - 1}" transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
        )

    wrapper_obj_xml = (
        f'  <object id="{obj_id}" p:UUID="{obj_uuid}" type="model">\n'
        '   <components>\n' + "\n".join(comp_xml) + '\n   </components>\n'
        '  </object>'
    )
    build_xml = (
        f'  <item objectid="{obj_id}" p:UUID="{item_uuid}" '
        f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" printable="1"/>'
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
        f' <metadata name="Title">{xml_escape(title)}</metadata>\n'
        ' <resources>\n' + wrapper_obj_xml + '\n </resources>\n'
        f' <build p:UUID="{uuid.uuid4()}">\n' + build_xml + '\n </build>\n'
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
    ms_assemble_head = (
        f'   <assemble_item object_id="{obj_id}" instance_id="0" '
        f'transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" offset="0 0 0" />'
    )
    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        f'  <object id="{obj_id}">\n'
        f'    <metadata key="name" value="{xml_escape(assembly_name)}"/>\n'
        '    <metadata key="extruder" value="1"/>\n'
        '    <metadata key="enable_support" value="0"/>\n'
        '    <metadata key="brim_type" value="no_brim"/>\n'
        '    <metadata key="brim_width" value="0"/>\n'
        f'    <metadata face_count="{total_faces}"/>\n'
        + "\n".join(ms_parts_xml) + '\n'
        '  </object>\n'
        '  <plate>\n'
        '    <metadata key="plater_id" value="1"/>\n'
        f'    <metadata key="plater_name" value="{xml_escape(plate_name)}"/>\n'
        '    <metadata key="locked" value="false"/>\n'
        '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
        '    <model_instance>\n'
        f'      <metadata key="object_id" value="{obj_id}"/>\n'
        '      <metadata key="instance_id" value="0"/>\n'
        '      <metadata key="identify_id" value="111"/>\n'
        '    </model_instance>\n'
        '  </plate>\n'
        '  <assemble>\n'
        + ms_assemble_head + '\n'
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
    cut_info_doc = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<objects>\n'
        f' <object id="{obj_id}">\n'
        '  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n'
        ' </object>\n'
        '</objects>\n'
    )
    fil_seq = {"plate_1": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}}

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

        exported = td_p / "exported.3mf"
        res_v = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(exported), str(staged)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        combo = (res_v.stdout or "") + "\n" + (res_v.stderr or "")
        assert res_v.returncode == 0 and exported.exists() and "invalid config" not in combo.lower(), (
            f"Bambu CLI verify failed ({res_v.returncode}): {combo[:400]}"
        )

        out_3mf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(exported, out_3mf)

    # Inject crisp 3D plate thumbnails using studio bambu_thumbnails if hero render exists
    hero_png = R13_DIR / "_panels_R13" / "1_hero.png"
    if hero_png.exists():
        try:
            bambu_thumbnails.inject_plate_thumbs_into_3mf(out_3mf, [hero_png])
        except Exception as exc:
            print(f"  [warn] thumbnail injection skipped for {out_3mf.name}: {exc}")

    return {
        "file": out_3mf.name,
        "path": str(out_3mf),
        "size_mb": round(out_3mf.stat().st_size / (1024 * 1024), 2),
        "parts": len(parts),
        "dims_mm": [round(float(x), 2) for x in (glob_max - glob_min)],
    }


def build_evolution_board(out_path: Path) -> Path:
    """Create a crisp 6-tile visual progression strip showing Reference -> R01 -> R03 -> R07 -> R11 -> R13 Final."""
    tiles = [
        (LAB_ROOT / "ref_dual_plate_1.png", "REFERENCE (Plain Smooth Bars)", "Unadorned 0.22mm tight-pin ring"),
        (LAB_ROOT / "R01" / "_panels_R01" / "1_hero.png", "R01 Prototype (Pro 6.8 | Flash 7.0)", "Initial N=12 concept; sharp notches"),
        (LAB_ROOT / "R03" / "_panels_R03" / "1_hero.png", "R03 Decagram (Pro 8.5 | Flash 8.4)", "N=10 bowed blades, 52.5° pins"),
        (LAB_ROOT / "R07" / "_panels_R07" / "1_hero.png", "R07 Filleted Pin (Flash 8.9 | Pro A/B 8.6)", "Monolithic cloisonné, filleted waist"),
        (LAB_ROOT / "R11" / "_panels_R11" / "1_hero.png", "R11 Vaulted Arch (Flash A/B 9.2 | Pro A/B 8.7)", "45° vaulted arch + backlit cutaway"),
        (LAB_ROOT / "R13" / "_panels_R13" / "1_hero.png", "R13 FINAL CHAMPION (9.0-9.4 / 10)", "Sunlit Z=7.00 bays, 7.40 1-swap, solid Z=0"),
    ]
    tw, th = 620, 420
    pad = 16
    hdr_h = 62
    cap_h = 52
    W = 3 * tw + 4 * pad
    H = hdr_h + 2 * (th + cap_h + pad) + pad
    canvas = Image.new("RGB", (W, H), (12, 15, 22))
    dr = ImageDraw.Draw(canvas)
    f_hdr = _load_font(24)
    f_t = _load_font(16)
    f_s = _load_font(13)

    dr.text(
        (pad, 16),
        "ECLIPSE ASTROLABE — AUTOLAB ITERATIVE REVIEW-FIX EVOLUTION (Reference -> R01 -> R13 Championship)",
        fill=(246, 222, 150),
        font=f_hdr,
    )

    for idx, (img_p, title_txt, sub_txt) in enumerate(tiles):
        r, c = idx // 3, idx % 3
        x = pad + c * (tw + pad)
        y = hdr_h + r * (th + cap_h + pad)
        if img_p.exists():
            im = Image.open(img_p).convert("RGB")
            # Fit inside tw x th preserving aspect ratio on dark slate matte
            im.thumbnail((tw, th), Image.Resampling.LANCZOS)
            bg = Image.new("RGB", (tw, th), (20, 24, 32))
            bg.paste(im, ((tw - im.width) // 2, (th - im.height) // 2))
            canvas.paste(bg, (x, y))
        border_col = (245, 197, 90) if idx == len(tiles) - 1 else (74, 88, 112)
        dr.rectangle([x, y, x + tw, y + th + cap_h], outline=border_col, width=3 if idx == len(tiles) - 1 else 2)
        dr.rectangle([x, y + th, x + tw, y + th + cap_h], fill=(20, 25, 34))
        dr.text((x + 10, y + th + 6), title_txt, fill=(246, 224, 154) if idx == len(tiles) - 1 else (232, 240, 250), font=f_t)
        dr.text((x + 10, y + th + 28), sub_txt, fill=(168, 184, 206), font=f_s)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=93)
    return out_path


def _clean_watertight_manifold(m: mf.Manifold, eps: float = 0.008) -> mf.Manifold:
    """Lossless 8-micron topological cleanup guaranteeing 100% float32-watertight STL output (0 slivers)."""
    m2 = m.set_tolerance(eps).simplify(eps)
    mesh = m2.to_mesh()
    v = np.round(mesh.vert_properties[:, :3].astype(np.float64), 4)
    f = mesh.tri_verts
    mc = mf.Mesh(vert_properties=v.astype(np.float32), tri_verts=f.astype(np.uint32))
    mc.merge()
    m3 = mf.Manifold(mc).simplify(eps)
    assert m3.status() == mf.Error.NoError, f"Clean manifold failed: {m3.status()}"
    return m3


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"=== PACKAGING FINAL R13 DELIVERABLES -> {OUT_DIR} ===")

    # 1. Build 100% float32-watertight, 0-sliver, lossless-8-micron R13 geometry directly from CAD
    spec = EclipseIrisSpec(version="R13")
    asm = build_full_assembly(spec, phi_deg=spec.phi_print_deg)
    bots_clean = [_clean_watertight_manifold(m) for m in asm["bot"]]
    tops_clean = [_clean_watertight_manifold(m) for m in asm["top"]]
    bot_all = batch_union(bots_clean)
    top_all = batch_union(tops_clean)
    full_all = batch_union([bot_all, top_all])

    z_swap = get_z_swap_mm(spec)  # 7.40 mm exact (Layer 37)
    low_box = mf.Manifold.cube([380.0, 380.0, z_swap + 2.0], center=True).translate([0.0, 0.0, 0.5 * (z_swap - 2.0)])
    hi_box = mf.Manifold.cube([380.0, 380.0, 30.0], center=True).translate([0.0, 0.0, z_swap + 15.0])
    swap_lo = _clean_watertight_manifold(full_all ^ low_box)
    swap_hi = _clean_watertight_manifold(full_all ^ hi_box)

    tmp_stl_dir = OUT_DIR / "_clean_parts_cache"
    tmp_stl_dir.mkdir(parents=True, exist_ok=True)
    final_stl = OUT_DIR / "Eclipse_Astrolabe_Expanding_Ring_Fidget.stl"
    src_full = final_stl
    src_bot = tmp_stl_dir / "R13_clean_bot.stl"
    src_top = tmp_stl_dir / "R13_clean_top.stl"
    src_1lo = tmp_stl_dir / "R13_clean_1swap_lo.stl"
    src_1hi = tmp_stl_dir / "R13_clean_1swap_hi.stl"

    export_multi_island_stl(full_all, final_stl)
    export_multi_island_stl(bot_all, src_bot)
    export_multi_island_stl(top_all, src_top)
    export_multi_island_stl(swap_lo, src_1lo)
    export_multi_island_stl(swap_hi, src_1hi)

    # Verify STL watertightness, exact 20/20 watertight islands, and exact Z=0.000 grounding
    tm_stl = trimesh.load(final_stl, force="mesh")
    islands = tm_stl.split(only_watertight=False)
    n_watertight = sum(1 for isl in islands if isl.is_watertight)
    print(
        f"  [STL] {final_stl.name}: {len(islands)} islands ({n_watertight} watertight), "
        f"whole_watertight={tm_stl.is_watertight}, tris={len(tm_stl.faces):,}, "
        f"bounds_z=[{tm_stl.bounds[0,2]:.4f}, {tm_stl.bounds[1,2]:.4f}] mm, "
        f"XY={tm_stl.extents[0]:.2f}x{tm_stl.extents[1]:.2f} mm, "
        f"size={final_stl.stat().st_size / (1024*1024):.2f} MB"
    )
    assert len(islands) == 20 and n_watertight == 20 and tm_stl.is_watertight and abs(tm_stl.bounds[0, 2]) < 1e-3, (
        f"STL verification failed: islands={len(islands)}, watertight={n_watertight}, whole={tm_stl.is_watertight}"
    )

    # 2. Native Bambu Studio 3MF #1: Single-Color Zero-Support Print-in-Place
    f_single = OUT_DIR / "Eclipse_Astrolabe_Expanding_Ring_Fidget_SingleColor.3mf"
    info_single = build_native_assembly_3mf(
        parts=[(src_full, "Eclipse_Astrolabe_PIP_Ring.stl", 1)],
        filament_colors=[COL_GOLD, COL_TEAL],
        out_3mf=f_single,
        title="Eclipse Astrolabe Expanding Ring Fidget (Single Color)",
        assembly_name="Eclipse_Astrolabe_Expanding_Ring_Fidget",
        plate_name="Plate 1 - Eclipse Astrolabe (Single Color, 0.20mm, Zero Supports)",
        enable_prime_tower=False,
    )
    print(f"  [3MF 1/3] {info_single}")

    # 3. Native Bambu Studio 3MF #2: RECOMMENDED Zero-Waste 1-Swap Dual-Color Cloisonné (Z = 7.40 mm / Layer 37!)
    f_1swap = OUT_DIR / "Eclipse_Astrolabe_Expanding_Ring_Fidget_1Swap_DualColor_RECOMMENDED.3mf"
    info_1swap = build_native_assembly_3mf(
        parts=[
            (src_1lo, "01_Arcane_Teal_Chassis_Z0_to_7p40mm.stl", 1),
            (src_1hi, "02_Burnished_Gold_Crown_Z7p40_to_9p40mm.stl", 2),
        ],
        filament_colors=[COL_TEAL, COL_GOLD],
        out_3mf=f_1swap,
        title="Eclipse Astrolabe Expanding Ring Fidget (1-Swap Zero-Waste Cloisonne)",
        assembly_name="Eclipse_Astrolabe_1Swap_Cloisonne",
        plate_name="Plate 1 - 1-Swap Dual-Color Cloisonne (Teal -> Gold @ Z=7.40mm / L37)",
        enable_prime_tower=False,
    )
    print(f"  [3MF 2/3] {info_1swap}")

    # 4. Native Bambu Studio 3MF #3: Full 2-Tier AMS Dual-Color (Bottom Blades Teal + Top Blades/Pins Gold)
    f_ams = OUT_DIR / "Eclipse_Astrolabe_Expanding_Ring_Fidget_AMS_TopBot_DualColor.3mf"
    info_ams = build_native_assembly_3mf(
        parts=[
            (src_bot, "01_Lower_Astrolabe_Blades_Teal.stl", 1),
            (src_top, "02_Upper_Crown_Blades_And_Pins_Gold.stl", 2),
        ],
        filament_colors=[COL_TEAL, COL_GOLD],
        out_3mf=f_ams,
        title="Eclipse Astrolabe Expanding Ring Fidget (Full AMS Dual-Color)",
        assembly_name="Eclipse_Astrolabe_AMS_DualColor",
        plate_name="Plate 1 - Full AMS Dual-Color (Bottom Teal / Top Gold)",
        enable_prime_tower=True,
    )
    print(f"  [3MF 3/3] {info_ams}")

    # 5. Copy R13 visual proof assets & build Evolution Board
    shutil.copy2(R13_DIR / "eclipse_iris_R13_audit6.jpg", OUT_DIR / "Eclipse_Astrolabe_R13_Audit6.jpg")
    shutil.copy2(R13_DIR / "eclipse_iris_R13_section_blueprint.png", OUT_DIR / "Eclipse_Astrolabe_R13_Blueprint.png")
    shutil.copy2(R13_DIR / "eclipse_iris_R13_qa.json", OUT_DIR / "Eclipse_Astrolabe_R13_QA.json")
    evo_p = build_evolution_board(OUT_DIR / "Evolution_Board_R01_to_R13.jpg")
    print(f"  [EVO] Saved evolution board: {evo_p}")

    # 6. Mandatory `prop-qa-gate` 3D Build-Plate Audit on ALL 3 shipped `.3mf` files (with GPU lock!)
    audit_results = {}
    with acquire_blender_gpu_lock():
        for tmf in (f_single, f_1swap, f_ams):
            rep = plate_audit.audit_3mf(tmf, out_dir=OUT_DIR, allow_pip=True, render_3d=True)
            audit_results[tmf.name] = {
                "passed": rep["passed"],
                "failures": rep["failures"],
                "visual_audit_sheet": rep["visual_audit_sheet"],
            }
            assert rep["passed"], f"3MF Plate Audit FAILED on {tmf.name}: {rep['failures']}"

    # Clean up temporary intermediate parts cache so FINAL folder stays spotless
    shutil.rmtree(tmp_stl_dir, ignore_errors=True)

    summary = {
        "final_version": "R13",
        "stl": str(final_stl),
        "3mfs": [info_single, info_1swap, info_ams],
        "plate_audits": audit_results,
        "evolution_board": str(evo_p),
    }
    (OUT_DIR / "DELIVERABLES_MANIFEST.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n=== ALL FINAL DELIVERABLES PACKED & 3D PLATE AUDITED (0 FAILURES) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
