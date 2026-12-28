#!/usr/bin/env python3
"""
FoldForge v3 HQ — Final Polish Sprint (`r6`–`r8`) for All 4 Hero Rebuilds (`E03`, `V2_02`, `E09`, `E12`)
=========================================================================================================
Now that `run_v3_hq.py` (`pack_single_plate_256` kwarg + banner clarity) AND `hq_masonry_and_damage.py`
(zero diagonal brick-face creases + zero spiky starburst crater needles) are fixed, this sprint drives
each of the 4 already-built `r5` scripts through 2-3 surgical polish cycles (`r6`..`r8`) directly
addressing EVERY remaining Pro Critic Panel 2 / Panel 3 / Panel 4 item until `QA_PASS + PRO >= 8.5 + 0 blockers + SHIP`!
"""

import json
from pathlib import Path

WS = Path(r"c:\P\CosplayDad3D")
HQ_DIR = WS / "labs" / "active" / "grimdark_foldforge_v3_hq"
OUT_ROOT = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark\16_Cycle7_FoldForge_v3_HQ_4Hero_Rebuild")

MAX_EXTRA_CYCLES = int(args.get("max_extra_cycles", 3))  # r6, r7, r8

POLISH_SPECS = [
    {
        "kit_id": "E03",
        "module": "kit_e03_hq_reliquary_gatehouse",
        "slug": "e03_hq_reliquary_gatehouse",
        "title": "HQ Foldable Reliquary Gatehouse",
        "concept_img": r"G:\My Drive\!cosplaydad3d\Grim Dark\15_Cycle6_Expo_FoldForge_12_Collection\00_Concepts\E03_reliquary_gatehouse_concept.jpg",
        "r5_sheet": r"G:\My Drive\!cosplaydad3d\Grim Dark\16_Cycle7_FoldForge_v3_HQ_4Hero_Rebuild\e03_hq_reliquary_gatehouse\r5\E03_r5_slicer_truth_2x2.jpg",
        "r6_surgical_brief": """
1. `run_v3_hq.py` line 220 is NOW FIXED (`pack_single_plate_256` works & `hq_masonry_and_damage.py` now uses true-planar bolster stones with ZERO diagonal shading slashes AND smooth terraced craters with ZERO spiky starbursts!).
2. Inspect your current `r5` Slicer-Truth sheet (`E03_r5_slicer_truth_2x2.jpg`) AND fix EVERY remaining visual defect in `kit_e03_hq_reliquary_gatehouse.py`:
   - **Arch & Jambs (Panels 1, 2, 3):** Replace the notched horizontal radial arch joints that caused tiny red overhang slivers in Panel 3 with continuous smooth nested multi-order chamfered Gothic archivolts (only subtle <=38-deg V-scored voussoir joints!) landing cleanly on triple-shafted jamb columns with molded bases & capitals.
   - **High-Res Battle Damage (Panel 2):** Replace the spiky starburst craters and uniform-width lightning knife slits with our upgraded smooth terraced shallow <=37-deg concentric spall dishes (ZERO red crater rim overhangs!) exposing stepped recessed broken inner stone courses + fine tapering hairline cracks following mortar joints!
   - **Broken Skyline & Intact Merlons (Panels 1 & 2):** Give the 3 intact right merlons crisp weathered overhanging coping caps (`<= 40 deg` underside bevels) and dress the front-left ruined skyline with crisp staggered chipped limestone blocks backed by recessed rubble (zero clunky wedge caps!).
   - **Complete Masonry Coverage:** Ensure Wing B's side wall & upper parapet carry the same crisp hand-dressed varied stone masonry & subtle weathering!
3. Run `python -u "c:\\P\\CosplayDad3D\\labs\\active\\grimdark_foldforge_v3_hq\\run_v3_hq.py" --kit E03 --cycle r6 --samples 24` and confirm **OFFICIAL `QA_PASS` (exit code 0, 0 wide bridges, looseH <= 22mm, 0.0 clash, 1-Plate P2S fit, shield verified)**!
""",
    },
    {
        "kit_id": "V2_02",
        "module": "kit_v2_02_hq_cathedral_transept",
        "slug": "v2_02_hq_cathedral_transept",
        "title": "HQ BattleForged Cathedral Transept",
        "concept_img": r"G:\My Drive\!cosplaydad3d\Grim Dark\13_Cycle5_FoldForge_v2_BattleForged_Table\v2_02_cathedral_transept_accordion\r3\V2_02_r3_audit_3x2.jpg",
        "r5_sheet": r"C:\Users\TUFGaming\.gemini\antigravity\brain\3cbaae95-7e2e-4be9-8bf6-e194b53dfe6a\scratch\V2_02_r5_final2_slicer_truth_2x2.jpg",
        "r6_surgical_brief": """
1. `run_v3_hq.py` line 220 is NOW FIXED (`qa_pass=True` works cleanly!) AND `hq_masonry_and_damage.py` now generates clean true-planar stones (zero diagonal slashes) & smooth terraced stone spall craters (zero spiky starbursts)!
2. Inspect `V2_02_r5_final2_slicer_truth_2x2.jpg` AND fix EVERY remaining visual defect in `kit_v2_02_hq_cathedral_transept.py`:
   - **RIP OUT ALL CRUMPLED-FOIL BOOLEAN WEDGES & CARTOONISH SPIKY REBAR FANGS (Panel 2 Upper-Left)!** Replace that messy upper-left break with clean, authentic stepped broken Gothic ashlar blocks & recessed inner core masonry (zero protruding spikes or crumpled polygons!).
   - **RESTORE CRISP GOTHIC TRACERY (Panel 2):** Fix the pinched playing-card spade (`♠`) cutout in the center window pediment back to a razor-clean symmetric Gothic quatrefoil/trefoil! Smooth the rose window outer ring (`>= 64` segments, slender recessed spokes, zero serrated saw-tooth break!).
   - **VARIED MASONRY & CRISP BATTLE DAMAGE:** Dress the flat gable spandrels & piers cleanly with `build_hq_varied_stone_wall(..., style="gothic_ashlar", relief_min=0.25, relief_max=0.88)` (masked cleanly outside windows & rose!) and replace messy craters with 3-4 clean terraced `build_hq_fractured_crater` stone spalls + fine mortar-aligned `build_hq_crack_polyline` fissures!
   - **ZERO RED OVERHANGS IN PANEL 3:** Chamfer away the tiny red specks under the upper-left rubble lip & pediment apex so Panel 3 is spotless!
3. Run `python -u "c:\\P\\CosplayDad3D\\labs\\active\\grimdark_foldforge_v3_hq\\run_v3_hq.py" --kit V2_02 --cycle r6 --samples 24` and confirm **OFFICIAL `QA_PASS` (exit code 0, 0 wide bridges, looseH <= 22mm, 0.0 clash, 1-Plate P2S fit, shield verified)**!
""",
    },
    {
        "kit_id": "E09",
        "module": "kit_e09_hq_siege_gatehouse",
        "slug": "e09_hq_siege_gatehouse",
        "title": "HQ Foldable Siege Gatehouse Bastion",
        "concept_img": r"G:\My Drive\!cosplaydad3d\Grim Dark\15_Cycle6_Expo_FoldForge_12_Collection\00_Concepts\E09_siege_gatehouse_bastion_concept.jpg",
        "r5_sheet": r"G:\My Drive\!cosplaydad3d\Grim Dark\16_Cycle7_FoldForge_v3_HQ_4Hero_Rebuild\e09_hq_siege_gatehouse\r5\E09_r5_slicer_truth_2x2.jpg",
        "r6_surgical_brief": """
1. `run_v3_hq.py` is NOW FIXED (`qa_pass=True`, banner says `clash=0.0mm3` so the critic knows it folds flat!) AND `hq_masonry_and_damage.py` craters are now smooth terraced rock/concrete spalls (ZERO spiky polygonal starbursts!).
2. Inspect `E09_r5_slicer_truth_2x2.jpg` AND fix EVERY visual defect in `kit_e09_hq_siege_gatehouse.py`:
   - **RESTORE CONCEPT'S HEAVY BRUTALIST OCTAGONAL BUNKER ARCH (NOT A POINTY A-FRAME GABLE!):** Replace the steep pointy triangle arch & upside-down triangle keystone with a bold **wide brutalist octagonal chamfered fortress portal**: 42-deg steep chamfered haunches rising smoothly to a **tight `<= 14.0 mm` flat heavy beveled trapezoidal keystone crown** (`bridges = 0` since `<= 16 mm` gate AND zero screaming red overhang in Panel 3!!). Also eliminate the red overhang sliver inside the arch inner soffit!
   - **TRUE BOARD-FORMED WEATHERED FERROCRETE (NOT STERILE WAFFLE BRICKS!):** Match the concept's poured brutalist bunker aesthetic! Replace uniform running-bond bricks with crisp cast-concrete architectural panels (`build_hq_ferrocrete_formwork_cuts` horizontal shuttering lines + **smooth 16-sided recessed circular tie-rod cones**, NOT 6-sided diamond holes!), armored expansion panel seams, heavy weathered beveled foundation plinth blocks, AND richly detailed **treadplate / cast concrete slab seams + drainage grates** on the removable top roof deck!
   - **ASYMMETRIC HIGH-RES CONCRETE BATTLE DAMAGE (DE-MIRRORED!):** NEVER mirror left/right craters! Place ONE dramatic high-res terraced blown-concrete spall pocket revealing recessed vertical rebar rods on the right gate pier (`build_hq_fractured_crater(..., with_exposed_rebar=True)`), a smaller offset diagonal autocannon spall & sharp branching concrete crack on the upper-left spandrel, and crisp angular chipped arrises (`build_hq_arris_chip_y`) on 2-3 merlon corners & buttress edges!
   - **TIGHT OBVIOUS FLAT-PACK (Panel 4):** Ensure the 3-panel folded bastion is oriented cleanly at 3/4 angle in `folded_m` so Panel 4 unmistakably shows the thin flat 3-layer folded stack (`<= 58 mm`) alongside the `9 mm` flat roof deck & 2 flat blast shutters!
3. Run `python -u "c:\\P\\CosplayDad3D\\labs\\active\\grimdark_foldforge_v3_hq\\run_v3_hq.py" --kit E09 --cycle r6 --samples 24` and confirm **OFFICIAL `QA_PASS` (exit code 0, 0 wide bridges, looseH <= 22mm, 0.0 clash, 1-Plate P2S fit, shield verified)**!
""",
    },
    {
        "kit_id": "E12",
        "module": "kit_e12_hq_shrine_obelisk_cloister",
        "slug": "e12_hq_shrine_obelisk_cloister",
        "title": "HQ Foldable Shrine Obelisk Cloister",
        "concept_img": r"G:\My Drive\!cosplaydad3d\Grim Dark\15_Cycle6_Expo_FoldForge_12_Collection\00_Concepts\E12_shrine_obelisk_cloister_concept.jpg",
        "r5_sheet": r"C:\Users\TUFGaming\.gemini\antigravity\brain\23264574-3fac-4c8f-89d7-a8dbd92ebf5e\scratch\e12_r5_v2\E12_r5_slicer_truth_2x2.jpg",
        "r6_surgical_brief": """
1. `E12 r5` ALREADY looks awesome (`6.6/10` on the ruthless critic — highest of the 4! The varied megalithic temple ashlar & 4-piece flat-pack folding dais skirt + deck + stair are phenomenal!). AND `run_v3_hq.py` is NOW FIXED (`qa_pass=True`!).
2. Inspect `E12_r5_slicer_truth_2x2.jpg` AND fix the EXACT 3 remaining items that blocked `E12` from `>= 8.8/10 SHIP`:
   - **CLEAN UP PYLON DAMAGE & REMOVE WHITE PINHOLE ARTIFACTS (Panel 2):** Remove the jagged spiky needle-sliver tear craters on both tapered flanking pillars & the floating straight diagonal router-slot grooves on the left pillar and lower-left brick; fix the 2 tiny bright white pinhole facets on the right wall! Replace them with clean, broad, terraced sandstone chisel spalls (`<= 37 deg`) + organic mortar-following hairline fractures!
   - **BREAK UP RULER-FLAT SIDE-WING COPINGS & REAR STAIR-STEPS (Panels 1 & 2):** Carve subtle asymmetric chipped notches, a missing half-capstone, and weathered beveled edge breaks into BOTH side-wing wall copings so they match the ancient weathered ruin character of the center wall!
   - **ELIMINATE EVERY RED OVERHANG LINE IN PANEL 3 + CLEAN UP STAIR CHEEKS:** Add `42-deg` support-free chamfered corbel undercuts beneath the projecting dais upper rail coping on BOTH angled front dais walls AND beneath both side-doorway lintel cornices so Panel 3 has **ZERO continuous red overhang bands**! Remove the jarring `^` chevron stamps from the front stair cheek blocks and give the 2-tier grand stair crisp molded newel capstones (keep `max_loose_height <= 18.5 mm`!).
3. Run `python -u "c:\\P\\CosplayDad3D\\labs\\active\\grimdark_foldforge_v3_hq\\run_v3_hq.py" --kit E12 --cycle r6 --samples 24` and confirm **OFFICIAL `QA_PASS` (exit code 0, 0 wide bridges, looseH <= 22mm, 0.0 clash on BOTH folding cloister AND folding dais skirt, 1-Plate P2S fit, shield verified)**!
""",
    },
]

