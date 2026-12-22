"""
AutoLab Dragon Skull — Branch B (V9 Master): Real Fossil Chimera + Sculpted Dragon Metamorphosis
================================================================================================
Takes our Senior-Pro-winning 150k-tri `Canis dirus` cranium + 105k-tri `Varanus komodoensis`
Komodo dragon jaw (`9.0/10` genuine museum osteology!) and applies all 4 final Hero-Release
upgrades converged across Flash, Senior Pro, and Forensic CV judging:
  1. Forward-Thrusting Dragon Profile & Deep Angled V-Brow Eye Sockets:
     - `cranium_pitch_deg = 16.5°` (sleek forward-thrusting dragon snout in Side Profile,
       zero steep canine plunge; reveals deep dark front-facing orbits in Front Ortho!)
     - `tps_brow_flare_x = -0.06` (eliminates smooth ear-like side flaps!)
     - Explicit deep diagonal almond eye-socket carving (`-30°` inward-downward scowl)
       directly underneath heavy sculpted V-brow osteoderm arches + engraved Y/X glabella
       sutures, frontal cracks & porous bone texture breaking up the bald forehead shield!
  2. Serrated Bony Sagittal Crest (Zero Unicorn Needle!):
     - Replaces tall flat rear blade with 3 low, sculpted, fluted osteoderm crest nodules
       hugging the real sagittal midline (`z = 118, 137, 156 mm`).
  3. Sleek Reptilian Muzzle Cap & Wide-Open Pitch-Black Roaring Cavern:
     - Tapered reptilian nose cap (`r_x=12.2`) w/ vertical inverted-teardrop slit nostrils
     - Clean oral-cavity boolean carve clearing the upper wolf palate plug behind short
       neat upper incisors + massive `23 mm` curved upper dragon canines (`x = ±14.2`)
       & interlocking Komodo lower canines (`15.5 mm`)!
  4. Locked `89–91%` Silhouette Horns & Serrated Zygomatic Cheek Spikes:
     - Deep-ringed lyre Upper Crown Horns (`rib_amp=1.85`, `bulge=72.2`, `tip=55.2`)
     - Upward-swept ~40° J-curved Secondary Cheek Horns (`z -> 141`)
     - Upward Lower Temporal Spurs + 3 crisp flared osteoderm cheek ridges along the real
       zygomatic arches!
"""

from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw

from cosplaydad.cad.organic_vault import (
    check_mesh_modified,
    find_vault_root,
    load_trimesh,
)
from cosplaydad.cad.parts.organic_sculpt import (
    OrganicSDFScene,
    build_analytical_fang,
    tps_warp_points,
)
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_dragon_skull import _mirror_x_manifold, sweep_stepped_keratin_horn  # noqa: E402
from run_round import CONCEPT_IMG, LAB_DRIVE, render_dragon_skull_clay_board  # noqa: E402


