#!/usr/bin/env python3
"""
simulate_halter_on_mannequin.py — Full Rigid-Piece Kinematic Fit Auditor & Pose Exporter
========================================================================================
Simulates BOTH Existing Flat Triangle Cups (exports/triangle_kits/) AND New Cupped
Bust-Dart Halter Cups (exports/cupped_halter_kits/) on our canonical 34C (Std) and
38DD (XL) Female Bust Mannequins using strict rigid-PLA link travel limits.

Exports:
  1. Individual zero-origin rigid Hub & Bridge STL parts (NO rubber mesh bending!)
  2. Exact solved 3D rigid-body transforms (position + 3x3 Procrustes rotation matrix)
     for every Hub, Bridge Ring, Front Clasp, Snap-Lock Dart Clip, and Neck Choker
     to JSON so Blender 5.2 Cycles renders the 100% physically authentic articulated fit!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys
from typing import Dict, List, Optional, Tuple

import manifold3d as m3d
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "generators" / "chainmail"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from graph_maille_studio import (  # noqa: E402
    GraphEdge,
    GraphNode,
    MailleGraph,
    MailleSpec,
    build_clasp_anchor_loop,
    build_horizontal_petal,
    build_hub_pillar,
    build_topper_astral_medallion,
    build_topper_crown_gem,
    build_topper_gothic_skull,
    build_topper_smiley_face,
    build_vertical_bridge_ring,
    export_manifold_stl,
)
from triangle_halter_studio import (  # noqa: E402
    build_chain_eyelet_lug,
    build_fringe_teardrop_pillar,
    build_ribbon_clamp_lug,
    generate_gothic_choker,
    generate_triangle_cup,
)
from cupped_halter_studio import (  # noqa: E402
    CUPPED_SPEC,
    generate_cupped_halter,
)
from halter_mannequin_sim import MannequinSurface  # noqa: E402

MANNEQUIN_DIR = REPO_ROOT / "assets" / "mannequins"
SIM_OUT = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\a0eb88cf-89b5-4238-a4c1-bc2466dc3b23\scratch\mannequin_sim")
SIM_OUT.mkdir(parents=True, exist_ok=True)


def solve_cup_rigid_pose(
    graph: MailleGraph,
    mannequin: MannequinSurface,
    cup_side: str,
    is_xl: bool,
    apex_idx: int,
    neck_idx: int,
    sternum_idx: int,
    outer_idx: int,
    dart_pairs: Optional[List[Tuple[int, int, float]]] = None,
    fringe_indices: Optional[List[int]] = None,
    slack_compress: float = 2.15,
    slack_extend: float = 1.15,
    n_iters: int = 850,
) -> Dict:
    """Solve exact 3D rigid-link positions + Procrustes 3x3 orientation matrices for every hub & bridge."""
    n = len(graph.nodes)
    fringe_set = set(fringe_indices or [])
    sx_world = -1.0 if cup_side == "left" else +1.0
    bust_apex = mannequin.apex_right if cup_side == "left" else mannequin.apex_left

    xs_flat = np.array([nd.x for nd in graph.nodes], dtype=np.float64)
    ys_flat = np.array([nd.y for nd in graph.nodes], dtype=np.float64)

    e_a = [e.a for e in graph.edges]
    e_b = [e.b for e in graph.edges]
    e_lo, e_hi = [], []
    for e in graph.edges:
        d0 = math.hypot(graph.nodes[e.a].x - graph.nodes[e.b].x, graph.nodes[e.a].y - graph.nodes[e.b].y)
        e_lo.append(d0 - slack_compress)
        e_hi.append(d0 + slack_extend)

    if dart_pairs:
        for a, b, td in dart_pairs:
            e_a.append(a)
            e_b.append(b)
            e_lo.append(td - 1.5)
            e_hi.append(td + 1.0)

    ea = np.array(e_a, dtype=np.int32)
    eb = np.array(e_b, dtype=np.int32)
    elo = np.array(e_lo, dtype=np.float64)
    ehi = np.array(e_hi, dtype=np.float64)

    adj = set((min(int(a), int(b)), max(int(a), int(b))) for a, b in zip(ea, eb))
    ca, cb = [], []
    for i in range(n):
        for j in range(i + 1, n):
            if (i, j) not in adj:
                ca.append(i)
                cb.append(j)
    ca = np.array(ca, dtype=np.int32)
    cb = np.array(cb, dtype=np.int32)

    # Initial smooth wrap centered on bust apex
    ap_fx, ap_fy = xs_flat[apex_idx], ys_flat[apex_idx]
    pts = np.zeros((n, 3), dtype=np.float64)
    for i, nd in enumerate(graph.nodes):
        dx = nd.x - ap_fx
        dy = nd.y - ap_fy
        r_ang = 115.0 if is_xl else 96.0
        th = dx / r_ang
        pts[i] = [
            bust_apex[0] + r_ang * math.sin(th),
            bust_apex[1] - 16.0 + r_ang * (1.0 - math.cos(th)),
            bust_apex[2] + dy * 0.90,
        ]
    pts = mannequin.project_outside(pts, min_clear=2.2)

    # Realistic wearable halter strap tension anchor zones
    z_fold = 132.0 if is_xl else 146.0
    p_sternum = mannequin.project_outside(
        np.array([[sx_world * 30.0, mannequin.sternum_mid[1] - 3.0, z_fold + 8.0]]), min_clear=2.2
    )[0]
    p_neck = mannequin.project_outside(
        np.array([[sx_world * (70.0 if is_xl else 60.0), mannequin.sternum_mid[1] + 22.0, 294.0 if is_xl else 284.0]]),
        min_clear=2.2,
    )[0]
    p_outer = mannequin.project_outside(
        np.array([[sx_world * (162.0 if is_xl else 140.0), -24.0 if is_xl else -32.0, z_fold + 8.0]]), min_clear=2.2
    )[0]

    fringe_mask = np.array([i in fringe_set for i in range(n)], dtype=bool)
    cup_mask = ~fringe_mask

    for it in range(n_iters):
        phase = 1.0 - it / float(n_iters)
        if it < int(n_iters * 0.85):
            pull_strap = 0.13 * (0.3 + 0.7 * phase)
            pull_skin = 0.048 * (0.2 + 0.8 * phase)
            pts[sternum_idx] += pull_strap * (p_sternum - pts[sternum_idx])
            pts[neck_idx] += pull_strap * 0.85 * (p_neck - pts[neck_idx])
            pts[outer_idx] += pull_strap * 0.90 * (p_outer - pts[outer_idx])

            sd, _, norms = mannequin.query(pts)
            over = cup_mask & (sd > 2.0)
            if np.any(over):
                pts[over] -= pull_skin * norms[over] * np.minimum(sd[over] - 2.0, 12.0)[:, None]
            if np.any(fringe_mask):
                # Swinging teardrops hang cleanly downward under gravity!
                pts[fringe_mask, 2] -= 0.25 * (0.3 + 0.7 * phase)
                f_over = fringe_mask & (sd > 2.4)
                if np.any(f_over):
                    pts[f_over] -= 0.020 * norms[f_over] * np.minimum(sd[f_over] - 2.4, 8.0)[:, None]

        # Strict alternating rigid-link bounds + skin non-penetration!
        for _ in range(12):
            diff = pts[eb] - pts[ea]
            dist = np.linalg.norm(diff, axis=1)
            safe = np.maximum(dist, 1e-6)
            err = np.where(dist < elo, dist - elo, np.where(dist > ehi, dist - ehi, 0.0))
            if np.any(err != 0.0):
                corr = (0.45 * err / safe)[:, None] * diff
                np.add.at(pts, ea, corr)
                np.add.at(pts, eb, -corr)

            if len(ca) > 0:
                cdiff = pts[cb] - pts[ca]
                cdist = np.linalg.norm(cdiff, axis=1)
                hit = (cdist < 14.5) & (cdist > 1e-6)
                if np.any(hit):
                    ccorr = (0.35 * (cdist[hit] - 14.5) / cdist[hit])[:, None] * cdiff[hit]
                    np.add.at(pts, ca[hit], ccorr)
                    np.add.at(pts, cb[hit], -ccorr)

            sd2, spts2, norms2 = mannequin.query(pts)
            inside = sd2 < 1.8
            if np.any(inside):
                pts[inside] = spts2[inside] + norms2[inside] * 1.8

    # Final Gauss-Seidel polish for rock-solid link lengths
    for _ in range(180):
        for k in range(len(ea)):
            a, b = ea[k], eb[k]
            dv = pts[b] - pts[a]
            d = float(np.linalg.norm(dv))
            if d < elo[k]:
                c = 0.5 * (d - elo[k]) / max(d, 1e-6) * dv
                pts[a] += c
                pts[b] -= c
            elif d > ehi[k]:
                c = 0.5 * (d - ehi[k]) / max(d, 1e-6) * dv
                pts[a] += c
                pts[b] -= c
        sd2, spts2, norms2 = mannequin.query(pts)
        inside = sd2 < 1.6
        if np.any(inside):
            pts[inside] = spts2[inside] + norms2[inside] * 1.6

    # Compute exact 3x3 rigid rotation matrix for EVERY hub (local +Z = outward normal, +X/+Y aligned to neighbors!)
    sd_f, _, norms_f = mannequin.query(pts)
    gape = np.maximum(0.0, sd_f - 1.8)

    # Build neighbor map (printed edges ONLY, since petals aim along printed edges!)
    nbr_map: Dict[int, List[int]] = {i: [] for i in range(n)}
    for e in graph.edges:
        nbr_map[e.a].append(e.b)
        nbr_map[e.b].append(e.a)

    hub_rot_mats: List[List[List[float]]] = []
    hub_normals = np.zeros((n, 3), dtype=np.float64)

    for i in range(n):
        nbrs = nbr_map[i]
        # Determine outward Z-axis for this rigid hub
        z_ax = norms_f[i].copy()
        if len(nbrs) >= 3:
            rel = pts[nbrs] - pts[i]
            _, _, vh = np.linalg.svd(rel, full_matrices=False)
            n_fit = vh[-1]
            if np.dot(n_fit, norms_f[i]) < 0:
                n_fit = -n_fit
            z_ax = 0.72 * n_fit + 0.28 * norms_f[i]
        z_ax /= max(1e-9, float(np.linalg.norm(z_ax)))
        hub_normals[i] = z_ax

        # Construct initial orthonormal tangent basis (t1, t2) with t2 roughly aligned to world +Z ("up")
        up_ref = np.array([0.0, 0.0, 1.0])
        if abs(np.dot(z_ax, up_ref)) > 0.92:
            up_ref = np.array([0.0, -1.0, 0.0])
        t1 = np.cross(up_ref, z_ax)
        t1 /= max(1e-9, float(np.linalg.norm(t1)))
        t2 = np.cross(z_ax, t1)
        t2 /= max(1e-9, float(np.linalg.norm(t2)))

        # Procrustes 2D rotation angle aligning flat neighbor vectors (fx, fy) to 3D tangent-projected vectors!
        # Note: looking at the front of the wearer (-Y normal), viewer's +X is world +X, viewer's +Y is world +Z.
        # Verify chirality: det([t1, t2, z_ax]) = +1 (right-handed!).
        s_sin, s_cos = 0.0, 0.0
        for j in nbrs:
            fx = xs_flat[j] - xs_flat[i]
            fy = ys_flat[j] - ys_flat[i]
            fn = math.hypot(fx, fy)
            if fn < 1e-6:
                continue
            fx /= fn
            fy /= fn
            w_vec = pts[j] - pts[i]
            w_tan = w_vec - np.dot(w_vec, z_ax) * z_ax
            wn = float(np.linalg.norm(w_tan))
            if wn < 1e-6:
                continue
            u3 = float(np.dot(w_tan, t1)) / wn
            v3 = float(np.dot(w_tan, t2)) / wn
            # Find theta such that R(theta) * (fx, fy) ≈ (u3, v3)
            s_cos += fx * u3 + fy * v3
            s_sin += fx * v3 - fy * u3

        theta = math.atan2(s_sin, s_cos)
        ct, st = math.cos(theta), math.sin(theta)
        x_ax = ct * t1 + st * t2
        y_ax = -st * t1 + ct * t2
        # Rotation matrix columns = [x_ax, y_ax, z_ax]
        R = np.column_stack([x_ax, y_ax, z_ax])
        hub_rot_mats.append(R.tolist())

    # Compute exact 3D position + 3x3 rotation matrix for EVERY rigid Vertical Bridge Ring!
    bridge_poses = []
    for e in graph.edges:
        pa, pb = pts[e.a], pts[e.b]
        mid = 0.5 * (pa + pb)
        x_b = pb - pa
        x_b /= max(1e-9, float(np.linalg.norm(x_b)))
        z_avg = hub_normals[e.a] + hub_normals[e.b]
        z_b = z_avg - np.dot(z_avg, x_b) * x_b
        z_b /= max(1e-9, float(np.linalg.norm(z_b)))
        y_b = np.cross(z_b, x_b)
        y_b /= max(1e-9, float(np.linalg.norm(y_b)))
        R_b = np.column_stack([x_b, y_b, z_b])
        bridge_poses.append({"pos": mid.tolist(), "rot": R_b.tolist()})

    # Compute Dart Clip 3D pose (if cupped dart exists!)
    dart_clip_poses = []
    if dart_pairs:
        for a, b, _ in dart_pairs:
            pa, pb = pts[a], pts[b]
            mid = 0.5 * (pa + pb)
            # Ensure local +X goes from left-to-right so drop eyelet (-Y) points DOWN (-Z world)!
            x_d = pb - pa
            if x_d[0] < 0:
                x_d = -x_d
            x_d /= max(1e-9, float(np.linalg.norm(x_d)))
            z_avg = hub_normals[a] + hub_normals[b]
            z_d = z_avg - np.dot(z_avg, x_d) * x_d
            z_d /= max(1e-9, float(np.linalg.norm(z_d)))
            y_d = np.cross(z_d, x_d)
            if y_d[2] < 0:
                # Flip x_d so local +Y is UP (+Z world) and drop eyelet (-Y) hangs DOWN!
                x_d = -x_d
                y_d = -y_d
            R_d = np.column_stack([x_d, y_d, z_d])
            # Lift clip +1.55 mm along local normal so it hooks dead-center inside vertical dart arches!
            dart_clip_poses.append({"pos": (mid + 1.55 * z_d).tolist(), "rot": R_d.tolist()})

    # Metrics
    df = np.linalg.norm(pts[eb] - pts[ea], axis=1)
    edge_err = np.maximum(0.0, np.maximum(elo - df, df - ehi))
    cup_g = gape[cup_mask]
    border_mask = np.array([(nd.ring_tier == 2) and (nd.idx not in fringe_set) for nd in graph.nodes], dtype=bool)
    bg = gape[border_mask] if np.any(border_mask) else cup_g

    # Measure specifically underbust bottom-row gape (lowest Z non-fringe hubs!)
    ys_cup = [graph.nodes[i].y for i in range(n) if i not in fringe_set]
    y_bot_cut = min(ys_cup) + 12.0
    bot_mask = np.array([(graph.nodes[i].y <= y_bot_cut) and (i not in fringe_set) for i in range(n)], dtype=bool)
    bot_g = gape[bot_mask] if np.any(bot_mask) else cup_g

    return {
        "hub_pos": pts.tolist(),
        "hub_rot": hub_rot_mats,
        "hub_normals": hub_normals.tolist(),
        "bridge_poses": bridge_poses,
        "dart_clip_poses": dart_clip_poses,
        "sternum_pos": pts[sternum_idx].tolist(),
        "sternum_normal": hub_normals[sternum_idx].tolist(),
        "neck_pos": pts[neck_idx].tolist(),
        "outer_pos": pts[outer_idx].tolist(),
        "apex_pos": pts[apex_idx].tolist(),
        "metrics": {
            "mean_gape_mm": round(float(np.mean(cup_g)), 2),
            "p90_gape_mm": round(float(np.percentile(cup_g, 90)), 2),
            "max_gape_mm": round(float(np.max(cup_g)), 2),
            "underbust_max_gape_mm": round(float(np.max(bot_g)), 2),
            "edge_max_gape_mm": round(float(np.max(bg)), 2),
            "max_link_err_mm": round(float(np.max(edge_err)), 3),
        },
    }


def export_local_rigid_pieces(graph: MailleGraph, spec: MailleSpec, piece_dir: Path) -> Dict:
    """
    Export EVERY individual rigid Hub (Chassis & Topper) centered at its LOCAL (0, 0, 0)
    plus the single master Vertical Bridge Ring STL so Blender can place each piece
    rigidly at its exact XPBD-solved 3D pose with ZERO mesh deformation!
    """
    piece_dir.mkdir(parents=True, exist_ok=True)
    adj: Dict[int, List[Tuple[int, GraphEdge]]] = {n.idx: [] for n in graph.nodes}
    for e in graph.edges:
        adj[e.a].append((e.b, e))
        adj[e.b].append((e.a, e))

    bridge_path = piece_dir / "bridge_master.stl"
    export_manifold_stl(build_vertical_bridge_ring(spec, with_smile_crest=False), bridge_path)

    hub_files = []
    for node in graph.nodes:
        if node.role == "fringe_teardrop":
            pillar, top = build_fringe_teardrop_pillar(node.core_r, spec, angle_deg=node.topper_angle_deg)
        else:
            pillar = build_hub_pillar(node.core_r, node.topper_sides, spec, role=("web_rim" if node.role == "web_rim" else "default"))
            top = None
            if node.role == "spider":
                top = build_topper_smiley_face(node, spec)
            elif node.role == "dewdrop":
                top = build_topper_crown_gem(node.core_r, 6, node.topper_scale, spec)
            elif node.role in ("cathedral_hero", "cathedral_mid"):
                top = build_topper_astral_medallion(node.core_r, node.topper_sides, node.topper_scale, spec)
            elif node.role == "mini_skull":
                top = build_topper_gothic_skull(node.core_r, 6, node.topper_scale, spec)

        parts = [pillar]
        for (att_type, att_ang) in node.attachments:
            if att_type == "ribbon_clamp":
                parts.append(build_ribbon_clamp_lug(node.core_r).rotate([0.0, 0.0, att_ang]))
            elif att_type == "clasp":
                parts.append(build_clasp_anchor_loop(node.core_r).rotate([0.0, 0.0, att_ang]))
            elif att_type == "chain_eyelet":
                parts.append(build_chain_eyelet_lug(node.core_r).rotate([0.0, 0.0, att_ang]))

        for nbr_idx, edge in adj[node.idx]:
            nbr = graph.nodes[nbr_idx]
            dx, dy = nbr.x - node.x, nbr.y - node.y
            ang_deg = math.degrees(math.atan2(dy, dx))
            u_mid = 0.5 * math.hypot(dx, dy)
            parts.append(build_horizontal_petal(u_mid, node.core_r, spec).rotate([0.0, 0.0, ang_deg]))

        ch_m = m3d.Manifold.compose(parts) + m3d.Manifold()
        ch_path = piece_dir / f"hub_{node.idx:02d}_ch.stl"
        export_manifold_stl(ch_m, ch_path)

        tp_path_str = None
        if top is not None:
            tp_path = piece_dir / f"hub_{node.idx:02d}_tp.stl"
            export_manifold_stl(top, tp_path)
            tp_path_str = str(tp_path)

        hub_files.append({"ch": str(ch_path), "tp": tp_path_str})

    return {"bridge": str(bridge_path), "hubs": hub_files}


def build_choker_neck_poses(choker_graph: MailleGraph, mannequin: MannequinSurface, is_xl: bool) -> Dict:
    """Wrap the 7-link articulated Gothic Collar-Choker smoothly around the front of the mannequin's neck!"""
    z_neck = 358.0 if is_xl else 356.0
    r_neck = (57.0 if is_xl else 53.0) + 3.0
    y_center = 16.0  # Matches build_female_bust_mannequins.py neck posterior offset!

    pts = []
    rots = []
    # 7 links span -78° .. +78° around the anterior neck cylinder (theta=0 is straight front -Y!)
    n_links = len(choker_graph.nodes)
    step_deg = 25.0 if is_xl else 26.5
    hub_normals = []
    for i in range(n_links):
        k = i - (n_links - 1) / 2.0
        th = math.radians(k * step_deg)
        x = r_neck * math.sin(th)
        y = y_center - r_neck * math.cos(th)
        z = z_neck + 2.2 * (k * k) * 0.45  # Subtle collar scoop
        pts.append([x, y, z])
        z_ax = np.array([math.sin(th), -math.cos(th), 0.0])  # Outward radial normal!
        y_ax = np.array([0.0, 0.0, 1.0])                     # Up along neck!
        x_ax = np.cross(y_ax, z_ax)                          # Tangent left-to-right!
        hub_normals.append(z_ax)
        rots.append(np.column_stack([x_ax, y_ax, z_ax]).tolist())

    pts_arr = np.array(pts)
    bridges = []
    for e in choker_graph.edges:
        pa, pb = pts_arr[e.a], pts_arr[e.b]
        mid = 0.5 * (pa + pb)
        x_b = pb - pa
        x_b /= max(1e-9, float(np.linalg.norm(x_b)))
        z_b = hub_normals[e.a] + hub_normals[e.b]
        z_b -= np.dot(z_b, x_b) * x_b
        z_b /= max(1e-9, float(np.linalg.norm(z_b)))
        y_b = np.cross(z_b, x_b)
        bridges.append({"pos": mid.tolist(), "rot": np.column_stack([x_b, y_b, z_b]).tolist()})

    return {"hub_pos": pts, "hub_rot": rots, "bridge_poses": bridges}


