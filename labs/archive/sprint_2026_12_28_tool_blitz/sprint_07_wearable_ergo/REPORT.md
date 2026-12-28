# `sprint_07_wearable_ergo` — Cosplay Mask, Helmet & Articulated Armor Ergonomics Engine v2 (`REPORT.md`)

**Status:** `STOP_CONVERGED` (Peak Champion: **`S = 98.587 / 100.0`** @ **`R3`**, 4 rounds, 48.2 min, **7/7 `pytest` passed**, **0 failures**)

---

## 1. Architecture Overview

Built inside `c:\P\CosplayDad3D\labs\active\sprint_07_wearable_ergo\` (100% isolated from `cosplaydad/`, Drive STLs strictly read-only, all Blender OPTIX runs protected by `acquire_blender_gpu_lock()`, all Bambu Studio CLI slices protected by `acquire_bambu_cli_lock()`):

| Module | Responsibility | Key Algorithms & Primitives |
| :--- | :--- | :--- |
| **`mask_ergonomics.py`** | Multi-zone anatomical fit auditor, Sightline FOV raycaster, eyeglasses clearance verifier, and Uniform Shell & Comfort-Rim Refitter | • Scaled `Adult_Cosplay_Head_Mannequin_mm.stl` (`S=545 / M=575 / L=595 / XL=615 mm`)<br>• Watertight 3D Adult Eyeglasses Keep-Out Solid (curved front lenses + over-ear temple arms)<br>• **Exact Gnomonic Pinhole Triangle-Projection Sightline FOV Raycaster** (`±65° H × -45°..+30° V`, `0.05 s` on 300k-tri meshes, `>= 98.5%` verified agreement vs brute-force Möller–Trumbore raycasting!)<br>• **7-Zone Anatomical Clearance + Downward Breathing Vent Auditor** (`brow`, `cheekbones`, `nose_bridge`, `nose_tip_breathing`, `chin_mouth`, `temples_ears`, `eyeglasses_keepout`)<br>• **Uniform Shell & Comfort-Rim Refitter**: $C^\infty$ harmonic obstacle-clearing dome (`_harmonic_smooth_dominating_envelope`) eliminating glasses-box imprints, Pupil-Originated Asymmetric Optical Frustum eye cutters, continuous D-profile rolled comfort lip, and topology-certified bilateral hidden blind inner strap bridges (`+2` genus lock, `0.0 mm` external bleed). |
| **`articulated_lame_forge.py`** | Parametric multi-lame articulated armor forge & kinematic flexion sweeper (`0° → 110°`) | • **5-Lame Articulated Elbow / Knee Cop (`couter` / `poleyn`)**: tapered cylindrical bicep/forearm gutter cuffs + concentric spherical transition lames + grand winged gothic center cop (`0.0000 mm^3` lame-to-lame & lame-to-limb clash, `0.0°` exposed gap across `0° → 110°`)<br>• **4-Lame Articulated Shoulder Pauldron**: anchored to `Adult_Male_5ft9_195lb_Shoulder_Right_mm.stl` with concentric open-sleeve telescoping hoops (`0.0000 mm^3` clash, `0.0°` exposed gap across `0° → 110°` humeral abduction). |
| **`universal_fit_ring.py`** | Universal 5.0 mm flat-bottomed Fit-Test Ring extractor + real Bambu Studio CLI slicer gate | • Accepts ANY wearable STL (open-backed masks, closed helmets, solid/hollow limbs)<br>• Ray-sweeps the exact concave inner facial-contact contour on open masks (`0.000 mm` inner contour deviation) and offsets uniformly outward to `1.72 mm` pure-perimeter rigid band (`5.0 mm` tall, dead-flat `Z = 0`) + raised vector size tag (`S`/`M`/`L`/`XL`)<br>• Real `bambu-studio.exe --slice 1` gate (`0.20mm Standard @BBL P2S`, `0` supports, `no_brim`) parsing `result.json` + `.gcode` for exact print time, grams, and zero warnings. |
| **`wearable_ergo_v2.py`** | Unified public API facade & CLI (`WearableErgoEngine`) | Single drop-in orchestration surface (`audit_mask`, `refit_mask`, `build_and_audit_articulated_suite`, `generate_and_slice_fit_ring`, CLI subcommands). |
| **`benchmark_wearable_ergo.py`** | Automated real-Drive benchmark suite + compact `1600×1200` 2×2 Blender OPTIX Cutaway Visual Critic | Benchmarks Raw Tripo Dottore (4.82M-tri raw -> cached 100k working mesh), Jester Mask, Abyss Mage Mask, Elbow Cop, Shoulder Pauldron, and 3 Universal Fit-Test Rings; renders 4-panel cutaway critic sheet (Sagittal Nose/Glasses/Breathing, Axial Cheek/Temple/Strap Bridges, Smooth Translucent FOV Cone + 2D HUD, Lateral `0°→55°→110°` Articulated Flexion + 5 mm Fit Ring). |
| **`test_wearable_ergo_v2.py`** | Automated verification suite (7 tests) | Analytic FOV accuracy vs Möller–Trumbore, synthetic glasses clash detector, multi-scale `S/M/L/XL` Drive mask audits, full Dottore refit QA, `0°→110°` elbow/pauldron zero-collision sweep, real Bambu Studio CLI Fit-Ring gate, and `WearableErgoEngine` facade check. |

---

## 2. Score Trajectory (`R0 → R3`)

Formula: `S = 30 * P1 (Anatomical/Glasses) + 25 * P2 (FOV/Shell Uniformity) + 25 * P3 (Articulated/Fit-Ring) + 20 * P4 (Gemini 2×2 Cutaway Visual Critique)`

| Round | Score `S` | Delta | Decision | P1 (30) | P2 (25) | P3 (25) | P4 Visual (20) | Key Engineering Milestones & Visual Findings |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | **86.170** | +86.170 | KEEP | 0.9766 | 0.8958 | 0.9471 | 0.540 | Full end-to-end green baseline (6/6 pytest, all floor gates pass). Cutaway exposed sparse-scatter temple blocks, spiky FOV sticks, front-only Panel 4 framing, 50% breathing vent, and 11.3–12.6 min fit rings. |
| **R1** | **94.605** | **+8.435** | KEEP | 1.0000 | 0.9435 | 0.9967 | 0.805 | Triangle-rasterized relief, 100% open breathing arch, bilateral strap solver, sleek `1.72 mm` fit rings (**7.17–8.00 min, 2.58–3.48 g**, `0` warnings), smooth FOV cones & lateral flexion camera. Cutaway revealed exact cause of orbital stair-steps: sharp rectangular `r_glass` cliff. |
| **R2** | **98.330** | **+3.725** | KEEP | 1.0000 | 0.9632 | 1.0000 | 0.9625 | **$C^\infty$ harmonic obstacle-clearing glasses envelope** erased rectangular brick imprints; **pupil-originated optical frustum eye cutters** lifted Binocular FOV `57.0% → 70.6%` & wall uniformity to `0.9856` (`0.16%` thin spots, `0%` lumps); Elbow & Pauldron both hit `0.0 mm^3` clash & `0.0°` exposed gap; Panel 4 cleanly unclipped. |
| **R3** | **98.587** | **+0.257** | **KEEP (CHAMPION)** | 0.9838 | 0.9789 | 1.0000 | 0.980 | Expanded peripheral sightline cone (`43.1% → 60.6%` peripheral, `71.0%` bino, `74.0%` downward stairs, `70.3%` combined), topology-certified bilateral strap-bridge solver (`+2` exact genus lock), final $C^2$ harmonic pass eliminated last temple micro-ripple. Triggered **`STOP_CONVERGED`** (`98.59 >= 90.0`, gain `+0.26 < 2.0`). |

---

## 3. Peak Champion (`R3`) Real-Benchmark Telemetry

- **Raw Tripo Dottore Refit (`M`, Glasses-Compatible):**
  - Topology: **Closed 2-Manifold (`0` open, `0` non-manifold, `0` degenerate, `1` island)**
  - Mannequin Collision: **`0.0000 mm^3`** | Eyeglasses Keep-Out Collision: **`0.0000 mm^3`** (`min_clearance = 2.77 mm`)
  - Sightline FOV: **Binocular `70.96%`**, **Combined `70.27%`**, **Peripheral `60.60%`**, **Downward Stairs `73.99%`**
  - Breathing Vent Open: **`100.0%`**
  - Wall Thickness Uniformity: **`median = 3.25 mm`**, **`IQR = 1.30 mm`**, **`thin_spot (<1.8mm) = 0.33%`**, **`lumps (>6.5mm) = 0.00%`**, **`uniformity_score = 0.9769`**
  - Hidden Blind Inner Strap Bridges: **`2` symmetric bridges**, **`genus 2 → 4` (`+2` exact genus lock)**
- **Read-Only Finished Drive Mask Audits (`M`):**
  - `MW_304B` Jester Mask: `0.0000 mm^3` head clash, `0.0000 mm^3` glasses clash (`2.85 mm` min clearance), `100%` breathing vent, `25.25%` combined FOV / `39.72%` peripheral FOV
  - `MW_310` Abyss Mage Mask: `0.0000 mm^3` head clash across `S / M / L / XL`, `54.76%` combined FOV / `79.60%` downward FOV (correctly flagged `glasses_compatible = False` due to `8,258 mm^3` narrow-temple glasses overlap!)
- **Articulated Multi-Lame Flexion (`0°, 25°, 50°, 75°, 95°, 110°`):**
  - 5-Lame Elbow/Knee Cop: **`0.0000 mm^3`** lame-to-lame, **`0.0000 mm^3`** lame-to-limb, **`0.0°`** exposed gap, 5/5 watertight STLs
  - 4-Lame Shoulder Pauldron: **`0.0000 mm^3`** lame-to-lame, **`0.0000 mm^3`** lame-to-limb, **`0.0°`** exposed gap, 4/4 watertight STLs
- **Universal 5.0 mm Fit-Test Rings (Real Bambu Studio CLI, `0.20mm Standard @BBL P2S`, `0` supports, `no_brim`):**
  - Refitted Dottore `M`: **`7.32 min`**, **`2.47 g`**, **`0.000 mm` contour dev**, `0` warnings, watertight
  - Jester Mask `M`: **`7.17 min`**, **`2.98 g`**, **`0.000 mm` contour dev**, `0` warnings, watertight
  - Forearm Bracer `L`: **`7.98 min`**, **`3.48 g`**, **`0.000 mm` contour dev**, `0` warnings, watertight
- **Peak Visual Critic Sheet:** `_local_blitz_staging/sprint_07_wearable_ergo/round_R3/cutaway_critic_R3.png`

---

## 4. Why Stopped

`circuit_breaker.py` returned **`STOP_CONVERGED`** after `R3`:
- All hard floor gates passed (`7/7` pytest green, `0.0 mm^3` collisions across all masks & articulated flexion angles `0°→110°`, 100% watertight STLs, all Fit-Test Rings `< 8 min` & `< 3.5 g` with `0` Bambu warnings).
- Best score **`98.587`** exceeded target `90.0` with last marginal gain `+0.257 < 2.0` pts.

---

## 5. Exact Graduation Instructions (Integration Pass)

When promoting this sprint into the canonical `cosplaydad/` package:
1. **Copy core library modules** into `cosplaydad/cad/ergonomics/`:
   - `mask_ergonomics.py` -> `cosplaydad/cad/ergonomics/mask_ergonomics.py`
   - `articulated_lame_forge.py` -> `cosplaydad/cad/ergonomics/articulated_lame_forge.py`
   - `universal_fit_ring.py` -> `cosplaydad/cad/ergonomics/universal_fit_ring.py`
   - `wearable_ergo_v2.py` -> `cosplaydad/cad/ergonomics/__init__.py` (re-exporting `WearableErgoEngine` & all public helpers)
2. **Expose CLI subcommand** under `cd3d` (`cosplaydad/cli.py`):
   - `cd3d ergo audit-mask <stl> --size M`
   - `cd3d ergo refit-mask <raw_stl> <out_stl> --size M --wall 3.4`
   - `cd3d ergo fit-ring <stl> <out_stl> --mode auto --tag M`
3. **Promote unit tests**:
   - Move `test_wearable_ergo_v2.py` -> `tests/test_wearable_ergo_v2.py` (update imports to `cosplaydad.cad.ergonomics.*`, mark Drive-dependent tests with `@pytest.mark.skipif(not path.is_file(), ...)` — already gracefully guarded!).
4. **Update `cosplay-mask-ergonomics` & `armor-forge` skills** with the new `cd3d ergo` fit-audit, FOV raycast, and 8-minute Universal Fit-Test Ring workflow.
5. **Archive sprint**: move `labs/active/sprint_07_wearable_ergo/` -> `labs/archive/sprint_07_wearable_ergo/` after tests pass in `tests/`.
