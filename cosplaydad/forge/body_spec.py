"""
Unified `BodySpec` Anthropometric Model, Unit Parsing & Photo Calibration Math
===============================================================================
Single normalized millimeter specification shared between:
  - Browser Three.js `digital_human.glb` (12 real-time glTF morph targets)
  - Analytical CAD Carriers (`cosplaydad/forge/carriers.py`)
  - Photo Calibration Solver (Front + optional Side Ramanujan ellipse circumferences)

Coordinate Convention (matching `models/mannequins/build_kevin_fit_mannequin.py`):
  - World millimeters (`mm`), `Z = 0` at floor, `+Z` up to crown (`height_mm`)
  - `-Y` = Anterior (front), `+Y` = Posterior (back)
  - `+X` = Wearer's Left, `-X` = Wearer's Right
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import math
import re
from typing import Any, Dict, List, Optional, Tuple


# Standard physical calibration objects (width_mm, height_mm)
REFERENCE_OBJECTS_MM: Dict[str, Tuple[float, float]] = {
    "us_dollar": (156.0, 66.3),       # Federal Reserve Note (all denominations)
    "credit_card": (85.60, 53.98),    # ISO/IEC 7810 ID-1 card
    "letter_paper": (215.9, 279.4),   # US Letter sheet
    "a4_paper": (210.0, 297.0),       # ISO 216 A4 sheet
}


def ramanujan_ellipse_circ(a_half: float, b_half: float) -> float:
    """
    Accurate ellipse circumference (mm) via Ramanujan's second approximation:
        C ≈ π * (a + b) * (1 + 3h / (10 + sqrt(4 - 3h))),  h = ((a-b)/(a+b))^2
    """
    a = max(1e-3, float(a_half))
    b = max(1e-3, float(b_half))
    h = ((a - b) / (a + b)) ** 2
    return math.pi * (a + b) * (1.0 + (3.0 * h) / (10.0 + math.sqrt(max(0.0, 4.0 - 3.0 * h))))


def half_axes_from_circ(circ_mm: float, depth_to_width: float = 0.72) -> Tuple[float, float]:
    """
    Solve semi-axes `(rx_half_width, ry_half_depth)` in mm from ellipse circumference
    and depth-to-width ratio `r = ry / rx`.
    """
    r = max(0.45, min(1.30, float(depth_to_width)))
    unit_c = ramanujan_ellipse_circ(1.0, r)
    rx = float(circ_mm) / unit_c
    return rx, rx * r


def parse_length_to_mm(raw: str | float | int, default_unit: str = "mm") -> float:
    """
    Parse user-entered dimensions like:
      - `1753`, `"1753mm"`, `"175.3 cm"`, `"40.5in"`, `"6.5 in"`, `"5'9\""`, `"5 ft 9 in"`
    Returns value in millimeters (`mm`).
    """
    if isinstance(raw, (int, float)):
        v = float(raw)
        if default_unit == "cm":
            return v * 10.0
        if default_unit == "in":
            return v * 25.4
        return v

    s = str(raw).strip().lower()
    if not s:
        raise ValueError("Empty length string")

    # Feet + inches pattern: 5'9", 5' 9.5", 5ft 9in
    m_ft = re.match(r"^\s*(\d+(?:\.\d+)?)\s*(?:'|ft|feet)\s*(\d+(?:\.\d+)?)?\s*(?:\"|in|inches)?\s*$", s)
    if m_ft:
        feet = float(m_ft.group(1))
        inches = float(m_ft.group(2) or 0.0)
        return (feet * 12.0 + inches) * 25.4

    m_num = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*(mm|cm|m|in|inch|inches|\"|ft)?\s*$", s)
    if not m_num:
        raise ValueError(f"Could not parse measurement: {raw!r}")
    val = float(m_num.group(1))
    unit = m_num.group(2) or default_unit
    if unit == "mm":
        return val
    if unit == "cm":
        return val * 10.0
    if unit == "m":
        return val * 1000.0
    if unit in ("in", "inch", "inches", '"'):
        return val * 25.4
    if unit == "ft":
        return val * 304.8
    return val


@dataclass
class BodySpec:
    """
    Complete wearer anthropometry in millimeters driving both the Three.js
    Scaling Digital Human (12 glTF morph targets) and all 6 CAD Carriers.
    Default matches Kevin's verified `models/mannequins/build_kevin_fit_mannequin.py`
    reference rig: 5'9" (1753 mm), 195 lb (88.5 kg), 43" chest, 35.5" waist, 7.0" wrist.
    """

    profile_name: str = "Kevin (5'9\" · 195 lb)"
    archetype_id: str = "broad_heroic"

    height_mm: float = 1753.0
    silhouette_fem: float = 0.0          # 0.0 = masculine plane -> 1.0 = feminine bust/hip camber
    shoulder_width_mm: float = 492.0     # bideltoid outer shoulder breadth
    chest_circ_mm: float = 1090.0        # chest/bust circumference (42.9 in)
    waist_circ_mm: float = 915.0         # waist/navel circumference (36.0 in)
    hip_circ_mm: float = 1015.0          # hip/pelvis circumference (40.0 in)

    forearm_len_mm: float = 262.0        # wrist crease to elbow crease
    wrist_circ_mm: float = 177.0         # wrist circumference (7.0 in)
    forearm_upper_circ_mm: float = 301.0 # upper brachioradialis circumference (11.85 in)

    shin_len_mm: float = 395.0           # ankle malleolus to knee joint line
    calf_circ_mm: float = 385.0          # peak calf circumference
    ankle_circ_mm: float = 230.0         # narrowest ankle circumference

    head_circ_mm: float = 575.0          # cranial brow circumference (22.6 in)
    padding_mm: float = 8.0              # foam/gambeson clearance (0..25 mm)

    # Optional metadata for photo-calibration transparency
    calibration_source: str = "preset"   # preset | photo_front | photo_front_side | manual
    confidence: Dict[str, float] = field(default_factory=lambda: {
        "chest": 0.99,
        "wrist": 0.99,
        "head": 0.99,
    })

    def clamped(self) -> "BodySpec":
        """Return a copy clamped to realistic safe human cosplay bounds (mm)."""
        return BodySpec(
            profile_name=str(self.profile_name or "Custom Profile")[:80],
            archetype_id=str(self.archetype_id or "custom"),
            height_mm=max(1250.0, min(2150.0, float(self.height_mm))),
            silhouette_fem=max(0.0, min(1.0, float(self.silhouette_fem))),
            shoulder_width_mm=max(320.0, min(620.0, float(self.shoulder_width_mm))),
            chest_circ_mm=max(660.0, min(1480.0, float(self.chest_circ_mm))),
            waist_circ_mm=max(520.0, min(1400.0, float(self.waist_circ_mm))),
            hip_circ_mm=max(680.0, min(1500.0, float(self.hip_circ_mm))),
            forearm_len_mm=max(175.0, min(335.0, float(self.forearm_len_mm))),
            wrist_circ_mm=max(125.0, min(245.0, float(self.wrist_circ_mm))),
            forearm_upper_circ_mm=max(185.0, min(390.0, float(self.forearm_upper_circ_mm))),
            shin_len_mm=max(270.0, min(510.0, float(self.shin_len_mm))),
            calf_circ_mm=max(240.0, min(520.0, float(self.calf_circ_mm))),
            ankle_circ_mm=max(160.0, min(320.0, float(self.ankle_circ_mm))),
            head_circ_mm=max(495.0, min(665.0, float(self.head_circ_mm))),
            padding_mm=max(0.0, min(25.0, float(self.padding_mm))),
            calibration_source=self.calibration_source,
            confidence=dict(self.confidence),
        )

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        for k, v in list(d.items()):
            if isinstance(v, float):
                d[k] = round(v, 2)
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BodySpec":
        valid = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in (data or {}).items() if k in valid}
        return cls(**filtered).clamped()

    def to_morph_weights(self) -> Dict[str, float]:
        """
        Compute normalized glTF Morph Target weights for `digital_human.glb`.
        Each key matches the exact Blender Shape Key name baked by
        `cosplaydad/forge/bake_digital_human.py`.
        """
        def _w(val: float, base: float, span: float, lo: float = -1.0, hi: float = 1.5) -> float:
            return round(max(lo, min(hi, (float(val) - base) / span)), 4)

        belly_excess = max(0.0, self.waist_circ_mm - self.chest_circ_mm * 0.84)
        return {
            "height_delta": _w(self.height_mm, 1753.0, 200.0, -1.5, 1.5),
            "silhouette_fem": round(max(0.0, min(1.0, self.silhouette_fem)), 4),
            "shoulder_w": _w(self.shoulder_width_mm, 472.0, 64.0, -1.2, 1.3),
            "chest_bulk": _w(self.chest_circ_mm, 1015.0, 140.0, -1.2, 1.4),
            "waist_bulk": _w(self.waist_circ_mm, 835.0, 130.0, -1.2, 1.5),
            "hip_bulk": _w(self.hip_circ_mm, 970.0, 125.0, -1.2, 1.4),
            "belly_front": _w(belly_excess, 0.0, 110.0, 0.0, 1.2),
            "muscle_tone": _w(self.forearm_upper_circ_mm / max(1.0, self.forearm_len_mm), 1.07, 0.18, -1.0, 1.2),
            "forearm_bulk": _w(self.forearm_upper_circ_mm, 285.0, 48.0, -1.2, 1.4),
            "wrist_scale": _w(self.wrist_circ_mm, 170.0, 26.0, -1.2, 1.4),
            "calf_bulk": _w(self.calf_circ_mm, 370.0, 52.0, -1.2, 1.4),
            "head_scale": _w(self.head_circ_mm, 575.0, 34.0, -1.2, 1.3),
        }

    def socket_transforms_mm(self) -> Dict[str, Dict[str, Any]]:
        """
        Compute exact world positions `(x, y, z)` (mm, Z-up, -Y front) for the
        12 equipment attachment sockets matching the active `BodySpec`.
        """
        s_h = self.height_mm / 1753.0
        half_sh = self.shoulder_width_mm * 0.50
        arm_x = max(145.0, half_sh - 56.0)
        return {
            "socket_head": {"pos": [0.0, 0.0, round(1660.0 * s_h, 1)], "scale": round(self.head_circ_mm / 575.0, 3)},
            "socket_neck": {"pos": [0.0, 4.0, round(1495.0 * s_h, 1)], "scale": round(s_h, 3)},
            "socket_chest": {"pos": [0.0, 0.0, round(1280.0 * s_h, 1)], "scale": round(self.chest_circ_mm / 1090.0, 3)},
            "socket_shoulder_r": {"pos": [round(-arm_x, 1), 4.0, round(1395.0 * s_h, 1)], "scale": round(self.shoulder_width_mm / 492.0, 3)},
            "socket_shoulder_l": {"pos": [round(arm_x, 1), 4.0, round(1395.0 * s_h, 1)], "scale": round(self.shoulder_width_mm / 492.0, 3)},
            "socket_forearm_r": {"pos": [round(-(arm_x + 42.0), 1), -12.0, round(980.0 * s_h, 1)], "scale": round(self.forearm_len_mm / 262.0, 3)},
            "socket_forearm_l": {"pos": [round(arm_x + 42.0, 1), -12.0, round(980.0 * s_h, 1)], "scale": round(self.forearm_len_mm / 262.0, 3)},
            "socket_waist": {"pos": [0.0, -2.0, round(980.0 * s_h, 1)], "scale": round(self.waist_circ_mm / 915.0, 3)},
            "socket_shin_r": {"pos": [round(-92.0 * (self.hip_circ_mm / 1015.0), 1), 0.0, round(265.0 * s_h, 1)], "scale": round(self.shin_len_mm / 395.0, 3)},
            "socket_shin_l": {"pos": [round(92.0 * (self.hip_circ_mm / 1015.0), 1), 0.0, round(265.0 * s_h, 1)], "scale": round(self.shin_len_mm / 395.0, 3)},
            "socket_hand_r": {"pos": [round(-(arm_x + 64.0), 1), -32.0, round(840.0 * s_h, 1)], "scale": round(s_h, 3)},
            "socket_hand_l": {"pos": [round(arm_x + 64.0, 1), -32.0, round(840.0 * s_h, 1)], "scale": round(s_h, 3)},
        }

    def recommended_staff_height_mm(self) -> float:
        """Classic heroic cosplay staff height (~1.05x wearer stature, quantized to 250 mm modular bays)."""
        return round(self.height_mm * 1.05, 1)


BODY_PRESETS: Dict[str, BodySpec] = {
    "broad_heroic": BodySpec(
        profile_name="Broad / Heroic (5'9\" · 195 lb)",
        archetype_id="broad_heroic",
        height_mm=1753.0,
        silhouette_fem=0.0,
        shoulder_width_mm=492.0,
        chest_circ_mm=1090.0,
        waist_circ_mm=915.0,
        hip_circ_mm=1015.0,
        forearm_len_mm=262.0,
        wrist_circ_mm=177.0,
        forearm_upper_circ_mm=301.0,
        shin_len_mm=395.0,
        calf_circ_mm=385.0,
        ankle_circ_mm=230.0,
        head_circ_mm=575.0,
        padding_mm=8.0,
    ),
    "athletic": BodySpec(
        profile_name="Athletic (5'10\" · 172 lb)",
        archetype_id="athletic",
        height_mm=1778.0,
        silhouette_fem=0.0,
        shoulder_width_mm=472.0,
        chest_circ_mm=1015.0,
        waist_circ_mm=815.0,
        hip_circ_mm=965.0,
        forearm_len_mm=268.0,
        wrist_circ_mm=170.0,
        forearm_upper_circ_mm=286.0,
        shin_len_mm=405.0,
        calf_circ_mm=372.0,
        ankle_circ_mm=224.0,
        head_circ_mm=572.0,
        padding_mm=8.0,
    ),
    "slim": BodySpec(
        profile_name="Slim (5'7\" · 138 lb)",
        archetype_id="slim",
        height_mm=1702.0,
        silhouette_fem=0.25,
        shoulder_width_mm=420.0,
        chest_circ_mm=885.0,
        waist_circ_mm=715.0,
        hip_circ_mm=910.0,
        forearm_len_mm=248.0,
        wrist_circ_mm=154.0,
        forearm_upper_circ_mm=245.0,
        shin_len_mm=382.0,
        calf_circ_mm=336.0,
        ankle_circ_mm=206.0,
        head_circ_mm=556.0,
        padding_mm=7.0,
    ),
    "curvy": BodySpec(
        profile_name="Curvy / Fem (5'4\" · Std)",
        archetype_id="curvy",
        height_mm=1626.0,
        silhouette_fem=1.0,
        shoulder_width_mm=405.0,
        chest_circ_mm=945.0,
        waist_circ_mm=735.0,
        hip_circ_mm=1020.0,
        forearm_len_mm=232.0,
        wrist_circ_mm=150.0,
        forearm_upper_circ_mm=240.0,
        shin_len_mm=362.0,
        calf_circ_mm=348.0,
        ankle_circ_mm=208.0,
        head_circ_mm=552.0,
        padding_mm=7.0,
    ),
    "youth_small": BodySpec(
        profile_name="Youth / Petite (4'11\" · Small)",
        archetype_id="youth_small",
        height_mm=1498.0,
        silhouette_fem=0.35,
        shoulder_width_mm=365.0,
        chest_circ_mm=790.0,
        waist_circ_mm=650.0,
        hip_circ_mm=835.0,
        forearm_len_mm=210.0,
        wrist_circ_mm=138.0,
        forearm_upper_circ_mm=214.0,
        shin_len_mm=332.0,
        calf_circ_mm=304.0,
        ankle_circ_mm=188.0,
        head_circ_mm=538.0,
        padding_mm=6.0,
    ),
}


def get_body_preset(archetype_id: str) -> BodySpec:
    spec = BODY_PRESETS.get(archetype_id, BODY_PRESETS["broad_heroic"])
    return BodySpec.from_dict(spec.to_dict())


def solve_body_from_photo_widths(
    mm_per_px: float,
    front_widths_px: Dict[str, float],
    side_depths_px: Optional[Dict[str, float]] = None,
    silhouette_fem: float = 0.0,
    padding_mm: float = 8.0,
    profile_name: str = "Photo Calibrated Profile",
) -> BodySpec:
    """
    Convert calibrated Front (and optional Side) pixel spans into a full `BodySpec`.
    Uses Ramanujan's ellipse circumference with real Side depths when provided, or
    anatomically indexed depth/width ratios `(b/a)` with confidence flags when Front-Only.
    """
    s = max(1e-4, float(mm_per_px))
    fem = max(0.0, min(1.0, float(silhouette_fem)))
    has_side = bool(side_depths_px)

    def _w_mm(key: str, default_mm: float) -> float:
        px = front_widths_px.get(key)
        return float(px) * s if (px is not None and px > 1.0) else default_mm

    def _circ(key: str, width_mm: float, default_ratio: float) -> Tuple[float, float]:
        if side_depths_px and side_depths_px.get(key, 0.0) > 1.0:
            depth_mm = float(side_depths_px[key]) * s
            return ramanujan_ellipse_circ(width_mm * 0.5, depth_mm * 0.5), 0.94
        return ramanujan_ellipse_circ(width_mm * 0.5, width_mm * 0.5 * default_ratio), 0.78

    height_mm = _w_mm("height", 1753.0 if fem < 0.5 else 1640.0)
    sh_w = _w_mm("shoulder_width", height_mm * (0.280 - 0.028 * fem))
    chest_w = _w_mm("chest_width", sh_w * (0.76 - 0.02 * fem))
    waist_w = _w_mm("waist_width", chest_w * (0.89 - 0.14 * fem))
    hip_w = _w_mm("hip_width", chest_w * (0.94 + 0.12 * fem))
    forearm_len = _w_mm("forearm_len", height_mm * 0.149)
    wrist_w = _w_mm("wrist_width", height_mm * (0.036 - 0.002 * fem))
    upper_fa_w = _w_mm("forearm_upper_width", wrist_w * 1.56)
    shin_len = _w_mm("shin_len", height_mm * 0.225)
    calf_w = _w_mm("calf_width", height_mm * 0.068)
    ankle_w = _w_mm("ankle_width", calf_w * 0.60)
    head_w = _w_mm("head_width", 160.0 - 8.0 * fem)

    chest_c, chest_conf = _circ("chest", chest_w, 0.70 + 0.06 * fem)
    waist_c, waist_conf = _circ("waist", waist_w, 0.72 - 0.04 * fem)
    hip_c, _ = _circ("hip", hip_w, 0.69 + 0.07 * fem)
    wrist_c, wrist_conf = _circ("wrist", wrist_w, 0.72)
    upper_fa_c, _ = _circ("forearm_upper", upper_fa_w, 0.85)
    calf_c, _ = _circ("calf", calf_w, 0.96)
    ankle_c, _ = _circ("ankle", ankle_w, 0.90)
    head_c, head_conf = _circ("head", head_w, 1.24)

    return BodySpec(
        profile_name=profile_name,
        archetype_id="photo_calibrated",
        height_mm=height_mm,
        silhouette_fem=fem,
        shoulder_width_mm=sh_w,
        chest_circ_mm=chest_c,
        waist_circ_mm=waist_c,
        hip_circ_mm=hip_c,
        forearm_len_mm=forearm_len,
        wrist_circ_mm=wrist_c,
        forearm_upper_circ_mm=upper_fa_c,
        shin_len_mm=shin_len,
        calf_circ_mm=calf_c,
        ankle_circ_mm=ankle_c,
        head_circ_mm=head_c,
        padding_mm=padding_mm,
        calibration_source="photo_front_side" if has_side else "photo_front",
        confidence={
            "chest": round(chest_conf, 2),
            "waist": round(waist_conf, 2),
            "wrist": round(wrist_conf, 2),
            "head": round(head_conf, 2),
        },
    ).clamped()


def build_body_from_archetype(archetype_id: str, height_mm: Optional[float] = None, build_scale: float = 1.0, padding_mm: float = 8.0) -> BodySpec:
    """Scale any Quick Archetype smoothly by `height_mm` and `build_scale` (0.82..1.24)."""
    base = get_body_preset(archetype_id)
    bs = max(0.82, min(1.24, float(build_scale)))
    hs = (float(height_mm) / base.height_mm) if height_mm else 1.0
    base.height_mm *= hs
    base.forearm_len_mm *= hs
    base.shin_len_mm *= hs
    base.shoulder_width_mm *= bs * (0.4 + 0.6 * hs)
    base.chest_circ_mm *= bs
    base.waist_circ_mm *= bs
    base.hip_circ_mm *= bs
    base.wrist_circ_mm *= (0.45 + 0.55 * bs)
    base.forearm_upper_circ_mm *= bs
    base.calf_circ_mm *= bs
    base.ankle_circ_mm *= (0.5 + 0.5 * bs)
    base.head_circ_mm *= (0.65 + 0.35 * hs)
    base.padding_mm = float(padding_mm)
    base.profile_name = f"{base.archetype_id.replace('_', ' ').title()} ({round(base.height_mm / 10.0, 1)} cm)"
    return base.clamped()
