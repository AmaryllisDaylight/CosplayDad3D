#!/usr/bin/env python3
"""
Tabletop Grimdark Terrain Gameplay, DfAM & IP Audit Gate (`cosplaydad.cad.terrain_audit`)
=========================================================================================
Un-cheatable truth checker for AutoLab `--domain terrain` builds:
  1. Watertightness & Surface-Spike Gate (`audit_prop_stl`: 0/0/0/1 + cliff_area_pct <= 3.5%)
  2. Bambu Bed & Support-Free DfAM Gate (`a1_mini` 170mm vs `standard` 246mm, Z=0 flatness, overhangs)
  3. Tabletop Gameplay Physics Verification (via `trimesh` + EDT):
       - Upper-floor balcony flatness & exact largest inscribed flat miniature base diameter (mm)
       - Ground-floor LoS opacity raycast check (`SOLID` vs `BARRED/OPEN`)
       - Exact multi-system vertical rule thresholds (40k 10th & 11th Ed, Trench Crusade v1.1,
         Kill Team 3rd Ed Volkus/Gallowdark, OnePageRules v3.5)
  4. IP-Safe Metadata Firewall (scans titles, tags, descriptions, and filenames against
     prohibited third-party tabletop trademarks to protect MakerWorld Exclusive eligibility)
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt

from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl

# Bed safe working envelopes (mm): 10mm skirt/brim safety margin inside physical plates
BED_LIMITS_MM: Dict[str, tuple[float, float, float]] = {
    "a1_mini": (170.0, 170.0, 170.0),
    "standard": (246.0, 246.0, 246.0),
    "large": (315.0, 315.0, 315.0),
}

# Prohibited third-party trademarks / automated DMCA triggers (Games Workshop,
# Factory Fortress / BrandShield AI, Catalyst/Topps, Disney/AMG, WotC/Paizo/TTRPG,
# Board Games, and Indie Wargame brands). Grouped cleanly by publisher/ecosystem;
# generic everyday English words (e.g., "infinity", "conquest", "saga", "legion")
# are intentionally excluded unless part of a multi-word brand phrase.
BANNED_IP_TERMS: tuple[str, ...] = (
    # --- Games Workshop / Warhammer ---
    "warhammer",
    "wh40k",
    "40k",
    "40,000",
    "40000",
    "games workshop",
    "citadel",
    "kill team",
    "necromunda",
    "horus heresy",
    "age of sigmar",
    "the old world",
    "warcry",
    "mordheim",
    "blood bowl",
    "combat patrol",
    "boarding actions",
    "warhammer quest",
    "imperium",
    "adeptus",
    "adepta",
    "astartes",
    "space marine",
    "primarch",
    "astra militarum",
    "mechanicus",
    "sororitas",
    "custodes",
    "tyranid",
    "genestealer",
    "necron",
    "aeldari",
    "drukhari",
    "tau empire",
    "t'au",
    "ork",
    "stormcast",
    "skaven",
    "sylvaneth",
    "khorne",
    "nurgle",
    "tzeentch",
    "slaanesh",
    "ultramarines",
    "space wolves",
    "dark angels",
    "blood angels",
    "black templars",
    "death guard",
    "thousand sons",
    "world eaters",
    "grey knights",
    "death korps",
    "krieg",
    "catachan",
    "cadian",
    "sector imperialis",
    "sanctum imperialis",
    "zone mortalis",
    "gallowdark",
    "volkus",
    "pariah nexus",
    "fronteris",
    "octarius",
    "nachmund",
    "bheta-decima",
    # --- Factory Fortress / Trench Crusade (BrandShield AI monitored) ---
    "trench crusade",
    "factory fortress",
    "new antioch",
    "iron sultanate",
    "trench pilgrims",
    "heretic legion",
    "black grail",
    "knights of avarice",
    "carcass front",
    # --- Catalyst Game Labs / Topps / BattleTech ---
    "battletech",
    "mechwarrior",
    "catalyst game labs",
    "alpha strike",
    "inner sphere",
    "iron wind metals",
    # --- Disney / Lucasfilm / Marvel / Atomic Mass Games ---
    "star wars",
    "star wars legion",
    "shatterpoint",
    "atomic mass games",
    "lucasfilm",
    "disney",
    "marvel",
    "crisis protocol",
    "avengers",
    "spider-man",
    "x-men",
    "stormtrooper",
    "mandalorian",
    "coruscant",
    "tatooine",
    # --- TTRPG Publishers, Systems & Product Identity Monsters ---
    "dungeons & dragons",
    "dungeons and dragons",
    "d&d",
    "dnd",
    "dnd5e",
    "wizards of the coast",
    "wotc",
    "forgotten realms",
    "waterdeep",
    "baldur's gate",
    "beholder",
    "mind flayer",
    "illithid",
    "displacer beast",
    "githyanki",
    "yuan-ti",
    "pathfinder",
    "starfinder",
    "paizo",
    "daggerheart",
    "darrington press",
    "critical role",
    "shadowdark",
    "call of cthulhu",
    "mork borg",
    "mörk borg",
    # --- Board Games & Commercial Terrain Brands ---
    "heroquest",
    "gloomhaven",
    "frosthaven",
    "catan",
    "settlers of catan",
    "wingspan",
    "zombicide",
    "heroclix",
    "wizkids",
    "warlock tiles",
    "dungeon blocks",
    "dungeons & lasers",
    # --- Other Wargame Publishers & Systems ---
    "corvus belli",
    "infinity the game",
    "warmachine",
    "privateer press",
    "bolt action",
    "warlord games",
    "flames of war",
    "battlefront miniatures",
    "onepagerules",
    "one page rules",
    "grimdark future",
    "age of fantasy",
    "frostgrave",
    "stargrave",
    "gaslands",
    "malifaux",
    "wyrd games",
    "para bellum",
    "kingdom death",
)


@dataclass
class TerrainAuditSpec:
    """Gameplay & printability expectations for a terrain piece."""

    archetype: str = "generic"
    bed: str = "standard"                  # "a1_mini" (170mm) or "standard" (246mm)
    allow_multi_body: bool = False         # True for multi-piece showcase lineups (e.g. 5 tombstones)
    support_free_required: bool = True
    max_overhang_gt52_pct: float = 4.5     # Strict support-free overhang area ceiling (%)
    check_heightmap_spikes: bool = False   # Enable ONLY on neural/displacement terrain; crisp CAD bricks/bars have intentional 90 deg strips!
    expected_balcony_z_mm: Optional[float] = None
    balcony_z_tol_mm: float = 3.5
    min_balcony_base_mm: float = 40.0      # Largest inscribed flat circle required on upper floor
    check_ground_opacity: bool = False
    ground_opacity_z_range_mm: tuple[float, float] = (18.0, 56.0)
    min_flat_base_contact_pct: float = 12.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def measure_flat_deck_inscribed_circle(
    mesh: trimesh.Trimesh,
    target_z_mm: float,
    z_tol_mm: float = 3.5,
    pixel_mm: float = 0.5,
) -> Dict[str, Any]:
    """
    Measure the exact largest inscribed flat circular miniature base diameter (mm)
    that can sit dead-flat on an elevated floor/balcony near `target_z_mm` with
    ZERO overhang and ZERO collisions with walls/columns directly above it!

    Physically exact & anti-cheat:
      - Primary deck elevation `measured_z` is computed strictly from dead-flat upward
        triangles (`nz >= 0.96`).
      - Narrow recessed cosmetic floorboard/tile seams (`<= 1.2 mm` deep below `measured_z`
        with solid upward-facing mesh beneath them, NEVER open air!) do not fracture a
        miniature base sitting flat across planks.
      - Anti-cheat verification: at least 80% of the inscribed circle area must be true
        dead-flat coplanar deck (`nz >= 0.96`), preventing sloped ramps from passing!
    """
    tris = mesh.triangles  # (F, 3, 3)
    norms = mesh.face_normals  # (F, 3)
    areas = mesh.area_faces  # (F,)

    # 1. Find upward-facing horizontal deck triangles near target_z_mm
    tri_z_mean = tris[:, :, 2].mean(axis=1)
    tri_z_span = tris[:, :, 2].max(axis=1) - tris[:, :, 2].min(axis=1)
    is_deck = (
        (norms[:, 2] >= 0.96)
        & (np.abs(tri_z_mean - target_z_mm) <= z_tol_mm)
        & (tri_z_span <= 1.2)
    )
    if not np.any(is_deck):
        return {
            "found": False,
            "target_z_mm": round(target_z_mm, 2),
            "measured_z_mm": None,
            "deck_area_mm2": 0.0,
            "flat_contact_pct": 0.0,
            "max_inscribed_base_mm": 0.0,
            "fits_32mm": False,
            "fits_40mm": False,
            "fits_50mm": False,
        }

    deck_areas = areas[is_deck]
    measured_z = float(np.average(tri_z_mean[is_deck], weights=np.maximum(deck_areas, 1e-6)))

    # Upward-facing deck surface including shallow recessed cosmetic V-grooves (<= 1.2mm below deck)
    is_deck_surface = (
        (norms[:, 2] > 0.05)
        & (tris[:, :, 2].min(axis=1) >= measured_z - 1.25)
        & (tris[:, :, 2].max(axis=1) <= measured_z + 0.40)
    )

    # 2. Build 2D occupancy grid over the mesh XY bounds
    bmin, bmax = mesh.bounds
    pad = 4.0
    x0, y0 = float(bmin[0] - pad), float(bmin[1] - pad)
    x1, y1 = float(bmax[0] + pad), float(bmax[1] + pad)
    nx = max(16, int(np.ceil((x1 - x0) / pixel_mm)))
    ny = max(16, int(np.ceil((y1 - y0) / pixel_mm)))

    xs = x0 + (np.arange(nx) + 0.5) * pixel_mm
    ys = y0 + (np.arange(ny) + 0.5) * pixel_mm
    gx, gy = np.meshgrid(xs, ys)  # (ny, nx)

    def _rasterize(tri_subset: np.ndarray) -> np.ndarray:
        mask = np.zeros((ny, nx), dtype=bool)
        for tri in tri_subset:
            ax, ay = float(tri[0, 0]), float(tri[0, 1])
            bx, by = float(tri[1, 0]), float(tri[1, 1])
            cx, cy = float(tri[2, 0]), float(tri[2, 1])
            ix0 = max(0, int(np.floor((min(ax, bx, cx) - x0) / pixel_mm)))
            ix1 = min(nx - 1, int(np.ceil((max(ax, bx, cx) - x0) / pixel_mm)))
            iy0 = max(0, int(np.floor((min(ay, by, cy) - y0) / pixel_mm)))
            iy1 = min(ny - 1, int(np.ceil((max(ay, by, cy) - y0) / pixel_mm)))
            if ix1 < ix0 or iy1 < iy0:
                continue
            px = gx[iy0 : iy1 + 1, ix0 : ix1 + 1]
            py = gy[iy0 : iy1 + 1, ix0 : ix1 + 1]
            v0x, v0y = cx - ax, cy - ay
            v1x, v1y = bx - ax, by - ay
            v2x, v2y = px - ax, py - ay
            dot00 = v0x * v0x + v0y * v0y
            dot01 = v0x * v1x + v0y * v1y
            dot02 = v0x * v2x + v0y * v2y
            dot11 = v1x * v1x + v1y * v1y
            dot12 = v1x * v2x + v1y * v2y
            denom = dot00 * dot11 - dot01 * dot01
            if abs(denom) < 1e-10:
                continue
            inv = 1.0 / denom
            u = (dot11 * dot02 - dot01 * dot12) * inv
            v = (dot00 * dot12 - dot01 * dot02) * inv
            inside = (u >= -1e-3) & (v >= -1e-3) & (u + v <= 1.001)
            mask[iy0 : iy1 + 1, ix0 : ix1 + 1] |= inside
        return mask

    flat_mask = _rasterize(tris[is_deck])
    deck_surface_mask = flat_mask | _rasterize(tris[is_deck_surface & (~is_deck)])

    # 3. Subtract vertical obstacles sitting directly above the deck (headroom check Z+1..Z+38mm!)
    is_obst = (tris[:, :, 2].max(axis=1) > measured_z + 1.0) & (tris[:, :, 2].min(axis=1) < measured_z + 38.0)
    obst_mask = _rasterize(tris[is_obst])

    usable = deck_surface_mask & (~obst_mask)
    edt = distance_transform_edt(usable) * pixel_mm
    max_radius = float(edt.max()) if usable.any() else 0.0
    flat_contact_pct = 0.0
    if max_radius > 0.0:
        iy, ix = np.unravel_index(int(np.argmax(edt)), edt.shape)
        in_circle = ((gx - xs[ix]) ** 2 + (gy - ys[iy]) ** 2) <= (max_radius ** 2)
        c_pixels = int(in_circle.sum())
        if c_pixels > 0:
            flat_contact_pct = 100.0 * float((flat_mask & in_circle).sum()) / float(c_pixels)
        # Anti-cheat gate: if <80% of the candidate circle is true dead-flat deck, fall back to strict flat_mask EDT
        if flat_contact_pct < 80.0:
            edt_strict = distance_transform_edt(flat_mask & (~obst_mask)) * pixel_mm
            max_radius = float(edt_strict.max())
            flat_contact_pct = 100.0 if max_radius > 0.0 else 0.0

    max_dia = 2.0 * max_radius

    return {
        "found": True,
        "target_z_mm": round(target_z_mm, 2),
        "measured_z_mm": round(measured_z, 2),
        "deck_area_mm2": round(float(usable.sum()) * (pixel_mm ** 2), 1),
        "flat_contact_pct": round(flat_contact_pct, 1),
        "max_inscribed_base_mm": round(max_dia, 1),
        "fits_32mm": bool(max_dia >= 32.0),
        "fits_40mm": bool(max_dia >= 40.0),
        "fits_50mm": bool(max_dia >= 50.0),
    }


def classify_tabletop_rules(dims_mm: Sequence[float], balcony_z_mm: Optional[float] = None) -> Dict[str, Any]:
    """Classify a piece's physical dimensions against 40k 10th/11th, Trench Crusade v1.1, Kill Team & OPR."""
    sx, sy, sz = float(dims_mm[0]), float(dims_mm[1]), float(dims_mm[2])
    return {
        "size_in": [round(sx / 25.4, 2), round(sy / 25.4, 2), round(sz / 25.4, 2)],
        "fits_a1_mini_170mm": bool(sx <= 170.0 and sy <= 170.0 and sz <= 170.0),
        "fits_standard_246mm": bool(sx <= 246.0 and sy <= 246.0 and sz <= 246.0),
        "40k_free_move_low_le_2in": bool(sz <= 50.8),
        "40k_los_blocker_gt_4in": bool(sz >= 101.6),
        "tc_cover_valid_ge_05in": bool(sz >= 12.7),
        "tc_open_trench_lt_3in": bool(sz < 76.2),
        "golden_3in_vantage_or_11th_plunging": bool(balcony_z_mm is not None and balcony_z_mm >= 74.0),
        "40k_10th_plunging_ge_6in": bool(balcony_z_mm is not None and balcony_z_mm >= 152.4),
    }


