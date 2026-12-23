# Retired Parts SDK Modules (`labs/archive/retired_parts_sdk/`)

Historical SDK modules retired from `cosplaydad/cad/parts/` during Phase 2 repository hygiene:

- **`blender_finish.py`** — Global Blender `REMESH(VOXEL)` post-processor (`apply_blender_finish`). Explicitly banned after its `0–3` blind A/B loss in AutoLab V2 (`SKILL.md` `RETIRE_OR_FIX`); replaced by `cosplaydad.cad.sculpt.selective_finish` (zero-QEM feature-locked regional isotropic remeshing) and `cosplaydad.cad.core.mesh_filters` (SIGGRAPH bilateral face-normal denoising).
- **`skull_forge.py`** — Superseded pure-parametric dragon skull SDF generator (`DragonSkullForgeSpec`, `build_dragon_skull_forge`). Replaced by V9 `local_3d_sculpt` (local RTX 3090 `Hunyuan3D-2mv`) + `horn_forge` + `fang_forge` (`MW_300` ObsidianWyrm Dragon Skull).

Preserved here for full Git history and archived experiment reproducibility via `python labs/archive/run_archived.py ...`.
