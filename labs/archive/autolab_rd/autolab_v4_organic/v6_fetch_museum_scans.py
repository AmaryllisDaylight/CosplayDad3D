#!/usr/bin/env python3
"""
AutoLab V6 — Smithsonian Institution CC0 Public-Domain Museum Osteology Fetcher & Clay Auditor
==============================================================================================
Downloads verified CC0 Public-Domain 150k-polygon Smithsonian 3D Digitization (`3d.si.edu`)
museum laser/CT scans (ZERO Tripo, 100% open-science public domain):
  1. `si_whitetailed_deer_skull.glb`  — White-tailed Deer Skull (`PALDEERSKULL-150k-4096-high.glb`)
  2. `si_canis_dirus_skull.glb`       — Ice-Age Dire Wolf (`Canis_dirus_Leidy-150k-4096-high.glb`)
  3. `si_tomistoma_croc_skull.glb`    — Fossil Crocodilian (`Tomistoma_americana_Sellards,_1915-150k-4096-high.glb`)
  4. `si_allosaurus_claw.glb`         — Theropod Talon (`Allosaurus_fragilis_Marsh__1877-150k-4096-high.glb`)

Converts each GLB to clean centered STL in Blender 5.2, prints exact bounding boxes & axes,
and renders a 3-angle neutral matte clay sheet (`cc0_museum_scans_audit.jpg`) for inspection!
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from cosplaydad.config import find_blender_exe, find_drive_root

SPECIMENS = {
    "si_deer_skull": (
        "SMITHSONIAN CC0: WHITE-TAILED DEER SKULL (O3)",
        "https://3d-api.si.edu/content/document/3d_package:fcc69841-d8be-4103-be0f-143e374c9ce6/PALDEERSKULL-150k-4096-high.glb",
    ),
    "si_direwolf_skull": (
        "SMITHSONIAN CC0: CANIS DIRUS DIRE WOLF (O2)",
        "https://3d-api.si.edu/content/document/3d_package:6796319b-6445-435f-994b-2f40fd8d08e4/Canis_dirus_Leidy-150k-4096-high.glb",
    ),
    "si_croc_skull": (
        "SMITHSONIAN CC0: TOMISTOMA CROCODILIAN SKULL (O1)",
        "https://3d-api.si.edu/content/document/3d_package:f7c0b3a8-384a-4972-8416-8feef636f789/Tomistoma_americana_Sellards,_1915-150k-4096-high.glb",
    ),
    "si_allosaurus_claw": (
        "SMITHSONIAN CC0: ALLOSAURUS FRAGILIS CLAW (O1)",
        "https://3d-api.si.edu/content/document/3d_package:5ea6957a-316c-44e6-953d-13a5e339c92c/Allosaurus_fragilis_Marsh__1877-150k-4096-high.glb",
    ),
}


def _blender_inspect_source() -> str:
    return r'''
import json, math, sys, bpy, mathutils
from pathlib import Path

def make_clay():
    m = bpy.data.materials.new("V6ScanClay")
    m.use_nodes = True; nt = m.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.08
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.11, 0.12, 0.14, 1.0)
    mix.inputs["B"].default_value = (0.50, 0.51, 0.54, 1.0)
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0; bsdf.inputs["Roughness"].default_value = 0.56
    return m

def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt; prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices: d.use = (d.type == dt)
                    sc.cycles.device = "GPU"; break
            except Exception: pass
    except Exception: sc.cycles.device = "CPU"
    try: sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception: pass
    return sc

cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
meta = {}
for item in cfg["items"]:
    sc = setup_scene()
    bpy.ops.import_scene.gltf(filepath=item["glb"])
    meshes = [o for o in sc.objects if o.type == "MESH"]
    for o in sc.objects: o.select_set(False)
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1: bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    pts = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
    cx, cy, cz = 0.5*(min(xs)+max(xs)), 0.5*(min(ys)+max(ys)), 0.5*(min(zs)+max(zs))
    dx, dy, dz = max(1e-4, max(xs)-min(xs)), max(1e-4, max(ys)-min(ys)), max(1e-4, max(zs)-min(zs))
    span = max(dx, dy, dz)
    # Normalize to 150mm max dimension centered at origin for clean inspection & STL export!
    s_fac = 150.0 / span
    obj.location = (-cx, -cy, -cz)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    obj.scale = (s_fac, s_fac, s_fac)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.wm.stl_export(filepath=item["stl"], export_selected_objects=True, ascii_format=False)
    meta[item["key"]] = {
        "raw_dims": [round(dx, 5), round(dy, 5), round(dz, 5)],
        "norm_dims_mm": [round(dx*s_fac, 1), round(dy*s_fac, 1), round(dz*s_fac, 1)],
        "tris": len(obj.data.polygons),
    }

    for p in obj.data.polygons: p.use_smooth = True
    obj.data.materials.clear(); obj.data.materials.append(make_clay())
    # Set AO distance in mm scale!
    obj.data.materials[0].node_tree.nodes["Ambient Occlusion"].inputs["Distance"].default_value = 14.0
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (0.86, 0.88, 0.90, 1.0); bg.inputs["Strength"].default_value = 0.45
    d = 320.0; be = d*d*4.5; tp = mathutils.Vector((0,0,0))
    def area(n, loc, e, sx, sy, col):
        ld = bpy.data.lights.new(n, "AREA"); ld.shape = "RECTANGLE"; ld.energy = e; ld.size = sx; ld.size_y = sy; ld.color = col
        lo = bpy.data.objects.new(n, ld); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (tp - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    area("Key", (-d*0.9, -d*0.85, d*0.45), be*2.2, 80, 180, (1.0, 0.97, 0.92))
    area("Fill", (d*1.0, -d*0.6, -d*0.2), be*0.5, 130, 180, (0.85, 0.92, 1.0))
    area("Rim", (d*0.6, d*1.1, d*0.4), be*1.7, 90, 180, (1.0, 0.93, 0.84))
    cd = bpy.data.cameras.new("C"); cd.lens = 85.0; cd.sensor_width = 36.0; cd.sensor_height = 24.0; cd.sensor_fit = "VERTICAL"
    cd.clip_start = 0.5; cd.clip_end = 5000.0
    co = bpy.data.objects.new("C", cd); sc.collection.objects.link(co); sc.camera = co
    sc.render.image_settings.file_format = "PNG"; sc.render.resolution_x = 480; sc.render.resolution_y = 360
    dist = (0.5 * 150.0 * 1.25) / ((cd.sensor_height*0.5)/cd.lens) + 60.0
    # Render 4 orthogonal views: Front (-Y), Right (+X), Top (+Z), 3/4 Oblique!
    for vi, (az, el) in enumerate([(0, 4), (90, 4), (0, 82), (-38, 22)]):
        ar, er = math.radians(az), math.radians(el)
        co.location = (dist*math.cos(er)*math.sin(ar), -dist*math.cos(er)*math.cos(ar), dist*math.sin(er))
        co.rotation_euler = (tp - co.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = item["out_prefix"] + f"_v{vi}.png"
        bpy.ops.render.render(write_still=True)

Path(cfg["meta_out"]).write_text(json.dumps(meta, indent=2), encoding="utf-8")
'''


def main() -> None:
    from PIL import Image, ImageDraw, ImageFont

    scan_dir = find_drive_root() / "06_Parametric_Suites" / "13_AutoLab_V4_Organic_Sculpt" / "05_V6_Museum_Sculpt" / "00_CC0_Museum_Scans"
    scan_dir.mkdir(parents=True, exist_ok=True)

    items = []
    for key, (title, url) in SPECIMENS.items():
        glb_p = scan_dir / f"{key}.glb"
        if not glb_p.is_file() or glb_p.stat().st_size < 10_000:
            print(f"[FETCH] Downloading {key} from Smithsonian 3D CC0...")
            req = urllib.request.Request(url, headers={"User-Agent": "CosplayDad3D-AutoLabV6/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                glb_p.write_bytes(r.read())
            print(f"  Saved {glb_p.name} ({glb_p.stat().st_size / 1e6:.2f} MB)")
        else:
            print(f"[CACHED] {glb_p.name} ({glb_p.stat().st_size / 1e6:.2f} MB)")
        items.append({
            "key": key,
            "title": title,
            "glb": str(glb_p),
            "stl": str(scan_dir / f"{key}_norm150.stl"),
            "out_prefix": str(scan_dir / f"_clay_{key}"),
        })

    sp = scan_dir / "_inspect_scans.py"
    sp.write_text(_blender_inspect_source(), encoding="utf-8")
    meta_out = scan_dir / "scans_meta.json"
    t0 = time.perf_counter()
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(sp), "--",
         json.dumps({"items": items, "meta_out": str(meta_out)})],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Blender scan audit failed:\n{res.stderr[-2000:]}\n{res.stdout[-800:]}")
    meta = json.loads(meta_out.read_text(encoding="utf-8"))
    print(f"[V6_SCANS] Converted & rendered {len(items)} Smithsonian CC0 scans in {time.perf_counter()-t0:.1f}s")
    for k, v in meta.items():
        print(f"  {k}: tris={v['tris']:,} | norm_dims_mm={v['norm_dims_mm']}")

    # Compose 4-view contact sheet!
    tw, th = 440, 330
    W, hdr_h, rh = tw * 4 + 30, 56, 30
    H = hdr_h + len(items) * (th + rh + 8) + 12
    board = Image.new("RGB", (W, H), (14, 17, 23))
    d = ImageDraw.Draw(board)
    f_big = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 22)
    f_med = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 15)
    f_sm = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 13)
    d.text((16, 14), "AUTOLAB V6 — SMITHSONIAN CC0 PUBLIC DOMAIN 150K MUSEUM OSTEOLOGY SCANS (4-VIEW AUDIT)", fill=(246, 222, 150), font=f_big)
    vlabels = ["VIEW 0: -Y (FRONT)", "VIEW 1: +X (RIGHT)", "VIEW 2: +Z (TOP)", "VIEW 3: 3/4 OBLIQUE"]
    y = hdr_h
    for it in items:
        m = meta[it["key"]]
        d.rectangle([10, y, W - 10, y + rh], fill=(26, 32, 42))
        d.text((18, y + 7), f"{it['title']}  |  {m['tris']:,} tris  |  XYZ_mm={m['norm_dims_mm']}", fill=(120, 215, 255), font=f_med)
        y += rh
        for vi, vl in enumerate(vlabels):
            p = Path(it["out_prefix"] + f"_v{vi}.png")
            if p.is_file():
                im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
                x0 = 10 + vi * (tw + 3)
                board.paste(im, (x0, y))
                d.rectangle([x0, y + th - 22, x0 + 185, y + th], fill=(16, 20, 26))
                d.text((x0 + 8, y + th - 19), vl, fill=(228, 234, 244), font=f_sm)
                p.unlink(missing_ok=True)
        y += th + 8
    out_jpg = scan_dir / "cc0_museum_scans_audit.jpg"
    board.save(out_jpg, quality=92)
    print(f"[V6_SCANS] Saved audit board: {out_jpg}")


if __name__ == "__main__":
    main()
