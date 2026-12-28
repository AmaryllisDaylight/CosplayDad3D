# Sprint 06 Final Engineering Report — `sprint_06_cyberbrick_conduit`

> **Status:** `STOP_CONVERGED` (Peak Champion: **`S = 99.402 / 100`** at Round **`R2`**, `floor_pass = True`, **8/8 `pytest` green**, **5/5 real Bambu Studio CLI plates with 0 warnings**, **3/3 GPU-locked Blender 3D PlateAudit visual sign-off sheets passed**).

---

## 1. Mission & Architecture Overview

Built a verified, zero-support-FDM **CyberBrick (`CB_##`) & EmberCore (`ESP32`/LED) Mechatronics CAD Co-Design & Virtual-Ball Wire-Conduit Routing Engine** inside `labs/active/sprint_06_cyberbrick_conduit/`:

| File | Responsibility |
| :--- | :--- |
| `hardware_envelopes.py` | Parametric `manifold3d` keep-out, pocket, service-insertion corridor, physical nominal insertion sweep, and `45°` peaked plug-clearance envelopes for **22 SKUs** across CyberBrick (`XA003`, `XA004`, `XA005`, `XA003_XA004`, `PG001`, `PG002`, `PG003`, `LA002`, `LA003`, `LA008`, `KB003`, `XA006`, `XA007`, `XA008`, `PC003`, `SLIP_RING_12P5`) and EmberCore (`ESP32_C3_XIAO`, `ESP32_S3_DEV`, `BATTERY_18650`, `BATTERY_401520`, `WS2812B_STRIP`, `MH001_LAMP_PUCK`, `TACTILE_SWITCH`), plus true `1.64 mm` (`4 x 0.41 mm`) concentric optical diffuser sleeve builder. **9/9** official Bambu Lab Drive STLs cross-verified within `<= 0.35 mm`; all USB-C hoods verified `>= 13.5 x 8.5 mm`. |
| `conduit_router.py` | **Autonomous 3D Anisotropic-Teardrop SDF Voxel A\* + Control-Point-Optimized C2 Clamped Cubic B-Spline Router** (`ConduitSpaceField`, `route_conduit`, `build_conduit_solid`, `verify_virtual_ball_passability`). Computes an exact 3D Euclidean Distance Transform of `host_shell - all_pockets - insertion_shafts - previously_routed_conduits` via fast `manifold3d.slice` rasterization + `scipy.ndimage.distance_transform_edt`, finds bulkhead-centered 3D paths with zero manual waypoints, optimizes sparse clamped cubic B-spline control points via monotone backtracking block-gradient descent + reduced-knot Bezier fallback, sweeps `+Z`-aligned `45°` teardrop convex-hull capsules (`0/0/1` watertight, zero inner-bend self-intersection), and runs **ground-truth physics verification** on the actual exported STL (continuous Minkowski swept-ball boolean intersection `== 0.0 mm^3` + 16-ray radial wall-thickness raycast + closest-point outer-shell distance). |
| `cyberbrick_docgen.py` | Auto-generates Bambu Lab CyberBrick `.json` configs validated directly through Bambu's real `official_parser.py` + `official_devices.py`, AST-verified MicroPython `boot.py` + `.zip` bundles strictly enforcing `<= 800 kB` unzipped / `<= 250 kB` zipped, a **live MicroPython hardware simulator** executing the packaged `boot.py` against mocked `machine`/`utime`/`neopixel` + Bambu's real `official_servos.py` & `official_leds.py`, kit-matching Maker's Supply BOM optimizer (`ZK006` / `ZK004` / `ZK003` / `EmberCore`), and a studio-grade `1920x1080` **Control Layout & Wiring Diagram PNG** renderer (`0` box overlaps, `0` out-of-bounds wires, connector pills, Virtual-Ball Conduit QA Table). |
| `mechatronics_router.py` | Unified `MechatronicsCoDesigner` facade & CLI (`--list-skus`, `--verify-catalog`) integrating module placement, sequential inter-conduit SDF routing, boolean carving, full `>= 20 mm` `COSPLAY / DAD 3D` Armorer's Shield debossing (via `apply_foundry_mark_to_flat_face`, never retired `CD3D`), canonical watertight STL export (`export_watertight_stl`), native Bambu `.3mf` packaging (`pack_3mf`, `0.20mm Standard @BBL P2S`), `plate_audit`, and real Bambu Studio CLI `bambu_slice_qa` (using `acquire_bambu_cli_lock`). |
| `benchmark_mechatronics.py` | End-to-end 3-rig production benchmark (**Rig 1:** Motorized CyberBrick Cosplay Lantern Core, **Rig 2:** 2-Servo Articulated Cosplay Prop Pod, **Rig 3:** EmberCore ESP32 Cosplay Staff Handle) and strict 0–100 objective composite scorer `S`. |
| `test_mechatronics_router.py` | 8 comprehensive `pytest` unit & integration tests covering catalog/STL/USB-C checks, `1.64 mm` diffuser law, clear vs deliberately pinched virtual-ball detection, official Bambu parser + MicroPython runtime sim + diagram validation, autonomous obstacle-avoidance B-spline routing, sequential crossing-conduit 3D separation, BOM kit auto-selection, and full 3-rig end-to-end QA. |

