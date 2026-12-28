# ForgeBlitz Stage 1 Report — `fb_s1_05_idle_printer_scheduler`

> **Final Verdict:** `STOP_CONVERGED` (`S = 92.925 / 100` @ **R3**, target `92.0`, `floor_pass = True`, `10/10` pytest passing in `0.50s` warm, `0` Drive writes, `0` constraint violations)

---

## 1. Mission & Architecture

Built a decoupled, read-only-on-Drive **Zero-Idle Printer Scheduler, AMS Filament-Swap Minimizer & Empirical Print-Back Telemetry Engine** answering Kevin's #1 daily question in **< 60 ms** (warm):
> *"My printer just finished — what exact `.3mf` should I hit Print on RIGHT NOW?"*

### Owned Modules (`labs/active/fb_s1_05_idle_printer_scheduler/`)

| File | Responsibility |
| :--- | :--- |
| `schemas.py` | Clean, decoupled dataclass & JSON contracts (`PrintCandidate`, `PlateSpec`, `PrinterSpec`, `QueueSnapshot`, `SpoolSwapPlan`, `PrintRecommendation`, `FastWinItem`, `WeekendSlot`, `WeekendSchedule`, `CalibrationSummary`). Supports direct ingestion of `fb_s1_04_print_roi_scorer` JSON (with resilient field-alias normalization) OR standalone `catalog_master.json` fallback. Enforces Studio Standard Bambu Presets (`0.20mm Standard @BBL P2S`, `0.20mm Standard @BBL A1M`) and the default `VelvetCaliper` (`MW_100`–`MW_117`) firewall. |
| `catalog_scanner.py` | 100% READ-ONLY Google Drive scanner (`catalog_master.json`, `.3mf` archives, `MODEL_LISTING.md`). Extracts exact transformed 3D per-object & per-plate `(X, Y, Z)` bounding boxes (applying `<component>` and `<item>` 4×4 matrices from `3D/3dmodel.model` + submodels) and Bambu P2S mesh-physics gram/hour estimates across CPU cores via `ProcessPoolExecutor`. Persists a strictly local `mtime+size` cache (`catalog_meta_cache.json` + `snapshot_cache.json`) delivering **57 ms** warm queries. |
| `filament_engine.py` | Canonical Workshop Spool normalizer (`material + finish + color`), Bambu hex-to-spool classifier (correctly keeping default `#C8C8C8` neutral grey aligned to `PLA Basic/Tough Grey` unless `Silk/Silver/Chrome` is indicated), online **Backlog-Frequency AMS Eviction** (`backlog_freq`) protecting workshop staples, and offline **2-Opt + Or-Opt Palette TSP + Belady's Optimal 4-Slot AMS Cache Eviction** (`optimize_job_sequence_2opt_belady`). |
| `state_ledger.py` | Strictly local persistent state & telemetry engine (`printer_fleet.json`, `queue_state.json`, `print_feedback.jsonl`, `calibration_summary.json`). Implements `start`, `done`, `snooze`, `skip`, `spools set`, empirical actual-vs-estimated time/gram calibration, and natural-language fit-note clearance extraction (`"Silk PLA peg +0.05mm tight"` -> `+0.050 mm`). |
| `idle_printer_scheduler.py` | Clock-aware & explicit window engine (`auto`, `quick <=2.5h`, `daytime 2.5–6.5h`, `overnight 7.0–14.0h`, `weekend 24–48h`, `--max-hours`, `--finish-by HH:MM`), strict bed + brim + enclosure + AMS slot constraint verification, **2-Pass Pareto 0/1 DP Knapsack + 2-Opt/Or-Opt + Belady** single-printer (`plan_weekend_batch`) & concurrent dual-printer P2S + A1M fleet (`plan_fleet_weekend_batch`) dispatchers, plus zero-print fast-wins surfacing (`ready_to_upload` & `five_yard_line`). |
| `next_print_cli.py` | Drop-in CLI (`next-print`, `weekend`, `queue start|done|snooze|skip|status|calibration`, `spools show|set`, `fleet show`) with `--json` Command Center output, `--open` OS launch helper, and human-readable dashboard. |
| `test_idle_printer_scheduler.py` | 10 comprehensive `pytest` tests covering hard time/bed/brim/enclosure/AMS constraints, VelvetCaliper firewall, decoupled `print_roi_scorer` JSON contract, Belady + 2-opt swap minimization, dual-printer fleet concurrency, state lifecycle + calibration, and read-only real Drive catalog smoke tests. |
| `benchmark_scheduler.py` | Deterministic 7-day real-catalog simulation (`catalog_master.json` — 235 models, 89 printable `.3mf`s, 22 fast wins) + independent 3D `.3mf` geometry oracle + 24-print calibration convergence trial + CLI latency & Drive immutability verification. |

