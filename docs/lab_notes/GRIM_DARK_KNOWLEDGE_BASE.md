# Grim Dark Tabletop Terrain Knowledge Base (Studio Index Pointer)

> **Storage Location (Single Source of Truth — Google Drive):** [`G:\My Drive\!cosplaydad3d\Grim Dark\README.md`](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/README.md)
>
> Per `AGENTS.md`, all heavy visual references (110+ MakerWorld captures, top-model contact sheets, open-license historical WW1/Gothic/Brutalist reference photos, CAD schematics, and concept plates) and full research playbooks live on Google Drive under `!cosplaydad3d\Grim Dark\`. This Git-tracked note provides quick CAD constants and pointers for `cosplaydad` / AutoLab terrain development.

---

## Quick Engineering Constants (All 4 Core Systems + Bambu Lab A1 Mini)

- **Exclusive Program Gate:** 100% programmatic CAD (`build123d` / `manifold3d` / `OpenSCAD`) or hand-sculpted Blender for **MakerWorld Exclusive** — **NEVER** upload raw AI/Tripo meshes to MakerWorld Exclusive (explicitly banned with point clawbacks). Zero third-party trademarks in titles, tags, filenames, or cover photos; use an original printed **32 mm Scale Dummy**.
- **A1 Mini Cap:** Every individual printable part **`<= 170 × 170 × 170 mm`** (zero supports, `<= 45°` overhangs, dead-flat `Z = 0`).
- **Master Modular Tile Grid:** **`6.0" × 6.0"` (`152.4 × 152.4 mm`)** — fits A1 Mini natively; `2×1` = `12"×6"` 40k ruin, `2×2` = `12"×12"` Trench Crusade / Necromunda macro-tile, `6×6` = `3'×3'`, `8×8` = `4'×4'`. Dual-socket base: **OpenLOCK v5.5** (free commercial license with logo/backlink) + **`6×2 mm` (`6.25 mm` pocket) magnets**.
- **Universal `3.0"` / `6.0"` Vertical Convergence:**
  - Single-story floor / Vantage / Trench Crusade Elevated / 40k 11th Ed Plunging Fire & `Solid` ground cutoff / OPR max climb: **`76.2 mm` (`3.00"`)**!
  - Double-stacked 2-story deck (40k 10th Ed Plunging Fire `+1 AP` & Kill Team Volkus L2 `Accurate 2`): **`152.4–156.0 mm` (`6.00"–6.14"`)**!
  - Optional 40k tall headroom riser: **`+38.1 mm` (`+1.50"` -> `114.3 mm` / `4.50"`)**.
- **Trench Spec:** Main clear width **`88 mm`** (clears `60 mm` giants, unjumpable `> 3"`), Comm width **`60 mm`** (jumpable), Bank **`60 mm`** (exact Gallowdark/Tomb World height) + **`14 mm`** parapet = **`74 mm` (`2.91" < 3.0"` Open Trench!)**, removable **`32 × 20 mm`** fire steps, **`70 × 115 mm`** assault bridges.
- **Ruins & Overhang Spec:** Upper balconies **`54 mm` (`2.13"`) dead-flat clear depth** (fits `50 mm` WTC v2.4 bases with ZERO illegal overhang); solid ground-floor walls (or snap-in removable shutters); thin **`1.8 mm` interlocking footprint mats** decoupled from 3D walls (`6"×4"`, `12"×6"`, `10"×5"`, `11.5"×7"` 4-quadrant split for A1 Mini, `11.5"×8"` mirrored triangles).
- **Objectives:** **`40.0 × 1.8 mm`** flat disc + **`5×2 mm` magnetic pop-off grimdark topper** so models can end moves on top.
- **Bambu Studio Profile Spec:** `0.20 mm` standard (`0.16 mm` hero), Matte PLA, `5–10%` Lightning infill (`10–15%` Gyroid for heavy load), `3–4` loops with **Contour Fuzzy Skin (`0.25 mm` point dist, `0.15 mm` thickness)** excluded from joints via Modifier Meshes! Clearances: dovetails `0.22–0.25 mm/side` (safe `0.25–0.30 mm`), hinges `0.28–0.35 mm` radial, `45°` lead-in chamfers on all connectors.