---

## 2. Objective Score Trajectory (`R0` -> `R3`)

Composite Score Formula:
`S = 30 * virtual_ball_and_bend + 25 * wall_and_watertight + 25 * bambu_slicer_zero_warning + 20 * catalog_and_docs`

| Round | Score `S` | Delta | Floor Pass | Decision | Key Engineering Change & Ground-Truth Metrics |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **R0** | **79.095** | — | `False` | `REVERT` | Naive Catmull-Rom + manual waypoints baseline. `5/5` Bambu CLI plates clean, `0/0/1` watertight, `9/9` Drive STLs verified, `0.0 mm^3` ball collision, but naive spline caused `R_min = 0.82 mm` and `0.08 mm` pocket-wall slivers (`4/5` pytest). |
| **R1** | **89.424** | `+10.329` | **`True`** | **`KEEP`** | **First 100% Green Champion.** Replaced Catmull-Rom + manual waypoints with autonomous 3D anisotropic-teardrop SDF Voxel A\* + analytical circular-arc fillets + sequential inter-conduit SDF obstacle updating. All `14/14` autonomous conduits passed (`0.0 mm^3` collision, `wall >= 1.62 mm`), `5/5` Bambu CLI plates clean, `5/5` pytest pass; remaining gap was vertex-level start/end bend kinks (`R_min = 1.14 mm`) & MicroPython runtime sim / diagram OOB checks. |
| **R2** | **99.402** | **`+9.978`** | **`True`** | **`KEEP` (PEAK)** | **Control-Point-Optimized C2 Clamped Cubic B-Spline + Monotone Backtracking Block-GD + Reduced-Knot Bezier Fallback + Live MicroPython Official-Driver Simulator + Upgraded `1920x1080` Diagram.** Achieved **`25.0/25` wall+watertight**, **`25.0/25` real Bambu CLI (`5/5` plates clean)**, **`20.0/20` catalog+docs+sim**, **`29.402/30` virtual-ball+bend**. All `14/14` autonomous conduits hit **`0.0000 mm^3` collision**, **`min_wall >= 2.03 mm` (`2.03–9.66 mm`)**, **`R_min >= 6.02 mm` (`6.02–8.39 mm`)**, **`tang <= 4.9 deg`**, `100%` within real stock cable lengths! |
| **R3** | **99.390** | `-0.012` | **`True`** | `REVERT` -> **`STOP_CONVERGED`** | Added CLI entrypoints, expanded `pytest` to `8/8` passing tests (BOM kit optimizer + crossing-conduit 3D SDF separation), and rendered GPU-locked Blender 3D PlateAudit visual sign-off sheets (`3/3` rigs visually inspected via `read_file`, `0` failures). Marginal gain `< 2.0 pts` with `best_score = 99.402 >= 90.0` -> **`STOP_CONVERGED`**! Restored peak `R2` `conduit_router.py` while retaining R3 CLI + 8-test suite (`8/8` pytest verified green). |

---

## 3. Peak Champion Rig Telemetry (`S = 99.402`)

