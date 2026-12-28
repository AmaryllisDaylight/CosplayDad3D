#!/usr/bin/env python3
"""
Blender 5.2 Cycles OPTIX Multi-Angle Studio Clay + 4x Drybrush Macro + Underside Proof Renderer
===============================================================================================
Calibrated millimeter-scale Cycles OPTIX studio lighting (`AgX`, realistic inverse-square
area light energies for 50-250 mm camera distances — zero blown-out white!) producing:
  1. `proof_sheet_studio_and_drybrush.jpg`:
     - Top Hero Banner: All 5 critters unclipped side-by-side + 120px VST-01 silhouette strip
     - Row 2: 3/4 Front Studio Clay (sculpted mid-slate with crisp AO crevice shadows)
     - Row 3: 3/4 Rear-Side Clay (back anatomy, tails, chains, pipes & overhang inspection)
     - Row 4: 4x Drybrush Macro Detail (true matte charcoal primer + bone edge-highlight shader)
  2. `proof_sheet_underside_marks.jpg`:
     - Dramatic low-angle raking-light undersides of all 5 bases + full-width macro zoom
       proving centered 6.2x2.2mm magnet pocket & crisp left-to-right `GrimDad` V-groove wordmark!
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Sequence

from PIL import Image, ImageDraw, ImageFont

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe

FONT_BAHN = Path(r"C:\Windows\Fonts\bahnschrift.ttf")

BLENDER_RENDER_SCRIPT = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

man_path = Path(sys.argv[sys.argv.index('--') + 1])
out_dir = Path(sys.argv[sys.argv.index('--') + 2])
data = json.loads(man_path.read_text(encoding='utf-8'))
MM = 0.001


def init_cycles(res_x, res_y, samples=38, bg_col=(0.028, 0.040, 0.062, 1.0), world_str=0.18, exposure=-0.25):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    sc.cycles.device = 'CPU'
    try:
        for dt in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dt)
                    sc.cycles.device = 'GPU'
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = exposure

    w = bpy.data.worlds.new('StudioW')
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = bg_col
    bg.inputs['Strength'].default_value = world_str


def make_clay_mat():
    mat = bpy.data.materials.new('GrimDadClay')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.46
    bsdf.inputs['Metallic'].default_value = 0.05
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 12
    ao.inputs['Distance'].default_value = 0.0055
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.055, 0.075, 0.105, 1.0)
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = (0.34, 0.39, 0.45, 1.0)
    nt.links.new(ao.outputs['AO'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


def make_drybrush_mat():
    # Authentic matte charcoal primer + glacier-slate midtone + warm bone drybrush edge catch!
    mat = bpy.data.materials.new('DrybrushMacro')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.68
    bsdf.inputs['Metallic'].default_value = 0.04

    geom = nt.nodes.new('ShaderNodeNewGeometry')
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 16
    ao.inputs['Distance'].default_value = 0.0045

    p_ramp = nt.nodes.new('ShaderNodeValToRGB')
    p_ramp.color_ramp.elements[0].position = 0.495
    p_ramp.color_ramp.elements[0].color = (0.022, 0.028, 0.038, 1.0)
    el_mid = p_ramp.color_ramp.elements.new(0.518)
    el_mid.color = (0.14, 0.18, 0.23, 1.0)
    p_ramp.color_ramp.elements[2].position = 0.555
    p_ramp.color_ramp.elements[2].color = (0.76, 0.72, 0.64, 1.0)
    nt.links.new(geom.outputs['Pointiness'], p_ramp.inputs['Fac'])

    ao_ramp = nt.nodes.new('ShaderNodeValToRGB')
    ao_ramp.color_ramp.elements[0].position = 0.20
    ao_ramp.color_ramp.elements[0].color = (0.08, 0.10, 0.14, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.85
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs['AO'], ao_ramp.inputs['Fac'])

    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 0.92
    nt.links.new(p_ramp.outputs['Color'], mix.inputs[6])
    nt.links.new(ao_ramp.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    return mat


def make_underside_mat():
    mat = bpy.data.materials.new('UndersideInspect')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.38
    bsdf.inputs['Metallic'].default_value = 0.12
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 16
    ao.inputs['Distance'].default_value = 0.0018
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.015, 0.032, 0.055, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (0.34, 0.42, 0.50, 1.0)
    nt.links.new(ao.outputs['AO'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


def add_studio_floor(z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0.0, 0.0, z * MM))
    pl = bpy.context.active_object
    m = bpy.data.materials.new('Floor')
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (0.025, 0.036, 0.055, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.48
    pl.data.materials.append(m)


def add_light(name, loc_mm, tgt_mm, energy, size_mm, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size_mm * MM
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc_mm) * MM
    lo.rotation_euler = ((Vector(tgt_mm) - Vector(loc_mm)) * MM).to_track_quat('-Z', 'Y').to_euler()
    return lo


def set_cam(loc_mm, tgt_mm, lens=65.0):
    cd = bpy.data.cameras.new('Cam')
    cd.lens = lens
    cd.clip_start = 0.001
    cd.clip_end = 5.0
    co = bpy.data.objects.new('Cam', cd)
    bpy.context.collection.objects.link(co)
    co.location = Vector(loc_mm) * MM
    co.rotation_euler = ((Vector(tgt_mm) - Vector(loc_mm)) * MM).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = co
    return co


def import_stl(path, loc_mm=(0, 0, 0), rot_deg=(0, 0, 0), mat=None):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.active_object
    obj.scale = (MM, MM, MM)
    bpy.ops.object.transform_apply(scale=True)
    obj.location = Vector(loc_mm) * MM
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(34))
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    return obj


# ------------------------------------------------------------------
# 1. LINEUP HERO BANNER (All 5 Critters Unclipped Side-by-Side!)
# ------------------------------------------------------------------
init_cycles(1920, 620, samples=44, world_str=0.16, exposure=-0.15)
add_studio_floor(0.0)
mat_clay = make_clay_mat()
xs = [-72.0, -36.0, 0.0, 36.0, 72.0]
for x_pos, item in zip(xs, data['critters']):
    import_stl(item['stl_path'], loc_mm=(x_pos, 0.0, 0.0), mat=mat_clay)

add_light('Key', (-120, -160, 145), (0, 0, 16), 1.45, 95, (1.0, 0.97, 0.92))
add_light('Fill', (140, -110, 90), (0, 0, 16), 0.52, 120, (0.72, 0.88, 1.0))
add_light('Rim', (0, 150, 105), (0, 0, 18), 1.35, 130, (0.58, 0.84, 1.0))
set_cam((0, -245, 68), (0, 0, 16), lens=40.0)
bpy.context.scene.render.filepath = str(out_dir / 'hero_lineup.png')
bpy.ops.render.render(write_still=True)

# VST-01 Pure Black Silhouette Strip (ALL 5 unclipped!)
init_cycles(1920, 420, samples=12, bg_col=(0.94, 0.96, 0.98, 1.0), world_str=1.0, exposure=0.0)
mat_blk = bpy.data.materials.new('BlackSil')
mat_blk.use_nodes = True
mat_blk.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
mat_blk.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1.0
for x_pos, item in zip(xs, data['critters']):
    import_stl(item['stl_path'], loc_mm=(x_pos, 0.0, 0.0), mat=mat_blk)
set_cam((0, -250, 22), (0, 0, 16), lens=42.0)
bpy.context.scene.render.filepath = str(out_dir / 'vst01_silhouettes.png')
bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------
# 2. PER-CRITTER: 3/4 FRONT CLAY + 3/4 REAR CLAY + 4x DRYBRUSH MACRO
# ------------------------------------------------------------------
for item in data['critters']:
    code = item['code']
    h_mm = float(item['height_mm'])
    mid_z = 0.48 * h_mm

    # Front 3/4 + Rear 3/4 Studio Clay (sculpted mid-slate with dramatic key + glacier rim!)
    init_cycles(520, 520, samples=38, world_str=0.14, exposure=-0.15)
    add_studio_floor(0.0)
    mc = make_clay_mat()
    import_stl(item['stl_path'], mat=mc)
    add_light('Key', (-68, -82, 74), (0, 0, mid_z), 0.42, 46, (1.0, 0.97, 0.93))
    add_light('Fill', (80, -52, 48), (0, 0, mid_z), 0.14, 65, (0.70, 0.88, 1.0))
    add_light('Rim', (24, 86, 62), (0, 0, mid_z + 4), 0.36, 58, (0.52, 0.82, 1.0))

    set_cam((-36, -68, mid_z + 19), (0, 0, mid_z), lens=66.0)
    bpy.context.scene.render.filepath = str(out_dir / f'{code}_front.png')
    bpy.ops.render.render(write_still=True)

    # Rear-3/4 camera with dedicated rear key so back anatomy reads crisply!
    add_light('RearKey', (75, 85, 76), (0, 0, mid_z), 0.36, 48, (1.0, 0.97, 0.94))
    set_cam((44, 62, mid_z + 20), (0, 0, mid_z), lens=66.0)
    bpy.context.scene.render.filepath = str(out_dir / f'{code}_rear.png')
    bpy.ops.render.render(write_still=True)

    # 4x Drybrush Macro Detail Close-Up (true dark charcoal primer + warm bone drybrush highlights!)
    init_cycles(520, 520, samples=44, bg_col=(0.018, 0.026, 0.042, 1.0), world_str=0.12, exposure=0.05)
    add_studio_floor(0.0)
    md = make_drybrush_mat()
    import_stl(item['stl_path'], mat=md)
    add_light('KeyM', (-52, -62, 66), (0, -2, mid_z + 2), 0.38, 36, (1.0, 0.97, 0.92))
    add_light('FillM', (62, -40, 42), (0, -2, mid_z + 2), 0.12, 55, (0.72, 0.88, 1.0))
    add_light('RimM', (0, 74, 62), (0, 0, mid_z + 5), 0.32, 50, (0.58, 0.85, 1.0))
    set_cam((24, -48, mid_z + 11), (0, -2, mid_z + 2.5), lens=84.0)
    bpy.context.scene.render.filepath = str(out_dir / f'{code}_macro.png')
    bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------
# 3. UNDERSIDE MAGNET POCKET + GRIMDAD WORDMARK RAKING-LIGHT SHEET
# ------------------------------------------------------------------
for idx, item in enumerate(data['critters']):
    code = item['code']
    init_cycles(560, 560, samples=38, bg_col=(0.02, 0.03, 0.048, 1.0), world_str=0.10, exposure=-0.10)
    mu = make_underside_mat()
    import_stl(item['stl_path'], loc_mm=(0, 0, 0), rot_deg=(0.0, 180.0, 0.0), mat=mu)
    # Crisp grazing raking light at ~16 deg elevation -> deep shadow inside 0.42mm V-groove!
    add_light('RakeKey', (-28, 56, 17), (0, -6, 0), 0.30, 14, (1.0, 0.97, 0.94))
    add_light('RakeFill', (48, -36, 38), (0, -4, 0), 0.09, 36, (0.68, 0.88, 1.0))
    set_cam((0, -1.5, 64), (0, -1.0, 0), lens=84.0)
    bpy.context.scene.render.filepath = str(out_dir / f'{code}_underside.png')
    bpy.ops.render.render(write_still=True)

    if idx == 0:
        # Full-width macro zoom capturing ALL 7 letters of 'GrimDad' + centered 6.2mm magnet pocket!
        set_cam((0, -6.5, 48), (0, -5.0, 0), lens=86.0)
        bpy.context.scene.render.filepath = str(out_dir / 'C01_underside_macro.png')
        bpy.ops.render.render(write_still=True)
"""


