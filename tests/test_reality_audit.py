"""Unit tests for Pre-Handoff Reality Audit Gate (`cosplaydad.publishing.reality_audit`)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from PIL import Image
import docx
import trimesh

from cosplaydad.publishing.reality_audit import (
    audit_cults3d_package,
    audit_instagram_package,
    audit_makerworld_package,
    parse_3mf_truth,
)


def _make_fake_3mf(path: Path, *, layer_height: str = "0.12", preset: str = "0.16mm High Quality @BBL P2S", support_style: str = "tree_hybrid", face_count: int = 12) -> None:
    ps = {
        "layer_height": layer_height,
        "initial_layer_print_height": "0.2",
        "print_settings_id": preset,
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": support_style,
        "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.2",
        "brim_type": "no_brim",
        "brim_width": "5",
        "filament_type": ["PLA"],
        "filament_settings_id": ["Bambu PLA Tough+ @BBL P2S"],
        "printer_model": "Bambu Lab P2S",
        "printer_settings_id": "Bambu Lab P2S 0.4 nozzle",
        "curr_bed_type": "Textured PEI Plate",
    }
    ms = f"""<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="2">
    <metadata key="name" value="TestBracer_StrapSlots"/>
    <metadata key="brim_type" value="outer_and_inner"/>
    <metadata key="brim_width" value="10"/>
    <metadata key="extruder" value="1"/>
    <metadata face_count="{face_count}"/>
  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="Plate 1"/>
  </plate>
</config>"""
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Metadata/project_settings.config", json.dumps(ps))
        z.writestr("Metadata/model_settings.config", ms)


def test_parse_3mf_reports_override_and_object_brim(tmp_path: Path) -> None:
    p = tmp_path / "test.3mf"
    _make_fake_3mf(p, layer_height="0.12", preset="0.16mm High Quality @BBL P2S", support_style="tree_hybrid")
    info = parse_3mf_truth(p)
    s = info["summary"]
    assert s["layer_height"] == "0.12"
    assert s["print_settings_id"] == "0.16mm High Quality @BBL P2S"
    assert s["support_style"] == "tree_hybrid"
    assert s["global_brim_type"] == "no_brim"
    assert s["object_brim_type"] == "outer_and_inner"
    assert s["object_brim_width"] == "10"


def test_parse_3mf_respects_per_object_overrides_and_zero_infill(tmp_path: Path) -> None:
    p = tmp_path / "thinwall.3mf"
    ps = {
        "layer_height": "0.12",
        "initial_layer_print_height": "0.2",
        "print_settings_id": "0.16mm High Quality @BBL P2S",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "no_brim",
        "brim_width": "5",
        "filament_type": ["PLA", "PLA"],
        "filament_settings_id": ["Bambu PLA Tough+ @BBL P2S", "Bambu PLA Basic @BBL P2S"],
        "printer_model": "Bambu Lab P2S",
        "printer_settings_id": "Bambu Lab P2S 0.4 nozzle",
        "curr_bed_type": "Textured PEI Plate",
    }
    ms = """<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="2">
    <metadata key="name" value="Ring1"/>
    <metadata key="extruder" value="1"/>
    <metadata key="layer_height" value="0.16"/>
    <metadata key="wall_loops" value="2"/>
    <metadata key="sparse_infill_density" value="0%"/>
    <metadata key="enable_support" value="0"/>
    <metadata key="brim_type" value="no_brim"/>
    <metadata face_count="12"/>
  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="Plate 1"/>
  </plate>
