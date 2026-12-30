"""Tests for promoted filename hygiene, R&D lab prefix stripping, and end-to-end wiring."""
from pathlib import Path
import zipfile

import pytest

from cosplaydad.publishing import audit_rules_v2, crosspost_packager, ferrari_packager, reality_audit, terrain_promote
from cosplaydad.publishing.filename_hygiene import (
    check_promoted_filename_hygiene,
    sanitize_promoted_filename,
    strip_internal_lab_prefix,
)
from cosplaydad.seo.mw_seo_engine import detect_is_grimdad


def test_strip_and_sanitize_internal_lab_prefix():
    assert strip_internal_lab_prefix("v2_02_path_a_shutter_frontC.stl") == "shutter_frontC.stl"
    assert strip_internal_lab_prefix("E01_PathA_Foldable_Bell_Tower_P2S.3mf") == "Foldable_Bell_Tower_P2S.3mf"
    assert strip_internal_lab_prefix("K15_r3_hinged_walls.stl") == "hinged_walls.stl"
    assert strip_internal_lab_prefix("IB09_c5_Boiler_Walls_L.stl") == "Boiler_Walls_L.stl"
    assert sanitize_promoted_filename("IB09_c5_Boiler_Walls_L.stl", "MW_510E") == "MW_510E_Boiler_Walls_L.stl"
    assert sanitize_promoted_filename("IB02_Ground_L_Walls.stl", "MW_510A") == "MW_510A_Ground_L_Walls.stl"
    assert (
        strip_internal_lab_prefix("MW_508A_Foldable_Gothic_Cathedral_P2S.3mf")
        == "MW_508A_Foldable_Gothic_Cathedral_P2S.3mf"
    )
    assert sanitize_promoted_filename("v2_02_path_a_hinged_walls.stl", "MW_508A") == "MW_508A_hinged_walls.stl"
    assert (
        sanitize_promoted_filename("MW_508A_hinged_walls.stl", "MW_508A")
        == "MW_508A_hinged_walls.stl"
    )


def test_hygiene_blocks_leaked_lab_codes_subfolders_audits_and_dead_umbrella(tmp_path: Path):
    models = tmp_path / "04_MakerWorld_Models"
    # Stale un-lettered umbrella next to lettered model
    (models / "MW_508_Old_Umbrella").mkdir(parents=True)
    m = models / "MW_508A_FoldForge_Gothic_Cathedral_Transept"
    (m / "06_Bambu_3MF_Profile" / "Individual_Single_Piece_3MFs").mkdir(parents=True)
    (m / "05_Final_STL_Under500k").mkdir(parents=True)

    (m / "06_Bambu_3MF_Profile" / "V2_02_PathA_Foldable_P2S.3mf").write_bytes(b"zip")
    (m / "06_Bambu_3MF_Profile" / "V2_02_PathA_Foldable_P2S_PlateAudit_3D.jpg").write_bytes(b"jpg")
    (m / "06_Bambu_3MF_Profile" / "Individual_Single_Piece_3MFs" / "K15_solo_wall.3mf").write_bytes(b"zip")
    (m / "06_Bambu_3MF_Profile" / "MW_508B_Shutters_Only_A1M.3mf").write_bytes(b"zip")
    (m / "05_Final_STL_Under500k" / "e01_path_a_walls.stl").write_bytes(b"stl")

    issues = check_promoted_filename_hygiene(m)
    joined = "\n".join(issues)
    assert "V2_02_PathA_Foldable_P2S.3mf" in joined
    assert "V2_02_PathA_Foldable_P2S_PlateAudit_3D.jpg" in joined
    assert "K15_solo_wall.3mf" in joined
    assert "wrong model code" in joined
    assert "e01_path_a_walls.stl" in joined
    assert "MW_508_Old_Umbrella" in joined


def test_hygiene_passes_clean_mw508a_and_combined_multi_variant_plate(tmp_path: Path):
    models = tmp_path / "04_MakerWorld_Models"
    m = models / "MW_508A_FoldForge_Gothic_Cathedral_Transept"
    (m / "06_Bambu_3MF_Profile").mkdir(parents=True)
    (m / "05_Final_STL_Under500k").mkdir(parents=True)

    (m / "06_Bambu_3MF_Profile" / "MW_508A_Foldable_Gothic_Cathedral_P2S.3mf").write_bytes(b"zip")
    (m / "06_Bambu_3MF_Profile" / "MW_508A_Foldable_Gothic_Cathedral_P2S_PlateAudit_3D.jpg").write_bytes(b"jpg")
    (m / "06_Bambu_3MF_Profile" / "MW_508A_Shutters_Only_A1M.3mf").write_bytes(b"zip")
    (m / "05_Final_STL_Under500k" / "MW_508A_hinged_walls.stl").write_bytes(b"stl")
    assert check_promoted_filename_hygiene(m) == []

    # Shared multi-variant Combined plate referencing parent base code MW_311 inside MW_311B is allowed
    m311b = models / "MW_311B_Asuka_Headset"
    (m311b / "06_Bambu_3MF_Profile").mkdir(parents=True)
    (m311b / "06_Bambu_3MF_Profile" / "MW_311_Combined_Rei_And_Asuka_P2S.3mf").write_bytes(b"zip")
    assert check_promoted_filename_hygiene(m311b) == []


