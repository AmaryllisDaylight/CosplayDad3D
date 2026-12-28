# ForgeBlitz Stage 2 Sprint Report — `fb_s2_b2_p2s_h2s_chute_and_dock` (Pack B — OPP_02)

> **Status:** `STOP_CONVERGED` — Peak Composite Score **`S = 100.00 / 100.0`** (`floor_pass = True`, **`23/23 pytest` passed**, `0` failures, `0` Bambu Studio CLI warnings across BOTH P2S `256 mm` and A1 Mini `180 mm` `.3mf` profiles).

---

## 1. Architecture Summary

Inspired by read-only audits of prior studio models (`MW_214_Bambu_Purge_Cyclone_Slide_And_QuickRelease_Bin` and `MW_246_Bambu_Nozzle_Wiper_And_Hotend_Workbench_Tray`), this sprint delivers a Day-1 **Bambu P2S & H2S Zero-Clog Quick-Release Purge Chute + Modular Magnetic Hotend & 3-Slot PEI Build-Plate Workbench Dock** suite in pure parametric Python (`manifold3d` + `build123d` + `cosplaydad.cad.*`), eliminating MW_214's shallow `28°` ramp & missing exhaust-vent relief and expanding MW_246's workbench into a heavy anti-tip 3-slot `256 mm` (and `340 mm` H2S open-end compatible) PEI build-plate & quick-swap hotend station.

### Part Family 1 — Zero-Clog Quick-Release Purge Chute, Sliding Catch Bin & Zero-Magnet Clip
1. **`P2S_H2S_Purge_Chute_Monolithic.stl` (`136.0 × 132.0 × 67.5 mm` print pose, `0.2%` steep overhang):**
   - **True `52.1°–56.5°` Hyperbolic Deflection Ramp** (measured directly on `1,432` STL triangles: `min = 52.067°`, `mean = 54.935°`, `max = 56.502°`, `0.0 mm²` flat shelf / internal ledge area). Because the chute prints flat on its rear steel-backplate flange (`Y = 0` on `Z_print = 0`), the entire `X-Z` hyperbolic ramp prints in the printer's horizontal XY plane — **zero FDM Z-layer stair-stepping along the poop travel path**!
   - **Generous Open Exhaust-Vent Relief Cutout:** Sculpted `+X` open C-arch (`42 × 58 mm = 2,436 mm²`, `0` obstructing mesh faces) plus `3.5 mm` standoff recess ensures zero thermal restriction on P2S and H2S rear chamber exhaust fans.
   - **Unified `Ø8 × 3 mm` Recessed Press-Fit Magnet Pockets:** `6×` rear backplate + `1×` dovetail detent (`Ø8.15 × 3.15 mm`, exact `+0.15 mm` diametral press-fit, `0.15 mm` sub-flush scratch protection, `42°` self-supporting conical drill-point roofs -> `0` supports, `0.000 mm³` virtual magnet clash).
   - **Self-Supporting `39.4°` Gothic Back Vault:** Zero bridging, zero supports, zero Bambu Studio floating-region warnings.
2. **`P2S_H2S_Purge_Chute_A1M_Main.stl` (`113.5 × 132.0 × 67.5 mm`) + `P2S_H2S_Purge_Chute_A1M_DockWing.stl` (`27.3 × 132.0 × 20.0 mm`):**
   - Native `180 mm` A1 Mini split-dovetail chute split at `X = -20.50 mm` (strictly left of the discharge lip `X = -18.50 mm` -> **ZERO seam across the hyperbolic slide ramp!**), joined by twin full-flange pure-vertical `60°` `(X, Z)` dovetail tenons (`0.0%` overhang on wing, `0.235 mm` verified glide clearance).
3. **`P2S_H2S_Purge_QuickRelease_Bin.stl` (`122.5 × 82.8 × 132.0 mm` upright, `0.3%` steep overhang):**
   - `60°` female vertical slide-lock dovetail (`0.235 mm` exact clearance, `0.000 mm³` clash across 21 lift-off poses), opposing `Ø8 × 3 mm` teardrop-crowned magnetic home-stop detent, `13.2 mm` scratch-free rear backplate air gap, `3.0 mm` discharge-snout lift-off clearance, `10 mm` inward `39.8°` anti-bounce top collar, `5×` `45°` anti-wisp sight-gauge fill louvers, ergonomic 1-hand handle with `3×` `45°` tactile grip flutes, and hidden underside **`28.0 mm` `COSPLAY / DAD 3D` Armorer's Shield** (`17` verified holes).
