#!/usr/bin/env python3
"""
ObjectiveForge v2 Multi-Angle 2-Color Studio Proof Sheet Renderer (`render_proof_sheet.py`)
===========================================================================================
Renders a 6-tile high-contrast visual verification sheet in Blender 5.2 (under
`cosplaydad.cad.gpu_lock.acquire_blender_gpu_lock()`) into the sprint staging folder so
every mechanical joint, contrasting No-AMS inlay, and upright underside `GrimDad` gothic
wordmark deboss is visually verified via `read_file`.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFont

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_blender_exe

import build_objectiveforge_no_ams as builder

STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b3_objectiveforge_no_ams")


def render_hero_proof_sheet(staging_dir: Path = STAGING_DIR) -> Path:
    staging_dir = Path(staging_dir)
    ren_dir = staging_dir / "renders"
    ren_dir.mkdir(parents=True, exist_ok=True)
    out_jpg = ren_dir / "OBJECTIVEFORGE_v2_HERO_PROOF_SHEET.jpg"

    base_m, _ = builder.build_base_40mm_carrier()
    coupler_m = builder.build_twist_lock_coupler()
    _, med4_seated, _ = builder.build_snap_inlay_medallion(4)
    _, med6_seated, _ = builder.build_snap_inlay_medallion(6)
    riser1 = builder.build_riser_01_relic_shrine()
    riser4 = builder.build_riser_04_valve_cistern()
    fp_corner, _ = builder.build_footprint_corner_L_2in()
    fp_r1, _ = builder.build_footprint_rail_1in()
    fp_r2, _ = builder.build_footprint_rail_2in()
    fp_r4, _ = builder.build_footprint_rail_4in()
    fp_r6, _ = builder.build_footprint_rail_6in()

    with tempfile.TemporaryDirectory(prefix="objforge_proof_") as td:
        td_p = Path(td)
        # Export scene parts cleanly
        p_base = td_p / "base.stl"
        p_base_und = td_p / "base_underside.stl"
        p_med6 = td_p / "med6_seated.stl"
        p_med4_exp = td_p / "med4_exp.stl"
        p_coup_exp = td_p / "coup_exp.stl"
        p_r1_mnt = td_p / "r1_mounted.stl"
        p_r4_exp = td_p / "r4_exp.stl"
        p_fp_und = td_p / "fp_rail6_underside.stl"
        p_ring = staging_dir / "assemblies" / "control_ring_3in_assembled.stl"
        p_fp64 = staging_dir / "assemblies" / "footprint_6x4_assembled.stl"
        p_fp105 = staging_dir / "assemblies" / "footprint_10x5_assembled.stl"
        p_fp126 = staging_dir / "assemblies" / "footprint_12x6_assembled.stl"

        export_watertight_stl(base_m, p_base, ground_z=False, center_xy=False)
        export_watertight_stl(base_m.rotate([180.0, 0.0, 0.0]), p_base_und, ground_z=True, center_xy=True)
        export_watertight_stl(med6_seated, p_med6, ground_z=False, center_xy=False)
        export_watertight_stl(med4_seated.translate([0.0, 0.0, 10.5]), p_med4_exp, ground_z=False, center_xy=False)
        export_watertight_stl(coupler_m.translate([0.0, 0.0, 21.0]), p_coup_exp, ground_z=False, center_xy=False)
        export_watertight_stl(riser1.translate([0.0, 0.0, builder.BASE_H_MM]), p_r1_mnt, ground_z=False, center_xy=False)
        export_watertight_stl(riser4.translate([0.0, 0.0, 30.0]), p_r4_exp, ground_z=False, center_xy=False)
        export_watertight_stl(fp_r6.rotate([180.0, 0.0, 0.0]), p_fp_und, ground_z=True, center_xy=True)

        # Build 6-medallion lineup seated in 6 bases!
        med_lineup_bases = []
        med_lineup_inlays = []
        for idx in range(1, 7):
            _, ms, _ = builder.build_snap_inlay_medallion(idx)
            col = (idx - 1) % 3
            row = (idx - 1) // 3
            ox = (col - 1) * 45.0
            oy = (0.5 - row) * 45.0
            med_lineup_bases.append(base_m.translate([ox, oy, 0.0]))
            med_lineup_inlays.append(ms.translate([ox, oy, 0.0]))
        p_all_bases = td_p / "all_6_bases.stl"
        p_all_meds = td_p / "all_6_meds.stl"
        export_watertight_stl(builder.batch_union(med_lineup_bases), p_all_bases, keep_largest_island=False, ground_z=False, center_xy=False)
        export_watertight_stl(builder.batch_union(med_lineup_inlays), p_all_meds, keep_largest_island=False, ground_z=False, center_xy=False)

        scenes = [
            {
                "name": "t1_assembled",
                "title": "1. 2-COLOR NO-AMS OBJECTIVE (ASSEMBLED: BASE + MEDALLION VI + RISER)",
                "objs": [
                    {"stl": str(p_base), "color": [0.10, 0.12, 0.15], "rough": 0.36},
                    {"stl": str(p_med6), "color": [0.82, 0.66, 0.32], "rough": 0.28},
                    {"stl": str(p_r1_mnt), "color": [0.18, 0.22, 0.27], "rough": 0.34},
                ],
                "cam": [42.0, -56.0, 44.0],
                "tgt": [0.0, 0.0, 14.0],
                "lens": 55,
            },
            {
                "name": "t2_exploded",
                "title": "2. EXPLODED NO-AMS SNAP-INLAY STACK (0.18mm CLEARANCE + TWIST COUPLER)",
                "objs": [
                    {"stl": str(p_base), "color": [0.10, 0.12, 0.15], "rough": 0.36},
                    {"stl": str(p_med4_exp), "color": [0.82, 0.66, 0.32], "rough": 0.28},
                    {"stl": str(p_coup_exp), "color": [0.22, 0.62, 0.88], "rough": 0.32},
                    {"stl": str(p_r4_exp), "color": [0.18, 0.22, 0.27], "rough": 0.34},
                ],
                "cam": [54.0, -76.0, 50.0],
                "tgt": [0.0, 0.0, 26.0],
                "lens": 52,
            },
            {
                "name": "t3_underside_mark",
                "title": "3. UNDERSIDE MACRO: FULL 24mm GRIMDAD WORDMARK DEBOSS (0.44mm V-GROOVE)",
                "objs": [
                    {"stl": str(p_base_und), "color": [0.24, 0.30, 0.38], "rough": 0.32},
                ],
                "cam": [0.0, -24.0, 56.0],
                "tgt": [0.0, 6.0, 1.5],
                "lens": 68,
            },
            {
                "name": "t4_all_6_inlays",
                "title": "4. ALL 6 NO-AMS 2-COLOR OBJECTIVES (I-VI FLAT PLAYABLE DECKS, 0 AMS SWAPS)",
                "objs": [
                    {"stl": str(p_all_bases), "color": [0.10, 0.12, 0.15], "rough": 0.36},
                    {"stl": str(p_all_meds), "color": [0.84, 0.68, 0.32], "rough": 0.28},
                ],
                "cam": [0.0, -96.0, 158.0],
                "tgt": [0.0, 0.0, 1.5],
                "lens": 52,
            },
            {
                "name": "t5_control_ring",
                "title": "5. INTERLOCKING 3\" CONTROL RING (192.40mm OD x 1.60mm THIN, 0.0mm3 CLASH)",
                "objs": [
                    {"stl": str(p_ring), "color": [0.24, 0.42, 0.56], "rough": 0.34},
                    {"stl": str(p_base), "color": [0.10, 0.12, 0.15], "rough": 0.36},
                    {"stl": str(p_med6), "color": [0.84, 0.68, 0.32], "rough": 0.28},
                ],
                "cam": [0.0, -165.0, 215.0],
                "tgt": [0.0, 0.0, 1.0],
                "lens": 46,
            },
            {
                "name": "t6_footprints",
                "title": "6. FLAT-PACK TOURNAMENT FOOTPRINTS (6\"x4\", 10\"x5\", 12\"x6\" — ALL <=157mm)",
                "objs": [
                    {"stl": str(p_fp126), "color": [0.22, 0.28, 0.35], "rough": 0.38, "offset": [-152.4, -76.2, 0.0]},
                    {"stl": str(p_fp105), "color": [0.30, 0.44, 0.56], "rough": 0.36, "offset": [-127.0, 96.0, 0.0]},
                    {"stl": str(p_fp64),  "color": [0.76, 0.62, 0.32], "rough": 0.34, "offset": [-76.2, -198.0, 0.0]},
                ],
                "cam": [0.0, -395.0, 470.0],
                "tgt": [0.0, -25.0, 1.0],
                "lens": 42,
            },
        ]
        man_p = td_p / "scenes.json"
        man_p.write_text(json.dumps(scenes), encoding="utf-8")

        bl_code = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

man_p = Path(sys.argv[sys.argv.index('--') + 1])
out_dir = man_p.parent
scenes = json.loads(man_p.read_text(encoding='utf-8'))
MM = 0.001

for sc_cfg in scenes:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        for dt in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = dt; prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices: d.use = (d.type == dt)
                    sc.cycles.device = 'GPU'
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 36
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 960
    sc.render.resolution_y = 640
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = -0.15

    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.03, 0.04, 0.07, 1.0)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.25

    # Clean matte studio ground plane
    bpy.ops.mesh.primitive_plane_add(size=1.4, location=(0.0, 0.0, -0.0003))
    pl = bpy.context.active_object
    pm = bpy.data.materials.new('BG'); pm.use_nodes = True
    pm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.04, 0.05, 0.08, 1.0)
    pm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.78
    pl.data.materials.append(pm)

    tgt = Vector(sc_cfg['tgt']) * MM
    cam_v = Vector(sc_cfg['cam']) * MM
    dist = (cam_v - tgt).length

    # Physically-scaled inverse-square studio lighting so 50mm macros & 500mm wide shots expose identically!
    for nm, off, e_scale, col, sz in [
        ('Key',  Vector((-1.05, -0.55, 0.55)) * dist, 18.0, (1.0, 0.97, 0.92), dist * 0.65),
        ('Fill', Vector((0.95,  -0.35, 0.65)) * dist,  5.5, (0.72, 0.88, 1.0), dist * 0.90),
        ('Rim',  Vector((0.15,   1.05, 0.55)) * dist,  7.5, (0.55, 0.84, 1.0), dist * 0.70),
    ]:
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.energy = max(0.08, e_scale * (dist ** 2))
        ld.color = col
        ld.size = max(0.03, sz)
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = tgt + off
        lo.rotation_euler = (tgt - lo.location).to_track_quat('-Z', 'Y').to_euler()

    for idx, ocfg in enumerate(sc_cfg['objs']):
        bpy.ops.wm.stl_import(filepath=ocfg['stl'])
        obj = bpy.context.active_object
        obj.scale = (MM, MM, MM)
        bpy.ops.object.transform_apply(scale=True)
        if 'offset' in ocfg:
            ox, oy, oz = ocfg['offset']
            obj.location = Vector((ox * MM, oy * MM, oz * MM))
        bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
        mat = bpy.data.materials.new(f'M_{idx}')
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = (*ocfg['color'], 1.0)
        bsdf.inputs['Roughness'].default_value = ocfg['rough']
        bsdf.inputs['Metallic'].default_value = 0.12
        obj.data.materials.append(mat)

    cd = bpy.data.cameras.new('C')
    cd.lens = sc_cfg['lens']
    cd.clip_start = 0.002
    co = bpy.data.objects.new('C', cd)
    bpy.context.collection.objects.link(co)
    co.location = cam_v
    co.rotation_euler = (tgt - cam_v).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = co
    sc.render.filepath = str(out_dir / f"{sc_cfg['name']}.png")
    bpy.ops.render.render(write_still=True)
"""
        bl_py = td_p / "render_proof.py"
        bl_py.write_text(bl_code, encoding="utf-8")
        blender = Path(find_blender_exe())
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [str(blender), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(bl_py), "--", str(man_p)],
                capture_output=True, text=True, timeout=240,
            )
        if res.returncode != 0:
            raise RuntimeError(f"Blender proof render failed (rc={res.returncode}): {res.stderr[-1200:]}")

        # Compose 3x2 high-res proof sheet (2920 x 1460)
        W, H = 2920, 1460
        sheet = Image.new("RGB", (W, H), (10, 14, 22))
        draw = ImageDraw.Draw(sheet)
        try:
            ft = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 40)
            fl = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22)
        except Exception:
            ft = fl = ImageFont.load_default()
        draw.text((28, 18), "OBJECTIVEFORGE v2 — ZERO-WASTE NO-AMS SNAP-INLAY, 3\" RING & FLAT-PACK FOOTPRINTS | GRIMDAD", fill=(235, 244, 255), font=ft)

        for idx, sc_cfg in enumerate(scenes):
            col = idx % 3
            row = idx // 3
            x0 = 16 + col * 968
            y0 = 84 + row * 684
            im = Image.open(td_p / f"{sc_cfg['name']}.png").convert("RGB")
            sheet.paste(im, (x0, y0 + 36))
            draw.rectangle([x0, y0, x0 + 960, y0 + 36], fill=(16, 24, 38))
            draw.text((x0 + 10, y0 + 6), sc_cfg["title"], fill=(68, 212, 248), font=fl)

        sheet.save(out_jpg, quality=94)
    print(f"[render_proof_sheet] Saved 6-panel visual proof -> {out_jpg}")
    return out_jpg


if __name__ == "__main__":
    render_hero_proof_sheet()
