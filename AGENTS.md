# @cosplaydad3d Unified System Guide (CMS + MakerWorld 3D Pipeline + EmberStage + Support Hub)

> **Single Project & Single Dropbox**: `c:\P\CosplayDad3D` (code, generators, firmware, playbooks, and PWA) and the synced Google Drive directory (`!cosplaydad3d` — all heavy 3D meshes, photos, videos, and packages) power the entire ecosystem for **@cosplaydad3d** (Kevin McKinney).
>
> **Single Dropbox Rule**: There is only **ONE** Inbox Drop folder across the entire system: **`G:\My Drive\!cosplaydad3d\01_Inbox_Drop\`** (auto-detected on any drive letter via `scripts/path_config.py`).

---

## 1. Quick Setup (Desktop or Laptop)

1. **Make sure Google Drive for Desktop is signed in** so `!cosplaydad3d` is mounted (`scripts/path_config.py` auto-detects `!cosplaydad3d` across `C:`–`Z:` and auto-starts `GoogleDriveFS.exe` if needed).
2. **Clone this repository**:
   ```powershell
   git clone https://github.com/AmaryllisDaylight/CosplayDad3D.git c:\P\CosplayDad3D
   ```
3. **Launch Desktop Apps**:
   - **Desktop Pipeline Command Center (`http://127.0.0.1:5055`)**: `c:\P\CosplayDad3D\Launch_Command_Center.bat`
   - **Glass Studio — 2D Concepts & Tripo 3D (`http://127.0.0.1:5050`)**: `c:\P\CosplayDad3D\Launch_Glass_Studio.bat`
   - **Octagonal 4-in-1 Chainmail Studio GUI**: `c:\P\CosplayDad3D\start_chainmail.bat`

---

## 2. Clean Architecture: Code (`c:\P\CosplayDad3D`) vs. Heavy Assets (`!cosplaydad3d`)

### A. Code Repository (`c:\P\CosplayDad3D\` — Git-Tracked, Zero Heavy Binaries)
- **`scripts/`** — Core daily CLI & pipeline engines (`cms_manager.py`, `mw_pipeline.py`, `emberstage_ingest.py`, `command_center.py`, `support_forum.py`, `preprint_qa_gate.py`, `manifold_seal_utils.py`, `cosplaydad_maker_mark.py`, `embercore_led_layers.py`, `slim_and_unpinch_bracer.py`, `slim_shoulder_pauldron.py`, `polish_makerworld_bases_images.py`).
  - **`scripts/archive_jobs/`** — Historical per-model surgical scripts (`polish_mw38_*`–`mw62_*`, `build_mw60_*`, etc.) archived out of the way.
- **`generators/`** — Parametric OpenSCAD & Python CAD suites (`chainmail/`, `snowflakes/`, `hype_chains/`, `tabletop_scad_suite/`).
- **`arduino/`** — ESP32 firmware sketches (`Embercore_*`, `Flinns_Lantern_ESP32*`; compiled `build/` folders are gitignored).
- **`gem_image_studio/`** — Local Flask UI (`http://127.0.0.1:5050`) reading concept folders directly from `!cosplaydad3d\05_Concept_Vault_And_Lookbooks\04_Gem_Image_Studio_And_Turnarounds\` and saving pulled Tripo `.stl` files straight to `01_Inbox_Drop\`.
- **`pwa_public/`** — Source for the live **`@CosplayDad3D` Builder Support & Q&A Forum PWA** (`https://cosplaydad3d.web.app`).