---

## Direct Links into Google Drive Knowledge Base
- [Master README](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/README.md)
- [IP & Copyright Playbook](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/01_IP_Copyright_Safe_Zone/IP_COPYRIGHT_TRADEMARK_PLAYBOOK.md) · [Safe vs. Banned CSV](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/01_IP_Copyright_Safe_Zone/SAFE_VS_BANNED_MATRIX.csv)
- [Unified Game Rules Master Spec](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/02_Game_Rules_And_Dimensions/GAME_RULES_MASTER_SPEC.md) · [40k 10th/11th Deep Dive](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/02_Game_Rules_And_Dimensions/WARHAMMER_40K_TERRAIN_DEEP_DIVE.md) · [Trench Crusade Deep Dive](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/02_Game_Rules_And_Dimensions/TRENCH_CRUSADE_TERRAIN_DEEP_DIVE.md) · [Kill Team & OPR Deep Dive](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/02_Game_Rules_And_Dimensions/KILL_TEAM_AND_OPR_DEEP_DIVE.md) · [Base Size Matrix CSV](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/02_Game_Rules_And_Dimensions/BASE_SIZE_AND_CLEARANCE_MATRIX.csv)
- [MakerWorld Creator Leaderboard](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/03_MakerWorld_Competitive_Intel/MAKERWORLD_CREATOR_LEADERBOARD.md) · [30-Model Catalog CSV](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/03_MakerWorld_Competitive_Intel/MAKERWORLD_MODELS_CATALOG.csv) · [Structural Systems Analysis](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/03_MakerWorld_Competitive_Intel/STRUCTURAL_SYSTEMS_ANALYSIS.md) · [Opportunity Gaps](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/03_MakerWorld_Competitive_Intel/MAKERWORLD_OPPORTUNITY_GAPS.md)
- [Visual Reference Index (110+ Assets)](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/04_Visual_Reference_Library/REFERENCE_INDEX.md)
- [Upgraded Pipeline Spec v2.0](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/05_Design_Blueprints_And_Next_Steps/UPGRADED_PIPELINE_SPEC_V2.md) · [10-Kit Product Roadmap](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/05_Design_Blueprints_And_Next_Steps/COSPLAYDAD3D_TERRAIN_PRODUCT_ROADMAP.md)
- [AutoLab Terrain 4-Kit Stress Test Post-Mortem](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/06_AutoLab_Test_Bench/TEST_BENCH_POSTMORTEM.md) · [Evolution Proof Sheet (R1 -> Final)](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/06_AutoLab_Test_Bench/EVOLUTION_PROOF_R1_TO_FINAL.jpg) · [Print-Ready Audited `.3mf` Plates](file:///G:/My%20Drive/!cosplaydad3d/Grim%20Dark/06_AutoLab_Test_Bench/07_Print_Ready_3MF_Plates/)

---

## Phase 2 Completed: Permanent AutoLab `--domain terrain` Engine
- **Core Modules:** `cosplaydad/cad/parts/terrain_forge.py` (programmatic `manifold3d` SDK), `cosplaydad/cad/terrain_audit.py` (watertight + DfAM + `0.5 mm/px` balcony inscribed-circle EDT w/ anti-cheat flat-contact gate + IP-safe metadata firewall), `cosplaydad/cad/pack_3mf.py` (`terrain_standard`, `terrain_brim`, `terrain_fuzzy_concrete`, `terrain_scatter_fine` presets), `cosplaydad/cad/render.py` (`terrain_clay` 3D diagonal framing preset), `cosplaydad/labs/autolab/{pipelines,cli}.py`.
- **CLI Entrypoints:**
  - `cd3d autolab build <ref.jpg> --domain terrain --archetype <two_storey_corner|tombstone_pack|single_storey_corners|scrap_substation|scale_dummy_32mm> --bed <a1_mini|standard> --out <out.stl> --render`
  - `cd3d autolab terrain-audit <model.stl> --bed <a1_mini|standard> --balcony-z 76.2 --min-base 40`
- **4-Kit Stress Test Final Dual-Tier Convergence:** `01_TwoStorey_Corner` **8.4 Pro / 8.8 Flash** (`PASS`, A1 Mini, `66.0 mm` balcony), `02_Tombstone_Pack` **8.9 Pro / 8.9 Flash** (`PASS`, 5 islands, `49.8 mm`), `03_SingleStorey_Corners` **8.2 Pro / 8.8 Flash** (`PASS`, 3 islands, `1.86%` overhang), `04_Scrap_Substation` **8.1 Pro / 8.8 Flash** (`PASS`, A1 Mini). All 5 `.3mf` plates passed `cd3d qa` with `0` failures and `0` IP violations.

---

## Phase 3 Permanent Standard: Path A Hybrid OpenVDB Sculpted Terrain (`cosplaydad.cad.sculpt.openvdb_stone_sculpt` + `gothic_stone_craft`)
Graduated from Cycle 8 Master Gothic Wall Lab (`w12`: `ov52 = 0.27%`, `0` wide bridges, `8.3` Overall / `6.6` 4× Macro blind Pro score — **BEATS OpenForge CutStone** Overall & 4× Macro, **BEATS OpenForge RoughStone** Overall & **TIES** 4× Macro). **ALL future Grim Dark stone terrain & FoldForge kits MUST use this 3-stream Path A Hybrid workflow instead of raw chamfered CAD bricks:**

1. **Stream 1A — Quarry Fieldstone Plinth (`preset="plinth_cobble"`, `voxel_size=0.20 mm`):**
   - Multi-size Lloyd-relaxed rounded quarry fieldstones (`build_organic_quarry_plinth_y`, strictly axis-aligned pre-VDB front planes -> zero oblique marching-cubes stair-stepping!) + 6-pass volume-preserving Taubin pre-pass (`0.52 / -0.50`) + Worley split-quarry rock cleavage.
2. **Stream 1B — Unified Cathedral Stonework & Shattered Ruin Breaches (`preset="masonry_and_crumble"`, `voxel_size=0.23–0.25 mm`):**
   - Route **ALL** thick stonework together (tight-edge varied ashlar `tight_edge=True`, exposed brick spalls, buttress quoins & weathering caps, water-table, radial arch voussoirs/sills/jambs, relieving arches, corbel cornice, coping, and **obliquely sheared broken ruin margins + multi-depth inner rubble cores** — NEVER 90° intact staircase blocks!).
   - Pass `trim_boxes` (`0.56×` architectural wear weight) so carved arches/cornices/caps unify cleanly with weathered ashlar without losing profile crispness; pass `protect_boxes` + `y_interior_clamp` to keep **100% of PIP living hinges, drop-lock corbels, flat floor decks, and shutter sockets** completely untouched (`0.0000 mm³` fold clash!).
   - Post-sculpt overhang relaxation (`<= 48.5°`) keeps `ov52 <= 1.0%` (`0` wide bridges `> 16 mm`) automatically.
3. **Stream 2 — Ultra-Fine Filigree & Weathered Wood (`manifold3d` + `ground_z0=False`):**
   - Keep ONLY ultra-thin filigree (`r <= 0.6 mm` mullions/colonnettes, shattered rose tracery, lancet niches) and bold-grained weathered oak plank shutters (`0.34 mm` vertical checks + iron rivets) in high-res parametric `manifold3d`. **ALWAYS pass `ground_z0=False`** on elevated trim sub-assemblies so they never shift down to `Z = 0`!
4. **Mandatory Dual-View Flat-Shaded Slicer-Truth Grading & Unlockable Supports:**
   - Always grade BOTH **Overall** AND **4× Zoomed-In Macro** renders with strict flat shading (zero smooth normals).
   - **NEVER** put `"enable_support": "0"` in per-object `.3mf` overrides — set it ONLY in `project_overrides` alongside Studio Easy-Peel Tree Support defaults (`tree_slim`, `1` wall, `0.30 mm` Z-gap) so Bambu Studio's Global Supports checkbox stays unlockable in 1 click!

---

## Phase 4 Permanent Standard: 2-Stream Industrial Surface Craft & Upcycled Container SDK (`cosplaydad.cad.parts.industrial_surface_craft` / `cd3d sculpt-industrial` + `canforge_primitives`)
Graduated from the `CanForge` 10-Piece Upcycled Terrain Suite (`10/10 PASS`, `mean_ov52 = 2.51%`, max `3.22%`, `853.8 g` PLA, 7-plate Bambu P2S `.3mf` `0` failures, verified at Overall + 4× Flat-Shaded Slicer-Truth Macro). Companion to Phase 3 Stone (`openvdb_stone_sculpt`) for **heavy industrial concrete, cast/welded steel bunkers, refineries, and upcycled household cylinder terrain**:

1. **Stream 1 — OpenVDB Industrial Substrate (`sculpt_industrial_openvdb` / `cd3d sculpt-industrial`, Blender 5.2 + NumPy):**
   - `board_formed_concrete` (`voxel_size=0.22–0.24 mm`, `intensity=0.98–1.05`, `target_tris=120_000–130_000`): `4.8 mm` horizontal timber formwork planks, mortar flash fins, aggregate tooth, trapped-air bug-holes, `TrimDynamic` chipped concrete corners, and small-arms spalls.
   - `cast_steel_armor` (`voxel_size=0.19–0.21 mm`, **`intensity=0.16–0.35`** refined rolled/cast steel or `0.55–0.70` heavy sand-cast): 4-pass Taubin anti-facet pre-pass + **sharp-edge silhouette guard** (keeps bevels and armor borders straight while texturing broad plates with high-freq metallic micro-pitting). Route structural meridian ribs and slender `<= 4 mm` Warren-truss V-struts into Stream 2!
   - Always pass `protect_cylinders` / `protect_z_bands` / `protect_boxes` around precision mating bores/decks, and carve final can bores + `Ø6.3 mm` magnet sockets AFTER Stream 1.
2. **Stream 2 — Crisp High-Res Forged Steel Hardware (Pure `manifold3d`, `28–72` segs, ZERO VDB blur):**
   - `build_washer_hex_bolt` (washer + chamfered hex nut + stud tip), `build_weld_bead_seam` / `build_weld_ring_xy` (swept continuous root fillet core + `>= 57%` overlapping flattened ripples — zero pearl gaps!), `build_checkerplate_annulus` / `build_checkerplate_rect` (paired 2-bar alternating `0°/90°` tread clusters with optional `with_backing_plate=True` flat steel base sheet preventing VDB bleed; pass `False` on narrow octagonal rims), `build_detailed_pressure_gauge` (36-seg bezel mounted proud of console face, 6 micro-screws, wide-open dial, subtle outer pips, bold raised hub + sweeping pointer needle), `build_hires_valve_wheel`, `build_hires_90deg_elbow_pipe` (`32×36`-seg), `build_hires_side_pipe_stub`, and `build_hires_bulkhead_door` (28-seg triple-knuckle hinges + 4-bolt louvered upper inspection panel).
3. **Verified Upcycled Household Container Standards (`canforge_primitives`):**
   - **Caliber-66 (`CAN66_BORE_R = 33.45`, `CAN66_RIB_TIP_R = 32.85`, 12 crush-ribs):** Fits US 12 oz Coke (`Ø66.04 × 122.7 mm`), EU 330 ml (`115.2 mm`), 16 oz Monster Energy / Tallboy (`157 mm`), and EU 500 ml (`168 mm`).
   - **Caliber-76 (`CAN76_BORE_R = 38.45`, `CAN76_RIB_TIP_R = 37.85`, 12 crush-ribs):** Fits US/EU Pringles tubes (`Ø76.0 mm`) AND `#300` 15 oz / 400 g soup/bean tins (`Ø76.2 mm`).
   - Includes universal magnetic `CanLock` bridge/pipe docking ports (`build_canlock_dock_port`), support-free rectangular stanchion guardrails (`build_industrial_stanchion_guardrail`), `20`-step smooth Gothic arches (`build_pointed_arch_cutter_x`), split-collar clamps, hold-down anchor cleats, vaulted cap bore cutters, and 3-hoop safety-cage industrial ladders.
