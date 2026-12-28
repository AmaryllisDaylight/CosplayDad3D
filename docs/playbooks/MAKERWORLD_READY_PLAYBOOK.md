# `makerworld_ready` — Complete Antigravity Playbook for MakerWorld Listing Polish

> **Trigger Shortcut**: Whenever the user says **`makerworld_ready`** (e.g., `"makerworld_ready for <folder>"` or `"make this makerworld_ready"`), follow every rule in this playbook end-to-end without skipping any step.
>
> **Reference Implementations**:
> - Category Cover Style Engine (v2.0 — Category Accents, Layout Rotation & 120px Thumbnail Test): `c:\P\CosplayDad3D\scripts\cover_style_engine.py` & `scripts\refresh_makerworld_covers_v2.py`
> - Studio photo retouching & MakerWorld typography: `c:\P\CosplayDad3D\scripts\polish_makerworld_bases_images.py` & `scripts\build_movement_trays_makerworld_ready.py`
> - Multi-part Exploded, X-Ray & Mechanical CAD Story Slides (`4:3`): `c:\P\CosplayDad3D\scripts\render_mw60_makerworld_story_suite.py`
> - Illustrated Word + PDF Build Guides, BOMs & Pure-ASCII Code PDFs: `c:\P\CosplayDad3D\scripts\build_mw35_docs_and_zip.py`
> - Companion Native `4:5` (`1440×1800`) `Instagram_Ready/` Carousels & Ad Guides: `c:\P\CosplayDad3D\scripts\archive_jobs\build_instagram_ad_campaigns.py`
- Clean Un-Annotated `Facebook_And_Community_Ready/` Brag Kits: `c:\P\CosplayDad3D\scripts\build_facebook_community_ready.py`
- Post-Publish Live MakerWorld URL Stamper (FB + IG + Bio Hub + JSON): `c:\P\CosplayDad3D\scripts\stamp_makerworld_url.py`

---

## 1. Three-Folder Standard (`MakerWorld_Ready/` + `Instagram_Ready/` + `Facebook_And_Community_Ready/`) & Two-Stage Workflow

**NEVER split outputs into `4x3/` and `3x4/` subfolders, and NEVER make the user hunt in `../images/`, `../07_Real_Print_Photos/`, or `../08_Build_Guide/` during upload!**

