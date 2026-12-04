# Cosplay Bracer & Shoulder Pauldron 3D Processing Playbook (`MW_37AL`–`MW_58AL`)

> **Purpose**: Authoritative technical reference capturing every geometric algorithm, ergonomic rule, Blender 5.2 boolean pattern, strap/buckle rig spec, and hard-won edge-case fix developed while processing the 20 **Approved & Locked (`AL`)** cosplay forearm bracers and shoulder pauldrons (`MW_37AL` through `MW_58AL`).
>
> **Future AI Agents**: Read this document **before** writing or running any script on new Tripo-generated bracers, cuffs, gauntlets, or shoulder pauldrons so you never repeat solved pitfalls or start from scratch.

---

## 1. Universal Safety, Locking & File Hygiene Rules

### 1.1 STL Hard-Lock Protection (`A` vs `AL`)
- **`MW_XX_...`** — In progress / awaiting review.
- **`MW_XXA_...`** — **Approved (`A`)**.
- **`MW_XXAL_...`** — **Approved & Locked STLs (`AL`)**: **STRICT AI HARD LOCK ON `.STL` / MESH FILES ONLY.** Never modify, overwrite, move, rename, decimate, or re-process any `.stl` (or `.blend`/`.glb` mesh) inside an `MW_XXAL_...` folder unless the user explicitly asks to unlock it first (`is_mw_locked()` in `scripts/mw_pipeline.py`). Adding real-print photos/videos (`07_Real_Print_Photos/`), paint concepts (`02_Paint_And_Finish_Concepts/`), sliced `.3mf` profiles (`06_Bambu_3MF_Profile/`), and updating `MODEL_LISTING.md` IS allowed and expected.

### 1.2 Byte-Identical Protection of `*_v1.stl`
Raw Tripo meshes decimated to `280,000` triangles (`*_v1.stl` in `05_Final_STL_Under500k/`) are our **immutable gold master**:
1. Before launching headless Blender (`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe --background --python ...`), compute the SHA-256 of `*_v1.stl` and lock it read-only (`os.chmod(v1_stl, stat.S_IREAD)`).
2. Import `*_v1.stl`, duplicate or operate in memory, and write **new** millimeter-scaled deliverables (`*_Clean_mm.stl`, `*_StrapSlots_mm.stl`, or `*_StrapBridges_mm.stl`).
3. Assert after export that `sha256(v1_stl)` is 100% unchanged.

### 1.3 Single Active STL Pair in `05_Final_STL_Under500k/`
Keep **ONLY 3 STL files** inside `05_Final_STL_Under500k/`:
1. `MW_XX_Name_v1.stl` (untouched decimated Tripo source, unit-scale ~`1.0` m / `1.9` units)
2. `MW_XX_Name_..._Clean_mm.stl` (wearable millimeter-scaled hollowed shell, no strap loops)
3. `MW_XX_Name_..._StrapSlots_mm.stl` (bracers) **OR** `MW_XX_Name_..._StrapBridges_mm.stl` (pauldrons)

> **Why this matters**: Leaving older thickness experiments (`Slim2p5mm_*`, `Slim3p5mm_*`, `Slim4p5mm_*`) inside `05_Final_STL_Under500k/` causes superseded clipped/perforated test files to sort **first alphabetically** (`S` before `V` or `5`) when opening the folder in Bambu Studio! Always archive superseded test STLs to `04_Blender_Working/_Superseded_Tests/`.

---

## 2. Universal Closed 2-Manifold & Blender 5.2 Boolean Rules

Every exported printable STL **MUST** pass `audit_stl_watertight(stl_path)` (`scripts/manifold_seal_utils.py`) with:
- **`open_edges == 0`**
- **`nonmanifold_edges == 0`**
- **`degenerate_tris == 0`**
- **`count_islands(obj) == 1`** (single physically connected solid — no floating halos, rings, or stray crumbs!)

