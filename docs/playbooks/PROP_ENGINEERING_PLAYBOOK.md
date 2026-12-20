# Multi-Part Cosplay Prop, Lantern & Weapon Engineering Playbook (`PROP_ENGINEERING_PLAYBOOK.md`)

> **MANDATORY PRE-PRINT GATE**: Before declaring ANY multi-part 3D-printable prop, lantern, staff, or articulated assembly ready to print, you **MUST** follow the 8 physical design rules below and run **`python c:\P\CosplayDad3D\scripts\preprint_qa_gate.py`** (plus visual slice/cutaway renders via `read_file`) until **0 failures** remain.

---

## 1. Minimum Structural Neck, Magnetic Door & Collar-Root Corbel Rules
AI-generated meshes (Tripo) frequently pinch vertical cage mullions, filigree struts, and collar roots inward right underneath overhanging moldings—creating horizontal FDM layer score-lines (`K_t > 3`) that snap during support removal or when pulling magnetic doors off strong `6×3 mm` magnets.
- **Cage Mullions & Magnetic Door Bars (`LED_1` & `LED_2`)**:
  - Enforce **`>= 4.8–5.5 mm` minimum rib thickness** on standard props (`~330 mm`) and **`>= 6.8–8.0 mm`** on XL props (`~480 mm`).
  - **Never** fade internal rib reinforcement down (`end_fade -> 0`) before entering the solid collar! Plunge full rib depth deep into both top and bottom collars, smoothly bridge exterior collar-neck V-pinches so zero horizontal score-line remains, and flare rib width tangentially (`45°` gothic corbel brackets) into the collar underside.
  - Never allow internal registration sockets (`top_cup`) to cut across a magnetic door split plane (`Y_DOOR_SPLIT`).
- **Articulated Hinge Lugs / Clevis Ears**:
  - Never place a part split plane within `8.0 mm` of a clevis cutout floor!
  - Whenever total part Z-height allows (`<= 250 mm` on `256³ mm` Bambu printers), keep **both outer and inner double-shear hinge lugs 100% uncut and monolithic** on the main structural body (`LED_1`).

---

## 2. Goldilocks Snug Slip-Fit Tolerances & 360° Keyed Vertical Spigot Caps
- **Load-Bearing Horizontal Sliding Dovetails (`LED_3A -> LED_1`)**:
  - Adding rear interference wedges causes hammer-fit binding (`< 0.12 mm`), while excessive clearance (`0.40 mm/side` XY + `0.52 mm` Z on steep slopes) allows **`0.65+ mm` vertical gravity drop & loose rattle** (`ΔZ_drop = XY_slip / slope`).
  - **Goldilocks Parallel Bounds**:
    - **XY Per-Side Clearance**: **`0.17 – 0.22 mm` per side** (`0.34 – 0.44 mm` total width clearance, `DV_SLOPE ~ 0.78`), zero rear flare, `1.8 mm` front lead-in chamfer.
    - **Vertical Z Ceiling Clearance**: **`0.20 – 0.25 mm`** (~1 print layer) + **`Ø6×3mm` click-home magnet**.
  - **Mandatory Entry-Path Sweep**: Always ray-sweep the tenon cross-section all the way out past the exterior collar rim (`-Y_infinity`) to prove zero curved collar lips block insertion!
- **Non-Load-Bearing Caps / Chimney Crowns (`XL LED_7 -> LED_1`)**:
  - Prefer **1-piece monolithic printing** whenever total height `<= 250 mm` (e.g., Regular `202 mm` `LED_1`).
  - When a cap must split to stay `< 250 mm` on `256³ mm` printers and carries zero hanging load (because handles mount to `LED_1`), **NEVER chop an ugly horizontal dovetail slot through a round sculpted collar!** Use a **360°-unbroken collar + deep (`14+ mm`) non-rotating Keyed Vertical Oval-Octagon Spigot Plug (`0.16–0.18 mm/side`) with a `45°` self-centering conical seat + `Ø6×3mm` pull-down magnet** (0 supports on both halves, invisible 360° shadow-line seam, zero wobble).

---

## 3. Electronics & Overmolded USB-C Connector Pass-Through Rule (`LED_6` Cores)
Builders wrap LED strips and solder wires *before* inserting the microcontroller (`19.8 × 7.3 mm` Sparkle Motion Mini ESP32) and braided **overmolded USB-C plug housing (`~12.5 × 7.0 mm`)**!
- **Never size bottom stem slots for bare `5 mm` cable diameter alone!**
- Enforce **`>= 16.0 – 21.6 mm` continuous clear rear pass-through width** on XL (`>= 13.5 – 15.6 mm` on Regular) all the way from `Z = 0` at the bottom stem up into the electronics bay, with **zero inward blocking stop shelves** along the insertion path.

