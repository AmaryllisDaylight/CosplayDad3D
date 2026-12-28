# ForgeBlitz Stage 2 — Pack C1 Report: `media_cover_autolab.py` (`domain="media"`)

- **Sprint ID:** `fb_s2_c1_media_cover_autolab`
- **Final Verdict:** **`STOP_CONVERGED`**
- **Peak Objective Score:** **`98.61 / 100`** (Target: `92.0`, Hard Floor Gates: **`PASS`**)
- **Pytest Verification:** **`9 passed, 0 failed`** (`test_media_cover_autolab.py`)
- **Google Drive Touch Audit:** **0 writes** (100% strictly read-only)

---

## 1. Architecture Summary

`media_cover_autolab.py` implements AutoLab's **`domain="media"`** automated cover & exploded-reel hook tournament engine targeting MakerWorld's zero-download & low-CTR conversion leaks BEFORE publishing:

1. **Turntable-Aware Studio Hero Extractor (`extract_studio_hero` & `resolve_hero_and_secondary_photos`)**
   - Accepts either a single real print photograph OR a real-print photo directory (e.g. `MW_501.../07_Real_Print_Photos`), automatically picking the canonical full-set hero and collecting individual piece photos.
   - Separates physical 3D prints (both single hero pieces and 10-piece multi-component scatter kits) from neutral grey felt turntables, shiny black turntables, and dark studio cloth folds, producing a solid hole-filled product mask + soft velvet studio matte (`velvet_alpha`) with zero harsh sticker halos.
   - Applies matching velvet-obsidian matting to secondary piece tiles in the **Adaptive Portrait Showcase Stack** for wide objects (`aspect_ratio > 0.86`) on `1800×2400` App covers so wide tabletop sets (`MW_501`) and wide lamps (`MW_94`) achieve `75–85%` vertical hero fill with zero clipping and zero aspect distortion.

2. **3-Variant Structurally Distinct Cover Generator (`generate_cover_variants` + `generate_reel_hook_variants`)**
   - Produces 3 genuinely distinct Web `2400×1800` + App `1800×2400` compositions (plus optional 9:16 `1080×1920` exploded-reel opening hooks):
     1. **`left_split_editorial`**: Hero balanced in the right studio stage (`x = 50%..96%` for narrow wearables like `MW_304B`; dynamically width-solved for wide objects like `MW_501` / `MW_94`), left stacked editorial column with vertical accent bar, balanced zero-orphan line wrapping, and directional left scrim.
     2. **`studio_dramatic`**: Centered dramatic rim-lit hero (`76–81%` height) beneath a slim high-contrast top header bar with deep studio vignette and dual-side rim light.
     3. **`callout_badge_focus`**: Hero staged left paired with a right high-contrast spec-callout stack (accent-tinted obsidian conversion cards at 38–46pt bold condensed) on Web, and crisp bottom conversion pills on App.
   - Enforces **AAA WCAG pill contrast** (`AAA_CATEGORY_OVERRIDES["lamps_led"]` fixes legacy white-on-`#F43F8E` 3.6:1 contrast up to `8.6:1` while keeping unmistakable Vibrant Magenta category identity).
   - Enforces **GrimDad brand sheet** (`brand="grimdad"`): Glacier Ice-Blue theme (`#38BDF8` / `#A5E0FF` / `#060C16`), **0.00% orange pixels**, canonical `8.8%` bottom-left wordmark lockup via `cosplaydad.media.grimdad_lockup.apply_grimdad_cover_lockup`, and `y1 <= 0.862` gutter clearing `audit_rules_v2`'s `0.870` lockup ROI.