### 2.1 Mandatory Boolean Pre- & Post-Processing (`scripts/manifold_seal_utils.py`)
1. **Outward Normals Before Every Boolean (`ensure_outward_normals`)**:
   - Custom procedural BMesh cutters (`mandrel`, `lug`, `skim_plug`, `footman_loop`) frequently have inverted winding if ring ordering flips. An inverted cutter turns a `DIFFERENCE` into an intersection or inside-out shell!
   - Always triangulate, `bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])`, check `bm.calc_volume(signed=True)`, and call `bmesh.ops.reverse_faces(bm, faces=bm.faces[:])` if signed volume `< 0`.
2. **Blender 5.2 Solver Selection (`"EXACT"` vs `"FLOAT"`)**:
   - **Use `"EXACT"` for Primary Smooth Mandrel `DIFFERENCE` Cuts**: Produces crisp, zero-sliver intersections **ONLY IF** the custom mandrel mesh is $C^2$-smooth across `(Z, theta)`.
     - *Critical Pitfall*: If a custom radial mandrel has discrete stair-stepped rings from raw per-slice clamping, Blender 5.2 `"EXACT"` collapses the entire mesh to `~100–220` triangles! Always apply **3–4 passes of 2D Gaussian/Laplacian smoothing across `(Z, theta)`** on the mandrel radius grid before building its faces.
   - **ALWAYS Use `"FLOAT"` (`mod.solver = "FLOAT"`) When `UNION`-ing Small Strap Lugs, Footman Bridges, or Donor Details onto Dense `280k–320k` Tripo Meshes**:
     - Blender 5.2 `"EXACT"` `UNION` on dense Tripo sculpts either stalls `>2 minutes` or deletes the main shell. `"FLOAT"` `UNION` followed by `seal_object_watertight(obj)` + `unpinch_stl_kissing_edges(stl_path)` finishes in `<4 seconds` with `open=0, nonman=0`.
3. **Post-Boolean Manifold Seal Pipeline**:
   - Inside Blender: `seal_object_watertight(obj)` (`remove_doubles(dist=0.0005)` -> delete loose verts/edges -> split bow-tie non-manifold verts -> dissolve zero-area degenerates -> fill boundary loops -> verify positive volume).
   - On host STL file (if `"FLOAT"` leaves 1–4 kissing non-manifold edges): `unpinch_stl_kissing_edges(stl_path)` (`scripts/manifold_seal_utils.py`) splits shared non-manifold edges by `.002 mm` along triangle centroids so `open_edges == 0` and `nonmanifold_edges == 0`.
4. **Mandatory Multi-Angle Visual Inspection (`read_file`)**:
   - Numeric checks (`open=0, nonman=0`) **never** catch visual defects like washed-out border runes, clipped top wisps, inward-jabbing chains, or awkward buckle tilt.
   - Always render headless Blender Workbench studio clay sheets showing **Front, Back (Inner Concave Channel), Left Side, Right Side, and Bottom Wrist Bore**, and inspect the rendered `.jpg` with `read_file` before declaring done.

---

## 3. How We Processed the Forearm Bracers (`MW_37AL`–`MW_46AL`, `MW_48AL`–`MW_52AL`, `MW_54AL`, `MW_57AL`, `MW_58AL`)

### 3.1 Scale & Wrist Ergonomics
- **Standard Height (`Z`)**: Scale uniformly so `Z_span = 215.0 mm` (`Z = 0.0` at wrist cuff bottom, `Z = 215.0 mm` at elbow/forearm top;front sculpt faces `-Y`, open inner arm channel faces `+Y`).
  - *Stout Cuff Exception (`MW_43AL` Dwarven Runic Forge Hammer)*: Uses `XY_SCALE = 0.82` so heavy wide-proportioned cuffs stay sleek (`~96 mm` wide instead of `118 mm`).
- **Minimum Clear Inner Wrist Opening (`Z = 25–45 mm`)**:
  - **MUST be `>= 62.0–65.0 mm` wide** (`~64–68 mm` ideal) so an adult wrist/hand can comfortably slide in without pinching!

