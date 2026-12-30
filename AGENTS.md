# @CosplayDad3D Studio Control Plane (`AGENTS.md`)

> **Architecture Principle:** Keep **permanent platform & CAD SDK** (`cosplaydad/`), **winning model recipes** (`models/`, `generators/`), and **disposable R&D sprints** (`labs/active/` -> `labs/archive/`) strictly separated. Heavy binaries (`.stl`, `.3mf`, `.blend`, `.glb`, photos, videos) live **ONLY** on Google Drive (`!cosplaydad3d`, auto-detected via `cosplaydad.config.find_drive_root()`), never in Git.

---

## 1. Repository & Google Drive Map

### Code (`c:\P\CosplayDad3D\` — Git-Tracked, Installable Package `cosplaydad`)
- **`cosplaydad/`** — Core installable Python package (`pip install -e .`, CLI: **`cd3d`**):
  - `config.py` (Drive, Workspace, Blender, OpenSCAD, Bambu Studio, Mannequins)
  - `catalog/` (Single Source of Truth `store.py` + `exporters.py` -> `cd3d sync`)
  - `cad/` (`gpu_lock`, `stl_io`, `mesh_qa`, `mesh_filters`, `geom_utils`, `concept_mask`, `preprint_qa`, `plate_audit`, `bambu_slice_qa` [`cd3d qa --slicer`], `long_prop_audit` [`cd3d qa --long-prop`], `terrain_audit`, `macro_audit_rig` [`cd3d macro-audit`], `pack_3mf`, `suite_plate_bridge` [`cd3d ready-plates`], `render`, `maker_mark` + `grimdad_maker_mark` [`cd3d grimdad-mark`], `fdm_presupport` [`cd3d presupport`], `mini_calibration` + `vector_text` [`cd3d mini-cal`], `mask_buckle`, `led_layers`, `decimate`, role facades `cad.{core,sculpt,dfam,motifs}`, plus `cad/libs/` [promoted genre SDKs], `cad/parts/` [lazy-loaded Foundry SDK incl. `fortification_craft`], `cad/organic_vault/` [`cd3d vault`], `cad/staff/` [MW_42 kernel], `cad/armor/` [V3–V8 & Tripo armor engines])
  - `forge/` (Armor Forge DNA, body specs, carriers, fit rings, paint studio), `labs/autolab/` (AutoLab V4–V10 engine + `ferrari_verifiers` / `ferrari_bridge` [`cd3d autolab verify-ferrari`] + `autolab_mechanism_domain` [`cd3d autolab mechanism`] + `autolab_wearable_armor_suite` + `multiview_3axis_cv_diff` [`cd3d autolab diff-3axis`] + `autolab_v10_autopilot` [`cd3d autolab autopilot`])
  - `media/` (`emberstage_ingest`, `emberstage_capture_gate` [`cd3d gate`], `cover_style_engine`, `cover_autolab` [`cd3d cover-autolab`], `grimdad_lockup`, image polish)
  - `policy/` (`studio_policy.yaml` + `studio_policy.py` [`cd3d policy-check`])
  - `publishing/` (`reality_audit` [`cd3d audit`], `audit_rules_v2` [`cd3d audit --v2`], `grimdad_ip_firewall` [`cd3d grimdad-ip`], `ferrari_packager` [`cd3d pack-ferrari`], `crosspost_packager` [`cd3d crosspost`], `backlog_repair` + `zero_oom_config` + `batch_3mf_repair` + `remediation_stager` [`cd3d backlog-repair`], `terrain_promote` [`cd3d terrain-vault` / `cd3d terrain-promote`], `primed_builder`, `promote`, `facebook_community`, `url_stamper`, showcases)
  - `ops/` (`cms_manager`, `command_center` + `cockpit_queue_blueprint` [`:5055` Zero-Idle Cockpit], `print_roi_scorer`, `idle_printer_scheduler` / `scheduler/` [`cd3d next-print`, `cd3d queue`], `printback_calibration`, `forgeblitz_breaker`, `mw_pipeline`, `support_forum`, `site_analytics` [`cd3d analytics`])
