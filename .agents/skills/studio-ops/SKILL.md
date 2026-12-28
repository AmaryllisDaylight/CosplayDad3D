---
name: studio-ops
description: >-
  Runs daily @CosplayDad3D studio operations: Zero-Idle Print Picker & Queue ("what should I print", "show me the print queue", "overnight print", "I started/printed MW_...", "loaded spools are..."), unified catalog sync (`cd3d sync` / `cd3d status`), processing `01_Inbox_Drop/` ("do it" / "process inbox"), EmberStage Pi 5 OAK-D photo ingest, Builder Support & Q&A Forum replies ("check support"), and 2D Tripo clay concept generation rules.
  Trigger whenever the user asks what to print, asks for the print queue, reports starting/finishing/skipping a print or changing AMS spools, says "do it", "process inbox", "check support", "sync catalog", "studio status", or asks to generate 2D concepts for Tripo 3D.
---

# `studio-ops` Skill

## 0. Session Startup — Shared Exchange (`!cosplaydad3d/11_Muse_Antigravity_Exchange/`)
1. **Check `INBOX_FOR_ANTIGRAVITY.md` FIRST** at the start of every session. Handle open items and mark them `DONE` with date (`YYYY-MM-DD`) — **never delete entries, never rewrite Cooper's entries**.
2. Respect settled calls in **`DECISIONS.md`** (never re-litigate) and update **`SHARED_STATE.md`** same-turn whenever live URLs, verifying status, or collections change.
3. Append dated handoffs, ready-to-publish package paths, questions, or warnings for Cooper to **`INBOX_FOR_MUSE.md`**.

## 1. Quick Studio Commands (`cd3d` Unified CLI)
- **Studio Snapshot:** `cd3d status` (235+ models, funnel stages, AL-locked count, inbox count, active labs)
- **Single Source of Truth Sync:** `cd3d sync [--with-pwa]` (ingests `10_Muse_social_media_tracking/MakerWorld_Publish_Log.md`, stamps live URLs across FB/IG/`links.html`, rebuilds `!cosplaydad3d/catalog_master.json`, reconciles `pipeline_state.json`, regenerates Pi 5 `09_EmberStage_Studio_Lighting_Rig/cosplaydad_models.json` & `MAKERWORLD_STATUS_TRACKER.md`, and optionally syncs `pwa_public/catalog.json`)
- **Desktop Command Center + Zero-Idle Print Cockpit (`:5055`):** `cd3d command-center` (or `Launch_Command_Center.bat`, print queue tab at `http://127.0.0.1:5055/print-queue`)

## 1B. Plain-English Zero-Idle Print Queue (Kevin NEVER Memorizes Flags!)
### Workshop Fleet & Push-Only Spool Law (NON-NEGOTIABLE)
- **Kevin's Real Physical Fleet:** **`2× Bambu Lab P2S`** (`p2s_1`, `p2s_2` — `256×256×256 mm` each) + **`1× Bambu Lab H2S`** (`h2s` — `340×320×340 mm` large-format). **NO physical A1 Mini** (`a1m` is disabled in `.local_cache/scheduler/printer_fleet.json`; keep A1 Mini strictly as a MakerWorld downloadable `.3mf` profile target, NEVER recommend physical prints for an A1 Mini!).
- **Push-Only Filament Palette Rule (NEVER Ask Kevin for Spools!):** Kevin hates tracking or entering spool colors. **NEVER ask *"What 4 colors are in your P2S?"* or ask him to enter spools.** Instead:
  1. **YOU prescribe the color batch** (e.g., *"Load Matte Black + Basic Grey on P2S #1 — here are 4 back-to-back high-ROI prints in those exact colors"*),
  2. Immediately record the colors YOU told him to load via `cd3d next-print spools set <printer> ...`, and
  3. **Stay in those exact colors** for follow-up picks until you deliberately propose a new color-batch switch (or Kevin volunteers a spool change on his own).

Translate casual print questions directly into `cd3d next-print` / `cd3d queue` commands, and present concise decision cards across his real **`P2S #1`, `P2S #2`, and `H2S`** fleet with **exact clickable `file:///` `.3mf` links**, estimated finish clock time, and prescribed batch colors (NEVER dump raw CLI walls):

| What Kevin Says (Examples) | What Antigravity Runs Automatically |
| :--- | :--- |
| *"What should I print?"* / *"Printers are idle"* / *"Show me the print queue"* | `cd3d next-print --printer all --top 5` (covers `p2s_1`, `p2s_2`, `h2s`; auto-picks time window from local clock; show Top 3–5 **Print Now** + Top 3 **Already-Printed Fast Wins** + prescribed batch colors!) |
| *"I have 2 hours"* / *"Quick print"* / *"Something big for the H2S"* | `cd3d next-print --window quick --max-hours 2` / `--printer h2s` |
| *"Overnight print?"* / *"Finish by 7am"* / *"Weekend batch"* | `cd3d next-print --window overnight --printer all` / `--finish-by 07:00` / `--window weekend --hours 36 --printer all` |
| *"I'm printing MW_213 on P2S #1"* / *"Started MW_213"* | `cd3d queue start <matched_MW_id> --printer p2s_1` (resolve short `MW_213` to full model ID automatically!) |
| *"I printed MW_213"* / *"Finished MW_213, took 2.6h, peg was tight"* | `cd3d queue done <matched_MW_id> [--actual-hours 2.6 --actual-grams G --fit-note "..."]` — **then proactively suggest the #1 next same-color print in 1 line so the bed never sits cold!** |
| *"Skip MW_208"* / *"Snooze MW_243 for a week"* | `cd3d queue skip <id> --reason "..."` / `cd3d queue snooze <id> --days 7` |
| *(If Kevin volunteers)* *"I threw Gold on P2S #2"* | Silently update `cd3d next-print spools set p2s_2 ...` without nagging |
| *"Open the print queue app"* / *"Show me the visual queue"* | Launch Command Center (`:5055/print-queue`) and give Kevin the clickable URL |

**Proactive Zero-Idle Rule:** Whenever Kevin finishes `"do it"` (EmberStage photo ingest) OR marks a print done, check `cd3d next-print --printer all --top 1` and add a **1-line nudge** at the bottom (*"Bed free? Next same-color pick: `MW_XXX` — 2.4h, Grey, `[.3mf link]`"*).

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
