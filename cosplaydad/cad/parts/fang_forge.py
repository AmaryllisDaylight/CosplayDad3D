"""
Dedicated High-Detail Sculptural Tooth, Fang & Dental Arcade Forge
(`cosplaydad/cad/parts/fang_forge.py`)
==================================================================
Companion SDK to `horn_forge.py` engineered specifically for museum-grade, FDM-durable
creature dentition (Dragons, Wyverns, Demons, Beasts, Skulls, Orcs, Masks):

  1. **True Anatomical Tooth Cross-Sections (NOT smooth uniform cones!):**
     - Crisp anterior & posterior **cutting carinae** (blade keels along the bite axis)
     - Subtle **longitudinal enamel fluting** catching dry-brush & raking studio light
     - Natural **cementoenamel junction (CEJ) basal neck collar** separating crown from root
     - Optional **lingual concavity** (spatulate incisors), **anterior venom groove**,
       **beveled wear facet** (boar/orc tusks), or **micro-serrated carina edges**
     - Built-in **FDM-safe tip diameter floor (`min_tip_radius_mm >= 0.65 mm`)** & deep
       tapering root embed so teeth never snap off during tree-support removal!
  2. **Multi-Cusped Carnassial Cheek Molars (`dragon_carnassial_molar`):**
     - Fuses a tall primary tearing cusp with stepped anterior/posterior accessory cuspules
       into a single watertight laterally-compressed predator cheek tooth!
  3. **Scalloped Alveolar Bone Socket + Root Juga (`build_alveolar_socket`):**
     - Builds a flared organic bony gum-cuff + vertical alveolar root-bulge ridge (`juga`)
       flowing seamlessly into the maxilla or mandible so every tooth erupts out of real bone!
  4. **Full 3D Curved Interlocking Dental Arcade (`build_dental_arcade`) & Hybrid Surgery
     (`replace_neural_teeth_with_fang_forge`):**
     - Auto-places graduated incisors -> hero saber canines -> premolars -> multi-cusped
       carnassial molars along any curved 3D horseshoe jaw spline with natural scissor-bite
       stagger and optional neural-tooth trim-and-replace CAD surgery!
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline

from cosplaydad.cad.geom_utils import basis_from_vec
from cosplaydad.cad.libs import dagger_geometry as dg
from cosplaydad.cad.mesh_filters import apply_concave_junction_fillet
from cosplaydad.cad.parts.horn_forge import mirror_x_manifold
from cosplaydad.cad.parts.organic_sculpt import resample_cubic_curve


@dataclass
class FangSpec:
    # Resolution (high enough for sharp carinae, enamel flutes & cusp valleys!)
    n_samples: int = 44
    n_circ: int = 40

    # Cross-section anatomy
    oval_ratio: float = 0.80           # Medial-lateral compression (<1 = compressed along bite plane!)
    carina_strength: float = 0.22      # Sharp anterior/posterior cutting blade keels!
    carina_sharpness: float = 4.0      # Higher = sharper knife-edge carina ridge
    serration_count: int = 0           # Optional serrated notches along posterior carina
    serration_depth: float = 0.0
    lingual_scoop: float = 0.0         # Inward concave shovel-scoop on inner face (incisors!)
    venom_groove_depth: float = 0.0    # Carved anterior venom channel (venom_fang!)

    # Enamel surface detail & cementoenamel junction (CEJ)
    flute_count: int = 7               # Subtle longitudinal enamel flutes
    flute_amp_mm: float = 0.14
    cej_s: float = 0.24                # Normalized height where root transitions to glossy enamel crown
    cej_collar_amp: float = 0.08       # Subtle enamel bulge just above gum neck constriction
    cej_pinch_amp: float = 0.06        # Slight anatomical neck constriction at gumline

    # Accessory cusps (for multi-cusped carnassial cheek molars!)
    accessory_cusps: int = 0           # 0 = single fang, 1 = posterior cuspule, 2 = anterior + posterior!
    cusp_height_frac: float = 0.56
    cusp_offset_mult: float = 0.85

    # FDM Printability Guardrail
    min_tip_radius_mm: float = 0.68    # >= 1.36 mm tip diameter prevents fragile needles!
    seed: int = 19

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


FANG_PRESETS: Dict[str, FangSpec] = {
    "dragon_saber_canine": FangSpec(
        n_samples=52,
        n_circ=44,
        oval_ratio=0.84,
        carina_strength=0.22,
        carina_sharpness=4.2,
        serration_count=0,
        flute_count=8,
        flute_amp_mm=0.16,
        cej_s=0.24,
        cej_collar_amp=0.09,
        cej_pinch_amp=0.06,
        min_tip_radius_mm=0.72,
        seed=19,
    ),
    "dragon_incisor": FangSpec(
        n_samples=38,
        n_circ=36,
        oval_ratio=0.82,
        carina_strength=0.18,
        carina_sharpness=3.4,
        lingual_scoop=0.14,
        flute_count=5,
        flute_amp_mm=0.09,
        cej_s=0.26,
        cej_collar_amp=0.08,
        cej_pinch_amp=0.05,
        min_tip_radius_mm=0.68,
        seed=29,
    ),
    "dragon_carnassial_molar": FangSpec(
        n_samples=40,
        n_circ=38,
        oval_ratio=0.68,               # Laterally compressed tearing blade!
        carina_strength=0.28,
        carina_sharpness=4.8,
        flute_count=6,
        flute_amp_mm=0.11,
        cej_s=0.25,
        cej_collar_amp=0.10,
        cej_pinch_amp=0.07,
        accessory_cusps=2,             # Primary tall cusp + anterior & posterior tearing cuspules!
        cusp_height_frac=0.58,
        cusp_offset_mult=0.82,
        min_tip_radius_mm=0.68,
        seed=41,
    ),
    "boar_tusk": FangSpec(
        n_samples=64,
        n_circ=48,
        oval_ratio=0.78,
        carina_strength=0.30,
        carina_sharpness=3.2,
        flute_count=11,
        flute_amp_mm=0.28,
        cej_s=0.18,
        cej_collar_amp=0.05,
        cej_pinch_amp=0.03,
        min_tip_radius_mm=0.95,
        seed=53,
    ),
    "shark_serrated": FangSpec(
        n_samples=44,
        n_circ=40,
        oval_ratio=0.46,
        carina_strength=0.38,
        carina_sharpness=6.0,
        serration_count=9,
        serration_depth=0.12,
        flute_count=4,
        flute_amp_mm=0.06,
        cej_s=0.20,
        cej_collar_amp=0.06,
        cej_pinch_amp=0.04,
        min_tip_radius_mm=0.65,
        seed=67,
    ),
    "venom_fang": FangSpec(
        n_samples=48,
        n_circ=40,
        oval_ratio=0.90,
        carina_strength=0.14,
        carina_sharpness=3.5,
        venom_groove_depth=0.22,
        flute_count=4,
        flute_amp_mm=0.06,
        cej_s=0.22,
        cej_collar_amp=0.07,
        cej_pinch_amp=0.05,
        min_tip_radius_mm=0.65,
        seed=79,
    ),
}


def _build_single_cusp_loft(
    base_pt: np.ndarray,
    tip_dir: np.ndarray,
    jaw_tangent: np.ndarray,
    length_mm: float,
    base_r: float,
    curve_dir: np.ndarray,
    curve_amt: float,
    embed_mm: float,
    spec: FangSpec,
    name: str,
) -> mf.Manifold:
    """Internal high-detail parallel-transport tooth cusp loft with carinae, flutes, CEJ & FDM tip floor."""
    td = tip_dir / max(1e-9, float(np.linalg.norm(tip_dir)))
    cv = curve_dir / max(1e-9, float(np.linalg.norm(curve_dir))) if float(np.linalg.norm(curve_dir)) > 1e-9 else np.zeros(3)

    # Project jaw_tangent orthogonal to `td` so cutting carinae align cleanly ALONG the jaw arch!
    jt = jaw_tangent - np.dot(jaw_tangent, td) * td
    if float(np.linalg.norm(jt)) < 1e-5:
        _, jt, _ = basis_from_vec(td)
    else:
        jt = jt / float(np.linalg.norm(jt))

    tip_r = max(float(spec.min_tip_radius_mm), base_r * 0.14)
    ctrl_pts = [
        base_pt - td * embed_mm,
        base_pt + td * (0.04 * length_mm),
        base_pt + td * (0.34 * length_mm) + cv * (0.22 * curve_amt),
        base_pt + td * (0.70 * length_mm) + cv * (0.62 * curve_amt),
        base_pt + td * length_mm + cv * curve_amt,
    ]
    # Anatomical tooth taper: sturdy slightly-tapered root -> full crown belly -> swift razor curve to FDM tip!
    ctrl_rads = [
        base_r * 0.94,
        base_r * 1.04,
        base_r * 0.88,
        base_r * 0.48,
        tip_r,
    ]

    pts, rads = resample_cubic_curve(ctrl_pts, ctrl_rads, n_samples=spec.n_samples)
    ths = np.linspace(0.0, 2.0 * math.pi, spec.n_circ, endpoint=False)
    rng = np.random.default_rng(spec.seed)
    flute_phase = float(rng.uniform(0.0, 2.0 * math.pi))

    # Parallel-transport Bishop frame initialized with `B = jt` (anterior/posterior cutting edge axis!)
    b_prev = jt.copy()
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
            _, B, N = basis_from_vec(T)
        else:
            B /= bl
            N = np.cross(T, B)
            N /= max(1e-12, float(np.linalg.norm(N)))
        b_prev = B

        r_base = float(rads[i])
        rs = np.full(spec.n_circ, max(0.30, r_base), dtype=np.float64)

        # 1. Cementoenamel junction (CEJ): subtle anatomical gum-neck pinch + enamel collar swell!
        crown_env = min(1.0, max(0.0, (s - spec.cej_s * 0.75) / 0.14))
        tip_fade = min(1.0, (1.0 - s) / 0.10)
        if spec.cej_pinch_amp > 0.0:
            pinch = math.exp(-((s - spec.cej_s * 0.90) / 0.075) ** 2)
            rs *= (1.0 - spec.cej_pinch_amp * pinch)
        if spec.cej_collar_amp > 0.0:
            swell = math.exp(-((s - (spec.cej_s + 0.08)) / 0.095) ** 2)
            rs *= (1.0 + spec.cej_collar_amp * swell)

        # 2. Anterior & Posterior Cutting Carinae (blade keels aligned with `B` -> ths = 0 and pi!)
        if spec.carina_strength > 0.0:
            carina = (np.abs(np.cos(ths)) ** spec.carina_sharpness) * spec.carina_strength * crown_env * (0.45 + 0.55 * tip_fade)
            if spec.serration_count > 0 and spec.serration_depth > 0.0 and s > spec.cej_s + 0.05 and s < 0.94:
                # Subtle micro-serrated sawtooth notches along cutting carinae!
                s_ser = (s - spec.cej_s) / max(0.05, 0.94 - spec.cej_s)
                saw = 0.5 + 0.5 * math.sin(2.0 * math.pi * spec.serration_count * s_ser)
                carina *= (1.0 - spec.serration_depth * saw)
            rs *= (1.0 + carina)

        # 3. Lingual Concavity Scoop (for spatulate front dragon incisors: inward face = sin(ths) > 0)
        if spec.lingual_scoop > 0.0:
            scoop = (np.maximum(0.0, np.sin(ths)) ** 2.2) * spec.lingual_scoop * crown_env * tip_fade
            rs *= (1.0 - scoop)

        # 4. Anterior Venom Channel Groove (for venom_fang)
        if spec.venom_groove_depth > 0.0:
            groove = (np.maximum(0.0, -np.sin(ths)) ** 10.0) * spec.venom_groove_depth * crown_env * tip_fade
            rs *= (1.0 - groove)

        # 5. Subtle Longitudinal Enamel Fluting (catches light & dry-brush along crown length!)
        if spec.flute_count > 0 and spec.flute_amp_mm > 0.0:
            flute = np.cos(float(spec.flute_count) * ths + flute_phase) * 0.5 + 0.5 * np.sin(float(spec.flute_count * 2 - 1) * ths)
            rs += spec.flute_amp_mm * flute * crown_env * tip_fade * min(1.0, r_base / 2.2)

        rs = np.maximum(float(spec.min_tip_radius_mm) * 0.55 if s > 0.92 else 0.30, rs)
        ring = (
            pts[i][None, :]
            + (rs * np.cos(ths))[:, None] * B[None, :]
            + (rs * spec.oval_ratio * np.sin(ths))[:, None] * N[None, :]
        )
        rings.append(ring)

    # Add 3 smooth hemispherical bullet-dome tip rings so FDM-safe >= 1.36 mm tips look
    # like glossy rounded predator ivory tips — NEVER flat-chopped pencil cylinders!
    tip_T = pts[-1] - pts[-2]
    tip_T /= max(1e-12, float(np.linalg.norm(tip_T)))
    last_ring = rings[-1]
    last_ctr = pts[-1]
    radial_vecs = last_ring - last_ctr[None, :]
    dome_r = max(0.45, float(spec.min_tip_radius_mm))
    for frac_ang in (0.35, 0.72, 0.94):
        phi = frac_ang * (0.5 * math.pi)
        c_scale = math.cos(phi)
        s_adv = math.sin(phi) * dome_r * 1.15
        rings.append((last_ctr + tip_T * s_adv)[None, :] + radial_vecs * max(0.08, c_scale))

    return dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


def build_alveolar_socket(
    base_pt: Sequence[float],
    tip_dir: Sequence[float],
    outward_dir: Sequence[float],
    base_r: float,
    root_juga_len_mm: float = 7.5,
    embed_mm: float = 4.5,
    name: str = "alveolar_socket",
) -> mf.Manifold:
    """
    Build a sculpted scalloped bony alveolar gum-socket collar + raised vertical bone
    root-bulge (`alveolar juga`) flowing organically back into the maxilla/mandible!
    """
    p0 = np.asarray(base_pt, dtype=np.float64)
    td = np.asarray(tip_dir, dtype=np.float64)
    td /= max(1e-9, float(np.linalg.norm(td)))
    od = np.asarray(outward_dir, dtype=np.float64)
    od = od - np.dot(od, td) * td
    if float(np.linalg.norm(od)) < 1e-5:
        _, od, _ = basis_from_vec(td)
    else:
        od /= float(np.linalg.norm(od))

    # 1. Rolled bony gum cuff hugging tooth entry
    c_pts = [
        p0 - td * embed_mm,
        p0 - td * (embed_mm * 0.35),
        p0 + td * (0.55 * base_r),
        p0 + td * (0.95 * base_r),
    ]
    c_rads = [base_r * 1.48, base_r * 1.42, base_r * 1.24, base_r * 0.88]
    pts, rads = resample_cubic_curve(c_pts, c_rads, n_samples=16)
    ths = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
    _, B, N = basis_from_vec(td)
    rings = [
        pts[i][None, :]
        + (rads[i] * (1.0 + 0.06 * np.cos(5.0 * ths)) * np.cos(ths))[:, None] * B[None, :]
        + (rads[i] * (1.0 + 0.06 * np.cos(5.0 * ths)) * np.sin(ths))[:, None] * N[None, :]
        for i in range(len(pts))
    ]
    collar = dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=f"{name}_cuff")

    if root_juga_len_mm <= 1.0:
        return collar

    # 2. Raised Alveolar Juga (anatomical root-ridge sweeping up into outer jawbone wall!)
    j_pts = [
        p0 + td * (0.25 * base_r) + od * (0.45 * base_r),
        p0 - td * (0.35 * root_juga_len_mm) + od * (0.55 * base_r),
        p0 - td * root_juga_len_mm + od * (0.12 * base_r),
    ]
    j_rads = [base_r * 0.92, base_r * 0.82, base_r * 0.36]
    jp, jr = resample_cubic_curve(j_pts, j_rads, n_samples=12)
    j_rings = [
        jp[i][None, :] + (jr[i] * np.cos(ths))[:, None] * B[None, :] + (jr[i] * np.sin(ths))[:, None] * N[None, :]
        for i in range(len(jp))
    ]
    juga = dg.loft_rings_manifold(j_rings, cap_ends=True, closed_loop=False, name=f"{name}_juga")
    return collar + juga


def build_sculpted_tooth(
    base_pt: Sequence[float],
    tip_dir: Sequence[float],
    length_mm: float = 16.0,
    base_r: float = 3.4,
    curve_dir: Optional[Sequence[float]] = None,
    curve_amt: float = 2.6,
    jaw_tangent: Optional[Sequence[float]] = None,
    outward_dir: Optional[Sequence[float]] = None,
    embed_mm: float = 4.8,
    spec: Optional[FangSpec] = None,
    preset: Optional[str] = None,
    add_socket: bool = True,
    root_juga_len_mm: float = 6.5,
    name: str = "sculpted_tooth",
) -> mf.Manifold:
    """
    Build a single museum-sculpted, FDM-durable tooth/fang/molar/tusk with anatomical
    cutting carinae, subtle enamel fluting, cementoenamel neck collar, optional multi-cusp
    carnassial tearing cuspules, and optional scalloped alveolar bone socket!
    """
    if spec is None:
        spec = FANG_PRESETS.get(preset or "dragon_saber_canine", FANG_PRESETS["dragon_saber_canine"])

    p0 = np.asarray(base_pt, dtype=np.float64)
    td = np.asarray(tip_dir, dtype=np.float64)
    td /= max(1e-9, float(np.linalg.norm(td)))
    cv = np.zeros(3) if curve_dir is None else np.asarray(curve_dir, dtype=np.float64)
    jt = np.array([0.0, 1.0, 0.0]) if jaw_tangent is None else np.asarray(jaw_tangent, dtype=np.float64)
    jt_o = jt - np.dot(jt, td) * td
    if float(np.linalg.norm(jt_o)) < 1e-5:
        _, jt_o, _ = basis_from_vec(td)
    else:
        jt_o /= float(np.linalg.norm(jt_o))

    parts: List[mf.Manifold] = [
        _build_single_cusp_loft(p0, td, jt_o, length_mm, base_r, cv, curve_amt, embed_mm, spec, name)
    ]

    # Multi-cusped Carnassial Cheek Molar accessory tearing cuspules!
    if spec.accessory_cusps >= 1:
        sub_spec = FangSpec(**spec.to_dict())
        sub_spec.accessory_cusps = 0
        sub_spec.n_samples = max(24, spec.n_samples - 10)
        sub_spec.n_circ = max(28, spec.n_circ - 8)
        offsets = [1.0] if spec.accessory_cusps == 1 else [-0.88, 1.0]
        for ci, sgn in enumerate(offsets):
            c_base = p0 + jt_o * (sgn * base_r * spec.cusp_offset_mult)
            c_dir = td + jt_o * (0.14 * sgn)
            c_len = length_mm * (spec.cusp_height_frac if sgn > 0 else spec.cusp_height_frac * 0.84)
            c_rad = base_r * (0.64 if sgn > 0 else 0.56)
            parts.append(
                _build_single_cusp_loft(
                    c_base, c_dir, jt_o, c_len, c_rad, cv, curve_amt * 0.55, embed_mm * 0.85, sub_spec, f"{name}_c{ci}"
                )
            )

    if add_socket:
        od = (-cv if float(np.linalg.norm(cv)) > 1e-5 else np.cross(jt_o, td)) if outward_dir is None else outward_dir
        parts.append(
            build_alveolar_socket(
                p0, td, od, base_r=base_r, root_juga_len_mm=root_juga_len_mm, embed_mm=embed_mm, name=f"{name}_sock"
            )
        )

    return mf.Manifold.batch_boolean(parts, mf.OpType.Add) if len(parts) > 1 else parts[0]


@dataclass
class ToothStation:
    """Explicit tooth placement specification along a curved 3D jaw arch."""
    u: float                          # Normalized position [0..1] along half-arch (0=midline, 1=rear)
    preset: str                       # "dragon_incisor" | "dragon_saber_canine" | "dragon_carnassial_molar" | ...
    length_mm: float
    base_r: float
    curve_amt: float = 1.8
    pitch_out_deg: float = 0.0        # Slight outward/forward flare angle
    add_socket: bool = True
    root_juga_len_mm: float = 5.5


def build_dental_arcade(
    half_arch_pts: Sequence[Sequence[float]],
    stations: Sequence[ToothStation],
    bite_sign: float = -1.0,          # -1.0 = UPPER jaw (teeth point -Z), +1.0 = LOWER jaw (teeth point +Z)
    embed_mm: float = 5.0,
    mirror_x: bool = True,
    seed: int = 17,
) -> mf.Manifold:
    """
    Build a full symmetrical 3D curved dental arcade along `half_arch_pts` (`+X` half-jaw
    from front midline to rear corner) with automatic jaw-tangent carina alignment, inward
    predator recurve, scalloped alveolar sockets, and optional X=0 mirroring!
    """
    pts = np.asarray(half_arch_pts, dtype=np.float64)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    u_ctrl = np.concatenate([[0.0], np.cumsum(np.maximum(seg, 1e-4))])
    u_ctrl /= max(1e-6, u_ctrl[-1])
    bc = "not-a-knot" if len(pts) >= 4 else "natural"
    cs_x = CubicSpline(u_ctrl, pts[:, 0], bc_type=bc)
    cs_y = CubicSpline(u_ctrl, pts[:, 1], bc_type=bc)
    cs_z = CubicSpline(u_ctrl, pts[:, 2], bc_type=bc)

    parts: List[mf.Manifold] = []
    for idx, st in enumerate(stations):
        u = float(np.clip(st.u, 0.0, 1.0))
        p = np.array([float(cs_x(u)), float(cs_y(u)), float(cs_z(u))], dtype=np.float64)
        # Analytical jaw-arch tangent for razor-aligned anterior/posterior cutting carinae!
        jt = np.array([float(cs_x(u, 1)), float(cs_y(u, 1)), float(cs_z(u, 1))], dtype=np.float64)
        jt /= max(1e-9, float(np.linalg.norm(jt)))

        # Outward horizontal normal pointing away from the mouth interior (for alveolar juga & recurve!)
        # For `+X` half-arch moving front (-Y) -> back (+Y) & out (+X): outward normal is `(jt_y, -jt_x, 0)`!
        out_n = np.array([jt[1], -jt[0], 0.0], dtype=np.float64)
        if float(np.linalg.norm(out_n)) < 1e-5:
            out_n = np.array([0.0, -1.0, 0.0], dtype=np.float64)
        else:
            out_n /= float(np.linalg.norm(out_n))

        # Natural predator tooth direction & inward-backward recurve into the roaring mouth!
        rad_out = math.radians(float(st.pitch_out_deg))
        tip_dir = np.array([0.0, 0.0, float(bite_sign)], dtype=np.float64) + out_n * math.sin(rad_out)
        # Recurve gently backward (+Y) and slightly inward (-out_n) so prey cannot escape!
        curve_dir = np.array([0.0, 0.85, 0.0], dtype=np.float64) - 0.35 * out_n

        sp = FangSpec(**FANG_PRESETS[st.preset].to_dict())
        sp.seed = seed + idx * 13
        tooth = build_sculpted_tooth(
            base_pt=p,
            tip_dir=tip_dir,
            length_mm=st.length_mm,
            base_r=st.base_r,
            curve_dir=curve_dir,
            curve_amt=st.curve_amt,
            jaw_tangent=jt,
            outward_dir=out_n,
            embed_mm=embed_mm,
            spec=sp,
            add_socket=st.add_socket,
            root_juga_len_mm=st.root_juga_len_mm,
            name=f"tooth_{idx}_{st.preset}",
        )
        parts.append(tooth)
        if mirror_x and abs(p[0]) > 0.5:
            parts.append(mirror_x_manifold(tooth))

    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def replace_neural_teeth_with_fang_forge(
    skull_solid: mf.Manifold,
    tooth_trim_cutters: Sequence[mf.Manifold],
    dental_arcades: Sequence[mf.Manifold],
    fillet_iters: int = 2,
    concave_deg: float = 28.0,
) -> mf.Manifold:
    """
    Hybrid Dental CAD Surgery:
      Cleanly trims soft/merged neural AI teeth along curved jaw rims via `tooth_trim_cutters`,
      fuses razor-crisp interlocking `Fang Forge` dental arcades + scalloped alveolar sockets,
      and fillets the concave gum-root seams into a guaranteed `0/0/0/1` watertight Manifold!
    """
    res = skull_solid
    if tooth_trim_cutters:
        cut_all = mf.Manifold.batch_boolean(list(tooth_trim_cutters), mf.OpType.Add)
        res = res - cut_all
        comps = res.decompose()
        if len(comps) > 1:
            res = max(comps, key=lambda c: c.volume())
    if dental_arcades:
        add_all = mf.Manifold.batch_boolean(list(dental_arcades), mf.OpType.Add)
        res = res + add_all
        comps = res.decompose()
        if len(comps) > 1:
            res = max(comps, key=lambda c: c.volume())
    if fillet_iters > 0:
        res = apply_concave_junction_fillet(res, concave_deg=concave_deg, taubin_iters=fillet_iters)
    return res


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
    """
    Canonical curved conical dragon fang with optional raised alveolar bone socket collar
    (consolidated from `horn_forge.py` into `fang_forge.py`).
    """
    from cosplaydad.cad.parts.horn_forge import build_sculpted_horn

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

    c_pts = [
        p0 - td * (embed_mm * 0.95),
        p0 - td * (embed_mm * 0.35),
        p0 + td * (0.09 * length_mm),
        p0 + td * (0.17 * length_mm),
    ]
    c_rads = [base_r * 1.48, base_r * 1.38, base_r * 1.24, base_r * 0.90]
    collar = build_sculpted_horn(c_pts, c_rads, preset="curved_fang", name=f"{name}_alveolus")
    return fang + collar


def build_analytical_fang(
    base_pt: Sequence[float],
    tip_dir: Sequence[float],
    length_mm: float = 9.0,
    base_r: float = 1.9,
    curve_dir: Optional[Sequence[float]] = None,
    curve_amt: float = 1.8,
    segs: int = 10,
) -> mf.Manifold:
    """
    Lightweight razor-crisp analytical curved canine fang / claw talon for post-SDF overlays
    (consolidated from `organic_sculpt.py` into `fang_forge.py`).
    """
    from cosplaydad.cad.parts.organic_sculpt import sweep_ribbed_tapered_tube

    p0 = np.asarray(base_pt, dtype=np.float64)
    td = np.asarray(tip_dir, dtype=np.float64)
    td /= max(1e-9, float(np.linalg.norm(td)))
    if curve_dir is None:
        cv = np.array([0.0, 0.0, 0.0])
    else:
        cv = np.asarray(curve_dir, dtype=np.float64)
        cv /= max(1e-9, float(np.linalg.norm(cv)))
    pts = [
        p0 - td * 1.8,
        p0 + td * (0.35 * length_mm) + cv * (0.25 * curve_amt),
        p0 + td * (0.72 * length_mm) + cv * (0.65 * curve_amt),
        p0 + td * length_mm + cv * curve_amt,
    ]
    rads = [base_r * 1.05, base_r * 0.78, base_r * 0.42, 0.22]
    return sweep_ribbed_tapered_tube(pts, rads, n_samples=10, n_circ=segs, name="analytical_fang")

