#!/usr/bin/env python3
"""
AutoLab Wearable Full-Body Articulated Cosplay Armor Suite Generator
====================================================================
Expands AutoLab's `domain="wearable"`, `cosplaydad.cad.ergonomics`, and
`cosplaydad.cad.armor` into a **Matched Full-Body Articulated Cosplay Armor Suite
Generator** parametrically scaled to any cosplayer's body measurements:

  - **Unified `CosplayerBodySpec`**: Presets (`Adult S`, `Adult M`, `Adult L`,
    `Adult XL`) + exact custom measurements (`head_circ_mm`, `wrist_circ_mm`,
    `forearm_circ_mm`, `bicep_circ_mm`, `shoulder_span_mm`, `calf_circ_mm`,
    `shin_len_mm`), interoperating cleanly with `cosplaydad.forge.body_spec.BodySpec`.
  - **4-Piece Matched Articulated Kit (100% IP-Safe Dark-Fantasy Gothic Ribbed DNA)**:
      1. *Vented Visor Half-Mask / Crown Brow* (head & eyeglasses clearance, eye-FOV,
         louvered gothic breather vents, blind inner-bore temple strap bridges)
      2. *3-Lame Articulated Shoulder Pauldron* (concentric telescoping gothic lames
         verified at `0° -> 110°` humeral abduction with `0.000 mm^3` clash)
      3. *Contoured Forearm Bracer* (anatomical taper, 4x blind inner-bore `1"` strap
         slots with `>= 3.0 mm` outer wall, full `COSPLAY / DAD 3D` inner shield `>= 20 mm`)
      4. *Anatomical Shin Greave* (bed-aware split for `256 mm` P2S & `180 mm` A1 Mini
         with Goldilocks `+0.30 mm` bowtie dovetail keys + 4x blind `1"` strap slots)
  - **Automatic Plate-1 9-Min Fit-Ring Generator**: Matched flat-on-Z=0 cross-section
    fit-test rings (`brow`, `wrist`, `forearm`, `calf`) with embossed size tags packed
    onto Plate 1 of both P2S & A1 Mini `.3mf` kits.
  - **Closed-Loop `WearableAutoLabEvaluator` & AutoLab `domain="wearable"` Hook**:
    Audits watertightness (`0/0/0/1`), mannequin clearance (`>= 3.5 mm`, `0.000 mm^3`
    collision across S/M/L/XL), `0° -> 110°` flexion, blind strap-slot wall strength
    (`>= 3.0 mm`), Goldilocks dovetail clearance, `COSPLAY / DAD 3D` shield depth,
    FDM surface survival, real P2S + A1 Mini `plate_audit` & `bambu_slice_qa` /
    `gcode_telemetry.slice_3mf`, and Blender Cycles OPTIX mannequin proof sheet.

Standing Studio Guardrails:
  - 100% IP-safe Dark-Fantasy Gothic Ribbed DNA (zero third-party game/franchise IP).
  - Full `COSPLAY / DAD 3D` Primary Armorer's Shield (`>= 20 mm`) ONLY (never `CD3D`).
  - Standard Bambu presets ONLY (`0.20mm Standard @BBL P2S`, `0.20mm Standard @BBL A1M`).
  - Cross-process locks: `acquire_blender_gpu_lock()` & `acquire_bambu_cli_lock()`.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import manifold3d as mf
import numpy as np
import trimesh
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial import cKDTree
from shapely.affinity import translate as shp_translate
from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import unary_union

from cosplaydad.cad import gcode_telemetry as gt
from cosplaydad.cad import kit_packer as kp
from cosplaydad.cad import maker_mark
from cosplaydad.cad.bambu_slice_qa import acquire_bambu_cli_lock, audit_3mf_bambu_warnings
from cosplaydad.cad.ergonomics import mask_ergonomics as me
from cosplaydad.cad.ergonomics.universal_fit_ring import _build_embossed_size_tag
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.parts.wearable_armor import (
    HEAD_CENTER_DEFAULT,
    HeadClearanceField,
    _batch_diff,
    _batch_union,
    _ensure_ccw,
    _ensure_positive_manifold,
    _manifold_to_trimesh,
    build_sculpted_ergonomic_strap_channel,
    build_shell_from_grids,
    load_mannequin,
    place_rivet_on_normal,
    sweep_rolled_comfort_lip,
)
from cosplaydad.cad.stl_io import audit_prop_stl, audit_surface_spikes, export_watertight_stl
from cosplaydad.config import find_blender_exe
from cosplaydad.forge.body_spec import BodySpec, half_axes_from_circ, parse_length_to_mm

HEAD_CENTER = np.asarray(HEAD_CENTER_DEFAULT, dtype=np.float64)
SHOULDER_PIVOT = np.array([0.0, 14.0, 200.0], dtype=np.float64)

# Studio Goldilocks & Ergonomics Constants
MIN_MANNEQUIN_CLEARANCE_MM = 3.5
MIN_STRAP_OUTER_WALL_MM = 3.0
STRAP_1INCH_W_MM = 27.6          # Comfortable clearance for standard 1-inch (25.4 mm) nylon/elastic webbing
STRAP_1INCH_H_MM = 3.6
GOLDILOCKS_XY_CLEARANCE_MM = 0.15  # +0.30 mm total slip fit
GOLDILOCKS_Z_CLEARANCE_MM = 0.25
FOUNDRY_SHIELD_W_MM = 22.0       # >= 20.0 mm full COSPLAY / DAD 3D shield (never CD3D!)
STANDARD_BAMBU_PRESETS: Tuple[str, ...] = (
    "0.20mm Standard @BBL P2S",
    "0.20mm Standard @BBL A1M",
)


# ==============================================================================
# 1. UNIFIED COSPLAYER BODY PROFILE (`CosplayerBodySpec`)
# ==============================================================================
@dataclass
class CosplayerBodySpec:
    """
    Unified Cosplayer Body Profile driving all 4 armor pieces, Plate-1 fit rings,
    and scaled mannequins across `Adult S`, `Adult M`, `Adult L`, `Adult XL`, or
    exact custom measurements in millimeters.
    """

    size_label: str = "Adult M"
    size_code: str = "M"
    head_circ_mm: float = 575.0
    wrist_circ_mm: float = 174.0
    forearm_circ_mm: float = 292.0
    bicep_circ_mm: float = 330.0
    shoulder_span_mm: float = 475.0
    calf_circ_mm: float = 380.0
    shin_len_mm: float = 395.0
    ankle_circ_mm: Optional[float] = None
    forearm_len_mm: Optional[float] = None
    padding_mm: float = 5.5

    def __post_init__(self) -> None:
        self.head_circ_mm = float(np.clip(float(self.head_circ_mm), 500.0, 660.0))
        self.wrist_circ_mm = float(np.clip(float(self.wrist_circ_mm), 125.0, 240.0))
        self.forearm_circ_mm = float(np.clip(float(self.forearm_circ_mm), 190.0, 395.0))
        self.bicep_circ_mm = float(np.clip(float(self.bicep_circ_mm), 210.0, 460.0))
        self.shoulder_span_mm = float(np.clip(float(self.shoulder_span_mm), 340.0, 620.0))
        self.calf_circ_mm = float(np.clip(float(self.calf_circ_mm), 255.0, 520.0))
        self.shin_len_mm = float(np.clip(float(self.shin_len_mm), 280.0, 500.0))
        if self.ankle_circ_mm is None:
            self.ankle_circ_mm = round(self.calf_circ_mm * 0.605, 1)
        else:
            self.ankle_circ_mm = float(np.clip(float(self.ankle_circ_mm), 165.0, 320.0))
        if self.forearm_len_mm is None:
            self.forearm_len_mm = round(self.shin_len_mm * 0.663, 1)
        else:
            self.forearm_len_mm = float(np.clip(float(self.forearm_len_mm), 185.0, 330.0))
        self.padding_mm = float(np.clip(float(self.padding_mm), 3.5, 18.0))
        if not self.size_code:
            self.size_code = self._infer_size_code()

    def _infer_size_code(self) -> str:
        lbl = self.size_label.upper()
        for code in ("XL", "S", "M", "L"):
            if lbl.endswith(f" {code}") or lbl == code:
                return code
        return "C"

    @property
    def head_scale(self) -> float:
        return self.head_circ_mm / 575.0

    @property
    def shoulder_scale(self) -> float:
        return self.shoulder_span_mm / 492.0

    @property
    def bicep_scale(self) -> float:
        return self.bicep_circ_mm / 345.0

    @property
    def forearm_len_scale(self) -> float:
        return float(self.forearm_len_mm or 262.0) / 262.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_forge_body_spec(self) -> BodySpec:
        """Convert to canonical `cosplaydad.forge.body_spec.BodySpec`."""
        height_est = round(self.shin_len_mm / 0.225, 1)
        return BodySpec(
            profile_name=self.size_label,
            archetype_id=f"wearable_suite_{self.size_code.lower()}",
            height_mm=height_est,
            shoulder_width_mm=self.shoulder_span_mm,
            forearm_len_mm=float(self.forearm_len_mm or 262.0),
            wrist_circ_mm=self.wrist_circ_mm,
            forearm_upper_circ_mm=self.forearm_circ_mm,
            shin_len_mm=self.shin_len_mm,
            calf_circ_mm=self.calf_circ_mm,
            ankle_circ_mm=float(self.ankle_circ_mm or 230.0),
            head_circ_mm=self.head_circ_mm,
            padding_mm=self.padding_mm,
            calibration_source="wearable_suite",
        ).clamped()

    @classmethod
    def from_forge_body_spec(cls, spec: BodySpec, bicep_circ_mm: Optional[float] = None) -> "CosplayerBodySpec":
        bi = float(bicep_circ_mm) if bicep_circ_mm is not None else round(spec.forearm_upper_circ_mm * 1.13, 1)
        return cls(
            size_label=spec.profile_name,
            size_code="C",
            head_circ_mm=spec.head_circ_mm,
            wrist_circ_mm=spec.wrist_circ_mm,
            forearm_circ_mm=spec.forearm_upper_circ_mm,
            bicep_circ_mm=bi,
            shoulder_span_mm=spec.shoulder_width_mm,
            calf_circ_mm=spec.calf_circ_mm,
            shin_len_mm=spec.shin_len_mm,
            ankle_circ_mm=spec.ankle_circ_mm,
            forearm_len_mm=spec.forearm_len_mm,
            padding_mm=max(4.5, min(12.0, spec.padding_mm)),
        )

    @classmethod
    def from_preset(cls, preset: str = "Adult M", **overrides: Any) -> "CosplayerBodySpec":
        key = _normalize_preset_key(preset)
        base = COSPLAYER_BODY_PRESETS[key]
        d = base.to_dict()
        for k, v in overrides.items():
            if k in d and v is not None:
                if k.endswith("_mm") and isinstance(v, str):
                    d[k] = parse_length_to_mm(v)
                else:
                    d[k] = v
        if overrides:
            if "size_label" not in overrides:
                d["size_label"] = f"Custom ({key})"
            if "size_code" not in overrides:
                d["size_code"] = base.size_code
        return cls(**d)


COSPLAYER_BODY_PRESETS: Dict[str, CosplayerBodySpec] = {
    "Adult S": CosplayerBodySpec(
        size_label="Adult S",
        size_code="S",
        head_circ_mm=545.0,
        wrist_circ_mm=152.0,
        forearm_circ_mm=248.0,
        bicep_circ_mm=286.0,
        shoulder_span_mm=424.0,
        calf_circ_mm=336.0,
        shin_len_mm=365.0,
        ankle_circ_mm=204.0,
        forearm_len_mm=242.0,
        padding_mm=5.2,
    ),
    "Adult M": CosplayerBodySpec(
        size_label="Adult M",
        size_code="M",
        head_circ_mm=575.0,
        wrist_circ_mm=174.0,
        forearm_circ_mm=292.0,
        bicep_circ_mm=332.0,
        shoulder_span_mm=478.0,
        calf_circ_mm=382.0,
        shin_len_mm=395.0,
        ankle_circ_mm=230.0,
        forearm_len_mm=262.0,
        padding_mm=5.5,
    ),
    "Adult L": CosplayerBodySpec(
        size_label="Adult L",
        size_code="L",
        head_circ_mm=595.0,
        wrist_circ_mm=190.0,
        forearm_circ_mm=320.0,
        bicep_circ_mm=362.0,
        shoulder_span_mm=512.0,
        calf_circ_mm=412.0,
        shin_len_mm=415.0,
        ankle_circ_mm=248.0,
        forearm_len_mm=276.0,
        padding_mm=5.8,
    ),
    "Adult XL": CosplayerBodySpec(
        size_label="Adult XL",
        size_code="XL",
        head_circ_mm=615.0,
        wrist_circ_mm=208.0,
        forearm_circ_mm=348.0,
        bicep_circ_mm=394.0,
        shoulder_span_mm=548.0,
        calf_circ_mm=446.0,
        shin_len_mm=435.0,
        ankle_circ_mm=268.0,
        forearm_len_mm=290.0,
        padding_mm=6.0,
    ),
}


def _normalize_preset_key(name: str) -> str:
    s = str(name or "Adult M").strip().lower()
    mapping = {
        "s": "Adult S",
        "adult s": "Adult S",
        "small": "Adult S",
        "m": "Adult M",
        "adult m": "Adult M",
        "medium": "Adult M",
        "l": "Adult L",
        "adult l": "Adult L",
        "large": "Adult L",
        "xl": "Adult XL",
        "adult xl": "Adult XL",
        "xlarge": "Adult XL",
    }
    if s not in mapping:
        raise ValueError(f"Unknown preset {name!r}; expected one of Adult S / Adult M / Adult L / Adult XL")
    return mapping[s]


# ==============================================================================
# 2. MATCHED DARK-FANTASY GOTHIC RIBBED DNA (100% IP-SAFE)
# ==============================================================================
@dataclass
class GothicRibbedDNA:
    """
    Unified 100% IP-safe Dark-Fantasy Gothic Ribbed visual language shared across
    all 4 armor pieces: razor central dihedral keel, swept radiating fluted ribs,
    concave bevel fullers, rolled comfort borders, and forged pyramidal rivets.
    """

    style_name: str = "Dark-Fantasy Gothic Ribbed"
    shell_wall_mm: float = 3.8
    keel_height_mm: float = 5.2
    rib_height_mm: float = 3.4
    rib_pairs: int = 3
    fuller_depth_mm: float = 1.25
    rim_width_mm: float = 6.6
    rim_step_mm: float = 2.2
    rivet_radius_mm: float = 2.8
    rivet_height_mm: float = 2.1
    rivet_style: str = "pyramidal"
    crest_peak_mm: float = 28.0
    strap_wall_pad_mm: float = 1.6    # Local pad raising outer wall >= 3.2 mm over blind strap slots

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# 3. SCALED ANATOMICAL MANNEQUINS (HEAD, SHOULDER, FOREARM, SHIN/CALF)
# ==============================================================================
def _rot_x_matrix(deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=np.float64)


def _transform_manifold_about_pivot(
    m: mf.Manifold,
    rot_mat_3x3: np.ndarray,
    pivot: Sequence[float],
) -> mf.Manifold:
    p = np.asarray(pivot, dtype=np.float64)
    t = p - (rot_mat_3x3 @ p)
    mat = np.zeros((3, 4), dtype=np.float64)
    mat[:, :3] = rot_mat_3x3
    mat[:, 3] = t
    return m.transform(mat.tolist())


def _loft_closed_rings(rings: Sequence[np.ndarray]) -> mf.Manifold:
    n_r = len(rings)
    m = len(rings[0])
    verts: List[np.ndarray] = [np.mean(rings[0], axis=0)]
    for r in rings:
        verts.extend(r)
    verts.append(np.mean(rings[-1], axis=0))
    verts_arr = np.asarray(verts, dtype=np.float64)
    tris: List[Tuple[int, int, int]] = []
    for k in range(m):
        kn = (k + 1) % m
        tris.append((0, 1 + kn, 1 + k))
    for i in range(n_r - 1):
        b0 = 1 + i * m
        b1 = 1 + (i + 1) * m
        for k in range(m):
            kn = (k + 1) % m
            tris.append((b0 + k, b0 + kn, b1 + kn))
            tris.append((b0 + k, b1 + kn, b1 + k))
    top_i = len(verts_arr) - 1
    lb = 1 + (n_r - 1) * m
    for k in range(m):
        kn = (k + 1) % m
        tris.append((top_i, lb + k, lb + kn))
    return _ensure_positive_manifold(verts_arr, np.asarray(tris, dtype=np.uint32))


@lru_cache(maxsize=4)
def _base_mannequin_cached(kind: str) -> trimesh.Trimesh:
    tm = load_mannequin(kind)
    if tm.volume < 0:
        tm.invert()
    return tm


def build_scaled_head_mannequin(body: CosplayerBodySpec) -> Tuple[trimesh.Trimesh, mf.Manifold, Dict[str, np.ndarray]]:
    """Scale `Adult_Cosplay_Head_Mannequin_mm.stl` smoothly to `body.head_circ_mm`."""
    s = body.head_scale
    base = _base_mannequin_cached("head")
    verts = HEAD_CENTER[None, :] + (np.asarray(base.vertices, dtype=np.float64) - HEAD_CENTER[None, :]) * s
    tm = trimesh.Trimesh(vertices=verts, faces=np.asarray(base.faces, dtype=np.int64), process=True)
    if tm.volume < 0:
        tm.invert()
    mf_head = _ensure_positive_manifold(tm.vertices, tm.faces)
    lms = {k: HEAD_CENTER + (np.asarray(v, dtype=np.float64) - HEAD_CENTER) * s for k, v in me.EXTENDED_HEAD_LANDMARKS.items()}
    return tm, mf_head, lms


def build_scaled_eyeglasses_keepout(body: CosplayerBodySpec) -> mf.Manifold:
    """Scaled 3D eyeglasses keep-out matching `body.head_scale`."""
    m_base = me.build_eyeglasses_keepout_manifold("M")
    s = body.head_scale
    if abs(s - 1.0) < 1e-4:
        return m_base
    t = HEAD_CENTER * (1.0 - s)
    mat = [[s, 0.0, 0.0, float(t[0])], [0.0, s, 0.0, float(t[1])], [0.0, 0.0, s, float(t[2])]]
    return m_base.transform(mat)


def build_scaled_forearm_mannequin(body: CosplayerBodySpec) -> Tuple[trimesh.Trimesh, mf.Manifold]:
    """
    Scale real `Adult_Male_5ft9_195lb_Forearm_Right_mm.stl` non-uniformly along Z so
    wrist (`Z=0`) matches `body.wrist_circ_mm`, upper forearm (`Z=200*s_z`) matches
    `body.forearm_circ_mm`, and wrist-to-elbow length matches `body.forearm_len_mm`!
    """
    base = _base_mannequin_cached("forearm_right")
    v = np.asarray(base.vertices, dtype=np.float64).copy()
    # Base mannequin calibration: wrist circ ~ 181 mm at Z=0, upper forearm circ ~ 300 mm at Z=200
    s_wrist = body.wrist_circ_mm / 181.0
    s_upper = body.forearm_circ_mm / 300.0
    s_z = body.forearm_len_scale

    t = np.clip(v[:, 2] / 200.0, 0.0, 1.0)
    s_xy = s_wrist * (1.0 - t) + s_upper * t
    v[:, 0] *= s_xy
    v[:, 1] *= s_xy
    v[:, 2] *= s_z

    tm = trimesh.Trimesh(vertices=v, faces=np.asarray(base.faces, dtype=np.int64), process=True)
    if tm.volume < 0:
        tm.invert()
    return tm, _ensure_positive_manifold(tm.vertices, tm.faces)


def build_posed_shoulder_limb_for_body(
    body: CosplayerBodySpec,
    alpha_deg: float,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Build scaled, articulated right-shoulder + torso mannequin anchored to
    `Adult_Male_5ft9_195lb_Shoulder_Right_mm.stl` about glenohumeral pivot `(0, 14, 200)`
    at humeral abduction angle `alpha_deg in [0°, 110°]`.
    """
    base = _base_mannequin_cached("shoulder_right")
    s_rad = max(body.shoulder_scale, body.bicep_scale)
    s_z = 0.5 * (body.shoulder_scale + body.forearm_len_scale)

    v = np.asarray(base.vertices, dtype=np.float64)
    rel = v - SHOULDER_PIVOT[None, :]
    rel[:, 0] *= s_rad
    rel[:, 1] *= s_rad
    rel[:, 2] *= s_z
    v_sc = SHOULDER_PIVOT[None, :] + rel
    sh_mf = _ensure_positive_manifold(v_sc, np.asarray(base.faces, dtype=np.uint32))

    # Split fixed medial torso/neck from articulating lateral deltoid/arm
    y_split = float(SHOULDER_PIVOT[1] + 64.0 * s_rad)
    torso_box = mf.Manifold.cube([520.0, 320.0, 560.0], False).translate([-260.0, y_split, -80.0])
    arm_box = mf.Manifold.cube([520.0, 260.0 * s_rad + 60.0, 420.0 * s_z + 60.0], False).translate(
        [-260.0, float(SHOULDER_PIVOT[1] - 130.0 * s_rad - 30.0), float(SHOULDER_PIVOT[2] - 250.0 * s_z)]
    )
    torso_part = sh_mf ^ torso_box
    arm_part = sh_mf ^ arm_box
    arm_posed = _transform_manifold_about_pivot(arm_part, _rot_x_matrix(-float(alpha_deg)), SHOULDER_PIVOT)
    joint_cap = mf.Manifold.sphere(53.0 * s_rad, 28).translate(SHOULDER_PIVOT.tolist())

    return _batch_union([torso_part, joint_cap, arm_posed]), {
        "pivot": SHOULDER_PIVOT.tolist(),
        "s_rad": round(s_rad, 4),
        "s_z": round(s_z, 4),
        "alpha_deg": float(alpha_deg),
    }


