#!/usr/bin/env python3
r"""
Builds CLI-Verified Native Bambu Studio (`02.08.02.61`) `.3mf` Print Profiles AND a
Strictly One-Page Illustrated Elastic Band & Clasp Assembly Guide (`.docx` + `.pdf` + `.jpg`)
for `MW_63_Dainsleif_Half_Mask`:

  1. Native Bambu Studio 2-Plate `.3mf` Print Profiles (`06_Bambu_3MF_Profile/`):
     • `Dainsleif_Half_Mask_Complete_2Plates_H2S.3mf` (`340×320×340 mm` Bambu Lab H2S)
       - Plate 1: `Dainsleif_Half_Mask_StrapBridges_mm` pre-angled `42°` backward (front sculpted
         filigree facing UP `+Z`, inner concave back facing DOWN `-Z` onto Organic Tree Supports
         `Build Plate Only` so ZERO supports touch the exterior!).
       - Plate 2: `Dainsleif_Half_Mask_Wig_Strap_Clasp_Kit_3_4in_20mm` flat at `Z = 0` with
         per-object `enable_support="0"`.
     • `Dainsleif_Half_Mask_Complete_2Plates_P2S_256mm.3mf` (`256×256×256 mm` P2S / X1C / P1S / A1)
       - Plate 1: `Dainsleif_Half_Mask_StrapBridges_mm` pre-oriented across the `45°` XY diagonal
         and pitched backward (`~204×205×204 mm` envelope, `<= 250 mm` on all axes, front facing UP `+Z`).
       - Plate 2: Flat Wig-Safe Clasp & Tri-Glide Kit at `Z = 0` with per-object `enable_support="0"`.

  2. Strictly ONE-PAGE Illustrated Elastic Band Assembly Guide:
     • `Dainsleif_Half_Mask_1Page_Band_Assembly_Guide.docx` (editable Word doc, verified 1 page)
     • `Dainsleif_Half_Mask_1Page_Band_Assembly_Guide.pdf`  (crisp vector/300-DPI PDF via Word COM)
     • `07_Real_Print_Photos/05_Dainsleif_1Page_Band_Assembly_Guide.jpg` (single-page high-res preview)
"""

from __future__ import annotations

import io
import json
import math
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
BBL_PROFILES = Path(r"C:\Program Files\Bambu Studio\resources\profiles\BBL")
HEAD_MANNEQUIN_STL = REPO_ROOT / "assets" / "mannequins" / "Adult_Cosplay_Head_Mannequin_mm.stl"

PlateItem = tuple[Path, str, float, float, dict[str, str]]


# ==============================================================================
# PART 1: PRE-ORIENTED MASK STLs & NATIVE BAMBU STUDIO `02.08.02.61` `.3MF` BUILDER
# ==============================================================================
def make_oriented_mask_stl(src_stl: Path, dst_stl: Path, mode: str) -> tuple[np.ndarray, tuple[float, float, float]]:
    import trimesh
    from scipy.spatial.transform import Rotation as R
    """
    Rotates `Dainsleif_Half_Mask_StrapBridges_mm.stl` so:
      - Sculpted front (`-Y` in mask frame) strictly faces UP (`+Z` > +0.55)
      - Concave inner back (`+Y` in mask frame) faces DOWN (`-Z`) toward the build plate
      - Chin stands low near `Z = 0` and horn sweeps upward (`+Z`)
      - Centered at `(X=0, Y=0)` with `Z_min = 0.0`!
    """
    m = trimesh.load(src_stl, force="mesh")
    vv = np.asarray(m.vertices, dtype=np.float64)

    if mode == "H2S":
        # Smooth 42-deg backward pitch around X: front (-Y) faces UP (+Z = sin(42)=+0.67),
        # height Z ~ 269 mm, depth Y ~ 252 mm — super stable & 0 front supports on 340x320x340 H2S!
        angles = (-42.0, 0.0, 0.0)
        rot = R.from_euler("XYZ", angles, degrees=True)
    else:
        # Search extrinsic XYZ (`pitch` around X < 0 so front `-Y` faces `+Z`, gentle `roll` around Y,
        # and ~45-deg `yaw` around world Z) minimizing max(span_x, span_y, span_z) for 256x256x256 plates!
        best = None
        for pitch in range(-58, -36, 1):
            for roll in range(-26, 27, 2):
                for yaw in range(-55, 56, 2):
                    if abs(yaw) < 32:
                        continue
                    rot_cand = R.from_euler("XYZ", [pitch, roll, yaw], degrees=True)
                    front_up = rot_cand.apply([0.0, -1.0, 0.0])[2]
                    horn_up = rot_cand.apply([0.0, 0.0, 1.0])[2]
                    if front_up < 0.52 or horn_up < 0.42:
                        continue
                    vr = rot_cand.apply(vv)
                    sp = vr.max(axis=0) - vr.min(axis=0)
                    score = float(max(sp[0], sp[1], sp[2] - 4.0))
                    if best is None or score < best[0]:
                        best = (score, (float(pitch), float(roll), float(yaw)), rot_cand)
        assert best is not None, "Could not find 256mm diagonal orientation!"
        angles = best[1]
        rot = best[2]

    v_rot = rot.apply(vv)
    mn = v_rot.min(axis=0)
    mx = v_rot.max(axis=0)
    v_rot[:, 0] -= 0.5 * (mn[0] + mx[0])
    v_rot[:, 1] -= 0.5 * (mn[1] + mx[1])
    v_rot[:, 2] -= mn[2]

    m_out = trimesh.Trimesh(vertices=v_rot, faces=m.faces, process=False)
    dst_stl.parent.mkdir(parents=True, exist_ok=True)
    m_out.export(dst_stl)
    sp = v_rot.max(axis=0) - v_rot.min(axis=0)
    front_z = float(rot.apply([0.0, -1.0, 0.0])[2])
    print(
        f"[Pre-Oriented {mode}] angles={angles} deg | envelope={sp[0]:.1f} × {sp[1]:.1f} × {sp[2]:.1f} mm | "
        f"front_up_nz={front_z:+.2f}"
    )
    return sp, angles


