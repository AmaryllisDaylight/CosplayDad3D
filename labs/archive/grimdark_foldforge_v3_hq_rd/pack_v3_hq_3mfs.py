#!/usr/bin/env python3
"""
FoldForge v3 HQ — Support-Unlockable 1-Plate P2S `.3mf` Packer & Mandatory 3D Plate Auditor
===========================================================================================
KEY FIX: NEVER puts `enable_support = 0` inside per-object overrides (only in project_settings.config
Global default!), so if a user ever wants to toggle Supports ON in Bambu Studio's Global tab,
it works immediately in 1 click!
"""

from __future__ import annotations

import json
import math
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import cosplaydad  # noqa: F401
from cosplaydad.cad import plate_audit
from cosplaydad.cad.pack_3mf import pack_plates
from cosplaydad.config import find_drive_root

OUT_ROOT = find_drive_root() / "Grim Dark" / "16_Cycle7_FoldForge_v3_HQ_4Hero_Rebuild"
OUT_3MF_DIR = OUT_ROOT / "00_Print_Ready_3MFs"
ROT_TMP_DIR = OUT_3MF_DIR / "_rotated_bed_stls"
OUT_3MF_DIR.mkdir(parents=True, exist_ok=True)
ROT_TMP_DIR.mkdir(parents=True, exist_ok=True)

# NO per-object `enable_support` lock! Global default in project_settings is 0, unlockable in 1 click!
UNLOCKABLE_PART_OV: Dict[str, str] = {
    "brim_type": "no_brim",
    "wall_loops": "3",
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
    "precise_outer_wall": "1",
}

V3_HQ_KITS = [
    ("E03", "e03_hq_reliquary_gatehouse"),
    ("V2_02", "v2_02_hq_cathedral_transept"),
    ("E09", "e09_hq_siege_gatehouse"),
    ("E12", "e12_hq_shrine_obelisk_cloister"),
]


def _pick_winning_summary(kid: str, kdir: Path) -> Tuple[Path, Dict[str, Any]]:
    hp = kdir / f"{kid}_hq_history.json"
    if hp.is_file():
        hist = json.loads(hp.read_text(encoding="utf-8"))
        bc = hist.get("best_cycle")
        if bc:
            sp = kdir / bc / f"{kid}_{bc}_summary.json"
            if sp.is_file():
                s = json.loads(sp.read_text(encoding="utf-8"))
                if s.get("pass"):
                    return kdir / bc, s
    cycles = sorted(
        [d for d in kdir.iterdir() if d.is_dir() and d.name.startswith("r") and d.name[1:].isdigit()],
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


def main() -> int:
    manifest: Dict[str, Any] = {"kits": [], "all_passed": True}
    for kid, slug in V3_HQ_KITS:
        cdir, summ = _pick_winning_summary(kid, OUT_ROOT / slug)
        indiv = summ["individual_stls"]
        layout = summ["plate_fit"]["layout"]
        color = summ["color"]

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

        ox = 128.0 - 0.5 * (min_x + max_x)
        oy = 128.0 - 0.5 * (min_y + max_y)
        objs = [(sp, nm, round(cx + ox, 2), round(cy + oy, 2), dict(UNLOCKABLE_PART_OV), 1, color) for sp, nm, cx, cy in raw_objs]

        out_3mf = OUT_3MF_DIR / f"{kid}_HQ_{slug}_1Plate_P2S.3mf"
        pack_plates(
            [(f"Plate 1 - {kid} HQ {summ['title']}", color, 1, objs)],
            filaments=[color],
            out_path=out_3mf,
            title=f"{kid} HQ {summ['title']} (FoldForge v3 HQ Support-Free)",
            run_audit=False,
            project_overrides={
                "enable_support": "0",
                "precise_outer_wall": "1",
                "wall_loops": "3",
                "sparse_infill_density": "10%",
                "sparse_infill_pattern": "gyroid",
            },
            quality="standard_020",
        )
        # Verify ZERO per-object enable_support lock exists inside Metadata/model_settings.config!
        with zipfile.ZipFile(out_3mf, "r") as zf:
            ms_txt = zf.read("Metadata/model_settings.config").decode("utf-8")
            assert 'key="enable_support"' not in ms_txt, f"Per-object enable_support lock leaked in {out_3mf.name}!"

        res = plate_audit.audit_3mf(out_3mf, out_dir=OUT_3MF_DIR, allow_pip=True, render_3d=True)
        if not res["passed"]:
            manifest["all_passed"] = False
            raise RuntimeError(f"Plate audit FAILED for {out_3mf.name}: {res['failures']}")

        manifest["kits"].append({
            "kit_id": kid,
            "slug": slug,
            "title": summ["title"],
            "cycle": summ["cycle"],
            "tmf": str(out_3mf),
            "plate_audit_3d": res["visual_audit_sheet"],
            "slicer_truth_sheet": summ["slicer_truth_sheet"],
            "pla_g": summ["total_pla_g"],
            "n_parts": len(objs),
            "passed": True,
        })
        print(f"  [PASS] {out_3mf.name} ({summ['cycle']}, {len(objs)}pc, {summ['total_pla_g']}g, support-unlockable=True)")

    (OUT_3MF_DIR / "v3_hq_3mf_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n=== ALL {len(manifest['kits'])} HQ `.3mf` FILES PACKED & 3D-AUDITED (0 FAILURES) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
