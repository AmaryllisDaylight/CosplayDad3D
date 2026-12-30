---
name: macro-forge
description: Anti-one-shot iterative 3D CAD craft protocol ("MacroForge") that enforces Concept -> Blind Concept Shootout -> Reusable SDK Tool Build -> Tight 50-68 mm FOV Close-Up Macro Clay Renders -> Dual-Tier Blind Grading (Flash + Pro) + Overhang Heatmap -> Root-Cause Fix -> Repeat Until Unanimous SHIP or Diminishing Returns (delta < 0.2 across 2 rounds). Trigger whenever creating or upgrading high-detail 3D terrain, props, architectural ruins, weapons, or mechanical assemblies where close-up surface texture, rivets/bolts/hardware sharpness, smooth curves, and zero one-shot CAD output are required.
---

# MacroForge — Close-Up Macro Grading & Diminishing-Returns CAD Loop (`macro-forge`)

> **Core Mandate (Anti-One-Shot Law):**
> **NEVER deliver one-shot CAD.** Wide zoomed-out renders hide smooth primitive walls, faceted cylinders, buried bolts, clipped hardware, floating seams, and overhang traps. Every hero 3D model MUST earn promotion through **tight 50–68 mm close-up macro clay renders**, **unforgiving dual-tier blind grading (`Flash` + `Pro`)**, **overhang heatmaps**, and **iterated root-cause fixes until unanimous `SHIP` or diminishing returns**.

---

## 1. The 8-Stage MacroForge Protocol

### Stage 1 — Concept Generation & Blind Concept Shootout
1. **Generate Competing Concepts (2+ per slot):** Create clean, isolated, original monochrome matte-clay studio 3/4 concepts on `#181B20` dark slate via `image-generator` (zero copyrighted emblems/logos, zero text, zero floor clutter). Save strictly on Google Drive (never Git).
2. **Compose Blind Lookbook & Grade:** Combine candidates into a labeled contact sheet and delegate **blind concept evaluation** (`research` subagent, `Flash` + `Pro`) judging silhouette variety, 3D-printability, 28mm drybrush/focal appeal, and functional playability.
3. **Pick Winners Explicitly:** Record the winning concept per slot before writing geometry code.

### Stage 2 — Build & Wire Reusable SDK Tools First (No Copy-Paste Hacks)
- Whenever a new design family introduces recurring craft elements (e.g., industrial boilers, flanged pipe manifolds, capsule vault doors, factory steel-grating decks, X-brace railings, ribbed sheet-metal roofs, gothic mullions, scarred steel plates):
  1. Build them as **clean, parametric, support-free (`<= 42°`) functions** inside `cosplaydad/cad/parts/` (e.g., `fortification_craft.py`, `foundry_factory_craft.py`, `industrial_surface_craft.py`).
  2. Enforce **2-Stream Material Fidelity Law**:
     - **Stream 1 (OpenVDB Stone / Concrete / Masonry / Fracture):** World-space `0.20–0.24 mm` OpenVDB (`sculpt_manifold_openvdb` / `sculpt_ib_concrete_and_fracture`) with `overhang_relax_iters >= 18`, strictly preserving functional mounting ledges and bed contact (`Z = 0.000 mm`).
     - **Stream 2 (Precision Rolled/Cast Metalwork & Hardware):** Pure `manifold3d` — **NEVER run heavy rocky VDB on steel, pipes, valves, doors, grates, or fasteners!** Use `32–80` radial segments for silky-smooth curves, `hex_washer` bolts, directional `add_steel_battle_scars`, and tangent-aligned scalloped MIG welds (`build_weld_bead_ribbon`, strictly steel-to-steel!).
  3. Wire new primitives into `cosplaydad.cad.{parts,sculpt,dfam}` and add a fast unit test (`tests/test_*.py`).

### Stage 3 — Pixel-Locked 6-Section Macro Camera Rig (`cd3d macro-audit`)
- Lock **6 tight close-up macro cameras (`S1..S6`, `50–68 mm` FOV / `84–92 mm` lens at `145–178 mm` distance)** targeting every critical detail zone (e.g. door/portal, silo/pipe joints, plinth/rubble fracture, interior hardware, balcony grating/joists, roofline/windows/rebar) PLUS **4 context/heatmap views (`C1` exterior hero, `C2` interior hero, `C3`/`C4` overhang heatmaps `>50°` red)**.
- Use `cosplaydad.cad.macro_audit_rig.render_macro_section_suite(...)` — **honest flat-shaded matte clay** (zero fake bump maps, zero smoothing lies!).
- Never move cameras between cycles on the same piece so A/B diffs are 100% pixel-locked!

### Stage 4 — Hard Mechanical & Printability Gate (Fail-Closed Every Cycle)
Before sending ANY cycle to visual grading, verify in code:
- **Watertight 2-manifold (`0` open edges, `0` non-manifold edges, `1` island per printable part)** via `export_watertight_stl` + `audit_terrain_stl` / `audit_prop_stl`.
- **Zero-clash fit sweep** (`0.000 mm³` vertical extraction clash on removable decks/lids/keys).
- **Support-free overhangs (`ov52 < 1.2%` target, ideally `< 0.6%`)** + `Z0` flat bed contact.
- **IP Firewall (`scan_ip_firewall == 0` hits)** on all code, filenames, JSONs, and `.3mf` XML/metadata.
- **Underside Maker's Mark:** Full `GrimDad` gothic wordmark (`24–40 mm`, `0.44 mm` V-groove) for tabletop/minis, or `COSPLAY / DAD 3D` shield (`>= 20 mm`) for cosplay props.

