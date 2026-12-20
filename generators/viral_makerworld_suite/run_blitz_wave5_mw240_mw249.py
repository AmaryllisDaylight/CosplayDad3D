# Viral MakerWorld Overnight Collection — Wave B (MW_240 - MW_249: 10 Models, 30 Agents)
import json

SPECS = [
    {
        "code": "MW_240",
        "slug": "MW_240_Airtight_Filament_Drybox_Bulkhead_And_Skate_Kit",
        "script_name": "build_mw240_drybox_bulkhead_skate_kit.py",
        "category": "Filament Drybox & Workshop Ecosystem",
        "archetype": "4L Cereal Box Filament Drybox Spool Roller & PTFE Feedthrough Kit",
        "pain_points": "Loose rollers slide sideways inside curved cereal boxes and jam the spool, while glued PTFE fittings crack polycarbonate walls.",
        "seed_direction": (
            "Zero-Glue Modular 4L Cereal-Box Filament Drybox Conversion Suite (all parts print ZERO supports and pack on ONE 256x256mm plate!): "
            "(1) Self-Centering Spool Skate Base (`MW_240_01_Spool_Skate_PIP_mm.stl` or snap-in conical axle rollers: ~142 x 74 x 28 mm contoured hull with 4 captive "
            "45-deg conical roller wheels OR snap-axle smooth roller wheels that spin 1kg 200mm spools cleanly with zero metal bearings + center silica-gel desiccant trough), "
            "(2) Threaded Through-Wall 4.15 mm PTFE Tube Bulkhead Fitting (M14 coarse 45-deg thread, hex flange), "
            "(3) Knurled Interior Seal Lock Nut (mating 45-deg thread, 0.30 mm clearance) + Screw-On Airtight Filament-Tip Cap Plug, and "
            "(4) Clip-In 41.2 mm Round Hygrometer Carrier Stand!"
        ),
        "include_scad": False,
        "allow_pip": True,
        "makers_supply": ["4mm OD PTFE Tube & Optional 41mm Round Hygrometer"],
    },
    {
        "code": "MW_241",
        "slug": "MW_241_Coaxial_Compound_Planetary_Solar_Orrery_Toy",
        "script_name": "build_mw241_planetary_solar_orrery.py",
        "category": "Mechanical STEM Sculpture & Kinetic Desk Toy",
        "archetype": "Mechanical Geared Solar System Orrery Desk Model",
        "pain_points": "Complex 20-part orreries require brass shafts, grub screws, and glue, failing for 80% of casual printers.",
        "seed_direction": (
            "Zero-Hardware Coaxial Geared 3-Body Celestial Orrery Kinetic Sculpture (~128 mm OD x 96 mm tall assembled, fits A1 Mini & ONE 256x256mm plate, zero supports!): "
            "Turning the Diamond-Knurled Outer Zodiac Drive Ring simultaneously drives two nested coaxial planetary orbits at distinct harmonic speeds: "
            "(1) Fixed Sculpted Base Plinth with internal stationary ring gear + central stepped coaxial spindle post, "
            "(2) Sculpted Fluted Central Sun Spire Cap (slip-fits on top of fixed spindle), "
            "(3) Diamond-Knurled Outer Drive Ring / Carrier Deck with concentric bearing race & driving pinion engagement, "
            "(4) Fast Inner Planet Orbit Arm + Meshing Spur Gear, and "
            "(5) Outer Earth Carrier Arm + Epicyclic Moon Satellite Gear that orbits Earth while Earth orbits the Sun! "
            "Verify exact gear pitch-circle meshing (`R1 + R2 = center_distance`, `0.24-0.32 mm` tooth flank backlash, zero collisions across all mating gears/sleeves!)."
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_242",
        "slug": "MW_242_ZeroSupport_Scrollwork_Dice_Tower_And_Tray",
        "script_name": "build_mw242_scrollwork_dice_tower.py",
        "category": "Tabletop RPG / D&D & Board Games",
        "archetype": "Compact Nesting Castle / Gothic Dice Tower & Catch Tray",
        "pain_points": "Tall dice towers waste shelf space, jam on large D20s, or require terrible internal supports inside the tumble baffles.",
        "seed_direction": (
            "Compact Zero-Support Gothic Architectural Dice Tower with Nesting Bayonet Catch Tray (~94 x 94 x 142 mm tower + ~118 x 110 x 36 mm tray, fits ONE 256x256mm plate!): "
            "(1) Monolithic Gothic Dice Tower Body with chamfered buttresses, recessed lancet arch reliefs, crenelated top dice-drop parapet (with dice storage moat rim!), "
            "and 3 staggered internal 45-deg self-supporting V-chevron acoustic tumble baffles (clear chute >= 32 mm wide so jumbo 25 mm D20s NEVER jam, zero internal supports!), "
            "(2) Interlocking Front Dice Catch Tray with curved acoustic bounce wall, angled exit ramp, and twist/slide dovetail lock keys into the tower base (and flips/nests cleanly "
            "over the tower parapet for compact game-bag transport!), and (3) Snap-In Top Parapet Dice-Vault Lid!"
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_243",
        "slug": "MW_243_Modular_Hex_Honeycomb_Drawer_Organizer_Lock",
        "script_name": "build_mw243_hex_honeycomb_organizer.py",
        "category": "Home, Desk & Kitchen Organization + Parametric Customizer",
        "archetype": "Interlocking Hexagonal Honeycomb Modular Drawer & Desk Organizer Pods",
        "pain_points": "Loose drawer cups slide around and tip over whenever you open a desk or kitchen drawer, while snap tabs break after two reconfigurations.",
        "seed_direction": (
            "Twist-Free Sliding-Dovetail Interlocking Hexagonal Honeycomb Organizer Starter Kit (all 5 parts pack cleanly on ONE 256x256mm plate, zero supports!): "
            "Precision vertical tapered 45-deg dovetail lock rails alternating male/female on all 6 hex walls (`0.24 mm` slip clearance, bottom stop-shelf) so pods lock solidly "
            "into any custom honeycomb cluster without sliding apart! Export: "
            "(1) Tall Pen/Tool Hex Pod (~72 mm flat-to-flat x 86 mm tall, chamfered fluted inner/outer ribs), "
            "(2) Medium Utility Hex Pod (~72 mm x 52 mm tall) with removable internal Y-divider slots, "
            "(3) Low Coin/Clip Hex Pod (~72 mm x 28 mm tall) with rounded finger-scoop floor, "
            "(4) Stackable Upper Drop-In Micro-Tray Lid (nests on top of any pod rim!), and "
            "(5) Snap-In 3-Way Y-Divider Insert! "
            "ALSO write & verify a MakerWorld Parametric OpenSCAD `.scad` Customizer in `MakerWorld_Ready/` (configurable hex flat-to-flat size, height, wall thickness & dividers) via `qa.compile_openscad_to_manifold`!"
        ),
        "include_scad": True,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_244",
        "slug": "MW_244_Compliant_Thumb_Book_Page_Holder_And_Bookmark",
        "script_name": "build_mw244_compliant_book_page_holder.py",
        "category": "BookTok Gifts & Everyday Print-Fast Utility",
        "archetype": "Ergonomic Thumb Book Page Holder & Spring Bookmark Gift Set",
        "pain_points": "Rigid ring page holders pinch thumbs, dig into paper spines, and slip off thin paperbacks.",
        "seed_direction": (
            "Ergonomic BookTok Gift Set — All 3 pieces print DEAD-FLAT on Z=0 in under 40 minutes with ZERO supports and pack on ONE A1 Mini plate!: "
            "(1) Contoured Compliant-Wing Thumb Book Page Spreader (~94 x 36 x 14 mm): anatomically chamfered elliptical Ø22.5 mm comfort thumb bore with rounded palm relief "
            "and twin XY-plane compliant flexing feather-rib wings that gently adapt to both thin paperbacks and thick hardcovers without creasing pages; "
            "(2) Print-Flat Spiral-Flex Page-Grip Clip Bookmark (~88 x 24 x 3.2 mm) with chamfered botanical chevron emblem that hugs 1–15 pages securely via continuous XY flexure; and "
            "(3) Sculpted Nightstand Display Stand & Page-Holder Dock (~78 x 44 x 28 mm) with tapered cradle slot that holds both the spreader and bookmark upright on a bedside table!"
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_245",
        "slug": "MW_245_Stackable_TwistLock_MicroSD_And_USB_Tower",
        "script_name": "build_mw245_twistlock_sd_usb_tower.py",
        "category": "Tech, Photography & 3D Printing EDC Storage",
        "archetype": "Compact Stackable SD / MicroSD / USB Drive Desk & Travel Vault",
        "pain_points": "Flat hinged SD card boxes spill cards everywhere when dropped and waste desk space, while tight rectangular slots break fingernail tabs.",
        "seed_direction": (
            "Modular Cylindrical Bayonet Twist-Lock Media Vault Tower (~68 mm OD x 94 mm tall assembled, fits A1 Mini & ONE plate, zero supports!): "
            "Three knurled/ribbed stackable cylindrical tiers locked together by rugged 3-lug 45-deg self-supporting bayonet cams with tactile detent bumps (0.26 mm slip clearance): "
            "(1) Base Tier — USB-A & USB-C Drive Vault (4x USB-A `12.6x5.0mm` + 4x USB-C `9.2x3.6mm` chamfered upright pockets + weighted flared chamfer base), "
            "(2) Middle Tier — SD & MicroSD Carousel Core (4x Full SD `24.6x2.6mm` + 8x MicroSD `11.5x1.5mm` radial angled slots with curved thumb-access scoops so cards lift effortlessly!), "
            "(3) Top Knurled Dome Cap with integrated hidden spare-key / adapter compartment and chamfered keychain/lanyard lug! "
            "Every tier uses the IDENTICAL bayonet interface so users can print and stack as many tiers as they want!"
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_246",
        "slug": "MW_246_Bambu_Nozzle_Wiper_And_Hotend_Workbench_Tray",
        "script_name": "build_mw246_bambu_hotend_workbench.py",
        "category": "Bambu Lab Printer Maintenance & Workbench",
        "archetype": "Bambu Lab Hotend, Nozzle & Maintenance Tool Organizer Station",
        "pain_points": "Swapped Bambu hotend assemblies get mixed up (0.2 vs 0.4 vs 0.6 vs 0.8mm) and tiny M2/M3 hotend screws roll off the desk during swaps.",
        "seed_direction": (
            "Precision Bambu Lab Hotend & Nozzle Swap Workbench Station (~146 x 104 x 36 mm main tray + snap-in magnetic screw dish + nozzle size marker clips, fits A1 Mini & ONE plate!): "
            "(1) Main Ergonomic Maintenance Workbench Tray: 4 angled chamfered hotend assembly cradles (accommodating X1/P1/P2/A1 hotend heatsink + sock clearances) with crisp raised "
            "size badges (`0.2`, `0.4`, `0.6`, `0.8`), rear stepped tool rack for H1.5 & H2.0 Allen hex wrenches, nozzle cleaning needles, spare silicone socks, PTFE clips, and front ribbed "
            "parts ledge, PLUS a central recessed circular bay with bayonet lock tabs; "
            "(2) Removable Twist-Lock Bowl-Shaped Magnetic Screw Dish (~54 mm OD x 18 mm tall, curved finger-scoop inner bowl + underside Ø6.2x2.2mm magnet pockets so M2/M3 screws stay put!); and "
            "(3) Snap-On Active-Nozzle Indicator Clip (clicks onto the bay currently installed in your printer so you always know which nozzle is loaded!)."
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": ["Optional 3x Ø6x2mm Round Neodymium Magnets for magnetic screw dish"],
    },
    {
        "code": "MW_247",
        "slug": "MW_247_PrintFlat_Compliant_Carabiner_And_Gear_Clip",
        "script_name": "build_mw247_compliant_carabiner_set.py",
        "category": "EDC, Outdoor & Quick-Print Functional Hardware",
        "archetype": "Heavy-Duty 3D-Printed Compliant Spring Carabiner & Bag Hook",
        "pain_points": "Simple C-clip printed carabiners snap open under light weight because tensile load pries the thin spring gate straight backward.",
        "seed_direction": (
            "Zero-Creep Interlocking Double-Shear Compliant Carabiner & Gear Clip Trio (all parts print 100% DEAD-FLAT on Z=0 so continuous XY perimeters carry 100% of tensile load, "
            "ZERO supports, packs on ONE A1 Mini plate!): "
            "Engineered with an S-wave compliant flexure spring gate PLUS an interlocking T-notch / hook-catch nose geometry so pulling load on the carabiner transfers straight into solid "
            "bearing walls instead of prying the gate open! Export 4 separate STLs: "
            "(1) Heavy-Duty Large Backpack / Headphone Carabiner (~92 x 52 x 11 mm) with chamfered I-beam ribbed spine + interlocking shear nose + knurled grip ridges, "
            "(2) Medium EDC Bottle / Key Carabiner (~68 x 38 x 9 mm) with dual-chamber key-ring separator notch, "
            "(3) Compact Mini Zipper / Cable Carabiner (~48 x 28 x 7.5 mm), and "
            "(4) Sliding Safety Lock Collar Sleeve (slips over the Large Carabiner's compliant gate via 0.26 mm chamfered track to positively lock the gate shut under heavy load!)."
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_248",
        "slug": "MW_248_Optical_Ambiguous_Twist_Pen_And_Brush_Cup",
        "script_name": "build_mw248_optical_twist_pen_cup.py",
        "category": "Architectural Desk Aesthetic & Optical Moire Art",
        "archetype": "Geometric Twisted Lattice Pen, Marker & Paint-Brush Organizer Cup",
        "pain_points": "Plain fluted cups look generic, while thin Voronoi mesh cups wobble, snag brush tips, and fail with stringy overhangs.",
        "seed_direction": (
            "Architectural Counter-Twisting Helical Moire Lattice Pen & Paint-Brush Cup (~94 mm OD x 116 mm tall assembled, fits A1 Mini & ONE 256x256mm plate, ZERO supports!): "
            "(1) Outer Counter-Twisting Helical Rib Shell (~94 mm OD x 112 mm tall): 16 clockwise + 16 counter-clockwise sweeping diamond-cross-section architectural ribs angled at <= 38 deg "
            "from vertical (100% self-supporting!) fused cleanly into chamfered solid top/bottom collars — creates a mesmerizing kinetic moire shimmer as you walk past your desk!; "
            "(2) Inner Solid Contrast-Color Core Liner & Weighted Chamfered Drip-Catcher Base (bayonet twist-locks into the outer lattice base with 0.28 mm radial clearance so two-color AMS "
            "or two-plate prints pop dramatically with ZERO filament swaps!); and "
            "(3) Removable 4-Quadrant Twist-In Brush & Marker Divider Grid (keeps fine cosplay paintbrushes separated upright!)."
        ),
        "include_scad": False,
        "allow_pip": False,
        "makers_supply": [],
    },
    {
        "code": "MW_249",
        "slug": "MW_249_Geared_SelfCentering_Precision_Soldering_Vise",
        "script_name": "build_mw249_geared_selfcentering_vise.py",
        "category": "Workshop, Electronics & Miniature Painting Tools",
        "archetype": "Self-Centering Geared Miniature Bench / PCB / Soldering Vise",
        "pain_points": "Single-jaw mini vises shift the workpiece off-center as you tighten and rely on fragile fine threads that strip in PLA.",
        "seed_direction": (
            "Zero-Hardware Geared Rack-and-Pinion Self-Centering Precision Bench & PCB Vise (~134 x 70 x 46 mm assembled, fits A1 Mini & ONE 256x256mm plate, ZERO supports!): "
            "Turning the single knurled top/side drive dial rotates a rugged central Module-2.0 spur pinion meshing simultaneously with TWO opposing sliding dovetail jaw racks so BOTH jaws "
            "converge symmetrically toward the exact centerline (0–52 mm clamping range)! Export 6 clean separate STLs: "
            "(1) Rigid Dovetail Vise Bed & Center Pinion Housing (~134 x 66 x 24 mm, chamfered work-surface feet + screw-mount ears + central pinion bore), "
            "(2) Central 12-Tooth Spur Pinion Gear + Integrated Knurled Thumb-Drive Dial (drops cleanly into housing with 0.28 mm shaft/flank clearance), "
            "(3) Left Sliding Dovetail Rack Jaw (integrated linear rack teeth on underside/side meshing with pinion + V-groove vertical/horizontal wire & PCB clamping face), "
            "(4) Right Opposing Sliding Dovetail Rack Jaw (symmetric counter-meshing rack teeth so rotation drives both jaws inward equally!), "
            "(5) Snap-On Soft Serrated / PCB-Slot Jaw Pad A, and (6) Snap-On Soft Serrated / PCB-Slot Jaw Pad B (prints in PLA or TPU for delicate miniatures and circuit boards!). "
            "Verify exact rack-and-pinion tooth engagement (`pitch_radius = m*Z/2`, `0.26 mm` backlash, zero interference across all 6 mating pairs!)."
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
1. NEVER touch Google Drive (`G:\\My Drive\\!cosplaydad3d`), NEVER touch `MW_01`..`MW_239`, and NEVER invoke `blender.exe` or `bambu-studio.exe` directly during this parallel wave!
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
3. Pick the #1 winning design and specify exact millimeter dimensions (compact so ALL parts pack cleanly on ONE 256x256 mm plate, ideally fitting A1 Mini 180x180 mm!), tolerances (`0.22-0.32 mm` for PIP/sliding/threads/gears), chamfer/fillet details, multi-color AMS part breakdown, expected connected island count per STL (`1` for every non-PIP part!), print orientation ensuring `Z0_area >= 40 mm^2`, `H / min_base <= 4.0`, and `< 8%` overhangs, plus exact assembled-pose clearance pairs to verify.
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
   - Do moving/mating features ACTUALLY interlock/engage in Panel 4's cross-section (e.g., drybox rollers captive + M14 bulkhead threads meshing, orrery gears meshing at exact pitch radii, dice tower baffles >=45 deg with >=32 mm D20 clearance, hex dovetails tapering/interlocking cleanly, compliant book spreader & carabiner gates printed flat in XY with real interlocking catch nose, vise pinion meshing symmetrically with both opposing jaw racks)?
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


phase("Wave B: 10x Viral MakerWorld Riff -> CAD -> Cutaway QA Pipelines (MW_240-MW_249, 30 Agents)")
results = await parallel(SPECS, run_product_pipeline)

passed_count = sum(1 for r in results if r.get("all_passed"))
total_stls = sum(int(r.get("stl_count", 0)) for r in results)
log(f"Wave B Finished: {passed_count}/{len(SPECS)} pipelines passed, {total_stls} verified STLs generated!")
print(json.dumps(results, indent=2))
