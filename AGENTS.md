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
- **`scripts/`** — Core daily CLI & pipeline engines (`cms_manager.py`, `mw_pipeline.py`, `emberstage_ingest.py`, `command_center.py`, `support_forum.py`, `preprint_qa_gate.py`, `manifold_seal_utils.py`, `cosplaydad_maker_mark.py`, `embercore_led_layers.py`, `slim_and_unpinch_bracer.py`, `slim_shoulder_pauldron.py`, `cover_style_engine.py`, `polish_makerworld_bases_images.py`, `build_makerworld_primed.py`, `promote_primed_to_ready.py`, `build_facebook_community_ready.py`, `stamp_makerworld_url.py`, `sync_support_catalog.py`, `sync_cosplay_catalog.py`, `path_config.py`).
  - **`scripts/franchises/`** — Franchise cosplay accessory engines (`cosplay_series_engine.py`, `genshin_hardware_primitives.py`, `mw99_hero_sculpt_engine.py`, `mw100_motifs.py`) and batch builders (`MW_100`–`MW_117`).
  - **`scripts/archive_jobs/`** — Historical per-model build, sculpt, and render scripts archived out of the core root.
- **`generators/`** — Parametric OpenSCAD & Python CAD suites (`chainmail/`, `christmas_trees/`, `hype_chains/`, `mini_book_studio/`, `ornaments/`, `snowflakes/`, `tabletop_scad_suite/`, `viral_makerworld_suite/`, `wall_projection_plug_pather/`). Heavy `.stl`/`.3mf` exports go to Google Drive, never Git.
- **`assets/mannequins/`** — Fast local cache for adult head & bust mannequin `.stl`s (canonical copies live on Drive at `00_Shared_Assets/Mannequins/`; resolve via `path_config.find_mannequins_dir()`).
- **`arduino/`** — ESP32 firmware sketches (`Embercore_*`, `Flinns_Lantern_ESP32*`; compiled `build/` folders are gitignored).
- **`gem_image_studio/`** — Local Flask UI (`http://127.0.0.1:5050`) reading concept folders directly from `!cosplaydad3d\05_Concept_Vault_And_Lookbooks\04_Gem_Image_Studio_And_Turnarounds\` and saving pulled Tripo `.stl` files straight to `01_Inbox_Drop\`.
- **`pwa_public/`** — Source for the live **`@CosplayDad3D` Builder Support & Q&A Forum PWA** (`https://cosplaydad3d.web.app`, including `catalog.json`, `accessories.html`, `links.html`, and `guide.html`).
- **`tests/`** — Automated test suite (`test_cosplay_pipeline_suite.py`, `test_emberstage_cosplay_bridge.py`).

### B. Google Drive (`!cosplaydad3d\`) — Auto-Detected via `scripts/path_config.py`
> **Single Source of Truth Rule**: Repo docs (`AGENTS.md`, playbooks, scripts) live **only** in Git (`c:\P\CosplayDad3D`), never mirrored at Drive root.
- **`00_Shared_Assets/Mannequins/`** — Canonical adult head & bust mannequin `.stl`s shared across desktop and laptop.
- **`01_Inbox_Drop/`** — **THE SINGLE UNIFIED DROPBOX** for raw iPhone photos (`.HEIC` / `.jpg`), videos (`.MOV` / `.mp4`), Tripo `.stl` pulls, and automated **EmberStage** captures (flat `YYYYMMDD_*` masters + `_manifests/*.json` + `_culled/` or legacy `Studio_YYYYMMDD_*` folders) synced from the Raspberry Pi 5 + `OAK-D` lighting rig.
- **`02_Ready_To_Post/`** — Active Instagram/MakerWorld social batches (`Batch_01_...` through `Batch_40+`).
- **`03_Posted_Archive/`** — Archived social batches after posting (**zero `.HEIC`/`.JFIF` retention policy**).
- **`04_MakerWorld_Models/`** — Product Library (`MW_01`–`MW_99` single models, `MW_100`–`MW_118` nested franchise & suncatcher collections [`537+` sub-kits], and `MW_201`–`MW_224+` viral blitz models; note `MW_60` intentionally has 3 kits: `MW_60_Flinns_Lantern`, `MW_60_Flinns_Lantern_XL_19in`, and `MW_60_Flins_Lantern_Wall_Hook`):
  - **Folder Status Suffixes (`A` vs `AL` STL Hard-Lock Rule)**:
    - `MW_XX_...` — In progress / awaiting review.
    - `MW_XXA_...` — **Approved (`A`)**.
    - `MW_XXAL_...` — **Approved & Locked STLs (`AL`)**: **STRICT AI HARD LOCK ON `.STL` / MESH FILES ONLY.** Never modify, overwrite, move, rename, decimate, or re-process any `.stl` (or `.blend`/`.glb` mesh) inside an `MW_XXAL_...` folder unless the user explicitly asks to unlock it first. **Adding real-print photos/videos (`07_Real_Print_Photos/`), paint/glow concepts (`02_Paint_And_Finish_Concepts/`), sliced `.3mf` profiles (`06_Bambu_3MF_Profile/`), `MakerWorld_Ready/`, and updating `MODEL_LISTING.md` IS allowed and expected!**
  - Stage folders: `01_4Pose_Turnarounds/`, `02_Paint_And_Finish_Concepts/`, `03_Tripo_Raw_90MB/` (never upload), `04_Blender_Working/`, `05_Final_STL_Under500k/`, `06_Bambu_3MF_Profile/`, `07_Real_Print_Photos/`, `08_Build_Guide/` (canonical Stage-8 docs/firmware/BOM/templates), plus distribution kits (`MakerWorld_Primed/`, `MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`).
