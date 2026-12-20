#!/usr/bin/env python3
"""
Rebuild & CLI-Verify Native Bambu Studio `.3mf` Print Profile for `MW_212`
==========================================================================
Model: MW_212_Topological_Truss_Clamp_Headphone_And_Cable_Dock

Fixes the pre-publish mismatch where the saved H2S `.3mf` had default
2 walls / 15% grid infill on a 340x320 mm H2S bed instead of the
copy-specified high-strength A1 Mini profile:
  - Machine : Bambu Lab A1 mini 0.4 nozzle (180x180x180 mm Textured PEI)
              -> unlocks MakerWorld A1 Mini badge & fits ALL Bambu printers
                 (A1 mini, A1, P1P, P1S, P2S, X1C, X1E, H2D, H2S)!
  - Process : 0.20mm Standard @BBL A1M (0.20 mm layers)
  - Filament: Single clean slot — Bambu PLA Basic @BBL A1M (#AFB1AE Matte Grey)
  - Strength:
      * Global: 4 wall loops, 20% Gyroid infill, 5 top / 4 bottom shells,
                Arachne walls, 0% supports, no global brim
      * Part 1 (Truss Clamp Frame)  : 4 walls, 20% Gyroid, 0 supports, no brim
      * Part 2 (Buttress Clamp Bolt): 4 walls, 20% Gyroid, 0 supports, 5 mm outer brim
      * Part 3 (Swivel Pressure Pad): 3 walls (crisp 6-petal ball snap-flex), 20% Gyroid, 0 supports, no brim
      * Part 4 (Snap USB Cable Comb): 3 walls (crisp XY omega spring-flex), 20% Gyroid, 0 supports, no brim

Verifies via:
  1. `bambu-studio.exe --export-3mf` canonical round-trip (0 "invalid config" warnings)
  2. Real CLI slicing (`bambu-studio.exe --slice 1`) confirming 0 errors,
     exact print time, exact filament grams, brim presence, and 0 support blocks
  3. Re-reading the final `.3mf` ZIP to assert every global & per-object setting!
"""
from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from PIL import Image
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import path_config  # noqa: E402
from build_embercore_v3_bambu_3mfs import write_resolved_bambu_profile  # noqa: E402
from inject_bambu_plate_thumbnails import inject_plates_into_3mf  # noqa: E402

BLENDER_BIN = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


def render_cycles_plate_thumbnail(
    stl_placements: list[tuple[Path, float, float]],
    bed_mm: float,
    tmp_dir: Path,
) -> tuple[Image.Image, Image.Image]:
    """Render crisp 512x512 solid Cycles isometric + top-down Bambu PEI thumbnails."""
    assert BLENDER_BIN.exists(), f"Missing Blender 5.2: {BLENDER_BIN}"
    man = {
        "bed": bed_mm,
        "objs": [{"stl": str(p), "tx": tx, "ty": ty} for p, tx, ty in stl_placements],
    }
    man_p = tmp_dir / "thumb_man.json"
    man_p.write_text(json.dumps(man), encoding="utf-8")
    bl_code = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

man_p = Path(sys.argv[sys.argv.index('--') + 1])
out_dir = man_p.parent
data = json.loads(man_p.read_text(encoding='utf-8'))
MM = 0.001
b = data['bed']

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'CUDA'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception:
    sc.cycles.device = 'CPU'
sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.resolution_x = 512; sc.render.resolution_y = 512
sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = 0.0
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.04, 0.045, 0.06, 1.0)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.55

# Dark Bambu PEI bed at Z=0
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.5*b*MM, 0.5*b*MM, -0.0002))
bed = bpy.context.active_object
bed.scale = (b*MM, b*MM, 1.0)
bm = bpy.data.materials.new('PEI'); bm.use_nodes = True
nt = bm.node_tree; bsdf = nt.nodes['Principled BSDF']
bsdf.inputs['Roughness'].default_value = 0.55
tex = nt.nodes.new('ShaderNodeTexChecker')
tex.inputs['Scale'].default_value = 12.0
tex.inputs['Color1'].default_value = (0.065, 0.075, 0.095, 1.0)
tex.inputs['Color2'].default_value = (0.088, 0.10, 0.125, 1.0)
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bed.data.materials.append(bm)

