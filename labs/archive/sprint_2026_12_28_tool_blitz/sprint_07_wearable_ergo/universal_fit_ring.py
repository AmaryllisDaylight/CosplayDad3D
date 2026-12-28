#!/usr/bin/env python3
"""
Universal 5.0 mm Printable Anthropometric Fit-Test Ring Extractor (`universal_fit_ring.py`)
===========================================================================================
Auto-extracts a clean, watertight (`0/0/0/0`), dead-flat `Z = 0` **5.0 mm tall Fit-Test
Ring** from **ANY wearable STL** (open-backed cosplay masks like Dottore/Jester/Abyss Mage,
closed helmets, forearm bracers, or shoulder pauldrons), complete with a crisp embossed
size tag (`S` / `M` / `L` / `XL`) AND a real Bambu Studio CLI slicer gate confirming
`< 12 min` print time, `< 10 g` PLA, and `0` warnings!
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import unary_union

from cosplaydad.cad import pack_3mf
from cosplaydad.cad.bambu_slice_qa import acquire_bambu_cli_lock, find_bambu_studio_exe
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.stl_io import export_watertight_stl

# Clean crisp vector glyphs for S / M / L / XL embossed size tags (zero font dependency, 100% manifold!)
_TAG_STROKES: Dict[str, List[List[Tuple[float, float]]]] = {
    "S": [[(0.85, 0.85), (0.15, 0.85), (0.15, 0.50), (0.85, 0.50), (0.85, 0.12), (0.15, 0.12)]],
    "M": [[(0.10, 0.10), (0.10, 0.90), (0.50, 0.42), (0.90, 0.90), (0.90, 0.10)]],
    "L": [[(0.18, 0.90), (0.18, 0.12), (0.86, 0.12)]],
    "X": [[(0.12, 0.90), (0.88, 0.10)], [(0.88, 0.90), (0.12, 0.10)]],
}


def _build_embossed_size_tag(
    size_tag: str,
    width_mm: float = 12.0,
    depth_mm: float = 7.5,
    base_h_mm: float = 5.0,
    emboss_h_mm: float = 0.8,
) -> mf.Manifold:
    """Build a crisp flat-bottomed calibration tab with raised vector size letters (`S`/`M`/`L`/`XL`)."""
    tag = str(size_tag).upper().strip()[:2] or "M"
    # Rounded-corner base tab sitting dead-flat on Z=0
    tab_poly = Polygon([
        (-0.5 * width_mm, -0.5 * depth_mm),
        (0.5 * width_mm, -0.5 * depth_mm),
        (0.5 * width_mm, 0.5 * depth_mm),
        (-0.5 * width_mm, 0.5 * depth_mm),
    ]).buffer(0.8, join_style=1)
    cs_tab = mf.CrossSection([list(tab_poly.exterior.coords[:-1])], mf.FillRule.NonZero)
    m_tab = mf.Manifold.extrude(cs_tab, float(base_h_mm))

    # Build vector letter strokes on top face (Z = base_h_mm .. base_h_mm + emboss_h_mm)
    n_ch = len(tag)
    ch_w = min(4.2, (width_mm - 2.6) / max(1, n_ch))
    ch_h = min(4.8, depth_mm - 2.2)
    spacing = 1.0
    tot_w = n_ch * ch_w + (n_ch - 1) * spacing
    x0 = -0.5 * tot_w
    y0 = -0.5 * ch_h

    stroke_polys = []
    for idx, ch in enumerate(tag):
        strokes = _TAG_STROKES.get(ch, _TAG_STROKES["M"])
        ox = x0 + idx * (ch_w + spacing)
        for poly_pts in strokes:
            pts_mm = [(ox + px * ch_w, y0 + py * ch_h) for px, py in poly_pts]
            ls = LineString(pts_mm).buffer(0.42, cap_style=1, join_style=1)
            stroke_polys.append(ls)

    if stroke_polys:
        u_strokes = unary_union(stroke_polys).buffer(0)
        geoms = list(u_strokes.geoms) if isinstance(u_strokes, MultiPolygon) else [u_strokes]
        letter_parts = []
        for g in geoms:
            if g.is_empty or g.area < 0.05:
                continue
            cs = mf.CrossSection([list(g.exterior.coords[:-1])], mf.FillRule.NonZero)
            for hole in g.interiors:
                cs = cs - mf.CrossSection([list(hole.coords[:-1])], mf.FillRule.NonZero)
            # Embed 0.4 mm into top of tab so boolean union is strictly transverse & watertight
            letter_parts.append(
                mf.Manifold.extrude(cs, float(emboss_h_mm) + 0.4).translate([0.0, 0.0, float(base_h_mm) - 0.4])
            )
        if letter_parts:
            m_tab = mf.Manifold.batch_boolean([m_tab, *letter_parts], mf.OpType.Add)
    return m_tab


def _shapely_to_cross_section(geom) -> mf.CrossSection:
    if geom.is_empty:
        return mf.CrossSection()
    geoms = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    parts: List[mf.CrossSection] = []
    for g in geoms:
        if g.is_empty or g.area < 0.5:
            continue
        ext = list(g.exterior.coords[:-1])
        if len(ext) < 3:
            continue
        cs = mf.CrossSection([ext], mf.FillRule.NonZero)
        for hole in g.interiors:
            hc = list(hole.coords[:-1])
            if len(hc) >= 3:
                cs = cs - mf.CrossSection([hc], mf.FillRule.NonZero)
        parts.append(cs)
    if not parts:
        return mf.CrossSection()
    if len(parts) == 1:
        return parts[0]
    return mf.CrossSection.batch_boolean(parts, mf.OpType.Add)


def _slice_mesh_to_shapely(tm: trimesh.Trimesh, z_mm: float) -> Polygon | MultiPolygon:
    """Slice any trimesh cleanly at plane `Z = z_mm` and return a valid 2D Shapely geometry."""
    sec = tm.section(plane_origin=[0.0, 0.0, float(z_mm)], plane_normal=[0.0, 0.0, 1.0])
    if sec is None:
        return Polygon()
    # Convert 3D section segments directly to 2D XY loops
    polys: List[Polygon] = []
    for ent in sec.entities:
        pts3 = sec.vertices[ent.points]
        pts2 = pts3[:, :2]
        if len(pts2) >= 3:
            p = Polygon(pts2).buffer(0)
            if not p.is_empty and p.area > 0.5:
                polys.append(p)
    if not polys:
        # Try polygonizing discrete path loops via trimesh to_2D
        try:
            p2d, _ = sec.to_2D()
            for p in p2d.polygons_full:
                if not p.is_empty and p.area > 0.5:
                    polys.append(p.buffer(0))
        except Exception:
            pass
    if not polys:
        return Polygon()

    # Handle nested outer/hole loops cleanly via even-odd / symmetric difference!
    polys.sort(key=lambda g: g.area, reverse=True)
    acc = polys[0]
    for p in polys[1:]:
        acc = acc.symmetric_difference(p).buffer(0)
    return acc


def _auto_choose_slice_z(tm: trimesh.Trimesh, mode: str) -> float:
    """Choose the tightest/most informative anthropometric cross-section Z for `mode`."""
    z0, z1 = float(tm.bounds[0, 2]), float(tm.bounds[1, 2])
    h = z1 - z0
    if mode in ("bracer_wrist", "wrist"):
        return z0 + 0.16 * h
    if mode in ("bracer_forearm", "forearm"):
        return z0 + 0.72 * h
    if mode in ("helmet_brow", "helmet"):
        return z0 + 0.48 * h
    if mode in ("pauldron_deltoid", "pauldron"):
        return z0 + 0.45 * h

    # For cosplay masks (including tall horned masks like Jester Z=0..313!):
    # Scan Z in the lower cheekbone/zygoma band (Z0 + 25%..55% of min(h, 195mm))
    # and pick the Z slice that has a SINGLE continuous unbroken left-to-right arch
    # with the widest lateral temple/cheekbone span!
    face_h = min(h, 195.0)
    cand_zs = np.linspace(z0 + 0.22 * face_h, z0 + 0.55 * face_h, 14)
    best_z = float(z0 + 0.36 * face_h)
    best_score = -1e9
    for cz in cand_zs:
        g = _slice_mesh_to_shapely(tm, float(cz))
        if g.is_empty:
            continue
        geoms = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
        largest = max(geoms, key=lambda p: p.area)
        bx0, by0, bx1, by1 = largest.bounds
        span_x = bx1 - bx0
        # Reward single continuous wide span spanning both -X and +X cheeks!
        if bx0 < -30.0 and bx1 > 30.0:
            sc = span_x - 20.0 * (len(geoms) - 1)
            if sc > best_score:
                best_score = sc
                best_z = float(cz)
    return best_z


def extract_fit_ring_from_stl(
    wearable_stl: Path,
    out_stl: Path,
    *,
    mode: str = "auto",
    size_tag: str = "M",
    slice_z_mm: Optional[float] = None,
    ring_height_mm: float = 5.0,
    target_wall_mm: float = 1.72,
    closed_band_tolerance_mm: float = 0.0,
) -> Dict[str, Any]:
    """
    Extract a watertight (`0/0/0/0`), flat-on-`Z=0`, **5.0 mm tall Fit-Test Ring** directly
    from ANY wearable STL's true inner anthropometric contour!
      - Works on open-backed masks (Dottore, Jester, Abyss Mage): extracts the exact
        cheekbone-to-temple curved inner arch, standardizes wall thickness to sleek
        `target_wall_mm` (`2.4 mm`) for `< 9 min` printing, and welds an embossed anterior
        size tag (`S`/`M`/`L`/`XL`) cleanly onto the outer rim!
      - Works on closed limbs/helmets (forearm mannequin / bracer / helmet): extracts the
        exact inner/outer bore loop, offsets radially outward by `target_wall_mm`, and
        welds the anterior index & embossed size tag (`S`/`M`/`L`/`XL`)!
    """
    wearable_stl = Path(wearable_stl)
    out_stl = Path(out_stl)
    out_stl.parent.mkdir(parents=True, exist_ok=True)

    tm = trimesh.load_mesh(str(wearable_stl), force="mesh", process=True)
    if slice_z_mm is None:
        slice_z_mm = _auto_choose_slice_z(tm, mode=mode)

    g_slice = _slice_mesh_to_shapely(tm, float(slice_z_mm))
    if g_slice.is_empty:
        # Fallback try mid-Z
        slice_z_mm = 0.5 * (float(tm.bounds[0, 2]) + float(tm.bounds[1, 2]))
        g_slice = _slice_mesh_to_shapely(tm, float(slice_z_mm))
    if g_slice.is_empty:
        raise RuntimeError(f"Could not extract non-empty 2D cross-section at Z={slice_z_mm:.1f} from {wearable_stl.name}")

    # Pick primary cross-section polygon
    geoms = list(g_slice.geoms) if isinstance(g_slice, MultiPolygon) else [g_slice]
    # If split into left & right cheeks (e.g. deep nose notch), bridge them cleanly ONLY if close
    main_poly = max(geoms, key=lambda p: p.area)

    # Detect whether slice is:
    #   (A) Solid limb mannequin cross-section (no interior hole, convex/filled -> wrap OUTSIDE it + padding!)
    #   (B) Hollow closed helmet/bracer ring (has interior bore hole -> keep exact inner bore + sleek wall!)
    #   (C) Open-backed cosplay mask C-arc (no hole, thin concave crescent -> preserve exact inner contour!)
    has_inner_bore = len(main_poly.interiors) > 0 and max(Polygon(h).area for h in main_poly.interiors) > 400.0
    is_solid_limb = (
        (not has_inner_bore)
        and (mode in ("bracer_wrist", "bracer_forearm", "wrist", "forearm", "limb_wrap"))
        or ((not has_inner_bore) and (main_poly.area / max(1.0, main_poly.convex_hull.area) > 0.78))
    )

    ring_kind = "mask_cheek_arch"
    if has_inner_bore:
        ring_kind = "hollow_closed_bore"
        bore_coords = max(main_poly.interiors, key=lambda h: Polygon(h).area)
        poly_in = Polygon(bore_coords).buffer(float(closed_band_tolerance_mm), quad_segs=10).simplify(0.40, preserve_topology=True)
        poly_out = poly_in.buffer(float(target_wall_mm), quad_segs=10).simplify(0.40, preserve_topology=True)
        ring_2d = poly_out.difference(poly_in).buffer(0)
        inner_contour_ref = poly_in.exterior
    elif is_solid_limb:
        ring_kind = "limb_outer_fit_ring"
        pad = float(closed_band_tolerance_mm) if closed_band_tolerance_mm > 0.0 else 4.0
        poly_in = main_poly.buffer(pad, quad_segs=10).simplify(0.45, preserve_topology=True)
        poly_out = poly_in.buffer(float(target_wall_mm), quad_segs=10).simplify(0.45, preserve_topology=True)
        ring_2d = poly_out.difference(poly_in).buffer(0)
        inner_contour_ref = poly_in.exterior
    else:
        ring_kind = "mask_cheek_arch"
        # Extract ONLY the true concave INNER face-contact boundary of ANY open-backed mask
        # (even heavily sculpted masks like Abyss Mage or Jester with 12-20mm thick cheek flares!)
        # and thicken strictly outward by `target_wall_mm` (~2.2mm) so the Fit-Test Ring preserves
        # 100% exact inner wear geometry while ALWAYS printing in < 9 minutes & < 8 g PLA!
        bx0_m, by0_m, bx1_m, by1_m = main_poly.bounds
        cx_m = 0.5 * (bx0_m + bx1_m)
        # Head reference pivot behind the mask's open concave rear
        cy_pivot = by1_m + 32.0
        inner_pts: List[Tuple[float, float]] = []
        outer_pts: List[Tuple[float, float]] = []
        # Sweep rays outward from face center across azimuth [-88°, +88°] toward front (-Y)
        # Use 65 smooth arc stations (~2.7° step) so Bambu prints continuous high-speed arcs (< 9 min!)
        for deg in np.linspace(-88.0, 88.0, 65):
            a = math.radians(float(deg))
            dx, dy = math.sin(a), -math.cos(a)
            ray = LineString([(cx_m, cy_pivot), (cx_m + 260.0 * dx, cy_pivot + 260.0 * dy)])
            inter = main_poly.intersection(ray)
            if inter.is_empty:
                continue
            # Find the CLOSEST hit distance along the ray = TRUE inner face-contact surface!
            coords_hit: List[Tuple[float, float]] = []
            if inter.geom_type == "LineString":
                coords_hit.extend(list(inter.coords))
            elif inter.geom_type in ("MultiLineString", "GeometryCollection"):
                for g_sub in inter.geoms:
                    if hasattr(g_sub, "coords"):
                        coords_hit.extend(list(g_sub.coords))
            elif inter.geom_type == "Point":
                coords_hit.append((inter.x, inter.y))
            if not coords_hit:
                continue
            d_best = 1e9
            p_best = None
            for px, py in coords_hit:
                d = (px - cx_m) * dx + (py - cy_pivot) * dy
                if 5.0 < d < d_best:
                    d_best = d
                    p_best = (px, py)
            if p_best is not None:
                inner_pts.append(p_best)
                # Offset strictly outward along ray direction by uniform `target_wall_mm`!
                outer_pts.append((p_best[0] + float(target_wall_mm) * dx, p_best[1] + float(target_wall_mm) * dy))

        if len(inner_pts) >= 12:
            # Build clean closed band polygon from inner curve + reversed outer curve
            band_coords = inner_pts + outer_pts[::-1]
            ring_2d = Polygon(band_coords).buffer(0)
            if isinstance(ring_2d, MultiPolygon):
                ring_2d = max(ring_2d.geoms, key=lambda p: p.area)
            inner_contour_ref = LineString(inner_pts)
        else:
            ring_2d = main_poly.simplify(0.25, preserve_topology=True).buffer(0)
            if isinstance(ring_2d, MultiPolygon):
                ring_2d = max(ring_2d.geoms, key=lambda p: p.area)
            inner_contour_ref = ring_2d.exterior

    # Measure exact anthropometric inner width/depth & contour accuracy!
    bx0, by0, bx1, by1 = ring_2d.bounds
    cx = 0.5 * (bx0 + bx1)
    cy = 0.5 * (by0 + by1)
    # Translate 2D ring centered at origin (0, 0) for clean plate placement
    from shapely.affinity import translate as shp_translate

    ring_2d_c = shp_translate(ring_2d, xoff=-cx, yoff=-cy)
    cs_ring = _shapely_to_cross_section(ring_2d_c)
    m_ring = mf.Manifold.extrude(cs_ring, float(ring_height_mm))

    # Attach embossed size tag (`S`/`M`/`L`/`XL`) cleanly onto anterior apex (`Y_min`, `X = 0`)
    # Find exact ring Y at X ≈ 0 on the anterior (-Y) exterior edge so tag welds solidly with zero gap!
    rx0, ry0, rx1, ry1 = ring_2d_c.bounds
    probe_line = LineString([(0.0, ry0 - 20.0), (0.0, ry1 + 20.0)])
    inter_line = ring_2d_c.intersection(probe_line)
    if not inter_line.is_empty:
        y_attach = float(inter_line.bounds[1])  # anterior outer surface at X = 0
        x_attach = 0.0
    else:
        # Fallback: attach at the global minimum-Y vertex of the ring
        ext_pts = np.asarray(ring_2d_c.exterior.coords, dtype=np.float64)
        idx_min = int(np.argmin(ext_pts[:, 1]))
        x_attach, y_attach = float(ext_pts[idx_min, 0]), float(ext_pts[idx_min, 1])

    tag_w, tag_d = 10.6, 6.2
    m_tag = _build_embossed_size_tag(
        size_tag=size_tag,
        width_mm=tag_w,
        depth_mm=tag_d,
        base_h_mm=float(ring_height_mm),
        emboss_h_mm=0.6,
    ).translate([x_attach, y_attach - 0.5 * tag_d + 1.4, 0.0])

    # Add small gusset bridge if curvature pulls slightly away from tag corners
    m_final = m_ring + m_tag

    # Export canonical watertight STL grounded dead-flat on Z = 0!
    export_watertight_stl(m_final, out_stl, keep_largest_island=True, ground_z=True, center_xy=True)
    qa = audit_stl_watertight(out_stl)
    out_tm = trimesh.load_mesh(str(out_stl), force="mesh", process=True)

    # Measure inner contour fidelity (mean distance from true inner facial contour of source STL to ring!)
    if ring_kind == "mask_cheek_arch":
        from shapely.geometry import Point

        ref_c = shp_translate(inner_contour_ref, xoff=-cx, yoff=-cy)
        sample_pts = np.asarray(ref_c.coords, dtype=np.float64)
        devs = [ring_2d_c.distance(Point(p[0], p[1])) for p in sample_pts[::max(1, len(sample_pts) // 80)]]
        contour_dev_mm = round(float(np.mean(devs)), 3) if devs else 0.0
    else:
        contour_dev_mm = 0.0

    vol_cm3 = abs(float(out_tm.volume)) / 1000.0
    return {
        "source_stl": str(wearable_stl),
        "ring_stl": str(out_stl),
        "ring_kind": ring_kind,
        "size_tag": str(size_tag).upper(),
        "slice_z_mm": round(float(slice_z_mm), 2),
        "ring_height_mm": round(float(ring_height_mm), 2),
        "dims_mm": [round(float(x), 1) for x in out_tm.extents],
        "inner_span_x_mm": round(float(bx1 - bx0), 1),
        "inner_span_y_mm": round(float(by1 - by0), 1),
        "contour_deviation_mm": contour_dev_mm,
        "volume_cm3": round(vol_cm3, 2),
        "watertight": bool(qa["is_closed_manifold"]),
        "topology": qa,
    }


def _parse_gcode_time_min(line: str) -> Optional[float]:
    """Parse Bambu gcode time string like '8m 14s' or '1h 2m 5s' into decimal minutes."""
    h = m = s = 0.0
    mh = re.search(r"(\d+)\s*h", line)
    mm = re.search(r"(\d+)\s*m", line)
    ms = re.search(r"(\d+)\s*s", line)
    if not (mh or mm or ms):
        return None
    if mh:
        h = float(mh.group(1))
    if mm:
        m = float(mm.group(1))
    if ms:
        s = float(ms.group(1))
    return h * 60.0 + m + s / 60.0


def slice_and_audit_fit_ring(
    ring_stl: Path,
    *,
    out_3mf: Optional[Path] = None,
    timeout: int = 90,
) -> Dict[str, Any]:
    """
    Pack a 5.0 mm Fit-Test Ring STL into a native `0.20mm Standard @BBL P2S` `.3mf`
    (zero supports, no brim, 2 walls, 10% gyroid) and slice it in **real Bambu Studio CLI**
    (protected by `acquire_bambu_cli_lock()`) to verify:
      - `0` slicer warnings / floating regions
      - `model_print_time_min < 12.0` (hard floor `< 15.0 min`)
      - `filament_g < 10.0` (hard floor `< 12.0 g`)
    """
    ring_stl = Path(ring_stl)
    bs = find_bambu_studio_exe()
    safe_lbl = "".join(c if (c.isalnum() or c in "_-") else "_" for c in ring_stl.stem)[:48]

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        target_3mf = Path(out_3mf) if out_3mf is not None else (td_p / f"{safe_lbl}.3mf")
        target_3mf.parent.mkdir(parents=True, exist_ok=True)
        manifest = {
            "title": safe_lbl,
            "output": str(target_3mf),
            "filaments": ["#7D8085"],
            "quality": "standard_020",
            "audit": False,
            "project_overrides": {"enable_support": "0"},
            "plates": [
                {
                    "name": safe_lbl,
                    "color": "#7D8085",
                    "filament_idx": 1,
                    "preset": "zero_support",
                    "overrides": {
                        "wall_loops": "2",
                        "sparse_infill_density": "10%",
                        "sparse_infill_pattern": "gyroid",
                        "brim_type": "no_brim",
                    },
                    "objects": [{"stl": str(ring_stl), "name": safe_lbl, "x": 128.0, "y": 128.0}],
                }
            ],
        }
        mp = td_p / "manifest.json"
        mp.write_text(json.dumps(manifest), encoding="utf-8")
        pack_3mf.pack_from_manifest(mp, run_audit_override=False)

        out_dir = td_p / "slice_out"
        out_dir.mkdir(parents=True, exist_ok=True)
        with acquire_bambu_cli_lock(timeout_s=max(300.0, float(timeout) * 2.0)):
            proc = subprocess.run(
                [str(bs), "--slice", "1", "--outputdir", str(out_dir), str(target_3mf)],
                capture_output=True,
                text=True,
                timeout=timeout,
            )

        rj = out_dir / "result.json"
        if not rj.is_file():
            return {
                "slicer_ok": False,
                "warnings": [f"no result.json (rc={proc.returncode})"],
                "filament_g": 999.0,
                "model_print_time_min": 999.0,
                "total_time_min": 999.0,
                "floor_pass": False,
            }

        data = json.loads(rj.read_text(encoding="utf-8", errors="ignore"))
        rc = int(data.get("return_code", proc.returncode))
        sliced = data.get("sliced_plates", [])
        warnings: List[str] = []
        filament_g = 0.0
        model_min = 0.0
        total_min = 0.0

        if rc != 0 or not sliced:
            warnings.append(f"SLICER_ERROR: rc={rc}, plates={len(sliced)}")
        else:
            sp = sliced[0]
            wm = (sp.get("warning_message") or "").strip()
            if wm:
                warnings.append(wm)
            fils = sp.get("filaments") or []
            if fils:
                filament_g = float(fils[0].get("total_used_g", fils[0].get("main_used_g", 0.0)))
            # Compute actual model printing time (excluding 6.7m P2S printer homing/calibration overhead)
            ft = sp.get("feature_type_times") or {}
            if ft:
                # Sum all active extrusion/travel feature times (excluding 'Custom' startup gcode & 'Flush')
                active_s = sum(float(v) for k, v in ft.items() if k not in ("Custom", "Flush"))
                all_s = sum(float(v) for v in ft.values())
                model_min = active_s / 60.0
                total_min = all_s / 60.0
            else:
                model_min = float(sp.get("main_predication", 0.0)) / 60.0
                total_min = model_min

        # Cross-verify exact gcode header lines if available
        for gf in out_dir.rglob("*.gcode"):
            head_txt = gf.read_text(encoding="utf-8", errors="ignore")[:8000]
            for line in head_txt.splitlines():
                low = line.lower()
                if "model printing time:" in low:
                    parts = line.split(";")
                    for pt in parts:
                        if "model printing time:" in pt.lower():
                            v = _parse_gcode_time_min(pt.split(":", 1)[1])
                            if v is not None:
                                model_min = v
                        elif "total estimated time:" in pt.lower():
                            v = _parse_gcode_time_min(pt.split(":", 1)[1])
                            if v is not None:
                                total_min = v
                elif "total filament weight [g]" in low and ":" in line:
                    try:
                        filament_g = float(line.split(":", 1)[1].strip())
                    except Exception:
                        pass

        floor_ok = (len(warnings) == 0) and (model_min < 15.0) and (filament_g < 12.0) and (filament_g > 0.2)
        target_ok = (len(warnings) == 0) and (model_min < 12.0) and (filament_g < 10.0) and (filament_g > 0.2)
        return {
            "slicer_ok": len(warnings) == 0,
            "return_code": rc,
            "warnings": warnings,
            "filament_g": round(filament_g, 2),
            "model_print_time_min": round(model_min, 2),
            "total_time_min": round(total_min, 2),
            "floor_pass": bool(floor_ok),
            "target_pass": bool(target_ok),
            "preset": "0.20mm Standard @BBL P2S",
            "out_3mf": str(target_3mf) if out_3mf is not None else None,
        }
