# Companion Figurine & Nightlight Engineering Notes (`COMPANION_LAMP_AUTOMATION_NOTES.md`)

> **Living R&D & Automation Playbook** — Started with **`MW_65_Hu_Tao_Boo_Tao_Ghost`** (`Hu_Tao_Boo_Tao_Ghost_v1.stl`) to turn single-mesh character/companion sculpts into multi-option, zero-AMS-waste, modular LED / **EmberCore** products—and codify the math so future companion lamps take minutes instead of custom one-off scripts.

---

## 1. Baseline Geometry Telemetry: `MW_65` (`Hu_Tao_Boo_Tao_Ghost_v1.stl`)

Scanned directly from `05_Final_STL_Under500k/Hu_Tao_Boo_Tao_Ghost_v1.stl`:
- **Bounding Box**: `180.6 mm (X) × 157.8 mm (Y) × 165.1 mm (Z)` (`280,000` tris, `100%` watertight 2-manifold).
- **Base Footprint (`Z = 0..2 mm`)**: Softly flattened belly contour (`~98.9 × 81.8 mm`, `~6,119 mm²` area at `Z = 2 mm`) — plenty of footprint for a rock-solid flat base ring and internal lighting dock.
- **Hat-to-Head Interface**:
  - Continuous, unbroken **`360°` flared brim undercut** (`Z ≈ 95–126 mm`), pitched backward **`~20°–25°`** (nearly `0°` left-right roll).
  - Cross-section along the `~21°` brim plane spans **`135.3 × 133.5 mm` (`13,967 mm²`)**, leaving **`~75–85 mm` clear interior neck diameter** inside the crown — large enough for a hand, `EmberCore`, `Ø60 mm` Bambu `LED001` puck, or `Ø38 mm` tea-light to drop straight in from the top!
  - **Zero hanging ribbons/tassels** cross from the hat onto the ghost body.
  - Front talisman plaque and side 5-petal plum blossom stay `100%` on the hat; eyes, fang/tongue mouth, rosy cheek discs, stubby arms, and curled tail stay `100%` on the ghost body.

---

## 2. Product Architecture Brainstorm: "4-Color Single-AMS Cap + EmberCore & Bambu LED001"

### Canonical 4-Spool Single-AMS Palette (`<= 4 Colors Max`)
1. **Spool 1 — White** *(Matte White for Solid Figure, or Basic/Warm White PLA at `1.64 mm` wall for Nightlight)*: Ghost body, arms, tail, upper fang.
2. **Spool 2 — Dark Espresso Brown / Charcoal**: Wangsheng hat body, eyes, recessed inner mouth shadow.
3. **Spool 3 — Crimson / Coral Red**: 5-petal plum blossom, rosy cheek discs, tongue, hatband/sigil accents.
4. **Spool 4 — Warm Gold**: Front talisman plaque border/crest & blossom stamen.

### Three Modular Build Options to Offer
- **Mode A — "1-Click AMS Solid" (`v1` Pre-Painted 4-Color `.3mf`)**:
  - Single uncut solid mesh (`Hu_Tao_Boo_Tao_Ghost_v1.stl`) pre-painted in Bambu Studio for 1× 4-spool AMS (`White / Brown / Red / Gold`). Zero assembly; print & display.
- **Mode B — "Zero-Poop Snap-In 4-Color Solid" (No-AMS Friendly)**:
  - Hat splits at the hidden `360°` brim undercut (`Keyed Oval Spigot`), plus precision `0.15 mm`-clearance **snap-in color inlays** (`Cheek Discs L/R`, `Plum Blossom`, `Front Talisman`, `Eye/Mouth Insert`) plated by color so single-color printers get a 4-color figure with zero painting and ~95% less AMS purge waste.
- **Mode C — "Magnetic-Hat Nightlight" (`EmberCore` + Bambu `LED001` Dual-Core)**:
  - `1.64 mm` (`4` pure concentric walls, `0%` sparse-infill lattice) hollowed glowing ghost body + opaque magnetic lift-off Wangsheng hat (`Keyed Oval Spigot + 2× Ø6×3mm Magnets`) + hidden `14.2 × 8.5 mm` rear USB-C pass-through (with flush white cordless cap) + **2 Dedicated Drop-In Light Cores**:
    1. **`EmberCore` Spirit-Flame Tower (`Sparkle Motion Mini ESP32` + WS2812B)**: Animated Hu Tao Pyro / eerie spirit flicker, sliding straight into the internal floor bay with full overmolded USB-C rear pass-through.
    2. **Bambu Lab `LED Lamp Kit 001` (`Ø59.5 × 8.2 mm` Puck Cradle)**: Drop-in twist/seat adapter for official Bambu `LED001` USB lamp kit (and doubles as a `Ø38 mm` cordless tea-light ring).

---

## 3. Optical & Printability Upgrades ("Why Ours Prints Cleaner Than Any Standard Ghost")

