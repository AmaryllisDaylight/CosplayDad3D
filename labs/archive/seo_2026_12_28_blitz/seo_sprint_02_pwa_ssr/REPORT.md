# `seo_sprint_02_pwa_ssr` — Static SEO Pre-Renderer & Technical SEO Compiler Report

**Sprint ID:** `seo_sprint_02_pwa_ssr`  
**Peak Champion Score:** `100.0 / 100.0` (Target: `92.0`, Hard Floor Gates: **100% PASS**)  
**Final Circuit Breaker Verdict:** `STOP_BUDGET_CAP` (converged at `100.0 / 100.0` ceiling with `delta = 0.0` on verification round `R5`)  
**Automated Tests:** `14 passed, 0 failed` (`pytest labs/active/seo_sprint_02_pwa_ssr -v`, including real Node.js v26 live client-side hydration verification of unmodified `pwa_public/model.js` and `pwa_public/app.js`)

---

## 1. Architecture Overview

All deliverables are isolated cleanly inside `c:\P\CosplayDad3D\labs\active\seo_sprint_02_pwa_ssr\` (with compiled staging previews in `c:\P\CosplayDad3D\_local_blitz_staging\seo_sprint_02_pwa_ssr\preview_pwa\`), with **zero** edits outside the sandbox during Wave A.

### Core Modules
1. **`pwa_seo_compiler.py`** — Deterministic, idempotent Static Site SEO Pre-Renderer & Technical SEO Compiler:
   - **Configurable Origin (`site_origin` / `CD3D_SITE_ORIGIN`):** Defaults to `https://cosplaydad3d.web.app`. Switching to `https://cosplaydad3d.com` is a 1-flag / 1-env rebuild that updates every canonical URL, Open Graph tag, Twitter Card, JSON-LD `@id`/`url`/`image`/`contentUrl`, `robots.txt` `Sitemap:`, and `sitemap.xml` `<loc>`/`<image:loc>` with zero hardcoded `web.app` leftovers.
   - **Span-Accurate HTML5 Surgical DOM Editor + Canonical Marker-Block Splicer (`_ElementSpanFinder`, `replace_element_inner_html`, `replace_element_attr`, `strip_marked_block`, `append_marked_block_in_element`, `insert_marked_block_after_pattern`):** Replaces inner HTML of target IDs and marked `<!-- CD3D-SEO:*:START/END -->` blocks without serializing the entire document through an opinionated serializer — preserving 100% of existing inline `onclick`/`oninput` handlers, comments, scripts, and DOM IDs verbatim while guaranteeing mathematical in-place idempotency ($f(f(x)) \equiv f(x)$ byte-for-byte).
   - **Direct Model Page Pre-Rendering (`/rei/`, `/asuka/`, `/rina/`, `/caitlyn/`, and any future model in `models_catalog.json`):**
     * Replaces `"Loading..."` / `"Loading Model..."` in `#mBreadcrumbTitle` and `#mModelTitle` with real escaped titles and categories (`#mBreadcrumbCat`).
     * Pre-renders hero `#mStageMedia` cover `<img>` (keyword-rich `alt`, real Pillow `width`/`height`, `fetchpriority="high"`, `decoding="async"`), all gallery thumbnails (`#mThumbs`) with descriptive caption-based `alt` text, full `#mTabPanel` (subtitle, highlights `<ul>`, printer compatibility pills, full BOM `<table>`, quick assembly `<ol>` with `#step-N` anchors, all `.3mf` print profile summaries + plate breakdowns, public PDF build guide rows, tags), and full right sidebar (`#mModelBadges`, `#mProfilesList`, `#mSelectedSummary`, `#mPrimaryDlBtn` with `rel="nofollow"`, `#mDlFilename`, `#mSecondaryBtns`, `#mRelatedCard` internal cross-links, `#mDimensionsSide`, `#mLicenseText`).
     * Emits `<link rel="canonical">`, `robots: index, follow, max-image-preview:large`, complete Open Graph (including real Pillow `og:image:width` / `og:image:height` + `og:image:alt` + `og:locale`), Twitter Card, and Schema.org JSON-LD `@graph` containing `["3DModel", "CreativeWork"]` (with `isAccessibleForFree: true`, `$0 USD` `Offer`, `encodingFormat: ["model/3mf", "model/stl"]`, `hasPart` `DigitalDocument` entries for public PDFs), `HowTo` (BOM `HowToSupply`, `HowToTool`, `HowToStep`, ISO-8601 `totalTime`), `BreadcrumbList`, and `VideoObject` for 360° MP4 turntable spins (`rei`, `asuka`).
   - **Homepage (`index.html`) Pre-Rendering:**
     * Replaces `"Loading 3D models..."` in `#mwDirectGrid` with `<article class="mw-card">` cards linking to `/rei/`, `/asuka/`, `/rina/`, `/caitlyn/` (and any future model) with real cover images, Pillow dimensions, keyword `alt`, badges, color swatches, and subtitles.
     * Updates live catalog stat counters (`#mwDirectCount=4`, `#mwProfileCount=11`, `#mwGuideCountTop=14`, `#mwLiveCatalogCount=64`, `#pdfCountBadge=14`, `#totalModelsCount=213`), pre-renders top 12 featured live MakerWorld cards in `#mwExternalGrid`, all 14 public PDF Build Guides in both `#pdfGuidesGrid` and a visible native summary section inside `#mwExternalSection`, the 6 Workshop Series cards in `#seriesGrid`, and replaces `"Loading..."` placeholders in `#threadList` and `#requestList`.
     * Emits `<link rel="canonical">`, OG/Twitter cards with dimensions, and JSON-LD `@graph` (`WebSite` + `SearchAction`, `Organization` with `@CosplayDad3D` + `GrimDad` brands and `sameAs` MakerWorld + Instagram, `Person`, and `ItemList`).
   - **Auxiliary Pages (`links.html` & `model.html`):**
     * Compiles `links.html` with canonical, OG/Twitter, `CollectionPage` + `ItemList` + `BreadcrumbList` JSON-LD, and an internal link back to `/` (zero orphan pages).
     * Compiles fallback `model.html` shell with `<meta name="robots" content="noindex, follow" />`, privacy-scrubbed footer, and zero `"Loading..."` strings.
   - **`robots.txt` & `sitemap.xml`:**
     * `robots.txt` allows `/`, `/links.html`, all `/<slug>/` direct models, and `/files/guides/`; disallows `/files/dl/` (matching `firebase.json` `X-Robots-Tag: noindex, nofollow`) and `/forge_assets/`; declares `Sitemap: {site_origin}/sitemap.xml`.
     * `sitemap.xml` validates strictly against `sitemap/0.9` + `sitemap-image/1.1` namespaces, indexing 20 URLs (`/`, `/links.html`, 4 direct models with 34 verified on-disk `<image:image>` entries, and all 14 verified on-disk `/files/guides/*.pdf` build guides) with ISO `YYYY-MM-DD` `<lastmod>` and strictly excluding `/files/dl/`, `model.html`, `forge.html`, `/forge_assets/`, and any VelvetCaliper path.
   - **Privacy, Firewall & IP-Safety Hardening:**
     * Scrubs `(Kevin McKinney)`, `Kevin McKinney`, `McKinney`, `Kevin's`, and `Kevin` across all rendered HTML, JSON-LD, `robots.txt`, and `sitemap.xml` (and provides `sanitize_public_models_catalog()` + `--sanitize-catalog` for `models_catalog.json`).
     * Enforces VelvetCaliper / Nora firewall filtering across models, guides, tags, and paths.
     * Sanitizes catalog IP-redlist hit (`arcane glow` -> `mystic glow` from `guide_mw60_std_esp32`) so rendered public HTML/JSON-LD has zero `BANNED_IP_TOKENS` or `TERRAIN_IP_REDLIST` hits.
     * Escapes `</` -> `<\/` inside JSON-LD `<script>` blocks to prevent script-breakout XSS.
