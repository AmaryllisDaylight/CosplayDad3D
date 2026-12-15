#!/usr/bin/env python3
"""
@CosplayDad3D — Automated Cosplay Pipeline Regression Test Suite
================================================================
Standalone `unittest` / `pytest`-compatible regression tests verifying all
critical invariants of the `@CosplayDad3D` Multi-Franchise Cosplay Accessories
pipeline (`MW_100`–`MW_117`) and public PWA catalog (`pwa_public/accessories.html`).

100% LOCAL & READ-ONLY against Google Drive:
  - Zero files are ever written to Google Drive.
  - All mesh, STL, Markdown, and `.docx` fixtures are isolated in `tempfile.TemporaryDirectory()`.

Usage:
    python c:\\P\\CosplayDad3D\\tests\\test_cosplay_pipeline_suite.py
    python -m unittest discover -s c:\\P\\CosplayDad3D\\tests -v
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from unittest import mock

import manifold3d as mf
import numpy as np
import trimesh
from docx import Document
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
PWA_DIR = REPO_ROOT / "pwa_public"

for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "franchises"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_makerworld_primed as bmp  # noqa: E402
import cosplay_series_engine as cse  # noqa: E402
import path_config  # noqa: E402
from cosplay_techwear_and_tactical_primitives import _beveled_poly  # noqa: E402
from manifold_seal_utils import audit_stl_watertight  # noqa: E402
from mw99_hero_sculpt_engine import _write_bin_stl, apply_mw99_dome_wrap  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_HTML_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)


class _HtmlBalanceParser(HTMLParser):
    """Strict HTML open/close tag balance verifier for standalone PWA pages."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, tuple[int, int]]] = []
        self.errors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t not in _HTML_VOID_TAGS:
            self.stack.append((t, self.getpos()))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _HTML_VOID_TAGS:
            return
        if not self.stack:
            self.errors.append(f"Unexpected closing </{t}> at line {self.getpos()[0]}")
            return
        top, pos = self.stack.pop()
        if top != t:
            self.errors.append(
                f"Mismatched </{t}> at line {self.getpos()[0]} "
                f"(expected </{top}> opened at line {pos[0]})"
            )


def _audit_manifold_geometry(solid: mf.Manifold, label: str) -> dict[str, Any]:
    """
    Compute watertightness, island count, upward Z=0 folded-web area,
    top-down raycast normal inversion count, and binary STL seal metrics.
    """
    if solid.status() != mf.Error.NoError:
        raise AssertionError(f"{label}: manifold status is {solid.status()} (expected NoError)")

    mm = solid.to_mesh()
    verts = np.asarray(mm.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mm.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=tris, process=True)

    islands = len(tm.split(only_watertight=False))
    mf_islands = len(solid.decompose())

    v0 = tm.vertices[tm.faces[:, 0]]
    v1 = tm.vertices[tm.faces[:, 1]]
    v2 = tm.vertices[tm.faces[:, 2]]
    fn = tm.face_normals
    fa = tm.area_faces
    z_min = float(tm.bounds[0][2])
    z_max = float(tm.bounds[1][2])

    # Any triangle lying on the Z=z_min bed whose normal points UP (+Z) signals concave fan folding
    on_z0 = (v0[:, 2] <= z_min + 0.05) & (v1[:, 2] <= z_min + 0.05) & (v2[:, 2] <= z_min + 0.05)
    upward_z0_area = float(np.sum(fa[on_z0 & (fn[:, 2] > 0.5)]))

    # Asymmetric 23x23 downward ray grid avoids exact symmetry seams while probing full footprint
    xs = np.linspace(float(tm.bounds[0][0]) + 0.37, float(tm.bounds[1][0]) - 0.53, 23)
    ys = np.linspace(float(tm.bounds[0][1]) + 0.41, float(tm.bounds[1][1]) - 0.59, 23)
    gx, gy = np.meshgrid(xs, ys)
    origins = np.column_stack([gx.ravel(), gy.ravel(), np.full(gx.size, z_max + 10.0)])
    dirs = np.tile(np.array([0.0, 0.0, -1.0]), (gx.size, 1))

    locs, idx_ray, idx_tri = tm.ray.intersects_location(
        ray_origins=origins,
        ray_directions=dirs,
        multiple_hits=True,
    )
    best_hit: dict[int, tuple[float, int]] = {}
    for loc, r_id, t_id in zip(locs, idx_ray, idx_tri):
        z_hit = float(loc[2])
        r_int = int(r_id)
        if r_int not in best_hit or z_hit > best_hit[r_int][0]:
            best_hit[r_int] = (z_hit, int(t_id))

    inv_top_rays = sum(1 for _, (_, t_id) in best_hit.items() if float(fn[t_id][2]) <= 0.0)

    # Round-trip temp binary STL verification via manifold_seal_utils
    with tempfile.TemporaryDirectory() as td:
        stl_path = Path(td) / f"{label}.stl"
        _write_bin_stl(stl_path, verts, tris.astype(np.uint32), hdr_txt=f"Test {label}")
        stl_audit = audit_stl_watertight(stl_path)

    return {
        "is_watertight": bool(tm.is_watertight),
        "volume": float(tm.volume),
        "islands": islands,
        "mf_islands": mf_islands,
        "upward_z0_area": upward_z0_area,
        "inv_top_rays": inv_top_rays,
        "ray_hits": len(best_hit),
        "stl_audit": stl_audit,
    }


