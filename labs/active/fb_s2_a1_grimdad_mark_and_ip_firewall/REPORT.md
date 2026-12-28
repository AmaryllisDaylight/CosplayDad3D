# ForgeBlitz Stage 2 — Pack A1 Final Engineering Report (`fb_s2_a1_grimdad_mark_and_ip_firewall`)

> **Verdict:** `STOP_CONVERGED` (`best_score = 100.0 / 100.0`, `floor_pass = True`, `125 passed / 0 failed` in `pytest`)
> **Sandbox Code Fence:** `c:\P\CosplayDad3D\labs\active\fb_s2_a1_grimdad_mark_and_ip_firewall`
> **Staging Scratch Artifacts:** `c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a1_grimdad_mark_and_ip_firewall`
> **Wave-B Integration Target:** `fb_s2_20_integrate` (see [INTEGRATION_PATCH.md](file:///c:/P/CosplayDad3D/labs/active/fb_s2_a1_grimdad_mark_and_ip_firewall/INTEGRATION_PATCH.md))

---

## 1. Architecture Summary

### System 1: `grimdad_maker_mark.py` — Full `GrimDad` Gothic Wordmark 3D V-Groove Foundry Cutter & Pure-Manifold3D Stamper
- **Strict Policy Enforcement (Kevin Locked 2026-12-28):**
  - `validate_grimdad_mark_policy(...)` allows ONLY the full `GrimDad` gothic wordmark (`kind="grimdad"`):
    - **`0.4 mm` nozzle** (terrain, scatter, `40 mm+` bases): `24.0–44.0 mm` width (default `32.0 mm`), `0.44 mm` chamfered `45°` V-groove depth.
    - **`0.2 mm` nozzle** (`32 mm` mini bases): `18.0–24.0 mm` width (default `19.5 mm`), `0.40 mm` chamfered `45°` V-groove depth.
  - Hard-rejects `kind="gd"`, `"gd_monogram"`, `"cd3d"`, `"mini"`, and any `width_mm < 18.0 mm` with an explicit `ValueError` instructing callers to leave tiny undersides (e.g., `25 mm` bases around a magnet hole) **unmarked** rather than shrinking or emitting a `GD` monogram.
- **Asset Pipeline (Zero Hardcoded Drive Paths):**
  - Primary asset: loads Kevin's approved simplified silhouette PNG (`00_Shared_Assets/Brand_GrimDad/02_Simplified_Silhouette/GrimDad_Wordmark_Silhouette_Black_2000w.png`) via `cosplaydad.config.find_drive_root()`.
  - Offline/CI fallback: bundled `grimdad_wordmark_silhouette.svg` (`6.5 KB`, straight-polyline `evenodd` rasterizer) verified at **`0.9886` IoU** against the approved PNG.
- **Transverse SDF `45°` V-Groove Cutter + Non-Mirrored Underside Handedness:**
  - `build_grimdad_vgroove_cutter_manifold` & `write_grimdad_vgroove_cutter_stl` build an exact indexed closed 2-manifold (`slope = 1.05` / `46.4°`, zero coplanar faces at `Z = 0`).
  - `face="bottom"` automatically flips `Y` (`(x, y, z) -> (x, -y, -z)` on physical base flip) so stamped undersides read **left-to-right, upright, non-mirrored** — mathematically verified via `render_underside_depth_map` (`NCC_upright = 0.950–0.956` vs `NCC_mirror_x = 0.267–0.274`).
- **Pure-Python / `manifold3d` Direct Boolean Underside Stamping (Zero Blender):**
  - `stamp_grimdad_underside_manifold` enforces magnet-pocket and rim wall clearances BEFORE cutting, subtracts the cutter in `manifold3d`, exports via `cosplaydad.cad.stl_io.export_watertight_stl`, and asserts `0/0/0/1` topology (`open_edges=0, nonmanifold_edges=0, degenerate_tris=0, flipped_edges=0, islands=1`).
- **Circular Base Magnet-Pocket Clearance Solver (`solve_circular_base_placement`):**
  - Uses exact wordmark perimeter coordinates + `1.35 mm` wall-clearance plateau to pick bold, maximally legible widths:
    - `32 mm` base + `6.2 mm` magnet (`0.2 mm` nozzle) -> **`W = 20.5 mm`**, true 3D vertex clearance **`1.630 mm`**, survival **`99.44%`**.
    - `32 mm` base + `5.2 mm` magnet (`0.2 mm` nozzle) -> **`W = 21.5 mm`**, true 3D vertex clearance **`1.457 mm`**, survival **`99.52%`**.
    - `40 mm` hero base + `6.2 mm` magnet (`0.4 mm` nozzle) -> **`W = 28.5 mm`**, true 3D vertex clearance **`1.497 mm`**, survival **`98.90%`**.
    - `25 mm` base + `6.2 mm` or `5.2 mm` magnet -> **`fits = False`**, `recommended_action = "LEAVE_UNMARKED"`.
- **Morphological Nozzle Survival Audit (`audit_wordmark_nozzle_survival`):**
  - Fast OpenCV circular opening/closing survival across `18–22 mm @ 0.2 mm` (`99.34%–99.60%`) and `24–40 mm @ 0.4 mm` (`98.50%–99.44%`), all well above the `>= 97%` gate.

### System 2: `grimdad_ip_firewall.py` — 375+-Token GrimDad Mini IP Firewall, Tier T/D QA Gate & Provenance Logger
- **Self-Contained Versioned Spec (`grimdad_mini_ip_firewall_spec_v1_2.json`):**
  - Merges all 365 spec BLOCK tokens + 10 inherited `BANNED_IP_TOKENS` (minus `arcane` domain override) + 12 Rev 2 zero-risk third-party tokens (`MORK BORG` / `MÖRK BORG`, `OPR`, `CY_BORG`, `Pirate Borg`, etc.) = **`387` raw / `375` unique canonical BLOCK tokens**, plus 25 windowed context rules, 17 risky compound regexes, 76 review tokens, 5 allowlist overrides, and VelvetCaliper/Cults3D/`MW_100`–`MW_117` bi-directional firewall checks.
- **6-View Adversarial Normalization Pipeline (`normalize_for_ip_scan`, `scan_ip_firewall`):**
  1. `standard`: Unicode NFKD + Cyrillic/Greek homoglyph folding + zero-width stripping + apostrophe removal + allowlist `phrase_mask` applied BEFORE scanning.
  2. `camel_split`: `SpaceMarine_Captain -> space marine captain`.
  3. `alpha_digit_split`: `WH40kHero -> wh40k hero`.
  4. `leet_i` & `leet_l`: smart leetspeak decoding on mixed letter+leet tokens (`w4rh4mm3r`, `sp4c3m4r1n3`, `ch41nsw0rd`, `m0rkb0rg`, `tr3nchcru5ad3`, `g@mes w0rkshop`) while exempting dimensions/printer codes (`32mm`, `0.2mm`, `P2S`, `A1M`, `MW_501`, `S07`).
  5. `de_spaced_letters`: collapses `w a r h a m m e r`, `4 0 k`, `40-k`, `g w`, `o p r`, `d n d`, `a o s`.
  6. `punct_joined`: joins intra-token separator obfuscations (`War_hammer`, `40-k`, `40.k`, `O.P.R.`, `D.n.D`, `A.o.S`, `Velvet_Caliper`) without joining across spaces.
  - Plus despaced multi-word BLOCK matching and high-specificity compound-embedded trademark stems (`megachainsword`, `warhammerboss`, `spacemarineguy`, `morkborgcultist`).
- **Multi-Surface Scanners:** `scan_3mf_for_ip` (`Metadata/model_settings.config` object/part/plate names + `3D/3dmodel.model` metadata), `scan_docx_for_ip` (paragraphs + tables), `scan_package_directory_for_ip`, and drop-in `run_grimdad_audit_v2_plugin` matching `AuditReportV2`.
- **Tier T (`Supportless`) vs Tier D (`FDM`/`0.2mm`) QA Gate & Provenance Logger:**
  - `GrimDadMiniProvenance`, `create_provenance_record`, `compute_file_sha256`, `validate_tier_qa`, `validate_grimdad_title`, `validate_grimdad_tags`, `validate_mini_stl_filename`.
  - Enforces Tier D `<= 5.0 min` support removal, `0` front/face scars, `0` breakage, `printer_tested`, on-bed supports photo, `Supportless` forbidden on Tier D, VST-01 silhouette clearance, Exclusive OFF, no `GD`/`CD3D` maker marks, and on-disk SHA-256 tamper & AI before/after distinct-hash verification.

---

## 2. Score Trajectory (`R0` -> `R3`)

| Round | Composite `S` | `floor_pass` | Decision | Verdict | Key Finding / Engineering Change |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `95.886` | `False` | `REVERT` | `CONTINUE` | Strict benchmark caught 6 punctuation-split/3-letter-dotted evasions (`War_hammer`, `40-k`, `40.k`, `O.P.R.`, `D.n.D`, `A.o.S`), ruin slab top vertical groove `cliff_area=8.03%` (stamp itself `0.003%`), and overly conservative base sizing (`18.0 mm`). |
| **R1** | `98.500` | `False` | `REVERT` | `CONTINUE` | Added `punct_joined` + dotted-acronym IP views (**88/88 adversarial caught, 0 FPs on real `MW_501`–`MW_503` MD+DOCX+6×`.3mf`**), `1.35 mm`-plateau bold sizing (`20.5/21.5/28.5 mm` w/ `>= 1.45 mm` true 3D clearance), `scan_docx_for_ip`, `scan_package_directory_for_ip`, `verify_stamped_mesh_geometry`. Only ruin slab top prism groove still triggered `surface_spikes` AR (`7.62%`). |
| **R2** | **`100.000`** | **`True`** | **`KEEP`** | `CONTINUE` | Replaced long vertical top flagstone prisms on test ruin slab with cleanly tessellated `1.25 mm`-pitch sculpted flagstone heightfield -> `cliff_area=0.35%`. All 6 STLs `0/0/0/1` + DfAM + `surface_clean`, `124/124` pytest green. |
| **R3** | **`100.000`** | **`True`** | `REVERT` (tie) | **`STOP_CONVERGED`** | Added CLI entrypoints + smoke tests (`125/125` pytest green), packed native `0.20mm Standard @BBL P2S` `.3mf` (`GD_TEST_Stamped_Plate_P2S.3mf`), sliced cleanly via real **`bambu-studio.exe --slice 0`** (**`ok=True, return_code=0, warnings=[]`**), verified layer-1 underside groove holes (`10` on 32 mm base, `7` on 60×40 slab) & `scan_3mf_for_ip` (`0 BLOCK / 0 REVIEW`). |

**Why Stopped:** Circuit breaker returned **`STOP_CONVERGED`** (`best_score = 100.0 >= 92.0`, `floor_pass = True`, marginal gain `< 2.0 pts` after R3 confirmation).

---

## 3. Verification Evidence (Real Artifacts in Staging)
- **Watertight `0/0/0/1` Stamped & Cutter STLs (`_local_blitz_staging/fb_s2_a1_grimdad_mark_and_ip_firewall/stls/`):**
  - `GD_TEST_Base_32mm_Mag62_Stamped_02mm.stl` (`22,508` tris, `0/0/0/1`, `W=20.5 mm`, `0.40 mm` depth, `1.630 mm` 3D magnet clearance, `cliff=0.01%`, `NCC=0.950`)
  - `GD_TEST_Base_32mm_Mag52_Stamped_02mm.stl` (`24,440` tris, `0/0/0/1`, `W=21.5 mm`, `0.40 mm` depth, `1.457 mm` 3D magnet clearance, `cliff=0.05%`, `NCC=0.951`)
  - `GD_TEST_Ruin_Floor_60x40mm_Stamped_04mm.stl` (`33,590` tris, `0/0/0/1`, `W=32.0 mm`, `0.44 mm` depth, `cliff=0.35%`, `NCC=0.956`)
  - `GD_TEST_Base_40mm_Mag62_Stamped_04mm.stl` (`22,920` tris, `0/0/0/1`, `W=28.5 mm`, `0.44 mm` depth, `1.497 mm` 3D magnet clearance, `cliff=0.01%`, `NCC=0.951`)
  - `cutter_grimdad_32mm_04mm.stl` & `cutter_grimdad_19p5mm_02mm.stl` (`0/0/0/1`)
- **Real Bambu Studio Slicer QA (`threemfs/GD_TEST_Stamped_Plate_P2S.3mf`):** `ok=True`, `return_code=0`, `plates_checked=1`, `warnings=[]`, `scan_3mf_for_ip` = `0 BLOCK / 0 REVIEW`.
- **Visual Proof Sheet:** `proof_underside_stamps.png` (visually inspected: upright, non-mirrored `GrimDad` V-grooves + full 32 mm base magnet-pocket clearance layout).
- **Live Read-Only Zero-FP Verification:** `MW_501`, `MW_502`, `MW_503` (`MODEL_LISTING.md` + `00_MAKERWORLD_UPLOAD_ANSWERS.docx` + all 6 real `.3mf` profiles) -> **`0` false positives**.

---

## 4. Exact Wave-B Integration Map (`fb_s2_20_integrate`)
See full copy-paste patch details in [INTEGRATION_PATCH.md](file:///c:/P/CosplayDad3D/labs/active/fb_s2_a1_grimdad_mark_and_ip_firewall/INTEGRATION_PATCH.md):
1. `grimdad_mini_ip_firewall_spec_v1_2.json` -> `cosplaydad/publishing/data/grimdad_mini_ip_firewall_spec_v1_2.json`
2. `grimdad_wordmark_silhouette.svg` -> `cosplaydad/cad/data/grimdad_wordmark_silhouette.svg`
3. `grimdad_maker_mark.py` -> `cosplaydad/cad/grimdad_maker_mark.py` + re-exports in `cosplaydad/cad/maker_mark.py`
4. `grimdad_ip_firewall.py` -> `cosplaydad/publishing/grimdad_ip_firewall.py` + re-exports in `cosplaydad/publishing/ip_and_seo.py` + drop-in `run_grimdad_audit_v2_plugin(...)` call inside `cosplaydad/publishing/audit_rules_v2.py`
5. `test_grimdad_mark_and_firewall.py` -> `tests/test_grimdad_mark_and_firewall.py`
