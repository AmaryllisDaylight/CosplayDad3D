# ForgeBlitz Stage 1 Report — `fb_s1_01_autolab_ferrari_wiring`

> **Verdict:** `STOP_CONVERGED` | **Peak Score:** **`100.0 / 100.0`** (target `92.0`) | **Tests:** **`21 passed, 0 failed`** | **Cold Import:** **`53.58 ms`** (zero heavy CAD imports at module load)

---

## 1. Mission & Architecture

Wired all five graduated Wave-1 CAD "Ferraris" (`printcraft_optimizer`, `gcode_telemetry`, `bambu_slice_qa`, `kinematic_stress`, `ergonomics`, `mechatronics`, `surface_craft_v2`, `paint_groove_inlay`) directly into AutoLab's closed evaluation & fail-closed judging loop, upgrading `AutoLabSession` from a single-STL clay judge to a **Full Print-Kit & Multi-Domain Verifier** with **zero** breaking changes to any existing `AutoLabSession` test or signature.

### Owned Champion Files (`labs/active/fb_s1_01_autolab_ferrari_wiring/`)
1. **`ferrari_domain_verifiers.py`** — Stdlib-only lazy-loaded `DomainVerifierRegistry` mapping all **6 AutoLab domains** (`weapon`, `terrain`, `mechanism`, `wearable`, `mechatronics`, `surface_craft`) onto **5 real Wave-1 verifier adapters** (zero mocks for core math):
   - **`verify_printcraft_slicer`**: Dual-bed (`P2S 256 mm` + `A1 Mini 180 mm`) fit & orientation ranking via `printcraft_optimizer`, support-aware `clamshell_split` + freshly cut flat seam-plane orientation for oversized props, real Bambu Studio CLI slicing (`gcode_telemetry.slice_3mf` serialized via `acquire_bambu_cli_lock()`), Bambu-authoritative `result.json` net support mass calculation (eliminating gcode deretraction inflation), floating-island detection (`min_z > 0.35 mm` with `keep_largest_island=False`), direct `.3mf` verification (`plate_audit` + standard preset enforcement `0.20mm Standard @BBL P2S` / `0.20mm Standard @BBL A1M`), SHA1 disk caching, graceful timeout / missing-exe fail-closed guards, and opt-in Foundry Maker's Mark (`COSPLAY / DAD 3D`, `>= 20 mm`) hole verification.
   - **`verify_mechanism_kinematics`**: Executes `kinematic_stress.sweep_kinematic_envelope` (`>= 21` poses, exact boolean interference `0.0 mm³`, BVH `FUSE_RISK/GOLDILOCKS/SLOP_RISK` classification, compliant flexure `< 2.0%` strain), multi-body PIP `static_clearance_audit` + `infer_hinge_rom`, and anisotropic Z-layer FDM beam stress (`solve_cantilever_stress` + ranked `suggest_reinforcement`).
   - **`verify_wearable_ergo`**: Executes `cosplaydad.cad.ergonomics.audit_mask_fit` (mannequin clearance `0.0 mm³`, eyeglasses keepout, gnomonic Sightline FOV raycaster, perpendicular shell wall uniformity, breathing airway) + bilateral temple strap-slot inspection + `audit_articulated_flexion` (`0° -> 110°` multi-lame armor sweep).
   - **`verify_mechatronics_conduit`**: Executes `cosplaydad.cad.mechatronics.verify_virtual_ball_passability` (continuous swept connector sphere collision `0.0 mm³`, radial raycast remaining wall `>= 1.6 mm`, bend radius `>= 6.0 mm`), `PlacedModule` nominal/insertion/plug clearance checks, `verify_usbc_clearance_compliance`, and `validate_cyberbrick_json_official`.
   - **`verify_surface_and_inlay`**: Executes `surface_craft_v2.analyze_fdm_survival` (`0.4 mm` morphological open/close nozzle survival, ridge width, groove depth, cliff-spike % `<= 3.5%`, overhangs), plus `paint_groove_inlay.verify_paint_grooves` (`0.55-0.75 mm` capillary grooves) and `verify_snap_inlay_fit` (`0.0 mm³` collision, Goldilocks `0.20-0.35 mm` XY clearance, bottom lead-in chamfer).
   - **`verify_terrain_physics`**: Adapts `cosplaydad.cad.terrain_audit.audit_terrain_stl` and automatically composes PIP hinge ROM verification when a terrain STL has multiple moving bodies (e.g. `MW_500_foldable_ruin_hinged_walls.stl`).
2. **`autolab_ferrari_bridge.py`** — Clean drop-in mixin & bridge:
   - `SessionFerrariConfig`, `AutoLabFerrariMixin`, `make_ferrari_session`, `evaluate_round_ferrari`, `build_and_verify_kit`, `ferrari_round_qa_gate`, `is_firewalled_velvetcaliper_path`, and `verify_ferrari_cli` (`cd3d autolab verify-ferrari <stl_or_3mf> --domain ... [--kit-out ...]`).
   - `AutoLabFerrariMixin.record_duel_decision` automatically pipes `qa` through `ferrari_round_qa_gate`, guaranteeing fail-closed `REVERT` inside `judge.decide_dual_tier` / `unshuffle_and_decide` even if blind visual judges prefer a mechanically/ergonomically broken challenger.
3. **`INTEGRATION_PATCH.md`** — Exact 15–30 line promotion hooks for `fb_s1_07_integrate`.
4. **`benchmark_ferrari_bridge.py`** — Full real-physics end-to-end benchmark & objective scorer `S`.
5. **`test_autolab_ferrari_wiring.py`** — 21 real-math unit & integration tests (zero mocks for core CAD math).

