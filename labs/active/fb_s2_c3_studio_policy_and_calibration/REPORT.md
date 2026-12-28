# ForgeBlitz Stage 2 — Pack C3 Sprint Report
**Sprint ID:** `fb_s2_c3_studio_policy_and_calibration`  
**Status / Verdict:** `STOP_CONVERGED` (`S = 99.981 / 100`, `floor_pass = True`)  
**Peak Champion Round:** `R3`  
**Pytest Verification:** `25 passed, 0 failed` (`1.60s`)

---

## 1. Mission & Architecture

Built two strictly isolated, zero-Drive-write platform foundations ready for clean Wave-B promotion (`fb_s2_20_integrate`) into `cosplaydad/`:

### Foundation A — Single Machine-Readable Source of Truth (`studio_policy.yaml` + `studio_policy.py`)
- **`studio_policy.yaml` (`policy_version: 2026.12.28.1`, `schema_version: 1.0`)**: Encodes every locked Kevin ruling across 8 validated sections:
  1. `makerworld`: `exclusive_allowed: false`, `title_max_chars: 50`, `exact_tag_count: 10`, `boost_title_locked: "Boost Me"`, `boost_message_max_chars: 500`, `boost_headline_on_line_1: true`, `franchise_names_in_cosplay_titles_allowed: true`, BOM & rich-text rules, verified MakerWorld categories, brand-waste tags.
  2. `presets`: `allowed_standard: ["0.20mm Standard @BBL P2S", "0.20mm Standard @BBL A1M"]`, fleet standard (+ H2S), `rejected_presets`, `mini_tier_02mm` (`0.2mm` nozzle presets & layer heights), `preserve_linked_filament_arrays: true`, printer build volumes, and Kevin's owned workshop fleet (`p2s_1`, `p2s_2`, `h2s`, with `a1m` marked publish-target only).
  3. `maker_marks`: CosplayDad3D (`COSPLAY / DAD 3D` Armorer's Shield `>= 20.0 mm`, `CD3D` banned) vs GrimDad (`GrimDad` full gothic wordmark `24–40 mm` @ 0.4mm / `18–22 mm` @ 0.2mm, `0.44 mm` 45° V-groove, `GD` banned on physical 3D prints, leave unmarked if too small).
  4. `grimdad`: `[Searchable Words] [Scale] | GrimDad`, `MW_500–599`, bottom-left `8.8%` (`[7%, 9%]`) blue-only lockup (`orange_allowed: false`), `grimdad` required tag, MakerWorld free-only, Terrain SOP, and full 3rd-party game IP red-list (incl. GW, Warhammer, 40k, OPR, One Page Rules, Trench Crusade, MORK BORG, D&D).
  5. `firewall.velvetcaliper`: `MW_100–117`, `!VelvetCaliper`, `accessories.html`, bidirectional leak tokens (`VelvetCaliper`, `Nora`, `cults3d`, etc.), Nora 1600×1600 / zero EXIF / zero em-en dash rules.
  6. `covers`: Web `2400×1800`, App `1800×2400`, hero height `75–85%`, IG `1440×1920`, `>= 4` upright real photos across `>= 3` viewpoints, `120px` thumbnail audit, `3D CAD PREVIEW`.
  7. `ports`: Command Center `5055`, Forge Studio `5056`, Gem Image Studio `5050`.
  8. `operations`: `MW_XXAL` STL hard-lock, no Zenkaikon AI disclosure, mandatory GPU/Bambu locks, direct-web-only models (`MW_305`, `MW_312`).
- **`studio_policy.py`**:
  - Typed immutable dataclasses (`StudioPolicy`), strict schema + standing-invariant validator (`validate_policy_dict` raising `PolicyValidationError` on 14/14 adversarial mutations), lossless YAML & JSON round-tripping (`load_policy`, `dump_policy_yaml`, `dump_policy_json`, cached `get_studio_policy`).
  - Downstream runtime enforcement helpers (`validate_title`, `validate_tags`, `validate_boost`, `validate_preset`, `validate_maker_mark`, `check_firewall_text`, `is_velvetcaliper_code`).
  - **AST + Semantic Read-Only Repo Drift Auditor (`audit_repo_policy_drift`)**: Scans 12 canonical studio modules in **`0.15s`** with zero side effects, achieving **`100%` precision and `100%` recall (`F1 = 1.0`, `0` false positives)** on the 12-injection synthetic benchmark, and surfacing **9 real actionable drifts (+ 1 docstring info)** in the live `c:\P\CosplayDad3D` repo!

### Foundation B — Empirical Printer & Filament Clearance Calibration Engine (`printback_calibration.py`)
- **Statistical Core (`PrintbackCalibrationEngine`)**:
  - Ingests Stage-1 `print_feedback.jsonl` (100% compatible with `SchedulerStateStore.mark_done`) plus extended optional geometric test fields (`nozzle_mm`, `overhang_tested_deg`/`overhang_passed`, `min_wall_tested_mm`/`min_wall_passed`, `joint_type`, `clearance_delta_mm`) and extended natural-language `fit_note` parsing (`"50 deg overhang drooped; 0.90mm wall cracked"`, `"PLA Silk dovetail +0.05mm tight"`).
  - Combines **Recency-Weighted EWMA** (`half_life_days=14.0`, sequence fallback), **Weighted Median + MAD + 4-iteration Huber-Tukey IRLS** (immune to 20%+ extreme corrupt outliers & failed/aborted prints), **Disjoint Leave-One-Bucket-Out Hierarchical Empirical Bayes** (zero single-sample double-counting, strict printer-family hardware isolation so `P2S` never cross-biases `H2S`), and **James-Stein adaptive prior precision** (preserves full small-sample restraint for `n < 4` while eliminating shrinkage bias on sustained real physical bias).
  - Conservative survival-boundary learning for `overhang_safe_deg` (`[35°, 60°]`) and `min_wall_mm` (`[max(0.60, 2 * nozzle_mm), 2.40]`), even ingesting failure boundary data from `success=False` prints while isolating aborted prints from time/gram ratios.
  - Deterministic safety clamping across all outputs (`time_multiplier` `[0.65, 1.65]`, `grams_multiplier` `[0.75, 1.45]`, `clearance_offset_mm` `[-0.12, +0.18]`, per-joint final clearance envelopes).
- **Drop-In Public APIs & Stage-1 Bridge**:
  - `get_calibrated_clearance(base_mm, printer="p2s", material="PLA Silk", joint_type="dovetail")`
  - `get_calibrated_print_time(est_hours, printer="p2s", material="PLA Basic", nozzle_mm=0.4)`
  - `get_calibrated_grams(est_grams, printer="p2s", material="PLA Basic", nozzle_mm=0.4)`
  - `get_empirical_limits(printer="p2s", nozzle_mm=0.4, material="PLA Basic")`
  - `dfam_clearance_profile(printer="p2s", material="PLA Basic", nozzle_mm=0.4)` (all 9 standard studio joints + limits)
  - `PrintbackCalibrationEngine.to_calibration_summary()` -> native `cosplaydad.ops.scheduler.schemas.CalibrationSummary` (`method="hierarchical_eb_ewma_huber_v1"`)
  - `CalibratedStateStoreAdapter` -> zero-breakage drop-in wrapper for Stage-1 `IdlePrinterScheduler`

---

## 2. Score Trajectory (`R0` -> `R3`)

| Round | Decision | Floor Pass | Composite `S` | Policy (30) | Drift Audit (25) | Calibration (25) | Stage-1 & Docs (20) | Pytest | Key Change & Outcome |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `KEEP` | `PASS` | **74.725** | 30.000 | 15.263 | 15.062 | 14.400 | 16/16 | Baseline YAML/validator + 5-file regex drift + basic EB calibration |
| **R1** | `REVERT` | `FAIL` | 98.624 | 30.000 | 25.000 | 23.624 | 20.000 | 21/21 | AST 12-module drift + Huber-EWMA-EB + Stage-1 adapter; **hard floor gate caught real single-sample double-counting (`shrink_ok=False`)** |
| **R2** | `KEEP` | `PASS` | **99.453** | 30.000 | 25.000 | 24.453 | 20.000 | 22/22 | Disjoint Leave-One-Bucket-Out EB parent priors eliminated single-sample double-counting (`+24.728 pts` over R0) |
| **R3** | `KEEP` | `PASS` | **99.981** | **30.000** | **25.000** | **24.981** | **20.000** | **25/25** | James-Stein adaptive prior precision + strict printer-family isolation (no P2S→H2S cross-shrinkage) + Markdown drift report & edge tests (`+0.528 pts < 2.0` -> **`STOP_CONVERGED`**) |

### Key Quantitative Benchmarks (`R3` Champion)
- **6-Week Multi-Bucket Convergence**: Time MAE `0.1200` (uncalibrated) → `0.0339` (W1) → **`0.0155`** (W6); Grams MAE **`0.0037`**; Clearance MAE `0.0325 mm` → **`0.0048 mm`**.
- **20% Extreme Outlier Resistance (+ Aborted Prints)**: Time error **`0.0046`**, Grams error **`0.0089`**, Clearance error **`0.0007 mm`**.
- **Regime-Shift Tracking (EWMA after nozzle/batch change)**: Post-shift time error **`0.0090`** (vs unweighted mean `0.18`), clearance error **`0.0045 mm`**.
- **Synthetic Drift Audit**: `12/12` injected drifts caught, `0` false positives (`Precision=1.0`, `Recall=1.0`, `F1=1.0`, live 12-module scan in `0.15s`).

### Why Stopped
Circuit breaker returned **`STOP_CONVERGED`**: all hard floor gates pass (`floor_pass=True`, `25/25` pytest green), `best_score = 99.981 >= 92.0`, and R3 marginal gain (`+0.528 pts`) is `< 2.0` pts.

---

## 3. Live Repo Drift Findings Surfaced for Wave-B Remediation

`audit_repo_policy_drift()` ran read-only against `c:\P\CosplayDad3D` (`12` modules scanned, `11` checks passed) and found **4 errors**, **5 warnings**, and **1 info** (full artifacts in `_local_blitz_staging/fb_s2_c3_studio_policy_and_calibration/live_repo_drift_report.{json,md}`):

| Severity | Rule ID | File:Line | Policy Drift to Fix in Wave B |
| :---: | :--- | :--- | :--- |
| **ERROR** | `drift_pack3mf_rejected_preset` | `cosplaydad/cad/pack_3mf.py:74` | `high_012` uses MakerWorld-rejected `'0.12mm High Quality @BBL P2S'` → switch to `'0.12mm Fine @BBL P2S'` |
| **ERROR** | `drift_primed_builder_tag_cap` | `cosplaydad/publishing/primed_builder.py:488` | `build_ip_safe_tags` returns `out[:22]` → cap at `10` & drop brand-waste tags |
| **ERROR** | `drift_maker_mark_min_width_guard` | `cosplaydad/cad/maker_mark.py:195` | `write_vgroove_cutter_stl` lacks runtime guard for `shield_width_mm < 20.0` |
| **ERROR** | `drift_audit_v2_terrain_ip_redlist` | `cosplaydad/publishing/audit_rules_v2.py:125` | `TERRAIN_IP_REDLIST` missing `opr`, `trench crusade`, `mork borg` |
| **WARNING** | `drift_maker_mark_cd3d_fn` | `cosplaydad/cad/maker_mark.py:169` | Legacy `make_mini_stamp_mask` (`CD3D`) still publicly callable |
| **WARNING** | `drift_audit_v2_nora_firewall_tokens` | `cosplaydad/publishing/audit_rules_v2.py:104` | `COSPLAYDAD_FORBIDDEN_NORA_LEAKS` omits `nora` and `accessories.html` |
| **WARNING** | `drift_reality_audit_missing_boost_me` | `cosplaydad/publishing/reality_audit.py:1` | Legacy `reality_audit.py` missing Dec 28 Boost Me check |
| **WARNING** | `drift_reality_audit_cosplay_franchise_ban` | `cosplaydad/publishing/reality_audit.py:85` | `TITLE_FRANCHISE_TOKENS` unconditionally flags anime/cosplay titles (Dec 28 ruling allows them outside GrimDad) |
| **WARNING** | `drift_scheduler_default_fleet` | `cosplaydad/ops/scheduler/schemas.py:378` | `default_printer_fleet()` returns legacy `p2s + a1m` instead of owned `p2s_1 + p2s_2 + h2s` |
| **INFO** | `info_grimdad_lockup_docstring` | `cosplaydad/media/grimdad_lockup.py:11` | Docstring says `default 8.0%` while constant `DEFAULT_LOCKUP_HEIGHT_FRAC = 0.088` |

---

## 4. Exact Wave-B Integration Map (`fb_s2_20_integrate`)

1. **Promote Policy Engine**:
   - Copy `studio_policy.yaml` + `studio_policy.py` → `cosplaydad/policy/` (add `cosplaydad/policy/__init__.py` exporting `get_studio_policy`, `load_policy`, `audit_repo_policy_drift`, and runtime validators).
   - Add CLI subcommand `cd3d policy-audit` calling `audit_repo_policy_drift()`.
   - Resolve the 9 live repo drift findings above by sourcing constants from `cosplaydad.policy.get_studio_policy()`.
2. **Promote Empirical Print-Back Calibration**:
   - Copy `printback_calibration.py` → `cosplaydad/ops/printback_calibration.py`.
   - Wire `PrintbackCalibrationEngine` into `cosplaydad/ops/scheduler/state_ledger.py::SchedulerStateStore.rebuild_calibration_summary()` & `get_calibration_multipliers()` (replaces `sample_mean_r0` seamlessly with `hierarchical_eb_ewma_huber_v1`).
   - Expose `get_calibrated_clearance`, `get_calibrated_print_time`, `get_empirical_limits`, and `dfam_clearance_profile` in `cosplaydad/cad/dfam.py` and optionally consume in `cosplaydad/cad/printcraft_optimizer.py` (defaulting `GOLDILOCKS_TOTAL_CLEARANCE_MM` via calibrated material offset when feedback exists).
3. **Promote Tests**:
   - Copy `test_policy_and_calibration.py` → `tests/test_studio_policy_and_calibration.py` (updating imports to `cosplaydad.policy.studio_policy` and `cosplaydad.ops.printback_calibration`).
