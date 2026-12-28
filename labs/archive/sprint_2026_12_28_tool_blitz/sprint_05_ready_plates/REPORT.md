# `sprint_05_ready_plates` — Ready-Plates-First Parametric-to-Multi-Plate `.3mf` Compiler

**Status:** `STOP_CONVERGED` (Peak Champion: **Round R3**, Composite Score **`S = 99.395 / 100.0`**, All Hard Floor Gates **PASS**, **`10 / 10`** `pytest` green)

---

## 1. Executive Summary

Built a general **"Ready-Plates-First" Parametric-to-Multi-Plate `.3mf` Compiler** (`ready_plate_factory.py` + `presets.py`) that converts BOTH **OpenSCAD `.scad` parameter matrices** and **Python `manifold3d` callable generators** into **1-click ready-to-print dense multi-plate `.3mf` packs** for BOTH **Bambu Lab P2S (`256×256 mm`, `0.20mm Standard @BBL P2S`)** and **Bambu Lab A1 Mini (`180×180 mm`, `0.20mm Standard @BBL A1M`)**, verified end-to-end by real Bambu Studio CLI slicing (`--slice 0`) and `plate_audit.audit_3mf`, accompanied by a MakerWorld-ready **`2400×1800` dark-studio Plate-Index Cheat Sheet PNG** + reconciled `BOM.json` & `BOM.md`.

Across all **3 canonical studio suites × 2 printers (6 `.3mf` packs, 42 dense build plates)**:
- **1,268 separate clickable printable objects** packed (`+180` objects / `+16.5%` capacity over R0 rectilinear grid baseline).
- **42 / 42 plates** pass real `bambu-studio.exe --slice 0` with **`0` floating-region warnings**, exact object counts, and verified Bambu PLA Basic (`1.26 g/cm³`, `21 mm³/s`) grams & print times.
- **6 / 6 `.3mf` packs** pass `cosplaydad.cad.plate_audit.audit_3mf(..., render_3d=False)` with **`0` failures**, `100%` standard Bambu presets, embedded shaded 3D isometric thumbnails, and strict pairwise clearance `>= 2.999 mm` (`>= 6.0 mm` bed margin).

---

## 2. Architecture

Owned sprint modules in `labs/active/sprint_05_ready_plates/`:
1. **`ready_plate_factory.py`** — Core reusable compilation, packing, `.3mf` packaging, Bambu CLI verification, and `2400×1800` Plate-Index graphic engine:
   - **Dual-Source Compiler (`compile_part`, `compile_suite_parts`)**: Supports OpenSCAD `.scad` (`--backend=manifold`, robust executable resolver with `C:\tools\OpenSCAD*` fallback), Python `manifold3d` callables, and pre-built STLs. Uses content-hash STL caching + `ThreadPoolExecutor` parallel compilation (`13.0s -> 1.45s` warm, `9×` speedup) and extracts exact 2D cross-section outer/hole/recess contours via `manifold3d.Manifold.slice()`.
   - **Multi-Strategy Dense Plate Packer (`pack_plate`)**:
     - `grid`: Baseline rectilinear grid packer.
     - `smart_hex`: Evaluates Grid, Standard Hex (H/V), **Adaptive Stretched-Row Variable-Pitch Hex** (compresses staggered vertical pitch `dy = sqrt((D+g)² - (px/2)²)` across full usable width), Quincunx, **Exact 2-Zone Mixed-Orientation Guillotine** (searches all `(k_0°, k_90°)` horizontal & vertical splits), and **Unified-Slot Pair Packing** for matched Male/Female sets.
     - `optimal` (Champion default): Adds **Hybrid Voronoi-Void + Tilted-Hex + 3-Stage Diameter-Inflation Continuation L-BFGS-B Soft-Sphere Circle Optimizer** (exact vectorized NumPy energy gradients + post-convergence clearance relaxation) and **Exact Alternating-Pitch `(dx_arch, dx_back)` 0°/180° Arch-Interlocking** for curved asymmetric polygons (D-rings).
     - Optional **`max_plate_minutes`** per-plate print-time cap for Bambu Handy quick-print profiles.
     - **Strict Pre-Export Geometric Verifier (`verify_plate_placements`)**: Verifies every instance lies strictly inside `[6.0, bed - 6.0]` and every pair has exact 2D Euclidean/Shapely clearance `>= gap_mm`.
   - **Dual-Printer Native Bambu `.3mf` Builder (`build_multiplate_3mf`)**: Supports BOTH P2S (`256×256`, `pitch=307.2 mm`, `0.20mm Standard @BBL P2S`) and A1 Mini (`180×180`, `pitch=216.0 mm`, `0.20mm Standard @BBL A1M`). Resolves official installed BBL system filament profiles (`Bambu PLA Basic @BBL P2S` / `@BBL A1M`, fixing `filament_density=1.26` and `filament_max_volumetric_speed=21` on A1M templates!), writes shared `/3D/Objects/object_k.model` meshes referenced by separate clickable wrapper `<object>`s with full Z-rotation matrices, normalizes via `bambu-studio.exe --export-3mf` under `acquire_bambu_cli_lock()`, restores clean `plater_name` titles, and injects shaded 3D isometric `Metadata/plate_N.png` + `plate_N_small.png` thumbnails.
   - **Real Slicer & Audit Gate (`verify_3mf_with_bambu_slicer`)**: Runs `plate_audit.audit_3mf(..., render_3d=False)` AND `bambu-studio.exe --slice 0` under `acquire_bambu_cli_lock()`, extracting exact per-plate `warning_message`, `total_used_g`, and `total_predication / 60.0` min from `result.json`.
   - **Studio-Pro `2400×1800` Plate-Index Cheat Sheet & BOM Generator (`render_plate_index_graphic`, `write_bom_files`)**: Renders true-geometry hollow/beveled 2D cross-section footprints (open converter rings, triglide dual webbing slots, D-ring cutouts, Fastex buckle prongs/slots, hollow base rims) with contact shadows on PEI bed grids, adaptive Split-Card (`2×2`, `3×3`) vs Vertical-Card (`4×2`) layouts, auto-fitted zero-clip typography, official `GrimDad` full-metal wordmark lockup (blue family only) / `@CosplayDad3D` dark-studio styling, and reconciled `BOM.json` + `BOM.md`.
