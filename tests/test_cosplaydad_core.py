#!/usr/bin/env python3
"""
Core Architecture & Regression Suite (`tests/test_cosplaydad_core.py`)
======================================================================
Verifies the reorganized `cosplaydad` package:
1. Portable `cosplaydad.config` resolvers
2. Zero-breakage `cosplaydad.compat` legacy alias resolution & identity matching
3. All 9 promoted CAD Geometry SDK libs & 6 promoted Armor Forges import cleanly
4. Single Source of Truth `cosplaydad.catalog.store` & `exporters` on an isolated mock Drive
5. Unified `pack_3mf` presets, `render` presets, `ip_and_seo` guards, and `cd3d` CLI
"""

from __future__ import annotations

import importlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import cosplaydad
from cosplaydad import cli, config
from cosplaydad.cad import pack_3mf, render
from cosplaydad.catalog import exporters, store
from cosplaydad.compat import CANONICAL_MODULE_ALIASES
from cosplaydad.publishing import ip_and_seo


class TestCosplayDadPackageCore(unittest.TestCase):
    def test_workspace_root_and_config_resolvers(self) -> None:
        ws = config.find_workspace_root()
        self.assertTrue((ws / "pyproject.toml").exists())
        self.assertTrue((ws / "AGENTS.md").exists())
        self.assertTrue((ws / "cosplaydad" / "config.py").exists())

    def test_all_promoted_cad_sdk_libs_and_forges_import(self) -> None:
        promoted_libs = [
            "cosplaydad.cad.libs.cap_primitives",
            "cosplaydad.cad.libs.filigree_primitives",
            "cosplaydad.cad.libs.organic_morphogenesis",
            "cosplaydad.cad.libs.steampunk_clockwork",
            "cosplaydad.cad.libs.clockwork_horology",
            "cosplaydad.cad.libs.norse_knotwork",
            "cosplaydad.cad.libs.scifi_mecha",
            "cosplaydad.cad.libs.gothic_cathedral",
            "cosplaydad.cad.libs.celtic_knotwork_weave",
        ]
        promoted_forges = [
            "cosplaydad.cad.armor.embercore_v3_engine",
            "cosplaydad.cad.armor.v3_rule_grammar_forge",
            "cosplaydad.cad.armor.v4_organic_forge",
            "cosplaydad.cad.armor.v5_unified_switch_forge",
            "cosplaydad.cad.armor.mw49_druid_forge",
            "cosplaydad.cad.armor.v7_celtic_forge",
            "cosplaydad.cad.armor.v8_silhouette_forge",
        ]
        promoted_staff = [
            "cosplaydad.cad.staff.modular_staff_kit",
            "cosplaydad.cad.staff.wrapped_sections",
            "cosplaydad.cad.staff.armored_250mm_kernel",
        ]
        for mod_name in promoted_libs + promoted_forges + promoted_staff:
            mod = importlib.import_module(mod_name)
            self.assertIsNotNone(mod)

    def test_legacy_compat_aliases_resolve_to_exact_canonical_module(self) -> None:
        sample_aliases = [
            "path_config",
            "manifold_seal_utils",
            "cap_primitives_lib",
            "filigree_primitives_lib",
            "norse_knotwork_lib",
            "scifi_mecha_lib",
            "gothic_cathedral_lib",
            "celtic_knotwork_weave_lib",
            "cosplaydad_maker_mark",
            "cosplaydad_mask_buckle",
            "cover_style_engine",
            "emberstage_ingest",
            "build_makerworld_primed",
        ]
        for legacy_name in sample_aliases:
            target_name = CANONICAL_MODULE_ALIASES[legacy_name]
            legacy_mod = importlib.import_module(legacy_name)
            canonical_mod = importlib.import_module(target_name)
            self.assertIs(
                legacy_mod,
                canonical_mod,
                f"Expected `{legacy_name}` to alias `{target_name}` identically",
            )