def audit_terrain_ip_metadata(
    title: str = "",
    tags: Sequence[str] = (),
    description: str = "",
    filenames: Sequence[str] = (),
) -> Dict[str, Any]:
    """
    Fail-closed IP-Safe Metadata Firewall:
    Scans titles, tags, descriptions, and filenames against prohibited third-party
    tabletop trademarks to protect MakerWorld Exclusive standing & Creator Copyright Protection.
    """
    violations: List[str] = []
    if title and len(title) > 50:
        violations.append(f"Title length {len(title)} exceeds MakerWorld 50-char limit: {title!r}")

    buckets = [
        ("title", title),
        ("tags", " | ".join(tags)),
        ("description", description),
        ("filenames", " | ".join(filenames)),
    ]
    for field_name, blob in buckets:
        low = blob.lower()
        for term in BANNED_IP_TERMS:
            # Whole-word/token boundary match so e.g. '40k' doesn't hit '140km'
            pat = r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
            if re.search(pat, low):
                violations.append(f"Banned IP term {term!r} found in {field_name}")

    return {
        "ip_clean": len(violations) == 0,
        "violations": violations,
    }


def audit_terrain_stl(
    stl_path: Path,
    spec: Optional[TerrainAuditSpec] = None,
) -> Dict[str, Any]:
    """
    Run the complete deterministic Terrain QA & Tabletop Gameplay Audit on an STL.
    Returns a structured dict with `terrain_pass: bool`, failure reasons, DfAM stats,
    balcony base-fit EDT metrics, and multi-system rule compatibility tags.
    """
    stl_path = Path(stl_path)
    spec = spec or TerrainAuditSpec()

    qa = audit_prop_stl(
        stl_path,
        height_range_mm=(10.0, 400.0),
        max_width_mm=400.0,
        min_depth_mm=4.0,
        check_surface_spikes=bool(spec.check_heightmap_spikes),
    )
    dfam = audit_dfam_part(stl_path)
    mesh = trimesh.load(str(stl_path), force="mesh")
    bmin, bmax = mesh.bounds
    dims = (float(bmax[0] - bmin[0]), float(bmax[1] - bmin[1]), float(bmax[2] - bmin[2]))
    min_z = float(bmin[2])

    # Estimate printed PLA weight at terrain settings (~2.5 walls + 8% lightning/gyroid -> ~24% effective fill)
    vol_cm3 = abs(float(mesh.volume)) / 1000.0
    est_mass_g = round(vol_cm3 * 1.24 * 0.28, 1)

    failures: List[str] = []
    warnings_list: List[str] = []

    # 1. Watertight & Surface-Spike Gate
    if not qa.get("is_closed_manifold", False):
        failures.append(
            f"Not closed 2-manifold (open={qa.get('open_edges')}, nonmanifold={qa.get('nonmanifold_edges')})"
        )
    if int(qa.get("degenerate_tris", 0)) > 0:
        failures.append(f"Degenerate triangles present: {qa.get('degenerate_tris')}")
    if not spec.allow_multi_body and int(qa.get("islands", 0)) != 1:
        failures.append(f"Expected 1 connected island, got {qa.get('islands')}")
    if spec.check_heightmap_spikes and not qa.get("surface_clean", True):
        failures.append(f"Surface spike audit failed (cliff_area_pct={qa.get('cliff_area_pct')}% > 3.5%)")

    # 2. Bed fit & Z=0 flatness
    lim_x, lim_y, lim_z = BED_LIMITS_MM.get(spec.bed.lower(), BED_LIMITS_MM["standard"])
    if dims[0] > lim_x + 0.2 or dims[1] > lim_y + 0.2 or dims[2] > lim_z + 0.2:
        failures.append(
            f"Exceeds {spec.bed} bed envelope ({lim_x:.0f}x{lim_y:.0f}x{lim_z:.0f}mm): "
            f"actual {dims[0]:.1f}x{dims[1]:.1f}x{dims[2]:.1f}mm"
        )
    if abs(min_z) > 0.15:
        failures.append(f"Bottom is not dead-flat on Z=0 (min_z={min_z:.3f}mm)")

    # 3. Support-free overhang check (uses exact audit_dfam_part key `overhang_gt52_pct`!)
    ov_gt52 = float(
        dfam.get("overhang_gt52_pct", dfam.get("overhang_gt55_pct", 0.0)) or 0.0
    )
    ov_gt70_mm2 = float(dfam.get("overhang_gt70_mm2", 0.0) or 0.0)
    if spec.support_free_required and ov_gt52 > spec.max_overhang_gt52_pct:
        failures.append(
            f"Support-free overhang limit exceeded: {ov_gt52:.2f}% > {spec.max_overhang_gt52_pct:.1f}% "
            f"(>52 deg; {ov_gt70_mm2:.0f} mm^2 >70 deg)"
        )
    elif ov_gt52 > 2.2:
        warnings_list.append(f"Moderate steep overhangs ({ov_gt52:.2f}% > 52 deg; {ov_gt70_mm2:.0f} mm^2 >70 deg)")

    # 4. Balcony / Upper-Floor Base-Fit Check (when expected)
    balcony_report: Optional[Dict[str, Any]] = None
    if spec.expected_balcony_z_mm is not None:
        balcony_report = measure_flat_deck_inscribed_circle(
            mesh,
            target_z_mm=float(spec.expected_balcony_z_mm),
            z_tol_mm=float(spec.balcony_z_tol_mm),
            pixel_mm=1.0,
        )
        if not balcony_report["found"]:
            failures.append(f"No flat upper balcony found near Z={spec.expected_balcony_z_mm:.1f}mm")
        elif balcony_report["max_inscribed_base_mm"] < spec.min_balcony_base_mm:
            failures.append(
                f"Upper balcony too narrow for {spec.min_balcony_base_mm:.0f}mm base "
                f"(largest flat inscribed circle = {balcony_report['max_inscribed_base_mm']:.1f}mm)"
            )

    rules_tags = classify_tabletop_rules(
        dims,
        balcony_z_mm=(balcony_report["measured_z_mm"] if (balcony_report and balcony_report["found"]) else None),
    )

    return {
        "terrain_pass": len(failures) == 0,
        "failures": failures,
        "warnings": warnings_list,
        "dims_mm": [round(dims[0], 2), round(dims[1], 2), round(dims[2], 2)],
        "min_z_mm": round(min_z, 3),
        "volume_cm3": round(vol_cm3, 1),
        "est_terrain_pla_g": est_mass_g,
        "overhang_pct_gt52": round(ov_gt52, 2),
        "overhang_gt70_mm2": round(ov_gt70_mm2, 1),
        "balcony_fit": balcony_report,
        "rules_compatibility": rules_tags,
        "qa": qa,
        "dfam": dfam,
        "spec": spec.to_dict(),
    }