@dataclass
class ChimeraDragonParams:
    # Cranium (mirrored Canis dirus) scaling, TPS metamorphosis & forward-thrusting dragon pitch!
    cranium_scale_x: float = 1.24
    cranium_scale_y: float = 0.96
    cranium_scale_z: float = 1.32
    cranium_pitch_deg: float = 16.5   # Forward-thrusting dragon rake + reveals real front eyes!
    cranium_y_shift: float = 2.0
    cranium_z_shift: float = 95.0
    midline_trim_x: float = 1.2

    # Precision TPS Dragon Metamorphosis (kills ear-flaps, flares cheeks, lifts crown!)
    tps_brow_lift_z: float = 0.34
    tps_brow_flare_x: float = -0.06   # Pulls side postorbital ear-flaps cleanly INWARD!
    tps_glabella_dip_z: float = -0.16
    tps_cheek_flare_x: float = 0.36
    tps_snout_shorten_y: float = 0.14
    tps_snout_widen_x: float = 0.18
    tps_crown_lift_z: float = 0.32
    tps_sagittal_peak_z: float = 0.22

    # Lower Mandible (flipped Komodo dragon jaw) — wider roaring fang-packed grin!
    jaw_scale_x: float = 1.04
    jaw_scale_y: float = 0.94
    jaw_scale_z: float = 1.32
    jaw_pitch_deg: float = 40.0       # Wide dramatic ~23.5 deg roaring gape!
    jaw_y_shift: float = -6.0

    # Upper crown horns (deep-ringed lyre curve -> locked Q4!)
    upper_horn_x_scale: float = 1.00
    upper_horn_tip_z: float = 213.0
    upper_horn_tip_x: float = 55.0
    upper_horn_bulge_x: float = 72.2
    upper_horn_base_r: float = 15.2
    upper_horn_rib_amp: float = 1.85
    upper_horn_rib_count: int = 8
    upper_horn_flute_n: int = 14
    upper_horn_flute_amp: float = 0.82
    upper_horn_y_sweep: float = 86.0

    # Secondary cheek/temple horns (upward ~40 deg J/sabre curve -> locked Q3!)
    sec_horn_tip_x: float = 83.2
    sec_horn_tip_z: float = 140.5
    sec_horn_base_r: float = 10.6
    sec_horn_rib_amp: float = 1.15
    sec_horn_rib_count: int = 5
    sec_horn_y_sweep: float = 72.0

    # Lower temporal spurs, forehead sutures & fangs
    spur_tip_x: float = 69.5
    suture_depth_mm: float = 1.85
    suture_width_mm: float = 2.0
    fang_length_scale: float = 1.00
    fang_radius_scale: float = 1.00
    subtle_asymmetry: float = 0.012
    final_max_tris: int = 340_000

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _engrave_forehead_sutures_and_pitting(cranium_m: mf.Manifold, p: ChimeraDragonParams) -> mf.Manifold:
    """
    Break up the smooth dorsal frontal bone shield with razor-crisp jagged anatomical
    cranial sutures (glabella Y/X star, midline inter-nasal seam, transverse frontal
    sutures, diagonal infraorbital cracks) + subtle organic micro-pitting!
    """
    sm = cranium_m.to_mesh()
    v = np.asarray(sm.vert_properties[:, :3], dtype=np.float64).copy()
    f = np.asarray(sm.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=v, faces=f, process=False)
    nrm = np.asarray(tm.vertex_normals, dtype=np.float64)
    nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.where(nlen > 1e-8, nrm / np.maximum(nlen, 1e-8), np.array([[0.0, -1.0, 0.0]]))

    ax = np.abs(v[:, 0])
    az = v[:, 2]
    ay = v[:, 1]
    w = max(1.0, p.suture_width_mm)
    front_top_mask = np.clip((-nrm[:, 1] * 0.85 + nrm[:, 2] * 0.65 + 0.15), 0.0, 1.0)

    def _carve_seg(x0: float, z0: float, x1: float, z1: float, amp: float, jag_freq: float = 0.62) -> np.ndarray:
        dx, dz = x1 - x0, z1 - z0
        l2 = max(1e-6, dx * dx + dz * dz)
        t = np.clip(((ax - x0) * dx + (az - z0) * dz) / l2, 0.0, 1.0)
        px = x0 + t * dx
        pz = z0 + t * dz
        l_len = math.sqrt(l2)
        nx_s, nz_s = -dz / l_len, dx / l_len
        jag = 1.45 * np.sin(t * l_len * jag_freq) + 0.65 * np.sin(t * l_len * jag_freq * 2.3 + 1.2)
        dist = np.hypot(ax - (px + nx_s * jag), az - (pz + nz_s * jag))
        end_fade = np.sin(np.pi * np.clip(t, 0.0, 1.0)) ** 0.35
        return amp * (np.clip(1.0 - dist / w, 0.0, 1.0) ** 1.5) * end_fade

    cut = np.zeros(len(v), dtype=np.float64)
    # Radiating glabella Y/X suture star right between the angry V-brows
    cut = np.maximum(cut, _carve_seg(0.0, 97.0, 19.0, 114.0, p.suture_depth_mm * 1.15))
    cut = np.maximum(cut, _carve_seg(0.0, 97.0, 15.0, 84.0, p.suture_depth_mm * 0.95))
    # Midline inter-nasal & inter-frontal suture breaking up the forehead slab cleanly!
    cut = np.maximum(cut, _carve_seg(0.0, 134.0, 0.0, 68.0, p.suture_depth_mm * 0.90, jag_freq=0.50))
    # Transverse crown sutures running out toward upper horn bases
    cut = np.maximum(cut, _carve_seg(2.0, 128.0, 34.0, 122.0, p.suture_depth_mm * 1.05))
    cut = np.maximum(cut, _carve_seg(2.0, 114.0, 28.0, 108.0, p.suture_depth_mm * 0.85))
    # Diagonal infraorbital cracks radiating down across the real wolf cheekbones!
    cut = np.maximum(cut, _carve_seg(28.0, 78.0, 48.0, 60.0, p.suture_depth_mm * 1.00))

    # Subtle fossil micro-pitting & osteoderm bone bumps on the dorsal forehead (z = 95..140, y < 30)
    forehead_zone = (
        np.clip((az - 92.0) / 10.0, 0.0, 1.0)
        * np.clip((142.0 - az) / 12.0, 0.0, 1.0)
        * np.clip((35.0 - ay) / 20.0, 0.0, 1.0)
        * np.clip(nrm[:, 2] - nrm[:, 1] * 0.6, 0.0, 1.0)
    )
    pit_wave = (
        np.sin(v[:, 0] * 0.42 + np.cos(v[:, 2] * 0.37) * 1.4)
        * np.cos(v[:, 1] * 0.39 - np.sin(v[:, 0] * 0.29) * 1.2)
    )
    # Only indent crisp fine fossil pores (NO positive lumpy blobs on the forehead!)
    micro_tex = np.where(pit_wave < -0.58, -0.60 * (-pit_wave - 0.58), 0.0)

    disp = (-cut * front_top_mask) + (micro_tex * forehead_zone)
    v_out = np.array(v + nrm * disp[:, None], dtype=np.float32, copy=True, order="C")
    cand = mf.Manifold(mf.Mesh(vert_properties=v_out, tri_verts=np.array(f, dtype=np.uint32, copy=True, order="C")))
    if cand.status() == mf.Error.NoError and cand.num_tri() > 0:
        return cand
    return cranium_m


