"""Unit tests for `cosplaydad.cad.long_prop_audit` and `pack_3mf` 0.20mm Standard defaults."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import manifold3d as mf
import pytest
import trimesh

from cosplaydad.cad import dfam
from cosplaydad.cad.long_prop_audit import (
    audit_assembled_long_prop,
    audit_long_prop_3mf,
    classify_prop_part_role,
    compare_spine_rods,
)
from cosplaydad.cad.pack_3mf import PLATE_PRESETS, QUALITY_PROFILES


def _write_synthetic_3mf(
    dst: Path,
    layer_height: str = "0.2",
    plate_name: str = "Plate 1 - Indigo Core",
    objects: list[tuple[str, dict[str, str], tuple[float, float, float]]] | None = None,
) -> Path:
    """Create a minimal valid Bambu-style `.3mf` archive for deterministic unit tests."""
    objs = objects or [
        ("03A_Forend_Core_Indigo", {"wall_loops": "4", "sparse_infill_density": "15%"}, (60.0, 45.0, 180.0)),
        ("03D_Alignment_KeyPeg_1", {"wall_loops": "5", "sparse_infill_density": "100%"}, (30.0, 13.0, 13.0)),
        ("01A_Stock_Shell_White", {"wall_loops": "3", "sparse_infill_density": "10%"}, (150.0, 50.0, 140.0)),
        ("06A_StarCore_Diffuser", {"wall_loops": "4", "sparse_infill_density": "0%"}, (90.0, 90.0, 25.0)),
    ]
    ps = {
        "printable_area": ["0x0", "256x0", "256x256", "0x256"],
        "printable_height": "256",
        "print_settings_id": f"{layer_height}mm Standard @BBL P2S",
        "layer_height": layer_height,
        "line_width": "0.42",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "no_brim",
        "brim_width": "0",
    }

    res_xml = []
    build_xml = []
    ms_objs = []
    ms_insts = []
    for idx, (nm, ov, dims) in enumerate(objs, start=1):
        box = trimesh.creation.box(extents=dims)
        box.apply_translation([dims[0] * 0.5 + 10.0, dims[1] * 0.5 + 10.0, dims[2] * 0.5])
        v_xml = "\n".join(f'          <vertex x="{v[0]:.3f}" y="{v[1]:.3f}" z="{v[2]:.3f}"/>' for v in box.vertices)
        t_xml = "\n".join(f'          <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}"/>' for f in box.faces)
        res_xml.append(
            f'    <object id="{idx}" type="model">\n'
            f'      <mesh>\n        <vertices>\n{v_xml}\n        </vertices>\n'
            f'        <triangles>\n{t_xml}\n        </triangles>\n      </mesh>\n    </object>'
        )
        build_xml.append(f'    <item objectid="{idx}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
        md_lines = [f'    <metadata key="name" value="{nm}"/>']
        for k, v in ov.items():
            md_lines.append(f'    <metadata key="{k}" value="{v}"/>')
        ms_objs.append(f'  <object id="{idx}">\n' + "\n".join(md_lines) + "\n  </object>")
        ms_insts.append(
            f'    <model_instance>\n      <metadata key="object_id" value="{idx}"/>\n'
            f'      <metadata key="instance_id" value="0"/>\n    </model_instance>'
        )

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        '  <resources>\n' + "\n".join(res_xml) + '\n  </resources>\n'
        '  <build>\n' + "\n".join(build_xml) + '\n  </build>\n</model>\n'
    )
    ms_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
        + "\n".join(ms_objs)
        + f'\n  <plate>\n    <metadata key="plater_id" value="1"/>\n'
        f'    <metadata key="plater_name" value="{plate_name}"/>\n'
        + "\n".join(ms_insts)
        + "\n  </plate>\n</config>\n"
    )
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr("Metadata/project_settings.config", json.dumps(ps))
        zf.writestr("Metadata/model_settings.config", ms_xml)
    return dst


def test_pack_3mf_defaults_to_020_standard() -> None:
    assert QUALITY_PROFILES["standard_020"]["layer_height"] == "0.2"
    assert "0.20mm Standard" in QUALITY_PROFILES["standard_020"]["print_settings_id"]
    assert PLATE_PRESETS["prop_spine_strong"]["wall_loops"] == "4"
    assert PLATE_PRESETS["prop_shell_light"]["sparse_infill_density"] == "10%"
    assert PLATE_PRESETS["connector_solid"]["sparse_infill_density"] == "100%"


def test_compare_spine_rods_catches_pvc_od_trap() -> None:
    res = compare_spine_rods(bore_diameter_mm=13.25, rod_length_mm=784.0)
    assert res["best_match"] is not None
    assert "Aluminum" in res["best_match"] or "Carbon" in res["best_match"]
    assert any("21.34" in t for t in res["pvc_traps"])
    pvc_row = next(c for c in res["candidates"] if "Schedule-40 PVC" in c["name"])
    assert pvc_row["fits_bore"] is False
    oak_row = next(c for c in res["candidates"] if "Oak / Maple" in c["name"])
    assert oak_row["fits_bore"] is True
    assert oak_row["recommended"] is True


def test_audit_long_prop_3mf_passes_balanced_020(tmp_path: Path) -> None:
    tmf = _write_synthetic_3mf(tmp_path / "good.3mf", layer_height="0.2")
    rep = audit_long_prop_3mf(tmf, prop_length_mm=1340.0, rod_bore_mm=13.25)
    assert rep["passed"] is True
    assert rep["failures"] == []
    assert rep["layer_height_mm"] == pytest.approx(0.2)
    assert rep["est_plastic_mass_g"] > 100.0


def test_audit_long_prop_3mf_flags_012_and_silk_pegs(tmp_path: Path) -> None:
    tmf = _write_synthetic_3mf(
        tmp_path / "bad.3mf",
        layer_height="0.12",
        plate_name="Plate 2 - Silk Champagne Gold",
        objects=[
            ("02A_Receiver_Halo_Frame", {"wall_loops": "3", "sparse_infill_density": "15%"}, (120.0, 50.0, 200.0)),
            ("02G_Alignment_KeyPeg_1", {"wall_loops": "3", "sparse_infill_density": "15%"}, (30.0, 13.0, 13.0)),
        ],
    )
    rep = audit_long_prop_3mf(tmf, prop_length_mm=1340.0)
    assert rep["passed"] is False
    joined = "\n".join(rep["failures"])
    assert "LAYER HEIGHT TOO FINE" in joined
    assert "SILK PLA CONNECTOR TRAP" in joined
    assert "WEAK CONNECTOR" in joined
    assert "UNDER-WALLED LOAD SPINE" in joined


def test_audit_assembled_long_prop_catches_overlap_and_shallow_peg() -> None:
    a = mf.Manifold.cube([50.0, 40.0, 40.0], center=False).translate([0.0, -20.0, -20.0])
    b = mf.Manifold.cube([50.0, 40.0, 40.0], center=False).translate([50.0, -20.0, -20.0])
    c_overlap = mf.Manifold.cube([50.0, 40.0, 40.0], center=False).translate([40.0, -20.0, -20.0])
    peg_good = mf.Manifold.cube([30.0, 12.0, 12.0], center=True).translate([50.0, 0.0, 0.0])
    peg_shallow = mf.Manifold.cube([30.0, 12.0, 12.0], center=True).translate([63.0, 0.0, 0.0])
    a_sock = a - peg_good
    b_sock = b - peg_good

    rep_ok = audit_assembled_long_prop(
        {"A": a_sock, "B": b_sock, "P": peg_good},
        peg_joints=[("A<->B", "P", "A", "B")],
        interference_pairs=[("A", "B")],
    )
    assert rep_ok["passed"] is True

    rep_bad = audit_assembled_long_prop(
        {"A": a, "B": b, "C": c_overlap, "P": peg_shallow},
        peg_joints=[("A<->B shallow", "P", "A", "B")],
        interference_pairs=[("A", "C")],
    )
    assert rep_bad["passed"] is False
    joined = "\n".join(rep_bad["failures"])
    assert "PART OVERLAP" in joined
    assert "SHALLOW PEG SOCKET" in joined


def test_dfam_and_autolab_lazy_exports() -> None:
    from cosplaydad.labs import autolab

    assert hasattr(dfam, "audit_long_prop_3mf")
    assert hasattr(autolab, "audit_long_prop_3mf")
    assert classify_prop_part_role("03D_Alignment_KeyPeg_1", 100.0, 5) == "connector"
    assert classify_prop_part_role("04A_Barrel_Rear_Takedown", 15.0, 4) == "spine"
    assert classify_prop_part_role("06A_StarCore_Diffuser", 0.0, 4) == "diffuser"