2. **`presets.py`** — Production parametric suites:
   - `GRIMDAD_ROUND_BASES`: 8 round sizes (`25, 28.5, 32, 40, 50, 60, 80, 100 mm`) from read-only Drive `01_universal_miniature_bases2026.scad`.
   - `GRIMDAD_CONVERTER_RINGS`: 4 open adapter rings (`25→28.5, 25→32, 32→40, 40→50 mm`) from read-only Drive `03_base_size_converters.scad`.
   - `COSPLAY_STRAP_HARDWARE`: Pure Python `manifold3d` 20mm / 25mm / 38mm Triglides, Armor D-Rings, and Compliant Fastex Quick-Release Buckle Pairs (`cosplaydad.cad.mask_buckle` v2.0) with full `>= 20.0 mm` (`20.0 / 20.5 / 24.0 mm`) **`COSPLAY / DAD 3D`** Primary Armorer's Shield debossed via `cosplaydad.cad.maker_mark` (zero retired `CD3D`).
   - `GRIMDAD_MOVEMENT_TRAYS`: Bonus squad movement tray suite from read-only Drive `02_parametric_movement_trays.scad`.
3. **`benchmark_ready_plates.py`** — Deterministic 6-pack (42-plate) objective benchmark & `circuit_breaker.py` harness.
4. **`test_ready_plate_factory.py`** — 10-test unit + integration `pytest` suite.

---

## 3. Score Trajectory (`R0` → `R3`)

Formula: `S = 30 * slicer_zero_warning_pass_rate + 25 * dual_p2s_and_a1m_plate_completeness + 25 * mean_plate_packing_efficiency_score + 20 * plate_index_graphic_and_bom_accuracy_score`

| Round | Strategy / Key Changes | Slicer (30) | Complete (25) | Packing (25) | Graphic/BOM (20) | **Score `S`** | Delta | Objects | Mean Cov | Compile (s) | Verdict |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | Baseline: rectilinear grid, sequential compile, basic bbox PNG | 30.00 | 25.00 | 21.14 | 5.00 | **81.138** | — | 1,088 | 65.46% | 13.00s | `CONTINUE` |
| **R1** | Stretched-Row Hex + Quincunx + 2-Zone Mixed-Rot Guillotine + Unified-Slot Pairs + Parallel Hash Cache + Isometric 3MF Thumbs + True-Hull PNG | 30.00 | 25.00 | 23.68 | 15.00 | **93.679** | +12.541 | 1,239 | 74.99% | 7.35s | `CONTINUE` |
| **R2** | Hybrid Voronoi/Inflation-Continuation L-BFGS-B Circle Packer + Alternating 0°/180° Arch-Interlocking + `studio_pro` Split/Vertical Graphic + `BOM.md` | 30.00 | 25.00 | 24.39 | 19.17 | **98.561** | +4.882 | 1,268 | 77.31% | 1.43s | `CONTINUE` |
| **R3** | True 2D Hollow/Beveled Silhouettes + Zero-Clip Auto-Fit Typography + Spacious 2×2 Profile Panel + Dark-Studio Luminance Calibration + Tilted-Hex Seeds | 30.00 | 25.00 | 24.39 | 20.00 | **99.395** | +0.834 | 1,268 | 77.31% | 1.45s | **`STOP_CONVERGED`** |

