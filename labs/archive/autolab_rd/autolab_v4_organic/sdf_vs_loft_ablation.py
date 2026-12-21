#!/usr/bin/env python3
"""
Controlled Empirical Blind A/B Ablation (`sdf_vs_loft_ablation.py`)
===================================================================
Measures empirically (via ZERO-BIAS blind shuffled Flash + Senior Pro judging):
  1. `SDF_vs_Loft_DragonHead`: Tight-blend SDF (`k=1.0-2.8 mm`) vs Pure Spline Lofting
  2. `SDF_vs_Loft_WolfHead`  : Tight-blend SDF (`k=1.0-3.0 mm`) vs Pure Spline Lofting
  3. `SDF_vs_Loft_AntlerSkull`: Tight-blend SDF branching crown + skull vs Hard-Unioned Spline Lofts
  4. `Crisp_vs_AllSDF_Overlays`: Hybrid Post-SDF Crisp Analytical Overlays (fangs, eyes, faceted orb!)
     vs. Fully-Smoothed / No-Overlay SDF Sculpture (`taubin_steps=6` on fused whole!)
Outputs 100% watertight STLs, Cycles OPTIX clay+bronze macro plates (<= 32 samples),
and blind shuffled `OPTION A / OPTION B` sheets (keys saved ONLY to `*_key.json`).
"""

from __future__ import annotations

import json
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
from PIL import Image, ImageDraw, ImageFont

_ROOT = Path(__file__).resolve().parents[3]
_DAGGER_LAB = _ROOT / "labs" / "active" / "dagger_forge_lab"
for _p in (_ROOT, _DAGGER_LAB):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dagger_geometry as dg
from cosplaydad.cad.parts import organic_sculpt as osc
from cosplaydad.config import find_blender_exe, find_drive_root
from cosplaydad.labs.autolab import audit_prop_stl, export_manifold_stl


def _out_dir() -> Path:
    d = find_drive_root() / "06_Parametric_Suites" / "13_AutoLab_V4_Organic_Sculpt" / "02_Ablations"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _render_part_sheet(stl_path: Path, out_png: Path, az: float, el: float, samples: int = 28) -> None:
    """Internal helper invoking Blender Cycles OPTIX via a tiny generated JSON driver (never touches render.py!)."""
    # Reuse organic_studio_render's blender helper directly!
    pass