</config>"""
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("Metadata/project_settings.config", json.dumps(ps))
        z.writestr("Metadata/model_settings.config", ms)
    info = parse_3mf_truth(p)
    s = info["summary"]
    assert s["layer_height"] == "0.16"
    assert s["global_layer_height"] == "0.12"
    assert s["wall_loops"] == "2"
    assert s["sparse_infill_density"] == "0%"


def test_makerworld_audit_catches_bad_copy_and_a1_mini_math(tmp_path: Path) -> None:
    pkg = tmp_path / "MW_999_Test"
    mwr = pkg / "MakerWorld_Ready"
    mwr.mkdir(parents=True)
    # Tall 215mm box STL (12 faces)
    box = trimesh.creation.box(extents=(100.0, 80.0, 215.0))
    box.export(mwr / "TestBracer_StrapSlots_mm.stl")
    _make_fake_3mf(mwr / "Test_Profile.3mf", layer_height="0.12", support_style="tree_hybrid", face_count=len(box.faces))
    Image.new("RGB", (2400, 1800)).save(mwr / "01_Cover_Web_4x3_2400x1800.jpg")
    Image.new("RGB", (1800, 2400)).save(mwr / "02_Cover_App_3x4_1800x2400.jpg")

    d = docx.Document()
    d.add_paragraph("Option 1 [24/50 chars]: Genshin Test Cosplay Prop")
    d.add_paragraph("Category: Costumes & Accessories > Cosplay Props")
    d.add_paragraph("Tags: a, b, c, d, e, f, g, h, i, j, k, l, m, cosplaydad3d")
    d.add_paragraph("0.16 mm layers, 3 walls, 15% Gyroid, Organic Tree Supports (Build Plate Only), 10 mm brim, PLA, P2S, fits ~85% on A1 Mini.")
    d.save(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    rep = audit_makerworld_package(pkg, thumb_out=tmp_path / "thumb.png", drive_root=tmp_path)
    by_check = {r.check: r.status for r in rep.rows}
    assert by_check["Layer height"] == "FAIL"
    assert by_check["Support type/style"] == "FAIL"
    assert by_check["Model dimensions"] == "FAIL"  # 215 * 0.85 = 182.75 > 180
    assert by_check["Tag count"] == "FAIL"  # 14 tags + brand tag
    assert by_check["Category"] == "FAIL"  # invented taxonomy
    assert by_check["Title franchise check"] == "FAIL"  # Genshin in title
    assert rep.verdict == "BLOCKED"


def test_instagram_audit_requires_3x4_and_no_duplicate_slides(tmp_path: Path) -> None:
    igr = tmp_path / "Instagram_Ready"
    igr.mkdir()
    Image.new("RGB", (1440, 1800)).save(igr / "01_IG_Hero.jpg")  # 4:5 -> FAIL
    Image.new("RGB", (1440, 1920)).save(igr / "02_IG_A.jpg")
    Image.new("RGB", (1440, 1920)).save(igr / "02_IG_B.jpg")  # dup 02 -> FAIL
    rep = audit_instagram_package(tmp_path)
    by_check = {r.check: r.status for r in rep.rows}
    assert by_check["Instagram 3:4 carousel ratio"] == "FAIL"
    assert by_check["Slide numbering"] == "FAIL"
    assert rep.verdict == "BLOCKED"

    # Fix to clean 3:4
    (igr / "01_IG_Hero.jpg").unlink()
    (igr / "02_IG_B.jpg").unlink()
    Image.new("RGB", (1440, 1920)).save(igr / "01_IG_Hero_3x4.jpg")
    rep2 = audit_instagram_package(tmp_path)
    assert rep2.verdict == "READY"


def test_cults3d_nora_audit_catches_dashes_firewall_and_headers(tmp_path: Path) -> None:
    pkg = tmp_path / "VC_Test_Kit"
    pkg.mkdir()
    Image.new("RGB", (1600, 1200)).save(pkg / "01_Hero.jpg")  # not square -> FAIL
    (pkg / "SPEC_SHEET.txt").write_text("Price: $4.00 — 1 STL by CosplayDad3D", encoding="utf-8")
    box = trimesh.creation.box(extents=(10, 10, 10))
    stl_bytes = box.export(file_type="stl")
    # Put non-zero header bytes
    stl_bytes = b"CosplayDad3D_Header".ljust(80, b"\x00") + stl_bytes[80:]
    with zipfile.ZipFile(pkg / "VC_Test.zip", "w") as z:
        z.writestr("part1.stl", stl_bytes)

    rep = audit_cults3d_package(pkg)
    by_check = {r.check: r.status for r in rep.rows}
    assert by_check["Cults3D 1600x1600 square galleries"] == "FAIL"
    assert by_check["Nora zero em/en dashes"] == "FAIL"
    assert by_check["VelvetCaliper firewall strings"] == "FAIL"
    assert by_check["Zip STL count, zeroed headers & price"] == "FAIL"
    assert rep.verdict == "BLOCKED"


def test_makerworld_audit_supports_multiplate_overrides(tmp_path: Path) -> None:
    pkg = tmp_path / "MW_998_MultiPlate"
    mwr = pkg / "MakerWorld_Ready"
    mwr.mkdir(parents=True)
    box1 = trimesh.creation.box(extents=(140.0, 140.0, 21.0))
    box2 = trimesh.creation.box(extents=(84.0, 62.0, 191.0))
    box1.export(mwr / "Part1_Band.stl")
    box2.export(mwr / "Part2_Plume.stl")

    ps = {
        "layer_height": "0.16",
        "initial_layer_print_height": "0.2",
        "print_settings_id": "0.12mm High Quality @BBL P2S",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "tree_hybrid",
        "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.2",
        "brim_type": "no_brim",
        "brim_width": "5",
        "filament_type": ["PLA", "PLA"],
        "filament_settings_id": ["Bambu PLA Tough+ @BBL P2S", "Bambu PLA Basic @BBL P2S"],
        "printer_model": "Bambu Lab P2S",
        "printer_settings_id": "Bambu Lab P2S 0.4 nozzle",
        "curr_bed_type": "Textured PEI Plate",
    }
    ms = f"""<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="2">
    <metadata key="name" value="Part1_Band"/>
    <metadata key="extruder" value="1"/>
    <metadata key="wall_loops" value="4"/>
    <metadata key="sparse_infill_density" value="20%"/>
    <metadata key="enable_support" value="0"/>
    <metadata key="brim_type" value="no_brim"/>
    <metadata face_count="{len(box1.faces)}"/>
  </object>
  <object id="3">
    <metadata key="name" value="Part2_Plume"/>
    <metadata key="extruder" value="2"/>
    <metadata key="wall_loops" value="3"/>
    <metadata key="sparse_infill_density" value="0%"/>
    <metadata key="enable_support" value="1"/>
    <metadata key="brim_type" value="outer_only"/>
    <metadata key="brim_width" value="8"/>
    <metadata face_count="{len(box2.faces)}"/>
  </object>
  <plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value="Plate 1"/></plate>
  <plate><metadata key="plater_id" value="2"/><metadata key="plater_name" value="Plate 2"/></plate>