### 3.2 Bottom-Only Smooth Wrist Flare (Un-Pinching Narrow Cuffs Without Stretching the Top or Slicing Borders)
Tripo bracers often taper down to a narrow `42–52 mm` inner wrist bore.
- **What NOT to do**:
  - Do **not** scale `X` uniformly across the whole model (bloats the elbow/wings unnecessarily).
  - Do **not** widen the wrist by running a wide `+Y` boolean exit cutter straight out the back at `Z = 0–48 mm` — that **slices off / smashes flat the sculpted lower side borders** (`MW_44AL` lesson!).
- **Correct Method — Localized $C^\infty$ Radial Cuff Diffeomorphism (`polish_mw40_archdemon_v1.py`, `polish_mw44_voidwalker_bracer.py`)**:
  1. Apply a smooth quintic vertical weight `wz` active **only** in the lower wrist (`wz = 1.0` at `Z = 0`, smoothly reaching `0.0` by `Z = 115–128 mm`, so `Z > 128 mm` is **100.0% untouched**).
  2. If the bracer has wide side wings (`MW_40AL`), multiply by `w_wing = 0` outside the cuff core (`|X| > 46 mm`) so wings stay at `1.000×` span.
  3. Apply a **monotonic** radial outward push centered on the inner wrist walls (`|X| ≈ 18–24 mm`) that decays toward the outer cuff skin (`keep dX'/d|X| >= 0.62 > 0` everywhere so outer relief never folds or self-intersects!).
  4. Result: Clear inner wrist opens from `~48 mm` to **`64–68 mm`** inside a sleek `~75–80 mm` outer cuff, while **100% of the sculpted lower wrist trim & side curls remain uncut**.

### 3.3 360° `KDTree`-Guarded Monolithic Inner Forearm Carve (Preferred Over Skim Coats!)
Tripo fills the back of deep front reliefs with `12–35 mm` of lumpy solid mass (inverse skull mounds, pegs, thick blocks).
- **Step 1 — Topological BFS Inner-Surface Classification**:
  - Seed BFS strictly on central inner-back faces (`|X| < 12–14 mm`, `Z` inside middle tunnel, face normal `ny > 0.65`).
  - Flood-fill across adjacent inner faces while **stopping** at rear border rims (`y > y_rear_rim(z) - 3.2 mm`), outer side walls, and sharp normal creases (`dot < 0.48`).
- **Step 2 — 3D `KDTree` Exterior Guard (`MIN_WALL_MM = 5.0–5.65 mm`)**:
  - Insert **every vertex and face center NOT in `inner_faces`** (front sculpt, deep eye/jaw/crack recesses, side spikes, side undercuts, and rear rims) into a 3D `mathutils.kdtree.KDTree`.
  - Parameterize a smooth anatomical forearm mandrel `(Z, st)` where `st in [-1, +1]` sweeps around the `-Y` semicircle and `+1..+1.35` exits cleanly out `+Y`.
  - For **every** mandrel vertex — **including the `+Y` exit walls (`st > 0`)!** — binary-search along the ray from the arm centerline `(0, y_center(z), z)` so every point stays `>= MIN_WALL_MM` (`5.0–5.65 mm`) away from `kd_guard`.
  - *Critical Lesson (`MW_41AL`)*: Never leave `+Y` tangent exit walls un-guarded! Spiked or scalloped bracers often have deep side undercuts (`|X| ≈ 31 mm` inside a `45 mm` spike); guarding all `360°` of mandrel rays guarantees **zero side blow-through holes**.