2. **`seo_html_validator.py`** — 35-check objective validator computing the exact 0–100 composite score across Crawlability (`30`), JSON-LD/Meta/Canonical (`25`), Sitemap/Robots/Image-Alt (`25`), and Privacy/Firewall/Hydration (`20`), with strict hard floor gates.
3. **`hydration_smoke.mjs`** — Real Node.js v26 `vm` + HTML-parsing DOM harness that executes the unmodified `pwa_public/model.js` and `pwa_public/app.js` against all 4 compiled model pages and the compiled homepage to empirically prove zero JS runtime exceptions, zero duplicate DOM nodes after hydration, and full client-side interactivity (gallery navigation, profile selection, tab switching, AMS filter pills, sizing calculator).
4. **`test_pwa_seo_compiler.py`** — 14 end-to-end pytest tests covering real `pwa_public/` compilation, zero loading placeholders, JSON-LD/XML validation, on-disk asset verification, live Node.js hydration, `CD3D_SITE_ORIGIN` domain portability, fresh & in-place idempotency, synthetic future GrimDad model scaling, XSS/VelvetCaliper filtering, `firebase.json` alignment, CLI `--verify --sanitize-catalog`, and `generate_pretty_model_pages` drop-in compatibility.

---

## 2. Score Trajectory (`R0..R5`)