</config>"""
    with zipfile.ZipFile(mwr / "MultiPlate.3mf", "w") as z:
        z.writestr("Metadata/project_settings.config", json.dumps(ps))
        z.writestr("Metadata/model_settings.config", ms)

    d = docx.Document()
    d.add_paragraph("Option 1 [44/50 chars]: Anime Sprite Cosplay Hair Feathers Headband")
    d.add_paragraph("Category: Props & Cosplays > Costumes")
    d.add_paragraph("Tags: cosplay, hair feathers, headband, wig prop, anime, retro, costume, hollow, filament pin, painting")
    d.add_paragraph("AIGC = NO | Exclusive Model Program = OFF")
    d.add_heading("Bill of Materials (BOM)", level=2)
    d.add_paragraph("White PLA ~116 g, Dark PLA ~35 g. Hardware: NONE.")
    d.add_paragraph("--- START COPY ---")
    h = d.add_heading("", level=2)
    h.add_run("Print Settings").bold = True
    d.add_paragraph("")
    d.add_paragraph(
        "Bambu Lab P2S 2-plate profile at 0.16 mm layer height in PLA. "
        "Plate 1: 4 walls, 20% gyroid infill, no brim, zero supports. "
        "Plate 2: 3 walls, 0% infill, 8 mm outer brim, Tree (Hybrid) supports on build plate only."
    )
    d.add_paragraph("")
    d.add_paragraph("Slide feathers into headband.", style="List Number")
    d.add_paragraph("Lock with 1.75 mm filament snip.", style="List Number")
    d.add_paragraph("--- END COPY ---")
    d.save(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    rep = audit_makerworld_package(pkg, thumb_out=tmp_path / "thumb.png", drive_root=tmp_path)
    by_check = {r.check: r.status for r in rep.rows}
    assert by_check["Layer height"] == "PASS"
    assert by_check["Walls"] == "PASS"
    assert by_check["Infill %"] == "PASS"
    assert by_check["Infill pattern"] == "PASS"
    assert by_check["Support type/style"] == "PASS"
    assert by_check["Build-plate-only"] == "PASS"
    assert by_check["Brim"] == "PASS"
    assert by_check["Tag count"] == "PASS"
    assert by_check["Category"] == "PASS"
    assert by_check["AIGC"] == "PASS"
    assert by_check["Title franchise check"] == "PASS"
    assert by_check["Bill of Materials (BOM)"] == "PASS"
    assert by_check["Rich-text paste format"] == "PASS"

    # Flat plain-text description without BOM must FAIL both new gates!
    d_flat = docx.Document()
    d_flat.add_paragraph("Option 1 [44/50 chars]: Anime Sprite Cosplay Hair Feathers Headband")
    d_flat.add_paragraph("--- START COPY ---")
    d_flat.add_paragraph("Plain flat paragraph one.")
    d_flat.add_paragraph("Plain flat paragraph two.")
    d_flat.add_paragraph("--- END COPY ---")
    d_flat.save(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    rep_flat = audit_makerworld_package(pkg, thumb_out=tmp_path / "thumb.png", drive_root=tmp_path)
    by_flat = {r.check: r.status for r in rep_flat.rows}
    assert by_flat["Bill of Materials (BOM)"] == "FAIL"
    assert by_flat["Rich-text paste format"] == "FAIL"
    # Restore good docx for subsequent assertions
    d.save(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    # Now introduce a bogus 15% infill claim and confirm it STILL FAILS
    d.add_paragraph("Bonus note: 15% gyroid infill.")
    d.save(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    rep_bad = audit_makerworld_package(pkg, thumb_out=tmp_path / "thumb.png", drive_root=tmp_path)
    by_bad = {r.check: r.status for r in rep_bad.rows}
    assert by_bad["Infill %"] == "FAIL"

    # Real photo count gate: 3 photos must FAIL (require 4-5 real photos spanning >=3 distinct angles)
    for fn in ("03_RealLife_1_Hero.jpg", "04_RealLife_2_Side.jpg", "05_RealLife_3_PEI.jpg"):
        Image.new("RGB", (1800, 2400)).save(mwr / fn)
    rep_3 = audit_makerworld_package(pkg, thumb_out=tmp_path / "thumb.png", drive_root=tmp_path)
    assert {r.check: r.status for r in rep_3.rows}["Real photo angles"] == "FAIL"

    # Adding 4th distinct real photo flips automated count check from FAIL -> UNVERIFIED (awaiting visual angle audit)
    Image.new("RGB", (1800, 2400)).save(mwr / "05b_RealLife_4_Context.jpg")
    rep_4 = audit_makerworld_package(pkg, thumb_out=tmp_path / "thumb.png", drive_root=tmp_path)
    assert {r.check: r.status for r in rep_4.rows}["Real photo angles"] == "UNVERIFIED"
