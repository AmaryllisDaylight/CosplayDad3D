#!/usr/bin/env python3
"""
@CosplayDad3D — EmberStage -> Cosplay Pack (MW_100-MW_117) Bridge Test Suite
=============================================================================
100% isolated `unittest` suite running exclusively inside `%TEMP%` synthetic
Drive trees (ZERO reads/writes against real Google Drive or `pwa_public/`).

Usage:
    python c:\\P\\CosplayDad3D\\tests\\test_emberstage_cosplay_bridge.py
"""

from __future__ import annotations

import io
import json
import re
import sys
import tempfile
import unittest
import zipfile
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

import numpy as np
from docx import Document
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_makerworld_primed as primed_mod  # noqa: E402
import emberstage_ingest as esi  # noqa: E402
import sync_cosplay_catalog as catalog_mod  # noqa: E402


def _make_synthetic_studio_still(path: Path, accent_rgb: tuple[int, int, int], seed: int = 1) -> None:
    """Create a realistic dark-velvet EmberStage synthetic still with a sharp bright 3D print subject."""
    rng = np.random.default_rng(seed)
    w, h = 640, 480
    # Dark velvet background with subtle texture + a few lint specks
    bg = rng.integers(8, 16, size=(h, w, 3), dtype=np.uint8)
    im = Image.fromarray(bg, mode="RGB")
    draw = ImageDraw.Draw(im)

    # Crisp geometric prop centered on the velvet turntable
    cx, cy = w // 2, h // 2
    draw.rounded_rectangle([cx - 95, cy - 110, cx + 95, cy + 110], radius=22, fill=accent_rgb, outline=(245, 245, 248), width=4)
    draw.polygon([(cx, cy - 85), (cx + 68, cy), (cx, cy + 85), (cx - 68, cy)], fill=(230, 232, 238), outline=(45, 50, 62), width=3)
    draw.ellipse([cx - 32, cy - 32, cx + 32, cy + 32], fill=(22, 28, 38), outline=(250, 220, 130), width=4)
    # Add fine contrast lines so Laplacian sharpness score is high
    for offset in range(-60, 65, 12):
        draw.line([(cx - 55, cy + offset), (cx + 55, cy + offset)], fill=(255, 255, 255), width=2)

    im.save(path, "JPEG", quality=92)


