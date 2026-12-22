"""
AutoLab Dragon Skull — Branch D: True 3D Dual-Ortho Volumetric Sculptor + Shingled Horn Forge
=============================================================================================
Combines our two permanent local Foundry SDK modules:
  1. `cosplaydad.cad.parts.ortho_sculpt`:
     Reconstructs a TRUE full-3D volumetric skull chassis from aligned **Front (`0°`)** +
     **Side (`90°`)** orthographic concepts via adaptive-fillet smooth elliptical visual-hull
     SDF intersection — completely eliminating 2.5D extrusion slabs, horizontal barcode side
     walls, shark-fin rear wedges, and burnt-sponge luminance noise!
     Sculpts smooth anatomical bone plates, heavy overhanging V-brow arches, deep recessed
     almond eye orbits, piriform nostrils + central septum, sweeping zygomatic cheekbones,
     a TRUE hollow 3D roaring oral cavern + U-shaped arched jaws, muscular flared cranial
     horn-socket bosses, and delicate shallow hairline cranial sutures, finished with SIGGRAPH
     Bilateral Face-Normal Mesh Filtering!
  2. `cosplaydad.cad.parts.horn_forge`:
     Fuses high-resolution 360° backward-swept **Shingled-Keratin Upper Crown Horns**,
     **Secondary Cheek Horns**, **3rd Temporal Spurs**, **Flared Furrowed Cranial Horn-Socket
     Bosses**, and **26 Detached 3D Curved Arched Dragon Fangs** with raised alveolar gum
     collars along the true 3D U-shaped maxilla & roaring mandible!
"""

from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw

from cosplaydad.cad.parts.horn_forge import (
    HORN_PRESETS,
    HornSpec,
    build_curved_dragon_fang,
    build_horn_socket_boss,
    build_sculpted_horn,
    mirror_x_manifold,
)
from cosplaydad.cad.parts.ortho_sculpt import (
    DualOrthoConfig,
    SculptVolume,
    apply_concave_junction_fillet,
    build_dual_ortho_sculpt_volume,
)
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_round import CONCEPT_IMG, LAB_DRIVE, render_dragon_skull_clay_board  # noqa: E402

SIDE_CONCEPT_IMG = LAB_DRIVE / "concept_dragon_skull_side.jpg"


@dataclass
class DualOrthoDragonParams:
    target_height_mm: float = 210.0
    voxel_mm: float = 0.88
    level_set_edge_mm: float = 0.96

    # Side-profile calibration & elliptical hull rounding
    side_pitch_deg: float = 6.0
    side_z_scale: float = 1.00
    side_z_shift_mm: float = 0.0
    side_y_scale: float = 1.04
    hull_round_frac: float = 0.66
    hull_round_max_mm: float = 27.0
    sdf_smooth_sigma_vox: float = 1.10
    front_macro_mm: float = 5.0

    # Anatomical 3D sculpting strengths
    eye_depth_mm: float = 24.0
    brow_strength: float = 1.00
    cheek_strength: float = 1.00
    oral_cavern_scale: float = 1.00
    suture_depth_mm: float = 1.05

    # SIGGRAPH bilateral normal polish on skull bone core
    bilateral_normal_iters: int = 3
    bilateral_vertex_iters: int = 5
    bilateral_sigma_s_mm: float = 1.45
    bilateral_sigma_n: float = 0.28

    # Shingled Horn Forge & 3D Arched Fang parameters
    upper_horn_base_r: float = 17.6
    sec_horn_base_r: float = 10.8
    fang_scale: float = 1.00
    concave_fillet_iters: int = 2
    final_max_tris: int = 420_000

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _front_skull_bone_mask(XX: np.ndarray, ZZ: np.ndarray) -> np.ndarray:
    """
    Keep pure skull bone in FRONT (`X-Z`), cleanly excluding external protruding horns
    (which 360° `Horn Forge` replaces) and fragile 2D pixel-tooth stubs inside the roaring mouth!
    """
    ax = np.abs(XX)
    cut_upper = ((ZZ > 144.0) & (ax > 24.0)) | ((ZZ > 134.0) & (ax > 43.0))
    cut_sec = ((ZZ > 106.0) & (ax > 53.0)) | ((ZZ > 98.0) & (ax > 59.0))
    # Trim delicate 2D pixel-tooth tips inside front open mouth void so crisp 3D fangs shine!
    cut_mouth_teeth = (ZZ >= 22.0) & (ZZ <= 44.5) & (ax < 17.0)
    return ~(cut_upper | cut_sec | cut_mouth_teeth)