Every project gets **THREE** flat, sequentially numbered sibling folders inside `<Target_Model_Folder>/`:
1. **`<Target_Model_Folder>/MakerWorld_Ready/`** — Every file needed for MakerWorld (`00_MAKERWORLD_UPLOAD_ANSWERS.docx`, `01_`–`02_` covers, `03_`–`05_` un-annotated real photos, `06_+` `2400×1800` `4:3` Exploded/X-Ray/Callout story slides, AND `DOC_*.pdf` Build Guide / BOM / Code PDFs for MakerWorld's `Documentation` upload slot!).
2. **`<Target_Model_Folder>/Instagram_Ready/`** — Native **`1440×1920` (`3:4`)** vertical Instagram carousel slides (NEVER square or `4:5` — Instagram's `3:4` profile grid crops titles on other ratios!) + `00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx`, never letterboxed `4:3` crops!
3. **`<Target_Model_Folder>/Facebook_And_Community_Ready/`** — Built automatically via `python c:\P\CosplayDad3D\scripts\build_facebook_community_ready.py <MODEL_ID> [--archetype cosplay_led|holiday_gag|utility_parametric]`. Contains **ONLY** clean, un-annotated physical print photos (`01_FB_Hero_RealPrint.jpg`, `02_FB_Bambu_PEI_BuildPlate.jpg`, `03_FB_Context_Or_WIP_Detail.jpg`), optional clean text-free video (`04_FB_Clean_Video.mp4`), and `00_FACEBOOK_GROUP_BRAG_GUIDE.docx` (smart group/subreddit routing table, anti-throttle checklist, and 3 `--- START COPY ---` / `--- END COPY ---` variants with **zero external URLs** in any main post body!).

### Two-Stage Workflow (When Real Print / Painted Photos Are Not Uploaded Yet):
- **Stage 1 (Pre-Photo Engineering, CAD Story & Docs Prep)**: If CAD/STLs are finished before physical print/paint/wiring photos arrive, **DO NOT fake `01_–05_` covers with CAD renders** (MakerWorld moderators reject CAD covers, and Facebook group mods reject commercial graphics/CAD renders!). Instead:
  - Build & stage `MakerWorld_Ready/00_MAKERWORLD_UPLOAD_ANSWERS.docx` (marked `STAGE 1: AWAITING REAL PRINT PHOTOS FOR SLOTS 01–05`), all `06_+` Exploded/X-Ray/Plate CAD Story Slides (`2400×1800`), and all `DOC_*.pdf` Build Guide / BOM / Firmware PDFs.
  - Build `Instagram_Ready/` Slides `02_–06_` (`1440×1800`) + `.docx` instructions holding Slide `01` open.
  - Run `python scripts/build_facebook_community_ready.py <MODEL_ID>` — it automatically detects zero real-print photos, generates `Facebook_And_Community_Ready/00_FACEBOOK_GROUP_BRAG_GUIDE.docx` in **`STAGE 1 — PENDING REAL PRINT PHOTOS`** status with a crisp shot list, and leaves all media slots empty (zero CAD renders or story slides copied!).
- **Stage 2 (Final Real-Photo, Paint Polish & Live URL Stamping)**:
  - As soon as physical build / painted photos land in `01_Inbox_Drop/`, retouch and populate `MakerWorld_Ready/01_–05_`, `Instagram_Ready/01_IG_Hero_4x5`, and re-run `python scripts/build_facebook_community_ready.py <MODEL_ID>` to populate `01_FB_`–`04_FB_` clean media.
  - Right after hitting **Publish** on MakerWorld, stamp the live `/en/models/...` URL across `Facebook_And_Community_Ready/`, `Instagram_Ready/`, `MakerWorld_Bio_Link_Hub_Preview.html` (+ `pwa_public/links.html`), and `live_makerworld_links.json` via:
    ```powershell
    python c:\P\CosplayDad3D\scripts\stamp_makerworld_url.py <MODEL_FOLDER_OR_ID> <LIVE_MAKERWORLD_MODEL_URL> --dm-keyword <KEYWORD>
    ```

| File Name in `MakerWorld_Ready/` | Where the User Uploads / Uses It on MakerWorld | Text Allowed? |
| :--- | :--- | :--- |
| **`00_MAKERWORLD_UPLOAD_ANSWERS.docx`** | Open side-by-side in Word — copy-paste answers for Steps 1, 2, Documentation, BOM, Boost Me & Step 3 | Rich Word Doc |
| **`01_Cover_Web_4x3_2400x1800.jpg`** | **Step 2 -> Model Covers -> `* Web/App cover 4:3`** — Real studio print cover (`2400×1800`) | **YES** (Hero Title + Pill Badge) |
| **`01b_Cover_Web_Bookshelf_4x3_2400x1800.jpg`** | **Alternate `* Web/App cover 4:3`** — **FDM-Layer-Preserving `img-to-img`** themed cover (retains real printer layer marks!) | **YES** (Hero Title + Pill Badge) |
| **`02_Cover_App_3x4_1800x2400.jpg`** | **Step 2 -> Model Covers -> `App cover 3:4`** — Real studio print vertical cover (`1800×2400`) | **YES** (Hero Title + Pill Badge) |
| **`02b_Cover_App_Bookshelf_3x4_1800x2400.jpg`** | **Alternate `App cover 3:4`** — **FDM-Layer-Preserving `img-to-img`** vertical cover (`1800×2400`) | **YES** (Hero Title + Pill Badge) |
| **`03_RealLife_1_HeroAngle_...jpg`** | **Step 2 -> `* Real life photos` (Slot #1)** — Un-composited real camera Angle 1 | **NO TEXT / NO LINES / NO BG SWAP** |
| **`04_RealLife_2_SecondAngle_...jpg`** | **Step 2 -> `* Real life photos` (Slot #2)** — Un-composited real camera Angle 2 (MUST be a genuinely different orientation/pose from Slot #1!) | **NO TEXT / NO LINES / NO BG SWAP** |
| **`05_RealLife_3_BuildPlate_...jpg`** | **Step 2 -> `* Real life photos` (Slot #3)** **AND** **Step 3 -> Print Profile Cover** (Bambu PEI plate — auto-counts as distinct pose!) | **NO TEXT / NO LINES / NO BG SWAP** |
| **`05b_RealLife_4_...jpg`** *(+ optional `05c_RealLife_5_`)* | **Step 2 -> `* Real life photos` (Slots #4–#5)** — 4th/5th distinct real shot (raw un-posed/candid/held/home-context shot — auto-counts as distinct pose!) | **NO TEXT / NO LINES / NO BG SWAP** |
| **`06_Gallery_1_Lifestyle_Context_4x3.jpg`** (+ `06b_`) | **Step 2 -> `Model Pictures` (#2/#3 swipe slide!)** — FDM-Layer-Preserving `img-to-img` lifestyle scene (badged `06_` + clean `06b_`) | **YES** (`06_`) / **Clean** (`06b_`) |
| **`07_Gallery_2_Exploded_Or_Callouts_4x3.jpg`** | **Step 2 -> `Model Pictures`** — Exploded multi-part engineering OR radial non-crossing callout diagram (`2400×1800`) | **YES** (Callout Diagram) |
| **`08_Gallery_3_..._4x3.jpg` (+ `09_`–`11_`)** | **Step 2 -> `Model Pictures`** — Raw-to-Painted showcase, X-Ray/mechanics, CAD 4-view, & 360° camera spin GIF (`2400×1800`) | **YES** (Story Infographics) |
| **`12_DOC_Build_Guide_And_BOM.pdf`** *(Multi-part/LED)* | **Step 2 -> `Documentation` (`Assembly Guide`)** — Illustrated step-by-step PDF manual w/ BOM & wiring | Illustrated PDF |
| **`13_DOC_CopyPaste_Arduino_Code.pdf`** *(ESP32/LED)* | **Step 2 -> `Documentation`** — Pure-ASCII Courier code PDF (zero page numbers so `Ctrl+A -> Ctrl+C` compiles!) | Pure-ASCII Code PDF |

> **Why `03_`–`05c_` MUST have 4–5 photos, >= 3 distinct angles, and ZERO text/lines**: MakerWorld publishes **BOTH** `* Real life photos` (tagged with a verified **"Photo"** badge) and `Model Pictures` publicly in the listing carousel, and rejects/flags uploads when real photos look too repetitive or overly composited. Always ship **4–5 pure, un-annotated real-life photos** spanning **at least 3 genuinely distinct camera angles/orientations** (NEVER two shots in the same orientation!). **Build-plate photos** and **raw un-posed / candid / in-context photos** (e.g., workbench, handheld, pet/home) automatically count as distinct poses (as long as they aren't duplicates). Because EmberStage often shoots limited angles, **accept a slightly lower-quality photo if it provides a genuinely different angle** rather than repeating an orientation — and if the available shots still cannot supply **4–5 real photos with >= 3 distinct angles**, **STOP and explicitly prompt the user to take more angles** before declaring the package ready! Put `03_`–`05c_` ONLY in `* Real life photos` and put all annotated callout diagrams (`06_`), banners (`07_`), bottom-pill showcases (`08_`), and CAD renders (`09_+`) in **`Model Pictures`** — do NOT duplicate the exact same file in both rows or it will appear twice in the public gallery.

---

## 2. Step-by-Step Image Inspection & Studio Retouching Rules ("Make Them Not Suck!")

### Step 2.1 — Audit Every Raw Photo Before Picking Winners
1. Convert any `.HEIC` / `.JFIF` photos to high-quality `.jpg` (`ImageOps.exif_transpose`, `quality=95`) and delete `.HEIC` originals if in an inbox/working drop.
2. **Run a Laplacian Sharpness Scan** across all candidate real-print photos (`98th-percentile |Laplacian|` in the central subject region) AND visually inspect candidates with `read_file`.
   - **Discard blurry/out-of-focus shots immediately** — never put soft phone photos on a MakerWorld cover!
   - Verify what each photo actually shows with `read_file` (never trust folder names blindly).
   - Pick **4–5 real-life photos** covering **at least 3 genuinely distinct camera angles/orientations** (never two near-identical orientations!). Build-plate photos and raw un-posed/candid/real-world shots automatically count as distinct poses (assuming non-duplicates). Prefer a slightly lower-quality real photo that adds a new angle over a sharper duplicate angle — and if `< 4` real photos or `< 3` distinct angles exist (common with EmberStage shoots), **STOP and prompt the user for additional angle photos**!

### Step 2.2 — Authentic Non-Destructive Studio Retouching (Allowed by MakerWorld Guidelines)
MakerWorld **bans** pure CAD renders as the primary cover and **bans** altering the 3D-printed geometry itself, **but encourages** clean studio lighting, contrast, and background cleanup on real prints:
1. **Lint, Cat-Hair & Dust Inpainting on Dark Cloth**:
   - Build a morphological protective mask (`prot_lint`) around the 3D-printed parts so **0 pixels of the physical print are altered by inpainting**.
   - On dark cloth outside `prot_lint`, detect bright dust/hair spikes (`pixel - median_7x7 > 9.5`) and blend them out seamlessly with the local median.
2. **CRITICAL — Zero-Halo Subpixel Tone & Color Grading**:
   - **NEVER** darken the cloth using a spatially dilated mask (`MaxFilter(11)`) — that leaves a visible `20 px` lighter moat/halo ring around every part!
   - Instead, drive cloth darkening (`lum < 86`) and filament white-balance neutralization (`lum > 88`) using **continuous per-pixel luminance/chroma curves** (`np.clip((86 - lum) / 30, 0, 1)`).
   - Isolate warm metallic/accent objects (like copper coins, brass inserts, LEDs, or multi-color AMS accents) by **both** hue AND luminance (e.g., `r - b > 34` AND `lum < 165` for copper) so bright specular highlights on white/grey PLA (`lum > 180`) NEVER get misclassified and tinted yellow!
   - Apply gentle highlight roll-off (`4–8%` pull above `lum = 175`) + subtle `UnsharpMask(radius=1.3, percent=42, threshold=3)` so Textured PEI grain and layer bevels look razor-sharp.
3. **Seamless Upper Studio Horizon (For Text Covers)**:
   - Smoothly fade distracting upper background clutter (wrinkled backdrop curtains, table corners, bench mess) above the print horizon into a rich dark charcoal-slate studio backdrop (`#101318` -> `#181E26`) so top header text has 100% contrast.
   - On **`02_Cover_App_3x4_1800x2400.jpg`**, frame so the entire physical print fits comfortably inside the vertical mobile frame with clean dark studio margins (never clip outer edges horizontally, and leave zero giant empty gap!).
4. **MANDATORY — MakerWorld Cover Background Replacement via FDM-Layer-Preserving `img-to-img` (NEVER Naive Cutout-Paste!)**:
   - **BANNED**: NEVER use `rembg`/`ISNet`/chroma cutout-and-paste to slap a studio print onto a separate background! Cutout matting eats dark bronze/shadow crevices, strips dark book covers, and creates terrible floating "MS Paint sticker" lighting/perspective mismatches.
   - **Rule A — Main Covers (`01_`/`02_` Dark Studio & `01b_`/`02b_` FDM-Layer-Preserving `img-to-img` Context Cover)**:
     - Always provide `01_Cover_Web_4x3` / `02_Cover_App_3x4` (retouched genuine studio camera photo, cleaning stray lint specks, bookmark tabs, or foreground cradle wedges outside the print).
     - For themed/lifestyle covers & #2/#3 gallery slides (`01b_`/`02b_`, `06_`/`06b_`, and `Instagram_Ready/` `01b_`/`02_`), use **strict FDM-Layer-Preserving `img-to-img`** anchored directly on the real hero print photo: explicitly prompt the image generator to **retain 100% of visible 0.16 mm FDM horizontal layer ridges, concentric top-dome stair-stepping rings, and real spray-paint/filament grain without smoothing or altering the sculpt**, replacing only the studio turntable/backdrop with a naturally lit, perspective-matched scene (e.g., level walnut bookshelf).
   - **Rule B — Direct Main-Agent `read_file` Visual QA (NEVER Blindly Trust a `flash` Subagent on Final Covers!)**:
     - The main agent **MUST personally call `read_file`** on every final generated cover (`01_`, `01b_`, `02_`, `02b_`) and callout diagram (`07_`) before delivering to the user! Never delegate final cover sign-off solely to a `flash` subagent (`evaluate-shoot` zero-bloat subagent grading is strictly for raw `01_Inbox_Drop` multi-shoot camera bursts, NOT for skipping direct visual inspection of finished `MakerWorld_Ready` deliverables!).
   - **Rule C — `* Real life photos` (`03_`–`05_`) & Step 3 `.3mf` Print Profile Cover (`05_`)**:
     - Must ALWAYS be **100% un-composited, un-annotated genuine camera photographs** (including `05_` showing the physical print on the Bambu Textured PEI build plate / with supports attached). Never put background-swapped or `img-to-img` files in `03_`–`05_` or `Facebook_And_Community_Ready/`.
   - **Rule D — Mandatory 360° Video & GIF Timeline Audit (Zero Flat Backs, Zero Riser Blocks, Zero Stalls)**:
     - **NEVER blindly cut `-ss 0.5 -t 9.0` from a turntable `.mp4`!** Always extract a `0.5s` timestamped contact sheet of the `.mp4` first and audit every frame:
       1. Confirm the clip shows the **final painted/finished print** (never an older raw-PLA prototype on a cardboard box, and never a stalled platter).
       2. For front-oriented sculpts (book nooks, reliefs, book holders with a rear prop-up riser block or commercial book spine), isolate ONLY the clean front show-face `[t_start, t_end]` arc and build an optical-flow (`minterpolate=fps=60`) **sinusoidal ease-in/ease-out pendulum cycle** opening on Frame 1 (`t=0.0s`) dead-center on the Hero view (`1` seamless ~6.4–7.2s cycle for MakerWorld `.gif` `< 14 MB`, `2` cycles = ~13–14s `30 fps` H.264 `.mp4` for MakerWorld / IG / FB).
       3. If a shelf-overhanging print stalled the turntable, build a subpixel FFT-registered **multi-light directional studio relighting + breathing macro zoom sweep** across the `0deg` multi-light captures so every frame is razor-sharp!

---

## 3. High-Converting MakerWorld Cover System (v2.0 — Category Accents, Layout Rotation & 120px Test)

> **MANDATORY FOR ALL NEW UPLOADS**: Never ship another identical "dark vignette + centered lower-two-thirds hero + emerald pill + gold sub + cyan rim" clone! Always render covers via **`c:\P\CosplayDad3D\scripts\cover_style_engine.py`** and check **`08_Instagram_Advertising_And_MakerWorld_Funnel/cover_style_registry.json`** (`suggest_next_layout()`) so sibling models never blur together at thumbnail size.

Use Windows **`C:\Windows\Fonts\bahnschrift.ttf`** (`DIN 1451` variable font: `font.set_variation_by_axes([700, 84])` = **Bold Condensed**):

### A. Core Brand DNA + 5-Category Accent Color Map
Keep the unmistakable `@CosplayDad3D` identity (**rich dark studio/atmospheric background + giant pure-white `#FAFCFF` condensed all-caps title + colored subtitle & top pill badge**), and apply the model's **Category Accent Color** consistently across the **top pill badge, subtitle text, bottom-pill borders, and directional rim light**:

| Category | `cover_style_engine` Key | Accent Color | Top Pill Fill (`Hex` / Text) | Subtitle (`Hex`) | Rim Light (`Hex`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Ornaments / Baubles** | `ornaments` | **Heirloom Gold** | `#F5CE57` / `#181004` | `#F9DC7E` | `#F8CA4E` *(or bespoke per-bauble tint/direction)* |
| **Shelf / Book Sitters** | `shelf_sitters` | **Warm Amber** | `#EB7A14` / `#160902` | `#FFAE52` | `#F58622` |
| **Miniature Utility / Parametric** | `mini_utility` | **Emerald Green** | `#14CA76` / `#07180F` | `#48EC9E` | `#1CDE84` |
| **Cosplay Armor / Props** | `cosplay_props` | **Electric Cyan** | `#22D3EE` / `#051820` | `#67E8F9` | `#26D8F8` |
| **Lamps / LED** | `lamps_led` | **Vibrant Magenta** | `#F43F8E` / `#FFFCFE` | `#FF85BC` | `#F8489E` |

*(Real-photo no-text standout covers — such as tactile full-frame prints like Chainmail Sheet, glowing hand-held LED props, or hero in-hand painted weapons — remain valid brand accents when the photo alone tells the full story with zero ambiguity!)*

### B. Composition Rotation & Mandatory 75–85% Hero Framing Rule (Zero Zoomed-Out Thumbnails!)
1. **MANDATORY HERO SCALE RULE (ALL FUTURE COVERS — WEB 4:3 & APP 3:4)**:
   - **Hero product MUST fill 75–85% of frame height** (`cover_style_engine.CoverSpec(..., auto_fit_hero_height=True, target_hero_height_frac=0.80)`).
   - Keep the **full product inside the frame with a small clean margin — ZERO clipping**.
   - On split layouts (`left_split` / `right_split`), **NEVER leave half the frame empty dark void**: enlarge the hero to 75–85% height and balance it boldly against the editorial title block.
   - Always source covers from the **highest-resolution real print photo available** (EmberStage master hero shots — NEVER upscale an already-rendered cover).
   - **Verify at 120px thumbnail width before packaging**: silhouette and main sculpt/crest detail must be immediately readable without squinting, and include `_audit_120px_thumbs.png` in the package.
2. **Rotate Layouts Within Every Category**: Call `suggest_next_layout(registry_path, category)` and alternate between:
   - `lifestyle_context` — Real in-context scene (hanging on tree, perched on walnut bookshelf, mounted on door, styled on cosplay vanity; hero fills 75–85% height)
   - `macro_bleed` — Tight detail crop filling **80–85% of frame height** unclipped (minimal compact top header, no bottom pills)
   - `left_split` — Hero pushed off-center **right** (`78–85%` frame height) balanced tightly against **left-aligned** stacked header + vertical category accent bar
   - `right_split` — Hero pushed off-center **left** (`78–85%` frame height) balanced tightly against **right-aligned** stacked header + vertical category accent bar
   - `three_quarter` — Dynamic angled 3/4 perspective shot (`75–85%` frame height) with directional rim light
   - `top_center` — Classic centered studio hero (`75–83%` frame height) with compact top header — use sparingly, never twice in a row within the same category!
3. **Sibling Differentiation Rules**:
   - **Spherical Ornaments / Baubles**: Differentiate each sibling by background tint + lighting direction (e.g., Cyan/Gold, Forest Green/Gold, Royal Purple/Gold) AND vary crop scale/layout across siblings.
   - **Miniature Bases / Tabletop Utilities**: Never publish back-to-back top-down grey disc scatters — alternate top-down assortment scatters with low 3/4 stacked/angled scale shots (including a miniature figure on a base for scale), diagonal macro socket crops, and off-center vertical hero splits.
4. **Safe Margins & Honesty Guardrails**:
   - Keep all text and optional bottom dark-glass pills at least **`5.2%`** inside all edges so MakerWorld's UI badges (Exclusive icon, Print Profile badge, download count) never cover your text.
   - Keep titles 100% accurate to what's in the download, keep the real printed object as the hero (**ZERO AI faces/people**), and preserve all required AIGC / Exclusive Program disclosures as-is.
5. **Wearables Cover Standard — Two-Layer Layout (Headsets, Hair Clips, Masks, Crowns, Ears, Armor — Standing Rule)**:
   - **BACKGROUND Layer (Context — "What is it and where does it go"):** A darkened, faded neutral-grey silhouette of the wearing context (e.g., head with twin-tails/wig, slender neck & shoulders — **`15–25%` opacity**, **zero face detail**, subtle 2D silhouette, never reading as a render or AI image). Render the wearable piece(s) **ON the silhouette in their signature color at true scale and true placement** (e.g., red clips tucked snugly at the top sides of the head like canonical reference, points back, slightly brighter so they pop against the grey). Neither text nor foreground product may cover the silhouette's rendered pieces.
   - **FOREGROUND Layer (Product Hero — "What do I get and is the print real"):** The actual real printed photo, **big and sharp**, filling **`75–85%` of frame height** (unclipped), staged at a dynamic **three-quarter angle** (for pairs, one slightly overlapping the other with signature markings/chevrons clearly visible on both) and **offset to one side** so the background silhouette's placed pieces remain clearly visible behind. **NEVER** stage mirrored pairs upright, parallel, and symmetrical at large scale (avoids NSFW / anatomy misread).
   - **Mandatory NSFW / Misread Eyeball Check (Full Size + `120px`):** Before delivering ANY wearable cover, inspect BOTH full resolution AND native `120px` thumbnail and ask: *"Could this be mistaken for anatomy, underwear, or anything adult at a glance? Does it instantly read as wearable cosplay pieces on a head/body with the real print clearly the hero?"* If there is any doubt, adjust and recheck before handoff.

### C. Feature Anatomy Callout Slide (`06_Gallery_1_Feature_Callouts_4x3.jpg`)
- Render all dogleg leader lines + target bullseye dots on `line_layer` **FIRST**, and render all rounded dark-glass callout pills (`#0D1117` fill, `3 px` Category Accent / Gold border) on `pill_layer` **SECOND**.
- Route every callout **radially outward** to its nearest clear margin so **ZERO leader lines ever cross over text, another pill, or another line**, and **ZERO printed parts get cropped off the frame**!

### D. Mandatory 120px Thumbnail Test & Direct Visual QA (`read_file`)
- **Mandatory 120px Thumbnail Test**: Downsample every new cover to **`120 px` wide** alongside its category siblings (`cover_style_engine.build_catalog_grid_120px()`). Confirm the model is **immediately identifiable and visually distinct from every sibling in its category WITHOUT reading the title**!
- **ALWAYS** inspect every generated cover (`01_`, `02_`) and gallery slide (`06_`–`09_`) directly with `read_file` before finishing! Check for:
  - Zero subject clipping on split/macro edges (every piece advertised in the title is clearly visible)
  - Zero tone halos around parts & zero blown/yellow specular highlights
  - Zero text overlapping the hero focal point & crisp framing in BOTH `4:3` Web and `3:4` App.
- Re-run immediately if even one minor visual flaw appears.

---

## 4. Mandatory Word Document (`00_MAKERWORLD_UPLOAD_ANSWERS.docx`)

Generate **`00_MAKERWORLD_UPLOAD_ANSWERS.docx`** inside `MakerWorld_Ready/` using `python-docx` (`pip install python-docx` if missing). It **MUST** answer every question on MakerWorld's 3-step upload form in exact top-to-bottom screen order:

### Section 1 — Top Upload & Raw File Settings
- **Model Type Radio**: `Original` (or `Remix` if applicable).
- **Raw Model File(s)**: Exact `.scad`, `.stl`, or `.step` file(s) to drag in + exact 1-line `note` text for each file.
- **`Open Source` Checkbox Guidance (for `.scad` / CAD files)**:
  - Remind the user: **Unchecking `Open Source`** STILL enables MakerWorld's green **"Customize"** button for all users (earning downloads/points) while blocking scrapers from downloading raw `.scad`/`.step` source code!
- **`* Does this model include a Laser & Cut model?`**: `No` (unless laser project).

### Section 2 — Exact File-by-File Upload Map (`MakerWorld_Ready/`)
- Explicitly list which numbered file goes where:
  - `* Web/App cover 4:3` -> `01_Cover_Web_4x3_2400x1800.jpg`
  - `App cover 3:4` -> `02_Cover_App_3x4_1800x2400.jpg`
  - `* Real life photos (4–5/16)` -> `03_RealLife_1_...jpg`, `04_RealLife_2_...jpg`, `05_RealLife_3_...jpg`, `05b_RealLife_4_...jpg` *(+ optional `05c_RealLife_5_...jpg`)* — **4–5 clean un-annotated real photos spanning >= 3 distinct angles/orientations ONLY!**
  - `Model Pictures (1/16)` -> `06_Gallery_1_...jpg` through `09_Gallery_4_...jpg` (do NOT duplicate `03_`–`05c_` here since both rows show publicly!)

### Section 3 — Model Information, IP-Safe Tags & License
1. **`* Model Name` (`0/50` — STRICT 50-CHARACTER HARD LIMIT!)**:
   - Provide **3 strong SEO title options**, and assert in Python `assert len(title) <= 50` (printing exact `[XX/50 chars]` next to each)!
2. **`* Category` (VERIFIED LIVE MAKERWORLD TAXONOMY ONLY — NO GUESSES)**:
   - Verified live paths on `https://makerworld.com/en/3d-models`: **`Props & Cosplays > Costumes`** (`Masks & Helmets`, `Cosplay Weapons`, `Other Props & Cosplays`), **`Household > Decor`** (`Festivities`, `Garden`, `Office`, `Pets`, `Other House Models`), **`Art > Sculptures`** (`2D Art`, `Coin & Badges`, `Signs & Logos`), **`Fashion > ...`**. Never invent categories like `"Costumes & Accessories > Cosplay Props"`; verify any other path live or flag `UNVERIFIED`.
3. **`Tags` (EXACTLY 10 TAGS — STRICT MAKERWORLD CAP & ZERO BRAND WASTE)**:
   - MakerWorld hard cap is **10 tags** (comma-separated, zero duplicates, zero brand tags like `cosplaydad3d`/`bambulab` unless requested).
   - **NEVER include Games Workshop / Citadel, Wizards of the Coast, Catalyst, Disney, or aggressive IP-enforcer trademarks in Tags, Title, or Description** unless explicitly requested!
   - **BANNED TAGS FOR TABLETOP/WARGAMING**: `warhammer`, `warhammer 40k`, `40k`, `age of sigmar`, `aos`, `citadel`, `space marine`, `kill team`, `the old world`, `necromunda`, `horus heresy`, `dnd`, `dungeons and dragons`, `battletech`.
   - **USE HIGH-TRAFFIC IP-SAFE TAGS INSTEAD**: `wargaming`, `wargame`, `tabletop`, `tabletop gaming`, `miniatures`, `miniature base`, `skirmish`, `grimdark`, `fantasy wargame`, `scifi wargame`, `ttrpg`, `rpg`, `28mm`, `32mm`, `cavalry base`, `rank and flank`, `hex base`, `mecha`, `slotta base`, `magnet base`, `parametric`, `customizable`, `openscad`, `no supports`, etc.
4. **`* License` (All 4 Radio Questions -> `Standard Digital File License`)**:
   - *Allow adaptations of your work to be shared?* -> **`No`**
   - *Allow commercial uses of your work?* -> **`No`**
   - *Allow sharing or redistributing of your work or its derivatives?* -> **`No`**
   - *Is this model supported only for printing through Bambu Handy?* -> **`No`** *(CRITICAL: must be `No` so PC Bambu Studio & Web Customizer users can slice/print!)*
5. **`* Visibility`**: **`Public`**
6. **CRITICAL — Exclusive Model Program vs. AIGC (Tripo / AI-Assisted Mesh) Point-Clawback Guardrail**:
   - **Hand-Coded Parametric / Native CAD Models (`*.scad`, `build123d`, from-scratch Blender CAD — NO `03_Tripo_Raw_90MB/` mesh)**: Eligible for **Join the Exclusive Model Program -> `ON`** (+10%–25% bonus points & cash rewards when published exclusively on MakerWorld with `Standard Digital File License` and `Open Source` unchecked).
   - **Tripo / Meshy / AI-Assisted 3D Sculpts (`03_Tripo_Raw_90MB/` present, even after heavy Blender engineering & physical test printing)**: MakerWorld's Exclusive Program Agreement explicitly excludes any mesh *"generated in whole or in part using artificial intelligence"* and claws back points if enrolled. In `00_MAKERWORLD_UPLOAD_ANSWERS.docx`, **ALWAYS instruct the user to leave `Join Exclusive Model Program` -> `OFF` / Unchecked, and check `AI-Generated (AIGC)` -> `Yes` if prompted**—standard Public uploads with real print photos + `.3mf` profiles are 100% welcomed and earn full normal download & Boost points safely with zero clawback risk!

### Section 3B — Mandatory Bill of Materials (BOM) Table (BOTH `MODEL_LISTING.md` AND Upload `.docx`!)
- **NO EXCEPTIONS (Even Zero-Hardware Prints!):** Every MakerWorld package MUST include a structured **BOM table** in **BOTH** `MODEL_LISTING.md` and `00_MAKERWORLD_UPLOAD_ANSWERS.docx` so the MakerWorld **BOM toggle** is turned **ON**.
- Include **one row per material**: exact MakerWorld filament/material name, color, and quantity in grams (or count for hardware/electronics/paint).
- If a model requires zero screws, magnets, or purchased hardware, state **`Hardware: NONE`** explicitly and **still list every filament** with its color and gram estimate!

### Section 4 — Paste-Surviving Rich-Text Copy-Paste `* Description` + `Boost Me` Popup Copy
- **MUST SURVIVE WORD -> MAKERWORLD PASTE WITH ZERO MANUAL CLEANUP:** Inside `--- START COPY ---` and `--- END COPY ---` in `00_MAKERWORLD_UPLOAD_ANSWERS.docx`, NEVER write flat plain paragraphs or 1-cell shaded callout tables (which collapse when pasted!). Always use **REAL Word rich-text formatting**:
  - **Real bold Word headings** (`Heading 2` with explicit `run.bold = True`)
  - **An explicit blank paragraph (`doc.add_paragraph("")`) between every paragraph, list, heading, and table** so vertical spacing survives paste
  - **Real Word numbered lists (`style="List Number"`)** for assembly steps (never manual `"1. "` prefixes in plain paragraphs)
  - **Real Word bullet lists (`style="List Bullet"`)** for feature highlights and safety warnings (never manual `"• "` inside callout boxes!)
  - **Real Word structured tables** (`Table Grid` with bold headers) for BOTH the **BOM** and **per-plate `.3mf` print settings** (matching real saved `.3mf` overrides: layer height, walls, infill, supports, brim).
- Include ready-to-paste copy for the purple **`Boost Me`** toolbar popup:
  - **Boost Title Box**: Punchy 1-line hook (`<= 60` chars, e.g., `Saved You a Trip to the Game Store? Toss a Boost! 🚀`)
  - **Boost Message Box (`<= 500` chars)**: Friendly dad/maker CTA inviting Makes & comments.

### Standing Package Checklist (Every Model — Missing Item = NOT Ready!)
Before marking ANY package MakerWorld-Ready, verify every item is present and matches actual files on disk (if any item is missing, state what is missing instead of labeling it ready):
1. Title `<= 50` chars, verified live Category, **exact 10 tags**, License, AIGC answer, Exclusive answer
2. **BOM table** in BOTH `MODEL_LISTING.md` & `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (every filament w/ exact name, color, grams + explicit `Hardware: NONE` or hardware counts)
3. **Paste-surviving formatted Word Description** (bold headings, blank lines between paragraphs, real numbered & bullet lists, real tables, per-plate `.3mf` settings matching saved `.3mf` overrides)
4. `Boost Me` message + Step 3 Print Profile name & description
5. Web cover `2400×1800`, App cover `1800×2400` (**hero product fills 75–85% of frame height**, full product unclipped with small margin + 120px thumbnail visual check saved in package)
6. **4–5 real upright uncropped complete photos** proving the finished set (`>= 3` distinct angles/orientations; build-plate & raw un-posed auto-count; prompt user if short)
7. Clearly badged `3D CAD PREVIEW` slides, cross-file consistency, and live `@CosplayDad3D` duplicate check.

### Section 5 — Step 3 (`Add Print Profile ->`) Answers
- Exact `.3mf` file path(s) to upload
- **Print Profile Name** (`<= 50` chars, e.g., `Starter Sampler - Zero Supports (Textured PEI)`)
- **Print Profile Cover Photo** -> `05_RealLife_3_BuildPlate_4x3.jpg`
- **Print Profile Description** (layer height, walls, infill, support settings, and Customizer reminder).

---

## 5. Multi-Part, Articulated & LED Prop Extensions (Exploded Views, Build Guide PDF & BOM!)

Whenever preparing a multi-part assembly, articulated prop, magnet-locked kit, or EmberCore LED build:
1. **Always Render High-Impact CAD Story Slides (`2400×1800` `4:3` for MakerWorld + `1440×1800` `4:5` for `Instagram_Ready/`)**:
   - **Exploded Multi-Part Engineering Slide**: Left-to-right (for `4:3`) and top-to-bottom/split (for `4:5`) exploded view showing how opaque painted armor/cage parts separate cleanly from translucent `1.64 mm` optical diffusers, internal LED cores, magnets, and pins (`zero masking tape, zero visible screws`).
   - **Internal X-Ray / Cutaway Slide**: Semi-transparent cutaway showing internal diffusion air gap, microcontroller/battery bays, USB-C routing, or concealed wall-cleat locks.
   - **Bambu `256×256 mm` Multi-Plate Layout Slide**: Shows makers at a glance that even `19"` XL props fit standard Bambu printers with zero AMS required.
2. **Always Generate & Advertise the Beginner-Friendly Illustrated Build Guide + BOM + Firmware PDFs**:
   - **MANDATORY READING**: Follow **`c:\P\CosplayDad3D\BUILD_GUIDE_WRITING_PLAYBOOK.md`** strictly! Write every customer-facing Build Guide (`.docx` / `.pdf`) and MakerWorld Description in warm, plain-English LEGO-style instructions for a **teenager or first-time maker** — **ZERO CAD/engineering jargon** (`0.0000 mm³`, `interference verified`, `outer/inner race`, `thrust shoulder`, `radial clearance`, `equatorial girdle`, `mortise/tenon`, `asymmetric`, `monolithic`, `self-supporting`, `Z-seam`, `-Y to +Y`, `Engineering Manual`).
   - Build an editable Word `.docx` + exported `.pdf` (`via Word COM`) in `08_Build_Guide/` AND copy the `.pdf`(s) directly into `MakerWorld_Ready/` (`12_DOC_...pdf`, `13_DOC_...pdf`).
   - Include a **100% Non-Affiliate BOM Table** (exact DigiKey / Amazon search strings, magnet sizes & counts, LED strip voltage & cut length, and red `DC 5V ONLY / NEVER CONNECT LIPO + USB-C TOGETHER` safety callouts).
   - Because MakerWorld blocks `.ino` uploads, export ESP32 sketches as a **pure 7-bit ASCII `Courier` PDF with zero headers, footers, or page numbers** so makers can `Ctrl+A -> Ctrl+C` straight into Arduino IDE!
   - **Sell the Convenience Everywhere**: Put **`PDF BUILD GUIDE • FULL BOM • ESP32 CODE INCLUDED`** in cover pill badges, gallery callouts, Instagram carousel slides, and the very first paragraph of the MakerWorld Description!

---

## 6. `Facebook_And_Community_Ready/` Brag Kit & Post-Publish URL Stamper

Every `makerworld_ready` execution **MUST** also run `scripts/build_facebook_community_ready.py` to generate `<Target_Model_Folder>/Facebook_And_Community_Ready/`:

```powershell
python c:\P\CosplayDad3D\scripts\build_facebook_community_ready.py <MODEL_FOLDER_OR_ID> [--archetype cosplay_led|holiday_gag|utility_parametric]
```

### A. Strict Guardrails for Facebook Groups & Reddit Communities
1. **ZERO Automated Posting / ZERO Bots**: Never use browser automation, scrapers, or API auto-posters. Always package a manual 1-folder copy-paste kit (`00_FACEBOOK_GROUP_BRAG_GUIDE.docx` + pre-numbered clean media).
2. **Clean Un-Annotated Real-Print Media ONLY**:
   - Copy **ONLY** clean physical print photos (`01_FB_Hero_RealPrint.jpg`, `02_FB_Bambu_PEI_BuildPlate.jpg`, `03_FB_Context_Or_WIP_Detail.jpg`) and clean text-free video (`04_FB_Clean_Video.mp4`).
   - **NEVER** copy `01_Cover_Web`, `02_Cover_App`, `06_+` annotated Gallery/Story slides, `01_IG_Hero_Cover`, `06_IG_MakerWorld_Download_CTA`, or CAD/MatCap/Verify renders—group moderators reject commercial graphics.
   - If real physical print photos have not landed yet (Stage 1, e.g. `MW_60`), `build_facebook_community_ready.py` leaves the media slots empty and marks `00_FACEBOOK_GROUP_BRAG_GUIDE.docx` **`STAGE 1 — PENDING REAL PRINT PHOTOS`**.
3. **ZERO External URLs in Main Post Bodies (Anti-Throttle Rule)**:
   - Never place `http://`, `https://`, `makerworld.com`, or `instagram.com` inside Variant A, B, or C main post bodies.
   - Variant A & B pair a URL-free main post body with an immediate **`1ST COMMENT BLOCK`** (including the mobile *"Tap Collect / Save on MakerWorld so it's waiting in Bambu Studio on your PC"* reminder).
   - Variant C is 100% link-free anywhere (post + comments) for strict no-link groups and Reddit, pointing makers to `@CosplayDad3D` and the exact `<= 50`-char MakerWorld model title.

### B. Post-Publish Live MakerWorld URL Stamping (`stamp_makerworld_url.py`)
Right after hitting **Publish** on MakerWorld, run:

```powershell
python c:\P\CosplayDad3D\scripts\stamp_makerworld_url.py <MODEL_FOLDER_OR_ID> https://makerworld.com/en/models/<ID>-<slug> [--dm-keyword KEYWORD]
```

This idempotently:
1. Validates the URL is a MakerWorld model page (`/models/...`, never a raw `.scad`/`.stl` download).
2. Updates `Facebook_And_Community_Ready/00_FACEBOOK_GROUP_BRAG_GUIDE.docx` (Variant A & B 1st-comment blocks).
3. Adds/updates the **`"$5/Day Desktop Meta Ads Manager & Story Checklist"`** table inside `Instagram_Ready/00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx` (PC Meta Ads Manager `Learn More` destination URL avoiding the 30% iOS Boost fee, Story Link Sticker URL + label, and Comment-to-DM keyword + mobile `Collect / Save` reply).
4. Prepends/updates the model card at the top of `08_Instagram_Advertising_And_MakerWorld_Funnel/MakerWorld_Bio_Link_Hub_Preview.html` (and mirrors to `c:\P\CosplayDad3D\pwa_public\links.html`) and records the URL in `08_Instagram_Advertising_And_MakerWorld_Funnel/live_makerworld_links.json`.

---

## 7. Mandatory Pre-Handoff Reality Audit Gate (`cd3d audit` — NO EXCEPTIONS)

Before telling the user or Muse ANY MakerWorld, Cults3D, or Instagram package is `"ready"`, run `cd3d audit <MODEL_FOLDER_OR_ID>` and visually inspect the rendered 120px thumbnails + real photos + gallery slides:
1. **3MF is Truth:** Read actual saved XML/JSON values (overridden `layer_height`, `wall_loops`, `sparse_infill_density/pattern`, `support_type/style`, `support_on_build_plate_only`, `support_top_z_distance`, global + per-object `brim`, `filament`, `printer`, `plates`, `objects`). Never quote preset names when overridden.
2. **STL Geometry & Fit Arithmetic:** Measure bbox `X/Y/Z mm`, triangle count, watertightness, units, 3MF object face-count match, and verify all scale claims with explicit math (e.g., `height × scale% <= 180 mm` for A1 Mini).
3. **Exact 10 Tags & Verified Live Category:** Exactly 10 comma-separated unique IP-safe tags; verified live MakerWorld category only.
4. **Real, Complete, Upright Photos & 120px Thumbnail Check:** >=3 distinct upright uncropped angles of the complete real print (with straps/hardware attached), >=1 off-plate real-world context photo, renders/GIFs explicitly labeled, covers exact `2400×1800` & `1800×2400` with **hero product filling 75–85% of frame height** (unclipped, balanced against title block) visually verified at 120px before packaging.
5. **Cross-File Consistency & Live Duplicate Check:** Sweep `MODEL_LISTING.md`, all `.docx`/`.pdf` files, covers, and filenames for contradictions; check live `https://makerworld.com/en/@CosplayDad3D` and trackers so duplicates are never queued.
6. **Instagram & Cults3D (Nora) Extensions:** `3:4` Instagram carousels (`1440×1920`, never square or `4:5`); `1600×1600` EXIF-stripped square Cults3D galleries, zero em/en dashes, zero VelvetCaliper firewall strings, zeroed binary STL headers, and zip file-count/price match.
7. **Strict Verdict Rule:** Deliver the full Audit Table (`| Check | Copy claims | Actual file value | Pass/Fail |`) + `FAILS` / `FIXED` / `UNVERIFIED`. **0 fails + 0 unverified = READY; anything else = BLOCKED.** Always re-audit after fixing any file.