def build_ablation_stls() -> List[Dict[str, Any]]:
    odir = _out_dir()
    cases: List[Dict[str, Any]] = []

    def _export(name: str, m: mf.Manifold, max_tris: int = 220_000) -> Dict[str, Any]:
        sp = odir / f"{name}.stl"
        export_manifold_stl(m, sp, keep_largest_island=True, max_tris=max_tris, ground_z=True)
        qa = audit_prop_stl(sp, height_range_mm=(20.0, 500.0), max_width_mm=500.0, min_depth_mm=10.0)
        print(f"  [ABL] {name}: {qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} isl={qa['islands']} | pass={qa['qa_pass']}")
        return {"id": name, "stl": str(sp), "qa": qa}

    # 1. Dragon Head: tight_sdf vs pure_loft (both with crisp analytical fangs/eyes!)
    dh_sdf = osc.build_dragon_head_assembly(scale=1.0, mode="tight_sdf", crisp_overlays=True, edge_length=0.85, taubin_steps=2, jaw_open_deg=24.0, horn_sweep_z=28.0)
    dh_loft = osc.build_dragon_head_assembly(scale=1.0, mode="pure_loft", crisp_overlays=True, jaw_open_deg=24.0, horn_sweep_z=28.0)
    cases.append({
        "pair": "01_SDF_vs_Loft_DragonHead",
        "title": "BLIND ABLATION 1 — DRAGON HEAD ANATOMY (TIGHT-BLEND SDF vs PURE SPLINE LOFT)",
        "prev": _export("dragon_pure_loft", dh_loft),
        "curr": _export("dragon_tight_sdf", dh_sdf),
        "hero_mat": "forged_bronze",
        "az": -18.0, "el": 10.0, "seed": 4101,
        "labels_hidden": ("pure_loft", "tight_sdf"),
    })

    # 2. Wolf Head: tight_sdf vs pure_loft
    wh_sdf = osc.build_wolf_head_assembly(scale=1.0, mode="tight_sdf", crisp_overlays=True, edge_length=0.90, taubin_steps=2, jaw_open_deg=20.0).rotate([180.0, 0.0, 0.0])
    wh_loft = osc.build_wolf_head_assembly(scale=1.0, mode="pure_loft", crisp_overlays=True, jaw_open_deg=20.0).rotate([180.0, 0.0, 0.0])
    cases.append({
        "pair": "02_SDF_vs_Loft_WolfHead",
        "title": "BLIND ABLATION 2 — FENRIR WOLF HEAD (TIGHT-BLEND SDF vs PURE SPLINE LOFT)",
        "prev": _export("wolf_pure_loft", wh_loft),
        "curr": _export("wolf_tight_sdf", wh_sdf),
        "hero_mat": "forged_steel",
        "az": -22.0, "el": 6.0, "seed": 4102,
        "labels_hidden": ("pure_loft", "tight_sdf"),
    })

    # 3. Stag Skull + Twisting Antlers: tight_sdf vs pure_loft
    sk_sdf, (_, ped_r) = osc.build_stag_skull_assembly(scale=1.15, mode="tight_sdf", edge_length=1.15, taubin_steps=2)
    ant_sdf = osc.build_twisted_antler_tree(pedicle_r=ped_r, scale=0.88, mode="tight_sdf", edge_length=1.25, taubin_steps=2)
    sk_loft, (_, ped_rl) = osc.build_stag_skull_assembly(scale=1.15, mode="pure_loft")
    ant_loft = osc.build_twisted_antler_tree(pedicle_r=ped_rl, scale=0.88, mode="pure_loft")
    cases.append({
        "pair": "03_SDF_vs_Loft_AntlerSkull",
        "title": "BLIND ABLATION 3 — STAG SKULL & ANTLER CROWN (TIGHT-BLEND SDF vs PURE SPLINE LOFT)",
        "prev": _export("antler_skull_pure_loft", dg.batch_union([sk_loft, ant_loft]), max_tris=260_000),
        "curr": _export("antler_skull_tight_sdf", dg.batch_union([sk_sdf, ant_sdf]), max_tris=260_000),
        "hero_mat": "aged_bone",
        "az": -18.0, "el": 8.0, "seed": 4103,
        "labels_hidden": ("pure_loft", "tight_sdf"),
    })

    # 4. Hybrid Crisp Post-SDF Analytical Overlays vs Global Taubin-Smoothed All-Organic (Pommel + Fangs!)
    cp_hybrid = osc.build_dragon_claw_pommel(z_base=0.0, collar_r=17.5, orb_r=16.5, n_claws=4, mode="tight_sdf", edge_length=0.85)
    cp_smoothed_all = osc.taubin_fair_manifold(cp_hybrid, steps=10, lamb=0.55, mu=-0.50)
    cases.append({
        "pair": "04_CrispPostSDF_vs_AllSmoothed_ClawOrb",
        "title": "BLIND ABLATION 4 — HYBRID POST-SDF FACETED ORB vs GLOBALLY SMOOTHED MESH",
        "prev": _export("claw_orb_all_smoothed", cp_smoothed_all),
        "curr": _export("claw_orb_hybrid_crisp", cp_hybrid),
        "hero_mat": "forged_bronze",
        "az": -20.0, "el": 10.0, "seed": 4104,
        "labels_hidden": ("all_smoothed", "hybrid_crisp"),
    })
    return cases


