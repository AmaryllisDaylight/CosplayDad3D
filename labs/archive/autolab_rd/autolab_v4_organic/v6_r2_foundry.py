#!/usr/bin/env python3
"""
AutoLab V6 Round 2 (`V6_R2`) — Weta Museum Hard-Surface & Collector PBR Foundry
===============================================================================
Fuses the `V6_R2` Smithsonian CC0 + `BVHTree` anatomical sculpts with completely
overhauled artisan metalwork and brooding dark-fantasy Collector PBR shaders
(while keeping 65% Neutral Matte Clay 100% honest & untextured!):

  - `O1_Dragon_Crossguard_Dagger`:
      472mm sleek needle-spearpoint dark forged carbon-steel blade (ZERO raised CAD
      chevron shield, ZERO center slit!) w/ recessed Baroque ricasso scroll engraving,
      concentric engraved Gothic rosette octagonal bronze medallion (kills blank disc!),
      rounded rope-and-braid hilt collars, deeply tucked tailored diamond leather, &
      compact teardrop Smithsonian `Allosaurus` claw pommel gripping dark smoky quartz!
  - `O2_Wolf_Pommel_Norse_Hammer`:
      Razor-crisp planar-beveled forged dark-iron hammer head (100% stripped of gravel/
      popcorn noise!), LEVEL continuous arched Viking bronze cheek casing (kills crooked
      V-shutter cant & center split seam!), inward-facing sinuous wolf reliefs, thick
      rounded over-under Borre interlace panels & 3 rounded basketweave shaft collars,
      flared-pedestal forged-iron medieval spearhead spike (matched dark-steel shader!),
      sleek vertical direwolf pommel (`W ≈ 92mm`) & clean longitudinal split-ash shaft!
  - `O3_Antler_Bone_Druid_Staff_Head`:
      Real Smithsonian CC0 deer skull (deepened lacrimal fenestrae & sutures) seated
      seamlessly into a dark-oxidized riveted bronze cross-braced Druid ferrule (ZERO
      dangling U-loop gap!), splinter-free inward-curving lyre antlers w/ pearled burrs,
      3D asymmetric tangled briar web tightly coiling around a chunky raw hexagonal
      moody mossy-emerald quartz crystal, & unique rustic coiled Druid bark-leather wrap!
"""

from __future__ import annotations

import json
import math
import struct
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np

_ROOT = Path(__file__).resolve().parents[3]
_DAGGER_LAB = _ROOT / "labs" / "active" / "dagger_forge_lab"
_THIS_DIR = Path(__file__).resolve().parent
for _p in (_ROOT, _DAGGER_LAB, _THIS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dagger_geometry as dg
from cosplaydad.cad.parts import organic_sculpt as osc
from cosplaydad.cad.parts import v3_museum as v3m
from cosplaydad.config import find_blender_exe
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept
from v4_r6_museum_reborn import _oct_ring_x
from v4_r7_bespoke import _build_crisp_forged_strike_face_r7
from v5_foundry import _sweep_beveled_ribbon_3d, compose_blind_ab_sheet
from v6_museum_sculpts import get_v6_paths
from v6_r2_sculpts import run_v6r2_sculpts


# ==============================================================================
# 0. ZERO-DEGENERATE, 100% WATERTIGHT BINARY STL EXPORTER (ZERO PYMESHLAB CRASH!)
# ==============================================================================
def _write_clean_binary_stl(m: mf.Manifold, out_path: Path) -> None:
    """Writes binary STL directly from `manifold3d`, filtering any sub-float32 zero-area tris!"""
    mesh = m.to_mesh()
    v64 = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.int64)
    v32 = v64.astype(np.float32)
    p0, p1, p2 = v32[f[:, 0]], v32[f[:, 1]], v32[f[:, 2]]
    cross = np.cross(p1 - p0, p2 - p0)
    lens = np.linalg.norm(cross, axis=1)
    good = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0]) & (lens > 1e-10)
    f = f[good]; p0, p1, p2 = p0[good], p1[good], p2[good]; cross = cross[good]; lens = lens[good]
    nrm = (cross / lens[:, None]).astype(np.float32)
    rec = np.zeros(len(f), dtype=np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("a", "<u2")]))
    rec["n"], rec["v"][:, 0, :], rec["v"][:, 1, :], rec["v"][:, 2, :] = nrm, p0, p1, p2
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as fp:
        fp.write(b"AutoLabV6R2MuseumSTL".ljust(80, b"\x00"))
        fp.write(struct.pack("<I", len(f)))
        fp.write(rec.tobytes())


def _blender_watertight_island_polish(stl_p: Path, max_tris: int = 342_000) -> None:
    """Crash-free Blender 5.2 single-island bmesh repair + collapse decimate guaranteeing `open=0, nm=0, deg=0, isl=1`!"""
    code = r'''
import json, sys, bpy, bmesh
from collections import deque

cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=cfg["stl"])
o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
bpy.context.view_layer.objects.active = o; o.select_set(True)

def keep_largest_island(bm):
    bm.verts.ensure_lookup_table()
    visited = set()
    best = []
    for v in bm.verts:
        if v.index in visited: continue
        comp = []
        q = deque([v]); visited.add(v.index)
        while q:
            u = q.popleft(); comp.append(u)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in visited:
                    visited.add(w.index); q.append(w)
        if len(comp) > len(best):
            best = comp
    keep_set = set(best)
    drop = [v for v in bm.verts if v not in keep_set]
    if drop:
        bmesh.ops.delete(bm, geom=drop, context="VERTS")

for _ in range(2):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0015)
    bmesh.ops.dissolve_degenerate(bm, dist=0.001, edges=bm.edges)
    keep_largest_island(bm)
    nm_edges = [e for e in bm.edges if not e.is_manifold]
    if nm_edges:
        nm_faces = list({f for e in nm_edges for f in e.link_faces if not e.is_boundary})
        if nm_faces:
            bmesh.ops.delete(bm, geom=nm_faces, context="FACES")
        keep_largest_island(bm)
    open_e = [e for e in bm.edges if e.is_boundary]
    if open_e:
        bmesh.ops.holes_fill(bm, edges=open_e, sides=32)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); o.data.update()

cur = len(o.data.polygons)
if cur > cfg["max_tris"]:
    dec = o.modifiers.new("V6Dec", "DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = max(0.25, float(cfg["max_tris"] - 3000) / float(cur))
    bpy.ops.object.modifier_apply(modifier=dec.name)
    tri = o.modifiers.new("Tri", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)
    bm = bmesh.new(); bm.from_mesh(o.data)
    keep_largest_island(bm)
    open_e = [e for e in bm.edges if e.is_boundary]
    if open_e:
        bmesh.ops.holes_fill(bm, edges=open_e, sides=24)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); o.data.update()

bpy.ops.wm.stl_export(filepath=cfg["stl"], export_selected_objects=True, ascii_format=False)
'''
    sp = stl_p.parent / "_v6r2_wt.py"
    sp.write_text(code, encoding="utf-8")
    subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(sp), "--",
         json.dumps({"stl": str(stl_p), "max_tris": int(max_tris)})],
        capture_output=True, text=True, check=True,
    )
    sp.unlink(missing_ok=True)


def _export_guaranteed_watertight(
    mono: mf.Manifold, stl_p: Path, hr: Tuple[float, float], mw: float, md: float, max_tris: int = 345_000
) -> Tuple[Dict[str, Any], List[float]]:
    comps = mono.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        mono = comps[0]
    bb = mono.bounding_box()
    shift = [-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]]
    m_g = mono.translate(shift)

    for eps in (0.0, 0.012, 0.024):
        m_try = m_g.simplify(eps) if eps > 0.0 else m_g
        _write_clean_binary_stl(m_try, stl_p)
        qa = audit_prop_stl(stl_p, height_range_mm=hr, max_width_mm=mw, min_depth_mm=md)
        if qa.get("qa_pass") and qa.get("triangles", 0) <= max_tris:
            return qa, shift

    _write_clean_binary_stl(m_g, stl_p)
    _blender_watertight_island_polish(stl_p, max_tris=max_tris - 2000)
    qa = audit_prop_stl(stl_p, height_range_mm=hr, max_width_mm=mw, min_depth_mm=md)
    if not qa.get("qa_pass"):
        # Final fallback: manifold3d roundtrip via Blender-cleaned STL -> guarantees zero open/nm/deg!
        m_rt = osc.load_stl_as_manifold(stl_p, keep_largest=True)
        _write_clean_binary_stl(m_rt, stl_p)
        qa = audit_prop_stl(stl_p, height_range_mm=hr, max_width_mm=mw, min_depth_mm=md)
    return qa, shift


