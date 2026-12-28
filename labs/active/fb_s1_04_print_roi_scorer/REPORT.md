# ForgeBlitz Sprint Report: `fb_s1_04_print_roi_scorer`

- **Sprint ID:** `fb_s1_04_print_roi_scorer`
- **Status / Circuit-Breaker Verdict:** `STOP_CONVERGED` (`93.332 / 100.0`, exceeding target `92.0` on Round `R2`)
- **Floor Gates:** `PASS` (`pytest` 9/9 green in `2.68s`, Google Drive 100% untouched/read-only, `0` VelvetCaliper leaks, all `235` catalog models scored with `0` crashes, Lane A 100% exact match)
- **Champion Artifacts:**
  - `labs/active/fb_s1_04_print_roi_scorer/print_roi_scorer.py`
  - `labs/active/fb_s1_04_print_roi_scorer/benchmark_roi_scorer.py`
  - `labs/active/fb_s1_04_print_roi_scorer/test_print_roi_scorer.py`
- **Staging Outputs (Wave A):**
  - `_local_blitz_staging/fb_s1_04_print_roi_scorer/studio_print_roi_queue.json`
  - `_local_blitz_staging/fb_s1_04_print_roi_scorer/STUDIO_PRINT_ROI_REPORT.md`
  - `_local_blitz_staging/fb_s1_04_print_roi_scorer/metadata_cache.json`
  - `_local_blitz_staging/fb_s1_04_print_roi_scorer/DONE.json`

---

## 1. Architecture Overview

`print_roi_scorer.py` is a **100% read-only Studio Print-Queue ROI & Demand Intelligence Engine** built to analyze all `235` models in `@CosplayDad3D` and eliminate decision paralysis & idle Bambu Lab printers (`P2S` + `A1 Mini`).

### Key Subsystems
1. **Multi-Source Read-Only Ingestion (`load_catalog`, `load_publish_log`, `load_social_tracking_excel`, `load_pipeline_state`, `load_live_links`):**
   - Ingests `catalog_master.json` (`235` models), `pipeline_state.json` (detects `DIRECT_WEB_ONLY` / `SHELVED` / `WITHDRAWN`), `live_makerworld_links.json`, and `MakerWorld_Publish_Log.md` (handles unescaped `|` in GrimDad titles and reconciles newly `LIVE` models in real time — e.g., caught `MW_501` promoting from `VERIFYING` -> `LIVE` mid-run!).
   - Ingests `CosplayDad3D_Social_Tracking_Log.xlsx` (`Latest_Models` 52 rows, `MakerWorld_Models` 182 historical snapshots, `MakerWorld_History`) with **52/52 (100.0%)** catalog join accuracy via MakerWorld numeric URL ID + normalized title/subfolder token fallback.
2. **Empirical Traction Model (`EmpiricalTractionModel`):**
   - Dynamically learns real conversion statistics across 9 coherent studio archetypes (`chainmail_fabric`, `home_decor_wall_mount`, `tabletop_grimdad`, `bookshelf_sitter`, `ornament_seasonal`, `utility_mechanism`, `wearable_armor_mask`, `anime_game_prop_lamp`, `fidget_kinetic`) using Empirical Bayes shrinkage (`CategoryBenchmark`) — zero hardcoded fake category conversion constants.
   - Fits a closed-form L2-regularized Ridge regression over 13 strictly pre-print observable studio features (integrating `cosplaydad.seo.mw_seo_engine.score_title` and `find_codenames` + category/archetype/convenience indicators), achieving honest out-of-sample **LOOCV Spearman `rho = 0.6292`** across all 52 real live MakerWorld models (`MAE = 12.23` pts on a `0–100` traction scale).
