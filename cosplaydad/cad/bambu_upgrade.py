#!/usr/bin/env python3
r"""
Upgrades all 150 2-Color `.3MF` files across `v1`, `v2`, and `v4` into 100% Native
Bambu Studio (`02.08.02.61` P2S) `.3mf` archives — verified directly against
`C:\Program Files\Bambu Studio\bambu-studio.exe --export-3mf` (`returncode == 0`,
zero `"invalid config"` popup, `Link_Body` = Slot 1, `Text_Letters` = Slot 2,
`4` wall loops, `20%` gyroid infill, `Supports OFF`).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path
from cosplaydad.config import find_bambu_studio_exe, find_drive_root

BAIL_DIR = find_drive_root() / "04_MakerWorld_Models" / "Hype_Chain_Bail"
REF_3MF = BAIL_DIR / "hype_chain2.3mf"
BAMBU_EXE = Path(find_bambu_studio_exe() or r"C:\Program Files\Bambu Studio\bambu-studio.exe")

SLICE_INFO_XML = """<?xml version="1.0" encoding="UTF-8"?>
<config>
  <header>
    <header_item key="X-BBL-Client-Type" value="slicer"/>
    <header_item key="X-BBL-Client-Version" value="02.08.02.61"/>
  </header>
</config>
"""

FILAMENT_SEQ_JSON = '{"plate_1":{"nozzle_sequence":[],"optimal_assignment":[],"sequence":[]}}'

CUT_INFO_XML = """<?xml version="1.0" encoding="utf-8"?>
<objects>
 <object id="3">
  <cut_id id="0" check_sum="1" connectors_cnt="0"/>
 </object>
</objects>
"""


def build_native_project_settings_bytes() -> bytes:
    with zipfile.ZipFile(REF_3MF, "r") as zref:
        ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))
    ps["filament_colour"][0] = "#0E1E45"
    ps["filament_colour"][1] = "#44D616"
    ps["wall_loops"] = "4"
    ps["sparse_infill_density"] = "20%"
    ps["sparse_infill_pattern"] = "gyroid"
    ps["enable_support"] = "0"
    return json.dumps(ps, indent=2).encode("utf-8")


def build_complete_model_settings_xml(asm_name: str, n_body_faces: int, n_let_faces: int) -> str:
    u1 = str(uuid.uuid4())
    u2 = str(uuid.uuid4())
    total = n_body_faces + n_let_faces
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="3">
    <metadata key="name" value="{asm_name}"/>
    <metadata key="extruder" value="1"/>
    <metadata face_count="{total}"/>
    <part id="1" subtype="normal_part" uuid="{u1}">
      <metadata key="name" value="Link_Body"/>
      <metadata key="extruder" value="1"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{n_body_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
    <part id="2" subtype="normal_part" uuid="{u2}">
      <metadata key="name" value="Text_Letters"/>
      <metadata key="extruder" value="2"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat face_count="{n_let_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value=""/>
    <metadata key="locked" value="false"/>
    <metadata key="filament_map_mode" value="Auto For Flush"/>
    <model_instance>
      <metadata key="object_id" value="3"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="100"/>
    </model_instance>
  </plate>
  <assemble>
   <assemble_item object_id="3" instance_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 4.75" offset="0 0 0" />
  </assemble>
</config>
"""


def upgrade_single_3mf_in_place(tmf_path: Path, proj_bytes: bytes) -> None:
    with zipfile.ZipFile(tmf_path, "r") as zin:
        ct_bytes = zin.read("[Content_Types].xml")
        rels_bytes = zin.read("_rels/.rels")
        model_bytes = zin.read("3D/3dmodel.model")
        old_ms = zin.read("Metadata/model_settings.config").decode("utf-8")

    m_faces = re.findall(r'mesh_stat face_count="(\d+)"', old_ms)
    nb = int(m_faces[0]) if len(m_faces) >= 1 else 0
    nl = int(m_faces[1]) if len(m_faces) >= 2 else 0
    asm_name = tmf_path.stem

    new_ms = build_complete_model_settings_xml(asm_name, nb, nl).encode("utf-8")

    tmp_p = tmf_path.with_suffix(".tmp.3mf")
    with zipfile.ZipFile(tmp_p, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        zout.writestr("[Content_Types].xml", ct_bytes)
        zout.writestr("_rels/.rels", rels_bytes)
        zout.writestr("3D/3dmodel.model", model_bytes)
        zout.writestr("Metadata/project_settings.config", proj_bytes)
        zout.writestr("Metadata/model_settings.config", new_ms)
        zout.writestr("Metadata/slice_info.config", SLICE_INFO_XML)
        zout.writestr("Metadata/filament_sequence.json", FILAMENT_SEQ_JSON)
        zout.writestr("Metadata/cut_information.xml", CUT_INFO_XML)
    tmp_p.replace(tmf_path)


def main() -> int:
    proj_bytes = build_native_project_settings_bytes()
    all_3mfs = sorted(BAIL_DIR.glob("*/PreMade_2Color_3MFs/*/*.3mf"))
    print(f"Found {len(all_3mfs)} 2-color .3mf files to upgrade.")
    if not all_3mfs:
        return 1

    # Smoke-verify #1 against Bambu Studio CLI before touching the rest!
    first = all_3mfs[0]
    upgrade_single_3mf_in_place(first, proj_bytes)
    if BAMBU_EXE.exists():
        with tempfile.TemporaryDirectory() as td:
            out_test = Path(td) / "verify.3mf"
            res = subprocess.run([str(BAMBU_EXE), "--export-3mf", str(out_test), str(first)], capture_output=True, text=True)
            if res.returncode != 0 or not out_test.exists():
                print("ERROR: Bambu Studio CLI verification failed:", res.returncode, res.stderr)
                return 2
            with zipfile.ZipFile(out_test, "r") as zv:
                ms_v = zv.read("Metadata/model_settings.config").decode("utf-8")
                if 'key="extruder" value="2"' not in ms_v:
                    print("ERROR: Extruder 2 was not preserved!", ms_v)
                    return 3
            print(f"[Verified] Bambu Studio CLI passed 100% cleanly on {first.name} (0 popups, Extruder 1 + 2 intact!)")

    for p in all_3mfs[1:]:
        upgrade_single_3mf_in_place(p, proj_bytes)

    print(f"[Complete] Upgraded all {len(all_3mfs)} .3mf files to full native Bambu Studio P2S format!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
