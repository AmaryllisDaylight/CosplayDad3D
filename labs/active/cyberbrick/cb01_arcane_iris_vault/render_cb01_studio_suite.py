#!/usr/bin/env python3
"""
Headless Blender Cycles Studio Renderer for CB_01 EmberCore Arcane Iris Vault
=============================================================================
Renders photorealistic PBR Cycles images (using our RTX 3090 OPTIX/CUDA GPU) of:
  1. `CB01_Hero_Closed_Blue.png`           — Sealed vault glowing Dormant Arcane Blue
  2. `CB01_Hero_Open_Raised_Ember.png`     — Open 6-blade iris + raised glowing Ember Crystal
  3. `CB01_Exploded_Assembly_4x3.png`      — Full exploded multi-part view (all 10 parts!)
  4. `CB01_Cutaway_XRay_4x3.png`           — Semi-transparent X-Ray cutaway showing internal
                                             gear mesh, hollow threaded elevator, 1.64mm diffuser,
                                             and REAL Bambu CyberBrick hardware STLs inside!
  5. `CB01_Step1_CoreSled.png` .. `CB01_Step6_CrownReveal.png` — 6 clean LEGO-style
                                             step-by-step assembly panels for the Build Guide PDF!

Run via:
    python render_cb01_studio_suite.py
(automatically spawns headless Blender via `cosplaydad.config.find_blender_exe()`).
"""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