- **`models/`** — Canonical winning build recipes ONLY organized by domain (`weapons/`, `lamps/`, `mechanisms/`, `hero_props/`, `terrain/`, `embercore_staffs/`, `embercore_bracers/`, `mannequins/`).
- **`generators/`** — Parametric OpenSCAD & Python CAD suites (`viral_makerworld_suite/`, `hype_chains/`, `mini_book_studio/`, `chainmail/`, `tabletop_scad_suite/`, `cosplay_buckles/`, `snowflakes/`, `ornaments/`, `christmas_trees/`, `wall_projection_plug_pather/`).
- **`labs/`** — **`labs/active/`** (current R&D sprints — hack freely!) & **`labs/archive/`** (frozen history; re-runnable via `python labs/archive/run_archived.py <script>`).
- **`scripts/`** — Thin CLI compatibility shims (for `.bat` launchers, tests, Pi 5) + `scripts/franchises/` (`MW_100`–`MW_117` engines). **Never dump new R&D scripts in `scripts/` — put experiments in `labs/active/`!**
- **`gem_image_studio/`** (`:5050`), **`forge_studio/`** (`:5056` local RTX 3090 FastAPI engine, `FORGE_PORT=5056`), **`pwa_public/`** (`https://cosplaydad3d.web.app`), **`arduino/`** (ESP32 firmware), **`assets/mannequins/`**, **`docs/`** (`playbooks/`, `taxonomies/`, `lab_notes/`), **`tests/`**.

