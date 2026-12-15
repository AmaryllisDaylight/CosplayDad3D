# Viral MakerWorld Non-Cosplay Riff & Build Orchestrator (Wave 2: MW_213 - MW_224)
import json

SPECS = [
    {
        "code": "MW_213",
        "slug": "MW_213_PIP_Gyroscopic_6Ring_Detent_Astrolabe_Spinner",
        "script_name": "build_mw213_astrolabe_gyro_spinner.py",
        "category": "Print-in-Place Pocket Gyro & Desk Sculpture",
        "archetype": "Print-in-Place Concentric Gimbal Gyroscope Spinner Rings",
        "pain_points": "Standard gimbal spinners flop flat on a desk when you put them down and have plain un-sculpted rings that fuse at the conical pivot poles.",
        "seed_direction": "True Print-in-Place 5- or 6-Ring Concentric Engraved Celestial Astrolabe Gimbal Spinner (~92 mm OD x 16 mm thick, alternating orthogonal conical gimbal trunnion pivots at 45-deg self-supporting cone angle with 0.28 mm radial/axial clearance + engraved degree/constellation notches around outer meridian rings) PLUS subtle 90-deg micro-detent park dimples and a separate sculpted Cradle Plinth so it clicks into a standing 3D Armillary Sphere desk ornament OR spins freely in hand!",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_214",
        "slug": "MW_214_Bambu_Purge_Cyclone_Slide_And_QuickRelease_Bin",
        "script_name": "build_mw214_purge_slide_bin.py",
        "category": "Bambu Printer Upgrade & Maintenance",
        "archetype": "Bambu Lab X1C / P1S / P2S Rear Purge Chute Deflector & Removable Poop Bin",
        "pain_points": "One-piece wrap-around poop chutes require lifting the heavy printer to empty, and flat ramps cause hot filament purges to stick or bounce back up the chute.",
        "seed_direction": "Compact Two-Part Anti-Stick Ribbed Parabolic Deflector Chute + Quick-Release Dovetail/Magnet Removable Side Collection Drawer (~118 x 95 x 135 mm, fits A1 Mini plate too!): (1) Low-friction longitudinal micro-ribbed curved chute hood (minimizes hot PLA contact area so purges never stick!) withØ6x2mm magnet pockets & vertical dovetail rail, and (2) Lift-off Ergonomic Purge Drawer with louvered fill-level sight gauge and anti-bounce overhang lip!",
        "include_scad": False,
        "makers_supply": ["Ø6x2mm Round Neodymium Magnets (Maker's Supply CA007)"],
    },
    {
        "code": "MW_215",
        "slug": "MW_215_Self_Watering_Fluted_Planter_With_Float_Gauge",
        "script_name": "build_mw215_self_watering_float_planter.py",
        "category": "Home Decor & Self-Watering Planter",
        "archetype": "Self-Watering Modern Architectural Desk Planter",
        "pain_points": "Most self-watering planters hide the water level completely until stagnant water overflows, and cotton wicks rot unless easy to replace.",
        "seed_direction": "Architectural Helical-Fluted Self-Watering Planter (~128 mm OD x 122 mm tall) with 3 interlocking parts: (1) Watertight Outer Reservoir Pot with side fill spout & dedicated vertical guide chimney, (2) Quarter-Turn Twist-Lock Inner Soil Basket with integrated perforated Capillary Soil Legs (draws water up without needing string!) & root aeration slots, and (3) Sealed Hollow Thin-Wall Buoyant Float Stem + Leaf Topper that rises/falls inside the chimney gauge to show exact reservoir level! Zero supports.",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_216",
        "slug": "MW_216_Rekeyable_4Dial_Planetary_Cryptex_Vault",
        "script_name": "build_mw216_rekeyable_cryptex_vault.py",
        "category": "Mechanical Puzzle & Secret Gift Box",
        "archetype": "Mechanical Combination Cryptex Puzzle Container",
        "pain_points": "Fixed-ring printed cryptexes only have 1 hardcoded code forever, or have sloppy tolerances that let you pull them open by feeling the pins.",
        "seed_direction": "Re-Keyable 4-Dial 10-Digit Mechanical Combination Cryptex Vault (~64 mm OD x 125 mm total length, Ø28 x 82 mm hidden inner cash/USB chamber): (1) Outer Spire Frame Tube with 4 anti-shim false-gate keyway lugs, (2) Inner Sliding Vault Core with 4 radial locking spline pins & twist-lock end cap, (3) 4 Clutch Inner Collar Rings (10-spline index teeth!) + 4 Debossed 0-9 Knurled Outer Code Dials that slide onto the clutches in any of 10 orientations so the user can re-key their 4-digit PIN anytime without reprinting, and (4) Threaded Retaining Nut!",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_217",
        "slug": "MW_217_Ratcheting_Bag_Clamp_And_Buttress_Pour_Spout",
        "script_name": "build_mw217_ratchet_bag_spout.py",
        "category": "Kitchen / Filament Bag Utility + Parametric Customizer",
        "archetype": "Print-in-Place Hinged Bag Clip with Screw Cap Pour Spout",
        "pain_points": "Weak snap latches pop open on thick foil coffee or silica-gel bags, and fine cap threads jam with coffee grounds or granules.",
        "seed_direction": "Heavy-Duty Double-Shear Hinged Bag Clamp & Wide-Mouth Pour Spout (~115 mm clamp bar + Ø38 mm elliptical/round pour throat): (1) Clamshell Hinged Bag Sealer with triple-ridge labyrinth bag-bite teeth and a 4-Step Progressive Compliant Ratchet Pawl Latch (clicks tighter across thin plastic up to thick folded mylar/coffee bags!), and (2) Chunky Quarter-Turn / Double-Start Buttress Screw Cap with captive lanyard ring & anti-jam self-clearing thread grooves! ALSO include a Parametric OpenSCAD `.scad` Customizer in `MakerWorld_Ready/` (configurable clamp length 80-160mm & spout diameter) verified via `compile_openscad_to_manifold`!",
        "include_scad": True,
        "makers_supply": [],
    },
    {
        "code": "MW_218",
        "slug": "MW_218_AMS_Rotary_Swatch_Carousel_And_Optical_Card",
        "script_name": "build_mw218_filament_swatch_carousel.py",
        "category": "Bambu AMS Filament Management + Parametric Customizer",
        "archetype": "Filament Sample Swatch Card & Desk Organizer",
        "pain_points": "Keyring swatch loops require unthreading 40 cards just to remove one card in the middle, and basic cards don't test translucent lithophane thickness.",
        "seed_direction": "Snap-In Rotary Desktop Filament Swatch Carousel + Precision Optical/Slicer Benchmark Swatch Card: (1) Weighted Hex/Fluted Pedestal Stand + Rotating 16-Slot Compliant C-Clip Carousel Hub (swatch cards click straight in/out radially without unthreading any ring!), and (2) Precision 60x40x2.4 mm Engineering Swatch Card featuring a 5-step light-transmission window (0.2/0.4/0.6/0.8/1.2 mm), micro chamfer/fillet gauge, and AMS Slot 1-4 clip notch! ALSO include a Parametric OpenSCAD `.scad` Customizer in `MakerWorld_Ready/` (custom filament brand/material embossed label card generator) verified via `compile_openscad_to_manifold`!",
        "include_scad": True,
        "makers_supply": [],
    },
    {
        "code": "MW_219",
        "slug": "MW_219_Geared_Gravity_AutoGrip_Phone_Dock",
        "script_name": "build_mw219_gravity_phone_dock.py",
        "category": "Mechanical Tech Gadget & Desk Setup",
        "archetype": "Gravity Auto-Clamping Mechanical Phone Stand",
        "pain_points": "Fixed cradles don't center different phone widths, and many gravity stands block the bottom USB-C charging cable or tip backward.",
        "seed_direction": "Synchronized Rack-and-Pinion Gravity Auto-Grip Desk Phone Dock (~112 x 98 x 135 mm): Setting a phone onto the sliding central bottom cradle drives an internal synchronized dual-rack & spur-pinion mechanism that sweeps left and right padded jaw arms inward symmetrically to hug phones 66-92 mm wide! Features an unobstructed central USB-C charging cable pass-through, rear cable routing clip, and wide anti-tip weighted/ribbed A-frame base. Zero hardware required, support-free snap assembly!",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_220",
        "slug": "MW_220_Archimedes_Helix_Perpetual_Marble_Vortex_Tower",
        "script_name": "build_mw220_marble_vortex_tower.py",
        "category": "Kinetic Desk Toy / Maker's Supply Marble Run",
        "archetype": "Archimedes Screw Perpetual Marble Run Desk Toy",
        "pain_points": "Open helical tracks drop marbles off the side when spun fast, and users without steel balls can't test it right off the print bed.",
        "seed_direction": "Captive Archimedes Screw Elevator & Dual-Helix Return Coaster Tower (~105 mm OD x 145 mm tall, engineered for Ø10.0 mm spheres): (1) Outer Dual-Spiral Ribbon Coaster Frame with guard rails, bottom return collector ramp, and central elevator cylinder window, (2) Top Knurled Finger-Wheel Archimedes Helical Auger Screw that lifts balls smoothly up the central column and ejects them onto the twin spiral tracks, and (3) Set of precision-chamfered printable test balls (with tiny flat Z=0 contact facet + optional 2-half snap ball) while fully compatible with 9.5-10mm steel/glass marbles! Zero supports.",
        "include_scad": False,
        "makers_supply": ["9.5mm / 10mm Steel Balls (or included 3D-printed spheres)"],
    },
    {
        "code": "MW_221",
        "slug": "MW_221_TwistCam_HSW_Honeycomb_Wall_Precision_Tool_Kit",
        "script_name": "build_mw221_twistcam_hsw_toolkit.py",
        "category": "Workshop Organization / Honeycomb Storage Wall (HSW)",
        "archetype": "Honeycomb Storage Wall (HSW) Tool Holders & Inserts",
        "pain_points": "Standard friction HSW inserts require hammering into the wall and snap their thin prongs when pulled out to rearrange tools.",
        "seed_direction": "Zero-Hammer Quarter-Turn Twist-Cam HSW Locking System (sized for standard 20.0 mm flat-to-flat Honeycomb Storage Wall hex cells!): (1) HSW Hollow Cam-Expansion Anchor Plug (slides effortlessly into a 20.0mm hex cell, then turning the inner Quarter-Turn Cam Lock Bolt expands compliant hex petals outward by +0.7mm for a rock-solid, damage-free removable lock!), (2) Precision Digital Caliper & Ruler Holster Dock, and (3) Dual Flush-Cutter / Plier & Allen Key Rack that slides onto the locked cam anchors via standard 45-deg dovetail! Zero supports.",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_222",
        "slug": "MW_222_Kumiko_Asanoha_SlideDovetail_Shoji_Lamp_MH001",
        "script_name": "build_mw222_kumiko_shoji_lamp.py",
        "category": "Architectural Home Decor / Maker's Supply LED Kit 001",
        "archetype": "Japanese Kumiko / Shoji Geometric Lantern for Bambu LED Kit 001 (MH001)",
        "pain_points": "One-piece vertical lattice lamps suffer from stringing across vertical windows, while glued box lamps break when swapping panels.",
        "seed_direction": "Zero-Glue Slide-Dovetail Japanese Asanoha Kumiko Architectural Lantern (~116 x 116 x 156 mm) for Bambu LED Lamp Kit 001 (MH001 Ø60.0 mm puck + rear USB cord channel): (1) Sculpted Pagoda-Footed Plinth Base with MH001 puck lock & 4 corner mortise pillars with precision vertical slide-dovetail grooves (0.24 mm clearance), (2) Flat-Printed Multi-Layer Asanoha Geometric Kumiko Fretwork Wall Panel + 0.8mm inner diffuser backing (prints 100% flat on textured PEI for zero stringing & crisp 2-color AMS contrast; user prints 4x!), and (3) Interlocking Overhanging Eaves Crown Cap that locks all 4 panels captive!",
        "include_scad": False,
        "makers_supply": ["Bambu Lab LED Lamp Kit 001 (MH001)"],
    },
    {
        "code": "MW_223",
        "slug": "MW_223_Quad_Tuned_Compliant_Buckling_Switch_Clicker_Pad",
        "script_name": "build_mw223_compliant_clicker_pad.py",
        "category": "Zero-Hardware Acoustic Mechanical Fidget",
        "archetype": "Mechanical Keyboard Switch Clicker Fidget Pad",
        "pain_points": "Most keycap clicker fidgets don't work until you buy and ship mechanical MX switches from Amazon/AliExpress.",
        "seed_direction": "100% 3D-Printed Zero-Hardware 4-Mode Compliant Acoustic Switch Pad (~78 x 78 x 26 mm ergonomic desk/pocket macropad chassis + 4 sculpted dish keycaps + 4 distinct replaceable Print-Flat Compliant Buckling/Snap Flexure Switch Cartridges printed horizontally for maximum XY layer filament strength!): Cartridge A = Crisp Snap-Detent Clicker, Cartridge B = Heavy Tactile Bump, Cartridge C = Smooth S-Beam Linear Spring, plus a snap-fit Sculpted Keycap Frame so every key works right off the printer with ZERO metal springs or store-bought switches!",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_224",
        "slug": "MW_224_Planetary_Midpoint_YoYo_USBC_Cable_Turtle",
        "script_name": "build_mw224_cable_winder_turtle.py",
        "category": "EDC Tech Organizer + Parametric Customizer",
        "archetype": "Rotary USB-C Charging Cable Winder Reel",
        "pain_points": "Simple spool winders twist the cable permanently or have protruding crank handles that snag inside pockets.",
        "seed_direction": "Pocket Midpoint-Capture Rotary USB-C Cable Winder Pod (~76 mm OD x 26 mm thick, smooth pebble-chamfered exterior): (1) Outer Slotted Pebble Shell with 2 diametrically opposed chamfered cable exit ports & internal circular bearing raceway, and (2) Snap-In Rotary Bifurcated Core Spool with center U-hook (hook the middle of a 1m USB-C cord and wind BOTH halves simultaneously in half the turns with zero cable twist!) + flush finger-dimple spinner dial & compliant click-detent park stops! ALSO include a Parametric OpenSCAD `.scad` Customizer in `MakerWorld_Ready/` (configurable cable diameter 3.0-5.0mm & cable length capacity 1m/2m) verified via `compile_openscad_to_manifold`!",
        "include_scad": True,
        "makers_supply": [],
    },
]

