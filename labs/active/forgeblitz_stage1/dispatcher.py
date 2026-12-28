#!/usr/bin/env python3
"""
ForgeBlitz Stage 1 — Rolling 4-Slot Multi-Model Dispatcher
==========================================================
Orchestrates 6 isolated parallel Wave-A sprints across TWO Stage-1 tracks:
  - Track 1 (Wire the Ferraris):
      * fb_s1_01_autolab_ferrari_wiring   (CPU / Claude)  : Wire Wave-1 CAD/Slicer/Kinematic/Ergo/Mechatronics into AutoLab
      * fb_s1_02_makerworld_ferrari_pack  (GPU / Gemini)  : Wire PrintCraft + Exploded Reels + Wearable Cover v2 + Audit v2 into Release Packager
      * fb_s1_03_ready_plate_suite_bridge (CPU / Gemini)  : Wire Ready-Plate Factory into generators/ + OpenSCAD boundary fuzz-verifier
  - Track 2 (Zero-Idle-Printer Picker & Scheduler):
      * fb_s1_04_print_roi_scorer         (CPU / Claude)  : Demand + MakerWorld traction + catalog ROI print scorer (Lane A/B/C)
      * fb_s1_05_idle_printer_scheduler   (CPU / Gemini)  : Time-window packer, AMS filament-swap minimizer, "Print Right Now" CLI & feedback ledger
      * fb_s1_06_cockpit_queue_ui         (CPU / Claude)  : Command Center "Next Print" mobile/desktop Cockpit UI + :5055/:5056 port fix

Followed automatically by Wave-B Sequential Single-Writer Integration:
  - fb_s1_07_integrate                    (CPU / Gemini)  : Promote all 6 champions into cosplaydad/, wire cd3d CLI, document ForgeBlitz, run pytest
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

WS_ROOT = Path(r"c:\P\CosplayDad3D")
STAGING_ROOT = WS_ROOT / "_local_blitz_staging"
SUPERVISOR_DIR = STAGING_ROOT / "forgeblitz_stage1_supervisor"
STATE_PATH = SUPERVISOR_DIR / "state.json"
BRAIN_ROOT = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain")

sys.path.insert(0, str(WS_ROOT))
from labs.active.sprint_supervisor import circuit_breaker as cb  # noqa: E402


CLAUDE_CHAIN = [
    "claude-opus-5-5-high",
    "claude-sonnet-5-5-high",
    "gemini-4-neon-xhigh",
    "gemini-4-carbon-high",
]

GEMINI_CHAIN = [
    "gemini-4-neon-xhigh",
    "gemini-4-carbon-high",
    "claude-opus-5-5-high",
    "claude-sonnet-5-5-high",
]

MAX_TOTAL_ACTIVE = 4
MAX_GPU_ACTIVE = 1
MAX_MODEL_SWAPS_PER_SPRINT = 4
STALL_MINUTES = 25.0
IDLE_SWAP_MINUTES = 3.0
HARD_WALL_GRACE_HOURS = 0.25

CIRCUIT_CFG_WAVE_A = {
    "target_score": 92.0,
    "converged_min_gain": 2.0,
    "min_gain": 1.5,
    "max_rounds": 6,
    "max_wall_hours": 1.5,
    "baseline_timeout_min": 35.0,
    "max_pivots": 1,
    "thrash_repeat_limit": 3,
}

CIRCUIT_CFG_INTEGRATE = {
    "target_score": 95.0,
    "converged_min_gain": 1.5,
    "min_gain": 1.0,
    "max_rounds": 4,
    "max_wall_hours": 1.5,
    "baseline_timeout_min": 40.0,
    "max_pivots": 1,
    "thrash_repeat_limit": 3,
}


SHARED_RULES_WAVE_A = r"""
=== MANDATORY FORGEBLITZ PARALLEL ISOLATION & SAFETY RULES ===
You are one of up to 4 parallel autonomous Principal Engineers running a **ForgeBlitz** (Stage 1: Ferrari Wiring + Zero-Idle Print Picker) in `c:\P\CosplayDad3D`.
DO NOT STOP to ask the user questions. Make crisp engineering decisions autonomously, validate with real code, real benchmarks, and `pytest`, and iterate until `circuit_breaker.py` returns a `STOP_*` verdict and you have written `{scratch_dir}\DONE.json`.

1. STRICT FILE FENCE — You may ONLY create/edit files inside:
   - Code & tests: `{code_dir}`
   - Scratch outputs, benchmark logs, previews, ledger, `DONE.json`: `{scratch_dir}`