class TestUnifiedCatalogStore(unittest.TestCase):
    def test_build_master_catalog_and_reconcile_live_links_on_mock_drive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            droot = Path(tmp)
            mw = droot / "04_MakerWorld_Models"
            (droot / "08_Instagram_Advertising_And_MakerWorld_Funnel").mkdir(parents=True)

            # 1. AL-locked model with live link (missing from pipeline_state.json -> should reconcile!)
            m1 = mw / "MW_49AL_Druid_Bracer"
            (m1 / "05_Final_STL_Under500k").mkdir(parents=True)
            (m1 / "05_Final_STL_Under500k" / "druid.stl").write_bytes(b"solid\nendsolid\n")
            (m1 / "07_Real_Print_Photos").mkdir(parents=True)
            (m1 / "07_Real_Print_Photos" / "20261219_hero_master_2400x1800.jpg").write_bytes(b"jpg")

            # 2. Viral 200-series ready to upload
            m2 = mw / "MW_230_Infinity_Cube"
            (m2 / "05_Final_STL_Under500k").mkdir(parents=True)
            (m2 / "05_Final_STL_Under500k" / "cube.stl").write_bytes(b"solid\nendsolid\n")
            (m2 / "MakerWorld_Ready").mkdir(parents=True)
            (m2 / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg").write_bytes(b"jpg")

            # 3. Franchise 100-series WIP
            m3 = mw / "MW_118_Suncatchers"
            (m3 / "06_Bambu_3MF_Profile").mkdir(parents=True)
            (m3 / "06_Bambu_3MF_Profile" / "plate.3mf").write_bytes(b"zip")

            (droot / "pipeline_state.json").write_text(json.dumps({"models": {}}), encoding="utf-8")
            (
                droot / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json"
            ).write_text(
                json.dumps(
                    {
                        "models": {
                            "MW_49AL_Druid_Bracer": {
                                "mw_title": "Druid Living Bark Bracer",
                                "url": "https://makerworld.com/en/models/999999-druid-bracer",
                                "dm_keyword": "DRUID",
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )

            cat = store.build_master_catalog(droot)
            self.assertEqual(cat["summary"]["total_models"], 3)
            self.assertEqual(cat["summary"]["stl_locked_models"], 1)
            self.assertEqual(cat["summary"]["by_stage"]["published"], 1)
            self.assertEqual(cat["summary"]["by_stage"]["ready_to_upload"], 1)
            self.assertEqual(cat["summary"]["by_stage"]["needs_emberstage"], 1)
            self.assertEqual(cat["summary"]["by_series_band"]["hero_cosplay"], 1)
            self.assertEqual(cat["summary"]["by_series_band"]["viral_utility"], 1)
            self.assertEqual(cat["summary"]["by_series_band"]["franchise_collection"], 1)

            out_master = store.save_master_catalog(cat, droot)
            self.assertTrue(out_master.exists())

            reconciled = exporters.reconcile_pipeline_state(cat, droot)
            self.assertEqual(reconciled, 1)
            updated_state = json.loads((droot / "pipeline_state.json").read_text(encoding="utf-8"))
            self.assertTrue(updated_state["models"]["MW_49AL_Druid_Bracer"]["published_mw"])
            self.assertIn("999999", updated_state["models"]["MW_49AL_Druid_Bracer"]["makerworld_url"])


class TestUnifiedCadAndPublishingHelpers(unittest.TestCase):
    def test_pack_3mf_and_render_presets_defined(self) -> None:
        self.assertIn("armor_tree_brim", pack_3mf.PLATE_PRESETS)
        self.assertIn("petg_diffuser", pack_3mf.PLATE_PRESETS)
        self.assertIn("clay", render.PRESETS)
        self.assertIn("floating", render.PRESETS)
        self.assertIn("turnaround", render.PRESETS)

    def test_ip_and_seo_helpers(self) -> None:
        ip_and_seo.assert_ip_safe("Original Cosplay Filigree Armor Kit", "test")
        with self.assertRaises(ValueError):
            ip_and_seo.assert_ip_safe("Arcane Jinx Netflix Replica", "test")
        self.assertLessEqual(len(ip_and_seo.fit_50("A " * 40)), 50)
        self.assertEqual(
            ip_and_seo.pretty_part_name("MW101_C001_H01_Butterfly_DeathFlower_Chest_Brooch_x1_mm.stl"),
            "Butterfly Death Flower Chest Brooch",
        )

    def test_cd3d_cli_help_and_labs(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["--help"])
        self.assertEqual(rc, 0)
        self.assertIn("cd3d status", buf.getvalue())

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = cli.main(["labs"])
        self.assertEqual(rc2, 0)
        self.assertIn("ACTIVE LABS", buf2.getvalue())


if __name__ == "__main__":
    unittest.main()
