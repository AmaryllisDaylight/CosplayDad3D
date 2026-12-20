# @cosplaydad3d Desktop Workflow & 2-Wave Publishing Guide

Everything runs locally between **`c:\P\CosplayDad3D`** (code, CAD generators, firmware & CLI tools) and **`G:\My Drive\!cosplaydad3d`** (models, photos, and upload kits), paired with the live Builder Support Forum PWA at **`https://cosplaydad3d.web.app`**.

---

## 1. Daily Desktop Launchers

- **`Launch_Command_Center.bat` (`http://127.0.0.1:5055`)** — **Desktop Pipeline Command Center**:
  - **MakerWorld 2-Wave Funnel**: Filter all 73+ models & OpenSCAD suites by **`🎯 5-Yard Line`** (has STL + photos, just needs `.3MF`/upload), **`📸 Wave 1: Needs EmberStage Shoot`** (shoot raw unpainted prints first & publish!), **`📦 MakerWorld_Ready`**, and **`🎨 Wave 2: Hero Paint Queue`**.
  - **EmberStage Inbox**: 1-click ROI crop + dark-velvet lint cleanup + routing from `01_Inbox_Drop/Studio_*` straight into `<Model>/07_Real_Print_Photos/`.
  - **Instagram Queue**: 1-click Explorer open, caption copy, and archive to `03_Posted_Archive/`.
- **`Launch_Glass_Studio.bat` (`http://127.0.0.1:5050`)** — 2D Concept Vault browser & Tripo 3D multi-view job launcher.
- **`start_chainmail.bat`** — Dwarven Octagonal 4-in-1 Chainmail Studio GUI.

---

## 2. The 2-Wave MakerWorld Release Strategy (Beating the Paint Backlog)

1. **Wave 1 — Raw Unpainted `EmberStage` Launch (Fast Pass)**:
   - Place the clean, unpainted Bambu print on the **EmberStage** turntable (`studiopi`).
   - Shoot **1× Dual-Color Cinema Rim** hero + **1× Clean 4000K White** verification shot -> auto-syncs to `01_Inbox_Drop/Studio_*`.
   - Click **✨ Polish & Route** in Command Center (or run `python scripts/emberstage_ingest.py ingest ...`), slice the `.3mf`, run `"makerworld_ready"`, and **publish immediately** so downloads and Boosts start rolling in.
2. **Wave 2 — Selective Hero Paint Queue (Top 10–15% Only)**:
   - Check **`🎨 Wave 2 Paint`** in Command Center *only* on flagship display pieces you genuinely want to paint (or models trending from Wave 1).
   - Once painted, shoot a follow-up set on EmberStage for an Instagram *"Raw Print → Painted Prop"* Reel and refresh the MakerWorld cover!

---

## 3. Builder Support Forum Loop (`https://cosplaydad3d.web.app`)

1. Link `https://cosplaydad3d.web.app` at the bottom of your MakerWorld listings & PDF Build Guides.
2. Tell Antigravity **`"check support"`** (`python scripts/support_forum.py check`).
3. Antigravity inspects any new builder questions (and attached print/wiring photos), checks exact CAD/firmware specs in `c:\P\CosplayDad3D`, drafts the reply, and posts it live with a verified **`🛡️ Official @CosplayDad3D`** badge (`python scripts/support_forum.py reply <id> -m "..." --solve`).
