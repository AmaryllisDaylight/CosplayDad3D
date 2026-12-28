# Sprint 04 Report: FDM-Calibrated Surface Craft & Paint-Groove / No-AMS Snap-Inlay Engines

- **Sprint ID:** `sprint_04_surface_craft`
- **Final Verdict:** `STOP_CONVERGED` (Peak Champion: **R2**, Composite Score **S = 93.55 / 100**, Target `>= 90.0`, Last Gain `+1.13 < 2.0` converged threshold)
- **Wall-Clock Elapsed:** `46.4 min` (`3` full benchmarked rounds: `R0`, `R1`, `R2`)
- **Automated Tests:** **18 / 18 PASSED** (`0` failures)
- **Real Bambu Studio CLI QA (`0.20mm Standard @BBL P2S`, zero supports, zero brim):** **12 / 12 plates CLEAN** (`0` floating-region or slicer warnings)
- **Watertightness (`audit_stl_watertight`):** **100% (`0` open edges, `0` non-manifold edges, `0` degenerate tris, `1` island)** across all 6 tiles, curved armor, vertical wall, heraldic brooch (both modes + inserts), and read-only real specimens (`MW_500`, `MW_310`)

---

## 1. Architecture Delivered

All code and tests reside strictly inside `labs/active/sprint_04_surface_craft/`:

