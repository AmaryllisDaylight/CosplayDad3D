---
name: autolab
description: Self-grading, self-correcting programmatic 3D CAD R&D lab engine (`cosplaydad.labs.autolab`) + Role-Organized Lazy CAD SDK (`cosplaydad.cad.{core,sculpt,dfam,motifs}` & 20-module `cosplaydad.cad.parts`). Uses automatic Concept Blueprint extraction, zero-quota exact orthographic CV Silhouette IoU & Interior Relief Diff maps, Mannequin & Multi-Pose Kinematic QA, Bambu .3mf auto-splitting, Dual-Tier Blind Shuffled A/B Tournaments, Hard Fail-Closed Keep-or-Revert gating, and Process Meta-Grading. Trigger whenever the user says "run AutoLab on <anything>", "do a lab for <prop/weapon/armor/lamp>", or wants iterative programmatic CAD that genuinely converges without stalled rounds or score inflation.
---

# AutoLab V4–V9 — Self-Improving Programmatic 3D CAD, 2D-to-3D Relief & Local RTX 3090 Foundry Protocol

> **Core Engine (`cosplaydad.labs.autolab` + Role Facades `cosplaydad.cad.{core,sculpt,dfam,motifs}` + Lazy-Loaded 20-Module `cosplaydad.cad.parts`):** Prop-agnostic, zero-Tripo iterative CAD engine proven across **9 production domains** — **V9 Local RTX 3090 Multi-View Sculpt + Horn/Fang Forge** (`MW_300` ObsidianWyrm Dragon Skull `9.0/10` Senior Pro 6-view sign-off), **2D-to-3D Hybrid Relief & Instant Plaque/Prop Sculpting (V8)** (`image_relief`, `hybrid_relief_fusion`, `interior_diff`: `99.4%` flat-back shield Sil-IoU w/ `0.00000 mm` rear flatness; Gothic Reliquary Dagger `+23.8` Interior CV jump over hand-coded `R06`, unanimous blind wins across all 4 tournaments), **Print-Ready Multi-Part `.3mf` Kits** (`EmberCore Arcane Lantern` `9.2 Pro / 9.6 Flash`, `13/13` zero-support, `A1`/`S2` `9.0/10` indistinguishable seams), **Selective Micro-Finished Weapons** (`V1` `8.4 Pro / 8.7 Flash`), **Moving Mechanisms & PIP Kinetics** (`32/32` clearances, `0.000000 mm³` overlap across 9 poses), **Wearable Mannequin-Fitted Armor** (`0.0000 mm³` clash, `0/0/0/1` watertight), **Twisted Botanical & Arcane Lighting** (`P3` `9.0 Flash / 7.5 Pro`, `1.64 mm` diffusers), **Organic + CC0 Museum Osteology Hybrid** (`O3` `9.1 Flash / 8.1 Pro` Blind A/B), and **Doubly-Curved Cosplay Shields** (`96.4–99.1%` Sil-IoU).

