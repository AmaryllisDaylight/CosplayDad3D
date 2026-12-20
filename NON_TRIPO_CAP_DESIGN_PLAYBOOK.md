# Non-Tripo Programmatic Cap & Collar Design Playbook

> **Purpose:** Engineering knowledge base for designing museum-grade, watertight, support-free 3D-printable fantasy metalwork collars and caps **100% programmatically** (pure analytical `manifold3d` + `numpy` sweeps — **zero Tripo, zero raster heightfields, zero melted blobs**).
>
> **Reusable Code Engine:** [`scripts/cap_primitives_lib.py`](file:///c:/P/CosplayDad3D/scripts/cap_primitives_lib.py) · **Reference Builds:** [`scripts/build_flat_cap_studies.py`](file:///c:/P/CosplayDad3D/scripts/build_flat_cap_studies.py) (Caps 01–03) & [`scripts/build_flat_cap_studies_batch2.py`](file:///c:/P/CosplayDad3D/scripts/build_flat_cap_studies_batch2.py) (Caps 04–07).

---

## 1. What Makes a Great Cap? (The 4 Structural Laws)

Across 7 distinct fantasy cap archetypes (`Caps 01–07`, all passing `open=0, nm=0, islands=1` and visual macro audit `9.0–9.5 / 10`), every truly convincing museum-grade cap obeys four universal architectural laws:

1. **Clear 3-Tier Vertical Hierarchy (Never One Flat Band):**
   - **Top Framing Crown (`18–26%` of height):** Turned architectural molding — rolled beads, deep concave cavetto coves (`12–16%` height), dentil courses, helical twisted ropes, pearl milgrain tracks, or open-silhouette gothic battle-coronets.
   - **Deep Recessed Hero Frieze (`42–60%` of height):** Sunk **`1.5–3.2 mm` below** the framing fillets so raking light and antiqued wash patina create dramatic dark shadow pockets behind bright burnished hero relief.
   - **Lower Transition Plinth or Skirt (`15–25%` of height):** Either a heavy solid crowned steel collar + pointed Gothic cusp skirt (`Caps 02, 03`), a triple-stepped architectural plinth (`Cap 06`), a diagonal convex gadroon molding (`Cap 07`), or open-silhouette inverted fang thorns (`Cap 05`).
2. **Surface Geometry Contrast (Faceted Arris vs. Domed Repoussé):**
   - Mixing **two distinct surface reflections** inside the same collar elevates CAD into real jewelry: e.g., **sharp faceted V-crests / pyramidal planes** (`> 42°` dihedral angles on compass stars, diamond bezels, halberd blades, lancet spears) contrasted right beside **silky smoothly domed surfaces** (cabochons, crescent moons, repoussé scrolls, gadroon pods, pearl beads).
3. **Strict Periodic Integer Wrapping (`TILE_W = 160.0 mm`):**
   - Every repeating band uses an **exact integer repeat count** (`N = 5, 6, 8, 10, 12, 14, 25, 30, 48, 60, 80`) across `TILE_W = 160.0 mm` (the exact unwrapped circumference of a `Ø50.93 mm` `MW_42` staff collar).
   - Anything built flat on exact integer periodicity wraps cleanly `360°` onto a cylinder via `(x, y, z) → ((R + z) cos(2π x / W), (R + z) sin(2π x / W), y)` with **zero seam mismatch**.
4. **Honest 0.4 mm FDM Nozzle Minimums (Print-Ready Without Supports):**
   - Proud sculpted ribs & tracery: **`>= 0.75–1.0 mm`** wide (`>= 2` perimeters with Arachne).
   - Astrolabe engraved graduation ticks: **`>= 0.55–0.70 mm`** wide with uniform rounded ends (no needle pinches).
   - Spherical pearl milgrain rows: **`>= 1.50–1.65 mm`** diameter, seated `~35%` into a recessed U-channel so zero beads break off.
   - Open-silhouette crown finial / fang tips: **`>= 0.75–0.85 mm`** tip width (`half_w >= 0.38 mm`) so nothing snaps during handling.
   - Overhangs (dentils, scales, bezels): **`40°–45°` drafted undersides / chamfers** anchored solidly to the backing body -> **100% support-free flat or upright**.

---

## 2. Programmatic Primitive Catalog: What Works Effortlessly vs. Exact Math Required

| Category | Primitives in `cap_primitives_lib.py` | Difficulty | Proven In | Key Rule to Make It Look Museum-Grade |
| :--- | :--- | :---: | :---: | :--- |
| **Turned `Y–Z` Moldings** | `add_rolled_bead`, `add_concave_cavetto`, stepped plinths, crowned steel collars | Effortless (S-Tier) | Caps 01–07 | Keep cavetto depth `>= 1.5–2.0 mm`; add crisp `0.3–0.5 mm` shadow grooves separating every sub-band. |
| **Twisted Rope & Milgrain** | `build_tight_twisted_cord`, `build_pearl_milgrain_row`, `build_dentil_course` | Effortless (S-Tier) | Caps 02, 04, 05, 06, 07 | Sink rope strands `0.20 mm` deeper than seat floor (prevents `nm=2` tangent edge); never fake ropes with isolated tilted prisms ("shark teeth"). |
| **Faceted Geometry** | `build_faceted_8pt_starburst`, `build_octagonal_cabochon_bezel`, `build_faceted_fang_pyramid` | Effortless (S-Tier) | Caps 04, 05, 07 | Use `40°` sloped jewel-setting bezel walls (never `90°` vertical cookie-cutters) and `> 42°` ridge dihedral angles so flat metallic planes catch sharp light. |
| **Gothic Arches & Rose Tracery** | `build_bay_clipped_smooth_arch`, `build_bay_clipped_ogee_arch`, `build_true_4lobe_quatrefoil_oculus`, `build_fluted_colonnette`, `build_quatrefoil_rose_medallion` | Moderate (S-Tier) | Caps 02, 03, 06 | Sweep arch arms *past* the symmetry centerline and **bay-clip** at `[x_left - 0.004, x_right + 0.004]` for razor vertical miters with zero X-collisions. Build quatrefoils from 4 true tangent arcs (never straight radial sticks!). |
| **3-Strand Forged Wire Plaits** | `build_true_3strand_wire_plait` | Exact Math (S-Tier) | Caps 01, 03 | **Formula:** $y_k = y_c + A_y\sin(\theta+\tfrac{2\pi k}{3})$, $z_k = z_m + A_z\sin(2(\theta+\tfrac{2\pi k}{3}))$. Keep wires nearly round (`r_w/r_z ≈ 1.10`) and **`R_turn / r_w >= 3.3`** (below `2.0` turns into flat almond scales!). |
| **2-Strand Multi-Rib Guilloché** | `sweep_3d_multi_rib_ribbon` | Exact Math (S-Tier) | Cap 04 | Keep ribbon flat-aligned to `+Z` while weaving $y = \pm A_y\sin(\pi x/P)$, $z = z_m \pm A_z\cos(\pi x/P)$. Push wave crests within `0.5 mm` of framing rails and **tuck spandrel lunettes physically underneath** the crossing ribbons. |
| **Scrolls & Art-Nouveau Lyres** | `build_euler_clothoid_s_scroll`, `build_clothoid_c_scroll`, `build_sculpted_crescent_moon` | Exact Math (S-Tier) | Caps 01, 07 | Use **Euler/Clothoid spirals** ($\kappa(s) = -c\,s^p$) for zero curvature ripples; enforce strictly vertical midpoint tangent (`p1.x == p0.x`) on mirrored lyres; isolate hero motifs (crescents) with **`>= 0.7 mm` dark moat**; always cap wire ends with **4-step hemispherical domes** (never single-point pinches). |
| **3D Shingled Dragon Scales** | `build_shingled_dragon_scale` | Exact Math (S-Tier) | Cap 05 | **Law of Offset Shingle Burial:** Row 2's high dorsal keel lies directly under Row 1's low seam valley (`x = 0.5 P`). Row 2 MUST apply a `C¹` Z-burial ramp keeping **`z_keel(R2) < z_edge(R1)`** across the overlap zone (`~1.0 mm` margin), AND scale cheek relief must taper as **`w_frac^0.88`** (constant bevel angle) so tips never jump off a cliff! |
| **Diagonal Spiral Gadroons** | `build_spiral_gadroon_band` | Moderate (S-Tier) | Cap 07 | Pack pods cheek-to-cheek (`max_hw ≈ 0.56 * pitch * cos(tilt)`) at `~30°` tilt, and separate tops from framing ropes by a `0.4 mm` recessed fillet channel. |

---

## 3. Guaranteed-Watertight Boolean & Mesh Hygiene Rules (`open=0, nm=0, islands=1`)

Every non-Tripo cap in our library compiles in **1–6 seconds** with **zero non-manifold edges** by following 5 mandatory hygiene rules:
1. **`closed_loop=True` for All Closed Rings:** Never sweep a `0..2π` ring (`oculus`, `rose_ring`) with `cap_ends=True` — overlapping start/end caps immediately cause `20–30` non-manifold edges. Wrap `rings[-1] → rings[0]` seamlessly with `endpoint=False`.
2. **Stagger `base_sink` Across Coplanar Relief Layers:** Never anchor 40 overlapping relief sweeps on the exact same bottom Z plane (`z = 0.800000`). Stagger `base_sink` by `0.04–0.08 mm` per layer (`0.50, 0.58, 0.66, 0.76`) so `manifold3d` `batch_boolean(Add)` produces zero numerical dust slivers.
3. **Micro Phase-Shift the Tile Clip Box (`x_shift = 0.013–0.017 mm`):** Never slice a periodic tile directly down a motif symmetry ridge (`x = 0.0` or `x = 160.0`) — shifting the `160.0 mm` clip window by `0.017 mm` avoids coplanar symmetry-plane edges while keeping exact `160.0 mm` width.
4. **Never Use Naive `ref × t` Frenet Frames:** On 3D weaving ropes and plaits, always project `+Z` perpendicular to the curve tangent (`up = Z - (Z·t)t`, `lat = up × t`) so cross-sections never suffer sudden diagonal twist flips.
5. **Never Use Coarse Raster Heightfields (`ProtoB` Post-Mortem):** Pixel-grid medial-axis heightfields + Gaussian blur destroy edge arrises, turn braids into melted frosting, and create uncontrollable blob overhangs. Pure analytical `manifold3d` sweeps are **10× faster**, **100% watertight**, and **visually indistinguishable from real lost-wax cast bronze**.