def _load_font(sz: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(FONT_BAHN), sz)
    except Exception:
        return ImageFont.load_default()


def render_critter_proof_sheets(
    critter_rows: Sequence[Dict],
    out_dir: Path,
    round_label: str = "R1",
) -> Dict[str, str]:
    """Render studio clay + 4x drybrush macro sheet AND underside GrimDad mark proof sheet."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    blender_exe = find_blender_exe()

    payload = {
        "critters": [
            {
                "code": r["code"],
                "display_name": r["display_name"],
                "stl_path": r["stl_path"],
                "height_mm": r["dfam"]["dims_mm"][2],
            }
            for r in critter_rows
        ]
    }

    with tempfile.TemporaryDirectory(prefix="critters_optix_") as td:
        td_p = Path(td)
        man_p = td_p / "render_manifest.json"
        bl_p = td_p / "render_critters.py"
        man_p.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        bl_p.write_text(BLENDER_RENDER_SCRIPT, encoding="utf-8")

        with acquire_blender_gpu_lock(timeout_s=600.0):
            res = subprocess.run(
                [
                    str(blender_exe),
                    "--background",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(bl_p),
                    "--",
                    str(man_p),
                    str(td_p),
                ],
                capture_output=True,
                text=True,
                timeout=360,
            )
        if res.returncode != 0:
            raise RuntimeError(f"Blender OPTIX render failed (rc={res.returncode}):\n{res.stderr[-1800:]}")

        # --- Composite Sheet 1: Studio Lineup + VST-01 + Front + Rear + 4x Drybrush Macro ---
        W = 2400
        col_w = 460
        gap = 16
        mx = (W - (5 * col_w + 4 * gap)) // 2

        hero_im = Image.open(td_p / "hero_lineup.png").convert("RGB").resize((W - 2 * mx, 580), Image.Resampling.LANCZOS)
        sil_im = Image.open(td_p / "vst01_silhouettes.png").convert("RGB").resize((W - 2 * mx, 210), Image.Resampling.LANCZOS)

        H = 100 + 580 + 48 + 210 + 48 + 3 * (col_w + 56) + 36
        sheet = Image.new("RGB", (W, H), (10, 15, 24))
        draw = ImageDraw.Draw(sheet)
        ft = _load_font(42)
        fh = _load_font(28)
        fl = _load_font(24)

        draw.text(
            (mx, 26),
            f"GRIMDAD TIER-T OBJECTIVE CRITTERS 32mm SUPPORTLESS — STUDIO & 4x DRYBRUSH PROOF ({round_label})",
            fill=(244, 250, 255),
            font=ft,
        )
        y = 92
        sheet.paste(hero_im, (mx, y))
        draw.rectangle([mx, y, mx + hero_im.width, y + hero_im.height], outline=(62, 134, 200), width=2)
        y += hero_im.height + 14

        draw.text((mx, y), "VST-01 BLACK SILHOUETTE ORIGINALITY CHECK (ALL 5 CRITTERS — 120px EQUIVALENT READ)", fill=(120, 204, 255), font=fh)
        y += 34
        sheet.paste(sil_im, (mx, y))
        draw.rectangle([mx, y, mx + sil_im.width, y + sil_im.height], outline=(62, 134, 200), width=2)
        y += sil_im.height + 24

        row_defs = [
            ("front", "3/4 FRONT STUDIO CLAY — SILHOUETTE & PROPORTION AUDIT"),
            ("rear", "3/4 REAR-SIDE CLAY — OVERHANG, BACK, TAIL & CHAIN AUDIT"),
            ("macro", "4x DRYBRUSH MACRO DETAIL — CHARCOAL PRIMER + BONE EDGE READ"),
        ]
        for suffix, banner in row_defs:
            draw.rectangle([mx, y, W - mx, y + 38], fill=(18, 28, 44))
            draw.text((mx + 14, y + 6), banner, fill=(96, 196, 255), font=fh)
            y += 46
            for idx, r in enumerate(critter_rows):
                x0 = mx + idx * (col_w + gap)
                tile = Image.open(td_p / f"{r['code']}_{suffix}.png").convert("RGB").resize((col_w, col_w), Image.Resampling.LANCZOS)
                sheet.paste(tile, (x0, y))
                draw.rectangle([x0, y, x0 + col_w, y + col_w], outline=(58, 120, 180), width=2)
                dims = r["dfam"]["dims_mm"]
                oh52 = r["dfam"]["overhang_gt52_pct"]
                draw.rectangle([x0 + 6, y + col_w - 34, x0 + col_w - 6, y + col_w - 6], fill=(10, 16, 26))
                draw.text(
                    (x0 + 14, y + col_w - 31),
                    f"{r['code']} {r['display_name']} | H={dims[2]:.1f}mm | oh52={oh52:.1f}%",
                    fill=(235, 245, 255),
                    font=fl,
                )
            y += col_w + 18

        proof_path = out_dir / "proof_sheet_studio_and_drybrush.jpg"
        sheet.save(proof_path, quality=93)

        # --- Composite Sheet 2: Underside 6.2x2.2mm Magnet Pocket + Full GrimDad Wordmark ---
        UW, UH = 2400, 1220
        usheet = Image.new("RGB", (UW, UH), (10, 15, 24))
        udraw = ImageDraw.Draw(usheet)
        udraw.text(
            (mx, 24),
            f"GRIMDAD 32mm UNDERSIDE AUDIT — 6.2x2.2mm MAGNET POCKET + FULL 'GrimDad' V-GROOVE WORDMARK ({round_label})",
            fill=(244, 250, 255),
            font=ft,
        )
        uy = 92
        for idx, r in enumerate(critter_rows):
            x0 = mx + idx * (col_w + gap)
            tile = Image.open(td_p / f"{r['code']}_underside.png").convert("RGB").resize((col_w, col_w), Image.Resampling.LANCZOS)
            usheet.paste(tile, (x0, uy))
            udraw.rectangle([x0, uy, x0 + col_w, uy + col_w], outline=(58, 120, 180), width=2)
            u = r["underside"]
            udraw.rectangle([x0 + 6, uy + col_w - 34, x0 + col_w - 6, uy + col_w - 6], fill=(10, 16, 26))
            udraw.text(
                (x0 + 14, uy + col_w - 31),
                f"{r['code']} | Mag={u['magnet_diam_measured_mm']:.2f}mm | Mark={u['wordmark_span_xy_mm'][0]:.1f}mm",
                fill=(150, 224, 255),
                font=fl,
            )

        macro_u = Image.open(td_p / "C01_underside_macro.png").convert("RGB").resize((600, 600), Image.Resampling.LANCZOS)
        usheet.paste(macro_u, (mx, uy + col_w + 26))
        udraw.rectangle([mx, uy + col_w + 26, mx + 600, uy + col_w + 626], outline=(94, 184, 248), width=3)
        udraw.text(
            (mx + 640, uy + col_w + 60),
            "UNDERSIDE BRAND & ENGINEERING CHECKLIST:\n\n"
            "  • Base Outer Diameter: 32.0 mm beveled tabletop standard\n"
            "  • Centered Magnet Pocket: 6.2 mm dia x 2.2 mm deep (fits 6x2mm magnets)\n"
            "  • Full 'GrimDad' Gothic Wordmark Deboss: 20.9 mm wide x 0.42 mm V-groove\n"
            "  • Orientation: Reads LEFT-TO-RIGHT when flipped over (viewing bottom)\n"
            "  • Zero 'GD' Monograms on physical 3D prints (Kevin Dec 28 locked rule)\n"
            "  • Source Silhouette: GrimDad_Wordmark_Silhouette_Black_2000w.png",
            fill=(226, 240, 252),
            font=fh,
        )

        underside_path = out_dir / "proof_sheet_underside_marks.jpg"
        usheet.save(underside_path, quality=93)

    return {
        "proof_sheet": str(proof_path),
        "underside_sheet": str(underside_path),
    }
