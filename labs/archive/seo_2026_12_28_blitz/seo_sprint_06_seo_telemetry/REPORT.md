# `seo_sprint_06_seo_telemetry` — Final Engineering Report

**Status:** `STOP_CONVERGED` (Peak Score: **100.0 / 100.0**, Target: `92.0`, Hard Floor Gates: **4/4 PASS**)
**Test Suite:** `117 passed, 0 failed` (`pytest labs/active/seo_sprint_06_seo_telemetry -v`) + `2 passed, 0 failed` (`tests/test_site_analytics.py` read-only regression verification)
**Runtime Performance:** `10,000` Firestore events aggregated in **98.85 ms**; `10,000` referrer/UTM classifications in **97.04 ms**.

---

## 1. Architecture Summary

All deliverables are isolated cleanly inside `labs/active/seo_sprint_06_seo_telemetry/` (zero edits to `cosplaydad/`, `pwa_public/`, `firestore.rules`, or Google Drive):

| File | Purpose |
| :--- | :--- |
| `seo_telemetry.py` | Core Python SEO telemetry, 17-bucket classifier, session-attributed landing-page conversion funnel, firewall/IP-safe UTM URL & campaign kit builder, 1-click Google Search Console CSV/ZIP importer & funnel joiner, `models_catalog.json` query intent clustering, `site_analytics.py` drop-in adapter, deterministic `analytics.js` merger, and CLI/Markdown/JSON report renderers. |
| `analytics_seo_patch.js` | Cookieless, zero-PII JavaScript telemetry helper with **100% 83/83 parity** against Python `classify_traffic_source`, ephemeral `sessionStorage` UTM/landing-path tracking, stale-campaign cross-contamination prevention, PII scrubbing (email/IPv4/long digit strings), whole-token 180-char boundary protection, and dual-mode Firestore payload generation (`v1_compat` exact-10-key AND `v2_extended` bounded optional fields). |
| `firestore_rules_seo_patch.rules` | Drop-in replacement block for `match /cosplaydad_analytics_events/{evtId}` in `firestore.rules` allowing optional bounded zero-PII SEO string fields (`utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `landing_path`, `search_engine`) while keeping all 10 existing fields required for zero-downtime v1+v2 coexistence. |
| `verify_analytics_js.js` | Zero-dependency Node.js verification harness running syntax validation, all 83 classification vectors, zero-cookie / zero-`localStorage`-PII runtime traps, and full `vm` DOM/click E2E simulation of merged `analytics.js` (`v1_compat` & `v2_extended`, `?notrack=1`, bot blocking). |
| `benchmark_seo_telemetry.py` | Objective 4-pillar benchmark harness implementing the exact sprint composite score formula and hard floor gates. |
| `test_seo_telemetry.py` | 117-test pytest suite covering all 83 Python + JS vectors, funnel math, multi-page attribution, VelvetCaliper/IP/PII firewall rules, GSC BOM/UTF-16/ZIP parsing & deduplication, merged `analytics.js` E2E tests, and CLI subprocess checks. |

### Key Architectural Highlights
1. **Live `firestore.rules` Discovery & Zero-Downtime Dual Schema:**
   The live `firestore.rules` enforces `request.resource.data.keys().hasOnly(['day','ts','event','path','target','source','device','vid','sid','is_new'])`. Deploying naive extra top-level keys before updating `firestore.rules` would silently fail with `403 PERMISSION_DENIED`. Our solution supports:
   - **`extendedSchema: false` (`v1_compat`, default-safe):** Emits the exact 10 keys validated against live `firestore.rules`, puts the 17-bucket canonical bucket in `source` (<=64 chars), and packs whole `utm_s`/`utm_m`/`utm_c`/`utm_ct`/`lp` tokens into pageview `target` (<=180 chars without mid-token truncation).
   - **`extendedSchema: true` (`v2_extended`):** Pairs with `firestore_rules_seo_patch.rules` to emit dedicated bounded top-level fields.
   - `seo_telemetry.py` transparently ingests legacy v1, v1-compact, and v2-extended events in the same stream.
2. **17-Bucket Referrer, Mobile-App & UTM Classifier (Python ↔ JS 83/83 Parity):**
   Canonicalizes into `google_web`, `google_images`, `bing`, `duckduckgo`, `yahoo`, `pinterest`, `reddit`, `makerworld`, `yeggi_aggregator`, `stlfinder_aggregator`, `thangs_aggregator`, `youtube`, `instagram`, `facebook`, `tiktok`, `direct`, `other_referral`. Handles international Google/Pinterest TLDs, `images.google.*` / `/imgres` / `tbm=isch` / `udm=2` / `lens.google.com`, Google AMP cache (`cdn.ampproject.org`), mobile link-shim subdomains (`out.reddit.com`, `l.instagram.com`, `l.facebook.com`, `pin.it`, `m.youtube.com`, `m.tiktok.com`), Android app referrers (`android-app://com.google.android.googlequicksearchbox/`, `android-app://com.reddit.frontpage/`, etc.), and in-app browser UAs — while rejecting spoofed hostnames (`notgoogle.com`, `myreddit.example.org`, `fakemakerworld.net`) via strict domain-label matching (fixing the legacy `refHost.includes("google.")` vulnerability).
3. **Strict Delivery vs Conversion Separation & Multi-Page Session Attribution:**
   Reconstructs each session's landing page and acquisition source chronologically so multi-page journeys (e.g., Google Images → `/rei/` → `/` → `click_mw`) credit the true SEO landing page, while keeping Delivery (`unique_visitors`, `sessions`, `pageviews`, GSC `impressions`/`clicks`) visually and structurally separated from Conversion (`direct_3mf_downloads`, `other_file_downloads`, `makerworld_outbound_clicks`, `pdf_guide_opens`, `conversion_rate_pct`) per `CosplayDad3D_Lessons_Learned.md`.
4. **1-Click GSC Import (`Queries.csv`, `Pages.csv`, or `.zip`) & Actionable Funnel Join:**
   Handles UTF-8 BOM, UTF-16, `"4.2%"` CTRs, `"1,240"` counts, `"-"` placeholders, URL canonicalization (`/rei` ↔ `/rei/` ↔ `http://.../?utm_source=...`), impression-weighted average position merging, position-based CTR expectation benchmarking for **"High Impressions / Low CTR"** title-rewrite opportunities, **"High CTR / High Conversion"** winners, conversion leaks, untracked GSC pages, and `models_catalog.json` query intent clustering.
5. **Studio Guardrails Enforced Throughout:**
   `build_tracked_url` and `build_campaign_kit` enforce the VelvetCaliper/Nora firewall, zero personal full names, zero PII (emails/IPv4/long digit strings), and full synchronization with `cosplaydad.publishing.ip_and_seo.BANNED_IP_TOKENS` + `audit_rules_v2.TERRAIN_IP_REDLIST` (including snake_case/kebab-case UTM slug normalization).

---

## 2. Score Trajectory (`R0..R3`)

| Round | Score `S` | Delta | Floor Pass | Decision | Verdict | Key Engineering Changes |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `82.500` | `+82.500` | `True` | `KEEP` | `CONTINUE` | Core 17-bucket Python+JS classifier (83/83 parity), multi-page funnel, firewall-safe UTM builder, GSC CSV parser/merger, Node.js privacy verifier. Fixed AMP cache (`cdn.ampproject.org`) & snake_case IP redlist matching. |
| **R1** | `95.000` | `+12.500` | `True` | `KEEP` | `CONTINUE` | Added 1-click GSC `.zip`/directory importer (`import_gsc_export`), `models_catalog.json` query intent clustering (`cluster_queries_to_models`), `daily_seo` rollups + `utm_content` tracking, multi-channel `build_campaign_kit`, and `site_analytics.py` drop-in adapter (`summarize_seo_analytics`). Pillar 2 reached 25.0/25.0. |
| **R2** | `100.000` | `+5.000` | `True` | `KEEP` | `CONTINUE` | Added `firestore_rules_seo_patch.rules`, deterministic `build_merged_analytics_js` (`v1_compat` + `v2_extended`), full Node.js DOM/click E2E simulation of merged `analytics.js`, and live IP-redlist synchronization tests. All 4 pillars at 100%. |
| **R3** | `100.000` | `0.000` | `True` | `REVERT` (tie @ 100.0) | **`STOP_CONVERGED`** | Production hardening: prevented same-tab stale `utm_content` cross-contamination, enforced whole-token 180-char boundary in v1-compat target encoding, surfaced query intent clusters in CLI & Markdown reports, and verified `tests/test_site_analytics.py` 100% green. |

**Why Stopped:** `circuit_breaker.py` Rule 1 (`STOP_CONVERGED`): target score `92.0` exceeded (`100.0 >= 92.0`) with all 4 hard floor gates passing and marginal gain `< 2.0 pts` after R3 production hardening.

---

## 3. Exact Integration Map for `seo_sprint_07_integrate`

Execute these exact steps during the sequential single-writer integration sprint:

1. **Promote Core Python Module:**
   - Copy `labs/active/seo_sprint_06_seo_telemetry/seo_telemetry.py` → `cosplaydad/ops/seo_telemetry.py`
   - Copy `labs/active/seo_sprint_06_seo_telemetry/test_seo_telemetry.py` → `tests/test_seo_telemetry.py` (update `SPRINT_DIR` import to `from cosplaydad.ops import seo_telemetry as st`, and place `verify_analytics_js.js` under `tests/helpers/` or `scripts/` as appropriate).
2. **Wire `cd3d analytics --seo` into `cosplaydad/ops/site_analytics.py`:**
   - Add CLI flags on the `report` subparser:
     `--seo`, `--gsc-export`, `--gsc-pages`, `--gsc-queries`, `--catalog`, `--format {cli,md,json}`
   - When `--seo` (or any `--gsc-*` flag) is supplied, delegate directly to:
     ```python
     from cosplaydad.ops import seo_telemetry
     combined = seo_telemetry.summarize_seo_analytics(
         events,
         daily_archives=archives,
         gsc_export=args.gsc_export,
         gsc_pages=seo_telemetry.import_gsc_csv(args.gsc_pages, kind="pages") if args.gsc_pages else None,
         gsc_queries=seo_telemetry.import_gsc_csv(args.gsc_queries, kind="queries") if args.gsc_queries else None,
         catalog_path=args.catalog or (REPO_ROOT / "pwa_public" / "models_catalog.json"),
         now_utc=now,
         days=days,
     )
     ```
     and print `seo_telemetry.format_combined_analytics_seo_report(combined, support_snap=support_snap)` (or `format_seo_report_md` / JSON).
3. **Wire `cd3d seo telemetry` into `cosplaydad/cli.py`:**
   - Under `if cmd == "seo":`, route `telemetry` subcommand to `_delegate_module("cosplaydad.ops.seo_telemetry", rest[1:])`.
4. **Upgrade `pwa_public/analytics.js` (Zero-Downtime Rollout):**
   - **Option A (Immediate zero-rule-change deploy):** Run `seo_telemetry.build_merged_analytics_js("pwa_public/analytics.js", "labs/active/seo_sprint_06_seo_telemetry/analytics_seo_patch.js", "pwa_public/analytics.js", extended_schema=False)`. Verify with `node --check pwa_public/analytics.js` and `verify_analytics_js.js --merged-test pwa_public/analytics.js`. Works immediately against existing live `firestore.rules`.
   - **Option B (Full v2 schema deploy):** Replace the `match /cosplaydad_analytics_events/{evtId}` block in `firestore.rules` using `labs/active/seo_sprint_06_seo_telemetry/firestore_rules_seo_patch.rules`, deploy rules (`firebase deploy --only firestore:rules`), then build `pwa_public/analytics.js` with `extended_schema=True` and deploy hosting.
5. **Post-Integration Verification Commands:**
   ```powershell
   pytest tests/test_site_analytics.py tests/test_seo_telemetry.py -v
   node --check pwa_public/analytics.js
   cd3d seo telemetry --help
   cd3d analytics report --seo --days 30
   ```
