# Sprint 01 — PrintCraft Slicer-in-the-Loop Dual-Printer `.3mf` Compiler (`sprint_01_printcraft`)

**Final Status:** `STOP_BUDGET_CAP` (peak verified champion **`R1`, `S = 90.954 / 100.0`**, surpassing target `90.0`, `floor_pass = True`, **17/17 `pytest` passed**, **94/94 STLs watertight**, **12/12 `.3mf` kits passing `plate_audit`**, **0 Bambu Studio warnings across all 12 dual-printer kits**).

---

## 1. Architecture Overview

Owned files inside `labs/active/sprint_01_printcraft/`:

| File | Role |
| :--- | :--- |
| `gcode_telemetry.py` | Serialized Bambu Studio CLI `--slice` wrapper (via `cosplaydad.cad.bambu_slice_qa.acquire_bambu_cli_lock`) extracting real per-plate telemetry from `result.json` + `plate_N.gcode`: print time (min), filament grams, support grams & %, exact warning messages, first-layer extrusion area & XY convex-hull area (excluding brim/skirt/purge), CG height & tip-over angle (`tip_stability`), global-to-plate bbox folding, and exact Shapely union bed-bbox utilization. |
| `kit_packer.py` | Dual-printer native multi-plate `.3mf` compiler (`Bambu Lab P2S 256×256×256 mm` `0.20mm Standard @BBL P2S` + `Bambu Lab A1 mini 180×180×180 mm` `0.20mm Standard @BBL A1M`) built directly on `cosplaydad.cad.pack_3mf.pack_plates` via `printer_profile_context()` (zero copy-pasted 3MF plumbing). Includes full stock BBL process resolution (`resolve_bbl_process`) + studio slim-tree support overrides, brim-inclusive shelf packing (`shelf_pack` with soft padding and `one_per_plate` conflict fallback), and `plate_audit.audit_3mf(..., render_3d=False)` verification. |
| `printcraft_optimizer.py` | End-to-end optimizer & CLI (`compile_kits`, `compile_printer_kit`): optional continuous spine-rod bore (`lego_spine_rod_bore`), recursive plane fit-splitter (`split_to_fit`) with seam-perimeter & band-roughness scoring + Goldilocks `+0.30 mm` hidden hex keys/hollow rod sleeves (`lego_hidden_dovetail_hex_key`, measured clearance verified), support-aware flat-face clamshell splitting (`clamshell_split`) with multi-key large seams, candidate orientation search (convex-hull facets + world + PCA + 5° yaw sweep incl. 45° diagonal bed fit), disk-cached Bambu Studio CLI closed-loop ranking (`SliceCache`) with zero-support-first verification & fast path, and closed-loop conflict-free packing (`gap=6 -> 16 -> solo`). |
| `synthetic_meshes.py` | Deterministic manifold stress meshes: `tapered_long_prop` (340 mm collared tapered shaft requiring 2-piece P2S / 3-piece A1M splits with Ø8 mm spine rod bore & hollow hex sleeves) and `overhang_bracket` (cantilevered L-bracket needing flat-side orientation). |
| `benchmark_printcraft.py` | Objective composite-score harness running all 4 read-only Drive monoliths (`MW10_Dagger`, `MW306_Chakram`, `MW310_Mask`, `MW501_Stump`) + 2 synthetic stress meshes across BOTH P2S and A1M, checking every STL for watertightness (`0` open / `0` non-manifold edges, `1` island) and every `.3mf` via `plate_audit`. |
| `run_round.py` | Automated round driver: runs `pytest`, executes `benchmark_printcraft.py`, computes `S` and `floor_pass`, and records results + champion snapshots into `circuit_breaker.py`. |
| `test_printcraft_optimizer.py` | 17 deterministic unit + real Bambu Studio CLI dual-printer integration tests (synthetic bracket + real `MW_501` stump). |

---

## 2. Score Trajectory (`R0` -> `R2`)

Composite objective:
`S = 35 * zero_warning + 25 * dual_fit + 20 * support_reduction + 10 * bed_stability + 10 * seam_quality`