- **Step 3 — Top Crown / Sculpt Protection (`Z_CARVE_END`)**:
  - Never run the forearm mandrel straight through protruding top crowns, skulls, horns, or cobra hoods!
  - Smoothly retract the mandrel radius into open tunnel air (`+Y`) below top overhanging sculpt features:
    - `MW_51AL` Serpent Cobra Hood: taper off by `Z = 82 mm` (leaves upper cobra hood/fangs 100% solid).
    - `MW_38AL` Necromancer Ram Skull: taper off by `Z = 126 mm`.
    - `MW_41AL` Spiked Demon Skull & `MW_44AL` Void Walker Pointed Apex: taper smoothly inside the top arch (`Z = 176–192 mm`) so `Z_max = 215.00 mm` is never clipped.
- **Step 4 — Special Bore & Rear Obstructions**:
  - **Rear Hallucinated Shield / Funnel (`MW_40AL`)**: When Tripo bridges a solid shield cone across the back of top horns (`Z = 132–215 mm`), trace the natural Y air-gap behind the horns (`y_cut(z, |x|)`), slice off the rear obstruction first, inflate thin horn tips along smoothed normals (`+1.25 mm`, `vn.z *= 0.35` -> `3.8–5.2 mm` thick), then run the guarded mandrel.
  - **Inward-Jabbing Wrapped Chains (`MW_41AL`)**: Keep chains wrapping around the outer sides and across the `12–15 mm` flat rear rim, and exclude **only** the narrow chain Z-bands inside the arm bore (`|X| < x_bore_clear + 4.8 mm`) from `kd_guard` so the mandrel shaves the inward-jabbing chain spears 100% flush with the smooth inner arm wall.

### 3.4 When Raw `v1.stl` Already Has Through-Holes: Deeply-Fused Non-Peelable Skim Coat (`MW_57AL` Pattern)
Some intricate bone/skull bracers (`MW_57AL` Warlock Ram & Trophy Skulls) come out of Tripo with tiny inter-skull crevices all the way through `v1.stl`.
- **Why Naive Skim Coats Fail (DO NOT DO THIS)**:
  - Carving first and boolean-unioning a thin `1.5–2.2 mm` constant-radius cylindrical shell (`bm_skim`) second leaves **`3–10 mm` hollow air pockets** wherever `v1`'s inner cave flares wider than the cylinder, creating exposed lip shelves and thin floating bridges that peel right off in print (`MW_58`, `MW_38`, `MW_51` lesson!).
- **Correct Zero-Gap Fused Skim Coat (`scripts/polish_mw57_warlock_skimcoat.py`)**:
  1. Cast radial rays from the arm axis `(0, yc, z)` to measure the outer sculpt surface `r_ext(z, phi)`, then take a sliding-window **75th-percentile morphological closing** `r_closed(z, phi)` that bridges smoothly across narrow inter-skull pinholes while following true outer curvature.
  2. Construct a thick solid **`BackingPlug`** whose:
     - **Outer face (`r_out`)** plunges all the way out to `r_closed - 2.6 mm` inside solid skull mass (clamped via `KDTree` of true front exterior faces to stay `>= 2.15 mm` inside every crack/crevice so nothing pokes out the front!).
     - **Inner face (`r_in`)** sits at `max(21.0, r_out - 5.8 mm)` (never narrower than the natural cave, so **zero top or bottom shelf** is created!).
     - **All 4 perimeter edges** (`left`, `right`, `bottom`, `top`) feather smoothly to zero thickness **`4+ mm` deep inside solid border walls** (zero exposed edges anywhere).
  3. **`Boolean UNION`** `BackingPlug` into `v1` **FIRST** (filling 100% of air pockets and sealing every pinhole from behind with solid fused plastic), then **`Boolean DIFFERENCE`** a single smooth `KDTree`-guarded `ForearmMandrel` **SECOND** -> produces **one seamless monolithic inner wall** that can never peel or delaminate.

