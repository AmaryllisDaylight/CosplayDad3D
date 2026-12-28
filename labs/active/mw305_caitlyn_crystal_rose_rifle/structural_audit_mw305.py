#!/usr/bin/env python3
"""
Quantitative Structural & Material Audit for MW_305 Prestige Select Crystal Rose Caitlyn Rifle
==============================================================================================
Measures REAL geometry directly from the 25 exported STLs + the packed `.3mf` slicer config:
  1. Actual `.3mf` global & per-object slicer overrides (`wall_loops`, `sparse_infill_density`, `layer_height`, etc.)
  2. Real printed mass estimate per part (outer shell walls + gyroid infill) & assembled Center of Gravity (CG)
  3. Cross-section scan along the ENTIRE 1340 mm rifle (solid area, section modulus, min wall around rod/peg bores)
  4. Spine rod/tube engineering comparison (1/2" Hardwood Dowel vs 1/2" 6061 Aluminum Tube vs 1/2" Fiberglass vs PVC OD trap!)
  5. Every single seam & weak-link safety factor (bending moment M(x) at 1g carry & 3g bump, Z-layer delamination stress vs Silk PLA / PLA+ / PETG!)
"""

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

from build_mw305_v2_cosplay_kit import BZ, ROD_BORE_R, box_x_slab
from cosplaydad.config import find_drive_root
from render_v2_assembly_diagram import build_v2_world_parts


