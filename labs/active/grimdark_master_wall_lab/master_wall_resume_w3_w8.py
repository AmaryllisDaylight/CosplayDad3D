#!/usr/bin/env python3
"""
Cycle 8: Master Gothic Wall Craft Lab — Seamless Resume from `w3` through `w8`
==============================================================================
Continues directly from the completed `w1` (6.8 / 4.5) and `w2` (7.6 / 6.2) iterations,
feeding the exact dual-Pro Critic feedback from `w2` into `w3`, and running until:
  - `QA_PASS` (`ov52 <= 2.5%`, `wide_bridges == 0`, watertight `0/0/0/1`)
  - `OVERALL >= 9.0 / 10` AND `MACRO >= 9.0 / 10`
  - `vs_competition_verdict == "BEATS"` AND `blockers == 0`!
"""

import json
from pathlib import Path

LAB_CODE = Path(r"c:\P\CosplayDad3D\labs\active\grimdark_master_wall_lab")
LAB_OUT = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark\17_Cycle8_Master_Gothic_Wall_Lab")
NORTH_STAR = LAB_OUT / "01_AI_10_Concepts" / "AI_10_T10b_Ultimate_FDM_Master_v3.jpg"
COMP_OPENFORGE_MC = LAB_OUT / "00_Competition_Benchmark" / "renders" / "COMP_OpenForge_ArchedWindow_02_ZOOMED_MACRO.jpg"
COMP_ROUGH_MC = LAB_OUT / "00_Competition_Benchmark" / "renders" / "COMP_OpenForge_RoughStone_02_ZOOMED_MACRO.jpg"
COMP_TWOGOBLINS = LAB_OUT / "00_Competition_Benchmark" / "05_TwoGoblins_Imperial_Sector_L_Shaped_Ruins.jpg"
COMP_WARGAME = LAB_OUT / "00_Competition_Benchmark" / "01_Wargame_Terrain_Wargame_terrain_ruin_Grimdark_Gothic_Alpha.jpg"

START_CYCLE = int(args.get("start_cycle", 3))
MAX_CYCLE = int(args.get("max_cycle", 8))

