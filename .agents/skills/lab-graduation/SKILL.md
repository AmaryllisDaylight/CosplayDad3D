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

## 6-Step Graduation Checklist
1. **Review Lab Report & Scores:** Inspect the lab's Drive report (`00_*_REPORT.md` / design log / audit JSON) and verify the winning final round (`open=0, nm=0`, collision-free, `.3mf` plate audited if print-ready).
2. **Promote Reusable Geometry SDK (if any):**
   - If the sprint invented genuinely reusable math/primitives, extract a clean, self-contained module into `cosplaydad/cad/libs/` (or `cosplaydad/cad/armor/`, `cosplaydad/cad/staff/`) with zero imports from `labs/`.
   - Never copy-paste new renderers or `.3mf` packers — use `cosplaydad.cad.render` (`cd3d render`) and `cosplaydad.cad.pack_3mf` (`cd3d pack-3mf`)!
3. **Promote Winning Model Recipe:**
   - Move **ONLY the single canonical winning builder script** into `models/<category>/` (and wire imports cleanly to `cosplaydad.*`).
   - Do NOT put `r1..r4` drafts or dead-end prototypes into `models/` or `scripts/`.
4. **Archive the Exploration Trail:**
   - Move superseded rounds (`r1..r4`, old trials, scratch audits) into `labs/archive/<topic>_rd/` via `git mv`. (They remain re-runnable anytime via `python labs/archive/run_archived.py ...`.)
   - Remove empty folders in `labs/active/` and update `labs/active/README.md`.
5. **Distill Rules (Never Paste Raw Logs Into Playbooks!):**
   - Add only *new, general, permanent* mathematical/engineering laws to the relevant `.agents/skills/<domain>/SKILL.md` (keep skills concise!) or `docs/playbooks/`.
   - Put long round-by-round postmortems in `docs/lab_notes/` (or keep them on Drive inside the model's lab folder).
6. **Verify, Sync & Commit:**
   - Run `pytest tests/` + `cd3d sync` + `cd3d status`.
   - Commit with a crisp message (e.g., `feat: graduate <topic> from labs/active to models/ and cosplaydad/cad/libs`).
   - Give the user a 5-bullet summary of what got promoted, what got archived, and what's next.
