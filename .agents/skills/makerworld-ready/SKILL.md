---
name: makerworld-ready
description: >-
  Prepares a complete, high-converting Three-Folder upload & distribution package (`MakerWorld_Ready/`, `1440x1800` 4:5 `Instagram_Ready/`, and clean un-annotated `Facebook_And_Community_Ready/`) for any 3D model, multi-part LED prop, or OpenSCAD project, plus post-publish live MakerWorld URL stamping.
  Trigger whenever the user says `makerworld_ready`, asks to polish photos/renders for MakerWorld, Instagram, or Facebook/Reddit communities, or wants MakerWorld upload answers, Build Guide/BOM PDFs, and Word docs.
---

# `makerworld-ready` Skill

Whenever triggered (`makerworld_ready`), read and execute every step in:
`c:\P\CosplayDad3D\MAKERWORLD_READY_PLAYBOOK.md`.

## Core Deliverables Checklist
1. **Single Flat Numbered `MakerWorld_Ready/` Folder** (never split `4:3` and `3:4` into subfolders; stage CAD renders & Documentation PDFs in the same numbered folder):
   - `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (generated via `python-docx`: `<=50`-char titles, 100% IP-safe tags, AIGC vs. Exclusive Program point-clawback guardrail, Documentation & BOM answers, rich-text Description, `Boost Me` copy, and Step 3 `.3mf` Print Profile answers)
   - `01_Cover_Web_4x3_2400x1800.jpg` & `02_Cover_App_3x4_1800x2400.jpg` (retouched **real studio print** covers — hold open in Stage 1 if real print photos aren't shot yet!) + optional `01b_` / `02b_` **FDM-Layer-Preserving `img-to-img`** context covers (retaining real 0.16mm FDM layer lines & paint grain with natural room lighting — NEVER use `rembg`/`ISNet` cutout-paste stickers!)
   - `03_`–`05_RealLife_..._4x3.jpg` (3+ clean **un-composited** real camera angles including Bambu PEI build plate with **ZERO text, ZERO lines, ZERO background swaps**)
   - `06_+` (`2400×1800` `4:3` FDM-Layer-Preserving `img-to-img` Styling slides for `Model Pictures` #2/#3, plus **Exploded Engineering**, **Internal X-Ray**, **Mechanics**, **Bambu Plate Layout** & **Feature Callout** slides!)
   - `12_DOC_Build_Guide_And_BOM.pdf` (+ `13_DOC_CopyPaste_Arduino_Code.pdf` for ESP32/LED kits — prominently advertise **`PDF BUILD GUIDE • BOM • CODE INCLUDED`**!)
2. **Companion Flat `Instagram_Ready/` Folder (`1440×1800` `4:5` Native Vertical Slides)**:
   - `00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx` (Organic Link-in-Bio / Story Sticker / ManyChat DM keyword + Meta Ads Manager `Hobby AND 3D Printing` targeting)
   - `01_IG_Hero_4x5` (real lit/painted print or Reel — held open in Stage 1 until real photos arrive) + `02_`–`06_` native `1440×1800` Exploded, X-Ray, 2x2 Bento, Included Guide/BOM & `@CosplayDad3D` MakerWorld CTA End-Card!
3. **Companion Flat `Facebook_And_Community_Ready/` Folder (Zero Text Overlays / Zero Bots)**:
   - Run `python c:\P\CosplayDad3D\scripts\build_facebook_community_ready.py <MODEL_FOLDER_OR_ID> [--archetype cosplay_led|holiday_gag|utility_parametric]` right after building `MakerWorld_Ready/` and `Instagram_Ready/`.
   - Packages ONLY clean, un-annotated real-life photos (`01_FB_Hero_RealPrint.jpg`, `02_FB_Bambu_PEI_BuildPlate.jpg`, `03_FB_Context_Or_WIP_Detail.jpg`) + clean text-free video (`04_FB_Clean_Video.mp4`) + `00_FACEBOOK_GROUP_BRAG_GUIDE.docx` (or Stage-1 empty media slots + shot list if physical photos haven't arrived yet).
   - After publishing on MakerWorld, stamp the live `/en/models/...` URL across FB, IG, `MakerWorld_Bio_Link_Hub_Preview.html`, `pwa_public/links.html`, and `live_makerworld_links.json` via:
     `python c:\P\CosplayDad3D\scripts\stamp_makerworld_url.py <MODEL_FOLDER_OR_ID> <LIVE_URL> [--dm-keyword KEYWORD]`
4. **Mandatory Visual QA**:
   - Inspect generated image slides and PDF renders to verify zero tone halos, zero text/line crossings, crisp framing, and zero annotated images inside `Facebook_And_Community_Ready/`.
