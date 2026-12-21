# @CosplayDad3D — Unified Cosplay CAD SDK, MakerWorld Pipeline & Support Hub

**Single Code Repo (`c:\P\CosplayDad3D`) + Single Synced Google Drive (`!cosplaydad3d`)** powering `@CosplayDad3D`'s 3D-printed cosplay props, procedural CAD libraries, MakerWorld publishing pipeline, EmberStage Pi 5 photo rig, and Builder Support PWA.

## Quick Setup (Desktop or Laptop)
1. Ensure **Google Drive for Desktop** is signed in so `!cosplaydad3d` is mounted (`cosplaydad.config.find_drive_root()` auto-detects any drive letter).
2. Install the repo as an editable Python package (gives you `import cosplaydad` and the `cd3d` CLI everywhere):
   ```powershell
   pip install -e . --no-build-isolation --no-deps
   ```
3. **Daily Desktop Launchers:**
   - **Desktop Pipeline Command Center (`http://127.0.0.1:5055`)**: `Launch_Command_Center.bat` (or `cd3d command-center`)
   - **Armor Forge RTX 3090 Studio (`http://127.0.0.1:5055`)**: `Launch_Armor_Forge.bat` (`forge_studio/server.py`)
   - **Glass Studio — 2D Concepts & Tripo 3D (`http://127.0.0.1:5050`)**: `Launch_Glass_Studio.bat`
   - **Octagonal 4-in-1 Chainmail Studio GUI**: `start_chainmail.bat`

## Unified CLI (`cd3d`)
```powershell
cd3d status                           # Instant studio dashboard (models, funnel, inbox, active labs)
cd3d sync [--with-pwa]                # Rebuild Single Source of Truth catalog & all derived trackers
cd3d qa path/to/file.3mf              # Run 3D build-plate orientation audit (or preprint QA on STLs)
cd3d render model.stl --preset clay   # Headless Blender studio render (clay | bronze | floating | turnaround)
cd3d pack-3mf kit.json --audit        # Native Bambu multi-plate .3mf packager + audit
cd3d inbox                            # Process 01_Inbox_Drop (HEIC->JPG, EmberStage, CAD routing)
cd3d support check                    # Check open Builder Support Forum threads
cd3d labs                             # List active R&D sprints and archived lab clusters
```

## Repository Architecture
| Folder | Role |
| :--- | :--- |
| **`cosplaydad/`** | Permanent installable Python package: `config`, `catalog` (Single Source of Truth), `cad` (QA, unified `render` & `pack_3mf`, hardware, geometry SDK `libs/`, 14-module `parts/` Foundry SDK, `organic_vault/`, `staff/`, `armor/`), `forge`, `labs/autolab`, `media`, `publishing`, `ops`, and `cli`. |
| **`models/`** | Canonical winning build recipes ONLY (`autolab_v4/`, `embercore_staffs/`, `embercore_bracers/`, `hero_props/`, `mannequins/`). |
| **`generators/`** | Parametric OpenSCAD & Python CAD suites (`viral_makerworld_suite/`, `hype_chains/`, `mini_book_studio/`, `chainmail/`, `tabletop_scad_suite/`, etc.). |
| **`labs/active/`** | Active R&D sandbox — hack freely! Say **"graduate this lab"** when a sprint wins. |
| **`labs/archive/`** | Frozen historical experiments (re-runnable via `python labs/archive/run_archived.py <script>`). |
| **`scripts/`** | Thin compatibility shims for `.bat` launchers & tests + `scripts/franchises/` (`MW_100`–`MW_117`). |
| **`docs/`** | `playbooks/` (living specs), `taxonomies/` (genome tables), and `lab_notes/` (historical postmortems). |
| **`.agents/skills/`** | Modular on-demand AI SOPs keeping `AGENTS.md` fast and slim (`< 4.5 KB`). |
| **`pwa_public/`**, **`gem_image_studio/`**, **`forge_studio/`**, **`arduino/`**, **`tests/`** | Firebase Builder Support PWA, Glass Studio Flask UI, Armor Forge FastAPI engine, ESP32 sketches, and pytest suite. |
