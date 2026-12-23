"""
Selective Zone-Protected Micro-Finishing Engine (`cosplaydad/cad/parts/selective_finish.py`)
=============================================================================================
Zero-Tripo, ZERO global voxel remeshing (`REMESH(VOXEL)` is banned here after its 0-3 loss
in AutoLab V2!). Upgrades crisp watertight `manifold3d` weapon & prop STLs toward true
Weta Workshop 9.0+/10 tactile craft using headless Blender 5.2 `bmesh` + BVHTree + NumPy:

  1. **Zone Classification & Surgical Protection Masks (Auto + Explicit `FinishZoneSpec`):**
     - `protect_edge`: Razor cutting bevels & acute points (detected via BVHTree opposing
       normal thickness + sharp convex dihedral wedge angle > 116 deg). Locked at EXACT
       `0.000 mm` displacement & ZERO smoothing!
     - `protect_crest`: Raised knotwork braids, rune grooves, stone-cut diamond bezels, and
       fuller arris shoulders (convex dihedral >= 30 deg inside ornamental relief zones).
       Locked crisp so interlace relief NEVER melts!
     - `forged_metal`: Broad low-curvature forged flats -> refined in-place via targeted
       edge-splitting (NO voxel grid!) + 3D object-space Voronoi hammer-peen strike bowls &
       directional micro-scale breakup.
     - `cast_metal`: Sockets, collars, bolsters, guards, pommels -> sub-mm lost-wax sand-cast
       micro-undulation + micro-chamfered shoulder easing (0.12-0.28 mm) + concave weld
       junction fillets along internal boolean creases (`signed_dihedral < -22 deg`).
     - `wood`: Shafts/hafts -> non-periodic anisotropic longitudinal wood fibers & pores.
     - `leather`: Wrapped grips -> fine cowhide pebble stipple + burnished overlap transitions.
     - `seam_band`: Automatic narrow transition band between dissimilar zones (e.g. metal
       collar meeting wood/leather -> crisp fitted tuck groove + eased collar lip; forged
       blade meeting cast guard/socket -> smooth concave weld fillet!).

  2. **Guaranteed Watertight Topology & Tri Budget:**
     - Uses `bmesh.ops.subdivide_edges` (zero cracks, zero voxel resampling!) strictly on
       long edges in eligible non-protected zones, hard-capped under `max_tris <= 345_000`.
     - Post-finishing `audit_stl_watertight` + optional diagnostic zone-mask projection PNG.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np


@dataclass
class FinishZoneSpec:
    """Optional explicit semantic zone override in STL coords (mm) or bbox fractions [0..1]."""

    name: str
    zone_type: str  # protect_edge | protect_crest | forged_metal | cast_metal | wood | leather
    z_range: Tuple[float, float]
    x_range: Optional[Tuple[float, float]] = None
    y_abs_min: Optional[float] = None
    y_abs_max: Optional[float] = None
    polygon_xz: Optional[List[Tuple[float, float]]] = None
    is_frac: bool = False
    priority: int = 10
    strength: float = 1.0
    params: Dict[str, float] = field(default_factory=dict)


@dataclass
class SelectiveFinishConfig:
    """Tunable parameters for Selective Zone-Protected Micro-Finishing."""

    max_tris: int = 335_000
    # V5 Feature-Locked Isotropic Explicit Remesh (ZERO global voxel remeshing! Eliminates pinholes & skinny CAD slivers!)
    remesh_mode: str = "isotropic_feature_locked"  # "isotropic_feature_locked" | "edge_split" | "none"
    remesh_target_edge_mm: float = 1.85
    remesh_feature_deg: float = 26.0
    remesh_max_surf_dist_mm: float = 0.05
    remesh_iterations: int = 3
    # V6 Regional Adaptive Micro-Meshing (concentrates 0.35-0.65mm tris strictly inside hero macro craft zones, 100% watertight!)
    remesh_hero_cond: Optional[str] = None
    remesh_hero_edge_mm: float = 0.48
    remesh_hero_iterations: int = 3
    remesh_hero_max_surf_dist_mm: float = 0.015
    subdivide_passes: int = 2
    subdivide_min_edge_forged_mm: float = 2.6
    subdivide_min_edge_organic_mm: float = 2.2
    subdivide_min_edge_seam_mm: float = 2.0
    subdivide_min_edge_cast_mm: float = 3.2
    # Protection thresholds (auto-mask)
    edge_thickness_protect_mm: float = 7.2
    edge_convex_angle_protect_deg: float = 114.0
    crest_convex_angle_protect_deg: float = 30.0
    protect_falloff_rings: int = 2
    # Concave boolean weld fillet easing (authentic lost-wax cast internal corners)
    concave_crease_deg: float = 22.0
    fillet_iters: int = 5
    fillet_push_mm: float = 0.24
    fillet_max_disp_mm: float = 0.42
    # Structural cast shoulder micro-chamfer softening (NEVER on cutting edges/crests!)
    shoulder_min_deg: float = 30.0
    shoulder_max_deg: float = 104.0
    shoulder_soften_iters: int = 2
    shoulder_max_disp_mm: float = 0.20
    # Multi-material analytical micro-displacement amplitudes (mm)
    forged_style: str = "sparse_peen_scale"  # "weta_anvil_flats" (V6!) | "museum_forged_steel" | "sparse_peen_scale" | "planished_facets"
    forged_planish_tilt_deg: float = 4.2
    forged_peen_depth_mm: float = 0.20
    forged_peen_cell_mm: float = 8.5
    forged_scale_mm: float = 0.06
    cast_grain_mm: float = 0.13
    wood_style: str = "split_oak"  # "chisel_pores" (V6 smooth walnut/oak!) | "split_oak"
    wood_fiber_depth_mm: float = 0.45
    leather_pebble_mm: float = 0.20
    edge_wear_mm: float = 0.30
    n_battle_nicks: int = 0                 # Asymmetric micro-dings/nicks strictly on cast/forged shoulders (breaks CAD symmetry!)
    battle_nick_depth_mm: float = 0.55      # Depth of subtle hand-forged edge dings (mm)
    bevel_grind_grain_mm: float = 0.0       # Smooth Nyquist-clean forged bevel flow strictly >edge_thickness away from 0.000mm apex!
    hand_forged_edge_drift_mm: float = 0.0  # Smooth C2 low-freq 3D organic hand-wrought drift breaking ruler-straight CAD arrises!
    crest_hand_chase_mm: float = 0.0        # Subtle hand-chased asymmetry & peened facets strictly on ornamental `protect_crest` (NEVER on cutting edge!)
    # Material seam transitions (including physical V-groove inlay channels readable in monochrome clay!)
    seam_band_mm: float = 3.2
    seam_tuck_mm: float = 0.26
    seam_collar_ease_mm: float = 0.16
    seam_channel_depth_mm: float = 0.42
    seed: int = 42
    # Optional diagnostic visualization
    mask_preview_path: Optional[str] = None
    # Explicit semantic overrides (optional; auto-classifier handles everything else)
    zones: List[FinishZoneSpec] = field(default_factory=list)


def apply_selective_finish(
    stl_in: Path,
    stl_out: Path,
    config: Optional[SelectiveFinishConfig] = None,
    telemetry_out: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Run zero-voxel Selective Zone-Protected Micro-Finishing on `stl_in` -> `stl_out`
    using headless Blender 5.2 `bmesh` + BVHTree + NumPy, then verify watertight QA.
    """
    from cosplaydad.cad.mesh_qa import audit_stl_watertight
    from cosplaydad.config import find_blender_exe

    cfg = config or SelectiveFinishConfig()
    stl_in = Path(stl_in).resolve()
    stl_out = Path(stl_out).resolve()
    stl_out.parent.mkdir(parents=True, exist_ok=True)
    if not stl_in.is_file():
        raise FileNotFoundError(f"STL not found: {stl_in}")

    t0 = time.perf_counter()
    # STAGE 0 (V5): Feature-Locked Isotropic Explicit Remesh (ZERO global voxel grid!)
    # Converts skinny CAD slivers & huge sparse planes into equilateral sculptable triangles
    # while HARD-LOCKING every sharp edge (> remesh_feature_deg) & reprojecting onto the exact surface!
    remesh_tmp: Optional[Path] = None
    blender_in = stl_in
    if cfg.remesh_mode == "isotropic_feature_locked":
        import pymeshlab
        import trimesh

        remesh_tmp = stl_out.with_name(f".{stl_out.stem}_iso_pre.stl")
        base_len = float(cfg.remesh_target_edge_mm)
        hero_len = float(cfg.remesh_hero_edge_mm)
        cap_tris = int(cfg.max_tris * 0.95)
        ms0 = pymeshlab.MeshSet()

        # V6.2 ZERO-QEM-COLLAPSE ADAPTIVE GUARD:
        # NEVER let quadric_edge_collapse wipe out interior vertices on flat oak/bolster/blade planes
        # BEFORE sculpting! If isotropic remeshing overshoots max_tris, smoothly rescale targetlen
        # by sqrt(curr / target) and re-remesh isotropically so EVERY flat face keeps uniform tris!
        for _attempt in range(3):
            ms0 = pymeshlab.MeshSet()
            ms0.load_new_mesh(str(stl_in))
            ms0.meshing_remove_duplicate_vertices()
            ms0.meshing_remove_duplicate_faces()
            ms0.meshing_remove_null_faces()
            ms0.meshing_isotropic_explicit_remeshing(
                iterations=int(cfg.remesh_iterations),
                adaptive=True,
                selectedonly=False,
                targetlen=pymeshlab.PureValue(base_len),
                featuredeg=float(cfg.remesh_feature_deg),
                checksurfdist=True,
                maxsurfdist=pymeshlab.PureValue(float(cfg.remesh_max_surf_dist_mm)),
                splitflag=True,
                collapseflag=True,
                swapflag=True,
                smoothflag=True,
                reprojectflag=True,
            )
            if cfg.remesh_hero_cond:
                ms0.compute_selection_by_condition_per_face(condselect=str(cfg.remesh_hero_cond))
                ms0.meshing_isotropic_explicit_remeshing(
                    iterations=int(cfg.remesh_hero_iterations),
                    adaptive=True,
                    selectedonly=True,
                    targetlen=pymeshlab.PureValue(hero_len),
                    featuredeg=float(cfg.remesh_feature_deg),
                    checksurfdist=True,
                    maxsurfdist=pymeshlab.PureValue(float(cfg.remesh_hero_max_surf_dist_mm)),
                    splitflag=True,
                    collapseflag=True,
                    swapflag=True,
                    smoothflag=True,
                    reprojectflag=True,
                )
                ms0.set_selection_none(allfaces=True, allverts=True)
            n_cur = ms0.current_mesh().face_number()
            if n_cur <= cap_tris:
                break
            sc_up = math.sqrt(float(n_cur) / float(cfg.max_tris * 0.85)) * 1.04
            base_len *= sc_up
            hero_len *= sc_up

        used_qem_pre = False
        if ms0.current_mesh().face_number() > int(cfg.max_tris * 0.97):
            used_qem_pre = True
            ms0.meshing_decimation_quadric_edge_collapse(
                targetfacenum=int(cfg.max_tris * 0.94),
                preserveboundary=True,
                preservenormal=True,
                preservetopology=True,
                qualitythr=0.5,
            )
        print(
            f"  [selective_finish Stage0] base={base_len:.2f}mm hero={hero_len:.2f}mm -> "
            f"{ms0.current_mesh().face_number():,} tris (qem_pre={used_qem_pre})",
            flush=True,
        )
        try:
            ms0.meshing_re_orient_faces_coherently()
        except Exception:
            pass
        ms0.save_current_mesh(str(remesh_tmp), binary=True)
        # Ensure zero flipped edges before Blender displacement
        pre_qa = audit_stl_watertight(remesh_tmp)
        if pre_qa["open_edges"] == 0 and pre_qa["nonmanifold_edges"] == 0 and not pre_qa["is_closed_manifold"]:
            tm0 = trimesh.load_mesh(str(remesh_tmp), force="mesh", process=True)
            trimesh.repair.fix_winding(tm0)
            trimesh.repair.fix_inversion(tm0)
            tm0.export(str(remesh_tmp))
        blender_in = remesh_tmp

    tmp_json = stl_out.with_name(f".{stl_out.stem}_sf_telemetry.json")
    payload = {
        "stl_in": str(blender_in),
        "stl_orig": str(stl_in),
        "stl_out": str(stl_out),
        "telemetry_out": str(tmp_json),
        "config": {
            **{k: v for k, v in asdict(cfg).items() if k != "zones"},
            "zones": [asdict(z) for z in cfg.zones],
        },
    }

    cmd = [
        find_blender_exe(),
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        json.dumps(payload),
    ]
    from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock

    with acquire_blender_gpu_lock():
        res = subprocess.run(cmd, capture_output=True, text=True)
    if remesh_tmp is not None:
        remesh_tmp.unlink(missing_ok=True)
    if res.returncode != 0 or not stl_out.is_file():
        raise RuntimeError(
            f"Selective finish failed (rc={res.returncode}):\n{res.stderr[-1800:]}\n{res.stdout[-1000:]}"
        )

    telemetry: Dict[str, Any] = {}
    if tmp_json.is_file():
        telemetry = json.loads(tmp_json.read_text(encoding="utf-8"))
        tmp_json.unlink(missing_ok=True)

    # Host-side watertight verification & guaranteed manifold cleanup if needed
    topo = audit_stl_watertight(stl_out)
    if (not topo["is_closed_manifold"]) or (topo["triangles"] > cfg.max_tris):
        import pymeshlab

        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(str(stl_out))
        # Safe single-pass watertight cleanup (`selfintersection=False` avoids PyMeshLab C++ crash!)
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_duplicate_faces()
        ms.meshing_remove_null_faces()
        ms.meshing_repair_non_manifold_edges(method=0)
        ms.meshing_repair_non_manifold_vertices()
        try:
            ms.meshing_remove_connected_component_by_diameter(
                mincomponentdiag=pymeshlab.PercentageValue(25.0)
            )
        except Exception:
            pass
        try:
            ms.meshing_close_holes(maxholesize=120, newfaceselected=False, selfintersection=False)
        except Exception:
            pass
        ms.meshing_remove_null_faces()
        try:
            ms.meshing_re_orient_faces_coherently()
        except Exception:
            pass
        if ms.current_mesh().face_number() > cfg.max_tris:
            ms.meshing_decimation_quadric_edge_collapse(
                targetfacenum=int(cfg.max_tris * 0.96),
                preserveboundary=True,
                preservenormal=True,
                preservetopology=True,
                qualitythr=0.5,
            )
            ms.meshing_repair_non_manifold_edges()
            ms.meshing_remove_null_faces()
            try:
                ms.meshing_close_holes(maxholesize=200)
            except Exception:
                pass
            try:
                ms.meshing_re_orient_faces_coherently()
            except Exception:
                pass
        ms.save_current_mesh(str(stl_out), binary=True)
        topo = audit_stl_watertight(stl_out)

    # Winding/orientation lock via trimesh if open==0 & nm==0 but winding flipped
    import trimesh

    if topo["open_edges"] == 0 and topo["nonmanifold_edges"] == 0 and not topo["is_closed_manifold"]:
        tm_fix = trimesh.load_mesh(str(stl_out), force="mesh", process=True)
        trimesh.repair.fix_winding(tm_fix)
        trimesh.repair.fix_inversion(tm_fix)
        tm_fix.export(str(stl_out))
        topo = audit_stl_watertight(stl_out)

    # Single-island check via trimesh
    tm = trimesh.load_mesh(str(stl_out), force="mesh", process=True)
    try:
        islands = len(tm.split(only_watertight=False))
    except Exception:
        islands = 1

    telemetry["runtime_s"] = round(time.perf_counter() - t0, 2)
    telemetry["qa"] = {
        "triangles": int(topo["triangles"]),
        "open_edges": int(topo["open_edges"]),
        "nonmanifold_edges": int(topo["nonmanifold_edges"]),
        "degenerate_tris": int(topo["degenerate_tris"]),
        "is_closed_manifold": bool(topo["is_closed_manifold"]),
        "islands": int(islands),
        "qa_pass": bool(topo["is_closed_manifold"] and islands == 1 and topo["triangles"] <= 350_000),
    }

    if telemetry_out is not None:
        Path(telemetry_out).parent.mkdir(parents=True, exist_ok=True)
        Path(telemetry_out).write_text(json.dumps(telemetry, indent=2), encoding="utf-8")

    # Optional visual protection-mask proof plate
    if cfg.mask_preview_path:
        _render_mask_preview_if_saved(Path(cfg.mask_preview_path))

    return telemetry