3. **Fast Read-Only Print-Cost & Asset Metadata Extractor (`extract_model_metadata`, `extract_all_metadata_cached`):**
   - Uses shallow `os.scandir` + `ThreadPoolExecutor(max_workers=16)` + local JSON cache (`metadata_cache.json`) keyed by directory mtimes/counts (`2.30s` warm / `28.01s` cold across all 235 models on Google DriveFS).
   - **Tier 1 (Exact Slicer Truth):** Parses `Metadata/slice_info.config` `<plate>` XML (`prediction` seconds, `weight` grams, `<filament>` type/color hex, `support_used`) with `5/5 (100%)` exact accuracy on real pre-sliced Drive `.3mf` files.
   - **Tier 2 (First-Principles Exponential-Shell FDM Physics):** Parses per-plate objects, per-object overrides, and per-plate AMS extruder swaps from `Metadata/model_settings.config` + `Metadata/project_settings.config`, matches plated objects to standalone binary STLs via normalized-stem & token matching, measures exact volume/surface-area/triangles in vectorized NumPy, and computes:
     - `V_shell = V * (1 - exp(-A * t_wall / V))`
     - `V_plastic = V_shell + (V - V_shell) * infill_frac`
     - SA/V-aware tree support ratio + micro-segment surface roughness slowdown (`tris / area`) + per-plate multi-object travel/retraction hops + true per-plate AMS swaps (never penalizing multi-plate single-color kits!).
     - Achieves **`6.8%` median / `7.7%` mean filament gram APE** and **`19.0%` median / `19.1%` mean print-time APE** across 12 diverse real Bambu Studio ground-truth models (`MW_311A`, `MW_311B`, `MW_39AL`, `MW_212`, `MW_225`, `MW_250`, `MW_265`, `MW_501`, `MW_502`, `MW_503`, `MW_60`, `MW_97`).
4. **3-Lane Actionable Triage & Guardrails (`score_and_triage_catalog`):**
   - **Strict VelvetCaliper Firewall:** Excludes `MW_100`–`MW_117`, `VC_*`, `VelvetCaliper`, and `Cults3D` by default (`0` leaks verified on real + synthetic boundary tests; `MW_118_Suncatchers` properly allowed).
   - **Exclusions:** Cleanly excludes `published` (65), `withdrawn` (1), `shelved` (1), `direct_web_only` (2), `restricted` (0), and separates any `verifying` items into `in_flight_verifying` so they are never double-submitted.
   - **Lane A — Zero-Print Fast Wins (`23` models):** Captures `100%` of actionable already-printed unshipped models, ordered by fewest minutes to LIVE (`ready_to_upload` -> `five_yard_line` -> `needs_emberstage`), led by `MW_503`, `MW_227`, `MW_98`, `MW_02`, `MW_09`, `MW_32`, `MW_01`, and the 5 printed Stealth Cat Butt Filigree decor pieces (`MW_266/268/270/272/275`).
   - **Lane B — High-ROI Next Prints (`66` models <= 12h) + Overnight Hero Prints (`50` models > 12h):** Ranked by `ROI_per_hour = (demand_score * readiness_mult * dual_printer_bonus * ip_safety_factor) / (est_print_hours ** 0.55)` with full plain-English Decision Cards, exact `.3mf`/`.stl` paths, printer fit (`P2S`, `A1 Mini`), filament palette, and post-print publish actions (`MakerWorld Exclusive = OFF`).
   - **Lane C — Hold / CAD WIP / Archive (`27` models):** Isolates `cad_wip`, missing STL/3MF, R&D `AutoLab`/`Forge_Lab` archive folders, and superseded variants (`MW_304` when `MW_304B` is live).

---

## 2. Score Trajectory (`R0` -> `R2`)

| Round | Score `S` | Delta | Floor | `C1` Meta (25) | `C2` Traction (25) | `C3` Triage (20) | `C4` Time/g (15) | `C5` Speed/Exp (15) | Decision / Verdict | Key Engineering Change |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **R0** | `80.176` | `+80.176` | PASS | `24.80` | `12.01` (`rho=0.032`) | `20.00` | `8.37` (`med_h=47.6%`, `med_g=38.0%`) | `15.00` (`6.5s`/`0.4s`) | `KEEP` -> `CONTINUE` | Baseline Empirical Bayes category priors + fast shallow 3MF/strided STL scanner + 3-lane triage & firewall |
| **R1** | `91.878` | `+11.702` | PASS | `25.00` | `20.95` (`rho=0.618`) | `20.00` | `11.28` (`med_h=20.4%`, `med_g=17.9%`) | `14.65` (`24.7s`/`0.9s`) | `KEEP` -> `CONTINUE` | Dynamic L2 Ridge on pre-print + SEO features, 52/52 Excel join, face-count-weighted 3MF overrides, filament coverage 100% |
| **R2** | **`93.332`** | `+1.454` | PASS | **`25.00`** | **`20.52`** (`rho=0.629`) | **`20.00`** | **`13.56`** (`med_h=19.0%`, `med_g=6.8%`) | **`14.24`** (`28.0s`/`2.3s`) | `KEEP` -> **`STOP_CONVERGED`** | Exact vectorized binary STL geometry (fixed strided signed-volume variance), exponential shell physics `V*(1-exp(-A*tw/V))`, true per-plate AMS swaps & per-plate travel hops, zero-LOO-inversion Ridge |

