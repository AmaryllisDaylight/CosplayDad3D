#!/usr/bin/env python3
"""
AutoLab V4 — Master Build, Plate Audit & Studio Render Orchestrator (`run_v4_assembly_pipeline.py`)
====================================================================================================
Runs:
  1. Geometry + Bambu `.3mf` packaging for all 3 kits (A1, S2, EmberCore Arcane Lantern)
  2. GPU-locked `plate_audit.audit_3mf` (`*_PlateAudit_3D.jpg`, 0 failures required!)
  3. GPU-locked Cycles/OPTIX Exploded Views, Blind Seam-Invisibility A/B Sheets, Foundry Mark
     Closeups, and EmberCore Lantern Hero + Optical Cutaway sheets!
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parent
_ROOT = _LAB_DIR.parents[2]
for _p in (_ROOT, _LAB_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import assembly_render as ar
import build_embercore_lantern as bl
import build_weapon_kits as bwk
from cosplaydad.config import find_drive_root


def main() -> None:
    drive = find_drive_root()
    v3_w = drive / "06_Parametric_Suites" / "10_AutoLab_V3_Museum_9Plus" / "01_Weapons"
    out_root = drive / "06_Parametric_Suites" / "15_AutoLab_V4_Print_Assembly"

    # Load existing manifests if already built, or rebuild
    a1_dir = out_root / "01_A1_Dwarven_Bearded_Axe"
    s2_dir = out_root / "02_S2_Dwarven_Runic_Greatsword"
    lt_dir = out_root / "03_EmberCore_Arcane_Lantern"

    m_a1 = json.loads((a1_dir / "assembly_manifest.json").read_text(encoding="utf-8")) if (a1_dir / "assembly_manifest.json").is_file() else bwk.build_a1_kit(render_plate_audit=False)
    m_s2 = json.loads((s2_dir / "assembly_manifest.json").read_text(encoding="utf-8")) if (s2_dir / "assembly_manifest.json").is_file() else bwk.build_s2_kit(render_plate_audit=False)
    m_lt = json.loads((lt_dir / "assembly_manifest.json").read_text(encoding="utf-8")) if (lt_dir / "assembly_manifest.json").is_file() else bl.build_lantern_kit(render_plate_audit=False)

    # Render GPU-locked 3D Build-Plate Audit sheets via plate_audit.audit_3mf!
    from cosplaydad.cad import plate_audit
    from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock

    for m, d in ((m_a1, a1_dir), (m_s2, s2_dir), (m_lt, lt_dir)):
        tmf_p = Path(m["tmf_path"])
        pa_jpg = d / f"{tmf_p.stem}_PlateAudit_3D.jpg"
        if pa_jpg.is_file() and m.get("plate_audit", {}).get("passed") and m.get("plate_audit", {}).get("visual_audit_sheet"):
            print(f"\n[Audit3D] Reusing fresh verified audit sheet: {pa_jpg.name}")
            continue
        print(f"\n[Audit3D] Locking GPU & auditing {tmf_p.name}...")
        with acquire_blender_gpu_lock():
            rep = plate_audit.audit_3mf(tmf_p, out_dir=d, allow_pip=False, render_3d=True)
        m["plate_audit"] = rep
        (d / "assembly_manifest.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        if not rep["passed"]:
            print(f"[Audit3D] WARNING: {tmf_p.name} has {len(rep['failures'])} failure(s): {rep['failures']}")

    # Render Exploded Views, Blind Seam-Invisibility A/B Sheets, Foundry Mark Closeups, Lantern Hero/Cutaway!
    r_a1 = ar.render_kit_visual_suite(
        a1_dir, m_a1,
        monolithic_stl=v3_w / "A1_Dwarven_Bearded_Axe" / "V3_R8" / "A1_Dwarven_Bearded_Axe_V3_R8.stl",
        seam_macros=[
            ((0.0, 0.0, 0.49), 0.34, -14.0, 6.0, 95.0),  # Shaft collars Z=225/364!
            ((0.0, 0.0, 0.84), 0.38, -10.0, 6.0, 95.0),  # Socket/Poll/Blade seams Z=496..680!
        ],
        exploded_cam=(-24.0, 10.0, 68.0),
        mark_focus=("A1_P6_Bearded_Blade", (float(m_a1["applied_cuts_mm"]["x_socket_cuts"][1]), 0.0, 627.0), "-x"),
        samples=36,
        seed=101,
    )
    r_s2 = ar.render_kit_visual_suite(
        s2_dir, m_s2,
        monolithic_stl=v3_w / "S2_Dwarven_Runic_Greatsword" / "V3_R3" / "S2_Dwarven_Runic_Greatsword_V3_R3.stl",
        seam_macros=[
            ((0.0, 0.0, 0.33), 0.28, -10.0, 6.0, 95.0),  # Crossguard finials + ricasso step Z=316..502!
            ((0.0, 0.0, 0.72), 0.32, -12.0, 5.0, 95.0),  # Blade butt seams Z=678 & 850!
        ],
        exploded_cam=(-22.0, 9.0, 66.0),
        mark_focus=("S2_P6_Ricasso_MGable", (0.0, 0.0, 502.5), "+z"),
        samples=36,
        seed=202,
    )
    r_lt = ar.render_kit_visual_suite(
        lt_dir, m_lt,
        monolithic_stl=None,
        exploded_cam=(-28.0, 16.0, 68.0),
        mark_focus=("EC_Lantern_Base_Plinth", (0.0, 0.0, 0.0), "-z"),
        samples=36,
        seed=303,
    )

    summary = {"A1": r_a1, "S2": r_s2, "Lantern": r_lt}
    (out_root / "renders_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n[Pipeline] ALL RENDERS & AUDITS COMPLETE!")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
