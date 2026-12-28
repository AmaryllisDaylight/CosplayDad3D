#!/usr/bin/env python3
"""
`@CosplayDad3D` Mandatory 3D Build-Plate Orientation & Printability QA Gate (`audit_3mf_build_plate.py`)
========================================================================================================
Inspects ANY Bambu Studio `.3mf` file BEFORE delivery to guarantee ZERO unprintable knife-edges,
ZERO floating parts, ZERO merged multi-object blobs, and ZERO tip-over print disasters!

Checks EVERY object on EVERY plate inside the `.3mf`:
  1. **Individual Clickable Object Check**: FAILS if any single `.3mf` object fuses multiple
     disconnected physical parts (`islands > 1`) unless `--allow-pip` is passed (for print-in-place gears/chainmail).
  2. **Zero Floating Parts**: FAILS if any object's bottom `min_z > 0.15 mm` above the PEI bed.
  3. **True `Z = 0` Bed Contact & Tip-Over Stability**:
     - Measures actual downward-facing flat bed area (`Z <= 0.25 mm`, `nz < -0.95`) and contact span `(bx, by)`.
     - For `enable_support == 0`: FAILS if `Z0_area < 25 mm^2` OR (`H > 12 mm` and `H / min(bx, by) > 4.5`).
     - For `enable_support == 1`: FAILS if tall shells (`H > 100 mm`, `Z0_area < 150 mm^2`) lack `brim_width >= 8 mm`.
  4. **Unsupported Overhang Check**: FAILS if `enable_support == 0` and overhang (>52 deg) exceeds 18%.
  5. **Mandatory 3D Isometric + Low Bed-Horizon Visual Audit Sheet (Blender 5.2)**:
     Renders a 2-angle 3D PEI build-plate photo for EVERY plate (`High 3/4 Iso` + `Low Horizon Bed-Level View`)
     into `<output_dir>/<3mf_stem>_PlateAudit_3D.jpg` for mandatory AI `read_file` visual verification!

Usage:
  python scripts/audit_3mf_build_plate.py path/to/model.3mf [--out-dir dir] [--allow-pip] [--no-render]
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

try:
    from cosplaydad.config import find_blender_exe as _find_blender_exe

    BLENDER_BIN = Path(_find_blender_exe())
except Exception:
    BLENDER_BIN = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


def _parse_3mf_plates(tmf_path: Path) -> tuple[tuple[float, float, float], list[dict]]:
    """Extracts bed size + every plate's objects with exact world-on-plate meshes & slicer settings."""
    with zipfile.ZipFile(tmf_path, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        # Bed dimensions
        pa = ps.get("printable_area", ["0x0", "256x0", "256x256", "0x256"])
        xs = [float(p.split("x")[0]) for p in pa]
        ys = [float(p.split("x")[1]) for p in pa]
        bed_w, bed_d = max(xs) - min(xs), max(ys) - min(ys)
        bed_h = float(ps.get("printable_height", 256.0))
        global_sup = str(ps.get("enable_support", "0"))
        global_brim = float(ps.get("brim_width", "0") or 0)
        global_brim_type = str(ps.get("brim_type", "no_brim"))

        # Parse main 3dmodel.model for build item transforms & object component paths
        main_root = ET.fromstring(zf.read("3D/3dmodel.model"))
        ns_core = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
        ns_prod = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

        # Map object_id -> list of (submodel_path, sub_obj_id, comp_transform_4x4)
        obj_comps: dict[str, list[tuple[str, str, np.ndarray]]] = {}
        inline_meshes: dict[str, tuple[np.ndarray, np.ndarray]] = {}

        def _parse_mat(t_str: str | None) -> np.ndarray:
            M = np.eye(4, dtype=np.float64)
            if not t_str:
                return M
            vals = [float(x) for x in t_str.strip().split()]
            if len(vals) == 12:
                # 3MF 3x4 column-vector row-major? In 3MF spec: [m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32]
                # where p' = p * M_4x3 -> transpose into standard column-vector 4x4!
                M[0, 0], M[1, 0], M[2, 0] = vals[0], vals[1], vals[2]
                M[0, 1], M[1, 1], M[2, 1] = vals[3], vals[4], vals[5]
                M[0, 2], M[1, 2], M[2, 2] = vals[6], vals[7], vals[8]
                M[0, 3], M[1, 3], M[2, 3] = vals[9], vals[10], vals[11]
            return M

        def _read_mesh_el(mesh_el) -> tuple[np.ndarray, np.ndarray]:
            v_el = mesh_el.find(f"{{{ns_core}}}vertices")
            t_el = mesh_el.find(f"{{{ns_core}}}triangles")
            vs = np.array([[float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])] for v in v_el], dtype=np.float64)
            ts = np.array([[int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"])] for t in t_el], dtype=np.int64)
            return vs, ts

        res_el = main_root.find(f"{{{ns_core}}}resources")
        for o in res_el.findall(f"{{{ns_core}}}object"):
            oid = o.attrib["id"]
            comps_el = o.find(f"{{{ns_core}}}components")
            mesh_el = o.find(f"{{{ns_core}}}mesh")
            if comps_el is not None:
                lst = []
                for c in comps_el.findall(f"{{{ns_core}}}component"):
                    pth = c.attrib.get(f"{{{ns_prod}}}path", "/3D/3dmodel.model").lstrip("/")
                    coid = c.attrib["objectid"]
                    lst.append((pth, coid, _parse_mat(c.attrib.get("transform"))))
                obj_comps[oid] = lst
            elif mesh_el is not None:
                inline_meshes[oid] = _read_mesh_el(mesh_el)

        # Cache submodel files
        sub_cache: dict[str, dict[str, tuple[np.ndarray, np.ndarray]]] = {}
        def _get_submesh(pth: str, coid: str) -> tuple[np.ndarray, np.ndarray]:
            if pth == "3D/3dmodel.model":
                return inline_meshes[coid]
            if pth not in sub_cache:
                sr = ET.fromstring(zf.read(pth))
                mp = {}
                for so in sr.find(f"{{{ns_core}}}resources").findall(f"{{{ns_core}}}object"):
                    me = so.find(f"{{{ns_core}}}mesh")
                    if me is not None:
                        mp[so.attrib["id"]] = _read_mesh_el(me)
                sub_cache[pth] = mp
            return sub_cache[pth][coid]

        # Build item transforms indexed by (objectid, instance_idx)
        build_el = main_root.find(f"{{{ns_core}}}build")
        item_mats: dict[tuple[str, int], np.ndarray] = {}
        inst_counter: dict[str, int] = {}
        for it in build_el.findall(f"{{{ns_core}}}item"):
            oid = it.attrib["objectid"]
            idx = inst_counter.get(oid, 0)
            inst_counter[oid] = idx + 1
            item_mats[(oid, idx)] = _parse_mat(it.attrib.get("transform"))

        # Parse model_settings.config for plate assignments, names, and per-object overrides
        ms_root = ET.fromstring(zf.read("Metadata/model_settings.config"))
        obj_meta: dict[str, dict[str, str]] = {}
        obj_part_ext: dict[str, set[str]] = {}
        for o in ms_root.findall("object"):
            oid = o.attrib["id"]
            md = {m.attrib["key"]: m.attrib["value"] for m in o.findall("metadata") if "key" in m.attrib}
            obj_meta[oid] = md
            exts = set()
            for part_el in o.findall("part"):
                pmd = {m.attrib["key"]: m.attrib["value"] for m in part_el.findall("metadata") if "key" in m.attrib}
                exts.add(pmd.get("extruder", md.get("extruder", "1")))
            obj_part_ext[oid] = exts

        # Parse assemble offsets if any (Bambu Studio stores world plate origin offsets in build transforms!)
        plates_out = []
        for p in ms_root.findall("plate"):
            pmd = {m.attrib["key"]: m.attrib["value"] for m in p.findall("metadata") if "key" in m.attrib}
            pid = int(pmd.get("plater_id", len(plates_out) + 1))
            pname = pmd.get("plater_name", f"Plate {pid}")
            insts = p.findall("model_instance")
            raw_objs = []
            for mi in insts:
                imd = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("metadata") if "key" in m.attrib}
                oid = imd["object_id"]
                iidx = int(imd.get("instance_id", "0"))
                M_item = item_mats.get((oid, iidx), np.eye(4))
                # Assemble mesh for this object
                all_v, all_f = [], []
                sub_meshes: list[tuple[np.ndarray, np.ndarray]] = []
                v_off = 0
                if oid in obj_comps:
                    for pth, coid, M_comp in obj_comps[oid]:
                        vs, ts = _get_submesh(pth, coid)
                        M_tot = M_item @ M_comp
                        vh = np.hstack([vs, np.ones((len(vs), 1))])
                        vw = (vh @ M_tot.T)[:, :3]
                        sub_meshes.append((vw, ts))
                        all_v.append(vw)
                        all_f.append(ts + v_off)
                        v_off += len(vw)
                elif oid in inline_meshes:
                    vs, ts = inline_meshes[oid]
                    vh = np.hstack([vs, np.ones((len(vs), 1))])
                    vw = (vh @ M_item.T)[:, :3]
                    sub_meshes.append((vw, ts))
                    all_v.append(vw)
                    all_f.append(ts)
                if not all_v:
                    continue
                V = np.vstack(all_v)
                F = np.vstack(all_f)
                md = obj_meta.get(oid, {})
                sup = md.get("enable_support", global_sup) == "1"
                btype = md.get("brim_type", global_brim_type)
                bwid = float(md.get("brim_width", global_brim) or 0)
                if btype == "no_brim":
                    bwid = 0.0
                raw_objs.append({
                    "object_id": oid,
                    "name": md.get("name", f"Obj_{oid}"),
                    "verts": V,
                    "faces": F,
                    "sub_meshes": sub_meshes,
                    "is_multicolor_ams": len(sub_meshes) > 1 and len(obj_part_ext.get(oid, set())) > 1,
                    "enable_support": sup,
                    "brim_width": bwid,
                })

            # Normalize plate XY origin (Bambu Studio offsets Plate 2, 3, 4 by multiples of plate_pitch!)
            if raw_objs:
                all_xy = np.vstack([o["verts"][:, :2] for o in raw_objs])
                # Snap plate origin to nearest multiple of pitch (or center inside [0..bed_w, 0..bed_d])
                min_x, max_x = all_xy[:, 0].min(), all_xy[:, 0].max()
                min_y, max_y = all_xy[:, 1].min(), all_xy[:, 1].max()
                # Find grid tile origin (Bambu uses ~bed_w*1.2 or exact shift so plate fits inside [0, bed_w] x [0, bed_d])
                cx, cy = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y)
                # Shift only if outside [0, bed_w] x [0, bed_d]
                sx = 0.0
                sy = 0.0
                if cx < 0.0 or cx > bed_w:
                    sx = 0.5 * bed_w - cx
                if cy < 0.0 or cy > bed_d:
                    sy = 0.5 * bed_d - cy
                for o in raw_objs:
                    shift = np.array([sx, sy, 0.0])
                    o["verts"] = o["verts"] + shift
                    if o.get("sub_meshes"):
                        o["sub_meshes"] = [(sv + shift, sf) for sv, sf in o["sub_meshes"]]

            plates_out.append({"plate_id": pid, "name": pname, "objects": raw_objs})
    return (bed_w, bed_d, bed_h), plates_out


def audit_3mf(
    tmf_path: Path,
    out_dir: Path | None = None,
    allow_pip: bool = False,
    render_3d: bool = True,
    run_slicer_qa: bool = False,
) -> dict:
    bed_dims, plates = _parse_3mf_plates(tmf_path)
    bed_w, bed_d, bed_h = bed_dims
    failures: list[str] = []
    warnings: list[str] = []
    plate_reports = []

    print(f"\n==========================================================================")
    print(f"  3D BUILD-PLATE PRINTABILITY AUDIT: {tmf_path.name} ({bed_w:.0f}x{bed_d:.0f}x{bed_h:.0f} mm)")
    print(f"==========================================================================")

    for pl in plates:
        pid = pl["plate_id"]
        pname = pl["name"]
        print(f"\n  --- Plate {pid}: {pname} ({len(pl['objects'])} clickable object(s)) ---")
        bad_pchars = re.findall(r'[<>:/\\|?*"]', pname or "")
        if bad_pchars:
            failures.append(
                f"[P{pid}] INVALID BAMBU PLATE NAME ({pname!r} contains forbidden chars {sorted(set(bad_pchars))})"
            )
        obj_reports = []
        for obj in pl["objects"]:
            nm = obj["name"]
            tm = trimesh.Trimesh(vertices=obj["verts"], faces=obj["faces"], process=False)
            # For true multi-color AMS assemblies (2+ touching sub-parts with distinct extruders),
            # audit exterior surface geometry on their manifold union so internal color-mating seams
            # are not falsely flagged as floating islands or unsupported air overhangs!
            if obj.get("is_multicolor_ams") and len(obj.get("sub_meshes", [])) > 1:
                try:
                    import manifold3d as m3d

                    acc = None
                    for sv, sf in obj["sub_meshes"]:
                        m_part = m3d.Manifold(
                            m3d.Mesh(
                                vert_properties=np.asarray(sv, dtype=np.float32),
                                tri_verts=np.asarray(sf, dtype=np.uint32),
                            )
                        )
                        acc = m_part if acc is None else (acc + m_part)
                    if acc is not None and acc.num_tri() > 0:
                        um = acc.to_mesh()
                        tm = trimesh.Trimesh(
                            vertices=np.asarray(um.vert_properties, dtype=np.float64)[:, :3],
                            faces=np.asarray(um.tri_verts, dtype=np.int64),
                            process=False,
                        )
                except Exception:
                    pass
            trimesh.repair.fix_normals(tm)
            n_islands = len(tm.split(only_watertight=False))
            v = tm.vertices
            zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
            h = zmax - zmin
            fv = v[tm.faces]
            # True flat PEI contact area within 0.25 mm of Z=0
            flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
            z0_area = float(tm.area_faces[flat_bot].sum())
            low_v = v[v[:, 2] <= zmin + 0.30]
            if len(low_v) >= 2:
                bx = float(low_v[:, 0].max() - low_v[:, 0].min())
                by = float(low_v[:, 1].max() - low_v[:, 1].min())
            else:
                bx = by = 0.0
            min_span = min(bx, by)
            tip_ratio = h / max(min_span, 0.1)

            # Overhang area (>52 deg from vertical -> nz < -sin(52 deg) = -0.788, above Z=0.30)
            oh_mask = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
            oh_area = float(tm.area_faces[oh_mask].sum())
            oh_pct = 100.0 * oh_area / max(float(tm.area_faces.sum()), 1e-6)

            sup = obj["enable_support"]
            brim = obj["brim_width"]
            status = "PASS"
            reasons = []

            if not allow_pip and n_islands > 1:
                status = "FAIL"
                reasons.append(f"MERGED MULTI-PART OBJECT ({n_islands} disconnected parts fused into 1 object!)")
            bad_ochars = re.findall(r'[<>:/\\|?*"]', nm or "")
            if bad_ochars:
                status = "FAIL"
                reasons.append(f"INVALID BAMBU OBJECT NAME ({nm!r} contains forbidden chars {sorted(set(bad_ochars))})")
            if zmin > 0.15:
                status = "FAIL"
                reasons.append(f"FLOATING ABOVE BED (min_z={zmin:.2f} mm)")
            if not sup:
                if z0_area < 25.0:
                    status = "FAIL"
                    reasons.append(f"TINY UNSUPPORTED BED CONTACT (Z0_area={z0_area:.1f} mm2 < 25 mm2)")
                if h > 12.0 and tip_ratio > 4.5:
                    status = "FAIL"
                    reasons.append(f"HIGH TIP-OVER RISK (H={h:.1f}mm / base={min_span:.1f}mm -> ratio {tip_ratio:.1f} > 4.5)")
                if oh_pct > 18.0:
                    status = "FAIL"
                    reasons.append(f"EXCESSIVE UNSUPPORTED OVERHANG ({oh_pct:.1f}% > 18%)")
            else:
                if h > 100.0 and z0_area < 150.0 and brim < 8.0:
                    status = "FAIL"
                    reasons.append(f"TALL SUPPORTED SHELL NEEDS >=8mm BRIM (H={h:.1f}mm, Z0={z0_area:.1f}mm2, brim={brim:.0f}mm)")

            if status == "FAIL":
                failures.append(f"[P{pid} {nm}] " + "; ".join(reasons))

            flag_str = "OK" if status == "PASS" else "FAIL: " + "; ".join(reasons)
            print(
                f"      [{status}] {nm:34s} | isl={n_islands} | H={h:5.1f}mm | Z0={z0_area:6.1f}mm2 "
                f"({bx:5.1f}x{by:4.1f}) | sup={int(sup)} brim={brim:.0f} | oh={oh_pct:4.1f}% -> {flag_str}"
            )
            obj_reports.append({
                "name": nm,
                "status": status,
                "islands": n_islands,
                "min_z_mm": round(zmin, 3),
                "height_mm": round(h, 2),
                "z0_contact_area_mm2": round(z0_area, 1),
                "z0_contact_span_mm": [round(bx, 1), round(by, 1)],
                "tip_ratio": round(tip_ratio, 2),
                "enable_support": sup,
                "brim_width_mm": brim,
                "overhang_pct": round(oh_pct, 1),
                "reasons": reasons,
            })
        plate_reports.append({"plate_id": pid, "name": pname, "objects": obj_reports})

    # Optional ground-truth Bambu Studio CLI floating-region slicer QA gate (`--slicer`)
    slicer_qa_res = None
    if run_slicer_qa:
        from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings

        slicer_qa_res = audit_3mf_bambu_warnings(tmf_path, plate=0)
        if not slicer_qa_res.get("ok"):
            for w in slicer_qa_res.get("warnings") or []:
                failures.append(
                    f"[BAMBU SLICER P{w.get('plate', '?')}] {w.get('warning_message', 'Unknown slicer warning')}"
                )

    # Detect multi-plate / long-prop kits (>= 3 plates OR >= 600 mm summed major spans) so `long_prop_audit` isn't forgotten
    summed_span_mm = sum(
        max(
            float(o["height_mm"]),
            float(o["z0_contact_span_mm"][0]),
            float(o["z0_contact_span_mm"][1]),
        )
        for pr in plate_reports
        for o in pr["objects"]
    )
    long_prop_recommended = (len(plates) >= 3) or (summed_span_mm >= 600.0 and len(plates) >= 2)

    # Render mandatory 3D Isometric + Low-Horizon PEI Bed QA Sheet in Blender 5.2!
    audit_img_path = None
    if render_3d and BLENDER_BIN.exists():
        target_dir = out_dir if out_dir else tmf_path.parent
        target_dir.mkdir(parents=True, exist_ok=True)
        audit_img_path = target_dir / f"{tmf_path.stem}_PlateAudit_3D.jpg"
        _render_3d_plate_audit_sheet(plates, bed_dims, tmf_path.name, audit_img_path)

    report = {
        "file": str(tmf_path),
        "bed_mm": [bed_w, bed_d, bed_h],
        "passed": len(failures) == 0,
        "failures": failures,
        "warnings": warnings,
        "plates": plate_reports,
        "visual_audit_sheet": str(audit_img_path) if audit_img_path else None,
        "slicer_qa": slicer_qa_res,
        "long_prop_recommended": long_prop_recommended,
    }
    print(f"\n  >>> 3D BUILD-PLATE AUDIT RESULT: {'PASSED (0 FAILURES)' if not failures else f'FAILED ({len(failures)} FAILURES)'}")
    for f in failures:
        print(f"      [FAIL] {f}")
    if long_prop_recommended:
        print(
            f"  >>> [LONG-PROP CHECK RECOMMENDED] Multi-plate kit ({len(plates)} plates, ~{summed_span_mm:.0f} mm combined span) — "
            f"for rifles/staffs/swords >=600mm also run: cd3d qa --long-prop \"{tmf_path}\""
        )
    if audit_img_path:
        print(f"  >>> MANDATORY AI VISUAL SIGN-OFF SHEET: {audit_img_path}")
    return report


def _render_3d_plate_audit_sheet(plates: list[dict], bed_dims: tuple[float, float, float], title: str, out_jpg: Path) -> None:
    """Exports every plate's positioned objects to temp STLs and renders High 3/4 Iso + Low Horizon Bed View per plate!"""
    bed_w, bed_d, _ = bed_dims
    with tempfile.TemporaryDirectory(prefix="plate_audit_3d_") as tmp:
        tmp_p = Path(tmp)
        manifest = {"bed_w": bed_w, "bed_d": bed_d, "plates": []}
        for pl in plates:
            p_entry = {"plate_id": pl["plate_id"], "name": pl["name"], "objs": []}
            for idx, o in enumerate(pl["objects"]):
                stl_p = tmp_p / f"p{pl['plate_id']}_o{idx}.stl"
                trimesh.Trimesh(vertices=o["verts"], faces=o["faces"], process=False).export(str(stl_p))
                p_entry["objs"].append({"stl": str(stl_p), "name": o["name"], "sup": o["enable_support"]})
            manifest["plates"].append(p_entry)
        man_p = tmp_p / "manifest.json"
        man_p.write_text(json.dumps(manifest), encoding="utf-8")

        bl_code = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

man_path = Path(sys.argv[sys.argv.index('--') + 1])
out_dir = man_path.parent
data = json.loads(man_path.read_text(encoding='utf-8'))
MM = 0.001
bw, bd = data['bed_w'], data['bed_d']

PALETTE = [
    (0.86, 0.89, 0.94),
    (0.22, 0.78, 0.92),
    (0.95, 0.72, 0.24),
    (0.32, 0.85, 0.56),
    (0.92, 0.44, 0.68),
    (0.68, 0.54, 0.96),
    (0.94, 0.55, 0.30),
]

def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        for dt in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = dt; prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices: d.use = (d.type == dt)
                    sc.cycles.device = 'GPU'
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 28; sc.cycles.use_denoising = True
    sc.render.resolution_x = 1100; sc.render.resolution_y = 760
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.05
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.04, 0.05, 0.07, 1.0)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.45

    # Build textured dark PEI plate at Z = 0 with crisp border!
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.5*bw*MM, 0.5*bd*MM, -0.0002))
    bed = bpy.context.active_object
    bed.scale = (bw*MM, bd*MM, 1.0)
    bm = bpy.data.materials.new('PEI')
    bm.use_nodes = True
    nt = bm.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.55
    tex = nt.nodes.new('ShaderNodeTexChecker')
    tex.inputs['Scale'].default_value = bw / 16.0
    tex.inputs['Color1'].default_value = (0.07, 0.08, 0.11, 1.0)
    tex.inputs['Color2'].default_value = (0.10, 0.12, 0.16, 1.0)
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bed.data.materials.append(bm)

    # Lights
    for nm, loc, e, sz in [
        ('K', (bw*0.5-260, bd*0.5-280, 360), 14.0, 320),
        ('F', (bw*0.5+300, bd*0.5+240, 260), 8.0, 360),
    ]:
        ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = e; ld.size = sz*MM
        lo = bpy.data.objects.new(nm, ld); bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc)*MM
        lo.rotation_euler = ((Vector((bw*0.5, bd*0.5, 30))-Vector(loc))*MM).to_track_quat('-Z','Y').to_euler()