def _create_fake_cosplay_pack(
    mw_dir: Path,
    series_folder: str,
    char_folder: str,
    series_code: str,
    char_code: str,
    slug: str,
    character: str,
    game: str,
    rights_holder: str = "Nexon Games",
    ip_tier: str = "GREEN",
    stl_count: int = 3,
    with_primed: bool = False,
    with_ready: bool = False,
) -> Path:
    char_dir = mw_dir / series_folder / char_folder
    stl_dir = char_dir / "05_Final_STL_Under500k"
    bambu_dir = char_dir / "06_Bambu_3MF_Profile"
    photos_dir = char_dir / "07_Real_Print_Photos"
    stl_dir.mkdir(parents=True, exist_ok=True)
    bambu_dir.mkdir(parents=True, exist_ok=True)
    photos_dir.mkdir(parents=True, exist_ok=True)

    for i in range(1, stl_count + 1):
        (stl_dir / f"{series_code}_{char_code}_H{i:02d}_Brooch_mm.stl").write_bytes(b"solid dummy\nendsolid dummy\n")

    tmf_path = bambu_dir / f"{series_code.replace('_', '')}_{char_code}_{slug}_Complete_Kit.3mf"
    with zipfile.ZipFile(tmf_path, "w") as zf:
        zf.writestr("Metadata/plate_1.json", json.dumps({"plate": 1}))

    # Seed realistic CAD proof renders inside 07_Real_Print_Photos/ (must NEVER count as real print photos!)
    cad_img = Image.new("RGB", (320, 240), (30, 34, 42))
    cad_img.save(photos_dir / f"01_{series_code}_{char_code}_Complete_Catalog_Proof.png")
    cad_img.save(photos_dir / f"02_{series_code}_{char_code}_Group_Hero_Clay.png")
    cad_img.save(photos_dir / f"03_{series_code}_{char_code}_Curved_Mannequin_Fit_Proof.png")
    cad_img.save(photos_dir / f"04_{series_code}_{char_code}_Bambu_3MF_Plates_Layout.png")
    cad_img.save(photos_dir / f"05_{series_code}_{char_code}_Bespoke_Heroes_Proof.png")

    manifest: dict[str, Any] = {
        "project_id": f"{series_code}-{char_code}",
        "series_code": series_code,
        "code": char_code,
        "slug": slug,
        "character": character,
        "game": game,
        "rights_holder": rights_holder,
        "ip_tier": ip_tier,
        "total_unique_stls": stl_count,
        "total_printed_pieces": stl_count + 2,
        "total_full_costume_pla_g": 82.5,
        "curved_hero_parts_mw99_style": ["H01"],
        "flagged_complex_for_manual_sculpt": [],
        "pieces": [
            {
                "id": "H01",
                "file": f"{series_code}_{char_code}_H01_Halo_Mount_x1_mm.stl",
                "body_zone": "Headband Halo",
                "print_qty": 1,
                "est_pla_g": 42.0,
                "dims_mm": [140.0, 140.0, 8.0],
                "curved_mw99_style": True,
                "mw99_bespoke_hero": True,
                "mount_rig": "Hidden headband clip + 3mm acrylic rod socket",
            },
            {
                "id": "H02",
                "file": f"{series_code}_{char_code}_H02_Collar_Brooch_x2_mm.stl",
                "body_zone": "Chest Brooch",
                "print_qty": 2,
                "est_pla_g": 20.5,
                "dims_mm": [48.0, 48.0, 6.5],
                "curved_mw99_style": False,
                "mw99_bespoke_hero": True,
                "mount_rig": "32mm locking brooch pin bay + Ø8x2mm magnet pocket",
            },
        ],
        "bambu_3mf_profile": {
            "layer_height_mm": 0.12,
            "machine": "Bambu Lab P2S / X1C / P1S / A1",
            "plates": [
                {
                    "plate_num": 1,
                    "name": "Flat Metallic Hardware",
                    "extruder_slot": 1,
                    "filament_color": "#D8B154",
                    "object_count": 3,
                    "objects_with_supports": 0,
                    "est_pla_g": 40.5,
                },
                {
                    "plate_num": 2,
                    "name": "Curved Halo Mount",
                    "extruder_slot": 2,
                    "filament_color": "#58B4E8",
                    "object_count": 1,
                    "objects_with_supports": 1,
                    "est_pla_g": 42.0,
                },
            ],
        },
    }
    (char_dir / "ACCESSORY_MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if with_primed:
        primed_dir = char_dir / "MakerWorld_Primed"
        primed_dir.mkdir(parents=True, exist_ok=True)
        (primed_dir / "00_PRINT_AND_PHOTO_CHECKLIST.md").write_text(
            f"# {series_code}-{char_code} Checklist\n",
            encoding="utf-8",
        )
        doc = Document()
        doc.add_paragraph("MAKERWORLD PRIMED (STAGE 1) — AWAITING 5 REAL PRINT PHOTOS FOR SLOTS 01–05")
        doc.add_paragraph("PENDING REAL PRINT PHOTO (see Checklist)")
        doc.add_paragraph(f"../06_Bambu_3MF_Profile/{tmf_path.name}")
        doc.save(primed_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

        slide_img = Image.new("RGB", (320, 240), (18, 24, 34))
        for fn in (
            "06_CAD_Hero_Bespoke_Board_2400x1800.jpg",
            "07_CAD_Complete_Catalog_2400x1800.jpg",
            "08_CAD_Group_Clay_Lineup_2400x1800.jpg",
            "09_Bambu_P2S_Plate_Layout_2400x1800.jpg",
        ):
            slide_img.save(primed_dir / fn, "JPEG", quality=88)
        (primed_dir / "10_DOC_Print_And_Mount_Guide_BOM.pdf").write_bytes(b"%PDF-1.4\n%dummy\n%%EOF\n")
        # Sanity check fixture matches primed_mod.EXPECTED_FILES
        for expected in primed_mod.EXPECTED_FILES:
            assert (primed_dir / expected).is_file(), f"Fixture missing {expected}"

    if with_ready:
        (char_dir / "MakerWorld_Ready").mkdir(parents=True, exist_ok=True)

    return char_dir


def _patch_emberstage_drive(fake_drive: Path) -> ExitStack:
    """Redirect every module-level Drive path in `emberstage_ingest` to an isolated `%TEMP%` directory."""
    inbox = fake_drive / "01_Inbox_Drop"
    stack = ExitStack()
    patches = {
        "DRIVE_ROOT": fake_drive,
        "INBOX_DIR": inbox,
        "MANIFESTS_DIR": inbox / "_manifests",
        "CULLED_INBOX_DIR": inbox / "_culled",
        "MW_MODELS_DIR": fake_drive / "04_MakerWorld_Models",
        "PARAMETRIC_DIR": fake_drive / "06_Parametric_Suites",
        "TABLETOP_DIR": fake_drive / "07_Universal_Tabletop_Base_And_Tray_Suite",
        "EMBERSTAGE_DIR": fake_drive / "09_EmberStage_Studio_Lighting_Rig",
        "READY_DIR": fake_drive / "02_Ready_To_Post",
        "STUDIO_BACKUP_DIR": fake_drive / "99_Raw_Originals_Backup" / "Studio_Captures",
        "SUPERSEDED_PHOTOS_DIR": fake_drive / "99_Raw_Originals_Backup" / "_Superseded_Photos",
        "PIPELINE_STATE_PATH": fake_drive / "pipeline_state.json",
    }
    for attr, val in patches.items():
        stack.enter_context(mock.patch.object(esi, attr, val))
    return stack


class TestCadRenderFilenameFilter(unittest.TestCase):
    def test_rejects_all_cosplay_pack_cad_proof_filenames(self) -> None:
        cad_proofs = [
            "MW_106_C001_hero_bespoke_board.png",
            "MW_106_C001_plates_bambu_layout.png",
            "MW_106_C001_group_clay_lineup.png",
            "MW_106_C001_detail_sheet_01.png",
            "06_CAD_Hero_Bespoke_Board_2400x1800.jpg",
            "07_CAD_Complete_Catalog_2400x1800.jpg",
            "08_CAD_Group_Clay_Lineup_2400x1800.jpg",
            "09_CAD_Bambu_Plate_Layout_2400x1800.jpg",
            "09_Bambu_P2S_Plate_Layout_2400x1800.jpg",
            "01_MW_106_C001_Complete_Catalog_Proof.png",
            "02_MW_106_C001_Group_Hero_Clay.png",
            "03_MW_106_C001_Curved_Mannequin_Fit_Proof.png",
            "04_MW_106_C001_Bambu_3MF_Plates_Layout.png",
            "05_MW_106_C001_Bespoke_Heroes_Proof.png",
        ]
        for fn in cad_proofs:
            with self.subTest(filename=fn):
                self.assertFalse(esi.is_true_real_print_photo(fn), f"Expected CAD proof to be rejected: {fn}")

    def test_accepts_genuine_emberstage_and_camera_photos(self) -> None:
        real_photos = [
            "01_EmberStage_HERO_0deg_4x3_2400x1800.jpg",
            "01_EmberStage_HERO_0deg_warm_key_4x3_2400x1800.jpg",
            "02_EmberStage_Shot02_80deg_teal_and_gold_4x3_2400x1800.jpg",
            "EmberStage_03_Shot03_175deg_grazing_ice_4x3_2400x1800.jpg",
            "IMG_20261215_184522.jpg",
            "04_Bambu_PEI_BuildPlate_4x3.jpg",
        ]
        for fn in real_photos:
            with self.subTest(filename=fn):
                self.assertTrue(esi.is_true_real_print_photo(fn), f"Expected real photo to pass: {fn}")


class TestEmberStageCosplayBridge(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory()
        self.fake_drive = Path(self._td.name) / "!cosplaydad3d"
        self.mw_dir = self.fake_drive / "04_MakerWorld_Models"
        self.inbox_dir = self.fake_drive / "01_Inbox_Drop"
        self.manifests_dir = self.inbox_dir / "_manifests"
        self.tabletop_dir = self.fake_drive / "07_Universal_Tabletop_Base_And_Tray_Suite"
        self.rig_dir = self.fake_drive / "09_EmberStage_Studio_Lighting_Rig"

        for d in (self.mw_dir, self.inbox_dir, self.manifests_dir, self.tabletop_dir, self.rig_dir):
            d.mkdir(parents=True, exist_ok=True)

        # Legacy flat models (MW_10 + MW_19 to verify zero regressions and MW_10 vs MW_100 boundary safety)
        for folder_name, stl_names in (
            ("MW_10_EmberCore_Fantasy_Dagger", ["MW10_Blade_mm.stl", "MW10_Grip_mm.stl"]),
            ("MW_19_Cat_Butt_Christmas_Ornament_Bauble", ["MW19_Ornament_mm.stl"]),
        ):
            m_dir = self.mw_dir / folder_name
            (m_dir / "05_Final_STL_Under500k").mkdir(parents=True, exist_ok=True)
            (m_dir / "07_Real_Print_Photos").mkdir(parents=True, exist_ok=True)
            for sfn in stl_names:
                (m_dir / "05_Final_STL_Under500k" / sfn).write_bytes(b"solid x\nendsolid x\n")

        # Tabletop suite + Rig
        tt_sub = self.tabletop_dir / "01_Modular_Wargame_Bases"
        tt_sub.mkdir(parents=True, exist_ok=True)
        (tt_sub / "base.scad").write_text("cube(10);", encoding="utf-8")

        # Nested cosplay packs (MW_100 protected, MW_101 primed+ready, MW_106 Shiroko primed + Hoshino unprimed,
        # ambiguous Alice across MW_110 & MW_116, and empty container MW_117)
        self.mw100_furina = _create_fake_cosplay_pack(
            self.mw_dir,
            "MW_100_Genshin_Accessories",
            "C001_Furina_Accessories",
            "MW_100",
            "C001",
            "Furina",
            "Furina",
            "Genshin Impact",
            rights_holder="HoYoverse",
            stl_count=4,
            with_primed=True,
        )
        self.mw101_castorice = _create_fake_cosplay_pack(
            self.mw_dir,
            "MW_101_Honkai_Star_Rail_Accessories",
            "C001_Castorice_Accessories",
            "MW_101",
            "C001",
            "Castorice",
            "Castorice",
            "Honkai: Star Rail",
            rights_holder="HoYoverse",
            stl_count=5,
            with_primed=True,
            with_ready=True,
        )
        self.mw106_shiroko = _create_fake_cosplay_pack(
            self.mw_dir,
            "MW_106_Blue_Archive_Accessories",
            "C001_Shiroko_Accessories",
            "MW_106",
            "C001",
            "Shiroko",
            "Shiroko (Abydos)",
            "Blue Archive",
            rights_holder="Nexon Games",
            stl_count=3,
            with_primed=True,
            with_ready=False,
        )
        self.mw106_hoshino = _create_fake_cosplay_pack(
            self.mw_dir,
            "MW_106_Blue_Archive_Accessories",
            "C002_Hoshino_Accessories",
            "MW_106",
            "C002",
            "Hoshino",
            "Hoshino (Abydos)",
            "Blue Archive",
            rights_holder="Nexon Games",
            stl_count=2,
            with_primed=False,
            with_ready=False,
        )
        self.mw110_alice = _create_fake_cosplay_pack(
            self.mw_dir,
            "MW_110_NIKKE_Accessories",
            "C001_Alice_Accessories",
            "MW_110",
            "C001",
            "Alice",
            "Alice",
            "GODDESS OF VICTORY: NIKKE",
            rights_holder="SHIFT UP",
            stl_count=2,
        )
        self.mw116_alice = _create_fake_cosplay_pack(
            self.mw_dir,
            "MW_116_Touhou_Project_Accessories",
            "C005_Alice_Accessories",
            "MW_116",
            "C005",
            "Alice",
            "Alice Margatroid",
            "Touhou Project",
            rights_holder="Team Shanghai Alice",
            stl_count=2,
        )
        # Empty franchise container (must NEVER show up as a broken stl_count=0 flat model!)
        (self.mw_dir / "MW_117_Warframe_Valve_Accessories").mkdir(parents=True, exist_ok=True)

        self._stack = _patch_emberstage_drive(self.fake_drive)

    def tearDown(self) -> None:
        self._stack.close()
        self._td.cleanup()

    def test_list_targets_excludes_mw100_to_mw117_containers_by_default(self) -> None:
        default_targets = esi.list_all_project_targets(include_cosplay_packs=False)
        ids = {str(t["id"]) for t in default_targets}

        self.assertIn("MW_10_EmberCore_Fantasy_Dagger", ids)
        self.assertIn("MW_19_Cat_Butt_Christmas_Ornament_Bauble", ids)
        self.assertIn("Tabletop_01_Modular_Wargame_Bases", ids)
        self.assertIn("EmberStage_Rig", ids)

        # ZERO MW_100..MW_117 container dirs or nested packs when include_cosplay_packs=False
        for tid in ids:
            self.assertIsNone(
                re.match(r"^MW_1(?:0\d|1\d)", tid),
                f"Unexpected MW_100-MW_117 target in default list: {tid}",
            )

    def test_list_targets_enumerates_nested_cosplay_packs_accurately(self) -> None:
        all_targets = esi.list_all_project_targets(include_cosplay_packs=True)
        by_id = {str(t["id"]): t for t in all_targets}

        # Container dirs themselves must STILL never appear as broken flat entries
        self.assertNotIn("MW_106_Blue_Archive_Accessories", by_id)
        self.assertNotIn("MW_117_Warframe_Valve_Accessories", by_id)

        # Nested character packs appear with exact metadata
        shiroko = by_id["MW_106-C001"]
        self.assertEqual(shiroko["code"], "MW_106-C001")
        self.assertEqual(shiroko["group"], "Cosplay Accessories")
        self.assertEqual(shiroko["rel_path"], "04_MakerWorld_Models/MW_106_Blue_Archive_Accessories/C001_Shiroko_Accessories")
        self.assertEqual(
            shiroko["photos_rel"],
            "04_MakerWorld_Models/MW_106_Blue_Archive_Accessories/C001_Shiroko_Accessories/07_Real_Print_Photos",
        )
        self.assertTrue(shiroko["is_cosplay_pack"])
        self.assertTrue(shiroko["primed"])
        self.assertFalse(shiroko["ready"])
        self.assertEqual(shiroko["stl_count"], 3)
        self.assertEqual(shiroko["real_photo_count"], 0)  # All 5 seeded CAD proofs must be excluded!

        hoshino = by_id["MW_106-C002"]
        self.assertTrue(hoshino["is_cosplay_pack"])
        self.assertFalse(hoshino["primed"])
        self.assertFalse(hoshino["ready"])
        self.assertEqual(hoshino["stl_count"], 2)

        castorice = by_id["MW_101-C001"]
        self.assertTrue(castorice["is_cosplay_pack"])
        self.assertTrue(castorice["primed"])
        self.assertTrue(castorice["ready"])
        self.assertEqual(castorice["stl_count"], 5)

    def test_export_pi_model_catalog_cosplay_modes(self) -> None:
        # Default "none"
        out_none = esi.export_pi_model_catalog()
        self.assertIsNotNone(out_none)
        data_none = json.loads(out_none.read_text(encoding="utf-8"))
        self.assertEqual(data_none["cosplay_packs_mode"], "none")
        self.assertFalse(any(m.get("is_cosplay_pack") for m in data_none["models"]))

        # "primed" mode includes ONLY primed cosplay packs
        out_primed = esi.export_pi_model_catalog(include_cosplay_packs="primed")
        data_primed = json.loads(out_primed.read_text(encoding="utf-8"))
        primed_cosplay_ids = {m["id"] for m in data_primed["models"] if m.get("is_cosplay_pack")}
        self.assertEqual(primed_cosplay_ids, {"MW_100-C001", "MW_101-C001", "MW_106-C001"})

        # "all" mode includes primed + unprimed packs
        out_all = esi.export_pi_model_catalog(include_cosplay_packs="all")
        data_all = json.loads(out_all.read_text(encoding="utf-8"))
        all_cosplay_ids = {m["id"] for m in data_all["models"] if m.get("is_cosplay_pack")}
        self.assertIn("MW_106-C002", all_cosplay_ids)
        self.assertIn("MW_110-C001", all_cosplay_ids)
        self.assertEqual(len(all_cosplay_ids), 6)

    def test_resolve_target_aliases_and_ambiguity_guards(self) -> None:
        aliases_for_shiroko = [
            "MW_106-C001",
            "MW106-C001",
            "MW_106_C001",
            "MW106_C001",
            "MW_106/C001",
            "MW_106_Blue_Archive_Accessories/C001_Shiroko_Accessories",
            "04_MakerWorld_Models/MW_106_Blue_Archive_Accessories/C001_Shiroko_Accessories",
            "shiroko",
        ]
        for query in aliases_for_shiroko:
            with self.subTest(query=query):
                res = esi.resolve_target(query)
                self.assertIsNotNone(res, f"Failed to resolve alias: {query}")
                self.assertEqual(res["id"], "MW_106-C001")

        # Unambiguous Castorice slug
        self.assertEqual(esi.resolve_target("castorice")["id"], "MW_101-C001")

        # Ambiguous slug ("alice" exists in MW_110 and MW_116) must NOT guess
        self.assertIsNone(esi.resolve_target("alice"))

        # Legacy digit-boundary guard: MW_10 must resolve strictly to MW_10, never MW_100/MW_106!
        self.assertEqual(esi.resolve_target("MW_10")["id"], "MW_10_EmberCore_Fantasy_Dagger")
        self.assertEqual(esi.resolve_target("MW19")["id"], "MW_19_Cat_Butt_Christmas_Ornament_Bauble")

    def test_suggest_target_for_manifest_cosplay_and_legacy(self) -> None:
        # 1. Canonical pack ID in manifest
        t1 = esi.suggest_target_for_manifest({"model_id": "MW_106-C001"}, "20261215_120000_shot01_4x3_MW.jpg")
        self.assertIsNotNone(t1)
        self.assertEqual(t1["id"], "MW_106-C001")

        # 2. Compact underscore alias in filename / manifest
        t2 = esi.suggest_target_for_manifest({"model_id": "MW106_C001"}, "20261215_120000_shot01_4x3_MW.jpg")
        self.assertIsNotNone(t2)
        self.assertEqual(t2["id"], "MW_106-C001")

        t2b = esi.suggest_target_for_manifest({}, "20261215_120000_MW106_C001_shot01_0deg_tile1_warm_4x3_MW.jpg")
        self.assertIsNotNone(t2b)
        self.assertEqual(t2b["id"], "MW_106-C001")

        # 3. Character name / fuzzy subject_tag ("Shiroko")
        t3 = esi.suggest_target_for_manifest({"subject_tag": "Shiroko"}, "20261215_120000_shot01.jpg")
        self.assertIsNotNone(t3)
        self.assertEqual(t3["id"], "MW_106-C001")

        t3_fuzzy = esi.suggest_target_for_manifest({"subject_tag": "Shiroko Halo Print"}, "20261215_120000_shot01.jpg")
        self.assertIsNotNone(t3_fuzzy)
        self.assertEqual(t3_fuzzy["id"], "MW_106-C001")

        # 4. Legacy MW19 regression check
        t4 = esi.suggest_target_for_manifest({}, "20261215_120000_MW19_CatButt_shot01_4x3_MW.jpg")
        self.assertIsNotNone(t4)
        self.assertEqual(t4["id"], "MW_19_Cat_Butt_Christmas_Ornament_Bauble")

    def _seed_flat_inbox_shoot(
        self,
        ts: str,
        code_tag: str,
        model_id: str,
        subject_tag: str,
        shots: list[tuple[int, int, str, tuple[int, int, int]]],
    ) -> None:
        self.manifests_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = self.manifests_dir / f"{ts}_{code_tag}.json"
        manifest_path.write_text(
            json.dumps(
                {
                    "created_at": ts,
                    "model_id": model_id,
                    "subject_tag": subject_tag,
                    "hero_pick": 1,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        for idx, (deg, tile, slug, color) in enumerate(shots, start=1):
            role = "HERO_" if idx == 1 else ""
            fname = f"{ts}_{code_tag}_shot{idx:02d}_{role}{deg}deg_tile{tile}_{slug}_4x3_MW.jpg"
            _make_synthetic_studio_still(self.inbox_dir / fname, accent_rgb=color, seed=idx * 17)

    def test_ingest_cosplay_pack_auto_promote_and_zero_instagram_spam(self) -> None:
        self._seed_flat_inbox_shoot(
            ts="20261215_140000",
            code_tag="MW106_C001",
            model_id="MW_106-C001",
            subject_tag="Shiroko",
            shots=[
                (0, 1, "warm_key", (110, 175, 220)),
                (0, 2, "teal_gold", (180, 140, 90)),
                (80, 3, "grazing_ice", (130, 195, 215)),
                (175, 1, "rear_rim", (145, 165, 200)),
            ],
        )

        # Belt-and-suspenders guard: ensure real catalog sync is NEVER touched during isolated temp tests
        with mock.patch.object(catalog_mod, "write_cosplay_catalog", side_effect=AssertionError("Must not sync live catalog in temp test")):
            res = esi.ingest_target_from_inbox("MW_106-C001", max_picks=4, auto_promote=True)

        self.assertEqual(res["target_id"], "MW_106-C001")
        self.assertTrue(res["is_cosplay_pack"])
        self.assertEqual(len(res["saved_mw_4x3"]), 4)
        self.assertEqual(res["saved_ig_4x5"], [])
        self.assertEqual(res["purged_inbox_files"], 4)

        # Verify 2400x1800 01_EmberStage_HERO_...jpg inside 07_Real_Print_Photos/
        photos_dir = self.mw106_shiroko / "07_Real_Print_Photos"
        hero_name = res["saved_mw_4x3"][0]
        self.assertTrue(hero_name.startswith("01_EmberStage_HERO_"), f"Unexpected hero filename: {hero_name}")
        hero_path = photos_dir / hero_name
        self.assertTrue(hero_path.is_file())
        with Image.open(hero_path) as im:
            self.assertEqual(im.size, (2400, 1800))

        # No-Instagram-Spam rule: ZERO Instagram_Ready/ directory created on cosplay pack by default!
        self.assertFalse((self.mw106_shiroko / "Instagram_Ready").exists())

        # Verify auto-promotion ran cleanly and created BOTH MakerWorld_Ready/ and Facebook_And_Community_Ready/
        promo = res.get("promotion")
        self.assertIsInstance(promo, dict)
        self.assertTrue(promo["ok"], f"Expected promotion ok=True, got: {promo}")
        self.assertTrue(promo["promoted"])
        self.assertEqual(promo["found_real_photos"], 4)  # All 4 EmberStage shots accepted (none dropped as CAD!)
        self.assertFalse(promo["catalog_synced"])

        ready_dir = self.mw106_shiroko / "MakerWorld_Ready"
        fb_dir = self.mw106_shiroko / "Facebook_And_Community_Ready"
        self.assertTrue(ready_dir.is_dir())
        self.assertTrue(fb_dir.is_dir())

        # Verify MakerWorld_Ready covers, 3 un-annotated real-life photos, updated docx, CAD slides, PDF, and .3mf
        with Image.open(ready_dir / "01_Cover_Web_4x3_2400x1800.jpg") as im_web:
            self.assertEqual(im_web.size, (2400, 1800))
        with Image.open(ready_dir / "02_Cover_App_3x4_1800x2400.jpg") as im_app:
            self.assertEqual(im_app.size, (1800, 2400))
        for rl_name in (
            "03_RealLife_Print_01_4x3.jpg",
            "04_RealLife_Print_02_4x3.jpg",
            "05_RealLife_Print_03_4x3.jpg",
            "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
            "10_DOC_Print_And_Mount_Guide_BOM.pdf",
        ):
            self.assertTrue((ready_dir / rl_name).is_file(), f"Missing expected MakerWorld_Ready file: {rl_name}")
        self.assertEqual(len(list(ready_dir.glob("*.3mf"))), 1)

        # Verify Facebook_And_Community_Ready has draft + 4 clean real-print photos (ZERO CAD renders!)
        self.assertTrue((fb_dir / "00_COMMUNITY_POST_DRAFT.md").is_file())
        fb_jpgs = sorted(p.name for p in fb_dir.glob("*.jpg"))
        self.assertEqual(
            fb_jpgs,
            [
                "01_FB_Hero_RealPrint.jpg",
                "02_FB_Detail_01.jpg",
                "03_FB_Detail_02.jpg",
                "04_FB_Detail_03.jpg",
            ],
        )

    def test_ingest_cosplay_pack_respects_explicit_include_ig_and_refusal_safety(self) -> None:
        # 1. Only 1 real photo for MW_106-C001 with auto_promote=True + include_ig=True:
        #    Photo MUST still be saved, IG created ONLY because include_ig=True, and promotion MUST refuse cleanly (< 2 photos).
        self._seed_flat_inbox_shoot(
            ts="20261215_150000",
            code_tag="MW106_C001",
            model_id="MW106_C001",
            subject_tag="Shiroko",
            shots=[(0, 1, "warm_key", (120, 180, 225))],
        )
        res = esi.ingest_target_from_inbox("shiroko", max_picks=5, include_ig=True, auto_promote=True)
        self.assertEqual(len(res["saved_mw_4x3"]), 1)
        self.assertEqual(len(res["saved_ig_4x5"]), 1)
        self.assertTrue((self.mw106_shiroko / "Instagram_Ready" / "_EmberStage_4x5_Sources").is_dir())
        self.assertFalse(res["promotion"]["promoted"])
        self.assertTrue(res["promotion"]["needs_real_photos"])
        self.assertFalse((self.mw106_shiroko / "MakerWorld_Ready").exists())

        # 2. Protected MW_100-C001 with auto_promote=True: saves real photos cleanly and reports PermissionError without crashing
        self._seed_flat_inbox_shoot(
            ts="20261215_151000",
            code_tag="MW100_C001",
            model_id="MW_100-C001",
            subject_tag="Furina",
            shots=[
                (0, 1, "warm_key", (90, 140, 230)),
                (80, 2, "teal_gold", (110, 160, 240)),
            ],
        )
        res_100 = esi.ingest_target_from_inbox("MW_100-C001", max_picks=2, auto_promote=True)
        self.assertEqual(len(res_100["saved_mw_4x3"]), 2)
        self.assertFalse((self.mw100_furina / "Instagram_Ready").exists())
        self.assertFalse(res_100["promotion"]["ok"])
        self.assertIn("MW_100", str(res_100["promotion"].get("error", "")))

    def test_ingest_legacy_mw19_preserves_instagram_ready_default(self) -> None:
        self._seed_flat_inbox_shoot(
            ts="20261215_160000",
            code_tag="MW19",
            model_id="MW_19_Cat_Butt_Christmas_Ornament_Bauble",
            subject_tag="Cat Butt Ornament",
            shots=[
                (0, 1, "warm_key", (215, 165, 110)),
                (80, 2, "teal_gold", (195, 145, 100)),
            ],
        )
        res = esi.ingest_target_from_inbox("MW_19", max_picks=2)
        self.assertEqual(res["target_id"], "MW_19_Cat_Butt_Christmas_Ornament_Bauble")
        self.assertFalse(res["is_cosplay_pack"])
        self.assertEqual(len(res["saved_mw_4x3"]), 2)
        self.assertEqual(len(res["saved_ig_4x5"]), 2)
        self.assertNotIn("promotion", res)

        legacy_dir = self.mw_dir / "MW_19_Cat_Butt_Christmas_Ornament_Bauble"
        ig_dir = legacy_dir / "Instagram_Ready" / "_EmberStage_4x5_Sources"
        self.assertTrue(ig_dir.is_dir())
        with Image.open(ig_dir / res["saved_ig_4x5"][0]) as im_ig:
            self.assertEqual(im_ig.size, (1440, 1800))

    def test_ingest_unprimed_cosplay_pack_skips_auto_promote_cleanly(self) -> None:
        self._seed_flat_inbox_shoot(
            ts="20261215_162000",
            code_tag="MW106_C002",
            model_id="MW_106-C002",
            subject_tag="Hoshino",
            shots=[
                (0, 1, "warm_key", (235, 165, 195)),
                (80, 2, "teal_gold", (225, 155, 185)),
            ],
        )
        res = esi.ingest_target_from_inbox("MW_106-C002", max_picks=2, auto_promote=True)
        self.assertEqual(len(res["saved_mw_4x3"]), 2)
        self.assertEqual(res["saved_ig_4x5"], [])
        self.assertFalse((self.mw106_hoshino / "Instagram_Ready").exists())
        self.assertFalse((self.mw106_hoshino / "MakerWorld_Ready").exists())
        self.assertTrue(res["promotion"]["skipped"])
        self.assertFalse(res["promotion"]["promoted"])

    def test_cli_sync_catalog_and_ingest_auto_promote_flags(self) -> None:
        # 1. CLI sync-catalog --include-primed-cosplay
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", ["emberstage_ingest.py", "sync-catalog", "--include-primed-cosplay"]):
            with redirect_stdout(buf):
                esi.main()
        cat_path = self.rig_dir / "04_Pi5_Studio_Server_And_PWA_Data" / "cosplaydad_models.json"
        cat_data = json.loads(cat_path.read_text(encoding="utf-8"))
        self.assertEqual(cat_data["cosplay_packs_mode"], "primed")
        self.assertIn("MW_106-C001", {m["id"] for m in cat_data["models"]})
        self.assertNotIn("MW_106-C002", {m["id"] for m in cat_data["models"]})

        # 2. CLI ingest --target MW106_C001 --auto-promote
        self._seed_flat_inbox_shoot(
            ts="20261215_170000",
            code_tag="MW106_C001",
            model_id="MW106_C001",
            subject_tag="Shiroko",
            shots=[
                (0, 1, "warm_key", (105, 175, 225)),
                (80, 2, "teal_gold", (170, 135, 95)),
            ],
        )
        buf2 = io.StringIO()
        with (
            mock.patch.object(catalog_mod, "write_cosplay_catalog", side_effect=AssertionError("Must not sync live catalog")),
            mock.patch.object(sys, "argv", ["emberstage_ingest.py", "ingest", "--target", "MW106_C001", "--auto-promote"]),
            redirect_stdout(buf2),
        ):
            esi.main()
        cli_res = json.loads(buf2.getvalue())
        self.assertEqual(cli_res["target_id"], "MW_106-C001")
        self.assertEqual(cli_res["saved_ig_4x5"], [])
        self.assertTrue(cli_res["promotion"]["promoted"])
        self.assertTrue((self.mw106_shiroko / "MakerWorld_Ready").is_dir())
        self.assertFalse((self.mw106_shiroko / "Instagram_Ready").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