| Round | Score (`S`) | Delta | Floor Pass | Decision | Key Changes & Findings |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `76.329` | `+76.329` | `True` (8/8) | `KEEP` | Baseline SSR for `/rei/`, `/asuka/`, `/rina/`, `/caitlyn/`, `/`, `robots.txt`, `sitemap.xml`. Surfaced 13 gaps (sidebar SSR, gallery thumbs, visible PDF guides, CLS/OG dims, VideoObject/DigitalDocument, `links.html`/`model.html`, `Kevin's` leak in Caitlyn, `arcane` IP token in guide summary, live JS hydration harness). |
| **R1** | `87.758` | `+11.429` | `True` (8/8) | `KEEP` | Full model sidebar + gallery thumbs SSR, visible homepage PDF guides strip, workshop series cards, Pillow CLS `width`/`height` + `og:image:width`/`height`, `rel="nofollow"` on `/files/dl/`. `sitemap_robots` reached `1.00`. |
| **R2** | `100.000` | `+12.242` | `False` (9/11) | `REVERT` | Added `VideoObject` + `DigitalDocument` + `HowTo.totalTime`, `links.html` + `noindex model.html`, deep privacy/IP scrub, and Node.js `hydration_smoke.mjs` (**passed first try!**). Strict unit tests caught 2 real bugs: decimal-hour regex order (`6.5 hrs` -> `PT5H`) and leading-space drift in head marker stripping during in-place re-compilation. |
| **R3** | `100.000` | `+12.242` | `False` (11/12) | `REVERT` | Fixed `parse_iso_duration` (`6.5 hrs` -> `PT6H30M`) and head marker indentation; caught 1 remaining blank-line drift on `#mwExternalSection` guides strip in-place re-compile -> Circuit Breaker triggered `PIVOT_REQUIRED`. |
| **R4 (Pivot)** | **`100.000`** | **`+12.242`** | **`True` (12/12)** | **`KEEP`** | **Architectural pivot:** Unified Canonical Marker-Block DOM Splicer (`strip_marked_block`, `append_marked_block_in_element`, `insert_marked_block_after_pattern`). Achieved mathematical in-place idempotency ($f(f(x)) \equiv f(x)$) across all 8 compiled files, 35/35 validator checks (`1.0 / 1.0 / 1.0 / 1.0`), 12/12 pytest, live Node hydration green. **Peak Champion Locked.** |
| **R5** | `100.000` | `0.000` | `True` (14/14) | `REVERT` (tie) | Added CLI `--verify` & `--sanitize-catalog`, `firebase.json` alignment test, and `generate_pretty_model_pages` drop-in adapter test (14/14 pytest green, 35/35 checks). Hit `STOP_BUDGET_CAP` at `100.0` ceiling. |