### 3.5 Zero-Interference Recessed Flange `1-Inch` Bracer Strap Slots (`_StrapSlots_mm.stl`)
Every bracer's `_StrapSlots_mm.stl` gets **4 integrated `1-inch` (`25.4 mm`) webbing slots** (`2 lower wrist + 2 upper forearm`, left `-X` and right `+X`).
- **Slot Opening Geometry (`build_flush_slot_pair`)**:
  - Total slot length: **`27.8 mm`** (`24.0 mm` straight run + `1.9 mm` 45° print-friendly diamond tips at each end so horizontal/vertical FDM overhangs print cleanly with zero supports).
  - Slot width: **`3.8 mm`** (easy pass-through for `1-inch` nylon webbing, elastic, or leather straps + sewing fold).
  - Outer wall bar thickness: **`4.2 mm`** solid chamfered frame.
- **CRITICAL PLACEMENT RULES (Preventing Washed-Out Relief & Missing Buckles)**:
  1. **Recess Strictly onto the Inner Half of the Rear Flange (`MW_39AL`, `MW_46AL`, `MW_44AL`)**:
     - Sculpted outer side borders (runes, vines, tentacles, starfish) are often only `1.3–2.5 mm` proud of the inner rim! Burying lug roots `7 mm` forward (`-Y`) overwrites and washes out the sculpted side trim.
     - Always measure the flat rear border flange (`xin_act(z)` to `xout_act(z)` at `y >= ymax - 4.5 mm`) and place the lug root **`0.25–0.35 mm` outside `xin_act`** with **`root_w <= flange_w - 1.8 mm`** and shallow **`2.9–4.2 mm` flange-only embed depth** (`t_out`), chamfering top/bottom ends cleanly back to the rear rim (`p_rim_here - 0.8 * t_out`). Result: **0.0% overlap with exterior carved relief**.
  2. **Contour-Parallel Segment Tangents (`u_rim`)**:
     - Fit `u_rim` separately for the lower wrist zone and upper forearm zone (`MW_38AL`, `MW_39AL`, `MW_43AL`, `MW_49AL`) so upper tabs tilt naturally parallel to flared V-borders instead of cutting across corners.
  3. **Clear Rearward Rim Steps (`MW_38AL` Femur Step Fix)**:
     - Measure `max(ymax_act)` across the **entire Z span** of each lug; set `s_ctr_t` so `s_ctr_t - 1.9 mm >= max_local_step + 0.5 mm` on both `-X` and `+X` sides so an asymmetric bone/skull step never swallows one side's slot opening!
  4. **Never Place Strap Slots on Wings (`MW_40AL`)**:
     - On winged bracers, anchor all 4 strap slots on the **riveted inner side rails** at the wing-root junction — never out on decorative bat/angel wings.

### 3.6 Missing Asymmetric Tripo Border Details (`MW_44AL` Donor Mirror Pattern)
When Tripo sculpts a crisp bottom wisp, spike, or curl on `+X` (`Z = 0–22 mm`) but omits or clips its twin on `-X`:
1. Duplicate the intact mesh, build a custom `INTERSECT` crop prism around the intact `+X` feature (`staying strictly in front of the inner arm tunnel`, with **45° beveled top & inner planes** that tuck `2–3 mm` behind the existing `-X` front surface so there is zero horizontal seam step).
2. Mirror vertices across `X = 0` (`v.co.x = -v.co.x`), flip face normals + `ensure_outward_normals(donor)`.
3. `FLOAT` boolean `UNION` onto `Clean` (`count_islands == 1`, `open=0, nonman=0`), **then** build `StrapSlots` from the repaired `Clean` mesh.

---

## 4. How We Processed the Shoulder Pauldrons (`MW_47AL`, `MW_53AL`, `MW_55AL`, `MW_56AL`)

### 4.1 Scale & Orientation (`scripts/slim_shoulder_pauldron.py`)
- **Standard Pauldron Height (`Z`)**: Scale non-destructively so largest/vertical span = **`220.0 mm`** (`MW_47AL` Chronomancer, `MW_53AL` Solar Phoenix, plus domed beast-skull armor `MW_55AL` Dire Wolf & `MW_56AL` Dragon Skull).
- **Canonical Orientation**: Outer ornament/crest faces `-Y`, open concave shoulder pocket faces `+Y`, left/right bicep edges span `-X .. +X`, collar/neck arch at `+Z`, lower bicep skirt at `-Z`.

