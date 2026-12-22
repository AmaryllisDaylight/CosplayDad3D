"""
Parametric 3D Anatomical Creature Skull Forge (`cosplaydad/cad/parts/skull_forge.py`)
=====================================================================================
Permanent Foundry SDK engine for building museum-grade, 100% programmatic, watertight
3D dark-fantasy / creature skulls (Dragons, Wyverns, Demons, Gargoyles, Liches) from
true 3D anatomical osteology — ZERO 2.5D extrusion plaques, ZERO visual-hull smears,
ZERO dolphin/marshmallow snoots, and ZERO corroded-coral luminance noise!

V2 (`R14_PredatorSculpt`) Anatomical Architecture:
  1. **True Stepped Dragon Cranial Profile (`add_anatomical_loft_sdf`):**
     High domed parietal/occipital cranium -> deep furrowed forehead saddle dip ->
     sharp overhanging V-brow -> straight flat-topped angular nasal bridge -> squared
     raised premaxilla tip clear above the front incisors -> smooth rounded-angular
     occipital descent into nuchal crest & TMJ (zero flat shelf or voxel clip!).
  2. **Large Deep Piriform (Inverted-Teardrop) Nasal Apertures + Thin Recessed Septum:**
     True paired teardrop nostril cavities carved cleanly through the actual anterior
     snout surface, separated by a crisp narrow recessed vertical nasal bone septum.
  3. **Razor-Sharp Angry V-Brows + Gaunt Angular Cheekbones + Lit 3D Eye Orbits:**
     Steep inward-dipping supraorbital V-brow plates with brow-corner hornlets overhanging
     deep, fiercely framed almond/triangular eye sockets (readable from ALL 4 views!),
     plus sharp flaring zygomatic crests over gaunt sub-orbital & temporal hollows.
  4. **Swept-Back Shark-Fin Dorsal Crest Spines + High-Frequency Print-Readable Osteology:**
     4 crisp backward-swept dorsal sagittal spines along a sharp midline keel, plus
     1.5 mm print-readable meandering zigzag cranial sutures (sagittal, coronal,
     naso-maxillary, zygomatic, parietal-occipital), radiating brow stress furrows,
     scalloped alveolar tooth-root ripples, and subtle anatomical nutrient foramina!
  5. **Tall Muscular Roaring Mandible (`~40°` Gape) + Rear Gonion Flange + 34 Stout Fangs:**
     Heavy sculpted jawbone with angular V-chin boss, recessed lateral masseter fossa,
     broad ascending ramus meeting a true TMJ hinge, sweeping rear gonion horn/flange,
     and 34 thick FDM-durable curved oval-conical predator fangs (hero canines, bold
     exposed incisors, graduated chunky molars) seated in raised alveolar sockets!
  6. **Seamless Flared Volcano Horn-Socket Bosses + Splayed 3-Tier Shingled `Horn Forge`:**
     Zero exposed diagonal pipe struts! Radially flared craggy volcano-like cranial bone
     bosses smoothly fused into the sloped skull crests, launching Tier 1 J-curve crown
     lyre horns, outward-splayed Tier 2 cheek sabre horns, and horizontal-swept Tier 3
     temporal horns with crisp inter-socket breathing room!
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline

from cosplaydad.cad.parts.horn_forge import (
    HORN_PRESETS,
    HornSpec,
    build_curved_dragon_fang,
    build_horn_socket_boss,
    build_sculpted_horn,
    mirror_x_manifold,
)
from cosplaydad.cad.parts.ortho_sculpt import (
    SculptVolume,
    _smax,
    _smin,
    apply_concave_junction_fillet,
)


@dataclass
class DragonSkullForgeSpec:
    # High-resolution isotropic voxel & extraction grid (preserves crisp crests & sutures!)
    voxel_mm: float = 0.78
    level_set_edge_mm: float = 0.86

    # Macro 3D anatomical proportions (mm: X=width, -Y=snout front, +Y=occiput back, +Z=up)
    snout_length_scale: float = 1.00
    cranium_width_scale: float = 1.00
    jaw_gape_scale: float = 1.00
    brow_fury_scale: float = 1.00
    orbit_size_scale: float = 1.00
    fang_scale: float = 1.00

    # High-frequency osteology & crisp-edge-preserving bilateral polish
    suture_depth_mm: float = 1.55
    bilateral_normal_iters: int = 2
    bilateral_vertex_iters: int = 4
    bilateral_sigma_s_mm: float = 1.15
    bilateral_sigma_n: float = 0.19      # Strict dihedral lock (~11°): polishes flats, LOCKS crisp bone crests & sutures!
    concave_fillet_iters: int = 2

    # 3-Tier Horn Forge sizing
    upper_horn_base_r: float = 18.0
    mid_horn_base_r: float = 11.8
    low_horn_base_r: float = 7.6
    horn_y_sweep_scale: float = 1.00
    final_max_tris: int = 460_000

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def add_anatomical_loft_sdf(
    vol: SculptVolume,
    stations_yz: Sequence[Tuple[float, float]],
    half_widths: Sequence[float],
    heights_up: Sequence[float],
    heights_down: Sequence[float],
    roof_peaks: Sequence[float],
    cheek_pinches: Sequence[float],
    flat_top_fracs: Optional[Sequence[float]] = None,
    n_dense: int = 110,
    blend_k: float = 5.0,
) -> None:
    """
    Evaluate a continuous, bilaterally symmetric 3D anatomical loft SDF along a curved
    sagittal spine `(y(s), z(s))` with sculpted non-circular cross-sections:
      - `roof_peaks > 0`: sharp arched gothic crown or angular ridge crest
      - `cheek_pinches > 0`: sleek gaunt upward taper toward the nasal bridge
      - `flat_top_fracs > 0`: subtle planar top bevel on the nasal bridge (kills dolphin dome!)
    """
    pts = np.asarray(stations_yz, dtype=np.float64)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    u = np.concatenate([[0.0], np.cumsum(np.maximum(seg, 1e-4))])
    u /= max(1e-6, u[-1])
    u_d = np.linspace(0.0, 1.0, n_dense)

    bc = "not-a-knot" if len(pts) >= 4 else "natural"
    cy = CubicSpline(u, pts[:, 0], bc_type=bc)(u_d).astype(np.float32)
    cz = CubicSpline(u, pts[:, 1], bc_type=bc)(u_d).astype(np.float32)
    hw = np.maximum(2.0, CubicSpline(u, half_widths, bc_type=bc)(u_d)).astype(np.float32)
    hu = np.maximum(2.0, CubicSpline(u, heights_up, bc_type=bc)(u_d)).astype(np.float32)
    hd = np.maximum(2.0, CubicSpline(u, heights_down, bc_type=bc)(u_d)).astype(np.float32)
    pk = np.clip(CubicSpline(u, roof_peaks, bc_type=bc)(u_d), 0.0, 0.85).astype(np.float32)
    cp = np.clip(CubicSpline(u, cheek_pinches, bc_type=bc)(u_d), -0.35, 0.68).astype(np.float32)
    ft = (
        np.clip(CubicSpline(u, flat_top_fracs, bc_type=bc)(u_d), 0.0, 0.45).astype(np.float32)
        if flat_top_fracs is not None
        else np.zeros(n_dense, dtype=np.float32)
    )

    ty = np.gradient(cy)
    tz = np.gradient(cz)
    tl = np.maximum(1e-6, np.sqrt(ty * ty + tz * tz))
    ty /= tl
    tz /= tl
    ny_u = -tz
    nz_u = ty

    YY, ZZ = np.meshgrid(vol.ys, vol.zs, indexing="ij")
    dy_all = YY[:, :, None] - cy[None, None, :]
    dz_all = ZZ[:, :, None] - cz[None, None, :]
    d2_all = dy_all * dy_all + dz_all * dz_all
    best = np.argmin(d2_all, axis=2)

    ii = np.arange(len(vol.ys))[:, None]
    kk = np.arange(len(vol.zs))[None, :]
    dy = dy_all[ii, kk, best]
    dz = dz_all[ii, kk, best]

    dn = dy * ny_u[best] + dz * nz_u[best]
    dt = dy * ty[best] + dz * tz[best]
    end_dt = np.where((best == 0) & (dt < 0.0), -dt, np.where((best == n_dense - 1) & (dt > 0.0), dt, 0.0))

    hw_g, hu_g, hd_g, pk_g, cp_g, ft_g = hw[best], hu[best], hd[best], pk[best], cp[best], ft[best]
    h_loc = np.where(dn >= 0.0, hu_g, hd_g)
    v_n = dn / np.maximum(1.5, h_loc)

    # Subtle angular flat-bevel side flattening on nasal bridge (`p` super-ellipse exponent)
    w_eff = np.maximum(2.0, hw_g * (1.0 - cp_g * np.clip(v_n, -0.30, 1.0)))

    AX = np.abs(vol.xs)[:, None, None]
    u_x = AX / w_eff[None, :, :]
    roof_lift = pk_g[None, :, :] * np.exp(-4.2 * u_x * u_x) * (dn[None, :, :] > -1.5)
    v_eff = dn[None, :, :] / np.maximum(1.5, h_loc[None, :, :] * (1.0 + roof_lift))
    # Cap ends much tighter on front snout (`0.38`) so premaxilla tip is sculpted & squared, NOT a droopy balloon!
    cap_scale = np.where(best == 0, 0.34 * (hw_g + hu_g), 0.56 * (hw_g + hu_g))
    cap_n = end_dt[None, :, :] / np.maximum(2.5, cap_scale)[None, :, :]

    # Crisp angular-faceted super-elliptical bone cross-section where `flat_top_fracs > 0`
    r_iso = np.sqrt(u_x * u_x + v_eff * v_eff + cap_n * cap_n)
    # Apply gentle flat-bevel plane clip on nasal bridge dorsal roof for sharp dragon osteology!
    plane_top = (dn[None, :, :] - h_loc[None, :, :] * (1.02 - 0.18 * ft_g[None, :, :]))
    scale_mm = np.minimum(w_eff, h_loc)[None, :, :]
    sdf_loft = ((r_iso - 1.0) * scale_mm).astype(np.float32)
    if float(ft.max()) > 0.01:
        # Smooth planar bevel strictly where `ft_g > 0` & dorsal side (`dn > 0`)
        bevel_clip = np.where(ft_g[None, :, :] > 0.02, plane_top, -50.0).astype(np.float32)
        sdf_loft = _smax(sdf_loft, bevel_clip, 2.8)

    vol.sdf = _smin(vol.sdf, sdf_loft, blend_k)


def _carve_branching_organic_suture(
    vol: SculptVolume,
    ctrl_3d: Sequence[Tuple[float, float, float]],
    depth_mm: float = 1.50,
    half_width_mm: float = 1.25,
    mirror_x: bool = True,
    meander_mm: float = 2.0,
    seed: int = 17,
) -> None:
    """
    Carve a print-readable, domain-warped, zigzag meandering cranial suture directly
    onto the outer 3D bone surface (works on Forehead, Nasal Bridge, Cheeks, & Occiput!).
    """
    rng = np.random.default_rng(seed)
    pts = np.asarray(ctrl_3d, dtype=np.float64)
    dense: List[np.ndarray] = []
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        L = float(np.linalg.norm(p1 - p0))
        steps = max(4, int(math.ceil(L / 1.9)))
        t = (p1 - p0) / max(1e-6, L)
        ref = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < 0.8 else np.array([1.0, 0.0, 0.0])
        b1 = np.cross(t, ref)
        b1 /= max(1e-6, float(np.linalg.norm(b1)))
        b2 = np.cross(t, b1)
        ph1, ph2 = rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)
        for j in range(steps):
            u = j / float(steps)
            env = math.sin(math.pi * u) ** 0.65
            # Crisp anatomical zigzag cranial suture teeth!
            zig = (1.0 if (j % 2 == 0) else -1.0) * 0.42
            w1 = (
                0.55 * math.sin(u * 13.0 + ph1)
                + 0.35 * math.cos(u * 29.0 + ph2)
                + zig
            ) * meander_mm * env
            w2 = (0.28 * math.cos(u * 17.0 + ph2)) * meander_mm * env
            dense.append(p0 + u * (p1 - p0) + b1 * w1 + b2 * w2)
    dense.append(pts[-1])

    surf_pts: List[Tuple[float, float, float]] = []
    xs, ys, zs = vol.xs, vol.ys, vol.zs
    nx, ny, nz = len(xs), len(ys), len(zs)
    for pt in dense:
        cur = pt.copy()
        for _ in range(5):
            ix = int(np.clip(np.argmin(np.abs(xs - cur[0])), 1, nx - 2))
            iy = int(np.clip(np.argmin(np.abs(ys - cur[1])), 1, ny - 2))
            iz = int(np.clip(np.argmin(np.abs(zs - cur[2])), 1, nz - 2))
            val = float(vol.sdf[ix, iy, iz])
            g = np.array([
                vol.sdf[ix + 1, iy, iz] - vol.sdf[ix - 1, iy, iz],
                vol.sdf[ix, iy + 1, iz] - vol.sdf[ix, iy - 1, iz],
                vol.sdf[ix, iy, iz + 1] - vol.sdf[ix, iy, iz - 1],
            ], dtype=np.float64) / (2.0 * vol.voxel_mm)
            gn = float(np.linalg.norm(g))
            if gn < 1e-4:
                break
            g /= gn
            cur -= g * np.clip(val, -8.0, 8.0)

        ix = int(np.clip(np.argmin(np.abs(xs - cur[0])), 1, nx - 2))
        iy = int(np.clip(np.argmin(np.abs(ys - cur[1])), 1, ny - 2))
        iz = int(np.clip(np.argmin(np.abs(zs - cur[2])), 1, nz - 2))
        g = np.array([
            vol.sdf[ix + 1, iy, iz] - vol.sdf[ix - 1, iy, iz],
            vol.sdf[ix, iy + 1, iz] - vol.sdf[ix, iy - 1, iz],
            vol.sdf[ix, iy, iz + 1] - vol.sdf[ix, iy, iz - 1],
        ], dtype=np.float64)
        gn = float(np.linalg.norm(g))
        if gn > 1e-4:
            g /= gn
            # Center carving capsule slightly outside surface so crisp V-groove bites `depth_mm` deep!
            p_carve = cur + g * max(-0.35, half_width_mm - depth_mm)
            surf_pts.append((float(p_carve[0]), float(p_carve[1]), float(p_carve[2])))

    if len(surf_pts) >= 2:
        rads = [half_width_mm] * len(surf_pts)
        rads[0] *= 0.50
        rads[-1] *= 0.50
        vol.carve_polyline(surf_pts, rads, blend_k=0.35, mirror_x=mirror_x)


def _carve_surface_foramen(
    vol: SculptVolume,
    pt_3d: Tuple[float, float, float],
    radius_mm: float = 1.9,
    depth_mm: float = 1.8,
    mirror_x: bool = True,
) -> None:
    """Carve a crisp anatomical nutrient foramen (bone pore) projected onto the outer skull surface."""
    xs, ys, zs = vol.xs, vol.ys, vol.zs
    nx, ny, nz = len(xs), len(ys), len(zs)
    cur = np.asarray(pt_3d, dtype=np.float64)
    for _ in range(4):
        ix = int(np.clip(np.argmin(np.abs(xs - cur[0])), 1, nx - 2))
        iy = int(np.clip(np.argmin(np.abs(ys - cur[1])), 1, ny - 2))
        iz = int(np.clip(np.argmin(np.abs(zs - cur[2])), 1, nz - 2))
        val = float(vol.sdf[ix, iy, iz])
        g = np.array([
            vol.sdf[ix + 1, iy, iz] - vol.sdf[ix - 1, iy, iz],
            vol.sdf[ix, iy + 1, iz] - vol.sdf[ix, iy - 1, iz],
            vol.sdf[ix, iy, iz + 1] - vol.sdf[ix, iy, iz - 1],
        ], dtype=np.float64) / (2.0 * vol.voxel_mm)
        gn = float(np.linalg.norm(g))
        if gn < 1e-4:
            break
        cur -= (g / gn) * np.clip(val, -8.0, 8.0)

    ix = int(np.clip(np.argmin(np.abs(xs - cur[0])), 1, nx - 2))
    iy = int(np.clip(np.argmin(np.abs(ys - cur[1])), 1, ny - 2))
    iz = int(np.clip(np.argmin(np.abs(zs - cur[2])), 1, nz - 2))
    g = np.array([
        vol.sdf[ix + 1, iy, iz] - vol.sdf[ix - 1, iy, iz],
        vol.sdf[ix, iy + 1, iz] - vol.sdf[ix, iy - 1, iz],
        vol.sdf[ix, iy, iz + 1] - vol.sdf[ix, iy, iz - 1],
    ], dtype=np.float64)
    gn = float(np.linalg.norm(g))
    if gn > 1e-4:
        g /= gn
        p_out = cur + g * 1.4
        p_in = cur - g * depth_mm
        vol.carve_capsule(p_out, p_in, radius_mm * 1.05, radius_mm * 0.55, blend_k=0.45, mirror_x=mirror_x)


def _sample_arch_curve(ctrl_pts: Sequence[Tuple[float, float, float]], u_vals: Sequence[float]) -> np.ndarray:
    pts = np.asarray(ctrl_pts, dtype=np.float64)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    u = np.concatenate([[0.0], np.cumsum(np.maximum(seg, 1e-4))])
    u /= max(1e-6, u[-1])
    bc = "not-a-knot" if len(pts) >= 4 else "natural"
    cs_x = CubicSpline(u, pts[:, 0], bc_type=bc)
    cs_y = CubicSpline(u, pts[:, 1], bc_type=bc)
    cs_z = CubicSpline(u, pts[:, 2], bc_type=bc)
    uv = np.asarray(u_vals, dtype=np.float64)
    return np.column_stack([cs_x(uv), cs_y(uv), cs_z(uv)])


def build_dragon_skull_forge(spec: Optional[DragonSkullForgeSpec] = None) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Build a complete, 100% programmatic, museum-sculpted, watertight 3D Dark-Fantasy
    Dragon Skull (`V2 PredatorSculpt` architecture):
      - Stepped predatory dragon profile (high crown -> forehead saddle -> flat-topped angular
        nasal bridge -> squared elevated premaxilla tip -> smooth rounded-angular occipital descent!)
      - HUGE deep paired piriform (teardrop) nasal apertures + crisp recessed vertical septum
      - Razor-sharp inward-dipping V-brows + brow hornlets + gaunt angular cheekbones
      - 4 bold swept-back shark-fin dorsal sagittal spines + print-readable zigzag cranial sutures
      - Tall muscular roaring mandible (~40° gape) + broad ascending ramus + rear gonion flange
      - 34 stout FDM-durable curved predator fangs in scalloped alveolar bone sockets
      - Seamless radially-flared volcano cranial horn bosses + splayed 3-tier shingled Horn Forge!
    """
    p = spec or DragonSkullForgeSpec()
    sl = float(p.snout_length_scale)
    cw = float(p.cranium_width_scale)
    jg = float(p.jaw_gape_scale)
    bf = float(p.brow_fury_scale)
    os_ = float(p.orbit_size_scale)

    # Generous symmetric 3D SDF bounding volume (ZERO occiput clipping at +Y!)
    vox = float(p.voxel_mm)
    xs = np.arange(-70.0 * cw, 70.0 * cw + 0.5 * vox, vox, dtype=np.float32)
    ys = np.arange(-96.0 * sl, 96.0 + 0.5 * vox, vox, dtype=np.float32)
    zs = np.arange(-2.0, 168.0 + 0.5 * vox, vox, dtype=np.float32)
    sdf = np.full((len(xs), len(ys), len(zs)), 40.0, dtype=np.float32)
    vol = SculptVolume(xs=xs, ys=ys, zs=zs, sdf=sdf)

    # ==================================================================
    # 1. TRUE STEPPED PREDATORY DRAGON CRANIUM-TO-SNOUT LOFT!
    #    Kills the dolphin curve & buried nostrils!
    #    Squared elevated premaxilla tip (-78, 63) -> straight slim angular
    #    nasal bridge (-56, 78) -> CONCAVE forehead stop (-32, 95) ->
    #    high arched crown (+8, 120) -> seamless rounded-angular occiput (+60, 108)
    #    descending organically into nuchal crest & mastoid base (+44, 72)!
    # ==================================================================
    spine_yz = [
        (-77.5 * sl, 63.0),   # 0: Squared elevated premaxilla snout tip (clear ABOVE upper teeth!)
        (-65.0 * sl, 72.5),   # 1: Piriform nostril roof (slim angular dragon muzzle!)
        (-47.0 * sl, 84.0),   # 2: Straight slim angular nasal bridge
        (-28.0 * sl, 96.5),   # 3: Forehead/glabella stop (concave saddle before brow rise!)
        ( -4.0,      114.0),  # 4: High arched frontal/coronal crown
        ( 26.0,      118.0),  # 5: Parietal skull dome
        ( 54.0,      108.0),  # 6: Rounded spherical occipital braincase
        ( 52.0,       86.0),  # 7: Smooth organic nuchal descent (ZERO flat shelf!)
        ( 34.0,       73.0),  # 8: Mastoid / cranial base meeting TMJ cleanly!
    ]
    half_w = [12.5 * cw, 17.5 * cw, 22.0 * cw, 31.0 * cw, 38.5 * cw, 40.5 * cw, 36.5 * cw, 27.0 * cw, 22.0 * cw]
    h_up   = [ 9.5,      11.5,      12.5,      15.5,      23.5,      25.5,      24.5,      18.5,      12.0]
    h_dn   = [ 8.5,      12.5,      16.0,      21.0,      27.0,      30.0,      26.0,      17.0,      11.0]
    peaks  = [0.16,      0.24,      0.32,      0.22,      0.28,      0.14,      0.04,      0.00,      0.00]
    pinch  = [0.28,      0.44,      0.48,      0.34,      0.22,      0.10,      0.02,      0.00,      0.00]
    flats  = [0.30,      0.35,      0.38,      0.22,      0.08,      0.00,      0.00,      0.00,      0.00]

    add_anatomical_loft_sdf(
        vol,
        spine_yz,
        half_w,
        h_up,
        h_dn,
        peaks,
        pinch,
        flat_top_fracs=flats,
        n_dense=120,
        blend_k=4.5,
    )

    # Seamless full rounded-angular occipital vault + gentle nuchal crest ridge (ZERO abrupt undercut shelf!)
    vol.add_ellipsoid((0.0, 48.0, 108.0), (39.0 * cw, 31.0, 32.0), blend_k=10.5)
    vol.add_ellipsoid((0.0, 44.0, 86.0), (31.0 * cw, 25.0, 18.0), blend_k=9.5, pitch_deg=-18.0)

    # ==================================================================
    # 2. CURVED U-SHAPED UPPER MAXILLA ARCH + SCALLOPED ALVEOLAR SOCKET RIPPLES!
    #    Elevated cleanly at z=52..72 so ALL front & side upper fangs protrude boldly!
    # ==================================================================
    upper_jaw_ctrl = [
        ( 0.0,       -80.5 * sl, 55.5),   # Premaxilla incisor rim (elevated & clearly exposed!)
        (13.8 * cw,  -71.5 * sl, 54.0),   # Dominant upper canine buttress
        (23.5 * cw,  -50.0 * sl, 58.0),   # Mid maxilla molar arch
        (31.5 * cw,  -22.0 * sl, 64.0),   # Rear cheek maxilla
        (35.0 * cw,    9.0,      72.5),   # Jugal/TMJ transition
    ]
    upper_jaw_rads = [6.4, 7.6, 7.2, 7.0, 6.8]
    vol.add_ridge_polyline(
        upper_jaw_ctrl,
        upper_jaw_rads,
        blend_k=4.2,
        mirror_x=True,
        keel_axis=(0.35, -0.55, -0.75),
        keel_sharpen=0.22,
    )
    # Sculpted bold Canine Root Pillar & Fluted Alveolar Jugae sweeping up the snout flanks!
    vol.add_capsule(
        (13.8 * cw, -71.5 * sl, 53.5),
        (15.2 * cw, -61.0 * sl, 73.0),
        5.8,
        3.8,
        blend_k=3.2,
        mirror_x=True,
        keel_axis=(0.55, -0.82, 0.12),
        keel_sharpen=0.28,
    )
    # Scalloped alveolar root ribs above each upper tooth!
    up_u = [0.045, 0.12, 0.21, 0.31, 0.42, 0.53, 0.64, 0.75, 0.85]
    up_pts = _sample_arch_curve(upper_jaw_ctrl, up_u)
    for idx_j, pt in enumerate(up_pts):
        if idx_j == 2:
            continue
        r_jug = 3.2 if idx_j < 2 else (3.4 if idx_j < 5 else 2.8)
        vol.add_capsule(
            (float(pt[0]), float(pt[1]) - 0.5, float(pt[2]) - 1.5),
            (float(pt[0]) * 0.96, float(pt[1]) + 2.0, float(pt[2]) + 8.5),
            r_jug,
            r_jug * 0.48,
            blend_k=1.8,
            mirror_x=True,
        )

    # ==================================================================
    # 3. RAZOR-SHARP INWARD-DIPPING ANGRY V-BROW PLATES + BROW HORNLETS
    #    + GAUNT FLARING ZYGOMATIC CHEEKBONE ARCHES!
    # ==================================================================
    # Carve deep angry glabella frown valley right between the eyes & above nasal bridge FIRST!
    vol.carve_ellipsoid((0.0, -37.0 * sl, 102.0), (9.5 * cw, 16.0, 12.0), blend_k=4.0, pitch_deg=35.0)

    # Sharp, heavy, menacing inward-dipping supraorbital V-brow crests!
    vol.add_ridge_polyline(
        [
            ( 6.8 * cw, -44.0 * sl, 92.5),               # Low fierce inner frown corner!
            (16.5 * cw, -36.5 * sl, 104.0 + 2.0 * bf),   # Steep diagonal brow overhang
            (31.5 * cw, -18.5 * sl, 114.5 + 3.0 * bf),   # High aggressive brow peak
            (43.5 * cw,   4.0,      113.5),              # Sweeping post-orbital brow sweep
        ],
        [5.6 * bf, 7.6 * bf, 7.8 * bf, 6.6 * bf],
        blend_k=2.8,
        mirror_x=True,
        keel_axis=(0.35, -0.70, 0.62),
        keel_sharpen=0.45,
    )
    # Sharp lacrimal ridge framing the front-inner corner of each eye socket (kills soft surprised look!)
    vol.add_capsule(
        ( 9.5 * cw, -45.5 * sl, 92.0),
        (17.5 * cw, -43.0 * sl, 81.5),
        4.6,
        4.2,
        blend_k=2.4,
        mirror_x=True,
        keel_axis=(0.4, -0.9, 0.1),
        keel_sharpen=0.35,
    )
    # Prominent fierce dorsal brow-corner osteoderm hornlets (matching BOTH Front & Side concepts!)
    vol.add_capsule(
        (26.5 * cw, -19.0 * sl, 114.5),
        (42.5 * cw,  -5.0 * sl, 125.0),
        5.6,
        1.5,
        blend_k=2.4,
        mirror_x=True,
        keel_axis=(0.35, -0.45, 0.82),
        keel_sharpen=0.40,
    )
    # Secondary inner forehead brow-boss ridge sweeping cleanly up toward crown horn boss!
    vol.add_capsule(
        (16.0 * cw, -24.0 * sl, 109.0),
        (27.0 * cw,   2.0,      127.0),
        6.2,
        7.5,
        blend_k=3.6,
        mirror_x=True,
        keel_axis=(0.25, -0.60, 0.76),
        keel_sharpen=0.32,
    )

    # Crisp angular Post-Orbital Bar framing the rear of the eye socket!
    vol.add_capsule(
        (37.5 * cw, -3.0, 108.5),
        (41.5 * cw,  3.5,  86.0),
        5.4,
        5.8,
        blend_k=2.8,
        mirror_x=True,
        keel_axis=(0.85, -0.45, 0.25),
        keel_sharpen=0.35,
    )

    # Gaunt, razor-crested C-shaped Zygomatic Cheekbone Arch sweeping back to TMJ!
    vol.add_ridge_polyline(
        [
            (18.0 * cw, -44.0 * sl, 80.5),
            (34.0 * cw, -25.0 * sl, 82.0),
            (46.5 * cw,  -1.0,      84.5),
            (44.5 * cw,  21.0,      86.0),
            (36.0 * cw,  34.0,      81.5),
        ],
        [5.2, 6.0, 6.6, 6.2, 6.4],
        blend_k=2.8,
        mirror_x=True,
        keel_axis=(0.82, -0.35, -0.45),
        keel_sharpen=0.42,
    )
    # Fierce outward-pointing Malar / Cheekbone Osteoderm Crests (exact Front silhouette flare!)
    vol.add_capsule(
        (36.0 * cw, -15.0, 82.0),
        (56.0 * cw,   5.0, 79.5),
        5.8,
        1.6,
        blend_k=2.4,
        mirror_x=True,
        keel_axis=(0.75, -0.25, -0.60),
        keel_sharpen=0.38,
    )

    # ==================================================================
    # 4. DEEP FIERCELY-FRAMED EYE ORBITS + GAUNT SUB-ORBITAL & TEMPORAL
    #    HOLLOWS! (ZERO smooth bean-hole pretzel, ZERO soft oval eyes!)
    # ==================================================================
    # Angled fierce almond/triangular eye socket sitting directly under the overhanging V-brow!
    # Forward-angled (`yaw = -30°`) so Front sees HUGE sinister eyes AND Side sees a bold angular orbit!
    vol.carve_ellipsoid(
        (26.5 * cw, -24.0 * sl, 94.0),
        (15.2 * os_, 20.5 * os_, 12.8 * os_),
        blend_k=2.4,
        yaw_deg=-30.0,
        pitch_deg=11.0,
        roll_deg=18.0,
        mirror_x=True,
    )
    # Deep sculpted rear-medial orbital wall dish (catches soft sculpted clay shadow gradient!)
    vol.carve_ellipsoid(
        (20.5 * cw, -11.0 * sl, 95.0),
        (10.5 * os_, 13.0 * os_, 10.2 * os_),
        blend_k=3.2,
        yaw_deg=-20.0,
        mirror_x=True,
    )
    # Sharp diagonal top-eyebrow overhang cut so the upper orbital rim forms an unmistakable ANGRY SCOWL!
    vol.carve_capsule(
        (13.5 * cw, -39.0 * sl, 91.0),
        (34.5 * cw, -14.0 * sl, 102.5),
        6.8 * os_,
        8.2 * os_,
        blend_k=2.2,
        mirror_x=True,
    )

    # Gaunt sculpted Sub-Orbital / Antorbital Concavity (skeletal cheek hollow, NOT a through-hole!)
    vol.carve_ellipsoid(
        (28.5 * cw, -46.0 * sl, 69.5),
        (8.8, 17.5, 6.2),
        blend_k=3.8,
        yaw_deg=-26.0,
        pitch_deg=14.0,
        mirror_x=True,
    )
    # Crisp angular Temporal Fossa tucked cleanly behind the post-orbital bar & above zygomatic arch!
    vol.carve_ellipsoid(
        (34.5 * cw, 14.0, 96.5),
        (7.5, 13.5, 8.8),
        blend_k=3.4,
        mirror_x=True,
    )

    # ==================================================================
    # 5. HUGE DEEP PAIRED PIRIFORM (TEARDROP) NOSTRIL APERTURES +
    #    CRISP NARROW RECESSED VERTICAL NASAL SEPTUM!!
    #    Dynamically pinned to the ACTUAL front snout surface so it NEVER buries!
    # ==================================================================
    yf_nose, _ = vol.query_surface_y_front_back(5.5 * cw, 67.0)
    # Carve unified recessed piriform nasal vestibule right through the anterior snout surface!
    vol.carve_ellipsoid(
        (0.0, yf_nose + 2.0, 67.5),
        (11.6 * cw, 11.5, 10.2),
        blend_k=1.8,
        pitch_deg=26.0,
    )
    # Two HUGE, unmistakable, deep inverted-teardrop nostril chambers plunging straight back into snout!
    # Bottom wide bulb `(±6.8, yf_nose - 5, 64.5)` sweeping UP & IN to narrow teardrop apex `(±4.2, yf_nose + 18, 76.5)`!
    vol.carve_capsule(
        (6.8 * cw, yf_nose - 6.0, 64.0),
        (4.2 * cw, yf_nose + 18.0, 76.0),
        5.2 * cw,
        2.6 * cw,
        blend_k=1.4,
        mirror_x=True,
    )
    vol.carve_ellipsoid(
        (6.6 * cw, yf_nose + 3.5, 66.5),
        (4.8 * cw, 10.5, 7.8),
        blend_k=1.4,
        yaw_deg=-12.0,
        roll_deg=-18.0,
        mirror_x=True,
    )
    # Crisp thin RECESSED vertical central nasal septum dividing the two dark teardrop nostrils!
    vol.add_capsule(
        (0.0, yf_nose + 2.8, 59.0),
        (0.0, yf_nose + 6.5, 76.5),
        1.65,
        2.05,
        blend_k=0.85,
    )
    # Crisp raised flared lateral nostril rim (premaxilla nasal wings framing the teardrop apertures!)
    vol.add_capsule(
        (11.0 * cw, yf_nose + 1.5, 61.5),
        ( 7.5 * cw, yf_nose + 11.0, 77.5),
        3.2,
        2.6,
        blend_k=1.8,
        mirror_x=True,
    )
    # Sharp flat-beveled dorsal nasal bridge keel sweeping straight up from nose tip to glabella!
    vol.add_ridge_polyline(
        [
            (0.0, yf_nose + 9.0, 76.5),
            (0.0, -52.0 * sl,    86.5),
            (0.0, -34.0 * sl,    96.5),
        ],
        [3.6, 4.4, 4.8],
        blend_k=2.4,
        keel_axis=(0.0, -0.58, 0.81),
        keel_sharpen=0.48,
    )

    # ==================================================================
    # 6. VAULTED HOLLOW 3D ORAL PALATE & DEEP THROAT CAVERN!
    # ==================================================================
    vol.carve_ellipsoid((0.0, -50.0 * sl, 45.0), (14.5 * cw, 31.0 * sl, 14.5), blend_k=3.0, pitch_deg=-10.0)
    vol.carve_ellipsoid((0.0, -16.0 * sl, 49.0), (22.0 * cw, 32.0 * sl, 18.0), blend_k=4.0, pitch_deg=-12.0)
    vol.carve_ellipsoid((0.0,  16.0,      56.0), (21.0 * cw, 22.0,      18.0), blend_k=4.5)

    # ==================================================================
    # 7. TALL MUSCULAR ROARING MANDIBLE (~40° GAPE!) + ANGULAR CHIN BOSS
    #    + BROAD ASCENDING RAMUS + SWEEPING REAR GONION FLANGE + TMJ HINGE!
    #    (Kills skinny wishbone wire jaw, spoon chin, and random mid-jaw tack!)
    # ==================================================================
    chin_y = -58.0 * sl
    chin_z = 8.5 + (1.0 - jg) * 5.0

    # Angular faceted V-shaped sculpted dragon chin symphysis (NOT a round spoon bulb!)
    vol.add_capsule(
        (0.0, chin_y + 10.0, chin_z + 9.0),
        (0.0, chin_y - 1.5,  chin_z + 1.5),
        7.5,
        4.6,
        blend_k=2.6,
        keel_axis=(0.0, -0.65, -0.76),
        keel_sharpen=0.45,
    )
    # Angular chin-corner mental bosses framing the front of the jaw
    vol.add_capsule(
        ( 4.5 * cw, chin_y + 1.5, chin_z + 5.5),
        (12.5 * cw, chin_y + 9.0, chin_z + 10.5),
        6.2,
        6.8,
        blend_k=2.8,
        mirror_x=True,
        keel_axis=(0.4, -0.5, -0.75),
        keel_sharpen=0.35,
    )

    # TALL HEAVY MUSCULAR MANDIBLE BODY (two stacked ridges creating a deep vertical jaw cross-section!)
    # Upper alveolar dentary edge of mandible (supports the 16 stout lower fangs!)
    mandible_top = [
        ( 4.8 * cw, chin_y + 1.0, chin_z + 7.5),    # 0: Front incisor rim
        (12.8 * cw, -48.0 * sl,   18.0),            # 1: Lower canine socket
        (21.5 * cw, -28.0 * sl,   29.0),            # 2: Mid dentary tooth rim
        (29.0 * cw,  -5.0,        44.5),            # 3: Rear molar rim
        (33.5 * cw,  12.0,        61.5),            # 4: Ascending coronoid rise
        (35.0 * cw,  26.0,        77.5),            # 5: True TMJ articular condyle!
    ]
    vol.add_ridge_polyline(
        mandible_top,
        [5.6, 6.2, 6.6, 7.2, 7.0, 6.8],
        blend_k=3.2,
        mirror_x=True,
        keel_axis=(0.35, -0.35, 0.85),
        keel_sharpen=0.22,
    )
    # Lower muscular ventral border of mandible (gives REAL vertical tall jawbone mass!)
    mandible_bot = [
        ( 4.5 * cw, chin_y + 4.0, chin_z + 1.5),
        (13.5 * cw, -44.0 * sl,   10.0),
        (22.5 * cw, -22.0 * sl,   19.0),
        (30.5 * cw,   3.0,        35.0),            # Broad heavy rear angular body!
        (34.5 * cw,  21.0,        52.0),            # Broad muscular ascending ramus!
        (35.5 * cw,  28.0,        74.0),            # Joins TMJ cleanly!
    ]
    vol.add_ridge_polyline(
        mandible_bot,
        [5.8, 6.8, 7.4, 8.6, 8.2, 6.6],
        blend_k=3.8,
        mirror_x=True,
        keel_axis=(0.45, 0.25, -0.85),
        keel_sharpen=0.35,
    )
    # Broad muscular lateral ramus web + sculpted Coronoid Flange rising behind rear teeth!
    vol.add_capsule((29.5 * cw, 4.0, 44.0), (33.5 * cw, 16.0, 68.0), 7.8, 5.2, blend_k=3.5, mirror_x=True)

    # BROAD FIERCE SWEEPING GONION / ANGULAR JAW FLANGE AT THE VERY REAR LOWER CORNER!
    # (Replaces the awkward mid-jaw tack spike — matches Side & Front concepts!)
    vol.add_capsule(
        (29.5 * cw,  4.0, 38.0),
        (42.5 * cw, 28.0, 39.0),
        8.6,
        2.0,
        blend_k=3.2,
        mirror_x=True,
        keel_axis=(0.65, 0.50, -0.56),
        keel_sharpen=0.40,
    )
    # Secondary sculpted sub-gonion osteoderm ridge flaring cleanly along rear jaw silhouette
    vol.add_capsule(
        (27.5 * cw, -6.0, 34.0),
        (39.0 * cw, 12.0, 46.5),
        6.2,
        2.0,
        blend_k=2.8,
        mirror_x=True,
    )
    # Recessed concave Lateral Masseter Fossa sculpted cleanly into the tall outer jaw flank!
    vol.carve_ellipsoid(
        (35.0 * cw, 4.0, 47.0),
        (5.5, 14.5, 7.5),
        blend_k=3.6,
        pitch_deg=34.0,
        mirror_x=True,
    )
    # Deep hollow tongue bay inside U-shaped lower mandible + crisp wide-open side jaw gape!
    vol.carve_ellipsoid(
        (0.0, -34.0 * sl, 26.5),
        (11.8 * cw, 26.0 * sl, 11.8),
        blend_k=2.4,
        pitch_deg=-26.0,
    )
    vol.carve_capsule(
        (14.5 * cw, -54.0 * sl, 37.5),
        (24.5 * cw, -12.0 * sl, 50.0),
        9.4 * jg,
        9.8 * jg,
        blend_k=2.4,
        mirror_x=True,
    )
    # Scalloped alveolar root ribs below each lower tooth!
    lo_u = [0.025, 0.10, 0.19, 0.29, 0.40, 0.51, 0.62, 0.73]
    lo_pts = _sample_arch_curve(mandible_top[:5], lo_u)
    for idx_j, pt in enumerate(lo_pts):
        x_j = max(2.8, float(pt[0])) if idx_j == 0 else float(pt[0])
        r_jug = 2.8 if idx_j != 2 else 3.8
        vol.add_capsule(
            (x_j, float(pt[1]) - 0.5, float(pt[2]) + 1.0),
            (x_j * 0.98, float(pt[1]) + 2.5, float(pt[2]) - 7.5),
            r_jug,
            r_jug * 0.45,
            blend_k=1.6,
            mirror_x=True,
        )

    # ==================================================================
    # 8. 4 BOLD SWEPT-BACK SHARK-FIN DORSAL SAGITTAL SPINES!
    #    Sharp midline dorsal keel rising PROUD above forehead & crown
    #    so ALL 4 spines silhouette fiercely in Front, Side, 3/4, & High 3/4!
    # ==================================================================
    # Crisp central sagittal bone keel along forehead -> crown
    vol.add_ridge_polyline(
        [
            (0.0, -30.0 * sl, 102.0),
            (0.0, -14.0 * sl, 116.5),
            (0.0,   4.0,      128.5),
            (0.0,  22.0,      136.0),
        ],
        [4.2, 5.0, 5.4, 4.6],
        blend_k=2.4,
        keel_axis=(0.0, -0.50, 0.86),
        keel_sharpen=0.60,
    )
    # 4 distinct swept-back shark-fin dorsal spines rising 11–18 mm proud off the sagittal keel!
    dorsal_spines = [
        # (base_y, base_z, tip_y, tip_z, r_base, r_tip)
        (-34.0 * sl, 100.0, -24.0 * sl, 117.5, 5.0, 1.3),   # 1: Fierce supra-glabella spine
        (-19.0 * sl, 113.0,  -6.5 * sl, 134.0, 5.8, 1.4),   # 2: Mid-forehead dorsal shark-fin
        ( -2.0,      124.0,  11.5,      146.5, 6.4, 1.4),   # 3: Upper crown shark-fin
        ( 14.0,      132.0,  27.5,      157.5, 7.2, 1.5),   # 4: Heroic apex crown spine!
    ]
    for by, bz, ty_, tz_, rb_, rt_ in dorsal_spines:
        vol.add_capsule(
            (0.0, by, bz),
            (0.0, ty_, tz_),
            rb_,
            rt_,
            blend_k=2.2,
            keel_axis=(0.0, -0.72, 0.69),
            keel_sharpen=0.58,
        )

    # ==================================================================
    # 9. SEAMLESS RADIALLY-FLARED CRAGGY VOLCANO CRANIAL HORN BOSSES!
    #    Built DIRECTLY into the skull SDF around all 3 horn sockets with
    #    ZERO exposed diagonal rib-bars and clean inter-socket breathing room!
    # ==================================================================
    # Define exact 3-tier horn trajectories FIRST so volcano bosses lock onto their roots 1:1!
    ys_s = float(p.horn_y_sweep_scale)
    rb1 = float(p.upper_horn_base_r)
    rb2 = float(p.mid_horn_base_r)
    rb3 = float(p.low_horn_base_r)

    # TIER 1: Main Crown Lyre Horns — strong backward base sweep curving sharply STRAIGHT UP into heroic J-curve!
    horn1_pts_r = [
        (22.5 * cw,  10.0,       126.0),   # Deep cranial root
        (38.0 * cw,  24.0 * ys_s, 140.0),  # Volcano socket emergence (sweeps strongly back!)
        (56.5 * cw,  40.0 * ys_s, 156.5),  # Mid-lower lyre flare
        (68.0 * cw,  55.0 * ys_s, 171.0),  # Outer sweep
        (72.0 * cw,  65.5 * ys_s, 183.5),  # J-curve vertical turn!
        (68.2 * cw,  69.5 * ys_s, 195.0),  # Straight-UP heroic J-curve ascent!
        (61.5 * cw,  68.5 * ys_s, 204.5),  # Long graceful striated taper
        (53.0 * cw,  64.0 * ys_s, 212.5),  # Sharp claw tip
    ]
    horn1_rads = [rb1 * 1.14, rb1 * 0.99, rb1 * 0.84, rb1 * 0.68, rb1 * 0.52, rb1 * 0.37, rb1 * 0.22, 0.72]

    # TIER 2: Mid Cheek Sabre Horns — SPLAYED MORE OUTWARD-BACKWARD (breaks parallel rocket stacking!)
    horn2_pts_r = [
        (35.0 * cw,  20.0,       102.5),   # Clean breathing space below Tier 1!
        (51.5 * cw,  33.0 * ys_s, 108.0),  # Flared outward-backward emergence
        (66.5 * cw,  49.5 * ys_s, 115.5),  # Wide sweeping outward arc
        (76.5 * cw,  64.5 * ys_s, 123.5),  # Sweeping upward hook
        (83.5 * cw,  75.5 * ys_s, 132.5),  # Sharp outward-upward sabre tip
    ]
    horn2_rads = [rb2 * 1.14, rb2 * 0.94, rb2 * 0.70, rb2 * 0.43, 0.68]

    # TIER 3: Lower Temporal Horns — SWEPT HORIZONTALLY BACK-OUTWARD with subtle upward hook!
    horn3_pts_r = [
        (36.0 * cw,  25.0,        83.5),   # Distinct clean temporal root below Tier 2!
        (50.5 * cw,  39.0 * ys_s, 82.5),   # Horizontal backward-outward flare!
        (61.5 * cw,  54.0 * ys_s, 83.5),   # Horizontal sweeping body
        (69.5 * cw,  66.5 * ys_s, 87.5),   # Crisp subtle upward hook at tip!
    ]
    horn3_rads = [rb3 * 1.12, rb3 * 0.86, rb3 * 0.52, 0.65]

    # Sculpt organic radially-flared VOLCANO BONE COLLARS right in the skull SDF for ALL 3 tiers!
    for h_pts, h_rad, k_b in (
        (horn1_pts_r, rb1, 8.5),
        (horn2_pts_r, rb2, 6.8),
        (horn3_pts_r, rb3, 5.2),
    ):
        p0 = np.asarray(h_pts[0], dtype=np.float64)
        p1 = np.asarray(h_pts[1], dtype=np.float64)
        axis = (p1 - p0) / max(1e-6, float(np.linalg.norm(p1 - p0)))
        # Thick conical volcano mound rising smoothly out of cranium around the horn base!
        vol.add_capsule(
            tuple(p0 - axis * 3.0),
            tuple(p0 + axis * 12.0),
            h_rad * 1.38,
            h_rad * 1.10,
            blend_k=k_b,
            mirror_x=True,
        )
        # 5 organic radiating bony root buttress ridges flowing smoothly into the skull plates (ZERO air gap!)
        ref_v = np.array([0.0, 0.0, 1.0]) if abs(axis[2]) < 0.85 else np.array([1.0, 0.0, 0.0])
        u1 = np.cross(axis, ref_v)
        u1 /= max(1e-6, float(np.linalg.norm(u1)))
        u2 = np.cross(axis, u1)
        for bi in range(5):
            ang = bi * (2.0 * math.pi / 5.0) + 0.35
            rdir = math.cos(ang) * u1 + math.sin(ang) * u2
            b_start = p0 + axis * 10.5 + rdir * (h_rad * 0.92)
            b_end = p0 - axis * 3.5 + rdir * (h_rad * 1.48)
            vol.add_capsule(
                tuple(b_start),
                tuple(b_end),
                h_rad * 0.24,
                h_rad * 0.34,
                blend_k=3.6,
                mirror_x=True,
            )

    # Light SDF fairing BEFORE carving print-readable osteology so edges & sutures stay RAZOR-CRISP!
    vol.smooth_sdf(sigma_vox=0.45)

    # ==================================================================
    # 10. HIGH-FREQUENCY OSTEOLOGY PASS (MATCHES HORN FORGE'S DETAIL DENSITY!)
    #     Print-readable 1.5mm zigzag cranial sutures + radiating brow stress
    #     furrows + subtle anatomical nutrient foramina on maxilla & chin!
    # ==================================================================
    sd = float(p.suture_depth_mm)
    if sd > 0.2:
        # 1. Zigzag sagittal midline suture running cleanly between the brows up behind the dorsal spines
        _carve_branching_organic_suture(
            vol,
            [(0.0, -45.0 * sl, 91.5), (0.0, -29.0 * sl, 102.0), (0.0, -10.0, 117.5)],
            depth_mm=sd * 0.85,
            half_width_mm=1.15,
            mirror_x=False,
            meander_mm=1.6,
            seed=13,
        )
        # 2. Meandering coronal sutures branching from forehead out around brow & horn volcano bosses!
        _carve_branching_organic_suture(
            vol,
            [(3.0, -10.0, 121.0), (16.0 * cw, -8.0, 117.0), (31.0 * cw, 2.0, 114.0)],
            depth_mm=sd * 0.95,
            half_width_mm=1.25,
            mirror_x=True,
            meander_mm=2.2,
            seed=29,
        )
        # 3. Parietal-occipital skull plate sutures sweeping across the smooth rear cranium dome!
        _carve_branching_organic_suture(
            vol,
            [(3.0, 42.0, 134.0), (22.0 * cw, 54.0, 120.0), (36.0 * cw, 56.0, 96.0), (30.0 * cw, 44.0, 78.0)],
            depth_mm=sd * 0.95,
            half_width_mm=1.25,
            mirror_x=True,
            meander_mm=2.6,
            seed=47,
        )
        # 4. Naso-maxillary & infra-orbital cheekbone suture cracks (iconic concept bone seams!)
        _carve_branching_organic_suture(
            vol,
            [(9.0 * cw, -68.0 * sl, 75.0), (16.5 * cw, -52.0 * sl, 82.5), (25.0 * cw, -36.0 * sl, 82.0), (41.0 * cw, -10.0, 84.0)],
            depth_mm=sd * 0.92,
            half_width_mm=1.20,
            mirror_x=True,
            meander_mm=1.9,
            seed=61,
        )
        # 5. Radiating brow stress furrows above each eye orbit!
        _carve_branching_organic_suture(
            vol,
            [(13.0 * cw, -35.0 * sl, 108.0), (22.0 * cw, -22.0 * sl, 117.5), (29.0 * cw, -6.0, 125.0)],
            depth_mm=sd * 0.78,
            half_width_mm=1.10,
            mirror_x=True,
            meander_mm=1.4,
            seed=79,
        )
        # 6. Delicate mandibular lateral bone groove running along jaw body
        _carve_branching_organic_suture(
            vol,
            [(14.0 * cw, -44.0 * sl, 14.5), (23.0 * cw, -22.0 * sl, 23.0), (31.0 * cw, 4.0, 38.5)],
            depth_mm=sd * 0.78,
            half_width_mm=1.15,
            mirror_x=True,
            meander_mm=1.3,
            seed=97,
        )

    # Subtle pitted anatomical nutrient foramina (maxilla & chin bone pores like concept art!)
    for fpt, fr in (
        ((15.5 * cw, -62.0 * sl, 62.0), 1.8),
        ((21.0 * cw, -49.0 * sl, 63.0), 1.6),
        (( 9.5 * cw, -53.0 * sl, 13.5), 1.7),
        ((16.5 * cw, -40.0 * sl, 19.0), 1.6),
    ):
        _carve_surface_foramen(vol, fpt, radius_mm=fr, depth_mm=1.8, mirror_x=True)

    # Extract watertight bone core + crisp-edge-preserving SIGGRAPH bilateral polish!
    skull_core = vol.extract_manifold(
        edge_length_mm=p.level_set_edge_mm,
        bilateral_normal_iters=p.bilateral_normal_iters,
        bilateral_vertex_iters=p.bilateral_vertex_iters,
        bilateral_sigma_s_mm=p.bilateral_sigma_s_mm,
        bilateral_sigma_n=p.bilateral_sigma_n,
        keep_largest_island=True,
    )

    # ==================================================================
    # 11. UNIFIED 3-TIER SHINGLED `Horn Forge` HORNS + COMPACT BASAL CUFFS!
    #     Zero exposed diagonal pipe struts! Tight scalloped bone cuff hugs
    #     the keratin entry right inside our SDF volcano bone boss!
    # ==================================================================
    parts: List[mf.Manifold] = []

    spec1 = HornSpec(**HORN_PRESETS["dragon_crown_lyre"].to_dict())
    h1_r = build_sculpted_horn(horn1_pts_r, horn1_rads, spec=spec1, mirror_twist=1.0, name="crown_horn_r")
    c1_r = build_horn_socket_boss(
        horn1_pts_r[:2], base_radius=rb1 * 1.02, socket_length_mm=12.0, flare_mult=1.24, lobes=7, name="crown_cuff_r"
    )
    parts.extend([h1_r, mirror_x_manifold(h1_r), c1_r, mirror_x_manifold(c1_r)])

    h2_r = build_sculpted_horn(horn2_pts_r, horn2_rads, preset="dragon_cheek_sabre", mirror_twist=1.0, name="mid_horn_r")
    c2_r = build_horn_socket_boss(
        horn2_pts_r[:2], base_radius=rb2 * 1.02, socket_length_mm=10.0, flare_mult=1.22, lobes=7, name="mid_cuff_r"
    )
    parts.extend([h2_r, mirror_x_manifold(h2_r), c2_r, mirror_x_manifold(c2_r)])

    h3_r = build_sculpted_horn(horn3_pts_r, horn3_rads, preset="dragon_temporal_spur", mirror_twist=1.0, name="low_horn_r")
    c3_r = build_horn_socket_boss(
        horn3_pts_r[:2], base_radius=rb3 * 1.02, socket_length_mm=8.5, flare_mult=1.20, lobes=6, name="low_cuff_r"
    )
    parts.extend([h3_r, mirror_x_manifold(h3_r), c3_r, mirror_x_manifold(c3_r)])

    # ==================================================================
    # 12. 34 THICK, STOUT, FDM-DURABLE CURVED PREDATOR FANGS IN ALVEOLAR SOCKETS!
    #     Bold clearly exposed upper incisors + MASSIVE hero curved canines +
    #     interlocking lower hero canines + graduated chunky side molars!
    # ==================================================================
    fs = float(p.fang_scale)

    # UPPER DENTAL ARCADE (9 stout curved predator fangs/side = 18 upper teeth!)
    up_len = [11.5, 10.2, 23.2, 14.2, 12.8, 11.4, 10.2, 9.0, 7.8]
    up_rad = [2.95, 2.75, 4.95, 3.35, 3.10, 2.85, 2.65, 2.45, 2.25]
    for idx_t, (pt, ln, rd) in enumerate(zip(up_pts, up_len, up_rad)):
        base = (float(pt[0]), float(pt[1]) + 0.4, float(pt[2]) - 2.6)
        inward_x = -0.07 if idx_t == 2 else (-0.04 if idx_t > 2 else 0.02)
        fg = build_curved_dragon_fang(
            base,
            (inward_x, 0.16, -1.0),
            length_mm=ln * fs,
            base_r=rd * fs,
            curve_dir=(-0.18 if idx_t >= 2 else 0.0, 0.96, 0.0),
            curve_amt=(4.0 if idx_t == 2 else 1.8) * fs,
            embed_mm=5.6,
            add_socket_collar=True,
            name=f"up_fang_{idx_t}",
        )
        parts.extend([fg, mirror_x_manifold(fg)])

    # LOWER DENTAL ARCADE (8 stout curved predator fangs/side = 16 lower teeth!)
    lo_len = [9.2, 9.8, 15.8, 12.2, 11.0, 9.8, 8.6, 7.5]
    lo_rad = [2.45, 2.60, 3.75, 2.95, 2.75, 2.55, 2.35, 2.15]
    for idx_t, (pt, ln, rd) in enumerate(zip(lo_pts, lo_len, lo_rad)):
        x_t = max(3.0, float(pt[0])) if idx_t == 0 else float(pt[0])
        base = (x_t, float(pt[1]) + 0.5, float(pt[2]) + 2.8)
        pitch_y = -0.18 if idx_t <= 2 else 0.08
        fg = build_curved_dragon_fang(
            base,
            (-0.05 if idx_t >= 2 else 0.02, pitch_y, 1.0),
            length_mm=ln * fs,
            base_r=rd * fs,
            curve_dir=(-0.12 if idx_t >= 2 else 0.0, 0.98, 0.0),
            curve_amt=(2.6 if idx_t == 2 else 1.5) * fs,
            embed_mm=5.2,
            add_socket_collar=True,
            name=f"lo_fang_{idx_t}",
        )
        parts.extend([fg, mirror_x_manifold(fg)])

    horns_and_fangs = mf.Manifold.batch_boolean(parts, mf.OpType.Add)
    fused = skull_core + horns_and_fangs
    fused = max(fused.decompose(), key=lambda c: c.volume())

    if p.concave_fillet_iters > 0:
        fused = apply_concave_junction_fillet(fused, concave_deg=26.0, taubin_iters=p.concave_fillet_iters)

    x0, y0, z0, x1, y1, z1 = fused.bounding_box()
    fused = fused.translate([-0.5 * (x0 + x1), -0.5 * (y0 + y1), -z0])

    meta = {
        "bbox_mm": [round(x1 - x0, 2), round(y1 - y0, 2), round(z1 - z0, 2)],
        "upper_teeth": len(up_u) * 2,
        "lower_teeth": len(lo_u) * 2,
        "horn_tiers": 3,
        "dorsal_spines": len(dorsal_spines),
    }
    return fused, meta
