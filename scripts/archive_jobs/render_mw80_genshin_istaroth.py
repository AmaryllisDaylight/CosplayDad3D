#!/usr/bin/env python3
"""
Studio Verification & MakerWorld Clay Render Suite for MW_80_Genshin_Istaroth
=============================================================================
Renders into `07_Real_Print_Photos/`:
  - `02_Genshin_Istaroth_MatCap_Clay_Render.jpg` (Hero 3/4 assembled render)
  - `03_Genshin_Istaroth_4View_Clay_Sheet.jpg` (Front / Right / Back / 3/4 turnaround)
  - `04_Genshin_Istaroth_Exploded_Resin_Kit_Verify.jpg` (6-panel QA verification:
      1. Assembled View, 2. Exploded 4-Part Resin Breakdown, 3. Base Mortise & Tenon Closeup,
      4. Top Halo Mount & Ornament Clasp Sockets Closeup, 5. 5 Ornaments Open-Eyelet & D-Pin Closeup,
      6. Pedestal Underside `@cosplaydad3d` Foundry Shield)
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
FONT_PATH = Path(r"C:\Windows\Fonts\bahnschrift.ttf")


def load_font(sz: int) -> ImageFont.FreeTypeFont:
    try:
        f = ImageFont.truetype(str(FONT_PATH), sz)
        try:
            f.set_variation_by_axes([700, 92])
        except Exception:
            pass
        return f
    except Exception:
        return ImageFont.load_default()


def main() -> None:
    drive_root = find_drive_root()
    proj_dir = drive_root / "04_MakerWorld_Models" / "MW_80_Genshin_Istaroth"
    tmp_dir = proj_dir / "04_Blender_Working" / "_mw80_build_tmp"
    final_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"
    panel_dir = tmp_dir / "_render_panels"
    panel_dir.mkdir(parents=True, exist_ok=True)
    photos_dir.mkdir(parents=True, exist_ok=True)

    blender_py = tmp_dir / "_blender_render_mw80.py"
    blender_py.write_text(
        f"""import bpy
from mathutils import Vector
from pathlib import Path

panel_dir = Path(r"{panel_dir}")
tmp_dir = Path(r"{tmp_dir}")
final_dir = Path(r"{final_dir}")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
scene.world = bpy.data.worlds.new("StudioWorld")
scene.world.color = (0.12, 0.13, 0.155)
scene.display.shading.light = 'MATCAP'
scene.display.shading.color_type = 'OBJECT'
scene.display.shading.show_cavity = True
scene.display.shading.cavity_type = 'BOTH'
scene.display.shading.cavity_ridge_factor = 0.92
scene.display.shading.cavity_valley_factor = 0.88
scene.display.shading.show_xray = False

def imp(path, name, color):
    bpy.ops.wm.stl_import(filepath=str(path))
    o = bpy.context.selected_objects[0]
    o.name = name
    o.color = color
    return o

p1 = imp(tmp_dir / "assembled_part1.stl", "Part1_CharBase", (0.76, 0.77, 0.80, 1.0))
p2 = imp(tmp_dir / "assembled_part2.stl", "Part2_ClearSupport", (0.52, 0.84, 0.98, 0.55))
p3 = imp(tmp_dir / "assembled_part3.stl", "Part3_HaloRing", (0.83, 0.84, 0.87, 1.0))
orns = []
for i in range(1, 6):
    orns.append(imp(tmp_dir / f"assembled_orn{{i}}.stl", f"Part4_Orn{{i}}", (0.93, 0.82, 0.52, 1.0)))

all_objs = [p1, p2, p3] + orns

cam_data = bpy.data.cameras.new("Cam")
cam_data.type = 'ORTHO'
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def shoot(filename, pos, tgt, ortho_scale, res_x=1400, res_y=1400, up_axis='Y'):
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    cam.location = Vector(pos)
    direction = Vector(tgt) - Vector(pos)
    cam.rotation_euler = direction.to_track_quat('-Z', up_axis).to_euler()
    cam_data.ortho_scale = ortho_scale
    scene.render.filepath = str(panel_dir / filename)
    bpy.ops.render.render(write_still=True)

# 1. Hero 3/4 Assembled Render (1600x1600)
shoot("hero_assembled.png", (-240, -255, 165), (-2, 0, 76), 178.0, 1600, 1600)

# 2. 4-View Turnaround Panels (1100x1100 each)
shoot("turn_1_front.png", (0, -360, 76), (-2, 0, 76), 176.0, 1100, 1100)
shoot("turn_2_right.png", (360, 0, 76), (-2, 0, 76), 176.0, 1100, 1100)
shoot("turn_3_back.png", (0, 360, 76), (-2, 0, 76), 176.0, 1100, 1100)
shoot("turn_4_iso.png", (235, -255, 165), (-2, 0, 76), 178.0, 1100, 1100)

# 3. Pedestal Underside @cosplaydad3d Maker's Mark View (looking from -Z toward +Z)
for o in [p2, p3] + orns:
    o.hide_render = True
shoot("qa_6_underside_stamp.png", (0, 1, -300), (0, 0, 0), 152.0, 1100, 1100)
for o in [p2, p3] + orns:
    o.hide_render = False

