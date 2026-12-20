#!/usr/bin/env python3
"""
Blender 5.2 CUDA Cycles Visual QA, Hero, Exploded & Beginner Guide Renderer
for `MW_225_High_Rise_Invasion_Sniper_Mask` (`@CosplayDad3D`).

Modes:
  --qa-only    Fast 6-panel mannequin fit & proportion inspection sheet (~20s)
  --full       All high-res 2400x1800 studio heroes, exploded view, inner back & 4 beginner step diagrams
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

# Auto-detect Google Drive `!cosplaydad3d`
DRIVE_ROOT = Path(r"G:\My Drive\!cosplaydad3d")
for letter in "GHIJKLMNOPQRSTUVWXYZCDEF":
    cand = Path(f"{letter}:\\My Drive\\!cosplaydad3d")
    if cand.exists():
        DRIVE_ROOT = cand
        break

PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_225_High_Rise_Invasion_Sniper_Mask"
WORK_DIR = PROJ_DIR / "04_Blender_Working"
ANAT_DIR = WORK_DIR / "anatomical_renders_stl"
QA_DIR = WORK_DIR / "_qa_panels"
CONCEPT_DIR = PROJ_DIR / "02_Paint_And_Finish_Concepts"
GUIDE_DIR = PROJ_DIR / "08_Build_Guide"
STEPS_DIR = GUIDE_DIR / "steps"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
MANNEQUIN_PATH = Path(r"C:\P\CosplayDad3D\assets\mannequins\Adult_Cosplay_Head_Mannequin_mm.stl")
if not MANNEQUIN_PATH.exists():
    MANNEQUIN_PATH = DRIVE_ROOT / "00_Shared_Assets" / "Mannequins" / "Adult_Cosplay_Head_Mannequin_mm.stl"

MM = 0.001


def reset_cycles(samples: int = 48, res_x: int = 1600, res_y: int = 1200, bg_rgb=(0.015, 0.020, 0.030), exposure: float = -0.15):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception:
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = exposure

    world = bpy.data.worlds.new("StudioWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (*bg_rgb, 1.0)
        bg.inputs["Strength"].default_value = 0.25
    return sc


def make_mat(name: str, rgb, metallic: float = 0.0, roughness: float = 0.32, coat: float = 0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
    return mat


def make_studio_materials():
    return {
        "white_mask": make_mat("WhitePorcelainPLA", (0.86, 0.88, 0.91), metallic=0.0, roughness=0.28, coat=0.18),
        "black_tab": make_mat("MatteBlackPLA", (0.022, 0.025, 0.030), metallic=0.04, roughness=0.34, coat=0.08),
        "silver_rivet": make_mat("SilkSilverPLA", (0.84, 0.87, 0.92), metallic=0.95, roughness=0.14),
        "mesh_dark": make_mat("BlackMeshBack", (0.008, 0.009, 0.012), metallic=0.0, roughness=0.92),
        "mannequin": make_mat("HeadMannequin", (0.24, 0.27, 0.33), metallic=0.0, roughness=0.52),
        "cyan_accent": make_mat("CyanGuideHighlight", (0.08, 0.68, 0.84), metallic=0.05, roughness=0.32),
        "floor": make_mat("DarkStudioFloor", (0.022, 0.027, 0.038), metallic=0.0, roughness=0.45),
        "elastic": make_mat("BlackElasticBand", (0.02, 0.022, 0.026), metallic=0.0, roughness=0.80),
    }


def import_stl(path: Path, name: str, mat, loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0), smooth: bool = True):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (MM, MM, MM)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.location = Vector(loc) * MM
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    if smooth:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(32.0))
    if mat:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    return obj


def add_area_light(name: str, loc_mm, target_mm, energy: float, size_mm: float, rgb=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.size = size_mm * MM
    ld.color = rgb
    lo = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc_mm) * MM
    direction = (Vector(target_mm) - Vector(loc_mm)) * MM
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lo


def setup_studio_lights(target_mm=(0.0, 0.0, 68.0)):
    tx, ty, tz = target_mm
    # Calibrated for 0.001 m physical scale (~0.35 m lamp distance -> gentle studio exposure, zero white clipping!)
    add_area_light("KeyLight", (tx - 320, ty - 380, tz + 230), target_mm, energy=5.2, size_mm=280, rgb=(1.0, 0.99, 0.96))
    add_area_light("FillLight", (tx + 340, ty - 280, tz + 60), target_mm, energy=1.6, size_mm=340, rgb=(0.82, 0.91, 1.0))
    add_area_light("CyanRimL", (tx - 360, ty + 220, tz + 140), target_mm, energy=4.5, size_mm=220, rgb=(0.18, 0.85, 1.0))
    add_area_light("TopRim", (tx + 140, ty + 260, tz + 340), target_mm, energy=2.8, size_mm=260, rgb=(0.95, 0.98, 1.0))


def setup_camera(loc_mm, target_mm, lens: float = 65.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cd.clip_start = 0.005
    cd.clip_end = 10.0
    co = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(co)
    co.location = Vector(loc_mm) * MM
    direction = (Vector(target_mm) - Vector(loc_mm)) * MM
    co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co
    return co


def add_dark_eye_mouth_backing(name: str, offset_mm=(0.0, 0.0, 0.0), mat=None):
    """Adds a sleek recessed dark ellipsoid behind the mask opening so front studio renders show authentic black anime eyes & grin!"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=72.0 * MM, location=(Vector((0.0, 34.0, 66.0)) + Vector(offset_mm)) * MM)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (0.98, 0.85, 1.24)
    bpy.ops.object.shade_smooth()
    if mat:
        obj.data.materials.append(mat)
    return obj