## 1. Non-Negotiable AutoLab Rules (Empirically Proven V1–V9)
1. **Assemble First from the Role-Organized Lazy CAD SDK (`cosplaydad.cad.{core,sculpt,dfam,motifs}` & `cosplaydad.cad.parts`):**
   - **Role Facades (zero eager import tax; prefer these in new code!):**
     - `cosplaydad.cad.core`: `gpu_lock` (`acquire_blender_gpu_lock`), `stl_io` (`export_watertight_stl`, `export_binary_stl_from_manifold`, `audit_prop_stl`), `mesh_qa`, `mesh_filters` (`bilateral_normal_mesh_filter`, `taubin_smooth_masked`, `apply_concave_junction_fillet`), `geom_utils` (`batch_union`, `batch_diff`, `mirror_x`, `basis_from_vec`, explicit `sdf_*_pos_inside` / `sdf_*_neg_inside`), `concept_mask` (`extract_concept_mask`).
     - `cosplaydad.cad.sculpt`: `image_relief`, `hybrid_relief_fusion`, `local_3d_sculpt`, `horn_forge`, `fang_forge` (all tooth/fang builders consolidated here!), `organic_sculpt`, `ortho_sculpt`, `selective_finish`, `subd_sculpt`, `organic_vault`.
     - `cosplaydad.cad.dfam`: `print_assembly`, `mechanisms`, `wearable_armor`, `pack_3mf`, `plate_audit`, `preprint_qa`, `maker_mark`, `mask_buckle`.
     - `cosplaydad.cad.motifs`: unifies `cad/libs/*` + weapon/shield/botanical motifs (`arcane_botanical`, `shields`, `v3_museum`, `dwarven_norse`, `weapon_gothic`, `staff_gothic`, `dagger_geometry`, `norse_knotwork`, `celtic_knotwork_weave`, `filigree_primitives`, etc.).
   - Never start from raw cylinders/boxes when a graduated domain SDK already exists:
     - **2D-to-3D Relief Extraction & Hybrid Chassis Fusion (V8 — `image_relief`, `hybrid_relief_fusion`, `autolab.interior_diff`):** `extract_sculpted_relief` (Border-floodfill white/dark-BG segmentation, Depth-Anything-V2 ONNX + convexity-verified mirror photometric stereo, zero-halo masked guided filter, gradient-gated morphological shock), `project_relief_onto_chassis_stl` (exact pre-subdivision, `selectedonly=True` regional adaptive remeshing, linear-knee thickness-limited ±Y / inward-carved 360° radial relief, SIGGRAPH bilateral face-normal mesh filtering, concave boolean junction fillets), `build_watertight_bilateral_relief_slab` (zero-chassis bilateral OR `0.00000 mm` flat-backed plaques/shields), `render_ortho_clay_0deg`, and `compare_interior_relief` (lighting-invariant SSIM, Cavity-NCC, thin Canny Edge-F1, gradient parity, 5-band heatmap).
     - **Weapons & Museum Relief (`chassis`, `dwarven_norse`, `gothic_cathedral`, `v3_museum`, `relief_engine`, `vector_sculpt`):** radial blades (`pinch_guard=True`), Dwarven/Gothic sockets, guards, pommels, chiseled plait panels, V-groove runes, sharp-arris fluting, taut shingle leather, oak shafts.
     - **Print-Ready Auto-Splitting & `.3mf` (`print_assembly`):** `acquire_blender_gpu_lock`, `auto_split_at_collar_seams`, `lego_hidden_dovetail_hex_key`, `lego_spine_rod_bore` (w/ wall-thickness check), `lego_led_diffuser_bay` (`1.64 mm`), `apply_foundry_mark_to_flat_face` (`COSPLAY / DAD 3D`), `auto_orient_for_bambu`, `pack_and_audit_3mf`.
     - **Selective Micro-Finishing & SubD Sculpting (`selective_finish`, `subd_sculpt`, `edge_audit_render`):** Zero-QEM feature-locked regional isotropic remeshing (`apply_selective_finish`, `SelectiveFinishConfig`, `FinishZoneSpec`) preserving `0.0000 mm` drift on sharp cutting bevels; creased Catmull-Clark SubD guards/bolsters/pommels (`subd_cage_to_manifold`, `build_subd_*`); and the 4-panel 90° Edge-On Distal Taper + Raking Clay Audit (`render_edge_on_audit4`, `render_zone_pbr_batch`, `save_zone_ids_for_stl`, or `cd3d render --preset edge_audit4`).
     - **Moving Mechanisms (`mechanisms`):** `build_pip_knuckle_hinge(..., conical_pip=True)` (`45°` self-supporting cones), `build_involute_spur_gear`, `build_involute_internal_ring_gear`, `build_planetary_gearset`, `build_conical_bevel_gear`, `build_detented_spring_latch`, `build_articulated_armor_lame`, `audit_kinematic_assembly`.
     - **Wearable Ergonomic Armor (`wearable_armor`):** `HeadClearanceField`, `ShoulderClearanceField`, `hollow_over_mannequin_shell`, `build_sculpted_ergonomic_strap_channel`, `build_curved_rune_vcutters`, `audit_wearable_fit`, and `export_binary_stl_from_manifold` (`0.3s` float32 vertex-collision nudger).
     - **Twisted Botanical & Arcane Lighting (`arcane_botanical`):** `build_sdf_gnarled_root_cluster`, `build_brilliant_briolette_teardrop`, `build_stepped_natural_quartz`, `make_hollow_diffuser_shell` (`1.64 mm`), `build_engraved_astral_ring`, `build_embercore_socket_collar` (`32/38 mm`).
     - **Doubly-Curved Shields (`shields`):** `ShieldDomeSurface` (compound & `radial_dome=True`), `eval_multiscale_forge_peen`, `lego_shield_dome_shell`, `lego_shield_riveted_rim_band`, `lego_shield_umbo_boss`, `lego_shield_rear_forearm_straps`.
     - **Organic & 3D Donor Hybrid (`organic_sculpt` + `cosplaydad.cad.organic_vault` / `cd3d vault`):** `OrganicSDFScene`, `tps_warp_points`, `fuse_organic_with_forged_metal`, `clean_hybrid_manifold`, PLUS open multi-source mesh search/fetch w/ plain-English→Latin biology expansion (`search_donors`, `fetch_donor` across Smithsonian 3D, Poly Haven 3D, Sketchfab free/CC-BY/CC0, MorphoSource CT meshes, Scan The World statues, NIH 3D medical bridge, and unrestricted local imports via `register-local`), parametric human/face/bust/hand generation via MakeHuman/MPFB2 (`generate_human_donor`), botanical solidification & organic relief stamping (`solidify_botanical_donor`, `stamp_organic_relief_onto_surface`), and a lightweight "Actually Modified?" geometry-diff sanity check (`check_mesh_modified`, `export_forged_derivative`).
     - **V9 Local RTX 3090 Multi-View Sculpt + `Horn Forge` + `Fang Forge` (`local_3d_sculpt` / `cd3d sculpt-3d`, `horn_forge`, `fang_forge`, `ortho_sculpt`):** Zero-credit local RTX 3090 `Hunyuan3D-2mv` multi-view base sculpts (`Front + Side` concepts at `384³` -> `symmetrize_manifold_x` exact bilateral weld -> `sharpen_bone_crests_mesh` + non-periodic branching cranial sutures `sculpt_cranial_osteology_and_sutures`), paired with programmatic 3-tier FDM-safe beveled-keratin horns (`horn_forge.build_sculpted_horn`, `replace_region_with_horn_forge`) and consolidated anatomical dentition (`fang_forge`: `build_sculpted_tooth`, `build_dental_arcade`, `build_curved_dragon_fang`, `build_analytical_fang`, `replace_neural_teeth_with_fang_forge` — enamel-fluted carina saber canines, spatulate incisors, multi-cusped carnassial cheek molars, boar tusks, scalloped alveolar sockets). Proven on `MW_300` ObsidianWyrm Dragon Skull (`9.0/10` Senior Pro 6-view sign-off, `0/0/0/1` watertight, anti-spin D-key display stand + 2-plate Bambu `.3mf`).