1. **Zero Sparse-Infill X-Ray (`1.64 mm` / `2.05 mm` Pure Concentric Shell)**:
   - Standard hollowed STLs (`2.5–3.5 mm` walls) print `2` inner + `2` outer walls with criss-cross sparse infill trapped inside, projecting an ugly grid pattern when lit.
   - Using `KDTree`-guarded inward hollowing at **`1.64 mm` (`4 × 0.41 mm` walls)** or **`2.05 mm` (`5 × 0.41 mm` walls)** forces Bambu Studio to slice `100%` pure concentric perimeters (`0.00 mm` infill lattice gap) for blown-glass diffusion.
2. **Zero Internal Supports (`>= 48°` Self-Supporting Conical Inner Ceiling)**:
   - Inside stubby arms, tail tips, and the top spigot rim, clamp the inner cavity roof slope to `>= 48°` from horizontal so **zero tree supports ever generate inside the lamp** (preventing internal support scars or trapped plastic rattles).
3. **Opaque Hat Light-Dam**:
   - Keep the removable hat solid/thick (`>= 3.2 mm` crown floor) with an overlapping `3.5 mm` spigot lip shadow-trap so **zero light leaks out the seam** and `100%` of the glow radiates through the white spirit body.
4. **Controlled Lithophane Facial Contrast**:
   - Because `KDTree` measures exact distance to exterior facial features, we can keep the smooth torso at `1.64 mm` (brightest glow) while allowing raised eyelids/cheek medallions to naturally carry `+0.6–1.0 mm` relief thickness—making Boo Tao's expression *pop* even stronger when lit in the dark!

---

## 4. Automation Blueprint: Reusable `scripts/build_companion_lamp.py` Pipeline

To make this fast and repeatable across **any** future cute companion, chibi mascot, slime, mushroom, or helmet-lamp (`MW_65+`), split the automation across our existing C++ kernels (`HEADLESS_3D_TOOLCHAIN_PLAYBOOK.md`):

```mermaid
flowchart LR
    A["Raw *_v1.stl\n(Read-Only Locked)"] --> B["Stage 1: Blender BVHTree\nAuto Brim/Crease Seam Finder\n+ KDTree 1.64mm Optical Hollow\n+ >=48° Support-Free Inner Vault"]
    B --> C["Stage 2: build123d BREP\nParametric Cartridges:\n• Keyed Tilted Spigot + 6x3 Magnets\n• Universal Floor Dock (38mm / Bambu 001 / EmberCore)\n• 14mm USB-C Tunnel + Flush Plug"]
    C --> D["Stage 3: manifold3d (<0.5s)\nExact Watertight Booleans\n+ @cosplaydad3d Maker's Mark\n(open_edges == 0 guaranteed)"]
    D --> E["Stage 4: Lamp QA Gate\n• Aperture Pass-Through Sweep\n• Optical Wall Chord Check\n• 0 Internal Overhang Audit\n• Cutaway & Exploded Renders"]
```

### Reusable Parameter Config (`JSON` / CLI Recipe per Model)
Instead of writing 1,000 lines of custom mesh surgery per character, each future companion lamp only needs a tiny declarative config:
- `input_stl`: Path to `*_v1.stl`
- `target_height_mm`: e.g. `165.0`
- `cap_split`: `{"z_hint_range": [95, 128], "auto_fit_undercut_crease": true, "spigot_height_mm": 9.0, "clearance_mm": 0.18, "magnets": "2x_D6x3"}`
- `optical_shell`: `{"wall_mm": 1.64, "min_ceiling_angle_deg": 48.0, "flatten_base_z_mm": 1.8}`
- `light_dock`: `{"modes": ["tealight_38mm", "bambu_led001_60mm", "embercore_esp32"], "rear_usbc_slot_mm": [14.2, 8.5], "include_cordless_plug": true}`

### New Automated QA Checks to Add (`preprint_qa_gate.py --mode lamp`)
1. **Top-Neck Insertion Sweep**: Prove a `Ø60.5 mm` cylinder (`Bambu LED001` / `EmberCore` puck) passes unobstructed through the open top neck all the way down to the floor dock (`D_neck_clear >= D_puck + 1.5 mm`) — if a character's head is narrower than `62 mm`, auto-switch Bambu `LED001` to bottomtwist-bayonet entry while keeping `Ø38mm` tea-light + `EmberCore` Mini top-loading!
2. **Tilted Cap Anti-Shear Check**: Verify positive normal mechanical stop (`>= 6.0 mm` spigot wall engagement) perpendicular to the gravity slip vector on any split plane tilted `> 5°`.
3. **Light-Leak & Optical Wall Audit**: Raycast `360°` across the lit torso to verify `0.0 mm` accidental punch-throughs and confirm wall thickness stays inside the pure-perimeter band (`1.55–2.15 mm`) outside sculpted relief zones.
4. **Zero-Internal-Support Overhang Audit**: Verify `0` downward-facing interior cavity triangles exceed the slicer's self-supporting threshold (`45°–50°`) unless bridged `< 8 mm`.
