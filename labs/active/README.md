# Active R&D Labs (`labs/active/`)

> **Rule of the Sandbox:** Hack wildly, iterate fast (`R1 → R10`), break things, and have fun here! Nothing in `labs/active/` is required to follow production packaging or test rules until it wins. *(Note: Lab renders `.png`/`.jpg` are `.gitignore`d and belong on Google Drive.)*

## Current Active Sprints
- **`mw229_v4_steampunk_automaton/`** — Miss Zepp Clockwork Velocity Orrery Desk (`v4` active sprint; awaiting final hostile v4.2 sign-off, test print, and `MakerWorld_Ready/`).
- **`bracer_v8_silhouette_subunits/`** — V8 Floating Non-Flat Silhouette & Subunits Bracer Lab (`W2 9.4`, `W3 9.2`, `W1 9.0` completed; awaiting Bambu P2S `.3mf` pack via `cd3d pack-3mf` and V9 Celtic/EmberCore fusion).
- **`chainmail_seam_loom/`** — Euro 4-in-1 Chainmail Joining Jig / Seam Loom verification & v2 audit.
- **`mw65_companion_lamp_rfc.md`** — Design RFC for reusable `MW_65` Boo Tao / Companion Figurine Nightlight automation.

## Recently Graduated (Moved to `models/` + `cosplaydad/cad/parts/` + `labs/archive/`)
- **AutoLab V9 Organic Creature & Local RTX 3090 Hybrid Sculpt Foundry (`MW_300` ObsidianWyrm Dragon Skull)** (`dragon_skull_autolab`) → Graduated `cosplaydad.cad.parts.horn_forge`, `cosplaydad.cad.parts.fang_forge`, `cosplaydad.cad.parts.local_3d_sculpt` (`cd3d sculpt-3d`), `cosplaydad.cad.parts.ortho_sculpt`, and `cosplaydad.cad.parts.skull_forge` + canonical model recipe `models/hero_props/build_mw300_obsidianwyrm_dragon_skull.py` + `tests/test_horn_and_sculpt_sdk.py`; R01–R19 exploration trail archived in `labs/archive/dragon_skull_autolab_rd/`.
- **AutoLab V8 2D-to-3D Relief & Interior CV Foundry** (`autolab_v8_2d_to_3d_tools`, `gothic_reliquary_dagger_autolab`) → Graduated `cosplaydad.cad.parts.image_relief`, `cosplaydad.cad.parts.hybrid_relief_fusion`, and `cosplaydad.labs.autolab.interior_diff` + `tests/test_autolab_v8_tools.py`; exploration benchmark trails archived in `labs/archive/autolab_v8_2d_to_3d_tools_rd/` and `labs/archive/gothic_reliquary_dagger_autolab_rd/`.
- **AutoLab V1–V7 Programmatic STL Foundry** (`autolab_v1`, `autolab_v2_lego`, `autolab_v3_museum`, `autolab_v4_{assembly,botanical,finish,mechanisms,organic,shields,wearable}`) → Graduated 7 domain CAD SDK modules (`15,295` LOC total in `cosplaydad/cad/parts/`), `dagger_geometry` (`cosplaydad/cad/libs/`), 5 self-contained champion builders in `models/autolab_v4/`, and full exploration trails archived in `labs/archive/autolab_rd/`.
- **Pre-AutoLab Forge Labs** (`axe_forge_lab`, `dagger_forge_lab`, `shield_forge_lab`, `sword_forge_lab`, `vase_forge_10round`, `v16_japanese_kumiko_samurai`) → Archived in `labs/archive/pre_autolab_forge_rd/`.

## When an Experiment Wins → Say `"graduate this lab"`
Antigravity runs `.agents/skills/lab-graduation/SKILL.md`:
1. Promotes reusable geometry math into `cosplaydad/cad/libs/` or `cosplaydad/cad/parts/`.
2. Moves **only the single winning recipe** into `models/`.
3. Archives intermediate rounds (`r1..r4`, superseded prototypes) into `labs/archive/<series>/`.
4. Distills only **new permanent rules** into the matching `.agents/skills/` or `docs/playbooks/`.
5. Runs `python -m pytest tests/` + `cd3d sync` and commits a clean Git snapshot.
