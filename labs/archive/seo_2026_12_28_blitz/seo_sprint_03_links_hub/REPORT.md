# seo_sprint_03_links_hub: REPORT

**Verdict:** `STOP_CONVERGED` after R1 (peak S = **100.0**, floor PASS, 47/47 pytest green).
**Champion files:** `labs/active/seo_sprint_03_links_hub/{links_hub_seo.py, url_stamper_dropin.py, benchmark_links_hub.py, test_links_hub_seo.py, conftest.py, pytest.ini, fixtures/live_sources_snapshot.json}` (they match the copies in `_local_blitz_staging/seo_sprint_03_links_hub/champion/` byte for byte).

## 1. Architecture

| Module | Role |
| :--- | :--- |
| `links_hub_seo.py` | Core compiler. Reads `live_makerworld_links.json` and `catalog_master.json` from Drive (read-only), with a hermetic `fixtures/` snapshot as fallback. Contains: the **deterministic 8-Collection classifier** `classify_model_for_hub()` (an ordered regex rule cascade over title, folder key, code and series band, plus the `MW_5xx` GrimDad code band and a PRIVATE/firewall pre-gate); `build_public_models()` (registry = URL truth, catalog = status truth); `render_links_hub_html()` (semantic SEO page); the drop-in hooks `upgrade_existing_links_html()` / `card_meta_from_specs()`; validators `validate_html5()` / `validate_jsonld()`; and the GSC kit (`generate_gsc_checklist`, `gsc_html_verification_file`, `write_gsc_html_verification_file`, `inject_gsc_verification_meta`, `render_sitemap_preview`, `render_robots_preview`). |
| `url_stamper_dropin.py` | Anchored, idempotent string patch for `cosplaydad/publishing/url_stamper.py`. It raises `PatchAnchorError` if upstream drifts. Writes `url_stamper_integration.diff` and a sandbox-patched module, which the tests import and **run end to end** against temp dirs. |
| `benchmark_links_hub.py` | Objective scorer S = 35A + 25B + 20C + 20D. Uses an independent hand-audited ground-truth table for all 64 public models plus 3 adversarial rows (legacy pool plug, a VelvetCaliper `VC_` pack, and the `MW_71` 99_PRIVATE gift). Runs pytest, then calls `circuit_breaker.record_round`. |
| `test_links_hub_seo.py` | 47 tests covering spot checks, full ground truth, leaks, HTML5/JSON-LD, the link graph, legacy upgrade idempotency, the patched-stamper E2E, and the GSC kit. |

### Page features (`preview_links.html`)
- Keeps the existing dark mobile-first look. Adds a sticky quick-jump pill bar (`All`, `GrimDad Tabletop`, `Cosplay Armor`, `EmberCore LED`, `Masks`, `Shelf Sitters`, `Functional`, `Fidgets`) and a Direct Web Exclusives strip (`/rina/`, `/caitlyn/`, `/rei/`, `/asuka/`, `/`).
- Uses semantic `<header>`, `<nav>` x2, `<main id="all">` and `<section id="cat-..."><h2>` blocks. A `Start Here - Best Of` featured section (14 pins) sits on top of the 7 primary sections. Each section has a count badge and links to its approved MakerWorld collection URL.
- Head tags: meta description (148 chars), canonical `https://cosplaydad3d.web.app/links.html`, robots, OG and Twitter Card, theme-color, manifest and icons, and a `google-site-verification` slot.
- JSON-LD `@graph`: Organization (sameAs MakerWorld), WebSite, CollectionPage (mainEntity → ItemList), an ItemList of all 64 models (CreativeWork items with descriptions), an ItemList of direct-web exclusives, and an ItemList of the 8 collections.
- `/analytics.js` appears exactly once. Every card keeps `<a class="btn" data-model="...">`, so both `url_stamper` regexes and click telemetry keep working.
- Firewalls: no VelvetCaliper / `VC_` / `accessories.html`, no private pool plug, no personal name, and no `BANNED_IP_TOKENS` / `TERRAIN_IP_REDLIST` hits. The page and all JSON-LD are scanned for these.

### Classification result (64 public; legacy pool plug excluded)
GrimDad Tabletop 5 · Cosplay Armor & Bracers 14 · EmberCore & Lanterns 4 · Masks & Headsets 7 · Shelf Sitters & Book Nooks 17 · Functional & Gifts 12 · Fidgets 5. Fixed bugs: `MW_265` → Functional & Gifts / "Functional & Home Decor"; `MW_93` → Shelf Sitters / "Bookshelf Edge Sitter".