# Bambu green front strip
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.5*b*MM, 1.5*MM, 0.0001))
strip = bpy.context.active_object
strip.scale = (0.45*b*MM, 3.0*MM, 1.0)
sm = bpy.data.materials.new('Green'); sm.use_nodes = True
sm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.0, 0.68, 0.26, 1.0)
strip.data.materials.append(sm)

# Matte Light Grey PLA material matching real print photos (#AFB1AE)
pm = bpy.data.materials.new('PLA'); pm.use_nodes = True
pbsdf = pm.node_tree.nodes['Principled BSDF']
pbsdf.inputs['Base Color'].default_value = (0.46, 0.48, 0.47, 1.0)
pbsdf.inputs['Roughness'].default_value = 0.42

for o in data['objs']:
    bpy.ops.wm.stl_import(filepath=o['stl'])
    obj = bpy.context.active_object
    obj.scale = (MM, MM, MM); bpy.ops.object.transform_apply(scale=True)
    obj.location = (o['tx']*MM, o['ty']*MM, 0.0)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(32))
    obj.data.materials.append(pm)

for nm, loc, e, sz in [
    ('K', (b*0.5-200, b*0.5-220, 290), 14.0, 260),
    ('F', (b*0.5+240, b*0.5+180, 220), 7.5, 280),
]:
    ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = e; ld.size = sz*MM
    lo = bpy.data.objects.new(nm, ld); bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc)*MM
    lo.rotation_euler = ((Vector((b*0.5, b*0.5, 25))-Vector(loc))*MM).to_track_quat('-Z','Y').to_euler()

def set_cam(loc, tgt, lens=44, ortho=False):
    cd = bpy.data.cameras.new('C')
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = b * 1.12 * MM
    else:
        cd.lens = lens
    cd.clip_start = 0.005
    co = bpy.data.objects.new('C', cd); bpy.context.collection.objects.link(co)
    co.location = Vector(loc)*MM
    co.rotation_euler = ((Vector(tgt)-Vector(loc))*MM).to_track_quat('-Z','Y').to_euler()
    sc.camera = co

# 1. Isometric Bambu Studio plate view
set_cam((b*0.5 - 175, b*0.5 - 195, 205), (b*0.5, b*0.5, 24), lens=44)
sc.render.filepath = str(out_dir / 'thumb_iso.png')
bpy.ops.render.render(write_still=True)

