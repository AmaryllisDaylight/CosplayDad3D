# Viral MakerWorld Non-Cosplay Riff & Build Orchestrator (Wave 1: MW_201 - MW_212)
import json

SPECS = [
    {
        "code": "MW_201",
        "slug": "MW_201_Captive_Dual_Helix_Star_Passthrough",
        "script_name": "build_mw201_star_passthrough.py",
        "category": "Optical Illusion / Kinetic Passthrough",
        "archetype": "Impossible Helical Pyramid / Star Passthrough Fidget",
        "pain_points": "Standard passthroughs slide straight off onto the floor, have sharp unchamfered bottom edges that elephant-foot fuse on layer 1, and lack a display mode.",
        "seed_direction": "12-point fluted star-gear helical outer sculpture + matching helical inner core (~540 deg twist, ~85-105 mm tall, constant 0.30 mm normal clearance, generous 1.2 mm top/bottom entry chamfers) PLUS a snap/twist-lock removable captive bottom stop ring / display pedestal so it can either pass 100% through OR lock into a captive desktop kinetic spinner! Must fit A1 Mini (<=175mm).",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_202",
        "slug": "MW_202_Triple_Concentric_Counter_Vortex_Spire",
        "script_name": "build_mw202_triple_vortex_spire.py",
        "category": "Multi-Stage Kinetic Desk Toy",
        "archetype": "Nested Helical Vortex Cone Passthrough",
        "pain_points": "2-piece vortex cones only have one motion plane and bind when tilted.",
        "seed_direction": "3-stage concentric nested tapered helical vortex spire (Inner Spire Core + Middle Helical Cage + Outer Fluted Crown, ~95-115 mm tall, 0.32 mm radial clearance between stages, deep rounded helical ribs with 45-deg self-supporting lead-ins) engineered for 3-color AMS printing where lifting the inner spire creates a dramatic multi-stage telescoping optical illusion. Export both separate color-plate STLs and a nested assembly check.",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_203",
        "slug": "MW_203_PIP_Herringbone_Planetary_Ratchet_Ring",
        "script_name": "build_mw203_planetary_ratchet_fidget.py",
        "category": "Print-in-Place Mechanical Fidget",
        "archetype": "Print-in-Place Planetary Gear Spinner",
        "pain_points": "Straight-cut spur gear spinners wobble axially or fall apart, and silent spinners lack tactile acoustic click feedback.",
        "seed_direction": "True Print-in-Place Double-Helical (Herringbone / V-chevron) Planetary Gear Ring (Sun gear with ergonomic thumb dimple + 4 or 5 Planet gears + knurled Outer Ring gear, ~72 mm OD x 15 mm thick, exact gear mesh math: R_ring = R_sun + 2*R_planet, Tooth_ring = Tooth_sun + 2*Tooth_planet, 0.26 mm tooth backlash clearance so all islands print in place simultaneously with ZERO collision and cannot fall apart axially!) PLUS an optional snap-on Compliant S-Flexure Acoustic Clicker Dock/Clip that engages outer ratchet detents!",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_204",
        "slug": "MW_204_Haptic_6Gate_Compliant_Shifter_Cube",
        "script_name": "build_mw204_haptic_shifter_fidget.py",
        "category": "Tactile Compliant Mechanism Fidget",
        "archetype": "Gear Shift H-Pattern Pocket Fidget Toy",
        "pain_points": "Most printed gear shifters feel sloppy/floppy after 20 shifts or require rubber bands/metal springs.",
        "seed_direction": "Compact Modular 6-Speed + Reverse H-Gate Mechanical Shifter Fidget (~58 x 52 x 46 mm) using a precision ball-and-socket pivot shaft, sculpted knurled shift knob (thread/snap-on for easy 2-color AMS swap), chamfered top H-gate plate with debossed gear numbers, and an internal monolithic compliant leaf-spring detent carriage that snaps crisply into each gear slot! Export clean support-free snap-together parts + verified assembled clearance check.",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_205",
        "slug": "MW_205_AMS_Bayonet_Lock_Hygrometer_Desiccant_Pod",
        "script_name": "build_mw205_ams_bayonet_desiccant_pod.py",
        "category": "Bambu Lab AMS Upgrade",
        "archetype": "Bambu AMS Front-Bay Curved Desiccant Drybox Pod with Hygrometer",
        "pain_points": "#1 MakerWorld complaint: friction-fit AMS desiccant lids pop open during insertion/removal and dump hundreds of 2mm silica beads inside the AMS feeder bay.",
        "seed_direction": "Bambu AMS Front-Bay Ergonomic Desiccant Pod (~48 mm wide x 68 mm deep x 108 mm tall tapered curved front face) featuring: (1) Spill-Proof Quarter-Turn 3-Lug Bayonet Locking Top Cap with tactile detent bump, (2) Recessed front snap-bezel sized for standard 41.2 mm round mini hygrometer (with rear finger push-out port), (3) 1.15 mm 45-deg self-supporting chamfered louvers (blocks 2mm silica beads while maximizing airflow), and (4) a matching Spill-Free Twist-On Pour Funnel!",
        "include_scad": False,
        "makers_supply": ["Standard 41mm Round Mini Hygrometer (Maker's Supply / Bambu compatible)"],
    },
    {
        "code": "MW_206",
        "slug": "MW_206_BaffleCore_Universal_Spool_Desiccant_Canister",
        "script_name": "build_mw206_spool_baffle_canister.py",
        "category": "Filament Storage & AMS Utility",
        "archetype": "Universal Center-Hole Spool Desiccant Container",
        "pain_points": "Solid-center spool canisters trap stagnant moisture in the middle of the silica beads and fine threads cross-thread easily in PETG/ABS.",
        "seed_direction": "Universal Ø50 mm OD (fits Bambu 55mm & universal 52-55mm spools, ~58 mm body length, Ø64 mm knurled flange) Spool-Core Desiccant & Anti-Hop Weight Canister featuring: (1) Perforated internal central Chimney Core so warm filament-dryer air flows from both outside AND center (2x faster drying!), (2) Chunky 45-deg self-supporting Double-Start Trapezoidal Twist Thread (0.28 mm radial thread clearance, zero cross-threading) on the Locking Cap, and (3) Optional clip-in Weight Core ring.",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_207",
        "slug": "MW_207_Moire_Eclipse_Kinetic_Dimmer_Lamp_MH001",
        "script_name": "build_mw207_moire_kinetic_lamp.py",
        "category": "Lighting / Maker's Supply LED Kit 001",
        "archetype": "Vortex / Wavy Spiral Desk Lamp for Bambu LED Lamp Kit 001 (MH001)",
        "pain_points": "Static single-wall vortex lamps can't adjust brightness or change visual mood without smart plugs, and cords pinch under flat bases.",
        "seed_direction": "Moiré Eclipse Dual-Shade Kinetic Dimmer Desk Lamp (~138 mm OD x 175 mm tall, fits A1 Mini too!) engineered specifically around Bambu LED Lamp Kit 001 (MH001 puck: Ø60.0 mm recess x 8.5 mm deep + rear 6 mm USB cable relief channel + twist retainer): (1) Weighted/ribbed Base with MH001 puck bay + smooth circular rotation track, (2) Fixed Inner Counter-Helical Louver Core (28 or 32 helical fins), and (3) Rotating Outer Helical Wave Shade — rotating the outer shade smoothly shifts mesmerizing optical moiré wave bands and mechanically dims/opens light output! 100% support-free (<=45 deg overhangs).",
        "include_scad": False,
        "makers_supply": ["Bambu Lab LED Lamp Kit 001 (MH001)"],
    },
    {
        "code": "MW_208",
        "slug": "MW_208_Fibonacci_Phyllotaxis_Caustic_Lotus_Lamp_MH001",
        "script_name": "build_mw208_fibonacci_caustic_lamp.py",
        "category": "Home Decor / Maker's Supply LED Kit 001",
        "archetype": "Sculptural Geometric Shadow / Lotus Desk Lamp (MH001)",
        "pain_points": "Many sculptural lamps require messy internal tree supports that scar translucent PLA.",
        "seed_direction": "Golden-Angle (137.508 deg) Fibonacci Phyllotaxis Caustic Shadow Lamp (~152 mm OD x 155 mm tall) with a dedicated Bambu LED Lamp Kit 001 (MH001 Ø60.0 mm puck + USB cord channel) locking pedestal base + twist-mount Fibonacci Petal Dome composed of 48-60 mathematically interleaved paraboloid diamond-ribbed petals angled strictly >=45 deg from horizontal so the entire sculptural dome prints with ZERO supports and projects crisp geometric caustic shadows across the desk!",
        "include_scad": False,
        "makers_supply": ["Bambu Lab LED Lamp Kit 001 (MH001)"],
    },
    {
        "code": "MW_209",
        "slug": "MW_209_Mechanical_6Blade_Twist_Iris_Vault_Box",
        "script_name": "build_mw209_mechanical_iris_vault.py",
        "category": "Mechanical Gadget / Desk Organizer",
        "archetype": "Mechanical Iris Aperture Box",
        "pain_points": "Classic iris boxes use fragile 1.5mm pins that snap off during assembly or require M2 screws.",
        "seed_direction": "Screw-Free Heavy-Duty 6-Blade Mechanical Twist-Iris Desk Vault (~108 mm OD x 72 mm tall): (1) Fluted Storage Cup Base with internal pivot sockets & compliant snap-retainer lip, (2) Diamond-Knurled Rotating Drive Collar with 6 curved cam guide slots (0.28 mm clearance), and (3) Set of 6 identical heavy-duty 3.2mm-thick chamfered Iris Aperture Blades with robust Ø4.5mm filleted pivot bosses & cam pins that sweep smoothly from wide-open Ø60mm storage access to a closed geometric hex-aperture lid! Export print-ready plate STLs + verify 0.000 mm^3 collision in assembled state.",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_210",
        "slug": "MW_210_PIP_Cantilever_Snap_EDC_Media_And_Nozzle_Vault",
        "script_name": "build_mw210_edc_media_vault.py",
        "category": "Functional EDC Organizer + Parametric Customizer",
        "archetype": "Print-in-Place Hinged SD / MicroSD / USB / Nozzle Organizer Case",
        "pain_points": "Passive slot cases dump every MicroSD card onto the floor if bumped while open, and thin PIP hinges snap.",
        "seed_direction": "Rugged Print-in-Place Double-Shear Captive-Hinge EDC Media & Maker Vault (~118 x 78 x 20 mm when open flat on bed, 2 hinged clamshell halves printed in ONE piece at Z=0 with captive conical hinge pins at 0.28 mm radial clearance + front compliant snap latch!): Dedicated precision slots for 6x MicroSD, 3x full SD, 3x USB-C drives, plus an optional swap-in Bambu Nozzle/Cutter/Sock insert tray, featuring small compliant cantilever spring tabs beside card slots for positive retention! ALSO write a clean MakerWorld Parametric Customizer `.scad` version in `MakerWorld_Ready/` and verify it compiles via `compile_openscad_to_manifold`!",
        "include_scad": True,
        "makers_supply": [],
    },
    {
        "code": "MW_211",
        "slug": "MW_211_Gridfinity_Linked_PopUp_Precision_Bit_Dock",
        "script_name": "build_mw211_gridfinity_bit_dock.py",
        "category": "Gridfinity / Workshop Tooling + Parametric Customizer",
        "archetype": "Gridfinity Hex Bit & Screwdriver Organizer",
        "pain_points": "Flat vertical bit blocks pack bits so tightly your fingers cannot pinch a single 4mm precision bit out without pliers.",
        "seed_direction": "True 2x3 Gridfinity-Spec (83.5 x 125.5 mm outer footprint, standard 42.0 mm Gridfinity base grid profiles with 45-deg chamfers + Ø6.2 x 2.2 mm press/glue magnet pockets on bottom!) Stepped Pop-Up / Tilt-Access 4mm Precision Bit & Driver Theatre Dock: holds 24-30 standard 4mm hex precision bits in 3 tiered self-clearing pivot/angled cradles + top horizontal precision driver rest + side magnetic screw tray! ALSO include a Parametric `.scad` customizer in `MakerWorld_Ready/` (configurable grid X/Y units & bit hole diameter 4mm vs 6.35mm 1/4-inch) verified with `compile_openscad_to_manifold`!",
        "include_scad": True,
        "makers_supply": ["Ø6x2mm Round Neodymium Magnets (Maker's Supply CA007 / standard Gridfinity)"],
    },
    {
        "code": "MW_212",
        "slug": "MW_212_Topological_Truss_Clamp_Headphone_And_Cable_Dock",
        "script_name": "build_mw212_truss_headphone_clamp.py",
        "category": "Desk Setup / Everyday Carry Hardware",
        "archetype": "Under-Desk Screw-Clamp Headphone Stand",
        "pain_points": "Narrow flat hooks crease expensive leather headphone pads, C-clamps flex/crack at the inner corner, and screw tips gouge wood desks.",
        "seed_direction": "Heavy-Duty Topological Warren-Truss Desk-Clamp Headphone & Cable Dock: (1) Monolithic C-Clamp Frame printed flat on its side (maximum XY perimeter tensile strength around the C-bend, ZERO supports!) with triangulated truss cutouts, wide R72 mm contoured headband saddle (42 mm wide arched pad so headphones never crease), and integrated front 3-slot USB-C snap cable comb; (2) Chunky Knurled 45-deg Buttress-Thread Clamp Bolt (16 mm OD thread, 0.30 mm radial clearance into frame nut bore); and (3) Snap-on Swivel Non-Marring Desk Pressure Pad (fits 12-46 mm desks)!",
        "include_scad": False,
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
                    "ams_color_rgb": {"type": "array", "items": {"type": "integer"}},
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
1. NEVER touch Google Drive (`G:\\My Drive\\!cosplaydad3d`), NEVER touch `scripts/mw1*`, and NEVER invoke Blender or Bambu Studio CLI (another 76-agent cosplay run owns those right now!).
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
        # ------------------------------------------------------------------
        # STAGE 1: Riff & Mechanical Upgrade Architect
        # ------------------------------------------------------------------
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
3. Pick the #1 winning design and specify exact millimeter dimensions, tolerances (`0.24-0.32 mm` for PIP/sliding/threads), chamfer/fillet details, multi-color AMS part breakdown, expected connected island count per STL, and exact assembled-pose clearance pairs to verify.
4. Return the complete JSON blueprint via `finish`. Do NOT write files in Stage 1.
"""
        blueprint = await agent(
            prompt=riff_prompt,
            schema=RIFF_SCHEMA,
            role=f"{code} 1/3 Riff Architect",
        )
        log(f"[{code}] Selected Riff: {blueprint['chosen_riff_title']}")

        # ------------------------------------------------------------------
        # STAGE 2: Zero-Tripo Procedural CAD Builder
        # ------------------------------------------------------------------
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
   - TIP on `manifold3d`: `mf.CrossSection([poly_pts]).extrude(height, n_divisions=..., twist_degrees=..., scale_top=...)` creates exact watertight C++ helical twisted gears/stars/louvers in milliseconds! And `mf.Manifold.revolve(cross_section_pts, circular_segments=96)` creates exact smooth turned profiles! Combine those with `build123d` fillets/chamfers (`qa.bd_to_manifold(...)`) and boolean `+` / `-`!
   - TIP on `build123d` `fillet`/`chamfer`: OpenCascade can throw if fillet radius exceeds adjacent edge length; either use exact analytic revolved/extruded chamfered profiles in `manifold3d` or safe chamfer lengths (`0.6-1.2 mm`) on selected edges.
3. Export ALL print-ready STLs to `_local_blitz_staging/models/{slug}/05_Final_STL_Under500k/`:
   - Every STL MUST pass `qa.audit_part_stl(...)` (`passed == True`). Note: for single-piece Print-in-Place multi-island STLs (like a planetary gear ring or PIP hinged box), set `expected_islands=<exact_number_of_moving_bodies>`!
4. Keep the parts in their **assembled / meshing / engaged 3D pose** in memory as `mf.Manifold` solids and run `qa.audit_pair_clearance(m_a, m_b, ...)` on EVERY mating/sliding/meshing pair!
   - `intersection_volume_mm3` MUST equal `0.0` (`passed == True`), and `min_clearance_mm` MUST sit cleanly in `[0.18, 0.85]` mm! If there is ANY collision or gap error, fix the CAD math and re-run until `0` errors remain!
5. If `Include OpenSCAD Customizer` is `True`, ALSO write a well-documented MakerWorld Customizer `.scad` file (`/* [Dimensions] */` parameter tabs!) to `_local_blitz_staging/models/{slug}/MakerWorld_Ready/{code}_Parametric_Customizer.scad` AND verify it compiles cleanly via `qa.compile_openscad_to_manifold(...)` + `qa.audit_part_stl(...)`!
6. Package all print plate STLs into `_local_blitz_staging/models/{slug}/06_Bambu_3MF_Profile/{slug}_Plate.3mf` via `qa.package_multiobject_3mf(...)`.
7. Render the 4-panel Studio + Internal Mechanism Cutaway verification sheet (`1600x1200`) to `_local_blitz_staging/models/{slug}/02_Paint_And_Finish_Concepts/{code}_QA_Quad_Sheet.png` (and copy it to `MakerWorld_Ready/{code}_QA_Quad_Sheet.png`) using `qa.render_quad_verification_sheet(...)` on the **assembled multi-color parts** so Panel 4 clearly slices through the internal mechanism/clearances!
8. Save `_local_blitz_staging/models/{slug}/QA_REPORT.json` with keys:
   `code`, `slug`, `category`, `riffs_considered`, `chosen_riff_title`, `riff_improvement_summary`, `makers_supply_bom`, `parts_audit` (list of `audit_part_stl` dicts), `clearance_audit` (list of `audit_pair_clearance` dicts), `all_passed` (bool: True ONLY if every part & clearance check passed!), `generated_at`.
9. Write a high-converting MakerWorld Exclusive listing `_local_blitz_staging/models/{slug}/MODEL_LISTING.md` (and copy to `MakerWorld_Ready/MODEL_LISTING.md`) containing:
   - Viral Title, Tagline & "Why This Riff Is Better" Engineering Callouts
   - Bambu Handy / Slicer Print Profile Settings (layer height, wall loops, infill, zero-support notes, recommended PLA/PETG/Silk AMS color scheme)
   - Assembly / Break-In / Maker's Supply BOM Instructions
   - Verified QA Telemetry Table (exact dimensions, grams, clearances)
10. Run `build_mw...py` via `run_command` and confirm exit code 0 and `all_passed: true` before calling `finish`.
"""
        build_res = await agent(
            prompt=build_prompt,
            schema=BUILD_SCHEMA,
            role=f"{code} 2/3 CAD Builder",
        )
        log(f"[{code}] CAD Build complete: passed={build_res['all_passed']}, stls={build_res['stl_count']}, min_clr={build_res['min_clearance_mm']}mm")

        # ------------------------------------------------------------------
        # STAGE 3: Adversarial Mechanical & Cutaway QA Reviewer
        # ------------------------------------------------------------------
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
   - Do moving/mating features ACTUALLY interlock/engage in Panel 4's cross-section (e.g., bayonet lugs engaging slots, herringbone teeth meshing, iris pins sitting inside cam tracks, MH001 Ø60mm puck bay + cord channel unobstructed, hinge pin captured inside knuckles, threads properly overlapping radially while keeping `0.000 mm^3` intersection)?
   - Are there any floating parts above `Z = 0`, razor-thin `< 1.0 mm` fragile walls, or ugly blocky low-poly shapes?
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


phase("Wave 1: 12x Viral MakerWorld Riff -> CAD -> Cutaway QA Pipelines (36 Agents)")
results = await parallel(SPECS, run_product_pipeline)

passed_count = sum(1 for r in results if r.get("all_passed"))
total_stls = sum(int(r.get("stl_count", 0)) for r in results)
log(f"Wave 1 Finished: {passed_count}/{len(SPECS)} pipelines passed, {total_stls} verified STLs generated!")
print(json.dumps(results, indent=2))
