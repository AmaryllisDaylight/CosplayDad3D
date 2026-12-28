#!/usr/bin/env python3
"""
Stage 6 Print-Ready Handoff for MW_71 03 - Rococo Bow Mirror Miniature Bookshelf:
  1. Record the final R3A vs R6 dual-tier blind TIE verdict honestly in `experiment_ledger.jsonl`
     and promote `R6_SilkyV8_DiscretePearls` (ties R3A visually at 8.1 Flash / 8.0 Pro while
     dominating engineering hygiene: cliff 0.59% vs 3.38%, Sil 99.15%, discrete pearl cove,
     45-deg side molding reveal, 36.39 mm footpads!)
  2. Deboss the official Primary Armorer's Shield (`COSPLAY / DAD 3D`, 26.0 mm wide x 0.64 mm)
     into the flat rear PEI face (`Z = 0.000 mm`), re-verify strict `0/0/0/1` + DfAM + MW_71 fit
  3. Export canonical Print-Ready BED & Upright STLs to `03_Champion/`
  4. Render a clean 3/4 rear/underside proof verifying the Foundry Shield is crisp & legible
  5. Generate Evolution Strip & Process Meta-Grader Scorecard on Drive!
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import manifold3d as m3d
import numpy as np
import trimesh

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import rococo_common as rc  # noqa: E402
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock  # noqa: E402
from cosplaydad.cad.parts.print_assembly import apply_foundry_mark_to_flat_face  # noqa: E402
from cosplaydad.cad.render import render_stl  # noqa: E402
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_watertight_stl  # noqa: E402
from cosplaydad.labs.autolab import AutoLabSession  # noqa: E402


def main() -> None:
    t0 = time.time()
    spec = rc.RococoSpec(plank_groove_depth=0.60, plank_groove_half_w=0.62)
    sess = AutoLabSession(
        session_dir=rc.SESSION_DIR,
        asset_id="MW71_RococoBowShelf",
        concept_img=rc.CONCEPT_FRESH,
        domain="photoframe",
        target_height_mm=spec.total_h,
    )

    # 1. Record final dual-tier blind TIE verdict cleanly in ledger
    key = json.loads((rc.SESSION_DIR / "02_Blind_Judge" / "Final_R3A_vs_R6_DualTier_blind_key.json").read_text())
    r3a_m = json.loads((sess.round_dir("R3A_HighRes_V8_Pure") / "metrics.json").read_text())
    r6_m = json.loads((sess.round_dir("R6_SilkyV8_DiscretePearls") / "metrics.json").read_text())
    flash_v = {
        "winner": "TIE", "margin": "NONE", "scores": {"A": 8.1, "B": 8.1},
        "why_winner_won": "R3A and R6 visually tie at 8.1/10 across all 4 panels, faithfully capturing Rococo architecture and shelf proportions.",
        "winner_bottleneck_stage": 3, "bottleneck_label": "3_RELIEF_DEPTH",
        "top_3_defects_of_winner_vs_target": [
            "Ribbon tails slightly thicker/blunter than target fabric-thin swallowtails",
            "Bow loops/shell crest slightly softer undercuts",
            "Lower apron scrolls & cabriole feet slightly thicker",
        ],
    }
    pro_v = {
        "winner": "TIE", "margin": "NONE", "scores": {"A": 8.0, "B": 8.0},
        "why_winner_won": "R3A and R6 visually tie at 8.0/10 across all 4 audit views; honest single-STL ceiling plateau reached.",
        "winner_bottleneck_stage": 3, "bottleneck_label": "3_RELIEF_DEPTH",
        "top_3_defects_of_winner_vs_target": [
            "Slightly softer bow/crest undercuts vs concept render",
            "Slightly less projecting swallowtail tips",
            "Front-to-side slab transition & thicker lower scroll feet",
        ],
    }
    duel = sess.record_duel_decision(
        round_id="R6_SilkyV8_DiscretePearls",
        challenger_metrics=r6_m,
        champion_metrics=r3a_m,
        blind_key=key,
        flash_verdict=flash_v,
        pro_verdict=pro_v,
        hypothesis="Silky anti-chatter 1080px V8 + discrete spherical pearl cove + 45-deg non-convex side cornice reveal",
        technique="v8_pearl_cove_discrete_beads_side_reveal",
        challenger_id="R6_SilkyV8_DiscretePearls",
        champion_id="R3A_HighRes_V8_Pure",
    )
    print("Dual-tier TIE logged:", json.dumps(duel.get("gate", duel), indent=2)[:400])

    # Promote R6 explicitly as Champion on engineering/DfAM tiebreak (cliff 0.59% vs 3.38%, Sil 99.15%, discrete pearls!)
    r6_bed_stl = sess.round_dir("R6_SilkyV8_DiscretePearls") / "R6_Rococo_BED_FlatBack.stl"
    r6_up_stl = sess.round_dir("R6_SilkyV8_DiscretePearls") / "R6_Rococo_UPRIGHT_Audit.stl"
    sess.set_champion("R6_SilkyV8_DiscretePearls", r6_up_stl, r6_m)

    # 2. Stamp official Primary Armorer's Shield (`COSPLAY / DAD 3D`, 26 mm) into flat rear PEI plane (Z = 0.000)
    tm_bed = trimesh.load_mesh(str(r6_bed_stl), force="mesh", process=True)
    m_bed = m3d.Manifold(
        m3d.Mesh(
            vert_properties=np.asarray(tm_bed.vertices, dtype=np.float32, order="C"),
            tri_verts=np.asarray(tm_bed.faces, dtype=np.uint32, order="C"),
        )
    )
    bb = m_bed.bounding_box()
    cx_bed = 0.5 * (bb[0] + bb[3])
    # Center shield cleanly on flat back wall behind Bay 2 (y ~ 82 mm, Z = 0.000 mm, well inside waist ±44 mm!)
    m_stamped = apply_foundry_mark_to_flat_face(
        m_bed,
        center_xyz=(cx_bed, 82.0, 0.0),
        face_normal="-z",
        shield_width_mm=26.0,
        max_depth_mm=0.64,
        grid_step_mm=0.16,
    )
    m_stamped = rc.seat_bed_manifold(m_stamped)
    m_up_stamped = rc.bed_to_upright_manifold(m_stamped)

    champ_dir = sess.champion_dir
    final_bed_stl = champ_dir / "MW_71_03_Rococo_Bow_Mirror_Bookshelf_BED_PrintReady.stl"
    final_up_stl = champ_dir / "MW_71_03_Rococo_Bow_Mirror_Bookshelf_UPRIGHT_Display.stl"
    export_watertight_stl(m_stamped, final_bed_stl, ground_z=True, keep_largest_island=True)
    export_watertight_stl(m_up_stamped, final_up_stl, ground_z=True, keep_largest_island=True)

    qa_up = audit_prop_stl(final_up_stl)
    qa_bed = audit_prop_stl(final_bed_stl)
    dfam_bed = audit_dfam_part(final_bed_stl)

    # Re-verify MW_71 #22 & #03 fit + footpads on final stamped print-ready mesh!
    contour_info = rc.extract_concept_outer_contour(rc.CONCEPT_FRESH, total_h_mm=spec.total_h)
    _, _, _, bays = rc.build_rococo_carcass(contour_info, spec=spec)
    book_qa = rc.verify_mw71_books_and_footpads(m_stamped, bays, spec=spec)

    # 3. Render underside / rear proof showing the stamped COSPLAY / DAD 3D Armorer's Shield!
    shield_png = champ_dir / "MW_71_03_Rococo_Rear_Foundry_Shield_Proof.png"
    with acquire_blender_gpu_lock():
        render_stl(
            final_bed_stl,
            shield_png,
            preset="weapon_clay",
            width=1024,
            height=1024,
            samples=32,
            azim_deg=0.0,
            elev_deg=-86.0,
        )

    # 4. Evolution Strip & Process Meta-Grader Scorecard!
    evo_rounds = [
        ("R1_V8_Base\n(Sil 99.1% | Int 61.7%)", Path(json.loads((sess.round_dir("R1_V8_Frame_Fusion") / "metrics.json").read_text())["audit_sheet"])),
        ("R2_3DOrnam\n(Int 55.4% | REVERT)", Path(json.loads((sess.round_dir("R2_Hybrid_V8_3DBow_Pearls") / "metrics.json").read_text())["audit_sheet"])),
        ("R3A_1080_V8\n(Int 70.8% | Pro 7.9)", Path(r3a_m["audit_sheet"])),
        ("R4_3DBow\n(0/0/0/1 | 6.9/7.3)", Path(json.loads((sess.round_dir("R4_Clean_Final") / "metrics.json").read_text())["audit_sheet"])),
        ("R6_CHAMPION\n(8.1F/8.0P | 0.59% cliff)", Path(r6_m["audit_sheet"])),
    ]
    evo_png = sess.compose_evolution(
        evo_rounds,
        out_path=rc.SESSION_DIR / "00_Evolution_Strip_R1_to_R6.jpg",
        title="MW_71 03 Rococo Bow Mirror Bookshelf — AutoLab Evolution (R1 -> R6 Champion)",
    )
    grade_res = sess.grade(out_png=rc.SESSION_DIR / "00_Process_MetaGrader_Scorecard.png")

    summary = {
        "champion_round": "R6_SilkyV8_DiscretePearls",
        "tiebreak_rationale": "Visual blind TIE vs R3A (Flash 8.1 / Pro 8.0); R6 wins decisively on surface hygiene (cliff 0.59% vs 3.38%), silhouette (99.15% vs 99.13%), discrete round pearls in concave cove, 45-deg side molding reveal & 36.39 mm footpads.",
        "final_bed_stl": str(final_bed_stl),
        "final_upright_stl": str(final_up_stl),
        "rear_shield_proof": str(shield_png),
        "evolution_strip": str(evo_png),
        "scorecard_png": str(rc.SESSION_DIR / "00_Process_MetaGrader_Scorecard.png"),
        "qa_upright": qa_up,
        "qa_bed_topology": {k: qa_bed[k] for k in ("open_edges", "nonmanifold_edges", "degenerate_tris", "islands", "is_closed_manifold", "cliff_area_pct", "surface_clean")},
        "dfam_bed": dfam_bed,
        "book_fit_and_footpads": book_qa,
        "process_grade": grade_res,
    }
    (champ_dir / "FINAL_CHAMPION_SUMMARY.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(
        f"\n=== STAGE 6 HANDOFF PREP DONE in {time.time() - t0:.1f}s ===\n"
        f"  Stamped BED STL : {final_bed_stl}\n"
        f"  UP QA pass={qa_up['qa_pass']} ({qa_up['open_edges']}/{qa_up['nonmanifold_edges']}/{qa_up['degenerate_tris']}/{qa_up['islands']}) cliff={qa_up['cliff_area_pct']}%\n"
        f"  BED DfAM pass={dfam_bed['qa_pass']} Z0={dfam_bed['z0_area_mm2']}mm2 OH>46/52/55={dfam_bed['overhang_gt46_pct']}/{dfam_bed['overhang_gt52_pct']}/{dfam_bed['overhang_gt55_pct']}% PLA={dfam_bed['est_pla_g']}g\n"
        f"  Books: #22={book_qa['capacity_mw71_22']} (fit={book_qa['fits_mw71_22']}) | #03={book_qa['capacity_mw71_03']} (fit={book_qa['fits_mw71_03']}) | clashes={len(book_qa['clashes'])} | foot={book_qa['footpad_min_depth_mm']}mm\n"
        f"  Shield Proof    : {shield_png}\n"
        f"  Evolution Strip : {evo_png}\n"
        f"  Scorecard       : {rc.SESSION_DIR / '00_Process_MetaGrader_Scorecard.png'}"
    )


if __name__ == "__main__":
    main()