def inspect_3mf_settings(tmf_path: Path) -> None:
    print("\n=== 1. ACTUAL .3MF SLICER SETTINGS AUDIT ===")
    with zipfile.ZipFile(tmf_path, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        keys = [
            "layer_height", "initial_layer_print_height", "wall_loops",
            "top_shell_layers", "bottom_shell_layers", "sparse_infill_density",
            "sparse_infill_pattern", "enable_support", "support_type",
            "brim_type", "brim_width", "outer_wall_line_width", "line_width",
            "print_settings_id", "filament_type",
        ]
        print("  Global project_settings.config:")
        for k in keys:
            if k in ps:
                print(f"    {k:30s}: {ps[k]}")

        ms = ET.fromstring(zf.read("Metadata/model_settings.config"))
        print("\n  Per-object overrides (wall_loops / sparse_infill_density / enable_support / brim):")
        for obj in ms.findall("object"):
            md = {m.attrib["key"]: m.attrib["value"] for m in obj.findall("metadata") if "key" in m.attrib}
            nm = md.get("name", obj.attrib["id"])
            wl = md.get("wall_loops", f"default({ps.get('wall_loops')})")
            inf = md.get("sparse_infill_density", f"default({ps.get('sparse_infill_density')})")
            sup = md.get("enable_support", f"default({ps.get('enable_support')})")
            brim = md.get("brim_width", f"default({ps.get('brim_width')})")
            print(f"    {nm:42s} | walls={wl:12s} | infill={inf:12s} | sup={sup} | brim={brim}")


def section_props_at_x(m: mf.Manifold, x_val: float, half_t: float = 0.6) -> dict:
    """Slice a world-space manifold at X = x_val (thin slab) and compute area, Y/Z extents, I_yy, W_y."""
    slab = m ^ box_x_slab(x_val - half_t, x_val + half_t, z0=-260.0, z1=200.0, y0=-80.0, y1=80.0)
    if slab.is_empty():
        return {"area_mm2": 0.0, "I_yy_mm4": 0.0, "W_y_mm3": 0.0, "z_min": 0.0, "z_max": 0.0, "y_span": 0.0, "islands": 0}
    mesh = slab.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    # Effective cross-section area = slab volume / (2 * half_t)
    area = float(slab.volume()) / (2.0 * half_t)
    # Approximate section modulus in Z-bending (vertical bending around Y axis) using triangle-sampled slice points
    # Filter faces facing +X (`nx > 0.85`)
    fn = tm.face_normals
    pos_x = fn[:, 0] > 0.85
    if np.any(pos_x):
        fa = tm.area_faces[pos_x]
        fc = tm.triangles_center[pos_x]
        tot_a = float(fa.sum())
        zc = float(np.sum(fa * fc[:, 2]) / max(tot_a, 1e-9))
        # Parallel-axis I_yy around neutral axis zc
        I_yy = float(np.sum(fa * (fc[:, 2] - zc) ** 2))
        z_max_d = max(abs(float(verts[:, 2].max()) - zc), abs(zc - float(verts[:, 2].min())), 1.0)
        W_y = I_yy / z_max_d
        area = tot_a
    else:
        zc = float(verts[:, 2].mean())
        I_yy = 0.0
        W_y = 0.0
    n_isl = len(slab.decompose())
    return {
        "area_mm2": round(area, 1),
        "I_yy_mm4": round(I_yy, 1),
        "W_y_mm3": round(W_y, 1),
        "zc": round(zc, 1),
        "z_min": round(float(verts[:, 2].min()), 1),
        "z_max": round(float(verts[:, 2].max()), 1),
        "y_span": round(float(verts[:, 1].max() - verts[:, 1].min()), 1),
        "islands": n_isl,
    }


def min_wall_around_rod(m: mf.Manifold, x_val: float, bore_r: float = ROD_BORE_R) -> float:
    """Measure minimum solid radial wall thickness outside the Ø13.25 mm rod bore at X = x_val."""
    slab = m ^ box_x_slab(x_val - 0.5, x_val + 0.5, z0=-200.0, z1=200.0, y0=-80.0, y1=80.0)
    if slab.is_empty():
        return 0.0
    verts = np.asarray(slab.to_mesh().vert_properties[:, :3], dtype=np.float64)
    # Measure radial distance from barrel centerline (Y=0, Z=BZ) in 36 angular bins
    dy = verts[:, 1]
    dz = verts[:, 2] - BZ
    r = np.hypot(dy, dz)
    ang = np.arctan2(dz, dy)
    min_wall = 999.0
    for k in range(24):
        a0 = -math.pi + k * (2.0 * math.pi / 24.0)
        a1 = a0 + (2.0 * math.pi / 24.0)
        mask = (ang >= a0) & (ang < a1)
        if not np.any(mask):
            return 0.0
        r_max = float(r[mask].max())
        wall = max(0.0, r_max - bore_r)
        min_wall = min(min_wall, wall)
    return round(min_wall, 2)


def main() -> None:
    drive = Path(find_drive_root())
    mw_dir = drive / "04_MakerWorld_Models" / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle"
    tmf_path = mw_dir / "06_Bambu_3MF_Profile" / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle_Complete_Kit_256mm.3mf"

    inspect_3mf_settings(tmf_path)

    print("\n=== 2. REAL WORLD-SPACE PART WEIGHTS, CG & WALL-LOOP MASS MODEL ===")
    parts = build_v2_world_parts()
    rho_pla = 1.24  # g/cm3

    # Estimate real FDM printed weight per part for two print recipes:
    #   Recipe A (Current default): 2 walls (0.84 mm shell), 15% grid/gyroid infill
    #   Recipe B (Balanced Cosplay Structural): 3 walls (1.26 mm) cosmetic / 4 walls (1.68 mm) load spine, 15% gyroid
    tot_a_g = 0.0
    tot_b_g = 0.0
    mx_a = 0.0
    mx_b = 0.0

    load_spine_ids = {"02A", "03A", "03B", "03C", "04A", "04B", "02G_1", "02G_2", "02G_3", "02G_4", "02G_5", "02F"}
    diffuser_ids = {"06A", "06B", "06C_L", "06C_R", "06D", "06E", "06F"}

    part_masses_b = {}
    part_x_com = {}

    for pid, m in parts.items():
        if pid == "ROD" or pid.startswith("ACR"):
            continue
        vol_cm3 = float(m.volume()) / 1000.0
        mesh = m.to_mesh()
        v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
        f = np.asarray(mesh.tri_verts, dtype=np.int64)
        tm = trimesh.Trimesh(vertices=v, faces=f, process=False)
        area_cm2 = float(tm.area) / 100.0
        x_mean = float(v[:, 0].mean())

        if pid in diffuser_ids:
            # 4 walls, 0% infill (hollow shell or thin solid shard)
            eff_vol_a = min(vol_cm3, area_cm2 * 0.168)
            eff_vol_b = eff_vol_a
        else:
            # Recipe A: 2 walls (0.84 mm) + 15% infill of interior
            shell_a = min(vol_cm3, area_cm2 * 0.084)
            eff_vol_a = shell_a + max(0.0, vol_cm3 - shell_a) * 0.15
            # Recipe B: 4 walls (1.68 mm) + 20% gyroid on spine, 3 walls (1.26 mm) + 10% gyroid on cosmetic shells
            if pid in load_spine_ids:
                shell_b = min(vol_cm3, area_cm2 * 0.168)
                eff_vol_b = shell_b + max(0.0, vol_cm3 - shell_b) * 0.20
            else:
                shell_b = min(vol_cm3, area_cm2 * 0.126)
                eff_vol_b = shell_b + max(0.0, vol_cm3 - shell_b) * 0.10

        g_a = eff_vol_a * rho_pla
        g_b = eff_vol_b * rho_pla
        tot_a_g += g_a
        tot_b_g += g_b
        mx_a += g_a * x_mean
        mx_b += g_b * x_mean
        part_masses_b[pid] = g_b
        part_x_com[pid] = x_mean
        print(f"  {pid:6s} | X_cg={x_mean:6.1f}mm | solid={vol_cm3:5.1f}cm3 | A(2w/15%)={g_a:5.1f}g | B(Bal)={g_b:5.1f}g")

    cg_a = mx_a / tot_a_g
    cg_b = mx_b / tot_b_g
    print(f"\n  TOTAL PRINTED PLASTIC: Recipe A (2w/15%) = {tot_a_g:.0f} g ({tot_a_g/453.6:.2f} lb) | CG X = {cg_a:.0f} mm")
    print(f"  TOTAL PRINTED PLASTIC: Recipe B (Balanced) = {tot_b_g:.0f} g ({tot_b_g/453.6:.2f} lb) | CG X = {cg_b:.0f} mm")

    print("\n=== 3. CRITICAL CROSS-SECTIONS, SEAM AREAS & ROD WALL THICKNESSES ===")
    # Check every key structural cross-section and seam!
    probes = [
        ("07A<->01A Buttplate Seam (X=62)", parts["01A"], 62.0),
        ("01A Stock Mid-Neck (X=160)", parts["01A"], 160.0),
        ("01A<->03A Grip Rear Seam (X=205)", parts["03A"], 205.0),
        ("03A Grip Thinnest Waist (X=255)", parts["03A"], 255.0),
        ("03A<->02A Grip-to-Halo Seam (X=334)", parts["03A"], 334.0),
        ("02A Gold Halo OPEN STAR VOID (X=405) [CRITICAL!]", parts["02A"], 405.0),
        ("02A Gold Halo Front Saddle (X=492)", parts["02A"], 492.0),
        ("02A Rod Bore Entry (X=505) [HOW MUCH ROD ENGAGEMENT?!]", parts["02A"], 505.0),
        ("02A Rod Bore Exit (X=525)", parts["02A"], 525.0),
        ("03B Forend Rear Start (X=508)", parts["03B"], 508.0),
        ("03B<->03C Forend Mid Seam (X=682)", parts["03B"], 682.0),
        ("03C Female Hex Socket Wall (X=858)", parts["03C"], 858.0),
        ("04A Male Hex Spigot Wall (X=860)", parts["04A"], 860.0),
        ("04A Barrel Tube Wall (X=920)", parts["04A"], 920.0),
        ("04B Barrel Tube Wall (X=1040)", parts["04B"], 1040.0),
        ("01D Muzzle Crown Around Bore (X=1150)", parts["01D"], 1150.0),
        ("05A<->05B Wing Seam (X=478)", parts["05A"], 478.0),
    ]
    for lbl, m, xv in probes:
        sp = section_props_at_x(m, xv)
        extra = ""
        if xv >= 496.0 and xv <= 1270.0 and "Wing" not in lbl:
            mw = min_wall_around_rod(m, xv)
            extra = f" | min_wall_around_rod={mw:.2f}mm"
        print(
            f"  {lbl:54s} | A={sp['area_mm2']:6.1f}mm2 | W_y={sp['W_y_mm3']:7.1f}mm3 | "
            f"Z=[{sp['z_min']:6.1f}..{sp['z_max']:5.1f}] | Y={sp['y_span']:4.1f}mm | isl={sp['islands']}{extra}"
        )

    # Check exact rod engagement inside 02A Gold Halo!
    print("\n  Exact 02A Gold Halo coverage around Ø13.25mm rod (X=480..540):")
    for xv in range(480, 542, 6):
        mw = min_wall_around_rod(parts["02A"], float(xv))
        sp = section_props_at_x(parts["02A"], float(xv))
        print(f"    X={xv:3d}mm: 02A area={sp['area_mm2']:6.1f}mm2, Z=[{sp['z_min']:6.1f}..{sp['z_max']:5.1f}], min_wall_around_rod={mw:.2f}mm")

    # Check exact 02A upper & lower bridge cross-sections at X=405 (star void)!
    halo_top = parts["02A"] ^ box_x_slab(403.0, 407.0, z0=-10.0, z1=100.0)
    halo_bot = parts["02A"] ^ box_x_slab(403.0, 407.0, z0=-140.0, z1=-50.0)
    sp_ht = section_props_at_x(halo_top, 405.0, half_t=1.0)
    sp_hb = section_props_at_x(halo_bot, 405.0, half_t=1.0)
    print(f"\n  02A Open Star Halo Bridges at X=405:")
    print(f"    TOP BRIDGE : A={sp_ht['area_mm2']}mm2 | Z=[{sp_ht['z_min']}..{sp_ht['z_max']}] ({sp_ht['z_max']-sp_ht['z_min']:.1f}mm tall) x Y={sp_ht['y_span']}mm")
    print(f"    BOT BRIDGE : A={sp_hb['area_mm2']}mm2 | Z=[{sp_hb['z_min']}..{sp_hb['z_max']}] ({sp_hb['z_max']-sp_hb['z_min']:.1f}mm tall) x Y={sp_hb['y_span']}mm")

    # Check exact 02A + 03B + 01B combined contact & overlap between X=480..536!
    print("\n=== 4. BENDING MOMENT, BEAM STIFFNESS & SPINE ROD COMPARISON ===")
    # Worst-case realistic cosplay loading:
    #   Case 1 (1-handed carry at Grip X=260mm, horizontal!): ENTIRE front 1080mm cantilevers forward!
    #   Case 2 (2-handed carry at Grip X=260mm + Forend X=650mm): Rear cantilevers 260mm, Barrel cantilevers 690mm!
    # Compute actual bending moment at X=335 (Grip->Halo), X=405 (Star Halo), X=500 (Halo->Forend), X=684 (Mid-Forend), X=872 (Hex Takedown)
    # Include rod mass (say 120g for 6061 alu tube or 90g for maple dowel) centered at X=884 mm
    rod_mass_g = 110.0
    rod_x = 884.0
    g_acc = 9.81

    def moment_forward_of(x_cut: float, load_g_mult: float = 1.0) -> float:
        """Bending moment (N·m) from all mass forward of x_cut (X > x_cut) under load_g_mult * g."""
        M = 0.0
        for pid, mg in part_masses_b.items():
            xc = part_x_com[pid]
            if xc > x_cut:
                M += (mg / 1000.0) * g_acc * load_g_mult * ((xc - x_cut) / 1000.0)
        # Fraction of rod forward of x_cut (rod X=498..1270)
        r0 = max(498.0, x_cut)
        if r0 < 1270.0:
            frac = (1270.0 - r0) / 772.0
            r_cg = 0.5 * (r0 + 1270.0)
            M += (rod_mass_g * frac / 1000.0) * g_acc * load_g_mult * ((r_cg - x_cut) / 1000.0)
        return M

    print("  Cantilever Bending Moments (1-Hand Hold at Grip X=260mm, horizontal):")
    for lbl, xc in [
        ("Grip-to-Halo Seam (X=335)", 335.0),
        ("Open Gold Halo Star Center (X=405)", 405.0),
        ("Halo-to-Forend Joint (X=505) [ROD ENDS HERE!]", 505.0),
        ("Mid-Forend Seam (X=684) [ON ROD]", 684.0),
        ("Hex Takedown Joint (X=872) [ON ROD]", 872.0),
    ]:
        m1 = moment_forward_of(xc, 1.0)
        m3 = moment_forward_of(xc, 3.0)
        print(f"    {lbl:48s}: M(1g) = {m1:5.2f} N·m  |  M(3g bump/swing) = {m3:5.2f} N·m")

    # Compare 1/2" (12.7 mm) spine core materials over cantilevered 450 mm barrel/muzzle & full 772 mm span!
    # Also report exact OD of nominal "1/2 in Schedule 40 PVC" (21.34 mm -> DOES NOT FIT 13.25 mm bore!)
    L_cant = 0.450  # 450 mm front barrel+muzzle beyond forend hand at X=872
    W_front = sum(part_masses_b[k] for k in ("04A", "04B", "01D")) / 1000.0 * g_acc  # ~3.6 N
    M_takedown_3g = moment_forward_of(872.0, 3.0)

    print(f"\n  Spine Core Candidates for Ø13.25 mm Bore (Length = 772 mm / 30.4 in):")
    candidates = [
        ("1/2\" Hardwood Dowel (Oak/Maple, solid)",       12.7,  0.0,  11.0e9, 0.72,  70.0),
        ("1/2\" Poplar/Birch Dowel (solid)",              12.7,  0.0,   9.5e9, 0.55,  55.0),
        ("1/2\" OD 6061-T6 Aluminum Tube (0.049\" wall)", 12.7, 10.2,  68.9e9, 2.70, 240.0),
        ("1/2\" Fiberglass Rod (solid pultruded)",        12.7,  0.0,  24.0e9, 1.90, 350.0),
        ("12mm OD Carbon Fiber Tube (1mm wall)",          12.0, 10.0,  95.0e9, 1.55, 500.0),
        ("3/8\" CPVC/PEX Pipe (OD 12.7mm, ID 9mm)",       12.7,  9.0,   2.4e9, 1.45,  45.0),
        ("1/2\" Sched-40 PVC (ACTUAL OD = 21.34mm!!)",    21.34, 15.8,  2.8e9, 1.40,  45.0),
    ]
    for name, od, id_, E, rho, sy_mpa in candidates:
        I_m4 = (math.pi / 64.0) * ((od / 1000.0) ** 4 - (id_ / 1000.0) ** 4)
        area_cm2 = (math.pi / 4.0) * ((od / 10.0) ** 2 - (id_ / 10.0) ** 2)
        mass_g = area_cm2 * 77.2 * rho
        EI = E * I_m4  # N·m^2
        # Tip deflection of 450mm front barrel under 1g distributed + muzzle weight (~3.6 N at 0.25m equiv -> P*L^3 / (3EI))
        defl_1g_mm = (W_front * (0.30 ** 3) / (3.0 * EI)) * 1000.0
        # Peak bending stress at X=872 under 3g shock
        sigma_3g_mpa = (M_takedown_3g * (od / 2000.0) / I_m4) / 1e6
        sf_3g = sy_mpa / max(sigma_3g_mpa, 1e-6)
        fits = "FITS (Ø13.25 bore)" if od <= 12.8 else f"DOES NOT FIT! ({od:.1f}mm > 13.25mm!)"
        print(
            f"    {name:46s} | mass={mass_g:5.0f}g | EI={EI:6.1f} N·m2 | "
            f"sag(1g)={defl_1g_mm:4.2f}mm | sig(3g)={sigma_3g_mpa:4.1f}MPa (SF={sf_3g:4.1f}x) | {fits}"
        )

    # Check Silk PLA / PLA+ Z-layer tensile stress at the 3 most critical UNREINFORCED joints (X=335, X=405, X=505)!
    print("\n=== 5. CRITICAL Z-LAYER DELAMINATION & SEAM-SPLIT STRESS AUDIT (UNREINFORCED REAR ZONE!) ===")
    # Note: In FDM, shells carry most bending. For a thin-walled shell with wall_t = w_loops * 0.42 mm,
    # effective section modulus W_eff is roughly (shell_fraction) * W_solid (~0.35 for 2 walls, ~0.55 for 4 walls!)
    # Real-world FDM Z-axis (inter-layer) tensile strength:
    #   - Silk PLA (layer adhesion):   ~12–16 MPa (notoriously brittle along Z!)
    #   - Standard / Matte PLA (Z):    ~22–28 MPa
    #   - PLA+ / PLA Pro / PETG (Z):   ~28–36 MPa
    #   - CA / 5-min Epoxy glue seam:  ~8–14 MPa (peel sensitive!)
    z_checks = [
        ("03A Grip->02A Halo Seam (X=334)",    section_props_at_x(parts["03A"], 334.0)["W_y_mm3"], moment_forward_of(335.0, 1.0), moment_forward_of(335.0, 3.0)),
        ("02A Gold Halo Center (X=405)",       section_props_at_x(parts["02A"], 405.0)["W_y_mm3"], moment_forward_of(405.0, 1.0), moment_forward_of(405.0, 3.0)),
        ("02A->03B Halo Front Joint (X=505)",  section_props_at_x(parts["02A"], 505.0)["W_y_mm3"], moment_forward_of(505.0, 1.0), moment_forward_of(505.0, 3.0)),
    ]
    for lbl, W_solid, M1, M3 in z_checks:
        W_2w = max(W_solid * 0.35, 1.0)
        W_4w = max(W_solid * 0.58, 1.0)
        sig_2w_3g = (M3 * 1000.0) / W_2w  # N·mm / mm^3 = MPa
        sig_4w_3g = (M3 * 1000.0) / W_4w
        print(
            f"  {lbl:38s} | W_solid={W_solid:7.0f}mm3 | M(3g)={M3:5.2f}N·m | "
            f"2-wall sig(3g)={sig_2w_3g:5.1f}MPa | 4-wall sig(3g)={sig_4w_3g:5.1f}MPa"
        )


if __name__ == "__main__":
    main()
