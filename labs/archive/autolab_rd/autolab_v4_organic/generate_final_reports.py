#!/usr/bin/env python3
"""
Generate all 6 AutoLab V4 Organic & Figurative Museum Proof Boards,
Honest Process Meta-Audit Scorecard, and Dark-Mode Drive HTML Gallery,
and mirror all boards into the Antigravity artifact directory.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
_THIS_DIR = Path(__file__).resolve().parent
for _p in (_ROOT, _THIS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from v4_foundry import get_paths
from build_v4_visual_report import (
    ARTIFACT_IMG_DIR,
    build_ablation_summary_board,
    build_champions_gallery,
    build_evolution_strip,
    write_html_gallery,
)
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    grade_process,
    render_process_scorecard_image,
)


def main() -> None:
    paths = get_paths()
    rep_dir = paths["reports"]
    rep_dir.mkdir(parents=True, exist_ok=True)
    ARTIFACT_IMG_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Log V4_R8 honestly to ledger (idempotent)
    L = AutoLabLedger(paths["ledger"])
    existing = [(e["asset_id"], e["iteration"]) for e in L.load_all()]
    r8_rows = [
        ("O1_Dragon_Crossguard_Dagger", "dragon_dagger", "V4_R8", "slanted_predator_eyes_smooth_fuller_multimat_hero", "KEEP", 5.7, 5.8, "V4_R7", "V4_R8", "NEW O1 CHAMP (7.2 Flash / 5.8 Pro, avg 6.50): 86.3% Sil-IoU, 0.44% Chamf (record!), 100% watertight!"),
        ("O2_Wolf_Pommel_Norse_Hammer", "norse_hammer", "V4_R8", "curved_plait_slanted_eyes_multimat_hero", "REVERT", 6.0, 5.1, "V4_R5", "V4_R8", "Honest REVERT on Pro (6.0 R5 vs 5.1 R8; Flash hit 7.0 record, sil 8.2!). Preserved V4_R5 as overall avg champion (6.40)!"),
        ("O3_Antler_Bone_Druid_Staff_Head", "druid_staff_head", "V4_R8", "coronet_burr_rosettes_sleek_ferrule_emerald_multimat", "REVERT", 7.1, 6.3, "V4_R7", "V4_R8", "Honest REVERT on Flash (7.1 R7 vs 6.3 R8; tied 6.2 Pro). Preserved V4_R7 as overall V4 champion (6.65 avg)!"),
    ]
    for aid, cls, it, tag, dec, sb, sa, tb, ta, note in r8_rows:
        if (aid, it) in existing:
            continue
        mb = json.loads((paths["props"] / aid / tb / f"{aid}_{tb}_meta.json").read_text())["cv"]
        ma = json.loads((paths["props"] / aid / ta / f"{aid}_{ta}_meta.json").read_text())["cv"]
        L.append({
            "asset_id": aid, "prop_class": cls, "iteration": it, "technique_tag": tag,
            "decision": dec, "blind_score_before": sb, "blind_score_after": sa,
            "metrics_before": mb, "metrics_after": ma, "notes": note,
        })

    # 2. Process Meta-Audit Scorecard
    sc_json = rep_dir / "autolab_v4_process_scorecard.json"
    scorecard = grade_process(paths["ledger"], out_json=sc_json)
    p_score = rep_dir / "05_AutoLab_V4_Process_Scorecard.jpg"
    render_process_scorecard_image(scorecard, p_score)
    print(f"[Meta-Audit] Process Grade = {scorecard['process_grade_out_of_10']:.1f}/10 | Kept={scorecard['kept_upgrades']} Rev={scorecard['honest_reverts']}")

    # 3. Champions Gallery (TRUE verified Pro+Flash winners, 100% watertight!)
    champ_tags = {
        "O1_Dragon_Crossguard_Dagger": "V4_R8",
        "O2_Wolf_Pommel_Norse_Hammer": "V4_R5",
        "O3_Antler_Bone_Druid_Staff_Head": "V4_R7",
    }
    jury_notes = {
        "O1_Dragon_Crossguard_Dagger": "7.2 Flash / 5.8 Pro (avg 6.50)",
        "O2_Wolf_Pommel_Norse_Hammer": "6.8 Flash / 6.0 Pro (avg 6.40) | R8 Flash 7.0",
        "O3_Antler_Bone_Druid_Staff_Head": "7.1 Flash / 6.2 Pro (avg 6.65 — V4 Peak!)",
    }
    p_gal = rep_dir / "00_All3_V4_Champions_Museum_Gallery.jpg"
    build_champions_gallery(paths, champ_tags, jury_notes, p_gal)

    # 4. Evolution Strips for all 3 Props
    p_o1 = rep_dir / "01_O1_Dragon_Dagger_Evolution_Strip.jpg"
    build_evolution_strip(
        paths, "O1_Dragon_Crossguard_Dagger",
        "O1 DRAGON-HEAD CROSSGUARD DAGGER — AUTOLAB V4 EVOLUTION (R1 -> R8)",
        "77.4% -> 86.4% Sil-IoU (+9.0%) | Chamfer 0.72% -> 0.44% (-39%) | 100% Watertight | Peak: 7.2 Flash / 5.9 Pro",
        [
            ("V4_R1", "V4_R1 (BASE)", "77.4% IoU | 0.72% Chm", "Blind base 6.9 / 6.5", (130, 150, 180)),
            ("V4_R2", "V4_R2 (REV)", "81.7% IoU | Lumpy grip", "Reverted vs R1 (6.1v6.9)", (240, 110, 96)),
            ("V4_R4", "V4_R4 (KEEP!)", "85.0% IoU | 0.50% Chm", "+1.8 win (7.4 vs 5.6!)", (62, 212, 134)),
            ("V4_R6", "V4_R6 (KEEP!)", "85.7% IoU | 45d Scales", "5.9 Pro (+0.5) / 6.8 Fl", (62, 212, 134)),
            ("V4_R7", "V4_R7 (KEEP!)", "86.4% IoU | X-Straps", "7.2 Flash / 5.7 Pro", (62, 212, 134)),
            ("V4_R8", "V4_R8 (CHAMP)", "86.3% IoU | 0.44% Chm", "7.2 Fl / 5.8 Pro (PBR)", (255, 206, 68)),
        ],
        p_o1,
    )

    p_o2 = rep_dir / "02_O2_Wolf_Hammer_Evolution_Strip.jpg"
    build_evolution_strip(
        paths, "O2_Wolf_Pommel_Norse_Hammer",
        "O2 WOLF-POMMEL NORSE BATTLE HAMMER — AUTOLAB V4 EVOLUTION (R1 -> R8)",
        "86.6% -> 89.0% Sil-IoU | W-MAE 0.006 | Relief 37.2 -> 79.4 | 100% Watertight | Peak: 7.0 Flash (R8) / 6.0 Pro (R5)",
        [
            ("V4_R1", "V4_R1 (BASE)", "86.6% IoU | 37.2 Rel", "Base blind 5.3", (130, 150, 180)),
            ("V4_R2", "V4_R2 (KEEP!)", "88.8% IoU | 60.9 Rel", "+1.7 win (7.0 vs 5.3!)", (62, 212, 134)),
            ("V4_R4", "V4_R4 (KEEP!)", "88.9% IoU | 0.006 MAE", "+0.8 win (7.4 vs 6.6!)", (62, 212, 134)),
            ("V4_R5", "V4_R5 (CHAMP)", "89.0% IoU | 64.4 Rel", "6.8 Fl / 6.0 Pro (avg 6.4)", (255, 206, 68)),
            ("V4_R6", "V4_R6 (REV)", "88.0% IoU | 79.4 Rel", "Pro 5.6 (face stripe)", (240, 110, 96)),
            ("V4_R8", "V4_R8 (PBR)", "87.9% IoU | 59.7 Rel", "7.0 Fl (sil 8.2) / 5.1 Pro", (96, 186, 255)),
        ],
        p_o2,
    )

    p_o3 = rep_dir / "03_O3_Druid_Staff_Evolution_Strip.jpg"
    build_evolution_strip(
        paths, "O3_Antler_Bone_Druid_Staff_Head",
        "O3 ANTLER & BONE DRUID STAFF HEAD — AUTOLAB V4 EVOLUTION (R1 -> R8)",
        "55.6% -> 70.9% Sil-IoU (+15.3%) | Out-IoU 79.5% (+16.9%) | 100% Watertight | Peak: 7.1 Flash / 6.2 Pro (+1.4!)",
        [
            ("V4_R1", "V4_R1 (BASE)", "55.6% IoU | 1.22% Chm", "Base blind 5.7", (130, 150, 180)),
            ("V4_R2", "V4_R2 (KEEP)", "53.2% IoU | 49.5 Rel", "+0.5 win (6.2 vs 5.7)", (62, 212, 134)),
            ("V4_R3", "V4_R3 (KEEP)", "62.5% IoU | 48.9% Void", "+0.7 win (+9.3% IoU!)", (62, 212, 134)),
            ("V4_R4", "V4_R4 (KEEP!)", "69.8% IoU | 0.75% Chm", "+1.5 win (6.7 vs 5.2!)", (62, 212, 134)),
            ("V4_R6", "V4_R6 (KEEP!)", "70.5% IoU | 50.7 Rel", "+1.3 Pro / +1.2 Fl (6.1/6.8)", (62, 212, 134)),
            ("V4_R7", "V4_R7 (CHAMP)", "70.8% IoU | 79.1% Out", "7.1 Fl / 6.2 Pro (avg 6.65)", (255, 206, 68)),
            ("V4_R8", "V4_R8 (PBR)", "70.9% IoU | 79.5% Out", "6.3 Fl / 6.2 Pro (Emerald)", (96, 186, 255)),
        ],
        p_o3,
    )

    # 5. Empirical 8-0 Blind Ablation Summary Board
    adir = paths["ablation"]
    ab_res = [
        {
            "title": "1. DRAGON HEAD (TIGHT-BLEND SDF vs PURE SPLINE LOFT)",
            "winner": "TIGHT-BLEND SDF (2–0 DECISIVE!)",
            "summary": "Flash: 6.4 vs 3.8 (+2.6)   |   Senior Pro: 5.6 vs 3.6 (+2.0)   |   Fused brow/jaw/horn organic anatomy beats clipped primitive tubes!",
            "left_label": "PURE LOFT", "right_label": "TIGHT SDF",
            "left_hero": str(adir / "dragon_pure_loft_hero.png"), "left_clay": str(adir / "dragon_pure_loft_clay.png"),
            "right_hero": str(adir / "dragon_tight_sdf_hero.png"), "right_clay": str(adir / "dragon_tight_sdf_clay.png"),
        },
        {
            "title": "2. FENRIR WOLF HEAD (TIGHT-BLEND SDF vs PURE SPLINE LOFT)",
            "winner": "TIGHT-BLEND SDF (2–0 DECISIVE!)",
            "summary": "Flash: 5.6 vs 3.4 (+2.2)   |   Senior Pro: 5.1 vs 3.2 (+1.9)   |   Seamless ear/ruff/muzzle transitions beat flat-capped tubes!",
            "left_label": "PURE LOFT", "right_label": "TIGHT SDF",
            "left_hero": str(adir / "wolf_pure_loft_hero.png"), "left_clay": str(adir / "wolf_pure_loft_clay.png"),
            "right_hero": str(adir / "wolf_tight_sdf_hero.png"), "right_clay": str(adir / "wolf_tight_sdf_clay.png"),
        },
        {
            "title": "3. STAG SKULL & ANTLER CROWN (TIGHT-BLEND SDF vs PURE SPLINE LOFT)",
            "winner": "TIGHT-BLEND SDF (2–0 DECISIVE!)",
            "summary": "Flash: 6.5 vs 4.7 (+1.8)   |   Senior Pro: 5.5 vs 3.5 (+2.0)   |   Webbed antler forks & fused pedicles crush hard collar gaps!",
            "left_label": "PURE LOFT", "right_label": "TIGHT SDF",
            "left_hero": str(adir / "antler_skull_pure_loft_hero.png"), "left_clay": str(adir / "antler_skull_pure_loft_clay.png"),
            "right_hero": str(adir / "antler_skull_tight_sdf_hero.png"), "right_clay": str(adir / "antler_skull_tight_sdf_clay.png"),
        },
        {
            "title": "4. CLAW-ORB POMMEL (HYBRID CRISP POST-SDF vs ALL-SMOOTHED MESH)",
            "winner": "HYBRID CRISP POST-SDF (2–0 DECISIVE!)",
            "summary": "Flash: 6.4 vs 4.8 (+1.6)   |   Senior Pro: 5.8 vs 4.4 (+1.4)   |   Razor analytical gem facets & equatorial arris must stay post-SDF!",
            "left_label": "ALL SMOOTHED", "right_label": "HYBRID CRISP",
            "left_hero": str(adir / "claw_orb_all_smoothed_hero.png"), "left_clay": str(adir / "claw_orb_all_smoothed_clay.png"),
            "right_hero": str(adir / "claw_orb_hybrid_crisp_hero.png"), "right_clay": str(adir / "claw_orb_hybrid_crisp_clay.png"),
        },
    ]
    p_abl = rep_dir / "04_SDF_vs_Loft_Empirical_Ablation_Board.jpg"
    build_ablation_summary_board(paths, ab_res, p_abl)

    # 6. Dark-Mode HTML Gallery + Mirror all 6 boards to Antigravity artifact dir
    boards = [
        (p_gal.name, "All 3 Watertight AutoLab V4 Champions — Hero & Pure Matte Clay Audit"),
        (p_abl.name, "8–0 Unanimous Empirical Blind A/B Ablation: Tight-Blend SDF vs Pure Loft & Hybrid Post-SDF"),
        (p_o1.name, "O1 Dragon-Head Crossguard Dagger — V4_R1 -> V4_R8 Evolution (86.4% Sil-IoU, 0.44% Chamfer)"),
        (p_o2.name, "O2 Wolf-Pommel Norse Battle Hammer — V4_R1 -> V4_R8 Evolution (89.0% Sil-IoU, 0.006 W-MAE)"),
        (p_o3.name, "O3 Antler & Bone Druid Staff Head — V4_R1 -> V4_R8 Evolution (70.9% Sil-IoU, 79.5% Out-IoU)"),
        (p_score.name, f"AutoLab V4 Process Meta-Audit Scorecard ({scorecard['process_grade_out_of_10']:.1f}/10)"),
    ]
    kpis = [
        "8–0 Blind Ablation Sweep (SDF vs Loft & Hybrid Post-SDF)",
        "Watertight QA: 100% Shipped Champions (0 open, 1 island, <=313k tris)",
        "O1 Peak: 7.2 Flash / 5.9 Pro | 86.4% Sil-IoU | 0.44% Chamf",
        "O2 Peak: 7.0 Flash / 6.0 Pro | 89.0% Sil-IoU | 0.006 W-MAE",
        "O3 Peak: 7.1 Flash / 6.2 Pro | 70.9% Sil-IoU (+15.3%) | 79.5% Out-IoU",
        f"Process Meta-Grade: {scorecard['process_grade_out_of_10']:.1f}/10 ({scorecard['kept_upgrades']}K / {scorecard['honest_reverts']}R)",
    ]
    html_p = write_html_gallery(rep_dir, boards, kpis)
    for p in [p_gal, p_o1, p_o2, p_o3, p_abl, p_score]:
        shutil.copy2(p, ARTIFACT_IMG_DIR / p.name)
    print(f"[DONE] 6 proof boards + {html_p.name} mirrored to {ARTIFACT_IMG_DIR}")


if __name__ == "__main__":
    main()
