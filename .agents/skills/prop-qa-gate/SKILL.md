---
name: prop-qa-gate
description: >-
  Enforces @CosplayDad3D mechanical, structural, optical, and Bambu Studio `.3mf` build-plate QA rules for all multi-part props, lanterns, weapons, lamps, and viral mechanical kits. Covers structural necks, Goldilocks clearances, `1.64 mm` diffusers, Foundry Maker's Mark (`COSPLAY / DAD 3D`), v2.0 mask buckle, and mandatory 3D plate audits.
  Trigger before declaring ANY multi-part prop, lantern, lamp, mechanical kit, or `.3mf` file ready to print or publish.
---

# `prop-qa-gate` Skill

## 1. Mandatory Pre-Print & 3MF Audit Gates
1. **Structural & Tolerance QA:** Run `cd3d qa <model_or_dir>` (`cosplaydad.cad.preprint_qa`) until **0 failures** remain.
2. **Build-Plate Orientation & Separate-Object `.3mf` Gate:**
   - Pack large multi-plate props at **`0.20mm Standard @BBL P2S`** (`pack_3mf` default `quality="standard_020"` — stronger Z-layer adhesion & ~2× faster than `0.12 mm`; reserve `high_012` for tiny jewelry/miniatures).
   - **Mandatory `0.20 mm` Easy-Peel Tree Support Standard (Studio Rule):** Whenever supports are enabled on `0.20 mm` layers, ALWAYS set `support_style = tree_slim`, `tree_support_wall_count = 1` (NEVER `-1`/Auto or `tree_hybrid` which builds 2-wall cylindrical cocoons!), `support_top_z_distance = 0.3` (`0.30 mm` breakaway gap!), `support_bottom_z_distance = 0.3`, `support_object_xy_distance = 0.7`, `support_threshold_angle = 42`, and `support_interface_top_layers = 2`.
   - Run `cd3d qa <file.3mf>` (`cosplaydad.cad.plate_audit`) until **0 failures** remain (add `--slicer` or run `cd3d qa --slicer <file.3mf|file.stl>` via `cosplaydad.cad.bambu_slice_qa` to verify ZERO real Bambu Studio floating-region warnings!).
   - **For Long Props (`>= 600 mm` rifles, staffs, swords, spears, polearms):** Also run `cd3d qa --long-prop <file.3mf> --length <mm> --bore <mm>` (`cosplaydad.cad.long_prop_audit`) until **0 failures** — checks `>= 0.20 mm` layer height, balanced wall loops (`4w/15%` spine, `5w/100%` solid non-Silk pegs/pins, `3w/10%` light shells, `4w/0%` diffusers), printed mass budget, and catches nominal `1/2"` Schedule 40 PVC (`21.34 mm` OD) rod-bore traps!
   - **Visually inspect** the generated `*_PlateAudit_3D.jpg` (High `3/4` Iso + Low Bed-Horizon Side View) via `read_file` before signing off!
   - **Zero Merged Blobs:** Every physical part MUST be its own separate clickable `<object>` (`islands == 1` per object, except deliberate print-in-place chainmail/bearings/cryptexes).
   - **Zero Knife-Edge Standing Parts:** Flat planar bottoms (`Z0_area >= 25 mm²`, `H / min_base <= 4.5` unsupported, `min_z <= 0.15 mm`). Tall curved shells (`H > 100 mm`) require a hidden landing pad + `>= 8–10 mm` outer brim + build-plate-only tree supports.