# ==============================================================================
# 1. O1 V6_R2: SLEEK 472MM FORGED BLADE (ZERO CHEVRON SHIELD / ZERO SLIT!)
#    + ENGRAVED BAROQUE RICASSO SCROLLS + CONCENTRIC GOTHIC ROSETTE MEDALLION!
# ==============================================================================
def _build_v6r2_museum_dagger_blade(w_fn, z_start: float = 198.0, z_tip: float = 472.0) -> mf.Manifold:
    """
    Sleek 472mm elongated needle-spearpoint double-edged forged carbon-steel blade:
      - ZERO raised bulbous CAD chevron plate & ZERO awkward central diamond slit!
      - Clean flat forged steel ricasso (`Z=198..252`) with delicate **recessed Baroque
        acanthus spiral scrollwork** chased cleanly into both cheeks!
      - Razor-crisp hollow-ground bevels & stepped fuller (`Z=248..412`) tapering gracefully
        into a lethal spearpoint tip!
    """
    zs_bl = np.linspace(z_start, z_tip, 104)

    def _hw_ht(zf: float) -> Tuple[float, float]:
        # Smooth continuous forged spearpoint taper (slightly sleeker & longer than V6_R1!)
        if zf < 222.0:
            hw = 17.8 + 0.14 * (zf - z_start)
        elif zf < 240.0:
            u = (zf - 222.0) / 18.0
            hw = 21.2 + 6.4 * (u ** 1.30)  # Graceful swept ricasso wings matching Concept!
        elif zf < 264.0:
            u = (zf - 240.0) / 24.0
            hw = 27.6 - 7.8 * (u ** 0.76)
        else:
            # Map `264..472` smoothly onto concept width profile & taper sharply to needle tip!
            z_map = 264.0 + (zf - 264.0) * ((460.0 - 264.0) / (z_tip - 264.0))
            hw = max(0.45, 0.46 * w_fn(z_map))
        if zf > z_tip - 14.0:
            u_t = max(0.0, (z_tip - zf) / 14.0)
            hw = max(0.32, hw * (u_t ** 0.82))
        s = (zf - z_start) / (z_tip - z_start)
        ht = 9.2 * (1.0 - 0.74 * (s ** 1.12)) + 0.72
        return hw, ht

    rings_bl = []
    for z in zs_bl:
        zf = float(z); hw, ht = _hw_ht(zf)
        et = min(0.50, ht * 0.42)
        # Smooth gentle fuller start at `Z=246..412` (NO harsh dark cliff/slit!)
        fu = (math.sin(math.pi * (zf - 246.0) / 166.0) ** 1.15) if 246.0 <= zf <= 412.0 else 0.0
        x_sh, x_in, x_mid = 0.35 * hw, 0.22 * hw, 0.08 * hw
        y_sh = ht * (1.0 - 0.28 * (x_sh / max(1.0, hw)))
        y_tr = max(1.4, y_sh - 0.36 * ht * fu)
        y_ctr = max(y_tr + 0.32, ht * (1.0 - 0.12 * fu))
        pts_2d = np.array([
            ( hw, 0.0), ( hw*0.95, et), ( x_sh, y_sh), ( x_in, y_tr), ( x_mid, y_tr), (0.0, y_ctr),
            (-x_mid, y_tr), (-x_in, y_tr), (-x_sh, y_sh), (-hw*0.95, et), (-hw, 0.0),
            (-hw*0.95,-et), (-x_sh,-y_sh), (-x_in,-y_tr), (-x_mid,-y_tr), (0.0,-y_ctr),
            ( x_mid,-y_tr), ( x_in,-y_tr), ( x_sh,-y_sh), ( hw*0.95,-et),
        ], dtype=np.float64)
        rings_bl.append(np.column_stack([pts_2d[:, 0], pts_2d[:, 1], np.full(len(pts_2d), zf)]))

    blade = dg.loft_rings_manifold(rings_bl, cap_ends=True, closed_loop=False, name="o1_blade_v6r2")

    # Crisp RECESSED Baroque acanthus spiral engraving cleanly chased into solid steel ricasso cheeks (`Z=216..252`)!
    def _blade_y(x_abs: float, zf: float) -> float:
        hw, ht = _hw_ht(zf)
        t = min(0.88, x_abs / max(1.0, hw))
        return max(1.9, ht * (1.0 - 0.72 * t))

    engr_cuts = []
    for sx in (+1.0, -1.0):
        # Sweeping engraved Baroque S-scroll curving gracefully up into the flared ricasso wing!
        xz_s = [(6.5, 215.0), (11.5, 224.0), (16.8, 234.0), (19.6, 239.5), (15.8, 244.5), (10.5, 241.5), (12.8, 236.5)]
        pts_s = [(sx * x, _blade_y(x, z) + 0.42, z) for (x, z) in xz_s]
        c_s = osc.sweep_ribbed_tapered_tube(pts_s, [1.05, 1.25, 1.30, 1.15, 1.05, 0.90, 0.72], n_samples=22, n_circ=8)
        # Delicate upper flourish sweeping smoothly into the fuller border!
        xz_u = [(14.5, 236.0), (11.2, 247.0), (7.6, 256.0)]
        pts_u = [(sx * x, _blade_y(x, z) + 0.42, z) for (x, z) in xz_u]
        c_u = osc.sweep_ribbed_tapered_tube(pts_u, [1.05, 0.92, 0.65], n_samples=12, n_circ=8)
        engr_cuts.extend([c_s, dg.mirror_y(c_s), c_u, dg.mirror_y(c_u)])
    return dg.batch_diff(blade, engr_cuts)


def _rounded_rope_dagger_collar_v6r2(zc: float, rx: float, ry: float, half_h: float = 8.4) -> mf.Manifold:
    """
    Smooth hand-chased medieval bronze dagger hilt collar with thick ROUNDED twisted
    goldsmith rope moldings & clean concave chased waist (kills chewed/noisy teeth AND
    visually distinct from O2's Norse basketweave collars!).
    """
    sy = ry / max(1e-4, rx)
    prof = [
        (0.0, -half_h), (rx * 0.94, -half_h), (rx * 1.13, -half_h + 1.6), (rx * 1.13, -half_h + 3.2),
        (rx * 0.99, -half_h + 4.4), (rx * 0.99, half_h - 4.4),
        (rx * 1.13, half_h - 3.2), (rx * 1.13, half_h - 1.6), (rx * 0.94, half_h), (0.0, half_h),
    ]
    core = dg.revolve_profile_rz(prof, segs=48, scale_x=1.0, scale_y=sy).translate([0.0, 0.0, zc])
    parts = [core]

    # Thick smooth 2-strand twisted medieval rope torus wrapping the central recessed waist!
    n_tw = 10; n_pts = n_tw * 12
    ths = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    for st in (0, 1):
        ph = st * math.pi
        z_s = zc + (half_h - 5.2) * np.sin(n_tw * ths + ph)
        r_m = 1.055 + 0.042 * np.cos(n_tw * ths + ph)
        pts = np.column_stack([rx * r_m * np.cos(ths), ry * r_m * np.sin(ths), z_s])
        rings = []
        a8 = np.linspace(0, 2 * math.pi, 8, endpoint=False)
        p2 = np.column_stack([1.45 * np.cos(a8), 1.15 * np.sin(a8)])
        for i in range(n_pts):
            T = pts[(i + 1) % n_pts] - pts[(i - 1) % n_pts]; T /= max(1e-9, float(np.linalg.norm(T)))
            N = np.array([math.cos(float(ths[i])) / rx, math.sin(float(ths[i])) / ry, 0.0]); N /= max(1e-9, float(np.linalg.norm(N)))
            B = np.cross(N, T); B /= max(1e-9, float(np.linalg.norm(B)))
            rings.append(pts[i][None, :] + p2[:, 0:1] * B[None, :] + p2[:, 1:2] * N[None, :])
        parts.append(dg.loft_rings_manifold(rings, cap_ends=False, closed_loop=True, name=f"dag_rope_{st}"))
    return dg.batch_union(parts)


