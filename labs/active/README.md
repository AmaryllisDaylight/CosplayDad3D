# Active R&D Labs (`labs/active/`)

> **Rule of the Sandbox:** Hack wildly, iterate fast (`R1 → R10`), break things, and have fun here! Nothing in `labs/active/` is required to follow production packaging or test rules until it wins. *(Note: Lab renders `.png`/`.jpg` are `.gitignore`d and belong on Google Drive.)*

## Current Active Sprints
- **`mw229_v4_steampunk_automaton/`** — Miss Zepp Clockwork Velocity Orrery Desk (`v4` active sprint; awaiting final hostile v4.2 sign-off, test print, and `MakerWorld_Ready/`).
- **`bracer_v8_silhouette_subunits/`** — V8 Floating Non-Flat Silhouette & Subunits Bracer Lab (`W2 9.4`, `W3 9.2`, `W1 9.0` completed; awaiting Bambu P2S `.3mf` pack via `cd3d pack-3mf` and V9 Celtic/EmberCore fusion).
- **`mw65_companion_lamp_rfc.md`** — Design RFC for reusable `MW_65` Boo Tao / Companion Figurine Nightlight automation.
- **`sculpted_picture_frames/`** — AutoLab V8/V9 3-Engine Sculpted Picture Frames (`V8 ReliefFusion` vs `V9 FullFrame` vs `V9 Modular Kitbash` dogs & floral shootouts + `.3mf` pack).
- **`sakura_torii_bonsai/`** — Shogun's Moonlit Torii Sakura Bonsai iterative AutoLab sprint + no-AMS `.3mf` pack.
- **`aether_chevron_slider/`**, **`arcane_iris_ring_fidget/`**, **`star_vortex_hourglass/`** — Kinetic fidget & spiral hourglass viral utility sprints.
- **`apple_cash_gift_card/`**, **`monitor_top_shelf/`**, **`tactical_box_opener/`**, **`tactical_mini_jesus_dice_tower/`**, **`cyberbrick/`**, **`mw259_trio_refresh/`** — Active utility/gift/CyberBrick & MW_259 trio refresh CAD sprints awaiting graduation or archive.

