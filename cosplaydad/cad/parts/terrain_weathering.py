#!/usr/bin/env python3
"""
Universal Support-Free Terrain Surface Weathering Engine (`cosplaydad.cad.parts.terrain_weathering`)
====================================================================================================
Promoted from Wave 2 AutoLab Terrain R&D (`K09`, `K11`, `K14`, `K15` breakthrough).

Uses native C++ `Manifold.refine_to_length(...)` + vectorized area-weighted vertex normal
displacement to add authentic drybrush-ready surface texture (`~0.4–1.2 s` per sculpt!) across
4 physically tuned tabletop materials WITHOUT breaking FDM printability:

  1. `limestone`       : Sharp quarry rock cleavage + horizontal sedimentary bedding strata +
                         multi-scale negative erosion pits (cathedrals, arches, ruins, towers)
  2. `cast_ferrocrete` : Brutalist poured-concrete board-formwork ribs + micro-aggregate spall
                         pitting + sharp hairline stress cracks (bunkers, bastions, platforms)
  3. `weathered_timber`: Anisotropic wood-grain fiber striations + knot swells + split fissures
                         (trench revetment planks, duckboards, crates, timber posts)
  4. `battle_mud`      : Organic churned trench mud clods + scattered shell-splinter dimples
                         (craters, earthen glacis berms, mud banks)

Built-in Un-Cheatable DfAM Safety Masks (ZERO Overhang / Bed / Balcony Regressions!):
  - Dead-flat PEI bed & underside Foundry Shield lock (`Z <= z_bed_protect_mm`, default `3.2 mm`)
  - Exact horizontal miniature deck / balcony Z-band protection (`protect_z_planes=[76.2, 152.4]`)
  - Strict downward-overhang lock (`nz < -0.36` -> `0.0` displacement = ZERO overhang growth!)
  - Smooth exclusion boxes (`exclude_boxes` for hinges, OpenLOCK ports, magnet pockets, sliding doors)
  - Smooth outward-normal fade boundaries (never hard-clamping vertices into Z-fighting coplanar faces!)
  - Nanobind read-only buffer safety (`np.array(..., order="C", copy=True)`)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

WEATHERING_MATERIALS = (
    "limestone",
    "cast_ferrocrete",
    "weathered_timber",
    "battle_mud",
)


@dataclass(frozen=True)
class WeatheringConfig:
    material: str = "limestone"
    max_edge_mm: float = 1.65
    target_max_tris: int = 280_000
    amp_mm: float = 0.56
    z_bed_protect_mm: float = 3.2
    protect_z_planes: Tuple[float, ...] = ()
    z_plane_half_band_mm: float = 2.0
    overhang_nz_cutoff: float = -0.36
    top_face_damp: float = 0.60
    timber_grain_axis: str = "x"  # "x" | "y" | "z"
    seed: int = 101

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _compute_area_weighted_vertex_normals(verts: np.ndarray, tris: np.ndarray) -> np.ndarray:
    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    vn = np.zeros_like(verts, dtype=np.float64)
    np.add.at(vn, tris[:, 0], fn)
    np.add.at(vn, tris[:, 1], fn)
    np.add.at(vn, tris[:, 2], fn)
    vn /= np.maximum(1e-9, np.linalg.norm(vn, axis=1, keepdims=True))
    return vn


def _material_field(
    material: str,
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
    amp_mm: float,
    seed: int = 101,
    timber_grain_axis: str = "x",
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0.0, 6.2831853, size=10)
    mat = material.lower().strip()

    if mat == "limestone":
        # 1. Sharp non-axis-aligned planar quarry rock cleavage (~8 mm angular facets)
        u1 = 0.78 * x + 0.52 * y - 0.34 * z
        v1 = -0.44 * x + 0.81 * y + 0.39 * z
        w1 = 0.43 * x - 0.28 * y + 0.86 * z
        r1 = 1.0 - 2.0 * np.abs(np.sin(0.38 * u1 + ph[0]) * np.cos(0.35 * v1 + ph[1]))
        r2 = 1.0 - 2.0 * np.abs(np.sin(0.31 * w1 + ph[2]) * np.sin(0.33 * (u1 - v1) + ph[3]))
        coarse_cleave = 0.52 * r1 + 0.48 * r2

        # 2. Horizontal sedimentary limestone bedding strata (catches drybrushing!)
        z_warp = z + 0.65 * np.sin(0.24 * x + 0.21 * y + ph[4]) + 0.30 * np.cos(0.47 * x - 0.39 * y + ph[5])
        bed1 = np.abs(np.sin(1.65 * z_warp)) - 0.50
        bed2 = np.abs(np.sin(3.20 * z_warp + 0.9)) - 0.50
        bedding = 0.62 * bed1 + 0.38 * bed2

        # 3. Dense multi-scale negative-biased limestone erosion pitting
        p_a = np.sin(1.18 * x + 0.86 * y + 0.74 * z + ph[6])
        p_b = np.cos(0.95 * x - 1.12 * y + 0.82 * z + ph[7])
        p_c = np.sin(0.78 * x + 0.63 * y - 1.35 * z + ph[8])
        p_d = np.cos(1.75 * x - 1.42 * y + 1.58 * z + ph[9])
        p_e = np.sin(1.62 * x + 1.88 * y - 1.24 * z - ph[0])
        med_cell = p_a * p_b + 0.55 * p_c
        fine_cell = p_d * p_e
        pits_med = -1.45 * np.maximum(0.0, med_cell - 0.36) ** 1.25
        pits_fine = -0.95 * np.maximum(0.0, fine_cell - 0.30) ** 1.20 + 0.28 * (1.0 - 2.0 * np.abs(fine_cell))

        disp = amp_mm * (0.34 * coarse_cleave + 0.32 * bedding + 0.44 * pits_med + 0.38 * pits_fine)
        return np.clip(disp, -amp_mm * 1.08, amp_mm * 0.72)

    if mat == "cast_ferrocrete":
        # 1. Brutalist horizontal board-formwork lift seams (~6.5 mm pitch)
        formwork = 0.28 * np.sin(0.96 * z + 0.14 * np.sin(0.18 * x + 0.16 * y + ph[0]))
        # 2. Fine mineral concrete aggregate tooth + scattered blast spall craters
        agg = 0.42 * (
            np.sin(1.85 * x + 1.42 * y + 1.65 * z + ph[1]) * np.cos(1.52 * x - 1.78 * y + 1.28 * z + ph[2])
        )
        spall_raw = (
            np.sin(0.46 * x + 0.52 * y - 0.44 * z + ph[3])
            * np.cos(0.58 * x - 0.41 * y + 0.49 * z + ph[4])
        )
        spall_pits = -1.55 * np.maximum(0.0, spall_raw - 0.42) ** 1.35
        # 3. Sharp stress hairline fracture creases
        crack_sig = np.abs(np.sin(0.28 * x + 0.34 * z + 0.75 * np.sin(0.22 * y + ph[5])))
        cracks = -0.75 * np.exp(-((crack_sig / 0.085) ** 2))
        disp = amp_mm * (formwork + agg + spall_pits + cracks)
        return np.clip(disp, -amp_mm * 1.15, amp_mm * 0.52)

    if mat == "weathered_timber":
        # Anisotropic stretched wood-grain fibers along chosen axis
        ax = timber_grain_axis.lower().strip()
        if ax == "y":
            along, cross1, cross2 = y, x, z
        elif ax == "z":
            along, cross1, cross2 = z, x, y
        else:
            along, cross1, cross2 = x, y, z

        # Knot wobble modulates fiber phase smoothly
        knot = 1.4 * np.sin(0.14 * along + ph[0]) * np.cos(0.22 * cross1 + ph[1])
        grain1 = np.sin(2.45 * cross2 + 1.15 * cross1 + knot + 0.22 * along)
        grain2 = np.sin(4.60 * cross2 - 0.85 * cross1 + 1.6 * knot + 0.16 * along)
        # Sharp split check fissures along grain
        split = -1.35 * np.maximum(0.0, np.abs(np.sin(1.25 * cross2 + 0.55 * knot + ph[2])) - 0.86) * 5.0
        disp = amp_mm * (0.48 * grain1 + 0.28 * grain2 + 0.38 * split)
        return np.clip(disp, -amp_mm * 1.05, amp_mm * 0.65)

    if mat == "battle_mud":
        # Multi-octave organic churned earth clods + shell-splinter dimples
        clod1 = np.sin(0.32 * x + 0.27 * y + 0.29 * z + ph[0]) * np.cos(0.29 * x - 0.34 * y + 0.24 * z + ph[1])
        clod2 = np.sin(0.68 * x - 0.58 * y + 0.61 * z + ph[2]) * np.sin(0.54 * x + 0.72 * y - 0.49 * z + ph[3])
        grit = np.cos(1.45 * x + 1.32 * y - 1.18 * z + ph[4]) * np.sin(1.28 * x - 1.54 * y + 1.36 * z + ph[5])
        dimple = -1.30 * np.maximum(0.0, clod2 - 0.44) ** 1.25
        disp = amp_mm * (0.58 * clod1 + 0.34 * clod2 + 0.24 * grit + 0.48 * dimple)
        return np.clip(disp, -amp_mm * 1.10, amp_mm * 0.90)

    raise ValueError(f"Unknown weathering material {material!r}; choose from {WEATHERING_MATERIALS}")


def apply_terrain_weathering(
    m: mf.Manifold,
    cfg: Optional[WeatheringConfig] = None,
    *,
    material: Optional[str] = None,
    max_edge_mm: Optional[float] = None,
    amp_mm: Optional[float] = None,
    z_bed_protect_mm: Optional[float] = None,
    protect_z_planes: Optional[Sequence[float]] = None,
    exclude_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    exclude_fade_mm: float = 2.5,
) -> mf.Manifold:
    """
    Apply DfAM-safe, drybrush-ready surface weathering to ANY closed terrain Manifold in ~0.5–1.2 s!
    Strictly preserves:
      - `Z <= z_bed_protect_mm` (dead-flat PEI underside & Foundry Shield)
      - Horizontal playable decks near `protect_z_planes` (e.g. `Z = 12.0, 76.2, 152.4 mm`)
      - Downward overhangs (`nz < -0.36`, zero overhang regression!)
      - Connector/hinge/door exclusion boxes with smooth boundary fade (zero Z-fighting!)
    """
    if m.is_empty():
        return m
    base = cfg or WeatheringConfig()
    eff_mat = material if material is not None else base.material
    eff_edge = float(max_edge_mm if max_edge_mm is not None else base.max_edge_mm)
    eff_amp = float(amp_mm if amp_mm is not None else base.amp_mm)
    eff_zbed = float(z_bed_protect_mm if z_bed_protect_mm is not None else base.z_bed_protect_mm)
    eff_planes = tuple(float(p) for p in (protect_z_planes if protect_z_planes is not None else base.protect_z_planes))

    if eff_amp <= 1e-4:
        return m

    # Adaptive triangle-budget guard: prevents giant 220 mm cathedrals from exploding past ~280k tris!
    surf_area = float(m.surface_area())
    if surf_area > 1.0 and int(base.target_max_tris) > 10_000:
        min_safe_edge = float(np.sqrt(surf_area / max(1.0, float(base.target_max_tris) * 0.42)))
        eff_edge = max(eff_edge, min_safe_edge)

    refined = m.refine_to_length(max(0.85, eff_edge))
    mesh = refined.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    if len(verts) < 4 or len(tris) < 4:
        return m

    vn = _compute_area_weighted_vertex_normals(verts, tris)
    x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]

    disp = _material_field(
        eff_mat,
        x,
        y,
        z,
        amp_mm=eff_amp,
        seed=base.seed,
        timber_grain_axis=base.timber_grain_axis,
    )

    # 1. Dead-flat PEI bed & underside Foundry Shield lock
    z_mask = np.clip((z - eff_zbed) / 2.2, 0.0, 1.0)

    # 2. Strict overhang protection (`nz < overhang_nz_cutoff` -> 0.0 displacement!)
    ov_mask = np.clip((vn[:, 2] - float(base.overhang_nz_cutoff)) / 0.26, 0.0, 1.0)

    # 3. Gentle damping on near-horizontal upward surfaces so debris/caps stay crisp
    top_mask = np.where(vn[:, 2] > 0.85, float(base.top_face_damp), 1.0)

    mask = z_mask * ov_mask * top_mask

    # 4. Playable balcony / deck Z-plane protection (keeps 32-60 mm miniature bases dead-flat!)
    hb = max(0.8, float(base.z_plane_half_band_mm))
    for zp in eff_planes:
        dist_z = np.abs(z - zp)
        # Only suppress near-horizontal upward deck surfaces & their immediate fillet band
        on_deck = np.clip((dist_z - hb * 0.65) / max(0.8, hb * 0.85), 0.0, 1.0)
        deck_weight = np.where(vn[:, 2] > 0.55, on_deck, np.clip((dist_z - 0.6) / 1.4, 0.25, 1.0))
        mask = mask * deck_weight

    # 5. Smooth exclusion boxes (hinges, OpenLOCK sockets, magnet pockets, sliding tracks!)
    fade = max(0.5, float(exclude_fade_mm))
    for bx0, bx1, by0, by1, bz0, bz1 in exclude_boxes:
        dx = np.maximum(0.0, np.maximum(bx0 - x, x - bx1))
        dy = np.maximum(0.0, np.maximum(by0 - y, y - by1))
        dz = np.maximum(0.0, np.maximum(bz0 - z, z - bz1))
        d_out = np.sqrt(dx * dx + dy * dy + dz * dz)
        box_mask = np.clip(d_out / fade, 0.0, 1.0)
        mask = mask * box_mask

    delta = (disp * mask)[:, None] * vn
    # Mandatory copy=True for nanobind writable contiguous buffers (K09 fix!)
    new_verts = np.array(verts + delta, dtype=np.float32, order="C", copy=True)
    tri_copy = np.array(mesh.tri_verts, dtype=np.uint32, order="C", copy=True)
    out_m = mf.Manifold(mf.Mesh(vert_properties=new_verts, tri_verts=tri_copy))
    if out_m.status() == mf.Error.NoError and not out_m.is_empty():
        return out_m
    return m


__all__ = [
    "WEATHERING_MATERIALS",
    "WeatheringConfig",
    "apply_terrain_weathering",
]