RIFF_SCHEMA = {
    "type": "object",
    "properties": {
        "riffs_considered": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "hook": {"type": "string"},
                    "score_100": {"type": "integer"},
                },
                "required": ["name", "hook", "score_100"],
            },
        },
        "chosen_riff_title": {"type": "string"},
        "riff_improvement_summary": {"type": "string"},
        "parts_plan": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "part_id": {"type": "string"},
                    "filename": {"type": "string"},
                    "key_dimensions_mm": {"type": "string"},
                    "expected_islands": {"type": "integer"},
                    "ams_color_rgb": {"type": "array", "items": "integer"} if False else {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["part_id", "filename", "key_dimensions_mm", "expected_islands", "ams_color_rgb"],
            },
        },
        "clearance_checks_plan": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": [
        "riffs_considered",
        "chosen_riff_title",
        "riff_improvement_summary",
        "parts_plan",
        "clearance_checks_plan",
    ],
}

BUILD_SCHEMA = {
    "type": "object",
    "properties": {
        "code": {"type": "string"},
        "slug": {"type": "string"},
        "script_path": {"type": "string"},
        "all_passed": {"type": "boolean"},
        "stl_count": {"type": "integer"},
        "min_clearance_mm": {"type": "number"},
        "notes": {"type": "string"},
    },
    "required": ["code", "slug", "script_path", "all_passed", "stl_count", "min_clearance_mm", "notes"],
}