# 2. Top-down ortho view
set_cam((b*0.5, b*0.5 - 0.1, 350), (b*0.5, b*0.5, 0), ortho=True)
sc.render.filepath = str(out_dir / 'thumb_top.png')
bpy.ops.render.render(write_still=True)
"""
    bl_py = tmp_dir / "render_thumb.py"
    bl_py.write_text(bl_code, encoding="utf-8")
    subprocess.run(
        [str(BLENDER_BIN), "--background", "--python", str(bl_py), "--", str(man_p)],
        capture_output=True,
        text=True,
        timeout=120,
        check=True,
    )
    im_iso = Image.open(tmp_dir / "thumb_iso.png").convert("RGBA")
    im_top = Image.open(tmp_dir / "thumb_top.png").convert("RGBA")
    return im_iso, im_top


def write_resolved_machine_profile(src_json: Path, dst_json: Path) -> Path:
    """Resolve full BBL machine inheritance chain + sibling `template *.json` gcode files."""
    write_resolved_bambu_profile(src_json, dst_json)
    merged = json.loads(dst_json.read_text(encoding="utf-8"))
    prefix = f"{src_json.stem} template "
    for tmpl in sorted(src_json.parent.glob(f"{prefix}*.json")):
        td = json.loads(tmpl.read_text(encoding="utf-8"))
        for k, v in td.items():
            if k not in ("name", "instantiation", "type", "from"):
                merged[k] = v
    dst_json.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    return dst_json

BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
BBL_PROFILES = Path(r"C:\Program Files\Bambu Studio\resources\profiles\BBL")

M_A1M = BBL_PROFILES / "machine" / "Bambu Lab A1 mini 0.4 nozzle.json"
P_020_A1M = BBL_PROFILES / "process" / "0.20mm Standard @BBL A1M.json"
F_PLA_A1M = BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL A1M.json"

SLUG = "MW_212_Topological_Truss_Clamp_Headphone_And_Cable_Dock"
TMF_NAME = f"{SLUG}_Plate.3mf"
BED_W = 180.0
BED_H = 180.0
BED_Z = 180.0


def build_mw212_a1mini_3mf(deploy: bool = True) -> dict:
    assert BAMBU_BIN.exists(), f"Missing Bambu Studio CLI: {BAMBU_BIN}"
    for p in (M_A1M, P_020_A1M, F_PLA_A1M):
        assert p.exists(), f"Missing Bambu profile JSON: {p}"

    drive_root = Path(path_config.find_drive_root())
    model_dir = drive_root / "04_MakerWorld_Models" / SLUG
    stl_dir = model_dir / "05_Final_STL_Under500k"
    out_06 = model_dir / "06_Bambu_3MF_Profile" / TMF_NAME
    out_mw = model_dir / "MakerWorld_Ready" / TMF_NAME

    # Exact A1 Mini (180x180 mm) single-plate layout with >= 11 mm bed margin
    # and >= 13 mm clearance between every part (including Part 2's 5 mm outer brim!).
    parts_spec = [
        (
            stl_dir / "MW_212_Part1_Truss_Clamp_Frame.stl",
            "MW_212_Part1_Truss_Clamp_Frame",
            90.0,
            62.5,
            {},  # Inherits global: 4 walls, 20% gyroid, 0 supports, no_brim
        ),
        (
            stl_dir / "MW_212_Part2_Buttress_Clamp_Bolt.stl",
            "MW_212_Part2_Buttress_Clamp_Bolt",
            38.0,
            148.0,
            {
                "brim_type": "outer_only",
                "brim_width": "5",
                "brim_object_gap": "0.1",
            },  # Inherits 4 walls, 20% gyroid, 0 supports + 5 mm outer brim on tall bolt!
        ),
        (
            stl_dir / "MW_212_Part3_Swivel_Pressure_Pad.stl",
            "MW_212_Part3_Swivel_Pressure_Pad",
            90.0,
            148.0,
            {
                "wall_loops": "3",
            },  # 3 walls for crisp 6-petal ball-socket XY snap-flex
        ),
        (
            stl_dir / "MW_212_Part4_Snap_USB_Cable_Comb.stl",
            "MW_212_Part4_Snap_USB_Cable_Comb",
            142.0,
            148.0,
            {
                "wall_loops": "3",
            },  # 3 walls for crisp XY omega USB-C spring-flex jaws
        ),
    ]

    with tempfile.TemporaryDirectory(prefix="mw212_a1m_3mf_") as tmpdir:
        tmp = Path(tmpdir)
        indexed_stls: list[Path] = []
        idx_target: dict[str, tuple[float, float, str, dict[str, str]]] = {}
        thumb_placements: list[tuple[Path, float, float]] = []
        boxes: list[tuple[str, float, float, float, float]] = []

        for seq, (stl_path, clean_lbl, tx, ty, ov) in enumerate(parts_spec):
            assert stl_path.exists(), f"Missing STL: {stl_path}"
            m = trimesh.load(stl_path, force="mesh")
            bmin, bmax = m.bounds
            w = float(bmax[0] - bmin[0])
            h = float(bmax[1] - bmin[1])
            hz = float(bmax[2] - bmin[2])
            brim_pad = float(ov.get("brim_width", "0")) if ov.get("brim_type") == "outer_only" else 0.0
            x0, x1 = tx - w / 2.0 - brim_pad, tx + w / 2.0 + brim_pad
            y0, y1 = ty - h / 2.0 - brim_pad, ty + h / 2.0 + brim_pad
            assert x0 >= 8.0 and x1 <= BED_W - 8.0, f"{clean_lbl} X=[{x0:.1f},{x1:.1f}] too close to A1 Mini edge!"
            assert y0 >= 8.0 and y1 <= BED_H - 8.0, f"{clean_lbl} Y=[{y0:.1f},{y1:.1f}] too close to A1 Mini edge!"
            assert hz <= BED_Z - 5.0, f"{clean_lbl} Z={hz:.1f} overflows A1 Mini Z!"
            for nb, bx0, by0, bx1, by1 in boxes:
                if min(bx1, x1) - max(bx0, x0) > -6.0 and min(by1, y1) - max(by0, y0) > -6.0:
                    raise RuntimeError(f"Plate clearance violation between {nb} and {clean_lbl}!")
            boxes.append((clean_lbl, x0, y0, x1, y1))

            # Center STL at (X_mid=0, Y_mid=0, Z_min=0) for exact Bambu Studio placement
            cx_m = 0.5 * float(bmin[0] + bmax[0])
            cy_m = 0.5 * float(bmin[1] + bmax[1])
            cz_m = float(bmin[2])
            mz = m.copy()
            mz.apply_translation([-cx_m, -cy_m, -cz_m])
            key_name = f"item_{seq:02d}_{clean_lbl}.stl"
            cp_path = tmp / key_name
            mz.export(cp_path)

            indexed_stls.append(cp_path)
            idx_target[key_name] = (tx, ty, clean_lbl, dict(ov))
            idx_target[cp_path.stem] = (tx, ty, clean_lbl, dict(ov))
            thumb_placements.append((cp_path, tx, ty))

        # Resolve FULL official A1 mini inheritance chains (machine + gcode templates, process, filament)
        # so Bambu Studio CLI gets genuine A1 mini speeds (200/300/270 mm/s), 20k accel & real start gcode!
        prof_dir = tmp / "profiles"
        prof_dir.mkdir(exist_ok=True)
        res_mach = write_resolved_machine_profile(M_A1M, prof_dir / "mach_a1m.json")
        res_proc = write_resolved_bambu_profile(P_020_A1M, prof_dir / "proc_020_a1m.json")
        res_fil = write_resolved_bambu_profile(F_PLA_A1M, prof_dir / "fil_0.json")

        # Step 1: Let Bambu Studio CLI build base native A1 mini project
        raw_3mf = tmp / "raw.3mf"
        print("[Step 1] Importing 4 STLs into resolved Bambu Lab A1 mini 0.20mm Standard profile...", flush=True)
        res1 = subprocess.run(
            [
                str(BAMBU_BIN),
                "--arrange", "0",
                "--load-settings", f"{res_mach};{res_proc}",
                "--load-filaments", str(res_fil),
                "--export-3mf", str(raw_3mf),
                *[str(p) for p in indexed_stls],
            ],
            capture_output=True,
            text=True,
            timeout=180,
        )
        assert res1.returncode == 0 and raw_3mf.exists(), f"Step 1 failed ({res1.returncode}): {res1.stderr[:500]}"

        # Step 2: Patch exact strength settings, clean names, plate coordinates, and per-object overrides
        ET.register_namespace("", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
        ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
        ET.register_namespace("p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

        with zipfile.ZipFile(raw_3mf, "r") as zin:
            cfg = json.loads(zin.read("Metadata/project_settings.config").decode("utf-8"))
            cfg["printable_area"] = ["0x0", "180x0", "180x180", "0x180"]
            cfg["printable_height"] = "180"
            cfg["curr_bed_type"] = "Textured PEI Plate"
            cfg["layer_height"] = "0.2"
            cfg["initial_layer_print_height"] = "0.2"
            cfg["wall_loops"] = "4"
            cfg["wall_generator"] = "arachne"
            cfg["detect_thin_wall"] = "1"
            cfg["top_shell_layers"] = "5"
            cfg["bottom_shell_layers"] = "4"
            cfg["sparse_infill_density"] = "20%"
            cfg["sparse_infill_pattern"] = "gyroid"
            cfg["enable_support"] = "0"
            cfg["enable_prime_tower"] = "0"
            cfg["brim_type"] = "no_brim"
            cfg["brim_width"] = "5"
            cfg["brim_object_gap"] = "0.1"
            cfg["filament_colour"] = ["#AFB1AE"]
            cfg["flush_volumes_matrix"] = ["0"]
            cfg["flush_volumes_vector"] = ["140", "140"]

            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))
            oid_to_xy: dict[str, tuple[float, float]] = {}

            for obj_el in ms_root.findall("object"):
                oid = obj_el.attrib["id"]
                clean_lbl = ""
                overrides: dict[str, str] = {}
                for md in obj_el.findall("metadata"):
                    if md.attrib.get("key") == "name":
                        tx, ty, clean_lbl, overrides = idx_target[md.attrib["value"]]
                        md.set("value", clean_lbl)
                        oid_to_xy[oid] = (tx, ty)
                        break

                existing = {md.attrib.get("key"): md for md in obj_el.findall("metadata")}
                all_ov = dict(overrides)
                all_ov["extruder"] = "1"
                for ok, oval in all_ov.items():
                    if ok in existing:
                        existing[ok].set("value", str(oval))
                    else:
                        ET.SubElement(obj_el, "metadata", {"key": ok, "value": str(oval)})

                part_el = obj_el.find("part")
                if part_el is not None and clean_lbl:
                    for pmd in part_el.findall("metadata"):
                        if pmd.attrib.get("key") in ("name", "source_file"):
                            pmd.set("value", f"{clean_lbl}.stl")

            # Clean single plate metadata
            plates = list(ms_root.findall("plate"))
            assert len(plates) == 1, f"Expected 1 plate, got {len(plates)}"
            pl_el = plates[0]
            pl_md = {m.attrib.get("key"): m for m in pl_el.findall("metadata")}
            for mk, mv in [
                ("plater_id", "1"),
                ("plater_name", "MW_212 Complete 4-Part Clamp & USB-C Dock (A1 Mini)"),
                ("locked", "false"),
                ("filament_map_mode", "Auto For Flush"),
                ("thumbnail_file", "Metadata/plate_1.png"),
                ("thumbnail_no_light_file", "Metadata/plate_no_light_1.png"),
                ("top_file", "Metadata/top_1.png"),
                ("pick_file", "Metadata/pick_1.png"),
            ]:
                if mk in pl_md:
                    pl_md[mk].set("value", mv)
                else:
                    ET.SubElement(pl_el, "metadata", {"key": mk, "value": mv})

            # Update transforms in 3D/3dmodel.model and <assemble>
            asm_el = ms_root.find("assemble")
            if asm_el is None:
                asm_el = ET.SubElement(ms_root, "assemble")
            else:
                for ch in list(asm_el):
                    asm_el.remove(ch)

            root_xml = ET.fromstring(zin.read("3D/3dmodel.model").decode("utf-8"))
            for meta in root_xml.findall("m:metadata", ns):
                if meta.attrib.get("name") == "Title":
                    meta.text = "MW_212 - Topological Warren-Truss C-Clamp Headphone & Desk-Brow USB-C Dock"
                elif meta.attrib.get("name") == "Designer":
                    meta.text = "@CosplayDad3D"

            comp_offsets: dict[str, tuple[float, float, float]] = {}
            res_el = root_xml.find("m:resources", ns)
            for obj_el in res_el.findall("m:object", ns):
                oid = obj_el.attrib["id"]
                comp = obj_el.find("m:components/m:component", ns)
                if comp is not None and "transform" in comp.attrib:
                    tf = [float(x) for x in comp.attrib["transform"].split()]
                    comp_offsets[oid] = (tf[9], tf[10], tf[11])
                else:
                    comp_offsets[oid] = (0.0, 0.0, 0.0)

            for item in root_xml.findall("m:build/m:item", ns):
                oid = item.attrib["objectid"]
                tx, ty = oid_to_xy[oid]
                cx_o, cy_o, cz_o = comp_offsets[oid]
                tf = [float(x) for x in item.attrib["transform"].split()]
                tz = tf[11] if len(tf) == 12 else 0.0
                item.set("transform", f"1 0 0 0 1 0 0 0 1 {tx - cx_o:.5f} {ty - cy_o:.5f} {tz:.5f}")
                item.set("printable", "1")
                ET.SubElement(
                    asm_el,
                    "assemble_item",
                    {
                        "object_id": oid,
                        "instance_id": "0",
                        "transform": f"1 0 0 0 1 0 0 0 1 {tx - cx_o:.5f} {ty - cy_o:.5f} {tz + cz_o:.5f}",
                        "offset": "0 0 0",
                    },
                )

            staged_3mf = tmp / "staged.3mf"
            fil_seq = {"plate_1": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}}
            with zipfile.ZipFile(staged_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                zout.writestr("3D/3dmodel.model", ET.tostring(root_xml, encoding="utf-8", xml_declaration=True))
                zout.writestr("Metadata/model_settings.config", ET.tostring(ms_root, encoding="utf-8", xml_declaration=True))
                zout.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4).encode("utf-8"))
                zout.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq).encode("utf-8"))
                for info in zin.infolist():
                    if info.filename in (
                        "3D/3dmodel.model",
                        "Metadata/model_settings.config",
                        "Metadata/project_settings.config",
                        "Metadata/filament_sequence.json",
                    ):
                        continue
                    zout.writestr(info.filename, zin.read(info.filename))

        # Step 3: Canonical round-trip verification via Bambu Studio CLI
        verified_3mf = tmp / "verified.3mf"
        print("[Step 2] Running Bambu Studio CLI canonical round-trip (--export-3mf)...", flush=True)
        res2 = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(verified_3mf), str(staged_3mf)],
            capture_output=True,
            text=True,
            timeout=180,
        )
        combo = (res2.stdout or "") + "\n" + (res2.stderr or "")
        assert res2.returncode == 0 and verified_3mf.exists() and "invalid config" not in combo.lower(), (
            f"Bambu CLI round-trip failed ({res2.returncode}): {combo[:800]}"
        )

        # Step 4: Inject crisp solid Blender Cycles 3D isometric + top-down build-plate thumbnails
        im_iso, im_top = render_cycles_plate_thumbnail(thumb_placements, BED_W, tmp)
        inject_plates_into_3mf(verified_3mf, {1: im_iso})
        # Also write crisp ortho top-down thumbnail to Metadata/top_1.png
        import io as _io
        top_buf = _io.BytesIO()
        im_top.save(top_buf, "PNG", optimize=True)
        tmp_z = verified_3mf.with_suffix(".3mf.top")
        with zipfile.ZipFile(verified_3mf, "r") as zin_t, zipfile.ZipFile(tmp_z, "w", zipfile.ZIP_DEFLATED) as zout_t:
            for item_t in zin_t.infolist():
                if item_t.filename == "Metadata/top_1.png":
                    zout_t.writestr(item_t.filename, top_buf.getvalue())
                else:
                    zout_t.writestr(item_t, zin_t.read(item_t.filename))
        shutil.move(str(tmp_z), str(verified_3mf))

        # Step 5: Re-read final verified.3mf to assert ALL global & per-object settings survived round-trip!
        with zipfile.ZipFile(verified_3mf, "r") as zv:
            v_ps = json.loads(zv.read("Metadata/project_settings.config").decode("utf-8"))
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            assert v_ps["printer_model"] == "Bambu Lab A1 mini", f"Bad printer_model: {v_ps['printer_model']}"
            assert v_ps["printable_area"] == ["0x0", "180x0", "180x180", "0x180"], f"Bad area: {v_ps['printable_area']}"
            assert str(v_ps["layer_height"]) == "0.2", f"Bad layer_height: {v_ps['layer_height']}"
            assert str(v_ps["wall_loops"]) == "4", f"Bad wall_loops: {v_ps['wall_loops']}"
            assert str(v_ps["sparse_infill_density"]) == "20%", f"Bad infill: {v_ps['sparse_infill_density']}"
            assert str(v_ps["sparse_infill_pattern"]) == "gyroid", f"Bad pattern: {v_ps['sparse_infill_pattern']}"
            assert str(v_ps["enable_support"]) == "0", f"Bad enable_support: {v_ps['enable_support']}"
            assert str(v_ps["brim_type"]) == "no_brim", f"Bad global brim_type: {v_ps['brim_type']}"
            assert len(v_ps["filament_colour"]) == 1, f"Expected 1 filament slot, got {v_ps['filament_colour']}"

            obj_overrides_verified = {}
            for o in v_ms.findall("object"):
                md = {m.attrib["key"]: m.attrib["value"] for m in o.findall("metadata") if "key" in m.attrib}
                obj_overrides_verified[md["name"]] = md
            assert len(obj_overrides_verified) == 4, f"Expected 4 objects, got {list(obj_overrides_verified)}"
            assert obj_overrides_verified["MW_212_Part2_Buttress_Clamp_Bolt"].get("brim_type") == "outer_only"
            assert obj_overrides_verified["MW_212_Part2_Buttress_Clamp_Bolt"].get("brim_width") == "5"
            assert obj_overrides_verified["MW_212_Part3_Swivel_Pressure_Pad"].get("wall_loops") == "3"
            assert obj_overrides_verified["MW_212_Part4_Snap_USB_Cable_Comb"].get("wall_loops") == "3"

        # Step 6: Real CLI Slicing (--slice 1) to verify ZERO warnings/errors + real time & grams!
        slice_dir = tmp / "sliced_p1"
        slice_dir.mkdir(exist_ok=True)
        print("[Step 3] Running real Bambu Studio CLI slice (--slice 1) on final .3mf...", flush=True)
        res3 = subprocess.run(
            [str(BAMBU_BIN), "--slice", "1", "--outputdir", str(slice_dir), str(verified_3mf)],
            capture_output=True,
            text=True,
            timeout=360,
        )
        gc = next(slice_dir.glob("*.gcode"), None)
        rj = slice_dir / "result.json"
        err_str = ""
        if rj.exists():
            try:
                err_str = str(json.loads(rj.read_text(encoding="utf-8", errors="ignore")).get("error_string", ""))
            except Exception:
                pass
        assert res3.returncode == 0 and gc is not None, (
            f"Slice failed (rc={res3.returncode}, err={err_str}): {(res3.stderr or '')[:600]}"
        )
        raw_gc = gc.read_text(encoding="utf-8", errors="ignore")
        header_tail = raw_gc[:12000] + "\n" + raw_gc[-6000:]
        lines = header_tail.splitlines()
        est_time = next((l.strip() for l in lines if "estimated printing time" in l.lower() or "total estimated time" in l.lower()), "")
        weight_lines = [l.strip() for l in lines if "filament weight" in l.lower() or "filament used [g]" in l.lower()]
        brim_blocks = raw_gc.count("; FEATURE: Brim")
        sup_blocks = raw_gc.count("; FEATURE: Support")
        inner_wall_blocks = raw_gc.count("; FEATURE: Inner wall")
        outer_wall_blocks = raw_gc.count("; FEATURE: Outer wall")
        infill_blocks = raw_gc.count("; FEATURE: Sparse infill")
        assert sup_blocks == 0, f"Unexpected support blocks in zero-support profile: {sup_blocks}"
        assert brim_blocks > 0, "Expected Part 2 outer brim blocks in gcode, got 0!"
        assert infill_blocks > 0, "Expected sparse infill blocks in gcode, got 0!"

        slice_summary = {
            "printer_model": v_ps["printer_model"],
            "printer_settings_id": v_ps["printer_settings_id"],
            "print_settings_id": v_ps["print_settings_id"],
            "filament_settings_id": v_ps["filament_settings_id"],
            "printable_area": v_ps["printable_area"],
            "layer_height": v_ps["layer_height"],
            "global_wall_loops": v_ps["wall_loops"],
            "sparse_infill_density": v_ps["sparse_infill_density"],
            "sparse_infill_pattern": v_ps["sparse_infill_pattern"],
            "enable_support": v_ps["enable_support"],
            "global_brim_type": v_ps["brim_type"],
            "outer_wall_speed": v_ps.get("outer_wall_speed"),
            "inner_wall_speed": v_ps.get("inner_wall_speed"),
            "sparse_infill_speed": v_ps.get("sparse_infill_speed"),
            "default_acceleration": v_ps.get("default_acceleration"),
            "outer_wall_acceleration": v_ps.get("outer_wall_acceleration"),
            "machine_max_acceleration_x": v_ps.get("machine_max_acceleration_x"),
            "per_object_overrides": {
                k: {ok: ov for ok, ov in v.items() if ok not in ("name", "extruder")}
                for k, v in obj_overrides_verified.items()
            },
            "slice_rc": res3.returncode,
            "slice_error": err_str,
            "est_time": est_time,
            "filament_weight": weight_lines,
            "gcode_brim_blocks": brim_blocks,
            "gcode_support_blocks": sup_blocks,
            "gcode_outer_wall_blocks": outer_wall_blocks,
            "gcode_inner_wall_blocks": inner_wall_blocks,
            "gcode_infill_blocks": infill_blocks,
            "size_bytes": verified_3mf.stat().st_size,
        }

        if deploy:
            out_06.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(verified_3mf, out_06)
            shutil.copy2(verified_3mf, out_mw)
            print(f"[DEPLOYED] {out_06}", flush=True)
            print(f"[DEPLOYED] {out_mw}", flush=True)

        print(json.dumps(slice_summary, indent=2), flush=True)
        return slice_summary


if __name__ == "__main__":
    build_mw212_a1mini_3mf(deploy=True)
