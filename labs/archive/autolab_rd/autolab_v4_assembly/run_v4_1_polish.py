#!/usr/bin/env python3
"""Run V4.1 Lantern + S2 honest macro re-audit & render pass."""
from __future__ import annotations

import json
import pathlib
import shutil
import sys

_LAB_DIR = pathlib.Path(__file__).resolve().parent
_ROOT = _LAB_DIR.parents[2]
for _p in (_ROOT, _LAB_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import assembly_render as ar
import build_embercore_lantern as bl
from cosplaydad.cad import plate_audit
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_drive_root


def main() -> None:
    drive = find_drive_root()
    v3_w = drive / "06_Parametric_Suites" / "10_AutoLab_V3_Museum_9Plus" / "01_Weapons"
    out_root = drive / "06_Parametric_Suites" / "15_AutoLab_V4_Print_Assembly"
    lt_dir = out_root / "03_EmberCore_Arcane_Lantern"
    s2_dir = out_root / "02_S2_Dwarven_Runic_Greatsword"

    m_lt = bl.build_lantern_kit(render_plate_audit=False)
    m_s2 = json.loads((s2_dir / "assembly_manifest.json").read_text(encoding="utf-8"))

    with acquire_blender_gpu_lock():
        rep = plate_audit.audit_3mf(pathlib.Path(m_lt["tmf_path"]), out_dir=lt_dir, allow_pip=False, render_3d=True)
    m_lt["plate_audit"] = rep
    (lt_dir / "assembly_manifest.json").write_text(json.dumps(m_lt, indent=2), encoding="utf-8")
    if not rep["passed"]:
        raise RuntimeError(f"Lantern audit failed: {rep['failures']}")

    r_lt = ar.render_kit_visual_suite(
        lt_dir, m_lt, monolithic_stl=None,
        exploded_cam=(-28.0, 16.0, 68.0),
        mark_focus=("EC_Lantern_Base_Plinth", (0.0, 0.0, 0.0), "-z"),
        samples=36, seed=303,
    )
    r_s2 = ar.render_kit_visual_suite(
        s2_dir, m_s2,
        monolithic_stl=v3_w / "S2_Dwarven_Runic_Greatsword" / "V3_R3" / "S2_Dwarven_Runic_Greatsword_V3_R3.stl",
        seam_macros=[((0.0, 0.0, 0.33), 0.28, -10.0, 6.0, 95.0), ((0.0, 0.0, 0.664), 0.22, -12.0, 4.0, 95.0)],
        exploded_cam=(-22.0, 9.0, 66.0),
        mark_focus=("S2_P6_Ricasso_MGable", (0.0, 0.0, 502.5), "+z"),
        samples=36, seed=204,
    )
    sum_p = out_root / "renders_summary.json"
    summ = json.loads(sum_p.read_text(encoding="utf-8"))
    summ["Lantern"] = r_lt
    summ["S2"] = r_s2
    sum_p.write_text(json.dumps(summ, indent=2), encoding="utf-8")

    art = pathlib.Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\dbc92fcf-06af-472c-af82-b93dc1e86657")
    for src_s in [r_lt["exploded"], r_lt["lantern_hero"], r_lt["lantern_cutaway"], rep["visual_audit_sheet"], r_s2["blind_seam_sheet"]]:
        if src_s:
            sp = pathlib.Path(src_s)
            shutil.copy2(sp, art / sp.name)
    print("V4.1 UPGRADE COMPLETE -> 0 FAILURES | S2 key:", r_s2["blind_seam_key"])


if __name__ == "__main__":
    main()
