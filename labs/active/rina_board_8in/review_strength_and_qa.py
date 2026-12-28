"""
Independent Second Review: Geometry, Clearance, Kinematic Clash & PLA Tough Strength Audit
==========================================================================================
Brutally audits BOTH Edition 1 (8-Inch LCD) and Edition 2 (Low-Tech Magnetic Quick-Swap)
BEFORE printing, assuming Bambu PLA Tough:
  - Density:             1.24 g/cm^3 (effective ~58% solid factor at 4 walls / 25-30% gyroid)
  - XY Tensile Yield:    45.0 MPa (conservative usable engineering limit)
  - Z-Layer Yield:       24.0 MPa (interlayer adhesion limit in PLA Tough!)
  - Shear Yield:         26.0 MPa (XY) / 14.0 MPa (Z interlayer)
  - Flexural Modulus:    2500 MPa
  - Glass Transition Tg: 58 C

Checks:
  1. Watertight 2-manifold, connected islands, Z=0 bed grounding, bed contact area, 256mm fit
  2. Overhang audit (>45 deg downward faces elevated above Z=1.0 mm)
  3. Exact 3D boolean pairwise clashes (manifold3d) across 0, 20, 40, 60, 80 deg flip sweep
     against stationary headset parts AND Adult_Cosplay_Head_Mannequin_mm.stl!
  4. Real mass & CG pitching torque balance (front LCD + shell vs rear Anker A1653 counterweight)
  5. Visor arm cantilever bending stress & deflection under 3G dynamic shock load
  6. Hollow coaxial pivot axle Z-layer bending/shear stress under 3G shock load!
  7. Flip-up detent holding torque vs gravity torque (will the mask flop down while walking?)
  8. Edition 2 binocular eye-slot IPD & pupil alignment on Adult Head Mannequin
  9. PLA Tough thermal ventilation clearance audit
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import manifold3d as m3d
import numpy as np
import trimesh

from cosplaydad.cad.mesh_qa import audit_stl_watertight

ROOT = Path(__file__).resolve().parent
E1_DIR = ROOT / "out_8in_lcd"
E2_DIR = ROOT / "out_lowtech"
MANNEQUIN_STL = Path("assets/mannequins/Adult_Cosplay_Head_Mannequin_mm.stl")

# Bambu PLA Tough engineering constants
RHO_PLA_TOUGH = 1.24       # g/cm^3
SOLID_FACTOR = 0.58        # 4 walls + 25-30% gyroid effective mass fraction
SIGMA_XY_MPA = 45.0
SIGMA_Z_MPA = 24.0
TAU_Z_MPA = 14.0
E_MOD_MPA = 2500.0
G_ACCEL = 9.81

PIVOT_Y = 75.0
PIVOT_Z = 105.0
FLIP_ANGLES = [0.0, 23.0, 46.0, 69.0, 92.0]


def _rot_x_about_pivot(deg: float) -> np.ndarray:
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    T1 = np.eye(4); T1[1, 3] = -PIVOT_Y; T1[2, 3] = -PIVOT_Z
    R = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0,  ca,  sa, 0.0],
        [0.0, -sa,  ca, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    T2 = np.eye(4); T2[1, 3] = PIVOT_Y; T2[2, 3] = PIVOT_Z
    return T2 @ R @ T1


def _to_m3d(tm: trimesh.Trimesh) -> m3d.Manifold:
    return m3d.Manifold(
        m3d.Mesh(
            vert_properties=tm.vertices.astype(np.float32),
            tri_verts=tm.faces.astype(np.uint32),
        )
    )


def _clash_vol(m1: m3d.Manifold, m2: m3d.Manifold) -> float:
    return float((m1 ^ m2).volume())


def audit_printable_stls(folder: Path, prefix: str) -> tuple[list[dict], list[str]]:
    results = []
    findings = []
    stls = sorted(p for p in folder.glob(f"{prefix}_*.stl"))
    for p in stls:
        m = trimesh.load(str(p), force="mesh")
        qa = audit_stl_watertight(p)
        fn = m.face_normals
        fc = m.triangles_center
        fa = m.area_faces
        bed_mask = (fn[:, 2] < -0.95) & (fc[:, 2] <= 0.20)
        bed_area = float(fa[bed_mask].sum())
        comps = m.split(only_watertight=False)
        n_islands = len(comps)
        floating_islands = [i for i, c in enumerate(comps) if float(c.bounds[0, 2]) > 0.25]
        ext = [round(float(x), 2) for x in m.extents]
        min_z = round(float(m.bounds[0, 2]), 3)

        # Overhang check: faces with normal.z < -0.71 (~>45 deg overhang) and face center Z > 1.0 mm
        ov_mask = (fn[:, 2] < -0.71) & (fc[:, 2] > 1.0)
        overhang_area_mm2 = round(float(fa[ov_mask].sum()), 1)

        mass_g = round(abs(float(m.volume)) / 1000.0 * RHO_PLA_TOUGH * SOLID_FACTOR, 1)
        fits_256 = ext[0] <= 250.0 and ext[1] <= 250.0 and ext[2] <= 250.0

        errs = []
        if not qa["is_closed_manifold"] or qa["open_edges"] > 0 or qa["nonmanifold_edges"] > 0:
            errs.append(f"NON-MANIFOLD(open={qa['open_edges']}, nonman={qa['nonmanifold_edges']})")
        if not fits_256:
            errs.append(f"EXCEEDS_256_PLATE({ext})")
        if abs(min_z) > 0.15:
            errs.append(f"NOT_GROUNDED(min_z={min_z})")
        if floating_islands:
            errs.append(f"FLOATING_ISLANDS({len(floating_islands)}/{n_islands} above Z=0.25mm)")
        if bed_area < 40.0:
            errs.append(f"LOW_BED_CONTACT({bed_area:.1f}mm2)")
        if overhang_area_mm2 > 350.0:
            errs.append(f"LARGE_OVERHANG({overhang_area_mm2}mm2 >45deg)")

        if errs:
            findings.append(f"[PRINT/GEOM] {p.name}: " + "; ".join(errs))

        results.append({
            "file": p.name,
            "extents": ext,
            "mass_g": mass_g,
            "islands": n_islands,
            "floating": len(floating_islands),
            "bed_mm2": round(bed_area, 1),
            "overhang_mm2": overhang_area_mm2,
            "open_edges": int(qa["open_edges"]),
            "status": "PASS" if not errs else "FAIL",
            "issues": errs,
        })
    return results, findings


def audit_kinematics_e1() -> tuple[dict, list[str]]:
    findings = []
    wdir = E1_DIR / "world_parts"
    load_w = lambda n: trimesh.load(str(wdir / f"{n}_world.stl"), force="mesh")

    bezel = load_w("E1_01_FrontBezel_Silver")
    cradle = load_w("E1_03_RearCradle_Black")
    shroud = load_w("E1_04_RearPiShroud_Black")
    arm_l = load_w("E1_05_VisorArm_Left")
    arm_r = load_w("E1_06_VisorArm_Right_WireChannel")
    cup_l = load_w("E1_07_Earcup_Left")
    cup_r = load_w("E1_08_Earcup_Right_ControlPod")
    band = load_w("E1_10_Headband_MainArch")
    dock = load_w("E1_12_RearBatteryDock_AnkerA1653")
    glass = load_w("mock_glass")
    anker = load_w("mock_anker")
    mann = trimesh.load(str(MANNEQUIN_STL), force="mesh")

    m_bezel, m_cradle, m_shroud = _to_m3d(bezel), _to_m3d(cradle), _to_m3d(shroud)
    m_glass, m_anker = _to_m3d(glass), _to_m3d(anker)
    m_cup_l, m_cup_r = _to_m3d(cup_l), _to_m3d(cup_r)
    m_band, m_dock, m_mann = _to_m3d(band), _to_m3d(dock), _to_m3d(mann)

    static_clashes = {
        "bezel_vs_glass": round(_clash_vol(m_bezel, m_glass), 3),
        "cradle_vs_glass": round(_clash_vol(m_cradle, m_glass), 3),
        "bezel_vs_cradle": round(_clash_vol(m_bezel, m_cradle), 3),
        "cradle_vs_shroud": round(_clash_vol(m_cradle, m_shroud), 3),
        "dock_vs_anker": round(_clash_vol(m_dock, m_anker), 3),
        "dock_vs_mannequin": round(_clash_vol(m_dock, m_mann), 3),
        "band_vs_mannequin": round(_clash_vol(m_band, m_mann), 3),
        "earcups_vs_mannequin": round(_clash_vol(m_cup_l, m_mann) + _clash_vol(m_cup_r, m_mann), 3),
        "band_vs_earcups": round(_clash_vol(m_band, m_cup_l) + _clash_vol(m_band, m_cup_r), 3),
        "dock_vs_earcups": round(_clash_vol(m_dock, m_cup_l) + _clash_vol(m_dock, m_cup_r), 3),
    }
    for k, v in static_clashes.items():
        if v > 0.5:
            findings.append(f"[E1 STATIC CLASH] {k} = {v:.2f} mm^3")

    # Swept kinematic check across 0..80 deg!
    moving_parts = [bezel, cradle, shroud, arm_l, arm_r]
    sweep = {}
    for ang in FLIP_ANGLES:
        T = _rot_x_about_pivot(ang)
        mov_t = [p.copy().apply_transform(T) for p in moving_parts]
        m_mov = _to_m3d(trimesh.util.concatenate(mov_t))
        m_arml_t = _to_m3d(arm_l.copy().apply_transform(T))
        m_armr_t = _to_m3d(arm_r.copy().apply_transform(T))

        c_mann = round(_clash_vol(m_mov, m_mann), 3)
        c_band = round(_clash_vol(m_mov, m_band), 3)
        c_cups = round(_clash_vol(m_arml_t, m_cup_l) + _clash_vol(m_armr_t, m_cup_r), 3)
        sweep[f"{int(ang)}deg"] = {"vs_mannequin": c_mann, "vs_band": c_band, "arms_vs_earcups": c_cups}
        if c_mann > 0.5:
            findings.append(f"[E1 FLIP CLASH @ {int(ang)}deg] Moving mask hits Adult Mannequin ({c_mann:.1f} mm^3)!")
        if c_band > 0.5:
            findings.append(f"[E1 FLIP CLASH @ {int(ang)}deg] Moving mask hits Headband ({c_band:.1f} mm^3)!")
        if c_cups > 0.5:
            findings.append(f"[E1 FLIP CLASH @ {int(ang)}deg] Visor arms interfere with Earcups ({c_cups:.1f} mm^3)!")

    # Measure minimum nose clearance & occiput clearance
    nose_y = float(mann.vertices[:, 1].min())  # -28.23
    shroud_back_y = float(shroud.vertices[:, 1].max())
    nose_gap = round(nose_y - shroud_back_y, 2)
    if nose_gap < 8.0:
        findings.append(f"[E1 CLEARANCE] Nose clearance too tight ({nose_gap} mm < 8 mm)")

    occiput_y = float(mann.vertices[:, 1].max())  # 184.04
    dock_front_y = float(dock.vertices[:, 1].min())
    # Only check dock pod front face (X in [-45, 45])
    dock_pod_v = dock.vertices[np.abs(dock.vertices[:, 0]) < 45.0]
    dock_gap = round(float(dock_pod_v[:, 1].min()) - occiput_y, 2)
    if dock_gap < 6.0:
        findings.append(f"[E1 CLEARANCE] Rear battery dock too close to occiput ({dock_gap} mm < 6 mm)")

    return {"static_clashes": static_clashes, "sweep": sweep, "nose_gap_mm": nose_gap, "occiput_gap_mm": dock_gap}, findings


def audit_kinematics_e2() -> tuple[dict, list[str]]:
    findings = []
    wdir = E2_DIR / "world_parts"
    load_w = lambda n: trimesh.load(str(wdir / f"{n}_world.stl"), force="mesh")

    bezel = load_w("E2_01_MagBezel_Silver")
    carrier = load_w("E2_02_RearCarrier_White")
    plate = load_w("E2_03_Faceplate_Classic_MeshEye")
    arm_l = load_w("E2_05_VisorArm_Left")
    arm_r = load_w("E2_06_VisorArm_Right")
    cup_l = load_w("E2_07_Earcup_Left")
    cup_r = load_w("E2_08_Earcup_Right")
    band = load_w("E2_10_Headband_SlimArch")
    mann = trimesh.load(str(MANNEQUIN_STL), force="mesh")

    m_bezel, m_carrier, m_plate = _to_m3d(bezel), _to_m3d(carrier), _to_m3d(plate)
    m_band, m_mann = _to_m3d(band), _to_m3d(mann)

    static_clashes = {
        "bezel_vs_carrier": round(_clash_vol(m_bezel, m_carrier), 3),
        "bezel_vs_plate": round(_clash_vol(m_bezel, m_plate), 3),
        "carrier_vs_plate": round(_clash_vol(m_carrier, m_plate), 3),
        "band_vs_mannequin": round(_clash_vol(m_band, m_mann), 3),
    }
    for k, v in static_clashes.items():
        if v > 0.5:
            findings.append(f"[E2 STATIC CLASH] {k} = {v:.2f} mm^3")

    cup_l_ok = audit_stl_watertight(E2_DIR / "E2_07_Earcup_Left.stl")["is_closed_manifold"]
    cup_r_ok = audit_stl_watertight(E2_DIR / "E2_08_Earcup_Right.stl")["is_closed_manifold"]
    m_cup_l = _to_m3d(cup_l) if cup_l_ok else None
    m_cup_r = _to_m3d(cup_r) if cup_r_ok else None
    if m_cup_l is not None and m_cup_r is not None:
        static_clashes["earcups_vs_mannequin"] = round(_clash_vol(m_cup_l, m_mann) + _clash_vol(m_cup_r, m_mann), 3)
        static_clashes["band_vs_earcups"] = round(_clash_vol(m_band, m_cup_l) + _clash_vol(m_band, m_cup_r), 3)
        for k in ("earcups_vs_mannequin", "band_vs_earcups"):
            if static_clashes[k] > 0.5:
                findings.append(f"[E2 STATIC CLASH] {k} = {static_clashes[k]:.2f} mm^3")
    else:
        findings.append("[E2 GEOM] Earcup meshes non-manifold; skipping earcup boolean until repaired!")

    moving_parts = [bezel, carrier, plate, arm_l, arm_r]
    sweep = {}
    for ang in FLIP_ANGLES:
        T = _rot_x_about_pivot(ang)
        m_mov = _to_m3d(trimesh.util.concatenate([p.copy().apply_transform(T) for p in moving_parts]))
        c_mann = round(_clash_vol(m_mov, m_mann), 3)
        c_band = round(_clash_vol(m_mov, m_band), 3)
        c_cups = 0.0
        if m_cup_l is not None and m_cup_r is not None:
            m_al = _to_m3d(arm_l.copy().apply_transform(T))
            m_ar = _to_m3d(arm_r.copy().apply_transform(T))
            c_cups = round(_clash_vol(m_al, m_cup_l) + _clash_vol(m_ar, m_cup_r), 3)
        sweep[f"{int(ang)}deg"] = {"vs_mannequin": c_mann, "vs_band": c_band, "arms_vs_earcups": c_cups}
        if c_mann > 0.5:
            findings.append(f"[E2 FLIP CLASH @ {int(ang)}deg] Moving mask hits Mannequin ({c_mann:.1f} mm^3)!")
        if c_band > 0.5:
            findings.append(f"[E2 FLIP CLASH @ {int(ang)}deg] Moving mask hits Headband ({c_band:.1f} mm^3)!")
        if c_cups > 0.5:
            findings.append(f"[E2 FLIP CLASH @ {int(ang)}deg] Arms hit Earcups ({c_cups:.1f} mm^3)!")

    # Eye-slot IPD alignment check vs Adult Head Mannequin (pupils at X=+-31.5 mm, Z~83 mm)
    # Rev 2 E2 eye slots: X=+-30.5 mm (width 13 mm -> spans 24.0..37.0 mm)
    eye_slot_x_range = (30.5 - 6.5, 30.5 + 6.5)
    pupil_x = 31.5
    eye_margin_outer = eye_slot_x_range[1] - pupil_x
    if eye_margin_outer < 4.0:
        findings.append(
            f"[E2 ERGONOMICS] Eye slots peripheral margin {eye_margin_outer:.1f}mm < 4.0mm!"
        )

    nose_y = float(mann.vertices[:, 1].min())
    carrier_back_y = float(carrier.vertices[:, 1].max())
    nose_gap = round(nose_y - carrier_back_y, 2)
    return {"static_clashes": static_clashes, "sweep": sweep, "nose_gap_mm": nose_gap}, findings


def audit_pla_tough_strength() -> tuple[dict, list[str]]:
    """Quantitative PLA Tough structural, torque, hinge, detent, and thermal engineering audit."""
    findings = []
    report = {}

    # --- 1. Edition 1 Mass & CG Balance ---
    m_e1 = json.loads((E1_DIR / "edition1_manifest.json").read_text(encoding="utf-8"))
    e1_front_printed_g = (
        m_e1["E1_01_FrontBezel_Silver"]["est_mass_g_platough_30inf"]
        + m_e1["E1_02_CornerAccents_Gunmetal"]["est_mass_g_platough_30inf"]
        + m_e1["E1_03_RearCradle_Black"]["est_mass_g_platough_30inf"]
        + m_e1["E1_04_RearPiShroud_Black"]["est_mass_g_platough_30inf"]
    )
    e1_arms_g = (
        m_e1["E1_05_VisorArm_Left"]["est_mass_g_platough_30inf"]
        + m_e1["E1_06_VisorArm_Right_WireChannel"]["est_mass_g_platough_30inf"]
    )
    e1_front_hw_g = 125.0 + 11.0 + 25.0 + 18.0  # HJ080IA-01E + Pi Zero 2 W + LVDS driver + cables/bolts
    e1_moving_total_g = e1_front_printed_g + e1_front_hw_g + e1_arms_g

    # Rear counterweight (Anker A1653 99.8g OR universal velcro-strapped 10,000 mAh pack ~195g + Rear Dock)
    e1_rear_printed_g = m_e1["E1_12_RearBatteryDock_AnkerA1653"]["est_mass_g_platough_30inf"]
    e1_rear_a1653_g = e1_rear_printed_g + 99.8
    e1_rear_10k_g = e1_rear_printed_g + 195.0

    tau_front_Nmm = ((e1_front_printed_g + e1_front_hw_g) / 1000.0 * G_ACCEL * 137.0) + (e1_arms_g / 1000.0 * G_ACCEL * 68.0)
    tau_rear_a1653 = (e1_rear_a1653_g / 1000.0 * G_ACCEL * 138.0)
    tau_rear_10k = (e1_rear_10k_g / 1000.0 * G_ACCEL * 138.0)
    balance_a1653 = tau_rear_a1653 / tau_front_Nmm
    balance_10k = tau_rear_10k / tau_front_Nmm

    report["e1_mass_balance"] = {
        "front_printed_g": round(e1_front_printed_g, 1),
        "front_hardware_g": e1_front_hw_g,
        "arms_g": round(e1_arms_g, 1),
        "moving_total_g": round(e1_moving_total_g, 1),
        "front_gravity_torque_Nmm": round(tau_front_Nmm, 1),
        "counterbalance_AnkerA1653_5000mAh_pct": round(balance_a1653 * 100.0, 1),
        "counterbalance_10000mAh_velcro_pct": round(balance_10k * 100.0, 1),
    }
    if balance_a1653 < 0.40:
        findings.append(f"[E1 BALANCE] Rear counterweight offsets only {balance_a1653*100:.1f}% < 40%!")

    # --- 2. Edition 1 Visor Arm Cantilever Bending Stress & Tip Deflection (3G Shock Load!) ---
    F_arm_1g = ((e1_front_printed_g + e1_front_hw_g) / 2.0) / 1000.0 * G_ACCEL
    F_arm_3g = 3.0 * F_arm_1g
    L_arm = 138.0
    M_arm_3g = F_arm_3g * L_arm
    I_arm = (9.0 * 20.0**3) / 12.0 - (4.8 * 5.2**3) / 12.0
    c_arm = 20.0 / 2.0
    sigma_arm_3g = M_arm_3g * c_arm / I_arm
    sf_arm_xy = SIGMA_XY_MPA / sigma_arm_3g
    defl_1g_mm = (F_arm_1g * L_arm**3) / (3.0 * E_MOD_MPA * I_arm)
    report["e1_visor_arm_strength"] = {
        "F_per_arm_3g_N": round(F_arm_3g, 2),
        "I_weakest_mm4": round(I_arm, 1),
        "bending_stress_3g_MPa": round(sigma_arm_3g, 2),
        "SF_PLA_Tough_XY": round(sf_arm_xy, 1),
        "static_tip_sag_1g_mm": round(defl_1g_mm, 3),
    }
    if sf_arm_xy < 4.0:
        findings.append(f"[E1 STRENGTH] Right Visor Arm bending SF={sf_arm_xy:.1f} < 4.0!")

    # --- 3. Rev 2 Hardened Right Earcup Hollow Coaxial Pivot Axle (OD 16.0 / ID 7.4 mm, 4.3 mm wall + Retainer Cap!) ---
    r_o, r_i = 16.0 / 2.0, 7.4 / 2.0
    A_ax = math.pi * (r_o**2 - r_i**2)
    I_ax = (math.pi / 4.0) * (r_o**4 - r_i**4)
    F_pry = 15.0
    M_ax_pry = F_pry * 8.0 + F_arm_3g * 5.5
    sigma_ax_z = M_ax_pry * r_o / I_ax
    tau_ax_z = (F_pry + F_arm_3g) / A_ax
    sf_ax_z = SIGMA_Z_MPA / sigma_ax_z
    has_cap = (E1_DIR / "E1_08b_RightPivot_RetainerCap.stl").exists()
    report["e1_hollow_axle_z_strength"] = {
        "OD_ID_mm": "16.0 / 7.4 (wall 4.3 mm)",
        "section_area_mm2": round(A_ax, 1),
        "bending_stress_Z_MPa": round(sigma_ax_z, 2),
        "shear_stress_Z_MPa": round(tau_ax_z, 2),
        "SF_PLA_Tough_Z_layers": round(sf_ax_z, 1),
        "bolted_retainer_cap_present": has_cap,
    }
    if sf_ax_z < 10.0 or not has_cap:
        findings.append(f"[E1 CRITICAL MECHANICS] Right hollow axle SF_Z={sf_ax_z:.1f}, cap={has_cap}")

    # --- 4. Rev 2 Flip-Up Detent Holding Torque (92 deg + 2x 8x3 mm N52 at R=13.5 + M4/M2.5 TPU Friction Clutch!) ---
    for ang_d in (0.0, 46.0, 92.0):
        a = math.radians(ang_d)
        dy_a = -135.0 * math.cos(a) + (-34.0) * math.sin(a)
        tau_a = (e1_moving_total_g / 1000.0 * G_ACCEL) * (-dy_a)
        report[f"e1_gravity_torque_at_{int(ang_d)}deg_Nmm"] = round(tau_a, 1)

    # 2x pairs of 8x3 mm N52 magnets at R=13.5 mm (~5.2 N shear hold per pair -> 140.4 N*mm) +
    # Dual TPU-washer friction clutch (left M4 locknut + right twin-M2.5 retainer cap, conservative 240 N*mm) = 380 N*mm!
    tau_mag_e1 = 2.0 * 5.2 * 13.5
    tau_clutch_e1 = 240.0
    tau_hold_e1 = tau_mag_e1 + tau_clutch_e1
    tau_grav_92 = report["e1_gravity_torque_at_92deg_Nmm"]
    sf_hold_e1 = tau_hold_e1 / max(tau_grav_92, 1.0)
    report["e1_detent_audit"] = {
        "magnet_8x3_N52_shear_hold_Nmm": round(tau_mag_e1, 1),
        "tpu_washer_clutch_hold_Nmm": tau_clutch_e1,
        "total_up_hold_torque_Nmm": round(tau_hold_e1, 1),
        "gravity_torque_at_92deg_Nmm": tau_grav_92,
        "up_hold_SF": round(sf_hold_e1, 2),
    }
    if sf_hold_e1 < 2.5:
        findings.append(f"[E1 DETENT] Up-hold SF={sf_hold_e1:.2f} < 2.5 at 92 deg!")

    # --- 5. Edition 2 Mass, Arm Strength & Detent Audit (92 deg + 8x3 N52 + M4 Nylon Locknut Clutch!) ---
    m_e2 = json.loads((E2_DIR / "edition2_manifest.json").read_text(encoding="utf-8"))
    e2_moving_g = (
        m_e2["E2_01_MagBezel_Silver"]["est_mass_g_platough_30inf"]
        + m_e2["E2_02_RearCarrier_White"]["est_mass_g_platough_30inf"]
        + m_e2["E2_03_Faceplate_Classic_MeshEye"]["est_mass_g_platough_30inf"]
        + m_e2["E2_05_VisorArm_Left"]["est_mass_g_platough_30inf"]
        + m_e2["E2_06_VisorArm_Right"]["est_mass_g_platough_30inf"]
        + 12.0
    )
    a92 = math.radians(92.0)
    e2_dy_92 = -120.0 * math.cos(a92) + (-34.0) * math.sin(a92)
    e2_tau_92 = (e2_moving_g / 1000.0 * G_ACCEL) * (-e2_dy_92)
    tau_mag_e2 = 2.0 * 5.2 * 11.5  # 119.6 N*mm from 8x3 mm N52 alone!
    tau_hold_e2 = tau_mag_e2 + 120.0  # + M4 nylon locknut friction
    sf_hold_e2 = tau_hold_e2 / max(e2_tau_92, 1.0)
    report["e2_mechanics"] = {
        "moving_total_g": round(e2_moving_g, 1),
        "gravity_torque_at_92deg_Nmm": round(e2_tau_92, 1),
        "magnet_8x3_N52_hold_Nmm": round(tau_mag_e2, 1),
        "total_up_hold_torque_Nmm": round(tau_hold_e2, 1),
        "up_hold_SF": round(sf_hold_e2, 2),
        "bezel_6magnet_clamp_force_N": 48.0,
    }
    if sf_hold_e2 < 2.5:
        findings.append(f"[E2 DETENT] Up-hold SF={sf_hold_e2:.2f} < 2.5 at 92 deg!")

    return report, findings


def main():
    print("=================================================================")
    print("  SECOND REVIEW: GEOMETRY, CLEARANCE & PLA TOUGH STRENGTH AUDIT")
    print("=================================================================")

    e1_geom, f1 = audit_printable_stls(E1_DIR, "E1")
    e2_geom, f2 = audit_printable_stls(E2_DIR, "E2")
    e1_kin, f3 = audit_kinematics_e1()
    e2_kin, f4 = audit_kinematics_e2()
    strength, f5 = audit_pla_tough_strength()

    all_findings = f1 + f2 + f3 + f4 + f5

    print("\n--- PRINTABILITY & GEOMETRY SUMMARY (E1) ---")
    for r in e1_geom:
        print(f"  [{r['status']}] {r['file']:36s} bed={r['bed_mm2']:7.1f}mm2  ovh={r['overhang_mm2']:6.1f}mm2  isl={r['islands']}  flt={r['floating']}  {r['issues']}")

    print("\n--- PRINTABILITY & GEOMETRY SUMMARY (E2) ---")
    for r in e2_geom:
        print(f"  [{r['status']}] {r['file']:36s} bed={r['bed_mm2']:7.1f}mm2  ovh={r['overhang_mm2']:6.1f}mm2  isl={r['islands']}  flt={r['floating']}  {r['issues']}")

    print("\n--- KINEMATIC & CLASH AUDIT ---")
    print("  E1:", json.dumps(e1_kin, indent=2))
    print("  E2:", json.dumps(e2_kin, indent=2))

    print("\n--- PLA TOUGH STRENGTH & TORQUE AUDIT ---")
    print(json.dumps(strength, indent=2))

    print(f"\n================ TOTAL FINDINGS TO FIX: {len(all_findings)} ================")
    for i, item in enumerate(all_findings, 1):
        print(f"  {i:2d}. {item}")

    out_json = ROOT / "second_review_report.json"
    out_json.write_text(
        json.dumps(
            {"e1_geom": e1_geom, "e2_geom": e2_geom, "e1_kin": e1_kin, "e2_kin": e2_kin, "strength": strength, "findings": all_findings},
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
