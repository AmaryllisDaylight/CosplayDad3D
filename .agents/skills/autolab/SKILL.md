---
name: autolab
description: AI-directed, self-grading, self-correcting 3D CAD R&D workflow combining Antigravity's judgment, image-concept isolation, and custom parametric CAD with the AutoLab truth-checking workbench (`cosplaydad.labs.autolab`, `AutoLabSession`, `cd3d autolab`, and the lazy Role CAD SDK `cosplaydad.cad.{core,sculpt,dfam,motifs}` + `parts`). Trigger whenever the user says "run AutoLab on <anything>", "do a lab for <prop/weapon/armor/lamp/frame/accessory>", drops a reference image asking to make a 3D-printable prop/part, or wants iterative 3D CAD that genuinely converges via watertight/DfAM QA, CV diffs, and fail-closed blind judging.
---

# AutoLab — AI Director + Self-Grading 3D CAD Workbench

> **Core Philosophy:** **AutoLab is not a rigid vending machine — it is a workshop.**
> - **Antigravity is the Lead Prop Engineer & Creative Director:** interprets messy references or rough ideas, asks smart practical questions, chooses the right sculpting/CAD strategy for the specific object (existing pipeline, custom parametric CAD written on the fly, local RTX 3090 3D, or a parallel shootout), and diagnoses visual flaws.
> - **AutoLab (`cosplaydad.labs.autolab` + `cosplaydad.cad.*`) is the Un-Cheatable Workbench:** enforces `0/0/0/1` watertightness, Bambu printability/DfAM, honest monochrome matte-clay studio renders, exact Silhouette & Interior Relief CV diffs, and fail-closed dual-tier blind judging (`Flash` + `Pro`) so weak iterations are honestly reverted and only real improvements win.

---

## 1. The 6-Stage AI Director Execution Protocol

Follow these 6 stages whenever the user says **"run AutoLab"** on any idea, prompt, or uploaded image:

### Stage 1 — Fast Practical Intake (Ask Before Rolling, Unless Autonomous)
- Inspect the user's request or uploaded reference image immediately.
- If key real-world print/wearability choices are unspecified, ask **2–4 short, plain-English questions** (never overwhelm with CAD jargon):
  1. **Target physical size** (e.g., overall height/length in inches or mm; adult vs kid scale; Bambu `256×256 mm` single-plate vs split multi-part).
  2. **How it's worn / mounted / used** (e.g., alligator wig-clip pocket, hidden headband tunnel, wig-wire hole, 1" strap slots, wall keyhole, easel stand, display pedestal, EmberCore LED channel).
  3. **Finish / color workflow** (e.g., single-color paint-ready with crisp recessed paint-border grooves vs Bambu AMS multicolor bodies vs metallic/wood filament).
- **Autonomous override:** If the user says *"don't ask / you pick / I'm going shopping"*, choose sensible cosplay/Bambu defaults, state them briefly, and execute straight through without pausing.

### Stage 2 — Concept Isolation & Ground-Truth Blueprint
- **NEVER feed a full-character anime screenshot, angled 3/4 photo, cluttered scene, or low-res crop directly into silhouette/relief extractors.**
- If the input is a text idea OR a messy/angled/full-body reference (e.g., *"make the hair feathers in this character pic"*):
  1. Use the `image-generator` subagent to generate a **clean, isolated, dead-on `0°` orthographic studio clay concept** of *just* the prop/part on a pure flat `#181B20` dark slate background (zero floor, zero stand, zero drop shadows, zero text).
  2. For 3D organic, curved, or multi-axis props (skulls, creatures, curved horns, sweeping hair ornaments), ALSO generate a **matched `90°` left-side orthographic profile** referencing the front view so depth/sweep and orientation lock cleanly.
  3. For mirrored left/right pairs (hair feathers, horns, pauldrons, ear cuffs), design and converge **one master side**, then mirror cleanly into a matched Left + Right pair at handoff.
- Save all concepts, STLs, `.glb`s, renders, and ledgers **ONLY on Google Drive** (`find_drive_root() / "05_Concept_Vault_And_Lookbooks" / ...`), never in Git.
- Initialize `AutoLabSession(...)` and extract `concept_blueprint.json` (`sess.extract_blueprint()`).

### Stage 3 — Intelligent Strategy Routing (Choose the Right Tool — Never Force Square Pegs!)
Use engineering judgment to pick the best build strategy for the specific object:

