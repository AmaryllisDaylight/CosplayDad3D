# Sprint 03 Report: Auto-Exploded Isometric Assembly & Reel Studio + Wearable Cover v2

- **Sprint ID:** `sprint_03_exploded_reels`
- **Final Verdict:** `STOP_CONVERGED`
- **Peak Champion Score:** **`97.75 / 100`** (`R4`, target `90.0`, `elapsed = 72.5 min`)
- **Automated Tests:** **`8 passed, 0 failed, 0 warnings`** (`pytest labs/active/sprint_03_exploded_reels -v`)
- **Peak Visual Critic Sheet:** `_local_blitz_staging/sprint_03_exploded_reels/R4/visual_critic_sheet_R4.jpg`

---

## 1. Architecture Delivered

All code lives strictly inside `labs/active/sprint_03_exploded_reels/` and reuses canonical `@CosplayDad3D` SDK helpers (`cosplaydad.cad.gpu_lock.acquire_blender_gpu_lock`, `cosplaydad.cad.plate_audit._parse_3mf_plates`, `cosplaydad.cad.sheets`, `cosplaydad.config`, `cosplaydad.media.cover_style_engine`).

### A. `exploded_reel_studio.py`
1. **Multi-Part Extraction (`extract_parts_from_3mf`, `extract_parts_from_stl_dir`, `extract_parts`)**
   - Extracts every distinct mesh object across all plates of any Bambu `.3mf` (preserving plate IDs, filament hex colors, cleaned human-readable part names, volume/mass estimates, and `Z=0` flat split-plane area) or any folder of STLs.
   - Classifies material/mechanical role (`main_body`, `diffuser_petg`, `led_core`, `hardware_key`, `access_door`, `accent_trim`) strictly from each part's own name (preventing multi-part plate titles from leaking roles onto sibling objects).
2. **Automatic Assembly Pose Reconstruction & Zero-Overlap Explosion Solver (`solve_assembly_and_explosion`)**
   - Automatically distinguishes already-assembled CAD exports from Bambu print-bed `.3mf` layouts.
   - **Split-Axial Prop Archetype** (e.g., `MW_307` pistol, rifles, swords, staffs): solves exact world-X rolls (`Rx_post @ Ry(+-90)`) via `scipy.spatial.transform.Rotation` so tall grips point strictly downward (`-Z`), front/rear split-face cross-sections match, and split-face centroids mate dead-flush at `X=0` with alignment keys centered inside the seam.
   - **Multi-Layer Vertical/Radial Kit Archetype** (e.g., `MW_60` 11-part 3-plate lantern kit): anchors the main housing upright at origin, stacks top crowns/bails (`+Z`), bottom shackles/finials (`-Z`), front/rear diffusers and doors (`±Y`), internal LED core, and symmetric `±X` hinge pins (flanged head outward, shaft inward).
   - **Iterative 3D AABB + 2D Camera-Projected Separation Solver**: pushes overlapping parts along their assembly rays (with minimal view-orthogonal spread when collinear with the camera ray) until `pairs_3d_overlap == 0` and `pairs_2d_overlap == 0`.
3. **Headless Blender 5.2 Cycles OPTIX Diagrams & X-Ray Cutaways (GPU-Locked)**
   - Renders `2400x1800` Web 4:3 and `1080x1920` Reel 9:16 exploded isometric stills with 3D glowing axial dashed alignment guide lines, AO cavity shading, translucent PETG diffusers, and emissive LED cores.
   - Renders an internal **X-Ray Cutaway** (`03_Cutaway_XRay_Web_4x3_2400x1800.png`) turning the outer housing & front diffuser translucent glass so internal hex alignment keys or spiral LED cores glow unmistakably inside.
   - **Non-Crossing Perimeter Callout Engine (`_place_callout_badges_no_overlap`)**: anchor-centered rail routing with symmetric center-column balancing (5/6 balance on 11-part `MW_60`), dynamic proximity rails, inline dark-glass engineering part-name pills on Web 4:3, mandatory `3D CAD PREVIEW` badge, and bottom BOM legend strip.
4. **Fast-Hook 6.5-Second `1080x1920` `30fps` H.264 `yuv420p` MP4 Reel (`_stamp_reel_overlays_and_encode`)**
   - Fast EEVEE animation pass (`720x1280`, 195 frames, dynamic `-18°` heroic diagonal bank for wide horizontal props) piped in-memory via `ThreadPoolExecutor` + Lanczos `1080x1920` native vector overlays straight into `ffmpeg` (`libx264`, `yuv420p`, `bt709`, `+faststart`, zero intermediate stamped frame disk spam).
   - Pacing: `0.0–1.35s` Assembled hero punch-in (`FREE ON MAKERWORLD` fade-in) -> `1.35–2.65s` smooth cubic pull-apart -> `2.65–4.65s` 3/4 exploded orbit sweep with axial guides -> `4.65–5.45s` spring-eased snap-back assembly -> `5.45–6.50s` `@CosplayDad3D` MakerWorld CTA end-card + animated bottom progress timeline bar.
   - Verified programmatically via `probe_mp4()` (`ffprobe`) + 4-timestamp keyframe audit strip.