### Why Stopped
`circuit_breaker.py` returned **`STOP_CONVERGED`**:
- `best_score = 93.332 >= target_score (92.0)` with `floor_pass = True` and marginal gain `< 2.0` pts (`+1.454`), cleanly locking Round `R2` as the champion without wasting further quota.

---

## 3. Exact Integration Map for Wave B (`fb_s1_07_integrate`)

1. **Module Promotion:**
   - Copy champion `labs/active/fb_s1_04_print_roi_scorer/print_roi_scorer.py` -> `cosplaydad/ops/print_roi_scorer.py` (or `cosplaydad/publishing/print_roi_scorer.py`).
   - Copy `test_print_roi_scorer.py` -> `tests/test_print_roi_scorer.py` (updating import to `from cosplaydad.ops import print_roi_scorer as prs`).
2. **CLI Wiring (`cosplaydad/cli.py`):**
   - Add `cd3d print-queue [--out-dir ...] [--force-refresh] [--include-velvet-caliper] [--json]` subcommand delegating directly to `print_roi_scorer.score_and_triage_catalog(...)` and `export_outputs(...)`.
   - Default local cache/output directory to `<workspace>/.cache/print_roi_scorer` (or explicit `--out-dir`), keeping Google Drive strictly read-only unless Kevin explicitly requests exporting `STUDIO_PRINT_ROI_REPORT.md` to `!cosplaydad3d/04_MakerWorld_Models/_Collections_And_QA/`.
3. **Command Center & Daily Ops Wiring (`cosplaydad/ops/command_center.py`):**
   - Surface `lane_a_fast_wins` (Zero-Print Fast Wins), top-10 `lane_b_high_roi_prints`, and top-5 `lane_b_overnight_hero_prints` directly on the Command Center dashboard card so Kevin sees his exact next P2S and A1 Mini loads on startup.
4. **High-Value Wave-B Polish Catch (Real-Output Inspection Note):**
   - During post-R2 inspection of `STUDIO_PRINT_ROI_REPORT.md`, we caught ~10 older raw Tripo `*_v1.stl` models without `.3mf` profiles (`MW_53AL`, `MW_20`–`MW_27`, `MW_06`) whose raw STL files are authored in **meters** (`max(bbox_mm) < 5.0`, e.g., `0.22` m instead of `220` mm). Because `volume_cm3` reads near-zero, they floor at `0.25h / 3g` and artificially jump to the top of Lane B.
   - **Exact 6-line Wave-B fix in `fast_measure_stl` / `score_and_triage_catalog`:** Detect `units_in_meters = (0.01 < max(ext) < 5.0)` (same convention as `cosplaydad.publishing.reality_audit.measure_stl`): either scale coordinates by `1000.0` with a `needs_scale_to_mm_in_slicer` warning flag OR route unscaled meter-unit raw Tripo `*_v1.stl` files without a `.3mf` profile into Lane C (`needs_cad_scale_and_3mf`) so real millimeter-ready kits like `MW_77 Climbing Book Dragon`, `MW_213 Astrolabe`, `MW_79 Sliding Book Dragon`, `MW_244 FeatherLeaf`, `MW_217 RatchetLock`, `MW_506 ObjectiveForge`, and `MW_301 Dragon Mountain Armor` cleanly occupy Lane B `#1–#15`.
   - Also optionally tighten `cold_seconds` from `28s` -> `<12s` by persisting per-STL geometry measurements keyed by `(rel_path, size, mtime)` inside `metadata_cache.json`.
