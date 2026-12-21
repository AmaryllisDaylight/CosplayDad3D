# Programmatic Cosplay Dagger Forge Lab (`labs/active/dagger_forge_lab/`)

> **Goal:** Prove zero-Tripo programmatic 3D cosplay weapon forging by adapting our EmberCore Staff CAD SDK (`cosplaydad.cad.libs.*`) across **7 visually-audited R&D rounds (`R01 -> R07`)** against 10 rendered concept references (`C01–C10`), then applying the matured V7 SDK to forge **10 wildly distinct brand-new original daggers (`N01–N10`)** gated by a ruthless 3-critic visual jury (`v1 -> v2 -> v3`).

## 1. Google Drive Asset Vault (`06_Parametric_Suites/07_Cosplay_Dagger_Forge_Lab/`)
- **`Flipbook/`** — Single flat arrow-key gallery containing:
  - `00_Concept_Board_10_Daggers.jpg` (`5×2` reference board `C01–C10`)
  - `01_Evolution_Board_R01_to_R07.jpg` (`4×8` visual evolution across all 7 rounds)
  - `01_R01..R07_Audit_Sheet.jpg` (side-by-side Concept vs 3-Panel Cycles Audit for every round)
  - `02_New_Daggers_10_Gallery_Board.jpg` (`5×2` final V3 gallery of all 10 original daggers)
  - `03_N01..N10_*_AuditCard.jpg` (full 3-panel Hero Bronze / Honest Matte Clay / Hilt Macro cards)
- **`STLs/`** — All 28 R01–R07 iteration STLs + all 10 final `N01–N10` watertight STLs (`open=0, nm=0, deg=0, isl=1`).

## 2. 7-Round Development Progression (`R01 -> R07`, Honest Ruthless Visual Audits)

| Benchmark (vs Concept) | R01 | R02 | R03 | R04 | R05 | R06 | **R07** | Total Leap |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`B1_Cathedral`** (vs `C01`) | 4.4 | 6.0 | 6.5 | 6.9 | 7.5 | 8.0 | **8.4** | **`+4.0`** |
| **`B2_NorseSeax`** (vs `C03`) | 4.8 | 5.9 | 6.2 | 7.1 | 7.6 | 7.9 | **8.3** | **`+3.5`** |
| **`B3_Clockwork`** (vs `C05`) | 4.3 | 6.1 | 6.8 | 7.4 | 7.9 | 8.5 | **8.9** | **`+4.6`** |
| **`B4_AbyssalBone`** (vs `C07`) | 4.5 | 5.5 | 5.7 | 6.0 | 6.8 | 7.5 | **7.7** | **`+3.2`** |
| **Suite Average** | **4.50** | **5.88** | **6.30** | **6.85** | **7.45** | **7.98** | **8.33** | **`+3.83`** |

## 3. 10 Brand-New Original Daggers (`N01–N10` — Jury-Iterated `v1 -> v2 -> v3`)
*Head Art Director V3 Gallery Grade: **`9.5 / 10` — APPROVED FOR RELEASE** (`10/10` watertight `open=0, nm=0, deg=0, isl=1`, zero clones, zero duds).*

| ID | Dagger Name | Archetype / Silhouette | v1 | v2 | **v3 Final** | Tris | Dims (mm) | Verdict |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`N09`** | Cathedral Trident Sai | Forked 3-Prong Gothic Flying-Buttress Sai | 8.1 | 9.1 | **9.1** | 75,342 | `112×37×437` | **LOCKED** |
| **`N04`** | Rivendell Sylvan Kris | Asymmetric 3.5-Lux Serpentine Elven Kris | 8.4 | 8.8 | **8.8** | 59,328 | `101×39×419` | **LOCKED** |
| **`N05`** | Obsidian Wyrmfang Kukri | Forward-Bent Heavy Kukri + 70/30 Dragon Scales | 6.5 | 7.2 | **8.7** | 45,306 | `107×41×415` | **LOCKED** |
| **`N07`** | Aether Chronometer Cinquedea | 70mm Broad 3→2→1 Fuller Blade + Open Chronometer | 6.8 | 8.3 | **8.7** | 61,564 | `157×35×429` | **LOCKED** |
| **`N02`** | Kraken Abyssal Karambit | Curved Hawkbill Claw + Coiled Tentacle Finger-Ring | 7.6 | 8.2 | **8.6** | 47,170 | `149×33×345` | **LOCKED** |
| **`N06`** | Highland Valkyrie Dirk | Single-Edge Scalloped-Spine Dirk + Darboux Plait | 7.1 | 8.5 | **8.5** | 106,132 | `88×42×423` | **LOCKED** |
| **`N10`** | Briarheart Living-Root Athame | Open-Cage Twisted Root Grip + Briarheart Gem Leaf | 7.4 | 8.1 | **8.5** | 42,266 | `104×37×425` | **LOCKED** |
| **`N08`** | Cyber-Ronin CNC Tanto | Machined *Kisaki* Tanto + 3D *Tsuka-Ito* + *Kashira* | 6.2 | 6.7 | **8.4** | 45,932 | `84×38×427` | **LOCKED** |
| **`N01`** | Solar Eclipse Katar | Open H-Frame Twin-Bar Punch-Dagger + Solar Blade | 6.8 | 7.5 | **8.2** | 59,288 | `136×32×419` | **LOCKED** |
| **`N03`** | Seraphim Flamberge Main-Gauche | 5-Wave Diamond Flamberge + Wing & Halo Parrying Guard | 7.7 | 7.9 | **8.2** | 67,548 | `148×51×425` | **LOCKED** |

## 4. Permanent Programmatic Weapon CAD Laws Distilled
1. **No Cookie-Cutter Blade Drill Holes:** Sculpt blade drama through diverging architectural fullers (`3→2→1`), hollow-ground/chisel *shinogi* bevels, embossed/chiseled rune channels, spine scallops, and raised creeping ricasso vines — reserve pierced apertures strictly for framed focal architecture (lancets, solar eclipse bezels).
2. **Elliptical Grip Carrier (`DaggerGripCarrier`) + Recessed Flat Straps:** Real weapon handles are oval/waisted (`rx > ry`). Wrapping flat-beveled Darboux interlace (`thk=1.65 mm`), proud 70/30 kite scales (`thick=2.8 mm`), clustered colonnettes, or *tsuka-ito* diamond wraps tucked inside flared forged clamping bolsters eliminates both "broomstick pipes" and "puffy noodles".
3. **No Keychain-Ring Pommels or Clipped Gears:** Anchor every weapon with a silhouette-defining sculptural pommel (spire lantern, Migration boat-cap, 3D armillary sphere, thistle crown, solid glass-breaker *kashira*, converging root pod) and seat gears inside real open-frame watch bezels with 4–5 distinct Z-parallax planes.
4. **Two-Stage Fair-Then-Union Organic Rule:** Keep volumetric SDF (`build_smax_organic_skeleton`) smooth on organic webbing/joints (`flute_amp=0.0`), then union crisp post-Taubin anatomical `carinae`, faceted bevel blades, and razor talons (`tip >= 1.2 mm` for FDM durability).
5. **Surgical Surface Containment:** Keep hammer-peen dimples `>= 3.5 mm` inside blade edges so forged silhouettes remain razor-true; verify `open=0, nm=0, deg=0, isl=1` + physical full-tang overlap across every assembly.
