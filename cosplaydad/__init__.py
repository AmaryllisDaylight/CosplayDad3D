"""
@CosplayDad3D Core Platform & Procedural CAD SDK
================================================
Installable package (`pip install -e .`) providing:
- `cosplaydad.config`     : Portable workspace, Google Drive, Blender, OpenSCAD, and mannequin paths
- `cosplaydad.catalog`    : Single Source of Truth model registry & exporters (`cd3d sync`)
- `cosplaydad.cad`        : QA gates, 3MF packing, Blender studio rendering, hardware, armor, staff, and geometry libs
- `cosplaydad.media`      : EmberStage photo/video ingest, Cover System v2.0, image polish
- `cosplaydad.publishing` : MakerWorld primed/ready builders, Facebook/Community kits, live URL stamping
- `cosplaydad.ops`        : Inbox CMS, Builder Support Forum, Command Center backend
"""

from __future__ import annotations

__version__ = "2.0.0"

from cosplaydad.compat import install_legacy_import_aliases
from cosplaydad.config import (
    find_bambu_studio_exe,
    find_blender_exe,
    find_dp_project_root,
    find_drive_root,
    find_mannequins_dir,
    find_openscad_exe,
    find_workspace_root,
)

install_legacy_import_aliases()

__all__ = [
    "__version__",
    "find_bambu_studio_exe",
    "find_blender_exe",
    "find_dp_project_root",
    "find_drive_root",
    "find_mannequins_dir",
    "find_openscad_exe",
    "find_workspace_root",
]