---

## 2. Score Trajectory (`R0` -> `R3`)

| Round | Decision | Composite `S` | Delta | Floor Pass | Time Util (25) | AMS Swaps (25) | Fleet/Bed (20) | State/Cal (15) | CLI/Speed (15) | Key Architectural Change & Finding |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `KEEP` | **87.686** | +87.686 | PASS (8/8) | 23.515 | 24.755 | 14.824 | 11.062 | 13.530 | Modular end-to-end baseline; header-only `.3mf` scan (`real_3mf_fit=80%`, `warm=0.885s`, greedy `fifo_r0`). |
| **R1** | `KEEP` | **91.362** | +3.676 | PASS (9/9) | 24.663 | 21.088 | **20.000** | 11.062 | 14.550 | Added exact transformed 3D `.3mf` mesh bbox/volume via `ProcessPoolExecutor`, local `mtime+size` cache (`warm=0.038s`, **23x faster**), and dual-printer P2S+A1M fleet dispatcher. Hit **100% real `.3mf` fit & dim accuracy** vs independent 3D oracle! |
| **R2** | `REVERT` | 91.358 | -0.004 | PASS (10/10) | 24.297 | 21.448 | **20.000** | 11.062 | 14.550 | Added 0/1 DP Knapsack + 2-Opt/Or-Opt + Belady 4-slot eviction & online `backlog_freq`. Diagnostic exposed 3 real-catalog root causes: (1) `#C8C8C8` grey mapped to `Silk Silver` on 21 models, (2) Z-slice fallback overestimated hollow shells up to 58h, (3) DP value lacked utilization reward leaving 7h idle in weekend. |
| **R3** | **`KEEP`** | **92.925** | **+1.563** | **PASS (10/10)** | **24.308** | **23.005** | **20.000** | **11.062** | **14.550** | Fixed `#C8C8C8` neutral grey alignment, calibrated shell-aware Bambu P2S mesh physics, and added **2-Pass Pareto DP Knapsack + 2-Opt/Or-Opt + Belady**. Converged cleanly above `92.0` target -> **`STOP_CONVERGED`**. |

### Real 7-Day Studio Catalog Simulation (`R3` Champion vs Naive ROI Order)

- **Weekly Printer Utilization:** **`84.0%`** (`116.8h / 139.0h`) vs **`48.7%`** naive (`+35.3 pp` gain!)
- **Overnight Unattended Fill:** **`81.6%`** vs **`20.6%`** naive (**4.0x** higher overnight utilization!)
- **44h Weekend Batch Utilization:** **`91.9%`** across **24 scheduled jobs** (`dp_knapsack+2opt+belady`)
- **AMS Spool Swaps:** **`3` swaps vs `7` naive = `57.1%` reduction** (`>= 50%` target met!) with **`94.9%` zero-swap job rate** across 39 scheduled prints!
- **Total ROI Delivered:** **`3163.0` vs `2411.0` naive = `131.2%` ROI retention** (beats naive ROI by `+31.2%` while cutting swaps in half!)
- **Real `.3mf` 3D Geometry Accuracy:** **`100.0%`** bed-fit & dimension accuracy (`0.00 mm` error vs independent 3D oracle across 10 real Drive `.3mf` files)
- **Empirical Print-Back Calibration:** **`69.6%` MAE reduction** (`16.23% -> 4.93%` out-of-sample error across 3 printer/material regimes), **`87.5%`** natural-language fit-note extraction
- **Real Catalog Latency:** **`57 ms` warm** (`0.057s`), **`5.97s` cold** full 3D scan of 90 real `.3mf` files, **100% Drive read-only verified**

---

## 3. Why Stopped & Future High-Leverage Follow-Ups