### Google Drive (`!cosplaydad3d\`) — Single Source of Truth Heavy Assets
- **`01_Inbox_Drop/`** — **THE SINGLE UNIFIED DROPBOX** for raw iPhone media, Tripo `.stl` pulls, and EmberStage Pi 5 captures.
- **`02_Ready_To_Post/`** & **`03_Posted_Archive/`** — Social batches (zero `.HEIC`/`.JFIF` retention).
- **`04_MakerWorld_Models/`** — Product library (`MW_01–99` & `300–399` Hero/Cosplay, `MW_100–199` Franchise Collections, `MW_200–299` Viral/Utility, `MW_400–499` Modular EmberCore, `MW_500–599` Tabletop Terrain promoted from `Grim Dark/` via `cd3d terrain-promote`; `_Collections_And_QA/` for cross-model summaries).
- **`05_Concept_Vault_And_Lookbooks/`**, **`05_Organic_Donor_Vault/`** (`cd3d vault` donor cache), **`06_Parametric_Suites/`**, **`07_Universal_Tabletop_Base_And_Tray_Suite/`**, **`08_Instagram_Advertising_And_MakerWorld_Funnel/`**, **`09_EmberStage_Studio_Lighting_Rig/`**, **`10_Muse_social_media_tracking/`**, **`11_Muse_Antigravity_Exchange/`** (shared Antigravity ↔ Cooper/Muse.ai async handoff bus: `INBOX_FOR_ANTIGRAVITY.md`, `INBOX_FOR_MUSE.md`, `SHARED_STATE.md`, `DECISIONS.md`), **`11_Laser_Projects/`**, **`99_Raw_Originals_Backup/`**.
- **`catalog_master.json`** — Unified catalog regenerated by `cd3d sync` (also updates `pipeline_state.json`, `MAKERWORLD_STATUS_TRACKER.md`, and Pi 5 `cosplaydad_models.json`).
- **`Our_shared/`** (`G:\My Drive\Our_shared\` — sibling of `!cosplaydad3d\`): **"Share with Princess"** dropbox! Whenever the user says `"share with Princess"` (or `"Princess"`), simply copy/place the requested files into `Our_shared/` (in a clean project subfolder) — no email or Drive ACL changes needed.

---

## 2. Non-Negotiable Safety Guardrails (ALWAYS Enforced)
1. **`MW_XXAL` STL Hard-Lock:** NEVER modify, overwrite, move, rename, decimate, or re-process any `.stl`/`.blend`/`.glb` inside an `MW_XXAL_*` folder unless the user explicitly unlocks it. Adding real photos (`07_Real_Print_Photos/`), `.3mf` profiles (`06_Bambu_3MF_Profile/`), `MakerWorld_Ready/`, and updating `MODEL_LISTING.md` IS allowed.
2. **No Copy-Paste Plumbing:** Use `cosplaydad.cad.render` (`cd3d render`), `cosplaydad.cad.pack_3mf` (`cd3d pack-3mf`), `cosplaydad.cad.plate_audit` (`cd3d qa file.3mf`), and `cosplaydad.config` — NEVER create new one-off `render_*.py` / `pack_*_3mfs.py` scripts or hardcode `G:\My Drive`.
3. **Foundry Maker's Mark (Kevin Dec 28 Locked Policy):**
   - **CosplayDad3D line:** Embed ONLY the full Primary Armorer's Shield (`COSPLAY / DAD 3D`, `>= 20 mm`, `kind="full"`) via `cosplaydad.cad.maker_mark`. **NEVER use `CD3D` (permanently retired).**
   - **GrimDad tabletop / minis line:** Embed ONLY the **Full `GrimDad` gothic wordmark** (`kind="grimdad"`, `24–40 mm` @ `0.4 mm` nozzle / `18–22 mm` @ `0.2 mm` nozzle, `0.44 mm` chamfered `45°` V-groove) via `cosplaydad.cad.maker_mark` (`cd3d grimdad-mark`). **NEVER emit `GD` monogram or `CD3D` on physical 3D prints** — if full `GrimDad` does not fit cleanly around a magnet hole (e.g. `25 mm` base), leave the underside unmarked!
4. **Zero-Bloat Photo Inspection:** NEVER call `read_file` on multiple raw studio `.jpg`/`.png` photos in the main thread — always use the `evaluate-shoot` skill.
5. **Mandatory 3D `.3mf` Sign-Off:** Every shipped `.3mf` MUST pass `cd3d qa <file.3mf>` (`0` failures, separate clickable `<object>` per part) AND visual `read_file` inspection of `*_PlateAudit_3D.jpg`.
6. **Nora (`VelvetCaliper`) Paid Cults3D Separation:** Cosplay accessories (`MW_100`–`MW_117`) belong to Nora (`VelvetCaliper`) for paid Cults3D (\$4) release — NEVER re-add `accessories.html` or `cosplay_accessories_catalog.json` to public `pwa_public/`.
7. **Mandatory Pre-Handoff Reality Audit (`cd3d audit`):** NEVER declare any MakerWorld, Cults3D, or Instagram package `"ready"` without running `cd3d audit <package>` against actual files (title `<=50` chars, real per-plate `.3mf` overrides not preset names, measured STL geometry & build-volume math, exact 10 tags, verified live categories `Props & Cosplays > Costumes` / `Household > Decor`, License/AIGC/Exclusive answers, **mandatory BOM table in BOTH `MODEL_LISTING.md` and `00_MAKERWORLD_UPLOAD_ANSWERS.docx`** [exact filament/material name, color, grams + explicit `Hardware: NONE` or counts], **paste-surviving real Word rich-text Description** [bold headings, blank lines between paragraphs, real Word numbered & bullet lists, real tables], `Boost Me` popup copy (fixed title `Boost Me` + punchy headline as first line of message) & print profile copy, `2400×1800` + `1800×2400` covers (**hero product fills 75–85% of frame height**, unclipped with small margin, balanced against title block) + 120px thumbnail visual read, **4–5 upright complete real photos spanning >= 3 genuinely distinct camera angles/orientations** [build-plate & raw un-posed/candid shots auto-count as distinct poses; lower-quality distinct angle beats duplicate orientation; **prompt user if short**], labeled `3D CAD PREVIEW` renders/GIFs, cross-file sweep, live `@CosplayDad3D` duplicate check; plus `3:4` IG carousels and `1600×1600` Cults3D galleries + zero em/en dashes + zero firewall strings + zip count/price match for Nora) and outputting the full Audit Table with **ZERO FAILS and ZERO UNVERIFIED**. Any missing item / fail / unverified = `BLOCKED` (report what is missing instead of calling it ready).
8. **Muse / Antigravity Shared Exchange Protocol (`11_Muse_Antigravity_Exchange/`):** Check `INBOX_FOR_ANTIGRAVITY.md` at the start of every session and mark entries `DONE` with date when handled (**never delete entries**). Read `DECISIONS.md` (never re-litigate settled Kevin rulings: MakerWorld Exclusive OFF always, no AI disclosure in Zenkaikon group, VelvetCaliper firewalled, terrain SOP standing, collections structure) and `SHARED_STATE.md`. Write handoffs/packages/questions for Cooper in `INBOX_FOR_MUSE.md` (append-only, dated, never rewrite Cooper's entries) and update `SHARED_STATE.md` same-turn whenever reality changes. `cd3d sync` automatically ingests `10_Muse_social_media_tracking/MakerWorld_Publish_Log.md`.

---

## 3. On-Demand Skill Routing (Load Only What Fits the Task)
| Task / Trigger Phrase | Skill to Load (`.agents/skills/`) |
| :--- | :--- |
| `"do it"`, `"process inbox"`, `"check support"`, `cd3d sync`, 2D concepts, **"what should I print?" / print queue / `"I printed MW_..."`** (`2× P2S + 1× H2S`, push-only colors — never ask for spools!) | `studio-ops` |
| `"makerworld_ready"`, `"upgrade/ferrari this package"` (`cd3d pack-ferrari`), covers (Cover System v2.0), Build Guides, URL stamping | `makerworld-ready` |
| Bracers, pauldrons, Tripo armor surgery, programmatic V5/V7/V8 armor | `armor-forge` |
| Modular LED staffs (`MW_42`), caps, filigree, 9 promoted CAD SDK libs | `staff-filigree-forge` |
| Masks, half-masks, helmets, face-wrapping, v2.0 mask buckle | `cosplay-mask-ergonomics` |
| Multi-part props, lanterns, diffusers, tolerances, `.3mf` plate audit | `prop-qa-gate` |
| `"run AutoLab on <anything>"`, programmatic iterative CAD, `cd3d vault` | `autolab` |
| `"MacroForge"`, `"iterate until diminishing returns"`, close-up macro grading loop, multi-piece high-detail terrain/prop suites | `macro-forge` |
| `"graduate this lab"`, `"promote R&D"`, `"spring clean"` | `lab-graduation` |

---

## 4. ForgeBlitz Autonomous R&D Protocol (`"Run a ForgeBlitz on <goal>"`)
Repeatable two-wave multi-agent R&D & graduation engine backed by `cosplaydad.ops.forgeblitz_breaker` (`init_sprint`, `record_round`, `evaluate`, `write_done`):
- **Wave A (Parallel Rolling-Slot Sandboxes):** Up to **4 concurrent workers** (`max 1 GPU/Blender slot`, multi-model Claude + Gemini fallback chains). Each worker writes strictly inside `labs/active/<sprint_id>/` + `_local_blitz_staging/<sprint_id>/` (Google Drive & `cosplaydad/` 100% read-only) and logs real-code benchmark rounds `R0..Rn` against a 0–100 composite score `S` + fail-closed `floor_pass`.
- **Machine-Enforced Diminishing-Returns Ratchet (`forgeblitz_breaker.py`):** Monotonically snapshots peak passing champions (`KEEP`/`REVERT`), forces 1 distinct architectural pivot after 2 low-gain rounds (`PIVOT_REQUIRED`), and halts cleanly on `STOP_CONVERGED`, `STOP_DIMINISHING_RETURNS`, `STOP_THRASH`, `STOP_EARLY_BLOCKED`, or `STOP_BUDGET_CAP` — emitting `REPORT.md` + `DONE.json` so the next queued sprint launches immediately.
- **Wave B (Single-Writer Graduation):** After all Wave-A `DONE.json` sentinels land, ONE integration engineer promotes winning champions into `cosplaydad/`, wires `cd3d` CLI & Command Center, runs the full `pytest tests/` regression gate (**0 failures**), verifies Drive read-only + VelvetCaliper firewall, and emits `_local_blitz_staging/<blitz>_handoff/HANDOFF.md` for Kevin's commit approval (never `git push` or `firebase deploy`).
