#!/usr/bin/env python3
"""
Cosplay & MakerWorld Mechanical LEGO Primitives SDK (`mech_lego.py`)
===================================================================
Sprint 02 (`sprint_02_kinematic_stress`) — six parameterised, zero-support, watertight,
kinematically-verified mechanical primitives + a 15-minute P2S tolerance calibration coupon.

Every builder returns a `MechPrimitive` carrying:
  - `model`        : `KinematicModel` (assembly-frame sub-bodies, `pose(t)`, checked pairs, flexures)
  - `print_parts`  : printable bodies already in PRINT orientation (+Z = build up, grounded Z=0)
  - `stress`       : list of `(member_manifold_in_print_orientation, StressCase)`
  - `static_compliant` : compliant features checked analytically (e.g. wig comb teeth)

Design rules baked into every primitive (`@CosplayDad3D` Golden CAD laws):
  * Clearance cavities are generated as EXACT normal offsets (`CrossSection.offset(+c, Round)`) of the
    moving feature's profile, so the BVH-measured running clearance equals the design value `c`.
  * Every downward-facing printed surface is >= 45 deg (teardrop pins / roofs, 45 deg lug & bump flanks,
    45 deg countersinks) or a short bridge; every body touches Z=0 -> zero floating regions.
  * Compliant flexures are sized so peak PLA bending strain stays < 2.0 %.

Primitives:
  1. `pip_barrel_hinge`          — print-in-place 5-knuckle barrel hinge with 45 deg teardrop pin / bore roof
  2. `cam_lock_staff_coupler`    — quarter-turn twist-lock staff coupler (1" dowel) with flex-finger detent
  3. `hidden_armor_clasp`        — low-profile 1" webbing dovetail slide clasp with in-plane flex latch
  4. `bayonet_led_pod_lock`      — 3-lug quarter-turn LED / battery bay lock with retention nub
  5. `compliant_detent_clicker`  — notched rotor + PLA flex-beam tactile clicker (2 clicks / sweep)
  6. `wig_safe_hair_clip_mount`  — curved wig saddle with comb teeth, pin windows + dovetail accessory shoe
  +  `build_tolerance_calibration_coupon(out_stl)` — 0.15..0.40 mm PIP peg coupon + COSPLAY / DAD 3D shield
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

try:  # package-relative when imported as labs.active.sprint_02_kinematic_stress
    from . import kinematic_stress_lab as ksl  # type: ignore
except Exception:  # pragma: no cover - direct script import
    import kinematic_stress_lab as ksl  # type: ignore

SEG = 96
SQ2 = math.sqrt(2.0)
DEFAULT_CLEARANCE_MM = 0.30


# ==============================================================================================
# 0. Geometry helpers
# ==============================================================================================
def ccw(pts: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    p = [(float(x), float(y)) for x, y in pts]
    a = 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
    return p if a > 0 else p[::-1]


def cs_poly(pts: Sequence[Tuple[float, float]]) -> mf.CrossSection:
    return mf.CrossSection([ccw(pts)])


def box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> mf.Manifold:
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl_z(r: float, z0: float, z1: float, segs: int = SEG) -> mf.Manifold:
    return mf.Manifold.cylinder(z1 - z0, r, r, segs).translate([0.0, 0.0, z0])


def revolve_rz(pts: Sequence[Tuple[float, float]], segs: int = SEG, degrees: float = 360.0,
               start_deg: float = 0.0) -> mf.Manifold:
    m = mf.Manifold.revolve(cs_poly(pts), segs, float(degrees))
    return m.rotate([0.0, 0.0, start_deg]) if abs(start_deg) > 1e-9 else m


def revolve_cs(cs: mf.CrossSection, segs: int = SEG, degrees: float = 360.0, start_deg: float = 0.0) -> mf.Manifold:
    m = mf.Manifold.revolve(cs, segs, float(degrees))
    return m.rotate([0.0, 0.0, start_deg]) if abs(start_deg) > 1e-9 else m


def annular_sector(r0: float, r1: float, z0: float, z1: float, a_center: float, a_width: float,
                   segs: int = SEG) -> mf.Manifold:
    return revolve_rz([(r0, z0), (r1, z0), (r1, z1), (r0, z1)], segs, a_width, a_center - 0.5 * a_width)


def xz_prism(cs: mf.CrossSection, y0: float, y1: float) -> mf.Manifold:
    """Extrude a CrossSection drawn in (x, z) along +Y from y0 to y1."""
    return mf.Manifold.extrude(cs, y1 - y0).rotate([90.0, 0.0, 0.0]).translate([0.0, y1, 0.0])


def rz_tangential_prism(cs_rz: mf.CrossSection, width: float, angle_deg: float) -> mf.Manifold:
    """Extrude an (r, z) profile tangentially (+-width/2) and rotate it to polar angle `angle_deg`."""
    m = mf.Manifold.extrude(cs_rz, width).translate([0.0, 0.0, -0.5 * width]).rotate([90.0, 0.0, 0.0])
    return m.rotate([0.0, 0.0, angle_deg])


def union_all(parts: Sequence[mf.Manifold]) -> mf.Manifold:
    ps = [p for p in parts if p is not None and not p.is_empty()]
    if not ps:
        return mf.Manifold()
    return ps[0] if len(ps) == 1 else mf.Manifold.batch_boolean(ps, mf.OpType.Add)


def cut_all(base: mf.Manifold, cutters: Sequence[mf.Manifold]) -> mf.Manifold:
    cs = [c for c in cutters if c is not None and not c.is_empty()]
    return base if not cs else base - union_all(cs)


def ground(m: mf.Manifold) -> mf.Manifold:
    return m.translate([0.0, 0.0, -float(m.bounding_box()[2])])


def flip_x180(m: mf.Manifold) -> mf.Manifold:
    """Flip a part upside-down (rotate 180 deg about X) and re-ground at Z=0."""
    return ground(m.rotate([180.0, 0.0, 0.0]))


def layout_plate(parts: Sequence[mf.Manifold], gap: float = 8.0) -> List[mf.Manifold]:
    """Place print-oriented parts left-to-right along X (grounded, Y-centred) for one build plate."""
    out: List[mf.Manifold] = []
    x_cur = 0.0
    for p in parts:
        bb = p.bounding_box()
        dx = x_cur - float(bb[0])
        dy = -0.5 * (float(bb[1]) + float(bb[4]))
        q = p.translate([dx, dy, -float(bb[2])])
        out.append(q)
        x_cur += float(bb[3] - bb[0]) + gap
    # centre whole layout on origin
    allb = union_all(out).bounding_box()
    cx = 0.5 * (allb[0] + allb[3])
    return [q.translate([-cx, 0.0, 0.0]) for q in out]


# ==============================================================================================
# 1. Primitive container
# ==============================================================================================
@dataclass
class StaticCompliant:
    name: str
    length_mm: float
    thickness_mm: float
    deflection_mm: float

    def report(self) -> Dict[str, Any]:
        eps = ksl.flex_strain(self.length_mm, self.thickness_mm, self.deflection_mm)
        return {"name": self.name, "length_mm": self.length_mm, "thickness_mm": self.thickness_mm,
                "max_deflection_mm": self.deflection_mm, "peak_strain_pct": round(100 * eps, 3),
                "strain_pass": bool(eps < ksl.PLA_SAFE_STRAIN)}


@dataclass
class MechPrimitive:
    name: str
    model: ksl.KinematicModel
    print_parts: List[mf.Manifold]
    stress: List[Tuple[mf.Manifold, ksl.StressCase]] = field(default_factory=list)
    static_compliant: List[StaticCompliant] = field(default_factory=list)
    params: Dict[str, Any] = field(default_factory=dict)
    is_pip: bool = False

    @property
    def expected_bodies(self) -> int:
        return len(self.print_parts)

    def plate(self) -> mf.Manifold:
        if self.is_pip:
            return union_all(self.print_parts)
        return union_all(layout_plate(self.print_parts))

    def export_print_stl(self, out_stl: Path) -> Path:
        from cosplaydad.cad.stl_io import export_watertight_stl

        return export_watertight_stl(self.plate(), Path(out_stl), keep_largest_island=False, ground_z=True,
                                     center_xy=True)


# ==============================================================================================
# 2. PIP BARREL HINGE (horizontal axis, 45 deg teardrop pin + teardrop bore roof)
# ==============================================================================================
@dataclass
class HingeParams:
    width: float = 40.0
    leaf_len: float = 24.0
    leaf_t: float = 2.6
    knuckle_r: float = 4.8
    foot: float = 0.5
    pin_r: float = 2.2
    pin_tip: float = 0.35
    clearance: float = DEFAULT_CLEARANCE_MM
    roof_r: float = 3.5
    n_knuckles: int = 5
    rom_deg: float = 180.0


def pip_barrel_hinge(p: Optional[HingeParams] = None) -> MechPrimitive:
    """Print-in-place barrel hinge lying flat; knuckles alternate A/B; pin is part of leaf A."""
    p = p or HingeParams()
    c = p.clearance
    R = p.knuckle_r
    h_ax = R - p.foot
    r_t = p.pin_r + p.pin_tip
    r_b = r_t + c
    n = int(p.n_knuckles)
    seg = (p.width - (n - 1) * c) / n
    ys = [-0.5 * p.width + i * (seg + c) for i in range(n)]
    x_clear = math.sqrt((R + c) ** 2 - (h_ax - p.leaf_t) ** 2)
    a = p.pin_r / SQ2
    pin_cs = (mf.CrossSection.circle(p.pin_r, SEG)
              + cs_poly([(0.0, 0.0), (-a, -a), (0.0, -p.pin_r * SQ2), (a, -a)])) ^ mf.CrossSection.circle(r_t, SEG)
    ab = r_b / SQ2
    bore_cs = (mf.CrossSection.circle(r_b, SEG)
               + cs_poly([(0.0, 0.0), (ab, ab), (0.0, r_b * SQ2), (-ab, ab)])) ^ mf.CrossSection.circle(p.roof_r, SEG)
    knuckle_cs = mf.CrossSection.circle(R, SEG) ^ mf.CrossSection.square([4 * R, 4 * R]).translate([-2 * R, -h_ax])

    def zx(m: mf.Manifold) -> mf.Manifold:
        return m.translate([0.0, 0.0, h_ax])

    A_parts = [zx(xz_prism(pin_cs, -0.5 * p.width, 0.5 * p.width))]
    B_parts = []
    for i in range(n):
        k = zx(xz_prism(knuckle_cs, ys[i], ys[i] + seg))
        (A_parts if i % 2 == 0 else B_parts).append(k)
    leafA = box(-p.leaf_len, 0.0, -0.5 * p.width, 0.5 * p.width, 0.0, p.leaf_t)
    leafA = cut_all(leafA, [box(-x_clear, 1.0, ys[j] - c, ys[j] + seg + c, -1.0, p.leaf_t + 1.0)
                            for j in range(1, n, 2)])
    leafB = box(0.0, p.leaf_len, -0.5 * p.width, 0.5 * p.width, 0.0, p.leaf_t)
    leafB = cut_all(leafB, [box(-1.0, x_clear, (ys[i] - c) if i > 0 else -p.width, (ys[i] + seg + c) if i < n - 1 else p.width,
                                -1.0, p.leaf_t + 1.0) for i in range(0, n, 2)])
    A = union_all(A_parts + [leafA])
    B = union_all(B_parts + [leafB]) - zx(xz_prism(bore_cs, -0.5 * p.width - 1.0, 0.5 * p.width + 1.0))

    def pose(t: float) -> Dict[str, np.ndarray]:
        return {"leaf_A": ksl.mat_identity(),
                "leaf_B": ksl.mat_rot((0.0, -1.0, 0.0), p.rom_deg * t, (0.0, 0.0, h_ax))}

    model = ksl.KinematicModel(name="pip_barrel_hinge", bodies={"leaf_A": A, "leaf_B": B}, pose_fn=pose,
                               pairs=[("leaf_A", "leaf_B")], design_clearance_mm=c,
                               notes="0..180 deg fold of leaf B over leaf A about the teardrop pin axis")
    case = ksl.StressCase(name="hinge_leaf_B_tip_load", axis=(1.0, 0.0, 0.0), root="min", tip_load_n=15.0,
                          clamp_mm=R, tip_exclude_mm=2.0)
    return MechPrimitive(name="pip_barrel_hinge", model=model, print_parts=[A, B], stress=[(B, case)],
                         params=asdict(p) | {"x_clear": round(x_clear, 4), "knuckle_len": round(seg, 3)}, is_pip=True)


# ==============================================================================================
# 3/4. QUARTER-TURN TWIST-LOCK ENGINE (staff coupler + LED pod bayonet share this kernel)
# ==============================================================================================
@dataclass
class TwistLockParams:
    name: str = "cam_lock_staff_coupler"
    r_t: float = 13.0            # tenon outer radius
    wall_t: float = 3.2          # tenon wall
    clearance: float = DEFAULT_CLEARANCE_MM
    lug_h: float = 2.2           # radial lug height
    lug_w: float = 6.0           # tangential lug width
    lug_flat: float = 1.6        # vertical flat of lug tip
    n_lugs: int = 2
    rot_deg: float = 90.0
    R_f: float = 19.0            # female / collar outer radius
    depth: float = 22.0          # socket depth
    lug_off: float = 5.8         # lug bottom above tenon bottom
    tb_gap: float = 0.8          # tenon bottom above socket floor
    finger_w: float = 6.0
    finger_t: float = 2.0
    finger_L: float = 14.0
    slit: float = 0.8
    bump_h: float = 0.7
    bump_r: float = 2.0
    bump_zoff: float = 2.6
    female_mode: str = "dowel"   # "dowel" | "bay"
    male_mode: str = "dowel"     # "dowel" | "cap"
    dowel_r: float = 12.85       # 1" (25.4 mm) staff dowel + 0.15 mm
    dowel_depth: float = 25.0
    base_t: float = 2.4
    cap_t: float = 3.0
    load_n: float = 15.0
    lever_mm: float = 450.0


def _twist_lock(p: TwistLockParams) -> MechPrimitive:
    c = p.clearance
    r_t, r_ti = p.r_t, p.r_t - p.wall_t
    r_fb = r_t + c
    # ---- female (assembly frame: socket opens +Z) ----
    if p.female_mode == "dowel":
        z_floor = p.dowel_depth + (p.dowel_r - 4.0) + 3.0
    else:
        z_floor = p.base_t
    H_f = z_floor + p.depth
    fem = cyl_z(p.R_f, 0.0, H_f)
    cuts = [cyl_z(r_fb, z_floor, H_f + 1.0, SEG * 2)]
    if p.female_mode == "dowel":
        cuts.append(cyl_z(p.dowel_r, -1.0, p.dowel_depth + 0.01))
        cuts.append(mf.Manifold.cylinder(p.dowel_r - 4.0, p.dowel_r, 4.0, SEG).translate([0, 0, p.dowel_depth]))
    # ---- male geometry (assembly frame, SEATED) ----
    tb = z_floor + p.tb_gap
    z_s = H_f + c
    z_lb = tb + p.lug_off
    lug_prof = [(r_t - 0.8, z_lb), (r_t + p.lug_h, z_lb), (r_t + p.lug_h, z_lb + p.lug_flat),
                (r_t - 0.8, z_lb + p.lug_flat + p.lug_h + 0.8)]
    lug_cs = cs_poly(lug_prof)
    chan_cs = lug_cs.offset(c, mf.JoinType.Round, 2.0, 48)
    # R1: lugs are true angular SECTORS (radial side faces) so the revolved channel envelope is exact
    a_l = math.degrees(0.5 * p.lug_w / r_t)
    alpha_e = a_l + math.degrees(math.asin(min(1.0, c / r_fb))) + 0.1
    arc = np.radians(np.linspace(-a_l, a_l, 24))
    r_in_e, r_out_e = r_t - 0.8, r_t + p.lug_h
    entry_cs = cs_poly([(r_out_e * math.cos(a), r_out_e * math.sin(a)) for a in arc]
                       + [(r_in_e * math.cos(a), r_in_e * math.sin(a)) for a in arc[::-1]]).offset(c, mf.JoinType.Round, 2.0, 48)
    thetas = [k * 360.0 / p.n_lugs for k in range(p.n_lugs)]
    lugs = []
    for th in thetas:
        lugs.append(revolve_cs(lug_cs, SEG * 2, 2 * a_l, th - a_l))
        cuts.append(revolve_cs(chan_cs, SEG * 2, p.rot_deg + 2 * alpha_e, th - alpha_e))
        cuts.append(mf.Manifold.extrude(entry_cs, (H_f + 1.0) - (z_lb - c)).translate([0, 0, z_lb - c]).rotate([0, 0, th]))
    # detent finger + bump (between lugs)
    th_f = thetas[0] + 180.0 / p.n_lugs
    z_bc = tb + p.bump_zoff
    bh = p.bump_h + 0.5
    bump0 = mf.Manifold.cylinder(bh, p.bump_r + 0.5, p.bump_r - p.bump_h, 64).rotate([0, 90, 0]).translate([r_t - 0.5, 0, z_bc])
    bump = bump0.rotate([0, 0, th_f])
    pocket0 = bump0.translate([c * SQ2, 0, 0])
    groove = mf.Manifold.batch_hull([pocket0, pocket0.translate([0, 0, (H_f + 3.0) - z_bc])]).rotate([0, 0, th_f])
    lock_pocket = pocket0.rotate([0, 0, th_f + p.rot_deg])
    cuts += [groove, lock_pocket]
    female = cut_all(fem, cuts)

    # male rigid
    tenon = revolve_rz([(r_ti, tb), (r_t, tb), (r_t, z_s + 0.01), (r_ti, z_s + 0.01)], SEG * 2)
    a_fw = math.degrees(p.finger_w / r_t)
    a_cut = math.degrees((p.finger_w + 2 * p.slit) / r_t)
    tenon = tenon - annular_sector(r_ti - 0.5, r_t + 0.5, tb - 1.0, tb + p.finger_L, th_f, a_cut, SEG * 2)
    if p.male_mode == "dowel":
        H_c = 3.0 + (p.dowel_r - 4.0) + p.dowel_depth
        collar = cyl_z(p.R_f, z_s, z_s + H_c)
        collar = cut_all(collar, [
            cyl_z(p.dowel_r, z_s + H_c - p.dowel_depth, z_s + H_c + 1.0),
            mf.Manifold.cylinder(p.dowel_r - 4.0, 4.0, p.dowel_r, SEG).translate([0, 0, z_s + 3.0]),
        ])
    else:
        H_c = p.cap_t
        collar = cyl_z(p.R_f, z_s, z_s + H_c) - cyl_z(r_ti, z_s - 1.0, z_s + H_c + 1.0)
    male_rigid = union_all([tenon, collar] + lugs)
    finger = union_all([annular_sector(r_t - p.finger_t, r_t, tb, tb + p.finger_L, th_f, a_fw, SEG * 2), bump])
    male_print_assembly = union_all([male_rigid, finger])

    ins = (H_f - z_lb) + 1.0

    def pose(t: float) -> Dict[str, np.ndarray]:
        if t <= 0.5:
            T = ksl.mat_translate(0.0, 0.0, ins * (1.0 - t / 0.5))
        else:
            T = ksl.mat_rot((0, 0, 1), p.rot_deg * (t - 0.5) / 0.5)
        return {"female": ksl.mat_identity(), "male_rigid": T}

    r_mid = r_t - 0.5 * p.finger_t
    thr = math.radians(th_f)
    flex = ksl.FlexSpec(name="finger", parent="male_rigid", against="female",
                        pivot_local=(r_mid * math.cos(thr), r_mid * math.sin(thr), tb + p.finger_L),
                        axis_local=(-math.sin(thr), math.cos(thr), 0.0), length_mm=p.finger_L - p.bump_zoff,
                        thickness_mm=p.finger_t, target_clearance_mm=c, max_deflection_mm=2.0,
                        label=f"{p.name} detent finger")
    model = ksl.KinematicModel(name=p.name, bodies={"female": female, "male_rigid": male_rigid, "finger": finger},
                               pose_fn=pose, pairs=[("male_rigid", "female"), ("finger", "female")], flex=[flex],
                               design_clearance_mm=c,
                               notes="t 0..0.5 axial insertion, t 0.5..1 quarter-turn lock with detent click")
    male_print = flip_x180(male_print_assembly)
    case = ksl.StressCase(name=f"{p.name}_tenon_bending", axis=(0, 0, 1), root="min", tip_load_n=p.load_n,
                          lever_mm=p.lever_mm, tip_exclude_mm=p.lug_off + 1.0)
    params = asdict(p) | {"H_female": round(H_f, 3), "alpha_end_deg": round(alpha_e, 3), "insert_travel": round(ins, 3)}
    return MechPrimitive(name=p.name, model=model, print_parts=[female, male_print], stress=[(male_print, case)],
                         params=params)


def cam_lock_staff_coupler(p: Optional[TwistLockParams] = None) -> MechPrimitive:
    """Quarter-turn twist-lock staff coupler for 1" (25.4 mm) dowel staffs with positive detent click."""
    return _twist_lock(p or TwistLockParams())