---

## 4. Translucent Diffusers — Avoiding the "2-Wall Sparse-Infill Lattice Trap"
On a standard `0.4 mm` nozzle (`0.42 mm` line width), `2` outer perimeters + `2` inner perimeters = **`1.68 mm`**.
- **NEVER design translucent shells at `1.85 – 2.85 mm` wall thickness!** Default `2-wall` slicer profiles leave a hollow gap filled with ugly criss-cross sparse infill inside the clear lens.
- **Target Optical Wall Thickness**: **`1.64 mm`** (`4` pure concentric walls = **`0.00 mm` sparse-infill gap**).

---

## 5. Dual-Sided Show-Face Orientation & Official `@cosplaydad3d` Foundry Mark
- **Vertical Show-Face Rule**: Orient dual-sided beveled ornaments (`LED_3B` finials, crossguards) **vertically (`Z`-up)** on flat hidden end-pads (`>= 80 mm²` bed contact) with `>= 45°` self-supporting arches so both faces print as silky vertical perimeters with **zero supports** and **zero PEI/stair-step marks**.
- **Official `@cosplaydad3d` Foundry Maker's Mark (`scripts/cosplaydad_maker_mark.py`)**: Embed **ONLY** the `45°` V-groove Primary Armorer's Shield (`COSPLAY / DAD 3D`, `>= 20.0 mm` shield width where clear flat inscribed radius `>= 13.4 mm`, `0.68–0.78 mm` deep) inside a hidden non-lit interior floor or hidden flat base. **NEVER use the `CD3D` mini touchmark (permanently retired)** — either fit the full `COSPLAY / DAD 3D` mark cleanly, or do not mark the part.

---

## 6. Mandatory 3D Build-Plate Orientation, Separate-Object `.3mf` & Visual Sign-Off Gate (`scripts/audit_3mf_build_plate.py`)
Never rely on 2D top-down convex-hull plate previews alone — curved parts balancing on narrow knife-edges or floating arches look flat from straight above and fail catastrophically on the PEI bed!
1. **Every Physical Part = Its Own Separate Clickable `.3mf` Object**: Never fuse multiple disconnected parts (tabs, rivets, rings, buckles, pins) into a single `.3mf` `<object>` (`islands == 1` per object, except deliberate print-in-place assemblies passed with `--allow-pip`). Users must be able to click, move, delete, or scale any single piece in 1 click inside Bambu Studio.
2. **True Planar `Z = 0` First-Layer Stability**: Never balance thin/curved parts on a narrow rim (`Z0_area < 25 mm²`) or high tip-over aspect ratio (`Height / min_base > 4.5` when unsupported). Cut a clean flat tangent mounting seat so accessories print dead-flat (`H = 1.4–6.4 mm`, `0` supports, `0` brim), and give tall curved shells (`H > 100 mm`) a hidden flat landing pad + `>= 8–10 mm` outer brim + sturdy build-plate-only tree supports.
3. **Mandatory Script + Visual `read_file` Gate Before Delivery**: Run `cd3d qa <file.3mf>` (`cosplaydad.cad.plate_audit`) until **0 failures**, then **personally call `read_file`** on the generated `*_PlateAudit_3D.jpg` (High `3/4` Iso + Low Bed-Horizon Side View for every plate) before handing the `.3mf` to the user!

---

## 7. Companion Figurines & Nightlight Optical / QA Standards (Distilled from `MW_65` Spec)
- **Pure Concentric Translucent Body (`1.64–2.05 mm`):** Never leave hollow sparse-infill bands inside glowing companion lamp shells (`0%` sparse infill, `4–5` concentric walls).
- **Support-Free Internal Vault (`>= 48°`):** Shape internal lamp cavities as arched domes (`>= 48°` overhang angle) so translucent interiors print silky-smooth with zero trapped internal supports.
- **Opaque Light-Dam Caps & Multi-Color Seam Hygiene:** Separate hats/crowns as opaque snap/magnet caps with an internal light-dam flange so LED glow never bleeds awkwardly through dark upper headwear; verify top-neck sweep & tilted-cap anti-shear clearances before printing.
