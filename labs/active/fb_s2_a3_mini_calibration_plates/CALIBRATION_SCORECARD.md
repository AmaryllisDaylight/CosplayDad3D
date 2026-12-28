# GrimDad Miniature Calibration Lab Scorecard (2.1.0-R3)

- **Listing Title:** `Mini FDM Calibration 3-Plate Kit 32mm | GrimDad` (47 chars)
- **MakerWorld Exclusive:** OFF | **Brand Mark:** Full `GrimDad` Wordmark ONLY (zero monogram marks)
- **Tags (10):** `grimdad, miniature, calibration, tabletop, 32mm, fdm, supports, tolerance, bases, testplate`

## Verified Dual-Printer Build Plates (Standard Bambu Presets)

| Plate | Contents | Objects | P2S (`0.20mm Standard @BBL P2S`) | A1 Mini (`0.20mm Standard @BBL A1M`) |
| :--- | :--- | :---: | :---: | :---: |
| **Plate 1 - Support Matrix 02mm** | 6 tilted sculptures (`T30..N6`), tree supports ON | 6 | 49.7 min / 9.0 g | 42.0 min / 9.1 g |
| **Plate 2 - Keyed Joint Ladder** | 6 mated pairs (`08..22`), D-key 1.2mm + Cross 1.5mm | 12 | 34.7 min / 10.0 g | 29.5 min / 10.3 g |
| **Plate 3 - GrimDad Mark Swatch** | 12 base pucks (32/40mm) + 6.2x2.2mm magnets | 1 | 63.2 min / 24.2 g | 58.3 min / 24.8 g |
| **TOTAL (3-Plate Session)** | Full house calibration suite | **19** | **147.6 min / 43.3 g** | **129.8 min / 44.3 g** |

> **0.2 mm Nozzle Switchover Note:** Open the verified `.3mf`, switch printer preset to `0.2 nozzle` (`0.08 mm` layer height, `3` walls, max volumetric speed `<= 2.0 mm3/s`, tree slim supports `38 deg`, top Z distance `0.10 mm`, `0` top interface layers) and re-slice Plates 1-3 to lock your permanent 0.2 mm Tier-D miniature profile.

---

## Plate 1 — Support-Tuning Matrix (`T30, T38, T45, N4, N5, N6`)
Acceptance gate: **flush-cutter removal <= 5.0 min**, **front face/chin/hand scars = 0**, **0 broken blades/hands**.

| Label | Group | Tilt (deg) | Sacrificial Nub Tip (mm) | Removal Time (min) | Front Scar (0-5) | Cape Hem (0-5) | Nub Snap (0-5) | Breaks? |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`T30`** | tilt_sweep | 30 | 0.50 | `[  ]` | `[ /5]` | `[ /5]` | `[ /5]` | `[Y/N]` |
| **`T38`** | tilt_sweep | 38 | 0.50 | `[  ]` | `[ /5]` | `[ /5]` | `[ /5]` | `[Y/N]` |
| **`T45`** | tilt_sweep | 45 | 0.50 | `[  ]` | `[ /5]` | `[ /5]` | `[ /5]` | `[Y/N]` |
| **`N4`** | nub_sweep | 38 | 0.40 | `[  ]` | `[ /5]` | `[ /5]` | `[ /5]` | `[Y/N]` |
| **`N5`** | nub_sweep | 38 | 0.50 | `[  ]` | `[ /5]` | `[ /5]` | `[ /5]` | `[Y/N]` |
| **`N6`** | nub_sweep | 38 | 0.60 | `[  ]` | `[ /5]` | `[ /5]` | `[ /5]` | `[Y/N]` |

---

## Plate 2 — Asymmetric Keyed-Joint Clearance Ladder (`08..22`)
Each pair tests BOTH **1.2 mm chiral D-key** and **1.5 mm asymmetric cross-key** (`0.000 mm^3` CAD interference verified via `kinematic_stress`).
Grade each pair: `FUSED` / `PRESS` / `SNUG_CA` (house target!) / `SLIP` / `LOOSE`.

