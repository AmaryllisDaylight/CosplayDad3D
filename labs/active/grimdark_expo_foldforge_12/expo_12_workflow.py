"""
Dynamic `run_workflow` script for Cycle 6: Expo FoldForge 12-Piece Collection (E01–E12).
Runs a wave of Expo kits in parallel, each with:
  - 1 persistent Builder agent (`type_name="self"`) owning ONLY its isolated `kit_e##_*.py`
  - Fresh impartial Critic agents (`type_name="research"`) grading `E##_c#_vs_concept.jpg` + `E##_c#_audit_3x2.jpg`
  - Hard minimum 5 genuine review-and-fix cycles (`c1..c5`), auto-continuing up to `c10` until `SHIP` (`>= 8.0` Pro, 0 blockers, QA PASS)!
"""

import json
from pathlib import Path

OUT_ROOT = Path(r"G:\My Drive\!cosplaydad3d\Grim Dark\15_Cycle6_Expo_FoldForge_12_Collection")
LAB_DIR = Path(r"c:\P\CosplayDad3D\labs\active\grimdark_expo_foldforge_12")
CONCEPTS_DIR = OUT_ROOT / "00_Concepts"

KIT_SPECS = {
    "E01": {
        "slug": "e01_bell_tower_bastion",
        "module": "kit_e01_bell_tower_bastion.py",
        "title": "Foldable Bell Tower Bastion",
        "genre": "Gothic",
        "color": "#7D8085",
        "concept": "E01_bell_tower_bastion_concept.jpg",
        "topology": (
            "1-PIECE PRINT-IN-PLACE 4-WALL SQUARE BELL TOWER (~112x112x148 mm) with ALL 3 HINGES HIDDEN INSIDE "
            "(ZERO exterior corner cylinders!): Back wall (B) + Right wall (R, folds -90 deg inward around interior H_R) "
            "+ Left wall (L, offset-jog interior H_L ~34 mm down L, rear stub fused monolithically to B!) "
            "+ Front wall (F, folds +90 deg inward around interior corner H_F at front-left of L so F lies flat against L, "
            "then (L+F) folds +90 deg inward over R into a tight 4-layer flat brick!). "
            "All 4 walls intact up to Z=76.2 mm with pointed doorway on front-left, 2 removable ground-floor Gothic lancet "
            "shutters, and 2-sided tall ruined battlemented upper belfry rising to Z=148 mm with tall louvered Gothic belfry "
            "arches + Drop-Lock v2 flagstone floor deck at Z=76.2 mm (>=56 mm flat base, upright 24 mm COSPLAY/DAD 3D shield!)."
        ),
        "balcony_z": 76.2,
    },
    "E02": {
        "slug": "e02_abbey_cloister_walk",
        "module": "kit_e02_abbey_cloister_walk.py",
        "title": "Foldable Abbey Cloister Walk",
        "genre": "Gothic",
        "color": "#7D8085",
        "concept": "E02_abbey_cloister_walk_concept.jpg",
        "topology": (
            "3-PANEL 90-DEG U-SHAPED MONASTIC CLOISTER (~144x96x115 mm) with OFFSET-JOG HIDDEN INTERIOR H_L "
            "(~26 mm down Left Wing, rear corner fused monolithically onto Center Wall!) + INTERIOR CORNER H_R "
            "(Right folds -90 deg inward, Left folds +90 deg inward over Right -> ~43 mm 3-layer flat stack, ZERO exterior hinges!). "
            "Features tall pointed Gothic cloister arcades along all 3 walls, 3 removable print-flat slatted Gothic shutters, "
            "dead-flat Drop-Lock v2 medieval flagstone roof-walk deck at Z=76.2 mm (>=64 mm base, upright 26 mm shield), "
            "pierced quatrefoil crenellated stone parapets, and twin ruined Gothic gable pinnacle stubs at rear corners!"
        ),
        "balcony_z": 76.2,
    },
    "E03": {
        "slug": "e03_reliquary_gatehouse",
        "module": "kit_e03_reliquary_gatehouse.py",
        "title": "Foldable Reliquary Gatehouse",
        "genre": "Gothic",
        "color": "#7D8085",
        "concept": "E03_reliquary_gatehouse_concept.jpg",
        "topology": (
            "2-WING 90-DEG L-CORNER FORTIFIED GATEHOUSE (~152x128x136 mm) with V2_01-STYLE HIDDEN INTERIOR CORNER HINGE "
            "(seamless monolithic stepped stone corner outside; wings fold 90->0 deg inward face-to-face into ~30 mm 2-layer brick, "
            "interdigitated corbels!). Wing A features a grand walkable pointed Gothic gateway portal arch flanked by stepped "
            "stone bastion pilasters & overhanging corbeled crenellated battlements; Wing B is a ruined guardhouse wall with "
            "2 removable ground-floor pointed Gothic storm shutters + Drop-Lock v2 flagstone walkway deck at Z=76.2 mm (>=60 mm base)!"
        ),
        "balcony_z": 76.2,
    },
    "E04": {
        "slug": "e04_refinery_silo_bastion",
        "module": "kit_e04_refinery_silo_bastion.py",
        "title": "Foldable Refinery Silo Bastion",
        "genre": "Industrial",
        "color": "#65707A",
        "concept": "E04_refinery_silo_bastion_concept.jpg",
        "topology": (
            "3-PANEL 120-DEG ANGLED REFINERY SILO BASTION (~164x96x112 mm) with OFFSET-JOG HIDDEN INTERIOR H_L "
            "(~26 mm down Left Wing, back-left 120-deg corner fused monolithically onto Center!) + INTERIOR CORNER H_R "
            "(Right folds -120 deg inward, Left folds +120 deg inward over Right -> ~46 mm 3-layer flat stack, ZERO exterior hinges!). "
            "Outer armored concrete walls feature 3 tall embedded vertical ribbed pressure-tank half-silos with bolted steel collar "
            "rings & domed tops, vertical pipe manifolds, pressure-gauge panels, 2 removable rectangular blast-port shutters, and an "
            "interior Drop-Lock v2 treadplate deck at Z=76.2 mm (>=56 mm flat base, notched steel safety merlons)!"
        ),
        "balcony_z": 76.2,
    },
    "E05": {
        "slug": "e05_gantry_overpass_bridge",
        "module": "kit_e05_gantry_overpass_bridge.py",
        "title": "Foldable Gantry Overpass Bridge",
        "genre": "Industrial",
        "color": "#65707A",
        "concept": "E05_gantry_overpass_bridge_concept.jpg",
        "topology": (
            "OPEN-THROUGH ELEVATED INDUSTRIAL-GOTHIC OVERPASS BRIDGE (~192x84x98 mm): TWO matching foldable L-shaped "
            "stepped Gothic-industrial abutment piers (each pier is a 2-panel 90-deg hidden-interior-hinge foldable bastion "
            "folding dead-flat from ~74 mm to ~28 mm thick, ZERO exterior hinges!) locked together into a rock-solid open-through "
            "underpass bridge by a chunky Drop-Lock v2 Elevated Crenellated Girder Bridge Deck at Z=76.2 mm (~188x68 mm, >=58 mm "
            "flat roadway, 4 drafted Drop-Lock sockets, arched truss haunches, low crenellated parapets, upright 26 mm shield!), "
            "plus 2 removable ground-floor riveted inspection-grate shutters seated inside the pier Gothic arches!"
        ),
        "balcony_z": 76.2,
    },
    "E06": {
        "slug": "e06_armored_cargo_depot",
        "module": "kit_e06_armored_cargo_depot.py",
        "title": "Foldable Armored Cargo Depot",
        "genre": "Industrial",
        "color": "#687078",
        "concept": "E06_armored_cargo_depot_concept.jpg",
        "topology": (
            "3-PANEL 90-DEG U-SHAPED ARMORED CARGO DEPOT (~154x98x102 mm) with OFFSET-JOG HIDDEN INTERIOR H_L "
            "(~26 mm down Left Wing, rear-left corner fused monolithically onto Center!) + INTERIOR CORNER H_R "
            "(Right folds -90 deg inward, Left folds +90 deg inward over Right -> ~43 mm 3-layer stack, ZERO exterior hinges!). "
            "Exterior walls feature bold vertical corrugated steel cargo-container ribs, riveted structural corner castings, "
            "interior crane-rail brackets, 2 removable lower cargo blast-door shutters, and a dead-flat Drop-Lock v2 elevated "
            "rooftop cargo loading deck at Z=76.2 mm (>=64 mm base, plate seams & low bumper curbs)!"
        ),
        "balcony_z": 76.2,
    },
    "E07": {
        "slug": "e07_trench_command_dugout",
        "module": "kit_e07_trench_command_dugout.py",
        "title": "Foldable Trench Command Dugout",
        "genre": "Trench",
        "color": "#726D64",
        "concept": "E07_trench_command_dugout_concept.jpg",
        "topology": (
            "3-PANEL 90-DEG U-SHAPED FORTIFIED TRENCH COMMAND DUGOUT (~150x96x74 mm — strictly <=74 mm open-trench spec!) "
            "with OFFSET-JOG HIDDEN INTERIOR H_L (~26 mm down Left Wing) + INTERIOR CORNER H_R (ZERO exterior hinges!). "
            "Exterior walls feature heavy timber shoring beams, corrugated steel revetments, grounded sandbag parapet crowns "
            "along all 3 walls, 2 removable horizontal firing-slit blast shutters (Z0 >= 40 mm^2!), and an interior dead-flat "
            "Drop-Lock v2 timber duckboard command fire-deck at Z=52.0 mm (>=62 mm base) + interior ammo-crate wall reliefs!"
        ),
        "balcony_z": 52.0,
    },
    "E08": {
        "slug": "e08_artillery_gun_pit",
        "module": "kit_e08_artillery_gun_pit.py",
        "title": "Foldable Artillery Gun Pit",
        "genre": "Trench",
        "color": "#6E7276",
        "concept": "E08_artillery_gun_pit_concept.jpg",
        "topology": (
            "3-PANEL 120-DEG ANGLED ARTILLERY GUN PIT (~164x98x84 mm) with OFFSET-JOG HIDDEN INTERIOR H_L (~26 mm down Left Wing) "
            "+ INTERIOR CORNER H_R (BOTH 120-deg armored corners seamless, ZERO exterior hinges!). "
            "Exterior features steeply sloped ferrocrete glacis walls, massive tapered concrete blast ribs, bolted blast louvers, "
            "2 removable ground-level armored munitions-hatch shutters, and an interior Drop-Lock v2 raised circular armored "
            "artillery turntable pad at Z=52.0 mm (Ø >= 58 mm flat center, traverse-ring curb & interior shell-rack reliefs)!"
        ),
        "balcony_z": 52.0,
    },
    "E09": {
        "slug": "e09_siege_gatehouse_bastion",
        "module": "kit_e09_siege_gatehouse_bastion.py",
        "title": "Foldable Siege Gatehouse Bastion",
        "genre": "Brutalist",
        "color": "#707479",
        "concept": "E09_siege_gatehouse_bastion_concept.jpg",
        "topology": (
            "3-PANEL 90-DEG U-SHAPED BRUTALIST SIEGE GATEHOUSE (~158x98x112 mm) with OFFSET-JOG HIDDEN INTERIOR H_L "
            "(~26 mm down Left Wing) + INTERIOR CORNER H_R (BOTH exterior corners monolithic concrete, ZERO exterior hinges!). "
            "Center wall features a wide chamfered walkable armored vehicle/troop tunnel portal arch topped by overhanging "
            "corbeled machicolations & stout crenellated parapet merlons; flanking walls have armored vertical ribs + "
            "2 removable rectangular firing-embrasure blast shutters + Drop-Lock v2 elevated command deck at Z=76.2 mm (>=62 mm base)!"
        ),
        "balcony_z": 76.2,
    },
    "E10": {
        "slug": "e10_sewer_sluice_overpass",
        "module": "kit_e10_sewer_sluice_overpass.py",
        "title": "Foldable Sewer Sluice Overpass",
        "genre": "Urban",
        "color": "#75736C",
        "concept": "E10_sewer_sluice_overpass_concept.jpg",
        "topology": (
            "3-PANEL 90-DEG U-SHAPED URBAN SEWER SLUICE OVERPASS (~154x96x98 mm) with OFFSET-JOG HIDDEN INTERIOR H_L "
            "(~26 mm down Left Wing) + INTERIOR CORNER H_R (ZERO exterior hinges!). "
            "Center wall features a large recessed support-free arched stone-and-concrete storm sewer sluice culvert fitted with "
            "a removable barred iron floodgate shutter, flanked by weathered ashlar stone piers & twin vertical cast-iron drainage "
            "pipe outlets; flanking walls include removable inspection-hatch shutters + Drop-Lock v2 weathered cobblestone bridge "
            "roadway deck at Z=76.2 mm (>=64 mm base) with low battle-chipped stone parapet curbs!"
        ),
        "balcony_z": 76.2,
    },
    "E11": {
        "slug": "e11_comms_relay_outpost",
        "module": "kit_e11_comms_relay_outpost.py",
        "title": "Foldable Comms Relay Outpost",
        "genre": "SciFi",
        "color": "#646D76",
        "concept": "E11_comms_relay_outpost_concept.jpg",
        "topology": (
            "3-PANEL 90-DEG U-SHAPED BRUTALIST SCI-FI COMMS OUTPOST (~148x98x118 mm — matching exact Lookbook concept!) "
            "with OFFSET-JOG HIDDEN INTERIOR H_L (~26 mm down Left Wing) + INTERIOR CORNER H_R (ZERO exterior hinges!). "
            "Exterior features crisp angled brutalist armor plating, a sculpted recessed circular directional comms dish housing "
            "alcove on the upper left flank, recessed horizontal heat-sink louver vents, heavy bolted conduit channels, "
            "2 removable louvered ground-floor blast shutters, and a Drop-Lock v2 elevated sensor command deck at Z=76.2 mm (>=60 mm base)!"
        ),
        "balcony_z": 76.2,
    },
    "E12": {
        "slug": "e12_shrine_obelisk_cloister",
        "module": "kit_e12_shrine_obelisk_cloister.py",
        "title": "Foldable Shrine Obelisk Cloister",
        "genre": "Sanctuary",
        "color": "#7B776F",
        "concept": "E12_shrine_obelisk_cloister_concept.jpg",
        "topology": (
            "3-PANEL 120-DEG ANGLED MONOLITHIC SHRINE CLOISTER (~164x98x128 mm) with OFFSET-JOG HIDDEN INTERIOR H_L "
            "(~26 mm down Left Wing) + INTERIOR CORNER H_R (ZERO exterior hinges!). "
            "Center wall rises into a tall shattered geometric obelisk-crowned stone temple monolith with deep abstract carved "
            "geometric chevron/slot reliefs & tapered stone buttresses; flanking angled sanctuary walls have 2 removable "
            "alcove shutters + a dead-flat Drop-Lock v2 stepped ritual stone altar dais at Z=52.0 mm (>=58 mm base) with "
            "integrated carved front altar stairs!"
        ),
        "balcony_z": 52.0,
    },
}