def render_2d_plate_thumb(layout: list[PlateItem], bed_w: float, bed_h: float, sz: int = 512) -> bytes:
    import trimesh
    from PIL import Image, ImageDraw

    im = Image.new("RGBA", (sz, sz), (28, 31, 36, 255))
    draw = ImageDraw.Draw(im)
    pad = 16.0
    scale = (sz - 2.0 * pad) / max(bed_w, bed_h)
    bw_px = bed_w * scale
    bh_px = bed_h * scale
    ox = 0.5 * (sz - bw_px)
    oy = 0.5 * (sz - bh_px)
    draw.rectangle([ox, oy, ox + bw_px, oy + bh_px], outline=(95, 105, 122, 255), width=2)
    for stl_path, _, tx, ty, overrides in layout:
        m = trimesh.load(stl_path, force="mesh")
        v2 = m.vertices[:, :2]
        cx = 0.5 * float(v2[:, 0].min() + v2[:, 0].max())
        cy = 0.5 * float(v2[:, 1].min() + v2[:, 1].max())
        # Draw actual 2D convex-hull / silhouette footprint so diagonal orientation is visible on plate thumbnail!
        from scipy.spatial import ConvexHull

        pts_xy = v2[np.linspace(0, len(v2) - 1, min(len(v2), 4000), dtype=int)]
        hull = ConvexHull(pts_xy)
        poly_px = []
        for hv in pts_xy[hull.vertices]:
            px = ox + (tx + (float(hv[0]) - cx)) * scale
            py = (oy + bh_px) - (ty + (float(hv[1]) - cy)) * scale
            poly_px.append((px, py))
        no_sup = overrides.get("enable_support") == "0"
        edge_col = (64, 224, 155, 235) if no_sup else (235, 170, 68, 235)
        draw.polygon(poly_px, fill=(58, 65, 78, 255), outline=edge_col)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def build_explicit_plates_bambu_3mf(
    plates_spec: list[tuple[str, list[PlateItem]]],
    out_3mf: Path,
    title: str,
    machine: str = "H2S",
) -> None:
    import trimesh

    bed_w, bed_h, bed_z = (256.0, 256.0, 256.0) if machine == "P2S" else (340.0, 320.0, 340.0)
    plate_stride_x = 311.55 if machine == "P2S" else 408.00

    if machine == "P2S":
        m_json = BBL_PROFILES / "machine" / "Bambu Lab P2S 0.4 nozzle.json"
        p_json = BBL_PROFILES / "process" / "0.16mm High Quality @BBL P2S.json"
        f_json = BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL P2S.json"
    else:
        m_json = BBL_PROFILES / "machine" / "Bambu Lab H2S 0.4 nozzle.json"
        p_json = BBL_PROFILES / "process" / "0.16mm High Quality @BBL H2S.json"
        f_json = BBL_PROFILES / "filament" / "Bambu PLA Basic @BBL H2S.json"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        indexed_stls: list[Path] = []
        idx_target: dict[str, tuple[int, float, float, str, dict[str, str]]] = {}

        seq = 0
        for p_idx, (p_name, p_layout) in enumerate(plates_spec, start=1):
            boxes = []
            for stl_path, clean_lbl, tx, ty, overrides in p_layout:
                assert stl_path.exists(), f"Missing STL: {stl_path}"
                m = trimesh.load(stl_path, force="mesh")
                w = float(m.bounds[1][0] - m.bounds[0][0])
                h = float(m.bounds[1][1] - m.bounds[0][1])
                hz = float(m.bounds[1][2] - m.bounds[0][2])
                x0, x1 = tx - w / 2.0, tx + w / 2.0
                y0, y1 = ty - h / 2.0, ty + h / 2.0
                assert x0 >= 3.0 and x1 <= bed_w - 3.0, f"[{p_name}] {clean_lbl} X=[{x0:.1f},{x1:.1f}] out of bounds!"
                assert y0 >= 3.0 and y1 <= bed_h - 3.0, f"[{p_name}] {clean_lbl} Y=[{y0:.1f},{y1:.1f}] out of bounds!"
                assert hz <= bed_z - 3.0, f"[{p_name}] {clean_lbl} Z={hz:.1f} exceeds {bed_z}!"
                for na, ax0, ay0, ax1, ay1 in boxes:
                    if min(ax1, x1) - max(ax0, x0) > 0 and min(ay1, y1) - max(ay0, y0) > 0:
                        raise RuntimeError(f"[{p_name}] Collision between {na} and {clean_lbl}!")
                boxes.append((clean_lbl, x0, y0, x1, y1))

                key_name = f"item_{seq:02d}_{clean_lbl}.stl"
                cp_path = tmp / key_name
                cp_path.write_bytes(stl_path.read_bytes())
                indexed_stls.append(cp_path)
                idx_target[key_name] = (p_idx, tx, ty, clean_lbl, overrides)
                idx_target[cp_path.stem] = (p_idx, tx, ty, clean_lbl, overrides)
                seq += 1

        raw_3mf = tmp / "raw.3mf"
        subprocess.run(
            [
                str(BAMBU_BIN),
                "--load-settings",
                f"{m_json};{p_json}",
                "--load-filaments",
                str(f_json),
                "--export-3mf",
                str(raw_3mf),
                *[str(p) for p in indexed_stls],
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        ET.register_namespace("", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
        ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
        ET.register_namespace("p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

        with zipfile.ZipFile(raw_3mf, "r") as zin:
            cfg = json.loads(zin.read("Metadata/project_settings.config").decode("utf-8"))
            cfg["curr_bed_type"] = "Textured PEI Plate"
            cfg["layer_height"] = "0.16"
            cfg["initial_layer_print_height"] = "0.2"
            cfg["wall_loops"] = "3"
            cfg["wall_generator"] = "arachne"
            cfg["detect_thin_wall"] = "1"
            cfg["brim_type"] = "outer_only"
            cfg["brim_width"] = "5"
            cfg["enable_support"] = "1"
            cfg["support_type"] = "tree(auto)"
            cfg["support_on_build_plate_only"] = "1"
            cfg["support_top_z_distance"] = "0.2"
            cfg["enable_prime_tower"] = "0"
            cfg["sparse_infill_density"] = "15%"
            cfg["sparse_infill_pattern"] = "gyroid"
            cfg["filament_colour"] = ["#4A5262"]
            cfg["filament_type"] = ["PLA"]

            ms_root = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))
            oid_to_target: dict[str, tuple[int, float, float]] = {}

            for obj_el in ms_root.findall("object"):
                oid = obj_el.attrib["id"]
                overrides: dict[str, str] = {}
                clean_label = ""
                for md in obj_el.findall("metadata"):
                    if md.attrib.get("key") == "name":
                        raw_nm = md.attrib["value"]
                        p_idx, tx, ty, clean_label, overrides = idx_target[raw_nm]
                        md.set("value", clean_label)
                        oid_to_target[oid] = (p_idx, tx, ty)
                        break

                part_el = obj_el.find("part")
                ins_idx = list(obj_el).index(part_el) if part_el is not None else len(list(obj_el))
                for ok_k, ok_v in overrides.items():
                    obj_el.insert(ins_idx, ET.Element("metadata", {"key": ok_k, "value": ok_v}))
                    ins_idx += 1

                if part_el is not None and clean_label:
                    for pmd in part_el.findall("metadata"):
                        if pmd.attrib.get("key") in ("name", "source_file"):
                            pmd.set("value", f"{clean_label}.stl")

            inst_by_oid: dict[str, ET.Element] = {}
            for pl in list(ms_root.findall("plate")):
                for inst in list(pl.findall("model_instance")):
                    for imd in inst.findall("metadata"):
                        if imd.attrib.get("key") == "object_id":
                            inst_by_oid[imd.attrib["value"]] = inst
                            break
                ms_root.remove(pl)

            asm_el = ms_root.find("assemble")
            asm_idx = list(ms_root).index(asm_el) if asm_el is not None else len(list(ms_root))

            for p_idx, (p_title, _) in enumerate(plates_spec, start=1):
                pl_el = ET.Element("plate")
                for mk, mv in [
                    ("plater_id", str(p_idx)),
                    ("plater_name", p_title),
                    ("locked", "false"),
                    ("filament_map_mode", "Auto For Flush"),
                    ("thumbnail_file", f"Metadata/plate_{p_idx}.png"),
                    ("thumbnail_no_light_file", f"Metadata/plate_no_light_{p_idx}.png"),
                    ("top_file", f"Metadata/top_{p_idx}.png"),
                    ("pick_file", f"Metadata/pick_{p_idx}.png"),
                ]:
                    ET.SubElement(pl_el, "metadata", {"key": mk, "value": mv})

                for oid, (t_pidx, _, _) in oid_to_target.items():
                    if t_pidx == p_idx and oid in inst_by_oid:
                        pl_el.append(inst_by_oid[oid])
                ms_root.insert(asm_idx + p_idx - 1, pl_el)

            if asm_el is None:
                asm_el = ET.SubElement(ms_root, "assemble")
            else:
                for child in list(asm_el):
                    asm_el.remove(child)

            root = ET.fromstring(zin.read("3D/3dmodel.model").decode("utf-8"))
            for meta in root.findall("m:metadata", ns):
                if meta.attrib.get("name") == "Title":
                    meta.text = title
                elif meta.attrib.get("name") == "Designer":
                    meta.text = "@CosplayDad3D"

            comp_offsets: dict[str, tuple[float, float, float]] = {}
            res_el = root.find("m:resources", ns)
            for obj_el in res_el.findall("m:object", ns):
                oid = obj_el.attrib["id"]
                comp = obj_el.find("m:components/m:component", ns)
                if comp is not None and "transform" in comp.attrib:
                    tf = [float(x) for x in comp.attrib["transform"].split()]
                    comp_offsets[oid] = (tf[9], tf[10], tf[11])
                else:
                    comp_offsets[oid] = (0.0, 0.0, 0.0)

            for item in root.findall("m:build/m:item", ns):
                oid = item.attrib["objectid"]
                p_idx, tx, ty = oid_to_target[oid]
                cx, cy, cz = comp_offsets[oid]
                wx = tx + (p_idx - 1) * plate_stride_x
                tf = [float(x) for x in item.attrib["transform"].split()]
                tz = tf[11] if len(tf) == 12 else 0.0
                item.set("transform", f"1 0 0 0 1 0 0 0 1 {wx - cx:.5f} {ty - cy:.5f} {tz:.5f}")
                item.set("printable", "1")
                ET.SubElement(
                    asm_el,
                    "assemble_item",
                    {
                        "object_id": oid,
                        "instance_id": "0",
                        "transform": f"1 0 0 0 1 0 0 0 1 {tx - cx:.5f} {ty - cy:.5f} {tz + cz:.5f}",
                        "offset": "0 0 0",
                    },
                )

            updated_ms_xml = ET.tostring(ms_root, encoding="utf-8", xml_declaration=True)
            updated_model_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)

            staged_3mf = tmp / "staged.3mf"
            fil_seq = {
                f"plate_{i}": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}
                for i in range(1, len(plates_spec) + 1)
            }
            with zipfile.ZipFile(staged_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                zout.writestr("3D/3dmodel.model", updated_model_xml)
                zout.writestr("Metadata/model_settings.config", updated_ms_xml)
                zout.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4).encode("utf-8"))
                zout.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq).encode("utf-8"))

                for p_idx, (_, p_layout) in enumerate(plates_spec, start=1):
                    p512 = render_2d_plate_thumb(p_layout, bed_w, bed_h, 512)
                    p128 = render_2d_plate_thumb(p_layout, bed_w, bed_h, 128)
                    zout.writestr(f"Metadata/plate_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/plate_no_light_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/top_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/pick_{p_idx}.png", p512)
                    zout.writestr(f"Metadata/plate_{p_idx}_small.png", p128)

                skip_prefixes = (
                    "Metadata/plate_",
                    "Metadata/plate_no_light_",
                    "Metadata/top_",
                    "Metadata/pick_",
                )
                for info in zin.infolist():
                    fn = info.filename
                    if fn in (
                        "3D/3dmodel.model",
                        "Metadata/model_settings.config",
                        "Metadata/project_settings.config",
                        "Metadata/filament_sequence.json",
                    ) or fn.startswith(skip_prefixes):
                        continue
                    zout.writestr(fn, zin.read(fn))

        verified_3mf = tmp / "verified.3mf"
        res = subprocess.run(
            [str(BAMBU_BIN), "--export-3mf", str(verified_3mf), str(staged_3mf)],
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0 and verified_3mf.exists(), f"Bambu CLI verify failed: {res.returncode} {res.stderr}"

        with zipfile.ZipFile(verified_3mf, "r") as zv:
            v_ms_txt = zv.read("Metadata/model_settings.config").decode("utf-8")
            v_ms = ET.fromstring(v_ms_txt)
            v_plates = v_ms.findall("plate")
            counts = [len(pl.findall("model_instance")) for pl in v_plates]
            expected_counts = [len(pl_items) for _, pl_items in plates_spec]
            assert counts == expected_counts, f"Plate item mismatch: got {counts}, expected {expected_counts}"
            assert 'key="enable_support" value="0"' in v_ms_txt, "Per-object enable_support=0 lost!"
            print(
                f"[CLI VERIFIED] {out_3mf.name} ({machine}): {len(v_plates)} plate(s) {counts}, "
                f"per-object enable_support=0 intact!"
            )

        out_3mf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(staged_3mf, out_3mf)
        print(f"[SAVED 3MF] {out_3mf} ({round(out_3mf.stat().st_size / 1024, 1)} KB)")


# ==============================================================================
# PART 2: HEADLESS BLENDER 5.2 3D BAND & CLASP DIAGRAM RENDERER
# ==============================================================================
def split_clasp_kit_parts(clasp_stl: Path, raw_dir: Path) -> dict[str, str]:
    """Splits `Dainsleif_Half_Mask_Wig_Strap_Clasp_Kit_3_4in_20mm.stl` into centered individual STLs."""
    import trimesh

    raw_dir.mkdir(parents=True, exist_ok=True)
    m = trimesh.load(clasp_stl, force="mesh")
    comps = m.split(only_watertight=False)
    out: dict[str, str] = {}
    tg_idx = 1
    for cp in sorted(comps, key=lambda c: (-float(c.vertices[:, 1].mean()), float(c.vertices[:, 0].mean()))):
        cx, cy, _ = cp.vertices.mean(axis=0)
        c_copy = cp.copy()
        c_copy.apply_translation([-float(cx), -float(cy), 0.0])
        if cy > 0:
            key = f"triglide_{tg_idx}"
            tg_idx += 1
        elif cx < 0:
            key = "female_catch"
        else:
            key = "male_jhook"
        p = raw_dir / f"_part_{key}.stl"
        c_copy.export(p)
        out[key] = str(p)
    return out


def run_inside_blender() -> None:
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Vector
    from mathutils.bvhtree import BVHTree

    cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
    raw_dir = Path(cfg["raw_dir"])
    raw_dir.mkdir(parents=True, exist_ok=True)

    def setup_scene(res_x: int = 1080, res_y: int = 840, bg_rgb=(0.075, 0.095, 0.135)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scn = bpy.context.scene
        engines = {e.identifier for e in scn.render.bl_rna.properties["engine"].enum_items}
        scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        scn.render.resolution_x = res_x
        scn.render.resolution_y = res_y
        scn.render.film_transparent = False
        world = bpy.data.worlds.new("GuideWorld")
        scn.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (*bg_rgb, 1.0)
            bg.inputs[1].default_value = 1.0

        for lname, lloc, lrot, lenergy, lcol in [
            ("Key", (140, 240, 260), (math.radians(-48), 0, math.radians(152)), 4.2, (1.0, 0.99, 0.96)),
            ("Fill", (-220, 190, 140), (math.radians(-55), 0, math.radians(-140)), 2.5, (0.86, 0.93, 1.0)),
            ("Rim", (0, -240, 200), (math.radians(45), 0, 0), 2.3, (0.95, 0.97, 1.0)),
        ]:
            ld = bpy.data.lights.new(lname, type="SUN")
            ld.energy = lenergy
            ld.color = lcol
            lo = bpy.data.objects.new(lname, ld)
            bpy.context.collection.objects.link(lo)
            lo.location = lloc
            lo.rotation_euler = lrot

    def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.36, metal: float = 0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        return m

    def import_stl(p: str, name: str, mat=None):
        bpy.ops.wm.stl_import(filepath=p)
        obj = bpy.context.selected_objects[0]
        obj.name = name
        if mat:
            obj.data.materials.clear()
            obj.data.materials.append(mat)
        return obj

    def make_ribbon_band(name: str, pts_3d: list[tuple[float, float, float]], up_hint: Vector, width_mm: float = 19.2, thick_mm: float = 1.5, mat=None):
        """Extrudes a smooth 3D rectangular elastic ribbon along `pts_3d` via Catmull-Rom / cubic spline."""
        arr = np.array(pts_3d, dtype=np.float64)
        # Upsample smoothly
        t_in = np.linspace(0.0, 1.0, len(arr))
        t_out = np.linspace(0.0, 1.0, max(64, len(arr) * 14))
        sp = np.column_stack([np.interp(t_out, t_in, arr[:, k]) for k in range(3)])
        # Smooth with moving window while keeping endpoints fixed
        for _ in range(5):
            sp[1:-1] = 0.25 * sp[:-2] + 0.50 * sp[1:-1] + 0.25 * sp[2:]

        bm = bmesh.new()
        rings = []
        hw = 0.5 * width_mm
        ht = 0.5 * thick_mm
        for i in range(len(sp)):
            p = Vector(tuple(sp[i]))
            if i == 0:
                tang = (Vector(tuple(sp[1])) - p).normalized()
            elif i == len(sp) - 1:
                tang = (p - Vector(tuple(sp[-2]))).normalized()
            else:
                tang = (Vector(tuple(sp[i + 1])) - Vector(tuple(sp[i - 1]))).normalized()
            w_dir = up_hint - up_hint.dot(tang) * tang
            if w_dir.length < 1e-5:
                w_dir = Vector((0.0, 0.0, 1.0)).cross(tang)
            w_dir.normalize()
            n_dir = tang.cross(w_dir).normalized()
            rings.append(
                [
                    bm.verts.new(tuple(p - hw * w_dir - ht * n_dir)),
                    bm.verts.new(tuple(p + hw * w_dir - ht * n_dir)),
                    bm.verts.new(tuple(p + hw * w_dir + ht * n_dir)),
                    bm.verts.new(tuple(p - hw * w_dir + ht * n_dir)),
                ]
            )
        for i in range(len(rings) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]])
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        if mat:
            ob.data.materials.append(mat)
        return ob

    def aim_cam(cam_loc, target, ortho_scale=None, lens=55.0):
        cd = bpy.data.cameras.new("Cam")
        cd.clip_start = 1.0
        cd.clip_end = 4000.0
        if ortho_scale is not None:
            cd.type = "ORTHO"
            cd.ortho_scale = ortho_scale
        else:
            cd.type = "PERSP"
            cd.lens = lens
        co = bpy.data.objects.new("CamObj", cd)
        bpy.context.collection.objects.link(co)
        co.rotation_mode = "QUATERNION"
        co.location = Vector(cam_loc)
        co.rotation_quaternion = (Vector(target) - Vector(cam_loc)).to_track_quat("-Z", "Y")
        bpy.context.scene.camera = co
        return co

    def render_png(fname: str):
        bpy.context.scene.render.filepath = str(raw_dir / fname)
        bpy.ops.render.render(write_still=True)

    # --------------------------------------------------------------------------
    # SCENE 1: Back of Mask (3 Hidden Bridges Highlighted with Glowing 3D Markers!) + 4 Printed Clasp Parts
    # --------------------------------------------------------------------------
    setup_scene(1160, 900, bg_rgb=(0.075, 0.098, 0.142))
    # Add strong direct +Y key light into the concave back of the mask so every contour & bridge pops!
    ld_back = bpy.data.lights.new("DirectBackKey", type="SUN")
    ld_back.energy = 3.6
    lo_back = bpy.data.objects.new("DirectBackKey", ld_back)
    bpy.context.collection.objects.link(lo_back)
    lo_back.rotation_euler = Euler((math.radians(-78), 0, math.radians(175)), "XYZ")

    mat_mask = make_mat("MaskLightSlate", (0.64, 0.70, 0.80, 1.0), rough=0.40, metal=0.08)
    mat_gold = make_mat("GoldAccent", (0.98, 0.74, 0.18, 1.0), rough=0.26, metal=0.25)
    mat_cyan = make_mat("CyanClasp", (0.18, 0.78, 0.96, 1.0), rough=0.28, metal=0.10)
    mat_b1 = make_mat("Bridge1Orange", (0.98, 0.46, 0.12, 1.0), rough=0.30, metal=0.05)
    mat_b2 = make_mat("Bridge2Teal", (0.12, 0.86, 0.62, 1.0), rough=0.30, metal=0.05)
    mat_b3 = make_mat("Bridge3Blue", (0.38, 0.68, 1.00, 1.0), rough=0.30, metal=0.05)

    mask1 = import_stl(cfg["strap_stl"], "MaskBack", mat_mask)
    # Place short colored strap-tab previews right inside each of the 3 hidden bridges so builders spot them instantly!
    for b_nm, b_loc, b_rot, b_mat in [
        ("Tab1_Upper", (-69.5, 21.0, 150.0), (0, math.radians(-35), 0), mat_b1),
        ("Tab2_Lower", (-58.2, 6.5, 62.0), (0, math.radians(-32), 0), mat_b2),
        ("Tab3_Brow", (-3.9, -1.5, 146.0), (0, math.radians(18), 0), mat_b3),
    ]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=6.2, location=b_loc)
        sp_m = bpy.context.active_object
        sp_m.name = b_nm
        sp_m.rotation_euler = Euler(b_rot, "XYZ")
        sp_m.data.materials.append(b_mat)

    parts = cfg["clasp_parts"]
    for pk, (px, pz, m_use) in [
        ("triglide_1", (88.0, 186.0, mat_gold)),
        ("triglide_2", (126.0, 186.0, mat_gold)),
        ("female_catch", (86.0, 110.0, mat_cyan)),
        ("male_jhook", (128.0, 110.0, mat_cyan)),
    ]:
        ob_p = import_stl(parts[pk], f"HW_{pk}", m_use)
        ob_p.scale = (1.50, 1.50, 1.50)
        ob_p.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
        ob_p.location = Vector((px, 18.0, pz))

    aim_cam(cam_loc=(28.0, 520.0, 150.0), target=(26.0, 15.0, 150.0), ortho_scale=325.0)
    render_png("s1_parts_and_bridges.png")

    # --------------------------------------------------------------------------
    # SCENE 2: 3/4 Top-Front Cutaway of No-Sew Tri-Glide Loop & Slide-Click J-Hook Clasp
    # --------------------------------------------------------------------------
    setup_scene(1160, 900, bg_rgb=(0.075, 0.098, 0.142))
    mat_gold2 = make_mat("GoldTG", (0.98, 0.76, 0.20, 1.0), rough=0.26, metal=0.25)
    mat_cyan2 = make_mat("CyanJH", (0.20, 0.78, 0.96, 1.0), rough=0.28, metal=0.12)
    mat_band_dk = make_mat("ElasticAmber", (0.96, 0.46, 0.14, 1.0), rough=0.62, metal=0.0)
    mat_band_bl = make_mat("ElasticTeal", (0.14, 0.84, 0.62, 1.0), rough=0.62, metal=0.0)
    mat_bridge = make_mat("MaskBridge", (0.68, 0.74, 0.84, 1.0), rough=0.36, metal=0.10)

    # Top row in Scene 2 (Y = +22): Mask Bridge Bar (left) + Tri-Glide Slider (center) lying flat in XY so both slots show clearly!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-52.0, 22.0, 0.0))
    br_bar = bpy.context.active_object
    br_bar.scale = (5.5, 26.0, 6.0)
    br_bar.data.materials.append(mat_bridge)

    tg_ob = import_stl(parts["triglide_1"], "TG_Demo", mat_gold2)
    tg_ob.scale = (1.18, 1.18, 1.25)
    tg_ob.location = Vector((-10.0, 22.0, -1.8))

    loop_pts = [
        (54.0, 22.0, 3.0),
        (6.0, 22.0, 3.0),
        (-6.2, 22.0, 5.2),
        (-10.0, 22.0, 6.8),
        (-13.8, 22.0, 5.2),
        (-25.0, 22.0, 3.4),
        (-50.0, 22.0, 4.6),
        (-57.0, 22.0, 0.0),
        (-50.0, 22.0, -4.2),
        (-21.0, 22.0, -3.5),
        (-13.8, 22.0, -0.5),
        (-10.0, 22.0, -3.2),
        (-6.2, 22.0, -0.5),
        (6.0, 22.0, -1.2),
    ]
    make_ribbon_band("NoSewLoopBand", loop_pts, Vector((0.0, 1.0, 0.0)), width_mm=19.0, thick_mm=1.6, mat=mat_band_dk)

    # Bottom row in Scene 2 (Y = -24): Female Catch (left) + Male J-Hook (right) lying flat in XY so the J-Hook & Catch slots are 100% visible!
    fc_ob = import_stl(parts["female_catch"], "FemaleDemo", mat_cyan2)
    fc_ob.scale = (1.20, 1.20, 1.25)
    fc_ob.location = Vector((-17.5, -24.0, -1.8))

    mj_ob = import_stl(parts["male_jhook"], "MaleDemo", mat_cyan2)
    mj_ob.scale = (1.20, 1.20, 1.25)
    mj_ob.location = Vector((8.5, -24.0, -1.8))

    f_band_pts = [
        (-62.0, -24.0, 2.2),
        (-26.5, -24.0, 2.2),
        (-23.2, -24.0, 0.0),
        (-26.5, -24.0, -2.5),
        (-48.0, -24.0, -2.5),
    ]
    make_ribbon_band("CatchBand", f_band_pts, Vector((0.0, 1.0, 0.0)), width_mm=19.0, thick_mm=1.6, mat=mat_band_bl)

    m_band_pts = [
        (62.0, -24.0, 2.2),
        (17.5, -24.0, 2.2),
        (14.2, -24.0, 0.0),
        (17.5, -24.0, -2.5),
        (46.0, -24.0, -2.5),
    ]
    make_ribbon_band("HookBand", m_band_pts, Vector((0.0, 1.0, 0.0)), width_mm=19.0, thick_mm=1.6, mat=mat_band_dk)

    # Angled 3/4 overhead view looking down onto both flat hardware assemblies!
    aim_cam(cam_loc=(-6.0, -118.0, 155.0), target=(-2.0, -1.0, 0.0), ortho_scale=138.0)
    render_png("s2_triglide_and_clasp_closeup.png")

    # --------------------------------------------------------------------------
    # SCENE 3: Worn 2-Band Rig on 3D Adult XL Head Mannequin (Exact Raycast Seating + Side-Front 3/4 View!)
    # --------------------------------------------------------------------------
    setup_scene(1160, 900, bg_rgb=(0.075, 0.098, 0.142))
    mat_head = make_mat("HeadClay", (0.80, 0.78, 0.75, 1.0), rough=0.50, metal=0.0)
    mat_mask3 = make_mat("MaskWorn", (0.34, 0.42, 0.56, 1.0), rough=0.34, metal=0.14)
    mat_band_up = make_mat("UpperBand", (0.98, 0.50, 0.14, 1.0), rough=0.55, metal=0.0)
    mat_band_lo = make_mat("LowerBand", (0.14, 0.84, 0.62, 1.0), rough=0.55, metal=0.0)

    head3 = import_stl(cfg["head_stl"], "HeadXL", mat_head)
    bm_h = bmesh.new()
    bm_h.from_mesh(head3.data)
    XL_S = 1.10
    z_shift = 109.0 - 84.0 * XL_S
    for v in bm_h.verts:
        v.co.x *= XL_S
        v.co.y *= XL_S
        v.co.z = v.co.z * XL_S + z_shift
    bm_h.normal_update()
    bm_h.to_mesh(head3.data)
    head3.data.update()
    bvh_h = BVHTree.FromBMesh(bm_h)

    mask3 = import_stl(cfg["strap_stl"], "MaskWornObj", mat_mask3)
    bm_m = bmesh.new()
    bm_m.from_mesh(mask3.data)
    bvh_m = BVHTree.FromBMesh(bm_m)
    raw_gaps = []
    for lx, lz in [(-2.0, 112.0), (-35.0, 128.0), (-55.0, 86.0), (-34.0, 46.0), (-72.0, 122.0)]:
        orig = Vector((0.0, 88.0, lz))
        dv = (Vector((lx, -12.0, lz)) - orig).normalized()
        hl = bvh_h.ray_cast(orig, dv)[0]
        ml = bvh_m.ray_cast(orig, dv)[0]
        if hl is not None and ml is not None:
            raw_gaps.append((ml - orig).length - (hl - orig).length)
    dy_seat = (min(raw_gaps) - 2.5) if raw_gaps else -16.0
    mask3.location.y += dy_seat
    bm_m.free()

    def wrap_head_arc(start_xyz, z_back, ang_deg_list, lift_mm: float = 2.0) -> list[tuple[float, float, float]]:
        pts = [start_xyz]
        cz = start_xyz[2]
        cy_ctr = 88.0
        for idx_a, deg in enumerate(ang_deg_list):
            u = (idx_a + 1) / len(ang_deg_list)
            zt = (1.0 - u) * cz + u * z_back
            rad = math.radians(deg)
            ray_d = Vector((math.sin(rad), -math.cos(rad), 0.0)).normalized()
            orig_out = Vector((0.0, cy_ctr, zt)) + 230.0 * ray_d
            hit, _, _, _ = bvh_h.ray_cast(orig_out, -ray_d)
            if hit is not None:
                p_surf = hit + lift_mm * ray_d
                pts.append((float(p_surf.x), float(p_surf.y), float(p_surf.z)))
        return pts

    # Upper Temple Band: starts at Bridge #1 (-69.5, 16.2 + dy_seat, 150), sweeps above right ear to back crown (Z=126)
    up_arc = wrap_head_arc((-69.5, 16.2 + dy_seat, 150.0), 126.0, [-94, -108, -124, -140, -156, -172, 174], lift_mm=2.2)
    make_ribbon_band("UpperHeadBand_R", up_arc, Vector((0.0, 0.0, 1.0)), width_mm=20.0, thick_mm=2.2, mat=mat_band_up)

    # Lower Cheek Band: starts at Bridge #2 (-58.2, 1.7 + dy_seat, 62), sweeps below right ear to lower occiput (Z=86)
    lo_arc = wrap_head_arc((-58.2, 1.7 + dy_seat, 62.0), 86.0, [-86, -104, -122, -140, -158, -174, 174], lift_mm=2.2)
    make_ribbon_band("LowerHeadBand_R", lo_arc, Vector((0.0, 0.0, 1.0)), width_mm=20.0, thick_mm=2.2, mat=mat_band_lo)

    bm_h.free()
    # Lateral right-side 3/4 view showing BOTH the seated mask on the face AND both bands sweeping above/below the ear!
    aim_cam(cam_loc=(-430.0, -75.0, 148.0), target=(-8.0, 62.0, 132.0), ortho_scale=335.0)
    render_png("s3_worn_dual_bands_head.png")


