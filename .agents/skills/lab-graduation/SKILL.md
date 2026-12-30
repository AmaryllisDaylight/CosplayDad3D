---
name: lab-graduation
description: >-
  Self-maintaining repository hygiene & R&D promotion workflow. Graduates finished experiments from `labs/active/` into `cosplaydad/cad/libs/` and `models/`, archives superseded intermediate rounds to `labs/archive/`, distills only new permanent rules into skills/playbooks, syncs the unified catalog, runs tests, and makes a clean Git commit.
  Trigger whenever the user says "graduate this lab", "promote R&D", "clean up the lab", "spring clean", or finishes a multi-round experiment in `labs/active/`.
---

# `lab-graduation` Skill (Keep the Monster Tame All Winter!)

## Core Philosophy
- **During exploration (`labs/active/<topic>/`):** Zero bureaucracy — iterate fast (`R1 → R10`), run audits, try wild ideas.
- **At sprint end ("graduate this lab"):** Promote ONLY what is permanent, archive the trail, and lock a clean Git commit so the repo never bloats again.

## 6-Step Graduation Checklist (Strict Winner-Only Promotion Gate)
1. **Review Lab Report & Scores:** Inspect the lab's Drive report (`00_*_REPORT.md` / design log / audit JSON) and verify the winning final round (`open=0, nm=0`, collision-free, `.3mf` plate audited if print-ready).
2. **Promote Reusable Geometry SDK — WINNER-ONLY RULE:**
   - **Hard Rule:** Promote **ONLY** modules actually imported by the winning canonical model recipe (NEVER promote superseded intermediate experiments like `skull_forge` or banned approaches like `blender_finish` — archive dead ends directly to `labs/archive/`!).
   - Place shared low-level utilities in `cosplaydad/cad/` (`core`: `gpu_lock`, `stl_io`, `mesh_filters`, `geom_utils`, `concept_mask`), and wire domain SDKs cleanly into `cosplaydad/cad/parts/` or `cosplaydad/cad/libs/` + the matching role facade (`cosplaydad.cad.{core,sculpt,dfam,motifs}`) with **ZERO imports from `labs/` or `cosplaydad.labs.autolab`**.
   - **Mandatory Test Gate:** Every newly promoted SDK module MUST add `>= 1` fast offline unit test in `tests/` before graduation is complete!
   - Never copy-paste new renderers, STL exporters, or `.3mf` packers — use `cosplaydad.cad.render` (`cd3d render`), `cosplaydad.cad.stl_io.export_watertight_stl`, `cosplaydad.cad.gpu_lock.acquire_blender_gpu_lock`, and `cosplaydad.cad.pack_3mf` (`cd3d pack-3mf`)!
3. **Promote Winning Model Recipe (By Product Domain) & Scrub Production Filenames:**
   - Move **ONLY the single canonical winning builder script** into the matching domain folder under `models/` (`models/weapons/`, `models/lamps/`, `models/mechanisms/`, `models/hero_props/`, `models/embercore_staffs/`, `models/embercore_bracers/`, `models/mannequins/`) — NEVER create lab-version folders like `models/autolab_v4/`!
   - Do NOT put `r1..r4` drafts, loose `build_*_makerworld_ready.py` scripts, or dead-end prototypes into `models/` or `scripts/`.
   - **MANDATORY Promoted Filename & No-Dead-Umbrella Gate (Kevin Dec 30 Rule — enforced by `cosplaydad.publishing.filename_hygiene` across `cd3d audit`, `cd3d audit --v2`, `cd3d terrain-promote`, and `cd3d pack-ferrari`):** Whenever promoting any model into `04_MakerWorld_Models/MW_XXX[A-Z]?_*`, **ALWAYS rename every `.3mf`, `*_PlateAudit_3D.jpg`, and `.stl` file** to start with the exact promoted `MW_XXX[A-Z]?_` ID and **STRIP all internal R&D lab prefixes** (`V2_01`, `V2_02`, `E01`–`E12`, `K01`–`K15`, `F01`–`F15`, `IB01`–`IB15`, `PathA`, `Cycle7`, `Wave2`, `r3`). Never leave an obsolete un-lettered umbrella folder (e.g. `MW_508_*`) sitting next to promoted lettered folders (`MW_508A_*`–`MW_508G_*`) — archive the umbrella immediately so Kevin only sees clean `MW_XXX[A-Z]` folders and filenames!
4. **Archive the Exploration Trail:**
   - Move superseded rounds (`r1..r4`, old trials, scratch audits) into `labs/archive/<topic>_rd/` via `git mv`. (They remain re-runnable anytime via `python labs/archive/run_archived.py ...`.)
   - Remove empty folders in `labs/active/` and update `labs/active/README.md`.
5. **Distill Rules (Never Paste Raw Logs Into Playbooks!):**
   - Add only *new, general, permanent* mathematical/engineering laws to the relevant `.agents/skills/<domain>/SKILL.md` (keep skills concise!) or `docs/playbooks/`.
   - Put long round-by-round postmortems in `docs/lab_notes/` (or keep them on Drive inside the model's lab folder).
6. **Verify, Audit, Sync & Commit:**
   - Run `pytest tests/` (including `test_zero_layer_inversions_in_cad_layer`) + `cd3d labs --audit` + `cd3d sync` + `cd3d status`.
   - Commit with a crisp message (e.g., `feat: graduate <topic> from labs/active to models/ and cosplaydad/cad/`).
   - Give the user a 5-bullet summary of what got promoted, what got archived, and what's next.