W2_FEEDBACK = """
EXACT W2 DUAL-PRO CRITIC FEEDBACK (W2 scored OVERALL=7.6/10, MACRO=6.2/10, vsComp=LOSES — fix EVERY SINGLE ONE of these in W3!):

=== CRITIC 1 (OVERALL = 7.6/10 | zone=7.8, fid=8.1, oh=6.4 | blk=2) ===
1. Eliminate ALL >50 deg red overhangs on the rose window: chamfer inner/outer circular frame rebates, C-hub ceiling, and quatrefoil undersides to <=42 deg, and re-sculpt the shattered ~2:00 o'clock breach stub to taper upward/inward instead of cantilevering horizontally over air!
2. Remove ALL >50 deg red overhang bands on spalls, caps, and center tracery: slope fractured upper stone roofs of the two lower brick spall patches to <=42 deg stepped corbels, DELETE the unrequested brick spall patch left of the rose window to restore AI_10's calm gable tympanum, and chamfer undersides of left/right top pier caps, gable corbel cornice lip, buttress water-tables, and center window quatrefoil/upper arch crown to <=42 deg!
3. Rebuild the mid-wall blind arcade belt to faithfully match AI_10: replace chunky sawtooth/dogtooth V-teeth with slender recessed Gothic pointed blind lancet arches divided by delicate vertical colonnettes, cleanly framed top and bottom by continuous razor-sharp projecting stringcourse moldings!
4. Deepen 3D relief & refine hero tracery: bolder alternating long-short corner quoins, slightly airier rose window petal openings, and slender inner jamb shafts/capitals + crisper beveled Y-tracery on the open center window!

=== CRITIC 2 (4x EXTREME MACRO = 6.2/10 | pl=6.2, win=7.1, brk=5.2, top=6.4 | vsComp=LOSES | blk=5) ===
1. [ALL QUADRANTS - #1 TEXTURE BREAKTHROUGH!]: KILL THE 'CRUMPLED ALUMINUM FOIL' TRIANGULAR VERTEX WAVE NOISE in `master_stone_engine.py`! Look at `COMP_OpenForge_ArchedWindow_02_ZOOMED_MACRO.jpg` — real OpenForge CutStone has CALM, GENUINELY FLAT-DRESSED STONE PLANES (zero low-freq wavy triangle ripple!) punctuated by CRISP, DISCRETE, ISOLATED MULTI-SCALE TRAVERTINE PITS (sharp little eroded pockets punched inward into smooth flat stone!), localized arris chipping along exposed stone corners, and deep clean recessed mortar grooves! Fix `apply_openforge_limestone_micro_sculpt` directly in `master_stone_engine.py` (set `undulation_amp_mm <= 0.015`, refine stone faces finely to `0.38-0.44mm`, replace periodic sine ripples with sharp discrete Voronoi/point-cloud travertine pit pockets punched inward strictly into flat stone faces + crisp edge arris chips!).
2. [Q2 & Q4]: Stop leaving tracery as flat cookie-cutter CAD extrusions — sculpt beveled/chamfered Gothic rib moldings (`<=42 deg`) along Q2 Y-tracery, quatrefoil cusps, and ALL Q4 rose window spokes/petals/hub; add a turned astragal/necking/abacus capital to the Q2 central mullion & jamb shafts!
3. [Q1 & Q3]: Eliminate sterile flat plastic zones — dress the giant blank horizontal band directly beneath Q3's blind micro-arcade with clean coursed ashlar & drip molding; upgrade Q1/Q3 vertical timber shutters with crisp chamfered individual planks, clean lower terminations above the sill, and sharp beveled iron straps/rivets!
4. [Q3]: Rebuild the two lower spalled brick-core breaches cleanly — delete the diagonal creased flap ribbon artifact to the right of the window arch apex; replace lumpy tilted buried bricks with crisp, level, sharp-cornered rectangular clay bricks (`42 deg` bottom bevels -> ZERO red overhangs!) recessed cleanly inside a sharply fractured ashlar rim with branching hairline mortar cracks!
5. [Q4]: Replace the 90-degree guillotine cut ends on the shattered rose window (1 o'clock spoke, C-hub ends, outer ring ends) with organic jagged/stepped fractured stone cleavage faces AND re-aim Q4 macro slightly wider so BOTH the shattered rose AND the stepped broken gable masonry crest are clearly visible!
6. [Q1]: Replace the two mechanical V-slit notches on Q1's water-table cap with natural meandering hairline fractures; remove the narrow vertical seam bisecting the lower-right buttress plinth and course the buttress base into crisp stacked dressed blocks matching AI_10; flatten the pillowy tops on Q1's polygonal Voronoi fieldstones so they read as hand-dressed flat-faced cyclopean stone!
"""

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

builder = agent(
    prompt=f"""You are a World-Class Tabletop Miniature 3D Sculptor & Computational Geometry Engineer continuing Cycle 8 from `w2` (`7.6 / 6.2`) -> `9.0+ / 9.0+ BEATS COMPETITION`.
STRICT RULES:
- Edit ONLY files inside `{LAB_CODE}` (`master_gothic_front_wall.py` and `master_stone_engine.py`; do NOT touch shared repo files or old kits!).
- Every cycle MUST run `python -u "{LAB_CODE / 'run_master_wall.py'}" --cycle <wN> --samples 28` and achieve **100% `QA_PASS`** (`ov52 <= 2.5%`, `wide_bridges == 0`, watertight `0/0/0/1`, exit code 0)!
- Keep build+sculpt fast (`< 90s`, keep triangle count ~400k-900k so Blender & Bambu Studio fly!).
- Always visually inspect BOTH rendered sheets (`01_OVERALL.jpg` and `02_ZOOMED_MACRO.jpg`) via `read_file` before calling `finish`.""",
    role="Master Gothic Wall Sculptor (w3-w8)",
    type_name="self",
    workspace="inherit",
    model="inherit",
)