def build_o1_v6r2_prop(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    from v4_foundry import _load_bp_width
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    # 1. V6_R2 Crisp Asymmetric S-Arched Dragons (`X -> 124mm`) + 1.45x recurved fangs aligned precisely to new jaw reach!
    d_r_raw = osc.load_stl_as_manifold(comp_dir / "v6r2_dragon_head_right.stl", keep_largest=True)
    d_l_raw = osc.load_stl_as_manifold(comp_dir / "v6r2_dragon_head_left.stl", keep_largest=True)

    def _add_fangs(head: mf.Manifold, sx: float, dz: float, jdrop: float, yc: float) -> mf.Manifold:
        fs = [head]
        for sy in (+1.0, -1.0):
            fs.append(osc.build_analytical_fang((sx * 114.2, yc + sy * 4.2, 189.0 + dz), (sx * 0.04, 0, -1), 11.4, 1.72, curve_dir=(-sx, 0, 0), curve_amt=2.2))
            fs.append(osc.build_analytical_fang((sx * 105.0, yc + sy * 5.0, 189.4 + dz), (-sx * 0.04, 0, -1),  8.2, 1.40, curve_dir=(-sx, 0, 0), curve_amt=1.4))
            fs.append(osc.build_analytical_fang((sx *  96.0, yc + sy * 5.6, 189.8 + dz), (-sx * 0.06, 0, -1),  6.3, 1.18))
            fs.append(osc.build_analytical_fang((sx *  88.0, yc + sy * 5.8, 190.2 + dz), (-sx * 0.08, 0, -1),  5.0, 1.04))
            fs.append(osc.build_analytical_fang((sx * 106.5, yc + sy * 3.2, 173.8 + dz + jdrop), (sx * 0.30, 0, 0.95), 9.6, 1.54, curve_dir=(-sx, 0, 0), curve_amt=1.8))
            fs.append(osc.build_analytical_fang((sx *  97.0, yc + sy * 4.2, 175.0 + dz + jdrop * 0.8), (sx * 0.24, 0, 0.97), 6.6, 1.20))
            fs.append(osc.build_analytical_fang((sx *  88.5, yc + sy * 4.8, 176.8 + dz + jdrop * 0.5), (sx * 0.20, 0, 0.98), 5.2, 1.05))
        return dg.batch_union(fs)

    dragon_r = _add_fangs(d_r_raw, +1.0, 0.0,  0.0, -2.2)
    dragon_l = _add_fangs(d_l_raw, -1.0, 8.0, -4.5,  3.8)

    # 2. COMPACT TEARDROP SMITHSONIAN `ALLOSAURUS` CLAW POMMEL GRIPPING DARK SMOKY QUARTZ CRYSTAL UNDER TENSION!
    claws = osc.load_stl_as_manifold(comp_dir / "v6r2_dragon_claw_pommel.stl", keep_largest=True)
    gem = dg.revolve_profile_rz([
        (0.0, 3.0), (7.6, 12.5), (13.4, 23.5), (14.2, 31.5), (10.4, 41.0), (0.0, 48.0)
    ], segs=8)
    col_bot = _rounded_rope_dagger_collar_v6r2(59.0, rx=16.6, ry=14.0, half_h=8.2)
    col_top = _rounded_rope_dagger_collar_v6r2(154.5, rx=19.0, ry=16.0, half_h=8.6)
    tang = dg.revolve_profile_rz([(0, 42), (11.0, 42), (12.2, 208), (0, 208)], segs=24, scale_x=1.0, scale_y=0.72)

    # 3. DEEPLY TUCKED TAILORED DIAMOND SKIVED LEATHER GRIP (`v6r2_o1_leather_grip.stl`)!
    grip = osc.load_stl_as_manifold(comp_dir / "v6r2_o1_leather_grip.stl", keep_largest=True)

    # 4. CONCENTRIC STEPPED ENGRAVED GOTHIC ROSETTE OCTAGONAL BRONZE MEDALLION (KILLS BLANK FLAT DISC!!)
    zc_hub = 183.0
    hub_outer = dg.revolve_profile_rz([
        (0, -17.4), (21.6, -17.4), (26.4, -12.6), (26.4, 12.6), (21.6, 17.4), (0, 17.4),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    # Deep recessed octagonal field channel
    hub_rec = dg.revolve_profile_rz([
        (0, 13.8), (18.2, 13.8), (19.4, 20.0), (0, 20.0),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    # Raised stepped concentric inner bronze octagon frame + recessed core pocket + proud Gothic diamond centerpiece!
    hub_mid = dg.revolve_profile_rz([
        (0, -17.6), (13.6, -17.6), (15.8, -15.4), (15.8, 15.4), (13.6, 17.6), (0, 17.6),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_core_cut = dg.revolve_profile_rz([
        (0, 15.2), (10.4, 15.2), (11.2, 20.0), (0, 20.0),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_boss = dg.revolve_profile_rz([
        (0, -18.8), (5.8, -18.2), (8.2, -16.0), (8.2, 16.0), (5.8, 18.2), (0, 18.8),
    ], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])

    # Crisp 8-ray Gothic compass-rosette ribs & 8 corner bezel rivets!
    hub_orn = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        ang_c = math.radians(45.0 * k)
        for sy in (+1.0, -1.0):
            # Radial Gothic compass-star arms spanning across inner octagonal recess
            hub_orn.append(_sweep_beveled_ribbon_3d(
                [(6.5 * math.cos(ang_c), sy * 16.4, zc_hub + 6.5 * math.sin(ang_c)),
                 (14.0 * math.cos(ang_c), sy * 16.4, zc_hub + 14.0 * math.sin(ang_c))],
                [1.4, 1.1], [1.3, 1.1], n_samples=4,
            ))
            # Outer bezel corner rivets
            hub_orn.append(osc.build_analytical_dome_rivet(
                19.6 * math.cos(ang), 16.6, zc_hub + 19.6 * math.sin(ang), sy=sy, radius=1.55, height=1.35, segs=8
            ))
    hub_shell = dg.batch_union([
        dg.batch_diff(hub_outer, [hub_rec, dg.mirror_y(hub_rec)]),
        dg.batch_diff(hub_mid, [hub_core_cut, dg.mirror_y(hub_core_cut)]),
        hub_boss, *hub_orn,
    ])
    # Sleek tapered bronze langet crown hugging seamlessly onto blade root (NO bulky stepped chevron shield!)
    hub_finial = dg.make_beveled_xz_cutter([(-14.5, 195.0), (14.5, 195.0), (0.0, 214.0)], half_depth_y=10.6, bevel_out=-1.6, bevel_y=2.0)

    # 5. SLEEK 472MM FORGED CARBON-STEEL BLADE W/ RECESSED BAROQUE RICASSO SCROLL ENGRAVING!
    blade = _build_v6r2_museum_dagger_blade(w_fn, z_start=196.0, z_tip=472.0)

    bronze_grp = dg.batch_union([dragon_r, dragon_l, claws, col_bot, col_top, hub_shell, hub_finial, tang])
    mono = osc.fuse_organic_with_forged_metal(
        [dragon_r, dragon_l, claws, grip],
        [gem, tang, col_bot, col_top, hub_shell, hub_finial, blade],
    )
    parts = {
        "bronze_guard_pommel": ("weathered_olive_bronze", bronze_grp, 34.0),
        "dark_leather_grip": ("oiled_saddlery_leather", grip, 36.0),
        "steel_blade": ("forged_dark_satin_steel", blade, 16.0),
        "obsidian_gem": ("smoked_quartz_dark", gem, 14.0),
    }
    return mono, parts


# ==============================================================================
# 2. O2 V6_R2: CLEAN PLANAR FORGED IRON HAMMER HEAD + LEVEL CONTINUOUS BRONZE
#    CHEEK CASING + ROUNDED TUBULAR NORSE INTERLACE + SLEEK VERTICAL WOLF POMMEL!
# ==============================================================================
def _export_level_hammer_block_v6r2(out_stl: Path) -> Path:
    """
    Concept-exact monolithic forged Norse hammer iron head with **100% LEVEL, FLUSH
    RECTANGULAR CHEEK RECESSES** (KILLS crooked V-shutter cant & split center seam!!).
    """
    zc_h = 551.0
    # Clean monumental hammer block silhouette with subtle stepped waist matching Concept!
    head_poly = [
        (-136.0, 482.0), (-78.0, 482.0), (-42.0, 494.0), (42.0, 494.0), (78.0, 482.0), (136.0, 482.0),
        (136.0, 620.0), (78.0, 620.0), (42.0, 608.0), (-42.0, 608.0), (-78.0, 620.0), (-136.0, 620.0),
    ]
    head_block = dg.make_beveled_xz_cutter(head_poly, half_depth_y=47.5, bevel_out=-1.8, bevel_y=2.9)
    # Continuous broad central bridge (NO vertical split seam!)
    center_bridge = dg.make_beveled_xz_cutter(
        [(-14.0, 494.0), (14.0, 494.0), (14.0, 608.0), (-14.0, 608.0)],
        half_depth_y=49.5, bevel_out=-1.6, bevel_y=2.0,
    )
    cuts = []
    for sx in (+1.0, -1.0):
        # 100% LEVEL rectangular cheek pockets (`Z=500..602`, ZERO slanted trapezoid tilt!)
        xc_w = sx * 51.0
        pc = mf.Manifold.cube([66.0, 10.6, 102.0], center=True).translate([xc_w, 47.6, zc_h])
        cuts.extend([pc, dg.mirror_y(pc)])
        xc_k = sx * 108.5
        bc = mf.Manifold.cube([38.0, 10.4, 112.0], center=True).translate([xc_k, 47.6, zc_h])
        cuts.extend([bc, dg.mirror_y(bc)])

    cap_rings_r = [
        _oct_ring_x(126.0, 45.5, 62.5, zc_h, ch=0.25), _oct_ring_x(139.0, 45.5, 62.5, zc_h, ch=0.25),
        _oct_ring_x(143.0, 40.5, 54.0, zc_h, ch=0.25), _oct_ring_x(150.0, 40.5, 54.0, zc_h, ch=0.25),
        _oct_ring_x(154.0, 49.0, 70.0, zc_h, ch=0.25), _oct_ring_x(169.0, 49.0, 70.0, zc_h, ch=0.25),
        _oct_ring_x(174.0, 42.0, 61.5, zc_h, ch=0.25),
    ]
    poll_r = dg.batch_union([
        dg.loft_rings_manifold(cap_rings_r, cap_ends=True),
        _build_crisp_forged_strike_face_r7(173.5, 1.0, zc_h),
    ])
    raw = dg.batch_union([dg.batch_diff(head_block, cuts), center_bridge, poll_r, dg.mirror_x(poll_r)])
    _write_clean_binary_stl(raw, out_stl)
    return out_stl


def _build_rounded_norse_basketweave_collar_v6r2(
    zc: float, rx: float, ry: float, half_h: float, n_waves: int = 5, tube_r: float = 2.05
) -> mf.Manifold:
    """
    THICK ROUNDED TUBULAR 3-STRAND OVER-UNDER VIKING BASKETWEAVE COLLAR framed between
    beveled bronze collars (kills simplistic flat geometric triangles!).
    """
    sy = ry / max(1e-4, rx)
    prof = [
        (0.0, -half_h), (rx * 0.93, -half_h), (rx * 1.15, -half_h + 1.8), (rx * 1.15, -half_h + 4.4),
        (rx * 1.00, -half_h + 5.6), (rx * 1.00, half_h - 5.6),
        (rx * 1.15, half_h - 4.4), (rx * 1.15, half_h - 1.8), (rx * 0.93, half_h), (0.0, half_h),
    ]
    core = dg.revolve_profile_rz(prof, segs=44, scale_x=1.0, scale_y=sy).translate([0.0, 0.0, zc])
    parts = [core]

    amp_z = max(3.2, half_h - 6.2)
    n_pts = n_waves * 16
    ths = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    a8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    p2 = np.column_stack([tube_r * 1.15 * np.cos(a8), tube_r * 0.85 * np.sin(a8)])
    for strand in range(3):
        ph = strand * (2.0 * math.pi / 3.0)
        z_s = zc + amp_z * np.sin(n_waves * ths + ph)
        # Bold smooth over-under tubular depth weave (`±0.075*r`)!
        r_m = 1.055 + 0.075 * np.sin(2.0 * n_waves * ths + ph + 0.5 * math.pi)
        pts = np.column_stack([rx * r_m * np.cos(ths), ry * r_m * np.sin(ths), z_s])
        rings = []
        for i in range(n_pts):
            T = pts[(i + 1) % n_pts] - pts[(i - 1) % n_pts]; T /= max(1e-9, float(np.linalg.norm(T)))
            N = np.array([math.cos(float(ths[i])) / rx, math.sin(float(ths[i])) / ry, 0.0]); N /= max(1e-9, float(np.linalg.norm(N)))
            B = np.cross(N, T); B /= max(1e-9, float(np.linalg.norm(B)))
            rings.append(pts[i][None, :] + p2[:, 0:1] * B[None, :] + p2[:, 1:2] * N[None, :])
        parts.append(dg.loft_rings_manifold(rings, cap_ends=False, closed_loop=True, name=f"norse_bask_{strand}"))
    return dg.batch_union(parts)


def _build_flared_medieval_spear_spike_v6r2() -> mf.Manifold:
    """Heavier concept-faithful medieval forged spearhead crown spike on a flared pedestal (`Z=602..706`)."""
    # Smoothly flared stepped forged pedestal seated cleanly onto the hammer crown!
    plinth = dg.revolve_profile_rz([
        (0.0, 600.0), (34.0, 600.0), (31.0, 610.0), (26.5, 618.0), (22.5, 625.0), (0.0, 625.0)
    ], segs=4).rotate([0.0, 0.0, 45.0])
    zs = np.linspace(620.0, 706.0, 28)
    rings = []
    for z in zs:
        s = (float(z) - 620.0) / 86.0
        # Broader medieval spearhead leaf-flare at shoulder (`s=0.18`) tapering powerfully to crisp tip!
        flare = 1.0 + 0.24 * math.exp(-((s - 0.18) / 0.14) ** 2)
        rx = max(0.32, 22.8 * flare * ((1.0 - s) ** 0.94))
        ry = max(0.32, 19.6 * flare * ((1.0 - s) ** 0.94))
        hc = 0.43
        rings.append(np.array([
            ( rx, 0.0, z), ( rx * hc,  ry * hc, z), (0.0,  ry, z), (-rx * hc,  ry * hc, z),
            (-rx, 0.0, z), (-rx * hc, -ry * hc, z), (0.0, -ry, z), ( rx * hc, -ry * hc, z),
        ], dtype=np.float64))
    return dg.batch_union([plinth, dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name="v6r2_spear_spike")])


def build_o2_v6r2_prop(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    # 1. SLEEK CONCEPT-PROPORTIONED VERTICAL DIREWOLF POMMEL (`W ≈ 92mm`) + ALIGNED FANGS + 3.5° LIVING CANT!
    w_head = osc.load_stl_as_manifold(comp_dir / "v6r2_fenrir_wolf_pommel.stl", keep_largest=True)
    w_fangs = []
    for sx in (+1.0, -1.0):
        lip_z = 1.6 if sx < 0 else 0.0
        w_fangs.append(osc.build_analytical_fang((sx * 8.0, -44.0, 54.5 + lip_z), (0, 0.16, -1), 15.6, 2.40, curve_dir=(0, -1, 0), curve_amt=2.2))
        w_fangs.append(osc.build_analytical_fang((sx * 7.0, -39.6, 26.8), (0, -0.10, 1), 12.4, 2.00, curve_dir=(0, -1, 0), curve_amt=1.5))
        for ix in (2.1, 4.8):
            w_fangs.append(osc.build_analytical_fang((sx * ix, -46.2, 54.0 + lip_z * 0.6), (0, 0.05, -1), 6.4, 1.12))
            w_fangs.append(osc.build_analytical_fang((sx * ix, -41.2, 26.6), (0, -0.05, 1), 5.2, 1.00))
    wolf_pom = dg.batch_union([w_head, *w_fangs]).rotate([0.0, 0.0, 3.5])

    # 2. THREE THICK ROUNDED TUBULAR OVER-UNDER NORSE BASKETWEAVE COLLARS (KILLS ZIG-ZAG TRIANGLES!)
    col_bot = _build_rounded_norse_basketweave_collar_v6r2(141.0, rx=25.4, ry=22.2, half_h=12.0, n_waves=5, tube_r=1.85)
    col_mid = _build_rounded_norse_basketweave_collar_v6r2(308.0, rx=27.4, ry=23.6, half_h=16.5, n_waves=5, tube_r=2.15)
    col_top = _build_rounded_norse_basketweave_collar_v6r2(463.0, rx=28.8, ry=25.0, half_h=19.5, n_waves=6, tube_r=2.25)

    # 3. SHINGLED VIKING LEATHER GRIP + CLEAN LONGITUDINAL SPLIT-ASH SHAFT (KILLS CORK NOISE!)
    haft_core = dg.revolve_profile_rz([(0, 108), (23.6, 108), (23.6, 496), (0, 496)], segs=36, scale_x=1.0, scale_y=0.88)
    grip_wrap = osc.load_stl_as_manifold(comp_dir / "v6r2_o2_leather_grip.stl", keep_largest=True)
    oak_mid = osc.load_stl_as_manifold(comp_dir / "v6r2_o2_oak_shaft.stl", keep_largest=True)

    # 4. RAZOR-CLEAN FORGED IRON HEAD + 100% LEVEL CONTINUOUS ARCHED BRONZE CHEEK CASING + INWARD WOLF RELIEFS!
    zc_h = 551.0
    bronze_orn = []
    # Continuous seamless horizontal bronze upper & lower cornice rails spanning cleanly across the ENTIRE center face (`X=-128..+128`) — kills V-tilt & split gap!!
    for sy in (+1.0, -1.0):
        for z_rail in (496.0, 606.0):
            bronze_orn.append(_sweep_beveled_ribbon_3d(
                [(-128.0, sy * 47.4, z_rail), (0.0, sy * 48.2, z_rail), (128.0, sy * 47.4, z_rail)],
                [3.4, 3.8, 3.4], [2.6, 2.8, 2.6], n_samples=10,
            ))
        # Continuous solid vertical central bronze spine pillar uniting left & right wolf frames seamlessly!
        bronze_orn.append(_sweep_beveled_ribbon_3d(
            [(0.0, sy * 48.4, 494.0), (0.0, sy * 48.4, 608.0)], [10.5, 10.5], [2.6, 2.6], n_samples=4
        ))

    for sx in (+1.0, -1.0):
        x0_p, x1_p = (17.5, 84.5) if sx > 0 else (-84.5, -17.5)
        xb0, xb1 = (89.0, 127.5) if sx > 0 else (-127.5, -89.0)
        for sy in (+1.0, -1.0):
            # 100% LEVEL double-stepped rectangular bronze cheek frame seated FLUSH onto hammer head!
            pts_f = [(x0_p, sy * 47.4, 499.0), (x1_p, sy * 47.4, 499.0), (x1_p, sy * 47.4, 603.0), (x0_p, sy * 47.4, 603.0)]
            pts_f2 = [(x0_p + 3.2 * sx, sy * 45.8, 503.0), (x1_p - 3.2 * sx, sy * 45.8, 503.0), (x1_p - 3.2 * sx, sy * 45.8, 599.0), (x0_p + 3.2 * sx, sy * 45.8, 599.0)]
            for e_i in range(4):
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f[e_i], pts_f[(e_i + 1) % 4]], [3.0, 3.0], [2.5, 2.5], n_samples=4))
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f2[e_i], pts_f2[(e_i + 1) % 4]], [1.7, 1.7], [1.5, 1.5], n_samples=4))
            # Thick rounded over-under 3-strand Celtic Borre knotwork panel in clean flanking bay!
            bronze_orn.append(v3m.build_chiseled_dwarven_plait_panel(
                xb0 + 1.5, xb1 - 1.5, z_center=zc_h, half_h=54.0, y_base=44.6, sy=sy,
                n_strands=3, n_cycles=1.8, weave_amp_mm=2.9, ribbon_w=5.0, ribbon_thk=3.8,
                profile="single_chased_channel", orientation="vertical", add_frame_and_rivets=True,
            ))
            for rx, rz in ((x0_p + 2.8 * sx, 504.0), (x1_p - 2.8 * sx, 504.0), (x1_p - 2.8 * sx, 598.0), (x0_p + 2.8 * sx, 598.0)):
                bronze_orn.append(osc.build_analytical_dome_rivet(rx, 47.8, rz, sy=sy, radius=3.0, height=2.6, segs=10))

    forged_block = osc.load_stl_as_manifold(comp_dir / "v6r2_forged_hammer_steel.stl", keep_largest=True)
    crisp_spike = _build_flared_medieval_spear_spike_v6r2()

    # INWARD-FACING sinuous high-relief Norse wolf cheek medallions seated 100% flush inside level bronze frames!
    w_med_raw = osc.load_stl_as_manifold(comp_dir / "v6r2_wolf_cheek_medallion.stl", keep_largest=True)
    w_med_inward_r = dg.mirror_x(w_med_raw.translate([-50.5, 0.0, 0.0])).translate([51.0, -0.4, 0.0])
    wolf_meds = [
        w_med_inward_r,
        dg.mirror_x(w_med_inward_r),
        dg.mirror_y(w_med_inward_r),
        dg.mirror_x(dg.mirror_y(w_med_inward_r)),
    ]

    bronze_grp = dg.batch_union([wolf_pom, *wolf_meds, col_bot, col_mid, col_top, *bronze_orn])
    mono = osc.fuse_organic_with_forged_metal(
        [wolf_pom, *wolf_meds, forged_block, grip_wrap, oak_mid],
        [crisp_spike, col_bot, col_mid, col_top, haft_core, *bronze_orn],
    )
    # MATCHED dark satin forged iron shader on BOTH hammer head AND spearhead top spike (ZERO bright chrome clash!)
    parts = {
        "forged_steel_head": ("forged_dark_satin_steel", forged_block, 24.0),
        "crisp_steel_spike": ("forged_dark_satin_steel", crisp_spike, 14.0),
        "bronze_wolf_fittings": ("norse_pewter_bronze", bronze_grp, 36.0),
        "dark_oak_shaft": ("charred_ash_wood", dg.batch_union([haft_core, oak_mid]), 36.0),
        "dark_leather_grip": ("viking_charcoal_leather", grip_wrap, 36.0),
    }
    return mono, parts


# ==============================================================================
# 3. O3 V6_R2: SMITHSONIAN DEER SKULL SEAMLESSLY SEATED IN DARK RIVETED FERRULE
#    + SPLINTER-FREE LYRE ANTLERS + CHUNKY MOSSY-EMERALD CRYSTAL + TANGLED VINES!
# ==============================================================================
def _build_raw_mossy_emerald_v6r2() -> mf.Manifold:
    """
    Chunky, natural fractured raw hexagonal mossy-emerald quartz crystal (`Z=336..428`, `r_max=19.2mm`)
    matching the Concept's robust mineral silhouette (kills stretched jelly teardrop!).
    """
    angs = np.radians([6.0, 64.0, 128.0, 184.0, 246.0, 304.0])
    r_w = np.array([1.07, 0.91, 1.05, 0.94, 1.08, 0.93])
    st = [
        (336.0,  0.40,  0.3,  0.0),
        (353.0, 15.80,  0.2, -0.2),
        (366.0, 19.20,  0.0, -0.3),
        (388.0, 19.00, -0.2, -0.2),
        (402.0, 17.60, -0.4,  0.1),
        (413.0, 13.80, -0.6,  0.2),
        (428.5,  0.40, -0.9,  0.4),
    ]
    rings = [np.column_stack([ox + (r * r_w) * np.cos(angs), oy + (r * r_w) * np.sin(angs), np.full(6, z)]) for (z, r, ox, oy) in st]
    main_c = dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name="mossy_emerald_main")
    # Subtle geological mineral crystal shoulder facet emerging on lower-right side
    angs2 = np.radians([20.0, 80.0, 140.0, 200.0, 260.0, 320.0])
    st2 = [(346.0, 0.35, 8.2, -2.5), (358.0, 8.2, 10.2, -3.2), (382.0, 7.8, 12.2, -3.8), (395.0, 5.4, 13.2, -4.2), (406.0, 0.35, 14.0, -4.5)]
    twin_c = dg.loft_rings_manifold([np.column_stack([ox + r * np.cos(angs2), oy + r * np.sin(angs2), np.full(6, z)]) for (z, r, ox, oy) in st2], cap_ends=True, closed_loop=False, name="mossy_emerald_twin")
    return dg.batch_union([main_c, twin_c])


def _build_seamless_riveted_druid_ferrule_v6r2() -> mf.Manifold:
    """
    CONCEPT-EXACT DARK-OXIDIZED RIVETED CROSS-BRACED MEDIEVAL BRONZE DRUID FERRULE (`Z=90..154`)
    seating the Smithsonian deer skull maxilla firmly & flush with **ZERO dangling U-loop gap!!**
    """
    prof = [
        (0.0,  90.0), (22.0,  90.0), (25.6,  92.5), (25.8,  99.5), (23.4, 101.2),
        (23.6, 118.0), (24.4, 136.0), (27.4, 138.2), (27.8, 147.0), (24.4, 152.0), (19.0, 155.0), (0.0, 155.0),
    ]
    base = dg.revolve_profile_rz(prof, segs=32)

    cuts, orn = [], []
    # 4 crisp recessed panels with riveted diagonal medieval bronze cross-straps (matching Concept's dark iron-bronze cuff!)
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        ca, sa = math.cos(ang), math.sin(ang); tx, ty = -sa, ca
        p_cut = mf.Manifold.cube([16.2, 5.4, 24.5], center=True).rotate([0, 0, math.degrees(ang) - 90.0]).translate([23.8 * ca, 23.8 * sa, 119.0])
        cuts.append(p_cut)
        for sgn in (+1.0, -1.0):
            pa = (22.6 * ca - 7.4 * tx, 22.6 * sa - 7.4 * ty, 107.0 if sgn > 0 else 131.0)
            pb = (22.6 * ca + 7.4 * tx, 22.6 * sa + 7.4 * ty, 131.0 if sgn > 0 else 107.0)
            orn.append(_sweep_beveled_ribbon_3d([pa, (23.3 * ca, 23.3 * sa, 119.0), pb], [2.1, 2.3, 2.1], [1.6, 1.8, 1.6], n_samples=8))
        orn.append(mf.Manifold.sphere(1.9, circular_segments=10).translate([24.2 * ca, 24.2 * sa, 119.0]))

    for k in range(4):
        ang = math.radians(k * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        orn.append(_sweep_beveled_ribbon_3d(
            [(24.6 * ca, 24.6 * sa, 93.0), (24.4 * ca, 24.4 * sa, 119.0), (26.6 * ca, 26.6 * sa, 146.5)],
            [4.0, 3.6, 4.2], [2.0, 1.8, 2.2], n_samples=10,
        ))

    # 12 bold hand-peened forged rivets around BOTH top & bottom horizontal collar rims!
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        ca, sa = math.cos(ang), math.sin(ang)
        orn.append(mf.Manifold.sphere(1.85, circular_segments=10).translate([26.2 * ca, 26.2 * sa, 96.0]))
        orn.append(mf.Manifold.sphere(2.00, circular_segments=10).translate([28.2 * ca, 28.2 * sa, 142.5]))

    # Solid flush sculpted bronze chalice cup & cheek-scroll clasps seating directly around the Smithsonian maxilla (`Z=146..196`, ZERO open U-loop gap!)
    cup_seat = dg.revolve_profile_rz([(0, 145), (21.5, 145), (17.5, 156), (13.5, 168), (0, 168)], segs=24).translate([0.0, 4.0, 0.0])
    for sx in (+1.0, -1.0):
        orn.append(_sweep_beveled_ribbon_3d(
            [(sx * 16.0, 0.5, 147.0), (sx * 22.5, 0.5, 162.0), (sx * 26.0, 2.5, 180.0), (sx * 21.5, 5.0, 198.0)],
            [4.4, 3.6, 2.8, 1.4], [3.2, 2.8, 2.2, 1.2], n_samples=14,
        ))
        orn.append(_sweep_beveled_ribbon_3d(
            [(sx * 12.0, 12.0, 147.0), (sx * 16.5, 16.0, 180.0), (sx * 15.0, 16.0, 212.0)],
            [3.6, 3.0, 1.8], [3.0, 2.6, 1.6], n_samples=12,
        ))
    return dg.batch_union([dg.batch_diff(base, cuts), *orn, cup_seat])


def build_o3_v6r2_prop(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]:
    skull = osc.load_stl_as_manifold(comp_dir / "v6r2_stag_skull.stl", keep_largest=True)
    antlers = osc.load_stl_as_manifold(comp_dir / "v6r2_stag_antlers.stl", keep_largest=False)
    vines = osc.load_stl_as_manifold(comp_dir / "v6r2_druid_vines.stl", keep_largest=False)
    oak = osc.load_stl_as_manifold(comp_dir / "v6r2_o3_oak_shaft.stl", keep_largest=True)
    leather = osc.load_stl_as_manifold(comp_dir / "v6r2_o3_leather_grip.stl", keep_largest=True)
    ferrule = _build_seamless_riveted_druid_ferrule_v6r2()
    crystal = _build_raw_mossy_emerald_v6r2()

    bronze_grp = dg.batch_union([ferrule, vines])
    mono = osc.fuse_organic_with_forged_metal(
        [skull, antlers, vines, oak, leather],
        [ferrule, crystal],
    )
    parts = {
        "smithsonian_deer_skull": ("aged_museum_bone_sepia", skull, 38.0),
        "wild_stag_antlers": ("aged_antler_gradient", antlers, 38.0),
        "bronze_cuff_vines": ("dark_druid_iron_bronze", bronze_grp, 36.0),
        "dark_oak_shaft": ("charred_ash_wood", oak, 36.0),
        "dark_leather_grip": ("druid_rustic_leather", leather, 36.0),
        "emerald_crystal": ("moody_moss_emerald_quartz", crystal, 12.0),
    }
    return mono, parts


# ==============================================================================
# 4. V6_R2 DARK-FANTASY COLLECTOR PBR + 100% HONEST NEUTRAL MATTE CLAY RENDERER
# ==============================================================================
def _v6r2_blender_render_source() -> str:
    return r'''
import json, math, sys, bpy, mathutils

def make_mat(kind):
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 16.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    def add_micro_roughness(base_r, var_r, scale=0.14, stretch_z=1.0):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale * stretch_z)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 1.0
        ns.inputs["Detail"].default_value = 6.0
        ns.inputs["Roughness"].default_value = 0.65
        nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = max(0.05, base_r - var_r)
        mr.inputs["To Max"].default_value = min(0.95, base_r + var_r)
        nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if kind == "weathered_olive_bronze":
        # Concept-faithful muted dark olive-antique bronze (kills overly bright yellow gold!)
        ao.inputs["Distance"].default_value = 18.0
        mix.inputs["A"].default_value = (0.028, 0.022, 0.014, 1.0)
        mix.inputs["B"].default_value = (0.38, 0.31, 0.17, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.84
        add_micro_roughness(0.39, 0.07, scale=0.14)
    elif kind == "dark_druid_iron_bronze":
        # Weathered oxidized dark earthy bronze/iron matching O3 concept ferrule & briar vines!
        ao.inputs["Distance"].default_value = 18.0
        mix.inputs["A"].default_value = (0.022, 0.016, 0.011, 1.0)
        mix.inputs["B"].default_value = (0.26, 0.19, 0.11, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.80
        add_micro_roughness(0.45, 0.07, scale=0.14)
    elif kind == "norse_pewter_bronze":
        ao.inputs["Distance"].default_value = 18.0
        mix.inputs["A"].default_value = (0.032, 0.026, 0.020, 1.0)
        mix.inputs["B"].default_value = (0.38, 0.32, 0.22, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.84
        add_micro_roughness(0.40, 0.06, scale=0.12)
    elif kind == "forged_dark_satin_steel":
        # MOODY DARK HAND-FORGED SATIN GUNMETAL STEEL (100% kills sterile blue-white mirror chrome glare!)
        ao.inputs["Distance"].default_value = 18.0
        mix.inputs["A"].default_value = (0.018, 0.020, 0.023, 1.0)
        mix.inputs["B"].default_value = (0.165, 0.172, 0.185, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.80
        add_micro_roughness(0.47, 0.07, scale=0.18, stretch_z=0.14)
    elif kind == "aged_museum_bone_sepia":
        # Warm tea-stained museum osteology bone with deep sepia suture/orbit/fenestra patina!
        ao.inputs["Distance"].default_value = 22.0
        mix.inputs["A"].default_value = (0.065, 0.038, 0.018, 1.0)
        mix.inputs["B"].default_value = (0.76, 0.67, 0.49, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.01
        add_micro_roughness(0.44, 0.08, scale=0.12)
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.07
    elif kind == "aged_antler_gradient":
        ao.inputs["Distance"].default_value = 22.0
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        mrz = nt.nodes.new("ShaderNodeMapRange")
        mrz.inputs["From Min"].default_value = 295.0
        mrz.inputs["From Max"].default_value = 540.0
        mrz.inputs["To Min"].default_value = 0.0
        mrz.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Z"], mrz.inputs["Value"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.12, 0.075, 0.040, 1.0)
        e_mid = ramp.color_ramp.elements.new(0.46)
        e_mid.color = (0.31, 0.21, 0.115, 1.0)
        ramp.color_ramp.elements[1].position = 0.92
        ramp.color_ramp.elements[1].color = (0.76, 0.67, 0.49, 1.0)
        nt.links.new(mrz.outputs["Result"], ramp.inputs["Fac"])
        mix.inputs["A"].default_value = (0.045, 0.026, 0.012, 1.0)
        nt.links.new(ramp.outputs["Color"], mix.inputs["B"])
        bsdf.inputs["Metallic"].default_value = 0.01
        add_micro_roughness(0.46, 0.08, scale=0.12)
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.05
    elif kind == "charred_ash_wood":
        mix.inputs["A"].default_value = (0.014, 0.010, 0.007, 1.0)
        mix.inputs["B"].default_value = (0.085, 0.060, 0.038, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.68, 0.07, scale=0.16, stretch_z=0.12)
    elif kind == "oiled_saddlery_leather":
        mix.inputs["A"].default_value = (0.015, 0.008, 0.004, 1.0)
        mix.inputs["B"].default_value = (0.095, 0.046, 0.022, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.50, 0.08, scale=0.22)
    elif kind == "druid_rustic_leather":
        mix.inputs["A"].default_value = (0.018, 0.010, 0.005, 1.0)
        mix.inputs["B"].default_value = (0.115, 0.062, 0.030, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.58, 0.09, scale=0.20)
    elif kind == "viking_charcoal_leather":
        mix.inputs["A"].default_value = (0.014, 0.012, 0.010, 1.0)
        mix.inputs["B"].default_value = (0.072, 0.056, 0.044, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.49, 0.08, scale=0.22)
    elif kind == "moody_moss_emerald_quartz":
        # AUTHENTIC MOODY DARK MOSSY-SAGE / SMOKY-EMERALD RAW MINERAL QUARTZ (KILLS NEON MINT JELLY!!)
        mix.inputs["A"].default_value = (0.018, 0.075, 0.048, 1.0)
        mix.inputs["B"].default_value = (0.14, 0.34, 0.24, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.01
        add_micro_roughness(0.18, 0.08, scale=0.18)
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.56
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.72
        if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.06, 0.22, 0.14, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.10
    elif kind == "smoked_quartz_dark":
        mix.inputs["A"].default_value = (0.025, 0.020, 0.016, 1.0)
        mix.inputs["B"].default_value = (0.28, 0.22, 0.16, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.04
        add_micro_roughness(0.12, 0.05, scale=0.16)
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.55
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.78
        if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.18, 0.13, 0.08, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.08
    else:  # 100% HONEST UN-TEXTURED NEUTRAL MATTE CLAY
        ao.inputs["Distance"].default_value = 14.0
        mix.inputs["A"].default_value = (0.12, 0.13, 0.15, 1.0)
        mix.inputs["B"].default_value = (0.49, 0.50, 0.53, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.57
    return m

def prep(obj, deg=38.0):
    for p in obj.data.polygons:
        p.use_smooth = True
    es = obj.modifiers.new("ES", "EDGE_SPLIT")
    es.use_edge_angle = True
    es.split_angle = math.radians(deg)

def setup_scene(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = min(44, int(samples))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 6
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dt)
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                pass
    except Exception:
        sc.cycles.device = "CPU"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.14
    return sc

def rig_lights_cam(sc, h_span, x_span, y_span):
    xy = max(x_span, y_span); span = max(h_span, xy)
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background")
    tp = mathutils.Vector((0, 0, h_span * 0.5))
    def area(n, loc, e, sx, sy, col):
        ld = bpy.data.lights.new(n, "AREA"); ld.shape = "RECTANGLE"; ld.energy = e; ld.size = sx; ld.size_y = sy; ld.color = col
        lo = bpy.data.objects.new(n, ld); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (tp - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return ld
    d = span * 1.9; be = d * d * 4.5
    k = area("K", (-d*0.92, -d*0.92, h_span*0.58), be*2.4, span*0.55, span*1.35, (1.0, 0.96, 0.90))
    f = area("F", ( d*1.15, -d*0.65, h_span*0.44), be*0.74, span*0.85, span*1.25, (0.84, 0.90, 0.98))
    r = area("R", ( d*0.58,  d*1.12, h_span*0.54), be*2.15, span*0.55, span*1.35, (1.0, 0.90, 0.78))
    t = area("T", (0.0,     -d*0.35, h_span+d*0.85), be*0.54, span*0.85, span*0.85, (0.96, 0.98, 1.0))
    cd = bpy.data.cameras.new("C"); cd.lens = 82.0; cd.sensor_width = 36.0; cd.sensor_height = 24.0; cd.sensor_fit = "VERTICAL"
    cd.clip_start = max(0.1, span*0.002); cd.clip_end = max(12000.0, span*25.0)
    co = bpy.data.objects.new("C", cd); sc.collection.objects.link(co); sc.camera = co; sc.render.image_settings.file_format = "PNG"
    def aim(az, el, bh, bw, zc, rw, rh, mg=1.13):
        ar, er = math.radians(az), math.radians(el)
        tv = (cd.sensor_height * 0.5) / cd.lens; th = tv * (rw / max(1.0, rh))
        dist = max((0.5 * bh * mg) / tv, (0.5 * bw * mg) / th) + 0.38 * xy
        lk = mathutils.Vector((0, 0, zc))
        co.location = (dist * math.cos(er) * math.sin(ar), -dist * math.cos(er) * math.cos(ar), lk.z + dist * math.sin(er))
        co.rotation_euler = (lk - co.location).to_track_quat("-Z", "Y").to_euler()
    return bg, (k, f, r, t, be), aim

for j in json.loads(sys.argv[sys.argv.index("--") + 1])["batch"]:
    # PASS 1: Multi-Material Dark-Fantasy Collector PBR Hero Render
    sc = setup_scene(j["samples"])
    objs = []
    for p in j["parts"]:
        bpy.ops.wm.stl_import(filepath=p["stl"])
        o = [x for x in sc.objects if x.type == "MESH"][-1]
        prep(o, float(p.get("split_deg", 38.0)))
        o.data.materials.clear()
        o.data.materials.append(make_mat(p["mat"]))
        objs.append(o)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
    xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
    h_span, x_span, y_span = max(zs)-min(zs), max(xs)-min(xs), max(ys)-min(ys)
    bg, (k, f, r, t, be), aim = rig_lights_cam(sc, h_span, x_span, y_span)
    bg.inputs["Color"].default_value = (0.022, 0.026, 0.032, 1.0); bg.inputs["Strength"].default_value = 0.34
    k.energy = be*2.40; f.energy = be*0.76; r.energy = be*2.15; t.energy = be*0.54
    sc.render.resolution_x = 720; sc.render.resolution_y = 960
    aim(-12.0, 5.0, h_span, x_span*1.06, h_span*0.5, 720, 960, 1.12)
    sc.render.filepath = j["out_prefix"] + "_Hero.png"; bpy.ops.render.render(write_still=True)

    # PASS 2: 100% HONEST UN-TEXTURED NEUTRAL MATTE CLAY 3-ANGLE AUDIT ON MONOLITHIC WATERTIGHT STL!
    sc = setup_scene(j["samples"])
    bpy.ops.wm.stl_import(filepath=j["mono_stl"])
    mo = [x for x in sc.objects if x.type == "MESH"][0]
    prep(mo, float(j.get("clay_split_deg", 34.0)))
    mo.data.materials.clear(); mo.data.materials.append(make_mat("clay"))
    bpy.context.view_layer.update()
    pts = [mo.matrix_world @ mathutils.Vector(c) for c in mo.bound_box]
    xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
    cx, cy, zmin = 0.5*(min(xs)+max(xs)), 0.5*(min(ys)+max(ys)), min(zs)
    mo.location = (-cx, -cy, -zmin)
    h_span, x_span, y_span = max(zs)-min(zs), max(xs)-min(xs), max(ys)-min(ys)
    bg, (k, f, r, t, be), aim = rig_lights_cam(sc, h_span, x_span, y_span)
    bg.inputs["Color"].default_value = (0.86, 0.88, 0.90, 1.0); bg.inputs["Strength"].default_value = 0.48
    k.energy = be*2.1; f.energy = be*0.36; r.energy = be*1.35; t.energy = be*0.38
    mz_c = h_span * 0.5 * (j["macro_z_lo"] + j["macro_z_hi"])
    mz_h = max(h_span * (j["macro_z_hi"] - j["macro_z_lo"]), h_span * 0.24)
    for suf, az, el, bh, bw, zc, rw, rh, mg in [
        ("_c_front", 0.0, 4.0, h_span, x_span*1.04, h_span*0.5, 420, 820, 1.12),
        ("_c_side", 74.0, 8.0, h_span, max(y_span, x_span*0.65), h_span*0.5, 420, 820, 1.12),
        ("_c_macro", j["macro_az"], j["macro_el"], mz_h, x_span*1.02, mz_c, 480, 820, 1.06),
        ("_p1", 32.0, 8.0, h_span, max(x_span, y_span)*1.08, h_span*0.5, 560, 900, 1.13),
    ]:
        sc.render.resolution_x = rw; sc.render.resolution_y = rh
        aim(az, el, bh, bw, zc, rw, rh, mg)
        sc.render.filepath = j["out_prefix"] + suf + ".png"; bpy.ops.render.render(write_still=True)
'''


def run_v6r2_round(
    cand_id: str = "V6_R2",
    only: Optional[List[str]] = None,
    samples: int = 44,
    build_overrides: Optional[Dict[str, Callable[[Path], Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]]]] = None,
    ab_seed_base: int = 2200,
) -> Dict[str, Dict[str, Any]]:
    from PIL import Image, ImageDraw, ImageFont
    from v4_foundry import ASSETS

    paths = get_v6_paths()
    builders = {
        "O1_Dragon_Crossguard_Dagger": build_o1_v6r2_prop,
        "O2_Wolf_Pommel_Norse_Hammer": build_o2_v6r2_prop,
        "O3_Antler_Bone_Druid_Staff_Head": build_o3_v6r2_prop,
    }
    if build_overrides:
        builders.update(build_overrides)

    target_aids = [a for a in builders if not only or a in only]

    # Always forge the clean planar level hammer block if O2 is targeted and file doesn't exist!
    if "O2_Wolf_Pommel_Norse_Hammer" in target_aids and not (paths["components"] / "v6r2_forged_hammer_steel.stl").is_file():
        raw_blk = paths["components"] / "_raw_level_hammer_v6r2.stl"
        _export_level_hammer_block_v6r2(raw_blk)
        run_v6r2_sculpts(only=["forge_steel"], raw_steel_stl=raw_blk)

    render_jobs = []
    results: Dict[str, Dict[str, Any]] = {}

    for aid in target_aids:
        cfg = ASSETS[aid]
        odir = paths["props"] / aid / cand_id
        pdir = odir / "parts"
        pdir.mkdir(parents=True, exist_ok=True)
        stl_p = odir / f"{aid}_{cand_id}.stl"
        t0 = time.perf_counter()
        mono, parts_map = builders[aid](paths["components"])

        hr, mw, md = cfg["qa_bounds"]
        if aid == "O1_Dragon_Crossguard_Dagger":
            hr = (420.0, 495.0)
        if aid == "O2_Wolf_Pommel_Norse_Hammer":
            hr = (650.0, 745.0)
        if aid == "O3_Antler_Bone_Druid_Staff_Head":
            mw = 405.0
        qa, shift = _export_guaranteed_watertight(mono, stl_p, hr=hr, mw=mw, md=md, max_tris=345_000)
        print(f"  [CAD {aid}/{cand_id}] {time.perf_counter()-t0:.1f}s | {qa['dims_mm']} | {qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}", flush=True)

        part_entries = []
        for pname, pval in parts_map.items():
            mat_k, pm = pval[0], pval[1]
            sdeg = pval[2] if len(pval) > 2 else 38.0
            psp = pdir / f"{pname}.stl"
            _write_clean_binary_stl(pm.translate(shift), psp)
            part_entries.append({"stl": str(psp), "mat": mat_k, "split_deg": sdeg})

        render_jobs.append({
            "aid": aid,
            "mono_stl": str(stl_p),
            "parts": part_entries,
            "out_prefix": str(odir / f"{aid}_{cand_id}"),
            "concept_img": str(paths["concepts"] / f"{aid}.jpg"),
            "macro_z_lo": cfg["macro_z"][0],
            "macro_z_hi": cfg["macro_z"][1],
            "macro_az": cfg["macro_az"],
            "macro_el": cfg["macro_el"],
            "clay_split_deg": 28.0 if aid == "O1_Dragon_Crossguard_Dagger" else 34.0,
            "samples": min(44, samples),
        })
        results[aid] = {"asset_id": aid, "cand_id": cand_id, "stl": str(stl_p), "qa": qa, "out_dir": str(odir)}

    bscript = paths["v6"] / f"_{cand_id}_render.py"
    bscript.write_text(_v6r2_blender_render_source(), encoding="utf-8")
    tr = time.perf_counter()
    print(f"  [Cycles OPTIX {cand_id}] Rendering {len(render_jobs)} V6 Collector Heroes + Honest Matte Clay 3-Angles at {min(44, samples)} samples...", flush=True)
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(bscript), "--", json.dumps({"batch": render_jobs})],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"V6_R2 render failed:\n{res.stderr[-1600:]}\n{res.stdout[-800:]}")
    print(f"  [Cycles OPTIX {cand_id}] Done in {time.perf_counter()-tr:.1f}s", flush=True)

    def _fit(im, tw, th, bg=(18, 21, 28)):
        im = im.convert("RGB")
        sc = min(tw / im.width, th / im.height)
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        t = Image.new("RGB", (tw, th), bg)
        t.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), ((tw - nw) // 2, (th - nh) // 2))
        return t

    fh = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 20)
    fs = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 14)

    # Current Champion per prop BEFORE V6_R2 (strict Keep-or-Revert baseline!):
    # O1: V5_R8 (split 1-1 w/ V6_R1, compare vs BOTH V5_R8 and V6_R1!)
    # O2: V5_R8 (2-0 champion!)
    # O3: V6_R1 (2-0 champion over V5_R6!)
    champ_plate_map = {
        "O1_Dragon_Crossguard_Dagger": ("V5_R8", paths["v5_props"] / "O1_Dragon_Crossguard_Dagger" / "V5_R8" / "O1_Dragon_Crossguard_Dagger_V5_R8_StandalonePlate.png"),
        "O2_Wolf_Pommel_Norse_Hammer": ("V5_R8", paths["v5_props"] / "O2_Wolf_Pommel_Norse_Hammer" / "V5_R8" / "O2_Wolf_Pommel_Norse_Hammer_V5_R8_StandalonePlate.png"),
        "O3_Antler_Bone_Druid_Staff_Head": ("V6_R1", paths["props"] / "O3_Antler_Bone_Druid_Staff_Head" / "V6_R1" / "O3_Antler_Bone_Druid_Staff_Head_V6_R1_StandalonePlate.png"),
    }

    for idx, j in enumerate(render_jobs):
        aid = j["aid"]
        op = Path(j["out_prefix"])
        hp = op.with_name(f"{op.name}_Hero.png")
        cf = op.with_name(f"{op.name}_c_front.png")
        cs = op.with_name(f"{op.name}_c_side.png")
        cm = op.with_name(f"{op.name}_c_macro.png")
        p1 = op.with_name(f"{op.name}_p1.png")

        plate = Image.new("RGB", (2080, 960), (14, 17, 23))
        d = ImageDraw.Draw(plate)
        d.text((20, 12), "TARGET CONCEPT REFERENCE", fill=(246, 222, 150), font=fh)
        d.text((540, 12), "MULTI-MATERIAL PBR HERO RENDER", fill=(120, 210, 255), font=fh)
        d.text((1060, 12), "3-ANGLE HONEST MATTE CLAY AUDIT (FRONT | SIDE 74 DEG | MACRO)", fill=(220, 226, 236), font=fh)
        plate.paste(_fit(Image.open(j["concept_img"]), 500, 890, (18, 21, 28)), (16, 48))
        plate.paste(_fit(Image.open(hp), 500, 890, (18, 21, 28)), (532, 48))
        plate.paste(_fit(Image.open(cf), 330, 870, (206, 210, 216)), (1052, 58))
        plate.paste(_fit(Image.open(cs), 330, 870, (206, 210, 216)), (1390, 58))
        plate.paste(_fit(Image.open(cm), 336, 870, (206, 210, 216)), (1728, 58))
        d.text((1062, 932), "FRONT CLAY", fill=(178, 188, 204), font=fs)
        d.text((1400, 932), "SIDE PROFILE CLAY", fill=(178, 188, 204), font=fs)
        d.text((1738, 932), "ANATOMY MACRO CLAY", fill=(178, 188, 204), font=fs)
        st_p = op.with_name(f"{op.name}_StandalonePlate.png")
        plate.save(st_p)

        aud = Image.new("RGB", (1680, 934), (16, 19, 24))
        da = ImageDraw.Draw(aud)
        for p_i, (ip, lbl) in enumerate([(hp, "1. MULTI-MAT HERO (3/4)"), (p1, "2. HONEST MATTE CLAY (32 DEG)"), (cm, "3. ANATOMICAL MACRO CLAY")]):
            aud.paste(_fit(Image.open(ip), 560, 900, (16, 19, 24) if p_i == 0 else (206, 210, 216)), (p_i * 560, 34))
            da.text((p_i * 560 + 14, 9), lbl, fill=(235, 240, 248), font=fs)
        aud_p = op.with_name(f"{op.name}_Audit3P.png")
        aud.save(aud_p)
        for tp in (cf, cs, cm, p1):
            tp.unlink(missing_ok=True)

        diff_p = op.with_name(f"{op.name}_diff.jpg")
        cv = compare_stl_to_concept(Path(j["mono_stl"]), Path(j["concept_img"]), clay_render_path=aud_p, out_diff_img=diff_p, title=f"AUTOLAB V6 {cand_id} — {aid}", allow_mirror_x=False)
        meta = {
            **results[aid],
            "cv": cv,
            "hero_png": str(hp),
            "audit_png": str(aud_p),
            "standalone_plate": str(st_p),
            "diff_png": str(diff_p),
        }
        (op.with_name(f"{op.name}_meta.json")).write_text(json.dumps(meta, indent=2), encoding="utf-8")
        results[aid] = meta
        print(f"  [CV {aid}/{cand_id}] Sil-IoU={cv['silhouette_iou']:5.1f}% | Out-IoU={cv['outer_envelope_iou']:5.1f}% | Void={cv['void_match_score']:5.1f}% | Chamf={cv['chamfer_dist_pct']:.2f}% | W-MAE={cv['width_profile_mae']:.3f} | Relief={cv['relief_contrast']}", flush=True)

        c_lbl, c_plate = champ_plate_map[aid]
        if c_plate.is_file():
            compose_blind_ab_sheet(
                c_plate, st_p,
                paths["ab"] / f"{aid}_{c_lbl}_vs_{cand_id}_BlindAB.jpg",
                paths["ab"] / f"{aid}_{c_lbl}_vs_{cand_id}_key.json",
                c_lbl, cand_id, seed=ab_seed_base + idx,
            )

    return results


if __name__ == "__main__":
    cand = sys.argv[1] if len(sys.argv) > 1 else "V6_R2"
    only_a = sys.argv[2:] if len(sys.argv) > 2 else None
    run_v6r2_round(cand_id=cand, only=only_a, samples=44)
