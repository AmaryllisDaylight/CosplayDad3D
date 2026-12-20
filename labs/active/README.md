# Active R&D Labs (`labs/active/`)

> **Rule of the Sandbox:** Hack wildly, iterate fast (`R1 → R10`), break things, and have fun here! Nothing in `labs/active/` is required to follow production packaging or test rules until it wins.

## Current Active Sprints
- **`mw229_v4_steampunk_automaton/`** — Miss Zepp Clockwork Velocity Orrery Desk (`v4` active morning sprint; awaiting final hostile v4.2 sign-off, test print, and `MakerWorld_Ready/`).
- **`bracer_v8_silhouette_subunits/`** — V8 Floating Non-Flat Silhouette & Subunits Bracer Lab (`W2 9.4`, `W3 9.2`, `W1 9.0` completed; awaiting Bambu P2S `.3mf` pack via `cd3d pack-3mf` and V9 Celtic/EmberCore fusion).
- **`mw65_companion_lamp_rfc.md`** — Design RFC for reusable `MW_65` Boo Tao / Companion Figurine Nightlight automation.
- *(Note: `MW_230–MW_249` Viral Blitz Wave 4–5 staging sits in `_local_blitz_staging/` ready for `push_blitz_to_gdrive.py push --all`.)*

## When an Experiment Wins → Say `"graduate this lab"`
Antigravity runs `.agents/skills/lab-graduation/SKILL.md`:
1. Promotes reusable geometry math into `cosplaydad/cad/libs/` (or `cosplaydad/cad/`).
2. Moves **only the single winning recipe** into `models/`.
3. Archives intermediate rounds (`r1..r4`, superseded prototypes) into `labs/archive/<series>/`.
4. Distills only **new permanent rules** into the matching `.agents/skills/` or `docs/playbooks/`.
5. Runs `pytest` + `cd3d sync` and commits a clean Git snapshot.
