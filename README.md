# @CosplayDad3D — Unified Cosplay CAD, MakerWorld Pipeline & Support Hub

Code repository for **@cosplaydad3d** (Kevin McKinney), paired with the synced Google Drive asset library (`!cosplaydad3d`, auto-detected on any drive letter via `scripts/path_config.py`) and the live Builder Support PWA (`https://cosplaydad3d.web.app`).

> **Single Source of Truth**: See **[AGENTS.md](AGENTS.md)** for the full directory map, rules (`AL` STL hard-lock, zero-`.HEIC` policy), CLI shortcuts, and engineering playbook index. See **[WORKFLOW.md](WORKFLOW.md)** for the daily 2-Wave publishing workflow.

---

## Quick Setup (Desktop or Laptop)

1. **Sign in to Google Drive for Desktop** so `!cosplaydad3d` is mounted (auto-detected across `C:`–`Z:` by `scripts/path_config.py`).
2. **Clone the repository**:
   ```powershell
   git clone https://github.com/AmaryllisDaylight/CosplayDad3D.git c:\P\CosplayDad3D
   ```
3. **Install dependencies & register the Explorer folder launcher** (optional on new machines):
   ```powershell
   pip install pillow pillow-heif flask requests python-dotenv manifold3d trimesh numpy scipy python-docx
   python c:\P\CosplayDad3D\scripts\open_folder_protocol.py --register
   ```
4. **Launch Desktop Apps**:
   - **Pipeline Command Center (`http://127.0.0.1:5055`)**: `Launch_Command_Center.bat`
   - **Glass Studio (`http://127.0.0.1:5050`)**: `Launch_Glass_Studio.bat`
   - **Chainmail Studio GUI**: `start_chainmail.bat`

---

## Repository Layout

- `scripts/` — Core daily pipeline, EmberStage ingest, Command Center, QA gate, and publishing engines
  - `scripts/franchises/` — Franchise cosplay accessory engines & `MW_100`–`MW_117` batch builders
  - `scripts/archive_jobs/` — Archived per-model build, sculpt, and render scripts
- `generators/` — Parametric OpenSCAD & Python CAD generators (`chainmail/`, `snowflakes/`, `hype_chains/`, `mini_book_studio/`, `tabletop_scad_suite/`, `viral_makerworld_suite/`, etc.)
- `assets/mannequins/` — Local mannequin cache (canonical `.stl` copies live in Google Drive `00_Shared_Assets/Mannequins/`)
- `arduino/` — ESP32 lighting firmware (`Embercore_*`, `Flinns_Lantern_ESP32*`)
- `gem_image_studio/` — 2D Concept Vault & Tripo 3D local web studio
- `pwa_public/` — Live Firebase Hosting source (`https://cosplaydad3d.web.app`)
- `tests/` — Automated pipeline & EmberStage bridge tests (`python -m unittest discover -s tests`)

## Engineering Playbooks

- [AGENTS.md](AGENTS.md) — Master system guide, folder architecture & AI rules
- [WORKFLOW.md](WORKFLOW.md) — Daily desktop & 2-Wave MakerWorld publishing workflow
- [ARMOR_PROCESSING_PLAYBOOK.md](ARMOR_PROCESSING_PLAYBOOK.md) — Wearable bracers & pauldrons
- [PROP_ENGINEERING_PLAYBOOK.md](PROP_ENGINEERING_PLAYBOOK.md) — Multi-part props, lanterns & Maker's Mark
- [HEADLESS_3D_TOOLCHAIN_PLAYBOOK.md](HEADLESS_3D_TOOLCHAIN_PLAYBOOK.md) — Blender 5.2, `manifold3d`, `build123d`, masks & helmets
- [MAKERWORLD_READY_PLAYBOOK.md](MAKERWORLD_READY_PLAYBOOK.md) — Three-Folder upload & distribution kits