def bayonet_led_pod_params() -> TwistLockParams:
    return TwistLockParams(name="bayonet_led_pod_lock", r_t=16.0, wall_t=2.4, lug_h=2.0, lug_w=5.0, lug_flat=1.4,
                           n_lugs=3, rot_deg=90.0, R_f=21.2, depth=16.0, lug_off=5.8, tb_gap=0.8, finger_w=5.0,
                           finger_t=1.6, finger_L=13.0, slit=0.8, bump_h=0.6, bump_r=1.8, bump_zoff=2.4,
                           female_mode="bay", male_mode="cap", base_t=2.4, cap_t=3.0, load_n=15.0, lever_mm=40.0)


def bayonet_led_pod_lock(p: Optional[TwistLockParams] = None) -> MechPrimitive:
    """3-lug quarter-turn LED puck / battery bay cap with a flex retention nub."""
    return _twist_lock(p or bayonet_led_pod_params())


# ==============================================================================================
# 5. HIDDEN ARMOR CLASP (1" webbing dovetail slide + in-plane flex latch)
# ==============================================================================================
@dataclass
class ClaspParams:
    clearance: float = DEFAULT_CLEARANCE_MM
    T_f: float = 5.0
    T_m: float = 4.0             # R2: 3.0 -> 4.0 mm (webbing-slot pry neck SF 1.28 -> >2.5)
    half_w: float = 20.0         # R2: 18 -> 20 mm (wider side rails beside the 1" webbing slot)
    webbing_w: float = 26.5      # 1" webbing + slack
    webbing_slot: float = 3.6
    dt_top_hw: float = 6.0
    dt_bot_hw: float = 9.0
    dt_floor: float = 2.0
    dt_y_end: float = -12.0
    finger_t: float = 1.6
    finger_root_y: float = -8.0
    finger_free_y: float = 10.0
    slit: float = 0.8
    bump_h: float = 0.9
    tooth_w: float = 2.6
    slide: float = 22.0
    pry_load_n: float = 15.0