history = [
    {"cycle": "w1", "qa_pass": True, "tris": 414000, "ov52_pct": 1.49, "wide_bridges": 0, "pla_g": 56.7, "overall_score": 6.8, "macro_score": 4.5, "combined_score": 5.65, "vs_competition": "LOSES"},
    {"cycle": "w2", "qa_pass": True, "tris": 1101922, "ov52_pct": 1.43, "wide_bridges": 0, "pla_g": 58.6, "overall_score": 7.6, "macro_score": 6.2, "combined_score": 6.90, "vs_competition": "LOSES"},
]
best_cycle = "w2"
best_combined = 6.90
final_status = "MAX_CYCLES"
prev_ov = None
prev_mc = None

phase("Cycle 8 Resume (w3-w8): Sculpting Calm OpenForge-Grade Limestone + Zero Overhangs -> 9.0+/10")

for c_idx in range(START_CYCLE, MAX_CYCLE + 1):
    cid = f"w{c_idx}"
    if c_idx == START_CYCLE:
        b_prompt = f"""Execute major sculptural upgrade Cycle `{cid}` on `{LAB_CODE / 'master_gothic_front_wall.py'}` AND `{LAB_CODE / 'master_stone_engine.py'}`!
First read `{LAB_CODE / 'master_gothic_front_wall.py'}` & `{LAB_CODE / 'master_stone_engine.py'}`, AND visually inspect:
  - Current W2 Overall: `{LAB_OUT / '02_Wall_Iterations' / 'w2' / 'MasterWall_w2_01_OVERALL.jpg'}`
  - Current W2 4x Macro: `{LAB_OUT / '02_Wall_Iterations' / 'w2' / 'MasterWall_w2_02_ZOOMED_MACRO.jpg'}`
  - Competitor OpenForge CutStone 4x Macro (study its calm flat-dressed faces + discrete sharp micro-pits!): `{COMP_OPENFORGE_MC}`
  - Winning AI North Star: `{NORTH_STAR}`

{W2_FEEDBACK}

Run `python -u "{LAB_CODE / 'run_master_wall.py'}" --cycle {cid} --samples 28` until `QA_PASS`, visually inspect BOTH `01_OVERALL.jpg` and `02_ZOOMED_MACRO.jpg`, and call `finish`."""
    else:
        b_prompt = f"""Execute Craft Iteration `{cid}` on `{LAB_CODE / 'master_gothic_front_wall.py'}` / `{LAB_CODE / 'master_stone_engine.py'}`!

DUAL PRO CRITIC FEEDBACK ON `{history[-1]['cycle']}`:
--- CRITIC 1 (OVERALL): `{prev_ov['overall_score']}/10` (zones={prev_ov['zone_hierarchy_score']}, fid={prev_ov['north_star_fidelity']}, oh={prev_ov['overhang_cleanliness']}, blk={prev_ov['blockers']}) ---
Critique: {prev_ov['critique']}
Priority Fixes:
{chr(10).join('  ' + str(i+1) + '. ' + fx for i, fx in enumerate(prev_ov['priority_fixes']))}

--- CRITIC 2 (4x MACRO vs COMPETITION): `{prev_mc['macro_score']}/10` (pl={prev_mc['plinth_and_quoin_craft']}, win={prev_mc['window_voussoir_and_tracery_craft']}, brk={prev_mc['brick_variation_and_battle_damage']}, top={prev_mc['cornice_and_broken_crest_craft']}, vsComp={prev_mc['vs_competition_verdict']}, blk={prev_mc['blockers']}) ---
Critique: {prev_mc['critique']}
Priority Fixes:
{chr(10).join('  ' + str(i+1) + '. ' + fx for i, fx in enumerate(prev_mc['priority_fixes']))}

Fix EVERY remaining blocker decisively — zero half-measures! Run `python -u "{LAB_CODE / 'run_master_wall.py'}" --cycle {cid} --samples 28` until `QA_PASS`, visually inspect BOTH rendered sheets, and call `finish`."""

    b_res = await builder(b_prompt, BUILDER_SCHEMA)

    ov_prompt = f"""You are Critic 1: OVERALL ARCHITECTURAL APPEARANCE & NORTH-STAR CRITIC (`model="pro"`).
Read ALL THREE images via `read_file` (`MediaResolution="high"` on our wall & North Star):
  1. OUR WALL OVERALL (Flat-Shaded Bambu Slicer + Overhang Heatmap): `{b_res['overall_img']}`
  2. #1 AI NORTH STAR TARGET: `{NORTH_STAR}`
  3. MAKERWORLD #1 COMPETITORS: `{COMP_WARGAME}` and `{COMP_TWOGOBLINS}`

QA telemetry: qa_pass={b_res['qa_pass']}, tris={b_res['tris']:,}, ov52={b_res['ov52_pct']}%, wide_bridges={b_res['wide_bridges']}, pla={b_res['pla_g']}g.

Grade STRICTLY AND HONESTLY (9.0+ means genuinely ready to rival or beat the #1 MakerWorld Gothic terrain creators!):
- `zone_hierarchy_score` (0-10): Distinct, authentic Gothic masonry across all zones (bottom polygonal plinth + water-table, buttress quoins/niches/caps, radial arch voussoirs + drip hoods + shutters/Y-tracery, slender pointed blind arcade belt, triple relieving arches, chamfered gable corbel cornice, shattered rose gable)?
- `north_star_fidelity` (0-10): Fidelity & elevation drama compared to `AI_10`?
- `overhang_cleanliness` (0-10): Look at Panel 2 (Red >50 deg Overhang Heatmap). Is the entire wall cleanly support-free?
- `overall_score` (0-10): Would a hardcore gamer open this in Bambu Studio and immediately hit Print?
Set `verdict="SHIP"` ONLY if `qa_pass == True`, `overall_score >= 9.0`, and `blockers == 0`."""

    mc_prompt = f"""You are Critic 2: 4x EXTREME ZOOMED-IN MACRO TEXTURE & HEAD-TO-HEAD COMPETITION CRITIC (`model="pro"`).
Read ALL FOUR images via `read_file` (`MediaResolution="high"` on our 4x Macro & OpenForge Competitor Macro!):
  1. OUR WALL 4x EXTREME MACRO QUAD (Q1 Plinth, Q2 Windows/Voussoirs, Q3 Field Bricks & Spalled Brick Damage, Q4 Cornice/Rose/Crest): `{b_res['macro_img']}`
  2. REAL SCULPTED COMPETITOR STL #1 (`OpenForge_CutStone_ArchedWindow.stl`, 545k tris, SAME flat-shaded Bambu shader!): `{COMP_OPENFORGE_MC}`
  3. REAL SCULPTED COMPETITOR STL #2 (`OpenForge_RoughStone_Wall4x1.stl`, 345k tris, SAME shader!): `{COMP_ROUGH_MC}`
  4. #1 AI NORTH STAR TARGET: `{NORTH_STAR}`

QA telemetry: qa_pass={b_res['qa_pass']}, tris={b_res['tris']:,}, ov52={b_res['ov52_pct']}%, wide_bridges={b_res['wide_bridges']}.

BE BRUTALLY HONEST — ZOOM RIGHT IN ON EVERY QUADRANT:
- `plinth_and_quoin_craft` (Q1): Calm flat-dressed polygonal fieldstones + discrete natural pits + clean stacked buttress plinth & corner quoins?
- `window_voussoir_and_tracery_craft` (Q2): Radial voussoirs, drip hoods, beveled/rolled Y-tracery & quatrefoil, slender mullion capital & jamb colonnettes, crisp vertical plank shutters?
- `brick_variation_and_battle_damage` (Q3): Calm dressed ashlar planes + discrete OpenForge-grade travertine pits (ZERO crumpled aluminum foil!), crisp level recessed brick-core spalls, branching mortar fractures?
- `cornice_and_broken_crest_craft` (Q4): Chamfered gable corbels, beveled rose spokes/petals with organically fractured (not guillotine-cut) break ends, and multi-layer collapsed gable masonry crest?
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
        b_res["qa_pass"]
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
    "best_cycle": best_cycle,
    "best_combined_score": round(best_combined, 2),
    "final_status": final_status,
    "history": history,
}
(LAB_OUT / "master_wall_convergence_history.json").write_text(json.dumps(out_h, indent=2), encoding="utf-8")
log(f"=== MASTER GOTHIC WALL LAB COMPLETE: {final_status} | best={out_h['best_cycle']} ({out_h['best_combined_score']}/10) ===")
print(json.dumps(out_h, indent=2))
