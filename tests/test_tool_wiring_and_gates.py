"""Regression tests verifying end-to-end tool wiring, firewall guards, and GrimDad/CAD gates."""

from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path

import docx
import manifold3d as mf
import trimesh
from PIL import Image, ImageDraw

from cosplaydad.cad import core, dfam, motifs, pack_3mf, parts, plate_audit, sculpt
from cosplaydad.cad.parts import foldforge_kinematics
from cosplaydad.labs.autolab.pipelines import TerrainPipelineConfig
from cosplaydad.media import cover_style_engine as cse
from cosplaydad.publishing import reality_audit, terrain_promote, url_stamper


def test_url_stamper_strips_retired_accessories_card_on_mirror(tmp_path: Path) -> None:
    hub = tmp_path / "MakerWorld_Bio_Link_Hub_Preview.html"
    hub.write_text(
        """<!DOCTYPE html>
<html><body>
  <a class="btn" href="https://makerworld.com/en/@CosplayDad3D">Profile</a>
  <a class="btn" href="accessories.html">
    <div class="btn-title">Cosplay Accessories</div>
  </a>
  <a class="btn" href="https://makerworld.com/en/models/12345">Good Model</a>
</body></html>""",
        encoding="utf-8",
    )
    ws = tmp_path / "ws"
    (ws / "pwa_public").mkdir(parents=True)
    out = url_stamper._mirror_hub_html_to_pwa(hub, ws)
    assert out is not None and out.is_file()
    txt = out.read_text(encoding="utf-8")
    assert "accessories.html" not in txt
    assert "/analytics.js" in txt
    assert "Good Model" in txt


def test_parts_submodules_and_role_facades_complete() -> None:
    parts_dir = Path(parts.__file__).resolve().parent
    actual_mods = {p.stem for p in parts_dir.glob("*.py") if p.stem != "__init__"}
    actual_pkgs = {p.name for p in parts_dir.iterdir() if p.is_dir() and (p / "__init__.py").is_file()}
    expected = actual_mods | actual_pkgs

    assert expected.issubset(set(parts._SUBMODULES)), f"Missing from parts._SUBMODULES: {expected - set(parts._SUBMODULES)}"
    assert expected.issubset(set(parts.__all__)), f"Missing from parts.__all__: {expected - set(parts.__all__)}"
    assert set(parts._SYMBOL_TO_MODULE).issubset(set(parts.__all__))

    # Newly wired tools resolve cleanly through role facades
    assert callable(dfam.audit_3mf_bambu_warnings)
    assert callable(dfam.ensure_bambu_zero_floating_regions)
    assert callable(dfam.build_hidden_interior_pip_hinge)
    assert callable(dfam.build_drop_lock_v2_boss)
    assert hasattr(motifs.gothic_stone_craft, "gothic_arch_polygon_xz")
    assert hasattr(sculpt.openvdb_stone_sculpt, "sculpt_manifold_openvdb")
    assert hasattr(sculpt.industrial_surface_craft, "sculpt_industrial_openvdb")
    assert callable(core.export_watertight_stl)


def test_foldforge_kinematics_builders_watertight() -> None:
    even_m, odd_m = foldforge_kinematics.build_hidden_interior_pip_hinge(
        0.0, 0.0, total_h_mm=70.0, n_knuckles=5
    )
    assert even_m.status() == mf.Error.NoError and even_m.volume() > 500.0
    assert odd_m.status() == mf.Error.NoError and odd_m.volume() > 500.0
    assert (even_m ^ odd_m).volume() < 1e-4

    boss = foldforge_kinematics.build_drop_lock_v2_boss()
    cutter = foldforge_kinematics.build_drop_lock_v2_socket_cutter()
    assert boss.status() == mf.Error.NoError and boss.volume() > 20.0
    assert cutter.status() == mf.Error.NoError and cutter.volume() > boss.volume()


