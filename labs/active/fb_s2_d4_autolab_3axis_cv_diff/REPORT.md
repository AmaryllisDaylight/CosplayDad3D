# ForgeBlitz Stage 2 — Pack D Report (`fb_s2_d4_autolab_3axis_cv_diff`)

> **Final Verdict:** `STOP_CONVERGED` (`S = 99.985 / 100`, `floor_pass = True`, `12 passed, 0 failed` in `pytest`)  
> **Sandbox Code:** `c:\P\CosplayDad3D\labs\active\fb_s2_d4_autolab_3axis_cv_diff`  
> **Staging Artifacts:** `c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_d4_autolab_3axis_cv_diff`  
> **Google Drive Integrity:** 100% READ-ONLY verified (`0` bytes / mtimes modified across all 3 Drive benchmarks)

---

## 1. Mission Summary & Architecture

Upgraded AutoLab from a flat Front-only 2D silhouette judge to a **True 3-Axis Orthographic 3D CV Truth Engine + Unified Concept-to-Kit V10 Autopilot** via two clean, zero-regression, Wave-B-ready modules:

### A. `multiview_3axis_cv_diff.py` (Target: `cosplaydad/labs/autolab/multiview_3axis_cv_diff.py`)
- **Single-Pass Batched Headless Blender Cycles/OPTIX Renderer (`render_3axis_ortho`, `render_3axis_ortho_batch`):**
  - Strictly wrapped in `cosplaydad.cad.gpu_lock.acquire_blender_gpu_lock()`.
  - Locks **Front (`-Y`)**, **Side (`+X`)**, and **Top (`+Z`)** orthographic cameras to ONE shared global `ortho_scale_mm` (`mm_per_px` identical across all 3 projections — true third-angle engineering projection) with a camera-parented 3-point raking light rig so all 3 axes receive identical studio lighting.
  - Emits 3 calibrated maps per axis:
    1. **Honest Matte Clay RGBA** (`film_transparent=True` -> exact sub-pixel alpha silhouette + relief shading)
    2. **Linear View-Space Normal Map RGBA** (`view_transform='Raw'`, exact `(N_view * 0.5 + 0.5)`)
    3. **16-bit Linear Metric Depth Map** (`view_transform='Raw'`, millimeter-calibrated `z_cam`)
- **Sub-Pixel Analytical Calibration Gate (`rasterize_stl_axis_calibrated`, `verify_blender_ortho_calibration`):**
  - Uses Blender Cycles's exact `(i + 0.5) / W` pixel-center convention with `4x` supersampled rasterization (`supersample=4`) to cross-check Blender renders against exact CAD projection (`>= 0.987` IoU across all 9 renders on all 3 Drive models, `<= 0.52%` dimension error).
- **Per-Axis + Combined 3-Axis Objective CV Diff (`compare_3axis_bundles`, `compare_stls_3axis`, `compare_stl_to_multiview_concepts`):**
  - Supports both `scale_mode="physical_mm"` and `scale_mode="front_height_locked"` (isotropic across all 3 axes).
  - Computes: `front_iou`, `side_iou`, `top_iou`, `min_axis_iou`, `combined_3axis_iou`, bidirectional boundary **Chamfer (`mm`)** & **HD95 (`mm`)**, **depth-thickness ratio error** (`Y/Z`, `Y/X`, `depth_scale_ratio`), **bilateral X-symmetry drift** (silhouette + depth mirror across Front & Top), lighting-invariant **interior relief SSIM**, **Cavity-NCC**, **thin Canny Edge-F1**, **view-space Normal Cosine Similarity**, and **Metric Depth MAE (`mm`)**.
