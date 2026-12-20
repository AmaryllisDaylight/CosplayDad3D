#!/usr/bin/env python3
"""Runner for V8 Silhouette & Structural Subunit Lab — Batch 1 (Rounds R01, R02, R03)."""

from pathlib import Path
import subprocess
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import v8_silhouette_subunits_forge as v8


def main() -> None:
    rounds = {
        "R01": {
            wid: v8.V8SubunitConfig(
                round_code="R01",
                hypothesis="Pure 3D non-planar silhouette & radial wing/pike flare (zero surface ridges) — verifying non-flat wrist/elbow boundaries.",
                enable_spine_and_facets=False,
                enable_rim_molding=False,
                enable_ribs_and_fullers=False,
                enable_bosses_and_rivets=False,
                enable_secondary_steps=False,
                wing_flare_mm=13.5,
            )
            for wid in ("W1", "W2", "W3")
        },
        "R02": {
            wid: v8.V8SubunitConfig(
                round_code="R02",
                hypothesis="Add Subunit A (continuous 3D perimeter rim molding) + Subunit B/E (dihedral spine keel & W2 5 shingled lame risers).",
                enable_spine_and_facets=True,
                enable_rim_molding=True,
                enable_ribs_and_fullers=False,
                enable_bosses_and_rivets=False,
                enable_secondary_steps=False,
                wing_flare_mm=14.5,
                spine_height_mm=4.4,
                lame_step_mm=3.8,
            )
            for wid in ("W1", "W2", "W3")
        },
        "R03": {
            wid: v8.V8SubunitConfig(
                round_code="R03",
                hypothesis="Add Subunit C (sunken concave fullers) + Subunit D (parabolic deflection ribs, ogee lame moldings, trident framing ribs).",
                enable_spine_and_facets=True,
                enable_rim_molding=True,
                enable_ribs_and_fullers=True,
                enable_bosses_and_rivets=False,
                enable_secondary_steps=False,
                wing_flare_mm=15.5,
                spine_height_mm=4.8,
                fuller_depth_mm=1.85,
                lame_step_mm=4.1,
            )
            for wid in ("W1", "W2", "W3")
        },
    }

    recs = v8.run_round_configs(rounds)
    bad = [r for r in recs if not r["ok"]]
    if bad:
        raise RuntimeError(f"QA failures in R01..R03: {bad}")

    lab_dir = v8.get_v8_lab_dir()
    subprocess.run(
        [
            sys.executable,
            str(SCRIPT_DIR / "render_v8_silhouette_10round_lab.py"),
            "--lab-dir",
            str(lab_dir),
            "--rounds",
            "R01",
            "R02",
            "R03",
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
