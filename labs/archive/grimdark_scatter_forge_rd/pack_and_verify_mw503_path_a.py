#!/usr/bin/env python3
"""
Pack, Promote, 13-Plate Bambu-CLI Verify, and Render Before/After 4x Macro for Path A MW_503
=============================================================================================
Consumes the 8 verified Path A OpenVDB STLs from `scratch/mw503_pathA_final/` plus untouched
metalwork/tech `S27` & `S30`, updates `00_Final_30_STLs/` and `scatterforge_30_master_telemetry.json`,
repacks ALL MW_503 `.3mf` profiles with 5B Lesson #4 UNLOCKABLE Global Supports, promotes `SP03` ->
`MW_503`, runs 3D `plate_audit` + real Bambu Studio CLI across ALL 13 plates (`0` warnings!), and
renders the final flat-shaded slicer-truth Before vs. After 4x Macro comparison sheet.
"""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import trimesh

_HERE = Path(__file__).resolve().parent
_REPO = _HERE.parents[2]
for _p in (str(_REPO), str(_HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings, audit_stl_bambu_warning, count_underside_mark_holes, load_stl_as_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.publishing.terrain_promote import promote_terrain_kit, write_terrain_vault_status
from upgrade_mw503_path_a import (
    MW503_ALL_IDS,
    OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
    SHORT_PLATE_LABELS,
    UNLOCKABLE_PROJECT_OVERRIDES,
    _assert_unlockable_supports,
    _shelf_pack_10_pieces,
    _split_10_into_two_a1_halves,
    render_before_after_macro_sheet,
)

UPGRADED_STONE_IDS = ["S19", "S20", "S21", "S22", "S23", "S24", "S26", "S29"]
STAGING_DIR = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\6a0ff535-bc0e-4dd3-be9f-87fcb55d381b\scratch\mw503_pathA_final"
)


def main() -> None:
    t_all = time.perf_counter()
    drive = find_drive_root()
    suite_dir = drive / "Grim Dark" / "11_Cycle4_ScatterForge_30_Suite"
    final_dir = suite_dir / "00_Final_30_STLs"
    backup_dir = suite_dir / "_backup_pre_pathA_mw503_STLs"
    solo_out_dir = suite_dir / "00_Individual_30_3MFs"
    packs_out_dir = suite_dir / "00_Print_Ready_3MF_Starter_Packs"
    tel_path = suite_dir / "scatterforge_30_master_telemetry.json"

    tel = json.loads(tel_path.read_text(encoding="utf-8"))
    rec_by_id: Dict[str, Dict[str, Any]] = {r["id"]: r for r in tel["pieces"]}

    # 1. Install all 8 verified Path A STLs into 00_Final_30_STLs/ and update telemetry truth
    print("[1/5] Installing 8 verified Path A STLs & checking all 10 MW_503 STLs on disk")
    for pid in MW503_ALL_IDS:
        rec = rec_by_id[pid]
        slug = rec["slug"]
        dst = final_dir / f"{pid}_{slug}.stl"
        if pid in UPGRADED_STONE_IDS:
            src = STAGING_DIR / f"{pid}_{slug}.stl"
            if not src.exists():
                raise FileNotFoundError(f"Missing staged Path A STL: {src}")
            shutil.copy2(src, dst)
        tm = trimesh.load(str(dst), force="mesh")
        rec["path_a_openvdb"] = bool(pid in ("S23", "S24", "S26", "S29"))
        assert tm.is_watertight, f"{dst.name} is NOT watertight!"
        ext = [round(float(x), 2) for x in tm.extents]
        vol_mm3 = float(tm.volume)
        est_g = round((vol_mm3 / 1000.0) * 1.24 * 0.28, 2)
        holes = count_underside_mark_holes(load_stl_as_manifold(dst))
        assert holes >= 16, f"{dst.name} lost Maker's Mark holes: {holes}"
        rec["tris"] = int(len(tm.faces))
        rec["dims_mm"] = ext
        rec["volume_cm3"] = round(vol_mm3 / 1000.0, 2)
        rec["est_pla_g"] = est_g
        rec["watertight"] = True
        rec["stl_path"] = str(dst)
        print(f"  {pid}: {len(tm.faces):7,d} tris | {ext} mm | ~{est_g:4.1f}g | holes={holes:2d} | PathA={rec['path_a_openvdb']}")

    sp3 = next(sp for sp in tel["starter_packs"] if sp["id"] == "SP03")
    col = "#87827A"

    # 2. Repack all 10 solo .3mfs + 1-Plate Full 10pc + 12-Plate A1 Mini Picker (UNLOCKABLE SUPPORTS!)
    print("\n[2/5] Repacking 10 Solo + 1-Plate + 12-Plate MW_503 .3mf profiles (Unlockable Supports)")
    items_10: List[Tuple[str, Path, float, float]] = []
    for pid in sp3["piece_ids"]:
        rec = rec_by_id[pid]
        slug = rec["slug"]
        stl_p = Path(rec["stl_path"])
        items_10.append((f"{pid}_{slug}", stl_p, float(rec["dims_mm"][0]), float(rec["dims_mm"][1])))

        out_solo = solo_out_dir / f"{pid}_{slug}_P2S.3mf"
        solo_manifest = {
            "title": rec["title"],
            "output": str(out_solo),
            "filaments": [col],
            "quality": "standard_020",
            "project_overrides": UNLOCKABLE_PROJECT_OVERRIDES,
            "audit": False,
            "plates": [
                {
                    "name": f"Plate 1 - {SHORT_PLATE_LABELS[pid]} ({rec['est_pla_g']:.1f}g)",
                    "color": col,
                    "filament_idx": 1,
                    "overrides": OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
                    "objects": [{"stl": str(stl_p), "name": f"{pid}_{slug}", "x": 128.0, "y": 128.0}],
                }
            ],
        }
        mp = out_solo.with_suffix(".manifest.json")
        mp.write_text(json.dumps(solo_manifest, indent=2), encoding="utf-8")
        try:
            pack_3mf.pack_from_manifest(mp, run_audit_override=False)
        finally:
            mp.unlink(missing_ok=True)
        _assert_unlockable_supports(out_solo)
        rec["solo_3mf_path"] = str(out_solo)
    print("  10/10 Solo .3mf profiles packed (unlockable supports verified)")

    # 1-Plate Full 10pc
    out_1plate = packs_out_dir / "ScatterPack_03_Gothic_Sanctuary_And_Urban_Ruins_10pc_P2S.3mf"
    objs_10 = _shelf_pack_10_pieces(items_10)
    m_1plate = {
        "title": sp3["title"],
        "output": str(out_1plate),
        "filaments": [col],
        "quality": "standard_020",
        "project_overrides": UNLOCKABLE_PROJECT_OVERRIDES,
        "audit": False,
        "plates": [
            {
                "name": "Plate 1 - Gothic Sanctuary & Urban 10pc Full Set",
                "color": col,
                "filament_idx": 1,
                "overrides": OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
                "objects": objs_10,
            }
        ],
    }
    mp1 = out_1plate.with_suffix(".manifest.json")
    mp1.write_text(json.dumps(m_1plate, indent=2), encoding="utf-8")
    try:
        pack_3mf.pack_from_manifest(mp1, run_audit_override=False)
    finally:
        mp1.unlink(missing_ok=True)
    _assert_unlockable_supports(out_1plate)
    a1 = plate_audit.audit_3mf(out_1plate, render_3d=False)
    assert not (a1.get("failures") or []), f"1-Plate audit failed: {a1.get('failures')}"
    print(f"  1-Plate packed & audited: {out_1plate.name} ({out_1plate.stat().st_size/1e6:.2f} MB)")

    # 12-Plate A1 Mini & Solo Picker
    out_12plate = packs_out_dir / "ScatterPack_03_Gothic_Sanctuary_And_Urban_12Plate_A1Mini_Solo_P2S.3mf"
    objs_a, span_a, objs_b, span_b = _split_10_into_two_a1_halves(items_10)
    plates_12: List[Dict[str, Any]] = [
        {
            "name": f"Plate 1 - Half-Pack A (5 pcs A1 Mini {span_a[0]:.0f}x{span_a[1]:.0f}mm)",
            "color": col,
            "filament_idx": 1,
            "overrides": OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
            "objects": objs_a,
        },
        {
            "name": f"Plate 2 - Half-Pack B (5 pcs A1 Mini {span_b[0]:.0f}x{span_b[1]:.0f}mm)",
            "color": col,
            "filament_idx": 1,
            "overrides": OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
            "objects": objs_b,
        },
    ]
    for p_idx, pid in enumerate(sp3["piece_ids"], start=3):
        r = rec_by_id[pid]
        plates_12.append({
            "name": f"Plate {p_idx} - {SHORT_PLATE_LABELS[pid]} ({r['est_pla_g']:.1f}g)",
            "color": col,
            "filament_idx": 1,
            "overrides": OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
            "objects": [{"stl": str(r["stl_path"]), "name": f"{pid}_{r['slug']}", "x": 128.0, "y": 128.0}],
        })
    m_12plate = {
        "title": f"{sp3['title']} (12-Plate A1 Mini & Solo Picker)",
        "output": str(out_12plate),
        "filaments": [col],
        "quality": "standard_020",
        "project_overrides": UNLOCKABLE_PROJECT_OVERRIDES,
        "audit": False,
        "plates": plates_12,
    }
    mp12 = out_12plate.with_suffix(".manifest.json")
    mp12.write_text(json.dumps(m_12plate, indent=2), encoding="utf-8")
    try:
        pack_3mf.pack_from_manifest(mp12, run_audit_override=False)
    finally:
        mp12.unlink(missing_ok=True)
    _assert_unlockable_supports(out_12plate)
    a12 = plate_audit.audit_3mf(out_12plate, render_3d=False)
    assert not (a12.get("failures") or []), f"12-Plate audit failed: {a12.get('failures')}"
    sp3["handy_12plate_3mf"] = str(out_12plate)
    sp3["handy_12plate_audit_jpg"] = str(out_12plate).replace(".3mf", "_PlateAudit_3D.jpg")
    sp3["a1_mini_half_spans_mm"] = [list(span_a), list(span_b)]
    sp3["individual_3mf_paths"] = [str(rec_by_id[pid]["solo_3mf_path"]) for pid in sp3["piece_ids"]]
    sp3["total_pla_g"] = round(sum(rec_by_id[pid]["est_pla_g"] for pid in sp3["piece_ids"]), 1)
    tel_path.write_text(json.dumps(tel, indent=2), encoding="utf-8")
    print(f"  12-Plate packed & audited: {out_12plate.name} ({out_12plate.stat().st_size/1e6:.2f} MB)")

    # 3. Promote SP03 -> MW_503 + cd3d sync + copy unlockable .3mfs & audit 3D JPEGs directly in MW_503!
    print("\n[3/5] Promoting SP03 -> MW_503 and running cd3d sync")
    write_terrain_vault_status(drive)
    prom = promote_terrain_kit("SP03", mw_id="MW_503", run_sync=True, overwrite=True, drive_root=drive)
    mw_dir = Path(prom["mw_dir"])
    prof_dir = mw_dir / "06_Bambu_3MF_Profile"
    mw_1p = prof_dir / "MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack_1Plate_Full10pc_P2S.3mf"
    mw_12p = prof_dir / "MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack_12Plate_A1Mini_And_Solo_Picker.3mf"
    shutil.copy2(out_1plate, mw_1p)
    shutil.copy2(out_12plate, mw_12p)
    solo_dest = prof_dir / "Individual_Single_Piece_3MFs"
    solo_dest.mkdir(parents=True, exist_ok=True)
    for pid in sp3["piece_ids"]:
        r = rec_by_id[pid]
        src_s = Path(r["solo_3mf_path"])
        dst_s = solo_dest / f"MW_503_{src_s.name}"
        shutil.copy2(src_s, dst_s)
        _assert_unlockable_supports(dst_s)

    for p3 in (mw_1p, mw_12p):
        _assert_unlockable_supports(p3)
        ar = plate_audit.audit_3mf(p3, render_3d=True)
        assert not (ar.get("failures") or []), f"Promoted {p3.name} plate_audit failed: {ar.get('failures')}"
    print(f"  Promoted & 3D-audited -> {mw_dir}")

    # 4. Final End-to-End 13-Plate Real Bambu Studio CLI Sign-Off (3x 1-Plate + 12-Plate)
    print("\n[4/5] FINAL REAL BAMBU STUDIO CLI SIGN-OFF (13/13 Plates, 0 Warnings!)")
    for run_i in range(1, 4):
        r1 = audit_3mf_bambu_warnings(mw_1p, plate=0, timeout=240, retries=2)
        assert r1.get("ok") and r1.get("plates_checked") == 1 and not r1.get("warnings"), f"1-Plate run {run_i} FAILED: {r1}"
        print(f"  MW_503 1-Plate  [run {run_i}/3]: 1/1 plates CLEAN (0 warnings)")
    r12 = audit_3mf_bambu_warnings(mw_12p, plate=0, timeout=360, retries=2)
    assert r12.get("ok") and r12.get("plates_checked") == 12 and not r12.get("warnings"), f"12-Plate FAILED: {r12}"
    print(f"  MW_503 12-Plate [12/12]: 12/12 plates CLEAN (0 warnings)")

    # 5. Render FINAL Shipped Before vs. After 4x Macro Comparison Sheet!
    print("\n[5/5] Rendering FINAL Shipped Before vs. After 4x Macro Comparison Sheet")
    cmp_jpg = mw_dir / "08_CAD_Previews" / "MW_503_BEFORE_AFTER_PATH_A_4x_MACRO.jpg"
    render_before_after_macro_sheet(backup_dir, final_dir, cmp_jpg)
    print(f"  Saved comparison sheet -> {cmp_jpg}")
    print(f"\n=== MW_503 PATH A UPGRADE COMPLETE in {time.perf_counter()-t_all:.1f}s | 13/13 PLATES CLEAN (0 WARNINGS) ===")


if __name__ == "__main__":
    main()