BUILDER_SCHEMA = {
    "type": "object",
    "properties": {
        "cycle": {"type": "string"},
        "qa_pass": {"type": "boolean"},
        "slicer_truth_sheet": {"type": "string"},
        "changes_made": {"type": "string"},
        "wide_bridges_count": {"type": "integer"},
        "max_loose_height_mm": {"type": "number"},
        "pla_g": {"type": "number"},
    },
    "required": ["cycle", "qa_pass", "slicer_truth_sheet", "changes_made", "wide_bridges_count", "max_loose_height_mm", "pla_g"],
}

CRITIC_SCHEMA = {
    "type": "object",
    "properties": {
        "brick_and_surface_realism": {"type": "number"},
        "battle_damage_resolution": {"type": "number"},
        "ruin_skyline_authenticity": {"type": "number"},
        "zero_bridge_and_flatpack": {"type": "number"},
        "overall": {"type": "number"},
        "blockers": {"type": "integer"},
        "verdict": {"type": "string", "enum": ["SHIP", "FIX"]},
        "harsh_critique": {"type": "string"},
        "priority_fixes": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "brick_and_surface_realism", "battle_damage_resolution", "ruin_skyline_authenticity",
        "zero_bridge_and_flatpack", "overall", "blockers", "verdict", "harsh_critique", "priority_fixes",
    ],
}


