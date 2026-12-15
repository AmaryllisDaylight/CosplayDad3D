#!/usr/bin/env python3
"""Packages the 4-part MW_80 Genshin Istaroth kit into a CLI-verified Bambu/OPC .3mf file."""
from __future__ import annotations

import json
import struct
import subprocess
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root

BAMBU_EXE = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")


def read_stl_indexed(stl_p: Path) -> tuple[np.ndarray, np.ndarray]:
    raw = stl_p.read_bytes()
    n = struct.unpack("<I", raw[80:84])[0]
    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    v_all = np.frombuffer(raw, dtype=dt, offset=84, count=n)["v"].reshape(-1, 3)
    vq = np.round(v_all.astype(np.float64) * 10000.0).astype(np.int64)
    _, idx_f, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    return v_all[idx_f], inv.reshape(-1, 3)


def mesh_xml_obj(obj_id: int, name: str, verts_a: np.ndarray, faces_a: np.ndarray) -> str:
    v_lines = "\n".join(f'     <vertex x="{v[0]:.4f}" y="{v[1]:.4f}" z="{v[2]:.4f}"/>' for v in verts_a)
    t_lines = "\n".join(f'     <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}"/>' for f in faces_a)
    return (
        f'  <object id="{obj_id}" name="{name}" type="model">\n'
        f'   <mesh>\n    <vertices>\n{v_lines}\n    </vertices>\n'
        f'    <triangles>\n{t_lines}\n    </triangles>\n   </mesh>\n  </object>'
    )


