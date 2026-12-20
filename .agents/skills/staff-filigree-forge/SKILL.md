---
name: staff-filigree-forge
description: >-
  Guides zero-Tripo programmatic modular LED staff, shaft, cap, and filigree CAD generation (`MW_42` & `cosplaydad.cad.libs.*`). Covers the 5-layer Staff Genome, `GRIP-SAFE` ergonomics, the 9 promoted genre CAD SDK libraries (V4–V15), and Golden CAD Laws.
  Trigger whenever designing, extending, or building programmatic EmberCore staffs, modular LED tubes, caps, collars, or decorative cylindrical filigree.
---

# `staff-filigree-forge` Skill

## 1. Promoted Staff Platform & 9 Genre SDK Libraries (`cosplaydad.cad.*`)
NEVER reinvent core geometry primitives — import directly from our promoted SDK:
- **Modular Hardware & Wrap Kernel (`cosplaydad.cad.staff.*`):** `modular_staff_kit`, `wrapped_sections`, `armored_250mm_kernel`
- **Genre Libraries (`cosplaydad.cad.libs.*`):**
  1. `filigree_primitives` — Pointed arches, 3-tier openwork sweeps, floating girders (`V4–V8`, up to `9.95/10`)
  2. `cap_primitives` — Turned moldings, ropes, milgrain, clothoids, dragon scales, gadroons (`Caps 01–07`)
  3. `organic_morphogenesis` — BCC `level_set` + Taubin fairing, Gray-Scott coral, Space-Colonization roots, Voronoi venation (`V9 9.6`, `V10 9.4`)
  4. `steampunk_clockwork` — `CYL_X_COMP`, involute gears, Frenet copper conduits, ceramic insulators (`V11 8.87 avg`)
  5. `clockwork_horology` — Tourbillons, mainsprings, escapements, 3D worm/bevel drives, `isl=4/4` 3-ring PIP cryptex (`V12 9.12 avg`)
  6. `norse_knotwork` — Cylindrical Darboux over-under weaves, Elder Futhark chiseled runes, Voronoi hammer-peen (`V13 9.32 avg`)
  7. `scifi_mecha` — Concentric CNC geometry (`segs=224–256`), conformal radial cutters, cryo-fins, split-loom hoses (`V14 9.37 cold record`)
  8. `gothic_cathedral` — Conformal annular thin-web rose windows, gravity-safe `steep_keel` ribs, detached flying buttresses (`V15 9.37 tie, 2.40% avg OH`)
  9. `celtic_knotwork_weave` — Surface-aligned Darboux over-under basket plaits & Triquetras (`V7 9.40`)

## 2. Hard Dimensional & Printability Laws (`MW_42`)
- **Zero-Support Upright Standard:** `250 mm` modular shafts, `0.0000 mm³` collision against all 5 live `MW_42` cores/connectors (`233 mm` diffuser, permanent spider, male/female bayonets), `open=0, nm=0, prn=0`, `< 500k` triangles.
- **Ergonomic Gate:** Classify every shaft explicitly as **`GRIP-SAFE` (`max OD <= Ø66.5 mm` static / `<= Ø69.5 mm` flush PIP dial, zero sharp grip spikes)** or **`CROWN-ONLY`** (top headpiece / focal section).
- **Boolean Order & Conformal Precision:** Carve window bezels from the cylindrical shell FIRST before unioning proud 3D hardware on top; use conformal radial cutters (`(r cos θ, r sin θ, z)`) to prevent planar chord drop-off nubs; cap overhangs with `<= 48°–54°` gothic/bezier arches.
- **Unified Tooling:** Render proofs with `cd3d render <stl> --preset clay|bronze|turnaround` and pack multi-plate `.3mf`s with `cd3d pack-3mf <manifest.json> --audit`. Do NOT write new standalone `render_*.py` or `pack_*_3mfs.py` scripts!

## 3. Deep Reference Docs
- Full Golden Laws: `docs/playbooks/NON_TRIPO_STAFF_PIPELINE_PLAYBOOK.md` & `docs/playbooks/NON_TRIPO_CAP_DESIGN_PLAYBOOK.md`
- 5-Layer Staff Genome & Fusion Matrix: `docs/taxonomies/EMBERCORE_STAFF_TAXONOMY.md`