| Prop / Geometry Family | Best First Strategy | Key Modules / Entrypoints |
| :--- | :--- | :--- |
| **Weapons, daggers, swords, shields, carved plaques, medallions** | V8 Blueprint-Driven Tapered Chassis + 2D-to-3D Relief Fusion (`T_xy` chirality gate preserves spiral grips while keeping guards/blades symmetrical!) | `pipelines.build_weapon_from_concept` (`cd3d autolab build --domain weapon`), `sculpt.image_relief`, `sculpt.hybrid_relief_fusion`, `motifs.*` |
| **Sculpted 4×6" photo frames & flat-backed relief frames** | High-Res Detrended V8 Relief Fusion onto precision support-free `FrameChassis` (`195×244 mm`, `95×145 mm` aspect-locked sight warp, `0.00000 mm` flat PEI back + 4-part Plate 2 Hardware Kit) | `pipelines.build_photoframe_from_concept` (`cd3d autolab build --domain photoframe`), `dfam.photo_frame` |
| **Grimdark tabletop wargaming terrain (ruins, trenches, bunkers, scatter, industrial grids, upcycled can terrain, foldable WTC ruins)** | **100% Parametric CAD (`terrain_forge` + `openvdb_stone_sculpt` + `fortification_craft` + `industrial_surface_craft` + `canforge_primitives` + `battle_sculpt`):** `38+` archetypes + **Path A OpenVDB Stone** (`plinth_cobble` / `masonry_and_crumble`) + **Fortification & Gothic Ruin Craft (`fortification_craft` + `cd3d macro-audit`):** world-space `0.20 mm` OpenVDB `fortified_ferrocrete`, FoldForge shattered ruin skylines/breaches/floor-cliffs/joists/cleaved-rubble, **Crisp Scarred Rolled Steel Law** (pure `manifold3d` `.refine_to_length(2.4)` + coplanar `360°` bullet craters & burred gouges — NEVER heavy rocky VDB on steel!), ultra-smooth `32–80`-seg support-free bolts/screws/manways/pipes/valves/gauges/sump-grates/Gothic tie-straps/scuppers/trefoil mullions, `<= 41°` peaked arches, upward-only PIP hinges, & `audit_terrain_stl` + underside `GrimDad` / `COSPLAY / DAD 3D` verification! Always iterate texture & hardware using tight `45–65 mm` FOV macro crops (`cd3d macro-audit` / `render_macro_section_suite`). Reference KB: `docs/lab_notes/GRIM_DARK_KNOWLEDGE_BASE.md` | `pipelines.build_terrain_from_concept` (`cd3d autolab build --domain terrain --archetype auto --battle-damage medium`), `cd3d autolab terrain-compile`, `cd3d sculpt-industrial --preset fortified_ferrocrete`, `cd3d macro-audit`, `sculpt.fortification_craft`, `sculpt.openvdb_stone_sculpt`, `sculpt.industrial_surface_craft`, `core.macro_audit_rig`, `dfam.canforge_primitives`, `dfam.terrain_forge`, `dfam.battle_sculpt`, `dfam.terrain_audit` |
| **Gritty organic creatures, skulls, busts, statues, gnarled flora** | **Tier 1 (Free Local Default):** Local RTX 3090 `Hunyuan3D-2mv` (Front + Side) w/ Side-Profile IoU Yaw Lock + `380k` decimation + posterior seal + bone sharpening (`horn_forge`/`fang_forge` surgery), or `cd3d vault` CC0 donors.<br>**Tier 2 (Opt-In Paid Heavy Artillery):** **Tripo 3D v3.1 `detailed`** (`--backend tripo --allow-paid-tripo`, supports 1–4 views `front/left/back/right`!) when hero creature/baroque anatomy needs sharper starting geometry than local Hy3D — **ALWAYS check `cd3d autolab tripo-balance` and ask user approval before spending credits!** | `pipelines.build_organic_from_concept` (`cd3d autolab build --domain organic [--backend tripo --allow-paid-tripo]`), `sculpt.local_3d_sculpt`, `sculpt.tripo_sculpt`, `sculpt.horn_forge`, `sculpt.fang_forge`, `sculpt.organic_vault` |
| **Smooth stylized anime cosplay pieces (hair feathers, horns, crowns, clips, bows, buckles)** | **Custom parametric CAD written on the fly** (`manifold3d` Bezier/spline lofts + crisp `0.6 mm` engraved paint-line grooves OR separate AMS color bodies + exact hidden wig-clip/headband/wire sockets) | `core.geom_utils` (`loft_rings_manifold`, `mirror_x`, `batch_union`), `core.stl_io`, `sculpt.subd_sculpt`, `dfam.print_assembly` |
| **Moving mechanisms, fidgets, hinges, gears, LED lanterns, wearable armor** | Parametric Foundry SDK assembly (`45°` conical PIP hinges, involute/planetary gears, `1.64 mm` LED diffusers, mannequin clearance shells, `COSPLAY / DAD 3D` shield mark `>= 20 mm`) | `dfam.mechanisms`, `dfam.wearable_armor`, `dfam.print_assembly`, `dfam.maker_mark`, `motifs.arcane_botanical` |
| **Uncertain approach OR stalled round** | **Parallel 2-Branch Shootout:** build two genuinely different architectures (e.g., Smooth Spline Loft vs Hunyuan3D, or V8 vs V9) and let blind judges pick! | `sess.compose_blind_tournament(...)` |

