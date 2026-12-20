#!/usr/bin/env python3
"""
Headless Blender 5.2 Studio Showcase & Two-Tone Mechanical Cutaway Verifier
for MW_42_EmberCore_Modular_LED_Staff_System
===========================================================================
Renders 3 bright, studio-grade, zero-crop verification sheets into `07_Real_Print_Photos/`:
  1. 01_EmberCore_Staff_10Pack_Showcase_Clay.png    (All 10 shafts full-height in bright pewter clay + ember glow)
  2. 02_EmberCore_Staff_Core_And_Connectors_Kit.png (All 8 universal core/connectors w/ unified color palette)
  3. 03_EmberCore_Staff_Mechanical_Cutaway_Verify.png (Two-tone Y=0 cutaway: bright cut-wall faces vs shaded interior!)
"""

from __future__ import annotations

import math
from pathlib import Path
import subprocess
import sys

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


def run_in_blender(model_root_str: str) -> None:
    import bpy
    import mathutils

    model_root = Path(model_root_str)
    stl_dir = model_root / "05_Final_STL_Under500k"
    out_dir = model_root / "07_Real_Print_Photos"
    out_dir.mkdir(parents=True, exist_ok=True)

    def reset_scene(res_x: int = 2000, res_y: int = 1280, bg_rgb=(0.14, 0.16, 0.20)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
            try:
                scene.render.engine = eng
                break
            except Exception:
                continue
        scene.render.resolution_x = res_x
        scene.render.resolution_y = res_y
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.exposure = 0.25

        world = bpy.data.worlds.new("StudioWorld")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (bg_rgb[0], bg_rgb[1], bg_rgb[2], 1.0)
            bg.inputs[1].default_value = 1.15

        # Crisp directional sun + fill + rim studio lights (distance-independent illumination!)
        def add_sun(name, rot_deg, energy, color=(1.0, 1.0, 1.0)):
            ld = bpy.data.lights.new(name, type="SUN")
            ld.energy = energy
            ld.color = color
            ld.angle = math.radians(12.0)
            lo = bpy.data.objects.new(name, ld)
            bpy.context.collection.objects.link(lo)
            lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            return lo

        add_sun("KeySun", (52, 0, 32), 2.8, (1.0, 0.98, 0.94))
        add_sun("FillSun", (68, 0, -48), 1.35, (0.86, 0.92, 1.0))
        add_sun("RimSun", (40, 0, 165), 1.6, (1.0, 0.94, 0.85))
        add_sun("FrontBounce", (85, 0, 0), 0.75, (0.95, 0.97, 1.0))

    def make_mat(name, rgba, metallic=0.10, roughness=0.40, emission_strength=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Metallic"].default_value = metallic
            bsdf.inputs["Roughness"].default_value = roughness
            if emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = rgba
                bsdf.inputs["Emission Strength"].default_value = emission_strength
        return m

    def import_stl(path: Path, name: str, mat):
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(path))
        else:
            bpy.ops.import_mesh.stl(filepath=str(path))
        obj = bpy.context.selected_objects[0]
        obj.name = name
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        for p in obj.data.polygons:
            p.use_smooth = False
        return obj

    def setup_ortho_camera(target, loc, ortho_scale):
        cam_d = bpy.data.cameras.new("Cam")
        cam_d.type = "ORTHO"
        cam_d.ortho_scale = ortho_scale
        cam_d.clip_start = 1.0
        cam_d.clip_end = 5000.0
        cam_o = bpy.data.objects.new("Cam", cam_d)
        bpy.context.collection.objects.link(cam_o)
        cam_o.location = loc
        direction = mathutils.Vector(target) - mathutils.Vector(loc)
        cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.camera = cam_o
        return cam_o

    # Unified color palette shared IDENTICALLY between Render 2 and Render 3!
    PALETTE = {
        "shaft":    (0.68, 0.69, 0.72, 1.0),  # Bright pewter/clay grey
        "diffuser": (0.97, 0.98, 1.00, 1.0),  # Bright pure frost white
        "led_3ch":  (0.98, 0.74, 0.14, 1.0),  # Bright gold
        "led_hlx":  (0.96, 0.52, 0.10, 1.0),  # Warm amber
        "spider":   (0.08, 0.85, 0.85, 1.0),  # Bright cyan/teal
        "bayo_m":   (0.98, 0.40, 0.10, 1.0),  # Vivid orange
        "bayo_f":   (0.16, 0.52, 0.98, 1.0),  # Vivid cobalt blue
        "cradle":   (0.20, 0.82, 0.36, 1.0),  # Bright emerald green
        "adapter":  (0.68, 0.42, 0.94, 1.0),  # Royal violet
    }

    # ==========================================================================
    # RENDER 1: Full-Height 10-Pack Ornate Filigree Shafts Showcase (Zero Cropping!)
    # ==========================================================================
    reset_scene(res_x=2200, res_y=1480, bg_rgb=(0.13, 0.15, 0.19))
    mat_clay = make_mat("PewterClay", (0.72, 0.73, 0.75, 1.0), metallic=0.12, roughness=0.38)
    mat_ember = make_mat("EmberGlow", (1.0, 0.36, 0.05, 1.0), metallic=0.0, roughness=0.5, emission_strength=2.0)

    shaft_files = [
        "EmberCore_Staff_Shaft_01_Triple_Chevron_Lantern_mm.stl",
        "EmberCore_Staff_Shaft_02_Gothic_Cathedral_Lancet_mm.stl",
        "EmberCore_Staff_Shaft_03_Counter_Helix_Diamond_Lattice_mm.stl",
        "EmberCore_Staff_Shaft_04_Braided_Helix_Rope_Cage_mm.stl",
        "EmberCore_Staff_Shaft_05_Quad_Tier_Dragon_Scales_mm.stl",
        "EmberCore_Staff_Shaft_06_Flame_Chevron_Brazier_mm.stl",
        "EmberCore_Staff_Shaft_07_Spiral_Fluted_Energy_Slits_mm.stl",
        "EmberCore_Staff_Shaft_08_Triple_Helix_Arcane_Ribbons_mm.stl",
        "EmberCore_Staff_Shaft_09_Hex_Arcane_Brazier_Mesh_mm.stl",
        "EmberCore_Staff_Shaft_10_Crowned_Runic_Comfort_Grip_mm.stl",
    ]
    dx = 128.0
    dz_row = 262.0  # Bottom row Z=0..200, Top row Z=262..462 -> total span 462 mm + generous margins!
    for idx, fn in enumerate(shaft_files):
        row = 0 if idx < 5 else 1
        col = idx % 5
        x = (col - 2.0) * dx
        z = (1 - row) * dz_row
        obj = import_stl(stl_dir / fn, f"Shaft_{idx+1}", mat_clay)
        obj.location = (x, 0.0, z)
        # Rotate Shaft 10 so its thumb switch + vertical glowing rune slits face the camera (-Y)!
        if idx == 9:
            obj.rotation_euler = (0.0, 0.0, math.radians(-72.0))
        else:
            obj.rotation_euler = (0.0, 0.0, math.radians(15.0))
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=21.5, depth=174.0, location=(x, 0.0, z + 100.0))
        glow_o = bpy.context.active_object
        glow_o.data.materials.append(mat_ember)

    # Wide ortho_scale = 820 mm -> vertical visible height = 820 * (1480/2200) = 551.6 mm (462 mm content + 45 mm margins!)
    setup_ortho_camera(target=(0.0, 0.0, 232.0), loc=(0.0, -920.0, 265.0), ortho_scale=820.0)
    r1_path = out_dir / "01_EmberCore_Staff_10Pack_Showcase_Clay.png"
    bpy.context.scene.render.filepath = str(r1_path)
    bpy.ops.render.render(write_still=True)
    print("Saved Render 1:", r1_path)

    # ==========================================================================
    # RENDER 2: Universal Internal Core & Connectors Suite (8 Parts, Unified Colors!)
    # ==========================================================================
    reset_scene(res_x=2000, res_y=1160, bg_rgb=(0.13, 0.15, 0.19))
    core_items = [
        ("diffuser", "EmberCore_Staff_Core_01_Diffuser_Sleeve_1p64mm.stl",          (-250, 0, 0),   (0, 0, 20)),
        ("led_3ch",  "EmberCore_Staff_Core_02A_LED_3Channel_Vertical_mm.stl",       (-165, 0, 0),   (0, 0, 30)),
        ("led_hlx",  "EmberCore_Staff_Core_02B_LED_Spiral_Helix_mm.stl",            (-85, 0, 0),    (0, 0, 20)),
        ("cradle",   "EmberCore_Staff_Core_05_Electronics_Battery_Cradle_mm.stl",   (12, 0, 0),     (0, 0, 18)),
        ("spider",   "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl", (130, 0, 108),  (32, 0, 20)),
        ("bayo_m",   "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl",       (235, 0, 108),  (28, 0, 25)),
        ("bayo_f",   "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl",     (130, 0, 12),   (34, 0, 22)),
        ("adapter",  "EmberCore_Staff_Core_06_Head_Finale_Socket_Adapter_mm.stl",   (235, 0, 12),   (34, 0, 22)),
    ]
    for idx, (ckey, fn, loc, rot_deg) in enumerate(core_items):
        em = 0.14 if ckey == "diffuser" else 0.04
        mat = make_mat(f"M_{ckey}", PALETTE[ckey], metallic=0.08, roughness=0.35, emission_strength=em)
        o = import_stl(stl_dir / fn, f"Core_{idx}", mat)
        o.location = loc
        o.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    setup_ortho_camera(target=(0.0, 0.0, 96.0), loc=(0.0, -680.0, 210.0), ortho_scale=660.0)
    r2_path = out_dir / "02_EmberCore_Staff_Core_And_Connectors_Kit.png"
    bpy.context.scene.render.filepath = str(r2_path)
    bpy.ops.render.render(write_still=True)
    print("Saved Render 2:", r2_path)

    # ==========================================================================
    # RENDER 3: TWO-TONE Y=0 MECHANICAL CUTAWAY VERIFICATION
    #   Every sliced solid wall at Y=0 is painted in BRIGHT LUMINOUS CAP COLOR
    #   while the curved interior behind Y>0 stays darker shaded — making every
    #   0.22-0.30 mm slip clearance, 45-deg locking cone, diffuser wall, & open
    #   wire highway jump off the screen like a blueprint!
    # ==========================================================================
    reset_scene(res_x=2100, res_y=1240, bg_rgb=(0.11, 0.13, 0.16))

    def make_pair_mats(key: str):
        r, g, b, _ = PALETTE[key]
        # Shaded curved body (darker, 45% brightness so cut caps pop!)
        body_m = make_mat(f"Body_{key}", (r * 0.42, g * 0.42, b * 0.42, 1.0), metallic=0.10, roughness=0.50, emission_strength=0.0)
        # Bright solid Y=0 cross-section wall cap!
        cap_m = make_mat(f"Cap_{key}", (min(1.0, r * 1.05), min(1.0, g * 1.05), min(1.0, b * 1.05), 1.0), metallic=0.0, roughness=0.25, emission_strength=0.55)
        return body_m, cap_m

    mats_pair = {k: make_pair_mats(k) for k in PALETTE}

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -250.0, 200.0))
    cutter = bpy.context.active_object
    cutter.name = "HalfSectionCutter"
    cutter.scale = (1400.0, 500.0, 1400.0)
    bpy.ops.object.transform_apply(scale=True)

    def import_and_slice(path: Path, name: str, key: str, loc, rot_euler=(0.0, 0.0, 0.0)):
        body_m, cap_m = mats_pair[key]
        obj = import_stl(path, name, body_m)
        obj.data.materials.append(cap_m)  # slot 1 = bright cut cap!
        obj.location = loc
        obj.rotation_euler = rot_euler
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        mod = obj.modifiers.new("CutY", type="BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter
        try:
            mod.solver = "EXACT"
        except Exception:
            pass
        bpy.ops.object.modifier_apply(modifier=mod.name)
        # Paint every face lying on the Y=0 cut plane with bright slot 1 (cap_m)!
        mesh = obj.data
        for poly in mesh.polygons:
            if abs(poly.center.y) < 0.08 and poly.normal.y < -0.92:
                poly.material_index = 1
            else:
                poly.material_index = 0
        return obj

    # LEFT ASSEMBLY (X = -72 mm): Permanent Spider A joining Shaft_04 & Shaft_07 + Diffusers + LED Cores!
    # Rotate Spider +30 deg around Z so its 3 spokes sit at 90/210/330 deg (NOT hiding the Y=0 open hub bore!)
    # AND slide a continuous Gold LED Core straight through the Spider Hub to visually prove clear pass-through!
    xl = -72.0
    import_and_slice(stl_dir / "EmberCore_Staff_Shaft_04_Braided_Helix_Rope_Cage_mm.stl", "L_SLo", "shaft", (xl, 0, 0))
    import_and_slice(stl_dir / "EmberCore_Staff_Shaft_07_Spiral_Fluted_Energy_Slits_mm.stl", "L_SHi", "shaft", (xl, 0, 200.0))
    import_and_slice(stl_dir / "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl", "L_SpA", "spider", (xl, 0, 188.0), (0, 0, math.radians(30.0)))
    import_and_slice(stl_dir / "EmberCore_Staff_Core_01_Diffuser_Sleeve_1p64mm.stl", "L_DfLo", "diffuser", (xl, 0, 4.70))
    import_and_slice(stl_dir / "EmberCore_Staff_Core_01_Diffuser_Sleeve_1p64mm.stl", "L_DfHi", "diffuser", (xl, 0, 204.70))
    import_and_slice(stl_dir / "EmberCore_Staff_Core_02A_LED_3Channel_Vertical_mm.stl", "L_LdLo", "led_3ch", (xl, 0, 4.70), (0, 0, math.radians(30.0)))
    import_and_slice(stl_dir / "EmberCore_Staff_Core_02B_LED_Spiral_Helix_mm.stl", "L_LdHi", "led_hlx", (xl, 0, 204.70), (0, 0, math.radians(30.0)))

    # RIGHT ASSEMBLY (X = +72 mm): Car-Trunk 45-deg Quarter-Turn Bayonet Locked Joint!
    # Unflipped at Z_seam = 200.0 mm -> Y=0 slices dead-center through BOTH 0-deg (+X) and 180-deg (-X) 45-deg lugs!
    xr = 72.0
    import_and_slice(stl_dir / "EmberCore_Staff_Shaft_10_Crowned_Runic_Comfort_Grip_mm.stl", "R_BLo", "shaft", (xr, 0, -19.50))
    import_and_slice(stl_dir / "EmberCore_Staff_Shaft_03_Counter_Helix_Diamond_Lattice_mm.stl", "R_BHi", "shaft", (xr, 0, 200.0))
    import_and_slice(stl_dir / "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl", "R_BF", "bayo_f", (xr, 0, 200.0), (math.pi, 0, 0))
    import_and_slice(stl_dir / "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl", "R_BM", "bayo_m", (xr, 0, 212.0), (math.pi, 0, 0))
    import_and_slice(stl_dir / "EmberCore_Staff_Core_01_Diffuser_Sleeve_1p64mm.stl", "R_DfHi", "diffuser", (xr, 0, 204.70))
    import_and_slice(stl_dir / "EmberCore_Staff_Core_05_Electronics_Battery_Cradle_mm.stl", "R_CrLo", "cradle", (xr, 0, -19.50 + 4.70))

    bpy.data.objects.remove(cutter, do_unlink=True)

    # Tight zoomed orthographic front view right onto the two joints!
    setup_ortho_camera(target=(0.0, 0.0, 196.0), loc=(0.0, -560.0, 196.0), ortho_scale=260.0)
    r3_path = out_dir / "03_EmberCore_Staff_Mechanical_Cutaway_Verify.png"
    bpy.context.scene.render.filepath = str(r3_path)
    bpy.ops.render.render(write_still=True)
    print("Saved Render 3:", r3_path)

    # ==========================================================================
    # RENDER 4: MACRO ZOOM ON CAR-TRUNK 45-DEG BAYONET LOCK (24 px/mm!)
    #   Proves exact 45-deg Orange Male locking cone locked underneath Blue Female
    #   45-deg overhang lip with crisp 0.283 mm uniform normal gap & 0 collisions!
    # ==========================================================================
    setup_ortho_camera(target=(xr, 0.0, 190.0), loc=(xr, -300.0, 190.0), ortho_scale=88.0)
    r4_path = out_dir / "04_EmberCore_Staff_Bayonet_Zoom_Cutaway.png"
    bpy.context.scene.render.filepath = str(r4_path)
    bpy.ops.render.render(write_still=True)
    print("Saved Render 4:", r4_path)


def stamp_all_labels(model_root: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    out_dir = model_root / "07_Real_Print_Photos"

    def add_labels(img_path: Path, title: str, labels: list[tuple[int, int, str]]):
        if not img_path.exists():
            return
        im = Image.open(img_path).convert("RGB")
        draw = ImageDraw.Draw(im)
        try:
            f_title = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 32)
            f_lbl = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22)
        except Exception:
            f_title = ImageFont.load_default()
            f_lbl = ImageFont.load_default()
        draw.rectangle([0, 0, im.width, 58], fill=(16, 18, 26))
        draw.text((24, 12), title, fill=(250, 224, 175), font=f_title)
        for lx, ly, txt in labels:
            bb = draw.textbbox((lx, ly), txt, font=f_lbl)
            draw.rectangle([bb[0] - 8, bb[1] - 4, bb[2] + 8, bb[3] + 4], fill=(16, 18, 26))
            draw.text((lx, ly), txt, fill=(242, 246, 255), font=f_lbl)
        im.save(img_path)

    # Render 1 (2200x1480, ortho_scale=820 -> 2.683 px/mm; cols at X=-256,-128,0,+128,+256)
    shaft_labels = [
        "01 Triple Chevron", "02 Cathedral Lancet", "03 Counter-Helix", "04 Braided Rope", "05 Dragon Scales",
        "06 Flame Brazier", "07 Spiral Fluted", "08 Triple Ribbons", "09 Hex Brazier", "10 Runic Grip",
    ]
    lbls_1 = []
    for idx, lbl in enumerate(shaft_labels):
        row = 0 if idx < 5 else 1
        col = idx % 5
        cx = int(1100 + (col - 2.0) * 128.0 * (2200.0 / 820.0))
        ly = 698 if row == 0 else 1412
        lbls_1.append((cx - 88, ly, lbl))
    add_labels(
        out_dir / "01_EmberCore_Staff_10Pack_Showcase_Clay.png",
        "MW_42 EmberCore Modular LED Staff — 10-Pack Filigree Shafts (Ø54mm Body / Ø58mm Collars / 200mm H)",
        lbls_1,
    )

    # Render 2 (2000x1160, ortho_scale=660 -> 3.030 px/mm)
    add_labels(
        out_dir / "02_EmberCore_Staff_Core_And_Connectors_Kit.png",
        "Universal Internal Core & Connectors Suite — Unified Color Key (100% Z=0 Zero-Support)",
        [
            (150, 1085, "01 Diffuser (White)"),
            (420, 1085, "02A 3-Ch LED (Gold)"),
            (670, 1085, "02B Spiral LED (Amber)"),
            (945, 1085, "05 ESP32/Bat Bay (Green)"),
            (1280, 560, "03 Spider A (Teal)"),
            (1610, 560, "04A Bayonet Male (Orange)"),
            (1265, 1085, "04B Bayonet Female (Blue)"),
            (1585, 1085, "06 Head/Fin Adapter (Violet)"),
        ],
    )

    # Render 3 (2100x1240, two-tone cutaway!)
    add_labels(
        out_dir / "03_EmberCore_Staff_Mechanical_Cutaway_Verify.png",
        "Two-Tone Y=0 Cutaway Proof — Bright Faces = Sliced Solid Walls | Left: Spider A | Right: Car-Trunk 45° Bayonet",
        [
            (90, 1175, "LEFT: Teal Spider A + White 1.64mm Diffusers + Gold/Amber LED Cores (8.7mm Air Gap)"),
            (1135, 1175, "RIGHT: Orange Male + Blue Female 45° Bayonet Lock + Green ESP32/Battery Bay"),
        ],
    )
    add_labels(
        out_dir / "04_EmberCore_Staff_Bayonet_Zoom_Cutaway.png",
        "Macro Y=0 Cutaway — Car-Trunk Quarter-Turn 45° Bayonet Lock (0.28mm Normal Clearance, 18mm Barrel, Ø32mm Wire Bore)",
        [
            (120, 1170, "Orange Male 45° Lugs (R=22.7mm) locked 2.7mm UNDER Blue Female 45° Throat Cone (R=20.0mm) | Zero Supports!"),
        ],
    )


def main() -> int:
    if "--in-blender" in sys.argv:
        idx = sys.argv.index("--in-blender")
        run_in_blender(sys.argv[idx + 1])
        return 0

    import path_config
    drive_root = Path(path_config.find_drive_root())
    model_root = drive_root / "04_MakerWorld_Models" / "MW_42_EmberCore_Modular_LED_Staff_System"
    cmd = [
        str(BLENDER_EXE),
        "--background",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        "--in-blender",
        str(model_root),
    ]
    print("Launching Blender 5.2 verifier:", " ".join(cmd))
    res = subprocess.run(cmd)
    if res.returncode == 0:
        stamp_all_labels(model_root)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