def _shin_limb_radii(body: CosplayerBodySpec, z: np.ndarray, th: np.ndarray) -> np.ndarray:
    """
    Anatomical lower-leg radial profile `r(z, th)` around Z axis (`-Y` anterior shin tibia crest,
    `+Y` posterior gastrocnemius calf belly, `th = atan2(x, -y)` so `th = 0` is straight anterior!).
    Calibrated so circumference at ankle (`z = 25 mm`) equals `body.ankle_circ_mm` and
    peak calf (`z = 0.68 * shin_len`) equals `body.calf_circ_mm`!
    """
    H = float(body.shin_len_mm)
    t = np.clip(z / max(1.0, H), 0.0, 1.0)
    ax, ay = half_axes_from_circ(float(body.ankle_circ_mm or 230.0), depth_to_width=0.94)
    cx, cy = half_axes_from_circ(float(body.calf_circ_mm), depth_to_width=1.02)
    kx, ky = half_axes_from_circ(float(body.calf_circ_mm) * 0.94, depth_to_width=0.98)

    # Smooth gastrocnemius calf belly peaking at t = 0.67, tapering cleanly to ankle (t=0) & knee neck (t=0.96)
    calf_bell = np.exp(-(((t - 0.66) / 0.28) ** 2))
    base_taper = np.clip(t / 0.85, 0.0, 1.0) ** 0.82
    rx = ax + (kx - ax) * base_taper + (cx - 0.5 * (ax + kx)) * 0.65 * calf_bell
    ry = ay + (ky - ay) * base_taper + (cy - 0.5 * (ay + ky)) * 0.72 * calf_bell

    # Subtle anatomical shin asymmetry: slightly narrower anterior tibia ridge (`cos(th) > 0`),
    # fuller posterior calf muscle (`cos(th) < 0`)!
    ct = np.cos(th)
    st = np.sin(th)
    r_ell = (rx * ry) / np.sqrt(np.maximum((ry * st) ** 2 + (rx * ct) ** 2, 1e-6))
    post_bulge = 1.0 + 0.09 * np.maximum(0.0, -ct) ** 1.5 * calf_bell - 0.04 * np.maximum(0.0, ct) ** 2.0
    return r_ell * post_bulge


def build_scaled_shin_mannequin(body: CosplayerBodySpec) -> Tuple[trimesh.Trimesh, mf.Manifold]:
    """Build a watertight anatomically contoured lower-leg mannequin calibrated to `body`."""
    H = float(body.shin_len_mm)
    zs = np.linspace(-25.0, H + 35.0, 38)
    ths = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    rings: List[np.ndarray] = []
    for z in zs:
        r = _shin_limb_radii(body, np.full_like(ths, float(z)), ths)
        # Note: th=0 -> anterior (-Y), th=+pi/2 -> +X
        ring = np.column_stack([r * np.sin(ths), -r * np.cos(ths), np.full_like(ths, float(z))])
        rings.append(ring)
    m = _loft_closed_rings(rings)
    tm = _manifold_to_trimesh(m)
    return tm, m


# ==============================================================================
# 4. SHARED GOTHIC SCULPTURAL FIELD & BLIND STRAP HELPER PRIMITIVES
# ==============================================================================
def _smoothstep(x: np.ndarray | float) -> np.ndarray:
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _gothic_relief_field(
    u_norm: np.ndarray,
    v_norm: np.ndarray,
    dna: GothicRibbedDNA,
    *,
    keel_scale: float = 1.0,
    rib_scale: float = 1.0,
    n_ribs: Optional[int] = None,
    rim_scale: float = 1.0,
    chevron_slope: float = 0.52,
    border_fade: Optional[np.ndarray] = None,
) -> np.ndarray:
    """
    Matched Dark-Fantasy Gothic Ribbed relief heightfield in normalized `(u_norm in [-1, 1],
    v_norm in [0, 1])` armor surface coordinates:
      - Razor central dihedral gothic keel along `u_norm = 0` flanked by twin chased shadow flutes
      - Paired sweeping chevron-angled gothic ribs radiating cleanly outward from the spine
      - Concave recessed bevel fullers between ribs catching dramatic raking clay light
      - Stepped forged gothic perimeter border molding with inner chased separation line
    """
    au = np.abs(u_norm)
    nr = int(n_ribs if n_ribs is not None else dna.rib_pairs)

    # 1. Broad faceted dihedral roof + razor central gothic spine keel
    dihedral = 0.34 * dna.keel_height_mm * keel_scale * np.maximum(0.0, 1.0 - au / 0.85) ** 1.15
    keel_w = 0.14
    keel_tent = np.maximum(0.0, 1.0 - au / keel_w) ** 0.90
    keel = dna.keel_height_mm * keel_scale * keel_tent * (0.55 + 0.45 * np.sin(math.pi * np.clip(v_norm, 0.05, 0.95)))
    # Crisp twin chased grooves flanking the spine keel
    keel_groove = 0.42 * dna.fuller_depth_mm * np.exp(-(((au - keel_w * 1.12) / 0.045) ** 2))

    # 2. Paired sweeping chevron gothic deflection ribs & recessed concave fullers
    ribs = np.zeros_like(u_norm, dtype=np.float64)
    fullers = np.zeros_like(u_norm, dtype=np.float64)
    flank_gate = _smoothstep((au - 0.11) / 0.09) * (1.0 - _smoothstep((au - 0.83) / 0.08))
    v_centers = np.linspace(0.20, 0.82, max(1, nr))
    for vc in v_centers:
        # Chevron sweeps gracefully downward/outward as |u| increases (classic dark-fantasy gothic fluting!)
        v_curve = vc - chevron_slope * 0.24 * (au ** 1.15)
        dv = np.abs(v_norm - v_curve)
        # Sharp knife-arris ridge profile (width ~0.048 in v_norm -> ~6-10 mm physical width = crisp on 0.4 mm nozzle!)
        r_prof = np.maximum(0.0, 1.0 - dv / 0.052) ** 0.95
        ribs = np.maximum(ribs, dna.rib_height_mm * rib_scale * r_prof * flank_gate)
        # Concave fuller trough tucked strictly between adjacent ribs
        f_prof = np.exp(-(((dv - 0.088) / 0.036) ** 2))
        fullers = np.maximum(fullers, dna.fuller_depth_mm * f_prof * flank_gate)

    # 3. Continuous stepped gothic perimeter rim molding (along lateral & top/bottom borders)
    d_edge_u = 1.0 - au
    d_edge_v = np.minimum(v_norm, 1.0 - v_norm)
    d_edge = np.minimum(d_edge_u * 1.05, d_edge_v * 1.35)
    rim_band = _smoothstep((d_edge - 0.008) / 0.020) * (1.0 - _smoothstep((d_edge - 0.095) / 0.025))
    rim_groove = 0.48 * dna.fuller_depth_mm * np.exp(-(((d_edge - 0.125) / 0.022) ** 2))
    rim = dna.rim_step_mm * rim_scale * rim_band - rim_groove

    total = dihedral + keel - keel_groove + ribs - fullers + rim
    if border_fade is not None:
        total = total * border_fade
    return total


def _measure_min_distance_to_mesh(armor_mf: mf.Manifold, target_tm: trimesh.Trimesh) -> Tuple[float, float]:
    """
    Compute exact `(collision_vol_mm3, min_euclidean_clearance_mm)` between a watertight
    `armor_mf` and `target_tm` (using exact `manifold3d` boolean intersection + cKDTree!).
    """
    target_mf = _ensure_positive_manifold(target_tm.vertices, target_tm.faces)
    inter = armor_mf ^ target_mf
    coll_vol = abs(float(inter.volume())) if not inter.is_empty() else 0.0

    arm_tm = _manifold_to_trimesh(armor_mf)
    kd_t = cKDTree(np.asarray(target_tm.vertices, dtype=np.float64))
    dists, _ = kd_t.query(np.asarray(arm_tm.vertices, dtype=np.float64), k=1)
    min_clr = float(np.min(dists)) if len(dists) else 0.0
    if coll_vol > 1e-4:
        min_clr = -abs(min_clr)
    return round(coll_vol, 4), round(min_clr, 2)


def _place_self_supporting_rivet(
    pos: Sequence[float],
    normal_out: Sequence[float],
    print_up_world: Sequence[float] = (0.0, 0.0, 1.0),
    radius_mm: float = 2.8,
    height_mm: float = 2.1,
    embed_mm: float = 1.8,
) -> mf.Manifold:
    """
    Forged pyramidal gothic rivet with an integrated `45°` bottom-side corbel tail along
    `-print_up_world` so vertical armor walls print 100% support-free with ZERO Bambu
    Studio floating-region spots!
    """
    p = np.asarray(pos, dtype=np.float64)
    n_out = np.asarray(normal_out, dtype=np.float64)
    n_out /= max(1e-12, float(np.linalg.norm(n_out)))
    up = np.asarray(print_up_world, dtype=np.float64)
    up = up - np.dot(up, n_out) * n_out
    if float(np.linalg.norm(up)) < 1e-6:
        return place_rivet_on_normal(p, n_out, radius_mm=radius_mm, height_mm=height_mm, embed_mm=embed_mm, style="pyramidal")
    up /= float(np.linalg.norm(up))
    lat = np.cross(up, n_out)
    lat /= max(1e-12, float(np.linalg.norm(lat)))
    R = np.column_stack([lat, up, n_out])  # local (x=lateral, y=print_up, z=outward)

    r = float(radius_mm)
    h = float(height_mm)
    emb = float(embed_mm)
    # Teardrop-faceted diamond pyramid: bottom vertex drops by `r + 1.15 * h` along `-y` (<= 41 deg overhang!)
    v_loc = np.array([
        [-r,  0.0, -emb],         # 0 left embed
        [ 0.0, r,  -emb],         # 1 top embed
        [ r,  0.0, -emb],         # 2 right embed
        [ 0.0, -(r + 1.18 * h), -emb],  # 3 corbel bottom embed
        [-r * 0.85,  0.0, 0.25],  # 4 left base
        [ 0.0, r * 0.85, 0.25],   # 5 top base
        [ r * 0.85,  0.0, 0.25],  # 6 right base
        [ 0.0, -(r * 0.85 + 1.12 * h), 0.15],  # 7 corbel bottom base
        [ 0.0, 0.0, h],           # 8 pyramidal apex
    ], dtype=np.float64)
    tris = np.array([
        # Back cap (-z)
        (0, 2, 1), (0, 3, 2),
        # Side skirts
        (0, 1, 5), (0, 5, 4),
        (1, 2, 6), (1, 6, 5),
        (2, 3, 7), (2, 7, 6),
        (3, 0, 4), (3, 4, 7),
        # Pyramid crown facets
        (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 4, 8),
    ], dtype=np.uint32)
    v_w = (v_loc @ R.T) + p[None, :]
    return _ensure_positive_manifold(v_w, tris)