- **`05_Concept_Vault_And_Lookbooks/`** — Cleanly numbered `01_`–`10_` concept vault (`01_Unsorted_Concept_Drop/`, `02_EmberCore_Paint_And_Glow_Concepts/`, `03_Weapon_And_Prop_Concepts/`, `04_Gem_Image_Studio_And_Turnarounds/`, `05_Trending_Hero_Props/`, `06_Suncatcher_3D_Concepts_And_Riffs/`, `07_4Pose_Character_Sheets/`, `08_Tripo_Raw_GLB_Archive/`, `09_Genshin_Accessories_References/`, `10_Bookshelf_Flair_And_Friends_Concepts/`).
- **`06_Parametric_Suites/`** — Exported STL/3MF/ZIP packages for Hype Chains, Chainmail, Snowflakes, sample printer plates, and utility models.
- **`07_Universal_Tabletop_Base_And_Tray_Suite/`** — 4-part OpenSCAD tabletop wargaming suite & ad campaign assets.
- **`08_Instagram_Advertising_And_MakerWorld_Funnel/`** — Marketing playbook, canonical `live_makerworld_links.json`, `cover_style_registry.json` (Cover System v2.0 layout rotation tracker), and `MakerWorld_Bio_Link_Hub_Preview.html`.
- **`09_EmberStage_Studio_Lighting_Rig/`** — Synced target from `c:\P\Lighting` (`STLs`, `ESP32` DMA firmware, `Pi 5` server, `cosplaydad_models.json` model dropdown catalog, and Build Guides).
- **`10_Muse_social_media_tracking/`** — Social analytics reports, tracking logs, and Muse review notes.
- **`11_Laser_Projects/`** — Laser-cut cosplay & craft files (`.lac`, `.dxf`, `.svg`, and Blender 3D verification).
- **`99_Raw_Originals_Backup/`** — Master photo/video & raw `Studio_Captures/` backup (**zero `.HEIC`/`.JFIF` retention policy**).
- **`pipeline_state.json`, `MAKERWORLD_STATUS_TRACKER.md` & `TRACKER.md`** — Persistent 2-Wave MakerWorld pipeline state for `Launch_Command_Center.bat`.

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
  Read and follow **`c:\P\CosplayDad3D\MAKERWORLD_READY_PLAYBOOK.md`** (and `.agents/skills/makerworld-ready/SKILL.md`) AND **`c:\P\CosplayDad3D\BUILD_GUIDE_WRITING_PLAYBOOK.md`** (MANDATORY plain-English, zero-jargon, beginner/teenager-friendly writing rules for all customer-facing Build Guides & descriptions!) to build `<Target_Folder>/MakerWorld_Ready/`, `<Target_Folder>/Instagram_Ready/`, and `<Target_Folder>/Facebook_And_Community_Ready/` (via `python scripts/build_facebook_community_ready.py <MODEL>`), then stamp the live URL post-publish via `python scripts/stamp_makerworld_url.py <MODEL> <LIVE_URL> [--dm-keyword KEYWORD]`.
  - **MANDATORY COVER SYSTEM v2.0 (`scripts/cover_style_engine.py`)**: NEVER generate identical emerald-pill centered covers! Every new MakerWorld cover MUST use the 5-category accent map (`ornaments`=Gold `#F5CE57`, `shelf_sitters`=Warm Amber `#EB7A14`, `mini_utility`=Emerald Green `#14CA76`, `cosplay_props`=Electric Cyan `#22D3EE`, `lamps_led`=Vibrant Magenta `#F43F8E`) across top pill, subtitle, borders, and directional rim light, rotate compositions via `suggest_next_layout(cover_style_registry.json, category)` so no two siblings repeat a layout back-to-back, vary hero scale (`65%`–`92%`), and pass a visual **`120 px` thumbnail test**.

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
- **MANDATORY 3D Build-Plate Orientation & Separate-Object `.3mf` Gate (`scripts/audit_3mf_build_plate.py`)**:
  - **NEVER ship a `.3mf` without running `python c:\P\CosplayDad3D\scripts\audit_3mf_build_plate.py <file.3mf>` until `0` failures AND visually inspecting the rendered `*_PlateAudit_3D.jpg` (High `3/4` Iso + Low Bed-Horizon Side View!) via `read_file`!**
  - **Zero Merged Multi-Part Blobs**: Every physical part on a `.3mf` plate MUST be its own separate clickable `<object>` (`islands == 1` per object, except deliberate print-in-place chainmail/gears) so users can move, clone, or delete individual parts in 1 click in Bambu Studio.
  - **Zero Knife-Edge Standing Parts or Floating Curves**: Design flat planar bottoms (`Z0_area >= 25 mm²`, `H / min_base <= 4.5` when unsupported, `min_z <= 0.15 mm`); for tall curved shells requiring supports (`H > 100 mm`), include a hidden flat chin/base landing pad + `>= 8–10 mm` outer brim + sturdy build-plate-only tree supports.
