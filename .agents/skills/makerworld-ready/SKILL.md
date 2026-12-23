---
name: makerworld-ready
description: >-
  Prepares a complete, high-converting Three-Folder upload & distribution package (`MakerWorld_Ready/`, `1440x1920` 3:4 `Instagram_Ready/`, and clean un-annotated `Facebook_And_Community_Ready/`) for any 3D model, multi-part LED prop, or OpenSCAD project, plus post-publish live MakerWorld URL stamping and mandatory Pre-Handoff Reality Audit (`cd3d audit`).
  Trigger whenever the user says `makerworld_ready`, asks to polish photos/renders for MakerWorld, Instagram, or Facebook/Reddit communities, or wants MakerWorld upload answers, Build Guide/BOM PDFs, and Word docs.
---

# `makerworld-ready` Skill

Whenever triggered (`makerworld_ready`), read and execute every step in:
`c:\P\CosplayDad3D\docs\playbooks\MAKERWORLD_READY_PLAYBOOK.md` and **`c:\P\CosplayDad3D\docs\playbooks\BUILD_GUIDE_WRITING_PLAYBOOK.md`** (mandatory zero-jargon, beginner/teenager-friendly tone for ALL Build Guides, PDFs, and MakerWorld descriptions!).

## Core Deliverables Checklist
1. **Single Flat Numbered `MakerWorld_Ready/` Folder** (never split `4:3` and `3:4` into subfolders; stage CAD renders & Documentation PDFs in the same numbered folder):
   - `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (generated via `python-docx`: `<=50`-char franchise-free titles, **EXACTLY 10** IP-safe zero-brand tags, verified live MakerWorld category e.g. `Props & Cosplays > Costumes` or `Household > Decor`, AIGC vs. Exclusive Program guardrail, Documentation & BOM answers, rich-text Description synced 1:1 to real saved `.3mf` overrides and measured STL math, `Boost Me` copy, and Step 3 `.3mf` Print Profile answers)
   - `01_Cover_Web_4x3_2400x1800.jpg` & `02_Cover_App_3x4_1800x2400.jpg` — ALWAYS build via `scripts/cover_style_engine.py` using the **5-Category Accent Map** (`ornaments`=Gold `#F5CE57`, `shelf_sitters`=Warm Amber `#EB7A14`, `mini_utility`=Emerald Green `#14CA76`, `cosplay_props`=Electric Cyan `#22D3EE`, `lamps_led`=Vibrant Magenta `#F43F8E`), rotate composition via `suggest_next_layout()` (`lifestyle_context` / `macro_bleed` / `left_split` / `right_split` / `three_quarter` / `top_center` — NEVER repeat a sibling layout back-to-back!), vary hero scale (`65%`–`92%`), and verify at **120px thumbnail width** alongside category siblings! Hold open in Stage 1 if real print photos aren't shot yet. (ZERO AI faces/people; NEVER use `rembg`/`ISNet` cutout-paste stickers!)
   - `03_`–`05_RealLife_..._4x3.jpg` (3+ clean **un-composited** real camera angles including Bambu PEI build plate with **ZERO text, ZERO lines, ZERO background swaps**)
   - `06_+` (`2400×1800` `4:3` FDM-Layer-Preserving `img-to-img` Styling slides for `Model Pictures` #2/#3, plus **Exploded Engineering**, **Internal X-Ray**, **Mechanics**, **Bambu Plate Layout** & **Feature Callout** slides!)
   - `12_DOC_Build_Guide_And_BOM.pdf` (+ `13_DOC_CopyPaste_Arduino_Code.pdf` for ESP32/LED kits — prominently advertise **`PDF BUILD GUIDE • BOM • CODE INCLUDED`**!)
2. **Companion Flat `Instagram_Ready/` Folder (`1440×1920` `3:4` Native Vertical Slides — NEVER square or 4:5, Instagram grid crops titles)**:
   - `00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx` (Organic Link-in-Bio / Story Sticker / ManyChat DM keyword + Meta Ads Manager `Hobby AND 3D Printing` targeting)
   - `01_IG_Hero_3x4` (real lit/painted print — held open in Stage 1 until real photos arrive) + `02_`–`05_` native `1440×1920` `3:4` non-letterboxed slides + `@CosplayDad3D` MakerWorld CTA End-Card!
3. **Companion Flat `Facebook_And_Community_Ready/` Folder (Zero Text Overlays / Zero Bots)**:
   - Run `python c:\P\CosplayDad3D\scripts\build_facebook_community_ready.py <MODEL_FOLDER_OR_ID> [--archetype cosplay_led|holiday_gag|utility_parametric]` right after building `MakerWorld_Ready/` and `Instagram_Ready/`.
   - Packages ONLY clean, un-annotated real-life photos (`01_FB_Hero_RealPrint.jpg`, `02_FB_Bambu_PEI_BuildPlate.jpg`, `03_FB_Context_Or_WIP_Detail.jpg`) + clean text-free video (`04_FB_Clean_Video.mp4`) + `00_FACEBOOK_GROUP_BRAG_GUIDE.docx` (or Stage-1 empty media slots + shot list if physical photos haven't arrived yet).
   - After publishing on MakerWorld, stamp the live `/en/models/...` URL across FB, IG, `MakerWorld_Bio_Link_Hub_Preview.html`, `pwa_public/links.html`, and `live_makerworld_links.json` via:
     `python c:\P\CosplayDad3D\scripts\stamp_makerworld_url.py <MODEL_FOLDER_OR_ID> <LIVE_URL> [--dm-keyword KEYWORD]`
4. **MANDATORY Pre-Handoff Reality Audit Gate (`cd3d audit` — NO EXCEPTIONS)**:
   - Run `cd3d audit <MODEL_FOLDER_OR_ID>` against actual files (never preset names or drafts): verify `.3mf` XML/JSON overrides (`layer_height`, `wall_loops`, `sparse_infill_density/pattern`, `support_type/style`, `build_plate_only`, `top_z_distance`, global + per-object `brim`, `filament`, `printer`, `objects`), STL measured dimensions/tris/watertight/units & exact printer-fit arithmetic (e.g. A1 Mini `<= 180 mm`), **exactly 10 tags** (no duplicates, no brand waste, no banned IP), verified live MakerWorld category, `2400×1800` + `1800×2400` covers, rendered **120px thumbnail** visually inspected via `read_file`, >=3 real upright uncropped complete photos including >=1 off-plate real-world context shot, explicitly labeled renders/GIFs, cross-file consistency sweep, and live `@CosplayDad3D` duplicate check.
   - For Cults3D (Nora / VelvetCaliper), also verify `1600×1600` EXIF-stripped square galleries, zero em/en dashes, zero firewall strings, zeroed binary STL headers, and zip file-count/price match.
   - Deliver the mandatory Audit Table (`| Check | Copy claims | Actual file value | Pass/Fail |`) + `FAILS` / `FIXED` / `UNVERIFIED` before using the word **"ready"**. **Zero fails + zero unverified = READY; anything else = BLOCKED.** Re-audit every fixed file!
