#!/usr/bin/env python3
"""
Regression Suite for Muse Append-Only Publish-Log Ingestion (`tests/test_muse_publish_logs.py`)
===============================================================================================
Verifies both completely firewalled pipelines on isolated temporary drives:
  1. CosplayDad3D / MakerWorld:
     - 7-column log parsing (`date | folder_key | short_id | status | title | url | notes`)
     - LIVE promotes into live_makerworld_links.json, pipeline_state.json, catalog_master.json,
       IG/FB .docx guides, MakerWorld_Bio_Link_Hub_Preview.html, and pwa_public/links.html
     - VERIFYING & RESTRICTED never mark published and never re-queue into ready_to_upload
     - URL conflict detection refuses silent overwrite unless explicitly resolved
     - Lifecycle progression (VERIFYING -> LIVE) and 100% idempotency on repeated sync
  2. VelvetCaliper / Cults3D (Strict Firewall):
     - LIVE / VERIFYING / RESTRICTED ingestion into live_cults3d_links.json,
       vc_pipeline_state.json, vc_catalog_master.json, and VELVETCALIPER_MASTER_UPLOAD_TRACKER.md
     - Empty URL (`-`) later filled in with Cults3D URL works cleanly without false conflict
     - Different URL or Design ID triggers conflict without silent overwrite
     - Zero cross-brand tokens and zero em/en dashes in every generated Nora file
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import docx

from cosplaydad.catalog import exporters, publish_log, store, vc_publish_log
from cosplaydad.publishing.facebook_community import URL_PLACEHOLDER


def _make_mock_cd3d_drive(root: Path, ws_root: Path) -> None:
    (root / "04_MakerWorld_Models").mkdir(parents=True)
    (root / "08_Instagram_Advertising_And_MakerWorld_Funnel").mkdir(parents=True)
    (root / "10_Muse_social_media_tracking").mkdir(parents=True)
    (ws_root / "pwa_public").mkdir(parents=True)

    # Minimal Bio Link Hub HTML
    (root / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "MakerWorld_Bio_Link_Hub_Preview.html").write_text(
        '<!doctype html><html><body><div class="wrap">'
        '<a class="btn primary" href="https://makerworld.com/en/@CosplayDad3D">Profile</a>'
        "</div></body></html>\n",
        encoding="utf-8",
    )

    def _add_model(folder: str, title: str, existing_url: str | None = None) -> Path:
        m = root / "04_MakerWorld_Models" / folder
        (m / "05_Final_STL_Under500k").mkdir(parents=True)
        (m / "05_Final_STL_Under500k" / "part.stl").write_bytes(b"solid\nendsolid\n")
        (m / "07_Real_Print_Photos").mkdir(parents=True)
        (m / "07_Real_Print_Photos" / "20261220_hero_master_2400x1800.jpg").write_bytes(b"jpg")
        (m / "MakerWorld_Ready").mkdir(parents=True)
        (m / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg").write_bytes(b"jpg")
        (m / "MODEL_LISTING.md").write_text(f"# {title}\n", encoding="utf-8")

        # FB guide with placeholder (or stale URL)
        (m / "Facebook_And_Community_Ready").mkdir(parents=True)
        fb = docx.Document()
        fb.add_paragraph("MAIN POST BODY")
        fb.add_paragraph("--- START COPY ---")
        fb.add_paragraph("Just finished printing this piece on my Bambu!")
        fb.add_paragraph("--- END COPY ---")
        fb.add_paragraph(f"1st Comment Link: {existing_url or URL_PLACEHOLDER}")
        fb.save(m / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx")

        # IG guide
        (m / "Instagram_Ready").mkdir(parents=True)
        ig = docx.Document()
        ig.add_paragraph(f"IG Guide for {title}")
        if existing_url:
            ig.add_paragraph(f"Link: {existing_url}")
        ig.save(m / "Instagram_Ready" / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
        return m

    _add_model("MW_84_Floppy_Eared_Lop_Shelf_Bunny", "Floppy-Eared Lop Bunny - Bookshelf Edge Sitter")
    _add_model("MW_46AL_Kraken_Octopus_Tentacle_Bracer", "Kraken Octopus Tentacle Cosplay Forearm Bracer")
    _add_model(
        "MW_225_High_Rise_Invasion_Sniper_Mask",
        "High-Rise Invasion Sniper Mask (4 & 5-Strap Kit)",
        existing_url="https://makerworld.com/en/models/3870478-high-rise-invasion-sniper-mask-4-5-strap-kit",
    )

    # Pre-seed MW_225 with stale/wrong URL 3870478 in live registry + pipeline_state + hub
    (root / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json").write_text(
        json.dumps(
            {
                "updated_at": "2026-12-20T22:00:00",
                "profile_url": "https://makerworld.com/en/@CosplayDad3D",
                "models": {
                    "MW_225_High_Rise_Invasion_Sniper_Mask": {
                        "short_id": "MW_225",
                        "mw_title": "High-Rise Invasion Sniper Mask (4 & 5-Strap Kit)",
                        "url": "https://makerworld.com/en/models/3870478-high-rise-invasion-sniper-mask-4-5-strap-kit",
                        "dm_keyword": "SNIPER",
                    }
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (root / "pipeline_state.json").write_text(
        json.dumps(
            {
                "models": {
                    "MW_225_High_Rise_Invasion_Sniper_Mask": {
                        "completed": True,
                        "published_mw": True,
                        "makerworld_url": "https://makerworld.com/en/models/3870478-high-rise-invasion-sniper-mask-4-5-strap-kit",
                    }
                }
            },
            indent=2,
        ),
        encoding="utf-8",
    )


class TestMakerWorldPublishLogIngestion(unittest.TestCase):
    def test_live_verifying_restricted_conflict_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            droot = base / "!cosplaydad3d"
            ws_root = base / "ws"
            _make_mock_cd3d_drive(droot, ws_root)

            log_path = droot / publish_log.PUBLISH_LOG_REL_PATH
            log_path.write_text(
                "\n".join(
                    [
                        "# MakerWorld Publish Log",
                        "| date | folder_key | short_id | status | title | url | notes |",
                        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
                        "| 2026-12-20 | MW_84_Floppy_Eared_Lop_Shelf_Bunny | MW_84 | LIVE | Floppy-Eared Lop Bunny | https://makerworld.com/en/models/3871946-floppy-eared-lop-bunny-bookshelf-edge-sitter | Live |",
                        "| 2026-12-21 | MW_46AL_Kraken_Octopus_Tentacle_Bracer | MW_46AL | VERIFYING | Kraken Bracer | - | draft 11328452 |",
                        "| 2026-12-20 | MW_225_High_Rise_Invasion_Sniper_Mask | MW_225 | RESTRICTED | Sniper Mask | https://makerworld.com/en/models/3870338-high-rise-invasion-sniper-mask-4-5-strap-kit | correct ID 3870338 |",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            # 1. First sync (default): must detect URL conflict on MW_225, never silently overwrite URL!
            res1 = exporters.sync_all(drive_root=droot, workspace_root=ws_root)
            ml1 = res1["muse_publish_log"]
            self.assertEqual(ml1["promoted_live"], ["MW_84_Floppy_Eared_Lop_Shelf_Bunny"])
            self.assertEqual(ml1["stamped_guides"], ["MW_84_Floppy_Eared_Lop_Shelf_Bunny"])
            self.assertEqual(ml1["verifying"], ["MW_46AL_Kraken_Octopus_Tentacle_Bracer"])
            self.assertEqual(ml1["restricted"], ["MW_225_High_Rise_Invasion_Sniper_Mask"])
            self.assertEqual(len(ml1["conflicts"]), 1)
            self.assertEqual(ml1["conflicts"][0]["folder_key"], "MW_225_High_Rise_Invasion_Sniper_Mask")
            self.assertIn("3870478", ml1["conflicts"][0]["existing_url"])
            self.assertIn("3870338", ml1["conflicts"][0]["log_url"])

            # Existing URL on MW_225 was NOT silently overwritten, yet MW_225 is restricted (not published, not queued)
            st1 = json.loads((droot / "pipeline_state.json").read_text(encoding="utf-8"))["models"]
            self.assertIn("3870478", st1["MW_225_High_Rise_Invasion_Sniper_Mask"]["makerworld_url"])
            self.assertFalse(st1["MW_225_High_Rise_Invasion_Sniper_Mask"]["published_mw"])
            self.assertEqual(st1["MW_225_High_Rise_Invasion_Sniper_Mask"]["publish_status"], "RESTRICTED")
            self.assertFalse(st1["MW_46AL_Kraken_Octopus_Tentacle_Bracer"]["published_mw"])
            self.assertEqual(st1["MW_46AL_Kraken_Octopus_Tentacle_Bracer"]["publish_status"], "VERIFYING")

            # Stages in catalog_master.json
            self.assertEqual(res1["by_stage"].get("published", 0), 1)
            self.assertEqual(res1["by_stage"].get("verifying", 0), 1)
            self.assertEqual(res1["by_stage"].get("restricted", 0), 1)
            self.assertEqual(res1["by_stage"].get("ready_to_upload", 0), 0)

            # MW_84 stamped in FB guide, IG guide, Bio Link Hub, and pwa_public/links.html
            mw84_url = "https://makerworld.com/en/models/3871946-floppy-eared-lop-bunny-bookshelf-edge-sitter"
            self.assertIn(mw84_url, (ws_root / "pwa_public" / "links.html").read_text(encoding="utf-8"))
            self.assertTrue(
                publish_log._docx_contains_url(
                    droot / "04_MakerWorld_Models" / "MW_84_Floppy_Eared_Lop_Shelf_Bunny" / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx",
                    mw84_url,
                )
            )
            self.assertTrue(
                publish_log._docx_contains_url(
                    droot / "04_MakerWorld_Models" / "MW_84_Floppy_Eared_Lop_Shelf_Bunny" / "Instagram_Ready" / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx",
                    mw84_url,
                )
            )

            # 2. Explicit conflict resolution accepts 3870338 & scrubs 3870478
            res2 = exporters.sync_all(
                drive_root=droot,
                workspace_root=ws_root,
                resolve_conflicts=["MW_225_High_Rise_Invasion_Sniper_Mask"],
            )
            self.assertEqual(res2["muse_publish_log"]["conflicts"], [])
            self.assertEqual(len(res2["muse_publish_log"]["resolved_conflicts"]), 1)
            st2 = json.loads((droot / "pipeline_state.json").read_text(encoding="utf-8"))["models"]
            self.assertIn("3870338", st2["MW_225_High_Rise_Invasion_Sniper_Mask"]["makerworld_url"])
            self.assertFalse(
                publish_log._docx_contains_url(
                    droot / "04_MakerWorld_Models" / "MW_225_High_Rise_Invasion_Sniper_Mask" / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx",
                    "3870478",
                )
            )

            # 3. Idempotent rerun: 0 promoted, 0 stamped, 0 conflicts, 1 card in links.html
            res3 = exporters.sync_all(drive_root=droot, workspace_root=ws_root)
            self.assertEqual(res3["muse_publish_log"]["promoted_live"], [])
            self.assertEqual(res3["muse_publish_log"]["stamped_guides"], [])
            self.assertEqual(res3["muse_publish_log"]["conflicts"], [])
            links_txt = (ws_root / "pwa_public" / "links.html").read_text(encoding="utf-8")
            self.assertEqual(links_txt.count("MW_84_Floppy_Eared_Lop_Shelf_Bunny"), 1)

            # 4. Lifecycle transition: append VERIFYING -> LIVE for MW_46AL
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(
                    "| 2026-12-22 | MW_46AL_Kraken_Octopus_Tentacle_Bracer | MW_46AL | LIVE | "
                    "Kraken Bracer | https://makerworld.com/en/models/3899999-kraken-bracer | Approved |\n"
                )
            res4 = exporters.sync_all(drive_root=droot, workspace_root=ws_root)
            self.assertEqual(res4["muse_publish_log"]["promoted_live"], ["MW_46AL_Kraken_Octopus_Tentacle_Bracer"])
            self.assertEqual(res4["by_stage"].get("published", 0), 2)
            self.assertEqual(res4["by_stage"].get("verifying", 0), 0)

    def test_placeholders_same_id_slug_update_withdrawn_draft_and_pending_live_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            droot = base / "!cosplaydad3d"
            ws_root = base / "ws"
            _make_mock_cd3d_drive(droot, ws_root)

            # Add tabletop folder + extra MW folders to test numeric-ID alias, WITHDRAWN, DRAFT, and LIVE-pending-URL
            tb_dir = droot / "07_Universal_Tabletop_Base_And_Tray_Suite" / "01_Universal_Miniature_Bases"
            (tb_dir / "MakerWorld_Ready").mkdir(parents=True)
            (tb_dir / "01_bases.scad").write_text("// scad\n", encoding="utf-8")
            (tb_dir / "Instagram_Ready").mkdir(parents=True)
            ig = docx.Document()
            ig.add_paragraph("Old link: https://makerworld.com/en/models/3713706-universal-miniature-bases-generator-15-170mm")
            ig.save(tb_dir / "Instagram_Ready" / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")

            # Seed existing live URL for 01_Universal_Miniature_Bases with OLD slug (same numeric ID 3713706)
            reg_path = droot / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json"
            reg = json.loads(reg_path.read_text(encoding="utf-8"))
            reg["models"]["01_Universal_Miniature_Bases"] = {
                "short_id": "TABLETOP_01",
                "mw_title": "Universal Miniature Bases (15-170mm)",
                "url": "https://makerworld.com/en/models/3713706-universal-miniature-bases-generator-15-170mm",
                "dm_keyword": "BASES",
            }
            reg_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")

            # Add MW_502 folder
            m502 = droot / "04_MakerWorld_Models" / "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack"
            (m502 / "05_Final_STL_Under500k").mkdir(parents=True)
            (m502 / "05_Final_STL_Under500k" / "pipe.stl").write_bytes(b"solid\nendsolid\n")
            (m502 / "07_Real_Print_Photos").mkdir(parents=True)
            (m502 / "07_Real_Print_Photos" / "20261227_hero_master_2400x1800.jpg").write_bytes(b"jpg")
            (m502 / "MakerWorld_Ready").mkdir(parents=True)
            (m502 / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg").write_bytes(b"jpg")
            (m502 / "Facebook_And_Community_Ready").mkdir(parents=True)
            fb = docx.Document()
            fb.add_paragraph(f"1st Comment Link: {URL_PLACEHOLDER}")
            fb.save(m502 / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx")

            log_path = droot / publish_log.PUBLISH_LOG_REL_PATH
            log_path.write_text(
                "\n".join(
                    [
                        "# MakerWorld Publish Log",
                        "| date | folder_key | short_id | status | title | url | notes |",
                        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
                        # DRAFT -> VERIFYING (creator-center URL) -> LIVE (real URL)
                        "| 2026-12-26 | MW_84_Floppy_Eared_Lop_Shelf_Bunny | MW_84 | DRAFT | Lop Bunny | (draft, no public URL) | Saved draft |",
                        "| 2026-12-26 | MW_84_Floppy_Eared_Lop_Shelf_Bunny | MW_84 | VERIFYING | Lop Bunny | https://makerworld.com/en/my/creator-center/publish-manage?tab=verifying | Verifying |",
                        "| 2026-12-27 | MW_84_Floppy_Eared_Lop_Shelf_Bunny | MW_84 | LIVE | Lop Bunny | https://makerworld.com/en/models/3871946-floppy-eared-lop-bunny | Live |",
                        # VERIFYING (parenthetical note) -> WITHDRAWN
                        "| 2026-12-25 | MW_46AL_Kraken_Octopus_Tentacle_Bracer | MW_46AL | VERIFYING | Kraken Bracer | (pending, draft 11410720) | Submitted |",
                        "| 2026-12-25 | MW_46AL_Kraken_Octopus_Tentacle_Bracer | MW_46AL | WITHDRAWN | Kraken Bracer | (deleted draft 11410720) | Withdrawn by Kevin |",
                        # Same numeric ID slug update + alias folder key -> resolves to 01_Universal_Miniature_Bases cleanly
                        "| 2026-12-27 | MW_Universal_Miniature_Bases_3713706 | 3713706 | LIVE | Miniature Bases 15-170mm - Filled Plates & Maker | https://makerworld.com/en/models/3713706-miniature-bases-15-170mm-filled-plates-maker | Edited in place |",
                        # VERIFYING -> LIVE with pending URL readback
                        "| 2026-12-27 | MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack | MW_502 | VERIFYING | Industrial Pipes & Drums | (pending, draft 11461088) | Submitted |",
                        "| 2026-12-27 | MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack | MW_502 | LIVE | Industrial Pipes & Drums | (live, exact URL pending readback) | Cleared verifying |",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            res1 = exporters.sync_all(drive_root=droot, workspace_root=ws_root)
            ml1 = res1["muse_publish_log"]
            self.assertEqual(ml1["conflicts"], [])
            self.assertEqual(ml1["parse_warnings"], [])
            self.assertIn("MW_84_Floppy_Eared_Lop_Shelf_Bunny", ml1["promoted_live"])
            self.assertIn("01_Universal_Miniature_Bases", ml1["promoted_live"])
            self.assertEqual(ml1["withdrawn"], ["MW_46AL_Kraken_Octopus_Tentacle_Bracer"])
            self.assertEqual(ml1["live_url_pending"], ["MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack"])

            # Verify stages: MW_502 is published (NOT verifying / NOT ready_to_upload), MW_46AL is withdrawn
            cat1 = json.loads((droot / "catalog_master.json").read_text(encoding="utf-8"))
            by_id = {m["id"]: m for m in cat1["models"]}
            self.assertEqual(by_id["MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack"]["stage"], "published")
            self.assertEqual(by_id["MW_46AL_Kraken_Octopus_Tentacle_Bracer"]["stage"], "withdrawn")
            self.assertEqual(
                by_id["01_Universal_Miniature_Bases"]["makerworld_url"],
                "https://makerworld.com/en/models/3713706-miniature-bases-15-170mm-filled-plates-maker",
            )

            # Now append exact public URL for MW_502 -> automatically stamps FB/IG/links.html cleanly!
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(
                    "| 2026-12-27 | MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack | MW_502 | LIVE | "
                    "Industrial Pipes & Drums | https://makerworld.com/en/models/3940001-industrial-pipes-and-drums | URL readback |\n"
                )
            res2 = exporters.sync_all(drive_root=droot, workspace_root=ws_root)
            ml2 = res2["muse_publish_log"]
            self.assertEqual(ml2["conflicts"], [])
            self.assertEqual(ml2["live_url_pending"], [])
            self.assertIn("MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack", ml2["promoted_live"])
            self.assertIn("MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack", ml2["stamped_guides"])
            self.assertIn(
                "https://makerworld.com/en/models/3940001-industrial-pipes-and-drums",
                (ws_root / "pwa_public" / "links.html").read_text(encoding="utf-8"),
            )


class TestVelvetCaliperPublishLogIngestion(unittest.TestCase):
    def test_vc_sync_firewall_conflict_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vc = Path(tmp) / "!VelvetCaliper"
            m_root = vc / "04_Cults3D_Models"
            (vc / "10_Muse_social_media_tracking").mkdir(parents=True)

            # Create 1 resin + 2 kits (1 live, 1 bullpen rendered)
            for rel in (
                "VC_01_Genshin_Istaroth",
                "VC_100_Genshin_Impact_Accessories/C022_Mavuika_Accessories",
                "VC_101_Honkai_Star_Rail_Accessories/C001_Castorice_Accessories",
            ):
                g = m_root / rel / "Cults3D_Ready" / "Gallery"
                g.mkdir(parents=True)
                (g / "01_Hero_3_4_Studio_Layout_1600x1600.jpg").write_bytes(b"jpg")

            log_path = vc / vc_publish_log.VC_PUBLISH_LOG_REL_PATH
            log_path.write_text(
                "\n".join(
                    [
                        "# VelvetCaliper Cults3D Publish Log",
                        "| date | folder_key | short_id | status | title | url | notes |",
                        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
                        "| 2026-12-18 | VC_01_Genshin_Istaroth | VC_01 | LIVE | Istaroth Resin Kit | https://cults3d.com/en/3d-model/art/istaroth-statue | $11.50; Design 5482204 |",
                        "| 2026-12-18 | VC_100_Genshin_Impact_Accessories/C022_Mavuika_Accessories | VC_GI_Mavuika | LIVE | Mavuika Kit | - | $4.00; Design 5482794 |",
                        "| 2026-12-22 | VC_101_Honkai_Star_Rail_Accessories/C001_Castorice_Accessories | VC_HSR_Castorice | VERIFYING | Castorice Kit | - | $4.00; submitted |",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            r1 = vc_publish_log.sync_velvetcaliper(vc_root=vc)
            self.assertEqual(r1["summary"]["live_total"], 2)
            self.assertEqual(r1["summary"]["live_resin_statues"], 1)
            self.assertEqual(r1["summary"]["live_cosplay_kits"], 1)
            self.assertEqual(r1["summary"]["verifying_total"], 1)
            self.assertEqual(r1["summary"]["ready_rendered_bullpen"], 0)
            self.assertEqual(r1["muse_publish_log"]["conflicts"], [])

            # Firewall check on ALL generated Nora files
            for rel in (
                vc_publish_log.VC_LIVE_LINKS_REL_PATH,
                vc_publish_log.VC_STATE_REL_PATH,
                vc_publish_log.VC_MASTER_REL_PATH,
                vc_publish_log.VC_TRACKER_REL_PATH,
            ):
                txt = (vc / rel).read_text(encoding="utf-8")
                vc_publish_log.assert_firewall_clean(txt, label=str(rel))

            # Append URL fill-in for Mavuika (previously '-') -> allowed without conflict!
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(
                    "| 2026-12-22 | VC_100_Genshin_Impact_Accessories/C022_Mavuika_Accessories | VC_GI_Mavuika | LIVE | "
                    "Mavuika Kit | https://cults3d.com/en/3d-model/fashion/mavuika-cosplay-kit | $4.00; Design 5482794 |\n"
                )
            r2 = vc_publish_log.sync_velvetcaliper(vc_root=vc)
            self.assertEqual(r2["muse_publish_log"]["conflicts"], [])
            links2 = json.loads((vc / vc_publish_log.VC_LIVE_LINKS_REL_PATH).read_text(encoding="utf-8"))["models"]
            self.assertIn("mavuika-cosplay-kit", links2["VC_100_Genshin_Impact_Accessories/C022_Mavuika_Accessories"]["url"])

            # Append a DIFFERENT URL for Istaroth -> conflict reported, original URL kept!
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(
                    "| 2026-12-22 | VC_01_Genshin_Istaroth | VC_01 | LIVE | "
                    "Istaroth Resin Kit | https://cults3d.com/en/3d-model/art/wrong-istaroth-slug | $11.50; Design 5482204 |\n"
                )
            r3 = vc_publish_log.sync_velvetcaliper(vc_root=vc)
            self.assertEqual(len(r3["muse_publish_log"]["conflicts"]), 1)
            links3 = json.loads((vc / vc_publish_log.VC_LIVE_LINKS_REL_PATH).read_text(encoding="utf-8"))["models"]
            self.assertEqual(
                links3["VC_01_Genshin_Istaroth"]["url"],
                "https://cults3d.com/en/3d-model/art/istaroth-statue",
            )


class TestShelvedPersonalModels(unittest.TestCase):
    def test_shelved_model_excluded_from_upload_queues_and_persists_across_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            droot = base / "!cosplaydad3d"
            ws_root = base / "ws"
            _make_mock_cd3d_drive(droot, ws_root)

            # Mark MW_84 as shelved/personal even though it has STLs, real photos, and MakerWorld_Ready/
            ps_path = droot / "pipeline_state.json"
            ps = json.loads(ps_path.read_text(encoding="utf-8"))
            ps.setdefault("models", {})["MW_84_Floppy_Eared_Lop_Shelf_Bunny"] = {
                "shelved": True,
                "publish_status": "SHELVED",
                "published_mw": False,
                "notes": "Personal gift — never list on MakerWorld",
            }
            ps_path.write_text(json.dumps(ps, indent=2), encoding="utf-8")

            res = exporters.sync_all(drive_root=droot, workspace_root=ws_root, stamp_guides=False)
            self.assertEqual(res["by_stage"].get("shelved"), 1)

            cat = json.loads((droot / "catalog_master.json").read_text(encoding="utf-8"))
            m84 = next(m for m in cat["models"] if m["id"] == "MW_84_Floppy_Eared_Lop_Shelf_Bunny")
            self.assertEqual(m84["stage"], "shelved")
            self.assertTrue(m84["flags"]["shelved"])
            self.assertFalse(m84["published_mw"])

            # Verify tracker exporter excludes shelved model from Tier 1-6 and lists it only in Shelved section
            from cosplaydad.ops import command_center as cc

            tracker_out = base / "TRACKER.md"
            cc.export_makerworld_tracker_md(
                models=[
                    {
                        "id": "MW_96_Personal",
                        "code": "MW_96",
                        "title": "Personal Gift",
                        "stage": "shelved",
                        "published_mw": False,
                        "shelved": True,
                        "publish_status": "SHELVED",
                        "notes": "Personal gift for Mia — never publish to MakerWorld",
                        "real_photo_count": 7,
                        "profile_3mf_count": 1,
                        "stl_count": 2,
                        "locked_al": False,
                        "shot_emberstage": True,
                        "has_mw_docs_only": False,
                        "rel_dir": "04_MakerWorld_Models/MW_96_Personal",
                        "makerworld_url": "",
                    }
                ],
                output_path=tracker_out,
            )
            txt = tracker_out.read_text(encoding="utf-8")
            self.assertIn("Tier 1 — Unpublished, Has Real Photos & 100% `MakerWorld_Ready/` (0)", txt)
            self.assertIn("Tier 2 — Unpublished & Already Has Real Print Photos (0)", txt)
            self.assertIn("Shelved / Personal — Not for MakerWorld (1)", txt)
            self.assertIn("Personal gift for Mia", txt)


if __name__ == "__main__":
    unittest.main()


def test_parse_publish_log_handles_grimdad_pipe_in_title(tmp_path: Path) -> None:
    from cosplaydad.catalog.publish_log import parse_makerworld_publish_log

    log_p = tmp_path / "MakerWorld_Publish_Log.md"
    log_p.write_text(
        "| 2026-12-27 | MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack | 3937155 | VERIFYING | "
        "Pipes & Drums Scatter Pack 28mm | GrimDad | "
        "https://makerworld.com/en/models/3937155-industrial-pipes-drums-10-piece-scatter-pack | "
        "GrimDad retrofit pilot edit submitted |\n",
        encoding="utf-8",
    )
    rows, warns = parse_makerworld_publish_log(log_p)
    assert warns == []
    assert len(rows) == 1
    assert rows[0].title == "Pipes & Drums Scatter Pack 28mm | GrimDad"
    assert rows[0].url == "https://makerworld.com/en/models/3937155-industrial-pipes-drums-10-piece-scatter-pack"
    assert rows[0].status == "VERIFYING"
    assert "GrimDad retrofit" in rows[0].notes


def test_inplace_edit_verifying_preserves_live_url_and_clears_on_live(tmp_path: Path) -> None:
    droot = tmp_path / "!cosplaydad3d"
    ws_root = tmp_path / "ws"
    _make_mock_cd3d_drive(droot, ws_root)

    log_path = droot / publish_log.PUBLISH_LOG_REL_PATH
    old_url = "https://makerworld.com/en/models/3917749-horned-jester-cosplay-mask"
    new_url = "https://makerworld.com/en/models/3917749-jester-mask-the-freak-circus-cosplay"
    log_path.write_text(
        "\n".join(
            [
                "| date | folder_key | short_id | status | title | url | notes |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
                f"| 2026-12-25 | MW_84_Floppy_Eared_Lop_Shelf_Bunny | MW_84 | LIVE | Horned Jester Cosplay Mask | {old_url} | Initial live |",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    # Initial LIVE sync puts old_url into registry + links.html
    exporters.sync_all(drive_root=droot, workspace_root=ws_root)

    # Now append an in-place edit VERIFYING row (same numeric model ID 3917749)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(
            f"| 2026-12-27 | MW_84_Floppy_Eared_Lop_Shelf_Bunny | 3917749 | VERIFYING | "
            f"Jester Mask - The Freak Circus Cosplay | {old_url} | In-place edit submitted |\n"
        )

    res1 = exporters.sync_all(drive_root=droot, workspace_root=ws_root)
    ml1 = res1["muse_publish_log"]
    assert ml1["conflicts"] == []
    assert ml1["verifying"] == []
    assert ml1["edit_verifying"] == ["MW_84_Floppy_Eared_Lop_Shelf_Bunny"]

    # Old live URL & title MUST stay intact in registry, links.html, and pipeline_state
    reg1 = json.loads(
        (droot / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json").read_text("utf-8")
    )["models"]
    assert reg1["MW_84_Floppy_Eared_Lop_Shelf_Bunny"]["url"] == old_url
    assert reg1["MW_84_Floppy_Eared_Lop_Shelf_Bunny"]["mw_title"] == "Horned Jester Cosplay Mask"
    assert old_url in (ws_root / "pwa_public" / "links.html").read_text("utf-8")
    st1 = json.loads((droot / "pipeline_state.json").read_text("utf-8"))["models"]["MW_84_Floppy_Eared_Lop_Shelf_Bunny"]
    assert st1["published_mw"] is True
    assert st1["publish_status"] == "LIVE"
    assert st1["makerworld_url"] == old_url
    assert st1["edit_verifying"] is True
    assert st1["pending_edit_title"] == "Jester Mask - The Freak Circus Cosplay"

    # When the edit clears verifying with the new slug, LIVE replaces old slug & clears edit_verifying flags
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(
            f"| 2026-12-27 | MW_84_Floppy_Eared_Lop_Shelf_Bunny | 3917749 | LIVE | "
            f"Jester Mask - The Freak Circus Cosplay | {new_url} | Cleared verifying |\n"
        )
    res2 = exporters.sync_all(drive_root=droot, workspace_root=ws_root)
    ml2 = res2["muse_publish_log"]
    assert ml2["conflicts"] == []
    assert ml2["edit_verifying"] == []
    assert ml2["promoted_live"] == ["MW_84_Floppy_Eared_Lop_Shelf_Bunny"]
    reg2 = json.loads(
        (droot / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json").read_text("utf-8")
    )["models"]
    assert reg2["MW_84_Floppy_Eared_Lop_Shelf_Bunny"]["url"] == new_url
    assert new_url in (ws_root / "pwa_public" / "links.html").read_text("utf-8")
    st2 = json.loads((droot / "pipeline_state.json").read_text("utf-8"))["models"]["MW_84_Floppy_Eared_Lop_Shelf_Bunny"]
    assert "edit_verifying" not in st2
    assert "pending_edit_title" not in st2

