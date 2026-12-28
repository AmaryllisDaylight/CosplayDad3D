# ForgeBlitz Stage-2 Pack C Report: `fb_s2_c2_emberstage_5angle_gate`

**Verdict:** `STOP_CONVERGED` (Target `92.0`, Peak Champion `100.0 / 100.0`, `floor_pass = True`)  
**Tests Verified:** `19 passed, 0 failed` (`pytest labs/active/fb_s2_c2_emberstage_5angle_gate -v`)  
**Google Drive:** 100% strictly read-only (`0` writes)

---

## 1. Architecture Overview

Closes the physical-to-digital photo loop between the **EmberStage Pi 5 Booth (`:8080`, FastAPI)**, **Desktop Command Center (`:5055`, Flask)**, **`emberstage_ingest.py`**, and **`cd3d audit --v2`** (`audit_rules_v2.py`):

| File (`labs/active/fb_s2_c2_emberstage_5angle_gate/`) | Role | Key Guarantees |
| :--- | :--- | :--- |
| `emberstage_capture_gate.py` | Pure **Pillow + NumPy** 5-angle optical QA, stationary-turntable detector, `audit_v2` viewpoint alignment engine, and `emberstage_ingest` manifest bridge | Zero `cv2` dependency (Pi 5 ARM64 native); `51.0 ms` avg / `81.2 ms` p95 local (`53.6 ms` avg / `89.7 ms` p95 on live Drive 24MP + 2400×1800 shots); `1.0000` bit-for-bit `dHash`/`pHash` parity with `audit_rules_v2.py` |
| `emberstage_console_ui.html` | Self-contained dark touch UI (`800×480` Pi 5 kiosk + mobile + desktop) | 5-slot checklist (`1: Hero 3/4`, `2: Opposite/Rear`, `3: Scale/Overhead`, `4: Detail Macro`, `5: Build-Plate/Demo`), Green/Amber/Red badges, live Sharpness/Exposure/Viewpoints/Hero-Fill (`75–85%`) meters, `READY TO UNLOAD BOOTH` vs `HOLD — DO NOT UNLOAD BOOTH` banner, Pairwise Turntable Motion Matrix, Snap/Upload mobile button, 1-click `shoot_gate_report.json` export; `node --check` 0 errors; WAI-ARIA `aria-live`, `>=44px` tap targets; zero `VelvetCaliper` / `CD3D` leaks |
| `emberstage_console_panel.py` | Dual-runtime server integration (`Flask Blueprint` + `FastAPI APIRouter` + thread-safe `EmberStageGateSession`) | Drop-in `register_emberstage_gate(app)` for Command Center (`:5055`) AND `create_emberstage_gate_router()` for Pi 5 `studio_server/main.py` (`:8080`); supports folder scan, incremental slot assignment, mobile base64 Snap/Upload, micro-JPEG slot thumbnails, and path-traversal-hardened `shoot_gate_report.json` export |
| `test_emberstage_capture_gate.py` | Comprehensive unit, real-Drive, adversarial, API, UI/JS, and CLI test suite | `19/19` passing tests covering pure Pillow/NumPy guard, `audit_v2` hash parity, real `MW_501`/`MW_503`/`MW_304B`/`MW_64`/`MW_85_blurry` drives, blur/washout/underexposure/6-frame-stuck/partial-stall/EXIF-3-6-8/RGBA-PNG traps, Flask + FastAPI + base64 upload + traversal 403, `node --check`, and CLI export |
| `benchmark_c2.py` | Objective 0–100 benchmark harness | Runs `21` real + adversarial trap/positive cases, `10` direct `audit_rules_v2` parity galleries, 16-photo Drive + local latency benchmark, and 7 UI/API/JS checks |

