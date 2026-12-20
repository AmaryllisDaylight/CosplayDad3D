# Viral MakerWorld Overnight Collection — Wave A (MW_230 - MW_239: 10 Models, 30 Agents)
import json

SPECS = [
    {
        "code": "MW_230",
        "slug": "MW_230_PIP_DoubleShear_Detent_Infinity_Fidget_Cube",
        "script_name": "build_mw230_infinity_fidget_cube.py",
        "category": "Print-in-Place Pocket Fidget",
        "archetype": "Print-in-Place Articulated 8-Block Infinity Cube",
        "pain_points": "Standard infinity cubes use thin single-ear flat hinges that snap along Z layer lines or fuse inside the knuckle gap.",
        "seed_direction": (
            "Heavy-Duty Print-in-Place 8-Cube Tactile Infinity Fidget (~82 x 42 x 20 mm flat print pose -> folds into 40x40x40 mm cube, "
            "chamfered faceted ergonomic blocks with tactile recessed diamond grip panels) using captive Double-Shear 45-deg Conical "
            "Pin-and-Socket Hinges (0.28 mm radial/axial clearance across all 8 articulated kinematic links, ZERO unsupported horizontal pins!) "
            "plus subtle micro-detent cam bumps so folding through each 90/180-deg state gives crisp tactile feedback! "
            "Export 1 single PIP multi-island STL (`MW_230_01_Infinity_Cube_PIP_mm.stl`, expected_islands=8 moving blocks + optional separate clip-in accent caps)."
        ),
        "include_scad": False,
        "allow_pip": True,
        "makers_supply": [],
    },
    {
        "code": "MW_231",
        "slug": "MW_231_PIP_RollerBearing_Revolving_Card_Game_Shoe",
        "script_name": "build_mw231_revolving_card_shoe.py",
        "category": "Board Game & Tabletop Utility",
        "archetype": "Revolving Draw & Discard Playing Card Holder Tray (UNO / MTG / Poker)",
        "pain_points": "Static card trays can't reach players across the table, while 2-piece pegs bind and tip over when pressing the deck.",
        "seed_direction": (
            "Zero-Hardware Revolving Dual-Bay Playing Card Turntable Tray (fits cleanly on 1 standard 256x256mm plate and A1 Mini!): "
            "(1) Print-in-Place Captive Conical Roller-Bearing Turntable Base (`MW_231_01_Turntable_Bearing_PIP_mm.stl`, ~112 mm OD x 14 mm tall: "
            "outer base ring + inner rotating hub + 10 captive 45-deg hourglass/double-cone rollers at 0.28 mm clearance so it spins 360 deg silkily "
            "under load with ZERO metal bearings!), and (2) Twist-Lock / Snap-Keyed Dual-Deck Slanted Draw & Discard Card Caddy (~152 x 106 x 52 mm, "
            "sized for 68x95 mm sleeved MTG/UNO/Poker cards with deep front thumb-scoop cutouts and canted 10-deg anti-slide floors so slippery new cards stay seated!)."
        ),
        "include_scad": False,
        "allow_pip": True,
        "makers_supply": [],
    },
    {
        "code": "MW_232",
        "slug": "MW_232_Bambu_5in1_PTFE_And_AMS_QuickRelease_Wrench",
        "script_name": "build_mw232_bambu_ptfe_multitool.py",
        "category": "Bambu Lab Printer Maintenance Tool",
        "archetype": "Bambu Lab PTFE Tube Collet Release Clip & Wrench Tool",
        "pain_points": "Tiny single-purpose PTFE clips get lost on the workbench and lack leverage for recessed AMS hub / toolhead collets.",
        "seed_direction": (
            "Ergonomic 5-in-1 Bambu Lab PTFE & AMS Maintenance Wrench + Snap-Fit Magnetic Side Holster Dock (~122 x 38 x 14 mm wrench + ~74 x 46 x 24 mm holster, "
            "prints flat on Z=0 with zero supports!): (1) Precision Multi-Wrench featuring an angled 4.25 mm U-fork for extruder PTFE pneumatic collet depression, "
            "an extended narrow nose fork for recessed AMS Internal Hub / Buffer 4-into-1 PTFE release, a chamfered Nozzle Silicone Sock & Connector pry-puller hook, "
            "a 4.15 mm PTFE square-cut guide channel + safety razor guide slit, and ergonomic chamfered finger swells; "
            "(2) Snap-Fit Magnetic Printer-Side Holster Dock (with two concealed/recessed Ø6.2x2.2mm magnet pockets + compliant retention detent) so the wrench parks "
            "cleanly on the printer steel frame; and (3) Snap-In Safety Blade Guard Plug."
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": ["Optional 2x Ø6x2mm Round Neodymium Magnets (Maker's Supply CA007)"],
    },
    {
        "code": "MW_233",
        "slug": "MW_233_DualCore_Compliant_And_Magnetic_Haptic_Slider",
        "script_name": "build_mw233_dualcore_haptic_slider.py",
        "category": "EDC Pocket Haptic Slider Fidget",
        "archetype": "Magnetic Haptic EDC Pocket Slider Fidget",
        "pain_points": "Magnetic sliders are useless until you glue in 8 neodymium magnets, and exposed magnets scratch each other and pop out.",
        "seed_direction": (
            "Dual-Engine EDC Haptic Pocket Slider (~68 x 38 x 16 mm assembled, sculpted topographic stepped grip shells captured via precision internal "
            "45-deg dovetail glide rails with positive travel-limit stops so it CANNOT slide apart in your pocket!): "
            "(1) Upper Slider Shell with stepped chamfered thumb grip + internal dovetail track, (2) Lower Slider Base Shell with mating captive dovetail rail + "
            "cartridge pocket, (3) 100% 3D-Printed Zero-Magnet XY-Flex Compliant Wave-Ratchet Haptic Core (printed flat on Z=0 so continuous XY extrusion strands "
            "deliver 5 crisp mechanical clicks along the 22 mm stroke right off the print bed!), AND (4) Concealed Ø6.2x2.2mm Magnet Matrix Insert Tray "
            "(holds 6 magnets under a clean 0.6 mm protective cap) for silent magnetic snap action!"
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": ["Optional Ø6x2mm Round Neodymium Magnets (works 100% without magnets via compliant core!)"],
    },
    {
        "code": "MW_234",
        "slug": "MW_234_DetentStop_UnderDesk_Secret_Slide_Drawer",
        "script_name": "build_mw234_underdesk_slide_drawer.py",
        "category": "Desk & Workshop Organization + Parametric Customizer",
        "archetype": "Under-Desk Mountable Sliding Storage Drawer",
        "pain_points": "Simple rail drawers pull straight out onto the floor if yanked slightly too far, dumping pens and SD cards everywhere.",
        "seed_direction": (
            "Anti-Drop Compliant-Stop Under-Desk Secret Slide Drawer (compact A1-Mini-ready ~138 x 116 x 38 mm assembled so all 4 parts pack cleanly onto ONE 256x256mm plate!): "
            "(1) Left Rigid Dovetail Mounting Rail and (2) Right Rigid Dovetail Mounting Rail (each with countersunk #6/M3.5 screw holes, wide flat top VHB double-sided tape pads, "
            "and recessed end-of-travel catch pockets), (3) Ribbed Ergonomic Slide Drawer with built-in XY-plane compliant thumb-release safety latches (locks cleanly at full extension "
            "so it CANNOT drop out accidentally, yet depresses smoothly to lift out!) + drop-in divider slots + front under-lip finger pull, and (4) Snap-In Modular Compartment Divider! "
            "ALSO write & verify a MakerWorld Parametric OpenSCAD `.scad` Customizer in `MakerWorld_Ready/` (configurable width, depth, height & dividers) via `qa.compile_openscad_to_manifold`!"
        ),
        "include_scad": True,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_235",
        "slug": "MW_235_Helical_Counterweight_SwingLid_Filament_Scrap_Bin",
        "script_name": "build_mw235_swinglid_scrap_bin.py",
        "category": "Print Room & Desk Setup",
        "archetype": "Mini Desktop Swing-Top Trash Can for Filament Purge & Prime Towers",
        "pain_points": "Thin snap pivot pins break when snapping the swing lid into the collar, and unbalanced lids stay stuck sideways.",
        "seed_direction": (
            "Architectural Helical-Diamond Desktop Scrap & Purge Bin (~106 mm OD x 136 mm tall, packs all 3 parts flat onto ONE 256x256mm plate, zero supports!): "
            "(1) Dual-Twist Diamond-Faceted Waste Can Body (~106 mm OD x 104 mm tall, 3.0 mm sturdy wall, chamfered base plinth, bayonet lock lugs at rim), "
            "(2) Twist-Bayonet Top Shroud Collar (~110 mm OD x 38 mm tall) with open drop-in self-capturing U-trunnion pivot cradles (ZERO forceful pin snapping!), and "
            "(3) Self-Righting Counterweighted Dome Swing-Flap Lid (prints flat on its chamfered rear/bottom face with integral horizontal trunnion axles and a thickened "
            "low-CG pendulum keel underneath the pivot axis so gravity automatically returns the flap level every single time!)."
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_236",
        "slug": "MW_236_ColletLock_Articulated_BallSocket_Work_Arm",
        "script_name": "build_mw236_colletlock_work_arm.py",
        "category": "Workshop / Photography / Soldering Rig",
        "archetype": "Modular Ball-and-Socket Articulated Gooseneck Desk Arm",
        "pain_points": "Pure snap-fit PLA ball-and-socket links creep and go limp within days, drooping under the weight of a flashlight or camera.",
        "seed_direction": (
            "Zero-Droop Threaded-Collet Locking Ball-and-Socket Modular Arm System (all parts print flat/upright with ZERO supports and pack cleanly on 1 plate!): "
            "Each articulated link features a Ø16 mm precision sphere (with a 45-deg self-supporting neck & flat print pad if needed) and a 4-petal slotted tapered collet socket "
            "+ external 45-deg Knurled Compression Lock Nut — position the arm freely, then give the knurled collar a 1/2 turn to clamp the ball joint rock-solid! "
            "Export clean separate STLs: (1) Wide Chamfered Weighted/Screw-Mount Desk Base with vertical Ø16 mm ball post, (2) Articulating Ball-Collet Extension Link, "
            "(3) Knurled Tapered Compression Locking Nut (45-deg coarse trapezoidal thread, 0.30 mm clearance), and (4) Universal Screw-Jaw Flashlight/PCB/Soldering Clamp Head + Thumb Screw!"
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_237",
        "slug": "MW_237_ZeroString_SnapStrut_Tensegrity_Floating_Stand",
        "script_name": "build_mw237_zerostring_tensegrity_stand.py",
        "category": "Physics Optical Illusion & Desk Display",
        "archetype": "Impossible Floating Tensegrity Sculpture Table",
        "pain_points": "Tying 4 equal-length nylon fishing lines to exact millimeter tension drives builders crazy, while PIP vertical strings snap across Z layers.",
        "seed_direction": (
            "Zero-String Print-Flat Snap-Tension Tensegrity Floating Coaster & Display Stand (~102 x 102 x 122 mm assembled, all parts print DEAD-FLAT on Z=0 with ZERO supports "
            "and pack on ONE 256x256mm plate!): "
            "(1) Lower Hexagonal Display Base Plate + Swept Cantilever Center C-Mast (two-piece dovetail-keyed or flat-printed swept arch with 3 perimeter T-bar anchor pockets + center load anchor), "
            "(2) Upper Floating Hexagonal Coaster Table + Inverted Swept Cantilever C-Mast (matching T-bar pockets), "
            "(3) Central Short Load-Bearing Print-Flat XY-Strand Tension Link (2.4 x 2.0 mm cross-section with dovetail T-heads), and "
            "(4) Three Perimeter Print-Flat XY-Strand Stabilizing Tension Tethers (each printed flat on Z=0 so continuous PLA extrusion strands carry 100% of tensile load — zero fishing line!). "
            "Verify exact assembled tension geometry (`0.22–0.32 mm` anchor pocket slip fit, zero interference, and exact tensegrity geometric closure!)."
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_238",
        "slug": "MW_238_AntiJam_FIFO_Dual_AA_AAA_Battery_Vault",
        "script_name": "build_mw238_fifo_battery_dispenser.py",
        "category": "Home Organization + Parametric Customizer",
        "archetype": "Gravity First-In-First-Out AA & AAA Battery Dispenser Rack",
        "pain_points": "Sharp internal ramp corners cause cylindrical AA/AAA batteries to wedge diagonally and jam the entire chute.",
        "seed_direction": (
            "Anti-Jam Constant-Radius Serpentine FIFO Dual AA & AAA Battery Dispenser (~126 x 88 x 122 mm main body + clip-on dead-battery top caddy, fits A1 Mini & ONE plate!): "
            "(1) Main Dual-Bay Serpentine FIFO Vault Housing — prints cleanly on its flat back/side or upright with ZERO overhangs >45 deg! Side-by-side dedicated AA (Ø15.4 x 52.0 mm channel) "
            "and AAA (Ø11.4 x 46.2 mm channel) gravity chutes with smooth constant-curvature turnarounds, central anti-skew guide ribs, side charge-level inspection louver windows, "
            "front ergonomic finger-scoop dispensing cradles, and rear keyhole wall-mount slots; "
            "(2) Snap-On Front Retainer / Label Bezel Plate (embossed 'AA' and 'AAA' headers + magnetic/snap retention tabs); and "
            "(3) Clip-On Top 'RECHARGE / DEAD' Spent-Battery Catch Tray! "
            "ALSO write & verify a MakerWorld Parametric OpenSCAD `.scad` Customizer in `MakerWorld_Ready/` (configurable AA/AAA/18650/CR123A & capacity) via `qa.compile_openscad_to_manifold`!"
        ),
        "include_scad": True,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_239",
        "slug": "MW_239_Folded_Exponential_Horn_Acoustic_Phone_Dock",
        "script_name": "build_mw239_acoustic_horn_phone_dock.py",
        "category": "Zero-Power Audio & Desk Gadget",
        "archetype": "Passive Acoustic Gramophone / Horn Smartphone Speaker Amplifier Stand",
        "pain_points": "Simple cone cutouts sound tinny and block the USB-C charging cable so you can't charge while listening.",
        "seed_direction": (
            "Architectural Folded Exponential Acoustic Horn Smartphone Stand & Charging Dock (~134 x 96 x 108 mm, fits A1 Mini & ONE plate, zero supports!): "
            "Engineered two-piece interlocking acoustic shell (splits cleanly so the internal exponential horn waveguide `A(s) = A_0 * exp(m*s)` prints silky smooth with ZERO supports!): "
            "(1) Rear Acoustic Plinth & Phone Cradle Body (18-deg ergonomic viewing slot sized for phones up to 86 x 14.5 mm with cases, dual left/right bottom speaker intake ports feeding "
            "a smooth vaulted exponential acoustic waveguide, PLUS a completely isolated central bottom USB-C charging cable tunnel so acoustic pressure never leaks out the cord slot!), "
            "(2) Front Sculpted Fluted Stereo Exponential Horn Mouth & Acoustic Diffuser Ring (dovetail/bayonet slip-locks onto the plinth with 0.24 mm precision seam!), and "
            "(3) Snap-In Cable Strain-Relief Base Clip."
        ),
        "include_scad": False,
        "allow_pip": False,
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
STRICT WORKSPACE, BUILD-PLATE & SAFETY RULES (NON-NEGOTIABLE):
1. NEVER touch Google Drive (`G:\\My Drive\\!cosplaydad3d`), NEVER touch `MW_01`..`MW_229`, and NEVER invoke `blender.exe` or `bambu-studio.exe` directly during this parallel wave!
2. Write ONLY inside:
   - Generator script: `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\<script_name>`
   - Staged model output folder: `c:\\P\\CosplayDad3D\\_local_blitz_staging\\models\\<slug>\\`
3. Use `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\blitz_cad_qa.py` (`import blitz_cad_qa as qa`) alongside `build123d as bd`, `manifold3d as mf`, `numpy as np`, and `scipy` / `shapely`.
4. Read `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\blitz_cad_qa.py` first so you use exact signatures:
   - `qa.init_model_folders(slug)`
   - `qa.bd_to_manifold(shape, tol=0.035, ang_tol=0.12, name=...)`
   - `qa.verts_tris_to_manifold(verts, tris, name=...)`
   - `qa.ground_manifold(m, center_xy=True)`
   - `qa.write_binary_stl(m, stl_path)`
   - `qa.compile_openscad_to_manifold(scad_path, out_stl_path, overrides=...)`
   - `qa.audit_part_stl(stl_path, expected_islands=..., min_tris=1500, min_unique_normals=160, min_bed_area_mm2=40.0, ...)`
   - `qa.audit_pair_clearance(m_a, m_b, label_a, label_b, min_gap_mm=0.18, max_gap_mm=1.20)`
   - `qa.package_multiobject_3mf(stl_paths, out_3mf_path, title, native_bambu=False)`  <-- MUST pass `native_bambu=False` in parallel wave! (Native Bambu CLI round-trip runs sequentially right after the wave.)
   - `qa.render_quad_verification_sheet(parts_in_assembled_pose, out_png_path, title, subtitle, metrics_lines, cut_axis=..., cut_offset=...)`
5. MANDATORY BUILD-PLATE PRINTABILITY RULES (enforced later by `scripts/audit_3mf_build_plate.py`!):
   - EVERY non-PIP physical part MUST be exported as its OWN separate STL file with `expected_islands=1`! NEVER merge disconnected pieces into one STL (except deliberate Print-in-Place moving assemblies explicitly marked `*_PIP_*.stl`!).
   - EVERY STL MUST rest flat on `Z = 0` (`abs(z_min) <= 0.05 mm`) with flat PEI contact area `>= 40.0 mm^2` (aim for `>= 80 mm^2`).
   - TIP-OVER STABILITY: For EVERY part with height `H > 12 mm`, enforce `H / min(base_span_x, base_span_y) <= 4.0` (where base_span is the X/Y span of vertices at `Z <= 0.30 mm`). Lay tall slender pins/links/tethers flat on `Z = 0`!
   - ZERO-SUPPORT OVERHANGS: Keep `steep_overhang_pct < 6.0%` AND `>52-deg overhang area < 12.0%` (use 45-deg chamfers, gothic vaults, diamond/teardrop holes, and flat-printed flexures!).
   - SINGLE-PLATE PACKING: All exported STLs for this model MUST easily shelf-pack onto ONE `256 x 256 mm` plate (12 mm margin, 7 mm gaps -> keep total packed footprint compact!).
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
Deliberate Print-in-Place Multi-Island Mechanism Allowed: {spec['allow_pip']}
Maker's Supply BOM Integration: {spec['makers_supply']}

TASK:
1. Read `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\blitz_cad_qa.py` (lines 1-140) to understand the CAD & QA capabilities (`build123d`, `manifold3d`, `OpenSCAD --backend=manifold`).
2. Brainstorm 3 creative, genuinely functional "Riff & Upgrade" variations on `{spec['archetype']}` engineered in pure procedural Python CAD (`build123d` + `manifold3d`). Score each out of 100 on Viral Appeal, Mechanical Cleverness, and Zero-Support FDM Printability.
3. Pick the #1 winning design and specify exact millimeter dimensions (compact so ALL parts pack cleanly on ONE 256x256 mm plate, ideally fitting A1 Mini 180x180 mm!), tolerances (`0.22-0.32 mm` for PIP/sliding/threads), chamfer/fillet details, multi-color AMS part breakdown, expected connected island count per STL (`1` for every non-PIP part!), print orientation ensuring `Z0_area >= 40 mm^2`, `H / min_base <= 4.0`, and `< 8%` overhangs, plus exact assembled-pose clearance pairs to verify.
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
- Deliberate PIP Mechanism Allowed: `{spec['allow_pip']}`
- Maker's Supply BOM: `{spec['makers_supply']}`

ENGINEERING & DELIVERABLE REQUIREMENTS:
1. Read `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\blitz_cad_qa.py` completely so you use every helper properly.
2. Write `c:\\P\\CosplayDad3D\\generators\\viral_makerworld_suite\\{script_name}` using `build123d` + `manifold3d` + `numpy` (real chamfers, fillets, knurling, helical sweeps, gear teeth, dovetails, compliant flexures — NO lazy boxy cubes! Every major STL must have `>= 1,800` triangles and `unique_normals >= 180`, flat on `Z = 0`, `bed_contact_area_mm2 >= 40.0`, `H / min_base <= 4.0` when `H > 12 mm`, and `steep_overhang_pct < 6.0%`!).
3. Export ALL print-ready STLs to `_local_blitz_staging/models/{slug}/05_Final_STL_Under500k/`:
   - Every STL MUST pass `qa.audit_part_stl(...)` (`passed == True`).
   - Also compute & assert `tip_ratio <= 4.0` (if `H > 12 mm`) and `oh_52_pct <= 12.0%` (faces with `normal.z < -0.788` above `z_min + 0.30 mm`) on EVERY STL so `audit_3mf_build_plate.py` passes with 0 failures!
   - Non-PIP parts MUST have `expected_islands=1`. If a part is a Print-in-Place moving mechanism (`allow_pip=True`), name it `*_PIP_*.stl` and assert its exact `expected_islands`.
4. Keep parts in their **assembled / meshing / engaged 3D pose** in memory as `mf.Manifold` solids and run `qa.audit_pair_clearance(m_a, m_b, ...)` on EVERY mating/sliding/meshing pair!
   - `intersection_volume_mm3` MUST equal `0.0` (`passed == True`), and `min_clearance_mm` MUST sit cleanly in `[0.18, 0.90]` mm! Fix any collision or gap error until `0` errors remain!
5. If `Include OpenSCAD Customizer` is `True`, ALSO write a clean MakerWorld Customizer `.scad` file (`/* [Dimensions] */` parameter tabs!) to `_local_blitz_staging/models/{slug}/MakerWorld_Ready/{code}_Parametric_Customizer.scad` AND verify it compiles cleanly via `qa.compile_openscad_to_manifold(...)` + `qa.audit_part_stl(...)`!
6. Package all print plate STLs into `_local_blitz_staging/models/{slug}/06_Bambu_3MF_Profile/{slug}_Plate.3mf` via `qa.package_multiobject_3mf(stl_paths, out_3mf, title, native_bambu=False)` AND verify via a quick shelf-pack check that ALL STLs fit on ONE `256 x 256 mm` plate (`margin=12 mm, gap=7 mm`)!
7. Render the 4-panel Studio + Internal Mechanism Cutaway verification sheet (`1600x1200`) to `_local_blitz_staging/models/{slug}/02_Paint_And_Finish_Concepts/{code}_QA_Quad_Sheet.png` (and copy to `MakerWorld_Ready/{code}_QA_Quad_Sheet.png`) using `qa.render_quad_verification_sheet(...)` on the **assembled multi-color parts** so Panel 4 slices cleanly through the internal mechanism/clearances!
8. Save `_local_blitz_staging/models/{slug}/QA_REPORT.json` with keys:
   `code`, `slug`, `category`, `allow_pip`, `riffs_considered`, `chosen_riff_title`, `riff_improvement_summary`, `makers_supply_bom`, `parts_audit`, `clearance_audit`, `all_passed` (True ONLY if every part, tip-ratio, overhang, single-plate pack, and clearance check passed!), `generated_at`.
9. Write a clear, beginner-friendly MakerWorld Exclusive listing `_local_blitz_staging/models/{slug}/MODEL_LISTING.md` (and copy to `MakerWorld_Ready/MODEL_LISTING.md`) with title, hook, print settings (`0.16` or `0.20 mm`, 3 walls, 15% gyroid, 0 supports), parts table, assembly steps, and tags.
10. Run `python generators/viral_makerworld_suite/{script_name}` via `run_command` and confirm exit code 0 and `all_passed: true` before calling `finish`.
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
1. Read `QA_REPORT.json`, `{script_name}`, and visually inspect `{code}_QA_Quad_Sheet.png` via `read_file` (ONLY this single compact proof sheet PNG — check Panel 1 isometric aesthetics, Panel 2 top-down alignment, Panel 3 bed-contact profile, and Panel 4 internal cross-section cutaway!).
2. Hunt ruthlessly for "CAD hallucinations" or real-world FDM print failures:
   - Do moving/mating features ACTUALLY interlock/engage in Panel 4's cross-section (e.g., conical hinge pins truly seated inside sockets, rollers trapped between upper/lower races, collet threads genuinely cut with 45-deg flanks & mating nut, tensegrity struts anchored positively with real tension path, exponential horn waveguide continuous & isolated from USB-C tunnel, sliders trapped by real travel stops, battery chutes wide enough for AA 14.5x50.5mm & AAA 10.5x44.5mm)?
   - Check EVERY exported STL for: `islands == 1` (unless explicit `*_PIP_*.stl`), `abs(z_min) <= 0.05`, `Z0_area >= 40 mm^2`, `H / min_base <= 4.0` (if `H > 12 mm`), `>52-deg overhang <= 12%`, zero `< 1.1 mm` fragile webs, and all STLs packing onto ONE `256 x 256 mm` plate!
   - Confirm `.3mf` in `06_Bambu_3MF_Profile/` and `MODEL_LISTING.md` (and `.scad` if `{spec['include_scad']}`) exist and are clean.
3. IF YOU FIND ANY FLAW OR SIGNIFICANT IMPROVEMENT OPPORTUNITY:
   - Edit `{script_name}`, re-run it via `run_command`, re-verify `QA_REPORT.json` (`all_passed == True`), and re-inspect `{code}_QA_Quad_Sheet.png` via `read_file`!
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


phase("Wave A: 10x Viral MakerWorld Riff -> CAD -> Cutaway QA Pipelines (MW_230-MW_239, 30 Agents)")
results = await parallel(SPECS, run_product_pipeline)

passed_count = sum(1 for r in results if r.get("all_passed"))
total_stls = sum(int(r.get("stl_count", 0)) for r in results)
log(f"Wave A Finished: {passed_count}/{len(SPECS)} pipelines passed, {total_stls} verified STLs generated!")
print(json.dumps(results, indent=2))