def hidden_armor_clasp(p: Optional[ClaspParams] = None) -> MechPrimitive:
    p = p or ClaspParams()
    c = p.clearance
    hw = p.half_w
    # ---- female plate ----
    fem = box(-24.0, 24.0, -hw, hw, 0.0, p.T_f)
    slot_cs = cs_poly([(-p.dt_bot_hw, p.dt_floor), (p.dt_bot_hw, p.dt_floor), (p.dt_top_hw, p.T_f),
                       (p.dt_top_hw, p.T_f + 3.0), (-p.dt_top_hw, p.T_f + 3.0), (-p.dt_top_hw, p.T_f)])
    tr_x0 = 11.7
    tr_x1 = tr_x0 + p.tooth_w + 2 * c
    fx0, fx1 = tr_x1, tr_x1 + p.finger_t
    tooth_y0 = 0.5
    cuts = [
        box(-24.0 + 2.4, -24.0 + 2.4 + p.webbing_slot, -0.5 * p.webbing_w, 0.5 * p.webbing_w, -1.0, p.T_f + 1.0),
        xz_prism(slot_cs, p.dt_y_end, hw + 1.0),
        box(tr_x0, tr_x1, tooth_y0 - c, hw + 1.0, -1.0, p.T_f + 1.0),
        box(fx0 - p.slit, fx1 + p.slit, p.finger_root_y, p.finger_free_y + p.slit, -1.0, p.T_f + 1.0),
    ]
    female_rigid = cut_all(fem, cuts)
    by0, by1 = p.finger_free_y - 4.5, p.finger_free_y
    ramp = p.bump_h + 0.4
    bump_cs = cs_poly([(fx0 + 0.4, by0), (fx0 + 0.4, by1), (fx0 - p.bump_h, by1 - ramp), (fx0 - p.bump_h, by0 + ramp)])
    finger = union_all([box(fx0, fx1, p.finger_root_y, p.finger_free_y, 0.0, p.T_f),
                        mf.Manifold.extrude(bump_cs, p.T_f)])
    # ---- male plate (assembly: above female, flipped) ----
    zb = p.T_f + c
    male_plate = box(-12.0, 30.0, -hw, hw, zb, zb + p.T_m)
    male_plate = cut_all(male_plate, [
        box(30.0 - 2.4 - p.webbing_slot, 30.0 - 2.4, -0.5 * p.webbing_w, 0.5 * p.webbing_w, zb - 1, zb + p.T_m + 1),
        box(13.5, 18.5, 6.0, 12.0, zb - 1, zb + p.T_m + 1),  # quick-release pick window over latch
    ])
    tenon_cs = slot_cs.offset(-c, mf.JoinType.Round, 2.0, 48) ^ cs_poly([(-20, 0), (20, 0), (20, zb + 0.01), (-20, zb + 0.01)])
    tenon = xz_prism(tenon_cs, p.dt_y_end + c, 16.0)
    tooth = box(tr_x0 + c, tr_x1 - c, tooth_y0, tooth_y0 + 3.0, 1.0, zb + 0.01)
    male = union_all([male_plate, tenon, tooth])

    def pose(t: float) -> Dict[str, np.ndarray]:
        return {"female_rigid": ksl.mat_identity(), "male": ksl.mat_translate(0.0, p.slide * (1.0 - t), 0.0)}

    flex = ksl.FlexSpec(name="latch_finger", parent="female_rigid", against="male",
                        pivot_local=(0.5 * (fx0 + fx1), p.finger_root_y, 0.0), axis_local=(0.0, 0.0, -1.0),
                        length_mm=0.5 * (by0 + by1) - p.finger_root_y, thickness_mm=p.finger_t,
                        target_clearance_mm=c, max_deflection_mm=2.5, label="clasp in-plane latch finger")
    model = ksl.KinematicModel(name="hidden_armor_clasp",
                               bodies={"female_rigid": female_rigid, "latch_finger": finger, "male": male},
                               pose_fn=pose, pairs=[("male", "female_rigid"), ("male", "latch_finger")], flex=[flex],
                               design_clearance_mm=c, notes="22 mm dovetail slide-in; latch clicks behind tooth")
    female_print = union_all([female_rigid, finger])
    male_print = flip_x180(male)
    case = ksl.StressCase(name="clasp_male_plate_pry", axis=(1, 0, 0), root="max", tip_load_n=p.pry_load_n,
                          tip_exclude_mm=2.0, clamp_mm=2.4)
    return MechPrimitive(name="hidden_armor_clasp", model=model, print_parts=[female_print, male_print],
                         stress=[(male_print, case)], params=asdict(p))


