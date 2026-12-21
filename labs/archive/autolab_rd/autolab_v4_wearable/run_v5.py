#!/usr/bin/env python3
"""
AutoLab V5 — Wearable Anatomical Armor Orchestrator (`run_v5.py`)
=================================================================
End-to-end zero-Tripo V5 pipeline for `[H1, P1, M1]`:
  1. Builds dual-material `manifold3d` parts (primary shell + 3D Bezier/conformal trim)
  2. Exports individual part STLs + verified in-RAM cutaway STL (plus `UpperBody` cutaway)
  3. Runs GPU-locked `v5_blender_sculpt_and_render.py` (`%TEMP%\cd3d_blender_gpu.lock`,
     `<= 44 spp`): targeted exterior-only Blender sculpt (`inner bore 100% frozen!`),
     multi-material `.glb` export, AND 7 studio/clay/fit/cutaway/inner renders!
  4. Re-fuses sculpted primary shell + trim into final `*_V5_R<N>_Watertight_mm.stl`,
     runs full real-mannequin ergonomics QA (`wearable_armor.audit_wearable_fit`),
     packages aligned multi-material `*_V5_R<N>_MultiMat.3mf`, AND composes Audit,
     strictly unlabeled Blind Jury, and optional Blind Shuffled A/B vs V4 Champions!
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import manifold3d as mf
import numpy as np
import trimesh

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

_LAB = Path(__file__).resolve().parent
if str(_LAB) not in sys.path:
    sys.path.insert(0, str(_LAB))

from cosplaydad.cad.parts import wearable_armor as wa
from cosplaydad.config import find_drive_root, find_mannequins_dir
import gpu_render as gr
import v5_blender_sculpt_and_render as v5b
import v5_dwarven_barbute as mod_h1
import v5_elven_halfmask as mod_m1
import v5_gothic_pauldron as mod_p1
import v5_primitives as vp

V5_BUILDERS = {
    "H1": (mod_h1.build_v5_dwarven_barbute, "H1_Dwarven_Barbute_Concept.jpg", 2.8, 3.0, "R5"),
    "P1": (mod_p1.build_v5_gothic_pauldron, "P1_Gothic_Pauldron_Concept.jpg", 2.8, 3.0, "R10"),
    "M1": (mod_m1.build_v5_elven_halfmask, "M1_Elven_HalfMask_Concept.jpg", 2.8, 2.5, "R8"),
}


def get_drive_base() -> Path:
    base = find_drive_root() / "06_Parametric_Suites" / "14_AutoLab_V4_Wearable_Armor"
    for sub in ("00_Concepts", "01_Rounds", "02_Champions_V5", "03_Reports_V5"):
        (base / sub).mkdir(parents=True, exist_ok=True)
    return base


def _load_stl_as_manifold(stl_path: Path) -> Optional[mf.Manifold]:
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    if tm.is_empty:
        return None
    m = wa._ensure_positive_manifold(
        np.asarray(tm.vertices, dtype=np.float64),
        np.asarray(tm.faces, dtype=np.uint32),
    )
    if m.status() == mf.Error.NoError and m.volume() > 0.0:
        return m
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--pieces", nargs="+", default=["H1", "P1", "M1"])
    ap.add_argument("--samples", type=int, default=38)
    ap.add_argument("--compare-v4", action="store_true", help="Also generate blind shuffled A/B sheets vs V4 Champions")
    ap.add_argument("--compare-prev", type=int, default=0, help="Generate blind shuffled A/B vs V5_R<K>")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--skip-blender", action="store_true", help="Reuse already-rendered PNGs/sculpted STLs on disk")
    args = ap.parse_args()

    base = get_drive_base()
    md = find_mannequins_dir()
    rtag = f"V5_R{args.round}"
    rdir = base / "01_Rounds" / rtag
    rdir.mkdir(parents=True, exist_ok=True)

    render_jobs: List[Dict[str, Any]] = []
    built_records: List[Dict[str, Any]] = []

    for pid in args.pieces:
        builder, concept_name, min_wall, min_clr, v4_champ_r = V5_BUILDERS[pid]
        t0 = time.time()
        print(f"\n=== Building {pid} {rtag} (Multi-Material + V5 3D Primitives) ===", flush=True)
        parts_dict, meta = builder(round_level=args.round)
        dt_build = time.time() - t0

        # Verify fused pre-sculpt assembly connectivity!
        fused_pre = wa._batch_union(list(parts_dict.values()))
        comps = fused_pre.decompose()
        vols = sorted([c.volume() for c in comps], reverse=True)
        print(
            f"[{pid} {rtag}] CAD built in {dt_build:.1f}s | pre-sculpt comps={len(comps)} "
            f"main_vol={vols[0]:.0f}mm3 ({100.0 * vols[0] / max(1e-6, sum(vols)):.2f}%) "
            f"genus={meta['genus']}",
            flush=True,
        )

        # Export individual multi-material part STLs (for Blender sculpt + .glb + .3mf)
        pref = rdir / f"{meta['name']}_{rtag}"
        job_parts: List[Dict[str, Any]] = []
        part_stl_map: Dict[str, Path] = {}
        for ps in meta["part_specs"]:
            k = ps["key"]
            p_stl = Path(f"{pref}_part_{k}.stl")
            wa.export_binary_stl_from_manifold(parts_dict[k], p_stl, keep_largest_island=False, max_tris=220_000)
            sculpt_out = str(Path(f"{pref}_part_{k}_sculpted.stl")) if ps.get("sculpt") else None
            part_stl_map[k] = Path(sculpt_out) if sculpt_out else p_stl
            job_parts.append({
                "key": k,
                "name": ps["name"],
                "stl": str(p_stl),
                "sculpt": ps.get("sculpt"),
                "sculpt_out_stl": sculpt_out,
                "material": ps["material"],
                "crease_deg": ps.get("crease_deg", 32.0),
                "hex": ps["hex"],
            })

        # Export clean in-RAM cutaway STL (guaranteed crisp even when float32 STL has micro edges!)
        cut_path = Path(f"{pref}_cutaway.stl")
        wa.export_mannequin_cutaway_stl(
            Path(f"{pref}_Watertight_mm.stl"),
            cut_path,
            axis=meta["cutaway_axis"],
            cut_pos=meta["cutaway_pos"],
            keep_side=meta["cutaway_keep"],
            manifold_override=fused_pre,
        )

        mann_stl = md / wa.MANNEQUIN_FILES[meta["mannequin"]]
        cut_mann_stl = None
        if meta.get("cutaway_slice_mannequin"):
            cut_mann_path = Path(f"{pref}_mannequin_cutaway.stl")
            wa.export_mannequin_cutaway_stl(
                mann_stl, cut_mann_path, axis=meta["cutaway_axis"], cut_pos=meta["cutaway_pos"], keep_side=meta["cutaway_keep"]
            )
            cut_mann_stl = str(cut_mann_path)

        glb_out = Path(f"{pref}_MultiMat.glb")
        job = {
            "pid": pid,
            "name": meta["name"],
            "concept": str(base / "00_Concepts" / concept_name),
            "v4_champ_r": v4_champ_r,
            "parts": job_parts,
            "glb_out": str(glb_out),
            "cutaway_stl": str(cut_path),
            "mannequin_stl": str(mann_stl),
            "cutaway_mannequin_stl": cut_mann_stl,
            "out_prefix": str(pref),
            "center": meta["center"],
            "extent": meta["extent"],
            "front_az": meta.get("front_az", 0.0),
            "hero_34_az": meta.get("hero_34_az", -34.0),
            "cutaway_cam_az": meta.get("cutaway_cam_az", -90.0),
            "cutaway_cam_el": meta.get("cutaway_cam_el", 5.0),
            "fit_inner_az": meta.get("fit_inner_az", 180.0),
            "fit_inner_el": meta.get("fit_inner_el", -24.0),
            "view_size": [620, 620],
        }
        render_jobs.append(job)
        built_records.append({
            "pid": pid,
            "meta": meta,
            "parts_dict": parts_dict,
            "fused_pre": fused_pre,
            "pref": pref,
            "job": job,
            "min_wall": min_wall,
            "min_clr": min_clr,
            "dt_build": dt_build,
            "part_stl_map": part_stl_map,
        })

    # Step 2: Run GPU-Locked Targeted Blender Sculpt + Multi-Mat GLB Export + 7-View OPTIX Renders!
    if not args.no_render and not args.skip_blender and render_jobs:
        v5b.run_v5_blender_batch(render_jobs, samples=args.samples)

    # Step 3: Fuse Sculpted Primary Shell + Trim -> Final Watertight STL + `.3mf` + Strict Mannequin QA!
    for rec in built_records:
        pid = rec["pid"]
        meta = rec["meta"]
        pref = rec["pref"]
        job = rec["job"]

        # Re-import sculpted primary STL cleanly into Manifold for final watertight fused STL!
        final_manifolds: List[mf.Manifold] = []
        used_sculpt = False
        for ps in meta["part_specs"]:
            k = ps["key"]
            sp = rec["part_stl_map"][k]
            if ps.get("sculpt") and sp.is_file():
                ms = _load_stl_as_manifold(sp)
                if ms is not None:
                    final_manifolds.append(ms)
                    used_sculpt = True
                else:
                    print(f"[WARN {pid}] Sculpted STL {sp.name} non-manifold; falling back to CAD base manifold", flush=True)
                    final_manifolds.append(rec["parts_dict"][k])
            else:
                final_manifolds.append(rec["parts_dict"][k])

        fused_final = wa._batch_union(final_manifolds)
        stl_final = Path(f"{pref}_Watertight_mm.stl")
        wa.export_binary_stl_from_manifold(fused_final, stl_final, keep_largest_island=True, max_tris=340_000)

        # Export aligned Multi-Material `.3mf` using final sculpted primary + trim STLs!
        mf3_parts = []
        for ps in meta["part_specs"]:
            k = ps["key"]
            p_stl = rec["part_stl_map"][k]
            if not p_stl.is_file():
                p_stl = Path(f"{pref}_part_{k}.stl")
            mf3_parts.append((ps["name"], p_stl, ps["hex"]))
        out_3mf = Path(f"{pref}_MultiMat.3mf")
        vp.export_multimat_3mf(mf3_parts, out_3mf, title=f"{meta['name']} ({rtag})")

        roi_fn = (lambda pts: (pts[:, 0] > 65.0) & (pts[:, 2] > 1220.0) & (pts[:, 2] < 1540.0)) if meta["mannequin"] == "upper_body" else None
        qa = wa.audit_wearable_fit(
            stl_final,
            mannequin_kind=meta["mannequin"],
            origin=meta["origin"],
            min_wall_req_mm=rec["min_wall"],
            min_clearance_req_mm=rec["min_clr"],
            max_tris=350_000,
            mannequin_roi_fn=roi_fn,
        )
        qa["build_s"] = round(rec["dt_build"], 2)
        qa["genus"] = meta["genus"]
        qa["round"] = rtag
        qa["piece"] = pid
        qa["used_blender_sculpt_in_stl"] = used_sculpt
        qa["glb_exists"] = Path(job["glb_out"]).is_file()
        qa["glb_kb"] = round(Path(job["glb_out"]).stat().st_size / 1024.0, 1) if Path(job["glb_out"]).is_file() else 0.0
        qa["threemf_kb"] = round(out_3mf.stat().st_size / 1024.0, 1) if out_3mf.is_file() else 0.0

        qa_path = Path(f"{pref}_qa.json")
        qa_path.write_text(json.dumps(qa, indent=2), encoding="utf-8")
        wt = qa["wall_thickness"]
        print(
            f"[{pid} {rtag}] tris={qa['triangles']:,} open/nm/deg/isl="
            f"{qa['open_edges']}/{qa['nonmanifold_edges']}/{qa.get('degenerate_faces', 0)}/{qa['islands']} "
            f"clash={qa['intersection_mm3']:.4f}mm3 clr_min={qa['min_covered_clearance_mm']:.2f}mm "
            f"wall_p05/med={wt.get('shell_p05_mm', wt['p05_mm']):.2f}/{wt['median_mm']:.2f}mm "
            f"sculpt_fused={used_sculpt} glb={qa['glb_kb']:.0f}KB 3mf={qa['threemf_kb']:.0f}KB "
            f"PASS={qa['ergonomics_pass']} issues={qa['issues']}",
            flush=True,
        )

        if not args.no_render:
            gr.compose_wearable_audit_plate(
                pref,
                Path(f"{pref}_AuditPlate.jpg"),
                title=f"{meta['name']}  —  AUTOLAB {rtag} DUAL-METAL + SCULPT + FIT AUDIT",
                target_concept_img=Path(job["concept"]),
                qa_json=qa,
            )
            gr.compose_blind_wearable_jury_plate(
                pref,
                Path(f"{pref}_BlindJury.jpg"),
                target_concept_img=Path(job["concept"]),
            )
            if args.compare_v4:
                v4_pref = base / "01_Rounds" / job["v4_champ_r"] / f"{meta['name']}_{job['v4_champ_r']}"
                gr.compose_blind_wearable_ab(
                    v4_pref,
                    pref,
                    Path(job["concept"]),
                    Path(f"{pref}_vs_V4_BlindAB.jpg"),
                    Path(f"{pref}_vs_V4_BlindAB_key.json"),
                    seed=501 + args.round * 17 + (0 if pid == "H1" else (1 if pid == "P1" else 2)),
                )
            if args.compare_prev > 0:
                prev_tag = f"V5_R{args.compare_prev}"
                prev_pref = base / "01_Rounds" / prev_tag / f"{meta['name']}_{prev_tag}"
                gr.compose_blind_wearable_ab(
                    prev_pref,
                    pref,
                    Path(job["concept"]),
                    Path(f"{pref}_vs_{prev_tag}_BlindAB.jpg"),
                    Path(f"{pref}_vs_{prev_tag}_BlindAB_key.json"),
                    seed=701 + args.round * 19 + (0 if pid == "H1" else (1 if pid == "P1" else 2)),
                )
            print(f"[PLATES] Saved Audit + BlindJury (+ AB) for {pid} {rtag}", flush=True)


if __name__ == "__main__":
    main()