### 4.2 Auto-Pocket Detection & Pole-Free 3D Arched Shoulder-Dome Hollowing (`Option A`)
Raw Tripo pauldrons have `40–90 mm` of solid internal dome mass (`500–650 g` of filament if un-hollowed) plus delicate lower skirts (hanging crystals, feathers, skulls, cloth) and tall upper collar crowns.
- **Step 1 — Automatic Concave Shoulder Pocket Bounds (`[z_pock_min .. z_pock_max]`)**:
  - Slice horizontal Z stations (`dz ≈ 2.5 mm`) and compare central inner depth `y_cx` (`|X| < 18 mm`) against rear side-rim depth `y_side_rear` (`|X| > 0.45 * half_width`).
  - Only carve inside the true concave shoulder cavity where **`pocket_depth = y_side_rear - y_cx >= 14.0 mm`**, keeping at least `16 mm` clearance above the bottom skirt tip and **`>= 32 mm` solid crown clearance** below `Z_max` (protecting top arcane crystals, phoenix crests, and collar arches).
- **Step 2 — Pole-Free `(z, phi)` Arched Dome Mandrel (`build_arched_pauldron_mandrel`)**:
  - Standard spherical `(theta, phi)` cutters pinch at poles and clip flared side rims.
  - Instead, fit a linear tilted arm-axis `yc_arm(z)` inside the pocket and sweep `phi in [-pi/2, +pi/2]` around `-Y` at each Z station, multiplying the radial offset by an **elliptical upper shoulder-cap profile `cap_factor = sqrt(1 - t^2)`** over the top `28%` of the pocket so the inner ceiling forms a smooth anatomical 3D dome over the deltoid.
  - Clamp every ray `(z, phi)` via 3D `BVHTree` / `KDTree` against all exterior/skirt/rim faces so **minimum shell thickness is `>= 5.0–5.2 mm`** everywhere and `>= 10.5 mm` inside rolled outer side borders (`shaving 35–85 mm` of unnecessary infill while keeping 100% of exterior sculpt untouched).

### 4.3 3-Point Cosplay Pauldron Buckle Rig (`_StrapBridges_mm.stl`)
Unlike forearm bracers (which use external rear-flange slots), shoulder pauldrons must look **100% seamless from every exterior angle** while staying locked onto the wearer's shoulder and bicep without sliding or tipping.
- **Standard 3-Point Hidden Underside Footman-Loop Rig (`1-Inch` / `26.0 × 3.6 mm` Clear Opening)**:
  1. **1× Top-Center Collar / Gorget Harness Bridge** (`X = 0`, horizontal `26.0 mm` span along `X`, `~14–24 mm` inside the top collar arch): Connects to a chest harness, gorget, or breastplate D-ring so gravity never pulls the pauldron down the arm.
  2. **2× Lower Side Bicep Bridges** (`-X` and `+X` inner side walls, oriented parallel to the side border): Connects a `1-inch` elastic or nylon bicep strap underneath the arm.
- **CRITICAL USER PLACEMENT RULE FOR SIDE BICEP BRIDGES (`MW_47AL` Lesson)**:
  - **NEVER place the 2 side bicep bridges deep back in the middle of the shoulder dome** (`phi ≈ ±40–50°`) — straps anchored deep inside the dome pull the pauldron away from the arm and feel terrible!
  - **NEVER place them ON the outer rim edge** where they stick out visibly from the front/side silhouette.
  - **EXACT SWEET SPOT**: Place both side bicep bridges **towards the outer side edges (`~10–14 mm` inside the rolled outer side border, or `phi ≈ ±75–76°`)**, and cleanly **above** any hanging lower banners, cloth strips, or dangling crystals (`e.g. Z = 90 mm` on `MW_47AL`), conformed station-by-station along the curved inner wall (`10.6 mm` wide base buried `2.1 mm` deep into the `5+ mm` shell -> `3.0 mm` chamfered bridge bar over a `26.0 × 3.6 mm` webbing tunnel; `0.0 mm` exterior poke-through).