1. **[surface_craft_v2.py](file:///c:/P/CosplayDad3D/labs/active/sprint_04_surface_craft/surface_craft_v2.py)** — Reusable, FDM-calibrated procedural 3D surface-craft engine built over C++ `manifold3d.Manifold.refine_to_length()` + vectorized NumPy fields + C1-filleted bevels + Taubin anti-spike polish + monotonic overhang guard:
   - **`gothic_ashlar_weathered`**: Staggered running-bond dressed cathedral limestone blocks, crisp 45° beveled mortar channels, per-block relief steps, asymmetric corner arris spall chips, split-quarry cleavage planes, travertine pits, and hand-chisel stone tooth.
   - **`forged_battle_steel`**: Staggered overlapping circular ball-peen / planishing hammer blows (using smooth-min spherical caps to form organic forged cusp ridges with zero honeycomb Voronoi artifacts), raised beveled armor border flange + recessed fuller channel, 8 forged dome rivets, and smooth C1-filleted tapered battle-scar gouges with raised metallic burrs.
   - **`stitched_cosplay_leather`**: Overlapping skived cosplay leather armor panels, clean depressed stitch troughs (masked free of hide grain), plump angled waxed-linen saddle-stitch cords (`>= 1.25 mm` wide), aged brass corner rivets, leather pebble hide grain, and sweeping organic flex creases.
   - **`carved_wood_grain`**: Three vertical hand-hewn oak planks separated by deep straight 45° chamfered plank seams, forged square-headed iron nails, flat-planed timber grain plateaus incised with two-scale fibrous winterwood crevices (eliminating corrugated sine-wave taffy artifacts), deflected-flow wood knots, and broad hand-adze facets.
   - **`runic_filigree_inlay`**: Recessed chased dark-bronze field (stippled dimple matte contrast) framed by double beveled Gothic border rails, over/under interlaced Celtic braid, corner rosette medallions, cardinal studs, central Gothic diamond medallion, and deeply carved C1-filleted V-grooved bind-rune sigils.
   - **`layered_fabric_drape`**: Dramatic sculptural cloak folds radiating from a gathered clasp origin, overlapping rolled double-hem outer cloak layer with running hem stitches, and true interlocking perpendicular warp/weft basket-weave linen threads (zero egg-carton dot artifacts).
   - **Built-in FDM Survival Metric Analyzer (`analyze_fdm_survival`)**: Measures exact watertightness & flat `Z=0` bed contact, curvature cliff-spike % (`audit_surface_spikes`), flat AND vertical-wall `> 50°` overhang area %, `0.4 mm` disk morphological open/close nozzle convolution survival %, median positive ridge width (`mm`), effective groove depth (`mm`), and optional real Bambu Studio CLI zero-floating-region verification (`bambu_slice_qa`).
   - **Substrates & Protection**: Includes `build_flat_benchmark_tile()`, `build_curved_armor_substrate()` (cylindrical arc-length UV projection without texture stretching), `protect_boxes` geometric preservation, and `vertical_print_axis` monotonic overhang clamping.

2. **[paint_groove_inlay.py](file:///c:/P/CosplayDad3D/labs/active/sprint_04_surface_craft/paint_groove_inlay.py)** — Dual-mode color-separation CAD engine supporting **3 unified 2D inputs** (Shapely/polygon map, `RegionMask2D` 2D NumPy integer label masks, and built-in SVG XML parser `parse_svg_regions` supporting `<path>` with holes, `<polygon>`, `<rect>`, `<circle>`, `<ellipse>`):
   - **Mode A (`carve_paint_grooves`)**: Projects region boundaries onto ANY flat or curved 3D `Manifold` (using upper-envelope KDTree sampling so hollow wearable masks never self-pollute) and subtracts a **continuous multi-ring lofted transverse V-groove cutter** (`0.55–0.75 mm` wide × `0.65 mm` deep, corner miter cones only at `> 22°` bends -> zero segment-junction ticks, zero coplanar faces). Includes direct ray-cast cross-section verification (`verify_paint_grooves`).
   - **Mode B (`split_no_ams_inlays`)**: Splits color regions (including multi-island regions and polygons with interior holes) into a recessed carrier body (45° pocket-rim lead-in chamfers) + separate color inserts shrunk radially by Goldilocks **`+0.25 mm` XY clearance**, with 45° elephant's-foot-proof bottom lead-in chamfers, 45° proud top catchlight bevels, curved-substrate top conforming, and dead-flat `Z=0` printable poses. Includes exact 3D boolean & mid-pocket slice verification (`verify_snap_inlay_fit`).
   - **3-Color Heraldic Cosplay Brooch Benchmark (`build_heraldic_brooch_benchmark`)**: `64 × 76 × 8.5 mm` Gothic heater shield embedding the official full **`COSPLAY / DAD 3D`** Primary Armorer's Shield Maker's Mark (`22.0 mm` wide `>= 20 mm`, never retired `CD3D`) on its `Z=0` underside at `0.36 mm` depth (verified `17` crisp shield holes AND `0` Bambu floating-region warnings!).

3. **[benchmark_surface_craft.py](file:///c:/P/CosplayDad3D/labs/active/sprint_04_surface_craft/benchmark_surface_craft.py)** — End-to-end round harness executing all 6 tiles, curved armor, vertical wall, 3-color brooch (Mode A & Mode B), read-only real studio specimens (`MW_500_balcony_floor_dropin.stl` & `MW_310_Genshin_Abyss_Mage_Mask`), multi-plate `.3mf` Bambu Studio CLI QA (`acquire_bambu_cli_lock`), and Headless Blender 5.2 Cycles/OPTIX (`acquire_blender_gpu_lock`) rendering `1600px` 3×2 dry-brush/dark-wash + `4x` raking clay loupe contact sheets.

4. **[test_surface_craft_v2.py](file:///c:/P/CosplayDad3D/labs/active/sprint_04_surface_craft/test_surface_craft_v2.py)** — 18 automated unit & regression tests validating every hard floor gate.

---

## 2. Score Trajectory (`R0` -> `R2`)

| Round | Decision | Composite `S` | `fdm_30` | `bambu_wt_25` | `craft_25` | `inlay_20` | Visual Rubric (0-10) | Bambu CLI | Key Engineering Breakthroughs |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | KEEP | **87.79** | 28.00 | 22.92 | 17.38 | 19.49 | 6.15 | 10/12 | Baseline 6 modifiers + swept V-grooves + No-AMS snap-inlay (`0.250 mm` gap, `0.0 mm^3` clash). Visual audit caught reversed `smoothstep` leather bug, honeycomb steel, egg-carton fabric dots, taffy wood, diagonal rune sawtooth, and `0.68 mm` underside mark floating warning. |
| **R1** | KEEP | **92.42** (`+4.63`) | 28.01 | **25.00** | 19.92 | 19.49 | 7.83 | **12/12** | Circular smooth-min planishing hammer blows, flat-planed oak timber + incised grain furrows, interlocking basket-weave linen, C1-filleted V-grooves, continuous multi-ring curved groove sweeps, `0.36 mm` Bambu-clean `COSPLAY / DAD 3D` underside mark (`12/12` clean!). |
| **R2** | KEEP (`STOP_CONVERGED`) | **93.55** (`+1.13`) | 27.39 | **25.00** | **21.67** | 19.49 | **8.51** | **12/12** | Fixed reversed `smoothstep` inside leather hide + restored diagonal flap stitches, deepened sculptural cloak drape + refined weave (`0.13 mm`), flatter dressed ashlar, crisp straight wood plank seams + two-scale oak grain, tighter steel peens (`0.05%` cliff), chased runic field, fixed SVG `viewBox` Y-flip (`2*y0 + h`), expanded suite to 18/18 tests. |

### Final R2 Quantitative Metrics (All 6 Tiles + Brooch + Real Specimens)

| Specimen | Tris | Watertight | 0.4 mm Survival | Ridge W (mm) | Groove D (mm) | Cliff % | Flat Ov>50° | Bambu CLI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `gothic_ashlar_weathered` | 319,952 | PASS | **98.9%** | 2.20 | 0.89 | 1.45% | 0.00% | CLEAN |
| `forged_battle_steel` | 319,952 | PASS | **99.5%** | 2.40 | 0.63 | 0.05% | 0.00% | CLEAN |
| `stitched_cosplay_leather` | 319,952 | PASS | **97.6%** | 1.27 | 0.59 | 1.06% | 0.00% | CLEAN |
| `carved_wood_grain` | 319,952 | PASS | **98.1%** | 1.40 | 0.91 | 1.47% | 0.00% | CLEAN |
| `runic_filigree_inlay` | 319,952 | PASS | **98.7%** | 1.71 | 0.71 | 0.52% | 0.00% | CLEAN |
| `layered_fabric_drape` | 319,952 | PASS | **99.7%** | 3.95 | 0.87 | 0.08% | 0.00% | CLEAN |
| `curved_forged_armor` | ~220k | PASS | **97.0%** | — | — | <0.2% | 0.00% | CLEAN |
| `vertical_ashlar_upright` | ~240k | PASS | — | — | — | — | Vert Ov: 1.81% | CLEAN |
| `brooch_paint_grooved` | ~52k | PASS | — | W=0.680 mm | D=0.650 mm | — | Mark: 17 holes | CLEAN |
| `brooch_inlay_carrier` + inserts | — | PASS | — | Gap: **0.250 mm** (min/med/p95) | Clash: **0.00000 mm^3** | Chamfers: OK | Mark: 17 holes | CLEAN (3/3) |
| `MW_500_balcony_floor_dropin` (read-only) | 206,574 | PASS | — | Ashlar deck w/ 4.5 mm edge guard | — | — | — | — |
| `MW_310_Abyss_Mage_Mask` (read-only) | 137,836 | PASS | — | Curved brow paint-grooves | — | — | — | — |

### Visual Proof Contact Sheets (Staging)
- [R2_surface_craft_sheet.jpg](file:///c:/P/CosplayDad3D/_local_blitz_staging/sprint_04_surface_craft/R2/R2_surface_craft_sheet.jpg)
- [R2_inlay_and_specimens_sheet.jpg](file:///c:/P/CosplayDad3D/_local_blitz_staging/sprint_04_surface_craft/R2/R2_inlay_and_specimens_sheet.jpg)

---

## 3. Why Stopped & Noted Post-Graduation Polish Opportunities

The sprint stopped cleanly on **`STOP_CONVERGED`** (Rule 1 of `circuit_breaker.py`): peak score **93.55 >= 90.0** target with all hard floor gates green (`18/18` pytest, `100%` watertight, `12/12` Bambu CLI clean, `0.250 mm` XY snap-inlay gap with `0.00000 mm^3` intersection) and R2 marginal gain `+1.13 < 2.0`.

Three minor visual polish opportunities noted during the R2 visual inspection (worth applying as a lightweight follow-up during or after graduation):
1. `stitched_cosplay_leather`: Soften Voronoi leather pebble amplitude by ~50% (`0.22 -> 0.10`) so hide reads as supple cowhide rather than heavy crocodile/pebbled dragonhide.
2. `layered_fabric_drape`: Replace hard `np.clip(..., max_relief_mm)` with smooth `tanh` soft-limiting (or scale macro folds to `0.95`) so the two highest cloak billow peaks never touch the `+1.45 mm` clamp plateau.
3. Dry-brush Cycles renderer: Disable per-vertex `ShaderNodeNewGeometry.Pointiness` on `flat_shade=True` analytic CAD parts (`brooch_pg`, `brooch_asm`) to avoid interpolated corner-vertex shading wedges across long planar boolean triangles.

---

## 4. Exact Graduation Instructions for `cosplaydad/` (Integration Pass)

During the final Integration pass (outside this isolated sprint fence):
1. **Promote Core CAD Modules:**
   - Copy `labs/active/sprint_04_surface_craft/surface_craft_v2.py` -> `cosplaydad/cad/parts/surface_craft_v2.py`
   - Copy `labs/active/sprint_04_surface_craft/paint_groove_inlay.py` -> `cosplaydad/cad/parts/paint_groove_inlay.py`
   - Verify zero imports from `labs/` or `cosplaydad.labs.autolab` inside both promoted files (already 100% clean — zero `labs` imports in either module!).
2. **Expose in Lazy Foundry SDK & CLI (`cosplaydad/cad/parts/__init__.py` & `cosplaydad/cli.py`):**
   - Register lazy exports for `apply_surface_craft`, `MODIFIER_NAMES`, `SurfaceCraftConfig`, `analyze_fdm_survival`, `carve_paint_grooves`, `split_no_ams_inlays`, `verify_paint_grooves`, `verify_snap_inlay_fit`, and `parse_svg_regions`.
   - Optional CLI subcommands: `cd3d surface-craft <in.stl> --modifier <name> --out <out.stl>` and `cd3d paint-inlay <in.stl> --svg <regions.svg> --mode groove|inlay`.
3. **Promote Tests:**
   - Copy `labs/active/sprint_04_surface_craft/test_surface_craft_v2.py` -> `tests/test_surface_craft_v2.py` and update imports from `labs.active.sprint_04_surface_craft.*` to `cosplaydad.cad.parts.*`.
   - Run `pytest tests/test_surface_craft_v2.py -v` to confirm `18/18` green in the main test suite.
4. **Update Permanent Maker's Mark Depth Note:**
   - Note for `cosplaydad/cad/maker_mark.py` callers: underside `Z=0` PEI debosses of the full `22 mm` `COSPLAY / DAD 3D` shield pass real Bambu Studio CLI (`0.20mm Standard @BBL P2S`, zero supports) with **zero floating-region warnings** at `max_depth_mm=0.36` (17 holes), whereas `>= 0.45 mm` triggers Bambu's `SupportSpotsGenerator` floating-ceiling warning.
