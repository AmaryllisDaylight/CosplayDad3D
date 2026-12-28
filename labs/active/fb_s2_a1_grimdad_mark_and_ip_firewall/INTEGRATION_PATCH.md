# Wave-B Integration Guide (`INTEGRATION_PATCH.md`) — Pack A1 (`fb_s2_a1_grimdad_mark_and_ip_firewall`)

> **Target Wave-B Sprint:** `fb_s2_20_integrate`
> **Source Sandbox:** `labs/active/fb_s2_a1_grimdad_mark_and_ip_firewall/`
> **Zero-Risk Compliance:** Read-only on Google Drive, MakerWorld Exclusive = OFF, VelvetCaliper firewalled, Full `GrimDad` wordmark ONLY (NEVER `GD` or `CD3D`).

---

## 1. Files to Promote into `cosplaydad/`

| Sandbox File | Production Destination | Action |
| :--- | :--- | :--- |
| `grimdad_mini_ip_firewall_spec_v1_2.json` | `cosplaydad/publishing/data/grimdad_mini_ip_firewall_spec_v1_2.json` | Copy as package data (ensure `pyproject.toml` includes `*.json` & `*.svg` package data) |
| `grimdad_wordmark_silhouette.svg` | `cosplaydad/cad/data/grimdad_wordmark_silhouette.svg` | Copy as offline/CI fallback vector asset (Drive PNG remains primary via `find_drive_root()`) |
| `grimdad_maker_mark.py` | `cosplaydad/cad/grimdad_maker_mark.py` + re-exports in `cosplaydad/cad/maker_mark.py` | Copy module & export `write_grimdad_vgroove_cutter_stl`, `build_grimdad_vgroove_cutter_manifold`, `stamp_grimdad_underside_manifold`, `solve_circular_base_placement`, `audit_wordmark_nozzle_survival`, `verify_stamped_mesh_geometry`, `validate_grimdad_mark_policy` |
| `grimdad_ip_firewall.py` | `cosplaydad/publishing/grimdad_ip_firewall.py` + re-exports in `cosplaydad/publishing/ip_and_seo.py` | Copy module & re-export `load_firewall_spec`, `normalize_for_ip_scan`, `scan_ip_firewall`, `assert_grimdad_ip_safe`, `scan_3mf_for_ip`, `scan_docx_for_ip`, `scan_package_directory_for_ip`, `validate_tier_qa`, `GrimDadMiniProvenance`, `run_grimdad_audit_v2_plugin` |
| `test_grimdad_mark_and_firewall.py` | `tests/test_grimdad_mark_and_firewall.py` | Copy and update relative imports to `cosplaydad.cad.grimdad_maker_mark` & `cosplaydad.publishing.grimdad_ip_firewall` |

---

## 2. Exact Patch Points

### A. `cosplaydad/cad/maker_mark.py`
Append clean re-exports at the bottom of `cosplaydad/cad/maker_mark.py` (preserving 100% backward compatibility with `write_vgroove_cutter_stl` and `write_stamped_cylindrical_cup_stl`):

```python
from cosplaydad.cad.grimdad_maker_mark import (
    BasePlacementSolution,
    NozzleSurvivalReport,
    audit_wordmark_nozzle_survival,
    build_grimdad_vgroove_cutter_manifold,
    check_magnet_and_rim_clearance,
    render_underside_depth_map,
    solve_circular_base_placement,
    stamp_grimdad_underside_manifold,
    validate_grimdad_mark_policy,
    write_grimdad_vgroove_cutter_stl,
)
```

Also enforce in `write_vgroove_cutter_stl`: if `kind` is `"gd"` / `"gd_monogram"`, raise the same clear `ValueError` redirecting GrimDad tabletop callers to `write_grimdad_vgroove_cutter_stl(kind="grimdad")`.

### B. `cosplaydad/publishing/ip_and_seo.py`
Append re-exports so any publisher or showcase generator can import directly from `cosplaydad.publishing.ip_and_seo`:

```python
from cosplaydad.publishing.grimdad_ip_firewall import (
    assert_grimdad_ip_safe,
    load_firewall_spec,
    normalize_for_ip_scan,
    scan_3mf_for_ip,
    scan_ip_firewall,
)
```

### C. `cosplaydad/publishing/audit_rules_v2.py`
Inside `_check_firewall_and_terrain_sop(...)` (around line 2765, replacing the legacy inline `TERRAIN_IP_REDLIST` regex loop on `MW_5XX` packages):

```python
from cosplaydad.publishing.grimdad_ip_firewall import run_grimdad_audit_v2_plugin

# Replace inline TERRAIN_IP_REDLIST check with full 375+-token GrimDad IP Firewall + .3mf object scan + Tier T/D QA:
run_grimdad_audit_v2_plugin(
    report=report,
    pkg_dir=pkg_dir,
    mwr=mwr,
    all_copy=all_copy,
    stls=stls,
    parsed_3mfs=parsed_3mfs,
)
```

### D. Optional `cd3d` CLI Subcommands (for `cosplaydad/cli.py`)
- `cd3d grimdad-mark <input.stl> --out <stamped.stl> --nozzle 0.4 --width 32.0` -> calls `stamp_grimdad_underside_manifold`
- `cd3d grimdad-ip <path_or_text>` -> calls `scan_ip_firewall` / `scan_3mf_for_ip` / `validate_tier_qa`

---

## 3. Post-Integration Verification Checklist for Wave-B
1. Run `pytest tests/test_grimdad_mark_and_firewall.py -v` -> 100% green.
2. Run full regression `pytest tests/` -> 0 failures.
3. Run `cd3d audit MW_501`, `cd3d audit MW_502`, `cd3d audit MW_503` (strictly read-only) -> confirm `0` false positives from `grimdad_mini_ip_firewall`.
4. Confirm zero `VelvetCaliper` / `cults3d` bleed and zero Drive writes.