- **Rule of Smart Reuse:** Never rewrite core plumbing (rendering, sheets, STL export, GPU lock, `.3mf` packing, CV diffs). Always reuse `cosplaydad.cad.{core,sculpt,dfam,motifs}` and `cosplaydad.labs.autolab`. Keep exploratory scripts inside `labs/active/<lab>/` until graduated via `lab-graduation`.

### Stage 4 — Hard Mechanical/DfAM QA + Honest Studio Rendering (`AutoLabSession`)
Run every iteration through `sess.evaluate_round(round_id, stl_path, bed_stl_path=...)`:
1. **Zero-Tolerance Watertight & Surface-Spike Gate (`audit_prop_stl` + `audit_surface_spikes`):** Reject immediately if `open_edges > 0`, `nonmanifold_edges > 0`, `degenerate_tris > 0`, `islands != 1` (unless explicit PIP multi-body assembly), OR `surface_clean == False` (`cliff_area_pct > 3.5%` — catches jagged vertical heightmap pixel cliffs hidden in wide clay renders!).
2. **Real Printability / DfAM Gate (`audit_dfam_part`):** Check Bambu `256×256` bed fit, `min_z == 0.0 mm`, `Z0` bed contact area, tip-over `H/base` ratio (`<= 4.5`, so keep tall upright shaft segments `H <= 4.35 × base_OD`), and `>52° / >55°` overhang area on the actual print-bed orientation. Also enforce domain checks where relevant (`audit_wearable_fit` mannequin `0.0000 mm³` clash + head-entry donning sweep; `audit_kinematic_assembly` across 9 poses).
3. **Serialized Honest Studio Renders (`acquire_blender_gpu_lock`, `<= 44` samples):**
   - Always render **Honest Monochrome Matte Clay** (zero fake bump maps!) including `0°` exact orthographic clay (`render_ortho_clay_0deg`), plus domain-appropriate views AND a **low-angle `10°` grazing horizon / `2×` surface macro close-up** (`render_audit_bundle(..., include_grazing_macro=True)`) so heightmap cliffs or jagged triangles are immediately exposed before champion promotion!
4. **Objective Zero-Quota CV Truth (`compare_stl_to_concept` / `compare_stl_orientation_locked` + `compare_interior_relief` + `route_next_bottleneck`):**
   - On **asymmetric** props (hooks, crescents, staves, halberds, asymmetric helmets), ALWAYS lock orientation with `allow_mirror_x=False` (`compare_stl_orientation_locked` or `choose_nonmirrored_front_yaw`) so a `180°`-backwards export can NEVER silently flip and score identical IoU!
   - Silhouette IoU alone cannot catch backwards orientation, flat relief, jagged heightmap cliffs, or chiral grip corruption — ALWAYS check `cliff_area_pct <= 3.5%`, `composite_interior_score`, `cavity_ncc`, `edge_f1`, `relief_energy_ratio`, and `worst_band`!
   - Follow the 4-stage error hierarchy: **Stage 1 Macro Silhouette → Stage 2 Architecture/Voids → Stage 3 Secondary Relief & Interior Craft → Stage 4 Micro-Polish**.

