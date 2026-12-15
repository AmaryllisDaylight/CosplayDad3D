#!/usr/bin/env python3
r"""
EmberCore Holy Hand Grenade — 2-Half Push-In Inner Translucent Diffuser Generator
=================================================================================
Builds two thin (0.90 mm wall = 2 perimeter loops) translucent inner diffuser liners
specifically engineered to push straight into the 3D-locked spherical cavities of
`LED_1_Upper_Shell_mm.stl` and `LED_2_Lower_Bowl_SnapCollar_mm.stl` with generous
wiggle clearance (~1.25 mm radial / ~2.50 mm diametral clearance) and ZERO undercut lock:

  - `EmberCore_Holy_Hand_Grenade_LED_4_Upper_Diffuser_Dome_mm.stl`
      Pushes straight UP (+Z) into `LED_1_Upper_Shell`.
      * Strictly monotonic non-increasing outer radius going upward (zero 3D undercut!).
      * ~1.25 mm radial wiggle clearance inside the upper filigree sphere & fuze ceiling.
      * Tapered lower skirt (Z_world = 51.0..56.8 mm) sits cleanly INSIDE `LED_2`'s
        telescoping snap collar with ~0.95 mm radial clearance, so backing covers 100%
        of BOTH Skulls' eyes, noses & filigree craniums AND `LED_2`'s snap collar holds
        the upper diffuser captive when closed!
      * Exported sitting on its 100% flat horizontal bottom rim at Z = 0.0 mm.

  - `EmberCore_Holy_Hand_Grenade_LED_5_Lower_Diffuser_Bowl_mm.stl`
      Pushes straight DOWN (-Z) into `LED_2_Lower_Bowl_SnapCollar`.
      * Strictly monotonic non-decreasing outer radius going upward, capped inside
        `LED_2`'s internal shelf throat minus 0.95 mm radial wiggle clearance so it drops
         effortlessly past the shelf without binding!
      * ~1.25 mm radial wiggle clearance inside the lower filigree hemisphere & bottom pole.
      * Neat 1.35 mm top seating flange rests gently on `LED_2`'s internal shelf ledge
        (and `LED_3_DropIn_LED_Tray` can sit right on top of it!).
      * Exported sitting at Z = 0.0 mm for direct slicing.

Also updates `08_..._CrossSection` and renders `11_..._Verify_5Part_Exploded_Diffusers.png`!
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


def run_inside_blender(cfg_path: str) -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np
    from mathutils.bvhtree import BVHTree

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    upper_stl = Path(cfg["upper_stl"])
    lower_stl = Path(cfg["lower_stl"])
    tray_stl = Path(cfg["tray_stl"])
    out_upper_diff = Path(cfg["out_upper_diff"])
    out_lower_diff = Path(cfg["out_lower_diff"])
    render_cross = Path(cfg["render_cross"])
    render_exploded5 = Path(cfg["render_exploded5"])

    WIGGLE_RADIAL_MM = float(cfg.get("wiggle_radial_mm", 1.25))  # 1.25 mm radial = 2.50 mm smaller diameter!
    WALL_THICK_MM = float(cfg.get("wall_thick_mm", 2.00))        # 2.00 mm true 3D inward thickness (~5 Bambu walls!)

    def import_stl(p: Path, name: str):
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(p))
        else:
            bpy.ops.import_mesh.stl(filepath=str(p))
        obj = bpy.context.selected_objects[0]
        obj.name = name
        return obj

    def export_stl(obj, p: Path):
        p.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        if hasattr(bpy.ops.wm, "stl_export"):
            bpy.ops.wm.stl_export(filepath=str(p), export_selected_objects=True, ascii_format=False)
        else:
            bpy.ops.export_mesh.stl(filepath=str(p), use_selection=True, ascii=False)

    def clone_obj(src_obj, new_name: str):
        me = src_obj.data.copy()
        me.name = new_name + "_Mesh"
        o = bpy.data.objects.new(new_name, me)
        bpy.context.collection.objects.link(o)
        return o

    bpy.ops.wm.read_factory_settings(use_empty=True)
    upper_obj = import_stl(upper_stl, "Upper_Shell")
    lower_obj = import_stl(lower_stl, "Lower_Bowl")
    tray_obj = import_stl(tray_stl, "LED_Tray")

    deps = bpy.context.evaluated_depsgraph_get()
    bvh_upper = BVHTree.FromObject(upper_obj, deps)
    bvh_lower = BVHTree.FromObject(lower_obj, deps)

    N_TH = 180  # 2-degree angular steps
    thetas = np.linspace(-math.pi, math.pi, N_TH, endpoint=False)

    # ========================================================================
    # 1. Measure exact Upper_Shell inner radii & ceiling height!
    # ========================================================================
    # A. Measure ceiling height z_ceil(r, theta) by shooting +Z rays from Z = 75.0 mm upward
    ceil_hits = []
    for rx in np.linspace(0.0, 22.0, 12):
        for th in np.linspace(-math.pi, math.pi, 36, endpoint=False):
            ox, oy = float(rx) * math.cos(float(th)), float(rx) * math.sin(float(th))
            loc, _n, _i, _d = bvh_upper.ray_cast(
                mathutils.Vector((ox, oy, 75.0)), mathutils.Vector((0.0, 0.0, 1.0)), 45.0
            )
            if loc is not None and 96.0 < loc.z < 112.0:
                ceil_hits.append(loc.z)
    z_ceiling_inner = min(ceil_hits) if ceil_hits else 103.0
    print(f"[Diffuser Gen] Measured Upper_Shell inner ceiling Z = {z_ceiling_inner:.2f} mm")

    # B. Measure Lower_Bowl collar inner radius (Z = 45.5..50.2 mm) & shelf throat radius (Z = 42.5..44.2 mm)!
    r_collar_in = np.full(N_TH, 44.3, dtype=np.float64)
    r_shelf_throat = np.full(N_TH, 42.0, dtype=np.float64)
    for j, th in enumerate(thetas):
        d_vec = mathutils.Vector((math.cos(float(th)), math.sin(float(th)), 0.0))
        c_hits = []
        for zs in np.linspace(45.5, 50.0, 8):
            loc, _n, _i, dist = bvh_lower.ray_cast(mathutils.Vector((0.0, 0.0, float(zs))), d_vec, 60.0)
            if loc is not None and 38.0 < dist < 52.0:
                c_hits.append(dist)
        if c_hits:
            r_collar_in[j] = min(c_hits)

        s_hits = []
        for zs in np.linspace(41.5, 44.5, 10):
            loc, _n, _i, dist = bvh_lower.ray_cast(mathutils.Vector((0.0, 0.0, float(zs))), d_vec, 60.0)
            if loc is not None and 36.0 < dist < 52.0:
                s_hits.append(dist)
        if s_hits:
            r_shelf_throat[j] = min(s_hits)

    # Smooth & min-window collar & throat radii
    r_collar_in = np.array([min(r_collar_in[(j + k) % N_TH] for k in range(-3, 4)) for j in range(N_TH)])
    r_shelf_throat = np.array([min(r_shelf_throat[(j + k) % N_TH] for k in range(-4, 5)) for j in range(N_TH)])
    kern = np.array([1, 2, 3, 4, 3, 2, 1], dtype=np.float64)
    kern /= kern.sum()
    r_collar_in = np.convolve(np.concatenate([r_collar_in[-3:], r_collar_in, r_collar_in[:3]]), kern, mode="valid")
    r_shelf_throat = np.convolve(np.concatenate([r_shelf_throat[-3:], r_shelf_throat, r_shelf_throat[:3]]), kern, mode="valid")
    print(
        f"[Diffuser Gen] Collar inner R: [{r_collar_in.min():.2f} .. {r_collar_in.max():.2f}] mm | "
        f"Shelf throat R: [{r_shelf_throat.min():.2f} .. {r_shelf_throat.max():.2f}] mm"
    )

    # ========================================================================
    # 2. Sample Upper_Shell inner filigree dome envelope (Z = 45.5 .. z_top_dome)
    # ========================================================================
    # Use dense Z levels from Z_MOUTH = 45.5 mm up to Z_DOME_TOP = z_ceiling_inner - WIGGLE_RADIAL_MM (e.g. ~101.6 mm)
    Z_UPPER_BASE = 51.00   # Covers 2.5 mm below the skull nose holes (53.5 mm) and sits on a 100% flat build-plate rim!
    Z_COLLAR_CLEAR = 56.40 # Top of Lower_Bowl's snap collar is 55.60 mm -> 0.80 mm vertical clearance!
    Z_UPPER_TOP = z_ceiling_inner - max(1.35, WIGGLE_RADIAL_MM)

    # First measure Upper_Shell mouth minimum radius across Z = 45.5 .. 57.5 mm (what the dome must push UP through!)
    r_upper_mouth = np.full(N_TH, 46.9, dtype=np.float64)
    for j, th in enumerate(thetas):
        d_vec = mathutils.Vector((math.cos(float(th)), math.sin(float(th)), 0.0))
        mh = []
        for zs in np.linspace(45.6, 57.0, 14):
            loc, _n, _i, dist = bvh_upper.ray_cast(mathutils.Vector((0.0, 0.0, float(zs))), d_vec, 65.0)
            if loc is not None and 42.0 < dist < 56.0:
                mh.append(dist)
        if mh:
            r_upper_mouth[j] = min(mh)
    r_upper_mouth = np.array([min(r_upper_mouth[(j + k) % N_TH] for k in range(-3, 4)) for j in range(N_TH)])
    r_upper_mouth = np.convolve(np.concatenate([r_upper_mouth[-3:], r_upper_mouth, r_upper_mouth[:3]]), kern, mode="valid")

    # Sample spherical rays from center (0, 0, 53.0) for phi in [0 .. 88 deg] to capture the inner dome surface
    # cleanly across openwork filigree windows!
    Z_SPH_C = 53.0
    N_PHI_U = 60
    phis_u = np.linspace(0.0, math.radians(88.0), N_PHI_U)
    sph_raw_u = np.full((N_PHI_U, N_TH), np.nan, dtype=np.float64)

    for ip, ph in enumerate(phis_u):
        cp, sp = math.cos(float(ph)), math.sin(float(ph))
        for j, th in enumerate(thetas):
            d_vec = mathutils.Vector((cp * math.cos(float(th)), cp * math.sin(float(th)), sp))
            loc, _n, _i, dist = bvh_upper.ray_cast(mathutils.Vector((0.0, 0.0, Z_SPH_C)), d_vec, 75.0)
            if loc is not None and 30.0 < dist < 62.0:
                sph_raw_u[ip, j] = dist

    # Bridge across openwork filigree holes by taking a local 15-deg angular x 10-deg polar minimum window!
    sph_env_u = np.zeros_like(sph_raw_u)
    for ip in range(N_PHI_U):
        p0 = max(0, ip - 3)
        p1 = min(N_PHI_U, ip + 4)
        for j in range(N_TH):
            cols = [(j + k) % N_TH for k in range(-7, 8)]
            patch = sph_raw_u[p0:p1, cols]
            valid = patch[~np.isnan(patch)]
            if len(valid) > 0:
                # 10th percentile bridges holes using inner rib faces while ignoring any single stray vertex
                sph_env_u[ip, j] = float(np.percentile(valid, 10))
            else:
                sph_env_u[ip, j] = 48.5

    # Smooth spherical envelope along both phi and theta
    for _ in range(3):
        sph_env_u = 0.25 * np.roll(sph_env_u, 1, axis=1) + 0.50 * sph_env_u + 0.25 * np.roll(sph_env_u, -1, axis=1)
    for ip in range(1, N_PHI_U - 1):
        sph_env_u[ip] = 0.25 * sph_env_u[ip - 1] + 0.50 * sph_env_u[ip] + 0.25 * sph_env_u[ip + 1]

    # Build Upper Diffuser Dome profile on 56 Z-rings from Z_UPPER_BASE (51.0 mm) up to Z_UPPER_TOP (~101.6 mm)!
    N_ZU = 56
    # Cosine-clustered near the top dome so curvature near the top cap is ultra-smooth!
    t_u = np.linspace(0.0, 1.0, N_ZU)
    z_u_arr = Z_UPPER_BASE + (Z_UPPER_TOP - Z_UPPER_BASE) * np.sin(0.5 * math.pi * t_u)

    r_u_out = np.zeros((N_ZU, N_TH), dtype=np.float64)
    for kz, zz in enumerate(z_u_arr):
        dz = float(zz) - Z_SPH_C
        for j in range(N_TH):
            # Convert Z to approximate phi using sphere radius ~48.5
            # More accurately: find ray point (R_sph * cos(phi), Z_SPH_C + R_sph * sin(phi)) matching zz!
            z_curve = Z_SPH_C + sph_env_u[:, j] * np.sin(phis_u)
            r_curve = sph_env_u[:, j] * np.cos(phis_u)
            if zz <= z_curve[0]:
                r_shell = float(r_upper_mouth[j])
            elif zz >= z_curve[-1]:
                r_shell = 0.0
            else:
                r_shell = float(np.interp(zz, z_curve, r_curve))

            # Apply generous radial wiggle clearance AND cap at mouth clearance so it pushes straight UP!
            r_allowed = min(r_shell - WIGGLE_RADIAL_MM, float(r_upper_mouth[j]) - WIGGLE_RADIAL_MM)
            r_u_out[kz, j] = max(0.0, r_allowed)

    # Enforce strict monotonic non-increasing R going UP above Z_COLLAR_CLEAR (kz where z >= 57.5 mm)
    # so pushing upward (+Z) into Upper_Shell has ZERO 3D undercut anywhere!
    for j in range(N_TH):
        for kz in range(1, N_ZU):
            if r_u_out[kz, j] > r_u_out[kz - 1, j]:
                r_u_out[kz, j] = r_u_out[kz - 1, j]

    # Now shape the lower captive neck (Z = 51.0 .. 57.8 mm) so it sits cleanly INSIDE Lower_Bowl's
    # telescoping snap collar (with 0.95 mm radial wiggle clearance!) when the grenade is snapped shut!
    COLLAR_NECK_CLEAR = max(0.95, WIGGLE_RADIAL_MM - 0.25)
    for kz, zz in enumerate(z_u_arr):
        if zz < 58.20:
            # Smooth S-curve transition from neck radius (at zz <= 56.3) out to dome radius (at zz = 58.2)
            if zz <= Z_COLLAR_CLEAR:
                blend = 0.0
            else:
                s = (zz - Z_COLLAR_CLEAR) / (58.20 - Z_COLLAR_CLEAR)
                blend = s * s * (3.0 - 2.0 * s)
            for j in range(N_TH):
                r_neck = float(r_collar_in[j]) - COLLAR_NECK_CLEAR
                r_u_out[kz, j] = (1.0 - blend) * min(r_u_out[kz, j], r_neck) + blend * r_u_out[kz, j]

    # Top dome closure: leave a neat Ø12 mm center vent/wire-hook aperture at the top ceiling OR close completely
    # into a smooth continuous translucent dome! Closing into a continuous 0.90 mm translucent dome cap gives 100%
    # even top-filigree diffusion with zero bright spot! Let's build a clean closed shell!
    def build_closed_dome_shell(
        z_levels: np.ndarray,
        r_outer_grid: np.ndarray,
        wall_t: float,
        cap_at_top: bool,
        name: str,
        z_export_shift: float,
        flip_igloo_for_export: bool = False,
    ):
        """
        Build a 100% watertight 2-manifold dome shell with TRUE 3D UNIFORM WALL THICKNESS `wall_t`
        pushed strictly INWARD toward the sphere center `(0, 0, Z_SPH_C + z_export_shift)` —
        NEVER increasing the outer radius by even 0.001 mm!
        Uses exact BVHTree 3D Euclidean distance binary search from the sphere center to guarantee
        every single point on the curved dome shoulder & apex cap has full `wall_t` perpendicular thickness!
        """
        nz, nth = r_outer_grid.shape
        z_center_shifted = Z_SPH_C + z_export_shift
        center_vec = mathutils.Vector((0.0, 0.0, z_center_shifted))

        # Step 1: Build temporary outer-only mesh `bm_out` so we can query exact 3D distance to the outer surface!
        bm_out = bmesh.new()
        valid_kz = [k for k in range(nz) if r_outer_grid[k].mean() > 4.5]
        out_coords_rings = []
        out_bm_rings = []

        for k in valid_kz:
            zz = float(z_levels[k]) + z_export_shift
            crow, vrow = [], []
            for j, th in enumerate(thetas):
                ro = float(r_outer_grid[k, j])
                cs, sn = math.cos(float(th)), math.sin(float(th))
                pt = mathutils.Vector((ro * cs, ro * sn, zz))
                crow.append(pt)
                vrow.append(bm_out.verts.new(pt))
            out_coords_rings.append(crow)
            out_bm_rings.append(vrow)

        nr = len(out_bm_rings)
        for k in range(nr - 1):
            for j in range(nth):
                jn = (j + 1) % nth
                bm_out.faces.new([out_bm_rings[k][j], out_bm_rings[k][jn], out_bm_rings[k + 1][jn], out_bm_rings[k + 1][j]])

        if cap_at_top:
            z_pole_out = float(z_levels[-1]) + z_export_shift
            pole_out_pt = mathutils.Vector((0.0, 0.0, z_pole_out))
            pole_out_v = bm_out.verts.new(pole_out_pt)
            for j in range(nth):
                jn = (j + 1) % nth
                bm_out.faces.new([out_bm_rings[-1][j], out_bm_rings[-1][jn], pole_out_v])
        else:
            z_pole_out = float(z_levels[0]) + z_export_shift
            pole_out_pt = mathutils.Vector((0.0, 0.0, z_pole_out))
            pole_out_v = bm_out.verts.new(pole_out_pt)
            for j in range(nth):
                jn = (j + 1) % nth
                bm_out.faces.new([out_bm_rings[0][jn], out_bm_rings[0][j], pole_out_v])

        bmesh.ops.triangulate(bm_out, faces=bm_out.faces[:])
        bvh_outer = BVHTree.FromBMesh(bm_out)
        bm_out.free()

        def solve_inward_point(p_out: mathutils.Vector, z_rim_clamp: float, is_upper: bool) -> mathutils.Vector:
            """Binary-search along `center_vec -> p_out` for exact 3D Euclidean distance `wall_t` to `bvh_outer`."""
            ray = p_out - center_vec
            lo, hi = 0.0, 1.0
            for _ in range(14):
                mid = 0.5 * (lo + hi)
                cand = center_vec + ray * mid
                _loc, _n, _i, dist = bvh_outer.find_nearest(cand)
                if dist is not None and dist > wall_t:
                    lo = mid
                else:
                    hi = mid
            res_pt = center_vec + ray * (0.5 * (lo + hi))
            if is_upper and res_pt.z < z_rim_clamp + 0.08:
                res_pt.z = z_rim_clamp + 0.08
            elif (not is_upper) and res_pt.z > z_rim_clamp - 0.08:
                res_pt.z = z_rim_clamp - 0.08
            return res_pt

        # Step 2: Build complete watertight thick shell BMesh (outer + 3D-offset inner + flat rim)
        bm = bmesh.new()
        o_rings, i_rings = [], []
        thickness_samples = []

        if cap_at_top:
            z_rim = float(z_levels[valid_kz[0]]) + z_export_shift
            for idx_r, k in enumerate(valid_kz):
                orow, irow = [], []
                for j, th in enumerate(thetas):
                    p_out = out_coords_rings[idx_r][j]
                    if idx_r == 0:
                        # Flat horizontal bottom build-plate rim!
                        ro = float(r_outer_grid[k, j])
                        ri = max(1.0, ro - wall_t)
                        p_in = mathutils.Vector((ri * math.cos(float(th)), ri * math.sin(float(th)), z_rim))
                    else:
                        p_in = solve_inward_point(p_out, z_rim, is_upper=True)
                        _l, _n, _id, d_chk = bvh_outer.find_nearest(p_in)
                        if d_chk is not None:
                            thickness_samples.append(d_chk)
                    orow.append(bm.verts.new(p_out))
                    irow.append(bm.verts.new(p_in))
                o_rings.append(orow)
                i_rings.append(irow)

            pole_in_pt = solve_inward_point(pole_out_pt, z_rim, is_upper=True)
            _l, _n, _id, d_chk = bvh_outer.find_nearest(pole_in_pt)
            if d_chk is not None:
                thickness_samples.append(d_chk)
            pole_out = bm.verts.new(pole_out_pt)
            pole_in = bm.verts.new(pole_in_pt)

            for k in range(nr - 1):
                for j in range(nth):
                    jn = (j + 1) % nth
                    bm.faces.new([o_rings[k][j], o_rings[k][jn], o_rings[k + 1][jn], o_rings[k + 1][j]])
                    bm.faces.new([i_rings[k][jn], i_rings[k][j], i_rings[k + 1][j], i_rings[k + 1][jn]])
            for j in range(nth):
                jn = (j + 1) % nth
                bm.faces.new([o_rings[-1][j], o_rings[-1][jn], pole_out])
                bm.faces.new([i_rings[-1][jn], i_rings[-1][j], pole_in])
                bm.faces.new([o_rings[0][jn], o_rings[0][j], i_rings[0][j], i_rings[0][jn]])
        else:
            z_rim = float(z_levels[valid_kz[-1]]) + z_export_shift
            for idx_r, k in enumerate(valid_kz):
                orow, irow = [], []
                for j, th in enumerate(thetas):
                    p_out = out_coords_rings[idx_r][j]
                    if idx_r == nr - 1:
                        # Flat horizontal top seating rim!
                        ro = float(r_outer_grid[k, j])
                        ri = max(1.0, ro - wall_t)
                        p_in = mathutils.Vector((ri * math.cos(float(th)), ri * math.sin(float(th)), z_rim))
                    else:
                        p_in = solve_inward_point(p_out, z_rim, is_upper=False)
                        _l, _n, _id, d_chk = bvh_outer.find_nearest(p_in)
                        if d_chk is not None:
                            thickness_samples.append(d_chk)
                    orow.append(bm.verts.new(p_out))
                    irow.append(bm.verts.new(p_in))
                o_rings.append(orow)
                i_rings.append(irow)

            pole_in_pt = solve_inward_point(pole_out_pt, z_rim, is_upper=False)
            _l, _n, _id, d_chk = bvh_outer.find_nearest(pole_in_pt)
            if d_chk is not None:
                thickness_samples.append(d_chk)
            pole_out = bm.verts.new(pole_out_pt)
            pole_in = bm.verts.new(pole_in_pt)

            for k in range(nr - 1):
                for j in range(nth):
                    jn = (j + 1) % nth
                    bm.faces.new([o_rings[k][j], o_rings[k][jn], o_rings[k + 1][jn], o_rings[k + 1][j]])
                    bm.faces.new([i_rings[k][jn], i_rings[k][j], i_rings[k + 1][j], i_rings[k + 1][jn]])
            for j in range(nth):
                jn = (j + 1) % nth
                bm.faces.new([o_rings[0][jn], o_rings[0][j], pole_out])
                bm.faces.new([i_rings[0][j], i_rings[0][jn], pole_in])
                bm.faces.new([o_rings[-1][j], o_rings[-1][jn], i_rings[-1][jn], i_rings[-1][j]])

        ts = np.array(thickness_samples, dtype=np.float64)
        print(
            f"[Wall Audit • {name}] True 3D perpendicular thickness across {len(ts):,} dome pts: "
            f"min={ts.min():.3f} mm, median={np.median(ts):.3f} mm, max={ts.max():.3f} mm (outer radius unchanged!)"
        )

        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)

        if flip_igloo_for_export:
            # Flip 180 deg around Z-mirrored? Wait: rotating 180 deg around X flips Y -> -Y (symmetric!)
            # and puts the wide flat top rim DEAD FLAT at Z = 0.0 mm like an igloo for rock-solid bed adhesion!
            # Wait: check X/Y symmetry of Lower_Diffuser_Bowl — is it symmetric under Y -> -Y?
            # Let's check: Front (-Y) and Back (+Y) skulls are symmetric, +X spoon is on X!
            # Rotating 180 deg around the X axis maps (x, y, z) -> (x, -y, z_max - z), preserving +X and -X!
            vv_tmp = np.empty(len(obj.data.vertices) * 3, dtype=np.float64)
            obj.data.vertices.foreach_get("co", vv_tmp)
            vv_tmp = vv_tmp.reshape(-1, 3)
            z_top_cur = float(vv_tmp[:, 2].max())
            mat_flip = mathutils.Matrix.Translation((0.0, 0.0, z_top_cur)) @ mathutils.Matrix.Rotation(math.pi, 4, "X")
            obj.data.transform(mat_flip)
            obj.data.update()

        return obj

    # Export Upper Diffuser Dome shifted so its flat bottom rim sits at Z = 0.0 mm on the build plate!
    upper_diff_obj = build_closed_dome_shell(
        z_u_arr, r_u_out, WALL_THICK_MM, cap_at_top=True,
        name="Grenade_LED_4_Upper_Diffuser_Dome", z_export_shift=-Z_UPPER_BASE, flip_igloo_for_export=False
    )
    export_stl(upper_diff_obj, out_upper_diff)

    # ========================================================================
    # 3. Sample Lower_Bowl inner filigree bowl envelope (Z = 4.5 .. 44.9 mm)
    # ========================================================================
    # Measure inner bottom floor height around (x=0, y=0)
    bot_hits = []
    for rx in np.linspace(0.0, 10.0, 6):
        for th in np.linspace(-math.pi, math.pi, 18, endpoint=False):
            ox, oy = float(rx) * math.cos(float(th)), float(rx) * math.sin(float(th))
            loc, _n, _i, _d = bvh_lower.ray_cast(
                mathutils.Vector((ox, oy, 30.0)), mathutils.Vector((0.0, 0.0, -1.0)), 35.0
            )
            if loc is not None and 1.5 < loc.z < 12.0:
                bot_hits.append(loc.z)
    z_floor_inner = max(bot_hits) if bot_hits else 5.2
    print(f"[Diffuser Gen] Measured Lower_Bowl inner floor Z = {z_floor_inner:.2f} mm")

    Z_LOWER_BOT = z_floor_inner + max(1.30, WIGGLE_RADIAL_MM)
    Z_SHELF_SEAT = 43.85
    Z_LOWER_TOP = 45.05

    N_PHI_L = 55
    phis_l = np.linspace(math.radians(-88.0), 0.0, N_PHI_L)  # South pole (-88 deg) up to equator (0 deg)
    sph_raw_l = np.full((N_PHI_L, N_TH), np.nan, dtype=np.float64)

    for ip, ph in enumerate(phis_l):
        cp, sp = math.cos(float(ph)), math.sin(float(ph))
        for j, th in enumerate(thetas):
            d_vec = mathutils.Vector((cp * math.cos(float(th)), cp * math.sin(float(th)), sp))
            loc, _n, _i, dist = bvh_lower.ray_cast(mathutils.Vector((0.0, 0.0, Z_SPH_C)), d_vec, 75.0)
            if loc is not None and 28.0 < dist < 60.0:
                sph_raw_l[ip, j] = dist

    sph_env_l = np.zeros_like(sph_raw_l)
    for ip in range(N_PHI_L):
        p0 = max(0, ip - 3)
        p1 = min(N_PHI_L, ip + 4)
        for j in range(N_TH):
            cols = [(j + k) % N_TH for k in range(-7, 8)]
            patch = sph_raw_l[p0:p1, cols]
            valid = patch[~np.isnan(patch)]
            if len(valid) > 0:
                sph_env_l[ip, j] = float(np.percentile(valid, 10))
            else:
                sph_env_l[ip, j] = 47.0

    for _ in range(3):
        sph_env_l = 0.25 * np.roll(sph_env_l, 1, axis=1) + 0.50 * sph_env_l + 0.25 * np.roll(sph_env_l, -1, axis=1)
    for ip in range(1, N_PHI_L - 1):
        sph_env_l[ip] = 0.25 * sph_env_l[ip - 1] + 0.50 * sph_env_l[ip] + 0.25 * sph_env_l[ip + 1]

    # Build Lower Diffuser Bowl Z-levels (clustered near bottom pole for smooth spherical cap + fine steps at top lip!)
    N_ZL_BODY = 48
    t_l = np.linspace(0.0, 1.0, N_ZL_BODY)
    z_body = Z_LOWER_BOT + (Z_SHELF_SEAT - Z_LOWER_BOT) * (1.0 - np.cos(0.5 * math.pi * t_l))
    z_lip = np.array([44.15, 44.55, Z_LOWER_TOP], dtype=np.float64)
    z_l_arr = np.concatenate([z_body, z_lip])
    N_ZL = len(z_l_arr)

    THROAT_CLEAR = max(0.95, WIGGLE_RADIAL_MM - 0.25)
    r_l_out = np.zeros((N_ZL, N_TH), dtype=np.float64)

    for kz, zz in enumerate(z_l_arr):
        for j in range(N_TH):
            # phis_l goes from -88 deg (low Z ~ 5mm) up to 0 deg (high Z ~ 53mm) -> z_curve is increasing!
            z_curve = Z_SPH_C + sph_env_l[:, j] * np.sin(phis_l)
            r_curve = sph_env_l[:, j] * np.cos(phis_l)
            order = np.argsort(z_curve)
            zc_s = z_curve[order]
            rc_s = r_curve[order]
            if zz <= zc_s[0]:
                r_shell = 0.0
            elif zz >= zc_s[-1]:
                r_shell = float(rc_s[-1])
            else:
                r_shell = float(np.interp(zz, zc_s, rc_s))

            if zz <= Z_SHELF_SEAT + 0.05:
                # Must pass straight DOWN through `r_shelf_throat` with THROAT_CLEAR wiggle room!
                r_allowed = min(r_shell - WIGGLE_RADIAL_MM, float(r_shelf_throat[j]) - THROAT_CLEAR)
                r_l_out[kz, j] = max(0.0, r_allowed)
            else:
                # Neat top seating lip above Z_SHELF_SEAT (43.85..45.05 mm) rests gently on the internal shelf
                # while staying 0.95 mm inside `r_collar_in`!
                lip_t = min(1.0, (zz - Z_SHELF_SEAT) / 0.55)
                r_body_top = min(r_shell - WIGGLE_RADIAL_MM, float(r_shelf_throat[j]) - THROAT_CLEAR)
                r_lip_max = float(r_collar_in[j]) - COLLAR_NECK_CLEAR
                r_l_out[kz, j] = (1.0 - lip_t) * r_body_top + lip_t * max(r_body_top, r_lip_max)

    # Enforce strict monotonic non-decreasing R going UP from bottom pole to top rim (`dR/dZ >= 0`)
    # so pushing straight DOWN (-Z) into Lower_Bowl has ZERO 3D undercut lock!
    for j in range(N_TH):
        for kz in range(N_ZL - 2, -1, -1):
            if r_l_out[kz, j] > r_l_out[kz + 1, j]:
                r_l_out[kz, j] = r_l_out[kz + 1, j]

    # Build Lower Diffuser Bowl upright in world space first (for 3D overlap verification & renders),
    # then export pre-flipped rim-down (igloo orientation, wide 2.0mm flat ring on Z=0) so it never wobbles on the bed!
    lower_diff_upright = build_closed_dome_shell(
        z_l_arr, r_l_out, WALL_THICK_MM, cap_at_top=False,
        name="Grenade_LED_5_Lower_Diffuser_Upright", z_export_shift=-Z_LOWER_BOT, flip_igloo_for_export=False
    )
    lower_diff_obj = clone_obj(lower_diff_upright, "Grenade_LED_5_Lower_Diffuser_Bowl")
    vv_l = np.empty(len(lower_diff_obj.data.vertices) * 3, dtype=np.float64)
    lower_diff_obj.data.vertices.foreach_get("co", vv_l)
    vv_l = vv_l.reshape(-1, 3)
    z_top_l = float(vv_l[:, 2].max())
    mat_igloo = mathutils.Matrix.Translation((0.0, 0.0, z_top_l)) @ mathutils.Matrix.Rotation(math.pi, 4, "X")
    lower_diff_obj.data.transform(mat_igloo)
    lower_diff_obj.data.update()
    export_stl(lower_diff_obj, out_lower_diff)

    # ========================================================================
    # 4. Automated 3D Overlap & Wiggle-Room Verification!
    # ========================================================================
    # Place all 5 parts at their exact assembled world coordinates and verify ZERO BVHTree triangle overlaps!
    upper_diff_world = clone_obj(upper_diff_obj, "Upper_Diff_World")
    upper_diff_world.location = (0.0, 0.0, Z_UPPER_BASE)
    lower_diff_world = clone_obj(lower_diff_upright, "Lower_Diff_World")
    lower_diff_world.location = (0.0, 0.0, Z_LOWER_BOT)
    lower_diff_upright.hide_render = True
    tray_world = clone_obj(tray_obj, "Tray_World")
    tray_world.location = (0.0, 0.0, Z_LOWER_TOP + 0.15)  # Sits right on top of the Lower Diffuser's flat seating rim!

    bpy.ops.object.select_all(action="DESELECT")
    for wo in (upper_diff_world, lower_diff_world, tray_world):
        wo.select_set(True)
    bpy.context.view_layer.objects.active = upper_diff_world
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    deps2 = bpy.context.evaluated_depsgraph_get()
    bvh_ud = BVHTree.FromObject(upper_diff_world, deps2)
    bvh_ld = BVHTree.FromObject(lower_diff_world, deps2)
    bvh_tr = BVHTree.FromObject(tray_world, deps2)

    ov_u_shell = len(bvh_ud.overlap(bvh_upper))
    ov_u_col = len(bvh_ud.overlap(bvh_lower))
    ov_l_bowl = len(bvh_ld.overlap(bvh_lower))
    ov_u_l = len(bvh_ud.overlap(bvh_ld))
    ov_tr_u = len(bvh_tr.overlap(bvh_ud))
    print(
        f"[3D Fit Verification] Intersecting triangle pairs -> "
        f"UpperDiff/UpperShell={ov_u_shell}, UpperDiff/SnapCollar={ov_u_col}, "
        f"LowerDiff/LowerBowl={ov_l_bowl}, UpperDiff/LowerDiff={ov_u_l}, Tray/UpperDiff={ov_tr_u}"
    )

    for label, o in [("Upper_Diffuser_Dome", upper_diff_obj), ("Lower_Diffuser_Bowl", lower_diff_obj)]:
        vv = np.empty(len(o.data.vertices) * 3, dtype=np.float64)
        o.data.vertices.foreach_get("co", vv)
        vv = vv.reshape(-1, 3)
        omn, omx = vv.min(axis=0), vv.max(axis=0)
        print(
            f"[OK] {label}: verts={len(vv):,}, tris={len(o.data.polygons):,}, "
            f"span={(omx - omn).round(2).tolist()} mm"
        )

    # ========================================================================
    # 5. Render Updated 5-Part Cross-Section (`08_`) & 5-Part Exploded (`11_`)
    # ========================================================================
    scene = bpy.context.scene
    engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1800
    scene.render.image_settings.file_format = "PNG"

    if not scene.world:
        scene.world = bpy.data.worlds.new("DiffWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.055, 0.075, 1.0)
        bg.inputs[1].default_value = 0.85

    def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.36, emit: float = 0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        if emit > 0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = rgba
            bsdf.inputs["Emission Strength"].default_value = emit
        return m

    mat_upper = make_mat("Mat_Upper", (0.72, 0.69, 0.65, 1.0), 0.42)
    mat_lower = make_mat("Mat_Lower", (0.32, 0.54, 0.76, 1.0), 0.38)
    mat_tray = make_mat("Mat_Tray", (0.92, 0.62, 0.18, 1.0), 0.32)
    mat_udiff = make_mat("Mat_UpperDiff", (0.85, 0.96, 1.0, 1.0), 0.22, emit=0.22)   # Frosted ice-cyan diffuser
    mat_ldiff = make_mat("Mat_LowerDiff", (0.72, 0.95, 0.88, 1.0), 0.22, emit=0.22)  # Frosted seafoam-cyan diffuser

    for o, m in [
        (upper_obj, mat_upper),
        (lower_obj, mat_lower),
        (tray_world, mat_tray),
        (upper_diff_world, mat_udiff),
        (lower_diff_world, mat_ldiff),
    ]:
        o.data.materials.clear()
        o.data.materials.append(m)

    upper_diff_obj.hide_render = True
    lower_diff_obj.hide_render = True
    tray_obj.hide_render = True

    lights_spec = [
        ("Key", (-0.8, -1.1, 0.85), 4.0, (1.0, 0.97, 0.92)),
        ("Fill", (1.1, -0.9, 0.35), 2.0, (0.82, 0.90, 1.0)),
        ("Rim", (0.1, 1.2, 0.75), 2.8, (1.0, 0.93, 0.86)),
    ]
    for lname, dvec, eng, col in lights_spec:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.energy = eng
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dvec).normalized() * 400.0
        lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("VerifyCam5")
    cam_d.lens = 58
    cam_d.clip_start = 1.0
    cam_d.clip_end = 2500.0
    cam = bpy.data.objects.new("VerifyCam5", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim_cam(pos: tuple[float, float, float], target: tuple[float, float, float]):
        cam.location = mathutils.Vector(pos)
        direction = mathutils.Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # A. Render 5-Part Exploded Stack (`11_..._Verify_5Part_Exploded_Diffusers.png`)
    upper_obj.location = (0.0, 0.0, 118.0)
    upper_diff_world.location = (0.0, 0.0, 44.0)
    tray_world.location = (0.0, 0.0, 6.0)
    lower_diff_world.location = (0.0, 0.0, -34.0)
    lower_obj.location = (0.0, 0.0, -96.0)
    aim_cam((-310.0, -540.0, 250.0), (4.0, 0.0, 72.0))
    render_exploded5.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_exploded5)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved 5-part exploded check -> {render_exploded5.name}")

    # B. Render 5-Part Assembled Cross-Section (`08_..._Verify_CrossSection_SnapCollar.png`)
    for o in (upper_obj, upper_diff_world, tray_world, lower_diff_world, lower_obj):
        o.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    latch_axis = math.radians(-40.0)
    plane_no = mathutils.Vector((math.cos(latch_axis - 0.5 * math.pi), math.sin(latch_axis - 0.5 * math.pi), 0.0))

    def bisect_keep_back(so):
        bm_s = bmesh.new()
        bm_s.from_mesh(so.data)
        res_b = bmesh.ops.bisect_plane(
            bm_s,
            geom=bm_s.verts[:] + bm_s.edges[:] + bm_s.faces[:],
            plane_co=(0.0, 0.0, 0.0),
            plane_no=plane_no,
            clear_outer=True,
            clear_inner=False,
        )
        cut_edges = [g for g in res_b["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
        if cut_edges:
            try:
                bmesh.ops.triangle_fill(bm_s, use_beauty=True, use_dissolve=False, edges=cut_edges)
            except Exception:
                pass
        bm_s.to_mesh(so.data)
        so.data.update()
        bm_s.free()

    for o in (upper_obj, upper_diff_world, tray_world, lower_diff_world, lower_obj):
        bisect_keep_back(o)

    cam_pos = plane_no * 355.0 + mathutils.Vector((0.0, 0.0, 108.0))
    aim_cam((cam_pos.x, cam_pos.y, cam_pos.z), (0.0, 0.0, 94.0))
    scene.render.filepath = str(render_cross)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved 5-part cross-section check -> {render_cross.name}")


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    parser = argparse.ArgumentParser(
        description="Build push-in Upper & Lower Translucent Diffuser STLs with wiggle room for MW_35_EmberCore_Holy_Hand_Grenade."
    )
    parser.add_argument("--project", default="MW_35_EmberCore_Holy_Hand_Grenade")
    parser.add_argument(
        "--wiggle-mm",
        type=float,
        default=1.25,
        help="Radial wiggle clearance in mm inside the outer shells (default: 1.25 mm radial = 2.50 mm smaller diameter)",
    )
    parser.add_argument("--wall-mm", type=float, default=2.00, help="True 3D inward diffuser wall thickness in mm (default: 2.00 mm)")
    args = parser.parse_args()

    proj_dir = MW_MODELS_DIR / args.project
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    cfg = {
        "upper_stl": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_1_Upper_Shell_mm.stl"),
        "lower_stl": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_2_Lower_Bowl_SnapCollar_mm.stl"),
        "tray_stl": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_3_DropIn_LED_Tray_mm.stl"),
        "out_upper_diff": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_4_Upper_Diffuser_Dome_mm.stl"),
        "out_lower_diff": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_5_Lower_Diffuser_Bowl_mm.stl"),
        "render_cross": str(photos_dir / "08_EmberCore_Holy_Hand_Grenade_Verify_CrossSection_SnapCollar.png"),
        "render_exploded5": str(photos_dir / "11_EmberCore_Holy_Hand_Grenade_Verify_5Part_Exploded_Diffusers.png"),
        "wiggle_radial_mm": args.wiggle_mm,
        "wall_thick_mm": args.wall_mm,
    }

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(cfg, tf, indent=2)
        cfg_path = tf.name

    blender_exe = find_blender_exe()
    cmd = [
        blender_exe,
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        cfg_path,
    ]
    print(f"Generating 2-Half Push-In Diffusers in {Path(blender_exe).parent.name}...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr)
        raise RuntimeError(f"Blender diffuser script exited with code {res.returncode}")

    for key in ("out_upper_diff", "out_lower_diff"):
        p = Path(cfg[key])
        meta = inspect_stl_file(p)
        print(f"[STL Check] {p.name}: {meta['triangles']:,} triangles ({meta['size_mb']} MB)")


if __name__ == "__main__":
    try:
        import bpy as _bpy  # type: ignore

        IN_BLENDER = True
    except ImportError:
        IN_BLENDER = False

    if IN_BLENDER:
        argv = sys.argv
        run_inside_blender(argv[argv.index("--") + 1])
    else:
        run_from_host()