def main() -> None:
    man_std = MannequinSurface(MANNEQUIN_DIR / "Female_Bust_Mannequin_Std_mm.stl")
    man_xl = MannequinSurface(MANNEQUIN_DIR / "Female_Bust_Mannequin_XL_mm.stl")

    # Export rigid choker pieces (reused across all Cathedral Siren kits!)
    choker_g = generate_gothic_choker("cathedral")
    choker_pieces = export_local_rigid_pieces(choker_g, MailleSpec(), SIM_OUT / "pieces_choker_cathedral")

    scenarios = [
        ("flat_std",   "cathedral_siren", "std", False, False, man_std),
        ("cupped_std", "cathedral_siren", "std", False, True,  man_std),
        ("flat_xl",    "cathedral_siren", "xl",  True,  False, man_xl),
        ("cupped_xl",  "cathedral_siren", "xl",  True,  True,  man_xl),
    ]

    all_data = {
        "choker_pieces": choker_pieces,
        "scenarios": {},
    }

    print("=== RUNNING FULL LEFT+RIGHT RIGID-LINK MANNEQUIN SIMULATIONS ===")
    for sc_key, design, size, is_xl, is_cupped, man in scenarios:
        sc_entry = {
            "mannequin": str(man.path),
            "is_xl": is_xl,
            "is_cupped": is_cupped,
            "choker_pose": build_choker_neck_poses(choker_g, man, is_xl),
            "cups": {},
        }
        for side in ("left", "right"):
            if is_cupped:
                g, fr, dp, lmk = generate_cupped_halter(design, cup_side=side, size=size)
                spec = CUPPED_SPEC
                sc_c, sc_e = 3.0, 1.6
            else:
                g, fr = generate_triangle_cup(design, cup_side=side, pitch=29.0, size=size)
                spec = MailleSpec()
                dp = None
                ap = next(nd.idx for nd in g.nodes if nd.role == "cathedral_hero")
                nf = [nd.idx for nd in g.nodes if nd.idx not in set(fr)]
                if side == "left":
                    st_i = max(nf, key=lambda i: g.nodes[i].x - g.nodes[i].y * 0.2)
                    ou_i = min(nf, key=lambda i: g.nodes[i].x + g.nodes[i].y * 0.2)
                else:
                    st_i = min(nf, key=lambda i: g.nodes[i].x + g.nodes[i].y * 0.2)
                    ou_i = max(nf, key=lambda i: g.nodes[i].x - g.nodes[i].y * 0.2)
                lmk = {"apex": ap, "neck": 0, "sternum": st_i, "outer": ou_i}
                sc_c, sc_e = 2.15, 1.15

            pose = solve_cup_rigid_pose(
                g, man, cup_side=side, is_xl=is_xl,
                apex_idx=lmk["apex"], neck_idx=lmk["neck"],
                sternum_idx=lmk["sternum"], outer_idx=lmk["outer"],
                dart_pairs=dp, fringe_indices=fr,
                slack_compress=sc_c, slack_extend=sc_e,
            )
            pieces = export_local_rigid_pieces(g, spec, SIM_OUT / f"pieces_{sc_key}_{side}")
            sc_entry["cups"][side] = {"pose": pose, "pieces": pieces}

            if side == "left":
                m = pose["metrics"]
                print(
                    f"[{sc_key:10s}] | MeanGape={m['mean_gape_mm']:4.2f}mm | P90={m['p90_gape_mm']:4.2f}mm | "
                    f"MaxGape={m['max_gape_mm']:5.2f}mm | UnderbustMax={m['underbust_max_gape_mm']:5.2f}mm | "
                    f"LinkErr={m['max_link_err_mm']:.3f}mm"
                )

        # Compute Front Sternum Clasp exact 3D pose bridging Left Cup sternum <-> Right Cup sternum!
        pL = np.array(sc_entry["cups"]["left"]["pose"]["sternum_pos"])
        pR = np.array(sc_entry["cups"]["right"]["pose"]["sternum_pos"])
        nL = np.array(sc_entry["cups"]["left"]["pose"]["sternum_normal"])
        nR = np.array(sc_entry["cups"]["right"]["pose"]["sternum_normal"])
        mid_cl = 0.5 * (pL + pR)
        x_cl = pR - pL
        x_cl /= max(1e-9, float(np.linalg.norm(x_cl)))
        z_cl = nL + nR
        z_cl -= np.dot(z_cl, x_cl) * x_cl
        z_cl /= max(1e-9, float(np.linalg.norm(z_cl)))
        y_cl = np.cross(z_cl, x_cl)
        sc_entry["clasp_pose"] = {
            "pos": (mid_cl + 1.55 * z_cl).tolist(),
            "rot": np.column_stack([x_cl, y_cl, z_cl]).tolist(),
        }
        all_data["scenarios"][sc_key] = sc_entry

    out_json = SIM_OUT / "mannequin_rigid_poses.json"
    out_json.write_text(json.dumps(all_data, indent=2), encoding="utf-8")
    print(f"\nSaved complete rigid-piece poses & local STLs -> {out_json}")


if __name__ == "__main__":
    main()