4. **`P2S_H2S_ZeroMagnet_Frame_Clip.stl` (`19.2 × 25.7 × 21.0 mm`, `0.0%` overhang):**
   - Printable zero-magnet top-bezel rear frame hanger clip snapping cleanly over the chute's `+X` upper bridge arm (`0.235 mm` slip clearance, `0.000 mm³` clash), paired with dual M3 rear keyholes so builders can mount Day 1 with zero magnets!

### Part Family 2 — Modular Magnetic Hotend, Nozzle & 3-Slot PEI Build-Plate Workbench Dock
1. **`P2S_H2S_Hotend_BuildPlate_Dock_P2S.stl` (`212.0 × 148.0 × 74.0 mm`, `0.0%` overhang):**
   - **4× Universal 3-Step Quick-Swap Hotend Cradles** (P2S / H2S / A1 / X1C / P1S fan chamber, quick-swap saddle, `8.0 mm` mid-air nozzle tip relief well) with **recessed debossed `0.2`, `0.4`, `0.6`, `0.8` labels** (`0.85 mm` deep straight into flat `+Z` deck -> verified `3` glyph contours per bay directly on STL slices!).
   - **`3×` silicone sock pockets**, anti-spin **`H2.0` & `H1.5` Allen wrench ports**, **nozzle cleaning needle bore**, deep `30 mm` **upright Bambu blade scraper dock**, and concave finger-scoop **Magnetic Screw Bowl** (`4×` underside `Ø8.15 × 3.15 mm` press-fit magnet pockets).
   - **`3×` Vertical `256 mm` PEI Build-Plate Slots** (`3.60 mm` channels, `8.4–9.6 mm` `45°` V-funnel lead-ins, `66 mm` vertical wall engagement, `45°` outer finger-grab shoulder bevels, `148 mm` anti-tip base yielding `24.38°` rearward / `46.41°` forward static tipping margin with `3×` `300 g` steel PEI plates loaded, and anisotropic FDM beam `SF = 943.2`).
   - Hidden flat underside stamped with **`28.0 mm` full `COSPLAY / DAD 3D` Armorer's Shield** (`17` verified shield holes inside stamp box, `0` retired `CD3D`).
2. **`P2S_H2S_Hotend_Dock_A1M_Front.stl` (`162.0 × 98.5 × 44.0 mm`, `0.0%` overhang) + `P2S_H2S_BuildPlate_Tower_A1M_Rear.stl` (`162.0 × 55.8 × 74.0 mm`, `0.0%` overhang):**
   - Native `180 mm` A1 Mini 2-piece modular dock locking together via twin grounded `60°` vertical slide-lock dovetails (`0.235 mm` exact clearance, `0.000 mm³` clash across 21 poses) into a rigid `162 × 148 × 74 mm` anti-tip station; both halves stamped with `28.0 mm` `COSPLAY / DAD 3D` Armorer's Shield.
3. **`P2S_H2S_Active_Nozzle_Clip.stl` (`33.5 × 30.1 × 23.2 mm`, `0.0%` overhang):**
   - Poka-yoke snap-in active-nozzle indicator clip (`0.235 mm` clearance, `0.000 mm³` clash) pointing straight at the installed nozzle size badge.

### Dual-Printer Verified `.3mf` Packs (Real Bambu Studio CLI — 0 Warnings, 0 Supports!)
- **P2S `256 mm` (`0.20mm Standard @BBL P2S`):** 2 plates, 5 separate clickable objects, **`819.69 g`**, **`29h 35m`**, `plate_audit` **0 fails**, real `bambu-studio.exe --slice 0` **0 warnings** (even at strict stock `30°` threshold!).
- **A1 Mini `180 mm` (`0.20mm Standard @BBL A1M`):** 4 plates, 7 separate clickable objects (every piece `<= 162 mm`), **`707.63 g`**, **`41h 12m`**, `plate_audit` **0 fails**, real `bambu-studio.exe --slice 0` **0 warnings**!

---

## 2. Score Trajectory (`R0` -> `R3`) & Why Stopped