def _render_mask_preview_if_saved(preview_path: Path) -> None:
    """No-op hook; Blender side writes the raw mask preview directly via numpy+PPM/BMP converted by PIL."""
    raw_npz = preview_path.with_suffix(".mask.npz")
    if not raw_npz.is_file():
        return
    try:
        from PIL import Image, ImageDraw, ImageFont

        with np.load(raw_npz) as data:
            verts = data["verts"].copy()      # (N, 3)
            z_type = data["zone_id"].copy()   # (N,) uint8: 0=cast, 1=forged, 2=wood, 3=leather, 4=protect_crest, 5=protect_edge, 6=seam
            prot = data["prot"].copy()        # (N,) float32
            fillet = data["fillet"].copy()    # (N,) float32

        # Palette matching legend
        # 0 cast_metal=teal, 1 forged_metal=cyan, 2 wood=amber, 3 leather=magenta,
        # 4 protect_crest=gold, 5 protect_edge=red, 6 seam_band=white
        pal = np.array([
            [56, 178, 162],
            [68, 168, 255],
            [212, 138, 62],
            [196, 86, 212],
            [250, 210, 62],
            [248, 58, 58],
            [242, 245, 250],
        ], dtype=np.uint8)
        cols = pal[np.clip(z_type, 0, len(pal) - 1)]
        # Highlight concave weld fillet junctions bright emerald green where un-protected
        f_hi = (fillet > 0.35) & (prot < 0.5) & (z_type != 6)
        cols[f_hi] = np.array([62, 232, 128], dtype=np.uint8)

        # Render two ortho scatter projections: Front (-Y looking at XZ) + Edge-On (+X looking at YZ)
        w_img, h_img = 1100, 920
        canvas = Image.new("RGB", (w_img, h_img), (14, 17, 23))
        draw = ImageDraw.Draw(canvas)

        zmin, zmax = float(verts[:, 2].min()), float(verts[:, 2].max())
        xmin, xmax = float(verts[:, 0].min()), float(verts[:, 0].max())
        ymin, ymax = float(verts[:, 1].min()), float(verts[:, 1].max())
        zh = max(1e-3, zmax - zmin)
        xw = max(1e-3, xmax - xmin)
        yw = max(1e-3, ymax - ymin)

        def _plot_view(ax_x: int, ox: int, vw: int, flip_y: bool, title: str) -> None:
            sc = min((vw - 40) / max(xw if ax_x == 0 else yw, 1e-3), (h_img - 130) / zh)
            cx = 0.5 * (xmin + xmax) if ax_x == 0 else 0.5 * (ymin + ymax)
            cz = 0.5 * (zmin + zmax)
            px = np.round(ox + vw * 0.5 + (verts[:, ax_x] - cx) * sc).astype(np.int32)
            py = np.round(70 + (h_img - 130) * 0.5 - (verts[:, 2] - cz) * sc).astype(np.int32)
            ok = (px >= ox + 4) & (px < ox + vw - 4) & (py >= 52) & (py < h_img - 56)
            px, py = px[ok], py[ok]
            # Depth sort back-to-front so front face & edges read cleanly
            dep = verts[ok, 1] if ax_x == 0 else -verts[ok, 0]
            order = np.argsort(dep)
            px, py, c_ok = px[order], py[order], cols[ok][order]
            arr = np.array(canvas)
            # 2x2 splat for dense clean coverage
            for dy in (0, 1):
                for dx in (0, 1):
                    xx = np.clip(px + dx, 0, w_img - 1)
                    yy = np.clip(py + dy, 0, h_img - 1)
                    arr[yy, xx] = c_ok
            canvas.paste(Image.fromarray(arr))
            draw.text((ox + 20, 18), title, fill=(242, 246, 252), font=_safe_font(18))

        _plot_view(0, 0, 660, False, "FRONT PROTECTION & ZONE MASK (X-Z)")
        _plot_view(1, 660, 440, False, "EDGE-ON TAPER MASK (Y-Z)")
        draw.line([(660, 0), (660, h_img - 52)], fill=(54, 62, 78), width=2)

        # Bottom legend
        legend = [
            ("PROTECTED EDGE (0.00mm)", (248, 58, 58)),
            ("PROTECTED CREST", (250, 210, 62)),
            ("FORGED HAMMER", (68, 168, 255)),
            ("CAST FILLET", (62, 232, 128)),
            ("CAST EASE", (56, 178, 162)),
            ("WOOD GRAIN", (212, 138, 62)),
            ("LEATHER", (196, 86, 212)),
            ("SEAM", (242, 245, 250)),
        ]
        lx = 16
        f_sm = _safe_font(13)
        for lbl, col in legend:
            draw.rectangle([lx, h_img - 36, lx + 14, h_img - 22], fill=col)
            draw.text((lx + 20, h_img - 37), lbl, fill=(214, 224, 238), font=f_sm)
            lx += max(118, len(lbl) * 7 + 34)
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(preview_path, quality=92)
    finally:
        raw_npz.unlink(missing_ok=True)


def _safe_font(size: int):
    from PIL import ImageFont

    for fp in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


# ==============================================================================
# BLENDER 5.2 HEADLESS `bmesh` + BVHTree + NUMPY ENGINE (ZERO VOXEL REMESH!)
# ==============================================================================
ZONE_NAMES = ["cast_metal", "forged_metal", "wood", "leather", "protect_crest", "protect_edge", "seam_band"]
ZONE_ID = {name: i for i, name in enumerate(ZONE_NAMES)}