### 4.4 Floating Halo / Astrolabe Multi-Island Reinforcement (`MW_47AL` Pattern)
Tripo pauldrons with orbital rings, halos, or floating runes often export as **disconnected mesh islands** (`count_islands > 1`) that fall onto the build plate as separate pieces!
- **Always run `count_islands(obj)` before finishing any pauldron (`polish_mw47_chronomancer_pauldron.py`)**:
  1. Separate vertex islands via BFS; if floating islands exist (`e.g., 11,684-vert double astrolabe rings on MW_47AL`), compute the ring plane `(center, e1, e2, n_plane)` via **3D covariance PCA**.
  2. Place chamfered radial structural struts (`~6.8 × 6.4 mm`) **aligned with existing sculpted buttresses** in the ring plane, plunging `4–6 mm` into the solid shoulder core and burying inside the ring cross-section **without protruding past the outer decorative ring face**, plus compact inter-ring tie pins across narrow gaps (`~1.5 mm`) between concentric rings.
  3. Boolean `UNION` (`solver="FLOAT"`) + `seal_object_watertight` and assert **`count_islands(obj) == 1`**.

---

## 5. Master Script & Reference Index (`c:\P\CosplayDad3D\scripts\`)

When processing new armor models in future sessions, **copy or invoke these battle-tested scripts** rather than writing geometry code from scratch:

| Task / Problem Pattern | Reference Script | Key Functions / Notes |
| :--- | :--- | :--- |
| **Manifold Audit, Outward Normals, Island Count & Kissing-Edge Unpinch** | `scripts/manifold_seal_utils.py` | `audit_stl_watertight()`, `ensure_outward_normals()`, `seal_object_watertight()`, `unpinch_stl_kissing_edges()` |
| **Batch Manifold Verifier Across All Models** | `scripts/seal_all_models_watertight.py` | Audits `05_Final_STL_Under500k/*.stl` (respects `AL` hard lock) |
| **General Forearm Bracer Slimming + Wrist Un-Pinch + Strap Slots** | `scripts/slim_and_unpinch_bracer.py` | Parameterized bracer pipeline (`215 mm` scale, wrist opening, U-channel carve, `1-inch` slots) |
| **Recessed Inner-Flange Strap Slots (Zero Exterior Relief Overlap)** | `scripts/polish_mw39_demoness_straps.py`<br>`scripts/polish_mw46_kraken_straps.py` | Best templates when outer borders have delicate vines, runes, tentacles, or starfish (`0.0%` exterior wash-out) |
| **Rear Rim Step Clearance & Contour-Tilted Bracer Buckles** | `scripts/polish_mw38_necromancer_v1.py`<br>`scripts/polish_mw43_dwarven_bracer.py` | Prevents asymmetric bone/plate steps from swallowing a buckle slot; handles stout `0.82×` XY scaling |
| **Removing Rear Top Funnel/Shield + Guarding Wings + Thickening Thin Horn Tips** | `scripts/polish_mw40_archdemon_v1.py` | Air-gap rear hood removal, `w_wing=0` cuff-only wrist flare, smoothed-normal horn inflation, wing-free side-rail strap slots |
| **360° Guarded Zero-Hole Carve + Shaving Inward-Jabbing Chains Flush** | `scripts/polish_mw41_demonskull_bracer.py` | Keeps chains wrapped on outer & rear rim while shaving inner-bore spears flush; zero side-undercut holes |
| **Bottom-Only Wrist Flare (Uncut Lower Borders) + Donor Symmetry Mirroring** | `scripts/polish_mw44_voidwalker_bracer.py` | Opens narrow wrist to `64+ mm` without slicing bottom side borders; mirrors intact `+X` wisp onto `-X` via beveled `INTERSECT` |
| **Deeply-Fused Non-Peelable Zero-Gap Skim Coat (For `v1` Meshes With Through-Holes)** | `scripts/polish_mw57_warlock_skimcoat.py` | `BackingPlug` (`UNION` first) + `ForearmMandrel` (`DIFFERENCE` second) — zero air pockets, zero top shelf, non-peelable |
| **Top Overhanging Hood / Crown Preservation** | `scripts/polish_mw51_serpent_bracer.py`<br>`scripts/polish_mw58_plague_doctor_bracer.py` | Smoothly retracts mandrel below overhanging cobra hoods / plague beaks so crowns stay 100% solid |
| **Shoulder Pauldron 3D Arched Dome Hollowing + 3-Point Hidden Underside Bridges** | `scripts/slim_shoulder_pauldron.py` | Auto-pocket detection, pole-free `(z, phi)` elliptical dome carve, 1 top collar bridge + 2 outer-edge bicep bridges |
| **Pauldron Outer-Edge Bicep Loop Placement + Floating Ring/Astrolabe Struts** | `scripts/polish_mw47_chronomancer_pauldron.py` | PCA ring-plane radial buttress struts (`count_islands: 2 -> 1`) + `add_ray_conformed_loop` ~`10–14 mm` inside outer side borders |
| **EmberCore 3-Layer LED Armor Stack (`Armor + 0.8mm Diffuser + 10mm Backplate`)** | `scripts/embercore_led_layers.py` | Triggered by `"core it"` for openwork filigree LED armor |

