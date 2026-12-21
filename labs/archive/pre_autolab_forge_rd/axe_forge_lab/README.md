# Cosplay Axe Forge Lab (`labs/active/axe_forge_lab/`)

Zero-Tripo, pure-analytical programmatic cosplay battle-axe CAD R&D lab built on `manifold3d`, `numpy`, `scipy`, and the 9 promoted EmberCore Staff CAD SDK libraries (`cosplaydad.cad.libs.*`).

## Scripts
- `axe_geometry.py` — Core Axe CAD kernel:
  - `build_sculpted_axe_blade()` — True 3D polar/curvilinear variable-thickness hollow-ground blade lofting (`hollow_forged`, `stepped_bevel`, `lenticular_convex`, `cnc_split_plate`, `cleaver_chisel`, `ribbed_dragon_wing`) + analytical `BladeCheekSurface` heightfield `y_cheek(x, z)`.
  - `conform_xy_relief_to_cheek()` & `sweep_conformal_cheek_rib()` — Projects any flat EmberCore SDK relief, Elder Futhark rune, Celtic weave, Kumiko lattice, or gothic border conformally onto curved hollow-ground axe cheeks.
  - `AxeHaftCarrier` — 3D curved S-bend ergonomic haft spline + Darboux surface mapper (`celtic_knotwork_weave` & dragon-scale compatible), tangent-aligned collars, forged eye sockets, and riveted langets.
  - `build_smax_organic_skeleton()` — Fast Z-bucketed & AABB-pruned BCC `level_set` + PyMeshLab Taubin volumetric organic SDF engine (ossuary bone cages, Kraken tentacles).
- `axe_archetypes_sdk.py` — Multi-archetype modules (Gothic Rose Window & Battlements, Clustered Colonnette Haft, Openwork Clockwork Astrolabe Gear Train, External Copper Conduits, Conformal Japanese *Asanoha* Kumiko Lattice, Articulated Vertebral Spine Haft, Coiled Ammonite Pommel, Celestial Starburst & Milgrain Arcs, CNC Hex Bolts & Carabiner Pommel).
- `dev_rounds_engine.py` & `run_round.py` — 7-round visually-audited evolution (`R01 -> R07`) across 4 contrasting benchmarks (`B1` Cathedral, `B2` Norse Bearded, `B3` Clockwork Labrys, `B4` Abyssal Bone).
- `forge_10_new_axes.py` — Forges & batch-audits 10 radically distinct original cosplay axes (`A01–A10`).

## Usage
```bash
# Run any development round (R01..R07)
python labs/active/axe_forge_lab/run_round.py R07 --samples 40

# Forge all 10 original cosplay axes (or pass --only A02 A06)
python labs/active/axe_forge_lab/forge_10_new_axes.py --version v2 --samples 40
```

## Google Drive Outputs (`!cosplaydad3d/06_Parametric_Suites/08_Cosplay_Axe_Forge_Lab/`)
- `Concepts_10/00_Concept_Board_10_Axes.jpg`
- `Dev_Rounds_R01_R07/00_Evolution_Board_R01_to_R07.jpg` & `R01..R07/Round_RXX_Audit_Sheet.jpg`
- `New_Axes_10/00_New_Axes_10_Gallery_v2.jpg`, `Jury_Audit_A01_A05_v2.jpg`, `Jury_Audit_A06_A10_v2.jpg`
- `STLs/` (`38/38` verified watertight `open=0, nm=0, deg=0, isl=1`)
- `Flipbook/` (chronological swipe-through review sequence)
