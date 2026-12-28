# `seo_sprint_04_catalog_rescue` — Live 65-Model Catalog Audit & Cooper Top-15 SEO Rescue Batch

- **Verdict:** `STOP_CONVERGED` (triggered after `R2` revert; monotonic champion ratchet locked & restored **`R1`**)
- **Peak Champion:** **`R1`** — Composite Score **`S = 99.867 / 100`** (`target = 92.0`, `floor_pass = True`)
  - `live_65_audit_coverage_score`: **1.0000** (`25.000 / 25`)
  - `top15_strict_seo_and_voice_compliance`: **0.9962** (`34.867 / 35`)
  - `winner_protection_accuracy`: **1.0000** (`20.000 / 20`)
  - `keyword_bank_richness_and_docx_quality`: **1.0000** (`20.000 / 20`)
- **Tests:** `pytest labs/active/seo_sprint_04_catalog_rescue -v` -> **`39 passed, 0 failed`** (`3.61s`)
- **Drive Read-Only Guarantee:** `125` Drive files stat-snapshotted before & after execution -> `drive_unchanged = True`, `drive_changed_files = []`.

---

## 1. File Inventory

### Code & Data (`c:\P\CosplayDad3D\labs\active\seo_sprint_04_catalog_rescue\`)
| File | Role |
| :--- | :--- |
| `keyword_bank.json` | Curated 100% IP-safe MakerWorld keyword bank across all 5 strategic lanes (`grimdad_tabletop`, `cosplay_armor_masks`, `embercore_led_props`, `bambu_functional_desk`, `pip_fidgets_decor`), each with `high_volume_cores`, `mid_tier_niche_tags`, `feature_filter_tags`, `buyer_intent_tags`, `banned_jargon_leads`, and `brand_tag`, plus `global_waste_tags`, `unspaced_compound_fixes`, `designer_speak_banned`, and `personal_name_tokens`. |
| `rescue_briefs.json` | Copy layer & positive/contradicting feature-evidence patterns for the Top-15 rescue batch. Every hook is grounded in each model's own `MODEL_LISTING.md` / `00_MAKERWORLD_UPLOAD_ANSWERS.docx`. |
| `catalog_seo_rescuer.py` | End-to-end read-only 65-model auditor, Winner Protection Shield, Before-title truth resolver (slug vs registry vs `Latest_Models` tracking snapshot), evidence-gated Top-15 rescue builder, independent Sprint 01 cross-checker, and staged `.json`/`.md`/`.docx` exporter (`_safe_out` write fence). |
| `benchmark_catalog_rescue.py` | Objective composite scorer (`S = 25*coverage + 35*top15 + 20*protection + 20*bank_docx`) + 15 hard floor gates. |
| `test_catalog_seo_rescuer.py` | 39 automated pytest regression checks covering 65-model audit, read-only Drive stat verification, `_safe_out` fence, lane accuracy, winner protection & `SCAD_01..03` additive-only notes, private pool-plug exclusion, Top-15 title/tag/hook/URL rules, Sprint 01 cross-check, keyword bank cleanliness, and `python-docx` parsing. |
| `run_round.py` | Round harness executing `pytest` + `benchmark_catalog_rescue.py` + `circuit_breaker.record_round`. |

### Generated Cooper Deliverables (`c:\P\CosplayDad3D\_local_blitz_staging\seo_sprint_04_catalog_rescue\`)
- `live_65_audit.json` (`208.6 KB`) — Full read-only audit of all 65 live models (`64` public + `1` private legacy pool plug).
- `cooper_seo_rescue_batch.json` (`61.0 KB`) — Machine-readable Top-15 batching plan, Before -> After titles, exact 10 tags + slot maps, 2-line hooks, Sprint 01 cross-check scores, protected list, and 10 runners-up.
- `COOPER_SEO_RESCUE_BATCH.md` (`24.6 KB`) — Human-readable Markdown runbook with 3 staggered batches of 5.
- `COOPER_SEO_RESCUE_BATCH.docx` (`45.8 KB`) — Formatted Word handoff for Cooper (`7` Heading 1 sections, `15` Heading 2 model cards, `18` styled tables, `45` shaded monospace copy-paste blocks for exact 10 tags and 2-line description hooks, numbered runbook checklist, protected table, and next-wave runners-up).

---

## 2. Architecture Highlights