def test_wired_into_reality_audit_v1_and_audit_rules_v2(tmp_path: Path):
    models = tmp_path / "04_MakerWorld_Models"
    m = models / "MW_508A_FoldForge_Gothic_Cathedral_Transept"
    mwr = m / "MakerWorld_Ready"
    mwr.mkdir(parents=True)
    (m / "05_Final_STL_Under500k").mkdir(parents=True)
    (m / "05_Final_STL_Under500k" / "V2_02_PathA_walls.stl").write_bytes(b"stl")

    # v1 `cd3d audit` (`reality_audit.audit_makerworld_package`) MUST run promoted filename hygiene
    rep_v1 = reality_audit.audit_makerworld_package(m, thumb_out=tmp_path / "t.png", drive_root=tmp_path)
    v1_rows = [r for r in rep_v1.rows if r.check == "Promoted filename hygiene"]
    assert len(v1_rows) == 1
    assert v1_rows[0].status == "FAIL"
    assert "V2_02_PathA_walls.stl" in v1_rows[0].actual_value

    # v2 `cd3d audit --v2` (`audit_rules_v2.audit_package_v2`) MUST run promoted filename hygiene
    rep_v2 = audit_rules_v2.audit_package_v2(m, drive_root=tmp_path, catalog=audit_rules_v2.CatalogIndex())
    v2_rows = [f for f in rep_v2.findings if f.rule_id == "promoted_filename_hygiene"]
    assert len(v2_rows) == 1
    assert v2_rows[0].status == "FAIL"
    assert "V2_02_PathA_walls.stl" in v2_rows[0].actual_value


def test_terrain_promote_lettered_mw5xx_next_id_and_fail_closed_umbrella(tmp_path: Path, monkeypatch):
    # Regression test: `_find_next_open_mw5xx` MUST NOT crash on lettered folders like MW_508A
    mw_root = tmp_path / "04_MakerWorld_Models"
    (mw_root / "MW_500_Test").mkdir(parents=True)
    (mw_root / "MW_508A_FoldForge_Gothic_Cathedral_Transept").mkdir(parents=True)
    (mw_root / "MW_508B_FoldForge_Gothic_Corner_Ruin").mkdir(parents=True)
    assert terrain_promote._find_next_open_mw5xx(tmp_path) == "MW_501"

    # Verify fail-closed hygiene gate runs inside `promote_terrain_kit` (blocks stale umbrella folder!)
    (mw_root / "MW_509_Stale_Umbrella").mkdir(parents=True)
    gd_round = tmp_path / "Grim Dark" / "F99_Demo" / "r1"
    (gd_round / "parts").mkdir(parents=True)
    # Create a tiny valid binary STL (1 triangle) & dummy 3mf
    stl_bytes = b"\x00" * 80 + (1).to_bytes(4, "little") + b"\x00" * 50
    part_stl = gd_round / "parts" / "V2_02_PathA_wall.stl"
    part_stl.write_bytes(stl_bytes)
    src_3mf = gd_round / "V2_02_PathA_Demo_P2S.3mf"
    with zipfile.ZipFile(src_3mf, "w") as zf:
        zf.writestr("Metadata/project_settings.config", "{}")
        zf.writestr("Metadata/model_settings.config", "<config></config>")
    src_jpg = gd_round / "V2_02_PathA_Demo_P2S_PlateAudit_3D.jpg"
    src_jpg.write_bytes(b"jpg")

    fake_vault = {
        "kits": [
            {
                "id": "F99",
                "title": "Foldable Gothic Demo Ruin",
                "series": "FoldForge",
                "slug": "foldable_gothic_demo_ruin",
                "round": "r1",
                "pro_score": 9.0,
                "status": "READY",
                "foldable": True,
                "round_dir": str(gd_round),
                "part_stl_paths": [str(part_stl)],
                "standalone_3mf": str(src_3mf),
                "plate_audit_3d_jpg": str(src_jpg),
            }
        ]
    }
    monkeypatch.setattr(terrain_promote, "scan_terrain_vault", lambda d: fake_vault)
    with pytest.raises(ValueError, match="Promoted filename hygiene check FAILED"):
        terrain_promote.promote_terrain_kit("F99", mw_id="MW_509A", drive_root=tmp_path, run_sync=False)


def test_lettered_mw5xx_grimdad_detection_across_all_modules():
    assert audit_rules_v2._MW5XX_RE.search("MW_508A_FoldForge_Gothic_Cathedral_Transept")
    assert ferrari_packager.MW5XX_RE.match("MW_508A_FoldForge_Gothic_Cathedral_Transept")
    assert crosspost_packager._MW5XX_RE.search("MW_508B_FoldForge_Gothic_Corner_Ruin")
    assert detect_is_grimdad(package_name="MW_508A_FoldForge_Gothic_Cathedral_Transept")
    assert terrain_promote._MW5XX_RE.match("MW_508A")