COMMON_SAFETY_RULES = """
STRICT WORKSPACE & SAFETY RULES (NON-NEGOTIABLE):
1. NEVER touch Google Drive (`G:\\My Drive\\!cosplaydad3d`), NEVER touch `scripts/mw1*`, NEVER touch `MW_201`..`MW_212`, and NEVER invoke Blender or Bambu Studio CLI.
2. Write ONLY inside:
   - Generator script: `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\<script_name>`
   - Staged model output folder: `c:\\P\\CosplayDad3D\\_local_blitz_staging\\models\\<slug>\\`
3. Use `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\blitz_cad_qa.py` (`import blitz_cad_qa as qa`) alongside `build123d as bd`, `manifold3d as mf`, `numpy as np`, and `scipy` / `shapely`.
4. Read `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\blitz_cad_qa.py` first so you use its exact function signatures:
   - `qa.init_model_folders(slug)`
   - `qa.bd_to_manifold(shape, tol=0.035, ang_tol=0.12, name=...)`
   - `qa.verts_tris_to_manifold(verts, tris, name=...)`
   - `qa.ground_manifold(m, center_xy=True)`
   - `qa.write_binary_stl(m, stl_path)`
   - `qa.compile_openscad_to_manifold(scad_path, out_stl_path, overrides=...)`
   - `qa.audit_part_stl(stl_path, expected_islands=..., min_tris=1500, min_unique_normals=160, ...)`
   - `qa.audit_pair_clearance(m_a, m_b, label_a, label_b, min_gap_mm=0.18, max_gap_mm=1.20)`
   - `qa.package_multiobject_3mf(stl_paths, out_3mf_path, title)`
   - `qa.render_quad_verification_sheet(parts_in_assembled_pose, out_png_path, title, subtitle, metrics_lines, cut_axis=..., cut_offset=...)`
"""


