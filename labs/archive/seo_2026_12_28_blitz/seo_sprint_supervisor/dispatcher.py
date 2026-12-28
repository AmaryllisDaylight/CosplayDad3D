#!/usr/bin/env python3
"""
Rolling 4-Slot Multi-Model SEO Sprint Dispatcher (`seo_sprint_supervisor/dispatcher.py`)
========================================================================================
Modeled directly on `labs/active/sprint_supervisor/dispatcher.py` + `circuit_breaker.py`.
Orchestrates 6 isolated parallel SEO build sprints (Wave A) followed automatically by
1 sequential single-writer Integration & Verification sprint (Wave B) via the local
Antigravity `ConversationService` HTTP+JSON API:

  - Isolated supervisor state: `_local_blitz_staging/seo_sprint_supervisor/state.json`
  - Rolling concurrency: max 4 active Wave-A sprints (max 1 GPU/Vision, balanced Claude/Gemini)
  - Automatic Claude -> Gemini Neon (XHigh) quota failover + pool-level fast-failover
  - Machine-enforced diminishing-returns circuit breaker (`target=92.0`, `max_rounds=6`, `max_wall_hours=1.5`)
  - Automatic Wave-B single-writer Integration trigger once all 6 Wave-A sprints emit `DONE.json`
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

WS_ROOT = Path(r"c:\P\CosplayDad3D")
STAGING_ROOT = WS_ROOT / "_local_blitz_staging"
SUPERVISOR_DIR = STAGING_ROOT / "seo_sprint_supervisor"
STATE_PATH = SUPERVISOR_DIR / "state.json"
BRAIN_ROOT = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain")

sys.path.insert(0, str(WS_ROOT))
from labs.active.sprint_supervisor import circuit_breaker as cb  # noqa: E402


CLAUDE_CHAIN = [
    "claude-opus-5-5-high",
    "claude-sonnet-5-5-high",
    "gemini-4-neon-xhigh",
    "gemini-4-carbon-high",
]

GEMINI_CHAIN = [
    "gemini-4-neon-xhigh",
    "gemini-4-carbon-high",
    "claude-opus-5-5-high",
    "claude-sonnet-5-5-high",
]

MAX_TOTAL_ACTIVE = 4
MAX_GPU_ACTIVE = 1
MAX_MODEL_SWAPS_PER_SPRINT = 4
STALL_MINUTES = 25.0
IDLE_SWAP_MINUTES = 3.0
HARD_WALL_GRACE_HOURS = 0.25

CIRCUIT_CFG_WAVE_A = {
    "target_score": 92.0,
    "converged_min_gain": 2.0,
    "min_gain": 1.5,
    "max_rounds": 6,
    "max_wall_hours": 1.5,
    "baseline_timeout_min": 35.0,
    "max_pivots": 1,
    "thrash_repeat_limit": 3,
}

CIRCUIT_CFG_INTEGRATE = {
    "target_score": 95.0,
    "converged_min_gain": 1.5,
    "min_gain": 1.0,
    "max_rounds": 4,
    "max_wall_hours": 1.5,
    "baseline_timeout_min": 40.0,
    "max_pivots": 1,
    "thrash_repeat_limit": 3,
}


SHARED_RULES_WAVE_A = r"""
=== MANDATORY PARALLEL SEO SPRINT ISOLATION & SAFETY RULES ===
You are one of up to 4 parallel autonomous Principal Engineers executing the `@CosplayDad3D` + `GrimDad` SEO Building Sprint in `c:\P\CosplayDad3D`.
DO NOT STOP to ask the user any questions. Make smart engineering decisions autonomously, verify with real code & tests, and run until `circuit_breaker.py` returns a `STOP_*` verdict and you have written `{scratch_dir}\DONE.json`.

1. STRICT FILE FENCE — You may ONLY create/edit files inside:
   - Code & tests: `{code_dir}`
   - Scratch outputs, rendered HTML/XML/PNG/CSV/DOCX previews, logs, ledger, `DONE.json`: `{scratch_dir}`