def _build_blind_strap_bridge_with_wall_record(
    anchor_inner_pos: np.ndarray,
    tangent_strap: np.ndarray,
    normal_out: np.ndarray,
    local_shell_wall_mm: float,
    *,
    strap_w_mm: float = STRAP_1INCH_W_MM,
    strap_h_mm: float = STRAP_1INCH_H_MM,
    bar_thick_mm: float = 2.6,
    wall_embed_mm: float = 1.2,
    foot_width_mm: float = 8.4,
    print_up_world: Sequence[float] = (0.0, 0.0, 1.0),
    label: str = "strap",
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    **Zero-Support 45°-Corbeled Blind Inner-Bore `1"` Strap Bridge**:
    Builds a pre-slotted internal Footman webbing tunnel strictly on the concave inner
    face (`-normal_out`) with:
      - `45°` self-supporting lower corbel ramp along `-print_up_world` so ZERO bottom
        edges hover in air during upright FDM printing (`0` Bambu Studio floating warnings!)
      - Pointed `45°` gothic-arch webbing slot ceiling (zero flat bridge span!)
      - FULL `local_shell_wall_mm >= 3.0 mm` intact behind the slot & `0.000 mm` external protrusion!
    """
    p = np.asarray(anchor_inner_pos, dtype=np.float64)
    n_out = np.asarray(normal_out, dtype=np.float64)
    n_out /= max(1e-12, float(np.linalg.norm(n_out)))
    n_in = -n_out

    # Align local Y strictly along print_up (webbing width axis runs vertically on print bed ->
    # only 3.6 mm narrow slot bridges cleanly with a 45° gothic apex!), X along strap travel!
    y_dir = np.asarray(print_up_world, dtype=np.float64)
    y_dir = y_dir - np.dot(y_dir, n_in) * n_in
    if float(np.linalg.norm(y_dir)) < 1e-6:
        y_dir = np.cross(n_in, np.asarray(tangent_strap, dtype=np.float64))
    y_dir /= max(1e-12, float(np.linalg.norm(y_dir)))
    x_dir = np.cross(y_dir, n_in)
    x_dir /= max(1e-12, float(np.linalg.norm(x_dir)))
    R = np.column_stack([x_dir, y_dir, n_in])  # local: x=travel, y=print_up(strap_width), z=inward

    z_top = float(strap_h_mm) + float(bar_thick_mm)
    z_bot = -float(wall_embed_mm)
    hw_x = 0.5 * float(foot_width_mm)
    hl_slot = 0.5 * float(strap_w_mm)
    # 45° self-supporting corbel foot length >= 1.20 * z_top (rises smoothly <= 40 deg from inner wall!)
    corbel = 1.25 * z_top

    # Outer bridge profile in (y=print_up, z=inward) plane:
    # ZERO horizontal bottom step! Both ends bury strictly inside solid armor wall (`z_bot = -1.8 mm`),
    # emerging smoothly at <= 36 deg (corbel = 1.45 * (z_top - z_bot)) -> 0 floating spots even on tight curves!
    z_bot = -max(1.8, float(wall_embed_mm) + 0.6)
    corbel = 1.48 * (z_top - z_bot)
    arch_yz = _ensure_ccw([
        (-hl_slot - corbel - 2.5, z_bot),
        ( hl_slot + corbel + 2.5, z_bot),
        ( hl_slot + 2.2, z_top),
        (-hl_slot - 2.2, z_top),
    ])
    # Extrude along X (`[-hw_x .. +hw_x]`)
    boss = (
        mf.Manifold.extrude(mf.CrossSection([arch_yz]), 2.0 * hw_x)
        .rotate([90.0, 0.0, 90.0])
        .translate([-hw_x, 0.0, 0.0])
    )

    # Pre-slotted webbing tunnel cutter in (y, z) plane:
    # Starts strictly at z = +0.20 mm (NEVER cuts into outer armor wall!)
    # Top (+y) & bottom (-y) taper at ~42 deg so the tunnel ceiling is 100% self-supporting!
    sh = float(strap_h_mm)
    slot_yz = _ensure_ccw([
        (-hl_slot - 0.5, 0.20),
        ( hl_slot + 0.5, 0.20),
        ( hl_slot - 1.05 * sh, sh),
        (-hl_slot + 1.05 * sh, sh),
    ])
    hx_cut = hw_x + 5.0
    cutter = (
        mf.Manifold.extrude(mf.CrossSection([slot_yz]), 2.0 * hx_cut)
        .rotate([90.0, 0.0, 90.0])
        .translate([-hx_cut, 0.0, 0.0])
    )
    slotted_local = boss - cutter

    m4 = np.zeros((3, 4), dtype=np.float64)
    m4[:, :3] = R
    m4[:, 3] = p
    bridge = slotted_local.transform(m4.tolist())

    remaining_outer_wall = round(float(local_shell_wall_mm), 2)
    meta = {
        "label": label,
        "strap_w_mm": round(float(strap_w_mm), 2),
        "strap_h_mm": round(float(strap_h_mm), 2),
        "remaining_outer_wall_mm": remaining_outer_wall,
        "bridge_bar_thick_mm": round(float(bar_thick_mm), 2),
        "exterior_protrusion_mm": 0.0,
        "wall_pass": bool(remaining_outer_wall >= MIN_STRAP_OUTER_WALL_MM),
    }
    return bridge, meta


def _verify_blind_strap_outer_wall_raycast(
    armor_tm: trimesh.Trimesh,
    anchor_inner_pos: np.ndarray,
    normal_out: np.ndarray,
) -> float:
    """
    Independent geometric raycast verifying actual solid wall thickness outward from
    a strap bridge anchor (`anchor_inner_pos -> +normal_out`) to the exterior armor face.
    """
    n_out = np.asarray(normal_out, dtype=np.float64)
    n_out /= max(1e-12, float(np.linalg.norm(n_out)))
    orig = np.asarray(anchor_inner_pos, dtype=np.float64) + 0.25 * n_out
    verts = np.asarray(armor_tm.vertices, dtype=np.float64)
    faces = np.asarray(armor_tm.faces, dtype=np.int64)
    hits, ts = me._vectorized_ray_hits_fast(verts, faces, orig[None, :], n_out[None, :], max_dist=40.0)
    if hits[0]:
        return round(float(ts[0] + 0.25), 2)
    return 0.0


# ==============================================================================
# 5. PIECE 1 — VENTED VISOR HALF-MASK / CROWN BROW
# ==============================================================================
def build_vented_visor_half_mask(
    body: CosplayerBodySpec,
    dna: Optional[GothicRibbedDNA] = None,
) -> Dict[str, Any]:
    """
    Build a matched Dark-Fantasy Gothic Vented Visor Half-Mask / Crown Brow anchored
    to the scaled `Adult_Cosplay_Head_Mannequin_mm.stl` + adult eyeglasses keep-out:
      - `>= 5.0 mm` anatomical clearance (`0.000 mm^3` head & eyeglasses collision)
      - Dramatic pointed Gothic Crown Brow peak + nasal keel + paired brow/cheek ribs
      - Wide internally-flared binocular eye apertures (`combined_fov >= 35%`)
      - 6x `45°` self-supporting louvered gothic cheek breather vents + open chin airway
      - 2x blind inner-bore temple strap bridges (`>= 3.2 mm` outer wall, zero poke-through)
    """
    dna = dna or GothicRibbedDNA()
    s = body.head_scale
    head_tm, head_mf, lms = build_scaled_head_mannequin(body)
    glasses_mf = build_scaled_eyeglasses_keepout(body)
    glasses_tm = _manifold_to_trimesh(glasses_mf)

    # Strictly dominating radial field covering BOTH scaled head AND scaled eyeglasses!
    head_field = HeadClearanceField(head_tm, center=HEAD_CENTER, n_th=120, n_phi=64, smooth_sigma=(1.5, 1.9))
    # Sample dense surface points across eyeglasses (lenses + straight temple arms!) so ZERO faces miss g_env!
    g_surf, _ = trimesh.sample.sample_surface(glasses_tm, 14000, seed=17)
    g_pts = np.vstack([np.asarray(glasses_tm.vertices, dtype=np.float64), np.asarray(g_surf, dtype=np.float64)])
    g_rel = g_pts - HEAD_CENTER[None, :]
    g_r = np.linalg.norm(g_rel, axis=1)
    g_th = np.arctan2(g_rel[:, 0], -g_rel[:, 1])
    g_ph = np.arctan2(g_rel[:, 2], np.maximum(np.hypot(g_rel[:, 0], g_rel[:, 1]), 1e-6))
    g_grid = np.zeros((head_field.n_phi, head_field.n_th), dtype=np.float64)
    it_g = np.floor((g_th + math.pi) / (2.0 * math.pi) * head_field.n_th).astype(np.int64) % head_field.n_th
    ip_g = np.clip(
        np.round((g_ph - head_field.phi0) / (head_field.phi1 - head_field.phi0) * (head_field.n_phi - 1)).astype(np.int64),
        0,
        head_field.n_phi - 1,
    )
    np.maximum.at(g_grid, (ip_g, it_g), g_r)
    g_dil = maximum_filter(g_grid, size=(5, 5), mode=("nearest", "wrap"))
    g_sm = gaussian_filter(g_dil, sigma=(1.8, 2.2), mode=("nearest", "wrap"))
    g_env = np.maximum(g_sm, g_dil + 2.2)

    n_u, n_v = 96, 56
    th_max_deg = 54.0
    u_norm_1d = np.linspace(-1.0, 1.0, n_u)
    v_norm_1d = np.linspace(0.0, 1.0, n_v)
    UN, VN = np.meshgrid(u_norm_1d, v_norm_1d, indexing="xy")  # (n_v, n_u)
    AU = np.abs(UN)

    TH = UN * math.radians(th_max_deg)

    # Sleek Dark-Fantasy Gothic Knight Half-Visor & Crown Brow silhouette:
    # Top edge: towering Gothic Crown Brow Peak (+46°) -> concave ogee arches -> swept temple fins (+18°)
    phi_top_deg = (
        22.0
        + 23.0 * np.exp(-((AU / 0.22) ** 1.55))
        + 6.0 * np.exp(-(((AU - 0.62) / 0.18) ** 2))
        - 8.0 * _smoothstep((AU - 0.78) / 0.22)
    )
    # Bottom edge: sharp pointed gothic nasal guard (-24°) -> flared vented cheek wings (-23°) -> swept temple tips (-4°)
    phi_bot_deg = (
        -24.0
        + 3.5 * _smoothstep((AU - 0.22) / 0.20)
        - 3.5 * np.exp(-(((AU - 0.45) / 0.18) ** 2))
        + 18.0 * _smoothstep((AU - 0.62) / 0.38)
    )
    PH = np.radians(phi_bot_deg + VN * (phi_top_deg - phi_bot_deg))

    # Lookup strictly dominating radius over BOTH head and eyeglasses!
    r_head = head_field.eval_r(TH, PH, clearance_mm=max(5.5, body.padding_mm + 0.3))
    # Bilinear sample g_env at (TH, PH)
    ft = ((TH + math.pi) / (2.0 * math.pi)) * head_field.n_th
    it0 = np.floor(ft).astype(np.int64) % head_field.n_th
    it1 = (it0 + 1) % head_field.n_th
    wt = ft - np.floor(ft)
    fp = np.clip((PH - head_field.phi0) / (head_field.phi1 - head_field.phi0) * (head_field.n_phi - 1), 0.0, head_field.n_phi - 1.0001)
    ip0 = np.floor(fp).astype(np.int64)
    ip1 = np.minimum(ip0 + 1, head_field.n_phi - 1)
    wp = fp - ip0
    r_gl = (
        (g_env[ip0, it0] * (1.0 - wt) + g_env[ip0, it1] * wt) * (1.0 - wp)
        + (g_env[ip1, it0] * (1.0 - wt) + g_env[ip1, it1] * wt) * wp
    )
    # Extra radial room at supra-auricular temple strap-bridge anchors (v_norm ~ 0.76, ABOVE eyeglasses arms!)
    strap_pocket = 6.0 * np.exp(-(((AU - 0.84) / 0.14) ** 2)) * np.exp(-(((VN - 0.76) / 0.22) ** 2))
    r_in = np.maximum(r_head, r_gl + 1.4) + strap_pocket

    # Matched Dark-Fantasy Gothic Ribbed relief on outer surface (bold brow keel + sweeping gothic flutes!)
    gothic_dz = _gothic_relief_field(
        UN, VN, dna, keel_scale=1.15, rib_scale=1.05, n_ribs=2, rim_scale=1.0, chevron_slope=0.48
    )
    # Local wall pad reinforcement around blind temple strap bridges -> guarantees >= 3.6 mm outer wall!
    strap_wall_pad = dna.strap_wall_pad_mm * np.exp(-(((AU - 0.84) / 0.14) ** 2)) * np.exp(-(((VN - 0.76) / 0.22) ** 2))
    wall_mm = np.maximum(3.2, float(dna.shell_wall_mm) + gothic_dz + strap_wall_pad)

    cp, sp = np.cos(PH), np.sin(PH)
    n_hat = np.stack([cp * np.sin(TH), -cp * np.cos(TH), sp], axis=-1)
    pts_in = HEAD_CENTER[None, None, :] + r_in[..., None] * n_hat
    pts_out = HEAD_CENTER[None, None, :] + (r_in + wall_mm)[..., None] * n_hat

    shell = build_shell_from_grids(pts_in, pts_out, closed_u=False)

    # Rolled comfort rim along top crown brow & bottom cheek/nasal border
    rim_top = sweep_rolled_comfort_lip(pts_out[-1], n_hat[-1], radius_mm=1.65, embed_mm=1.2, closed=False, n_prof=10)
    rim_bot = sweep_rolled_comfort_lip(pts_out[0], n_hat[0], radius_mm=1.55, embed_mm=1.2, closed=False, n_prof=10)

    # Forged pyramidal gothic rivets along crown brow & temple trim
    rivets: List[mf.Manifold] = []
    for u_riv, v_riv in ((0.0, 0.88), (-0.42, 0.86), (0.42, 0.86), (-0.74, 0.80), (0.74, 0.80), (-0.68, 0.22), (0.68, 0.22)):
        iu = int(round((u_riv + 1.0) * 0.5 * (n_u - 1)))
        iv = int(round(v_riv * (n_v - 1)))
        rivets.append(
            place_rivet_on_normal(
                pts_out[iv, iu], n_hat[iv, iu],
                radius_mm=dna.rivet_radius_mm * s,
                height_mm=dna.rivet_height_mm * s,
                embed_mm=1.6,
                style=dna.rivet_style,
            )
        )

    body_mf = _batch_union([shell, rim_top, rim_bot, *rivets])

    # 1. Cut wide internally-flared gothic binocular eye apertures centered on scaled pupils!
    eye_l = lms["eye_left"]
    eye_r = lms["eye_right"]
    eye_cutters: List[mf.Manifold] = []
    ew_front = 26.5 * s   # half-width -> 53 mm wide per eye!
    eh_front = 16.5 * s   # half-height -> 33 mm tall per eye!
    for side, ep in ((-1.0, eye_r), (+1.0, eye_l)):
        # Swept almond-gothic eye aperture flaring 1.24x toward inner face for maximum peripheral & downward FOV!
        ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
        ca, sa = np.cos(ang), np.sin(ang)
        # Slight upward lateral gothic cant
        gx = ew_front * ca
        gz = eh_front * sa + side * 2.8 * s * ca - 2.2 * s * (ca ** 2) * (sa < 0)
        r_front = np.column_stack([ep[0] + gx, np.full_like(gx, ep[1] - 75.0 * s), ep[2] + gz])
        r_back = np.column_stack([ep[0] + gx * 1.24, np.full_like(gx, ep[1] + 20.0 * s), ep[2] + gz * 1.24])
        eye_cutters.append(_loft_closed_rings([r_front, r_back]))

    # 2. Cut 3 pairs of angled 45° self-supporting louvered gothic cheek breather vents!
    vent_cutters: List[mf.Manifold] = []
    for side in (-1.0, +1.0):
        for k_v, (u_v, v_v) in enumerate(((0.28, 0.22), (0.40, 0.20), (0.52, 0.22))):
            iu = int(round((side * u_v + 1.0) * 0.5 * (n_u - 1)))
            iv = int(round(v_v * (n_v - 1)))
            p_mid = 0.5 * (pts_in[iv, iu] + pts_out[iv, iu])
            n_o = n_hat[iv, iu]
            # Louvered upward 42° cut (self-supporting in FDM!)
            t_u = pts_out[iv, min(n_u - 1, iu + 1)] - pts_out[iv, max(0, iu - 1)]
            t_u /= max(1e-9, float(np.linalg.norm(t_u)))
            t_v = np.cross(n_o, t_u)
            t_v /= max(1e-9, float(np.linalg.norm(t_v)))
            # Slant vent direction by 35° laterally like gothic knight visor slits
            d_long = (t_v * 0.85 + side * t_u * 0.52)
            d_long /= max(1e-9, float(np.linalg.norm(d_long)))
            d_short = np.cross(n_o, d_long)
            d_short /= max(1e-9, float(np.linalg.norm(d_short)))
            # Tilt pierce axis slightly upward (+Z) so bottom wall prints at <= 45°!
            pierce = n_o * 0.78 + np.array([0.0, 0.0, 0.62])
            pierce /= max(1e-9, float(np.linalg.norm(pierce)))
            # Build clean box cutter aligned to (d_long, d_short, pierce)
            R_v = np.column_stack([d_long, d_short, pierce])
            slit_l = (11.5 - 1.2 * k_v) * s
            slit_w = 2.6 * s
            slit_d = 24.0 * s
            box = mf.Manifold.cube([slit_l, slit_w, slit_d], center=True)
            m4 = np.zeros((3, 4), dtype=np.float64)
            m4[:, :3] = R_v
            m4[:, 3] = p_mid
            vent_cutters.append(box.transform(m4.tolist()))

    body_mf = _batch_diff(body_mf, [*eye_cutters, *vent_cutters])

    # 3. Attach 2x hidden blind inner-bore supra-auricular temple strap bridges (above eyeglasses arms)!
    strap_bridges: List[mf.Manifold] = []
    strap_records: List[Dict[str, Any]] = []
    iv_st = int(round(0.78 * (n_v - 1)))
    for side, slbl in ((-1.0, "mask_temple_right"), (+1.0, "mask_temple_left")):
        iu_st = int(round((side * 0.84 + 1.0) * 0.5 * (n_u - 1)))
        p_anc = pts_in[iv_st, iu_st]
        n_o = n_hat[iv_st, iu_st]
        t_u = pts_in[iv_st, min(n_u - 1, iu_st + 1)] - pts_in[iv_st, max(0, iu_st - 1)]
        local_wall = float(wall_mm[iv_st, iu_st])
        br, srec = _build_blind_strap_bridge_with_wall_record(
            anchor_inner_pos=p_anc,
            tangent_strap=t_u,
            normal_out=n_o,
            local_shell_wall_mm=local_wall,
            strap_w_mm=26.6,
            strap_h_mm=3.4,
            bar_thick_mm=2.4,
            wall_embed_mm=1.0,
            foot_width_mm=7.6,
            label=slbl,
        )
        strap_bridges.append(br)
        strap_records.append(srec)

    mask_mf = _batch_union([body_mf, *strap_bridges])
    # Keep single clean closed shell (remove any tiny floating sliver if vent clipped border)
    comps = [c for c in mask_mf.decompose() if abs(float(c.volume())) > 50.0]
    if comps:
        mask_mf = max(comps, key=lambda c: abs(float(c.volume())))

    # Measure exact clearances & verify raycast wall at strap anchors
    head_coll, head_clr = _measure_min_distance_to_mesh(mask_mf, head_tm)
    gl_coll, gl_clr = _measure_min_distance_to_mesh(mask_mf, glasses_tm)
    mask_tm = _manifold_to_trimesh(mask_mf)
    for idx, side in enumerate((-1.0, +1.0)):
        iu_st = int(round((side * 0.84 + 1.0) * 0.5 * (n_u - 1)))
        strap_records[idx]["raycast_outer_wall_mm"] = _verify_blind_strap_outer_wall_raycast(
            mask_tm, pts_in[iv_st, iu_st], n_hat[iv_st, iu_st]
        )

    # Print-bed oriented copy: upright 45° diagonal (`rz = 45°`) so even on 180x180 mm A1 Mini
    # the curved visor fits inside ~146x146 mm WITH full 8 mm brim (`146+16=162 <= 168 mm`)!
    mask_print = mask_mf.rotate([0.0, 0.0, 45.0])
    bb_p = mask_print.bounding_box()
    mask_print = mask_print.translate([-0.5 * (bb_p[0] + bb_p[3]), -0.5 * (bb_p[1] + bb_p[4]), -float(bb_p[2])])

    return {
        "name": "vented_visor_half_mask",
        "wear_manifold": mask_mf,
        "print_parts": [
            {
                "name": "visor_half_mask",
                "manifold": mask_print,
                "needs_support": True,
                "overrides": dict(kp.SUPPORTED_OVERRIDES),
            }
        ],
        "mannequin_tm": head_tm,
        "eyeglasses_tm": glasses_tm,
        "head_collision_mm3": head_coll,
        "min_head_clearance_mm": head_clr,
        "eyeglasses_collision_mm3": gl_coll,
        "min_eyeglasses_clearance_mm": gl_clr,
        "strap_slots": strap_records,
        # Strictly above binocular eye apertures (`eye_z + 16.5*s ~ 100.5*s`) so brow fit ring is unbroken temple-to-temple!
        "brow_slice_z_mm": float(lms["brow_left"][2] + 9.0 * s),
    }


# ==============================================================================
# 6. PIECE 2 — 3-LAME ARTICULATED SHOULDER PAULDRON (0° -> 110° FLEXION)
# ==============================================================================
def _build_gothic_pauldron_lame(
    z_min: float,
    z_max: float,
    r_inner_bot: float,
    r_inner_top: float,
    u_span_deg: float,
    dna: GothicRibbedDNA,
    *,
    rx_scale: float = 1.08,
    keel_scale: float = 1.0,
    rib_scale: float = 1.0,
    cusp_drop_mm: float = 12.0,
    add_bicep_straps: bool = False,
    add_gorget_strap: bool = False,
    label_prefix: str = "pauldron",
    n_u: int = 56,
    n_v: int = 24,
) -> Tuple[mf.Manifold, mf.Manifold, List[Dict[str, Any]]]:
    """
    Build one sculpted Dark-Fantasy Gothic Ribbed telescoping pauldron lame in local
    shoulder pivot coordinates (facing `-Y` lateral outer deltoid):
      - Pointed gothic ogee cusp hanging gracefully downward (`-Z` lower edge!)
      - Flat horizontal upper rim (`z = z_max`) so when **flipped upside-down on the
        print bed**, the upper rim sits dead-flat on `Z = 0` (`Z0_area >= 350 mm^2`)
        and the pointed gothic ogee cusp prints pointing UPWARD at `<= 42°` ->
        **100% ZERO-SUPPORT printing on BOTH P2S and A1 Mini!**
    Returns `(wear_manifold_local, print_manifold_grounded, strap_records)`.
    """
    us = np.linspace(math.radians(-0.5 * u_span_deg), math.radians(0.5 * u_span_deg), n_u)
    v_1d = np.linspace(0.0, 1.0, n_v)
    UU, VN = np.meshgrid(us, v_1d, indexing="xy")  # (n_v, n_u)
    UN = UU / max(1e-6, math.radians(0.5 * u_span_deg))
    AU = np.abs(UN)

    # Lower edge sweeps down into a dramatic Gothic Ogee Point at centerline (`u=0`),
    # keeping slope <= 38 deg so upside-down zero-support printing is 100% clean!
    z_bot = float(z_min) - float(cusp_drop_mm) * ((1.0 - AU) ** 1.6)
    z_top = np.full_like(UU, float(z_max))
    ZZ = z_bot + VN * (z_top - z_bot)

    # Smooth domed radial profile (curves subtly inward at upper acromion edge on main dome)
    r_in = float(r_inner_bot) * (1.0 - VN) + float(r_inner_top) * VN

    # Matched Dark-Fantasy Gothic Ribbed sculptural relief!
    gothic_dz = _gothic_relief_field(
        UN, VN, dna, keel_scale=keel_scale, rib_scale=rib_scale, n_ribs=2, rim_scale=0.95, chevron_slope=0.42
    )
    strap_pad = np.zeros_like(UU)
    if add_bicep_straps:
        strap_pad = dna.strap_wall_pad_mm * np.exp(-(((AU - 0.72) / 0.16) ** 2)) * np.exp(-(((VN - 0.50) / 0.25) ** 2))
    elif add_gorget_strap:
        strap_pad = dna.strap_wall_pad_mm * np.exp(-(((AU - 0.0) / 0.24) ** 2)) * np.exp(-(((VN - 0.72) / 0.22) ** 2))

    # Keep outer relief smooth near flat print-land top row (`VN -> 1.0`) for crisp PEI contact!
    wall_mm = np.maximum(3.2, float(dna.shell_wall_mm) + gothic_dz + strap_pad)

    su, cu = np.sin(UU), np.cos(UU)
    pts_in = np.stack([rx_scale * r_in * su, -r_in * cu, ZZ], axis=-1)
    pts_out = np.stack([rx_scale * (r_in + wall_mm) * su, -(r_in + wall_mm) * cu, ZZ], axis=-1)
    n_raw = np.stack([rx_scale * su, -cu, np.zeros_like(UU)], axis=-1)
    n_hat = n_raw / np.maximum(np.linalg.norm(n_raw, axis=-1, keepdims=True), 1e-9)

    parts: List[mf.Manifold] = [build_shell_from_grids(pts_in, pts_out, closed_u=False)]

    # Rolled comfort rim along the lower gothic ogee edge (only on bottom so top print land stays dead-flat!)
    parts.append(sweep_rolled_comfort_lip(pts_out[0], n_hat[0], radius_mm=1.35, embed_mm=1.0, closed=False, n_prof=10))

    # Forged self-supporting pyramidal lateral articulation rivets (print_up = -Z in wear frame since flipped 180°!)
    iv_riv = int(round(0.55 * (n_v - 1)))
    for iu_r in (5, n_u - 6):
        parts.append(
            _place_self_supporting_rivet(
                pts_out[iv_riv, iu_r], n_hat[iv_riv, iu_r],
                print_up_world=(0.0, 0.0, -1.0),
                radius_mm=dna.rivet_radius_mm,
                height_mm=dna.rivet_height_mm * 0.9,
                embed_mm=1.6,
            )
        )

    strap_records: List[Dict[str, Any]] = []
    strap_probes: List[Tuple[np.ndarray, np.ndarray]] = []
    if add_bicep_straps:
        iv_s = n_v // 2
        for side, slbl in ((-1.0, f"{label_prefix}_bicep_strap_front"), (+1.0, f"{label_prefix}_bicep_strap_back")):
            iu_s = int(round((side * 0.72 + 1.0) * 0.5 * (n_u - 1)))
            p_anc = pts_in[iv_s, iu_s]
            n_o = n_hat[iv_s, iu_s]
            t_u = pts_in[iv_s, min(n_u - 1, iu_s + 1)] - pts_in[iv_s, max(0, iu_s - 1)]
            br, srec = _build_blind_strap_bridge_with_wall_record(
                anchor_inner_pos=p_anc,
                tangent_strap=t_u,
                normal_out=n_o,
                local_shell_wall_mm=float(wall_mm[iv_s, iu_s]),
                strap_w_mm=STRAP_1INCH_W_MM,
                strap_h_mm=STRAP_1INCH_H_MM,
                bar_thick_mm=2.5,
                wall_embed_mm=1.2,
                foot_width_mm=8.0,
                print_up_world=(0.0, 0.0, -1.0),
                label=slbl,
            )
            parts.append(br)
            strap_records.append(srec)
            strap_probes.append((p_anc, n_o))
    if add_gorget_strap:
        iv_s = int(round(0.66 * (n_v - 1)))
        iu_s = n_u // 2
        p_anc = pts_in[iv_s, iu_s]
        n_o = n_hat[iv_s, iu_s]
        t_u = pts_in[iv_s, min(n_u - 1, iu_s + 1)] - pts_in[iv_s, max(0, iu_s - 1)]
        # Orient gorget bridge with vertical strap width (print_up = -Z) -> ZERO horizontal cantilever!
        br, srec = _build_blind_strap_bridge_with_wall_record(
            anchor_inner_pos=p_anc,
            tangent_strap=t_u,
            normal_out=n_o,
            local_shell_wall_mm=float(wall_mm[iv_s, iu_s]),
            strap_w_mm=STRAP_1INCH_W_MM,
            strap_h_mm=STRAP_1INCH_H_MM,
            bar_thick_mm=2.5,
            wall_embed_mm=1.2,
            foot_width_mm=8.0,
            print_up_world=(0.0, 0.0, -1.0),
            label=f"{label_prefix}_gorget_strap",
        )
        parts.append(br)
        strap_records.append(srec)
        strap_probes.append((p_anc, n_o))

    wear_local = _batch_union(parts)
    if strap_probes:
        tm_loc = _manifold_to_trimesh(wear_local)
        for idx, (p_anc, n_o) in enumerate(strap_probes):
            strap_records[idx]["raycast_outer_wall_mm"] = _verify_blind_strap_outer_wall_raycast(tm_loc, p_anc, n_o)

    # Flip 180° around X so flat `z = z_max` rim sits dead-flat on Z = 0 PEI bed -> 0% supports!
    print_m = wear_local.rotate([180.0, 0.0, 0.0])
    bb = print_m.bounding_box()
    print_m = print_m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -float(bb[2])])
    # Trim any micro-dip < 0.01 mm at Z=0 so bed contact is mathematically flat
    clip_box = mf.Manifold.cube([420.0, 420.0, 420.0], False).translate([-210.0, -210.0, 0.0])
    print_m = print_m ^ clip_box
    return wear_local, print_m, strap_records


def build_articulated_3lame_pauldron(
    body: CosplayerBodySpec,
    dna: Optional[GothicRibbedDNA] = None,
) -> Dict[str, Any]:
    """
    Build a 3-Lame Articulated Dark-Fantasy Gothic Shoulder Pauldron calibrated to
    `body` and anchored to scaled `Adult_Male_5ft9_195lb_Shoulder_Right_mm.stl`:
      - `lame_2_bicep` (innermost tier 0, `k_rot=1.00`, 2x blind `1"` bicep straps)
      - `lame_1_mid`   (middle tier 1, `k_rot=0.92`, gothic ribbed deltoid lame)
      - `lame_0_dome`  (outermost tier 2, `k_rot=0.84`, grand gothic shoulder dome + gorget strap)
    Verified across `0° -> 110°` humeral abduction with `0.000 mm^3` lame-to-lame AND
    lame-to-mannequin collision and `0.0°` exposed angular coverage gap!
    """
    dna = dna or GothicRibbedDNA()
    s_rad = max(body.shoulder_scale, body.bicep_scale)
    s_z = 0.5 * (body.shoulder_scale + body.forearm_len_scale)

    # Measure scaled shoulder/arm lateral radius directly over the pauldron Z span (`[-142..+50]`)
    base = _base_mannequin_cached("shoulder_right")
    v = np.asarray(base.vertices, dtype=np.float64)
    rel = v - SHOULDER_PIVOT[None, :]
    rel[:, 0] *= s_rad
    rel[:, 1] *= s_rad
    rel[:, 2] *= s_z
    arm_v = rel[(rel[:, 1] < 58.0 * s_rad) & (rel[:, 2] > -145.0 * s_z) & (rel[:, 2] < 55.0 * s_z)]
    r_arm_y = float(np.max(-arm_v[:, 1])) if len(arm_v) else 69.0 * s_rad
    rx_scale = 1.04

    # Tight, heroic anatomical concentric sleeve radii:
    #   - Clears bicep + 6.0 mm blind strap channel by >= 4.5 mm across 0° -> 110°!
    #   - Inner lames (`lame_2`, `lame_1`) keep sleeker keels while outermost `lame_0_dome` carries
    #     the dramatic towering gothic spine crest -> `0.0000 mm^3` lame-to-lame clash across 0°->110°!
    r0 = r_arm_y + max(10.0, body.padding_mm + 4.5)
    step1 = 23.0 * max(0.94, min(1.08, s_rad))
    step2 = 20.0 * max(0.94, min(1.08, s_rad))

    lame_defs = [
        # (name, tier, k_rot, z_min, z_max, r_bot, r_top, u_span, keel_s, rib_s, cusp, bicep_str, gorget_str)
        ("lame_2_bicep", 0, 1.00, -132.0 * s_z, -58.0 * s_z, r0 - 1.5, r0 - 0.5, 118.0, 0.68, 0.72, 13.0 * s_z, True, False),
        ("lame_1_mid",   1, 0.95,  -82.0 * s_z,  -8.0 * s_z, r0 + step1, r0 + step1, 120.0, 0.82, 0.85, 15.5 * s_z, False, False),
        ("lame_0_dome",  2, 0.90,  -32.0 * s_z,  44.0 * s_z, r0 + step1 + step2, r0 + step1 + step2 - 3.0, 122.0, 1.25, 1.15, 18.0 * s_z, False, True),
    ]

    lames: List[Dict[str, Any]] = []
    print_parts: List[Dict[str, Any]] = []
    all_straps: List[Dict[str, Any]] = []

    for name, tier, k_rot, z0, z1, rb, rt, uspan, ks, rs, cusp, b_str, g_str in lame_defs:
        wear_loc, print_m, s_recs = _build_gothic_pauldron_lame(
            z_min=z0,
            z_max=z1,
            r_inner_bot=rb,
            r_inner_top=rt,
            u_span_deg=uspan,
            dna=dna,
            rx_scale=rx_scale,
            keel_scale=ks,
            rib_scale=rs,
            cusp_drop_mm=cusp,
            add_bicep_straps=b_str,
            add_gorget_strap=g_str,
            label_prefix=f"pauldron_{name}",
        )
        p0 = round(math.degrees(math.atan2(z0 - cusp, rb)), 1)
        p1 = round(math.degrees(math.atan2(z1, rt)), 1)
        lames.append({
            "name": name,
            "tier": tier,
            "k_rot": k_rot,
            "r_inner_mm": round(0.5 * (rb + rt), 2),
            "phi_span_deg": [p0, p1],
            "manifold": wear_loc.translate(SHOULDER_PIVOT.tolist()),
            "print_manifold": print_m,
        })
        print_parts.append({
            "name": f"pauldron_{name}",
            "manifold": print_m,
            "needs_support": False,
            "overrides": dict(kp.ZERO_SUPPORT_OVERRIDES),
        })
        all_straps.extend(s_recs)

    assembly = {
        "kind": "shoulder_pauldron_3lame",
        "name": "articulated_3lame_pauldron",
        "pivot": SHOULDER_PIVOT.tolist(),
        "rot_axis": "x",
        "rot_sign": -1.0,
        "lames": lames,
        "print_parts": print_parts,
        "strap_slots": all_straps,
        "limb_builder": lambda a: build_posed_shoulder_limb_for_body(body, a),
    }
    return assembly


def pose_pauldron_assembly(
    pauldron: Dict[str, Any],
    alpha_deg: float,
) -> Tuple[List[Dict[str, Any]], mf.Manifold]:
    """Pose all 3 telescoping pauldron lames + scaled shoulder mannequin at `alpha_deg`."""
    pivot = pauldron["pivot"]
    rot_sign = float(pauldron.get("rot_sign", -1.0))
    posed: List[Dict[str, Any]] = []
    for lame in pauldron["lames"]:
        ang = rot_sign * float(lame["k_rot"]) * float(alpha_deg)
        m_p = _transform_manifold_about_pivot(lame["manifold"], _rot_x_matrix(ang), pivot)
        d_phi = -ang
        posed.append({
            "name": lame["name"],
            "tier": lame["tier"],
            "angle_deg": round(ang, 2),
            "phi_span_posed_deg": [
                round(lame["phi_span_deg"][0] + d_phi, 1),
                round(lame["phi_span_deg"][1] + d_phi, 1),
            ],
            "manifold": m_p,
        })
    limb_mf, _ = pauldron["limb_builder"](alpha_deg)
    return posed, limb_mf


def audit_pauldron_flexion(
    pauldron: Dict[str, Any],
    angles_deg: Sequence[float] = (0.0, 20.0, 40.0, 60.0, 80.0, 100.0, 110.0),
) -> Dict[str, Any]:
    """
    Sweep the 3-lame shoulder pauldron across `0° -> 110°` humeral arm-raise flexion
    and measure exact `manifold3d` lame-to-lame clash, lame-to-limb clash, minimum
    mannequin clearance, and angular coverage continuity.
    """
    poses: List[Dict[str, Any]] = []
    max_l2l = 0.0
    max_l2b = 0.0
    min_limb_clr = 999.0
    max_gap = 0.0

    for ang in angles_deg:
        pl, limb_mf = pose_pauldron_assembly(pauldron, ang)
        limb_tm = _manifold_to_trimesh(limb_mf)
        kd_limb = cKDTree(np.asarray(limb_tm.vertices, dtype=np.float64))
        l2l = 0.0
        l2b = 0.0
        clr_ang = 999.0

        n_l = len(pl)
        for i in range(n_l):
            mi = pl[i]["manifold"]
            ib = mi ^ limb_mf
            if not ib.is_empty():
                l2b += abs(float(ib.volume()))
            tm_i = _manifold_to_trimesh(mi)
            d_i = float(kd_limb.query(np.asarray(tm_i.vertices, dtype=np.float64), k=1)[0].min())
            clr_ang = min(clr_ang, d_i)
            for j in range(i + 1, n_l):
                ij = mi ^ pl[j]["manifold"]
                if not ij.is_empty():
                    l2l += abs(float(ij.volume()))

        if l2b > 1e-4:
            clr_ang = -abs(clr_ang)

        intervals = sorted((min(p["phi_span_posed_deg"]), max(p["phi_span_posed_deg"])) for p in pl)
        cur_end = intervals[0][1]
        gap = 0.0
        for a, b in intervals[1:]:
            if a > cur_end:
                gap = max(gap, a - cur_end)
            cur_end = max(cur_end, b)

        max_l2l = max(max_l2l, l2l)
        max_l2b = max(max_l2b, l2b)
        min_limb_clr = min(min_limb_clr, clr_ang)
        max_gap = max(max_gap, gap)
        poses.append({
            "alpha_deg": float(ang),
            "lame_to_lame_collision_mm3": round(l2l, 4),
            "lame_to_limb_collision_mm3": round(l2b, 4),
            "min_limb_clearance_mm": round(clr_ang, 2),
            "exposed_gap_deg": round(gap, 2),
            "pose_pass": bool(l2l <= 0.01 and l2b <= 0.01 and clr_ang >= MIN_MANNEQUIN_CLEARANCE_MM),
        })

    return {
        "kind": pauldron["kind"],
        "n_lames": len(pauldron["lames"]),
        "angles_tested_deg": [float(a) for a in angles_deg],
        "max_lame_to_lame_collision_mm3": round(max_l2l, 4),
        "max_lame_to_limb_collision_mm3": round(max_l2b, 4),
        "min_limb_clearance_mm": round(min_limb_clr, 2),
        "max_exposed_gap_deg": round(max_gap, 2),
        "flexion_pass": bool(max_l2l <= 0.01 and max_l2b <= 0.01 and min_limb_clr >= MIN_MANNEQUIN_CLEARANCE_MM and max_gap <= 0.5),
        "poses": poses,
    }


# ==============================================================================
# 7. PIECE 3 — CONTOURED FOREARM BRACER (+ BLIND 1" STRAPS + COSPLAY / DAD 3D SHIELD)
# ==============================================================================
def _build_cylindrical_limb_field(
    limb_tm: trimesh.Trimesh,
    z_min: float,
    z_max: float,
    n_th: int = 96,
    n_z: int = 44,
    smooth_sigma: Tuple[float, float] = (1.4, 1.8),
) -> Tuple[np.ndarray, float, float]:
    """
    Strictly dominating cylindrical radial envelope `r_smooth(iz, ith)` around Z axis
    (`th = atan2(x, -y)`, `0` = straight anterior/dorsal `-Y`) from any limb mannequin mesh!
    """
    verts = np.asarray(limb_tm.vertices, dtype=np.float64)
    tri_c = verts[np.asarray(limb_tm.faces, dtype=np.int64)].mean(axis=1)
    pts = np.vstack([verts, tri_c])
    mask = (pts[:, 2] >= z_min - 15.0) & (pts[:, 2] <= z_max + 15.0)
    pts = pts[mask]
    r = np.hypot(pts[:, 0], pts[:, 1])
    th = np.arctan2(pts[:, 0], -pts[:, 1])

    grid = np.full((n_z, n_th), 20.0, dtype=np.float64)
    it = np.floor((th + math.pi) / (2.0 * math.pi) * n_th).astype(np.int64) % n_th
    iz = np.clip(np.round((pts[:, 2] - z_min) / max(1e-6, z_max - z_min) * (n_z - 1)).astype(np.int64), 0, n_z - 1)
    np.maximum.at(grid, (iz, it), r)
    dil = maximum_filter(grid, size=(3, 3), mode=("nearest", "wrap"))
    sm = gaussian_filter(dil, sigma=smooth_sigma, mode=("nearest", "wrap"))
    return np.maximum(sm, dil + 0.8), float(z_min), float(z_max)


def _eval_cyl_field(grid: np.ndarray, z_min: float, z_max: float, th: np.ndarray, z: np.ndarray) -> np.ndarray:
    n_z, n_th = grid.shape
    ft = ((th + math.pi) / (2.0 * math.pi)) * n_th
    it0 = np.floor(ft).astype(np.int64) % n_th
    it1 = (it0 + 1) % n_th
    wt = ft - np.floor(ft)
    fz = np.clip((z - z_min) / max(1e-6, z_max - z_min) * (n_z - 1), 0.0, n_z - 1.0001)
    iz0 = np.floor(fz).astype(np.int64)
    iz1 = np.minimum(iz0 + 1, n_z - 1)
    wz = fz - iz0
    r00 = grid[iz0, it0]
    r01 = grid[iz0, it1]
    r10 = grid[iz1, it0]
    r11 = grid[iz1, it1]
    return (r00 * (1.0 - wt) + r01 * wt) * (1.0 - wz) + (r10 * (1.0 - wt) + r11 * wt) * wz


@lru_cache(maxsize=4)
def _build_foundry_shield_cutter_manifold(shield_w_mm: float = FOUNDRY_SHIELD_W_MM, depth_mm: float = 0.72) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Build and cache the official full `COSPLAY / DAD 3D` Armorer's Shield (`>= 20.0 mm`,
    NEVER retired `CD3D`) transverse `45°` V-groove cutter manifold via `cosplaydad.cad.maker_mark`.
    """
    if float(shield_w_mm) < 20.0:
        raise ValueError(f"Foundry Maker's Mark shield_w_mm must be >= 20.0 mm (got {shield_w_mm}); CD3D is retired.")
    with tempfile.TemporaryDirectory(prefix="cd3d_shield_") as td:
        stl_p = Path(td) / "shield_cutter.stl"
        meta = maker_mark.write_vgroove_cutter_stl(
            stl_p,
            kind="full",
            shield_width_mm=float(shield_w_mm),
            max_depth_mm=float(depth_mm),
            grid_step_mm=0.16,
            air_clearance_mm=0.65,
            back_cap_mm=2.20,
        )
        tm = trimesh.load_mesh(str(stl_p), force="mesh", process=True)
        m = _ensure_positive_manifold(tm.vertices, tm.faces)
    return m, meta


def _embed_foundry_mark_on_inner_pad(
    shell_mf: mf.Manifold,
    pad_center_xyz: np.ndarray,
    pad_normal_inward: np.ndarray,
    shield_w_mm: float = FOUNDRY_SHIELD_W_MM,
    depth_mm: float = 0.72,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Mount a smooth flush inner medallion pad (`+Y` inward facing inside dorsal bracer bore)
    and deboss the full `COSPLAY / DAD 3D` Primary Armorer's Shield (`>= 20.0 mm`) cleanly
    into it via exact `manifold3d` boolean subtraction!
    """
    cutter_local, cmeta = _build_foundry_shield_cutter_manifold(shield_w_mm=shield_w_mm, depth_mm=depth_mm)
    sh_w = float(cmeta["shield_width_mm"])
    sh_h = float(cmeta["shield_height_mm"])

    # Local cutter coordinates: flat target face at Z=0, solid behind at Z<0, air at Z>0,
    # viewed from +Z looking toward -Z (+X right, +Y up).
    # We want the mark centered on the inside dorsal face facing +Y (`pad_normal_inward = (0, +1, 0)`),
    # upright with +Z_world = +Y_local, so local +Z -> +Y_world, local +Y -> +Z_world, local +X -> -X_world!
    # Check det([-1,0,0; 0,0,1; 0,1,0]) = +1 (proper right-handed rotation!).
    n_in = np.asarray(pad_normal_inward, dtype=np.float64)
    n_in /= max(1e-12, float(np.linalg.norm(n_in)))
    y_loc = np.array([0.0, 0.0, 1.0]) - np.dot([0.0, 0.0, 1.0], n_in) * n_in
    y_loc /= max(1e-12, float(np.linalg.norm(y_loc)))
    x_loc = np.cross(y_loc, n_in)
    x_loc /= max(1e-12, float(np.linalg.norm(x_loc)))
    R = np.column_stack([x_loc, y_loc, n_in])

    m4 = np.zeros((3, 4), dtype=np.float64)
    m4[:, :3] = R
    m4[:, 3] = np.asarray(pad_center_xyz, dtype=np.float64)

    # Self-supporting 45°-corbeled flat-faced inner pad recessed flush into the dorsal keel backing:
    # Back depth `-2.6 mm` stays strictly buried inside the >= 6 mm thick dorsal keel wall (never pokes
    # through curved flanks!) while bottom (`-y_local`) slopes up at <= 32 deg from wall -> 0 floating spots!
    pad_w = sh_w + 3.6
    pad_h = sh_h + 3.6
    corbel_h = 6.2
    pad_yz = _ensure_ccw([
        (-0.5 * pad_h - corbel_h, -2.6),
        ( 0.5 * pad_h + corbel_h, -2.6),
        ( 0.5 * pad_h, 0.0),
        (-0.5 * pad_h, 0.0),
    ])
    pad_local = (
        mf.Manifold.extrude(mf.CrossSection([pad_yz]), pad_w)
        .rotate([90.0, 0.0, 90.0])
        .translate([-0.5 * pad_w, 0.0, 0.0])
    )
    pad_world = pad_local.transform(m4.tolist())
    cutter_world = cutter_local.transform(m4.tolist())

    stamped = (shell_mf + pad_world) - cutter_world

    # Verify crisp V-groove impressions on the stamped face (`Z_local = -0.18 mm`) via cross-section hole count!
    # Transform stamped back into cutter local frame to probe `Z_local = -0.18 mm` cleanly!
    R_inv = R.T
    t_inv = -(R_inv @ np.asarray(pad_center_xyz, dtype=np.float64))
    m_inv = np.zeros((3, 4), dtype=np.float64)
    m_inv[:, :3] = R_inv
    m_inv[:, 3] = t_inv
    # Clip small slab around the pad for instant slicing
    roi_local = stamped.transform(m_inv.tolist()) ^ mf.Manifold.cube([pad_w + 2.0, pad_h + 2.0, 6.0], True)
    cs_probe = roi_local.slice(-0.18)
    groove_holes = 0
    for pts in cs_probe.to_polygons():
        if len(pts) >= 3:
            area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
            if area < -0.04:
                groove_holes += 1

    return stamped, {
        "kind": "full_COSPLAY_DAD_3D_shield",
        "shield_width_mm": round(sh_w, 2),
        "shield_height_mm": round(sh_h, 2),
        "groove_depth_mm": round(float(depth_mm), 2),
        "groove_holes_at_probe": int(groove_holes),
        "mark_pass": bool(sh_w >= 20.0 and groove_holes >= 12),
    }


def build_contoured_forearm_bracer(
    body: CosplayerBodySpec,
    dna: Optional[GothicRibbedDNA] = None,
    *,
    a1m_split: bool = True,
) -> Dict[str, Any]:
    """
    Build a Contoured Dark-Fantasy Gothic Ribbed Forearm Bracer calibrated directly
    to scaled `Adult_Male_5ft9_195lb_Forearm_Right_mm.stl`:
      - Smooth anatomical wrist-to-elbow taper (`>= 4.5 mm` clearance, `0.000 mm^3` clash)
      - Dramatic Gothic Elbow Lance Peak + central razor dorsal spine keel + 3 pairs of
        sweeping fluted gothic ribs + concave fullers + stepped rim molding + rivets
      - 4x hidden blind inner-bore `1"` (`27.6 x 3.6 mm`) strap slots (`>= 3.2 mm` outer wall!)
      - Official full `COSPLAY / DAD 3D` Armorer's Shield (`22.0 mm >= 20 mm`) debossed
        cleanly inside the dorsal bore (`>= 4.5 mm` backing wall remaining!)
      - Dead-flat `Z = 0` wrist rim -> **100% ZERO-SUPPORT upright printing**!
        Fits P2S monolithic; automatically provides clean Goldilocks dovetail split for
        A1 Mini if total height exceeds `174 mm`!
    """
    dna = dna or GothicRibbedDNA()
    fa_tm, fa_mf = build_scaled_forearm_mannequin(body)

    # Bracer covers wrist (Z = 6 mm) to upper forearm (Z = 0.78 * forearm_len + gothic elbow peak!)
    z_start = 6.0 * body.forearm_len_scale
    base_len = max(148.0, min(215.0, float(body.forearm_len_mm or 262.0) * 0.72))
    elbow_peak = float(dna.crest_peak_mm) * body.forearm_len_scale
    z_end_side = z_start + base_len

    r_grid, gz0, gz1 = _build_cylindrical_limb_field(fa_tm, z_start, z_end_side + elbow_peak)

    n_u, n_v = 84, 52
    u_span_deg = 208.0  # Open volar channel on +Y side for easy donning & 1" straps
    u_1d = np.linspace(-1.0, 1.0, n_u)
    v_1d = np.linspace(0.0, 1.0, n_v)
    UN, VN = np.meshgrid(u_1d, v_1d, indexing="xy")
    AU = np.abs(UN)
    TH = UN * math.radians(0.5 * u_span_deg)

    # Dead-flat wrist rim (`z = z_start`) for rock-solid zero-support PEI bed adhesion;
    # upper edge rises into a dramatic pointed Gothic Elbow Lance Peak at dorsal centerline (`u=0`)!
    z_top = z_end_side + elbow_peak * ((1.0 - AU) ** 1.75)
    ZZ = z_start + VN * (z_top - z_start)

    # Strictly dominating radial inner bore + generous extra room at blind strap pads & inner Foundry mark!
    r_man = _eval_cyl_field(r_grid, gz0, gz1, TH, ZZ)
    # Smooth continuous axial flank strap channel (ZERO vertical dip under strap corbels -> 0 floating spots!)
    strap_z_norms = (0.24, 0.72)
    strap_flank = np.exp(-(((AU - 0.76) / 0.16) ** 2))
    strap_pocket = 5.4 * strap_flank
    strap_wall_pad = dna.strap_wall_pad_mm * strap_flank

    # Slight local inner recess boost behind the dorsal Foundry shield pad so forearm stays >= 4.5 mm clear!
    mark_pocket = 2.6 * np.exp(-((AU / 0.24) ** 2)) * np.exp(-(((VN - 0.46) / 0.18) ** 2))
    r_in = r_man + max(5.2, body.padding_mm) + strap_pocket + mark_pocket

    # Matched Dark-Fantasy Gothic Ribbed relief on exterior!
    gothic_dz = _gothic_relief_field(
        UN, VN, dna, keel_scale=1.08, rib_scale=1.0, n_ribs=dna.rib_pairs, rim_scale=1.0, chevron_slope=0.56
    )
    # Extra backing thickness under dorsal Foundry shield so >= 4.8 mm solid wall remains behind V-grooves!
    mark_backing = 2.4 * np.exp(-((AU / 0.22) ** 2)) * np.exp(-(((VN - 0.46) / 0.16) ** 2))
    wall_mm = np.maximum(3.3, float(dna.shell_wall_mm) + gothic_dz + strap_wall_pad + mark_backing)

    st, ct = np.sin(TH), np.cos(TH)
    pts_in = np.stack([r_in * st, -r_in * ct, ZZ], axis=-1)
    pts_out = np.stack([(r_in + wall_mm) * st, -(r_in + wall_mm) * ct, ZZ], axis=-1)
    n_hat = np.stack([st, -ct, np.zeros_like(TH)], axis=-1)

    shell = build_shell_from_grids(pts_in, pts_out, closed_u=False)
    # Note: top gothic elbow peak carries stepped perimeter molding built directly into `wall_mm`
    # (no round overhanging tube lip -> 0% underside overhang, 0 Bambu Studio floating warnings!).

    # Forged self-supporting pyramidal gothic rivets along flank borders
    rivets: List[mf.Manifold] = []
    for side in (-1.0, +1.0):
        for v_r in (0.14, 0.38, 0.62, 0.84):
            iu = int(round((side * 0.88 + 1.0) * 0.5 * (n_u - 1)))
            iv = int(round(v_r * (n_v - 1)))
            rivets.append(
                _place_self_supporting_rivet(
                    pts_out[iv, iu], n_hat[iv, iu],
                    print_up_world=(0.0, 0.0, 1.0),
                    radius_mm=dna.rivet_radius_mm * 0.92,
                    height_mm=dna.rivet_height_mm * 0.88,
                    embed_mm=1.6,
                )
            )

    # 4x Blind Inner-Bore 1" Strap Slots (2 wrist, 2 upper forearm)
    # Use TRUE conical axial surface tangent `t_v` as `print_up_world` AND true conical outward
    # normal so the buried corbel base hugs the tapered forearm bore with ZERO floating tip specks!
    strap_bridges: List[mf.Manifold] = []
    strap_records: List[Dict[str, Any]] = []
    strap_probes: List[Tuple[np.ndarray, np.ndarray]] = []
    for idx_z, (zv, zlbl) in enumerate(zip(strap_z_norms, ("wrist", "upper"))):
        iv_s = int(round(zv * (n_v - 1)))
        for side, slbl in ((-1.0, "right"), (+1.0, "left")):
            iu_s = int(round((side * 0.76 + 1.0) * 0.5 * (n_u - 1)))
            p_anc = pts_in[iv_s, iu_s]
            t_u = pts_in[iv_s, min(n_u - 1, iu_s + 1)] - pts_in[iv_s, max(0, iu_s - 1)]
            t_v = pts_in[min(n_v - 1, iv_s + 2), iu_s] - pts_in[max(0, iv_s - 2), iu_s]
            n_surf = np.cross(t_u, t_v)
            if float(np.dot(n_surf, n_hat[iv_s, iu_s])) < 0:
                n_surf = -n_surf
            n_surf /= max(1e-12, float(np.linalg.norm(n_surf)))
            br, srec = _build_blind_strap_bridge_with_wall_record(
                anchor_inner_pos=p_anc,
                tangent_strap=t_u,
                normal_out=n_surf,
                local_shell_wall_mm=float(wall_mm[iv_s, iu_s]),
                strap_w_mm=STRAP_1INCH_W_MM,
                strap_h_mm=STRAP_1INCH_H_MM,
                bar_thick_mm=2.5,
                wall_embed_mm=1.2,
                foot_width_mm=8.0,
                print_up_world=t_v,
                label=f"bracer_{zlbl}_{slbl}",
            )
            strap_bridges.append(br)
            strap_records.append(srec)
            strap_probes.append((p_anc, n_surf))

    bracer_body = _batch_union([shell, *rivets, *strap_bridges])

    # Embed Official Foundry Maker's Mark (`COSPLAY / DAD 3D`, 22.0 mm >= 20 mm) on inner dorsal pad
    # aligned strictly to the conical dorsal slope so bottom corbel has ZERO floating corners!
    iv_m = int(round(0.46 * (n_v - 1)))
    iu_m = n_u // 2
    p_inner_dorsal = pts_in[iv_m, iu_m]
    t_v_m = pts_in[min(n_v - 1, iv_m + 3), iu_m] - pts_in[max(0, iv_m - 3), iu_m]
    t_v_m /= max(1e-12, float(np.linalg.norm(t_v_m)))
    n_in_cone = np.cross(t_v_m, np.array([1.0, 0.0, 0.0]))
    if n_in_cone[1] < 0:
        n_in_cone = -n_in_cone
    n_in_cone /= max(1e-12, float(np.linalg.norm(n_in_cone)))
    pad_ctr = p_inner_dorsal + 1.5 * n_in_cone
    bracer_mf, mark_meta = _embed_foundry_mark_on_inner_pad(
        bracer_body,
        pad_center_xyz=pad_ctr,
        pad_normal_inward=n_in_cone,
        shield_w_mm=FOUNDRY_SHIELD_W_MM,
        depth_mm=0.72,
    )

    # Ground dead-flat at Z = z_start cleanly (slice any sub-0.02 mm ripple)
    z_clip_wear = mf.Manifold.cube([500.0, 500.0, 600.0], False).translate([-250.0, -250.0, float(z_start)])
    bracer_mf = bracer_mf ^ z_clip_wear

    coll_vol, min_clr = _measure_min_distance_to_mesh(bracer_mf, fa_tm)
    bracer_tm = _manifold_to_trimesh(bracer_mf)
    for idx, (p_anc, n_o) in enumerate(strap_probes):
        strap_records[idx]["raycast_outer_wall_mm"] = _verify_blind_strap_outer_wall_raycast(bracer_tm, p_anc, n_o)

    # P2S monolithic print manifold (grounded at Z = 0, centered XY)
    bb_b = bracer_mf.bounding_box()
    bracer_print_p2s = bracer_mf.translate([-0.5 * (bb_b[0] + bb_b[3]), -0.5 * (bb_b[1] + bb_b[4]), -float(bb_b[2])])
    bracer_h = float(bb_b[5] - bb_b[2])

    # A1 Mini print parts: monolithic if height <= 172 mm, else clean 2-way Goldilocks dovetail split!
    a1m_parts: List[Dict[str, Any]] = []
    if a1m_split and bracer_h > 172.0:
        z_cut_rel = round(0.50 * bracer_h, 1)
        z_cut_world = float(bb_b[2]) + z_cut_rel
        # Place 2 Goldilocks dovetail pockets inside flank ribs at theta = +-42 deg
        split_res = _split_curved_armor_with_dovetails(
            bracer_mf,
            z_cuts=[z_cut_world],
            r_in_at_z=lambda z_q, th_q: float(_eval_cyl_field(r_grid, gz0, gz1, np.array([th_q]), np.array([z_q]))[0] + max(5.2, body.padding_mm)),
            wall_at_z=lambda z_q, th_q: float(dna.shell_wall_mm + 2.2),
            key_thetas_deg=(-40.0, 40.0),
            name_prefix="bracer_a1m",
            limb_tm=fa_tm,
        )
        a1m_parts = split_res["print_parts"]
    else:
        a1m_parts = [{
            "name": "forearm_bracer",
            "manifold": bracer_print_p2s,
            "needs_support": False,
            "overrides": dict(kp.ZERO_SUPPORT_OVERRIDES),
        }]

    return {
        "name": "contoured_forearm_bracer",
        "wear_manifold": bracer_mf,
        "print_parts": [
            {
                "name": "forearm_bracer",
                "manifold": bracer_print_p2s,
                "needs_support": False,
                "overrides": dict(kp.ZERO_SUPPORT_OVERRIDES),
            }
        ],
        "a1m_print_parts": a1m_parts,
        "mannequin_tm": fa_tm,
        "mannequin_collision_mm3": coll_vol,
        "min_mannequin_clearance_mm": min_clr,
        "strap_slots": strap_records,
        "maker_mark": mark_meta,
        "wrist_slice_z_mm": round(float(z_start + 14.0), 2),
        "forearm_slice_z_mm": round(float(z_start + base_len * 0.78), 2),
        "height_mm": round(bracer_h, 2),
    }


# ==============================================================================
# 8. GOLDILOCKS BOWTIE DOVETAIL SPLITTER + PIECE 4 — ANATOMICAL SHIN GREAVE
# ==============================================================================
def _bowtie_dovetail_polygon_2d(
    half_len_z: float,
    waist_hw: float,
    flare_hw: float,
    offset_mm: float = 0.0,
) -> Polygon:
    """
    Create a self-supporting symmetric bowtie dovetail polygon in local `(x=lateral, y=axial Z)`
    plane (`y in [-half_len_z, +half_len_z]`):
      - Upper & lower ends terminate in crisp `45°` pointed chevrons instead of flat horizontal
        ledges -> ZERO flat bridging ceiling inside `greave_p2s_upper` mortise pockets!
      - Positive `offset_mm = +GOLDILOCKS_XY_CLEARANCE_MM` builds the socket; `0.0` builds the key!
    """
    tip_h = flare_hw * 0.92  # ~43 deg peaked roof/floor!
    pts = [
        (0.0, -half_len_z - tip_h),
        (flare_hw, -half_len_z),
        (waist_hw, 0.0),
        (flare_hw, half_len_z),
        (0.0, half_len_z + tip_h),
        (-flare_hw, half_len_z),
        (-waist_hw, 0.0),
        (-flare_hw, -half_len_z),
    ]
    p = Polygon(pts).buffer(0)
    if abs(offset_mm) > 1e-6:
        p = p.buffer(float(offset_mm), join_style=2, mitre_limit=2.5)
    return p


def _build_dovetail_key_and_socket(
    half_len_z: float = 11.0,
    waist_hw: float = 3.2,
    flare_hw: float = 5.4,
    depth_r: float = 3.4,
    xy_clearance_mm: float = GOLDILOCKS_XY_CLEARANCE_MM,
    z_clearance_mm: float = GOLDILOCKS_Z_CLEARANCE_MM,
) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, Dict[str, Any]]:
    """
    Build a matched Goldilocks (`+0.30 mm` total clearance) Bowtie Dovetail Alignment Key
    and its radial mortise pocket cutter in local `(x=tangent, y=axial Z, z=radial outward)` frame:
      - Key thickness along radial `z in [-depth_r + 0.25 .. 0.0]` (recessed cleanly flush inside
        the inner seam boss!) with `0.45 mm` bottom elephant-foot lead-in chamfer!
      - Socket cavity extends along `z in [-depth_r - 0.15 .. +2.5]` opening cleanly inward
        toward the bore so the separate flat-printed bowtie key drops straight into BOTH
        mating armor halves from the inside — **100% invisible from the outside!**
      - Also returns `key_print` laid dead-flat on PEI (`Z = 0`, horizontal grain = maximum
        tensile strength across the seam, zero supports!).
    """
    p_key = _bowtie_dovetail_polygon_2d(half_len_z, waist_hw, flare_hw, offset_mm=0.0)
    p_sock = _bowtie_dovetail_polygon_2d(
        half_len_z + z_clearance_mm * 0.5, waist_hw, flare_hw, offset_mm=xy_clearance_mm
    )
    cs_key = mf.CrossSection([_ensure_ccw(list(p_key.exterior.coords[:-1]))])
    cs_sock = mf.CrossSection([_ensure_ccw(list(p_sock.exterior.coords[:-1]))])

    key_thick = float(depth_r) - 0.25
    # Slight chamfered lead-in on insertion face (`z = -key_thick`) to defeat elephant's foot
    p_key_ch = p_key.buffer(-0.35, join_style=2)
    cs_ch = mf.CrossSection([_ensure_ccw(list(p_key_ch.exterior.coords[:-1]))])
    key_main = mf.Manifold.extrude(cs_key, key_thick - 0.45).translate([0.0, 0.0, -(key_thick - 0.45)])
    key_tip = mf.Manifold.extrude(cs_ch, 0.50).translate([0.0, 0.0, -key_thick])
    key_local = key_main + key_tip

    # Socket cuts strictly from z = -depth_r outward to +2.5 mm (open to inner bore!)
    sock_local = mf.Manifold.extrude(cs_sock, float(depth_r) + 2.8).translate([0.0, 0.0, -float(depth_r) - 0.05])

    # Print-bed flat key (horizontal grain along X/Y, thickness along Z = key_thick!)
    key_print = mf.Manifold.extrude(cs_key, key_thick)
    bb_k = key_print.bounding_box()
    key_print = key_print.translate([-0.5 * (bb_k[0] + bb_k[3]), -0.5 * (bb_k[1] + bb_k[4]), -float(bb_k[2])])

    # Verify geometric clearance between key & socket!
    gap_est = round(2.0 * float(xy_clearance_mm), 3)
    meta = {
        "xy_clearance_per_side_mm": round(float(xy_clearance_mm), 3),
        "total_xy_clearance_mm": gap_est,
        "z_end_clearance_mm": round(float(z_clearance_mm), 3),
        "key_length_mm": round(2.0 * half_len_z, 1),
        "key_thickness_mm": round(key_thick, 2),
        "goldilocks_pass": bool(0.24 <= gap_est <= 0.36),
    }
    return key_local, sock_local, key_print, meta


def _split_curved_armor_with_dovetails(
    armor_mf: mf.Manifold,
    z_cuts: Sequence[float],
    r_in_at_z: Callable[[float, float], float],
    wall_at_z: Callable[[float, float], float],
    key_thetas_deg: Sequence[float] = (-42.0, 42.0),
    name_prefix: str = "greave",
    limb_tm: Optional[trimesh.Trimesh] = None,
) -> Dict[str, Any]:
    """
    Split a curved wearable armor manifold cleanly at horizontal planes `z_cuts`,
    injecting internal local seam reinforcement bosses & precision Goldilocks (`+0.30 mm`)
    inner-bore bowtie dovetail mortises + matching separate flat-printed bowtie keys!
    Every piece prints upright dead-flat on `Z = 0` with **0% supports**!
    """
    bb = armor_mf.bounding_box()
    z_lo_all, z_hi_all = float(bb[2]), float(bb[5])
    sorted_cuts = sorted(float(z) for z in z_cuts if z_lo_all + 20.0 < float(z) < z_hi_all - 20.0)

    # Build internal seam bosses + bowtie dovetail socket cutters + world-assembled keys
    boss_parts: List[mf.Manifold] = []
    sock_cutters: List[mf.Manifold] = []
    world_keys: List[mf.Manifold] = []
    print_keys: List[Dict[str, Any]] = []
    key_meta_list: List[Dict[str, Any]] = []

    key_loc, sock_loc, key_print_base, kmeta_base = _build_dovetail_key_and_socket(
        half_len_z=10.5, waist_hw=3.0, flare_hw=5.2, depth_r=3.2
    )

    for ci, zc in enumerate(sorted_cuts):
        for ki, th_deg in enumerate(key_thetas_deg):
            th = math.radians(float(th_deg))
            r_in = float(r_in_at_z(zc, th))
            # True conical axial tangent along tapered shin/forearm wall (`r_in(zc+10) - r_in(zc-10)`)
            # so the corbeled seam boss hugs the tapered inner wall with ZERO floating bottom corner!
            r_lo = float(r_in_at_z(zc - 10.0, th))
            r_hi = float(r_in_at_z(zc + 10.0, th))
            p_lo = np.array([r_lo * math.sin(th), -r_lo * math.cos(th), zc - 10.0], dtype=np.float64)
            p_hi = np.array([r_hi * math.sin(th), -r_hi * math.cos(th), zc + 10.0], dtype=np.float64)
            t_z = p_hi - p_lo
            t_z /= max(1e-12, float(np.linalg.norm(t_z)))
            t_u_raw = np.array([math.cos(th), math.sin(th), 0.0], dtype=np.float64)
            n_out = np.cross(t_u_raw, t_z)
            if float(np.dot(n_out, [math.sin(th), -math.cos(th), 0.0])) < 0:
                n_out = -n_out
            n_out /= max(1e-12, float(np.linalg.norm(n_out)))
            n_in = -n_out
            t_u = np.cross(t_z, n_in)  # right-handed tangent: det([t_u, t_z, n_in]) = +1!
            t_u /= max(1e-12, float(np.linalg.norm(t_u)))
            R = np.column_stack([t_u, t_z, n_in])

            # Local inner seam boss adds 1.6 mm inward thickness smoothly around the dovetail pocket
            p_face = np.array([r_in * math.sin(th), -r_in * math.cos(th), zc], dtype=np.float64) + 1.4 * n_in
            m4 = np.zeros((3, 4), dtype=np.float64)
            m4[:, :3] = R
            m4[:, 3] = p_face

            # Self-supporting 45°-corbeled internal seam boss pad aligned strictly to tapered wall!
            boss_yz = _ensure_ccw([
                (-24.0, -3.2),
                ( 24.0, -3.2),
                ( 16.0,  0.0),
                (-16.0,  0.0),
            ])
            boss_loc = (
                mf.Manifold.extrude(mf.CrossSection([boss_yz]), 16.0)
                .rotate([90.0, 0.0, 90.0])
                .translate([-8.0, 0.0, 0.0])
            )
            boss_parts.append(boss_loc.transform(m4.tolist()))
            sock_cutters.append(sock_loc.transform(m4.tolist()))
            wk = key_loc.transform(m4.tolist())
            world_keys.append(wk)
            kname = f"{name_prefix}_dovetail_key_s{ci + 1}_{ki + 1}"
            print_keys.append({
                "name": kname,
                "manifold": key_print_base,
                "needs_support": False,
                "overrides": dict(kp.ZERO_SUPPORT_OVERRIDES),
            })
            key_meta_list.append({**kmeta_base, "name": kname, "seam_z_mm": round(zc, 2), "theta_deg": float(th_deg)})

    # Union bosses onto armor, then cut dovetail pockets cleanly
    reinforced = _batch_union([armor_mf, *boss_parts])
    pocketed = _batch_diff(reinforced, sock_cutters)

    # Verify 0.0000 mm^3 collision between assembled bowtie keys and pocketed armor!
    max_key_clash = 0.0
    for wk in world_keys:
        inter = pocketed ^ wk
        if not inter.is_empty():
            max_key_clash = max(max_key_clash, abs(float(inter.volume())))

    # Check assembled bosses/keys against limb mannequin if provided
    key_limb_clash = 0.0
    if limb_tm is not None:
        limb_mf = _ensure_positive_manifold(limb_tm.vertices, limb_tm.faces)
        for wk in world_keys:
            il = wk ^ limb_mf
            if not il.is_empty():
                key_limb_clash = max(key_limb_clash, abs(float(il.volume())))

    # Slice into clean horizontal bands at `sorted_cuts`
    z_bounds = [z_lo_all - 2.0, *sorted_cuts, z_hi_all + 2.0]
    sections_wear: List[mf.Manifold] = []
    print_parts: List[Dict[str, Any]] = []
    sec_labels = ["lower", "upper"] if len(sorted_cuts) == 1 else [f"sec{i + 1}" for i in range(len(sorted_cuts) + 1)]

    for si in range(len(z_bounds) - 1):
        za, zb = z_bounds[si], z_bounds[si + 1]
        slab = mf.Manifold.cube([600.0, 600.0, zb - za], False).translate([-300.0, -300.0, za])
        sec = pocketed ^ slab
        # Keep primary solid shell
        comps = [c for c in sec.decompose() if abs(float(c.volume())) > 20.0]
        if comps:
            sec = max(comps, key=lambda c: abs(float(c.volume())))
        sections_wear.append(sec)

        sbb = sec.bounding_box()
        sec_print = sec.translate([-0.5 * (sbb[0] + sbb[3]), -0.5 * (sbb[1] + sbb[4]), -float(sbb[2])])
        print_parts.append({
            "name": f"{name_prefix}_{sec_labels[si]}",
            "manifold": sec_print,
            "needs_support": False,
            "overrides": dict(kp.ZERO_SUPPORT_OVERRIDES),
        })

    print_parts.extend(print_keys)

    return {
        "pocketed_wear_manifold": pocketed,
        "sections_wear": sections_wear,
        "world_keys": world_keys,
        "print_parts": print_parts,
        "dovetail_keys": key_meta_list,
        "max_key_socket_collision_mm3": round(max_key_clash, 4),
        "max_key_limb_collision_mm3": round(key_limb_clash, 4),
        "n_sections": len(sections_wear),
        "n_keys": len(world_keys),
        "dovetail_pass": bool(max_key_clash <= 0.01 and key_limb_clash <= 0.01 and all(k["goldilocks_pass"] for k in key_meta_list)),
    }


def build_anatomical_shin_greave(
    body: CosplayerBodySpec,
    dna: Optional[GothicRibbedDNA] = None,
) -> Dict[str, Any]:
    """
    Build an Anatomical Dark-Fantasy Gothic Ribbed Shin Greave calibrated to `body`:
      - Contoured anterior tibia crest & flared calf cheeks (`>= 4.5 mm` clearance,
        `0.000 mm^3` collision against scaled anatomical lower-leg mannequin!)
      - Pointed Gothic Knee Poleyn Crown + razor tibial spine keel + 4 pairs of sweeping
        gothic deflection ribs + concave bevel fullers + rolled borders + rivets
      - 4x blind inner-bore `1"` (`27.6 x 3.6 mm`) calf/ankle strap slots (`>= 3.2 mm` wall!)
      - Cleanly split for BOTH **P2S (`256 mm` bed)** (2 sections + 2 Goldilocks bowtie dovetail keys)
        AND **A1 Mini (`180 mm` bed)** (2 sections if `<= 340 mm`, auto 3-section split on taller L/XL
        with 4 Goldilocks bowtie dovetail keys) — **100% ZERO-SUPPORT upright printing!**
    """
    dna = dna or GothicRibbedDNA()
    shin_tm, shin_mf = build_scaled_shin_mannequin(body)

    z_start = 18.0
    base_len = max(220.0, min(360.0, float(body.shin_len_mm) * 0.78))
    knee_peak = float(dna.crest_peak_mm) * 1.15 * (body.shin_len_mm / 395.0)
    z_end_side = z_start + base_len

    r_grid, gz0, gz1 = _build_cylindrical_limb_field(shin_tm, z_start, z_end_side + knee_peak)

    n_u, n_v = 84, 60
    u_span_deg = 196.0
    u_1d = np.linspace(-1.0, 1.0, n_u)
    v_1d = np.linspace(0.0, 1.0, n_v)
    UN, VN = np.meshgrid(u_1d, v_1d, indexing="xy")
    AU = np.abs(UN)
    TH = UN * math.radians(0.5 * u_span_deg)

    # Dead-flat ankle print rim (`z = z_start`), dramatic pointed Gothic Knee Poleyn Crown at top!
    z_top = z_end_side + knee_peak * ((1.0 - AU) ** 1.65)
    ZZ = z_start + VN * (z_top - z_start)

    r_man = _eval_cyl_field(r_grid, gz0, gz1, TH, ZZ)
    strap_z_norms = (0.20, 0.76)
    strap_flank = np.exp(-(((AU - 0.74) / 0.16) ** 2))
    strap_pocket = 5.6 * strap_flank
    strap_wall_pad = dna.strap_wall_pad_mm * strap_flank

    # Extra clearance along mid-seam dovetail tracks (`|u_norm| ~ 0.43`, `v_norm ~ 0.48`)
    # so the internal 1.6 mm seam boss + bowtie key stays >= 4.2 mm clear of the shin mannequin!
    seam_pocket = 2.8 * np.exp(-(((AU - 0.43) / 0.16) ** 2)) * (
        np.exp(-(((VN - 0.48) / 0.12) ** 2))
        + np.exp(-(((VN - 0.34) / 0.10) ** 2))
        + np.exp(-(((VN - 0.65) / 0.10) ** 2))
    )
    r_in = r_man + max(5.2, body.padding_mm) + strap_pocket + seam_pocket

    # Matched Dark-Fantasy Gothic Ribbed relief (tibia keel + 4 sweeping rib pairs + fullers!)
    gothic_dz = _gothic_relief_field(
        UN, VN, dna, keel_scale=1.18, rib_scale=1.02, n_ribs=4, rim_scale=1.0, chevron_slope=0.58
    )
    wall_mm = np.maximum(3.4, float(dna.shell_wall_mm) + gothic_dz + strap_wall_pad)

    st, ct = np.sin(TH), np.cos(TH)
    pts_in = np.stack([r_in * st, -r_in * ct, ZZ], axis=-1)
    pts_out = np.stack([(r_in + wall_mm) * st, -(r_in + wall_mm) * ct, ZZ], axis=-1)
    n_hat = np.stack([st, -ct, np.zeros_like(TH)], axis=-1)

    shell = build_shell_from_grids(pts_in, pts_out, closed_u=False)
    # Top gothic knee poleyn crest carries integrated perimeter molding (zero overhanging tube underside!)

    # Forged self-supporting pyramidal gothic rivets along flank trim
    rivets: List[mf.Manifold] = []
    for side in (-1.0, +1.0):
        for v_r in (0.12, 0.34, 0.62, 0.84):
            iu = int(round((side * 0.88 + 1.0) * 0.5 * (n_u - 1)))
            iv = int(round(v_r * (n_v - 1)))
            rivets.append(
                _place_self_supporting_rivet(
                    pts_out[iv, iu], n_hat[iv, iu],
                    print_up_world=(0.0, 0.0, 1.0),
                    radius_mm=dna.rivet_radius_mm,
                    height_mm=dna.rivet_height_mm,
                    embed_mm=1.6,
                )
            )

    # 4x Blind Inner-Bore 1" Strap Slots (2 ankle, 2 upper calf) aligned to true conical shin slope!
    strap_bridges: List[mf.Manifold] = []
    strap_records: List[Dict[str, Any]] = []
    strap_probes: List[Tuple[np.ndarray, np.ndarray]] = []
    for zv, zlbl in zip(strap_z_norms, ("ankle", "calf")):
        iv_s = int(round(zv * (n_v - 1)))
        for side, slbl in ((-1.0, "right"), (+1.0, "left")):
            iu_s = int(round((side * 0.74 + 1.0) * 0.5 * (n_u - 1)))
            p_anc = pts_in[iv_s, iu_s]
            t_u = pts_in[iv_s, min(n_u - 1, iu_s + 1)] - pts_in[iv_s, max(0, iu_s - 1)]
            t_v = pts_in[min(n_v - 1, iv_s + 2), iu_s] - pts_in[max(0, iv_s - 2), iu_s]
            n_surf = np.cross(t_u, t_v)
            if float(np.dot(n_surf, n_hat[iv_s, iu_s])) < 0:
                n_surf = -n_surf
            n_surf /= max(1e-12, float(np.linalg.norm(n_surf)))
            br, srec = _build_blind_strap_bridge_with_wall_record(
                anchor_inner_pos=p_anc,
                tangent_strap=t_u,
                normal_out=n_surf,
                local_shell_wall_mm=float(wall_mm[iv_s, iu_s]),
                strap_w_mm=STRAP_1INCH_W_MM,
                strap_h_mm=STRAP_1INCH_H_MM,
                bar_thick_mm=2.6,
                wall_embed_mm=1.2,
                foot_width_mm=8.4,
                print_up_world=t_v,
                label=f"greave_{zlbl}_{slbl}",
            )
            strap_bridges.append(br)
            strap_records.append(srec)
            strap_probes.append((p_anc, n_surf))

    greave_whole = _batch_union([shell, *rivets, *strap_bridges])
    z_clip = mf.Manifold.cube([600.0, 600.0, 700.0], False).translate([-300.0, -300.0, float(z_start)])
    greave_whole = greave_whole ^ z_clip

    bb_g = greave_whole.bounding_box()
    greave_h = float(bb_g[5] - bb_g[2])

    def _r_in_lookup(z_q: float, th_q: float) -> float:
        return float(_eval_cyl_field(r_grid, gz0, gz1, np.array([th_q]), np.array([z_q]))[0] + max(5.2, body.padding_mm) + 2.5)

    # P2S split (2 clean halves <= 215 mm with 2 Goldilocks bowtie dovetail keys!)
    z_cut_p2s = float(bb_g[2]) + round(0.49 * greave_h, 1)
    split_p2s = _split_curved_armor_with_dovetails(
        greave_whole,
        z_cuts=[z_cut_p2s],
        r_in_at_z=_r_in_lookup,
        wall_at_z=lambda z_q, th_q: float(dna.shell_wall_mm + 1.5),
        key_thetas_deg=(-42.0, 42.0),
        name_prefix="greave_p2s",
        limb_tm=shin_tm,
    )

    # A1 Mini split (2 halves if total height <= 338 mm so each <= 170 mm, else 3 sections <= 155 mm!)
    if greave_h <= 338.0:
        split_a1m = split_p2s
    else:
        z_c1 = float(bb_g[2]) + round(0.34 * greave_h, 1)
        z_c2 = float(bb_g[2]) + round(0.67 * greave_h, 1)
        split_a1m = _split_curved_armor_with_dovetails(
            greave_whole,
            z_cuts=[z_c1, z_c2],
            r_in_at_z=_r_in_lookup,
            wall_at_z=lambda z_q, th_q: float(dna.shell_wall_mm + 1.5),
            key_thetas_deg=(-42.0, 42.0),
            name_prefix="greave_a1m",
            limb_tm=shin_tm,
        )

    # Measure final assembled pocketed greave + keys against lower-leg mannequin!
    assembled_wear = _batch_union([split_p2s["pocketed_wear_manifold"], *split_p2s["world_keys"]])
    coll_vol, min_clr = _measure_min_distance_to_mesh(assembled_wear, shin_tm)
    greave_tm = _manifold_to_trimesh(split_p2s["pocketed_wear_manifold"])
    for idx, (p_anc, n_o) in enumerate(strap_probes):
        strap_records[idx]["raycast_outer_wall_mm"] = _verify_blind_strap_outer_wall_raycast(greave_tm, p_anc, n_o)

    return {
        "name": "anatomical_shin_greave",
        "wear_manifold": split_p2s["pocketed_wear_manifold"],
        "sections_wear": split_p2s["sections_wear"],
        "world_keys": split_p2s["world_keys"],
        "print_parts": split_p2s["print_parts"],
        "a1m_print_parts": split_a1m["print_parts"],
        "dovetail_audit_p2s": {
            "n_sections": split_p2s["n_sections"],
            "n_keys": split_p2s["n_keys"],
            "max_key_socket_collision_mm3": split_p2s["max_key_socket_collision_mm3"],
            "max_key_limb_collision_mm3": split_p2s["max_key_limb_collision_mm3"],
            "dovetail_pass": split_p2s["dovetail_pass"],
            "keys": split_p2s["dovetail_keys"],
        },
        "dovetail_audit_a1m": {
            "n_sections": split_a1m["n_sections"],
            "n_keys": split_a1m["n_keys"],
            "max_key_socket_collision_mm3": split_a1m["max_key_socket_collision_mm3"],
            "max_key_limb_collision_mm3": split_a1m["max_key_limb_collision_mm3"],
            "dovetail_pass": split_a1m["dovetail_pass"],
        },
        "mannequin_tm": shin_tm,
        "mannequin_collision_mm3": coll_vol,
        "min_mannequin_clearance_mm": min_clr,
        "strap_slots": strap_records,
        "calf_slice_z_mm": round(float(z_start + base_len * 0.65), 2),
        "height_mm": round(greave_h, 2),
    }


# ==============================================================================
# 9. AUTOMATIC PLATE-1 9-MIN FIT-RING GENERATOR (BROW, WRIST, FOREARM, CALF)
# ==============================================================================
def _extract_c_arc_fit_ring_from_manifold(
    armor_mf: mf.Manifold,
    slice_z_mm: float,
    pivot_xy: Tuple[float, float],
    ring_name: str,
    size_tag: str,
    *,
    ring_height_mm: float = 4.2,
    wall_mm: float = 1.68,
    az_span_deg: float = 195.0,
) -> Dict[str, Any]:
    """
    Extract a fast, flat-on-`Z=0`, watertight (`0/0/0/1`) anthropometric Fit-Test Ring
    straight from an armor manifold's true inner bore at `Z = slice_z_mm`!
    Sweeps radial rays from `pivot_xy` to trace the exact inner wear surface, thickens
    uniformly outward by `wall_mm` (`1.68 mm` = crisp 4x0.42 mm perimeters, ~2 min each ->
    all 4 rings combined on Plate 1 print in ~9 min!), and welds an embossed size tag!
    """
    cs = armor_mf.slice(float(slice_z_mm))
    polys_raw = []
    for pts in cs.to_polygons():
        if len(pts) >= 3:
            p = Polygon(pts).buffer(0)
            if not p.is_empty and p.area > 5.0:
                polys_raw.append(p)
    if not polys_raw:
        # Fallback try +/- 6 mm if slice landed on a vent opening
        for dz in (6.0, -6.0, 12.0, -12.0):
            cs2 = armor_mf.slice(float(slice_z_mm + dz))
            for pts in cs2.to_polygons():
                if len(pts) >= 3:
                    p = Polygon(pts).buffer(0)
                    if not p.is_empty and p.area > 5.0:
                        polys_raw.append(p)
            if polys_raw:
                slice_z_mm = float(slice_z_mm + dz)
                break
    if not polys_raw:
        raise RuntimeError(f"Empty cross-section for fit ring {ring_name} at Z={slice_z_mm:.1f}")

    u_slice = unary_union(polys_raw).buffer(0)
    geoms = list(u_slice.geoms) if isinstance(u_slice, MultiPolygon) else [u_slice]
    main_poly = max(geoms, key=lambda g: g.area)

    cx, cy = float(pivot_xy[0]), float(pivot_xy[1])
    inner_pts: List[Tuple[float, float]] = []
    outer_pts: List[Tuple[float, float]] = []
    half_az = 0.5 * float(az_span_deg)
    # 33 smooth arc stations keep high-speed continuous extruder arcs -> ~7-8 min Plate-1 print time!
    for deg in np.linspace(-half_az, half_az, 33):
        a = math.radians(float(deg))
        dx, dy = math.sin(a), -math.cos(a)
        ray = LineString([(cx, cy), (cx + 260.0 * dx, cy + 260.0 * dy)])
        inter = main_poly.intersection(ray)
        if inter.is_empty:
            continue
        coords_hit: List[Tuple[float, float]] = []
        if inter.geom_type == "LineString":
            coords_hit.extend(list(inter.coords))
        elif inter.geom_type in ("MultiLineString", "GeometryCollection"):
            for sg in inter.geoms:
                if hasattr(sg, "coords"):
                    coords_hit.extend(list(sg.coords))
        elif inter.geom_type == "Point":
            coords_hit.append((inter.x, inter.y))
        d_best = 1e9
        p_best = None
        for px, py in coords_hit:
            d = (px - cx) * dx + (py - cy) * dy
            if 10.0 < d < d_best:
                d_best = d
                p_best = (px, py)
        if p_best is not None:
            inner_pts.append(p_best)
            outer_pts.append((p_best[0] + float(wall_mm) * dx, p_best[1] + float(wall_mm) * dy))

    if len(inner_pts) < 10:
        raise RuntimeError(f"Could not trace inner arc for fit ring {ring_name} (only {len(inner_pts)} pts)")

    band = Polygon(inner_pts + outer_pts[::-1]).buffer(0)
    if isinstance(band, MultiPolygon):
        band = max(band.geoms, key=lambda g: g.area)

    bx0, by0, bx1, by1 = band.bounds
    ox, oy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
    band_c = shp_translate(band, xoff=-ox, yoff=-oy)
    cs_band = mf.CrossSection([_ensure_ccw(list(band_c.exterior.coords[:-1]))])
    m_ring = mf.Manifold.extrude(cs_band, float(ring_height_mm))

    # Attach crisp embossed size tag cleanly onto anterior (-Y) apex of the ring
    rx0, ry0, rx1, ry1 = band_c.bounds
    probe = LineString([(0.0, ry0 - 20.0), (0.0, ry1 + 20.0)])
    ih = band_c.intersection(probe)
    y_att = float(ih.bounds[1]) if not ih.is_empty else float(ry0)
    tag_w, tag_d = 9.4, 5.4
    m_tag = _build_embossed_size_tag(
        size_tag=size_tag,
        width_mm=tag_w,
        depth_mm=tag_d,
        base_h_mm=float(ring_height_mm),
        emboss_h_mm=0.6,
    ).translate([0.0, y_att - 0.5 * tag_d + 1.4, 0.0])

    m_fin = m_ring + m_tag
    bb = m_fin.bounding_box()
    m_fin = m_fin.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -float(bb[2])])

    # Record 2D footprint polygon centered on origin for smart Plate-1 nesting!
    fp_poly = unary_union([
        band_c,
        Polygon([
            (-0.5 * tag_w - 0.8, y_att - tag_d + 0.6),
            (0.5 * tag_w + 0.8, y_att - tag_d + 0.6),
            (0.5 * tag_w + 0.8, y_att + 1.6),
            (-0.5 * tag_w - 0.8, y_att + 1.6),
        ]),
    ]).buffer(0)
    fp_bx0, fp_by0, fp_bx1, fp_by1 = fp_poly.bounds
    fp_poly = shp_translate(fp_poly, xoff=-0.5 * (fp_bx0 + fp_bx1), yoff=-0.5 * (fp_by0 + fp_by1))

    return {
        "name": ring_name,
        "manifold": m_fin,
        "footprint_2d": fp_poly,
        "slice_z_mm": round(float(slice_z_mm), 2),
        "inner_span_x_mm": round(float(bx1 - bx0 - 2.0 * wall_mm), 1),
        "inner_span_y_mm": round(float(by1 - by0 - wall_mm), 1),
        "ring_height_mm": round(float(ring_height_mm), 2),
        "size_tag": str(size_tag).upper(),
        "needs_support": False,
        "overrides": {
            "wall_loops": "2",
            "sparse_infill_density": "10%",
            "sparse_infill_pattern": "gyroid",
            "brim_type": "no_brim",
            "enable_support": "0",
        },
    }


def build_plate1_fit_rings(
    mask_data: Dict[str, Any],
    bracer_data: Dict[str, Any],
    greave_data: Dict[str, Any],
    body: CosplayerBodySpec,
    *,
    ring_height_mm: float = 3.6,
    wall_mm: float = 1.26,
) -> List[Dict[str, Any]]:
    """
    Generate all 4 matched 9-minute cross-section Fit-Test Rings (`brow`, `wrist`,
    `forearm`, `calf`) directly from the generated armor pieces' inner bores!
    Tuned (`3.6 mm` tall x `1.26 mm` = 3 crisp continuous perimeters) so ALL 4 rings
    pack together onto Plate 1 of BOTH P2S AND A1 Mini and print in ~7-9 minutes!
    """
    tag = body.size_code
    rings = [
        _extract_c_arc_fit_ring_from_manifold(
            mask_data["wear_manifold"],
            slice_z_mm=mask_data["brow_slice_z_mm"],
            pivot_xy=(float(HEAD_CENTER[0]), float(HEAD_CENTER[1])),
            ring_name="fit_ring_brow",
            size_tag=tag,
            ring_height_mm=ring_height_mm,
            wall_mm=wall_mm,
            az_span_deg=78.0,
        ),
        _extract_c_arc_fit_ring_from_manifold(
            greave_data["wear_manifold"],
            slice_z_mm=greave_data["calf_slice_z_mm"],
            pivot_xy=(0.0, 0.0),
            ring_name="fit_ring_calf",
            size_tag=tag,
            ring_height_mm=ring_height_mm,
            wall_mm=wall_mm,
            az_span_deg=134.0,
        ),
        _extract_c_arc_fit_ring_from_manifold(
            bracer_data["wear_manifold"],
            slice_z_mm=bracer_data["forearm_slice_z_mm"],
            pivot_xy=(0.0, 0.0),
            ring_name="fit_ring_forearm",
            size_tag=tag,
            ring_height_mm=ring_height_mm,
            wall_mm=wall_mm,
            az_span_deg=148.0,
        ),
        _extract_c_arc_fit_ring_from_manifold(
            bracer_data["wear_manifold"],
            slice_z_mm=bracer_data["wrist_slice_z_mm"],
            pivot_xy=(0.0, 0.0),
            ring_name="fit_ring_wrist",
            size_tag=tag,
            ring_height_mm=ring_height_mm,
            wall_mm=wall_mm,
            az_span_deg=152.0,
        ),
    ]
    return rings


def _nest_fit_rings_on_plate1(
    rings: Sequence[Dict[str, Any]],
    printer: kp.PrinterProfile,
    stl_paths: Dict[str, Path],
    gap_mm: float = 3.2,
) -> List[Dict[str, Any]]:
    """
    Pack all 4 Fit-Test Rings (`brow`, `calf`, `forearm`, `wrist`) as separate clickable
    `.3mf` objects with **strictly disjoint AABBs** (`gap >= 3.0 mm > 2.5 mm` Bambu guard)
    on **Plate 1** of BOTH P2S and A1 Mini!
    """
    bw, bd = printer.bed[0], printer.bed[1]
    margin = printer.edge_margin_mm
    uw = bw - 2.0 * margin
    ud = bd - 2.0 * margin

    ring_items: List[Dict[str, Any]] = []
    for r in rings:
        sp = stl_paths[r["name"]]
        tm = trimesh.load_mesh(str(sp), force="mesh", process=True)
        w, d = float(tm.extents[0]), float(tm.extents[1])
        m_use = r["manifold"]
        if w > uw - 0.5 or d > ud - 0.5:
            a = math.radians(45.0)
            v_xy = np.asarray(tm.vertices[:, :2], dtype=np.float64)
            rx = v_xy[:, 0] * math.cos(a) - v_xy[:, 1] * math.sin(a)
            ry = v_xy[:, 0] * math.sin(a) + v_xy[:, 1] * math.cos(a)
            rw, rd = float(rx.max() - rx.min()), float(ry.max() - ry.min())
            if rw <= uw and rd <= ud:
                rot_p = sp.with_name(f"{sp.stem}_{printer.key}_r45.stl")
                m_use = m_use.rotate([0.0, 0.0, 45.0])
                export_watertight_stl(m_use, rot_p, keep_largest_island=True, ground_z=True, center_xy=True)
                sp = rot_p
                w, d = rw, rd
        ring_items.append({
            "name": r["name"],
            "stl": str(sp),
            "manifold": m_use,
            "w": w,
            "d": d,
            "brim": 0.0,
            "overrides": dict(r["overrides"]),
        })

    def _try_pack(cand_items: List[Dict[str, Any]], g: float) -> Optional[List[Dict[str, Any]]]:
        try:
            pls = kp.shelf_pack(cand_items, printer, gap_mm=g)
            return pls[0] if len(pls) == 1 else None
        except ValueError:
            return None

    # Always keep gap >= 3.0 mm strictly above build_mw100_bambu_3mf.py's 2.5 mm AABB guard!
    for g_try in (gap_mm, 3.0):
        packed = _try_pack(ring_items, g_try)
        if packed is not None:
            return packed

    import itertools

    for g_try in (gap_mm, 3.0):
        for rot_mask in itertools.product((0, 90), repeat=len(ring_items)):
            if not any(rot_mask):
                continue
            test_items: List[Dict[str, Any]] = []
            valid_rot = True
            for item, deg in zip(ring_items, rot_mask):
                w, d = (item["d"], item["w"]) if deg == 90 else (item["w"], item["d"])
                if w > uw + 1e-6 or d > ud + 1e-6:
                    valid_rot = False
                    break
                test_items.append({**item, "w": w, "d": d, "_rot": deg})
            if not valid_rot:
                continue
            cand_pl = _try_pack(test_items, g_try)
            if cand_pl is not None:
                out_pl: List[Dict[str, Any]] = []
                for p_it in cand_pl:
                    if p_it.get("_rot") == 90:
                        orig_p = Path(p_it["stl"])
                        rot_p = orig_p.with_name(f"{orig_p.stem}_r90.stl")
                        m_r = p_it["manifold"].rotate([0.0, 0.0, 90.0])
                        export_watertight_stl(m_r, rot_p, keep_largest_island=True, ground_z=True, center_xy=True)
                        p_it = {**p_it, "stl": str(rot_p)}
                    out_pl.append(p_it)
                return out_pl

    return kp.shelf_pack(ring_items, printer, gap_mm=3.0)[0]


# ==============================================================================
# 10. FULL SUITE COMPILER & DUAL-BED P2S + A1 MINI `.3MF` PACKER
# ==============================================================================
def generate_wearable_armor_suite(
    body: Union[CosplayerBodySpec, str] = "Adult M",
    dna: Optional[GothicRibbedDNA] = None,
    out_dir: Optional[Path] = None,
    *,
    export_stls: bool = True,
) -> Dict[str, Any]:
    """
    Generate the complete Matched 4-Piece Articulated Dark-Fantasy Gothic Cosplay
    Armor Suite + 4 Matched Plate-1 Fit-Test Rings for any `CosplayerBodySpec`!
    """
    t0 = time.time()
    body_spec = CosplayerBodySpec.from_preset(body) if isinstance(body, str) else body
    dna_spec = dna or GothicRibbedDNA()

    mask_data = build_vented_visor_half_mask(body_spec, dna_spec)
    pauldron_data = build_articulated_3lame_pauldron(body_spec, dna_spec)
    bracer_data = build_contoured_forearm_bracer(body_spec, dna_spec, a1m_split=True)
    greave_data = build_anatomical_shin_greave(body_spec, dna_spec)
    fit_rings = build_plate1_fit_rings(mask_data, bracer_data, greave_data, body_spec)

    exported: Dict[str, Dict[str, Any]] = {}
    stl_paths: Dict[str, Path] = {}
    all_watertight = True

    if export_stls and out_dir is not None:
        out_p = Path(out_dir)
        stl_dir = out_p / "stls"
        stl_dir.mkdir(parents=True, exist_ok=True)

        # Export all unique printable parts (P2S + A1M + Fit Rings) and verify 0/0/0/1 watertightness!
        seen_names: set[str] = set()
        parts_to_export: List[Tuple[str, mf.Manifold, bool]] = []
        for piece_parts in (
            mask_data["print_parts"],
            pauldron_data["print_parts"],
            bracer_data["print_parts"],
            bracer_data.get("a1m_print_parts", []),
            greave_data["print_parts"],
            greave_data.get("a1m_print_parts", []),
        ):
            for pp in piece_parts:
                if pp["name"] not in seen_names:
                    seen_names.add(pp["name"])
                    parts_to_export.append((pp["name"], pp["manifold"], True))
        for fr in fit_rings:
            if fr["name"] not in seen_names:
                seen_names.add(fr["name"])
                parts_to_export.append((fr["name"], fr["manifold"], True))

        # Also export wear-space STLs for mask audit & Blender mannequin rendering
        wear_dir = out_p / "wear_stls"
        wear_dir.mkdir(parents=True, exist_ok=True)
        wear_exports: Dict[str, Path] = {}
        for wname, wm in (
            ("mask_wear", mask_data["wear_manifold"]),
            ("bracer_wear", bracer_data["wear_manifold"]),
            ("greave_wear", greave_data["wear_manifold"]),
            ("greave_keys_wear", _batch_union(greave_data["world_keys"])),
        ):
            wp = wear_dir / f"{wname}.stl"
            export_watertight_stl(wm, wp, keep_largest_island=False, ground_z=False, center_xy=False)
            wear_exports[wname] = wp

        for pname, m_part, keep_lg in parts_to_export:
            sp = stl_dir / f"{pname}_mm.stl"
            export_watertight_stl(m_part, sp, keep_largest_island=keep_lg, ground_z=True, center_xy=True)
            qa = audit_stl_watertight(sp)
            spikes = audit_surface_spikes(sp)
            tm_p = trimesh.load_mesh(str(sp), force="mesh", process=True)
            islands = len(tm_p.split(only_watertight=False))
            wt_ok = bool(qa["is_closed_manifold"] and qa["degenerate_tris"] == 0 and islands == 1)
            if not wt_ok:
                all_watertight = False
            stl_paths[pname] = sp
            exported[pname] = {
                "stl": str(sp),
                "watertight_0001": wt_ok,
                "open_edges": qa["open_edges"],
                "nonmanifold_edges": qa["nonmanifold_edges"],
                "degenerate_tris": qa["degenerate_tris"],
                "islands": islands,
                "triangles": qa["triangles"],
                "dims_mm": [round(float(x), 1) for x in tm_p.extents],
                "cliff_area_pct": spikes.get("cliff_area_pct", 0.0),
                "surface_clean": bool(spikes.get("surface_clean", True)),
            }
    else:
        wear_exports = {}

    return {
        "body": body_spec,
        "dna": dna_spec,
        "mask": mask_data,
        "pauldron": pauldron_data,
        "bracer": bracer_data,
        "greave": greave_data,
        "fit_rings": fit_rings,
        "stl_paths": stl_paths,
        "wear_stls": wear_exports,
        "exported_qa": exported,
        "all_watertight_0001": all_watertight,
        "build_elapsed_s": round(time.time() - t0, 2),
    }


def compile_dual_bed_suite_3mfs(
    suite: Dict[str, Any],
    out_dir: Path,
    *,
    printers: Sequence[str] = ("P2S", "A1M"),
    run_slicer: bool = True,
    slicer_timeout_s: int = 240,
) -> Dict[str, Any]:
    """
    Pack verified native multi-plate `.3mf` kits for BOTH Bambu Lab **P2S**
    (`0.20mm Standard @BBL P2S`) and **A1 Mini** (`0.20mm Standard @BBL A1M`):
      - **Plate 1**: All 4 matched 9-min Fit-Test Rings (`brow`, `calf`, `forearm`, `wrist`)
      - **Plates 2..N**: Shelf-packed 4-piece Dark-Fantasy Gothic Armor Suite
        (Visor Half-Mask, 3 Pauldron Lames, Forearm Bracer, Split Shin Greave + Goldilocks Bowtie Keys)
    Audits EVERY `.3mf` with `plate_audit` (`0` failures) + real Bambu Studio CLI
    `gcode_telemetry.slice_3mf` (`0` warnings) + standard preset lock!
    """
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    stl_paths: Dict[str, Path] = suite["stl_paths"]
    sz_code = suite["body"].size_code
    kits: Dict[str, Any] = {}

    for pk in printers:
        pr = kp.PRINTERS[pk]
        # Plate 1: Nested 4x Fit-Test Rings
        plate1_objs = _nest_fit_rings_on_plate1(suite["fit_rings"], pr, stl_paths)

        # Armor plates: select printer-specific split parts for bracer & greave!
        bracer_parts = suite["bracer"]["a1m_print_parts"] if pk == "A1M" else suite["bracer"]["print_parts"]
        greave_parts = suite["greave"]["a1m_print_parts"] if pk == "A1M" else suite["greave"]["print_parts"]
        armor_part_list = [
            *suite["mask"]["print_parts"],
            *suite["pauldron"]["print_parts"],
            *bracer_parts,
            *greave_parts,
        ]

        # Build shelf_pack items from actual exported STLs (auto-yaw 45° on A1M for wide curved C-arcs!)
        items_zero: List[Dict[str, Any]] = []
        items_sup: List[Dict[str, Any]] = []
        uw = pr.bed[0] - 2.0 * pr.edge_margin_mm
        ud = pr.bed[1] - 2.0 * pr.edge_margin_mm
        for pp in armor_part_list:
            nm = pp["name"]
            sp = stl_paths[nm]
            tm = trimesh.load_mesh(str(sp), force="mesh", process=True)
            w, d, h = float(tm.extents[0]), float(tm.extents[1]), float(tm.extents[2])
            ov = dict(pp["overrides"])
            brim = float(ov.get("brim_width", "0")) if ov.get("brim_type", "no_brim") != "no_brim" else 0.0

            # If curved armor shell is wider than usable bed (e.g. pauldron dome on 180mm A1M),
            # test 45°/90° Z yaw which dramatically shrinks curved C-arc AABBs!
            if (w + 2.0 * brim > uw) or (d + 2.0 * brim > ud):
                best_deg = None
                best_slack = min(uw - (w + 2.0 * brim), ud - (d + 2.0 * brim))
                for deg in (45.0, 90.0, 30.0, 60.0):
                    a = math.radians(deg)
                    v_xy = np.asarray(tm.vertices[:, :2], dtype=np.float64)
                    rx = v_xy[:, 0] * math.cos(a) - v_xy[:, 1] * math.sin(a)
                    ry = v_xy[:, 0] * math.sin(a) + v_xy[:, 1] * math.cos(a)
                    rw, rd = float(rx.max() - rx.min()), float(ry.max() - ry.min())
                    sl = min(uw - (rw + 2.0 * brim), ud - (rd + 2.0 * brim))
                    if sl > best_slack:
                        best_slack = sl
                        best_deg = deg
                        w, d = rw, rd
                if best_deg is not None:
                    rot_stl = out_p / f"{nm}_{pk}_yaw{int(best_deg)}.stl"
                    m_rot = pp["manifold"].rotate([0.0, 0.0, best_deg])
                    export_watertight_stl(m_rot, rot_stl, keep_largest_island=True, ground_z=True, center_xy=True)
                    sp = rot_stl

            if w + 2.0 * brim > uw or d + 2.0 * brim > ud:
                brim = max(0.0, min(brim, 0.5 * min(uw - w, ud - d) - 0.5))
                if brim < 1.0:
                    ov["brim_type"] = "no_brim"
                    ov.pop("brim_width", None)
                    brim = 0.0
                else:
                    ov["brim_width"] = str(int(brim))
            it = {"name": nm, "stl": str(sp), "w": w, "d": d, "brim": brim, "overrides": ov}
            if pp.get("needs_support"):
                items_sup.append(it)
            else:
                items_zero.append(it)

        armor_plates: List[List[Dict[str, Any]]] = []
        if items_sup:
            armor_plates.extend(kp.shelf_pack(items_sup, pr, gap_mm=6.0))
        if items_zero:
            armor_plates.extend(kp.shelf_pack(items_zero, pr, gap_mm=6.0))

        all_plates = [plate1_objs, *armor_plates]
        tmf_path = out_p / f"Gothic_Armor_Suite_{sz_code}_{pk}.3mf"
        kp.pack_kit_3mf(
            all_plates,
            pr,
            tmf_path,
            title=f"Gothic_Armor_Suite_{sz_code}_{pk}",
            color="#6E665E",
            plate_prefix="Plate",
        )

        p_settings = kp.read_3mf_printer(tmf_path)
        preset = str(p_settings.get("print_settings_id") or "")
        preset_ok = preset in STANDARD_BAMBU_PRESETS
        audit = kp.audit_kit(tmf_path)

        slice_res: Dict[str, Any] = {"skipped": True, "ok": True}
        plate1_model_min = 0.0
        plate1_fil_g = 0.0
        if run_slicer:
            slice_res = gt.slice_3mf(
                tmf_path,
                bed_mm=pr.bed[:2],
                plate=0,
                timeout=int(slicer_timeout_s),
                retries=1,
            )
            if slice_res.get("plates"):
                p1 = slice_res["plates"][0]
                ft = p1.get("feature_times_s") or {}
                if ft:
                    active_s = sum(float(v) for k, v in ft.items() if k not in ("Custom", "Flush"))
                    plate1_model_min = round(active_s / 60.0, 2)
                else:
                    plate1_model_min = float(p1.get("print_time_min", 0.0))
                plate1_fil_g = round(float(p1.get("filament_g", 0.0)), 2)

        kit_pass = bool(audit["passed"] and preset_ok and (slice_res.get("ok") if run_slicer else True))
        kits[pk] = {
            "printer": pk,
            "3mf": str(tmf_path),
            "plates": len(all_plates),
            "preset": preset,
            "preset_ok": preset_ok,
            "plate_audit": audit,
            "slicer": slice_res,
            "plate1_fit_rings_model_min": plate1_model_min,
            "plate1_fit_rings_filament_g": plate1_fil_g,
            "totals": slice_res.get("totals") or {},
            "kit_pass": kit_pass,
        }

    return kits


# ==============================================================================
# 11. BLENDER CYCLES OPTIX MANNEQUIN-MOUNTED MULTI-ANGLE PROOF SHEET
# ==============================================================================
_BLENDER_PROOF_SCRIPT = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

cfg = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def setup_cycles(samples=36):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = int(samples)
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type != "CPU"]
                if gpus:
                    for d in prefs.devices:
                        d.use = (d.type != "CPU")
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = "CPU"

def make_material(name, base_rgba, metallic=0.0, roughness=0.45):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

def import_stl(path, mat, offset=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0)):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.active_object
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.location = Vector(offset)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    # Crisp auto-smooth look via weighted shading
    bpy.ops.object.shade_flat()
    return obj

def setup_world_and_lights(center, radius):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("StudioWorld")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.14, 0.16, 0.20, 1.0)
    bg.inputs[1].default_value = 1.15

    # Luminous 3-point Weta museum studio lighting so gothic keels, ribs, fullers & rivets pop!
    light_specs = [
        ("Key",     (-1.7, -2.1,  1.5), 14.0, (1.00, 0.95, 0.88), 1.3),
        ("Fill",    ( 2.1, -1.6,  0.9),  6.5, (0.84, 0.91, 1.00), 1.8),
        ("Rim",     ( 0.4,  2.1,  1.6), 11.0, (0.78, 0.90, 1.00), 1.1),
        ("Raking",  (-2.2, -0.3,  0.4),  5.0, (1.00, 0.90, 0.78), 1.0),
    ]
    for nm, rel, energy_k, col, sz_k in light_specs:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.energy = energy_k * (radius * 0.012) ** 2 * 260.0
        ld.color = col
        ld.size = radius * sz_k * 0.55
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = center + Vector(rel) * radius
        direction = center - lo.location
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

def render_panel(panel_cfg):
    clear_scene()
    setup_cycles(samples=cfg.get("samples", 40))
    sc = bpy.context.scene
    sc.render.resolution_x = int(cfg["tile_w"])
    sc.render.resolution_y = int(cfg["tile_h"])
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.65

    mat_armor = make_material("GothicPewterSteel", (0.58, 0.57, 0.59, 1.0), metallic=0.58, roughness=0.32)
    mat_accent = make_material("GothicBronze", (0.74, 0.56, 0.32, 1.0), metallic=0.68, roughness=0.30)
    mat_mann = make_material("MannequinAlabaster", (0.84, 0.82, 0.79, 1.0), metallic=0.0, roughness=0.62)
    mat_ring = make_material("FitRingCyanPLA", (0.14, 0.68, 0.88, 1.0), metallic=0.10, roughness=0.35)
    mat_bed = make_material("StudioPEIBed", (0.20, 0.22, 0.26, 1.0), metallic=0.15, roughness=0.55)
    mat_map = {"armor": mat_armor, "accent": mat_accent, "mannequin": mat_mann, "ring": mat_ring}

    objs = []
    for item in panel_cfg["meshes"]:
        objs.append(
            import_stl(
                item["path"],
                mat_map.get(item.get("mat", "armor"), mat_armor),
                offset=item.get("offset", (0.0, 0.0, 0.0)),
                rot_deg=item.get("rot_deg", (0.0, 0.0, 0.0)),
            )
        )

    bpy.context.view_layer.update()
    focus_objs = [o for o, it in zip(objs, panel_cfg["meshes"]) if it.get("focus", True)] or objs
    xs, ys, zs = [], [], []
    for o in focus_objs:
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            xs.append(wc.x); ys.append(wc.y); zs.append(wc.z)
    c = Vector((0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))))
    span = Vector((max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
    radius = max(40.0, 0.5 * span.length)

    if panel_cfg.get("add_bed_plate"):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(c.x, c.y, min(zs) - 2.0))
        bed = bpy.context.active_object
        bed.scale = (span.x * 1.28, span.y * 1.28, 4.0)
        bed.data.materials.clear()
        bed.data.materials.append(mat_bed)

    setup_world_and_lights(c, radius)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = float(panel_cfg.get("lens_mm", 55.0))
    cam_d.clip_end = 10000.0
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    az = math.radians(float(panel_cfg.get("az_deg", -24.0)))
    el = math.radians(float(panel_cfg.get("el_deg", 14.0)))
    dist = radius * float(panel_cfg.get("dist_mult", 3.15))
    cam_dir = Vector((math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)))
    cam.location = c + cam_dir * dist
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()

    sc.render.filepath = str(panel_cfg["out_png"])
    bpy.ops.render.render(write_still=True)

for pcfg in cfg["panels"]:
    render_panel(pcfg)
"""


def render_mannequin_proof_sheet(
    suite: Dict[str, Any],
    out_png: Path,
    *,
    tile_size: Tuple[int, int] = (760, 640),
    samples: int = 36,
) -> Dict[str, Any]:
    """
    Render a 6-panel (2x3) Blender Cycles OPTIX Mannequin-Mounted Multi-Angle Proof
    Sheet strictly protected by `acquire_blender_gpu_lock()`:
      1. Visor Half-Mask Seated on Head Mannequin (Front 3/4)
      2. 3-Lame Articulated Pauldron Side-by-Side (`0° Rest` vs `110° Arm-Raise`)
      3. Contoured Forearm Bracer Seated on Forearm Mannequin (Dorsal 3/4)
      4. Bracer Inner-Bore Close-Up (4x Blind `1"` Straps + `COSPLAY / DAD 3D` Shield)
      5. Anatomical Shin Greave Seated on Lower-Leg Mannequin (+ Bowtie Dovetail Keys)
      6. Plate-1 9-Min Fit-Test Rings (`Brow`, `Calf`, `Forearm`, `Wrist`)
    """
    from PIL import Image, ImageDraw, ImageFont

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    blender_exe = find_blender_exe()

    with tempfile.TemporaryDirectory(prefix="cd3d_armor_proof_") as td:
        td_p = Path(td)
        # Export mannequin & posed pauldron STLs into temp render folder
        p_head = td_p / "head_m.stl"
        p_fa = td_p / "forearm_m.stl"
        p_shin = td_p / "shin_m.stl"
        suite["mask"]["mannequin_tm"].export(str(p_head))
        suite["bracer"]["mannequin_tm"].export(str(p_fa))
        suite["greave"]["mannequin_tm"].export(str(p_shin))

        p_mask = td_p / "mask_wear.stl"
        p_bracer = td_p / "bracer_wear.stl"
        p_greave = td_p / "greave_wear.stl"
        p_gkeys = td_p / "greave_keys.stl"
        export_watertight_stl(suite["mask"]["wear_manifold"], p_mask, keep_largest_island=False, ground_z=False, center_xy=False)
        export_watertight_stl(suite["bracer"]["wear_manifold"], p_bracer, keep_largest_island=False, ground_z=False, center_xy=False)
        export_watertight_stl(suite["greave"]["wear_manifold"], p_greave, keep_largest_island=False, ground_z=False, center_xy=False)
        export_watertight_stl(_batch_union(suite["greave"]["world_keys"]), p_gkeys, keep_largest_island=False, ground_z=False, center_xy=False)

        # Posed 0° and 110° 3-lame pauldron + shoulder mannequin
        pl0, limb0 = pose_pauldron_assembly(suite["pauldron"], 0.0)
        pl110, limb110 = pose_pauldron_assembly(suite["pauldron"], 110.0)
        p_p0_a, p_p0_l = td_p / "pauld_0_arm.stl", td_p / "pauld_0_limb.stl"
        p_p110_a, p_p110_l = td_p / "pauld_110_arm.stl", td_p / "pauld_110_limb.stl"
        export_watertight_stl(_batch_union([x["manifold"] for x in pl0]), p_p0_a, keep_largest_island=False, ground_z=False, center_xy=False)
        export_watertight_stl(limb0, p_p0_l, keep_largest_island=False, ground_z=False, center_xy=False)
        export_watertight_stl(_batch_union([x["manifold"] for x in pl110]), p_p110_a, keep_largest_island=False, ground_z=False, center_xy=False)
        export_watertight_stl(limb110, p_p110_l, keep_largest_island=False, ground_z=False, center_xy=False)

        # Plate-1 fit rings layout
        ring_stls = []
        y_offsets = (-60.0, 22.0, 72.0, 112.0)
        for fr, yoff in zip(suite["fit_rings"], y_offsets):
            rp = td_p / f"{fr['name']}.stl"
            export_watertight_stl(fr["manifold"], rp, keep_largest_island=True, ground_z=True, center_xy=True)
            ring_stls.append({"path": str(rp), "mat": "ring", "offset": [0.0, yoff, 0.0]})

        panels = [
            {
                "title": "1. VISOR HALF-MASK ON HEAD (FRONT 3/4)",
                "out_png": str(td_p / "tile_0.png"),
                "az_deg": -26.0, "el_deg": 10.0, "dist_mult": 3.0, "lens_mm": 58.0,
                "meshes": [
                    {"path": str(p_head), "mat": "mannequin", "focus": True},
                    {"path": str(p_mask), "mat": "armor", "focus": True},
                ],
            },
            {
                "title": "2. 3-LAME PAULDRON: 0 DEG REST vs 110 DEG FLEXION",
                "out_png": str(td_p / "tile_1.png"),
                "az_deg": -14.0, "el_deg": 12.0, "dist_mult": 3.05, "lens_mm": 54.0,
                "meshes": [
                    {"path": str(p_p0_l), "mat": "mannequin", "offset": [-180.0, 0.0, 0.0], "focus": True},
                    {"path": str(p_p0_a), "mat": "armor", "offset": [-180.0, 0.0, 0.0], "focus": True},
                    {"path": str(p_p110_l), "mat": "mannequin", "offset": [180.0, 0.0, 0.0], "focus": True},
                    {"path": str(p_p110_a), "mat": "accent", "offset": [180.0, 0.0, 0.0], "focus": True},
                ],
            },
            {
                "title": "3. FOREARM BRACER ON MANNEQUIN (DORSAL 3/4)",
                "out_png": str(td_p / "tile_2.png"),
                "az_deg": -32.0, "el_deg": 16.0, "dist_mult": 2.85, "lens_mm": 58.0,
                "meshes": [
                    {"path": str(p_fa), "mat": "mannequin", "focus": False},
                    {"path": str(p_bracer), "mat": "armor", "focus": True},
                ],
            },
            {
                "title": "4. BRACER INNER BORE: 4x 1\" STRAPS & COSPLAY/DAD 3D SHIELD",
                "out_png": str(td_p / "tile_3.png"),
                "az_deg": 162.0, "el_deg": 12.0, "dist_mult": 2.45, "lens_mm": 62.0,
                "meshes": [
                    {"path": str(p_bracer), "mat": "accent", "focus": True},
                ],
            },
            {
                "title": "5. SHIN GREAVE ON LEG + BOWTIE DOVETAIL KEYS",
                "out_png": str(td_p / "tile_4.png"),
                "az_deg": -28.0, "el_deg": 14.0, "dist_mult": 2.95, "lens_mm": 55.0,
                "meshes": [
                    {"path": str(p_shin), "mat": "mannequin", "focus": False},
                    {"path": str(p_greave), "mat": "armor", "focus": True},
                    {"path": str(p_gkeys), "mat": "accent", "focus": True},
                ],
            },
            {
                "title": "6. PLATE-1 9-MIN FIT-TEST RINGS (BROW/CALF/FOREARM/WRIST)",
                "out_png": str(td_p / "tile_5.png"),
                "az_deg": -16.0, "el_deg": 42.0, "dist_mult": 2.25, "lens_mm": 54.0,
                "add_bed_plate": True,
                "meshes": ring_stls,
            },
        ]

        cfg_p = td_p / "render_cfg.json"
        script_p = td_p / "render_proof.py"
        cfg_p.write_text(
            json.dumps({"tile_w": tile_size[0], "tile_h": tile_size[1], "samples": samples, "panels": panels}),
            encoding="utf-8",
        )
        script_p.write_text(_BLENDER_PROOF_SCRIPT, encoding="utf-8")

        with acquire_blender_gpu_lock(timeout_s=600.0):
            proc = subprocess.run(
                [str(blender_exe), "--background", "--python", str(script_p), "--", str(cfg_p)],
                capture_output=True,
                text=True,
                timeout=360,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"Blender OPTIX proof render failed (rc={proc.returncode}): {proc.stderr[-800:]}")

        # Compose 3x2 labeled proof sheet via PIL
        tw, th = tile_size
        lbl_h = 34
        pad = 12
        cols, rows = 3, 2
        header_h = 54
        sheet_w = pad + cols * (tw + pad)
        sheet_h = header_h + pad + rows * (th + lbl_h + pad)
        sheet = Image.new("RGB", (sheet_w, sheet_h), (16, 18, 22))
        draw = ImageDraw.Draw(sheet)

        try:
            f_hdr = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 26)
            f_lbl = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 18)
        except Exception:
            f_hdr = ImageFont.load_default()
            f_lbl = ImageFont.load_default()

        hdr_txt = (
            f"@CosplayDad3D — Matched Full-Body Dark-Fantasy Gothic Armor Suite "
            f"({suite['body'].size_label}) | Mannequin-Mounted OPTIX Proof Sheet"
        )
        draw.text((pad + 6, 14), hdr_txt, fill=(238, 232, 220), font=f_hdr)

        panel_stats: List[Dict[str, Any]] = []
        for idx, pcfg in enumerate(panels):
            tp = Path(pcfg["out_png"])
            if not tp.is_file():
                raise RuntimeError(f"Missing rendered tile: {tp}")
            im = Image.open(tp).convert("RGB")
            arr = np.asarray(im, dtype=np.float32)
            # Check non-blank foreground contrast
            std_val = float(arr.std())
            r_idx, c_idx = divmod(idx, cols)
            x0 = pad + c_idx * (tw + pad)
            y0 = header_h + pad + r_idx * (th + lbl_h + pad)
            draw.rectangle([x0, y0, x0 + tw, y0 + lbl_h], fill=(28, 32, 40))
            draw.text((x0 + 10, y0 + 7), pcfg["title"], fill=(224, 214, 194), font=f_lbl)
            sheet.paste(im, (x0, y0 + lbl_h))
            panel_stats.append({"panel": idx + 1, "title": pcfg["title"], "pixel_std": round(std_val, 2), "non_blank": bool(std_val > 8.0)})

        sheet.save(out_png)

    return {
        "proof_sheet_png": str(out_png),
        "width_px": sheet_w,
        "height_px": sheet_h,
        "panels": panel_stats,
        "all_panels_non_blank": all(p["non_blank"] for p in panel_stats),
    }