1. **Full 65-Model Read-Only Ingestion (`DriveReader`):**
   - Joins `catalog_master.json`, `live_makerworld_links.json`, `SHARED_STATE.md` (private `LEGACY_POOL_PLUG` `3565617`), `CosplayDad3D_Social_Tracking_Log.xlsx` (`Latest_Models` Dec 24 snapshot), and every model's `MODEL_LISTING.md` + `MakerWorld_Ready/00_MAKERWORLD_UPLOAD_ANSWERS.docx` (including nested `*/MakerWorld_Ready/` fallback so `SUITE_01` Hype Chains reaches `64/64` public tag extraction).
   - Stat-snapshots every touched Drive path before reading and verifies unchanged `(size, mtime)` at audit end.
2. **Before-Title Truth Resolution:**
   - Compares `live_makerworld_links.json` registry title against URL slug overlap and the scraped `Latest_Models` title. Surfaces real live-vs-registry discrepancies for Cooper (`MW_78`, `MW_99`, `MW_64`, `MW_89`, `MW_90`, `MW_50AL`) so Cooper verifies the live page before editing.
3. **5-Lane Taxonomy (`classify_lane`):**
   - Uses strict `^MW_5\d\d_` matching for GrimDad terrain (preventing `MW_50AL..MW_58AL` bracers from colliding) and `\b` word boundaries (preventing `cLAMP`/`curLED`/`taiLED` false matches).
   - Live 65 distribution: `pip_fidgets_decor: 29`, `cosplay_armor_masks: 20`, `bambu_functional_desk: 7`, `grimdad_tabletop: 5`, `embercore_led_props: 4`.
4. **Winner Protection Shield & Queue Safety:**
   - **`PROTECTED_DO_NOT_CHURN` (9):** `MW_31` Chainmail, `MW_64` Dragon Door Knocker, `MW_19` Cat Butt Bauble, `MW_304B` Jester Mask, `MW_502` Pipes & Drums, `SCAD_01..04` GrimDad retrofits — with explicit **`ADDITIVE ONLY: Ready-Plates profile upgrade, NEVER title churn`** instructions on `SCAD_01..03`.
   - **`PROTECTED_PERFORMER` (2):** `MW_18` Botanical Bauble (`33` dl) and `MW_87` Sleepy Baby Otter (`14` dl).
   - **`PRIVATE_LEGACY_EXCLUDED` (1):** `LEGACY_POOL_PLUG` (`3565617`) audited for 65-model completeness and strictly blocked from public rescue & runner-up lists.
   - **`TOO_NEW_HOLD` (8):** Models `< 3.0` days live (`MW_37AL`, `MW_44AL`, `MW_49AL`, `MW_51AL`, `MW_52AL`, `MW_265`, `MW_311A`, `MW_311B`) held so MakerWorld can finish indexing before any edits.
5. **Evidence-Gated Tag Builder & Independent Sprint 01 Cross-Check:**
   - Enforces exact 10 distinct lowercase tags, `0` waste tags, `0` unspaced compounds, `0` near-duplicates, `0` banned IP tokens (`BANNED_IP_TOKENS` + `TERRAIN_IP_REDLIST`), `0` Nora/VelvetCaliper leaks, balanced slot minimums (`>=2` core, `>=2` niche, `>=1` feature, `>=1` buyer, `<=3` features), and positive + contradicting package evidence checks (blocking `"no supports"` on tree-support packages `MW_78`, `MW_99`, and `MW_28`).
   - Independently cross-checks all 15 rescued models against Sprint 01 (`labs/active/seo_sprint_01_mw_scorer/mw_seo_engine.py`): **0 hard fails**, **avg `96.33`**, **min `94`**, **100% non-regression**.

---

## 3. Top-15 Cooper SEO Rescue Batch (Staggered 3 × 5 Queue Plan)

