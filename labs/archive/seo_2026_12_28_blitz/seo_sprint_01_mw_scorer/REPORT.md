# seo_sprint_01_mw_scorer — MakerWorld Search-First SEO Scorer + `cd3d audit --v2` Plugin

**Verdict:** `STOP_CONVERGED` after R1. Peak champion: **S = 100.0** (R1). Target was 92.
**Tests:** `pytest labs/active/seo_sprint_01_mw_scorer -v` gives **172 passed, 0 failed**.
**Drive:** 100% read-only. 63 Drive files were stat-snapshotted before and after the live sweep: `drive_unchanged=True`.

## Files (all in `labs/active/seo_sprint_01_mw_scorer/`)

| File | Role |
| :--- | :--- |
| `mw_seo_engine.py` | Core engine: `score_title`, `suggest_title_rewrite`, `score_tags`, `suggest_tags`, `score_description`, `score_profile_and_collection`, `score_listing_seo` -> `SeoAuditResult`. Pure Python. No network, no writes. |
| `seo_audit_plugin.py` | Drop-in `run_seo_checks_v2(report, *, title, tags, description, is_grimdad, has_a1_mini_profile, is_ip_safe_line, package_name)`, plus a read-only `run_seo_checks_from_package(report, pkg_dir)` (parses `MODEL_LISTING.md` and sniffs for an A1 Mini `.3mf`). |
| `seo_fixtures.py` | 39 hand-written adversarial fixtures, 70 generated ones (every spec codename, 6 unseen CamelCase names, every academic word, GrimDad IP titles, every feature hook, tag edge cases), 7 gold winners, 16 clean controls. |
| `benchmark_mw_seo.py` | Composite S. Runs the live catalog sweep (read-only) and writes only to staging (`_safe_out` guard). |
| `test_mw_seo_engine.py` | 172 tests. |
| `run_round.py` | Runs pytest + benchmark, then `circuit_breaker.record_round`. |

## Architecture

- **Title analyzer.** Hard `<=50` FAIL. A searchable noun must appear in the first 28 chars (~330-word object/subject lexicon). If the title opens with a feature hook like `Print-in-Place` or `No-AMS`, the window extends by the hook's length. Invented codenames are caught two ways: a known list (case-insensitive, includes `Citadel-Vault`) and generic CamelCase detection with a brand allowlist (EmberCore, GrimDad, CyberBrick, OpenSCAD...). A codename only counts as "leading" if it sits in the first 20 chars with no strong noun before it. Weak nouns like kit, stand or holder don't count. Academic lead words are flagged the same way. Also checked: the GrimDad formula (brand LAST, `| GrimDad` not `by GrimDad`, a scale/size signal), leaked internal `MW_xx` codes, filler leads, shouting. IP uses `TERRAIN_IP_REDLIST` on IP-safe/GrimDad lines (FAIL) and `BANNED_IP_TOKENS` elsewhere (WARN). The Nora firewall uses `COSPLAYDAD_FORBIDDEN_NORA_LEAKS` plus `VC_\d+`, `velvet caliper`, `cults 3d` and `accessories.html`. All red-lists are imported read-only from `cosplaydad.publishing`.
- **Smart rewrite.** Cleans the title, strips the GrimDad brand and IP tokens, and drops codenames/academic words that come before the noun. It then builds variants (original order, noun phrase moved to the front, plus a hook only when the title/tags/description already supports it). Each variant is re-scored. The winner is the highest score, with ties going to the variant most similar to the original. A rewrite that hard-FAILs or would be worse than the original is never returned. Only immediately repeated words are deduplicated, so phrase-level repeats like "Book Holder" survive (R1 fix).
- **10-tag rubric.** Count: FAIL if more than 10 or fewer than 8, WARN for 8-9. Each tag gets a primary slot and can earn up to 2 slot credits: core, mid-tier niche, feature filter, buyer intent, brand. A brand tag is required only for GrimDad (`grimdad`) and EmberCore (`embercore`). The engine never suggests `cosplaydad3d`, because `reality_audit.BRAND_WASTE_TAGS` treats it as brand waste. Near-duplicate clustering (union-find) catches order swaps, plurals, strict stem subsets (`fidget` < `fidget toy`) and weak-modifier pairs (`wearable mask` + `theatrical mask`). Distinct long-tail phrases like `28mm terrain` / `32mm terrain` are deliberately not merged. Also flagged: waste tags, unspaced compounds (`printinplace`), head-noun saturation. `suggest_tags` only adds feature tags backed by evidence in the copy or the A1 Mini profile.
- **Description, profile and collection.** Checks the first 250 chars for the object noun and a spec/hook, the GrimDad boilerplate, the GrimDad Tabletop collection link, external marketplace links, a personal first name, IP and Nora leaks, and A1 Mini profile presence (WARN).
- **Listing score** weights title 45%, tags 30%, description 15%, profile 10%, re-normalized when an input is unknown. Any hard-fail caps the score at 59.

### FAIL vs WARN contract (0 false-positive FAILs on gold)
FAIL is reserved for: `seo_title_length`, `seo_title_missing`, `seo_tags_count`, `seo_tags_grimdad_missing`, `seo_nora_leak`, `seo_ip_banned`, `seo_tags_ip`, `seo_desc_ip`. Everything else is WARN, and each clean component adds one PASS row. `test_plugin_fail_set_is_restricted` checks this across all 116 fixtures.