---

## 6. Quick Pre-Approval Checklist for New Bracers & Pauldrons

Before presenting any new bracer or pauldron to the user for `A` / `AL` sign-off, verify all 8 items:
1. [ ] **`*_v1.stl` SHA-256 untouched**, and **only 3 STLs** in `05_Final_STL_Under500k/` (`v1`, `Clean_mm`, `StrapSlots_mm` / `StrapBridges_mm`; old tests archived to `04_Blender_Working/_Superseded_Tests/`).
2. [ ] **100% Watertight 2-Manifold & Single Island**: `open_edges == 0`, `nonmanifold_edges == 0`, `degenerate_tris == 0`, `count_islands == 1`.
3. [ ] **Scale & Fit**: Bracers = `215.0 mm` tall with **`>= 62–65 mm` clear inner wrist width** (un-pinched via localized bottom flare, **never** slicing lower wrist borders); Pauldrons = `220.0 mm` span with `>= 5.0 mm` 3D domed shell.
4. [ ] **Top & Bottom Silhouette 100% Intact**: Top crowns/horns/wisps unclipped (`Z_max` preserved), bottom wisps symmetric, thin horn tips `>= 3.8 mm`.
5. [ ] **Smooth Monolithic Inner Bore**: Zero inward-jabbing pegs/chains, zero side blow-through holes, and if a skim coat was required (`v1` pinholes), fused **before** carving with zero air pockets or shelves.
6. [ ] **Bracer Buckles (`_StrapSlots_mm.stl`)**: All 4 `1-inch` (`27.8 × 3.8 mm`) diamond-tip slots recessed strictly onto the **inner half of the rear flange** (`0%` exterior detail wash-out), clear of wings and rear steps, tilted parallel to local border contours.
7. [ ] **Pauldron Buckles (`_StrapBridges_mm.stl`)**: 3 hidden underside `1-inch` (`26.0 × 3.6 mm`) footman bridges — 1 top-center collar loop + 2 lower bicep loops positioned **~`10–14 mm` inside the outer side edges** (never deep in the dome middle, never poking out the exterior).
8. [ ] **Visual Clay Renders Inspected via `read_file`**: Front, Inner Back, Left, Right, and Wrist/Dome views verified visually before reporting completion.