- **Forensic Front-Only Spoof Classifier & Fail-Closed Judge Adapter (`three_axis_round_qa_gate`):**
  - Combines per-slice local thickness ratios (`local_side_ratio`, `local_top_ratio`), bounding-box depth ratio, centerline slope tilt (`side_slope_delta`, `top_slope_delta`), and bilateral X-symmetry drift to forensically distinguish `FRONT_ONLY_SPOOF_PANCAKE`, `FRONT_ONLY_SPOOF_BLOAT`, `FRONT_ONLY_SPOOF_SHEAR_OR_WARP`, `FRONT_ONLY_SPOOF_TWIST_ASYM`, and `FRONT_ONLY_SPOOF_RELIEF_COLLAPSE`.
  - `three_axis_round_qa_gate(...)` plugs directly into `cosplaydad.labs.autolab.judge.decide_dual_tier` / `unshuffle_and_decide`: even if BOTH blind judges are fooled by a front-only view and vote `DECISIVE KEEP`, the 3-axis gate forces `qa_pass=False` -> **`REVERT`**.
- **Compact `<= 1600 px` Diagnostic Visual Boards:**
  - 3-Axis Calibration Proof Sheet (`962 x 1134 px`) and 3-Axis CV Diff Diagnostic Sheet (`1528 x 1061 px`) with zero-truncation headers.

### B. `autolab_v10_autopilot.py` (Target: `cosplaydad/labs/autolab/v10_autopilot.py`)
- **Staged Fail-Closed Concept-to-Kit Orchestrator (`run_autolab_v10_autopilot`):**
  - **Stage 0 (`intake_guardrails`):** `audit_prop_stl` + `audit_dfam_part`, strict VelvetCaliper/Nora firewall block (`is_firewalled_velvetcaliper_path`), GrimDad IP redlist scan, `Exclusive=OFF`, `Boost Me` title lock, exact `10` tags, title `<= 50` chars, and Maker's Mark policy (`COSPLAY / DAD 3D` shield vs `GrimDad` gothic wordmark — never `CD3D`/`GD`).
  - **Stage 1 (`multiview_3axis_cv_diff`):** Calibrated 3-axis OPTIX render/verification + optional 3-axis reference or multi-view concept diff.
  - **Stage 2 (`ferrari_verifiers`):** Executes `DomainVerifierRegistry.verify(...)` across domain physics + Bambu slicer-in-the-loop (with an isolated-cache full-resolution un-decimated Bambu CLI re-check for dense `> 80k`-tri PIP multi-body assemblies whose 0.28 mm hinge clearances get coarsened by the 80k proxy).
  - **Stage 3 (`printcraft_optimizer`):** Dual-printer `P2S` (`0.20mm Standard @BBL P2S`) + `A1M` (`0.20mm Standard @BBL A1M`) `.3mf` kit compilation (auto-splitting oversized props with Goldilocks `+0.30 mm` hex keys OR preserving intact PIP multi-body assemblies), `plate_audit` 3D visual sign-off (`0` failures), and real Bambu CLI slicing (`acquire_bambu_cli_lock()`).
  - **Stage 4 (`exploded_reel_studio`):** Generates `2400x1800` 4:3 annotated exploded assembly diagram, `1080x1920` 9:16 vertical hook poster, optional `1080x1920` 30fps H.264 `yuv420p` fast-hook MP4 reel (`probe_mp4` verified), and 4-up keyframe pacing strip.
  - **Stage 5 (`audit_rules_v2_manifest`):** Runs real `cosplaydad.publishing.audit_rules_v2` (`extract_3mf_truth_v2`, `VALID_BAMBU_PRESET_PATTERNS`, `REJECTED_BAMBU_PRESETS`, `COSPLAYDAD_FORBIDDEN_NORA_LEAKS`, `TERRAIN_IP_REDLIST`, `AuditReportV2`) across every compiled `.3mf` and guardrail, emitting `audit_rules_v2_manifest.json` + `audit_rules_v2_report.md`.
  - **Stage 6 (`visual_summary_sheet`):** Produces ONE compact `1540 x 1002 px` (`<= 1600 px`) 7-panel proof sheet combining Front/Side/Top ortho clay, 3D Plate Audit, 4:3 Exploded Diagram, 9:16 Hook + Reel Keyframes, and word-wrapped Stage & `audit_rules_v2` Scorecard.
- **Drop-In Integration Layer:** `AutoLabV10Mixin` (zero-regression mixin for `AutoLabSession`) + `autolab_v10_cli` (`cd3d autolab autopilot`) + `diff_3axis_cli` (`cd3d autolab diff-3axis`).

