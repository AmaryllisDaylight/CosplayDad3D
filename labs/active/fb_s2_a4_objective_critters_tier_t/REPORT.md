# ForgeBlitz Stage 2 — Pack A (`fb_s2_a4_objective_critters_tier_t`) Engineering Report

**Product:** `Objective Critters 32mm Supportless | GrimDad` (45/50 chars, `Exclusive = OFF`)
**Tier / Scale:** GrimDad Tier-T Supportless Tabletop Miniatures (`32.0 mm` beveled magnet-ready bases, 0.4 mm nozzle / `0.20mm Standard`)
**Final Verdict:** **`STOP_CONVERGED`** — Peak Champion **`R3` (`S = 98.62 / 100`, `floor_pass = True`, `18/18 pytest` green)**

---

## 1. Architecture Overview

All sprint code lives cleanly inside `labs/active/fb_s2_a4_objective_critters_tier_t/` with all generated heavy outputs (STLs, `.3mf` profiles, Blender OPTIX proofs, `MODEL_LISTING.md`, `critters_manifest.json`, circuit-breaker ledger, and `DONE.json`) isolated inside `_local_blitz_staging/fb_s2_a4_objective_critters_tier_t/`.

| Module | Responsibility |
| :--- | :--- |
| `grimdad_base_and_mark.py` | Canonical beveled `32.0 mm` GrimDad base (`D_bot = 32.0 mm`, `D_top = 29.4 mm`, `H = 3.8 mm`), subdivided 64-seg walls, centered `6.2 mm x 2.2 mm` magnet pocket, and transverse `45°` V-groove deboss cutter (`20.9 mm` wide x `0.42 mm` deep) generated directly from `GrimDad_Wordmark_Silhouette_Black_2000w.png` (reads left-to-right from underside; **ZERO `GD` monograms**). Includes exact Manifold horizontal-slice geometry verifier. |
| `critters_cad.py` | 100% original human-authored hybrid CAD engine combining tight-blend implicit SDF organic sculpting (`OrganicSDFScene`, `0.29–0.32 mm` BCC Marching Tetrahedra, `keeled_wedge`, `v_crease`, `54k–58k` QEM-faired organic shells) with razor-crisp `refine_to_length(2.2)` analytical gothic/industrial props & sculpted scenic bases for all 5 familiars (`GD_FAM_C01_Lantern_Toad_32mm` through `GD_FAM_C05_Pipe_Imp_32mm`). |
| `pack_and_slice.py` | Dual-bed native Bambu Studio `.3mf` packager & verifier using `cosplaydad.cad.ready_plate_factory.build_multiplate_3mf` (`0.20mm Standard @BBL P2S` & `0.20mm Standard @BBL A1M`, `enable_support = 0`, `no_brim`, 3 walls, 15% gyroid, preserved linked filament-slot/variant array lengths, embedded shaded thumbnails, 5 clickable objects matching STL stems), verified via both `plate_audit.audit_3mf(..., render_3d=True)` and real `bambu_slice_qa.audit_3mf_bambu_warnings` under `acquire_bambu_cli_lock()`. |
| `render_proof_sheet.py` | Calibrated millimeter-scale Headless Blender 5.2 Cycles OPTIX studio renderer (wrapped in `acquire_blender_gpu_lock()`) outputting `proof_sheet_studio_and_drybrush.jpg` (5-critter lineup hero + 120px VST-01 black silhouette originality strip + 3/4 front clay + 3/4 rear clay + 4x charcoal-primer/bone drybrush macro) and `proof_sheet_underside_marks.jpg` (raking-light undersides of all 5 bases + full-width wordmark macro). |
| `ip_firewall_and_listing.py` | Full faithful implementation of `grimdad_mini_ip_firewall_spec.json` v1.1.0 (`BLOCK`, `CONTEXT`, `REVIEW`, `risky_compounds`, `allowlist_overrides`, `GD_FAM_*_32mm.stl` regex, `.3mf` object/metadata scan, VelvetCaliper/Nora firewall) plus `MODEL_LISTING.md` (with ground-truth Bambu sliced BOM grams/times, `Exclusive = OFF`, `Boost Me` copy, GrimDad boilerplate + Tabletop collection footer) & `critters_manifest.json`, verified via `cosplaydad.seo.mw_seo_engine` (**100/100 Grade A**). |
| `benchmark_sprint.py` | End-to-end deterministic build, slice, render, audit, `pytest`, scoring, and `forgeblitz_breaker` recording driver. |
| `test_objective_critters.py` | 18-test `pytest` verification suite covering naming regex, watertight `0/0/0/1` topology, `>= 1.2 mm` feature thickness, `<= 45°` overhang geometry, zero cliff spikes, underside magnet pocket & full `GrimDad` wordmark slices, P2S + A1M `.3mf` presets/arrays/audit/slicer, 0-hit IP firewall + 15+ adversarial `must_block` attack vectors + Nora firewall, 100/100 SEO, BOM-to-slicer gram reconciliation, and visual proof sheets. |