def _hash_3d_voronoi_peen(pts: np.ndarray, cell_mm: float, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    """
    Fast vectorized 3D object-space Voronoi hammer-peen bowl field (zero stretching on
    curved blades, sabers, axes, or seaxes!). Returns `(bowl_norm [0..1.2], ridge_edge [0..1])`
    using a deterministic integer hash over the 27 neighboring 3D lattice cells!
    """
    inv_c = 1.0 / max(1e-3, cell_mm)
    gp = pts * inv_c
    base = np.floor(gp).astype(np.int64)
    n = len(pts)
    d1 = np.full(n, 1e9, dtype=np.float32)
    d2 = np.full(n, 1e9, dtype=np.float32)
    w_best = np.ones(n, dtype=np.float32)

    s_u = np.int64(seed * 73856093)
    p1, p2, p3 = np.int64(73856093), np.int64(19349663), np.int64(83492791)
    mask = np.int64(0x7FFFFFFF)
    inv_m = np.float32(1.0 / 2147483647.0)

    def _h3(ix, iy, iz, salt: int):
        h = (ix * p1) ^ (iy * p2) ^ (iz * p3) ^ np.int64(salt) ^ s_u
        h = ((h >> 13) ^ h) * np.int64(1274126177)
        h = (h ^ (h >> 16)) & mask
        return h.astype(np.float32) * inv_m

    for dz in (-1, 0, 1):
        cz = base[:, 2] + dz
        for dy in (-1, 0, 1):
            cy = base[:, 1] + dy
            for dx in (-1, 0, 1):
                cx = base[:, 0] + dx
                jx = 0.16 + 0.68 * _h3(cx, cy, cz, 11)
                jy = 0.16 + 0.68 * _h3(cx, cy, cz, 29)
                jz = 0.16 + 0.68 * _h3(cx, cy, cz, 53)
                sx = cx.astype(np.float32) + jx
                sy = cy.astype(np.float32) + jy
                sz = cz.astype(np.float32) + jz
                dd = (gp[:, 0] - sx) ** 2 + (gp[:, 1] - sy) ** 2 + (gp[:, 2] - sz) ** 2
                # Track nearest & second-nearest for authentic faceted hammer peen ridge!
                closer1 = dd < d1
                d2 = np.where(closer1, d1, np.minimum(d2, dd))
                d1 = np.where(closer1, dd, d1)
                if np.any(closer1):
                    w = 0.72 + 0.56 * _h3(cx, cy, cz, 79)
                    w_best = np.where(closer1, w, w_best)

    # Smooth shallow concave hammer-strike dish rising to crisp ridge at cell border
    bowl = w_best * np.clip(d1 / 0.42, 0.0, 1.20)
    # Ridge highlights right along Voronoi bisector where |sqrt(d2) - sqrt(d1)| is tiny
    sep = np.sqrt(np.maximum(d2, 0.0)) - np.sqrt(np.maximum(d1, 0.0))
    ridge = np.exp(-((sep / 0.09) ** 2)).astype(np.float32)
    return bowl.astype(np.float32), ridge


def _planished_hammer_facets_3d(
    pts: np.ndarray,
    normals: np.ndarray,
    cell_mm: float,
    depth_mm: float,
    tilt_deg: float,
    seed: int,
) -> np.ndarray:
    """
    V5.5 True Museum Blacksmith Planishing Hammer Facets (ZERO blobby orange-peel dimples!):
    Computes exact 3D Euclidean Voronoi strike cells and assigns each cell a crisp FLAT
    tilted tangent hammer plane (`h_k = b_k + tan(tilt) * dot(g_k, dt_tangent)`) with a
    subtle shallow anvil dish (`15%`) and micro-chamfered polygonal arris transitions where
    adjacent hammer blows meet (`d2 - d1 < 0.12`). Reads unmistakably in BOTH Honest Matte
    Clay and Metallic Macro!
    """
    inv_c = 1.0 / max(1e-3, cell_mm)
    gp = pts * inv_c
    base = np.floor(gp).astype(np.int64)
    n = len(pts)

    s_u = np.int64(seed * 73856093)
    p1, p2, p3 = np.int64(73856093), np.int64(19349663), np.int64(83492791)
    mask = np.int64(0x7FFFFFFF)
    inv_m = np.float32(1.0 / 2147483647.0)

    def _h3(ix, iy, iz, salt: int):
        h = (ix * p1) ^ (iy * p2) ^ (iz * p3) ^ np.int64(salt) ^ s_u
        h = ((h >> 13) ^ h) * np.int64(1274126177)
        h = (h ^ (h >> 16)) & mask
        return h.astype(np.float32) * inv_m

    tan_t = np.float32(math.tan(math.radians(tilt_deg)))
    d1 = np.full(n, 1e9, dtype=np.float32)
    d2 = np.full(n, 1e9, dtype=np.float32)
    h1 = np.zeros(n, dtype=np.float32)
    h2 = np.zeros(n, dtype=np.float32)

    for dz in (-1, 0, 1):
        cz = base[:, 2] + dz
        for dy in (-1, 0, 1):
            cy = base[:, 1] + dy
            for dx in (-1, 0, 1):
                cx = base[:, 0] + dx
                sx = (cx.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 13)) * np.float32(cell_mm)
                sy = (cy.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 31)) * np.float32(cell_mm)
                sz = (cz.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 59)) * np.float32(cell_mm)
                rx = pts[:, 0] - sx
                ry = pts[:, 1] - sy
                rz = pts[:, 2] - sz
                # True 3D Voronoi cell distance (eliminates cross-plane bleed!)
                dd = (rx * rx + ry * ry + rz * rz) * np.float32(inv_c * inv_c)

                closer1 = dd < d1
                closer2 = (~closer1) & (dd < d2)
                if not (np.any(closer1) or np.any(closer2)):
                    continue

                # Project onto tangent plane for flat tilted hammer strike height
                nd = rx * normals[:, 0] + ry * normals[:, 1] + rz * normals[:, 2]
                tx = rx - nd * normals[:, 0]
                ty = ry - nd * normals[:, 1]
                tz = rz - nd * normals[:, 2]
                d2_t = (tx * tx + ty * ty + tz * tz) * np.float32(inv_c * inv_c)

                gx = _h3(cx, cy, cz, 83) * 2.0 - 1.0
                gy = _h3(cx, cy, cz, 101) * 2.0 - 1.0
                gz = _h3(cx, cy, cz, 127) * 2.0 - 1.0
                gn = np.sqrt(gx * gx + gy * gy + gz * gz) + np.float32(1e-5)
                gx /= gn
                gy /= gn
                gz /= gn

                # Flat tilted planishing hammer plane + slight recessed strike center (true forged flat!)
                b_off = (_h3(cx, cy, cz, 149) - np.float32(0.52)) * np.float32(depth_mm * 0.90)
                slope = tan_t * (gx * tx + gy * ty + gz * tz)
                h_cell = b_off + np.clip(slope, -depth_mm * 0.85, depth_mm * 0.85) + np.float32(depth_mm * 0.22) * np.clip(d2_t, 0.0, 1.2)

                h2 = np.where(closer1, h1, np.where(closer2, h_cell, h2))
                d2 = np.where(closer1, d1, np.where(closer2, dd, d2))
                h1 = np.where(closer1, h_cell, h1)
                d1 = np.where(closer1, dd, d1)

    # Crisp smooth blend ONLY along the narrow Voronoi facet arris (`sep < 0.14`) so every facet reads flat & clean!
    sep = np.sqrt(np.maximum(d2, np.float32(0.0))) - np.sqrt(np.maximum(d1, np.float32(0.0)))
    blend = np.clip(sep / np.float32(0.14), np.float32(0.0), np.float32(1.0))
    w_self = np.float32(0.5) + np.float32(0.5) * (blend * blend * (np.float32(3.0) - np.float32(2.0) * blend))
    # Subtle raised blacksmith arris micro-catchlight right along facet seams
    arris = np.float32(depth_mm * 0.10) * np.exp(-((sep / np.float32(0.07)) ** 2))
    return (w_self * h1 + (np.float32(1.0) - w_self) * h2 + arris).astype(np.float32)


def _sparse_blacksmith_peen_3d(
    pts: np.ndarray,
    normals: np.ndarray,
    cell_mm: float,
    depth_mm: float,
    seed: int,
    coverage: float = 0.36,
) -> np.ndarray:
    """
    V5.6 Weta-Grade Sparse Blacksmith Peen & Directional Forge-Grind Micro-Relief:
    ZERO crumpled tin-foil noise! Leaves ~64% of forged steel as clean taut metal
    (with subtle longitudinal whetstone grind micro-striations) punctuated by crisp,
    shallow, flat-bottomed circular/elliptical blacksmith hammer-peen strikes (`coverage=36%`)!
    """
    inv_c = 1.0 / max(1e-3, cell_mm)
    gp = pts * inv_c
    base = np.floor(gp).astype(np.int64)
    n = len(pts)

    s_u = np.int64(seed * 73856093)
    p1, p2, p3 = np.int64(73856093), np.int64(19349663), np.int64(83492791)
    mask = np.int64(0x7FFFFFFF)
    inv_m = np.float32(1.0 / 2147483647.0)

    def _h3(ix, iy, iz, salt: int):
        h = (ix * p1) ^ (iy * p2) ^ (iz * p3) ^ np.int64(salt) ^ s_u
        h = ((h >> 13) ^ h) * np.int64(1274126177)
        h = (h ^ (h >> 16)) & mask
        return h.astype(np.float32) * inv_m

    indent = np.zeros(n, dtype=np.float32)
    for dz in (-1, 0, 1):
        cz = base[:, 2] + dz
        for dy in (-1, 0, 1):
            cy = base[:, 1] + dy
            for dx in (-1, 0, 1):
                cx = base[:, 0] + dx
                active = _h3(cx, cy, cz, 7) < np.float32(coverage)
                if not np.any(active):
                    continue
                sx = (cx.astype(np.float32) + 0.18 + 0.64 * _h3(cx, cy, cz, 19)) * np.float32(cell_mm)
                sy = (cy.astype(np.float32) + 0.18 + 0.64 * _h3(cx, cy, cz, 37)) * np.float32(cell_mm)
                sz = (cz.astype(np.float32) + 0.18 + 0.64 * _h3(cx, cy, cz, 61)) * np.float32(cell_mm)
                rx = pts[:, 0] - sx
                ry = pts[:, 1] - sy
                rz = pts[:, 2] - sz
                nd = rx * normals[:, 0] + ry * normals[:, 1] + rz * normals[:, 2]
                in_slab = active & (np.abs(nd) < np.float32(cell_mm * 0.65))
                if not np.any(in_slab):
                    continue
                tx = rx - nd * normals[:, 0]
                ty = ry - nd * normals[:, 1]
                tz = rz - nd * normals[:, 2]
                rad = np.float32(cell_mm) * (np.float32(0.24) + np.float32(0.22) * _h3(cx, cy, cz, 89))
                d_t = np.sqrt(tx * tx + ty * ty + tz * tz + np.float32(1e-9)) / rad
                inside = in_slab & (d_t < np.float32(1.0))
                if np.any(inside):
                    s_amp = np.float32(0.65) + np.float32(0.55) * _h3(cx, cy, cz, 107)
                    dish = -np.float32(depth_mm) * s_amp * np.power(np.clip(np.float32(1.0) - d_t * d_t, 0.0, 1.0), np.float32(1.35))
                    indent = np.where(inside, np.minimum(indent, dish), indent)

    # Subtle directional longitudinal whetstone/forge grind grain along Z (kills sterile CAD flatness without wavy foil!)
    pts_g = pts.copy()
    pts_g[:, 2] *= np.float32(0.14)
    grind = np.float32(depth_mm * 0.22) * _fbm_trig_3d(pts_g, freq=0.65, seed=seed + 29)
    swell = np.float32(depth_mm * 0.14) * _fbm_trig_3d(pts, freq=0.045, seed=seed + 43)
    return (indent + grind + swell).astype(np.float32)


def _point_in_poly_xz(px: np.ndarray, pz: np.ndarray, poly: Sequence[Sequence[float]]) -> np.ndarray:
    """Fast vectorized 2D ray-casting point-in-polygon mask for exact diagonal/curved zone boundaries (ZERO stair-steps!)."""
    inside = np.zeros(len(px), dtype=bool)
    n = len(poly)
    if n < 3:
        return inside
    j = n - 1
    for i in range(n):
        xi, zi = float(poly[i][0]), float(poly[i][1])
        xj, zj = float(poly[j][0]), float(poly[j][1])
        cond = ((zi > pz) != (zj > pz)) & (px < (xj - xi) * (pz - zi) / ((zj - zi) + 1e-12) + xi)
        inside ^= cond
        j = i
    return inside


def _blacksmith_concave_peens_3d(
    pts: np.ndarray,
    normals: np.ndarray,
    cell_mm: float,
    depth_mm: float,
    seed: int,
    coverage: float = 0.88,
) -> np.ndarray:
    """
    V6.2 Museum Blacksmith Overlapping Concave Hammer-Peen Bowls (ZERO domain-warp smears,
    ZERO horizontal digital streaks, ZERO sharp heightmap cliff artifacts!):
    Sculpts clean, varied-diameter overlapping circular/slightly-oval concave spherical-cap
    hammer bowls (`min`-composited so adjacent hammer blows intersect in crisp authentic
    forged inter-peen ridges!) plus subtle broad organic anvil swell & fine inward quench scale.
    """
    inv_c = 1.0 / max(1e-3, cell_mm)
    gp = pts * inv_c
    base = np.floor(gp).astype(np.int64)
    n = len(pts)

    s_u = np.int64(seed * 73856093)
    p1, p2, p3 = np.int64(73856093), np.int64(19349663), np.int64(83492791)
    mask = np.int64(0x7FFFFFFF)
    inv_m = np.float32(1.0 / 2147483647.0)

    def _h3(ix, iy, iz, salt: int):
        h = (ix * p1) ^ (iy * p2) ^ (iz * p3) ^ np.int64(salt) ^ s_u
        h = ((h >> 13) ^ h) * np.int64(1274126177)
        h = (h ^ (h >> 16)) & mask
        return h.astype(np.float32) * inv_m

    indent = np.zeros(n, dtype=np.float32)
    for dz in (-1, 0, 1):
        cz = base[:, 2] + dz
        for dy in (-1, 0, 1):
            cy = base[:, 1] + dy
            for dx in (-1, 0, 1):
                cx = base[:, 0] + dx
                active = _h3(cx, cy, cz, 13) < np.float32(coverage)
                if not np.any(active):
                    continue
                sx = (cx.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 29)) * np.float32(cell_mm)
                sy = (cy.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 47)) * np.float32(cell_mm)
                sz = (cz.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 71)) * np.float32(cell_mm)
                rx = pts[:, 0] - sx
                ry = pts[:, 1] - sy
                rz = pts[:, 2] - sz
                nd = rx * normals[:, 0] + ry * normals[:, 1] + rz * normals[:, 2]
                in_slab = active & (np.abs(nd) < np.float32(cell_mm * 0.75))
                if not np.any(in_slab):
                    continue
                tx = rx - nd * normals[:, 0]
                ty = ry - nd * normals[:, 1]
                tz = rz - nd * normals[:, 2]
                rad = np.float32(cell_mm) * (np.float32(0.42) + np.float32(0.28) * _h3(cx, cy, cz, 97))
                # Clean circular/gently-elliptical concave hammer bowl (zero smeared stretching!)
                d2 = (tx * tx + ty * ty + np.float32(0.84) * tz * tz) / (rad * rad)
                inside = in_slab & (d2 < np.float32(1.0))
                if np.any(inside):
                    amp = np.float32(0.62) + np.float32(0.56) * _h3(cx, cy, cz, 113)
                    # Smooth spherical-cap concave bowl meeting neighboring bowls in crisp natural ridges!
                    bowl = -np.float32(depth_mm) * amp * np.power(np.clip(np.float32(1.0) - d2, 0.0, 1.0), np.float32(1.22))
                    indent = np.where(inside, np.minimum(indent, bowl), indent)

    # Multi-scale organic blacksmith pass: 75% primary concave hammer bowls + 25% larger broad anvil depressions
    # (completely eliminates uniform Voronoi regularity while preserving crisp natural inter-peen ridges!)
    indent_lg = np.zeros(n, dtype=np.float32)
    cell_lg = cell_mm * 1.78
    inv_clg = 1.0 / max(1e-3, cell_lg)
    gp_lg = pts * inv_clg
    base_lg = np.floor(gp_lg).astype(np.int64)
    for dz in (-1, 0, 1):
        cz = base_lg[:, 2] + dz
        for dy in (-1, 0, 1):
            cy = base_lg[:, 1] + dy
            for dx in (-1, 0, 1):
                cx = base_lg[:, 0] + dx
                active = _h3(cx, cy, cz, 191) < np.float32(0.55)
                if not np.any(active):
                    continue
                sx = (cx.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 211)) * np.float32(cell_lg)
                sy = (cy.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 227)) * np.float32(cell_lg)
                sz = (cz.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 241)) * np.float32(cell_lg)
                rx, ry, rz = pts[:, 0] - sx, pts[:, 1] - sy, pts[:, 2] - sz
                nd = rx * normals[:, 0] + ry * normals[:, 1] + rz * normals[:, 2]
                in_slab = active & (np.abs(nd) < np.float32(cell_lg * 0.65))
                if not np.any(in_slab):
                    continue
                tx, ty, tz = rx - nd * normals[:, 0], ry - nd * normals[:, 1], rz - nd * normals[:, 2]
                rad = np.float32(cell_lg) * (np.float32(0.36) + np.float32(0.24) * _h3(cx, cy, cz, 257))
                d2 = (tx * tx + ty * ty + np.float32(0.75) * tz * tz) / (rad * rad)
                inside = in_slab & (d2 < np.float32(1.0))
                if np.any(inside):
                    amp = np.float32(0.42) + np.float32(0.36) * _h3(cx, cy, cz, 271)
                    bowl = -np.float32(depth_mm) * amp * np.power(np.clip(np.float32(1.0) - d2, 0.0, 1.0), np.float32(1.35))
                    indent_lg = np.where(inside, np.minimum(indent_lg, bowl), indent_lg)

    # Subtle authentic quench scale micro-pitting & broad gentle hand-forged organic swell
    pit_raw = _fbm_trig_3d(pts, freq=max(0.08, 1.9 / max(cell_mm, 4.0)), seed=seed + 79)
    pits = -np.float32(depth_mm * 0.22) * np.power(np.clip(-pit_raw - 0.22, 0.0, 1.0), 1.75)
    swell = np.float32(depth_mm * 0.20) * _fbm_trig_3d(pts, freq=max(0.018, 0.35 / max(cell_mm, 4.0)), seed=seed + 97)
    return (np.minimum(indent * np.float32(0.86), indent_lg) + np.float32(0.28) * indent_lg + pits + swell).astype(np.float32)