---

## 2. Score Trajectory (`R0 -> R2`)

| Round | Score `S` | `floor_pass` | Drive (25) | Traps (25) | Wave-1 5/5 (20) | Slicer/Dual-Bed (15) | Cold Import/Compat (15) | Decision | Key Engineering Finding |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `83.50` | `False` (13/15) | `12.5` (2/4) | `25.0` (6/6) | `16.0` (4/5) | `15.0` (5/5) | `15.0` (`53.1 ms`) | `REVERT` | Real Bambu CLI exposed 2 root causes on oversized split pieces (`dagger`, `mask`): (1) non-clamshell `hull_facet` orientation balanced parts on `0.2 mm²` instead of flat cut/clamshell faces; (2) gcode deretraction moves inside dense `tree(auto)` supports inflated raw `support_g` vs `result.json` filament delta (`74.8%`/`86.2%` vs actual `21.4%`/`22.4%`). |
| **R1** | **`100.00`** | **`True` (15/15)** | **`25.0` (4/4)** | **`25.0` (6/6)** | **`20.0` (5/5)** | **`15.0` (5/5)** | **`15.0` (`53.9 ms`)** | **`KEEP` (CHAMPION)** | Added `clamshell_split` + cut seam-plane normal orientation + cached split previews + Bambu `result.json` net support mass + `keep_largest_island=False`. Both `dagger` (`92.5`) and `mask` (`91.3`) sliced cleanly with **0% supports**, `ruin` passed (`96.54`, `100°` hinge ROM, `0.2805 mm` Goldilocks gap), `stump` passed (`98.57`, dual-bed P2S + A1M `.3mf` kit verified). |
| **R2** | **`100.00`** | **`True` (21/21)** | **`25.0` (4/4)** | **`25.0` (6/6)** | **`20.0` (5/5)** | **`15.0` (5/5)** | **`15.0` (`53.6 ms`)** | **`STOP_CONVERGED`** | Hardened direct `.3mf` audit, Bambu timeout/missing-exe fail-closed guards, `COSPLAY / DAD 3D` Maker's Mark check, articulated pauldron `0°-110°` flexion test, `PlacedModule` (`XA003`) clash trap, `AutoLabFerrariMixin.record_duel_decision` auto-gating inside real `AutoLabSession` + CV diff, CLI `--kit-out`, and `VelvetCaliper` (`MW_100`-`MW_117`) firewall guard. |

### Why Stopped
`circuit_breaker.py` deterministically returned **`STOP_CONVERGED`** after R2: hard floor gates PASSED (`21/21 pytest` green, `0` regressions on existing `cosplaydad.labs.autolab` core tests, all 5 Wave-1 adapters running real Wave-1 code paths), `best_score = 100.0 >= target_score (92.0)`, and marginal gain `< 2.0` pts (at the 100.0 ceiling).

---

## 3. Real Drive Benchmark Verification Summary (Read-Only Drive Assets)

| Benchmark Asset | Domain | Dual-Bed Fit (`P2S`, `A1M`) | Real Wave-1 Key Measurements | `qa_pass` | `ferrari_score` |
| :--- | :--- | :---: | :--- | :---: | :---: |
| `MW10_Dragon_Wing_Fantasy_Dagger_Full_Ergonomic_mm.stl` | `weapon` | `False`, `False` (auto split + clamshell) | `min_sf = 4.407`, `split_preview` pieces fit P2S, `0%` support clamshell slice | **PASS** | `92.50` |
| `MW_500_foldable_ruin_hinged_walls.stl` | `terrain` (+ PIP hinge) | `True`, `True` | `2` bodies, `0` collisions, `d_min = 0.2805 mm` (`GOLDILOCKS`), `100.0°` ROM, `2.4%` net support | **PASS** | `96.54` |
| `01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl` | `wearable` | `False`, `False` (auto split + seam orient) | `0.0 mm³` mannequin clash, `6.01 mm` min head clr, eyeglasses OK, `25.25%` combined FOV, `100%` breathing vent, `0%` support slice | **PASS** | `91.30` |
| `MW_501_S01_hollow_lightning_tree_stump.stl` | `terrain` (`a1_mini`) | `True`, `True` | `1` solid island, `1.59%` >52° overhang, real P2S (`55.7 min, 11.3g, 0% sup`) + A1M (`110.7 min, 15.7g, 0% sup`) + full dual-bed `.3mf` kit verified | **PASS** | `98.57` |

---

## 4. Exact Integration Map for Wave-B (`fb_s1_07_integrate`)

See [`INTEGRATION_PATCH.md`](INTEGRATION_PATCH.md) for copy-paste 12–18 line hooks:
1. Promote `ferrari_domain_verifiers.py` -> `cosplaydad/labs/autolab/ferrari_verifiers.py`
2. Promote `autolab_ferrari_bridge.py` -> `cosplaydad/labs/autolab/ferrari_bridge.py` (update internal import to `cosplaydad.labs.autolab.ferrari_verifiers`)
3. Promote `test_autolab_ferrari_wiring.py` -> `tests/test_autolab_ferrari_wiring.py`
4. Wire 4 tiny hooks into `cosplaydad/labs/autolab/{session.py, pipelines.py, cli.py, __init__.py}` (keeping PEP-562 lazy loading intact so cold import stays `< 60 ms`).
5. Optional upstream polish: track per-feature retraction debt in `cosplaydad/cad/gcode_telemetry.py::parse_gcode` so raw `support_g` matches Bambu `result.json` filament delta on high-branch `tree(auto)` prints.