| # | Batch | Code | Before Title | After Title (<=50) | Chars | S01 Score |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | `MW_28` | Demonic Skull Runic Battle Hammer Prop | **Demon Skull Battle Hammer Cosplay Prop - 17 Inch** | 48 | 59 -> 94 |
| 2 | 1 | `MW_202` | Triple Counter-Vortex Spire - 3-Stage Fidget Cone | **Spiral Cone Fidget - 3 Layers Spin Opposite Ways** | 48 | 87 -> 98 |
| 3 | 1 | `MW_94` | Kinetic Blooming Lotus Tea Lamp - Planetary Gears | **Blooming Lotus Tea Light Holder - Twist to Open** | 47 | 90 -> 98 |
| 4 | 1 | `MW_250` | HexaLotus 6-Layer Two-Way Spiral Cone Fidget | **6-Layer Lotus Spiral Cone Fidget - No Supports** | 46 | 85 -> 97 |
| 5 | 1 | `MW_259` | FlexiWave Squishy Accordion Torus Fidget (No TPU) | **Squishy Fidget Ring - Bendy PLA, No TPU, 3 Sizes** | 48 | 81 -> 98 |
| 6 | 2 | `MW_201` | HelixLock 12-Fin Star Passthrough Fidget Spinner | **Star Passthrough Fidget with Twist-Lock Desk Stand** | 50 | 80 -> 98 |
| 7 | 2 | `MW_209` | 6-Blade Twist Iris Vault Box - No Screws/Supports | **Mechanical Iris Box - Twist to Open, No Screws** | 46 | 94 -> 97 |
| 8 | 2 | `MW_258` | Lint Slayer Fantasy Sword Charging Port Pick Kit | **Phone Port Lint Cleaner - Fantasy Sword Keychain** | 48 | 92 -> 94 |
| 9 | 2 | `MW_71` | Mini TBR Arched Bookshelf & Sticker Book Keychains | **Mini Bookshelf & Mini Book Keychains - TBR Shelf** | 48 | 88 -> 96 |
| 10 | 2 | `MW_99` | Vodyanitsas Ponytail hair crest, filigree, Genshin | **Filigree Ponytail Hair Crown for Cosplay Wigs** | 45 | 94 -> 96 |
| 11 | 3 | `MW_212` | Truss Desk Clamp Headphone & USB-C Cable Dock | **Headphone Stand Desk Clamp + USB-C Cable Holder** | 47 | 93 -> 95 |
| 12 | 3 | `MW_78` | Happy Baby Dragon on Back - Bookshelf Book Cradle | **Baby Dragon Book Holder - 4-Paw Bookshelf Stand** | 47 | 95 -> 98 |
| 13 | 3 | `MW_69` | Customizable Snowflake Ornament Generator + 6Pack | **Custom Name Snowflake Ornament + 6 Ready Designs** | 48 | 92 -> 97 |
| 14 | 3 | `MW_70` | Studio Prop, Weapon & Ornament Cradle Suite | **Photo Display Stands for Props, Swords & Ornaments** | 50 | 93 -> 94 |
| 15 | 3 | `MW_262` | Festival Wristband Keepsake Remover (2-Tool Kit) | **Festival Wristband Remover Keychain - No Scissors** | 49 | 93 -> 95 |

*Note on `MW_28` & `MW_70` IP hygiene:* `MW_28`'s legacy package tags contained banned IP tokens (`warhammer`, `dnd`, `worldofwarcraft`) — all replaced in Batch 1 Rank #1. `MW_70`'s Drive STL filename `06_Warhammer_Hero_Riser_Tall_48mm_Shafts.stl` is flagged in `why` for cleanup on any future file update.

---

## 4. Score Trajectory (`R0..R2`) & Why Stopped

| Round | Score `S` | `floor_pass` | Pytest | Decision | Verdict | Key Changes / Notes |
| :--- | ---: | :---: | :---: | :---: | :---: | :--- |
| `R0` | `84.117` | `False` | `26/39` | `REVERT` | `CONTINUE` | Initial baseline caught real bugs: `classify_lane` matched `MW_50AL..58AL` as `grimdad_tabletop` and `cLAMP`/`curLED`/`taiLED` as `embercore_led_props`; `keyword_bank.json` had 2 intra-lane dupes (`mh001`, `cyberbrick`) + 1 waste overlap (`quick print`); 10/15 rescue tag lists fell short of core/buyer/feature slot minimums; `MW_78` candidate 1 was 51 chars. |
| **`R1`** | **`99.867`** | **`True`** | **`39/39`** | **`KEEP`** | `CONTINUE` | Fixed `^MW_5\d\d_` & `\b` lane rules (100% accuracy); added canonical unique display codes & nested `*/MakerWorld_Ready/` fallback (`64/64` public tag coverage); added contradicting feature-evidence verification (blocking `no supports` on `MW_99`/`MW_78`/`MW_28`); cleaned `keyword_bank.json`; balanced all Top-15 tag slots & fixed `MW_78` title (`95 -> 98` on Sprint 01). **Locked as Peak Champion.** |
| `R2` | `99.300` | `False` | `37/41` | `REVERT` | **`STOP_CONVERGED`** | Attempted tighter head-noun saturation & Cooper tag-diff polish; Sprint 01 avg rose `96.33 -> 97.87` (`min 96`), but 1 tag-slot edge case dropped `top15_tags_100pct` to `14/15` -> `REVERT`. Because peak champion `R1` already exceeded target (`99.867 >= 92.0`) with marginal gain `< 2.0`, circuit breaker emitted `STOP_CONVERGED`. **Restored exact `R1` champion files, regenerated staging outputs, and verified `39/39` pytest + `S = 99.867` green.** |