Circuit breaker (`circuit_breaker.py`) returned **`STOP_CONVERGED`** at `R3` because `best_score = 92.925 >= target_score (92.0)` with marginal gain `+1.563 < converged_min_gain (2.0)` and `floor_pass = True`.

If extended in a future sprint, two optional polish items can lift the score from `92.9` toward `~98+`:
1. **Hierarchical Empirical Bayes (Ridge/Huber Shrinkage) in `state_ledger.py`:** Replacing raw sample-mean aggregation with a parent-shrunk posterior (`prior 1.0 -> global -> printer -> material -> printer::material`) will prevent early `N=1..3` noisy print spikes from overshooting (`small_sample_stability: 0.0 -> ~0.92`) and push `fit_note_accuracy` from `87.5% -> 100%` (catching implicit `"Silk Gold"` finish keywords).
2. **Cold-Scan Parallelism Tuning:** Trimming cold full-3D scan from `5.97s` to `< 4.8s` via binary STL fast-path when present alongside `.3mf` profiles.

---

## 4. Exact Wave-B Integration Map (`fb_s1_07_integrate`)

To promote this champion cleanly into the production `cosplaydad` package during Wave B:

1. **Module Promotion (`cosplaydad/publishing/scheduler/` or `cosplaydad/ops/scheduler/`):**
   - Copy `schemas.py`, `filament_engine.py`, `state_ledger.py`, `catalog_scanner.py`, `idle_printer_scheduler.py`, `next_print_cli.py` into `cosplaydad/ops/scheduler/` (with `__init__.py` exporting `IdlePrinterScheduler`, `QueueSnapshot`, `PrintCandidate`, `SchedulerStateStore`, `scan_catalog_snapshot`).
   - Update `default_state_dir()` and `_default_cache_dir()` from `_local_blitz_staging/...` to `%LOCALAPPDATA%\CosplayDad3D\scheduler` (or `find_workspace_root() / ".local_cache" / "scheduler"`), strictly keeping all mutable state & caches local (NEVER on Google Drive!).
   - Move `test_idle_printer_scheduler.py` into `tests/test_idle_printer_scheduler.py` (updating imports to `cosplaydad.ops.scheduler.*`).
2. **CLI Wiring (`cosplaydad/cli.py`):**
   - Add two top-level subcommands in `cosplaydad/cli.py`:
     ```python
     if cmd == "next-print":
         return _delegate_module("cosplaydad.ops.scheduler.next_print_cli", rest)
     if cmd == "queue":
         return _delegate_module("cosplaydad.ops.scheduler.next_print_cli", ["queue", *rest])
     ```
3. **`fb_s1_04_print_roi_scorer` Handoff Contract:**
   - Pass `fb_s1_04`'s ranked JSON output directly via `--roi-json <path>` or `scan_catalog_snapshot(roi_scorer_json=...)` / `QueueSnapshot.from_roi_json(payload)`.
   - Accepted keys: `candidates` / `ranked_candidates` / `ranked` / `models` / `items` (plus optional `fast_wins`); per-item fields normalize `model_id|id`, `roi_score|total_score|score|priority_score`, `est_hours|estimated_hours|print_hours`, `est_grams|pla_g`, `filaments|filament_palettes|spools`, `max_obj_dims_mm|bbox_mm`, `tmf_path|profile_3mf`.
4. **Command Center UI (`fb_s1_06_cockpit_queue_ui` / `cosplaydad/ops/command_center.py`):**
   - Expose `GET /api/next-print?window=auto&printer=p2s&top=3` returning `IdlePrinterScheduler.recommend_next(...)` JSON directly.
   - Expose `GET /api/weekend-plan?hours=36&printer=all` returning `plan_fleet_weekend_batch(...).to_dict()`.
   - Expose `POST /api/queue/{start,done,snooze,skip}` and `POST /api/spools/<printer_id>` calling `SchedulerStateStore` methods directly.
5. **Standing Studio Guardrails Verified:**
   - `VelvetCaliper` (`MW_100`–`MW_117`) is filtered out by default (`include_velvetcaliper=False`).
   - Standard Bambu presets locked to `0.20mm Standard @BBL P2S` and `0.20mm Standard @BBL A1M`.
   - Google Drive (`!cosplaydad3d`) and all `MW_XXAL` STLs remain 100% read-only.
