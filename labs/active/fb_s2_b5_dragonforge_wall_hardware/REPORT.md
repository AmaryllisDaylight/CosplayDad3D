# ForgeBlitz Stage 2 — Sprint Report: `fb_s2_b5_dragonforge_wall_hardware`

**Mission (Pack B — OPP_09):** Build the **`DragonForge` Gothic Hidden-Cleat Key & Coat Rack Suite** — high-craft dark-fantasy functional wall hardware (direct sequel to `@CosplayDad3D`'s #2 all-time hit `MW_64` Dragon Shield Door Knocker) featuring zero visible screws, zero supports, zero glue, articulated dragon-scale drop-ring accents, and engineered horizontal-grain XY-fiber load strength (`>= 5 kg`).

- **Final Verdict:** **`STOP_CONVERGED`**
- **Peak Champion Score (`S`):** **`98.45 / 100`** (`floor_pass = True`, target `>= 92.0`)
- **Pytest Verification:** **`10 passed, 0 failed`** (`pytest labs/active/fb_s2_b5_dragonforge_wall_hardware -v`)
- **Standing Guardrails:** MakerWorld Exclusive = **OFF**, VelvetCaliper/Nora = **0 bleed**, Foundry Maker's Mark = **Full `COSPLAY / DAD 3D` Armorer's Shield (`>= 20 mm`, 18 holes verified on all 3 plaques, ZERO `CD3D`)**, Google Drive = **100% untouched (read-only)**.

---

## 1. Architecture & Mechanical Engineering Highlights

### A. 2-Stream Zero-Tripo Programmatic CAD (`build_dragonforge_wall_hardware.py`)
1. **Suite Part 1 — Gothic Dragon Crest Key & Leash Rack (`235 × 95 mm` P2S 4-Hook + `170 × 95 mm` A1 Mini 3-Hook):**
   - Multi-tiered pointed Gothic heraldic crest silhouette with stepped `45°` chamfered plinth, raised beveled Gothic border frame, embedded perimeter forged dome rivets (`islands == 1`), and central raised **Dragon-Crest Shield Medallion**.
   - **Dragon-Scale Armor Field (`surface_craft_v2`):** Hybrid `surface_craft_v2.forged_battle_steel` micro-patina + analytical 3D overlapping keeled Gothic dragon scales (`0.4 mm` FDM nozzle morphological survival **`99.0%`**, cliff area **`0.94%`**).
   - **Keyed Bayonet-Dovetail Dragon-Talon Hooks (4× P2S / 3× A1M):** Printed **flat on their side (`Z = 0`)** via exact `mask_buckle.extrude_beveled_slab` (eliminating fan-centroid concave artifacts!) so continuous XY filament loops (`50 MPa`) carry load from the interlocking pallet-rack bayonet root around the curved dragon claw (`SF = 38.55` at `2 kg` static leash/key load; sculpted side fuller flute on `+Z_print` cheek; `8.0 mm` slide-down lock with exact `0.250 mm` clearance & `0.0000 mm³` interference across `21` poses).
   - **Hidden Rear `45°` French-Cleat Wall Bracket (`12.0 mm` Slide-Down, `0.250 mm` Precision Lock):**
     * Male wall cleats (`116 × 18 × 6.4 mm` P2S, `82 × 18 × 6.4 mm` A1M) feature true `45°` top locking bevels, `2×` `#8` horizontal plumb-leveling countersunk screw slots (sub-flush), and engraved `▲ UP ▲` directional chevrons.
     * Blind rear vaulted plaque cavity uses a `45°` self-supporting hipped gable ceiling separated from the front hook mortises by `>= 3.35 mm` solid unbroken plaque wall (`0` overlaps, `0` floating warnings, `0` supports).
     * Wide dead-flat rear `Z = 0` zones (`15,088 mm²` P2S / `10,846 mm²` A1M) accept 3M Command Strips cleanly for zero-hole mounting.
   - **Foundry Maker's Mark:** Full `24.0 × 21.6 mm` `COSPLAY / DAD 3D` Armorer's Shield (`0.36 mm` 2-layer underside V-groove deboss -> `18` crisp holes verified at `Z = 0.15 mm` AND `0` Bambu Studio floating-region warnings!).

2. **Suite Part 2 — Single Heavy-Duty Articulated Dragon-Ring Coat / Prop / Cape Hook (Universal P2S + A1 Mini):**
   - **Gothic Heater-Crest Escutcheon (`96 × 150 × 33.3 mm`):** Matching dragon-scale armor field (`99.6%` 0.4 mm FDM survival), raised octagonal forged strike-anvil medallion echoing `MW_64`, upper hidden `45°` French-cleat pocket (`46 × 18 × 6.4 mm` cleat, `12 mm` slide, exact `0.250 mm` lock), flat rear Command-Strip pads (`8,992 mm²`), and `22.0 × 19.8 mm` `COSPLAY / DAD 3D` Armorer's Shield (`18` holes verified).
   - **Heavy-Duty Side-Printed Cape / Coat / Prop Hook (`18 mm` spine, `56 mm` projection):** Verified via `kinematic_stress.solve_cantilever_stress` at **`5.0 kg` (`50.0 N` conservative static hang load)** -> **`SF = 15.46`** in horizontal XY-fiber orientation (`phi = 0.0°`, `50 MPa`) vs `SF = 5.70` upright (`phi = 90.0°`, `18 MPa`) — a **`2.71×`** anisotropic strength gain!
   - **Captive Articulated Dragon-Scale Drop Ring (`75.0 × 62.2 × 8.7 mm`, 0 Supports, 0 Glue):** Prints dead-flat on `Z = 0` with an integral cylindrical/flat-bottomed top pivot bar (`Ø9.2 mm`) and 13 sculpted dragon-scale perimeter ridges + weighted bottom strike hammer pad. Drops into the escutcheon's open lower bearing saddle and locks **100% captively** when the Heavy Cape Hook slides down `8 mm` above it (`0.369 mm` Goldilocks radial clearance on BOTH `escutcheon|ring` and `hook|ring`, `0.0000 mm³` interference across `0°..95°` 21-pose sweep!).

### B. Dual-Printer Verified `.3mf` Packs (Real Bambu Studio CLI Telemetry)
Both multi-plate `.3mf` kits use standard presets (`4` walls, `25%` gyroid, `enable_support = "0"`, canonical `support_threshold_angle = "42"` easy-peel `standard_020` profile, separate clickable `<object>` per part, embedded 3D isometric thumbnails) and pass **`plate_audit` (`0` failures)** AND **real Bambu Studio CLI `--slice 0` (`0` warnings)**:

| `.3mf` Pack | Preset | Plate 1 | Plate 2 | Total Mass | Slicer Warnings |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `DragonForge_Wall_Hardware_Suite_P2S_256mm.3mf` | `0.20mm Standard @BBL P2S` | 4-Hook Key Rack (6 objs, `188.3 g`, `8h 31m`) | Articulated Coat Hook (4 objs, `118.6 g`, `5h 23m`) | **`306.9 g`** | **`0`** |
| `DragonForge_Wall_Hardware_Suite_A1Mini_180mm.3mf` | `0.20mm Standard @BBL A1M` | 3-Hook Key Rack (5 objs, `133.5 g`, `10h 25m`) | Articulated Coat Hook (4 objs, `114.9 g`, `8h 53m`) | **`248.4 g`** | **`0`** |

---

## 2. Score Trajectory (`R0` -> `R3`) & Circuit Breaker Convergence

| Round | Score `S` | Floor Pass | Decision | P1 (30) | P2 (25) | P3 (25) | P4 (20) | Key Engineering Milestones / Root-Cause Fixes |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | `76.37` | `False` | `REVERT` | `19.50` | `13.75` | `23.12` | `20.00` | Full end-to-end build: all 9 STLs `0/0/0/1`, `SF=16.12` @ 5kg, `0.25mm` cleats, `plate_audit` PASS, SEO/BOM PASS. Exposed concave hook resampling kiss, ring yoke boss clash, 6 floating escutcheon rivets, `0.65mm` underside mark warning, and overexposed/clipped studio render. |
| **R1** | `88.03` | `False` | `REVERT` | **`30.00`** | `15.00` | `23.03` | **`20.00`** | Replaced concave hook loft with `mask_buckle.extrude_beveled_slab`, rebuilt Ring with pure straight cylindrical pivot bar + raised `Z=26.5mm`, embedded rivets deeply (`islands=1`), calibrated `0.36mm` 2-layer underside Maker's Mark (`18` holes, Bambu-clean), upgraded Blender OPTIX dark gunmetal/antique bronze framing. **P1=30/30 & P4=20/20 PERFECT!** Ablation isolated plaque Bambu warning to rear-cleat vs front-mortise Y-overlap + raw template `support_threshold_angle=30`. |
| **R2** | `98.41` | **`True`** | **`KEEP`** | **`30.00`** | **`25.00`** | `23.41` | **`20.00`** | Separated rear cleat pocket & front mortises by `>= 3.35 mm` unbroken solid wall, thickened 235mm upper shoulder wall `>= 5.5 mm`, synced canonical `standard_020` `support_threshold_angle=42` into P2S + A1M `.3mf`s, 2-pass Taubin scale polish. **ALL 14 FLOOR GATES GREEN, 0 BAMBU WARNINGS, 9/9 PYTEST PASS!** |
| **R3** | **`98.45`** | **`True`** | **`KEEP`** | **`30.00`** | **`25.00`** | **`23.45`** | **`20.00`** | Tightened rear French-cleat gable vault to `45.0°` (overhangs dropped to `2.1–2.6%`), refined escutcheon dragon-scale mesh to `0.78 mm`, synced measured `0.37 mm` bearing clearance in `MODEL_LISTING.md`, added rear Command-Strip flat-area test (`10/10` pytest PASS), rendered 48-sample OPTIX proof sheet. **Circuit breaker returned `STOP_CONVERGED` (`98.45 >= 92.0`, `delta = +0.04 < 2.0`).** |

**Why Stopped:** Machine circuit breaker evaluated `STOP_CONVERGED` at R3 (`best_score = 98.453 >= 92.0`, `floor_pass = True`, marginal gain `+0.044 < 2.0`, `10/10` pytest green).

---

## 3. Owned Files & Exact Integration Map for Wave-B (`fb_s2_20_integrate`)

### Code & Tests (`c:\P\CosplayDad3D\labs\active\fb_s2_b5_dragonforge_wall_hardware\`)
- `build_dragonforge_wall_hardware.py` -> **Promote to** `models/hero_props/build_dragonforge_wall_hardware.py` (and optionally promote reusable `build_french_cleat_and_pocket` + `build_keyed_talon_hook_and_mortise` into `cosplaydad/cad/parts/wall_hardware.py` for future `MW_64`/`MW_60` sequels!).
- `test_dragonforge_wall_hardware.py` -> **Promote to** `tests/test_dragonforge_wall_hardware.py` (parameterize `STAGING_DIR` via fixture/env var for CI).
- `benchmark_b5.py` -> Archive to `labs/archive/fb_s2_b5_dragonforge_wall_hardware/` after Wave-B graduation.
- **Note for `cosplaydad/cad/ready_plate_factory.py`:** Consider syncing `pack_3mf.QUALITY_PROFILES["standard_020"]`'s `support_threshold_angle="42"` & `tree_slim` defaults inside `_load_printer_project_settings(...)` so all future `ready_plate_factory` `.3mf` kits inherit the studio `42°` threshold automatically (currently synced cleanly via `_apply_studio_standard_020_settings()` inside our sprint module).

### Verified Staging Deliverables (`c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b5_dragonforge_wall_hardware\`)
Ready for Wave-B / Kevin Drive promotion into `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_XX_DragonForge_Gothic_Key_And_Coat_Rack\`:
- `stls/` — All 9 watertight `0/0/0/1` print-oriented STLs (`4Hook` P2S plaque & cleat, `3Hook` A1M plaque & cleat, `TalonHook`, `CoatHook` escutcheon, heavy talon, articulated dragon ring, coat cleat)
- `3mf/DragonForge_Wall_Hardware_Suite_P2S_256mm.3mf` (`0.20mm Standard @BBL P2S`, 2 plates, 0 supports, 0 warnings)
- `3mf/DragonForge_Wall_Hardware_Suite_A1Mini_180mm.3mf` (`0.20mm Standard @BBL A1M`, 2 plates, 0 supports, 0 warnings)
- `DragonForge_Studio_Proof_Sheet.png` (48-sample 4-panel Blender OPTIX museum proof sheet — visually inspected!)
- `DragonForge_Wall_Hardware_Suite_P2S_256mm_PlateAudit_3D.jpg` & `A1Mini_180mm_PlateAudit_3D.jpg` (3D build-plate orientation sign-off sheets — visually inspected!)
- `MODEL_LISTING.md` (SEO/BOM/Exclusive=OFF/Boost-Me verified) & `benchmark_report.json`