def _extract_docx_all_text(docx_path: Path) -> str:
    """Extract all paragraph and table text from a generated `.docx` file."""
    doc = Document(str(docx_path))
    chunks: list[str] = [p.text for p in doc.paragraphs if p.text]
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                if cell.text:
                    chunks.append(cell.text)
    return "\n".join(chunks)


# ---------------------------------------------------------------------------
# 1. path_config.py Drive Pop-Up Guard Test
# ---------------------------------------------------------------------------

class TestPathConfigDrivePopupGuard(unittest.TestCase):
    def test_is_gdrive_running_returns_bool(self) -> None:
        res = path_config._is_gdrive_running()
        self.assertIsInstance(res, bool)

    def test_is_gdrive_running_tasklist_parsing_and_failsafe(self) -> None:
        with mock.patch.object(path_config.os, "name", "nt"):
            proc_running = mock.Mock(stdout='"GoogleDriveFS.exe","1234","Console","1","120,000 K"\n')
            with mock.patch.object(path_config.subprocess, "run", return_value=proc_running):
                self.assertTrue(path_config._is_gdrive_running())

            proc_none = mock.Mock(stdout="INFO: No tasks are running which match the specified criteria.\n")
            with mock.patch.object(path_config.subprocess, "run", return_value=proc_none):
                self.assertFalse(path_config._is_gdrive_running())

            with mock.patch.object(path_config.subprocess, "run", side_effect=OSError("tasklist unavailable")):
                # Fail-safe must return True so GoogleDriveFS.exe is NEVER popped to foreground on error
                self.assertTrue(path_config._is_gdrive_running())

    def test_find_drive_root_never_calls_popen_when_drive_already_running(self) -> None:
        env_clean = {k: v for k, v in os.environ.items() if k != "COSPLAYDAD_DRIVE_ROOT"}
        with (
            mock.patch.dict(os.environ, env_clean, clear=True),
            mock.patch.object(path_config, "_scan_drive_candidates", return_value=None) as mock_scan,
            mock.patch.object(path_config, "_is_gdrive_running", return_value=True) as mock_running,
            mock.patch.object(path_config.time, "sleep", return_value=None),
            mock.patch.object(path_config.subprocess, "Popen") as mock_popen,
        ):
            root = path_config.find_drive_root()
            self.assertEqual(root, Path(r"G:\My Drive\!cosplaydad3d"))
            mock_running.assert_called_once()
            self.assertGreaterEqual(mock_scan.call_count, 3)
            mock_popen.assert_not_called()

    def test_find_drive_root_recovers_after_transient_none_without_popen(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fake_drive = Path(td) / "!cosplaydad3d"
            fake_drive.mkdir()
            scan_seq = [None, None, None, None, fake_drive]
            env_clean = {k: v for k, v in os.environ.items() if k != "COSPLAYDAD_DRIVE_ROOT"}
            with (
                mock.patch.dict(os.environ, env_clean, clear=True),
                mock.patch.object(path_config, "_scan_drive_candidates", side_effect=scan_seq),
                mock.patch.object(path_config, "_is_gdrive_running", return_value=True),
                mock.patch.object(path_config.time, "sleep", return_value=None),
                mock.patch.object(path_config.subprocess, "Popen") as mock_popen,
            ):
                root = path_config.find_drive_root()
                self.assertEqual(root, fake_drive)
                mock_popen.assert_not_called()

    def test_find_drive_root_honors_no_autostart_env_flag(self) -> None:
        env_guard = {k: v for k, v in os.environ.items() if k != "COSPLAYDAD_DRIVE_ROOT"}
        env_guard["COSPLAYDAD_NO_AUTOSTART_DRIVE"] = "1"
        with (
            mock.patch.dict(os.environ, env_guard, clear=True),
            mock.patch.object(path_config, "_scan_drive_candidates", return_value=None),
            mock.patch.object(path_config, "_is_gdrive_running", return_value=False),
            mock.patch.object(path_config.time, "sleep", return_value=None),
            mock.patch.object(path_config.subprocess, "Popen") as mock_popen,
        ):
            _ = path_config.find_drive_root()
            mock_popen.assert_not_called()


# ---------------------------------------------------------------------------
# 2. cosplay_techwear_and_tactical_primitives.py `_beveled_poly()` Torture Test
# ---------------------------------------------------------------------------

class TestBeveledPolyTorture(unittest.TestCase):
    def _assert_clean_solid(self, solid: mf.Manifold, label: str) -> None:
        rep = _audit_manifold_geometry(solid, label)
        self.assertTrue(rep["is_watertight"], f"{label}: mesh not watertight")
        self.assertGreater(rep["volume"], 10.0, f"{label}: degenerate/negative volume {rep['volume']}")
        self.assertEqual(rep["islands"], 1, f"{label}: expected 1 island, got {rep['islands']}")
        self.assertEqual(rep["mf_islands"], 1, f"{label}: expected 1 manifold island, got {rep['mf_islands']}")
        self.assertEqual(
            rep["upward_z0_area"],
            0.0,
            f"{label}: detected upward-facing Z=0 folded web area ({rep['upward_z0_area']:.4f} mm^2)",
        )
        self.assertEqual(
            rep["inv_top_rays"],
            0,
            f"{label}: detected {rep['inv_top_rays']} inverted top-surface ray hits",
        )
        self.assertGreater(rep["ray_hits"], 50, f"{label}: too few top-down ray hits ({rep['ray_hits']})")
        stl_audit = rep["stl_audit"]
        self.assertTrue(stl_audit["is_closed_manifold"], f"{label}: STL audit failed: {stl_audit}")
        self.assertEqual(stl_audit["open_edges"], 0, f"{label}: STL has open edges")
        self.assertEqual(stl_audit["nonmanifold_edges"], 0, f"{label}: STL has nonmanifold edges")

    def test_convex_box(self) -> None:
        pts = np.array([[-18.0, -12.0], [18.0, -12.0], [18.0, 12.0], [-18.0, 12.0]], dtype=np.float64)
        solid = _beveled_poly(pts, z_thick=5.0, bevel=0.85, bot_bevel=0.25, name="torture_convex_box")
        self._assert_clean_solid(solid, "convex_box")

    def test_deep_concave_u_arch(self) -> None:
        # Deep horseshoe / U-arch whose centroid (0, +2.6) lies strictly OUTSIDE the polygon notch
        pts = np.array(
            [
                [-22.0, -18.0],
                [22.0, -18.0],
                [22.0, 22.0],
                [12.0, 22.0],
                [12.0, -6.0],
                [-12.0, -6.0],
                [-12.0, 22.0],
                [-22.0, 22.0],
            ],
            dtype=np.float64,
        )
        solid = _beveled_poly(pts, z_thick=5.2, bevel=0.85, bot_bevel=0.25, name="torture_u_arch")
        self._assert_clean_solid(solid, "deep_concave_u_arch")

    def test_spiky_8_point_star(self) -> None:
        pts = np.array(
            [
                (
                    (26.0 if k % 2 == 0 else 8.0) * math.cos(k * math.pi / 8.0),
                    (26.0 if k % 2 == 0 else 8.0) * math.sin(k * math.pi / 8.0),
                )
                for k in range(16)
            ],
            dtype=np.float64,
        )
        solid = _beveled_poly(
            pts,
            z_thick=5.0,
            bevel=0.85,
            bot_bevel=0.25,
            center_peak_add=1.2,
            name="torture_8pt_star",
        )
        self._assert_clean_solid(solid, "spiky_8pt_star")

    def test_dome_wrapped_concave_u_arch(self) -> None:
        pts = np.array(
            [
                [-22.0, -18.0],
                [22.0, -18.0],
                [22.0, 22.0],
                [12.0, 22.0],
                [12.0, -6.0],
                [-12.0, -6.0],
                [-12.0, 22.0],
                [-22.0, 22.0],
            ],
            dtype=np.float64,
        )
        u_flat = _beveled_poly(pts, z_thick=5.2, bevel=0.85, bot_bevel=0.25, name="torture_u_arch_for_dome")
        u_domed = apply_mw99_dome_wrap(u_flat, r_horiz=82.0, r_vert=130.0)
        self._assert_clean_solid(u_domed, "dome_wrapped_concave_u_arch")


# ---------------------------------------------------------------------------
# 3. cosplay_series_engine.py Hard-Lock Guard Test
# ---------------------------------------------------------------------------

class TestCosplaySeriesHardLockGuard(unittest.TestCase):
    BASE = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models")

    def test_rejects_mw100_genshin_accessories(self) -> None:
        blocked = [
            self.BASE / "MW_100_Genshin_Accessories",
            self.BASE / "MW_100_Genshin_Accessories" / "C003_Furina_Accessories" / "ACCESSORY_MANIFEST.json",
            self.BASE / "mw_100_genshin_accessories" / "05_Final_STL_Under500k" / "test.stl",
            Path("MW_100") / "file.stl",
        ]
        for target in blocked:
            with self.subTest(target=str(target)):
                with self.assertRaises(PermissionError):
                    cse.assert_writable_series_path(target)

    def test_rejects_mw37al_to_mw58al_approved_locked_folders(self) -> None:
        for num in (37, 38, 42, 45, 50, 54, 58):
            target = self.BASE / f"MW_{num}AL_Armor_Kit" / "05_Final_STL_Under500k" / f"MW{num}_Clean_mm.stl"
            with self.subTest(target=str(target)):
                with self.assertRaises(PermissionError):
                    cse.assert_writable_series_path(target)
        # Also verify lowercase AL and future MW_101AL_* lock protection
        with self.assertRaises(PermissionError):
            cse.assert_writable_series_path(self.BASE / "mw_48al_bracer" / "part.stl")
        with self.assertRaises(PermissionError):
            cse.assert_writable_series_path(self.BASE / "MW_101AL_Honkai_Locked" / "part.stl")

    def test_rejects_legacy_mw01_to_mw99_paths(self) -> None:
        legacy_samples = [
            self.BASE / "MW_01_EmberCore_Bracer" / "05_Final_STL_Under500k" / "bracer.stl",
            self.BASE / "MW_09_Prop" / "MODEL_LISTING.md",
            self.BASE / "MW_15_Mask" / "test.stl",
            self.BASE / "MW_60_Flinns_Lantern" / "05_Final_STL_Under500k" / "LED_1.stl",
            self.BASE / "MW_60A_Flinns_Lantern_XL" / "MODEL_LISTING.md",
            self.BASE / "MW_66_Lumine_Inteyvat_Hair_Flowers" / "flower.stl",
            self.BASE / "MW_99_Furina_Cosplay_Kit" / "05_Final_STL_Under500k" / "brooch.stl",
        ]
        for target in legacy_samples:
            with self.subTest(target=str(target)):
                with self.assertRaises(PermissionError):
                    cse.assert_writable_series_path(target)

    def test_permits_all_mw101_to_mw117_series_paths(self) -> None:
        for num in range(101, 118):
            series_code = f"MW_{num}"
            cfg = cse.SERIES_REGISTRY[series_code]
            target = self.BASE / cfg.series_folder / "C001_Hero_Accessories" / "05_Final_STL_Under500k" / f"{cfg.file_prefix}_C001_H01_mm.stl"
            with self.subTest(series=series_code):
                cse.assert_writable_series_path(target)
        # Root Master Dashboard index is also writable
        cse.assert_writable_series_path(self.BASE / "COSPLAY_ACCESSORIES_MASTER_INDEX.md")

    def test_get_series_config_blocks_mw100_and_al(self) -> None:
        with self.assertRaises(PermissionError):
            cse.get_series_config("MW_100")
        with self.assertRaises(PermissionError):
            cse.get_series_config("MW_50AL_Bracer")


# ---------------------------------------------------------------------------
# 4. pwa_public/cosplay_accessories_catalog.json Integrity Test
# ---------------------------------------------------------------------------

class TestCatalogJsonIntegrity(unittest.TestCase):
    CATALOG_PATH = PWA_DIR / "cosplay_accessories_catalog.json"
    REQUIRED_FRANCHISE_KEYS = frozenset(
        {
            "series",
            "folder",
            "franchise",
            "short",
            "rights_holder",
            "ip_tier",
            "count",
            "stls",
            "heroes",
            "curved",
            "pcs",
            "plates",
            "pla_g",
            "built",
            "primed",
            "ready",
            "published",
        }
    )
    REQUIRED_PACK_KEYS = frozenset(
        {
            "series",
            "franchise",
            "rights_holder",
            "ip_tier",
            "code",
            "folder",
            "character",
            "stls",
            "heroes",
            "curved",
            "pcs",
            "pla_g",
            "plates",
            "flagged",
            "status",
            "tags",
            "rel_path",
        }
    )

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_bytes = cls.CATALOG_PATH.read_bytes()
        cls.data = json.loads(cls.raw_bytes.decode("utf-8"))

    def test_valid_json_and_under_300kb(self) -> None:
        self.assertTrue(self.CATALOG_PATH.is_file())
        self.assertLess(
            len(self.raw_bytes),
            300 * 1024,
            f"Catalog size {len(self.raw_bytes):,} bytes exceeds 300 KB budget!",
        )
        for key in ("generated_at", "profile_url", "summary", "franchises", "packs"):
            self.assertIn(key, self.data)

    def test_exact_portfolio_counts(self) -> None:
        summary = self.data["summary"]
        franchises = self.data["franchises"]
        packs = self.data["packs"]

        self.assertEqual(summary["franchises"], 18)
        self.assertEqual(len(franchises), 18)
        self.assertEqual(summary["characters"], 497)
        self.assertEqual(len(packs), 497)
        self.assertEqual(summary["stls"], 3954)
        self.assertEqual(sum(int(p["stls"]) for p in packs), 3954)
        self.assertEqual(sum(int(f["count"]) for f in franchises), 497)
        self.assertEqual(sum(int(f["stls"]) for f in franchises), 3954)

    def test_zero_missing_schema_keys_and_unique_pack_ids(self) -> None:
        for f in self.data["franchises"]:
            missing = self.REQUIRED_FRANCHISE_KEYS - set(f.keys())
            self.assertFalse(missing, f"Franchise {f.get('series')} missing keys: {missing}")

        seen_ids: set[str] = set()
        valid_statuses = {"built", "primed", "ready", "published"}
        valid_tiers = {"GREEN", "GREEN_FREE_ONLY", "PLATINUM_GREEN"}
        for p in self.data["packs"]:
            missing = self.REQUIRED_PACK_KEYS - set(p.keys())
            self.assertFalse(missing, f"Pack {p.get('series')}-{p.get('code')} missing keys: {missing}")
            pid = f"{p['series']}-{p['code']}"
            self.assertNotIn(pid, seen_ids, f"Duplicate pack ID: {pid}")
            seen_ids.add(pid)
            self.assertIn(p["status"], valid_statuses)
            self.assertIn(p["ip_tier"], valid_tiers)
            self.assertIsInstance(p["tags"], list)
            self.assertGreater(p["stls"], 0)
            self.assertGreaterEqual(p["plates"], 1)
            self.assertGreater(p["pla_g"], 0.0)

    def test_zero_forbidden_streaming_marks_in_riot_and_cdpr_series(self) -> None:
        riot_banned = ("arcane", "netflix", "fortiche")
        cdpr_banned = ("netflix", "edgerunners")

        for f in self.data["franchises"]:
            blob = json.dumps(f, ensure_ascii=False).lower()
            if f["series"] in ("MW_107", "MW_108"):
                self.assertEqual(f["ip_tier"], "GREEN_FREE_ONLY")
                for tok in riot_banned:
                    self.assertNotIn(tok, blob, f"Forbidden token '{tok}' in franchise {f['series']}")
            if f["series"] == "MW_112":
                for tok in cdpr_banned:
                    self.assertNotIn(tok, blob, f"Forbidden token '{tok}' in franchise MW_112")

        for p in self.data["packs"]:
            blob = json.dumps(p, ensure_ascii=False).lower()
            if p["series"] in ("MW_107", "MW_108"):
                self.assertEqual(p["ip_tier"], "GREEN_FREE_ONLY")
                for tok in riot_banned:
                    self.assertNotIn(tok, blob, f"Forbidden token '{tok}' in {p['series']}-{p['code']}")
            if p["series"] == "MW_112":
                for tok in cdpr_banned:
                    self.assertNotIn(tok, blob, f"Forbidden token '{tok}' in MW_112-{p['code']}")


# ---------------------------------------------------------------------------
# 5. pwa_public/accessories.html Syntax & Asset Integrity Test
# ---------------------------------------------------------------------------

class TestAccessoriesPwaIntegrity(unittest.TestCase):
    ACCESSORIES_HTML = PWA_DIR / "accessories.html"
    INDEX_HTML = PWA_DIR / "index.html"
    LINKS_HTML = PWA_DIR / "links.html"

    def test_accessories_html_balanced_tags(self) -> None:
        html_text = self.ACCESSORIES_HTML.read_text(encoding="utf-8")
        parser = _HtmlBalanceParser()
        parser.feed(html_text)
        parser.close()
        self.assertEqual(parser.errors, [], f"HTML balance errors: {parser.errors}")
        self.assertEqual(parser.stack, [], f"Unclosed HTML tags: {parser.stack}")

    def test_accessories_inline_scripts_pass_node_check(self) -> None:
        html_text = self.ACCESSORIES_HTML.read_text(encoding="utf-8")
        scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", html_text, flags=re.S | re.I)
        self.assertGreaterEqual(len(scripts), 1, "Expected at least 1 inline <script> block")
        with tempfile.TemporaryDirectory() as td:
            for idx, body in enumerate(scripts):
                js_path = Path(td) / f"accessories_script_{idx}.js"
                js_path.write_text(body, encoding="utf-8")
                proc = subprocess.run(
                    ["node", "--check", str(js_path)],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"node --check failed on script #{idx}: {proc.stderr}",
                )

    def test_accessories_squad_build_cart_features_and_bom_math(self) -> None:
        html_text = self.ACCESSORIES_HTML.read_text(encoding="utf-8")
        for needle in (
            "cosplaydad3d_squad_cart_v1",
            "+ Add to Build List",
            "✓ In Build List",
            "squadCartPill",
            "cartDrawer",
            "Copy Squad Build Plan (Markdown)",
            "Share Squad URL",
            "PLA_BUFFER_MULT = 1.15",
            "HOURS_PER_PLATE_P2S = 2.2",
        ):
            self.assertIn(needle, html_text, f"Missing expected Build Cart feature marker: {needle}")

        # Run functional BOM verification in Node against real catalog entries
        node_driver = r"""
const fs = require("fs");
const html = fs.readFileSync(process.argv[1], "utf8");
const cat = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const js = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const cutIdx = js.indexOf('document.getElementById("searchInput").addEventListener');
const sandbox = new Function("window", "document", js.slice(0, cutIdx) + "\nreturn { normalizeCartCode, computeSquadEstimate, buildSquadMarkdown, buildSquadShareUrl, STATE };");
const env = sandbox(
  { location: { origin: "https://cosplaydad3d.web.app", pathname: "/accessories.html", href: "https://cosplaydad3d.web.app/accessories.html", search: "", protocol: "https:" } },
  {}
);
const byId = Object.fromEntries(cat.packs.map(p => [`${p.series}-${p.code}`, p]));
const ids = ["MW_101-C001", "MW_106-C001", "MW_114-C001", "MW_100-C004"];
env.STATE.cart = ids;
const squad = ids.map(id => byId[id]);
const est = env.computeSquadEstimate(squad);
const out = {
  norm1: env.normalizeCartCode("mw101-c001"),
  norm2: env.normalizeCartCode("MW_106_C001"),
  shareUrl: env.buildSquadShareUrl(),
  charCount: est.charCount,
  totalStls: est.totalStls,
  totalPcs: est.totalPcs,
  totalPlates: est.totalPlates,
  rawPlaG: est.rawPlaG,
  bufferedPlaG: est.bufferedPlaG,
  spools1kg: est.spools1kg,
  estHours: est.estHours,
  hwNames: est.hardware.map(h => h.item),
  md: env.buildSquadMarkdown(squad, est),
};
console.log(JSON.stringify(out));
"""
        proc = subprocess.run(
            [
                "node",
                "-e",
                node_driver,
                str(self.ACCESSORIES_HTML),
                str(PWA_DIR / "cosplay_accessories_catalog.json"),
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, f"Node BOM simulation failed: {proc.stderr}")
        res = json.loads(proc.stdout)
        self.assertEqual(res["norm1"], "MW_101-C001")
        self.assertEqual(res["norm2"], "MW_106-C001")
        self.assertEqual(
            res["shareUrl"],
            "https://cosplaydad3d.web.app/accessories.html?cart=MW_101-C001,MW_106-C001,MW_114-C001,MW_100-C004",
        )
        self.assertEqual(res["charCount"], 4)
        self.assertAlmostEqual(res["bufferedPlaG"], res["rawPlaG"] * 1.15, places=4)
        self.assertAlmostEqual(res["estHours"], res["totalPlates"] * 2.2, places=4)
        self.assertGreaterEqual(res["spools1kg"], 1)
        hw_blob = " | ".join(res["hwNames"])
        self.assertIn("Ø8×3mm N52 Neodymium Magnets", hw_blob)
        self.assertIn("32mm Locking Brooch Bar Pins", hw_blob)
        self.assertIn("Ø3.0mm Clear Acrylic Rods", hw_blob)
        self.assertIn("1-inch (25mm) Webbing / Heavy Elastic Strap", hw_blob)
        self.assertIn("Gel CA Superglue + E6000", hw_blob)
        self.assertIn("# @CosplayDad3D — Cosplay Squad Build Plan (4 Characters)", res["md"])

    def test_index_and_links_html_link_to_accessories_html(self) -> None:
        index_txt = self.INDEX_HTML.read_text(encoding="utf-8")
        links_txt = self.LINKS_HTML.read_text(encoding="utf-8")
        self.assertIn('href="accessories.html"', index_txt)
        self.assertIn('href="accessories.html"', links_txt)


# ---------------------------------------------------------------------------
# 6. build_makerworld_primed.py Dry-Run / Riot IP Guardrail Test
# ---------------------------------------------------------------------------

class TestBuildMakerWorldPrimedRiotGuardrail(unittest.TestCase):
    def _make_synthetic_riot_char_dir(
        self,
        root: Path,
        series_code: str,
        char_code: str,
        slug: str,
        character: str,
        game: str,
    ) -> Path:
        char_dir = root / f"{char_code}_{slug}_Accessories"
        (char_dir / "06_Bambu_3MF_Profile").mkdir(parents=True, exist_ok=True)
        (char_dir / "07_Real_Print_Photos").mkdir(parents=True, exist_ok=True)
        (char_dir / "MakerWorld_Primed").mkdir(parents=True, exist_ok=True)

        # Tiny placeholder PNGs & .3mf file (strictly inside TemporaryDirectory)
        img = Image.new("RGB", (64, 48), (24, 28, 36))
        img.save(char_dir / "07_Real_Print_Photos" / f"01_{series_code}_{char_code}_Complete_Catalog_Proof.png")
        img.save(char_dir / "07_Real_Print_Photos" / f"02_{series_code}_{char_code}_Group_Hero_Clay.png")
        img.save(char_dir / "07_Real_Print_Photos" / f"05_{series_code}_{char_code}_Bespoke_Heroes_Proof.png")
        (char_dir / "06_Bambu_3MF_Profile" / f"{series_code.replace('_', '')}_{char_code}_{slug}_Complete_Kit.3mf").write_bytes(
            b"PK\x05\x06" + b"\x00" * 18
        )

        cfg = cse.SERIES_REGISTRY[series_code]
        manifest = {
            "project_id": f"{series_code}-{char_code}",
            "series_code": series_code,
            "code": char_code,
            "slug": slug,
            "character": character,
            "game": game,
            "rights_holder": "Riot Games",
            "ip_tier": "GREEN_FREE_ONLY",
            "ip_disclaimer": cfg.ip_disclaimer,
            "total_unique_stls": 3,
            "total_printed_pieces": 5,
            "total_full_costume_pla_g": 118.4,
            "curved_hero_parts_mw99_style": ["H01"],
            "flagged_complex_for_manual_sculpt": [],
            "pieces": [
                {
                    "id": "H01",
                    "file": f"{cfg.file_prefix}_{char_code}_H01_Shoulder_Crest_Pauldron_x1_mm.stl",
                    "body_zone": "Shoulder Pauldron",
                    "print_qty": 1,
                    "est_pla_g": 64.2,
                    "dims_mm": [112.0, 84.0, 26.0],
                    "curved_mw99_style": True,
                    "mw99_bespoke_hero": True,
                    "mount_rig": "Twin underside 1-inch webbing strap bridges + Ø8x2mm magnet pocket",
                },
                {
                    "id": "H02",
                    "file": f"{cfg.file_prefix}_{char_code}_H02_Chest_Emblem_Brooch_x2_mm.stl",
                    "body_zone": "Chest Brooch",
                    "print_qty": 2,
                    "est_pla_g": 18.5,
                    "dims_mm": [52.0, 52.0, 7.2],
                    "curved_mw99_style": False,
                    "mw99_bespoke_hero": True,
                    "mount_rig": "32mm locking brooch pin channel + Ø8x2mm magnet pocket",
                },
                {
                    "id": "B01",
                    "file": f"{cfg.file_prefix}_{char_code}_B01_Belt_Buckle_Clasp_x2_mm.stl",
                    "body_zone": "Waist Belt",
                    "print_qty": 2,
                    "est_pla_g": 8.6,
                    "dims_mm": [48.0, 32.0, 6.5],
                    "curved_mw99_style": False,
                    "mw99_bespoke_hero": False,
                    "mount_rig": "25mm webbing strap pass-through slot",
                },
            ],
            "bambu_3mf_profile": {
                "layer_height_mm": 0.16,
                "machine": "Bambu Lab P2S / X1C / P1S / A1 (256x256x256 mm)",
                "plates": [
                    {
                        "plate_num": 1,
                        "name": "Flat Metallic Hardware",
                        "extruder_slot": 1,
                        "filament_color": "#D8B154",
                        "object_count": 4,
                        "objects_with_supports": 0,
                        "est_pla_g": 54.2,
                    },
                    {
                        "plate_num": 2,
                        "name": "Curved Shoulder Crest",
                        "extruder_slot": 2,
                        "filament_color": "#283040",
                        "object_count": 1,
                        "objects_with_supports": 1,
                        "est_pla_g": 64.2,
                    },
                ],
            },
        }
        (char_dir / "ACCESSORY_MANIFEST.json").write_text(
            json.dumps(manifest, indent=2),
            encoding="utf-8",
        )
        return char_dir

    def test_assert_ip_safe_rejects_forbidden_tv_and_streaming_tokens(self) -> None:
        for bad in (
            "Jinx Arcane Cosplay Hardware Kit",
            "Vi Netflix Cosplay Gauntlet Trim",
            "Fortiche Style Piltover Brooch",
            "Warhammer 40k Tactical Buckle",
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    bmp.assert_ip_safe(bad, "unit_test")
        # Original PC Game Canon title must pass cleanly
        bmp.assert_ip_safe("Vi Cosplay Hardware Kit - LoL", "unit_test")

    def test_riot_mw107_and_mw108_copy_enforces_green_free_only_and_aigc_no(self) -> None:
        cases = [
            ("MW_107", "C001", "Jett", "Jett (Duelist — Valorant)", "Valorant"),
            ("MW_108", "C002", "Vi", "Vi (The Piltover Enforcer — League of Legends)", "League of Legends (Game Canon)"),
        ]
        forbidden_tv_tokens = ("arcane", "netflix", "fortiche", "edgerunners")

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for series_code, char_code, slug, character, game in cases:
                with self.subTest(series=series_code, slug=slug):
                    char_dir = self._make_synthetic_riot_char_dir(
                        root, series_code, char_code, slug, character, game
                    )
                    ctx = bmp.load_pack_context(char_dir)

                    self.assertTrue(ctx.is_riot)
                    self.assertEqual(ctx.ip_tier, "GREEN_FREE_ONLY")
                    self.assertEqual(len(ctx.titles), 3)
                    for title in ctx.titles:
                        self.assertLessEqual(len(title), 50)
                        for tok in forbidden_tv_tokens:
                            self.assertNotIn(tok, title.lower())
                    for tag in ctx.tags:
                        for tok in forbidden_tv_tokens:
                            self.assertNotIn(tok, tag.lower())
                    self.assertIn("free fan art", ctx.tags)

                    checklist_path = bmp.write_checklist_md(ctx)
                    docx_path = bmp.write_upload_answers_docx(ctx)
                    self.assertTrue(checklist_path.is_file())
                    self.assertTrue(docx_path.is_file())

                    checklist_txt = checklist_path.read_text(encoding="utf-8")
                    docx_txt = _extract_docx_all_text(docx_path)

                    # Verify mandatory Riot GREEN_FREE_ONLY & AIGC = NO guardrails
                    self.assertIn("GREEN_FREE_ONLY", checklist_txt)
                    self.assertIn("DO NOT enroll in MakerWorld Exclusive Model Program", checklist_txt)
                    self.assertIn("**AIGC Declaration**: **`NO`**", checklist_txt)

                    self.assertIn("GREEN_FREE_ONLY", docx_txt)
                    self.assertIn("Legal Jibber Jabber", docx_txt)
                    self.assertIn("DO NOT ENROLL IN EXCLUSIVE PROGRAM", docx_txt)
                    self.assertIn("AIGC = NO", docx_txt)

                    # Verify ZERO forbidden TV/streaming marks anywhere in generated copy
                    combined_low = (checklist_txt + "\n" + docx_txt).lower()
                    for tok in forbidden_tv_tokens:
                        self.assertNotIn(
                            tok,
                            combined_low,
                            f"Forbidden TV/streaming mark '{tok}' leaked into {series_code} primed copy!",
                        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