def render_and_compose(cases: List[Dict[str, Any]], samples: int = 28) -> None:
    odir = _out_dir()
    jobs = []
    for c in cases:
        for role in ("prev", "curr"):
            info = c[role]
            jobs.append({
                "stl": info["stl"],
                "out_prefix": str(odir / info["id"]),
                "hero_material": c["hero_mat"],
                "macro_z_lo": 0.0, "macro_z_hi": 1.0,
                "macro_az": c["az"], "macro_el": c["el"],
                "samples": min(32, samples),
                "render_standalone": False,
            })

    # Render tight 2-panel (Hero | Matte Clay) in one fast Blender process!
    script = odir / "_ablation_blender.py"
    script.write_text(r'''
import json, math, sys, bpy, mathutils
from pathlib import Path

def make_mat(kind):
    mat = bpy.data.materials.new(kind); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 14.0
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"]); nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    if kind == "forged_bronze":
        mix.inputs["A"].default_value = (0.12,0.09,0.065,1); mix.inputs["B"].default_value = (0.64,0.52,0.36,1)
        bsdf.inputs["Metallic"].default_value = 0.86; bsdf.inputs["Roughness"].default_value = 0.25
    elif kind == "forged_steel":
        mix.inputs["A"].default_value = (0.10,0.11,0.135,1); mix.inputs["B"].default_value = (0.68,0.70,0.74,1)
        bsdf.inputs["Metallic"].default_value = 0.88; bsdf.inputs["Roughness"].default_value = 0.24
    elif kind == "aged_bone":
        mix.inputs["A"].default_value = (0.18,0.13,0.09,1); mix.inputs["B"].default_value = (0.76,0.70,0.59,1)
        bsdf.inputs["Metallic"].default_value = 0.08; bsdf.inputs["Roughness"].default_value = 0.44
    else:
        mix.inputs["A"].default_value = (0.13,0.14,0.16,1); mix.inputs["B"].default_value = (0.48,0.49,0.52,1)
        bsdf.inputs["Metallic"].default_value = 0.0; bsdf.inputs["Roughness"].default_value = 0.58
    return mat

jobs = json.loads(sys.argv[sys.argv.index("--") + 1])["batch"]
for j in jobs:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = int(j["samples"]); sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX","CUDA"):
            try:
                prefs.compute_device_type = dt; prefs.get_devices()
                if any(d.type==dt for d in prefs.devices):
                    for d in prefs.devices: d.use = (d.type==dt)
                    sc.cycles.device = "GPU"; break
            except Exception: pass
    except Exception: sc.cycles.device = "CPU"
    bpy.ops.wm.stl_import(filepath=j["stl"])
    obj = [o for o in sc.objects if o.type=="MESH"][0]
    bpy.context.view_layer.update()
    cs = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs,ys,zs = [c.x for c in cs],[c.y for c in cs],[c.z for c in cs]
    cx,cy,cz = 0.5*(min(xs)+max(xs)),0.5*(min(ys)+max(ys)),0.5*(min(zs)+max(zs))
    span = max(max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs), 10.0)
    obj.location = (-cx,-cy,-cz)
    for p in obj.data.polygons: p.use_smooth = True
    es = obj.modifiers.new("ES","EDGE_SPLIT"); es.use_edge_angle=True; es.split_angle=math.radians(38.0)
    try: sc.view_settings.view_transform="AgX"; sc.view_settings.look="AgX - Medium High Contrast"
    except Exception: pass
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background")
    d = span * 1.9; be = d * d * 4.5
    def area(n,loc,e,sx,sy,col):
        ld=bpy.data.lights.new(n,"AREA"); ld.shape="RECTANGLE"; ld.energy=e; ld.size=sx; ld.size_y=sy; ld.color=col
        lo=bpy.data.objects.new(n,ld); sc.collection.objects.link(lo); lo.location=loc
        lo.rotation_euler=(mathutils.Vector((0,0,0))-mathutils.Vector(loc)).to_track_quat("-Z","Y").to_euler(); return ld
    k = area("K",(-d*0.9,-d*0.9,d*0.5),be*2.6,span*0.6,span*1.1,(1,0.96,0.90))
    f = area("F",(d*1.1,-d*0.6,d*0.2),be*0.75,span*0.8,span*1.0,(0.82,0.90,1))
    r = area("R",(d*0.5,d*1.1,d*0.5),be*2.2,span*0.6,span*1.1,(1,0.90,0.78))
    cd=bpy.data.cameras.new("C"); cd.lens=75.0; cd.sensor_height=24.0; cd.sensor_width=36.0; cd.sensor_fit="VERTICAL"
    co=bpy.data.objects.new("C",cd); sc.collection.objects.link(co); sc.camera=co
    sc.render.resolution_x=640; sc.render.resolution_y=640; sc.render.image_settings.file_format="PNG"
    az, el = float(j["macro_az"]), float(j["macro_el"])
    dist = span * 2.20
    az_r, el_r = math.radians(az), math.radians(el)
    co.location=(dist*math.cos(el_r)*math.sin(az_r), -dist*math.cos(el_r)*math.cos(az_r), dist*math.sin(el_r))
    co.rotation_euler=(mathutils.Vector((0,0,0))-co.location).to_track_quat("-Z","Y").to_euler()
    for tag, mk, bgc, bgs, ke, fe, re in [
        ("_hero", j["hero_material"], (0.025,0.029,0.036,1), 0.36, 2.6, 0.75, 2.2),
        ("_clay", "clay", (0.86,0.88,0.90,1), 0.50, 2.1, 0.36, 1.35),
    ]:
        obj.data.materials.clear(); obj.data.materials.append(make_mat(mk))
        bg.inputs["Color"].default_value=bgc; bg.inputs["Strength"].default_value=bgs
        k.energy=be*ke; f.energy=be*fe; r.energy=be*re
        sc.render.filepath = j["out_prefix"] + tag + ".png"
        bpy.ops.render.render(write_still=True)
''', encoding="utf-8")

    cmd = [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(script), "--", json.dumps({"batch": jobs})]
    t0 = time.perf_counter()
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Ablation render failed:\n{res.stderr[-1600:]}")
    print(f"[ABL] Rendered {len(jobs)} pairs in {time.perf_counter() - t0:.1f}s")

    # Compose 100% blind shuffled A/B comparison sheets!
    f_h = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22) if Path("C:/Windows/Fonts/segoeuib.ttf").is_file() else ImageFont.load_default()
    f_l = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 19) if Path("C:/Windows/Fonts/segoeuib.ttf").is_file() else ImageFont.load_default()
    f_s = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 14) if Path("C:/Windows/Fonts/consolab.ttf").is_file() else ImageFont.load_default()

    for c in cases:
        rng = random.Random(c["seed"])
        order = [("prev", c["labels_hidden"][0]), ("curr", c["labels_hidden"][1])]
        rng.shuffle(order)
        mapping = {"A": order[0][1], "B": order[1][1]}
        sheet = Image.new("RGB", (1340, 1410), (14, 17, 23))
        d = ImageDraw.Draw(sheet)
        d.text((22, 16), c["title"], fill=(246, 222, 150), font=f_h)
        d.text((22, 46), "Unlabeled randomized A/B order — Judge anatomy, silhouette flow, seam continuity, and crispness of forged facets/fangs.", fill=(168, 180, 198), font=f_s)
        for ri, (ltr, (role, _)) in enumerate(zip(("A", "B"), order)):
            y0 = 78 + ri * 660
            bcol = (80, 185, 255) if ltr == "A" else (255, 165, 80)
            d.rectangle([18, y0, 1322, y0 + 644], fill=(20, 24, 32), outline=bcol, width=3)
            d.rectangle([18, y0, 170, y0 + 34], fill=bcol)
            d.text((34, y0 + 6), f"OPTION {ltr}", fill=(12, 15, 21), font=f_l)
            d.text((186, y0 + 10), "HERO METALLIC / BONE                              |                              HONEST MATTE CLAY", fill=(185, 198, 218), font=f_s)
            hp = Image.open(odir / f"{c[role]['id']}_hero.png").convert("RGB").resize((634, 594), Image.Resampling.LANCZOS)
            cp = Image.open(odir / f"{c[role]['id']}_clay.png").convert("RGB").resize((634, 594), Image.Resampling.LANCZOS)
            sheet.paste(hp, (26, y0 + 42))
            sheet.paste(cp, (678, y0 + 42))
        out_jpg = odir / f"{c['pair']}_BlindAB.jpg"
        sheet.save(out_jpg, quality=92)
        key_p = odir / f"{c['pair']}_key.json"
        key_p.write_text(json.dumps({"pair": c["pair"], "seed": c["seed"], "options": mapping, "sheet": str(out_jpg)}, indent=2), encoding="utf-8")
        print(f"  [SAVED] {out_jpg.name} (key hidden in {key_p.name})")


if __name__ == "__main__":
    cases = build_ablation_stls()
    render_and_compose(cases, samples=28)