### Key Algorithmic Innovations
1. **Backdrop-Agnostic Foreground Segmentation & Scanline Interior Fill (Pure NumPy):**
   - Automatically distinguishes `dark_studio` (black velvet), `mid_surface` (grey felt / Bambu PEI build plate), and `bright_studio` sweeps.
   - Ignores lower-margin dark-tabletop horizon haze on EmberStage booths (zero false `EDGE_CLIPPED` on `MW_501` / `MW_503` studio heroes!) while scanline-filling the interior silhouette to catch dark-body crushed shadows (`MW_227_dark`) and the Dec-19 dark-metallic specular trap (`fg_p50 < 52` with `fg_p99 >= 215`).
2. **Lighting-Invariant Stationary-Turntable Detector (`TURNTABLE_STUCK_DUPLICATE`):**
   - Evaluates shift-tolerant (`±2 px`) foreground union-ROI Normalized Cross-Correlation (`fg_ncc`), 128-D 4×4×8 spatial HOG cosine similarity (`fg_hog_cos`), foreground edge alignment (`fg_edge_ncc`), and block SSIM alongside bit-exact `dHash` + orthonormal 2D DCT-II `pHash` (`_DCT_32 @ g @ _DCT_32.T`).
   - Cleanly separates same-angle lighting brackets (`0deg` across `tile01`/`tile02`/`tile05`/`tile14`: `fg_ncc = 0.992–0.999`, `hog = 0.991–0.999`) from genuine turntable rotation (`35°–325°`: `fg_ncc = 0.45–0.76`), immediately alerting `TURNTABLE_STUCK_DUPLICATE` on full stalls (`MW_64`, 6-frame stuck `NEW0024`) AND partial stalls (`0° -> 35°` then frozen on `125°/215°/325°`), while handling single symmetric wrap-around frames (`MW_71` `270° ~ 0°` when `0°/80°/175°` already verified 3 distinct angles).
3. **Sub-150 ms Pi 5 Speed Budget (`libjpeg-turbo` DCT Draft + `O(N)` Histogram Quantiles):**
   - `Image.draft("RGB", (450, 450))` triggers 1/4 DCT scaling (`600×450`, zero resize!) on `2400×1800` EmberStage masters and 1/8 DCT scaling (`536×714`) on `4284×5712` 24MP iPhone PEI photos.
   - `np.bincount` + `cumsum` `O(N)` quantiles and 1D marginal-projection bounding boxes replace 10 slow 2D `np.percentile` calls, cutting latency from `162 ms avg / 363 ms p95` down to **`51.0 ms avg / 81.2 ms p95` local** (`53.6 ms avg / 89.7 ms p95` live Drive).
4. **Guaranteed `cd3d audit --v2` Alignment:**
   - Achieved **`10/10` PASS/FAIL agreement**, **`10/10` exact cluster-count agreement**, and **`1.0000` bit-for-bit hash parity** against `audit_rules_v2.py` (`gallery_real_photo_viewpoints`).
   - Emits an advisory `LOW_FULLFRAME_MAD_RISK` warning when foreground rotation is clear (`>= 3` angles) yet wide uncropped dark-velvet margins drop raw full-frame MAD `< 9.0` (e.g. `NEW0024` ribbed tissue box), reminding `emberstage_ingest` to apply smart-zoom prior to MakerWorld staging.

---

## 2. Objective Score Trajectory (`R0` -> `R3`)

Formula: `S = 30 * traps + 25 * audit_v2_alignment + 20 * latency + 25 * ui_api_js`