def _side_skull_bone_mask(YY: np.ndarray, ZZ: np.ndarray) -> np.ndarray:
    """
    Keep pure skull bone in SIDE (`Y-Z`, `-Y` = front snout, `+Y` = rounded occipital cranium),
    cleanly excluding external swept horns and 2D pixel-tooth stubs in the open roaring mouth gape!
    """
    cut_upper = ((ZZ > 146.0) & (YY > 2.0)) | (ZZ > 158.0)
    cut_sec_tip = (ZZ > 128.0) & (YY > 56.0)
    # Clean open side mouth gape so no flat 2D tooth pixels hang between upper & lower jaws!
    cut_side_teeth = (ZZ >= 24.0) & (ZZ <= 45.5) & (YY < -22.0)
    return ~(cut_upper | cut_sec_tip | cut_side_teeth)


def _sculpt_dragon_osteology(vol: SculptVolume, p: DualOrthoDragonParams) -> None:
    """
    Sculpt museum-grade 3D dragon skull osteology directly into the smooth Dual-Ortho 3D SDF:
      1. Rounded occipital braincase reinforcement (ensuring smooth spherical skull rear!)
      2. Heavy overhanging angry supraorbital V-brow arches & glabella frown
      3. Deep recessed smooth almond eye orbits (100% symmetric, zero eyeball blobs!)
      4. Clean inverted-teardrop nostrils & proud crisp nasal bridge + central septum
      5. Sweeping zygomatic cheekbone arches & sculpted sub-zygomatic temporal hollows
      6. True hollow 3D roaring oral cavern & palatal vault behind arched U-shaped jaws!
      7. 3 stepped keeled dorsal sagittal spines, brow hornlets, cheek spikes & flared cranial horn bosses!
      8. Delicate shallow anatomical hairline cranial sutures (zero corroded-coral noise!)
    """
    bs = float(p.brow_strength)
    cs = float(p.cheek_strength)
    os_ = float(p.oral_cavern_scale)

    # 1. Reinforce smooth rounded anatomical occipital braincase dome & smooth temporal transition
    vol.add_ellipsoid((0.0, 32.0, 108.0), (41.0, 41.0, 35.0), blend_k=10.0)
    # Taper rear lower skull base smoothly into the neck/occipital condyle
    vol.carve_ellipsoid((0.0, 56.0, 62.0), (48.0, 28.0, 22.0), blend_k=8.0)

    # 2. Heavy Sweeping Angry V-Brow Supraorbital Arches (overhanging eye sockets!)
    yf_glab, _ = vol.query_surface_y_front_back(6.0, 96.0)
    yf_brow_m, _ = vol.query_surface_y_front_back(22.0, 108.0)
    yf_brow_o, _ = vol.query_surface_y_front_back(40.0, 114.0)
    vol.add_ridge_polyline(
        [
            (6.5, yf_glab - 2.0 * bs, 93.0),
            (18.5, yf_brow_m - 4.5 * bs, 106.5),
            (34.0, yf_brow_o - 3.5 * bs, 113.5),
            (46.5, yf_brow_o + 10.0, 115.0),
        ],
        [6.5 * bs, 8.8 * bs, 8.2 * bs, 6.2 * bs],
        blend_k=4.8,
        mirror_x=True,
        keel_axis=(0.15, -0.78, 0.60),
        keel_sharpen=0.22,
    )
    # Angry secondary dorsal brow-corner hornlets (matching the flared brow points in concept!)
    vol.add_capsule(
        (33.0, yf_brow_o + 2.0, 112.0),
        (46.5, yf_brow_o + 11.0, 119.5),
        5.8,
        2.0,
        blend_k=3.2,
        mirror_x=True,
        keel_axis=(0.4, -0.5, 0.75),
        keel_sharpen=0.25,
    )

    # 3. Deep Recessed Smooth Almond Eye Orbits (100% symmetrical, plunging deep under V-brows!)
    yf_eye, _ = vol.query_surface_y_front_back(27.5, 95.5)
    ed = float(p.eye_depth_mm)
    # Primary wide almond orbital bowl curving diagonally inward & backward beneath overhanging brow
    vol.carve_ellipsoid(
        (27.5, yf_eye + 0.35 * ed, 95.5),
        (13.2, 0.72 * ed, 11.8),
        blend_k=3.2,
        yaw_deg=-24.0,
        pitch_deg=8.0,
        roll_deg=14.0,
        mirror_x=True,
    )
    # Deeper dark inner optic socket cave so shadows read pitch-black from Front, 3/4, and High 3/4!
    vol.carve_ellipsoid(
        (23.5, yf_eye + 0.78 * ed, 96.5),
        (9.5, 0.56 * ed, 9.2),
        blend_k=3.0,
        yaw_deg=-18.0,
        mirror_x=True,
    )
    # Subtle side-profile orbital notch connecting eye cavity cleanly toward temporal fossa
    vol.carve_ellipsoid(
        (37.5, yf_eye + 14.0, 96.5),
        (10.0, 13.0, 9.5),
        blend_k=3.8,
        mirror_x=True,
    )

    # 4. Crisp Nasal Bridge, Proud Central Septum & Deep Piriform (Teardrop) Nostril Tunnels!
    yf_ns_top, _ = vol.query_surface_y_front_back(0.0, 86.0)
    yf_ns_tip, _ = vol.query_surface_y_front_back(0.0, 62.0)
    vol.add_ridge_polyline(
        [
            (0.0, yf_ns_top + 1.0, 94.0),
            (0.0, 0.5 * (yf_ns_top + yf_ns_tip) - 2.0, 77.5),
            (0.0, yf_ns_tip - 1.5, 60.0),
        ],
        [7.5, 6.2, 5.0],
        blend_k=4.2,
        keel_axis=(0.0, -1.0, 0.15),
        keel_sharpen=0.18,
    )
    # Inverted-teardrop nostril openings plunging backward & slightly upward into snout!
    vol.carve_capsule(
        (7.8, yf_ns_tip - 2.5, 62.5),
        (6.4, yf_ns_tip + 19.0, 74.5),
        4.6,
        3.2,
        blend_k=1.6,
        mirror_x=True,
    )
    vol.carve_ellipsoid(
        (8.2, yf_ns_tip + 4.5, 64.0),
        (4.8, 9.5, 6.8),
        blend_k=1.8,
        yaw_deg=-14.0,
        roll_deg=-16.0,
        mirror_x=True,
    )
    # Crisp solid central nasal septum separating the two nostrils cleanly!
    vol.add_capsule(
        (0.0, yf_ns_tip + 0.5, 57.5),
        (0.0, yf_ns_tip + 5.5, 73.5),
        2.35,
        2.6,
        blend_k=1.2,
    )

    # 5. Sweeping Zygomatic Cheekbone Arches + Sub-Zygomatic Temporal & Cheek Hollows!
    yf_chk_f, _ = vol.query_surface_y_front_back(24.0, 79.0)
    yf_chk_o, _ = vol.query_surface_y_front_back(42.0, 83.0)
    vol.add_ridge_polyline(
        [
            (18.0, yf_chk_f - 1.5 * cs, 78.5),
            (33.5, yf_chk_o - 2.0 * cs, 82.0),
            (46.0, 6.0, 84.5),
            (41.0, 30.0, 87.0),
        ],
        [6.8 * cs, 7.6 * cs, 7.0 * cs, 6.4 * cs],
        blend_k=4.2,
        mirror_x=True,
        keel_axis=(0.65, -0.55, -0.45),
        keel_sharpen=0.22,
    )
    # Sub-zygomatic / buccal hollow underneath the sweeping cheek arch (real predator skull silhouette!)
    vol.carve_ellipsoid(
        (33.0, -14.0, 66.0),
        (11.0, 22.0, 9.5),
        blend_k=4.5,
        yaw_deg=18.0,
        mirror_x=True,
    )
    # Subtle temporal fossa scoop behind the outer brow / above zygomatic arch
    vol.carve_ellipsoid(
        (42.0, 14.0, 102.0),
        (9.5, 16.0, 11.0),
        blend_k=5.0,
        mirror_x=True,
    )

    # 6. TRUE HOLLOW 3D ROARING ORAL CAVERN + U-SHAPED PALATAL VAULT!
    #    Scoops a real dark hollow cavern between the arched upper maxilla & open lower mandible!
    #    Preserves >= 10.5 mm thick curved horseshoe jaw bone rims for crisp 3D fangs!
    vol.carve_ellipsoid(
        (0.0, -24.0, 36.5),
        (15.2 * os_, 30.0 * os_, 15.5 * os_),
        blend_k=3.2,
        pitch_deg=-12.0,
    )
    # Deep throat & palatal vault running smoothly back inside the cheekbones to the jaw hinge!
    vol.carve_ellipsoid(
        (0.0, -4.0, 44.0),
        (18.5 * os_, 24.0 * os_, 17.0 * os_),
        blend_k=4.0,
        pitch_deg=-16.0,
    )
    # Carve clean interior hollow inside lower mandible tongue bay (`z = 16..34`)
    vol.carve_ellipsoid(
        (0.0, -22.0, 25.0),
        (12.2 * os_, 20.0 * os_, 9.2 * os_),
        blend_k=2.6,
        pitch_deg=-18.0,
    )
    # Carve side roaring mouth gape cleanly between upper cheek maxilla and lower jaw ramus!
    vol.carve_capsule(
        (16.0, -46.0, 34.0),
        (24.0, -10.0, 48.0),
        8.2 * os_,
        9.2 * os_,
        blend_k=2.8,
        mirror_x=True,
    )

    # 7. Crisp Dorsal Sagittal Forehead Spines + Cheek/Jaw Osteoderm Spurs + Cranial Horn Bosses!
    #    3 stepped keeled dorsal crown spines matching the front & side silhouettes cleanly!
    yf_sp1, _ = vol.query_surface_y_front_back(0.0, 114.0)
    yf_sp2, _ = vol.query_surface_y_front_back(0.0, 134.0)
    yf_sp3, _ = vol.query_surface_y_front_back(0.0, 150.0)
    vol.add_ridge_polyline(
        [
            (0.0, yf_sp1 + 4.0, 106.0),
            (0.0, yf_sp1 - 1.0, 118.0),
            (0.0, yf_sp2 - 1.0, 136.0),
            (0.0, yf_sp3 + 3.0, 156.5),
        ],
        [5.5, 5.2, 5.8, 3.6],
        blend_k=3.6,
        keel_axis=(0.0, -0.55, 0.84),
        keel_sharpen=0.45,
    )
    # Lateral lower jaw/cheek spikes matching the fierce serrated cheek outline in concept!
    vol.add_capsule((31.0, -4.0, 56.0), (49.5, 10.0, 52.0), 6.2, 2.0, blend_k=3.2, mirror_x=True)
    vol.add_capsule((25.0, 6.0, 40.0), (41.0, 22.0, 38.5), 5.6, 1.8, blend_k=3.0, mirror_x=True)

    # MUSCULAR FLARED CRANIAL HORN-SOCKET BOSSES (seamless organic transition into Horn Forge!)
    # Upper Crown Horn socket mound fused smoothly into brow/parietal ridge (`blend_k = 8.5 mm`!)
    vol.add_ellipsoid(
        (29.0, 6.0, 136.0),
        (19.5, 20.5, 17.5),
        blend_k=8.5,
        yaw_deg=-25.0,
        roll_deg=-28.0,
        mirror_x=True,
    )
    # Secondary Cheek Horn socket mound fused smoothly into temporal/cheek ridge!
    vol.add_ellipsoid(
        (43.0, 19.0, 105.0),
        (14.5, 15.5, 13.5),
        blend_k=7.5,
        yaw_deg=-20.0,
        roll_deg=-18.0,
        mirror_x=True,
    )

    # Gentle local fairing before delicate hairline sutures so broad bone plates are silky ZBrush clay!
    vol.smooth_sdf(sigma_vox=0.60)

    # 8. SPARSE DELICATE HAIRLINE ANATOMICAL CRANIAL SUTURES (NO chainsaw gash, NO coral pitting!)
    sd = float(p.suture_depth_mm)
    if sd > 0.15:
        # Delicate central frontal suture running from above nasal bridge up to crown spine
        vol.carve_surface_suture_xz(
            [(0.0, 96.0), (0.0, 112.0), (0.0, 128.0), (0.0, 145.0)],
            depth_mm=sd * 0.95,
            half_width_mm=1.15,
            mirror_x=False,
            jagged_amp_mm=0.55,
            seed=19,
        )
        # Paired delicate coronal sutures branching from crown out toward horn-socket bases
        vol.carve_surface_suture_xz(
            [(2.0, 140.0), (14.0, 134.0), (26.0, 128.0)],
            depth_mm=sd * 0.82,
            half_width_mm=1.05,
            mirror_x=True,
            jagged_amp_mm=0.45,
            seed=37,
        )
        # Paired delicate sub-orbital cheekbone / maxilla crack sutures matching concept!
        vol.carve_surface_suture_xz(
            [(18.0, 82.0), (28.0, 77.5), (40.0, 79.0)],
            depth_mm=sd * 0.88,
            half_width_mm=1.05,
            mirror_x=True,
            jagged_amp_mm=0.45,
            seed=53,
        )
        # Paired delicate naso-maxillary crease lines flanking the upper nasal bridge
        vol.carve_surface_suture_xz(
            [(9.0, 89.0), (12.0, 78.0), (15.5, 67.0)],
            depth_mm=sd * 0.78,
            half_width_mm=1.00,
            mirror_x=True,
            jagged_amp_mm=0.35,
            seed=71,
        )


