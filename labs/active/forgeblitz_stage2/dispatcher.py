#!/usr/bin/env python3
"""
ForgeBlitz Stage 2 — Grand Mega-Blitz (Packs A–E) Rolling 4-Slot Dispatcher
===========================================================================
Pure Gemini Neon (XHigh) rolling-slot autonomous orchestrator (ZERO Claude probing!)
gated cleanly behind ForgeBlitz Stage 1 Wave-B (`fb_s1_07_integrate/DONE.json`).

5 Strategic Packs (19 Wave-A Isolated Sandboxes + 1 Wave-B Single-Writer Integration):
  - Pack A (GrimDad Minis Foundry — 4 sprints):
      * fb_s2_a1_grimdad_mark_and_ip_firewall (CPU) : Full GrimDad 3D V-groove wordmark (NO GD on prints!) + 375-token IP firewall + Tier-D QA gate
      * fb_s2_a2_fdm_presupport_engine        (CPU) : Procedural FDM Presupport Generator v1 (0.2mm slicer-verified, slicer supports OFF)
      * fb_s2_a3_mini_calibration_plates      (CPU) : 0.2mm support-tuning matrix + keyed-joint clearance ladder + GrimDad deboss test swatch
      * fb_s2_a4_objective_critters_tier_t    (GPU) : Month-1 Release Pack: Objective Critters 32mm Supportless | GrimDad (5 original critters)
  - Pack B (MakerWorld Top-5 Hits — 5 sprints):
      * fb_s2_b1_cyberbrick_fasttrack         (CPU) : OPP_03 CyberBrick Fast-Track (CB_01 final verify + CB_02 Motorized EmberCore Desk Automaton)
      * fb_s2_b2_p2s_h2s_chute_and_dock       (CPU) : OPP_02 Bambu P2S & H2S Zero-Clog Quick-Release Poop Chute + Magnetic Hotend & Plate Dock
      * fb_s2_b3_objectiveforge_no_ams        (CPU) : OPP_04 GrimDad ObjectiveForge 40mm No-AMS Snap-Inlay Markers + Tournament Footprints
      * fb_s2_b4_geared_mini_paint_handle     (GPU) : OPP_06 GrimDad Geared 3-Jaw Mini Painting Handle + Snap-In Drybrush Texture Palette
      * fb_s2_b5_dragonforge_wall_hardware    (GPU) : OPP_09 DragonForge Gothic Hidden-Cleat Key & Coat Rack Suite (MW_64 sequel)
  - Pack C (Conversion & Physical Loop — 4 sprints):
      * fb_s2_c1_media_cover_autolab          (GPU) : Media & Cover AutoLab (domain="media") blind A/B/C cover & exploded-reel hook tournament
      * fb_s2_c2_emberstage_5angle_gate       (CPU) : EmberStage Pi 5 Guided 5-Angle Capture Gate + Blur/Turntable-Motion/Viewpoint QA
      * fb_s2_c3_studio_policy_and_calibration(CPU) : Single Source of Truth studio_policy.yaml + Empirical Print-Back Calibration Engine
      * fb_s2_c4_crosspost_and_web_leadgen    (CPU) : Printables/Thangs Cross-Post Packager + cosplaydad3d.web.app Drop-Alert Lead Capture Blueprint
  - Pack D (AutoLab Domain Expansion + Full-Body Armor — 4 sprints):
      * fb_s2_d1_autolab_domain_mechanism     (CPU) : AutoLab domain="mechanism" closed-loop kinematic + compliant strain + PIP foundry
      * fb_s2_d2_autolab_wearable_armor_suite (GPU) : AutoLab domain="wearable" + Full-Body Articulated Armor Suite Generator + Fit-Rings
      * fb_s2_d3_community_strap_buckles      (CPU) : #1 Community Request: Parametric Cosplay Armor Strap Buckles & Wig-Safe Clasp Suite
      * fb_s2_d4_autolab_3axis_cv_diff        (GPU) : AutoLab 3-Axis Multi-View Orthographic CV Diff (Front/Side/Top) + V10 Concept-to-Kit Pipeline
  - Pack E (Backlog Unblocker & Ready-Plates Drop — 2 sprints, 100% Drive Read-Only):
      * fb_s2_e1_grimdad_ready_plates_overhaul(CPU) : OPP_01 (96.75) 20+ Pre-Filled Bambu Handy Ready-Plates (P2S+A1M) for SCAD_01/02/03
      * fb_s2_e2_backlog_3mf_repair_and_remed (CPU) : Batch .3mf Standard-Preset Repair Factory (0-OOM safe) + Staged Pre-Publish Remediation Packs
  - Wave B (Single-Writer Graduation — 1 sprint):
      * fb_s2_20_integrate                    (CPU) : Graduate winning SDKs into cosplaydad/, wire maker_mark GrimDad + CLI + pytest, emit HANDOFF.md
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
SUPERVISOR_DIR = STAGING_ROOT / "forgeblitz_stage2_supervisor"
STATE_PATH = SUPERVISOR_DIR / "state.json"
STAGE1_DONE_GATE = STAGING_ROOT / "fb_s1_07_integrate" / "DONE.json"
BRAIN_ROOT = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain")

sys.path.insert(0, str(WS_ROOT))
try:
    from cosplaydad.ops import forgeblitz_breaker as cb  # type: ignore
except Exception:
    from labs.active.sprint_supervisor import circuit_breaker as cb  # type: ignore


# Kevin explicit directive (2026-12-28): Pure Gemini Neon XHigh — DO NOT probe Claude!
GEMINI_ONLY_CHAIN = [
    "gemini-4-neon-xhigh",
    "gemini-4-carbon-high",
]

MAX_TOTAL_ACTIVE = 4
MAX_GPU_ACTIVE = 3
MAX_MODEL_SWAPS_PER_SPRINT = 3
STALL_MINUTES = 28.0
IDLE_SWAP_MINUTES = 3.5
HARD_WALL_GRACE_HOURS = 0.25

CIRCUIT_CFG_CPU = {
    "target_score": 92.0,
    "converged_min_gain": 2.0,
    "min_gain": 1.5,
    "max_rounds": 6,
    "max_wall_hours": 1.5,
    "baseline_timeout_min": 45.0,
    "max_pivots": 1,
    "thrash_repeat_limit": 3,
}

CIRCUIT_CFG_GPU = {
    "target_score": 92.0,
    "converged_min_gain": 2.0,
    "min_gain": 1.5,
    "max_rounds": 6,
    "max_wall_hours": 2.0,
    "baseline_timeout_min": 65.0,
    "max_pivots": 1,
    "thrash_repeat_limit": 3,
}

CIRCUIT_CFG_INTEGRATE = {
    "target_score": 95.0,
    "converged_min_gain": 1.5,
    "min_gain": 1.0,
    "max_rounds": 4,
    "max_wall_hours": 2.0,
    "baseline_timeout_min": 50.0,
    "max_pivots": 1,
    "thrash_repeat_limit": 3,
}


SHARED_RULES_WAVE_A = r"""
=== MANDATORY FORGEBLITZ STAGE-2 PARALLEL ISOLATION & SAFETY RULES ===
You are one of up to 4 parallel autonomous Principal Engineers running **ForgeBlitz Stage 2 (Grand Mega-Blitz Packs A–E)** in `c:\P\CosplayDad3D`.
DO NOT STOP to ask the user questions. Make crisp engineering decisions autonomously, validate with real code, real geometry/slicer/render benchmarks, and `pytest`, and iterate until the circuit breaker returns a `STOP_*` verdict and you have written `{scratch_dir}\DONE.json`.

1. STRICT FILE FENCE — You may ONLY create/edit files inside:
   - Code & tests: `{code_dir}`
   - Scratch outputs, benchmark logs, previews, STLs, `.3mf`s, ledger, `DONE.json`: `{scratch_dir}`