---

## 2. Score Trajectory (`R0` -> `R3`) & Circuit-Breaker Convergence

| Round | Score `S` | `floor_pass` | Traps (35) | Calib (25) | V10 Autopilot (25) | Proof/Clean (15) | Decision / Verdict | Key Engineering Delta |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `80.305` | `False` | `35.000` | `20.722` | `12.083` | `12.500` | `REVERT` / `CONTINUE` | Full-stack baseline: 15/15 traps caught; exposed `-0.5px` calibration offset on thin dagger (`0.9631`), self-triggered firewall key name, `p2s_plate_audit_3d` key lookup, and 80k proxy decimation breaking `MW_500` PIP hinge. |
| **R1** | `91.027` | `False` | `35.000` | `24.985` | `18.542` | `12.500` | `REVERT` / `CONTINUE` | Upgraded to `4x` supersampled `-0.5px` exact calibration (`Cal-IoU >= 0.9872` on all 3 Drive models), forensic local-thickness/slope spoof classifier, clean firewall key, 3D plate audit panel, clean titles. `MW_10` hit 6/6 READY; exposed `ferrari_verifiers` cache-key collision during `MW_500` full-res PIP re-check. |
| **R2** | **`99.985`** | **`True`** | **`35.000`** | **`24.985`** | **`25.000`** | **`15.000`** | **`KEEP`** / `CONTINUE` | Isolated full-res PIP re-check cache (`cache_dir / "fullres_pip"`): `MW_500` sliced un-decimated at `100.0/100` (`0` floating warnings, `139.54g`), both V10 Autopilot runs 6/6 READY, `9/9` pytest green! |
| **R3** | **`99.985`** | **`True`** | **`35.000`** | **`24.985`** | **`25.000`** | **`15.000`** | `REVERT` (tie) / **`STOP_CONVERGED`** | Added `three_axis_round_qa_gate` fail-closed `decide_dual_tier` judge adapter, `diff_3axis_cli`, word-wrapped summary cards, and expanded to `12/12` green pytest tests. Circuit breaker converged (`99.985 >= 92.0`, marginal gain `< 2.0`). |

**Why Stopped:** `forgeblitz_breaker` returned **`STOP_CONVERGED`** (`best_score = 99.985 >= target 92.0`, all hard floor gates passing, marginal gain `< 2.0` pts).

---

## 3. Real Read-Only Drive Benchmark Results

### A. 3-Axis Orthographic Calibration (`4x` Supersampled Analytical Cross-Check)
| Drive Model | BBox (`mm`) | Scale (`mm/px`) | Front `-Y` Cal-IoU | Side `+X` Cal-IoU | Top `+Z` Cal-IoU | Max Dim Err | Pass |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `MW_304B` Jester Mask | `188.1 x 147.5 x 313.1` | `0.567` | `0.9972` | `0.9968` | `0.9973` | `0.18%` | **PASS** |
| `MW_10` Fantasy Dagger | `136.1 x 45.9 x 385.0` | `0.698` | `0.9880` | `0.9872` | `0.9897` | `0.52%` | **PASS** |
| `MW_500` Foldable Ruin | `165.9 x 149.0 x 146.5` | `0.301` | `0.9974` | `0.9973` | `0.9902` | `0.17%` | **PASS** |

