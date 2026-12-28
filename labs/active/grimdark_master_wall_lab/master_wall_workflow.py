#!/usr/bin/env python3
"""
Cycle 8: Master Gothic Wall Craft Lab — Dual-View Pro-Graded Convergence to 9.0+/10
===================================================================================
Focuses 100% on perfecting ONE standalone front Gothic cathedral wall (`V2_02` front facade
inspired by our #1 winning AI North Star `AI_10_T10b_Ultimate_FDM_Master_v3.jpg`) until it:
  1. Passes strict FDM QA (`QA_PASS`: `0` wide bridges > 16 mm, `ov52 <= 2.5%`, `0/0/0/1` watertight)
  2. Scores `>= 9.0 / 10` on **Critic 1 (OVERALL APPEARANCE)** vs. `AI_10` + `@TwoGoblins` + `@Wargame_Terrain`
  3. Scores `>= 9.0 / 10` on **Critic 2 (4x EXTREME ZOOMED-IN MACRO)** head-to-head vs. `OpenForge` sculpted STL (`544k` tris)!
  4. Earns `vs_competition_verdict == "BEATS"` with `0` blockers!
"""

import json
from pathlib import Path

LAB_CODE = Path(r"c:\P\CosplayDad3D\labs\active\grimdark_master_wall_lab")
LAB_OUT = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark\17_Cycle8_Master_Gothic_Wall_Lab")
NORTH_STAR = LAB_OUT / "01_AI_10_Concepts" / "AI_10_T10b_Ultimate_FDM_Master_v3.jpg"
COMP_OPENFORGE_OV = LAB_OUT / "00_Competition_Benchmark" / "renders" / "COMP_OpenForge_ArchedWindow_01_OVERALL.jpg"
COMP_OPENFORGE_MC = LAB_OUT / "00_Competition_Benchmark" / "renders" / "COMP_OpenForge_ArchedWindow_02_ZOOMED_MACRO.jpg"
COMP_ROUGH_MC = LAB_OUT / "00_Competition_Benchmark" / "renders" / "COMP_OpenForge_RoughStone_02_ZOOMED_MACRO.jpg"
COMP_TWOGOBLINS = LAB_OUT / "00_Competition_Benchmark" / "05_TwoGoblins_Imperial_Sector_L_Shaped_Ruins.jpg"
COMP_WARGAME = LAB_OUT / "00_Competition_Benchmark" / "01_Wargame_Terrain_Wargame_terrain_ruin_Grimdark_Gothic_Alpha.jpg"
COMP_ULVHEIM = LAB_OUT / "00_Competition_Benchmark" / "02_user_2797259828_Ulvheim_building_and_ruins_A.jpg"

MIN_CYCLES = int(args.get("min_cycles", 4))
MAX_CYCLES = int(args.get("max_cycles", 8))

BUILDER_SCHEMA = {
    "type": "object",
    "properties": {
        "cycle": {"type": "string"},
        "qa_pass": {"type": "boolean"},
        "tris": {"type": "integer"},
        "ov52_pct": {"type": "number"},
        "wide_bridges": {"type": "integer"},
        "pla_g": {"type": "number"},
        "overall_img": {"type": "string"},
        "macro_img": {"type": "string"},
        "changes_made": {"type": "string"},
    },
    "required": ["cycle", "qa_pass", "tris", "ov52_pct", "wide_bridges", "pla_g", "overall_img", "macro_img", "changes_made"],
}

