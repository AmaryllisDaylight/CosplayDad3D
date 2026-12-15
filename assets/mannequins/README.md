# Shared Cosplay Mannequin STLs

Heavy mannequin `.stl` files are excluded from Git via `.gitignore` (`*.stl`) to keep the code repository lightweight.

Canonical copies live on Google Drive at:
`!cosplaydad3d/00_Shared_Assets/Mannequins/`

- `Adult_Cosplay_Head_Mannequin_mm.stl` (regenerable via `scripts/build_cosplay_head_mannequin.py`)
- `Female_Bust_Mannequin_Std_mm.stl` (regenerable via `scripts/build_female_bust_mannequins.py`)
- `Female_Bust_Mannequin_XL_mm.stl` (regenerable via `scripts/build_female_bust_mannequins.py`)

Use `path_config.find_mannequins_dir()` to resolve local cache first with automatic Google Drive fallback on laptop clones.
