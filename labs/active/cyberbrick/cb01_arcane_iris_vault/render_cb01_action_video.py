#!/usr/bin/env python3
"""
CB_01 — EmberCore Arcane Iris Vault: Photorealistic 3D Action Video Renderer (RTX 3090 OPTIX)
=============================================================================================
Renders a seamless 10-second looping 3D animation (240 frames @ 24 fps, 1280x960) showing the
EXACT real V2 CAD kinematics in motion:
  - 0.0s -> 1.5s (F001-036): Sealed Obsidian vault pulsing Dormant Arcane Sapphire Blue,
                             all 6 silk-gold iris petals locked tight.
  - 1.5s -> 3.8s (F037-091): 1-tap reveal! All 6 gold petals smoothly spiral wide open (0 -> 56.2 deg)
                             driven by the internal gear collar & pinion while the 7 rune windows
                             ignite smoothly from Arcane Sapphire Blue -> Molten Ember Orange!
  - 3.8s -> 5.8s (F092-139): The self-locking gold lead screw spins 6 full turns (0 -> 2160 deg)
                             raising the glowing pedestal & faceted Arcane Crystal +30.0 mm proud!
  - 5.8s -> 7.0s (F140-168): Dramatic showcase pause & smooth orbital hero pan around the open relic!
  - 7.0s -> 8.6s (F169-206): Glowing crystal smoothly lowers -30.0 mm back inside the vault.
  - 8.6s -> 10.0s (F207-240): All 6 gold iris petals spiral smoothly sealed shut & cool back to Blue!

Outputs:
  - `07_CAD_Renders_And_Diagrams/CB01_Action_Hero_Loop.mp4` (H.264 1280x960, universal playback)
  - `07_CAD_Renders_And_Diagrams/CB01_Action_Hero_Loop.gif` (480p smooth looping GIF preview)
  - `07_CAD_Renders_And_Diagrams/CB01_Action_ContactSheet_4Keyframes.jpg` (4-frame storyboard preview)
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _run_inside_blender() -> None:
    import bpy
    from mathutils import Vector

    from cosplaydad.config import find_drive_root

    drive = find_drive_root()
    proj = drive / "12_CyberBrick_Projects" / "CB_01_EmberCore_Arcane_Iris_Vault"
    asm_dir = proj / "02_CAD_And_Exports" / "_Assembled_Pose_For_Renders"
    frames_dir = proj / "07_CAD_Renders_And_Diagrams" / "_Action_Frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

    # Reset & configure RTX 3090 OPTIX GPU
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025

    gpu_ok = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == dev_type]
                if devs:
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    sc.cycles.device = "GPU"
                    if dev_type == "OPTIX":
                        sc.cycles.denoiser = "OPTIX"
                    gpu_ok = True
                    print(f"[ACTION VIDEO] Cycles GPU locked: {dev_type} ({[d.name for d in devs]})")
                    break
            except Exception:
                continue
    except Exception as ex:
        print(f"[ACTION VIDEO WARN] GPU setup error: {ex}")
    if not gpu_ok:
        sc.cycles.device = "CPU"
        print("[ACTION VIDEO WARN] Falling back to CPU!")

    sc.render.resolution_x = 1280
    sc.render.resolution_y = 960
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    sc.view_settings.exposure = 0.25

    # World + dramatic dark slate tabletop studio
    world = bpy.data.worlds.new("ActionWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.015, 0.019, 0.028, 1.0)
    bg.inputs["Strength"].default_value = 0.55

    def add_area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    # Crisp studio 3-point + top rim lights calibrated for front (+Y) hero shots
    add_area("KeyLight", (280, 340, 370), (0, 0, 95), energy=1_550_000, size=240, color=(1.0, 0.96, 0.92))
    add_area("FillLight", (-340, 220, 250), (0, 0, 90), energy=680_000, size=280, color=(0.74, 0.86, 1.0))
    add_area("RimLight", (-150, -340, 310), (0, 0, 105), energy=1_150_000, size=180, color=(1.0, 0.78, 0.56))
    add_area("TopAccent", (60, 120, 440), (0, 0, 155), energy=540_000, size=160, color=(1.0, 0.95, 0.88))

    # Reflective obsidian tabletop floor
    bpy.ops.mesh.primitive_plane_add(size=2200, location=(0, 0, -0.2))
    fl = bpy.context.active_object
    mat_fl = bpy.data.materials.new("StudioSlate")
    mat_fl.use_nodes = True
    bsdf_fl = mat_fl.node_tree.nodes["Principled BSDF"]
    bsdf_fl.inputs["Base Color"].default_value = (0.020, 0.024, 0.034, 1.0)
    bsdf_fl.inputs["Roughness"].default_value = 0.24
    fl.data.materials.append(mat_fl)

    def make_mat(name, color, metallic=0.0, roughness=0.40, emission=None, emission_strength=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission is not None:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        return m, bsdf

    mat_obs, _ = make_mat("ObsidianPLA", (0.075, 0.082, 0.105), metallic=0.14, roughness=0.38)
    mat_slate, _ = make_mat("SlatePLA", (0.14, 0.16, 0.21), metallic=0.18, roughness=0.36)
    mat_gold, _ = make_mat("SilkGoldPLA", (0.86, 0.62, 0.18), metallic=0.90, roughness=0.22)
    mat_glow, bsdf_glow = make_mat("EmberGlowPETG", (0.04, 0.36, 1.0), metallic=0.0, roughness=0.24, emission=(0.04, 0.36, 1.0), emission_strength=3.0)
    mat_crys, bsdf_crys = make_mat("EmberCrystal", (1.0, 0.44, 0.08), metallic=0.0, roughness=0.14, emission=(1.0, 0.22, 0.015), emission_strength=3.0)

    def import_stl(path: Path, mat, name: str):
        bpy.ops.wm.stl_import(filepath=str(path))
        obj = bpy.context.active_object
        obj.name = name
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        bpy.ops.object.shade_flat()
        return obj

    # Stationary armored shell + diffuser + sled + crown
    import_stl(asm_dir / "asm_01_base.stl", mat_obs, "VaultBase")
    import_stl(asm_dir / "asm_02_sled.stl", mat_slate, "CoreSled")
    import_stl(asm_dir / "asm_03_diffuser.stl", mat_glow, "RuneDiffuser")
    import_stl(asm_dir / "asm_07_crown.stl", mat_obs, "ArmoredCrown")

    # Rotating Gold Gear Collar (rotates 0 -> -40 deg around Z)
    collar = import_stl(asm_dir / "asm_04_collar.stl", mat_gold, "GearCollar")
    # Rotating Gold Lead Screw (rotates 0 -> +2160 deg around Z)
    screw = import_stl(asm_dir / "asm_08_drive_nut.stl", mat_gold, "LeadScrew")

    # Rising Elevator Assembly (translates Z = 0 -> +30.0 mm)
    elev_parent = bpy.data.objects.new("ElevatorGroup", None)
    sc.collection.objects.link(elev_parent)
    for fn, mat, nm in [
        ("asm_09_pedestal_retracted.stl", mat_slate, "Pedestal"),
        ("asm_09b_lens_retracted.stl", mat_glow, "PedestalLens"),
        ("asm_10_crystal_retracted.stl", mat_crys, "ArcaneCrystal"),
    ]:
        o = import_stl(asm_dir / fn, mat, nm)
        o.parent = elev_parent

    # 6 Individual Iris Blades — each parented to its exact real pivot Empty at R_PIVOT=33.80, Z=207.5 (V3)!
    R_PIVOT = 33.80
    Z_BLADE = 207.50
    blade_pivots = []
    blade_0_src = import_stl(asm_dir / "asm_06_blade_single_0.stl", mat_gold, "Blade0_Master")
    blade_mesh = blade_0_src.data
    bpy.data.objects.remove(blade_0_src, do_unlink=True)

    for k in range(6):
        ang = math.radians(k * 60.0)
        px, py = R_PIVOT * math.cos(ang), R_PIVOT * math.sin(ang)
        piv = bpy.data.objects.new(f"BladePivot_{k}", None)
        sc.collection.objects.link(piv)
        piv.location = (px, py, Z_BLADE)
        piv.rotation_euler = (0.0, 0.0, ang)

        b_obj = bpy.data.objects.new(f"IrisBlade_{k}", blade_mesh)
        sc.collection.objects.link(b_obj)
        b_obj.parent = piv
        b_obj.location = (-R_PIVOT, 0.0, -Z_BLADE)
        blade_pivots.append((piv, ang))

    # Dynamic interior RGB LED glow lights (sync color with diffuser, chalice & crystal!)
    def add_point(name, loc, energy, color, radius=22.0):
        ld = bpy.data.lights.new(name, type="POINT")
        ld.energy = energy
        ld.color = color
        ld.shadow_soft_size = radius
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        return lo, ld

    _, l_rune = add_point("RuneGlowLight", (0, 0, 112), 68_000, (0.06, 0.44, 1.0), 28.0)
    lo_crys, l_crys = add_point("CrystalGlowLight", (0, 0, 188), 30_000, (0.06, 0.44, 1.0), 20.0)

    # Camera setup
    cam_d = bpy.data.cameras.new("ActionCam")
    cam_d.lens = 50.0
    cam_d.clip_start = 1.0
    cam_d.clip_end = 5000.0
    cam_o = bpy.data.objects.new("ActionCam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o

    # Render 240 frames (10.0 seconds @ 24 fps, seamless loop!)
    N_FRAMES = 240
    BLUE_RGB = (0.04, 0.36, 1.00)
    EMBER_RGB = (1.00, 0.22, 0.015)

    for f in range(N_FRAMES):
        t = f / float(N_FRAMES)  # 0.0 .. <1.0

        # 1. Iris opening fraction (0 = closed, 1 = full open)
        iris_open = smoothstep(0.12, 0.32, t) - smoothstep(0.84, 0.96, t)
        # 2. Proud-Pedestal Elevator lift fraction (0 = retracted inside, 1 = raised +66.0 mm PROUD above Crown!)
        lift_frac = smoothstep(0.32, 0.56, t) - smoothstep(0.70, 0.84, t)
        # 3. LED Color blend (0 = Dormant Sapphire Blue, 1 = Molten Ember Forge)
        ember_mix = smoothstep(0.14, 0.32, t) - smoothstep(0.86, 0.97, t)

        # Apply exact V3 kinematics (+66.0 mm stroke = 11.0 full turns = 3960 deg!)
        phi_deg = 56.20 * iris_open
        collar_deg = -40.00 * iris_open
        collar.rotation_euler = (0.0, 0.0, math.radians(collar_deg))
        for piv, base_ang in blade_pivots:
            piv.rotation_euler = (0.0, 0.0, base_ang - math.radians(phi_deg))

        dz = 66.00 * lift_frac
        elev_parent.location = (0.0, 0.0, dz)
        screw.rotation_euler = (0.0, 0.0, math.radians(-3960.0 * lift_frac))
        lo_crys.location = (0.0, 0.0, 188.0 + dz)

        # Smooth LED color shift + subtle alive breathing pulse
        pulse = 1.0 + 0.08 * math.sin(2.0 * math.pi * 4.0 * t)
        r = BLUE_RGB[0] * (1.0 - ember_mix) + EMBER_RGB[0] * ember_mix
        g = BLUE_RGB[1] * (1.0 - ember_mix) + EMBER_RGB[1] * ember_mix
        b = BLUE_RGB[2] * (1.0 - ember_mix) + EMBER_RGB[2] * ember_mix
        bsdf_glow.inputs["Base Color"].default_value = (r, g, b, 1.0)
        bsdf_glow.inputs["Emission Color"].default_value = (r, g, b, 1.0)
        bsdf_glow.inputs["Emission Strength"].default_value = (2.8 + 0.7 * ember_mix) * pulse
        bsdf_crys.inputs["Emission Color"].default_value = (r, g, b, 1.0)
        bsdf_crys.inputs["Emission Strength"].default_value = (2.2 + 1.3 * lift_frac) * pulse
        l_rune.color = (r, g, b)
        l_rune.energy = (58_000 + 22_000 * ember_mix) * pulse
        l_crys.color = (r, g, b)
        l_crys.energy = (20_000 + 85_000 * lift_frac) * pulse

        # Smooth front-arc hero camera pull-back so the ENTIRE 272mm towering reveal fills the frame dramatically!
        az_deg = 52.0 + 34.0 * math.sin(2.0 * math.pi * t)
        cam_r = 455.0 + 35.0 * lift_frac - 20.0 * iris_open
        cam_z = 355.0 + 55.0 * iris_open - 15.0 * lift_frac
        cam_loc = Vector((cam_r * math.cos(math.radians(az_deg)), cam_r * math.sin(math.radians(az_deg)), cam_z))
        cam_tgt = Vector((0.0, 0.0, 118.0 + 28.0 * lift_frac))
        cam_o.location = cam_loc
        cam_o.rotation_euler = (cam_tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()

        sc.render.filepath = str(frames_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        if (f + 1) % 30 == 0 or f == 0:
            print(f"  [FRAME {f + 1:3d}/{N_FRAMES}] iris={iris_open:.2f}, lift={dz:4.1f}mm, ember={ember_mix:.2f}")

    print("[BLENDER ACTION FRAMES COMPLETE]")


def encode_video_and_contact_sheet() -> None:
    from PIL import Image, ImageDraw, ImageFont
    from cosplaydad.config import find_drive_root

    drive = find_drive_root()
    proj = drive / "12_CyberBrick_Projects" / "CB_01_EmberCore_Arcane_Iris_Vault"
    out_dir = proj / "07_CAD_Renders_And_Diagrams"
    frames_dir = out_dir / "_Action_Frames"
    mp4_path = out_dir / "CB01_Action_Hero_Loop.mp4"
    gif_path = out_dir / "CB01_Action_Hero_Loop.gif"

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        # High-quality universal H.264 MP4 (plays on Windows, Mac, iPhone, Instagram, MakerWorld!)
        subprocess.run(
            [
                ffmpeg, "-y",
                "-framerate", "24",
                "-i", str(frames_dir / "frame_%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "slow",
                "-movflags", "+faststart",
                str(mp4_path),
            ],
            check=True,
        )
        print(f"[MP4 SAVED] {mp4_path} ({mp4_path.stat().st_size // 1024} KB)")

        # Smooth 480p looping GIF preview (palettegen + paletteuse for zero banding!)
        pal_png = frames_dir / "_palette.png"
        subprocess.run(
            [ffmpeg, "-y", "-framerate", "24", "-i", str(frames_dir / "frame_%04d.png"), "-vf", "fps=16,scale=640:-1:flags=lanczos,palettegen", str(pal_png)],
            check=True,
        )
        subprocess.run(
            [ffmpeg, "-y", "-framerate", "24", "-i", str(frames_dir / "frame_%04d.png"), "-i", str(pal_png), "-lavfi", "fps=16,scale=640:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer", str(gif_path)],
            check=True,
        )
        print(f"[GIF SAVED] {gif_path} ({gif_path.stat().st_size // 1024} KB)")
    else:
        print("[WARN] ffmpeg not found on PATH — skipping MP4 encode.")

    # Build a crisp 4-Keyframe Action Storyboard (2400x1800) so Kevin can also see the motion right in chat!
    kf_specs = [
        ("frame_0005.png", "1. SEALED • DORMANT ARCANE BLUE (0.2s)", (38, 212, 240)),
        ("frame_0055.png", "2. 6 GOLD IRIS PETALS SPIRALING OPEN (2.3s)", (245, 200, 82)),
        ("frame_0105.png", "3. GLOW CHALICE & CRYSTAL RISING +66 mm (4.4s)", (255, 114, 38)),
        ("frame_0150.png", "4. PROUD REVEAL • +51 mm ABOVE CROWN (6.2s)", (255, 150, 48)),
    ]
    sheet = Image.new("RGB", (2400, 1800), (14, 18, 26))
    d = ImageDraw.Draw(sheet)
    font_p = Path(r"C:\Windows\Fonts\bahnschrift.ttf")
    f_h = ImageFont.truetype(str(font_p), 52)
    f_l = ImageFont.truetype(str(font_p), 30)
    d.rectangle((0, 0, 2400, 120), fill=(20, 26, 38))
    d.line((0, 120, 2400, 120), fill=(255, 114, 38), width=5)
    d.text((60, 32), "CB_01 EMBERCORE ARCANE IRIS VAULT — REAL 3D KINEMATIC ACTION SEQUENCE", fill=(250, 252, 255), font=f_h)

    positions = [(40, 150), (1220, 150), (40, 975), (1220, 975)]
    for (fn, lbl, col), (px, py) in zip(kf_specs, positions):
        im = Image.open(frames_dir / fn).convert("RGB").resize((1140, 785), Image.Resampling.LANCZOS)
        sheet.paste(im, (px, py))
        d.rectangle((px, py, px + 1140, py + 785), outline=col, width=4)
        d.rounded_rectangle((px + 20, py + 18, px + 760, py + 72), radius=14, fill=(14, 18, 26), outline=col, width=3)
        d.text((px + 38, py + 28), lbl, fill=col, font=f_l)

    sheet_path = out_dir / "CB01_Action_ContactSheet_4Keyframes.jpg"
    sheet.save(sheet_path, quality=95)
    print(f"[STORYBOARD SAVED] {sheet_path}")

    # Clean up raw frame PNGs after encoding
    shutil.rmtree(frames_dir, ignore_errors=True)


def main() -> None:
    if "--inside-blender" in sys.argv:
        _run_inside_blender()
        return

    from cosplaydad.config import find_blender_exe

    blender = find_blender_exe()
    cmd = [str(blender), "-b", "--factory-startup", "--python", str(Path(__file__).resolve()), "--", "--inside-blender"]
    print(f"[LAUNCH] {' '.join(cmd)}")
    subprocess.run(cmd, check=True)
    encode_video_and_contact_sheet()


if __name__ == "__main__":
    main()