### Stage 5 — Fail-Closed Dual-Tier Blind Judging & Disciplined Stopping
- **Never judge your own work inside the main thread with raw multi-photo reads, and never leak round numbers, prior scores, or code summaries to judges!**
- Compose a header-stripped, randomized blind sheet (`sess.compose_blind_ab(...)` or `sess.compose_blind_tournament(...)`, `strip_header_px`: `36` for `edge_audit4`, `44` for titled 2×2 grids, `0` for raw PNGs).
- Delegate visual critique/judging to isolated `research` subagents (`Model="flash"` AND `Model="pro"` for dual-tier sign-off) reading **only** that single blind sheet.
- Unshuffle and promote **strictly** via `sess.record_duel_decision(...)` (`decide_dual_tier` / `unshuffle_and_decide`):
  - Malformed/empty judge JSON, failed watertight QA, or unresolved Flash/Pro splits **FAIL CLOSED → `REVERT`**!
  - Never leave a reverted experiment's parameters as production defaults.
- **Honest Rubric Ceilings (Stop on Diminishing Returns):**
  - **DfAM / Mechanical / Optical `.3mf` Kits:** genuinely reach **`9.0–9.6 / 10`**.
  - **Single-STL Sculptural Clay (`<= 380k–750k` tris):** honestly plateaus around **`7.5–8.5 Pro` / `8.0–9.1 Flash`**. Stop once changes produce ties/splits instead of burning rounds chasing `9.8 Pro`.

### Stage 6 — Print-Ready Handoff, Long-Prop Structural Audit & Process Scorecard
- Mirror paired wearables (Left + Right), orient parts cleanly for zero/minimal supports on PEI, and pack multi-plate Bambu `.3mf` via `cd3d pack-3mf --audit` (**defaults to `0.20mm Standard @BBL P2S`** for large multi-plate props — stronger Z-layer adhesion & ~2× faster prints; reserve `quality="high_012"` for tiny jewelry/miniatures!) + mandatory `cd3d qa <file.3mf>` (`0` failures) + visual `read_file` sign-off on `*_PlateAudit_3D.jpg`.
- **Mandatory Long-Prop Structural Gate (`>= 600 mm` rifles, staffs, swords, spears, polearms):** Run `cd3d autolab long-prop-audit <file.3mf> --length <mm> --bore <mm>` (and `audit_assembled_long_prop(...)` in world space) until **0 failures** — enforces `>= 0.20 mm` layer height, role-tuned balance (`4w/15%` load-bearing spine, `5w/100%` solid non-Silk connectors/pegs, `3w/10%` lightweight cosmetic shells, `4w/0%` optical diffusers), `>= 1,000 mm³` peg socket wall engagement on BOTH halves, `0` part overlap, `>= 30 mm` 360° rod anchor depth, and catches nominal `1/2"` Schedule 40 PVC (`21.34 mm` OD) bore traps!
- Embed only the official Primary Armorer's Shield (`COSPLAY / DAD 3D`, `>= 20 mm`) via `dfam.maker_mark` / `apply_foundry_mark_to_flat_face` (never `CD3D`).
- Emit evolution strip (`sess.compose_evolution(...)`) and Process Meta-Grader Scorecard (`sess.grade(out_png=...)`) on Drive, and report results clearly in plain English with clickable `file:///` links.

---

## 2. Empirically Proven CAD Laws (V1–Phase 3 Meta-Audit)

