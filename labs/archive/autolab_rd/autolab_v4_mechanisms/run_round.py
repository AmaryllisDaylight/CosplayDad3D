#!/usr/bin/env python3
"""
AutoLab V4 Mechanisms — Build, Kinematic QA, STL Export & GPU-Locked Render Runner (`run_round.py`)
===================================================================================================
Usage:
    python labs/active/autolab_v4_mechanisms/run_round.py --prop M1_Lantern --round R1 --tier 1
    python labs/active/autolab_v4_mechanisms/run_round.py --all --round R1 --tier 1
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from cosplaydad.cad.parts import mechanisms as mech
from cosplaydad.config import find_drive_root

import build_m1_lantern as m1
import build_m2_astrolabe as m2
import build_m3_gauntlet as m3
import mech_render as mr

SUITE_ROOT = find_drive_root() / "06_Parametric_Suites" / "16_AutoLab_V4_Mechanisms"
BUILDERS = {
    "M1_Lantern": m1.build_m1_lantern,
    "M2_Astrolabe": m2.build_m2_astrolabe,
    "M3_Gauntlet": m3.build_m3_gauntlet,
}

# Tailored studio camera azimuth/elevation angles per prop so ALL moving features shine!
CAM_PROFILES = {
    "M1_Lantern": {
        "closed":   {"az": -24.0, "el": 10.0, "margin": 0.98, "ember": True},
        "open":     {"az":  30.0, "el": 10.0, "margin": 0.98, "ember": True},
        "clay":     {"az":  30.0, "el": 11.0, "margin": 0.98, "ember": False},
        "exploded": {"az":  24.0, "el": 14.0, "margin": 0.88, "ember": False},
        "cutaway":  {"az":   0.0, "el":  0.0, "margin": 1.04, "ember": False, "ortho": True},
    },
    "M2_Astrolabe": {
        "closed":   {"az": -20.0, "el": 48.0, "margin": 0.98, "ember": False},
        "open":     {"az": -11.0, "el": 15.0, "margin": 0.98, "ember": False},
        "clay":     {"az":  18.0, "el": 14.0, "margin": 0.98, "ember": False},
        "exploded": {"az": -54.0, "el": 16.0, "margin": 0.86, "ember": False},
        "cutaway":  {"az":   0.0, "el":  0.0, "margin": 1.04, "ember": False, "ortho": True},
    },
    "M3_Gauntlet": {
        "closed":   {"az": -144.0, "el": 38.0, "margin": 0.80, "ember": False},
        "open":     {"az": -146.0, "el": 38.0, "margin": 0.80, "ember": False},
        "clay":     {"az": -146.0, "el": 38.0, "margin": 0.80, "ember": False},
        "exploded": {"az": -132.0, "el": 24.0, "margin": 0.70, "ember": False},
        "cutaway":  {"az":   90.0, "el":  0.0, "margin": 1.04, "ember": False, "ortho": True},
    },
}


def _export_exact_cutaway_manifest(
    bodies: List[mech.SubBodySpec],
    accents: List[Dict[str, Any]],
    pose: mech.KinematicPose,
    cut_plane: Dict[str, Any],
    out_dir: Path,
    scene_name: str,
) -> Path:
    """
    EXACT `manifold3d` BOOLEAN CROSS-SECTION SLICER + SOLID TERRACOTTA WALL CAP GENERATOR!
    100% immune to Blender Exact Boolean failures on complex meshes:
      - Slices requested `parts` cleanly with an exact oriented `manifold3d` half-space box.
      - Intersects each sliced mesh with a `0.26 mm` section-plane slab and exports it with `material='cut_cap'`
        so EVERY sliced wall, hollow cavity, bayonet collar, azimuth spindle & hinge bore glows unmistakably in terracotta!
    """
    import manifold3d as mf
    import numpy as np

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    n_vec = np.asarray(cut_plane["normal"], dtype=np.float64)
    n_vec = n_vec / max(1e-9, float(np.linalg.norm(n_vec)))
    orig = np.asarray(cut_plane["origin"], dtype=np.float64)

    # Build orthonormal frame with local +Z = n_vec
    ref = np.array([0.0, 0.0, 1.0]) if abs(n_vec[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u_vec = np.cross(ref, n_vec)
    u_vec /= float(np.linalg.norm(u_vec))
    v_vec = np.cross(n_vec, u_vec)
    T_plane = np.eye(4, dtype=np.float64)
    T_plane[:3, 0] = u_vec
    T_plane[:3, 1] = v_vec
    T_plane[:3, 2] = n_vec
    T_plane[:3, 3] = orig

    # Half-space cutter removes local z > 0 (side facing +normal / camera!)
    half_box = mech.apply_mat4(mf.Manifold.cube([1400.0, 1400.0, 700.0], center=True).translate([0.0, 0.0, 350.0]), T_plane)
    # Optional rear depth clip slab (`clip_depth_mm`) removes cluttered distant background geometry behind zoomed macro cutaways!
    clip_depth = cut_plane.get("clip_depth_mm")
    back_box = (
        mech.apply_mat4(mf.Manifold.cube([1400.0, 1400.0, 700.0], center=True).translate([0.0, 0.0, -float(clip_depth) - 350.0]), T_plane)
        if clip_depth is not None
        else None
    )
    # Thin 0.28 mm section wall-cap slab sitting strictly on the exposed cut plane (`z in [-0.26, +0.02]`)!
    cap_slab = mech.apply_mat4(mf.Manifold.cube([1400.0, 1400.0, 0.28], center=True).translate([0.0, 0.0, -0.12]), T_plane)

    cut_targets = set(cut_plane.get("parts", []))
    hide_names = set(cut_plane.get("hide_parts", []))
    hide_prefixes = tuple(cut_plane.get("hide_prefixes", []))
    role_overrides = dict(cut_plane.get("role_overrides", {}))
    entries = []

    def _emit(name: str, m_world: mf.Manifold, material: str, role: str):
        if (name in hide_names) or (hide_prefixes and any(name.startswith(p) for p in hide_prefixes)):
            return
        eff_role = role_overrides.get(name, role)
        if (not cut_targets) or (name in cut_targets):
            sliced = m_world - half_box
            if back_box is not None and not sliced.is_empty():
                sliced = sliced - back_box
            if not sliced.is_empty():
                sp = out_dir / f"{scene_name}__{name}.stl"
                mech.write_binary_stl(sliced, sp)
                entries.append({"name": name, "stl": str(sp), "material": material, "role": eff_role})
            cap = m_world ^ cap_slab
            if not cap.is_empty() and cap.num_tri() > 0:
                cp = out_dir / f"{scene_name}__{name}__CAP.stl"
                mech.write_binary_stl(cap, cp)
                # Role-coded cutaway section cap so mating bodies always contrast crisply (Terracotta vs Cobalt/Navy Blue vs Gold vs Emerald)!
                if eff_role == "static":
                    cap_mat = "cut_cap_static"
                elif eff_role == "moving":
                    cap_mat = "cut_cap_moving"
                elif eff_role == "moving_alt":
                    cap_mat = "cut_cap_moving_alt"
                elif eff_role == "moving_teal":
                    cap_mat = "cut_cap_moving_teal"
                elif eff_role in ("diffuser", "core", "brass"):
                    cap_mat = "cut_cap_core"
                elif eff_role in ("pin", "jewel", "fastener"):
                    cap_mat = "cut_cap_pin"
                else:
                    cap_mat = "cut_cap_static"
                entries.append({"name": f"{name}__CAP", "stl": str(cp), "material": cap_mat, "role": cap_mat})
        else:
            m_keep = (m_world - back_box) if (back_box is not None) else m_world
            if not m_keep.is_empty():
                sp = out_dir / f"{scene_name}__{name}.stl"
                mech.write_binary_stl(m_keep, sp)
                entries.append({"name": name, "stl": str(sp), "material": material, "role": eff_role})

    for b in bodies:
        T = pose.transforms.get(b.name)
        _emit(b.name, mech.apply_mat4(b.manifold, T), b.material, b.role)
    for acc in accents:
        if acc.get("cutaway_skip", False):
            continue
        parent = acc.get("parent_body", "")
        T = pose.transforms.get(parent)
        _emit(f"acc_{acc['name']}", mech.apply_mat4(acc["manifold"], T), acc["material"], acc.get("role", "static"))

    mp = out_dir / f"{scene_name}_manifest.json"
    mp.write_text(json.dumps({"scene_name": scene_name, "pose_name": pose.name, "description": pose.description, "parts": entries}, indent=2), encoding="utf-8")
    return mp


def _export_manifest_with_accents(
    bodies: List[mech.SubBodySpec],
    accents: List[Dict[str, Any]],
    pose: mech.KinematicPose,
    out_dir: Path,
    scene_name: str,
) -> Path:
    """Export physical QA-verified sub-bodies PLUS rigidly parented multi-material AMS render accents."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    for b in bodies:
        T = pose.transforms.get(b.name)
        stl_p = out_dir / f"{scene_name}__{b.name}.stl"
        mech.write_binary_stl(mech.apply_mat4(b.manifold, T), stl_p)
        entries.append({"name": b.name, "stl": str(stl_p), "material": b.material, "role": b.role})
    for acc in accents:
        parent = acc.get("parent_body", "")
        T = pose.transforms.get(parent)
        stl_p = out_dir / f"{scene_name}__acc_{acc['name']}.stl"
        mech.write_binary_stl(mech.apply_mat4(acc["manifold"], T), stl_p)
        entries.append({
            "name": f"acc_{acc['name']}",
            "stl": str(stl_p),
            "material": acc["material"],
            "role": acc.get("role", "static"),
            "hero_skip": bool(acc.get("hero_skip", False)),
            "clay_skip": bool(acc.get("clay_skip", False)),
            "exploded_skip": bool(acc.get("exploded_skip", False)),
        })
    mp = out_dir / f"{scene_name}_manifest.json"
    mp.write_text(json.dumps({"scene_name": scene_name, "pose_name": pose.name, "description": pose.description, "parts": entries}, indent=2), encoding="utf-8")
    return mp


