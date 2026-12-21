# Non-Tripo Programmatic Cosplay Staff & Filigree Pipeline Playbook

> **Purpose:** Complete, repeatable engineering method for turning **any** 2D hero concept image of an ornate fantasy staff, lantern sleeve, or armor band into **museum-grade (`9.0+/10`), watertight (`open=0, nm=0, islands=1`), zero-Tripo, FDM-printable `.stl` / `.3mf` assemblies** using pure analytical `manifold3d` + `numpy` CAD and our Dual-Audit visual refinement loop.
>
> **Core Code Engines:**
> - **Cap & Collar Engine:** [`scripts/cap_primitives_lib.py`](file:///c:/P/CosplayDad3D/scripts/cap_primitives_lib.py) + [`NON_TRIPO_CAP_DESIGN_PLAYBOOK.md`](file:///c:/P/CosplayDad3D/NON_TRIPO_CAP_DESIGN_PLAYBOOK.md)
> - **Openwork Filigree Engine:** [`scripts/filigree_primitives_lib.py`](file:///c:/P/CosplayDad3D/scripts/filigree_primitives_lib.py) + [`scripts/build_flat_filigree_studies.py`](file:///c:/P/CosplayDad3D/scripts/build_flat_filigree_studies.py)
> - **Phase 3 `360°` Cylinder Wrapper & `MW_42` Assembler:** [`scripts/build_mw42_wrapped_staff_sections.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_wrapped_staff_sections.py)
> - **Proven Cap Studies (7 Locked at `9.0–9.5 / 10`):** [`scripts/build_flat_cap_studies.py`](file:///c:/P/CosplayDad3D/scripts/build_flat_cap_studies.py) & [`scripts/build_flat_cap_studies_batch2.py`](file:///c:/P/CosplayDad3D/scripts/build_flat_cap_studies_batch2.py)

---

## 1. The Master 6-Stage Non-Tripo Pipeline (Concept → Flat Proof → `360°` Cylinder Wrap)

Instead of feeding an entire staff cylinder into an AI 3D mesh generator (which produces 90 MB melted blobs, fused filigree holes, non-manifold webs, and sloppy tolerances), we **decompose the shaft into modular flat unwrapped bands**, prove and visually audit each band flat until it hits **`>= 8.9 / 10` ("fuck that is cool")**, and then **mathematically wrap** the locked flat geometry `360°` onto exact standardized `MW_42` cylindrical sleeves.

```mermaid
flowchart TD
    S1["1. Hero Concept Render (2D)<br/>Generate staff section or band target image"] --> S2["2. Decompose Into Flat Modular Bands<br/>Top Cap (36mm) + Openwork Filigree (100mm) + Bottom Cap (36mm)<br/>All share exact TILE_W = 160.0 mm (Ø50.93 mm circumference)"]
    S2 --> S3["3. Blueprint Extraction & Tiering<br/>Grade reference, pick integer repeat count N,<br/>map Tier 1 / Tier 2 / Tier 3 relief heights"]
    S3 --> S4["4. Analytical manifold3d STL Build<br/>cap_primitives_lib.py or filigree_primitives_lib.py<br/>Assert open=0, nm=0, islands=1, flat Z=0 back"]
    S4 --> S5["5. RTX 3090 OPTIX Cycles Render<br/>Backlit Amber Bronze + Honest Matte Clay + 3/4 Raking Macro"]
    S5 --> S6["6. Dual Visual Audit Loop<br/>Fast Hydrogen Triage + Isolated Full-Res Macro Subagent"]
    S6 -->|"Score < 8.9 or ANY macro bug"| S4
    S6 -->|"LOCKED >= 8.9 / 10"| S7["7. Phase 3: Seamless 360° Cylinder Wrap<br/>with_side_stiles=False -> wrap onto MW_42 sleeve<br/>+ Permanent Spider A & Car-Trunk Bayonet Socket"]
```

### Universal Dimensional Harmony (`MW_42` Modular LED Staff System)
Every piece in the ecosystem is engineered on one unified mathematical grid so **any Cap mixes and matches seamlessly with any Openwork Filigree**:

| Layer / Component | Flat Unwrapped Footprint | Wrapped Cylinder Geometry | Integer Periodicity `N` | Backplane |
| :--- | :--- | :--- | :--- | :--- |
| **Top Cap Collar** | `160.0 × 36.0 × ~6–8 mm` | `Ø50.93 mm` outer base (`160 / π`) | `N ∈ {4, 5, 6, 8, 10, 12}` | Solid `Z = 0` backing |
| **Openwork Filigree Window** | `160.0 × 100.0 × 5.2–6.4 mm` | `Ø50.93 mm` pierced LED cage | `N ∈ {1, 2, 3, 4}` (`160, 80, 53.33, 40 mm`) | Flat `Z = 0` pierced back (`35–54%` glow) |
| **Bottom Cap Collar** | `160.0 × 36.0 × ~6–8 mm` | `Ø50.93 mm` outer base (mirrored) | `N ∈ {4, 5, 6, 8, 10, 12}` | Solid `Z = 0` backing |
| **Complete Staff Section** | **`160.0 × 172.0 mm` flat kit** | **Exact `200.0 mm` `MW_42` cylinder (`Ø61.7–64.2 mm`)** | Seamless `360°` periodic tiling | Fits `183 mm` `Core_01` `1.64 mm` diffuser + dual `12 mm` keyed sockets |

---

## 2. How to Decompose Any Hero Staff Render Into Flat Blueprints

Whenever you start from a 2D concept render of a full glowing staff section (such as `#02 R2 Armored Vine` or a fresh Gemini concept):

1. **Slice Vertically Into Bands:**
   - **Band A (Caps / Collars):** Anything solid and circumferential at the top and bottom (`~18–22%` of sleeve height each → `36.0 mm`). Identify the 3 vertical sub-tiers (Top Crown Molding → Recessed Hero Frieze → Lower Skirt/Plinth) using [`NON_TRIPO_CAP_DESIGN_PLAYBOOK.md`](file:///c:/P/CosplayDad3D/NON_TRIPO_CAP_DESIGN_PLAYBOOK.md).
   - **Band B (Openwork Filigree Cage):** The central pierced window (`~58%` of sleeve height → `100.0 mm`) where internal warm amber LED light glows through.
2. **Identify the Structural Skeleton & Integer Repeat Count (`N`):**
   - Look at the front half (`180°`) of the cylindrical render — whatever repeats `1.5×` or `2×` across the visible front face corresponds to **`N = 3` (`53.33 mm` bay)** or **`N = 4` (`40.0 mm` bay)** around the full `360°` (`160.0 mm`) circumference.
   - Asymmetric organic vines (`Fil01`) work best at **`N = 1` (`160.0 mm` full-wrap phase-shifted double/triple boughs)** so the eye never detects stiff repetitive mirror diamonds!
3. **Separate Relief Into 3 Strict Height Tiers (Zero Flat Laser-Cut Stencils!):**
   - **Tier 1 (`4.8–6.4 mm` proud):** Primary structural load-bearing frame (rails, primary braided ropes, outer gothic arches, main bark boughs, primary armillary hoops, cushion clasps, star bosses).
   - **Tier 2 (`3.4–3.8 mm` proud):** Secondary carved architectural scrollwork, rose-window spokes, interwoven Celtic ribbons, calligraphic S-scrolls, inner orbital rings.
   - **Tier 3 (`2.5–2.9 mm` proud):** Recessed delicate botanical leaves, gothic cusps, briar thorns, pierced quatrefoil foils, batwing webbing.
   - **Why 3 tiers matter:** When printed flat on `Z = 0` and backlit by LEDs, raking light catches Tier 1 in bright burnished bronze while Tiers 2 and 3 step gracefully back into rich shadow — giving true lost-wax foundry depth!

---

## 3. The 7 Hard-Won Laws of Programmatic Openwork Filigree (`filigree_primitives_lib.py`)

Iterative macro visual audits across 7 distinct filigree families (`V1 → V7`) uncovered seven non-obvious CAD laws that are now **permanently baked into [`filigree_primitives_lib.py`](file:///c:/P/CosplayDad3D/scripts/filigree_primitives_lib.py)**:

1. **Flat `Z = 0` Backplane + Zero Coplanar `Z = 0` Booleans:**
   - Every rail, sweep, and boss MUST extend cleanly below `Z = 0` (`z_bot = -0.32` to `-0.45 mm`) before `clip_openwork_panel` slices the union cleanly at `Z = 0.0`.
   - **Never let curved/helical tubes graze `Z = 0`!** For 3D helical braided ropes (`build_flatbacked_3strand_rope_bar`), keep all 3 helical strands strictly above **`Z >= +0.45 mm`** seated on a clean vertical-walled flat-backed `rope_core` (`z_bot = -0.36`). Grazing helices trigger `manifold3d` `Z = 0` 2D triangulation folds that block 60–90% of LED backlight!
2. **Absolute `height_z` Convention (Zero Volcano Smokestacks):**
   - `sweep_openwork_bar()` MUST treat `height_z` strictly as **absolute Z above `Z = 0`**, NEVER `z_bot + height_z`. Elevating a clasp bezel (`z_bot = 4.8`) with a relative height accidentally stacks it to `8.9 mm` like a smokestack chimney.
3. **Zero Hairpin Reversals & Zero Folded Pointed Arch Apexes (`build_pointed_openwork_arch`):**
   - **NEVER** sweep `np.vstack([left_arch, right_arch])` across a sharp pointed Gothic apex or `180°` trefoil cusp in a single `sweep_openwork_bar` call! The normal flips backward and creates a self-intersecting Mobius fold that flips `manifold3d`'s `Z = 0` winding parity and spawns solid dark web sheets across neighboring open bays (`Fil06` V3 bug).
   - **Always** sweep each smooth convex segment independently and miter-clip pointed Gothic arches cleanly on `x = xc` (`build_pointed_openwork_arch`)!
4. **True Over/Under Z-Clearance on Interlaced Weaves (`ΔZ >= 1.85 mm`):**
   - On multi-rib grooved Celtic straps (`triple_celtic`), grooves span `0.64 * hz` to `1.00 * hz`. At every single crossing, phase-lock the strands so **`Z_over >= 5.20 mm`** (groove floor `3.33 mm`) and **`Z_under <= 3.18 mm`** (`ΔZ >= 2.0 mm`!). That puts the under-ribbon's top face **completely below** the over-ribbon's groove floor — zero shredded bowtie intersections!
5. **Pyramidal Knife-Point Tapering on Thorns, Talons & Crescent Horns (Never Flat Rectangular End Caps!):**
   - Sweeping a horn or cusp with `cap_round_ends=False` while keeping `tip_z = 2.2 mm` leaves a `2.2 mm` tall blunt chopped vertical rectangle (`Fil05` V4/V5).
   - `build_sharp_batwing_cusp()` tapers **BOTH** `half_w → 0.14–0.16 mm` AND dorsal ridge `height_z → 0.65–0.75 mm`, creating razor-sharp pyramidal dragon talons and rose-briar thorns. And ALWAYS verify mathematically that the fat root starts **buried inside** its parent arch/rib!
6. **Organic Vine Asymmetry (`+118°` Phase Shift, Never Mirror `<X> <X>` Diamonds!):**
   - Mirroring `y = 50 ± A sin(θ)` creates rigid symmetric football/kite diamonds (`Fil01` V4/V5). Offsetting primary organic vines by **`~115°–125°` phase shift** plus a lighter 3rd undulating river vine, peeling calligraphic clothoid tendrils (`build_scroll_volute_bar`, ZERO cylindrical drumstick tip knobs!) tangentially off the exact curve derivative, and angling lanceolate botanical leaves **`25°–34°` forward along the direction of growth** produces unmistakably hand-forged Rivendell ironwork.
7. **Explicit Aperture Clearing & Toggleable Side Stiles:**
   - For framed pierced portals (Celtic octagons, oculi), boolean-subtract an explicit `clear_prism` from the knotwork BEFORE unioning the beveled portal frame so zero stray bars ever cross open windows.
   - Pass `with_side_stiles=True` (`height_z = z_top - 0.08` to prevent corner coplanar `nm` edges!) for clean gallery-framed flat test prints, and toggle **`with_side_stiles=False`** when wrapping `360°` onto a seamless staff cylinder!

---

## 4. The Dual-Audit Visual QA Loop (Why Hydrogen Alone Is Never Enough)

Every build runs through a **two-layer automated visual critique loop** while keeping **zero raw image bloat** in the main conversation thread:

| Audit Layer | Tool / Agent | Resolution & Scope | What It Catches Best | Blind Spots |
| :--- | :--- | :--- | :--- | :--- |
| **Layer 1: Fast Triage** | `gemini-4-hydrogen` on 1-to-1 proof sheet (`1280 px`) | Downscaled side-by-side overview of all 7 models | Overall silhouette fidelity, gross light/dark balance, major broken dark skins | Misses sub-2mm macro bugs (blunt peg tips, horn tabs, subtle ridge shredding, small star pokes) |
| **Layer 2: Ruthless Macro Audit** | Isolated `research` subagent (`Model="flash"`) inspecting full-res `1400×1460` Backlit/Clay + `1400×960` 3/4 Raking Macro PNGs | Full 100% pixel inspection against cropped target references | Every macro CAD sin: volcano clasps, pinecone spikes, chord faceting, `D`-ring crescent chords, backwards cusp roots, `###` U-bend shreds | Takes ~25–35s per audit pass — worth every second! |

**Hard Lock Gate:** No panel is locked until it passes BOTH:
1. **CAD QA Gate:** `open_edges == 0`, `nonmanifold_edges == 0`, `islands == 1 (raw == 1)`, clean flat `Z = 0` backplane, balanced backlit glow (`34–54%`), AND
2. **Full-Res Macro Visual Audit:** **`>= 8.9 / 10`** honest score with zero macro artifacts.

---

## 5. Proven Component Library Inventory (14 Locked Non-Tripo Designs!)

### A. Locked Flat Caps (`160.0 × 36.0 mm` — `7 / 7` Locked at `9.0 – 9.5 / 10`)
1. `Cap01` — **Elven Scroll & 3-Strand Plait** (`9.0 / 10`)
2. `Cap02` — **Gothic Crowned Fleur & Ogee Cusp** (`9.5 / 10`)
3. `Cap03` — **Braided Plait & Beaded Quatrefoil** (`9.5 / 10`)
4. `Cap04` — **Celtic Guilloché & Octagonal Cabochon** (`9.3 / 10`)
5. `Cap05` — **Draconic Shingled Scale & Fang Crown** (`9.1 / 10`)
6. `Cap06` — **Cathedral Colonnette & Rose Arcade** (`9.1 / 10`)
7. `Cap07` — **Celestial Astrolabe & Spiral Gadroon** (`9.3 / 10`)

### B. Locked Flat Openwork Filigrees (`160.0 × 100.0 mm` — `7 / 7` Locked at `8.9 – 9.3 / 10`)
1. `Fil01` — **Armored Elven Briar Vine** (`8.9 / 10` | `53.9%` glow | `13.3 g` PLA)
2. `Fil02` — **Dragon-Flame Fleur-de-Lis** (`9.0 / 10` | `43.3%` glow | `17.2 g` PLA)
3. `Fil03` — **Braided Rope 3-Tier Lattice** (`9.0 / 10` | `39.6%` glow | `18.0 g` PLA)
4. `Fil04` — **Celtic Knotwork & Octagonal Portals** (`8.9 / 10` | `41.0%` glow | `19.0 g` PLA)
5. `Fil05` — **Draconic Claw & Keeled Spine** (`9.1 / 10` | `34.6%` glow | `20.4 g` PLA)
6. `Fil06` — **Cathedral 8-Petal Rose & Ogee Tracery** (`9.1 / 10` | `48.5%` glow | `15.9 g` PLA)
7. `Fil07` — **Celestial Astrolabe Armillary** (`9.3 / 10` | `47.5%` glow | `15.5 g` PLA)

---

## 6. Phase 3 — PROVEN & SHIPPED: Seamless `360°` Cylinder Wrapping (`MW_42` Staff Assembly)

> **Engine:** [`scripts/build_mw42_wrapped_staff_sections.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_wrapped_staff_sections.py) — **7 / 7 Wrapped `MW_42` Staff Cylinders LOCKED (`8.9–9.4 / 10`, avg `9.16 / 10`)**, `open=0, nm=0, deg=0, flip=0, islands=1`, and verified **`0.00 mm³` collision** against live `Core_01` (`1.64 mm` Diffuser), `Core_03` (`Permanent Spider A`), and `Core_04A` (`Car-Trunk Bayonet Male`) STLs!

Turning any locked flat Cap (`160 × 36–46.5 mm`) and locked flat Openwork Filigree (`160 × 100 mm`) into a print-ready `MW_42` `200.0 mm` modular cylinder follows **six proven cylindrical CAD laws**:

1. **Unclipped Periodic Source Solids (`clip=False`, `with_side_stiles=False`):**
   - Pass `clip=False` on flat Cap builders and `with_side_stiles=False` on flat Filigree builders so the periodic geometry extends cleanly across `x = 0` and `x = 160.0` before slicing & wrapping.
   - Always apply `z_box_bot = -0.50` on Caps so no backplate face sits coplanar on `Z = 0`.
2. **Exact Analytical Cylindrical Warp (`manifold3d.refine_to_length` + `warp_batch`):**
   - Subdivide edges to `<= 2.0–3.2 mm` (`cap_simplify_tol <= 0.025`, `0.0` on fine beadwork like `Cap07` so beads never pinch).
   - Mirror flipped caps via orientation-preserving `m.mirror([0, 1, 0]).translate([0, y0 + y1, 0])` **BEFORE** warping so Jacobian handedness stays strictly `det(J) = +1`.
   - Wrap `160 × 100 mm` filigrees at **`R_fil_zero = 23.60 mm`** (`R_show ≈ 27.4 mm`, circumference `172.2 mm = 1.076×`) across **`Z = 41..159 mm`** (`115–122 mm` tall) — keeping every Cathedral Rose Window, Astrolabe Ring, Crescent Moon, and Octagonal Portal **dead-circular (`1.06–1.08:1`)** on the real cylinder!
3. **Zero-Coplanar `4:1` Non-45° Periodic Stitch (`_manifold_float32_nm_count`):**
   - Naive `θ = 180°` face-to-face cuts or `r_eps = 0.004 mm` offsets collapse into `float32` non-manifold seam slivers (`nm = 6..360`).
   - Instead, automatically select an off-axis stitch cut `(x_cut, ov = 0.38)` with a `4:1` non-45° radial/axial micro-step (`r_eps ≈ 0.045–0.058 mm`, `z_eps ≈ ±0.011–0.017 mm`) verified in memory via `_manifold_float32_nm_count`, plus keep `r_sleeve_out = 28.15 mm` offset from Cap floor `z_bg` (`~28.55 mm`) so zero sleeve/cap skins sit coplanar.
   - Run `unpinch_stl_kissing_edges` + `PyMeshLab` `meshing_close_holes(30)` + NumPy null-sliver filter on any residual micro-pinches → **7 / 7 guaranteed `open=0, nm=0, deg=0, flip=0, isl=1`**.
4. **Support-Free `45°` Outward Top-Cap Corbel & Open-Silhouette Backlighting:**
   - Every internal structural sleeve transitions outward via a `45°` support-free corbel into the top cap (`Z = 155..195 mm`), printing **100% upright with ZERO supports** in Bambu Studio.
   - For open-toothed caps like **`Cap05` (Draconic Halberd Battle-Coronet)**, stop the solid inner sleeve at the solid scale band (`36.5 / 163.5 mm`) with `flip_bot=False, flip_top=True` so the halberd spears project cleanly over the glowing amber diffuser (`9.3 / 10` showstopper).
5. **Tall Cylinder Climbing Vines Must Be Parameterized Vertically as `x(y)`:**
   - Wrapping a horizontal `y(x)` sine-wave vine onto a `120 mm` tall window stretches diagonal segments into steep straight `\/` struts that open big blank `∇` glare triangles (`V3.1` `Shaft 01` bug).
   - Parameterizing `N = 3` periodic climbing helical S-vines vertically as **`x(y)`** (`build_fil01_cylinder_elven_briar_vine` — `1.12` horizontal sway cycles + 2 horizontal mid-waves + 24 spirals + 30 leaves + 18 thorns) produces lush `#02 R2 Armored Vine` coverage on every `120°` face (`9.0 / 10`).
6. **Standardized `MW_42` Internal Architecture & Live Collision Proof:**
   - Every wrapped shaft carves `staff_kit.build_standard_shaft_bore_and_sockets_cutter(segs=160)`: exact **`SHAFT_H = 200.00 mm`**, **`Ø48.00 mm` bore**, and dual **`Ø51.60 × 12.00 mm` 4-keyway sockets (`KEY_W = 5.20, KEY_R = 27.10`)** with `45°` self-supporting ramps.
   - All 7 wrapped shafts drop directly onto ALL 8 existing `MW_42` Universal Core & Connector STLs (`Core_01` `1.64 mm` Diffuser, `Core_02A/B` LED Cores, `Core_03` Permanent Spider A, `Core_04A/B` Car-Trunk Bayonet Male/Female, `Core_05` ESP32+Battery Cradle, `Core_06` Head/Finale Adapter) with **`0.00 mm³` collision**.
   - **Render Camera Note:** When rendering wide multi-shaft lineups or tall stacked cutaways (`Y <= -1000 mm`) in headless Blender, ALWAYS set **`camera.clip_end = 5000.0`** (Blender defaults to `1000.0 mm`, which silently clips distant assemblies!).

### C. Locked Phase 3 Wrapped `MW_42` Staff Cylinders (`Ø61.7–64.2 × 200.0 mm` — `7 / 7` Locked at `8.9 – 9.4 / 10`, Avg `9.16 / 10`)
1. `MW42_V3_Shaft_01` — **Armored Elven Briar Vine** (`9.0 / 10` | `509,812 tris` | `116.0 g` PLA)
2. `MW42_V3_Shaft_02` — **Dragon-Flame Fleur-de-Lis** (`9.2 / 10` | `414,450 tris` | `120.7 g` PLA)
3. `MW42_V3_Shaft_03` — **Braided Rope 3-Tier Lattice** (`9.4 / 10` — Pack Champion! | `422,816 tris` | `125.5 g` PLA)
4. `MW42_V3_Shaft_04` — **Celtic Knotwork & Octagonal Portals** (`9.1 / 10` | `328,416 tris` | `131.9 g` PLA)
5. `MW42_V3_Shaft_05` — **Draconic Claw & Scale Coronet** (`9.3 / 10` | `461,046 tris` | `131.0 g` PLA)
6. `MW42_V3_Shaft_06` — **Cathedral Rose & Ogee Tracery** (`9.2 / 10` | `419,422 tris` | `123.2 g` PLA)
7. `MW42_V3_Shaft_07` — **Celestial Astrolabe Armillary** (`8.9 / 10` | `845,858 tris` | `115.3 g` PLA)

---

## 7. V4 Production Standard (`250 mm` Tall, Sleek `23 mm` Turned Half-Collars, Armored Filigree)

> **Proven Hero Prototype (`9.4 / 10` LOCKED):** [`scripts/build_mw42_v4_armored_250mm_proto.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v4_armored_250mm_proto.py) — `MW42_V4_Proto_Braided_Rope_Armored_250mm.stl` (`437,772 tris`, `Ø63.8 × 250.0 mm`, `131.7 g` PLA Tough, `open=0, nm=0, deg=0, flip=0, isl=1`, `0.00 mm³` collision across all 5 live hardware checks!).

Real-world stacked inspection of V3 (`200 mm`) revealed 4 decisive upgrades that now define the **V4 `MW_42` Production Standard**:

1. **Full Bambu Z-Volume Utilization (`SHAFT_H = 250.0 mm`, `DIFFUSER_H / LED_CORE_H = 233.0 mm`):**
   - Prints 100% upright with ZERO supports inside the `256 mm` Bambu build envelope (`6 mm` gantry margin).
   - **5 sections** build a full `~5.5–6 ft` staff (**1 fewer print & 1 fewer joint**) while still splitting into `<= 22 in` (`500–550 mm`) car-trunk takedown segments via `Core_04A/B` Bayonets!
   - Reuses ALL existing `MW_42` `12 mm` socket hardware (`Core_03` Spider A, `Core_04A/B` Bayonets, `Core_05` ESP32 Cradle, `Core_06` Head Adapter) unchanged — only `Core_01` Diffuser & `Core_02` LED Core stretch to `233.0 mm`.
2. **Sleek `23.0 mm` Revolved Half-Cap Collars (`46 mm` Stacked Joint vs. Old `86 mm` Dead-Band):**
   - Eliminate wasted `5 mm` bare ferrules (`1.6 mm` `45°` V-seam chamfer directly at `Z = 0` and `Z = 250`).
   - **Revolve all smooth turned collar moldings directly via `revolve_rz(..., segs=160)`** (with the `<= 44°` support-free top internal corbel built right into the revolved solid!) and wrap **ONLY** the sculpted 3D relief ring (braided plait, scales, beads) at `max_edge <= 1.6 mm` — guaranteeing **zero vertical polygon faceting and zero `10:30` shading seams**!
   - When two `250 mm` sections stack, their two `23 mm` half-collars pair into a tight **`46 mm` (`1.8 in`) symmetric forged coupling**, expanding the glowing light window from `114 mm` (`57%`) → **`204 mm` (`81.6%`!)** (`4.43 : 1` window-to-joint flow!).
3. **Armored Exoskeleton + Open-Center Interior Scrollwork (`min_xsec >= 210–280 mm²`, `43–49%` Geo Open):**
   - Let heavy continuous load-bearing structural ribs (`6.6–7.0 mm` wide × `5.8–6.9 mm` radial wall depth, `>= 28°` steep overhang from vertical → `0` supports!) carry 100% of gripping, leaning, and bayonet-twisting loads (`min_xsec = 210.8 mm²`, `avg_xsec = 317.2 mm²` vs. V3's weak `61–127 mm²`).
   - Keep diamond/window centers **open luminous amber** (zero crosshair/bullseye grates!) framed by clean `2.8–3.5 mm` sculpted volutes and smooth collar bands — hitting **`~45–49%` geometric open area**, which renders with warm LED bloom at the Goldilocks **`~58–65%` perceived amber glow**!
   - Never place boxy square clasp pads colliding with rounded collar bezels (`y = 3 / 203`) — sweep heavy ribs cleanly straight into the turned collar bezel (ZERO triangular shading wings!).
4. **`MW_01` "Living Bronze" Dynamic Width & 3D Height Relief Law (Proven in V4.3 A/B Lab — `9.6 / 10` Champion!):**
   - **Engine:** [`scripts/build_mw42_v43_ab_living_bronze.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v43_ab_living_bronze.py)
   - **Never pass a flat scalar `height_z` or narrow `1.2×` width range on interior scrollwork!** Flat uniform bars read like bent wire.
   - **Coupled `(half_w(t), height_z(t))` Sculptural Wave (`_living_bronze_wave`):** Every hero scroll MUST sweep with **`>= 3.2:1` calligraphic width swell** (`~2.5 mm` crisp root tucked *under* a proud `6.05 mm` domed clasp → **`5.4–5.8 mm` wide sculpted shoulder belly** → **`1.5–1.6 mm` tight curl eye** finished with a raised forged jewel bud) **AND a `2.7–3.0 mm` 3D radial Z-surge** (`3.85 mm` → **`5.90 mm` gleaming `forged_gothic` dorsal ridge crest** → **`2.90 mm` shadowed curl eye**), accented with tangential razor-tapered acanthus flame-spurs (`build_sharp_batwing_cusp`) and 3D faceted Gothic spear-blades (`build_sculpted_fleur_blade_3d`)!
   - **A/B Structural Exoskeleton Law (Taut Cage + Wild Interior Beats Bowed Cage!):** Head-to-head A/B visual testing proved **`Option B` (`9.6 / 10` — taut straight architectural armored braids + enlarged `MW_01` living-bronze interior, `41.9%` geo open, `avg_xsec = 385 mm²`)** cleanly beats **`Option A` (`8.7 / 10` — ogee-bowed swelling braids)** because bowing the outer load truss pinches diamonds into hourglasses and risks boolean grazing against upper scroll shoulders, whereas a crisp taut outer armor cage lets the wild 3D living-bronze interior sing cleanly!
5. **V4.4 Full 7-Pack Production Laws (`scripts/build_mw42_v4_living_bronze_7pack.py` — ALL `7 / 7` LOCKED!):**
   - **Never Pass `center_xy=True` After Carving Cylindrical Sockets:** Asymmetric relief bands slightly shift bounding-box centroids (`~0.4 mm`), which shifts `Ø51.6 mm` sockets off `(0, 0)` and causes false `~63 mm³` connector collisions (`Style 07` catch!). Always use `qa.ground_manifold(..., center_xy=False)`.
   - **Zero-Zipper Cylindrical Wrapping & Blender Shading:** Use `r_fil_zero = 23.88` (so `R_bore = 24.00` trims strictly through vertical `90°` lower skirts, never sloped bevels), build twin-rail Celtic straps as two solid parallel raised rails on a clean beveled base (never concave trough sweeps!), modulate armored dorsal scale scutes directly into the unbroken spine array (zero overlapping boolean slivers!), and ALWAYS apply **`EdgeSplit(38°)` BEFORE `WeightedNormal`** in Blender Cycles so hard gothic bevels stay razor-sharp while turned collars and arches stay glass-smooth!
   - **Arrow-Key Flipbook Gallery Rule:** Always export all final numbered renders (`00A..07B`) into ONE flat folder (`00_ALL_V4_RENDERS_FLIPBOOK/`) so Kevin can open image #1 and tap Left/Right arrow to inspect the entire pack without subfolder hunting!

---

## 8. V5 Next-Level Skunkworks Lab (`R1 → R2 → R3` — Shattering the V4.4 Ceiling at `9.8 / 10`!)

> **Lab Engine Scripts:**
> - Round 1 Prototypes (7 distinct missing techniques): [`scripts/build_mw42_v5_nextlevel_lab.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v5_nextlevel_lab.py)
> - Round 2 Breakthroughs (+ Bonus Tech 08 APEX Fusion): [`scripts/build_mw42_v5_round2_breakthroughs.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v5_round2_breakthroughs.py)
> - Round 3 Museum Masterpieces (`9.4–9.8 / 10` Locked Finalists): [`scripts/build_mw42_v5_round3_masterpieces.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v5_round3_masterpieces.py)
> - **All R1 / R2 / R3 STLs + Side-by-Side Evolution Flipbook (`Pictures\`):** `05_Final_STL_Under500k/V5_NextLevel_Techniques_Lab/`

### A. What Was Missing in V4.4 — Empirical 7-Technique (+ Apex Fusion) Scorecard

Every single V4.4 staff (as stunning as it is) still shared a cylindrical `Ø63 mm` outer boundary and single-layer wrapped lattice. In V5 Lab we tested **7 genuinely new algorithmic CAD techniques** + **1 Apex 4-Tech Fusion** across 3 AI-critiqued rounds (`R1 → R2 → R3`, all `250.00 mm`, `open=0, nm=0, isl=1`, `0.0000 mm³` collision across all 5 `MW_42` cores & connectors, `0` supports upright!):

| Technique | R1 Score | R2 Score | R3 Final | Biggest Takeaway for Future Models |
| :--- | :---: | :---: | :---: | :--- |
| **Tech 08 APEX — The Sovereign Relic** *(04 + 01 + 07 + 03 Harmonized!)* | *—* | `8.8` | **`9.8 / 10`** | **Flagship King (`Ø81.2 mm`, `195 g`).** Fusing architectural buttresses + recessed parallax roses + pierced buttress webs + royal beaded shield waist creates true Weta / Elden Ring collector-prop presence! |
| **Tech 04 — Double-Cathedral Flying Buttresses** | `6.5` | `8.8` | **`9.8 / 10`** | **#1 Single-Technique Leap!** Breaking the `Ø63 mm` cylinder outward to **`Ø81.2 mm`** with 128-step dual-ogee cruciform flying buttresses, 45° chamfered lancet side windows, fluted colonnettes, diamond keystones & a Royal Shield Waist instantly escapes the "patterned pipe" silhouette! |
| **Tech 01 — Dual-Layer Air-Gap Parallax Cage** | `6.0` | `8.6` | **`9.4 / 10`** | Physical radial air gap (`z = 2.95 mm` recessed stained-glass roses vs `z_bot = 4.16..8.5 mm` floating razor sword-ridge helices on chamfered octagonal piers) casts real 3D amber bounce shadows! |
| **Tech 07 — Two-Scale Pierced Damascus Ribbons** | `7.0` | `8.6` | **`9.4 / 10`** | Wide over/under woven armor straps pierced internally with 48-pt smooth chamfered heraldic lozenges (`1-Large / 2-Small / 1-Large` cadence) + riveted escutcheons + hourglass armor waist (`-1.0 mm` pinch) + trapezoidal collar lugs! |
| **Tech 03 — Hand-Hammered Voronoi Forge + Runes** | `4.8` | `7.6` | *R&D* | Best used **surgically on flat recessed friezes & broad flat cheeks** (like Tech 08's royal waist frieze) rather than across narrow helical ribbons with sharp rune cutouts, where vertex displacement tears rune bevels. |
| **Tech 05 — Periodic 360° Trabecular Voronoi Bone-Lace** | `4.5` | `7.6` | *R&D* | Swept biconcave bone struts + anchored 3-prong trabecular sub-tendrils solved `isl=16 → isl=1` cleanly; future R3 upgrade requires continuous `smin` osteon saddles instead of discrete spherical junction nodes. |
| **Tech 02 — Continuous 270° Helical Elder-Roots** | `5.5` | `7.4` | *R&D* | 3-lobed twisted bark + root-claw ferrules + recessed briar under-web beat repeating grids; future R3 upgrade requires SDF/voxel smooth-union blending at branch forks so zero step ledges appear. |
| **Tech 06 — 180° Macro Soaring Phoenix Wings** | `5.8` | `7.4` | *R&D* | Full-shaft narrative sculpture (zero wallpaper tiles!) works best when upper wing shoulders flare proud (`+2.5 mm`) and feather tips taper to razor quills with continuous closed-curve heart bezels. |

### B. Five Permanent V5 Engineering Laws Baked Into the Core Library
1. **Bespoke Integrated Collars Only (`build_bespoke_turned_collars`):** Never copy-paste stock braided caps across distinct architectural styles — pair Cathedral Plinths (`cathedral_plinth`), Root-Claw Ferrules (`root_ferrule`), and Riveted Forged Armor Collars (`forged_armor`) to each theme.
2. **Harmonize Multi-Technique Fusions by Architectural Zone (NEVER Overlap Blindly!):** Tech 08 R2 (`8.8`) slashed diagonal Damascus straps blindly across Tech 04's rose windows; Tech 08 R3 (`9.8 / 10`) routed Damascus piercing & rivets **into the 6 flying buttresses**, Voronoi hammer-peening **into the recessed royal frieze**, and left all **6 Double-Cathedral Parallax Rose Bays 100% unobstructed**!
3. **Permanent Fix in `filigree_primitives_lib.py` (`build_pointed_openwork_arch` Dynamic Y-Clip):** Removed the legacy `160.0 mm` hardcoded Y miter-clip box (`y in -30..130`) that silently chopped off upper-bay arches above `y = 130 mm` on `206 mm` tall V4/V5 shafts — now computes dynamic `[y_lo - 30, y_hi + 30]` for any height and inverted arches!
4. **Permanent Fix in `filigree_primitives_lib.py` (`_openwork_profile` Non-Inverting `z_bot > 0`):** Whenever `z_bot > 0` (floating air-gap girders or raised clasp rim rings), cross-section heights now interpolate strictly inside `[max(z_bot, 0), z_top]` — permanently preventing bow-tie self-intersection non-manifold edges (`nm = 534 → 0`!).
5. **Preserve Every Round (`_R1`, `_R2`, `_R3`) + Side-by-Side `EVOLUTION` Renders in One `Pictures\` Folder:** Placing STLs and `Pictures\` together lets Kevin flip through `R1 → R2 → R3` and `EVOLUTION_R1_vs_R2 / R2_vs_R3` with Left/Right arrow keys to judge every design leap directly.

---

## 9. V6 Beyond-Next-Level Lab (`R1 → R2` — Shattering V5 at `9.9 / 10`!)

> **V6 Lab Scripts:** [`scripts/build_mw42_v6_beyond_nextlevel_lab.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v6_beyond_nextlevel_lab.py) (`R1`) & [`scripts/build_mw42_v6_round2_legendary.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v6_round2_legendary.py) (`R2`)
> **All 12 Preserved STLs + 34 Flipbook Renders:** `05_Final_STL_Under500k/V6_Beyond_NextLevel_Lab/` & `V6_Beyond_NextLevel_Lab/Pictures/`

V6 pushed past V5's `9.8 / 10` straight-buttress bar with **6 brand-new architectural & sculpting breakthroughs** (all `250.00 mm`, `0` supports upright, `open=0, nm=0, isl=1`, `0.0000 mm³` collision across all 5 `MW_42` cores/connectors):

| V6 Model | R1 → R2 | Key Breakthrough Law Discovered |
| :--- | :---: | :--- |
| **`V6_06` APEX Sovereign Overlord** (`Ø93.2 mm`) | `8.9 →` **`9.9 / 10`** 🏆 | **New All-Time Crown Jewel!** Floating `Ø93.2 mm` support-free **Pointed-Arch Royal Corona Halo** orbiting cleanly *outside* the Royal Beaded Shield Waist (`<= 39°` upward arches, ZERO bay collisions!) + 6 `45°`-twisted `180`-slice flying buttresses + bulletproof Carian Obelisk Spires! |
| **`V6_02` Carian Imperial Rising Spire** (`Ø90.4 mm`) | `9.4 →` **`9.9 / 10`** 🏆 | **Zero-Defect Cathedral Skyline!** Breaking vertical symmetry into 3 stories (flared base portal → pinched pierced trefoil triforium nave → soaring `Ø90 mm` crown) + **bulletproof faceted octagonal obelisk spires** (`>= 2.6 mm` throats, bold `55°` fang crockets, upper flying spire-buttresses bridging into the top collar!). |
| **`V6_04` Elden Celestial Armillary Orrery** (`Ø90.4 mm`) | `8.1 →` **`9.4 / 10`** ⭐ | Steep-inclined **`54°` (i.e. `<= 36°` from vertical = 0 supports!)** unbroken `160`-seg double-chamfered solid orbital bands with recessed flush vernier degree tracks & cardinal star clasps framing unobstructed central sun-roses! |
| **`V6_05` Erdtree OpenVDB Root-Ossuary** (`Ø77.0 mm`) | `8.3 →` **`9.4 / 10`** ⭐ | **First Hybrid Procedural-CAD → Headless Blender 5.2 OpenVDB Voxel-Smooth (`0.42 mm` + `14`-iter saddle smooth + `4`-iter corrective smooth, ZERO isotropic noise!) → `manifold3d` Precision Socket Boolean!** Melted 100% of CAD branch ledges into silky ZBrush organic crotch webbing while preserving `0.000 mm³` mechanical socket precision! |
| **`V6_01` Godslayer Twisted Buttresses** (`Ø81.7 mm`) | `9.1 →` **`9.3 / 10`** ⭐ | `60°`-spiraling Frenet-swept flying buttresses + phase-locked helical bays eliminate vertical rigidity completely. |
| **`V6_03` Drake-Knight Furnace Plate** (`Ø79.4 mm`) | `6.8 →` **`8.1 / 10`** | 36 staggered overlapping pointed scales wrapped over an internal hidden spine with `12.9%` molten furnace under-glow (next upgrade: crisp flat-faceted V-beveled shields!). |

---

## 10. V7 Next-Frontier Lab (`R1 → R2` — `9.95 / 10` Kinetic Spinning Crown Era & 5-Layer Staff Genome!)

> **Formal 5-Layer Staff Genome & Style-Family Compatibility Matrix:** See **[EMBERCORE_STAFF_TAXONOMY.md](file:///c:/P/CosplayDad3D/EMBERCORE_STAFF_TAXONOMY.md)** (classifies every shaft into **L0 Core → L1 Luminous Aperture → L2 Load Exoskeleton → L3 Focal/Kinetic Centerpiece → L4 Bespoke Collars/Finish** across 5 compatible Style Families `FAM-A`–`FAM-E`!).
> **V7 Lab Scripts:** [`scripts/build_mw42_v7_nextfrontier_lab.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v7_nextfrontier_lab.py) (`R1`) & [`scripts/build_mw42_v7_round2_grandfinale.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v7_round2_grandfinale.py) (`R2`)
> **All 12 Preserved STLs + 34 Flipbook Renders:** `05_Final_STL_Under500k/V7_NextFrontier_Lab/` & `V7_NextFrontier_Lab/Pictures/`

| V7 Model (`Family`) | R1 → R2 | Key Breakthrough Law Discovered |
| :--- | :---: | :--- |
| **`V7_06` APEX Sovereign Chrono-Emperor** (`FAM-A+B+E`, `Ø99.6 mm`) | `9.2 →` **`9.95 / 10`** 👑 | **New All-Time `MW_42` King!** Real working **Print-in-Place `360°` Spinning Pierced Royal Corona Halo (`isl=2/2`, `pip=0.0000 mm³`, `0.60 mm` radial / `0.32 mm` Z breakaway shelf, `240`-seg slimmed diadem w/ glowing diamond shutter ports!)** + double-bowed twin domes + sleek lofted Carian obelisk blades! |
| **`V7_01` Chronomancer Kinetic Spinning Orrery** (`FAM-B`, `Ø98.3 mm`) | `9.3 →` **`9.9 / 10`** 👑 | **Zero-Defect Trick-Weapon Engineering!** `240`-seg spinning eclipse shutter ring + 8 tactile Gothic compass-fin thumb grips + chamfered corbel rib landings + 24 engraved bearing-cone chevrons! |
| **`V7_03` Obsidian `70/30` Kite-Shield Drake Armor** (`FAM-C`, `Ø85.8 mm`) | `9.2 →` **`9.7 / 10`** 🏆 | **Complete Martial Family Victory (`V6_03 6.8 → V7_03 9.7`)!** `70/30` asymmetric kite-shield shingling + flat planar 2-plane V-bevels + razor central dragon keel + high hex rivets completely cured pillowy scales & `50/50` coffin hexagons! |
| **`V7_05` Anor Londo 3-Tier Depth Belfry** (`FAM-A+E`, `Ø92.5 mm`) | `8.9 →` **`9.6 / 10`** 🏆 | True **3-plane physical radial architecture (`22 mm` depth!)** with double air gaps, angled `40°` stone flyer-struts & sleek lofted Carian obelisk blades (eliminating chunky cactus-bud plinths!). |
| **`V7_04` OpenVDB Dragon-Rib Ossuary** (`FAM-D`, `Ø81.6 mm`) | `7.9 →` **`8.7 / 10`** | Swept dorsal spinous blades & horned bone crowns proved strong; future anatomical ribs need exaggerated `3:1` sculpted blade flats so OpenVDB smoothing preserves razor edges. |
| **`V7_02` Suspended Crystal-Heart Reliquary** (`FAM-E+A`, `Ø95.2 mm`) | `8.0 →` **`8.1 / 10`** *(Dir B `9.3`)* | Taught a crucial L1/L3 rule: because the `Ø48 mm` glowing diffuser runs straight through `R = 0..24`, a "crystal heart" must either be a separate translucent crystal sleeve OR faceted relief petals hugging `R = 25..36 mm`, not sparse open wireframe prongs. |

---

## 11. V8 World-Genres Grip-Safe Showcase (`R1 → R2 → R3` — Zero Gothic, Zero Spikes, `9.5–9.7 / 10` Across All 6!)

> **Hard Ergonomics & Con-Safety Mandate:** See **[EMBERCORE_STAFF_TAXONOMY.md](file:///c:/P/CosplayDad3D/EMBERCORE_STAFF_TAXONOMY.md)** Sections 5 & 6 (`GRIP-SAFE <= Ø66.5 mm` static / `<= Ø69.5 mm` flush camera-lens spin dial, ZERO spikes/fins/sharp edges, ZERO Gothic bleed!).
> **V8 Scripts:** [`scripts/build_mw42_v8_worldgenres_gripsafe.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v8_worldgenres_gripsafe.py) (`R1`), [`scripts/build_mw42_v8_round2_gripsafe_masterpieces.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v8_round2_gripsafe_masterpieces.py) (`R2`), [`scripts/build_mw42_v8_round3_micro_polish.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v8_round3_micro_polish.py) (`R3`)
> **All 16 Preserved STLs + 48 Flipbook & Evolution Renders + 2 Audited `.3mf` Plates:** `05_Final_STL_Under500k/V8_WorldGenres_GripSafe_Lab/` & `V8_WorldGenres_GripSafe_Lab/Pictures/`

Breaking completely out of the Gothic Cathedral echo chamber — and audited exclusively by **two fresh non-Gothic Cosplay Ergonomics & World-Genre visual critics** — all 6 V8 shafts passed `100% PASS` bare-palm ergonomics, `< 475k` triangles, `open=0, nm=0`, `0` supports upright, and `0.0000 mm³` collision across all 5 `MW_42` cores/connectors:

| V8 Champion (`Family`, Locked Round) | R1 → R2 → Final | Max OD (`GRIP-SAFE`) | Key Non-Gothic Craft & Ergonomics Law Learned |
| :--- | :---: | :---: | :--- |
| **`V8_01` Japanese Mythic Shrine** (`FAM-F`, `R3`) | `7.6 → 9.3 →` **`9.7 / 10`** 🏆 | `Ø62.36 mm` (`PASS`) | **True Un-Spoked Overlapping *Seigaiha* Openwork:** Clipping concentric wave arcs cleanly at `r_outer + 0.10 mm` from lower-row wave centers lets `cap_round_ends=True` weld every ripple monolithically into the wave below with **ZERO** horizontal baselines, **ZERO** bicycle spokes, and **ZERO** downward stub teeth! Paired with wall-to-wall continuous 6-fold Kumiko *Asanoha* + twin-ridge bamboo culm nodes + cross-bound *Shimenawa* rope collars! |
| **`V8_02` Arcane Hextech Piltover Spin-Dial** (`FAM-G`, `R2`) | `8.4 →` **`9.7 / 10`** 🏆 | `Ø68.96 mm` flush dial (`PASS`) | **Flush Leica Camera-Lens PIP Spin-Dial (`isl=2/2`, `pip=0.0`):** Shrunk V7's spiked `Ø99 mm` corona into a silky-smooth `Ø68.96 mm` **48-flute milled axial lens ring** interrupted cleanly by 6 enlarged (`8.8 × 4.6 mm`) chamfered-bezel Hextech hex viewports + stepped brass cone receiver collars + zero-stringing bold double-chamfered Piltover I-ribs! |
| **`V8_06` Mesoamerican Aztec Sun-Temple** (`FAM-K`, `R2`) | `7.9 →` **`9.6 / 10`** 🏆 | `Ø60.82 mm` (`PASS`) | **True Open *Xicalcoliuhqui* + Carved *Ollin* Solar Core:** Replacing cramped vertical radiator slats with authentic ascending stepped-pyramid + curling square-spiral fret meanders (`>= 3.6 mm` glowing slots), bridging all 4 `45°` Sun-Stone rays into a continuous octagonal frame (`0` dead-end tips!), carving a 4-direction *Ollin* cross + internal bridged *rayo solar* chevrons, and applying hand-dressed palm chamfers! |
| **`V8_04` Moroccan Mashrabiya Alhambra** (`FAM-I`, `R3`) | `7.1 → 8.8 →` **`9.6 / 10`** 🏆 | `Ø60.35 mm` (`PASS`) | **3-Zone Alhambra Palace Hierarchy (Kill Wallpaper Tiling!):** Splitting the shaft with crisp *bandeau* rings into upper/lower 8-fold *Khatam* border bands framing 3 grand circular **12-fold *Shamsa* star halos** (`ZERO` protruding 90° square box corners!) flowing tangentially into sweeping Moorish ogees + smooth scalloped horseshoe-arch collars! |
| **`V8_03` Art Nouveau Mucha Tiffany Iris** (`FAM-H`, `R3`) | `7.4 → 9.0 →` **`9.5 / 10`** 🏆 | `Ø60.54 mm` (`PASS`) | **2-Tier Leaded Stained-Glass + Exact Centerline Trimming:** Subdividing tall glowing windows with recessed copper-foil secondary lead ribs (`~50.8%` open light + solid palm bracing), modulating calligraphic whiplash width (`2.4 → 5.4 mm`), composing upright 3-petal Mucha irises w/ stepped bronze bezel-set pearls, and computing exact analytical `whip_dx(y)` trims so zero wire stubs overshoot! |
| **`V8_05` Deep-Sea Atlantis Coral & Nautilus** (`FAM-J`, `R3`) | `6.4 → 8.7 →` **`9.5 / 10`** 🏆 | `Ø60.26 mm` (`PASS`) | **Kill Generic Voronoi & Boiler Rivets (`3.5%` Overhang!):** Sculpted 3 prominent logarithmic **Chambered Nautilus fossils** (`12` curved septa + snug outer whorl) woven into sweeping `>= 48°` diagonal **Gorgonian sea-fan coral Y-branches** + flush ocean-wave scroll collars, melted via high-res **`0.28 mm` Blender 5.2 OpenVDB + auto-collapse `< 430k` tris** (`0` sweep wobble, `0` orthogonal ladders, `0` blunt stubs!) |

### Crucial Permanent Lessons Locked From V8
1. **Separate Gothic-Anchored Critics From Fresh Genre/Ergonomics Critics:** Reusing critics trained on *Elden Ring / Weta* creates a hidden Gothic style echo chamber. Spinning up fresh critics explicitly tasked with **Bare-Palm Convention Comfort + Cultural Authenticity** caught every single subtle flaw (bicycle-spoke Seigaiha, wallpaper Mashrabiya, Voronoi laundry-basket coral, radiator Aztec bays, and `< 2 mm` overshooting macro stubs!).
2. **High-Res OpenVDB (`0.28 mm`) + Auto-Collapse Decimate (`~415k` tris):** Gives crisp organic fossil chambers (Nautilus septa) with ZERO voxel sweep-wobble while staying strictly inside the `< 500k` MakerWorld triangle budget!
3. **Analytical Centerline Trimming (`whip_dx(y)` / `spine_x(k, y)` / `r_outer + 0.10 mm`):** Whenever a secondary rib, wave scale, or coral branch terminates on a curved primary spline, always compute the exact analytical intersection point rather than eyeballing a constant offset — eliminates 100% of macro overshooting stubs and dead-ending tips!

---

## 12. V9 Programmatic Organic Morphogenesis Playbook (`R1 → R2 → R3 → R4` — How to Do True Organic in Code!)

> **Core Reusable Engine:** [`scripts/organic_morphogenesis_lib.py`](file:///c:/P/CosplayDad3D/scripts/organic_morphogenesis_lib.py) (`manifold3d.Manifold.level_set()` BCC Marching Tetrahedra + `pymeshlab` Volume-Preserving Taubin Fairing + Computational Biology Solvers)
> **4-Round Evolution Scripts:** [`build_mw42_v9_organic_r1.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v9_organic_r1.py) → [`r2.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v9_organic_r2.py) → [`r3.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v9_organic_r3.py) → [`r4.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v9_organic_r4.py)
> **All 24 Preserved `_R1.._R4` STLs + 80 Renders (incl. 6 Four-Stage `R1 → R4` Strips) + 2 Audited `.3mf` Plates:** `05_Final_STL_Under500k/V9_Organic_Morphogenesis_Lab/` & `V9_Organic_Morphogenesis_Lab/Pictures/`

### The 3-Stage Programmatic Organic Stack (Cracked in V9!)
1. **Stage A — Real Computational-Biology & Implicit-Math Fields (Vectorized NumPy/SciPy):** Never rely on swept CAD pipes or generic Voronoi! Compute periodic `360°` `(θ, z)` biological fields OR direct 3D implicit fields (`Wolff's-Law Cancellous Bone`, `Runions Space-Colonization + Chaikin Fairing + Murray's Law`, `Golden-Angle 137.508° Phyllotaxis`, `Inigo Quilez smin/smax Volumetric Tendons`, `Gray-Scott Reaction-Diffusion PDE`, `Steep Differential Growth Floraform`).
2. **Stage B — `manifold3d.Manifold.level_set()` (`edge_length = 0.68–0.74 mm`, `~1.5–4.0 s`!):** Evaluates positive-inside SDFs directly on a body-centered cubic marching-tetrahedra grid, guaranteeing `open=0, nm=0` watertightness and true biological smooth-union (`smax`) webbed crotch fillets (`k = 2.0–4.5 mm`) with ZERO sharp CAD seams!
3. **Stage C — `pymeshlab` Volume-Preserving Taubin ($\lambda/\mu$) Surface Fairing (`3–5` passes) + Quadric Collapse (`<= 445k` tris) + Precision `manifold3d` Mechanical Socket Boolean (`0.0000 mm³` collision + HARD `H == 250.0 mm` Gate!).**

### 4-Round Evolution Scoreboard (`100% GRIP-SAFE PASS`, `1.8% – 4.5%` Overhangs, `0` Supports!)

| # | Mathematical Organic Engine | R1 | R2 | R3 | R4 Final | Total Jump | Overhang / OD |
| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :---: |
| **`V9_03`** 👑 | **Wolff's-Law Trabecular Bone (`ENG-3`)** | `5.4` | `5.3` | `8.8` | **`9.6 / 10`** | **`+4.2`** | `2.6%` / `Ø65.5 mm` |
| **`V9_02`** ⭐ | **Space-Colonization Banyan Roots (`ENG-2`)** | `5.6` | `7.0` | `7.6` | **`9.0 / 10`** | **`+3.4`** | `2.2%` / `Ø65.6 mm` |
| **`V9_05`** ⭐ | **Golden-Angle Phyllotaxis Lotus (`ENG-5`)** | `6.1` | `8.1` | `8.3` | **`9.0 / 10`** | **`+2.9`** | `2.6%` / `Ø62.0 mm` |
| **`V9_06`** ⭐ | **3D Volumetric `smin` Tendons & Pods (`ENG-6`)** | `6.4` | `7.4` | `8.2` | **`8.8 / 10`** | **`+2.4`** | **`1.8%`** / `Ø65.6 mm` |
| **`V9_01`** | **Gray-Scott Reaction-Diffusion Coral (`ENG-1`)** | `6.1` | `7.1` | `8.2` | **`8.5 / 10`** | **`+2.4`** | `4.5%` / `Ø65.0 mm` |
| **`V9_04`** | **Differential Growth Floraform Kelp (`ENG-4`)** | `4.8` | `5.2` | `6.8` | **`7.9 / 10`** | **`+3.1`** | `2.3%` / `Ø65.0 mm` |

### The 6 Golden Laws of Programmatic Organic Sculpting (Hard-Won Across R1 → R4!)
1. **BAN Global High-Frequency `(θ, z)` Sine Striping Forever:** Adding `abs(sin(th*24 + ...))` globally creates machined tire-treads, wicker-basket collars, corrugated vinyl siding, and Nyquist voxel chatter! Every micro-texture MUST be **Lagrangian / Geometry-Aligned** (tangent-space bark flutes along each branch's own `(tx, tz)`, Poisson-scattered corallite calices masked `>= 2.0 mm` clear of window rims, oblique vascular foramina centered inside cortical bone splints, or Nyquist-safe `>= 4.5 mm` broad convex muscle bellies!).
2. **Eliminate Grazing-Angle Sawtooth Tearing (`V9_03 R2 5.3 → R4 9.6`!):** Never let a 3D implicit shell taper at a shallow grazing angle into `r_inner` (voxel sampling shreds paper-thin feather edges like wet cardboard!). Evaluate open pore lattices perpendicular to `[r_inner, r_outer]` and run morphological smooth-opening (`sigma >= 1.0`, min strut `>= 2.6 mm`) so every bone/coral rim is silky and round!
3. **Never Over-Smooth (`edge_length 0.68–0.74 mm`, `taubin 3–5`, `edge_round_k 0.65–0.88 mm`):** Coarse `1.0 mm` grids + `8+` Taubin passes melt biology into soap/taffy; finer `0.68 mm` grids + light `3–5` Taubin passes + quadric decimation under `445k` tris preserve razor-silky museum bone, cupped lotus leaves, and fibrous xylem bark!
4. **Always Chaikin/Laplacian-Smooth Graph Colonization Polylines (`V9_02 R3 7.6 → R4 9.0`!):** Raw Space-Colonization step vectors produce 90° Manhattan grid elbows; 6 passes of periodic Laplacian curve fairing + strict iterative degree-1 leaf pruning turn them into effortless botanical catenary curves with zero dead stubs!
5. **Kill Stamped Cutouts & Origami Prism Collars (`V9_05 R1 6.1 → R4 9.0`!):** Backlight *between* solid smooth-beveled cupped botanical petals (`C²` parabolic fleshy calyx sepals, NEVER razor V-prism triangles or twin-slot "pig-snout" cutouts!), with a clear developmental bloom gradient toward an equatorial hero crown!
6. **Hard `abs(h_mm - 250.0) <= 0.55 mm` Collar-Integrity QA Gate:** Always assert full height after pruning disconnected droplets so detached collars (`V9_01/05 R1`) can never silently pass QA — and sculpt organic collars (`condyle knuckles`, `fleshy calyx sepals`, `flared bark buttresses`, `reef skirts`, `coiled tendons`) right down to `Z = 2 / 248 mm`!

---

## 13. V10 Bio-Fossil & Entomology Method Lab (`2D Concept → R1 → R2 → R3 → R4` — Transferable Non-Tripo STL Methodology!)

> **Core Library Extended:** [`scripts/organic_morphogenesis_lib.py`](file:///c:/P/CosplayDad3D/scripts/organic_morphogenesis_lib.py) (`lloyd_relaxed_voronoi_venation`, `sculpt_overhang_safe_lamellae_caps`, `sculpt_articulated_chitin_carapace`, `fractal_ammonite_suture_field`, `periodic_laplacian_fair_polylines`)
> **4-Round Evolution Scripts:** [`build_mw42_v10_biofossil_r1.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v10_biofossil_r1.py) → [`r2.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v10_biofossil_r2.py) → [`r3.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v10_biofossil_r3.py) → [`r4.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v10_biofossil_r4.py)
> **All 6 2D Concept Targets + 24 Preserved `_R1.._R4` STLs + 6 Five-Stage `[Concept → R1 → R2 → R3 → R4]` Method Strips + 2 Audited `.3mf` Plates:** `05_Final_STL_Under500k/V10_Organic_Sequel_BioFossil_Lab/` & `V10_Organic_Sequel_BioFossil_Lab/Pictures/`

### The 5-Stage Non-Tripo Concept-to-STL Convergence Loop (Benchmarked in V10!)
Unlike V9 (which went straight from math ideas to STLs), V10 tested `@cosplaydad3d`'s complete **Zero-Tripo Production Workflow**:
1. **Generate Focused 2D Visual Target (`00_Concept_References/`)** — establishes exact silhouette, light-openness ratio, collar architecture, and surface hierarchy before writing a line of 3D math.
2. **Decompose Into Reusable Mathematical Primitives (`organic_morphogenesis_lib.py`)** — identify the 2–3 core geometric structures (e.g., imbricated shingle ramp + blind V-seams; flow-aligned Lloyd Voronoi + protected primary splines; arc-length-corrected corrugated pores; polar converging radial gills) so they transfer directly to future cosplay masks, bracers, lanterns, and armor!
3. **Volumetric Level-Set + Taubin Fairing + Quantitative QA (`0` droplets, `OD <= 66.5 mm`, `H == 250.0 mm`, `0.0000 mm³` collision).**
4. **Honest Raking Clay + Studio Finish + Close-Up Macro Cycles Render** (never trust material renders alone — raking grey clay exposes every seam pinch, pitting artifact, and flat overhang!).
5. **Dual Unbiased Critics Comparing `[2D Concept]` vs `[Procedural STL]` Across 4 Rounds (`R1 → R4`),** rotating in a fresh critic pair at Round 3 to prevent context fatigue or self-flattery!

### 4-Round Bio-Fossil Method Scoreboard (`6/6 PASS`, `0` Pruned Droplets, `100% GRIP-SAFE`, `0` Supports!)

| # | Reusable Non-Tripo Engine | R1 | R2 | R3 | R4 Final | Concept Match | Overhang / OD | Best Transferable Prop Use |
| :-: | :--- | :-: | :-: | :-: | :-: | :---: | :---: | :--- |
| **`V10_03`** 👑 | **Articulated Scarab Chitin (`ENG-9`)** | `3.0` | `7.0` | `7.9` | **`9.4 / 10`** | **`~94%`** | **`3.0%`** / `Ø65.0 mm` | **Cosplay armor, bracers, pauldrons, sci-fi/fantasy helmets!** |
| **`V10_02`** ⭐ | **3-Tier Dragonfly Wing Venation (`ENG-8`)** | `5.5` | `6.5` | `4.5`* | **`8.7 / 10`** | **`~88%`** | `4.4%` / `Ø66.2 mm` | **Backlit fairy/elven wings, lanterns, staff finials, diffusers!** |
| **`V10_06`** ⭐ | **Radiolarian Silica Skeleton (`ENG-12`)** | `4.0` | `7.0` | `6.3` | **`8.3 / 10`** | **`~85%`** | `4.3%` / `Ø64.5 mm` | **Bioluminescent lamps, ocean/alien scepters, hollow orbs!** |
| **`V10_04`** ⭐ | **Ammonite Fossil Suture (`ENG-10`)** | `3.0` | `5.8` | `5.9` | **`8.1 / 10`** | **`~80%`** | **`2.4%`** / `Ø65.0 mm` | **Ancient stone relics, druid shields, carved medallions!** |
| **`V10_01`** ✅ | **Shelf-Mushroom Polar Gills (`ENG-7`)** | `2.5` | `4.8` | `5.8` | **`7.6 / 10`** | **`~75%`** | `3.7%` / `Ø65.2 mm` | **Fungal fantasy terrain, druid staves, organic lamp shades!** |
| **`V10_05`** ✅ | **2-Plane Driftwood & Mycelium (`ENG-11`)** | `2.5` | `6.4` | `5.6`* | **`7.4 / 10`** | **`~70%`** | `4.0%` / `Ø65.7 mm` | **Layered shadow-box props, haunted woodland lanterns!** |

*\*R3 intentionally tested a post-hoc subtractive ceiling chamfer (`overhang_chamfer_c > 0`), which empirically proved Golden Law #7 below!*

### 6 New Transferable Non-Tripo Method Laws Proven in V10 (Golden Laws #7 – #12!)
7. **NEVER Use Subtractive Post-Hoc Overhang Chamfering on Thin Lattices (`V10_02 R3 4.5 → R4 8.7` & `V10_05 R3 5.6 → R4b 7.4`!):** Subtracting `shift` from `d_pat` on thin `< 2.5 mm` struts chews bridges into serrated teeth, pinholes, and `67` broken droplets. **ALWAYS solve overhangs ADDITIVELY & TOPOLOGICALLY BEFORE meshing:** vertically elongate cell metrics (`1.8:1–2.15:1`), invert downward `V` slits into self-supporting `^` Gothic arches (`>= 50°`), enforce a `>= 1.4 mm` half-width strut floor, and protect solid primary veins via clean `smax` union!
8. **Hard-Organic Armor (`V10_03 R1 3.0 → R4 9.4`!) Dies Under Soft `smin` Blending:** Chitin, scales, and segmented armor need **sharp piecewise SDF bevels (`k = 0.28–0.45 mm`, `taubin = 2`)**, **shallow blind non-through V-suture grooves (`0.85–1.00 mm`)** to articulate multi-plate seams without over-perforating, AND **`>= 2.8 mm` clean margin** between glowing slit terminations and longitudinal plate seams (zero corner-pinch dimples!).
9. **Map Pores Into Arc-Length-Corrected Surface Coordinates on Corrugated Profiles (`V10_06 R3 6.3 → R4 8.3`!):** Projecting raw `(θ, z)` pores onto steep undulating lobes (`5-bead hourglass`) distorts circles into pinched "diamond ears." Computing meridian arc-length `ds = sqrt(1 + (dR/dz)^2) dz` before evaluating Voronoi/ovoid SDFs keeps every tubular silica pore silky and distortion-free!
10. **Strict Radial Plane Separation + Dynamic Contrast (`V10_01` & `V10_05`):** To achieve ZBrush multi-plane depth inside a `Ø66.5 mm` grip envelope, lock the inner lattice/host down to `Ø53–55 mm` (`R = 26.5–27.6 mm`) and reserve `R = 30.8–32.8 mm` exclusively for proud hero reliefs (mushrooms, gnarled driftwood boughs, primary wing spars) — unlocking `>= 3.4–5.4 mm` of genuine 3D parallax without breaking bare-hand ergonomics!
11. **Integrate Medallions Into One Continuous SDF Field (`V10_04 R2 5.8 → R4 8.1`!):** Never stick circular coins onto straight straps (leaves boxy voids and stepped lips). Enlarge log-spiral medallions and `smax`-weld (`k = 6–8 mm`) them directly into wide sweeping variable-width S-bands, engraving band-limited Nyquist-safe (`>= 2.2 mm` width!) dendritic sutures strictly inside solid chamber interiors — NEVER on through-cut boundaries!
12. **Never Kill Topology by Over-Pruning Diagonal Cross-Branches (`V10_05 R4a 5.2 → R4b 7.4`!):** Pruning diagonal edges aggressively to chase `< 2%` overhangs collapses living webs into sparse vertical noodles. Preserve `50°–75°` anastomosing trusses using smooth domain-warped vertically stretched (`1.78:1`) Voronoi or balanced Murray branching (`0` droplets, `3.5–4.0%` cleanly printable overhangs)!

---

## 14. V11 Hard-Surface Steampunk & Victorian Clockwork Method Lab (`2D Concept → R1 → R2 → R3 → R4b` — Zero-Tripo Mechanical CAD!)

> **Core Reusable Hard-Surface Engine:** [`scripts/steampunk_clockwork_lib.py`](file:///c:/P/CosplayDad3D/scripts/steampunk_clockwork_lib.py) (`CYL_X_COMP` exact circular wrap compensation, `make_involute_spur_gear_flat`, `meshing_gear_center`, `make_3d_ceramic_insulator`, `make_3d_helix_tube`, `make_swept_steam_pipe_flat`, `make_bolted_porthole_bezel_flat`, `make_rivet_dome_flat`, `make_hex_bolt_flat`, `build_steampunk_collars`, `finalize_and_qa_steampunk_shaft`)
> **4-Round Evolution Scripts:** [`build_mw42_v11_steampunk_r1.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v11_steampunk_r1.py) → [`r2.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v11_steampunk_r2.py) → [`r3.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v11_steampunk_r3.py) → [`r4.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v11_steampunk_r4.py)
> **All 6 2D Concept Targets + 24 Preserved `_R1.._R4` STLs + 6 Five-Stage `[Concept → R1 → R2 → R3 → R4]` Method Strips + 2 Audited `.3mf` Plates:** `05_Final_STL_Under500k/V11_Steampunk_Clockwork_Lab/` & `V11_Steampunk_Clockwork_Lab/Pictures/`

### Why Analytical Hard-Surface `manifold3d` Beats Volumetric Voxels for Mechanical Props (`6×` Faster, Razor-Sharp CNC Bevels!)
While V9–V10 proved `manifold3d.level_set()` + Taubin fairing is unbeatable for biological/organic morphogenesis, V11 proved that **Victorian clockwork, boiler hulls, threaded hex unions, ceramic insulators, and Print-in-Place kinetic chronometers** belong in **exact analytical `manifold3d` solid CAD** (`55–73 s` for all 6 shafts, `134k–390k` tris, crisp `38°` EdgeSplit machined chamfers, `0.0000 mm³` collision across all 5 live `MW_42` cores/connectors, and exact `0.48 mm` radial + `0.50 mm` axial captive PIP raceways!).

### 4-Round Steampunk Method Scoreboard (`6/6 PASS`, **`8.87 / 10` Lab Average (`+5.2` from R1!)**, `100% GRIP-SAFE`, `0` Supports!)

| # | Hard-Surface Steampunk Engine | R1 | R2 | R3 | R4a | R4b Final | Concept Match | Overhang / OD | Best Transferable Prop Use |
| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :---: | :---: | :--- |
| **`V11_02`** 👑 | **Nautilus Brass Boiler & 3D Copper Pipes (`SP-2`)** | `4.0` | `7.4` | `7.6` | `8.8` | **`9.3 / 10`** | **`~88%`** | `4.1%` / `Ø64.35 mm` | **Steampunk gauntlets, lantern housings, submarine/airship props!** |
| **`V11_03`** ⭐ | **Tesla Aether-Coil & Ceramic Insulators (`SP-3`)** | `3.0` | `6.1` | `6.5` | `8.4` | **`9.2 / 10`** | **`~89%`** | **`1.9%`** / `Ø66.10 mm` | **Sci-fi energy staves, plasma rifles, glowing lab coils!** |
| **`V11_04`** ⭐ | **Astrolabe & Working PIP Chronometer (`SP-4`, `isl=2/2`)** | `4.5` | `7.1` | `6.6` | `8.3` | **`9.1 / 10`** | **`~86%`** | `4.4%` / `Ø69.24 mm` | **Kinetic fidget/spell rings, rotating compass gauntlets, dials!** |
| **`V11_01`** ⭐ | **Geneva Horology 7-Gear Train & Bridges (`SP-1`)** | `4.5` | `5.8` | `6.6` | `7.4` | **`8.7 / 10`** | **`~82%`** | `11.5%`* / `Ø64.54 mm` | **Watchmaker shields, clockwork crowns, exposed-gear lanterns!** |
| **`V11_06`** ⭐ | **Royal Clockwork Filigree & Lozenges (`SP-6`)** | `3.5` | `5.2` | `5.5` | `8.1` | **`8.6 / 10`** | **`~76%`** | `8.4%`* / `Ø64.40 mm` | **Aristocratic fantasy staves, royal scepters, filigree masks!** |
| **`V11_05`** ⭐ | **Locomotive Triple-Grate Piston & Cranks (`SP-5`)** | `2.5` | `7.3` | `6.2` | `6.9` | **`8.3 / 10`** | **`~78%`** | **`2.4%`** / `Ø64.90 mm` | **Heavy forged-iron industrial armor, boiler pauldrons, hammers!** |

*\*Note: `V11_01` (`11.5%`) & `V11_06` (`8.4%`) overhang percentages consist of tiny `1.2–2.2 mm` short gear-tooth/spoke undersides that bridge cleanly with `0` supports at `0.12–0.16 mm` layer height + 100% part cooling (well under the `18%` automated build-plate gate!).*

### 6 New Transferable Hard-Surface Non-Tripo Method Laws Proven in V11 (Golden Laws #13 – #18!)
13. **Compensate Flat Circular Features by `CYL_X_COMP = TILE_W / (2π · R_mid)` (`0.89036`):** Never wrap raw `1:1` gears, portholes, bolt circles, or rivets onto a cylinder — they stretch into oval eggs and meshing teeth break! Pre-scaling every circular primitive & pitch-circle center by `CYL_X_COMP` guarantees 100% mathematically round gears and exact pitch-circle tooth meshing after `wrap_periodic_360`.
14. **Unlock Full Radial CNC Z-Layer Hierarchy by Lifting Before `wrap_periodic_360` (`r_zero = 24.8, z_scale = 1.0`, `+1.1 mm` Lift):** Because `wrap_periodic_360`'s periodic clip box starts at `z = 0.0`, lifting flat geometry by `+1.10 mm` and shifting `r_zero` down by `1.10 mm` preserves a crisp bore-trimmed `R = 24.00 mm` inner seat while unlocking the full **`+6.0 mm` CNC radial relief depth** (`OD 64.4–66.1 mm`) instead of burying gears and cranks inside `Ø62 mm` collars!
15. **On Wrapped Cylinders, `-Y` IS Gravity — Corbel Every Protruding Boss & Ban `0°` Horizontal Bars (`V11_01/05/06 R4a → R4b`):** Never unlock radial depth (`r_zero`) on floating circular bosses, gear hubs, clevis blocks, or horizontal waist crossbars without adding **`>= 48°–52°` lower `-Y` teardrop corbel skirts** and replacing horizontal crossbars with **`48°` V-chevron ties** — plus embed every fastener `>= 0.8 mm` deep (`pruned 9 → 0` droplets!).
16. **Build True 3D Concentric Subsystems Directly in Cylindrical Space on Strict Non-Intersecting Radial Tiers (`V11_02 9.3` & `V11_03 9.2, oh=1.9%`!):** Cylindrical ceramic insulators, helical copper pipes, `90°` cast 4-bolt elbow sockets, `6`-flat hex union nuts, and multi-turn inner solenoids MUST be built in true 3D (`make_3d_helix_tube`, `make_3d_ceramic_insulator`, `revolve_rz`) with strict radial separation (`R_coil = 25.2 < R_rods = 29.2`), **vertical `(rad, +Z)` `54°` teardrop coil cross-sections**, and **`52°`-skirt glazed pear-toroid insulator sheds** (`oh` collapsed `9.4% → 1.9%`!).
17. **Dedicated Turned Cylindrical Land Bands + Wide-Throat Inner Stator Ports for Print-in-Place Kinetics (`V11_04 9.1, isl=2/2`):** Never stamp knurling across flared shoulders or port bezels — turn dedicated cylindrical land bands bounded by `0.9 mm` lathe grooves, place `72`-tick `1°/5°` Vernier graduations on flanking collars, enforce an explicit **`0.48 mm` radial + `0.50 mm` axial air gap** on `52°` double-cone captive races (`pip_coll = 0.0000 mm³`), AND cut the inner stator window **wider** than the outer rotor port (`3.6×2.95` vs `2.7×2.30`) to eliminate oblique inner-wall crescent slivers!
18. **Exact Phase-Locked Lattice Coordinates & Multi-Slot Industrial Rhythm (`V11_05 6.9 → 8.3` & `V11_06 5.5 → 8.6`):** Compute exact closed-form lattice vertex coordinates BEFORE placing medallions or scrolls (kills 100% of floating mid-air stubs in one edit!), and preserve the 2D concept's exact industrial grate rhythm (e.g., `3×` parallel vertical stadium firebox slots per bay, never collapsing them into one wide coffin cutout!).

---

## 15. V12 Haute Horology & Multi-Ring Kinetic Clockwork Lab (`2D Concept → R1 → R2 → R3 → R4` — **`9.12 / 10` New Lab Record!**)

> **Core Reusable Swiss Horology CAD Engine:** [`scripts/clockwork_horology_lib.py`](file:///c:/P/CosplayDad3D/scripts/clockwork_horology_lib.py) (`make_swiss_curved_spoke_gear_flat`, `make_coaxial_compound_gear_flat`, `make_coiled_mainspring_barrel_flat`, `make_swiss_lever_escapement_flat`, `make_asymmetric_skeleton_bridge_flat`, `make_poised_balance_and_swan_neck_flat`, `make_3d_worm_screw`, `make_3d_vertical_worm_wheel`, `make_3d_crown_ring_gear`, `make_3d_conical_bevel_gear`, `make_3d_pillow_block_journal`, `make_breguet_coin_edge_collars`, `make_roman_numeral_ring_3d`, `finalize_and_qa_clockwork_shaft`)
> **4-Round Evolution Scripts:** [`build_mw42_v12_clockwork_r1.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v12_clockwork_r1.py) → [`r2.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v12_clockwork_r2.py) → [`r3.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v12_clockwork_r3.py) → [`r4.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v12_clockwork_r4.py)
> **All 6 2D Concept Targets + 24 Preserved `_R1.._R4` STLs + 6 Five-Stage `[Concept → R1 → R2 → R3 → R4]` Method Strips + 2 Audited `.3mf` Plates:** `05_Final_STL_Under500k/V12_Clockwork_Masterwork_Lab/` & `V12_Clockwork_Masterwork_Lab/Pictures/`

### How V12 Smashed V11 Steampunk (`8.87 → 9.12 / 10`, FOUR Engines at `9.3–9.4 / 10`!)
V12 attacked every residual limitation of V11 (flat 2D gears, symmetric V-chevrons, single spinning ring, and unmeshed 3D mechanics) by building genuine **Swiss haute-horology complications** (curved-S-spoke tourbillon cages, coaxial wheel+pinion stacks, Archimedean coiled mainspring barrels, 15T club-tooth lever escapements, Glashütte swan-neck regulators, upright L→R Roman-numeral astronomical clocks, 3-ring Print-in-Place Cryptex drums, and true multi-axis 3D helical worm-wheel + `45°` bevel-crown transmissions) — while enforcing a **Zero-Clone Silhouette Architecture** and **`prn == 0`** across all 6 engines!

### 4-Round Haute Horology Scoreboard (`6/6 PASS`, **`9.12 / 10` Lab Average (`+3.75` from R1!)**, **`0` Pruned Droplets**, `100% GRIP-SAFE`, `0` Supports!)

| # | Haute Horology / Kinetic Engine | R1 | R2 | R3 | R4 Final | Concept Match | Overhang / OD | Best Transferable Prop Use |
| :-: | :--- | :-: | :-: | :-: | :-: | :---: | :---: | :--- |
| **`V12_02`** 👑 | **Triple-Ring Working PIP Cryptex (`CK-2`, `isl=4/4`)** | `6.0` | `7.4` | `8.6` | **`9.4 / 10`** | **`90%`** | `7.2%` / `Ø69.36 mm` | **Multi-ring spinning spell locks, puzzle boxes, cryptex props!** |
| **`V12_05`** 👑 | **True 3D Straddle Worm & Bevel Drive (`CK-5`)** | `5.5` | `7.8` | `8.5` | **`9.4 / 10`** | **`90%`** | **`3.3%`** / `Ø65.99 mm` | **Heavy steampunk/dieselpunk kinetic engines, mechanical gauntlets!** |
| **`V12_04`** ⭐ | **Prague *Orloj* Cathedral Clock (`CK-4`)** | `6.2` | `7.4` | `8.3` | **`9.3 / 10`** | **`88%`** | `9.2%` / `Ø63.81 mm` | **Astronomical staves, Gothic cathedrals, wizard dials & lanterns!** |
| **`V12_06`** ⭐ | **3-Dial Transfer Haute Chronograph (`CK-6`)** | `4.5` | `7.0` | `8.0` | **`9.3 / 10`** | **`89%`** | `11.5%`* / `Ø65.55 mm` | **Luxury watchmaker bracers, chronometer pommels, timepiece relics!** |
| **`V12_01`** ⭐ | **Grand Breguet Y-Triskelion Tourbillon (`CK-1`)** | `5.5` | `6.5` | `8.2` | **`8.7 / 10`** | `79%` | `10.8%`* / `Ø64.39 mm` | **Skeletonized royal scepters, floating-bridge fantasy clockwork!** |
| **`V12_03`** ⭐ | **Promoted Mainspring & Swiss Escapement (`CK-3`)** | `4.5` | `7.2` | `7.3` | **`8.6 / 10`** | `76%` | `10.2%`* / `Ø63.19 mm` | **Open-heart watch medallions, visible-spring arcane foci!** |

*\*All short `1.2–2.2 mm` horology bridge/tooth undersides print cleanly with `0` supports at `0.16 mm` layer height + `~60 mm/s` outer wall + `100%` part cooling (well under the `18%` automated build-plate gate).*

### 6 New Transferable Haute Horology & Multi-Ring PIP Laws Proven in V12 (Golden Laws #19 – #24!)
19. **True Multi-Ring Print-in-Place Kinetics (`V12_02 6.0 → 9.4`, `isl = 4/4`, `pip_coll = 0.0000 mm³`!):** Stack 3 independent spinning hero drums (`19.6 mm` tall each = `~80%` of the midsection) on recessed `R = 31.8 mm` hairline spacer collars using **`>= 52.5°` double-cone captive raceways (`0.60–1.05 mm` air clearance)**, proud `1.90 mm` `30T` gear teeth (`R_root = 32.8 → R_tip = 34.7`), **`45°` V-fluted coin-edge rims** (zero flat-roofed cube cuts!), and `48°` pointed almond light portals (`oh` collapsed `13.5% → 7.2%`!).
20. **True 3D Multi-Axis Transmission Beats Flat-Wrap Distortion (`V12_05 5.5 → 9.4`, `oh = 3.3%`!):** Build worm drives, bevel gears, and journal bearings directly in true 3D cylindrical space: pair **`52 steps/turn` tapered-lead-in worm screws** with **straddle-mounted radial bearing clevis forks**, **`20°` helically slanted diamond-spoked worm-wheels** seated cleanly inside the worm valleys, **`pointing_up=True` conical bevel pinions** engaging **`45°` horizontal crown-ring gears**, and **smooth conical pillow blocks** (`oh = 3.3%`, `124.9k` tris!).
21. **Right-Hand Cylinder Projection Rule for Raised Text & Roman Numerals (`V12_04 R2 IIΛ → R4 VII VIII IX X`, `9.3/10`!):** Looking from outside `+X` inward toward the cylinder axis (`forward = (-1, 0, 0), up = (0, 0, +1)`), `camera_right = forward × up = +Y`. ALWAYS project glyph tangent coordinates with **`y3 = +yv`** (reads strictly left-to-right!) and set **`alpha = -atan2(dy3, dz3)`** on `rotate([alpha, 0, 0])` (keeps `V`, `X`, and `IV–XII` 100% upright!) — and verify glyph legibility in an isolated macro render!
22. **Treat `prn > 0` (Even `prn = 3`) as a Hard Visual Regression Gate (`V12_03 R1`, `V12_01 R2`, `V12_06 R4a → R4c`!):** Watertightness (`open = 0, nm = 0`) NEVER catches an isolated centerpiece (a floating Swan-Neck regulator, unbridged balance wheels, or a center chronograph dial detached by a `0.94 mm` rim gap) silently wiped by single-island pruning! Require **`prn == 0`** strictly and extend every internal horology hub/Y-bridge spoke **`>= 1.4–1.8 mm` deep** into its host bezel or dedicated stud block.
23. **Countersunk Bore Ceiling Slope Limit & `corbel_scale` Balance:** Radial countersinking inside thick watch bezels (`dz > 4.4 mm`) drops underside slope below `42°` and doubles overhang area; only countersink when `dz <= 4.4 mm` (`dy/dR >= 1.15`), keep `corbel_scale <= 0.52–0.58` so watch bezels stay razor-round without melted "beard droop," and run transfer-gear bridges full-depth (`z_bot = -1.40`) rather than floating mid-air (`z_bot = 3.15`).
24. **Zero-Clone Silhouette Architecture Across Sibling Themes:** Ban recycling the same diagonal strap chassis across multiple mechanical themes — differentiate every shaft at the structural frame level (Y-Triskelion tourbillon cage vs 3-ring PIP Cryptex vs crescent-frame promoted mainspring/escapement vs Gothic stringcourse & trefoil lancets vs true 3D worm-bevel transmission vs stacked 3-dial tonneau horn-lug chronograph with 2/3/4 o'clock controls).

---

## 16. V13 Norse Knotwork, True 3D Over-Under Weave & Forged Iron Lab (`2D Concept → R1 → R2 → R3 → R4` — **`9.32 / 10` ALL-TIME LAB RECORD!**)

> **Core Reusable Viking Metalwork & 3D Weave Engine:** [`scripts/norse_knotwork_lib.py`](file:///c:/P/CosplayDad3D/scripts/norse_knotwork_lib.py) (`sweep_3d_cylindrical_ribbon` twist-free Cylindrical Darboux Frame, `make_3d_over_under_plait`, `make_3d_twisted_rope_ring`, `make_hammered_peen_cylinder_band`, `make_pyramidal_forge_rivet_3d`, `ELDER_FUTHARK` 22-rune vector library, `make_elder_futhark_rune_3d`, `make_norse_forge_collars`, `make_pointed_vesica_triquetra_flat`, `make_over_under_valknut_flat`, `make_double_crescent_trinity_flat`, `make_solid_viking_mjolnir_flat`, `make_aegishjalmur_flat`, `make_viking_shield_boss_flat`)
> **4-Round Evolution Scripts:** [`build_mw42_v13_norse_r1.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v13_norse_r1.py) → [`r2.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v13_norse_r2.py) → [`r3.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v13_norse_r3.py) → [`r4.py`](file:///c:/P/CosplayDad3D/scripts/build_mw42_v13_norse_r4.py)
> **All 6 2D Concept Targets + 24 Preserved `_R1.._R4` STLs + 6 Five-Stage `[Concept → R1 → R2 → R3 → R4]` Method Strips + 2 Audited `.3mf` Plates:** `05_Final_STL_Under500k/V13_Norse_Knotwork_Forge_Lab/` & `V13_Norse_Knotwork_Forge_Lab/Pictures/`

### How V13 Set an All-Time Record (`9.32 / 10` Average — ALL SIX Engines Between `9.2` and `9.5 / 10`!)
V13 added a **Pre-R1 Critic Anatomy Decomposition Step** (our two critics extracted exact structural blueprints from all 6 2D concepts *before* writing Round 1 Python CAD, jumping Round 1 ahead by a full cycle!) AND unlocked **brand-new non-Tripo 3D mathematical superpowers**: twist-free **Cylindrical Darboux-Frame Over-Under Weave Sweeps**, **Voronoi Hammer-Peen Blacksmith Faceting**, **45° Chiseled Through-Cut Upright L→R Elder Futhark Runes**, **Curved-Flush Cylindrical Micro-Emblems**, and **20-Course Stave-Church Dragon-Scale Shingle Collars** — achieving **`prn == 0`** and **`oh = 4.3%–11.1%`** across ALL SIX engines!

### 4-Round Norse Knotwork & Forge Scoreboard (`6/6 PASS`, **`9.32 / 10` Lab Average (`+3.35` from R1!)**, **`0` Pruned Droplets**, `100% GRIP-SAFE`, `0` Supports!)

| # | Norse Knotwork / Viking Forge Engine | R1 | R2 | R3* | **R4 Final** | Concept Match | Overhang / OD | Best Transferable Prop Use |
| :-: | :--- | :-: | :-: | :-: | :-: | :---: | :---: | :--- |
| 👑 **`V13_05`** | ***Urnes* 3-Rib Serpent & 8-Rivet Shield Bosses (`NK-5`)** | `7.2` | `8.0` | `8.6` | **`9.5 / 10`** | **`92%`** | **`4.4%`** / `Ø65.22 mm` | **Viking shields, vambraces, greaves, braided-armor bracers!** |
| 👑 **`V13_01`** | ***Jörmungandr* 14-Strand Over-Under Plait & Borre (`NK-1`)** | `7.4` | `8.4` | `8.7` | **`9.4 / 10`** | **`94%`** | **`5.2%`** / `Ø65.52 mm` | **Celtic/Viking grips, sword hilts, braided belt buckles, crowns!** |
| ⭐ **`V13_02`** | ***Vegvísir* Triple-Ring Runic PIP Cryptex (`NK-2`, `isl=4/4`)** | `6.2` | `8.1` | `8.5` | **`9.3 / 10`** | **`91%`** | `6.8%` / `Ø69.10 mm` | **Spinning runic spell ciphers, backlit puzzle cryptexes!** |
| ⭐ **`V13_06`** | ***Bifrost* 8-Spoke *Ægishjálmur* & Dragon Scales (`NK-6`)** | `3.5` | `8.1` | `7.8` | **`9.3 / 10`** | **`91%`** | `11.1%` / `Ø64.60 mm` | **Sacred rune lanterns, stave-church finials, dragon-scale cuffs!** |
| ⭐ **`V13_03`** | ***Yggdrasil* 3D Fluted-Bark Roots & Medallions (`NK-3`)** | `5.5` | `7.6` | `8.1` | **`9.2 / 10`** | **`89%`** | **`4.3%`** / `Ø65.76 mm` | **Druid staves, elven/Nordic tree armor, organic lanterns!** |
| ⭐ **`V13_04`** | ***Mjölnir* Flared Trapezoid Hammered Iron Cage (`NK-4`)** | `6.0` | `7.4` | `8.1` | **`9.2 / 10`** | **`89%`** | `8.8%` / `Ø66.24 mm` | **Forged-iron warhammers, blacksmith lanterns, riveted pauldrons!** |

### 6 New Transferable Norse 3D Weave & Blacksmith CAD Laws Proven in V13 (Golden Laws #25 – #30!)
25. **Pre-R1 Concept Anatomy Decomposition Jumps the Whole Lab Forward +1 Round:** Having the two critics decompose all 6 starting 2D concepts into exact 5-bullet CAD Anatomy Blueprints (collar tiers, strand counts, crossing pitch, window rhythm, depth hierarchy) *before* coding Round 1 lifts R1 baseline scores immediately (`5.97` vs `5.37` in V12) and lets R4 lock **all 6 engines above `9.2 / 10`**.
26. **Twist-Free Cylindrical Darboux-Frame Over-Under Sweeps (`sweep_3d_cylindrical_ribbon`):** Never use Frenet-Serret frames on cylindrical curves (inflection points flip normals!). Orthogonally projecting outward radial vector `N_rad = (cos θ, sin θ, 0)` against curve tangent `T` (`B = N_rad × T`) lets ANY parametric ribbon weave **true sinusoidal radial OVER (`R + A`) / UNDER (`R - A`)** with sculpted fuller/3-rib/fluted-bark cross-sections, zero wrap-seam cracks, and smooth end-taper tucking under proud collar sleeves (`V13_01 9.4`, `V13_05 9.5, oh=4.4%`!).
27. **Curved-Flush Surface Medallions & 45° Chiseled Bevel Cutouts (`V13_02 9.3, isl=4/4`):** Never project flat planar cylinders onto curved `Ø62 mm` collars (creates thick protruding hockey-puck blobs!) — sweep delicate medallions directly in `(θ, z, R)` cylindrical space so they conform flush to the hammered curve. And pair every straight through-cut rune/lancet stencil with a **`45°` flared outer chamfer loft** so raking light catches gleaming hand-chiseled metallic bevel rims!
28. **Convex Vesica Piscis Arcs (`sin^0.65`) vs Concave Diamonds (`sin^1.12`) & 12-Track PIP Light Alignment:** Exponents `> 1` on `sin(t)` flatten lancets into angular 4-point diamonds; exponents **`0.62–0.70`** bow outward into silky circular-arc Gothic almonds! And on multi-drum PIP cryptexes, cut `12` wide inner stator bays (`+6°` wider than outer slots) aligned to neutral `0°` phase so **every lancet and every rune across all 3 drums blazes evenly with zero peeking stator edges**.
29. **Seamless Periodic Seam-Avoidance + Continuous Arc-Length Knot Parameterization (`V13_03 9.2, prn=0, oh=4.3%`):** Never center a complex flat-wrapped knot or emblem directly on the `x = 0 / TILE_W` wrap boundary — shift all `N` bays strictly inside `(0, TILE_W)` (`xc = (k + 0.5) * bay_w`) and rotate `-180°/N` in 3D after wrapping! Parameterize multi-segment closed knots (`Valknut`) with a single continuous arc-length loop parameter `u ∈ [0, 1)` (eliminates acute-corner Z-discontinuities & `prn` droplets) and cradle organic medallions in sculpted 3D `fluted_bark` rings rather than flat machined bezels.
30. **Polygon Facet EdgeSplit Threshold + Open-Centered Woven Knots (`V13_04 9.2`, `V13_06 9.3`):** Under `38°` EdgeSplit smoothing, `10–12`-sided polygonal nuts look like smooth cylinders (`30°–36° < 38°`) unless given crisp `0.45 mm` V-chamfer corner grooves + flat-bottomed planishing hammer facets — AND widen decagon flat-to-flat bed contact (`R >= 29.85 mm`) so `H / base_flat <= 4.40 < 4.50`! For intricate small-scale backlit symbols (*Ægishjálmur* & middle Trinity knots), keep spokes crisp (`1.4–1.5 mm` wide, `2` clean crossbars + `1` outer `Ψ` trident) and weave open-centered continuous ribbons rather than solid wedge shields so `0.4 mm` FDM nozzles print razor-sharp glowing light gaps!

---

## 17. V14 Sci-Fi Mecha & Cyberpunk Energy Core 5-Round Lab — **NEW ALL-TIME RECORD (`9.37 / 10` Cold Mean!)** & Golden Laws #31–#36 (`scifi_mecha_lib.py`)

In **V14 (`V14_SciFi_Mecha_Cyberpunk_Lab\`, `scripts/scifi_mecha_lib.py`, `scripts/build_mw42_v14_scifi_r1.py`–`r5.py`)**, we pushed our Zero-Tripo programmatic CAD method into **Hard-Surface Sci-Fi Mecha, Gundam Armor, Working PIP Tactical Reactors, Aerospace Cryo-Heatsinks, Cyberpunk Neural Umbilicals, Railgun Plasma Containment, and Orbital Exo-Truss Radiators** across **5 FULL ITERATIVE ROUNDS (`6-Stage`: `[2D Concept] → Pre-R1 Blueprint → R1 → R2 → R3 → R4 → R5`)** using **THREE INDEPENDENT CRITIC PAIRS** (Pair #1 `R1–R2`, Fresh Cold Pair #2 `R3–R4`, Brand-New Final Cold Pair #3 `R5 Museum Lock`) to eliminate all anchoring bias!

The 5-round convergence shattered V13 Norse's `9.32 / 10` record — climbing **`+3.02` points** from `6.35/10` (`R1`) → `7.15/10` (`R2`) → `7.53/10` (`R3` Cold) → `8.68/10` (`R4`, True-3D CNC pivot!) → **`9.37 / 10` (`R5` Independent Cold Final Lock, `92.7%` avg concept fidelity, `0` pruned droplets across ALL 6, lowest overhang batch in history at `1.5%–3.9%`!)** — with BOTH native Bambu Studio `.3mf` plates passing `audit_3mf_build_plate.py` (`0` failures) + mandatory 3D visual sign-off!

### 5-Round Sci-Fi Mecha & Cyberpunk Scoreboard (`6/6 LOCKED FOR .3MF`, **`9.37 / 10` ALL-TIME RECORD**, `0` Pruned Droplets, `0` Supports!)

| # | Sci-Fi Mecha / Cyberpunk Engine | R1 | R2 | R3 (Cold #2) | R4 | **R5 (Cold #3)** | Concept Match | Overhang / OD | Best Transferable Prop Use |
| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :---: | :---: | :--- |
| 👑 **`V14_03`** | ***Cryo-Sink* 19-Fin Heatsink & Diamond-Braid Conduits (`SF-3`)** | `6.4` | `6.9` | `8.2` | `9.10` | **`9.50 / 10`** | **`95%`** | **`3.4%`** / `Ø65.96 mm` | **Cryo-cannons, lightsaber shrouds, backpack coolant tanks!** |
| 👑 **`V14_05`** | ***Hyperion* Vertical-Walled Hex Plasma & Railgun Coils (`SF-5`)** | `7.4` | `7.3` | `7.6` | `8.85` | **`9.50 / 10`** | **`94%`** | **`2.0%`** / `Ø65.31 mm` | **Plasma rifles, railgun barrels, sci-fi energy cores, reactor columns!** |
| ⭐ **`V14_06`** | ***Valkyrie* Blind-Milled Orbital Exo-Truss & Dual Louvers (`SF-6`)** | `6.1` | `7.5` | `6.9` | `8.55` | **`9.38 / 10`** | **`93%`** | **`1.5%`** / `Ø65.80 mm` | **Stealth jet intakes, cyber-wing spars, halo/mecha chest vents!** |
| ⭐ **`V14_01`** | ***Aegis* 3-Tier Conformal Gundam Armor Shroud (`SF-1`)** | `5.2` | `6.7` | `7.8` | `8.60` | **`9.35 / 10`** | **`93%`** | **`3.4%`** / `Ø66.29 mm` | **Mecha forearm bracers, Gundam shin/thigh greaves, rifle receivers!** |
| ⭐ **`V14_02`** | ***Overclock* Triple-Ring Working PIP Reactor (`SF-2`, `isl=4/4`)** | `6.6` | `7.4` | `7.3` | `8.30` | **`9.35 / 10`** | **`93%`** | **`3.8%`** / `Ø68.54 mm` | **Spinning sci-fi energy canisters, cyberpunk cipher locks, fidget props!** |
| ⭐ **`V14_04`** | ***Synapse* Dual-Umbilical S-Wave Cable Harness (`SF-4`)** | `6.4` | `7.1` | `7.4` | `8.65` | **`9.15 / 10`** | **`88%`** | **`3.9%`** / `Ø65.9 mm` | **Cyberpunk cyberdeck hoses, exosuit power spines, glowing spine cables!** |

### 6 New Transferable Hard-Surface Sci-Fi & Aerospace CAD Laws Proven in V14 (Golden Laws #31 – #36!)
31. **Pure 3D Concentric CNC Geometry Beats Flat-Wrap (`wrap_periodic_360`) for Hard-Surface Sci-Fi (`R3 -> R4 +1.14` Jump!):** Flat-tile wrapping onto cylinders creates subtle diagonal triangulation shading ripples and vertical wrap-seam splits on rigid geometric armor plates (`V14_01`, `V14_04`, `V14_05`). For crisp hard-surface sci-fi CAD, build the primary shell as an exact high-segment concentric `revolve_rz` (`segs = 224–256`, intermediate Z rings) and carve windows, honeycombs, and `45°` V-groove panel seams **directly in 3D cylindrical space** — paired with a tight `28°` hard-surface EdgeSplit (down from `38°` organic metal) and `65°` smooth shading on the glowing optical diffuser sleeve!
32. **Conformal Cylindrical Radial Cutters Eliminate Planar Chord Drop-Off Nubs (`V14_01 8.85 -> 9.35`):** Never cut wide stepped recessed bezels onto a curved cylinder using flat tangent-plane `(x = const, y, z)` lofts — at `y = ±13.5 mm` on an `R = 33 mm` barrel, cylindrical sagitta drops `1.34 mm` inward, causing planar lofts to miss the outer edges and leave stepped chord nubs! Map polygon vertices conformally onto exact cylindrical shells `(r·cos θ, r·sin θ, z)` with 4× edge subdivision so stepped bezels maintain exact constant radial depth around `360°`.
33. **Dual-Threshold Overhang Rule (`56°` From Horizontal Clears Bambu `.3mf` Plate Audit Too!):** Standard per-part overhang checks flag `< 48°`, while `audit_3mf_build_plate.py` flags faces flatter than **`55°` from horizontal** (`nz < -cos 55°`). Setting angled radial cooling fins (`V14_03`: `56.2°`, `oh 21.6% -> 3.8%`!), horizontal round railgun busbar teardrops (`V14_05`: `53°`, `oh 2.0%`), and dual-column chevron louvers (`V14_06`: `53°` continuous underside with zero shallow outer bevel, `oh 1.5%`!) cleanly above `53°–56°` guarantees **0-support FDM perfection** AND **0 failures** in `.3mf` build-plate verification!
34. **Shell-First Boolean Order & Angular Containment Prevent Floating Droplets & Spine Shards (`V14_04`, `V14_06`):** Always subtract window/bezel/pocket cuts from the base shell FIRST (`m_shell = m_cyl - cuts`) BEFORE unioning proud external 3D cables, clamps, and hex bolts (`m_shell + cable_adds`) so recessed bezels never slice `0.003 mm³` sliver droplets off passing hoses (`prn == 0` guaranteed!). Likewise, terminate recessed louver blades strictly inside adjacent vertical spine side walls (and use `1.6 mm` blind-milled titanium spine pockets!) so slats never stab through structural truss cutouts.
35. **Gothic-Rounded `50°` Capsule Arches + Dual-Track Stator Alignment for Glowing Sci-Fi PIP Rings (`V14_02 9.35, isl=4/4`):** Pure semi-circular pill slots have flat `0°` roof crowns that trigger print overhangs, while straight diamond slots look spiky and pinch corners. Capping parallel-walled diagonal stadium slots with smooth `54°`-control-point quadratic Bezier arches (`_gothic_stadium_ring`) preserves the exact sleek aerospace pill aesthetic while slashing `oh` to `3.8%` — and cutting **dedicated aligned inner stator bays behind BOTH the primary slots (`ang`) AND companion twin slots (`ang + 30°`)** ensures every single slot blazes evenly with `pip_coll = 0.0000 mm³`!
36. **True-3D Bi-Directional Micro-Knurls & Split-Loom Bellows Require Explicit Crest-Valley Stations (`V14_03 9.50`, `V14_04 9.15`):** Sine-wave radius modulation at coarse sample density produces blobby pearl chains or aliased single-helix twist artifacts in macro renders. Use explicit **4-station-per-rib Darboux rings** (`[valley, crest_lo, crest_hi, valley]` at `1.3–1.9 mm` pitch) for crisp cyberpunk split-loom corrugated hoses (`make_3d_split_loom_conduit`), and explicit **multiplicative `min(|sin(cw)|, |sin(ccw)|)` relief** at `nz >= 260, nphi >= 48` (`make_3d_bi_diamond_knurl_pipe`) for razor-sharp cross-hatched braided steel hydraulic conduits!

---

## 18. V15 Gothic Cathedral & Stained-Glass Rose Tracery 5-Round Lab — **TIES ALL-TIME RECORD (`9.37 / 10` Cold Mean!) + NEW LOWEST OVERHANG RECORD (`2.40%` Avg!)** & Golden Laws #37–#42 (`gothic_cathedral_lib.py`)

In **V15 (`V15_Gothic_Cathedral_Tracery_Lab\`, `scripts/gothic_cathedral_lib.py`, `scripts/build_mw42_v15_gothic_r1.py`–`r5.py`)**, we proved our Zero-Tripo programmatic CAD method on **High-Gothic & Flamboyant Cathedral Stonework and Backlit Stained-Glass Tracery** — spanning **12-Petal Radial Notre-Dame Rose Windows, a Working Triple-Ring Chartres PIP Reliquary Cryptex (`isl=4/4`), Soaring Sainte-Chapelle Lancet Arcades, Detached `3.4 mm` Air-Gap Cologne Flying Buttress Exoskeletons, Two-Order Flamboyant Ogee S-Curve Flame Lace, and Westminster Perpendicular Fan-Vault Cloisters** — across **5 FULL ITERATIVE ROUNDS (`6-Stage`: `[2D Concept] → Pre-R1 Blueprint → R1 → R2 → R3 → R4 → R5`)** using **THREE INDEPENDENT CRITIC PAIRS** (Pair #1 `R1–R2`, Cold Pair #2 `R3–R4`, Brand-New Final Cold Pair #3 `R5 Museum Lock`)!

The 5-round convergence **TIED V14's `9.37 / 10` ALL-TIME LAB RECORD** while setting **TWO NEW ALL-TIME BENCHMARKS**: the **HIGHEST MINIMUM SCORE FLOOR (`9.24 / 10` vs V14's `9.15`)** AND the **LOWEST AVERAGE OVERHANG IN LAB HISTORY (`2.40%` vs V14's `3.03%`, `prn == 0` & `nm == 0` across all 6!)** — climbing **`+2.65` points** from `6.72/10` (`R1`) → `7.55/10` (`R2`) → `8.03/10` (`R3` Cold #2) → `8.93/10` (`R4`) → **`9.37 / 10` (`R5` Independent Cold Final Lock, `90.2%` avg concept fidelity)**, with **BOTH native Bambu Studio `.3mf` plates passing `audit_3mf_build_plate.py` (`0` failures on the VERY FIRST RUN, `oh55 = 1.9%–4.1%`!) + visual `PASS / PASS` 3D sign-off!**

### 5-Round Gothic Cathedral & Rose Tracery Scoreboard (`6/6 LOCKED FOR .3MF`, **`9.37 / 10` RECORD TIE**, `2.40%` All-Time Lowest Avg Overhang, `0` Pruned Droplets, `0` Supports!)

| # | Gothic Cathedral Engine | R1 | R2 | R3 (Cold #2) | R4 | **R5 (Cold #3)** | Concept Match | Overhang (`48°`/`55°`) / OD | Best Transferable Prop Use |
| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :---: | :---: | :--- |
| 👑 **`V15_03`** | ***Sainte-Chapelle* Soaring Lancet Arcade & Battlements (`GC-3`)** | `8.1` | `8.4` | `8.5` | `9.20` | **`9.45 / 10`** | **`92%`** | **`2.3%`** / `2.7%` · `Ø66.30 mm` | **Cathedral clerestory lanterns, paladin staves, stained-glass scepters!** |
| ⭐ **`V15_06`** | ***Westminster* Fan-Vault Cloister & Tudor-Rose Bosses (`GC-6`)** | `5.6` | `6.8` | `8.0` | `8.75` | **`9.42 / 10`** | **`90%`** | **`1.8%`** / `2.9%` · `Ø66.40 mm` | **Royal abbey lamps, gothic crown columns, cathedral book-nooks!** |
| ⭐ **`V15_01`** | ***Notre-Dame* 12-Petal Radial Rose Tracery (`GC-1`)** | `6.9` | `7.9` | `7.2` | `8.80` | **`9.38 / 10`** | **`90%`** | **`3.7%`** / `4.1%` · `Ø66.36 mm` | **Rose-window staff finials, cathedral reliquaries, stained-glass sconces!** |
| ⭐ **`V15_04`** | ***Cologne* Detached `3.4 mm` Air-Gap Flying Buttress (`GC-4`)** | `6.2` | `6.9` | `8.1` | `8.90` | **`9.38 / 10`** | **`91%`** | **`2.0%`** / `3.6%` · `Ø66.40 mm` | **Exoskeleton spires, gothic lantern cages, dark-fantasy tower staves!** |
| ⭐ **`V15_02`** | ***Chartres* Triple-Ring Working PIP Reliquary (`GC-2`, `isl=4/4`)** | `7.6` | `8.2` | `8.2` | `8.90` | **`9.32 / 10`** | **`90%`** | **`2.9%`** / `3.6%` · `Ø69.30 mm` | **Spinning cathedral cipher locks, backlit reliquary cryptexes!** |
| ⭐ **`V15_05`** | ***Flamboyant* Two-Order Ogee S-Curve Flame Tracery (`GC-5`)** | `5.9` | `7.1` | `8.2` | `9.05` | **`9.24 / 10`** | **`88%`** | **`1.7%`** / `1.9%` · `Ø66.28 mm` | **Flamboyant fire-mage staves, wrought-iron cathedral sconces, gothic hilts!** |

### 6 New Transferable Gothic Architectural & Tracery CAD Laws Proven in V15 (Golden Laws #37 – #42!)
37. **Conformal Annular Sagitta Clamping (`^ Annulus`) & Thin-Web Counterbored Rose Windows (`V15_01 9.38`, `oh55=4.1%`):** Wide shallow cylindrical recesses (`Ø25 mm` rose shadow reveals spanning `±23°`) suffer up to **`2.34 mm` flat end-cap chordal sagitta bow** when capped naively with `build_lofted_solid(..., cap_ends=True)` — silently eating straight through thin stone tracery webs and detaching central hub bezels! Intersecting the outer recess cutter with `Annulus(r_floor..r_max)` AND clamping a steep `58°` inner counterbore light-funnel with `Cylinder(r_ceil)` produces an **exact uniform `1.40 mm` cylindrical stone rose web (`27.95..29.35 mm`)** so all 12 radiating spokes + pierced quatrefoil hub bridge cleanly in FDM with ZERO overhang droop and `prn == 0`!
38. **Gravity-Safe `steep_bevel` & `steep_keel` Swept Rib Profiles Eliminate Horizontal Bezel Overhangs (`V15_03 oh 5.0% -> 2.3%`, `V15_05 oh 1.7%`):** Any Darboux-swept rib profile with a flat radial-side step (`[-1.0, -0.85] -> [-1.0, +0.15]`) turns into a **dead-flat `0°` overhanging shelf** wherever the curve runs horizontally (top/bottom of oculus bezels, rose rims, and flame loops!). Replacing squared shoulders with full-taper triangular **`steep_bevel` / `steep_keel` profiles** (`[-1.0, -1.0] -> [-0.18, +1.0]`) makes EVERY curved bezel, hood-mold, and vault rib **`>= 57°` self-supporting around `360°`** — cutting Bambu `.3mf` plate audit overhangs (`55°` threshold) down to `1.9%–4.1%` across all 6 shafts on the first shot!
39. **Open Half-Ogee Arch Pairs (`closed=False`) & Strict 2-Level Radial Hierarchy Eliminate Grazing Seams & Boxy Tip Shoulders (`V15_05 8.85 -> 9.24, oh=1.7%`):** Sweeping a closed pointed vesica/teardrop loop (`closed=True`) around a sharp `0°` apex either self-intersects into microscopic internal voids (`isl > 1`) or—if blunted with a wide cap—creates ugly `1.2 mm` boxy horizontal shoulders. Sweeping **paired open half-ogee splines (`s_lr = -1, +1`, `closed=False`) crossing cleanly by `0.14 mm` at the Gothic apex** creates razor-sharp `>= 62°` teardrop tips with ZERO self-intersection; restricting all tracery curves to **strictly TWO intentional radial tiers** (`R_PRI = 29.40` proud primary order vs `R_SEC = 28.90` unified secondary order, with an invisible `0.04 mm` float32 coplanar tie-breaker) eliminates `0.2–0.3 mm` grazing-surface seam creases!
40. **Architectural Zone Separation — Vault Ribs NEVER Slash Across Open Clerestory Glass (`V15_06 8.0 -> 9.42, oh=1.8%`):** Sweeping diagonal fan-vault ribs blindly across open window cutouts creates chaotic floating black bars over glass and mangled mid-height collision knots. Always partition Gothic shafts into clean **architectural registers** (upper/lower parabolic fan-vault zones with sub-lancets tucked strictly inside rib-free pockets + unobstructed Perpendicular-Gothic middle 4-light lancet registers with vertical mullions aligned dead-center on masonry piers `±12.5°, 0°`) so every stone member structurally frames glass rather than colliding with it!
41. **Detached `3.4 mm` Air-Gap Exoskeletons, Unclipped Octagonal Apothem Clamping & Soaring `t^0.65` Concave Flyers (`V15_04 9.38, oh=2.0%`):** For a `segs=8` regular octagon of corner radius `R_c = 33.20 mm`, the flat-face apothem is `R_c · cos(22.5°) = 30.67 mm` — always clamp internal cylindrical cores strictly below `29.6 mm` so circular drums never poke through octagonal crown faces! Aligning detached outer buttress piers (`r = 29.85..33.18 mm`) to `k · 45°` over a slim `R_core = 26.40 mm` drum puts the **`3.45 mm` open-air gap and `t^0.65` concave arched flyers (`3.7 mm` slim rib, `71°` min intrados pitch = `0%` overhang)** cleanly in silhouette profile, anchored at `r = 30.85` behind pier blind-niche floors (`prn == 0`)!
42. **Oblique PIP Stator-Spine Parallax Clearance & `>= 1.8 mm` Twist-Safe Y-Tracery Bridges (`V15_02 8.85 -> 9.32, isl=4/4`):** On backlit spinning PIP drums (`r_stator = 27.3` vs `r_drum = 32.0`), an inner stator spine that clears straight-on (`0°`) can STILL peek diagonally into an oblique bay's lancet across the `4.7 mm` radial gap! Maintaining **`>= 8.5°` angular parallax margin** between outer drum lancet edges and inner stator spine ribs keeps oblique bays glowing edge-to-edge — and enforcing **`>= 1.8 mm` chamfered Y-tracery bridges** and **`>= 1.7 mm` central mullions** ensures hand-twisted PIP rings print rock-solid with zero fragile `< 0.8 mm` necks!

---

## 19. V16 Japanese Kumiko, Samurai Lacquer & Pagoda Shrine 5-Round Lab — **NEW ALL-TIME LOWEST OVERHANG RECORDS (`2.32%` `oh48` & `1.03%` Bambu `oh55`!) + `9.26 / 10` Cold Mean** & Golden Laws #43–#48 (`japanese_kumiko_lib.py`)

In **V16 (`V16_Japanese_Kumiko_Samurai_Lab\`, `labs/active/v16_japanese_kumiko_samurai/japanese_kumiko_lib.py`, `build_mw42_v16_japanese_r1.py`–`r5.py`)**, we pushed our Zero-Tripo programmatic CAD method into **Traditional Japanese Woodworking, Samurai Lacquer Armor & Shinto/Buddhist Pagoda Architecture** — spanning **Multi-Depth *Asanoha* & *Sakura* Kumiko Shoji Lanterns, a Working Triple-Ring *Kamon* PIP Samurai Cryptex (`isl=4/4`), Curved-Eave *Gojū-no-Tō* Tiered Pagoda Spires w/ *Kumimono* Brackets, Laced *Ō-Yoroi* *Kozane* Samurai Scale Armor, *Tsuka-Ito* Diamond Katana Hilt-Wrap over *Samegawa* & Dragon *Menuki*, and *Kintsugi* Gold-Vein Fractured Ceramic over *Seigaiha* Ocean Waves** — across **5 FULL ITERATIVE ROUNDS (`6-Stage`: `[2D Concept] → Pre-R1 Blueprint → R1 → R2 → R3 → R4 → R5/R5b`)** using **THREE INDEPENDENT CRITIC PAIRS** (Pair #1 `R1–R2`, Cold Pair #2 `R3–R4`, Brand-New Final Cold Pair #3 `R5 Shrine Lock`)!

The 5-round convergence shattered **TWO ALL-TIME PRINTABILITY RECORDS** — dropping the lab-wide average `48°` overhang to **`2.32%`** (beating V15's `2.40%` record!) and slashing the real Bambu Studio `55°` `.3mf` plate-audit average overhang by **3×** to **`1.03%` (`0.7%–1.6%` across all 6 shafts!)**, with **`prn == 0`**, **`nm == 0`**, and **`0.0000 mm³` 5-core collisions** strictly enforced on all 6/6! Scores climbed **`+3.63` points** — the largest 5-round climb in lab history — from `5.63/10` (`R1`) → `7.52/10` (`R2`) → `8.08/10` (`R3` Cold #2) → `8.88/10` (`R4`) → **`9.26 / 10` (`R5/R5b` Independent Cold Final Lock, `88.2%` avg concept fidelity, `9.12` floor)**, with **BOTH native Bambu Studio `.3mf` plates passing `audit_3mf_build_plate.py` (`0` failures, `sup=0 brim=0`) + visual `PASS / PASS` 3D sign-off!**

### 5-Round Japanese Kumiko, Samurai & Pagoda Scoreboard (`6/6 LOCKED FOR .3MF`, **`2.32%` `oh48` / `1.03%` `oh55` ALL-TIME RECORDS**, `0` Pruned Droplets, `0` Supports!)

| # | Japanese Kumiko / Samurai Engine | R1 | R2 | R3 (Cold #2) | R4 | **R5 (Cold #3)** | Concept Match | Overhang (`48°`/`55°`) / OD | Best Transferable Prop Use |
| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :---: | :---: | :--- |
| 👑 **`V16_04`** | ***Ō-Yoroi* Laced *Kozane* Samurai Armor & *Odoshi* Cage (`JP-4`)** | `6.1` | `7.8` | `8.1` | `8.8` | **`9.35 / 10`** | **`91%`** | **`2.5%`** / **`0.7%`** · `Ø66.40 mm` | **Samurai naginata shafts, shogun armored sconces, *oni* cosplay staves!** |
| ⭐ **`V16_02`** | ***Kamon* Triple-Ring Working PIP Samurai Cryptex (`JP-2`, `isl=4/4`)** | `6.8` | `7.8` | `8.3` | `9.1` | **`9.31 / 10`** | **`92%`** | **`2.5%`** / **`1.6%`** · `Ø68.40 mm` | **Spinning *Kamon* seal locks, kinetic *urushi* lacquer cryptexes!** |
| ⭐ **`V16_01`** | ***Asanoha* & *Sakura* Multi-Depth Kumiko Shoji Lantern (`JP-1`)** | `6.4` | `7.9` | `8.2` | `9.0` | **`9.28 / 10`** | **`87%`** | **`2.3%`** / **`1.0%`** · `Ø64.90 mm` | **Japanese shoji table lamps, glowing shrine staves, Kumiko lantern sleeves!** |
| ⭐ **`V16_05`** | ***Tsuka-Ito* Diamond Katana Hilt-Wrap & *Samegawa* Core (`JP-5`)** | `3.5` | `7.6` | `7.9` | `8.9` | **`9.28 / 10`** | **`89%`** | **`2.1%`** / **`1.0%`** · `Ø66.34 mm` | **Ergonomic glowing katana/naginata grips, *menuki* display handles!** |
| ⭐ **`V16_06`** | ***Kintsugi* Gold-Vein Ceramic & *Seigaiha* Wave Sanctuary (`JP-6`)** | `5.2` | `6.8` | `7.4` | `8.6` | **`9.24 / 10`** | **`88%`** | **`2.9%`** / **`1.1%`** · `Ø66.06 mm` | **Glowing *kintsugi* temple lamps, fractured-relic arcane staves!** |
| ⭐ **`V16_03`** | ***Gojū-no-Tō* Tiered Pagoda Eaves & *Kumimono* Spire (`JP-3`)** | `5.8` | `7.2` | `8.6` | `8.9` | **`9.12 / 10`** | **`82%`** | **`1.6%`** / **`0.8%`** · `Ø64.05 mm` | **Temple pagoda lanterns, shrine finial transitions, Kyoto miniatures!** |

### 6 New Transferable Japanese Woodworking, Armor & Shrine CAD Laws Proven in V16 (Golden Laws #43 – #48!)
43. **Darboux Rib Aspect-Ratio Law & Ultra-Steep `"ring_bevel_56"` / `"sakura_bevel"` Profiles (`V16_01 oh 9.6% -> 2.3%`, `V16_02 oh 3.6% -> 2.5%`):** On horizontal or circular Darboux sweeps (`b_vec` aligned near `±Z`), standard `steep_bevel` (`[-1,-1] -> [-0.24,+1]`) STILL violates `48°` whenever rib depth exceeds `0.72 × half_width` (`ht > 0.72 * hw`)! Switching to full-knife **`"ring_bevel_56"` / `"sakura_bevel"` profiles** (`[-1,-1] -> [-0.08,+1]`) constrained to `ht <= 0.52 * hw` guarantees even dead-horizontal 12- and 6-o'clock circular *Kamon* & *Sakura* bezels print strictly **`>= 57°` (`oh55 = 1.0%–1.6%`)** with ZERO supports!
44. **Vein-Before-Fissure Boolean Ordering & Tangent-Capped Rounded *Seigaiha* (`V16_06 7.4 -> 9.24, prn=0`):** Adding procedural Voronoi gold veins AFTER cutting open glowing fissures drops stray ungrounded bars across glowing windows; always compute **`(shell - micro_cracks + veins) - (fissures + waves)`** first, then union a clean outward-offset closed gold fissure rim — making window-crossing stray bars geometrically impossible! For rounded *Seigaiha* ocean-wave arches (`|t| >= 0.24` exact circular arc), cap ONLY the very top `|t| < 0.24` via exact circle-tangent `56°` roofs (`~0.10 mm` subtle apex peak) so every arch reads as a smooth concentric semicircle instead of a gothic triangle!
45. **Thin-Web Inner Collar Counterbores Slash Rounded-Filigree Overhangs by 40–70% (`V16_06 oh 4.8% -> 2.9%, oh55=1.1%`):** Punching 144 rounded *Seigaiha* wave slots straight through a `6.8 mm`-thick solid collar cylinder creates deep flat tunnel ceilings that blow up overhang telemetry. Milling `58°`-beveled inner collar counterbores (`R = 29.15 mm`, clearing the top `KEY_R = 27.10` socket above `Z = 237.5`) reduces the pierced wall to a crisp **`1.65 mm` glowing ceramic web** — cutting total shaft overhang by ~40% with ZERO change to the exterior silhouette!
46. **True Parametric `9×11` Curved-Edge *Sori* Pagoda Roof Lofts & Socket-Aware Necked *Sōrin* Finials (`V16_03 oh=1.6%, oh55=0.8%`):** Revolved octagonal roof disks with glued corner tabs look blocky and pinch at corners. Sweeping a single `80`-slice parametric curved-edge loft (`make_pagoda_eave_tier`, 9 radial stations × 11 perimeter points per face) lifts every pagoda corner smoothly `+1.85 mm` in traditional *sori* sweep (`0%` corner overhang!), and exploiting the keyway-free `Z = 218..235` bore (`R_bore = 24.0` vs `KEY_R = 27.1` only in `Z = 236.7..250`) lets a *Sōrin* temple spire taper monotonically without boring through the bayonet lock!
47. **Concentric `57°` Nesting PIP Divider Cones & Separated *Mitsu-domoe* Spirals (`V16_02 9.31, isl=4/4, pip_coll=0.0000, oh55=1.6%`):** Mounting all 4 stationary `96`-flute *seppa* dividers onto Stator `Island 1` with `57°` double-cones nesting concentrically (`>= 0.90 mm` air gap) inside matching `57°` rotor bevels produces sleek unbroken *urushi* cryptex barrels with zero horizontal seam light-leak and `1.6%` real overhang! Keeping 3-comma *Mitsu-domoe* crests spaced at `r = 5.95, w = 3.05` leaves a crisp `~1.1 mm` glowing center spiral (eliminating fused blob knots), and widening stator light-bays to `w_half = 18.8 mm` eliminates oblique `3 o'clock` inner bore chord peeks!
48. **Direct-Sightline `58.4°` Light-Baffled *Kozane* Slits + Segmented Scale Grooves + Octagonal Bed-Foot Ratio Gate (`V16_04 9.35, oh55=0.7%`; `V16_03 Z0=563 mm²`):** Profiling armored *kozane* light slits as `[(28.5, -2.75), (31.3, -1.65), (31.3, +3.95), (28.5, -0.60)]` achieves BOTH a **`58.4°` self-supporting ceiling** AND a **`1.05 mm` unobstructed straight-on amber sightline** (`open% = 9.0%, oh55 = 0.7%`!), while segmenting vertical *kozane* lacings strictly inside solid armor plates eliminates jagged slit-edge sawtooth notches! On tall polygonal shafts (`H = 250 mm`), widen octagonal stone feet to `R_corner >= 31.2 mm` (`57.7 mm` flat-to-flat, `Z0 >= 560 mm²`) to stay strictly under `H / base < 4.50` (`4.33`) for rock-solid zero-brim bed adhesion!









