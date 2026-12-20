#!/usr/bin/env python3
"""
V7 Irish Celtic & Repeating Woven Bracers — Checkpoint 4 Sweetspot Convergence & R10 Masters
============================================================================================
  - `--stage r09`: Converges onto the optimal strand-width-to-pitch golden ratio (`w / pitch ~ 0.52`),
    pruning `R08` overdrive crowding while maximizing over-under tunnel shadow contrast (`Δz = ±1.72 mm`).
  - `--stage r10`: Applies final post-`R09` 1-mm micro-polish across all Top 3 Winners (`R10` default
    masters PLUS their complementary `embercore_mode` switch twins -> `6` final `R10` STLs!) and renders
    all `R10` Concept-vs-Clay sheets, 10-Round Evolution Grids (`W1`, `W2`, `W3`), and the Top-3 Master
    Switch & Forearm-Fit Showdown!
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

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
    ap.add_argument("--stage", choices=["r09", "r10"], default="r09")
    ap.add_argument("--w1-pitch", type=float, default=10.8)
    ap.add_argument("--w2-pitch", type=float, default=11.0)
    ap.add_argument("--w1-strap-w", type=float, default=5.4)
    ap.add_argument("--w2-strap-w", type=float, default=5.5)
    ap.add_argument("--w3-crown-scale", type=float, default=1.0)
    ap.add_argument("--w2-mode", choices=["1x1_plait", "2x2_twill"], default="1x1_plait")
    args = ap.parse_args()

    lab_dir = vf7.get_v7_celtic_lab_dir()
    out_json = lab_dir / "v7_celtic_rounds_r09_r10_metrics.json"
    metrics: list[dict] = json.loads(out_json.read_text(encoding="utf-8")) if out_json.is_file() else []

    if args.stage == "r09":
        hyp9 = "Sweetspot Convergence: Golden 0.52 Strap-to-Pitch Ratio, Pruned Overdrive Crowding & ±1.72mm Shadow Tunnels"
        print(f"\n==================== [R09] {hyp9} ====================", flush=True)
        metrics = [m for m in metrics if m["round"] != "R09"]
        for wid in ("W1", "W2", "W3"):
            pw = args.w1_pitch if wid == "W1" else args.w2_pitch
            sw = args.w1_strap_w if wid == "W1" else args.w2_strap_w
            cfg9 = vf7.CelticRoundConfig(
                round_code="R09",
                hypothesis=hyp9,
                embercore_mode=(wid == "W1"),
                enable_weaves=True,
                ribbon_profile="double_grooved",
                weave_pitch_mm=pw,
                strap_w_mm=sw,
                strap_thk_mm=2.62,
                weave_z_amp=1.72,
                rib_proud_mm=11.45,
                bay_floor_mm=3.65,
                with_border_bights=True,
                with_goldsmith_bosses=True,
                with_chased_backing=True,
                overdrive_density=False,
                crown_scale=args.w3_crown_scale,
                w2_weave_mode=args.w2_mode,
                shell_edge_len=0.56,
            )
            metrics.append(vf7.compile_v7_celtic_bracer(wid, cfg9))

        out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "render_v7_celtic_10round_lab.py"), "--rounds", "R09"],
            check=True,
        )

    elif args.stage == "r10":
        hyp10 = "R10 Sweetspot Master + Bidirectional embercore_mode Switch Twins (0.54mm Master Shell)"
        print(f"\n==================== [R10] {hyp10} ====================", flush=True)
        metrics = [m for m in metrics if not str(m["round"]).startswith("R10")]
        for wid in ("W1", "W2", "W3"):
            pw = args.w1_pitch if wid == "W1" else args.w2_pitch
            sw = args.w1_strap_w if wid == "W1" else args.w2_strap_w
            def_ec = (wid == "W1")
            # 1) Compile Primary Default Mode R10 Master
            cfg10 = vf7.CelticRoundConfig(
                round_code="R10",
                hypothesis=hyp10,
                embercore_mode=def_ec,
                enable_weaves=True,
                ribbon_profile="double_grooved",
                weave_pitch_mm=pw,
                strap_w_mm=sw,
                strap_thk_mm=2.65,
                weave_z_amp=1.74,
                rib_proud_mm=11.50,
                bay_floor_mm=3.65,
                with_border_bights=True,
                with_goldsmith_bosses=True,
                with_chased_backing=True,
                overdrive_density=False,
                crown_scale=args.w3_crown_scale,
                w2_weave_mode=args.w2_mode,
                shell_edge_len=0.55,
            )
            metrics.append(vf7.compile_v7_celtic_bracer(wid, cfg10))

            # 2) Compile Complementary Master-Switch Twin (`Solid` for W1, `EmberCore` for W2 & W3!)
            cfg10_twin = vf7.CelticRoundConfig(
                round_code="R10",
                hypothesis=hyp10 + " [Complementary Master Switch Twin]",
                embercore_mode=(not def_ec),
                enable_weaves=True,
                ribbon_profile="double_grooved",
                weave_pitch_mm=pw,
                strap_w_mm=sw,
                strap_thk_mm=2.65,
                weave_z_amp=1.74,
                rib_proud_mm=11.50,
                bay_floor_mm=3.65,
                with_border_bights=True,
                with_goldsmith_bosses=True,
                with_chased_backing=True,
                overdrive_density=False,
                crown_scale=args.w3_crown_scale,
                w2_weave_mode=args.w2_mode,
                shell_edge_len=0.58,
            )
            m_tw = vf7.compile_v7_celtic_bracer(wid, cfg10_twin)
            m_tw["round"] = "R10_SwitchTwin"
            metrics.append(m_tw)

        out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        # Also render R01, R02, R04, R06 if not yet rendered? Evolution grid renders directly from the STL files!
        subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "render_v7_celtic_10round_lab.py"), "--rounds", "R10", "--evolution-grids"],
            check=True,
        )


if __name__ == "__main__":
    main()