---

## 2. Score Trajectory (`R0` -> `R3`)

| Round | Score `S` | `floor_pass` | Decision | `c1` Slicer/Dual-Bed (25) | `c2` Craft/Macro (25) | `c3` Manifold/OH (20) | `c4` Mark/Magnet (15) | `c5` IP/SEO (15) | Key Engineering Changes & Findings |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `84.51` | `False` | `REVERT` | `17.50` | `19.58` | `18.33` | `15.00` | `14.85` | First end-to-end baseline. 4/5 critters passed Bambu CLI zero-floating immediately; underside `GrimDad` wordmark crisp L-to-R. Caught `C03` floating mandible tips (`Z=4.2mm`), base/shrine AR cliff triangles, `C03` roof ridge thinness, P2S nozzle-variant array check, SEO 98 (`objective` at char 256), and overexposed OPTIX lighting. |
| **R1** | `92.25` | `False` | `REVERT` | `20.00` | `22.87` | `19.39` | `15.00` | `15.00` | Grounded `C03` mandibles + thickened roof ridge (`>= 2.2mm`), added `refine_to_length(2.2)` (dropped `cliff_area_pct` to `0.10–0.85%` across all 5!), upgraded all 5 silhouettes (crowned toad eyes, offset candle + clear rat face, armored beetle knees & rose gable, layered owl plumage, imp forehead goggles & wrench), calibrated OPTIX lighting, fixed P2S variant-array check, hit SEO **100/100**. Only blocker: `C05` horizontal pipe flange + right-fist `Z=14.29mm` float. |
| **R2** | `98.29` | **`True`** | **`KEEP`** | `25.00` | `23.65` | `19.64` | `15.00` | `15.00` | Binary-searched `C05` floating layer to `Z=14.29mm` (imp's right fist hovering `0.35mm` above valve wheel) + added `43°` chamfered lower pipe flange collars + local-space open C-jaw pipe wrench; cleaned `C04` breast/wing plumage, `C03` rear carapace crease, `C02` soft cloak pleats. **100% GREEN across ALL hard floor gates** (`16/16 pytest`, `0` Bambu CLI warnings on P2S & A1M). |
| **R3** | **`98.62`** | **`True`** | **`KEEP` -> `STOP_CONVERGED`** | **`25.00`** | **`23.89`** | **`19.72`** | **`15.00`** | **`15.00`** | Dropped `C01` `oh52` `3.77% -> 3.15%` (`max_oh46 5.31% -> 4.53%`) via `55°` toadstool underside flare, `50°` lantern hood collar + 6 hood rivets, and chamfered mouth crease; flattened `C04` breast plumage lay; added 2 adversarial regression tests (15+ firewall `must_block` vectors + BOM-to-slicer gram reconciliation). **18/18 `pytest` PASSED.** |

**Why Stopped:** `forgeblitz_breaker` returned **`STOP_CONVERGED`** (`best_score = 98.615 >= target 92.0` with `R3` marginal gain `+0.33 < 2.0` pts and 100% `floor_pass = True`).

---

## 3. Verified Champion Deliverables (Staging)

All heavy artifacts live in `c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a4_objective_critters_tier_t\`:

### 5 Watertight Tier-T STLs (`stls/`)
| File | Dimensions (mm) | Tris | Watertight (`0/0/0/1`) | `oh52` | `cliff_area` | Magnet Pocket | `GrimDad` Mark |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `GD_FAM_C01_Lantern_Toad_32mm.stl` | `32.0 x 32.0 x 27.8` | `85,786` | PASS (`isl=1`) | `3.15%` | `0.62%` | `6.20 x 2.20 mm` | `20.9 x 0.42 mm` (L-to-R) |
| `GD_FAM_C02_Candle_Rat_32mm.stl` | `32.0 x 32.0 x 31.4` | `83,610` | PASS (`isl=1`) | `1.97%` | `0.10%` | `6.20 x 2.20 mm` | `20.9 x 0.42 mm` (L-to-R) |
| `GD_FAM_C03_Relic_Beetle_32mm.stl` | `32.0 x 32.0 x 33.0` | `88,974` | PASS (`isl=1`) | `2.60%` | `0.66%` | `6.20 x 2.20 mm` | `20.9 x 0.42 mm` (L-to-R) |
| `GD_FAM_C04_Censer_Owl_32mm.stl` | `32.0 x 32.0 x 35.2` | `88,530` | PASS (`isl=1`) | `2.18%` | `0.40%` | `6.20 x 2.20 mm` | `20.9 x 0.42 mm` (L-to-R) |
| `GD_FAM_C05_Pipe_Imp_32mm.stl` | `32.0 x 32.0 x 33.3` | `87,138` | PASS (`isl=1`) | `2.23%` | `0.58%` | `6.20 x 2.20 mm` | `20.9 x 0.42 mm` (L-to-R) |

### Dual-Bed Native `.3mf` Profiles (`profiles_3mf/`)
- `Objective_Critters_32mm_Supportless_GrimDad_P2S_256mm.3mf`: `0.20mm Standard @BBL P2S`, Supports OFF, No Brim, **29.7 g PLA / 2h 00m**, `plate_audit` **0 fails**, `bambu_slice_qa` **0 warnings**, embedded isometric thumbnails, 3D plate audit JPG visually inspected.
- `Objective_Critters_32mm_Supportless_GrimDad_A1Mini_180mm.3mf`: `0.20mm Standard @BBL A1M`, Supports OFF, No Brim, **28.1 g PLA / 2h 58m**, `plate_audit` **0 fails**, `bambu_slice_qa` **0 warnings**, embedded isometric thumbnails, 3D plate audit JPG visually inspected.

### Visual Proofs, Listing & Manifest
- `proofs/proof_sheet_studio_and_drybrush.jpg` — Blender 5.2 OPTIX 5-critter lineup + VST-01 black silhouettes + front/rear clay + 4x drybrush macro (visually verified).
- `proofs/proof_sheet_underside_marks.jpg` — Raking-light underside audit of all 5 bases + zoomed macro confirming centered `6.20 mm` magnet pocket and razor-sharp left-to-right `GrimDad` full wordmark (visually verified).
- `MODEL_LISTING.md` — Complete MakerWorld upload sheet (`100/100` `mw_seo_engine`, `0` IP firewall hits, `Exclusive = OFF`, exact 10 tags incl. `grimdad`, reconciled BOM, `Boost Me` copy).
- `critters_manifest.json` — Structured provenance, telemetry, slicer stats, SEO & IP audit manifest.

---

## 4. Exact Wave-B Integration Map (for `fb_s2_20_integrate`)

1. **Promote Canonical GrimDad Miniature Base + Wordmark Module:**
   - Merge `grimdad_base_and_mark.py` with `fb_s2_a1_grimdad_mark_and_ip_firewall`'s canonical `cosplaydad/cad/grimdad_mark.py` (keeping `build_grimdad_32mm_base`, `apply_underside_features_to_critter`, and `verify_underside_mark_and_pocket` as the reusable 32mm Tier-T base helper).
2. **Promote Winning Model Recipe (`models/grimdad_minis/`):**
   - Promote `critters_cad.py` -> `models/grimdad_minis/objective_critters_32mm_tier_t.py` (clean zero-Tripo canonical recipe for the Month-1 GrimDad Minis release!).
3. **Wire Unified IP Firewall:**
   - Replace the sprint-local `scan_ip_firewall` helper in `ip_firewall_and_listing.py` with `fb_s2_a1_grimdad_mark_and_ip_firewall`'s promoted `cosplaydad.publishing.ip_and_seo.scan_ip_firewall()` once graduated.
4. **Stage Drive Release Package (Wave-B / Post-Print):**
   - After Kevin approves Wave-B graduation, stage the 5 STLs + 2 `.3mf` profiles + `MODEL_LISTING.md` + `critters_manifest.json` into a new `MW_5XX_Objective_Critters_32mm_Supportless_GrimDad` folder on Drive for Kevin's real P2S/A1 Mini test print & EmberStage real photo shoot before MakerWorld publish!
5. **Regression Tests:**
   - Promote key non-staging unit tests (manifold geometry, underside wordmark & magnet pocket verification, IP firewall attack-vector tests, SEO 100/100 check) into `tests/test_grimdad_objective_critters.py`.
