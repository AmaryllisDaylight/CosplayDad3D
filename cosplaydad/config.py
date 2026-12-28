#!/usr/bin/env python3
"""
Portable Path & Toolchain Resolver for @CosplayDad3D (Desktop & Laptop Compatible)
==================================================================================
Single canonical resolver for:
- `WORKSPACE_ROOT` : Git repo root (`c:\\P\\CosplayDad3D`)
- `DRIVE_ROOT`     : Google Drive `!cosplaydad3d` across any drive letter C:..Z: or ~/Google Drive
- `DP_PROJECT_ROOT`: `DP` / `Duoprompt` repo for Firebase Hosting deployment
- `MANNEQUINS_DIR` : Fast local `assets/mannequins/` with Drive `00_Shared_Assets/Mannequins` fallback
- External tools   : Blender, OpenSCAD Nightly, Bambu Studio CLI
"""

from __future__ import annotations

import os
import shutil
import string
import subprocess
import time
from pathlib import Path

BLENDER_CANDIDATES = [
    r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.0\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 3.0\blender.exe",
]

OPENSCAD_CANDIDATES = [
    r"C:\Program Files\OpenSCAD (Nightly)\openscad.exe",
    r"C:\Program Files\OpenSCAD\openscad.exe",
    r"C:\Program Files (x86)\OpenSCAD\openscad.exe",
]

BAMBU_STUDIO_CANDIDATES = [
    r"C:\Program Files\Bambu Studio\bambu-studio.exe",
    r"C:\Program Files (x86)\Bambu Studio\bambu-studio.exe",
]


def find_workspace_root() -> Path:
    """Return the root of the CosplayDad3D codebase."""
    env_override = os.environ.get("COSPLAYDAD_WORKSPACE_ROOT")
    if env_override:
        p = Path(env_override)
        if p.exists():
            return p.resolve()

    here = Path(__file__).resolve()
    for parent in (here.parent.parent, *here.parents):
        if (parent / "pyproject.toml").exists() or (parent / "AGENTS.md").exists():
            return parent
    return here.parent.parent


def _scan_drive_candidates() -> Path | None:
    drive_letters = ["G"] + [c for c in string.ascii_uppercase if c != "G"]
    for letter in drive_letters:
        for sub in ("My Drive\\!cosplaydad3d", "!cosplaydad3d", "Google Drive\\!cosplaydad3d"):
            cand = Path(f"{letter}:\\{sub}")
            try:
                if cand.exists():
                    return cand
            except OSError:
                continue

    home = Path.home()
    for rel in (
        "Google Drive/My Drive/!cosplaydad3d",
        "Google Drive/!cosplaydad3d",
        "My Drive/!cosplaydad3d",
    ):
        cand = home / rel
        if cand.exists():
            return cand
    return None


def _is_gdrive_running() -> bool:
    """Return True if GoogleDriveFS.exe is already running in Windows tasklist."""
    if os.name != "nt":
        return False
    try:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq GoogleDriveFS.exe", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=creationflags,
        )
        return "googledrivefs.exe" in (res.stdout or "").lower()
    except Exception:
        return True


