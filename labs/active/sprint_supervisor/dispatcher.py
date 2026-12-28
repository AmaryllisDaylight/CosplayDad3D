#!/usr/bin/env python3
"""
Rolling 4-Slot Multi-Model Sprint Dispatcher (`dispatcher.py`)
==============================================================
Orchestrates the 8 isolated CosplayDad3D R&D tool-building sprints via the
local Antigravity `ConversationService` API with:
  - Rolling 4-slot concurrency (max 2 GPU/Vision + up to 4 CPU/Slicer, total <= 4)
  - Dual quota pools:
      * Claude pool primary: `claude-opus-5-5-high` -> `claude-sonnet-5-5-high` -> `gemini-4-neon-xhigh`
      * Gemini pool primary: `gemini-4-neon-xhigh`  -> `gemini-4-carbon-high`   -> `claude-opus-5-5-high`
  - Automatic model swap & checkpoint resume if a conversation drops idle without DONE.json
  - Machine-enforced diminishing-returns watchdog via `circuit_breaker.py`
  - Strict zero-collision sandboxing (`labs/active/sprint_XX_*/` + `_local_blitz_staging/sprint_XX_*/`)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

WS_ROOT = Path(r"c:\P\CosplayDad3D")
STAGING_ROOT = WS_ROOT / "_local_blitz_staging"
SUPERVISOR_DIR = STAGING_ROOT / "sprint_supervisor"
STATE_PATH = SUPERVISOR_DIR / "state.json"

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
MAX_GPU_ACTIVE = 2
MAX_MODEL_SWAPS_PER_SPRINT = 4
STALL_MINUTES = 35.0
HARD_WALL_GRACE_HOURS = 0.25


SHARED_RULES_BLOCK = r"""
=== MANDATORY PARALLEL SPRINT ISOLATION & SAFETY RULES ===
You are one of 4 parallel autonomous R&D tool builders running simultaneously in `c:\P\CosplayDad3D`.
1. STRICT FILE FENCE — You may ONLY create/edit files inside:
   - Code & tests: `{code_dir}`
   - Scratch outputs, STLs, .3mfs, renders, logs, ledger: `{scratch_dir}`