### B. `wearable_cover_v2.py`
1. **True-Scale Anatomical Alignment Solver (`align_wearable_to_mannequin`)**
   - Auto-resolves canonical mannequins (`head`, `forearm`, `shoulder`, `upper_body`) from `find_mannequins_dir()`.
   - Detects upright print-bed recline angle on masks along the sagittal facial midline and restores true anatomical orientation, then solves `cKDTree` anterior clearance (`0` mesh penetration) for masks and dorsal clearance for bracers.
2. **Layer 1 — Matte-Grey Ghost Mannequin + Colored 3D STL Context (`_BLENDER_GHOST_MANNEQUIN_SCRIPT`)**
   - Headless Blender 5.2 Cycles OPTIX (GPU-locked) renders both Web 4:3 and App 3:4 in a single Blender launch.
   - Neutral ultra-matte dark slate mannequin (`chroma <= 8`, calibrated `18–21%` subtle contrast, zero glossy facial detail) wearing the colored 3D STL at 1:1 scale; forearm uses a dynamic angled 3/4 warrior pose (`group_rot = [10, -26, 0]`) eliminating vertical-cylinder silhouette misreads.
3. **Layer 2 — Studio-Aware Real Print Foreground Extractor (`extract_real_print_foreground`)**
   - Hybrid `rembg` prior + high-confidence specular/chroma studio core + 1/4-res OpenCV `GrabCut` + dark-studio edge color decontamination. Cleanly eliminates BOTH dark velvet drapes (`MW_304B`) and warm spotlight-tinted brown-grey turntable felt wedges (`MW_48AL`) with zero white-halo cutout fringes.
   - Composites the sharp real print hero at **`78–79%` frame height** (strictly within `[75%, 85%]`) with zero edge clipping and soft ambient drop shadow.
4. **Automated CV Verification, `120px` Proof Sheet & Visual Sign-Off**
   - Emits `01_Cover_Web_4x3_2400x1800.jpg`, `02_Cover_App_3x4_1800x2400.jpg`, `00_Cover_Thumbnail_Proof_120px.jpg`, and `wearable_cover_v2_report.json` with automated checks (exact resolution, hero height `[75, 85]%`, `0` clipping, worn-context unobstructed %, studio figure-ground SNR, ghost luminance & neutral chroma `< 18`, title WCAG contrast & `0%` hero overlap) plus `sign_off_visual_checklist()`.

---

## 2. Score Trajectory (`R0` -> `R4`) & Visual Critic Engineering Log

Scoring formula:
`S = 30*(automated_framing_and_clearance) + 25*(exploded_separation_and_callout_clarity) + 25*(wearable_v2_context_and_120px_legibility) + 20*(reel_motion_pacing_and_visual_polish)`