# ==============================================================================================
# 6. COMPLIANT DETENT CLICKER (notched rotor + vertical PLA flex beam)
# ==============================================================================================
@dataclass
class ClickerParams:
    clearance: float = DEFAULT_CLEARANCE_MM
    base_t: float = 3.0
    axle_r: float = 4.0
    rotor_R: float = 15.0
    rotor_H: float = 6.0
    n_notch: int = 12
    notch_h: float = 0.9
    beam_t: float = 1.4
    beam_root_x: float = -17.0
    beam_free_x: float = 3.0
    beam_gap: float = 0.5
    slit: float = 0.8
    clicks: int = 2
    side_load_n: float = 15.0


def compliant_detent_clicker(p: Optional[ClickerParams] = None) -> MechPrimitive:
    p = p or ClickerParams()
    c = p.clearance
    zr0 = p.base_t + c
    h_top = zr0 + p.rotor_H
    base = box(-23.0, 20.0, -19.0, 22.0, 0.0, p.base_t)
    axle = cyl_z(p.axle_r, p.base_t - 0.01, h_top + 1.5) - cyl_z(1.25, h_top + 1.5 - 7.0, h_top + 2.0, 32)
    y_face = p.rotor_R + c + p.beam_gap
    y_back = y_face + p.beam_t
    y_tip = (p.rotor_R - p.notch_h) + c * SQ2
    hb = (y_face + 0.4) - y_tip
    beam_cs = cs_poly([(p.beam_root_x, y_face), (p.beam_free_x, y_face), (p.beam_free_x, y_back), (p.beam_root_x, y_back)])
    nub_cs = cs_poly([(0.0, y_tip), (hb, y_face + 0.4), (-hb, y_face + 0.4)])
    bn_cs = beam_cs + nub_cs
    cut_cs = bn_cs.offset(p.slit, mf.JoinType.Miter, 2.0) ^ cs_poly([(p.beam_root_x, -50), (60, -50), (60, 60), (p.beam_root_x, 60)])
    root_block = box(p.beam_root_x - 4.0, p.beam_root_x, y_face - 0.8, y_back + 0.8, 0.0, h_top)
    base_cut = base - mf.Manifold.extrude(cut_cs, p.base_t + 2.0).translate([0, 0, -1.0])
    base_rigid = union_all([base_cut, axle, root_block])
    beam = mf.Manifold.extrude(bn_cs, h_top)
    rotor = cyl_z(p.rotor_R, zr0, h_top, SEG * 2) - cyl_z(p.axle_r + c, zr0 - 1, h_top + 1, SEG * 2)
    pitch = 360.0 / p.n_notch
    notch_cs = cs_poly([(p.rotor_R - p.notch_h, 0.0), (p.rotor_R + 1.0, p.notch_h + 1.0), (p.rotor_R + 1.0, -(p.notch_h + 1.0))])
    notches = [mf.Manifold.extrude(notch_cs, p.rotor_H + 2.0).translate([0, 0, zr0 - 1.0]).rotate([0, 0, 90.0 + k * pitch])
               for k in range(p.n_notch)]
    grip = [box(-1.2, 1.2, -p.rotor_R + 3.0, p.rotor_R - 3.0, h_top - 0.01, h_top + 2.0)]
    rotor = cut_all(union_all([rotor] + grip) - cyl_z(p.axle_r + c, zr0 - 1, h_top + 3, SEG * 2), notches)
    sweep = p.clicks * pitch

    def pose(t: float) -> Dict[str, np.ndarray]:
        return {"base_rigid": ksl.mat_identity(), "rotor": ksl.mat_rot((0, 0, 1), sweep * t)}

    flex = ksl.FlexSpec(name="flex_beam", parent="base_rigid", against="rotor",
                        pivot_local=(p.beam_root_x, 0.5 * (y_face + y_back), 0.0), axis_local=(0, 0, 1),
                        length_mm=0.0 - p.beam_root_x, thickness_mm=p.beam_t, target_clearance_mm=c,
                        max_deflection_mm=2.5, label="clicker flex beam")
    model = ksl.KinematicModel(name="compliant_detent_clicker",
                               bodies={"base_rigid": base_rigid, "flex_beam": beam, "rotor": rotor}, pose_fn=pose,
                               pairs=[("rotor", "base_rigid"), ("rotor", "flex_beam")], flex=[flex],
                               design_clearance_mm=c, notes=f"{p.clicks} detent clicks ({sweep:.0f} deg) per sweep")
    base_print = union_all([base_rigid, beam])
    rotor_print = ground(rotor)  # printed as assembled: flat face on bed, grip ridge up
    axle_member = union_all([cyl_z(9.0, 0.0, p.base_t), axle])
    case = ksl.StressCase(name="clicker_axle_side_push", axis=(0, 0, 1), root="min", tip_load_n=p.side_load_n,
                          tip_exclude_mm=1.0, clamp_mm=0.0)
    return MechPrimitive(name="compliant_detent_clicker", model=model, print_parts=[base_print, rotor_print],
                         stress=[(axle_member, case)], params=asdict(p))


