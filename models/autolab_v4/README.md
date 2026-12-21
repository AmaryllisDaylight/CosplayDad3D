# Graduated AutoLab V4–V8 Production Builders (`models/autolab_v4/`)

Self-contained, zero-Tripo programmatic CAD champion builders graduated from the AutoLab V4–V8 campaign (importing strictly from `cosplaydad.*`):

| Script | Deliverable | Verified Highlight |
| :--- | :--- | :--- |
| `build_gothic_reliquary_dagger_v8.py` | **Gothic Cathedral Reliquary Dagger (AutoLab V8 2D-to-3D Hybrid)** | `8.3 Flash / 8.0 Senior Pro` Blind Championship Winner, `95.70%` Sil-IoU, `56.47` Interior CV (`+23.8` over hand-coded `R06`), sleek distal `90°` taper, `0/0/0/1` (`~591k` tris) |
| `build_embercore_lantern.py` | **EmberCore Illuminated Arcane Lantern** (13–15 parts, 7 material-pure Bambu plates) | `9.2 Pro / 9.6 Flash` peak (`V6.1: 9.0P / 9.2F`), `13/13` zero-support, `0` `cd3d qa` failures, `1.64 mm` PETG diffuser, `28 mm` `COSPLAY / DAD 3D` shield |
| `build_weapon_kits.py` | **`A1` Dwarven Axe & `S2` Greatsword Bambu `256 mm` `.3mf` Kits** (15 & 19 parts) | Unanimous `9.0 / 10` (`INDISTINGUISHABLE`) Blind Seam Invisibility, continuous steel spine rods, `0` `cd3d qa` failures |
| `build_m1_lantern.py` | **Hinged Gothic Reliquary Lantern** (7 moving watertight bodies) | `45°` conical print-in-place captive hinge (`0.435 mm` gap), C-flex spring latch, `0.000000 mm³` overlap across 3 poses |
| `build_m2_astrolabe.py` | **Clockwork Steampunk Planetary Astrolabe** (15 moving watertight bodies) | `30T / 3×36T / 102T` planetary gear train + `45°` bevel winding crown, `10/10` clearances PASS, `0.000000 mm³` overlap |
| `build_m3_gauntlet.py` | **Articulated Milanese-Gothic Plate Gauntlet** (19 moving watertight bodies) | Open-lumen bilateral cheek pivots + Almain sliding slots + hollow `2.2 mm` glove liner, `16/16` clearances PASS |

## Multi-Round Sculptural Foundries (Re-Runnable in `labs/archive/autolab_rd/`)
The chained multi-round sculptural labs remain intact and re-runnable via `python labs/archive/run_archived.py ...`, while all reusable geometry math lives permanently in `cosplaydad/cad/parts/`:
- **Curved Weapons & Selective Micro-Finishing (`V1 8.4P/8.7F`, `S2 8.3F`, `E1 7.8P/8.2F`, `A1 8.3F`):** `labs/archive/autolab_rd/autolab_v4_finish/` + `cosplaydad.cad.parts.selective_finish`
- **Wearable Ergonomic Armor (`H1`, `P1`, `M1` — `0.0000 mm³` mannequin clash, 4 formats):** `labs/archive/autolab_rd/autolab_v4_wearable/` + `cosplaydad.cad.parts.wearable_armor`
- **Twisted Botanical & Arcane Lighting (`P3 9.0F/7.5P`, `P2 8.1F`, `P1` — `1.64 mm` diffusers):** `labs/archive/autolab_rd/autolab_v4_botanical/` + `cosplaydad.cad.parts.arcane_botanical`
- **Organic & Smithsonian CC0 Osteology Hybrid (`O3 9.1F/8.1P` AB, `O2`, `O1`):** `labs/archive/autolab_rd/autolab_v4_organic/` + `cosplaydad.cad.parts.organic_sculpt`
- **Doubly-Curved Cosplay Shields (`SH1–SH3`, `96.4–99.1%` Sil-IoU):** `labs/archive/autolab_rd/autolab_v4_shields/` + `cosplaydad.cad.parts.shields`
- **AutoLab V8 2D-to-3D Relief, Hybrid Fusion & Interior CV Benchmarks:** `labs/archive/autolab_v8_2d_to_3d_tools_rd/` + `cosplaydad.cad.parts.{image_relief,hybrid_relief_fusion}` + `cosplaydad.labs.autolab.interior_diff`
