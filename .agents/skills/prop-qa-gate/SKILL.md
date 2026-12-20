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
   - Run `cd3d qa <file.3mf>` (`cosplaydad.cad.plate_audit`) until **0 failures** remain.
   - **Visually inspect** the generated `*_PlateAudit_3D.jpg` (High `3/4` Iso + Low Bed-Horizon Side View) via `read_file` before signing off!
   - **Zero Merged Blobs:** Every physical part MUST be its own separate clickable `<object>` (`islands == 1` per object, except deliberate print-in-place chainmail/bearings/cryptexes).
   - **Zero Knife-Edge Standing Parts:** Flat planar bottoms (`Z0_area >= 25 mm²`, `H / min_base <= 4.5` unsupported, `min_z <= 0.15 mm`). Tall curved shells (`H > 100 mm`) require a hidden landing pad + `>= 8–10 mm` outer brim + build-plate-only tree supports.

## 2. Core Mechanical & Optical Standards
- **Structural Necks & Hinges:** `>= 4.8–5.5 mm` (`Regular`) / `>= 6.8–8.0 mm` (`XL`) mullions; uncut monolithic double-shear hinge lugs (`<= 250 mm`); `360°`-unbroken vertical keyed spigot plugs; `LED_6` USB-C/ESP32 pass-through slots `>= 13.5–17.4 mm` wide.
- **Goldilocks Slip Clearances:** `0.17–0.22 mm/side` XY + `0.20–0.25 mm` Z (`Ø6×3 mm` magnets); PIP bearings/rings `0.22–0.60 mm` clearance verified `0.0000 mm³` clash.
- **Optical Diffusers & Companion Lamps:** **`1.64–2.05 mm`** pure concentric walls (`4 × 0.41 mm`, `0%` sparse infill — NEVER 2-wall lattice infill!), `>= 48°` internal roof vaults, opaque light-dam caps.
- **Foundry Maker's Mark (`cosplaydad.cad.maker_mark`):** Embed **ONLY** the full Primary Armorer's Shield (`COSPLAY / DAD 3D`, `>= 20.0 mm` width where flat inscribed radius `>= 13.4 mm`, `0.68–0.78 mm` deboss) on a hidden flat base/cavity. **NEVER use `CD3D` (permanently retired)** — either fit the full shield cleanly or leave unmarked.
- **Standard Mask/Helmet Clip (`cosplaydad.cad.mask_buckle`):** Use v2.0 Long-Lever 3-Prong Fastex (`6.6 mm` low-profile, `~2.9 N` click, `<= 1.68%` strain, `-6°` deadbolt, 0 supports) — never floppy open G-hooks.

Reference: `docs/playbooks/PROP_ENGINEERING_PLAYBOOK.md`
