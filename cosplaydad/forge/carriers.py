"""
6 Anatomical Parametric Carrier Surfaces (`cosplaydad/forge/carriers.py`)
=========================================================================
Parameterized directly from `BodySpec` (mm) so every armor slot—both
Programmatic (`V3–V8` + multi-slot generators) and Processed-Mesh refits—
wraps smoothly around the wearer's real anatomy with configurable `padding_mm`.

All carriers expose:
  - `eval_xyz(u, v, z_n)` -> `(N, 3)` world coordinates on the carrier
  - `eval_frame(u, v)`    -> `(p0, tu, tv, n_hat)` local tangent frame
  - `build_inner_bore_cutter(extra_clearance_mm)` -> watertight `manifold3d.Manifold`
  - `tightest_ring_slice_z()` -> height for the 5 mm printable Fit-Test Ring
  - `cross_section_poly_2d(z)` -> 2D closed polygon `(N, 2)` in mm for Fit Rings
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.forge.body_spec import BodySpec, half_axes_from_circ


def _smoothstep(x: np.ndarray | float) -> np.ndarray:
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _loft_closed_rings(rings: list[np.ndarray]) -> mf.Manifold:
    """Loft a sequence of equal-length 3D closed rings into a watertight `manifold3d.Manifold`."""
    n_r = len(rings)
    m = len(rings[0])
    verts: list[np.ndarray] = [np.mean(rings[0], axis=0)]
    for r in rings:
        verts.extend(r)
    verts.append(np.mean(rings[-1], axis=0))
    verts_arr = np.asarray(verts, dtype=np.float64)

    faces: list[list[int]] = []
    for k in range(m):
        kn = (k + 1) % m
        faces.append([0, 1 + kn, 1 + k])
    for i in range(n_r - 1):
        b0 = 1 + i * m
        b1 = 1 + (i + 1) * m
        for k in range(m):
            kn = (k + 1) % m
            faces.append([b0 + k, b0 + kn, b1 + kn])
            faces.append([b0 + k, b1 + kn, b1 + k])
    top_idx = len(verts_arr) - 1
    last_b = 1 + (n_r - 1) * m
    for k in range(m):
        kn = (k + 1) % m
        faces.append([top_idx, last_b + k, last_b + kn])

    tm = trimesh.Trimesh(vertices=verts_arr, faces=np.asarray(faces, dtype=np.int64), process=True)
    if tm.volume < 0:
        tm.invert()
    trimesh.repair.fix_normals(tm)
    return mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )


def _super_ellipse_ring(
    cx: float,
    cy: float,
    cz: float,
    rx: float,
    ry: float,
    n: int = 72,
    sq_exp: float = 2.08,
    anterior_bulge: float = 0.0,
) -> np.ndarray:
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    ct, st = np.cos(th), np.sin(th)
    r_mod = (np.abs(ct) ** sq_exp + np.abs(st) ** sq_exp) ** (-1.0 / sq_exp)
    x = cx + rx * ct * r_mod
    y = cy + ry * st * r_mod
    if anterior_bulge != 0.0:
        y = y - anterior_bulge * np.maximum(0.0, -st) ** 1.7
    z = np.full(n, cz, dtype=np.float64)
    return np.column_stack([x, y, z])


class BaseCarrier:
    """Common interface for all 6 CosplayDad3D anatomical carriers."""

    slot_name: str = "generic"

    def eval_xyz(self, u: np.ndarray, v: np.ndarray, z: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def eval_frame(self, u: np.ndarray, v: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        z0 = np.zeros_like(u_a)
        p0 = self.eval_xyz(u_a, v_a, z0)
        eps = 0.25
        tu = (self.eval_xyz(u_a + eps, v_a, z0) - self.eval_xyz(u_a - eps, v_a, z0)) / (2.0 * eps)
        tv = (self.eval_xyz(u_a, v_a + eps, z0) - self.eval_xyz(u_a, v_a - eps, z0)) / (2.0 * eps)
        tu /= np.maximum(np.linalg.norm(tu, axis=1, keepdims=True), 1e-9)
        tv /= np.maximum(np.linalg.norm(tv, axis=1, keepdims=True), 1e-9)
        n_hat = self.eval_xyz(u_a, v_a, np.ones_like(u_a)) - p0
        n_hat /= np.maximum(np.linalg.norm(n_hat, axis=1, keepdims=True), 1e-9)
        return p0, tu, tv, n_hat

    def cross_section_poly_2d(self, z_mm: float, n: int = 80) -> np.ndarray:
        raise NotImplementedError

    def build_inner_bore_cutter(self, extra_clearance_mm: float = 0.0) -> mf.Manifold:
        raise NotImplementedError

    def tightest_ring_slice_z(self) -> float:
        return 24.0


@dataclass
class BracerCarrier(BaseCarrier):
    """
    Ergonomic tapered elliptical forearm vambrace carrier (`-Y` dorsal crest, `+Y` volar open).
    Parameterized directly from `BodySpec` wrist/forearm circumferences & length.
    Guarantees `>= 62 mm` adult clear wrist width when `padding_mm >= 5`.
    """

    slot_name: str = "bracers"
    height_mm: float = 213.0
    rx_wrist: float = 33.5
    ry_wrist: float = 26.2
    rx_upper: float = 45.2
    ry_upper: float = 36.2
    wrist_flare_mm: float = 1.4
    dorsal_camber_mm: float = 2.35
    dorsal_chamber_mm: float = 1.5
    arc_ref_r: float = 40.0

    @classmethod
    def from_body(cls, body: BodySpec, embercore_mode: bool = False) -> "BracerCarrier":
        pad = float(body.padding_mm) * 0.55  # bracers use thinner snug neoprene/linen liner
        wr_x, wr_y = half_axes_from_circ(body.wrist_circ_mm, depth_to_width=0.72)
        up_x, up_y = half_axes_from_circ(body.forearm_upper_circ_mm, depth_to_width=0.84)
        length = max(160.0, min(248.0, body.forearm_len_mm * 0.815))
        rx_w = max(28.5, wr_x + pad)
        ry_w = max(22.0, wr_y + pad)
        rx_u = max(rx_w + 8.0, up_x + pad)
        ry_u = max(ry_w + 6.5, up_y + pad)
        return cls(
            height_mm=round(length, 2),
            rx_wrist=round(rx_w, 2),
            ry_wrist=round(ry_w, 2),
            rx_upper=round(rx_u, 2),
            ry_upper=round(ry_u, 2),
            dorsal_chamber_mm=5.2 if embercore_mode else 1.45,
            arc_ref_r=round(max(34.0, 0.5 * (rx_w + rx_u)), 2),
        )

    def _radial_fields(self, u: np.ndarray, v: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        t = np.clip(v / max(1.0, self.height_mm - 20.0), -0.15, 1.25)
        th = u / self.arc_ref_r
        ct = np.cos(np.clip(th, -0.72 * math.pi, 0.72 * math.pi))
        ct_pos = np.maximum(0.0, ct)

        s_cone = np.clip((v - 14.0) / max(1.0, self.height_mm - 40.0), -0.10, 1.08)
        s_cone_pos = np.maximum(0.0, s_cone)
        rx = self.rx_wrist + (self.rx_upper - self.rx_wrist) * (s_cone_pos ** 0.92)
        ry = self.ry_wrist + (self.ry_upper - self.ry_wrist) * (s_cone_pos ** 0.94)
        rx = rx + self.wrist_flare_mm * _smoothstep((0.12 - np.clip(t, 0.0, 1.0)) / 0.12)
        body_sin = np.sin(math.pi * np.clip((v - 8.0) / max(1.0, self.height_mm - 28.0), 0.0, 1.0))
        ry = ry + self.dorsal_camber_mm * body_sin * (ct_pos ** 1.35) + self.dorsal_chamber_mm * (ct_pos ** 1.75)
        return rx, ry

    def eval_xyz(self, u: np.ndarray, v: np.ndarray, z: np.ndarray) -> np.ndarray:
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        z_a = np.asarray(z, dtype=np.float64)
        rx, ry = self._radial_fields(u_a, v_a)
        th = u_a / self.arc_ref_r
        st, ct = np.sin(th), np.cos(th)
        px0 = rx * st
        py0 = -ry * ct
        nx = st / np.maximum(rx, 1e-6)
        ny = -ct / np.maximum(ry, 1e-6)
        nn = np.hypot(nx, ny)
        return np.column_stack([px0 + z_a * (nx / np.maximum(nn, 1e-9)), py0 + z_a * (ny / np.maximum(nn, 1e-9)), v_a])

    def cross_section_poly_2d(self, z_mm: float, n: int = 80) -> np.ndarray:
        rx, ry = self._radial_fields(np.array([0.0]), np.array([z_mm]))
        ring = _super_ellipse_ring(0.0, 0.0, 0.0, float(rx[0]), float(ry[0]), n=n, sq_exp=2.08)
        return ring[:, :2]

    def build_inner_bore_cutter(self, extra_clearance_mm: float = 0.0) -> mf.Manifold:
        zs = np.linspace(-45.0, self.height_mm + 55.0, 40)
        rings = []
        for z in zs:
            rx, ry = self._radial_fields(np.array([0.0]), np.array([z]))
            rings.append(_super_ellipse_ring(0.0, 0.0, float(z), float(rx[0]) + extra_clearance_mm, float(ry[0]) + extra_clearance_mm, n=64, sq_exp=2.06))
        return _loft_closed_rings(rings)

    def tightest_ring_slice_z(self) -> float:
        return 22.0


@dataclass
class PauldronCarrier(BaseCarrier):
    """
    Compound elliptical shoulder dome carrier (`-Y` outer lateral deltoid, `+Y` medial open toward neck).
    Parameterized from `BodySpec.shoulder_width_mm` & `padding_mm`.
    """

    slot_name: str = "shoulders"
    span_ap_mm: float = 195.0      # anterior-posterior shell arc length
    span_drop_mm: float = 198.0    # medial-to-lower-bicep drop
    dome_rx: float = 82.0          # AP half-axis
    dome_ry: float = 72.0          # Lateral depth half-axis
    dome_rz: float = 96.0          # Vertical cap curvature

    @classmethod
    def from_body(cls, body: BodySpec) -> "PauldronCarrier":
        s = body.shoulder_width_mm / 492.0
        pad = float(body.padding_mm)
        return cls(
            span_ap_mm=round(192.0 * s + pad, 2),
            span_drop_mm=round(196.0 * s + pad, 2),
            dome_rx=round(79.0 * s + pad * 0.7, 2),
            dome_ry=round(68.0 * s + pad * 0.7, 2),
            dome_rz=round(94.0 * s + pad * 0.6, 2),
        )

    def eval_xyz(self, u: np.ndarray, v: np.ndarray, z: np.ndarray) -> np.ndarray:
        """
        u ∈ [-span_ap/2, +span_ap/2] -> AP sweep angle φ
        v ∈ [0, span_drop] -> Elevation θ from upper bicep rim (low) up over acromion dome (high)
        """
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        z_a = np.asarray(z, dtype=np.float64)
        phi = np.clip(u_a / max(1.0, self.dome_rx * 1.08), -0.56 * math.pi, 0.56 * math.pi)
        t_v = np.clip(v_a / max(1.0, self.span_drop_mm), 0.0, 1.0)
        elev = -0.34 * math.pi + t_v * (0.76 * math.pi)  # lower lateral cuff -> top acromion ridge
        ce, se = np.cos(elev), np.sin(elev)
        cp, sp = np.cos(phi), np.sin(phi)
        x0 = self.dome_rx * ce * sp
        y0 = -self.dome_ry * ce * cp
        z0 = self.dome_rz * (se + 0.34 * math.pi / 2.2) + 88.0
        nx = ce * sp / self.dome_rx
        ny = -ce * cp / self.dome_ry
        nz = se / self.dome_rz
        nn = np.sqrt(nx * nx + ny * ny + nz * nz)
        return np.column_stack([x0 + z_a * nx / np.maximum(nn, 1e-9), y0 + z_a * ny / np.maximum(nn, 1e-9), z0 + z_a * nz / np.maximum(nn, 1e-9)])

    def cross_section_poly_2d(self, z_mm: float, n: int = 80) -> np.ndarray:
        return _super_ellipse_ring(0.0, 0.0, 0.0, self.dome_rx, self.dome_ry, n=n, sq_exp=2.0)[:, :2]

    def build_inner_bore_cutter(self, extra_clearance_mm: float = 0.0) -> mf.Manifold:
        return mf.Manifold.sphere(1.0, 48).scale([
            self.dome_rx + extra_clearance_mm,
            self.dome_ry + extra_clearance_mm,
            self.dome_rz + extra_clearance_mm,
        ]).translate([0.0, 0.0, 88.0])

    def tightest_ring_slice_z(self) -> float:
        return 60.0


@dataclass
class CuirassCarrier(BaseCarrier):
    """
    Anatomical chest/ribcage/waist super-elliptical cuirass carrier (`-Y` anterior front plate).
    Adapts cleanly between masculine pectoral plane and feminine bust camber (`silhouette_fem`).
    """

    slot_name: str = "chest"
    height_mm: float = 340.0       # waist line -> clavicle collar
    chest_rx: float = 188.0
    chest_ry: float = 132.0
    waist_rx: float = 166.0
    waist_ry: float = 120.0
    fem_camber: float = 0.0
    arc_ref_r: float = 162.0

    @classmethod
    def from_body(cls, body: BodySpec) -> "CuirassCarrier":
        pad = float(body.padding_mm)
        fem = float(body.silhouette_fem)
        ch_x, ch_y = half_axes_from_circ(body.chest_circ_mm, depth_to_width=0.70 + 0.06 * fem)
        wa_x, wa_y = half_axes_from_circ(body.waist_circ_mm, depth_to_width=0.72 - 0.04 * fem)
        h = max(240.0, min(390.0, body.height_mm * 0.194))
        return cls(
            height_mm=round(h, 2),
            chest_rx=round(ch_x + pad, 2),
            chest_ry=round(ch_y + pad, 2),
            waist_rx=round(wa_x + pad, 2),
            waist_ry=round(wa_y + pad, 2),
            fem_camber=round(fem, 3),
            arc_ref_r=round(0.5 * (ch_x + ch_y) + pad, 2),
        )

    def _torso_radii(self, v: np.ndarray, th: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        t = np.clip(v / max(1.0, self.height_mm), 0.0, 1.0)
        # Waist (t=0) -> peak chest/bust (t=0.68) -> clavicle taper (t=1.0)
        chest_env = np.sin(np.clip(t / 0.85, 0.0, 1.0) * math.pi * 0.72) ** 1.15
        clav_taper = _smoothstep((t - 0.82) / 0.18)
        rx = self.waist_rx + (self.chest_rx - self.waist_rx) * chest_env - 18.0 * clav_taper
        ry = self.waist_ry + (self.chest_ry - self.waist_ry) * chest_env - 16.0 * clav_taper
        # Feminine twin bust camber smoothly added anterior (-Y) around t=0.62
        if self.fem_camber > 0.01:
            bust_z = np.exp(-((t - 0.62) / 0.18) ** 2)
            lobe_l = np.exp(-((th - 0.36) / 0.24) ** 2)
            lobe_r = np.exp(-((th + 0.36) / 0.24) ** 2)
            ry = ry + (24.0 * self.fem_camber) * bust_z * (lobe_l + lobe_r)
        return rx, ry

    def eval_xyz(self, u: np.ndarray, v: np.ndarray, z: np.ndarray) -> np.ndarray:
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        z_a = np.asarray(z, dtype=np.float64)
        th = np.clip(u_a / max(1.0, self.arc_ref_r), -0.58 * math.pi, 0.58 * math.pi)
        rx, ry = self._torso_radii(v_a, th)
        st, ct = np.sin(th), np.cos(th)
        px0 = rx * st
        py0 = -ry * ct
        nx = st / np.maximum(rx, 1e-6)
        ny = -ct / np.maximum(ry, 1e-6)
        nn = np.hypot(nx, ny)
        return np.column_stack([px0 + z_a * (nx / np.maximum(nn, 1e-9)), py0 + z_a * (ny / np.maximum(nn, 1e-9)), v_a])

    def cross_section_poly_2d(self, z_mm: float, n: int = 96) -> np.ndarray:
        th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
        rx, ry = self._torso_radii(np.full(n, z_mm), np.clip(np.where(th > math.pi, th - 2 * math.pi, th), -1.5, 1.5))
        return np.column_stack([rx * np.sin(th), -ry * np.cos(th)])

    def build_inner_bore_cutter(self, extra_clearance_mm: float = 0.0) -> mf.Manifold:
        zs = np.linspace(-30.0, self.height_mm + 40.0, 34)
        rings = []
        th = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
        th_c = np.where(th > math.pi, th - 2 * math.pi, th)
        for z in zs:
            rx, ry = self._torso_radii(np.full(72, float(z)), th_c)
            rings.append(np.column_stack([
                (rx + extra_clearance_mm) * np.sin(th),
                -(ry + extra_clearance_mm) * np.cos(th),
                np.full(72, float(z)),
            ]))
        return _loft_closed_rings(rings)

    def tightest_ring_slice_z(self) -> float:
        return round(self.height_mm * 0.65, 1)


@dataclass
class GreaveCarrier(BaseCarrier):
    """
    Anatomical shin/calf greave carrier (`-Y` anterior shin crest keel, `+Y` calf open).
    Parameterized from `BodySpec` ankle/calf circumferences & shin length.
    """

    slot_name: str = "greaves"
    height_mm: float = 340.0
    ankle_rx: float = 40.5
    ankle_ry: float = 37.5
    calf_rx: float = 64.0
    calf_ry: float = 62.0
    arc_ref_r: float = 54.0

    @classmethod
    def from_body(cls, body: BodySpec) -> "GreaveCarrier":
        pad = float(body.padding_mm) * 0.65
        ax, ay = half_axes_from_circ(body.ankle_circ_mm, depth_to_width=0.92)
        cx, cy = half_axes_from_circ(body.calf_circ_mm, depth_to_width=0.96)
        h = max(235.0, min(390.0, body.shin_len_mm * 0.87))
        return cls(
            height_mm=round(h, 2),
            ankle_rx=round(ax + pad, 2),
            ankle_ry=round(ay + pad, 2),
            calf_rx=round(cx + pad, 2),
            calf_ry=round(cy + pad, 2),
            arc_ref_r=round(0.5 * (ax + cx) + pad, 2),
        )

    def _shin_radii(self, v: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        t = np.clip(v / max(1.0, self.height_mm), 0.0, 1.0)
        # Calf peaks around t = 0.68 then tapers slightly into knee neck
        calf_env = np.sin(np.clip(t / 0.86, 0.0, 1.0) * math.pi * 0.68) ** 1.05
        ankle_flare = _smoothstep((0.12 - t) / 0.12) * 3.5
        rx = self.ankle_rx + (self.calf_rx - self.ankle_rx) * calf_env + ankle_flare
        ry = self.ankle_ry + (self.calf_ry - self.ankle_ry) * calf_env + ankle_flare * 0.7
        return rx, ry

    def eval_xyz(self, u: np.ndarray, v: np.ndarray, z: np.ndarray) -> np.ndarray:
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        z_a = np.asarray(z, dtype=np.float64)
        rx, ry = self._shin_radii(v_a)
        th = np.clip(u_a / max(1.0, self.arc_ref_r), -0.62 * math.pi, 0.62 * math.pi)
        st, ct = np.sin(th), np.cos(th)
        px0 = rx * st
        py0 = -ry * ct
        nx = st / np.maximum(rx, 1e-6)
        ny = -ct / np.maximum(ry, 1e-6)
        nn = np.hypot(nx, ny)
        return np.column_stack([px0 + z_a * (nx / np.maximum(nn, 1e-9)), py0 + z_a * (ny / np.maximum(nn, 1e-9)), v_a])

    def cross_section_poly_2d(self, z_mm: float, n: int = 80) -> np.ndarray:
        rx, ry = self._shin_radii(np.array([z_mm]))
        return _super_ellipse_ring(0.0, 0.0, 0.0, float(rx[0]), float(ry[0]), n=n, sq_exp=2.04)[:, :2]

    def build_inner_bore_cutter(self, extra_clearance_mm: float = 0.0) -> mf.Manifold:
        zs = np.linspace(-35.0, self.height_mm + 45.0, 36)
        rings = []
        for z in zs:
            rx, ry = self._shin_radii(np.array([z]))
            rings.append(_super_ellipse_ring(0.0, 0.0, float(z), float(rx[0]) + extra_clearance_mm, float(ry[0]) + extra_clearance_mm, n=64, sq_exp=2.04))
        return _loft_closed_rings(rings)

    def tightest_ring_slice_z(self) -> float:
        return 32.0


@dataclass
class HelmetCarrier(BaseCarrier):
    """
    Cranial helmet dome + brow arch carrier (`-Y` anterior visor face).
    Calibrated from `head_circ_mm + padding_mm` against `Adult_Cosplay_Head_Mannequin_mm`.
    """

    slot_name: str = "helmet"
    head_rx: float = 88.0
    head_ry: float = 109.0
    dome_rz: float = 122.0

    @classmethod
    def from_body(cls, body: BodySpec) -> "HelmetCarrier":
        pad = float(body.padding_mm)
        hx, hy = half_axes_from_circ(body.head_circ_mm, depth_to_width=1.24)
        return cls(
            head_rx=round(hx + pad, 2),
            head_ry=round(hy + pad, 2),
            dome_rz=round(hy * 1.12 + pad, 2),
        )

    def eval_xyz(self, u: np.ndarray, v: np.ndarray, z: np.ndarray) -> np.ndarray:
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        z_a = np.asarray(z, dtype=np.float64)
        az = np.clip(u_a / max(1.0, self.head_rx), -math.pi, math.pi)
        el = np.clip(v_a / max(1.0, self.dome_rz), -0.35 * math.pi, 0.49 * math.pi)
        ce, se = np.cos(el), np.sin(el)
        sa, ca = np.sin(az), np.cos(az)
        x0 = self.head_rx * ce * sa
        y0 = -self.head_ry * ce * ca
        z0 = self.dome_rz * se + 60.0
        nx = ce * sa / self.head_rx
        ny = -ce * ca / self.head_ry
        nz = se / self.dome_rz
        nn = np.sqrt(nx * nx + ny * ny + nz * nz)
        return np.column_stack([x0 + z_a * nx / np.maximum(nn, 1e-9), y0 + z_a * ny / np.maximum(nn, 1e-9), z0 + z_a * nz / np.maximum(nn, 1e-9)])

    def cross_section_poly_2d(self, z_mm: float, n: int = 88) -> np.ndarray:
        return _super_ellipse_ring(0.0, 0.0, 0.0, self.head_rx, self.head_ry, n=n, sq_exp=2.04)[:, :2]

    def build_inner_bore_cutter(self, extra_clearance_mm: float = 0.0) -> mf.Manifold:
        return mf.Manifold.sphere(1.0, 56).scale([
            self.head_rx + extra_clearance_mm,
            self.head_ry + extra_clearance_mm,
            self.dome_rz + extra_clearance_mm,
        ]).translate([0.0, 0.0, 60.0])

    def tightest_ring_slice_z(self) -> float:
        return 60.0


@dataclass
class HandPropMount:
    """Ergonomic scale adapter for handheld `MW_42` modular staffs & weapons."""

    target_total_height_mm: float = 1840.0
    grip_od_max_mm: float = 66.5
    section_height_mm: float = 250.0
    section_count: int = 6

    @classmethod
    def from_body(cls, body: BodySpec) -> "HandPropMount":
        total = max(1450.0, min(2250.0, body.recommended_staff_height_mm()))
        sections = max(4, min(8, int(round(total / 250.0))))
        return cls(
            target_total_height_mm=round(total, 1),
            grip_od_max_mm=66.5 if body.wrist_circ_mm >= 160.0 else 61.5,
            section_height_mm=round(min(250.0, total / sections), 1),
            section_count=sections,
        )


def build_carrier_for_slot(slot: str, body: BodySpec, embercore_mode: bool = False) -> BaseCarrier:
    """Factory returning the calibrated parametric `CarrierSurface` for any armor slot."""
    if slot == "bracers":
        return BracerCarrier.from_body(body, embercore_mode=embercore_mode)
    if slot == "shoulders":
        return PauldronCarrier.from_body(body)
    if slot == "chest":
        return CuirassCarrier.from_body(body)
    if slot == "belt":
        # Belt/Tasset derives from hip/waist band of CuirassCarrier
        c = CuirassCarrier.from_body(body)
        return CuirassCarrier(
            slot_name="belt",
            height_mm=165.0,
            chest_rx=c.waist_rx + 8.0,
            chest_ry=c.waist_ry + 6.0,
            waist_rx=c.waist_rx + 4.0,
            waist_ry=c.waist_ry + 4.0,
            fem_camber=0.0,
            arc_ref_r=c.arc_ref_r,
        )
    if slot == "greaves":
        return GreaveCarrier.from_body(body)
    if slot == "helmet":
        return HelmetCarrier.from_body(body)
    return BracerCarrier.from_body(body, embercore_mode=embercore_mode)