def test_pack_3mf_strips_per_object_enable_support_zero_on_support_free_kits(tmp_path: Path) -> None:
    stl_p = tmp_path / "cube.stl"
    box = trimesh.creation.box(extents=(30.0, 30.0, 20.0))
    box.apply_translation([0.0, 0.0, 10.0])
    box.export(stl_p)

    out_3mf = tmp_path / "terrain_support_free.3mf"
    pack_3mf.pack_single_plate_stls(
        [stl_p],
        out_3mf,
        title="Support Free Terrain Test",
        preset="terrain_standard",
        run_audit=False,
    )
    assert out_3mf.is_file()
    with zipfile.ZipFile(out_3mf, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        ms = zf.read("Metadata/model_settings.config").decode("utf-8")
    assert str(ps.get("enable_support")) == "0"
    assert 'key="enable_support"' not in ms

    rep = plate_audit.audit_3mf(out_3mf, render_3d=False, run_slicer_qa=False)
    assert rep["passed"] is True
    assert rep["long_prop_recommended"] is False


def test_cover_style_engine_grimdad_brand_mode(tmp_path: Path) -> None:
    # Create a synthetic dark-studio hero photo + transparent blue GrimDad wordmark PNG
    src = tmp_path / "terrain_hero.jpg"
    im = Image.new("RGB", (2400, 1800), (14, 18, 26))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([700, 220, 1700, 1380], radius=30, fill=(130, 136, 146))
    im.save(src, quality=95)

    wm = tmp_path / "grimdad_wm.png"
    wm_im = Image.new("RGBA", (600, 160), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wm_im)
    wd.rounded_rectangle([10, 10, 590, 150], radius=16, fill=(70, 140, 220, 255))
    wm_im.save(wm)

    spec = cse.CoverSpec(
        model_id="MW_502",
        model_name="Industrial Scatter",
        category="mini_utility",
        layout="three_quarter",
        src_path=str(src),
        badge_text="",
        title_text="",
        sub_text="",
        brand="grimdad",
        grimdad_wordmark_png=str(wm),
        auto_fit_hero_height=True,
        target_hero_height_frac=0.78,
    )
    web = cse.render_cover(spec, size=(2400, 1800))
    app = cse.render_cover(spec, size=(1800, 2400))
    assert web.size == (2400, 1800)
    assert app.size == (1800, 2400)


def test_terrain_promote_enforces_grimdad_and_exclusive_off() -> None:
    t1 = terrain_promote.format_grimdad_title("Industrial Pipes & Drums 10-Piece Scatter Pack")
    assert len(t1) <= 50
    assert t1.endswith("| GrimDad")
    assert terrain_promote.format_grimdad_title(t1) == t1

    tags = terrain_promote.ensure_grimdad_tags([f"tag{i}" for i in range(10)])
    assert len(tags) == 10
    assert "grimdad" in tags

    md = terrain_promote._build_model_listing_md(
        mw_id="MW_509",
        folder_name="MW_509_Test_Bunker",
        kit={"id": "K99", "series": "Wave 2", "round": "r1", "pro_score": 8.6},
        title="Armored Gothic Bunker Ruin 28mm",
        alt_titles=["Gothic Ruin Bunker 28mm"],
        tags=["tabletop terrain", "wargaming terrain", "gothic ruin", "28mm terrain", "32mm terrain", "support free", "scenery", "bunker", "miniatures", "rpg"],
        part_metrics=[{"filename": "01_Bunker.stl", "dims_mm": (120.0, 100.0, 80.0), "faces": 12000, "volume_cm3": 45.0, "est_pla_g": 42.0, "watertight": True}],
        tmf_name="MW_509_Bunker_P2S.3mf",
        tmf_truth={"summary": {}},
        printed_verified=False,
        individual_3mf_count=4,
    )
    assert "| GrimDad" in md
    assert "grimdad" in md.lower()
    assert "Exclusive Model Program = OFF" in md
    assert "Exclusive Model Program = ON" not in md
    assert terrain_promote.GRIMDAD_COLLECTION_URL in md
    assert "NEVER upload these to MakerWorld" in md


def test_reality_audit_enforces_exclusive_off_and_grimdad_mw5xx(tmp_path: Path) -> None:
    pkg = tmp_path / "MW_508_Test_Terrain"
    mwr = pkg / "MakerWorld_Ready"
    mwr.mkdir(parents=True)
    box = trimesh.creation.box(extents=(100.0, 80.0, 60.0))
    box.export(mwr / "Bunker.stl")
    ps = {
        "layer_height": "0.2",
        "initial_layer_print_height": "0.2",
        "print_settings_id": "0.20mm Standard @BBL P2S",
        "wall_loops": "2",
        "sparse_infill_density": "8%",
        "sparse_infill_pattern": "lightning",
        "enable_support": "0",
        "brim_type": "no_brim",
        "brim_width": "5",
        "filament_type": ["PLA"],
        "filament_settings_id": ["Bambu PLA Basic @BBL P2S"],
        "printer_model": "Bambu Lab P2S",
        "printer_settings_id": "Bambu Lab P2S 0.4 nozzle",
        "curr_bed_type": "Textured PEI Plate",
    }
    ms = f"""<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="2"><metadata key="name" value="Bunker"/><metadata key="extruder" value="1"/><metadata face_count="{len(box.faces)}"/></object>
  <plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value="Plate 1"/></plate>
</config>"""
    with zipfile.ZipFile(mwr / "Bunker.3mf", "w") as z:
        z.writestr("Metadata/project_settings.config", json.dumps(ps))
        z.writestr("Metadata/model_settings.config", ms)

    # Bad doc: Exclusive=ON and missing '| GrimDad' + missing 'grimdad' tag -> MUST FAIL both gates!
    d = docx.Document()
    d.add_paragraph("Option 1 [28/50 chars]: Gothic Ruin Bunker 28mm Pack")
    d.add_paragraph("Category: Miniatures > Architecture")
    d.add_paragraph("Tags: tabletop terrain, wargaming terrain, gothic ruin, 28mm terrain, 32mm terrain, support free, scenery, bunker, miniatures, rpg")
    d.add_paragraph("AIGC = NO | Exclusive Model Program = ON (ELIGIBLE)")
    d.save(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    rep_bad = reality_audit.audit_makerworld_package(pkg, thumb_out=tmp_path / "t1.png", drive_root=tmp_path)
    by_bad = {r.check: r.status for r in rep_bad.rows}
    assert by_bad["AIGC"] == "FAIL"
    assert by_bad["GrimDad sub-brand (MW_5XX)"] == "FAIL"

    # Good doc: Exclusive=OFF + '| GrimDad' title + 'grimdad' tag -> BOTH PASS!
    d2 = docx.Document()
    d2.add_paragraph("Option 1 [38/50 chars]: Gothic Ruin Bunker 28mm | GrimDad")
    d2.add_paragraph("Category: Miniatures > Architecture")
    d2.add_paragraph("Tags: tabletop terrain, wargaming terrain, gothic ruin, 28mm terrain, 32mm terrain, support free, scenery, bunker, miniatures, grimdad")
    d2.add_paragraph("AIGC = NO | Exclusive Model Program = OFF")
    d2.save(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    rep_ok = reality_audit.audit_makerworld_package(pkg, thumb_out=tmp_path / "t2.png", drive_root=tmp_path)
    by_ok = {r.check: r.status for r in rep_ok.rows}
    assert by_ok["AIGC"] == "PASS"
    assert by_ok["GrimDad sub-brand (MW_5XX)"] == "PASS"


def test_cli_slicer_and_autolab_surface_craft_wired() -> None:
    cfg = TerrainPipelineConfig(surface_craft="industrial_concrete")
    assert cfg.surface_craft == "industrial_concrete"

    r1 = subprocess.run([sys.executable, "-m", "cosplaydad.cli", "qa", "--slicer", "--help"], capture_output=True, text=True)
    assert r1.returncode == 0
    assert "floating-region" in r1.stdout.lower()

    r2 = subprocess.run([sys.executable, "-m", "cosplaydad.cli", "autolab", "build", "--help"], capture_output=True, text=True)
    assert r2.returncode == 0
    assert "--surface-craft" in r2.stdout


def test_bambu_cli_lock_reentrant_and_distinct_from_gpu_lock(tmp_path: Path, monkeypatch) -> None:
    from cosplaydad.cad import bambu_slice_qa, gpu_lock

    assert bambu_slice_qa.BAMBU_CLI_LOCK_PATH != gpu_lock.GPU_LOCK_PATH
    test_lock = tmp_path / "test_bambu_cli.lock"
    monkeypatch.setattr(bambu_slice_qa, "BAMBU_CLI_LOCK_PATH", test_lock)
    with bambu_slice_qa.acquire_bambu_cli_lock(timeout_s=10.0) as p1:
        assert p1 == test_lock
        assert test_lock.exists()
        with bambu_slice_qa.acquire_bambu_cli_lock(timeout_s=10.0) as p2:
            assert p2 == test_lock
    assert not test_lock.exists()