## Score trajectory

| Round | S | Decision | Notes |
| :--- | ---: | :--- | :--- |
| (pre-R0 calibration, not recorded) | ~89.5 | — | The first lenient benchmark saturated at 99.5, so I hardened it before recording: generated fixtures, clean-control specificity multiplier, 10-point margin separation, a 3 ms runtime budget and a no-invented-features rewrite check. The hardened benchmark exposed 4 real bugs: case-sensitive PIP regex, `christmas` stemmed to `christma`, `Mini` shielding codenames, and no hook-lead window. All fixed before R0. |
| R0 | 99.207 | KEEP | 170/170 tests. Only gap: runtime 5.5 ms/listing (over the 3 ms budget). |
| R1 | 100.000 | KEEP | Precompiled longest-first red-list alternation + LRU caches, now **1.0 ms/listing**. Fixed the rewrite dedupe bug that deleted "Book" from "Book Holder Stand". 172/172 tests. Then `STOP_CONVERGED`. |

**Why stopped:** the circuit breaker returned `STOP_CONVERGED`: best 100 ≥ 92 and the last gain was +0.79, under the 2.0 threshold.

## Live catalog sweep (read-only)
- **64** unique live models: the union of `live_makerworld_links.json`, the published entries in `catalog_master.json`, and LIVE rows in `MakerWorld_Publish_Log.md`, de-duplicated by MakerWorld model ID. The brief said 65; all three sources agree on 64 right now.
- 0 live titles hard-FAIL. Gold vs weak AUC = 1.0, margin separation (≥10 pts) = 100%, rewrite validity = 5/5.
- Biggest search-first gains (live title, then suggested rewrite):
  - `HelixLock 12-Fin Star Passthrough Fidget Spinner` (62) → `12-Fin Star Passthrough Fidget Spinner` (100)
  - `FlexiWave Squishy Accordion Torus Fidget (No TPU)` (65) → `Squishy Accordion Torus Fidget (No TPU)`
  - `HexaLotus 6-Layer Two-Way Spiral Cone Fidget` (80) → `6-Layer Two-Way Spiral Cone Fidget`
  - `Triple Counter-Vortex Spire - 3-Stage Fidget Cone` (82) → `3-Stage Fidget Cone - Triple Counter-Vortex Spire`
  - `Supine Baby Book Dragon - 4-Paw Book Holder Stand` (85) → `Baby Book Dragon - 4-Paw Book Holder Stand`
  - `Display Plinths & Flight Stands | GrimDad` (90): WARN `seo_grimdad_scale` (no scale/size signal)
- Listing-level scores use `MODEL_LISTING.md` draft tags. Many drafts carry 11-15 tags because MakerWorld trims to 10 at upload, so treat those scores as advisory. Title scores reflect the exact live title.
- Outputs: `_local_blitz_staging/seo_sprint_01_mw_scorer/live_65_seo_scores.json`, `live_65_seo_report.md`, `benchmark_results.json`.

## Integration map for `seo_sprint_07_integrate` (single writer)
1. Copy `mw_seo_engine.py` to `cosplaydad/publishing/mw_seo_engine.py`.
2. Copy `seo_audit_plugin.py` to `cosplaydad/publishing/mw_seo_plugin.py`. Its relative import `.mw_seo_engine` already works inside a package. The flat-import fallback only matters in the lab.
3. In `cosplaydad/publishing/audit_rules_v2.py`, add one call at the end of `_check_docx_and_bom_suite(...)` or in the v2 orchestrator after it:
   ```python
   from cosplaydad.publishing.mw_seo_plugin import run_seo_checks_v2
   run_seo_checks_v2(report, title=titles[0] if titles else "", tags=tags or None,
                     description=docx_text[:4000], is_grimdad=is_mw5xx,
                     has_a1_mini_profile=None, is_ip_safe_line=is_mw5xx,
                     package_name=pkg_dir.name)
   ```
   Or use `run_seo_checks_from_package(report, pkg_dir)`, which is fully self-contained. The plugin only touches `report.add(...)` and `report.metrics["seo"]`, so nothing breaks. Its status values are already `PASS`/`WARN`/`FAIL`, and `to_legacy_report()` maps WARN to PASS with a `[WARN]` note.
4. Move the tests to `tests/test_mw_seo_engine.py` and change the imports to `cosplaydad.publishing.mw_seo_engine` / `mw_seo_plugin`. Keep `seo_fixtures.py` next to them as `tests/fixtures_mw_seo.py`.
5. Optional CLI: `cd3d seo "<title>" --tags ... --grimdad` can wrap `mw_seo_engine._cli`.
6. Overlap to watch: `audit_rules_v2` already FAILs `docx_title_rules` (GrimDad suffix) and `docx_tags_10`. The SEO plugin adds new `seo_*` rows and never duplicates those FAILs, because GrimDad formula issues are WARN here.

## Guardrails honoured
Exclusive never mentioned or flipped. Zero VelvetCaliper / `VC_` / accessories references in outputs; those strings exist only as detector patterns and fixtures. No personal name anywhere in output (it's a detector rule). GrimDad formula and IP red-lists enforced. No edits to `cosplaydad/`, `pwa_public/`, `scripts/`, `tests/` or Drive. The `pwa_public/catalog.json` / `links.html` diffs in git date from 12:27 AM, before this sprint started at 7:41 AM, so they aren't mine. No git or firebase commands were run.