### B. 15-Case Adversarial 3D Distortion Trap Matrix (`15/15 = 100.0%` Accuracy)
| Model | Trap Case | Front IoU | Side IoU | Top IoU | Y-Scale | Sym Drift | Front-Only | 3-Axis Verdict | Forensic Spoof Type |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `MW_304B` Mask | `pancake_025` | `0.9995` | `0.2158` | `0.2356` | `0.25x` | `0.004` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_PANCAKE` |
| `MW_304B` Mask | `bloat_200` | `0.9995` | `0.4473` | `0.4751` | `2.00x` | `0.001` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_BLOAT` |
| `MW_304B` Mask | `shear_yz` | `0.9995` | `0.5847` | `0.6182` | `1.45x` | `0.001` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_SHEAR_OR_WARP` |
| `MW_304B` Mask | `asymmetric_twist_yx` | `0.9995` | `0.5826` | `0.5010` | `1.37x` | `0.318` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_TWIST_ASYM` |
| `MW_304B` Mask | `faithful_control` | `0.9995` | `0.9819` | `0.9848` | `1.02x` | `0.000` | PASS | **PASS (0 FP)** | `NONE` |
| `MW_10` Dagger | `pancake_025` | `0.9980` | `0.2513` | `0.2496` | `0.24x` | `0.053` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_PANCAKE` |
| `MW_10` Dagger | `bloat_200` | `0.9980` | `0.4996` | `0.4996` | `2.00x` | `0.012` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_BLOAT` |
| `MW_10` Dagger | `shear_yz` | `0.9980` | `0.1939` | `0.4826` | `2.97x` | `0.024` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_SHEAR_OR_WARP` |
| `MW_10` Dagger | `asymmetric_twist_yx` | `0.9980` | `0.7541` | `0.4812` | `1.39x` | `0.264` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_TWIST_ASYM` |
| `MW_10` Dagger | `faithful_control` | `0.9980` | `0.9838` | `0.9849` | `1.00x` | `0.001` | PASS | **PASS (0 FP)** | `NONE` |
| `MW_500` Ruin | `pancake_025` | `0.9996` | `0.2152` | `0.1034` | `0.25x` | `0.025` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_PANCAKE` |
| `MW_500` Ruin | `bloat_200` | `0.9957` | `0.4389` | `0.1705` | `2.00x` | `0.027` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_BLOAT` |
| `MW_500` Ruin | `shear_yz` | `0.9973` | `0.5699` | `0.3221` | `1.13x` | `0.188` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_SHEAR_OR_WARP` |
| `MW_500` Ruin | `asymmetric_twist_yx` | `0.9996` | `0.9065` | `0.3036` | `1.03x` | `0.127` | FOOLED | **FAIL (CAUGHT)** | `FRONT_ONLY_SPOOF_TWIST_ASYM` |
| `MW_500` Ruin | `faithful_control` | `0.9996` | `0.9827` | `0.9752` | `1.01x` | `0.002` | PASS | **PASS (0 FP)** | `NONE` |

### C. Full End-to-End AutoLab V10 Autopilot Runs
1. **`MW_10_Fantasy_Dagger` (`weapon`, CosplayDad3D line):** **6/6 STAGES PASS (`AUTOPILOT V10 READY`)**
   - 3-Axis Cal-IoU: `0.9872` (`0.52%` dim err)
   - Ferrari Weapon Verifier: `89.0/100 PASS` (cantilever stress + Bambu slicer)
   - Dual-Bed PrintCraft Kits: `P2S` (`2` plates, `3` parts, `1` Goldilocks hex key, `0.20mm Standard @BBL P2S`, `plate_audit` 0 failures + 3D Plate Audit) + `A1M` (`3` plates, `7` parts, `3` hex keys, `0.20mm Standard @BBL A1M`, `plate_audit` 0 failures)
   - Exploded Reel Studio: `2400x1800` 4:3 diagram (`0` 3D overlaps) + `1080x1920` 9:16 hook poster + `6.5s 1080x1920 30fps H.264` MP4 reel (`probe_mp4` valid) + 4-up keyframe strip
   - `audit_rules_v2`: `READY` (`14/14 PASS, 0 FAIL`)
   - Visual Proof Sheet: `1540 x 1002 px` (visually verified via `read_file`)
2. **`MW_500_Foldable_Gothic_Ruin` (`terrain`, GrimDad Tabletop line):** **6/6 STAGES PASS (`AUTOPILOT V10 READY`)**
   - 3-Axis Cal-IoU: `0.9902` (`0.17%` dim err)
   - Ferrari Terrain Verifier: `99.3/100 PASS` (`terrain_audit` `97.76`, `mechanism_kinematics` `100.0` [0.28 mm Goldilocks gap, 100° ROM, SF 17.8], full-res un-decimated `printcraft_slicer` `100.0` [0 floating warnings, `139.54g`])
   - Dual-Bed PrintCraft Kits: intact PIP `P2S` (`1` plate, `0.20mm Standard @BBL P2S`, `0` supports, `plate_audit` 0 failures + 3D Plate Audit) + `A1M` (`1` plate, `0.20mm Standard @BBL A1M`, `0` supports, `plate_audit` 0 failures)
   - Exploded Reel Studio: `2400x1800` 4:3 + `1080x1920` 9:16
   - `audit_rules_v2`: `READY` (`15/15 PASS, 0 FAIL`, including `grimdad_ip_safety`)
   - Visual Proof Sheet: `1540 x 1002 px` (visually verified via `read_file`)

---

## 4. Exact Wave-B Integration Map (for `fb_s2_20_integrate`)

1. **Promote Core Modules into `cosplaydad/labs/autolab/`:**
   - Copy `labs/active/fb_s2_d4_autolab_3axis_cv_diff/multiview_3axis_cv_diff.py` -> `cosplaydad/labs/autolab/multiview_3axis_cv_diff.py`
   - Copy `labs/active/fb_s2_d4_autolab_3axis_cv_diff/autolab_v10_autopilot.py` -> `cosplaydad/labs/autolab/v10_autopilot.py`
     *(Relative import `from .multiview_3axis_cv_diff import ...` is already wired at top of file!)*
2. **Wire Lazy Exports in `cosplaydad/labs/autolab/__init__.py`:**
   - Add `"multiview_3axis_cv_diff"` and `"v10_autopilot"` to `_SUBMODULES`.
   - Export public symbols in `_SYMBOL_TO_MODULE`:
     - From `multiview_3axis_cv_diff`: `ThreeAxisRenderConfig`, `ThreeAxisThresholds`, `ThreeAxisDiffResult`, `render_3axis_ortho`, `render_3axis_ortho_batch`, `verify_blender_ortho_calibration`, `compare_3axis_bundles`, `compare_stls_3axis`, `compare_stl_to_multiview_concepts`, `generate_adversarial_3d_traps`, `three_axis_round_qa_gate`, `diff_3axis_cli`.
     - From `v10_autopilot`: `AutopilotConfig`, `AutopilotResult`, `run_autolab_v10_autopilot`, `AutoLabV10Mixin`, `autolab_v10_cli`.
3. **Wire Mixin into `cosplaydad/labs/autolab/session.py` (Zero Regression):**
   - Inherit `AutoLabV10Mixin` (or delegate `.evaluate_round_3axis` and `.run_v10_autopilot` lazily just like `.evaluate_round_ferrari` and `.build_and_verify_kit`).
   - Optionally call `three_axis_round_qa_gate` inside `_round_qa_gate` when `"three_axis"` is present in `round_metrics` (100% no-op when absent!).
4. **Wire CLI Subcommands in `cosplaydad/labs/autolab/cli.py`:**
   - `cd3d autolab diff-3axis ...` -> delegates to `diff_3axis_cli(rest)`
   - `cd3d autolab autopilot ...` -> delegates to `autolab_v10_cli(rest)`
5. **Recommended Upstream Patch in `cosplaydad/labs/autolab/ferrari_verifiers.py` (Discovered in R1):**
   - In `_slice_manifold_real`:
     1. Skip `m_work.simplify(0.15)` when `preserve_islands=True` (PIP multi-body hinges like `MW_500` have 0.28 mm clearances destroyed by 0.15 mm simplification).
     2. Include `slice_proxy_max_tris` in `ckey` so full-res slices never collide with decimated-proxy cache entries.
6. **Promote Unit Tests:**
   - Copy `labs/active/fb_s2_d4_autolab_3axis_cv_diff/test_3axis_cv_and_autopilot.py` -> `tests/test_autolab_3axis_v10.py` (update imports to `cosplaydad.labs.autolab.*`; unit tests run in `< 8s` with zero Blender/Drive dependency when staging artifacts are absent!).