2. FORBIDDEN EDITS DURING WAVE A — NEVER edit or touch:
   - Anything inside `cosplaydad/`, `pwa_public/`, `scripts/`, `models/`, `generators/`, `forge_studio/`, `tests/`, `AGENTS.md`, `labs/active/README.md` (your winning champion will be promoted cleanly in the single-writer Wave-B Integration sprint `fb_s1_07_integrate`!)
   - Google Drive (`G:\My Drive\!cosplaydad3d\`) — treat Google Drive as **100% READ-ONLY**! NEVER modify, overwrite, rename, or create any file on Drive. NEVER touch `MW_XXAL` STLs.
   - NEVER run `git commit`, `git add`, `git push`, `firebase deploy`, `cd3d sync`, or edit `SHARED_STATE.md` / `INBOX_FOR_MUSE.md` / `INBOX_FOR_ANTIGRAVITY.md`.
3. STUDIO STANDING GUARDRAILS (NON-NEGOTIABLE):
   - **MakerWorld Exclusive = OFF** always.
   - **VelvetCaliper / Nora = STRICTLY FIREWALLED** (never cross-link or surface `VelvetCaliper` / `MW_100`–`MW_117` in public CosplayDad3D/GrimDad packages; internal print scheduler may optionally filter out VelvetCaliper by default with clear separation).
   - **Foundry Maker's Mark:** ALWAYS full `COSPLAY / DAD 3D` (>= 20 mm), NEVER retired `CD3D`.
   - **Standard Bambu Presets ONLY:** `0.20mm Standard @BBL P2S` and `0.20mm Standard @BBL A1M`.
   - **Boost Me Standard (Dec 28):** Boost Title is locked to `"Boost Me"`; punchy 1-line headline goes on line 1 of Boost Message (`<= 500` chars). Exact `10`-tag cap.
   - **Locks:** Always wrap Blender OPTIX calls with `cosplaydad.cad.gpu_lock.acquire_blender_gpu_lock()` and Bambu Studio CLI calls with `cosplaydad.cad.bambu_slice_qa.acquire_bambu_cli_lock()`.
4. MACHINE-ENFORCED DIMINISHING-RETURNS CIRCUIT BREAKER (MANDATORY!):
   - At sprint start, run:
     `python labs/active/sprint_supervisor/circuit_breaker.py init --dir "{scratch_dir}" --id "{sprint_id}" --target 92 --max-rounds 6 --max-hours 1.5`
   - Call `circuit_breaker.heartbeat(Path(r"{scratch_dir}"), stage, msg)` during long operations so the supervisor knows you are active.
   - After EVERY round (`R0`, `R1`, `R2`, ...), measure your objective composite score `S` (0-100) + `floor_pass` (True ONLY if `pytest "{code_dir}"` passes 100% with 0 failures AND all floor gates pass) and record it via `circuit_breaker.record_round(..., champion_files=[...])`.
   - OBEY THE VERDICT IMMEDIATELY:
     * `CONTINUE`: Fix the #1 remaining scoring gap in the next round.
     * `PIVOT_REQUIRED`: Execute 1 genuine architectural improvement (`is_pivot=True`) — not a cosmetic tweak.
     * ANY `STOP_*` (`STOP_CONVERGED`, `STOP_DIMINISHING_RETURNS`, `STOP_THRASH`, `STOP_EARLY_BLOCKED`, `STOP_BUDGET_CAP`):
       1. Confirm your peak champion files are active in `{code_dir}`.
       2. Run `pytest "{code_dir}" -v` and confirm exact passing count.
       3. Write `{code_dir}\REPORT.md` (architecture, score trajectory R0..Rn, why stopped, exact integration map for `fb_s1_07_integrate`).
       4. Call `circuit_breaker.write_done(Path(r"{scratch_dir}"), "{sprint_id}", status=verdict, summary=..., owned_files=[...], tests_passed=..., tests_failed=...)` so `{scratch_dir}\DONE.json` is written!
       5. STOP IMMEDIATELY after writing `DONE.json` so the rolling supervisor immediately spins up the next queued sprint.
""".strip()


# Ordering puts 2 Track-1 sprints + 2 Track-2 sprints into the initial 4 slots!
WAVE_A_SPECS: List[Dict[str, Any]] = [
    {
        "id": "fb_s1_01_autolab_ferrari_wiring",
        "wave": "A",
        "lane": "cpu",
        "pool": "claude",
        "title": "ForgeBlitz S1-01 [Claude]: Wire Wave-1 Ferraris into AutoLab Closed Loop",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s1_01_autolab_ferrari_wiring"),
        "scratch_dir": str(STAGING_ROOT / "fb_s1_01_autolab_ferrari_wiring"),
        "mission": r"""
MISSION: Wire the graduated Wave-1 CAD "Ferraris" (`printcraft_optimizer`, `gcode_telemetry`, `bambu_slice_qa`, `kinematic_stress`, `ergonomics`, `mechatronics`, `surface_craft_v2`, `paint_groove_inlay`) directly into AutoLab's closed evaluation loop so AutoLab upgrades from "single-STL clay judge" to a **Full Print-Kit & Multi-Domain Verifier**!

EXISTING CODE TO READ FIRST (READ-ONLY during Wave A):
- `cosplaydad/labs/autolab/session.py`, `pipelines.py`, `judge.py`, `ledger.py`, `cli.py`
- `cosplaydad/cad/printcraft_optimizer.py` & `cosplaydad/cad/gcode_telemetry.py` & `cosplaydad/cad/bambu_slice_qa.py`
- `cosplaydad/cad/kinematic_stress.py` & `cosplaydad/cad/parts/mech_lego.py`
- `cosplaydad/cad/ergonomics/__init__.py` & `engine.py`
- `cosplaydad/cad/mechatronics/__init__.py` & `router.py`
- `cosplaydad/cad/parts/surface_craft_v2.py` & `paint_groove_inlay.py`

REAL READ-ONLY DRIVE BENCHMARKS:
1. Dagger: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_10_Fantasy_Dagger\05_Final_STL_Under500k\MW10_Dragon_Wing_Fantasy_Dagger_Full_Ergonomic_mm.stl`
2. Hinged foldable ruin: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_500_Foldable_Gothic_Two_Storey_Ruin\05_Final_STL_Under500k\MW_500_foldable_ruin_hinged_walls.stl`
3. Mask: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\05_Final_STL_Under500k\01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl`
4. Terrain stump: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_501_Wilds_And_Trench_10pc_Scatter_Pack\05_Final_STL_Under500k\MW_501_S01_hollow_lightning_tree_stump.stl`

DELIVERABLES INSIDE `{code_dir}`:
1. `ferrari_domain_verifiers.py`:
   - Clean, lazy-loaded `DomainVerifierRegistry` supporting 6 AutoLab domains (`weapon`, `terrain`, `mechanism`, `wearable`, `mechatronics`, `surface_craft`) with fail-closed `qa_pass` + normalized `0-100` objective `ferrari_score` + actionable bottleneck hints:
     * **Slicer-in-the-Loop Verifier (`verify_printcraft_slicer`)**: Runs real `bambu_slice_qa` / `gcode_telemetry` + `printcraft_optimizer` dual-bed (`P2S 256mm` + `A1 Mini 180mm`) fit & support/floating-region scoring (with fast cache & graceful timeout guard).
     * **Mechanism Verifier (`verify_mechanism_kinematics`)**: Calls `kinematic_stress` (clearance ROM + anisotropic Z-layer FDM safety factor) on moving assemblies / `mech_lego` parts.
     * **Wearable Verifier (`verify_wearable_ergo`)**: Calls `cosplaydad.cad.ergonomics` mannequin clearance / FOV / wall-thickness & strap-slot checks.
     * **Mechatronics Verifier (`verify_mechatronics_conduit`)**: Calls `cosplaydad.cad.mechatronics` virtual-ball wire-conduit routing + hardware envelope clearance checks.
     * **Surface & Paint-Groove Verifier (`verify_surface_and_inlay`)**: Calls `surface_craft_v2` 0.4mm FDM nozzle survival metrics + `paint_groove_inlay` clearance verification.
2. `autolab_ferrari_bridge.py`:
   - Clean drop-in mixin / extension (`evaluate_round_ferrari`, `build_and_verify_kit`, `SessionFerrariConfig`) that augments `AutoLabSession.evaluate_round(...)` with opt-in Wave-1 slicer + domain gates WITHOUT breaking a single existing `AutoLabSession` test or signature!
   - Includes a clean integration patch spec (`INTEGRATION_PATCH.md`) showing exact 15–30 line hooks to wire into `cosplaydad/labs/autolab/session.py`, `pipelines.py`, and `cli.py` (`cd3d autolab verify-ferrari <stl_or_3mf> --domain ...`).
3. `benchmark_ferrari_bridge.py` & `test_autolab_ferrari_wiring.py`:
   - Runs real end-to-end verification across all 4 Drive benchmarks + synthetic mechanism/mechatronics/surface-craft stress fixtures, verifying fail-closed rejection on intentionally broken meshes (floating island, thin Z-neck, colliding mechanism, blocked wire conduit)!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green AND `0` regressions when importing existing `cosplaydad.labs.autolab` AND all 5 Wave-1 verifier adapters execute real Wave-1 code paths (no mocks for core math!).
- `S = 25 * (real_drive_benchmark_pass_rate) + 25 * (fail_closed_trap_detection_rate) + 20 * (wave1_domain_coverage_5_of_5) + 15 * (slicer_and_dual_bed_telemetry_accuracy) + 15 * (cold_import_speed_and_backcompat_score)`

Iterate `R0..R5` with `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "fb_s1_02_makerworld_ferrari_pack",
        "wave": "A",
        "lane": "gpu",
        "pool": "gemini",
        "title": "ForgeBlitz S1-02 [Gemini]: Wire PrintCraft + Exploded Reels + Wearable Cover v2 into MakerWorld Packager",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s1_02_makerworld_ferrari_pack"),
        "scratch_dir": str(STAGING_ROOT / "fb_s1_02_makerworld_ferrari_pack"),
        "mission": r"""
MISSION: Build `ferrari_release_packager.py` — the unified one-command **Ferrari Release Packager Bridge** that wires all unwired Wave-1 media/publishing/slicing Ferraris (`printcraft_optimizer`, `exploded_reel_studio`, `wearable_cover_v2`, `audit_rules_v2`, `grimdad_lockup`, `mw_seo_engine`) into the `makerworld-ready` publishing pipeline (`cosplaydad/publishing/promote.py` + `reality_audit.py`)!

EXISTING CODE TO READ FIRST (READ-ONLY during Wave A):
- `cosplaydad/publishing/promote.py`, `reality_audit.py`, `audit_rules_v2.py`
- `cosplaydad/media/exploded_reel_studio.py`, `wearable_cover_v2.py`, `cover_style_engine.py`, `grimdad_lockup.py`
- `cosplaydad/cad/printcraft_optimizer.py`, `cosplaydad/cad/bambu_slice_qa.py`, `cosplaydad/cad/gpu_lock.py`
- `cosplaydad/seo/mw_seo_engine.py`

REAL READ-ONLY DRIVE BENCHMARKS (NEVER write to Drive — emit ALL staged outputs strictly inside `{scratch_dir}`!):
1. Multi-part prop kit: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol\06_Bambu_3MF_Profile\MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol.3mf`
2. Wearable mask:
   - STL: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\05_Final_STL_Under500k\01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl`
   - Real Photo: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\07_Real_Print_Photos\01_EmberStage_HERO_0deg_painted_sculpted_3_4_4x3_2400x1800.jpg`
3. GrimDad terrain scatter piece: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_501_Wilds_And_Trench_10pc_Scatter_Pack\05_Final_STL_Under500k\MW_501_S01_hollow_lightning_tree_stump.stl`

DELIVERABLES INSIDE `{code_dir}`:
1. `ferrari_release_packager.py`:
   - `package_model_ferrari(spec_or_folder, out_staging_dir, ...)` — smart, modular release enhancer that inspects a model folder (or explicit asset inputs) and automatically runs the right Ferrari upgrades:
     * **Dual-Printer `.3mf` Upgrade (`printcraft_optimizer`)**: Checks if both P2S (`256mm`) and A1 Mini (`180mm`) `.3mf` profiles exist; generates missing A1 Mini profile cleanly when the part/kit fits or splits cleanly, OR logs an explicit `"A1M_SKIPPED_MONOLITH_TOO_LARGE"` metadata reason (never crashes or hacks bad splits!). Verifies with `bambu_slice_qa` (`0` floating warnings).
     * **Auto-Exploded Assembly + Fast-Hook Reel (`exploded_reel_studio`)**: For any multi-part `.3mf` (`>= 2` objects), generates `4:3` Web exploded diagram (`2400x1800`), `9:16` Reel diagram (`1080x1920`), AND 6–8s `1080x1920` MP4 hook reel (verified via `ffprobe`) labeled `"3D CAD PREVIEW"`, routed cleanly into staged `MakerWorld_Ready/` + `Instagram_Ready/`!
     * **Wearable Cover v2 Auto-Router (`wearable_cover_v2`)**: Detects wearable classes (`mask`, `helmet`, `bracer`, `pauldron`) and builds Web `2400x1800` + App `1800x2400` + `120px` readability strip with ghost-mannequin worn context + real photo hero at `75–85%` frame height!
     * **GrimDad Auto-Lockup & Pre-Handoff Audit v2 Gate (`grimdad_lockup` + `audit_rules_v2` + `mw_seo_engine`)**: Automatically enforces GrimDad `8.8%` lockup on `MW_500–599`, exact 10-tag cap, locked `"Boost Me"` title + line-1 headline, Exclusive OFF, and emits a machine-readable `ferrari_manifest.json` + single compact `<= 1600px` visual proof contact sheet for human/AI sign-off!
2. `benchmark_ferrari_packager.py` & `test_ferrari_release_packager.py`:
   - Runs real staged packaging (into `{scratch_dir}`) across all 3 Drive benchmarks, verifies every generated image dimension, MP4 `ffprobe` health, hero 75–85% framing, A1 Mini/P2S `.3mf` audit pass, and `audit_rules_v2` compliance!
   - Visually inspect ONE compact `<= 1600px` proof sheet per round with `read_file` to catch layout/contrast/label flaws and iterate!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, Drive 100% untouched, valid MP4 verified via `ffprobe`, exact cover dimensions (`2400x1800` & `1800x2400`), `0` audit_rules_v2 errors on generated manifests.
- `S = 25 * (dual_printer_3mf_and_slicer_score) + 25 * (exploded_diagram_and_mp4_reel_score) + 25 * (wearable_v2_and_grimdad_cover_quality) + 25 * (end_to_end_audit_v2_and_resilience_score)`

Iterate `R0..R5` with `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "fb_s1_04_print_roi_scorer",
        "wave": "A",
        "lane": "cpu",
        "pool": "claude",
        "title": "ForgeBlitz S1-04 [Claude]: Studio Print-Queue ROI & Demand Intelligence Scorer",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s1_04_print_roi_scorer"),
        "scratch_dir": str(STAGING_ROOT / "fb_s1_04_print_roi_scorer"),
        "mission": r"""
MISSION: Build `print_roi_scorer.py` — the real-data **Studio Print-Queue ROI & Demand Intelligence Engine** that analyzes all `235` models in `@CosplayDad3D` and eliminates Kevin's decision paralysis & idle printers by ranking EVERY unshipped model with transparent, data-backed expected ROI!

REAL READ-ONLY DATA SOURCES TO INGEST (READ-ONLY — NEVER write to Drive!):
1. `G:\My Drive\!cosplaydad3d\catalog_master.json` (all 235 models: `stage`, `series_band`, `flags`, `counts`, `drive_rel_path`, `stl_locked`, etc.)
2. `G:\My Drive\!cosplaydad3d\10_Muse_social_media_tracking\CosplayDad3D_Social_Tracking_Log.xlsx` (`Latest_Models`, `MakerWorld_Models`, `MakerWorld_History` — real downloads, prints, likes, collects, boosts, views, downloads/day, collects/100 views!)
3. `G:\My Drive\!cosplaydad3d\10_Muse_social_media_tracking\MakerWorld_Publish_Log.md`
4. `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\*\` (read-only scan of existing `.3mf` & `.stl` files to extract REAL metadata: `.3mf` plate count, embedded Bambu slice time/grams if present in `Metadata/slice_info.config` or `plate_*.json`, STL bounding box & volume-based print-time/filament estimator when no `.3mf` exists, P2S `256mm` vs A1 Mini `180mm` fit, filament palette hints from `MODEL_LISTING.md` / `*.docx` / `.3mf` filament_settings, and existing photo count!).
5. Existing code reference: `cosplaydad/catalog/store.py`, `cosplaydad/publishing/print_batch_planner.py`, `cosplaydad/seo/mw_seo_engine.py`.

WHAT TO BUILD INSIDE `{code_dir}`:
1. `print_roi_scorer.py`:
   - **Empirical Traction Model:** Dynamically learns real studio category conversion benchmarks from `CosplayDad3D_Social_Tracking_Log.xlsx` (e.g., actual mean/median downloads/day, prints/download, collects/100-views, and boost rate for mechanisms/fidgets vs tabletop/GrimDad vs wearables/masks/armor vs ornaments/decor vs anime props — zero made-up fake constants!).
   - **Fast Read-Only Print-Cost Extractor:** Inspects each model folder's `.3mf` (parsing zip `Metadata/slice_info.config`, `project_settings.config`, `model_settings.config`) and/or `.stl` headers/volumes with a fast local JSON cache in `{scratch_dir}` (so full 235-model scoring runs in `< 5 seconds` warm / `< 30 seconds` cold!). Extracts: `est_print_hours`, `est_filament_g`, `plate_count`, `fits_p2s`, `fits_a1_mini`, `has_3mf`, `has_stl`, `filament_colors_or_materials`, `real_photo_count`, `missing_to_publish` checklist.
   - **3-Lane Actionable Triage (excludes published, withdrawn, shelved, direct_web_only, and VelvetCaliper `MW_100–117` by default):**
     * **Lane A — Zero-Print Fast Wins** (models with `flags.printed == True` that are NOT published yet — e.g. the ~25 already-printed models! Ranked by fewest remaining minutes to LIVE: `ready_to_upload` -> `five_yard_line` -> needs photos).
     * **Lane B — High-ROI Next Prints** (unprinted models with printable `.3mf` or `.stl` ready right now! Scored by `ROI_per_hour = (demand_score * readiness_multiplier * dual_printer_bonus * ip_safety_factor) / (est_print_hours ** 0.55)` so high-impact 2–6h winners rise cleanly above 28h speculative builds, while still preserving a dedicated "Overnight Hero Print" bucket!).
     * **Lane C — Hold / Needs-CAD / Archive Candidates** (models missing STL/3MF, `cad_wip`, or low-ROI backlog so they stop cluttering Kevin's print decisions!).
   - **Explainable Decision Cards & Exports:** Emits clean JSON (`studio_print_roi_queue.json`) + crisp Markdown report (`STUDIO_PRINT_ROI_REPORT.md`) explaining *in plain English* why each Top-15 pick won, exact `.3mf`/`.stl` path, est hours, filament grams/color, and what happens right after printing.
2. `benchmark_roi_scorer.py` & `test_print_roi_scorer.py`:
   - Runs full real-catalog scoring across all `235` models on Drive, verifies `100%` coverage of the `25` printed-unshipped models in Lane A, verifies VelvetCaliper firewall (`0` `MW_100–117` leakage), verifies `.3mf` slice_info parsing accuracy on real `.3mf` files, verifies deterministic ranking stability and speed!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, Drive 100% untouched, `0` VelvetCaliper leaks, scores all `235` catalog models cleanly with `0` crashes, Lane A captures all printed-unshipped models accurately.
- `S = 25 * (real_metadata_extraction_coverage_rate) + 25 * (empirical_traction_calibration_accuracy) + 20 * (lane_triage_precision_and_firewall_score) + 15 * (print_time_estimation_vs_sliced_3mf_accuracy) + 15 * (warm_runtime_and_explainability_score)`

Iterate `R0..R5` with `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "fb_s1_05_idle_printer_scheduler",
        "wave": "A",
        "lane": "cpu",
        "pool": "gemini",
        "title": "ForgeBlitz S1-05 [Gemini]: Zero-Idle Printer Scheduler, Spool-Batcher & Print-Back Telemetry CLI",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s1_05_idle_printer_scheduler"),
        "scratch_dir": str(STAGING_ROOT / "fb_s1_05_idle_printer_scheduler"),
        "mission": r"""
MISSION: Build `idle_printer_scheduler.py` — the **Zero-Idle Printer Scheduler, AMS Filament-Swap Minimizer & Empirical Print-Back Telemetry Engine** that answers Kevin's #1 daily question in 2 seconds: **"My printer just finished — what exact `.3mf` should I hit Print on RIGHT NOW?"**

EXISTING CODE & DATA TO READ FIRST (READ-ONLY during Wave A):
- `cosplaydad/catalog/store.py` & `G:\My Drive\!cosplaydad3d\catalog_master.json`
- `cosplaydad/publishing/print_batch_planner.py` (reference how filament palettes are modeled)
- `cosplaydad/cli.py` & `cosplaydad/config.py`
- NOTE: `fb_s1_04_print_roi_scorer` is running in parallel in another sandbox; design a **clean, decoupled JSON/dataclass contract** (`PrintCandidate` / `QueueSnapshot`) so `idle_printer_scheduler.py` can ingest EITHER `print_roi_scorer`'s JSON output OR fall back cleanly to reading `catalog_master.json` directly on its own!

WHAT TO BUILD INSIDE `{code_dir}`:
1. `idle_printer_scheduler.py`:
   - **Time-Window & Clock-Aware Packing:** Given current local time (or explicit `--window`):
     * `quick` (`<= 2.5h` — quick daytime/test slot)
     * `daytime` (`2.5h – 6.5h` — finishes before evening/bedtime)
     * `overnight` (`7.0h – 14.0h` — maximizes printer utilization while sleeping so it finishes right around wake-up!)
     * `weekend` (greedy + DP knapsack multi-job batch sequence over `24–48h` maximizing total ROI with zero idle gaps and minimum spool swaps!)
     * Custom `--max-hours H` / `--finish-by HH:MM`.
   - **AMS 4-Slot Spool & Multi-Printer Fleet Matching:**
     * Tracks configured printers (default: `Bambu P2S 256mm` with 4-slot AMS, plus optional `A1 Mini 180mm` / secondary printer via local JSON config `printer_fleet.json` in scratch/local appdata).
     * Given currently loaded AMS spools (e.g. `["PLA Matte Black", "PLA Basic Grey", "PLA Silk Gold", "PLA Basic White"]`), gives a huge **Zero-Spool-Swap Bonus** to ready `.3mf` jobs printable with currently loaded spools, AND clusters consecutive jobs in a weekend batch by shared filament palette so spool changes drop by >= 50%!
   - **Persistent Queue State & Print-Back Calibration Ledger (`queue_state.json` + `print_feedback.jsonl`):**
     * Stateful actions: `start <model_id> --printer p2s`, `done <model_id> [--actual-hours H --actual-grams G --fit-note "..."]`, `snooze <model_id> --days 7`, `skip <model_id> --reason "..."`, `spools set p2s "Matte Black" "Silk Gold" ...`.
     * **Empirical Print-Back Calibration:** Aggregates logged real print outcomes (actual vs estimated time ratio, actual vs estimated grams, material clearance offsets like *"Silk PLA peg +0.05mm tight"*) into `calibration_summary.json` so future time estimates self-calibrate!
   - **Crisp CLI (`next_print_cli.py`, ready to wire as `cd3d next-print` / `cd3d queue`):**
     * Shows Top 3 `"PRINT RIGHT NOW"` recommendations + Top 3 `"ALREADY PRINTED — ZERO-PRINT FAST WINS"` + exact `.3mf` file path + finish clock time + spool match + `--open` helper + `--json` mode for the Command Center UI!
2. `benchmark_scheduler.py` & `test_idle_printer_scheduler.py`:
   - Simulates a realistic 7-day printing week across Kevin's real `catalog_master.json` unprinted backlog (with realistic 4-slot AMS spools + daytime/overnight windows), measuring **printer utilization %**, **spool-swap reduction % vs naive ROI order**, **zero-idle gap score**, **time-window constraint accuracy**, and **print-back calibration convergence**!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, Drive 100% untouched, zero constraint violations (never recommends a 14h print for a 3h window or a 240mm monolith for an A1 Mini), valid JSON + human-readable CLI output.
- `S = 25 * (time_window_utilization_efficiency) + 25 * (ams_spool_swap_reduction_score) + 20 * (fleet_and_bed_constraint_precision) + 15 * (state_lifecycle_and_printback_calibration_score) + 15 * (cli_ergonomics_and_real_catalog_speed)`

Iterate `R0..R5` with `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "fb_s1_03_ready_plate_suite_bridge",
        "wave": "A",
        "lane": "cpu",
        "pool": "gemini",
        "title": "ForgeBlitz S1-03 [Gemini]: Wire Ready-Plate Factory into Generators + OpenSCAD Fuzz Verifier",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s1_03_ready_plate_suite_bridge"),
        "scratch_dir": str(STAGING_ROOT / "fb_s1_03_ready_plate_suite_bridge"),
        "mission": r"""
MISSION: Wire `cosplaydad/cad/ready_plate_factory.py` (2,619 lines of graduated Wave-1 power currently unused!) into `generators/` (`22` parametric OpenSCAD & Python suites in `cad_wip`) AND build an **OpenSCAD / Parametric Boundary Fuzz-Verifier** so MakerWorld Customizer & multi-plate P2S/A1-Mini packs compile reliably with zero broken manifolds or slicer warnings!

EXISTING CODE TO READ FIRST (READ-ONLY during Wave A):
- `cosplaydad/cad/ready_plate_factory.py` & `cosplaydad/cad/ready_plate_presets.py`
- `cosplaydad/cad/bambu_slice_qa.py` & `cosplaydad/cad/plate_audit.py`
- `generators/` directory: inspect real `.scad` files (`generators/chainmail/cosplaydad_euro4in1_maille.scad`, `generators/hype_chains/HypeChain_All_Styles_Customizer.scad`, `generators/mini_book_studio/cosplaydad_mini_book_studio.scad`, `generators/tabletop_scad_suite/`, `generators/viral_makerworld_suite/`, `generators/christmas_trees/cosplaydad_christmas_tree_studio.scad`).

WHAT TO BUILD INSIDE `{code_dir}`:
1. `suite_plate_bridge.py`:
   - **Auto-Discovery & Recipe Registry for `generators/`:** Scans `generators/` and registers clean, reusable `SuiteSpec` builders for real studio parametric suites (e.g., Chainmail swatches/sheets, Tabletop Bases/Converters, Hype Chains, Mini Books, Ornaments/Trees), supporting BOTH **Bambu P2S (`256mm`)** AND **A1 Mini (`180mm`)** ready-plate `.3mf` outputs via `ready_plate_factory.build_multiplate_3mf(...)`!
   - **Parametric Boundary Fuzz-Verifier (`fuzz_verify_scad`):** Parses OpenSCAD Customizer parameter ranges (`// [min:step:max]` or `[opt1, opt2]`) directly from any `.scad` file, generates a smart boundary test matrix (defaults, min-edge, max-edge, extreme aspect combos), compiles via `find_openscad_exe_robust()`, audits every output STL for `0/0/0/1` watertight manifold integrity + bed fit, and emits a crisp `fuzz_report.json` catching Customizer slider bugs BEFORE publishing to MakerWorld!
   - **CLI Adapter (`ready_plates_cli.py`, ready for `cd3d ready-plates [list|build|fuzz]`):** Lists all discovered parametric suites, builds dual P2S + A1 Mini `.3mf` packs with `plate_audit` + `bambu_slice_qa` verification, and runs fuzz audits!
2. `benchmark_suite_bridge.py` & `test_ready_plate_suite_bridge.py`:
   - Real benchmark compiling at least 3 genuine studio `.scad` suites from `generators/` into dual-printer `.3mf` packs inside `{scratch_dir}` (verifying real Bambu CLI zero-floating-region slicing + `plate_audit` + OpenSCAD Customizer fuzz tests!).

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, Drive & `generators/` 100% untouched, every compiled `.3mf` passes `plate_audit` (`0` failures) AND `bambu_slice_qa` (`0` floating warnings).
- `S = 25 * (suite_discovery_and_recipe_coverage) + 25 * (dual_p2s_and_a1m_3mf_slicer_pass_rate) + 25 * (openscad_customizer_fuzz_detection_score) + 15 * (plate_packing_density_and_thumbnails) + 10 * (cli_ergonomics_and_integration_cleanliness)`

Iterate `R0..R5` with `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "fb_s1_06_cockpit_queue_ui",
        "wave": "A",
        "lane": "cpu",
        "pool": "claude",
        "title": "ForgeBlitz S1-06 [Claude]: Command Center 'Next Print' Cockpit UI & :5055/:5056 Port Fix",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s1_06_cockpit_queue_ui"),
        "scratch_dir": str(STAGING_ROOT / "fb_s1_06_cockpit_queue_ui"),
        "mission": r"""
MISSION: Build the **Command Center "Zero-Idle Printer" Cockpit UI & API Blueprint** (`cockpit_queue_blueprint.py` + standalone preview + drop-in patch for `cosplaydad/ops/command_center.py`) AND design the clean `:5055`/`:5056` port-collision fix between `command_center.py` (`:5055`) and `forge_studio/server.py` (currently ALSO `:5055`!).

EXISTING CODE TO READ FIRST (READ-ONLY during Wave A):
- `cosplaydad/ops/command_center.py` (inspect Flask/FastAPI routing, auth/local-only model, thumbnail serving, open-folder/Bambu protocol, UI styling)
- `forge_studio/server.py`, `Launch_Command_Center.bat`, `Launch_Armor_Forge.bat`, `pwa_public/forge.js` (check every reference to `:5055`!)
- Also check `labs/active/fb_s1_04_print_roi_scorer` and `labs/active/fb_s1_05_idle_printer_scheduler` (read-only if already populated, otherwise code cleanly against a versioned JSON adapter so Wave-B Integration plugs them together effortlessly!).

WHAT TO BUILD INSIDE `{code_dir}`:
1. `cockpit_queue_blueprint.py`:
   - Clean, self-contained web blueprint / router providing:
     * `GET /api/print-queue/recommend?window=daytime&printer=p2s&spools=...` — returns Top 5 Next Prints (Lane B), Top 5 Already-Printed Zero-Print Fast Wins (Lane A), active printing jobs, loaded AMS spools, and calibration stats!
     * `POST /api/print-queue/action` — 1-tap `start`, `done` (with optional actual hours, grams, fit note), `snooze`, `skip`, `set-spools`, and `open-in-bambu` (safe validated local `.3mf` launch command helper).
     * `GET /print-queue` — ultra-clean, dark-foundry mobile-first + desktop responsive **Zero-Idle Printer Cockpit** HTML/CSS/JS page (also embeddable as a top tab in Command Center!):
       - Big tap-friendly window pills: **`1–2h Quick`** | **`3–6h Daytime`** | **`Overnight (8–14h)`** | **`Weekend Batch`** | **`Already Printed (25)`**
       - Loaded 4-slot AMS spool chips (click to edit loaded colors/materials; instant zero-swap highlight badge on matching `.3mf` cards!)
       - High-contrast decision cards with thumbnail, model title, ROI score breakdown tooltip, exact print time + **expected finish clock time**, filament grams, P2S / A1 Mini badges, **"Open .3mf"**, **"Start Printing"**, **"Mark Printed + Log Fit"**, and **"Snooze"** buttons!
       - Live Studio Health strip (links cleanly to Command Center `:5055`, Armor Forge `:5056`, Gem Image Studio `:5050` with live health-dot polling!).
2. `port_collision_audit.py` + `PORT_FIX_PLAN.md`:
   - Scans the repo (read-only) for every `:5055` / `:5056` / `:5050` reference across Python, `.bat`, and `pwa_public/forge.js`, producing an exact, zero-breakage port allocation spec (`Command Center = :5055`, `Forge Studio = :5056` with env override `FORGE_PORT=5056`, `Gem Image Studio = :5050`) ready for Wave-B Integration!
3. `test_cockpit_queue_ui.py` & `benchmark_cockpit_ui.py`:
   - Tests every API endpoint via Flask/FastAPI test client, verifies XSS-safe HTML escaping, VelvetCaliper firewall (zero `MW_100–117` in public queue by default), validates JS syntax (via `node --check` on extracted inline script!), tests mobile + desktop viewport logic, and verifies complete port-collision audit coverage!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, JS syntax check `0` errors via `node`, `0` VelvetCaliper leaks, Drive & repo outside `{code_dir}` 100% untouched.
- `S = 30 * (api_contract_and_state_action_pass_rate) + 25 * (ui_js_syntax_and_accessibility_score) + 20 * (port_collision_audit_completeness) + 15 * (real_catalog_rendering_speed_and_thumbnails) + 10 * (drop_in_command_center_cleanliness)`

Iterate `R0..R5` with `circuit_breaker.py` until `STOP_*`!
""",
    },
]

INTEGRATION_SPEC: Dict[str, Any] = {
    "id": "fb_s1_07_integrate",
    "wave": "B",
    "lane": "cpu",
    "pool": "gemini",
    "title": "ForgeBlitz S1-07 [Wave-B Integration]: Graduate Champions into cosplaydad/, Wire cd3d CLI & Verify Pytest",
    "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s1_07_integrate"),
    "scratch_dir": str(STAGING_ROOT / "fb_s1_07_integrate"),
    "mission": r"""
MISSION: You are the **Wave-B Single-Writer Integration & Graduation Principal Engineer** for **ForgeBlitz Stage 1 (Ferrari Wiring + Zero-Idle Print Picker)**.
All 6 parallel Wave-A sprints have completed and emitted `DONE.json` + `REPORT.md`. You are the ONLY writer allowed to touch `cosplaydad/`, `tests/`, `forge_studio/`, `Launch_*.bat`, and `AGENTS.md`.

STRICT SAFETY GUARDRAILS:
- **Google Drive (`G:\My Drive\!cosplaydad3d\`) remains 100% READ-ONLY!** Never modify or write any file on Drive, never touch `MW_XXAL` STLs, never edit `SHARED_STATE.md` / `INBOX_FOR_*.md`.
- **NEVER run `git push` or `firebase deploy`.** (Do NOT run `git commit` either unless everything is 100% green and cleanly staged; actually prefer leaving a clean verified working tree + summary so Kevin / orchestrator can approve final commit!)
- **MakerWorld Exclusive = OFF**, **VelvetCaliper strictly firewalled**, **COSPLAY / DAD 3D shield mark only (never `CD3D`)**, **standard Bambu presets only**.

WAVE-A CHAMPIONS TO INSPECT & PROMOTE:
1. `labs/active/fb_s1_01_autolab_ferrari_wiring/` -> Promote into `cosplaydad/labs/autolab/` (`ferrari_verifiers.py` + opt-in hooks in `session.py` / `pipelines.py` / `cli.py`: `cd3d autolab verify-ferrari`). Preserve 100% backwards compatibility with all existing AutoLab tests!
2. `labs/active/fb_s1_02_makerworld_ferrari_pack/` -> Promote into `cosplaydad/publishing/ferrari_packager.py` + wire CLI `cd3d pack-ferrari`.
3. `labs/active/fb_s1_03_ready_plate_suite_bridge/` -> Promote into `cosplaydad/cad/suite_plate_bridge.py` + wire CLI `cd3d ready-plates`.
4. `labs/active/fb_s1_04_print_roi_scorer/` -> Promote into `cosplaydad/ops/print_roi_scorer.py`.
5. `labs/active/fb_s1_05_idle_printer_scheduler/` -> Promote into `cosplaydad/ops/idle_printer_scheduler.py` + connect directly to `print_roi_scorer` + wire CLI `cd3d next-print` & `cd3d queue`.
6. `labs/active/fb_s1_06_cockpit_queue_ui/` -> Wire the `"Next Print"` Zero-Idle Cockpit UI & `/api/print-queue/*` endpoints cleanly into `cosplaydad/ops/command_center.py` AND apply the verified `:5055` (Command Center) vs `:5056` (Forge Studio) port-collision fix cleanly across `forge_studio/server.py`, `Launch_Armor_Forge.bat`, and any verified callers!
7. **Codify `ForgeBlitz` Protocol:**
   - Copy/promote `labs/active/sprint_supervisor/circuit_breaker.py` into `cosplaydad/ops/forgeblitz_breaker.py` (keeping a compatibility re-export shim in `labs/active/sprint_supervisor/circuit_breaker.py` so old imports never break!) and add a concise `ForgeBlitz` section to `AGENTS.md` documenting the named repeatable multi-agent rolling-slot + diminishing-returns protocol so Kevin can invoke `"Run a ForgeBlitz on <goal>"` in any future session!
8. **Unified Regression Gate:**
   - Add clean unit/integration tests under `tests/test_forgeblitz_stage1.py` covering all promoted modules + CLI smoke tests (`cd3d next-print --help`, `cd3d pack-ferrari --help`, `cd3d ready-plates --help`, `cd3d autolab --help`).
   - Run the FULL studio test suite `pytest tests/ -q` and ensure **0 failures**!
   - Run `cd3d next-print` (read-only against real Drive catalog) and save the live Top-10 Print Recommendations snapshot into `_local_blitz_staging/forgeblitz_stage1_handoff/LIVE_NEXT_PRINT_PREVIEW.md` + comprehensive `HANDOFF.md`!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): Full `pytest tests/` passes with **0 failures** AND all 6 Wave-A modules cleanly promoted & importable from `cosplaydad.*` AND all new `cd3d` CLI subcommands work cleanly AND `0` VelvetCaliper leaks AND Drive 100% untouched.
- `S = 35 * (full_pytest_pass_rate) + 25 * (all_6_champions_promoted_and_wired_rate) + 20 * (live_next_print_and_cli_smoke_score) + 10 * (port_fix_and_cockpit_ui_pass) + 10 * (forgeblitz_docs_and_handoff_completeness)`

Use `circuit_breaker.py` (`target=95`, `max_rounds=4`, `max_hours=1.5`) and write `{scratch_dir}\DONE.json` when complete!
""",
}

ALL_SPECS: List[Dict[str, Any]] = WAVE_A_SPECS + [INTEGRATION_SPEC]


def _spec_by_id(sid: str) -> Dict[str, Any]:
    for s in ALL_SPECS:
        if s["id"] == sid:
            return s
    raise KeyError(sid)


def _api_call(method: str, payload: Dict[str, Any], timeout: int = 30) -> Tuple[int, Any]:
    addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip()
    csrf = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip()
    if not addr or not csrf:
        return 0, {"error": "Missing ANTIGRAVITY_LS_ADDRESS or ANTIGRAVITY_CSRF_TOKEN"}
    url = f"http://{addr}/product.v1.ConversationService/{method}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": csrf,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace") if e.fp else str(e)
        return e.code, {"error": body}
    except Exception as e:
        return 0, {"error": str(e)}


def _load_state() -> Dict[str, Any]:
    SUPERVISOR_DIR.mkdir(parents=True, exist_ok=True)
    if STATE_PATH.is_file():
        st = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        for spec in ALL_SPECS:
            if spec["id"] not in st["sprints"]:
                st["sprints"][spec["id"]] = _default_sprint_state(spec)
        return st
    st = {
        "blitz_name": "ForgeBlitz Stage 1 — Ferrari Wiring + Zero-Idle Print Picker",
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "claude_quota_exhausted": False,
        "claude_fail_events": 0,
        "integration_triggered": False,
        "sprints": {s["id"]: _default_sprint_state(s) for s in ALL_SPECS},
    }
    _save_state(st)
    return st


def _default_sprint_state(spec: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": spec["id"],
        "wave": spec["wave"],
        "lane": spec["lane"],
        "pool": spec["pool"],
        "code_dir": spec["code_dir"],
        "scratch_dir": spec["scratch_dir"],
        "status": "QUEUED",
        "model_idx": 0,
        "current_model": None,
        "conversation_id": None,
        "swap_count": 0,
        "started_at": None,
        "last_launch_at": None,
        "finished_at": None,
        "done_status": None,
        "best_score": 0.0,
        "last_verdict": None,
        "history": [],
    }


def _save_state(state: Dict[str, Any]) -> None:
    SUPERVISOR_DIR.mkdir(parents=True, exist_ok=True)
    state["updated_at"] = dt.datetime.now().isoformat(timespec="seconds")
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def _model_chain_for(spec: Dict[str, Any], state: Dict[str, Any]) -> List[str]:
    if state.get("claude_quota_exhausted"):
        return GEMINI_CHAIN
    return CLAUDE_CHAIN if spec["pool"] == "claude" else GEMINI_CHAIN


def _build_prompt(spec: Dict[str, Any], *, is_resume: bool = False, resume_note: str = "") -> str:
    fmt = {
        "sprint_id": spec["id"],
        "code_dir": spec["code_dir"],
        "scratch_dir": spec["scratch_dir"],
    }
    if spec["wave"] == "A":
        rules = SHARED_RULES_WAVE_A.format(**fmt)
        mission = spec["mission"].format(**fmt)
        body = f"{rules}\n\n=== SPRINT MISSION ({spec['id']}) ===\n{mission.strip()}"
    else:
        mission = spec["mission"].format(**fmt)
        body = (
            f"=== FORGEBLITZ WAVE-B INTEGRATION ({spec['id']}) ===\n"
            f"Code dir: {spec['code_dir']}\nScratch dir: {spec['scratch_dir']}\n\n"
            f"{mission.strip()}"
        )
    if is_resume:
        body = (
            f"=== RESUME FROM CHECKPOINT ===\n"
            f"Previous conversation stopped/stalled ({resume_note}).\n"
            f"Inspect existing files in `{spec['code_dir']}` and `{spec['scratch_dir']}` "
            f"(`ledger.jsonl`, `champion.json`, `heartbeat.json`) FIRST, pick up immediately "
            f"from the last completed round without losing prior work, and finish cleanly through `DONE.json`.\n\n"
            + body
        )
    return body


def _transcript_path(cid: Optional[str]) -> Optional[Path]:
    if not cid:
        return None
    p = BRAIN_ROOT / cid / ".system_generated" / "logs" / "transcript.jsonl"
    return p if p.is_file() else None


def _inspect_transcript(cid: Optional[str]) -> Dict[str, Any]:
    tp = _transcript_path(cid)
    if tp is None:
        return {
            "exists": False,
            "has_running_task": False,
            "awaiting_model_reply": False,
            "active_tasks": [],
            "age_min": 0.0,
            "last_error": "",
            "quota_error": False,
        }
    age_min = max(0.0, (dt.datetime.now().timestamp() - tp.stat().st_mtime) / 60.0)
    active_tasks: set[str] = set()
    last_error = ""
    quota_error = False
    re_start = re.compile(r"([a-f0-9-]+/task-\d+)", re.IGNORECASE)
    re_end = re.compile(
        r'Task id ["\']?([a-f0-9-]+/task-\d+)["\']?\s+(?:finished|exited|killed|failed|cancelled)',
        re.IGNORECASE,
    )
    last_type = ""
    last_source = ""
    try:
        for ln in tp.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
            except Exception:
                continue
            last_type = str(obj.get("type") or "")
            last_source = str(obj.get("source") or "")
            content = str(obj.get("content") or "")
            if obj.get("status") == "RUNNING":
                for m in re_start.finditer(content):
                    active_tasks.add(m.group(1))
            for m in re_end.finditer(content):
                active_tasks.discard(m.group(1))
            if obj.get("status") == "ERROR":
                last_error = str(content or obj.get("error") or "")[:240]
                low_err = last_error.lower()
                if any(k in low_err for k in ("quota", "rate limit", "capacity", "exhausted", "429", "resource_exhausted")):
                    quota_error = True
    except Exception:
        pass
    awaiting_model_reply = last_type in ("USER_INPUT", "SYSTEM_MESSAGE") or last_source in ("USER_EXPLICIT", "SYSTEM")
    return {
        "exists": True,
        "has_running_task": len(active_tasks) > 0,
        "awaiting_model_reply": awaiting_model_reply,
        "active_tasks": sorted(active_tasks),
        "age_min": age_min,
        "last_error": last_error,
        "quota_error": quota_error,
    }


def _last_activity_age_min(
    scratch_dir: Path,
    fallback_iso: Optional[str],
    code_dir: Optional[Path] = None,
    cid: Optional[str] = None,
) -> float:
    mtimes: List[float] = []
    if scratch_dir.is_dir():
        for name in ("heartbeat.json", "ledger.jsonl", "champion.json", "DONE.json"):
            p = scratch_dir / name
            if p.is_file():
                mtimes.append(p.stat().st_mtime)
    if code_dir is not None and code_dir.is_dir():
        for p in code_dir.rglob("*.py"):
            if "__pycache__" not in p.parts:
                mtimes.append(p.stat().st_mtime)
    tp = _transcript_path(cid)
    if tp is not None:
        mtimes.append(tp.stat().st_mtime)
    if mtimes:
        return max(0.0, (dt.datetime.now().timestamp() - max(mtimes)) / 60.0)
    if fallback_iso:
        try:
            t0 = dt.datetime.fromisoformat(fallback_iso)
            return max(0.0, (dt.datetime.now() - t0).total_seconds() / 60.0)
        except Exception:
            pass
    return 0.0


def _launch_sprint(
    state: Dict[str, Any],
    sid: str,
    *,
    is_resume: bool = False,
    resume_note: str = "",
) -> Dict[str, Any]:
    spec = _spec_by_id(sid)
    st = state["sprints"][sid]
    chain = _model_chain_for(spec, state)
    proj = os.environ.get("ANTIGRAVITY_PROJECT_ID", "")

    Path(spec["code_dir"]).mkdir(parents=True, exist_ok=True)
    Path(spec["scratch_dir"]).mkdir(parents=True, exist_ok=True)
    cfg = CIRCUIT_CFG_WAVE_A if spec["wave"] == "A" else CIRCUIT_CFG_INTEGRATE
    cb.init_sprint(Path(spec["scratch_dir"]), sid, cfg)

    prompt = _build_prompt(spec, is_resume=is_resume, resume_note=resume_note)
    start_idx = min(st["model_idx"], len(chain) - 1)
    if state.get("claude_quota_exhausted") and chain[start_idx].startswith("claude-"):
        for i, m in enumerate(chain):
            if m == "gemini-4-neon-xhigh":
                start_idx = i
                break

    last_err = ""
    for idx in range(start_idx, len(chain)):
        model_id = chain[idx]
        title = spec["title"] if not is_resume else f"{spec['title']} [Resume #{st['swap_count']} via {model_id}]"
        code, res = _api_call(
            "CreateConversation",
            {
                "projectId": proj,
                "title": title,
                "model": model_id,
                "tags": ["forgeblitz", "forgeblitz-stage1", sid, spec["lane"], f"wave-{spec['wave']}"],
                "prompt": [{"text": prompt}],
            },
        )
        if code == 200 and isinstance(res, dict) and res.get("conversation", {}).get("id"):
            cid = res["conversation"]["id"]
            now_iso = dt.datetime.now().isoformat(timespec="seconds")
            st["status"] = "RUNNING"
            st["model_idx"] = idx
            st["current_model"] = model_id
            st["conversation_id"] = cid
            if not st["started_at"]:
                st["started_at"] = now_iso
            st["last_launch_at"] = now_iso
            st["history"].append(
                {
                    "event": "resume" if is_resume else "start",
                    "at": now_iso,
                    "model": model_id,
                    "conversation_id": cid,
                    "note": resume_note,
                }
            )
            _save_state(state)
            return {"ok": True, "sprint_id": sid, "model": model_id, "conversation_id": cid}
        last_err = f"model={model_id} code={code} res={str(res)[:200]}"
        if model_id.startswith("claude-"):
            state["claude_fail_events"] = int(state.get("claude_fail_events", 0)) + 1
            if state["claude_fail_events"] >= 2:
                state["claude_quota_exhausted"] = True
    st["status"] = "FAILED_LAUNCH"
    st["history"].append({"event": "launch_failed", "at": dt.datetime.now().isoformat(timespec="seconds"), "error": last_err})
    return {"ok": False, "sprint_id": sid, "error": last_err}


def tick(dry_run: bool = False) -> Dict[str, Any]:
    state = _load_state()
    events: List[Dict[str, Any]] = []
    now = dt.datetime.now()

    # 1. Inspect every RUNNING sprint
    for sid, st in state["sprints"].items():
        if st["status"] != "RUNNING":
            continue
        scratch = Path(st["scratch_dir"])
        done_p = scratch / "DONE.json"
        ev = cb.evaluate(scratch)
        st["last_verdict"] = ev["verdict"]
        st["best_score"] = ev["best_score"]

        # Case A: Clean DONE.json written
        if done_p.is_file():
            done_data = json.loads(done_p.read_text(encoding="utf-8", errors="ignore"))
            st["status"] = "DONE"
            st["finished_at"] = done_data.get("finished_at") or now.isoformat(timespec="seconds")
            st["done_status"] = done_data.get("status")
            st["best_score"] = float(done_data.get("best_score", ev["best_score"]))
            events.append({"event": "completed", "sprint_id": sid, "status": st["done_status"], "best_score": st["best_score"]})
            continue

        run_state = "UNKNOWN"
        cid = st.get("conversation_id")
        if cid:
            code, res = _api_call("GetConversation", {"conversationId": cid})
            if code == 200 and isinstance(res, dict):
                run_state = str(res.get("state", {}).get("runState") or "UNKNOWN")

        started_dt = dt.datetime.fromisoformat(st["started_at"]) if st.get("started_at") else now
        elapsed_h = (now - started_dt).total_seconds() / 3600.0
        max_h = float(ev["config"].get("max_wall_hours", 1.5)) + HARD_WALL_GRACE_HOURS
        tx_info = _inspect_transcript(cid)
        idle_age_min = _last_activity_age_min(
            scratch,
            st.get("last_launch_at") or st.get("started_at"),
            code_dir=Path(st["code_dir"]),
            cid=cid,
        )

        # Case B: Circuit breaker already says STOP_* and conversation went idle
        if ev["should_stop"] and ((run_state == "RUN_STATE_IDLE" and not tx_info["has_running_task"]) or elapsed_h >= max_h):
            cb.write_done(
                scratch,
                sid,
                ev["verdict"],
                f"Supervisor auto-finalized after circuit breaker verdict {ev['verdict']}: {ev['reason']}",
            )
            st["status"] = "DONE"
            st["finished_at"] = now.isoformat(timespec="seconds")
            st["done_status"] = ev["verdict"]
            events.append({"event": "auto_finalized_stop", "sprint_id": sid, "verdict": ev["verdict"], "best_score": ev["best_score"]})
            continue

        # Case C: Wall-clock cap exceeded
        if elapsed_h >= max_h:
            cb.write_done(
                scratch,
                sid,
                "STOP_SUPERVISOR_TIMEOUT",
                f"Supervisor wall-clock cap ({elapsed_h:.2f}h >= {max_h:.2f}h). Champion preserved at S={ev['best_score']:.2f}.",
            )
            st["status"] = "DONE"
            st["finished_at"] = now.isoformat(timespec="seconds")
            st["done_status"] = "STOP_SUPERVISOR_TIMEOUT"
            events.append({"event": "supervisor_timeout", "sprint_id": sid, "elapsed_h": round(elapsed_h, 2), "best_score": ev["best_score"]})
            continue

        # Case D: Unexpected IDLE / quota drop / stall -> auto model swap & checkpoint resume
        launch_age_min = _last_activity_age_min(Path("__nonexistent__"), st.get("last_launch_at"))
        is_quota_drop = bool(tx_info.get("quota_error")) and run_state == "RUN_STATE_IDLE" and launch_age_min >= 1.0
        is_unexpected_idle = (
            run_state == "RUN_STATE_IDLE"
            and (not tx_info["has_running_task"] or tx_info.get("awaiting_model_reply", False))
            and launch_age_min >= IDLE_SWAP_MINUTES
            and idle_age_min >= IDLE_SWAP_MINUTES
        )
        is_stalled = (idle_age_min >= STALL_MINUTES and launch_age_min >= STALL_MINUTES)

        if is_quota_drop or is_unexpected_idle or is_stalled:
            spec = _spec_by_id(sid)
            prev_model = st["current_model"] or ""
            if prev_model.startswith("claude-"):
                state["claude_fail_events"] = int(state.get("claude_fail_events", 0)) + 1
                if state["claude_fail_events"] >= 2 or is_quota_drop:
                    state["claude_quota_exhausted"] = True

            chain = _model_chain_for(spec, state)
            if st["swap_count"] < MAX_MODEL_SWAPS_PER_SPRINT:
                st["swap_count"] += 1
                if state.get("claude_quota_exhausted") and "gemini-4-neon-xhigh" in chain and prev_model.startswith("claude-"):
                    next_idx = chain.index("gemini-4-neon-xhigh")
                else:
                    next_idx = (st["model_idx"] + 1) % len(chain)
                st["model_idx"] = next_idx
                reason = (
                    f"runState={run_state}, idle_age={idle_age_min:.1f}m, quota_drop={is_quota_drop}, "
                    f"swapped {prev_model} -> {chain[next_idx]}"
                )
                if not dry_run:
                    lres = _launch_sprint(state, sid, is_resume=True, resume_note=reason)
                    events.append({"event": "model_swap_resume", "sprint_id": sid, "reason": reason, "launch": lres})
                else:
                    events.append({"event": "would_swap", "sprint_id": sid, "reason": reason})
            else:
                cb.write_done(
                    scratch,
                    sid,
                    "STOP_MAX_SWAPS_EXCEEDED",
                    f"Exhausted {MAX_MODEL_SWAPS_PER_SPRINT} model swaps. Preserved champion S={ev['best_score']:.2f}.",
                )
                st["status"] = "DONE"
                st["finished_at"] = now.isoformat(timespec="seconds")
                st["done_status"] = "STOP_MAX_SWAPS_EXCEEDED"
                events.append({"event": "max_swaps_done", "sprint_id": sid, "best_score": ev["best_score"]})

    # 2. Refill freed Wave-A rolling slots (max 4 total, max 1 GPU)
    wave_a_ids = [s["id"] for s in WAVE_A_SPECS]
    active_a = [state["sprints"][sid] for sid in wave_a_ids if state["sprints"][sid]["status"] == "RUNNING"]
    active_gpu = sum(1 for st in active_a if st["lane"] == "gpu")
    queued_a = [sid for sid in wave_a_ids if state["sprints"][sid]["status"] == "QUEUED"]

    while len(active_a) < MAX_TOTAL_ACTIVE and queued_a:
        picked = None
        for qid in queued_a:
            lane = state["sprints"][qid]["lane"]
            if lane == "gpu" and active_gpu >= MAX_GPU_ACTIVE:
                continue
            picked = qid
            break
        if picked is None:
            break
        queued_a.remove(picked)
        if not dry_run:
            lres = _launch_sprint(state, picked, is_resume=False)
            events.append({"event": "launched_wave_a", **lres})
            if lres.get("ok"):
                st = state["sprints"][picked]
                active_a.append(st)
                if st["lane"] == "gpu":
                    active_gpu += 1
        else:
            events.append({"event": "would_launch_wave_a", "sprint_id": picked})
            break

    # 3. Auto-trigger Wave B (Sequential Single-Writer Integration) once ALL 6 Wave-A sprints are DONE
    wave_a_all_done = all(state["sprints"][sid]["status"] in ("DONE", "FAILED_LAUNCH") for sid in wave_a_ids)
    int_id = INTEGRATION_SPEC["id"]
    int_st = state["sprints"][int_id]
    if wave_a_all_done and int_st["status"] == "QUEUED":
        if not dry_run:
            lres = _launch_sprint(state, int_id, is_resume=False)
            state["integration_triggered"] = True
            events.append({"event": "launched_wave_b_integration", **lres})
        else:
            events.append({"event": "would_launch_wave_b_integration", "sprint_id": int_id})

    all_done = all(st["status"] in ("DONE", "FAILED_LAUNCH") for st in state["sprints"].values())
    _save_state(state)

    return {
        "updated_at": state["updated_at"],
        "claude_quota_exhausted": state.get("claude_quota_exhausted", False),
        "wave_a_done": sum(1 for sid in wave_a_ids if state["sprints"][sid]["status"] == "DONE"),
        "wave_a_total": len(wave_a_ids),
        "active_total": sum(1 for st in state["sprints"].values() if st["status"] == "RUNNING"),
        "integration_status": int_st["status"],
        "all_done": all_done,
        "events": events,
        "board": [
            {
                "id": st["id"],
                "wave": st["wave"],
                "lane": st["lane"],
                "status": st["status"],
                "model": st["current_model"],
                "best_score": st["best_score"],
                "verdict": st["last_verdict"],
                "swaps": st["swap_count"],
                "cid": (st["conversation_id"] or "")[:8],
            }
            for st in state["sprints"].values()
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="ForgeBlitz Stage 1 Rolling Multi-Model Dispatcher")
    ap.add_argument("cmd", choices=["tick", "status", "scaffold", "force-gemini"])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.cmd == "scaffold":
        for spec in ALL_SPECS:
            d = Path(spec["code_dir"])
            d.mkdir(parents=True, exist_ok=True)
            init_f = d / "__init__.py"
            if not init_f.exists():
                init_f.write_text(f'"""Isolated ForgeBlitz sandbox: {spec["id"]}."""\n', encoding="utf-8")
        print(json.dumps({"scaffolded": [s["id"] for s in ALL_SPECS]}, indent=2))
        return 0

    if args.cmd == "force-gemini":
        st = _load_state()
        st["claude_quota_exhausted"] = True
        _save_state(st)
        print(json.dumps({"claude_quota_exhausted": True}))
        return 0

    if args.cmd == "status":
        st = _load_state()
        print(json.dumps(st, indent=2))
        return 0

    res = tick(dry_run=args.dry_run)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