2. FORBIDDEN EDITS DURING WAVE A — NEVER edit or touch:
   - Anything inside `cosplaydad/`, `pwa_public/`, `scripts/`, `tests/`, `AGENTS.md`, `labs/active/README.md` (your winning champion will be promoted in the sequential single-writer Integration pass `seo_sprint_07_integrate`!)
   - Google Drive (`G:\My Drive\!cosplaydad3d\`) — treat Google Drive as **100% READ-ONLY**! NEVER modify or write any file on Drive. NEVER touch `MW_XXAL` STLs.
   - NEVER run `git commit`, `git add`, `git push`, `firebase deploy`, `cd3d sync`, or edit `SHARED_STATE.md` / `INBOX_FOR_MUSE.md` / `INBOX_FOR_ANTIGRAVITY.md`.
3. STUDIO STANDING GUARDRAILS (NON-NEGOTIABLE):
   - **MakerWorld Exclusive = OFF** always (never suggest or flip Exclusive ON).
   - **VelvetCaliper / Nora = STRICTLY FIREWALLED** (zero cross-links, zero `accessories.html`, zero `VelvetCaliper`/`VC_` references anywhere in CosplayDad3D/GrimDad outputs).
   - **GrimDad Brand Architecture:** Sub-brand under `@CosplayDad3D` for 28–32mm tabletop/miniatures; titles `[Searchable Words] [Scale] | GrimDad` (`<=50` chars); `grimdad` tag; `8.8%` ice-blue bottom-left cover lockup; zero Games Workshop / Warhammer / 40k trademarks.
   - **No personal full name** in public website HTML footers, meta tags, or JSON-LD — public identity uses `@CosplayDad3D` / `GrimDad` only.
   - **100% IP-Safe Priority:** Enforce `cosplaydad.publishing.ip_and_seo.BANNED_IP_TOKENS` + `audit_rules_v2.TERRAIN_IP_REDLIST`.
4. MACHINE-ENFORCED DIMINISHING-RETURNS CIRCUIT BREAKER (MANDATORY!):
   - At sprint start, run:
     `python labs/active/sprint_supervisor/circuit_breaker.py init --dir "{scratch_dir}" --id "{sprint_id}" --target 92 --max-rounds 6 --max-hours 1.5`
   - Call `circuit_breaker.heartbeat(Path(r"{scratch_dir}"), stage, msg)` during long steps.
   - After EVERY round (`R0`, `R1`, `R2`, ...), compute your objective composite score `S` (0-100) + `floor_pass` (True ONLY if `pytest "{code_dir}"` passes 100% with 0 failures AND all floor gates pass) and record it via `circuit_breaker.record_round(..., champion_files=[...])`.
   - OBEY THE VERDICT IMMEDIATELY:
     * `CONTINUE`: Fix the #1 remaining scoring bottleneck in the next round.
     * `PIVOT_REQUIRED`: Make 1 genuine architectural improvement (`is_pivot=True`).
     * ANY `STOP_*` (`STOP_CONVERGED`, `STOP_DIMINISHING_RETURNS`, `STOP_THRASH`, `STOP_EARLY_BLOCKED`, `STOP_BUDGET_CAP`):
       1. Confirm your peak champion files are active in `{code_dir}`.
       2. Run `pytest "{code_dir}" -v` and verify passing count.
       3. Write `{code_dir}\REPORT.md` (architecture, score trajectory R0..Rn, why stopped, exact integration map for `seo_sprint_07_integrate`).
       4. Call `circuit_breaker.write_done(Path(r"{scratch_dir}"), "{sprint_id}", status=verdict, summary=..., owned_files=[...], tests_passed=..., tests_failed=...)` so `DONE.json` is written!
       5. STOP IMMEDIATELY after writing `DONE.json` so the rolling supervisor launches the next sprint.
""".strip()


WAVE_A_SPECS: List[Dict[str, Any]] = [
    {
        "id": "seo_sprint_01_mw_scorer",
        "title": "SEO Sprint 01 [Claude]: MakerWorld Search-First SEO Engine & cd3d audit Plugin",
        "wave": "A",
        "lane": "cpu",
        "pool": "claude",
        "code_dir": str(WS_ROOT / "labs" / "active" / "seo_sprint_01_mw_scorer"),
        "scratch_dir": str(STAGING_ROOT / "seo_sprint_01_mw_scorer"),
        "mission": r"""
MISSION: Build `mw_seo_engine.py` and `seo_audit_plugin.py` inside `{code_dir}` — a production-grade MakerWorld Search-First SEO Scorer, Title/Tag Linter, and drop-in `cd3d audit --v2` plugin built specifically around MakerWorld's 2025–2026 exact-match search algorithm.

EXISTING CODE & CONTEXT TO READ FIRST (READ-ONLY):
- `cosplaydad/publishing/audit_rules_v2.py` (especially `AuditReportV2`, `AuditFinding`, `TERRAIN_IP_REDLIST`, `COSPLAYDAD_FORBIDDEN_NORA_LEAKS`)
- `cosplaydad/publishing/reality_audit.py` (`BRAND_WASTE_TAGS`, `VERIFIED_MW_CATEGORIES`)
- `cosplaydad/publishing/ip_and_seo.py` (`BANNED_IP_TOKENS`, `fit_50`, `assert_ip_safe`)
- `G:\My Drive\!cosplaydad3d\catalog_master.json`
- `G:\My Drive\!cosplaydad3d\11_Muse_Antigravity_Exchange\GRIMDAD_BRAND_SHEET.md`
- `G:\My Drive\!cosplaydad3d\10_Muse_social_media_tracking\CosplayDad3D_Lessons_Learned.md`

WHAT TO BUILD INSIDE `{code_dir}`:
1. `mw_seo_engine.py`:
   - **Title Search-First Analyzer (`score_title`):**
     * Hard `<= 50` char check (fail if > 50).
     * **Front-Loaded Searchable Noun Check:** Verifies a real searchable core object/category noun appears within the first 28 characters. Flags invented codenames (`HelixLock`, `FlexiWave`, `HexaLotus`, `VaultLock`, `BaffleCore`, `ShearLock`, `HeliFlora`, `CanForge`, `FoldForge`, `RatchetLock`, `TwistCam`, `CenterLock`, `ColletLock`, `DetentLock`, `CanoeLock`, `ChronoVortex`, `TurboShift`, `VortexFlip`, `PolyOrbit`, `TriFractal`, `StarVortex`, `MorphRing`, `Citadel-Vault`, camelCase invented words!) or obscure academic lead words (`Supine`, `Topological`, `Hyperboloid`, `Phyllotaxis`, `Quadrature`, `Epicyclic`, `Bi-Radial`, `Anisotropic`) when placed in the first 20 chars ahead of what the item actually is!
     * **GrimDad Formula Check:** On tabletop/miniature/terrain (`MW_5XX` or `grimdad` archetype), enforces `[Searchable Words] [Scale/Spec] | GrimDad` (brand LAST, `| GrimDad` not `by GrimDad`, scale/size signal present).
     * **Feature-Hook Detection:** Recognizes high-CTR MakerWorld filter/hook terms (`No-AMS`, `Print-in-Place`, `PIP`, `No Supports`, `A1 Mini`, `MH001`, `Clock Kit 011`, `CyberBrick`, `Ready Plates`, `Fit-Ring`, `P2S`, `H2S`).
     * **DMCA / Trademark Safety:** Checks `BANNED_IP_TOKENS` + `TERRAIN_IP_REDLIST` on IP-safe/GrimDad lines and flags `COSPLAYDAD_FORBIDDEN_NORA_LEAKS`.
     * **Smart Suggested Rewrite (`suggest_title_rewrite`):** Automatically produces a clean, `<= 50`-char search-first rewrite when a title scores poorly (stripping invented codenames from the front, pulling searchable object + hook forward!).
   - **10-Tag Slot Rubric Analyzer (`score_tags`):**
     * Enforces exact 10 tags (FAIL if > 10 or < 8).
     * Classifies each tag into the 5 MakerWorld slots: `core` (target >= 2), `mid_tier_niche` (target >= 2), `feature_filter` (target >= 1, e.g. `no supports`, `print in place`, `no ams`, `a1 mini`, `mh001`), `buyer_intent` (target >= 1), `brand` (target == 1: `grimdad` / `embercore` / `cosplaydad3d`).
     * Detects **near-duplicate / stem-redundant tags** (e.g., `wearable mask` + `theatrical mask`, `cosplay bracer` + `bracer cosplay`, `fidget` + `fidget toy` + `fidget spinner` wasting 3 slots) and **ultra-generic waste tags** (`3d print`, `3d printing`, `bambu`, `pla`, `stl`, `model`, `cool`, `free`, `makerworld`).
   - **Profile & Filter-SEO Analyzer (`score_listing_seo`):**
     * Evaluates title + tags + description first-250-char search hook + A1 Mini `.3mf` profile presence (A1 Mini filter visibility!) + collection cross-link hygiene -> outputs structured `SeoAuditResult` (`score_0_100`, `grade`, `findings`, `suggested_title`, `suggested_tags`).
2. `seo_audit_plugin.py`:
   - Clean drop-in function `run_seo_checks_v2(report: AuditReportV2, *, title, tags, description, is_grimdad, has_a1_mini_profile, is_ip_safe_line, package_name)` designed to plug directly into `cosplaydad/publishing/audit_rules_v2.py` with ZERO breaking changes!
   - Uses `FAIL` only for hard contract breaks (`>50` chars, `>10` tags, missing `grimdad` tag on `MW_5XX`, VelvetCaliper leak, banned IP tokens on GrimDad) and `WARN` for optimization hints (invented codename lead, duplicate tags, missing A1 Mini profile) so existing gold-standard LIVE packages maintain **0 false-positive FAILs**!
3. `benchmark_mw_seo.py` & `test_mw_seo_engine.py`:
   - 25+ synthetic adversarial fixtures (covering every bad pattern + clean gold winners `SCAD_01`, `MW_31`, `MW_64`, `MW_304B`, `MW_502`, `MW_48AL`, `MW_61`) PLUS a real read-only sweep of all 65 live models in `catalog_master.json`, saving `{scratch_dir}\live_65_seo_scores.json` and `{scratch_dir}\live_65_seo_report.md`.

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, 0 writes to Drive, `seo_audit_plugin` produces 0 false-positive `FAIL`s on gold winners (`SCAD_01`, `MW_31`, `MW_64`, `MW_304B`, `MW_502`, `MW_48AL`, `MW_61`).
- `S = 35 * (adversarial_defect_recall_rate) + 30 * (gold_winner_zero_fp_and_high_score_rate) + 20 * (live_65_catalog_separation_and_rewrite_validity_rate) + 15 * (audit_v2_dropin_and_runtime_score)`

ITERATE `R0..R6` via `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "seo_sprint_02_pwa_ssr",
        "title": "SEO Sprint 02 [Gemini]: pwa_public Static Pre-Renderer, Sitemap, Robots & JSON-LD",
        "wave": "A",
        "lane": "cpu",
        "pool": "gemini",
        "code_dir": str(WS_ROOT / "labs" / "active" / "seo_sprint_02_pwa_ssr"),
        "scratch_dir": str(STAGING_ROOT / "seo_sprint_02_pwa_ssr"),
        "mission": r"""
MISSION: Build `pwa_seo_compiler.py` inside `{code_dir}` — a deterministic Static SEO Pre-Renderer & Technical SEO Compiler for `https://cosplaydad3d.web.app` that turns the empty `"Loading Model..."` / `"Loading 3D models..."` JavaScript shells in `pwa_public/` into rich, Google-crawlable static HTML + `robots.txt` + `sitemap.xml` + JSON-LD structured data, while preserving 100% of existing client-side JS interactivity!

EXISTING FILES TO READ FIRST (STRICTLY READ-ONLY DURING WAVE A — write all rendered preview outputs into `{scratch_dir}\preview_pwa\`!):
- `pwa_public/index.html`
- `pwa_public/model.html`, `pwa_public/model.js`, `pwa_public/app.js`
- `pwa_public/rina/index.html`, `pwa_public/caitlyn/index.html`, `pwa_public/rei/index.html`, `pwa_public/asuka/index.html`
- `pwa_public/models_catalog.json`, `pwa_public/catalog.json`
- `scripts/stage_web_models.py` (see `generate_pretty_model_pages`!)
- `firebase.json` (notice `/files/dl/**` has `X-Robots-Tag: noindex, nofollow` while `/files/guides/**` is public!)

WHAT TO BUILD INSIDE `{code_dir}`:
1. `pwa_seo_compiler.py`:
   - Configurable `site_origin: str = "https://cosplaydad3d.web.app"` (also honors `CD3D_SITE_ORIGIN` env var so switching to `https://cosplaydad3d.com` later is a 1-line rebuild!).
   - **Static Pre-Rendering for Direct Model Pages (`/rina/`, `/caitlyn/`, `/rei/`, `/asuka/`, and any future model in `models_catalog.json`):**
     * Replaces `<strong id="mBreadcrumbTitle">Loading...</strong>` and `<h1 class="m-title" id="mModelTitle">Loading Model...</h1>` with the real escaped title!
     * Injects real static server-side HTML inside `<div id="mStageMedia">` (real cover `<img>` with rich keyword `alt` text), `<section class="m-panel" id="mTabPanel">` (real subtitle, highlights list, full BOM `<table>`, quick assembly steps `<ol>`, print profiles summary, PDF build guide links, and tags), `<span id="mDimensionsSide">`, and `<span id="mLicenseText">` — keeping EVERY `id="..."` attribute intact so `model.js` hydrates cleanly on top without errors or duplicated DOM!
     * Adds `<link rel="canonical" href="{site_origin}/{slug}/" />`, complete Open Graph (`og:site_name`, `og:title`, `og:description`, `og:image`, `og:image:alt`, `og:url`) + Twitter Card tags.
     * Injects valid **JSON-LD `<script type="application/ld+json">`** `@graph` containing:
       - `3DModel` / `CreativeWork` (name, description, image, creator `@CosplayDad3D`, license, keywords, `isAccessibleForFree: true`, `offers` price `0 USD`)
       - `HowTo` (using `quick_steps` + `bom` supplies!)
       - `BreadcrumbList` (`Home` -> Category -> Model Title)
     * **Privacy Scrubber:** Strips `(Kevin McKinney)` / personal real name from the footer (`Engineered by <strong>@CosplayDad3D</strong>` only!) and from JSON-LD (`@CosplayDad3D` only!).
   - **Static Pre-Rendering for Homepage (`index.html`):**
     * Replaces the empty `Loading 3D models...` inside `<div class="mw-cards-grid" id="mwDirectGrid">` with real static HTML `<article class="mw-card">` links to `/rei/`, `/asuka/`, `/rina/`, `/caitlyn/` (with real cover images, descriptive `alt` text, badges, and subtitles — which `app.js` cleanly replaces/hydrates when JS runs!).
     * Injects static crawlable summary list of public PDF Build Guides + MakerWorld featured links (wrapped cleanly so visual layout is identical and zero VelvetCaliper items ever appear!).
     * Adds `<link rel="canonical" href="{site_origin}/" />` + `WebSite` (`SearchAction`) + `Organization`/`Person` (`@CosplayDad3D`, `sameAs`: MakerWorld + Instagram) JSON-LD!
   - **`robots.txt` Generator:** Allows `/`, `/links.html`, `/rina/`, `/caitlyn/`, `/rei/`, `/asuka/`, `/files/guides/`, disallows `/files/dl/` (matching `firebase.json`) and `/forge_assets/`, and declares `Sitemap: {site_origin}/sitemap.xml`.
   - **`sitemap.xml` Generator:** Valid XML Sitemap (`sitemaps.org/schemas/sitemap/0.9` + `google.com/schemas/sitemap-image/1.1`) indexing `/`, `/links.html`, every direct model page `/<slug>/` (with `<image:image>` gallery photos!), and every public PDF in `pwa_public/files/guides/` with accurate `<lastmod>` and `<priority>`. Never includes `/files/dl/`, `model.html`, or any VelvetCaliper path.
2. `seo_html_validator.py` & `test_pwa_seo_compiler.py`:
   - Compiles the real `pwa_public/` inputs into `{scratch_dir}\preview_pwa\` and runs exhaustive automated checks:
     * Zero `"Loading Model..."` or `"Loading 3D models..."` left in raw static HTML.
     * Every JSON-LD `<script>` parses as strict valid JSON with valid `@context`, `@type`, absolute URLs matching `site_origin`.
     * `sitemap.xml` validates cleanly via `xml.etree.ElementTree`, all referenced local images & PDFs actually exist on disk.
     * `robots.txt` valid syntax + points to `sitemap.xml`.
     * Zero personal full-name leaks (`Kevin McKinney` absent from ALL rendered HTML/JSON-LD!).
     * Zero VelvetCaliper / `accessories.html` leaks!
     * Verifies every DOM `id` expected by `model.js` and `app.js` is preserved verbatim so client-side hydration works identically!

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, 0 edits outside sandbox, 0 `"Loading..."` placeholders in rendered HTML, 0 JSON-LD/XML parse errors, 0 personal-name or VelvetCaliper leaks, 100% JS hydration IDs preserved.
- `S = 30 * (static_html_crawlability_and_richness_score) + 25 * (jsonld_meta_and_canonical_completeness) + 25 * (sitemap_robots_and_image_alt_integrity) + 20 * (privacy_firewall_and_hydration_safety_score)`

ITERATE `R0..R6` via `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "seo_sprint_03_links_hub",
        "title": "SEO Sprint 03 [Claude]: Bio Link Hub (links.html) Classifier Fix & SEO Upgrade",
        "wave": "A",
        "lane": "cpu",
        "pool": "claude",
        "code_dir": str(WS_ROOT / "labs" / "active" / "seo_sprint_03_links_hub"),
        "scratch_dir": str(STAGING_ROOT / "seo_sprint_03_links_hub"),
        "mission": r"""
MISSION: Build `links_hub_seo.py` inside `{code_dir}` to permanently fix the broken category tags & missing SEO metadata in `pwa_public/links.html` (and `cosplaydad/publishing/url_stamper.py`), generate a clean categorized SEO-ready `links.html` preview across ALL 65+ live models, and produce Kevin's 3-minute **Google Search Console Verification & Sitemap Submission Checklist**.

REAL BUGS OBSERVED IN `pwa_public/links.html` TO FIX (read these files READ-ONLY first):
- `pwa_public/links.html` (notice `MW_265` Cat Butt Coasters is mislabeled `"Wearable Cosplay STL"`, `MW_93` Sleeping Nine-Tailed Kitsune is mislabeled `"Workshop Utility Suite"`, NO `<meta name="description">`, NO `<link rel="canonical">`, NO Open Graph tags, NO JSON-LD, flat unstructured list of 65 cards!)
- `cosplaydad/publishing/url_stamper.py` (see `_mirror_hub_html_to_pwa`, `update_bio_link_hub_html`)
- `G:\My Drive\!cosplaydad3d\08_Instagram_Advertising_And_MakerWorld_Funnel\live_makerworld_links.json`
- `G:\My Drive\!cosplaydad3d\catalog_master.json`
- `G:\My Drive\!cosplaydad3d\11_Muse_Antigravity_Exchange\SHARED_STATE.md` (exact 8 approved MakerWorld Collections!)

WHAT TO BUILD INSIDE `{code_dir}`:
1. `links_hub_seo.py`:
   - **Deterministic 8-Collection Model Classifier (`classify_model_for_hub`):** Accurately maps every live model in `live_makerworld_links.json` + `catalog_master.json` into the exact 8 approved CosplayDad3D Collections (`GrimDad Tabletop`, `Cosplay Armor & Bracers`, `EmberCore & Lanterns`, `Masks & Headsets`, `Shelf Sitters & Book Nooks`, `Functional & Gifts`, `Fidgets`, plus `Start Here - Best Of` featured pins) with accurate emoji + concise human tag line (`GrimDad • 28–32mm Tabletop`, `Wearable Cosplay Armor`, `EmberCore LED Prop`, `Cosplay Mask & Headset`, `Bookshelf Edge Sitter`, `Functional & Home Decor`, `Print-in-Place Fidget`) — ZERO misclassifications!
   - **SEO-Upgraded `render_links_hub_html(...)`:**
     * Clean mobile-first dark UI matching existing `links.html` aesthetic, upgraded with:
       - Top quick-jump category pill bar (`All`, `GrimDad Tabletop`, `Cosplay Armor`, `EmberCore LED`, `Masks`, `Shelf Sitters`, `Functional`, `Fidgets`) + Direct Web Exclusive callout strip (`/rina/`, `/caitlyn/`, `/rei/`, `/asuka/`, `/`) so crawlers and mobile visitors discover the entire site graph!
       - Semantic `<main>`, `<nav>`, `<section id="cat-..."><h2>...</h2>` grouping all 65+ live models cleanly (strictly excluding `PRIVATE`/`LEGACY` private pool plug and strictly stripping any VelvetCaliper/`accessories.html` references!).
       - Full `<meta name="description">`, `<link rel="canonical" href="{site_origin}/links.html" />`, Open Graph + Twitter Card tags, and valid **`ItemList` + `CollectionPage` JSON-LD** referencing all public models & direct-web exclusives!
       - Preserves `/analytics.js` script tag and `data-model="..."` attributes so `url_stamper.py` and click telemetry continue working seamlessly!
     * Drop-in helper `upgrade_existing_links_html(...)` for `url_stamper.py` so future `stamp_makerworld_url` runs never regress metadata or misclassify new models!
   - **Google Search Console Setup Kit (`generate_gsc_checklist`):** Emits `{scratch_dir}\GOOGLE_SEARCH_CONSOLE_3MIN_CHECKLIST.md` with plain-English click-by-click steps for Kevin to verify `https://cosplaydad3d.web.app` (both HTML-file verification option ready to drop into `pwa_public/` AND `<meta name="google-site-verification">` slot in our compiler!) and submit `https://cosplaydad3d.web.app/sitemap.xml`, plus the exact 5 URLs to click "Request Indexing" on Day 1 (`/`, `/rina/`, `/caitlyn/`, `/links.html`, `/rei/`).
2. `benchmark_links_hub.py` & `test_links_hub_seo.py`:
   - Compiles the real 65-model hub to `{scratch_dir}\preview_links.html` and verifies:
     * 100% classification accuracy against a ground-truth audit table (explicitly checking `MW_265`, `MW_93`, `MW_502`, `SCAD_01..04`, `MW_304B`, `MW_60_XL`, `MW_31`, `MW_64`, `MW_201`, `MW_259`, `MW_48AL`, `MW_61`, `MW_311A/B`).
     * Private pool plug excluded from public hub; 0 VelvetCaliper / `accessories.html` leaks; 0 personal full-name leaks.
     * Valid HTML5 + valid JSON-LD `ItemList` + canonical + OG tags + `/analytics.js` present + all MakerWorld URLs match `live_makerworld_links.json` (no stale URLs!).

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, 0 misclassified benchmark models, 0 VelvetCaliper/private/personal-name leaks, valid JSON-LD & HTML.
- `S = 35 * (catalog_65_classification_accuracy) + 25 * (html_meta_canonical_and_jsonld_completeness) + 20 * (internal_link_graph_and_firewall_score) + 20 * (url_stamper_dropin_and_gsc_kit_score)`

ITERATE `R0..R6` via `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "seo_sprint_05_pinterest_social",
        "title": "SEO Sprint 05 [Gemini/Vision]: Pinterest 2:3 Visual Search Pin Factory & Social SEO Kit",
        "wave": "A",
        "lane": "gpu",
        "pool": "gemini",
        "code_dir": str(WS_ROOT / "labs" / "active" / "seo_sprint_05_pinterest_social"),
        "scratch_dir": str(STAGING_ROOT / "seo_sprint_05_pinterest_social"),
        "mission": r"""
MISSION: Build `pinterest_pin_factory.py` and `social_seo_copygen.py` inside `{code_dir}` to turn Kevin's EXISTING real finished print photos (strictly read-only!) into 12 magazine-grade **`1000×1500` (2:3 vertical) Pinterest Visual-Search Pins** + a ready-to-upload CSV/Markdown Launch Kit with UTM tracking + a **Searchable Reddit Title & Opener Playbook** — with YOU (Gemini) visually inspecting ONE compact `1600px` 3×4 contact sheet per round via `read_file` to iterate polish!

EXISTING ASSETS TO READ FIRST (STRICTLY READ-ONLY — NEVER edit Drive or `pwa_public/`):
- `G:\My Drive\!cosplaydad3d\catalog_master.json`
- `G:\My Drive\!cosplaydad3d\08_Instagram_Advertising_And_MakerWorld_Funnel\live_makerworld_links.json`
- `G:\My Drive\!cosplaydad3d\10_Muse_social_media_tracking\CosplayDad3D_Lessons_Learned.md` (Kevin's real dad voice, no designer-speak, no first name!)
- `G:\My Drive\!cosplaydad3d\11_Muse_Antigravity_Exchange\GRIMDAD_BRAND_SHEET.md` (`8.8%` ice-blue GrimDad lockup!)
- `cosplaydad/media/grimdad_lockup.py` & `cosplaydad/media/cover_style_engine.py`
- `G:\My Drive\!cosplaydad3d\00_Shared_Assets\Brand_GrimDad\` (approved GrimDad vectorized logo PNG!)
- Real finished hero photos from `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\*\07_Real_Print_Photos\` and `pwa_public/images/` (NEVER call `read_file` on raw Drive photos individually — write your script to locate best real photos programmatically and inspect ONLY your compact generated `1600px` contact sheet!)

TOP 12 EVERGREEN MODELS TO GENERATE PINS FOR (verify exact live URLs from `live_makerworld_links.json` / `pwa_public`!):
1. `MW_64` Articulated Dragon Shield Door Knocker
2. `MW_31` Print-in-Place European 4-in-1 Chainmail Sheet
3. `MW_60_XL` Flins Lantern XL 19" EmberCore Phone-App Prop
4. `MW_502` Pipes & Drums Scatter Pack 28mm | GrimDad
5. `SCAD_01` Miniature Bases 15-170mm Maker | GrimDad (use real printed base cover/photo!)
6. `MW_48AL` World Tree Yggdrasil & Runes Cosplay Bracer
7. `MW_61` World Tree Yggdrasil Cosplay Shoulder Pauldron
8. `MW_304B` Jester Mask - The Freak Circus Cosplay
9. `MW_311A` Evangelion Rei Interface Headset (links to `https://cosplaydad3d.web.app/rei/`)
10. `MW_311B` Evangelion Asuka Interface Headset (links to `https://cosplaydad3d.web.app/asuka/`)
11. `MW_312` Rina-chan Board Flip-Up Cosplay Mask (Direct-Web-Only -> `https://cosplaydad3d.web.app/rina/`)
12. `MW_94` Kinetic Blooming Lotus Tea Lamp (or `MW_265` Stealth Cat Butt Filigree Coasters if sharper real photo!)

WHAT TO BUILD INSIDE `{code_dir}`:
1. `pinterest_pin_factory.py`:
   - Generates exact `1000×1500` px (2:3) high-converting Pinterest visual-search pins (JPG quality 94, sRGB) from real photos:
     * Clean full-bleed or dark-studio vignette crop where the **hero print fills ~68–80% of frame height** with zero awkward cropping of key silhouettes (dragon head, lantern, horns, bases).
     * High-contrast, clean top/bottom Pinterest search-hook pill & headline (e.g., `"FREE 3D PRINT STL"` emerald pill + bold crisp 2-line searchable headline like `"Articulated Dragon Door Knocker"` + subtle `"@CosplayDad3D • Free on MakerWorld"` or `"Free Direct .3MF • cosplaydad3d.web.app"` footer; **GrimDad pins** include the approved ice-blue GrimDad lockup — zero warm orange brand pixels!).
     * Automated optical QA (`audit_pin_image`): checks exact `1000×1500`, brightness/contrast, text-band contrast ratio `>= 7.0:1`, 120px thumbnail contrast/sharpness, zero clipped edges!
     * Composes ONE compact `1600px`-wide 3×4 contact sheet (`{scratch_dir}\pins_contact_sheet_R{n}.jpg`) so YOU inspect all 12 pins in a single `read_file` call per round!
2. `social_seo_copygen.py`:
   - Generates:
     * `{scratch_dir}\pinterest_upload_pack.csv` (columns: `pin_id, model_code, board_name, pin_title, pin_description, alt_text, destination_url_with_utm, image_filename`) — ready for Pinterest bulk upload or Cooper!
     * `{scratch_dir}\PINTEREST_LAUNCH_KIT.md` — suggested Pinterest Board structure (5 boards: *3D Printed Cosplay Armor & Props*, *Grimdark Tabletop Terrain & Bases*, *3D Printed Lamps & Gothic Home Decor*, *Print-in-Place Mechanical Fidgets & Chainmail*, *Free Anime Cosplay 3D Print Files*), posting cadence (2 pins/day over 6 days), and exact copy.
     * `{scratch_dir}\REDDIT_GOOGLE_SEO_PLAYBOOK.md` — exact Searchable Reddit Title + First-Line Hook templates for Kevin's top 5 subreddits (`r/BambuLab`, `r/3Dprinting`, `r/cosplayprops`, `r/TerrainBuilding`, `r/PrintedMinis`) written in Kevin's authentic engineer-dad voice (zero designer-speak, zero first name, zero VelvetCaliper, pre-empting waste critiques!).
3. `benchmark_pins.py` & `test_pinterest_social.py`:
   - Verifies all 12 pins exist at exact `1000×1500`, pass optical contrast/sharpness QA, have valid live URLs with `utm_source=pinterest&utm_medium=pin&utm_campaign=<slug>`, zero banned IP tokens on GrimDad/IP-safe items, zero VelvetCaliper leaks, zero personal-name leaks, and valid CSV schema.

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, all 12 pins `1000×1500` generated from real photos, 0 broken URLs, 0 IP/firewall/privacy leaks, contact sheet inspected via `read_file`.
- `S = 30 * (pin_optical_contrast_and_framing_score) + 25 * (gemini_blind_contact_sheet_visual_polish) + 25 * (url_utm_ip_and_firewall_compliance) + 20 * (csv_and_reddit_playbook_completeness)`

ITERATE `R0..R6` via `circuit_breaker.py` — inspect the contact sheet honestly each round and elevate typography hierarchy, crop balance, badge polish, and legibility until `STOP_*`!
""",
    },
    {
        "id": "seo_sprint_04_catalog_rescue",
        "title": "SEO Sprint 04 [Claude]: 65-Model Live MakerWorld SEO Rescue Sheet & Keyword Bank",
        "wave": "A",
        "lane": "cpu",
        "pool": "claude",
        "code_dir": str(WS_ROOT / "labs" / "active" / "seo_sprint_04_catalog_rescue"),
        "scratch_dir": str(STAGING_ROOT / "seo_sprint_04_catalog_rescue"),
        "mission": r"""
MISSION: Build `catalog_seo_rescuer.py` and `keyword_bank.json` inside `{code_dir}` to perform a complete read-only SEO audit of ALL 65 live MakerWorld models on `@CosplayDad3D`, protect existing top performers, and generate a **Cooper-ready Top-15 MakerWorld SEO Rescue Batch** (`.md`, `.json`, and formatted `.docx`!) with exact Before -> After `<= 50`-char titles, exact 10 tags, and natural 2-line opening description hooks!

EXISTING STUDIO CONTEXT TO READ FIRST (STRICTLY READ-ONLY — NEVER edit Drive!):
- `G:\My Drive\!cosplaydad3d\catalog_master.json`
- `G:\My Drive\!cosplaydad3d\08_Instagram_Advertising_And_MakerWorld_Funnel\live_makerworld_links.json`
- `G:\My Drive\!cosplaydad3d\11_Muse_Antigravity_Exchange\SHARED_STATE.md`
- `G:\My Drive\!cosplaydad3d\10_Muse_social_media_tracking\CosplayDad3D_Lessons_Learned.md`
- `G:\My Drive\!cosplaydad3d\11_Muse_Antigravity_Exchange\GRIMDAD_BRAND_SHEET.md`
- `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\*\MODEL_LISTING.md` (and `00_MAKERWORLD_UPLOAD_ANSWERS.docx` where available — read-only!)
- `cosplaydad/publishing/ip_and_seo.py` & `cosplaydad/publishing/audit_rules_v2.py`
- (Optional read-only reference if Sprint 01 already finished: `labs/active/seo_sprint_01_mw_scorer/mw_seo_engine.py` — do NOT edit Sprint 01 files!)

WHAT TO BUILD INSIDE `{code_dir}`:
1. `keyword_bank.json`:
   - Curated, 100% IP-safe MakerWorld keyword bank across all 5 strategic lanes:
     1. `grimdad_tabletop` (28-32mm terrain, ruins, bases, trays, scatter, objective markers, painting utilities — ZERO GW/Warhammer/40k/D&D trademarks!)
     2. `cosplay_armor_masks` (bracers, pauldrons, masks, cosplay armor, LARP, ren faire, wig-safe mounts)
     3. `embercore_led_props` (LED cosplay props, lanterns, glowing staffs, MH001 lamps, tea lights, CyberBrick)
     4. `bambu_functional_desk` (P2S/H2S/AMS accessories, desk clamps, headphone holders, cable clips, Gridfinity, organizers)
     5. `pip_fidgets_decor` (print-in-place chainmail, passthrough fidgets, clickers, bookshelf edge sitters, book nooks, planters)
   - Each lane stores `high_volume_cores`, `mid_tier_niche_tags`, `feature_filter_tags`, `buyer_intent_tags`, `banned_jargon_leads`, and `brand_tag`.
2. `catalog_seo_rescuer.py`:
   - Audits ALL 65 live models from `catalog_master.json` + `live_makerworld_links.json` + `MODEL_LISTING.md` (strictly excluding `PRIVATE`/`LEGACY` pool plug from public rescue batches!).
   - **Winner Protection Shield:** Explicitly marks proven winners & recently retrofitted models as `PROTECTED_DO_NOT_CHURN` (`MW_31` Chainmail, `MW_64` Dragon Door Knocker, `MW_19` Cat Butt Bauble, `MW_304B` Jester Mask, `MW_502` Pipes & Drums, `SCAD_01..04` GrimDad retrofits — noting for `SCAD_01..03` ONLY additive Ready-Plates profile upgrades, never title churn!).
   - **Top-15 High-Upside Rescue Selection:** Ranks the 15 live models with the highest SEO upside (including real leaking titles we caught: `MW_201` HelixLock, `MW_202` Triple Counter-Vortex, `MW_250` HexaLotus, `MW_259` FlexiWave Torus, `MW_78` Supine Baby Dragon, `MW_212` Topological Truss Clamp, `MW_209` 6-Blade Twist Iris Vault, `MW_94` Kinetic Blooming Lotus, `MW_99` Baroque Ponytail Hair Crest, `MW_258` Lint Slayer, `MW_262` Festival Wristband, `MW_70` Cradle Suite, `MW_71` Mini TBR Bookshelf, `MW_69` Snowflake, `MW_28` Demonic Skull Hammer — verify actual live titles/tags from Drive first!).
   - For EVERY Top-15 rescue model, produces:
     * Exact **Live MakerWorld URL** (verified from `live_makerworld_links.json`)
     * **Before Title** -> **After Title** (strictly `<= 50` chars, searchable core noun in first 25 chars, zero invented-word leads!)
     * **Exact 10 Tags** (zero duplicates, zero generic waste tags, zero banned IP tokens, exact 10 count!)
     * **2-Line Search-First Description Opening Hook** in Kevin's authentic voice (plain dad language, zero designer-speak, zero personal first name, Exclusive OFF!)
     * **Recommended Priority Batch** (`Batch 1: Highest Impact 5` / `Batch 2: Next 5` / `Batch 3: Final 5` so Cooper doesn't flood MakerWorld Verifying queue all at once!).
   - Exports:
     * `{scratch_dir}\live_65_audit.json`
     * `{scratch_dir}\cooper_seo_rescue_batch.json`
     * `{scratch_dir}\COOPER_SEO_RESCUE_BATCH.md`
     * `{scratch_dir}\COOPER_SEO_RESCUE_BATCH.docx` (real Word formatting: bold headings, clean tables, copy-paste-ready blocks for Cooper!)
3. `test_catalog_seo_rescuer.py`:
   - Automated regression tests verifying: 65 live models scanned, all winners protected, all 15 rescued titles `<= 50` chars with 0 banned jargon leads, all 15 have exact `10` distinct tags with 0 banned IP tokens & 0 VelvetCaliper leaks, all URLs valid MakerWorld URLs, `.docx` parses cleanly with `python-docx`.

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, 0 Drive writes, 100% Top-15 titles `<=50` chars + exact 10 tags + 0 IP/firewall/privacy leaks + valid `.docx`.
- `S = 25 * (live_65_audit_coverage_score) + 35 * (top15_strict_seo_and_voice_compliance) + 20 * (winner_protection_accuracy) + 20 * (keyword_bank_richness_and_docx_quality)`

ITERATE `R0..R6` via `circuit_breaker.py` until `STOP_*`!
""",
    },
    {
        "id": "seo_sprint_06_seo_telemetry",
        "title": "SEO Sprint 06 [Gemini]: Search Traffic Attribution, UTM Builder & GSC Importer",
        "wave": "A",
        "lane": "cpu",
        "pool": "gemini",
        "code_dir": str(WS_ROOT / "labs" / "active" / "seo_sprint_06_seo_telemetry"),
        "scratch_dir": str(STAGING_ROOT / "seo_sprint_06_seo_telemetry"),
        "mission": r"""
MISSION: Build `seo_telemetry.py` and a clean drop-in `analytics_seo_patch.js` inside `{code_dir}` to upgrade Kevin's first-party cookieless analytics (`cosplaydad/ops/site_analytics.py` + `pwa_public/analytics.js`) with **organic search attribution, UTM campaign tracking, per-landing-page conversion funnels, and 1-click Google Search Console CSV import**!

EXISTING CODE TO READ FIRST (STRICTLY READ-ONLY DURING WAVE A!):
- `cosplaydad/ops/site_analytics.py` (entire file — match its exact Firestore event schema and report formatting!)
- `pwa_public/analytics.js` (entire file — match its exact cookieless, zero-PII event beacon!)
- `pwa_public/models_catalog.json`

WHAT TO BUILD INSIDE `{code_dir}`:
1. `seo_telemetry.py`:
   - **High-Precision Referrer & Search Source Classifier (`classify_traffic_source`):**
     * Cleanly classifies any `(referrer_url, utm_source, utm_medium, utm_campaign)` into canonical buckets:
       `google_web`, `google_images`, `bing`, `duckduckgo`, `yahoo`, `pinterest`, `reddit`, `makerworld`, `yeggi_aggregator`, `stlfinder_aggregator`, `thangs_aggregator`, `youtube`, `instagram`, `facebook`, `tiktok`, `direct`, `other_referral`.
     * Handles mobile subdomains (`m.youtube.com`, `out.reddit.com`, `l.instagram.com`, `l.facebook.com`, `pin.it`, `images.google.*`, international Google TLDs `google.co.uk`/`google.de`/`google.ca`/`google.com.au`, Android app referrers `android-app://com.google.android.googlequicksearchbox/` and `android-app://com.reddit.frontpage/`!).
   - **Landing-Page SEO Conversion Funnel (`compute_seo_funnel`):**
     * Takes Firestore event rows (same schema as `site_analytics.fetch_events`) and computes per-landing-page (`/`, `/rina/`, `/caitlyn/`, `/rei/`, `/asuka/`, `/links.html`) AND per-source metrics: `unique_visitors`, `pageviews`, `direct_3mf_downloads`, `makerworld_outbound_clicks`, `pdf_guide_opens`, and `conversion_rate_pct` — strictly separating delivery (views) from conversion (downloads/clicks) per `CosplayDad3D_Lessons_Learned.md`!
   - **Tracked UTM URL Builder (`build_tracked_url`):**
     * Safely appends clean `utm_source`, `utm_medium`, `utm_campaign`, optional `utm_content` without clobbering existing query params or fragments; validates destination against VelvetCaliper firewall (never generates cross-brand links!).
   - **Google Search Console CSV Importer (`import_gsc_csv` + `merge_gsc_with_funnel`):**
     * Parses official Google Search Console `Queries.csv` and `Pages.csv` exports (handling UTF-8 BOM, `%` CTR strings like `"4.2%"`, comma-separated counts like `"1,240"`, and decimal positions) and joins top Google Search queries & pages against on-site landing-page conversions to highlight **"High Impressions / Low CTR"** title-rewrite opportunities and **"High CTR / High Conversion"** winners!
   - **CLI Report Renderer (`format_seo_report_md` / `format_seo_report_cli`):** Ready to wire directly into `cd3d analytics --seo` and `cd3d seo telemetry`!
2. `analytics_seo_patch.js` (and JS verifier):
   - Clean, minimal, cookieless JS helper designed to merge into `pwa_public/analytics.js` that captures `utm_source`, `utm_medium`, `utm_campaign`, `utm_content` from `window.location.search` + `landing_path` + `search_engine` bucket into the existing privacy-first Firestore event payload (strictly ZERO cookies, ZERO localStorage PII, ZERO IP logging!).
3. `benchmark_seo_telemetry.py` & `test_seo_telemetry.py`:
   - 50+ realistic referrer/UTM/mobile-app-referrer test vectors, realistic synthetic Firestore event logs + synthetic Google Search Console `Queries.csv` & `Pages.csv` exports, verifying exact funnel arithmetic, zero PII, and JS syntax validity via `node --check` (if Node is installed) or strict parser check.

OBJECTIVE COMPOSITE SCORE `S` (0-100):
- Hard Floor Gates (`floor_pass=True`): `pytest "{code_dir}"` 100% green, 100% pass across 50+ referrer/UTM vectors, zero PII/cookie patterns, clean GSC CSV import & funnel merge.
- `S = 35 * (referrer_and_utm_classification_accuracy) + 25 * (gsc_csv_and_funnel_attribution_score) + 25 * (site_analytics_and_js_dropin_readiness) + 15 * (test_coverage_and_runtime_score)`

ITERATE `R0..R6` via `circuit_breaker.py` until `STOP_*`!
""",
    },
]

INTEGRATION_SPEC: Dict[str, Any] = {
    "id": "seo_sprint_07_integrate",
    "title": "SEO Sprint 07 [Single-Writer Integrator]: Promote cosplaydad/seo, Wire CLI/Audit/PWA & Full Pytest",
    "wave": "B",
    "lane": "cpu",
    "pool": "gemini",
    "code_dir": str(WS_ROOT / "labs" / "active" / "seo_sprint_07_integrate"),
    "scratch_dir": str(STAGING_ROOT / "seo_sprint_07_integrate"),
    "mission": r"""
MISSION: You are the SOLE sequential single-writer Principal Integration Engineer for the `@CosplayDad3D` + `GrimDad` SEO Building Sprint!
All 6 parallel Wave-A build sprints (`seo_sprint_01` through `seo_sprint_06`) have completed and written `DONE.json`.
DO NOT STOP to ask questions. Integrate all 6 winning champions cleanly into the live repository, run the ENTIRE repository `pytest` suite until 100% green (`0` regressions!), stage Cooper's ready handoffs locally, and emit your final Executive Summary + `DONE.json`!

=== NON-NEGOTIABLE INTEGRATION SAFETY RULES ===
1. **Google Drive (`G:\My Drive\!cosplaydad3d\`) = 100% READ-ONLY!** Do NOT write/modify any file on Drive (including `SHARED_STATE.md`, `INBOX_FOR_MUSE.md`, `MakerWorld_Bio_Link_Hub_Preview.html`, or any `MW_XXAL` STL). Stage all Drive/Cooper handoff files cleanly inside `c:\P\CosplayDad3D\_local_blitz_staging\seo_final_handoff\`.
2. **NO `firebase deploy`** and **NO `git push` / `git commit`!** Regenerate `pwa_public/` locally so Kevin can inspect the diff and approve one clean bundled `firebase deploy --only hosting`.
3. **MakerWorld Exclusive = OFF**, **VelvetCaliper strictly firewalled**, **NO personal full name** in public HTML footers/JSON-LD!

=== STEP-BY-STEP INTEGRATION CHECKLIST ===
1. **Inspect All 6 Wave-A Champions:** Read `REPORT.md` + `DONE.json` from `seo_sprint_01_mw_scorer` through `seo_sprint_06_seo_telemetry`. Confirm every sprint's `pytest` passes.
2. **Create Permanent Package `cosplaydad/seo/`:**
   - `cosplaydad/seo/__init__.py`
   - `cosplaydad/seo/mw_seo_engine.py` + `cosplaydad/seo/seo_audit_plugin.py` (from Sprint 01)
   - `cosplaydad/seo/pwa_seo_compiler.py` (from Sprint 02)
   - `cosplaydad/seo/links_hub_seo.py` (from Sprint 03)
   - `cosplaydad/seo/catalog_seo_rescuer.py` + `cosplaydad/seo/keyword_bank.json` (from Sprint 04)
   - `cosplaydad/seo/pinterest_pin_factory.py` + `cosplaydad/seo/social_seo_copygen.py` (from Sprint 05)
   - `cosplaydad/seo/seo_telemetry.py` (from Sprint 06)
   - Fix all internal imports cleanly to `cosplaydad.seo.*`!
3. **Wire Into Existing Studio Platform (Surgical, Clean, Non-Breaking):**
   - `cosplaydad/publishing/audit_rules_v2.py`: Wire `cosplaydad.seo.seo_audit_plugin.run_seo_checks_v2` cleanly into `audit_package_v2` (preserving 0 false-positive FAILs on all 8 gold LIVE packages!).
   - `cosplaydad/cli.py`: Add `cd3d seo` subcommands (`score`, `build-pwa`, `rescue-report`, `pins`, `telemetry`) and add `--seo` flag to `cd3d analytics`.
   - `cosplaydad/ops/site_analytics.py` + `pwa_public/analytics.js`: Integrate Sprint 06 organic search source classification, UTM capture (strictly cookieless / zero PII), landing-page funnel, and GSC CSV import.
   - `scripts/stage_web_models.py` + `cosplaydad/catalog/sync_support.py` + `cosplaydad/publishing/url_stamper.py`: Wire Sprint 02 & Sprint 03 compilers so running `stage_web_models.py` / `cd3d sync --with-pwa` / `url_stamper` AUTOMATICALLY keeps static pre-rendered HTML, `sitemap.xml`, `robots.txt`, JSON-LD, canonicals, and categorized `links.html` updated forever!
4. **Rebuild & Validate Local `pwa_public/` (Deploy Held for Kevin):**
   - Run `cosplaydad.seo.pwa_seo_compiler` + `cosplaydad.seo.links_hub_seo` against `pwa_public/` locally to generate:
     * Pre-rendered `pwa_public/index.html`, `pwa_public/rina/index.html`, `pwa_public/caitlyn/index.html`, `pwa_public/rei/index.html`, `pwa_public/asuka/index.html` (and clean footer in `pwa_public/model.html` removing personal full name!)
     * Upgraded categorized `pwa_public/links.html`
     * `pwa_public/robots.txt` and `pwa_public/sitemap.xml`
   - Run Sprint 02 + Sprint 03 HTML/XML/JSON-LD validators directly against live `pwa_public/` and verify **0 errors, 0 `"Loading..."` placeholders, 0 personal-name leaks, 0 VelvetCaliper leaks**!
5. **Stage Clean Handoff Bundle (`c:\P\CosplayDad3D\_local_blitz_staging\seo_final_handoff\`):**
   - Copy/generate:
     * `COOPER_SEO_RESCUE_BATCH.md` + `.docx` + `.json` (from Sprint 04)
     * `PINTEREST_LAUNCH_KIT.md` + `pinterest_upload_pack.csv` + `REDDIT_GOOGLE_SEO_PLAYBOOK.md` + all 12 `1000×1500` pins + `pins_contact_sheet.jpg` (from Sprint 05)
     * `GOOGLE_SEARCH_CONSOLE_3MIN_CHECKLIST.md` (from Sprint 03)
     * `LIVE_65_SEO_AUDIT.md` (from Sprint 01/04)
6. **Add Permanent Test Suite & Run Full Repo `pytest`:**
   - Consolidate comprehensive fast unit/integration tests into `tests/test_seo_suite.py` (zero Drive-write, clean fixtures).
   - Run `pytest tests/` AND verify `cd3d seo --help`, `cd3d audit --v2`, `cd3d analytics --help` all exit 0 cleanly!
   - Fix ANY test failure or regression until **100% of `tests/` pass with 0 failures**!
7. **Write Final Deliverables & `DONE.json`:**
   - Write `{code_dir}\SEO_BLITZ_EXECUTIVE_SUMMARY.md` AND copy it to `c:\P\CosplayDad3D\_local_blitz_staging\seo_final_handoff\SEO_BLITZ_EXECUTIVE_SUMMARY.md` with exact scoreboard of Sprints 01–07, exact files modified/created, exact `pytest` counts, and Kevin's crisp 3-step launch checklist (1. `firebase deploy --only hosting`, 2. 3-min Google Search Console sitemap submit, 3. hand Cooper the Rescue Sheet + Pinterest Pack).
   - Call `circuit_breaker.record_round(...)` + `circuit_breaker.write_done(Path(r"{scratch_dir}"), "seo_sprint_07_integrate", status="STOP_CONVERGED", ...)`!
""",
}

ALL_SPECS = WAVE_A_SPECS + [INTEGRATION_SPEC]


def _api_call(method: str, payload: Dict[str, Any]) -> Tuple[int, Any]:
    addr = os.environ["ANTIGRAVITY_LS_ADDRESS"]
    csrf = os.environ["ANTIGRAVITY_CSRF_TOKEN"]
    req = urllib.request.Request(
        f"http://{addr}/product.v1.ConversationService/{method}",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": csrf,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return 200, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="ignore")
    except Exception as exc:
        return 599, str(exc)


def _spec_by_id(sid: str) -> Dict[str, Any]:
    for s in ALL_SPECS:
        if s["id"] == sid:
            return s
    raise KeyError(sid)


def _model_chain_for(spec: Dict[str, Any], state: Dict[str, Any]) -> List[str]:
    if spec["pool"] == "claude":
        if state.get("claude_quota_exhausted"):
            return ["gemini-4-neon-xhigh", "gemini-4-carbon-high"]
        return list(CLAUDE_CHAIN)
    return list(GEMINI_CHAIN)


def _sub_tokens(text: str, spec: Dict[str, Any]) -> str:
    return (
        text.replace("{code_dir}", spec["code_dir"])
        .replace("{scratch_dir}", spec["scratch_dir"])
        .replace("{sprint_id}", spec["id"])
    )


def _build_prompt(spec: Dict[str, Any], *, is_resume: bool = False, resume_note: str = "") -> str:
    if spec["wave"] == "A":
        rules = _sub_tokens(SHARED_RULES_WAVE_A, spec)
        mission = _sub_tokens(spec["mission"], spec)
        header = (
            f"You are an autonomous Principal Engineer executing `{spec['id']}` for the `@CosplayDad3D` + `GrimDad` SEO Building Sprint.\n"
            f"Work thoroughly, run real tests and benchmarks, iterate autonomously, DO NOT ask questions, and DO NOT STOP until "
            f"`circuit_breaker.py` returns a `STOP_*` verdict and you have written `{spec['scratch_dir']}\\DONE.json`.\n"
        )
        body = f"{header}\n{rules}\n\n{mission}\n"
    else:
        mission = _sub_tokens(spec["mission"], spec)
        body = (
            f"You are the autonomous Sequential Single-Writer Integration Engineer executing `{spec['id']}`.\n"
            f"Initialize circuit breaker: `python labs/active/sprint_supervisor/circuit_breaker.py init --dir \"{spec['scratch_dir']}\" --id \"{spec['id']}\" --target 95 --max-rounds 4 --max-hours 1.5`\n"
            f"DO NOT ask questions. Execute cleanly until full repo pytest is 100% green and `{spec['scratch_dir']}\\DONE.json` is written.\n\n"
            f"{mission}\n"
        )

    if is_resume:
        body = (
            f"=== RESUME FROM CHECKPOINT ({resume_note}) ===\n"
            f"A previous conversation paused/swapped models before writing DONE.json. FIRST inspect `{spec['code_dir']}`, "
            f"`{spec['scratch_dir']}\\ledger.jsonl`, and `{spec['scratch_dir']}\\champion.json`, then continue seamlessly "
            f"without discarding existing progress!\n\n" + body
        )
    return body


def _load_state() -> Dict[str, Any]:
    SUPERVISOR_DIR.mkdir(parents=True, exist_ok=True)
    if STATE_PATH.is_file():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    sprints: Dict[str, Dict[str, Any]] = {}
    for spec in ALL_SPECS:
        chain = CLAUDE_CHAIN if spec["pool"] == "claude" else GEMINI_CHAIN
        sprints[spec["id"]] = {
            "id": spec["id"],
            "title": spec["title"],
            "wave": spec["wave"],
            "lane": spec["lane"],
            "pool": spec["pool"],
            "code_dir": spec["code_dir"],
            "scratch_dir": spec["scratch_dir"],
            "status": "QUEUED",
            "model_idx": 0,
            "current_model": chain[0],
            "conversation_id": None,
            "history": [],
            "started_at": None,
            "finished_at": None,
            "swap_count": 0,
            "last_verdict": None,
            "best_score": 0.0,
        }
    state = {
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "max_total_active": MAX_TOTAL_ACTIVE,
        "max_gpu_active": MAX_GPU_ACTIVE,
        "claude_quota_exhausted": False,
        "claude_fail_events": 0,
        "integration_triggered": False,
        "sprints": sprints,
    }
    _save_state(state)
    return state


def _save_state(state: Dict[str, Any]) -> None:
    SUPERVISOR_DIR.mkdir(parents=True, exist_ok=True)
    state["updated_at"] = dt.datetime.now().isoformat(timespec="seconds")
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def _transcript_path(cid: Optional[str]) -> Optional[Path]:
    if not cid:
        return None
    p = BRAIN_ROOT / str(cid) / ".system_generated" / "logs" / "transcript.jsonl"
    return p if p.is_file() else None


def _inspect_transcript(cid: Optional[str]) -> Dict[str, Any]:
    tp = _transcript_path(cid)
    if tp is None:
        return {
            "exists": False,
            "has_running_task": False,
            "awaiting_model_reply": False,
            "active_tasks": [],
            "age_min": 999.0,
            "last_error": "",
            "quota_error": False,
        }
    age_min = max(0.0, (dt.datetime.now().timestamp() - tp.stat().st_mtime) / 60.0)
    active_tasks: set[str] = set()
    last_error = ""
    quota_error = False
    re_start = re.compile(r"task id:\s*([a-f0-9-]+/task-\d+)", re.IGNORECASE)
    re_end = re.compile(
        r'Task id ["\']?([a-f0-9-]+/task-\d+)["\']?\s+(?:finished|exited|killed|failed|cancelled)',
        re.IGNORECASE,
    )
    last_type = ""
    last_source = ""
    try:
        for ln in tp.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
            except Exception:
                continue
            last_type = str(obj.get("type") or "")
            last_source = str(obj.get("source") or "")
            content = str(obj.get("content") or "")
            if obj.get("status") == "RUNNING":
                for m in re_start.finditer(content):
                    active_tasks.add(m.group(1))
            for m in re_end.finditer(content):
                active_tasks.discard(m.group(1))
            if obj.get("status") == "ERROR":
                last_error = str(content or obj.get("error") or "")[:240]
                low_err = last_error.lower()
                if any(k in low_err for k in ("quota", "rate limit", "capacity", "exhausted", "429", "resource_exhausted")):
                    quota_error = True
    except Exception:
        pass
    awaiting_model_reply = last_type in ("USER_INPUT", "SYSTEM_MESSAGE") or last_source in ("USER_EXPLICIT", "SYSTEM")
    return {
        "exists": True,
        "has_running_task": len(active_tasks) > 0,
        "awaiting_model_reply": awaiting_model_reply,
        "active_tasks": sorted(active_tasks),
        "age_min": age_min,
        "last_error": last_error,
        "quota_error": quota_error,
    }


def _last_activity_age_min(
    scratch_dir: Path,
    fallback_iso: Optional[str],
    code_dir: Optional[Path] = None,
    cid: Optional[str] = None,
) -> float:
    mtimes: List[float] = []
    if scratch_dir.is_dir():
        for name in ("heartbeat.json", "ledger.jsonl", "champion.json", "DONE.json"):
            p = scratch_dir / name
            if p.is_file():
                mtimes.append(p.stat().st_mtime)
    if code_dir is not None and code_dir.is_dir():
        for p in code_dir.rglob("*.py"):
            if "__pycache__" not in p.parts:
                mtimes.append(p.stat().st_mtime)
    tp = _transcript_path(cid)
    if tp is not None:
        mtimes.append(tp.stat().st_mtime)
    if mtimes:
        return max(0.0, (dt.datetime.now().timestamp() - max(mtimes)) / 60.0)
    if fallback_iso:
        try:
            t0 = dt.datetime.fromisoformat(fallback_iso)
            return max(0.0, (dt.datetime.now() - t0).total_seconds() / 60.0)
        except Exception:
            pass
    return 0.0


def _launch_sprint(
    state: Dict[str, Any],
    sid: str,
    *,
    is_resume: bool = False,
    resume_note: str = "",
) -> Dict[str, Any]:
    spec = _spec_by_id(sid)
    st = state["sprints"][sid]
    chain = _model_chain_for(spec, state)
    proj = os.environ.get("ANTIGRAVITY_PROJECT_ID", "")

    Path(spec["code_dir"]).mkdir(parents=True, exist_ok=True)
    Path(spec["scratch_dir"]).mkdir(parents=True, exist_ok=True)
    cfg = CIRCUIT_CFG_WAVE_A if spec["wave"] == "A" else CIRCUIT_CFG_INTEGRATE
    cb.init_sprint(Path(spec["scratch_dir"]), sid, cfg)

    prompt = _build_prompt(spec, is_resume=is_resume, resume_note=resume_note)
    start_idx = min(st["model_idx"], len(chain) - 1)
    if state.get("claude_quota_exhausted") and chain[start_idx].startswith("claude-"):
        # Jump straight to Gemini Neon XHigh when Claude pool is exhausted
        for i, m in enumerate(chain):
            if m == "gemini-4-neon-xhigh":
                start_idx = i
                break

    last_err = ""
    for idx in range(start_idx, len(chain)):
        model_id = chain[idx]
        title = spec["title"] if not is_resume else f"{spec['title']} [Resume #{st['swap_count']} via {model_id}]"
        code, res = _api_call(
            "CreateConversation",
            {
                "projectId": proj,
                "title": title,
                "model": model_id,
                "tags": ["cosplaydad3d-seo-sprint", sid, spec["lane"], f"wave-{spec['wave']}"],
                "prompt": [{"text": prompt}],
            },
        )
        if code == 200 and isinstance(res, dict) and res.get("conversation", {}).get("id"):
            cid = res["conversation"]["id"]
            now_iso = dt.datetime.now().isoformat(timespec="seconds")
            st["status"] = "RUNNING"
            st["model_idx"] = idx
            st["current_model"] = model_id
            st["conversation_id"] = cid
            if not st["started_at"]:
                st["started_at"] = now_iso
            st["last_launch_at"] = now_iso
            st["history"].append(
                {
                    "event": "resume" if is_resume else "start",
                    "at": now_iso,
                    "model": model_id,
                    "conversation_id": cid,
                    "note": resume_note,
                }
            )
            _save_state(state)
            return {"ok": True, "sprint_id": sid, "model": model_id, "conversation_id": cid}
        last_err = f"model={model_id} code={code} res={str(res)[:200]}"
        if model_id.startswith("claude-"):
            state["claude_fail_events"] = int(state.get("claude_fail_events", 0)) + 1
            if state["claude_fail_events"] >= 2:
                state["claude_quota_exhausted"] = True
    st["status"] = "FAILED_LAUNCH"
    st["history"].append({"event": "launch_failed", "at": dt.datetime.now().isoformat(timespec="seconds"), "error": last_err})
    return {"ok": False, "sprint_id": sid, "error": last_err}


def tick(dry_run: bool = False) -> Dict[str, Any]:
    state = _load_state()
    events: List[Dict[str, Any]] = []
    now = dt.datetime.now()

    # 1. Inspect every RUNNING sprint (both Wave A and Wave B)
    for sid, st in state["sprints"].items():
        if st["status"] != "RUNNING":
            continue
        scratch = Path(st["scratch_dir"])
        done_p = scratch / "DONE.json"
        ev = cb.evaluate(scratch)
        st["last_verdict"] = ev["verdict"]
        st["best_score"] = ev["best_score"]

        # Case A: Clean DONE.json written
        if done_p.is_file():
            done_data = json.loads(done_p.read_text(encoding="utf-8", errors="ignore"))
            st["status"] = "DONE"
            st["finished_at"] = done_data.get("finished_at") or now.isoformat(timespec="seconds")
            st["done_status"] = done_data.get("status")
            st["best_score"] = float(done_data.get("best_score", ev["best_score"]))
            events.append({"event": "completed", "sprint_id": sid, "status": st["done_status"], "best_score": st["best_score"]})
            continue

        # Poll ConversationService runState
        run_state = "UNKNOWN"
        cid = st.get("conversation_id")
        if cid:
            code, res = _api_call("GetConversation", {"conversationId": cid})
            if code == 200 and isinstance(res, dict):
                run_state = str(res.get("state", {}).get("runState") or "UNKNOWN")

        started_dt = dt.datetime.fromisoformat(st["started_at"]) if st.get("started_at") else now
        elapsed_h = (now - started_dt).total_seconds() / 3600.0
        max_h = float(ev["config"].get("max_wall_hours", 1.5)) + HARD_WALL_GRACE_HOURS
        tx_info = _inspect_transcript(cid)
        idle_age_min = _last_activity_age_min(
            scratch,
            st.get("last_launch_at") or st.get("started_at"),
            code_dir=Path(st["code_dir"]),
            cid=cid,
        )

        # Case B: Circuit breaker already says STOP_* and conversation went idle
        if ev["should_stop"] and ((run_state == "RUN_STATE_IDLE" and not tx_info["has_running_task"]) or elapsed_h >= max_h):
            cb.write_done(
                scratch,
                sid,
                ev["verdict"],
                f"Supervisor auto-finalized after circuit breaker verdict {ev['verdict']}: {ev['reason']}",
            )
            st["status"] = "DONE"
            st["finished_at"] = now.isoformat(timespec="seconds")
            st["done_status"] = ev["verdict"]
            events.append({"event": "auto_finalized_stop", "sprint_id": sid, "verdict": ev["verdict"], "best_score": ev["best_score"]})
            continue

        # Case C: Wall-clock cap exceeded
        if elapsed_h >= max_h:
            cb.write_done(
                scratch,
                sid,
                "STOP_SUPERVISOR_TIMEOUT",
                f"Supervisor wall-clock cap ({elapsed_h:.2f}h >= {max_h:.2f}h). Champion preserved at S={ev['best_score']:.2f}.",
            )
            st["status"] = "DONE"
            st["finished_at"] = now.isoformat(timespec="seconds")
            st["done_status"] = "STOP_SUPERVISOR_TIMEOUT"
            events.append({"event": "supervisor_timeout", "sprint_id": sid, "elapsed_h": round(elapsed_h, 2), "best_score": ev["best_score"]})
            continue

        # Case D: Unexpected IDLE / quota hit -> swap to next model (fast-path Claude -> Gemini Neon XHigh!)
        launch_age_min = _last_activity_age_min(Path("__nonexistent__"), st.get("last_launch_at"))
        is_quota_drop = bool(tx_info.get("quota_error")) and run_state == "RUN_STATE_IDLE" and launch_age_min >= 1.0
        is_unexpected_idle = (
            run_state == "RUN_STATE_IDLE"
            and (not tx_info["has_running_task"] or tx_info.get("awaiting_model_reply", False))
            and launch_age_min >= IDLE_SWAP_MINUTES
            and idle_age_min >= IDLE_SWAP_MINUTES
        )
        is_stalled = (idle_age_min >= STALL_MINUTES and launch_age_min >= STALL_MINUTES)

        if is_quota_drop or is_unexpected_idle or is_stalled:
            spec = _spec_by_id(sid)
            prev_model = st["current_model"]
            if prev_model.startswith("claude-"):
                state["claude_fail_events"] = int(state.get("claude_fail_events", 0)) + 1
                if state["claude_fail_events"] >= 2 or is_quota_drop:
                    state["claude_quota_exhausted"] = True

            chain = _model_chain_for(spec, state)
            if st["swap_count"] < MAX_MODEL_SWAPS_PER_SPRINT:
                st["swap_count"] += 1
                if state.get("claude_quota_exhausted") and "gemini-4-neon-xhigh" in chain and prev_model.startswith("claude-"):
                    next_idx = chain.index("gemini-4-neon-xhigh")
                else:
                    next_idx = (st["model_idx"] + 1) % len(chain)
                st["model_idx"] = next_idx
                reason = (
                    f"runState={run_state}, idle_age={idle_age_min:.1f}m, quota_drop={is_quota_drop}, "
                    f"swapped {prev_model} -> {chain[next_idx]}"
                )
                if not dry_run:
                    lres = _launch_sprint(state, sid, is_resume=True, resume_note=reason)
                    events.append({"event": "model_swap_resume", "sprint_id": sid, "reason": reason, "launch": lres})
                else:
                    events.append({"event": "would_swap", "sprint_id": sid, "reason": reason})
            else:
                cb.write_done(
                    scratch,
                    sid,
                    "STOP_MAX_SWAPS_EXCEEDED",
                    f"Exhausted {MAX_MODEL_SWAPS_PER_SPRINT} model swaps. Preserved champion S={ev['best_score']:.2f}.",
                )
                st["status"] = "DONE"
                st["finished_at"] = now.isoformat(timespec="seconds")
                st["done_status"] = "STOP_MAX_SWAPS_EXCEEDED"
                events.append({"event": "max_swaps_done", "sprint_id": sid, "best_score": ev["best_score"]})

    # 2. Refill freed Wave-A rolling slots (total <= 4, GPU <= 1)
    wave_a_ids = [s["id"] for s in WAVE_A_SPECS]
    active_a = [state["sprints"][sid] for sid in wave_a_ids if state["sprints"][sid]["status"] == "RUNNING"]
    active_gpu = sum(1 for st in active_a if st["lane"] == "gpu")
    queued_a = [sid for sid in wave_a_ids if state["sprints"][sid]["status"] == "QUEUED"]

    while len(active_a) < MAX_TOTAL_ACTIVE and queued_a:
        picked = None
        for qid in queued_a:
            lane = state["sprints"][qid]["lane"]
            if lane == "gpu" and active_gpu >= MAX_GPU_ACTIVE:
                continue
            picked = qid
            break
        if picked is None:
            break
        queued_a.remove(picked)
        if not dry_run:
            lres = _launch_sprint(state, picked, is_resume=False)
            events.append({"event": "launched_wave_a", **lres})
            if lres.get("ok"):
                st = state["sprints"][picked]
                active_a.append(st)
                if st["lane"] == "gpu":
                    active_gpu += 1
        else:
            events.append({"event": "would_launch_wave_a", "sprint_id": picked})
            break

    # 3. Auto-trigger Wave B (Sequential Single-Writer Integration) once ALL 6 Wave-A sprints are DONE!
    wave_a_all_done = all(state["sprints"][sid]["status"] in ("DONE", "FAILED_LAUNCH") for sid in wave_a_ids)
    int_id = INTEGRATION_SPEC["id"]
    int_st = state["sprints"][int_id]
    if wave_a_all_done and int_st["status"] == "QUEUED":
        if not dry_run:
            lres = _launch_sprint(state, int_id, is_resume=False)
            state["integration_triggered"] = True
            events.append({"event": "launched_wave_b_integration", **lres})
        else:
            events.append({"event": "would_launch_wave_b_integration", "sprint_id": int_id})

    all_done = all(st["status"] in ("DONE", "FAILED_LAUNCH") for st in state["sprints"].values())
    _save_state(state)

    return {
        "updated_at": state["updated_at"],
        "claude_quota_exhausted": state.get("claude_quota_exhausted", False),
        "wave_a_done": sum(1 for sid in wave_a_ids if state["sprints"][sid]["status"] == "DONE"),
        "wave_a_total": len(wave_a_ids),
        "active_total": sum(1 for st in state["sprints"].values() if st["status"] == "RUNNING"),
        "integration_status": int_st["status"],
        "all_done": all_done,
        "events": events,
        "board": [
            {
                "id": st["id"],
                "wave": st["wave"],
                "lane": st["lane"],
                "status": st["status"],
                "model": st["current_model"],
                "best_score": st["best_score"],
                "verdict": st["last_verdict"],
                "swaps": st["swap_count"],
                "cid": (st["conversation_id"] or "")[:8],
            }
            for st in state["sprints"].values()
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="CosplayDad3D Rolling SEO Sprint Dispatcher")
    ap.add_argument("cmd", choices=["tick", "status", "scaffold", "force-gemini"])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.cmd == "scaffold":
        for spec in ALL_SPECS:
            d = Path(spec["code_dir"])
            d.mkdir(parents=True, exist_ok=True)
            init_f = d / "__init__.py"
            if not init_f.exists():
                init_f.write_text(f'"""Isolated SEO sprint sandbox: {spec["id"]}."""\n', encoding="utf-8")
        print(json.dumps({"scaffolded": [s["id"] for s in ALL_SPECS]}, indent=2))
        return 0

    if args.cmd == "force-gemini":
        st = _load_state()
        st["claude_quota_exhausted"] = True
        _save_state(st)
        print(json.dumps({"claude_quota_exhausted": True}))
        return 0

    if args.cmd == "status":
        st = _load_state()
        print(json.dumps(st, indent=2))
        return 0

    res = tick(dry_run=args.dry_run)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