def _build_3d_horn_and_fang_assembly(p: DualOrthoDragonParams, vol: SculptVolume) -> mf.Manifold:
    """
    Build ALL 360° high-resolution Shingled-Keratin `Horn Forge` horns (Upper Crown Horns,
    Secondary Cheek Horns, 3rd Temporal Spurs), Flared Furrowed Cranial Horn-Socket Bosses,
    and 26 Detached 3D Curved Dragon Fangs with raised alveolar collars anchored directly to
    the real 3D U-shaped arched maxilla & roaring lower mandible!
    """
    parts: List[mf.Manifold] = []

    # ------------------------------------------------------------------
    # 1. UPPER CROWN HORNS (Shingled keratin plates + bold vertical striations + socket bosses!)
    #    Pinned millimeter-exact to BOTH Front (X, Z) AND Side (Y, Z) concepts!
    # ------------------------------------------------------------------
    rb = float(p.upper_horn_base_r)
    for side in (-1.0, 1.0):
        asym_z = 1.6 if side > 0 else 0.0
        horn_pts = [
            (side * 22.0, 3.0, 127.0),
            (side * 37.5, 10.5, 141.0),
            (side * 56.5, 22.5, 157.5),
            (side * 68.0, 37.5, 171.0 + 0.3 * asym_z),
            (side * 71.8, 48.0, 182.5 + 0.6 * asym_z),
            (side * 68.2, 53.0, 193.0 + 0.8 * asym_z),
            (side * 62.2, 53.5, 202.0 + 0.9 * asym_z),
            (side * 54.0, 49.5, 210.0 + asym_z),
        ]
        horn_rads = [rb * 1.14, rb * 0.98, rb * 0.84, rb * 0.70, rb * 0.54, rb * 0.40, rb * 0.26, 1.00]
        spec = HornSpec(**HORN_PRESETS["dragon_crown_lyre"].to_dict())
        spec.seed = 17 if side > 0 else 29
        parts.append(build_sculpted_horn(horn_pts, horn_rads, spec=spec, mirror_twist=side, name="crown_horn"))
        # Flared furrowed cranial bone socket collar wrapping the horn root!
        parts.append(
            build_horn_socket_boss(
                horn_pts[:2],
                base_radius=rb * 1.02,
                socket_length_mm=24.0,
                flare_mult=1.52,
                lobes=9,
                name="crown_horn_boss",
            )
        )

    # ------------------------------------------------------------------
    # 2. SECONDARY CHEEK/TEMPLE HORNS (5 shingled plates + bold striations + socket bosses!)
    # ------------------------------------------------------------------
    srb = float(p.sec_horn_base_r)
    sec_pts_r = [
        (36.0, 16.0, 99.5),
        (51.5, 26.0, 108.5),
        (66.0, 41.0, 118.5),
        (76.0, 55.0, 127.5),
        (82.5, 65.0, 136.5),
    ]
    sec_rads = [srb * 1.14, srb * 0.95, srb * 0.72, srb * 0.45, 0.92]
    sec_r = build_sculpted_horn(sec_pts_r, sec_rads, preset="dragon_cheek_sabre", mirror_twist=1.0, name="sec_horn")
    sec_boss_r = build_horn_socket_boss(
        sec_pts_r[:2],
        base_radius=srb * 1.02,
        socket_length_mm=18.0,
        flare_mult=1.48,
        lobes=7,
        name="sec_horn_boss",
    )
    parts.extend([sec_r, mirror_x_manifold(sec_r), sec_boss_r, mirror_x_manifold(sec_boss_r)])

    # ------------------------------------------------------------------
    # 3. 3RD CRISP TEMPORAL SPUR PAIR (below secondary horns, sweeping cleanly back & out!)
    # ------------------------------------------------------------------
    spur_pts_r = [
        (38.0, 20.0, 84.0),
        (51.5, 31.0, 86.0),
        (62.5, 42.0, 88.5),
        (68.5, 50.0, 90.5),
    ]
    spur_rads = [6.8, 5.2, 3.0, 0.85]
    spur_r = build_sculpted_horn(spur_pts_r, spur_rads, preset="dragon_temporal_spur", mirror_twist=1.0, name="temporal_spur")
    parts.extend([spur_r, mirror_x_manifold(spur_r)])

    # ------------------------------------------------------------------
    # 4. 26 DETACHED 3D CURVED ARCHED DRAGON FANGS + ALVEOLAR GUM SOCKETS!
    #    Seated along the TRUE 3D U-shaped projecting maxilla & open roaring mandible!
    # ------------------------------------------------------------------
    fs = float(p.fang_scale)

    def _add_arched_fang_pair(
        x: float,
        z: float,
        tip_dir: Tuple[float, float, float],
        length: float,
        base_r: float,
        curve_dir: Tuple[float, float, float],
        curve_amt: float,
        y_inset_mm: float = 3.2,
    ) -> None:
        yf, yb = vol.query_surface_y_front_back(x, z)
        # Place alveolar root cleanly near outer curved horseshoe bone rim (`yf + y_inset_mm`)!
        y_root = min(yb - 3.0, yf + y_inset_mm)
        fg = build_curved_dragon_fang(
            (x, y_root, z),
            tip_dir,
            length_mm=length * fs,
            base_r=base_r * fs,
            curve_dir=curve_dir,
            curve_amt=curve_amt * fs,
            embed_mm=4.6,
            add_socket_collar=True,
        )
        parts.append(fg)
        parts.append(mirror_x_manifold(fg))

    # UPPER MAXILLA HORSESHOE ARCH (4 front incisors + 2 MASSIVE saber canines + 4 lateral fangs/side!)
    _add_arched_fang_pair(3.0, 48.0, (0.02, 0.16, -1.0), 8.5, 1.90, (0.0, 1.0, 0.0), 1.5, y_inset_mm=3.2)
    _add_arched_fang_pair(7.8, 48.0, (0.04, 0.16, -1.0), 7.4, 1.70, (0.0, 1.0, 0.0), 1.3, y_inset_mm=3.4)
    # MASSIVE PREDATOR UPPER CANINE FANGS (iconic fierce roar at x = +-13.4!)
    _add_arched_fang_pair(13.4, 48.5, (-0.06, 0.18, -1.0), 19.5, 3.55, (-0.16, 0.96, 0.0), 3.4, y_inset_mm=4.2)
    for cx, cz, clen, crad in (
        (18.5, 50.0, 11.2, 2.25),
        (22.8, 52.5, 9.8, 2.00),
        (26.8, 55.5, 8.6, 1.80),
        (30.2, 58.5, 7.2, 1.60),
    ):
        _add_arched_fang_pair(cx, cz, (-0.05, 0.18, -1.0), clen, crad, (-0.08, 0.98, 0.0), 1.6, y_inset_mm=4.0)

    # LOWER ROARING MANDIBLE HORSESHOE ARCH (4 chin incisors + 2 prominent lower canines + 3 lateral/side!)
    _add_arched_fang_pair(2.8, 17.5, (0.02, 0.14, 1.0), 6.8, 1.55, (0.0, 1.0, 0.0), 1.1, y_inset_mm=3.2)
    _add_arched_fang_pair(6.8, 18.8, (0.04, 0.14, 1.0), 7.8, 1.75, (0.0, 1.0, 0.0), 1.3, y_inset_mm=3.4)
    _add_arched_fang_pair(11.2, 21.0, (0.05, 0.16, 1.0), 12.2, 2.40, (-0.06, 0.98, 0.0), 2.2, y_inset_mm=3.8)
    for cx, cz, clen, crad in (
        (15.6, 25.0, 9.2, 1.95),
        (19.6, 29.8, 8.0, 1.75),
        (23.4, 35.0, 6.8, 1.55),
    ):
        _add_arched_fang_pair(cx, cz, (0.04, 0.16, 1.0), clen, crad, (0.0, 1.0, 0.0), 1.4, y_inset_mm=3.8)

    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def build_and_audit_dual_ortho_round(
    round_tag: str = "R12_DualOrthoSculpt",
    params: Optional[DualOrthoDragonParams] = None,
    samples: int = 40,
) -> Dict[str, Any]:
    t0 = time.time()
    p = params or DualOrthoDragonParams()
    rdir = LAB_DRIVE / round_tag
    rdir.mkdir(parents=True, exist_ok=True)
    stl_path = rdir / f"DragonSkull_{round_tag}.stl"
    clay_jpg = rdir / f"DragonSkull_{round_tag}_clay.jpg"
    diff_jpg = rdir / f"DragonSkull_{round_tag}_cv_diff.jpg"

    cfg = DualOrthoConfig(
        target_height_mm=p.target_height_mm,
        voxel_mm=p.voxel_mm,
        symmetrize_front=True,
        side_pitch_deg=p.side_pitch_deg,
        side_z_scale=p.side_z_scale,
        side_z_shift_mm=p.side_z_shift_mm,
        side_y_scale=p.side_y_scale,
        hull_round_frac=p.hull_round_frac,
        hull_round_max_mm=p.hull_round_max_mm,
        sdf_smooth_sigma_vox=p.sdf_smooth_sigma_vox,
        front_macro_mm=p.front_macro_mm,
        front_keep_mask_fn=_front_skull_bone_mask,
        side_keep_mask_fn=_side_skull_bone_mask,
    )
    vol = build_dual_ortho_sculpt_volume(CONCEPT_IMG, SIDE_CONCEPT_IMG, cfg=cfg)
    _sculpt_dragon_osteology(vol, p)

    skull_core = vol.extract_manifold(
        edge_length_mm=p.level_set_edge_mm,
        bilateral_normal_iters=p.bilateral_normal_iters,
        bilateral_vertex_iters=p.bilateral_vertex_iters,
        bilateral_sigma_s_mm=p.bilateral_sigma_s_mm,
        bilateral_sigma_n=p.bilateral_sigma_n,
        keep_largest_island=True,
    )
    horns_and_fangs = _build_3d_horn_and_fang_assembly(p, vol)

    fused = skull_core + horns_and_fangs
    fused = max(fused.decompose(), key=lambda c: c.volume())
    if p.concave_fillet_iters > 0:
        fused = apply_concave_junction_fillet(fused, concave_deg=30.0, taubin_iters=p.concave_fillet_iters)

    x0, y0, z0, x1, y1, z1 = fused.bounding_box()
    fused = fused.translate([-0.5 * (x0 + x1), 0.0, -z0])

    export_binary_stl_from_manifold(fused, stl_path, keep_largest_island=True, max_tris=p.final_max_tris)
    stl_path.with_suffix(".params.json").write_text(json.dumps(p.to_dict(), indent=2), encoding="utf-8")
    t_cad = time.time() - t0

    qa = audit_prop_stl(stl_path)
    clay_path, front_png = render_dragon_skull_clay_board(
        stl_path,
        clay_jpg,
        title=f"DUAL-ORTHO SCULPT + HORN FORGE — {round_tag} ({qa.get('triangles', 0):,} tris, open={qa.get('open_edges')}, islands={qa.get('islands')})",
        samples=samples,
    )
    cv_metrics = compare_stl_to_concept(
        stl_path,
        CONCEPT_IMG,
        out_diff_img=diff_jpg,
        clay_render_path=front_png,
        title=f"DUAL-ORTHO CV DIFF — {round_tag}",
        view_axis="Y",
        allow_mirror_x=False,
    )

    # 1:1 Front Concept vs Clay comparison
    c_im = Image.open(CONCEPT_IMG).convert("RGB")
    f_im = Image.open(front_png).convert("RGB")
    hh = 640
    cw = int(round(c_im.width * hh / c_im.height))
    fw = int(round(f_im.width * hh / f_im.height))
    sbs = Image.new("RGB", (cw + fw + 24, hh + 44), (15, 18, 24))
    sbs.paste(c_im.resize((cw, hh), Image.Resampling.LANCZOS), (8, 36))
    sbs.paste(f_im.resize((fw, hh), Image.Resampling.LANCZOS), (cw + 16, 36))
    dr = ImageDraw.Draw(sbs)
    dr.text(
        (12, 10),
        f"TARGET CONCEPT  vs.  {round_tag} (Sil-IoU={cv_metrics['silhouette_iou']}% | Outer={cv_metrics['outer_envelope_iou']}%)",
        fill=(246, 222, 152),
    )
    sbs_path = rdir / f"DragonSkull_{round_tag}_concept_vs_clay.jpg"
    sbs.save(sbs_path, quality=92)

    # Compact single-image inspect proof sheet (<= 1100px wide) combining SBS + 4-view clay board!
    cb_im = Image.open(clay_path).convert("RGB")
    tw = 1080
    sbs_r = sbs.resize((tw, int(round(sbs.height * tw / sbs.width))), Image.Resampling.LANCZOS)
    cb_r = cb_im.resize((tw, int(round(cb_im.height * tw / cb_im.width))), Image.Resampling.LANCZOS)
    comp = Image.new("RGB", (tw, sbs_r.height + cb_r.height + 8), (15, 18, 24))
    comp.paste(sbs_r, (0, 0))
    comp.paste(cb_r, (0, sbs_r.height + 8))
    comp_path = rdir / f"{round_tag}_compact_inspect.jpg"
    comp.save(comp_path, quality=86)

    summary = {
        "round": round_tag,
        "elapsed_s": round(time.time() - t0, 1),
        "cad_s": round(t_cad, 1),
        "stl": str(stl_path),
        "clay_board": str(clay_path),
        "front_ortho": str(front_png),
        "concept_vs_clay": str(sbs_path),
        "compact_inspect": str(comp_path),
        "cv_diff": str(diff_jpg),
        "qa": qa,
        "cv": cv_metrics,
        "params": p.to_dict(),
    }
    (rdir / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R12_DualOrthoSculpt")
    ap.add_argument("--samples", type=int, default=40)
    args = ap.parse_args()
    res = build_and_audit_dual_ortho_round(args.round, samples=args.samples)
    print(
        json.dumps(
            {
                k: res[k]
                for k in ("round", "elapsed_s", "cad_s", "qa", "cv", "clay_board", "concept_vs_clay", "compact_inspect")
            },
            indent=2,
        )
    )