def load_assembled_mask(edition: str, mats: dict, offset_mm=(0.0, 0.0, 0.0), rot_z_deg: float = 0.0, include_mesh_backing: bool = True, include_frames: bool = False):
    """Imports mask shell + all matching Black Tabs + Silver Rivets as a parented group."""
    parent = bpy.data.objects.new(f"Group_{edition}", None)
    bpy.context.collection.objects.link(parent)

    shell_file = "Mask_4Strap_Anat.stl" if edition == "4Strap" else "Mask_5Strap_Anat.stl"
    stations = ["UL", "UR", "LL", "LR"] if edition == "4Strap" else ["UL", "UR", "LL", "LR", "TOP"]

    objs = []
    objs.append(import_stl(ANAT_DIR / shell_file, f"{edition}_Shell", mats["white_mask"]))
    for st in stations:
        objs.append(import_stl(ANAT_DIR / f"Tab_{st}_Anat.stl", f"{edition}_Tab_{st}", mats["black_tab"]))
        objs.append(import_stl(ANAT_DIR / f"Rivet_{st}_Anat.stl", f"{edition}_Rivet_{st}", mats["silver_rivet"]))
    if include_frames:
        for fn in ("MeshFrame_EyeL_Anat.stl", "MeshFrame_EyeR_Anat.stl", "MeshFrame_Mouth_Anat.stl"):
            objs.append(import_stl(ANAT_DIR / fn, f"{edition}_{fn}", mats["black_tab"]))
    if include_mesh_backing:
        objs.append(add_dark_eye_mouth_backing(f"{edition}_DarkBacking", mat=mats["mesh_dark"]))

    for o in objs:
        o.parent = parent

    parent.location = Vector(offset_mm) * MM
    parent.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
    return parent, objs


def render_to(out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"  [RENDERED] {out_path.name}", flush=True)


