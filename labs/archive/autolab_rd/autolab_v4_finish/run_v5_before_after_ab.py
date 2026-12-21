#!/usr/bin/env python3
"""
AutoLab V5 — Monochrome Before-vs-After Blind Shuffled A/B Generator (`run_v5_before_after_ab.py`)
==================================================================================================
Renders `raw` (pre-selective_finish) vs `finished` (V5 selective_finish.py) STLs using the EXACT
SAME monochrome 4-panel Cycles audit shader (`samples=44`, ZERO Zone-PBR color advantage!) and
composes blind shuffled `OPTION A` vs `OPTION B` sheets for unbiased Flash + Senior Pro judging!
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT, Path(__file__).resolve().parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplaydad.config import find_drive_root
from v4_judge_helpers import compose_v4_macro_blind_ab
from v4_render import render_v4_batch


def main() -> None:
    drive = find_drive_root()
    v2_d = drive / "06_Parametric_Suites/09_AutoLab_V2_LEGO_Foundry"
    v4_d = drive / "06_Parametric_Suites/12_AutoLab_V4_Finish_9Plus"
    v5_d = v4_d / "06_V5_9Plus_Sculpt"
    ab_d = v5_d / "Blind_AB_Before_After"
    ab_d.mkdir(parents=True, exist_ok=True)

    pairs = [
        (
            "V1_Viking_Seax_Dagger",
            "V5_R15",
            v4_d / "00_Concepts/V1_Viking_Seax_Dagger.jpg",
            (0.12, 0.72),
            515,
        ),
        (
            "S2_Dwarven_Runic_Greatsword",
            "V5_R15",
            v2_d / "00_Concepts/S2_Dwarven_Runic_Greatsword.jpg",
            (0.04, 0.50),
            525,
        ),
    ]

    jobs = []
    meta = []
    for aid, tag, cp, mz, seed in pairs:
        wdir = v5_d / aid / tag
        raw_stl = wdir / f"{aid}_{tag}_raw.stl"
        fin_audit = wdir / f"{aid}_{tag}_Mono_Audit4P.png"
        raw_audit = ab_d / f"{aid}_{tag}_RAW_Mono_Audit4P.png"
        jobs.append({
            "stl": str(raw_stl),
            "out": str(raw_audit),
            "mode": "audit4",
            "macro_z_frac": mz,
            "width": 2160,
            "height": 860,
            "samples": 44,
        })
        meta.append((aid, tag, cp, raw_audit, fin_audit, seed))

    t0 = time.perf_counter()
    print(f"[Cycles OPTIX] Rendering {len(jobs)} RAW monochrome 4-panel audits (samples=44)...")
    render_v4_batch(jobs, samples=44)
    print(f"[Cycles OPTIX] Done in {time.perf_counter()-t0:.1f}s")

    results = {}
    for aid, tag, cp, raw_audit, fin_audit, seed in meta:
        sheet = ab_d / f"{aid}_{tag}_Blind_AB_Macro.jpg"
        key_p = ab_d / f"{aid}_{tag}_Blind_AB_Key.json"
        key = compose_v4_macro_blind_ab(raw_audit, fin_audit, cp, sheet, seed=seed, key_out_path=key_p)
        results[aid] = key
        print(f"  [BLIND A/B {aid}] sheet={sheet.name} | mapping={key['options']}")

    (ab_d / "blind_ab_manifest.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("[DONE] V5 Monochrome Before-vs-After Blind A/B sheets ready!")


if __name__ == "__main__":
    main()