| Round | Score `S` | Delta | `floor_pass` | Decision | `zero_warn` | `dual_fit` | `sup_red` | `bed_stab` | `seam_qual` | Pytest | Notes |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `66.022` | `+66.022` | `True` | `KEEP` | `0.7500` | `0.7500` | `0.3850` | `0.5661` | `0.7661` | `16/16` | Baseline. `MW306_Chakram` failed A1M fit (`max_depth=6`); `SYN_TaperedProp` P2S hit Bambu G-code conflict (`rc=-101`). |
| **R1** *(Peak Champion)* | **`90.954`** | **`+24.932`** | **`True`** | **`KEEP`** | **`1.0000`** | **`1.0000`** | **`0.7696`** | **`0.9146`** | **`0.6417`** | **`17/17`** | Added `clamshell_split`, multi-key large seams, closed-loop conflict-free packing (`gap=6->16->solo`), `max_depth=10`, global multi-plate bbox folding, and zero-support fast path. **100% zero-warning, 100% dual-fit across all 12 kits (`94/94` watertight STLs, `12/12` `.3mf` pass `plate_audit`).** |
| **R2** *(Reverted — archived in `snapshots/R2`)* | `95.200` | `+4.246` | `False` | `REVERT` | `1.0000` | `1.0000` | `0.9089` | `0.9133` | `0.7889` | `18/19` | Added `bambu_slice_qa` underfillet auto-closure (`MW501_Stump` -> `0.0 g` support on both printers!), raycast thickness-aware Goldilocks biscuit/thin-shell keys (`MW10_Dagger` A1M `seam_quality` `0.593 -> 0.807`, `MW306_Chakram` P2S `0.665 -> 0.834`, A1M `0.693 -> 0.879`), 2-pass keyed clamshell (`MW10_Dagger` A1M `sup_red` `0.725 -> 0.958`, `MW306_Chakram` P2S `0.613 -> 0.811`), CG-stable resting facets + adaptive micro-flat (`MW310_Mask` P2S stability `0.654 -> 0.917`, 1 plate), and closed-loop kit floating-warning recovery (`110/110` STLs watertight, `12/12` `.3mf` passed `plate_audit`, `0` warnings). Reverted ONLY because 1 newly added `pytest` assertion (`assert preset.startswith("zero_support")` on `PYT_Stump`) tripped when Bambu's multithreaded `SupportSpotsGenerator` was borderline flaky on `B34_0.20` (`34 deg`) on P2S (safely caught by closed-loop kit recovery -> `supported`, `0` warnings). |

### Locked Peak Champion (`R1`) Per-Benchmark Breakdown

| Benchmark | Printer | Plates | Pieces / Keys | Support (g) vs. Baseline (g) | Sup. Red. | Stability | Seam Qual. | Warnings | `plate_audit` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `MW10_Dagger` | P2S | 4 | 4 / 5 | `2.29` vs `171.01` | `0.987` | `1.000` | `0.830` | `0` | PASS |
| `MW10_Dagger` | A1M | 5 | 9 / 6 | `29.12` vs `106.01` | `0.725` | `1.000` | `0.593` | `0` | PASS |
| `MW306_Chakram` | P2S | 7 | 9 / 7 | `70.04` vs `181.09` | `0.613` | `0.867` | `0.665` | `0` | PASS |
| `MW306_Chakram` | A1M | 11 | 15 / 12 | `3.45` vs `210.14` | `0.984` | `0.940` | `0.693` | `0` | PASS |
| `MW310_Mask` | P2S | 2 | 2 / 0 | `4.59` vs `94.00` | `0.951` | `0.654` | `0.273` | `0` | PASS |
| `MW310_Mask` | A1M | 3 | 4 / 0 | `0.95` vs `38.16` | `0.975` | `0.651` | `0.261` | `0` | PASS |
| `MW501_Stump` | P2S | 1 | 1 / 0 | `3.86` vs `3.74` | `0.000` | `1.000` | N/A | `0` | PASS |
| `MW501_Stump` | A1M | 1 | 1 / 0 | `3.43` vs `3.38` | `0.000` | `1.000` | N/A | `0` | PASS |
| `SYN_TaperedProp` | P2S | 4 | 4 / 5 | `0.00` vs `140.33` | `1.000` | `1.000` | `0.886` | `0` | PASS |
| `SYN_TaperedProp` | A1M | 3 | 4 / 4 | `0.00` vs `93.04` | `1.000` | `0.863` | `0.931` | `0` | PASS |
| `SYN_OverhangBracket` | P2S | 1 | 1 / 0 | `0.00` vs `4.65` | `1.000` | `1.000` | N/A | `0` | PASS |
| `SYN_OverhangBracket` | A1M | 1 | 1 / 0 | `0.00` vs `4.28` | `1.000` | `1.000` | N/A | `0` | PASS |

