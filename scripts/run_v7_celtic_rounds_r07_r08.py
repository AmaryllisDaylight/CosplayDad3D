#!/usr/bin/env python3
"""
V7 Irish Celtic & Repeating Woven Bracers — Checkpoint 3 Sweetspot Ceiling Test (Rounds R07 -> R08)
===================================================================================================
Maps the **Weave Frequency vs. Negative-Space Readability Sweetspot Curve** across all Top 3 Winners:
  - `R07` (`Chased Insular Backing Floor & Precision Inner Frame Bevels`):
      Adds micro-hammered/chased dark-iron backing floor texture (`embercore_mode=False`) and crisp
      inner rib bevels while keeping optimal ribbon width & shadow-pocket negative space.
  - `R08` (`+38%` High-Frequency Weave Density Overdrive Stress-Test):
      Intentionally compresses weave pitch (`0.68x–0.72x`), converts `W2` to tighter `2x2` twill straps,
      packs `7` smaller Triquetras per `W3` V-lame (instead of `5`), and increases `W1` S-scroll frequency
      by `+50%` so our Art Director visual audit can pinpoint **where repeating weave complexity peaks vs.
      where tight strand crowding chokes out the dark over-under shadow pockets**!
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import v7_celtic_woven_10round_forge as vf7


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--w1-pitch", type=float, default=10.6)
    ap.add_argument("--w2-pitch", type=float, default=10.8)
    ap.add_argument("--w3-crown-scale", type=float, default=1.0)
    args = ap.parse_args()

    lab_dir = vf7.get_v7_celtic_lab_dir()
    metrics: list[dict] = []

    # ROUND 07: Chased Insular Metalwork Backing & Optimal Negative-Space Pocket Depth
    hyp7 = "Chased Insular Hammered Backing Floor & High-Contrast Over-Under Shadow Tunnels"
    print(f"\n==================== [R07] {hyp7} ====================", flush=True)
    for wid in ("W1", "W2", "W3"):
        pitch_w = args.w1_pitch if wid == "W1" else args.w2_pitch
        cfg7 = vf7.CelticRoundConfig(
            round_code="R07",
            hypothesis=hyp7,
            embercore_mode=(wid == "W1"),
            enable_weaves=True,
            ribbon_profile="double_grooved",
            weave_pitch_mm=pitch_w,
            strap_w_mm=5.4,
            strap_thk_mm=2.58,
            weave_z_amp=1.68,
            rib_proud_mm=11.35,
            bay_floor_mm=3.68,
            with_border_bights=True,
            with_goldsmith_bosses=True,
            with_chased_backing=True,
            overdrive_density=False,
            crown_scale=args.w3_crown_scale,
            shell_edge_len=0.58,
        )
        metrics.append(vf7.compile_v7_celtic_bracer(wid, cfg7))

    # ROUND 08: +38% High-Frequency Weave Density Overdrive Ceiling Test!
    hyp8 = "+38% High-Frequency Weave Density Overdrive Stress-Test (Testing Shadow-Pocket Saturation Limit)"
    print(f"\n==================== [R08] {hyp8} ====================", flush=True)
    for wid in ("W1", "W2", "W3"):
        pitch_w = args.w1_pitch if wid == "W1" else args.w2_pitch
        cfg8 = vf7.CelticRoundConfig(
            round_code="R08",
            hypothesis=hyp8,
            embercore_mode=(wid == "W1"),
            enable_weaves=True,
            ribbon_profile="double_grooved",
            weave_pitch_mm=pitch_w,
            strap_w_mm=5.4,
            strap_thk_mm=2.58,
            weave_z_amp=1.68,
            rib_proud_mm=11.35,
            bay_floor_mm=3.68,
            with_border_bights=True,
            with_goldsmith_bosses=True,
            with_chased_backing=True,
            overdrive_density=True,
            crown_scale=args.w3_crown_scale,
            shell_edge_len=0.58,
        )
        metrics.append(vf7.compile_v7_celtic_bracer(wid, cfg8))

    out_json = lab_dir / "v7_celtic_rounds_r07_r08_metrics.json"
    out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "render_v7_celtic_10round_lab.py"), "--rounds", "R07", "R08"],
        check=True,
    )


if __name__ == "__main__":
    main()
