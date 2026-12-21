#!/usr/bin/env python3
"""
AutoLab V7 — Master Runner for True Articulated Multi-Plate + Single-Sheet Chased Repoussé Museum Armor
========================================================================================================
Runs V7 builds (`v7_dwarven_barbute`, `v7_gothic_pauldron`, `v7_elven_halfmask`) through:
  1. Multi-part / multi-plate UV-preserving `.obj` + `.3mf` + `.glb` + single fused `0/0/0/1` printable `.stl`
  2. GPU-locked Blender 5.2 OPTIX Museum Studio (`%TEMP%\cd3d_blender_gpu.lock`, `<= 44 spp`, crisp lit Inner Bore!)
  3. Strict real-mannequin ergonomics QA (`0.0000 mm³` clash, `>= 2.8 mm` wall, `0/0/0/1`, `<= 350k` tris)
  4. 8-panel AuditPlate + 8-panel BlindJury + Blind Shuffled A/B (`vs V6_R11 Champions` AND `vs prev V7 round`)!
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import manifold3d as mf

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
import v5_primitives as vp
import v6_blender_studio as v6b
import v6_sculpt_engine as v6
import v7_dwarven_barbute as v7_h1
import v7_gothic_pauldron as v7_p1
import v7_elven_halfmask as v7_m1


V7_BUILDERS = {
    "H1": (v7_h1.build_v7_dwarven_barbute, "H1_Dwarven_Barbute_Concept.jpg", 2.8, 2.0, "V6_R11"),
    "P1": (v7_p1.build_v7_gothic_pauldron, "P1_Gothic_Pauldron_Concept.jpg", 2.8, 1.5, "V6_R11"),
    "M1": (v7_m1.build_v7_elven_halfmask, "M1_Elven_HalfMask_Concept.jpg", 2.8, 2.0, "V6_R11"),
}


def _strip_uv_manifold(m: mf.Manifold) -> mf.Manifold:
    if m.num_prop() <= 3:
        return m
    return m.set_properties(0, lambda pos, old: [])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--pieces", nargs="+", default=["H1", "P1", "M1"], choices=["H1", "P1", "M1"])
    ap.add_argument("--samples", type=int, default=42)
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--compare-v6", action="store_true")
    ap.add_argument("--compare-prev", type=int, default=0)
    args = ap.parse_args()

    base = find_drive_root() / "06_Parametric_Suites" / "14_AutoLab_V4_Wearable_Armor"
    md = find_mannequins_dir()
    rtag = f"V7_R{args.round}"
    rdir = base / "01_Rounds" / rtag
    rdir.mkdir(parents=True, exist_ok=True)

    render_jobs: List[Dict[str, Any]] = []
    records: List[Dict[str, Any]] = []

    for pid in args.pieces:
        builder, concept_name, min_wall, min_clr, v6_champ_r = V7_BUILDERS[pid]
        t0 = time.time()
        print(f"\n=== Building {pid} {rtag} (V7 Articulated Multi-Plate + Single-Sheet Chased Repousse) ===", flush=True)
        pref_tmp = rdir / f"{pid}_{rtag}_maps"
        parts_dict, meta = builder(str(pref_tmp), round_level=args.round)
        dt_build = time.time() - t0

        pref = rdir / f"{meta['name']}_{rtag}"
        job_parts: List[Dict[str, Any]] = []
        mf3_parts = []
        stripped_list: List[mf.Manifold] = []

        for ps in meta["part_specs"]:
            k = ps["key"]
            m_part = parts_dict[k]
            stripped_list.append(_strip_uv_manifold(m_part))
            p_obj = Path(f"{pref}_part_{k}.obj")
            n_v, n_f = v6.export_uv_obj(m_part, str(p_obj), wrap_u_seam=bool(ps.get("wrap_u_seam", False)))
            p_stl = Path(f"{pref}_part_{k}.stl")
            wa.export_binary_stl_from_manifold(stripped_list[-1], p_stl, keep_largest_island=False, max_tris=280_000)
            mf3_parts.append((ps["name"], p_stl, ps["hex"]))
            print(f"  [{pid}:{k}] status={m_part.status()} verts={n_v:,} tris={n_f:,}", flush=True)
            job_parts.append({
                "key": k,
                "name": ps["name"],
                "mesh": str(p_obj),
                "palette": ps["palette"],
                "crease_deg": ps.get("crease_deg", 30.0),
                "metal_id_png": ps.get("metal_id_png"),
                "cavity_png": ps.get("cavity_png"),
                "glb_albedo_png": ps.get("glb_albedo_png"),
                "force_metal_val": ps.get("force_metal_val"),
            })

        fused = wa._batch_union(stripped_list)
        comps = fused.decompose()
        vols = sorted([c.volume() for c in comps], reverse=True)
        print(
            f"[{pid} {rtag}] CAD+V7 built in {dt_build:.1f}s | fused tris={fused.num_tri():,} comps={len(comps)} "
            f"main={100.0 * vols[0] / max(1e-6, sum(vols)):.2f}% genus={meta['genus']}",
            flush=True,
        )

        stl_final = Path(f"{pref}_Watertight_mm.stl")
        wa.export_binary_stl_from_manifold(fused, stl_final, keep_largest_island=True, max_tris=345_000)

        out_3mf = Path(f"{pref}_MultiMat.3mf")
        vp.export_multimat_3mf(mf3_parts, out_3mf, title=f"{meta['name']} ({rtag})")

        cut_path = Path(f"{pref}_cutaway.stl")
        wa.export_mannequin_cutaway_stl(
            stl_final, cut_path,
            axis=meta["cutaway_axis"], cut_pos=meta["cutaway_pos"], keep_side=meta["cutaway_keep"],
            manifold_override=fused,
        )

        mann_stl = md / wa.MANNEQUIN_FILES[meta["mannequin"]]
        cut_mann_stl = None
        if meta.get("cutaway_slice_mannequin"):
            cut_mann_path = Path(f"{pref}_mannequin_cutaway.stl")
            wa.export_mannequin_cutaway_stl(
                mann_stl, cut_mann_path,
                axis=meta["cutaway_axis"], cut_pos=meta["cutaway_pos"], keep_side=meta["cutaway_keep"],
            )
            cut_mann_stl = str(cut_mann_path)

        glb_out = Path(f"{pref}_MultiMat.glb")
        job = {
            "pid": pid,
            "name": meta["name"],
            "concept": str(base / "00_Concepts" / concept_name),
            "v6_champ_r": v6_champ_r,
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
            "view_size": [640, 640],
        }
        render_jobs.append(job)
        records.append({
            "pid": pid, "meta": meta, "pref": pref, "stl_final": stl_final,
            "out_3mf": out_3mf, "glb_out": glb_out, "job": job,
            "min_wall": min_wall, "min_clr": min_clr, "dt_build": dt_build,
        })

    if not args.no_render and render_jobs:
        v6b.run_v6_blender_batch(render_jobs, samples=args.samples)

    for rec in records:
        pid, meta, pref, job = rec["pid"], rec["meta"], rec["pref"], rec["job"]
        roi_fn = (lambda pts: (pts[:, 0] > 65.0) & (pts[:, 2] > 1220.0) & (pts[:, 2] < 1540.0)) if meta["mannequin"] == "upper_body" else None
        qa = wa.audit_wearable_fit(
            rec["stl_final"],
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
        qa["glb_exists"] = rec["glb_out"].is_file()
        qa["glb_kb"] = round(rec["glb_out"].stat().st_size / 1024.0, 1) if rec["glb_out"].is_file() else 0.0
        qa["threemf_kb"] = round(rec["out_3mf"].stat().st_size / 1024.0, 1) if rec["out_3mf"].is_file() else 0.0

        Path(f"{pref}_qa.json").write_text(json.dumps(qa, indent=2), encoding="utf-8")
        wt = qa["wall_thickness"]
        print(
            f"[{pid} {rtag}] tris={qa['triangles']:,} open/nm/deg/isl="
            f"{qa['open_edges']}/{qa['nonmanifold_edges']}/{qa.get('degenerate_tris', 0)}/{qa['islands']} "
            f"clash={qa['intersection_mm3']:.4f}mm3 clr_min={qa['min_covered_clearance_mm']:.2f}mm "
            f"wall_p05/med={wt.get('shell_p05_mm', wt['p05_mm']):.2f}/{wt['median_mm']:.2f}mm "
            f"glb={qa['glb_kb']:.0f}KB 3mf={qa['threemf_kb']:.0f}KB "
            f"PASS={qa['ergonomics_pass']} issues={qa['issues']}",
            flush=True,
        )

        if not args.no_render:
            gr.compose_wearable_audit_plate(
                pref, Path(f"{pref}_AuditPlate.jpg"),
                title=f"{meta['name']}  —  AUTOLAB {rtag} ARTICULATED + REPOUSSE AUDIT",
                target_concept_img=Path(job["concept"]),
                qa_json=qa,
            )
            gr.compose_blind_wearable_jury_plate(
                pref, Path(f"{pref}_BlindJury.jpg"),
                target_concept_img=Path(job["concept"]),
            )
            if args.compare_v6:
                v6_pref = base / "01_Rounds" / job["v6_champ_r"] / f"{meta['name']}_{job['v6_champ_r']}"
                gr.compose_blind_wearable_ab(
                    v6_pref, pref, Path(job["concept"]),
                    Path(f"{pref}_vs_V6_BlindAB.jpg"),
                    Path(f"{pref}_vs_V6_BlindAB_key.json"),
                    seed=2101 + args.round * 31 + (0 if pid == "H1" else (1 if pid == "P1" else 2)),
                )
            if args.compare_prev > 0:
                prev_tag = f"V7_R{args.compare_prev}"
                prev_pref = base / "01_Rounds" / prev_tag / f"{meta['name']}_{prev_tag}"
                gr.compose_blind_wearable_ab(
                    prev_pref, pref, Path(job["concept"]),
                    Path(f"{pref}_vs_{prev_tag}_BlindAB.jpg"),
                    Path(f"{pref}_vs_{prev_tag}_BlindAB_key.json"),
                    seed=2401 + args.round * 37 + (0 if pid == "H1" else (1 if pid == "P1" else 2)),
                )
            print(f"[PLATES] Saved Audit + BlindJury (+ AB) for {pid} {rtag}", flush=True)


if __name__ == "__main__":
    main()