# ==============================================================================================
# 7. WIG-SAFE HAIR CLIP MOUNT (curved saddle + comb teeth + pin windows + dovetail accessory shoe)
# ==============================================================================================
@dataclass
class WigMountParams:
    clearance: float = DEFAULT_CLEARANCE_MM
    head_r: float = 95.0
    saddle_t: float = 2.4
    arc_len: float = 50.0
    height: float = 30.0
    teeth_n: int = 11
    tooth_w: float = 2.0
    tooth_t: float = 1.6
    tooth_len: float = 18.0
    rail_neck_hw: float = 3.0
    rail_top_hw: float = 5.0
    rail_h: float = 2.6
    rail_z0: float = 3.0
    shoe_hw: float = 9.0
    shoe_depth: float = 7.0
    shoe_z0: float = 8.0
    shoe_cap: float = 3.0
    slide: float = 26.0
    window_hd: float = 3.2
    accessory_load_n: float = 5.0
    accessory_lever_mm: float = 40.0
    tooth_deflection_mm: float = 1.0


def wig_safe_hair_clip_mount(p: Optional[WigMountParams] = None) -> MechPrimitive:
    p = p or WigMountParams()
    c = p.clearance
    Rh, ts = p.head_r, p.saddle_t
    half = 0.5 * p.arc_len / Rh

    def arc_band(r0: float, r1: float, a0: float, a1: float, n: int = 64) -> mf.CrossSection:
        angs = np.linspace(a0, a1, n)
        outer = [(r1 * math.cos(a), r1 * math.sin(a) - Rh) for a in angs]
        inner = [(r0 * math.cos(a), r0 * math.sin(a) - Rh) for a in angs[::-1]]
        return cs_poly(outer + inner)

    saddle = mf.Manifold.extrude(arc_band(Rh, Rh + ts, math.pi / 2 - half, math.pi / 2 + half), p.height)
    teeth = []
    pitch = (p.arc_len - p.tooth_w) / (p.teeth_n - 1)
    for k in range(p.teeth_n):
        s = -0.5 * p.arc_len + 0.5 * p.tooth_w + k * pitch
        a_c = math.pi / 2 - s / Rh
        aw = 0.5 * p.tooth_w / Rh
        teeth.append(mf.Manifold.extrude(arc_band(Rh, Rh + p.tooth_t, a_c - aw, a_c + aw, 8), p.tooth_len + 0.01)
                     .translate([0, 0, p.height - 0.01]))
    rail_cs = cs_poly([(-p.rail_neck_hw, ts - 0.6), (p.rail_neck_hw, ts - 0.6), (p.rail_neck_hw, ts),
                       (p.rail_top_hw, ts + p.rail_h), (-p.rail_top_hw, ts + p.rail_h), (-p.rail_neck_hw, ts)])
    rail = mf.Manifold.extrude(rail_cs, p.height - p.rail_z0).translate([0, 0, p.rail_z0])
    hd = p.window_hd
    diamond = cs_poly([(0, -hd), (hd, 0), (0, hd), (-hd, 0)])
    windows = []
    for x in (-13.0, 13.0):
        for z in (9.0, 21.0):
            windows.append(xz_prism(diamond.translate([x, z]), -6.0, 8.0))
    saddle_body = cut_all(union_all([saddle, rail] + teeth), windows)
    # shoe (assembly seated: slides down -Z onto rail; closed cap on top)
    chan_cs = rail_cs.offset(c, mf.JoinType.Round, 2.0, 48)
    y_back = ts + c
    blk_cs = cs_poly([(-p.shoe_hw, y_back), (p.shoe_hw, y_back), (p.shoe_hw, y_back + p.shoe_depth),
                      (-p.shoe_hw, y_back + p.shoe_depth)])
    z_top = p.height + c
    shoe = mf.Manifold.extrude(blk_cs, z_top + p.shoe_cap - p.shoe_z0).translate([0, 0, p.shoe_z0])
    shoe = shoe - mf.Manifold.extrude(chan_cs, z_top - p.shoe_z0 + 1.0).translate([0, 0, p.shoe_z0 - 1.0])

    def pose(t: float) -> Dict[str, np.ndarray]:
        return {"saddle": ksl.mat_identity(), "shoe": ksl.mat_translate(0.0, 0.0, p.slide * (1.0 - t))}

    model = ksl.KinematicModel(name="wig_safe_hair_clip_mount", bodies={"saddle": saddle_body, "shoe": shoe},
                               pose_fn=pose, pairs=[("shoe", "saddle")], design_clearance_mm=c,
                               notes="accessory shoe slides 26 mm down the dovetail rail to its cap stop")
    shoe_print = flip_x180(shoe)
    load_z = p.shoe_z0 + 0.5 * (z_top - p.shoe_z0)
    case = ksl.StressCase(name="wig_saddle_accessory_bump", axis=(0, 0, 1), root="max",
                          tip_load_n=p.accessory_load_n, lever_mm=p.accessory_lever_mm, tip_exclude_mm=load_z,
                          clamp_mm=p.tooth_len)
    comp = [StaticCompliant("wig_comb_tooth", p.tooth_len, p.tooth_t, p.tooth_deflection_mm)]
    return MechPrimitive(name="wig_safe_hair_clip_mount", model=model, print_parts=[saddle_body, shoe_print],
                         stress=[(saddle_body, case)], static_compliant=comp, params=asdict(p))


