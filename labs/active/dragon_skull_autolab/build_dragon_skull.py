"""
AutoLab Dragon Skull — Parameterized Hybrid Osteology + Analytical Horn/Fang CAD (V2+)
======================================================================================
Fuses three @CosplayDad3D graduated CAD layers into a single 0/0/0/1 watertight STL:
  1. Unified Solid-Wall Tight-Blend SDF Osteology (`OrganicSDFScene`):
     - Pitched triangular sagittal skull roof sloping steeply laterally (zero flat tabletop!)
     - 3 proud fin-like dorsal midline osteoderm blades (`z = 157, 138, 118 mm`)
     - Swept conical horn buttresses seamlessly integrated into temporal walls (zero golf balls!)
     - Anchored overhanging V-brow shelf + pointed outer supraorbital brow hornlets
     - Deeply hooded almond eye orbits (`z = 82..101`) backed by dark solid orbital walls
     - Solid anterior sub-orbital cheek bridge connecting snout/maxilla seamlessly into the
       flared malar arch + true posterior sub-zygomatic slits + 4 crisp serrated cheek spikes
     - Compact hourglass nasal bridge + deep twin inverted-teardrop nostrils plunging right
       through the snout front around a razor-crisp `3.8 mm` central bony nasal septum
     - Slim V-tapered roaring lower mandible + bilobed sculpted chin
  2. Real Museum Fossil Bone Surface Micro-Detail + Engraved Cranial Sutures:
     - Genuine CC0 Smithsonian fossil bone pitting (`sample_organic_heightmap`) + jagged
       glabella Y/X sutures, transverse horn-root sutures, and diagonal infraorbital cracks.
  3. Razor-Crisp Un-Smoothed Analytical Stepped-Keratin Horns & 26 Interlocking Fangs:
     - Asymmetric sawtooth keratin horn collars (steep distal step, smooth striated upper tip,
       deep longitudinal flutes — zero "beaded caterpillar" sine waves!)
     - Muscular secondary cheek horns + sharp lower temporal spurs
     - Bold interlocking upper (14) & lower (12) curved fangs seated in sculpted alveolar sockets
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.libs import dagger_geometry as dg
from cosplaydad.cad.organic_vault import (
    find_vault_root,
    load_trimesh,
    sample_organic_heightmap,
)
from cosplaydad.cad.parts.organic_sculpt import (
    OrganicSDFScene,
    _basis_from_vec,
    build_analytical_fang,
    resample_cubic_curve,
)
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold


@dataclass
class DragonSkullParams:
    # SDF resolution & fairing
    edge_length: float = 0.92
    taubin_steps: int = 2
    cranium_target_tris: int = 260_000
    final_max_tris: int = 345_000

    # Global anatomical proportions (212mm tall x 170mm wide x ~190mm TRUE 3D skull depth!)
    brow_width_scale: float = 1.00
    cheek_flare_scale: float = 1.00
    snout_length_mm: float = 88.0
    snout_width_scale: float = 1.00
    mandible_width_scale: float = 0.74
    jaw_open_z_drop: float = -3.8

    # Upper crown horns (lyre curve, swept backward across full occipital vault!)
    upper_horn_x_scale: float = 1.00
    upper_horn_tip_z: float = 212.5
    upper_horn_tip_x: float = 59.0
    upper_horn_bulge_x: float = 75.2
    upper_horn_base_r: float = 15.2
    upper_horn_rib_amp: float = 1.65
    upper_horn_rib_count: int = 8
    upper_horn_flute_n: int = 14
    upper_horn_flute_amp: float = 0.78
    upper_horn_y_sweep: float = 98.0

    # Secondary cheek/temple horns (graceful J/sabre curve -> lifted +3.5 mm Z!)
    sec_horn_tip_x: float = 83.2
    sec_horn_tip_z: float = 140.2
    sec_horn_base_r: float = 10.6
    sec_horn_rib_amp: float = 1.05
    sec_horn_rib_count: int = 5
    sec_horn_y_sweep: float = 82.0

    # Lower temporal spur & serrated cheek flanges
    spur_tip_x: float = 69.5
    spur_z: float = 89.8
    cheek_flange_flare: float = 1.00

    # Cranial dorsal spines & brow/orbit tuning
    spine_height_scale: float = 1.00
    brow_overhang_y: float = -44.0
    eye_carve_depth_scale: float = 1.00
    cheek_slit_carve_scale: float = 1.00

    # Fangs & teeth
    fang_length_scale: float = 1.05
    fang_radius_scale: float = 1.00

    # Crisp planar bone + ultra-subtle fossil grain + DamStandard V-crease sutures!
    bone_grain_depth_mm: float = 0.22
    suture_depth_mm: float = 1.35
    suture_width_mm: float = 1.7
    subtle_asymmetry: float = 0.012

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def _mirror_x_manifold(m: mf.Manifold) -> mf.Manifold:
    """Mirror a manifold cleanly across X=0 while preserving outward triangle winding."""
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties, dtype=np.float32).copy()
    f = np.asarray(mesh.tri_verts, dtype=np.uint32).copy()
    v[:, 0] *= -1.0
    f = f[:, [0, 2, 1]]
    return mf.Manifold(mf.Mesh(vert_properties=v, tri_verts=f))


def sweep_stepped_keratin_horn(
    ctrl_pts: Sequence[Sequence[float]],
    ctrl_radii: Sequence[float],
    n_samples: int = 64,
    n_circ: int = 34,
    rib_amp: float = 1.45,
    rib_count: int = 8,
    rib_end_s: float = 0.76,
    flute_n: int = 14,
    flute_amp: float = 0.65,
    twist_turns: float = 0.16,
    burr_amp: float = 2.2,
    oval_ratio: float = 0.88,
    name: str = "dragon_horn",
) -> mf.Manifold:
    """
    Analytical parallel-transport dragon horn lofter with realistic OVERLAPPING
    STEPPED KERATIN GROWTH COLLARS (asymmetric sawtooth ramp: gentle proximal rise
    followed by a crisp steep distal step), deep longitudinal bone fluting, scalloped
    basal horn-socket burr, and a smooth striated claw-like upper tip (`s > rib_end_s`).
    Eliminates round "beaded caterpillar" sine-wave artifacts completely!
    """
    pts, rads = resample_cubic_curve(ctrl_pts, ctrl_radii, n_samples=n_samples)
    ths = np.linspace(0.0, 2.0 * math.pi, n_circ, endpoint=False)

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
        rs = np.full(n_circ, max(0.4, r_base), dtype=np.float64)

        # Asymmetric stepped keratin collar profile (tighter spacing toward tip via s**0.86!)
        if rib_amp > 0.0 and rib_count > 0 and s < rib_end_s:
            u_rib = (s / rib_end_s) ** 0.88 * float(rib_count)
            frac = u_rib - math.floor(u_rib)
            # Gentle rise over 0..0.72, crisp ledge over 0.72..0.86, sharp drop over 0.86..1.0!
            if frac < 0.72:
                step_val = (frac / 0.72) ** 0.75
            elif frac < 0.86:
                step_val = 1.0
            else:
                step_val = max(0.0, (1.0 - frac) / 0.14) ** 1.4
            fade_end = min(1.0, (rib_end_s - s) / 0.14)
            fade_start = min(1.0, s / 0.06)
            # Slight organic undulation around circumference so collars look hand-sculpted
            undul = 0.88 + 0.12 * np.cos(3.0 * ths + 0.4 * math.floor(u_rib))
            rs += rib_amp * step_val * fade_end * fade_start * undul

        # Scalloped bony horn-socket collar burr near base
        if burr_amp > 0.0 and s < 0.14:
            b_env = math.exp(-(((s - 0.035) / 0.035) ** 2))
            rs += burr_amp * b_env * (0.55 + 0.45 * np.cos(8.0 * ths + 0.5))

        # Crisp longitudinal bone fluting running full length (gives strong specular/clay ridges!)
        if flute_n > 0 and flute_amp > 0.0:
            f_env = min(1.0, max(0.20, s / 0.08)) * min(1.0, (1.0 - s) / 0.10)
            twist = 2.0 * math.pi * twist_turns * s
            # Sharp pinched grooves between flatter bony flats
            flute_wave = np.abs(np.sin(0.5 * flute_n * ths + 0.5 * twist)) ** 0.65
            rs += flute_amp * (flute_wave - 0.55) * f_env

        # Subtle dorsal keel ridge along horn outer spine so cross-section isn't a plain circle
        keel = 0.08 * r_base * np.maximum(0.0, np.cos(ths - 0.5)) ** 3.0 * (1.0 - 0.4 * s)
        rs = np.maximum(0.35, rs + keel)

        ring = (
            pts[i][None, :]
            + (rs * np.cos(ths))[:, None] * B[None, :]
            + (rs * oval_ratio * np.sin(ths))[:, None] * N[None, :]
        )
        rings.append(ring)

    return dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


def _apply_fossil_bone_grain_and_sutures(
    cranium_m: mf.Manifold,
    p: DragonSkullParams,
    donor_stl: Optional[Path] = None,
) -> mf.Manifold:
    """
    Imprint genuine CC0 Smithsonian fossil bone pitting/grain + crisp anatomical
    cranial sutures (radiating Y/X glabella star, transverse horn-root sutures,
    diagonal infraorbital cheekbone cracks) directly onto the faired cranium mesh.
    """
    mesh = cranium_m.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64).copy()
    f = np.asarray(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=v, faces=f, process=False)
    nrm = np.asarray(tm.vertex_normals, dtype=np.float64)
    nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.where(nlen > 1e-8, nrm / np.maximum(nlen, 1e-8), np.array([[0.0, -1.0, 0.0]]))

    disp = np.zeros(len(v), dtype=np.float64)

    # 1. Real Smithsonian fossil bone texture (tri-planar sampled heightmap)
    if p.bone_grain_depth_mm > 0.01:
        if donor_stl is None:
            vault = find_vault_root()
            cands = [
                vault / "skulls" / "smithsonian_archaeotherium-mortoni-leidy-1850-a-skull-0fc17c4b" / "archaeotherium-mortoni-leidy-1850-a-skull-0fc17c4b_norm150.stl",
                vault / "skulls" / "smithsonian_allosaurus-fragilis-marsh-1877-maxilla-1a090f67" / "allosaurus-fragilis-marsh-1877-maxilla-1a090f67_norm150.stl",
            ]
            donor_stl = next((c for c in cands if c.is_file()), None)
        if donor_stl is not None and donor_stl.is_file():
            hmap = sample_organic_heightmap(
                load_trimesh(donor_stl),
                grid_u=128,
                grid_v=128,
                projection_axis="z",
                detrend_sigma=4.5,
            )
            gh, gw = hmap.shape
            tile_mm = 64.0
            u1 = np.mod(v[:, 0] / tile_mm, 1.0)
            v1 = np.mod(v[:, 2] / tile_mm, 1.0)
            u2 = np.mod(v[:, 1] / tile_mm, 1.0)
            ix1 = np.clip((u1 * (gw - 1)).astype(int), 0, gw - 1)
            iy1 = np.clip((v1 * (gh - 1)).astype(int), 0, gh - 1)
            ix2 = np.clip((u2 * (gw - 1)).astype(int), 0, gw - 1)
            h_xz = hmap[iy1, ix1]
            h_yz = hmap[iy1, ix2]
            wy = np.abs(nrm[:, 1])
            wx = np.abs(nrm[:, 0])
            wsum = np.maximum(wx + wy, 1e-4)
            bone_h = (wy * h_xz + wx * h_yz) / wsum
            mask = np.clip((v[:, 2] - 26.0) / 18.0, 0.30, 1.0)
            disp += (bone_h - 0.5) * 2.0 * p.bone_grain_depth_mm * mask

    # 2. Crisp Anatomical Cranial Sutures (jagged V-grooves on anterior/superior bone!)
    if p.suture_depth_mm > 0.01:
        w = max(1.0, p.suture_width_mm)
        front_mask = np.clip((-nrm[:, 1] + 0.40 * nrm[:, 2] + 0.25), 0.0, 1.0)
        ax = np.abs(v[:, 0])
        az = v[:, 2]

        def _carve_seg(x0: float, z0: float, x1: float, z1: float, amp: float, jag_freq: float = 0.58) -> np.ndarray:
            dx, dz = x1 - x0, z1 - z0
            l2 = max(1e-6, dx * dx + dz * dz)
            t = np.clip(((ax - x0) * dx + (az - z0) * dz) / l2, 0.0, 1.0)
            px = x0 + t * dx
            pz = z0 + t * dz
            l_len = math.sqrt(l2)
            nx_s, nz_s = -dz / l_len, dx / l_len
            jag = 1.4 * np.sin(t * l_len * jag_freq) + 0.6 * np.sin(t * l_len * jag_freq * 2.4 + 1.1)
            px = px + nx_s * jag
            pz = pz + nz_s * jag
            dist = np.hypot(ax - px, az - pz)
            end_fade = np.sin(np.pi * np.clip(t, 0.0, 1.0)) ** 0.35
            return amp * (np.clip(1.0 - dist / w, 0.0, 1.0) ** 1.6) * end_fade

        suture_cut = np.zeros(len(v), dtype=np.float64)
        # Radiating Y/X glabella suture star (z ~ 92..112)
        suture_cut = np.maximum(suture_cut, _carve_seg(0.0, 99.0, 16.0, 113.0, p.suture_depth_mm * 1.10))
        suture_cut = np.maximum(suture_cut, _carve_seg(0.0, 99.0, 14.0, 88.0, p.suture_depth_mm * 0.95))
        # Midline inter-nasal suture running cleanly down nose bridge to nostrils
        suture_cut = np.maximum(suture_cut, _carve_seg(0.0, 100.0, 0.0, 69.0, p.suture_depth_mm * 0.85, jag_freq=0.45))
        # Transverse frontal suture from between 1st & 2nd spines toward horn roots
        suture_cut = np.maximum(suture_cut, _carve_seg(2.0, 132.0, 32.0, 126.0, p.suture_depth_mm * 1.00))
        # Diagonal infraorbital cracks from lower-outer eye rim across malar cheek
        suture_cut = np.maximum(suture_cut, _carve_seg(30.0, 79.0, 48.0, 60.0, p.suture_depth_mm * 1.05))
        # Maxilla-nasal seam running along outer snout edge
        suture_cut = np.maximum(suture_cut, _carve_seg(13.0, 78.0, 24.0, 50.0, p.suture_depth_mm * 0.85))

        disp -= suture_cut * front_mask

    v_out = (v + nrm * disp[:, None]).astype(np.float32)
    cand = mf.Manifold(mf.Mesh(vert_properties=v_out, tri_verts=f.astype(np.uint32)))
    if cand.status() == mf.Error.NoError and cand.num_tri() > 0:
        return cand
    return cranium_m


def _build_skull_cranium_sdf(p: DragonSkullParams) -> mf.Manifold:
    """
    TRUE 3D VOLUMETRIC DRAGON SKULL TROPHY ARCHITECTURE (V6):
      - Full deep anatomical occipital braincase, nuchal shield, parietal temporal
        fenestrae, and sculpted occipital condyle extending back to `y = +86 mm`
        (total skull length `~176 mm` snout-to-occiput -> museum-grade side profile!)
      - Broad ZBrush `TrimDynamic` faceted planar forehead & nasal roof shield
        (`add_keeled_wedge`) eliminating twin bulbous brow sausages & doughy furrows!
      - Crisp angular supraorbital brow armor plates + swept brow hornlets
      - Continuous sculpted malar/cheek bone planes (zero fragile horizontal support-trap slits!)
      - Deeply hollowed hooded orbits + tall front-piercing inverted-teardrop nostrils
      - Wide-open snarling roaring jaw + muscular vertical coronoid ramus blade
      - ZBrush `DamStandard` razor V-groove bone sutures (`carve_v_crease`)
    """
    sc = OrganicSDFScene()
    bw = p.brow_width_scale
    cf = p.cheek_flare_scale
    sw = p.snout_width_scale
    mw = p.mandible_width_scale
    sp = p.spine_height_scale
    sn_y = -p.snout_length_mm  # -88 mm predatory snout tip!

    # ------------------------------------------------------------------
    # A. FULL VOLUMETRIC CRANIAL VAULT, OCCIPUT & PLANAR FOREHEAD SHIELD
    #    Extends cleanly back to y = +86 mm -> true 3D dinosaur/dragon skull depth!
    # ------------------------------------------------------------------
    # Deep volumetric braincase vault (y = -10 .. +84 mm!)
    sc.add_ellipsoid(
        (0.0, 34.0, 108.0),
        (33.5 * bw, 48.0, 27.5),
        rot_deg=(-14.0, 0.0, 0.0),
        k=3.6,
    )
    # Posterior occipital dome + nuchal crest arch sweeping down behind the horns (y = +40..+88!)
    sc.add_ellipsoid(
        (0.0, 62.0, 101.0),
        (26.0 * bw, 28.0, 23.0),
        rot_deg=(-22.0, 0.0, 0.0),
        k=3.4,
    )
    # Sculpted occipital condyle / neck articulation collar at rear skull base (y = +72..+88, z = 78..94)
    sc.add_round_cone(
        (0.0, 64.0, 86.0),
        (0.0, 86.0, 80.0),
        16.5,
        11.5,
        k=2.6,
    )
    # BROAD, UNIFIED ZBRUSH `TrimDynamic` PLANAR FOREHEAD & CRANIAL ROOF SHIELD!
    # Replaces twin bulbous sausage lobes with one continuous angular planar skull deck!
    sc.add_keeled_wedge(
        (0.0, 44.0, 134.0),
        (0.0, -38.0, 102.0),
        wa=35.0 * bw,
        wb=22.0 * bw,
        ha=15.0,
        hb=11.0,
        keel_normal=(0.0, -0.34, 0.94),
        k=2.4,
        taper_pow=0.90,
        back_flat=True,
    )
    # Rear parietal ridge keel sweeping back along top of occipital vault (y = +24..+84)
    sc.add_keeled_wedge(
        (0.0, 24.0, 134.0),
        (0.0, 84.0, 114.0),
        wa=24.0 * bw,
        wb=10.0 * bw,
        ha=12.0,
        hb=7.0,
        keel_normal=(0.0, 0.30, 0.95),
        k=2.4,
        taper_pow=0.95,
        back_flat=True,
    )
    # Swept planar horn-root buttresses smoothly merging into lateral cranial deck
    sc.add_keeled_wedge(
        (16.0 * bw, 12.0, 127.0),
        (37.0 * bw, 18.0, 141.0),
        wa=16.5 * bw,
        wb=14.8 * bw,
        ha=14.0,
        hb=13.5,
        keel_normal=(0.25, -0.35, 0.90),
        k=2.6,
        mirror_x=True,
    )
    # Muscular temporal sidewalls bridging braincase -> secondary horns -> jaw hinge
    sc.add_ellipsoid(
        (34.0 * cf, 26.0, 96.0),
        (14.5 * cf, 30.0, 20.0),
        rot_deg=(-8.0, 10.0, -10.0),
        k=2.8,
        mirror_x=True,
    )

    # ------------------------------------------------------------------
    # B. CRISP FACETED DORSAL OSTEODERM CREST FINS (`add_keeled_wedge`, z = 104..163)
    # ------------------------------------------------------------------
    # 1. Top cranial peak fin (exact crown height z = 162.5!)
    sc.add_keeled_wedge(
        (0.0, 20.0, 136.0),
        (0.0, 4.0, 149.5 + 13.0 * sp),
        wa=5.2, wb=1.4, ha=10.5, hb=2.4,
        keel_normal=(0.0, -0.70, 0.71),
        k=1.4,
    )
    # 2. Upper frontal crest fin (z = 122..140)
    sc.add_keeled_wedge(
        (0.0, 0.0, 121.0),
        (0.0, -22.0, 130.0 + 10.2 * sp),
        wa=4.4, wb=1.2, ha=8.8, hb=2.0,
        keel_normal=(0.0, -0.78, 0.62),
        k=1.3,
    )
    # 3. Mid-brow glabella fin (z = 102..118)
    sc.add_keeled_wedge(
        (0.0, -22.0, 102.0),
        (0.0, -42.0, 110.0 + 8.2 * sp),
        wa=3.6, wb=1.1, ha=7.0, hb=1.8,
        keel_normal=(0.0, -0.82, 0.57),
        k=1.2,
    )
    # 4. Rear nuchal occipital crest blade (sweeps dramatically along rear skull profile!)
    sc.add_keeled_wedge(
        (0.0, 38.0, 130.0),
        (0.0, 76.0, 138.0),
        wa=4.8, wb=1.6, ha=9.5, hb=2.8,
        keel_normal=(0.0, 0.55, 0.84),
        k=1.5,
    )

    # ------------------------------------------------------------------
    # C. ANGULAR PLANAR SUPRAORBITAL V-BROW PLATES (`add_keeled_wedge`!)
    #    Razor-crisp overhanging reptile brow armor — ZERO bulbous sausages!
    # ------------------------------------------------------------------
    by = p.brow_overhang_y  # -44 mm
    # Medial-to-lateral overhanging diagonal V-brow armor plate (38-deg fierce scowl!)
    sc.add_keeled_wedge(
        (4.0 * bw, by - 1.0, 92.5),
        (36.0 * bw, by + 6.0, 111.5),
        wa=6.2, wb=8.6, ha=6.0, hb=7.6,
        keel_normal=(0.0, -0.72, 0.69),
        k=1.6,
        taper_pow=0.95,
        mirror_x=True,
    )
    # Postorbital temporal brow arch sweeping cleanly back into skull side wall
    sc.add_keeled_wedge(
        (34.0 * bw, by + 6.0, 111.5),
        (46.0 * bw, by + 48.0, 108.5),
        wa=8.2, wb=7.2, ha=7.4, hb=7.0,
        keel_normal=(0.75, -0.20, 0.63),
        k=1.8,
        mirror_x=True,
    )
    # Swept-back pointed supraorbital brow hornlet
    sc.add_keeled_wedge(
        (33.5 * bw, by + 8.0, 110.0),
        (45.5 * bw, by + 24.0, 122.0),
        wa=5.4, wb=1.2, ha=5.6, hb=1.2,
        keel_normal=(0.45, -0.45, 0.77),
        k=1.2,
        mirror_x=True,
    )

    # ------------------------------------------------------------------
    # D. CONTINUOUS PLANAR MALAR CHEEKBONES, POSTORBITAL BAR & 3 SOLID CHEEK SPIKES
    #    Eliminates fragile horizontal cheek fissures while keeping deep sculpted mass!
    # ------------------------------------------------------------------
    # Solid sculpted planar cheekbone plate bridging maxilla -> lower orbital rim -> temporal wall!
    sc.add_keeled_wedge(
        (14.5 * sw, -56.0, 68.0),
        (42.5 * cf, -18.0, 76.0),
        wa=11.5, wb=12.5, ha=10.5, hb=11.0,
        keel_normal=(0.55, -0.75, 0.36),
        k=2.2,
        mirror_x=True,
    )
    # Sturdy vertical postorbital bar separating eye orbit from lateral temporal fenestra!
    sc.add_keeled_wedge(
        (41.5 * cf, -10.0, 108.0),
        (43.5 * cf, -6.0, 74.0),
        wa=7.2, wb=8.4, ha=7.8, hb=8.6,
        keel_normal=(0.85, -0.50, 0.15),
        k=1.8,
        mirror_x=True,
    )
    # Posterior quadratojugal arch sweeping back smoothly to the rear jaw condyle (y = +38!)
    zygo_pts = [
        (42.5 * cf, -12.0, 74.5),
        (41.5 * cf, 6.0, 64.0),
        (38.5 * cf, 24.0, 54.0),
        (30.5 * cf, 38.0, 46.5),
    ]
    sc.add_spline_tube(
        zygo_pts,
        [7.6, 7.2, 6.8, 7.6],
        n_samples=16,
        k=2.0,
        mirror_x=True,
    )
    # 3 SOLID faceted osteoderm cheek spikes (`add_keeled_wedge` >= 2.2 mm thick — zero whiskers!)
    fl = p.cheek_flange_flare
    for fz, fx, fy, fr in (
        (73.5, 49.0 * cf * fl, -6.0, 6.2),
        (63.0, 47.0 * cf * fl, 4.0, 5.8),
        (52.5, 43.5 * cf * fl, 14.0, 5.4),
    ):
        sc.add_keeled_wedge(
            (fx - 12.0, fy - 4.0, fz + 2.5),
            (fx + 2.5, fy + 10.0, fz - 2.0),
            wa=fr, wb=1.8, ha=fr * 0.65, hb=1.3,
            keel_normal=(0.45, -0.35, 0.82),
            k=1.5,
            mirror_x=True,
        )

    # ------------------------------------------------------------------
    # E. ELONGATED PREDATORY SNOUT, FACETED NASAL BRIDGE & UPPER MAXILLA
    # ------------------------------------------------------------------
    # Crisp faceted predatory nasal bridge keel descending from glabella -> snout tip (y = -88!)
    sc.add_keeled_wedge(
        (0.0, -38.0, 96.0),
        (0.0, sn_y + 10.0, 62.5),
        wa=14.5 * sw,
        wb=12.5 * sw,
        ha=12.0,
        hb=11.0,
        keel_normal=(0.0, -0.82, 0.57),
        k=2.0,
        taper_pow=0.92,
    )
    # Tapered predatory premaxilla muzzle (extended forward to y = -88!)
    sc.add_ellipsoid(
        (0.0, sn_y + 16.0, 54.5),
        (17.5 * sw, 19.0, 13.5),
        rot_deg=(8.0, 0.0, 0.0),
        k=2.2,
    )
    # Solid upper maxilla side walls (continuous plane from snout -> cheek, zero horizontal gaps!)
    maxilla_pts = [
        (7.5 * sw, sn_y + 4.0, 45.2),
        (16.0 * sw, sn_y + 15.0, 45.5),
        (23.5 * sw, sn_y + 38.0, 49.0),
        (29.5 * sw, sn_y + 66.0, 55.5),
        (34.5 * sw, 12.0, 65.5),
    ]
    sc.add_spline_tube(
        maxilla_pts,
        [5.8, 7.2, 8.6, 9.5, 10.2],
        n_samples=18,
        k=2.0,
        mirror_x=True,
    )
    # Raised arched upper premaxilla gumline bridge opening the roaring cavern!
    sc.add_round_cone(
        (-13.2 * sw, sn_y + 3.5, 45.6),
        (13.2 * sw, sn_y + 3.5, 45.6),
        4.6,
        4.6,
        k=1.6,
    )
    # Sharp flared lateral nostril hood rims framing tall inverted-teardrop apertures
    sc.add_keeled_wedge(
        (9.6 * sw, sn_y + 9.0, 68.0),
        (14.4 * sw, sn_y + 6.0, 51.5),
        wa=3.6, wb=4.4, ha=3.8, hb=4.6,
        keel_normal=(0.55, -0.80, 0.22),
        k=1.3,
        mirror_x=True,
    )

    # ------------------------------------------------------------------
    # F. WIDE-OPEN ROARING LOWER MANDIBLE + FULL MUSCULAR CORONOID RAMUS
    #    Elongated seamlessly from chin (y=-74) back to rear jaw hinge (y=+36)!
    # ------------------------------------------------------------------
    dz = p.jaw_open_z_drop
    mw_s = mw / 0.74
    mand_pts = [
        (28.5 * mw_s, 36.0, 46.5),
        (25.0 * mw_s, 10.0, 34.5 + dz * 0.3),
        (19.0 * mw_s, -22.0, 22.8 + dz * 0.6),
        (12.5 * mw_s, -54.0, 14.0 + dz * 0.85),
        (5.5 * mw_s, sn_y + 15.0, 7.6 + dz),
    ]
    sc.add_spline_tube(
        mand_pts,
        [6.6, 6.2, 5.8, 5.4, 4.8],
        n_samples=20,
        k=1.8,
        mirror_x=True,
    )
    # Muscular angular lower mandible body & ascending coronoid ramus blade (strong side profile!)
    sc.add_keeled_wedge(
        (22.5 * mw_s, -20.0, 26.0 + dz * 0.4),
        (27.5 * mw_s, 28.0, 52.0),
        wa=6.5, wb=7.0, ha=11.5, hb=12.5,
        keel_normal=(0.95, 0.0, 0.30),
        k=2.0,
        mirror_x=True,
    )
    # Compact crisp bilobed predatory chin symphysis
    sc.add_ellipsoid(
        (4.3 * mw_s, sn_y + 14.5, 6.8 + dz),
        (4.8, 7.0, 5.8),
        rot_deg=(-14.0, 0.0, 0.0),
        k=1.4,
        mirror_x=True,
    )
    sc.add_round_cone(
        (-5.6, sn_y + 16.5, 9.5 + dz),
        (5.6, sn_y + 16.5, 9.5 + dz),
        4.6,
        4.6,
        k=1.6,
    )
    # Rear jaw articulation condyle tucked cleanly at y = +34
    sc.add_ellipsoid(
        (28.0 * cf, 33.0, 44.5),
        (6.2, 12.0, 8.2),
        rot_deg=(0.0, -14.0, 10.0),
        k=1.8,
        mirror_x=True,
    )

    # ------------------------------------------------------------------
    # G. DEEP ANATOMICAL CARVING + DAMSTANDARD V-CREASE SUTURES
    # ------------------------------------------------------------------
    ed = p.eye_carve_depth_scale

    # 1. DEEP OPEN HOODED PREDATOR EYE ORBITS under the angular planar V-brow!
    sc.carve_ellipsoid(
        (23.5 * bw, -38.0, 90.0),
        (11.8 * ed, 20.5 * ed, 10.8 * ed),
        rot_deg=(-10.0, 22.0, -32.0),
        k=1.3,
        mirror_x=True,
    )
    sc.carve_ellipsoid(
        (18.0 * bw, -36.5, 90.5),
        (7.5 * ed, 14.5 * ed, 7.0 * ed),
        rot_deg=(-10.0, 18.0, -26.0),
        k=1.2,
        mirror_x=True,
    )
    # Authentic dinosaur/dragon LATERAL TEMPORAL FENESTRA behind the postorbital bar (huge side-profile realism!)
    sc.carve_ellipsoid(
        (36.0 * cf, 26.0, 88.0),
        (12.0, 17.5, 13.5),
        rot_deg=(-12.0, 10.0, 0.0),
        k=1.8,
        mirror_x=True,
    )
    # Subtle sculpted antorbital fossa on the upper snout sides (NOT a fragile slit!)
    sc.carve_ellipsoid(
        (15.0 * sw, -54.0, 79.0),
        (5.2, 12.0, 7.0),
        rot_deg=(0.0, -10.0, -14.0),
        k=1.6,
        mirror_x=True,
    )

    # 2. TALL, NARROW INVERTED-TEARDROP NOSTRILS PIERCING CLEANLY THROUGH SNOUT FRONT!
    sc.carve_round_cone(
        (6.4 * sw, sn_y - 7.0, 52.0),
        (4.1 * sw, sn_y + 20.0, 69.0),
        4.3,
        1.8,
        k=0.95,
        mirror_x=True,
    )
    sc.carve_ellipsoid(
        (6.9 * sw, sn_y + 9.0, 56.5),
        (3.6, 20.0, 7.4),
        rot_deg=(-10.0, -12.0, 12.0),
        k=0.95,
        mirror_x=True,
    )
    # Razor-crisp 3.2 mm central bony nasal septum dividing twin nostrils!
    sc.add_round_cone(
        (0.0, sn_y + 4.0, 47.5),
        (0.0, sn_y + 8.5, 70.5),
        1.75,
        1.55,
        k=0.8,
    )

    # 3. DEEP DRAMATIC ROARING MOUTH CAVITY (tall open dark cavern behind separated fangs!)
    sc.carve_ellipsoid(
        (0.0, sn_y + 42.0, 30.0 + 0.5 * dz),
        (15.8, 64.0, 18.0),
        rot_deg=(6.0, 0.0, 0.0),
        k=1.3,
    )
    sc.carve_round_cone(
        (0.0, sn_y + 1.0, 29.0 + 0.5 * dz),
        (0.0, 24.0, 43.2),
        14.2,
        20.5,
        k=1.4,
    )

    # 4. Crisp posterior sub-zygomatic recess (subtle anatomical shadow pocket, zero fragile thin bridge!)
    sc.carve_round_cone(
        (30.0 * cf, -8.0, 58.0),
        (31.5 * cf, 28.0, 61.5),
        3.8 * p.cheek_slit_carve_scale,
        5.8 * p.cheek_slit_carve_scale,
        k=1.4,
        mirror_x=True,
    )

    # 5. ZBrush `DamStandard` RAZOR V-GROOVE CRANIAL SUTURES directly in SDF geometry!
    sc.carve_v_crease((0.0, -40.0, 100.0), (16.0, -34.0, 114.0), wa=1.8, wb=1.2, depth=2.6, normal=(0.0, -0.85, 0.52), mirror_x=True)
    sc.carve_v_crease((0.0, -40.0, 100.0), (13.0, -48.0, 86.0), wa=1.6, wb=1.1, depth=2.3, normal=(0.0, -0.90, 0.44), mirror_x=True)
    sc.carve_v_crease((28.0, -40.0, 78.0), (45.0, -16.0, 62.0), wa=1.7, wb=1.2, depth=2.5, normal=(0.45, -0.85, 0.25), mirror_x=True)
    sc.carve_v_crease((2.0, -12.0, 131.0), (30.0, 0.0, 128.0), wa=1.6, wb=1.1, depth=2.2, normal=(0.0, -0.40, 0.92), mirror_x=True)

    # 6. Crisp central vertical chin dimple
    sc.carve_round_cone(
        (0.0, sn_y + 10.0, 1.5 + dz),
        (0.0, sn_y + 13.0, 8.5 + dz),
        1.8,
        1.3,
        k=0.9,
    )

    # 7. Rear skull foramen magnum opening inside the sculpted occipital condyle
    sc.carve_ellipsoid(
        (0.0, 86.0, 84.0),
        (12.5, 14.0, 11.5),
        k=2.0,
    )

    bounds = (-74.0, sn_y - 12.0, -6.0 + min(0.0, dz), 74.0, 102.0, 168.0)
    return sc.build_manifold(
        bounds=bounds,
        edge_length=p.edge_length,
        taubin_steps=p.taubin_steps,
        target_tris=p.cranium_target_tris,
        keep_largest=True,
    )


def _build_analytical_horns_and_fangs(p: DragonSkullParams) -> mf.Manifold:
    """
    Build ALL razor-sharp, un-smoothed post-SDF analytical overlays:
      - Stepped-keratin lyre-curved upper crown horns (filling inner concave crescent!)
      - Muscular stepped-keratin secondary cheek/temple horns
      - Sharp lower lateral temporal spurs
      - Bold 14 upper + 12 lower interlocking dragon fangs & cheek teeth w/ alveolar collars
    """
    parts: List[mf.Manifold] = []
    ux = p.upper_horn_x_scale
    ys = p.upper_horn_y_sweep
    rb = p.upper_horn_base_r

    # ------------------------------------------------------------------
    # 1. UPPER CROWN HORNS (stepped keratin plates, fuller inner crescent!)
    # ------------------------------------------------------------------
    for side in (-1.0, 1.0):
        asym_z = (p.upper_horn_tip_z * p.subtle_asymmetry) if side > 0 else 0.0
        asym_x = 1.0 if side > 0 else 0.0
        horn_pts = [
            (side * 20.5 * ux, 2.0, 126.0),
            (side * 39.5 * ux, 0.14 * ys, 140.5),
            (side * 58.0 * ux, 0.36 * ys, 158.0),
            (side * (p.upper_horn_bulge_x * ux), 0.64 * ys, 177.0 + 0.4 * asym_z),
            (side * (71.5 * ux), 0.88 * ys, 193.0 + 0.7 * asym_z),
            (side * (65.5 * ux), 0.99 * ys, 203.5 + 0.9 * asym_z),
            (side * (p.upper_horn_tip_x * ux + asym_x), 0.94 * ys, p.upper_horn_tip_z + asym_z),
        ]
        # Muscular heavy base staying thick up through 60% of length before tapering to claw tip!
        horn_rads = [rb * 1.14, rb * 1.06, rb * 0.94, rb * 0.77, rb * 0.54, rb * 0.31, 1.15]
        parts.append(
            sweep_stepped_keratin_horn(
                horn_pts,
                horn_rads,
                n_samples=70,
                n_circ=36,
                rib_amp=p.upper_horn_rib_amp,
                rib_count=p.upper_horn_rib_count,
                rib_end_s=0.76,
                flute_n=p.upper_horn_flute_n,
                flute_amp=p.upper_horn_flute_amp,
                twist_turns=0.16 * side,
                burr_amp=2.4,
                oval_ratio=0.90,
                name="upper_crown_horn",
            )
        )

    # ------------------------------------------------------------------
    # 2. SECONDARY CHEEK/TEMPLE HORNS (graceful J/sabre curve lifted +3.5 mm Z!)
    # ------------------------------------------------------------------
    sy = p.sec_horn_y_sweep
    srb = p.sec_horn_base_r
    sec_pts_r = [
        (35.0, 8.0, 98.5),
        (53.0, 0.24 * sy, 109.0),
        (68.5, 0.52 * sy, 119.5),
        (78.5, 0.80 * sy, 131.0),
        (p.sec_horn_tip_x, sy, p.sec_horn_tip_z),
    ]
    sec_rads = [srb * 1.10, srb * 0.96, srb * 0.76, srb * 0.46, 1.05]
    sec_r = sweep_stepped_keratin_horn(
        sec_pts_r,
        sec_rads,
        n_samples=48,
        n_circ=30,
        rib_amp=p.sec_horn_rib_amp,
        rib_count=p.sec_horn_rib_count,
        rib_end_s=0.72,
        flute_n=10,
        flute_amp=0.45,
        burr_amp=1.6,
        oval_ratio=0.92,
        name="sec_cheek_horn",
    )
    parts.append(sec_r)
    parts.append(_mirror_x_manifold(sec_r))

    # ------------------------------------------------------------------
    # 3. LOWER TEMPORAL SPURS (lifted +2.5 mm Z -> dead-on blueprint angle!)
    # ------------------------------------------------------------------
    spur_pts_r = [
        (38.0, 6.0, 86.5),
        (54.5, 14.0, 89.8),
        (p.spur_tip_x, 22.0, 93.2),
    ]
    spur_r = sweep_stepped_keratin_horn(
        spur_pts_r, [7.8, 4.8, 1.25], n_samples=20, n_circ=22,
        rib_amp=0.0, rib_count=0, flute_n=8, flute_amp=0.28, burr_amp=0.8, name="temporal_spur"
    )
    parts.append(spur_r)
    parts.append(_mirror_x_manifold(spur_r))

    # ------------------------------------------------------------------
    # 4. RAZOR-CRISP, CLEANLY SEPARATED DRAGON FANGS (14 upper + 12 lower!)
    #    Neat short upper incisors + HUGE 21mm upper canines framing tall dark roar void!
    # ------------------------------------------------------------------
    sn_y = -p.snout_length_mm
    sw = p.snout_width_scale
    mw_s = p.mandible_width_scale / 0.72
    fl = p.fang_length_scale
    fr = p.fang_radius_scale
    dz = p.jaw_open_z_drop

    def _add_bilateral_fang(
        x: float, y: float, z: float, tip_dir: Sequence[float], length: float, base_r: float,
        curve_dir: Sequence[float], curve_amt: float, collar_r: float = 0.0,
    ) -> None:
        fg = build_analytical_fang(
            (x, y, z), tip_dir, length_mm=length * fl, base_r=base_r * fr,
            curve_dir=curve_dir, curve_amt=curve_amt * fl, segs=14,
        )
        parts.append(fg)
        parts.append(_mirror_x_manifold(fg))
        if collar_r > 0.0:
            col = mf.Manifold.sphere(collar_r * fr, circular_segments=14).scale([1.0, 1.0, 0.55]).translate([x, y, z + 0.8])
            parts.append(col)
            parts.append(_mirror_x_manifold(col))

    # --- UPPER TEETH: Short crisp incisors under raised arch + MASSIVE separated canines! ---
    _add_bilateral_fang(3.0 * sw, sn_y + 1.0, 44.8, (0.03, 0.14, -1.0), 7.6, 1.9, (0.0, 1.0, 0.0), 1.3, collar_r=2.2)
    _add_bilateral_fang(8.0 * sw, sn_y + 2.5, 44.8, (0.05, 0.12, -1.0), 6.2, 1.6, (0.0, 1.0, 0.0), 1.1, collar_r=1.9)
    # 2 MASSIVE RAZOR-SHARP UPPER CANINE FANGS framing the tall dark roaring cavern!
    _add_bilateral_fang(14.6 * sw, sn_y + 5.5, 44.6, (-0.07, 0.15, -1.0), 22.0, 3.85, (-0.20, 0.95, 0.0), 3.6, collar_r=4.4)
    # 4 crisp separated upper cheek premolars/molars receding smoothly along elongated maxilla!
    for cx, cy, cz, clen, crad in (
        (19.8, sn_y + 17.0, 45.2, 12.0, 2.2),
        (23.5, sn_y + 30.0, 46.8, 10.2, 2.0),
        (26.8, sn_y + 44.0, 48.8, 8.8, 1.8),
        (29.8, sn_y + 58.0, 51.5, 7.4, 1.6),
    ):
        _add_bilateral_fang(cx * sw, cy, cz, (-0.05, 0.20, -1.0), clen, crad, (0.0, 1.0, 0.0), 1.4, collar_r=crad * 1.15)

    # --- LOWER TEETH: Crisp slender separated lower incisors & prominent lower canines! ---
    mw_s = p.mandible_width_scale / 0.74
    _add_bilateral_fang(2.6 * mw_s, sn_y + 11.5, 13.0 + dz, (0.03, 0.10, 1.0), 6.8, 1.55, (0.0, 1.0, 0.0), 1.0, collar_r=1.8)
    _add_bilateral_fang(6.2 * mw_s, sn_y + 13.5, 13.8 + dz, (0.05, 0.12, 1.0), 8.6, 1.80, (0.0, 1.0, 0.0), 1.2, collar_r=2.1)
    # 2 PROMINENT SLENDER LOWER CANINES rising clean medial to upper canines!
    _add_bilateral_fang(10.2 * mw_s, sn_y + 17.5, 15.0 + dz, (0.06, 0.14, 1.0), 14.5, 2.55, (0.0, 1.0, 0.0), 2.1, collar_r=2.9)
    # 4 crisp receding lower cheek teeth along elongated mandible!
    for cx, cy, cz, clen, crad in (
        (14.2, sn_y + 28.0, 18.2 + dz * 0.8, 9.6, 1.95),
        (17.8, sn_y + 40.0, 22.0 + dz * 0.65, 8.4, 1.75),
        (21.0, sn_y + 52.0, 26.2 + dz * 0.5, 7.2, 1.55),
        (23.8, sn_y + 64.0, 30.8 + dz * 0.35, 6.2, 1.40),
    ):
        _add_bilateral_fang(cx * mw_s, cy, cz, (0.04, 0.18, 1.0), clen, crad, (0.0, 1.0, 0.0), 1.3, collar_r=crad * 1.15)

    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def build_dragon_skull(
    params: Optional[DragonSkullParams] = None,
    out_stl: Optional[Path] = None,
) -> mf.Manifold:
    """Assemble the complete watertight Dragon Skull manifold and optionally export binary STL."""
    p = params or DragonSkullParams()
    cranium = _build_skull_cranium_sdf(p)
    cranium = _apply_fossil_bone_grain_and_sutures(cranium, p)
    overlays = _build_analytical_horns_and_fangs(p)

    fused = cranium + overlays
    comps = fused.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        fused = comps[0]

    # Seat bottom of chin cleanly at Z = 0.0, centered in X
    x0, y0, z0, x1, y1, z1 = fused.bounding_box()
    fused = fused.translate([-0.5 * (x0 + x1), 0.0, -z0])

    if out_stl is not None:
        out_stl = Path(out_stl)
        out_stl.parent.mkdir(parents=True, exist_ok=True)
        export_binary_stl_from_manifold(
            fused,
            out_stl,
            keep_largest_island=True,
            max_tris=p.final_max_tris,
        )
        out_stl.with_suffix(".params.json").write_text(json.dumps(p.to_dict(), indent=2), encoding="utf-8")

    return fused


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--edge-length", type=float, default=1.15)
    args = ap.parse_args()
    p = DragonSkullParams(edge_length=args.edge_length)
    build_dragon_skull(p, Path(args.out))
    print("WROTE:", args.out)
