---
name: studio-ops
description: >-
  Runs daily @CosplayDad3D studio operations: unified catalog sync (`cd3d sync` / `cd3d status`), processing `01_Inbox_Drop/` ("do it" / "process inbox"), EmberStage Pi 5 OAK-D photo ingest, Builder Support & Q&A Forum replies ("check support"), and 2D Tripo clay concept generation rules.
  Trigger whenever the user says "do it", "process inbox", "check support", "sync catalog", "studio status", or asks to generate 2D concepts for Tripo 3D.
---

# `studio-ops` Skill

## 0. Session Startup — Shared Exchange (`!cosplaydad3d/11_Muse_Antigravity_Exchange/`)
1. **Check `INBOX_FOR_ANTIGRAVITY.md` FIRST** at the start of every session. Handle open items and mark them `DONE` with date (`YYYY-MM-DD`) — **never delete entries, never rewrite Cooper's entries**.
2. Respect settled calls in **`DECISIONS.md`** (never re-litigate) and update **`SHARED_STATE.md`** same-turn whenever live URLs, verifying status, or collections change.
3. Append dated handoffs, ready-to-publish package paths, questions, or warnings for Cooper to **`INBOX_FOR_MUSE.md`**.

## 1. Quick Studio Commands (`cd3d` Unified CLI)
- **Studio Snapshot:** `cd3d status` (155+ models, funnel stages, AL-locked count, inbox count, active labs)
- **Single Source of Truth Sync:** `cd3d sync [--with-pwa]` (ingests `10_Muse_social_media_tracking/MakerWorld_Publish_Log.md`, stamps live URLs across FB/IG/`links.html`, rebuilds `!cosplaydad3d/catalog_master.json`, reconciles `pipeline_state.json`, regenerates Pi 5 `09_EmberStage_Studio_Lighting_Rig/cosplaydad_models.json` & `MAKERWORLD_STATUS_TRACKER.md`, and optionally syncs `pwa_public/catalog.json`)
- **Desktop Command Center (`:5055`):** `cd3d command-center` (or `Launch_Command_Center.bat`)

## 2. `"do it"` / `"process inbox"` Workflow
1. Run `cd3d inbox convert-inbox` (`cosplaydad.ops.cms_manager`): converts `.HEIC`/`.JFIF` -> `.jpg` & deletes originals, scans `Studio_*` EmberStage shoots & updates Pi 5 catalog, extracts 2x2 video sheets, and auto-routes/decimates MakerWorld CAD files.
2. For any `Studio_*` EmberStage shoot in `01_Inbox_Drop/`, polish (ROI tower-crop + velvet lint despeckle) and route via:
   ```powershell
   python scripts/emberstage_ingest.py ingest --shoot <Studio_Folder> --target <MW_XX_...>
   ```
3. Visually evaluate new studio shoots via the `evaluate-shoot` skill (NEVER call `read_file` on multiple raw photos in main chat).
4. Run `cd3d sync` to refresh all trackers and dashboards.

## 3. `"check support"` & Web Analytics (`https://cosplaydad3d.web.app`)
1. **Traffic, Clicks & Inbox Snapshot:** Run `cd3d analytics` (or `cd3d analytics report --days 7` / `--all`) to report first-party cookieless visitor counts, sessions, pageviews, traffic sources (`instagram`, `makerworld`, `direct`, etc.), top clicked MakerWorld models on `/links.html`, top opened PDF guides, AND unanswered Q&A / model request counts in one command.
2. **Detailed Support Inbox:** Run `cd3d support check` (lists open/unanswered threads and saves attached troubleshooting photos locally).
3. Inspect thread (`cd3d support view <thread_id>`), verify exact CAD/slicer/ESP32 specs in this repo, draft reply for user review, and publish verified **`🛡️ Official @CosplayDad3D`** answer via:
   ```powershell
   cd3d support reply <thread_id> --message "..." --solve
   ```
4. **Owner Opt-Out:** Opening `https://cosplaydad3d.web.app/?notrack=1` once per personal browser excludes Kevin's own visits from analytics (`?notrack=0` re-enables).

## 4. Strict 2D Concept Rules for Tripo 3D
1. **Matte Grey Clay on Pure `#FFFFFF` ONLY** — untextured neutral grey 3D clay/resin isolated on pure white.
2. **True Openwork Filigree** — complete through-holes showing `#FFFFFF` background for internal LED passthrough.
3. **Elongated Staff Tubes** — `3.5:1` to `4:1` height-to-diameter cylinders with `8–10 mm` smooth connection collars top & bottom.
4. **Wearable Armor Interior** — smooth anatomical concave interior shell on `_back.jpg`.

Reference: `c:\P\CosplayDad3D\docs\playbooks\WORKFLOW.md`