| Round | Score `S` | Delta | Auto CV (30) | Exploded (25) | Wearable v2 (25) | Reel (20) | Floor Pass | Decision | Key Engineering Changes & Critic Findings |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | **65.43** | — | 0.9143 | 0.46 | 0.62 | 0.55 | PASS (5/5) | KEEP | Baseline functional on all 4 real assets, but visual critic caught 7 real defects: `MW_60` plate name leaked `led_core`/`door` into part roles (breaking lantern stack & cutaway), `MW_307` rear grip rolled 90° sideways, mask ghost cropped on App 3:4, bracer ghost too dim (`10%`), bottom felt sliver on real bracer, `yuvj420p` reel. |
| **R1** | **84.48** | **+19.05** | 0.9061 | 0.84 | 0.78 | 0.84 | PASS (6/6) | KEEP | Fixed role classifier (restoring vertical 11-part `MW_60` explosion + cutaway), fixed exact upright `MW_307` split-face matching (`[-90, 0, -90]`), broadcast `yuv420p` raw pipe, dynamic callout rails, heroic `-48°` mask profile & brighter forearm ghost. Critic caught brown-lit felt wedge on bracer & App mask `shift_y` sign. |
| **R2** | **94.07** | **+9.59** | 0.9955 | 0.90 | 0.94 | 0.91 | PASS (6/6) | KEEP | Added GrabCut + strict studio felt guard (`MW_48AL` Bracer hit `CV=100.0`, zero felt wedge, `100%/100%` worn clear), fixed App `shift_y` sign & ice-cyan worn mask hierarchy, added inline engineering part-name callout pills, glowing LED-core X-ray cutaway, faster 6.5s reels (`476s`, 33% faster). |
| **R3** | **96.60** | **+2.53** | 1.0000 | 0.95 | 0.97 | 0.93 | PASS (6/6) | KEEP | Adaptive horizontal rail margins (all 4 `MW_307` parts got inline pills), anchor-centered non-traversing rail routing (`MW_60` #5 LED core routed cleanly to left rail), `MW_304B` App ghost framing (`WornClear` `77% -> 92.8%`, `CV=100.0`), brighter mobile EEVEE reel backdrop. |
| **R4** | **97.75** | **+1.15** | **1.0000** | **0.98** | **0.97** | **0.95** | **PASS (8/8)** | **KEEP (`STOP_CONVERGED`)** | Symmetric 5/6 center-column rail balancing on 11-part `MW_60`, animated opening hook fade + bottom progress timeline accent bar on 6.5s reels, `sign_off_visual_checklist()` helper, expanded 8-test pytest suite. Converged (`97.75 >= 90.0`, delta `+1.15 < 2.0`). |

---

## 3. Peak (`R4`) Real Benchmark Verification Summary

| Benchmark Asset | Outputs Verified | Key Measured Metrics |
| :--- | :--- | :--- |
| **1. `MW_307` Broken Covenant Pistol (`.3mf`, 4 parts, 1 plate)** | `2400x1800` Exploded 4:3, `1080x1920` Poster, `2400x1800` Cutaway, `1080x1920` 6.5s 30fps MP4 | `3D_ov=0`, `2D_ov=0`, `badge_ov=0`, `cross=0`, `h264`/`yuv420p`/`195` frames (`1.12 MB`), upright grip flush-mated |
| **2. `MW_60` Flinn's Lantern XL 19-in (`.3mf`, 11 parts, 3 plates)** | `2400x1800` Exploded 4:3, `1080x1920` Poster, `2400x1800` Cutaway, `1080x1920` 6.5s 30fps MP4 | `3D_ov=0`, `2D_ov=0`, `badge_ov=0`, `cross=0`, 5/6 symmetric inline pills, glowing 60-LED core cutaway, `h264`/`yuv420p`/`195` frames (`2.20 MB`) |
| **3. `MW_304B` Horned Jester Mask (`Wearable Cover v2`)** | `2400x1800` Web, `1800x2400` App, `120px` Proof Sheet | Web `H=79.1%` / App `H=78.0%`, `Clip=False`, `WornClear=100% / 92.8%`, `SNR=12.9 / 11.9`, `GhostLum=18.4%`, `Chr=8.0 / 4.0`, `Title WCAG=11.2:1`, `CV=100.0` |
| **4. `MW_48AL` Yggdrasil Runic Bracer (`Wearable Cover v2`)** | `2400x1800` Web, `1800x2400` App, `120px` Proof Sheet | Web `H=79.1%` / App `H=78.2%`, `Clip=False`, `WornClear=100% / 100%`, `SNR=7.3 / 6.5`, `GhostLum=20.7% / 19.3%`, `Chr=4.0`, `Title WCAG=11.2:1`, `CV=100.0`, zero felt wedge |

---

## 4. Exact Graduation Instructions for Integration Pass (`cosplaydad/`)

When promoting this sprint into the canonical `cosplaydad/` package during the Integration Pass:

1. **Promote Core Modules:**
   - Copy `labs/active/sprint_03_exploded_reels/exploded_reel_studio.py` -> `cosplaydad/media/exploded_reel_studio.py`
   - Copy `labs/active/sprint_03_exploded_reels/wearable_cover_v2.py` -> `cosplaydad/media/wearable_cover_v2.py`
2. **Promote Unit Tests:**
   - Copy `labs/active/sprint_03_exploded_reels/test_exploded_reel_studio.py` -> `tests/test_exploded_reel_studio.py` (updating imports from `exploded_reel_studio` / `wearable_cover_v2` to `cosplaydad.media.exploded_reel_studio` / `cosplaydad.media.wearable_cover_v2`).
3. **Wire CLI Subcommands into `cosplaydad/cli.py` (`cd3d`):**
   - `cd3d exploded <source.3mf|stl_dir> --out-dir <dir> --title "..." [--no-reel] [--no-cutaway]` -> calls `cosplaydad.media.exploded_reel_studio._cli()`
   - `cd3d wearable-cover --model-id ... --type mask|bracer|pauldron|upper_body --stl ... --photo ... --out-dir ...` -> calls `cosplaydad.media.wearable_cover_v2._cli()`
4. **Optional `makerworld-ready` Integration:**
   - Call `generate_wearable_cover_v2()` automatically for cosplay wearables (`mask`, `bracer`, `pauldron`) to emit `01_Cover_Web_4x3_2400x1800.jpg`, `02_Cover_App_3x4_1800x2400.jpg`, and `00_Cover_Thumbnail_Proof_120px.jpg` directly into `MakerWorld_Ready/`.
   - Call `generate_exploded_suite()` for multi-part `.3mf` kits to emit `06_Exploded_Diagram_Web_4x3.png`, `07_Cutaway_XRay_Web_4x3.png`, and `Instagram_Ready/04_Exploded_FastHook_Reel_1080x1920.mp4`.
5. **Runtime Dependencies Confirmed Present:**
   - `Blender 5.2.3 LTS` (OPTIX GPU + EEVEE), `ffmpeg`/`ffprobe`, `trimesh`, `scipy`, `cv2`, `rembg`, `Pillow`, `numpy` — zero new pip dependencies required.