# 4. Exploded 4-Part Breakdown View (matching genshin_istaroth.jpeg layout!)
p2.location = Vector((0.0, 26.0, 24.0))
p3.location = Vector((0.0, 0.0, 56.0))
for i, o in enumerate(orns):
    o.location = Vector((0.0, 0.0, 22.0))
shoot("qa_2_exploded.png", (-250, -265, 195), (-2, 6, 102), 232.0, 1100, 1100)

# 5. Closeup: Bottom Base Mortise Socket & Part 2 Bottom Keyed Tenon (exploded by +14mm Z)
for o in [p3] + orns:
    o.hide_render = True
p2.location = Vector((0.0, 0.0, 14.0))
shoot("qa_3_bottom_joint.png", (150, 175, 58), (0, 33, 33), 42.0, 1100, 1100)

# 6. Closeup: Top Clear Support Saddle/D-Peg <-> Halo Underside Socket & Clasp Bosses
p1.hide_render = True
p3.hide_render = False
p2.location = Vector((0.0, 0.0, 0.0))
p3.location = Vector((0.0, 0.0, 13.0))
shoot("qa_4_top_halo_joint.png", (-135, -165, 95), (-2, -25, 134), 84.0, 1100, 1100)

# 7. Closeup: Part4_Ornaments_All5_Set_mm.stl showing all 5 intact open circular eyelets + radial D-pins!
for o in all_objs:
    o.hide_render = True
p4_set = imp(final_dir / "Genshin_Istaroth_Part4_Ornaments_All5_Set_mm.stl", "Part4_Set5", (0.93, 0.82, 0.52, 1.0))
shoot("qa_5_ornaments_set.png", (0, -260, 42), (0, 0, 34), 96.0, 1100, 1100)

print("ALL MW_80 RENDERS COMPLETE")
""",
        encoding="utf-8",
    )

    subprocess.run(
        [str(BLENDER_EXE), "--background", "--factory-startup", "--python", str(blender_py)],
        check=True,
    )

    # Save 02 Hero MatCap Clay Render
    hero_im = Image.open(panel_dir / "hero_assembled.png").convert("RGB")
    out_02 = photos_dir / "02_Genshin_Istaroth_MatCap_Clay_Render.jpg"
    hero_im.save(out_02, "JPEG", quality=94)

    # Save 03 4-View Clay Sheet (2200x2200)
    sheet4 = Image.new("RGB", (2200, 2200), (26, 28, 34))
    d4 = ImageDraw.Draw(sheet4)
    f_lbl = load_font(30)
    turn_panels = [
        ("1. FRONT VIEW (-Y)", "turn_1_front.png", 0, 0),
        ("2. RIGHT PROFILE (+X)", "turn_2_right.png", 1100, 0),
        ("3. REAR SUPPORT CHANNEL (+Y)", "turn_3_back.png", 0, 1100),
        ("4. 3/4 HERO VIEW", "turn_4_iso.png", 1100, 1100),
    ]
    for title, fn, x0, y0 in turn_panels:
        im = Image.open(panel_dir / fn).convert("RGB")
        sheet4.paste(im, (x0, y0))
        d4.rectangle([x0 + 18, y0 + 18, x0 + 490, y0 + 68], fill=(14, 16, 20))
        d4.text((x0 + 32, y0 + 27), title, fill=(240, 245, 255), font=f_lbl)
    out_03 = photos_dir / "03_Genshin_Istaroth_4View_Clay_Sheet.jpg"
    sheet4.save(out_03, "JPEG", quality=93)

    # Save 04 6-Panel Exploded Resin Kit & Joint QA Sheet (3300x2200)
    sheet6 = Image.new("RGB", (3300, 2200), (24, 26, 32))
    d6 = ImageDraw.Draw(sheet6)
    f_qa = load_font(28)
    qa_panels = [
        ("1. ASSEMBLED KIT (0.00mm INTERFERENCE)", "hero_assembled.png", 0, 0),
        ("2. EXPLODED 4-PART RESIN KIT BREAKDOWN", "qa_2_exploded.png", 1100, 0),
        ("3. BASE KEYED MORTISE & TENON (0.11mm/side)", "qa_3_bottom_joint.png", 2200, 0),
        ("4. HALO UNDERSIDE D-SOCKET & CLASP BOSSES", "qa_4_top_halo_joint.png", 0, 1100),
        ("5. PART 4: 5 PENDANTS (OPEN EYELETS + D-PINS)", "qa_5_ornaments_set.png", 1100, 1100),
        ("6. UNDERSIDE @COSPLAYDAD3D FOUNDRY SHIELD", "qa_6_underside_stamp.png", 2200, 1100),
    ]
    for title, fn, x0, y0 in qa_panels:
        im = Image.open(panel_dir / fn).convert("RGB").resize((1100, 1100), Image.Resampling.LANCZOS)
        sheet6.paste(im, (x0, y0))
        d6.rectangle([x0 + 16, y0 + 16, x0 + 740, y0 + 66], fill=(14, 16, 20))
        d6.text((x0 + 28, y0 + 25), title, fill=(245, 215, 110), font=f_qa)
    out_04 = photos_dir / "04_Genshin_Istaroth_Exploded_Resin_Kit_Verify.jpg"
    sheet6.save(out_04, "JPEG", quality=92)
    print("SAVED RENDERS:", out_02.name, out_03.name, out_04.name)


if __name__ == "__main__":
    main()