def main() -> None:
    drive_root = find_drive_root()
    proj_dir = drive_root / "04_MakerWorld_Models" / "MW_80_Genshin_Istaroth"
    final_dir = proj_dir / "05_Final_STL_Under500k"
    out_3mf = proj_dir / "06_Bambu_3MF_Profile" / "Genshin_Istaroth_4Part_Kit_Profile.3mf"
    out_3mf.parent.mkdir(parents=True, exist_ok=True)

    ref_mc = (
        drive_root
        / "06_Parametric_Suites"
        / "01_Hype_Chains_And_Warriors_Vault"
        / "Hype_Chain_Bail"
        / "01_Starter_3MF_And_Connector_STLs"
        / "Gators_Pendant_And_Bail_MultiColor.3mf"
    )
    with zipfile.ZipFile(ref_mc, "r") as zr:
        ct_bytes = zr.read("[Content_Types].xml")
        rels_bytes = zr.read("_rels/.rels")
        slice_bytes = zr.read("Metadata/slice_info.config")
        filseq_bytes = zr.read("Metadata/filament_sequence.json")
        ps_base = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))

    colors = ["#B8BCC4", "#C8EEFF"]  # Slot 1: Matte Grey Resin/PLA, Slot 2: Clear Translucent
    ps = json.loads(json.dumps(ps_base))
    for k, v in list(ps.items()):
        if isinstance(v, list) and len(v) == 2:
            ps[k] = [v[i % 2] for i in range(len(colors))]
    ps["filament_colour"] = colors
    ps["layer_height"] = "0.08"
    ps["wall_loops"] = "3"
    ps["sparse_infill_density"] = "15%"
    ps["sparse_infill_pattern"] = "gyroid"
    ps["enable_support"] = "1"
    ps["support_type"] = "tree(auto)"
    ps["support_on_build_plate_only"] = "1"
    ps_bytes = json.dumps(ps, indent=2).encode("utf-8")

    parts = [
        (1, 11, "Part1_Character_And_Base_Grey", 1, final_dir / "Genshin_Istaroth_Part1_Character_And_Base_GreyResin_mm.stl", (128.0, 128.0, 0.0), 1),
        (2, 12, "Part2_Transparent_Support_Clear", 2, final_dir / "Genshin_Istaroth_Part2_Transparent_Support_ClearResin_mm.stl", (65.0, 128.0, 0.0), 2),
        (3, 13, "Part3_Halo_Ring_Assembly", 1, final_dir / "Genshin_Istaroth_Part3_Halo_Ring_Assembly_mm.stl", (150.0, 95.0, 0.0), 2),
        (4, 14, "Part4_Ornaments_All5_Set", 1, final_dir / "Genshin_Istaroth_Part4_Ornaments_All5_Set_mm.stl", (145.0, 210.0, 0.0), 2),
    ]

    mesh_objs = []
    comp_objs = []
    build_items = []
    ms_objs = []
    plate1_inst = []
    plate2_inst = []
    cut_objs = []

    for mid, oid, name, ext, stl_p, (bx, by, bz), plate_id in parts:
        vv, ff = read_stl_indexed(stl_p)
        # Center XY around (0,0) in local object space so plate placement (bx, by) is clean
        cx = 0.5 * float(vv[:, 0].min() + vv[:, 0].max())
        cy = 0.5 * float(vv[:, 1].min() + vv[:, 1].max())
        vv_c = vv.copy()
        vv_c[:, 0] -= cx
        vv_c[:, 1] -= cy
        mesh_objs.append(mesh_xml_obj(mid, name, vv_c, ff))
        comp_objs.append(
            f'  <object id="{oid}" name="{name}" type="model">\n'
            f'   <components>\n    <component objectid="{mid}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>'
        )
        tx = bx if plate_id == 1 else (bx + 280.0)
        build_items.append(f'  <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {tx:.1f} {by:.1f} {bz:.1f}" printable="1"/>')
        ms_objs.append(
            f'  <object id="{oid}">\n'
            f'    <metadata key="name" value="{name}"/>\n'
            f'    <metadata key="extruder" value="{ext}"/>\n'
            f'    <metadata face_count="{len(ff)}"/>\n'
            f'    <part id="{mid}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
            f'      <metadata key="name" value="{name}"/>\n'
            f'      <metadata key="extruder" value="{ext}"/>\n'
            f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
            f'      <mesh_stat face_count="{len(ff)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
            f'    </part>\n  </object>'
        )
        inst_xml = (
            f'    <model_instance>\n'
            f'      <metadata key="object_id" value="{oid}"/>\n'
            f'      <metadata key="instance_id" value="0"/>\n'
            f'      <metadata key="identify_id" value="{oid * 10}"/>\n'
            f'    </model_instance>'
        )
        if plate_id == 1:
            plate1_inst.append(inst_xml)
        else:
            plate2_inst.append(inst_xml)
        cut_objs.append(f' <object id="{oid}"><cut_id id="0" check_sum="1" connectors_cnt="0"/></object>')

    model_3d_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">\n'
        ' <metadata name="Application">BambuStudio-02.08.02.61</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        ' <metadata name="Title">Genshin_Istaroth_4Part_Kit</metadata>\n'
        ' <metadata name="Designer">@CosplayDad3D</metadata>\n'
        ' <resources>\n'
        '  <basematerials id="10">\n'
        '   <base name="Grey_Resin_Or_PLA" displaycolor="#B8BCC4FF"/>\n'
        '   <base name="Clear_Translucent" displaycolor="#C8EEFFFF"/>\n'
        '  </basematerials>\n'
        + "\n".join(mesh_objs) + "\n"
        + "\n".join(comp_objs) + "\n"
        ' </resources>\n <build>\n'
        + "\n".join(build_items) + "\n"
        ' </build>\n</model>\n'
    )

    ms_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
        + "\n".join(ms_objs) + "\n"
        '  <plate>\n    <metadata key="plater_id" value="1"/>\n    <metadata key="plater_name" value="Plate1_Character_And_Base"/>\n    <metadata key="locked" value="false"/>\n'
        + "\n".join(plate1_inst) + "\n  </plate>\n"
        '  <plate>\n    <metadata key="plater_id" value="2"/>\n    <metadata key="plater_name" value="Plate2_Halo_Support_And_Ornaments"/>\n    <metadata key="locked" value="false"/>\n'
        + "\n".join(plate2_inst) + "\n  </plate>\n"
        '</config>\n'
    )
    cut_xml = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_objs) + "\n</objects>\n"

    with tempfile.TemporaryDirectory() as td:
        stage_3mf = Path(td) / "stage_mw80.3mf"
        with zipfile.ZipFile(stage_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
            zout.writestr("[Content_Types].xml", ct_bytes)
            zout.writestr("_rels/.rels", rels_bytes)
            zout.writestr("3D/3dmodel.model", model_3d_xml.encode("utf-8"))
            zout.writestr("Metadata/project_settings.config", ps_bytes)
            zout.writestr("Metadata/model_settings.config", ms_xml.encode("utf-8"))
            zout.writestr("Metadata/slice_info.config", slice_bytes)
            zout.writestr("Metadata/filament_sequence.json", filseq_bytes)
            zout.writestr("Metadata/cut_information.xml", cut_xml.encode("utf-8"))
        if BAMBU_EXE.exists():
            res = subprocess.run([str(BAMBU_EXE), "--export-3mf", str(out_3mf), str(stage_3mf)], capture_output=True, text=True)
            if res.returncode != 0 or not out_3mf.exists():
                raise RuntimeError(f"Bambu CLI 3MF verification failed: {res.returncode} {res.stderr}")
            print(f"[Verified Native 3MF] {out_3mf.name} ({round(out_3mf.stat().st_size/1e6, 2)} MB, CLI returncode=0)")
        else:
            import shutil
            shutil.copy2(stage_3mf, out_3mf)
            print(f"[Saved OPC 3MF] {out_3mf.name}")


if __name__ == "__main__":
    main()