def _weta_anvil_flats_3d(
    pts: np.ndarray,
    normals: np.ndarray,
    cell_mm: float,
    depth_mm: float,
    seed: int,
    coverage: float = 0.52,
) -> np.ndarray:
    """
    V6 Weta Workshop Brute-de-Forge Anvil Flats (EXACT match to real museum dark forged iron!):
    Instead of granular stipple noise, sculpts LARGE, SHALLOW, FLAT-BOTTOMED IRREGULAR BLACKSMITH
    ANVIL DEPRESSIONS (`11-18 mm` wide, crisp smooth-stepped flat floors via `tanh` plateau,
    domain-warped scalloped rims!) + fine authentic forge-scale quench micro-craters!
    Reads unmistakably as real hand-forged museum iron in BOTH Honest Matte Clay & Macro PBR!
    """
    # Domain-warp query coordinates gently so anvil depressions have authentic organic irregular outlines (ZERO circular polka dots!)
    wx = np.float32(cell_mm * 0.24) * _fbm_trig_3d(pts, freq=0.14, seed=seed + 19)
    wy = np.float32(cell_mm * 0.24) * _fbm_trig_3d(pts, freq=0.14, seed=seed + 37)
    wz = np.float32(cell_mm * 0.24) * _fbm_trig_3d(pts, freq=0.14, seed=seed + 59)
    wpts = pts + np.column_stack([wx, wy, wz]).astype(np.float32)

    inv_c = 1.0 / max(1e-3, cell_mm)
    gp = wpts * inv_c
    base = np.floor(gp).astype(np.int64)
    n = len(pts)

    s_u = np.int64(seed * 73856093)
    p1, p2, p3 = np.int64(73856093), np.int64(19349663), np.int64(83492791)
    mask = np.int64(0x7FFFFFFF)
    inv_m = np.float32(1.0 / 2147483647.0)

    def _h3(ix, iy, iz, salt: int):
        h = (ix * p1) ^ (iy * p2) ^ (iz * p3) ^ np.int64(salt) ^ s_u
        h = ((h >> 13) ^ h) * np.int64(1274126177)
        h = (h ^ (h >> 16)) & mask
        return h.astype(np.float32) * inv_m

    indent = np.zeros(n, dtype=np.float32)
    for dz in (-1, 0, 1):
        cz = base[:, 2] + dz
        for dy in (-1, 0, 1):
            cy = base[:, 1] + dy
            for dx in (-1, 0, 1):
                cx = base[:, 0] + dx
                active = _h3(cx, cy, cz, 11) < np.float32(coverage)
                if not np.any(active):
                    continue
                sx = (cx.astype(np.float32) + 0.16 + 0.68 * _h3(cx, cy, cz, 23)) * np.float32(cell_mm)
                sy = (cy.astype(np.float32) + 0.16 + 0.68 * _h3(cx, cy, cz, 41)) * np.float32(cell_mm)
                sz = (cz.astype(np.float32) + 0.16 + 0.68 * _h3(cx, cy, cz, 67)) * np.float32(cell_mm)
                rx = wpts[:, 0] - sx
                ry = wpts[:, 1] - sy
                rz = wpts[:, 2] - sz
                nd = rx * normals[:, 0] + ry * normals[:, 1] + rz * normals[:, 2]
                in_slab = active & (np.abs(nd) < np.float32(cell_mm * 0.72))
                if not np.any(in_slab):
                    continue
                tx = rx - nd * normals[:, 0]
                ty = ry - nd * normals[:, 1]
                tz = rz - nd * normals[:, 2]
                rad = np.float32(cell_mm) * (np.float32(0.36) + np.float32(0.28) * _h3(cx, cy, cz, 89))
                # Elongated irregular forging strike
                d_r = np.sqrt(tx * tx + ty * ty + np.float32(0.58) * tz * tz + np.float32(1e-8)) / rad
                inside = in_slab & (d_r < np.float32(1.0))
                if np.any(inside):
                    amp = np.float32(0.55) + np.float32(0.65) * _h3(cx, cy, cz, 109)
                    # Flat-bottomed crisp-rimmed anvil depression (plateau across r<0.65, crisp beveled wall 0.65..1.0!)
                    u_wall = np.clip((np.float32(1.0) - d_r) / np.float32(0.38), np.float32(0.0), np.float32(1.0))
                    plateau = u_wall * u_wall * (np.float32(3.0) - np.float32(2.0) * u_wall)
                    dish = -np.float32(depth_mm) * amp * plateau
                    indent = np.where(inside, np.minimum(indent, dish), indent)

    # Subtle authentic hand-forged quench micro-pitting & broad gentle organic forge undulation
    pit_raw = _fbm_trig_3d(pts, freq=0.34, seed=seed + 79)
    pits = -np.float32(depth_mm * 0.32) * np.power(np.clip(-pit_raw - 0.24, 0.0, 1.0), 1.85)
    swell = np.float32(depth_mm * 0.16) * _fbm_trig_3d(pts, freq=0.042, seed=seed + 97)
    return (indent + pits + swell).astype(np.float32)


def _museum_forged_steel_3d(
    pts: np.ndarray,
    normals: np.ndarray,
    cell_mm: float,
    depth_mm: float,
    seed: int,
    tilt_deg: float = 2.8,
) -> np.ndarray:
    """
    V5.12 Weta Museum Hand-Forged Anvil-Planished Steel Surface (ZERO crumpled foil, ZERO sub-pixel invisibility!):
    Fuses:
      1. True directional flat-bottomed blacksmith planishing hammer facets (`tilt_deg=2.4-3.4°`)
         smoothly blended with shallow C2 concave anvil dishes (`coverage=78%`, `w^1.65`) so real
         forged metalwork reads unmistakably in Honest Matte Clay (`mean_disp ~ 0.40 * depth_mm`!)
      2. Nyquist-clean inward forge-scale quench specks + broad hand-forged organic swell!
    """
    inv_c = 1.0 / max(1e-3, cell_mm)
    gp = pts * inv_c
    base = np.floor(gp).astype(np.int64)
    n = len(pts)

    s_u = np.int64(seed * 73856093)
    p1, p2, p3 = np.int64(73856093), np.int64(19349663), np.int64(83492791)
    mask = np.int64(0x7FFFFFFF)
    inv_m = np.float32(1.0 / 2147483647.0)

    def _h3(ix, iy, iz, salt: int):
        h = (ix * p1) ^ (iy * p2) ^ (iz * p3) ^ np.int64(salt) ^ s_u
        h = ((h >> 13) ^ h) * np.int64(1274126177)
        h = (h ^ (h >> 16)) & mask
        return h.astype(np.float32) * inv_m

    # Directional overlapping blacksmith planishing blows (coverage ~78%, full-amplitude flat-dished facets!)
    dish_sum = np.zeros(n, dtype=np.float32)
    tan_t = np.float32(math.tan(math.radians(tilt_deg)))
    for dz in (-1, 0, 1):
        cz = base[:, 2] + dz
        for dy in (-1, 0, 1):
            cy = base[:, 1] + dy
            for dx in (-1, 0, 1):
                cx = base[:, 0] + dx
                active = _h3(cx, cy, cz, 11) < np.float32(0.78)
                if not np.any(active):
                    continue
                sx = (cx.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 23)) * np.float32(cell_mm)
                sy = (cy.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 41)) * np.float32(cell_mm)
                sz = (cz.astype(np.float32) + 0.14 + 0.72 * _h3(cx, cy, cz, 67)) * np.float32(cell_mm)
                rx = pts[:, 0] - sx
                ry = pts[:, 1] - sy
                rz = pts[:, 2] - sz
                nd = rx * normals[:, 0] + ry * normals[:, 1] + rz * normals[:, 2]
                in_slab = active & (np.abs(nd) < np.float32(cell_mm * 0.78))
                if not np.any(in_slab):
                    continue
                tx = rx - nd * normals[:, 0]
                ty = ry - nd * normals[:, 1]
                tz = rz - nd * normals[:, 2]
                # Cross-peen elongated oval hammer face along Z + subtle tilted hammer plane!
                rad = np.float32(cell_mm) * (np.float32(0.50) + np.float32(0.26) * _h3(cx, cy, cz, 89))
                d2 = (tx * tx + ty * ty + np.float32(0.68) * tz * tz) / (rad * rad)
                inside = in_slab & (d2 < np.float32(1.0))
                if np.any(inside):
                    amp = np.float32(0.62) + np.float32(0.58) * _h3(cx, cy, cz, 109)
                    # Directional tangent hammer tilt per strike cell (authentic flat-faced planishing!)
                    gx = _h3(cx, cy, cz, 131) * np.float32(2.0) - np.float32(1.0)
                    gz = (_h3(cx, cy, cz, 151) * np.float32(2.0) - np.float32(1.0)) * np.float32(0.6)
                    tilt_h = np.clip(tan_t * (gx * tx + gz * tz), -depth_mm * 0.45, depth_mm * 0.45)
                    w_bell = np.clip(np.float32(1.0) - d2, 0.0, 1.0)
                    # Broad flat-bottomed smooth anvil strike (`w^1.5` -> high visual readability in Clay, ZERO jagged spikes!)
                    dish = (-np.float32(depth_mm) * amp + tilt_h) * np.power(w_bell, np.float32(1.55))
                    dish_sum = np.where(inside, np.minimum(dish_sum, dish), dish_sum)

    # Nyquist-clean broad hand-forged organic swell + visible forged forge-scale quench specks
    pit_raw = _fbm_trig_3d(pts, freq=0.22, seed=seed + 53)
    pits = -np.float32(depth_mm * 0.46) * np.power(np.clip(-pit_raw - 0.16, 0.0, 1.0), 1.65)
    swell = np.float32(depth_mm * 0.34) * _fbm_trig_3d(pts, freq=0.045, seed=seed + 71)
    return (dish_sum + pits + swell).astype(np.float32)