3. **Zero-Hint Fail-Closed Optical, WCAG & 120px Critic (`score_cover_candidate`)**
   - Works BOTH with generator metadata AND in **zero-hint standalone pixel-only mode** on external or adversarial covers:
     - Exact canvas dimensions (`2400×1800` Web / `1800×2400` App / `1080×1920` Reel).
     - Morphological-open (`11×11` at 600px proxy) standalone hero detector (strips typography natively without chopping Jester horns or lotus tips -> **`0.70%` mean height error** vs ground-truth alpha across all 6 Drive winners!).
     - Exact W3C WCAG 2.1 relative luminance contrast ratio (`>= 7.0:1`) via Otsu glyph/backdrop separation.
     - Morphological **Top-Hat + Dual-Threshold Black-Hat Connected-Glyph Line Detector** with uniform glyph-height & aligned-baseline verification (`h_cv < 0.32`, `y_cv < 0.35`, horizontal stroke transitions `>= 10`) — catches low-contrast dark-on-dark text AND colliding titles stamped over textured heroes with **0% false positives** on Jester mask teeth and Lotus filigree!
     - Native `120×90` / `120×160` mobile thumbnail readability score (headline edge-contrast sharpness, silhouette figure-ground separation, dynamic range/Laplacian sharpness, lockup clarity).
     - Connected-component GrimDad lockup height verifier (catches missing, wrong-color orange, AND oversized `> 9.8%` lockups with zero hints).
     - Standing VelvetCaliper / Nora firewall & GrimDad IP red-list enforcement.

4. **Blind Shuffled Tournament, Contact Proof Sheets & AutoLab Hooks (`run_cover_tournament`, `AutoLabMediaSession`, `register_media_domain`, `media_cover_cli`)**
   - Deterministic seeded A/B/C shuffle with hidden `blind_key.json` + compact `<= 1560 px` blind contact sheet (`*_blind_tournament_ABC.jpg`), annotated scored audit sheet (`*_scored_audit_sheet.jpg`), and `<= 1084 px` exploded-reel hook sheet (`*_reel_hooks_sheet.jpg`).
   - Inter-variant structural diversity proof (`min_pairwise_l1`, `hero_x_center_spread`).
   - Fail-closed winner gating (honors blind visual judge ONLY when optical/WCAG/brand QA passes).
   - Drop-in `DomainVerifierRegistry.register_domain("media", verify_media_domain_suite)` returning canonical `DomainSuiteResult` / `VerifierResult`.

---

## 2. Score Trajectory (`R0` -> `R3`)

Strict composite score formula:
`S = 30 * (real_drive_3model_tournament_quality) + 25 * (adversarial_bad_cover_trap_detection) + 25 * (120px_readability_and_hero_framing_precision) + 20 * (grimdad_brand_and_autolab_hook_cleanliness)`

| Round | Score `S` | `c1` (30) | `c2` (25) | `c3` (25) | `c4` (20) | Zero-Hint Winners | Mean H Err | Traps Caught | Floor Pass | Decision / Verdict | Key Engineering Change |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `75.74` | `22.32` | `18.75` | `18.67` | `16.00` | `0/6` | `12.27%` | `9/12` | `False` | `REVERT` / `CONTINUE` | Initial baseline + fixed `lamps_led` WCAG pill (3.6:1 -> 8.6:1) & `DomainVerifierRegistry` callable; strict zero-hint audit exposed top-24% hero-chopping bug & 3 missed zero-hint traps. |
| **R1** | `91.26` | `28.59` | `22.92` | `23.76` | `16.00` | `5/6` | `0.57%` | `11/12` | `False` | `REVERT` / `CONTINUE` | Morphological-open standalone hero segmentation (**21x** lower error!), Top-Hat/Black-Hat text line detector, obsidian-matted `MW_501` piece tiles (`0.00%` orange), balanced `MW_304B` split stage, balanced zero-orphan subtitle wrap, connected-component GrimDad lockup height check. |
| **R2** | **`98.61`** | **`29.84`** | **`25.00`** | **`23.77`** | **`20.00`** | **`6/6`** | **`0.70%`** | **`12/12`** | **`True`** | **`KEEP` (CHAMPION)** / `CONTINUE` | Dual-threshold uniform-height/baseline colliding-text detector (12/12 traps, 0 FP on Jester teeth/Lotus filigree), GrimDad App `0.862` gutter clearing `audit_rules_v2` `0.870` ROI (`app_grimdad_v2_pass=True`), tighter obsidian piece framing, `AutoLabMediaSession`. |
| **R3** | **`98.61`** | **`29.84`** | **`25.00`** | **`23.77`** | **`20.00`** | **`6/6`** | **`0.70%`** | **`12/12`** | **`True`** | **`STOP_CONVERGED`** | Inline badge+subtitle slim header (+35% taller GrimDad App headlines at 120px), accent-tinted callout cards, 9:16 exploded-reel contact sheet, `media_cover_cli`, 9/9 pytest coverage. |