def set_cam(loc, tgt, lens=48):
    cd = bpy.data.cameras.new('C'); cd.lens = lens; cd.clip_start = 0.005
    co = bpy.data.objects.new('C', cd); bpy.context.collection.objects.link(co)
    co.location = Vector(loc)*MM
    co.rotation_euler = ((Vector(tgt)-Vector(loc))*MM).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.camera = co

for pl in data['plates']:
    setup_scene()
    max_z = 25.0
    for idx, o in enumerate(pl['objs']):
        bpy.ops.wm.stl_import(filepath=o['stl'])
        obj = bpy.context.active_object
        obj.scale = (MM, MM, MM); bpy.ops.object.transform_apply(scale=True)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(32))
        mat = bpy.data.materials.new(f'M_{idx}')
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes['Principled BSDF']
        col = PALETTE[idx % len(PALETTE)]
        bsdf.inputs['Base Color'].default_value = (*col, 1.0)
        bsdf.inputs['Roughness'].default_value = 0.34
        obj.data.materials.append(mat)
        bb_max_z = max(v.co.z for v in obj.data.vertices) / MM
        max_z = max(max_z, bb_max_z)

    pid = pl['plate_id']
    # View 1: High 3/4 Iso over PEI Bed
    set_cam((bw*0.5 - 235, bd*0.5 - 260, max(230, max_z*1.45)), (bw*0.5, bd*0.5, min(65, max_z*0.35)), lens=46)
    bpy.context.scene.render.filepath = str(out_dir / f'p{pid}_iso.png')
    bpy.ops.render.render(write_still=True)

    # View 2: LOW BED-HORIZON SIDE VIEW (catches knife-edges, floating curves & tip-over risk IMMEDIATELY!)
    set_cam((bw*0.5 - 320, bd*0.5 - 90, max(26, max_z*0.22)), (bw*0.5, bd*0.5, max(12, max_z*0.25)), lens=52)
    bpy.context.scene.render.filepath = str(out_dir / f'p{pid}_horizon.png')
    bpy.ops.render.render(write_still=True)