# ==============================================================================================
# 8. 15-MINUTE P2S TOLERANCE CALIBRATION COUPON
# ==============================================================================================
COUPON_CLEARANCES_MM = (0.15, 0.20, 0.25, 0.30, 0.35, 0.40)


@dataclass
class CouponParams:
    plate_t: float = 2.4
    peg_r: float = 3.0
    flare_z: float = 1.2
    flare: float = 1.5
    cap_h: float = 1.6
    pitch: float = 13.0
    x0: float = -45.0
    half_len: float = 52.0
    half_w: float = 13.0
    shield_cx: float = 38.0
    shield_w: float = 22.0


def build_tolerance_calibration_model(p: Optional[CouponParams] = None,
                                      clearances: Sequence[float] = COUPON_CLEARANCES_MM) -> MechPrimitive:
    p = p or CouponParams()
    plate = box(-p.half_len, p.half_len, -p.half_w, p.half_w, 0.0, p.plate_t)
    peg_prof = [(0.0, 0.0), (p.peg_r, 0.0), (p.peg_r, p.flare_z), (p.peg_r + p.flare, p.flare_z + p.flare),
                (p.peg_r + p.flare, p.flare_z + p.flare + p.cap_h), (0.0, p.flare_z + p.flare + p.cap_h)]
    peg_cs = cs_poly(peg_prof)
    pegs: Dict[str, mf.Manifold] = {}
    holes, dots = [], []
    for i, cl in enumerate(clearances):
        x = p.x0 + i * p.pitch
        hole_cs = peg_cs.offset(cl, mf.JoinType.Round, 2.0, 48) ^ cs_poly([(0, -5), (20, -5), (20, 20), (0, 20)])
        holes.append(revolve_cs(hole_cs, SEG * 2).translate([x, 0, 0]))
        pegs[f"peg_{int(round(cl * 100)):02d}"] = revolve_cs(peg_cs, SEG * 2).translate([x, 0, 0])
        for k in range(i + 1):  # index dimples: 1..6 dots = 0.15..0.40 mm
            dots.append(cyl_z(0.55, p.plate_t - 0.45, p.plate_t + 1.0, 16).translate([x - 0.7 * i + 1.4 * k, 9.6, 0]))
    frame = cut_all(plate, holes + dots)
    from cosplaydad.cad.parts.terrain_forge import embed_underside_foundry_shield

    frame = embed_underside_foundry_shield(frame, p.shield_cx, 0.0, shield_width_mm=p.shield_w, depth_mm=0.6)
    names = list(pegs.keys())

    def pose(t: float) -> Dict[str, np.ndarray]:
        out = {"frame": ksl.mat_identity()}
        for i, nm in enumerate(names):
            x = p.x0 + i * p.pitch
            out[nm] = ksl.mat_rot((0, 0, 1), 360.0 * t, (x, 0, 0))
        return out

    model = ksl.KinematicModel(name="tolerance_coupon", bodies={"frame": frame, **pegs}, pose_fn=pose,
                               pairs=[(nm, "frame") for nm in names], design_clearance_mm=0.30,
                               notes="six captive PIP pegs spin 360 deg; clearances 0.15..0.40 mm")
    return MechPrimitive(name="tolerance_coupon", model=model, print_parts=[frame] + list(pegs.values()),
                         params=asdict(p) | {"clearances": list(clearances)}, is_pip=True)


