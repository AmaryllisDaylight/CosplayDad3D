#!/usr/bin/env python3
r"""
High-Speed Batch 2-Color Bambu `.3MF` Generator (`v1`, `v2`, `v4` — 150 `.3mf`s)
================================================================================
Generates 150 ready-to-slice 2-Part Bambu Studio `.3mf` files (`50` words × `3`
versions: `v1`, `v2`, `v4`) with:
  - `Link_Body` pre-assigned to Extruder / AMS Slot 1 (`#0E1E45` Navy)
  - `Text_Letters` pre-assigned to Extruder / AMS Slot 2 (`#44D616` Lime)
  - Grouped into ONE parent assembly centered at `(128, 128, 0)` on a Bambu P2S
    plate with ZERO overlapping geometry and ZERO printer-profile overrides!

Outputs (in `<version_dir>/PreMade_2Color_3MFs/`):
  - `01_Sports_Hype_And_Dugout/HypeChain_<ver>_<SLUG>_2Color.3mf` (16)
  - `02_Youth_And_Pro_Mascots/HypeChain_<ver>_<SLUG>_2Color.3mf` (14)
  - `03_Pro_Fanbase_Favorites/HypeChain_<ver>_<SLUG>_2Color.3mf` (10)
  - `04_Family_Coaches_And_Kids/HypeChain_<ver>_<SLUG>_2Color.3mf` (10)
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from batch_generate_hype_chain_words import VERSION_FOLDER_MAP, WORD_CATALOG

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="config" ContentType="text/xml"/>
</Types>
"""

RELS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""


def run_outside_blender() -> int:
    from blender_auto_decimate import find_blender_exe
    from path_config import find_drive_root

    parser = argparse.ArgumentParser(description="Batch-generate 2-color Bambu .3mf files.")
    parser.add_argument("--version", choices=["v1", "v2", "v4"], required=True)
    parser.add_argument("--only-word", type=str, default="")
    args = parser.parse_args()

    drive_root = find_drive_root()
    ver_dir = drive_root / "04_MakerWorld_Models" / "Hype_Chain_Bail" / VERSION_FOLDER_MAP[args.version]
    out_root = ver_dir / "PreMade_2Color_3MFs"
    out_root.mkdir(parents=True, exist_ok=True)

    # Filter out the plain no-text link (`50` 2-color word links per version = `150` total!)
    word_items = [it for it in WORD_CATALOG if it[2]]
    if args.only_word:
        word_items = [
            it for it in word_items
            if it[1].upper() == args.only_word.upper() or it[2].upper() == args.only_word.upper()
        ]

    cfg = {
        "version": args.version,
        "out_root": str(out_root),
        "items": word_items,
    }

    blender_exe = find_blender_exe()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(cfg, tf, indent=2)
        cfg_path = tf.name

    try:
        cmd = [
            blender_exe,
            "-b",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "--blender-cfg",
            cfg_path,
        ]
        res = subprocess.run(cmd, check=True)
        return res.returncode
    finally:
        Path(cfg_path).unlink(missing_ok=True)


def extract_tri_mesh_arrays(obj):
    import bpy
    import bmesh
    import numpy as np

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for v in bm.verts:
        if abs(v.co.z) < 1e-4:
            v.co.z = 0.0
    bm.to_mesh(obj.data)
    bm.free()

    me = obj.data
    n_v = len(me.vertices)
    n_f = len(me.polygons)

    v_arr = np.empty(n_v * 3, dtype=np.float64)
    me.vertices.foreach_get("co", v_arr)
    v_arr = v_arr.reshape(-1, 3)

    f_arr = np.empty(n_f * 3, dtype=np.int32)
    me.polygons.foreach_get("vertices", f_arr)
    f_arr = f_arr.reshape(-1, 3)
    return v_arr, f_arr