- **Signature Reusable Mask Hardware — Standard Mask/Helmet Clip Option (`scripts/cosplaydad_mask_buckle.py` v2.0)**: Use the `@CosplayDad3D` **v2.0 Long-Lever 3-Prong Fastex** low-profile `6.6 mm` compliant side-release mask buckle as our standard/go-to clip style (or primary clip option) across all cosplay masks & helmets — **never use floppy open G-hooks or short-stub prongs**:
  - Long tapered flex beams (`~18.2 mm` free lever, `~2.9 N` effortless click-in, `<= 1.68%` max PLA strain even at over-pinch hard-stop), `-6°` self-energizing deadbolt (`3.6 mm` total lock), long `14 mm` self-centering entry funnel, twin floor-to-roof mouth ribs (`<= 8.9 mm` throat bridge, zero supports), `+0.90 mm` Z play, `+0.95 mm` axial over-travel, integrated no-sew wavy-grip elastic tails (`3/4"` or `1"`), and optional 3-way crown hub (`top_strap_hub=True`) for 5-strap masks.
- **`@cosplaydad3d` Foundry Maker's Mark (`scripts/cosplaydad_maker_mark.py`)**: Embed **ONLY** the full Primary Armorer's Shield (`COSPLAY / DAD 3D`, `>= 20.0 mm` shield width where clear flat inscribed radius `>= 13.4 mm`, `0.68–0.78 mm` deboss) on a hidden flat base or non-lit cavity. **NEVER use the `CD3D` mini touchmark (permanently retired)** — either fit the full `COSPLAY / DAD 3D` shield cleanly, or leave the part unmarked.

---

## 6. Headless 3D Toolchain & Cosplay Mask Ergonomics (`HEADLESS_3D_TOOLCHAIN_PLAYBOOK.md`)

> **MANDATORY READING FOR MASKS, HELMETS & 3D CAD SELECTION**: Read **`c:\P\CosplayDad3D\HEADLESS_3D_TOOLCHAIN_PLAYBOOK.md`** (and `.agents/skills/cosplay-mask-ergonomics/SKILL.md`) to pick the right installed open-source engine for each job:
- **Blender 5.2.3 LTS** (`bmesh`, `BVHTree`/`KDTree` raycasting, $C^\infty$ Parallel-Frame face-wrapping, studio clay renders) + **`manifold3d`** (`<0.4s` guaranteed-watertight C++ 3D booleans) + **`build123d`** (OpenCascade BREP mechanical CAD, fillets, clasps, electronics chassis) + **OpenSCAD Nightly (`--backend=manifold`)** + **`PyMeshLab`** + **`Adult_Cosplay_Head_Mannequin_mm.stl`** (`assets/mannequins/`).
