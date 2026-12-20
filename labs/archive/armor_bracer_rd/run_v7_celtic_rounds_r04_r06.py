#!/usr/bin/env python3
"""
V7 Irish Celtic & Repeating Woven Bracers — Checkpoint 2 (Rounds R04 -> R06)
============================================================================
Two-stage closed-loop builder & renderer:
  - `--stage r04_r05`:
      * `R04`: Folds all Checkpoint-1 visual audit fixes into `W1` (deleted center spine pole, filled
        45mm bottom cathedral spandrel void, airy scrolled Celtic S-knot + central Ringed Triquetra
        bays), `W2` (8.8mm wide flat-faceted steel V-chevron clamping straps +3.4mm proud over weave,
        double-ringed wrist collar), and `W3` (100% dropout-proof 3-arc giant 44mm Hero Crown Ringed
        Triquetra, +26mm Gothic escutcheon peak, true telescoping outer V-lame steps, interlocking
        eternity link-rings, smooth recessed wrist collar).
      * `R05`: Adds Insular Irish **secondary goldsmith metalwork** (beaded spiral cabochon bosses at
        V-chevron apices & rail junctions, deeper `Δz = ±1.60 mm` over-under shadow tunnels, and
        refined 3-cord / single-chased ribbon edge crispness) -> renders `R05` for Art Director Audit #2!
  - `--stage r06`:
      * `R06`: Applies mid-course millimeter occlusion, knot-overlap, and silhouette adjustments from Audit #2!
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
    ap.add_argument("--stage", choices=["r04_r05", "r06"], default="r04_r05")
    ap.add_argument("--w1-pitch", type=float, default=10.6)
    ap.add_argument("--w2-pitch", type=float, default=10.8)
    ap.add_argument("--w3-crown-scale", type=float, default=1.0)
    args = ap.parse_args()

    lab_dir = vf7.get_v7_celtic_lab_dir()
    out_json = lab_dir / "v7_celtic_rounds_r04_r06_metrics.json"
    metrics: list[dict] = json.loads(out_json.read_text(encoding="utf-8")) if out_json.is_file() else []

    if args.stage == "r04_r05":
        stages = [
            (
                "R04",
                "Post-R03 Structural Rescue: 3-Arc Dropout-Proof Triquetras, Pole-Free Cathedral S-Scrolls & Flat-Steel V-Clamps",
                dict(
                    enable_weaves=True,
                    ribbon_profile="double_grooved",
                    weave_pitch_mm=10.8,
                    strap_w_mm=5.3,
                    strap_thk_mm=2.5,
                    weave_z_amp=1.50,
                    rib_proud_mm=11.0,
                    bay_floor_mm=3.75,
                    with_border_bights=True,
                    with_goldsmith_bosses=False,
                    with_chased_backing=False,
                    shell_edge_len=0.64,
                ),
            ),
            (
                "R05",
                "Insular Irish Goldsmith Cabochon Bosses, Beaded Bezels & Deep ±1.62mm Over-Under Shadow Tunnels",
                dict(
                    enable_weaves=True,
                    ribbon_profile="double_grooved",
                    weave_pitch_mm=10.6,
                    strap_w_mm=5.3,
                    strap_thk_mm=2.55,
                    weave_z_amp=1.62,
                    rib_proud_mm=11.2,
                    bay_floor_mm=3.70,
                    with_border_bights=True,
                    with_goldsmith_bosses=True,
                    with_chased_backing=False,
                    shell_edge_len=0.62,
                ),
            ),
        ]
        for rcode, hyp, kw in stages:
            print(f"\n==================== [{rcode}] {hyp} ====================", flush=True)
            metrics = [m for m in metrics if m["round"] != rcode]
            for wid in ("W1", "W2", "W3"):
                cfg = vf7.CelticRoundConfig(round_code=rcode, hypothesis=hyp, embercore_mode=(wid == "W1"), **kw)
                metrics.append(vf7.compile_v7_celtic_bracer(wid, cfg))

        out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "render_v7_celtic_10round_lab.py"), "--rounds", "R05"],
            check=True,
        )

    elif args.stage == "r06":
        hyp = "Post-R05 Art Director Occlusion, Pitch & Frame-Hierarchy Calibration"
        print(f"\n==================== [R06] {hyp} ====================", flush=True)
        metrics = [m for m in metrics if m["round"] != "R06"]
        for wid in ("W1", "W2", "W3"):
            pitch_w = args.w1_pitch if wid == "W1" else args.w2_pitch
            cfg = vf7.CelticRoundConfig(
                round_code="R06",
                hypothesis=hyp,
                embercore_mode=(wid == "W1"),
                enable_weaves=True,
                ribbon_profile="double_grooved",
                weave_pitch_mm=pitch_w,
                strap_w_mm=5.35,
                strap_thk_mm=2.55,
                weave_z_amp=1.65,
                rib_proud_mm=11.3,
                bay_floor_mm=3.70,
                with_border_bights=True,
                with_goldsmith_bosses=True,
                with_chased_backing=False,
                crown_scale=args.w3_crown_scale,
                shell_edge_len=0.60,
            )
            metrics.append(vf7.compile_v7_celtic_bracer(wid, cfg))

        out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "render_v7_celtic_10round_lab.py"), "--rounds", "R06"],
            check=True,
        )


if __name__ == "__main__":
    main()