### B. Google Drive (`!cosplaydad3d\`) — Auto-Detected via `scripts/path_config.py`
- **`01_Inbox_Drop/`** — **THE SINGLE UNIFIED DROPBOX** for raw iPhone photos (`.HEIC` / `.jpg`), videos (`.MOV` / `.mp4`), Tripo `.stl` pulls, and automated **`Studio_YYYYMMDD_*`** capture folders synced from the **EmberStage** Raspberry Pi 5 + `OAK-D` lighting rig.
- **`02_Ready_To_Post/`** — Active Instagram/MakerWorld social batches (`Batch_01_...` through `Batch_38_...`).
- **`03_Posted_Archive/`** — Archived social batches after posting.
- **`04_MakerWorld_Models/`** — 7-Stage Product Library (`MW_01` through `MW_69+`; note `MW_60` intentionally has 3 distinct kits: `MW_60_Flinns_Lantern`, `MW_60_Flinns_Lantern_XL_19in`, and `MW_60_Flins_Lantern_Wall_Hook`):
  - **Folder Status Suffixes (`A` vs `AL` STL Hard-Lock Rule)**:
    - `MW_XX_...` — In progress / awaiting review.
    - `MW_XXA_...` — **Approved (`A`)**.
    - `MW_XXAL_...` — **Approved & Locked STLs (`AL`)**: **STRICT AI HARD LOCK ON `.STL` / MESH FILES ONLY.** Never modify, overwrite, move, rename, decimate, or re-process any `.stl` (or `.blend`/`.glb` mesh) inside an `MW_XXAL_...` folder unless the user explicitly asks to unlock it first. **Adding real-print photos/videos (`07_Real_Print_Photos/`), paint/glow concepts (`02_Paint_And_Finish_Concepts/`), sliced `.3mf` profiles (`06_Bambu_3MF_Profile/`), `MakerWorld_Ready/`, and updating `MODEL_LISTING.md` IS allowed and expected!**
  - Stage folders: `01_4Pose_Turnarounds/`, `02_Paint_And_Finish_Concepts/`, `03_Tripo_Raw_90MB/` (never upload), `04_Blender_Working/`, `05_Final_STL_Under500k/`, `06_Bambu_3MF_Profile/`, `07_Real_Print_Photos/`, plus optional `MakerWorld_Ready/` upload kit.
- **`05_Concept_Vault_And_Lookbooks/`** — 2D AI concepts, 4-pose turnarounds, and `04_Gem_Image_Studio_And_Turnarounds/`.
- **`06_Parametric_Suites/`** — Exported STL/3MF/ZIP packages for Hype Chains, Chainmail, Snowflakes, and utility models.
- **`07_Universal_Tabletop_Base_And_Tray_Suite/`** — 4-part OpenSCAD tabletop wargaming suite & ad campaign assets.
- **`08_Instagram_Advertising_And_MakerWorld_Funnel/`** — Marketing & bio-link funnel docs.
- **`09_EmberStage_Studio_Lighting_Rig/`** — Synced target from `c:\P\Lighting` (`STLs`, `ESP32` DMA firmware, `Pi 5` server, `cosplaydad_models.json` model dropdown catalog, and Build Guides).
- **`99_Raw_Originals_Backup/`** — Master photo/video & raw `Studio_Captures/` backup (**zero `.HEIC`/`.JFIF` retention policy**).
- **`pipeline_state.json` & `TRACKER.md`** — Persistent 2-Wave MakerWorld pipeline state for `Launch_Command_Center.bat`.

### C. Strict Visual Rules When Generating New 2D Concepts for Tripo 3D
1. **Matte Grey Clay on Pure White Background ONLY (`#FFFFFF`)**: Untextured matte neutral grey 3D clay/resin model isolated on pure `#FFFFFF`.
2. **True Openwork Filigree (Light-Passthrough)**: Complete through-holes showing `#FFFFFF` background so internal LEDs shine through.
3. **Elongated Staff Tube Geometry**: `3.5:1` to `4:1` height-to-diameter cylinders with `8–10mm` smooth connection collars top and bottom.
4. **Wearable Armor Interior Geometry**: Smooth anatomical concave interior shell on `_back.jpg`.

---

## 3. Core CLI Commands & Shortcuts

Whenever the user says:
- **`"do it"`** or **`"process inbox"`**:
  1. Run `python scripts/cms_manager.py convert-inbox` (converts `.HEIC`/`.JFIF` -> `.jpg` & deletes originals, scans `Studio_*` EmberStage shoots & updates `cosplaydad_models.json`, extracts 2x2 video sheets, and auto-routes/decimates MakerWorld CAD files).
  2. For any `Studio_*` EmberStage shoot in `01_Inbox_Drop`, polish (ROI tower-crop + dark velvet lint despeckle) and route to its target model via:
     ```powershell
     python scripts/emberstage_ingest.py ingest --shoot <Studio_Folder> --target <MW_XX_...>
     ```
  3. Visually inspect new photos/renders via `read_file` and rebuild local tracker (`python scripts/cms_manager.py build-dashboard`).
- **`"check support"`** (Builder Support & Q&A Forum at `https://cosplaydad3d.web.app`):
  1. Run `python scripts/support_forum.py check` (lists open/unanswered builder threads and saves any attached troubleshooting photos locally so you can inspect them via `read_file`).
  2. Inspect thread details (`python scripts/support_forum.py view <thread_id>`), verify exact CAD/slicer/ESP32 specs in this workspace, draft the answer for user review, and publish the verified **`🛡️ Official @CosplayDad3D`** reply via:
     ```powershell
     python scripts/support_forum.py reply <thread_id> --message "..." --solve
     ```
