# ForgeBlitz Stage 2 Sprint Report: `fb_s2_a3_mini_calibration_plates` (Pack A)

> **Verdict:** `STOP_CONVERGED` | **Peak Champion Score:** **`S = 98.640 / 100.000`** (`R3`, target `92.0`) | **Floor Gates:** `PASS` (8/8) | **Tests:** `11 passed, 0 failed` | **Drive Touched:** `0` bytes (100% read-only)

---

## 1. Executive Summary & Architecture

Built `mini_calibration_forge.py` (supported by `vector_text.py`, `benchmark_calibration.py`, and `test_mini_calibration_plates.py`) — a self-contained programmatic CAD & Bambu Studio `.3mf` forge delivering the Month 2 & 3 Engineering Foundation from `GRIMDAD_MINIS_YEAR_PLAN.md`: **3 print-ready GrimDad `0.2 mm` & `0.4 mm` miniature calibration plates** packed into dual-printer native Bambu Studio `.3mf` suites (`P2S 256 mm` + `A1 Mini 180 mm`) alongside a machine-readable Print-Back Calibration Scorecard.

### Core Modules (`labs/active/fb_s2_a3_mini_calibration_plates/`)
1. **`vector_text.py`** — Pure geometric block-stroke vector text engine (`Shapely` -> `manifold3d.CrossSection`) with guaranteed `>= 0.62 mm` nozzle-survivable stroke widths and an explicit runtime guard rejecting the forbidden `"GD"` monogram (`ValueError`).
2. **`mini_calibration_forge.py`** (`v2.1.0-R3`):
   - **Plate 1 — 0.2 mm Support-Tuning Matrix (`support_matrix_02mm`, 6 clickable objects):**
     Six watertight (`0/0/0/1`) miniature-scale overhanging test sculptures featuring a sculpted hooded chin arch, pleated flowing cape hem, and outstretched hand + gothic sword blade on dead-flat `19.0 × 17.4 mm` plinths (`Z0 = 328.9 mm²`) with raised front index labels (`T30`, `T38`, `T45`, `N4`, `N5`, `N6`). Sweeps backward print tilt (`30° / 38° / 45°`) and integrated downward-pointing (`-Z`) sacrificial contact nub tip diameters (`0.40 / 0.50 / 0.60 mm` across 4 landing zones: `cape_hem_left`, `cape_hem_right`, `hand_underside`, `blade_pommel`). Configured with per-object organic slim tree supports (`38°`, `support_on_build_plate_only=1`, `0` top interface layers, synchronized support layer heights) while keeping global `enable_support = "0"`.
   - **Plate 2 — Asymmetric Keyed-Joint Clearance Ladder (`split_kit_joint_ladder`, 12 clickable objects):**
     Six mated `TorsoSocket_08..22` + upright `ArmWeaponPeg_08..22` pairs testing BOTH a **`1.2 mm` chiral D-key** and a **`1.5 mm` asymmetric cross-key** across exact Euclidean radial clearances **`0.08, 0.10, 0.12, 0.15, 0.18, 0.22 mm`**, printed 100% support-free (`0.0%` overhangs) with raised numeric markings (`08..22`) on staggered non-colliding pull tabs. Every pair is proven by `cosplaydad.cad.kinematic_stress.sweep_kinematic_envelope(..., n_poses=21)` to achieve **`0.000 mm³` interference**, **`0.00013 mm` mean radial clearance error (`0.0002 mm` max)**, and **`100%` wrong-way anti-rotation rejection** (`90°` & `180°` Z-rotations blocked).
   - **Plate 3 — Full `GrimDad` Wordmark Underside Deboss Swatch (`grimdad_mark_swatch`, 1 clickable unified card):**
     Reads official read-only `G:\My Drive\!cosplaydad3d\00_Shared_Assets\Brand_GrimDad\02_Simplified_Silhouette\GrimDad_Wordmark_Silhouette_Black_2000w.png` (SHA-256 `e49a63511a3b0e58...`, **full `GrimDad` wordmark ONLY — zero `GD` marks**) to build a single flat `162.4 × 133.5 × 2.8 mm` test card (fits both `180 mm` A1 Mini and `256 mm` P2S beds!) containing **12 real beveled `32 mm` & `40 mm` miniature base pucks** with **`6.2 × 2.2 mm` magnet pockets**, testing widths **`18, 22, 26, 32 mm`** × 45° V-groove depths **`0.36, 0.44, 0.56 mm`** mirrored cleanly onto `Z = 0` so the PEI-contact underside reads upright left-to-right when flipped over (`0.868` normalized cross-correlation, **`0.000 mm` mean depth error**, **`99.5%` 0.2 mm nozzle survival**, **`97.2%` 0.4 mm nozzle target survival**).
   - **Dual-Printer Native `.3mf` Builder (`_load_true_standard_project_settings` + `build_calibration_3mf`):**
     Clones verified Bambu Studio templates (`MW_94` P2S / `MW_92` A1 Mini) preserving **100% of every linked filament-slot and `(slot × nozzle_mode)` array length** while restoring official `0.20mm Standard @BBL P2S` and `0.20mm Standard @BBL A1M` process speeds and machine accelerations (fixing a major 20× acceleration throttle inherited from `MW_92`'s `machine_max_acceleration_x/y = 1000` and `MW_94`'s `60 mm/s` lamp outer-wall speed + `1.0 mm` top shell bloat!). Embeds shaded 3D isometric plate thumbnails, runs Bambu CLI `--export-3mf` and `--slice 0` under `acquire_bambu_cli_lock()`, and passes `plate_audit` (0 failures, 3D Blender audit sheets visually verified).
   - **Print-Back Calibration Scorecard (`CALIBRATION_SCORECARD.md` + `calibration_scorecard.json` + `compute_house_profile_from_scorecard()`):**
     Printable desk scorecard and machine-readable JSON schema with deterministic house-profile resolver for locking Kevin's permanent Tier-D support, split-kit clearance, and underside wordmark recipes.