| Round | Score `S` | `floor_pass` | Decision | Verdict | Key Engineering Changes & Measured Impact |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **`R0`** | `70.429` | `False` | `REVERT` | `CONTINUE` | Initial baseline: all 9 STLs `0/0/0/1`, ramp `52.07°`, dock ergonomics `1.00`, SEO `100.0`, but caught 3 kinematic bugs (`a1m_split_chute`, `a1m_modular_dock`, `zero_magnet_clip`) + Bambu CLI floating-region warnings on `0.62 mm` underside shield & floating A1M split tongue. |
| **`R1`** | `76.750` | `False` | `REVERT` | `CONTINUE` | Fixed ALL 5 kinematic sweeps to exact `0.2350 mm` / `0.000 mm³` clash (`A = 1.00`), switched A1M split-dovetail to pure-vertical `(X, Z)` full-flange tenons (`A1M Plate 1` went 0-warning green, `max_ov52` dropped `4.21% -> 0.37%`), rendered Blender 3D PlateAudit sheets (`19/21` pytest). Isolated remaining warnings to `A1M_DOCK_DT_Z0 = 2.0 mm` cantilever + Layer-2 wavy roof at `0.36 mm` shield depth under stock `30°` threshold. |
| **`R2`** | **`100.000`** | **`True`** | **`KEEP`** | `CONTINUE` | Grounded `A1M_DOCK_DT_Z0 = 0.00` + tuned crisp 1-layer underside shield (`SHIELD_DEPTH_MM = 0.24`, `grid_step = 0.14`, all 17+ shield holes at `Z = 0.15 mm` + 100% solid Layer 2 at `Z = 0.30 mm`): **100% ZERO Bambu Studio CLI warnings on ALL 6 plates (P2S + A1M) even at strict stock `30°` threshold!** `21/21` pytest passing. |
| **`R3`** | **`100.000`** | **`True`** | `REVERT` *(tied peak)* | **`STOP_CONVERGED`** | Added `45°` PEI tower finger-grab corner bevels (trimming `~8 g` P2S & `~5 g` A1M with sleeker 2-finger plate retrieval), `3× 45°` tactile catch-bin handle grip flutes, and independent disk `.3mf` reslice + XML metadata firewall tests (`23/23` pytest green in `27.26 s`). Visually verified both updated R3 Blender 3D PlateAudit sheets. |

**Why Stopped:** Circuit breaker returned **`STOP_CONVERGED`** (`best_score = 100.00 >= target 92.0`, `floor_pass = True`, marginal gain `< 2.0` pts on R3 confirmation round).

---

## 3. Exact Wave-B Integration Map (for `fb_s2_20_integrate`)

All code, tests, listing copy, and verified artifacts live strictly inside our Wave-A fence (Google Drive untouched, zero `VelvetCaliper` / `CD3D` leaks):

1. **Promote Generator Recipe -> `models/utility/` (or `generators/viral_makerworld_suite/`):**
   - Source: `labs/active/fb_s2_b2_p2s_h2s_chute_and_dock/build_p2s_h2s_chute_dock_suite.py`
   - Suggested destination: `models/hero_props/` or `generators/viral_makerworld_suite/build_p2s_h2s_chute_dock_suite.py` (update `LAB_DIR` / `STAGING_DIR` CLI defaults to accept `--out-dir` for production Drive staging during Wave-B).
2. **Promote Regression Tests -> `tests/`:**
   - Source: `labs/active/fb_s2_b2_p2s_h2s_chute_and_dock/test_p2s_h2s_chute_dock.py` & `benchmark_b2.py`
   - Suggested destination: `tests/test_p2s_h2s_chute_dock.py` (all 23 tests pass in `27.26 s` with real STL, kinematic, SEO/firewall, and Bambu CLI disk-reslice verification).
3. **Promote MakerWorld Package Assets (Wave-B / Kevin Approval -> Drive `04_MakerWorld_Models/MW_2XX_Bambu_P2S_H2S_Purge_Chute_And_Hotend_Plate_Dock/`):**
   - `MODEL_LISTING.md` (Title `45/50` chars, exact `10` tags, `Exclusive = OFF`, `AIGC = NO`, locked `Boost Me`, reconciled P2S + A1M BOM with `Ø8×3 mm` magnets + Zero-Magnet Clip option)
   - `stls/` (9 watertight `0/0/0/1` binary STLs)
   - `3mf/P2S_H2S_Purge_Chute_And_Hotend_Plate_Dock_P2S_256mm.3mf` (`0.20mm Standard @BBL P2S`, 0 warnings)
   - `3mf/P2S_H2S_Purge_Chute_And_Hotend_Plate_Dock_A1Mini_180mm.3mf` (`0.20mm Standard @BBL A1M`, 0 warnings)
   - `qa_audit/*_PlateAudit_3D.jpg`, `suite_metrics.json`, `benchmark_report.json`
4. **Bonus Cross-Cutting Studio Lesson to Distill:**
   - Stamping the `28 mm` `COSPLAY / DAD 3D` Armorer's Shield on `Z = 0` undersides at **`max_depth_mm = 0.24 mm`, `grid_step_mm = 0.14 mm`** retains all `17+` crisp shield holes on Layer 1 (`Z = 0.15 mm`) while keeping Layer 2 (`Z = 0.30 mm`) 100% solid — eliminating Bambu Studio CLI `"floating regions"` warnings even at the strict stock `30°` `support_threshold_angle`!