async def polish_kit(spec):
    kid = spec["kit_id"]
    mod = spec["module"]
    slug = spec["slug"]
    kit_script = HQ_DIR / f"{mod}.py"
    kdir = OUT_ROOT / slug
    hp = kdir / f"{kid}_hq_history.json"
    prev_hist = json.loads(hp.read_text(encoding="utf-8")) if hp.is_file() else {"history": []}
    history = list(prev_hist.get("history", []))

    builder = agent(
        prompt=f"""You are the Lead 3D CAD Sculptor polishing `{kid}` ({spec['title']}) to museum-grade Bambu Studio Slicer-Truth perfection (`PRO >= 8.5/10`, `0` blockers, `QA_PASS`).
Rules:
- Edit ONLY `{kit_script}` (do NOT touch `run_v3_hq.py`, `hq_masonry_and_damage.py`, or shared repo files!).
- Run `python -u "{HQ_DIR / 'run_v3_hq.py'}" --kit {kid} --cycle <rN> --samples 24` and confirm **exit code 0 (`QA_PASS`)**!
- Always visually inspect the generated `{kdir / '<rN>' / f'{kid}_<rN>_slicer_truth_2x2.jpg'}` via `read_file` before calling `finish`.""",
        role=f"HQ Polish Builder {kid}",
        type_name="self",
        workspace="inherit",
        model="inherit",
    )

    best_cycle = prev_hist.get("best_cycle")
    best_score = float(prev_hist.get("best_score", -1.0))
    final_status = "MAX_CYCLES"
    prev_crit = None

    for step_i in range(MAX_EXTRA_CYCLES):
        r_num = 6 + step_i
        cid = f"r{r_num}"
        if step_i == 0:
            b_prompt = f"""Execute Final Museum Polish Cycle `{cid}` on `{kid}` (`{kit_script}`)!
First read `{kit_script}` AND visually inspect `{spec['r5_sheet']}` & `{spec['concept_img']}` via `read_file`.

EXACT SURGICAL FIXES FOR `{cid}`:
{spec['r6_surgical_brief']}

Verify official `QA_PASS` via `run_v3_hq.py --kit {kid} --cycle {cid} --samples 24`, visually inspect `{kdir / cid / f'{kid}_{cid}_slicer_truth_2x2.jpg'}`, and call `finish`."""
        else:
            b_prompt = f"""Execute Follow-Up Polish Cycle `{cid}` on `{kid}` (`{kit_script}`)!
Ruthless Slicer-Truth Pro Critic scored `{history[-1]['cycle']}`:
  - Overall: `{prev_crit['overall']}/10` (brk={prev_crit['brick_and_surface_realism']}, dmg={prev_crit['battle_damage_resolution']}, sky={prev_crit['ruin_skyline_authenticity']}, bf={prev_crit['zero_bridge_and_flatpack']}, blk={prev_crit['blockers']})
  - Critique: {prev_crit['harsh_critique']}
  - Priority Fixes:
{chr(10).join('    ' + str(i+1) + '. ' + fx for i, fx in enumerate(prev_crit['priority_fixes']))}

Fix EVERY remaining blocker cleanly in `{kit_script}`, run `run_v3_hq.py --kit {kid} --cycle {cid} --samples 24` until `QA_PASS`, visually verify `{kdir / cid / f'{kid}_{cid}_slicer_truth_2x2.jpg'}`, and call `finish`."""

        b_res = await builder(b_prompt, BUILDER_SCHEMA)

        c_prompt = f"""You are a BRUTALLY HONEST tabletop miniature sculptor & 3D printer owner inspecting `{kid}` ({spec['title']}) Cycle `{cid}` right inside a **flat-shaded Bambu Studio viewport** before deciding whether to spend 6 hours printing it.
Read BOTH images via `read_file` (`MediaResolution="high"` on the Slicer-Truth sheet!):
  1. Slicer-Truth 2x2 Sheet: `{b_res['slicer_truth_sheet']}`
  2. Reference Concept: `{spec['concept_img']}`

Automated QA metrics (measured directly on exported STLs):
  - `qa_pass = {b_res['qa_pass']}` (`clash=0.0mm3` in the banner means ZERO geometric collision across 10 fold angles — NOT "doesn't fold"!)
  - `wide_bridges = {b_res['wide_bridges_count']}` (horizontal spans > 16mm)
  - `max_loose_height = {b_res['max_loose_height_mm']} mm` (all non-hinged parts <= 22mm!)
  - `pla = {b_res['pla_g']} g`

Grade STRICTLY AND HONESTLY on all 4 axes:
- `brick_and_surface_realism` (Panels 1 & 2): Varied hand-dressed masonry / weathered board-formed concrete with organic depth, mortar, and crisp flat-shaded craft (ZERO waffle-grid or diagonal polygon slashes)?
- `battle_damage_resolution` (Panel 2): Clean high-res terraced stone/concrete spalls, sharp mortar-following hairline cracks, & realistic chipped arrises (ZERO 8-bit low-poly blobs, spiky starburst needles, or mirrored damage)?
- `ruin_skyline_authenticity` (Panels 1 & 2): Authentic stepped/fractured architectural masonry roofline & concept-faithful silhouette (ZERO Minecraft stairs or jagged spikes)?
- `zero_bridge_and_flatpack` (Panels 3 & 4): Virtually zero red unsupported overhangs/bridges in Panel 3 AND genuine compact flat-pack layout of EVERY component (walls + decks + stairs + shutters, zero exposed exterior corner hinge barrels) in Panel 4?

Set `verdict = "SHIP"` ONLY if `qa_pass == True`, `overall >= 8.5`, EVERY subscore `>= 8.2`, and `blockers == 0`! Otherwise set `verdict = "FIX"` and give crisp, actionable geometric fixes."""

        c_res = await agent(
            prompt=c_prompt,
            schema=CRITIC_SCHEMA,
            role=f"Slicer Critic {kid} {cid} (pro)",
            type_name="research",
            workspace="inherit",
            model="pro",
        )
        prev_crit = c_res

        rec = {
            "cycle": cid,
            "qa_pass": b_res["qa_pass"],
            "wide_bridges": b_res["wide_bridges_count"],
            "max_loose_h": b_res["max_loose_height_mm"],
            "pla_g": b_res["pla_g"],
            "overall": c_res["overall"],
            "bricks": c_res["brick_and_surface_realism"],
            "damage": c_res["battle_damage_resolution"],
            "skyline": c_res["ruin_skyline_authenticity"],
            "bridge_flat": c_res["zero_bridge_and_flatpack"],
            "blockers": c_res["blockers"],
            "verdict": c_res["verdict"],
            "harsh_critique": c_res["harsh_critique"],
            "priority_fixes": c_res["priority_fixes"],
            "changes_made": b_res["changes_made"],
            "slicer_truth_sheet": b_res["slicer_truth_sheet"],
        }
        history.append(rec)

        log(
            f"[{kid} {cid}] QA={'PASS' if b_res['qa_pass'] else 'FAIL'} | "
            f"PRO={c_res['overall']:.1f} (brk={c_res['brick_and_surface_realism']:.1f}, "
            f"dmg={c_res['battle_damage_resolution']:.1f}, sky={c_res['ruin_skyline_authenticity']:.1f}, "
            f"bf={c_res['zero_bridge_and_flatpack']:.1f}) | brg={b_res['wide_bridges_count']} "
            f"lh={b_res['max_loose_height_mm']:.1f}mm | blk={c_res['blockers']} | {c_res['verdict']}"
        )

        if b_res["qa_pass"] and c_res["overall"] > best_score:
            best_score = c_res["overall"]
            best_cycle = cid

        if (
            b_res["qa_pass"]
            and c_res["verdict"] == "SHIP"
            and c_res["blockers"] == 0
            and c_res["overall"] >= 8.5
            and min(
                c_res["brick_and_surface_realism"],
                c_res["battle_damage_resolution"],
                c_res["ruin_skyline_authenticity"],
                c_res["zero_bridge_and_flatpack"],
            ) >= 8.2
        ):
            final_status = "CONVERGED_SHIP"
            break

    del builder
    out_h = {
        "kit_id": kid,
        "slug": slug,
        "title": spec["title"],
        "cycles_run": len(history),
        "best_cycle": best_cycle or history[-1]["cycle"],
        "best_score": best_score,
        "final_status": final_status,
        "history": history,
    }
    hp.write_text(json.dumps(out_h, indent=2), encoding="utf-8")
    return out_h


phase("FoldForge v3 HQ Final Museum Polish Sprint (r6-r8): E03, V2_02, E09, E12")
results = await parallel(POLISH_SPECS, polish_kit)

log("=== FOLDFORGE V3 HQ POLISH COMPLETE ===")
for r in results:
    log(f"  {r['kit_id']:5s}: {r['final_status']} | cycles={r['cycles_run']} | best={r['best_cycle']} ({r['best_score']:.1f}/10)")
print(json.dumps(results, indent=2))