## 2. Core Mechanical & Optical Standards
- **Structural Necks & Hinges:** `>= 4.8–5.5 mm` (`Regular`) / `>= 6.8–8.0 mm` (`XL`) mullions; uncut monolithic double-shear hinge lugs (`<= 250 mm`); `360°`-unbroken vertical keyed spigot plugs; `LED_6` USB-C/ESP32 pass-through slots `>= 13.5–17.4 mm` wide.
- **Goldilocks Slip Clearances:** `0.17–0.22 mm/side` XY + `0.20–0.25 mm` Z (`Ø6×3 mm` magnets); PIP bearings/rings `0.22–0.60 mm` clearance verified `0.0000 mm³` clash.
- **Optical Diffusers & Companion Lamps:** **`1.64–2.05 mm`** pure concentric walls (`4 × 0.41 mm`, `0%` sparse infill — NEVER 2-wall lattice infill!), `>= 48°` internal roof vaults, opaque light-dam caps.
- **Foundry Maker's Mark (`cosplaydad.cad.maker_mark`):** Embed **ONLY** the full Primary Armorer's Shield (`COSPLAY / DAD 3D`, `>= 20.0 mm` width where flat inscribed radius `>= 13.4 mm`, `0.68–0.78 mm` deboss) on a hidden flat base/cavity. **NEVER use `CD3D` (permanently retired)** — either fit the full shield cleanly or leave unmarked.
- **Standard Mask/Helmet Clip (`cosplaydad.cad.mask_buckle`):** Use v2.0 Long-Lever 3-Prong Fastex (`6.6 mm` low-profile, `~2.9 N` click, `<= 1.68%` strain, `-6°` deadbolt, 0 supports) — never floppy open G-hooks.
- **Grim Dark & Sculpted Stone Terrain Standard (`cosplaydad.cad.sculpt.openvdb_stone_sculpt` + `gothic_stone_craft`):** Always build stone ruins/walls using the graduated **3-Stream Path A OpenVDB Hybrid** (Stream 1A `0.20 mm` quarry plinth + Stream 1B `0.23–0.25 mm` unified masonry/voussoirs/caps/oblique shattered ruin breaches with `protect_boxes` around ALL PIP hinges/balconies/shutters + Stream 2 crisp filigree/oak with `ground_z0=False`), verify `0` wide bridges (`<= 16 mm`), `ov52 <= 2.5%`, **NEVER** lock `"enable_support": "0"` per-object in `.3mf` (Global `project_overrides` only), and grade BOTH Overall + 4× Zoomed Flat-Shaded Slicer views!
- **2-Stream Industrial Surface Craft & Upcycled Container Standard (`cosplaydad.cad.sculpt.industrial_surface_craft` / `cd3d sculpt-industrial` + `dfam.canforge_primitives`):** For heavy grimdark concrete/steel bunkers, refineries, and upcycled Caliber-66 (`Ø66.9 mm` bore / `Ø65.7 mm` crush-rib tips for 12 oz Coke, EU 330 ml, 16 oz Monster) & Caliber-76 (`Ø76.9 mm` / `Ø75.7 mm` for Pringles & `#300` soup tins) terrain, route heavy substrates (`>= 7 mm` walls/domes/plinths — keep thin `<= 4 mm` truss V-struts in Stream 2!) through Stream 1 OpenVDB (`board_formed_concrete` @ `voxel=0.22–0.24 mm`, `intensity=0.98–1.05`; sharp-edge-protected `cast_steel_armor` @ `voxel=0.19–0.21 mm`, **`intensity=0.16–0.35`** refined rolled/cast steel or `0.55–0.70` heavy sand-cast) with `protect_cylinders`/`protect_z_bands`/`protect_boxes`, then union crisp Stream-2 forged steel hardware (`32×36`-seg pipes, `20`-step Gothic arches, wide-open unburied needle gauges proud of console faces, continuous swept-core overlapping weld fillets, backing-plated paired 2-bar checkerplate [set `with_backing_plate=False` on narrow octagonal rims!], washered hex bolts) and cut final precision bores & magnet pockets AFTER OpenVDB. Grade BOTH Overall + 4× Flat-Shaded Macro views (`ov52 <= 3.5%`).

Reference: `docs/playbooks/PROP_ENGINEERING_PLAYBOOK.md`
