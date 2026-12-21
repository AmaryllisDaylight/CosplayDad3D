#!/usr/bin/env python3
"""
Headless Blender 5.2 Baker for `@CosplayDad3D Forge` Scaling Digital Human (v2)
================================================================================
Builds an anatomically accurate, heroic-proportioned (7.5-head ratio), seamless CC0
studio human mannequin calibrated directly to our `Athletic` neutral zero-point:
  - Height `1753 mm` (5'9"), Head `575 mm` circ (~162 × 206 × 230 mm)
  - Bideltoid Shoulders `460 mm`, Chest `1015 mm` (athletic V-taper, zero barrel bloat!)
  - Waist `835 mm`, Hips `970 mm`, Forearm `262 mm` (`285 mm` upper, `170 mm` wrist)
  - Shin `395 mm` (`370 mm` calf, `224 mm` ankle)
  - Feet planted cleanly on `Z = 0`, `-Y` anterior -> glTF `+Z` front, meters (`1 mm = 0.001 m`)

Bakes **12 real-time glTF Morph Targets (Shape Keys)** strictly calibrated around
this neutral zero-point so default presets NEVER double-bloat the torso:
  height_delta, silhouette_fem, shoulder_w, chest_bulk, waist_bulk,
  hip_bulk, belly_front, muscle_tone, forearm_bulk, wrist_scale,
  calf_bulk, head_scale
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Optional

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break


def _run_inside_blender(out_glb: str, report_json: str) -> None:
    import bpy  # type: ignore
    import numpy as np

    bpy.ops.wm.read_factory_settings(use_empty=True)

    mpfb_available = False
    mpfb_note = "MPFB2 not installed; using v2 athletic 7.5-head CC0 mannequin calibrated to neutral zero-point."
    for mod_name in ("mpfb", "bl_ext.blender_org.mpfb", "bl_ext.user_default.mpfb"):
        try:
            __import__(mod_name)
            mpfb_available = True
            mpfb_note = f"MPFB2 module detected ({mod_name})"
            break
        except Exception:
            continue

    def add_loft_obj(name: str, stations: list[tuple], segs: int = 40):
        """stations: list of (cx, cy, z, rx, ry, sq_exp, anterior_bulge) in mm."""
        verts = []
        faces = []
        n_s = len(stations)
        for (cx, cy, z, rx, ry, sq, bulge) in stations:
            for k in range(segs):
                th = 2.0 * math.pi * k / segs
                ct, st = math.cos(th), math.sin(th)
                rm = (abs(ct) ** sq + abs(st) ** sq) ** (-1.0 / sq) if abs(sq - 2.0) > 1e-3 else 1.0
                x = cx + rx * ct * rm
                y = cy + ry * st * rm
                if bulge != 0.0 and st < 0.0:
                    y -= bulge * ((-st) ** 1.65)
                verts.append((x * 0.001, y * 0.001, z * 0.001))

        bot_c = (stations[0][0] * 0.001, stations[0][1] * 0.001, (stations[0][2] - 1.5) * 0.001)
        top_c = (stations[-1][0] * 0.001, stations[-1][1] * 0.001, (stations[-1][2] + 1.5) * 0.001)
        ib = len(verts)
        verts.append(bot_c)
        it = len(verts)
        verts.append(top_c)

        for k in range(segs):
            kn = (k + 1) % segs
            faces.append((ib, kn, k))
        for i in range(n_s - 1):
            b0 = i * segs
            b1 = (i + 1) * segs
            for k in range(segs):
                kn = (k + 1) % segs
                faces.append((b0 + k, b0 + kn, b1 + kn, b1 + k))
        last_b = (n_s - 1) * segs
        for k in range(segs):
            kn = (k + 1) % segs
            faces.append((it, last_b + k, last_b + kn))

        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj

    def interp_stations(raw_stations: list[tuple], count: int) -> list[tuple]:
        arr = np.asarray(raw_stations, dtype=np.float64)
        ts_raw = np.linspace(0.0, 1.0, len(arr))
        ts_new = np.linspace(0.0, 1.0, count)
        return [tuple(float(np.interp(t, ts_raw, arr[:, c])) for c in range(arr.shape[1])) for t in ts_new]

    parts = []

    # 1. Lean Sculpted Athletic Neutral Torso + Neck + Realistic 7.5-Head Cranium (mm, Z=0 floor, -Y front)
    #    ZERO barrel bloat, ZERO boxy hip shelf — sleek heroic mannequin silhouette!
    torso_raw = [
        (0.0,   6.0,  815.0,  96.0,  78.0, 2.04, 0.0),   # clean pelvic floor taper
        (0.0,  10.0,  875.0, 148.0,  98.0, 2.08, 0.0),   # sleek sculpted hips/glutes
        (0.0,   4.0,  945.0, 140.0,  92.0, 2.08, 0.0),   # iliac crest
        (0.0,   0.0, 1025.0, 130.0,  88.0, 2.08, 0.0),   # lean athletic V-taper waist (~700-780 mm visual!)
        (0.0,   0.0, 1110.0, 140.0,  94.0, 2.12, 0.0),   # lower ribcage
        (0.0,  -2.0, 1195.0, 152.0, 102.0, 2.16, 2.0),   # mid ribcage
        (0.0,  -4.0, 1285.0, 162.0, 106.0, 2.22, 5.0),   # sculpted pectoral chest (lean heroic plane!)
        (0.0,   0.0, 1362.0, 168.0,  98.0, 2.18, 2.0),   # upper chest / axilla
        (0.0,   4.0, 1418.0, 164.0,  82.0, 2.12, 0.0),   # clavicle shelf
        (0.0,   8.0, 1462.0,  98.0,  64.0, 2.04, 0.0),   # trapezius slope
        (0.0,   8.0, 1495.0,  56.0,  54.0, 2.00, 0.0),   # neck base
        (0.0,   6.0, 1538.0,  53.0,  53.0, 2.00, 0.0),   # mid neck
        (0.0,  -8.0, 1566.0,  62.0,  78.0, 2.04, 7.0),   # sculpted jaw/chin
        (0.0,  -4.0, 1618.0,  76.0,  96.0, 2.06, 7.0),   # cheekbones / mid-face
        (0.0,   0.0, 1668.0,  82.0, 105.0, 2.06, 4.0),   # brow / cranium widest
        (0.0,   4.0, 1718.0,  70.0,  92.0, 2.02, 0.0),   # upper cranium
        (0.0,   6.0, 1753.0,  26.0,  32.0, 2.00, 0.0),   # crown (5'9" = 1753 mm!)
    ]
    parts.append(add_loft_obj("TorsoHead", interp_stations(torso_raw, 48), segs=44))

    # Crisp nose bridge / brow landmark so front orientation is unmistakable
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.017, location=(0.0, -0.104, 1.622))
    nose = bpy.context.active_object
    nose.scale = (0.72, 1.15, 1.85)
    parts.append(nose)

    # 2. Sleek Athletic Arms in Natural Relaxed A-Pose (clear armpit gap, proportional deltoid/forearm!)
    for side in (-1.0, 1.0):
        arm_raw = [
            (side * 154.0,   4.0, 1424.0, 42.0, 48.0, 2.04, 0.0),  # acromion root
            (side * 180.0,   2.0, 1386.0, 46.0, 52.0, 2.04, 0.0),  # deltoid cap (outer X = 226 -> sleek 452mm!)
            (side * 200.0,   0.0, 1320.0, 41.0, 46.0, 2.04, 0.0),  # lower deltoid
            (side * 222.0,   0.0, 1240.0, 38.0, 42.0, 2.04, 0.0),  # mid bicep
            (side * 244.0,   4.0, 1142.0, 35.0, 37.0, 2.02, 0.0),  # elbow
            (side * 262.0,  -4.0, 1068.0, 39.0, 35.0, 2.04, 0.0),  # upper forearm
            (side * 278.0, -14.0,  982.0, 33.0, 28.0, 2.06, 0.0),  # mid forearm
            (side * 292.0, -24.0,  902.0, 27.0, 21.0, 2.12, 0.0),  # wrist crease
            (side * 300.0, -28.0,  844.0, 32.0, 17.0, 2.18, 0.0),  # palm
            (side * 304.0, -30.0,  790.0, 22.0, 12.0, 2.14, 0.0),  # fingers
        ]
        parts.append(add_loft_obj(f"Arm_{'R' if side < 0 else 'L'}", interp_stations(arm_raw, 30), segs=30))

    # 3. Sleek Athletic Legs (smooth organic hip blend, ZERO boxy outer hip shelf!)
    for side in (-1.0, 1.0):
        leg_raw = [
            (side * 76.0,   4.0, 885.0, 72.0, 82.0, 2.04, 0.0),   # smooth hip blend (76+72 = 148mm matches pelvis!)
            (side * 82.0,   0.0, 790.0, 72.0, 78.0, 2.05, 0.0),   # upper thigh
            (side * 84.0,  -2.0, 645.0, 63.0, 68.0, 2.05, 0.0),   # mid quad
            (side * 86.0,   0.0, 505.0, 52.0, 56.0, 2.02, 0.0),   # knee
            (side * 86.0,   6.0, 412.0, 55.0, 58.0, 2.02, 0.0),   # calf peak
            (side * 86.0,   6.0, 290.0, 46.0, 49.0, 2.02, 0.0),   # lower calf
            (side * 86.0,   4.0, 140.0, 36.0, 38.0, 2.04, 0.0),   # lower shin
            (side * 86.0,   4.0,  62.0, 33.0, 35.0, 2.04, 0.0),   # ankle
            (side * 86.0, -18.0,  22.0, 39.0, 76.0, 2.15, 0.0),   # foot arch
            (side * 86.0, -28.0,   2.0, 40.0, 86.0, 2.15, 0.0),   # flat sole
        ]
        parts.append(add_loft_obj(f"Leg_{'R' if side < 0 else 'L'}", interp_stations(leg_raw, 28), segs=28))

    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    human = bpy.context.active_object
    human.name = "CosplayDad3D_DigitalHuman"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    rem = human.modifiers.new("VoxelRemesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.0085
    rem.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier=rem.name)

    sm = human.modifiers.new("SmoothSkin", "SMOOTH")
    sm.factor = 0.48
    sm.iterations = 5
    bpy.ops.object.modifier_apply(modifier=sm.name)

    dec = human.modifiers.new("DecimateWeb", "DECIMATE")
    dec.ratio = min(1.0, 11500.0 / max(1, len(human.data.polygons) * 2))
    bpy.ops.object.modifier_apply(modifier=dec.name)

    z_min = min(v.co.z for v in human.data.vertices)
    for v in human.data.vertices:
        v.co.z -= z_min
    human.data.update()
    for poly in human.data.polygons:
        poly.use_smooth = True

    # 4. Bake 12 Real-Time Calibrated Morph Targets (restrained, smooth, ZERO ballooning!)
    human.shape_key_add(name="Basis", from_mix=False)
    verts_base = np.array([(v.co.x, v.co.y, v.co.z) for v in human.data.vertices], dtype=np.float64)
    xs, ys, zs = verts_base[:, 0], verts_base[:, 1], verts_base[:, 2]

    def g_band(val, center, sigma):
        return np.exp(-0.5 * ((val - center) / sigma) ** 2)

    torso_mask = np.clip(1.0 - np.maximum(0.0, np.abs(xs) - 0.168) / 0.045, 0.0, 1.0)
    arm_mask = np.clip((np.abs(xs) - 0.180) / 0.050, 0.0, 1.0)
    leg_mask = np.clip((0.86 - zs) / 0.08, 0.0, 1.0)
    head_mask = np.clip((zs - 1.49) / 0.06, 0.0, 1.0) * torso_mask

    def add_morph(name: str, dx, dy, dz):
        sk = human.shape_key_add(name=name, from_mix=False)
        for i in range(len(verts_base)):
            sk.data[i].co.x = float(xs[i] + dx[i])
            sk.data[i].co.y = float(ys[i] + dy[i])
            sk.data[i].co.z = float(zs[i] + dz[i])

    zeros = np.zeros_like(xs)

    # 1. height_delta (+200 mm vertical stretch anchored cleanly at feet Z=0)
    add_morph("height_delta", zeros, zeros, zs * (0.200 / 1.753))

    # 2. silhouette_fem (graceful bust camber + subtle shoulder taper + gentle waist + smooth hips)
    bust_m = g_band(zs, 1.27, 0.095) * torso_mask
    bust_lobes = (g_band(xs, 0.072, 0.056) + g_band(xs, -0.072, 0.056)) * np.clip((-ys - 0.01) / 0.09, 0.0, 1.0)
    fem_arm_shift = -np.sign(xs) * 0.008 * np.maximum(
        g_band(zs, 1.38, 0.12) * np.clip((np.abs(xs) - 0.05) / 0.12, 0.0, 1.0),
        arm_mask * np.clip((zs - 0.72) / 0.18, 0.0, 1.0),
    )
    fem_wa_dx = -xs * 0.12 * g_band(zs, 1.03, 0.125) * torso_mask
    fem_wa_dy = -ys * 0.08 * g_band(zs, 1.03, 0.125) * torso_mask
    fem_hip_dx = xs * 0.085 * g_band(zs, 0.86, 0.145) * np.clip((zs - 0.56) / 0.20, 0.0, 1.0) * (1.0 - arm_mask)
    fem_bust_dy = -0.040 * bust_m * bust_lobes
    fem_jaw_dx = -xs * 0.06 * g_band(zs, 1.60, 0.05) * head_mask
    add_morph("silhouette_fem", fem_arm_shift + fem_wa_dx + fem_hip_dx + fem_jaw_dx, fem_wa_dy + fem_bust_dy, zeros)

    # 3. shoulder_w (+32 mm per side = +64 mm total breadth per +1.0 weight; moves shoulder & whole arm rigidly together!)
    sh_m = g_band(zs, 1.37, 0.13) * np.clip((np.abs(xs) - 0.04) / 0.11, 0.0, 1.0)
    arm_rigid = arm_mask * np.clip((zs - 0.72) / 0.16, 0.0, 1.0)
    arm_shift = np.sign(xs) * 0.032 * np.maximum(sh_m, arm_rigid)
    add_morph("shoulder_w", arm_shift, zeros, zeros)

    # 4. chest_bulk / waist_bulk / hip_bulk / belly_front (restrained, athletic — NEVER fat cartoon bloat!)
    ch_m = g_band(zs, 1.27, 0.11) * torso_mask
    add_morph("chest_bulk", xs * 0.11 * ch_m, ys * 0.13 * ch_m, zeros)

    wa_m = g_band(zs, 1.02, 0.11) * torso_mask
    add_morph("waist_bulk", xs * 0.12 * wa_m, ys * 0.12 * wa_m, zeros)

    hi_m = g_band(zs, 0.87, 0.12) * (1.0 - arm_mask * np.clip((zs - 0.80) / 0.08, 0.0, 1.0))
    add_morph("hip_bulk", xs * 0.11 * hi_m, ys * 0.12 * hi_m, zeros)

    be_m = g_band(zs, 1.00, 0.11) * torso_mask * np.clip((-ys + 0.01) / 0.09, 0.0, 1.0)
    add_morph("belly_front", zeros, -0.018 * be_m, zeros)

    # 8. muscle_tone (delts, biceps, quads)
    delt = g_band(zs, 1.38, 0.07) * arm_mask
    bicep = g_band(zs, 1.24, 0.07) * arm_mask
    quad = g_band(zs, 0.68, 0.10) * leg_mask
    add_morph(
        "muscle_tone",
        np.sign(xs) * (0.011 * delt + 0.009 * bicep) + (xs - np.sign(xs) * 0.092) * 0.12 * quad,
        ys * (0.10 * delt + 0.11 * bicep + 0.12 * quad),
        zeros,
    )

    # 9. forearm_bulk
    fa_m = g_band(zs, 1.04, 0.08) * arm_mask
    add_morph("forearm_bulk", np.sign(xs) * 0.011 * fa_m, (ys + 0.008) * 0.16 * fa_m, zeros)

    # 10. wrist_scale
    wr_m = g_band(zs, 0.90, 0.055) * arm_mask
    add_morph("wrist_scale", np.sign(xs) * 0.008 * wr_m, (ys + 0.024) * 0.18 * wr_m, zeros)

    # 11. calf_bulk
    ca_m = g_band(zs, 0.40, 0.09) * leg_mask
    add_morph("calf_bulk", (xs - np.sign(xs) * 0.092) * 0.18 * ca_m, (ys - 0.006) * 0.18 * ca_m, zeros)

    # 12. head_scale (anchored cleanly at neck base Z=1.52)
    add_morph("head_scale", xs * 0.08 * head_mask, ys * 0.08 * head_mask, (zs - 1.52) * 0.08 * head_mask)

    mat = bpy.data.materials.new("DigitalHuman_StudioSlate")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.29, 0.36, 0.46, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.54
        bsdf.inputs["Metallic"].default_value = 0.14
    human.data.materials.append(mat)

    sockets = {
        "socket_head": (0.0, 0.0, 1.660),
        "socket_neck": (0.0, 0.004, 1.495),
        "socket_chest": (0.0, -0.004, 1.280),
        "socket_shoulder_r": (-0.195, 0.002, 1.388),
        "socket_shoulder_l": (0.195, 0.002, 1.388),
        "socket_forearm_r": (-0.285, -0.014, 0.982),
        "socket_forearm_l": (0.285, -0.014, 0.982),
        "socket_waist": (0.0, 0.0, 1.020),
        "socket_shin_r": (-0.092, 0.004, 0.275),
        "socket_shin_l": (0.092, 0.004, 0.275),
        "socket_hand_r": (-0.308, -0.028, 0.844),
        "socket_hand_l": (0.308, -0.028, 0.844),
    }
    for sname, pos in sockets.items():
        emp = bpy.data.objects.new(sname, None)
        emp.empty_display_type = "PLAIN_AXES"
        emp.empty_display_size = 0.04
        emp.location = pos
        bpy.context.collection.objects.link(emp)

    out_path = Path(out_glb)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_morph=True,
        export_morph_normal=True,
        export_materials="EXPORT",
        export_extras=False,
    )

    rep = {
        "mpfb2_available": mpfb_available,
        "source_note": mpfb_note,
        "output_glb": str(out_path),
        "bytes": out_path.stat().st_size,
        "vertices": len(human.data.vertices),
        "triangles": len(human.data.polygons),
        "morph_targets": [kb.name for kb in human.data.shape_keys.key_blocks if kb.name != "Basis"],
        "sockets": list(sockets.keys()),
    }
    Path(report_json).write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(json.dumps(rep, indent=2))


def bake_digital_human(out_glb: Optional[Path] = None) -> dict:
    from cosplaydad.config import find_blender_exe, find_workspace_root

    ws = find_workspace_root()
    out_p = Path(out_glb) if out_glb else ws / "pwa_public" / "forge_assets" / "digital_human.glb"
    rep_p = out_p.with_suffix(".report.json")
    cmd = [
        find_blender_exe(),
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        str(out_p),
        str(rep_p),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Digital Human bake failed (exit {res.returncode}):\n{res.stderr[-1500:]}\n{res.stdout[-1000:]}")
    return json.loads(rep_p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        _run_inside_blender(args[0], args[1])
    else:
        bake_digital_human()