def mesh_xml_block(obj_id: int, part_name: str, pindex: int, v_arr, f_arr) -> str:
    v_lines = [f'     <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in v_arr.tolist()]
    t_lines = [f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f_arr.tolist()]
    return (
        f'  <object id="{obj_id}" name="{part_name}" type="model" pid="10" pindex="{pindex}">\n'
        f'   <mesh>\n'
        f'    <vertices>\n' + "\n".join(v_lines) + "\n    </vertices>\n"
        f'    <triangles>\n' + "\n".join(t_lines) + "\n    </triangles>\n"
        f'   </mesh>\n'
        f'  </object>'
    )


def export_bambu_2color_3mf(
    body_obj,
    letters_obj,
    assembly_name: str,
    out_3mf: Path,
    body_hex: str = "#0E1E45FF",
    text_hex: str = "#44D616FF",
) -> tuple[int, int]:
    """
    Writes a compact, standards-compliant Bambu Studio / OrcaSlicer 2-Part `.3mf`
    where `Link_Body` = Extruder 1 and `Text_Letters` = Extruder 2 inside one assembly!
    """
    vb, fb = extract_tri_mesh_arrays(body_obj)
    vl, fl = extract_tri_mesh_arrays(letters_obj)

    blk_body = mesh_xml_block(1, "Link_Body", 0, vb, fb)
    blk_text = mesh_xml_block(2, "Text_Letters", 1, vl, fl)

    model_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">
 <metadata name="Application">BambuStudio-02.08.02.61</metadata>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <metadata name="Title">{assembly_name}</metadata>
 <metadata name="Designer">@CosplayDad3D</metadata>
 <resources>
  <basematerials id="10">
   <base name="Link_Body_Color" displaycolor="{body_hex}"/>
   <base name="Text_Letters_Color" displaycolor="{text_hex}"/>
  </basematerials>
{blk_body}
{blk_text}
  <object id="3" name="{assembly_name}" type="model">
   <components>
    <component objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
    <component objectid="2" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>
 </resources>
 <build>
  <item objectid="3" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/>
 </build>
</model>
"""

    u1 = str(uuid.uuid4())
    u2 = str(uuid.uuid4())
    total_faces = len(fb) + len(fl)
    settings_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="3">
    <metadata key="name" value="{assembly_name}"/>
    <metadata key="extruder" value="1"/>
    <metadata face_count="{total_faces}"/>
    <part id="1" subtype="normal_part" uuid="{u1}">
      <metadata key="name" value="Link_Body"/>
      <metadata key="extruder" value="1"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{len(fb)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
    <part id="2" subtype="normal_part" uuid="{u2}">
      <metadata key="name" value="Text_Letters"/>
      <metadata key="extruder" value="2"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{len(fl)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>
</config>
"""

    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", RELS_XML)
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr("Metadata/model_settings.config", settings_xml)

    return len(fb), len(fl)


def run_inside_blender(cfg_path: str) -> None:
    import os
    import bpy
    import mathutils
    from build_hype_chain_link import build_wedge_slit_cutter
    from build_hustle_link_v1 import build_outer_envelope
    from build_hustle_link_v2 import apply_bool, make_oct_loft, make_yz_loft_along_x, sample_outer_yz_profile
    from batch_generate_hype_chain_words import (
        clone_obj,
        delete_obj,
        make_parallel_stadium_loft,
        make_word_and_bridged_halo_fast,
    )

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    ver = cfg["version"]
    out_root = Path(cfg["out_root"])
    items = cfg["items"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    t_start = time.time()

    font_obj = None
    for fp in [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]:
        if os.path.exists(fp):
            font_obj = bpy.data.fonts.load(fp)
            break

    # Pre-build base templates once per version (exact full-seating geometry!)
    if ver == "v1":
        length, width, end_bar_w, inner_slot_w, height, ch, ch_in = 54.0, 33.0, 7.9, 16.4, 9.5, 1.80, 2.35
        side_curve, barrel_bulge, text_depth, halo_margin = 1.35, 0.38, 1.15, 0.75
        hx, hy = 0.5 * length, 0.5 * width
        r_hole = 0.5 * inner_slot_w
        x_crotch = hx - end_bar_w
        bar_w = hy - r_hole
        max_span_x = 2.0 * hx - 20.0
        target_h = min(5.8, height - 2.0 * ch - 2.0 * halo_margin + 0.3)

        tpl_base = build_outer_envelope("TplV1Base", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=0.0)
        in_cut = make_parallel_stadium_loft(
            "InCutV1", x_crotch, r_hole, 4.0, [(-1.0, ch_in + 1.0), (ch_in, 0.0), (height - ch_in, 0.0), (height + 1.0, ch_in + 1.0)]
        )
        apply_bool(tpl_base, in_cut, "DIFFERENCE")
        slit = build_wedge_slit_cutter(length, end_bar_w, height, 1.72, 1.08, z_chamfer=0.75)
        apply_bool(tpl_base, slit, "DIFFERENCE")

        tpl_pocket_shell = build_outer_envelope("TplPocketShell", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=-0.25)
        fl_pocket = build_outer_envelope("FlPocket", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=text_depth)
        apply_bool(tpl_pocket_shell, fl_pocket, "DIFFERENCE")

        # Zero-overlap letter shell (`inset_d = text_depth` matches pocket floor 1:1!)
        tpl_letter_shell = clone_obj(tpl_base, "TplLetShell")
        fl_let = build_outer_envelope("FlLet", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=text_depth)
        apply_bool(tpl_letter_shell, fl_let, "DIFFERENCE")

    elif ver == "v2":
        length, width, bar_w, height, ch, corner_c = 55.0, 32.4, 7.9, 9.4, 2.25, 7.2
        inner_cc = corner_c - 0.9
        text_depth, curve_recess, blend_w = 0.95, 0.95, 2.2
        hx, hy = 0.5 * length, 0.5 * width
        straight_half = hx - corner_c
        max_span_x = 2.0 * (straight_half - blend_w - 1.6)
        target_h = 6.5

        tpl_base = make_oct_loft("TplV2Base", hx, hy, corner_c, [(0.0, ch), (ch, 0.0), (height - ch, 0.0), (height, ch)])
        in_cut = make_oct_loft(
            "InCutV2", hx, hy, inner_cc, [(-1.0, bar_w - ch - 1.0), (ch, bar_w), (height - ch, bar_w), (height + 1.0, bar_w - ch - 1.0)]
        )
        apply_bool(tpl_base, in_cut, "DIFFERENCE")
        slit = build_wedge_slit_cutter(length, bar_w, height, 1.72, 1.08, z_chamfer=0.75)
        apply_bool(tpl_base, slit, "DIFFERENCE")

    else:  # v4
        length, width, bar_w, height, ch, corner_c = 55.0, 32.4, 7.9, 9.5, 2.25, 7.2
        inner_cc = corner_c - 0.9
        recess_depth, halo_margin = 1.25, 0.80
        hx, hy = 0.5 * length, 0.5 * width
        max_span_x = 2.0 * (hx - corner_c) - 3.6
        target_h = 7.0

        tpl_base = make_oct_loft("TplV4Base", hx, hy, corner_c, [(0.0, ch), (ch, 0.0), (height - ch, 0.0), (height, ch)])
        in_cut = make_oct_loft(
            "InCutV4", hx, hy, inner_cc, [(-1.0, bar_w - ch - 1.0), (ch, bar_w), (height - ch, bar_w), (height + 1.0, bar_w - ch - 1.0)]
        )
        apply_bool(tpl_base, in_cut, "DIFFERENCE")
        slit = build_wedge_slit_cutter(length, bar_w, height, 1.72, 1.08, z_chamfer=0.75)
        apply_bool(tpl_base, slit, "DIFFERENCE")

    for idx, (cat_folder, slug, word_txt) in enumerate(items, 1):
        asm_name = f"HypeChain_{ver}_{slug}_2Color"
        out_3mf = out_root / cat_folder / f"{asm_name}.3mf"
        body_ob = clone_obj(tpl_base, f"Body_{slug}")

        if ver == "v1":
            halo_ray, let_ob, _ = make_word_and_bridged_halo_fast(
                word_txt,
                font_obj,
                max_span_x,
                target_h,
                0.5 * height,
                y_in_let=-hy + bar_w + 1.5,
                y_out_let=-hy - 5.0,
                y_in_halo=-hy + bar_w + 1.5,
                y_out_halo=-hy - 5.0,
                halo_margin=halo_margin,
                need_halo=True,
                both_sides=True,
            )
            apply_bool(halo_ray, tpl_pocket_shell, "INTERSECT", keep_tool=True)
            apply_bool(body_ob, halo_ray, "DIFFERENCE")
            apply_bool(let_ob, tpl_letter_shell, "INTERSECT", keep_tool=True)

        elif ver == "v2":
            _, let_ob, actual_w = make_word_and_bridged_halo_fast(
                word_txt,
                font_obj,
                max_span_x,
                target_h,
                0.5 * height,
                y_in_let=-hy + ch + 2.0,
                y_out_let=-hy - text_depth - 3.0,
                y_in_halo=0.0,
                y_out_halo=-1.0,
                halo_margin=0.0,
                need_halo=False,
                both_sides=False,
            )
            bay_half = min(straight_half - blend_w - 0.3, 0.5 * actual_w + 1.8)
            x_far = hx + 6.0
            x_b0, x_b1 = bay_half, bay_half + blend_w

            env_stations = [
                (-x_far, sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)),
                (-x_b1,  sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)),
            ]
            for k in range(1, 8):
                t = k / 8.0
                ss = 0.5 - 0.5 * math.cos(math.pi * t)
                env_stations.append((-x_b1 + t * blend_w, sample_outer_yz_profile(hy, height, ch, ss, 0.0, curve_recess)))
            env_stations.append((-x_b0, sample_outer_yz_profile(hy, height, ch, 1.0, 0.0, curve_recess)))
            env_stations.append((+x_b0, sample_outer_yz_profile(hy, height, ch, 1.0, 0.0, curve_recess)))
            for k in range(1, 8):
                t = k / 8.0
                ss = 0.5 + 0.5 * math.cos(math.pi * t)
                env_stations.append((x_b0 + t * blend_w, sample_outer_yz_profile(hy, height, ch, ss, 0.0, curve_recess)))
            env_stations.append((+x_b1,  sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)))
            env_stations.append((+x_far, sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)))

            bay_f = make_yz_loft_along_x("BayF", env_stations)
            rot180 = mathutils.Matrix.Rotation(math.radians(180.0), 4, "Z")
            bay_b = clone_obj(bay_f, "BayB")
            bay_b.data.transform(rot180)
            apply_bool(body_ob, bay_f, "INTERSECT")
            apply_bool(body_ob, bay_b, "INTERSECT")

            sh_out = make_yz_loft_along_x(
                "ShOut",
                [
                    (-bay_half - 1.5, sample_outer_yz_profile(hy, height, ch, 1.0, -text_depth, curve_recess)),
                    (+bay_half + 1.5, sample_outer_yz_profile(hy, height, ch, 1.0, -text_depth, curve_recess)),
                ],
            )
            sh_in = make_yz_loft_along_x(
                "ShIn",
                [
                    (-bay_half - 2.0, sample_outer_yz_profile(hy, height, ch, 1.0, +0.25, curve_recess)),
                    (+bay_half + 2.0, sample_outer_yz_profile(hy, height, ch, 1.0, +0.25, curve_recess)),
                ],
            )
            apply_bool(sh_out, sh_in, "DIFFERENCE")
            apply_bool(let_ob, sh_out, "INTERSECT")

            let_b = clone_obj(let_ob, "LetB")
            let_b.data.transform(rot180)
            apply_bool(let_ob, let_b, "UNION")

            # Subtract exact 0.25mm letter seat from body_ob so zero volumes overlap!
            let_seat = clone_obj(let_ob, "LetSeat")
            apply_bool(body_ob, let_seat, "DIFFERENCE")

        else:  # v4
            halo_pocket, let_ob, _ = make_word_and_bridged_halo_fast(
                word_txt,
                font_obj,
                max_span_x,
                target_h,
                0.5 * height,
                y_in_let=-hy + recess_depth,
                y_out_let=-hy - 4.0,
                y_in_halo=-hy + recess_depth,
                y_out_halo=-hy - 4.0,
                halo_margin=halo_margin,
                need_halo=True,
                both_sides=True,
            )
            apply_bool(body_ob, halo_pocket, "DIFFERENCE")
            apply_bool(let_ob, tpl_base, "INTERSECT", keep_tool=True)

        nb, nl = export_bambu_2color_3mf(body_ob, let_ob, asm_name, out_3mf)
        kb = out_3mf.stat().st_size / 1024.0
        delete_obj(body_ob)
        delete_obj(let_ob)
        print(f"[{ver}-3MF {idx:02d}/{len(items):02d}] {out_3mf.name:40s} | body={nb:5,d} text={nl:5,d} tris | {kb:5.1f} KB")

    dt = time.time() - t_start
    print(f"\n[{ver} 3MF COMPLETE] Generated {len(items)} 2-color .3mf files in {dt:.1f}s")


if __name__ == "__main__":
    if "--blender-cfg" in sys.argv:
        idx = sys.argv.index("--blender-cfg")
        run_inside_blender(sys.argv[idx + 1])
    else:
        sys.exit(run_outside_blender())