def run_qa_6panel():
    """Renders 6 fast diagnostic angles and composites a 3x2 QA sheet for immediate visual review!"""
    QA_DIR.mkdir(parents=True, exist_ok=True)
    panels = []

    # Panel 1: Front 4-Strap (Clean Forehead!)
    reset_cycles(samples=36, res_x=900, res_y=900)
    mats = make_studio_materials()
    load_assembled_mask("4Strap", mats, include_mesh_backing=True)
    setup_studio_lights((0, 0, 68))
    setup_camera((0, -470, 72), (0, 0, 68), lens=72)
    p1 = QA_DIR / "p1_front_4strap.png"
    render_to(p1)
    panels.append(("1. FRONT — 4-STRAP (NO TOP STRAP)", p1))

    # Panel 2: Front 5-Strap (Canonical Top Forehead Strap!)
    reset_cycles(samples=36, res_x=900, res_y=900)
    mats = make_studio_materials()
    load_assembled_mask("5Strap", mats, include_mesh_backing=True)
    setup_studio_lights((0, 0, 68))
    setup_camera((0, -470, 72), (0, 0, 68), lens=72)
    p2 = QA_DIR / "p2_front_5strap.png"
    render_to(p2)
    panels.append(("2. FRONT — 5-STRAP (CANONICAL + TOP)", p2))

    # Panel 3: Inner Back (5-Strap showing all 5 hidden Footman bridges + @cosplaydad3d Chin Shield!)
    reset_cycles(samples=40, res_x=900, res_y=900)
    mats = make_studio_materials()
    load_assembled_mask("5Strap", mats, include_mesh_backing=False, include_frames=True)
    # Raking studio lights aimed at steep grazing angle into the concave interior so chin shield & bridges pop sharply!
    add_area_light("InKey", (-260, 320, 220), (0, -20, 48), energy=4.2, size_mm=180, rgb=(1.0, 0.99, 0.96))
    add_area_light("InRake", (280, 220, -120), (0, -20, 10), energy=3.4, size_mm=150, rgb=(0.55, 0.88, 1.0))
    setup_camera((0, 460, 56), (0, -20, 56), lens=66)
    p3 = QA_DIR / "p3_inner_back_5strap.png"
    render_to(p3)
    panels.append(("3. INNER BACK — BRIDGES, FRAMES & CHIN MARK", p3))

    # Panel 4: Seated 3/4 on Adult Head Mannequin (4-Strap — just like Sniper Mask Image 1!)
    reset_cycles(samples=36, res_x=900, res_y=900)
    mats = make_studio_materials()
    import_stl(MANNEQUIN_PATH, "Mannequin", mats["mannequin"])
    load_assembled_mask("4Strap", mats, include_mesh_backing=False)
    setup_studio_lights((0, 20, 72))
    setup_camera((-380, -340, 100), (0, 25, 68), lens=64)
    p4 = QA_DIR / "p4_mannequin_3q_4strap.png"
    render_to(p4)
    panels.append(("4. SEATED 3/4 ON MANNEQUIN (4-STRAP)", p4))

    # Panel 5: Seated Side Profile on Mannequin (Ear & Nose Clearance Proof!)
    reset_cycles(samples=36, res_x=900, res_y=900)
    mats = make_studio_materials()
    import_stl(MANNEQUIN_PATH, "Mannequin", mats["mannequin"])
    load_assembled_mask("5Strap", mats, include_mesh_backing=False)
    setup_studio_lights((0, 20, 72))
    setup_camera((-540, 30, 78), (0, 35, 72), lens=72)
    p5 = QA_DIR / "p5_mannequin_side_5strap.png"
    render_to(p5)
    panels.append(("5. SEATED SIDE PROFILE (5-STRAP, EAR-CLEAR)", p5))

    # Panel 6: Seated Top-Down on Mannequin (Wrap Curvature & Bridge Clearance Proof!)
    reset_cycles(samples=36, res_x=900, res_y=900)
    mats = make_studio_materials()
    import_stl(MANNEQUIN_PATH, "Mannequin", mats["mannequin"])
    load_assembled_mask("4Strap", mats, include_mesh_backing=False)
    setup_studio_lights((0, 20, 100))
    setup_camera((0, -15, 560), (0, 45, 72), lens=70)
    p6 = QA_DIR / "p6_mannequin_top_4strap.png"
    render_to(p6)
    panels.append(("6. SEATED TOP-DOWN (WRAP & CHEEK CLEARANCE)", p6))

    print("  [QA PANELS READY] Run host Python composite script.", flush=True)