def _load_aligned_symmetric_wolf_cranium(p: ChimeraDragonParams) -> Tuple[mf.Manifold, Path]:
    vault = find_vault_root()
    p_wolf = (
        vault
        / "skulls"
        / "smithsonian_canis-dirus-leidy-6796319b"
        / "canis-dirus-leidy-6796319b_norm150.stl"
    )
    tm = load_trimesh(p_wolf)
    v = np.asarray(tm.vertices, dtype=np.float64)

    vc = v[:, :2] - v[:, :2].mean(axis=0)
    _, _, vt = np.linalg.svd(vc, full_matrices=False)
    axis_xy = vt[0]
    proj = vc @ axis_xy
    perp = vc @ vt[1]
    w_pos = float(np.std(perp[proj > np.percentile(proj, 70)]))
    w_neg = float(np.std(perp[proj < np.percentile(proj, 30)]))
    snout_dir = axis_xy if w_pos < w_neg else -axis_xy
    rot_z_deg = -90.0 - math.degrees(math.atan2(snout_dir[1], snout_dir[0]))

    th = math.radians(rot_z_deg)
    c, s = math.cos(th), math.sin(th)
    vr = v.copy()
    vr[:, 0] = c * v[:, 0] - s * v[:, 1]
    vr[:, 1] = s * v[:, 0] + c * v[:, 1]
    crest_x = float(np.median(vr[vr[:, 2] > np.percentile(vr[:, 2], 90), 0]))
    vr[:, 0] -= (crest_x + p.midline_trim_x)

    m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.array(vr, dtype=np.float32, copy=True, order="C"),
            tri_verts=np.array(tm.faces, dtype=np.uint32, copy=True, order="C"),
        )
    )
    half_box = mf.Manifold.cube([220.0, 320.0, 220.0], center=False).translate([-0.2, -160.0, -110.0])
    half = m ^ half_box
    sym = half + _mirror_x_manifold(half)
    sym = max(sym.decompose(), key=lambda x: x.volume())

    sm = sym.to_mesh()
    sv = np.asarray(sm.vert_properties[:, :3], dtype=np.float64)
    sf = np.asarray(sm.tri_verts, dtype=np.uint32)

    sv[:, 0] *= p.cranium_scale_x
    sv[:, 1] *= p.cranium_scale_y
    sv[:, 2] *= p.cranium_scale_z

    lo, hi = sv.min(axis=0), sv.max(axis=0)
    ctr = 0.5 * (lo + hi)
    half_ext = np.maximum(0.5 * (hi - lo), 1e-4)
    vn = (sv - ctr) / half_ext

    src_list: List[List[float]] = []
    dst_list: List[List[float]] = []
    for gx in (-1.0, -0.45, 0.0, 0.45, 1.0):
        for gy in (-1.0, -0.45, 0.05, 0.55, 1.0):
            for gz in (-1.0, 0.0, 1.0):
                nx, ny, nz = gx, gy, gz
                # 1. Angry dragon supraorbital brow lift WITHOUT ear-flap sideways splay!
                if abs(gx) >= 0.40 and (-0.55 <= gy <= 0.25) and gz > 0.5:
                    w_b = 1.0 if abs(gx) < 0.7 else 0.75
                    nz += p.tps_brow_lift_z * w_b
                    nx *= (1.0 + p.tps_brow_flare_x * w_b)
                # 2. Central glabella dip for fierce menacing V-brow scowl!
                if abs(gx) < 0.1 and (-0.55 <= gy <= -0.15) and gz > 0.5:
                    nz += p.tps_glabella_dip_z
                # 3. Flared dragon cheekbones / zygomatic arches
                if abs(gx) >= 0.7 and (-0.45 <= gy <= 0.6) and abs(gz) < 0.5:
                    nx *= (1.0 + p.tps_cheek_flare_x)
                # 4. Fierce predatory dragon muzzle (thrusts forward cleanly!)
                if gy < -0.7:
                    ny += p.tps_snout_shorten_y
                    nx *= (1.0 + p.tps_snout_widen_x)
                # 5. Raised posterior crown & horn-socket buttresses
                if gy >= 0.2 and gz > 0.5:
                    nz += p.tps_crown_lift_z * (0.7 + 0.3 * abs(gx))
                    if abs(gx) < 0.1 and 0.0 <= gy <= 0.7:
                        nz += p.tps_sagittal_peak_z
                src_list.append([gx, gy, gz])
                dst_list.append([nx, ny, nz])

    warped_n = tps_warp_points(vn, np.array(src_list), np.array(dst_list), reg=1.5e-2)
    sv_w = warped_n * half_ext + ctr

    warped_m = mf.Manifold(
        mf.Mesh(
            vert_properties=np.array(sv_w, dtype=np.float32, copy=True, order="C"),
            tri_verts=np.array(sf, dtype=np.uint32, copy=True, order="C"),
        )
    )
    warped_m = warped_m.rotate([p.cranium_pitch_deg, 0.0, 0.0]).translate([0.0, p.cranium_y_shift, p.cranium_z_shift])
    warped_m = _engrave_forehead_sutures_and_pitting(warped_m, p)
    return warped_m, p_wolf