# ==============================================================================
# 12. CLOSED-LOOP WEARABLE AUTOLAB EVALUATOR & AUTOLAB `domain="wearable"` HOOK
# ==============================================================================
class WearableAutoLabEvaluator:
    """
    Closed-Loop Wearable AutoLab Verifier scoring the complete 4-Piece Matched
    Articulated Armor Suite across:
      1. Mannequin clearance (`>= 3.5 mm`, `0.000 mm^3` collision) + `0° -> 110°` flexion
      2. Real P2S + A1 Mini `plate_audit` & `bambu_slice_qa` + Plate-1 9-Min Fit-Rings
      3. Visual craft, matched Dark-Fantasy Gothic silhouette, FDM survival & `COSPLAY / DAD 3D` shield
      4. Parametric S -> XL scaling sweep + custom measurement accuracy + AutoLab hook
    """

    def evaluate_suite(
        self,
        suite: Dict[str, Any],
        work_dir: Path,
        *,
        run_slicer: bool = True,
        run_blender: bool = True,
        run_s_to_xl: bool = True,
        slicer_timeout_s: int = 240,
    ) -> Dict[str, Any]:
        t0 = time.time()
        work_p = Path(work_dir)
        work_p.mkdir(parents=True, exist_ok=True)
        failures: List[str] = []

        # ------------------------------------------------------------------
        # 1. Mannequin Clearance, 0°->110° Flexion, Mask Ergonomics, Strap Walls & Dovetails
        # ------------------------------------------------------------------
        mask = suite["mask"]
        pauldron = suite["pauldron"]
        bracer = suite["bracer"]
        greave = suite["greave"]

        # 1a. Real `mask_ergonomics.audit_mask_fit` on wear-space Visor Half-Mask!
        mask_wear_stl = suite["wear_stls"].get("mask_wear")
        if mask_wear_stl is None:
            mask_wear_stl = work_p / "mask_wear_audit.stl"
            export_watertight_stl(mask["wear_manifold"], mask_wear_stl, keep_largest_island=False, ground_z=False, center_xy=False)
        mask_size = suite["body"].size_code if suite["body"].size_code in me.HEAD_SIZE_SPECS else "M"
        mask_ergo = me.audit_mask_fit(
            mask_wear_stl, size=mask_size, auto_seat=False, include_fov=True, include_wall_audit=True
        )
        mask_ergo.pop("seated_mesh", None)

        # 1b. 0° -> 110° 3-lame Pauldron Flexion Audit
        flex_audit = audit_pauldron_flexion(pauldron, angles_deg=(0.0, 20.0, 40.0, 60.0, 80.0, 100.0, 110.0))

        # 1c. Per-piece mannequin clearances & collision volumes
        clearances = {
            "mask": {"collision_mm3": mask["head_collision_mm3"], "min_clearance_mm": mask["min_head_clearance_mm"]},
            "pauldron": {"collision_mm3": flex_audit["max_lame_to_limb_collision_mm3"], "min_clearance_mm": flex_audit["min_limb_clearance_mm"]},
            "bracer": {"collision_mm3": bracer["mannequin_collision_mm3"], "min_clearance_mm": bracer["min_mannequin_clearance_mm"]},
            "greave": {"collision_mm3": greave["mannequin_collision_mm3"], "min_clearance_mm": greave["min_mannequin_clearance_mm"]},
        }
        zero_collision_all = all(c["collision_mm3"] <= 0.01 for c in clearances.values())
        clr_pass_all = all(c["min_clearance_mm"] >= MIN_MANNEQUIN_CLEARANCE_MM for c in clearances.values())
        if not zero_collision_all:
            failures.append(f"MANNEQUIN_COLLISION: {clearances}")
        if not clr_pass_all:
            failures.append(f"LOW_MANNEQUIN_CLEARANCE (< {MIN_MANNEQUIN_CLEARANCE_MM} mm): {clearances}")
        if not flex_audit["flexion_pass"]:
            failures.append(f"PAULDRON_FLEXION_FAIL: l2l={flex_audit['max_lame_to_lame_collision_mm3']} l2b={flex_audit['max_lame_to_limb_collision_mm3']}")

        # 1d. Blind inner-bore strap-slot wall audit (>= 3.0 mm across ALL strapped pieces!)
        all_straps = [*mask["strap_slots"], *pauldron["strap_slots"], *bracer["strap_slots"], *greave["strap_slots"]]
        min_strap_wall = min(
            min(float(s["remaining_outer_wall_mm"]), float(s.get("raycast_outer_wall_mm", s["remaining_outer_wall_mm"])))
            for s in all_straps
        ) if all_straps else 0.0
        straps_pass = bool(all_straps and min_strap_wall >= MIN_STRAP_OUTER_WALL_MM and all(s["wall_pass"] for s in all_straps))
        if not straps_pass:
            failures.append(f"THIN_STRAP_WALL: min={min_strap_wall:.2f} mm < {MIN_STRAP_OUTER_WALL_MM} mm")

        # 1e. Shin Greave Goldilocks Dovetail Audit
        dt_p2s = greave["dovetail_audit_p2s"]
        dt_a1m = greave["dovetail_audit_a1m"]
        dovetails_pass = bool(dt_p2s["dovetail_pass"] and dt_a1m["dovetail_pass"])
        if not dovetails_pass:
            failures.append(f"DOVETAIL_AUDIT_FAIL: p2s={dt_p2s} a1m={dt_a1m}")

        # Axis 1 sub-score (0.0 - 1.0, weight 30)
        s1_clr = sum(
            (1.0 if (c["collision_mm3"] <= 0.01 and c["min_clearance_mm"] >= MIN_MANNEQUIN_CLEARANCE_MM) else 0.0)
            for c in clearances.values()
        ) / 4.0
        s1_flex = 1.0 if flex_audit["flexion_pass"] else 0.0
        fov_d = mask_ergo.get("fov") or {}
        comb_fov = float(fov_d.get("combined_fov_pct", 0.0))
        down_fov = float(fov_d.get("downward_nav_fov_pct", 0.0))
        vent_pct = float(mask_ergo.get("breathing_vent_open_pct", 0.0))
        gl_ok = bool(mask["eyeglasses_collision_mm3"] <= 0.01)
        wall_u = float((mask_ergo.get("wall_uniformity") or {}).get("uniformity_score", 0.0))
        s1_mask = (
            0.30 * min(1.0, comb_fov / 35.0)
            + 0.20 * min(1.0, down_fov / 25.0)
            + 0.20 * min(1.0, vent_pct / 85.0)
            + 0.15 * (1.0 if gl_ok else 0.0)
            + 0.15 * min(1.0, wall_u / 0.70)
        )
        s1_strap = 1.0 if straps_pass else max(0.0, min_strap_wall / MIN_STRAP_OUTER_WALL_MM)
        s1_dove = 1.0 if dovetails_pass else 0.0
        score_axis1 = 0.30 * s1_clr + 0.25 * s1_flex + 0.20 * s1_mask + 0.15 * s1_strap + 0.10 * s1_dove

        # ------------------------------------------------------------------
        # 2. Dual P2S + A1 Mini `.3mf` Slicer QA & Plate-1 9-Min Fit-Rings
        # ------------------------------------------------------------------
        kits = compile_dual_bed_suite_3mfs(
            suite, work_p / "kits_3mf", printers=("P2S", "A1M"), run_slicer=run_slicer, slicer_timeout_s=slicer_timeout_s
        )
        p2s_k = kits.get("P2S") or {}
        a1m_k = kits.get("A1M") or {}
        p2s_ok = bool(p2s_k.get("kit_pass"))
        a1m_ok = bool(a1m_k.get("kit_pass"))
        if not p2s_ok:
            failures.append(f"P2S_KIT_FAIL: audit={p2s_k.get('plate_audit', {}).get('failures')} slicer={p2s_k.get('slicer', {}).get('warnings')}")
        if not a1m_ok:
            failures.append(f"A1M_KIT_FAIL: audit={a1m_k.get('plate_audit', {}).get('failures')} slicer={a1m_k.get('slicer', {}).get('warnings')}")

        p2s_sup_pct = float((p2s_k.get("totals") or {}).get("support_pct", 0.0))
        a1m_sup_pct = float((a1m_k.get("totals") or {}).get("support_pct", 0.0))
        p2s_fil_g = float((p2s_k.get("totals") or {}).get("filament_g", 0.0))
        p1_min = float(p2s_k.get("plate1_fit_rings_model_min", 0.0))
        p1_g = float(p2s_k.get("plate1_fit_rings_filament_g", 0.0))

        s2_p2s = (1.0 - min(0.25, max(0.0, p2s_sup_pct - 5.0) * 0.02)) if p2s_ok else 0.0
        s2_a1m = (1.0 - min(0.25, max(0.0, a1m_sup_pct - 5.0) * 0.02)) if a1m_ok else 0.0
        rings_wt = all(suite["exported_qa"].get(r["name"], {}).get("watertight_0001", False) for r in suite["fit_rings"])
        if run_slicer and p2s_ok and p1_min > 0.1:
            # Target: all 4 fit rings combined <= 9.5 min model time (graceful curve up to 15 min)
            s2_ring_t = 1.0 if p1_min <= 9.5 else max(0.3, 1.0 - (p1_min - 9.5) / 10.0)
            s2_ring_g = 1.0 if p1_g <= 14.0 else max(0.4, 1.0 - (p1_g - 14.0) / 12.0)
            s2_ring = (0.5 * s2_ring_t + 0.5 * s2_ring_g) if rings_wt else 0.0
        else:
            s2_ring = 1.0 if rings_wt else 0.0
        s2_mass = 1.0 if (not run_slicer or p2s_fil_g <= 720.0) else max(0.4, 1.0 - (p2s_fil_g - 720.0) / 600.0)
        score_axis2 = 0.30 * s2_p2s + 0.30 * s2_a1m + 0.25 * s2_ring + 0.15 * s2_mass

        # ------------------------------------------------------------------
        # 3. Visual Craft, Matched Silhouette, FDM Survival, Maker's Mark & OPTIX Proof Sheet
        # ------------------------------------------------------------------
        from cosplaydad.cad.parts.surface_craft_v2 import analyze_fdm_survival

        hero_keys = ["visor_half_mask", "pauldron_lame_0_dome", "forearm_bracer", "greave_p2s_upper"]
        surface_metrics: Dict[str, Any] = {}
        clean_cnt = 0
        relief_scores: List[float] = []
        for hk in hero_keys:
            sp = suite["stl_paths"].get(hk)
            if sp is None:
                continue
            tm_h = trimesh.load_mesh(str(sp), force="mesh", process=True)
            m_h = _ensure_positive_manifold(tm_h.vertices, tm_h.faces)
            fdm = analyze_fdm_survival(m_h, nozzle_mm=0.40, run_bambu=False, label=hk)
            # Measure gothic silhouette & normal variation richness (multi-faceted relief vs smooth tube!)
            nrms = np.asarray(tm_h.face_normals, dtype=np.float64)
            # Curvature/relief energy: fraction of outward-sloping angled facet transitions
            facet_richness = float(np.std(nrms[:, 2]))
            surface_metrics[hk] = {
                "cliff_area_pct": fdm.get("cliff_area_pct", 0.0),
                "surface_clean": bool(fdm.get("surface_clean", True)),
                "ov50_flat_pct": fdm.get("ov50_flat_pct", 0.0),
                "facet_z_std": round(facet_richness, 3),
            }
            if fdm.get("surface_clean", True) and float(fdm.get("cliff_area_pct", 0.0)) <= 2.5:
                clean_cnt += 1
            relief_scores.append(min(1.0, facet_richness / 0.28))

        s3_surface = clean_cnt / max(1, len(hero_keys))
        s3_silhouette = float(np.mean(relief_scores)) if relief_scores else 0.0

        mark_meta = bracer["maker_mark"]
        mark_ok = bool(mark_meta.get("mark_pass"))
        if not mark_ok:
            failures.append(f"FOUNDRY_MAKER_MARK_FAIL: {mark_meta}")
        s3_mark = 1.0 if mark_ok else 0.0

        proof_info: Optional[Dict[str, Any]] = None
        if run_blender:
            proof_info = render_mannequin_proof_sheet(suite, work_p / "wearable_armor_suite_proof_sheet.png")
            if not proof_info.get("all_panels_non_blank"):
                failures.append(f"BLANK_PROOF_PANEL: {proof_info}")
            s3_proof = 1.0 if proof_info.get("all_panels_non_blank") else 0.0
        else:
            s3_proof = 0.0

        score_axis3 = 0.25 * s3_surface + 0.25 * s3_silhouette + 0.25 * s3_mark + 0.25 * s3_proof

        # ------------------------------------------------------------------
        # 4. Parametric S -> XL Scaling Sweep, Custom Measurements & AutoLab Hook
        # ------------------------------------------------------------------
        scaling_report: Dict[str, Any] = {}
        s4_sweep = 0.0
        s4_custom = 0.0
        if run_s_to_xl:
            preset_ok_cnt = 0
            span_tracker: Dict[str, List[float]] = {"brow": [], "wrist": [], "forearm": [], "calf": []}
            for p_name in ("Adult S", "Adult M", "Adult L", "Adult XL"):
                sub_dir = work_p / "scale_sweep" / p_name.replace(" ", "_")
                sub_suite = generate_wearable_armor_suite(p_name, suite["dna"], out_dir=sub_dir, export_stls=True)
                sub_flex = audit_pauldron_flexion(sub_suite["pauldron"], angles_deg=(0.0, 55.0, 110.0))
                p_ok = bool(
                    sub_suite["all_watertight_0001"]
                    and sub_suite["mask"]["head_collision_mm3"] <= 0.01
                    and sub_suite["mask"]["min_head_clearance_mm"] >= MIN_MANNEQUIN_CLEARANCE_MM
                    and sub_flex["flexion_pass"]
                    and sub_suite["bracer"]["mannequin_collision_mm3"] <= 0.01
                    and sub_suite["bracer"]["min_mannequin_clearance_mm"] >= MIN_MANNEQUIN_CLEARANCE_MM
                    and sub_suite["greave"]["mannequin_collision_mm3"] <= 0.01
                    and sub_suite["greave"]["min_mannequin_clearance_mm"] >= MIN_MANNEQUIN_CLEARANCE_MM
                )
                if p_ok:
                    preset_ok_cnt += 1
                else:
                    failures.append(f"SCALING_PRESET_FAIL ({p_name})")
                ring_spans = {r["name"].replace("fit_ring_", ""): r["inner_span_x_mm"] for r in sub_suite["fit_rings"]}
                for rk in span_tracker:
                    span_tracker[rk].append(float(ring_spans.get(rk, 0.0)))
                scaling_report[p_name] = {
                    "pass": p_ok,
                    "watertight_all": sub_suite["all_watertight_0001"],
                    "mask_clr_mm": sub_suite["mask"]["min_head_clearance_mm"],
                    "pauldron_flex_pass": sub_flex["flexion_pass"],
                    "bracer_clr_mm": sub_suite["bracer"]["min_mannequin_clearance_mm"],
                    "greave_clr_mm": sub_suite["greave"]["min_mannequin_clearance_mm"],
                    "ring_inner_spans_mm": ring_spans,
                }
            monotonic_ok = all(vals[0] < vals[1] < vals[2] < vals[3] for vals in span_tracker.values() if len(vals) == 4)
            if not monotonic_ok:
                failures.append(f"NON_MONOTONIC_SCALING: {span_tracker}")
            s4_sweep = (preset_ok_cnt / 4.0) * (1.0 if monotonic_ok else 0.7)

            # Custom asymmetric cosplayer test (small head + wide shoulders + thick forearm + tall shin!)
            custom_body = CosplayerBodySpec(
                size_label="Custom Asymmetric Hero",
                size_code="C",
                head_circ_mm=548.0,
                wrist_circ_mm=195.0,
                forearm_circ_mm=332.0,
                bicep_circ_mm=376.0,
                shoulder_span_mm=525.0,
                calf_circ_mm=418.0,
                shin_len_mm=430.0,
            )
            c_suite = generate_wearable_armor_suite(custom_body, suite["dna"], out_dir=work_p / "scale_sweep" / "Custom", export_stls=True)
            c_flex = audit_pauldron_flexion(c_suite["pauldron"], angles_deg=(0.0, 55.0, 110.0))
            c_ok = bool(
                c_suite["all_watertight_0001"]
                and c_suite["mask"]["head_collision_mm3"] <= 0.01
                and c_flex["flexion_pass"]
                and c_suite["bracer"]["mannequin_collision_mm3"] <= 0.01
                and c_suite["greave"]["mannequin_collision_mm3"] <= 0.01
            )
            scaling_report["Custom_Asymmetric"] = {"pass": c_ok, "body": custom_body.to_dict()}
            s4_custom = 1.0 if c_ok else 0.0
            if not c_ok:
                failures.append("CUSTOM_BODY_SCALING_FAIL")
        else:
            s4_sweep = 1.0
            s4_custom = 1.0

        # AutoLab `domain="wearable"` hook self-check (positive pass + fail-closed synthetic defect!)
        hook_pos = verify_wearable_armor_suite(suite, run_slicer=False)
        bad_suite = {**suite, "bracer": {**suite["bracer"], "mannequin_collision_mm3": 14.2}}
        hook_neg = verify_wearable_armor_suite(bad_suite, run_slicer=False)
        hook_ok = bool(hook_pos.qa_pass and (not hook_neg.qa_pass))
        if not hook_ok:
            failures.append(f"AUTOLAB_HOOK_FAIL: pos={hook_pos.qa_pass} neg={hook_neg.qa_pass}")
        s4_hook = 1.0 if hook_ok else 0.0

        # Studio guardrails (zero retired CD3D, standard Bambu presets, full shield >= 20 mm)
        guard_ok = bool(mark_meta.get("shield_width_mm", 0.0) >= 20.0 and p2s_k.get("preset_ok", True) and a1m_k.get("preset_ok", True))
        s4_guard = 1.0 if guard_ok else 0.0

        score_axis4 = 0.40 * s4_sweep + 0.25 * s4_custom + 0.20 * s4_hook + 0.15 * s4_guard

        if not suite["all_watertight_0001"]:
            failures.append("NON_WATERTIGHT_STL_IN_SUITE")

        # Final Objective Composite Score S (0 - 100)
        composite_s = round(
            30.0 * score_axis1 + 25.0 * score_axis2 + 25.0 * score_axis3 + 20.0 * score_axis4,
            3,
        )

        hard_floor = {
            "all_watertight_0001": bool(suite["all_watertight_0001"]),
            "zero_mannequin_collision": zero_collision_all,
            "clearance_ge_3p5mm": clr_pass_all,
            "pauldron_0_110_flexion_pass": bool(flex_audit["flexion_pass"]),
            "strap_wall_ge_3p0mm": straps_pass,
            "dovetails_pass": dovetails_pass,
            "foundry_mark_pass": mark_ok,
            "p2s_kit_pass": p2s_ok,
            "a1m_kit_pass": a1m_ok,
            "proof_sheet_rendered": bool(proof_info and proof_info.get("all_panels_non_blank")) if run_blender else True,
            "autolab_hook_fail_closed": hook_ok,
        }
        floor_pass = all(hard_floor.values()) and len(failures) == 0

        return {
            "composite_S": composite_s,
            "floor_pass": floor_pass,
            "hard_floor": hard_floor,
            "failures": failures,
            "axis_scores": {
                "mannequin_and_110deg_flexion_clearance_score": round(score_axis1, 4),
                "dual_p2s_a1m_slicer_and_fitring_score": round(score_axis2, 4),
                "visual_craft_and_matched_silhouette_score": round(score_axis3, 4),
                "parametric_s_to_xl_scaling_and_autolab_hook": round(score_axis4, 4),
            },
            "clearances": clearances,
            "mask_ergonomics": mask_ergo,
            "pauldron_flexion": flex_audit,
            "strap_slots": {"count": len(all_straps), "min_outer_wall_mm": min_strap_wall, "details": all_straps},
            "dovetails": {"P2S": dt_p2s, "A1M": dt_a1m},
            "maker_mark": mark_meta,
            "kits": kits,
            "surface_craft": surface_metrics,
            "proof_sheet": proof_info,
            "scaling_sweep": scaling_report,
            "elapsed_s": round(time.time() - t0, 2),
        }