# =============================================================================
# Blender Worker Script (runs inside Blender's bundled Python)
# =============================================================================
def _run_inside_blender() -> None:
    import bpy
    from mathutils import Vector

    from cosplaydad.config import find_drive_root

    drive = find_drive_root()
    cb_root = drive / "12_CyberBrick_Projects"
    proj = cb_root / "CB_01_EmberCore_Arcane_Iris_Vault"
    asm_dir = proj / "02_CAD_And_Exports" / "_Assembled_Pose_For_Renders"
    stl_dir = proj / "02_CAD_And_Exports"
    hw_dir = cb_root / "00_Reference_CAD_And_Docs" / "Official_STEP_CADs"
    out_dir = proj / "07_CAD_Renders_And_Diagrams" / "Cycles_Raw"
    out_dir.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    # Enable GPU if available (OPTIX / CUDA), fall back cleanly to CPU
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "HIP"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = True
                    scene.cycles.device = "GPU"
                    print(f"[CYCLES] Using GPU backend: {dev_type}")
                    break
            except Exception:
                continue
    except Exception:
        scene.cycles.device = "CPU"

    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    scene.view_settings.exposure = 0.15

    def reset_scene(bg_color=(0.018, 0.022, 0.032, 1.0), floor=True):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.samples = 48
        sc.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for dev_type in ("OPTIX", "CUDA"):
                try:
                    prefs.compute_device_type = dev_type
                    prefs.get_devices()
                    if any(d.type == dev_type for d in prefs.devices):
                        for d in prefs.devices:
                            d.use = (d.type == dev_type)
                        sc.cycles.device = "GPU"
                        sc.cycles.denoiser = "OPTIX" if dev_type == "OPTIX" else "OPENIMAGEDENOISE"
                        break
                except Exception:
                    continue
        except Exception:
            sc.cycles.device = "CPU"
        sc.view_settings.view_transform = "AgX"
        try:
            sc.view_settings.look = "AgX - Punchy"
        except Exception:
            pass
        sc.view_settings.exposure = 0.25

        world = bpy.data.worlds.new("StudioWorld")
        sc.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = bg_color
        bg.inputs["Strength"].default_value = 0.55

        # Studio 3-point softbox rig (in mm scale -> Blender units = mm!)
        def add_area(name, loc, target, energy, size, color):
            ld = bpy.data.lights.new(name, type="AREA")
            ld.energy = energy
            ld.size = size
            ld.color = color
            lo = bpy.data.objects.new(name, ld)
            sc.collection.objects.link(lo)
            lo.location = loc
            direction = Vector(target) - Vector(loc)
            lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
            return lo

        # Dramatic studio 3-point softbox rig calibrated for TRUE FRONT (+Y) hero shots!
        add_area("KeyLight", (280, 340, 370), (0, 0, 90), energy=1_550_000, size=240, color=(1.0, 0.96, 0.92))
        add_area("FillLight", (-340, 220, 250), (0, 0, 85), energy=680_000, size=280, color=(0.74, 0.86, 1.0))
        add_area("RimLight", (-150, -340, 310), (0, 0, 105), energy=1_150_000, size=180, color=(1.0, 0.78, 0.56))
        add_area("TopAccent", (60, 120, 440), (0, 0, 155), energy=520_000, size=160, color=(1.0, 0.95, 0.88))

        if floor:
            bpy.ops.mesh.primitive_plane_add(size=1800, location=(0, 0, -0.2))
            pl = bpy.context.active_object
            pl.name = "StudioFloor"
            mat_f = bpy.data.materials.new("FloorMat")
            mat_f.use_nodes = True
            bsdf = mat_f.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = (0.022, 0.026, 0.036, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.28
            pl.data.materials.append(mat_f)
        return sc

    def make_mat(name, color, metallic=0.0, roughness=0.45, emission=None, emission_strength=0.0, alpha=1.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission is not None and emission_strength > 0:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        if alpha < 0.99:
            bsdf.inputs["Alpha"].default_value = alpha
            m.blend_method = "BLEND" if hasattr(m, "blend_method") else "HASHED"
        return m

    def import_stl(path: Path, mat, loc=(0, 0, 0), rot_deg=(0, 0, 0), name=None):
        bpy.ops.wm.stl_import(filepath=str(path))
        obj = bpy.context.active_object
        if name:
            obj.name = name
        obj.location = loc
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        # Smooth shading with sharp edges preserved via auto-angle or flat for crisp mechanical chamfers
        bpy.ops.object.shade_flat()
        return obj

    def add_point_light(loc, energy, color, radius=10.0):
        ld = bpy.data.lights.new("EmberGlow", type="POINT")
        ld.energy = energy
        ld.color = color
        ld.shadow_soft_size = radius
        lo = bpy.data.objects.new("EmberGlow", ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = loc
        return lo

    def render_cam(out_path: Path, loc, target, lens=52.0, res=(1600, 1200)):
        sc = bpy.context.scene
        cam_d = bpy.data.cameras.new("Cam")
        cam_d.lens = lens
        cam_d.clip_start = 1.0
        cam_d.clip_end = 5000.0
        cam_o = bpy.data.objects.new("Cam", cam_d)
        sc.collection.objects.link(cam_o)
        cam_o.location = loc
        direction = Vector(target) - Vector(loc)
        cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam_o
        sc.render.resolution_x = res[0]
        sc.render.resolution_y = res[1]
        sc.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam_o, do_unlink=True)
        print(f"  [RENDER] Saved {out_path.name} ({res[0]}x{res[1]})")

    def build_palette(glow_rgb=(1.0, 0.24, 0.015), glow_strength=3.2, base_alpha=1.0):
        return {
            "obsidian": make_mat("ObsidianPLA", (0.075, 0.082, 0.105), metallic=0.14, roughness=0.38, alpha=base_alpha),
            "slate": make_mat("SlatePLA", (0.14, 0.16, 0.21), metallic=0.18, roughness=0.36),
            "gold": make_mat("SilkGoldPLA", (0.86, 0.62, 0.18), metallic=0.90, roughness=0.22),
            "glow": make_mat("EmberGlowPETG", glow_rgb, metallic=0.0, roughness=0.24, emission=glow_rgb, emission_strength=glow_strength),
            "crystal": make_mat("EmberCrystal", (1.0, 0.44, 0.08), metallic=0.0, roughness=0.14, emission=glow_rgb, emission_strength=glow_strength * 0.92),
            "pcb_green": make_mat("PCBGreen", (0.05, 0.40, 0.20), metallic=0.1, roughness=0.35),
            "bat_blue": make_mat("BatBlue", (0.06, 0.36, 0.88), metallic=0.05, roughness=0.25),
            "servo_grey": make_mat("ServoGrey", (0.28, 0.30, 0.34), metallic=0.1, roughness=0.45),
        }

    # -------------------------------------------------------------------------
    # RENDER 1: TRUE FRONT (+Y) Hero Closed — Dormant Arcane Sapphire Blue + 6 Gold Blades!
    # -------------------------------------------------------------------------
    reset_scene()
    pal = build_palette(glow_rgb=(0.04, 0.36, 1.0), glow_strength=3.0)
    import_stl(asm_dir / "asm_01_base.stl", pal["obsidian"])
    import_stl(asm_dir / "asm_02_sled.stl", pal["slate"])
    import_stl(asm_dir / "asm_03_diffuser.stl", pal["glow"])
    import_stl(asm_dir / "asm_04_collar.stl", pal["gold"])
    import_stl(asm_dir / "asm_05_pinion.stl", pal["gold"])
    import_stl(asm_dir / "asm_06_blades_closed.stl", pal["gold"])
    import_stl(asm_dir / "asm_07_crown.stl", pal["obsidian"])
    import_stl(asm_dir / "asm_08_drive_nut.stl", pal["gold"])
    import_stl(asm_dir / "asm_09_pedestal_retracted.stl", pal["slate"])
    add_point_light((0, 0, 112), 68_000, (0.08, 0.48, 1.0), radius=26)
    render_cam(out_dir / "CB01_Hero_Closed_Blue.png", loc=(300, 360, 355), target=(0, 0, 118), lens=50, res=(1600, 1200))
    # High-angle macro showcasing the 6 interlocking silk-gold iris blades sealed shut!
    render_cam(out_dir / "CB01_Hero_TopMacro_IrisClosed.png", loc=(120, 150, 400), target=(0, 0, 195), lens=52, res=(1600, 1200))

    # -------------------------------------------------------------------------
    # RENDER 2: TRUE FRONT (+Y) Hero Open & Raised — Blazing Molten Ember Forge (+66 mm Proud Reveal!)
    # -------------------------------------------------------------------------
    reset_scene()
    pal = build_palette(glow_rgb=(1.0, 0.22, 0.015), glow_strength=3.2)
    import_stl(asm_dir / "asm_01_base.stl", pal["obsidian"])
    import_stl(asm_dir / "asm_02_sled.stl", pal["slate"])
    import_stl(asm_dir / "asm_03_diffuser.stl", pal["glow"])
    import_stl(asm_dir / "asm_04_collar.stl", pal["gold"])
    import_stl(asm_dir / "asm_05_pinion.stl", pal["gold"])
    import_stl(asm_dir / "asm_06_blades_open.stl", pal["gold"])
    import_stl(asm_dir / "asm_07_crown.stl", pal["obsidian"])
    import_stl(asm_dir / "asm_08_drive_nut.stl", pal["gold"])
    import_stl(asm_dir / "asm_09_pedestal_raised.stl", pal["slate"])
    import_stl(asm_dir / "asm_09b_lens_raised.stl", pal["glow"])
    import_stl(asm_dir / "asm_10_crystal_raised.stl", pal["crystal"])
    add_point_light((0, 0, 250), 95_000, (1.0, 0.36, 0.04), radius=20)
    add_point_light((0, 0, 112), 68_000, (1.0, 0.25, 0.02), radius=26)
    render_cam(out_dir / "CB01_Hero_Open_Raised_Ember.png", loc=(325, 390, 365), target=(0, 0, 144), lens=50, res=(1800, 1350))
    # Also render vertical 3:4 hero for Instagram
    render_cam(out_dir / "CB01_Hero_Open_Raised_Ember_3x4.png", loc=(335, 400, 365), target=(0, 0, 146), lens=48, res=(1440, 1920))
    # Rear 3/4 view with Quick-Swap Brain Tray pulled halfway out (showing clean enclosed faceplate!)
    for obj in bpy.context.scene.objects:
        if obj.name.startswith("asm_02_sled"):
            obj.location = (0, -44, 0)
    render_cam(out_dir / "CB01_Hero_Rear_QuickSwap.png", loc=(-300, -370, 260), target=(0, -24, 118), lens=48, res=(1600, 1200))

    # -------------------------------------------------------------------------
    # RENDER 3: Exploded Multi-Part View (Split 3-Piece Base + Sled Pulled Out!)
    # -------------------------------------------------------------------------
    reset_scene(bg_color=(0.024, 0.030, 0.044, 1.0))
    pal = build_palette(glow_rgb=(1.0, 0.28, 0.03), glow_strength=2.8)
    import_stl(asm_dir / "asm_01a_plinth.stl", pal["obsidian"], loc=(0, 0, 0))
    import_stl(asm_dir / "asm_02_sled.stl", pal["slate"], loc=(0, -95, 0))
    import_stl(asm_dir / "asm_01c_bridge.stl", pal["slate"], loc=(0, 0, 32))
    import_stl(asm_dir / "asm_08_drive_nut.stl", pal["gold"], loc=(0, 0, 58))
    import_stl(asm_dir / "asm_01b_upper.stl", pal["obsidian"], loc=(0, 0, 108))
    import_stl(asm_dir / "asm_03_diffuser.stl", pal["glow"], loc=(0, 0, 215))
    import_stl(asm_dir / "asm_09_pedestal_retracted.stl", pal["slate"], loc=(0, 0, 230))
    import_stl(asm_dir / "asm_09b_lens_retracted.stl", pal["glow"], loc=(0, 0, 262))
    import_stl(asm_dir / "asm_10_crystal_retracted.stl", pal["crystal"], loc=(0, 0, 305))
    import_stl(asm_dir / "asm_05_pinion.stl", pal["gold"], loc=(26, 0, 232))
    import_stl(asm_dir / "asm_04_collar.stl", pal["gold"], loc=(0, 0, 272))
    import_stl(asm_dir / "asm_06_blades_closed.stl", pal["gold"], loc=(0, 0, 322))
    import_stl(asm_dir / "asm_07_crown.stl", pal["obsidian"], loc=(0, 0, 368))
    render_cam(out_dir / "CB01_Exploded_Assembly_4x3.png", loc=(760, -860, 560), target=(0, -18, 315), lens=38, res=(1800, 1350))
    render_cam(out_dir / "CB01_Exploded_Assembly_3x4.png", loc=(790, -890, 560), target=(0, -15, 320), lens=36, res=(1440, 1920))

    # -------------------------------------------------------------------------
    # RENDER 4: Internal X-Ray Cutaway (Ghost Armor + Highlighted Gold Mechanics!)
    # -------------------------------------------------------------------------
    reset_scene(bg_color=(0.018, 0.024, 0.036, 1.0))
    pal = build_palette(glow_rgb=(1.0, 0.28, 0.03), glow_strength=3.0, base_alpha=0.22)
    import_stl(asm_dir / "asm_01_base.stl", pal["obsidian"])
    import_stl(asm_dir / "asm_07_crown.stl", pal["obsidian"])
    import_stl(asm_dir / "asm_02_sled.stl", pal["pcb_green"])
    import_stl(asm_dir / "asm_03_diffuser.stl", pal["glow"])
    import_stl(asm_dir / "asm_04_collar.stl", pal["gold"])
    import_stl(asm_dir / "asm_05_pinion.stl", pal["gold"])
    import_stl(asm_dir / "asm_06_blades_open.stl", pal["gold"])
    import_stl(asm_dir / "asm_08_drive_nut.stl", pal["gold"])
    import_stl(asm_dir / "asm_09_pedestal_raised.stl", pal["bat_blue"])
    import_stl(asm_dir / "asm_09b_lens_raised.stl", pal["glow"])
    import_stl(asm_dir / "asm_10_crystal_raised.stl", pal["crystal"])
    render_cam(out_dir / "CB01_Cutaway_XRay_4x3.png", loc=(365, -365, 305), target=(4, 0, 142), lens=48, res=(1800, 1350))

    # -------------------------------------------------------------------------
    # STEP-BY-STEP LEGO-STYLE ASSEMBLY PANELS (Bright Clean Studio Background!)
    # -------------------------------------------------------------------------
    light_bg = (0.91, 0.93, 0.96, 1.0)

    # Step 1: Quick-Swap Core Sled Closeup
    reset_scene(bg_color=light_bg, floor=False)
    pal = build_palette(glow_rgb=(1.0, 0.45, 0.1), glow_strength=3.0)
    import_stl(stl_dir / "02_QuickSwap_CyberBrick_Core_Sled.stl", pal["slate"])
    import_stl(stl_dir / "02B_Switch_Blanking_Plug.stl", pal["gold"], loc=(-58, -28, 0))
    render_cam(out_dir / "CB01_Step1_CoreSled.png", loc=(115, -130, 110), target=(-8, 0, 14), lens=52, res=(1200, 820))

    # Step 2: Open-Air PG002 Lift Servo + Gold Lead Screw on Drop-In Servo Bridge -> Lower Plinth
    reset_scene(bg_color=light_bg, floor=False)
    pal = build_palette(glow_rgb=(0.2, 0.65, 1.0), glow_strength=2.5)
    import_stl(asm_dir / "asm_01a_plinth.stl", pal["obsidian"], loc=(0, 0, 0))
    import_stl(asm_dir / "asm_01c_bridge.stl", pal["slate"], loc=(0, 0, 28))
    import_stl(asm_dir / "asm_08_drive_nut.stl", pal["gold"], loc=(0, 0, 56))
    render_cam(out_dir / "CB01_Step2_BaseAndDiffuser.png", loc=(225, -245, 245), target=(0, 0, 75), lens=48, res=(1200, 820))

    # Step 3: Lock Upper Armor Chamber + Drop Diffuser Ring + Rising Treasure Pedestal & Lens
    reset_scene(bg_color=light_bg, floor=False)
    pal = build_palette(glow_rgb=(1.0, 0.48, 0.12), glow_strength=3.2)
    import_stl(asm_dir / "asm_01a_plinth.stl", pal["obsidian"], loc=(0, 0, 0))
    import_stl(asm_dir / "asm_01b_upper.stl", pal["obsidian"], loc=(0, 0, 24))
    import_stl(asm_dir / "asm_03_diffuser.stl", pal["glow"], loc=(0, 0, 96))
    import_stl(asm_dir / "asm_09_pedestal_retracted.stl", pal["slate"], loc=(0, 0, 92))
    import_stl(asm_dir / "asm_09b_lens_retracted.stl", pal["glow"], loc=(0, 0, 122))
    import_stl(asm_dir / "asm_10_crystal_retracted.stl", pal["crystal"], loc=(0, 0, 146))
    render_cam(out_dir / "CB01_Step3_ElevatorStack.png", loc=(340, -360, 390), target=(0, 0, 185), lens=48, res=(1200, 820))

    # Step 4: Slide Quick-Swap Sled into Base Rear Arch
    reset_scene(bg_color=light_bg, floor=False)
    pal = build_palette(glow_rgb=(1.0, 0.45, 0.1), glow_strength=3.0)
    import_stl(asm_dir / "asm_01_base.stl", pal["obsidian"])
    import_stl(asm_dir / "asm_02_sled.stl", pal["gold"], loc=(0, -58, 0))
    render_cam(out_dir / "CB01_Step4_SlideSledRear.png", loc=(-245, -355, 165), target=(0, -35, 95), lens=48, res=(1200, 820))

    # Step 5: Gold Motorized Iris Collar + Pinion + 6 Iris Blades
    reset_scene(bg_color=light_bg, floor=False)
    pal = build_palette(glow_rgb=(1.0, 0.45, 0.1), glow_strength=3.0)
    import_stl(asm_dir / "asm_01_base.stl", pal["obsidian"])
    import_stl(asm_dir / "asm_04_collar.stl", pal["gold"], loc=(0, 0, 20))
    import_stl(asm_dir / "asm_05_pinion.stl", pal["gold"], loc=(0, 0, 20))
    import_stl(asm_dir / "asm_06_blades_closed.stl", pal["gold"], loc=(0, 0, 48))
    render_cam(out_dir / "CB01_Step5_IrisGearsBlades.png", loc=(255, -255, 400), target=(6, 0, 200), lens=48, res=(1200, 820))

    # Step 6: Crown Bezel Lock + Final Proud Reveal!
    reset_scene(bg_color=light_bg, floor=False)
    pal = build_palette(glow_rgb=(1.0, 0.30, 0.04), glow_strength=3.5)
    import_stl(asm_dir / "asm_01_base.stl", pal["obsidian"])
    import_stl(asm_dir / "asm_03_diffuser.stl", pal["glow"])
    import_stl(asm_dir / "asm_04_collar.stl", pal["gold"])
    import_stl(asm_dir / "asm_06_blades_open.stl", pal["gold"])
    import_stl(asm_dir / "asm_07_crown.stl", pal["obsidian"], loc=(0, 0, 32))
    import_stl(asm_dir / "asm_09_pedestal_raised.stl", pal["slate"])
    import_stl(asm_dir / "asm_09b_lens_raised.stl", pal["glow"])
    import_stl(asm_dir / "asm_10_crystal_raised.stl", pal["crystal"])
    render_cam(out_dir / "CB01_Step6_CrownReveal.png", loc=(310, -340, 360), target=(0, 0, 175), lens=48, res=(1200, 820))

    print("[CYCLES SUITE COMPLETE]")


def main() -> None:
    if "--inside-blender" in sys.argv:
        _run_inside_blender()
        return

    from cosplaydad.config import find_blender_exe

    blender = find_blender_exe()
    cmd = [str(blender), "-b", "--factory-startup", "--python", str(Path(__file__).resolve()), "--", "--inside-blender"]
    print(f"[LAUNCH] {' '.join(cmd)}")
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
