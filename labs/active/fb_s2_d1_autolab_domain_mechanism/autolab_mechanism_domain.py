#!/usr/bin/env python3
"""
AutoLab `domain="mechanism"` Synthesis, Physics & Slicer Optimization Engine
=============================================================================
ForgeBlitz Stage 2 — Pack D (`fb_s2_d1_autolab_domain_mechanism`).

Closed-loop programmatic mechanism synthesis + deterministic auto-repair engine
for `@CosplayDad3D` zero-IP-risk mechanical kits & print-in-place (PIP) props:

  1. **21-Pose Kinematic Clearance Sweep** (`cosplaydad.cad.kinematic_stress`):
     - Exact boolean interference (`0.000 mm^3` required across `t in [0, 1]`).
     - Exact triangle-BVH running clearance (`0.22 mm <= d_min <= 0.55 mm`;
       Goldilocks target `[0.25, 0.45] mm` so parts neither fuse nor rattle).
  2. **Compliant PLA Flexure Strain Solver**:
     - Exact BVH bisection deflection per pose + Euler-Bernoulli peak surface
       bending strain (`eps = 1.5 * t * delta / L^2 < 2.0%`, zero bottom-out).
  3. **Anisotropic FDM Z-Layer Strength Check**:
     - Exact Green's-theorem cross-section slicing + Tsai-Hill orientation
       interpolation (`~50 MPa` XY filament fibres vs `~18 MPa` Z-layer adhesion),
       enforcing Safety Factor `>= 2.0` (targeting `>= 2.5`).
  4. **Real Bambu Studio CLI Dual-Bed Printability Gate**:
     - Packs verified native `.3mf` kits for BOTH Bambu P2S (`0.20mm Standard @BBL P2S`)
       and Bambu A1 Mini (`0.20mm Standard @BBL A1M`) via `cosplaydad.cad.kit_packer`,
       audits with `plate_audit`, and slices with real `bambu-studio.exe` under
       `acquire_bambu_cli_lock()` (`0` floating warnings, `0` supports).
  5. **Deterministic Physics-Driven Auto-Repair Mutator**:
     - Diagnoses exact failure codes (collision, fuse-risk, slop, flexure overstrain,
       Z-layer weak neck, steep overhang / floating regions, bed oversize) and
       applies analytical parameter mutations in a closed AutoLab loop until
       convergence.

3 Reference Mechanism Families Included End-to-End:
  - `twist_iris_shutter`   : 6-Blade Twist Iris Shutter (36T/12T involute gear + exact cam-pin sweep)
  - `compliant_snap_clasp` : Compliant Snap-Latch Cosplay Clasp (1" webbing dual-flexure buckle)
  - `detent_ratchet_wheel` : Print-In-Place Captive Detent Ratchet Gear Wheel (45° race + compliant pawl)

Cold-import discipline: ONLY Python stdlib is imported at module load (< 20 ms).
All heavy CAD/slicer dependencies (`manifold3d`, `numpy`, `trimesh`, `cosplaydad.cad.*`)
are imported lazily inside functions.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import re
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

STANDARD_BAMBU_PRESETS: Tuple[str, ...] = (
    "0.20mm Standard @BBL P2S",
    "0.20mm Standard @BBL A1M",
)

SUPPORTED_MECHANISM_FAMILIES: Tuple[str, ...] = (
    "twist_iris_shutter",
    "compliant_snap_clasp",
    "detent_ratchet_wheel",
)

_VELVETCALIPER_RE = re.compile(
    r"(velvetcaliper|(?<![a-z0-9])mw_1(?:0[0-9]|1[0-7])(?![0-9])|cults3d)",
    re.IGNORECASE,
)
_RETIRED_MARK_RE = re.compile(r"(?<![A-Za-z0-9])CD3D(?![A-Za-z0-9])")


def _json_clean(obj: Any) -> Any:
    """Recursively sanitize dataclasses, Paths, and numpy scalars for JSON serialization."""
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): _json_clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_clean(v) for v in obj]
    tmod = type(obj).__module__
    if tmod.startswith("numpy"):
        if hasattr(obj, "item") and getattr(obj, "ndim", 0) == 0:
            return obj.item()
        if hasattr(obj, "tolist"):
            return _json_clean(obj.tolist())
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj


def assert_public_ip_and_brand_clean(text_or_id: str) -> None:
    """Standing Studio Guardrail: zero VelvetCaliper bleed and zero retired CD3D mark."""
    if _VELVETCALIPER_RE.search(str(text_or_id or "")):
        raise PermissionError(f"VelvetCaliper firewall violation: {text_or_id!r}")
    if _RETIRED_MARK_RE.search(str(text_or_id or "")):
        raise ValueError(f"Retired CD3D maker mark detected: {text_or_id!r} (use full COSPLAY / DAD 3D shield)")


# ==============================================================================
# Core Schemas & Constraints
# ==============================================================================
@dataclass
class MechanismConstraints:
    """Physical, kinematic, compliant, structural & printability convergence gates."""

    n_poses: int = 21
    min_clearance_mm: float = 0.22       # Hard floor: below 0.22 mm fuses shut on FDM
    target_clearance_mm: float = 0.30    # @CosplayDad3D P2S/A1M Goldilocks center
    goldilocks_lo_mm: float = 0.25
    goldilocks_hi_mm: float = 0.45
    max_clearance_mm: float = 0.55       # Hard ceiling: above 0.55 mm rattles loose
    max_strain_pct: float = 2.0          # Hard ceiling: PLA creeps/snaps >= 2.0%
    target_strain_pct: float = 1.35      # Mutator aims safely below 2.0%
    min_safety_factor: float = 2.0       # Hard floor under hand-torque / pull / Z-layer loads
    target_safety_factor: float = 2.6    # Mutator aims comfortably above floor & Ferrari 2.5 gate
    max_overhang_gt52_pct: float = 18.0  # Matches `plate_audit` unsupported overhang rule
    require_zero_support: bool = True
    printers: Tuple[str, ...] = ("P2S", "A1M")
    max_a1m_xy_mm: float = 166.0         # 180 mm A1 Mini bed minus 2 * 7 mm margin
    max_p2s_xy_mm: float = 242.0         # 256 mm P2S bed minus 2 * 7 mm margin

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class MechanismSpec:
    """Parametric specification consumed by `MechanismAutoLabRunner`."""

    family: str
    params: Dict[str, Any]
    name: str = ""
    constraints: MechanismConstraints = field(default_factory=MechanismConstraints)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.family = str(self.family).lower().strip()
        if not self.name:
            self.name = self.family
        assert_public_ip_and_brand_clean(self.name)
        assert_public_ip_and_brand_clean(self.family)

    def to_dict(self) -> Dict[str, Any]:
        return _json_clean({
            "family": self.family,
            "name": self.name,
            "params": dict(self.params),
            "constraints": self.constraints.to_dict(),
            "metadata": dict(self.metadata),
        })


@dataclass
class MutationStep:
    """Audit record for one deterministic physics-driven auto-repair step."""

    from_round: int
    to_round: int
    trigger_failures: List[str]
    param_deltas: Dict[str, Dict[str, Any]]
    rationales: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return _json_clean(asdict(self))


@dataclass
class MechanismRoundEvaluation:
    """Structured fail-closed evaluation of one mechanism build round."""

    round_idx: int
    round_id: str
    family: str
    params: Dict[str, Any]
    passed: bool
    score_100: float
    topology: Dict[str, Any] = field(default_factory=dict)
    kinematic: Dict[str, Any] = field(default_factory=dict)
    flexures: List[Dict[str, Any]] = field(default_factory=list)
    stress: List[Dict[str, Any]] = field(default_factory=list)
    printability: Dict[str, Any] = field(default_factory=dict)
    bambu_slicer: Dict[str, Any] = field(default_factory=dict)
    ferrari_suite: Optional[Dict[str, Any]] = None
    failures: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    artifacts: Dict[str, str] = field(default_factory=dict)
    elapsed_s: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return _json_clean(asdict(self))


@dataclass
class MechanismConvergenceReport:
    """End-to-end closed-loop AutoLab convergence trace for one mechanism family."""

    family: str
    name: str
    converged: bool
    r0_passed: bool
    r0_failures: List[str]
    iterations_run: int
    champion_round_id: str
    champion_params: Dict[str, Any]
    champion_score: float
    champion_eval: Dict[str, Any]
    rounds: List[Dict[str, Any]]
    mutations: List[Dict[str, Any]]
    artifacts: Dict[str, str]
    ledger_path: str
    elapsed_s: float

    def to_dict(self) -> Dict[str, Any]:
        return _json_clean(asdict(self))


# ==============================================================================
# Parametric Specs for the 3 Reference Mechanism Families
# ==============================================================================
@dataclass
class IrisShutterParams:
    """Family 1: 6-Blade Twist Iris Shutter (36T/12T involute gear + exact cam-pin sweep)."""

    n_blades: int = 6
    r_aperture_open_mm: float = 11.2
    r_pivot_mm: float = 20.4
    r_ring_inner_mm: float = 15.2
    z_ring: int = 36
    z_pinion: int = 12
    gear_module_mm: float = 1.65
    pressure_angle_deg: float = 22.5
    clearance_mm: float = 0.30          # Pivot bore, cam slot, pinion bore, blade gap
    gear_backlash_mm: float = 0.30      # Exact normal flank clearance on 36T/12T mesh
    pin_r_mm: float = 2.3               # Vertical Z-layer pivot & cam-follower pin radius
    pinion_axle_r_mm: float = 3.0       # Vertical Z-layer drive pinion axle radius
    base_t_mm: float = 3.4
    blade_t_mm: float = 2.6
    ring_t_mm: float = 4.2
    pin_height_mm: float = 3.4
    blade_swing_deg: float = 22.0
    ring_twist_deg: float = 20.0
    cam_arm_mm: float = 7.4
    cam_arm_angle_deg: float = 96.0     # Points inward-tangentially into mid-web of actuator ring!
    pin_actuation_load_n: float = 12.0  # Realistic hand-twist load per cam pin
    retainer_chamfer_deg: float = 45.0  # Top/edge chamfer angle (>= 45 deg = zero support)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SnapClaspParams:
    """Family 2: Compliant Snap-Latch Cosplay Clasp (1" webbing dual-flexure buckle)."""

    clearance_mm: float = 0.30          # Guide channel & barb throat clearance
    plate_t_mm: float = 5.4             # Plate height (Z thickness on bed; carries pry/pull load)
    half_w_mm: float = 21.0             # Clasp half-width (42 mm wide for 1" / 25.4 mm webbing)
    webbing_w_mm: float = 26.5          # 1" cosplay strap width + slack
    webbing_slot_mm: float = 4.0        # Strap slot width
    strap_bar_mm: float = 3.8           # End bar thickness resisting 20 N strap pull
    arm_length_mm: float = 21.0         # Compliant cantilever beam effective length L
    arm_thickness_mm: float = 1.55      # Compliant cantilever beam thickness t
    barb_height_mm: float = 1.05        # Radial snap-lock engagement height
    barb_ramp_len_mm: float = 4.2       # Smooth lead-in wedge length
    tongue_hw_mm: float = 4.2           # Center rigid alignment tongue half-width
    arm_gap_mm: float = 1.8             # Inner flex relief slot beside center tongue
    slide_mm: float = 16.0              # Insertion travel distance
    pull_load_n: float = 20.0           # Realistic cosplay armor tug / pry load
    socket_chamfer_deg: float = 45.0    # Lead-in edge chamfer angle

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RatchetWheelParams:
    """Family 3: Print-In-Place Captive Detent Ratchet Gear Wheel (45° race + compliant pawl)."""

    clearance_mm: float = 0.30          # Captive bearing race + pawl-tooth running clearance
    n_teeth: int = 12
    wheel_r_bearing_mm: float = 19.8    # Lower captive bearing outer radius
    race_interlock_mm: float = 1.25     # Radial V-groove captive retention depth
    race_h_mm: float = 4.4              # Lower captive bearing height (z = 0..race_h)
    teeth_h_mm: float = 4.6             # Upper ratchet tooth height (z = race_h..total_h)
    tooth_tip_r_mm: float = 18.8        # Ratchet tooth outer tip radius (steps inward from race!)
    tooth_depth_mm: float = 1.05        # Asymmetric ratchet tooth depth
    housing_outer_r_mm: float = 30.5    # Outer stator frame radius
    pawl_length_mm: float = 19.0        # Compliant PLA pawl cantilever effective length
    pawl_thickness_mm: float = 1.45     # Compliant PLA pawl beam thickness
    pawl_overhang_deg: float = 45.0     # Ramp angle under pawl tooth (0 deg = floating trap! >=45 deg = zero-support)
    retainer_angle_deg: float = 45.0    # Captive race cone angle from horizontal (>=45 deg = self-supporting!)
    thumb_post_r_mm: float = 6.2        # Central vertical Z-layer thumb-spin knob radius
    thumb_post_h_mm: float = 18.0       # Total knob height from Z=0 (extends above teeth for Z-layer test)
    thumb_side_load_n: float = 15.0     # Realistic hand-torque / thumb push load
    clicks_per_sweep: int = 2

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# Lazy CAD Builders for the 3 Reference Families
# ==============================================================================
def _ccw(pts: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    p = [(float(x), float(y)) for x, y in pts]
    a = 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
    return p if a > 0 else p[::-1]


def _cs_poly(pts: Sequence[Tuple[float, float]]) -> Any:
    import manifold3d as mf

    return mf.CrossSection([_ccw(pts)])


def _involute_gear_cs(
    z_teeth: int,
    module_mm: float,
    pressure_angle_deg: float = 22.5,
    normal_shrink_mm: float = 0.15,
    addendum_factor: float = 0.78,
    dedendum_factor: float = 1.05,
    involute_steps: int = 8,
) -> Any:
    """
    Exact involute external spur gear 2D `manifold3d.CrossSection`.

    When BOTH mating gears apply `normal_shrink_mm = 0.5 * backlash_mm` (positive
    shrinks teeth inward; negative expands teeth outward to create deliberate collision),
    centered tooth mesh exhibits exact normal flank separation `~backlash_mm` across
    all rotational phases!
    """
    import manifold3d as mf

    z = int(z_teeth)
    m = float(module_mm)
    alpha = math.radians(float(pressure_angle_deg))
    r_p = 0.5 * m * z
    r_b = r_p * math.cos(alpha)
    r_a = r_p + addendum_factor * m
    r_d = max(1.0, r_p - dedendum_factor * m)

    # Half angular tooth thickness at pitch circle = pi / (2 * z)
    half_pitch_ang = math.pi / (2.0 * z)
    inv_alpha = math.tan(alpha) - alpha
    half_base_ang = half_pitch_ang + inv_alpha

    t_max = math.sqrt(max(1e-6, (r_a / r_b) ** 2 - 1.0))
    ts = [t_max * i / involute_steps for i in range(involute_steps + 1)]

    # Build one tooth centered on +X (theta = 0), then replicate around all z teeth
    pts: List[Tuple[float, float]] = []
    pitch_step = 2.0 * math.pi / z
    for k in range(z):
        th_c = k * pitch_step
        # Root start before right flank
        ang_root_lo = th_c - half_pitch_ang - (math.pi / (2.0 * z)) * 0.48
        pts.append((r_d * math.cos(ang_root_lo), r_d * math.sin(ang_root_lo)))
        if r_d < r_b:
            ang_b_lo = th_c - half_base_ang
            pts.append((r_d * math.cos(ang_b_lo), r_d * math.sin(ang_b_lo)))
        # Right flank (base -> addendum)
        for u in ts:
            r = r_b * math.sqrt(1.0 + u * u)
            inv_u = u - math.atan(u)
            ang = th_c - half_base_ang + inv_u
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        # Left flank (addendum -> base)
        for u in reversed(ts):
            r = r_b * math.sqrt(1.0 + u * u)
            inv_u = u - math.atan(u)
            ang = th_c + half_base_ang - inv_u
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        if r_d < r_b:
            ang_b_hi = th_c + half_base_ang
            pts.append((r_d * math.cos(ang_b_hi), r_d * math.sin(ang_b_hi)))

    cs = _cs_poly(pts)
    if abs(normal_shrink_mm) > 1e-5:
        cs = cs.offset(-float(normal_shrink_mm), mf.JoinType.Round, 2.0, 24)
    return cs


def _swept_capsule_path_cs(pts: Sequence[Tuple[float, float]], radius: float, segs: int = 32) -> Any:
    """Build exact 2D Minkowski sum of a polyline `pts` with a disk of radius `radius`."""
    import manifold3d as mf

    if len(pts) < 2:
        x, y = pts[0]
        return mf.CrossSection.circle(radius, segs).translate([x, y])
    segs_cs = []
    for i in range(len(pts) - 1):
        c0 = mf.CrossSection.circle(radius, segs).translate([float(pts[i][0]), float(pts[i][1])])
        c1 = mf.CrossSection.circle(radius, segs).translate([float(pts[i + 1][0]), float(pts[i + 1][1])])
        segs_cs.append(mf.CrossSection.batch_hull([c0, c1]))
    return mf.CrossSection.batch_boolean(segs_cs, mf.OpType.Add)


def _rot2d(x: float, y: float, deg: float) -> Tuple[float, float]:
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return (x * ca - y * sa, x * sa + y * ca)


def _layout_plate_2d(parts: Sequence[Any], max_row_w_mm: float = 156.0, gap_mm: float = 6.0) -> List[Any]:
    """Compact 2D shelf layout grounded at Z=0 and XY-centered so multi-part kits fit A1 Mini (180 mm) & P2S!"""
    import manifold3d as mf

    if not parts:
        return []
    items = []
    for idx, p in enumerate(parts):
        bb = p.bounding_box()
        w = float(bb[3] - bb[0])
        d = float(bb[4] - bb[1])
        items.append((idx, p, bb, w, d))
    # Sort tallest-depth first for clean 2D shelf packing
    items.sort(key=lambda t: (-t[4], -t[3]))
    placed: List[Tuple[int, Any]] = []
    x_cur = 0.0
    y_cur = 0.0
    row_d = 0.0
    for idx, p, bb, w, d in items:
        if x_cur > 0.0 and x_cur + w > max_row_w_mm:
            x_cur = 0.0
            y_cur += row_d + gap_mm
            row_d = 0.0
        q = p.translate([x_cur - float(bb[0]), y_cur - float(bb[1]), -float(bb[2])])
        placed.append((idx, q))
        x_cur += w + gap_mm
        row_d = max(row_d, d)
    # Restore original part order & center entire 2D plate on origin
    placed.sort(key=lambda t: t[0])
    ordered = [q for _, q in placed]
    all_bb = mf.Manifold.batch_boolean(ordered, mf.OpType.Add).bounding_box()
    cx = 0.5 * (float(all_bb[0]) + float(all_bb[3]))
    cy = 0.5 * (float(all_bb[1]) + float(all_bb[4]))
    return [q.translate([-cx, -cy, 0.0]) for q in ordered]


def _make_mech_primitive(**kwargs: Any) -> Any:
    """Return a `MechPrimitive` whose `.plate()` uses compact 2D shelf layout for multi-part kits."""
    from cosplaydad.cad.parts import mech_lego as ml

    class _CompactPlateMechPrimitive(ml.MechPrimitive):
        def plate(self) -> Any:
            if self.is_pip:
                return ml.union_all(self.print_parts)
            return ml.union_all(_layout_plate_2d(self.print_parts))

    return _CompactPlateMechPrimitive(**kwargs)


def _build_chamfered_pin(r: float, z0: float, z1: float, chamfer_deg: float = 45.0, segs: int = 64) -> Any:
    """Vertical cylindrical pin with clean top chamfer (zero-support upward protrusion)."""
    import manifold3d as mf

    h = max(0.4, z1 - z0)
    ch = min(0.45, 0.25 * r, 0.35 * h)
    r_top = max(0.3, r - ch * math.tan(math.radians(max(15.0, min(75.0, 90.0 - chamfer_deg)))))
    prof = [(0.0, z0), (r, z0), (r, z1 - ch), (r_top, z1), (0.0, z1)]
    return mf.Manifold.revolve(_cs_poly(prof), segs)


def build_twist_iris_shutter(params: Optional[Union[IrisShutterParams, Dict[str, Any]]] = None) -> Any:
    """
    Build Family 1: **6-Blade Twist Iris Shutter** (`MechPrimitive`).

    Mechanical Architecture:
      - `base_housing`: flat annular ring with 6 upward pivot pins (radius `pin_r_mm`),
        1 upward drive-pinion axle pin at `(D_cc, 0)`, and flat Z=0 PEI base.
      - `blade_0..5`: 6 identical flat curved iris blades, each with a pivot through-bore
        (`pin_r + clearance`) and 1 upward cam-follower pin (`pin_r`). Non-overlapping
        curved crescent profile tuned so adjacent blades sweep smoothly inward by
        `blade_swing_deg` with exact running clearance `clearance_mm` at closure!
      - `actuator_ring`: 36-tooth involute external gear with 6 exact kinematic-swept
        cam slots (`offset = pin_r + clearance`) that drive all 6 blades simultaneously!
      - `drive_pinion`: 12-tooth involute spur gear meshing 3:1 with `actuator_ring`,
        riding on the base housing's pinion axle with a top knurled thumb knob.
    """
    import manifold3d as mf
    import numpy as np
    from cosplaydad.cad import kinematic_stress as ksl
    from cosplaydad.cad.parts import mech_lego as ml

    if isinstance(params, dict):
        valid = {f.name for f in IrisShutterParams.__dataclass_fields__.values()}
        p = IrisShutterParams(**{k: v for k, v in params.items() if k in valid})
    else:
        p = params or IrisShutterParams()

    c = float(p.clearance_mm)
    n_b = int(p.n_blades)
    r_p = float(p.r_pivot_mm)
    r_ring_pitch = 0.5 * p.gear_module_mm * p.z_ring
    r_pinion_pitch = 0.5 * p.gear_module_mm * p.z_pinion
    d_cc = r_ring_pitch + r_pinion_pitch
    gear_ratio = float(p.z_ring) / float(p.z_pinion)

    # Exact cam-pin local coordinates relative to blade_0's pivot P_0 = (r_p, 0)
    ca_rad = math.radians(p.cam_arm_angle_deg)
    cam_local = (p.cam_arm_mm * math.cos(ca_rad), p.cam_arm_mm * math.sin(ca_rad))

    def _blade_pivot(k: int) -> Tuple[float, float]:
        th = math.radians(k * 360.0 / n_b)
        return (r_p * math.cos(th), r_p * math.sin(th))

    def _cam_world_0(t: float) -> Tuple[float, float]:
        phi = p.blade_swing_deg * t
        dx, dy = _rot2d(cam_local[0], cam_local[1], phi)
        return (r_p + dx, dy)

    # Compute exact cam slot curve in Actuator Ring's local frame across 41 samples
    slot_pts: List[Tuple[float, float]] = []
    for i in range(41):
        t = i / 40.0
        cx, cy = _cam_world_0(t)
        psi = p.ring_twist_deg * t
        slot_pts.append(_rot2d(cx, cy, -psi))

    # --- 1. Build Blade 0 (curved shutter crescent + pivot boss + cam ear + upward cam pin) ---
    # Pivot boss centered at P_0 = (r_p, 0); cam ear at C_0 = P_0 + cam_local (radius ~21 mm,
    # centered cleanly in the actuator ring web, >13 mm from adjacent pivot P_1!).
    boss_r = p.pin_r_mm + max(1.85, abs(c) + 1.45)
    cam_ear_r = p.pin_r_mm + 1.45
    c0_xy = (r_p + cam_local[0], cam_local[1])

    # Generous curved shutter petal sweeping from P_0 toward P_1 (angle -4 -> 56 deg)
    r_inner = p.r_aperture_open_mm - 1.6
    r_outer_p = r_p + 2.2
    outer_arc = [
        (r_outer_p * math.cos(math.radians(a)), r_outer_p * math.sin(math.radians(a)))
        for a in (-4.0, 10.0, 24.0, 38.0, 48.0, 56.0)
    ]
    inner_arc = [
        (r_inner * math.cos(math.radians(a)), r_inner * math.sin(math.radians(a)))
        for a in (56.0, 44.0, 30.0, 16.0, 4.0, -4.0)
    ]
    bridge_boss_cam = mf.CrossSection.batch_hull([
        mf.CrossSection.circle(boss_r, 48).translate([r_p, 0.0]),
        mf.CrossSection.circle(cam_ear_r, 48).translate([c0_xy[0], c0_xy[1]]),
    ])
    blade_cs_raw = _cs_poly(outer_arc + inner_arc) + bridge_boss_cam

    def _xform_cs_blade(cs_in: Any, k: int, t: float) -> Any:
        phi = p.blade_swing_deg * t
        ang_k = k * 360.0 / n_b
        return cs_in.translate([-r_p, 0.0]).rotate(phi).translate([r_p, 0.0]).rotate(ang_k)

    # Protect pivot + cam-ear structural bridge (never intersects blade_1's bridge!);
    # trim leading petal tip against blade_1's swept envelope across 21 poses so
    # d_min(blade_0, blade_1) equals `c` (and collides if c < 0)!
    keep_bosses = bridge_boss_cam.offset(0.15, mf.JoinType.Round, 2.0, 24)
    swept_neighbor_in_0: List[Any] = []
    for i in range(21):
        t = i / 20.0
        b1_w = _xform_cs_blade(keep_bosses, 1, t)
        b1_in_0 = b1_w.translate([-r_p, 0.0]).rotate(-p.blade_swing_deg * t).translate([r_p, 0.0])
        swept_neighbor_in_0.append(b1_in_0)
    neighbor_boss_env = mf.CrossSection.batch_boolean(swept_neighbor_in_0, mf.OpType.Add)
    trim_boss = neighbor_boss_env.offset(c, mf.JoinType.Round, 2.0, 24) if abs(c) > 1e-5 else neighbor_boss_env
    blade_stage1 = blade_cs_raw - (trim_boss - keep_bosses)

    # Symmetric second pass: blade_0's trimmed leading edge meets blade_1's untrimmed trailing
    # flank across 21 poses -> full offset `1.00 * c` sets exact running clearance = `c`!
    swept_petal_in_0: List[Any] = []
    for i in range(21):
        t = i / 20.0
        b1_w = _xform_cs_blade(blade_stage1, 1, t)
        b1_in_0 = b1_w.translate([-r_p, 0.0]).rotate(-p.blade_swing_deg * t).translate([r_p, 0.0])
        swept_petal_in_0.append(b1_in_0)
    neighbor_petal_env = mf.CrossSection.batch_boolean(swept_petal_in_0, mf.OpType.Add)
    trim_petal = neighbor_petal_env.offset(c, mf.JoinType.Round, 2.0, 24) if abs(c) > 1e-5 else neighbor_petal_env
    blade_cs_trimmed = blade_stage1 - (trim_petal - keep_bosses)

    # Keep ONLY the single connected component containing the pivot boss (guarantees 1 island/blade!)
    comps_cs = blade_cs_trimmed.decompose()
    if len(comps_cs) > 1:
        blade_cs_trimmed = max(comps_cs, key=lambda cs_i: float(cs_i.area()))

    pivot_bore_r = max(0.5, p.pin_r_mm + c)
    blade_cs_final = blade_cs_trimmed - mf.CrossSection.circle(pivot_bore_r, 64).translate([r_p, 0.0])

    # Z stack in assembly coordinates:
    # Base plate: z = 0 .. base_t
    # Blades:     z = base_t + z_gap .. base_t + z_gap + blade_t
    # Ring:       z = base_t + z_gap + blade_t + z_gap .. + ring_t
    z_gap = max(0.25, min(0.45, c)) if c > 0.0 else 0.12
    z_blade0 = p.base_t_mm + z_gap
    z_blade1 = z_blade0 + p.blade_t_mm
    z_ring0 = z_blade1 + z_gap
    z_ring1 = z_ring0 + p.ring_t_mm

    # Blade 0 solid (in assembly frame): plate + upward cam follower pin
    cam_pin_h = p.ring_t_mm - 0.35
    blade_plate = mf.Manifold.extrude(blade_cs_final, p.blade_t_mm).translate([0.0, 0.0, z_blade0])
    cam_pin = _build_chamfered_pin(
        p.pin_r_mm, z_blade1 - 0.05, z_blade1 + z_gap + cam_pin_h, p.retainer_chamfer_deg
    ).translate([r_p + cam_local[0], cam_local[1], 0.0])
    blade_0 = blade_plate + cam_pin

    # --- 2. Build Base Housing (annular base + pinion ear + 6 upward pivot pins + pinion axle) ---
    r_base_out = r_ring_pitch - 2.0
    r_base_in = p.r_aperture_open_mm - 0.5
    base_ring_cs = mf.CrossSection.circle(r_base_out, 96) - mf.CrossSection.circle(r_base_in, 96)
    # Pinion mounting ear bridging smoothly from base ring out to `(d_cc, 0)`
    ear_hull = mf.CrossSection.batch_hull([
        mf.CrossSection.circle(9.5, 48).translate([r_base_out - 4.0, 0.0]),
        mf.CrossSection.circle(p.pinion_axle_r_mm + 4.5, 48).translate([d_cc, 0.0]),
    ])
    base_cs = base_ring_cs + ear_hull
    base_plate = mf.Manifold.extrude(base_cs, p.base_t_mm)

    pivot_pins = []
    for k in range(n_b):
        px, py = _blade_pivot(k)
        pin_k = _build_chamfered_pin(
            p.pin_r_mm, p.base_t_mm - 0.05, z_blade1 - 0.15, p.retainer_chamfer_deg
        ).translate([px, py, 0.0])
        pivot_pins.append(pin_k)

    pinion_axle = _build_chamfered_pin(
        p.pinion_axle_r_mm, p.base_t_mm - 0.05, z_ring1 - 0.2, p.retainer_chamfer_deg
    ).translate([d_cc, 0.0, 0.0])
    base_housing = ml.union_all([base_plate, pinion_axle] + pivot_pins)

    # --- 3. Build Actuator Ring (36T external involute gear + 6 exact swept cam slots) ---
    ring_gear_cs = _involute_gear_cs(
        p.z_ring,
        p.gear_module_mm,
        pressure_angle_deg=p.pressure_angle_deg,
        normal_shrink_mm=0.5 * p.gear_backlash_mm,
    )
    # Ensure inner opening clears aperture cleanly while leaving solid meat around cam slots
    r_slot_min = min(math.hypot(x, y) for x, y in slot_pts)
    r_ring_in = min(p.r_ring_inner_mm, max(p.r_aperture_open_mm + 0.3, r_slot_min - p.pin_r_mm - 2.0))
    ring_cs = ring_gear_cs - mf.CrossSection.circle(r_ring_in, 96)

    slot_r = max(0.5, p.pin_r_mm + c)
    slot_0_cs = _swept_capsule_path_cs(slot_pts, slot_r, segs=32)
    all_slots = [slot_0_cs.rotate(k * 360.0 / n_b) for k in range(n_b)]
    ring_cs = ring_cs - mf.CrossSection.batch_boolean(all_slots, mf.OpType.Add)
    actuator_ring = mf.Manifold.extrude(ring_cs, p.ring_t_mm).translate([0.0, 0.0, z_ring0])

    # --- 4. Build Drive Pinion (12T external involute gear + axle bore + top thumb knob) ---
    # Rotate pinion by 180 / z_pinion so tooth space aligns at 180 deg (-X, facing ring tooth at 0 deg)
    pinion_gear_cs = _involute_gear_cs(
        p.z_pinion,
        p.gear_module_mm,
        pressure_angle_deg=p.pressure_angle_deg,
        normal_shrink_mm=0.5 * p.gear_backlash_mm,
    ).rotate(180.0 / p.z_pinion)
    pinion_bore_r = max(0.5, p.pinion_axle_r_mm + c)
    pinion_cs = pinion_gear_cs - mf.CrossSection.circle(pinion_bore_r, 64)
    pinion_body = mf.Manifold.extrude(pinion_cs, p.ring_t_mm).translate([d_cc, 0.0, z_ring0])
    # Top thumb-spin knob sitting above gear teeth (zero overhang, narrower than dedendum!)
    r_knob = max(pinion_bore_r + 1.8, min(r_pinion_pitch - 2.0, 7.6))
    knob_cs = mf.CrossSection.circle(r_knob, 48) - mf.CrossSection.circle(pinion_bore_r, 64)
    knob = mf.Manifold.extrude(knob_cs, 4.0).translate([d_cc, 0.0, z_ring1 - 0.05])
    drive_pinion = pinion_body + knob

    # --- 5. Kinematic Model (exact 21-pose gear + cam-pin + blade-to-blade + pivot sweep) ---
    blade_1 = blade_0.rotate([0.0, 0.0, 360.0 / n_b])
    p0_xy = (r_p, 0.0, 0.0)
    p1_xy = (*_blade_pivot(1), 0.0)

    def pose(t: float) -> Dict[str, Any]:
        phi = p.blade_swing_deg * t
        psi = p.ring_twist_deg * t
        return {
            "base_housing": ksl.mat_identity(),
            "blade_0": ksl.mat_rot((0.0, 0.0, 1.0), phi, p0_xy),
            "blade_1": ksl.mat_rot((0.0, 0.0, 1.0), phi, p1_xy),
            "actuator_ring": ksl.mat_rot((0.0, 0.0, 1.0), psi, (0.0, 0.0, 0.0)),
            "drive_pinion": ksl.mat_rot((0.0, 0.0, 1.0), -gear_ratio * psi, (d_cc, 0.0, 0.0)),
        }

    model = ksl.KinematicModel(
        name="twist_iris_shutter",
        bodies={
            "base_housing": base_housing,
            "blade_0": blade_0,
            "blade_1": blade_1,
            "actuator_ring": actuator_ring,
            "drive_pinion": drive_pinion,
        },
        pose_fn=pose,
        pairs=[
            ("blade_0", "actuator_ring"),
            ("blade_0", "base_housing"),
            ("blade_0", "blade_1"),
            ("drive_pinion", "actuator_ring"),
            ("drive_pinion", "base_housing"),
        ],
        design_clearance_mm=c,
        notes="6-blade twist iris: 12T/36T involute gear + exact swept cam-pin + blade closure sweep",
    )

    # --- 6. Printable Parts (ALL grounded flat on Z=0, zero supports!) ---
    blade_print = ml.ground(blade_0)
    ring_print = ml.ground(actuator_ring)
    pinion_print = ml.ground(drive_pinion)
    base_print = ml.ground(base_housing)
    print_parts = [base_print, ring_print, pinion_print] + [blade_print for _ in range(n_b)]

    # --- 7. Anisotropic FDM Z-Layer Stress Cases ---
    # Case A: Vertical cam-follower pin rising from blade_print (Z-layer interlayer 18 MPa!)
    cam_pin_member = ml.ground(
        mf.Manifold.cylinder(p.blade_t_mm, p.pin_r_mm + 1.8, p.pin_r_mm + 1.8, 48)
        + _build_chamfered_pin(p.pin_r_mm, p.blade_t_mm - 0.05, p.blade_t_mm + z_gap + cam_pin_h, p.retainer_chamfer_deg)
    )
    sc_cam_pin = ksl.StressCase(
        name="iris_cam_pin_z_layer",
        axis=(0.0, 0.0, 1.0),
        root="min",
        tip_load_n=p.pin_actuation_load_n,
        lever_mm=2.0,
        clamp_mm=p.blade_t_mm * 0.5,
        tip_exclude_mm=0.8,
        step_mm=0.6,
        target_sf=2.5,
    )
    # Case B: Vertical drive-pinion axle rising from base_housing (Z-layer interlayer 18 MPa!)
    axle_member = ml.ground(
        mf.Manifold.cylinder(p.base_t_mm, p.pinion_axle_r_mm + 3.5, p.pinion_axle_r_mm + 3.5, 48)
        + _build_chamfered_pin(p.pinion_axle_r_mm, p.base_t_mm - 0.05, z_ring1 - 0.2, p.retainer_chamfer_deg)
    )
    sc_axle = ksl.StressCase(
        name="iris_pinion_axle_z_layer",
        axis=(0.0, 0.0, 1.0),
        root="min",
        tip_load_n=p.pin_actuation_load_n * 1.4,
        lever_mm=3.0,
        clamp_mm=p.base_t_mm * 0.5,
        tip_exclude_mm=1.0,
        step_mm=0.8,
        target_sf=2.5,
    )

    return _make_mech_primitive(
        name="twist_iris_shutter",
        model=model,
        print_parts=print_parts,
        stress=[(cam_pin_member, sc_cam_pin), (axle_member, sc_axle)],
        params=p.to_dict() | {"center_distance_mm": round(d_cc, 3), "gear_ratio": round(gear_ratio, 3)},
        is_pip=False,
    )


def build_compliant_snap_clasp(params: Optional[Union[SnapClaspParams, Dict[str, Any]]] = None) -> Any:
    """
    Build Family 2: **Compliant Snap-Latch Cosplay Clasp** (`MechPrimitive`).

    Mechanical Architecture:
      - `female_socket`: 1" cosplay webbing strap housing with central alignment guide slot
        and symmetric internal cam-ramp throat leading into side retention lock windows.
      - `male_latch`: 1" webbing tail + rigid center guide tongue + dual symmetric in-plane
        compliant PLA cantilever spring arms (`arm_pos`, `arm_neg`) with angled retention
        barbs and finger-pinch release tabs.
      - Prints completely flat on Z=0 (2 clickable parts, zero supports, zero floating regions).
    """
    import manifold3d as mf
    from cosplaydad.cad import kinematic_stress as ksl
    from cosplaydad.cad.parts import mech_lego as ml

    if isinstance(params, dict):
        valid = {f.name for f in SnapClaspParams.__dataclass_fields__.values()}
        p = SnapClaspParams(**{k: v for k, v in params.items() if k in valid})
    else:
        p = params or SnapClaspParams()

    c = float(p.clearance_mm)
    H = float(p.plate_t_mm)
    hw = float(p.half_w_mm)
    L_arm = float(p.arm_length_mm)
    t_arm = float(p.arm_thickness_mm)
    h_barb = float(p.barb_height_mm)

    # Coordinate convention (assembly frame, seated LOCKED at t=1.0):
    # - Male webbing tail on +X; male arms extend toward -X (root at x = x_root, barb tip near x = x_tip).
    # - Female socket spans x in [x_fem0, x_fem1]; webbing bar on -X end.
    x_root = 0.0
    x_barb_tip = -L_arm
    x_barb_back = x_barb_tip + 3.0
    x_barb_nose = x_barb_tip - p.barb_ramp_len_mm

    y_arm_in = p.tongue_hw_mm + p.arm_gap_mm
    y_arm_out = y_arm_in + t_arm
    y_barb_peak = y_arm_out + h_barb

    # Ensure outer socket width comfortably encloses the barb + side wall
    wall_y = 3.2
    y_throat = y_arm_out + c  # Throat compresses barb inward by `h_barb` (maintaining clearance `c`)!
    y_win_out = y_barb_peak + c + 0.35
    hw_eff = max(hw, y_win_out + wall_y, 0.5 * p.webbing_w_mm + 4.5)

    # Female socket X bounds
    x_fem_mouth = x_root - 2.6
    x_throat_end = x_barb_back + 0.6  # Shoulder where barb snaps outward into lock window!
    x_win_end = x_barb_nose - 2.2
    x_fem0 = x_win_end - (p.strap_bar_mm + p.webbing_slot_mm + 3.0)

    # --- 1. Female Socket ---
    fem_outer = ml.box(x_fem0, x_fem_mouth, -hw_eff, hw_eff, 0.0, H)
    # Webbing slot on -X end
    web_fem = ml.box(
        x_fem0 + p.strap_bar_mm,
        x_fem0 + p.strap_bar_mm + p.webbing_slot_mm,
        -0.5 * p.webbing_w_mm,
        0.5 * p.webbing_w_mm,
        -1.0,
        H + 1.0,
    )
    # Central guide + throat cavity (open at mouth x = x_fem_mouth, narrowing to y_throat)
    guide_w = p.tongue_hw_mm + c
    # Smooth 2D channel cavity:
    # - Center tongue channel extends all the way to `x_win_end`
    # - Arm throat cavity spans `x in [x_throat_end, x_fem_mouth + 2]` with half-width `y_throat`
    # - Lock windows span `x in [x_win_end, x_throat_end]` opening out past `hw_eff + 1` (finger release!)
    mouth_flare = 1.6
    cav_pts = [
        (x_fem_mouth + 2.0, y_throat + mouth_flare),
        (x_fem_mouth - 1.8, y_throat),
        (x_throat_end, y_throat),
        (x_throat_end, hw_eff + 2.0),
        (x_win_end, hw_eff + 2.0),
        (x_win_end, -hw_eff - 2.0),
        (x_throat_end, -hw_eff - 2.0),
        (x_throat_end, -y_throat),
        (x_fem_mouth - 1.8, -y_throat),
        (x_fem_mouth + 2.0, -(y_throat + mouth_flare)),
    ]
    # Keep a solid connecting bridge at the -X webbing end (`x < x_win_end`) and center stop wall!
    # Also keep guide rails beside center tongue inside `[x_win_end, x_throat_end]`?
    # No, let the side lock windows open cleanly out to `+-hw_eff` for thumb squeeze release, while
    # the solid bridge connects top/bottom at `x <= x_win_end` and the center tongue slides between
    # two fixed inner guide rails at `y = +-guide_w`? Wait: if we cut the window out to `hw_eff + 2`,
    # the socket would split into 2 pieces!
    # GREAT CATCH! Keep the outer socket frame CONNECTED on `+Y` and `-Y` by making the lock pockets
    # recessed INSIDE the outer side walls (`y_win_out` inside `hw_eff`), OR leave a solid floor/frame
    # bar! Recessed lock pockets inside `hw_eff` (width `y_win_out`, solid outer side wall `wall_y = 3.2 mm`)
    # keep `female_socket` a single super-strong rigid 1-piece frame!
    pocket_pts = [
        (x_fem_mouth + 2.0, y_throat + mouth_flare),
        (x_fem_mouth - 2.0, y_throat),
        (x_throat_end, y_throat),
        (x_throat_end - 0.6, y_win_out),
        (x_win_end, y_win_out),
        (x_win_end, -y_win_out),
        (x_throat_end - 0.6, -y_win_out),
        (x_throat_end, -y_throat),
        (x_fem_mouth - 2.0, -y_throat),
        (x_fem_mouth + 2.0, -(y_throat + mouth_flare)),
    ]
    fem_cavity = mf.Manifold.extrude(_cs_poly(pocket_pts), H + 2.0).translate([0.0, 0.0, -1.0])
    # Center alignment guide posts inside the female socket (at the -X interior end, mating with tongue!)
    # Tongue slides between two precision guide blocks positioned at `y in [guide_w, guide_w + 1.4]`
    # inside the -X end (`x in [x_win_end - 0.5, x_win_end + 4.5]`) — stays clear of deflecting arms!
    post_x1 = min(x_barb_nose - 0.6, x_win_end + 5.0)
    guide_posts = []
    if post_x1 > x_win_end + 1.2:
        for sgn in (+1.0, -1.0):
            y0, y1 = (guide_w, y_arm_in - 0.8) if sgn > 0 else (-(y_arm_in - 0.8), -guide_w)
            if y1 - y0 >= 0.8:
                guide_posts.append(ml.box(x_win_end - 0.5, post_x1, y0, y1, 0.0, H))

    female_socket = ml.union_all([fem_outer - web_fem - fem_cavity] + guide_posts)

    # --- 2. Male Latch (Webbing Tail + Center Guide Tongue + 2 Symmetric Compliant Spring Arms) ---
    x_male_end = x_root + 3.2 + p.webbing_slot_mm + p.strap_bar_mm
    male_tail = ml.box(x_root, x_male_end, -hw_eff, hw_eff, 0.0, H)
    web_male = ml.box(
        x_male_end - p.strap_bar_mm - p.webbing_slot_mm,
        x_male_end - p.strap_bar_mm,
        -0.5 * p.webbing_w_mm,
        0.5 * p.webbing_w_mm,
        -1.0,
        H + 1.0,
    )
    # Center rigid guide tongue extending to `x_win_end + c`
    tongue = ml.box(x_win_end + max(0.30, c), x_root + 0.5, -p.tongue_hw_mm, p.tongue_hw_mm, 0.0, H)
    # Add two precision guide rails on male tail side that ride cleanly inside socket throat (`y_throat - c`)
    # wait: `y_arm_out = y_throat - c`, so the arms themselves ride inside the throat with gap `c`,
    # AND the center tongue rides between the female guide posts with gap `c`!
    # Also ensure male tail stops cleanly at `x_root` with clearance `>= c` from `x_fem_mouth` (`2.6 mm`).
    male_rigid = (male_tail - web_male) + tongue

    def _make_arm(sgn: float) -> Any:
        # sgn = +1 for +Y arm, -1 for -Y arm
        # Cantilever beam from x_root to x_barb_nose with angled retention barb
        beam_pts = [
            (x_root + 0.4, sgn * y_arm_in),
            (x_barb_nose, sgn * y_arm_in),
            (x_barb_nose, sgn * y_arm_out),
            (x_barb_tip, sgn * y_barb_peak),
            (x_barb_back, sgn * y_barb_peak),
            (x_barb_back + 0.8, sgn * y_arm_out),
            (x_root + 0.4, sgn * y_arm_out),
        ]
        return mf.Manifold.extrude(_cs_poly(beam_pts), H)

    arm_pos = _make_arm(+1.0)
    arm_neg = _make_arm(-1.0)

    # --- 3. Exact 21-Pose Insertion & Snap Kinematics ---
    slide = max(float(p.slide_mm), (x_fem_mouth - x_barb_nose) + 2.0)

    def pose(t: float) -> Dict[str, Any]:
        # t=0: entering mouth; t=1: snapped locked inside retention windows!
        dx = slide * (1.0 - t)
        return {
            "female_socket": ksl.mat_identity(),
            "male_rigid": ksl.mat_translate(dx, 0.0, 0.0),
        }

    # FlexSpec pivots at arm root `(x_root, +-y_mid, 0)`:
    # For +Y arm (`sgn=+1`), inward deflection is toward -Y -> rotation about +Z (`axis=(0,0,+1)`)!
    # Check: vector from root `(0, y)` to tip `(-L, y)` is `(-L, 0)`. Rotating `(-L, 0)` by `+theta`
    # about `+Z` gives `(-L cos th, -L sin th)` -> moves in `-Y` (INWARD)! Exact!
    # For -Y arm (`sgn=-1`), inward deflection is toward +Y -> rotation about -Z (`axis=(0,0,-1)`)!
    y_mid = 0.5 * (y_arm_in + y_arm_out)
    eff_L = abs(x_root - 0.5 * (x_barb_tip + x_barb_back))
    max_def = max(2.2, h_barb + 1.0)
    flex_pos = ksl.FlexSpec(
        name="arm_pos",
        parent="male_rigid",
        against="female_socket",
        pivot_local=(x_root, y_mid, 0.0),
        axis_local=(0.0, 0.0, 1.0),
        length_mm=eff_L,
        thickness_mm=t_arm,
        target_clearance_mm=max(0.25, c),
        max_deflection_mm=max_def,
        label="clasp +Y compliant latch arm",
    )
    flex_neg = ksl.FlexSpec(
        name="arm_neg",
        parent="male_rigid",
        against="female_socket",
        pivot_local=(x_root, -y_mid, 0.0),
        axis_local=(0.0, 0.0, -1.0),
        length_mm=eff_L,
        thickness_mm=t_arm,
        target_clearance_mm=max(0.25, c),
        max_deflection_mm=max_def,
        label="clasp -Y compliant latch arm",
    )

    model = ksl.KinematicModel(
        name="compliant_snap_clasp",
        bodies={
            "female_socket": female_socket,
            "male_rigid": male_rigid,
            "arm_pos": arm_pos,
            "arm_neg": arm_neg,
        },
        pose_fn=pose,
        pairs=[
            ("male_rigid", "female_socket"),
            ("arm_pos", "female_socket"),
            ("arm_neg", "female_socket"),
        ],
        flex=[flex_pos, flex_neg],
        design_clearance_mm=c,
        notes="1-inch cosplay strap quick-release clasp with dual compliant PLA cantilever latch arms",
    )

    male_print = ml.ground(ml.union_all([male_rigid, arm_pos, arm_neg]))
    fem_print = ml.ground(female_socket)

    # --- 4. Anisotropic FDM Stress Cases ---
    # Realistic 20 N armor tug / out-of-plane pry load on the clasp male plate & webbing bar!
    sc_male_pry = ksl.StressCase(
        name="clasp_male_plate_pry",
        axis=(1.0, 0.0, 0.0),
        root="min",
        tip_load_n=p.pull_load_n,
        lever_mm=10.0,
        clamp_mm=6.0,
        tip_exclude_mm=2.0,
        step_mm=1.5,
        target_sf=2.5,
    )
    sc_fem_pry = ksl.StressCase(
        name="clasp_female_socket_pry",
        axis=(1.0, 0.0, 0.0),
        root="max",
        tip_load_n=p.pull_load_n,
        lever_mm=8.0,
        clamp_mm=5.0,
        tip_exclude_mm=2.0,
        step_mm=1.5,
        target_sf=2.5,
    )

    return _make_mech_primitive(
        name="compliant_snap_clasp",
        model=model,
        print_parts=[fem_print, male_print],
        stress=[(male_print, sc_male_pry), (fem_print, sc_fem_pry)],
        params=p.to_dict() | {"effective_arm_length_mm": round(eff_L, 3), "hw_eff_mm": round(hw_eff, 3)},
        is_pip=False,
    )


def build_detent_ratchet_wheel(params: Optional[Union[RatchetWheelParams, Dict[str, Any]]] = None) -> Any:
    """
    Build Family 3: **Print-In-Place Captive Detent Ratchet Gear Wheel** (`MechPrimitive`).

    Mechanical Architecture (True 2-Body Print-In-Place Assembly, `is_pip=True`):
      - `wheel`: sits flat at `Z=0` with a lower 45° double-bevel captive bearing race
        (`z = 0..race_h`), upper 12-tooth asymmetric sawtooth ratchet gear (`z = race_h..H`,
        stepped cleanly inward from the bearing race -> zero overhang!), and a central
        vertical Z-layer thumb-spin knob post (`z = 0..thumb_post_h`).
      - `housing_rigid` + `pawl_flex` (printed as 1 monolithic stator body at `Z=0`):
        outer finger-grip ring with matching 45° captive bearing track locking the wheel
        in both `+Z` and `-Z`, plus an integrated tangential compliant PLA cantilever pawl
        whose engaging tooth rises via a `pawl_overhang_deg` self-supporting ramp
        (`>= 45°` = zero floating regions in Bambu Studio CLI; `< 30°` triggers real overhang/floating!).
    """
    import manifold3d as mf
    from cosplaydad.cad import kinematic_stress as ksl
    from cosplaydad.cad.parts import mech_lego as ml

    if isinstance(params, dict):
        valid = {f.name for f in RatchetWheelParams.__dataclass_fields__.values()}
        p = RatchetWheelParams(**{k: v for k, v in params.items() if k in valid})
    else:
        p = params or RatchetWheelParams()

    c = float(p.clearance_mm)
    z_race = float(p.race_h_mm)
    z_top = z_race + float(p.teeth_h_mm)
    r_brg = float(p.wheel_r_bearing_mm)
    ilock = float(p.race_interlock_mm)

    # Captive 45° (or parameterized `retainer_angle_deg`) double-bevel bearing race profile (r, z):
    # `retainer_angle_deg` is slope angle from horizontal: 45° -> dz == dr (self-supporting);
    # 20° -> very shallow nearly-horizontal overhang (70° from vertical -> overhang failure!).
    ang_rad = math.radians(max(12.0, min(70.0, float(p.retainer_angle_deg))))
    dz_slope = min(0.42 * z_race, ilock * math.tan(ang_rad))
    z_mid = 0.5 * z_race
    z_s0 = max(0.45, z_mid - dz_slope)
    z_s1 = min(z_race - 0.45, z_mid + dz_slope)
    # Actual radial waist consistent with slope angle
    r_waist = r_brg - ilock

    # Wheel lower bearing body (revolved from r=0..r_brg with captive V-groove at z_mid)
    wheel_race_rz = [
        (0.0, 0.0),
        (r_brg, 0.0),
        (r_brg, z_s0),
        (r_waist, z_mid),
        (r_brg, z_s1),
        (r_brg, z_race),
        (0.0, z_race),
    ]
    wheel_lower = mf.Manifold.revolve(_cs_poly(wheel_race_rz), 128)

    # Wheel upper 12-tooth asymmetric ratchet gear (z = z_race..z_top)
    r_tip = min(float(p.tooth_tip_r_mm), r_brg - 0.4)
    r_root = max(p.thumb_post_r_mm + 2.0, r_tip - float(p.tooth_depth_mm))
    n_t = int(p.n_teeth)
    pitch = 2.0 * math.pi / n_t
    tooth_pts: List[Tuple[float, float]] = []
    # Tooth 0 valley centered at +Y (90 deg) so pawl at x=0, y=+r_tip sits in a valley at t=0!
    base_phase = math.pi / 2.0
    for k in range(n_t):
        th0 = base_phase + k * pitch
        # Asymmetric sawtooth: gentle climb (0..0.72 pitch), crisp return flank (0.72..1.0 pitch)
        th_valley = th0
        th_peak = th0 + 0.68 * pitch
        th_drop = th0 + 0.86 * pitch
        tooth_pts.append((r_root * math.cos(th_valley), r_root * math.sin(th_valley)))
        tooth_pts.append((r_tip * math.cos(th_peak), r_tip * math.sin(th_peak)))
        tooth_pts.append((r_root * math.cos(th_drop), r_root * math.sin(th_drop)))
    wheel_teeth = mf.Manifold.extrude(_cs_poly(tooth_pts), p.teeth_h_mm + 0.04).translate([0.0, 0.0, z_race - 0.02])

    # Central vertical Z-layer thumb-spin knob post (`z = 0..thumb_post_h`)
    r_post = min(float(p.thumb_post_r_mm), r_root - 1.5)
    thumb_post = _build_chamfered_pin(r_post, 0.0, float(p.thumb_post_h_mm), 45.0, segs=64)
    # Add subtle grip flutes on top of thumb post
    wheel = ml.union_all([wheel_lower, wheel_teeth, thumb_post])

    # --- Housing Rigid + Integrated Compliant PLA Pawl ---
    # Exact normal-offset captive bore around wheel_lower so radial & diagonal bearing gap == `c`!
    wheel_race_cs = _cs_poly([
        (0.0, -2.0), (r_brg, -2.0), (r_brg, z_s0), (r_waist, z_mid), (r_brg, z_s1), (r_brg, z_race + 2.0), (0.0, z_race + 2.0)
    ])
    bore_cs = wheel_race_cs.offset(c, mf.JoinType.Round, 2.0, 32) ^ _cs_poly([
        (0.0, -1.0), (r_brg + 6.0, -1.0), (r_brg + 6.0, z_race + 0.2), (0.0, z_race + 0.2)
    ])
    captive_bore = mf.Manifold.revolve(bore_cs, 128)

    r_out = max(float(p.housing_outer_r_mm), r_brg + c + p.pawl_thickness_mm + 6.0)
    housing_blank = ml.cyl_z(r_out, 0.0, z_top, segs=128)
    # Upper bore clears ratchet teeth + pawl sweep cleanly
    upper_bore = ml.cyl_z(r_brg + c + 0.5, z_race - 0.05, z_top + 1.0, segs=128)

    # Compliant PLA Pawl Geometry:
    # Tangent beam along X above the wheel (+Y side), rooted at x = -pawl_length_mm,
    # free tip at x = +3.0 mm, engaging tooth centered at x = 0.0 mm!
    y_beam_in = r_brg + c + 0.85
    y_beam_out = y_beam_in + p.pawl_thickness_mm
    x_pawl_root = -float(p.pawl_length_mm)
    x_pawl_free = 3.2
    slit = 0.9

    # Cut pocket in housing around the compliant pawl beam (free from x_pawl_root to x_pawl_free)
    outer_notch_extra = 4.6 if p.pawl_overhang_deg <= 5.0 else 0.0
    pawl_pocket = ml.box(
        x_pawl_root,
        x_pawl_free + 1.6,
        r_root - 1.0,
        y_beam_out + slit + 1.2 + outer_notch_extra,
        -1.0,
        z_top + 1.0,
    )
    # Ensure housing outer rim remains solid outside `y_beam_out + slit`!
    r_out_eff = max(
        r_out,
        math.hypot(max(abs(x_pawl_root), x_pawl_free + 1.6), y_beam_out + slit + 3.2 + outer_notch_extra),
    )
    if r_out_eff > r_out:
        housing_blank = ml.cyl_z(r_out_eff, 0.0, z_top, segs=128)

    # Also keep a slight flat relief tab or circular exterior grip ring
    housing_rigid = ml.cut_all(housing_blank, [captive_bore, upper_bore, pawl_pocket])

    # Pawl Beam (`z = 0..z_top`, anchored solidly at `x = x_pawl_root` into housing!)
    pawl_beam = ml.box(x_pawl_root - 1.0, x_pawl_free, y_beam_in, y_beam_out, 0.0, z_top)

    # Pawl Engaging Tooth Nose (at x = 0, protruding inward from y_beam_in to y_tip = r_root + c * sqrt(2)):
    # Crucially, below `z = z_race` it MUST clear `r_brg + c`, so it starts stepping inward from
    # `(y_beam_in, z_ramp_start)` to `(y_tip, z_ramp_end)` at angle `pawl_overhang_deg`!
    # - When `pawl_overhang_deg >= 45°`: clean 45° self-supporting underside chamfer -> 0 Bambu warnings!
    # - When `pawl_overhang_deg == 0°` (flawed R0 trap): unprintable floating downward release-hook
    #   cantilevered over pure open air inside the outer relief window -> triggers REAL Bambu CLI warning!
    y_tip = r_root + max(0.10, c) * math.sqrt(2.0)
    dr_tooth = max(0.4, (y_beam_in + 0.3) - y_tip)
    # Build tooth cross-section in (y, z) and extrude/taper in X!
    tooth_hw_base = dr_tooth * 0.85 + 0.6
    if p.pawl_overhang_deg <= 5.0:
        z_tooth_lo = z_race + 0.55
        nub_2d = _cs_poly([
            (0.0, y_tip),
            (tooth_hw_base, y_beam_in + 0.3),
            (-tooth_hw_base, y_beam_in + 0.3),
        ])
        tooth_upper = mf.Manifold.extrude(nub_2d, z_top - z_tooth_lo).translate([0.0, 0.0, z_tooth_lo])
        # Unprintable mid-air floating release hook projecting into the open outer relief window
        # (completely surrounded by air below z=4.6 mm -> guaranteed Bambu CLI floating-regions trigger!)
        hang_arm = ml.box(-3.0, 2.2, y_beam_out - 0.3, y_beam_out + 4.8, z_top - 1.8, z_top)
        hang_drop = ml.box(-2.4, 1.6, y_beam_out + 2.4, y_beam_out + 4.8, z_top - 4.4, z_top - 1.7)
        pawl_tooth = ml.union_all([tooth_upper, hang_arm, hang_drop])
    else:
        ov_rad = math.radians(max(15.0, min(70.0, float(p.pawl_overhang_deg))))
        # Construct 3D tooth via intersection of triangular XY prism and (Y, Z) 45° ramp prism!
        # In (Y, Z): at y = y_beam_in, z starts at `z_base = max(0.0, z_race + 0.30 - 0.5)`;
        # as y moves inward by `dy = y_beam_in - y`, z_floor(y) = z_race + 0.30 + dy * tan(ov_rad)
        # Wait: ensure at y = y_tip, z_floor(y_tip) < z_top - 1.2 so there's plenty of tooth contact height!
        z_start = z_race + 0.28
        dz_need = dr_tooth * math.tan(ov_rad)
        # If total teeth_h_mm is tight, clamp z_start downward ONLY outside `y > r_brg + c + 0.2`
        # Wait: at y = r_brg + c + 0.2, clearance to wheel race is still >= c + 0.2!
        # Let's compute exact z_at_tip:
        z_tip_bot = min(z_top - 1.4, z_start + dz_need)
        # Real slope achieved = atan2(z_tip_bot - z_start, dr_tooth).
        # Because `teeth_h_mm >= 4.6 mm` and `dr_tooth ~ 2.4 mm`, `z_start + 2.4 * tan(45°) = 7.08 < 9.0 - 1.4 = 7.6`,
        # so exact 45° slope fits with >= 1.9 mm full vertical tooth engagement!!
        nub_2d = _cs_poly([
            (0.0, y_tip),
            (tooth_hw_base, y_beam_in + 0.3),
            (-tooth_hw_base, y_beam_in + 0.3),
        ])
        nub_prism = mf.Manifold.extrude(nub_2d, z_top - z_start).translate([0.0, 0.0, z_start])
        # Intersect with YZ ramp block (extruded along X from -tooth_hw_base-1 to +tooth_hw_base+1)
        yz_ramp = _cs_poly([
            (y_beam_in + 0.5, z_start),
            (y_beam_in + 0.5, z_top + 0.2),
            (y_tip - 0.5, z_top + 0.2),
            (y_tip - 0.5, z_tip_bot),
            (y_beam_in, z_start),
        ])
        # Extrude yz_ramp along +X: draw in (y, z), extrude along Z, rotate to align X!
        # Simpler: rotate yz_ramp -> rotate([90,0,0]) maps (x_2d, y_2d, z_ext) -> (x_2d, -z_ext, y_2d).
        # Then rotate([0,0,90]) maps (y_2d_old, z_ext, z_old) -> (z_ext, y_2d_old, z_old)!
        x_span = 2.0 * (tooth_hw_base + 1.0)
        ramp_3d = (
            mf.Manifold.extrude(yz_ramp, x_span)
            .translate([0.0, 0.0, -0.5 * x_span])
            .rotate([90.0, 0.0, 0.0])
            .rotate([0.0, 0.0, 90.0])
        )
        pawl_tooth = nub_prism ^ ramp_3d

    pawl_flex = pawl_beam + pawl_tooth

    # --- Kinematic Model (2-click 21-pose rotation sweep + compliant pawl deflection) ---
    sweep_deg = float(p.clicks_per_sweep) * (360.0 / n_t)

    def pose(t: float) -> Dict[str, Any]:
        return {
            "housing_rigid": ksl.mat_identity(),
            "wheel": ksl.mat_rot((0.0, 0.0, 1.0), -sweep_deg * t, (0.0, 0.0, 0.0)),
        }

    flex_pawl = ksl.FlexSpec(
        name="pawl_flex",
        parent="housing_rigid",
        against="wheel",
        pivot_local=(x_pawl_root, 0.5 * (y_beam_in + y_beam_out), 0.0),
        axis_local=(0.0, 0.0, 1.0),
        length_mm=abs(x_pawl_root),
        thickness_mm=p.pawl_thickness_mm,
        target_clearance_mm=max(0.25, c),
        max_deflection_mm=max(2.6, p.tooth_depth_mm + 1.4),
        label="ratchet compliant PLA pawl",
    )

    model = ksl.KinematicModel(
        name="detent_ratchet_wheel",
        bodies={"housing_rigid": housing_rigid, "pawl_flex": pawl_flex, "wheel": wheel},
        pose_fn=pose,
        pairs=[("wheel", "housing_rigid"), ("wheel", "pawl_flex")],
        flex=[flex_pawl],
        design_clearance_mm=c,
        notes=f"Print-in-place captive 45-deg bearing ratchet wheel ({p.clicks_per_sweep} clicks / sweep)",
    )

    housing_print = ml.union_all([housing_rigid, pawl_flex])
    wheel_print = wheel

    # --- Anisotropic FDM Z-Layer Stress Case ---
    # Vertical central thumb-spin post rising above ratchet teeth (`phi = 90°` -> 18 MPa Z-layer adhesion!)
    sc_thumb = ksl.StressCase(
        name="ratchet_thumb_post_z_layer",
        axis=(0.0, 0.0, 1.0),
        root="min",
        tip_load_n=p.thumb_side_load_n,
        lever_mm=10.0,
        clamp_mm=z_top - 0.5,
        tip_exclude_mm=1.0,
        step_mm=0.8,
        target_sf=2.5,
    )

    return _make_mech_primitive(
        name="detent_ratchet_wheel",
        model=model,
        print_parts=[housing_print, wheel_print],
        stress=[(wheel_print, sc_thumb)],
        params=p.to_dict() | {"housing_outer_r_eff_mm": round(r_out_eff, 3), "total_h_mm": round(z_top, 3)},
        is_pip=True,
    )


# ==============================================================================
# Family Registry + Deliberately Flawed R0 Seeds
# ==============================================================================
FAMILY_BUILDERS: Dict[str, Callable[[Optional[Dict[str, Any]]], Any]] = {
    "twist_iris_shutter": build_twist_iris_shutter,
    "compliant_snap_clasp": build_compliant_snap_clasp,
    "detent_ratchet_wheel": build_detent_ratchet_wheel,
}


def default_nominal_spec(family: str, constraints: Optional[MechanismConstraints] = None) -> MechanismSpec:
    """Return a clean nominal starting spec for any of the 3 reference families."""
    fam = str(family).lower().strip()
    if fam == "twist_iris_shutter":
        return MechanismSpec(family=fam, params=IrisShutterParams().to_dict(), constraints=constraints or MechanismConstraints())
    if fam == "compliant_snap_clasp":
        return MechanismSpec(family=fam, params=SnapClaspParams().to_dict(), constraints=constraints or MechanismConstraints())
    if fam == "detent_ratchet_wheel":
        return MechanismSpec(family=fam, params=RatchetWheelParams().to_dict(), constraints=constraints or MechanismConstraints())
    raise ValueError(f"Unknown mechanism family {family!r}; expected one of {SUPPORTED_MECHANISM_FAMILIES}")


def default_flawed_r0_spec(family: str, constraints: Optional[MechanismConstraints] = None) -> MechanismSpec:
    """
    Return a deliberately FLAWED R0 seed for autonomous closed-loop convergence testing:
      - `twist_iris_shutter`: colliding gear backlash (-0.12 mm), colliding/fuse-risk cam clearance (0.06 mm),
        weak Z-layer cam pin (1.15 mm radius -> SF < 1.0).
      - `compliant_snap_clasp`: >4.5% over-strained short thick spring arms (L=11.5 mm, t=2.5 mm, barb=1.65 mm),
        fuse-risk guide clearance (0.09 mm), thin pry-weak plate (2.1 mm -> SF < 1.5).
      - `detent_ratchet_wheel`: colliding/fuse-risk bearing & tooth clearance (0.06 mm), >4.5% over-strained
        short thick pawl (L=11.0 mm, t=2.4 mm, tooth_depth=1.55 mm), weak Z-layer thumb post (r=2.9 mm),
        AND flat 0-deg unsupported pawl overhang + shallow 22-deg captive race (triggers real Bambu CLI warning!).
    """
    fam = str(family).lower().strip()
    c = constraints or MechanismConstraints()
    if fam == "twist_iris_shutter":
        p = IrisShutterParams(
            clearance_mm=0.06,
            gear_backlash_mm=-0.12,
            pin_r_mm=1.15,
            pinion_axle_r_mm=1.6,
        )
        return MechanismSpec(
            family=fam,
            name="twist_iris_shutter",
            params=p.to_dict(),
            constraints=c,
            metadata={"seed_kind": "flawed_r0", "injected_defects": ["gear_collision", "cam_fuse_risk", "z_layer_weak_pin"]},
        )
    if fam == "compliant_snap_clasp":
        p = SnapClaspParams(
            clearance_mm=0.09,
            plate_t_mm=2.1,
            arm_length_mm=11.5,
            arm_thickness_mm=2.5,
            barb_height_mm=1.65,
        )
        return MechanismSpec(
            family=fam,
            name="compliant_snap_clasp",
            params=p.to_dict(),
            constraints=c,
            metadata={"seed_kind": "flawed_r0", "injected_defects": ["flexure_overstrain_gt4pct", "guide_fuse_risk", "weak_pry_plate"]},
        )
    if fam == "detent_ratchet_wheel":
        p = RatchetWheelParams(
            clearance_mm=0.06,
            pawl_length_mm=11.0,
            pawl_thickness_mm=2.4,
            tooth_depth_mm=1.55,
            pawl_overhang_deg=0.0,
            retainer_angle_deg=22.0,
            thumb_post_r_mm=2.4,
        )
        return MechanismSpec(
            family=fam,
            name="detent_ratchet_wheel",
            params=p.to_dict(),
            constraints=c,
            metadata={
                "seed_kind": "flawed_r0",
                "injected_defects": ["pip_fuse_risk", "pawl_overstrain_gt4pct", "z_layer_weak_thumb_post", "floating_pawl_overhang"],
            },
        )
    raise ValueError(f"Unknown mechanism family {family!r}; expected one of {SUPPORTED_MECHANISM_FAMILIES}")


# ==============================================================================
# Dual-Bed Native `.3mf` Packer + Real Bambu Studio CLI Gate
# ==============================================================================
def _measure_mesh_overhang_gt52(m: Any) -> float:
    """Compute percentage of non-bed surface area overhanging >52 deg from vertical."""
    import numpy as np
    from cosplaydad.cad import kinematic_stress as ksl

    tm = ksl.manifold_to_trimesh(m)
    v = tm.vertices
    zmin = float(v[:, 2].min())
    fv = v[tm.faces]
    oh_mask = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_area = float(tm.area_faces[oh_mask].sum())
    return round(100.0 * oh_area / max(float(tm.area_faces.sum()), 1e-6), 2)


def pack_and_slice_mechanism_kits(
    prim: Any,
    out_dir: Path,
    stem: str,
    *,
    printers: Sequence[str] = ("P2S", "A1M"),
    run_slicer: bool = True,
    slicer_timeout_s: int = 120,
    color: str = "#8A734D",
) -> Dict[str, Any]:
    """
    Export watertight STL(s) for `prim`, pack verified native Bambu `.3mf` kits for
    BOTH P2S (`0.20mm Standard @BBL P2S`) and A1 Mini (`0.20mm Standard @BBL A1M`),
    audit every `.3mf` with `plate_audit`, and slice in real Bambu Studio CLI under
    `acquire_bambu_cli_lock()`!
    """
    from cosplaydad.cad import gcode_telemetry as gt
    from cosplaydad.cad import kit_packer as kp
    from cosplaydad.cad import plate_audit
    from cosplaydad.cad.stl_io import export_watertight_stl

    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    safe_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", str(stem))[:48]
    stl_dir = out_p / "stls"
    stl_dir.mkdir(parents=True, exist_ok=True)

    # Export combined reference STL (for quick inspection) AND per-part STLs (for clickable .3mf objects)
    combined_stl = out_p / f"{safe_stem}.stl"
    export_watertight_stl(prim.plate(), combined_stl, keep_largest_island=False, ground_z=True, center_xy=True)

    items_for_pack: List[Dict[str, Any]] = []
    if prim.is_pip:
        # Print-in-place captive assembly stays together as one nested PIP object on the bed
        bb = prim.plate().bounding_box()
        items_for_pack.append({
            "name": f"{safe_stem}_PIP",
            "stl": str(combined_stl),
            "w": float(bb[3] - bb[0]),
            "d": float(bb[4] - bb[1]),
            "h": float(bb[5] - bb[2]),
            "brim": 0.0,
            "overrides": dict(kp.ZERO_SUPPORT_OVERRIDES),
        })
    else:
        for idx, part_m in enumerate(prim.print_parts):
            p_stl = stl_dir / f"{safe_stem}_part_{idx + 1:02d}.stl"
            export_watertight_stl(part_m, p_stl, keep_largest_island=False, ground_z=True, center_xy=True)
            bb = part_m.bounding_box()
            items_for_pack.append({
                "name": f"{safe_stem}_P{idx + 1:02d}",
                "stl": str(p_stl),
                "w": float(bb[3] - bb[0]),
                "d": float(bb[4] - bb[1]),
                "h": float(bb[5] - bb[2]),
                "brim": 0.0,
                "overrides": dict(kp.ZERO_SUPPORT_OVERRIDES),
            })

    kits: Dict[str, Any] = {}
    all_ok = True
    any_floating_warn = False

    for pk in printers:
        if pk not in kp.PRINTERS:
            continue
        pr = kp.PRINTERS[pk]
        try:
            plates = kp.shelf_pack(items_for_pack, pr, gap_mm=4.5)
        except ValueError as exc:
            kits[pk] = {
                "printer": pk,
                "fits_bed": False,
                "error": str(exc),
                "passed": False,
            }
            all_ok = False
            continue

        tmf_path = out_p / f"{safe_stem}_{pk}.3mf"
        kp.pack_kit_3mf(plates, pr, tmf_path, f"{safe_stem}_{pk}", color=color)

        # Read & verify standard Bambu preset metadata
        p_info = kp.read_3mf_printer(tmf_path)
        preset = str(p_info.get("print_settings_id") or "")
        preset_ok = preset in STANDARD_BAMBU_PRESETS

        # Plate audit (allow_pip=True ONLY for true PIP mechanisms!)
        import contextlib as _cl
        import io as _io

        with _cl.redirect_stdout(_io.StringIO()):
            pa_rep = plate_audit.audit_3mf(tmf_path, allow_pip=bool(prim.is_pip), render_3d=False)
        pa_ok = bool(pa_rep.get("passed"))

        # Real Bambu Studio CLI slice (`gcode_telemetry.slice_3mf` acquires `acquire_bambu_cli_lock`!)
        slicer_rep: Dict[str, Any] = {"skipped": True, "ok": True, "warnings": []}
        if run_slicer:
            try:
                sl = gt.slice_3mf(
                    tmf_path,
                    bed_mm=pr.bed[:2],
                    plate=0,
                    timeout=int(slicer_timeout_s),
                    retries=1,
                )
                warns = [w.get("warning_message", str(w)) for w in (sl.get("warnings") or [])]
                totals = sl.get("totals") or {}
                sup_g = float(totals.get("support_g", 0.0))
                if any("floating" in str(w).lower() or "overhang" in str(w).lower() for w in warns):
                    any_floating_warn = True
                slicer_rep = {
                    "skipped": False,
                    "ok": bool(sl.get("ok")) and len(warns) == 0 and sup_g <= 0.01,
                    "return_code": sl.get("return_code"),
                    "warnings": warns,
                    "warning_count": len(warns),
                    "plates": len(sl.get("plates") or []),
                    "print_time_min": totals.get("print_time_min", 0.0),
                    "filament_g": totals.get("filament_g", 0.0),
                    "support_g": sup_g,
                    "support_pct": totals.get("support_pct", 0.0),
                    "slice_wall_s": sl.get("slice_wall_s", 0.0),
                }
            except Exception as exc:
                slicer_rep = {
                    "skipped": False,
                    "ok": False,
                    "error": str(exc),
                    "warnings": [f"SLICER_EXC: {exc}"],
                    "warning_count": 1,
                }

        kit_pass = bool(preset_ok and pa_ok and len(plates) == 1 and slicer_rep.get("ok", False))
        if not kit_pass:
            all_ok = False
        kits[pk] = {
            "printer": pk,
            "fits_bed": True,
            "single_plate": len(plates) == 1,
            "plates": len(plates),
            "3mf": str(tmf_path),
            "preset": preset,
            "preset_ok": preset_ok,
            "plate_audit_passed": pa_ok,
            "plate_audit_failures": list(pa_rep.get("failures") or []),
            "slicer": slicer_rep,
            "passed": kit_pass,
        }

    return {
        "combined_stl": str(combined_stl),
        "is_pip": bool(prim.is_pip),
        "part_count": len(items_for_pack),
        "kits": kits,
        "any_floating_warning": any_floating_warn,
        "all_printers_passed": all_ok and len(kits) == len([pk for pk in printers if pk in kp.PRINTERS]),
    }


# ==============================================================================
# Deterministic Physics-Driven Auto-Repair Mutator
# ==============================================================================
class MechanismAutoMutator:
    """
    Deterministic, physics-driven parameter mutator for closed-loop AutoLab repair.

    Reads exact structured failure diagnostics from `MechanismRoundEvaluation` and
    computes closed-form / bounded feedback parameter updates (NEVER blind random noise):
      - `COLLISION` / `FUSE_RISK`  -> widens clearance/backlash directly toward Goldilocks target
      - `RATTLE_TOO_LOOSE`         -> tightens clearance/backlash back into `[0.25, 0.45]` mm
      - `FLEXURE_OVERSTRAIN`       -> applies Euler-Bernoulli scaling `eps = 1.5 * t * delta / L^2`
                                      to thin beam `t`, lengthen `L`, and trim excessive barb/tooth depth
      - `WEAK_STRUCTURAL_NECK`     -> applies section modulus scaling (`r^3` or `b*h^2`) to thicken
                                      weak Z-layer pins/posts or load-bearing plates
      - `EXCESSIVE_OVERHANG` /
        `BAMBU_FLOATING_REGIONS`   -> raises overhang / captive-race chamfer angles to `>= 45°`
      - `OVERSIZE_FOR_A1M/P2S`     -> scales outer dimensions proportionally to fit bed envelope
    """

    def mutate(
        self,
        spec: MechanismSpec,
        ev: MechanismRoundEvaluation,
        next_round_idx: int,
    ) -> Tuple[MechanismSpec, MutationStep]:
        fam = spec.family
        c = spec.constraints
        p_old = dict(spec.params)
        p_new = dict(spec.params)
        rationales: List[str] = []

        # Collect pair clearance diagnostics
        pairs = list((ev.kinematic or {}).get("pairs") or [])
        gear_pair = next((pr for pr in pairs if "drive_pinion|actuator_ring" in pr["pair"]), None)
        non_gear_pairs = [pr for pr in pairs if pr is not gear_pair]

        # ------------------------------------------------------------------
        # 1. Clearance & Gear Backlash Repair (Collision / Fuse / Slop)
        # ------------------------------------------------------------------
        if gear_pair is not None and "gear_backlash_mm" in p_new:
            gd = float(gear_pair.get("d_min_mm", -1.0))
            gvol = float(gear_pair.get("max_interference_mm3", 0.0))
            cur_bl = float(p_new["gear_backlash_mm"])
            if gvol > 1e-4 or gd < c.min_clearance_mm:
                if cur_bl < c.target_clearance_mm:
                    new_bl = round(c.target_clearance_mm + 0.02, 3)
                else:
                    deficit = max(0.04, c.target_clearance_mm - max(0.0, gd))
                    new_bl = round(min(0.50, cur_bl + deficit), 3)
                p_new["gear_backlash_mm"] = new_bl
                rationales.append(
                    f"Gear mesh `{gear_pair['pair']}` had vol={gvol:.3f} mm^3, d_min={gd:.3f} mm -> "
                    f"raised `gear_backlash_mm` {cur_bl:.3f} -> {new_bl:.3f} mm"
                )
            elif gd > c.max_clearance_mm:
                excess = gd - c.target_clearance_mm
                new_bl = round(max(0.24, cur_bl - 0.75 * excess), 3)
                p_new["gear_backlash_mm"] = new_bl
                rationales.append(
                    f"Gear mesh too loose (d_min={gd:.3f} mm > {c.max_clearance_mm}) -> "
                    f"tightened `gear_backlash_mm` {cur_bl:.3f} -> {new_bl:.3f} mm"
                )

        if "clearance_mm" in p_new and non_gear_pairs:
            cur_cl = float(p_new["clearance_mm"])
            worst_d = min(float(pr.get("d_min_mm", -1.0)) for pr in non_gear_pairs)
            max_vol = max(float(pr.get("max_interference_mm3", 0.0)) for pr in non_gear_pairs)
            # Only look at rigid/mating pairs for rattle ceiling (flex pair can sit open in valley)
            rigid_ds = [float(pr.get("d_min_mm", 0.0)) for pr in non_gear_pairs if not pr.get("flex_pair")]
            max_rigid_d = max(rigid_ds) if rigid_ds else worst_d
            if max_vol > 1e-4 or worst_d < c.min_clearance_mm:
                if cur_cl < c.target_clearance_mm:
                    new_cl = round(c.target_clearance_mm, 3)
                else:
                    deficit = max(0.03, c.target_clearance_mm - max(0.0, worst_d))
                    new_cl = round(min(0.46, cur_cl + deficit), 3)
                p_new["clearance_mm"] = new_cl
                rationales.append(
                    f"Running clearance too tight/colliding (d_min={worst_d:.3f} mm, vol={max_vol:.3f} mm^3) -> "
                    f"adjusted `clearance_mm` {cur_cl:.3f} -> {new_cl:.3f} mm (Goldilocks target)"
                )
            elif max_rigid_d > c.max_clearance_mm:
                excess = max_rigid_d - c.target_clearance_mm
                new_cl = round(max(0.24, cur_cl - 0.75 * excess), 3)
                p_new["clearance_mm"] = new_cl
                rationales.append(
                    f"Running clearance too loose (d_min={max_rigid_d:.3f} mm > {c.max_clearance_mm}) -> "
                    f"tightened `clearance_mm` {cur_cl:.3f} -> {new_cl:.3f} mm"
                )

        # ------------------------------------------------------------------
        # 2. Compliant PLA Flexure Strain Repair (Euler-Bernoulli Closed-Form)
        # ------------------------------------------------------------------
        bad_flex = [fl for fl in (ev.flexures or []) if (not fl.get("strain_pass")) or fl.get("bottomed_out")]
        if bad_flex:
            worst_fl = max(bad_flex, key=lambda f: float(f.get("peak_strain_pct", 0.0)))
            eps_pct = max(0.1, float(worst_fl.get("peak_strain_pct", 3.0)))
            ratio_needed = eps_pct / max(0.5, c.target_strain_pct)  # e.g., 4.8 / 1.35 = 3.55x reduction needed

            if fam == "compliant_snap_clasp":
                t_old = float(p_new["arm_thickness_mm"])
                L_old = float(p_new["arm_length_mm"])
                b_old = float(p_new["barb_height_mm"])
                # Split strain reduction cleanly across t (~1.45-1.55 mm FDM 3-4 wall sweet spot),
                # barb_height (~1.05 mm crisp click), and L (~sqrt of residual factor)!
                t_new = round(max(1.40, min(t_old, 1.55)), 3)
                b_new = round(max(0.95, min(b_old, 1.05)), 3)
                achieved = (t_old / t_new) * (b_old / b_new)
                rem = max(1.0, ratio_needed / max(achieved, 1e-6))
                L_new = round(min(28.0, max(L_old + 1.5, L_old * math.sqrt(rem) * 1.06)), 2)
                p_new["arm_thickness_mm"] = t_new
                p_new["barb_height_mm"] = b_new
                p_new["arm_length_mm"] = L_new
                rationales.append(
                    f"Clasp flexure strain {eps_pct:.2f}% >= {c.max_strain_pct}% (ratio {ratio_needed:.2f}x) -> "
                    f"arm_t {t_old}->{t_new} mm, barb_h {b_old}->{b_new} mm, arm_L {L_old}->{L_new} mm"
                )
            elif fam == "detent_ratchet_wheel":
                t_old = float(p_new["pawl_thickness_mm"])
                L_old = float(p_new["pawl_length_mm"])
                d_old = float(p_new["tooth_depth_mm"])
                t_new = round(max(1.35, min(t_old, 1.45)), 3)
                d_new = round(max(0.90, min(d_old, 1.05)), 3)
                achieved = (t_old / t_new) * (d_old / d_new)
                rem = max(1.0, ratio_needed / max(achieved, 1e-6))
                L_new = round(min(25.0, max(L_old + 1.5, L_old * math.sqrt(rem) * 1.08)), 2)
                p_new["pawl_thickness_mm"] = t_new
                p_new["tooth_depth_mm"] = d_new
                p_new["pawl_length_mm"] = L_new
                rationales.append(
                    f"Ratchet pawl strain {eps_pct:.2f}% >= {c.max_strain_pct}% (ratio {ratio_needed:.2f}x) -> "
                    f"pawl_t {t_old}->{t_new} mm, tooth_depth {d_old}->{d_new} mm, pawl_L {L_old}->{L_new} mm"
                )

        # ------------------------------------------------------------------
        # 3. Anisotropic FDM Z-Layer / Cantilever Stress Repair (SF >= target)
        # ------------------------------------------------------------------
        for sr in ev.stress or []:
            sf = float(sr.get("min_sf") or 0.0)
            if sf >= c.target_safety_factor:
                continue
            scale_z = c.target_safety_factor / max(sf, 0.05)
            cname = str(sr.get("case") or "")
            if fam == "twist_iris_shutter":
                if "cam_pin" in cname and "pin_r_mm" in p_new:
                    r_old = float(p_new["pin_r_mm"])
                    # Circular section modulus Z ~ r^3 -> r_new = r_old * (scale_z)^(1/3)
                    r_new = round(min(3.4, max(r_old + 0.35, r_old * (scale_z ** (1.0 / 3.0)) * 1.12)), 2)
                    p_new["pin_r_mm"] = r_new
                    rationales.append(
                        f"Z-layer cam pin SF={sf:.2f} < {c.target_safety_factor} -> "
                        f"thickened `pin_r_mm` {r_old} -> {r_new} mm (Z ~ r^3)"
                    )
                elif "axle" in cname and "pinion_axle_r_mm" in p_new:
                    r_old = float(p_new["pinion_axle_r_mm"])
                    r_new = round(min(5.2, max(r_old + 0.4, r_old * (scale_z ** (1.0 / 3.0)) * 1.12)), 2)
                    p_new["pinion_axle_r_mm"] = r_new
                    rationales.append(
                        f"Z-layer pinion axle SF={sf:.2f} < {c.target_safety_factor} -> "
                        f"thickened `pinion_axle_r_mm` {r_old} -> {r_new} mm (Z ~ r^3)"
                    )
            elif fam == "compliant_snap_clasp":
                if "plate_t_mm" in p_new:
                    t_old = float(p_new["plate_t_mm"])
                    # Bending about flat axis Z ~ b * t^2 -> t_new = t_old * sqrt(scale_z)
                    t_new = round(min(9.0, max(t_old + 0.8, t_old * math.sqrt(scale_z) * 1.15)), 2)
                    if t_new > float(p_new["plate_t_mm"]):
                        p_new["plate_t_mm"] = t_new
                        rationales.append(
                            f"Clasp plate `{cname}` SF={sf:.2f} < {c.target_safety_factor} -> "
                            f"thickened `plate_t_mm` {t_old} -> {t_new} mm (Z ~ t^2)"
                        )
            elif fam == "detent_ratchet_wheel":
                if "thumb_post_r_mm" in p_new:
                    r_old = float(p_new["thumb_post_r_mm"])
                    r_new = round(min(10.5, max(r_old + 0.8, r_old * (scale_z ** (1.0 / 3.0)) * 1.15)), 2)
                    p_new["thumb_post_r_mm"] = r_new
                    rationales.append(
                        f"Z-layer thumb post SF={sf:.2f} < {c.target_safety_factor} -> "
                        f"thickened `thumb_post_r_mm` {r_old} -> {r_new} mm (Z ~ r^3)"
                    )
            else:
                # Generic custom-family structural thickening fallback
                for k_th in ("wall_t_mm", "plate_t_mm", "pin_r_mm", "axle_r_mm", "thickness_mm"):
                    if k_th in p_new:
                        v_old = float(p_new[k_th])
                        v_new = round(v_old * max(1.15, math.sqrt(scale_z) * 1.10), 2)
                        p_new[k_th] = v_new
                        rationales.append(
                            f"Generic structural neck SF={sf:.2f} < {c.target_safety_factor} -> "
                            f"thickened `{k_th}` {v_old} -> {v_new} mm"
                        )
                        break

        # Generic custom-family flexure fallback (when fam is user-registered)
        if bad_flex and fam not in ("compliant_snap_clasp", "detent_ratchet_wheel"):
            worst_fl = max(bad_flex, key=lambda f: float(f.get("peak_strain_pct", 0.0)))
            eps_pct = max(0.1, float(worst_fl.get("peak_strain_pct", 3.0)))
            ratio_needed = eps_pct / max(0.5, c.target_strain_pct)
            for k_len in ("beam_length_mm", "arm_length_mm", "pawl_length_mm", "flex_length_mm"):
                if k_len in p_new:
                    l_old = float(p_new[k_len])
                    l_new = round(l_old * math.sqrt(max(1.1, ratio_needed)) * 1.08, 2)
                    p_new[k_len] = l_new
                    rationales.append(f"Generic flexure strain {eps_pct:.2f}% -> lengthened `{k_len}` {l_old}->{l_new} mm")
                    break
            for k_t in ("beam_thickness_mm", "arm_thickness_mm", "pawl_thickness_mm", "flex_thickness_mm"):
                if k_t in p_new and float(p_new[k_t]) > 1.50:
                    t_old = float(p_new[k_t])
                    t_new = round(max(1.40, t_old * 0.80), 3)
                    p_new[k_t] = t_new
                    rationales.append(f"Generic flexure strain {eps_pct:.2f}% -> thinned `{k_t}` {t_old}->{t_new} mm")
                    break

        # ------------------------------------------------------------------
        # 4. Overhang / Bambu Floating-Region Auto-Repair
        # ------------------------------------------------------------------
        oh_fail = any(
            code.startswith(("EXCESSIVE_OVERHANG", "BAMBU_FLOATING", "BAMBU_SLICER", "PLATE_AUDIT_OVERHANG"))
            for code in ev.failures
        )
        oh_pct = float((ev.printability or {}).get("overhang_pct_gt52") or 0.0)
        if oh_fail or oh_pct > c.max_overhang_gt52_pct:
            for k_ang in ("pawl_overhang_deg", "retainer_angle_deg", "retainer_chamfer_deg", "socket_chamfer_deg"):
                if k_ang in p_new and float(p_new[k_ang]) < 45.0:
                    old_a = float(p_new[k_ang])
                    p_new[k_ang] = 45.0
                    rationales.append(
                        f"Overhang/floating trigger (oh={oh_pct:.1f}%) -> raised `{k_ang}` {old_a:.1f}° -> 45.0° (self-supporting)"
                    )
            if fam == "detent_ratchet_wheel" and float(p_new.get("race_h_mm", 4.4)) < 4.2:
                p_new["race_h_mm"] = 4.4
                rationales.append("Ensured captive race height >= 4.4 mm for clean 45° double-bevel printability")

        # ------------------------------------------------------------------
        # 5. Dual-Bed Fit Repair (A1 Mini 180 mm / P2S 256 mm)
        # ------------------------------------------------------------------
        if any("OVERSIZE_FOR_A1M" in f or "OVERSIZE_FOR_P2S" in f for f in ev.failures):
            if "housing_outer_r_mm" in p_new:
                old_r = float(p_new["housing_outer_r_mm"])
                p_new["housing_outer_r_mm"] = round(old_r * 0.88, 2)
                rationales.append(f"Bed oversize -> scaled `housing_outer_r_mm` {old_r} -> {p_new['housing_outer_r_mm']}")
            if "gear_module_mm" in p_new:
                old_m = float(p_new["gear_module_mm"])
                p_new["gear_module_mm"] = round(max(1.4, old_m * 0.88), 2)
                rationales.append(f"Bed oversize -> scaled `gear_module_mm` {old_m} -> {p_new['gear_module_mm']}")

        deltas: Dict[str, Dict[str, Any]] = {}
        for k in sorted(set(p_old) | set(p_new)):
            if p_old.get(k) != p_new.get(k):
                deltas[k] = {"before": p_old.get(k), "after": p_new.get(k)}

        next_spec = MechanismSpec(
            family=spec.family,
            name=spec.name,
            params=p_new,
            constraints=copy.deepcopy(spec.constraints),
            metadata={**dict(spec.metadata), "mutated_from_round": ev.round_idx},
        )
        step = MutationStep(
            from_round=ev.round_idx,
            to_round=next_round_idx,
            trigger_failures=list(ev.failures),
            param_deltas=deltas,
            rationales=rationales,
        )
        return next_spec, step


# ==============================================================================
# Closed-Loop AutoLab Mechanism Runner (`MechanismAutoLabRunner`)
# ==============================================================================
class MechanismAutoLabRunner:
    """
    Closed-loop AutoLab `domain="mechanism"` synthesis, verification & repair engine.

    Supports both the 3 built-in reference families (`twist_iris_shutter`,
    `compliant_snap_clasp`, `detent_ratchet_wheel`) and arbitrary custom parametric
    builders registered via `.register_family(name, builder_fn)`.
    """

    def __init__(
        self,
        *,
        mutator: Optional[MechanismAutoMutator] = None,
        extra_builders: Optional[Dict[str, Callable[[Dict[str, Any]], Any]]] = None,
        heartbeat_fn: Optional[Callable[[str, str], None]] = None,
    ) -> None:
        self.mutator = mutator or MechanismAutoMutator()
        self._builders: Dict[str, Callable[[Any], Any]] = dict(FAMILY_BUILDERS)
        if extra_builders:
            for k, fn in extra_builders.items():
                self._builders[str(k).lower().strip()] = fn
        self.heartbeat_fn = heartbeat_fn

    def register_family(self, family: str, builder: Callable[[Dict[str, Any]], Any]) -> None:
        assert_public_ip_and_brand_clean(family)
        self._builders[str(family).lower().strip()] = builder

    def build_primitive(self, spec: MechanismSpec) -> Any:
        fam = spec.family.lower().strip()
        if fam not in self._builders:
            raise ValueError(f"Unregistered mechanism family {fam!r}; available={sorted(self._builders)}")
        return self._builders[fam](dict(spec.params))

    def _hb(self, stage: str, msg: str) -> None:
        if self.heartbeat_fn is not None:
            try:
                self.heartbeat_fn(stage, msg)
            except Exception:
                pass

    def evaluate_candidate(
        self,
        spec: MechanismSpec,
        round_dir: Path,
        *,
        round_idx: int = 0,
        run_slicer: bool = True,
        run_ferrari: bool = True,
        slicer_timeout_s: int = 120,
        with_witness: bool = True,
    ) -> Tuple[MechanismRoundEvaluation, Any]:
        """Build, kinematically sweep, stress-check, pack dual-bed `.3mf`s, and slice one round."""
        from cosplaydad.cad import kinematic_stress as ksl
        from cosplaydad.labs.autolab.ferrari_verifiers import get_default_registry

        t0 = time.time()
        rdir = Path(round_dir)
        rdir.mkdir(parents=True, exist_ok=True)
        rid = f"R{round_idx}"
        c = spec.constraints
        failures: List[str] = []
        warnings: List[str] = []

        self._hb(f"{spec.name}_{rid}", f"Building geometry & running {c.n_poses}-pose sweep")
        prim = self.build_primitive(spec)

        # 1. Watertight Topology Gate
        plate_m = prim.plate()
        topo = ksl.topology_report(plate_m, expected_bodies=prim.expected_bodies)
        if not topo["watertight_pass"]:
            failures.append(f"TOPOLOGY_FAIL: sig={topo['signature']} expected_bodies={prim.expected_bodies}")

        # 2. 21-Pose Kinematic Clearance Sweep + Compliant Flexure Solver
        sweep = ksl.sweep_kinematic_envelope(prim.model, n_poses=max(21, int(c.n_poses)), with_witness=with_witness)
        if not sweep["collision_free"]:
            failures.append(
                f"KINEMATIC_COLLISION: total_interference={sweep['total_interference_mm3']:.4f} mm^3 "
                f"across {sweep['n_poses']} poses"
            )
        for pr in sweep["pairs"]:
            d_min = float(pr["d_min_mm"])
            if pr["max_interference_mm3"] > ksl.COLLISION_TOL_MM3 or d_min < 0.0:
                failures.append(
                    f"PAIR_COLLISION: {pr['pair']} max_vol={pr['max_interference_mm3']:.4f} mm^3 at t={pr['worst_t']}"
                )
            elif d_min < c.min_clearance_mm:
                failures.append(
                    f"FUSE_RISK: {pr['pair']} d_min={d_min:.4f} mm < {c.min_clearance_mm:.2f} mm"
                )
            elif (not pr["flex_pair"]) and d_min > c.max_clearance_mm:
                failures.append(
                    f"RATTLE_TOO_LOOSE: {pr['pair']} d_min={d_min:.4f} mm > {c.max_clearance_mm:.2f} mm"
                )
            elif not (c.goldilocks_lo_mm <= d_min <= c.goldilocks_hi_mm) and not pr["flex_pair"]:
                warnings.append(
                    f"MARGINAL_CLEARANCE: {pr['pair']} d_min={d_min:.4f} mm (Goldilocks {c.goldilocks_lo_mm}-{c.goldilocks_hi_mm} mm)"
                )

        flexures = list(sweep.get("flex") or [])
        for fl in flexures:
            if fl.get("bottomed_out"):
                failures.append(
                    f"FLEXURE_BOTTOMED_OUT: {fl['name']} max_def={fl['max_deflection_mm']} mm"
                )
            if float(fl.get("peak_strain_pct", 0.0)) >= c.max_strain_pct or not fl.get("strain_pass", False):
                failures.append(
                    f"FLEXURE_OVERSTRAIN: {fl['name']} peak_strain={fl['peak_strain_pct']}% >= {c.max_strain_pct}%"
                )

        # 3. Anisotropic FDM Z-Layer & Cantilever Stress Solver
        stress_reports: List[Dict[str, Any]] = []
        for member_m, scase in prim.stress:
            sres = ksl.solve_cantilever_stress(member_m, scase)
            sug = ksl.suggest_reinforcement(member_m, scase, sres) if sres.get("ok") else {"suggestions": []}
            rec = {
                "case": sres.get("case"),
                "ok": bool(sres.get("ok")),
                "governing_mode": sres.get("governing_mode"),
                "phi_deg_from_bed": sres.get("phi_deg_from_bed"),
                "sigma_allow_mpa": sres.get("sigma_allow_mpa"),
                "min_sf": sres.get("min_sf"),
                "target_sf": c.min_safety_factor,
                "weakest_neck": sres.get("weakest_neck"),
                "top_reinforcement": (sug.get("suggestions") or [None])[0],
            }
            stress_reports.append(rec)
            if not sres.get("ok"):
                failures.append(f"STRESS_SOLVER_FAIL: {scase.name}")
            elif float(sres.get("min_sf") or 0.0) < c.min_safety_factor:
                failures.append(
                    f"WEAK_STRUCTURAL_NECK: {scase.name} SF={sres['min_sf']} < {c.min_safety_factor} "
                    f"({sres.get('governing_mode')})"
                )

        # 4. Printability Overhang & Bed-Envelope Check
        oh_pct = _measure_mesh_overhang_gt52(plate_m)
        bb = plate_m.bounding_box()
        dims_mm = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]
        if oh_pct > c.max_overhang_gt52_pct:
            failures.append(f"EXCESSIVE_OVERHANG: {oh_pct:.1f}% > {c.max_overhang_gt52_pct:.1f}%")
        if dims_mm[0] > c.max_a1m_xy_mm or dims_mm[1] > c.max_a1m_xy_mm:
            failures.append(f"OVERSIZE_FOR_A1M: plate_xy={dims_mm[:2]} mm > {c.max_a1m_xy_mm} mm")
        if dims_mm[0] > c.max_p2s_xy_mm or dims_mm[1] > c.max_p2s_xy_mm:
            failures.append(f"OVERSIZE_FOR_P2S: plate_xy={dims_mm[:2]} mm > {c.max_p2s_xy_mm} mm")

        printability = {
            "dims_mm": dims_mm,
            "overhang_pct_gt52": oh_pct,
            "is_pip": bool(prim.is_pip),
            "expected_bodies": prim.expected_bodies,
            "fits_a1m": dims_mm[0] <= c.max_a1m_xy_mm and dims_mm[1] <= c.max_a1m_xy_mm,
            "fits_p2s": dims_mm[0] <= c.max_p2s_xy_mm and dims_mm[1] <= c.max_p2s_xy_mm,
        }

        # 5. Dual-Bed `.3mf` Kit Packing + Real Bambu Studio CLI Gate
        artifacts: Dict[str, str] = {}
        bambu_rep: Dict[str, Any] = {"skipped": True, "all_printers_passed": False}
        if topo["watertight_pass"]:
            self._hb(f"{spec.name}_{rid}", f"Packing P2S+A1M .3mfs (run_slicer={run_slicer})")
            bambu_rep = pack_and_slice_mechanism_kits(
                prim,
                rdir / "kits",
                f"{spec.name}_{rid}",
                printers=c.printers,
                run_slicer=run_slicer,
                slicer_timeout_s=slicer_timeout_s,
            )
            artifacts["combined_stl"] = bambu_rep["combined_stl"]
            for pk, kinfo in (bambu_rep.get("kits") or {}).items():
                if kinfo.get("3mf"):
                    artifacts[f"3mf_{pk.lower()}"] = str(kinfo["3mf"])
                if not kinfo.get("fits_bed", False):
                    failures.append(f"OVERSIZE_FOR_{pk}: {kinfo.get('error')}")
                if not kinfo.get("preset_ok", False):
                    failures.append(f"NON_STANDARD_PRESET_{pk}: {kinfo.get('preset')}")
                if not kinfo.get("plate_audit_passed", False):
                    for fmsg in kinfo.get("plate_audit_failures") or ["plate_audit failed"]:
                        tag = "PLATE_AUDIT_OVERHANG" if "OVERHANG" in fmsg.upper() else "PLATE_AUDIT_FAIL"
                        failures.append(f"{tag}_{pk}: {fmsg}")
                if run_slicer:
                    sl = kinfo.get("slicer") or {}
                    if not sl.get("ok", False):
                        warns = sl.get("warnings") or ["slicer failed"]
                        if any("floating" in str(w).lower() for w in warns):
                            failures.append(f"BAMBU_FLOATING_REGIONS_{pk}: {warns[0]}")
                        else:
                            failures.append(f"BAMBU_SLICER_WARNING_{pk}: {warns[0]}")
                    if c.require_zero_support and float(sl.get("support_g", 0.0)) > 0.01:
                        failures.append(f"NON_ZERO_SUPPORT_{pk}: {sl.get('support_g')} g")

        # 6. Optional Official Wave-1 AutoLab Ferrari Domain Suite Verification
        ferrari_dict: Optional[Dict[str, Any]] = None
        if run_ferrari and topo["watertight_pass"]:
            f_suite = get_default_registry().verify(
                "mechanism",
                prim,
                run_slicer=False,  # Real dual-bed Bambu CLI slicing already executed above!
                extra={
                    "n_poses": c.n_poses,
                    "target_sf": c.min_safety_factor,
                    "require_zero_support": c.require_zero_support,
                    "label": f"{spec.name}_{rid}",
                },
            )
            ferrari_dict = f_suite.to_dict()

        # Compute normalized 0-100 round quality score
        s_kin = 35.0
        if not sweep["collision_free"]:
            s_kin = 0.0
        else:
            for pr in sweep["pairs"]:
                d = float(pr["d_min_mm"])
                if d < c.min_clearance_mm:
                    s_kin -= 18.0
                elif not pr["flex_pair"] and d > c.max_clearance_mm:
                    s_kin -= 14.0
                elif not pr["flex_pair"] and not (c.goldilocks_lo_mm <= d <= c.goldilocks_hi_mm):
                    s_kin -= 4.0
            s_kin = max(0.0, s_kin)

        s_flex = 20.0
        for fl in flexures:
            if fl.get("bottomed_out") or not fl.get("strain_pass"):
                s_flex -= 15.0
        s_flex = max(0.0, s_flex)

        s_stress = 20.0
        for sr in stress_reports:
            sf = float(sr.get("min_sf") or 0.0)
            if sf < c.min_safety_factor:
                s_stress -= 15.0 * (1.0 - sf / max(c.min_safety_factor, 1e-6))
        s_stress = max(0.0, s_stress)

        s_print = 25.0
        if not topo["watertight_pass"]:
            s_print = 0.0
        else:
            if oh_pct > c.max_overhang_gt52_pct:
                s_print -= 12.0
            if run_slicer and not bambu_rep.get("all_printers_passed", False):
                s_print -= 15.0
        s_print = max(0.0, s_print)

        passed = len(failures) == 0 and (not run_slicer or bool(bambu_rep.get("all_printers_passed")))
        score = round(min(100.0, s_kin + s_flex + s_stress + s_print), 2)
        if not passed:
            score = min(score, 58.0)

        ev = MechanismRoundEvaluation(
            round_idx=round_idx,
            round_id=rid,
            family=spec.family,
            params=dict(spec.params),
            passed=passed,
            score_100=score,
            topology=topo,
            kinematic={
                "n_poses": sweep["n_poses"],
                "collision_free": sweep["collision_free"],
                "total_interference_mm3": sweep["total_interference_mm3"],
                "global_d_min_mm": sweep["global_d_min_mm"],
                "pairs": [
                    {
                        "pair": pr["pair"],
                        "flex_pair": pr["flex_pair"],
                        "d_min_mm": pr["d_min_mm"],
                        "d_min_curve_mm": pr["d_min_curve_mm"],
                        "max_interference_mm3": pr["max_interference_mm3"],
                        "band": pr["band"],
                        "worst_t": pr["worst_t"],
                        "witness": pr.get("witness"),
                    }
                    for pr in sweep["pairs"]
                ],
                "elapsed_s": sweep["elapsed_s"],
            },
            flexures=flexures,
            stress=stress_reports,
            printability=printability,
            bambu_slicer=bambu_rep,
            ferrari_suite=ferrari_dict,
            failures=failures,
            warnings=warnings,
            artifacts=artifacts,
            elapsed_s=round(time.time() - t0, 3),
        )
        (rdir / f"{rid}_evaluation.json").write_text(json.dumps(ev.to_dict(), indent=2), encoding="utf-8")
        return ev, prim

    def optimize(
        self,
        initial_spec: MechanismSpec,
        out_dir: Path,
        *,
        max_iters: int = 6,
        slicer_mode: str = "smart",   # "smart" | "always" | "off"
        slicer_timeout_s: int = 120,
        run_ferrari: bool = True,
    ) -> MechanismConvergenceReport:
        """
        Execute the closed-loop AutoLab `domain="mechanism"` synthesis -> evaluate -> mutate
        -> re-verify loop until a zero-clash, <2% strain, SF>=2.0, zero-Bambu-warning
        champion converges (or `max_iters` is reached).
        """
        t0 = time.time()
        out_p = Path(out_dir)
        out_p.mkdir(parents=True, exist_ok=True)
        ledger_p = out_p / f"{initial_spec.name}_mechanism_ledger.jsonl"
        if ledger_p.exists():
            ledger_p.unlink()

        cur_spec = copy.deepcopy(initial_spec)
        rounds_out: List[Dict[str, Any]] = []
        mutations_out: List[Dict[str, Any]] = []
        champ_eval: Optional[MechanismRoundEvaluation] = None
        champ_prim: Any = None
        r0_passed = False
        r0_failures: List[str] = []

        for idx in range(max(1, int(max_iters))):
            rdir = out_p / f"R{idx}"
            # Decide whether to invoke real Bambu CLI on this iteration:
            # - "always": every round
            # - "off": never (unit-test fast path)
            # - "smart": run on R0 (captures real R0 floating traps!) AND re-run after physics passes
            run_sl_now = (slicer_mode == "always") or (slicer_mode == "smart" and idx == 0)

            ev, prim = self.evaluate_candidate(
                cur_spec,
                rdir,
                round_idx=idx,
                run_slicer=run_sl_now,
                run_ferrari=bool(run_ferrari and idx == 0),
                slicer_timeout_s=slicer_timeout_s,
                with_witness=(idx == 0),
            )

            # In "smart" mode, once physics/geometry passes, run full witness + Ferrari suite + real
            # dual-bed Bambu Studio CLI gate so convergence is 100% end-to-end verified!
            if (not run_sl_now) and ev.passed:
                ev, prim = self.evaluate_candidate(
                    cur_spec,
                    rdir,
                    round_idx=idx,
                    run_slicer=(slicer_mode != "off"),
                    run_ferrari=run_ferrari,
                    slicer_timeout_s=slicer_timeout_s,
                    with_witness=True,
                )

            if idx == 0:
                r0_passed = ev.passed
                r0_failures = list(ev.failures)

            rounds_out.append(ev.to_dict())
            with open(ledger_p, "a", encoding="utf-8") as fp:
                fp.write(json.dumps({
                    "round_id": ev.round_id,
                    "family": ev.family,
                    "passed": ev.passed,
                    "score_100": ev.score_100,
                    "failures": ev.failures,
                    "params": ev.params,
                }) + "\n")

            if champ_eval is None or (ev.passed and not champ_eval.passed) or (
                ev.passed == champ_eval.passed and ev.score_100 > champ_eval.score_100
            ):
                champ_eval = ev
                champ_prim = prim

            if ev.passed:
                break

            if idx + 1 >= max_iters:
                break

            next_spec, mstep = self.mutator.mutate(cur_spec, ev, idx + 1)
            mutations_out.append(mstep.to_dict())
            if not mstep.param_deltas:
                break
            cur_spec = next_spec

        assert champ_eval is not None

        # Copy / publish final champion STLs & P2S/A1M .3mfs cleanly into `<out_dir>/champion/`
        champ_dir = out_p / "champion"
        champ_dir.mkdir(parents=True, exist_ok=True)
        champ_artifacts: Dict[str, str] = {}
        if champ_prim is not None and champ_eval.passed:
            import shutil

            for k_art, src_str in champ_eval.artifacts.items():
                src_p = Path(src_str)
                if src_p.is_file():
                    suffix = src_p.suffix
                    if k_art == "combined_stl":
                        dst = champ_dir / f"{initial_spec.name}_CHAMPION{suffix}"
                    elif k_art.startswith("3mf_"):
                        pk_up = k_art.split("_", 1)[1].upper()
                        dst = champ_dir / f"{initial_spec.name}_CHAMPION_{pk_up}{suffix}"
                    else:
                        dst = champ_dir / src_p.name
                    shutil.copy2(src_p, dst)
                    champ_artifacts[k_art] = str(dst)

        report = MechanismConvergenceReport(
            family=initial_spec.family,
            name=initial_spec.name,
            converged=bool(champ_eval.passed),
            r0_passed=r0_passed,
            r0_failures=r0_failures,
            iterations_run=len(rounds_out),
            champion_round_id=champ_eval.round_id,
            champion_params=dict(champ_eval.params),
            champion_score=champ_eval.score_100,
            champion_eval=champ_eval.to_dict(),
            rounds=rounds_out,
            mutations=mutations_out,
            artifacts=champ_artifacts,
            ledger_path=str(ledger_p),
            elapsed_s=round(time.time() - t0, 2),
        )
        (out_p / f"{initial_spec.name}_convergence_report.json").write_text(
            json.dumps(report.to_dict(), indent=2), encoding="utf-8"
        )
        return report


# ==============================================================================
# AutoLab Pipeline, Session & CLI Integration Surface (Wave-B Ready!)
# ==============================================================================
@dataclass
class MechanismPipelineConfig:
    """Pipeline config matching `cosplaydad.labs.autolab.pipelines` conventions."""

    family: str = "twist_iris_shutter"
    params: Optional[Dict[str, Any]] = None
    start_from_flawed_seed: bool = False
    max_iters: int = 6
    slicer_mode: str = "smart"
    slicer_timeout_s: int = 120
    constraints: MechanismConstraints = field(default_factory=MechanismConstraints)

    def to_dict(self) -> Dict[str, Any]:
        return _json_clean(asdict(self))


def build_mechanism_from_spec(
    out_dir: Union[Path, str],
    cfg: Optional[MechanismPipelineConfig] = None,
    *,
    heartbeat_fn: Optional[Callable[[str, str], None]] = None,
) -> Dict[str, Any]:
    """
    Drop-in AutoLab production pipeline function matching `build_weapon_from_concept` /
    `build_terrain_from_concept` in `cosplaydad.labs.autolab.pipelines`.
    """
    c = cfg or MechanismPipelineConfig()
    if c.params is not None:
        spec = MechanismSpec(family=c.family, params=dict(c.params), constraints=c.constraints)
    elif c.start_from_flawed_seed:
        spec = default_flawed_r0_spec(c.family, constraints=c.constraints)
    else:
        spec = default_nominal_spec(c.family, constraints=c.constraints)
    runner = MechanismAutoLabRunner(heartbeat_fn=heartbeat_fn)
    rep = runner.optimize(
        spec,
        Path(out_dir),
        max_iters=int(c.max_iters),
        slicer_mode=str(c.slicer_mode),
        slicer_timeout_s=int(c.slicer_timeout_s),
        run_ferrari=True,
    )
    return rep.to_dict()


def evaluate_mechanism_in_autolab_session(
    session: Any,
    round_id: str,
    spec: MechanismSpec,
    *,
    run_slicer: bool = True,
    slicer_timeout_s: int = 120,
) -> Dict[str, Any]:
    """
    Evaluate a `MechanismSpec` directly inside an existing `AutoLabSession` via
    `evaluate_round_ferrari(session, ..., ferrari_target=prim, skip_base_cv=True)`.
    Preserves 100% fail-closed `ferrari_round_qa_gate` compatibility!
    """
    from cosplaydad.labs.autolab.ferrari_bridge import SessionFerrariConfig, evaluate_round_ferrari
    from cosplaydad.cad.stl_io import export_watertight_stl

    runner = MechanismAutoLabRunner()
    prim = runner.build_primitive(spec)
    rdir = session.round_dir(round_id)
    stl_p = rdir / f"{spec.name}_{round_id}.stl"
    export_watertight_stl(prim.plate(), stl_p, keep_largest_island=False, ground_z=True, center_xy=True)

    fcfg = SessionFerrariConfig(
        enabled=True,
        domain="mechanism",
        run_slicer=bool(run_slicer),
        slicer_timeout_s=int(slicer_timeout_s),
        strict_ferrari_gate=True,
        domain_extra={
            "n_poses": spec.constraints.n_poses,
            "target_sf": spec.constraints.min_safety_factor,
            "require_zero_support": spec.constraints.require_zero_support,
            "label": f"{spec.name}_{round_id}",
        },
    )
    res = evaluate_round_ferrari(
        session,
        round_id,
        stl_p,
        ferrari_cfg=fcfg,
        ferrari_target=prim,
        skip_base_cv=True,
    )
    # Multi-body mechanisms legitimately have `islands == prim.expected_bodies` (not 1);
    # harmonize `qa["qa_pass"]` while remaining 100% fail-closed on manifold + Ferrari gates!
    qa = dict(res.get("qa") or {})
    topo_ok = (
        bool(qa.get("is_closed_manifold", False))
        and int(qa.get("open_edges", 1)) == 0
        and int(qa.get("nonmanifold_edges", 1)) == 0
        and int(qa.get("islands", 0)) == int(prim.expected_bodies)
        and bool(qa.get("surface_clean", True))
    )
    qa["expected_bodies"] = int(prim.expected_bodies)
    qa["qa_pass"] = bool(topo_ok and bool(res.get("ferrari_qa_pass", False)))
    res["qa"] = qa
    return res


def render_convergence_dashboard(
    reports: Dict[str, Union[MechanismConvergenceReport, Dict[str, Any]]],
    out_png: Union[Path, str],
    *,
    title: str = "AutoLab domain='mechanism' — Closed-Loop Physics & Bambu CLI Convergence",
) -> Path:
    """
    Render a multi-panel engineering convergence dashboard PNG (lazy matplotlib)
    comparing Flawed R0 Seed vs Converged Champion across all reference families:
      - Col 1: 21-pose minimum running clearance curve vs Goldilocks [0.25, 0.45] mm band
      - Col 2: Compliant PLA strain (< 2.0%) & Anisotropic FDM Safety Factor (>= 2.0)
      - Col 3: Dual-bed Bambu Studio CLI (P2S + A1M) print time, grams, 0 supports & 0 warnings
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    out_p = Path(out_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    fams = list(reports.keys())
    n_rows = max(1, len(fams))
    fig, axes = plt.subplots(n_rows, 3, figsize=(15.5, 4.1 * n_rows), dpi=135)
    if n_rows == 1:
        axes = np.array([axes])
    fig.patch.set_facecolor("#111318")
    fig.suptitle(title, color="#F2F4F8", fontsize=14, fontweight="bold", y=0.992)

    for row, fam in enumerate(fams):
        rep_raw = reports[fam]
        rep = rep_raw.to_dict() if hasattr(rep_raw, "to_dict") else dict(rep_raw)
        r0 = rep["rounds"][0]
        ch = rep["champion_eval"]

        # Col 1: 21-pose clearance curve (worst pair across t in [0, 1])
        ax0 = axes[row, 0]
        ax0.set_facecolor("#181C24")
        ax0.axhspan(0.25, 0.45, color="#1F8A5B", alpha=0.22, label="Goldilocks 0.25-0.45mm")
        ax0.axhline(0.22, color="#E84A5F", linestyle="--", linewidth=1.1, label="Fuse <0.22mm")
        ax0.axhline(0.55, color="#F6AE2D", linestyle=":", linewidth=1.1, label="Rattle >0.55mm")
        for label_s, ev_s, col_s, ls_s in (("R0 Flawed", r0, "#E84A5F", "--"), ("Champion", ch, "#3DDC97", "-")):
            pairs_s = ev_s.get("kinematic", {}).get("pairs") or []
            curves = [p.get("d_min_curve_mm") for p in pairs_s if p.get("d_min_curve_mm")]
            if curves:
                n_pts = len(curves[0])
                ts = np.linspace(0.0, 1.0, n_pts)
                g_curve = [min(c[i] for c in curves) for i in range(n_pts)]
                ax0.plot(ts, g_curve, color=col_s, linestyle=ls_s, linewidth=2.0, label=f"{label_s} (min={min(g_curve):.3f}mm)")
        ax0.set_title(f"{fam} — 21-Pose Clearance Sweep", color="#F2F4F8", fontsize=10, fontweight="bold")
        ax0.set_xlabel("Motion Phase t (0 -> 1)", color="#B8C0CC", fontsize=8)
        ax0.set_ylabel("Min Gap (mm)", color="#B8C0CC", fontsize=8)
        ax0.tick_params(colors="#B8C0CC", labelsize=8)
        ax0.legend(loc="lower right", fontsize=7, facecolor="#111318", edgecolor="#333A48", labelcolor="#E5E9F0")
        ax0.grid(True, color="#2A303C", alpha=0.5)

        # Col 2: Flexure Strain (%) & Anisotropic Stress SF before vs after
        ax1 = axes[row, 1]
        ax1.set_facecolor("#181C24")
        r0_sf = min((float(s.get("min_sf") or 0.0) for s in r0.get("stress") or []), default=0.0)
        ch_sf = min((float(s.get("min_sf") or 0.0) for s in ch.get("stress") or []), default=0.0)
        r0_eps = max((float(f.get("peak_strain_pct") or 0.0) for f in r0.get("flexures") or []), default=0.0)
        ch_eps = max((float(f.get("peak_strain_pct") or 0.0) for f in ch.get("flexures") or []), default=0.0)
        labels = ["Min SF\n(>=2.0)", "Peak Strain %\n(<2.0%)"]
        x = np.arange(len(labels))
        w = 0.34
        b0 = ax1.bar(x - w / 2, [r0_sf, r0_eps], width=w, color="#E84A5F", alpha=0.88, label="R0 Flawed")
        b1 = ax1.bar(x + w / 2, [ch_sf, ch_eps], width=w, color="#3DDC97", alpha=0.92, label="Champion")
        ax1.axhline(2.0, color="#F6AE2D", linestyle="--", linewidth=1.1, label="Limit (2.0)")
        for bars in (b0, b1):
            for bar in bars:
                hv = bar.get_height()
                ax1.text(bar.get_x() + bar.get_width() / 2, hv + 0.12, f"{hv:.2f}", ha="center", va="bottom", color="#F2F4F8", fontsize=8)
        ax1.set_xticks(x)
        ax1.set_xticklabels(labels, color="#D8DEE9", fontsize=8)
        ax1.set_title("Flexure Strain & Z-Layer Stress Convergence", color="#F2F4F8", fontsize=10, fontweight="bold")
        ax1.tick_params(colors="#B8C0CC", labelsize=8)
        ax1.legend(loc="upper right", fontsize=7, facecolor="#111318", edgecolor="#333A48", labelcolor="#E5E9F0")
        ax1.grid(True, axis="y", color="#2A303C", alpha=0.5)

        # Col 3: Real Bambu Studio CLI Dual-Bed Telemetry Summary Card
        ax2 = axes[row, 2]
        ax2.set_facecolor("#181C24")
        ax2.axis("off")
        kits = (ch.get("bambu_slicer") or {}).get("kits") or {}
        lines = [
            f"CONVERGED: {'YES' if rep['converged'] else 'NO'}  ({rep['iterations_run']} rounds, {rep['elapsed_s']:.1f}s)",
            f"R0 Failures: {len(rep['r0_failures'])}  ->  Champion Failures: {len(ch['failures'])}",
            f"Topology: {ch['topology'].get('signature')}  |  Overhang >52°: {ch['printability'].get('overhang_pct_gt52')}%",
            f"Ferrari Score: {(ch.get('ferrari_suite') or {}).get('ferrari_score', 'N/A')} / 100",
            "",
        ]
        for pk in ("P2S", "A1M"):
            ki = kits.get(pk) or {}
            sl = ki.get("slicer") or {}
            lines.append(
                f"{pk} [{ki.get('preset', '?')}]: "
                f"{'PASS' if ki.get('passed') else 'FAIL'} | "
                f"{sl.get('print_time_min', 0):.1f}m | {sl.get('filament_g', 0):.1f}g | "
                f"sup={sl.get('support_g', 0):.1f}g | warns={sl.get('warning_count', '?')}"
            )
        ax2.text(
            0.03,
            0.93,
            "\n".join(lines),
            transform=ax2.transAxes,
            va="top",
            ha="left",
            family="monospace",
            fontsize=8.2,
            color="#E5E9F0",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="#131720", edgecolor="#3DDC97" if rep["converged"] else "#E84A5F", linewidth=1.4),
        )

    plt.tight_layout(rect=[0.0, 0.0, 1.0, 0.96])
    fig.savefig(out_p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_p


def verify_mechanism_3mf_kit(
    tmf_path: Union[Path, str],
    *,
    is_pip: bool = False,
    run_slicer: bool = True,
    slicer_timeout_s: int = 120,
) -> Dict[str, Any]:
    """
    Standalone verifier for any emitted mechanism `.3mf` kit:
      1. Standard Bambu preset check (`0.20mm Standard @BBL P2S` or `0.20mm Standard @BBL A1M`)
      2. Intact linked filament-slot array length check (prevents Bambu Studio OOM crashes)
      3. `plate_audit.audit_3mf(..., allow_pip=is_pip, render_3d=False)`
      4. Optional real Bambu Studio CLI slice (`gcode_telemetry.slice_3mf`, 0 warnings, 0 supports)
    """
    import contextlib as _cl
    import io as _io
    import zipfile
    from cosplaydad.cad import gcode_telemetry as gt
    from cosplaydad.cad import kit_packer as kp
    from cosplaydad.cad import plate_audit

    p = Path(tmf_path)
    if not p.is_file():
        return {"passed": False, "error": f"3MF not found: {p}"}

    p_info = kp.read_3mf_printer(p)
    preset = str(p_info.get("print_settings_id") or "")
    preset_ok = preset in STANDARD_BAMBU_PRESETS

    with zipfile.ZipFile(p, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
    slot_keys = [
        k
        for k in ("filament_colour", "filament_type", "filament_settings_id", "filament_density", "filament_diameter")
        if isinstance(ps.get(k), list)
    ]
    linked_ok = len(slot_keys) >= 3 and len({len(ps[k]) for k in slot_keys}) == 1

    with _cl.redirect_stdout(_io.StringIO()):
        pa_rep = plate_audit.audit_3mf(p, allow_pip=bool(is_pip), render_3d=False)
    pa_ok = bool(pa_rep.get("passed"))

    slicer_rep: Dict[str, Any] = {"skipped": True, "ok": True, "warnings": [], "warning_count": 0, "support_g": 0.0}
    if run_slicer:
        bed_mm = (180.0, 180.0) if "A1M" in preset else (256.0, 256.0)
        sl = gt.slice_3mf(p, bed_mm=bed_mm, plate=0, timeout=int(slicer_timeout_s), retries=1)
        warns = [w.get("warning_message", str(w)) for w in (sl.get("warnings") or [])]
        totals = sl.get("totals") or {}
        sup_g = float(totals.get("support_g", 0.0))
        slicer_rep = {
            "skipped": False,
            "ok": bool(sl.get("ok")) and len(warns) == 0 and sup_g <= 0.01,
            "return_code": sl.get("return_code"),
            "warnings": warns,
            "warning_count": len(warns),
            "print_time_min": totals.get("print_time_min", 0.0),
            "filament_g": totals.get("filament_g", 0.0),
            "support_g": sup_g,
        }

    return {
        "3mf": str(p),
        "preset": preset,
        "preset_ok": preset_ok,
        "linked_arrays_intact": linked_ok,
        "plate_audit_passed": pa_ok,
        "plate_audit_failures": list(pa_rep.get("failures") or []),
        "slicer": slicer_rep,
        "passed": bool(preset_ok and linked_ok and pa_ok and slicer_rep.get("ok", False)),
    }


def mechanism_cli(argv: Optional[Sequence[str]] = None) -> int:
    """Ready-to-wire `cd3d autolab mechanism` CLI subcommand handler."""
    ap = argparse.ArgumentParser(
        prog="cd3d autolab mechanism",
        description="Run closed-loop AutoLab domain='mechanism' synthesis, kinematics, strain, stress & Bambu slicer optimization",
    )
    ap.add_argument("--family", required=True, choices=SUPPORTED_MECHANISM_FAMILIES, help="Mechanism family to optimize")
    ap.add_argument("--out", required=True, type=Path, help="Output directory for rounds, champion STLs & dual-bed .3mfs")
    ap.add_argument("--flawed-seed", action="store_true", help="Start from deliberately flawed R0 seed to prove closed-loop repair")
    ap.add_argument("--max-iters", type=int, default=6, help="Maximum closed-loop optimization rounds")
    ap.add_argument("--slicer-mode", default="smart", choices=("smart", "always", "off"), help="Bambu Studio CLI slicing cadence")
    ap.add_argument("--timeout", type=int, default=120, help="Per-slice Bambu CLI timeout in seconds")
    ap.add_argument("--json", action="store_true", help="Emit full JSON report to stdout")
    args = ap.parse_args(list(argv) if argv is not None else None)

    cfg = MechanismPipelineConfig(
        family=args.family,
        start_from_flawed_seed=bool(args.flawed_seed),
        max_iters=int(args.max_iters),
        slicer_mode=str(args.slicer_mode),
        slicer_timeout_s=int(args.timeout),
    )
    rep = build_mechanism_from_spec(args.out, cfg)
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        status = "CONVERGED" if rep["converged"] else "FAILED"
        print(
            f"[autolab:mechanism:{args.family}] {status} in {rep['iterations_run']} round(s) | "
            f"champion={rep['champion_round_id']} score={rep['champion_score']:.1f}/100 ({rep['elapsed_s']:.1f}s)"
        )
    return 0 if rep["converged"] else 1


__all__ = [
    "STANDARD_BAMBU_PRESETS",
    "SUPPORTED_MECHANISM_FAMILIES",
    "MechanismConstraints",
    "MechanismSpec",
    "MutationStep",
    "MechanismRoundEvaluation",
    "MechanismConvergenceReport",
    "IrisShutterParams",
    "SnapClaspParams",
    "RatchetWheelParams",
    "FAMILY_BUILDERS",
    "build_twist_iris_shutter",
    "build_compliant_snap_clasp",
    "build_detent_ratchet_wheel",
    "default_nominal_spec",
    "default_flawed_r0_spec",
    "pack_and_slice_mechanism_kits",
    "MechanismAutoMutator",
    "MechanismAutoLabRunner",
    "MechanismPipelineConfig",
    "build_mechanism_from_spec",
    "evaluate_mechanism_in_autolab_session",
    "render_convergence_dashboard",
    "verify_mechanism_3mf_kit",
    "mechanism_cli",
    "assert_public_ip_and_brand_clean",
]


if __name__ == "__main__":
    raise SystemExit(mechanism_cli())