OVERALL_CRITIC_SCHEMA = {
    "type": "object",
    "properties": {
        "overall_score": {"type": "number"},
        "zone_hierarchy_score": {"type": "number"},
        "north_star_fidelity": {"type": "number"},
        "overhang_cleanliness": {"type": "number"},
        "blockers": {"type": "integer"},
        "verdict": {"type": "string", "enum": ["SHIP", "FIX"]},
        "critique": {"type": "string"},
        "priority_fixes": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["overall_score", "zone_hierarchy_score", "north_star_fidelity", "overhang_cleanliness", "blockers", "verdict", "critique", "priority_fixes"],
}

MACRO_CRITIC_SCHEMA = {
    "type": "object",
    "properties": {
        "macro_score": {"type": "number"},
        "plinth_and_quoin_craft": {"type": "number"},
        "window_voussoir_and_tracery_craft": {"type": "number"},
        "brick_variation_and_battle_damage": {"type": "number"},
        "cornice_and_broken_crest_craft": {"type": "number"},
        "vs_competition_verdict": {"type": "string", "enum": ["LOSES", "TIES", "BEATS"]},
        "blockers": {"type": "integer"},
        "verdict": {"type": "string", "enum": ["SHIP", "FIX"]},
        "critique": {"type": "string"},
        "priority_fixes": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "macro_score", "plinth_and_quoin_craft", "window_voussoir_and_tracery_craft",
        "brick_variation_and_battle_damage", "cornice_and_broken_crest_craft",
        "vs_competition_verdict", "blockers", "verdict", "critique", "priority_fixes",
    ],
}

NORTH_STAR_RECIPE = """
WINNING AI NORTH STAR RECIPE (`AI_10_T10b_Ultimate_FDM_Master_v3.jpg` — 132mm wide x ~154mm tall x ~12mm thick standalone front wall, facing -Y):
1. ZONE 1 (BOTTOM PLINTH, Z = 0..18mm): Heavy dressed chamfered rectangular plinth footings under all 4 buttresses + irregular Voronoi polygonal cyclopean fieldstone infill (`build_voronoi_fieldstone_plinth_y`) between them, ALL capped by a continuous projecting 45-deg sloped monolithic water-table ledge stepping cleanly into the wall!
2. ZONE 2 (4x STEPPED GOTHIC BUTTRESSES, x = -60, -21.5, +21.5, +60mm): Alternating long-and-short dressed proud corner quoins up the lower half -> 45-deg sloped weathering cap #1 -> narrow deeply recessed pointed Gothic blind lancet niches carved into the buttress faces -> 45-deg sloped weathering cap #2!
3. ZONE 3 (CENTRAL OPEN DOUBLE-LANCET WINDOW, x = 0, Z = 18..67mm): True radial arch-tangent wedge-cut stone voussoirs (`build_radial_voussoir_arch_y`) + stepped drip-hood molding with carved square label stops + thick multi-block sloped stone sill (45-deg underside chamfer!) + sturdy vertical central colonnette mullion (>=2.2mm) splitting into twin pointed sub-arches beneath a crisp pierced Gothic quatrefoil oculus (>=1.8mm webs)!
4. ZONE 4 (FLANKING BLIND SHUTTERED LANCET BAYS, x = +-40.5mm, Z = 18..60mm): Radial wedge-cut stone voussoirs + drip-hood + sloped stone sills, filled with recessed VERTICAL planked timber shutters (vertical V-grooves, zero horizontal overhangs!) crossed by 2 proud beveled horizontal iron strap bands with chamfered rivet domes!
5. ZONE 5 (MID-STORY BLIND GOTHIC MICRO-ARCADING FRIEZE, Z = 71..79mm): Continuous horizontal triforium-style belt of recessed pointed mini-arches (`build_blind_gothic_arcade_frieze_y`, >=52 deg arch crown) bounded top & bottom by crisp 42-deg molded stringcourses!
6. ZONE 6 & 7 (MULTI-SCALE HAND-DRESSED ASHLAR + SPALLED EXPOSED-BRICK CORE + CROSS-COURSE CRACKS): Varied irregular ashlar blocks (`build_zoned_ashlar_with_brick_spalls_y`) with 2-3 dramatic asymmetric jagged spalled breaches (e.g., upper-left above left lancet, upper-right above right lancet, and one upper relieving-arch bay!) revealing tight-scaled rough running-bond clay bricks (`4.4 x 2.0 mm`) recessed inside + crisp jagged diagonal cross-course structural cracks (`build_cross_course_fracture_y`) slicing cleanly across stones AND mortar joints!
7. ZONE 8 (UPPER-STORY TRIPLE POINTED RELIEVING ARCHES, Z = 79..103mm): Three broad projecting pointed Gothic radial-voussoir relieving arches spanning between buttress lines, framing recessed weathered coursed ashlar tympana!
8. ZONE 9 (GABLE CORNICE WITH 42-DEG CHAMFERED CORBEL/DENTIL ROW, Z = 103..110mm): `build_chamfered_corbel_cornice_y` — projecting horizontal stone cornice supported underneath by rhythmic rectangular stone corbels beveled strictly at <=42 deg underneath (ZERO red overhangs, bold shadow teeth)!
9. ZONE 10 (COPING-CAPPED RUINED GABLE + SUPPORT-FREE BROKEN QUATREFOIL ROSE WINDOW, Z = 110..155mm): Intact left gable rake capped with stepped sloped chamfered coping stones; circular 64-segment beveled Gothic rose window (`R = 17.5mm`, sturdy `>=1.8mm` radial spokes + pierced trefoil/quatrefoil web petals) cleanly half-shattered on the upper-right with ZERO downward-cantilevering spoke stubs (`0%` red overhang!), surrounded by stepped staggered broken ashlar courses + rough recessed inner rubble core descending cleanly to a ruined right corner stub!
10. SECRET WEAPON (OPENFORGE/ZBRUSH MICRO-SCULPT PASS): Apply `apply_openforge_limestone_micro_sculpt(...)` (`refine_edge_mm=0.48..0.55`, clustered weathered travertine micro-pitting, broad quarry-split face undulation, organic convex arris edge wear, rough rubble-core texture in the broken gable breach — strictly protecting `Z=0`, delicate tracery/mullions, vertical shutter planks, and downward overhang faces `nz < -0.15`!) so even at 4.0x flat-shaded Bambu Studio zoom our wall BEATS `OpenForge_CutStone_ArchedWindow.stl` (`544k` tris)!!
11. BACK FACE: Also dress the interior back face (`y = +9.5mm`) cleanly with subtle running-bond ashlar courses & splayed window reveals (flat-printable, zero overhangs) so it's a real drop-in FoldForge wall!
"""

builder = agent(
    prompt=f"""You are a World-Class Tabletop Miniature 3D Sculptor & Computational Geometry Engineer.
Your SINGLE mission is to craft `{LAB_CODE / 'master_gothic_front_wall.py'}` (and you may also enhance `{LAB_CODE / 'master_stone_engine.py'}` inside `{LAB_CODE}`!) until this standalone Gothic Cathedral front wall scores **>= 9.0 / 10 on BOTH Overall Appearance AND 4x Extreme Zoomed-In Macro Texture** and **BEATS** `OpenForge` / `Two Goblins` / `Wargame_Terrain` competition!

STRICT RULES:
- Work ONLY inside `{LAB_CODE}` (do NOT edit shared repo files or old kits!).
- Return `build_master_wall(cycle_id="wN") -> {{"wall_m": mf.Manifold, "front_is_pos_y": False, "macros": [...]}}`.
- Every cycle MUST execute: `python -u "{LAB_CODE / 'run_master_wall.py'}" --cycle <wN> --samples 28` and achieve **100% `QA_PASS`** (`ov52 <= 2.5%`, `wide_bridges == 0`, watertight `0/0/0/1`, exit code 0)!
- Visually inspect BOTH `{LAB_OUT / '02_Wall_Iterations' / '<wN>' / 'MasterWall_<wN>_01_OVERALL.jpg'}` AND `MasterWall_<wN>_02_ZOOMED_MACRO.jpg` yourself before calling `finish`!
- Keep build + sculpt runtime reasonable (`< 60s` per cycle, target `250k-550k` crisp watertight triangles!).""",
    role="Master Gothic Wall Sculptor",
    type_name="self",
    workspace="inherit",
    model="inherit",
)

history = []
best_cycle = None
best_combined = -1.0
final_status = "MAX_CYCLES"
prev_ov = None
prev_mc = None

phase("Cycle 8: Master Gothic Wall Craft Lab (Dual Pro Grading: Overall + 4x Macro vs Competition)")

for c_idx in range(1, MAX_CYCLES + 1):
    cid = f"w{c_idx}"
    if c_idx == 1:
        b_prompt = f"""Build Cycle `{cid}` of `{LAB_CODE / 'master_gothic_front_wall.py'}`!
First read:
  1. `{LAB_CODE / 'master_stone_engine.py'}` and `{LAB_CODE / 'run_master_wall.py'}`
  2. Visually inspect our #1 AI North Star `{NORTH_STAR}` (`MediaResolution="high"`)
  3. Visually inspect our sculpted competitor benchmark `{COMP_OPENFORGE_MC}` (`MediaResolution="medium"`) so you see the exact real-world stone pitting & chisel detail bar we must BEAT!

IMPLEMENT ALL 11 ITEMS OF THE NORTH STAR RECIPE:
{NORTH_STAR_RECIPE}

Run `python -u "{LAB_CODE / 'run_master_wall.py'}" --cycle {cid} --samples 28` until `QA_PASS`, inspect BOTH rendered sheets (`01_OVERALL.jpg` and `02_ZOOMED_MACRO.jpg`), and return exact metrics via `finish`."""
    else:
        b_prompt = f"""Execute Craft Iteration `{cid}` on `{LAB_CODE / 'master_gothic_front_wall.py'}` (and upgrade `{LAB_CODE / 'master_stone_engine.py'}` if needed to elevate texture/geometry!).

DUAL PRO CRITIC FEEDBACK ON `{history[-1]['cycle']}`:
--- CRITIC 1 (OVERALL APPEARANCE): `{prev_ov['overall_score']}/10` (zones={prev_ov['zone_hierarchy_score']}, fidelity={prev_ov['north_star_fidelity']}, overhang={prev_ov['overhang_cleanliness']}, blk={prev_ov['blockers']}) ---
Critique: {prev_ov['critique']}
Priority Fixes:
{chr(10).join('  ' + str(i+1) + '. ' + fx for i, fx in enumerate(prev_ov['priority_fixes']))}

--- CRITIC 2 (4x EXTREME ZOOMED-IN MACRO vs COMPETITION): `{prev_mc['macro_score']}/10` (plinth={prev_mc['plinth_and_quoin_craft']}, windows={prev_mc['window_voussoir_and_tracery_craft']}, bricks/dmg={prev_mc['brick_variation_and_battle_damage']}, cornice/crest={prev_mc['cornice_and_broken_crest_craft']}, vs_comp={prev_mc['vs_competition_verdict']}, blk={prev_mc['blockers']}) ---
Critique: {prev_mc['critique']}
Priority Fixes:
{chr(10).join('  ' + str(i+1) + '. ' + fx for i, fx in enumerate(prev_mc['priority_fixes']))}

Make DEEP, GENUINE sculptural & architectural improvements (do NOT do tiny tweaks — upgrade the stone micro-sculpting, voussoir crispness, spalled brick realism, tracery, cornice, and broken gable core until BOTH Overall AND 4x Macro look like a 9.5/10 museum resin master!).
Run `python -u "{LAB_CODE / 'run_master_wall.py'}" --cycle {cid} --samples 28` until `QA_PASS`, inspect BOTH rendered sheets yourself, and call `finish`."""

    b_res = await builder(b_prompt, BUILDER_SCHEMA)

    # Launch BOTH impartial PRO Critics IN PARALLEL (Overall Critic + 4x Extreme Macro Competition Critic!)
    ov_prompt = f"""You are Critic 1: OVERALL ARCHITECTURAL APPEARANCE & NORTH-STAR CRITIC (`model="pro"`).
Read ALL THREE images via `read_file` (`MediaResolution="high"` on our wall & North Star):
  1. OUR WALL OVERALL (Flat-Shaded Bambu Slicer + Overhang Heatmap): `{b_res['overall_img']}`
  2. #1 AI NORTH STAR TARGET: `{NORTH_STAR}`
  3. MAKERWORLD #1 COMPETITORS: `{COMP_WARGAME}` and `{COMP_TWOGOBLINS}`

QA telemetry: qa_pass={b_res['qa_pass']}, tris={b_res['tris']:,}, ov52={b_res['ov52_pct']}%, wide_bridges={b_res['wide_bridges']}, pla={b_res['pla_g']}g.

Grade STRICTLY AND HONESTLY (do NOT grade on a curve! 9.0+ means genuinely ready to rival or beat the #1 MakerWorld Gothic terrain creators!):
- `zone_hierarchy_score` (0-10): Do bricks/stones genuinely do DIFFERENT architectural work at the bottom plinth (polygonal fieldstone + water-table), buttresses (quoins + lancet niches + sloped caps), ground windows (radial voussoirs + drip hoods + shutters/Y-tracery), mid-wall blind arcade belt, triple relieving arches, gable corbel cornice, and shattered rose gable?
- `north_star_fidelity` (0-10): How faithfully and powerfully does the overall elevation capture `AI_10`'s drama, proportions, and architectural richness?
- `overhang_cleanliness` (0-10): Look at Panel 2 (Red >50 deg Overhang Heatmap). Is the entire wall cleanly support-free with zero red arch/cornice/rose overhang bands?
- `overall_score` (0-10): Would a hardcore tabletop gamer open this in Bambu Studio and immediately say *"hell yeah, print that"*?

Set `verdict="SHIP"` ONLY if `qa_pass == True`, `overall_score >= 9.0`, and `blockers == 0`."""

    mc_prompt = f"""You are Critic 2: 4x EXTREME ZOOMED-IN MACRO TEXTURE & HEAD-TO-HEAD COMPETITION CRITIC (`model="pro"`).
Read ALL FOUR images via `read_file` (`MediaResolution="high"` on our 4x Macro & OpenForge Competitor Macro!):
  1. OUR WALL 4x EXTREME MACRO QUAD (Q1 Plinth, Q2 Windows/Voussoirs, Q3 Field Bricks & Spalled Brick Damage, Q4 Cornice/Rose/Crest): `{b_res['macro_img']}`
  2. REAL SCULPTED COMPETITOR STL #1 (`OpenForge_CutStone_ArchedWindow.stl`, 545k tris, SAME flat-shaded Bambu shader!): `{COMP_OPENFORGE_MC}`
  3. REAL SCULPTED COMPETITOR STL #2 (`OpenForge_RoughStone_Wall4x1.stl`, 345k tris, SAME shader!): `{COMP_ROUGH_MC}`
  4. #1 AI NORTH STAR TARGET: `{NORTH_STAR}`

QA telemetry: qa_pass={b_res['qa_pass']}, tris={b_res['tris']:,}, ov52={b_res['ov52_pct']}%, wide_bridges={b_res['wide_bridges']}.

BE BRUTALLY HONEST — ZOOM RIGHT IN ON EVERY QUADRANT:
- `plinth_and_quoin_craft` (Q1): Do the polygonal fieldstones, water-table cap, and corner quoins look like genuinely hand-sculpted weathered stone (with micro-pitting, varied relief, natural arris wear) OR sterile CAD polygons?
- `window_voussoir_and_tracery_craft` (Q2): Are the radial arch voussoirs, drip-hood moldings, sloped sills, quatrefoil/Y-tracery, and vertical timber shutters razor-crisp and architecturally authentic?
- `brick_variation_and_battle_damage` (Q3): Compare our stone micro-pitting, varied ashlar courses, spalled rough brick-core breaches, and cross-course fractures DIRECTLY against `OpenForge_CutStone_ArchedWindow` (`545k` tris)! Zero 8-bit waffle bricks, zero pixelated low-res craters, zero flat plastic faces!
- `cornice_and_broken_crest_craft` (Q4): Do the 42-deg chamfered gable corbels, blind micro-arcading, shattered rose window, and multi-layer collapsed stone/rubble crest look museum-grade?
- `vs_competition_verdict`: Explicitly judge our physical wall texture & craft vs OpenForge/Ulvheim/Two Goblins (`"LOSES"`, `"TIES"`, or `"BEATS"`!).
- `macro_score` (0-10): Set `verdict="SHIP"` ONLY if `qa_pass == True`, `macro_score >= 9.0`, `vs_competition_verdict == "BEATS"`, and `blockers == 0`."""

    ov_res, mc_res = await parallel(
        [("overall", ov_prompt, OVERALL_CRITIC_SCHEMA), ("macro", mc_prompt, MACRO_CRITIC_SCHEMA)],
        lambda t: agent(
            prompt=t[1],
            schema=t[2],
            role=f"Wall {t[0].title()} Critic {cid} (pro)",
            type_name="research",
            workspace="inherit",
            model="pro",
        ),
    )
    prev_ov, prev_mc = ov_res, mc_res

    comb = 0.5 * (float(ov_res["overall_score"]) + float(mc_res["macro_score"]))
    rec = {
        "cycle": cid,
        "qa_pass": b_res["qa_pass"],
        "tris": b_res["tris"],
        "ov52_pct": b_res["ov52_pct"],
        "wide_bridges": b_res["wide_bridges"],
        "pla_g": b_res["pla_g"],
        "overall_score": ov_res["overall_score"],
        "macro_score": mc_res["macro_score"],
        "combined_score": round(comb, 2),
        "vs_competition": mc_res["vs_competition_verdict"],
        "overall_detail": ov_res,
        "macro_detail": mc_res,
        "overall_img": b_res["overall_img"],
        "macro_img": b_res["macro_img"],
        "changes_made": b_res["changes_made"],
    }
    history.append(rec)

    log(
        f"[MasterWall {cid}] QA={'PASS' if b_res['qa_pass'] else 'FAIL'} | "
        f"OVERALL={ov_res['overall_score']:.1f}/10 (zone={ov_res['zone_hierarchy_score']:.1f}, fid={ov_res['north_star_fidelity']:.1f}, oh={ov_res['overhang_cleanliness']:.1f}) | "
        f"MACRO={mc_res['macro_score']:.1f}/10 (pl={mc_res['plinth_and_quoin_craft']:.1f}, win={mc_res['window_voussoir_and_tracery_craft']:.1f}, brk={mc_res['brick_variation_and_battle_damage']:.1f}, top={mc_res['cornice_and_broken_crest_craft']:.1f}) | "
        f"vsComp={mc_res['vs_competition_verdict']} | tris={b_res['tris']:,} | blk={ov_res['blockers']}+{mc_res['blockers']}"
    )

    if b_res["qa_pass"] and comb > best_combined:
        best_combined = comb
        best_cycle = cid

    if (
        c_idx >= MIN_CYCLES
        and b_res["qa_pass"]
        and ov_res["overall_score"] >= 9.0
        and mc_res["macro_score"] >= 9.0
        and mc_res["vs_competition_verdict"] == "BEATS"
        and ov_res["blockers"] == 0
        and mc_res["blockers"] == 0
    ):
        final_status = "CONVERGED_9PLUS_BEATS_COMPETITION"
        break

del builder
out_h = {
    "north_star": str(NORTH_STAR),
    "cycles_run": len(history),
    "best_cycle": best_cycle or history[-1]["cycle"],
    "best_combined_score": round(best_combined, 2),
    "final_status": final_status,
    "history": history,
}
(LAB_OUT / "master_wall_convergence_history.json").write_text(json.dumps(out_h, indent=2), encoding="utf-8")
log(f"=== MASTER GOTHIC WALL LAB COMPLETE: {final_status} | best={out_h['best_cycle']} ({out_h['best_combined_score']}/10) ===")
print(json.dumps(out_h, indent=2))