def run_full_studio_renders():
    """High-resolution 2400x1800 studio hero, exploded, inner detail & 4 teen-friendly Build Guide step renders!"""
    CONCEPT_DIR.mkdir(parents=True, exist_ok=True)
    STEPS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. HERO: Both Editions Side-by-Side (4-Strap Left + 5-Strap Right) — 2400x1800 Dark Studio, Generous Margin!
    reset_cycles(samples=72, res_x=2400, res_y=1800, bg_rgb=(0.012, 0.016, 0.025), exposure=-0.10)
    mats = make_studio_materials()
    load_assembled_mask("4Strap", mats, offset_mm=(-112, 0, 0), rot_z_deg=-15.0, include_mesh_backing=True)
    load_assembled_mask("5Strap", mats, offset_mm=(+112, 0, 0), rot_z_deg=+15.0, include_mesh_backing=True)
    setup_studio_lights((0, 0, 68))
    add_area_light("CyanBackGlow", (0, 280, 85), (0, 0, 68), energy=5.2, size_mm=450, rgb=(0.14, 0.84, 0.96))
    setup_camera((0, -980, 92), (0, 0, 68), lens=56)
    render_to(CONCEPT_DIR / "MW225_Hero_BothEditions_4x3.png")

    # 2. EXPLODED ANATOMY VIEW (5-Strap Edition — Every Piece Clearly Visible Inside Central Frame!) — 2400x1800
    reset_cycles(samples=72, res_x=2400, res_y=1800, bg_rgb=(0.012, 0.016, 0.025), exposure=-0.10)
    mats = make_studio_materials()
    import_stl(ANAT_DIR / "Mask_5Strap_Anat.stl", "Expl_Shell", mats["white_mask"])
    tab_shifts = {
        "UL": (-38, -14, +12),
        "UR": (+38, -14, +12),
        "LL": (-38, -14, -12),
        "LR": (+38, -14, -12),
        "TOP": (0, -14, +34),
    }
    for st, (dx, dy, dz) in tab_shifts.items():
        import_stl(ANAT_DIR / f"Tab_{st}_Anat.stl", f"Expl_Tab_{st}", mats["black_tab"], loc=(dx, dy, dz))
        import_stl(ANAT_DIR / f"Rivet_{st}_Anat.stl", f"Expl_Rivet_{st}", mats["silver_rivet"], loc=(dx * 1.70, dy * 1.70, dz * 1.70))
    # Explode inner mesh retainer frames visibly out to the right-rear so they stand out cleanly!
    import_stl(ANAT_DIR / "MeshFrame_EyeL_Anat.stl", "Expl_Frame_EL", mats["black_tab"], loc=(+92, +115, +42))
    import_stl(ANAT_DIR / "MeshFrame_EyeR_Anat.stl", "Expl_Frame_ER", mats["black_tab"], loc=(+110, +115, +42))
    import_stl(ANAT_DIR / "MeshFrame_Mouth_Anat.stl", "Expl_Frame_MO", mats["black_tab"], loc=(+102, +120, +24))
    # Float flagship v2.0 `@CosplayDad3D` Side-Release Mask Buckles cleanly to lower-right (Male pulled out of 3-Way Crown Hub so click action is instantly obvious!)
    import_stl(ANAT_DIR / "Buckle_Female_3Way_Locked.stl", "Expl_Fem3", mats["black_tab"], loc=(+122, +35, +24), rot_deg=(76, 0, -24))
    import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "Expl_Male3", mats["cyan_accent"], loc=(+96, +20, +24), rot_deg=(76, 0, -24))
    import_stl(ANAT_DIR / "Buckle_Female_2Way_Locked.stl", "Expl_Fem2", mats["black_tab"], loc=(+125, +36, -42), rot_deg=(76, 0, -24))
    import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "Expl_Male2", mats["cyan_accent"], loc=(+125, +36, -42), rot_deg=(76, 0, -24))

    setup_studio_lights((25, 10, 68))
    add_area_light("ExplRim", (340, -180, 140), (60, 40, 60), energy=4.5, size_mm=280, rgb=(0.20, 0.85, 1.0))
    setup_camera((-490, -860, 200), (36, 22, 68), lens=54)
    render_to(CONCEPT_DIR / "MW225_Exploded_Anatomy_4x3.png")

    # 3. MANNEQUIN 3/4 HERO (Generous Head & Chin Breathing Room!) — 2400x1800
    reset_cycles(samples=64, res_x=2400, res_y=1800, bg_rgb=(0.012, 0.016, 0.025), exposure=-0.10)
    mats = make_studio_materials()
    import_stl(MANNEQUIN_PATH, "Mannequin", mats["mannequin"])
    load_assembled_mask("4Strap", mats, include_mesh_backing=False)
    setup_studio_lights((0, 20, 72))
    setup_camera((-510, -485, 112), (0, 26, 68), lens=56)
    render_to(CONCEPT_DIR / "MW225_Mannequin_3Q_4Strap_4x3.png")

    # 4. CLEAN INNER BACK CLOSEUP (Full Rim + All 5 Bridges + Chin Shield!) — 1800x1350
    reset_cycles(samples=64, res_x=1800, res_y=1350, bg_rgb=(0.014, 0.018, 0.028), exposure=-0.05)
    mats = make_studio_materials()
    load_assembled_mask("5Strap", mats, include_mesh_backing=False, include_frames=True)
    add_area_light("InKey", (-260, 320, 220), (0, -20, 48), energy=4.2, size_mm=180, rgb=(1.0, 0.99, 0.96))
    add_area_light("InRake", (280, 220, -120), (0, -20, 10), energy=3.4, size_mm=150, rgb=(0.55, 0.88, 1.0))
    setup_camera((0, 620, 66), (0, -20, 66), lens=56)
    render_to(CONCEPT_DIR / "MW225_InnerBack_Details_4x3.png")

    # --- 4 BEGINNER STEP DIAGRAMS FOR 15-YEAR-OLD BUILD GUIDE (1600x1000 clean light studio, FULL UN-CROPPED!) ---
    # Step 1: Popping Black Strap Tab + Silver Rivet into the White Mask Edge
    reset_cycles(samples=52, res_x=1600, res_y=1000, bg_rgb=(0.68, 0.72, 0.78), exposure=-0.15)
    mats = make_studio_materials()
    import_stl(ANAT_DIR / "Mask_4Strap_Anat.stl", "S1_Shell", mats["white_mask"])
    for st in ("UR", "LR"):
        import_stl(ANAT_DIR / f"Tab_{st}_Anat.stl", f"S1_Tab_{st}", mats["black_tab"])
        import_stl(ANAT_DIR / f"Rivet_{st}_Anat.stl", f"S1_Riv_{st}", mats["silver_rivet"])
    import_stl(ANAT_DIR / "Tab_UL_Anat.stl", "S1_Tab_UL", mats["black_tab"], loc=(-26, -12, +4))
    import_stl(ANAT_DIR / "Rivet_UL_Anat.stl", "S1_Riv_UL", mats["silver_rivet"], loc=(-52, -24, +8))
    import_stl(ANAT_DIR / "Tab_LL_Anat.stl", "S1_Tab_LL", mats["black_tab"], loc=(-26, -12, -4))
    import_stl(ANAT_DIR / "Rivet_LL_Anat.stl", "S1_Riv_LL", mats["silver_rivet"], loc=(-52, -24, -8))
    setup_studio_lights((-40, 0, 68))
    setup_camera((-445, -405, 108), (-34, 0, 64), lens=54)
    render_to(STEPS_DIR / "step_01_tabs_and_rivets.png")

    # Step 2: Stretching Black Mesh + Pressing the 3 Inner Retainer Frames
    reset_cycles(samples=52, res_x=1600, res_y=1000, bg_rgb=(0.68, 0.72, 0.78), exposure=-0.15)
    mats = make_studio_materials()
    import_stl(ANAT_DIR / "Mask_4Strap_Anat.stl", "S2_Shell", mats["white_mask"])
    import_stl(ANAT_DIR / "MeshFrame_EyeL_Anat.stl", "S2_EL", mats["black_tab"], loc=(-6, +34, +4))
    import_stl(ANAT_DIR / "MeshFrame_EyeR_Anat.stl", "S2_ER", mats["black_tab"], loc=(+6, +34, +4))
    import_stl(ANAT_DIR / "MeshFrame_Mouth_Anat.stl", "S2_MO", mats["black_tab"], loc=(0, +38, -4))
    add_area_light("S2Key", (-240, 380, 220), (0, 0, 64), energy=4.8, size_mm=260)
    add_area_light("S2Fill", (260, 320, 40), (0, 0, 64), energy=2.2, size_mm=280)
    setup_camera((-145, 625, 86), (0, 8, 66), lens=54)
    render_to(STEPS_DIR / "step_02_mesh_retainer_frames.png")

    # Step 3: Side-by-Side 4-Strap (Clean Forehead) vs 5-Strap (Top Strap Included!)
    reset_cycles(samples=52, res_x=1600, res_y=1000, bg_rgb=(0.68, 0.72, 0.78), exposure=-0.15)
    mats = make_studio_materials()
    load_assembled_mask("4Strap", mats, offset_mm=(-112, 0, 0), rot_z_deg=-10.0, include_mesh_backing=True)
    load_assembled_mask("5Strap", mats, offset_mm=(+112, 0, 0), rot_z_deg=+10.0, include_mesh_backing=True)
    setup_studio_lights((0, 0, 68))
    setup_camera((0, -875, 92), (0, 0, 68), lens=54)
    render_to(STEPS_DIR / "step_03_4strap_vs_5strap.png")

    # Step 4: Flagship v2.0 Click-Lock Side-Release Buckles (Left: Open Ready-to-Click 2-Way; Right: Locked 3-Way 5-Strap Crown Hub!)
    reset_cycles(samples=56, res_x=1600, res_y=1000, bg_rgb=(0.68, 0.72, 0.78), exposure=-0.15)
    mats = make_studio_materials()
    # Left pair: 2-Way Buckle half-open so cosplayer immediately sees 3-prong Fastex clicking into enclosed socket!
    import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "S4_M2", mats["cyan_accent"], loc=(-78, -4, 0))
    import_stl(ANAT_DIR / "Buckle_Female_2Way_Locked.stl", "S4_F2", mats["black_tab"], loc=(-46, -4, 0))
    # Right pair: 5-Strap 3-Way Crown Hub snapped LOCKED showing top forehead strap slot clear of pinch pads!
    import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "S4_M3", mats["cyan_accent"], loc=(+36, -4, 0))
    import_stl(ANAT_DIR / "Buckle_Female_3Way_Locked.stl", "S4_F3", mats["black_tab"], loc=(+36, -4, 0))
    add_area_light("S4Key", (-90, -160, 220), (2, 4, 3), energy=3.2, size_mm=240)
    add_area_light("S4Fill", (160, 140, 180), (2, 4, 3), energy=1.6, size_mm=240)
    setup_camera((2, -210, 285), (2, 4, 3), lens=50)
    render_to(STEPS_DIR / "step_04_wigsafe_hardware.png")

    # 5. FLAGSHIP BUCKLE MACRO CUTAWAY & LOCKED PROOF (2 renders for MakerWorld Gallery Slide!)
    reset_cycles(samples=64, res_x=1200, res_y=960, bg_rgb=(0.012, 0.016, 0.025), exposure=-0.10)
    mats = make_studio_materials()
    import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "BC_M", mats["cyan_accent"])
    import_stl(ANAT_DIR / "Buckle_Female_2Way_Cutaway.stl", "BC_FC", mats["black_tab"])
    add_area_light("BCKey", (-60, -70, 120), (15, 0, 3), energy=2.6, size_mm=140)
    add_area_light("BCFill", (95, 80, 90), (15, 0, 3), energy=1.4, size_mm=150, rgb=(0.82, 0.92, 1.0))
    setup_camera((15, -2, 134), (15, 0, 3), lens=56)
    render_to(CONCEPT_DIR / "MW225_Buckle_Cutaway_Top.png")

    reset_cycles(samples=64, res_x=1200, res_y=960, bg_rgb=(0.012, 0.016, 0.025), exposure=-0.10)
    mats = make_studio_materials()
    import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "B3_M", mats["cyan_accent"])
    import_stl(ANAT_DIR / "Buckle_Female_3Way_Locked.stl", "B3_F", mats["black_tab"])
    add_area_light("B3Key", (-60, -80, 120), (21, 7, 3), energy=2.6, size_mm=140)
    add_area_light("B3Fill", (105, 70, 90), (21, 7, 3), energy=1.4, size_mm=150, rgb=(0.82, 0.92, 1.0))
    add_area_light("B3Rim", (20, 120, 50), (21, 7, 3), energy=1.8, size_mm=120, rgb=(0.18, 0.85, 1.0))
    setup_camera((21, -120, 122), (21, 8, 3), lens=54)
    render_to(CONCEPT_DIR / "MW225_Buckle_3Way_Iso.png")