BUILD_SCHEMA = {
    "type": "object",
    "properties": {
        "kit_id": {"type": "string"},
        "cycle": {"type": "string"},
        "qa_pass": {"type": "boolean"},
        "summary_json": {"type": "string"},
        "audit_sheet": {"type": "string"},
        "vs_concept": {"type": "string"},
        "changes_made": {"type": "string"},
    },
    "required": ["kit_id", "cycle", "qa_pass", "audit_sheet", "vs_concept", "changes_made"],
}

CRITIC_SCHEMA = {
    "type": "object",
    "properties": {
        "concept_fidelity": {"type": "number"},
        "architectural_craft": {"type": "number"},
        "hidden_hinge_cleanliness": {"type": "number"},
        "overall": {"type": "number"},
        "blockers": {"type": "integer"},
        "verdict": {"type": "string", "enum": ["SHIP", "FIX"]},
        "strengths": {"type": "string"},
        "priority_fixes": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "concept_fidelity", "architectural_craft", "hidden_hinge_cleanliness",
        "overall", "blockers", "verdict", "strengths", "priority_fixes",
    ],
}

CYCLE_GOALS = {
    1: "CYCLE 1 (Initial Concept-Matched Folding CAD): Read the concept image closely, build the complete custom hidden-hinge folding architecture + Drop-Lock v2 deck + snap-in shutters + Foundry Shield, hit 100% QA PASS (0.0/0.0/0.0 clash, >=1.48mm knuckles, >=54mm base, 1plate=True, ov52<=3.5%), and render c1.",
    2: "CYCLE 2 (Macro Silhouette, Proportions & Concept Fidelity): Address EVERY c1 Critic fix — refine overall wall heights, arch/silo/bridge/portal proportions, corner seam cleanliness, rooflines, and deck alignment to match the concept art closely.",
    3: "CYCLE 3 (Secondary Architectural Craft, Shutters & Interior Detail): Address EVERY c2 Critic fix — elevate secondary architectural reliefs (mullions, cornices, bolts, pipes, sandbags, themed shutters, deck surface grooves/curbs, interior tactical details).",
    4: "CYCLE 4 (BattleForge v5 ZBrush Damage & Edge Erosion): Address EVERY c3 Critic fix AND apply tailored BattleForge v5 damage (`run_battleforge_panel`: crisp edge chipping, concave shell craters, autocannon bursts, cracks — strictly protecting hinges, shutter bays, and flat decks!) while keeping 0.000 mm^3 clash.",
    5: "CYCLE 5 (Micro-Polish, Artifact Cleanup & Final Pre-Ship Refinement): Address EVERY c4 Critic fix — eliminate any mesh spikes, thin shards, overhang hotspots, shutter gaps, or folded-state nits for museum-grade final polish.",
}


