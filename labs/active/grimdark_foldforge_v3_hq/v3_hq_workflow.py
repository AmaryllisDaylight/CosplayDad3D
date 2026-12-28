#!/usr/bin/env python3
"""
FoldForge v3 HQ — 4-Hero Rebuild & Ruthless Bambu Slicer-Truth Grading Workflow
===============================================================================
Rebuilds the 4 user-flagged bad kits (`E03`, `V2_02`, `E09`, `E12`) in parallel using
`hq_masonry_and_damage.py` (ZERO 8-bit waffle bricks, ZERO low-res pixelated craters,
ZERO Minecraft stair ruins, ZERO unsupported bridges > 16 mm, ZERO bulky non-folding inserts!)
and grades EVERY cycle with a **ruthless impartial `PRO` Critic** looking at the flat-shaded
Bambu Studio Slicer-Truth 2x2 sheet (min 3 cycles, max 5 cycles; converges only when
QA PASS + Pro overall >= 8.5 + every subscore >= 8.2 + 0 blockers + SHIP).
"""

import json
from pathlib import Path

WS = Path(r"c:\P\CosplayDad3D")
HQ_DIR = WS / "labs" / "active" / "grimdark_foldforge_v3_hq"
OUT_ROOT = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark\16_Cycle7_FoldForge_v3_HQ_4Hero_Rebuild")

MIN_CYCLES = int(args.get("min_cycles", 3))
MAX_CYCLES = int(args.get("max_cycles", 5))

