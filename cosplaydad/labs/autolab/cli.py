#!/usr/bin/env python3
"""
AutoLab Unified CLI (`cd3d autolab`)
====================================
Discoverable command-line interface for AutoLab blueprints, builds, CV diffs,
blind shuffled A/B boards, and process meta-grading:

  cd3d autolab blueprint <concept_img> --out blueprint.json [--height 380]
  cd3d autolab build <concept_img> --domain weapon|organic|photoframe --out model.stl
  cd3d autolab diff <model.stl> <concept_img> [--render ortho_clay.png] [--out-dir dir]
  cd3d autolab blind <concept_img> --cand id1=img1 --cand id2=img2 --out blind.jpg
  cd3d autolab grade <experiment_ledger.jsonl> [--out scorecard.png]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence


def _cmd_blueprint(args: argparse.Namespace) -> int:
    from cosplaydad.labs.autolab.vision_diff import extract_concept_blueprint

    bp = extract_concept_blueprint(
        Path(args.concept_img),
        out_json=Path(args.out) if args.out else None,
        target_height_mm=float(args.height),
    )
    print(json.dumps(bp, indent=2))
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    from cosplaydad.labs.autolab.pipelines import (
        OrganicPipelineConfig,
        PhotoFramePipelineConfig,
        WeaponPipelineConfig,
        build_organic_from_concept,
        build_photoframe_from_concept,
        build_weapon_from_concept,
        render_audit_bundle,
    )

    concept_p = Path(args.concept_img)
    out_stl = Path(args.out)
    work_dir = Path(args.work_dir) if args.work_dir else (out_stl.parent / f"{out_stl.stem}_work")
    dom = args.domain.lower().strip()

    if dom == "weapon":
        cfg = WeaponPipelineConfig(
            target_height_mm=float(args.height) if args.height is not None else 380.0,
            relief_depth_mm=float(args.relief_depth) if args.relief_depth is not None else 5.2,
        )
        res = build_weapon_from_concept(concept_p, out_stl, work_dir=work_dir, cfg=cfg)
    elif dom == "organic":
        cfg = OrganicPipelineConfig(
            backend=str(args.backend),
            target_height_mm=float(args.height) if args.height is not None else 200.0,
            octree_resolution=int(args.octree),
            seed=int(args.seed),
            allow_paid_tripo=bool(args.allow_paid_tripo),
            tripo_geometry_quality=str(args.tripo_quality),
            enforce_symmetry=not bool(args.no_sym),
            sharpen_strength=float(args.sharpen),
            flat_base_cut_mm=float(args.flat_base),
        )
        res = build_organic_from_concept(
            concept_p,
            out_stl,
            work_dir=work_dir,
            side_img=Path(args.side) if args.side else None,
            back_img=Path(args.back) if args.back else None,
            right_img=Path(args.right) if args.right else None,
            cfg=cfg,
        )
    elif dom == "photoframe":
        cfg = PhotoFramePipelineConfig(
            engine=str(args.engine),
            relief_depth_mm=float(args.relief_depth) if args.relief_depth is not None else 11.5,
            octree_resolution=int(args.octree),
            seed=int(args.seed),
            export_hardware_kit=bool(args.hardware_kit),
        )
        res = build_photoframe_from_concept(concept_p, out_stl, work_dir=work_dir, cfg=cfg)
    else:
        print(f"Unsupported domain: {dom!r}", file=sys.stderr)
        return 2

    if args.render:
        res["render"] = render_audit_bundle(
            out_stl,
            out_dir=out_stl.parent,
            domain=dom,
            stem=out_stl.stem,
            title=out_stl.stem,
            samples=int(args.samples),
        )

    print(json.dumps(res, indent=2))
    return 0


def _cmd_diff(args: argparse.Namespace) -> int:
    from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl
    from cosplaydad.labs.autolab.interior_diff import compare_interior_relief
    from cosplaydad.labs.autolab.ledger import route_next_bottleneck
    from cosplaydad.labs.autolab.vision_diff import compare_stl_to_concept

    stl_p = Path(args.stl)
    concept_p = Path(args.concept_img)
    out_dir = Path(args.out_dir) if args.out_dir else stl_p.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    sil = compare_stl_to_concept(
        stl_p,
        concept_p,
        out_diff_img=out_dir / f"{stl_p.stem}_diff_sil.jpg",
        clay_render_path=Path(args.render) if args.render else None,
    )
    interior = None
    if args.render and Path(args.render).is_file():
        interior = compare_interior_relief(
            Path(args.render),
            concept_p,
            out_diagnostic_img=out_dir / f"{stl_p.stem}_diff_interior.jpg",
        )
    out = {
        "qa": audit_prop_stl(stl_p),
        "dfam": audit_dfam_part(stl_p),
        "silhouette": sil,
        "interior": interior,
        "bottleneck": route_next_bottleneck(sil, interior_metrics=interior),
    }
    print(json.dumps(out, indent=2))
    return 0


def _cmd_blind(args: argparse.Namespace) -> int:
    from cosplaydad.labs.autolab.judge import build_blind_judge_prompt, compose_blind_tournament_sheet

    cands: Dict[str, Dict[str, Optional[Path]]] = {}
    for item in args.cand:
        if "=" not in item:
            print(f"Invalid --cand value {item!r} (expected id=render_path[,diff_path])", file=sys.stderr)
            return 2
        cid, rhs = item.split("=", 1)
        parts = [p.strip() for p in rhs.split(",") if p.strip()]
        entry: Dict[str, Optional[Path]] = {"audit_img": Path(parts[0]), "diff_img": Path(parts[1]) if len(parts) > 1 else None}
        cands[cid.strip()] = entry

    out_p = Path(args.out)
    key_p = Path(args.key_out) if args.key_out else out_p.with_suffix(".key.json")
    key = compose_blind_tournament_sheet(
        candidates=cands,
        target_concept_img=Path(args.concept_img),
        out_path=out_p,
        seed=int(args.seed),
        key_out_path=key_p,
        strip_header_px=int(args.strip_header_px),
    )
    has_diff = any(v.get("diff_img") is not None for v in cands.values())
    prompt = build_blind_judge_prompt(sheet_path=out_p, num_options=len(cands), has_diff_overlay=has_diff)
    print(json.dumps({"key_path": str(key_p), "sheet_path": str(out_p), "options": key["options"], "prompt": prompt}, indent=2))
    return 0


def _cmd_grade(args: argparse.Namespace) -> int:
    from cosplaydad.labs.autolab.meta_grader import grade_process, render_process_scorecard_image

    rep = grade_process(Path(args.ledger))
    if args.out:
        render_process_scorecard_image(rep, Path(args.out))
        rep["scorecard_img"] = str(args.out)
    print(json.dumps(rep, indent=2))
    return 0


def _cmd_tripo_balance(args: argparse.Namespace) -> int:
    from cosplaydad.cad.parts.tripo_sculpt import get_tripo_balance

    bal = get_tripo_balance()
    print(json.dumps(bal, indent=2))
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="cd3d autolab",
        description="AutoLab self-grading, self-correcting programmatic 3D CAD engine",
    )
    sub = ap.add_subparsers(dest="subcmd")

    p_bp = sub.add_parser("blueprint", help="Extract concept_blueprint.json from a 2D concept image")
    p_bp.add_argument("concept_img")
    p_bp.add_argument("--out", default=None, help="Optional JSON output path")
    p_bp.add_argument("--height", type=float, default=380.0, help="Target physical height in mm")
    p_bp.set_defaults(func=_cmd_blueprint)

    p_build = sub.add_parser("build", help="Build a watertight STL directly from a 2D concept image")
    p_build.add_argument("concept_img")
    p_build.add_argument("--domain", required=True, choices=("weapon", "organic", "photoframe"))
    p_build.add_argument("--out", required=True, help="Output STL path")
    p_build.add_argument("--work-dir", default=None, help="Intermediate working directory")
    p_build.add_argument("--backend", default="hy3d", choices=("hy3d", "tripo"), help="Organic 3D backend: free local hy3d or opt-in paid tripo")
    p_build.add_argument("--allow-paid-tripo", action="store_true", help="Explicit approval to spend Tripo v3 API credits when --backend tripo")
    p_build.add_argument("--tripo-quality", default="detailed", choices=("standard", "detailed"), help="Tripo v3 geometry quality")
    p_build.add_argument("--side", default=None, help="Optional 90-deg left-side concept image (organic domain)")
    p_build.add_argument("--back", default=None, help="Optional 180-deg back concept image (Tripo 4-view organic)")
    p_build.add_argument("--right", default=None, help="Optional 90-deg right-side concept image (Tripo 4-view organic)")
    p_build.add_argument("--engine", default="v8_relief", help="Photoframe engine: v8_relief | v9_hy3d | hybrid")
    p_build.add_argument("--height", type=float, default=None, help="Target physical height in mm")
    p_build.add_argument("--relief-depth", type=float, default=None, help="Relief depth in mm")
    p_build.add_argument("--octree", type=int, default=384, help="Hunyuan3D octree resolution")
    p_build.add_argument("--seed", type=int, default=42)
    p_build.add_argument("--no-sym", action="store_true", help="Disable bilateral symmetry weld (organic)")
    p_build.add_argument("--sharpen", type=float, default=0.52, help="Bone/crest sharpening strength (organic)")
    p_build.add_argument("--flat-base", type=float, default=0.0, help="Optional flat base trim in mm (organic)")
    p_build.add_argument("--hardware-kit", action="store_true", help="Also export Plate 2 hardware kit (photoframe)")
    p_build.add_argument("--render", action="store_true", help="Also render studio audit sheet + 0-deg ortho clay")
    p_build.add_argument("--samples", type=int, default=36)
    p_build.set_defaults(func=_cmd_build)

    p_diff = sub.add_parser("diff", help="Run zero-quota silhouette + interior CV diff & DfAM audit")
    p_diff.add_argument("stl")
    p_diff.add_argument("concept_img")
    p_diff.add_argument("--render", default=None, help="Optional 0-deg ortho clay render PNG for interior diff")
    p_diff.add_argument("--out-dir", default=None)
    p_diff.set_defaults(func=_cmd_diff)

    p_blind = sub.add_parser("blind", help="Compose an un-anchored blind shuffled A/B or tournament sheet")
    p_blind.add_argument("concept_img")
    p_blind.add_argument("--cand", action="append", required=True, help="Candidate spec: id=render_img[,diff_img]")
    p_blind.add_argument("--out", required=True)
    p_blind.add_argument("--key-out", default=None)
    p_blind.add_argument("--seed", type=int, default=42)
    p_blind.add_argument(
        "--strip-header-px",
        type=int,
        default=0,
        help="Top header pixels to crop from candidate sheets (0=raw render, 36=edge_audit4, 44=titled 2x2 grid)",
    )
    p_blind.set_defaults(func=_cmd_blind)

    p_grade = sub.add_parser("grade", help="Grade an AutoLab experiment_ledger.jsonl & render scorecard")
    p_grade.add_argument("ledger")
    p_grade.add_argument("--out", default=None, help="Optional scorecard PNG output path")
    p_grade.set_defaults(func=_cmd_grade)

    p_tb = sub.add_parser("tripo-balance", help="Check live Tripo 3D v3 API credit balance (read-only, 0 credits)")
    p_tb.set_defaults(func=_cmd_tripo_balance)

    args = ap.parse_args(list(argv) if argv is not None else None)
    if not getattr(args, "func", None):
        ap.print_help()
        return 0
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
