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
  cd3d autolab long-prop-audit <kit.3mf> [--length 1340] [--bore 13.25] [--rod-length 784]
  cd3d autolab verify-ferrari <stl_or_3mf> --domain weapon|terrain|mechanism|wearable|mechatronics|surface_craft
  cd3d autolab mechanism [args...]     # Closed-loop physics-mutated mechanism synthesizer (Pack D1)
  cd3d autolab diff-3axis [args...]    # True 3-axis orthographic Front/Side/Top CV diff (Pack D4)
  cd3d autolab autopilot [args...]     # Unified AutoLab V10 Concept-to-Kit autopilot (Pack D4)
  cd3d autolab media-cover [args...]   # Domain='media' 3-variant cover tournament (Pack C1)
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
        TerrainPipelineConfig,
        WeaponPipelineConfig,
        build_organic_from_concept,
        build_photoframe_from_concept,
        build_terrain_from_concept,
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
    elif dom == "terrain":
        cfg = TerrainPipelineConfig(
            archetype=str(args.archetype),
            bed=str(args.bed),
            weathering_material=str(args.weathering),
            battle_damage=str(args.battle_damage),
            surface_craft=str(args.surface_craft),
            hint_text=str(args.hint or ""),
            seed=int(args.seed),
        )
        res = build_terrain_from_concept(
            concept_p if concept_p.is_file() else None,
            out_stl,
            work_dir=work_dir,
            cfg=cfg,
        )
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


def _cmd_long_prop_audit(args: argparse.Namespace) -> int:
    from cosplaydad.cad.long_prop_audit import _print_3mf_report, audit_long_prop_3mf

    rep = audit_long_prop_3mf(
        Path(args.tmf),
        prop_length_mm=args.length,
        rod_bore_mm=args.bore,
        rod_length_mm=float(args.rod_length),
        max_plastic_mass_g=float(args.max_mass_g),
    )
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        _print_3mf_report(rep)
    return 0 if rep["passed"] else 1


def _cmd_terrain_compile(args: argparse.Namespace) -> int:
    from cosplaydad.labs.autolab.terrain_compiler import compile_terrain_blueprint

    bp = compile_terrain_blueprint(
        Path(args.concept_img),
        hint_text=args.hint,
        bed=str(args.bed),
        weathering=str(args.weathering),
        out_json=Path(args.out) if args.out else None,
    )
    print(json.dumps(bp.to_dict(), indent=2))
    return 0


def _cmd_terrain_audit(args: argparse.Namespace) -> int:
    from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_stl

    spec = TerrainAuditSpec(
        archetype=str(args.archetype),
        bed=str(args.bed),
        allow_multi_body=bool(args.multi_body),
        expected_balcony_z_mm=float(args.balcony_z) if args.balcony_z is not None else None,
        min_balcony_base_mm=float(args.min_base),
    )
    rep = audit_terrain_stl(Path(args.stl), spec=spec)
    print(json.dumps(rep, indent=2))
    return 0 if rep["terrain_pass"] else 1