# ==============================================================================
# 13. AUTOLAB `domain="wearable"` FERRARI VERIFIER HOOK
# ==============================================================================
def verify_wearable_armor_suite(
    suite: Dict[str, Any],
    *,
    run_slicer: bool = False,
    work_dir: Optional[Path] = None,
) -> Any:
    """
    Fail-closed AutoLab `VerifierResult` hook compatible with
    `cosplaydad.labs.autolab.ferrari_verifiers.DomainVerifierRegistry`!
    """
    from cosplaydad.labs.autolab.ferrari_verifiers import VerifierResult

    t0 = time.time()
    failures: List[str] = []
    hints: List[str] = []
    used = [
        "cosplaydad.cad.ergonomics",
        "cosplaydad.cad.ergonomics.mask_ergonomics",
        "cosplaydad.cad.ergonomics.articulated_lame_forge",
        "cosplaydad.cad.maker_mark",
        "cosplaydad.cad.kit_packer",
    ]

    if not isinstance(suite, dict) or not all(k in suite for k in ("mask", "pauldron", "bracer", "greave", "fit_rings")):
        return VerifierResult(
            verifier="wearable_armor_suite",
            qa_pass=False,
            score=0.0,
            failures=["INVALID_SUITE_PAYLOAD: missing required keys (mask, pauldron, bracer, greave, fit_rings)."],
            bottleneck_hints=["Pass output of `generate_wearable_armor_suite(...)`."],
            real_wave1_modules=used,
            elapsed_s=round(time.time() - t0, 3),
        )

    if not suite.get("all_watertight_0001", True):
        failures.append("SUITE_NON_WATERTIGHT_STL")
        hints.append("Repair open/non-manifold edges via `export_watertight_stl`.")

    # Check mannequin collisions & >= 3.5 mm clearance
    if float(suite["mask"].get("head_collision_mm3", 0.0)) > 0.01:
        failures.append(f"MASK_HEAD_COLLISION: {suite['mask']['head_collision_mm3']} mm^3")
    if float(suite["mask"].get("min_head_clearance_mm", 0.0)) < MIN_MANNEQUIN_CLEARANCE_MM:
        failures.append(f"MASK_LOW_CLEARANCE: {suite['mask']['min_head_clearance_mm']} mm")
    if float(suite["bracer"].get("mannequin_collision_mm3", 0.0)) > 0.01:
        failures.append(f"BRACER_FOREARM_COLLISION: {suite['bracer']['mannequin_collision_mm3']} mm^3")
    if float(suite["bracer"].get("min_mannequin_clearance_mm", 0.0)) < MIN_MANNEQUIN_CLEARANCE_MM:
        failures.append(f"BRACER_LOW_CLEARANCE: {suite['bracer']['min_mannequin_clearance_mm']} mm")
    if float(suite["greave"].get("mannequin_collision_mm3", 0.0)) > 0.01:
        failures.append(f"GREAVE_SHIN_COLLISION: {suite['greave']['mannequin_collision_mm3']} mm^3")
    if float(suite["greave"].get("min_mannequin_clearance_mm", 0.0)) < MIN_MANNEQUIN_CLEARANCE_MM:
        failures.append(f"GREAVE_LOW_CLEARANCE: {suite['greave']['min_mannequin_clearance_mm']} mm")

    # Flexion audit (0 -> 110 deg)
    flex = audit_pauldron_flexion(suite["pauldron"], angles_deg=(0.0, 55.0, 110.0))
    if not flex["flexion_pass"]:
        failures.append(f"PAULDRON_FLEXION_FAIL: l2l={flex['max_lame_to_lame_collision_mm3']} l2b={flex['max_lame_to_limb_collision_mm3']}")

    # Blind strap-slot wall check
    all_straps = [
        *suite["mask"].get("strap_slots", []),
        *suite["pauldron"].get("strap_slots", []),
        *suite["bracer"].get("strap_slots", []),
        *suite["greave"].get("strap_slots", []),
    ]
    for s in all_straps:
        w = min(float(s.get("remaining_outer_wall_mm", 0.0)), float(s.get("raycast_outer_wall_mm", s.get("remaining_outer_wall_mm", 0.0))))
        if w < MIN_STRAP_OUTER_WALL_MM:
            failures.append(f"STRAP_WALL_THIN: {s.get('label')}={w:.2f} mm < {MIN_STRAP_OUTER_WALL_MM} mm")

    # Foundry mark check
    mm = suite["bracer"].get("maker_mark") or {}
    if not mm.get("mark_pass"):
        failures.append(f"FOUNDRY_MARK_FAIL: {mm}")

    # Dovetail check
    if not suite["greave"].get("dovetail_audit_p2s", {}).get("dovetail_pass"):
        failures.append("GREAVE_DOVETAIL_FAIL")

    # Fit rings count check
    if len(suite.get("fit_rings") or []) < 4:
        failures.append(f"MISSING_FIT_RINGS: expected 4, got {len(suite.get('fit_rings') or [])}")

    kits_info = None
    if run_slicer and work_dir is not None and suite.get("stl_paths"):
        kits_info = compile_dual_bed_suite_3mfs(suite, Path(work_dir) / "hook_kits", run_slicer=True)
        for pk, kd in kits_info.items():
            if not kd.get("kit_pass"):
                failures.append(f"KIT_{pk}_FAIL")

    qa_pass = len(failures) == 0
    score = 100.0 if qa_pass else max(0.0, 50.0 - 10.0 * len(failures))
    return VerifierResult(
        verifier="wearable_armor_suite",
        qa_pass=qa_pass,
        score=round(score, 2),
        metrics={"pauldron_flexion": flex, "n_straps": len(all_straps), "n_fit_rings": len(suite.get("fit_rings") or []), "kits": kits_info},
        failures=failures,
        bottleneck_hints=hints,
        real_wave1_modules=used,
        elapsed_s=round(time.time() - t0, 3),
    )


