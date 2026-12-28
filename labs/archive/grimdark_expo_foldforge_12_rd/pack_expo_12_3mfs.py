#!/usr/bin/env python3
"""
Cycle 6: Expo FoldForge 12-Piece Collection — Master `.3mf` Packer & Mandatory 3D Plate Auditor
================================================================================================
Auto-picks the winning converged cycle (`best_cycle` from `E##_cycle_history.json` or latest PASS)
for every kit `E01`–`E12`, packs:
  - 12x 1-Plate Bambu Lab P2S `.3mf` files (`3w / 10% Gyroid / precise_outer_wall=1 / enable_support=0`)
  - 1x Multi-Plate Bambu Lab A1 Mini (`180x180 mm`) `.3mf` containing ALL removable snap-in shutters!
Runs mandatory `plate_audit.audit_3mf(..., render_3d=True)` on EVERY `.3mf` (`0` failures required!).
"""

from __future__ import annotations

import json
import math
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import trimesh

import cosplaydad  # noqa: F401
from cosplaydad.cad import plate_audit
from cosplaydad.cad.pack_3mf import pack_plates
from cosplaydad.config import find_drive_root, find_workspace_root

OUT_ROOT = find_drive_root() / "Grim Dark" / "15_Cycle6_Expo_FoldForge_12_Collection"
OUT_3MF_DIR = OUT_ROOT / "00_Print_Ready_3MFs"
ROT_TMP_DIR = OUT_3MF_DIR / "_rotated_bed_stls"
OUT_3MF_DIR.mkdir(parents=True, exist_ok=True)
ROT_TMP_DIR.mkdir(parents=True, exist_ok=True)

TOUGH_FOLDABLE_OV: Dict[str, str] = {
    "brim_type": "no_brim",
    "enable_support": "0",
    "wall_loops": "3",
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
    "precise_outer_wall": "1",
}

TOUGH_SHUTTER_OV: Dict[str, str] = {
    "brim_type": "no_brim",
    "enable_support": "0",
    "wall_loops": "3",
    "sparse_infill_density": "15%",
    "sparse_infill_pattern": "gyroid",
    "precise_outer_wall": "1",
}

EXPO_SLUGS = [
    ("E01", "e01_bell_tower_bastion"),
    ("E02", "e02_abbey_cloister_walk"),
    ("E03", "e03_reliquary_gatehouse"),
    ("E04", "e04_refinery_silo_bastion"),
    ("E05", "e05_gantry_overpass_bridge"),
    ("E06", "e06_armored_cargo_depot"),
    ("E07", "e07_trench_command_dugout"),
    ("E08", "e08_artillery_gun_pit"),
    ("E09", "e09_siege_gatehouse_bastion"),
    ("E10", "e10_sewer_sluice_overpass"),
    ("E11", "e11_comms_relay_outpost"),
    ("E12", "e12_shrine_obelisk_cloister"),
]


def _pick_winning_summary(kid: str, kdir: Path) -> Tuple[Path, Dict[str, Any]]:
    hist_p = kdir / f"{kid}_cycle_history.json"
    if hist_p.is_file():
        hist = json.loads(hist_p.read_text(encoding="utf-8"))
        bc = hist.get("best_cycle")
        if bc:
            sp = kdir / bc / f"{kid}_{bc}_summary.json"
            if sp.is_file():
                s = json.loads(sp.read_text(encoding="utf-8"))
                if s.get("pass"):
                    return kdir / bc, s
    # Fallback: latest PASS cycle
    cycles = sorted(
        [d for d in kdir.iterdir() if d.is_dir() and d.name.startswith("c") and d.name[1:].isdigit()],
        key=lambda d: int(d.name[1:]),
        reverse=True,
    )
    for cdir in cycles:
        sp = cdir / f"{kid}_{cdir.name}_summary.json"
        if sp.is_file():
            s = json.loads(sp.read_text(encoding="utf-8"))
            if s.get("pass"):
                return cdir, s
    raise FileNotFoundError(f"No PASS summary found for {kid} in {kdir}")


