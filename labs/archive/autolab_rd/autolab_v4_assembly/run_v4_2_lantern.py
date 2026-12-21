#!/usr/bin/env python3
"""AutoLab V4.2 — EmberCore Lantern Museum 9.0+ Build, Audit & Render Runner."""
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
    out_root = drive / "06_Parametric_Suites" / "15_AutoLab_V4_Print_Assembly"
    lt_dir = out_root / "03_EmberCore_Arcane_Lantern"

    m_lt = bl.build_lantern_kit(render_plate_audit=False)
    with acquire_blender_gpu_lock():
        rep = plate_audit.audit_3mf(pathlib.Path(m_lt["tmf_path"]), out_dir=lt_dir, allow_pip=False, render_3d=True)
    m_lt["plate_audit"] = rep
    (lt_dir / "assembly_manifest.json").write_text(json.dumps(m_lt, indent=2), encoding="utf-8")
    if not rep["passed"]:
        raise RuntimeError(f"Lantern V4.2 audit failed: {rep['failures']}")

    r_lt = ar.render_kit_visual_suite(
        lt_dir, m_lt, monolithic_stl=None,
        exploded_cam=(-34.0, 15.0, 70.0),
        mark_focus=("EC_Lantern_Base_Plinth", (0.0, 0.0, 0.0), "-z"),
        samples=38, seed=405,
    )
    sum_p = out_root / "renders_summary.json"
    summ = json.loads(sum_p.read_text(encoding="utf-8"))
    summ["Lantern"] = r_lt
    sum_p.write_text(json.dumps(summ, indent=2), encoding="utf-8")

    art = pathlib.Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\dbc92fcf-06af-472c-af82-b93dc1e86657")
    for src_s in [r_lt["exploded"], r_lt["lantern_hero"], r_lt["lantern_cutaway"], r_lt["mark_closeup"], r_lt.get("plate_audit_full"), rep["visual_audit_sheet"]]:
        if src_s:
            sp = pathlib.Path(src_s)
            shutil.copy2(sp, art / sp.name)
    print("V6.2 LANTERN COMPLETE -> 0 FAILURES | parts:", len(m_lt["plate_parts"]), "| plates:", len(m_lt["plate_stats"]))


if __name__ == "__main__":
    main()