def prepare_prop_round(
    prop_id: str,
    round_id: str,
    tier: int,
    samples: int = 36,
    panel_px: int = 640,
    run_qa: bool = True,
    qa_samples: int = 2000,
    include_cutaway: bool = True,
) -> Dict[str, Any]:
    t0 = time.time()
    spec = BUILDERS[prop_id](tier=tier)
    tag = f"{prop_id}_{round_id}"
    stl_dir = SUITE_ROOT / "02_STLs" / tag
    ren_dir = SUITE_ROOT / "01_Renders" / tag
    stl_dir.mkdir(parents=True, exist_ok=True)
    ren_dir.mkdir(parents=True, exist_ok=True)

    # 1. Automated Multi-Pose Kinematic Clearance & Watertightness QA Gate
    qa_report = None
    if run_qa:
        print(f"\n=== [{tag}] Running Kinematic Clearance & Collision QA (tier={tier}) ===")
        qa_report = mech.audit_kinematic_assembly(
            spec["bodies"],
            spec["poses"],
            spec["clearances"],
            n_gap_samples=qa_samples,
            print_summary=True,
        )
        (stl_dir / f"{tag}_qa.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")

    # 2. Export Closed, Open, and Exploded pose STL manifests (with AMS multi-material accents when present!)
    pose_by_name = {p.name: p for p in spec["poses"]}
    accents = spec.get("render_accents", [])
    open_pose_key = spec.get("hero_open_pose", "open")
    mf_closed = _export_manifest_with_accents(spec["bodies"], accents, pose_by_name["closed"], stl_dir / "closed", f"{tag}_closed")
    mf_open = _export_manifest_with_accents(spec["bodies"], accents, pose_by_name[open_pose_key], stl_dir / "open", f"{tag}_open")
    mf_exp = _export_manifest_with_accents(spec["bodies"], accents, spec["exploded_pose"], stl_dir / "exploded", f"{tag}_exploded")

    # 3. Queue GPU-locked Cycles render jobs
    cp = CAM_PROFILES[prop_id]
    p_closed = ren_dir / f"{tag}_p1_closed_hero.png"
    p_open = ren_dir / f"{tag}_p2_open_hero.png"
    p_clay = ren_dir / f"{tag}_p3_open_clay.png"
    p_exp = ren_dir / f"{tag}_p4_exploded_clay.png"

    jobs: List[Dict[str, Any]] = [
        {
            "prop_id": prop_id,
            "manifest": str(mf_closed),
            "out_png": str(p_closed),
            "width": panel_px,
            "height": panel_px,
            "samples": samples,
            "az_deg": cp["closed"]["az"],
            "el_deg": cp["closed"]["el"],
            "mode": "hero",
            "margin": cp["closed"]["margin"],
            "show_plinth": (prop_id != "M3_Gauntlet"),
            "ember_light": cp["closed"]["ember"],
            "ember_pos": spec["ember_pos"],
        },
        {
            "prop_id": prop_id,
            "manifest": str(mf_open),
            "out_png": str(p_open),
            "width": panel_px,
            "height": panel_px,
            "samples": samples,
            "az_deg": cp["open"]["az"],
            "el_deg": cp["open"]["el"],
            "mode": "hero",
            "margin": cp["open"]["margin"],
            "show_plinth": (prop_id != "M3_Gauntlet"),
            "ember_light": cp["open"]["ember"],
            "ember_pos": spec["ember_pos"],
        },
        {
            "prop_id": prop_id,
            "manifest": str(mf_open),
            "out_png": str(p_clay),
            "width": panel_px,
            "height": panel_px,
            "samples": max(28, samples - 6),
            "az_deg": cp["clay"]["az"],
            "el_deg": cp["clay"]["el"],
            "mode": "clay",
            "margin": cp["clay"]["margin"],
        },
        {
            "prop_id": prop_id,
            "manifest": str(mf_exp),
            "out_png": str(p_exp),
            "width": panel_px,
            "height": int(panel_px * 0.58),
            "samples": max(28, samples - 6),
            "az_deg": cp["exploded"]["az"],
            "el_deg": cp["exploded"]["el"],
            "mode": "exploded_clay",
            "color_by_part": True,
            "margin": cp["exploded"]["margin"],
        },
    ]

    p_cut = None
    p_cut_detail = None
    p_cut_detail_2 = None
    p_cut_detail_3 = None
    if include_cutaway:
        cut_dir = SUITE_ROOT / "04_Cutaways"
        cut_dir.mkdir(parents=True, exist_ok=True)
        p_cut = cut_dir / f"{tag}_cutaway_macro.png"
        cut_pose_key = spec.get("cutaway_pose", "closed")
        mf_cut = _export_exact_cutaway_manifest(
            spec["bodies"], accents, pose_by_name[cut_pose_key], spec["cut_plane"], stl_dir / "cutaway", f"{tag}_cutaway"
        )
        jobs.append({
            "prop_id": prop_id,
            "manifest": str(mf_cut),
            "out_png": str(p_cut),
            "width": int(panel_px * 0.72),
            "height": int(panel_px * 0.64),
            "samples": max(28, samples - 4),
            "az_deg": cp["cutaway"]["az"],
            "el_deg": cp["cutaway"]["el"],
            "mode": "cutaway_clay",
            "color_by_part": True,
            "margin": cp["cutaway"]["margin"],
            "ortho": bool(cp["cutaway"].get("ortho", True)),
            "focus_box": spec["hinge_focus_box"],
        })
        if spec.get("detail_cut_plane") is not None:
            p_cut_detail = cut_dir / f"{tag}_cutaway_detail.png"
            dcp = spec["detail_cut_plane"]
            d_pose = pose_by_name[dcp.get("pose", cut_pose_key)]
            mf_det = _export_exact_cutaway_manifest(
                spec["bodies"], accents, d_pose, dcp, stl_dir / "cutaway_detail", f"{tag}_cutaway_detail"
            )
            jobs.append({
                "prop_id": prop_id,
                "manifest": str(mf_det),
                "out_png": str(p_cut_detail),
                "width": int(panel_px * 0.72),
                "height": int(panel_px * 0.44),
                "samples": max(28, samples - 4),
                "az_deg": float(dcp.get("az_deg", cp["cutaway"]["az"])),
                "el_deg": float(dcp.get("el_deg", 0.0)),
                "mode": "cutaway_clay",
                "color_by_part": True,
                "margin": float(dcp.get("margin", 1.06)),
                "ortho": True,
                "focus_box": dcp["focus_box"],
            })
        if spec.get("detail_cut_plane_2") is not None:
            p_cut_detail_2 = cut_dir / f"{tag}_cutaway_detail_2.png"
            dcp2 = spec["detail_cut_plane_2"]
            d_pose2 = pose_by_name[dcp2.get("pose", cut_pose_key)]
            mf_det2 = _export_exact_cutaway_manifest(
                spec["bodies"], accents, d_pose2, dcp2, stl_dir / "cutaway_detail_2", f"{tag}_cutaway_detail_2"
            )
            jobs.append({
                "prop_id": prop_id,
                "manifest": str(mf_det2),
                "out_png": str(p_cut_detail_2),
                "width": int(panel_px * 0.72),
                "height": int(panel_px * 0.40),
                "samples": max(28, samples - 4),
                "az_deg": float(dcp2.get("az_deg", cp["cutaway"]["az"])),
                "el_deg": float(dcp2.get("el_deg", 0.0)),
                "mode": "cutaway_clay",
                "color_by_part": True,
                "margin": float(dcp2.get("margin", 1.06)),
                "ortho": True,
                "focus_box": dcp2["focus_box"],
            })
        if spec.get("detail_cut_plane_3") is not None:
            p_cut_detail_3 = cut_dir / f"{tag}_cutaway_detail_3.png"
            dcp3 = spec["detail_cut_plane_3"]
            d_pose3 = pose_by_name[dcp3.get("pose", cut_pose_key)]
            mf_det3 = _export_exact_cutaway_manifest(
                spec["bodies"], accents, d_pose3, dcp3, stl_dir / "cutaway_detail_3", f"{tag}_cutaway_detail_3"
            )
            jobs.append({
                "prop_id": prop_id,
                "manifest": str(mf_det3),
                "out_png": str(p_cut_detail_3),
                "width": int(panel_px * 0.56),
                "height": int(panel_px * 0.44),
                "samples": max(28, samples - 4),
                "az_deg": float(dcp3.get("az_deg", cp["cutaway"]["az"])),
                "el_deg": float(dcp3.get("el_deg", 0.0)),
                "mode": "cutaway_clay",
                "color_by_part": True,
                "margin": float(dcp3.get("margin", 1.06)),
                "ortho": True,
                "focus_box": dcp3["focus_box"],
            })

    return {
        "prop_id": prop_id,
        "round_id": round_id,
        "tier": tier,
        "tag": tag,
        "title": spec["title"],
        "qa": qa_report,
        "jobs": jobs,
        "panels": {
            "closed_hero": str(p_closed),
            "open_hero": str(p_open),
            "open_clay": str(p_clay),
            "exploded_clay": str(p_exp),
            "cutaway_macro": str(p_cut) if p_cut else None,
            "cutaway_detail": str(p_cut_detail) if p_cut_detail else None,
            "cutaway_detail_2": str(p_cut_detail_2) if p_cut_detail_2 else None,
            "cutaway_detail_3": str(p_cut_detail_3) if p_cut_detail_3 else None,
        },
        "audit_sheet": str(ren_dir / f"{tag}_audit_4panel.jpg"),
        "build_s": round(time.time() - t0, 2),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prop", choices=sorted(BUILDERS.keys()))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--round", required=True)
    ap.add_argument("--tier", type=int, default=1)
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--panel-px", type=int, default=640)
    ap.add_argument("--skip-qa", action="store_true")
    ap.add_argument("--no-cutaway", action="store_true")
    ap.add_argument("--qa-samples", type=int, default=2000)
    args = ap.parse_args()

    prop_ids = sorted(BUILDERS.keys()) if args.all else [args.prop]
    if not prop_ids or prop_ids == [None]:
        ap.error("Specify --prop or --all")

    metas = []
    all_jobs: List[Dict[str, Any]] = []
    for pid in prop_ids:
        m = prepare_prop_round(
            pid,
            args.round,
            tier=args.tier,
            samples=args.samples,
            panel_px=args.panel_px,
            run_qa=(not args.skip_qa),
            qa_samples=args.qa_samples,
            include_cutaway=(not args.no_cutaway),
        )
        metas.append(m)
        all_jobs.extend(m["jobs"])

    print(f"\n[RENDER] Executing {len(all_jobs)} GPU-locked Blender Cycles panels in ONE batch...")
    t_ren = time.time()
    mr.render_manifest_batch(all_jobs)
    print(f"[RENDER] Done in {time.time() - t_ren:.1f}s")

    for m in metas:
        labels = [
            "1. CLOSED / NEUTRAL HERO",
            "2. OPEN / CURLED ARTICULATED HERO" if m["prop_id"] == "M3_Gauntlet" else "2. OPEN / ARTICULATED HERO",
            "3. HONEST MATTE CLAY",
            "4. EXPLODED MECHANISM CLAY",
        ]
        p_paths = [
            Path(m["panels"]["closed_hero"]),
            Path(m["panels"]["open_hero"]),
            Path(m["panels"]["open_clay"]),
            Path(m["panels"]["exploded_clay"]),
        ]
        mr.compose_4panel_sheet(
            p_paths,
            labels,
            Path(m["audit_sheet"]),
            title=f"{m['prop_id']} — {m['title']} ({m['round_id']}, tier={m['tier']})",
            panel_w=args.panel_px,
            panel_h=args.panel_px,
        )
        out_meta = SUITE_ROOT / "01_Renders" / m["tag"] / f"{m['tag']}_meta.json"
        out_meta.write_text(json.dumps(m, indent=2), encoding="utf-8")
        qa_ok = m["qa"]["qa_pass"] if m["qa"] else "skipped"
        print(f"[DONE] {m['tag']} | QA={qa_ok} | Sheet={m['audit_sheet']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