async def run_product_pipeline(spec: dict) -> dict:
    code = spec["code"]
    slug = spec["slug"]
    script_name = spec["script_name"]
    try:
        riff_prompt = f"""{code} Riff Architect — Design an upgraded viral MakerWorld hit for `{slug}`.

Category: {spec['category']}
Viral Archetype: {spec['archetype']}
Common User Pain Points on Existing Downloads: {spec['pain_points']}
Engineering Direction: {spec['seed_direction']}
Include OpenSCAD Parametric Customizer (`.scad`): {spec['include_scad']}
Maker's Supply BOM Integration: {spec['makers_supply']}

TASK:
1. Read `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\blitz_cad_qa.py` (lines 1-140) to understand the exact CAD & QA capabilities (`build123d`, `manifold3d`, `OpenSCAD --backend=manifold`).
2. Brainstorm 3 creative, genuinely functional "Riff & Upgrade" variations on `{spec['archetype']}` that can be engineered cleanly in pure procedural Python CAD (`build123d` + `manifold3d`, zero Tripo 3D!). Score each out of 100 on Viral Appeal, Mechanical Cleverness, and Zero-Support FDM Printability.
3. Pick the #1 winning design and specify exact millimeter dimensions (fitting A1 Mini 180x180x180mm where practical, and always <=250mm), tolerances (`0.24-0.32 mm` for PIP/sliding/threads), chamfer/fillet details, multi-color AMS part breakdown, expected connected island count per STL, and exact assembled-pose clearance pairs to verify.
4. Return the complete JSON blueprint via `finish`. Do NOT write files in Stage 1.
"""
        blueprint = await agent(
            prompt=riff_prompt,
            schema=RIFF_SCHEMA,
            role=f"{code} 1/3 Riff Architect",
        )
        log(f"[{code}] Selected Riff: {blueprint['chosen_riff_title']}")

        build_prompt = f"""{code} Procedural CAD Engineer — Implement & QA `{blueprint['chosen_riff_title']}` (`{slug}`).

{COMMON_SAFETY_RULES}

WINNING BLUEPRINT FROM STAGE 1:
```json
{json.dumps(blueprint, indent=2)}
```

PRODUCT SPEC:
- Code: `{code}` | Slug: `{slug}`
- Generator Script Path: `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\{script_name}`
- Staged Model Folder: `c:\\P\\CosplayDad3D\\_local_blitz_staging\\models\\{slug}\\`
- Include OpenSCAD Customizer (`.scad`): `{spec['include_scad']}`
- Maker's Supply BOM: `{spec['makers_supply']}`

ENGINEERING & DELIVERABLE REQUIREMENTS:
1. Read `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\blitz_cad_qa.py` completely so you use every helper properly.
2. Write `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\{script_name}` using `build123d` + `manifold3d` + `numpy` (and mathematical sweeps / helical extrusions / gear profiles / fillets / chamfers / knurling — NO lazy boxy cubes! Every major STL must have `>= 2,000` genuine curved/chamfered triangles and `unique_normals >= 180`, resting flat on `Z = 0` with `steep_overhang_pct < 6.0%`!).
3. Export ALL print-ready STLs to `_local_blitz_staging/models/{slug}/05_Final_STL_Under500k/`:
   - Every STL MUST pass `qa.audit_part_stl(...)` (`passed == True`). For single-piece Print-in-Place multi-island STLs, set `expected_islands=<exact_number_of_moving_bodies>`!
4. Keep the parts in their **assembled / meshing / engaged 3D pose** in memory as `mf.Manifold` solids and run `qa.audit_pair_clearance(m_a, m_b, ...)` on EVERY mating/sliding/meshing pair!
   - `intersection_volume_mm3` MUST equal `0.0` (`passed == True`), and `min_clearance_mm` MUST sit cleanly in `[0.18, 0.85]` mm! Fix any collision or gap error until `0` errors remain!
5. If `Include OpenSCAD Customizer` is `True`, ALSO write a well-documented MakerWorld Customizer `.scad` file (`/* [Dimensions] */` parameter tabs!) to `_local_blitz_staging/models/{slug}/MakerWorld_Ready/{code}_Parametric_Customizer.scad` AND verify it compiles cleanly via `qa.compile_openscad_to_manifold(...)` + `qa.audit_part_stl(...)`!
6. Package all print plate STLs into `_local_blitz_staging/models/{slug}/06_Bambu_3MF_Profile/{slug}_Plate.3mf` via `qa.package_multiobject_3mf(...)` (use `plate_size_mm=180.0` if parts fit A1 Mini!).
7. Render the 4-panel Studio + Internal Mechanism Cutaway verification sheet (`1600x1200`) to `_local_blitz_staging/models/{slug}/02_Paint_And_Finish_Concepts/{code}_QA_Quad_Sheet.png` (and copy to `MakerWorld_Ready/{code}_QA_Quad_Sheet.png`) using `qa.render_quad_verification_sheet(...)` on the **assembled multi-color parts** so Panel 4 slices cleanly through the internal mechanism/clearances!
8. Save `_local_blitz_staging/models/{slug}/QA_REPORT.json` with keys:
   `code`, `slug`, `category`, `riffs_considered`, `chosen_riff_title`, `riff_improvement_summary`, `makers_supply_bom`, `parts_audit`, `clearance_audit`, `all_passed` (True ONLY if every part & clearance check passed!), `generated_at`.
9. Write a high-converting MakerWorld Exclusive listing `_local_blitz_staging/models/{slug}/MODEL_LISTING.md` (and copy to `MakerWorld_Ready/MODEL_LISTING.md`).
10. Run `build_mw...py` via `run_command` and confirm exit code 0 and `all_passed: true` before calling `finish`.
"""
        build_res = await agent(
            prompt=build_prompt,
            schema=BUILD_SCHEMA,
            role=f"{code} 2/3 CAD Builder",
        )
        log(f"[{code}] CAD Build complete: passed={build_res['all_passed']}, stls={build_res['stl_count']}, min_clr={build_res['min_clearance_mm']}mm")

        review_prompt = f"""{code} Adversarial Mechanical & Cutaway QA Reviewer — Audit & Polish `{slug}`.

{COMMON_SAFETY_RULES}

TARGET TO AUDIT:
- Generator Script: `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\{script_name}`
- Model Folder: `c:\\P\\CosplayDad3D\\_local_blitz_staging\\models\\{slug}\\`
- QA Report: `c:\\P\\CosplayDad3D\\_local_blitz_staging\\models\\{slug}\\QA_REPORT.json`
- Cutaway Sheet (1 single compact PNG): `c:\\P\\CosplayDad3D\\_local_blitz_staging\\models\\{slug}\\02_Paint_And_Finish_Concepts\\{code}_QA_Quad_Sheet.png`
- Listing: `c:\\P\\CosplayDad3D\\_local_blitz_staging\\models\\{slug}\\MODEL_LISTING.md`

STRICT ADVERSARIAL CHECKLIST:
1. Read `QA_REPORT.json`, `{script_name}`, and inspect `{code}_QA_Quad_Sheet.png` (ONLY this single compact proof sheet PNG — check Panel 1 isometric aesthetics and Panel 4 internal cross-section cutaway!).
2. Check for "CAD hallucinations" or physical print failures:
   - Do moving/mating features ACTUALLY interlock/engage in Panel 4's cross-section (e.g., gimbal pivots seated in cones, rack teeth meshing with pinion gear, Archimedes screw flights closely clearing tube wall, cryptex pins clearing keyways, compliant springs flexing in XY plane rather than fragile Z-layer delamination, HSW cam petals expanding properly, Kumiko dovetails seated cleanly)?
   - Are there any floating parts above `Z = 0`, razor-thin `< 1.0 mm` fragile membranes, or ugly blocky low-poly shapes?
   - Are `.3mf` in `06_Bambu_3MF_Profile/` and `MODEL_LISTING.md` (and `.scad` if `{spec['include_scad']}`) present and verified?
3. IF YOU FIND ANY FLAW OR OPPORTUNITY FOR A SIGNIFICANT MECHANICAL/VISUAL UPGRADE:
   - Edit `{script_name}`, re-run it via `run_command`, re-verify `QA_REPORT.json` (`all_passed == True`), and re-inspect `{code}_QA_Quad_Sheet.png`!
4. Return the final certified result via `finish`.
"""
        final_res = await agent(
            prompt=review_prompt,
            schema=BUILD_SCHEMA,
            role=f"{code} 3/3 Mechanical QA",
        )
        log(f"[{code}] QA CERTIFIED: passed={final_res['all_passed']}, stls={final_res['stl_count']}, min_clr={final_res['min_clearance_mm']}mm — {final_res['notes']}")
        return {**final_res, "status": "ok"}
    except Exception as exc:
        log(f"[{code}] ERROR in pipeline: {exc}")
        return {
            "code": code,
            "slug": slug,
            "script_path": script_name,
            "all_passed": False,
            "stl_count": 0,
            "min_clearance_mm": 0.0,
            "notes": f"Pipeline exception: {exc}",
            "status": "error",
        }


phase("Wave 2: 12x Viral MakerWorld Riff -> CAD -> Cutaway QA Pipelines (MW_213-MW_224, 36 Agents)")
results = await parallel(SPECS, run_product_pipeline)

passed_count = sum(1 for r in results if r.get("all_passed"))
total_stls = sum(int(r.get("stl_count", 0)) for r in results)
log(f"Wave 2 Finished: {passed_count}/{len(SPECS)} pipelines passed, {total_stls} verified STLs generated!")
print(json.dumps(results, indent=2))
