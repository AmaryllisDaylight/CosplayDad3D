#!/usr/bin/env python3
"""IB04 Macro Rig compatibility wrapper delegating to permanent `cosplaydad.cad.macro_audit_rig`."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from cosplaydad.cad.macro_audit_rig import (
    compose_blind_macro_ab,
    compose_macro_before_after,
    render_macro_section_suite,
)
from cosplaydad.config import find_drive_root

DEFAULT_MACRO_SHOTS: List[Dict[str, Any]] = [
    {"label": "S1. FRONT ARMOR PLATE, BOLTS, SCREWS & WELDS (~48mm FOV)", "target": [95.0, 9.0, 23.0], "az": -20.0, "el": 16.0, "dist": 135.0, "lens": 92.0, "rear_light": False},
    {"label": "S2. SHELL BREACH, BROKEN EDGES, REBAR & RUBBLE (~60mm FOV)", "target": [159.0, 9.0, 20.0], "az": -24.0, "el": 20.0, "dist": 162.0, "lens": 90.0, "rear_light": False},
    {"label": "S3. CONCRETE FORMWORK, BUTTRESS COLLAR & CHIPS (~52mm FOV)", "target": [56.0, 9.0, 25.0], "az": -42.0, "el": 18.0, "dist": 145.0, "lens": 90.0, "rear_light": False},
    {"label": "S4. REAR MANWAY HATCH, HINGES & FASTENERS (~54mm FOV)", "target": [92.0, 31.0, 23.5], "az": 158.0, "el": 16.0, "dist": 140.0, "lens": 90.0, "rear_light": True},
    {"label": "S5. REAR VALVE WHEEL, PIPE CURVE & GAUGE (~56mm FOV)", "target": [209.5, 31.0, 24.5], "az": 162.0, "el": 16.0, "dist": 146.0, "lens": 90.0, "rear_light": True},
    {"label": "S6. FIRING STEP CHECKERPLATE, GRATE & SEAM (~60mm FOV)", "target": [127.0, 44.0, 14.0], "az": 148.0, "el": 34.0, "dist": 158.0, "lens": 90.0, "rear_light": True},
]

DEFAULT_CONTEXT_SHOTS: List[Dict[str, Any]] = [
    {"label": "C1. FULL HERO 3/4 FRONT GLACIS (10.0 x 2.5 in)", "target": [127.0, 28.0, 21.0], "az": -32.0, "el": 24.0, "dist": 355.0, "lens": 58.0, "rear_light": False},
    {"label": "C2. FULL HERO 3/4 REAR BULKHEAD & FIRING STEP", "target": [127.0, 34.0, 21.0], "az": 148.0, "el": 24.0, "dist": 355.0, "lens": 58.0, "rear_light": True},
    {"label": "C3. FRONT OVERHANG HEATMAP (RED = >50 DEG)", "target": [127.0, 24.0, 20.0], "az": -24.0, "el": 8.0, "dist": 345.0, "lens": 58.0, "rear_light": False, "heatmap": True},
    {"label": "C4. REAR OVERHANG HEATMAP (RED = >50 DEG)", "target": [127.0, 36.0, 20.0], "az": 156.0, "el": 8.0, "dist": 345.0, "lens": 58.0, "rear_light": True, "heatmap": True},
]


def render_ib04_macro_suite(
    stl_path: Path,
    out_dir: Path,
    tag: str,
    banner: str,
    *,
    macro_shots: Optional[List[Dict[str, Any]]] = None,
    context_shots: Optional[List[Dict[str, Any]]] = None,
    samples: int = 38,
) -> Dict[str, Path]:
    return render_macro_section_suite(
        stl_path,
        out_dir,
        tag,
        banner=banner,
        macro_shots=macro_shots or DEFAULT_MACRO_SHOTS,
        context_shots=context_shots or DEFAULT_CONTEXT_SHOTS,
        samples=samples,
    )


__all__ = [
    "DEFAULT_MACRO_SHOTS",
    "DEFAULT_CONTEXT_SHOTS",
    "render_ib04_macro_suite",
    "compose_blind_macro_ab",
    "compose_macro_before_after",
]

if __name__ == "__main__":
    drive = find_drive_root()
    base = drive / "Grim Dark" / "20_IronBastion_Tournament_Sector_Suite" / "04_AutoLab_Builds" / "IB04_Armored_Linear_Defense_Wall"
    stl = Path(sys.argv[1]) if len(sys.argv) > 1 else (base / "IB04_c7" / "IB04_c7_Assembled_Showcase.stl")
    tag = sys.argv[2] if len(sys.argv) > 2 else "IB04_macro_check"
    res = render_ib04_macro_suite(stl, base / tag, tag, "Permanent macro_audit_rig check")
    print(json.dumps({k: str(v) for k, v in res.items()}, indent=2))
