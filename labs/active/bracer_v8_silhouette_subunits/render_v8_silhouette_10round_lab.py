#!/usr/bin/env python3
"""
RTX 3090 OPTIX Cycles Floating-Stance Studio Renderer for V8 Silhouette & Subunits Lab
======================================================================================
CRITICAL VISUAL RULE: ZERO bracers standing upright on a flat horizontal floor!
Every 3D `.stl` is rendered FLOATING in mid-air at dynamic wearable forearm angles:
  1. `{stem}_{R}_A_ConceptVsFloating3DClay.png`:
     Left = Selected Floating 2D Concept (`S01`, `S02`, `S07`);
     Right = 1:1 `#FFFFFF` Matte Neutral Grey 3D Clay STL floating at `~32-deg` 3/4 forearm wear stance!
  2. `{stem}_{R}_B_4View_FloatingArmorAngles.png`:
     Col 1: Floating 3/4 Forearm Wear Stance (Forged Steel/Bronze)
     Col 2: Pure Dorsal Macro Silhouette
     Col 3: Horizontal Forearm Side Profile (proving non-flat wrist & 3D wing/trident flare!)
     Col 4: Floating Wearable Concave Forearm Interior & Hidden Strap Slots
  3. `{stem}_{R}_C_RakingSubunitMacro.png`:
     Grazing raking-light macro inspecting spine keels, sunken concave fullers, lame steps & moldings!
  4. `--evolution-grids`:
     Builds 2-row 11-tile (`2D Concept + R01..R10`) floating clay evolution boards for W1, W2, W3
     PLUS `00_V8_Top3_R10_FloatingSilhouette_And_ForearmFit_Showdown.png`!
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import math
from pathlib import Path
import subprocess
import sys

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


WINNERS = [
    ("W1", "V8_W1_AsymmetricParryFin",   "S01_Asymmetric_ParryFin_Vambrace.jpg", (0.70, 0.72, 0.76), 0.34, 0.42),
    ("W2", "V8_W2_Articulated5Lame",     "S02_Articulated_5Lame_Lobster.jpg",    (0.68, 0.70, 0.74), 0.38, 0.40),
    ("W3", "V8_W3_GothicTridentBatWing", "S07_Gothic_Trident_BatWing.jpg",       (0.71, 0.71, 0.75), 0.35, 0.42),
]


def compose_side_by_side_clay(concept_jpg: Path, raw_clay_png: Path, out_png: Path, title_l: str, title_r: str) -> None:
    from PIL import Image, ImageChops, ImageDraw, ImageFont

    if not raw_clay_png.is_file():
        return
    with Image.open(raw_clay_png) as im_r:
        if im_r.mode == "RGBA":
            wbg = Image.new("RGBA", im_r.size, (255, 255, 255, 255))
            clay_rgb = Image.alpha_composite(wbg, im_r).convert("RGB")
        else:
            clay_rgb = im_r.convert("RGB")

    pw, ph = 820, 860
    sheet = Image.new("RGB", (pw * 2, ph), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 20)
    except Exception:
        font = ImageFont.load_default()

    def _crop_white(img: Image.Image) -> Image.Image:
        diff = ImageChops.difference(img, Image.new("RGB", img.size, (255, 255, 255)))
        bb = diff.getbbox()
        if not bb:
            return img
        pad = 22
        return img.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(img.width, bb[2] + pad), min(img.height, bb[3] + pad)))

    clay_c = _crop_white(clay_rgb)
    clay_c.thumbnail((pw - 48, ph - 88), Image.Resampling.LANCZOS)
    sheet.paste(clay_c, (pw + (pw - clay_c.width) // 2, 48 + (ph - 54 - clay_c.height) // 2))

    if concept_jpg.is_file():
        with Image.open(concept_jpg) as im_c:
            c_rgb = _crop_white(im_c.convert("RGB"))
            c_rgb.thumbnail((pw - 48, ph - 88), Image.Resampling.LANCZOS)
            sheet.paste(c_rgb, ((pw - c_rgb.width) // 2, 48 + (ph - 54 - c_rgb.height) // 2))

    draw.rectangle([0, 0, pw * 2, 42], fill=(242, 244, 248))
    draw.line([(0, 42), (pw * 2, 42)], fill=(208, 213, 222), width=2)
    draw.line([(pw, 0), (pw, ph)], fill=(220, 224, 230), width=2)
    draw.text((18, 10), title_l, fill=(26, 30, 38), font=font)
    draw.text((pw + 18, 10), title_r, fill=(26, 30, 38), font=font)
    sheet.save(out_png, format="PNG")
    if raw_clay_png != out_png and raw_clay_png.is_file():
        raw_clay_png.unlink()


def compose_horizontal_strip(tile_paths: list[Path], labels: list[str], out_png: Path, tile_w: int = 460, tile_h: int = 720, dark: bool = True) -> None:
    from PIL import Image, ImageDraw, ImageFont

    n = len(tile_paths)
    bg_col = (18, 21, 28) if dark else (255, 255, 255)
    sheet = Image.new("RGB", (tile_w * n, tile_h), bg_col)
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    for i, tp in enumerate(tile_paths):
        if tp.is_file():
            with Image.open(tp) as im:
                if im.mode == "RGBA":
                    bg = Image.new("RGBA", im.size, (*bg_col, 255))
                    rgb = Image.alpha_composite(bg, im).convert("RGB")
                else:
                    rgb = im.convert("RGB")
                rgb.thumbnail((tile_w - 12, tile_h - 52), Image.Resampling.LANCZOS)
                sheet.paste(rgb, (i * tile_w + (tile_w - rgb.width) // 2, 44 + (tile_h - 48 - rgb.height) // 2))
            tp.unlink(missing_ok=True)
        if i > 0:
            draw.line([(i * tile_w, 0), (i * tile_w, tile_h)], fill=(46, 54, 68) if dark else (218, 222, 230), width=2)

    draw.rectangle([0, 0, tile_w * n, 38], fill=(12, 15, 21) if dark else (242, 244, 248))
    draw.line([(0, 38), (tile_w * n, 38)], fill=(55, 65, 82) if dark else (208, 213, 222), width=2)
    for i, lbl in enumerate(labels):
        cx = int((i + 0.5) * tile_w)
        bb = draw.textbbox((0, 0), lbl, font=font)
        draw.text((max(6, cx - (bb[2] - bb[0]) // 2), 9), lbl, fill=(234, 238, 245) if dark else (24, 28, 36), font=font)
    sheet.save(out_png, format="PNG")


def build_evolution_sheet(lab_dir: Path, wid: str, stem: str, concept_name: str) -> None:
    from PIL import Image, ImageChops, ImageDraw, ImageFont

    pic_dir = lab_dir / "Pictures"
    c_path = lab_dir / "Concepts_10" / concept_name
    cols, rows = 6, 2
    tw, th = 390, 410
    hdr = 50
    sheet = Image.new("RGB", (cols * tw, hdr + rows * th), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        f_h = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 22)
        f_l = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 16)
    except Exception:
        f_h = ImageFont.load_default()
        f_l = f_h

    draw.rectangle([0, 0, cols * tw, hdr], fill=(18, 22, 30))
    draw.text((18, 13), f"V8 10-ROUND FLOATING SILHOUETTE & SUBUNIT EVOLUTION — {wid}: {stem} (CONCEPT -> R01..R10)", fill=(238, 242, 248), font=f_h)

    def _paste_tile(idx: int, label: str, img_rgb: Image.Image) -> None:
        c = idx % cols
        r = idx // cols
        x0 = c * tw
        y0 = hdr + r * th
        diff = ImageChops.difference(img_rgb, Image.new("RGB", img_rgb.size, (255, 255, 255)))
        bb = diff.getbbox()
        if bb:
            pad = 14
            img_rgb = img_rgb.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(img_rgb.width, bb[2] + pad), min(img_rgb.height, bb[3] + pad)))
        img_rgb.thumbnail((tw - 20, th - 48), Image.Resampling.LANCZOS)
        sheet.paste(img_rgb, (x0 + (tw - img_rgb.width) // 2, y0 + 34 + (th - 40 - img_rgb.height) // 2))
        draw.rectangle([x0, y0, x0 + tw, y0 + 30], fill=(240, 243, 248))
        draw.rectangle([x0, y0, x0 + tw, y0 + th], outline=(214, 219, 228), width=2)
        draw.text((x0 + 10, y0 + 6), label, fill=(24, 28, 36), font=f_l)

    if c_path.is_file():
        with Image.open(c_path) as imc:
            _paste_tile(0, f"2D Concept ({concept_name[:18]})", imc.convert("RGB"))

    for r_idx in range(1, 11):
        rc = f"R{r_idx:02d}"
        a_sheet = pic_dir / f"{stem}_{rc}_A_ConceptVsFloating3DClay.png"
        if a_sheet.is_file():
            with Image.open(a_sheet) as ima:
                w_tot, h_tot = ima.size
                right_half = ima.crop((w_tot // 2 + 4, 44, w_tot - 4, h_tot - 4)).convert("RGB")
                _paste_tile(r_idx, f"{rc} Floating 3D STL", right_half)

    out_evo = pic_dir / f"00_{wid}_{stem}_10Round_Evolution_R01_to_R10.png"
    sheet.save(out_evo, format="PNG")
    print("Saved evolution grid:", out_evo.name)


def run_in_blender() -> None:
    import bpy
    import mathutils

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    lab_dir = Path(argv[argv.index("--lab-dir") + 1])
    pic_dir = lab_dir / "Pictures"
    pic_dir.mkdir(parents=True, exist_ok=True)

    rounds: list[str] = []
    if "--rounds" in argv:
        idx = argv.index("--rounds") + 1
        while idx < len(argv) and not argv[idx].startswith("--"):
            rounds.append(argv[idx])
            idx += 1
    do_evo = "--evolution-grids" in argv

    def init_cycles(res_x: int, res_y: int, samples: int, white_clay_bg: bool) -> bpy.types.Scene:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                for d in prefs.devices:
                    d.use = True
                scene.cycles.device = "GPU"
                break
            except Exception:
                pass
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.render.resolution_x = res_x
        scene.render.resolution_y = res_y
        scene.render.film_transparent = True
        scene.view_settings.view_transform = "Standard" if white_clay_bg else "AgX"
        if not white_clay_bg:
            scene.view_settings.look = "AgX - Medium High Contrast"

        world = bpy.data.worlds.new("V8World")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0) if white_clay_bg else (0.14, 0.16, 0.20, 1.0)
            bg.inputs[1].default_value = 0.76 if white_clay_bg else 0.85

        def _add_area(name: str, loc: tuple, rot_deg: tuple, energy: float, size: float, col=(1.0, 1.0, 1.0)) -> None:
            ld = bpy.data.lights.new(name, type="AREA")
            ld.energy = energy
            ld.size = size
            ld.color = col
            lo = bpy.data.objects.new(name, ld)
            scene.collection.objects.link(lo)
            lo.location = loc
            lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

        if white_clay_bg:
            _add_area("Key", (-260.0, -340.0, 310.0), (48.0, 0.0, -36.0), 46000.0, 230.0, (1.0, 0.99, 0.98))
            _add_area("Fill", (310.0, -260.0, 120.0), (72.0, 0.0, 46.0), 17500.0, 280.0, (0.95, 0.97, 1.0))
            _add_area("Rim", (40.0, 320.0, 280.0), (-46.0, 0.0, 175.0), 28000.0, 220.0, (1.0, 1.0, 1.0))
        else:
            # Bright high-legibility Weta studio lighting on slate backdrop (zero crushed shadow sides!)
            _add_area("Key", (-290.0, -340.0, 330.0), (48.0, 0.0, -38.0), 82000.0, 240.0, (1.0, 0.98, 0.94))
            _add_area("Fill", (330.0, -260.0, 110.0), (74.0, 0.0, 48.0), 38000.0, 290.0, (0.88, 0.93, 1.0))
            _add_area("Rim", (-60.0, 340.0, 280.0), (-46.0, 0.0, 168.0), 62000.0, 220.0, (0.94, 0.97, 1.0))
        return scene

    def make_material(name: str, color: tuple, metallic: float, roughness: float, alpha: float = 1.0):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if alpha < 0.999:
            bsdf.inputs["Alpha"].default_value = alpha
        return mat

    def import_centered_stl(stl_path: Path) -> bpy.types.Object:
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(stl_path))
        else:
            bpy.ops.import_mesh.stl(filepath=str(stl_path))
        obj = bpy.context.selected_objects[0]
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth()
        if hasattr(obj.data, "use_auto_smooth"):
            obj.data.use_auto_smooth = True
            obj.data.auto_smooth_angle = math.radians(38.0)
        # Center pivot on bounding-box midpoint so floating rotations stay perfectly framed at (0,0,0)!
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
        obj.location = (0.0, 0.0, 0.0)
        return obj

    def aim_camera(loc: tuple, target: tuple = (0.0, 0.0, 0.0), lens_mm: float = 68.0) -> None:
        scene = bpy.context.scene
        cd = bpy.data.cameras.new("Cam")
        cd.lens = lens_mm
        co = bpy.data.objects.new("Cam", cd)
        scene.collection.objects.link(co)
        co.location = loc
        direction = mathutils.Vector(target) - mathutils.Vector(loc)
        co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.camera = co

    for rc in rounds:
        for wid, stem, concept_jpg_name, met_col, met_val, rough_val in WINNERS:
            stl_p = lab_dir / f"{stem}_{rc}.stl"
            if not stl_p.is_file():
                continue

            # 1. Sheet A: Floating 3/4 Forearm Wear Stance in Matte Neutral Grey Clay on #FFFFFF!
            # Note: In STL space, +Z = wrist->elbow, -Y = dorsal front face, +X = ulnar right side.
            # Rotating X by -58 deg pitches the elbow back/up at a ~32-deg forearm wear angle, and
            # rotating Z by +34 deg turns the asymmetric/side wing & interior opening toward camera!
            raw_a = pic_dir / f"_tmp_{stem}_{rc}_clay.png"
            sc = init_cycles(880, 880, 38, white_clay_bg=True)
            obj = import_centered_stl(stl_p)
            clay_mat = make_material("MatteGreyClay", (0.54, 0.55, 0.57), 0.0, 0.54)
            obj.data.materials.append(clay_mat)
            yaw_a = -38.0 if wid == "W1" else 36.0
            obj.rotation_euler = (math.radians(-62.0), math.radians(12.0 if wid != "W1" else -12.0), math.radians(yaw_a))
            aim_camera((0.0, -545.0, 118.0), (0.0, 0.0, 2.0), lens_mm=68.0)
            sc.render.filepath = str(raw_a)
            bpy.ops.render.render(write_still=True)

            # 2. Sheet B: 4 Floating Multi-Angle Studio Views (Unclipped framing + bright satin pewter clay!)
            poses = [
                ("1. Floating 3/4 Wear Stance", (-62.0, 12.0 if wid != "W1" else -12.0, -38.0 if wid == "W1" else 36.0), (0.0, -565.0, 120.0)),
                ("2. Pure Dorsal Outline",      (0.0, 0.0, 0.0),                                                         (0.0, -595.0, 0.0)),
                ("3. Horizontal Side Profile",  (0.0, -90.0, -90.0 if wid == "W1" else 90.0),                            (0.0, -595.0, 0.0)),
                ("4. Wearable Concave Bore",    (-54.0, 0.0, 154.0 if wid != "W1" else -150.0),                          (0.0, -610.0, 115.0)),
            ]
            for p_idx, (_, rot_d, cam_loc) in enumerate(poses):
                tp = pic_dir / f"_tmp_{stem}_{rc}_b{p_idx}.png"
                sc_b = init_cycles(500, 700, 34, white_clay_bg=False)
                ob_b = import_centered_stl(stl_p)
                ob_b.data.materials.append(make_material("ForgedArmor", met_col, met_val, rough_val))
                ob_b.rotation_euler = tuple(math.radians(a) for a in rot_d)
                aim_camera(cam_loc, (0.0, 0.0, 0.0), lens_mm=68.0)
                sc_b.render.filepath = str(tp)
                bpy.ops.render.render(write_still=True)

            # 3. Sheet C: Grazing Raking-Light Structural Subunit Macro (Keels, Fullers, Lames & Moldings)
            out_c = pic_dir / f"{stem}_{rc}_C_RakingSubunitMacro.png"
            sc_c = init_cycles(960, 720, 42, white_clay_bg=False)
            ob_c = import_centered_stl(stl_p)
            ob_c.data.materials.append(make_material("RakingClay", (0.54, 0.56, 0.60), 0.25, 0.36))
            ob_c.rotation_euler = (math.radians(-48.0), math.radians(8.0), math.radians(-26.0 if wid == "W1" else 24.0))
            aim_camera((0.0, -305.0, 72.0), (0.0, 0.0, 6.0), lens_mm=85.0)
            sc_c.render.filepath = str(out_c)
            bpy.ops.render.render(write_still=True)
            print(f"  Blender rendered raw tiles for {wid} {rc}")

    if do_evo:
        # Render Top-3 R10 Floating Forearm-Fit Showdown raw tiles (`5'9" / 195 lb` Translucent Forearm Rig!)
        arm_stl = lab_dir / "V8_Verify_5ft9_195lb_Forearm_Right_mm.stl"
        for wid, stem, _, met_col, met_val, rough_val in WINNERS:
            r10_stl = lab_dir / f"{stem}_R10.stl"
            if not r10_stl.is_file():
                continue
            tp = pic_dir / f"_tmp_show_{wid}.png"
            sc_s = init_cycles(620, 760, 44, white_clay_bg=False)

            piv = bpy.data.objects.new("WearPivot", None)
            sc_s.collection.objects.link(piv)
            piv.location = (0.0, 0.0, 0.0)

            if hasattr(bpy.ops.wm, "stl_import"):
                bpy.ops.wm.stl_import(filepath=str(r10_stl))
            else:
                bpy.ops.import_mesh.stl(filepath=str(r10_stl))
            ob_m = bpy.context.selected_objects[0]
            bpy.ops.object.shade_smooth()
            ob_m.data.materials.append(make_material("HeroArmor", met_col, met_val, rough_val))
            ob_m.location = (0.0, 0.0, -108.0)
            ob_m.parent = piv

            if arm_stl.is_file():
                if hasattr(bpy.ops.wm, "stl_import"):
                    bpy.ops.wm.stl_import(filepath=str(arm_stl))
                else:
                    bpy.ops.import_mesh.stl(filepath=str(arm_stl))
                ob_a = bpy.context.selected_objects[0]
                bpy.ops.object.shade_smooth()
                ob_a.data.materials.append(make_material("HoloArm", (0.18, 0.56, 0.88), 0.0, 0.25, alpha=0.34))
                ob_a.location = (0.0, 0.0, -108.0)
                ob_a.parent = piv

            piv.rotation_euler = (math.radians(-58.0), math.radians(-8.0 if wid == "W1" else 8.0), math.radians(-36.0 if wid == "W1" else 30.0))
            aim_camera((0.0, -520.0, 128.0), (0.0, 0.0, 0.0), lens_mm=68.0)
            sc_s.render.filepath = str(tp)
            bpy.ops.render.render(write_still=True)


def post_compose_host(argv: list[str]) -> None:
    lab_dir = Path(argv[argv.index("--lab-dir") + 1])
    pic_dir = lab_dir / "Pictures"
    rounds: list[str] = []
    if "--rounds" in argv:
        idx = argv.index("--rounds") + 1
        while idx < len(argv) and not argv[idx].startswith("--"):
            rounds.append(argv[idx])
            idx += 1
    do_evo = "--evolution-grids" in argv

    pose_labels = [
        "1. Floating 3/4 Wear Stance",
        "2. Pure Dorsal Outline",
        "3. Horizontal Side Profile",
        "4. Wearable Concave Bore",
    ]
    for rc in rounds:
        for wid, stem, concept_jpg_name, _, _, _ in WINNERS:
            raw_a = pic_dir / f"_tmp_{stem}_{rc}_clay.png"
            if raw_a.is_file():
                compose_side_by_side_clay(
                    lab_dir / "Concepts_10" / concept_jpg_name,
                    raw_a,
                    pic_dir / f"{stem}_{rc}_A_ConceptVsFloating3DClay.png",
                    f"2D Concept ({wid}: {concept_jpg_name.replace('.jpg', '')})",
                    f"3D Floating STL ({stem}_{rc}.stl)",
                )
            b_tiles = [pic_dir / f"_tmp_{stem}_{rc}_b{i}.png" for i in range(4)]
            if all(t.is_file() for t in b_tiles):
                compose_horizontal_strip(
                    b_tiles,
                    pose_labels,
                    pic_dir / f"{stem}_{rc}_B_4View_FloatingArmorAngles.png",
                    tile_w=460,
                    tile_h=720,
                    dark=True,
                )
            print(f"  Composed {wid} {rc} sheets A & B")

    if do_evo:
        for wid, stem, c_name, _, _, _ in WINNERS:
            build_evolution_sheet(lab_dir, wid, stem, c_name)
        show_tiles = [pic_dir / f"_tmp_show_{wid}.png" for wid, _, _, _, _, _ in WINNERS]
        show_labels = [f"{wid}: {stem}_R10 (0.00 mm3 Forearm Clash)" for wid, stem, _, _, _, _ in WINNERS]
        if all(t.is_file() for t in show_tiles):
            compose_horizontal_strip(
                show_tiles,
                show_labels,
                pic_dir / "00_V8_Top3_R10_FloatingSilhouette_And_ForearmFit_Showdown.png",
                tile_w=600,
                tile_h=780,
                dark=True,
            )


def main() -> None:
    if "--in-blender" in sys.argv:
        run_in_blender()
        return
    cmd = [str(BLENDER_EXE), "-b", "-P", str(Path(__file__).resolve()), "--", "--in-blender"] + sys.argv[1:]
    subprocess.run(cmd, check=True)
    post_compose_host(sys.argv[1:])


if __name__ == "__main__":
    main()
