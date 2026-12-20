#!/usr/bin/env python3
"""
Build Canonical ANSUR-II Female Dressmaker's Bust Mannequins
============================================================
Generates two closed, watertight 2-manifold millimeter-accurate female tailor's dress forms
(waist -> ribcage -> anatomical bust -> clavicles -> shoulders -> mid-neck) for headless
wearable garment / halter / armor fit simulation & verification:

  1. assets/mannequins/Female_Bust_Mannequin_Std_mm.stl  (Size S/M — US 34C: ~75 cm underbust, ~91 cm bust)
  2. assets/mannequins/Female_Bust_Mannequin_XL_mm.stl   (Size L/XL — US 38DD: ~86 cm underbust, ~108 cm bust)

Canonical Coordinate System (matches Adult_Cosplay_Head_Mannequin_mm.stl):
  - X = 0.0 mm  : Sagittal midline (-X = Wearer's RIGHT, +X = Wearer's LEFT)
  - -Y          : Anterior (FRONT of torso & bust)
  - +Y          : Posterior (BACK / spine)
  - +Z          : Upward (Z = 0 waist/base, Z ~ 135-142 inframammary crease, Z ~ 195-200 bust apex,
                  Z ~ 340 suprasternal notch, Z = 420 mid-neck)
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
OUT_DIR = REPO_ROOT / "assets" / "mannequins"
BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


SPECS = {
    "Std": {
        "filename": "Female_Bust_Mannequin_Std_mm.stl",
        "label": "US 34C Standard Dress Form",
        "rx_waist": 118.0,
        "ry_waist": 92.0,
        "rx_rib": 138.0,
        "ry_rib": 102.0,
        "rx_shoulder": 176.0,
        "ry_shoulder": 66.0,
        "r_neck": 53.0,
        # Bounded anatomical teardrop breast mounds (zero sternum uniboob overlap!)
        "bust_x_center": 84.0,       # Root center X along front ribcage (apex splays to ~±82 mm)
        "bust_z_apex": 198.0,        # Bust apex Z
        "bust_z_fold": 144.0,        # Crisp inframammary underbust crease Z
        "bust_proj": 82.0,           # True forward projection past curved ribcage wall (mm -> ~48 mm ahead of sternum!)
        "bust_r_lat": 76.0,          # Lateral root half-width (leaves clean 16 mm sternum cleavage valley!)
        "bust_r_lo": 56.0,           # Lower pole radius (Z = 142..198 mm: full rounded underbust curve!)
        "bust_r_hi": 88.0,           # Upper pole radius (Z = 198..286 mm: smooth natural upper slope!)
        "sternum_dip": 7.0,          # Subtle sternum anatomical hollow (mm)
    },
    "XL": {
        "filename": "Female_Bust_Mannequin_XL_mm.stl",
        "label": "US 38DD XL Dress Form",
        "rx_waist": 140.0,
        "ry_waist": 106.0,
        "rx_rib": 158.0,
        "ry_rib": 115.0,
        "rx_shoulder": 195.0,
        "ry_shoulder": 72.0,
        "r_neck": 57.0,
        "bust_x_center": 99.0,       # Root center X along front ribcage (apex splays to ~±98 mm)
        "bust_z_apex": 192.0,        # Slightly fuller lower gravity center
        "bust_z_fold": 128.0,        # Inframammary fold Z
        "bust_proj": 102.0,          # Deeper DD/E forward projection past curved ribcage (~64 mm ahead of sternum!)
        "bust_r_lat": 90.0,          # Lateral root half-width (leaves clean 18 mm sternum valley!)
        "bust_r_lo": 66.0,           # Full rounded lower pole (Z = 126..192 mm)
        "bust_r_hi": 98.0,           # Smooth upper slope (Z = 192..290 mm)
        "sternum_dip": 9.0,          # Cleavage valley depth
    },
}


def run_inside_blender() -> None:
    import bmesh
    import bpy

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    sys.path.insert(0, cfg["scripts_dir"])
    from manifold_seal_utils import seal_object_watertight

    def gauss(x: np.ndarray, mu: float, sig: float) -> np.ndarray:
        return np.exp(-0.5 * ((x - mu) / sig) ** 2)

    def smoothstep(t: np.ndarray) -> np.ndarray:
        c = np.clip(t, 0.0, 1.0)
        return c * c * (3.0 - 2.0 * c)

    out_dir = Path(cfg["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    for key, sp in SPECS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)

        Z_BOT = 0.0
        Z_TOP = 420.0
        NZ = 210
        NT = 256

        zs = np.linspace(Z_BOT, Z_TOP, NZ)
        # theta = 0 is -Y (front sternum), +-pi/2 is +-X (sides), +-pi is +Y (spine)
        thetas = np.linspace(-math.pi, math.pi, NT, endpoint=False)
        TT, ZZ = np.meshgrid(thetas, zs)
        st = np.sin(TT)
        ct = np.cos(TT)

        # 1. Base Torso Cross-Section Profile (Waist -> Ribcage -> Shoulders -> Neck!)
        w_rib = smoothstep((ZZ - 20.0) / 110.0)
        w_sh_in = smoothstep((ZZ - 245.0) / 68.0)
        w_neck = smoothstep((ZZ - 322.0) / 36.0)

        # Waist pinch around Z = 45..75 mm
        waist_pinch = 1.0 - 0.11 * gauss(ZZ, 52.0, 38.0)
        rx_body = (sp["rx_waist"] * (1.0 - w_rib) + sp["rx_rib"] * w_rib) * waist_pinch
        ry_body = (sp["ry_waist"] * (1.0 - w_rib) + sp["ry_rib"] * w_rib) * (1.0 - 0.07 * gauss(ZZ, 52.0, 38.0))

        # Broaden smoothly into tailored dressmaker's shoulder caps (Z = 270..335), then taper sharply into neck!
        sh_cap = gauss(ZZ, 316.0, 34.0)
        rx_pre_neck = rx_body + (sp["rx_shoulder"] - sp["rx_rib"]) * w_sh_in * (1.0 - 0.15 * sh_cap)
        ry_pre_neck = ry_body * (1.0 - w_sh_in) + sp["ry_shoulder"] * w_sh_in

        # Blend into cylindrical neck above Z = 330 mm (shifted slightly posterior along spine!)
        rx = rx_pre_neck * (1.0 - w_neck) + sp["r_neck"] * w_neck
        ry = ry_pre_neck * (1.0 - w_neck) + (sp["r_neck"] * 1.03) * w_neck
        y_center = 16.0 * w_neck + 8.0 * gauss(ZZ, 52.0, 44.0) - 6.0 * gauss(ZZ, 210.0, 65.0)

        # Gentle spinal S-curve / natural thoracic posture
        x = rx * st
        y = y_center - ry * ct

        # Subtle posterior spinal groove & scapula contour (ct < 0)
        w_back = smoothstep((-ct - 0.15) / 0.4) * (1.0 - w_neck)
        spine_groove = 6.5 * gauss(x, 0.0, 22.0) * smoothstep((ZZ - 30.0) / 80.0) * (1.0 - smoothstep((ZZ - 305.0) / 35.0))
        y -= spine_groove * w_back

        # Subtle suprasternal notch & collarbones (Z ~ 328..342, front)
        w_front = smoothstep((ct - 0.05) / 0.35)
        clavicle = 3.8 * gauss(ZZ, 330.0 + 0.08 * np.abs(x), 7.5) * smoothstep((np.abs(x) - 16.0) / 25.0) * (1.0 - smoothstep((np.abs(x) - 125.0) / 30.0))
        notch = 5.5 * gauss(x, 0.0, 15.0) * gauss(ZZ, 332.0, 10.0)
        y += (-clavicle + notch) * w_front

        # Subtle central sternum cleavage valley between breasts
        cleavage_dip = sp["sternum_dip"] * gauss(x, 0.0, 22.0) * gauss(ZZ, sp["bust_z_apex"] + 4.0, 48.0) * w_front
        y += cleavage_dip

        # 2. Anatomical Bounded-Support Teardrop Breast Mounds (Symmetric Left & Right, ZERO sternum uniboob!)
        # Measure along the curved anterior ribcage arc-length s_arc = rx * theta so outer lateral fullness wraps naturally!
        x0_rib = x.copy()
        nx_out = st / np.sqrt(st * st + (ct * rx / np.maximum(ry, 1.0)) ** 2 + 1e-9)
        ny_out = -ct / np.sqrt(st * st + (ct * rx / np.maximum(ry, 1.0)) ** 2 + 1e-9)

        # Arc-distance along front chest wall (gives natural curvature around lateral ribcage!)
        s_arc = rx * TT  # theta=0 -> 0; theta=+-pi/4 -> +-108 mm

        for sx in (-1.0, +1.0):
            # Center breast mound at arc position sx * bust_x_center on anterior chest
            ds = (s_arc - sx * (sp["bust_x_center"] * 1.06)) / sp["bust_r_lat"]
            dz_raw = ZZ - sp["bust_z_apex"]
            dz = np.where(dz_raw < 0.0, dz_raw / sp["bust_r_lo"], dz_raw / sp["bust_r_hi"])
            r = np.sqrt(ds * ds + dz * dz)

            # Compact-support C2 smooth rounded dome: strictly 0 outside r >= 1.0 (clean sternum valley!)
            u = np.clip(1.0 - r * r, 0.0, 1.0)
            # Fuller lower hemisphere (bra-supported couture teardrop shape!)
            lower_full = 1.0 + 0.24 * np.clip(-dz_raw / sp["bust_r_lo"], 0.0, 1.0) * u
            dome = np.power(u, 1.25) * lower_full

            # Crisp inframammary underbust fold right at bust_z_fold
            fold_gate = smoothstep((ZZ - (sp["bust_z_fold"] - 4.0)) / 14.0)
            front_gate = smoothstep((ct - 0.02) / 0.25)
            proj = sp["bust_proj"] * dome * fold_gate * front_gate

            # Displace along blended anterior + slight outward ribcage normal
            x += proj * (0.26 * nx_out + 0.08 * sx)
            y += proj * (0.96 * ny_out)

            # Subtle inframammary crease tuck right underneath the lower pole
            under_tuck = 4.0 * gauss(ZZ, sp["bust_z_fold"] - 6.0, 6.0) * np.clip(1.0 - ds * ds, 0.0, 1.0) * front_gate
            y += under_tuck

        # Build clean closed watertight bmesh with flat bottom & top caps!
        bm = bmesh.new()
        ring_verts = []
        for iz in range(NZ):
            ring = [bm.verts.new((float(x[iz, it]), float(y[iz, it]), float(ZZ[iz, it]))) for it in range(NT)]
            ring_verts.append(ring)

        for iz in range(NZ - 1):
            r0 = ring_verts[iz]
            r1 = ring_verts[iz + 1]
            for it in range(NT):
                itn = (it + 1) % NT
                bm.faces.new((r0[it], r0[itn], r1[itn], r1[it]))

        # Bottom cap at Z = 0
        c_bot = bm.verts.new((0.0, float(np.mean(y[0, :])), Z_BOT))
        for it in range(NT):
            itn = (it + 1) % NT
            bm.faces.new((c_bot, ring_verts[0][itn], ring_verts[0][it]))

        # Top neck cap at Z = 420
        c_top = bm.verts.new((0.0, float(np.mean(y[-1, :])), Z_TOP))
        for it in range(NT):
            itn = (it + 1) % NT
            bm.faces.new((c_top, ring_verts[-1][it], ring_verts[-1][itn]))

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces)

        mesh = bpy.data.meshes.new(f"FemaleBust_{key}")
        bm.to_mesh(mesh)
        bm.free()

        obj = bpy.data.objects.new(f"FemaleBust_{key}", mesh)
        bpy.context.collection.objects.link(obj)
        seal_object_watertight(obj)

        out_path = out_dir / sp["filename"]
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.wm.stl_export(filepath=str(out_path), export_selected_objects=True)

        # Report measured circumferences & key bust landmarks!
        def ring_circumference(z_target: float) -> float:
            iz = int(np.argmin(np.abs(zs - z_target)))
            pts = np.column_stack([x[iz, :], y[iz, :]])
            diffs = np.roll(pts, -1, axis=0) - pts
            return float(np.sum(np.linalg.norm(diffs, axis=1)))

        c_waist = ring_circumference(52.0)
        c_under = ring_circumference(sp["bust_z_fold"] - 8.0)
        c_bust = ring_circumference(sp["bust_z_apex"])
        iz_ap = int(np.argmin(np.abs(zs - sp["bust_z_apex"])))
        front_mask = y[iz_ap, :] < 0
        right_mask = front_mask & (x[iz_ap, :] < -20.0)
        left_mask = front_mask & (x[iz_ap, :] > 20.0)
        i_r = np.where(right_mask)[0][int(np.argmin(y[iz_ap, right_mask]))]
        i_l = np.where(left_mask)[0][int(np.argmin(y[iz_ap, left_mask]))]
        i_st = int(np.argmin(np.abs(x[iz_ap, front_mask])))
        y_sternum = float(y[iz_ap, front_mask][i_st])
        y_apex = float(y[iz_ap, i_l])
        x_apex = float(x[iz_ap, i_l])

        print(
            f"[BUILT] {sp['filename']} ({sp['label']}) | "
            f"Waist={c_waist/10:.1f}cm, Underbust={c_under/10:.1f}cm, FullBust={c_bust/10:.1f}cm (+{(c_bust-c_under)/25.4:.1f}\") | "
            f"Apex=(±{x_apex:.1f}, Y={y_apex:.1f}, Z={sp['bust_z_apex']:.0f}), SternumY={y_sternum:.1f} (depth={y_sternum-y_apex:.1f}mm)"
        )


def main() -> None:
    if "--run-in-blender" in sys.argv:
        run_inside_blender()
        return

    cfg = {"scripts_dir": str(SCRIPT_DIR), "out_dir": str(OUT_DIR)}
    cmd = [
        str(BLENDER_EXE), "--background", "--python", str(Path(__file__).resolve()),
        "--", json.dumps(cfg), "--run-in-blender",
    ]
    res = subprocess.run(cmd, check=False)
    sys.exit(res.returncode)


if __name__ == "__main__":
    main()
