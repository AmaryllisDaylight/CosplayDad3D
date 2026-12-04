---
name: makerworld-ready
description: >-
  Prepares a complete, high-converting MakerWorld upload package (`MakerWorld_Ready/`) and companion `1440x1800` 4:5 `Instagram_Ready/` carousel package for any 3D model, multi-part LED prop, or OpenSCAD project.
  Trigger whenever the user says `makerworld_ready`, asks to polish photos/renders for MakerWorld or Instagram, or wants MakerWorld upload answers, Build Guide/BOM PDFs, and Word docs.
---

# `makerworld-ready` Skill

Whenever triggered (`makerworld_ready`), read and execute every step in:
`c:\P\CosplayDad3D\MAKERWORLD_READY_PLAYBOOK.md` (also mirrored at `G:\My Drive\!cosplaydad3d\00_System_Scripts_And_Repo\MAKERWORLD_READY_PLAYBOOK.md`).

## Core Deliverables Checklist
1. **Single Flat Numbered `MakerWorld_Ready/` Folder** (never split `4:3` and `3:4` into subfolders; stage CAD renders & Documentation PDFs in the same numbered folder):
   - `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (generated via `python-docx`: `<=50`-char titles, 100% IP-safe tags, Documentation & BOM answers, rich-text Description, `Boost Me` copy, and Step 3 `.3mf` Print Profile answers)
   - `01_Cover_Web_4x3_2400x1800.jpg` & `02_Cover_App_3x4_1800x2400.jpg` (retouched **real print** covers — hold open in Stage 1 if real print photos aren't shot yet!)
   - `03_`–`05_RealLife_..._4x3.jpg` (3+ clean retouched real-print angles with **ZERO text or lines** — hold open in Stage 1 if real print photos aren't shot yet!)
   - `06_+` (`2400×1800` `4:3` **Exploded Engineering**, **Internal X-Ray**, **Mechanics**, **Bambu Plate Layout** & **Feature Callout** slides!)
   - `12_DOC_Build_Guide_And_BOM.pdf` (+ `13_DOC_CopyPaste_Arduino_Code.pdf` for ESP32/LED kits — prominently advertise **`PDF BUILD GUIDE • BOM • CODE INCLUDED`**!)
2. **Companion Flat `Instagram_Ready/` Folder (`1440×1800` `4:5` Native Vertical Slides)**:
   - `00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx` (Organic Link-in-Bio / Story Sticker / ManyChat DM keyword + Meta Ads Manager `Hobby AND 3D Printing` targeting)
   - `01_IG_Hero_4x5` (real lit/painted print or Reel — held open in Stage 1 until real photos arrive) + `02_`–`06_` native `1440×1800` Exploded, X-Ray, 2x2 Bento, Included Guide/BOM & `@CosplayDad3D` MakerWorld CTA End-Card!
3. **Mandatory Visual QA**:
   - Inspect **every** generated image slide and PDF render via `read_file` to verify zero tone halos, zero text/line crossings, and crisp framing.