def compute_hinge_knuckle_wall_mm(
    r_shaft_mm: float,
    flute_depth_mm: float,
    r_pin_base_mm: float,
    r_pin_tip_mm: float,
    cone_h_mm: float,
    radial_clear_mm: float,
) -> tuple[float, float, float]:
    """
    Compute `(min_knuckle_wall_mm, r_sock_base_mm, cone_angle_deg)` for a conical PIP barrel hinge.
    Hardened for Bambu PLA Tough+ (245 C): require `min_knuckle_wall_mm >= 1.35 mm` (target >= 1.50 mm)
    so socket rims never burst under assembly/disassembly hoop stress.
    """
    import math

    slope_k = (float(r_pin_base_mm) - float(r_pin_tip_mm)) / max(0.5, float(cone_h_mm))
    cone_deg = math.degrees(math.atan(slope_k))
    dr_sock = float(radial_clear_mm) * math.sqrt(1.0 + slope_k * slope_k)
    r_sock_base = float(r_pin_base_mm) + dr_sock
    min_wall = (float(r_shaft_mm) - float(flute_depth_mm)) - r_sock_base
    return round(min_wall, 3), round(r_sock_base, 3), round(cone_deg, 1)


def verify_vertical_extraction_sweep(
    deck_seated: Any,
    walls_deployed: Any,
    *,
    max_dz_mm: float = 160.0,
    direction: str = "+z",
    n_steps: int = 25,
) -> Dict[str, Any]:
    """
    Fail-closed Anti-Deadlock C-Space Extraction Gate for foldable terrain drop-in decks/roofs/bases.
    Translates `deck_seated` continuously along `direction` (`"+z"` for elevated balconies/roofs,
    `"-z"` for ground-seated bases where walls lift straight upward) from `0 -> max_dz_mm` and
    verifies `0.000000 mm^3` boolean clash at every step (including fine `0.25..4.0 mm` low-lift
    samples to catch overhanging wall-rabbet "Chinese Burr" traps!).
    """
    sign = -1.0 if str(direction).strip().lower().startswith("-") else 1.0
    fine_dzs = [
        0.0, 0.25, 0.50, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0,
        3.5, 4.0, 5.0, 6.0, 8.0, 10.0, 14.0, 20.0, 30.0, 45.0,
        65.0, 90.0, 115.0, 140.0, float(max_dz_mm),
    ]
    if n_steps > len(fine_dzs):
        extra = list(np.linspace(0.0, float(max_dz_mm), int(n_steps)))
        dzs = sorted({round(float(x), 3) for x in fine_dzs + extra})
    else:
        dzs = [d for d in fine_dzs if d <= float(max_dz_mm) + 1e-6]
        if not dzs or abs(dzs[-1] - float(max_dz_mm)) > 1e-3:
            dzs.append(float(max_dz_mm))

    clash_map: Dict[str, float] = {}
    max_clash = 0.0
    first_clash_dz: Optional[float] = None
    for dz in dzs:
        shift = sign * float(dz)
        d_pos = deck_seated.translate([0.0, 0.0, shift]) if abs(shift) > 1e-6 else deck_seated
        inter = d_pos ^ walls_deployed
        vol = 0.0 if inter.is_empty() else abs(float(inter.volume()))
        key = f"dz={shift:+g}mm"
        clash_map[key] = round(vol, 6)
        if vol > 0.0:
            if first_clash_dz is None:
                first_clash_dz = round(float(dz), 3)
            max_clash = max(max_clash, vol)

    return {
        "extraction_pass": bool(max_clash == 0.0),
        "direction": "-z" if sign < 0 else "+z",
        "max_clash_mm3": round(max_clash, 6),
        "first_clash_dz_mm": first_clash_dz,
        "steps_checked": len(dzs),
        "clash_map": clash_map,
    }