### Stage 5 — Independent Dual-Tier Blind Grading (`Flash` + `Pro`) + Heatmap Audit
- Compose randomized, header-stripped A/B sheets via `compose_blind_macro_ab(prev_blind, curr_blind, out, swap=...)` — alternate `swap=True/False` every cycle!
- Launch **3 isolated `research` subagents in parallel** (zero image bloat in main thread!):
  1. **Blind Macro Judge (`Model="flash"`):** Scores Option A vs Option B (`0–10`), per-shot `S1..S6`, lists Top 3–5 concrete defects in winner, outputs `ITERATE` or `SHIP`.
  2. **Blind Macro Judge (`Model="pro"`):** Independent Pro-tier blind review on the exact same sheet (starting Cycle 2 onward), outputs `ITERATE` or `SHIP`.
  3. **Heatmap & Silhouette Inspector (`Model="flash"`):** Inspects `CONTEXT_AND_HEATMAP.jpg`, pinpoints exact red (`>52°`) overhang pixels (remembering flat-printed removable decks print at `Z=0`), critiques assembled exterior/interior proportions, outputs `PRINT_READY` or `NEEDS_OVERHANG_FIX`.
- **Never leak round numbers, prior scores, or code summaries to judges!**

### Stage 6 — Root-Cause Fix & Monotonic Ratchet
- Convert every defect into an exact geometric/coordinate fix (check exact mesh triangles/overhang hotspots in Python instead of guessing!).
- **Fail-Closed Promotion Rule:**
  - If a cycle regresses on either judge or fails mechanical QA → **KEEP the previous champion as baseline** and merge only the winning fixes in the next cycle!
  - Never leave a broken/regressed experiment as production code.

### Stage 7 — Stopping Rule: Unanimous `SHIP` OR Diminishing Returns
Stop iterating a piece **ONLY** when one of these objective criteria holds:
1. **Unanimous `SHIP` + `PRINT_READY`:**
   - **Flash Blind Judge `>= 8.5 / 10` (`SHIP`)**, AND
   - **Pro Blind Judge `>= 8.0 / 10` (`SHIP`)**, AND
   - **Heatmap Inspector `PRINT_READY`** (`ov52 < 1.0%` target, `0.000 mm³` clash), with zero glaring clipping/seam/floating/bare-CAD defects.
2. **Diminishing Returns (`STOP_DIMINISHING_RETURNS`):**
   - Score gain `Δ < +0.2` on BOTH Flash and Pro across **2 consecutive non-regressing cycles** (or honest Pro clay ceiling `8.2–8.6` plateau reached after `>= 5` cycles) AND mechanical/overhang QA is `PRINT_READY`.
   - Always keep the highest-scoring passing champion!

### Stage 8 — Verified `.3mf` Packing & User-Facing Assembled + Close-Up Gallery
1. Pack verified `.3mf` (`pack_3mf` / `pack_kit_3mf`) -> run `cd3d qa <file.3mf>` (**`0` failures**) -> scan internal `.3mf` XML for `0` IP hits -> **silently inspect `*_PlateAudit_3D.jpg` internally** (`AGENTS.md` Rule #5).
2. **User Presentation Laws (NON-NEGOTIABLE):**
   - **ALWAYS place exact copy-pasteable Windows paths (`G:\My Drive\...`) right at the TOP of the reply.**
   - **NEVER show, embed, or link build-plate audit renders (`*_PlateAudit_3D.jpg`) to the user!**
   - Present **ONLY assembled exterior/interior hero views** (top-half crop of context sheet, zero heatmaps), **6-up close-up detail macro sheets**, and **Before vs After close-ups** (`compose_macro_before_after`) inside a single browseable Drive preview folder (`00_PREVIEW_GALLERY/`) + clickable Markdown gallery artifact!

---

## 2. Quick Reference — Typical Convergence Arc
| Cycle | Focus | Target Outcome |
| :--- | :--- | :--- |
| **C0 / C1** | Structural massing + Stream-1 OpenVDB stone/concrete foundation + locked `S1..S6` rig | Solid proportions, `0.000 mm³` clash, surface grain baseline (`~6.5–7.5`) |
| **C2** | Full Stream-2 precision metalwork/hardware + C1 overhang & masonry fixes | Complete industrial/gothic detail layer (`~7.5–8.2`), dual-tier `Flash + Pro` begins |
| **C3–C4** | Surgical clearance, alignment, seam sealing, bolt sharpness, `< 0.6%` overhangs | Zero clipping/seams, `PRINT_READY`, approaching `8.0–8.5 Pro` |
| **C5–C6** | Final micro-polish (or stop on unanimous `SHIP` / diminishing returns) | **Unanimous `>= 8.5 Flash / >= 8.0 Pro` `SHIP` + `PRINT_READY`** |