def _maybe_rotate_stl(stl_p: Path, tag: str, rot_z: float) -> Path:
    if abs(rot_z) < 0.5:
        return stl_p
    tm = trimesh.load_mesh(str(stl_p), force="mesh", process=False)
    tm.apply_transform(trimesh.transformations.rotation_matrix(math.radians(rot_z), [0, 0, 1]))
    tm.vertices[:, 2] -= tm.vertices[:, 2].min()
    out_p = ROT_TMP_DIR / f"{tag}_rot{int(round(rot_z))}.stl"
    tm.export(str(out_p))
    return out_p


def _pack_a1_mini_shutters(all_shutters: List[Tuple[str, Path]], out_path: Path) -> Path:
    fr_dir = find_workspace_root() / "scripts" / "franchises"
    if str(fr_dir) not in sys.path:
        sys.path.insert(0, str(fr_dir))
    import build_mw100_bambu_3mf as bm

    # Partition shutters cleanly across 180x180 mm A1 Mini plates (max ~156x156 usable span!)
    plates_raw: List[List[Tuple[Path, str, float, float]]] = [[]]
    cx, cy, row_h = 12.0, 12.0, 0.0
    for idx, (sk, sp) in enumerate(all_shutters):
        tm = trimesh.load_mesh(str(sp), force="mesh", process=False)
        dx, dy = float(tm.extents[0]), float(tm.extents[1])
        if cx + dx > 168.0:
            cx = 12.0
            cy += row_h + 5.0
            row_h = 0.0
        if cy + dy > 168.0:
            plates_raw.append([])
            cx, cy, row_h = 12.0, 12.0, 0.0
        plates_raw[-1].append((sp, f"{sk}_{idx+1}", cx + dx * 0.5, cy + dy * 0.5))
        cx += dx + 4.5
        row_h = max(row_h, dy)

    a1m_plates = []
    for p_i, items in enumerate(plates_raw, 1):
        min_x, max_x, min_y, max_y = 999.0, -999.0, 999.0, -999.0
        for sp, nm, x, y in items:
            tm = trimesh.load_mesh(str(sp), force="mesh", process=False)
            hx, hy = float(tm.extents[0]) * 0.5, float(tm.extents[1]) * 0.5
            min_x, max_x = min(min_x, x - hx), max(max_x, x + hx)
            min_y, max_y = min(min_y, y - hy), max(max_y, y + hy)
        ox, oy = 90.0 - 0.5 * (min_x + max_x), 90.0 - 0.5 * (min_y + max_y)
        objs = [(sp, nm, round(x + ox, 2), round(y + oy, 2), dict(TOUGH_SHUTTER_OV), 1, "#8A8D93") for sp, nm, x, y in items]
        a1m_plates.append((f"Plate {p_i} - Expo 12 Shutters Set {p_i}", "#8A8D93", 1, objs))

    orig_w, orig_h, orig_z, orig_p = bm.BED_W, bm.BED_H, bm.BED_Z, bm.PLATE_PITCH
    bm.BED_W, bm.BED_H, bm.BED_Z, bm.PLATE_PITCH = 180.0, 180.0, 180.0, 216.0
    try:
        proj_ov = {
            "printable_area": ["0x0", "180x0", "180x180", "0x180"],
            "printable_height": "180",
            "print_settings_id": "0.20mm Standard @BBL A1M",
            "layer_height": "0.2",
            "initial_layer_print_height": "0.2",
            "wall_loops": "3",
            "sparse_infill_density": "15%",
            "sparse_infill_pattern": "gyroid",
            "precise_outer_wall": "1",
        }
        bm.build_native_multiplate_3mf(a1m_plates, ["#8A8D93"], out_path, "Expo FoldForge 12 All Shutters (A1 Mini)", project_overrides=proj_ov)
    finally:
        bm.BED_W, bm.BED_H, bm.BED_Z, bm.PLATE_PITCH = orig_w, orig_h, orig_z, orig_p

    with zipfile.ZipFile(out_path, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        assert ps["printable_area"] == ["0x0", "180x0", "180x180", "0x180"], ps["printable_area"]
    return out_path


def main() -> int:
    manifest: Dict[str, Any] = {"p2s_kits": [], "a1m_shutters": None, "all_passed": True}
    all_shutters: List[Tuple[str, Path]] = []

    print("=== 1. Packing & 3D-Auditing All 12 Expo FoldForge 1-Plate P2S `.3mf` Files ===")
    for kid, slug in EXPO_SLUGS:
        cdir, summary = _pick_winning_summary(kid, OUT_ROOT / slug)
        indiv = summary["individual_stls"]
        layout = summary["plate_fit"]["layout"]
        color = summary["color"]

        raw_objs = []
        min_x, max_x, min_y, max_y = 999.0, -999.0, 999.0, -999.0
        for it in layout:
            nm = it["name"]
            stl_p = _maybe_rotate_stl(Path(indiv[nm]), f"{kid}_{nm}", float(it.get("rot_z", 0.0)))
            tm = trimesh.load_mesh(str(stl_p), force="mesh", process=False)
            hx, hy = float(tm.extents[0]) * 0.5, float(tm.extents[1]) * 0.5
            cx, cy = float(it["cx"]), float(it["cy"])
            min_x, max_x = min(min_x, cx - hx), max(max_x, cx + hx)
            min_y, max_y = min(min_y, cy - hy), max(max_y, cy + hy)
            raw_objs.append((stl_p, nm, cx, cy))

        off_x = 128.0 - 0.5 * (min_x + max_x)
        off_y = 128.0 - 0.5 * (min_y + max_y)
        objs = [
            (stl_p, nm, round(cx + off_x, 2), round(cy + off_y, 2), dict(TOUGH_FOLDABLE_OV), 1, color)
            for stl_p, nm, cx, cy in raw_objs
        ]

        for sk in summary["shutter_keys"]:
            all_shutters.append((sk, Path(indiv[sk])))

        out_3mf = OUT_3MF_DIR / f"{kid}_{slug}_1Plate_P2S.3mf"
        pack_plates(
            [(f"Plate 1 - {kid} {summary['title']}", color, 1, objs)],
            filaments=[color],
            out_path=out_3mf,
            title=f"{kid} {summary['title']} (1-Plate Hidden-Hinge PLA Tough+)",
            run_audit=False,
            project_overrides={"precise_outer_wall": "1", "wall_loops": "3", "sparse_infill_density": "10%", "sparse_infill_pattern": "gyroid"},
            quality="standard_020",
        )
        res = plate_audit.audit_3mf(out_3mf, out_dir=OUT_3MF_DIR, allow_pip=True, render_3d=True)
        if not res["passed"]:
            manifest["all_passed"] = False
            raise RuntimeError(f"Plate audit FAILED for {out_3mf.name}: {res['failures']}")

        manifest["p2s_kits"].append({
            "kit_id": kid, "slug": slug, "title": summary["title"], "cycle": summary["cycle"],
            "tmf": str(out_3mf), "plate_audit_3d": res["visual_audit_sheet"],
            "pla_g": summary["total_pla_g"], "n_parts": len(objs), "passed": res["passed"],
        })
        print(f"  [PASS] {out_3mf.name} ({summary['cycle']}, {len(objs)}pc, {summary['total_pla_g']}g)")

    if all_shutters:
        print(f"\n=== 2. Packing & 3D-Auditing A1 Mini All-{len(all_shutters)}-Shutters `.3mf` ===")
        a1m_3mf = OUT_3MF_DIR / f"Expo_FoldForge_12_All_{len(all_shutters)}_Shutters_A1Mini.3mf"
        _pack_a1_mini_shutters(all_shutters, a1m_3mf)
        res_a1 = plate_audit.audit_3mf(a1m_3mf, out_dir=OUT_3MF_DIR, allow_pip=False, render_3d=True)
        if not res_a1["passed"]:
            manifest["all_passed"] = False
            raise RuntimeError(f"A1 Mini shutters audit FAILED: {res_a1['failures']}")
        manifest["a1m_shutters"] = {"tmf": str(a1m_3mf), "plate_audit_3d": res_a1["visual_audit_sheet"], "passed": True}

    (OUT_3MF_DIR / "expo_12_3mf_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n=== ALL {len(manifest['p2s_kits']) + 1} `.3mf` FILES PACKED & 3D-AUDITED (0 FAILURES) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