2. **Run Forensic Concept Deconstruction + Sub-mm Void Extraction FIRST (`extract_concept_blueprint`):**
   - Generate `0°` orthographic studio concepts on uniform `#181B20` dark background (zero floor/shadows) and extract mm bounds, 41-station curves, and exact void contours before writing CAD.
3. **Enforce Zero-Quota Hard Mechanical & Print QA Before Judging:**
   - Reject immediately on ANY watertight failure (`open_edges > 0`, `nonmanifold_edges > 0`, `degenerate_tris > 0`, `islands != 1`).
   - Apply the matching domain gate: 2D Silhouette/Void CV Diff (`compare_stl_to_concept`), Mannequin `0.0000 mm³` clash + wall thickness (`audit_wearable_fit` — PLUS verify head-entry donning sweep on helmets!), 9-Pose `0.000000 mm³` Kinematic Clearance (`audit_kinematic_assembly`), or Bambu `256 mm` `cd3d qa` (`0` failures).
4. **Serialize All Blender Cycles OPTIX Renders with `acquire_blender_gpu_lock()`:**
   - Always wrap custom headless Blender GPU batches in `cosplaydad.cad.gpu_lock.acquire_blender_gpu_lock()` (`%TEMP%\cd3d_blender_gpu.lock`, re-entrant within the same process, `<= 44` samples, `<= 350k` tris) so parallel AutoLab sessions never VRAM-OOM. (`cd3d render`, `cd3d qa`, `edge_audit_render`, and `parts.*` Blender tools acquire it automatically.)
   - Audit EVERY round on **Honest Monochrome Matte Clay (zero fake bump maps!)** + **True Boolean Cross-Section Cutaways** (for mechanisms/lanterns/armor) + **90° Edge-On Taper** (for weapons/shields).