def _fbm_trig_3d(pts: np.ndarray, freq: float, seed: int) -> np.ndarray:
    """Fast deterministic non-periodic 3D multi-octave trigonometric micro-relief (zero tile artifacts)."""
    rng = np.random.default_rng(seed)
    acc = np.zeros(len(pts), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    f = freq
    for _ in range(4):
        d = rng.normal(size=(3, 3)).astype(np.float32)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
        ph = rng.uniform(0.0, 2.0 * math.pi, size=3).astype(np.float32)
        proj = (pts * f) @ d.T + ph[None, :]
        acc += amp * (np.sin(proj[:, 0]) * np.cos(proj[:, 1]) + 0.5 * np.sin(proj[:, 2]))
        norm += amp * 1.5
        amp *= 0.52
        f *= 2.07
    return (acc / max(norm, 1e-6)).astype(np.float32)


def _assign_zone_ids(
    coords: np.ndarray,
    normals: np.ndarray,
    edges_arr: np.ndarray,
    edge_angle_deg: np.ndarray,
    thickness_mm: np.ndarray,
    cfg: Dict[str, Any],
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Compute per-vertex:
      - `zone_id` (uint8)
      - `prot_edge` [0..1]
      - `prot_crest` [0..1]
      - `concave_mask` [0..1]
      - `shoulder_mask` [0..1]
    Uses automatic geometric detection FIRST, then applies optional explicit `FinishZoneSpec`
    priority overrides cleanly!
    """
    n_v = len(coords)
    z_min, z_max = float(coords[:, 2].min()), float(coords[:, 2].max())
    x_min, x_max = float(coords[:, 0].min()), float(coords[:, 0].max())
    zh = max(1e-3, z_max - z_min)
    xw = max(1e-3, x_max - x_min)

    # Aggregate max convex & max concave edge dihedral angle touching each vertex
    v_max_conv = np.zeros(n_v, dtype=np.float32)
    v_max_conc = np.zeros(n_v, dtype=np.float32)
    v_edge_cnt = np.zeros(n_v, dtype=np.int32)
    v_sharp_cnt = np.zeros(n_v, dtype=np.int32)
    if len(edges_arr) > 0:
        u = edges_arr[:, 0]
        v = edges_arr[:, 1]
        conv = np.maximum(edge_angle_deg, 0.0).astype(np.float32)
        conc = np.maximum(-edge_angle_deg, 0.0).astype(np.float32)
        np.maximum.at(v_max_conv, u, conv)
        np.maximum.at(v_max_conv, v, conv)
        np.maximum.at(v_max_conc, u, conc)
        np.maximum.at(v_max_conc, v, conc)
        np.add.at(v_edge_cnt, u, 1)
        np.add.at(v_edge_cnt, v, 1)
        is_sh = (np.abs(edge_angle_deg) > 22.0).astype(np.int32)
        np.add.at(v_sharp_cnt, u, is_sh)
        np.add.at(v_sharp_cnt, v, is_sh)

    # Default auto-zone map: broad low-curvature faces -> forged_metal; others -> cast_metal
    zone_id = np.full(n_v, ZONE_ID["cast_metal"], dtype=np.uint8)
    broad_flat = (v_max_conv < 20.0) & (v_max_conc < 18.0)
    zone_id[broad_flat] = ZONE_ID["forged_metal"]

    # Track explicit zone priorities (default auto priority = 0)
    pri = np.zeros(n_v, dtype=np.int32)
    z_strength = np.ones(n_v, dtype=np.float32)
    explicit_zones = cfg.get("zones", [])
    for zs in sorted(explicit_zones, key=lambda item: int(item.get("priority", 10))):
        zt = str(zs["zone_type"])
        if zt not in ZONE_ID:
            continue
        is_frac = bool(zs.get("is_frac", False))
        zr = zs["z_range"]
        z0 = (z_min + float(zr[0]) * zh) if is_frac else float(zr[0])
        z1 = (z_min + float(zr[1]) * zh) if is_frac else float(zr[1])
        m = (coords[:, 2] >= z0) & (coords[:, 2] <= z1)
        if zs.get("x_range") is not None:
            xr = zs["x_range"]
            x0 = (x_min + float(xr[0]) * xw) if is_frac else float(xr[0])
            x1 = (x_min + float(xr[1]) * xw) if is_frac else float(xr[1])
            m &= (coords[:, 0] >= x0) & (coords[:, 0] <= x1)
        if zs.get("y_abs_min") is not None:
            m &= np.abs(coords[:, 1]) >= float(zs["y_abs_min"])
        if zs.get("y_abs_max") is not None:
            m &= np.abs(coords[:, 1]) <= float(zs["y_abs_max"])
        if zs.get("polygon_xz") is not None:
            m &= _point_in_poly_xz(coords[:, 0], coords[:, 2], zs["polygon_xz"])
        zp = int(zs.get("priority", 10))
        hit = m & (zp >= pri)
        if np.any(hit):
            # Inside explicit forged_metal or cast_metal, still protect sharp crest ridges separately
            zone_id[hit] = ZONE_ID[zt]
            pri[hit] = zp
            z_strength[hit] = float(zs.get("strength", 1.0))

    # 1. RAZOR CUTTING BEVEL PROTECTION (ONLY on forged_metal & protect_edge -> NEVER red-locks thick cast_metal bolsters/pommels/endcaps!)
    th_lim = float(cfg["edge_thickness_protect_mm"])
    ang_lim = float(cfg["edge_convex_angle_protect_deg"])
    eligible_thin_zone = (zone_id == ZONE_ID["forged_metal"]) | (zone_id == ZONE_ID["protect_edge"])
    prot_edge = (
        (eligible_thin_zone & ((thickness_mm < th_lim) | (v_max_conv >= ang_lim)))
        | (zone_id == ZONE_ID["protect_edge"])
    ).astype(np.float32)

    # Smooth expand edge protection by 1..N rings so ENTIRE razor bevel grind stays untouched!
    # Keep exact 1.0 on thin wedge/razor crest; cosine taper outside!
    raw_edge_core = prot_edge > 0.5
    if len(edges_arr) > 0:
        u, v = edges_arr[:, 0], edges_arr[:, 1]
        for r_i in range(int(cfg["protect_falloff_rings"])):
            decay = 1.0 if r_i == 0 else max(0.0, 1.0 - r_i / max(1.0, float(cfg["protect_falloff_rings"])))
            nxt = prot_edge.copy()
            # Only propagate along vertices that remain thin-ish (< 13 mm) or belong to protect_edge
            thin_band = (thickness_mm < th_lim * 1.95) | (zone_id == ZONE_ID["protect_edge"])
            prop_uv = np.where(thin_band[v], np.maximum(nxt[v], prot_edge[u] * decay), nxt[v])
            prop_vu = np.where(thin_band[u], np.maximum(nxt[u], prot_edge[v] * decay), nxt[u])
            np.maximum.at(nxt, v, prop_uv)
            np.maximum.at(nxt, u, prop_vu)
            prot_edge = nxt

    # Re-ensure explicit forged/wood/leather interior away from razor edges isn't swallowed
    prot_edge[raw_edge_core] = 1.0

    # 2. KNOTWORK, ENGRAVING & ORNAMENTAL CREST PROTECTION (explicit `protect_crest` ONLY -> unlocks foundry cast skin on broad pommels/guards/medallions!)
    crest_ang = float(cfg["crest_convex_angle_protect_deg"])
    prot_crest = (zone_id == ZONE_ID["protect_crest"]).astype(np.float32)
    # Also protect crisp blade fuller/arris ridges inside forged_metal where convex angle is very pronounced
    prot_crest = np.maximum(
        prot_crest,
        ((zone_id == ZONE_ID["forged_metal"]) & (v_max_conv >= 46.0)).astype(np.float32),
    )
    # 1-ring crest lock buffer so knotwork flat bevel crowns don't drift or round off
    if len(edges_arr) > 0:
        u, v = edges_arr[:, 0], edges_arr[:, 1]
        c_buf = prot_crest.copy()
        np.maximum.at(c_buf, v, prot_crest[u] * 0.72)
        np.maximum.at(c_buf, u, prot_crest[v] * 0.72)
        prot_crest = c_buf

    # 3. CONCAVE BOOLEAN WELD FILLETS (internal corners -> silky lost-wax cast fillets!)
    conc_lim = float(cfg["concave_crease_deg"])
    concave_mask = np.clip((v_max_conc - conc_lim) / 38.0, 0.0, 1.0).astype(np.float32)
    concave_mask *= (1.0 - np.clip(prot_edge, 0.0, 1.0))

    # 4. STRUCTURAL CAST SHOULDER MICRO-CHAMFER (mild non-razor convex corners NOT on protected crests!)
    sh_lo = float(cfg["shoulder_min_deg"])
    sh_hi = float(cfg["shoulder_max_deg"])
    is_cast_or_forged = (zone_id == ZONE_ID["cast_metal"]) | (zone_id == ZONE_ID["forged_metal"])
    shoulder_mask = (
        is_cast_or_forged
        & (v_max_conv >= sh_lo)
        & (v_max_conv <= sh_hi)
        & (prot_edge < 0.15)
        & (prot_crest < 0.20)
    ).astype(np.float32)

    return zone_id, prot_edge, prot_crest, concave_mask, shoulder_mask


def _detect_material_seams(
    coords: np.ndarray,
    zone_id: np.ndarray,
    edges_arr: np.ndarray,
    seam_band_mm: float,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Detect edges joining dissimilar material families (`wood`/`leather` <-> `cast_metal`/`forged_metal`,
    or `forged_metal` <-> `cast_metal`) and propagate a crisp 2-ring band:
      - `seam_organic_tuck` [0..1] on the wood/leather side (fitted tuck groove under collar!)
      - `seam_metal_lip` [0..1] on the metal side (subtle eased rolled collar lip!)
    """
    n_v = len(coords)
    tuck = np.zeros(n_v, dtype=np.float32)
    lip = np.zeros(n_v, dtype=np.float32)
    if len(edges_arr) == 0:
        return tuck, lip

    u, v = edges_arr[:, 0], edges_arr[:, 1]
    zu, zv = zone_id[u], zone_id[v]
    org = {ZONE_ID["wood"], ZONE_ID["leather"]}
    met = {ZONE_ID["cast_metal"], ZONE_ID["forged_metal"]}

    is_org_u = np.isin(zu, list(org))
    is_org_v = np.isin(zv, list(org))
    is_met_u = np.isin(zu, list(met))
    is_met_v = np.isin(zv, list(met))

    hit_ou_mv = is_org_u & is_met_v
    hit_ov_mu = is_org_v & is_met_u
    tuck[u[hit_ou_mv]] = 1.0
    tuck[v[hit_ov_mu]] = 1.0
    lip[v[hit_ou_mv]] = 1.0
    lip[u[hit_ov_mu]] = 1.0

    # Also catch forged <-> cast transition for smooth hand-fitted weld junction
    fc_uv = ((zu == ZONE_ID["forged_metal"]) & (zv == ZONE_ID["cast_metal"])) | (
        (zv == ZONE_ID["forged_metal"]) & (zu == ZONE_ID["cast_metal"])
    )
    lip[u[fc_uv]] = np.maximum(lip[u[fc_uv]], 0.65)
    lip[v[fc_uv]] = np.maximum(lip[v[fc_uv]], 0.65)

    # Propagate 2 rings weighted by actual edge length against `seam_band_mm`
    elen = np.linalg.norm(coords[v] - coords[u], axis=1).astype(np.float32)
    atten = np.exp(-elen / max(0.5, seam_band_mm * 0.55)).astype(np.float32)
    for _ in range(2):
        nt, nl = tuck.copy(), lip.copy()
        np.maximum.at(nt, v, np.where(np.isin(zv, list(org)), tuck[u] * atten, 0.0))
        np.maximum.at(nt, u, np.where(np.isin(zu, list(org)), tuck[v] * atten, 0.0))
        np.maximum.at(nl, v, np.where(np.isin(zv, list(met)), lip[u] * atten, 0.0))
        np.maximum.at(nl, u, np.where(np.isin(zu, list(met)), lip[v] * atten, 0.0))
        tuck, lip = nt, nl
    return tuck, lip


def _masked_taubin_relax(
    coords: np.ndarray,
    edges_arr: np.ndarray,
    weights: np.ndarray,
    iters: int,
    max_disp_mm: float,
    lam: float = 0.38,
    mu: float = -0.39,
) -> np.ndarray:
    """Volume-preserving masked Taubin smoothing strictly pinned (`w=0 -> delta=0.000mm`)."""
    if iters <= 0 or len(edges_arr) == 0 or not np.any(weights > 1e-4):
        return coords
    orig = coords.copy()
    cur = coords.copy()
    u, v = edges_arr[:, 0], edges_arr[:, 1]
    deg = np.zeros(len(coords), dtype=np.float32)
    np.add.at(deg, u, 1.0)
    np.add.at(deg, v, 1.0)
    inv_deg = 1.0 / np.maximum(deg, 1.0)

    def _step(p: np.ndarray, factor: float) -> np.ndarray:
        acc = np.zeros_like(p)
        np.add.at(acc, u, p[v])
        np.add.at(acc, v, p[u])
        avg = acc * inv_deg[:, None]
        lap = avg - p
        nxt = p + (factor * weights)[:, None] * lap
        return nxt

    for _ in range(iters):
        cur = _step(cur, lam)
        cur = _step(cur, mu)

    # Hard clamp total drift from original coordinate
    delta = cur - orig
    dlen = np.linalg.norm(delta, axis=1)
    over = dlen > max_disp_mm
    if np.any(over):
        delta[over] *= (max_disp_mm / np.maximum(dlen[over], 1e-8))[:, None]
    # Hard guarantee zero drift on completely locked vertices
    delta[weights <= 1e-5] = 0.0
    return orig + delta


def _run_inside_blender(payload: Dict[str, Any]) -> None:
    import bmesh  # type: ignore
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore
    from mathutils.bvhtree import BVHTree  # type: ignore

    stl_in = payload["stl_in"]
    stl_out = payload["stl_out"]
    cfg = payload["config"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=stl_in)
    else:
        bpy.ops.import_mesh.stl(filepath=stl_in)

    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not objs:
        raise RuntimeError(f"No mesh imported from {stl_in}")
    obj = objs[0]
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    # Build bmesh (ZERO voxel remeshing!)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    before_tris = sum(max(1, len(f.verts) - 2) for f in bm.faces)
    before_verts = len(bm.verts)

    # --- Helper to extract vectorized NumPy arrays from current bmesh ---
    def _extract_bm_arrays(bm_cur):
        bm_cur.verts.index_update()
        bm_cur.normal_update()
        bm_cur.edges.ensure_lookup_table()
        bm_cur.verts.ensure_lookup_table()
        c = np.array([v.co[:] for v in bm_cur.verts], dtype=np.float32)
        n = np.array([v.normal[:] for v in bm_cur.verts], dtype=np.float32)
        e_list = []
        a_list = []
        for e in bm_cur.edges:
            if len(e.link_faces) == 2:
                ang = math.degrees(e.calc_face_angle_signed(0.0))
                # Verify Blender convention: calc_face_angle_signed > 0 for CONVEX, < 0 for CONCAVE
            else:
                ang = 0.0
            e_list.append((e.verts[0].index, e.verts[1].index))
            a_list.append(ang)
        ea = np.asarray(e_list, dtype=np.int32)
        aa = np.asarray(a_list, dtype=np.float32)
        return c, n, ea, aa

    # --- Helper: fast opposing-normal thickness proxy via BVHTree ---
    def _ray_thickness_mm(bm_cur, coords_np: np.ndarray, normals_np: np.ndarray) -> np.ndarray:
        bvh = BVHTree.FromBMesh(bm_cur, epsilon=0.0)
        thk = np.full(len(coords_np), 50.0, dtype=np.float32)
        max_d = 18.0
        for i in range(len(coords_np)):
            nx, ny, nz = float(normals_np[i, 0]), float(normals_np[i, 1]), float(normals_np[i, 2])
            if nx * nx + ny * ny + nz * nz < 0.25:
                continue
            ori = Vector((float(coords_np[i, 0]) - nx * 0.08, float(coords_np[i, 1]) - ny * 0.08, float(coords_np[i, 2]) - nz * 0.08))
            dir_v = Vector((-nx, -ny, -nz))
            hit, hn, _idx, dist = bvh.ray_cast(ori, dir_v, max_d)
            if hit is not None and dist is not None:
                # True wedge / opposite wall has opposing normal (dot > 0.15 with -ray == dot < -0.15 with ray)
                if hn.dot(dir_v) > 0.25:
                    thk[i] = float(dist)
        return thk

    # Verify edge dihedral sign convention empirically once on a unit cube!
    test_bm = bmesh.new()
    bmesh.ops.create_cube(test_bm, size=2.0)
    test_bm.edges.ensure_lookup_table()
    cube_ang = test_bm.edges[0].calc_face_angle_signed(0.0)
    test_bm.free()
    # Flip sign if ever negative on a convex cube corner so >0 ALWAYS means convex!
    ang_sign = 1.0 if cube_ang >= 0.0 else -1.0

    # STAGE 1: Initial classification BEFORE targeted subdivision
    coords, normals, edges_arr, edge_ang = _extract_bm_arrays(bm)
    edge_ang *= ang_sign
    thk = _ray_thickness_mm(bm, coords, normals)
    zone_id, prot_edge, prot_crest, concave_mask, shoulder_mask = _assign_zone_ids(
        coords, normals, edges_arr, edge_ang, thk, cfg
    )

    # STAGE 2: Topology-Preserving Selective Edge-Splitting (NO voxel remesh!)
    # Enforce single-shell welded vertices BEFORE splitting so `subdivide_edges` never splits open seams!
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    coords, normals, edges_arr, edge_ang = _extract_bm_arrays(bm)
    edge_ang *= ang_sign
    thk = _ray_thickness_mm(bm, coords, normals)
    zone_id, prot_edge, prot_crest, concave_mask, shoulder_mask = _assign_zone_ids(
        coords, normals, edges_arr, edge_ang, thk, cfg
    )
    max_tris = int(cfg["max_tris"])
    # Skip partial bmesh edge-splitting when V5 feature-locked isotropic remesh already ran!
    sub_passes = 0 if str(cfg.get("remesh_mode", "edge_split")) == "isotropic_feature_locked" else int(cfg["subdivide_passes"])
    for p_i in range(sub_passes):
        # Compute per-pass cap so early passes never starve broad flat zones from being split repeatedly!
        est_tris = sum(max(1, len(f.verts) - 2) for f in bm.faces)
        if est_tris >= int(max_tris * 0.94):
            break
        bm.edges.ensure_lookup_table()
        bm.verts.index_update()
        # Pick long edges strictly OUTSIDE razor cutting edges & knotwork crests
        rem_room = max(0, (int(max_tris * 0.94) - est_tris) // 2)
        per_pass_cap = max(800, rem_room // max(1, (sub_passes - p_i)))
        candidates = []
        for e in bm.edges:
            i0, i1 = e.verts[0].index, e.verts[1].index
            pe_max = max(float(prot_edge[i0]), float(prot_edge[i1]))
            pc_max = max(float(prot_crest[i0]), float(prot_crest[i1]))
            if pe_max > 0.75 or pc_max > 0.75:
                continue
            elen = e.calc_length()
            z0, z1 = int(zone_id[i0]), int(zone_id[i1])
            is_seam = (z0 != z1)
            if is_seam:
                thr = float(cfg["subdivide_min_edge_seam_mm"])
            elif z0 in (ZONE_ID["wood"], ZONE_ID["leather"]) or z1 in (ZONE_ID["wood"], ZONE_ID["leather"]):
                thr = float(cfg["subdivide_min_edge_organic_mm"])
            elif z0 == ZONE_ID["forged_metal"] or z1 == ZONE_ID["forged_metal"]:
                thr = float(cfg["subdivide_min_edge_forged_mm"])
            else:
                thr = float(cfg["subdivide_min_edge_cast_mm"])
            if elen >= thr:
                # Prioritize LONGEST edges on broad forged flats, pommel, poll & guard planes first!
                prio = elen * (1.30 if is_seam else (1.25 if z0 == ZONE_ID["forged_metal"] else 1.0))
                candidates.append((prio, e))
        if not candidates:
            break
        candidates.sort(key=lambda t: t[0], reverse=True)
        pick_edges = [e for _, e in candidates[: min(len(candidates), per_pass_cap)]]
        bmesh.ops.subdivide_edges(bm, edges=pick_edges, cuts=1, use_grid_fill=False, smooth=0.0)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        # Re-classify newly created vertices accurately against geometry!
        coords, normals, edges_arr, edge_ang = _extract_bm_arrays(bm)
        edge_ang *= ang_sign
        thk = _ray_thickness_mm(bm, coords, normals)
        zone_id, prot_edge, prot_crest, concave_mask, shoulder_mask = _assign_zone_ids(
            coords, normals, edges_arr, edge_ang, thk, cfg
        )

    # Final exact arrays & material seam detection
    coords_orig = coords.copy()
    normals_orig = normals.copy()
    prot_total = np.clip(np.maximum(prot_edge, prot_crest), 0.0, 1.0)
    seam_tuck, seam_lip = _detect_material_seams(coords_orig, zone_id, edges_arr, float(cfg["seam_band_mm"]))

    # STAGE 3A: Concave Boolean Weld Fillets (pull internal 90° crevices softly outward!)
    cur = coords_orig.copy()
    fillet_w = np.clip(concave_mask * (1.0 - prot_edge), 0.0, 1.0)
    cur = _masked_taubin_relax(
        cur, edges_arr, fillet_w, iters=int(cfg["fillet_iters"]), max_disp_mm=float(cfg["fillet_max_disp_mm"])
    )
    # Add subtle physical fillet bevel mass filling concave creases (`-normal` points out from concave? Wait:
    # on a concave corner, vertex normal averages the two flanking faces pointing INTO the open air ->
    # moving `+normal * push` fills the sharp concave corner smoothly like a poured bronze fillet!)
    f_push = float(cfg["fillet_push_mm"]) * (fillet_w ** 1.35)
    cur += normals_orig * f_push[:, None]

    # STAGE 3B: Non-Uniform Organic Hand-Worked Cast Shoulder Micro-Chamfer Easing!
    ew_mm = float(cfg.get("edge_wear_mm", cfg["shoulder_max_disp_mm"]))
    wear_mod = 0.55 + 0.45 * np.clip(0.5 + 0.5 * _fbm_trig_3d(coords_orig, freq=0.065, seed=int(cfg["seed"]) + 151), 0.0, 1.0)
    sh_w = np.clip(shoulder_mask * (1.0 - prot_total) * wear_mod, 0.0, 1.0)
    cur = _masked_taubin_relax(
        cur, edges_arr, sh_w, iters=int(cfg["shoulder_soften_iters"]), max_disp_mm=max(float(cfg["shoulder_max_disp_mm"]), ew_mm)
    )

    # STAGE 4: Multi-Material Analytical Micro-Sculpting (strictly scaled by (1 - prot_total)^2!)
    free_w = (1.0 - prot_total) ** 2
    disp_n = np.zeros(len(cur), dtype=np.float32)

    # 4A. FORGED METAL: Smooth 2-ring boundary feather near protect_edge/protect_crest/cast_metal -> ZERO jagged bleed!
    m_forged = (zone_id == ZONE_ID["forged_metal"]) & (free_w > 0.02)
    if np.any(m_forged) and float(cfg["forged_peen_depth_mm"]) > 0.0:
        f_fade = np.ones(len(cur), dtype=np.float32)
        if len(edges_arr) > 0:
            u_f, v_f = edges_arr[:, 0], edges_arr[:, 1]
            # Any vertex NOT in forged_metal (or protected) acts as zero boundary anchor
            b_anchor = (zone_id != ZONE_ID["forged_metal"]) | (prot_edge > 0.45) | (prot_crest > 0.45)
            f_fade[b_anchor] = 0.0
            for ring_k in range(3):
                nxt_f = f_fade.copy()
                # Smoothly ramp up inward over 3 equilateral rings (0.0 -> 0.30 -> 0.72 -> 1.0)
                step_val = (0.28, 0.68, 1.0)[ring_k]
                touch_b = (f_fade[u_f] < step_val - 0.05) & (~b_anchor[v_f])
                touch_a = (f_fade[v_f] < step_val - 0.05) & (~b_anchor[u_f])
                if np.any(touch_b):
                    np.minimum.at(nxt_f, v_f[touch_b], np.float32(step_val))
                if np.any(touch_a):
                    np.minimum.at(nxt_f, u_f[touch_a], np.float32(step_val))
                f_fade = nxt_f
        pts_f = coords_orig[m_forged]
        nrm_f = normals_orig[m_forged]
        depth_f = float(cfg["forged_peen_depth_mm"])
        f_style = str(cfg.get("forged_style", "sparse_peen_scale"))
        if f_style == "blacksmith_concave_peens":
            peen_h = _blacksmith_concave_peens_3d(
                pts_f, nrm_f,
                cell_mm=float(cfg["forged_peen_cell_mm"]),
                depth_mm=depth_f,
                seed=int(cfg["seed"]),
            )
            disp_n[m_forged] += peen_h * free_w[m_forged] * f_fade[m_forged]
        elif f_style == "weta_anvil_flats":
            peen_h = _weta_anvil_flats_3d(
                pts_f, nrm_f,
                cell_mm=float(cfg["forged_peen_cell_mm"]),
                depth_mm=depth_f,
                seed=int(cfg["seed"]),
            )
            disp_n[m_forged] += peen_h * free_w[m_forged] * f_fade[m_forged]
        elif f_style == "museum_forged_steel":
            peen_h = _museum_forged_steel_3d(
                pts_f, nrm_f,
                cell_mm=float(cfg["forged_peen_cell_mm"]),
                depth_mm=depth_f,
                seed=int(cfg["seed"]),
                tilt_deg=float(cfg.get("forged_planish_tilt_deg", 2.8)),
            )
            disp_n[m_forged] += peen_h * free_w[m_forged] * f_fade[m_forged]
        elif f_style == "sparse_peen_scale":
            peen_h = _sparse_blacksmith_peen_3d(
                pts_f, nrm_f,
                cell_mm=float(cfg["forged_peen_cell_mm"]),
                depth_mm=depth_f,
                seed=int(cfg["seed"]),
                coverage=0.38,
            )
            q_raw = _fbm_trig_3d(pts_f, freq=0.45, seed=int(cfg["seed"]) + 17)
            q_pits = -float(cfg["forged_scale_mm"]) * 1.4 * np.power(np.clip(-q_raw - 0.18, 0.0, 1.0), 1.8)
            disp_n[m_forged] += (peen_h + q_pits) * free_w[m_forged]
        elif f_style == "planished_facets":
            peen_h = _planished_hammer_facets_3d(
                pts_f, nrm_f,
                cell_mm=float(cfg["forged_peen_cell_mm"]),
                depth_mm=depth_f,
                tilt_deg=float(cfg.get("forged_planish_tilt_deg", 4.2)),
                seed=int(cfg["seed"]),
            )
            q_raw = _fbm_trig_3d(pts_f, freq=0.34, seed=int(cfg["seed"]) + 17)
            q_pits = -float(cfg["forged_scale_mm"]) * 1.8 * np.power(np.clip(-q_raw - 0.15, 0.0, 1.0), 1.7)
            drift_h = max(0.05, depth_f * 0.18) * _fbm_trig_3d(pts_f, freq=0.055, seed=int(cfg["seed"]) + 31)
            disp_n[m_forged] += (peen_h + q_pits + drift_h) * free_w[m_forged]
        else:
            bowl, ridge = _hash_3d_voronoi_peen(pts_f, float(cfg["forged_peen_cell_mm"]), int(cfg["seed"]))
            peen_h = depth_f * (bowl - 0.50 + 0.16 * ridge)
            scale_h = float(cfg["forged_scale_mm"]) * _fbm_trig_3d(pts_f, freq=0.18, seed=int(cfg["seed"]) + 17)
            disp_n[m_forged] += (peen_h + scale_h) * free_w[m_forged]

    # Scale factor relative to a 440mm dagger so 720-1020mm polearms/greatswords get Nyquist-clean clay-readable craft!
    prop_zh = max(100.0, float(coords_orig[:, 2].max() - coords_orig[:, 2].min()))
    prop_scale = float(np.clip(prop_zh / 450.0, 0.85, 2.35))

    # 4B. CAST METAL: Scale-aware Lost-Wax Foundry Sand-Cast Skin STRICTLY ON BROAD FACES (`(1-sh_buf)^2` keeps chamfers crisp!)
    m_cast = (zone_id == ZONE_ID["cast_metal"]) & (free_w > 0.02)
    if np.any(m_cast) and float(cfg["cast_grain_mm"]) > 0.0:
        # Expand cast shoulder lock by 1 ring so architectural chamfer edges & bevel arrises NEVER chew or melt!
        sh_buf = shoulder_mask.copy()
        if len(edges_arr) > 0:
            u_sh, v_sh = edges_arr[:, 0], edges_arr[:, 1]
            np.maximum.at(sh_buf, v_sh, shoulder_mask[u_sh] * 0.65)
            np.maximum.at(sh_buf, u_sh, shoulder_mask[v_sh] * 0.65)
        pts_c = coords_orig[m_cast]
        nrm_c = normals_orig[m_cast]
        cg = float(cfg["cast_grain_mm"])
        # Normal-Tilt Law (`prop_scale^0.55` keeps crisp 8-12 deg cast patina & peen facets readable in Matte Clay!)
        c_sc = float(prop_scale ** 0.55)
        peen_c = _blacksmith_concave_peens_3d(
            pts_c, nrm_c, cell_mm=5.2 * c_sc, depth_mm=cg * 0.96, seed=int(cfg["seed"]) + 61, coverage=0.80
        )
        pit_raw = _fbm_trig_3d(pts_c, freq=0.38 / c_sc, seed=int(cfg["seed"]) + 67)
        cast_pits = -cg * 1.10 * np.power(np.clip(-pit_raw - 0.10, 0.0, 1.0), 1.45)
        cast_wave = cg * 0.48 * _fbm_trig_3d(pts_c, freq=0.085 / c_sc, seed=int(cfg["seed"]) + 73)
        # Hard-protect architectural chamfer arrises `(1 - sh_buf)^2` + 2-ring smooth fade near forged/edge seams -> ZERO lumpy diagonal sawtooth!
        c_fade = np.ones(len(cur), dtype=np.float32)
        if len(edges_arr) > 0:
            u_c, v_c = edges_arr[:, 0], edges_arr[:, 1]
            c_anchor = (zone_id == ZONE_ID["forged_metal"]) | (zone_id == ZONE_ID["protect_edge"]) | (prot_edge > 0.45)
            c_fade[c_anchor] = 0.0
            for step_v in (0.30, 0.72):
                nxt_c = c_fade.copy()
                tb = (c_fade[u_c] < step_v - 0.05) & (~c_anchor[v_c])
                ta = (c_fade[v_c] < step_v - 0.05) & (~c_anchor[u_c])
                if np.any(tb):
                    np.minimum.at(nxt_c, v_c[tb], np.float32(step_v))
                if np.any(ta):
                    np.minimum.at(nxt_c, u_c[ta], np.float32(step_v))
                c_fade = nxt_c
        # Hard-protect architectural chamfer arrises `(1 - sh_buf)^2` so bolster/pommel/guard bevels stay RAZOR-CRISP!
        sh_damp = (np.clip(1.0 - sh_buf[m_cast], 0.0, 1.0) ** 2) * c_fade[m_cast]
        disp_n[m_cast] += (peen_c + cast_pits + cast_wave) * free_w[m_cast] * sh_damp

    # 4E. ASYMMETRIC MICRO BATTLE-NICKS & HAND-FORGED RIM DINGS (strictly away from protected crests/pierced arches!)
    n_nicks = int(cfg.get("n_battle_nicks", 0))
    nick_d = float(cfg.get("battle_nick_depth_mm", 0.38))
    if n_nicks > 0 and nick_d > 0.0:
        cand_idx = np.where((shoulder_mask > 0.45) & (prot_edge < 0.05) & (prot_crest < 0.05))[0]
        if len(cand_idx) >= n_nicks:
            rng_nk = np.random.default_rng(int(cfg["seed"]) + 409)
            chosen = []
            perm = rng_nk.permutation(cand_idx)
            min_sep = max(14.0, float(coords_orig[:, 2].max() - coords_orig[:, 2].min()) * 0.06)
            for vi in perm:
                p_vi = coords_orig[vi]
                if all(float(np.linalg.norm(p_vi - coords_orig[cj])) >= min_sep for cj in chosen):
                    chosen.append(int(vi))
                    if len(chosen) >= n_nicks:
                        break
            for cj in chosen:
                p0 = coords_orig[cj]
                rad_n = float(rng_nk.uniform(1.6, 2.8))
                d_v = np.linalg.norm(coords_orig - p0[None, :], axis=1)
                near = (d_v < rad_n) & (prot_edge < 0.10) & (prot_crest < 0.10)
                if np.any(near):
                    u_n = np.clip(1.0 - d_v[near] / rad_n, 0.0, 1.0)
                    disp_n[near] -= float(rng_nk.uniform(0.70, 1.10)) * nick_d * (u_n ** 1.6)

    # 4F. REFINED LONGITUDINAL HAND-GROUND WHETSTONE BEVEL FLOW (Nyquist-safe, strictly >edge_thickness away from 0.000mm apex!)
    bg_mm = float(cfg.get("bevel_grind_grain_mm", 0.0))
    if bg_mm > 0.0:
        raw_thin = thk <= float(cfg["edge_thickness_protect_mm"])
        m_bev = (zone_id == ZONE_ID["protect_edge"]) & (~raw_thin)
        if np.any(m_bev):
            pts_b = coords_orig[m_bev].copy()
            # Authentic hand-forged whetstone bevel craft: gentle broad longitudinal stone hollow + subtle angled grind shimmer
            # (strictly fades to 0.000mm at razor cutting edge apex `thk <= edge_thickness_protect_mm`!)
            # Crisp anisotropic whetstone grind polish flow (stretched 20:1 along blade Z + subtle diagonal stone pass)
            # Strictly fades smoothly to `0.000mm` at razor cutting edge apex (`thk <= edge_thickness_protect_mm`)!
            pts_l = pts_b.copy()
            pts_l[:, 2] *= np.float32(0.05)
            g_long = _fbm_trig_3d(pts_l, freq=0.42 / (prop_scale ** 0.55), seed=int(cfg["seed"]) + 311)
            pts_d = pts_b.copy()
            pts_d[:, 0] = pts_b[:, 0] * np.float32(0.16) + pts_b[:, 2] * np.float32(0.28)
            pts_d[:, 2] = pts_b[:, 2] * np.float32(0.06) - pts_b[:, 0] * np.float32(0.08)
            g_diag = _fbm_trig_3d(pts_d, freq=0.38 / (prop_scale ** 0.55), seed=int(cfg["seed"]) + 337)
            fade = np.clip((thk[m_bev] - float(cfg["edge_thickness_protect_mm"])) / 1.4, 0.0, 1.0)
            disp_n[m_bev] += bg_mm * (1.85 * g_long + 0.75 * g_diag) * fade

    # 4H. SUBTLE HAND-CHASED ORNAMENT ASYMMETRY & PEENED FACETS (strictly on `protect_crest`, NEVER on cutting edge!)
    ch_mm = float(cfg.get("crest_hand_chase_mm", 0.0))
    if ch_mm > 0.0:
        m_cr = (zone_id == ZONE_ID["protect_crest"]) & (prot_edge < 0.05)
        if np.any(m_cr):
            pts_cr = coords_orig[m_cr]
            nrm_cr = normals_orig[m_cr]
            c_sc_cr = float(prop_scale ** 0.55)
            # Subtle flat-planished hand-chased hammer facets & micro-asymmetry breaking sterile CNC perfection without blurring relief!
            chase_f = _planished_hammer_facets_3d(
                pts_cr, nrm_cr, cell_mm=4.2 * c_sc_cr, depth_mm=ch_mm, tilt_deg=2.8, seed=int(cfg["seed"]) + 613
            )
            chase_w = ch_mm * 0.45 * _fbm_trig_3d(pts_cr, freq=0.14 / c_sc_cr, seed=int(cfg["seed"]) + 641)
            disp_n[m_cr] += (chase_f + chase_w) * (1.0 - prot_edge[m_cr])

    # 4G. C2 CONTINUOUS 3D HAND-FORGED ORGANIC EDGE-LINE DRIFT (breaks ruler-straight CAD arrises WITHOUT distorting crests/edges!)
    drift_mm = float(cfg.get("hand_forged_edge_drift_mm", 0.0))
    vec_drift = np.zeros_like(cur)
    if drift_mm > 0.0:
        # Strictly lock BOTH razor edges AND carved ornamental crests (`(1-prot_edge)^2 * (1-prot_crest)^2`)!
        dw_mask = ((1.0 - prot_edge) ** 2) * ((1.0 - prot_crest) ** 2)
        s0 = int(cfg["seed"]) + 503
        dx = _fbm_trig_3d(coords_orig, freq=0.045, seed=s0)
        dy = _fbm_trig_3d(coords_orig, freq=0.045, seed=s0 + 19)
        dz = _fbm_trig_3d(coords_orig, freq=0.045, seed=s0 + 37)
        vec_drift[:, 0] = drift_mm * dx * dw_mask
        vec_drift[:, 1] = drift_mm * dy * dw_mask
        vec_drift[:, 2] = drift_mm * dz * dw_mask * 0.65

    # 4C. WOOD: Chiseled Fine Walnut/Oak Pores (V6) OR Domain-Warped Split-Oak Fibers!
    m_wood = (zone_id == ZONE_ID["wood"]) & (free_w > 0.02)
    if np.any(m_wood) and float(cfg["wood_fiber_depth_mm"]) > 0.0:
        pts_w = coords_orig[m_wood].copy()
        w_style = str(cfg.get("wood_style", "split_oak"))
        if w_style == "chisel_pores":
            # Smooth natural oiled walnut/oak with crisp fine irregular vertical grain pores (ZERO corrugated wavy flutes!)
            warp_x = 1.1 * _fbm_trig_3d(pts_w * np.array([0.07, 0.07, 0.02], dtype=np.float32), freq=1.0, seed=int(cfg["seed"]) + 73)
            warp_y = 1.1 * _fbm_trig_3d(pts_w * np.array([0.07, 0.07, 0.02], dtype=np.float32), freq=1.0, seed=int(cfg["seed"]) + 79)
            pts_w[:, 0] += warp_x
            pts_w[:, 1] += warp_y
            pts_w[:, 2] *= 0.07
            w_p1 = _fbm_trig_3d(pts_w, freq=0.72, seed=int(cfg["seed"]) + 83)
            # Crisp narrow recessed dark oak vessels ONLY (strictly inward, keeping wood silhouette silky-smooth!)
            pores = -np.power(np.clip(-w_p1 - 0.14, 0.0, 1.0), 1.75)
            w_p2 = _fbm_trig_3d(pts_w, freq=1.45, seed=int(cfg["seed"]) + 97)
            fine_p = -0.35 * np.power(np.clip(-w_p2 - 0.20, 0.0, 1.0), 1.8)
            disp_n[m_wood] += float(cfg["wood_fiber_depth_mm"]) * (pores + fine_p) * free_w[m_wood]
        else:
            warp_x = 3.2 * _fbm_trig_3d(pts_w * np.array([0.08, 0.08, 0.025], dtype=np.float32), freq=1.0, seed=int(cfg["seed"]) + 73)
            warp_y = 3.2 * _fbm_trig_3d(pts_w * np.array([0.08, 0.08, 0.025], dtype=np.float32), freq=1.0, seed=int(cfg["seed"]) + 79)
            pts_w[:, 0] += warp_x
            pts_w[:, 1] += warp_y
            pts_w[:, 2] *= 0.10
            w_f1 = _fbm_trig_3d(pts_w, freq=0.58, seed=int(cfg["seed"]) + 83)
            fissures = -np.power(np.clip(-w_f1 - 0.04, 0.0, 1.0), 1.45)
            w_fine = _fbm_trig_3d(pts_w, freq=1.35, seed=int(cfg["seed"]) + 97)
            adze = 0.25 * _fbm_trig_3d(coords_orig[m_wood] * np.array([0.14, 0.14, 0.03], dtype=np.float32), freq=1.0, seed=int(cfg["seed"]) + 103)
            disp_n[m_wood] += float(cfg["wood_fiber_depth_mm"]) * (0.95 * fissures + 0.35 * w_fine + adze) * free_w[m_wood]

    # 4D. LEATHER: Scale-aware Organic Cowhide Tension Folds, Edge Compression Creases & Crisp Pebbled Hide Grain!
    m_lth = (zone_id == ZONE_ID["leather"]) & (free_w > 0.02)
    if np.any(m_lth) and float(cfg["leather_pebble_mm"]) > 0.0:
        pts_l = coords_orig[m_lth]
        lp = float(cfg["leather_pebble_mm"])
        inv_ps = np.float32(1.0 / (prop_scale ** 0.55))
        # Refined tactile cowhide tension creases & fine pebble grain (NEVER bark-like rock burying skived strap edges!)
        fold_pts = pts_l * np.array([0.22 * inv_ps, 0.22 * inv_ps, 0.38 * inv_ps], dtype=np.float32)
        folds = _fbm_trig_3d(fold_pts, freq=1.0, seed=int(cfg["seed"]) + 127)
        creases = -np.power(np.clip(-folds - 0.08, 0.0, 1.0), 1.50)
        peb_bowl, peb_r = _hash_3d_voronoi_peen(pts_l, cell_mm=2.2 * (prop_scale ** 0.55), seed=int(cfg["seed"]) + 139)
        peb_skin = (0.48 - peb_bowl) * 0.36 + 0.12 * peb_r
        disp_n[m_lth] += lp * (0.78 * creases + 0.32 * folds + 0.38 * peb_skin) * free_w[m_lth]

    # STAGE 5: Organic Material Seam Transitions + Physical Chased Inlay V-Channels (readable even in monochrome clay!)
    disp_n -= float(cfg["seam_tuck_mm"]) * seam_tuck * free_w
    disp_n += float(cfg["seam_collar_ease_mm"]) * seam_lip * (1.0 - prot_edge) * (1.0 - 0.5 * prot_crest)
    seam_ch = float(cfg.get("seam_channel_depth_mm", 0.0))
    if seam_ch > 0.0 and len(edges_arr) > 0:
        # Sharp crisp V-groove ONLY on TRUE dissimilar material-family boundaries (wood/leather <-> metal, or cast <-> forged)!
        # NEVER carve seam trenches against `protect_crest` or `protect_edge` (prevents bounding-box gouges across brass arches/blades!)
        u_s, v_s = edges_arr[:, 0], edges_arr[:, 1]
        zu_s, zv_s = zone_id[u_s], zone_id[v_s]
        is_org_u = (zu_s == ZONE_ID["wood"]) | (zu_s == ZONE_ID["leather"])
        is_org_v = (zv_s == ZONE_ID["wood"]) | (zv_s == ZONE_ID["leather"])
        is_met_u = (zu_s == ZONE_ID["cast_metal"]) | (zu_s == ZONE_ID["forged_metal"])
        is_met_v = (zv_s == ZONE_ID["cast_metal"]) | (zv_s == ZONE_ID["forged_metal"])
        is_fc = ((zu_s == ZONE_ID["cast_metal"]) & (zv_s == ZONE_ID["forged_metal"])) | (
            (zv_s == ZONE_ID["cast_metal"]) & (zu_s == ZONE_ID["forged_metal"])
        )
        # Sharp crisp V-groove ONLY on organic <-> metal collars OR true concave geometric cast/forged steps!
        # NEVER carve artificial sawtooth trenches across flat polygon_xz boundaries on blades/ricassos!
        is_fc_crease = is_fc & ((concave_mask[u_s] > 0.22) | (concave_mask[v_s] > 0.22))
        diff_z = (is_org_u & is_met_v) | (is_org_v & is_met_u) | is_fc_crease
        ch_mask = np.zeros(len(cur), dtype=np.float32)
        ch_mask[u_s[diff_z]] = 1.0
        ch_mask[v_s[diff_z]] = 1.0
        disp_n -= seam_ch * ch_mask * (1.0 - prot_edge) * (1.0 - 0.80 * prot_crest)

    # Hard anti-foldover clamp using MEAN connected edge length (doesn't crush valid reliefs over 1 tiny sliver!)
    if len(edges_arr) > 0:
        u_e, v_e = edges_arr[:, 0], edges_arr[:, 1]
        elen_e = np.linalg.norm(coords_orig[v_e] - coords_orig[u_e], axis=1).astype(np.float32)
        v_sum = np.zeros(len(cur), dtype=np.float32)
        v_cnt = np.zeros(len(cur), dtype=np.float32)
        v_min = np.full(len(cur), 10.0, dtype=np.float32)
        np.add.at(v_sum, u_e, elen_e)
        np.add.at(v_sum, v_e, elen_e)
        np.add.at(v_cnt, u_e, 1.0)
        np.add.at(v_cnt, v_e, 1.0)
        np.minimum.at(v_min, u_e, elen_e)
        np.minimum.at(v_min, v_e, elen_e)
        v_mean = v_sum / np.maximum(v_cnt, 1.0)
        safe_cap = np.where(v_min < 0.08, np.clip(0.50 * v_mean, 0.12, 0.65), np.clip(0.62 * v_mean, 0.24, 1.45))
    else:
        safe_cap = np.full(len(cur), 1.10, dtype=np.float32)

    edge_lock = (prot_edge >= 0.99) & (thk <= float(cfg["edge_thickness_protect_mm"]) * 1.15)
    disp_n[edge_lock] = 0.0
    vec_drift[edge_lock] = 0.0
    cur += normals_orig * disp_n[:, None] + vec_drift
    delta_tot = cur - coords_orig
    d_mag = np.linalg.norm(delta_tot, axis=1)
    clamp_hit = d_mag > safe_cap
    if np.any(clamp_hit):
        delta_tot[clamp_hit] *= (safe_cap[clamp_hit] / np.maximum(d_mag[clamp_hit], 1e-8))[:, None]
        cur = coords_orig + delta_tot
    cur[edge_lock] = coords_orig[edge_lock]

    # Write displaced coordinates back to bmesh + consistent outward normals!
    # NOTE: Do NOT call `bmesh.ops.dissolve_degenerate` here — it collapses acute subdivided
    # fan slivers into pinholes/non-manifold edges! Host pymeshlab handles null faces cleanly.
    bm.verts.ensure_lookup_table()
    for i, v in enumerate(bm.verts):
        v.co = (float(cur[i, 0]), float(cur[i, 1]), float(cur[i, 2]))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()

    # Optional visual protection-mask data dump (for host PIL rendering)
    if cfg.get("mask_preview_path"):
        z_viz = zone_id.copy()
        z_viz[prot_crest >= 0.55] = ZONE_ID["protect_crest"]
        z_viz[prot_edge >= 0.55] = ZONE_ID["protect_edge"]
        z_viz[(seam_tuck > 0.55) & (prot_edge < 0.55)] = ZONE_ID["seam_band"]
        np.savez_compressed(
            str(Path(cfg["mask_preview_path"]).with_suffix(".mask.npz")),
            verts=cur,
            zone_id=z_viz,
            prot=prot_total,
            fillet=fillet_w,
        )

    # Export clean binary STL
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    after_tris = len(obj.data.polygons)
    if after_tris > max_tris:
        dec = obj.modifiers.new("CapTris", "DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = max(0.10, float(max_tris * 0.96) / float(after_tris))
        bpy.ops.object.modifier_apply(modifier=dec.name)
        after_tris = len(obj.data.polygons)

    if hasattr(bpy.ops.wm, "stl_export"):
        bpy.ops.wm.stl_export(filepath=stl_out, export_selected_objects=True, ascii_format=False)
    else:
        bpy.ops.export_mesh.stl(filepath=stl_out, use_selection=True, ascii=False)

    # Telemetry proof!
    total_disp = np.linalg.norm(cur - coords_orig, axis=1)
    edge_core_disp = total_disp[edge_lock]
    crest_core_disp = total_disp[prot_crest >= 0.99]
    tel = {
        "stl_in": stl_in,
        "stl_out": stl_out,
        "voxel_remesh_used": False,
        "before_verts": int(before_verts),
        "after_verts": int(len(cur)),
        "before_tris": int(before_tris),
        "after_tris": int(after_tris),
        "pct_protected_edge": round(100.0 * float(np.mean(prot_edge >= 0.5)), 2),
        "pct_protected_crest": round(100.0 * float(np.mean(prot_crest >= 0.5)), 2),
        "pct_forged_wear": round(100.0 * float(np.mean(zone_id == ZONE_ID["forged_metal"])), 2),
        "pct_cast_metal": round(100.0 * float(np.mean(zone_id == ZONE_ID["cast_metal"])), 2),
        "pct_wood": round(100.0 * float(np.mean(zone_id == ZONE_ID["wood"])), 2),
        "pct_leather": round(100.0 * float(np.mean(zone_id == ZONE_ID["leather"])), 2),
        "pct_concave_fillets": round(100.0 * float(np.mean(fillet_w > 0.25)), 2),
        "pct_seam_transitions": round(100.0 * float(np.mean((seam_tuck > 0.25) | (seam_lip > 0.25))), 2),
        "max_disp_edge_core_mm": round(float(edge_core_disp.max()) if len(edge_core_disp) else 0.0, 6),
        "max_disp_crest_core_mm": round(float(crest_core_disp.max()) if len(crest_core_disp) else 0.0, 4),
        "mean_disp_forged_mm": round(float(total_disp[m_forged].mean()) if np.any(m_forged) else 0.0, 4),
        "mean_disp_fillet_mm": round(float(total_disp[fillet_w > 0.35].mean()) if np.any(fillet_w > 0.35) else 0.0, 4),
    }
    if payload.get("telemetry_out"):
        Path(payload["telemetry_out"]).write_text(json.dumps(tel, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if "--" in sys.argv:
        _run_inside_blender(json.loads(sys.argv[sys.argv.index("--") + 1]))
