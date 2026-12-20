#!/usr/bin/env python3
"""
V7 Irish Celtic & Repeating Woven Bracers — Checkpoint 1 (Rounds R01 -> R03)
============================================================================
Compiles and renders Rounds `R01`, `R02`, and `R03` across all Top 3 Winners (`9` watertight STLs):
  - `R01` (Chassis, Pointed Crests & Stepped V-Ribs):
      Locks each Winner's distinct `184-deg` horseshoe silhouette (`W1` Gothic Lancet Arch + 3 V-ribs;
      `W2` 115-deg Shield-Gable + 3 Peaked Clamping Straps; `W3` 4 Physically Stepped Shingled V-Lames),
      smooth `180-deg` forearm bore, and 4 hidden `1-inch` rear strap slots.
  - `R02` (First-Order Repeating Darboux Weaves & Linked Triquetra Chains):
      Introduces plain `beveled_bar` Darboux over-under woven strap lattices (`W1` upper diamond plait +
      diagonal 3-strand V-channel plaits; `W2` full-field `±43°` 1-over-1 basket plait; `W3` hero Crown
      Triquetra + 15 V-lame Triquetras).
  - `R03` (Chased Multi-Groove Irish Metalwork Ribbons & Border Turnarounds):
      Upgrades ribbons to `double_grooved` 3-cord rails (`W1`/`W2`) & `single_chased_channel` twin-ridge
      straps (`W3`) + spiral volute bights (`W1`), vertical 3-plait side-border braids (`W2`), and
      ringed shoulder/finial Triquetras (`W3`)!
"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import v7_celtic_woven_10round_forge as vf7


def main() -> None:
    lab_dir = vf7.get_v7_celtic_lab_dir()
    metrics: list[dict] = []

    round_specs = [
        (
            "R01",
            "Chassis, Pointed Crests & Structural V-Ribs / Stepped Lames (No Weave Baseline)",
            dict(
                enable_weaves=False,
                ribbon_profile="beveled_bar",
                weave_pitch_mm=11.0,
                strap_w_mm=5.2,
                strap_thk_mm=2.3,
                weave_z_amp=1.25,
                rib_proud_mm=10.4,
                bay_floor_mm=3.90,
                with_border_bights=False,
                with_goldsmith_bosses=False,
                with_chased_backing=False,
                shell_edge_len=0.70,
            ),
        ),
        (
            "R02",
            "First-Order Repeating Darboux Over-Under Weaves (Beveled Bar Straps)",
            dict(
                enable_weaves=True,
                ribbon_profile="beveled_bar",
                weave_pitch_mm=11.2,
                strap_w_mm=5.2,
                strap_thk_mm=2.3,
                weave_z_amp=1.30,
                rib_proud_mm=10.6,
                bay_floor_mm=3.85,
                with_border_bights=False,
                with_goldsmith_bosses=False,
                with_chased_backing=False,
                shell_edge_len=0.68,
            ),
        ),
        (
            "R03",
            "Chased 3-Cord & Twin-Ridge Irish Metalwork Ribbons + Spiral Volutes & Side Braids",
            dict(
                enable_weaves=True,
                ribbon_profile="double_grooved",
                weave_pitch_mm=10.8,
                strap_w_mm=5.4,
                strap_thk_mm=2.5,
                weave_z_amp=1.45,
                rib_proud_mm=10.8,
                bay_floor_mm=3.80,
                with_border_bights=True,
                with_goldsmith_bosses=False,
                with_chased_backing=False,
                shell_edge_len=0.66,
            ),
        ),
    ]

    for rcode, hyp, kw in round_specs:
        print(f"\n==================== [{rcode}] {hyp} ====================", flush=True)
        for wid in ("W1", "W2", "W3"):
            ec_default = (wid == "W1")
            cfg = vf7.CelticRoundConfig(round_code=rcode, hypothesis=hyp, embercore_mode=ec_default, **kw)
            metrics.append(vf7.compile_v7_celtic_bracer(wid, cfg))

    out_json = lab_dir / "v7_celtic_rounds_r01_r03_metrics.json"
    out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"\n[Saved R01..R03 Telemetry] -> {out_json}", flush=True)

    # Render R03 full Concept-vs-STL comparison + 4-View + Weave Macro for Checkpoint 1 Visual Audit!
    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "render_v7_celtic_10round_lab.py"), "--rounds", "R03"],
        check=True,
    )


if __name__ == "__main__":
    main()
