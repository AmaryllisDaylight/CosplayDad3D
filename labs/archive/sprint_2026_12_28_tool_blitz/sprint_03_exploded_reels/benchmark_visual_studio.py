#!/usr/bin/env python3
"""
Benchmark Runner & Compact Visual Critic Sheet Builder (`sprint_03_exploded_reels`)
===================================================================================
Runs all 4 real `@CosplayDad3D` read-only Drive benchmarks, sends heartbeats to
`circuit_breaker.py`, saves all outputs under `_local_blitz_staging/sprint_03_exploded_reels/<round>/`
(plus mirrors pointers into `latest/`), and compiles ONE compact `<=1560px` visual
critic contact sheet for single-call Gemini multimodal visual grading.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO_ROOT / "labs" / "active" / "sprint_supervisor"))

import circuit_breaker
from cosplaydad.cad.sheets import fit_tile, load_font
from cosplaydad.config import find_drive_root, find_mannequins_dir
from exploded_reel_studio import ExplodedDiagramConfig, generate_exploded_suite
from wearable_cover_v2 import WearableCoverV2Config, generate_wearable_cover_v2

STAGING_ROOT = REPO_ROOT / "_local_blitz_staging" / "sprint_03_exploded_reels"


def get_benchmark_paths() -> Dict[str, Path]:
    drive = find_drive_root()
    mw = drive / "04_MakerWorld_Models"
    mdir = find_mannequins_dir()
    return {
        "mw307_3mf": mw / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol" / "06_Bambu_3MF_Profile" / "MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol.3mf",
        "mw60_3mf": mw / "MW_60_Flinns_Lantern_XL_19in" / "06_Bambu_3MF_Profile" / "MW_60_Flinns_Lantern_XL_19in_3Plate_Kit.3mf",
        "mask_stl": mw / "MW_304B_Jester_Mask_Only" / "05_Final_STL_Under500k" / "01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl",
        "mask_photo": mw / "MW_304B_Jester_Mask_Only" / "07_Real_Print_Photos" / "01_EmberStage_HERO_0deg_painted_sculpted_3_4_4x3_2400x1800.jpg",
        "head_mannequin": mdir / "Adult_Cosplay_Head_Mannequin_mm.stl",
        "bracer_stl": mw / "MW_48AL_Elven_WorldTree_Yggdrasil_Runic_Bracer" / "05_Final_STL_Under500k" / "Elven_WorldTree_Yggdrasil_Runic_Bracer_Slim4p5mm_Clean_mm.stl",
        "bracer_photo": mw / "MW_48AL_Elven_WorldTree_Yggdrasil_Runic_Bracer" / "07_Real_Print_Photos" / "01_EmberStage_HERO_Painted_0deg_tile14_4x3_2400x1800.jpg",
        "forearm_mannequin": mdir / "Adult_Male_5ft9_195lb_Forearm_Right_mm.stl",
    }


def build_compact_critic_sheet(round_dir: Path, round_id: str, results: Dict[str, Any]) -> Path:
    """
    Build ONE compact <=1560px wide visual critic contact sheet covering ALL 4 benchmarks:
      Row 1 (2x): MW_307 Exploded 4:3 Diagram       | MW_60 Exploded 4:3 Diagram
      Row 2 (2x): MW_307 Cutaway + Reel Keyframes   | MW_60 Cutaway + Reel Keyframes
      Row 3 (2x): MW_304B Mask Web+App+120px Pack   | MW_48AL Bracer Web+App+120px Pack
    """
    W = 1560
    pad = 12
    col_w = (W - 3 * pad) // 2  # 762 px per column
    hdr_h = 46
    lbl_h = 26

    r1_h = 540
    r2_h = 330
    r3_h = 490
    H = hdr_h + pad + (lbl_h + r1_h) + pad + (lbl_h + r2_h) + pad + (lbl_h + r3_h) + pad

    sheet = Image.new("RGB", (W, H), (12, 15, 22))
    draw = ImageDraw.Draw(sheet)
    f_hdr = load_font(20)
    f_lbl = load_font(14)

    draw.text((pad, 12), f"SPRINT 03 VISUAL CRITIC PROOF SHEET — {round_id.upper()} (4 REAL BENCHMARKS)", fill=(246, 222, 150), font=f_hdr)

    def _paste_labeled(col: int, y_top: int, th: int, title: str, img: Image.Image) -> None:
        x = pad + col * (col_w + pad)
        draw.rectangle([x, y_top, x + col_w, y_top + lbl_h], fill=(22, 28, 40))
        draw.text((x + 8, y_top + 5), title, fill=(103, 232, 249), font=f_lbl)
        tile = fit_tile(img, col_w, th, bg=(14, 18, 26))
        sheet.paste(tile, (x, y_top + lbl_h))
        draw.rectangle([x, y_top, x + col_w, y_top + lbl_h + th], outline=(62, 74, 96), width=2)

    # Row 1: Exploded 4:3 Diagrams
    y1 = hdr_h + pad
    _paste_labeled(
        0, y1, r1_h,
        f"1. MW_307 PISTOL EXPLODED 4:3 ({results['mw307']['layout_metrics']['num_parts']} parts, 3D_ov={results['mw307']['layout_metrics']['pairs_3d_overlap']}, cross={results['mw307']['web_callout_metrics']['leader_crossings']})",
        Image.open(results["mw307"]["outputs"]["web_diagram_4x3"]),
    )
    _paste_labeled(
        1, y1, r1_h,
        f"2. MW_60 LANTERN EXPLODED 4:3 ({results['mw60']['layout_metrics']['num_parts']} parts, 3D_ov={results['mw60']['layout_metrics']['pairs_3d_overlap']}, cross={results['mw60']['web_callout_metrics']['leader_crossings']})",
        Image.open(results["mw60"]["outputs"]["web_diagram_4x3"]),
    )

    # Row 2: Cutaway + Reel 4-Keyframe Strip side-by-side per prop!
    y2 = y1 + lbl_h + r1_h + pad
    for col, key, label in [(0, "mw307", "MW_307 CUTAWAY + FAST-HOOK REEL KEYFRAMES"), (1, "mw60", "MW_60 CUTAWAY + FAST-HOOK REEL KEYFRAMES")]:
        panel = Image.new("RGB", (col_w, r2_h), (14, 18, 26))
        cut_p = results[key]["outputs"].get("cutaway_4x3")
        kf_p = results[key]["outputs"].get("reel_keyframes")
        left_w = int(col_w * 0.40)
        right_w = col_w - left_w - 6
        if cut_p and Path(cut_p).is_file():
            panel.paste(fit_tile(cut_p, left_w, r2_h), (0, 0))
        if kf_p and Path(kf_p).is_file():
            panel.paste(fit_tile(kf_p, right_w, r2_h), (left_w + 6, 0))
        probe = results[key].get("reel_probe") or {}
        _paste_labeled(
            col, y2, r2_h,
            f"{label} ({probe.get('width',0)}x{probe.get('height',0)} {probe.get('duration_s',0)}s {probe.get('fps',0)}fps)",
            panel,
        )

    # Row 3: Wearable Cover v2 (Web 4:3 + App 3:4 + exact 120px Thumbnails)
    y3 = y2 + lbl_h + r2_h + pad
    for col, key, label in [(0, "mask_v2", "3. MW_304B JESTER MASK COVER V2"), (1, "bracer_v2", "4. MW_48AL YGGDRASIL BRACER COVER V2")]:
        rep = results[key]
        panel = Image.new("RGB", (col_w, r3_h), (14, 18, 26))
        web_im = Image.open(rep["outputs"]["web_cover_4x3"]).convert("RGB")
        app_im = Image.open(rep["outputs"]["app_cover_3x4"]).convert("RGB")
        # Top area: Web 4:3 (450x338) + App 3:4 (254x338) side-by-side
        panel.paste(fit_tile(web_im, 456, 342), (6, 6))
        panel.paste(fit_tile(app_im, 286, 342), (468, 6))
        # Bottom strip: LITERAL 120px Web (120x90) + 120px App (120x132 crop/fit) + CV metrics!
        p_draw = ImageDraw.Draw(panel)
        w120 = web_im.resize((120, 90), Image.Resampling.LANCZOS)
        a120 = app_im.resize((96, 128), Image.Resampling.LANCZOS)  # proportional to 120px scale
        panel.paste(w120, (10, 358))
        p_draw.rectangle([10, 358, 130, 448], outline=(34, 211, 238), width=2)
        p_draw.text((10, 454), "WEB 120px", fill=(103, 232, 249), font=f_lbl)
        panel.paste(a120, (148, 356))
        p_draw.rectangle([148, 356, 244, 484], outline=(34, 211, 238), width=2)

        wm = rep["web_metrics"]
        am = rep["app_metrics"]
        stats_txt = [
            f"Web H: {wm['hero_height_pct']:.1f}% | App H: {am['hero_height_pct']:.1f}%",
            f"Clip: W={wm['edge_clipping']} A={am['edge_clipping']} | WornClear: {wm['worn_unobstructed_pct']:.0f}% / {am['worn_unobstructed_pct']:.0f}%",
            f"SNR: {wm['contrast_snr']:.1f} / {am['contrast_snr']:.1f} | GhostLum: {wm['ghost_mannequin_contrast_pct']:.1f}% Chr: {wm['ghost_mannequin_median_chroma']:.1f}",
            f"Title WCAG: {wm['title_wcag_ratio']:.1f}:1 | TitleOv: {wm['title_hero_overlap_pct']:.1f}% | CV={rep['combined_framing_score']*100:.1f}",
        ]
        sy = 362
        for st in stats_txt:
            p_draw.text((262, sy), st, fill=(224, 236, 248), font=f_lbl)
            sy += 26

        _paste_labeled(
            col, y3, r3_h,
            f"{label} (W={wm['hero_height_pct']:.1f}%, A={am['hero_height_pct']:.1f}%, pass={rep['floor_pass']})",
            panel,
        )

    out_p = round_dir / f"visual_critic_sheet_{round_id}.jpg"
    sheet.save(out_p, "JPEG", quality=91, optimize=True)
    return out_p


def run_all_benchmarks(round_id: str, render_reel: bool = True) -> Dict[str, Any]:
    t0 = time.time()
    paths = get_benchmark_paths()
    for k, p in paths.items():
        if not p.is_file():
            raise FileNotFoundError(f"Benchmark asset missing ({k}): {p}")

    round_dir = STAGING_ROOT / round_id
    round_dir.mkdir(parents=True, exist_ok=True)
    circuit_breaker.heartbeat(STAGING_ROOT, f"{round_id}_start", f"Starting 4 real benchmarks for {round_id}")

    results: Dict[str, Any] = {}

    # 1. MW_307 Miss Fortune Pistol Exploded Diagram + Cutaway + 7.5s Reel
    circuit_breaker.heartbeat(STAGING_ROOT, f"{round_id}_mw307", "Rendering MW_307 exploded diagram, cutaway & 7.5s MP4 reel")
    cfg_307 = ExplodedDiagramConfig(
        title="BROKEN COVENANT PISTOL",
        subtitle="DUAL-KEYED BAROQUE COSPLAY SIDEARM",
        badge_text="EXPLODED ASSEMBLY GUIDE",
        category="cosplay_props",
        azim_deg=-34.0,
        elev_deg=20.0,
        render_cutaway=True,
        render_reel=render_reel,
        still_samples=32,
    )
    results["mw307"] = generate_exploded_suite(paths["mw307_3mf"], round_dir / "mw307_exploded", cfg_307)

    # 2. MW_60 Flinn's Lantern XL 19-in 3-Plate Kit Exploded Diagram + Cutaway + 7.5s Reel
    circuit_breaker.heartbeat(STAGING_ROOT, f"{round_id}_mw60", "Rendering MW_60 11-part lantern exploded diagram, cutaway & 7.5s MP4 reel")
    cfg_60 = ExplodedDiagramConfig(
        title="FLINN'S LANTERN XL 19-IN",
        subtitle="11-PART MAGNETIC & 60-LED EMBERCORE KIT",
        badge_text="3-PLATE EXPLODED KIT",
        category="lamps_led",
        azim_deg=-38.0,
        elev_deg=22.0,
        render_cutaway=True,
        render_reel=render_reel,
        still_samples=32,
    )
    results["mw60"] = generate_exploded_suite(paths["mw60_3mf"], round_dir / "mw60_exploded", cfg_60)

    # 3. Wearable Cover v2 Benchmark A: MW_304B Jester Mask
    circuit_breaker.heartbeat(STAGING_ROOT, f"{round_id}_mask_v2", "Rendering Wearable Cover v2 Benchmark A (Jester Mask)")
    cfg_mask = WearableCoverV2Config(
        model_id="MW_304B_Jester_Mask",
        title_text="HORNED JESTER\nCOSPLAY MASK",
        badge_text="WEARABLE ADULT MASK",
        sub_text="M-XL ERGONOMIC • STRAP BRIDGES",
        bottom_pills=["1-PLATE 256MM", "FREE STL + .3MF"],
        wearable_type="mask",
        stl_path=paths["mask_stl"],
        real_photo_path=paths["mask_photo"],
        mannequin_path=paths["head_mannequin"],
        category="cosplay_props",
        stl_color_rgb=(0.66, 0.86, 0.94),  # Satin ice-cyan porcelain tint: pops off dark ghost head without competing with pure-white real photo!
        stl_metallic=0.05,
        stl_roughness=0.28,
        mannequin_side="left",
        hero_target_height_frac=0.80,
        app_hero_target_height_frac=0.79,
        render_samples=36,
    )
    results["mask_v2"] = generate_wearable_cover_v2(cfg_mask, round_dir / "mw304b_mask_cover_v2")

    # 4. Wearable Cover v2 Benchmark B: MW_48AL Elven Yggdrasil Bracer
    circuit_breaker.heartbeat(STAGING_ROOT, f"{round_id}_bracer_v2", "Rendering Wearable Cover v2 Benchmark B (Yggdrasil Bracer)")
    cfg_bracer = WearableCoverV2Config(
        model_id="MW_48AL_Yggdrasil_Bracer",
        title_text="YGGDRASIL\nRUNIC BRACER",
        badge_text="ELVEN COSPLAY ARMOR",
        sub_text="SLIM 4.5MM • HIDDEN STRAP SLOTS",
        bottom_pills=["ZERO SUPPORTS", "FREE STL + .3MF"],
        wearable_type="bracer",
        stl_path=paths["bracer_stl"],
        real_photo_path=paths["bracer_photo"],
        mannequin_path=paths["forearm_mannequin"],
        category="cosplay_props",
        stl_color_rgb=(0.88, 0.68, 0.32),  # Luminous antiqued gold-bronze gleaming on dark neutral ghost forearm!
        stl_metallic=0.72,
        stl_roughness=0.26,
        mannequin_side="left",
        hero_target_height_frac=0.80,
        app_hero_target_height_frac=0.79,
        render_samples=36,
    )
    results["bracer_v2"] = generate_wearable_cover_v2(cfg_bracer, round_dir / "mw48al_bracer_cover_v2")

    # Build compact <=1560px Visual Critic Sheet
    critic_sheet = build_compact_critic_sheet(round_dir, round_id, results)

    # Automated Floor Gate Evaluation
    mp4_307_ok = (not render_reel) or bool((results["mw307"].get("reel_probe") or {}).get("valid"))
    mp4_60_ok = (not render_reel) or bool((results["mw60"].get("reel_probe") or {}).get("valid"))
    exploded_3d_ok = (
        results["mw307"]["layout_metrics"]["pairs_3d_overlap"] == 0
        and results["mw60"]["layout_metrics"]["pairs_3d_overlap"] == 0
    )
    wearable_ok = bool(results["mask_v2"]["floor_pass"] and results["bracer_v2"]["floor_pass"])
    auto_framing_score = round(
        0.5 * (results["mask_v2"]["combined_framing_score"] + results["bracer_v2"]["combined_framing_score"]),
        4,
    )

    summary = {
        "round_id": round_id,
        "elapsed_s": round(time.time() - t0, 1),
        "critic_sheet": str(critic_sheet),
        "floor_checks": {
            "mp4_307_valid": mp4_307_ok,
            "mp4_60_valid": mp4_60_ok,
            "exploded_zero_3d_overlap": exploded_3d_ok,
            "wearable_mask_floor_pass": bool(results["mask_v2"]["floor_pass"]),
            "wearable_bracer_floor_pass": bool(results["bracer_v2"]["floor_pass"]),
            "all_automated_floors_pass": bool(mp4_307_ok and mp4_60_ok and exploded_3d_ok and wearable_ok),
        },
        "automated_framing_and_clearance_score": auto_framing_score,
        "results": results,
    }
    sum_p = round_dir / "benchmark_summary.json"
    sum_p.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    # Update latest pointer JSON for pytest validation
    (STAGING_ROOT / "latest_benchmark.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    circuit_breaker.heartbeat(STAGING_ROOT, f"{round_id}_done", f"Finished {round_id} in {summary['elapsed_s']}s")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Run all 4 sprint_03_exploded_reels visual studio benchmarks")
    ap.add_argument("--round", default="R0", help="Round identifier (e.g. R0, R1, R2)")
    ap.add_argument("--no-reel", action="store_true", help="Skip MP4 rendering for fast debug")
    args = ap.parse_args()

    summary = run_all_benchmarks(args.round, render_reel=not args.no_reel)
    print(json.dumps({
        "round_id": summary["round_id"],
        "elapsed_s": summary["elapsed_s"],
        "critic_sheet": summary["critic_sheet"],
        "floor_checks": summary["floor_checks"],
        "automated_framing_and_clearance_score": summary["automated_framing_and_clearance_score"],
    }, indent=2))
    return 0 if summary["floor_checks"]["all_automated_floors_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
