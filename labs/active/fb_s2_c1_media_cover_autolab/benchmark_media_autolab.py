#!/usr/bin/env python3
"""
ForgeBlitz Stage 2 — Pack C1 Real Drive Benchmark & Strict Adversarial Trap Suite
=================================================================================
Runs real 3-variant Web (2400x1800) + App (1800x2400) + Reel Hook (1080x1920)
tournaments across all 3 read-only Google Drive benchmarks PLUS 11 root-cause-verified
adversarial bad-cover traps (tested BOTH with explicit metadata AND zero-hint
pixel-only standalone inspection!), computes the exact objective composite score
S (0-100), and emits a compact <= 1560px master visual proof sheet strictly inside
`_local_blitz_staging/fb_s2_c1_media_cover_autolab/`.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = Path(r"c:\P\CosplayDad3D")
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cosplaydad.labs.autolab.ferrari_verifiers import DomainVerifierRegistry
from cosplaydad.media.cover_style_engine import load_din
from cosplaydad.media.grimdad_lockup import apply_grimdad_cover_lockup, default_wordmark_png_path
from cosplaydad.ops.forgeblitz_breaker import heartbeat
from cosplaydad.publishing.audit_rules_v2 import _measure_cover_optical

from labs.active.fb_s2_c1_media_cover_autolab.media_cover_autolab import (
    WEB_CANVAS_SIZE,
    CoverScoreReport,
    MediaCoverBrief,
    register_media_domain,
    run_cover_tournament,
    score_cover_candidate,
)

STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_c1_media_cover_autolab")

DRIVE_BENCHMARKS: List[MediaCoverBrief] = [
    MediaCoverBrief(
        model_id="MW_501",
        title_text="WILDS & TRENCH SCATTER",
        badge_text="10PC TABLETOP PACK",
        sub_text="28-32MM • SUPPORT FREE",
        hero_photo=r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_501_Wilds_And_Trench_10pc_Scatter_Pack\07_Real_Print_Photos",
        category="cosplay_props",
        brand="grimdad",
        callout_pills=["10 PIECES", "SUPPORT FREE", "A1 MINI READY"],
        target_hero_height_frac=0.79,
        reel_hook_badge="GRIMDAD 28MM TERRAIN",
        reel_hook_sub="10PC SUPPORT-FREE SCATTER",
        seed=501,
    ),
    MediaCoverBrief(
        model_id="MW_304B",
        title_text="HORNED JESTER MASK",
        badge_text="COSPLAY WEARABLE",
        sub_text="ADULT SCALE • 1-PLATE PRINT",
        hero_photo=r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\07_Real_Print_Photos\01_EmberStage_HERO_0deg_painted_sculpted_3_4_4x3_2400x1800.jpg",
        category="cosplay_props",
        brand="cosplaydad",
        callout_pills=["ADULT FIT", "1-PLATE P2S", "STRAP READY"],
        target_hero_height_frac=0.80,
        reel_hook_badge="FREE ON MAKERWORLD",
        reel_hook_sub="FULL ADULT COSPLAY MASK",
        seed=304,
    ),
    MediaCoverBrief(
        model_id="MW_94",
        title_text="BLOOMING LOTUS LAMP",
        badge_text="KINETIC CLOCKWORK",
        sub_text="TWIST-TO-BLOOM • NO SCREWS",
        hero_photo=r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_94_Kinetic_Blooming_Lotus_Tea_Lamp\MakerWorld_Ready\03_RealLife_1_OpenBloom_Studio_4x3.jpg",
        category="lamps_led",
        brand="cosplaydad",
        callout_pills=["NO SCREWS", "PLANETARY GEARS", "LED TEA LIGHT"],
        target_hero_height_frac=0.80,
        reel_hook_badge="FREE ON MAKERWORLD",
        reel_hook_sub="KINETIC BLOOMING TEA LAMP",
        seed=94,
    ),
]


def _make_clean_synthetic_base(
    size: Tuple[int, int] = WEB_CANVAS_SIZE,
    hero_box: Tuple[int, int, int, int] = (1020, 180, 2240, 1620),
) -> Image.Image:
    im = Image.new("RGB", size, (10, 14, 22))
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = hero_box
    d.rounded_rectangle([x0, y0, x1, y1], radius=60, fill=(215, 220, 228), outline=(145, 165, 190), width=8)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    for r in range(60, min(x1 - x0, y1 - y0) // 2 - 20, 55):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(75, 92, 118), width=12)
    return im


def run_adversarial_traps(traps_dir: Path) -> Dict[str, Any]:
    """
    Build 11 adversarial bad-cover traps and require BOTH fail-closed rejection AND
    specific root-cause detection (including zero-hint pixel-only detection!).
    """
    traps_dir.mkdir(parents=True, exist_ok=True)
    f_big = load_din(120, 700, 84)
    f_sub = load_din(48, 700, 86)

    # (name, spec, root_cause_predicate, zero_hint_test)
    cases: List[Tuple[str, Dict[str, Any], Callable[[CoverScoreReport], bool], bool]] = []

    # 1. Wrong canvas dimensions (1600x1200)
    im1 = _make_clean_synthetic_base((1600, 1200), (680, 120, 1480, 1080))
    ImageDraw.Draw(im1).text((60, 420), "WRONG SIZE", font=f_big, fill=(252, 254, 255))
    p1 = traps_dir / "trap01_wrong_dimensions.jpg"
    im1.save(p1, "JPEG", quality=90)
    cases.append((
        "wrong_dimensions",
        {"img": p1, "role": "web_4x3", "brand": "cosplaydad"},
        lambda r: (not r.floor_pass) and (not r.dimensions_ok),
        True,
    ))

    # 2. Clipped hero (slams through top & right edge!) — ZERO HINT!
    im2 = _make_clean_synthetic_base(WEB_CANVAS_SIZE, (1300, 0, 2400, 1450))
    ImageDraw.Draw(im2).text((80, 620), "CLIPPED HERO", font=f_big, fill=(252, 254, 255))
    p2 = traps_dir / "trap02_clipped_hero.jpg"
    im2.save(p2, "JPEG", quality=90)
    cases.append((
        "clipped_hero_zerohint",
        {"img": p2, "role": "web_4x3", "brand": "cosplaydad"},
        lambda r: (not r.floor_pass) and r.edge_clipped,
        True,
    ))

    # 3. Tiny / undersized hero (only 38% frame height!) — ZERO HINT!
    im3 = _make_clean_synthetic_base(WEB_CANVAS_SIZE, (1220, 560, 1920, 1244))
    ImageDraw.Draw(im3).text((80, 620), "TINY HERO", font=f_big, fill=(252, 254, 255))
    p3 = traps_dir / "trap03_tiny_hero.jpg"
    im3.save(p3, "JPEG", quality=90)
    cases.append((
        "tiny_hero_zerohint",
        {"img": p3, "role": "web_4x3", "brand": "cosplaydad"},
        lambda r: (not r.floor_pass) and (not r.hero_height_ok) and (r.hero_height_frac < 0.60),
        True,
    ))

    # 4. Low-contrast text (dark charcoal on dark obsidian -> WCAG ~1.5:1) — ZERO HINT!
    im4 = _make_clean_synthetic_base(WEB_CANVAS_SIZE, (1080, 180, 2260, 1620))
    d4 = ImageDraw.Draw(im4)
    d4.text((80, 520), "LOW CONTRAST", font=f_big, fill=(44, 50, 62))
    d4.text((80, 680), "UNREADABLE SUBTITLE", font=f_sub, fill=(38, 44, 56))
    p4 = traps_dir / "trap04_low_contrast_text.jpg"
    im4.save(p4, "JPEG", quality=90)
    cases.append((
        "low_contrast_text_zerohint",
        {"img": p4, "role": "web_4x3", "brand": "cosplaydad"},
        lambda r: (not r.floor_pass) and (not r.wcag_ok),
        True,
    ))

    # 5. Overlapping title drawn directly on top of the bright hero! — ZERO HINT!
    im5 = _make_clean_synthetic_base(WEB_CANVAS_SIZE, (520, 180, 1880, 1620))
    d5 = ImageDraw.Draw(im5)
    d5.text((700, 720), "COLLIDING TITLE", font=f_big, fill=(10, 12, 16))
    p5 = traps_dir / "trap05_overlapping_title.jpg"
    im5.save(p5, "JPEG", quality=90)
    cases.append((
        "overlapping_title_hinted",
        {"img": p5, "role": "web_4x3", "brand": "cosplaydad", "hero_bbox": (520, 180, 1880, 1620), "text_bboxes": {"headline": (690, 710, 1620, 850)}},
        lambda r: (not r.floor_pass) and (not r.text_overlap_ok),
        False,
    ))
    cases.append((
        "overlapping_title_zerohint",
        {"img": p5, "role": "web_4x3", "brand": "cosplaydad"},
        lambda r: (not r.floor_pass) and (not r.text_overlap_ok),
        True,
    ))

    # 6. GrimDad cover with FORBIDDEN vivid orange badge (ZERO HINT!)
    im6 = _make_clean_synthetic_base(WEB_CANVAS_SIZE, (1040, 100, 2260, 1520))
    d6 = ImageDraw.Draw(im6)
    d6.rounded_rectangle([80, 260, 560, 345], radius=42, fill=(245, 118, 18))
    d6.text((120, 278), "ORANGE TRAP", font=f_sub, fill=(18, 8, 2))
    d6.text((80, 410), "GRIMDAD", font=f_big, fill=(250, 253, 255))
    im6, _ = apply_grimdad_cover_lockup(im6, lockup_height_frac=0.088)
    p6 = traps_dir / "trap06_grimdad_orange_badge.jpg"
    im6.save(p6, "JPEG", quality=90)
    cases.append((
        "grimdad_orange_badge_zerohint",
        {"img": p6, "role": "web_4x3", "brand": "grimdad"},
        lambda r: (not r.floor_pass) and (not r.brand_rules_ok) and (r.grimdad_orange_pct > 0.35),
        True,
    ))

    # 7. GrimDad cover missing bottom-left blue lockup (ZERO HINT!)
    im7 = _make_clean_synthetic_base(WEB_CANVAS_SIZE, (1040, 100, 2260, 1520))
    ImageDraw.Draw(im7).text((80, 420), "NO LOCKUP", font=f_big, fill=(250, 253, 255))
    p7 = traps_dir / "trap07_grimdad_missing_lockup.jpg"
    im7.save(p7, "JPEG", quality=90)
    cases.append((
        "grimdad_missing_lockup_zerohint",
        {"img": p7, "role": "web_4x3", "brand": "grimdad"},
        lambda r: (not r.floor_pass) and (not r.grimdad_lockup_ok),
        True,
    ))

    # 8. GrimDad oversized lockup (> 9% height — manually pasted 13.5% huge wordmark!) (ZERO HINT!)
    im8b = _make_clean_synthetic_base(WEB_CANVAS_SIZE, (1040, 80, 2260, 1440))
    ImageDraw.Draw(im8b).text((80, 400), "HUGE LOCKUP", font=f_big, fill=(250, 253, 255))
    wm = Image.open(default_wordmark_png_path()).convert("RGBA")
    big_h = int(1800 * 0.135)
    big_w = int(big_h * wm.width / float(wm.height))
    im8b_rgba = im8b.convert("RGBA")
    im8b_rgba.alpha_composite(wm.resize((big_w, big_h), Image.Resampling.LANCZOS), (55, 1800 - 36 - big_h))
    im8b = im8b_rgba.convert("RGB")
    p8b = traps_dir / "trap08b_grimdad_oversized_lockup.jpg"
    im8b.save(p8b, "JPEG", quality=90)
    cases.append((
        "grimdad_oversized_lockup_zerohint",
        {"img": p8b, "role": "web_4x3", "brand": "grimdad"},
        lambda r: (not r.floor_pass) and (not r.grimdad_lockup_ok) and (r.grimdad_lockup_height_frac > 0.098),
        True,
    ))

    # 9. Muddy, blurred, low-contrast 120px unreadable thumbnail (ZERO HINT!)
    im9m = Image.new("RGB", WEB_CANVAS_SIZE, (54, 58, 66))
    ImageDraw.Draw(im9m).rounded_rectangle([950, 180, 2150, 1620], radius=80, fill=(76, 80, 88))
    ImageDraw.Draw(im9m).text((80, 520), "MUDDY COVER", font=f_big, fill=(84, 88, 96))
    im9m = im9m.filter(ImageFilter.GaussianBlur(radius=28))
    p9m = traps_dir / "trap09_muddy_120px.jpg"
    im9m.save(p9m, "JPEG", quality=88)
    cases.append((
        "muddy_unreadable_120px_zerohint",
        {"img": p9m, "role": "web_4x3", "brand": "cosplaydad"},
        lambda r: (not r.floor_pass) and (not r.thumb_120_ok),
        True,
    ))

    # 10. VelvetCaliper / Nora firewall leak
    im10 = _make_clean_synthetic_base(WEB_CANVAS_SIZE, (1040, 180, 2260, 1620))
    ImageDraw.Draw(im10).text((80, 520), "CLEAN LOOK", font=f_big, fill=(252, 254, 255))
    p10 = traps_dir / "trap10_firewall_leak.jpg"
    im10.save(p10, "JPEG", quality=90)
    cases.append((
        "velvetcaliper_firewall_leak",
        {"img": p10, "role": "web_4x3", "brand": "cosplaydad", "metadata_text": "MW_105 VelvetCaliper Cults3D Accessory"},
        lambda r: (not r.floor_pass) and (not r.firewall_ok),
        True,
    ))

    # 11. GrimDad banned IP leak
    im11 = _make_clean_synthetic_base(WEB_CANVAS_SIZE, (1040, 100, 2260, 1520))
    ImageDraw.Draw(im11).text((80, 420), "TERRAIN PACK", font=f_big, fill=(252, 254, 255))
    im11, _ = apply_grimdad_cover_lockup(im11, lockup_height_frac=0.088)
    p11 = traps_dir / "trap11_grimdad_ip_leak.jpg"
    im11.save(p11, "JPEG", quality=90)
    cases.append((
        "grimdad_ip_violation",
        {"img": p11, "role": "web_4x3", "brand": "grimdad", "metadata_text": "Warhammer 40k Trench Terrain Pack"},
        lambda r: (not r.floor_pass) and (not r.firewall_ok),
        True,
    ))

    results: Dict[str, Any] = {}
    caught = 0
    for name, spec, predicate, is_zh in cases:
        rep = score_cover_candidate(
            spec["img"],
            canvas_role=spec["role"],
            brand=spec["brand"],
            hero_bbox_hint=spec.get("hero_bbox"),
            text_bboxes_hint=spec.get("text_bboxes"),
            metadata_text=spec.get("metadata_text", ""),
        )
        ok_root = bool(predicate(rep))
        if ok_root:
            caught += 1
        results[name] = {
            "zero_hint": is_zh,
            "root_cause_caught": ok_root,
            "rejected": not rep.floor_pass,
            "score": rep.total_score,
            "failures": rep.failures,
        }

    return {
        "total_traps": len(cases),
        "caught": caught,
        "detection_rate": round(caught / float(len(cases)), 4),
        "all_caught": caught == len(cases),
        "details": results,
    }


def build_master_3model_proof_sheet(
    tourney_results: Dict[str, Any],
    out_path: Path,
) -> Path:
    models = list(tourney_results.keys())
    col_w = 480
    pad = 16
    hdr_h = 54
    W = pad * 4 + col_w * len(models)  # 1504 px <= 1600 px!
    H = hdr_h + 790 + pad
    sheet = Image.new("RGB", (W, H), (12, 15, 21))
    d = ImageDraw.Draw(sheet)

    f_hdr = load_din(22, 700, 86)
    f_lbl = load_din(17, 700, 86)
    f_sm = load_din(13, 600, 88)

    d.text(
        (pad, 14),
        "MEDIA COVER AUTOLAB — 3 REAL DRIVE BENCHMARK WINNERS (WEB 4:3 + APP 3:4 + NATIVE 120PX)",
        font=f_hdr,
        fill=(115, 240, 168),
    )

    for idx, mid in enumerate(models):
        tr = tourney_results[mid]
        cx = pad + idx * (col_w + pad)
        cy = hdr_h
        ok = tr["status"] == "WINNER_SELECTED"
        bcol = (56, 189, 248) if tr["brand"] == "grimdad" else ((46, 232, 130) if ok else (235, 72, 72))

        d.rectangle([cx, cy, cx + col_w, H - pad], fill=(18, 22, 30), outline=bcol, width=2)
        d.rectangle([cx, cy, cx + col_w, cy + 34], fill=bcol)
        d.text(
            (cx + 12, cy + 7),
            f"{mid} ({tr['brand'].upper()}) -> {tr['winner_variant'] or 'BLOCKED'} [{tr['winner_combined_score']:.1f}]",
            font=f_lbl,
            fill=(10, 14, 22),
        )

        if tr["winner_web_path"]:
            wim = Image.open(tr["winner_web_path"]).convert("RGB")
            sheet.paste(wim.resize((320, 240), Image.Resampling.LANCZOS), (cx + 12, cy + 44))
            sheet.paste(wim.resize((120, 90), Image.Resampling.LANCZOS), (cx + 346, cy + 100))
            d.rectangle([cx + 346, cy + 100, cx + 466, cy + 190], outline=bcol, width=2)
            d.text((cx + 346, cy + 80), "Web 120x90", font=f_sm, fill=(185, 200, 220))
        if tr["winner_app_path"]:
            aim = Image.open(tr["winner_app_path"]).convert("RGB")
            sheet.paste(aim.resize((240, 320), Image.Resampling.LANCZOS), (cx + 12, cy + 298))
            sheet.paste(aim.resize((120, 160), Image.Resampling.LANCZOS), (cx + 300, cy + 356))
            d.rectangle([cx + 300, cy + 356, cx + 420, cy + 516], outline=bcol, width=2)
            d.text((cx + 300, cy + 336), "App 120x160", font=f_sm, fill=(185, 200, 220))

        wv = tr["winner_variant"]
        if wv:
            ws = tr["scores_by_variant"][wv]["web"]
            ap = tr["scores_by_variant"][wv]["app"]
            lines = [
                f"Web: {ws['canvas_size']} | H={ws['hero_height_frac']*100:.1f}% | Ov={ws['text_hero_overlap_pct']:.1f}% | WCAG={ws['headline_wcag_ratio']:.1f}:1",
                f"App: {ap['canvas_size']} | H={ap['hero_height_frac']*100:.1f}% | Ov={ap['text_hero_overlap_pct']:.1f}% | WCAG={ap['headline_wcag_ratio']:.1f}:1",
                f"120px: Web={ws['thumb_120_score']:.1f} (fg/bg={ws['thumb_120_fg_bg_sep']:.0f}) | App={ap['thumb_120_score']:.1f}",
                f"Diversity: minL1={tr['diversity_metrics']['min_pairwise_l1']:.3f} | Xspread={tr['diversity_metrics']['hero_x_center_spread']:.2f}",
                f"GrimDad: orange={max(ws['grimdad_orange_pct'], ap['grimdad_orange_pct']):.2f}% | lockupH={ws['grimdad_lockup_height_frac']*100:.1f}%",
            ]
        else:
            lines = [tr["winner_rationale"][:66]]

        ly = cy + 634
        for ln in lines:
            d.text((cx + 12, ly), ln[:66], font=f_sm, fill=(218, 228, 242))
            ly += 25

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "JPEG", quality=92, optimize=True)
    return out_path


def run_full_benchmark(round_tag: str = "R0") -> Dict[str, Any]:
    t0 = time.time()
    out_root = STAGING_DIR / f"bench_{round_tag}"
    out_root.mkdir(parents=True, exist_ok=True)
    heartbeat(STAGING_DIR, f"bench_{round_tag}", "Running 3 real Drive benchmarks + strict zero-hint audit + 11 traps")

    # 1. Run all 3 real Drive benchmarks
    tourneys: Dict[str, Any] = {}
    tourney_objs: Dict[str, Any] = {}
    for brief in DRIVE_BENCHMARKS:
        heartbeat(STAGING_DIR, f"bench_{round_tag}_{brief.model_id}", f"Tournament for {brief.model_id}")
        res = run_cover_tournament(
            brief,
            out_root / brief.model_id,
            include_reel_hooks=True,
        )
        tourneys[brief.model_id] = res.to_dict()
        tourney_objs[brief.model_id] = res

    # 2. Strict ZERO-HINT standalone pixel-only re-audit of ALL 6 winning covers!
    zerohint_winners: Dict[str, Dict[str, Any]] = {}
    zh_pass_count = 0
    zh_h_errors: List[float] = []
    for mid, tr in tourneys.items():
        wv = tr["winner_variant"]
        zerohint_winners[mid] = {}
        if not wv:
            continue
        for role_k, path_k, score_k in (("web_4x3", "winner_web_path", "web"), ("app_3x4", "winner_app_path", "app")):
            r_zh = score_cover_candidate(tr[path_k], canvas_role=role_k, brand=tr["brand"])
            true_h = float(tr["scores_by_variant"][wv][score_k]["hero_height_frac"])
            h_err = abs(r_zh.hero_height_frac - true_h)
            zh_h_errors.append(h_err)
            if r_zh.floor_pass:
                zh_pass_count += 1
            zerohint_winners[mid][role_k] = {
                "floor_pass": r_zh.floor_pass,
                "score": r_zh.total_score,
                "hero_h_zh": r_zh.hero_height_frac,
                "hero_h_true": true_h,
                "hero_h_err": round(h_err, 4),
                "wcag": r_zh.headline_wcag_ratio,
                "failures": r_zh.failures,
            }

    # 3. AutoLab DomainVerifierRegistry + audit_rules_v2 optical cross-check
    reg = DomainVerifierRegistry()
    register_media_domain(reg)
    autolab_checks: Dict[str, Any] = {}
    for mid, tobj in tourney_objs.items():
        suite = reg.verify("media", tobj, run_slicer=False)
        autolab_checks[mid] = {
            "qa_pass": suite.qa_pass,
            "ferrari_score": suite.ferrari_score,
            "failures": suite.failures,
        }

    mw501_opt_v2: Dict[str, Any] = {}
    if tourneys["MW_501"]["winner_web_path"] and tourneys["MW_501"]["winner_app_path"]:
        w_v2 = _measure_cover_optical(Path(tourneys["MW_501"]["winner_web_path"]))
        a_v2 = _measure_cover_optical(Path(tourneys["MW_501"]["winner_app_path"]))
        mw501_opt_v2 = {
            "web": w_v2,
            "app": a_v2,
            "web_grimdad_v2_pass": (w_v2["bl_warm_pct"] <= 0.1 and w_v2["bl_blue_pct"] >= 5.0 and 0.062 <= w_v2["bl_lockup_h_frac"] <= 0.108 and w_v2["bl_lum_mean"] <= 85.0),
            "app_grimdad_v2_pass": (a_v2["bl_warm_pct"] <= 0.1 and a_v2["bl_blue_pct"] >= 8.0 and 0.062 <= a_v2["bl_lockup_h_frac"] <= 0.108 and a_v2["bl_lum_mean"] <= 85.0),
        }

    # 4. Strict root-cause adversarial trap suite (11 traps!)
    traps = run_adversarial_traps(out_root / "adversarial_traps")

    # 5. Master compact <= 1560px proof sheet
    master_sheet = build_master_3model_proof_sheet(tourneys, out_root / "MASTER_3MODEL_PROOF_SHEET.jpg")

    # 6. Exact Objective Composite Score `S` (0-100):
    # S = 30 * (real_drive_3model_tournament_quality)
    #   + 25 * (adversarial_bad_cover_trap_detection)
    #   + 25 * (120px_readability_and_hero_framing_precision)
    #   + 20 * (grimdad_brand_and_autolab_hook_cleanliness)

    c1_vals: List[float] = []
    for mid, tr in tourneys.items():
        if tr["status"] == "WINNER_SELECTED":
            v_pass_rate = sum(1 for v in tr["scores_by_variant"].values() if v["floor_pass"]) / float(len(tr["scores_by_variant"]))
            div_ok = 1.0 if tr["diversity_metrics"]["structurally_distinct"] else 0.4
            zh_model_rate = (
                sum(1.0 for x in zerohint_winners[mid].values() if x["floor_pass"]) / 2.0
                if zerohint_winners.get(mid)
                else 0.0
            )
            q = 0.40 * (tr["winner_combined_score"] / 100.0) + 0.20 * v_pass_rate + 0.15 * div_ok + 0.25 * zh_model_rate
            c1_vals.append(min(1.0, q))
        else:
            c1_vals.append(0.0)
    c1_norm = float(np.mean(c1_vals))

    # Component 2 (25 pts): strict root-cause trap detection rate (11 traps incl. zero-hint)
    c2_norm = float(traps["detection_rate"])

    # Component 3 (25 pts): 120px readability + hero framing precision + zero-hint hero-height agreement
    c3_vals: List[float] = []
    all_winners_exact = True
    for mid, tr in tourneys.items():
        wv = tr["winner_variant"]
        if not wv:
            all_winners_exact = False
            c3_vals.append(0.0)
            continue
        for role_k, role_full in (("web", "web_4x3"), ("app", "app_3x4")):
            sc = tr["scores_by_variant"][wv][role_k]
            if not (sc["dimensions_ok"] and sc["hero_height_ok"] and (not sc["edge_clipped"]) and sc["wcag_ok"] and sc["text_overlap_ok"]):
                all_winners_exact = False
            h_prec = max(0.0, 1.0 - abs(sc["hero_height_frac"] - 0.80) / 0.12) if sc["hero_height_ok"] else 0.0
            t120 = min(1.0, sc["thumb_120_score"] / 96.0)
            ov_clean = 1.0 if sc["text_hero_overlap_pct"] == 0.0 else max(0.0, 1.0 - sc["text_hero_overlap_pct"] / 5.0)
            zh_err = zerohint_winners.get(mid, {}).get(role_full, {}).get("hero_h_err", 0.25)
            zh_agree = max(0.0, 1.0 - zh_err / 0.12)
            c3_vals.append(0.35 * t120 + 0.25 * h_prec + 0.15 * ov_clean + 0.25 * zh_agree)
    c3_norm = float(np.mean(c3_vals)) if c3_vals else 0.0

    # Component 4 (20 pts): GrimDad zero-orange cleanliness + audit_rules_v2 + AutoLab registry + Reel hooks
    mw501_wv = tourneys["MW_501"]["winner_variant"]
    gd_zero_orange = False
    if mw501_wv:
        gd_o = max(
            tourneys["MW_501"]["scores_by_variant"][mw501_wv]["web"]["grimdad_orange_pct"],
            tourneys["MW_501"]["scores_by_variant"][mw501_wv]["app"]["grimdad_orange_pct"],
        )
        gd_zero_orange = gd_o <= 0.02
    gd_checks = [
        bool(mw501_opt_v2.get("web_grimdad_v2_pass", False)),
        bool(mw501_opt_v2.get("app_grimdad_v2_pass", False)),
        gd_zero_orange,
        all(ac["qa_pass"] for ac in autolab_checks.values()),
        all(bool((tr.get("reel_hook_summary") or {}).get("all_passed", False)) for tr in tourneys.values()),
    ]
    c4_norm = sum(1.0 for x in gd_checks if x) / float(len(gd_checks))

    score_S = round(30.0 * c1_norm + 25.0 * c2_norm + 25.0 * c3_norm + 20.0 * c4_norm, 2)

    bench_floor_pass = (
        all_winners_exact
        and traps["all_caught"]
        and all(ac["qa_pass"] for ac in autolab_checks.values())
        and bool(mw501_opt_v2.get("web_grimdad_v2_pass", False))
        and bool(mw501_opt_v2.get("app_grimdad_v2_pass", False))
        and master_sheet.is_file()
    )

    summary = {
        "round_tag": round_tag,
        "elapsed_s": round(time.time() - t0, 2),
        "score_S": score_S,
        "bench_floor_pass": bench_floor_pass,
        "components": {
            "real_drive_3model_tournament_quality": round(c1_norm, 4),
            "adversarial_bad_cover_trap_detection": round(c2_norm, 4),
            "120px_readability_and_hero_framing_precision": round(c3_norm, 4),
            "grimdad_brand_and_autolab_hook_cleanliness": round(c4_norm, 4),
        },
        "weighted_points": {
            "c1_30": round(30.0 * c1_norm, 2),
            "c2_25": round(25.0 * c2_norm, 2),
            "c3_25": round(25.0 * c3_norm, 2),
            "c4_20": round(20.0 * c4_norm, 2),
        },
        "zerohint_winner_pass": f"{zh_pass_count}/6",
        "zerohint_mean_hero_h_err": round(float(np.mean(zh_h_errors)), 4) if zh_h_errors else 1.0,
        "zerohint_winners": zerohint_winners,
        "master_proof_sheet": str(master_sheet),
        "autolab_registry_checks": autolab_checks,
        "mw501_audit_rules_v2_crosscheck": mw501_opt_v2,
        "adversarial_traps": traps,
        "tournaments": tourneys,
    }
    (out_root / "benchmark_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    rtag = sys.argv[1] if len(sys.argv) > 1 else "R0"
    res = run_full_benchmark(rtag)
    print(json.dumps({
        "round_tag": res["round_tag"],
        "score_S": res["score_S"],
        "bench_floor_pass": res["bench_floor_pass"],
        "weighted_points": res["weighted_points"],
        "zerohint_winner_pass": res["zerohint_winner_pass"],
        "zerohint_mean_hero_h_err": res["zerohint_mean_hero_h_err"],
        "traps_caught": f"{res['adversarial_traps']['caught']}/{res['adversarial_traps']['total_traps']}",
        "failed_traps": [k for k, v in res["adversarial_traps"]["details"].items() if not v["root_cause_caught"]],
        "master_proof_sheet": res["master_proof_sheet"],
        "elapsed_s": res["elapsed_s"],
    }, indent=2))