### DO (`PROVEN_CORE`)
- **Lighting-Invariant `T_xy = gx * gy` Chirality Gate (`image_relief.py`):** Automatically preserves chiral spiral/helical wraps (`corr > -0.30`) with zero pineapple X-crosshatch while locking 100% bilateral symmetry on blades, crossguards, and pommels (`corr <= -0.58`).
- **Side-Profile Silhouette IoU Yaw Lock (`pipelines.py`):** On local RTX 3090 `Hunyuan3D-2mv` multi-view sculpts, ALWAYS compare left-facing orthographic Side-Profile IoU at `rot_z = 0°` vs `180°` (+35–45% landslide eliminating backwards-facing exports!).
- **Fast `remesh_iters = 0` Dense-Mesh Overlay (`hybrid_relief_fusion.py`):** Never run coarse edge-collapse isotropic remeshing on an already-dense `300k+` Hunyuan3D organic mesh (causes 8+ min hangs); use `remesh_iters = 0` with `front_only = True` strictly displacing front `-Y` vertices so flat PEI backs stay `0.000000 mm` untouched.
- **High-Res Detrended V8 for Flat Botanical/Sculpted Frames (`pipelines.py`, `photo_frame.py`):** Aspect-lock sight-window warp to exact `195:244` (`FrameSpec`), detrend low-frequency corner-vs-rail neural depth (`0.52`), use `1600 px` grid + `0.29 mm` front micro-remesh + detail-preserving bilateral filter (`sigma_s=0.58, sigma_n=0.16`). Empirically beats full-frame neural Hybrid (`7.3–7.9` vs `5.7/10`) with `0.07%` overhangs (`qa_pass: True`) in ~50s!
- **V8 Relief & Weapon Laws:** Pre-subdivide giant flats (`subdivide_to_size`), concentrate micro-tris via PyMeshLab `selectedonly=True`, reverse hole contours (`poly[::-1]`) before `mf.CrossSection` subtraction so internal voids stay open, chamfer pierced cutouts (`void_bevel_mm`), use quadratic distal blade taper + sleek `0.48 mm` half-edge thickness to eliminate clam-shell edge seams, and pair with SIGGRAPH bilateral face-normal fairing (`3/5, sigma_n=0.22–0.24`).
- **Hybrid Organic Rule (`organic_vault` + `local_3d_sculpt`):** Pure Python dominates hard-surface, stylized anime smooth lofts, armor, frames, and mechanisms. For skulls/creatures/organic anatomy, start from local RTX 3090 `Hunyuan3D-2mv` or `cd3d vault` CC0 donors, decimate to `<= 380k` tris, reinforce thin posterior walls, upgrade hero horns/teeth with `horn_forge` & `fang_forge`, and verify meaningful derivative modification (`cd3d vault check-modified`).
- **Float32 Vertex-Collision Nudger (`stl_io.py`):** Use `export_watertight_stl` / `export_binary_stl_from_manifold` for fast `0/0/0/1` closed manifolds without destructive hole-ripping.
- **Zero-Support Mechanics & Multi-Part Clamshell Kit Laws:**
  - `45°` conical PIP hinges (`0.40–0.44 mm` clearance), `45°` rear frame rabbets & keyhole roofs, `50°` ramped bayonet L-hooks, `1.64 mm` LED diffusers.
  - **Surface-Cliff Spike Audit (`core.audit_surface_spikes`):** Empirically calibrated sawtooth-cliff detector (`cliff_area_pct <= 3.5%` pass; `> 3.5%` fail-closed in `audit_prop_stl` & `AutoLabSession`). Smooth parametric CAD & clean Hy3D score `0.09%–0.65%`; spiky over-amplified V8 heightmaps score `6.4%–9.6%`.
  - **3D Minkowski Clearance Envelope (`core.minkowski_clearance_envelope`):** Use 15-shift axial + octant-diagonal dilation around moving parts (e.g., hanging hex rings inside bails) before boolean subtraction — guarantees `0.00000 mm³` clash even around sharp polygonal corners where analytic scaling kisses!
  - **Symmetric `Y = 0` Clamshell Split + Captive Seamless Ring + EDT Spots (`dfam.print_assembly`):** Split bilateral props on `Y = 0` so both halves lie dead-flat on PEI (`0` supports), trap a seamless closed moving ring inside the split bail, auto-locate safe interior pin & `>= 20 mm` `COSPLAY / DAD 3D` shield spots via `find_y0_interior_spots(..., exclude_x_band=...)`, and print horizontal-grain alignment pins via `lego_flat_hex_alignment_pin()` + `lego_hex_pin_socket_y()` (NEVER rotate `segs=6` hex cylinders by `30°` around Z — `segs=6` already has `±Y` flat faces so `rotate([90, 0, 0])` lays them dead-flat on `Z = 0`!).
  - **Tall Upright Staff/Shaft Stability Rule:** Keep upright cylindrical shaft segments at `H <= 4.35 × base_OD` (passes `plate_audit` `tip_ratio <= 4.5` with `0.0%` overhangs and zero brim/supports).
  - **Non-Mirrored Asymmetric Yaw Lock (`sculpt.local_3d_sculpt.choose_nonmirrored_front_yaw` & `compare_stl_orientation_locked`):** Strictly evaluate `allow_mirror_x=False` when checking `rot_z = 0°` vs `180°` on asymmetric props.

