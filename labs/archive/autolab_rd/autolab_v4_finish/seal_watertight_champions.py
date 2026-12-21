#!/usr/bin/env python3
"""
Seal any microscopic post-subdivision open/flipped edges on our 4 AutoLab V4 champion STLs
using strictly LOCAL boundary-hole sealing (ZERO global voxel remesh!) via `pymeshlab`,
re-verifying `open=0, nm=0, deg=0, flipped=0, islands=1, is_closed_manifold=True`, and
logging exact before/after QA proof JSON!
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import pymeshlab
import trimesh

from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.config import find_drive_root


def seal_stl_local(stl_path: Path) -> dict:
    before = audit_stl_watertight(stl_path)
    if before["is_closed_manifold"]:
        tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
        isl = len(tm.split(only_watertight=False))
        return {"stl": str(stl_path), "before": before, "after": {**before, "islands": isl}, "qa_pass": isl == 1}

    # Export clean copy via pymeshlab local boundary/winding repair (NO voxel remesh!)
    ms = pymeshlab.MeshSet()
    ms.load_new_mesh(str(stl_path))
    for step in range(4):
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_duplicate_faces()
        ms.meshing_remove_null_faces()
        ms.meshing_repair_non_manifold_edges()
        ms.meshing_repair_non_manifold_vertices()
        try:
            ms.meshing_remove_connected_component_by_diameter(mincomponentdiag=pymeshlab.PercentageValue(20.0))
        except Exception:
            pass
        try:
            ms.meshing_close_holes(maxholesize=120)
        except Exception:
            pass
        ms.meshing_remove_null_faces()
        try:
            ms.meshing_re_orient_faces_coherently()
        except Exception:
            pass
        tmp = stl_path.with_name(f".{stl_path.stem}_chk.stl")
        ms.save_current_mesh(str(tmp), binary=True)
        t = audit_stl_watertight(tmp)
        if t["open_edges"] == 0 and t["nonmanifold_edges"] == 0 and t["degenerate_tris"] == 0:
            break
        if step == 1:
            # Tiny 0.002mm seam weld only if microscopic float32 gap persists
            try:
                ms.meshing_merge_close_vertices(threshold=pymeshlab.PureValue(0.002))
            except Exception:
                pass
    tmp = stl_path.with_name(f".{stl_path.stem}_chk.stl")
    if tmp.is_file():
        tmp.replace(stl_path)

    after = audit_stl_watertight(stl_path)
    # Final exact normal-winding lock via trimesh if only flipped_edges remained
    if after["open_edges"] == 0 and after["nonmanifold_edges"] == 0 and not after["is_closed_manifold"]:
        m = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
        trimesh.repair.fix_winding(m)
        trimesh.repair.fix_inversion(m)
        trimesh.repair.fix_normals(m)
        m.export(str(stl_path))
        after = audit_stl_watertight(stl_path)

    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    isl = len(tm.split(only_watertight=False))
    after["islands"] = isl
    return {"stl": str(stl_path), "before": before, "after": after, "qa_pass": bool(after["is_closed_manifold"] and isl == 1)}


def main() -> None:
    v4 = find_drive_root() / "06_Parametric_Suites/12_AutoLab_V4_Finish_9Plus"
    targets = [
        v4 / "01_Baseline_Upgrades/A1_Dwarven_Bearded_Axe/V4_FinR1/A1_Dwarven_Bearded_Axe_V4_FinR1.stl",
        v4 / "01_Baseline_Upgrades/S2_Dwarven_Runic_Greatsword/V4_FinR1/S2_Dwarven_Runic_Greatsword_V4_FinR1.stl",
        v4 / "01_Baseline_Upgrades/A1_Dwarven_Bearded_Axe/V4_M2/A1_Dwarven_Bearded_Axe_V4_M2.stl",
        v4 / "01_Baseline_Upgrades/S2_Dwarven_Runic_Greatsword/V4_M2/S2_Dwarven_Runic_Greatsword_V4_M2.stl",
        v4 / "02_New_Curved_Weapons/E1_Elven_Curved_Saber/R4_FIN/E1_Elven_Curved_Saber_R4_FIN.stl",
        v4 / "02_New_Curved_Weapons/V1_Viking_Seax_Dagger/R4_FIN/V1_Viking_Seax_Dagger_R4_FIN.stl",
        v4 / "02_New_Curved_Weapons/E1_Elven_Curved_Saber/R3_FIN/E1_Elven_Curved_Saber_R3_FIN.stl",
    ]
    report = []
    for p in targets:
        if not p.is_file():
            continue
        res = seal_stl_local(p)
        a = res["after"]
        print(f"  {p.name}: open={a['open_edges']} nm={a['nonmanifold_edges']} deg={a['degenerate_tris']} flip={a['flipped_edges']} isl={a['islands']} closed={a['is_closed_manifold']} tris={a['triangles']:,}")
        report.append(res)
    (v4 / "05_Reports/watertight_qa_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