| Label | Target Radial Gap (mm) | CAD `d_min` (mm) | CAD Interference | Wrong-Way Blocked? | D-Key 1.2mm Fit | Cross-Key 1.5mm Fit | House Pick? |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`08`** | 0.08 | 0.0799 | 0.000 mm3 | YES | `[     ]` | `[     ]` | `[ ]` |
| **`10`** | 0.10 | 0.0999 | 0.000 mm3 | YES | `[     ]` | `[     ]` | `[ ]` |
| **`12`** | 0.12 | 0.1199 | 0.000 mm3 | YES | `[     ]` | `[     ]` | `[ ]` |
| **`15`** | 0.15 | 0.1499 | 0.000 mm3 | YES | `[     ]` | `[     ]` | `[ ]` |
| **`18`** | 0.18 | 0.1798 | 0.000 mm3 | YES | `[     ]` | `[     ]` | `[ ]` |
| **`22`** | 0.22 | 0.2198 | 0.000 mm3 | YES | `[     ]` | `[     ]` | `[ ]` |

---

## Plate 3 — Full `GrimDad` Wordmark Underside Deboss Swatch (`12` Cells)
Source PNG SHA-256: `e49a63511a3b0e58...` | Upright PEI-Flip Correlation: **0.868** | Magnet Pockets: `6.2 x 2.2 mm` (all 12 verified).

| Cell | Base Dia | Wordmark W | V-Groove Depth (CAD) | 0.2mm Nozzle Survival | 0.4mm Nozzle Survival | PEI Legibility (0-5) | 6x2 Magnet Fit |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`W18_D36`** | 32 mm | 18 mm | 0.36 mm (0.36) | 99.0% | 64.7% | `[ /5]` | `[PASS/FAIL]` |
| **`W22_D36`** | 32 mm | 22 mm | 0.36 mm (0.36) | 99.5% | 85.0% | `[ /5]` | `[PASS/FAIL]` |
| **`W26_D36`** | 40 mm | 26 mm | 0.36 mm (0.36) | 99.6% | 95.9% | `[ /5]` | `[PASS/FAIL]` |
| **`W32_D36`** | 40 mm | 32 mm | 0.36 mm (0.36) | 99.8% | 98.0% | `[ /5]` | `[PASS/FAIL]` |
| **`W18_D44`** | 32 mm | 18 mm | 0.44 mm (0.44) | 99.1% | 68.2% | `[ /5]` | `[PASS/FAIL]` |
| **`W22_D44`** | 32 mm | 22 mm | 0.44 mm (0.44) | 99.5% | 89.7% | `[ /5]` | `[PASS/FAIL]` |
| **`W26_D44`** | 40 mm | 26 mm | 0.44 mm (0.44) | 99.7% | 96.4% | `[ /5]` | `[PASS/FAIL]` |
| **`W32_D44`** | 40 mm | 32 mm | 0.44 mm (0.44) | 99.8% | 98.1% | `[ /5]` | `[PASS/FAIL]` |
| **`W18_D56`** | 32 mm | 18 mm | 0.56 mm (0.56) | 99.1% | 73.9% | `[ /5]` | `[PASS/FAIL]` |
| **`W22_D56`** | 32 mm | 22 mm | 0.56 mm (0.56) | 99.5% | 92.4% | `[ /5]` | `[PASS/FAIL]` |
| **`W26_D56`** | 40 mm | 26 mm | 0.56 mm (0.56) | 99.6% | 96.5% | `[ /5]` | `[PASS/FAIL]` |
| **`W32_D56`** | 40 mm | 32 mm | 0.56 mm (0.56) | 99.8% | 98.4% | `[ /5]` | `[PASS/FAIL]` |

---

## Print-Back Calibration Sign-Off
- [ ] Photograph Plate 1 **on the bed with tree supports still attached** before removal.
- [ ] Record physical results into `calibration_scorecard.json` and run `compute_house_profile_from_scorecard()` to lock the permanent GrimDad House Miniature Profile.
- [ ] Winner (0.2 mm nozzle): Tilt `___ deg` | Nub `___ mm` | Joint Gap `___ mm` | Wordmark `___ mm x ___ mm`.
- [ ] Winner (0.4 mm nozzle): Tilt `___ deg` | Nub `___ mm` | Joint Gap `___ mm` | Wordmark `___ mm x ___ mm`.
