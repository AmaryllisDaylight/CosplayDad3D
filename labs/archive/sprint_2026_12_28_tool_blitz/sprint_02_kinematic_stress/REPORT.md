# Sprint 02 — Kinematic Stress Lab & Mech-LEGO Primitives — REPORT

**Verdict:** `STOP_CONVERGED` after 4 rounds (57.8 min). **Champion = R2, S = 100.0**, all floor gates green.
Code on disk in this folder is the R2 champion (byte-identical to `_local_blitz_staging/sprint_02_kinematic_stress/champion/`).

## 1. Architecture

| File | Role |
|---|---|
| `kinematic_stress_lab.py` | **Kinematic Travel-Envelope Sweeper** + **Anisotropic FDM Cantilever Stress Solver** + READ-ONLY Drive prop audits |
| `mech_lego.py` | 6 parameterised zero-support primitives (`MechPrimitive` = kinematic model + print parts + stress cases) + 15-min P2S tolerance coupon |
| `benchmark_kinematic_stress.py` | Full benchmark → composite `S`, floor gates, real Bambu CLI slicing, `circuit_breaker.record_round` |
| `test_kinematic_stress_lab.py` | 30 tests: analytic ground truth for the analyzer + watertight / 21-pose / flexure / coupon gates |

### 1a. Kinematic sweeper (`sweep_kinematic_envelope`)
- Named `manifold3d` sub-bodies + `pose(t)` → 4x4 per body, sampled at **≥21 poses** over `t ∈ [0, 1]`.
- Per pose and per pair: **exact boolean interference** `(A ^ B).volume()` and **exact BVH min clearance** `Manifold.min_gap`, giving `d_min(t)` curves. A **cKDTree** dense surface-sample witness search (spacing 0.22 mm, built once in the body's local frame) cross-checks the gap and returns the world-space closest-point pair at the worst pose.
- Bands: `FUSE_RISK < 0.22`, `TIGHT_MARGINAL`, `GOLDILOCKS 0.25–0.45`, `LOOSE_MARGINAL`, `SLOP_RISK > 0.65`, `COLLISION`.
- **Compliant flexures (`FlexSpec`)**: a finger is its own analysis sub-body that rides on its parent's pose. At every pose, bisection on the exact BVH gap finds the smallest root-pivot deflection `δ(t)` that holds the design running clearance. Peak strain is `ε = 1.5·t·δ/L²`, with PLA safe below 2.0 %. A 0.012 mm tolerance absorbs polygon faceting of curved bores.

### 1b. Anisotropic stress solver (`solve_cantilever_stress`)
- The member is rotated so its load axis lies on +Z, then sliced every 2 mm (`Manifold.slice`). Area, centroid, `Ixx`, `Iyy` and `Ixy` come from exact Green's-theorem sums over the oriented contours, holes included.
- **Worst-direction `Z_min`** uses the generalized biaxial flexure formula in principal axes, `σ = cosβ·q/I1 − sinβ·p/I2`, swept over 72 load directions. The test suite verifies it against `1/Z = √(1/Zx² + 1/Zy²)` for a rectangle and against the closed form for a tube.
- **Anisotropy**: a Tsai-Hill interpolation between XY filament strength (50 MPa) and Z interlayer strength (18 MPa, interlayer shear 18 MPa), using the angle between the load axis and the bed. The weakest neck is flagged `Z_LAYER_INTERLAYER` when φ ≥ 45°.
- Load model: tip / con-bump load (15 N default) plus an optional lever arm, plus self-weight × 3 g dynamic swing factor (1.24 g/cm³ × infill factor). Output: `SF(s) = 1/√((σ/σa)² + (τ/τa)²)` and the #1 weakest neck with world XYZ coordinates.
- **Reinforcement**: ranked `reorient_flat`, `internal_dowel_bore` (largest standard rod that fits the polylabel inscribed circle with ≥ 1.2 mm walls; composite capacity) and `gusset_thicken`. `apply_dowel_reinforcement` auto-cuts a blind, wall-checked dowel channel; the test suite confirms the result stays watertight. `auto_clamp` puts the clamp at the largest root-half section (guard, grip or base) for generic props.

### 1c. Mech-LEGO primitives (all R2 values measured over a 21-pose sweep)
Every clearance cavity is an **exact normal offset** (`CrossSection.offset(+c, Round)`) of the moving profile, so the BVH-measured running clearance equals the design value `c = 0.30 mm`.

| Primitive | Bodies | d_min (mm) / band | Flex strain | Weakest neck SF | Bambu |
|---|---|---|---|---|---|
| `pip_barrel_hinge` (45° teardrop pin + teardrop bore roof, 0–180°) | 0/0/2 PIP | 0.2985 GOLDILOCKS | — | 9.42 XY | clean |
| `cam_lock_staff_coupler` (1" dowel, 2-lug quarter-turn + flex detent) | 0/0/2 | 0.2983 / 0.288 GOLDILOCKS | 1.81 % | 2.72 Z-layer (tenon, 15 N @ 450 mm staff lever) | clean |
| `hidden_armor_clasp` (1" webbing dovetail slide + in-plane latch) | 0/0/2 | 0.2994 / 0.288 GOLDILOCKS | 0.91 % | 3.21 XY (webbing-slot pry) | clean |
| `bayonet_led_pod_lock` (3-lug quarter-turn bay + retention nub) | 0/0/2 | 0.2979 / 0.288 GOLDILOCKS | 1.42 % | 36.8 Z-layer | clean |
| `compliant_detent_clicker` (12-notch rotor, 2 clicks/sweep) | 0/0/2 | 0.2994 / 0.288 GOLDILOCKS | 0.55 % | 8.65 Z-layer (axle) | clean |
| `wig_safe_hair_clip_mount` (R95 saddle, comb, diamond pin windows, dovetail shoe) | 0/0/2 | 0.2994 GOLDILOCKS | teeth 0.74 % | 7.12 Z-layer | clean |
| `build_tolerance_calibration_coupon` (104×26×4.3 mm, debossed `COSPLAY / DAD 3D` shield, 23 mark holes) | 0/0/7 PIP | 0.150 / 0.200 FUSE, 0.250 TIGHT, 0.300 / 0.350 / 0.400 GOLDILOCKS (as designed) | — | — | clean |

The coupon reuses `cosplaydad.cad.parts.terrain_forge.embed_underside_foundry_shield` (22 mm full shield). Its 1–6 index dimples correspond to 0.15…0.40 mm. The twist-lock kernel `_twist_lock` is shared by the coupler and the bayonet.

## 2. Score trajectory (`S = 30·G + 25·B + 25·SF + 10·C + 10·D`)

| Round | S | Decision | G | B | SF | C | D | Change |
|---|---|---|---|---|---|---|---|---|
| R0 | 88.83 | KEEP | 0.833 | 1.0 | 0.833 | 0.8 | 1.0 | Baseline. Sweeper found coupler lug-corner FUSE_RISK (d = 0.0065 mm) and bayonet (0.127 mm), plus bayonet nub strain 2.24 %, clasp pry SF 1.28 |
| R1 | 95.83 | KEEP (+7.0) | 1.0 | 1.0 | 0.833 | 1.0 | 1.0 | Lugs rebuilt as true angular **sectors** (flat-faced prism corners reached r = 15.49 mm against a revolved 15.5 mm channel); annular-sector entry slots; 192-segment bore; bayonet finger 11 → 13 mm |
| R2 | **100.0** | **KEEP (+4.17) — champion** | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | Clasp male plate 3 → 4 mm, rails 4.75 → 6.75 mm: pry neck SF 1.28 → 3.21 |
| R3 | 100.0 | REVERT (tie) | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | Analyzer-only: robust hinge-axis inference (below) |

**Why stopped:** the target was met (100 ≥ 90) and R3's marginal gain was 0 < 2, so `STOP_CONVERGED`. The champion ratchet requires a strict improvement, so R3 was reverted.

**R3 candidate (archived, not in champion):** `_local_blitz_staging/sprint_02_kinematic_stress/r3_candidate_hinge_rom/`. `infer_hinge_rom` gains a trimmed Kasa circle-fit pivot plus world-axis snap (≤ 3°). On the real MW_500 ruin hinge the measured ROM goes from 10° to **100°** (vertical pin, r = 6.04 mm, fit RMS 0.07 mm). It adds the test `test_hinge_axis_inference_recovers_pip_hinge_axis` and passed 31/31. **Recommend merging it during graduation.** It is score-neutral only because S was already capped.

## 3. Real Drive benchmark findings (READ-ONLY; copies analysed in `drive_cache/`)
- **MW_500 foldable ruin**: 2 bodies. As-printed hinge gap 0.2805 mm (GOLDILOCKS), 0 collisions. Wall SF 17.8.
- **MW_10 dragon dagger**: printed upright (φ = 89.8°), so it is Z-layer governed. The weakest neck sits 18 mm from the tip with blade SF 4.41 under a 15 N con-bump plus 3 g swing. Suggestions: a 3 mm carbon dowel would give ×5.6 at the neck; laying it flat gives ×2.7.
- **MW_307 pistol `.3mf`**: 4 objects, 0 plate collisions, Bambu CLI clean. Minimum object SF 76.
- **MW_242 dice tower `.3mf`**: ⚠ **Bambu CLI reports a real "floating regions" warning on `MW_242_01_Gothic_Scrollwork_Tower_Body`.** This is outside sprint scope (Drive is read-only); flag it for a studio fix. Minimum object SF 8.8 (portcullis gate).

## 4. Graduation instructions (Integration pass)
1. `kinematic_stress_lab.py` → `cosplaydad/cad/kinematic_stress.py`. Use the **R3 candidate** version (hinge ROM fix). Change the module docstring path. No other repo code imports it yet.
2. `mech_lego.py` → `cosplaydad/cad/parts/mech_lego.py`. Replace the `try: from . import kinematic_stress_lab` shim with `from cosplaydad.cad import kinematic_stress as ksl`. Optionally re-export `build_tolerance_calibration_coupon` from `cosplaydad.cad.parts`.
3. Tests → `tests/test_kinematic_stress.py` (update the imports). The 21-pose sweeps make the suite take about 2 minutes, so mark the primitive sweeps `@pytest.mark.slow` if CI time matters.
4. CLI hook suggestion: `cd3d qa --kinematic <stl>` → `audit_drive_stl`; `cd3d mech-lego coupon` → `build_tolerance_calibration_coupon`.
5. `benchmark_kinematic_stress.py` stays in `labs/` (sprint harness). Its Bambu calls go through `bambu_slice_qa` (`cd3d_bambu_cli.lock`).
6. Before shipping any primitive or coupon `.3mf` to MakerWorld: run `cd3d pack-3mf`, `cd3d qa <file.3mf>` with a plate-audit visual, and `cd3d audit`. Use standard presets (`0.20mm Standard @BBL P2S` / `A1M`) and keep Exclusive OFF.

Artifacts: per-round STLs and JSON live in `_local_blitz_staging/sprint_02_kinematic_stress/rounds/R0..R3/`, with the slice cache in `slice_cache.json` and the ledger in `ledger.jsonl`.