async def run_one_piece(kid: str):
    spec = KIT_SPECS[kid]
    mod_path = LAB_DIR / spec["module"]
    concept_path = CONCEPTS_DIR / spec["concept"]
    out_dir = OUT_ROOT / spec["slug"]

    builder = agent(
        f"""You are the Lead Parametric 3D CAD Engineer for Expo FoldForge kit `{kid}: {spec['title']}`.
STRICT ISOLATION RULES:
- Edit/write ONLY `{mod_path}`! NEVER edit shared files (`expo_12_common.py`, `run_expo_12.py`, `terrain_forge.py`, `battle_sculpt.py`, or any other `kit_*.py`).
- Import primitives from `expo_12_common` (and `cosplaydad.cad.parts.battle_sculpt`, `terrain_forge`, `terrain_primitives`).
- Reference working hidden-hinge kits in `c:\\P\\CosplayDad3D\\labs\\active\\grimdark_foldforge_v2\\` (read-only!) for exact patterns (`kit_v2_02_cathedral_transept.py`, `kit_v2_03_reactor_bunker.py`, `kit_v2_04_urban_brick_corner.py`, `kit_v2_05_brutalist_flak_redoubt.py`).
- Required module contract: define `build_expo_kit(cycle_id: str = "c1") -> Dict[str, Any]` returning:
  `kit_id`, `slug`, `title`, `genre`, `color`, `expected_balcony_z_mm`, `hero_azim_deg`, `rear_azim_deg`, `front_azim_deg`,
  `showcase_m`, `open_shutters_m`, `folded_m`, `indiv_parts`, `pip_keys`, `floor_keys`, `shutter_keys`, `kinematics`
  (with `max_fold_clash_mm3`, `fold_sweep`, `folded_thickness_mm`, `ext_pass`, `max_ext_clash_mm3`, `shutter_clash_mm3`, `knuckle_wall_mm`, `hinge_cone_deg`).
- NON-NEGOTIABLE ENGINEERING GATES (verify with `python -u c:\\P\\CosplayDad3D\\labs\\active\\grimdark_expo_foldforge_12\\run_expo_12.py --kit {kid} --cycle cX --no-render` FIRST, then render WITHOUT `--no-render` at `--samples 24` [28 on c5+]):
  1. ZERO exposed exterior corner hinge cylinders — ALL hinges hidden inside via interior corners or offset-jog interior hinges!
  2. `max_fold_clash_mm3 == 0.0`, `max_ext_clash_mm3 == 0.0` (25-step continuous +Z balcony lift!), `shutter_clash_mm3 == 0.0`.
  3. `knuckle_wall_mm >= 1.48 mm` (PLA Tough+ `radial=0.50`, `axial=0.48`).
  4. Dead-flat `Z=0` Drop-Lock v2 deck (`>= 54.0 mm` inscribed base at Z={spec['balcony_z']} mm, `40 deg` underside finger-lift cove, upright `>= 22 mm` `COSPLAY / DAD 3D` Armorer's Shield via `ensure_shield_upright`, solid bottom ratio >= 0.62!).
  5. Every removable shutter: `ov52 <= 0.5%`, `Z0 >= 25 mm^2`, `islands == 1`, clearly visible IN `showcase_m` and laid neatly flat in `open_shutters_m`!
  6. Every bed part: `ov52 <= 3.5%`, watertight, fits ONE `256x256 mm` Bambu P2S plate (`1plate=True`), zero third-party trademarks!
- Keep code fast (`< 12s` build time, `target_tris <= 125_000` per BattleForged panel). Always finish by calling your `finish` tool with exact paths!""",
        role=f"Builder {kid}",
        type_name="self",
        workspace="inherit",
        model="inherit",
    )

    history = []
    last_critique = None
    best_cycle = "c1"
    best_score = 0.0
    final_status = "MAX_CYCLES"

    try:
        for cyc in range(1, 11):
            cid = f"c{cyc}"
            goal = CYCLE_GOALS.get(
                cyc,
                f"CYCLE {cyc} (Convergence Fix): Fix EVERY remaining defect and push Concept Fidelity, Craft, and Hidden-Hinge Cleanliness >= 8.2/10 with 0 blockers.",
            )
            samples = 28 if cyc >= 5 else 24

            if cyc == 1:
                prompt = (
                    f"Start {kid} ({spec['title']}) — {goal}\n"
                    f"1. Read `{concept_path}` (MediaResolution='medium') to study exact silhouette, proportions, arches, reliefs & details.\n"
                    f"2. Architecture spec: {spec['topology']}\n"
                    f"   Exact fields: `kit_id='{kid}'`, `slug='{spec['slug']}'`, `title='{spec['title']}'`, `genre='{spec['genre']}'`, `color='{spec['color']}'`, `expected_balcony_z_mm={spec['balcony_z']}`.\n"
                    f"3. Write `{mod_path}`, run `--kit {kid} --cycle {cid} --no-render` until PASS (fix any clash/overhang/base/plate issue!), then run `--kit {kid} --cycle {cid} --samples {samples}`.\n"
                    f"4. Return JSON via `finish` with exact `audit_sheet` and `vs_concept` paths."
                )
            else:
                fixes_str = "\n".join(f"  - {fx}" for fx in (last_critique.get("priority_fixes") or []))
                prompt = (
                    f"Advance {kid} to **{cid.upper()}** — {goal}\n"
                    f"Previous Cycle ({f'c{cyc-1}'}) Critic Scores: overall={last_critique['overall']}, "
                    f"concept_fidelity={last_critique['concept_fidelity']}, craft={last_critique['architectural_craft']}, "
                    f"hidden_hinge={last_critique['hidden_hinge_cleanliness']}, blockers={last_critique['blockers']}.\n"
                    f"Critic Priority Fixes to implement in `{mod_path}`:\n{fixes_str}\n"
                    f"Apply genuine geometric upgrades in `{mod_path}` (do NOT skip fixes!), verify PASS with "
                    f"`python -u {LAB_DIR / 'run_expo_12.py'} --kit {kid} --cycle {cid} --no-render`, then render with "
                    f"`--kit {kid} --cycle {cid} --samples {samples}`. Call `finish` with exact output paths and summary of changes."
                )

            bres = await builder(prompt, BUILD_SCHEMA)
            audit_p = bres["audit_sheet"]
            vs_p = bres["vs_concept"]

            # Impartial fresh Critic (`pro` on c1 and c5..c10, `flash` on intermediate c2..c4!)
            critic_model = "pro" if (cyc == 1 or cyc >= 5) else "flash"
            critic_prompt = (
                f"You are a strict, impartial Tabletop Terrain Critic reviewing **{kid}: {spec['title']} ({cid.upper()})**.\n"
                f"Inspect ONLY these two images via `read_file` (MediaResolution='medium'):\n"
                f"  1. Concept Fidelity & Fold Proof: `{vs_p}`\n"
                f"  2. 6-View Engineering & Sculpt Audit: `{audit_p}`\n"
                f"Evaluate strictly on:\n"
                f"  - `concept_fidelity` (1-10): How faithfully does the 3D CAD capture the silhouette, signature features, arches, buttresses, roof/deck, and vibe of the Original Concept Art on the left?\n"
                f"  - `architectural_craft` (1-10): Crispness of masonry/steel/reliefs, shutter integration (Panel 1 vs Panel 3), deck quality, and BattleForge battle damage (from c4 onward, craters/chips should read crisp, never blobby/spiky!).\n"
                f"  - `hidden_hinge_cleanliness` (1-10): Are exterior corners/front facades 100% free of ugly exposed hinge cylinders? Are interior hinges tidy and folded state (Panel 4) clean?\n"
                f"  - `blockers`: count of severe visual defects (floating parts, protruding hinge outside wall, huge gap, broken arch, ugly mesh spike, missing shutters).\n"
                f"  - `verdict`: 'SHIP' ONLY if `overall >= 8.0` AND `blockers == 0` AND cycle >= 5 (for c1-c4 ALWAYS return 'FIX' with 3-5 concrete actionable geometric upgrades!).\n"
                f"Call `finish` with your structured critique JSON."
            )
            cres = await agent(
                critic_prompt,
                schema=CRITIC_SCHEMA,
                role=f"Critic {kid} {cid} ({critic_model})",
                type_name="research",
                workspace="inherit",
                model=critic_model,
            )

            row = {
                "cycle": cid,
                "qa_pass": bres["qa_pass"],
                "critic_model": critic_model,
                "overall": cres["overall"],
                "concept_fidelity": cres["concept_fidelity"],
                "architectural_craft": cres["architectural_craft"],
                "hidden_hinge_cleanliness": cres["hidden_hinge_cleanliness"],
                "blockers": cres["blockers"],
                "verdict": cres["verdict"],
                "changes_made": bres["changes_made"],
                "priority_fixes": cres["priority_fixes"],
                "audit_sheet": audit_p,
                "vs_concept": vs_p,
            }
            history.append(row)
            last_critique = cres
            if bres["qa_pass"] and cres["overall"] >= best_score:
                best_score = cres["overall"]
                best_cycle = cid

            # Record critic review onto Drive beside the cycle summary
            cdir = out_dir / cid
            cdir.mkdir(parents=True, exist_ok=True)
            (cdir / f"{kid}_{cid}_critic_review.json").write_text(json.dumps(row, indent=2), encoding="utf-8")
            log(
                f"[{kid} {cid}] QA={'PASS' if bres['qa_pass'] else 'FAIL'} | {critic_model.upper()}="
                f"{cres['overall']:.1f} (fid={cres['concept_fidelity']:.1f}, craft={cres['architectural_craft']:.1f}, "
                f"hinge={cres['hidden_hinge_cleanliness']:.1f}) | blk={cres['blockers']} | {cres['verdict']}"
            )

            # Enforce HARD MINIMUM 5 CYCLES, auto-stop once >= 5 cycles + QA PASS + Pro SHIP + >=8.0 + 0 blockers!
            if cyc >= 5 and bres["qa_pass"] and cres["verdict"] == "SHIP" and cres["overall"] >= 8.0 and cres["blockers"] == 0:
                final_status = "CONVERGED_SHIP"
                break

        del builder
        result = {
            "kit_id": kid,
            "slug": spec["slug"],
            "title": spec["title"],
            "cycles_run": len(history),
            "best_cycle": best_cycle,
            "best_score": best_score,
            "final_status": final_status,
            "history": history,
        }
        (out_dir / f"{kid}_cycle_history.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result
    except BudgetExceeded:
        raise
    except Exception as exc:
        log(f"[{kid}] ERROR: {exc}")
        return {
            "kit_id": kid,
            "slug": spec["slug"],
            "cycles_run": len(history),
            "best_cycle": best_cycle,
            "best_score": best_score,
            "final_status": f"ERROR: {exc}",
            "history": history,
        }


kits = args.get("kits", ["E01", "E02", "E03", "E04"])
phase(f"Expo FoldForge Wave: {', '.join(kits)}")
results = await parallel(kits, run_one_piece)
log("=== WAVE COMPLETE ===")
for r in results:
    log(f"  {r['kit_id']}: {r['final_status']} | cycles={r['cycles_run']} | best={r['best_cycle']} ({r['best_score']}/10)")
print(json.dumps(results, indent=2))