**Why Stopped:** Circuit breaker returned `STOP_BUDGET_CAP` (`rounds=6/6`, `best_score=100.0 >= 92.0`, `floor_pass=True`, `delta=0.0` convergence ceiling reached on all 4 weighted sub-scores: Crawlability `30/30`, JSON-LD/Meta/Canonical `25/25`, Sitemap/Robots/Alt `25/25`, Privacy/Firewall/Hydration `20/20`).

---

## 3. Exact Integration Map for `seo_sprint_07_integrate`

During the sequential single-writer integration pass (`seo_sprint_07_integrate`), promote this champion cleanly as follows:

1. **Promote Compiler & Validator into `cosplaydad/publishing/`:**
   - Copy `labs/active/seo_sprint_02_pwa_ssr/pwa_seo_compiler.py` -> `cosplaydad/publishing/pwa_seo_compiler.py`
   - Copy `labs/active/seo_sprint_02_pwa_ssr/seo_html_validator.py` -> `cosplaydad/publishing/pwa_seo_validator.py`
   - Update internal import inside `--verify` block of `pwa_seo_compiler.py` from `labs.active.seo_sprint_02_pwa_ssr.seo_html_validator` to `cosplaydad.publishing.pwa_seo_validator`.
2. **Promote Tests & Hydration Harness into `tests/`:**
   - Copy `labs/active/seo_sprint_02_pwa_ssr/test_pwa_seo_compiler.py` -> `tests/test_pwa_seo_compiler.py` (update imports to `cosplaydad.publishing.*`)
   - Copy `labs/active/seo_sprint_02_pwa_ssr/hydration_smoke.mjs` -> `tests/hydration_smoke.mjs`
3. **Wire into `scripts/stage_web_models.py`:**
   - Replace the minimal OpenGraph-only `generate_pretty_model_pages(models)` function in `scripts/stage_web_models.py` with a call to `compile_pwa_seo(PWA, PWA, write_sanitized_catalog=True)` (or `generate_pretty_model_pages(models, PWA)`), AND replace `"name": "Kevin McKinney"` in `stage_web_models.py:main()` with `"name": "@CosplayDad3D"` and `"Kevin's print queue"` in `stage_mw305_caitlyn()` with `"@CosplayDad3D's print queue"`.
4. **Compile `pwa_public/` In-Place (Idempotent):**
   - Run:
     ```bash
     python -m cosplaydad.publishing.pwa_seo_compiler --src pwa_public --out pwa_public --sanitize-catalog --verify
     ```
   - This updates `pwa_public/index.html`, `pwa_public/links.html`, `pwa_public/model.html`, `pwa_public/{rei,asuka,rina,caitlyn}/index.html`, `pwa_public/models_catalog.json`, and creates `pwa_public/robots.txt` + `pwa_public/sitemap.xml`.
   - Switching later to `https://cosplaydad3d.com` requires only `--origin https://cosplaydad3d.com` (or `CD3D_SITE_ORIGIN=https://cosplaydad3d.com`) + `firebase deploy`.
5. **Wire into `cd3d` CLI (optional convenience):**
   - Expose `cd3d compile-seo` in `cosplaydad/cli.py` forwarding to `pwa_seo_compiler.main()`.
6. **Note on `pwa_public/sw.js` (optional post-integration check):**
   - Bump `CACHE_NAME` in `pwa_public/sw.js` (e.g. `v19` -> `v20`) when deploying the newly compiled HTML so returning PWA visitors receive the pre-rendered SSR HTML immediately.