| Benchmark Rig | Watertight (`0/0/1`) | Maker's Mark (`COSPLAY/DAD 3D`) | Keep-out Overlap | Conduits (`Pass / Total`) | Min Wall | Min Bend `R` | Bambu Studio CLI (`0.20mm P2S`) | MicroPython `.zip` | Diagram (`1920x1080`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Rig 1:** `CB_02_Lantern_Core` | PASS (`2/2` parts) | `17` holes (`24 mm`) | `0.0 mm^3` | `6 / 6` PASS (`0.0 mm^3`) | `2.12 mm` | `6.02 mm` | `2/2` plates **0 warnings** (`0.0-0.1%` OH) | `1.9 kB` zip / `5.8 kB` raw (Sim PASS) | PASS (`0` overlap, `0` OOB) |
| **Rig 2:** `CB_03_DualServo_Pod` | PASS (`1/1` part) | `17` holes (`24 mm`) | `0.0 mm^3` | `5 / 5` PASS (`0.0 mm^3`) | `2.71 mm` | `7.12 mm` | `1/1` plate **0 warnings** (`0.1%` OH) | `2.0 kB` zip / `6.1 kB` raw (Sim PASS) | PASS (`0` overlap, `0` OOB) |
| **Rig 3:** `EC_01_Staff_Handle` | PASS (`2/2` parts) | `17` holes (`22 mm`) | `0.0 mm^3` | `3 / 3` PASS (`0.0 mm^3`) | `2.03 mm` | `6.97 mm` | `2/2` plates **0 warnings** (`0.0-0.1%` OH) | `1.6 kB` zip / `4.3 kB` raw (Sim PASS) | PASS (`0` overlap, `0` OOB) |

---

## 4. Why Stopped

`circuit_breaker.py` returned **`STOP_CONVERGED`** after Round `R3`:
> *"Target score reached (99.40 >= 90.0) with last marginal gain < 2.0 pts."*

Peak champion code (`R2` `conduit_router.py` + `R3` CLI & 8-test suite) is verified on disk with **8/8 `pytest` passing**.

---

## 5. Exact Graduation Instructions for `cosplaydad/` Integration Pass

When promoting `sprint_06_cyberbrick_conduit` into the permanent `cosplaydad` package during the Integration pass:

1. **Create package `cosplaydad/cad/mechatronics/`** and move the 4 production modules:
   - `labs/active/sprint_06_cyberbrick_conduit/hardware_envelopes.py` -> `cosplaydad/cad/mechatronics/hardware_envelopes.py`
   - `labs/active/sprint_06_cyberbrick_conduit/conduit_router.py` -> `cosplaydad/cad/mechatronics/conduit_router.py`
   - `labs/active/sprint_06_cyberbrick_conduit/cyberbrick_docgen.py` -> `cosplaydad/cad/mechatronics/cyberbrick_docgen.py`
   - `labs/active/sprint_06_cyberbrick_conduit/mechatronics_router.py` -> `cosplaydad/cad/mechatronics/router.py` (re-exported in `cosplaydad/cad/mechatronics/__init__.py` as `MechatronicsCoDesigner`, `ConduitSpaceField`, `route_conduit`, `verify_virtual_ball_passability`, `HARDWARE_CATALOG`, `build_concentric_diffuser_sleeve`, `generate_micropython_bundle`, `render_wiring_and_control_diagram`).
2. **Promote tests**:
   - Move `test_mechatronics_router.py` -> `tests/test_mechatronics_router.py` (updating imports to `from cosplaydad.cad.mechatronics import ...`) and keep `benchmark_mechatronics.py` under `cosplaydad/cad/mechatronics/benchmarks.py` or `labs/archive/sprint_06_cyberbrick_conduit/`.
3. **Wire `cd3d` CLI subcommand**:
   - Register `cd3d mechatronics` in `cosplaydad/cli.py` delegating to `cosplaydad.cad.mechatronics.router.main` (`--list-skus`, `--verify-catalog`).
4. **Update `cosplaydad/cad/parts/__init__.py` (optional lazy facade)** so AutoLab sessions (`cosplaydad.cad.parts`) can import `MechatronicsCoDesigner` & `HARDWARE_CATALOG` lazily alongside `emberspark_pod` and `print_assembly`.
5. **Run full repo test suite (`pytest tests/test_mechatronics_router.py -v`)** and archive `labs/active/sprint_06_cyberbrick_conduit` to `labs/archive/` via the `lab-graduation` workflow.