| Round | Score `S` | `floor_pass` | Traps (30) | Audit v2 (25) | Latency (20) | UI/API/JS (25) | Drive Avg / p95 ms | Pytest | Decision & Key Change |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `93.405` | `False` | `26.84` (17/19) | `25.00` (10/10) | `16.56` | `25.00` (7/7) | `103.3 / 150.3 ms` | `14/15` | Baseline MVP; uncovered test `mkdir`, `MW_71` symmetric 270° wrap, horizon `EDGE_CLIPPED`, `MW_227` dim check, and 24MP p95 latency (`150.3 ms`). |
| **R1** | `89.253` | `False` | `30.00` (19/19) | `25.00` (10/10) | `9.25` | `25.00` (7/7) | `162.0 / 362.7 ms` | `16/16` | Hit 19/19 traps & 0 false `EDGE_CLIPPED` + ingest bridge + UI motion matrix; profiled `draft(512)` 1/2-scale decode + `np.percentile` overhead. |
| **R2** | **`100.000`** | **`True`** | **`30.00`** (19/19) | **`25.00`** (10/10) | **`20.00`** | **`25.00`** (7/7) | **`51.8 / 85.2 ms`** (`49.2 / 74.2 ms` local) | **`16/16`** | **KEEP (Peak Champion):** `draft(450)` + `O(N)` `bincount` quantiles + 1D marginal bbox -> **3× speedup**, 100.0/100 across all 4 axes! |
| **R3** | **`100.000`** | **`True`** | **`30.00`** (21/21) | **`25.00`** (10/10) | **`20.00`** | **`25.00`** (7/7) | **`53.6 / 89.7 ms`** (`51.0 / 81.2 ms` local) | **`19/19`** | **`STOP_CONVERGED`:** Hardened RGBA PNG alpha compositing, mobile/Pi-5 base64 Snap/Upload endpoint & UI button, partial turntable stall + EXIF-8 + CLI tests. |

### Why Stopped
Circuit breaker (`cosplaydad.ops.forgeblitz_breaker`) returned **`STOP_CONVERGED`**: `best_score = 100.00 >= target (92.0)` with `floor_pass = True` and R3 marginal gain `< 2.0 pts` (`0.0 pts` at ceiling `100.0`) after full adversarial hardening.

---

## 3. Exact Integration Map for Wave-B (`fb_s2_20_integrate`)

1. **Promote Core Engine -> `cosplaydad/media/emberstage_capture_gate.py`**
   - Move `labs/active/fb_s2_c2_emberstage_5angle_gate/emberstage_capture_gate.py` -> `cosplaydad/media/emberstage_capture_gate.py`.
   - Zero extra third-party dependencies (pure `PIL` + `numpy`).
2. **Promote Console Panel + UI -> `cosplaydad/media/` (or `cosplaydad/ops/`)**
   - Move `emberstage_console_panel.py` + `emberstage_console_ui.html` -> `cosplaydad/media/` and update relative import `.emberstage_capture_gate` (works unchanged if co-located in `cosplaydad/media/`).
   - Mount Flask Blueprint in `cosplaydad/ops/command_center.py` (`:5055`) via 1-line call:
     ```python
     from cosplaydad.media.emberstage_console_panel import register_emberstage_gate
     register_emberstage_gate(app)
     ```
   - Mount FastAPI Router in Pi 5 `studio_server/main.py` (`:8080`) via 1-line call:
     ```python
     from cosplaydad.media.emberstage_console_panel import create_emberstage_gate_router
     app.include_router(create_emberstage_gate_router(export_dir=CAPTURES_DIR / "_gate_reports"))
     ```
3. **Wire `emberstage_ingest.py` Pre-Ingest Hook (3 Lines)**
   - In `cosplaydad/media/emberstage_ingest.py` (`ingest_target_from_inbox`), check for an accompanying `shoot_gate_report.json` (or run `evaluate_shoot` on-the-fly) and pass `all_candidates` through `filter_candidates_with_gate_report(all_candidates, gate_manifest)` so blurry / stuck-turntable / un-baked EXIF bursts are blocked or cleanly filtered before copying to `07_Real_Print_Photos/`.
4. **Wire CLI Shortcut (`cd3d`)**
   - Add `cd3d gate <shoot_dir> [--export-json ...]` dispatching directly to `cosplaydad.media.emberstage_capture_gate.main`.
5. **Promote Tests -> `tests/test_emberstage_capture_gate.py`**
   - Update the 2 relative imports (`from .emberstage_capture_gate` / `.emberstage_console_panel` -> `cosplaydad.media.*`) and run full `pytest tests/` regression gate.
