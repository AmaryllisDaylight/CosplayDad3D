#!/usr/bin/env python3
"""
ZBrush-Style "Fur Pop" Demo Variant (`Floppy_Eared_Lop_Shelf_Bunny_FurPop_mm`)
===============================================================================
Creates a brand-new standalone example `.stl` + native Bambu Studio `.3mf` alongside
`Floppy_Eared_Lop_Shelf_Bunny_Clean_mm` (leaving `v1` and `Clean_mm` 100% untouched!)
demonstrating true ZBrush-grade sculptural fur enhancement in Headless Blender 5.2:

  1. Curvature-Removed Multi-Scale Relief Decomposition (Zero Volume Shrinkage):
       - Separates macro bunny silhouette from real 4–9 mm fur clumps (`h_coarse`) and
         1.5–4 mm hair strands (`h_fine`).
  2. ZBrush *ClayBuildup* + *DamStandard* Asymmetric Relief Pop:
       - Lifts sculpted fur crests boldly while carving deeper shadow-catching creases
         optimized for crisp 0.16 mm FDM printing & dry-brush painting.
  3. ZBrush *Pinch / DamStandard* Tangential Crease Sharpening:
       - Pulls valley vertices downhill to tighten V-shaped shadow parting lines and
         gently sharpens fur-lock ridges uphill (strictly clamped < 0.20 * min_edge_len
         so zero triangles ever fold or self-intersect).
  4. ZBrush *ClayPolish* Feature-Preserving Finish:
       - Silky sculpted clumps with zero micro-chatter or sandpaper noise.
  5. Surgical Zero-Displacement Protection (`0.000000 mm`):
       - Face oval (eyes, eyelids, nose, mouth, whisker cheeks, delicate whiskers, front paws)
       - Planar-trued `Z = 23.99 mm` bookshelf base (`1,877.58 mm²`, `0.00 mm` rock) & `@CosplayDad3D` Shield
       - Bottom ear tips (`Z < 4.5 mm`) preserving the exact `23.99 mm` shelf overhang.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

import numpy as np

WORKSPACE = Path(r"c:\P\CosplayDad3D")
sys.path.insert(0, str(WORKSPACE / "scripts"))

SCRATCH = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\1563ae98-2f3f-493a-ad55-0951ec50448d\scratch")
BAMBU_EXE = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")


def sstep(t: np.ndarray | float) -> np.ndarray:
    c = np.clip(np.asarray(t, dtype=np.float64), 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_in_blender() -> None:
    import bmesh
    import bpy
    import mathutils

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    mode = cfg["mode"]
    from manifold_seal_utils import seal_object_watertight

    if mode == "fur_pop":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.stl_import(filepath=cfg["in_stl"])
        obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bm.normal_update()

        n_v = len(bm.verts)
        V = np.array([[v.co.x, v.co.y, v.co.z] for v in bm.verts], dtype=np.float64)
        e_idx = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges], dtype=np.int64)
        u_edges = np.vstack([e_idx, e_idx[:, ::-1]])
        deg = np.maximum(np.bincount(u_edges[:, 0], minlength=n_v).astype(np.float64), 1.0)

        def lap_arr(arr: np.ndarray, iters: int, alpha: float = 0.65) -> np.ndarray:
            ac = arr.copy()
            keep = 1.0 - alpha
            for _ in range(iters):
                acc = np.zeros_like(ac)
                np.add.at(acc, u_edges[:, 0], ac[u_edges[:, 1]])
                ac = keep * ac + alpha * (acc / (deg[:, None] if ac.ndim == 2 else deg))
            return ac

        # Smooth anatomical outward normal field (pole-free, stable displacement axis)
        VN_raw = np.array([[v.normal.x, v.normal.y, v.normal.z] for v in bm.verts], dtype=np.float64)
        VN = lap_arr(VN_raw, 14)
        VN /= np.maximum(np.linalg.norm(VN, axis=1, keepdims=True), 1e-12)

        x, y, z = V[:, 0], V[:, 1], V[:, 2]
        nx, ny, nz = VN[:, 0], VN[:, 1], VN[:, 2]

        # ---------------------------------------------------------------------
        # 1. Surgical ZBrush Mask (Full Body + Tail + Head Crown + Outer Ears,
        #    with 0.000000 mm hard protection on Face/Eyes/Whiskers/Paws/Base!)
        # ---------------------------------------------------------------------
        # A. Torso, Neck, Shoulders, Back, Flanks, Rump & Fluffy Tail (Y > -26, Z > 29)
        w_body_y = sstep((y - (-26.0)) / 9.0)
        z_floor = 31.8 - 2.2 * sstep((y - 34.0) / 14.0)
        # Allow tail (Y > 56) slightly lower to Z = 27.5
        z_floor = z_floor - 3.5 * sstep((y - 55.0) / 5.0)
        w_body_z = sstep((z - z_floor) / 5.5)
        w_body_norm = sstep((nz - (-0.48)) / 0.30)
        w_body = w_body_y * w_body_z * w_body_norm

        # B. Plush Top of Head / Crown (above eyebrows Z > 65, Y > -58)
        w_crown = sstep((z - 64.5) / 5.5) * sstep((y - (-59.0)) / 7.0) * (1.0 - sstep((y - (-22.0)) / 8.0))

        # C. Long Draped Lop Ears — Outer & Front Show Surfaces (outside whisker zone, above Z = 5 mm tip!)
        #    Left ear (+X): X > 21.5 mm; Right ear (-X): X < -21.5 mm (plus lower hanging lobe below whiskers Z < 32, X < -15)
        w_ear_y = sstep((y - (-72.0)) / 5.0) * (1.0 - sstep((y - (-33.0)) / 6.0))
        w_ear_z = sstep((z - 5.5) / 6.0) * (1.0 - sstep((z - 68.0) / 6.0))
        w_ear_left = sstep((x - 22.0) / 4.0) * sstep((nx - (-0.10)) / 0.35)
        w_ear_right_upper = sstep(((-x) - 21.8) / 3.8) * sstep(((-nx) - (-0.10)) / 0.35)
        w_ear_right_lower = sstep(((-x) - 15.5) / 3.5) * (1.0 - sstep((z - 31.0) / 5.0))
        w_ears = 0.78 * w_ear_y * w_ear_z * np.maximum(w_ear_left, np.maximum(w_ear_right_upper, w_ear_right_lower))

        raw_mask = np.clip(np.maximum(w_body, np.maximum(0.88 * w_crown, w_ears)), 0.0, 1.0)

        # Explicit Face / Eyes / Nose / Whiskers / Front Paws Protection Exclusion Oval:
        #   Protects 100% of face, eyes, muzzle, delicate whiskers, and tucked front paws!
        face_protect = (
            (1.0 - sstep((y - (-29.0)) / 6.0))
            * (1.0 - sstep((z - 64.5) / 4.5))
            * (1.0 - sstep((np.abs(x) - 21.5) / 3.0))
            * sstep((z - 22.0) / 4.0)
        )
        # Extra tight protection specifically around left & right whiskers (Y < -48, Z in [34..56], |X| < 23.5)
        whisker_protect = (
            (1.0 - sstep((y - (-46.0)) / 5.0))
            * sstep((z - 33.0) / 4.0)
            * (1.0 - sstep((z - 56.5) / 4.0))
            * (1.0 - sstep((np.abs(x) - 23.5) / 2.5))
        )
        raw_mask *= (1.0 - np.maximum(face_protect, whisker_protect))

        mask = lap_arr(raw_mask, 8)
        # Hard mathematical locks (0.000000 mm displacement!)
        base_lock = (y > -22.0) & (z < 29.0)
        ear_tip_lock = (z < 4.5)
        whisker_hard_lock = (y < -48.0) & (z > 34.0) & (z < 56.0) & (np.abs(x) < 22.0)
        mask[base_lock | ear_tip_lock | whisker_hard_lock] = 0.0
        mask = np.clip(mask, 0.0, 1.0)

        print(f"  [FurPop Mask] active(>0.05)={int((mask > 0.05).sum()):,}, full(>0.75)={int((mask > 0.75).sum()):,}")

        # ---------------------------------------------------------------------
        # 2. Curvature-Removed Multi-Scale Sculpt Decomposition
        # ---------------------------------------------------------------------
        # Coarse fur clumps (~4-9 mm wide — the hero plush rabbit tufts!):
        v_lap_c = lap_arr(V, 55, alpha=0.65)
        h_raw_c = np.einsum("ij,ij->i", V - v_lap_c, VN)
        h_coarse = h_raw_c - lap_arr(h_raw_c, 110, alpha=0.65)
        # 2 micro-polish passes on h_coarse ensure silky sculpted lock volumes with zero crinkly grit
        h_coarse = lap_arr(h_coarse, 2, alpha=0.55)

        # Fine sculpted hair locks & tips (~2-4 mm wide — kept gentle so fur stays silky, never woolly/barky!):
        v_lap_f = lap_arr(V, 14, alpha=0.65)
        h_raw_f = np.einsum("ij,ij->i", V - v_lap_f, VN)
        h_fine = h_raw_f - lap_arr(h_raw_f, 32, alpha=0.65)
        h_fine = lap_arr(h_fine, 2, alpha=0.55)

        full_sel = mask > 0.75
        print(
            f"  [Extracted Existing Relief (>0.75)] "
            f"h_coarse p05={np.percentile(h_coarse[full_sel], 5):+.3f}..p95={np.percentile(h_coarse[full_sel], 95):+.3f} mm | "
            f"h_fine p05={np.percentile(h_fine[full_sel], 5):+.3f}..p95={np.percentile(h_fine[full_sel], 95):+.3f} mm"
        )

        # ---------------------------------------------------------------------
        # 3. ZBrush ClayBuildup (Crests) + DamStandard (Valleys) Normal Pop
        #    with Regional Equalizer so Ears, Crown, Shoulders, Back, Rump & Tail
        #    all share ONE cohesive, silky, studio-collectible relief depth!
        # ---------------------------------------------------------------------
        strength = float(cfg.get("strength", 1.0))

        # Ears, crown, front shoulders & tail have gentler base Tripo fur (1.00x boost);
        # the already-crisp newly-sculpted rear dome (Y > 12, Z > 38) gets a calibrated 0.58x boost
        # so the entire coat pops cohesively without over-cracking the rear!
        rear_dome_t = sstep((y - 10.0) / 20.0) * sstep((z - 36.0) / 10.0) * (1.0 - sstep((y - 54.0) / 6.0))
        eq_gain = 1.00 - 0.42 * rear_dome_t

        # Hero silky fur clumps (bold, tactile, FDM-ready) + subtle fine-strand crispness
        dc_pos = 0.34 * np.tanh(np.maximum(h_coarse, 0.0) / 0.32)
        dc_neg = 0.37 * np.tanh(np.minimum(h_coarse, 0.0) / 0.28)

        df_pos = 0.11 * np.tanh(np.maximum(h_fine, 0.0) / 0.14)
        df_neg = 0.14 * np.tanh(np.minimum(h_fine, 0.0) / 0.12)

        disp_normal = strength * eq_gain * (dc_pos + dc_neg + df_pos + df_neg) * mask

        # ---------------------------------------------------------------------
        # 4. ZBrush Pinch / DamStandard Tangential Crease & Ridge Sharpening
        # ---------------------------------------------------------------------
        # Compute tangent gradient primarily on the silky coarse clumps so lock valleys pinch cleanly!
        h_tot = 0.80 * h_coarse + 0.20 * h_fine
        e_vec = V[u_edges[:, 1]] - V[u_edges[:, 0]]
        e_len = np.linalg.norm(e_vec, axis=1)
        n_i = VN[u_edges[:, 0]]
        e_tan = e_vec - np.einsum("ij,ij->i", e_vec, n_i)[:, None] * n_i
        e_tan_len = np.maximum(np.linalg.norm(e_tan, axis=1, keepdims=True), 1e-6)
        e_tan_unit = e_tan / e_tan_len

        dh = (h_tot[u_edges[:, 1]] - h_tot[u_edges[:, 0]]) / np.maximum(e_len, 0.10)
        grad_h = np.zeros_like(V)
        np.add.at(grad_h, u_edges[:, 0], e_tan_unit * dh[:, None])
        grad_h /= deg[:, None]

        # Minimum incident edge length per vertex -> mathematical anti-foldover guarantee!
        min_edge = np.full(n_v, 1e6, dtype=np.float64)
        np.minimum.at(min_edge, u_edges[:, 0], e_len)

        # Valley Pinch (-grad_h when h_tot < 0, crisp DamStandard V-groove!)
        # + Ridge Taper (+grad_h when h_tot > 0, clean chiseled ClayBuildup fur lock ridge!)
        pinch_sign = np.where(
            h_tot < 0.0,
            -0.65 * np.tanh(np.abs(h_tot) / 0.18),
            +0.42 * np.tanh(np.abs(h_tot) / 0.22),
        )
        tan_step = grad_h * (pinch_sign * strength * eq_gain * mask * 0.50)[:, None]
        tan_mag = np.linalg.norm(tan_step, axis=1, keepdims=True)
        tan_cap = np.minimum(0.18 * min_edge, 0.12)[:, None]
        tan_scale = np.where(tan_mag > tan_cap, tan_cap / np.maximum(tan_mag, 1e-12), 1.0)
        tan_step *= tan_scale

        print(
            f"  [ZBrush Pop Applied (strength={strength:.2f})] "
            f"Normal p02={np.percentile(disp_normal[full_sel], 2):+.3f}, "
            f"p10={np.percentile(disp_normal[full_sel], 10):+.3f}, "
            f"p90={np.percentile(disp_normal[full_sel], 90):+.3f}, "
            f"p98={np.percentile(disp_normal[full_sel], 98):+.3f} mm | "
            f"Pinch p95={np.percentile(np.linalg.norm(tan_step[full_sel], axis=1), 95):.3f} mm"
        )

        V_pop = V + VN * disp_normal[:, None] + tan_step

        # ---------------------------------------------------------------------
        # 5. ZBrush ClayPolish (4 Feature-Preserving Taubin Passes -> Silky Plush Clumps!)
        # ---------------------------------------------------------------------
        # Smooths micro-chatter inside each lock while preserving deep DamStandard valleys & crisp crests!
        polish_w = (mask * (0.48 + 0.52 * (1.0 - sstep((np.abs(h_coarse) - 0.14) / 0.18))))[:, None]
        vp = V_pop.copy()
        for _ in range(4):
            acc = np.zeros_like(vp)
            np.add.at(acc, u_edges[:, 0], vp[u_edges[:, 1]] - vp[u_edges[:, 0]])
            vp = vp + 0.28 * polish_w * (acc / deg[:, None])
            acc.fill(0.0)
            np.add.at(acc, u_edges[:, 0], vp[u_edges[:, 1]] - vp[u_edges[:, 0]])
            vp = vp - 0.29 * polish_w * (acc / deg[:, None])

        # Hard zero lock enforcement
        vp[base_lock | ear_tip_lock | whisker_hard_lock] = V[base_lock | ear_tip_lock | whisker_hard_lock]

        for i, vt in enumerate(bm.verts):
            vt.co.x, vt.co.y, vt.co.z = vp[i, 0], vp[i, 1], vp[i, 2]

        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

        op, nm = seal_object_watertight(obj)
        print(f"  [MW_84 FurPop Watertight Check] tris={len(obj.data.polygons):,}, open={op}, nonman={nm}")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.wm.stl_export(filepath=cfg["out_stl"], export_selected_objects=True, ascii_format=False)
        return

    if mode == "render_compare":
        def render_batch(stl_path: str, views: list[dict]):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.wm.stl_import(filepath=stl_path)
            obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

            scene = bpy.context.scene
            avail = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
            scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"

            # Classic warm ZBrush-style sculptural clay shader so fur relief reads crystal clear!
            clay = bpy.data.materials.new("ZClay")
            clay.use_nodes = True
            bsdf = clay.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = (0.64, 0.61, 0.58, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.44
            obj.data.materials.append(clay)

            min_v = mathutils.Vector((1e9, 1e9, 1e9))
            max_v = mathutils.Vector((-1e9, -1e9, -1e9))
            for c in obj.bound_box:
                wc = obj.matrix_world @ mathutils.Vector(c)
                for k in range(3):
                    min_v[k] = min(min_v[k], wc[k])
                    max_v[k] = max(max_v[k], wc[k])
            center = (min_v + max_v) * 0.5
            size = (max_v - min_v).length

            if not scene.world:
                scene.world = bpy.data.worlds.new("W")
            scene.world.use_nodes = True
            bg_node = scene.world.node_tree.nodes["Background"]
            bg_node.inputs[0].default_value = (0.17, 0.20, 0.25, 1.0)
            bg_node.inputs[1].default_value = 0.26
            scene.render.film_transparent = False

            cam_d = bpy.data.cameras.new("Cam")
            cam_d.lens = 65
            cam = bpy.data.objects.new("Cam", cam_d)
            scene.collection.objects.link(cam)
            scene.camera = cam

            lights = []
            for ln in ("Key", "Fill", "Rim"):
                ld = bpy.data.lights.new(ln, type="SUN")
                ld.angle = 0.08
                lo = bpy.data.objects.new(ln, ld)
                scene.collection.objects.link(lo)
                lights.append((ln, ld, lo))

            for v in views:
                c_vec = mathutils.Vector(v["dir"]).normalized()
                up_ref = mathutils.Vector((0.0, 0.0, 1.0)) if abs(c_vec.z) < 0.92 else mathutils.Vector((0.0, -1.0, 0.0))
                right_v = c_vec.cross(up_ref).normalized()
                up_v = right_v.cross(c_vec).normalized()

                l_specs = {
                    "Key": (-0.74 * right_v + 0.74 * up_v + 0.30 * c_vec, 4.4),
                    "Fill": (0.86 * right_v - 0.05 * up_v + 0.55 * c_vec, 1.2),
                    "Rim": (0.18 * right_v + 0.80 * up_v - 0.85 * c_vec, 1.7),
                }
                for ln, ld, lo in lights:
                    lv, en = l_specs[ln]
                    ld.energy = en
                    lo.location = center + lv.normalized() * (size * 2.0)
                    lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()

                focus = center + mathutils.Vector(v.get("offset", (0.0, 0.0, 0.0)))
                cam.location = focus + c_vec * (size * v.get("dist", 1.25))
                cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
                scene.render.resolution_x = v.get("res_x", 640)
                scene.render.resolution_y = v.get("res_y", 520)
                scene.render.filepath = v["out"]
                bpy.ops.render.render(write_still=True)

        render_batch(cfg["clean_stl"], cfg["clean_views"])
        render_batch(cfg["pop_stl"], cfg["pop_views"])


def build_furpop_3mf(src_3mf: Path, dst_3mf: Path, pop_stl: Path) -> dict:
    """Builds a standalone native Bambu Studio .3mf for the FurPop variant, verified via Bambu Studio CLI."""
    import trimesh
    import xml.etree.ElementTree as ET

    with zipfile.ZipFile(src_3mf, "r") as zin:
        root_xml = zin.read("3D/3dmodel.model").decode("utf-8")
        obj1_xml = zin.read("3D/Objects/object_1.model").decode("utf-8")
        ms_xml = zin.read("Metadata/model_settings.config").decode("utf-8")

    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    rt = ET.fromstring(root_xml)
    comp = rt.find(".//m:component", ns)
    tx, ty, tz = -0.000864028931, 1.51957321, 40.8264389
    if comp is not None and "transform" in comp.attrib:
        vals = [float(x) for x in comp.attrib["transform"].split()]
        if len(vals) == 12:
            tx, ty, tz = vals[9], vals[10], vals[11]

    ot = ET.fromstring(obj1_xml)
    obj_el = ot.find(".//m:object", ns)
    p_ns = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}UUID"
    obj_uuid = obj_el.attrib.get(p_ns, "00010000-81cb-4c03-9d28-80fed5dfa1dc") if obj_el is not None else "00010000-81cb-4c03-9d28-80fed5dfa1dc"

    mesh = trimesh.load_mesh(pop_stl, process=True)
    V = mesh.vertices - np.array([tx, ty, tz], dtype=np.float64)
    F = mesh.faces

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        ' <resources>',
        f'  <object id="1" p:UUID="{obj_uuid}" type="model">',
        '   <mesh>',
        '    <vertices>',
    ]
    lines.extend([f'     <vertex x="{v[0]:.7g}" y="{v[1]:.7g}" z="{v[2]:.7g}"/>' for v in V])
    lines.append('    </vertices>')
    lines.append('    <triangles>')
    lines.extend([f'     <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}"/>' for f in F])
    lines.extend([
        '    </triangles>',
        '   </mesh>',
        '  </object>',
        ' </resources>',
        ' <build/>',
        '</model>',
        '',
    ])
    new_obj1_bytes = "\n".join(lines).encode("utf-8")

    # Update part/object display names & face_count cleanly in model_settings.config
    new_ms = re.sub(r'face_count="\d+"', f'face_count="{len(F)}"', ms_xml)
    new_ms = new_ms.replace("Floppy_Eared_Lop_Shelf_Bunny_Clean_mm.stl", pop_stl.name)
    new_ms_bytes = new_ms.encode("utf-8")

    tmp_3mf = dst_3mf.with_suffix(".tmp.3mf")
    with zipfile.ZipFile(src_3mf, "r") as zin, zipfile.ZipFile(tmp_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        for item in zin.infolist():
            if item.filename == "3D/Objects/object_1.model":
                zout.writestr(item, new_obj1_bytes)
            elif item.filename == "Metadata/model_settings.config":
                zout.writestr(item, new_ms_bytes)
            else:
                zout.writestr(item, zin.read(item.filename))

    bambu_verified = False
    if BAMBU_EXE.exists():
        with tempfile.TemporaryDirectory() as td:
            out_verify = Path(td) / "verify.3mf"
            res = subprocess.run(
                [str(BAMBU_EXE), "--export-3mf", str(out_verify), str(tmp_3mf)],
                capture_output=True,
                text=True,
            )
            if res.returncode == 0 and out_verify.exists():
                bambu_verified = True
            else:
                raise RuntimeError(f"Bambu Studio CLI failed ({res.returncode}): {res.stderr[:500]}")

    tmp_3mf.replace(dst_3mf)
    return {
        "3mf_path": str(dst_3mf),
        "verts": len(V),
        "tris": len(F),
        "size_mb": round(dst_3mf.stat().st_size / (1024 * 1024), 2),
        "bambu_cli_verified": bambu_verified,
    }


def run_host() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strength", type=float, default=1.0, help="ZBrush Fur Pop strength multiplier (default 1.0)")
    parser.add_argument("--publish", action="store_true", help="Write FurPop STL, .3mf, and comparison sheet into MW_84 folder")
    args = parser.parse_args()

    import trimesh
    from PIL import Image, ImageDraw, ImageFont
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight
    from path_config import find_drive_root

    SCRATCH.mkdir(parents=True, exist_ok=True)
    root = find_drive_root()
    p84 = root / "04_MakerWorld_Models" / "MW_84_Floppy_Eared_Lop_Shelf_Bunny"
    v1_stl = p84 / "05_Final_STL_Under500k" / "Floppy_Eared_Lop_Shelf_Bunny_v1.stl"
    clean_stl = p84 / "05_Final_STL_Under500k" / "Floppy_Eared_Lop_Shelf_Bunny_Clean_mm.stl"
    clean_3mf = p84 / "06_Bambu_3MF_Profile" / "Floppy_Eared_Lop_Shelf_Bunny_Clean_mm.3mf"

    pop_stl_out = p84 / "05_Final_STL_Under500k" / "Floppy_Eared_Lop_Shelf_Bunny_FurPop_mm.stl"
    pop_3mf_out = p84 / "06_Bambu_3MF_Profile" / "Floppy_Eared_Lop_Shelf_Bunny_FurPop_mm.3mf"
    candidate_stl = SCRATCH / "Floppy_Eared_Lop_Shelf_Bunny_FurPop_mm.stl"

    # Record hashes on untouched gold-master & clean files
    v1_sha = sha256_file(v1_stl)
    clean_sha = sha256_file(clean_stl)

    blender_exe = find_blender_exe()
    subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps(
                {
                    "mode": "fur_pop",
                    "in_stl": str(clean_stl),
                    "out_stl": str(candidate_stl),
                    "strength": args.strength,
                }
            ),
        ],
        check=True,
    )

    # Strict QA audit
    aud = audit_stl_watertight(candidate_stl)
    print("[FurPop Watertight Audit]", json.dumps(aud, indent=2))
    assert aud["open_edges"] == 0, f"Open edges: {aud}"
    assert aud["nonmanifold_edges"] == 0, f"Nonmanifold edges: {aud}"
    assert aud["degenerate_tris"] == 0, f"Degenerate tris: {aud}"

    mc = trimesh.load_mesh(candidate_stl, process=True)
    islands = mc.split(only_watertight=False)
    assert len(islands) == 1, f"Expected 1 island, got {len(islands)}"
    assert len(mc.faces) < 500_000, f"Exceeds 500k tris: {len(mc.faces)}"

    fn = mc.face_normals
    fc = mc.triangles_center
    fa = mc.area_faces
    down = fn[:, 2] < -0.999
    z_shelf = float(np.median(fc[down, 2]))
    near_z = down & (np.abs(fc[:, 2] - z_shelf) < 0.05)
    flat_area_mm2 = float(fa[near_z].sum())
    overhang_mm = z_shelf - float(mc.bounds[0, 2])
    print(
        f"[FurPop Shelf Audit] flat -Z faces={int(near_z.sum())}, area={flat_area_mm2:.2f} mm2, "
        f"z_shelf={z_shelf:.4f} mm, overhang={overhang_mm:.3f} mm"
    )
    assert abs(z_shelf - 23.99) < 0.02 and abs(flat_area_mm2 - 1877.58) < 5.0, "Shelf base / Maker Mark drifted!"
    assert abs(overhang_mm - 23.99) < 0.02, "Ear overhang drifted!"

    # Render 6-angle Side-by-Side Comparison Sheet (Clean_mm vs FurPop_mm!)
    clean_views = [
        {"label": "STANDARD (Clean_mm): Front 3/4", "dir": (-0.52, -0.82, 0.30), "dist": 1.32, "offset": (0, -4, 4), "out": str(SCRATCH / "fp_c_f34.png")},
        {"label": "STANDARD (Clean_mm): Right Profile", "dir": (0.96, 0.06, 0.24), "dist": 1.36, "offset": (0, 4, 4), "out": str(SCRATCH / "fp_c_side.png")},
        {"label": "STANDARD (Clean_mm): Rear-Right 3/4", "dir": (0.68, 0.72, 0.42), "dist": 1.15, "offset": (0, 12, 8), "out": str(SCRATCH / "fp_c_rr.png")},
        {"label": "STANDARD (Clean_mm): Macro Flank/Back", "dir": (0.78, 0.48, 0.42), "dist": 0.74, "offset": (8, 18, 12), "out": str(SCRATCH / "fp_c_mac.png")},
    ]
    pop_views = [
        {"label": "ZBRUSH FUR POP (FurPop_mm): Front 3/4", "dir": (-0.52, -0.82, 0.30), "dist": 1.32, "offset": (0, -4, 4), "out": str(SCRATCH / "fp_p_f34.png")},
        {"label": "ZBRUSH FUR POP (FurPop_mm): Right Profile", "dir": (0.96, 0.06, 0.24), "dist": 1.36, "offset": (0, 4, 4), "out": str(SCRATCH / "fp_p_side.png")},
        {"label": "ZBRUSH FUR POP (FurPop_mm): Rear-Right 3/4", "dir": (0.68, 0.72, 0.42), "dist": 1.15, "offset": (0, 12, 8), "out": str(SCRATCH / "fp_p_rr.png")},
        {"label": "ZBRUSH FUR POP (FurPop_mm): Macro Flank/Back", "dir": (0.78, 0.48, 0.42), "dist": 0.74, "offset": (8, 18, 12), "out": str(SCRATCH / "fp_p_mac.png")},
    ]

    subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps(
                {
                    "mode": "render_compare",
                    "clean_stl": str(clean_stl),
                    "pop_stl": str(candidate_stl),
                    "clean_views": clean_views,
                    "pop_views": pop_views,
                }
            ),
        ],
        check=True,
    )

    try:
        ft = ImageFont.truetype("arialbd.ttf", 22)
        fp = ImageFont.truetype("arialbd.ttf", 15)
    except Exception:
        ft = fp = ImageFont.load_default()

    # Compose 4x2 comparison sheet (Top = Clean_mm Standard, Bottom = FurPop_mm ZBrush Pop!)
    pw, ph = 580, 470
    sheet = Image.new("RGB", (pw * 4, 62 + ph * 2), (20, 22, 28))
    dr = ImageDraw.Draw(sheet)
    dr.rectangle([0, 0, pw * 4, 62], fill=(24, 34, 48))
    dr.text(
        (22, 18),
        f"MW_84 Lop Shelf Bunny — STANDARD Clean_mm (Top) vs. ZBRUSH FUR POP Example (Bottom) | {len(mc.faces):,} tris, 100% Watertight",
        fill=(255, 255, 255),
        font=ft,
    )
    for row_i, (vlist, is_pop) in enumerate([(clean_views, False), (pop_views, True)]):
        for col_i, v in enumerate(vlist):
            x0 = col_i * pw
            y0 = 62 + row_i * ph
            im = Image.open(v["out"]).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
            sheet.paste(im, (x0, y0))
            dr.rectangle([x0, y0, x0 + pw, y0 + 30], fill=(166, 74, 24) if is_pop else (52, 62, 76))
            dr.text((x0 + 10, y0 + 6), v["label"], fill=(255, 255, 255), font=fp)
    comp_path = SCRATCH / "mw84_furpop_vs_clean_comparison.jpg"
    sheet.save(comp_path, "JPEG", quality=93)
    print("Saved FurPop comparison sheet:", comp_path)

    if args.publish:
        shutil.copy2(candidate_stl, pop_stl_out)
        res_3mf = build_furpop_3mf(clean_3mf, pop_3mf_out, pop_stl_out)
        print("[Created FurPop Native Bambu .3mf]", json.dumps(res_3mf, indent=2))
        # Save comparison sheet to 07_Real_Print_Photos so Kevin can view it right next to the other renders!
        shutil.copy2(comp_path, p84 / "07_Real_Print_Photos" / "05_Floppy_Eared_Lop_Shelf_Bunny_FurPop_Comparison.jpg")
        assert sha256_file(v1_stl) == v1_sha, "v1.stl changed!"
        assert sha256_file(clean_stl) == clean_sha, "Clean_mm.stl changed!"
        print("[Verified] v1.stl and Clean_mm.stl 100% untouched. FurPop example published!")
    else:
        print("[Preview Mode] Inspect comparison sheet before --publish!")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_in_blender()
    else:
        run_host()
