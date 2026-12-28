# ForgeBlitz Stage 2 — Pack D Report (`fb_s2_d1_autolab_domain_mechanism`)

## Executive Summary
- **Sprint ID:** `fb_s2_d1_autolab_domain_mechanism` (Pack D — AutoLab `domain="mechanism"`)
- **Final Verdict:** `STOP_CONVERGED`
- **Peak Composite Score `S`:** **`100.0 / 100.0`** (Target: `>= 92.0`)
- **Pytest Gate:** **`27 passed, 0 failed`** (`test_autolab_mechanism_domain.py`, including real Bambu Studio CLI slicing)
- **Fence & Guardrails:** Zero edits outside sprint fence (`cosplaydad/`, `tests/`, Drive 100% untouched); zero VelvetCaliper bleed; zero retired `CD3D` marks; zero third-party IP names; standard Bambu presets ONLY (`0.20mm Standard @BBL P2S` & `0.20mm Standard @BBL A1M`).

---

## 1. Architecture (`autolab_mechanism_domain.py`)

`autolab_mechanism_domain.py` maintains strict **cold-import discipline** (`59.5–80.9 ms` cold import, zero eager heavy CAD imports — `manifold3d`, `trimesh`, `cv2`, `scipy`, `numpy` are loaded lazily inside builder/evaluator functions).

### Core Engine Components
1. **Closed-Loop Synthesis & Verification Runner (`MechanismAutoLabRunner`)**:
   - **Watertight Topology Gate:** Exact open/non-manifold edge + expected-body verification (`0/0/N`).
   - **21-Pose Kinematic Clearance Sweep:** Runs `cosplaydad.cad.kinematic_stress.sweep_kinematic_envelope(n_poses=21)` verifying `0.000 mm³` solid interpenetration across `t in [0, 1]` and running clearance inside `[0.22, 0.55] mm` (Goldilocks `[0.25, 0.45] mm`, target `0.30 mm`), cross-checked against KD-tree closest-point witnesses (`<= 0.0223 mm` max discrepancy).
   - **Compliant PLA Flexure Strain Solver:** Exact BVH-bisected per-pose cantilever deflection converted to peak surface bending strain `eps = 1.5 * t * delta / L² < 2.0%` (zero bottom-out).
   - **Anisotropic FDM Z-Layer Strength Check:** Exact Green's-theorem cross-section slicing + Tsai-Hill orientation interpolation (`~50 MPa` XY fibres vs `~18 MPa` Z-layer interlayer adhesion), enforcing `SF >= 2.0` (mutator targets `>= 2.6`).
   - **Real Bambu Studio CLI Dual-Bed Gate (`pack_and_slice_mechanism_kits`):** Packs native single-plate `.3mf` kits for BOTH **P2S** (`0.20mm Standard @BBL P2S`) and **A1 Mini** (`0.20mm Standard @BBL A1M`) via `cosplaydad.cad.kit_packer`, verifies intact linked filament-slot arrays (preventing Bambu OOM crashes), runs `plate_audit.audit_3mf`, and slices in real `bambu-studio.exe` under `acquire_bambu_cli_lock()` (`0` floating warnings, `0.0 g` support).
   - **Extensible Registry:** Supports arbitrary custom user mechanism families via `runner.register_family(name, builder_fn)`.
2. **Deterministic Physics-Driven Auto-Repair Mutator (`MechanismAutoMutator`)**:
   - Collision / Fuse-Risk (`d_min < 0.22 mm`) & Slop (`d_min > 0.55 mm`) -> closed-form clearance/backlash updates targeting `0.30 mm`.
   - Flexure Overstrain (`>= 2.0%`) -> Euler-Bernoulli beam scaling across thickness `t`, engagement depth, and length `L`.
   - Weak Structural Neck (`SF < 2.6`) -> section modulus scaling (`Z ~ r³` for circular Z-layer pins/posts; `Z ~ b·t²` for pry plates).
   - Floating Overhang / Bambu Warning -> raises overhang & captive-race chamfer angles to self-supporting `>= 45°`.
   - Generic custom-family fallback heuristics for third-party registered mechanisms.