- **`"core it"`** (EmberCore 3-Layer LED Stack):
  ```powershell
  python c:\P\CosplayDad3D\scripts\embercore_led_layers.py --project MW_XX_EmberCore_...
  ```
- **`"makerworld_ready"`** (e.g., **`"makerworld_ready for <folder>"`**):
  Read and follow **`c:\P\CosplayDad3D\MAKERWORLD_READY_PLAYBOOK.md`** (and `.agents/skills/makerworld-ready/SKILL.md`) to build `<Target_Folder>/MakerWorld_Ready/`.

---

## 4. Cosplay Bracer & Shoulder Pauldron 3D Processing Playbook (`ARMOR_PROCESSING_PLAYBOOK.md`)

> **MANDATORY READING BEFORE PROCESSING ANY NEW ARMOR STL**: Read **`c:\P\CosplayDad3D\ARMOR_PROCESSING_PLAYBOOK.md`** first and reuse the proven scripts in `c:\P\CosplayDad3D\scripts\`!

- **Non-Destructive & Watertight Rules**:
  - Never modify `.stl` / mesh files inside `MW_XXAL_*` folders (`AL` = Approved & Locked STLs). Always lock `*_v1.stl` read-only and verify its SHA-256 after export.
  - Keep **only 3 STLs** in `05_Final_STL_Under500k/` (`*_v1.stl`, `*_Clean_mm.stl`, and `*_StrapSlots_mm.stl` / `*_StrapBridges_mm.stl`); archive superseded test STLs to `04_Blender_Working/_Superseded_Tests/`.
  - Every exported `*_mm.stl` must pass `scripts/manifold_seal_utils.py` (`open_edges == 0`, `nonmanifold_edges == 0`, `degenerate_tris == 0`, `count_islands == 1`).
- **Forearm Bracers (`215 mm` scale)**: Open narrow wrists to **`>= 62–65 mm` clear inner width** via localized bottom-only $C^\infty$ radial cuff flare; carve monolithic `360°` `KDTree`-guarded inner channel (`>= 5.0–5.65 mm` wall); recess 4 `1-inch` (`27.8 × 3.8 mm`) diamond-tip strap slots onto the inner half of the rear flange.
- **Shoulder Pauldrons (`220 mm` scale)**: Pole-free `(z, phi)` 3D elliptical dome hollowing (`>= 5.0 mm` wall, `count_islands == 1`) + 3-Point Hidden Underside `1-Inch` (`26.0 × 3.6 mm`) Footman-Bridge Rig (`~10–14 mm` inside outer side borders).

---

## 5. Multi-Part Cosplay Prop, Lantern & Maker's Mark Playbook (`PROP_ENGINEERING_PLAYBOOK.md`)

> **MANDATORY PRE-PRINT QA GATE**: Before declaring ANY multi-part prop, lantern, weapon, or articulated kit ready to print, read **`c:\P\CosplayDad3D\PROP_ENGINEERING_PLAYBOOK.md`** and run **`python c:\P\CosplayDad3D\scripts\preprint_qa_gate.py`** until **0 failures** remain!

- **Structural Necks, Monolithic Hinges & USB-C Pass-Through**: `>= 4.8–5.5 mm` (`Regular`) / `>= 6.8–8.0 mm` (`XL`) mullions; uncut monolithic double-shear hinge lugs on `LED_1` (`<= 250 mm`); `360°`-unbroken vertical keyed spigot plugs (`XL LED_7`); `LED_6` USB-C/ESP32 slots `>= 13.5–17.4 mm` wide.
- **Goldilocks Dovetails, Optical Diffusers & Vertical Show Faces**: `0.17–0.22 mm/side` XY + `0.20–0.25 mm` Z slip clearances (`Ø6×3mm` magnets); **`1.64 mm`** translucent diffusers (`4 × 0.41 mm` concentric walls, `0%` sparse infill); vertical dual-sided finials (`0` supports).
- **`@cosplaydad3d` Foundry Maker's Mark (`scripts/cosplaydad_maker_mark.py`)**: Embed Primary Shield (`COSPLAY / DAD 3D`) or Mini Touchmark (`CD3D`) (`0.68–0.78 mm` deboss) inside a hidden non-`Z=0`, non-lit cavity.