### Why Stopped (`STOP_CONVERGED`)
Circuit Breaker Rule 1 triggered deterministically on Round R3: all Hard Floor Gates passed (`floor_pass=True`, `10/10` pytest, `42/42` plates 0 Bambu CLI warnings), peak score `99.395 >= 90.0` target, and marginal gain `+0.834 < 2.0 pts` (remaining `0.605` pts is bounded by discrete finite-square integer circle-packing limits on large `N` plates).

---

## 4. Peak Champion (R3) Benchmark Highlights

| Suite | Printer | Plates | Objects | Mean Eff | Mean Fill | Sliced PLA | Sliced Time | Slicer Warnings |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `GRIMDAD_ROUND_BASES` | P2S (256mm) | 8 | 275 | 0.971 | 73.9% | 709.0g | 21h 24m | **0** |
| `GRIMDAD_ROUND_BASES` | A1 Mini (180mm) | 8 | 123 | 0.977 | 65.9% | 305.6g | 14h 49m | **0** |
| `GRIMDAD_CONVERTER_RINGS` | P2S (256mm) | 4 | 168 | 0.954 | 78.2% | 186.5g | 8h 42m | **0** |
| `GRIMDAD_CONVERTER_RINGS` | A1 Mini (180mm) | 4 | 76 | 0.973 | 73.8% | 82.1g | 5h 30m | **0** |
| `COSPLAY_STRAP_HARDWARE` | P2S (256mm) | 9 | 427 | 0.982 | 84.8% | 1,166.2g | 53h 42m | **0** |
| `COSPLAY_STRAP_HARDWARE` | A1 Mini (180mm) | 9 | 199 | 0.984 | 83.0% | 530.6g | 37h 50m | **0** |

Notable individual capacity gains (`R0 Grid -> R3 Optimal`, strictly verified `>= 3.0 mm` gap):
- **P2S 80mm Round Bases**: `4 -> 8` (**+100%**, exact 8/8 Packomania optimum!)
- **P2S 60mm Round Bases**: `9 -> 14` (**+55.6%**, exact 14/14 Packomania optimum!)
- **A1M 40mm Round Bases / Converters**: `9 -> 15` (**+66.7%**, exact 15/15 Packomania optimum!)
- **A1M 60mm Round Bases**: `4 -> 6` (**+50.0%**, exact 6/6 Packomania optimum!)
- **P2S 25mm Round Bases**: `64 -> 81` (**+26.6%**)
- **A1M 20mm Quick-Release Buckles**: `6 pairs -> 8 pairs` (**+33.3%**, 91% fill!)
- **A1M 38mm Quick-Release Buckles**: `3 pairs -> 4 pairs` (**+33.3%**)
- **P2S 38mm Armor D-Rings**: `24 -> 28` (**+16.7%**, alternating 0°/180° arch-interlocking!)

---

## 5. Graduation Instructions for Integration Pass (`cosplaydad/`)

When promoting this sprint into `cosplaydad/`:
1. **Promote Core Engine**: Move `labs/active/sprint_05_ready_plates/ready_plate_factory.py` -> `cosplaydad/cad/ready_plate_factory.py` and `presets.py` -> `cosplaydad/cad/ready_plate_presets.py` (updating the single relative import in `ready_plate_presets.py` to `from cosplaydad.cad.ready_plate_factory import PartSpec, PlateSpec, SuiteSpec`).
2. **Update `cosplaydad/config.py` (recommended)**: Add `C:\tools\OpenSCAD*\openscad.com` / `openscad.exe` scanning to `find_openscad_exe()` so all studio modules inherit the OpenSCAD Nightly fallback discovered here.
3. **Wire CLI Subcommand**: Register `cd3d ready-plates <preset|manifest> --printers p2s,a1m --out <dir>` in `cosplaydad/cli.py`.
4. **Promote Tests**: Copy `test_ready_plate_factory.py` -> `tests/test_ready_plate_factory.py` (repointing imports to `cosplaydad.cad.ready_plate_factory` and `cosplaydad.cad.ready_plate_presets`).
5. **Archive Staging**: Staged R3 `.3mf` packs, `2400×1800` Plate-Index PNGs, and `BOM.json`/`BOM.md` files live at `c:\P\CosplayDad3D\_local_blitz_staging\sprint_05_ready_plates\round_R3\`.