5. **Use Un-Anchored Blind Shuffled Dual-Tier Judging (`Flash` + `Senior Pro`) & Hard Fail-Closed Keep-or-Revert (`decide_dual_tier` / `unshuffle_and_decide`):**
   - Never expose round numbers, prior scores, or code summaries to visual critics.
   - **Honest Rubric Ceiling Calibration (Do Not Chase Unreachable Numbers):**
     - **DfAM / Mechanical / Optical `.3mf` Engineering** can genuinely hit **`9.0–9.6 / 10` on BOTH Flash and Senior Pro** (`EmberCore Arcane Lantern`: `9.2 Pro / 9.6 Flash`).
     - **Pure Programmatic Sculptural Clay** honestly plateaus around **`7.5–8.4 Senior Pro` / `8.0–9.1 Flash`** under `<= 350k` single-STL budgets. Stop once diminishing returns set in rather than burning dozens of rounds chasing `9.8 Pro`!
6. **Maintain Strict Parallel Isolation & Consolidated Graduation:**
   - During concurrent labs, write ONLY inside `labs/active/<lab>/`, the lab's own Drive suite, and its dedicated new SDK module; NEVER edit `parts/__init__.py`, `SKILL.md`, or run `git commit` from inside parallel labs. Graduate once in a single clean `lab-graduation` pass.

## 2. Empirically Proven CAD Technique Laws (V1–V8 Meta-Audit)
- **DO (`PROVEN_CORE`):**
  - **2D-to-3D Relief Projection Laws (V8):** Always pre-subdivide giant flat polygons (`subdivide_to_size`) before isotropic remeshing; concentrate dense `0.36–0.44 mm` triangles strictly on sculptural faces via PyMeshLab `selectedonly=True` (`z0`, not `z`); gate morphological shock strictly to top architectural gradients (`p70..p90`) to guarantee zero flat-plane mottling; bound planar blade displacement with a **Linear-Interior Soft-Knee Thickness Limiter** (`max_relief_to_thick_ratio ~ 0.82`) so tapered blades stay razor-sleek at `90°` edge-on; finish with **SIGGRAPH Bilateral Face-Normal Mesh Filtering** (`3 normal / 5 vertex, sigma_n=0.22–0.24`, NOT `6/9, 0.38` which over-softens); and ALWAYS use border-floodfill segmentation on dark `#181B20` backdrops so dark leather/metal reflections never punch Swiss-cheese holes!
  - **Use `compare_interior_relief` on `render_ortho_clay_0deg`:** Silhouette IoU plateaus at `~95%` once outlines match; always pair `compare_stl_to_concept` with `compare_interior_relief` (validated 100% rank-order predictive of dual-tier blind A/B outcomes) and ALWAYS include a `90°` edge-on view so thick un-tapered slabs cannot sneak past front-view judges!
  - **The Hybrid Organic Rule + Modified Sanity Check (`cosplaydad.cad.organic_vault`):** Pure Python dominates hard-surface, architectural, armor, and kinetic CAD. For skulls, creatures, faces, hands, plants, gnarled wood, or rocks, pull starting meshes from any vault source (`cd3d vault search/fetch` across Smithsonian, Poly Haven, Sketchfab free/CC-BY, MorphoSource CT scans, Scan The World, MPFB2 human generator, or `cd3d vault register-local` for any downloaded file), **modify the geometry meaningfully** (anatomical warping, chimera splicing, relief stamping, spine twist/bend, battle scars, EmberCore/metalwork fusion), and run `cd3d vault check-modified` / `export_forged_derivative()` so you never accidentally publish an unmodified starting copy!
  - **`0.3s` Float32 Vertex-Collision Nudger (`cosplaydad.cad.stl_io.export_watertight_stl` / `export_binary_stl_from_manifold`):** Permanently replaces destructive PyMeshLab hole-ripping by nudging only quantized float32 colliding vertices (`~0.0018 mm`), guaranteeing `0/0/0/1` closed manifolds cleanly.
  - **Zero-QEM Feature-Locked Regional Isotropic Remeshing (`selective_finish.py`):** Rescale target edge length analytically (`sqrt(n_cur / target)`) instead of letting QEM decimate flat planes; use 2-octave spherical-cap concave hammer peens (`blacksmith_concave_peens`) + strict `0.000 mm` edge/crest lock + crease-gated seams.
  - **Bold High-Relief Undercut Strapwork (`5.0–6.4 mm` wide, `6.5–7.2 mm` shadow pockets) & Analytical Surface Authenticity:** Voronoi/spherical hammer peens, steep `~30°` taut shingle leather wraps, non-periodic oak wood fissures, proud `3.0–3.4 mm` corner dome rivets, and recessed shield hulls (`h_front <= -2.0 mm`) below plank seams.
  - **`45°` Conical Print-in-Place Hinges & `50°` Ramped Bayonet L-Hooks:** Eliminates flat horizontal ceilings inside PIP hinges (`0.40–0.44 mm` normal clearance) and eliminates loose alignment dowels in multi-tier lanterns (`13/13` zero-support).
  - **Post-Union Void Cutting & Crossguard Width Clamping:** Always subtract negative-space cutters AFTER unioning cheek plates/sockets, and clamp sword blade width inside the crossguard Z-overlap band.