---

## 5. Exact Integration Map for `seo_sprint_07_integrate`

1. **Promote Keyword Bank & Rescue Module into `cosplaydad/publishing/`:**
   - Copy `labs/active/seo_sprint_04_catalog_rescue/keyword_bank.json` -> `cosplaydad/publishing/data/keyword_bank.json` (shared single source of truth for Sprint 01 `mw_seo_engine.py`, Sprint 04 `catalog_seo_rescuer.py`, and Sprint 05 social generators).
   - Copy `labs/active/seo_sprint_04_catalog_rescue/rescue_briefs.json` -> `cosplaydad/publishing/data/rescue_briefs.json`.
   - Copy `labs/active/seo_sprint_04_catalog_rescue/catalog_seo_rescuer.py` -> `cosplaydad/publishing/catalog_seo_rescuer.py`, updating:
     - `BANK_PATH` / `BRIEFS_PATH` to `Path(__file__).resolve().parent / "data" / ...`
     - `_load_sprint01()` to import promoted `cosplaydad.publishing.mw_seo_engine` directly.
     - Optional tiny polish during integration: upgrade `feature_contradiction_patterns` to regex `(?<!zero )(?<!no )supports required` so `MW_70`'s `"ZERO supports required"` phrasing keeps `no supports` in its 10 tags while `MW_78`/`MW_99`/`MW_28` remain blocked, and optionally include Before->After tag diffs in the Cooper `.docx`.
2. **Promote Regression Tests:**
   - Copy `labs/active/seo_sprint_04_catalog_rescue/test_catalog_seo_rescuer.py` -> `tests/test_catalog_seo_rescuer.py`, updating the import to `cosplaydad.publishing.catalog_seo_rescuer` (and marking Drive-dependent tests with `@pytest.mark.skipif(not find_drive_root().is_dir(), ...)` for headless CI).
3. **Optional CLI Entrypoint:**
   - Wire `cd3d seo-rescue [--out DIR]` in `cosplaydad/cli.py` calling `catalog_seo_rescuer.run_audit()` + `export_all()`.
4. **Cooper Handoff (Integration Pass Only — Do NOT write to Drive during Wave A!):**
   - In `seo_sprint_07_integrate`, copy `_local_blitz_staging/seo_sprint_04_catalog_rescue/COOPER_SEO_RESCUE_BATCH.docx` and `COOPER_SEO_RESCUE_BATCH.md` (and `live_65_audit.json`) into `G:\My Drive\!cosplaydad3d\11_Muse_Antigravity_Exchange\SEO_Rescue_Batch_2026-12-28\` and append a dated handoff entry in `INBOX_FOR_MUSE.md` instructing Cooper to run Batch 1 -> verify `Verifying = 0` -> Batch 2 -> Batch 3, with `Exclusive = OFF` and live-slug re-stamping same-turn.

---

## 6. Studio Guardrails Verified

- **MakerWorld Exclusive = OFF:** Enforced in every hook, instruction list, and exported `.md`/`.docx` footer.
- **VelvetCaliper / Nora Firewall:** `0` leaks in `keyword_bank.json`, `live_65_audit.json`, `cooper_seo_rescue_batch.json`, `COOPER_SEO_RESCUE_BATCH.md`, and `COOPER_SEO_RESCUE_BATCH.docx`.
- **GrimDad Brand Architecture:** All 5 live GrimDad models (`MW_502`, `SCAD_01..04`) cleanly classified in `grimdad_tabletop`, protected from title churn, with `SCAD_01..03` explicitly flagged for additive Ready-Plates upgrades only.
- **Zero Personal Full/First Names:** Screened across all public copy & exported Cooper batch documents (`personal_hits = []`).
- **100% IP-Safe Priority:** Enforced union of `cosplaydad.publishing.ip_and_seo.BANNED_IP_TOKENS` + `audit_rules_v2.TERRAIN_IP_REDLIST`; `0` IP tokens in `keyword_bank.json` or any Top-15 title/tag/hook.
- **File Fence & Drive Read-Only:** `0` edits outside `labs/active/seo_sprint_04_catalog_rescue/` and `_local_blitz_staging/seo_sprint_04_catalog_rescue/`; `0` Drive writes (`drive_unchanged = True`); `0` git/firebase/sync commands run.