3. **AutoLab Ferrari & CLI Drop-In Surface**:
   - `MechanismPipelineConfig` & `build_mechanism_from_spec(...)` (matches `cosplaydad.labs.autolab.pipelines`)
   - `evaluate_mechanism_in_autolab_session(...)` (plugs into `AutoLabSession` + `evaluate_round_ferrari` + fail-closed `ferrari_round_qa_gate`)
   - `verify_mechanism_3mf_kit(...)` (standalone `.3mf` kit gate)
   - `render_convergence_dashboard(...)` (lazy matplotlib engineering convergence scorecard PNG)
   - `mechanism_cli(argv)` (ready-to-wire `cd3d autolab mechanism` CLI subcommand)

---

## 2. Three Reference Mechanism Families Proven End-to-End

All 3 families were deliberately seeded with multi-defect **flawed R0 parameters** and autonomously converged in **2 rounds** to zero-clash, `< 2.0%` strain, `SF >= 2.5`, `0.0%` >52° overhang, `100.0/100` Ferrari scores, and `0`-warning / `0.0 g`-support dual-bed P2S + A1 Mini `.3mf` kits:

| Family | Type / Bodies | R0 Flawed Defects | Converged Champion Physics | Real Bambu CLI P2S / A1M | 3D Plate Audit |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`twist_iris_shutter`** | Multi-part (9 clickable parts: base + 36T involute cam ring + 12T pinion + 6 blades) | Gear collision (`1.29 mm³`), cam/pivot/blade fuse (`0.03–0.06 mm`), Z-layer weak pins (`SF=0.34, 0.39`) | `0.000 mm³` clash, all 5 pairs Goldilocks (`0.286–0.321 mm`), Z-layer `SF=3.56 / 3.60`, Ferrari `100/100` | P2S: `49.5m / 17.0g / 0g sup / 0 warns`<br>A1M: `142.3m / 18.2g / 0g sup / 0 warns` | PASS (`0.0%` oh, visually signed off) |
| **`compliant_snap_clasp`** | Multi-part 1" cosplay strap clasp (2 clickable parts: female socket + dual-arm male latch) | Dual flexure overstrain (`7.72% >> 2.0%`), guide fuse (`0.09 mm`), weak pry plates (`SF=0.95, 1.48`) | `0.000 mm³` clash, all 3 pairs Goldilocks (`0.288–0.300 mm`), strain `0.94%`, `SF=4.97 / 11.87`, Ferrari `100/100` | P2S: `19.4m / 6.5g / 0g sup / 0 warns`<br>A1M: `50.1m / 7.5g / 0g sup / 0 warns` | PASS (`0.0%` oh, visually signed off) |
| **`detent_ratchet_wheel`** | Captive Print-In-Place (`is_pip=True`, 2 nested bodies: stator+pawl + 45° captive 12T wheel) | PIP fuse (`0.054 mm`), pawl overstrain (`4.44%`), Z-layer thumb post (`SF=0.73`), **real Bambu CLI floating overhang warning** | `0.000 mm³` clash, all pairs Goldilocks (`0.288–0.293 mm`), strain `1.04%`, Z-layer `SF=3.95`, 45° ramp repaired, Ferrari `100/100` | P2S: `30.7m / 13.3g / 0g sup / 0 warns`<br>A1M: `103.2m / 10.8g / 0g sup / 0 warns` | PASS (`0.0%` oh, visually signed off) |

Mean clearance calibration deviation across all pairs in all 3 champions: **`0.0089 mm` (`8.9 µm` from `0.300 mm` target)**.

---

## 3. Score Trajectory (`R0..R2`) & Circuit-Breaker Stop Reason