- **AVOID (`RETIRE_OR_FIX`):**
  - **Global Blender Voxel-Remesh on Forged Metalwork (`0–3` blind loss)** and **Polygonal Voronoi Facets / Un-Locked Crests** (read as crumpled foil / softened rivets under Senior Pro matte clay).
  - **Pre-Sculpt QEM Decimation** (collapses flat planes into slivers before displacement).
  - **Periodic Uniform Shaft Flutes, Puffy Symmetric Pipe-Ring Grips, and Swept-Tube "Churro" Bark** (immediately flagged as procedural CAD in matte clay).
  - **Coplanar Relief Floor Grazing** (always deepen recess pockets `-0.8 mm` so bars embed cleanly into solid metal) and **Thin Extruded PLA Rear U-Loops** on heavy shields/masks (use bolted/slotted hardware pockets).

## 3. Quick API Usage
```python
from cosplaydad.cad import core, dfam, motifs, parts, sculpt
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    compare_interior_relief,
    compare_stl_to_concept,
    compose_blind_ab_sheet,
    compose_blind_tournament_sheet,
    compose_evolution_strip,
    compose_part_macro_blind_ab,
    compose_showdown_board,
    decide_dual_tier,
    export_manifold_stl,
    extract_concept_blueprint,
    grade_process,
    render_process_scorecard_image,
    route_next_bottleneck,
    unshuffle_and_decide,
)
# Role facades (all lazy-loaded on first attribute access):
#   core.acquire_blender_gpu_lock, core.export_watertight_stl, core.audit_prop_stl,
#   core.bilateral_normal_mesh_filter, core.apply_concave_junction_fillet
#   sculpt.image_relief, sculpt.hybrid_relief_fusion, sculpt.local_3d_sculpt,
#   sculpt.horn_forge, sculpt.fang_forge, sculpt.organic_sculpt, sculpt.ortho_sculpt
#   dfam.print_assembly, dfam.mechanisms, dfam.wearable_armor, dfam.pack_3mf, dfam.plate_audit
#   motifs.arcane_botanical, motifs.shields, motifs.weapon_gothic, motifs.staff_gothic, ...
```
