# CyberBrick R&D Lab (`labs/active/cyberbrick/`)

> **Separation Rule:** All **CyberBrick** projects use the **`CB_##`** numbering scheme (never `MW_##`) and live separately from standard `04_MakerWorld_Models/MW_##` releases.

## Folder Map
- **Local Git Code (Python CAD scripts, `.json` config templates, MicroPython `boot.py` scripts):**
  - `c:\P\CosplayDad3D\labs\active\cyberbrick\shared\` — Reusable CyberBrick hardware envelopes (`XA003`, `XA004`, `XA005`, `PG001`, `PG002`, `PG003`, `LA002`/`LA003`/`LA008`, `XA006`, `XA007`, `PC003`, Slip Ring) + Universal Quick-Swap Core Sled (`core_sled.py`).
  - `c:\P\CosplayDad3D\labs\active\cyberbrick\cb01_<slug>\` — Per-project parametric CAD & assembly build scripts.
- **Google Drive Heavy Assets (STEP files, STLs, `.3mf`, exports, photos, PDFs, `MakerWorld_Ready`):**
  - `G:\My Drive\!cosplaydad3d\12_CyberBrick_Projects\`
    - `00_Reference_CAD_And_Docs/` — Official Bambu CyberBrick STEP models, specs, and initiative brief.
    - `01_Shared_Core_Sled_And_Remote/` — Universal Quick-Swap Core Sled & Official Standard Remote STLs/`.3mf`.
    - `02_Concepts_And_Brainstorm/` — Ranked concept menu & decision docs.
    - `CB_01_<Slug>/` — Per-model heavy assets:
      - `01_Concept_And_Specs/`
      - `02_CAD_And_Exports/`
      - `03_Bambu_3MF_Profile/`
      - `04_CyberBrick_Config_JSON/` (`.json` / MicroPython `.zip` + Control Layout Diagram)
      - `05_Assembly_Guide_PDF/`
      - `06_Real_Print_Photos_And_GIFs/`
      - `07_MakerWorld_Ready/`

## Mandatory CyberBrick Release Gates
1. `cd3d qa <file.3mf>` (0 failures, clickable separate `<object>` per part) + visual check of `*_PlateAudit_3D.jpg`.
2. Real-hardware Bluetooth pairing & test of `.json` (or MicroPython `.zip` with root `boot.py`, `<= 800 kB` unzipped / `<= 250 kB` zipped).
3. Control Layout Diagram (1 per `.json`), step-by-step PDF/video Assembly Guide, and kit-matched Maker's Supply BOM (`ZK006` / `ZK004` / `ZK003`).
4. Select **"Yes (earn extra points reward)"** on Bambu Studio prompt when uploading to unlock CyberBrick fields.
