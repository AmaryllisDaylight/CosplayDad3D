# Viral MakerWorld Non-Cosplay Riff & Build Orchestrator (Wave 3: MW_225 - MW_236)
import json

SPECS = [
    {
        "code": "MW_225",
        "slug": "MW_225_PIP_DoubleShear_Detent_Infinity_Fidget_Cube",
        "script_name": "build_mw225_infinity_fidget_cube.py",
        "category": "Print-in-Place Pocket Fidget",
        "archetype": "Print-in-Place Articulated 8-Block Infinity Cube",
        "pain_points": "Standard infinity cubes use thin single-ear flat hinges that snap off along Z layer lines or fuse inside the knuckle gap.",
        "seed_direction": "Heavy-Duty Print-in-Place 8-Cube Tactile Infinity Fidget (~80 x 40 x 20 mm flat print pose -> folds into 40x40x40 mm cube, chamfered faceted ergonomic cubes with tactile grip recesses) using captive Double-Shear 45-deg Conical Pin-and-Socket Hinges (0.28 mm radial/axial clearance across all 8 kinematic links, ZERO unsupported horizontal pins!) plus subtle micro-detent cam bumps so folding through each 90/180-deg state gives satisfying tactile feedback! Single PIP 8-or-more-island STL + multi-color accent cap option.",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_226",
        "slug": "MW_226_PIP_RollerBearing_Revolving_Card_Game_Shoe",
        "script_name": "build_mw226_revolving_card_shoe.py",
        "category": "Board Game & Tabletop Utility",
        "archetype": "Revolving Draw & Discard Playing Card Holder Tray (UNO / MTG / Poker)",
        "pain_points": "Static card trays can't reach players across the table, while 2-piece pegs bind and tip over when pressing the deck.",
        "seed_direction": "Zero-Hardware Revolving Dual-Bay Playing Card Turntable Tray (~156 x 118 x 58 mm, fits A1 Mini 180x180mm!): (1) Print-in-Place Captive Conical Roller-Bearing Turntable Base (outer base ring + inner rotating hub + 8 or 10 captive 45-deg conical/barrel rollers at 0.26 mm clearance so it spins 360 deg silkily under load with ZERO metal bearings!), and (2) Snap/Twist-Lock Dual-Deck Slanted Draw & Discard Card Caddy (sized for 68x95 mm sleeved MTG/UNO/Poker cards with deep front thumb-scoop cutouts and canted anti-slide floors so slippery new cards never slide out!).",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_227",
        "slug": "MW_227_Bambu_5in1_PTFE_And_AMS_QuickRelease_Wrench",
        "script_name": "build_mw227_bambu_ptfe_multitool.py",
        "category": "Bambu Lab Printer Maintenance Tool",
        "archetype": "Bambu Lab PTFE Tube Collet Release Clip & Wrench Tool",
        "pain_points": "Single-purpose tiny PTFE clips get lost on the workbench and lack leverage for recessed AMS hub / toolhead collets.",
        "seed_direction": "Ergonomic 5-in-1 Bambu Lab PTFE & AMS Maintenance Wrench + Magnetic Printer-Side Holster (~118 x 36 x 14 mm): (1) Precision Multi-Wrench featuring an angled 4.2mm U-fork for extruder PTFE pneumatic collet depression, an extended narrow nose fork for recessed AMS Internal Hub/Buffer 4-into-1 PTFE release, a chamfered Nozzle Silicone Sock / Connector pry-puller hook, and a 4.0mm PTFE square-cut guide slot + blade slit; and (2) Snap-fit Magnetic Side Holster Dock (with Ø6x2mm magnet pockets) so the wrench parks securely on the printer frame and never gets lost!",
        "include_scad": False,
        "makers_supply": ["Ø6x2mm Round Neodymium Magnets (Maker's Supply CA007)"],
    },
    {
        "code": "MW_228",
        "slug": "MW_228_DualCore_Compliant_And_Magnetic_Haptic_Slider",
        "script_name": "build_mw228_dualcore_haptic_slider.py",
        "category": "EDC Pocket Haptic Slider Fidget",
        "archetype": "Magnetic Haptic EDC Pocket Slider Fidget",
        "pain_points": "Magnetic sliders are useless paperweights until you glue in 8 neodymium magnets, and exposed magnets scratch each other and pop out.",
        "seed_direction": "Dual-Engine EDC Haptic Pocket Slider (~66 x 36 x 15 mm sculpted topographical grip shells captured via precision internal dovetail glide rails with travel limit stops — cannot fall apart in your pocket!): Includes TWO interchangeable snap-in internal Haptic Engine Cartridges: (1) 100% 3D-Printed Zero-Magnet XY-Flex Compliant Wave-Ratchet Core (delivers 5 crisp mechanical clicks along the 24mm stroke right off the print bed with ZERO hardware!), AND (2) Concealed Ø6x2mm Magnet Matrix Insert Tray for silent magnetic snap action!",
        "include_scad": False,
        "makers_supply": ["Optional Ø6x2mm Round Neodymium Magnets (works 100% without magnets too!)"],
    },
    {
        "code": "MW_229",
        "slug": "MW_229_DetentStop_UnderDesk_Secret_Slide_Drawer",
        "script_name": "build_mw229_underdesk_slide_drawer.py",
        "category": "Desk & Workshop Organization + Parametric Customizer",
        "archetype": "Under-Desk Mountable Sliding Storage Drawer",
        "pain_points": "Simple rail drawers pull straight out onto the floor if yanked slightly too far, dumping pens and SD cards everywhere.",
        "seed_direction": "Anti-Drop Compliant-Stop Under-Desk Secret Slide Drawer (~148 x 125 x 38 mm, fits A1 Mini!): (1) Pair of Rigid Left/Right Dovetail Mounting Rails (with both countersunk #6/M3.5 screw holes AND wide flat top VHB double-sided tape pads + integrated end-of-travel catch pockets), (2) Ribbed Ergonomic Slide Drawer with built-in XY-plane compliant thumb-release safety latches (locks cleanly at full extension so it CANNOT fall out accidentally, yet depresses smoothly to lift out!) + drop-in divider slots, and (3) Snap-in Modular Divider! ALSO include a Parametric OpenSCAD `.scad` Customizer in `MakerWorld_Ready/` (configurable width, depth, height & compartment count) verified via `compile_openscad_to_manifold`!",
        "include_scad": True,
        "makers_supply": [],
    },
    {
        "code": "MW_230",
        "slug": "MW_230_Helical_Counterweight_SwingLid_Filament_Scrap_Bin",
        "script_name": "build_mw230_swinglid_scrap_bin.py",
        "category": "Print Room & Desk Setup",
        "archetype": "Mini Desktop Swing-Top Trash Can for Filament Purge & Prime Towers",
        "pain_points": "Thin snap pivot pins break when snapping the swing lid into the collar, and unbalanced lids stay stuck sideways.",
        "seed_direction": "Architectural Helical-Diamond Desktop Scrap & Purge Bin (~116 mm OD x 148 mm tall, fits A1 Mini!): (1) Dual-Twist Diamond-Faceted Waste Can Body, (2) Twist-Bayonet / Snap Top Shroud Collar with open drop-in self-capturing trunnion cradles, and (3) Self-Righting Counterweighted Dome Swing-Flap Lid (thickened low-CG pendulum keel underneath the pivot axis so gravity automatically returns the flap level every single time!). Zero supports.",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_231",
        "slug": "MW_231_ColletLock_Articulated_BallSocket_Work_Arm",
        "script_name": "build_mw231_colletlock_work_arm.py",
        "category": "Workshop / Photography / Soldering Rig",
        "archetype": "Modular Ball-and-Socket Articulated Gooseneck Desk Arm",
        "pain_points": "Pure snap-fit PLA ball-and-socket links creep and go limp within days, drooping under the weight of a flashlight or camera.",
        "seed_direction": "Zero-Droop Threaded-Collet Locking Ball-and-Socket Modular Arm System: Each articulated link features a Ø16mm precision sphere on one end and a 4-petal slotted tapered collet socket + external 45-deg Knurled Compression Nut on the other — position the arm freely, then give each knurled collar a 1/2 turn to lock the ball joint rock-solid! Export: (1) Wide Weighted/Screw-Mount Desk Base with vertical ball post, (2) Articulating Ball-Collet Link + Compression Locking Collar, and (3) Spring/Screw Universal Tool/Flashlight/PCB Clamp Head!",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_232",
        "slug": "MW_232_ZeroString_SnapStrut_Tensegrity_Floating_Stand",
        "script_name": "build_mw232_zerostring_tensegrity_stand.py",
        "category": "Physics Optical Illusion & Desk Display",
        "archetype": "Impossible Floating Tensegrity Sculpture Table",
        "pain_points": "Tying 4 equal-length nylon fishing lines to exact millimeter tension drives 90% of builders crazy, while PIP vertical strings snap instantly across Z layers.",
        "seed_direction": "Zero-String Print-Flat Snap-Tension Tensegrity Floating Coaster & Display Stand (~105 x 105 x 125 mm assembled): Upper & Lower Swept Cantilever C-Arches PLUS a set of 4 ultra-sleek 1.2x2.0 mm Print-Flat Horizontal XY-Strand Tension Tethers with precision dovetail/T-bar anchor heads (printing flat on Z=0 aligns continuous PLA extrusion strands along 100% of the tensile load path — >50 N tensile strength per tether!) that snap cleanly into tapered self-tensioning preload pockets so the upper table literally floats in mid-air right off the printer with ZERO fishing line tying!",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_233",
        "slug": "MW_233_AntiJam_FIFO_Dual_AA_AAA_Battery_Vault",
        "script_name": "build_mw233_fifo_battery_dispenser.py",
        "category": "Home Organization + Parametric Customizer",
        "archetype": "Gravity First-In-First-Out AA & AAA Battery Dispenser Rack",
        "pain_points": "Sharp internal ramp corners cause cylindrical AA/AAA batteries to wedge diagonally and jam the entire chute.",
        "seed_direction": "Anti-Jam Constant-Radius Serpentine FIFO Dual AA & AAA Battery Dispenser (~138 x 96 x 128 mm, fits A1 Mini!): Side-by-side dedicated AA (Ø15.2 x 51.5 mm channel) and AAA (Ø11.3 x 45.8 mm channel) serpentine gravity chutes with smooth constant-curvature turnarounds + central guide ribs so batteries cannot skew or jam, side level-inspection louver windows, front finger-scoop dispensing cradle, rear keyhole wall mounts, AND a clip-on Top 'Recharge / Recycle' Dead-Battery Caddy! ALSO include a Parametric OpenSCAD `.scad` Customizer in `MakerWorld_Ready/` (configurable battery type AA/AAA/18650/CR123A & capacity) verified via `compile_openscad_to_manifold`!",
        "include_scad": True,
        "makers_supply": [],
    },
    {
        "code": "MW_234",
        "slug": "MW_234_Folded_Exponential_Horn_Acoustic_Phone_Dock",
        "script_name": "build_mw234_acoustic_horn_phone_dock.py",
        "category": "Zero-Power Audio & Desk Gadget",
        "archetype": "Passive Acoustic Gramophone / Horn Smartphone Speaker Amplifier Stand",
        "pain_points": "Simple cone cutouts sound tinny and block the USB-C charging cable so you can't charge while listening.",
        "seed_direction": "Architectural Folded Exponential Acoustic Horn Smartphone Stand & Charging Dock (~136 x 98 x 112 mm, fits A1 Mini!): Engineered internal exponential cross-section acoustic waveguide (`A(s) = A_0 * exp(m*s)`) collecting bottom-edge phone speaker audio (both left & right bottom grilles!) and expanding smoothly into a sculpted front fluted stereo horn mouth for warm passive volume amplification, paired with a separate isolated central bottom USB-C charging cable tunnel so acoustic pressure never leaks out the cord slot! Zero supports (split or monolithic >=45-deg vaulted acoustic chamber).",
        "include_scad": False,
        "makers_supply": [],
    },
    {
        "code": "MW_235",
        "slug": "MW_235_Airtight_Filament_Drybox_Bulkhead_And_Skate_Kit",
        "script_name": "build_mw235_drybox_bulkhead_skate_kit.py",
        "category": "Filament Drybox & Workshop Ecosystem",
        "archetype": "4L Cereal Box Filament Drybox Spool Roller & PTFE Feedthrough Kit",
        "pain_points": "Loose rollers slide sideways inside curved cereal boxes and jam the spool, while glued PTFE fittings crack polycarbonate walls.",
        "seed_direction": "Zero-Glue Modular 4L Cereal-Box Filament Drybox Conversion Suite: (1) Adjustable-Width Self-Centering Spool Skate Base with Print-in-Place Captive Conical Roller Wheels (spins 1kg spools smoothly with zero 608 metal bearings, while also accepting optional 608 bearings!) + integrated center silica-gel desiccant trough, (2) Threaded Through-Wall 4mm PTFE Tube Bulkhead Fitting + Knurled Seal Nut + Tethered Airtight Twist-Cap Plug (seals filament tip when stored!), and (3) Clip-In 41.2mm Round Hygrometer Carrier Stand!",
        "include_scad": False,
        "makers_supply": ["4mm OD PTFE Tube & Optional 41mm Round Hygrometer"],
    },
    {
        "code": "MW_236",
        "slug": "MW_236_Coaxial_Compound_Planetary_Solar_Orrery_Toy",
        "script_name": "build_mw236_planetary_solar_orrery.py",
        "category": "Mechanical STEM Sculpture & Kinetic Desk Toy",
        "archetype": "Mechanical Geared Solar System Orrery Desk Model",
        "pain_points": "Complex 20-part orreries require brass shafts, grub screws, and glue, failing for 80% of casual printers.",
        "seed_direction": "Zero-Hardware Coaxial Geared 3-Body Celestial Orrery Kinetic Sculpture (~132 mm OD x 105 mm tall, fits A1 Mini!): Turning the Diamond-Knurled Outer Zodiac Drive Ring simultaneously drives two distinct coaxial nested gear trains at harmonic orbital speeds — (1) Fixed Sculpted Central Sun Spire & Ring Gear Plinth, (2) Fast Inner Planet Orbit Arm + Rotating Gear, and (3) Outer Earth Carrier Arm with an Epicyclic Moon Gear that orbits the Earth while the Earth orbits the Sun! 100% snap/stack coaxial sleeve assembly, zero metal hardware, zero supports!",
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
1. NEVER touch Google Drive (`G:\\My Drive\\!cosplaydad3d`), NEVER touch `scripts/mw1*`, NEVER touch `MW_201`..`MW_224`, and NEVER invoke Blender or Bambu Studio CLI.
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
6. Package all print plate STLs into `_local_blitz_staging/models/{slug}/06_Bambu_3MF_Profile/{slug}_Plate.3mf` via `qa.package_multiobject_3mf(...)` (make sure total packed XY footprint fits inside `plate_size_mm`!).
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
   - Do moving/mating features ACTUALLY interlock/engage in Panel 4's cross-section (e.g., conical hinge pins seated in sockets, roller bearings captive between races, collet threads meshing with compression nut, tensegrity struts anchored positively, exponential horn waveguide continuous & isolated from USB-C tunnel, coaxial orrery gears meshing at proper pitch radii, snap strain <= 2% in PLA)?
   - Are there any floating parts above `Z = 0`, razor-thin `< 1.0 mm` fragile membranes, `.3mf` plate overflows, or ugly blocky low-poly shapes?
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


phase("Wave 3: 12x Viral MakerWorld Riff -> CAD -> Cutaway QA Pipelines (MW_225-MW_236, 36 Agents)")
results = await parallel(SPECS, run_product_pipeline)

passed_count = sum(1 for r in results if r.get("all_passed"))
total_stls = sum(int(r.get("stl_count", 0)) for r in results)
log(f"Wave 3 Finished: {passed_count}/{len(SPECS)} pipelines passed, {total_stls} verified STLs generated!")
print(json.dumps(results, indent=2))