def build_tolerance_calibration_coupon(out_stl: Path, p: Optional[CouponParams] = None) -> Dict[str, Any]:
    """Build + export the 15-min P2S clearance coupon (7 PIP bodies) with debossed COSPLAY / DAD 3D shield."""
    from cosplaydad.cad.bambu_slice_qa import count_underside_mark_holes

    prim = build_tolerance_calibration_model(p)
    out_stl = prim.export_print_stl(Path(out_stl))
    plate = prim.plate()
    topo = ksl.topology_report(plate, expected_bodies=prim.expected_bodies)
    frame = prim.model.bodies["frame"]
    return {"stl": str(out_stl), "topology": topo, "shield_holes": count_underside_mark_holes(frame),
            "clearances_mm": list(COUPON_CLEARANCES_MM), "primitive": prim}


# ==============================================================================================
# Registry
# ==============================================================================================
PRIMITIVE_BUILDERS: Dict[str, Callable[[], MechPrimitive]] = {
    "pip_barrel_hinge": pip_barrel_hinge,
    "cam_lock_staff_coupler": cam_lock_staff_coupler,
    "hidden_armor_clasp": hidden_armor_clasp,
    "bayonet_led_pod_lock": bayonet_led_pod_lock,
    "compliant_detent_clicker": compliant_detent_clicker,
    "wig_safe_hair_clip_mount": wig_safe_hair_clip_mount,
}


def build_all() -> Dict[str, MechPrimitive]:
    return {k: f() for k, f in PRIMITIVE_BUILDERS.items()}


__all__ = [
    "MechPrimitive", "StaticCompliant", "HingeParams", "TwistLockParams", "ClaspParams", "ClickerParams",
    "WigMountParams", "CouponParams", "pip_barrel_hinge", "cam_lock_staff_coupler", "bayonet_led_pod_lock",
    "bayonet_led_pod_params", "hidden_armor_clasp", "compliant_detent_clicker", "wig_safe_hair_clip_mount",
    "build_tolerance_calibration_model", "build_tolerance_calibration_coupon", "COUPON_CLEARANCES_MM",
    "PRIMITIVE_BUILDERS", "build_all", "layout_plate",
]