"""
        bl_py = tmp_p / "render_plates.py"
        bl_py.write_text(bl_code, encoding="utf-8")
        from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock

        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [
                    str(BLENDER_BIN),
                    "--background",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(bl_py),
                    "--",
                    str(man_p),
                ],
                capture_output=True, text=True, timeout=240,
            )
        if res.returncode != 0:
            raise RuntimeError(
                f"3D plate audit Blender render failed (rc={res.returncode}):\n{res.stderr[-1800:]}"
            )

        # Composite into crisp vertical plate-by-plate sheet via Pillow!
        n_p = len(plates)
        W = 2240
        row_h = 815
        H = 92 + n_p * row_h
        sheet = Image.new("RGB", (W, H), (12, 15, 22))
        d = ImageDraw.Draw(sheet)
        try:
            ft = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 38)
            fl = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 26)
        except Exception:
            ft = fl = ImageFont.load_default()
        d.text((32, 24), f"3D BUILD-PLATE ORIENTATION AUDIT — {title}", fill=(248, 250, 252), font=ft)

        for idx, pl in enumerate(plates):
            pid = pl["plate_id"]
            y0 = 88 + idx * row_h
            im_iso = Image.open(tmp_p / f"p{pid}_iso.png").convert("RGB")
            im_hor = Image.open(tmp_p / f"p{pid}_horizon.png").convert("RGB")
            sheet.paste(im_iso, (14, y0 + 44))
            sheet.paste(im_hor, (1126, y0 + 44))
            d.rectangle([14, y0, W - 14, y0 + 42], fill=(16, 22, 34))
            d.text((28, y0 + 7), f"PLATE {pid} ({len(pl['objects'])} SEPARATE OBJECTS): {pl['name']}   [LEFT: 3/4 ISO  |  RIGHT: LOW BED-HORIZON CHECK]", fill=(34, 211, 238), font=fl)

        sheet.save(out_jpg, quality=93)


def main() -> None:
    ap = argparse.ArgumentParser(description="Mandatory 3D Build-Plate Orientation & Printability QA Gate")
    ap.add_argument("tmf", type=Path, help="Path to .3mf file to audit")
    ap.add_argument("--out-dir", type=Path, default=None, help="Directory to save 3D plate audit JPG")
    ap.add_argument("--allow-pip", action="store_true", help="Allow multi-island print-in-place objects")
    ap.add_argument("--no-render", action="store_true", help="Skip Blender 3D build-plate render")
    ap.add_argument("--slicer", action="store_true", help="Also run real Bambu Studio CLI floating-region slicer QA")
    args = ap.parse_args()

    rep = audit_3mf(
        args.tmf,
        out_dir=args.out_dir,
        allow_pip=args.allow_pip,
        render_3d=not args.no_render,
        run_slicer_qa=bool(args.slicer),
    )
    if not rep["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