2. FORBIDDEN EDITS — NEVER edit or touch:
   - Anything inside `cosplaydad/` (your winning module will be promoted in the final Integration pass)
   - `labs/active/README.md`, `tests/`, `pwa_public/`, `AGENTS.md`
   - Google Drive (`G:\My Drive\!cosplaydad3d\`) — treat Google Drive as 100% READ-ONLY! Never modify or write any file on Drive. Never touch `MW_XXAL` STLs.
   - NEVER run `git commit`, `git add`, `git push`, `cd3d sync`, or edit `SHARED_STATE.md` / `INBOX_FOR_MUSE.md` / `INBOX_FOR_ANTIGRAVITY.md`.
3. STUDIO CONVENTIONS:
   - Reuse existing SDK helpers (`cosplaydad.cad.gpu_lock.acquire_blender_gpu_lock`, `cosplaydad.cad.bambu_slice_qa.acquire_bambu_cli_lock`, `cosplaydad.cad.pack_3mf`, `cosplaydad.cad.plate_audit`, `cosplaydad.cad.render`, `cosplaydad.cad.stl_io`, `cosplaydad.cad.maker_mark`).
   - Foundry Maker's Mark is ALWAYS full `COSPLAY / DAD 3D` (>= 20 mm), NEVER retired `CD3D`.
   - MakerWorld Exclusive = OFF always; standard Bambu presets only (`0.20mm Standard @BBL P2S`, `0.20mm Standard @BBL A1M`); VelvetCaliper strictly firewalled.
   - Whenever you invoke Blender OPTIX, ALWAYS wrap it with `acquire_blender_gpu_lock()`. Whenever you invoke `bambu-studio.exe`, ALWAYS use `bambu_slice_qa` (which holds `cd3d_bambu_cli.lock`).
4. MACHINE-ENFORCED DIMINISHING-RETURNS CIRCUIT BREAKER (MANDATORY!):
   - At sprint start, run:
     `python labs/active/sprint_supervisor/circuit_breaker.py init --dir "{scratch_dir}" --id "{sprint_id}" --target 90 --max-rounds 8 --max-hours 2.5`
   - Call `circuit_breaker.heartbeat(Path(r"{scratch_dir}"), stage, msg)` during long operations so the watchdog knows you are alive.
   - After EVERY round (`R0`, `R1`, `R2`, ...), measure your objective composite score `S` (0-100) + `floor_pass` (True ONLY if sprint `pytest` passes with 0 failures AND all floor gates pass) and record it via `circuit_breaker.record_round(...)` (saving champion snapshots via `champion_files=[...]`).
   - OBEY THE VERDICT IMMEDIATELY:
     * `CONTINUE`: Execute next targeted engineering improvement.
     * `PIVOT_REQUIRED`: You MUST make 1 genuine architectural/algorithmic pivot (`is_pivot=True`) — NOT a small parameter tweak!
     * ANY `STOP_*` (`STOP_CONVERGED`, `STOP_DIMINISHING_RETURNS`, `STOP_THRASH`, `STOP_EARLY_BLOCKED`, `STOP_BUDGET_CAP`):
       1. Restore/verify your best saved champion code in `{code_dir}` so the final code on disk IS your peak champion.
       2. Run `pytest "{code_dir}" -v` and confirm passing count.
       3. Write `{code_dir}\REPORT.md` (architecture, score trajectory R0..Rn, why stopped, exact graduation instructions for `cosplaydad/`).
       4. Call `circuit_breaker.write_done(Path(r"{scratch_dir}"), "{sprint_id}", status=verdict, summary=..., owned_files=[...], tests_passed=..., tests_failed=...)` so `DONE.json` is written!
       5. STOP IMMEDIATELY after writing `DONE.json` so the rolling supervisor can launch the next queued sprint.
""".strip()


SPRINT_SPECS: List[Dict[str, Any]] = [
    {
        "id": "sprint_01_printcraft",
        "title": "Sprint 01 [Opus]: PrintCraft Slicer-in-the-Loop Auto-Split & Dual-Printer Compiler",
        "lane": "cpu",
        "pool": "claude",
        "code_dir": str(WS_ROOT / "labs" / "active" / "sprint_01_printcraft"),
        "scratch_dir": str(STAGING_ROOT / "sprint_01_printcraft"),
        "mission": r"""
MISSION: Build `printcraft_optimizer.py` — a real Slicer-in-the-Loop Auto-Split, Orientation & Dual-Printer (Bambu P2S 256mm + A1 Mini 180mm) `.3mf` Compiler that turns raw/monolithic STLs into verified, zero-floating-region, low-support, standard-preset multi-plate `.3mf` kits.

EXISTING SDK TO BUILD ON (read first):
- `cosplaydad/cad/parts/print_assembly.py` (`auto_split_at_collar_seams`, `lego_hidden_dovetail_hex_key`, `lego_spine_rod_bore`, `apply_foundry_mark_to_flat_face`)
- `cosplaydad/cad/bambu_slice_qa.py` (`audit_3mf_bambu_warnings`, `ensure_bambu_zero_floating_regions`, `acquire_bambu_cli_lock`)
- `cosplaydad/cad/pack_3mf.py` & `cosplaydad/cad/plate_audit.py`

REAL READ-ONLY BENCHMARK SUITE (on Drive — NEVER modify originals):
1. Weapon monolith: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_10_Fantasy_Dagger\05_Final_STL_Under500k\MW10_Dragon_Wing_Fantasy_Dagger_Full_Ergonomic_mm.stl`
2. Chakram monolith: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_306_Aphelios_Spirit_Blossom_Chakram\05_Final_STL_Under500k\MW_306_00_Full_Chakram_Monolithic_Ref.stl`
3. Mask monolith: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_310_Genshin_Abyss_Mage_Mask\05_Final_STL_Under500k\01_Abyss_Mage_Mask_Adult_Wearable_mm.stl`
4. Terrain piece: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_501_Wilds_And_Trench_10pc_Scatter_Pack\05_Final_STL_Under500k\MW_501_S01_hollow_lightning_tree_stump.stl`
(Plus 2 synthetic stress meshes in pytest: a 340mm long tapered prop needing 2-plate P2S & 3-plate A1 Mini splits with hidden dovetails + spine bore, and an overhang-heavy bracket needing orientation optimization.)

WHAT TO BUILD INSIDE `{code_dir}`:
1. `gcode_telemetry.py`: Real Bambu Studio CLI `--slice` wrapper (using `acquire_bambu_cli_lock`) that extracts per-plate real telemetry from `result.json` + exported `.gcode` / `.gcode.3mf`: print time (min), filament grams, support filament grams & %, overhang/floating warning messages, first-layer contact area (mm^2), CG height & tip-over stability ratio, and plate bounding-box utilization.
2. `printcraft_optimizer.py`:
   - Candidate orientation generator (flattest stable convex-hull faces + principal axes + diagonal 45-deg XY bed fit for both 256mm P2S and 180mm A1 Mini including brim clearance).
   - Smart seam-splitter when a part exceeds build volume (scores candidate planes by minimizing seam perimeter, avoiding high-curvature relief zones, auto-injecting Goldilocks +0.30mm dovetail/hex alignment keys & optional rod bore, grounding Z=0, maintaining closed 2-manifold watertightness).
   - Closed-loop slicer-guided candidate ranking: actually slices top candidates in Bambu Studio CLI, penalizes floating warnings heavily, minimizes support % and print time while maximizing bed stability, and emits BOTH a verified P2S `.3mf` (`0.20mm Standard @BBL P2S`) and an A1 Mini `.3mf` (`0.20mm Standard @BBL A1M`) + JSON telemetry report.
3. `test_printcraft_optimizer.py`: Fast deterministic unit tests + real Bambu slicer integration test (on synthetic + benchmark subset).

OBJECTIVE COMPOSITE SCORE `S` (0-100) FOR CIRCUIT BREAKER:
- Hard Floor Gates (`floor_pass=True` required): `pytest "{code_dir}"` 100% green AND every output STL watertight (`0` open/nonmanifold edges, `1` island per part) AND every `.3mf` passes `plate_audit.audit_3mf(..., render_3d=False)`.
- `S = 35 * (zero_warning_pass_rate) + 25 * (dual_printer_p2s_and_a1m_fit_rate) + 20 * (mean_support_reduction_score) + 10 * (mean_bed_stability_score) + 10 * (seam_quality_and_key_clearance_score)`
  where each component is computed programmatically by running your benchmark harness script `benchmark_printcraft.py` on the real benchmarks!

ITERATION PLAN:
- `R0`: Working baseline pipeline + benchmark harness + tests. Measure real `S` on all 4 real benchmarks + 2 synthetic stress meshes.
- `R1..R7`: Inspect actual failure modes / slicer warnings / high support ratios / A1 Mini overflows from `R0`, fix the #1 bottleneck per round (e.g., convex-hull face orientation search, adaptive drop-bed micro-flat, diagonal 45-deg bed packing, curvature-avoiding split plane search, zero-floating-region auto-closure integration), re-benchmark, record in `circuit_breaker.py`, obey verdict until `STOP_*`!
""",
    },
    {
        "id": "sprint_02_kinematic_stress",
        "title": "Sprint 02 [Opus]: Anisotropic FDM Stress, 0-100% Kinematic Sweep & Mech LEGO SDK",
        "lane": "cpu",
        "pool": "claude",
        "code_dir": str(WS_ROOT / "labs" / "active" / "sprint_02_kinematic_stress"),
        "scratch_dir": str(STAGING_ROOT / "sprint_02_kinematic_stress"),
        "mission": r"""
MISSION: Build two tightly integrated engineering modules inside `{code_dir}`:
1. `kinematic_stress_lab.py` — Anisotropic FDM Structural & 0–100% Kinematic Range-of-Motion Verification Engine.
2. `mech_lego.py` — Battle-tested, self-iterated Cosplay & MakerWorld Mechanical LEGO Primitives SDK + 15-minute P2S tolerance calibration coupon generator.

EXISTING SDK TO BUILD ON (read first):
- `cosplaydad/cad/parts/mechanisms.py`
- `cosplaydad/cad/long_prop_audit.py`
- `cosplaydad/cad/parts/foldforge_kinematics.py`
- `cosplaydad/cad/bambu_slice_qa.py` & `cosplaydad/cad/stl_io.py`

REAL READ-ONLY BENCHMARK PROPS (on Drive — NEVER modify originals):
1. Hinged foldable ruin: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_500_Foldable_Gothic_Two_Storey_Ruin\05_Final_STL_Under500k\MW_500_foldable_ruin_hinged_walls.stl`
2. Dragon dagger (cantilever tang/blade check): `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_10_Fantasy_Dagger\05_Final_STL_Under500k\MW10_Dragon_Wing_Fantasy_Dagger_Full_Ergonomic_mm.stl`
3. Multi-part pistol `.3mf`: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol\06_Bambu_3MF_Profile\MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol.3mf`
4. Dice tower `.3mf`: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_242_ZeroSupport_Scrollwork_Dice_Tower_And_Tray\06_Bambu_3MF_Profile\MW_242_ZeroSupport_Scrollwork_Dice_Tower_And_Tray_Plate.3mf`

WHAT TO BUILD INSIDE `{code_dir}`:
1. `kinematic_stress_lab.py`:
   - **Kinematic Travel-Envelope Sweeper:** Takes a list of `manifold3d` sub-bodies + joint motion functions `pose(t)` for `t in [0.0, 1.0]` (21+ sampled poses), computes BOTH exact boolean interference volume (must be 0.0 mm^3) AND exact 3D minimum surface-to-surface clearance curve `d_min(t)` using KD-tree / BVH sampling. Flags **FUSE_RISK** (`d_min < 0.22 mm`), **GOLDILOCKS** (`0.25–0.45 mm`), and **SLOP_RISK** (`d_min > 0.65 mm`) with exact worst-pose coordinates!
   - **Anisotropic FDM Beam/Cantilever Cross-Section Stress Solver:** Slices any prop along its principal load axis every `2 mm`, computes exact 2D polygon area `A(s)`, section modulus `I_xx(s), I_yy(s), Z_min(s)`, distinguishes XY-printed fibers (~50 MPa PLA yield) vs **Z-layer interlayer shear/tension (~18 MPa)** based on print orientation, models realistic cosplay swing / con-bump loads (e.g., 15 N tip load + self-weight gravity moment), computes exact Safety Factor profile `SF(s)`, locates the #1 weakest Z-layer shear neck, and suggests/auto-applies reinforcement (gusset / internal dowel bore / re-orientation)!
2. `mech_lego.py` — 6 parameterized, zero-support, watertight, kinematically verified MakerWorld/Cosplay primitives:
   - `pip_barrel_hinge` (print-in-place self-supporting 45-deg teardrop pin)
   - `cam_lock_staff_coupler` (quarter-turn twist-lock coupler with positive detent for cosplay staffs)
   - `hidden_armor_clasp` (low-profile quick-release cosplay buckle for 1" webbing)
   - `bayonet_led_pod_lock` (quarter-turn LED/battery bay lock with retention nub)
   - `compliant_detent_clicker` (PLA flex-beam tactile clicker with calibrated bending strain < 2.0% so PLA never creeps/snaps!)
   - `wig_safe_hair_clip_mount` (curved wig-pin / alligator-clip / comb universal cosplay mount)
   - PLUS `build_tolerance_calibration_coupon(out_stl)` — a compact 15-min P2S coupon testing 0.15 / 0.20 / 0.25 / 0.30 / 0.35 / 0.40 mm clearances + debossed `COSPLAY / DAD 3D` shield mark.
3. `benchmark_kinematic_stress.py` & `test_kinematic_stress_lab.py`: Runs full kinematic sweep + anisotropic stress audit + real Bambu CLI zero-floating-region slicer check on all 6 LEGO primitives + coupon + the 4 Drive benchmarks!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates: `pytest "{code_dir}"` 100% green AND all 6 primitives + coupon watertight (`0/0/1` or exact expected PIP body count) AND 0 boolean collisions across all 21 poses.
- `S = 30 * (primitives_goldilocks_clearance_rate) + 25 * (primitives_bambu_zero_warning_rate) + 25 * (structural_sf_pass_rate_ge_2_5) + 10 * (compliant_strain_under_2pct_score) + 10 * (real_drive_prop_audit_coverage)`

ITERATE `R0..R7` using `circuit_breaker.py` until `STOP_*`! Every round, fix the worst failing clearance, strain hotspot, slicer floating region, or Z-layer safety neck until all 6 primitives + analyzer are bulletproof!
""",
    },
    {
        "id": "sprint_03_exploded_reels",
        "title": "Sprint 03 [Gemini]: Auto-Exploded Diagrams, Wearable Cover v2 & Fast-Hook Reel Studio",
        "lane": "gpu",
        "pool": "gemini",
        "code_dir": str(WS_ROOT / "labs" / "active" / "sprint_03_exploded_reels"),
        "scratch_dir": str(STAGING_ROOT / "sprint_03_exploded_reels"),
        "mission": r"""
MISSION: Build two high-converting MakerWorld / Reddit / Instagram visual engines inside `{code_dir}` (with YOU as Gemini multimodal blind visual critic grading actual rendered PNGs/frames via `read_file` after each round!):
1. `exploded_reel_studio.py` — Auto-Exploded Isometric Assembly Diagram + Cutaway + 8-Second Fast-Hook MP4 Reel Generator (for `r/BambuLab` + Instagram Reels).
2. `wearable_cover_v2.py` — Kevin's locked **Wearable Cover v2** compositor (matte-grey ghost mannequin wearing the **color-rendered 3D STL at true scale/placement** in the background + big sharp **real print photo** at 75–85% frame height in the foreground + automated 120px thumbnail legibility & NSFW/misread check!).

EXISTING SDK TO BUILD ON (read first):
- `cosplaydad/media/cover_style_engine.py`
- `cosplaydad/cad/render.py` & `cosplaydad/cad/gpu_lock.py` (ALWAYS hold `acquire_blender_gpu_lock()` around every Blender call!)
- `cosplaydad/cad/sheets.py`

REAL READ-ONLY BENCHMARK ASSETS (on Drive & workspace — NEVER modify originals):
1. Multi-part prop `.3mf` #1: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol\06_Bambu_3MF_Profile\MW_307_Miss_Fortune_Broken_Covenant_Prestige_Pistol.3mf`
2. Multi-part prop `.3mf` #2: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_60_Flinns_Lantern_XL_19in\06_Bambu_3MF_Profile\MW_60_Flinns_Lantern_XL_19in_3Plate_Kit.3mf`
3. Wearable Cover v2 Benchmark A (Mask):
   - STL: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\05_Final_STL_Under500k\01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl`
   - Real Photo: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\07_Real_Print_Photos\01_EmberStage_HERO_0deg_painted_sculpted_3_4_4x3_2400x1800.jpg`
   - Mannequin: `c:\P\CosplayDad3D\assets\mannequins\Adult_Cosplay_Head_Mannequin_mm.stl`
4. Wearable Cover v2 Benchmark B (Bracer):
   - Real Photo: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_48AL_Elven_WorldTree_Yggdrasil_Runic_Bracer\07_Real_Print_Photos\01_EmberStage_HERO_Painted_0deg_tile14_4x3_2400x1800.jpg`
   - Mannequin: `c:\P\CosplayDad3D\assets\mannequins\Adult_Male_5ft9_195lb_Forearm_Right_mm.stl`

WHAT TO BUILD INSIDE `{code_dir}`:
1. `exploded_reel_studio.py`:
   - Extracts all distinct mesh parts from any multi-part `.3mf` or folder of STLs, computes centroid vectors / dominant assembly axis, and smoothly explodes parts apart with zero visual overlap + optional axial alignment dashed guide lines!
   - Renders clean 3/4 isometric studio Blender PNGs (`2400x1800` Web 4:3 + `1080x1920` 9:16 Reel) with numbered callout badges, part-count / BOM legend strip, and `"3D CAD PREVIEW"` badge (required by `cd3d audit`).
   - Renders a fast-hook **6–8 second 1080×1920 30fps MP4 Reel** (via headless Blender EEVEE/Cycles keyframes + `ffmpeg`): Second 0–1.5 = hero assembled prop punch-in ("FREE ON MAKERWORLD"), Second 1.5–5.5 = smooth exploded-view pull-apart & turntable sweep, Second 5.5–7.5 = snap-back assembly + `@CosplayDad3D` end-card!
2. `wearable_cover_v2.py`:
   - Renders the matte-grey neutral mannequin (head / forearm / shoulder) wearing the actual colored 3D STL at true anatomical placement in Blender (subtle, darkened, 18–25% contrast background context, zero uncanny face detail).
   - Composites the cutout sharp REAL print photo in the foreground at **75–85% frame height**, offset cleanly so the worn placement on the mannequin remains visible, producing both **Web 4:3 (`2400×1800`)** and **App 3:4 (`1800×2400`)** + a **`120px` thumbnail contact sheet**!
   - Includes automated computer-vision framing verification (hero height % in [75, 85], zero edge clipping, contrast SNR, title-box clearance) PLUS a structured visual-inspection checklist (readability at 120px, zero NSFW/accidental silhouette misread, clear worn-context readability).
3. `test_exploded_reel_studio.py` + `benchmark_visual_studio.py`: Verifies geometry extraction, explosion non-overlap, MP4 creation via `ffprobe`, Web/App dimensions, hero height 75–85% check, and 120px proof sheet generation.

VISUAL CRITIC LOOP & COMPOSITE SCORE `S` (0-100):
- After each round, inspect your compact rendered proof sheet (NOT dozens of raw photos — compose ONE compact `<=1600px` 2x2 contact sheet per round and inspect it with `read_file`!).
- Hard Floor Gates: `pytest "{code_dir}"` 100% green, valid MP4 verified by `ffprobe`, Web `2400x1800` + App `1800x2400` exact sizes, hero height 75–85% verified programmatically, `0` edge clipping.
- `S = 30 * (automated_framing_and_clearance_score) + 25 * (exploded_separation_and_callout_clarity) + 25 * (wearable_v2_context_and_120px_legibility) + 20 * (reel_motion_pacing_and_visual_polish)`
- Be brutally honest in visual grading (penalize overlapping labels, dim lighting, awkward mannequin angle, cropped horns/bracer, unreadable 120px text). Record every round in `circuit_breaker.py` and obey `STOP_*`!
""",
    },
    {
        "id": "sprint_04_surface_craft",
        "title": "Sprint 04 [Gemini]: FDM-Survival Surface Craft & No-AMS Paint-Groove / Snap-Inlay Lab",
        "lane": "gpu",
        "pool": "gemini",
        "code_dir": str(WS_ROOT / "labs" / "active" / "sprint_04_surface_craft"),
        "scratch_dir": str(STAGING_ROOT / "sprint_04_surface_craft"),
        "mission": r"""
MISSION: Build two high-craft procedural 3D detail engines inside `{code_dir}` tuned specifically so every ridge/groove survives a **0.4 mm FDM nozzle** cleanly (never melted AI clay) and looks crisp when dry-brushed or printed No-AMS multi-color:
1. `surface_craft_v2.py` — 6 reusable, FDM-calibrated procedural surface-craft modifiers (`gothic_ashlar_weathered`, `forged_battle_steel`, `stitched_cosplay_leather`, `carved_wood_grain`, `runic_filigree_inlay`, `layered_fabric_drape`) built over `manifold3d` / OpenVDB / SDF displacement with automated 0.4mm nozzle feature-survival verification.
2. `paint_groove_inlay.py` — Automatic **Carved Paint-Groove** (`0.55–0.75 mm` capillary V-grooves along region boundaries for effortless hand-painting) AND **No-AMS Tolerance-Compensated Snap-Inlay Splitter** (`+0.25 mm` XY clearance separate color-insert STLs + matching recessed carrier pockets).

EXISTING SDK TO BUILD ON (read first):
- `cosplaydad/cad/parts/openvdb_stone_sculpt.py`
- `cosplaydad/cad/parts/industrial_surface_craft.py`
- `cosplaydad/cad/parts/gothic_stone_craft.py`
- `cosplaydad/cad/bambu_slice_qa.py` & `cosplaydad/cad/gpu_lock.py` & `cosplaydad/cad/render.py`

BENCHMARK SPECIMENS:
- Real terrain mesh (read-only): `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_500_Foldable_Gothic_Two_Storey_Ruin\05_Final_STL_Under500k\MW_500_balcony_floor_dropin.stl`
- Real mask mesh (read-only): `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_310_Genshin_Abyss_Mage_Mask\05_Final_STL_Under500k\01_Abyss_Mage_Mask_Adult_Wearable_mm.stl`
- Plus standardized **60×60×12 mm FDM Craft Benchmark Tiles** (both flat & curved armor-plate substrates) + a 3-color heraldic cosplay brooch/crest benchmark for Paint-Groove vs. No-AMS Snap-Inlay!

WHAT TO BUILD INSIDE `{code_dir}`:
1. `surface_craft_v2.py`:
   - 6 clean parametric modifiers that accept any watertight `manifold3d.Manifold` (or substrate spec) and return a watertight (`0/0/1`) sculpted `Manifold` with **guaranteed FDM survival** (ridge widths >= 0.85 mm, groove depths 0.55–1.4 mm, zero cliff spikes, overhang angles <= 48 deg where printed vertically, flat Z=0 bed contact).
   - Built-in **FDM Survival Metric Analyzer**: checks curvature cliff-spike %, overhang > 50 deg area %, real Bambu Studio CLI zero-floating-region pass, and 0.4 mm morphological open/close survival % (simulating 0.4 mm nozzle convolution!).
2. `paint_groove_inlay.py`:
   - Given a 3D mesh + 2D region mask/SVG/polygon map:
     * Mode A (`carve_paint_grooves`): carves clean, uniform 45-deg V-grooves (`0.60 mm` wide × `0.65 mm` deep) right along region seams so brush paint stops cleanly in the capillary line.
     * Mode B (`split_no_ams_inlays`): splits each color region into a raised snap-in/glue-in insert with exact Goldilocks `+0.25 mm` XY clearance + chamfered lead-in + recessed pocket in the base body so zero AMS poop is wasted!
3. **Visual Proof & Dry-Brush Shader Bench** (`benchmark_surface_craft.py`):
   - Using headless Blender (`acquire_blender_gpu_lock()`), renders ONE compact `1600px` 3×2 contact sheet per round showing **macro hero + 4× raking-light close-up + simulated dry-brush/dark-wash curvature shader** so YOU (Gemini) inspect the sheet with `read_file` and ruthlessly grade crispness, realism, and craft quality!
4. `test_surface_craft_v2.py`: Comprehensive watertightness, overhang, 0.4mm survival, groove depth, and snap-inlay clearance + non-collision tests.

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates: `pytest "{code_dir}"` 100% green, all 6 sculpted tiles + paint-groove + snap-inlay parts watertight (`0/0`), zero Bambu floating-region warnings on benchmark tiles, snap-inlay XY clearance verified in `[0.20, 0.35] mm` with `0.0 mm^3` intersection.
- `S = 30 * (fdm_04mm_survival_and_overhang_score) + 25 * (bambu_zero_warning_and_watertight_rate) + 25 * (blind_raking_light_and_drybrush_craft_score) + 20 * (paint_groove_and_inlay_precision_score)`

ITERATE `R0..R7` via `circuit_breaker.py` — visibly elevate texture realism & crispness every round until `STOP_*`!
""",
    },
    {
        "id": "sprint_05_ready_plates",
        "title": "Sprint 05 [Opus]: Ready-Plates-First Parametric Factory (GrimDad + Utility Packs)",
        "lane": "cpu",
        "pool": "claude",
        "code_dir": str(WS_ROOT / "labs" / "active" / "sprint_05_ready_plates"),
        "scratch_dir": str(STAGING_ROOT / "sprint_05_ready_plates"),
        "mission": r"""
MISSION: Build `ready_plate_factory.py` — a general "Ready-Plates-First" Parametric-to-Multi-Plate `.3mf` Compiler that turns OpenSCAD / Python utility generators (GrimDad tabletop bases, trays, converters, objectives, cosplay strap hardware) into **1-click ready-to-print dense plate packs** for BOTH **Bambu P2S (256mm)** AND **A1 Mini (180mm)** — plus an auto-generated **Visual Plate-Index Cheat Sheet PNG**!

CONTEXT: MakerWorld research proved pre-filled ready-to-print size plates beat Customizer-only listings by 100x in downloads (12.9k–17.1k vs 11 downloads). This factory automates building dense multi-plate profiles + visual plate maps for ANY parametric kit!

EXISTING ASSETS & SDK TO BUILD ON (read-only on Drive):
- `G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite\01_Universal_Miniature_Bases\01_universal_miniature_bases2026.scad`
- `G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite\02_Parametric_Movement_Trays\02_parametric_movement_trays.scad`
- `G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite\03_Base_Size_Converters\03_base_size_converters.scad`
- `cosplaydad/cad/pack_3mf.py`, `cosplaydad/cad/plate_audit.py`, `cosplaydad/cad/bambu_slice_qa.py`, `cosplaydad/config.py` (OpenSCAD path!)

WHAT TO BUILD INSIDE `{code_dir}`:
1. `ready_plate_factory.py`:
   - Supports BOTH **OpenSCAD `.scad` parameter matrices** (compiled cleanly via `openscad.exe`) AND **Python `manifold3d` callable generators** (e.g., cosplay 1"/1.5" strap buckles, objective rings, token trays).
   - **Smart Dense Hex/Grid Plate Packer:** Automatically computes the maximum safe copy count per plate for any size SKU on BOTH **P2S (`256×256`, 6mm margin, 3mm inter-part gap)** AND **A1 Mini (`180×180`)**, filling each plate to high density (~65–82% useful coverage) with clean human-readable plate names (e.g. `Plate 01 — 20x 25mm Round Bases`, `Plate 02 — 16x 32mm Round Bases`, `Plate 03 — 9x 40mm Round Bases`, ...).
   - **Real Bambu Studio Slicer Verification (`acquire_bambu_cli_lock`):** Slices every generated multi-plate `.3mf`, verifies `0` floating-region warnings, extracts exact per-plate print time (min) & filament weight (g), and checks all `plate_audit.audit_3mf` rules (standard presets only, separate clickable `<object>` per part, zero collisions, bed bounds).
   - **Visual Plate-Index Cheat Sheet Generator (`PIL`):** Generates a crisp, high-contrast, dark-studio `2400×1800` Plate Selector Graphic showing every plate's thumbnail layout, SKU count, diameter/dimensions, exact slicer grams, and exact print time — ready to drop straight into MakerWorld galleries!
2. Built-in presets in `presets.py`:
   - `GRIMDAD_ROUND_BASES` (25 / 28.5 / 32 / 40 / 50 / 60 / 80 / 100 mm rounds — compiled from your real `01_universal_miniature_bases2026.scad`!)
   - `GRIMDAD_CONVERTER_RINGS` (25→28.5, 25→32, 32→40, 40→50 mm — from `03_base_size_converters.scad`!)
   - `COSPLAY_STRAP_HARDWARE` (Python `manifold3d` 20mm / 25mm / 38mm triglides, D-rings & quick-release buckles with `COSPLAY / DAD 3D` shield mark!)
3. `benchmark_ready_plates.py` & `test_ready_plate_factory.py`: Runs full compilation + packing + Bambu CLI verification + visual cheat-sheet generation on all 3 suites for BOTH P2S and A1 Mini!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates: `pytest "{code_dir}"` 100% green, all generated `.3mf` files pass `plate_audit.audit_3mf(..., render_3d=False)` AND Bambu CLI `0` warnings, zero inter-part overlaps, 100% standard Bambu presets (`0.20mm Standard @BBL P2S` / `@BBL A1M`).
- `S = 30 * (slicer_zero_warning_pass_rate) + 25 * (dual_p2s_and_a1m_plate_completeness) + 25 * (mean_plate_packing_efficiency_score) + 20 * (plate_index_graphic_and_bom_accuracy_score)`

ITERATE `R0..R7` via `circuit_breaker.py` (e.g., upgrade grid packing → hex/row-staggered packing for circular bases, add automatic OpenSCAD cache + parallel compile, enrich plate-index visual typography & GrimDad styling, add per-plate print-time balancing) until `STOP_*`!
""",
    },
    {
        "id": "sprint_06_cyberbrick_conduit",
        "title": "Sprint 06 [Opus]: CyberBrick & EmberCore Mechatronics + Virtual-Ball Wire-Conduit Router",
        "lane": "cpu",
        "pool": "claude",
        "code_dir": str(WS_ROOT / "labs" / "active" / "sprint_06_cyberbrick_conduit"),
        "scratch_dir": str(STAGING_ROOT / "sprint_06_cyberbrick_conduit"),
        "mission": r"""
MISSION: Build `mechatronics_router.py` — a verified CyberBrick (`CB_##`) & EmberCore (`ESP32`/LED) Mechatronics CAD Co-Design & **Virtual-Ball Wire-Conduit Routing Engine** inside `{code_dir}` so motorized/illuminated cosplay props and CyberBrick builds print cleanly with zero pinched wires, exact module clearances, and auto-generated control/wiring documentation!

EXISTING ASSETS TO READ FIRST (read-only on Drive + repo):
- `labs/active/cyberbrick/README.md` and `labs/active/cyberbrick/shared/`
- `G:\My Drive\!cosplaydad3d\12_CyberBrick_Projects\00_Reference_CAD_And_Docs\CyberBrick_Initiative_Brief_2026-12-22.md`
- `G:\My Drive\!cosplaydad3d\12_CyberBrick_Projects\00_Reference_CAD_And_Docs\official_devices.py` (and `official_leds.py`, `official_servos.py`)
- `cosplaydad/cad/parts/emberspark_pod.py` & `cosplaydad/cad/parts/print_assembly.py` (`lego_led_diffuser_bay`)

WHAT TO BUILD INSIDE `{code_dir}`:
1. `hardware_envelopes.py`: Exact parametric keep-out + service-insertion + plug-clearance `manifold3d` envelopes for:
   - **CyberBrick hardware:** Core receiver/transmitter boards (`XA003`, `XA004`, `XA005`), servos/motors (`PG001`, `PG002`, `PG003`), LED modules (`LA002`, `LA003`, `LA008`), power/switch/battery (`XA006`, `XA007`, `PC003`), slip ring — verified against the official docs on Drive!
   - **EmberCore hardware:** ESP32-C3/S3 dev board + USB-C port pass-through (`>= 13.5×8.5 mm` plug hood clearance), `18650` / `401520` LiPo bay, `WS2812B` strip channel, `MH001` Bambu LED lamp puck, tactile switch pocket, and true `1.64 mm` (4×0.41mm) concentric optical diffuser wall!
2. `conduit_router.py` — **3D Smooth Wire-Conduit Router + Virtual-Ball Passability Verifier**:
   - Routes C1-smooth spline/arc wire channels (`>= 6.0 mm` minimum centerline bend radius, customizable conduit diameter `4.5–10.0 mm`, teardrop roof profile for zero-support FDM printing!) between any list of terminal ports inside a host shell while avoiding keep-out zones and maintaining `>= 2.0 mm` minimum wall thickness to the outer shell!
   - **Virtual-Ball Sweep Verifier (Ground-Truth Physics Check!):** Sweeps a rigid sphere (representing a JST/Dupont/USB-C connector head of diameter `d_conn`) along the routed path inside the *actual boolean-differenced STL mesh* and proves `0.0 mm^3` wall intersection AND `>= 1.6 mm` remaining shell wall thickness everywhere!
3. `cyberbrick_docgen.py`:
   - Given a hardware manifest + port-mapping JSON, auto-generates:
     * Validated CyberBrick `.json` control config & starter MicroPython `boot.py` scaffold (enforcing Bambu's `<= 800 kB` unzipped / `<= 250 kB` zipped size gate!)
     * High-resolution visual **Control Layout & Wiring Diagram PNG** (`1920×1080`) showing module blocks, color-coded wire routes, battery/switch labels, and exact Maker's Supply BOM (`ZK006` / `ZK004` / `ZK003`).
4. `benchmark_mechatronics.py` & `test_mechatronics_router.py`: Builds 3 realistic end-to-end test rigs (a motorized CyberBrick cosplay lantern core, a 2-servo articulated cosplay prop pod, and an EmberCore ESP32 staff handle), carves all pockets + conduits, verifies 100% virtual-ball passability, 0% keep-out collision, 0 Bambu Studio floating-region warnings, and valid wiring diagram + MicroPython bundle!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates: `pytest "{code_dir}"` 100% green, all 3 benchmark enclosures watertight (`0/0/1`), `0.0 mm^3` keep-out overlap, `100%` virtual-ball connector passability, MicroPython bundle within Bambu byte limits.
- `S = 30 * (virtual_ball_passability_and_bend_radius_score) + 25 * (min_wall_thickness_and_watertight_score) + 25 * (bambu_slicer_zero_warning_rate) + 20 * (hardware_catalog_coverage_and_diagram_validation_score)`

ITERATE `R0..R7` via `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "sprint_07_wearable_ergo",
        "title": "Sprint 07 [Gemini]: Any-Sculpt-to-Wearable Ergonomics v2 & 9-Min Fit-Ring Engine",
        "lane": "gpu",
        "pool": "gemini",
        "code_dir": str(WS_ROOT / "labs" / "active" / "sprint_07_wearable_ergo"),
        "scratch_dir": str(STAGING_ROOT / "sprint_07_wearable_ergo"),
        "mission": r"""
MISSION: Build `wearable_ergo_v2.py` — an autonomous Cosplay Mask, Helmet & Articulated Armor Ergonomics Engine inside `{code_dir}` that takes raw cosplay wearable STLs, audits/solves real human fit against your 3D adult mannequins (including **sightline FOV**, **eyeglasses clearance**, **nose/chin breathing**, and **articulated limb flexion**), and automatically slices a **9-minute printable 5 mm Fit-Test Ring** for every wearable listing!

EXISTING SDK & MANNEQUINS TO BUILD ON (read first):
- `cosplaydad/cad/parts/wearable_armor.py` (`HeadClearanceField`, `ShoulderClearanceField`, `audit_wearable_fit`)
- `cosplaydad/forge/body_spec.py` & `cosplaydad/forge/fit_ring.py`
- `cosplaydad/cad/render.py`, `cosplaydad/cad/gpu_lock.py` (ALWAYS wrap Blender with `acquire_blender_gpu_lock()`), `cosplaydad/cad/bambu_slice_qa.py`
- Mannequins (`c:\P\CosplayDad3D\assets\mannequins\`):
  * `Adult_Cosplay_Head_Mannequin_mm.stl`
  * `Adult_Male_5ft9_195lb_Forearm_Right_mm.stl`
  * `Adult_Male_5ft9_195lb_Shoulder_Right_mm.stl`

REAL READ-ONLY WEARABLE BENCHMARKS (on Drive — NEVER modify originals):
1. Raw Tripo Dottore mask: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_62_Dottore_Mask\03_Tripo_Raw_90MB\6b7aa1b5-b5cb-47c5-b323-34c918e737f4.stl`
2. Finished Jester mask: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\05_Final_STL_Under500k\01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl`
3. Abyss Mage mask: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_310_Genshin_Abyss_Mage_Mask\05_Final_STL_Under500k\01_Abyss_Mage_Mask_Adult_Wearable_mm.stl`

WHAT TO BUILD INSIDE `{code_dir}`:
1. `mask_ergonomics.py`:
   - **Multi-Zone Anatomical Fit Auditor & Solver** against `Adult_Cosplay_Head_Mannequin_mm.stl` across S / M / L / XL head scales:
     * Checks `0.0 mm^3` mannequin collision + exact minimum clearance map by anatomical zone (brow, cheekbones, nose bridge, chin, ears, **eyeglasses frame keep-out box**!).
     * **Sightline FOV Raycaster:** Casts rays from both adult eye pupils across horizontal (`±65°`) and vertical (`+30°/-45°`) visual cones through the mask STL to compute exact binocular + peripheral unobstructed FOV %!
     * **Uniform Shell & Comfort-Rim Refitter:** Given a raw/solid mask sculpt (like raw Dottore!), auto-aligns to the head mannequin, hollows to uniform ergonomic wall thickness (`3.0–3.8 mm`, eliminating paper-thin spots < 1.8 mm and heavy solid forehead lumps), adds rolled comfort rim + breathable nose/mouth clearance + hidden strap bridges!
2. `articulated_lame_forge.py`:
   - Parametric **multi-lame articulated pauldron & elbow/knee cop** generator tested across **posed joint flexion angles (0°→110°)** verifying `0.0 mm^3` lame-to-lame or lame-to-limb pinch collision across the whole bend arc!
3. `universal_fit_ring.py`:
   - Auto-extracts a clean, watertight, flat-bottomed **5 mm tall anthropometric Fit-Test Ring** from ANY wearable STL (mask cheekbone/temple ring, bracer wrist & forearm rings, helmet brow ring) with embossed size tag (`M` / `L` / `XL`) + real Bambu Studio slicer check confirming `< 12 min` print time and `< 10 g` PLA!
4. **Cutaway Visual Critic Sheet (`benchmark_wearable_ergo.py`)**:
   - Renders ONE compact `1600px` 2×2 Blender cutaway sheet per round (sagittal nose/glasses cutaway, axial cheek/ear cutaway, FOV cone overlay, and articulated flexion sequence) so YOU (Gemini) visually inspect it with `read_file` and grade anatomical realism & comfort!
5. `test_wearable_ergo_v2.py`: Comprehensive tests for FOV raycaster, glasses clearance, mannequin zero-collision, lame flexion sweep, and Fit-Ring slicer time/weight gate.

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates: `pytest "{code_dir}"` 100% green, `0.0 mm^3` mannequin collision on refitted masks & articulated lames across all flexion angles, all output STLs watertight (`0/0`), Fit-Ring prints in `< 15 min` & `< 12 g` with `0` Bambu warnings.
- `S = 30 * (anatomical_zone_and_glasses_clearance_score) + 25 * (sightline_fov_and_shell_uniformity_score) + 25 * (articulated_flexion_and_fit_ring_score) + 20 * (gemini_cutaway_visual_ergo_score)`

ITERATE `R0..R7` via `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "sprint_08_audit_v2",
        "title": "Sprint 08 [Opus]: Cooper-Proof cd3d audit Regression & Rule-Hardening Engine",
        "lane": "cpu",
        "pool": "claude",
        "code_dir": str(WS_ROOT / "labs" / "active" / "sprint_08_audit_v2"),
        "scratch_dir": str(STAGING_ROOT / "sprint_08_audit_v2"),
        "mission": r"""
MISSION: Build `audit_rules_v2.py` — a Cooper-Proof Pre-Handoff Reality Audit v2 Plugin Suite + Live Read-Only Catalog Regression Sweeper inside `{code_dir}` that catches 100% of the subtle MakerWorld / GrimDad / VelvetCaliper failure modes Cooper has historically caught manually!

CONTEXT TO READ FIRST (read-only):
- `cosplaydad/publishing/reality_audit.py` (entire file — see what's already checked vs. gaps!)
- `G:\My Drive\!cosplaydad3d\10_Muse_social_media_tracking\CosplayDad3D_Lessons_Learned.md` (Section 2: every recurring mismatch Cooper caught!)
- `G:\My Drive\!cosplaydad3d\11_Muse_Antigravity_Exchange\GRIMDAD_BRAND_SHEET.md`
- `G:\My Drive\!cosplaydad3d\11_Muse_Antigravity_Exchange\DECISIONS.md`
- `G:\My Drive\!cosplaydad3d\catalog_master.json` (read-only live catalog for cross-link verification!)

SPECIFIC FAILURE MODES TO CATCH (with ZERO false positives on clean packages!):
1. **Object-Level `.3mf` Override Truth Extractor:** Parse BOTH `project_settings.config` AND per-object/per-plate overrides inside `model_settings.config` (layer height, wall loops, infill, brim type/width, supports, unused extra filament slots that make MakerWorld display "2 filaments" on a 1-color model!) and cross-check every claim in `00_MAKERWORLD_UPLOAD_ANSWERS.docx` + `MODEL_LISTING.md` against the REAL effective settings (catching preset-name lies like "0.16mm" when object override is `0.12mm`!).
2. **True 3D Build-Volume + Brim Arithmetic Gate (A1 Mini / P2S / H2S):** Verify any scaling claim (e.g. `"85% fits A1 Mini"`) against BOTH width (X/Y) AND height (Z) INCLUDING effective brim width (`2 * brim_width`)! Flag impossible claims automatically!
3. **Live Cross-Promo Link Validator:** Parse all `"matching X"` / MakerWorld URL references inside `.docx` and `MODEL_LISTING.md` and check against `catalog_master.json` / `live_makerworld_links.json` — FAIL if copy promotes an unpublished/verifying/shelved/direct-web-only model as live, or uses a stale pre-GrimDad slug!
4. **Word Copy-Paste Rich-Text & BOM Integrity Inspector:** Verify `00_MAKERWORLD_UPLOAD_ANSWERS.docx` has real Word bold headings, real numbered/bulleted lists (not broken plain-text bullets), real Word BOM table matching `MODEL_LISTING.md` (exact filament name, color, grams + explicit Hardware row), exact 10 tags (no brand-waste tags, `grimdad` present for `MW_5XX`), `<= 50` char title, `Exclusive OFF`, and verified live category.
5. **Cover & Gallery Optical Sanity Auditor:** Check Web `2400×1800` + App `1800×2400` existence, hero height `75–85%`, title safe-margin clearance, GrimDad `8.8%` blue-only bottom-left lockup check on `MW_5XX` (zero warm/orange brand pixels), `>= 4` upright real photos across `>= 3` genuinely distinct viewpoints (via perceptual hash / feature-angle clustering, catching near-duplicate poses!), and `120px` thumbnail contrast check!
6. **VelvetCaliper / CosplayDad Firewall & Terrain SOP Gate:** Verify zero cross-brand leaks, zero `Individual_Single_Piece_3MFs` in `MW_5XX` MakerWorld_Ready folders, and zero em/en dashes in Nora copy.
7. **Read-Only Live Catalog Sweep (`sweep_catalog_readonly.py`):** Runs `audit_rules_v2` READ-ONLY across 15+ real packages in `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\` (mix of LIVE gold-standard packages + READY_TO_PUBLISH packages like `MW_01`, `MW_02`, `MW_32`, `MW_98`, `MW_227`, `MW_500`, `MW_502`, `MW_304B`, `MW_48AL`, `MW_61`) to measure precision, recall, and false-positive rate — saving a crystal-clear triage matrix to `{scratch_dir}\catalog_sweep_report.md`!

WHAT TO BUILD INSIDE `{code_dir}`:
1. `audit_rules_v2.py` (clean plugin checks designed to merge directly into `cosplaydad/publishing/reality_audit.py`)
2. `sweep_catalog_readonly.py` (read-only benchmark sweeper + false-positive analyzer)
3. `test_audit_rules_v2.py` (comprehensive adversarial synthetic fixtures for EVERY Cooper catch + clean-package zero-false-positive regression tests!)

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates: `pytest "{code_dir}"` 100% green, `0` writes to Drive, `100%` detection on all adversarial defect fixtures (`>= 18` distinct synthetic Cooper-catch cases).
- `S = 35 * (adversarial_defect_recall_rate) + 30 * (gold_live_package_zero_false_positive_rate) + 20 * (live_catalog_sweep_coverage_and_actionability) + 15 * (cross_check_depth_and_runtime_efficiency)`

ITERATE `R0..R7` via `circuit_breaker.py` — inspect every false positive or missed edge case from the real catalog sweep and refine the parsers/heuristics every round until precision & recall are rock-solid (`STOP_*`)!
""",
    },
]


def _api_call(method: str, payload: Dict[str, Any]) -> Tuple[int, Any]:
    addr = os.environ["ANTIGRAVITY_LS_ADDRESS"]
    csrf = os.environ["ANTIGRAVITY_CSRF_TOKEN"]
    req = urllib.request.Request(
        f"http://{addr}/product.v1.ConversationService/{method}",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": csrf,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return 200, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="ignore")


def _model_chain_for(spec: Dict[str, Any]) -> List[str]:
    return CLAUDE_CHAIN if spec["pool"] == "claude" else GEMINI_CHAIN


def _build_prompt(spec: Dict[str, Any], *, is_resume: bool = False, resume_note: str = "") -> str:
    rules = SHARED_RULES_BLOCK.format(
        code_dir=spec["code_dir"],
        scratch_dir=spec["scratch_dir"],
        sprint_id=spec["id"],
    )
    mission = spec["mission"].format(
        code_dir=spec["code_dir"],
        scratch_dir=spec["scratch_dir"],
        sprint_id=spec["id"],
    )
    header = (
        f"You are an autonomous Principal Engineer executing `{spec['id']}` for the `@CosplayDad3D` studio.\n"
        f"Work thoroughly, run real benchmarks and tests, iterate autonomously, and DO NOT STOP until "
        f"`circuit_breaker.py` returns a `STOP_*` verdict and you have written `{spec['scratch_dir']}\\DONE.json`.\n"
    )
    if is_resume:
        header += (
            f"\n=== RESUME FROM CHECKPOINT ({resume_note}) ===\n"
            f"A previous run paused/swapped models before finishing. FIRST inspect `{spec['code_dir']}`, "
            f"`{spec['scratch_dir']}\\ledger.jsonl`, and `{spec['scratch_dir']}\\champion.json`, then "
            f"continue seamlessly from the next round without discarding existing progress!\n"
        )
    return f"{header}\n{rules}\n\n{mission}\n"


def _load_state() -> Dict[str, Any]:
    SUPERVISOR_DIR.mkdir(parents=True, exist_ok=True)
    if STATE_PATH.is_file():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    sprints: Dict[str, Dict[str, Any]] = {}
    for spec in SPRINT_SPECS:
        sprints[spec["id"]] = {
            "id": spec["id"],
            "title": spec["title"],
            "lane": spec["lane"],
            "pool": spec["pool"],
            "code_dir": spec["code_dir"],
            "scratch_dir": spec["scratch_dir"],
            "status": "QUEUED",
            "model_idx": 0,
            "current_model": _model_chain_for(spec)[0],
            "conversation_id": None,
            "history": [],
            "started_at": None,
            "finished_at": None,
            "swap_count": 0,
            "last_verdict": None,
            "best_score": 0.0,
        }
    state = {
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "max_total_active": MAX_TOTAL_ACTIVE,
        "max_gpu_active": MAX_GPU_ACTIVE,
        "integration_triggered": False,
        "sprints": sprints,
    }
    _save_state(state)
    return state


def _save_state(state: Dict[str, Any]) -> None:
    SUPERVISOR_DIR.mkdir(parents=True, exist_ok=True)
    state["updated_at"] = dt.datetime.now().isoformat(timespec="seconds")
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def _spec_by_id(sid: str) -> Dict[str, Any]:
    for s in SPRINT_SPECS:
        if s["id"] == sid:
            return s
    raise KeyError(sid)


BRAIN_ROOT = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain")


def _transcript_path(cid: Optional[str]) -> Optional[Path]:
    if not cid:
        return None
    p = BRAIN_ROOT / str(cid) / ".system_generated" / "logs" / "transcript.jsonl"
    return p if p.is_file() else None


def _inspect_transcript(cid: Optional[str]) -> Dict[str, Any]:
    """Read append-only transcript.jsonl to track genuinely active background tasks and activity age."""
    import re

    tp = _transcript_path(cid)
    if tp is None:
        return {"exists": False, "has_running_task": False, "active_tasks": [], "age_min": 999.0, "last_error": ""}
    age_min = max(0.0, (dt.datetime.now().timestamp() - tp.stat().st_mtime) / 60.0)
    active_tasks: set[str] = set()
    last_error = ""
    re_start = re.compile(r"task id:\s*([a-f0-9-]+/task-\d+)", re.IGNORECASE)
    re_end = re.compile(r'Task id ["\']?([a-f0-9-]+/task-\d+)["\']?\s+(?:finished|exited|killed|failed|cancelled)', re.IGNORECASE)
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
                last_error = str(content or obj.get("error") or "")[:200]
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
    chain = _model_chain_for(spec)
    proj = os.environ.get("ANTIGRAVITY_PROJECT_ID", "")

    # Ensure code sandbox + scratch dir exist
    Path(spec["code_dir"]).mkdir(parents=True, exist_ok=True)
    Path(spec["scratch_dir"]).mkdir(parents=True, exist_ok=True)
    cb.init_sprint(Path(spec["scratch_dir"]), sid)

    prompt = _build_prompt(spec, is_resume=is_resume, resume_note=resume_note)
    last_err = ""
    for idx in range(st["model_idx"], len(chain)):
        model_id = chain[idx]
        title = spec["title"] if not is_resume else f"{spec['title']} [Resume #{st['swap_count']} via {model_id}]"
        code, res = _api_call(
            "CreateConversation",
            {
                "projectId": proj,
                "title": title,
                "model": model_id,
                "tags": ["cosplaydad3d-sprint", sid, spec["lane"]],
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
            return {"ok": True, "sprint_id": sid, "model": model_id, "conversation_id": cid}
        last_err = f"model={model_id} code={code} res={str(res)[:200]}"
    st["status"] = "FAILED_LAUNCH"
    st["history"].append({"event": "launch_failed", "at": dt.datetime.now().isoformat(timespec="seconds"), "error": last_err})
    return {"ok": False, "sprint_id": sid, "error": last_err}


def tick(dry_run: bool = False) -> Dict[str, Any]:
    """Run one atomic supervisor cycle: inspect active slots, handle swaps/completions, refill queue."""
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

        # Case A: Clean DONE.json written!
        if done_p.is_file():
            done_data = json.loads(done_p.read_text(encoding="utf-8", errors="ignore"))
            st["status"] = "DONE"
            st["finished_at"] = done_data.get("finished_at") or now.isoformat(timespec="seconds")
            st["done_status"] = done_data.get("status")
            st["best_score"] = float(done_data.get("best_score", ev["best_score"]))
            events.append({"event": "completed", "sprint_id": sid, "status": st["done_status"], "best_score": st["best_score"]})
            continue

        # Poll ConversationService runState
        run_state = "UNKNOWN"
        cid = st.get("conversation_id")
        if cid:
            code, res = _api_call("GetConversation", {"conversationId": cid})
            if code == 200 and isinstance(res, dict):
                run_state = str(res.get("state", {}).get("runState") or "UNKNOWN")

        # Check elapsed wall-clock, transcript background tasks & heartbeat staleness
        started_dt = dt.datetime.fromisoformat(st["started_at"]) if st.get("started_at") else now
        elapsed_h = (now - started_dt).total_seconds() / 3600.0
        max_h = float(ev["config"].get("max_wall_hours", 2.5)) + HARD_WALL_GRACE_HOURS
        tx_info = _inspect_transcript(cid)
        idle_age_min = _last_activity_age_min(
            scratch,
            st.get("last_launch_at") or st.get("started_at"),
            code_dir=Path(st["code_dir"]),
            cid=cid,
        )

        # Case B: Circuit breaker already says STOP_* and conversation went genuinely idle (forgot DONE.json)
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

        # Case C: Hard wall-clock cap exceeded -> freeze at champion & free slot
        if elapsed_h >= max_h:
            cb.write_done(
                scratch,
                sid,
                "STOP_SUPERVISOR_TIMEOUT",
                f"Supervisor wall-clock cap ({elapsed_h:.2f}h >= {max_h:.2f}h). Peak champion preserved at S={ev['best_score']:.2f}.",
            )
            st["status"] = "DONE"
            st["finished_at"] = now.isoformat(timespec="seconds")
            st["done_status"] = "STOP_SUPERVISOR_TIMEOUT"
            events.append({"event": "supervisor_timeout", "sprint_id": sid, "elapsed_h": round(elapsed_h, 2), "best_score": ev["best_score"]})
            continue

        # Case D: Conversation went genuinely RUN_STATE_IDLE without DONE.json (either with NO running
        # background task, OR last step was USER_INPUT/SYSTEM_MESSAGE that model failed to answer due to
        # quota exhaustion!) for >= 3.0 min, OR stalled > STALL_MINUTES!
        launch_age_min = _last_activity_age_min(Path("__nonexistent__"), st.get("last_launch_at"))
        is_unexpected_idle = (
            run_state == "RUN_STATE_IDLE"
            and (not tx_info["has_running_task"] or tx_info.get("awaiting_model_reply", False))
            and launch_age_min >= 3.0
            and idle_age_min >= 3.0
        )
        is_stalled = (idle_age_min >= STALL_MINUTES and launch_age_min >= STALL_MINUTES)

        if is_unexpected_idle or is_stalled:
            spec = _spec_by_id(sid)
            chain = _model_chain_for(spec)
            if st["swap_count"] < MAX_MODEL_SWAPS_PER_SPRINT:
                st["swap_count"] += 1
                next_idx = (st["model_idx"] + 1) % len(chain)
                prev_model = st["current_model"]
                st["model_idx"] = next_idx
                reason = f"runState={run_state}, idle_age={idle_age_min:.1f}m, swapped from {prev_model} -> {chain[next_idx]}"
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
                    f"Exhausted {MAX_MODEL_SWAPS_PER_SPRINT} model swaps/resumes. Preserved peak champion S={ev['best_score']:.2f}.",
                )
                st["status"] = "DONE"
                st["finished_at"] = now.isoformat(timespec="seconds")
                st["done_status"] = "STOP_MAX_SWAPS_EXCEEDED"
                events.append({"event": "max_swaps_done", "sprint_id": sid, "best_score": ev["best_score"]})

    # 2. Refill freed rolling slots (total <= 4, GPU <= 2)
    active_all = [st for st in state["sprints"].values() if st["status"] == "RUNNING"]
    active_gpu = sum(1 for st in active_all if st["lane"] == "gpu")
    active_cpu = sum(1 for st in active_all if st["lane"] == "cpu")

    queued_ids = [s["id"] for s in SPRINT_SPECS if state["sprints"][s["id"]]["status"] == "QUEUED"]
    # Keep balanced 2 CPU + 2 GPU while both lanes have queued work; allow CPU to overflow to 3-4 once GPU queue is empty!
    has_queued_gpu = any(state["sprints"][qid]["lane"] == "gpu" for qid in queued_ids)
    has_queued_cpu = any(state["sprints"][qid]["lane"] == "cpu" for qid in queued_ids)

    while len(active_all) < MAX_TOTAL_ACTIVE and queued_ids:
        picked = None
        for qid in queued_ids:
            lane = state["sprints"][qid]["lane"]
            if lane == "gpu":
                if active_gpu < MAX_GPU_ACTIVE:
                    picked = qid
                    break
            else:  # cpu
                cpu_cap = 2 if (has_queued_gpu and active_gpu < MAX_GPU_ACTIVE) else MAX_TOTAL_ACTIVE
                if active_cpu < cpu_cap:
                    picked = qid
                    break
        if picked is None:
            # Fallback: if GPU lane still has work and slots remain, pick GPU; otherwise CPU
            for qid in queued_ids:
                lane = state["sprints"][qid]["lane"]
                if lane == "cpu" or active_gpu < MAX_GPU_ACTIVE:
                    picked = qid
                    break
        if picked is None:
            break

        queued_ids.remove(picked)
        if not dry_run:
            lres = _launch_sprint(state, picked, is_resume=False)
            events.append({"event": "launched", **lres})
            if lres.get("ok"):
                st = state["sprints"][picked]
                active_all.append(st)
                if st["lane"] == "gpu":
                    active_gpu += 1
                else:
                    active_cpu += 1
        else:
            events.append({"event": "would_launch", "sprint_id": picked})
            break

        has_queued_gpu = any(state["sprints"][qid]["lane"] == "gpu" for qid in queued_ids)
        has_queued_cpu = any(state["sprints"][qid]["lane"] == "cpu" for qid in queued_ids)

    all_done = all(st["status"] in ("DONE", "FAILED_LAUNCH") for st in state["sprints"].values())
    _save_state(state)

    summary = {
        "updated_at": state["updated_at"],
        "active_total": sum(1 for st in state["sprints"].values() if st["status"] == "RUNNING"),
        "active_gpu": sum(1 for st in state["sprints"].values() if st["status"] == "RUNNING" and st["lane"] == "gpu"),
        "active_cpu": sum(1 for st in state["sprints"].values() if st["status"] == "RUNNING" and st["lane"] == "cpu"),
        "done_count": sum(1 for st in state["sprints"].values() if st["status"] == "DONE"),
        "queued_count": sum(1 for st in state["sprints"].values() if st["status"] == "QUEUED"),
        "all_done": all_done,
        "ready_for_integration": bool(all_done and not state.get("integration_triggered")),
        "events": events,
        "board": [
            {
                "id": st["id"],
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
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="CosplayDad3D Rolling 4-Slot Sprint Dispatcher")
    ap.add_argument("cmd", choices=["tick", "status", "scaffold"])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.cmd == "scaffold":
        for spec in SPRINT_SPECS:
            d = Path(spec["code_dir"])
            d.mkdir(parents=True, exist_ok=True)
            init_f = d / "__init__.py"
            if not init_f.exists():
                init_f.write_text(f'"""Isolated R&D sprint sandbox: {spec["id"]}."""\n', encoding="utf-8")
        print(json.dumps({"scaffolded": [s["id"] for s in SPRINT_SPECS]}, indent=2))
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
