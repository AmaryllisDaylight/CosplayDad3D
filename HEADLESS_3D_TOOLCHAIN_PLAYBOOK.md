# Headless 3D Toolchain & Cosplay Mask Ergonomics Playbook (`@cosplaydad3d`)

> **Core Philosophy**: Use the **right open-source 3D engine for each geometry problem** instead of forcing one tool to do everything. Organic AI sculpts, exact watertight 3D booleans, parametric mechanical CAD, mesh remeshing, and slicer print-profile verification each have a specialized open-source C++ kernel installed on this machine.

---

## 1. Installed Open-Source Headless 3D Stack & Decision Matrix

| Tool / Library | Installed Location / Import | Core Strengths | When to Use It ("Best Tool for the Job") |
| :--- | :--- | :--- | :--- |
| **Blender 5.2.3 LTS** *(GPL)* | `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe --background --python ...` | `bmesh`, `BVHTree`/`KDTree` spatial raycasting, smooth $C^\infty$ cage/surface deformations, LSCM UV visor unfolding, Workbench/Cycles clay rendering | **1. Organic Tripo Sculpt Warping & Hollowing** (wrapping masks/bracers/pauldrons around anatomical mannequins, `KDTree`-guarded shell slimming, studio verification renders). |
| **`manifold3d` 3.5+** *(Apache-2.0, Google/Emmett Lalish)* | `python -c "import manifold3d"` | Exact C++ Manifold boolean kernel (`+` Union, `-` Difference, `^` Intersect). Completes `280k`-tri booleans in `<0.4s` and **mathematically guarantees `open_edges == 0` and `nonmanifold_edges == 0`** | **2. All High-Poly 3D Booleans** (fusing hidden Footman strap bridges, punching diamond-tip strap tunnels, embedding `@cosplaydad3d` Maker's Marks, cutting registration sockets without Blender boolean stalls or kissing edges). |
| **`build123d` 0.12+** *(Apache-2.0, OpenCascade BREP)* | `python -c "import build123d"` | True parametric mechanical CAD (exact fillets, chamfers, threads, snap-fits, dovetails, hinges, ESP32/USB-C bays, `.step` + `.stl` + `.3mf` export) | **3. Mechanical Parts, Hardware & Electronics Cores** (wig-safe strap clasps, tri-glide buckles, Flinn's Lantern internal LED chassis, wall hooks, magnetic doors, precision jigs). |
| **OpenSCAD Nightly (`--backend=manifold`)** *(GPLv2)* | `%LOCALAPPDATA%\Programs\OpenSCAD_Nightly\OpenSCAD-2026.12.05-x86-64\openscad.com --backend=manifold -o out.stl in.scad` | Sub-second CLI compilation of `.scad` parametric generators powered by the C++ Manifold backend + MakerWorld Customizer `.scad` compatibility | **4. Parametric MakerWorld Suites** (`generators/chainmail/`, `snowflakes/`, `hype_chains/`, `tabletop_scad_suite/`, and `.scad` files uploaded to MakerWorld Parametric Model Maker). |
| **`PyMeshLab` 2025.7+** *(GPL, VCG MeshLab)* | `python -c "import pymeshlab"` | Screened Poisson reconstruction, isotropic remeshing, volume-preserving Taubin smoothing, curvature-preserving quadric decimation | **5. Heavy Mesh Healing & Remeshing** (cleaning raw 4M–10M-tri Tripo/photogrammetry scans, repairing shredded topology, uniform isotropic remeshing before sculpting). |
| **`trimesh` + `rtree` + `scipy` + `shapely`** *(MIT/BSD)* | `python -c "import trimesh, scipy, shapely"` | Fast cross-section slicing, ray-mesh queries, convex hulls, 2D polygon offsets, `audit_stl_watertight()`, and `preprint_qa_gate.py` | **6. Automated Dimensional & Pre-Print QA Gates** (measuring wall chords, slip-fit tolerances, insertion sweeps, center of gravity, and manifold audits). |
| **Bambu Studio / PrusaSlicer CLI** *(AGPL)* | `C:\Program Files\Bambu Studio\bambu-studio.exe` | Headless `.3mf` plate packing, support generation, filament gram & print-time estimation | **7. Final `.3mf` Print Profile Packaging** (`06_Bambu_3MF_Profile/`). |

---

## 2. Standard Hybrid Pipeline Pattern (Blender + `manifold3d` + Mannequin Fit)

When converting a raw Tripo sculpt (`*_v1.stl`) into a wearable cosplay piece (`*_Clean_mm.stl` and `*_StrapBridges_mm.stl`), combine **Blender** and **`manifold3d`** in two clean phases (reference implementation: `scripts/build_mw63_dainsleif_mask.py`):

1. **Gold-Master Lock**: Lock `*_v1.stl` read-only (`stat.S_IREAD`) and verify its SHA-256 before and after running.
2. **Phase 1 — Smooth Differential-Geometry Deformation in Headless Blender**:
   - Decompose `v1` into a heavily smoothed low-frequency reference surface `y_ref_v1(s, z)` (`sigma = 15 mm` Gaussian) plus crisp high-frequency exterior bevel relief `h_local = y - y_ref_v1(s, z)`.
   - Map onto a smooth $C^\infty$ anatomical target surface aligned to our millimeter-accurate reference mannequin (`assets/mannequins/Adult_Cosplay_Head_Mannequin_mm.stl`) using the **Parallel-Frame Map**:
     $$P_{\text{warped}}(s, y, z) = P_{\text{target}}(s, z) + h_{\text{local}} \cdot N_{\text{target}}(s, z)$$
     Because `|h_local * kappa| << 1`, this map has strictly positive Jacobian everywhere (`0` self-intersections, `100%` undistorted bevel crispness).
   - Run `KDTree`-guarded inner-surface slimming/reinforcement (`inner_mask` eroded away from exterior creases; `kd_ext` protecting 100% of exterior sculpt) so thick `18–22 mm` Tripo interior lumps slim down to `4.2–5.2 mm` and thin `<3.5 mm` rims thicken to `~3.9 mm`.
   - Export `*_Clean_mm.stl` + individual inner-wall-conformed Footman bridge solids (`bridge_*.stl`) and diamond-tip tunnel cutters (`cutter_*.stl`).
3. **Phase 2 — Sub-Second Watertight Boolean Assembly in Host Python via `manifold3d`**:
   - Fuse bridges and subtract strap tunnels using `manifold3d.Manifold` (`m_body = m_body + m_bridge - m_cutter`), followed by `weld_submicron_slivers()` (`0.0001 mm` grid weld) and `audit_stl_watertight()`.
4. **Phase 3 — Quantitative Mannequin Clearance Audit & 6-Panel Studio Clay Render**:
   - Load `*_StrapBridges_mm.stl` onto `Adult_Cosplay_Head_Mannequin_mm.stl`, raycast signed clearances across Nasion, Glabella, Pupil/Eyelash (`>= 8 mm`), Supraorbital Brow, Zygoma, and Temple, and render a 6-panel verification sheet (`Front`, `Inner Back`, `Seated Front`, `Seated 3/4`, `Seated Side`, `Seated Top-Down`) for visual inspection via `read_file`.

---

## 3. Cosplay Half-Mask & Full-Mask Ergonomic Standards

### 3.1 Canonical Adult Head Reference (`assets/mannequins/Adult_Cosplay_Head_Mannequin_mm.stl`)
Generated by `scripts/build_cosplay_head_mannequin.py` (50th-percentile ANSUR-II adult head):
- **Bi-temporal Width**: `150.0 mm` (`X = -75.0 .. +75.0 mm`; `-X` = wearer's **Right**, `+X` = wearer's **Left**).
- **Bi-zygomatic Cheekbone Width**: `143.0 mm` (`X = -71.5 .. +71.5 mm`).
- **Interpupillary Distance (IPD)**: `64.0 mm` (Pupils at `X = ±32.0 mm`, `Z = 84.0 mm`, cornea apex `Y = +2.0 mm`).
- **Nasion / Nasal Bridge**: `X = 0.0, Z = 88.0, Y = -6.0 mm` sloping forward to Nose Tip `Z = 53.0, Y = -24.5 mm`.
- **Target Eye Opening Size**: `~37–42 mm` wide × `20–25 mm` tall, with `>= 8–10 mm` cornea/eyelash clearance.
- **Target Transverse Face-Wrap Radius**: `R ≈ 77–82 mm` (sweeping outer cheekbone/temple `~42–50 mm` rearward `+Y` relative to nasal midline so the mask hugs the side of the face instead of floating off the nose bridge).

### 3.2 Asymmetric Half-Mask 3-Point Hidden Rigging & Physical Print Lessons (`MW_63` Pattern)
One-sided half-masks with tall outer horns twist or droop if rigged with a single horizontal strap. Always provide **3 hidden underside Footman bridges** (`3/4"` / `20 mm` webbing -> `21.6 × 3.5 mm` clear diamond-tip tunnel) plus a flat support-free **Wig-Safe Slide Clasp & No-Sew Tri-Glide Kit**, and enforce these **3 mandatory physical-fit rules**:
1. **Eliminate 100% of Tripo's Rear Perimeter Cookie-Cutter Ridges (`360°` Oversized `BackShaver`)**:
   - Tripo extrudes a raised `10–16 mm` backward lip around the entire back perimeter of masks. Never erode/protect the rear rim during hollowing (which leaves painful inward-jutting walls that dig into the face). Guard **only** front-facing exterior sculpt triangles (`normal.y < -0.22`) and sweep a smooth `BackShaver` **`30+ mm` past all `360°` of outer, lower, and medial edges** in flat `(s, y, z)` space *before* cylindrical wrapping so the back becomes an edge-to-edge flush `~5.0 mm` shell.
2. **Pre-Slot Bridges Before Union (`m_slotted = m_bridge - m_cutter`, THEN `m_clean + m_slotted`) + Topological Genus Lock**:
   - Subtracting a wide slot cutter after unioning a bridge onto a convexly curved cheek can clip through the exterior cheek wall without tripping `open_edges == 0`. Always cut the slot tunnel out of the isolated bridge **first** (`m_bridge - m_cutter`), union the slotted bridge onto `m_clean` **second**, and assert `genus(StrapBridges) == genus(Clean) + N_bridges` (`trimesh.euler_number`) so exterior cheek holes are mathematically impossible.
3. **Size by Actual Face Chord (Not Horn Height!) & Use `45°` 3D Diagonal Plate Orientation**:
   - Tall horns consume `45–50%` of total Z height. Size masks to real adult/XL facial dimensions (`~98–102 mm` open nose-to-temple chord, `R_temple ≈ 88 mm`, `~50 × 28 mm` eye window -> `~305 mm` total height with horn). Even at `305 mm` tall, angling `~50°` backward along the `45°` XY bed diagonal packs the entire mask into a `~208 × 205 × 208 mm` box (fitting both Bambu **H2S** upright and standard **`256³ mm` X1C/P1S/P2S/A1** plates in one uncut piece!).

### 3.3 Standard Reusable Mask/Helmet Clip Option (`scripts/cosplaydad_mask_buckle.py` v2.0)
For all wearable cosplay mask and helmet builds, **prefer the `@CosplayDad3D` v2.0 Long-Lever 3-Prong Fastex Side-Release Buckle** (`scripts/cosplaydad_mask_buckle.py`, `build_side_release_buckle(strap_w=21.4|26.6, top_strap_hub=False|True)`) as our go-to clip style (or primary clip option alongside any specialized fastener):
- **Proven FDM Mechanics**: `~18.2 mm` long tapered cantilever flex arms with the `-6°` self-energizing deadbolt catch at the **far end** (never a short stub near the root!), `~2.9 N` click-in force, `~3.9 N/side` thumb-pinch release, and a calibrated anti-jam hard-stop (`<= 1.68%` max PLA strain — verified via full continuum Euler-Bernoulli insertion sweep up to `+0.35 mm` printer over-extrusion).
- **Wig-Safe & Zero-Support Flat Print**: `6.6 mm` ultra-slim enclosed top/bottom shell, twin floor-to-roof guide ribs from `X = 0.0 mm` (`<= 8.9 mm` throat bridge, zero mouth droop), `+0.90 mm` Z clearance, `+0.95 mm` axial collar over-travel, integrated no-sew wavy-grip elastic slots (`3/4"` / `20 mm` or `1"` / `25 mm`), and an optional 5-strap 3-Way Crown Hub (`top_strap_hub=True`) mounted clear of both thumb pinch bays.