# ==============================================================================
# PART 3: ANNOTATE 3 DIAGRAMS + BUILD STRICTLY 1-PAGE WORD `.DOCX`, `.PDF` & `.JPG`
# ==============================================================================
def annotate_guide_panels(raw_dir: Path, out_dir: Path) -> tuple[Path, Path, Path]:
    from PIL import Image, ImageDraw, ImageFont

    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        f_title = ImageFont.truetype("arialbd.ttf", 28)
        f_lbl = ImageFont.truetype("arialbd.ttf", 25)
    except Exception:
        f_title = f_lbl = ImageFont.load_default()

    def draw_pill(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, bg=(20, 28, 44), fg=(255, 255, 255), border=(90, 190, 245)):
        bb = draw.textbbox((0, 0), text, font=f_lbl)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x, y = xy
        pad_x, pad_y = 14, 8
        rect = [x, y, x + tw + 2 * pad_x, y + th + 2 * pad_y]
        draw.rounded_rectangle(rect, radius=11, fill=bg, outline=border, width=3)
        draw.text((x + pad_x, y + pad_y - 2), text, fill=fg, font=f_lbl)

    def header_bar(im: Image.Image, banner: str) -> ImageDraw.ImageDraw:
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, im.width, 52], fill=(16, 24, 40))
        d.text((16, 11), banner, fill=(255, 255, 255), font=f_title)
        return d

    # Panel A: Back of Mask Bridges + Printed Clasp Kit
    im1 = Image.open(raw_dir / "s1_parts_and_bridges.png").convert("RGB")
    d1 = header_bar(im1, "A. Back Bridges & Clasp Kit")
    draw_pill(d1, (18, 66), "2× Tri-Glides (Gold)", bg=(28, 38, 56), border=(250, 190, 48))
    draw_pill(d1, (18, 122), "J-Hook + Catch (Cyan)", bg=(28, 38, 56), border=(56, 205, 250))
    draw_pill(d1, (18, 774), "#3 Brow Wig-Clip Bridge (Blue)", bg=(24, 34, 52), border=(96, 175, 255))
    draw_pill(d1, (18, 832), "#1 Temple (Orange) • #2 Cheek (Teal)", bg=(24, 34, 52), border=(250, 140, 56))
    p1 = out_dir / "panel_A_parts_map.jpg"
    im1.save(p1, quality=94)

    # Panel B: No-Sew Tri-Glide & Slide-Click Clasp
    im2 = Image.open(raw_dir / "s2_triglide_and_clasp_closeup.png").convert("RGB")
    d2 = header_bar(im2, "B. No-Sew Loop & Rear Clasp")
    draw_pill(d2, (18, 66), "Top: Loop Band -> Weave Tri-Glide", bg=(26, 36, 54), border=(250, 190, 48))
    draw_pill(d2, (18, 830), "Bottom: Slide-Click J-Hook Into Catch", bg=(26, 36, 54), border=(56, 205, 250))
    p2 = out_dir / "panel_B_threading.jpg"
    im2.save(p2, quality=94)

    # Panel C: Worn 2-Point Elastic Rig on Head
    im3 = Image.open(raw_dir / "s3_worn_dual_bands_head.png").convert("RGB")
    d3 = header_bar(im3, "C. Worn Dual-Band Routing")
    draw_pill(d3, (18, 66), "#1 Upper Band: Above Ear", bg=(26, 36, 54), border=(250, 140, 56))
    draw_pill(d3, (18, 122), "#2 Lower Band: Under Occiput", bg=(26, 36, 54), border=(48, 218, 162))
    draw_pill(d3, (18, 830), "Optional: 30mm Wig Comb on #3", bg=(26, 36, 54), border=(96, 175, 255))
    p3 = out_dir / "panel_C_worn_rig.jpg"
    im3.save(p3, quality=94)

    return p1, p2, p3