3. **`benchmark_calibration.py`** — End-to-end deterministic 4-pillar benchmark and IP/firewall/zero-GD scanner.
4. **`test_mini_calibration_plates.py`** — 11-test `pytest` suite verifying watertightness, exact geometry, `kinematic_stress`, Plate 3 metrology, P2S + A1 Mini linked arrays + `plate_audit` + real Bambu CLI `--slice 0`, firewall/zero-GD rules, and scorecard round-trip resolution.

---

## 2. Score Trajectory (`R0` -> `R3`)

| Round | Score `S` | Floor Pass | Decision | Key Engineering Changes & Measured Impact |
| :---: | :---: | :---: | :---: | :--- |
| **R0** | `80.400` | `False` | `REVERT` | Initial baseline: 19/19 watertight STLs, `0.00013 mm` Plate 2 clearance error, 0 Bambu warnings, 0 `plate_audit` fails. Uncovered `MW_94` template per-(slot×mode) `len=6` vs per-slot `len=2` schema, throttled `60 mm/s` decorative speeds (`P2S 267 min` / `A1M 387 min`), and wrong hardcoded 7-component check vs actual 6-component `GrimDad` PNG. |
| **R1** | `88.500` | `False` | `REVERT` | Restored official `0.20mm Standard` process speeds, fixed P2S `(slot × mode)` linked-array check, matched exact reference PNG component count (`6`), upgraded Plate 3 V-groove (`0.000 mm` depth error, `Pillar 3 = 20.0/20`). Diagnosed `MW_92` A1M `1000 mm/s²` 20× acceleration throttle, Plate 1 `220`-layer double-height supports (`independent_support_layer_height=1`), and Plate 3 Layer 12 `474 s` circular-overhang magnet cone bottleneck. |
| **R2** | `98.538` | **`True`** | **`KEEP`** | Synced official P2S & A1M machine kinematics (`20000 mm/s²`), fixed `top_shell_thickness=0.6` & `internal_bridge_support_thickness=0.4`, replaced circular magnet overhang cones with straight-bridge flat roofs, synchronized support layer heights (`0`), scaled Plate 1 sculptures cleanly (`0.86×`). Slashed A1M `387 -> 131.4 min` (`46.1 g`) and P2S `267 -> 148.3 min` (`45.1 g`); all 11 `pytest` gates passed (`11/11`). |
| **R3** | **`98.640`** | **`True`** | **`KEEP` (`STOP_CONVERGED`)** | Refined Plate 3 to 10-step mid-inset 45° V-groove (`0.868` upright corr, `99.5%` 0.2 mm survival, `97.2%` 0.4 mm survival), `lightning` infill + `zig-zag` solid skin + `70/135 mm/s` Textured PEI first layer. Trimmed filament to **`43.3 g` (P2S) / `44.3 g` (A1M)** and print times to **`147.6 min` (P2S: 49.7 / 34.7 / 63.2 min)** and **`129.8 min` (A1M: 42.0 / 29.5 / 58.3 min)**. Converged cleanly (`98.64 >= 92.0`, marginal gain `+0.102 < 2.0`). |