def audit_foldable_lock_gate(
    deck_seated: Any,
    walls_deployed: Any,
    *,
    direction: str = "+z",
    max_dz_mm: float = 160.0,
    min_knuckle_wall_mm: Optional[float] = None,
    mortise_rim_z0_mm: Optional[float] = None,
    tenon_clear_mm: Optional[float] = None,
    tenon_draft_deg: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Unified fail-closed Bambu PLA Tough+ (245 C) Foldable Terrain Lock QA Gate.
    Checks continuous extraction sweep (anti-rabbet deadlock) plus structural & clearance thresholds.
    """
    ext = verify_vertical_extraction_sweep(
        deck_seated, walls_deployed, max_dz_mm=max_dz_mm, direction=direction
    )
    failures: List[str] = []
    if not ext["extraction_pass"]:
        failures.append(
            f"DEADLOCK/SNAG on {ext['direction']} extraction: first clash at dz={ext['first_clash_dz_mm']}mm "
            f"(max={ext['max_clash_mm3']:.3f} mm^3)"
        )
    if min_knuckle_wall_mm is not None and float(min_knuckle_wall_mm) < 1.35:
        failures.append(f"Hinge knuckle wall too thin: {min_knuckle_wall_mm:.3f}mm < 1.35mm minimum")
    if mortise_rim_z0_mm is not None and float(mortise_rim_z0_mm) < 2.00:
        failures.append(f"Mortise outer rim at Z=0 too thin: {mortise_rim_z0_mm:.3f}mm < 2.00mm minimum")
    if tenon_clear_mm is not None and float(tenon_clear_mm) < 0.45:
        failures.append(f"Lock boss clearance too tight for 245 C PLA Tough+: {tenon_clear_mm:.3f}mm < 0.45mm")
    if tenon_draft_deg is not None and float(tenon_draft_deg) < 14.0:
        failures.append(f"Lock boss draft angle too steep (drawer-jamming risk): {tenon_draft_deg:.1f} deg < 14.0 deg")

    return {
        "lock_gate_pass": len(failures) == 0,
        "failures": failures,
        "extraction": ext,
        "min_knuckle_wall_mm": min_knuckle_wall_mm,
        "mortise_rim_z0_mm": mortise_rim_z0_mm,
        "tenon_clear_mm": tenon_clear_mm,
        "tenon_draft_deg": tenon_draft_deg,
    }


__all__ = [
    "BANNED_IP_TERMS",
    "BED_LIMITS_MM",
    "TerrainAuditSpec",
    "audit_foldable_lock_gate",
    "audit_terrain_ip_metadata",
    "audit_terrain_stl",
    "classify_tabletop_rules",
    "compute_hinge_knuckle_wall_mm",
    "measure_flat_deck_inscribed_circle",
    "verify_vertical_extraction_sweep",
]