## Recently Graduated (Moved to `models/` + `generators/` + `cosplaydad/cad/parts/` + `labs/archive/`)
- **`MW_304` Jester Mask — *The Freak Circus* (`jester_mask`)** → Graduated self-contained canonical recipe `models/hero_props/build_mw304_jester_mask.py` (trace-first inverse orthographic blueprint lock `97.68%` Outer-IoU, strictly monotonic Coons-blended horns with constant front brow crease & smooth rear fade, noseless porcelain mid-face, 6 hidden `30°`-louvered breathable slits, CG-stabilized `Z=+118/+21.4 mm` hidden strap bridges, Edition A Integrated + Edition B Detachable Poka-Yoke Keyed 4-plate `.3mf`) + `tests/test_mw304_jester_mask.py`; R01–R12 exploration & audit scripts archived in `labs/archive/mw304_jester_mask_rd/`.
- **`MW_262` Festival Wristband Keepsake Remover (`festival_wristband_remover`)** → Graduated `models/hero_props/build_mw262_festival_wristband_remover.py` + `build_mw262_manual_and_renders.py`; prototype & packaging trail archived in `labs/archive/mw262_festival_wristband_remover_rd/`.
- **`MW_259` FlexiWave Compliant Accordion Torus (`build_mw259_makerworld_ready.py`)** → Graduated `generators/viral_makerworld_suite/build_mw259_compliant_accordion_torus.py`; packaging trail archived in `labs/archive/mw259_accordion_torus_rd/`.
- **`MW_258` Lint Slayer Port Pick (`port_lint_exorcist`)** → Graduated `generators/viral_makerworld_suite/build_mw258_lint_slayer_fantasy_sword_port_pick.py`; exploration & packaging trail archived in `labs/archive/mw258_port_lint_exorcist_rd/`.
- **`MW_257` Art Nouveau Twin-Ribbon Lotus Lamp (`mw257_art_nouveau_lamp`)** → Graduated `generators/viral_makerworld_suite/build_mw257_art_nouveau_lamp.py`; scripts & QA JSON archived in `labs/archive/mw257_art_nouveau_lamp_rd/` (74 MB scratch `out_v1..v3` binaries purged from Git workspace).
- **`MW_31` Euro 4-in-1 Chainmail Seam Loom (`chainmail_seam_loom`)** → Graduated `generators/chainmail/chainmail_seam_loom.py`; independent verification suite & reports archived in `labs/archive/chainmail_seam_loom_rd/` (~40 MB scratch STLs/PNGs purged from Git workspace).
- **`MW_301` Wyrm-Peak Dragon Mountain Armor (`wyrm_peak_mountain_armor`)** → Graduated canonical recipe `models/hero_props/build_mw301_wyrmpeak_dragon_mountain_armor.py` (`Shift2` zero-block periodic PIP `山纹龙甲` flexible armor + 46° Gothic Arch + 3D C-space BFS verified T-anchor lock + SnapK & 1-inch Strap Buckle 3-plate `.3mf`); 6-stage independent adversarial audit archived in `labs/archive/mw301_wyrmpeak_rd/`.
- **AutoLab V9 Organic Creature & Local RTX 3090 Hybrid Sculpt Foundry (`MW_300` ObsidianWyrm Dragon Skull)** (`dragon_skull_autolab`) → Graduated `cosplaydad.cad.parts.horn_forge`, `cosplaydad.cad.parts.fang_forge`, `cosplaydad.cad.parts.local_3d_sculpt` (`cd3d sculpt-3d`), and `cosplaydad.cad.parts.ortho_sculpt` + canonical model recipe `models/hero_props/build_mw300_obsidianwyrm_dragon_skull.py` + `tests/test_horn_and_sculpt_sdk.py`; superseded `skull_forge` & R01–R19 exploration trail archived in `labs/archive/`.
- **AutoLab V8 2D-to-3D Relief & Interior CV Foundry** (`autolab_v8_2d_to_3d_tools`, `gothic_reliquary_dagger_autolab`) → Graduated `cosplaydad.cad.parts.image_relief`, `cosplaydad.cad.parts.hybrid_relief_fusion`, and `cosplaydad.labs.autolab.interior_diff` + `models/weapons/build_gothic_reliquary_dagger_v8.py` + `tests/test_autolab_v8_tools.py`; exploration benchmark trails archived in `labs/archive/autolab_v8_2d_to_3d_tools_rd/` and `labs/archive/gothic_reliquary_dagger_autolab_rd/`.
- **AutoLab V1–V7 Programmatic STL Foundry** (`autolab_v1`, `autolab_v2_lego`, `autolab_v3_museum`, `autolab_v4_{assembly,botanical,finish,mechanisms,organic,shields,wearable}`) → Graduated domain CAD SDKs (`cosplaydad.cad.{core,sculpt,dfam,motifs}`), `dagger_geometry`, and domain-organized champion builders in `models/{weapons,lamps,mechanisms}/`; full exploration trails archived in `labs/archive/autolab_rd/`.
- **Pre-AutoLab Forge Labs** (`axe_forge_lab`, `dagger_forge_lab`, `shield_forge_lab`, `sword_forge_lab`, `vase_forge_10round`, `v16_japanese_kumiko_samurai`) → Archived in `labs/archive/pre_autolab_forge_rd/`.

## When an Experiment Wins → Say `"graduate this lab"`
Antigravity runs `.agents/skills/lab-graduation/SKILL.md`:
1. Promotes reusable geometry math into `cosplaydad/cad/libs/` or `cosplaydad/cad/parts/`.
2. Moves **only the single winning recipe** into `models/`.
3. Archives intermediate rounds (`r1..r4`, superseded prototypes) into `labs/archive/<series>/`.
4. Distills only **new permanent rules** into the matching `.agents/skills/` or `docs/playbooks/`.
5. Runs `python -m pytest tests/` + `cd3d sync` and commits a clean Git snapshot.