> [!NOTE] One judgment call could not be verified live (the browser was unavailable this session). MakerWorld lists Armor = 15 and Functional = 12 *including* the private pool plug. Our hub has Armor 14 / Functional 12 public, so exactly one model Cooper filed under Armor sits under Functional here. Our best guess is `MW_70` Studio Prop/Weapon Cradle, which we keep in Functional because it is a display stand, not wearable armor. Cooper should confirm this from the MakerWorld side. The test `test_collection_counts_match_shared_state_where_verified` locks the combined total at 26.

## 2. Score trajectory

| Round | S | A | B | C | D | Floor | Decision | Change |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :--- |
| R0 | 99.107 | 1.000 | 0.964 | 1.000 | 1.000 | PASS | KEEP | Baseline: classifier + SEO renderer + anchored stamper patch + GSC kit. Only failing check: `card_desc_specific`. 14 cards shared the generic boilerplate "0.16 mm – 0.20 mm • Organic Tree Supports", which is thin duplicate content and factually wrong for coasters, fidgets and gift cards. |
| R1 | 100.0 | 1.000 | 1.000 | 1.000 | 1.000 | PASS | KEEP | Curated, title-grounded card copy (no invented print specs) replaces the generic stamper boilerplate. A title-grounded template covers future models, a dedupe pass guarantees unique copy, and JSON-LD items now carry descriptions. |

Before R0, the benchmark was hardened with a real-file resolver for root-relative links and a thin-content check, so that an easy 100 on the first pass did not count.

## 3. Why stopped
`circuit_breaker` returned `STOP_CONVERGED`: target 92 met (100.0), with a last marginal gain under 2.0 pts after 2 rounds and about 14 minutes.

## 4. Integration map for `seo_sprint_07_integrate` (single writer)

1. **Promote the module:** copy `labs/active/seo_sprint_03_links_hub/links_hub_seo.py` → `cosplaydad/publishing/links_hub_seo.py`. Optionally move `fixtures/live_sources_snapshot.json` → `tests/fixtures/` and update `FIXTURE_SNAPSHOT`.
2. **Patch the stamper:** apply `_local_blitz_staging/seo_sprint_03_links_hub/url_stamper_integration.diff` to `cosplaydad/publishing/url_stamper.py`, or run `build_patched_url_stamper(src)` from `url_stamper_dropin.py` with `PROMOTED_IMPORT`. The patch:
   - imports `card_meta_from_specs`, `load_registry_models` and `upgrade_existing_links_html`;
   - makes `_card_meta_for_specs(specs, kw, folder_name="")` delegate to the classifier, with the call site passing `folder_name=model_dir.name`;
   - adds `_seo_upgrade_hub_html()` to `_mirror_hub_html_to_pwa`, to `update_bio_link_hub_html` (hub write) and to `remove_bio_link_hub_card` (hub write).
3. **Regenerate the live hub once** (after Kevin approves): `upgrade_existing_links_html(<hub html>, registry_models=load_registry_models(<funnel>/live_makerworld_links.json))` → `pwa_public/links.html`. Or copy `preview_links.html`. Ship it in the bundled `firebase deploy --only hosting` that is already waiting on Kevin.
4. **Tests:** port `test_links_hub_seo.py` to `tests/test_links_hub_seo.py` (replace the `benchmark_links_hub` imports with the ground-truth table inline).
5. **GSC:**
   - If sprint 02 does not emit `sitemap.xml` / `robots.txt`, deploy `sitemap_preview.xml` → `pwa_public/sitemap.xml` and `robots_preview.txt` → `pwa_public/robots.txt`.
   - After Kevin downloads the Google file, run `write_gsc_html_verification_file(name, pwa_public/)`.
   - For the meta option: `inject_gsc_verification_meta(index_html, token)` on `pwa_public/index.html`, because Google checks the homepage.
6. **Out-of-fence finding (for sprint 02/07):** `pwa_public/index.html`, `model.html`, `rei/`, `asuka/` and `caitlyn/` footers still show a personal full name ("Engineered by @CosplayDad3D (K... M...)"), which violates the no-personal-name rule. Sprint 03 did not touch these files.

## 5. Staging artifacts (`_local_blitz_staging/seo_sprint_03_links_hub/`)
`preview_links.html`, `GOOGLE_SEARCH_CONSOLE_3MIN_CHECKLIST.md`, `classification_audit.json`, `sitemap_preview.xml`, `robots_preview.txt`, `url_stamper_integration.diff`, `url_stamper_patched_promoted.py.txt`, `url_stamper_patched_sandbox.py`, `benchmark_last.json`, `ledger.jsonl`, `champion.json`, `champion/`, `DONE.json`.
