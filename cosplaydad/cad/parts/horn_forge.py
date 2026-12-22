"""
Dedicated High-Detail Sculptural Horn Forge (`cosplaydad/cad/parts/horn_forge.py`)
==================================================================================
Purpose-built procedural CAD generator for museum-grade dark-fantasy horns,
antlers, talons, spurs, and fangs — engineered to eliminate smooth "rubber
banana" or low-poly accordion tubes forever!

Key sculptural features (all in real high-resolution watertight 3D geometry):
  1. True Asymmetric Stepped Overlapping Keratin Plates:
     Each growth collar swells gently outward into a chunky beveled plate with an
     organically wavy/tilted distal lip, then plunges into a crisp deep undercut
     shadow crease before the next narrower plate emerges underneath.
  2. Multi-Scale Longitudinal Bone Striations & Ancient Weathering Splits:
     Non-uniform harmonic fluting + sharp weathered split fissures running along
     the natural helical grain all the way up the smooth tapered keratin tip.
  3. Flared Scalloped Bony Horn-Root Socket (`pedicle`):
     Deeply furrowed basal flange flaring organically onto the cranium bone so
     the horn looks grown out of the skull rather than poked in like a cylinder.
  4. High-Density Parallel-Transport Loft (`160 x 96` default = ~30k tris/horn)
     ensuring zero polygonal faceting and crisp dry-brushable FDM surface relief.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import dagger_geometry as dg
from cosplaydad.cad.parts.organic_sculpt import _basis_from_vec, resample_cubic_curve


@dataclass
class HornSpec:
    # Resolution (high density resolves undercut plate lips & fine vertical striations!)
    n_samples: int = 160
    n_circ: int = 96

    # Stepped overlapping keratin growth plates (shingled lamellae, NOT smooth donuts!)
    ring_count: int = 8
    ring_end_s: float = 0.72        # Top 28% is bold striated keratin claw tip
    ring_start_s: float = 0.06
    ring_lip_height_mm: float = 2.35  # Outward flared shingle ledge height
    ring_crease_depth_mm: float = 1.85  # Deep crisp undercut shadow shelf above each lip
    ring_spacing_pow: float = 0.84  # < 1.0 packs plates tighter toward the tip
    ring_wave_amp: float = 0.14     # Bold organic circumferential undulation of each collar line
    ring_tilt_amp: float = 0.10     # Natural anatomical slant across front/back of horn
    ring_chip_amp: float = 0.22     # Organic weathered chipping/unevenness along plate lips

    # Multi-scale longitudinal bone striations & deep weathering splits
    striation_amp_mm: float = 1.05
    crack_count: int = 6
    crack_depth_mm: float = 1.25
    twist_turns: float = 0.18

    # Flared scalloped bony horn-root socket collar (pedicle)
    pedicle_flare_frac: float = 0.36
    pedicle_lobes: int = 9
    pedicle_end_s: float = 0.15

    # Organic non-circular cross-section (anterior keel + natural oval compression)
    oval_ratio: float = 0.86
    anterior_keel_frac: float = 0.12
    seed: int = 17

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


HORN_PRESETS: Dict[str, HornSpec] = {
    "dragon_crown_lyre": HornSpec(
        n_samples=192,
        n_circ=104,
        ring_count=10,
        ring_end_s=0.76,
        ring_start_s=0.06,
        ring_lip_height_mm=1.85,
        ring_crease_depth_mm=1.35,
        ring_spacing_pow=0.86,
        ring_wave_amp=0.14,
        ring_tilt_amp=0.10,
        ring_chip_amp=0.16,
        striation_amp_mm=0.95,
        crack_count=6,
        crack_depth_mm=1.05,
        twist_turns=0.16,
        pedicle_flare_frac=0.30,
        pedicle_lobes=8,
        pedicle_end_s=0.14,
        oval_ratio=0.87,
        anterior_keel_frac=0.10,
        seed=17,
    ),
    "dragon_cheek_sabre": HornSpec(
        n_samples=144,
        n_circ=88,
        ring_count=7,
        ring_end_s=0.72,
        ring_start_s=0.06,
        ring_lip_height_mm=1.45,
        ring_crease_depth_mm=1.05,
        ring_spacing_pow=0.88,
        ring_wave_amp=0.13,
        ring_tilt_amp=0.09,
        ring_chip_amp=0.14,
        striation_amp_mm=0.72,
        crack_count=4,
        crack_depth_mm=0.80,
        twist_turns=0.12,
        pedicle_flare_frac=0.28,
        pedicle_lobes=7,
        pedicle_end_s=0.14,
        oval_ratio=0.86,
        anterior_keel_frac=0.09,
        seed=31,
    ),
    "dragon_temporal_spur": HornSpec(
        n_samples=96,
        n_circ=64,
        ring_count=5,
        ring_end_s=0.68,
        ring_start_s=0.06,
        ring_lip_height_mm=1.05,
        ring_crease_depth_mm=0.75,
        ring_spacing_pow=0.90,
        ring_wave_amp=0.12,
        ring_tilt_amp=0.08,
        ring_chip_amp=0.12,
        striation_amp_mm=0.52,
        crack_count=3,
        crack_depth_mm=0.55,
        twist_turns=0.08,
        pedicle_flare_frac=0.26,
        pedicle_lobes=6,
        pedicle_end_s=0.15,
        oval_ratio=0.85,
        anterior_keel_frac=0.08,
        seed=43,
    ),
    "ram_spiral": HornSpec(
        n_samples=200,
        n_circ=96,
        ring_count=18,
        ring_end_s=0.86,
        ring_lip_height_mm=2.4,
        ring_crease_depth_mm=1.9,
        ring_spacing_pow=0.92,
        ring_wave_amp=0.05,
        striation_amp_mm=0.45,
        crack_count=4,
        crack_depth_mm=0.75,
        twist_turns=0.35,
        pedicle_flare_frac=0.20,
        oval_ratio=0.78,
        anterior_keel_frac=0.14,
        seed=59,
    ),
    "demon_oni": HornSpec(
        n_samples=130,
        n_circ=80,
        ring_count=10,
        ring_end_s=0.58,
        ring_lip_height_mm=1.75,
        ring_crease_depth_mm=1.40,
        ring_spacing_pow=0.82,
        ring_wave_amp=0.11,
        striation_amp_mm=0.50,
        crack_count=4,
        crack_depth_mm=0.80,
        twist_turns=0.22,
        pedicle_flare_frac=0.30,
        pedicle_lobes=9,
        oval_ratio=0.92,
        anterior_keel_frac=0.06,
        seed=71,
    ),
    "curved_fang": HornSpec(
        n_samples=32,
        n_circ=28,
        ring_count=0,
        ring_lip_height_mm=0.0,
        ring_crease_depth_mm=0.0,
        striation_amp_mm=0.08,
        crack_count=0,
        crack_depth_mm=0.0,
        twist_turns=0.0,
        pedicle_flare_frac=0.12,
        pedicle_lobes=5,
        oval_ratio=0.84,
        anterior_keel_frac=0.10,
        seed=97,
    ),
}


def mirror_x_manifold(m: mf.Manifold) -> mf.Manifold:
    """Mirror a watertight Manifold cleanly across X=0 preserving outward winding."""
    mesh = m.to_mesh()
    v = np.array(mesh.vert_properties, dtype=np.float32, copy=True, order="C")
    f = np.array(mesh.tri_verts, dtype=np.uint32, copy=True, order="C")
    v[:, 0] *= -1.0
    f = np.ascontiguousarray(f[:, [0, 2, 1]], dtype=np.uint32)
    return mf.Manifold(mf.Mesh(vert_properties=v, tri_verts=f))


def build_sculpted_horn(
    ctrl_pts: Sequence[Sequence[float]],
    ctrl_radii: Sequence[float],
    spec: Optional[HornSpec] = None,
    preset: Optional[str] = None,
    mirror_twist: float = 1.0,
    name: str = "sculpted_horn",
) -> mf.Manifold:
    """
    Build a high-resolution, museum-sculpted dark-fantasy horn with true stepped
    overlapping keratin plates, deep undercut ring creases, multi-scale vertical
    bone striations, hairline weathering splits, and a scalloped bony root collar.
    """
    if spec is None:
        spec = HORN_PRESETS.get(preset or "dragon_crown_lyre", HORN_PRESETS["dragon_crown_lyre"])

    rng = np.random.default_rng(spec.seed)
    pts, rads = resample_cubic_curve(ctrl_pts, ctrl_radii, n_samples=spec.n_samples)
    ths = np.linspace(0.0, 2.0 * math.pi, spec.n_circ, endpoint=False)

    # Pre-generate deterministic organic multi-frequency striation profile & crack angles
    stri_harmonics = [
        (rng.integers(9, 14), rng.uniform(0.0, 2.0 * math.pi), 0.40),
        (rng.integers(17, 25), rng.uniform(0.0, 2.0 * math.pi), 0.35),
        (rng.integers(29, 39), rng.uniform(0.0, 2.0 * math.pi), 0.25),
    ]
    crack_angles = rng.uniform(0.0, 2.0 * math.pi, size=max(0, spec.crack_count))
    crack_starts = rng.uniform(0.06, 0.30, size=max(0, spec.crack_count))
    crack_ends = rng.uniform(0.68, 0.94, size=max(0, spec.crack_count))
    ring_jitters = rng.uniform(0.86, 1.16, size=max(1, spec.ring_count + 4))
    ring_phases = rng.uniform(0.0, 2.0 * math.pi, size=max(1, spec.ring_count + 4))

    # Parallel-transport Bishop frame along curved 3D horn spine (zero sudden flips!)
    t0 = pts[1] - pts[0]
    t0 /= max(1e-12, float(np.linalg.norm(t0)))
    _, b_prev, n_prev = _basis_from_vec(t0)

    rings: List[np.ndarray] = []
    n_p = len(pts)
    for i in range(n_p):
        s = i / float(max(1, n_p - 1))
        if i == 0:
            T = pts[1] - pts[0]
        elif i == n_p - 1:
            T = pts[-1] - pts[-2]
        else:
            T = pts[i + 1] - pts[i - 1]
        T /= max(1e-12, float(np.linalg.norm(T)))

        B = b_prev - np.dot(b_prev, T) * T
        bl = float(np.linalg.norm(B))
        if bl < 1e-6:
            _, B, N = _basis_from_vec(T)
        else:
            B /= bl
            N = np.cross(T, B)
            N /= max(1e-12, float(np.linalg.norm(N)))
        b_prev, n_prev = B, N

        r_base = float(rads[i])
        rs = np.full(spec.n_circ, max(0.35, r_base), dtype=np.float64)
        twist = 2.0 * math.pi * spec.twist_turns * mirror_twist * s
        th_w = ths + twist

        # ------------------------------------------------------------------
        # 1. TRUE OVERLAPPING SHINGLED KERATIN PLATES + DEEP UNDERCUT CREASES!
        #    Flared conical lamellae (NOT symmetric Michelin-man donuts!) with
        #    organic undulating collar lips & weathered edge chipping.
        # ------------------------------------------------------------------
        if spec.ring_count > 0 and spec.ring_lip_height_mm > 0.0 and s >= spec.ring_start_s * 0.5 and s < spec.ring_end_s + 0.06:
            s_norm = np.clip((s - spec.ring_start_s) / max(1e-4, spec.ring_end_s - spec.ring_start_s), 0.0, 1.15)
            # Bold organic circumferential wave + front/back anatomical growth slant
            wave = (
                spec.ring_wave_amp * np.sin(2.0 * ths + 0.85)
                + 0.62 * spec.ring_wave_amp * np.cos(4.0 * ths - 1.15)
                + 0.35 * spec.ring_wave_amp * np.sin(7.0 * ths + 0.35)
                + spec.ring_tilt_amp * np.cos(ths - 0.3)
            )
            # Organic spacing jitter so consecutive plates never look lathe-regular!
            s_warp = s_norm + 0.022 * math.sin(s_norm * 13.7 + float(spec.seed)) + 0.014 * math.cos(s_norm * 23.1 - float(spec.seed))
            u_arr = (np.maximum(0.0, s_warp) ** spec.ring_spacing_pow) * float(spec.ring_count) + wave
            r_idx = np.clip(np.floor(u_arr).astype(int), 0, len(ring_jitters) - 1)
            frac = u_arr - np.floor(u_arr)

            # Unified smooth-graduating beveled keratin growth collar profile (zero flaky pine-cone
            # skirts, zero mid-shaft style jump, 100% FDM-printable angled shelves!):
            #   0.00..0.14 : clean V-bevel shadow crease
            #   0.14..0.76 : broad convex-beveled keratin growth collar swelling organically outward
            #   0.76..0.90 : smooth rounded distal ridge crest with subtle organic chipping
            #   0.90..1.00 : crisp 45-deg printable step down into next shadow valley
            plate = np.zeros_like(frac)
            m0 = frac < 0.14
            m1 = (frac >= 0.14) & (frac < 0.76)
            m2 = (frac >= 0.76) & (frac < 0.90)
            m3 = frac >= 0.90

            t0_f = frac[m0] / 0.14
            plate[m0] = -spec.ring_crease_depth_mm * ((1.0 - t0_f) ** 1.30)
            t1_f = (frac[m1] - 0.14) / 0.62
            plate[m1] = -0.20 * spec.ring_crease_depth_mm * (1.0 - t1_f) + spec.ring_lip_height_mm * (0.18 + 0.82 * (t1_f ** 0.95))
            t2_f = (frac[m2] - 0.76) / 0.14
            chip_w = 1.0 - spec.ring_chip_amp * (
                0.5 + 0.5 * np.sin(5.0 * ths[m2] + ring_phases[r_idx[m2]]) * np.cos(8.0 * ths[m2] - 0.7)
            )
            plate[m2] = spec.ring_lip_height_mm * chip_w * (1.0 + 0.08 * np.sin(math.pi * t2_f))
            t3_f = (frac[m3] - 0.90) / 0.10
            plate[m3] = spec.ring_lip_height_mm * ((1.0 - t3_f) ** 1.25) - spec.ring_crease_depth_mm * (t3_f ** 1.25)

            # Smooth continuous progressive amplitude scaling along entire shaft (zero sudden mid-shaft drop!)
            jit = ring_jitters[r_idx] * (0.90 + 0.10 * np.cos(3.0 * ths + ring_phases[r_idx]))
            rad_scale = np.clip((r_base / max(4.0, float(ctrl_radii[0]))) ** 0.78, 0.28, 1.0)
            env_start = min(1.0, max(0.0, (s - spec.ring_start_s * 0.65) / 0.08))
            env_end = min(1.0, max(0.0, (spec.ring_end_s + 0.08 - s) / 0.18)) ** 1.2
            rs += plate * jit * rad_scale * env_start * env_end

        # ------------------------------------------------------------------
        # 2. SCALLOPED BONY HORN-ROOT SOCKET PEDICLE (grows out of skull!)
        # ------------------------------------------------------------------
        if spec.pedicle_flare_frac > 0.0 and s < spec.pedicle_end_s:
            u_p = 1.0 - (s / spec.pedicle_end_s)
            lobe_wave = 0.55 + 0.45 * (np.cos(float(spec.pedicle_lobes) * ths + 0.6) ** 2)
            rs += r_base * spec.pedicle_flare_frac * (u_p ** 1.55) * lobe_wave

        # ------------------------------------------------------------------
        # 3. MULTI-SCALE LONGITUDINAL BONE STRIATIONS & WEATHERING CRACKS!
        #    Bold fibrous grooves across BOTH keratin plates AND upper claw tips!
        # ------------------------------------------------------------------
        tip_fade = min(1.0, (1.0 - s) / 0.045)
        base_fade = min(1.0, s / 0.03)
        if spec.striation_amp_mm > 0.0:
            stri = np.zeros(spec.n_circ, dtype=np.float64)
            for freq, ph, wt in stri_harmonics:
                # Sharp V-grooves between fibrous keratin ridges (catches raking studio light!)
                w_val = np.abs(np.sin(0.5 * float(freq) * th_w + ph)) ** 0.52
                stri += wt * (w_val - 0.62)
            # Keep striations boldly visible on the smooth upper tips too!
            tip_boost = 1.0 + 0.35 * max(0.0, (s - spec.ring_end_s) / max(0.05, 1.0 - spec.ring_end_s))
            rs += spec.striation_amp_mm * tip_boost * stri * tip_fade * base_fade * min(1.0, r_base / 3.8)

        if spec.crack_count > 0 and spec.crack_depth_mm > 0.0:
            for ca, cs, ce in zip(crack_angles, crack_starts, crack_ends):
                if cs <= s <= ce:
                    c_env = math.sin(math.pi * (s - cs) / max(1e-4, ce - cs)) ** 0.45
                    ca_here = ca + 0.08 * math.sin(s * 24.0 + ca)
                    ang_d = np.abs(np.arctan2(np.sin(th_w - ca_here), np.cos(th_w - ca_here)))
                    c_groove = np.clip(1.0 - ang_d / 0.10, 0.0, 1.0) ** 1.65
                    rs -= spec.crack_depth_mm * c_groove * c_env * min(1.0, r_base / 4.2)

        # ------------------------------------------------------------------
        # 4. ORGANIC CROSS-SECTION (Anterior Keel + Subtle Oval Flattening)
        # ------------------------------------------------------------------
        if spec.anterior_keel_frac > 0.0:
            keel = spec.anterior_keel_frac * r_base * np.maximum(0.0, np.cos(ths - 0.45)) ** 2.8 * (1.0 - 0.35 * s)
            rs += keel

        rs = np.maximum(0.32, rs)
        ring = (
            pts[i][None, :]
            + (rs * np.cos(ths))[:, None] * B[None, :]
            + (rs * spec.oval_ratio * np.sin(ths))[:, None] * N[None, :]
        )
        rings.append(ring)

    return dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


def build_horn_socket_boss(
    ctrl_pts: Sequence[Sequence[float]],
    base_radius: float,
    socket_length_mm: float = 20.0,
    flare_mult: float = 1.48,
    lobes: int = 8,
    n_samples: int = 36,
    n_circ: int = 64,
    name: str = "horn_socket_boss",
) -> mf.Manifold:
    """
    Build a thick, organically furrowed cranial bone horn-socket collar (boss)
    wrapping the base of a horn so it flares naturally into the brow/parietal/cheek
    ridge rather than stabbing abruptly into flat clay!
    """
    p0 = np.asarray(ctrl_pts[0], dtype=np.float64)
    p1 = np.asarray(ctrl_pts[1], dtype=np.float64)
    axis = p1 - p0
    axis /= max(1e-9, float(np.linalg.norm(axis)))
    _, B, N = _basis_from_vec(axis)
    ths = np.linspace(0.0, 2.0 * math.pi, n_circ, endpoint=False)

    # Sweep from deep inside the cranium out onto the base of the first keratin ring!
    s_vals = np.linspace(-0.55, 1.0, n_samples)
    rings: List[np.ndarray] = []
    for s in s_vals:
        u = (s + 0.55) / 1.55  # 0 deep inside skull -> 1 crisp craggy outer collar lip
        center = p0 + axis * (s * socket_length_mm)
        # Thick organically flared cranial skirt rising into a craggy scalloped socket cuff!
        if u < 0.70:
            t = u / 0.70
            r_env = base_radius * (flare_mult * (1.0 - 0.28 * (t ** 1.15)) + 0.09 * math.sin(math.pi * t))
        else:
            t = (u - 0.70) / 0.30
            r_env = base_radius * (flare_mult * 0.72 * (1.0 - t) + 1.03 * t) + 2.1 * math.sin(math.pi * t)

        # Bold muscular craggy scalloped bone buttresses radiating from skull into horn base
        lobe_env = math.sin(math.pi * min(1.0, max(0.0, u))) ** 0.58
        flute = (
            0.18 * np.cos(float(lobes) * ths + 0.4)
            + 0.09 * np.sin(float(lobes * 2 - 1) * ths - 0.9)
            + 0.05 * np.cos(float(lobes * 3 + 1) * ths + 1.3)
        ) * lobe_env
        rs = np.maximum(1.0, r_env * (1.0 + flute))
        ring = (
            center[None, :]
            + (rs * np.cos(ths))[:, None] * B[None, :]
            + (rs * 0.88 * np.sin(ths))[:, None] * N[None, :]
        )
        rings.append(ring)

    return dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


def build_curved_dragon_fang(
    base_pt: Sequence[float],
    tip_dir: Sequence[float],
    length_mm: float = 16.0,
    base_r: float = 3.2,
    curve_dir: Optional[Sequence[float]] = None,
    curve_amt: float = 2.6,
    embed_mm: float = 4.2,
    add_socket_collar: bool = True,
    name: str = "dragon_fang",
) -> mf.Manifold:
    """Razor-crisp curved conical dragon tooth/fang with optional raised alveolar bone socket collar."""
    p0 = np.asarray(base_pt, dtype=np.float64)
    td = np.asarray(tip_dir, dtype=np.float64)
    td /= max(1e-9, float(np.linalg.norm(td)))
    cv = np.zeros(3) if curve_dir is None else np.asarray(curve_dir, dtype=np.float64)
    if np.linalg.norm(cv) > 1e-9:
        cv = cv / float(np.linalg.norm(cv))

    pts = [
        p0 - td * embed_mm,
        p0 + td * (0.28 * length_mm) + cv * (0.20 * curve_amt),
        p0 + td * (0.65 * length_mm) + cv * (0.60 * curve_amt),
        p0 + td * length_mm + cv * curve_amt,
    ]
    rads = [base_r * 1.10, base_r * 0.84, base_r * 0.44, 0.28]
    fang = build_sculpted_horn(pts, rads, preset="curved_fang", name=name)
    if not add_socket_collar:
        return fang

    # Raised organic bony alveolar gum-socket rim around the root of the fang!
    c_pts = [
        p0 - td * (embed_mm * 0.95),
        p0 - td * (embed_mm * 0.35),
        p0 + td * (0.09 * length_mm),
        p0 + td * (0.17 * length_mm),
    ]
    c_rads = [base_r * 1.48, base_r * 1.38, base_r * 1.24, base_r * 0.90]
    collar = build_sculpted_horn(c_pts, c_rads, preset="curved_fang", name=f"{name}_alveolus")
    return fang + collar