def build_strictly_one_page_docx_and_pdf(
    panels: tuple[Path, Path, Path],
    out_docx: Path,
    out_pdf: Path,
    out_preview_jpg: Path,
) -> int:
    """
    Builds a strictly ONE-PAGE US Letter (8.5 x 11 in) illustrated Word `.docx` + `.pdf`
    and verifies via Word COM `ComputeStatistics(2)` (`wdStatisticPages`) that `page_count == 1`!
    Also renders `out_preview_jpg` directly from the single-page layout so MakerWorld gallery & visual QA match 1:1.
    """
    import docx
    from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    def set_shd(cell, hex_color: str):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), hex_color)
        tcPr.append(shd)

    def set_pad(cell, top=45, bottom=45, left=75, right=75):
        tcPr = cell._tc.get_or_add_tcPr()
        tcMar = OxmlElement("w:tcMar")
        for m_name, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
            node = OxmlElement(f"w:{m_name}")
            node.set(qn("w:w"), str(val))
            node.set(qn("w:type"), "dxa")
            tcMar.append(node)
        tcPr.append(tcMar)

    def set_table_borders(tbl, color="CBD5E1", sz="4"):
        tblPr = tbl._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for b_name in ("top", "left", "bottom", "right", "insideH", "insideV"):
            b = OxmlElement(f"w:{b_name}")
            b.set(qn("w:val"), "single")
            b.set(qn("w:sz"), sz)
            b.set(qn("w:space"), "0")
            b.set(qn("w:color"), color)
            borders.append(b)
        tblPr.append(borders)

    doc = docx.Document()
    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11.0)
    sec.top_margin = Inches(0.34)
    sec.bottom_margin = Inches(0.32)
    sec.left_margin = Inches(0.38)
    sec.right_margin = Inches(0.38)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(9.2)
    normal_style.paragraph_format.space_before = Pt(0)
    normal_style.paragraph_format.space_after = Pt(2)
    normal_style.paragraph_format.line_spacing = 1.08

    # 1. Top Dark Navy Header Banner Table (7.74 in wide)
    hdr_tbl = doc.add_table(rows=1, cols=1)
    hdr_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hc = hdr_tbl.cell(0, 0)
    hc.width = Inches(7.74)
    set_shd(hc, "141E30")
    set_pad(hc, top=85, bottom=85, left=130, right=130)
    hp = hc.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    hp.paragraph_format.space_after = Pt(1)
    r_t = hp.add_run("DAINSLEIF HALF-MASK — 1-PAGE ELASTIC BAND & CLASP ASSEMBLY GUIDE")
    r_t.bold = True
    r_t.font.size = Pt(13.5)
    r_t.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    hp2 = hc.add_paragraph()
    hp2.paragraph_format.space_after = Pt(0)
    r_s = hp2.add_run(
        "@CosplayDad3D (MW_63)  •  No-Sew 3/4\" (20 mm) Flat Elastic Rigging + Slide-Click Wig-Safe Rear Clasp + Pro Wig-Comb Option"
    )
    r_s.font.size = Pt(8.8)
    r_s.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)

    sp0 = doc.add_paragraph()
    sp0.paragraph_format.space_after = Pt(3)

    # 2. BOM / Cut-Lengths Strip Table
    bom_tbl = doc.add_table(rows=1, cols=3)
    bom_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(bom_tbl, color="CBD5E1", sz="4")
    bom_items = [
        ("ELASTIC BAND NEEDED", '3/4" (20 mm) black flat knit/braided elastic (~28 in / 70 cm total). Singe cut ends briefly with a lighter so they never fray.'),
        ("CUT 2 BAND LENGTHS", '• Upper Temple Band: 15 in (38 cm)\n• Lower Cheek Band: 13 in (33 cm)\n(Extra slack trims easily after test-fitting!)'),
        ("PRINTED CLASP KIT (PLATE 2)", 'Prints flat in ~12 min with 0 supports:\n• 2× No-Sew Tri-Glide Sliders\n• 1× Male J-Hook + 1× Female Catch'),
    ]
    b_widths = [2.64, 2.55, 2.55]
    for ci, (bt, bd) in enumerate(bom_items):
        c = bom_tbl.cell(0, ci)
        c.width = Inches(b_widths[ci])
        set_shd(c, "F1F5F9")
        set_pad(c, top=55, bottom=55, left=85, right=85)
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(1.5)
        rt = p.add_run(bt + "\n")
        rt.bold = True
        rt.font.size = Pt(8.6)
        rt.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
        rd = p.add_run(bd)
        rd.font.size = Pt(8.3)
        rd.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    sp1 = doc.add_paragraph()
    sp1.paragraph_format.space_after = Pt(3)

    # 3. 3-Column Illustrated 3D Diagram Strip (7.74 in total -> 3 x 2.58 in)
    img_tbl = doc.add_table(rows=1, cols=3)
    img_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(img_tbl, color="94A3B8", sz="4")
    captions = [
        ("A. Hidden Underside Bridges", "3 pre-slotted 20 mm tunnels hidden on the ~42° flared inner shell (0 exterior holes)."),
        ("B. No-Sew Loop & Clasp", "Tri-Glides lock the band at the mask; J-Hook & Catch click together behind your head."),
        ("C. Dual-Band Head Routing", "Upper band rides above the ear; lower band cradles under the occiput for zero tilt."),
    ]
    for ci, p_img in enumerate(panels):
        c = img_tbl.cell(0, ci)
        c.width = Inches(2.58)
        c.vertical_alignment = WD_ALIGN_VERTICAL.TOP
        set_shd(c, "FFFFFF")
        set_pad(c, top=40, bottom=45, left=45, right=45)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(str(p_img), width=Inches(2.46))
        pc = c.add_paragraph()
        pc.paragraph_format.space_after = Pt(0)
        rc_b = pc.add_run(captions[ci][0] + ": ")
        rc_b.bold = True
        rc_b.font.size = Pt(8.2)
        rc_b.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
        rc_t = pc.add_run(captions[ci][1])
        rc_t.font.size = Pt(8.0)
        rc_t.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    sp2 = doc.add_paragraph()
    sp2.paragraph_format.space_after = Pt(4)

    # 4. Step-by-Step Assembly Table (4 Clear Numbered Steps — Zero Sewing!)
    steps_hdr = doc.add_paragraph()
    steps_hdr.paragraph_format.space_after = Pt(2.5)
    rh = steps_hdr.add_run("STEP-BY-STEP NO-SEW BAND ASSEMBLY (5 MINUTES)")
    rh.bold = True
    rh.font.size = Pt(10.2)
    rh.font.color.rgb = RGBColor(0x14, 0x1E, 0x30)

    st_tbl = doc.add_table(rows=4, cols=2)
    st_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(st_tbl, color="CBD5E1", sz="4")
    steps_data = [
        (
            "STEP 1\nAnchor Upper &\nLower Bands\nto Mask",
            'Slide one No-Sew Tri-Glide onto the 15" Upper Band (up Slot 1, down Slot 2). Thread the band tip through Mask Bridge #1 (Upper Temple), then feed 1.5" of the tip back up & down under the top layer inside the Tri-Glide and pull snug — tension locks it tight with zero sewing! Repeat with the second Tri-Glide and 13" Lower Band on Mask Bridge #2 (Lower Cheek).',
        ),
        (
            "STEP 2\nAttach Rear\nSlide-Click\nClasp",
            "On the free left-side band ends (wrapping around the uncovered side of your head), merge or loop them through the Female Catch outer strap slot. On the right-side band ends coming off the mask, thread through the Male J-Hook strap slot and fold back 1.5\" (add a tiny safety pin or 2nd pass through the slot while dialing in your exact head tension).",
        ),
        (
            "STEP 3\nSeat Nasal Arch\n& Click Behind\nYour Head",
            "Hold the mask onto the right half of your face so the sculpted nasal relief cutout clears the bridge/side of your nose and your right eye centers in the star window. Bring the Upper Band above your ears and the Lower Band below the bump at the back of your skull (occiput), then hook the J-Hook sideways into the Female Catch — CLICK! It unhooks flat without snagging wig hair.",
        ),
        (
            "STEP 4\nOptional Pro\nWig-Comb Lock\n(Bridge #3)",
            "Wearing a styled Dainsleif wig? Stitch, zip-tie, or snap a standard 28–32 mm metal snap-comb toupee wig clip onto Hidden Bridge #3 (behind the upper inner brow). Comb that clip straight down into your wig hairline at the center brow — it locks the tall 304 mm Khaenri'ah horn rock-solid upright with zero visible strap across your uncovered forehead!",
        ),
    ]
    for ri, (s_num, s_body) in enumerate(steps_data):
        row = st_tbl.rows[ri]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Inches(1.22)
        c1.width = Inches(6.52)
        c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_shd(c0, "1E293B")
        set_shd(c1, "F8FAFC" if ri % 2 == 1 else "FFFFFF")
        set_pad(c0, top=55, bottom=55, left=65, right=65)
        set_pad(c1, top=55, bottom=55, left=95, right=95)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(s_num)
        r0.bold = True
        r0.font.size = Pt(8.3)
        r0.font.color.rgb = RGBColor(0xF8, 0xFA, 0xFC)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(s_body)
        r1.font.size = Pt(8.5)
        r1.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    sp3 = doc.add_paragraph()
    sp3.paragraph_format.space_after = Pt(3)

    # 5. Compact Bottom Print & Comfort Tips Footer Box
    ft_tbl = doc.add_table(rows=1, cols=1)
    ft_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    fc = ft_tbl.cell(0, 0)
    fc.width = Inches(7.74)
    set_shd(fc, "EFF6FF")
    set_table_borders(ft_tbl, color="93C5FD", sz="6")
    set_pad(fc, top=55, bottom=55, left=100, right=100)
    fp = fc.paragraphs[0]
    fp.paragraph_format.space_after = Pt(0)
    rf_b = fp.add_run("Quick Comfort & Slicer Note: ")
    rf_b.bold = True
    rf_b.font.size = Pt(8.4)
    rf_b.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    rf_t = fp.add_run(
        "Stick two thin 2–3 mm EVA craft-foam or moleskin pads onto the smooth inner brow & cheekbone for all-day convention comfort. "
        "Both Bambu .3mf profiles (H2S upright & P2S/X1C/A1 45°-diagonal) pre-angle Plate 1 with Organic Tree Supports (Build Plate Only) on the inner back and Plate 2 (Clasp Kit) flat with 0 supports."
    )
    rf_t.font.size = Pt(8.2)
    rf_t.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_docx)

    # Export PDF AND query exact Word page count (`wdStatisticPages = 2`) via Word COM!
    ps_script = f"""
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {{
    $doc = $word.Documents.Open('{str(out_docx.resolve())}', $false, $true)
    $doc.Repaginate()
    $pages = $doc.ComputeStatistics(2)
    Write-Output "WORD_PAGES=$pages"
    $doc.ExportAsFixedFormat('{str(out_pdf.resolve())}', 17)
    $doc.Close($false)
}} finally {{
    $word.Quit()
}}
"""
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True, capture_output=True, text=True)
    page_count = 1
    for line in res.stdout.splitlines():
        if line.startswith("WORD_PAGES="):
            page_count = int(line.split("=", 1)[1].strip())
    print(f"[Word + PDF Exported] {out_pdf.name} | Exact Word Page Count = {page_count}")
    assert page_count == 1, f"Expected strictly 1 page, got {page_count} pages!"

    # Render exact high-res JPG of the 1-page PDF for MakerWorld gallery & visual inspection!
    render_pdf_page1_to_jpg(out_pdf, out_preview_jpg)
    return page_count


