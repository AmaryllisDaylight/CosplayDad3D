#!/usr/bin/env python3
"""
Batch Watertight 2-Manifold Sealer Across All `MW_37`..`MW_58` Printable `*_mm.stl` Files
=========================================================================================
Scans every `*_mm.stl` in `04_MakerWorld_Models/MW_37*`..`MW_58*` (strictly skipping all
`*_v1.stl` files!), repairs any open boundary loops (`open_edges > 0`) or non-manifold
pinches (`nonmanifold_edges > 0`) in headless Blender 5.2 via `seal_object_watertight`,
and verifies `is_closed_manifold == True` on 100% of printable STLs!
"""

from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
for _anc in _Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in _sys.path:
            _sys.path.insert(0, str(_anc))
        break
import cosplaydad  # noqa: F401

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def run_inside_blender() -> None:
    import bpy
    from manifold_seal_utils import seal_object_watertight

    argv = sys.argv
    targets = json.loads(argv[argv.index("--") + 1])

    for stl_str in targets:
        stl_p = Path(stl_str)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.stl_import(filepath=str(stl_p))
        obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
        n_op, n_nm = seal_object_watertight(obj)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.wm.stl_export(filepath=str(stl_p), export_selected_objects=True, ascii_format=False)
        print(f"[Sealed] {stl_p.name}: open={n_op}, nonman={n_nm}, tris={len(obj.data.polygons):,}")


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight
    from mw_pipeline import MW_MODELS_DIR

    import re

    to_fix = []
    for d in sorted(MW_MODELS_DIR.iterdir()):
        if not d.is_dir() or not d.name.startswith("MW_"):
            continue
        m_num = re.match(r"^MW_(\d+)([A-Za-z]*)_", d.name)
        if not m_num:
            continue
        num = int(m_num.group(1))
        suffix = m_num.group(2).upper()
        if "L" in suffix:
            continue  # Strictly skip Approved & Locked (`AL`) folders!
        if num < 37 or num > 58:
            continue
        stl_dir = d / "05_Final_STL_Under500k"
        if not stl_dir.exists():
            continue
        for f in sorted(stl_dir.glob("*_mm.stl")):
            if f.name.endswith("_v1.stl"):
                continue
            wt = audit_stl_watertight(f)
            if not wt["is_closed_manifold"]:
                print(f"[Needs Seal] {d.name} / {f.name}: open={wt['open_edges']}, nonman={wt['nonmanifold_edges']}, deg={wt['degenerate_tris']}")
                to_fix.append(str(f))

    print(f"\nTotal *_mm.stl files needing watertight seal: {len(to_fix)}")
    if not to_fix:
        return

    from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock

    blender_exe = find_blender_exe()
    # Process in chunks of 12 files per Blender invocation for speed
    for i in range(0, len(to_fix), 12):
        batch = to_fix[i : i + 12]
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [blender_exe, "--background", "--factory-startup", "--python", str(Path(__file__).resolve()), "--", json.dumps(batch)],
                capture_output=True,
                text=True,
            )
        for line in res.stdout.splitlines():
            if line.startswith("[Sealed]"):
                print(" ", line)
        if res.returncode != 0:
            print(res.stderr)
            raise RuntimeError(f"Blender exited {res.returncode}")

    print("\n=== POST-SEAL WATERTIGHTNESS VERIFICATION ===")
    still_bad = 0
    for s in to_fix:
        p = Path(s)
        wt = audit_stl_watertight(p)
        if not wt["is_closed_manifold"]:
            still_bad += 1
            print(f"  [STILL NON-MANIFOLD] {p.name}: {wt}")
    print(f"Verified closed watertight: {len(to_fix) - still_bad}/{len(to_fix)} files!")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_inside_blender()
    else:
        run_from_host()
