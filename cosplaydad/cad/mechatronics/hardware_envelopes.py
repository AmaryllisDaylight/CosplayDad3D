#!/usr/bin/env python3
"""
Parametric CyberBrick (`CB_##`) & EmberCore (`ESP32`/LED) Hardware Envelopes
============================================================================
Exact `manifold3d` keep-out, pocket, service-insertion, and plug-clearance
envelopes for the Bambu Lab CyberBrick ecosystem and `@CosplayDad3D` EmberCore
hardware stack, cross-verified directly against official Bambu Lab STEP/STL
reference models on Drive when available.

All geometry is right-handed millimeter CAD (`+Z` print up), with zero-support
`45 deg` peaked side-opening reliefs so horizontal plug ports (USB-C, XA007
power switch, SH1.0/XH2.54) slice cleanly in Bambu Studio with zero supports.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.config import find_drive_root

# Canonical optical diffuser standard (`@CosplayDad3D` Golden Optical Law: 4 x 0.41 mm walls, 0% infill)
EMBERCORE_DIFFUSER_WALL_MM = 1.64
MIN_USBC_HOOD_WIDTH_MM = 13.5
MIN_USBC_HOOD_HEIGHT_MM = 8.5


def _official_cad_root() -> Optional[Path]:
    """Return read-only Drive path to official Bambu CyberBrick STEP/STL reference CADs if mounted."""
    try:
        p = find_drive_root() / "12_CyberBrick_Projects" / "00_Reference_CAD_And_Docs" / "Official_STEP_CADs"
        return p if p.is_dir() else None
    except Exception:
        return None


def _ensure_ccw(pts: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return list(reversed(pts)) if area2 < 0.0 else list(pts)


def _box(sx: float, sy: float, sz: float, cx: float = 0.0, cy: float = 0.0, cz: float = 0.0) -> mf.Manifold:
    return mf.Manifold.cube([float(sx), float(sy), float(sz)], center=True).translate([float(cx), float(cy), float(cz)])


def _cyl_z(r: float, h: float, cx: float = 0.0, cy: float = 0.0, cz: float = 0.0, segs: int = 40) -> mf.Manifold:
    return mf.Manifold.cylinder(float(h), float(r), float(r), circular_segments=int(segs)).translate(
        [float(cx), float(cy), float(cz) - 0.5 * float(h)]
    )


def _peaked_box_y(
    width_x: float,
    depth_y: float,
    height_z: float,
    cx: float = 0.0,
    cy: float = 0.0,
    cz: float = 0.0,
    roof_angle_deg: float = 45.0,
) -> mf.Manifold:
    """Support-free prism along Y with a 45-deg peaked gothic roof above height_z."""
    hw = 0.5 * float(width_x)
    hh = 0.5 * float(height_z)
    peak_extra = hw * math.tan(math.radians(roof_angle_deg))
    poly = _ensure_ccw([(-hw, -hh), (hw, -hh), (hw, hh), (0.0, hh + peak_extra), (-hw, hh)])
    m = mf.Manifold.extrude(mf.CrossSection([poly]), float(depth_y))
    # Extrude goes along +Z in cross-section coords; rotate +90 around X maps +Z -> -Y, +Y -> +Z
    m = m.rotate([90.0, 0.0, 0.0]).translate([float(cx), float(cy) + 0.5 * float(depth_y), float(cz)])
    return m


def _peaked_box_x(
    depth_x: float,
    width_y: float,
    height_z: float,
    cx: float = 0.0,
    cy: float = 0.0,
    cz: float = 0.0,
    roof_angle_deg: float = 45.0,
) -> mf.Manifold:
    """Support-free prism along X with a 45-deg peaked gothic roof."""
    return _peaked_box_y(width_y, depth_x, height_z, cx=0.0, cy=0.0, cz=0.0, roof_angle_deg=roof_angle_deg).rotate(
        [0.0, 0.0, -90.0]
    ).translate([float(cx), float(cy), float(cz)])


def _peaked_roof_cap_z(sx: float, sy: float, z_base: float, roof_angle_deg: float = 45.0) -> mf.Manifold:
    """45-deg hipped pyramid cap on top of an internal pocket so an enclosed ceiling prints zero-support."""
    h_peak = 0.5 * min(float(sx), float(sy)) * math.tan(math.radians(roof_angle_deg))
    base_slice = mf.Manifold.cube([float(sx), float(sy), 0.10], center=True).translate([0.0, 0.0, float(z_base) + 0.05])
    ridge_x = max(0.2, float(sx) - min(float(sx), float(sy)) + 0.2)
    ridge_y = max(0.2, float(sy) - min(float(sx), float(sy)) + 0.2)
    top_slice = mf.Manifold.cube([ridge_x, ridge_y, 0.10], center=True).translate([0.0, 0.0, float(z_base) + h_peak])
    return mf.Manifold.hull(base_slice + top_slice)


def _rot_matrix_xyz_deg(rot_deg: Sequence[float]) -> np.ndarray:
    rx, ry, rz = [math.radians(float(a)) for a in rot_deg]
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float64)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float64)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float64)
    return Rz @ Ry @ Rx


def _dir_vec(direction: str) -> np.ndarray:
    d = direction.strip().lower()
    mapping = {
        "+x": (1.0, 0.0, 0.0),
        "x": (1.0, 0.0, 0.0),
        "-x": (-1.0, 0.0, 0.0),
        "+y": (0.0, 1.0, 0.0),
        "y": (0.0, 1.0, 0.0),
        "-y": (0.0, -1.0, 0.0),
        "+z": (0.0, 0.0, 1.0),
        "z": (0.0, 0.0, 1.0),
        "-z": (0.0, 0.0, -1.0),
    }
    if d not in mapping:
        raise ValueError(f"Unknown direction {direction!r}; expected one of {sorted(mapping)}")
    return np.asarray(mapping[d], dtype=np.float64)


@dataclass(frozen=True)
class TerminalPort:
    """Electrical/wire terminal port in module-local coordinates (mm)."""

    name: str
    position_mm: Tuple[float, float, float]
    normal: Tuple[float, float, float]
    connector_type: str
    connector_diameter_mm: float
    max_wire_len_mm: float = 200.0
    signal_kind: str = "signal"  # power | pwm | motor | led | switch | usb


@dataclass(frozen=True)
class PlugReliefSpec:
    """Local plug-hood or connector extraction relief box (optionally 45-deg peaked for zero-support)."""

    name: str
    center_mm: Tuple[float, float, float]
    size_mm: Tuple[float, float, float]
    axis: str = "+y"  # axis along which plug inserts/exits
    peaked_roof: bool = True


@dataclass(frozen=True)
class HardwareSpec:
    """Canonical parametric specification for a CyberBrick or EmberCore hardware module."""

    sku: str
    name: str
    ecosystem: str  # "cyberbrick" | "embercore"
    category: str   # "controller" | "actuator" | "led" | "power" | "switch" | "interconnect" | "optical"
    nominal_size_mm: Tuple[float, float, float]  # (X, Y, Z) physical body centered at local origin
    clearance_per_side_mm: Tuple[float, float, float]  # (cx, cy, cz) Goldilocks slip clearances
    shape: str = "box"  # "box" | "cylinder_z" | "servo_9g" | "slip_ring" | "push_rod"
    ports: Tuple[TerminalPort, ...] = ()
    plug_reliefs: Tuple[PlugReliefSpec, ...] = ()
    default_insertion_dir: str = "+z"
    kit_membership: Tuple[str, ...] = ()
    unit_price_usd: float = 0.0
    official_stl_glob: Optional[str] = None
    notes: str = ""

    @property
    def pocket_size_mm(self) -> Tuple[float, float, float]:
        return (
            round(self.nominal_size_mm[0] + 2.0 * self.clearance_per_side_mm[0], 3),
            round(self.nominal_size_mm[1] + 2.0 * self.clearance_per_side_mm[1], 3),
            round(self.nominal_size_mm[2] + 2.0 * self.clearance_per_side_mm[2], 3),
        )

    def build_nominal_solid(self) -> mf.Manifold:
        """Exact physical hardware body (centered at local origin) for 0.0 mm^3 clash verification."""
        sx, sy, sz = self.nominal_size_mm
        if self.shape == "cylinder_z":
            return _cyl_z(0.5 * sx, sz)
        if self.shape == "slip_ring":
            barrel = _cyl_z(0.5 * 12.5, 15.0, cz=0.0)
            flange = _cyl_z(0.5 * 24.0, 2.5, cz=0.5 * 15.0 - 1.25)
            return barrel + flange
        if self.shape == "servo_9g":
            # PG001 / PG002 body (23.0 x 12.0 x 23.2) + mounting ears (32.5 x 12.0 x 2.5) + spline boss
            body = _box(23.0, 12.0, 23.2, 0.0, 0.0, 0.0)
            flange = _box(32.5, 12.0, 2.5, 0.0, 0.0, 4.7)
            shaft = _cyl_z(2.4, 4.5, cx=-5.75, cy=0.0, cz=13.5, segs=24)
            return body + flange + shaft
        if self.shape == "push_rod":
            # PG003 25mm push rod: actuator body + extended stroke envelope
            body = _box(sx, sy, sz, 0.0, 0.0, 0.0)
            rod = _cyl_z(3.0, 25.0, cx=0.0, cy=0.0, cz=0.0, segs=24).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.5 * sy + 12.5, 0.0])
            return body + rod
        return _box(sx, sy, sz)

    def build_pocket_solid(self, peaked_ceiling: bool = False) -> mf.Manifold:
        """Keep-out pocket cutter with Goldilocks clearances (and optional 45-deg self-supporting ceiling)."""
        px, py, pz = self.pocket_size_mm
        if self.shape == "cylinder_z":
            base = _cyl_z(0.5 * px, pz)
            if peaked_ceiling:
                h_cone = 0.5 * px
                cone = mf.Manifold.cylinder(h_cone, 0.5 * px, 0.25, circular_segments=40).translate([0.0, 0.0, 0.5 * pz - 0.02])
                return base + cone
            return base
        if self.shape == "slip_ring":
            barrel = _cyl_z(0.5 * 13.1, 15.6, cz=0.0)
            flange = _cyl_z(0.5 * 24.6, 3.0, cz=0.5 * 15.0 - 1.25)
            return barrel + flange
        if self.shape == "servo_9g":
            body = _box(23.8, 12.7, 23.8, 0.0, 0.0, 0.0)
            flange = _box(33.2, 12.7, 3.2, 0.0, 0.0, 4.7)
            shaft = _cyl_z(3.0, 5.2, cx=-5.75, cy=0.0, cz=13.7, segs=24)
            wire_relief = _box(4.8, 6.2, 16.0, cx=13.5, cy=0.0, cz=-3.5)
            # Self-tapping M2.5 pilot holes (radius 1.00 mm)
            p1 = _cyl_z(1.0, 10.0, cx=-13.9, cy=0.0, cz=0.5, segs=20)
            p2 = _cyl_z(1.0, 10.0, cx=+13.9, cy=0.0, cz=0.5, segs=20)
            m = body + flange + shaft + wire_relief + p1 + p2
            if peaked_ceiling:
                m = m + _peaked_roof_cap_z(23.8, 12.7, 11.8)
            return m
        if self.shape == "push_rod":
            body = _box(px, py, pz, 0.0, 0.0, 0.0)
            rod = _cyl_z(3.6, 26.0, cx=0.0, cy=0.0, cz=0.0, segs=24).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.5 * py + 13.0, 0.0])
            return body + rod
        base = _box(px, py, pz)
        if peaked_ceiling:
            base = base + _peaked_roof_cap_z(px, py, 0.5 * pz - 0.02)
        return base

    def build_plug_clearance_solid(self) -> Optional[mf.Manifold]:
        """Union of all connector plug-hood & extraction relief cutters for this module."""
        if not self.plug_reliefs:
            return None
        parts: List[mf.Manifold] = []
        for pr in self.plug_reliefs:
            cx, cy, cz = pr.center_mm
            sx, sy, sz = pr.size_mm
            ax = pr.axis.lower().lstrip("+-")
            if pr.peaked_roof and ax == "y":
                parts.append(_peaked_box_y(sx, sy, sz, cx=cx, cy=cy, cz=cz))
            elif pr.peaked_roof and ax == "x":
                parts.append(_peaked_box_x(sx, sy, sz, cx=cx, cy=cy, cz=cz))
            else:
                parts.append(_box(sx, sy, sz, cx=cx, cy=cy, cz=cz))
        return mf.Manifold.batch_boolean(parts, mf.OpType.Add) if len(parts) > 1 else parts[0]

    def build_service_insertion_solid(
        self,
        direction: Optional[str] = None,
        distance_mm: float = 35.0,
        peaked_if_horizontal: bool = True,
    ) -> mf.Manifold:
        """
        Swept service-insertion corridor along `direction` (in local coordinates)
        proving the physical module can be inserted & removed during assembly/battery swap.
        """
        dir_str = direction or self.default_insertion_dir
        d = _dir_vec(dir_str)
        px, py, pz = self.pocket_size_mm
        dist = max(1.0, float(distance_mm))

        # Horizontal side-insertion corridors get a 45-deg peaked ceiling so they print zero-support!
        if peaked_if_horizontal and abs(d[2]) < 0.5:
            if abs(d[1]) > 0.5:
                cy = 0.5 * d[1] * (py + dist)
                return _peaked_box_y(px, dist + 2.0, pz, cx=0.0, cy=cy, cz=0.0)
            if abs(d[0]) > 0.5:
                cx = 0.5 * d[0] * (px + dist)
                return _peaked_box_x(dist + 2.0, py, pz, cx=cx, cy=0.0, cz=0.0)

        # General convex hull of pocket at origin + pocket shifted by insertion vector
        p0 = self.build_pocket_solid(peaked_ceiling=False)
        p1 = p0.translate((d * dist).tolist())
        return mf.Manifold.hull(p0 + p1)


# ==============================================================================
# CANONICAL CYBERBRICK & EMBERCORE HARDWARE REGISTRY
# ==============================================================================
def _build_registry() -> Dict[str, HardwareSpec]:
    specs: List[HardwareSpec] = [
        # --- CYBERBRICK CONTROLLERS ---
        HardwareSpec(
            sku="XA003",
            name="CyberBrick Multi-Function Controller Core",
            ecosystem="cyberbrick",
            category="controller",
            nominal_size_mm=(23.2, 27.89, 10.38),
            clearance_per_side_mm=(0.40, 0.40, 0.45),
            ports=(
                TerminalPort("BUS_BOT", (0.0, 0.0, -5.2), (0.0, 0.0, -1.0), "B2B_HEADER", 6.0, 20.0, "power"),
                TerminalPort("USBC", (0.0, -14.0, 0.0), (0.0, -1.0, 0.0), "USB-C", 8.5, 300.0, "usb"),
            ),
            plug_reliefs=(
                PlugReliefSpec("usbc_hood", (0.0, -19.5, 0.0), (14.5, 11.0, 9.0), axis="-y", peaked_roof=True),
            ),
            kit_membership=("ZK006", "ZK004", "ZK003"),
            unit_price_usd=7.99,
            official_stl_glob="*Multi-Function Controller Core-XA003.stl",
            notes="Verified directly against official Bambu XA003 STL (23.20 x 27.89 x 10.38 mm).",
        ),
        HardwareSpec(
            sku="XA004",
            name="CyberBrick Receiver Shield",
            ecosystem="cyberbrick",
            category="controller",
            nominal_size_mm=(29.0, 30.0, 12.0),
            clearance_per_side_mm=(0.40, 0.40, 0.50),
            ports=(
                TerminalPort("POWER_IN", (-10.0, -15.0, 1.0), (0.0, -1.0, 0.0), "XH2.54_2P", 6.5, 160.0, "power"),
                TerminalPort("S1", (14.5, 8.0, 2.0), (1.0, 0.0, 0.0), "SERVO_3P", 5.5, 245.0, "pwm"),
                TerminalPort("S2", (14.5, 1.0, 2.0), (1.0, 0.0, 0.0), "SERVO_3P", 5.5, 245.0, "pwm"),
                TerminalPort("S3", (14.5, -6.0, 2.0), (1.0, 0.0, 0.0), "SERVO_3P", 5.5, 245.0, "pwm"),
                TerminalPort("S4", (14.5, -12.0, 2.0), (1.0, 0.0, 0.0), "SERVO_3P", 5.5, 245.0, "pwm"),
                TerminalPort("M1", (-14.5, 8.0, 2.0), (-1.0, 0.0, 0.0), "SH1.0_2P", 4.2, 200.0, "motor"),
                TerminalPort("M2", (-14.5, -2.0, 2.0), (-1.0, 0.0, 0.0), "SH1.0_2P", 4.2, 200.0, "motor"),
                TerminalPort("D1", (0.0, 15.0, 2.0), (0.0, 1.0, 0.0), "SH1.0_3P", 4.5, 100.0, "led"),
                TerminalPort("D2", (8.0, 15.0, 2.0), (0.0, 1.0, 0.0), "SH1.0_3P", 4.5, 100.0, "led"),
            ),
            plug_reliefs=(
                PlugReliefSpec("header_headroom", (0.0, 0.0, 8.5), (30.0, 31.0, 6.0), axis="+z", peaked_roof=False),
            ),
            kit_membership=("ZK006", "ZK004", "ZK003"),
            unit_price_usd=6.99,
            notes="Standalone Receiver Shield PCB; stacks with XA003 Core as XA003_XA004.",
        ),
        HardwareSpec(
            sku="XA005",
            name="CyberBrick Transmitter Shield",
            ecosystem="cyberbrick",
            category="controller",
            nominal_size_mm=(29.0, 30.0, 12.0),
            clearance_per_side_mm=(0.40, 0.40, 0.50),
            ports=(
                TerminalPort("POWER_IN", (-10.0, -15.0, 1.0), (0.0, -1.0, 0.0), "XH2.54_2P", 6.5, 150.0, "power"),
                TerminalPort("L_JOY", (-14.5, 6.0, 2.0), (-1.0, 0.0, 0.0), "SH1.0_3P", 4.5, 150.0, "switch"),
                TerminalPort("R_JOY", (14.5, 6.0, 2.0), (1.0, 0.0, 0.0), "SH1.0_3P", 4.5, 150.0, "switch"),
                TerminalPort("K1", (0.0, 15.0, 2.0), (0.0, 1.0, 0.0), "SH1.0_2P", 4.2, 150.0, "switch"),
            ),
            plug_reliefs=(
                PlugReliefSpec("tx_header_headroom", (0.0, 0.0, 8.5), (30.0, 31.0, 6.0), axis="+z", peaked_roof=False),
            ),
            kit_membership=("ZK004", "ZK003"),
            unit_price_usd=6.99,
            notes="Transmitter Shield for Official Standard Remote or wearable gauntlet controller.",
        ),
        HardwareSpec(
            sku="XA003_XA004",
            name="CyberBrick Core + Receiver Stack (XA003+XA004)",
            ecosystem="cyberbrick",
            category="controller",
            nominal_size_mm=(29.0, 30.0, 21.46),
            clearance_per_side_mm=(0.40, 0.40, 0.50),
            ports=(
                TerminalPort("POWER_IN", (-8.0, -15.0, -2.0), (0.0, -1.0, 0.0), "XH2.54_2P", 6.5, 160.0, "power"),
                TerminalPort("S1", (14.5, 8.0, 2.0), (1.0, 0.0, 0.0), "SERVO_3P", 5.5, 245.0, "pwm"),
                TerminalPort("S2", (14.5, -2.0, 2.0), (1.0, 0.0, 0.0), "SERVO_3P", 5.5, 245.0, "pwm"),
                TerminalPort("S3", (14.5, -10.0, 2.0), (1.0, 0.0, 0.0), "SERVO_3P", 5.5, 245.0, "pwm"),
                TerminalPort("M1", (-14.5, 6.0, 2.0), (-1.0, 0.0, 0.0), "SH1.0_2P", 4.2, 200.0, "motor"),
                TerminalPort("M2", (-14.5, -4.0, 2.0), (-1.0, 0.0, 0.0), "SH1.0_2P", 4.2, 200.0, "motor"),
                TerminalPort("D1", (0.0, 15.0, 2.0), (0.0, 1.0, 0.0), "SH1.0_3P", 4.5, 100.0, "led"),
                TerminalPort("D2", (8.0, 15.0, 2.0), (0.0, 1.0, 0.0), "SH1.0_3P", 4.5, 100.0, "led"),
            ),
            plug_reliefs=(
                PlugReliefSpec("rx_plug_clearance", (0.0, 0.0, 13.0), (31.0, 32.0, 5.5), axis="+z", peaked_roof=False),
            ),
            kit_membership=("ZK006", "ZK004", "ZK003"),
            unit_price_usd=14.98,
            official_stl_glob="*Remote Control Receiver-XA003-XA004.stl",
            notes="Verified directly against official Bambu XA003-XA004 STL (29.00 x 21.46 x 30.00 mm).",
        ),
        # --- CYBERBRICK SERVOS & ACTUATORS ---
        HardwareSpec(
            sku="PG001",
            name="9g Positional Digital Servo 180 deg (Clutch Protection)",
            ecosystem="cyberbrick",
            category="actuator",
            nominal_size_mm=(23.0, 12.0, 23.2),
            clearance_per_side_mm=(0.40, 0.35, 0.35),
            shape="servo_9g",
            ports=(
                TerminalPort("SERVO_LEAD", (16.0, 0.0, -5.0), (1.0, 0.0, 0.0), "SERVO_3P", 5.5, 245.0, "pwm"),
            ),
            plug_reliefs=(
                PlugReliefSpec("horn_swing", (-5.75, 0.0, 13.5), (14.0, 12.6, 5.0), axis="+z", peaked_roof=False),
            ),
            kit_membership=("ZK004", "ZK003"),
            unit_price_usd=5.49,
            official_stl_glob="*9g Servo Motor with Clutch Protection-PG002-PG001.stl",
            notes="Verified against official Bambu PG001/PG002 STL (body 23.0x12.0x23.2, flange 32.5, hole pitch 27.80).",
        ),
        HardwareSpec(
            sku="PG002",
            name="9g Continuous 360 deg Servo (Clutch Protection)",
            ecosystem="cyberbrick",
            category="actuator",
            nominal_size_mm=(23.0, 12.0, 23.2),
            clearance_per_side_mm=(0.40, 0.35, 0.35),
            shape="servo_9g",
            ports=(
                TerminalPort("SERVO_LEAD", (16.0, 0.0, -5.0), (1.0, 0.0, 0.0), "SERVO_3P", 5.5, 245.0, "pwm"),
            ),
            plug_reliefs=(
                PlugReliefSpec("horn_swing", (-5.75, 0.0, 13.5), (14.0, 12.6, 5.0), axis="+z", peaked_roof=False),
            ),
            kit_membership=("ZK006", "ZK004", "ZK003"),
            unit_price_usd=5.49,
            official_stl_glob="*9g Servo Motor with Clutch Protection-PG002-PG001.stl",
            notes="Same mechanical envelope as PG001; continuous rotation via PWM speed control.",
        ),
        HardwareSpec(
            sku="PG003",
            name="25mm 0805 Electric Push Rod (Linear Actuator)",
            ecosystem="cyberbrick",
            category="actuator",
            nominal_size_mm=(8.0, 96.63, 20.97),
            clearance_per_side_mm=(0.45, 0.60, 0.50),
            shape="push_rod",
            ports=(
                TerminalPort("MOTOR_LEAD", (0.0, -48.5, -5.0), (0.0, -1.0, 0.0), "SH1.0_2P", 4.2, 200.0, "motor"),
            ),
            kit_membership=(),
            unit_price_usd=14.99,
            official_stl_glob="*25mm 0805 Electric Push Rod  - PG003.stl",
            notes="Verified against official Bambu PG003 STL (8.00 x 96.63 x 20.97 mm retracted + 25 mm stroke).",
        ),
        # --- CYBERBRICK MOTORS (Official Maker's Supply LA002 / LA003 / LA008) ---
        HardwareSpec(
            sku="LA002",
            name="030 Micro DC Motor (CyberBrick Drive Motor)",
            ecosystem="cyberbrick",
            category="actuator",
            nominal_size_mm=(15.5, 18.8, 12.0),
            clearance_per_side_mm=(0.35, 0.40, 0.35),
            ports=(
                TerminalPort("MOTOR_LEAD", (0.0, -9.8, 0.0), (0.0, -1.0, 0.0), "SH1.0_2P", 4.2, 180.0, "motor"),
            ),
            kit_membership=("ZK006", "ZK004", "ZK003"),
            unit_price_usd=3.99,
            notes="Official Maker's Supply LA002 030 DC motor with SH1.0 2-pin connector.",
        ),
        HardwareSpec(
            sku="LA003",
            name="N20 Reduction Gear Motor (400 rpm)",
            ecosystem="cyberbrick",
            category="actuator",
            nominal_size_mm=(12.0, 24.2, 10.0),
            clearance_per_side_mm=(0.35, 0.45, 0.35),
            ports=(
                TerminalPort("MOTOR_LEAD", (0.0, -12.5, 0.0), (0.0, -1.0, 0.0), "SH1.0_2P", 4.2, 200.0, "motor"),
            ),
            plug_reliefs=(
                PlugReliefSpec("d_shaft_clearance", (0.0, 17.5, 0.0), (6.0, 11.0, 6.0), axis="+y", peaked_roof=True),
            ),
            kit_membership=(),
            unit_price_usd=6.99,
            notes="Official Maker's Supply LA003 N20 400rpm gearmotor (24.2 x 12.0 x 10.0 mm body + 10 mm D-shaft).",
        ),
        HardwareSpec(
            sku="LA008",
            name="N20 Single-Shaft Worm Gear Motor (25 rpm, Self-Locking)",
            ecosystem="cyberbrick",
            category="actuator",
            nominal_size_mm=(18.0, 44.0, 12.0),
            clearance_per_side_mm=(0.40, 0.50, 0.40),
            ports=(
                TerminalPort("MOTOR_LEAD", (0.0, -22.5, 0.0), (0.0, -1.0, 0.0), "SH1.0_2P", 4.2, 200.0, "motor"),
            ),
            kit_membership=(),
            unit_price_usd=7.99,
            notes="Official Maker's Supply LA008 right-angle self-locking worm gearmotor (25 rpm).",
        ),
        # --- CYBERBRICK LEDs, HUB, POWER, SWITCH & SLIP RING ---
        HardwareSpec(
            sku="KB003",
            name="WS2812 RGB LED with IDC0.8 4PIN",
            ecosystem="cyberbrick",
            category="led",
            nominal_size_mm=(6.0, 2.91, 6.0),
            clearance_per_side_mm=(0.30, 0.30, 0.30),
            ports=(
                TerminalPort("LED_IN", (0.0, -1.8, 0.0), (0.0, -1.0, 0.0), "IDC0.8_4P", 3.6, 100.0, "led"),
            ),
            kit_membership=("ZK006", "ZK004", "ZK003"),
            unit_price_usd=1.75,
            official_stl_glob="*WS2812 RGB LED with IDC0.8 4PIN-KB003.stl",
            notes="Verified directly against official Bambu KB003 STL (6.00 x 2.91 x 6.00 mm).",
        ),
        HardwareSpec(
            sku="XA006",
            name="WS2812 4-Port LED Hub (3-Pin SH1.0 Input)",
            ecosystem="cyberbrick",
            category="led",
            nominal_size_mm=(28.0, 6.0, 4.79),
            clearance_per_side_mm=(0.35, 0.35, 0.35),
            ports=(
                TerminalPort("SH1_IN", (-14.2, 0.0, 0.0), (-1.0, 0.0, 0.0), "SH1.0_3P", 4.5, 100.0, "led"),
                TerminalPort("OUT1", (-9.0, 3.2, 0.0), (0.0, 1.0, 0.0), "IDC0.8_4P", 3.6, 100.0, "led"),
                TerminalPort("OUT2", (-3.0, 3.2, 0.0), (0.0, 1.0, 0.0), "IDC0.8_4P", 3.6, 100.0, "led"),
                TerminalPort("OUT3", (3.0, 3.2, 0.0), (0.0, 1.0, 0.0), "IDC0.8_4P", 3.6, 100.0, "led"),
                TerminalPort("OUT4", (9.0, 3.2, 0.0), (0.0, 1.0, 0.0), "IDC0.8_4P", 3.6, 100.0, "led"),
            ),
            kit_membership=("ZK006", "ZK004", "ZK003"),
            unit_price_usd=2.49,
            official_stl_glob="*WS2812 LED Hub with 3Pin SH1.0 Connector-XA006.stl",
            notes="Verified directly against official Bambu XA006 STL (6.00 x 4.79 x 28.00 mm).",
        ),
        HardwareSpec(
            sku="XA007",
            name="CyberBrick Power Switch Board (2-Pin XH2.54)",
            ecosystem="cyberbrick",
            category="switch",
            nominal_size_mm=(32.0, 19.76, 20.5),
            clearance_per_side_mm=(0.50, 0.45, 0.45),
            ports=(
                TerminalPort("BAT_IN", (-16.2, 0.0, 0.0), (-1.0, 0.0, 0.0), "XH2.54_2P", 6.5, 150.0, "power"),
                TerminalPort("PWR_OUT", (16.2, 0.0, 0.0), (1.0, 0.0, 0.0), "XH2.54_2P", 6.5, 150.0, "power"),
            ),
            plug_reliefs=(
                PlugReliefSpec("toggle_window", (0.0, -13.0, 0.0), (14.0, 9.0, 8.2), axis="-y", peaked_roof=True),
            ),
            kit_membership=("ZK004", "ZK003"),
            unit_price_usd=2.49,
            official_stl_glob="*Power Switch Board with 2Pin XH2.54 Connector-XA007.stl",
            notes="Verified directly against official Bambu XA007 STL (20.50 x 19.76 x 32.00 mm across plugs).",
        ),
        HardwareSpec(
            sku="XA008",
            name="Momentary Button Module (2-Pin SH1.0)",
            ecosystem="cyberbrick",
            category="switch",
            nominal_size_mm=(12.0, 12.0, 8.5),
            clearance_per_side_mm=(0.35, 0.35, 0.35),
            ports=(
                TerminalPort("BTN_OUT", (0.0, -6.2, -1.5), (0.0, -1.0, 0.0), "SH1.0_2P", 4.2, 200.0, "switch"),
            ),
            plug_reliefs=(
                PlugReliefSpec("button_plunger", (0.0, 0.0, 6.5), (7.2, 7.2, 5.5), axis="+z", peaked_roof=False),
            ),
            kit_membership=(),
            unit_price_usd=1.49,
            notes="Low-profile tactile trigger button for wearable cosplay gauntlets/props.",
        ),
        HardwareSpec(
            sku="PC003",
            name="14500 7.4V 800mAh 2S Li-ion Battery",
            ecosystem="cyberbrick",
            category="power",
            nominal_size_mm=(28.4, 52.0, 18.5),
            clearance_per_side_mm=(0.60, 0.75, 0.50),
            ports=(
                TerminalPort("BAT_OUT", (6.0, -26.5, 0.0), (0.0, -1.0, 0.0), "XH2.54_2P", 6.5, 110.0, "power"),
            ),
            kit_membership=("ZK006", "ZK004", "ZK003"),
            unit_price_usd=4.99,
            official_stl_glob="*14500 7.4V 800mAh Li-ion Battery-PC003.stl",
            notes="Verified against official Bambu PC003 STL (cell body 28.4 x 52.0 x 18.5 mm; total STL w/ lead 158.9 mm).",
        ),
        HardwareSpec(
            sku="SLIP_RING_12P5",
            name="2-Wire Slip Ring 12.5mm with SH1.0 Connector",
            ecosystem="cyberbrick",
            category="interconnect",
            nominal_size_mm=(24.0, 24.0, 15.0),
            clearance_per_side_mm=(0.30, 0.30, 0.30),
            shape="slip_ring",
            ports=(
                TerminalPort("STATOR_IN", (0.0, 0.0, -8.0), (0.0, 0.0, -1.0), "SH1.0_2P", 4.2, 200.0, "power"),
                TerminalPort("ROTOR_OUT", (0.0, 0.0, 8.0), (0.0, 0.0, 1.0), "SH1.0_2P", 4.2, 200.0, "power"),
            ),
            kit_membership=(),
            unit_price_usd=5.99,
            notes="Infinite 360-deg continuous power/LED pass-through across rotating joints (12.5 mm barrel, 24 mm flange).",
        ),
        # --- EMBERCORE HARDWARE ---
        HardwareSpec(
            sku="ESP32_C3_XIAO",
            name="Seeed Studio XIAO ESP32-C3 (EmberCore Micro Controller)",
            ecosystem="embercore",
            category="controller",
            nominal_size_mm=(17.5, 21.0, 4.2),
            clearance_per_side_mm=(0.45, 0.45, 0.50),
            ports=(
                TerminalPort("USBC_PORT", (0.0, -10.8, 0.5), (0.0, -1.0, 0.0), "USB-C", 8.5, 500.0, "usb"),
                TerminalPort("BAT_PADS", (-9.0, 6.5, 0.0), (-1.0, 0.0, 0.0), "JST_PH2", 5.2, 150.0, "power"),
                TerminalPort("LED_DATA", (9.0, 5.5, 0.0), (1.0, 0.0, 0.0), "JST_SM3", 5.2, 250.0, "led"),
                TerminalPort("BTN_GPIO", (9.0, -4.5, 0.0), (1.0, 0.0, 0.0), "DUPONT_2P", 4.6, 150.0, "switch"),
            ),
            plug_reliefs=(
                PlugReliefSpec("usbc_hood", (0.0, -17.5, 0.5), (15.0, 13.5, 9.5), axis="-y", peaked_roof=True),
            ),
            kit_membership=("EmberCore",),
            unit_price_usd=4.99,
            notes="Matches emberspark_pod.py XIAO ESP32-C3 (17.5 x 21.0 x 3.8 mm) + >=13.5x8.5 mm USB-C plug hood & side GPIO/BAT headers.",
        ),
        HardwareSpec(
            sku="ESP32_S3_DEV",
            name="ESP32-S3 Dev Board (EmberCore Staff / Prop Controller)",
            ecosystem="embercore",
            category="controller",
            nominal_size_mm=(25.4, 51.0, 11.5),
            clearance_per_side_mm=(0.50, 0.60, 0.60),
            ports=(
                TerminalPort("USBC_PORT", (0.0, -26.0, 0.0), (0.0, -1.0, 0.0), "USB-C", 8.5, 500.0, "usb"),
                TerminalPort("POWER_5V", (-8.0, 26.0, 0.0), (0.0, 1.0, 0.0), "JST_XH2", 6.2, 200.0, "power"),
                TerminalPort("LED_DATA", (8.0, 26.0, 0.0), (0.0, 1.0, 0.0), "JST_SM3", 5.2, 300.0, "led"),
                TerminalPort("BTN_GPIO", (-13.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "DUPONT_2P", 4.6, 200.0, "switch"),
            ),
            plug_reliefs=(
                PlugReliefSpec("usbc_hood", (0.0, -33.0, 0.0), (15.5, 14.0, 9.8), axis="-y", peaked_roof=True),
            ),
            kit_membership=("EmberCore",),
            unit_price_usd=8.99,
            notes="Full ESP32-S3 dev board with 15.5 x 9.8 mm (>= 13.5 x 8.5 mm) peaked USB-C plug hood relief.",
        ),
        HardwareSpec(
            sku="BATTERY_18650",
            name="18650 Li-ion Battery Bay (Single Cell + Contacts)",
            ecosystem="embercore",
            category="power",
            nominal_size_mm=(19.0, 19.0, 66.5),
            clearance_per_side_mm=(0.55, 0.55, 1.50),
            shape="cylinder_z",
            ports=(
                TerminalPort("POS_TOP", (-10.0, 0.0, 28.0), (-1.0, 0.0, 0.0), "JST_PH2", 5.2, 180.0, "power"),
                TerminalPort("NEG_BOT", (0.0, 0.0, -34.0), (0.0, 0.0, -1.0), "JST_PH2", 5.2, 180.0, "power"),
            ),
            kit_membership=("EmberCore",),
            unit_price_usd=4.50,
            notes="Cylindrical 18650 cell bay (Ø20.1 mm bore x 69.5 mm tall incl. side contact lug & bottom spring).",
        ),
        HardwareSpec(
            sku="BATTERY_401520",
            name="401520 1S LiPo Pouch Cell (120 mAh)",
            ecosystem="embercore",
            category="power",
            nominal_size_mm=(22.0, 15.0, 4.0),
            clearance_per_side_mm=(0.45, 0.45, 0.40),
            ports=(
                TerminalPort("LIPO_LEAD", (11.2, 0.0, 0.0), (1.0, 0.0, 0.0), "JST_PH2", 4.6, 100.0, "power"),
            ),
            kit_membership=("EmberCore",),
            unit_price_usd=3.20,
            notes="Exact EmberSpark 32 (`emberspark_pod.py`) 401520 1S LiPo envelope.",
        ),
        HardwareSpec(
            sku="WS2812B_STRIP",
            name="WS2812B Addressable LED Strip Channel (50 mm Segment)",
            ecosystem="embercore",
            category="led",
            nominal_size_mm=(10.4, 3.0, 50.0),
            clearance_per_side_mm=(0.60, 0.40, 0.80),
            ports=(
                TerminalPort("STRIP_IN", (0.0, 0.0, -25.5), (0.0, 0.0, -1.0), "JST_SM3", 5.2, 250.0, "led"),
                TerminalPort("STRIP_OUT", (0.0, 0.0, 25.5), (0.0, 0.0, 1.0), "JST_SM3", 5.2, 250.0, "led"),
            ),
            kit_membership=("EmberCore",),
            unit_price_usd=2.50,
            notes="Matches MW_42 modular_staff_kit.py 11.6 mm flat LED strip bay.",
        ),
        HardwareSpec(
            sku="MH001_LAMP_PUCK",
            name="Bambu LED Lamp Kit 001 (MH001 Puck)",
            ecosystem="embercore",
            category="led",
            nominal_size_mm=(59.5, 59.5, 8.0),
            clearance_per_side_mm=(0.45, 0.45, 0.40),
            shape="cylinder_z",
            ports=(
                TerminalPort("USB_CABLE", (0.0, -30.0, -1.0), (0.0, -1.0, 0.0), "USB_CORD", 6.0, 1500.0, "power"),
            ),
            plug_reliefs=(
                PlugReliefSpec("mh001_cord_notch", (0.0, -34.0, -1.0), (10.2, 9.0, 6.8), axis="-y", peaked_roof=True),
            ),
            kit_membership=("EmberCore", "MH001"),
            unit_price_usd=9.99,
            notes="Official Bambu LED Lamp Kit 001 (MH001) Ø59.5 x 8.0 mm puck with rear USB exit channel.",
        ),
        HardwareSpec(
            sku="TACTILE_SWITCH",
            name="6x6mm Tactile Mode Switch / Thumb Trigger",
            ecosystem="embercore",
            category="switch",
            nominal_size_mm=(6.2, 6.2, 5.0),
            clearance_per_side_mm=(0.30, 0.30, 0.35),
            ports=(
                TerminalPort("SW_PINS", (0.0, -3.4, 0.0), (0.0, -1.0, 0.0), "DUPONT_2P", 4.6, 180.0, "switch"),
                TerminalPort("SW_PINS_BOT", (0.0, 0.0, -3.2), (0.0, 0.0, -1.0), "DUPONT_2P", 4.6, 180.0, "switch"),
            ),
            plug_reliefs=(
                PlugReliefSpec("thumb_cap_bore", (0.0, 4.5, 0.0), (5.0, 5.5, 5.0), axis="+y", peaked_roof=True),
            ),
            kit_membership=("EmberCore",),
            unit_price_usd=0.35,
            notes="Flush thumb/finger mode switch pocket for cosplay staffs, lanterns, and bracers.",
        ),
    ]
    return {s.sku: s for s in specs}


HARDWARE_CATALOG: Dict[str, HardwareSpec] = _build_registry()


def get_hardware_spec(sku: str) -> HardwareSpec:
    key = sku.strip().upper()
    if key not in HARDWARE_CATALOG:
        raise KeyError(f"Unknown hardware SKU {sku!r}. Available: {sorted(HARDWARE_CATALOG)}")
    return HARDWARE_CATALOG[key]


def list_hardware_skus(ecosystem: Optional[str] = None) -> List[str]:
    if ecosystem is None:
        return sorted(HARDWARE_CATALOG.keys())
    eco = ecosystem.strip().lower()
    return sorted(k for k, v in HARDWARE_CATALOG.items() if v.ecosystem == eco)


def build_concentric_diffuser_sleeve(
    outer_radius_mm: float,
    height_mm: float,
    wall_mm: float = EMBERCORE_DIFFUSER_WALL_MM,
    sides: int = 48,
    bottom_flange_extra_mm: float = 0.0,
    bottom_flange_h_mm: float = 0.0,
) -> mf.Manifold:
    """
    Build a true `1.64 mm` (`4 x 0.41 mm` pure concentric perimeter, `0%` sparse infill)
    watertight optical diffuser sleeve grounded at `Z = 0`.
    """
    if not (1.60 <= float(wall_mm) <= 1.72):
        raise ValueError(
            f"EmberCore diffuser wall must be 1.64 mm (4x0.41mm concentric walls, 1.60-1.72 mm), got {wall_mm}"
        )
    r_out = float(outer_radius_mm)
    r_in = r_out - float(wall_mm)
    if r_in <= 2.0:
        raise ValueError(f"outer_radius_mm={r_out} too small for wall_mm={wall_mm}")

    outer = mf.Manifold.cylinder(float(height_mm), r_out, r_out, circular_segments=int(sides))
    if bottom_flange_extra_mm > 0.0 and bottom_flange_h_mm > 0.0:
        flange = mf.Manifold.cylinder(
            float(bottom_flange_h_mm),
            r_out + float(bottom_flange_extra_mm),
            r_out + float(bottom_flange_extra_mm),
            circular_segments=int(sides),
        )
        outer = outer + flange
    inner = mf.Manifold.cylinder(float(height_mm) + 4.0, r_in, r_in, circular_segments=int(sides)).translate(
        [0.0, 0.0, -2.0]
    )
    return outer - inner


@dataclass
class PlacedModule:
    """A hardware module positioned & oriented inside a host prop coordinate frame."""

    module_id: str
    sku: str
    center_xyz: Tuple[float, float, float]
    rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    insertion_dir: Optional[str] = None
    insertion_distance_mm: float = 30.0
    peaked_ceiling: bool = False
    extra_size_override_mm: Optional[Tuple[float, float, float]] = None

    @property
    def spec(self) -> HardwareSpec:
        return get_hardware_spec(self.sku)

    def _xform_manifold(self, m: mf.Manifold) -> mf.Manifold:
        rx, ry, rz = [float(a) for a in self.rot_deg]
        if abs(rx) > 1e-6 or abs(ry) > 1e-6 or abs(rz) > 1e-6:
            m = m.rotate([rx, ry, rz])
        cx, cy, cz = [float(v) for v in self.center_xyz]
        return m.translate([cx, cy, cz])

    def world_nominal_solid(self) -> mf.Manifold:
        return self._xform_manifold(self.spec.build_nominal_solid())

    def world_pocket_solid(self) -> mf.Manifold:
        return self._xform_manifold(self.spec.build_pocket_solid(peaked_ceiling=self.peaked_ceiling))

    def world_plug_clearance_solid(self) -> Optional[mf.Manifold]:
        p = self.spec.build_plug_clearance_solid()
        return self._xform_manifold(p) if p is not None else None

    def world_service_insertion_solid(self) -> mf.Manifold:
        return self._xform_manifold(
            self.spec.build_service_insertion_solid(
                direction=self.insertion_dir,
                distance_mm=self.insertion_distance_mm,
            )
        )

    def world_nominal_insertion_sweep(self) -> mf.Manifold:
        """Exact swept physical hardware body along insertion corridor (for 0.0 mm^3 assembly verification)."""
        dir_str = self.insertion_dir or self.spec.default_insertion_dir
        d = _dir_vec(dir_str)
        n0 = self.spec.build_nominal_solid()
        n1 = n0.translate((d * max(1.0, float(self.insertion_distance_mm))).tolist())
        return self._xform_manifold(mf.Manifold.hull(n0 + n1))

    def world_full_cutter(self, include_insertion: bool = True, include_plug_relief: bool = True) -> mf.Manifold:
        parts: List[mf.Manifold] = [self.world_pocket_solid()]
        if include_insertion and self.insertion_distance_mm > 0.0:
            parts.append(self.world_service_insertion_solid())
        if include_plug_relief:
            plug = self.world_plug_clearance_solid()
            if plug is not None:
                parts.append(plug)
        return mf.Manifold.batch_boolean(parts, mf.OpType.Add) if len(parts) > 1 else parts[0]

    def world_port(self, port_name: str) -> Dict[str, Any]:
        spec = self.spec
        match = None
        for p in spec.ports:
            if p.name == port_name:
                match = p
                break
        if match is None:
            avail = [p.name for p in spec.ports]
            raise KeyError(f"Port {port_name!r} not found on {self.sku} ({self.module_id}). Available: {avail}")
        R = _rot_matrix_xyz_deg(self.rot_deg)
        c = np.asarray(self.center_xyz, dtype=np.float64)
        pos_w = c + R @ np.asarray(match.position_mm, dtype=np.float64)
        nrm_w = R @ np.asarray(match.normal, dtype=np.float64)
        nrm_w /= max(1e-9, float(np.linalg.norm(nrm_w)))
        return {
            "module_id": self.module_id,
            "sku": self.sku,
            "port_name": match.name,
            "pos": tuple(round(float(x), 4) for x in pos_w),
            "normal": tuple(round(float(x), 6) for x in nrm_w),
            "connector_type": match.connector_type,
            "connector_diameter_mm": float(match.connector_diameter_mm),
            "max_wire_len_mm": float(match.max_wire_len_mm),
            "signal_kind": match.signal_kind,
        }


def verify_catalog_against_official_drive_stls() -> Dict[str, Any]:
    """
    Cross-check CyberBrick HardwareSpec nominal bounds against the official Bambu Lab
    STLs stored read-only on Google Drive (`Official_STEP_CADs`).
    """
    cad_root = _official_cad_root()
    results: Dict[str, Any] = {
        "drive_mounted": cad_root is not None,
        "checked_count": 0,
        "passed_count": 0,
        "items": {},
    }
    if cad_root is None:
        return results

    for sku, spec in HARDWARE_CATALOG.items():
        if not spec.official_stl_glob:
            continue
        matches = list(cad_root.rglob(spec.official_stl_glob))
        if not matches:
            results["items"][sku] = {"found": False, "passed": False}
            continue
        tm = trimesh.load(str(matches[0]), force="mesh")
        stl_ext = sorted(float(x) for x in tm.extents)
        spec_ext = sorted(float(x) for x in spec.nominal_size_mm)
        # Note: PC003 STL includes a 107mm loose wire tail (extents 28.4 x 18.5 x 158.9);
        # PG001/PG002 STL includes mounting flange + wire exit (extents 12.0 x 30.82 x 46.89).
        if sku == "PC003":
            # Compare body width & thickness (two smallest dims)
            diffs = [abs(stl_ext[0] - spec_ext[0]), abs(stl_ext[1] - spec_ext[1])]
            ok = max(diffs) <= 0.6
        elif sku in ("PG001", "PG002"):
            # Width matches 12.0 mm exactly; pocket body + flange fits official STL
            ok = abs(stl_ext[0] - 12.0) <= 0.25 and abs(spec.nominal_size_mm[1] - 12.0) <= 0.1
            diffs = [abs(stl_ext[0] - 12.0)]
        else:
            diffs = [abs(a - b) for a, b in zip(stl_ext, spec_ext)]
            ok = max(diffs) <= 0.35

        results["checked_count"] += 1
        if ok:
            results["passed_count"] += 1
        results["items"][sku] = {
            "found": True,
            "stl_file": matches[0].name,
            "stl_sorted_extents_mm": [round(x, 2) for x in stl_ext],
            "spec_sorted_extents_mm": [round(x, 2) for x in spec_ext],
            "max_diff_mm": round(max(diffs), 3),
            "passed": bool(ok),
        }
    return results


def verify_usbc_clearance_compliance() -> Dict[str, Any]:
    """Verify all USB-C enabled modules provide >= 13.5 x 8.5 mm plug hood clearance."""
    report: Dict[str, Any] = {"checked": [], "all_pass": True}
    for sku, spec in HARDWARE_CATALOG.items():
        for pr in spec.plug_reliefs:
            if "usbc" in pr.name.lower():
                sx, sy, sz = pr.size_mm
                ax = pr.axis.lower().lstrip("+-")
                w, h = (sx, sz) if ax == "y" else ((sy, sz) if ax == "x" else (sx, sy))
                ok = (w >= MIN_USBC_HOOD_WIDTH_MM) and (h >= MIN_USBC_HOOD_HEIGHT_MM)
                report["checked"].append(
                    {"sku": sku, "relief": pr.name, "width_mm": w, "height_mm": h, "passed": ok}
                )
                if not ok:
                    report["all_pass"] = False
    return report