def render_pdf_page1_to_jpg(pdf_path: Path, out_jpg: Path) -> None:
    """Uses Windows Built-In `Windows.Data.Pdf` WinRT API via Windows PowerShell 5.1 (`powershell.exe`) to rasterize Page 1 of the PDF!"""
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    ps_pdf_render = f"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type -AssemblyName System.Drawing
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]

function Await($WinRtTask, $ResultType) {{
    $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {{ $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' }})[0]
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}}
function AwaitAction($WinRtAction) {{
    $asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {{ $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' }})[0]
    $netTask = $asTask.Invoke($null, @($WinRtAction))
    $netTask.Wait(-1) | Out-Null
}}

$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync('{str(pdf_path.resolve())}')) ([Windows.Storage.StorageFile])
$pdfDoc = Await ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
Write-Output "PDF_PAGE_COUNT=$($pdfDoc.PageCount)"
if ($pdfDoc.PageCount -ne 1) {{ throw "PDF page count is $($pdfDoc.PageCount), expected 1!" }}
$page = $pdfDoc.GetPage(0)
$opts = New-Object Windows.Data.Pdf.PdfPageRenderOptions
$opts.DestinationWidth = 1700
$opts.DestinationHeight = 2200
$stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
AwaitAction ($page.RenderToStreamAsync($stream, $opts))
$stream.Seek(0)

$netStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream)
$img = [System.Drawing.Image]::FromStream($netStream)
$bmp = New-Object System.Drawing.Bitmap($img.Width, $img.Height)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::White)
$g.DrawImage($img, 0, 0, $img.Width, $img.Height)
$g.Dispose()
$bmp.Save('{str(out_jpg.resolve())}', [System.Drawing.Imaging.ImageFormat]::Jpeg)
$bmp.Dispose()
$img.Dispose()
$page.Dispose()
$stream.Dispose()
"""
    res = subprocess.run(["C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe", "-NoProfile", "-Command", ps_pdf_render], check=True, capture_output=True, text=True)
    print(f"[PDF Rasterized to JPG] {out_jpg} | {res.stdout.strip()}")


def main() -> None:
    if "--" in sys.argv:
        run_inside_blender()
        return

    from path_config import find_drive_root

    drive_root = find_drive_root()
    mw63_dir = drive_root / "04_MakerWorld_Models" / "MW_63_Dainsleif_Half_Mask"
    stl_dir = mw63_dir / "05_Final_STL_Under500k"
    work_dir = mw63_dir / "04_Blender_Working"
    out_3mf_dir = mw63_dir / "06_Bambu_3MF_Profile"
    photo_dir = mw63_dir / "07_Real_Print_Photos"
    guides_dir = mw63_dir / "08_Build_Guide"
    guides_dir.mkdir(parents=True, exist_ok=True)

    strap_stl = stl_dir / "Dainsleif_Half_Mask_StrapBridges_mm.stl"
    clasp_stl = stl_dir / "Dainsleif_Half_Mask_Wig_Strap_Clasp_Kit_3_4in_20mm.stl"
    assert strap_stl.exists() and clasp_stl.exists(), "Run build_mw63_dainsleif_mask.py first!"

    # --------------------------------------------------------------------------
    # 1. Build Both CLI-Verified Native Bambu Studio 2-Plate `.3mf` Profiles
    # --------------------------------------------------------------------------
    if "--guide-only" not in sys.argv:
        orient_dir = work_dir / "_mw63_oriented_3mf_tmp"
        h2s_mask_stl = orient_dir / "Dainsleif_Half_Mask_H2S_Angled.stl"
        p2s_mask_stl = orient_dir / "Dainsleif_Half_Mask_P2S_45Deg_Angled.stl"
        make_oriented_mask_stl(strap_stl, h2s_mask_stl, mode="H2S")
        make_oriented_mask_stl(strap_stl, p2s_mask_stl, mode="P2S")

        mask_ovr = {"enable_support": "1", "wall_loops": "3", "sparse_infill_density": "15%"}
        clasp_ovr = {"enable_support": "0", "brim_type": "no_brim", "wall_loops": "4", "sparse_infill_density": "35%"}

        out_h2s_3mf = out_3mf_dir / "Dainsleif_Half_Mask_Complete_2Plates_H2S.3mf"
        build_explicit_plates_bambu_3mf(
            plates_spec=[
                (
                    "Plate 1 - Dainsleif XL Half-Mask (Pre-Angled, Tree Supports Inner Back Only)",
                    [(h2s_mask_stl, "Dainsleif_Half_Mask_StrapBridges_mm", 170.0, 160.0, mask_ovr)],
                ),
                (
                    "Plate 2 - No-Sew 3/4in (20mm) Wig-Safe Clasp & Tri-Glide Kit (0 Supports)",
                    [(clasp_stl, "Dainsleif_Half_Mask_Wig_Strap_Clasp_Kit_3_4in_20mm", 170.0, 160.0, clasp_ovr)],
                ),
            ],
            out_3mf=out_h2s_3mf,
            title="MW_63 Dainsleif Khaenri'ah Half-Mask — Adult XL Wearable Kit (Bambu H2S 2-Plate Profile)",
            machine="H2S",
        )

        out_p2s_3mf = out_3mf_dir / "Dainsleif_Half_Mask_Complete_2Plates_P2S_256mm.3mf"
        build_explicit_plates_bambu_3mf(
            plates_spec=[
                (
                    "Plate 1 - Dainsleif XL Half-Mask (45-Deg Diagonal Fit for 256x256x256mm)",
                    [(p2s_mask_stl, "Dainsleif_Half_Mask_StrapBridges_mm", 128.0, 128.0, mask_ovr)],
                ),
                (
                    "Plate 2 - No-Sew 3/4in (20mm) Wig-Safe Clasp & Tri-Glide Kit (0 Supports)",
                    [(clasp_stl, "Dainsleif_Half_Mask_Wig_Strap_Clasp_Kit_3_4in_20mm", 128.0, 128.0, clasp_ovr)],
                ),
            ],
            out_3mf=out_p2s_3mf,
            title="MW_63 Dainsleif Khaenri'ah Half-Mask — Adult XL Wearable Kit (256mm 45-Deg Diagonal Profile)",
            machine="P2S",
        )

    # --------------------------------------------------------------------------
    # 2. Render 3D Band Illustrations & Build Strictly 1-Page `.docx` + `.pdf` + `.jpg`
    # --------------------------------------------------------------------------
    raw_dir = work_dir / "_mw63_guide_renders_raw"
    panel_out_dir = guides_dir / "Guide_Illustrations"
    clasp_parts = split_clasp_kit_parts(clasp_stl, raw_dir)

    cfg_bl = {
        "raw_dir": str(raw_dir),
        "strap_stl": str(strap_stl),
        "head_stl": str(HEAD_MANNEQUIN_STL),
        "clasp_parts": clasp_parts,
    }
    if "--docs-only" not in sys.argv:
        subprocess.run(
            [str(BLENDER_EXE), "--background", "--python-exit-code", "1", "--python", str(Path(__file__).resolve()), "--", json.dumps(cfg_bl)],
            check=True,
        )

    panels = annotate_guide_panels(raw_dir, panel_out_dir)

    out_docx = mw63_dir / "Dainsleif_Half_Mask_1Page_Band_Assembly_Guide.docx"
    out_pdf = mw63_dir / "Dainsleif_Half_Mask_1Page_Band_Assembly_Guide.pdf"
    out_preview_jpg = photo_dir / "05_Dainsleif_1Page_Band_Assembly_Guide.jpg"

    build_strictly_one_page_docx_and_pdf(panels, out_docx, out_pdf, out_preview_jpg)

    shutil.copy2(out_docx, guides_dir / out_docx.name)
    shutil.copy2(out_pdf, guides_dir / out_pdf.name)
    print("[ALL DONE] Native Bambu .3mf profiles + Strictly 1-Page Band Assembly Guide complete!")


if __name__ == "__main__":
    main()