| Round | Score `S` | Delta | Floor Pass | Verdict | Summary |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **R0** | `96.526` | `+96.526` | `True` (22/22 pytest) | `CONTINUE` | Full 3-family convergence + 6/6 real Bambu CLI zero-warning kits; remaining gaps: Iris `blade_0\|blade_1` asymmetric trim (`c2a=0.764`, mean dev `0.050 mm`) and Ratchet R0 overhang hook merged into housing wall (`c3c=0.50`). |
| **R1** | `100.000` | `+3.474` | `True` (25/25 pytest) | `CONTINUE` | Exact `1.0*c` Iris blade trim (`mean_dev=0.0089 mm`, `c2a=1.0`), true mid-air Ratchet R0 floating overhang detected by real `bambu-studio.exe` and auto-repaired (`c3c=1.0`), generic custom-family mutator fallback, and `convergence_dashboard.png`. |
| **R2** | `100.000` | `0.000` | `True` (27/27 pytest) | **`STOP_CONVERGED`** | Added standalone `verify_mechanism_3mf_kit(...)`, zero-IP/firewall `.3mf` sweep tests, pipeline/CLI JSON tests, and Blender 5.2 3D build-plate visual audits (`*_PlateAudit_3D.jpg`, all 3 visually signed off). Target `>= 92.0` exceeded with marginal gain `< 2.0` -> converged cleanly! |

---

## 4. Exact Wave-B Integration Map (for `fb_s2_20_integrate`)

1. **Promote Core Module:**
   - Copy `labs/active/fb_s2_d1_autolab_domain_mechanism/autolab_mechanism_domain.py` -> `cosplaydad/labs/autolab/mechanism_domain.py` (zero modifications needed; stdlib-only top-level imports preserve `< 250 ms` AutoLab cold-import gate!).
2. **Expose Lazy Exports in `cosplaydad/labs/autolab/__init__.py`:**
   - Add `"mechanism_domain"` to `_SUBMODULES`.
   - Map `MechanismAutoLabRunner`, `MechanismAutoMutator`, `MechanismSpec`, `MechanismConstraints`, `MechanismPipelineConfig`, `build_mechanism_from_spec`, `evaluate_mechanism_in_autolab_session`, `verify_mechanism_3mf_kit`, `render_convergence_dashboard`, `mechanism_cli`, `SUPPORTED_MECHANISM_FAMILIES`, `default_flawed_r0_spec`, `default_nominal_spec` in `_SYMBOL_TO_MODULE`.
3. **Wire CLI Subcommand in `cosplaydad/labs/autolab/cli.py`:**
   - Register `p_mech = sub.add_parser("mechanism", ...)` forwarding to `cosplaydad.labs.autolab.mechanism_domain.mechanism_cli` so `cd3d autolab mechanism --family twist_iris_shutter --out ...` works natively.
   - Optionally expose `"mechanism"` in `cd3d autolab build --domain` dispatching to `build_mechanism_from_spec`.
4. **Promote Regression Tests:**
   - Copy `labs/active/fb_s2_d1_autolab_domain_mechanism/test_autolab_mechanism_domain.py` -> `tests/test_autolab_mechanism_domain.py` (update import from `autolab_mechanism_domain` to `cosplaydad.labs.autolab.mechanism_domain as amd`).
5. **Staging Artifacts Produced (in `_local_blitz_staging/fb_s2_d1_autolab_domain_mechanism/`):**
   - `benchmark_d1_report.json`
   - `convergence_dashboard.png`
   - `plate_audits/*_CHAMPION_P2S_PlateAudit_3D.jpg` (3 visually verified Blender 5.2 3D plate audit sheets)
   - `benchmark_run/<family>/champion/*_CHAMPION.{stl,_P2S.3mf,_A1M.3mf}` (3 watertight STLs + 6 real-slicer-verified `.3mf` kits)
   - `ledger.jsonl`, `champion.json`, `DONE.json`