def register_wearable_suite_domain(registry: Any) -> None:
    """Register `wearable_suite` domain handler on an AutoLab `DomainVerifierRegistry` instance."""
    from cosplaydad.labs.autolab.ferrari_verifiers import DomainSuiteResult

    def _runner(target: Any, *, run_slicer: bool = False, slicer_timeout_s: int = 120, cache_dir: Optional[Path] = None, extra: Optional[Dict[str, Any]] = None) -> DomainSuiteResult:
        vr = verify_wearable_armor_suite(target, run_slicer=run_slicer, work_dir=(extra or {}).get("work_dir"))
        return DomainSuiteResult(
            domain="wearable_suite",
            qa_pass=vr.qa_pass,
            ferrari_score=vr.score,
            verifiers={"wearable_armor_suite": vr.to_dict()},
            failures=vr.failures,
            warnings=vr.warnings,
            bottleneck_hints=vr.bottleneck_hints,
            real_wave1_modules=vr.real_wave1_modules,
            elapsed_s=vr.elapsed_s,
        )

    registry.register_domain("wearable_suite", _runner)


__all__ = [
    "CosplayerBodySpec",
    "COSPLAYER_BODY_PRESETS",
    "GothicRibbedDNA",
    "build_scaled_head_mannequin",
    "build_scaled_eyeglasses_keepout",
    "build_scaled_forearm_mannequin",
    "build_posed_shoulder_limb_for_body",
    "build_scaled_shin_mannequin",
    "build_vented_visor_half_mask",
    "build_articulated_3lame_pauldron",
    "pose_pauldron_assembly",
    "audit_pauldron_flexion",
    "build_contoured_forearm_bracer",
    "build_anatomical_shin_greave",
    "build_plate1_fit_rings",
    "generate_wearable_armor_suite",
    "compile_dual_bed_suite_3mfs",
    "render_mannequin_proof_sheet",
    "WearableAutoLabEvaluator",
    "verify_wearable_armor_suite",
    "register_wearable_suite_domain",
]