def find_drive_root() -> Path:
    """
    Auto-detect the `!cosplaydad3d` Google Drive folder across any Windows drive letter
    or via COSPLAYDAD_DRIVE_ROOT.

    NEVER invokes GoogleDriveFS.exe if `!cosplaydad3d` is already mounted OR if
    GoogleDriveFS.exe is already running in tasklist.
    """
    env_override = os.environ.get("COSPLAYDAD_DRIVE_ROOT")
    if env_override:
        p = Path(env_override)
        try:
            if p.exists():
                return p
        except OSError:
            pass

    ws_root = find_workspace_root()
    if ws_root.parent.name.lower() == "!cosplaydad3d":
        return ws_root.parent

    for attempt in range(3):
        found = _scan_drive_candidates()
        if found is not None:
            return found
        if attempt < 2:
            time.sleep(0.4)

    if _is_gdrive_running():
        for _ in range(12):
            time.sleep(0.5)
            found = _scan_drive_candidates()
            if found is not None:
                return found
        return Path(r"G:\My Drive\!cosplaydad3d")

    gdfs_dir = Path(r"C:\Program Files\Google\Drive File Stream")
    if gdfs_dir.exists() and os.environ.get("COSPLAYDAD_NO_AUTOSTART_DRIVE") != "1":
        exes = sorted(gdfs_dir.glob("*/GoogleDriveFS.exe"), reverse=True)
        if exes:
            try:
                subprocess.Popen(
                    [str(exes[0])],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                for _ in range(10):
                    time.sleep(1)
                    found = _scan_drive_candidates()
                    if found is not None:
                        return found
            except Exception:
                pass

    return Path(r"G:\My Drive\!cosplaydad3d")


def find_dp_project_root() -> Path:
    """Auto-detect the `DP` / `Duoprompt` Firebase project folder on Desktop or Laptop."""
    env_override = os.environ.get("COSPLAYDAD_DP_ROOT")
    if env_override:
        p = Path(env_override)
        if p.exists():
            return p

    ws_root = find_workspace_root()
    candidates = [
        Path(r"c:\P\DP"),
        Path(r"c:\P\Duoprompt"),
        ws_root.parent / "DP",
        ws_root.parent / "Duoprompt",
        Path.home() / "P" / "DP",
        Path.home() / "DP",
        Path.home() / "Duoprompt",
    ]
    for c in candidates:
        try:
            if c.exists() and (c / "firebase.json").exists():
                return c
        except OSError:
            continue

    return Path(r"c:\P\DP")


def find_mannequins_dir() -> Path:
    """
    Return the directory containing adult cosplay head & bust mannequin STLs.
    Prefers fast local `assets/mannequins/` when populated, falling back to
    `DRIVE_ROOT/00_Shared_Assets/Mannequins`.
    """
    local_dir = find_workspace_root() / "assets" / "mannequins"
    if local_dir.is_dir() and any(local_dir.glob("*.stl")):
        return local_dir
    drive_dir = find_drive_root() / "00_Shared_Assets" / "Mannequins"
    if drive_dir.is_dir():
        return drive_dir
    return local_dir


def find_blender_exe() -> str:
    """Locate Blender 5.x/4.x executable dynamically on PATH or Program Files."""
    env_override = os.environ.get("COSPLAYDAD_BLENDER_EXE")
    if env_override and os.path.exists(env_override):
        return env_override

    which_b = shutil.which("blender")
    if which_b and os.path.exists(which_b):
        return which_b

    for base in (
        Path(r"C:\Program Files\Blender Foundation"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Blender Foundation",
    ):
        if base.exists():
            found = sorted(base.glob("*/blender.exe"), reverse=True)
            if found:
                return str(found[0])

    for cand in BLENDER_CANDIDATES:
        if os.path.exists(cand):
            return cand
    raise FileNotFoundError(
        "Could not find blender.exe. Install Blender or set COSPLAYDAD_BLENDER_EXE."
    )


def find_openscad_exe() -> str:
    """Locate OpenSCAD Nightly or stable executable."""
    env_override = os.environ.get("COSPLAYDAD_OPENSCAD_EXE")
    if env_override and os.path.exists(env_override):
        return env_override

    which_o = shutil.which("openscad")
    if which_o and os.path.exists(which_o):
        return which_o

    tools_dir = Path(r"C:\tools")
    if tools_dir.is_dir():
        for pat in ("OpenSCAD*/openscad.com", "OpenSCAD*/openscad.exe"):
            hits = sorted(tools_dir.glob(pat), reverse=True)
            if hits:
                return str(hits[0])

    for cand in OPENSCAD_CANDIDATES:
        if os.path.exists(cand):
            return cand
    raise FileNotFoundError(
        "Could not find openscad.exe. Install OpenSCAD Nightly or set COSPLAYDAD_OPENSCAD_EXE."
    )


def find_bambu_studio_exe() -> str | None:
    """Locate Bambu Studio CLI executable if installed, else None."""
    env_override = os.environ.get("COSPLAYDAD_BAMBU_EXE")
    if env_override and os.path.exists(env_override):
        return env_override

    which_bs = shutil.which("bambu-studio")
    if which_bs and os.path.exists(which_bs):
        return which_bs

    for cand in BAMBU_STUDIO_CANDIDATES:
        if os.path.exists(cand):
            return cand
    return None