def _cmd_verify_ferrari(args: argparse.Namespace) -> int:
    from cosplaydad.labs.autolab.ferrari_bridge import verify_ferrari_cli

    argv = [
        str(args.target),
        "--domain",
        str(args.domain),
        "--timeout",
        str(args.timeout),
        "--size",
        str(args.size),
        "--bed",
        str(args.bed),
        "--target-sf",
        str(args.target_sf),
    ]
    if args.no_slicer:
        argv.append("--no-slicer")
    if args.cache_dir:
        argv.extend(["--cache-dir", str(args.cache_dir)])
    if args.check_maker_mark:
        argv.append("--check-maker-mark")
    if args.kit_out:
        argv.extend(["--kit-out", str(args.kit_out)])
    if args.out:
        argv.extend(["--out", str(args.out)])
    if args.json:
        argv.append("--json")
    return verify_ferrari_cli(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if raw_argv:
        head, tail = raw_argv[0], raw_argv[1:]
        if head == "mechanism":
            from cosplaydad.labs.autolab.autolab_mechanism_domain import mechanism_cli

            return int(mechanism_cli(tail))
        if head == "diff-3axis":
            from cosplaydad.labs.autolab.multiview_3axis_cv_diff import diff_3axis_cli

            return int(diff_3axis_cli(tail))
        if head == "autopilot":
            from cosplaydad.labs.autolab.autolab_v10_autopilot import autolab_v10_cli

            return int(autolab_v10_cli(tail))
        if head == "media-cover":
            from cosplaydad.media.cover_autolab import media_cover_cli

            return int(media_cover_cli(tail))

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
    p_build.add_argument("--domain", required=True, choices=("weapon", "organic", "photoframe", "terrain"))
    p_build.add_argument("--archetype", default="auto", help="Terrain archetype ('auto' or any of 20+ TERRAIN_ARCHETYPES)")
    p_build.add_argument("--bed", default="auto", choices=("auto", "a1_mini", "standard", "large"), help="Target Bambu bed cap (terrain domain)")
    p_build.add_argument("--weathering", default="auto", choices=("auto", "none", "limestone", "cast_ferrocrete", "weathered_timber", "battle_mud"), help="C++ surface weathering preset (terrain domain)")
    p_build.add_argument("--battle-damage", default="none", choices=("none", "light", "medium", "heavy"), help="BattleForge ZBrush-grade TrimDynamic edge chipping & battle-sculpt pass (terrain domain)")
    p_build.add_argument("--surface-craft", default="none", choices=("none", "openvdb_stone", "industrial_concrete", "industrial_steel"), help="Graduated OpenVDB surface craft pass (Path A Stone or 2-Stream Industrial Concrete/Cast-Steel)")
    p_build.add_argument("--hint", default="", help="Optional plain-English hint for --archetype auto terrain compiler")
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

    p_lp = sub.add_parser("long-prop-audit", help="Structural, wall-loop, rod-bore & Silk-PLA audit for long props (>= 600 mm)")
    p_lp.add_argument("tmf", help="Path to multi-plate Bambu Studio .3mf file")
    p_lp.add_argument("--length", type=float, default=None, help="Assembled prop length in mm")
    p_lp.add_argument("--bore", type=float, default=None, help="Spine rod bore diameter in mm (e.g. 13.25)")
    p_lp.add_argument("--rod-length", type=float, default=780.0, help="Spine rod length in mm")
    p_lp.add_argument("--max-mass-g", type=float, default=2200.0, help="Target max printed plastic mass in g")
    p_lp.add_argument("--json", action="store_true", help="Output JSON report")
    p_lp.set_defaults(func=_cmd_long_prop_audit)

    p_tc = sub.add_parser("terrain-compile", help="Zero-GPU CV Any-Photo-to-Terrain Blueprint Compiler (auto-selects archetype, bed & weathering)")
    p_tc.add_argument("concept_img", help="Path to any terrain reference photo")
    p_tc.add_argument("--hint", default=None, help="Optional plain-English hint (e.g. 'wwi dugout trench')")
    p_tc.add_argument("--bed", default="auto", choices=("auto", "a1_mini", "standard", "large"))
    p_tc.add_argument("--weathering", default="auto", choices=("auto", "none", "limestone", "cast_ferrocrete", "weathered_timber", "battle_mud"))
    p_tc.add_argument("--out", default=None, help="Optional output blueprint JSON path")
    p_tc.set_defaults(func=_cmd_terrain_compile)

    p_ta = sub.add_parser("terrain-audit", help="Tabletop gameplay, balcony base-fit, overhang & bed-fit audit for grimdark terrain STL")
    p_ta.add_argument("stl", help="Path to terrain STL file")
    p_ta.add_argument("--archetype", default="generic")
    p_ta.add_argument("--bed", default="standard", choices=("a1_mini", "standard", "large"))
    p_ta.add_argument("--multi-body", action="store_true", help="Allow multiple disconnected islands")
    p_ta.add_argument("--balcony-z", type=float, default=None, help="Expected upper balcony height in mm (e.g. 76.2)")
    p_ta.add_argument("--min-base", type=float, default=40.0, help="Minimum required flat inscribed base diameter in mm")
    p_ta.set_defaults(func=_cmd_terrain_audit)

    p_vf = sub.add_parser(
        "verify-ferrari",
        help="Run Wave-1 CAD Ferrari domain + Bambu slicer-in-the-loop verification on any STL or .3mf",
    )
    p_vf.add_argument("target", help="Path to .stl or .3mf file")
    p_vf.add_argument(
        "--domain",
        default="weapon",
        choices=("weapon", "terrain", "mechanism", "wearable", "mechatronics", "surface_craft"),
        help="AutoLab verification domain",
    )
    p_vf.add_argument("--no-slicer", action="store_true", help="Skip Bambu Studio CLI slicing (geometry/domain checks only)")
    p_vf.add_argument("--timeout", type=int, default=120, help="Per-slice Bambu CLI timeout in seconds")
    p_vf.add_argument("--cache-dir", default=None, help="Optional slicer telemetry cache directory")
    p_vf.add_argument("--size", default="M", choices=("S", "M", "L", "XL"), help="Head scale for wearable domain")
    p_vf.add_argument("--bed", default="standard", choices=("a1_mini", "standard", "large"), help="Target bed for terrain domain")
    p_vf.add_argument("--target-sf", type=float, default=2.5, help="Minimum cantilever safety factor (weapon/mechanism)")
    p_vf.add_argument("--check-maker-mark", action="store_true", help="Require COSPLAY / DAD 3D shield on Z=0 base")
    p_vf.add_argument("--kit-out", default=None, help="Optional output directory to compile & verify dual-bed P2S+A1M .3mf kits")
    p_vf.add_argument("--out", default=None, help="Optional JSON report output path")
    p_vf.add_argument("--json", action="store_true", help="Emit full JSON report to stdout")
    p_vf.set_defaults(func=_cmd_verify_ferrari)

    # Register discoverable passthrough subcommands in --help output
    sub.add_parser("mechanism", help="Closed-loop physics-mutated mechanism synthesis & dual-bed kit builder")
    sub.add_parser("diff-3axis", help="True 3-axis orthographic (Front/Side/Top) calibrated CV diff")
    sub.add_parser("autopilot", help="Unified AutoLab V10 Concept-to-Kit fail-closed autopilot")
    sub.add_parser("media-cover", help="AutoLab domain='media' 3-variant Cover & Exploded-Reel Hook tournament")

    args = ap.parse_args(raw_argv)
    if not getattr(args, "func", None):
        ap.print_help()
        return 0
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