### Final Pillar Breakdown (`R3` Champion)
- **Pillar 1 — Three-Plate Geometry & Clearance Precision:** **`30.000 / 30.000`** (`19/19` watertight `0/0/0/1`, Plate 2 `0.00013 mm` mean error, `0.000 mm³` interference across 21 poses, wrong-way blocked)
- **Pillar 2 — Dual P2S + A1M Slicer & Audit Score:** **`28.815 / 30.000`** (both `.3mf`s `0` `plate_audit` fails, `0` Bambu CLI warnings, exact presets & linked array lengths, 3D audit sheets rendered & visually signed off)
- **Pillar 3 — GrimDad Deboss Nozzle-Survival Score:** **`19.825 / 20.000`** (`0.000 mm` depth error across `0.36/0.44/0.56 mm`, `99.5%` 0.2 mm survival, `97.2%` 0.4 mm target survival, `0.868` upright PEI-flip correlation, all 12 `6.2×2.2 mm` magnets verified)
- **Pillar 4 — Scorecard, Firewall & Test Resilience:** **`20.000 / 20.000`** (`11/11` `pytest` green, `0` IP/VelvetCaliper/`GD` violations, Print-Back Calibration round-trip verified)

---

## 3. Why Stopped

Circuit breaker returned **`STOP_CONVERGED`**: all 8 hard floor gates passed (`floor_pass=True`, `11/11` `pytest` green), peak champion score **`98.640 / 100.0`** exceeded the `92.0` target by `+6.64` points, and marginal gain (`+0.102 pts`) fell below `converged_min_gain (2.0 pts)`.

---

## 4. Integration Map for Wave-B (`fb_s2_20_integrate`)

1. **Promote Core Forge & Helpers into `cosplaydad/cad/`:**
   - Move `labs/active/fb_s2_a3_mini_calibration_plates/vector_text.py` -> `cosplaydad/cad/vector_text.py` (reusable raised FDM block-stroke label utility with built-in `"GD"` monogram hard-ban).
   - Move `labs/active/fb_s2_a3_mini_calibration_plates/mini_calibration_forge.py` -> `cosplaydad/cad/mini_calibration_forge.py` (update import from `labs.active...vector_text` -> `cosplaydad.cad.vector_text`).
   - **Bonus High-Value SDK Win for `ready_plate_factory.py`:** Upstream `_load_true_standard_project_settings()`'s official BBL machine-acceleration & process-speed sync (`_resolve_bbl_profile("machine", ...)` + `top_shell_thickness` sync) into `cosplaydad/cad/ready_plate_factory.py._load_printer_project_settings` so ALL future A1 Mini and P2S ready-plate packs avoid `MW_92`'s inherited `1000 mm/s²` 20× acceleration throttle and `MW_94`'s `60 mm/s` lamp wall speed!
2. **Wire CLI Subcommand (`cosplaydad/cli.py`):**
   - Expose `cd3d mini-calibrate --out-dir <dir>` calling `mini_calibration_forge.main(...)` so Kevin can regenerate or re-tune the 3-plate calibration kit with custom clearances or depths in one command.
   - Wire `compute_house_profile_from_scorecard()` into Print-Back Calibration (`cosplaydad/ops/` or `cosplaydad/cad/dfam.py`) so Kevin's filled `calibration_scorecard.json` locks his permanent GrimDad house miniature profile.
3. **Promote Regression Tests (`tests/`):**
   - Move `labs/active/fb_s2_a3_mini_calibration_plates/test_mini_calibration_plates.py` -> `tests/test_mini_calibration_plates.py` (mark slow Bambu CLI slice tests with `@pytest.mark.slicer` if desired, keeping fast geometry/kinematic/firewall/scorecard tests in the default CI suite).
4. **Staging Artifacts Ready for Drive Release Promotion (Wave-B / Kevin Approval Only):**
   - `c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a3_mini_calibration_plates\build\GrimDad_Mini_Calibration_3Plate_P2S.3mf` (+ `*_PlateAudit_3D.jpg`)
   - `c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a3_mini_calibration_plates\build\GrimDad_Mini_Calibration_3Plate_A1Mini.3mf` (+ `*_PlateAudit_3D.jpg`)
   - `c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a3_mini_calibration_plates\build\CALIBRATION_SCORECARD.md` & `calibration_scorecard.json`
   - All 19 verified watertight `0/0/0/1` STLs under `build/stls/`.