if __name__ == "__main__":
    argv = sys.argv
    user_args = argv[argv.index("--") + 1:] if "--" in argv else []
    if "--qa-only" in user_args:
        run_qa_6panel()
    elif "--buckle-update" in user_args:
        # Fast refresh of ONLY the exploded, step 4 & buckle engineering cutaway renders (~35s)!
        CONCEPT_DIR.mkdir(parents=True, exist_ok=True)
        STEPS_DIR.mkdir(parents=True, exist_ok=True)
        # Exploded
        reset_cycles(samples=72, res_x=2400, res_y=1800, bg_rgb=(0.012, 0.016, 0.025), exposure=-0.10)
        mats = make_studio_materials()
        import_stl(ANAT_DIR / "Mask_5Strap_Anat.stl", "Expl_Shell", mats["white_mask"])
        tab_shifts = {"UL": (-38, -14, +12), "UR": (+38, -14, +12), "LL": (-38, -14, -12), "LR": (+38, -14, -12), "TOP": (0, -14, +34)}
        for st, (dx, dy, dz) in tab_shifts.items():
            import_stl(ANAT_DIR / f"Tab_{st}_Anat.stl", f"Expl_Tab_{st}", mats["black_tab"], loc=(dx, dy, dz))
            import_stl(ANAT_DIR / f"Rivet_{st}_Anat.stl", f"Expl_Rivet_{st}", mats["silver_rivet"], loc=(dx * 1.70, dy * 1.70, dz * 1.70))
        import_stl(ANAT_DIR / "MeshFrame_EyeL_Anat.stl", "Expl_Frame_EL", mats["black_tab"], loc=(+92, +115, +42))
        import_stl(ANAT_DIR / "MeshFrame_EyeR_Anat.stl", "Expl_Frame_ER", mats["black_tab"], loc=(+110, +115, +42))
        import_stl(ANAT_DIR / "MeshFrame_Mouth_Anat.stl", "Expl_Frame_MO", mats["black_tab"], loc=(+102, +120, +24))
        # Float flagship v2.0 `@CosplayDad3D` Long-Lever Fastex Side-Release Mask Buckles cleanly to lower-right
        import_stl(ANAT_DIR / "Buckle_Female_3Way_Locked.stl", "Expl_Fem3", mats["black_tab"], loc=(+122, +35, +24), rot_deg=(76, 0, -24))
        import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "Expl_Male3", mats["cyan_accent"], loc=(+96, +20, +24), rot_deg=(76, 0, -24))
        import_stl(ANAT_DIR / "Buckle_Female_2Way_Locked.stl", "Expl_Fem2", mats["black_tab"], loc=(+125, +36, -42), rot_deg=(76, 0, -24))
        import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "Expl_Male2", mats["cyan_accent"], loc=(+125, +36, -42), rot_deg=(76, 0, -24))
        setup_studio_lights((25, 10, 68))
        add_area_light("ExplRim", (340, -180, 140), (60, 40, 60), energy=4.5, size_mm=280, rgb=(0.20, 0.85, 1.0))
        setup_camera((-490, -860, 200), (36, 22, 68), lens=54)
        render_to(CONCEPT_DIR / "MW225_Exploded_Anatomy_4x3.png")

        # Step 4 (generous margins on both left & right v2.0 Long-Lever buckle tails!)
        reset_cycles(samples=56, res_x=1600, res_y=1000, bg_rgb=(0.68, 0.72, 0.78), exposure=-0.15)
        mats = make_studio_materials()
        import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "S4_M2", mats["cyan_accent"], loc=(-78, -4, 0))
        import_stl(ANAT_DIR / "Buckle_Female_2Way_Locked.stl", "S4_F2", mats["black_tab"], loc=(-46, -4, 0))
        import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "S4_M3", mats["cyan_accent"], loc=(+36, -4, 0))
        import_stl(ANAT_DIR / "Buckle_Female_3Way_Locked.stl", "S4_F3", mats["black_tab"], loc=(+36, -4, 0))
        add_area_light("S4Key", (-90, -160, 220), (2, 4, 3), energy=3.2, size_mm=240)
        add_area_light("S4Fill", (160, 140, 180), (2, 4, 3), energy=1.6, size_mm=240)
        setup_camera((2, -210, 285), (2, 4, 3), lens=50)
        render_to(STEPS_DIR / "step_04_wigsafe_hardware.png")

        # Cutaway Top & 3-Way Iso (framed cleanly for v2.0 68.5 mm / 79.5 mm full length!)
        reset_cycles(samples=64, res_x=1200, res_y=960, bg_rgb=(0.012, 0.016, 0.025), exposure=-0.10)
        mats = make_studio_materials()
        import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "BC_M", mats["cyan_accent"])
        import_stl(ANAT_DIR / "Buckle_Female_2Way_Cutaway.stl", "BC_FC", mats["black_tab"])
        add_area_light("BCKey", (-60, -70, 120), (15, 0, 3), energy=2.6, size_mm=140)
        add_area_light("BCFill", (95, 80, 90), (15, 0, 3), energy=1.4, size_mm=150, rgb=(0.82, 0.92, 1.0))
        setup_camera((15, -2, 134), (15, 0, 3), lens=56)
        render_to(CONCEPT_DIR / "MW225_Buckle_Cutaway_Top.png")

        reset_cycles(samples=64, res_x=1200, res_y=960, bg_rgb=(0.012, 0.016, 0.025), exposure=-0.10)
        mats = make_studio_materials()
        import_stl(ANAT_DIR / "Buckle_Male_Locked.stl", "B3_M", mats["cyan_accent"])
        import_stl(ANAT_DIR / "Buckle_Female_3Way_Locked.stl", "B3_F", mats["black_tab"])
        add_area_light("B3Key", (-60, -80, 120), (21, 7, 3), energy=2.6, size_mm=140)
        add_area_light("B3Fill", (105, 70, 90), (21, 7, 3), energy=1.4, size_mm=150, rgb=(0.82, 0.92, 1.0))
        add_area_light("B3Rim", (20, 120, 50), (21, 7, 3), energy=1.8, size_mm=120, rgb=(0.18, 0.85, 1.0))
        setup_camera((21, -120, 122), (21, 8, 3), lens=54)
        render_to(CONCEPT_DIR / "MW225_Buckle_3Way_Iso.png")
    elif "--full-only" in user_args:
        run_full_studio_renders()
    else:
        run_qa_6panel()
        run_full_studio_renders()