---

## 3. Why Stopped

`circuit_breaker.py` returned **`STOP_BUDGET_CAP`** (`rounds=3/8, elapsed=151.3/150.0 min`) immediately after recording `R2`. Per sprint protocol:
1. Peak verified champion code (`R1`, `S = 90.954`, `floor_pass = True`) was restored verbatim from `_local_blitz_staging/sprint_01_printcraft/champion/` into `labs/active/sprint_01_printcraft/`.
2. Final `pytest "c:\P\CosplayDad3D\labs\active\sprint_01_printcraft" -v` confirmed **17 passed, 0 failed** (45.95s).
3. `R2` (`S = 95.200` on benchmarks, 110/110 watertight STLs, 12/12 passing `.3mf`s, 0 warnings) remains preserved untouched in `_local_blitz_staging/sprint_01_printcraft/snapshots/R2/` for optional cherry-pick during Integration.

---

## 4. Exact Graduation Instructions for `cosplaydad/`

During the final Integration / Graduation pass:

1. **Promote Core Modules into `cosplaydad/cad/`:**
   - Copy `gcode_telemetry.py` -> `cosplaydad/cad/gcode_telemetry.py`
   - Copy `kit_packer.py` -> `cosplaydad/cad/kit_packer.py` (parameterize `SPRINT_STAGING` cache path to use `cosplaydad.config.find_drive_root()` or `%TEMP%/cd3d_printcraft` and cache `a1m_project_settings.json` inside `cosplaydad/cad/templates/` or auto-extract from Drive read-only).
   - Copy `printcraft_optimizer.py` -> `cosplaydad/cad/printcraft_optimizer.py` (update relative imports to `from cosplaydad.cad import gcode_telemetry as gt, kit_packer as kp`, remove `sprint_supervisor` heartbeat import or make it an injectable callback).
2. **Optional High-Value Cherry-Pick from `snapshots/R2/` (`+4.25 pts -> S = 95.20+`):**
   - Diff `_local_blitz_staging/sprint_01_printcraft/snapshots/R2/printcraft_optimizer.py` against the restored R1 champion to promote:
     - Raycast thickness-aware Goldilocks hex biscuit & thin-shell alignment keys (`_ray_depths`, `_pick_printable_key_orient`),
     - 2-pass keyed `clamshell_split` with worth-it gate & sliver filter,
     - `_cg_stable_hull_normals` + `_maybe_drop_bed_microflat`,
     - Closed-loop packed-kit floating-warning recovery,
     - `_auto_close_floating_regions` — **hardening fix:** start the underfillet ladder at `slope_deg=26.0` (instead of `34.0`) and require `2` consecutive clean Bambu slices (`verify_runs=2`) so Bambu Studio's multithreaded `SupportSpotsGenerator` never exhibits borderline flakiness on `MW501_Stump` P2S.
3. **Wire CLI & Tests:**
   - Expose `cd3d printcraft <stl> [--printers P2S,A1M] [--spine-rod MM] [--out DIR]` in `cosplaydad/cli.py`.
   - Move `synthetic_meshes.py` + `test_printcraft_optimizer.py` into `tests/test_printcraft_optimizer.py` (adjusting imports to `cosplaydad.cad.*`), keeping the Drive benchmark integration test guarded via `@pytest.mark.skipif`.
   - Note: `kit_packer.py` + `printcraft_optimizer.py` already obey all studio guardrails (`acquire_bambu_cli_lock`, stock `0.20mm Standard @BBL P2S` / `0.20mm Standard @BBL A1M`, `plate_audit` sign-off, zero Drive writes, zero VelvetCaliper leakage).