### Real Drive 3-Model Benchmark Winners (Verified Visually via `read_file` on Compact Proof Sheets)

| Model | Brand | Winning Variant | Web `2400×1800` | App `1800×2400` | 120px Score (W/A) | Diversity (`minL1` / `Xspread`) | GrimDad `audit_rules_v2` |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| **`MW_501`** (`07_Real_Print_Photos/`) | `grimdad` | `left_split_editorial` (`98.5`) | `H=78.4%`, `Ov=0.0%`, `WCAG=19.5:1` | `H=76.3%`, `Ov=0.0%`, `WCAG=19.5:1` | `96.3` / `98.4` | `0.195` / `0.31` | **PASS Web & App** (`0.00%` orange, `8.6%` lockup) |
| **`MW_304B`** (Jester Mask) | `cosplaydad` | `left_split_editorial` (`99.6`) | `H=79.2%`, `Ov=0.0%`, `WCAG=19.0:1` | `H=78.2%`, `Ov=0.0%`, `WCAG=19.2:1` | `100.0` / `100.0` | `0.236` / `0.47` | N/A (`cosplaydad`) |
| **`MW_94`** (Blooming Lotus) | `cosplaydad` | `left_split_editorial` (`97.8`) | `H=79.2%`, `Ov=0.0%`, `WCAG=19.4:1` | `H=78.7%`, `Ov=0.0%`, `WCAG=19.5:1` | `98.4` / `97.3` | `0.214` / `0.26` | N/A (`cosplaydad`) |

### Why Stopped
Circuit breaker emitted **`STOP_CONVERGED`**: peak champion achieved **`S = 98.61 >= 92.0`** with all hard floor gates `True` (`9/9` pytest green, `6/6` zero-hint winners, `12/12` root-cause adversarial traps caught, `audit_rules_v2` GrimDad Web+App pass, visual proof sheets verified via `read_file`) and R3 confirmed marginal gain `0.0 < 2.0` pts.

---

## 3. Exact Wave-B Integration Map (for `fb_s2_20_integrate`)

1. **Promote Core Engine:**
   - Copy `labs/active/fb_s2_c1_media_cover_autolab/media_cover_autolab.py` -> `cosplaydad/media/cover_autolab.py` (or `cosplaydad/labs/autolab/media_cover_autolab.py`).
   - Minor 2-line visual polish during Wave-B: in `generate_reel_hook_variants`, when `is_grimdad and vstyle == "callout_badge_focus"`, align the bottom reel callout pills `align="right", x_min_frac=0.46` (or shift `y_min=1460..1530` above the GrimDad reel lockup) so the `"10 PIECES"` pill has wide breathing space beside the GrimDad reel wordmark.
2. **Wire `domain="media"` into AutoLab:**
   - In `cosplaydad/labs/autolab/ferrari_verifiers.py`: add `"media"` to `SUPPORTED_DOMAINS` and dispatch to `verify_media_domain_suite(...)` (lazy import to preserve `< 15 ms` cold-import time!).
   - In `cosplaydad/labs/autolab/__init__.py`: expose lazy symbols `MediaCoverBrief`, `run_cover_tournament`, `score_cover_candidate`, `generate_cover_variants`, `AutoLabMediaSession`, `register_media_domain`, `media_cover_cli`.
   - In `cosplaydad/labs/autolab/cli.py`: register subcommand `cd3d autolab media-cover` forwarding directly to `media_cover_cli(...)`.
3. **Optional Upstream `cover_style_engine.py` Sync:**
   - Consider promoting `AAA_CATEGORY_OVERRIDES["lamps_led"]` (`pill_bg=(255, 128, 192)`, `pill_fg=(18, 4, 14)`) into `CATEGORY_THEMES["lamps_led"]` so legacy covers also clear WCAG 7.0:1 on magenta badges.
4. **Promote Unit Tests:**
   - Copy `labs/active/fb_s2_c1_media_cover_autolab/test_media_cover_autolab.py` -> `tests/test_media_cover_autolab.py` (updating import path to `cosplaydad.media.cover_autolab`).