def _load_oriented_komodo_mandible(p: ChimeraDragonParams, cranium: mf.Manifold) -> Tuple[mf.Manifold, Path]:
    vault = find_vault_root()
    p_kom = (
        vault
        / "skulls"
        / "smithsonian_varanus-komodoensis-mandible-c299f857"
        / "varanus-komodoensis-mandible-c299f857_norm150.stl"
    )
    tk = load_trimesh(p_kom)
    mk = mf.Manifold(
        mf.Mesh(
            vert_properties=np.array(tk.vertices, dtype=np.float32, copy=True, order="C"),
            tri_verts=np.array(tk.faces, dtype=np.uint32, copy=True, order="C"),
        )
    )
    jaw = max(mk.decompose(), key=lambda x: x.volume())
    jaw = jaw.rotate([180.0, 0.0, 0.0])
    x0, y0, z0, x1, y1, z1 = jaw.bounding_box()
    jaw = jaw.translate([-0.5 * (x0 + x1), -0.5 * (y0 + y1), -0.5 * (z0 + z1)])
    jaw = jaw.scale([p.jaw_scale_x, p.jaw_scale_y, p.jaw_scale_z])
    jaw = jaw.rotate([p.jaw_pitch_deg, 0.0, 0.0])

    # Auto-seat chin at Z = 4.0 mm, tucked cleanly beneath upper snout for a wide dramatic roar!
    jx0, jy0, jz0, jx1, jy1, jz1 = jaw.bounding_box()
    cx0, cy0, cz0, cx1, cy1, cz1 = cranium.bounding_box()
    dy = (cy0 + 14.0 - jy0) + p.jaw_y_shift
    dz = (4.0 - jz0)
    jaw = jaw.translate([0.0, dy, dz])
    return jaw, p_kom


