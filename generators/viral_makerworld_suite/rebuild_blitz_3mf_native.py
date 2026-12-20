#!/usr/bin/env python3
"""
Rebuild every MW_2xx blitz `.3mf` as a native Bambu Studio project file.

The original blitz packer wrote bare 3MF (geometry only, no Metadata/*.config), which
makes Bambu Studio warn "The 3mf file has invalid config, load geometry data only".
This re-packs the SAME objects (read from each old .3mf) with the proven native writer
in scripts/franchises/build_mw100_bambu_3mf.py, which round-trips through
`bambu-studio.exe --export-3mf` and asserts the "invalid config" warning is absent.

Usage:
  python generators/viral_makerworld_suite/rebuild_blitz_3mf_native.py            # all MW_2xx on Drive
  python generators/viral_makerworld_suite/rebuild_blitz_3mf_native.py MW_209 MW_214
"""
from __future__ import annotations

import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import trimesh

REPO = Path(__file__).resolve().parents[2]
for p in (REPO / "scripts", REPO / "scripts" / "franchises"):
    sys.path.insert(0, str(p))

from path_config import find_drive_root  # noqa: E402
from build_mw100_bambu_3mf import build_native_multiplate_3mf, pack_group_onto_plates  # noqa: E402

NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"


def old_object_names(tmf: Path) -> list[str]:
    with zipfile.ZipFile(tmf) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
    return [o.get("name") for o in root.iter(f"{NS}object") if o.get("name")]


def rebuild(folder: Path) -> str:
    tmf_dir = folder / "06_Bambu_3MF_Profile"
    stl_dir = folder / "05_Final_STL_Under500k"
    olds = sorted(tmf_dir.glob("*.3mf"))
    if not olds:
        return "no .3mf"
    old = olds[0]
    with zipfile.ZipFile(old) as z:
        if "Metadata/project_settings.config" in z.namelist():
            return "already native (skipped)"
    names = old_object_names(old)
    stls = [stl_dir / f"{n}.stl" for n in names]
    missing = [s.name for s in stls if not s.exists()]
    if missing:
        return f"FAIL missing STLs {missing}"

    entries = []
    for s in stls:
        b = trimesh.load_mesh(str(s), force="mesh").bounds
        entries.append((s, s.stem, float(b[1][0] - b[0][0]), float(b[1][1] - b[0][1]), {}))
    code = "_".join(folder.name.split("_")[:2])
    plates = pack_group_onto_plates(code, "#C8C8C8", 1, entries)

    with tempfile.TemporaryDirectory() as td:
        out_tmp = Path(td) / old.name
        summary = build_native_multiplate_3mf(plates, ["#C8C8C8", "#F2B33D"], out_tmp, folder.name)
        with zipfile.ZipFile(out_tmp) as z:
            assert "Metadata/project_settings.config" in z.namelist()
        shutil.copy2(out_tmp, old)
    return f"OK {len(names)} objects on {summary['plate_count']} plate(s)"


def main() -> int:
    base = Path(find_drive_root()) / "04_MakerWorld_Models"
    want = {a.upper() for a in sys.argv[1:]}
    # Blitz kits only: MW_201..MW_224 (MW_225+ already holds unrelated non-blitz projects)
    folders = sorted(
        f for f in base.iterdir()
        if f.is_dir() and (m := re.match(r"^MW_(\d{3})_", f.name)) and 201 <= int(m.group(1)) <= 224
    )
    if want:
        folders = [f for f in folders if "_".join(f.name.split("_")[:2]).upper() in want]
    fails = 0
    for f in folders:
        try:
            msg = rebuild(f)
        except Exception as exc:  # keep going; report at end
            msg = f"FAIL {exc}"
        fails += msg.startswith("FAIL")
        print(f"{f.name}: {msg}", flush=True)
    print(f"Done: {len(folders) - fails}/{len(folders)} ok")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