KIT_SPECS = [
    {
        "kit_id": "E03",
        "module": "kit_e03_hq_reliquary_gatehouse",
        "slug": "e03_hq_reliquary_gatehouse",
        "title": "HQ Foldable Reliquary Gatehouse",
        "old_script": r"c:\P\CosplayDad3D\labs\active\grimdark_expo_foldforge_12\kit_e03_reliquary_gatehouse.py",
        "concept_img": r"G:\My Drive\!cosplaydad3d\Grim Dark\15_Cycle6_Expo_FoldForge_12_Collection\00_Concepts\E03_reliquary_gatehouse_concept.jpg",
        "specific_mission": """
1. DELETE EVERY SINGLE `build_chamfered_ashlar_facade` / `beveled_front_stone` repetitive chocolate-bar waffle brick AND DELETE `run_battleforge_panel` coarse 0.92mm QEM remeshing!
2. Dress ALL masonry walls (front gatehouse, corner bastion, side wing, interior walls) using `hq_masonry_and_damage.build_hq_varied_stone_wall(..., style="gothic_ashlar", relief_min=0.28, relief_max=1.02)` — real variable course heights (4.0-9.0mm), irregular stone lengths (headers + stretchers + paired split-height filler stones), subtle per-stone face tilt, split quarry-chisel planes, and chipped stone corners!
3. KILL ALL Minecraft stair-stepped ruin parapets! Replace both the broken upper-left gatehouse parapet AND Wing B's rear ruined peak with `hq_masonry_and_damage.build_hq_broken_stone_skyline(...)` — jagged oblique cleavage crowned with individual canted, fractured stone blocks!
4. KILL ALL low-res 9-sided pixelated craters! Carve 3-4 dramatic high-res 30-facet `build_hq_fractured_crater` impacts + sharp `build_hq_crack_polyline` branching V-fissures + `build_hq_arris_chip_y` corner/buttress spalls directly via exact manifold3d booleans (ZERO coarse remesh/QEM!).
5. Keep the fixed monolithic corner bastion return (`Y <= 28.80`, ZERO corner gap!), soaring 3-order pointed Gothic arch (`<= 38 deg`), hidden interior corner hinge (`hx=-15, hy=+15`, `knuckle_wall >= 1.50 mm`), thin `10 mm` Drop-Lock v2 deck (`base >= 54 mm`), 2 print-flat Gothic chevron shutters, and ZERO wide horizontal bridges (`<= 16 mm`)!
""",
    },
    {
        "kit_id": "V2_02",
        "module": "kit_v2_02_hq_cathedral_transept",
        "slug": "v2_02_hq_cathedral_transept",
        "title": "HQ BattleForged Cathedral Transept",
        "old_script": r"c:\P\CosplayDad3D\labs\active\grimdark_foldforge_v2\kit_v2_02_cathedral_transept.py",
        "concept_img": r"G:\My Drive\!cosplaydad3d\Grim Dark\13_Cycle5_FoldForge_v2_BattleForged_Table\v2_02_cathedral_transept_accordion\r3\V2_02_r3_audit_3x2.jpg",
        "specific_mission": """
1. Keep V2_02's iconic Gothic Cathedral Transept 3-panel U-bay architecture (circular rose windows, Y-tracery lancets, stepped Gothic buttresses, tall vaulted arches, 3 removable snap-in Gothic shutters, Drop-Lock v2 balcony at Z=76.2mm, AND 100% hidden interior/offset-jog hinges `H_L` + `H_R` with ZERO exposed exterior corner hinge barrels!).
2. COMPLETELY UPGRADE THE BRICKS! Do NOT rely on F01's boring uniform groove lines OR coarse `run_battleforge_panel` 0.92mm crater mush! Instead, either build clean Gothic masonry wall cores OR overlay rich hand-dressed varied stone courses (`build_hq_varied_stone_wall(..., style="gothic_ashlar", relief_min=0.26, relief_max=0.92)` strictly masked outside rose windows, lancet tracery, buttresses & seam clearances!) on BOTH exterior & interior piers, spandrels, and gables so every single stone looks individually hand-laid under flat-shaded Bambu Studio lighting!
3. Upgrade BOTH broken flanking wing gable skylines with `build_hq_broken_stone_skyline(...)` exposing individual fractured Gothic masonry blocks along the diagonal ruin edges (zero Lego stair-steps!).
4. Replace ALL old coarse BattleForge craters with crisp high-res 30-facet `build_hq_fractured_crater` + sharp `build_hq_crack_polyline` radiating fissures + `build_hq_arris_chip_y` weathered corner chips via exact manifold3d booleans (ZERO coarse QEM smearing!).
5. Verify ZERO wide horizontal bridges (`<= 16 mm`), `0.0000 mm^3` fold/ext/shutter clash, thin flat deck (`<= 12 mm`), and `knuckle_wall >= 1.50 mm`!
""",
    },
    {
        "kit_id": "E09",
        "module": "kit_e09_hq_siege_gatehouse",
        "slug": "e09_hq_siege_gatehouse",
        "title": "HQ Foldable Siege Gatehouse Bastion",
        "old_script": r"c:\P\CosplayDad3D\labs\active\grimdark_expo_foldforge_12\kit_e09_siege_gatehouse_bastion.py",
        "concept_img": r"G:\My Drive\!cosplaydad3d\Grim Dark\15_Cycle6_Expo_FoldForge_12_Collection\00_Concepts\E09_siege_gatehouse_bastion_concept.jpg",
        "specific_mission": """
1. ELIMINATE THE 39mm FLAT HORIZONTAL GATE BRIDGE COMPLETELY!! Redesign the main vehicle archway top from a flat 39mm bridge into a bold, armored **steep <= 41 deg pointed/chamfered brutalist vault arch** (flat crown width <= 6.0 mm max, rising at >= 48 deg from horizontal / <= 42 deg overhang from vertical so it prints 100% genuinely support-free with ZERO red bridge overhang in Bambu Studio!).
2. ALSO check the two side-wall firing slits (`Bay 1` & `Bay 2`) and shutter bays: make sure their tops use <= 41 deg beveled/peaked headers OR widths <= 14.5 mm so `audit_wide_bridges_mm` returns **0 wide bridges ANYWHERE on the entire kit**!
3. UPGRADE SURFACE DETAIL & BATTLE DAMAGE: Do NOT use coarse `run_battleforge_panel` mottling! Dress the brutalist walls with authentic **board-formed weathered ferrocrete** (`build_hq_ferrocrete_formwork_cuts` horizontal timber shuttering seams + chamfered tie-rod form cone pockets), heavy varied dressed stone foundation blocks along the lower armored plinth (`build_hq_varied_stone_wall(..., style="monumental_temple", relief_min=0.25, relief_max=0.80)` on the lower base band where appropriate OR crisp recessed ferrocrete armor plates), AND **2-3 dramatic high-res 32-facet `build_hq_fractured_crater(..., with_exposed_rebar=True)` blown-concrete spalls exposing recessed vertical steel rebar rods** + razor-sharp `build_hq_crack_polyline` concrete fractures & `build_hq_arris_chip_y` corner spalls!
4. Keep E09's 6 stout battlement merlons, machicolation brackets, recessed hidden interior hinges (`H_L` + `H_R`, `knuckle_wall >= 1.50 mm`), thin `9 mm` Drop-Lock v2 roof deck (`base >= 54 mm`), 2 removable snap-in blast shutters, and `0.0000 mm^3` clash!
""",
    },
    {
        "kit_id": "E12",
        "module": "kit_e12_hq_shrine_obelisk_cloister",
        "slug": "e12_hq_shrine_obelisk_cloister",
        "title": "HQ Foldable Shrine Obelisk Cloister",
        "old_script": r"c:\P\CosplayDad3D\labs\active\grimdark_expo_foldforge_12\kit_e12_shrine_obelisk_cloister.py",
        "concept_img": r"G:\My Drive\!cosplaydad3d\Grim Dark\15_Cycle6_Expo_FoldForge_12_Collection\00_Concepts\E12_shrine_obelisk_cloister_concept.jpg",
        "specific_mission": """
1. MAKE THE ENTIRE CENTER DAIS FOLD FLAT!! The old `e12_altar_dais` was a bulky 57mm-tall non-folding solid block — COMPLETELY REPLACE IT with a **true multi-part flat-pack dais system**:
   - `e12_hinged_cloister_walls` (PIP folding unit #1): The 3-panel 120-deg hidden-hinge sanctuary obelisk back cloister (folds completely flat!).
   - `e12_hinged_dais_skirt` (PIP folding unit #2!!): A **3-panel hidden-hinge folding octagonal front dais perimeter wall** (`H = 52.0 mm` incl. stepped molding, temple pilasters, low balustrade curb, front stair opening, and interior corbel deck ledges with Drop-Lock v2 bosses!) — hinged strictly on its 2 interior obtuse corners so it folds flat to `~28-36 mm` with `0.0000 mm^3` clash across 10 fold angles!
   - `e12_sanctuary_deck` (loose flat part, `H <= 10.0 mm`!): Thin flat carved sandstone flagstone top deck (`Z = 43.2 -> 52.0 mm`, `base >= 54.0 mm`, upright `COSPLAY / DAD 3D` shield on underside!) that drops onto BOTH the unfolded cloister back corbels AND the unfolded dais skirt corbels — locking both folding pieces together into ONE rock-solid temple platform!
   - `e12_grand_stair` (loose flat part, **`H <= 20.0 mm`**!): A sleek flat-printing stepped sandstone stair unit (prints lying flat on its back or split cleanly so its print height is `<= 20.0 mm`!) that hooks/slots into the front opening of `e12_hinged_dais_skirt` (`0.0000 mm^3` clash)!
   - Pass BOTH `[folded_cloister_m, folded_dais_skirt_m]` in `res["folded_units"]`, BOTH `("e12_hinged_cloister_walls", "e12_hinged_dais_skirt")` in `res["pip_keys"]`, and verify 10-angle fold clash `== 0.0000 mm^3` on BOTH folding units!
2. UPGRADE TEMPLE STONE MASONRY & BATTLE DAMAGE! Replace boring uniform wall grooves with high-variation hand-dressed weathered temple masonry (`build_hq_varied_stone_wall(..., style="monumental_temple", relief_min=0.28, relief_max=0.95)` across cloister walls AND folding dais skirt panels!), organic broken stone blocks along the ruined upper parapet (`build_hq_broken_stone_skyline`), AND high-res 30-facet `build_hq_fractured_crater` + sharp `build_hq_crack_polyline` sandstone fissures + `build_hq_arris_chip_y` obelisk/pylon edge chips!
3. Keep the monumental carved chevron-diamond central obelisk, flanking tapered broken pylons, and 2 recessed temple portal doors with **steep <= 41 deg chamfered/peaked lintels** (ZERO wide horizontal bridges `> 16 mm`!) + 2 flat snap-in shutters — ALL fitting cleanly on **1 Bambu Lab P2S plate (`<= 256x256 mm`)**!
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


async def converge_hq_kit(spec):
    kid = spec["kit_id"]
    mod = spec["module"]
    slug = spec["slug"]
    kit_script = HQ_DIR / f"{mod}.py"
    kdir = OUT_ROOT / slug
    kdir.mkdir(parents=True, exist_ok=True)

    builder = agent(
        prompt=f"""You are the Lead 3D CAD Sculptor & Mechanical Engineer rebuilding `{kid}` ({spec['title']}) to TRUE MUSEUM/ZBRUSH STANDARD under flat-shaded Bambu Studio lighting.
Workspace rules:
- Write ONLY to `{kit_script}` (do NOT edit shared repo files, `hq_masonry_and_damage.py`, `run_v3_hq.py`, or any old v2/expo12 scripts!).
- Read `{HQ_DIR / 'hq_masonry_and_damage.py'}` and `{HQ_DIR / 'run_v3_hq.py'}` and `{spec['old_script']}` first so you use every new HQ masonry/fracture helper properly and know the exact `build_hq_kit(cycle_id)` return schema.
- NEVER use `build_chamfered_ashlar_facade` waffle bricks or coarse `run_battleforge_panel` 0.92mm QEM decimation! Use exact `manifold3d` booleans with `build_hq_varied_stone_wall`, `build_hq_broken_stone_skyline`, `build_hq_fractured_crater`, `build_hq_crack_polyline`, `build_hq_arris_chip_y`, and `build_hq_ferrocrete_formwork_cuts`.
- Every run MUST execute: `python -u "{HQ_DIR / 'run_v3_hq.py'}" --kit {kid} --cycle <rN> --samples 24` and achieve `PASS` (0 wide bridges > 16 mm, max loose height <= 22.0 mm, 0.0000 mm^3 fold/ext/shutter clash, ov52 <= 3.5%, 1-Plate P2S fit, upright COSPLAY / DAD 3D shield!).
- Return exact JSON matching the schema via `finish`.""",
        role=f"HQ Builder {kid}",
        type_name="self",
        workspace="inherit",
        model="inherit",
    )

    history = []
    best_cycle = None
    best_score = -1.0
    final_status = "MAX_CYCLES"
    prev_crit = None

    for c_idx in range(1, MAX_CYCLES + 1):
        cid = f"r{c_idx}"
        if c_idx == 1:
            b_prompt = f"""Build `{kid}` ({spec['title']}) Cycle `r1` at `{kit_script}`!
First read:
  1. `{HQ_DIR / 'hq_masonry_and_damage.py'}`
  2. `{HQ_DIR / 'run_v3_hq.py'}`
  3. `{spec['old_script']}` (read-only reference for exact proven hinge kinematics & dimensions!)
  4. Visually inspect `{spec['concept_img']}` via `read_file` (MediaResolution="medium").

SPECIFIC REBUILD REQUIREMENTS FOR `{kid}`:
{spec['specific_mission']}

After writing `{kit_script}`, run:
  `python -u "{HQ_DIR / 'run_v3_hq.py'}" --kit {kid} --cycle {cid} --samples 24`
Fix any QA failure (wide bridge > 16mm, bulky loose part > 22mm, fold/ext/shutter clash, ov52, plate fit, shield) until `PASS`!
Inspect the generated `{kdir / cid / f'{kid}_{cid}_slicer_truth_2x2.jpg'}` via `read_file` to sanity-check it yourself before calling `finish`."""
        else:
            b_prompt = f"""Execute Review-and-Fix Cycle `{cid}` for `{kid}`!
The ruthless Bambu Slicer-Truth Pro Critic graded `{history[-1]['cycle']}`:
  - Overall: `{prev_crit['overall']}/10` (bricks=`{prev_crit['brick_and_surface_realism']}`, damage=`{prev_crit['battle_damage_resolution']}`, skyline=`{prev_crit['ruin_skyline_authenticity']}`, bridge/flatpack=`{prev_crit['zero_bridge_and_flatpack']}`, blockers=`{prev_crit['blockers']}`)
  - Harsh Critique: {prev_crit['harsh_critique']}
  - Priority Fixes:
{chr(10).join('    ' + str(i+1) + '. ' + fx for i, fx in enumerate(prev_crit['priority_fixes']))}

Re-inspect `{history[-1]['slicer_truth_sheet']}`, make REAL high-craft geometric improvements in `{kit_script}` addressing EVERY priority fix (more brick variation, crisper fractures/cracks, cleaner ruin silhouette, zero red overhangs, tighter flat-pack!), re-run:
  `python -u "{HQ_DIR / 'run_v3_hq.py'}" --kit {kid} --cycle {cid} --samples 24`
until `PASS`, visually verify `{kdir / cid / f'{kid}_{cid}_slicer_truth_2x2.jpg'}`, and call `finish`."""

        b_res = await builder(b_prompt, BUILDER_SCHEMA)

        # Fresh, ZERO-MERCY impartial PRO Critic inspecting the Flat-Shaded Bambu Slicer-Truth 2x2 sheet!
        c_prompt = f"""You are a BRUTALLY HONEST tabletop miniature sculptor & 3D printer owner inspecting `{kid}` ({spec['title']}) Cycle `{cid}` right inside a **flat-shaded Bambu Studio viewport** before deciding whether to waste 6 hours of filament printing it.
Read BOTH images via `read_file` (`MediaResolution="high"` for the slicer-truth sheet!):
  1. Slicer-Truth 2x2 Sheet: `{b_res['slicer_truth_sheet']}`
  2. Reference Concept: `{spec['concept_img']}`

Automated QA: qa_pass={b_res['qa_pass']}, wide_bridges={b_res['wide_bridges_count']}, max_loose_height={b_res['max_loose_height_mm']}mm, pla={b_res['pla_g']}g.

BE RUTHLESS — DO NOT GRADE ON A CURVE!
The user JUST rejected our previous generation as "8-bit shit with a hinge". Look closely at ALL 4 panels of the flat-shaded Slicer-Truth sheet:
- **Panel 1 (Flat-Shaded Bambu Slicer View) & Panel 2 (3.0x Extreme Macro):**
  - Do the bricks/masonry look genuinely varied, hand-dressed, organic, and museum-grade — OR do they look repetitive, chocolate-bar waffle-grid, sterile, or flat? (If repetitive/waffle -> `brick_and_surface_realism <= 6.5` & add blocker!)
  - Does the battle damage (craters, fractures, cracks, rebar spalls, chipped corners) look razor-sharp and high-res — OR pixelated, 8-bit, low-poly, blobby, or absent? (If low-res/8-bit/missing -> `battle_damage_resolution <= 6.5` & add blocker!)
  - Do broken parapets/skylines look like real jagged fractured stone courses — OR Minecraft stair-steps? (If Minecraft stairs -> `ruin_skyline_authenticity <= 6.5` & add blocker!)
- **Panel 3 (Overhang & Bridge Heatmap — RED = >50 deg / unsupported!):**
  - Look right into the main arch/gate and windows! Is there ANY big screaming RED horizontal bridge roof or unsupported overhang? (Tiny micro-specks in mortar grooves are fine; ANY wide red arch/gate ceiling -> `zero_bridge_and_flatpack <= 6.0` & add blocker!)
- **Panel 4 (Complete Flat-Pack Travel Layout):**
  - Does EVERY piece (including E12's center dais!) genuinely fold/pack flat with zero exposed exterior hinges and zero giant solid blocks? (If bulky non-folding block -> `zero_bridge_and_flatpack <= 6.0` & add blocker!)

Set `verdict = "SHIP"` ONLY if `qa_pass == True`, `overall >= 8.5`, EVERY subscore `>= 8.2`, and `blockers == 0`! Otherwise set `verdict = "FIX"` and give 3-4 laser-specific geometric fixes for the next cycle."""

        c_res = await agent(
            prompt=c_prompt,
            schema=CRITIC_SCHEMA,
            role=f"Ruthless Slicer Critic {kid} {cid} (pro)",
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
            c_idx >= MIN_CYCLES
            and b_res["qa_pass"]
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
    (kdir / f"{kid}_hq_history.json").write_text(json.dumps(out_h, indent=2), encoding="utf-8")
    return out_h


phase("FoldForge v3 HQ 4-Hero Rebuild & Slicer-Truth Convergence (E03, V2_02, E09, E12)")
results = await parallel(KIT_SPECS, converge_hq_kit)

log("=== FOLDFORGE V3 HQ REBUILD COMPLETE ===")
for r in results:
    log(f"  {r['kit_id']:5s}: {r['final_status']} | cycles={r['cycles_run']} | best={r['best_cycle']} ({r['best_score']:.1f}/10)")
print(json.dumps(results, indent=2))