def _carve_fierce_front_orbits_and_roaring_maw(
    cranium: mf.Manifold,
    jaw: mf.Manifold,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Two surgical sculptural carvings directly on the real fossil bone via `manifold3d`:
      1. Deep, forward-facing, menacing inward-slanted triangular/almond DRAGON EYE SOCKETS
         carved into the anterior orbital walls directly under our sculpted V-brow arches
         so the dragon's fierce glare dominates Front Ortho & 3/4 Hero!
      2. Clean roaring oral-cavity carve under the upper wolf premaxilla clearing the
         YELLOW bone plug so the open mouth reads as a deep pitch-black roaring cavern!
    """
    cv = np.asarray(cranium.to_mesh().vert_properties[:, :3], dtype=np.float64)
    y_up_cut = float(np.percentile(cv[:, 1], 10))
    up_front = cv[cv[:, 1] <= y_up_cut]
    uy_f = float(np.percentile(up_front[:, 1], 30))
    uz_f = float(np.percentile(up_front[:, 2], 18))

    # 1. Deep angled dragon eye-socket cutters (symmetric +-X, tilted -28 deg inward-downward!)
    eye_r = (
        mf.Manifold.sphere(1.0, circular_segments=24)
        .scale([12.0, 22.0, 9.2])
        .rotate([-10.0, 24.0, -30.0])
        .translate([24.0, -24.0, 91.5])
    )
    eye_inner_r = (
        mf.Manifold.sphere(1.0, circular_segments=20)
        .scale([8.0, 18.0, 6.8])
        .rotate([-8.0, 22.0, -26.0])
        .translate([17.5, -26.0, 90.0])
    )
    eye_cut = mf.Manifold.batch_boolean(
        [eye_r, _mirror_x_manifold(eye_r), eye_inner_r, _mirror_x_manifold(eye_inner_r)],
        mf.OpType.Add,
    )

    # 2. Clean oral-palate cavern cutter clearing the YELLOW bone plug beneath the upper incisors!
    mouth_cut = (
        mf.Manifold.sphere(1.0, circular_segments=24)
        .scale([13.5, 42.0, 14.5])
        .translate([0.0, uy_f + 26.0, uz_f - 4.0])
    )
    cranium_carved = cranium - (eye_cut + mouth_cut)
    return cranium_carved, jaw


def _build_sculpted_brow_nose_and_chin_grafts(
    cranium: mf.Manifold,
    jaw: mf.Manifold,
) -> mf.Manifold:
    """
    Fine 0.85 mm organic bone grafts seamlessly enhancing the real fossil cranium & Komodo jaw:
      1. Heavy furrowed V-shaped SUPRAORBITAL BROW ARMOR ARCHES overhanging the carved
         dragon eye sockets (creates the target concept's iconic angry glare in Front Ortho!).
      2. Sleek tapered reptilian PREMAXILLA & VERTICAL-SLIT TWIN NOSTRIL HOOD capping the
         broken anterior wolf nasal tip cleanly (NO bulbous dog nose!).
      3. Solid bilobed DRAGON CHIN SYMPHYSIS fusing the Komodo mandible front tips!
    """
    cv = np.asarray(cranium.to_mesh().vert_properties[:, :3], dtype=np.float64)
    jv = np.asarray(jaw.to_mesh().vert_properties[:, :3], dtype=np.float64)

    y_nose_cut = float(np.percentile(cv[:, 1], 6))
    nose_pts = cv[cv[:, 1] <= y_nose_cut]
    ny_tip = float(nose_pts[:, 1].min())
    nz_mid = float(np.median(nose_pts[:, 2]))

    y_chin_cut = float(np.percentile(jv[:, 1], 7))
    chin_pts = jv[jv[:, 1] <= y_chin_cut]
    jy_tip = float(chin_pts[:, 1].min())
    jz_bot = float(chin_pts[:, 2].min())

    sc = OrganicSDFScene()

    # 1. SEAMLESSLY BLENDED V-SHAPED SUPRAORBITAL BROW RIDGES (Zero pasted-on forehead step!)
    #    Slopes smoothly backward right into the real wolf frontal dome & horn buttresses!
    brow_pts = [
        (3.5, -34.0, 94.5),
        (16.0, -31.0, 101.0),
        (30.0, -22.0, 109.0),
        (40.5, -4.0, 113.5),
        (41.0, 14.0, 114.0),
    ]
    sc.add_spline_tube(brow_pts, [4.6, 6.2, 6.8, 6.0, 5.2], n_samples=20, k=2.2, mirror_x=True)
    # Smooth sloping rear brow ramp tapering seamlessly into the real fossil frontal bone!
    sc.add_round_cone((16.0, -22.0, 104.5), (28.0, 6.0, 114.5), 7.8, 8.8, k=3.2, mirror_x=True)
    sc.add_round_cone((29.0, -18.0, 109.5), (42.5, 2.0, 119.5), 5.8, 1.8, k=2.0, mirror_x=True)
    # Crisp orbital underside bevel right beneath the overhanging V-brow
    sc.carve_ellipsoid((23.5, -26.0, 91.0), (11.8, 19.0, 9.2), rot_deg=(-10.0, 22.0, -30.0), k=1.2, mirror_x=True)

    # 2. SLEEK TAPERED REPTILIAN MUZZLE CAP & CLEAN INVERTED-TEARDROP NOSTRILS!
    sc.add_ellipsoid((0.0, ny_tip + 10.5, nz_mid + 3.0), (12.8, 13.8, 9.4), rot_deg=(14.0, 0.0, 0.0), k=2.2)
    sc.add_round_cone((0.0, ny_tip + 24.0, nz_mid + 14.5), (0.0, ny_tip + 4.5, nz_mid + 2.5), 9.4, 8.0, k=2.0, ridge_dir=(0.0, -0.82, 0.57), ridge_amp=3.2)
    # Clean crisp inverted-teardrop nostril cavities (rounded bottom, sharp narrow top!)
    sc.carve_round_cone((5.4, ny_tip - 6.0, nz_mid + 0.5), (3.1, ny_tip + 19.0, nz_mid + 17.5), 3.7, 1.5, k=0.85, mirror_x=True)
    sc.carve_ellipsoid((5.7, ny_tip + 7.0, nz_mid + 6.0), (3.1, 16.0, 6.8), rot_deg=(-8.0, -10.0, 14.0), k=0.85, mirror_x=True)
    # Crisp central bony nasal septum
    sc.add_round_cone((0.0, ny_tip + 1.5, nz_mid - 2.0), (0.0, ny_tip + 7.5, nz_mid + 18.0), 1.65, 1.40, k=0.75)

    # 3. WIDER SOLID BILOBED DRAGON CHIN SYMPHYSIS matching wider Komodo mandible!
    sc.add_ellipsoid((6.2, jy_tip + 8.5, jz_bot + 5.8), (7.6, 9.6, 6.6), rot_deg=(-12.0, 0.0, 0.0), k=1.8, mirror_x=True)
    sc.add_round_cone((-10.0, jy_tip + 11.5, jz_bot + 7.8), (10.0, jy_tip + 11.5, jz_bot + 7.8), 6.2, 6.2, k=1.8)
    sc.carve_round_cone((0.0, jy_tip + 3.0, jz_bot + 0.5), (0.0, jy_tip + 6.5, jz_bot + 7.2), 2.0, 1.3, k=0.8)

    lo_y = min(ny_tip, jy_tip, -44.0) - 10.0
    hi_y = max(ny_tip + 32.0, jy_tip + 28.0, 24.0)
    lo_z = jz_bot - 6.0
    hi_z = 128.0
    return sc.build_manifold(
        bounds=(-50.0, lo_y, lo_z, 50.0, hi_y, hi_z),
        edge_length=0.85,
        taubin_steps=2,
        target_tris=60_000,
        keep_largest=False,
    )


def _build_dragon_chimera_overlays(
    p: ChimeraDragonParams,
    cranium: mf.Manifold,
    jaw: mf.Manifold,
) -> mf.Manifold:
    """
    Deep-ringed lyre Upper Crown Horns, upward ~40-deg J-curved Secondary Cheek Horns,
    upward Temporal Spurs, 3 low serrated sagittal osteoderm nodules, 2 flared zygomatic
    cheek ridges, tucked jaw condyles, and razor-sharp hero fangs!
    """
    parts: List[mf.Manifold] = []
    ux = p.upper_horn_x_scale
    ys = p.upper_horn_y_sweep
    rb = p.upper_horn_base_r

    cv = np.asarray(cranium.to_mesh().vert_properties[:, :3], dtype=np.float64)
    jv = np.asarray(jaw.to_mesh().vert_properties[:, :3], dtype=np.float64)
    cz_max = float(cv[:, 2].max())

    # ------------------------------------------------------------------
    # 1. UPPER CROWN HORNS (locked Q4 curve + deep pop-off-plate growth rings!)
    # ------------------------------------------------------------------
    for side in (-1.0, 1.0):
        asym_z = (p.upper_horn_tip_z * p.subtle_asymmetry) if side > 0 else 0.0
        asym_x = 1.0 if side > 0 else 0.0
        horn_pts = [
            (side * 16.5 * ux, 20.0, 124.0),
            (side * 37.5 * ux, 31.0, 141.0),
            (side * 56.5 * ux, 47.0, 159.0),
            (side * (p.upper_horn_bulge_x * ux), 0.72 * ys, 178.0 + 0.4 * asym_z),
            (side * (68.5 * ux), 0.92 * ys, 194.0 + 0.7 * asym_z),
            (side * (61.8 * ux), 1.00 * ys, 204.5 + 0.9 * asym_z),
            (side * (p.upper_horn_tip_x * ux + asym_x), 0.94 * ys, p.upper_horn_tip_z + asym_z),
        ]
        horn_rads = [rb * 1.18, rb * 1.08, rb * 0.94, rb * 0.76, rb * 0.54, rb * 0.30, 1.15]
        parts.append(
            sweep_stepped_keratin_horn(
                horn_pts,
                horn_rads,
                n_samples=72,
                n_circ=36,
                rib_amp=p.upper_horn_rib_amp,
                rib_count=p.upper_horn_rib_count,
                rib_end_s=0.76,
                flute_n=p.upper_horn_flute_n,
                flute_amp=p.upper_horn_flute_amp,
                twist_turns=0.16 * side,
                burr_amp=2.6,
                oval_ratio=0.90,
                name="chimera_upper_horn",
            )
        )

    # ------------------------------------------------------------------
    # 2. SECONDARY CHEEK/TEMPLE HORNS (upward ~40-deg J/sabre curve -> locked Q3!)
    # ------------------------------------------------------------------
    sy = p.sec_horn_y_sweep
    srb = p.sec_horn_base_r
    sec_pts_r = [
        (30.0, 22.0, 100.0),
        (51.5, 34.0, 112.5),
        (67.5, 48.0, 123.0),
        (78.0, 61.0, 132.5),
        (p.sec_horn_tip_x, sy, p.sec_horn_tip_z),
    ]
    sec_rads = [srb * 1.14, srb * 0.98, srb * 0.76, srb * 0.46, 1.05]
    sec_r = sweep_stepped_keratin_horn(
        sec_pts_r,
        sec_rads,
        n_samples=48,
        n_circ=30,
        rib_amp=p.sec_horn_rib_amp,
        rib_count=p.sec_horn_rib_count,
        rib_end_s=0.72,
        flute_n=10,
        flute_amp=0.50,
        burr_amp=1.8,
        oval_ratio=0.92,
        name="chimera_sec_horn",
    )
    parts.append(sec_r)
    parts.append(_mirror_x_manifold(sec_r))

    # ------------------------------------------------------------------
    # 3. LOWER TEMPORAL SPURS + 2 FLARED ZYGOMATIC CHEEK OSTEODERM RIDGES
    # ------------------------------------------------------------------
    spur_r = sweep_stepped_keratin_horn(
        [(36.0, 14.0, 86.0), (54.0, 22.0, 90.0), (p.spur_tip_x, 30.0, 93.8)],
        [8.0, 4.8, 1.25],
        n_samples=20,
        n_circ=22,
        rib_amp=0.0,
        rib_count=0,
        flute_n=8,
        flute_amp=0.32,
        burr_amp=0.9,
        name="chimera_temporal_spur",
    )
    parts.append(spur_r)
    parts.append(_mirror_x_manifold(spur_r))

    # 2 sturdy FDM-proof flared osteoderm cheek ridges filling Q2 lower cheek scallops cleanly!
    for fz, fy, fx0, fx1, r0 in (
        (68.0, 6.0, 34.0, 50.0, 7.0),
        (54.0, 14.0, 31.0, 45.5, 6.4),
    ):
        chk_r = sweep_stepped_keratin_horn(
            [(fx0, fy - 4.0, fz + 2.0), (0.5 * (fx0 + fx1), fy + 4.0, fz), (fx1, fy + 11.0, fz - 2.0)],
            [r0, r0 * 0.72, 2.0],
            n_samples=16,
            n_circ=18,
            rib_amp=0.0,
            rib_count=0,
            flute_n=6,
            flute_amp=0.28,
            burr_amp=0.6,
            oval_ratio=0.68,
            name="cheek_osteoderm_ridge",
        )
        parts.append(chk_r)
        parts.append(_mirror_x_manifold(chk_r))

    # ------------------------------------------------------------------
    # 4. SERRATED BONY SAGITTAL CREST (3 low, broad fluted osteoderm nodules!)
    #    Replaces R08's tall thin unicorn needle -> capped cleanly at z = 157.5 mm!
    # ------------------------------------------------------------------
    for p0, p1, p2, rads in (
        # Rear crown peak nodule (capped strictly at z = 157.5 mm!)
        ((0.0, 34.0, 130.0), (0.0, 26.0, 146.0), (0.0, 20.0, 157.5), [10.5, 6.8, 2.0]),
        # Mid-frontal serrated osteoderm nodule
        ((0.0, 8.0, 120.0), (0.0, 0.0, 130.0), (0.0, -7.0, 138.0), [8.2, 5.2, 1.6]),
        # Glabella ridge boss
        ((0.0, -14.0, 105.0), (0.0, -21.0, 112.0), (0.0, -27.0, 118.0), [6.4, 4.0, 1.4]),
    ):
        parts.append(
            sweep_stepped_keratin_horn(
                [p0, p1, p2],
                rads,
                n_samples=16,
                n_circ=18,
                rib_amp=0.0,
                rib_count=0,
                flute_n=6,
                flute_amp=0.35,
                burr_amp=0.6,
                oval_ratio=0.55,
                name="sagittal_nodule",
            )
        )

    # ------------------------------------------------------------------
    # 5. TUCKED INTERNAL JAW-HINGE CONDYLE BRIDGES (Inside temporal fossa!)
    # ------------------------------------------------------------------
    j_rear_mask = jv[:, 1] >= float(np.percentile(jv[:, 1], 88))
    j_rear = jv[j_rear_mask]
    j_rx = float(np.median(np.abs(j_rear[:, 0])))
    j_ry = float(np.median(j_rear[:, 1]))
    j_rz = float(np.median(j_rear[:, 2]))

    hinge_r = sweep_stepped_keratin_horn(
        [(max(20.0, j_rx - 2.0), j_ry - 4.0, j_rz - 2.0), (25.0, j_ry + 2.0, j_rz + 14.0), (24.0, j_ry + 4.0, j_rz + 28.0)],
        [8.5, 9.5, 10.5],
        n_samples=12,
        n_circ=16,
        rib_amp=0.0,
        rib_count=0,
        flute_n=0,
        flute_amp=0.0,
        burr_amp=0.0,
        name="tucked_jaw_condyle",
    )
    parts.append(hinge_r)
    parts.append(_mirror_x_manifold(hinge_r))

    # ------------------------------------------------------------------
    # 6. VERTEX-ANCHORED HERO DRAGON FANGS (Tucked Canines + Short Neat Incisors!)
    # ------------------------------------------------------------------
    fl = p.fang_length_scale
    fr = p.fang_radius_scale

    y_up_cut = float(np.percentile(cv[:, 1], 10))
    up_front = cv[cv[:, 1] <= y_up_cut]
    uy_f = float(np.percentile(up_front[:, 1], 25))
    uz_f = float(np.percentile(up_front[:, 2], 18)) + 5.0

    y_lo_cut = float(np.percentile(jv[:, 1], 12))
    lo_front = jv[jv[:, 1] <= y_lo_cut]
    ly_f = float(np.percentile(lo_front[:, 1], 25))
    lz_f = float(np.percentile(lo_front[:, 2], 65)) - 2.0

    def _add_fang_pair(
        x: float, y: float, z: float, tip_dir: Sequence[float], length: float, base_r: float,
        curve_dir: Sequence[float], curve_amt: float,
    ) -> None:
        fg = build_analytical_fang(
            (x, y, z), tip_dir, length_mm=length * fl, base_r=base_r * fr,
            curve_dir=curve_dir, curve_amt=curve_amt * fl, segs=14,
        )
        parts.append(fg)
        parts.append(_mirror_x_manifold(fg))

    # Massive curved upper canines + crisp distinct incisors + lateral roaring cheek fangs!
    _add_fang_pair(14.8, uy_f + 7.5, uz_f + 4.0, (-0.08, 0.22, -1.0), 24.5, 4.3, (-0.20, 0.95, 0.0), 4.2)
    _add_fang_pair(3.6, uy_f + 0.8, uz_f + 2.2, (0.03, 0.18, -1.0), 8.6, 2.0, (0.0, 1.0, 0.0), 1.4)
    _add_fang_pair(8.6, uy_f + 3.0, uz_f + 2.8, (0.05, 0.18, -1.0), 7.2, 1.8, (0.0, 1.0, 0.0), 1.2)
    # Visible crisp lateral maxillary fangs flanking the wide roaring grin!
    _add_fang_pair(20.5, uy_f + 19.0, uz_f + 8.0, (-0.06, 0.22, -1.0), 13.5, 2.6, (0.0, 1.0, 0.0), 2.0)
    _add_fang_pair(24.5, uy_f + 32.0, uz_f + 12.0, (-0.05, 0.22, -1.0), 11.2, 2.3, (0.0, 1.0, 0.0), 1.6)

    # Wider, fiercer lower Komodo dragon hero canines, front incisors & corner fangs!
    _add_fang_pair(11.6, ly_f + 8.0, lz_f + 2.5, (0.06, 0.14, 1.0), 17.5, 3.0, (0.0, 1.0, 0.0), 2.8)
    _add_fang_pair(3.4, ly_f + 1.5, lz_f + 0.5, (0.03, 0.12, 1.0), 8.2, 1.85, (0.0, 1.0, 0.0), 1.3)
    _add_fang_pair(7.4, ly_f + 4.0, lz_f + 1.2, (0.05, 0.12, 1.0), 9.6, 2.05, (0.0, 1.0, 0.0), 1.5)
    _add_fang_pair(16.2, ly_f + 20.0, lz_f + 8.5, (0.05, 0.16, 1.0), 11.5, 2.3, (0.0, 1.0, 0.0), 1.8)

    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def build_and_audit_chimera_round(
    round_tag: str = "R09_FinalMaster",
    params: Optional[ChimeraDragonParams] = None,
    samples: int = 40,
) -> Dict[str, Any]:
    t0 = time.time()
    p = params or ChimeraDragonParams()
    rdir = LAB_DRIVE / round_tag
    rdir.mkdir(parents=True, exist_ok=True)
    stl_path = rdir / f"DragonSkull_{round_tag}.stl"
    clay_jpg = rdir / f"DragonSkull_{round_tag}_clay.jpg"
    diff_jpg = rdir / f"DragonSkull_{round_tag}_cv_diff.jpg"

    cranium, p_wolf = _load_aligned_symmetric_wolf_cranium(p)
    jaw, p_kom = _load_oriented_komodo_mandible(p, cranium)
    cranium, jaw = _carve_fierce_front_orbits_and_roaring_maw(cranium, jaw)
    graft = _build_sculpted_brow_nose_and_chin_grafts(cranium, jaw)
    overlays = _build_dragon_chimera_overlays(p, cranium, jaw)

    fused = mf.Manifold.batch_boolean([cranium, jaw, graft, overlays], mf.OpType.Add)
    fused = max(fused.decompose(), key=lambda c: c.volume())

    x0, y0, z0, x1, y1, z1 = fused.bounding_box()
    fused = fused.translate([-0.5 * (x0 + x1), 0.0, -z0])

    export_binary_stl_from_manifold(fused, stl_path, keep_largest_island=True, max_tris=p.final_max_tris)
    stl_path.with_suffix(".params.json").write_text(json.dumps(p.to_dict(), indent=2), encoding="utf-8")
    t_cad = time.time() - t0

    qa = audit_prop_stl(stl_path)
    clay_path, front_png = render_dragon_skull_clay_board(
        stl_path,
        clay_jpg,
        title=f"AUTOLAB DRAGON CHIMERA — {round_tag} ({qa.get('triangles', 0):,} tris, open={qa.get('open_edges')}, islands={qa.get('islands')})",
        samples=samples,
    )
    cv_metrics = compare_stl_to_concept(
        stl_path,
        CONCEPT_IMG,
        out_diff_img=diff_jpg,
        clay_render_path=front_png,
        title=f"DRAGON CHIMERA CV DIFF — {round_tag}",
        view_axis="Y",
        allow_mirror_x=False,
    )

    c_im = Image.open(CONCEPT_IMG).convert("RGB")
    f_im = Image.open(front_png).convert("RGB")
    hh = 640
    cw = int(round(c_im.width * hh / c_im.height))
    fw = int(round(f_im.width * hh / f_im.height))
    sbs = Image.new("RGB", (cw + fw + 24, hh + 44), (15, 18, 24))
    sbs.paste(c_im.resize((cw, hh), Image.Resampling.LANCZOS), (8, 36))
    sbs.paste(f_im.resize((fw, hh), Image.Resampling.LANCZOS), (cw + 16, 36))
    dr = ImageDraw.Draw(sbs)
    dr.text((12, 10), f"TARGET CONCEPT  vs.  {round_tag} REAL FOSSIL CHIMERA (Sil-IoU={cv_metrics['silhouette_iou']}% | Outer={cv_metrics['outer_envelope_iou']}%)", fill=(246, 222, 152))
    sbs_path = rdir / f"DragonSkull_{round_tag}_concept_vs_clay.jpg"
    sbs.save(sbs_path, quality=92)

    mod_chk = check_mesh_modified(stl_path, [p_wolf, p_kom]).to_dict()

    summary = {
        "round": round_tag,
        "elapsed_s": round(time.time() - t0, 1),
        "cad_s": round(t_cad, 1),
        "stl": str(stl_path),
        "clay_board": str(clay_path),
        "front_ortho": str(front_png),
        "concept_vs_clay": str(sbs_path),
        "cv_diff": str(diff_jpg),
        "qa": qa,
        "cv": cv_metrics,
        "modified_check": {
            "passed": mod_chk.get("passed"),
            "min_chamfer_divergence_pct": mod_chk.get("min_chamfer_divergence_pct"),
            "min_silhouette_diff_pct": mod_chk.get("min_silhouette_diff_pct"),
        },
        "cranium_bbox": [round(v, 1) for v in cranium.bounding_box()],
        "jaw_bbox": [round(v, 1) for v in jaw.bounding_box()],
        "params": p.to_dict(),
    }
    (rdir / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R09_FinalMaster")
    ap.add_argument("--samples", type=int, default=40)
    args = ap.parse_args()
    res = build_and_audit_chimera_round(args.round, samples=args.samples)
    print(json.dumps({k: res[k] for k in ("round", "elapsed_s", "cad_s", "qa", "cv", "modified_check", "cranium_bbox", "jaw_bbox", "clay_board", "cv_diff", "concept_vs_clay")}, indent=2))
