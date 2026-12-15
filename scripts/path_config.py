#!/usr/bin/env python3
"""
Portable Path Resolver for @cosplaydad3d (Desktop & Laptop Compatible)
======================================================================
Automatically finds:
- `DRIVE_ROOT` (`!cosplaydad3d` on Google Drive across any drive letter C:..Z: or ~/Google Drive)
- `WORKSPACE_ROOT` (the folder containing this repo's `scripts/` directory)
- `DP_PROJECT_ROOT` (`DP` / `Duoprompt` repo for Firebase Hosting deployment)
"""

from __future__ import annotations

import os
import string
import subprocess
import time
from pathlib import Path


def find_workspace_root() -> Path:
    """Return the root of the CosplayDad3D codebase (parent of `scripts/`)."""
    return Path(__file__).resolve().parent.parent


def _scan_drive_candidates() -> Path | None:
    # Check common drive letters (G: first for speed, then C:..Z:)
    drive_letters = ["G"] + [c for c in string.ascii_uppercase if c != "G"]
    for letter in drive_letters:
        for sub in ("My Drive\\!cosplaydad3d", "!cosplaydad3d", "Google Drive\\!cosplaydad3d"):
            cand = Path(f"{letter}:\\{sub}")
            try:
                if cand.exists():
                    return cand
            except OSError:
                continue

    # Check under %USERPROFILE%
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
        # Fail safe: if tasklist itself fails, assume Drive may be running so we do NOT pop UI windows
        return True


def find_drive_root() -> Path:
    """
    Auto-detect the `!cosplaydad3d` Google Drive folder across any Windows drive letter
    (G:\\My Drive\\!cosplaydad3d, H:\\My Drive\\!cosplaydad3d, etc.) or user profile path,
    or via the COSPLAYDAD_DRIVE_ROOT environment variable.

    NEVER invokes GoogleDriveFS.exe if `!cosplaydad3d` is already detected on any mounted
    drive letter OR if GoogleDriveFS.exe is already running in tasklist (preventing
    Google Drive UI window pop-ups during heavy parallel I/O).
    """
    env_override = os.environ.get("COSPLAYDAD_DRIVE_ROOT")
    if env_override:
        p = Path(env_override)
        try:
            if p.exists():
                return p
        except OSError:
            pass

    # If running directly inside `!cosplaydad3d/00_System_Scripts_And_Repo/scripts`
    ws_root = find_workspace_root()
    if ws_root.parent.name.lower() == "!cosplaydad3d":
        return ws_root.parent

    # Fast initial scan + brief retry for transient I/O load on mounted Google Drive FS
    for attempt in range(3):
        found = _scan_drive_candidates()
        if found is not None:
            return found
        if attempt < 2:
            time.sleep(0.4)

    # CRITICAL: Never launch GoogleDriveFS.exe if it is already running (launching again pops UI to foreground!)
    if _is_gdrive_running():
        for _ in range(12):
            time.sleep(0.5)
            found = _scan_drive_candidates()
            if found is not None:
                return found
        return Path(r"G:\My Drive\!cosplaydad3d")

    # Only auto-start Google Drive for Desktop when truly not mounted AND not running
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

    # Fallback default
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
    `DRIVE_ROOT/00_Shared_Assets/Mannequins` so fresh laptop clones work seamlessly.
    """
    local_dir = find_workspace_root() / "assets" / "mannequins"
    if local_dir.is_dir() and any(local_dir.glob("*.stl")):
        return local_dir
    drive_dir = find_drive_root() / "00_Shared_Assets" / "Mannequins"
    if drive_dir.is_dir():
        return drive_dir
    return local_dir