### AVOID (`RETIRE_OR_FIX`)
- **Blind global mirror-averaging** on concepts with spiral/helical grips (creates X-crosshatch).
- **Over-amplifying V8 2D heightmaps (`relief_depth_mm > 8.0 mm`) or forcing V8 onto smooth stylized anime cosplay props** (smooth cel-shaded crescents, ribbons, feathers, wings) — produces severe vertical raster cliff spikes hidden in wide thumbnails (`cliff_area_pct = 6.4%–9.6%`). Use analytical parametric spline lofts (`loft_rings_manifold`) instead!
- **Leaving `keep_largest_island=True` on multi-body / movable-part assembled STL exports** — silently drops disconnected moving parts like hanging rings (`export_watertight_stl` now emits a `RuntimeWarning` whenever dropped islands exceed `1%` volume).
- **Allowing `allow_mirror_x=True` when checking front-vs-back orientation on asymmetric props** — masks `180°` left-right flips with identical IoU scores.
- **Global Blender voxel-remesh on forged metalwork**, pre-sculpt QEM decimation, periodic "churro" bark, and flat horizontal print-in-place ceilings.
- **Measuring `relief_contrast` on titled 2×2 grid sheets** (always measure on clean `ortho_clay`).
- **Parallel lab Git pollution:** During concurrent labs, write ONLY inside `labs/active/<lab>/` and Drive; never edit `parts/__init__.py` or commit until consolidated `lab-graduation`.

---

## 3. Quick CLI & Python Entrypoints

### CLI (`cd3d autolab`)
```powershell
cd3d autolab blueprint concept.jpg --out blueprint.json --height 380
cd3d autolab build concept.jpg --domain weapon --out dagger.stl --render
cd3d autolab build front.jpg --side side.jpg --domain organic --out skull.stl --render
cd3d autolab build front.jpg --side side.jpg --back back.jpg --domain organic --backend tripo --allow-paid-tripo --out skull_tripo.stl --render
cd3d autolab tripo-balance
cd3d autolab build frame.jpg --domain photoframe --engine v8_relief --hardware-kit --out frame.stl --render
cd3d autolab terrain-compile ref.jpg --out terrain_bp.json
cd3d autolab build ref.jpg --domain terrain --archetype auto --weathering auto --out terrain.stl --render
cd3d autolab terrain-audit terrain.stl --bed a1_mini --balcony-z 76.2 --min-base 40
cd3d sculpt-industrial hull.stl --out hull_concrete.stl --preset fortified_ferrocrete --intensity 1.03
cd3d macro-audit model.stl --preset auto --out-dir ./macro_audit
cd3d autolab diff model.stl concept.jpg --render ortho_clay.png --out-dir ./audit
cd3d autolab blind concept.jpg --cand r1=r1_audit.jpg --cand r2=r2_audit.jpg --strip-header-px 36 --out blind.jpg
cd3d autolab grade experiment_ledger.jsonl --out scorecard.png
cd3d autolab long-prop-audit kit.3mf --length 1340 --bore 13.25 --rod-length 784
```

### Python Workbench (All Lazy-Loaded, ~95 ms Cold Import)
```python
from cosplaydad.cad import core, dfam, motifs, parts, sculpt
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    AutoLabSession,
    OrganicPipelineConfig,
    PhotoFramePipelineConfig,
    WeaponPipelineConfig,
    build_organic_from_concept,
    build_photoframe_from_concept,
    build_weapon_from_concept,
    compare_interior_relief,
    compare_stl_to_concept,
    compose_blind_ab_sheet,
    compose_blind_tournament_sheet,
    compose_evolution_strip,
    decide_dual_tier,
    extract_concept_blueprint,
    grade_process,
    render_audit_bundle,
    render_process_scorecard_image,
    route_next_bottleneck,
    unshuffle_and_decide,
)
# Role facades:
#   core   : gpu_lock, stl_io (export_watertight_stl, audit_prop_stl, audit_surface_spikes, audit_dfam_part), sheets, mesh_qa, mesh_filters, geom_utils (minkowski_clearance_envelope, loft_rings_manifold, ...), concept_mask
#   sculpt : image_relief, hybrid_relief_fusion, local_3d_sculpt (choose_nonmirrored_front_yaw, ...), tripo_sculpt, horn_forge, fang_forge, openvdb_stone_sculpt, industrial_surface_craft, organic_sculpt, ortho_sculpt, selective_finish, subd_sculpt, organic_vault
#   dfam   : photo_frame, audit_dfam_part, print_assembly (lego_flat_hex_alignment_pin, lego_hex_pin_socket_y, find_y0_interior_spots, ...), mechanisms, wearable_armor, canforge_primitives, industrial_surface_craft, pack_3mf, plate_audit, long_prop_audit, preprint_qa, maker_mark, mask_buckle
#   motifs : arcane_botanical, shields, v3_museum, dwarven_norse, gothic_stone_craft, weapon_gothic, staff_gothic, celtic_knotwork_weave, ...
```