2. FORBIDDEN EDITS DURING WAVE A — NEVER edit or touch:
   - Anything inside `cosplaydad/`, `pwa_public/`, `scripts/`, `models/`, `generators/`, `forge_studio/`, `tests/`, `AGENTS.md`, `labs/active/README.md`, or any OTHER sprint's directory (your winning champion will be promoted cleanly in Wave-B Integration `fb_s2_20_integrate`!).
   - Google Drive (`G:\My Drive\!cosplaydad3d\`) — treat Google Drive as **100% READ-ONLY**! NEVER modify, overwrite, rename, or create any file on Drive. NEVER touch `MW_XXAL` STLs or frozen/published packages.
   - NEVER run `git commit`, `git add`, `git push`, `firebase deploy`, `cd3d sync`, or edit `SHARED_STATE.md` / `INBOX_FOR_MUSE.md` / `INBOX_FOR_ANTIGRAVITY.md`.
3. STUDIO STANDING GUARDRAILS (NON-NEGOTIABLE — KEVIN LOCKED DEC 28):
   - **MakerWorld Exclusive = OFF** always.
   - **VelvetCaliper / Nora = STRICTLY FIREWALLED** (zero `VelvetCaliper` / `MW_100`–`MW_117` / `cults3d` bleed in any public CosplayDad3D or GrimDad package/code).
   - **Foundry Maker's Mark Family (STRICT):**
     * **CosplayDad3D line** (cosplay props, armor, masks, EmberCore staffs/lanterns, fidgets, Bambu/desk utilities): **Full `COSPLAY / DAD 3D` Armorer's Shield (`>= 20 mm`) ONLY** — NEVER `CD3D` (retired).
     * **GrimDad Tabletop line** (`MW_5XX`, terrain, scatter, bases, trays, markers, painting handles, GrimDad Minis): **Full `GrimDad` gothic wordmark deboss ONLY** (`24–40 mm` wide @ 0.4 mm nozzle; `18–22 mm` wide @ 0.2 mm nozzle; `0.44 mm` chamfered 45° V-groove). **NEVER use `GD` monogram on physical 3D prints** (if full `GrimDad` does not fit cleanly around a magnet hole on a small 25 mm base, leave unmarked!).
   - **GrimDad IP Safety (ZERO RISK):** Zero third-party game names anywhere (zero GW / Warhammer / 40k / OPR / Trench Crusade / MORK BORG / D&D). MakerWorld free only (`Exclusive = OFF`), title format `[Searchable Words] [Scale] | GrimDad` (`<= 50` chars), exact `10` tags incl. `grimdad`.
   - **Standard Bambu Presets ONLY:** `0.20mm Standard @BBL P2S` and `0.20mm Standard @BBL A1M` (never hand-trim `project_settings.config` filament-slot arrays partially — preserve exact linked array lengths so Bambu Studio never OOMs!).
   - **Boost Me Standard:** Boost Title locked to `"Boost Me"`; punchy 1-line headline goes on line 1 of Boost Message (`<= 500` chars). Exact `10`-tag cap.
   - **Cross-Process Locks:** ALWAYS wrap Blender OPTIX calls with `cosplaydad.cad.gpu_lock.acquire_blender_gpu_lock()` and Bambu Studio CLI calls with `cosplaydad.cad.bambu_slice_qa.acquire_bambu_cli_lock()`.
4. MACHINE-ENFORCED DIMINISHING-RETURNS CIRCUIT BREAKER (MANDATORY!):
   - Import `cosplaydad.ops.forgeblitz_breaker` (or `labs.active.sprint_supervisor.circuit_breaker` CLI).
   - At sprint start, initialize:
     `python -m cosplaydad.ops.forgeblitz_breaker init --dir "{scratch_dir}" --id "{sprint_id}" --target 92 --max-rounds 6 --max-hours {max_hours}`
   - Call `heartbeat(Path(r"{scratch_dir}"), stage, msg)` during long operations so the supervisor knows you are active.
   - After EVERY round (`R0`, `R1`, `R2`, ...), measure your objective composite score `S` (0-100) + `floor_pass` (True ONLY if `pytest "{code_dir}"` passes 100% with 0 failures AND all hard floor gates pass) and record it via `record_round(..., champion_files=[...])`.
   - OBEY THE VERDICT IMMEDIATELY:
     * `CONTINUE`: Fix the #1 remaining scoring gap in the next round.
     * `PIVOT_REQUIRED`: Execute 1 genuine architectural improvement (`is_pivot=True`) — not a cosmetic tweak.
     * ANY `STOP_*` (`STOP_CONVERGED`, `STOP_DIMINISHING_RETURNS`, `STOP_THRASH`, `STOP_EARLY_BLOCKED`, `STOP_BUDGET_CAP`):
       1. Confirm your peak champion files are active in `{code_dir}`.
       2. Run `pytest "{code_dir}" -v` and confirm exact passing count.
       3. Write `{code_dir}\REPORT.md` (architecture, score trajectory R0..Rn, why stopped, exact integration map for `fb_s2_20_integrate`).
       4. Call `write_done(Path(r"{scratch_dir}"), "{sprint_id}", status=verdict, summary=..., owned_files=[...], tests_passed=..., tests_failed=...)` so `{scratch_dir}\DONE.json` is written!
       5. STOP IMMEDIATELY after writing `DONE.json` so the rolling supervisor immediately spins up the next queued sprint.
""".strip()


# Interleaved ordering keeps 3 CPU + 1 GPU running continuously across all 5 packs (A, B, C, D, E)!
WAVE_A_SPECS: List[Dict[str, Any]] = [
    # --- Initial 4 slots: A1 (CPU), A2 (CPU), B1 (CPU), A4 (GPU) ---
    {
        "id": "fb_s2_a1_grimdad_mark_and_ip_firewall",
        "pack": "A",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-A1 [Pack A]: GrimDad 3D Wordmark Stamp + 375-Token IP Firewall & Tier-D QA",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_a1_grimdad_mark_and_ip_firewall"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_a1_grimdad_mark_and_ip_firewall"),
        "mission": r"""
MISSION (Pack A — GrimDad Minis Foundry):
Build TWO foundational GrimDad systems ready for Wave-B graduation into `cosplaydad/cad/maker_mark.py` and `cosplaydad/publishing/audit_rules_v2.py`:
1. **`grimdad_maker_mark.py` — Full `GrimDad` Gothic Wordmark 3D V-Groove Foundry Cutter:**
   - Read `cosplaydad/cad/maker_mark.py` and Kevin's approved simplified silhouette PNG (`G:\My Drive\!cosplaydad3d\00_Shared_Assets\Brand_GrimDad\02_Simplified_Silhouette\GrimDad_Wordmark_Silhouette_Black_2000w.png`) + SVG (`GrimDad_Wordmark_Silhouette_Black.svg`).
   - Implement the exact transverse SDF `45°` V-groove cutter (`write_grimdad_vgroove_cutter_stl` + `stamp_grimdad_underside_manifold`) supporting:
     * **0.4 mm nozzle terrain/scatter/40mm+ bases:** `24.0–44.0 mm` width (default `32.0 mm`, `0.44 mm` depth).
     * **0.2 mm nozzle 32 mm mini bases:** `18.0–24.0 mm` width (`0.40 mm` depth, explicitly verified clear of a centered `5.2 mm` or `6.2 mm` magnet pocket!).
     * **STRICT POLICY ENFORCEMENT (Kevin Dec 28):** NEVER emit `GD` monogram or `CD3D` on physical 3D prints! Reject `kind="gd"` / `kind="cd3d"` / widths `< 18.0 mm` with a clear `ValueError` telling callers to leave tiny 25 mm undersides unmarked when full `GrimDad` won't fit.
     * Include pure-Python/Manifold3D direct boolean stamping (no Blender required for flat undersides!) that produces `100%` watertight `0/0/0/1` stamped base/terrain test STLs + automatic 0.4 mm / 0.2 mm nozzle morphological survival audit (`>= 97%` survival).
2. **`grimdad_ip_firewall.py` — 375-Token GrimDad Mini IP Firewall, Tier-D QA Gate & Provenance Logger:**
   - Load `_local_blitz_staging/research_grimdad_minis_ip/grimdad_mini_ip_firewall_spec.json` (and copy/bundle a clean versioned data JSON inside `{code_dir}` so it's self-contained for Wave-B graduation!) and read `_local_blitz_staging/research_grimdad_minis_ip/GRIMDAD_MINIS_YEAR_PLAN.md`.
   - Enforce ALL 375 BLOCK tokens + regex/word-boundary variants across titles, tags, descriptions, filenames, STL names, and `.3mf` internal object names (blocking GW, Warhammer, 40k, OPR, Trench Crusade, MORK BORG, D&D, Space Marine, etc.) with safe GrimDad substitute suggestions.
   - Implement **Tier T (`Supportless`) vs Tier D (`FDM`/`0.2mm`) QA Checker**: enforces Tier-D acceptance gates (`<= 5 min` support removal, `0` front/face scars, support-on-bed photo check, printer-tested flag, `Supportless` forbidden on Tier D, provenance before/after SHA-256 log schema).
   - Provide drop-in plugin hooks for `audit_rules_v2.py` + `maker_mark.py` integration guide (`INTEGRATION_PATCH.md`).
3. **`benchmark_a1.py` & `test_grimdad_mark_and_firewall.py`:**
   - Real stamped watertight STL tests (`32 mm` mini base w/ centered `6×2 mm` magnet pocket + `60×40 mm` ruin floor slab), `0/0/0/1` manifold verification, 50+ adversarial IP-leak evasion traps (leetspeak, plurals, compound words, filenames, `.3mf` object names), and zero false positives on clean GrimDad copy (`MW_501`/`MW_502`/`MW_503` titles/tags).

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, stamped STLs watertight `0/0/0/1`, `GD`/`CD3D` hard-rejected, `0` missed BLOCK tokens on adversarial corpus, `0` false positives on clean GrimDad listings.
- `S = 30 * (stamped_3d_manifold_and_nozzle_survival_score) + 30 * (ip_firewall_recall_and_precision_score) + 20 * (tier_t_d_qa_and_provenance_completeness) + 20 * (magnet_clearance_and_wave_b_cleanliness)`
""",
    },
    {
        "id": "fb_s2_a2_fdm_presupport_engine",
        "pack": "A",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-A2 [Pack A]: Procedural FDM Presupport Generator v1 (0.2mm Slicer-Verified)",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_a2_fdm_presupport_engine"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_a2_fdm_presupport_engine"),
        "mission": r"""
MISSION (Pack A — "The Big Build of the Year" from GRIMDAD_MINIS_YEAR_PLAN.md):
Build `fdm_presupport_forge.py` — a real, procedural **FDM Presupport Generator v1** for 28–32mm miniatures printed on `0.2 mm` (and `0.4 mm`) nozzles!

READ FIRST (READ-ONLY):
- `_local_blitz_staging/research_grimdad_minis_ip/GRIMDAD_MINIS_YEAR_PLAN.md` (§2.1–2.6)
- `cosplaydad/cad/bambu_slice_qa.py`, `cosplaydad/cad/pack_3mf.py`, `cosplaydad/cad/plate_audit.py`, `cosplaydad/cad/mesh_qa.py`

WHAT TO BUILD INSIDE `{code_dir}`:
1. **`fdm_presupport_forge.py`:**
   - **Step 1 — Orientation Optimizer (`optimize_mini_tilt`):** Given an input miniature STL (standing on `Z=0` facing `-Y` or configurable front vector), evaluates backward tilt candidates (`0°`, `30°`, `35°`, `40°`, `45°`) scoring front-face overhang elimination vs rear/cape/base support-landing area and picks optimal tilt with built-in front/face/chest keep-out zone mask!
   - **Step 2 — Overhang & Island Detector (`detect_overhang_islands`):** Finds all local Z-minima floating islands (hands, weapon tips, cape hems, chin, pauldrons) AND steep unsupported overhang clusters (`> 45°` from vertical, outside the face/front keep-out zone, or flags any inescapable front island cleanly for split-kit warning).
   - **Step 3 — Sacrificial FDM Support Tree Router (`build_fdm_presupports`):** Generates real 2-manifold tapered printable support geometry:
     * Build-plate base pads (`3.0–5.0 mm` diameter, `0.6 mm` thick) anchored firmly at `Z=0`.
     * Primary trunks (`1.6–2.4 mm` diameter, max overhang `<= 42°` so trees themselves print 100% support-free!) + smooth branching arms (`1.1–1.5 mm`) that stay collision-free from the front/face keep-out zone and merge onto shared trunks where clustered!
     * **Breakaway Contact Cones / Nubs:** Taper down to **`0.45–0.60 mm` tip diameter** with configurable Z-gap (`0.08–0.12 mm`) or micro-neck breakaway (`0.40 mm` pinch 0.5 mm below contact) for easy `< 5 min` flush-cutter removal with zero front scars!
     * Cross-bracing struts between tall slender trunks (`> 18 mm` tall) so narrow FDM trees never wobble during printing!
   - **Step 4 — Dual-Output Packer & Real Bambu CLI Slicer Verifier:**
     * Exports BOTH `mini_unsupported.stl` AND `mini_presupported.3mf` (multi-object or unioned cleanly with **slicer supports OFF**!) using standard Bambu presets (`0.20mm Standard @BBL P2S` + 0.2 mm profile notes).
     * Verifies via real `bambu_slice_qa` (`acquire_bambu_cli_lock()`) that the presupported `.3mf` slices with **`0` floating-region warnings** while slicer supports are turned OFF, AND verifies support-material ratio (`< 35%` of total mass) and `0` contact points inside the front/face keep-out box!
2. **`benchmark_presupport.py` & `test_fdm_presupport_engine.py`:**
   - Build 3 realistic procedural test miniatures inside the benchmark (1: hooded lantern-warden hero with outstretched lantern arm + flowing cape + sword; 2: hunched swamp horror with drooping claws + jaw overhang; 3: dynamic dual-weapon scout) — intentionally containing real floating islands that FAIL Bambu CLI unsupported — then run `fdm_presupport_forge.py` and prove all 3 pass Bambu CLI slicing (`0` floating warnings, supports OFF!), `0` face/front contacts, `0/0/0/1` watertight meshes, and export 2D/orthographic contact-map diagnostic PNGs in `{scratch_dir}`!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all 3 benchmark minis fail unsupported and PASS Bambu CLI (`0` floating warnings) after presupports with slicer supports OFF, `0` contacts in face/front keep-out zones, all meshes watertight `0/0/0/1`.
- `S = 30 * (bambu_slicer_zero_floating_pass_rate) + 25 * (face_front_zero_scar_protection_score) + 20 * (tree_printability_and_overhang_compliance) + 15 * (support_mass_efficiency_and_bracing_score) + 10 * (dual_output_3mf_and_diagnostics_score)`
""",
    },
    {
        "id": "fb_s2_b1_cyberbrick_fasttrack",
        "pack": "B",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-B1 [Pack B]: CyberBrick Fast-Track (CB_01 Finalize + CB_02 Motorized EmberCore Automaton)",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_b1_cyberbrick_fasttrack"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_b1_cyberbrick_fasttrack"),
        "mission": r"""
MISSION (Pack B — OPP_03, Score 93.25, 10/10 ROI: Unlock CyberBrick 15% Commission + Immediate Creator Program Fast-Track!):
Read existing `CB_01` files (READ-ONLY!) and `cosplaydad/cad/mechatronics/`, then deliver TWO complete CyberBrick kits staged inside `{scratch_dir}`:

READ FIRST (READ-ONLY):
- `labs/active/cyberbrick/cb01_arcane_iris_vault/` & `labs/active/cyberbrick/shared/cyberbrick_envelopes.py`
- `G:\My Drive\!cosplaydad3d\12_CyberBrick_Projects\CB_01_EmberCore_Arcane_Iris_Vault\` (READ-ONLY!)
- `cosplaydad/cad/mechatronics/` (`__init__.py`, `router.py`, `envelopes.py`, `docgen.py`)
- `cosplaydad/cad/kinematic_stress.py`, `cosplaydad/cad/parts/mech_lego.py`, `cosplaydad/cad/maker_mark.py`, `cosplaydad/cad/bambu_slice_qa.py`

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`cb01_fasttrack_auditor.py`:**
   - Audits existing `CB_01_EmberCore_Arcane_Iris_Vault` read-only against every MakerWorld CyberBrick Fast-Track requirement (valid JSON controller config schema, complete Maker's Supply BOM SKUs, standard Bambu `.3mf` presets for P2S + A1 Mini, locked `Boost Me` copy, exact 10 tags, `Exclusive = OFF`, zero VelvetCaliper bleed, wiring diagram completeness) and generates a drop-in staged remediation bundle in `{scratch_dir}/cb01_fasttrack_staged/` fixing any gap cleanly!
2. **`build_cb02_embercore_automaton.py` — BRAND-NEW `CB_02`: Motorized CyberBrick EmberCore Gothic Rotating Orrery Lantern:**
   - 100% original IP-safe dark-fantasy kinetic desk centerpiece driven by a CyberBrick Core + 1× 180°/360° micro servo or TT gearmotor + addressable LED puck (real hardware envelopes from `cosplaydad.cad.mechatronics`!), featuring:
     * Counter-rotating gothic filigree cage + geared crown ring (`kinematic_stress` 21-pose sweep `0.000 mm³` collision, anisotropic gear-tooth safety factor >= 2.0)
     * `1.64 mm` fluted LED diffuser sleeve (`prop-qa-gate` optical rule!)
     * Virtual-ball `>= 4.5 mm` wire conduit verified via `cosplaydad.cad.mechatronics` router + tool-free slide-latch battery/USB-C access bay
     * Full `COSPLAY / DAD 3D` Armorer's Shield (`>= 20 mm`) on base underside
     * Valid CyberBrick JSON controller profile (`cb02_controller_config.json`) + MicroPython `boot.py` + complete Maker's Supply BOM table + step-by-step wiring diagram SVG/PNG (`docgen`)
     * Both **P2S (`256 mm`)** AND **A1 Mini (`180 mm`)** standard-preset `.3mf` profiles verified via `plate_audit` (`0` fails) + `bambu_slice_qa` (`0` floating warnings)!
3. **`benchmark_cyberbrick.py` & `test_cyberbrick_fasttrack.py`:**
   - Verifies `CB_01` fast-track readiness audit, all `CB_02` STLs watertight (`0/0/0/1`), `kinematic_stress` 0-clash pass, virtual-ball conduit pass, JSON schema validity, and real Bambu CLI zero-warning P2S + A1M slices!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, Drive 100% untouched, `CB_02` P2S & A1M `.3mf`s pass `plate_audit` + `bambu_slice_qa` (`0` warnings), `kinematic_stress` 0-clash, conduit pass, valid CyberBrick JSON config.
- `S = 25 * (cb01_audit_and_fasttrack_readiness) + 25 * (cb02_kinematic_and_conduit_pass) + 25 * (cb02_dual_p2s_a1m_slicer_score) + 25 * (bom_json_wiring_and_maker_mark_compliance)`
""",
    },
    {
        "id": "fb_s2_a4_objective_critters_tier_t",
        "pack": "A",
        "wave": "A",
        "lane": "gpu",
        "title": "ForgeBlitz S2-A4 [Pack A]: Month-1 Release — Objective Critters 32mm Supportless | GrimDad",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_a4_objective_critters_tier_t"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_a4_objective_critters_tier_t"),
        "mission": r"""
MISSION (Pack A — Month-1 Release Pack from GRIMDAD_MINIS_YEAR_PLAN.md):
Build **`Objective Critters 32mm Supportless | GrimDad`** — a complete, print-ready 5-piece Tier-T supportless FDM tabletop familiar/objective pack!

DESIGN & BRAND RULES (NON-NEGOTIABLE):
- Title: `Objective Critters 32mm Supportless | GrimDad` (45/50 chars), `Exclusive = OFF`, exact 10 IP-safe tags incl. `grimdad`, `0` third-party game names!
- **5 Original GrimDad Critters (sculpted onto beveled `32 mm` bases, 100% support-free `<= 45°` overhang architecture, chunky heroic 0.4 mm FDM proportions with `>= 1.2 mm` minimum feature thickness):**
  1. `C01_Lantern_Toad` — plump warty toad holding a tiny gothic iron lantern in its jaws/forelegs on a mossy cobblestone 32 mm base
  2. `C02_Candle_Rat` — hooded plague-free tavern/dungeon rat carrying a melting wax candle stub & wax drips on a stone-flag 32 mm base
  3. `C03_Relic_Beetle` — armored gothic scarab carrying a miniature cathedral reliquary shrine on its carapace (`32 mm` base)
  4. `C04_Censer_Owl` — stout perched gothic owl clutching a chained incense orb tucked tightly against its talons/perch (`32 mm` base, zero floating chains!)
  5. `C05_Pipe_Imp` — cheeky squat mechanical-pipe gremlin perched over a riveted industrial valve & grate (`32 mm` base)
- **Underside Design (Kevin's Dec 28 GrimDad Mark Rule):**
  - Each `32 mm` base has a centered `6.2 mm × 2.2 mm` magnet pocket AND a crisp **`GrimDad` full wordmark deboss (`20–22 mm` wide, `0.42 mm` chamfered V-groove)** cleanly positioned below/above the magnet pocket (load silhouette from `G:\My Drive\!cosplaydad3d\00_Shared_Assets\Brand_GrimDad\02_Simplified_Silhouette\GrimDad_Wordmark_Silhouette_Black_2000w.png` — **NEVER use `GD`!**).
- **Slicer & Visual Proof:**
  - Pack BOTH a **1-plate 5-critter P2S `.3mf`** AND an **A1 Mini `.3mf`** (`0.20mm Standard @BBL P2S` / `A1M`, `0` supports, `0` floating warnings in `bambu_slice_qa`, `0` `plate_audit` fails).
  - Render a clean Blender OPTIX multi-angle studio clay + 4× drybrush macro detail proof sheet (wrapped in `acquire_blender_gpu_lock()`) inside `{scratch_dir}` and visually inspect it with `read_file` to iterate silhouette readability, overhang cleanliness, and base sculpting!
  - Emit a complete `MODEL_LISTING.md` + `critters_manifest.json` (passing `mw_seo_engine` >= 90 and `grimdad_mini_ip_firewall_spec.json` with `0` hits).

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all 5 STLs watertight `0/0/0/1`, P2S + A1M `.3mf` pass `plate_audit` (`0` fails) + `bambu_slice_qa` (`0` floating warnings, supports OFF!), `0` IP-firewall leaks, `0` `GD` marks, Blender proof sheet visually inspected.
- `S = 25 * (slicer_zero_support_and_dual_bed_score) + 25 * (silhouette_craft_and_detail_macro_score) + 20 * (manifold_thickness_and_overhang_score) + 15 * (grimdad_wordmark_and_magnet_pocket_score) + 15 * (ip_firewall_and_seo_listing_score)`
""",
    },
    # --- Next queued slots (maintaining 3 CPU + 1 GPU) ---
    {
        "id": "fb_s2_b2_p2s_h2s_chute_and_dock",
        "pack": "B",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-B2 [Pack B]: Bambu P2S & H2S Zero-Clog Poop Chute + Magnetic Hotend & Plate Dock",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_b2_p2s_h2s_chute_and_dock"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_b2_p2s_h2s_chute_and_dock"),
        "mission": r"""
MISSION (Pack B — OPP_02, Score 94.00: Day-1 Bambu P2S & H2S Accessory Gold Rush!):
Read existing `MW_214_Bambu_Purge_Cyclone_Slide_And_QuickRelease_Bin` and `MW_246_Bambu_Nozzle_Wiper_And_Hotend_Workbench_Tray` on Drive (READ-ONLY!) to inspect prior geometry/lessons, then build a flagship, zero-clog, 100% IP-safe **Bambu P2S & H2S Quick-Release Purge Chute + Modular Magnetic Hotend & Build-Plate Dock** suite!

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`build_p2s_h2s_chute_dock_suite.py`:**
   - **Part Family 1 — Zero-Clog Quick-Release Purge Chute & Sliding Catch Bin:**
     * Smooth `>= 50°` hyperbolic deflection ramp (`0` flat shelves, `0` internal ledges where poop curls snag), generous exhaust-vent relief cutout (zero thermal restriction!), integrated `8×3 mm` or `6×3 mm` recessed magnet pockets (`0.15 mm` press-fit clearance) + slide-lock dovetail quick-release bin that lifts straight off for 1-hand emptying!
     * Support-free print orientation (`0` supports!), dual-fit clearance notes for P2S & H2S rear frame geometry.
   - **Part Family 2 — Modular Magnetic Hotend, Nozzle & Dual Build-Plate Workbench Dock:**
     * Holds 4× Bambu quick-swap hotend assemblies (labeled `0.2`, `0.4`, `0.6`, `0.8` via recessed debossed text), silicone socks, Allen wrenches, scraper, AND 3× vertical `256 mm` PEI build-plate slots with chamfered lead-ins and anti-tip wide base!
     * Embossed/debossed with full **`COSPLAY / DAD 3D` Armorer's Shield (`>= 20 mm`)** on the hidden underside/rear (via `cosplaydad.cad.maker_mark` — NEVER `CD3D`!).
   - **Dual-Printer Verified `.3mf` Packs:**
     * Generates clean P2S (`256 mm`) AND A1 Mini (`180 mm` compact dock / split-dovetail chute) `.3mf` files using standard Bambu presets (`0.20mm Standard @BBL P2S` / `A1M`), verified via `plate_audit` (`0` fails) + `bambu_slice_qa` (`0` floating warnings) + `kinematic_stress` dovetail/slide clearance check (`0.000 mm³` clash)!
   - **Complete SEO-Verified Listing Draft (`MODEL_LISTING.md`):** Title `<= 50` chars targeting P2S/H2S search terms, exact `10` tags, mandatory BOM table (magnets + optional zero-magnet clip option), locked `Boost Me` copy, `Exclusive = OFF`.
2. **`benchmark_b2.py` & `test_p2s_h2s_chute_dock.py`:**
   - Verifies watertightness (`0/0/0/1`), internal ramp angle (`>= 48°` everywhere along slide path!), dovetail slide engagement clearance (`0.20–0.25 mm`), magnet pocket dimensions, P2S + A1M Bambu CLI zero-warning slices, and SEO score `>= 92`.

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all STLs watertight `0/0/0/1`, P2S + A1M `.3mf` pass `plate_audit` + `bambu_slice_qa` (`0` warnings, `0` supports), `0` VelvetCaliper leaks, Drive untouched.
- `S = 30 * (zero_clog_ramp_and_kinematic_slide_score) + 25 * (dual_p2s_a1m_slicer_and_plate_audit_score) + 25 * (hotend_plate_dock_ergonomics_and_mark_score) + 20 * (seo_bom_and_test_coverage_score)`
""",
    },
    {
        "id": "fb_s2_a3_mini_calibration_plates",
        "pack": "A",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-A3 [Pack A]: 0.2mm Support-Tuning Matrix, Split-Kit Joint & GrimDad Mark Swatch Plates",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_a3_mini_calibration_plates"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_a3_mini_calibration_plates"),
        "mission": r"""
MISSION (Pack A — Month 2 & 3 Engineering Foundation from GRIMDAD_MINIS_YEAR_PLAN.md):
Build `mini_calibration_forge.py` — a parametric generator that produces **3 print-ready GrimDad 0.2 mm & 0.4 mm calibration `.3mf` test plates** so Kevin can lock in his permanent house miniature profile in ONE single 45-minute print session!

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`mini_calibration_forge.py` — 3 Self-Labeled Calibration Plates (all watertight `0/0/0/1`, Bambu CLI verified):**
   - **Plate 1 — 0.2 mm Support-Tuning Matrix (`support_matrix_02mm`):**
     * Array of 6 miniature-scale overhanging test sculptures (miniature cape hem + outstretched hand/weapon blade + hooded chin arch) tilted at `30° / 38° / 45°` with integrated sacrificial contact nubs (`0.40, 0.50, 0.60 mm` tips) and crisp raised base index labels (`T30`, `T38`, `T45`, `N4`, `N5`, `N6`) so Kevin can grade flush-cutter removal time (`<= 5 min`) and scar score directly off the plate!
   - **Plate 2 — Asymmetric Keyed-Joint Clearance Ladder (`split_kit_joint_ladder`):**
     * 6 mated torso-socket + arm/weapon-peg pairs testing asymmetric D-key & cross-key geometry (`1.2 mm` and `1.5 mm` keys) across exact radial clearances **`0.08, 0.10, 0.12, 0.15, 0.18, 0.22 mm`** with raised numeric markings (`08..22`) + verified `0.000 mm³` interference at assembled pose via `kinematic_stress`!
   - **Plate 3 — Full `GrimDad` Wordmark Underside Deboss Swatch (`grimdad_mark_swatch`):**
     * Uses `G:\My Drive\!cosplaydad3d\00_Shared_Assets\Brand_GrimDad\02_Simplified_Silhouette\GrimDad_Wordmark_Silhouette_Black_2000w.png` (**Full `GrimDad` wordmark ONLY — NEVER `GD`!**) to generate a single flat test card containing real `32 mm` & `40 mm` miniature base pucks (with `6.2×2.2 mm` magnet pockets!) testing widths **`18, 22, 26, 32 mm`** × V-groove depths **`0.36, 0.44, 0.56 mm`** so Kevin picks the crispest PEI bed-contact recipe!
   - **Multi-Plate P2S + A1 Mini `.3mf` Packs + Printable Lab Scorecard (`CALIBRATION_SCORECARD.md`):**
     * Both P2S (`256 mm`) and A1 Mini (`180 mm`) standard-preset `.3mf`s verified via `plate_audit` (`0` fails) + `bambu_slice_qa` (`0` floating warnings) + a structured JSON/Markdown lab scorecard ready to feed directly into Print-Back Calibration!
2. **`benchmark_calibration.py` & `test_mini_calibration_plates.py`:**
   - Verifies exact key/socket clearances mathematically (bounding-box & SDF separation checks), watertightness across all generated STLs, `0` `GD` marks, and real Bambu CLI zero-warning slices!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all STLs watertight `0/0/0/1`, P2S + A1M `.3mf` pass `plate_audit` + `bambu_slice_qa`, `0` `GD` marks, Drive untouched.
- `S = 30 * (three_plate_geometry_and_clearance_precision) + 30 * (dual_p2s_a1m_slicer_and_audit_score) + 20 * (grimdad_deboss_nozzle_survival_score) + 20 * (scorecard_and_test_resilience_score)`
""",
    },
    {
        "id": "fb_s2_b3_objectiveforge_no_ams",
        "pack": "B",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-B3 [Pack B]: GrimDad ObjectiveForge 40mm No-AMS Snap-Inlay Markers & Tournament Footprints",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_b3_objectiveforge_no_ams"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_b3_objectiveforge_no_ams"),
        "mission": r"""
MISSION (Pack B — OPP_04, Score 92.50: GrimDad High-Boost Tabletop Utility!):
Inspect existing `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_506_ObjectiveForge_40mm_PopOff_Objectives_And_Rings` (READ-ONLY!) and `cosplaydad/cad/parts/paint_groove_inlay.py`, then build **`ObjectiveForge` v2 — Zero-Waste NO-AMS Snap-Inlay 40mm Objective Markers + Interlocking 3" Control Rings + Flat-Pack Tournament Terrain Footprints**!

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`build_objectiveforge_no_ams.py`:**
   - **No-AMS Snap-Inlay 40mm Objective Markers (`I`–`VI`):**
     * Separate color-coded base discs (`40.0 mm` dia, gothic bevel rim, underside full **`GrimDad` wordmark deboss `24 mm`** — NEVER `GD`!) + snap-fit contrasting Roman numeral inlay medallions (`I`, `II`, `III`, `IV`, `V`, `VI`) with chamfered `0.18 mm` press-fit snap tolerances (zero AMS purge waste, zero glue required!) + magnetic/twist pop-off centerpiece risers.
   - **Interlocking 3" (`76.2 mm` radius / `192.4 mm` outer dia from 40 mm edge!) Control Zone Rings:**
     * Clean 4-arc dovetail snap-ring sections fitting BOTH P2S (`256 mm`) AND **A1 Mini (`180 mm`)** beds (`<= 165 mm` arc chords!), thin `1.6 mm` low-profile tabletop clearance so miniatures roll smoothly across them, verified zero-clash via `kinematic_stress`.
   - **Flat-Pack Tournament Terrain Footprints (`6"×4"`, `10"×5"`, `12"×6"`):**
     * Interlocking chamfered bevel L-corner & straight frame rails (`<= 165 mm` segments so A1 Mini prints every tournament footprint!) with textured stone/trench edge bevels and full `GrimDad` underside deboss!
   - **Standard Bambu Preset `.3mf` Packs (Fixes `MW_506`'s rejected `0.16mm Optimal` preset!):**
     * Separate clearly labeled **No-AMS Multi-Plate P2S `.3mf`** + **No-AMS Multi-Plate A1 Mini `.3mf`** using `0.20mm Standard @BBL P2S` & `0.20mm Standard @BBL A1M`, verified via `plate_audit` (`0` fails) + `bambu_slice_qa` (`0` floating warnings, `0` supports)!
   - **SEO & IP-Safe Listing (`MODEL_LISTING.md`):** Title `<= 50` chars ending in `| GrimDad` (e.g. `40mm Objective Markers & Footprints | GrimDad` — 45 chars), exact `10` IP-safe tags incl. `grimdad` (`0` GW/40k/Pariah Nexus/ITC trademark hits!), locked `Boost Me` copy, `Exclusive = OFF`.
2. **`benchmark_b3.py` & `test_objectiveforge_no_ams.py`:**
   - Verifies exact 40.0 mm / 3"-radius / tournament-inch dimensions, snap-inlay radial clearances (`0.16–0.22 mm`), watertightness `0/0/0/1`, P2S + A1M Bambu CLI zero-warning slices, and `0` IP-firewall hits!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all STLs watertight `0/0/0/1`, P2S + A1M `.3mf` pass `plate_audit` + `bambu_slice_qa` (`0` warnings), `0` IP-firewall hits, `0` `GD` marks, Drive untouched.
- `S = 25 * (no_ams_snap_inlay_and_dovetail_precision) + 25 * (dual_p2s_a1m_standard_preset_slicer_score) + 25 * (footprint_and_ring_dimensional_accuracy) + 25 * (grimdad_mark_ip_firewall_and_seo_score)`
""",
    },
    {
        "id": "fb_s2_b4_geared_mini_paint_handle",
        "pack": "B",
        "wave": "A",
        "lane": "gpu",
        "title": "ForgeBlitz S2-B4 [Pack B]: GrimDad Geared 3-Jaw Mini Painting Handle + Snap-In Drybrush Palette",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_b4_geared_mini_paint_handle"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_b4_geared_mini_paint_handle"),
        "mission": r"""
MISSION (Pack B — OPP_06, Score 91.50: Hobby-Painting Cross-Community Traffic Magnet!):
Build **`GrimDad` Geared 3-Jaw Miniature Painting Handle + Snap-In Drybrush Texture Palette** — zero hardware, zero supports, zero rubber bands, clamping `25 mm` through `50 mm` miniature bases cleanly with one twist!

READ FIRST (READ-ONLY):
- `cosplaydad/cad/kinematic_stress.py`, `cosplaydad/cad/parts/mech_lego.py`, `cosplaydad/cad/parts/surface_craft_v2.py`
- `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_249_Geared_SelfCentering_Precision_Soldering_Vise` (for mechanical inspiration if helpful, READ-ONLY!)

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`build_grimdad_paint_handle.py`:**
   - **Self-Centering 3-Jaw Scroll/Pinion Chuck (`25–50 mm` Clamping Range):**
     * Fluted ergonomic pear-shaped grip (`42 mm` belly dia, `82 mm` tall, finger-rest index collar + optional snap-in steady-rest finger bridge) with **full `GrimDad` wordmark deboss (`26 mm`)** on the flat bottom base (NEVER `GD`!).
     * Twist-ring scroll/cam or 3-jaw rack-and-pinion chuck with dovetail jaw guides (`0.25 mm` running clearance) that opens smoothly from `24.5 mm` to `52.0 mm` (clamping `25, 28, 32, 40, 50 mm` beveled & round bases securely via angled undercut grip lips!).
     * **Verified Kinematics (`kinematic_stress`):** Full 0%–100% jaw travel sweep (`0.000 mm³` collision across all 21 poses!) + anisotropic Z-layer twist torque safety factor `>= 2.0`.
   - **Snap-In Multi-Zone Drybrush Texture Palette & Handle Base Stand:**
     * `140 × 100 mm` snap-together texture palette (6 distinct relief zones: gothic flagstones, riveted steel, chainmail weave, bark/stone, fine ridges, skull/rune tessellation generated via `surface_craft_v2`!) that doubles as a weighted dock for the painting handle, carrying full `GrimDad` underside wordmark.
   - **Dual-Printer Verified `.3mf` Packs + Blender Exploded/Studio Renders:**
     * P2S (`256 mm`) AND A1 Mini (`180 mm`) `.3mf` packs (`0.20mm Standard @BBL P2S` / `A1M`, `0` supports, `0` Bambu CLI floating warnings, `0` `plate_audit` fails).
     * Render a crisp Blender OPTIX exploded + assembled studio proof sheet (`acquire_blender_gpu_lock()`) inside `{scratch_dir}` and visually inspect with `read_file`!
     * SEO-verified `MODEL_LISTING.md` (`Geared Mini Painting Handle & Palette | GrimDad` — 47/50 chars, exact 10 IP-safe tags incl. `grimdad`, `Exclusive = OFF`, `Boost Me` standard).
2. **`benchmark_b4.py` & `test_grimdad_paint_handle.py`:**
   - Tests 25/32/40/50 mm dummy base clamping geometry, 21-pose kinematic sweep, anisotropic strength, watertightness `0/0/0/1`, P2S+A1M Bambu CLI zero-warning slices, and IP firewall `0` hits!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, 21-pose kinematic sweep `0` clash, P2S+A1M `.3mf` pass `plate_audit` + `bambu_slice_qa` (`0` warnings, `0` supports), `0` IP hits, `0` `GD` marks, Blender proof sheet inspected.
- `S = 30 * (kinematic_3jaw_range_and_strength_score) + 25 * (dual_p2s_a1m_slicer_score) + 25 * (drybrush_palette_and_visual_craft_score) + 20 * (grimdad_mark_ip_and_seo_score)`
""",
    },
    # --- Pack C starts rolling in alongside Pack B5 & Pack D ---
    {
        "id": "fb_s2_c2_emberstage_5angle_gate",
        "pack": "C",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-C2 [Pack C]: EmberStage Pi 5 Guided 5-Angle Capture Gate & Pre-Ingest QA",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_c2_emberstage_5angle_gate"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_c2_emberstage_5angle_gate"),
        "mission": r"""
MISSION (Pack C — Close the Physical-to-Digital Photo Loop):
Build `emberstage_capture_gate.py` + `emberstage_console_ui.html` — a real, zero-bloat local Pillow/NumPy **5-Angle Guided Capture & Pre-Ingest QA Engine** that runs right on the EmberStage Pi 5 (and locally on Windows before `cd3d audit`) so Kevin NEVER leaves the light booth missing an angle or with a stationary turntable!

READ FIRST (READ-ONLY):
- `cosplaydad/media/emberstage_ingest.py`
- `cosplaydad/publishing/audit_rules_v2.py` (check exact `gallery_real_photo_viewpoints` distinct-viewpoint clustering logic!)
- `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_501_Wilds_And_Trench_10pc_Scatter_Pack\07_Real_Print_Photos` & `MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack\07_Real_Print_Photos` (READ-ONLY real benchmarks!)

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`emberstage_capture_gate.py`:**
   - **5-Slot Guided Shoot Checklist:** (`1: Hero 3/4`, `2: Opposite/Rear`, `3: Scale/Top Overhead`, `4: Detail Macro`, `5: Build-Plate / Functional Demo`).
   - **Real Optical & Motion Telemetry (pure Pillow + NumPy, Pi 5 ARM64 friendly — `< 150 ms/photo`):**
     * Sharpness / focus blur score (Laplacian variance + edge sharpness on foreground subject mask, ignoring clean studio backdrop!).
     * Exposure & highlight/shadow clipping check (blown-out white highlights vs crushed darks).
     * Upright EXIF orientation check + hero frame-fill estimator (`75–85%` cover-readiness indicator!).
     * **Turntable Motion / Duplicate-Angle Detector:** Computes perceptual hash + foreground HOG/orb/structural similarity across frames in a shoot so a stationary turntable (6 near-identical frames like `MW_503`'s `NEW0024` shoot!) triggers an IMMEDIATE **`TURNTABLE_STUCK_DUPLICATE`** red alert instead of passing!
     * **Viewpoint Distinctness Gate:** Guarantees `>= 3` genuinely distinct camera angles across `4–5` upright photos — mathematically aligned with `audit_rules_v2.py` so a Green shoot in EmberStage is guaranteed to pass `cd3d audit --v2`!
2. **`emberstage_console_panel.py` (FastAPI/Flask blueprint + self-contained mobile/Pi-5 dark UI):**
   - Clean touch-friendly 5-slot checklist showing live Green/Amber/Red badges per slot, sharpness/exposure/distinctness meter, `"READY TO UNLOAD BOOTH"` gate banner, and 1-click JSON shoot manifest export (`shoot_gate_report.json`) consumed by `emberstage_ingest.py`!
   - JS syntax verified via `node --check`.
3. **`benchmark_c2.py` & `test_emberstage_capture_gate.py`:**
   - Benchmarks on real read-only Drive photo sets (`MW_501`, `MW_503`, `MW_304B`) PLUS synthetic failure traps (blurred photo, overexposed washout, 6 identical stationary-turntable copies, upside-down EXIF, missing angles), verifying `100%` trap recall and `< 150 ms` per image!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, JS `node --check` 0 errors, catches 100% of blur/exposure/stationary-turntable/low-angle traps, passes valid real Drive shoots, Drive untouched.
- `S = 30 * (optical_and_stationary_turntable_trap_accuracy) + 25 * (audit_v2_viewpoint_alignment_score) + 20 * (pi5_latency_and_real_drive_bench_score) + 25 * (console_ui_api_and_js_cleanliness)`
""",
    },
    {
        "id": "fb_s2_c3_studio_policy_and_calibration",
        "pack": "C",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-C3 [Pack C]: Single studio_policy.yaml + Empirical Print-Back Calibration Engine",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_c3_studio_policy_and_calibration"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_c3_studio_policy_and_calibration"),
        "mission": r"""
MISSION (Pack C — Prevent Complexity Collapse + Close Empirical Hardware Calibration):
Build TWO clean, rock-solid platform foundations ready for Wave-B promotion into `cosplaydad/`:

READ FIRST (READ-ONLY):
- `AGENTS.md`, `G:\My Drive\!cosplaydad3d\11_Muse_Antigravity_Exchange\DECISIONS.md`, `GRIMDAD_BRAND_SHEET.md`
- `cosplaydad/publishing/audit_rules_v2.py`, `cosplaydad/cad/maker_mark.py`, `cosplaydad/media/grimdad_lockup.py`
- `cosplaydad/ops/idle_printer_scheduler.py` & `cosplaydad/ops/scheduler/` (just promoted by Stage 1!)

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`studio_policy.yaml` + `studio_policy.py` (Single Machine-Readable Source of Truth):**
   - Encodes EVERY standing Kevin ruling in one versioned, schema-validated YAML/JSON spec:
     * `makerworld.exclusive_allowed: false`
     * `makerworld.title_max_chars: 50`, `makerworld.exact_tag_count: 10`, `makerworld.boost_title_locked: "Boost Me"`, `makerworld.boost_message_max_chars: 500`
     * `presets.allowed_standard: ["0.20mm Standard @BBL P2S", "0.20mm Standard @BBL A1M"]` + 0.2mm mini tier rules
     * `maker_marks`: CosplayDad3D (`COSPLAY / DAD 3D`, `>= 20 mm`, `CD3D` banned) vs GrimDad (`GrimDad` full wordmark ONLY, `24–40 mm` @ 0.4mm / `18–22 mm` @ 0.2mm, `GD` banned on physical 3D prints!)
     * `grimdad`: title formula `[Searchable Words] [Scale] | GrimDad`, lockup `8.8%` bottom-left, blue-only (no orange), `grimdad` required tag, MakerWorld free-only, zero 3rd-party game names
     * `firewall.velvetcaliper`: blocked paths (`MW_100`..`MW_117`, `!VelvetCaliper`), blocked tokens (`VelvetCaliper`, `Nora`, `cults3d`, `accessories.html`)
     * `covers`: Web `2400x1800`, App `1800x2400`, hero height `75–85%`, IG `1440x1920`, `>= 4` upright real photos spanning `>= 3` viewpoints
     * `ports`: Command Center `5055`, Forge Studio `5056`, Gem Image Studio `5050`
   - Includes `audit_repo_policy_drift()` — read-only drift scanner that checks key studio modules (`audit_rules_v2.py`, `maker_mark.py`, `grimdad_lockup.py`, `mw_seo_engine.py`, `forge_studio/server.py`) against `studio_policy.yaml` and flags any hard-coded disagreement!
2. **`printback_calibration.py` (Empirical Printer & Filament Clearance Calibration Engine):**
   - Ingests `print_feedback.jsonl` (compatible with Stage 1's `idle_printer_scheduler`!) and computes Bayesian/EWMA shrinkage-calibrated multipliers & offsets per `(printer, nozzle_mm, material_family)`:
     * `time_multiplier` (e.g., P2S actual vs sliced estimate) & `grams_multiplier`
     * `clearance_offset_mm` (e.g., Silk PLA press-fit +0.05 mm looser, Matte PLA -0.02 mm, PETG stringing clearance)
     * `overhang_safe_deg` & `min_wall_mm` empirical limits
   - Exposes `get_calibrated_clearance(base_mm, printer="p2s", material="PLA Silk", joint_type="dovetail")` and `get_calibrated_print_time(est_hours, printer="p2s")` for `dfam`, `printcraft_optimizer`, and `idle_printer_scheduler`!
   - Includes synthetic + realistic multi-week print-back convergence benchmarks proving outlier resistance and deterministic clamping!
3. **`benchmark_c3.py` & `test_policy_and_calibration.py`.**

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, policy YAML round-trips cleanly with strict schema validation, drift scanner runs read-only against real repo with 0 crashes, calibration math passes outlier/convergence/clamp invariants.
- `S = 30 * (policy_schema_completeness_and_validation) + 25 * (live_repo_drift_audit_accuracy) + 25 * (printback_calibration_convergence_and_safety) + 20 * (stage1_scheduler_compatibility_and_docs)`
""",
    },
    {
        "id": "fb_s2_c1_media_cover_autolab",
        "pack": "C",
        "wave": "A",
        "lane": "gpu",
        "title": "ForgeBlitz S2-C1 [Pack C]: Media & Cover AutoLab (domain='media') Blind A/B/C Tournament",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_c1_media_cover_autolab"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_c1_media_cover_autolab"),
        "mission": r"""
MISSION (Pack C — Attack the 38% Zero-Download Rate & 0.06% Conversion Leak!):
Build `media_cover_autolab.py` — AutoLab's **`domain="media"`** automated cover & exploded-reel hook tournament engine that generates 3 genuinely distinct cover candidates per model, grades them objectively (CV + WCAG contrast + 120px thumbnail legibility + hero-height 75–85% + zero text/hero collision + GrimDad/CosplayDad brand rules), and picks a verified winner BEFORE publishing!

READ FIRST (READ-ONLY):
- `cosplaydad/media/cover_style_engine.py`, `wearable_cover_v2.py`, `grimdad_lockup.py`, `exploded_reel_studio.py`
- `cosplaydad/publishing/audit_rules_v2.py` (cover hero framing & thumbnail checks)
- `cosplaydad/labs/autolab/judge.py` (blind shuffled tournament pattern)

REAL READ-ONLY DRIVE BENCHMARKS (emit ALL generated covers/sheets strictly in `{scratch_dir}`!):
1. GrimDad Terrain: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_501_Wilds_And_Trench_10pc_Scatter_Pack\07_Real_Print_Photos`
2. Wearable Mask: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\07_Real_Print_Photos\01_EmberStage_HERO_0deg_painted_sculpted_3_4_4x3_2400x1800.jpg`
3. Kinetic Prop / Lamp: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_94_Kinetic_Blooming_Lotus_Tea_Lamp\MakerWorld_Ready\03_RealLife_1_OpenBloom_Studio_4x3.jpg`

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`media_cover_autolab.py`:**
   - **3-Variant Candidate Generator (`generate_cover_variants`):** Given a real hero photo + model metadata (CosplayDad3D or GrimDad), produces 3 structurally distinct Web `2400×1800` + App `1800×2400` variants (e.g., *Left-Split Editorial*, *Clean Edge-to-Edge Studio Dramatic*, *High-Contrast Callout/Badge Focus* — respecting GrimDad `8.8%` bottom-left lockup & blue-only rule on GrimDad models!).
   - **Objective Visual & Optical Critic (`score_cover_candidate`):** Measures real pixel metrics:
     * Exact canvas dimensions (`2400×1800` / `1800×2400`)
     * Subject hero bounding-box fill ratio (`75–85%` peak score, hard penalty for clipping or `< 65%` tiny product)
     * Text-to-hero overlap pixels (`0%` target) & WCAG headline/subtitle contrast ratio (`>= 7.0:1`)
     * **`120 px` Mobile Thumbnail Readability Score:** Downsamples to native `120×90` & `120×160`, measures headline edge-contrast sharpness, silhouette figure-ground separation, and lockup clarity!
     * Brand rule compliance (`0` orange pixels in GrimDad lockup/accents, exact `7–9%` lockup height).
   - **Shuffled Blind Tournament + Contact Proof Sheet (`run_cover_tournament`):** Produces anonymized `A/B/C` + `120 px` thumbnail comparison proof sheets (`<= 1600 px`) in `{scratch_dir}`, records transparent winner rationale + `tournament_report.json`, and supports visually inspecting the proof sheet with `read_file` to iterate layout craft!
2. **`benchmark_media_autolab.py` & `test_media_cover_autolab.py`:**
   - Runs real 3-variant Web+App tournaments across all 3 Drive benchmarks + adversarial bad-cover traps (clipped hero, low-contrast text, overlapping title, wrong GrimDad orange badge) proving fail-closed rejection!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all winning covers exact `2400×1800` & `1800×2400` with `75–85%` hero height & `>= 7:1` contrast, catches 100% of bad-cover traps, visual proof sheet verified via `read_file`, Drive untouched.
- `S = 30 * (real_drive_3model_tournament_quality) + 25 * (adversarial_bad_cover_trap_detection) + 25 * (120px_readability_and_hero_framing_precision) + 20 * (grimdad_brand_and_autolab_hook_cleanliness)`
""",
    },
    {
        "id": "fb_s2_c4_crosspost_and_web_leadgen",
        "pack": "C",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-C4 [Pack C]: Printables/Thangs Cross-Post Packager + Web Drop-Alert Lead Capture",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_c4_crosspost_and_web_leadgen"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_c4_crosspost_and_web_leadgen"),
        "mission": r"""
MISSION (Pack C — Leverage Exclusive = OFF Across Printables/Thangs + Capture Direct Web Audience!):
Build TWO decoupled distribution engines inside `{code_dir}` (zero live deploys, Drive & `pwa_public/` 100% read-only during Wave A!):

READ FIRST (READ-ONLY):
- `pwa_public/index.html`, `pwa_public/links.html`, `pwa_public/analytics.js`, `cosplaydad/seo/pwa_seo_compiler.py`, `cosplaydad/seo/links_hub_seo.py`
- `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_64_Dragon_Shield_Door_Knocker` & `MW_501_Wilds_And_Trench_10pc_Scatter_Pack` & `MW_304B_Jester_Mask_Only` (READ-ONLY!)

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`crosspost_packager.py` (Printables & Thangs Distribution Packager):**
   - Reads any verified MakerWorld package on Drive (read-only!) and compiles clean, platform-native staged bundles inside `{scratch_dir}/crosspost_out/<model>/`:
     * **`Printables_Ready/`:** Clean Markdown description (automatically strips MakerWorld-specific `"Boost Me"`, `"Bambu Handy"`, `"MakerWorld Exclusive"` language, keeps verified BOM + exact printer specs + `@CosplayDad3D` / `GrimDad` attribution + UTM-tagged link back to `cosplaydad3d.web.app`), verified raw STLs manifest, clean 4:3 photos/covers, Printables category + tag map, and license note (CC-BY-NC-SA / Standard free personal use, matching `Exclusive = OFF`).
     * **`Thangs_Ready/`:** Search-first Thangs title (`<= 80` chars), clean description, STL manifest, UTM attribution link, and zero MakerWorld jargon.
     * **Strict Safety Gate:** Hard-blocks any `VelvetCaliper` / `MW_100–117` / `SHELVED` / `WITHDRAWN` / `PRIVATE_GIFT` model (`0` leaks!) and blocks any GW/3rd-party trademark on GrimDad models!
2. **`web_leadgen_blueprint.py` + `drop_alert_widget.html` / `drop_alert_widget.js`:**
   - Designs a clean, zero-cookie, GDPR/privacy-friendly **"Get Notified on Free CosplayDad3D & GrimDad Drops"** component (supporting track opt-ins: `Cosplay Props & Armor`, `GrimDad Tabletop & Minis`, `Kinetic & Mechanical`) backed by a drop-in Firestore `drop_subscribers` write-only rule patch (`firestore_rules_leadgen_patch.rules` — allowing validated email create, forbidding public read/list!) + optional JSON/CSV export helper + UTM source capture!
   - Validates JS via `node --check`, tests responsive DOM/accessibility markup, zero personal-name leaks (`Kevin McKinney` = `0`), zero `accessories.html` / VelvetCaliper bleed!
3. **`benchmark_c4.py` & `test_crosspost_and_leadgen.py`:**
   - Runs real staged cross-post compilation across `MW_64`, `MW_501`, and `MW_304B` into `{scratch_dir}`, proves `0` MakerWorld-jargon leaks in Printables/Thangs outputs, proves VelvetCaliper/private hard-block, validates Firestore security rules + JS syntax!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, JS `node --check` 0 errors, `0` VelvetCaliper/private leaks, `0` MakerWorld jargon leaks in Printables/Thangs descriptions, Drive & `pwa_public/` untouched.
- `S = 35 * (printables_thangs_packager_quality_on_3_real_models) + 25 * (firewall_and_jargon_sanitizer_precision) + 25 * (web_leadgen_widget_js_and_firestore_rules_quality) + 15 * (utm_attribution_and_wave_b_cleanliness)`
""",
    },
    # --- Pack D + Pack B5 ---
    {
        "id": "fb_s2_d1_autolab_domain_mechanism",
        "pack": "D",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-D1 [Pack D]: AutoLab domain='mechanism' Closed-Loop Kinematic & Compliant Foundry",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_d1_autolab_domain_mechanism"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_d1_autolab_domain_mechanism"),
        "mission": r"""
MISSION (Pack D — Expand AutoLab Into Your Highest-Traction Zero-IP-Risk Domain!):
Build `autolab_mechanism_domain.py` — a genuine closed-loop **AutoLab `domain="mechanism"`** synthesis + physics/slicer optimization engine that takes a parametric mechanism spec, sweeps clearances & geometry parameters autonomously against `kinematic_stress`, compliant PLA strain (`< 2.0%`), anisotropic Z-layer strength, and real `bambu_slice_qa` PIP bridging until a zero-clash, zero-support, zero-fuse champion converges!

READ FIRST (READ-ONLY):
- `cosplaydad/labs/autolab/ferrari_verifiers.py`, `ferrari_bridge.py`, `session.py`, `pipelines.py` (including fresh Stage-1 additions!)
- `cosplaydad/cad/kinematic_stress.py`, `cosplaydad/cad/parts/mech_lego.py`, `cosplaydad/cad/bambu_slice_qa.py`, `cosplaydad/cad/pack_3mf.py`

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`autolab_mechanism_domain.py`:**
   - **Closed-Loop Mutation + Verification Engine (`MechanismAutoLabRunner`):**
     * Evaluates candidate multi-part / print-in-place mechanism builds across:
       1. **21-Pose Kinematic Clearance Sweep:** Verifies `0.000 mm³` solid interpenetration across 0%→100% range-of-motion AND minimum running clearance `>= 0.22 mm` (`<= 0.55 mm` so parts don't rattle loose!).
       2. **Compliant Flexure Strain Solver:** Ensures PLA living-hinge / spring-finger peak bending strain `< 2.0%` (preventing plastic creep/snap!).
       3. **Anisotropic FDM Z-Layer Stress Check:** Safety factor `>= 2.0` under realistic hand-torque / snap loads considering weaker interlayer Z-adhesion.
       4. **Real Bambu CLI PIP Printability Gate:** Slices in `bambu_slice_qa` (`0` floating warnings, `0` supports, fits both P2S & A1 Mini!).
     * **Deterministic Auto-Repair Mutator:** When a round fails (e.g., tight gear backlash, over-strained spring beam, floating overhang), automatically computes the parameter adjustment (backlash `+delta`, beam thickness/length ratio, chamfer overhang angle) and re-verifies in a real closed loop!
   - **3 Reference Mechanism Families Proven End-to-End:**
     1. *6-Blade Twist Iris Shutter* (gear + cam-pin kinematic sweep)
     2. *Compliant Snap-Latch Cosplay Clasp* (PLA flexure strain `< 2.0%` + pull load)
     3. *Detent Ratchet Gear Wheel* (compliant pawl + tooth backlash sweep)
     Each emits verified watertight STLs + A1 Mini/P2S `.3mf`s in `{scratch_dir}`!
2. **`benchmark_d1.py` & `test_autolab_mechanism_domain.py`:**
   - Deliberately starts each of the 3 reference families from a **flawed R0 seed** (colliding gear clearance or >3% strain beam) and proves `MechanismAutoLabRunner` autonomously mutates & converges all 3 to `0` clash, `< 2%` strain, `SF >= 2.0`, and `0` Bambu CLI warnings!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all 3 flawed R0 seeds converge autonomously to passing champions (`0` clash, `< 2%` strain, `0` Bambu CLI warnings), Drive & `cosplaydad/` untouched.
- `S = 35 * (three_family_autonomous_convergence_rate) + 25 * (kinematic_and_compliant_physics_accuracy) + 20 * (bambu_cli_pip_zero_warning_score) + 20 * (autolab_ferrari_integration_cleanliness)`
""",
    },
    {
        "id": "fb_s2_b5_dragonforge_wall_hardware",
        "pack": "B",
        "wave": "A",
        "lane": "gpu",
        "title": "ForgeBlitz S2-B5 [Pack B]: DragonForge Gothic Hidden-Cleat Key & Coat Rack Suite (MW_64 Sequel)",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_b5_dragonforge_wall_hardware"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_b5_dragonforge_wall_hardware"),
        "mission": r"""
MISSION (Pack B — OPP_09, Score 89.25: Direct Sequel to Your #2 All-Time Hit `MW_64` Dragon Door Knocker!):
Build **`DragonForge` Gothic Hidden-Cleat Key & Coat Rack Suite** — high-craft dark-fantasy functional wall hardware with zero visible screws, articulated dragon-scale drop-ring accents, and engineered horizontal-grain load strength!

READ FIRST (READ-ONLY):
- `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_64_Dragon_Shield_Door_Knocker` & `MW_60_Flins_Lantern_Wall_Hook` (READ-ONLY reference for hidden French-cleat wall mount pattern!)
- `cosplaydad/cad/parts/surface_craft_v2.py`, `cosplaydad/cad/kinematic_stress.py`, `cosplaydad/cad/maker_mark.py`, `cosplaydad/cad/bambu_slice_qa.py`

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`build_dragonforge_wall_hardware.py`:**
   - **Suite Part 1 — 4-Hook Gothic Dragon Crest Key & Leash Rack (`235 × 95 mm` P2S 1-piece + `170 mm` 3-hook A1 Mini edition!):**
     * Layered gothic heraldic crest plaque with dragon-scale relief (`surface_craft_v2`), chamfered bevel framing, and 4 curved talon-style hooks printed in strong load-bearing grain orientation (or keyed dovetail snap-in hooks printed flat on their side for maximum XY-perimeter shear strength!).
     * Hidden rear **45° French-cleat wall bracket** (countersunk `#8` drywall screw slots + command-strip flat zone; slides down `12 mm` onto cleat with `0.25 mm` precision lock — zero visible screws from the front!).
     * Debossed **`COSPLAY / DAD 3D` Armorer's Shield (`>= 20 mm`)** on the flat rear wall face (`cosplaydad.cad.maker_mark` — NEVER `CD3D`!).
   - **Suite Part 2 — Single Heavy-Duty Articulated Dragon-Ring Coat / Prop / Cape Hook:**
     * Articulated swing ring + rigid cape hook on matching hidden French cleat, verified for `>= 5 kg` static hang load via `kinematic_stress` anisotropic FDM solver!
   - **Dual-Printer `.3mf` Packs + Blender Studio Proof Sheet:**
     * Standard-preset P2S (`256 mm`) + A1 Mini (`180 mm`) `.3mf`s verified via `plate_audit` (`0` fails) + `bambu_slice_qa` (`0` floating warnings, `0` supports!).
     * Blender OPTIX front + 3/4 + rear cleat + exploded studio render sheet (`acquire_blender_gpu_lock()`) in `{scratch_dir}`, visually inspected with `read_file`!
     * SEO-verified `MODEL_LISTING.md` (`<= 50` chars, exact 10 tags, BOM table, locked `Boost Me` copy, `Exclusive = OFF`).
2. **`benchmark_b5.py` & `test_dragonforge_wall_hardware.py`.**

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all STLs watertight `0/0/0/1`, P2S+A1M `.3mf` pass `plate_audit` + `bambu_slice_qa` (`0` warnings, `0` supports), `SF >= 2.5` at 5 kg hook load, Blender proof sheet visually inspected, Drive untouched.
- `S = 30 * (french_cleat_and_hook_strength_score) + 25 * (dual_p2s_a1m_slicer_score) + 25 * (sculptural_relief_and_visual_craft_score) + 20 * (maker_mark_seo_and_bom_score)`
""",
    },
    {
        "id": "fb_s2_d3_community_strap_buckles",
        "pack": "D",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-D3 [Pack D]: #1 Community Request — Parametric Cosplay Armor Strap Buckles Suite",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_d3_community_strap_buckles"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_d3_community_strap_buckles"),
        "mission": r"""
MISSION (Pack D — Fulfills Your #1 Open Builder Support Community Request: "Parametric Cosplay Armor Strap Buckles"!):
Build a bulletproof, zero-hardware **Parametric Cosplay Armor Strap Buckles, Tri-Glides & Wig-Safe Clasp Suite** combining an OpenSCAD MakerWorld Customizer (`cosplay_armor_buckles_customizer.scad`) WITH Ready-Plates-First P2S & A1 Mini `.3mf` packs!

READ FIRST (READ-ONLY):
- `cosplaydad/cad/mask_buckle.py` (existing v2.0 mask buckle DNA!)
- `cosplaydad/cad/ready_plate_factory.py`, `cosplaydad/cad/suite_plate_bridge.py` (just graduated in Stage 1!), `cosplaydad/cad/kinematic_stress.py`, `cosplaydad/cad/bambu_slice_qa.py`, `cosplaydad/cad/maker_mark.py`

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`cosplay_armor_buckles_customizer.scad` (MakerWorld Parametric Model Maker Ready):**
   - Clean Customizer sliders (`// [min:step:max]`):
     * Webbing width: `19 mm (3/4")`, `25.4 mm (1")`, `38 mm (1.5")`, `50.8 mm (2")` (or custom `12–60 mm`)
     * Webbing thickness: `1.5–4.0 mm` (nylon webbing, leather, elastic)
     * Buckle style: `Quick-Release Side-Release`, `Low-Profile Armor Slide-Lock`, `Tri-Glide Adjuster`, `Curved Bracer/Pauldron Anchor Loop`, `Wig-Safe Hidden Hair-Clip Anchor`
     * Aesthetic trim: `Clean Tactical`, `Gothic Chamfer`, `Elven Ribbed`
     * Fit clearance slider (`0.18–0.35 mm`, default `0.24 mm`)
   - **Boundary Fuzz-Verified:** Passes OpenSCAD compilation & `0/0/0/1` watertight manifold audit across ALL min/default/max/style boundary combinations!
2. **`build_buckles_ready_plates.py`:**
   - Compiles **Ready-Plates-First** multi-plate `.3mf` packs for BOTH P2S (`256 mm`) AND A1 Mini (`180 mm`) (`Plate 1: 1" Universal Cosplay Starter Pack`, `Plate 2: 3/4" Mask & Bracer Kit`, `Plate 3: 1.5" Heavy Armor Harness Kit`, `Plate 4: 2" Belt & Pauldron Rig`, `Plate 5: Wig-Safe Clasp Kit`) using `0.20mm Standard @BBL P2S` / `A1M`, verified via `plate_audit` (`0` fails) + `bambu_slice_qa` (`0` floating warnings, `0` supports)!
   - **Physics Verified (`kinematic_stress`):** Compliant side-release spring prong bending strain `< 2.0%` at full pinch deflection + tensile strap pull safety factor `>= 2.5` (printed flat for continuous XY perimeters!) + `0.000 mm³` insertion clearance clash!
   - Full `COSPLAY / DAD 3D` shield on `1.5"`/`2"` buckle backs where `>= 20 mm` flat space exists; smaller sizes left clean (never `CD3D`!).
   - Complete `MODEL_LISTING.md` (`<= 50` chars, exact 10 tags, BOM = `Hardware: NONE`, locked `Boost Me` copy, `Exclusive = OFF`).
3. **`benchmark_d3.py` & `test_community_strap_buckles.py`.**

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, OpenSCAD boundary fuzz matrix 100% watertight `0/0/0/1`, prong strain `< 2.0%`, P2S+A1M `.3mf` pass `plate_audit` + `bambu_slice_qa` (`0` warnings, `0` supports), Drive untouched.
- `S = 30 * (openscad_fuzz_matrix_watertight_rate) + 25 * (spring_prong_strain_and_pull_strength_score) + 25 * (dual_p2s_a1m_ready_plates_slicer_score) + 20 * (seo_bom_and_customizer_ux_score)`
""",
    },
    {
        "id": "fb_s2_d2_autolab_wearable_armor_suite",
        "pack": "D",
        "wave": "A",
        "lane": "gpu",
        "title": "ForgeBlitz S2-D2 [Pack D]: AutoLab domain='wearable' + Full-Body Articulated Armor Suite Generator",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_d2_autolab_wearable_armor_suite"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_d2_autolab_wearable_armor_suite"),
        "mission": r"""
MISSION (Pack D — Core Cosplay Brand Moat!):
Build `autolab_wearable_armor_suite.py` — expanding AutoLab's **`domain="wearable"`** + `cosplaydad.cad.ergonomics` + `cosplaydad.cad.armor` into a **Matched Full-Body Articulated Cosplay Armor Suite Generator** (Helmet/Half-Mask + Articulated 3-Lame Pauldron + Forearm Bracer + Shin Greave + Plate-1 9-Min Fit-Rings) parametrically scaled to any cosplayer's body measurements!

READ FIRST (READ-ONLY):
- `cosplaydad/cad/ergonomics/` (`__init__.py`, `engine.py`, and submodules)
- `cosplaydad/cad/armor/` & `cosplaydad/forge/` (body specs, fit rings, carriers)
- `cosplaydad/labs/autolab/ferrari_verifiers.py`, `cosplaydad/cad/maker_mark.py`, `cosplaydad/cad/bambu_slice_qa.py`

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`autolab_wearable_armor_suite.py`:**
   - **Unified Cosplayer Body Profile (`CosplayerBodySpec`):** Supports presets (`Adult S`, `Adult M`, `Adult L`, `Adult XL`) + exact custom measurements (`head_circ_mm`, `wrist_circ_mm`, `forearm_circ_mm`, `bicep_circ_mm`, `shoulder_span_mm`, `calf_circ_mm`, `shin_len_mm`).
   - **4-Piece Matched Articulated Kit Generator (100% IP-safe Dark-Fantasy Gothic Ribbed DNA):**
     1. *Vented Visor Half-Mask / Crown Brow* (with eye-FOV & breathing clearance check)
     2. *3-Lame Articulated Shoulder Pauldron* (nested overlapping lames verified at **`0° → 110°` arm-raise flexion** with `0.000 mm³` lame-to-lame or mannequin clash!)
     3. *Contoured Forearm Bracer* (blind inner-bore `1"` strap slots, anatomical taper, `COSPLAY / DAD 3D` inner shield `>= 20 mm`)
     4. *Anatomical Shin Greave* (split cleanly for `256 mm` P2S & `180 mm` A1 Mini beds with Goldilocks dovetail keys + `1"` blind strap slots!)
   - **Automatic Plate-1 9-Min Fit-Ring Generator:** Generates matched 9-minute cross-section fit-test rings (wrist, forearm, calf, brow) for Plate 1 of the kit!
   - **Closed-Loop Wearable AutoLab Verifier (`WearableAutoLabEvaluator`):** Scores mannequin clearance (`>= 3.5 mm`, `0.000 mm³` collision across S/M/L/XL), `0°→110°` lame articulation, hidden strap-slot wall strength (`>= 3.0 mm`), total print weight, and real P2S + A1 Mini `bambu_slice_qa` (`0` floating warnings)!
   - **Blender OPTIX Mannequin-Mounted Multi-Angle Proof Sheet** (`acquire_blender_gpu_lock()`) in `{scratch_dir}`, visually inspected via `read_file`!
2. **`benchmark_d2.py` & `test_wearable_armor_suite.py`.**

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all 4 armor pieces + fit rings watertight `0/0/0/1`, `0.000 mm³` mannequin & `0°→110°` flexion collision, P2S+A1M `.3mf` pass `plate_audit` + `bambu_slice_qa`, Blender proof sheet inspected, Drive untouched.
- `S = 30 * (mannequin_and_110deg_flexion_clearance_score) + 25 * (dual_p2s_a1m_slicer_and_fitring_score) + 25 * (visual_craft_and_matched_silhouette_score) + 20 * (parametric_s_to_xl_scaling_and_autolab_hook)`
""",
    },
    # --- Pack E (Backlog Unblocker — runs AFTER Stage 1's suite_plate_bridge & audit_v2 are integrated!) ---
    {
        "id": "fb_s2_e1_grimdad_ready_plates_overhaul",
        "pack": "E",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-E1 [Pack E]: OPP_01 (96.75) GrimDad Ready-Plates-First Live Overhaul Packs (SCAD_01..03)",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_e1_grimdad_ready_plates_overhaul"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_e1_grimdad_ready_plates_overhaul"),
        "mission": r"""
MISSION (Pack E — OPP_01, Score 96.75 — THE #1 RANKED OPPORTUNITY IN THE ENTIRE STUDIO!):
Your live GrimDad `SCAD_01` Miniature Bases (`3713706`) ALREADY ranks #1 in relevance on MakerWorld, yet converts poorly on Bambu Handy mobile because its default profile is a 4-piece sampler instead of **20+ pre-filled single-size ready-to-print plates**!
Build `build_grimdad_overhaul_plates.py` — using your freshly graduated `cosplaydad/cad/suite_plate_bridge.py` + `ready_plate_factory.py` + `bambu_slice_qa.py` — to generate the ACTUAL drop-in **Ready-Plates-First `.3mf` Overhaul Packs** for all 3 live listings (staged strictly inside `{scratch_dir}/staged_overhaul_packs/` — Drive 100% READ-ONLY until Kevin approves upload!):

READ FIRST (READ-ONLY):
- `generators/tabletop_scad_suite/` (find exact `.scad` files for `SCAD_01` Miniature Bases, `SCAD_02` Movement Trays, `SCAD_03` Base Size Converters!)
- `cosplaydad/cad/ready_plate_factory.py`, `cosplaydad/cad/suite_plate_bridge.py`, `cosplaydad/cad/plate_audit.py`, `cosplaydad/cad/bambu_slice_qa.py`
- `G:\My Drive\!cosplaydad3d\07_Universal_Tabletop_Base_And_Tray_Suite\` (READ-ONLY!)

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`build_grimdad_overhaul_plates.py`:**
   - **Pack 1 — `SCAD_01` (`3713706`) Miniature Bases Ready-Plates-First (P2S + A1 Mini):**
     * Multi-plate `.3mf` with **>= 12 pre-filled single-size squad plates** (e.g., Plate 1: 20× `25 mm` Round; Plate 2: 20× `28.5 mm` Round; Plate 3: 20× `32 mm` Round; Plate 4: 12× `40 mm` Round; Plate 5: 8× `50 mm` Round; Plate 6: 6× `60 mm` Round; Plate 7: `80 mm` + `90 mm` + `100 mm`; Plate 8: `60×35 mm` & `75×42 mm` Cavalry Ovals; Plate 9: `90×52 mm` & `105×70 mm` Monster Ovals; Plate 10: `120×92 mm` Large Oval; Plate 11: Square `25/30/40 mm` Rank-and-Flank; Plate 12: Mixed Skirmish Squad) — BOTH P2S (`256 mm`) AND A1 Mini (`180 mm` scaled plate counts that strictly fit `<= 172 mm` w/ zero brim overflow!)
   - **Pack 2 — `SCAD_02` (`3714475`) Movement Trays Ready-Plates-First (P2S + A1 Mini):**
     * Pre-filled popular squad trays (`5-man` & `10-man` trays for `25 mm`, `28.5 mm`, `32 mm`, `40 mm` bases, staggered + ranked layouts) for BOTH P2S & A1 Mini!
   - **Pack 3 — `SCAD_03` (`3714660`) Base Size Converters Ready-Plates-First (P2S + A1 Mini):**
     * Pre-filled popular adapter ring plates (`25→28.5 mm`, `25→32 mm`, `28.5→32 mm`, `32→40 mm`, `40→50 mm`, `25mm Sq→30mm Sq`) for BOTH P2S & A1 Mini!
   - **Mandatory Verification on EVERY Generated `.3mf`:**
     * Standard Bambu presets ONLY (`0.20mm Standard @BBL P2S` / `A1M`, valid untouched linked filament-slot arrays so Bambu Studio never OOMs!).
     * Passes `plate_audit` (`0` fails, every object clickable & grounded) + `bambu_slice_qa` (`0` floating warnings, `0` supports!) + renders `*_PlateAudit_3D.jpg`!
     * Generates additive-only Cooper profile upload briefs (`OVERHAUL_UPLOAD_BRIEF.md`) with exact plate-by-plate grams/times, ZERO title/slug churn, `Exclusive = OFF`, and `0` IP-firewall hits!
2. **`benchmark_e1.py` & `test_grimdad_overhaul_plates.py`.**

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all 6 `.3mf` profiles (3 suites × P2S & A1M) pass `plate_audit` (`0` fails) + `bambu_slice_qa` (`0` warnings, `0` supports), `0` IP hits, Drive 100% untouched.
- `S = 35 * (six_profile_slicer_and_plate_audit_pass_rate) + 25 * (plate_variety_and_squad_density_score) + 20 * (a1_mini_bed_and_brim_compliance) + 20 * (cooper_upload_brief_and_zero_title_churn_score)`
""",
    },
    {
        "id": "fb_s2_e2_backlog_3mf_repair_and_remed",
        "pack": "E",
        "wave": "A",
        "lane": "cpu",
        "title": "ForgeBlitz S2-E2 [Pack E]: Batch .3mf Standard-Preset Repair Factory & Pre-Publish Remediation Staging",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_e2_backlog_3mf_repair_and_remed"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_e2_backlog_3mf_repair_and_remed"),
        "mission": r"""
MISSION (Pack E — Unblock Your Existing Backlog Safely Without Inventing More Speculative CAD!):
Build TWO high-leverage backlog unblockers (reading Drive **100% READ-ONLY** and emitting every repaired `.3mf` & remediation pack cleanly inside `{scratch_dir}/staged_repairs/` so Kevin controls which holds stay held!):

READ FIRST (READ-ONLY):
- `_local_blitz_staging/sprint_08_audit_v2/catalog_sweep_report.md`
- `cosplaydad/publishing/audit_rules_v2.py`, `cosplaydad/publishing/catalog_sweep.py`, `cosplaydad/publishing/ferrari_packager.py` (Stage 1!)
- `cosplaydad/cad/pack_3mf.py`, `cosplaydad/cad/plate_audit.py`, `cosplaydad/cad/bambu_slice_qa.py`, `cosplaydad/cad/printcraft_optimizer.py`
- `G:\My Drive\!cosplaydad3d\catalog_master.json` & `SHARED_STATE.md` (READ-ONLY!)

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`batch_3mf_preset_repair.py` (Zero-OOM Standard-Preset `.3mf` Re-Packer & Audit Factory):**
   - Scans unpublished Drive models (excluding `MW_XXAL` STL-locked sources from any STL modification — reading STLs read-only only! — and strictly excluding `VelvetCaliper` `MW_100–117`, `SHELVED`, `WITHDRAWN`, `DIRECT_WEB_ONLY`).
   - Targets the **10 rejected-preset models** (`0.16mm Optimal`, `0.20mm High Quality`, `0.24mm Standard`: e.g., `MW_09`, `MW_11`, `MW_13`, `MW_54AL`, `MW_59`, `MW_266`, `MW_268`, `MW_270`, `MW_272`, `MW_275`) + top un-audited `IN PRODUCTION` models.
   - Repacks clean **standard Bambu preset `.3mf` files** (`0.20mm Standard @BBL P2S` + `0.20mm Standard @BBL A1M` when geometry fits `180 mm`) into `{scratch_dir}/staged_3mf_repairs/<model>/` with:
     * **Zero-OOM Config Guard:** Verifies EVERY array in `Metadata/project_settings.config` matches template filament-slot length identically (remember Dec 28 OOM lesson — never half-trim arrays!).
     * Real `plate_audit` (`0` fails, `PlateAudit_3D.jpg` rendered) + real `bambu_slice_qa` (`0` floating warnings, real sliced grams & print hours logged!).
     * Complete `repair_manifest.json` + one-click dry-run apply script (never auto-applies to Drive!).
2. **`prepublish_remediation_stager.py` (Staged Zero-FAIL Fix Packs for Ready-to-Publish Candidates):**
   - Runs `cd3d audit --v2` read-only across `MW_01`, `MW_02`, `MW_09`, `MW_32`, `MW_42`, `MW_98`, `MW_227`, `MW_500`.
   - For each model, stages a **non-destructive diff & fix bundle** in `{scratch_dir}/staged_remediations/<model>/` fixing every objective software-fixable failure (locked `Boost Me` copy, exact 10 SEO tags, BOM table alignment, standard-preset `.3mf`, missing A1M note, GrimDad `| GrimDad` title/lockup on `MW_500`), while explicitly flagging any **human-required hold** (e.g. missing real print photos or intentional Kevin hold) in `REMEDIATION_REVIEW_DASHBOARD.md`!
3. **`benchmark_e2.py` & `test_backlog_repair_and_remediation.py`:**
   - Proves real zero-OOM `.3mf` preset repair + Bambu CLI verification on at least 5 genuine rejected-preset Drive models (staged locally!), proves `0` Drive writes (`sha256`/mtime check!), proves `0` VelvetCaliper leaks, and proves `audit_rules_v2` failure drop on staged remediation packs!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, `>= 5` real rejected-preset models repaired & Bambu CLI verified locally with `0` OOM array-length mismatches, Drive 100% untouched, `0` VelvetCaliper leaks.
- `S = 35 * (real_rejected_preset_repair_and_slicer_pass_rate) + 25 * (zero_oom_config_integrity_and_a1m_score) + 25 * (prepublish_audit_v2_fail_reduction_rate) + 15 * (dashboard_and_safe_apply_script_cleanliness)`
""",
    },
    {
        "id": "fb_s2_d4_autolab_3axis_cv_diff",
        "pack": "D",
        "wave": "A",
        "lane": "gpu",
        "title": "ForgeBlitz S2-D4 [Pack D]: AutoLab 3-Axis Multi-View CV Diff & V10 Concept-to-Kit Autopilot",
        "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_d4_autolab_3axis_cv_diff"),
        "scratch_dir": str(STAGING_ROOT / "fb_s2_d4_autolab_3axis_cv_diff"),
        "mission": r"""
MISSION (Pack D — Upgrade AutoLab From Flat Front-View Judge to True 3D Multi-View Concept-to-Kit Autopilot!):
Build TWO high-craft modules inside `{code_dir}` ready for Wave-B integration into `cosplaydad/labs/autolab/`:

READ FIRST (READ-ONLY):
- `cosplaydad/labs/autolab/` (`session.py`, `pipelines.py`, `interior_diff.py`, `ferrari_verifiers.py`, `ferrari_bridge.py`, `judge.py`)
- `cosplaydad/cad/render.py`, `cosplaydad/cad/gpu_lock.py`, `cosplaydad/cad/printcraft_optimizer.py`, `cosplaydad/media/exploded_reel_studio.py`

REAL READ-ONLY DRIVE BENCHMARKS:
1. 3D Curved Mask: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_304B_Jester_Mask_Only\05_Final_STL_Under500k\01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl`
2. 3D Weapon / Dagger: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_10_Fantasy_Dagger\05_Final_STL_Under500k\MW10_Dragon_Wing_Fantasy_Dagger_Full_Ergonomic_mm.stl`
3. 3D Terrain Ruin: `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_500_Foldable_Gothic_Two_Storey_Ruin\05_Final_STL_Under500k\MW_500_foldable_ruin_hinged_walls.stl`

DELIVERABLES INSIDE `{code_dir}` & `{scratch_dir}`:
1. **`multiview_3axis_cv_diff.py`:**
   - Renders calibrated orthographic **Front (`-Y`), Side (`+X`), and Top (`+Z`)** silhouette + normal/depth shaded maps via headless Blender OPTIX (`acquire_blender_gpu_lock()`) with deterministic scale normalization.
   - Computes per-axis AND combined 3-axis metrics: `front_iou`, `side_iou`, `top_iou`, bidirectional Chamfer boundary distance (`mm`), depth-thickness ratio error, bilateral X-symmetry drift, and interior relief SSIM/edge correlation!
   - **Adversarial 3D Distortion Trap Verification:** Proves that a "pancake-flattened" or "bloated-depth" mesh that tricks a front-only 2D silhouette check (`front_iou > 0.98`) is IMMEDIATELY caught and failed by the Side + Top axes (`side_iou` / `top_iou` drop)!
2. **`autolab_v10_autopilot.py` (Unified Concept-to-Kit Orchestrator):**
   - Clean, modular staged pipeline chaining: `STL/Kit Input` -> `multiview_3axis_cv_diff` -> `ferrari_verifiers` (slicer + domain checks) -> `printcraft_optimizer` (P2S + A1 Mini `.3mf`) -> `exploded_reel_studio` (4:3 diagram + 9:16 hook) -> `audit_rules_v2` manifest + single compact `<= 1600 px` visual summary sheet!
   - Visually inspect generated 3-axis orthographic + autopilot proof sheets with `read_file`!
3. **`benchmark_d4.py` & `test_3axis_cv_and_autopilot.py`.**

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, pancake/bloat front-only spoofs caught `100%` by Side/Top axes, real 3-axis Blender OPTIX renders pass on all 3 Drive benchmarks, V10 autopilot completes end-to-end into `{scratch_dir}`, Drive untouched.
- `S = 35 * (three_axis_distortion_trap_detection_accuracy) + 25 * (real_drive_3model_multiview_calibration) + 25 * (v10_end_to_end_autopilot_pipeline_pass) + 15 * (visual_proof_and_autolab_integration_cleanliness)`
""",
    },
]

INTEGRATION_SPEC: Dict[str, Any] = {
    "id": "fb_s2_20_integrate",
    "pack": "ALL",
    "wave": "B",
    "lane": "cpu",
    "title": "ForgeBlitz S2-20 [Wave-B Integration]: Graduate Mega-Blitz Packs A–E into cosplaydad/, Wire GrimDad Mark & Verify Full Pytest",
    "code_dir": str(WS_ROOT / "labs" / "active" / "fb_s2_20_integrate"),
    "scratch_dir": str(STAGING_ROOT / "fb_s2_20_integrate"),
    "mission": r"""
MISSION: You are the **Wave-B Single-Writer Integration & Graduation Principal Engineer** for **ForgeBlitz Stage 2 — Grand Mega-Blitz (Packs A–E)**.
All 19 parallel Wave-A sprints across Packs A–E have completed and emitted `DONE.json` + `REPORT.md`. You are the ONLY writer allowed to touch `cosplaydad/`, `tests/`, `generators/`, `models/`, `AGENTS.md`, and `labs/active/README.md`.

STRICT SAFETY GUARDRAILS:
- **Google Drive (`G:\My Drive\!cosplaydad3d\`) remains 100% READ-ONLY!** Never modify or write any file on Drive, never touch `MW_XXAL` STLs, never edit `SHARED_STATE.md` / `INBOX_FOR_*.md`.
- **NEVER run `git push`, `firebase deploy`, or `cd3d sync`.** Leave a clean, verified working tree + comprehensive handoff report for Kevin's commit & Drive-staging approval!
- **Enforce Kevin's Dec 28 Maker Mark Policy:** `COSPLAY / DAD 3D` shield (`>= 20 mm`) on CosplayDad3D line; **Full `GrimDad` gothic wordmark ONLY** on GrimDad tabletop/minis (`24–40 mm` @ 0.4mm / `18–22 mm` @ 0.2mm; **NEVER `GD` or `CD3D` on physical 3D prints!**).
- **MakerWorld Exclusive = OFF**, **VelvetCaliper strictly firewalled**, **zero 3rd-party game names on GrimDad**.

WAVE-A CHAMPIONS TO INSPECT, PROMOTE & WIRE CLEANLY:
1. **Pack A (GrimDad Minis Foundry):**
   - Promote `grimdad_maker_mark` cleanly into `cosplaydad/cad/maker_mark.py` (preserving 100% backwards compatibility with `COSPLAY / DAD 3D` while adding `kind="grimdad"` full-wordmark V-groove cutter & hard-rejecting `gd`/`cd3d`!).
   - Promote `grimdad_ip_firewall` + its bundled 375-token JSON spec into `cosplaydad/publishing/grimdad_ip_firewall.py` and wire opt-in/auto GrimDad check into `audit_rules_v2.py`!
   - Promote `fdm_presupport_forge.py` into `cosplaydad/cad/fdm_presupport.py` & `mini_calibration_forge.py` into `cosplaydad/cad/mini_calibration.py` (`cd3d presupport`, `cd3d mini-cal`).
   - Promote `objective_critters_pack.py` canonical builder into `models/terrain/build_grimdad_objective_critters.py` (keeping all generated STLs/`.3mf`s/renders indexed in `_local_blitz_staging/`).
2. **Pack B (MakerWorld Top-5 Hits):**
   - Promote winning canonical CAD recipes into `models/` (`models/hero_props/build_cb02_embercore_automaton.py`, `models/mechanisms/build_p2s_h2s_chute_dock.py`, `models/terrain/build_grimdad_objectiveforge_no_ams.py`, `models/terrain/build_grimdad_paint_handle.py`, `models/hero_props/build_dragonforge_wall_hardware.py`) and index all staged `.3mf` kits + `CB_01` fast-track report cleanly in `HANDOFF.md`.
3. **Pack C (Conversion & Physical Loop):**
   - Promote `media_cover_autolab.py` into `cosplaydad/media/cover_autolab.py` (`cd3d cover-autolab`), `emberstage_capture_gate.py` into `cosplaydad/media/emberstage_capture_gate.py`, `studio_policy.yaml` + `studio_policy.py` into `cosplaydad/policy/` (`cd3d policy-check`), `printback_calibration.py` into `cosplaydad/ops/printback_calibration.py`, and `crosspost_packager.py` into `cosplaydad/publishing/crosspost_packager.py` (`cd3d crosspost`). Keep web lead-gen widget/rules cleanly staged as a review-ready blueprint (do NOT unilaterally modify live `pwa_public/index.html` or `firestore.rules` without Kevin's go!).
4. **Pack D (AutoLab Domain Expansion + Full-Body Armor):**
   - Promote `autolab_mechanism_domain.py`, `autolab_wearable_armor_suite.py`, `multiview_3axis_cv_diff.py`, and `autolab_v10_autopilot.py` into `cosplaydad/labs/autolab/` (preserving 100% backwards compatibility with all existing AutoLab tests and zero upward layer inversions from `cosplaydad/cad/` -> `cosplaydad/labs/autolab/`!).
   - Promote `cosplay_armor_buckles_customizer.scad` + `build_buckles_ready_plates.py` into `generators/cosplay_buckles/` (AND apply the documented 1-line fix from `labs/active/fb_s2_d3_community_strap_buckles/REPORT.md` on `SL_38mm_Female` so all 22/22 buckle tests & 10/10 Bambu CLI plates pass 100% cleanly!).
5. **Pack E (Backlog Unblocker):**
   - Promote `batch_3mf_preset_repair.py` & `prepublish_remediation_stager.py` into `cosplaydad/publishing/backlog_repair.py` (`cd3d backlog-repair`) and consolidate the exact staged paths for `SCAD_01/02/03` Ready-Plates overhaul `.3mf`s, repaired standard-preset `.3mf`s, and pre-publish remediation bundles in `HANDOFF.md`!
6. **Docs & Unified Regression Gate:**
   - Update `AGENTS.md` (document the locked GrimDad Full-Wordmark-Only Foundry Mark rule + new `cd3d` commands concisely) and `labs/active/README.md`.
   - Add consolidated integration tests in `tests/test_forgeblitz_stage2.py`.
   - Run the FULL studio test suite `pytest tests/ -q` and confirm **0 failures**!
   - Emit `_local_blitz_staging/forgeblitz_stage2_handoff/HANDOFF.md` with full 20-sprint scoreboard, test counts, staged `.3mf` kit paths for Kevin to print, and exact review checklist!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): Full `pytest tests/` passes with **0 failures**, all 5 packs cleanly promoted & importable from `cosplaydad.*` / `models/` / `generators/`, `0` upward import inversions, `0` VelvetCaliper leaks, Drive 100% untouched.
- `S = 35 * (full_pytest_pass_rate) + 25 * (all_5_packs_promoted_and_wired_rate) + 20 * (cli_smoke_and_grimdad_mark_enforcement_score) + 20 * (handoff_and_staged_kits_index_completeness)`

Use `cosplaydad.ops.forgeblitz_breaker` (`target=95`, `max_rounds=4`, `max_hours=2.0`) and write `{scratch_dir}\DONE.json` when complete!
""",
}

ALL_SPECS: List[Dict[str, Any]] = WAVE_A_SPECS + [INTEGRATION_SPEC]


def _spec_by_id(sid: str) -> Dict[str, Any]:
    for s in ALL_SPECS:
        if s["id"] == sid:
            return s
    raise KeyError(sid)


def _cfg_for(spec: Dict[str, Any]) -> Dict[str, Any]:
    if spec["wave"] == "B":
        return CIRCUIT_CFG_INTEGRATE
    return CIRCUIT_CFG_GPU if spec["lane"] == "gpu" else CIRCUIT_CFG_CPU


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


def _default_sprint_state(spec: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": spec["id"],
        "pack": spec["pack"],
        "wave": spec["wave"],
        "lane": spec["lane"],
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


def _load_state() -> Dict[str, Any]:
    SUPERVISOR_DIR.mkdir(parents=True, exist_ok=True)
    if STATE_PATH.is_file():
        st = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        for spec in ALL_SPECS:
            if spec["id"] not in st["sprints"]:
                st["sprints"][spec["id"]] = _default_sprint_state(spec)
        return st
    st = {
        "blitz_name": "ForgeBlitz Stage 2 — Grand Mega-Blitz (Packs A–E, Pure Gemini Neon XHigh)",
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "stage1_gate_cleared": False,
        "integration_triggered": False,
        "sprints": {s["id"]: _default_sprint_state(s) for s in ALL_SPECS},
    }
    _save_state(st)
    return st


def _build_prompt(spec: Dict[str, Any], *, is_resume: bool = False, resume_note: str = "") -> str:
    cfg = _cfg_for(spec)
    fmt = {
        "sprint_id": spec["id"],
        "code_dir": spec["code_dir"],
        "scratch_dir": spec["scratch_dir"],
        "max_hours": cfg["max_wall_hours"],
    }
    if spec["wave"] == "A":
        rules = SHARED_RULES_WAVE_A.format(**fmt)
        mission = spec["mission"].format(**fmt)
        body = f"{rules}\n\n=== SPRINT MISSION ({spec['id']} | Pack {spec['pack']}) ===\n{mission.strip()}"
    else:
        mission = spec["mission"].format(**fmt)
        body = (
            f"=== FORGEBLITZ STAGE-2 WAVE-B INTEGRATION ({spec['id']}) ===\n"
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
    sprint_id: str,
    *,
    is_resume: bool = False,
    resume_note: str = "",
) -> Dict[str, Any]:
    spec = _spec_by_id(sprint_id)
    st = state["sprints"][sprint_id]
    cfg = _cfg_for(spec)

    # Scaffold sandbox only when launching (never before Stage 1 gate clears!)
    code_dir = Path(spec["code_dir"])
    scratch_dir = Path(spec["scratch_dir"])
    code_dir.mkdir(parents=True, exist_ok=True)
    scratch_dir.mkdir(parents=True, exist_ok=True)
    init_f = code_dir / "__init__.py"
    if not init_f.exists():
        init_f.write_text(f'"""Isolated ForgeBlitz Stage 2 sandbox: {sprint_id}."""\n', encoding="utf-8")

    if not (scratch_dir / "config.json").is_file():
        cb.init_sprint(scratch_dir, sprint_id, cfg)

    model = GEMINI_ONLY_CHAIN[st["model_idx"] % len(GEMINI_ONLY_CHAIN)]
    title = spec["title"] if not is_resume else f"{spec['title']} [Resume #{st['swap_count']} via {model}]"
    prompt = _build_prompt(spec, is_resume=is_resume, resume_note=resume_note)
    payload: Dict[str, Any] = {
        "title": title,
        "model": model,
        "tags": ["forgeblitz", "stage2", f"pack-{spec['pack'].lower()}", sprint_id],
        "prompt": [{"text": prompt}],
    }
    proj = os.environ.get("ANTIGRAVITY_PROJECT_ID", "").strip()
    if proj:
        payload["projectId"] = proj

    code, resp = _api_call("CreateConversation", payload)
    now_iso = dt.datetime.now().isoformat(timespec="seconds")
    if code == 200 and isinstance(resp, dict) and resp.get("conversation", {}).get("id"):
        cid = resp["conversation"]["id"]
        st["status"] = "RUNNING"
        st["current_model"] = model
        st["conversation_id"] = cid
        if not st["started_at"]:
            st["started_at"] = now_iso
        st["last_launch_at"] = now_iso
        st["history"].append(
            {
                "event": "resume" if is_resume else "start",
                "at": now_iso,
                "model": model,
                "conversation_id": cid,
                "note": resume_note,
            }
        )
        return {"ok": True, "sprint_id": sprint_id, "model": model, "conversation_id": cid}

    st["history"].append({"event": "launch_failed", "at": now_iso, "model": model, "http": code, "resp": resp})
    return {"ok": False, "sprint_id": sprint_id, "model": model, "http": code, "resp": resp}


def tick(dry_run: bool = False) -> Dict[str, Any]:
    state = _load_state()
    events: List[Dict[str, Any]] = []
    now = dt.datetime.now()

    # 0. Stage-1 Completion Gate — NEVER touch labs/active or start Stage 2 until fb_s1_07_integrate finishes!
    stage1_done = STAGE1_DONE_GATE.is_file()
    state["stage1_gate_cleared"] = stage1_done
    if not stage1_done:
        _save_state(state)
        return {
            "updated_at": state["updated_at"],
            "stage1_gate_cleared": False,
            "waiting_reason": f"Waiting for ForgeBlitz Stage 1 Wave-B DONE sentinel: {STAGE1_DONE_GATE}",
            "wave_a_done": 0,
            "wave_a_total": len(WAVE_A_SPECS),
            "active_total": 0,
            "integration_status": "QUEUED",
            "all_done": False,
            "events": [],
            "board": [],
        }

    # 1. Inspect all RUNNING sprints
    for sid, st in state["sprints"].items():
        if st["status"] != "RUNNING":
            continue
        spec = _spec_by_id(sid)
        cfg = _cfg_for(spec)
        scratch = Path(st["scratch_dir"])
        done_path = scratch / "DONE.json"
        ev = cb.evaluate(scratch)
        st["best_score"] = ev.get("best_score", 0.0)
        st["last_verdict"] = ev.get("verdict")

        # Case A: Clean DONE.json written by worker
        if done_path.is_file():
            try:
                done_obj = json.loads(done_path.read_text(encoding="utf-8"))
            except Exception:
                done_obj = {"status": "DONE"}
            st["status"] = "DONE"
            st["finished_at"] = now.isoformat(timespec="seconds")
            st["done_status"] = done_obj.get("status", "DONE")
            events.append({"event": "completed", "sprint_id": sid, "done_status": st["done_status"], "best_score": st["best_score"]})
            continue

        run_state = "UNKNOWN"
        cid = st.get("conversation_id")
        if cid:
            code, resp = _api_call("GetConversation", {"conversationId": cid})
            if code == 200 and isinstance(resp, dict):
                run_state = resp.get("state", {}).get("runState", "UNKNOWN")
        tx_info = _inspect_transcript(cid)
        idle_age_min = _last_activity_age_min(scratch, st.get("last_launch_at"), Path(st["code_dir"]), cid)
        elapsed_h = 0.0
        if st.get("started_at"):
            try:
                elapsed_h = (now - dt.datetime.fromisoformat(st["started_at"])).total_seconds() / 3600.0
            except Exception:
                pass
        max_h = float(cfg["max_wall_hours"]) + HARD_WALL_GRACE_HOURS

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

        # Case D: Unexpected IDLE / stall -> resume cleanly on Gemini Neon XHigh / Carbon High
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
            prev_model = st["current_model"] or ""
            if st["swap_count"] < MAX_MODEL_SWAPS_PER_SPRINT:
                st["swap_count"] += 1
                # Prefer staying on Neon XHigh on transient idle; step to Carbon High only on explicit quota drop
                if is_quota_drop:
                    st["model_idx"] = (st["model_idx"] + 1) % len(GEMINI_ONLY_CHAIN)
                next_model = GEMINI_ONLY_CHAIN[st["model_idx"] % len(GEMINI_ONLY_CHAIN)]
                reason = (
                    f"runState={run_state}, idle_age={idle_age_min:.1f}m, quota_drop={is_quota_drop}, "
                    f"resume {prev_model} -> {next_model}"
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
                    f"Exhausted {MAX_MODEL_SWAPS_PER_SPRINT} resumes. Preserved champion S={ev['best_score']:.2f}.",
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

    # 3. Auto-trigger Wave B (Sequential Single-Writer Integration) once ALL 19 Wave-A sprints are DONE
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
        "stage1_gate_cleared": True,
        "wave_a_done": sum(1 for sid in wave_a_ids if state["sprints"][sid]["status"] == "DONE"),
        "wave_a_total": len(wave_a_ids),
        "active_total": sum(1 for st in state["sprints"].values() if st["status"] == "RUNNING"),
        "integration_status": int_st["status"],
        "all_done": all_done,
        "events": events,
        "board": [
            {
                "id": st["id"],
                "pack": st["pack"],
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
    ap = argparse.ArgumentParser(description="ForgeBlitz Stage 2 (Packs A–E) Rolling Multi-Model Dispatcher")
    ap.add_argument("cmd", choices=["tick", "status"])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.cmd == "status":
        st = _load_state()
        print(json.dumps(st, indent=2))
        return 0

    res = tick(dry_run=args.dry_run)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
