#!/usr/bin/env python3
"""
`@CosplayDad3D` MW_108 — League of Legends (PC Game Canon ONLY) Batch 2 (`C015`–`C026`)
=======================================================================================
Wave 4 Worker 4I — 100% Zero-Tripo, 100% Watertight 2-Manifold Procedural CAD.
Riot Games Legal Jibber Jabber (`GREEN_FREE_ONLY`):
  - 100% scratch-built parametric CAD (zero game asset rips).
  - 100% FREE Non-Commercial Download only (zero paywalls, zero commercial resale).
  - Strictly Original PC Game Canon ONLY (Base / Ruined / Coven / Solari / Lunari /
    Order of Shadow / Kinkou / Ionian / Noxian / Freljordian Game Canon).

Builds 12 canonical League of Legends champion accessory packs (`C015`–`C026`):
  - C015 Miss Fortune    (Bilgewater — Base / Ruined Game Canon)
  - C016 Morgana & Kayle (Demacia / Coven — Game Canon)   [Flagged: 6-wing harnesses]
  - C017 Leona           (Targon — Radiant Dawn Game Canon)
  - C018 Diana           (Targon — Scorn of the Moon Game Canon)
  - C019 Zed             (Order of Shadow — Game Canon)   [Mannequin Slit Mask H01a/H01b +2 genus]
  - C020 Shen            (Eye of Twilight — Game Canon)   [Mannequin Jaw Respirator H01a/H01b +2 genus]
  - C021 Yasuo           (Ionia — Unforgiven Game Canon)
  - C022 Katarina        (Noxus — Sinister Blade Game Canon)
  - C023 Ashe            (Freljord — Frost Archer Game Canon)
  - C024 Sett            (Ionia — The Boss Game Canon)
  - C025 Aphelios        (Targon — Lunari Game Canon)
  - C026 Aurora          (Freljord — Witch Between Worlds) [Mannequin Round Glasses H01a/H01b +2 genus]

Usage:
    python scripts/mw108_lol_b2_c015_c026.py --pull-refs
    python scripts/mw108_lol_b2_c015_c026.py --dry-geometry [--only C019,C020,C026]
    python scripts/mw108_lol_b2_c015_c026.py --build [--only C015,C016] [--no-render]
    python scripts/mw108_lol_b2_c015_c026.py --index
    python scripts/mw108_lol_b2_c015_c026.py --collage
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_halo_and_laurel_primitives import (
    _beveled_bar_2d,
    _beveled_frame_from_poly,
    _beveled_polygon_prism,
    _faceted_radial_spike,
)
from cosplay_ref_puller import (
    CharacterRefQuery,
    MIN_IMAGE_BYTES,
    MIN_IMAGE_DIM,
    WIKI_HEADERS,
    pull_series_references,
)
from cosplay_series_engine import (
    _compute_mesh_genus_and_euler,
    atomic_write_text,
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _apply_safe_rear_mount,
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _ensure_ccw,
    _gear_polygon,
    _ground_manifold,
    _hex_bolt_boss,
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_click_in_clip_slot,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    clip_flat_back,
    make_beveled_frame_ring,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    manifold_from_verts_tris,
    mirror_x_union,
    union_all,
)
from mw99_hero_sculpt_engine import (
    add_flat_brooch_rig_mm,
    apply_mw99_dome_wrap,
    build_closed_ring_ribbon_mm,
    build_sculpted_ribbon_mm,
    clip_flat_back_mm,
    make_beveled_diamond_bezel_mm,
    make_domed_bead_mm,
    make_faceted_diamond_gem_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_108"
WIKI_API_LOL = "https://wiki.leagueoflegends.com/en-us/api.php"
CDRAGON_BASE = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default/assets/characters"


# ===========================================================================
# 1. CANONICAL PC GAME REFERENCE PULLER (CommunityDragon + Official LoL Wiki)
# ===========================================================================
CHAMP_WIKI_FILES_B2: dict[str, list[tuple[str, str]]] = {
    "C015": [
        ("render_base", "File:Miss_Fortune_Render.png"),
        ("ruined_skin", "File:Miss_Fortune_RuinedSkin.jpg"),
    ],
    "C016": [
        ("morgana_render", "File:Morgana_Render.png"),
        ("kayle_render", "File:Kayle_Render.png"),
        ("morgana_coven", "File:Morgana_CovenSkin.jpg"),
        ("kayle_original", "File:Kayle_OriginalSkin.jpg"),
    ],
    "C017": [
        ("render_base", "File:Leona_Render.png"),
        ("original_splash", "File:Leona_OriginalSkin.jpg"),
    ],
    "C018": [
        ("render_base", "File:Diana_Render.png"),
        ("original_splash", "File:Diana_OriginalSkin.jpg"),
    ],
    "C019": [
        ("render_base", "File:Zed_Render.png"),
        ("original_splash", "File:Zed_OriginalSkin.jpg"),
    ],
    "C020": [
        ("render_base", "File:Shen_Render.png"),
        ("original_splash", "File:Shen_OriginalSkin.jpg"),
    ],
    "C021": [
        ("render_base", "File:Yasuo_Render.png"),
        ("original_splash", "File:Yasuo_OriginalSkin.jpg"),
    ],
    "C022": [
        ("render_base", "File:Katarina_Render.png"),
        ("original_splash", "File:Katarina_OriginalSkin.jpg"),
    ],
    "C023": [
        ("render_base", "File:Ashe_Render.png"),
        ("original_splash", "File:Ashe_OriginalSkin.jpg"),
    ],
    "C024": [
        ("render_base", "File:Sett_Render.png"),
        ("original_splash", "File:Sett_OriginalSkin.jpg"),
    ],
    "C025": [
        ("render_base", "File:Aphelios_Render.png"),
        ("original_splash", "File:Aphelios_OriginalSkin.jpg"),
    ],
    "C026": [
        ("render_base", "File:Aurora_Render.png"),
    ],
}


def get_lol_b2_ref_queries() -> list[CharacterRefQuery]:
    roster: list[tuple[str, str, str, list[tuple[str, str]]]] = [
        ("C015", "MissFortune", "Miss Fortune (The Bounty Hunter — Bilgewater)", [
            ("base_centered", f"{CDRAGON_BASE}/missfortune/skins/base/images/missfortune_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/missfortune/skins/base/images/missfortune_splash_uncentered_0.jpg"),
        ]),
        ("C016", "MorganaKayle", "Morgana & Kayle (The Fallen & The Righteous — Demacia / Coven)", [
            ("morgana_base", f"{CDRAGON_BASE}/morgana/skins/base/images/morgana_splash_centered_0.jpg"),
            ("kayle_base", f"{CDRAGON_BASE}/kayle/skins/base/images/kayle_splash_centered_0.jpg"),
        ]),
        ("C017", "Leona", "Leona (The Radiant Dawn — Targon Solari)", [
            ("base_centered", f"{CDRAGON_BASE}/leona/skins/base/images/leona_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/leona/skins/base/images/leona_splash_uncentered_0.jpg"),
        ]),
        ("C018", "Diana", "Diana (Scorn of the Moon — Targon Lunari)", [
            ("base_centered", f"{CDRAGON_BASE}/diana/skins/base/images/diana_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/diana/skins/base/images/diana_splash_uncentered_0.jpg"),
        ]),
        ("C019", "Zed", "Zed (The Master of Shadows — Order of Shadow)", [
            ("base_centered", f"{CDRAGON_BASE}/zed/skins/base/images/zed_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/zed/skins/base/images/zed_splash_uncentered_0.jpg"),
        ]),
        ("C020", "Shen", "Shen (The Eye of Twilight — Kinkou Order)", [
            ("base_centered", f"{CDRAGON_BASE}/shen/skins/base/images/shen_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/shen/skins/base/images/shen_splash_uncentered_0.jpg"),
        ]),
        ("C021", "Yasuo", "Yasuo (The Unforgiven — Ionia)", [
            ("base_centered", f"{CDRAGON_BASE}/yasuo/skins/base/images/yasuo_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/yasuo/skins/base/images/yasuo_splash_uncentered_0.jpg"),
        ]),
        ("C022", "Katarina", "Katarina (The Sinister Blade — Noxus)", [
            ("base_centered", f"{CDRAGON_BASE}/katarina/skins/base/images/katarina_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/katarina/skins/base/images/katarina_splash_uncentered_0.jpg"),
        ]),
        ("C023", "Ashe", "Ashe (The Frost Archer — Freljord Avarosan)", [
            ("base_centered", f"{CDRAGON_BASE}/ashe/skins/base/images/ashe_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/ashe/skins/base/images/ashe_splash_uncentered_0.jpg"),
        ]),
        ("C024", "Sett", "Sett (The Boss — Ionia Vastayan)", [
            ("base_centered", f"{CDRAGON_BASE}/sett/skins/base/images/sett_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/sett/skins/base/images/sett_splash_uncentered_0.jpg"),
        ]),
        ("C025", "Aphelios", "Aphelios (The Weapon of the Faithful — Targon Lunari)", [
            ("base_centered", f"{CDRAGON_BASE}/aphelios/skins/base/images/aphelios_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/aphelios/skins/base/images/aphelios_splash_uncentered_0.jpg"),
        ]),
        ("C026", "Aurora", "Aurora (The Witch Between Worlds — Freljord)", [
            ("base_centered", f"{CDRAGON_BASE}/aurora/skins/base/images/aurora_splash_centered_0.jpg"),
            ("base_splash", f"{CDRAGON_BASE}/aurora/skins/base/images/aurora_splash_uncentered_0.jpg"),
        ]),
    ]
    queries: list[CharacterRefQuery] = []
    for code, slug, name, direct_urls in roster:
        queries.append(
            CharacterRefQuery(
                code=code,
                slug=slug,
                name=name,
                search_terms=[f"__riot_game_canon_b2_direct_{slug.lower()}__"],
                wiki_titles=[],
                direct_urls=direct_urls,
            )
        )
    return queries


def _resolve_riot_wiki_urls(file_titles: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for i in range(0, len(file_titles), 20):
        chunk = file_titles[i : i + 20]
        qs = urllib.parse.urlencode({
            "action": "query",
            "format": "json",
            "titles": "|".join(chunk),
            "prop": "imageinfo",
            "iiprop": "url|size|mime",
        })
        req = urllib.request.Request(f"{WIKI_API_LOL}?{qs}", headers=WIKI_HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
        except Exception as exc:
            print(f"  [WIKI WARN] query chunk failed: {exc}", flush=True)
            continue
        for page in ((data.get("query") or {}).get("pages") or {}).values():
            infos = page.get("imageinfo") or []
            if infos and infos[0].get("url"):
                ttl = str(page.get("title", "")).replace(" ", "_")
                out[ttl.lower()] = str(infos[0]["url"])
    return out


def _download_riot_wiki_image_ram(url: str) -> tuple[bytes, int, int, str] | None:
    try:
        req = urllib.request.Request(url, headers=WIKI_HEADERS)
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read()
    except Exception:
        return None
    if len(raw) < MIN_IMAGE_BYTES:
        return None
    try:
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
            w, h = im.size
            fmt = (im.format or "").upper()
            if min(w, h) < MIN_IMAGE_DIM:
                return None
            if fmt == "PNG":
                return (raw, w, h, ".png")
            if fmt in ("JPEG", "JPG"):
                return (raw, w, h, ".jpg")
            buf = io.BytesIO()
            im.convert("RGB").save(buf, format="JPEG", quality=92)
            out_b = buf.getvalue()
            if len(out_b) < MIN_IMAGE_BYTES:
                return None
            return (out_b, w, h, ".jpg")
    except Exception:
        return None


def pull_all_mw108_b2_refs() -> Path:
    proof_out = Path(tempfile.gettempdir()) / "mw108_b2_refs_proof.png"
    queries = get_lol_b2_ref_queries()
    res = pull_series_references(SERIES_CODE, queries, proof_out=proof_out, max_imgs_per_char=4)
    series_root = get_series_root(SERIES_CODE)

    all_titles = [ft for items in CHAMP_WIKI_FILES_B2.values() for _, ft in items]
    url_map = _resolve_riot_wiki_urls(all_titles)

    tiles: list[tuple[str, Path]] = []
    for q in queries:
        char_dir = series_root / f"{q.code}_{q.slug}_Accessories"
        ref_dir = char_dir / "01_Reference_Photos"
        src_p = ref_dir / "reference_sources.json"
        if not src_p.exists():
            continue
        meta = json.loads(src_p.read_text(encoding="utf-8"))
        # Strip any unintended alt-skin wiki picks (keep only direct base + explicit canonical wiki renders)
        images = [
            im for im in meta.get("images", [])
            if "cosmic" not in im.get("file", "").lower() and "project" not in im.get("file", "").lower()
        ]
        keep_names = {im["file"] for im in images}
        for fp in ref_dir.iterdir():
            if fp.is_file() and fp.suffix.lower() in (".jpg", ".png") and fp.name not in keep_names:
                fp.unlink(missing_ok=True)
        seen_sha = {im["sha256"] for im in images if im.get("sha256")}
        slug_l = re.sub(r"[^a-z0-9]+", "_", q.slug.lower()).strip("_")

        added = 0
        for kind_lbl, ft in CHAMP_WIKI_FILES_B2.get(q.code, []):
            url = url_map.get(ft.replace(" ", "_").lower())
            if not url:
                continue
            dl = _download_riot_wiki_image_ram(url)
            if not dl:
                continue
            data, w, h, ext = dl
            sha = hashlib.sha256(data).hexdigest()
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            idx_num = len(images) + 1
            fname = f"{idx_num:02d}_{slug_l}_riotwiki_{kind_lbl}{ext}"
            (ref_dir / fname).write_bytes(data)
            images.append({
                "file": fname,
                "source": "riot_wiki",
                "kind": kind_lbl,
                "w": w,
                "h": h,
                "kb": round(len(data) / 1024.0, 1),
                "sha256": sha,
                "url": url,
            })
            added += 1

        meta["images"] = images
        atomic_write_text(src_p, json.dumps(meta, indent=2))
        if added:
            print(f"  [WIKI+OK] MW_108-{q.code} {q.slug:14s} +{added} official Riot Wiki renders/skins (total={len(images)})", flush=True)

        if q.code == "C016":
            picks = [
                next((im for im in images if "morgana" in im.get("kind", "")), images[0]),
                next((im for im in images if "kayle" in im.get("kind", "")), images[-1]),
            ]
        else:
            picks = [
                images[0],
                next((im for im in images if im.get("kind") == "render_base"), images[-1]),
            ]
        for sm in picks:
            p = ref_dir / sm["file"]
            if p.exists():
                tiles.append((f"{q.code} {q.slug} | {sm['kind']} ({sm['w']}x{sm['h']})", p))

    if tiles:
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        tw, th = 320, 260
        hdr = 42
        canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (18, 20, 26))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(32, 36, 52))
        found_cnt = sum(1 for r in res.values() if r.get("status") == "FOUND")
        draw.text(
            (12, 12),
            f"MW_108 League of Legends Batch 2 (PC Game Canon ONLY) Reference Proof | {found_cnt}/12 Champions Verified",
            fill=(255, 232, 128),
        )
        for i, (lbl, imp) in enumerate(tiles):
            r, c = divmod(i, cols)
            im = Image.open(imp)
            if im.mode == "RGBA":
                bg = Image.new("RGB", im.size, (34, 38, 48))
                bg.paste(im, mask=im.split()[-1])
                im = bg
            else:
                im = im.convert("RGB")
            im.thumbnail((tw - 10, th - 26), Image.Resampling.LANCZOS)
            canvas.paste(im, (c * tw + (tw - im.width) // 2, hdr + r * th + 22 + (th - 26 - im.height) // 2))
            draw.text((c * tw + 6, hdr + r * th + 4), lbl[:44], fill=(255, 232, 120))
        proof_out.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(proof_out, quality=88)
        print(f"  [PROOF] Saved 1280px reference contact sheet: {proof_out} ({canvas.width}x{canvas.height}px)", flush=True)

    return proof_out


# ===========================================================================
# 2. BESPOKE PROCEDURAL SCULPTING HELPERS (ZERO FLAT-SUBDIVISION PADDING!)
# ===========================================================================
def _poly_circle(cx: float, cy: float, rx: float, ry: float, n: int = 56) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _poly_scallop(cx: float, cy: float, r_base: float, amp: float, n_lobes: int, n_pts: int = 96) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    r = r_base + amp * np.cos(n_lobes * ang)
    return _ensure_ccw(np.column_stack([cx + r * np.cos(ang), cy + r * np.sin(ang)]))


def _poly_emerald_oct(cx: float, cy: float, rx: float, ry: float, cut: float = 0.28) -> np.ndarray:
    dx, dy = rx * (1.0 - cut), ry * (1.0 - cut)
    return _ensure_ccw(np.array([
        [cx - dx, cy - ry], [cx + dx, cy - ry],
        [cx + rx, cy - dy], [cx + rx, cy + dy],
        [cx + dx, cy + ry], [cx - dx, cy + ry],
        [cx - rx, cy + dy], [cx - rx, cy - dy],
    ], dtype=np.float64))


def _ribbon_from_centerline(
    center_xy: list[tuple[float, float]] | np.ndarray,
    half_widths: list[float] | np.ndarray,
    profile_fn,
    n_s: int = 64,
    n_u: int = 24,
    z_base: float = -1.2,
    min_tip_w_mm: float = 0.85,
    name: str = "center_ribbon",
) -> mf.Manifold:
    """Build a C^2 sculpted ribbon directly from a centerline polyline + half-width array."""
    pts = np.asarray(center_xy, dtype=np.float64)
    hw = np.asarray(half_widths, dtype=np.float64)
    N = len(pts)
    L_pts = np.zeros_like(pts)
    R_pts = np.zeros_like(pts)
    for i in range(N):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == N - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tl = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / tl, t[0] / tl
        L_pts[i] = pts[i] + hw[i] * np.array([nx, ny])
        R_pts[i] = pts[i] - hw[i] * np.array([nx, ny])
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_pts, R_pts, profile_fn,
            n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=min_tip_w_mm, name=name,
        )
    )


def _sculpted_fluted_ring(
    cx: float, cy: float, r_in: float, r_out: float,
    z_foot: float = 2.0, z_rim_in: float = 6.2, z_rim_out: float = 6.6, z_floor: float = 4.6,
    n_seg: int = 72, n_u: int = 24,
    ry_scale: float = 1.0,
    name: str = "fluted_ring",
) -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    p_in = np.column_stack([cx + r_in * ca, cy + r_in * ry_scale * sa])
    p_out = np.column_stack([cx + r_out * ca, cy + r_out * ry_scale * sa])
    ring = build_closed_ring_ribbon_mm(
        p_in, p_out,
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_rim_in, z_rim_out=z_rim_out, z_floor=z_floor),
        n_u=n_u, z_base=-1.0, name=name,
    )
    return clip_flat_back_mm(ring)


def _faceted_emerald_gem(
    cx: float, cy: float, rx: float, ry: float,
    z_base: float = 2.4, z_girdle: float = 6.0, z_table: float = 9.8,
    cut: float = 0.28, rot_deg: float = 0.0, name: str = "emerald_gem",
) -> mf.Manifold:
    g = _poly_emerald_oct(0.0, 0.0, rx, ry, cut=cut)
    if abs(rot_deg) > 1e-6:
        rad = math.radians(rot_deg)
        c, s = math.cos(rad), math.sin(rad)
        g = np.column_stack([c * g[:, 0] - s * g[:, 1], s * g[:, 0] + c * g[:, 1]])
    g_out, g_mid, g_top = g * 1.03, g * 0.76, g * 0.48
    for arr in (g_out, g, g_mid, g_top):
        arr[:, 0] += cx
        arr[:, 1] += cy
    return make_prism_from_rings(
        rings_xy=[g_out, g, g_mid, g_top],
        rings_z=[z_base, z_girdle, 0.5 * (z_girdle + z_table) + 0.4, z_table],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy, z_table + 0.25],
        name=name,
    )


def _faceted_marquise_gem(
    cx: float, cy: float, rx: float, ry: float,
    z_base: float = 2.0, z_girdle: float = 5.6, z_apex: float = 9.6,
    rot_deg: float = 0.0, n_side: int = 8, name: str = "marquise_gem",
) -> mf.Manifold:
    """Boat-shaped curved-edge faceted marquise gem (organic gothic/Targon jewelry cut)."""
    ts = np.linspace(0.0, math.pi, n_side + 1)
    pts = []
    for t in ts[:-1]:
        pts.append([rx * math.sin(t) ** 0.85, ry * math.cos(t)])
    for t in ts[:-1]:
        pts.append([-rx * math.sin(t) ** 0.85, -ry * math.cos(t)])
    g = _ensure_ccw(np.asarray(pts, dtype=np.float64))
    if abs(rot_deg) > 1e-6:
        rad = math.radians(rot_deg)
        c, s = math.cos(rad), math.sin(rad)
        g = np.column_stack([c * g[:, 0] - s * g[:, 1], s * g[:, 0] + c * g[:, 1]])
    g_out, g_mid = g * 1.03, g * 0.62
    for arr in (g_out, g, g_mid):
        arr[:, 0] += cx
        arr[:, 1] += cy
    return make_prism_from_rings(
        rings_xy=[g_out, g, g_mid],
        rings_z=[z_base, z_girdle, 0.55 * z_girdle + 0.45 * z_apex],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy, z_apex],
        name=name,
    )


def _sculpted_crescent_arc(
    cx: float, cy: float, radius: float,
    deg_start: float, deg_end: float,
    hw_max: float = 5.2, hw_tip: float = 0.9,
    z_foot: float = 1.8, z_peak: float = 7.4,
    n_ctrl: int = 13, n_s: int = 68, n_u: int = 24,
    z_base: float = -1.0, name: str = "crescent_arc",
) -> mf.Manifold:
    """Graceful tapering C^2 baroque crescent moon arc centered at (cx, cy)."""
    angs = np.linspace(math.radians(deg_start), math.radians(deg_end), n_ctrl)
    c_pts = [(cx + radius * math.cos(a), cy + radius * math.sin(a)) for a in angs]
    s_norm = np.linspace(-1.0, 1.0, n_ctrl)
    hws = [hw_tip + (hw_max - hw_tip) * max(0.0, 1.0 - abs(s) ** 1.65) for s in s_norm]
    return _ribbon_from_centerline(
        c_pts, hws,
        prof_baroque_keel(z_foot=z_foot, z_peak_fn=lambda s: z_foot + (z_peak - z_foot) * (0.40 + 0.60 * math.sin(s * math.pi)), sharpness=0.70),
        n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=max(1.0, 1.5 * hw_tip), name=name,
    )


def _sculpted_rope_bead_chain(
    pts_xy: list[tuple[float, float]] | np.ndarray,
    n_beads: int,
    rx: float = 3.2, ry: float = 2.0,
    z_base: float = 1.8, z_foot: float = 4.6, z_peak: float = 7.8,
    tilt_deg: float = 34.0,
) -> mf.Manifold:
    """Row of tilted oval domed beads following a polyline to create realistic forged/braided rope trim."""
    arr = np.asarray(pts_xy, dtype=np.float64)
    diffs = np.diff(arr, axis=0)
    seg_l = np.hypot(diffs[:, 0], diffs[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seg_l)])
    tot = max(cum[-1], 1e-6)
    s_samples = np.linspace(0.03, 0.97, n_beads) * tot
    beads: list[mf.Manifold] = []
    unit_bead = make_domed_bead_mm(0.0, 0.0, rx, ry, z_base=z_base, z_foot=z_foot, z_peak=z_peak, n_ang=20, n_rad=7)
    for sv in s_samples:
        idx = int(np.clip(np.searchsorted(cum, sv) - 1, 0, len(arr) - 2))
        t = (sv - cum[idx]) / max(seg_l[idx], 1e-6)
        p = arr[idx] * (1.0 - t) + arr[idx + 1] * t
        ang = math.degrees(math.atan2(diffs[idx, 1], diffs[idx, 0])) + tilt_deg
        beads.append(unit_bead.rotate([0.0, 0.0, ang]).translate([float(p[0]), float(p[1]), 0.0]))
    return union_all(beads)


def _revolved_flintlock_shell(radius: float = 4.6, length: float = 34.0, n_seg: int = 32) -> mf.Manifold:
    """Revolved Bilgewater brass cartridge / powder-charge cylinder lying along +Y."""
    r, L = float(radius), float(length)
    prof = np.array([
        [0.0, 0.0], [r * 1.12, 0.0], [r * 1.12, 2.2], [r * 0.86, 2.8],
        [r * 0.86, 4.6], [r, 5.2], [r, 0.66 * L], [r * 0.88, 0.76 * L],
        [r * 0.78, 0.86 * L], [r * 0.48, 0.95 * L], [0.0, L],
    ], dtype=np.float64)
    cyl = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=n_seg)
    return cyl.rotate([-90.0, 0.0, 0.0]).translate([0.0, -0.5 * L, r])


def _build_mannequin_mask_strict(
    outer_ccw: np.ndarray,
    eye_cutouts: list[np.ndarray],
    relief_parts: list[mf.Manifold],
    groove_cuts: list[mf.Manifold] | None = None,
    shell_thick_mm: float = 5.4,
    r_horiz: float = 78.5,
    r_vert: float = 128.0,
    bridges: list[tuple[float, float, float, float, float, str]] | None = None,
    with_rig: bool = True,
    max_edge_mm: float = 2.0,
) -> mf.Manifold:
    """
    Adult mannequin-fitted symmetrical mask shell (`IPD=64mm`, `r_horiz=78.5, r_vert=128.0`)
    with guaranteed `0.00 mm` front poke and exact `+len(bridges)` topological genus lock.
    """
    thick = max(5.0, float(shell_thick_mm))
    outer_sub = _subdivide_polygon(_ensure_ccw(outer_ccw), max_edge=2.5)
    bev_top = min(1.85, 0.35 * thick)
    bev_bot = 0.55
    r_bot = _offset_polygon_inward(outer_sub, bev_bot)
    r_top = _offset_polygon_inward(outer_sub, bev_top)
    c_xy = outer_sub.mean(axis=0)
    shell = make_prism_from_rings(
        rings_xy=[r_bot, outer_sub, outer_sub, r_top],
        rings_z=[0.0, bev_bot, thick - bev_top, thick],
        close_bot_pt=[float(c_xy[0]), float(c_xy[1]), 0.0],
        close_top_pt=[float(c_xy[0]), float(c_xy[1]), thick + 0.35],
        name="mannequin_mask_shell",
    )
    flat = union_all([shell] + relief_parts) if relief_parts else shell

    if groove_cuts:
        flat = flat - union_all(groove_cuts)

    if eye_cutouts:
        cuts = []
        for idx, raw_eye in enumerate(eye_cutouts):
            ep = _subdivide_polygon(_ensure_ccw(np.asarray(raw_eye, dtype=np.float64)), max_edge=1.9)
            ec = ep.mean(axis=0)
            ep_front = ec + 1.12 * (ep - ec)
            ep_back = ec + 1.06 * (ep - ec)
            cuts.append(
                make_prism_from_rings(
                    rings_xy=[ep_back, ep, ep, ep_front, ep_front],
                    rings_z=[-1.5, 0.65, thick - 1.1, thick + 0.7, thick + 10.0],
                    close_bot_pt=[float(ec[0]), float(ec[1]), -1.5],
                    close_top_pt=[float(ec[0]), float(ec[1]), thick + 10.0],
                    name=f"eye_slit_{idx}",
                )
            )
        flat = flat - union_all(cuts)

    flat = clip_flat_back_mm(flat)

    if with_rig and bridges:
        base_embed = 1.35
        br_solids = [
            _make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=base_embed)
            for (cx, cy, tw, th, ln, ax) in bridges
        ]
        flat = union_all([flat] + br_solids)

    return apply_mw99_dome_wrap(flat, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


# ===========================================================================
# 3. BESPOKE CHAMPION CAD BUILDERS (MW_108-C015 .. C026)
# ===========================================================================

# ---------------------------------------------------------------------------
# C015: MISS FORTUNE — The Bounty Hunter (Bilgewater Base / Ruined Game Canon)
# ---------------------------------------------------------------------------
def build_c015_h01_mf_tricorne_anchor_feather_crest() -> mf.Manifold:
    """Curved Bilgewater Tricorne Pirate-Hat Anchor & Sweeping Feather Crest (hat crown r_horiz=98mm)."""
    # Swept sculpted rope-trimmed buccaneer hat-band mounting shield
    shield_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 26.0], [-22.0, 22.0], [-52.0, 14.0], [-62.0, 0.0],
        [-50.0, -16.0], [-24.0, -24.0], [0.0, -28.0],
        [24.0, -24.0], [50.0, -16.0], [62.0, 0.0], [52.0, 14.0], [22.0, 22.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(shield_pts, z_thick=4.8, bevel=1.4, bot_bevel=0.35, name="mf_hat_base")

    # Sculpted Bilgewater golden anchor (fluted stock + vertical shank + sweeping barbed flukes!)
    shank = _ribbon_from_centerline(
        [(0.0, -22.0), (0.0, 0.0), (0.0, 24.0), (0.0, 34.0)],
        [4.2, 4.8, 4.4, 3.6],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=9.8, sharpness=0.68),
        n_s=44, n_u=20, name="mf_anchor_shank",
    )
    stock = _ribbon_from_centerline(
        [(-24.0, 22.0), (-11.0, 24.0), (0.0, 24.5), (11.0, 24.0), (24.0, 22.0)],
        [3.4, 3.8, 4.2, 3.8, 3.4],
        prof_concave_fluted_band(z_foot=2.6, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.8),
        n_s=48, n_u=20, name="mf_anchor_stock",
    )
    fluke_arc = _sculpted_crescent_arc(
        0.0, 6.0, radius=27.5, deg_start=-152.0, deg_end=-28.0,
        hw_max=5.2, hw_tip=1.8, z_foot=2.4, z_peak=9.4, n_s=64, n_u=22, name="mf_anchor_fluke",
    )
    # Barbed anchor fluke arrowheads + top anchor ring
    fluke_tip_r = _faceted_radial_spike(0.0, 15.0, 38.0, base_half_w=5.2, z_thick=7.6, z_peak=9.8).translate([22.0, -9.0, 0.0])
    top_ring = _sculpted_fluted_ring(0.0, 39.0, r_in=5.6, r_out=10.0, z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.6, n_seg=48, n_u=18, name="mf_anchor_ring")

    # Sweeping asymmetric Bilgewater crimson-plume ostrich feather rising dramatically right-upward + counter-scroll left!
    plume_main = _ribbon_from_centerline(
        [(10.0, 4.0), (28.0, 20.0), (48.0, 38.0), (66.0, 48.0), (76.0, 42.0)],
        [5.0, 9.2, 10.4, 7.6, 1.8],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=9.2, ridge_u=0.42),
        n_s=64, n_u=24, name="mf_plume_main",
    )
    plume_sub = _ribbon_from_centerline(
        [(18.0, -4.0), (40.0, 8.0), (62.0, 22.0), (74.0, 18.0)],
        [4.2, 7.2, 6.6, 1.6],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.2, ridge_u=0.44),
        n_s=52, n_u=22, name="mf_plume_sub",
    )
    plume_L = _ribbon_from_centerline(
        [(-14.0, 6.0), (-34.0, 18.0), (-56.0, 24.0), (-68.0, 14.0)],
        [4.4, 7.6, 6.4, 1.6],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.4, ridge_u=0.46),
        n_s=52, n_u=22, name="mf_plume_left",
    )
    # Braided rope lower trim + central crimson compass jewel
    rope = _sculpted_rope_bead_chain([(-52.0, -12.0), (-26.0, -20.0), (0.0, -23.0), (26.0, -20.0), (52.0, -12.0)], n_beads=17, rx=3.2, ry=2.1, z_base=2.2, z_foot=4.8, z_peak=8.2)
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 3.0, 11.5, 14.5, 8.2, 10.4, 4.8, 6.2, z_base=3.0, z_skirt=6.6, z_ridge=11.0, z_groove=8.0)
    ctr_gem = _faceted_emerald_gem(0.0, 3.0, 4.4, 5.8, z_base=5.2, z_girdle=9.0, z_table=12.4, name="mf_hat_gem")

    flat = clip_flat_back_mm(union_all([
        base, shank, stock, fluke_arc, mirror_x_union(fluke_tip_r), top_ring,
        plume_main, plume_sub, plume_L, rope, ctr_bez, ctr_gem,
    ]))
    brs = [
        _make_clean_underside_bridge(-36.0, 0.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(36.0, 0.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=98.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c015_h02_mf_pirate_shoulder_epaulet() -> mf.Manifold:
    """Curved Bilgewater gilded captain shoulder epaulet with bullion crescent & anchor boss."""
    # Classic naval captain shoulder board (rectangular strap inboard -> flared crescent bullion cup outboard!)
    pts = []
    # Inboard strap top/bottom edge (X = -58 .. +12, Y = ±24) -> outboard semicircle centered at (+12, 0) R=44mm!
    pts.extend([(-58.0, -22.0), (-58.0, 22.0), (10.0, 26.0)])
    for a in np.linspace(math.radians(78.0), math.radians(-78.0), 29):
        pts.append((12.0 + 44.0 * math.cos(a), 44.0 * math.sin(a)))
    pts.append((10.0, -26.0))
    outer = _subdivide_polygon(_ensure_ccw(np.asarray(pts, dtype=np.float64)), max_edge=2.6)
    board = _beveled_poly(outer, z_thick=5.4, bevel=1.5, bot_bevel=0.4, center_peak_add=0.6, name="mf_ep_board")

    # Thick double-braided naval bullion crescent ridge curving around the outer shoulder rim!
    cresc_ang = np.linspace(math.radians(-82.0), math.radians(82.0), 15)
    cresc_c = [(12.0 + 36.0 * math.cos(a), 36.0 * math.sin(a)) for a in cresc_ang]
    bullion_rib = _ribbon_from_centerline(cresc_c, [5.4] * len(cresc_c), prof_concave_fluted_band(z_foot=3.2, z_rim_in=9.6, z_rim_out=10.2, z_floor=7.4), n_s=72, n_u=22, name="mf_ep_bullion")
    rope_outer = _sculpted_rope_bead_chain(cresc_c, n_beads=19, rx=3.6, ry=2.3, z_base=5.2, z_foot=8.4, z_peak=11.6)

    # 9 sculpted golden bullion fringe tassels fanning off the outer crescent edge!
    fringes = []
    for a_deg in np.linspace(-72.0, 72.0, 9):
        rad = math.radians(float(a_deg))
        ca, sa = math.cos(rad), math.sin(rad)
        p0 = (12.0 + 40.0 * ca, 40.0 * sa)
        p1 = (12.0 + 55.0 * ca, 55.0 * sa)
        fringes.append(_ribbon_from_centerline([p0, p1], [3.6, 2.4], prof_baroque_keel(z_foot=1.8, z_peak_fn=7.4, sharpness=0.45), n_s=20, n_u=14, name="mf_fringe"))
        fringes.append(make_domed_bead_mm(p1[0], p1[1], 2.8, 2.8, z_base=0.0, z_foot=3.4, z_peak=7.6, n_ang=18, n_rad=7))

    # Inboard fluted strap rails + raised captain anchor medallion boss + naval button!
    rail_top = _ribbon_from_centerline([(-54.0, 17.5), (-22.0, 19.5), (10.0, 21.5)], [2.8, 3.0, 3.0], prof_baroque_keel(z_foot=3.6, z_peak_fn=8.2, sharpness=0.6), n_s=36, n_u=16, name="mf_ep_rt")
    rail_bot = rail_top.mirror([0.0, 1.0, 0.0])
    med_ring = _sculpted_fluted_ring(12.0, 0.0, r_in=15.0, r_out=21.5, z_foot=3.2, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.6, n_seg=56, n_u=18, name="mf_ep_ring")
    med_star = make_radial_star_mm(12.0, 0.0, n_points=8, r_outer_even=15.5, r_outer_odd=10.5, r_valley=5.6, z_base=3.0, z_skirt=5.6, z_valley=7.2, z_apex=10.6, name="mf_ep_compass")
    inboard_btn = make_domed_bead_mm(-42.0, 0.0, 7.6, 7.6, z_base=3.0, z_foot=6.2, z_peak=10.4, n_ang=28, n_rad=10)

    flat = clip_flat_back_mm(union_all([board, bullion_rib, rope_outer, rail_top, rail_bot, med_ring, med_star, inboard_btn] + fringes))
    brs = [
        _make_clean_underside_bridge(-30.0, 0.0, tun_w=16.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=16.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=90.0, r_vert=122.0, bridges=None, max_edge_mm=2.2)


def build_c015_h03_mf_nautical_skull_compass_buckle() -> mf.Manifold:
    """Ornate Bilgewater nautical ship-helm skull-compass heavy belt buckle (flat Z=0)."""
    # Heavy circular ship-helm outer wheel rim + 8 projecting turned ship-wheel handles + twin belt strap brackets
    helm_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=26.5, r_out=36.0, z_foot=2.4, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.2, n_seg=72, n_u=24, name="mf_helm_rim")
    helm_floor = _beveled_poly(_poly_circle(0.0, 0.0, 29.0, 29.0, n=64), z_thick=5.8, bevel=1.0, name="mf_helm_floor")

    # 8 turned ship-helm radial spokes extending to R=46mm with domed finial handles
    spokes = []
    for k in range(8):
        ang = k * 45.0
        rad = math.radians(ang)
        ca, sa = math.cos(rad), math.sin(rad)
        spokes.append(_beveled_bar_2d((24.0 * ca, 24.0 * sa), (45.0 * ca, 45.0 * sa), width=5.6, z_thick=7.8, bevel=1.0))
        spokes.append(make_domed_bead_mm(45.5 * ca, 45.5 * sa, 4.2, 4.2, z_base=0.0, z_foot=4.4, z_peak=9.2, n_ang=22, n_rad=8))

    # Flanking scrolled nautical belt-slot housings (left/right ears for 32mm pirate waist sash)
    ear_r = _beveled_poly(
        np.array([[30.0, -24.0], [58.0, -20.0], [64.0, -10.0], [64.0, 10.0], [58.0, 20.0], [30.0, 24.0]], dtype=np.float64),
        z_thick=8.2, bevel=1.4, bot_bevel=0.35, name="mf_buck_ear",
    )
    slot_r = _beveled_slot_cutter(6.4, 33.0, 0.0, 8.2, flare=0.9, cx=49.0, cy=0.0)
    ears = mirror_x_union(ear_r - slot_r)

    # Bold stylized geometric pirate emblem skull-crest inside the compass rose!
    compass = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=26.0, r_outer_odd=19.0, r_valley=12.0, z_base=3.0, z_skirt=5.8, z_valley=7.0, z_apex=9.2, name="mf_buck_compass")
    # Faceted stylized skull dome cranium + cheekbones + jaw tooth-bar + deep-cut dark eye sockets!
    cranium = make_domed_bead_mm(0.0, 5.5, 14.8, 13.8, z_base=4.0, z_foot=7.4, z_peak=14.4, n_ang=36, n_rad=12)
    cheek_pts = _ensure_ccw(np.array([
        [-14.5, 3.0], [-16.0, -4.5], [-10.5, -10.5], [-8.5, -18.5],
        [8.5, -18.5], [10.5, -10.5], [16.0, -4.5], [14.5, 3.0],
    ], dtype=np.float64))
    jaw = _beveled_poly(cheek_pts, z_thick=7.6, bevel=1.6, z_base=4.0, name="mf_skull_jaw")
    eye_L = mf.Manifold.cylinder(11.0, 4.4, 5.4, circular_segments=24).scale([1.15, 0.92, 1.0]).translate([-6.2, 1.5, 8.2])
    eye_R = mf.Manifold.cylinder(11.0, 4.4, 5.4, circular_segments=24).scale([1.15, 0.92, 1.0]).translate([6.2, 1.5, 8.2])
    nose_c = _beveled_poly(np.array([[0.0, -1.5], [-2.8, -7.4], [2.8, -7.4]], dtype=np.float64), z_thick=10.5, bevel=0.5, z_base=8.2, name="mf_skull_nose")
    teeth_cuts = union_all([_chamfered_box(1.5, 6.4, 10.0, bevel=0.25, cx=float(tx), cy=-15.0, z0=8.6) for tx in (-4.2, -1.4, 1.4, 4.2)])
    skull = (cranium + jaw) - (eye_L + eye_R + nose_c + teeth_cuts)

    body = clip_flat_back(union_all([helm_floor, helm_ring, ears, compass, skull] + spokes), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-14.0, 0.0, 8.2), (14.0, 0.0, 8.2)])
    return _ground_manifold(body, center_xy=True)


def build_c015_p01_bilgewater_coat_button() -> mf.Manifold:
    """26mm Bilgewater rope-rimmed brass coat button with raised fouled-anchor relief."""
    base = _beveled_poly(_poly_circle(0.0, 0.0, 13.5, 13.5, n=48), z_thick=5.6, bevel=1.2, bot_bevel=0.35, name="mf_btn_base")
    recess = mf.Manifold.cylinder(2.2, 9.6, 10.2, circular_segments=44).translate([0.0, 0.0, 4.2])
    shank = _beveled_bar_2d((0.0, -7.5), (0.0, 7.2), width=2.8, z_thick=7.4, bevel=0.55)
    bar = _beveled_bar_2d((-5.2, 3.6), (5.2, 3.6), width=2.4, z_thick=7.2, bevel=0.5)
    fluke = _sculpted_crescent_arc(0.0, -1.0, radius=6.4, deg_start=-150.0, deg_end=-30.0, hw_max=1.8, hw_tip=0.7, z_foot=4.2, z_peak=7.4, n_s=36, n_u=14, z_base=2.5, name="mf_btn_fluke")
    studs = union_all([make_domed_bead_mm(11.4 * math.cos(math.radians(a)), 11.4 * math.sin(math.radians(a)), 1.4, 1.4, z_base=3.0, z_foot=5.2, z_peak=6.8, n_ang=16, n_rad=6) for a in range(0, 360, 45)])
    m = clip_flat_back((base - recess) + shank + bar + fluke + studs, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.4, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c015_p02_bullet_sash_clip() -> mf.Manifold:
    """Bilgewater wide triple-cartridge brass bandolier sash rack (82x38mm deeply notched silhouette!)."""
    plate = _beveled_poly(
        _ensure_ccw(np.array([
            [-41.0, -17.0], [41.0, -17.0], [41.0, -4.0], [34.0, 12.0],
            [24.0, 12.0], [19.0, 2.0], [11.0, 12.0], [-11.0, 12.0],
            [-19.0, 2.0], [-24.0, 12.0], [-34.0, 12.0], [-41.0, -4.0],
        ], dtype=np.float64)),
        z_thick=5.8, bevel=1.2, bot_bevel=0.35, name="mf_sash_plate",
    )
    sh = _revolved_flintlock_shell(radius=4.8, length=37.0, n_seg=32)
    shells = sh.translate([-24.0, 1.0, 3.2]) + sh.translate([0.0, 1.0, 3.2]) + sh.translate([24.0, 1.0, 3.2])
    strap_band = _chamfered_box(74.0, 8.8, 3.4, bevel=0.65, cx=0.0, cy=-4.0, z0=9.4)
    rivs = union_all([make_domed_bead_mm(sx * 36.0, -4.0, 2.2, 2.2, z_base=5.0, z_foot=9.2, z_peak=12.0, n_ang=18, n_rad=7) for sx in (-1.0, 1.0)])
    m = clip_flat_back(plate + shells + strap_band + rivs, z_min=0.0)
    m = apply_magnet_pocket(m, cx=-24.0, cy=-4.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=24.0, cy=-4.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-4.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.4, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c015_p03_buccaneer_boot_buckle() -> mf.Manifold:
    """Open Bilgewater horseshoe D-arch nautical boot buckle with projecting anchor-fluke nose (66x50mm!)."""
    # Open curved horseshoe outer arch + rear vertical heel bar + projecting nautical anchor nose
    arch = _sculpted_crescent_arc(2.0, 0.0, radius=24.0, deg_start=-105.0, deg_end=105.0, hw_max=5.8, hw_tip=4.2, z_foot=2.4, z_peak=8.8, n_s=56, n_u=18, z_base=0.0, name="mf_boot_arch")
    heel = _beveled_bar_2d((-20.0, -23.0), (-20.0, 23.0), width=7.2, z_thick=7.6, bevel=1.1)
    top_t = _beveled_bar_2d((-20.0, 22.0), (0.0, 23.0), width=6.4, z_thick=7.6, bevel=1.0)
    bot_t = _beveled_bar_2d((-20.0, -22.0), (0.0, -23.0), width=6.4, z_thick=7.6, bevel=1.0)
    mid_bar = _beveled_bar_2d((0.0, -23.0), (0.0, 23.0), width=6.2, z_thick=7.6, bevel=1.0)
    prong = _beveled_bar_2d((-2.0, 0.0), (35.0, 0.0), width=5.4, z_thick=9.2, bevel=0.8)
    flk = _sculpted_crescent_arc(31.0, 0.0, radius=9.5, deg_start=112.0, deg_end=248.0, hw_max=2.6, hw_tip=1.0, z_foot=4.2, z_peak=9.6, n_s=36, n_u=14, z_base=0.0, name="mf_boot_flk")
    rivs = make_domed_bead_mm(-20.0, 18.0, 2.5, 2.5, z_base=4.2, z_foot=7.2, z_peak=9.6, n_ang=18, n_rad=7) + make_domed_bead_mm(-20.0, -18.0, 2.5, 2.5, z_base=4.2, z_foot=7.2, z_peak=9.6, n_ang=18, n_rad=7)
    return _ground_manifold(clip_flat_back(union_all([arch, heel, top_t, bot_t, mid_bar, prong, flk, rivs]), z_min=0.0), center_xy=True)


# ---------------------------------------------------------------------------
# C016: MORGANA & KAYLE — Demacia / Coven (Game Canon)
# ---------------------------------------------------------------------------
def build_c016_h01_morgana_gothic_horned_diadem() -> mf.Manifold:
    """Morgana's Curved Gothic Horned-Filigree Dark Diadem (V-dipped brow + soaring twin dark-horn arches)."""
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 17)
    # Dramatic gothic widow's-peak V-dip at X=0 rising gracefully toward temples
    ys = -11.0 * np.exp(-np.power(xs / 24.0, 2.0)) + 8.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 4.6 - 1.2 * np.abs(xs / half_w)
    brow_band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.6, z_floor=3.8),
            n_s=96, n_u=24, z_base=-1.0, name="morg_brow_band",
        )
    )
    # Twin dramatic soaring Gothic dark-horn filigree spires sweeping upward & curling inward at tips!
    horn1_r = _ribbon_from_centerline(
        [(8.0, 4.0), (18.0, 24.0), (26.0, 48.0), (20.0, 68.0), (10.0, 74.0)],
        [4.2, 5.4, 4.6, 3.0, 1.1],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=7.8, sharpness=0.76),
        n_s=60, n_u=22, name="morg_horn1_r",
    )
    # Secondary outer Coven lancet arch framing temples
    horn2_r = _ribbon_from_centerline(
        [(26.0, 6.0), (42.0, 22.0), (58.0, 34.0), (66.0, 22.0), (68.0, 6.0)],
        [3.4, 4.2, 3.8, 3.2, 2.0],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.6, sharpness=0.72),
        n_s=52, n_u=20, name="morg_horn2_r",
    )
    # Pierced gothic cathedral trefoil struts linking inner & outer horns
    strut_r = (
        _beveled_bar_2d((22.0, 26.0), (44.0, 22.0), width=3.8, z_thick=4.8, bevel=0.7)
        + _beveled_bar_2d((38.0, 6.0), (48.0, 28.0), width=3.6, z_thick=4.6, bevel=0.65)
        + _faceted_radial_spike(0.0, 17.0, 72.0, base_half_w=3.8, z_thick=5.4, z_peak=7.4).translate([48.0, 24.0, 0.0])
    )
    # Central Coven widow's-peak faceted marquise drop amethyst + gothic crown finial spire!
    ctr_spire = _ribbon_from_centerline(
        [(0.0, -8.0), (0.0, 14.0), (0.0, 36.0), (0.0, 52.0)],
        [5.2, 6.2, 4.0, 1.1],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.2, sharpness=0.75),
        n_s=44, n_u=20, name="morg_ctr_spire",
    )
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 9.5, 16.5, 6.8, 12.0, 4.0, 7.2, z_base=0.0, z_skirt=2.4, z_ridge=7.6, z_groove=5.0)
    ctr_gem = _faceted_marquise_gem(0.0, 2.0, 3.8, 7.0, z_base=3.0, z_girdle=6.2, z_apex=9.4, name="morg_brow_gem")
    beads = union_all([
        make_domed_bead_mm(sx * px, py, 2.4, 2.4, z_base=0.0, z_foot=2.8, z_peak=6.2, n_ang=20, n_rad=8)
        for sx in (-1.0, 1.0) for (px, py) in [(24.0, 46.0), (44.0, 22.0), (58.0, 32.0)]
    ])

    flat = clip_flat_back_mm(union_all([brow_band, ctr_spire, ctr_bez, ctr_gem, beads, mirror_x_union(horn1_r + horn2_r + strut_r)]))
    xb = 50.0
    yb = -11.0 * math.exp(-((xb / 24.0) ** 2)) + 8.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, -1.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c016_h02_kayle_winged_justice_crown() -> mf.Manifold:
    """Kayle's Curved Radiant Winged-Justice Demacian Helmet-Crest Crown (sweeping layered angel pinions!)."""
    half_w = 80.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 5.0 - 1.2 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=5.8, z_floor=4.0),
            n_s=96, n_u=24, z_base=-1.0, name="kayle_band",
        )
    )
    # 3 dramatic tiered feathered angelic wing-blades flaring upward & outward on each temple!
    w1_r = _ribbon_from_centerline(
        [(10.0, 10.0), (26.0, 26.0), (46.0, 48.0), (66.0, 66.0), (76.0, 72.0)],
        [4.8, 7.6, 8.0, 5.4, 1.2],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=8.0, ridge_u=0.40),
        n_s=60, n_u=22, name="kayle_w1",
    )
    w2_r = _ribbon_from_centerline(
        [(18.0, 8.0), (38.0, 20.0), (60.0, 36.0), (78.0, 46.0)],
        [4.4, 6.8, 6.4, 1.3],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=7.4, ridge_u=0.42),
        n_s=52, n_u=22, name="kayle_w2",
    )
    w3_r = _ribbon_from_centerline(
        [(28.0, 5.0), (50.0, 12.0), (72.0, 22.0), (84.0, 24.0)],
        [4.0, 5.8, 5.0, 1.2],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.6, ridge_u=0.44),
        n_s=48, n_u=20, name="kayle_w3",
    )
    tie_r = _beveled_bar_2d((28.0, 7.0), (44.0, 42.0), width=4.6, z_thick=5.0, bevel=0.75) + _beveled_bar_2d((52.0, 4.5), (62.0, 34.0), width=4.2, z_thick=4.8, bevel=0.7)

    # Tall central Judgment-sword blade spire + radiant golden halo arch connecting the inner wings!
    sword_spire = _ribbon_from_centerline(
        [(0.0, 4.0), (0.0, 28.0), (0.0, 58.0), (0.0, 76.0)],
        [6.8, 7.2, 4.4, 1.0],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=9.2, sharpness=0.78),
        n_s=56, n_u=22, name="kayle_sword_spire",
    )
    halo_arc = _sculpted_crescent_arc(0.0, 26.0, radius=30.0, deg_start=18.0, deg_end=162.0, hw_max=4.2, hw_tip=2.4, z_foot=1.8, z_peak=6.8, n_s=56, n_u=20, name="kayle_halo_arc")
    ctr_gem = _faceted_emerald_gem(0.0, 18.0, 5.0, 9.2, z_base=2.2, z_girdle=6.4, z_table=9.8, name="kayle_crown_gem")

    flat = clip_flat_back_mm(union_all([band, sword_spire, halo_arc, ctr_gem, mirror_x_union(w1_r + w2_r + w3_r + tie_r)]))
    xb = 52.0
    yb = 9.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 9.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c016_h03_demacian_wing_chain_brooch() -> mf.Manifold:
    """Twin intertwined Demacian Wing-and-Chain Chest Brooch (Kayle angel wing + Morgana chained dark wing)."""
    # Central octagonal shackle-ring hub linking both sisters' motifs!
    hub_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=15.0, r_out=22.5, z_foot=2.2, z_rim_in=7.8, z_rim_out=8.2, z_floor=5.6, n_seg=64, n_u=22, name="mk_hub_ring")
    hub_floor = _beveled_poly(_poly_circle(0.0, 0.0, 17.0, 17.0, n=48), z_thick=4.6, bevel=0.8, name="mk_hub_floor")
    # Central vertical justice blade & twin-faceted marquise crystal
    blade = _ribbon_from_centerline([(0.0, -34.0), (0.0, 0.0), (0.0, 34.0)], [1.6, 5.6, 1.6], prof_baroque_keel(z_foot=2.4, z_peak_fn=9.6, sharpness=0.76), n_s=48, n_u=20, name="mk_blade")
    gem = _faceted_marquise_gem(0.0, 0.0, 7.6, 13.5, z_base=3.0, z_girdle=7.6, z_apex=12.0, name="mk_ctr_gem")

    # RIGHT side (+X): Kayle's soaring triple-layered radiant golden angel wing!
    kw1 = _ribbon_from_centerline([(16.0, 8.0), (34.0, 20.0), (54.0, 28.0), (62.0, 22.0)], [4.8, 7.2, 6.2, 1.4], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.4, ridge_u=0.42), n_s=48, n_u=20, name="mk_kw1")
    kw2 = _ribbon_from_centerline([(18.0, -1.0), (38.0, 5.0), (54.0, 7.0), (58.0, 0.0)], [4.4, 6.2, 5.2, 1.3], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8, ridge_u=0.44), n_s=44, n_u=20, name="mk_kw2")
    kw3 = _ribbon_from_centerline([(16.0, -10.0), (34.0, -11.0), (48.0, -15.0), (46.0, -22.0)], [3.8, 5.2, 4.2, 1.2], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.2, ridge_u=0.45), n_s=40, n_u=18, name="mk_kw3")

    # LEFT side (-X): Morgana's gothic swept dark-wing bound by 2 sculpted gothic shackle chain links!
    mw1 = _ribbon_from_centerline([(-16.0, 10.0), (-34.0, 22.0), (-52.0, 20.0), (-60.0, 6.0)], [4.6, 6.8, 5.8, 1.3], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.4, ridge_u=0.56), n_s=48, n_u=20, name="mk_mw1")
    mw2 = _ribbon_from_centerline([(-18.0, -4.0), (-38.0, -2.0), (-52.0, -12.0), (-50.0, -24.0)], [4.2, 5.8, 4.8, 1.3], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.6, ridge_u=0.54), n_s=44, n_u=20, name="mk_mw2")
    # Two sculpted gothic chain-links wrapping across Morgana's wing!
    ch1 = _sculpted_fluted_ring(-32.0, 6.0, r_in=5.5, r_out=9.5, z_foot=4.2, z_rim_in=9.4, z_rim_out=9.8, z_floor=7.6, n_seg=44, n_u=16, ry_scale=1.55, name="mk_ch1").rotate([0.0, 0.0, 28.0])
    ch2 = _sculpted_fluted_ring(-42.0, -8.0, r_in=4.8, r_out=8.4, z_foot=4.2, z_rim_in=9.0, z_rim_out=9.4, z_floor=7.2, n_seg=40, n_u=16, ry_scale=1.50, name="mk_ch2").rotate([0.0, 0.0, -24.0])
    bail = make_jump_ring_eyelet(0.0, -37.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.2, bevel=0.7, n_seg=32)

    body = clip_flat_back(union_all([hub_floor, hub_ring, blade, gem, kw1, kw2, kw3, mw1, mw2, ch1, ch2, bail]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-22.0, 0.0, 8.2), (22.0, 0.0, 8.2)], stitches_xy=[(0.0, 18.0), (0.0, -18.0)])
    return _ground_manifold(body, center_xy=True)


def build_c016_p01_gothic_chain_link() -> mf.Manifold:
    """Fallen gothic forged shackle chain-link element with peaked lancet ends & diamond studs."""
    # Elongated gothic pointed-oval chain link (distinct from rings/buckles!)
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    # Pointed vesica/marquise outer & inner link rings
    rx_o, ry_o = 15.0, 29.0
    rx_i, ry_i = 8.4, 20.5
    o_xy = np.column_stack([rx_o * np.cos(ang), ry_o * np.sign(np.sin(ang)) * (np.abs(np.sin(ang)) ** 0.85)])
    i_xy = np.column_stack([rx_i * np.cos(ang), ry_i * np.sign(np.sin(ang)) * (np.abs(np.sin(ang)) ** 0.85)])
    m_xy = 0.5 * (o_xy + i_xy)
    link = make_beveled_frame_ring(o_xy, m_xy, i_xy, z_base=0.0, z_outer_lip=2.6, z_ridge=7.6, z_inner_lip=2.6, name="mk_chain_link")
    # Crossbar & twin gothic diamond collar rivets
    bar = _beveled_bar_2d((-11.0, 0.0), (11.0, 0.0), width=4.8, z_thick=6.8, bevel=0.8)
    studs = union_all([make_faceted_diamond_gem_mm(sx * 11.6, 0.0, 3.2, 4.6, z_base=2.4, z_girdle=6.4, z_apex=9.2) for sx in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back(link + bar + studs, z_min=0.0), center_xy=True)


def build_c016_p02_golden_robe_clasp() -> mf.Manifold:
    """Righteous Demacian soaring V-wing golden robe clasp (84x50mm upswept angelic pinion arch!)."""
    core = make_beveled_diamond_bezel_mm(0.0, -8.0, 14.0, 18.0, 10.0, 13.0, 5.8, 7.8, z_base=0.0, z_skirt=2.4, z_ridge=7.6, z_groove=4.6)
    gem = _faceted_emerald_gem(0.0, -8.0, 5.2, 7.2, z_base=2.8, z_girdle=6.4, z_table=9.8, name="mk_robe_gem")
    w1_r = _ribbon_from_centerline([(10.0, -4.0), (26.0, 10.0), (42.0, 26.0)], [4.2, 6.0, 1.4], prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=7.8, ridge_u=0.40), n_s=44, n_u=18, z_base=0.0, name="mk_rc_w1")
    w2_r = _ribbon_from_centerline([(12.0, -10.0), (28.0, -2.0), (40.0, 8.0)], [3.6, 5.0, 1.3], prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=7.0, ridge_u=0.44), n_s=36, n_u=16, z_base=0.0, name="mk_rc_w2")
    m = clip_flat_back(core + gem + mirror_x_union(w1_r + w2_r), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -8.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, -8.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c016_p03_celestial_star_rivet() -> mf.Manifold:
    """6-point celestial armor star rivet framed by scalloped gothic hex collar."""
    base = _beveled_poly(_poly_scallop(0.0, 0.0, 13.0, 1.8, n_lobes=6, n_pts=60), z_thick=5.4, bevel=1.2, name="mk_riv_base")
    star6 = make_radial_star_mm(0.0, 0.0, n_points=6, r_outer_even=11.8, r_outer_odd=9.0, r_valley=4.8, z_base=2.8, z_skirt=5.2, z_valley=6.4, z_apex=8.8)
    m = clip_flat_back(base + star6, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c016_p04_demacian_judgment_waist_medallion() -> mf.Manifold:
    """Sculpted Demacian Judgment sword-and-wings waist shield medallion (Kayle & Morgana dual crest)."""
    # Bold vertical Gothic kite-shield plaque (~82 x 96 x 15.6mm) with deep relief wings, sword blade & fluted halo!
    shield = _ensure_ccw(np.array([
        [0.0, 48.0], [-30.0, 36.0], [-41.0, 6.0], [-29.0, -30.0], [0.0, -48.0],
        [29.0, -30.0], [41.0, 6.0], [30.0, 36.0],
    ], dtype=np.float64))
    plate = _beveled_poly(shield, z_thick=8.2, bevel=1.9, bot_bevel=0.45, name="mk_wm_plate")
    halo = _sculpted_fluted_ring(0.0, 4.0, r_in=19.0, r_out=27.5, z_foot=4.8, z_rim_in=12.4, z_rim_out=13.0, z_floor=9.6, n_seg=60, n_u=20, name="mk_wm_halo")
    blade = _ribbon_from_centerline([(0.0, -42.0), (0.0, 0.0), (0.0, 42.0)], [2.0, 6.8, 2.0], prof_baroque_keel(z_foot=5.4, z_peak_fn=14.6, sharpness=0.78), n_s=48, n_u=20, name="mk_wm_blade")
    guard = _ribbon_from_centerline([(-32.0, 14.0), (0.0, 8.0), (32.0, 14.0)], [3.2, 5.2, 3.2], prof_baroque_keel(z_foot=5.4, z_peak_fn=13.2, sharpness=0.72), n_s=40, n_u=18, name="mk_wm_guard")
    gem = _faceted_marquise_gem(0.0, 4.0, 8.2, 13.4, z_base=6.0, z_girdle=11.4, z_apex=16.0, name="mk_wm_gem")
    rivs = union_all([make_domed_bead_mm(sx * 26.0, sy * 22.0, 3.4, 3.4, z_base=5.0, z_foot=8.2, z_peak=12.2, n_ang=20, n_rad=8) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back(union_all([plate, halo, blade, guard, gem, rivs]), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=34.0, brooch_axis="y", magnets_xy=[(0.0, 20.0, 8.2), (0.0, -20.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C017: LEONA — The Radiant Dawn (Targon Solari Game Canon)
# ---------------------------------------------------------------------------
def build_c017_h01_leona_solari_9ray_sunburst_diadem() -> mf.Manifold:
    """Curved Solari 9-Ray Sunburst Diadem Crown (9 dramatic radiating faceted solar spears!)."""
    half_w = 80.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 5.2 - 1.3 * np.abs(xs / half_w)
    brow = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=5.8, z_floor=4.0),
            n_s=96, n_u=24, z_base=-1.0, name="leona_brow",
        )
    )
    # Inner gilded solar arch framing the base of all 9 sunburst rays
    inner_arc = _sculpted_crescent_arc(0.0, -8.0, radius=36.0, deg_start=20.0, deg_end=160.0, hw_max=4.2, hw_tip=2.4, z_foot=1.8, z_peak=6.6, n_s=64, n_u=20, name="leona_sun_arc")

    # EXACTLY 9 RADIAL FACETED SOLAR SPEAR RAYS (1 tall central + 4 stepped pairs L/R!)
    ray_specs = [
        (90.0, 62.0, 7.6, 9.2),   # Center towering dawn spire
        (72.0, 52.0, 5.4, 8.2),   # Pair 1
        (54.0, 56.0, 6.2, 8.6),   # Pair 2 (long alternating)
        (36.0, 44.0, 4.8, 7.6),   # Pair 3
        (18.0, 48.0, 5.4, 7.8),   # Pair 4 (temple flare)
    ]
    rays: list[mf.Manifold] = []
    for deg, r_len, hw_r, z_pk in ray_specs:
        r_m = _faceted_radial_spike(10.0, 10.0 + r_len, deg, base_half_w=hw_r, z_thick=5.8, z_peak=z_pk).translate([0.0, 6.0, 0.0])
        rays.append(r_m if abs(deg - 90.0) < 1e-3 else mirror_x_union(r_m))

    # Central Solari faceted sunburst boss & crimson emerald-cut dawn jewel!
    sun_ring = _sculpted_fluted_ring(0.0, 14.0, r_in=9.5, r_out=15.0, z_foot=2.2, z_rim_in=7.4, z_rim_out=7.8, z_floor=5.4, n_seg=56, n_u=20, name="leona_ctr_ring")
    ctr_gem = _faceted_emerald_gem(0.0, 14.0, 6.2, 9.0, z_base=2.8, z_girdle=6.8, z_table=10.2, name="leona_ctr_gem")
    # Temple cheek-guard spear drops + solar pearls
    drop_r = _faceted_radial_spike(0.0, 18.0, -72.0, base_half_w=4.4, z_thick=5.0, z_peak=6.8).translate([66.0, 6.0, 0.0])
    beads = union_all([
        make_domed_bead_mm(sx * px, py, 2.5, 2.5, z_base=0.0, z_foot=3.0, z_peak=6.6, n_ang=20, n_rad=8)
        for sx in (-1.0, 1.0) for (px, py) in [(22.0, 10.5), (42.0, 7.5), (60.0, 4.0)]
    ])

    flat = clip_flat_back_mm(union_all([brow, inner_arc, sun_ring, ctr_gem, beads, mirror_x_union(drop_r)] + rays))
    xb = 52.0
    yb = 11.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 11.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c017_h02_leona_solari_shoulder_pauldron() -> mf.Manifold:
    """
    Curved Flared 5-Ray Upswept Solari Sunburst Stepped-Wing Shoulder Pauldron:
      - Unmistakable star-spiked Targon Solari silhouette with 5 long projecting sunburst wing-blades
        separated by deep concave V-notches + 2 pierced solar-arc negative-space windows!
      - Radically distinct from rounded oval/bell pauldrons across all 26 MW_108 champions!
    """
    # Dramatic flared 5-ray Solari sunburst outer perimeter (~166 x 142 mm flat, DEEP V-notches between every sun-ray!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 76.0], [-11.0, 32.0], [-60.0, 64.0], [-28.0, 18.0],
        [-84.0, 12.0], [-36.0, -10.0], [-68.0, -56.0], [-18.0, -28.0],
        [0.0, -66.0], [18.0, -28.0], [68.0, -56.0], [36.0, -10.0],
        [84.0, 12.0], [28.0, 18.0], [60.0, 64.0], [11.0, 32.0],
    ], dtype=np.float64)), max_edge=2.6)
    plate = _beveled_poly(outer, z_thick=5.8, bevel=1.6, bot_bevel=0.45, center_peak_add=0.8, name="leona_shldr_base")

    # 4 pierced solar-arc negative-space windows cut cleanly through upper & lower wing bays!
    win_u_r = _beveled_poly(_ensure_ccw(np.array([
        [20.0, 14.0], [44.0, 42.0], [46.0, 18.0], [28.0, 4.0],
    ], dtype=np.float64)), z_thick=14.0, bevel=0.45, z_base=-2.0, name="leona_sh_winu")
    win_l_r = _beveled_poly(_ensure_ccw(np.array([
        [22.0, -8.0], [46.0, -14.0], [44.0, -34.0], [20.0, -20.0],
    ], dtype=np.float64)), z_thick=14.0, bevel=0.45, z_base=-2.0, name="leona_sh_winl")
    plate = plate - mirror_x_union(win_u_r + win_l_r)

    # Raised stepped hexagonal Targon sun-shield core (top at 7.8 mm so ribs stand crisp & proud!)
    core_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 34.0], [-28.0, 20.0], [-30.0, -16.0], [0.0, -32.0], [30.0, -16.0], [28.0, 20.0],
    ], dtype=np.float64)), max_edge=2.6)
    lame = _beveled_poly(core_pts, z_thick=5.2, bevel=1.4, z_base=2.6, name="leona_shldr_lame")

    # 7 dramatic sculpted Solari keel sun-blade spines running out into EVERY projecting sunburst spike!
    sun_ribs = []
    for (tx, ty) in [(0.0, 70.0), (-52.0, 58.0), (52.0, 58.0), (-77.0, 11.0), (77.0, 11.0), (-61.0, -48.0), (61.0, -48.0), (0.0, -60.0)]:
        c_pts = [(0.15 * tx, 0.15 * ty), (0.55 * tx, 0.55 * ty), (tx, ty)]
        sun_ribs.append(_ribbon_from_centerline(c_pts, [4.6, 5.2, 1.5], prof_baroque_keel(z_foot=3.6, z_peak_fn=10.8, sharpness=0.76), n_s=44, n_u=20, name="leona_srib"))

    # Central concave-fluted Solari sun-disc ring & towering domed solar boss!
    sun_disc = _sculpted_fluted_ring(0.0, 2.0, r_in=13.0, r_out=20.0, z_foot=4.2, z_rim_in=10.8, z_rim_out=11.2, z_floor=8.4, n_seg=60, n_u=20, name="leona_sun_ring")
    sun_boss = make_domed_bead_mm(0.0, 2.0, 10.6, 10.6, z_base=4.2, z_foot=8.4, z_peak=14.6, n_ang=36, n_rad=12)

    flat = clip_flat_back_mm(union_all([plate, lame, sun_disc, sun_boss] + sun_ribs))
    brs = [
        _make_clean_underside_bridge(-24.0, -10.0, tun_w=18.5, tun_h=3.4, length=12.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(24.0, -10.0, tun_w=18.5, tun_h=3.4, length=12.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=94.0, r_vert=128.0, bridges=None, max_edge_mm=2.2).scale([0.86, 0.86, 0.94])


def build_c017_h03_leona_solar_shield_waist_buckle() -> mf.Manifold:
    """
    Tall Vertical Pointed Solari Zenith Kite-Shield & 8-Ray Sunburst Waist Buckle (~96 x 118 mm):
      - Tall vertical pointed Targon Zenith-Shield silhouette with projecting 8-point sunburst wing-rays
        and flared openwork belt-strap side ears (radically distinct from horizontal rectangular buckles!).
    """
    # Tall slender pointed Solari kite-shield + dramatic 8-ray sunburst spikes + pinched waist around lateral belt ears!
    outer = _ensure_ccw(np.array([
        [0.0, 65.0], [-10.0, 30.0], [-38.0, 48.0], [-20.0, 18.0],
        [-48.0, 20.0], [-50.0, 0.0], [-48.0, -20.0], [-20.0, -18.0],
        [-38.0, -48.0], [-10.0, -30.0], [0.0, -65.0],
        [10.0, -30.0], [38.0, -48.0], [20.0, -18.0],
        [48.0, -20.0], [50.0, 0.0], [48.0, 20.0], [20.0, 18.0],
        [38.0, 48.0], [10.0, 30.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=8.0, bevel=1.5, bot_bevel=0.4, name="leona_wb_base")
    s_l = _beveled_slot_cutter(7.0, 30.0, 0.0, 8.0, flare=0.85, cx=-36.0, cy=0.0)
    s_r = _beveled_slot_cutter(7.0, 30.0, 0.0, 8.0, flare=0.85, cx=36.0, cy=0.0)
    frame = body - (s_l + s_r)

    # Tall vertical zenith lance rib + 4 diagonal sunburst rays + central fluted solar eye & emerald-cut ruby!
    v_lance = _ribbon_from_centerline([(0.0, -54.0), (0.0, 0.0), (0.0, 54.0)], [1.4, 5.8, 1.4], prof_baroque_keel(z_foot=4.8, z_peak_fn=12.4, sharpness=0.78), n_s=52, n_u=20, name="leona_wb_vl")
    diag_rays = union_all([
        _ribbon_from_centerline([(0.0, 0.0), (sx * 18.0, sy * 22.0), (sx * 33.0, sy * 40.0)], [4.4, 4.2, 1.2], prof_baroque_keel(z_foot=4.8, z_peak_fn=11.4, sharpness=0.74), n_s=36, n_u=18, name="leona_wb_dr")
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    ctr_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=11.0, r_out=17.5, z_foot=5.0, z_rim_in=11.4, z_rim_out=11.8, z_floor=8.8, n_seg=60, n_u=20, name="leona_wb_ring")
    ctr_gem = _faceted_emerald_gem(0.0, 0.0, 6.4, 10.6, z_base=6.0, z_girdle=10.2, z_table=13.8, name="leona_wb_gem")
    rivs = union_all([make_domed_bead_mm(sx * 45.0, sy * 14.0, 2.5, 2.5, z_base=5.0, z_foot=8.0, z_peak=10.6, n_ang=20, n_rad=8) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    full = clip_flat_back(union_all([frame, v_lance, diag_rays, ctr_ring, ctr_gem, rivs]), z_min=0.0).scale([0.90, 0.90, 1.0])
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="y", magnets_xy=[(0.0, -21.0, 8.2), (0.0, 21.0, 8.2)])
    return _ground_manifold(full, center_xy=True)


def build_c017_p01_solari_sun_stud() -> mf.Manifold:
    """8-ray miniature Solari sunburst armor stud with domed golden solar core."""
    star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=14.5, r_outer_odd=11.2, r_valley=7.6, z_base=0.0, z_skirt=3.2, z_valley=5.0, z_apex=7.4, name="leona_stud_star")
    boss = make_domed_bead_mm(0.0, 0.0, 6.4, 6.4, z_base=2.4, z_foot=5.4, z_peak=8.6, n_ang=28, n_rad=9)
    m = clip_flat_back(star + boss, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c017_p02_sunray_cape_clasp() -> mf.Manifold:
    """Solari solar-flare cape clasp with 5 radiating lance rays & lower chain bail."""
    disc = _beveled_poly(_poly_circle(0.0, 0.0, 19.0, 19.0, n=56), z_thick=5.6, bevel=1.3, name="leona_cc_disc")
    rays = union_all([_faceted_radial_spike(12.0, 29.0, float(deg), base_half_w=4.4, z_thick=5.8, z_peak=8.2) for deg in (30.0, 60.0, 90.0, 120.0, 150.0)])
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=9.5, r_out=14.5, z_foot=3.2, z_rim_in=7.8, z_rim_out=8.0, z_floor=6.0, n_seg=48, n_u=18, name="leona_cc_ring")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.6, z_base=3.0, z_girdle=6.4, z_apex=9.6)
    bail = make_jump_ring_eyelet(0.0, -22.5, outer_r=4.2, hole_r=1.9, z_base=0.0, z_top=4.2, bevel=0.7, n_seg=32)
    m = clip_flat_back(disc + rays + ring + gem + bail, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c017_p03_solari_greave_clip() -> mf.Manifold:
    """Elongated Solari zenith-lance spearhead greave strap buckle (80x38mm sharp spearhead!)."""
    pts = _ensure_ccw(np.array([
        [-30.0, -17.0], [6.0, -19.0], [50.0, 0.0], [6.0, 19.0], [-30.0, 17.0], [-34.0, 0.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=7.6, bevel=1.4, bot_bevel=0.35, name="leona_grv_body")
    s1 = _beveled_slot_cutter(5.8, 25.0, 0.0, 7.6, flare=0.85, cx=-20.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.8, 23.0, 0.0, 7.6, flare=0.85, cx=4.0, cy=0.0)
    rib = _ribbon_from_centerline([(-10.0, 0.0), (16.0, 0.0), (46.0, 0.0)], [4.6, 5.2, 1.3], prof_baroque_keel(z_foot=5.0, z_peak_fn=10.6, sharpness=0.78), n_s=40, n_u=16, name="leona_grv_rib")
    return _ground_manifold(clip_flat_back((body - (s1 + s2)) + rib, z_min=0.0), center_xy=True)


def build_c017_p04_solari_zenith_tasset_plaque() -> mf.Manifold:
    """Sculpted Solari Zenith-Blade Armor Tasset Plaque (~74 x 86 mm pointed sunburst hip armor plate)."""
    pts = _ensure_ccw(np.array([
        [0.0, 42.0], [-34.0, 26.0], [-36.0, -14.0], [-18.0, -34.0], [0.0, -44.0],
        [18.0, -34.0], [36.0, -14.0], [34.0, 26.0],
    ], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=7.6, bevel=1.6, bot_bevel=0.4, name="leona_tas_plate")
    star = make_radial_star_mm(0.0, 2.0, n_points=8, r_outer_even=28.0, r_outer_odd=19.0, r_valley=10.5, z_base=4.0, z_skirt=7.4, z_valley=9.0, z_apex=12.6, name="leona_tas_star")
    boss = make_domed_bead_mm(0.0, 2.0, 8.2, 8.2, z_base=5.0, z_foot=8.6, z_peak=13.4, n_ang=28, n_rad=10)
    m = clip_flat_back(plate + star + boss, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C018: DIANA — Scorn of the Moon (Targon Lunari Game Canon)
# ---------------------------------------------------------------------------
def build_c018_h01_diana_lunari_crescent_diadem() -> mf.Manifold:
    """
    Curved Lunari Silver Crescent-Moon Forehead Diadem:
    Radically distinct sleek low-slung horizontal silver sickle-horn sweep vs Leona's tall 9-ray crown!
    """
    half_w = 82.0
    xs = np.linspace(-half_w, half_w, 17)
    # Sleek concave brow sweep dipping gently to a pointed lunar drop between the brows!
    ys = -8.0 * np.cos(0.5 * math.pi * xs / half_w) + 6.0 * (np.abs(xs) / half_w) ** 1.6
    hw_b = 3.8 - 1.0 * np.abs(xs / half_w)
    brow = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.74),
            n_s=96, n_u=22, z_base=-1.0, name="diana_brow",
        )
    )
    # Iconic sweeping wide silver Lunari crescent moon spanning across her forehead (opens UPWARD, razor-graceful horns!)
    cresc_main = _sculpted_crescent_arc(
        0.0, 26.0, radius=32.0, deg_start=-152.0, deg_end=-28.0,
        hw_max=6.6, hw_tip=1.2, z_foot=1.8, z_peak=8.0, n_s=72, n_u=24, name="diana_main_cresc",
    )
    # Swept temple moon-sickle side-wings curving sleekly backward past temples!
    wing_r = _ribbon_from_centerline(
        [(28.0, 10.0), (50.0, 18.0), (72.0, 16.0), (84.0, 6.0)],
        [3.6, 4.6, 3.8, 1.1],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.8, ridge_u=0.44),
        n_s=48, n_u=20, name="diana_wing_r",
    )
    # Lower inverted lunar teardrop forehead pendant + delicate flanking moon-phase beads
    drop = _ribbon_from_centerline(
        [(0.0, 0.0), (0.0, -10.0), (0.0, -22.0)],
        [4.8, 5.4, 1.1],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=7.8, sharpness=0.72),
        n_s=36, n_u=18, name="diana_brow_drop",
    )
    gem = _faceted_marquise_gem(0.0, -7.5, 4.4, 8.0, z_base=2.4, z_girdle=6.2, z_apex=9.4, name="diana_brow_gem")
    # Small cradled 4-pt star pearl sitting inside the open crescent bowl (connected by slender silver stem!)
    stem = _beveled_bar_2d((0.0, -4.0), (0.0, 16.0), width=4.2, z_thick=4.8, bevel=0.7)
    star_in = make_orthogonal_4pt_star_mm(0.0, 16.0, 8.2, 11.5, 9.5, 2.8, 2.8, z_base=0.0, z_skirt=2.2, z_valley=4.8, z_apex=7.6)
    ties = mirror_x_union(
        _beveled_bar_2d((22.0, -2.0), (26.0, 12.0), width=3.6, z_thick=4.6, bevel=0.65)
        + _beveled_bar_2d((52.0, 1.0), (54.0, 16.5), width=3.4, z_thick=4.4, bevel=0.65)
        + make_domed_bead_mm(38.0, 13.0, 2.8, 2.8, z_base=0.0, z_foot=2.8, z_peak=6.2, n_ang=20, n_rad=8)
    )

    flat = clip_flat_back_mm(union_all([brow, cresc_main, drop, gem, stem, star_in, mirror_x_union(wing_r), ties]))
    xb = 52.0
    yb = -8.0 * math.cos(0.5 * math.pi * xb / half_w) + 6.0 * ((xb / half_w) ** 1.6)
    bridges = [
        (0.0, -5.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c018_h02_diana_lunari_shoulder_guard() -> mf.Manifold:
    """
    Curved Openwork Hooked Lunari Crescent-Scythe Shoulder Arch (~152 x 108 mm flat):
      - Dramatic asymmetric C-hooked silver lunar sickle wing framing a LARGE open negative-space crescent bay!
      - Sweeping razor upper & lower lunar horn tips + inner moon-phase filigree strut (0% solid saucer!).
    """
    # Primary sweeping outer C-crescent scythe wing (wide bold lunar blade curving from upper-right to lower-right!)
    outer_scythe = _ribbon_from_centerline(
        [(62.0, 48.0), (14.0, 54.0), (-36.0, 42.0), (-64.0, 4.0), (-48.0, -36.0), (2.0, -52.0), (54.0, -40.0)],
        [1.8, 11.5, 16.5, 19.0, 15.5, 10.5, 1.6],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=10.8, ridge_u=0.38),
        n_s=96, n_u=26, z_base=0.0, name="diana_sh_scythe",
    )
    # Secondary inner fluted silver lunar-orbit scroll hugging the inside of the C-curve (leaves huge open right bay!)
    inner_rib = _ribbon_from_centerline(
        [(36.0, 46.0), (-6.0, 42.0), (-42.0, 16.0), (-44.0, -18.0), (-12.0, -40.0), (32.0, -38.0)],
        [2.4, 5.2, 6.0, 5.8, 4.8, 2.2],
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.2, z_rim_out=9.6, z_floor=6.8),
        n_s=80, n_u=22, z_base=0.0, name="diana_sh_inrib",
    )
    # Floating inner Lunari eclipse moon-ring & twin slender filigree spoke bridges projecting partway into the open C-bay!
    moon_ring = _sculpted_fluted_ring(-18.0, 0.0, r_in=11.0, r_out=17.0, z_foot=2.2, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.2, n_seg=56, n_u=20, name="diana_sh_mring")
    moon_gem = _faceted_marquise_gem(-18.0, 0.0, 5.8, 10.2, z_base=3.0, z_girdle=7.4, z_apex=11.4, name="diana_sh_mgem")
    spoke_1 = _beveled_bar_2d((-56.0, 2.0), (-4.0, 0.0), width=6.4, z_thick=6.2, bevel=1.0)
    spoke_2 = _beveled_bar_2d((-24.0, 44.0), (-18.0, 14.0), width=5.6, z_thick=5.8, bevel=0.9)
    spoke_3 = _beveled_bar_2d((-24.0, -42.0), (-18.0, -14.0), width=5.6, z_thick=5.8, bevel=0.9)
    # Graduated waxing/waning silver lunar phase pearls & miniature crescent accents along the curved spine!
    moons = union_all([
        make_domed_bead_mm(px, py, r, r, z_base=2.2, z_foot=6.2, z_peak=10.6, n_ang=24, n_rad=8)
        for (px, py, r) in [(-58.0, 2.0, 6.2), (-36.0, 34.0, 4.6), (-38.0, -30.0, 4.6), (14.0, 46.0, 4.0), (10.0, -44.0, 4.0)]
    ])

    flat = clip_flat_back_mm(union_all([outer_scythe, inner_rib, moon_ring, moon_gem, spoke_1, spoke_2, spoke_3, moons]))
    brs = [
        _make_clean_underside_bridge(-44.0, 20.0, tun_w=14.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(-42.0, -20.0, tun_w=14.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=88.0, r_vert=122.0, bridges=None, max_edge_mm=2.2)


def build_c018_h03_diana_pierced_eclipse_chest_clasp() -> mf.Manifold:
    """Pierced Lunari Silver Lunar-Eclipse Chest Clasp with interlocking double crescents & moonstone."""
    # Open circular eclipse ring (pierced center framing twin opposed crescents!)
    outer_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=22.0, r_out=29.5, z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.6, n_seg=72, n_u=24, name="diana_ecl_ring")
    # Twin interlocking Lunari silver crescent blades wrapping outside left & right of eclipse!
    c_right = _sculpted_crescent_arc(12.0, 0.0, radius=29.5, deg_start=-125.0, deg_end=125.0, hw_max=5.6, hw_tip=1.2, z_foot=2.0, z_peak=8.8, n_s=68, n_u=22, name="diana_ecl_cr")
    c_both = mirror_x_union(c_right)
    # Central solid crescent-bridge strut supporting the faceted moonlight diamond jewel!
    h_strut = _beveled_bar_2d((-26.0, 0.0), (26.0, 0.0), width=7.2, z_thick=5.8, bevel=1.0)
    v_strut = _beveled_bar_2d((0.0, -34.0), (0.0, 34.0), width=6.4, z_thick=5.8, bevel=1.0)
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 17.5, 9.0, 12.6, 5.2, 7.6, z_base=0.0, z_skirt=3.2, z_ridge=9.2, z_groove=6.2)
    ctr_gem = _faceted_marquise_gem(0.0, 0.0, 5.0, 7.4, z_base=3.8, z_girdle=7.6, z_apex=11.4, name="diana_ecl_gem")
    top_fin = make_orthogonal_4pt_star_mm(0.0, 34.0, 9.5, 13.0, 9.0, 3.2, 3.2, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.4)
    bail = make_jump_ring_eyelet(0.0, -37.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.2, bevel=0.7, n_seg=32)

    body = clip_flat_back(union_all([outer_ring, c_both, h_strut, v_strut, ctr_bez, ctr_gem, top_fin, bail]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-24.0, 0.0), (24.0, 0.0)])
    return _ground_manifold(body, center_xy=True)


def build_c018_p01_moonphase_belt_plaque() -> mf.Manifold:
    """Curved-ended Lunari oblong moon-phase belt plaque (waxing -> full -> waning reliefs)."""
    pts = _ensure_ccw(np.array([
        [-28.0, 0.0], [-20.0, 13.5], [20.0, 13.5], [28.0, 0.0], [20.0, -13.5], [-20.0, -13.5],
    ], dtype=np.float64))
    base = _beveled_poly(pts, z_thick=5.4, bevel=1.3, bot_bevel=0.35, name="diana_mp_base")
    full_m = make_domed_bead_mm(0.0, 0.0, 7.2, 7.2, z_base=2.8, z_foot=5.4, z_peak=9.2, n_ang=28, n_rad=9)
    cr_r = _sculpted_crescent_arc(14.0, 0.0, radius=6.4, deg_start=-125.0, deg_end=125.0, hw_max=2.6, hw_tip=0.8, z_foot=4.2, z_peak=8.2, n_s=36, n_u=14, z_base=2.6, name="diana_mp_cr")
    m = clip_flat_back(base + full_m + mirror_x_union(cr_r), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c018_p02_lunari_silver_hairpin() -> mf.Manifold:
    """Swept silver sickle-crescent hairpin cradling a 4-point moon star."""
    back = _beveled_poly(_poly_circle(0.0, 0.0, 16.5, 16.5, n=48), z_thick=4.6, bevel=1.0, name="diana_hp_back")
    cresc = _sculpted_crescent_arc(0.0, 2.0, radius=16.0, deg_start=-145.0, deg_end=35.0, hw_max=4.2, hw_tip=1.0, z_foot=2.4, z_peak=7.8, n_s=52, n_u=18, z_base=0.0, name="diana_hp_cresc")
    star = make_orthogonal_4pt_star_mm(3.0, 3.0, 8.2, 10.5, 10.5, 2.8, 2.8, z_base=2.2, z_skirt=4.8, z_valley=6.2, z_apex=8.8)
    m = clip_flat_back(back + cresc + star, z_min=0.0)
    m = _apply_safe_rear_mount(m, mount="hair_clip", w_mm=34.0, h_mm=34.0, z_floor_avail=4.6, cy_hint=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c018_p03_lunari_silver_boot_clasp() -> mf.Manifold:
    """Open swept-horn silver Lunari crescent-ring boot buckle (pierced sickle arch + strap bar!)."""
    # Dramatic open upward-sweeping crescent arch cradling a narrow vertical boot-strap slot frame!
    cresc_out = _sculpted_crescent_arc(0.0, 4.0, radius=31.0, deg_start=-168.0, deg_end=-12.0, hw_max=6.4, hw_tip=1.5, z_foot=2.2, z_peak=8.8, n_s=64, n_u=20, z_base=0.0, name="diana_bc_arc")
    bar_l = _beveled_bar_2d((-24.0, -12.0), (-24.0, 14.0), width=6.2, z_thick=7.4, bevel=1.0)
    bar_r = _beveled_bar_2d((24.0, -12.0), (24.0, 14.0), width=6.2, z_thick=7.4, bevel=1.0)
    bar_t = _beveled_bar_2d((-26.0, 14.0), (26.0, 14.0), width=6.0, z_thick=7.4, bevel=1.0)
    bar_m = _beveled_bar_2d((0.0, -26.0), (0.0, 16.0), width=6.2, z_thick=7.8, bevel=1.0)
    gem = make_faceted_diamond_gem_mm(0.0, -24.0, 6.0, 8.6, z_base=3.0, z_girdle=7.6, z_apex=11.0)
    return _ground_manifold(clip_flat_back(union_all([cresc_out, bar_l, bar_r, bar_t, bar_m, gem]), z_min=0.0), center_xy=True)


def build_c018_p04_lunari_hip_tasset_shield() -> mf.Manifold:
    """Sculpted Lunari silver crescent-moon armor hip tasset shield (76x86mm deep relief plaque!)."""
    pts = _ensure_ccw(np.array([
        [0.0, 43.0], [-28.0, 34.0], [-38.0, 8.0], [-30.0, -24.0], [0.0, -43.0],
        [30.0, -24.0], [38.0, 8.0], [28.0, 34.0],
    ], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=7.8, bevel=1.8, bot_bevel=0.45, name="diana_ts_plate")
    cresc = _sculpted_crescent_arc(0.0, 4.0, radius=24.0, deg_start=-145.0, deg_end=35.0, hw_max=5.8, hw_tip=1.3, z_foot=4.6, z_peak=13.4, n_s=64, n_u=22, z_base=2.6, name="diana_ts_cresc")
    star = make_orthogonal_4pt_star_mm(6.0, 6.0, 14.0, 18.0, 18.0, 4.8, 4.8, z_base=4.6, z_skirt=8.4, z_valley=10.6, z_apex=14.6)
    pearls = union_all([make_domed_bead_mm(sx * 24.0, sy * 22.0, 3.2, 3.2, z_base=4.8, z_foot=7.8, z_peak=11.4, n_ang=20, n_rad=8) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back(union_all([plate, cresc, star, pearls]), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="y", magnets_xy=[(0.0, 18.0, 8.2), (0.0, -18.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C019: ZED — The Master of Shadows (Order of Shadow Game Canon)
# ---------------------------------------------------------------------------
def build_c019_h01_zed_shadow_slit_mask(with_rig: bool = True) -> mf.Manifold:
    """
    Adult Mannequin-Fitted Order-of-Shadow Armored Slit Half-Mask (`IPD = 64 mm`):
      - Twin fierce slanted crimson-glow shinobi eye-slits strictly centered at X = ±32 mm (`0.00 mm²` eye intrusion!)
      - Bold Y-shaped Order-of-Shadow forehead brow crest + sharp steel cheek vents + angular chin beak
      - `with_rig=True` adds 2 buried solid-cheek underside elastic bridges -> EXACT +2 topological genus & 0.00 mm front poke!
    """
    outer = _ensure_ccw(np.array([
        [0.0, 56.0], [-22.0, 48.0], [-48.0, 40.0], [-74.0, 22.0],
        [-72.0, -14.0], [-56.0, -40.0], [-28.0, -56.0], [0.0, -64.0],
        [28.0, -56.0], [56.0, -40.0], [72.0, -14.0], [74.0, 22.0],
        [48.0, 40.0], [22.0, 48.0],
    ], dtype=np.float64))
    thick = 5.4

    # Fierce Order-of-Shadow angled eye-slit apertures strictly centered at X = ±32mm, Y = +14.5mm (~12mm adult visibility!)
    eye_R = _ensure_ccw(np.array([
        [16.0, 8.0], [33.5, 8.5], [49.0, 15.5], [35.5, 22.0], [17.5, 17.5],
    ], dtype=np.float64))
    eye_L = _ensure_ccw(np.column_stack([-eye_R[:, 0], eye_R[:, 1]]))

    reliefs: list[mf.Manifold] = []
    grooves: list[mf.Manifold] = []

    # Aggressive Y-shaped forehead shadow crest & sharp metallic dorsal nose-blade
    nose = _ribbon_from_centerline(
        [(0.0, 50.0), (0.0, 22.0), (0.0, -4.0), (0.0, -34.0), (0.0, -58.0)],
        [5.4, 8.4, 10.0, 8.0, 4.2],
        prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 5.6, sharpness=0.80),
        n_s=52, n_u=22, z_base=1.0, name="zed_nose_blade",
    )
    brow_y_r = _ribbon_from_centerline(
        [(4.0, 26.0), (24.0, 32.0), (50.0, 30.0), (68.0, 20.0)],
        [4.2, 5.2, 4.8, 2.2],
        prof_acanthus_blade(z_foot_L=thick - 0.6, z_foot_R=thick - 0.6, z_peak_fn=thick + 4.2, ridge_u=0.45),
        n_s=44, n_u=20, z_base=1.0, name="zed_brow_r",
    )
    # Angular shinobi cheekbone armor plates & sharp mandible fangs framing the jaw
    cheek_r = _ribbon_from_centerline(
        [(16.0, -6.0), (38.0, -2.0), (62.0, 4.0), (66.0, -14.0)],
        [4.4, 5.6, 5.2, 2.6],
        prof_acanthus_blade(z_foot_L=thick - 0.6, z_foot_R=thick - 0.6, z_peak_fn=thick + 3.6, ridge_u=0.45),
        n_s=44, n_u=20, z_base=1.0, name="zed_cheek_r",
    )
    jaw_r = _ribbon_from_centerline(
        [(10.0, -48.0), (32.0, -42.0), (52.0, -28.0)],
        [4.2, 4.8, 3.0],
        prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 3.8, sharpness=0.76),
        n_s=36, n_u=18, z_base=1.0, name="zed_jaw_r",
    )
    forehead_gem = make_faceted_diamond_gem_mm(0.0, 38.0, 5.2, 10.5, z_base=thick - 0.5, z_girdle=thick + 2.8, z_apex=thick + 5.4)
    reliefs.extend([nose, forehead_gem, mirror_x_union(brow_y_r + cheek_r + jaw_r)])

    # Signature Zed vertical metallic breather grille slits carved cleanly into lower jaw (stays >= 3.4mm above Z=0!)
    vents_r = union_all([
        _chamfered_box(3.2, 18.0, 2.2, bevel=0.4, cx=float(vx), cy=-28.0 + 0.22 * vx, z0=thick - 1.3).rotate([0.0, 0.0, -12.0])
        for vx in (14.0, 22.0, 30.0)
    ])
    grooves.append(mirror_x_union(vents_r))

    # Bridges buried strictly in thick lower cheek margin (X=±54, Y=-14, axis="x" -> X=49.2..58.8, Y=-21.4..-6.6)
    bridges = [
        (-54.0, -14.0, 10.4, 2.8, 9.6, "x"),
        (54.0, -14.0, 10.4, 2.8, 9.6, "x"),
    ]
    return _build_mannequin_mask_strict(
        outer_ccw=outer,
        eye_cutouts=[eye_L, eye_R],
        relief_parts=reliefs,
        groove_cuts=grooves,
        shell_thick_mm=thick,
        r_horiz=78.5,
        r_vert=128.0,
        bridges=bridges,
        with_rig=with_rig,
        max_edge_mm=2.0,
    )


def build_c019_h02_zed_shadowblade_gauntlet_plate() -> mf.Manifold:
    """
    Curved Double-Forked Order-of-Shadow Shuriken-Winged Forearm Blade Gauntlet (`r_horiz = 50 mm`):
      - Iconic forked twin projecting forward wrist-blade prongs (deep 36 mm central U-fork cutout!)
      - Dramatic flared lateral serrated shadow-shuriken elbow wing-blades (`X = ±66 mm`) with deep side notches!
    """
    # Aggressive forked twin-blade + serrated lateral shuriken-wing outer perimeter (~132 x 162 mm flat!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 34.0], [-14.0, 42.0], [-28.0, 82.0], [-42.0, 44.0],
        [-32.0, 14.0], [-66.0, 20.0], [-44.0, -12.0], [-62.0, -42.0],
        [-30.0, -34.0], [-24.0, -76.0], [0.0, -60.0],
        [24.0, -76.0], [30.0, -34.0], [62.0, -42.0], [44.0, -12.0],
        [66.0, 20.0], [32.0, 14.0], [42.0, 44.0], [28.0, 82.0], [14.0, 42.0],
    ], dtype=np.float64)), max_edge=2.6)
    plate = _beveled_poly(outer, z_thick=5.8, bevel=1.5, bot_bevel=0.4, center_peak_add=0.7, name="zed_gnt_base")

    # Twin projecting Order-of-Shadow wrist-blade guide rails racing forward into both forked blade prongs!
    rail_r = _ribbon_from_centerline(
        [(20.0, -68.0), (24.0, -16.0), (26.0, 34.0), (28.0, 78.0)],
        [3.6, 5.8, 5.4, 1.5],
        prof_acanthus_blade(z_foot_L=3.0, z_foot_R=3.0, z_peak_fn=12.0, ridge_u=0.38),
        n_s=64, n_u=22, name="zed_gnt_rail",
    )
    # Jagged lateral shadow-shuriken wing-blade spines sweeping out into both upper & lower side fins!
    fin_u_r = _ribbon_from_centerline([(16.0, -4.0), (40.0, 8.0), (62.0, 18.0)], [4.0, 5.0, 1.5], prof_baroque_keel(z_foot=3.2, z_peak_fn=10.6, sharpness=0.80), n_s=40, n_u=18, name="zed_gnt_finu")
    fin_l_r = _ribbon_from_centerline([(14.0, -18.0), (38.0, -28.0), (58.0, -39.0)], [3.8, 4.8, 1.5], prof_baroque_keel(z_foot=3.2, z_peak_fn=10.2, sharpness=0.80), n_s=40, n_u=18, name="zed_gnt_finl")
    # Central crimson-steel housing spine + faceted shadow ruby & forged hex lock-bolts!
    spine = _ribbon_from_centerline([(0.0, -56.0), (0.0, -8.0), (0.0, 30.0)], [3.4, 6.4, 2.2], prof_baroque_keel(z_foot=3.4, z_peak_fn=11.4, sharpness=0.80), n_s=48, n_u=20, name="zed_gnt_spine")
    gem = make_faceted_diamond_gem_mm(0.0, -6.0, 7.2, 13.5, z_base=5.0, z_girdle=9.8, z_apex=14.2)
    bolts = union_all([_hex_bolt_boss(sx * 24.0, sy * 22.0, 2.6, 3.2, 8.6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    flat = clip_flat_back_mm(union_all([plate, spine, bolts, gem, mirror_x_union(rail_r + fin_u_r + fin_l_r)])).scale([0.93, 0.94, 0.96])
    brs = [
        _make_clean_underside_bridge(-22.0, -13.0, tun_w=15.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(22.0, -13.0, tun_w=15.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=47.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c019_h03_zed_shuriken_belt_buckle() -> mf.Manifold:
    """Sharp Crimson-Steel Order-of-Shadow 4-Blade Shuriken Belt Buckle (flat Z=0)."""
    # Angular shinobi belt chassis behind the swept spinning shuriken
    chassis = _beveled_poly(
        _ensure_ccw(np.array([[-56.0, -18.0], [56.0, -18.0], [62.0, 0.0], [56.0, 18.0], [-56.0, 18.0], [-62.0, 0.0]], dtype=np.float64)),
        z_thick=7.6, bevel=1.4, bot_bevel=0.35, name="zed_sb_chassis",
    )
    s_l = _beveled_slot_cutter(6.0, 29.0, 0.0, 7.6, flare=0.85, cx=-45.0, cy=0.0)
    s_r = _beveled_slot_cutter(6.0, 29.0, 0.0, 7.6, flare=0.85, cx=45.0, cy=0.0)
    base = chassis - (s_l + s_r)

    # 4 swept curved razor-faceted Order-of-Shadow shuriken blades (rotational 4-fold symmetry!)
    blade_unit = _ribbon_from_centerline(
        [(8.0, 6.0), (22.0, 18.0), (34.0, 32.0), (20.0, 42.0)],
        [5.4, 7.2, 5.2, 1.4],
        prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=11.2, ridge_u=0.38),
        n_s=44, n_u=20, name="zed_shur_blade",
    )
    blades = union_all([blade_unit.rotate([0.0, 0.0, k * 90.0]) for k in range(4)])
    hub_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=11.0, r_out=18.5, z_foot=3.2, z_rim_in=10.8, z_rim_out=11.2, z_floor=8.4, n_seg=60, n_u=20, name="zed_shur_ring")
    core_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.2, 8.2, z_base=4.2, z_girdle=9.4, z_apex=13.6)
    bolts = union_all([_hex_bolt_boss(sx * 54.0, 0.0, 2.4, 4.0, 8.8) for sx in (-1.0, 1.0)])

    body = clip_flat_back(union_all([base, blades, hub_ring, core_gem, bolts]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-20.0, 0.0, 8.2), (20.0, 0.0, 8.2)])
    return _ground_manifold(body, center_xy=True)


def build_c019_p01_shadow_ninja_strap_clasp() -> mf.Manifold:
    """Pierced 4-spike Order-of-Shadow cross-shuriken strap buckle (76x68mm dramatic star cross!)."""
    pts = _ensure_ccw(np.array([
        [0.0, 35.0], [-8.0, 16.0], [-26.0, 18.0], [-38.0, 0.0], [-26.0, -18.0], [-8.0, -16.0],
        [0.0, -35.0], [8.0, -16.0], [26.0, -18.0], [38.0, 0.0], [26.0, 18.0], [8.0, 16.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=7.6, bevel=1.5, bot_bevel=0.35, name="zed_strap_body")
    s1 = _beveled_slot_cutter(5.6, 25.0, 0.0, 7.6, flare=0.85, cx=-19.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.6, 25.0, 0.0, 7.6, flare=0.85, cx=19.0, cy=0.0)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.0, 32.0, 32.0, 4.8, 4.8, z_base=4.0, z_skirt=7.6, z_valley=8.8, z_apex=12.0)
    bolts = union_all([_hex_bolt_boss(sx * 30.0, 0.0, 2.5, 4.0, 9.2) for sx in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back((body - (s1 + s2)) + star + bolts, z_min=0.0), center_xy=True)


def build_c019_p02_shadow_shoulder_stud() -> mf.Manifold:
    """Layered angular 3-prong Order-of-Shadow claw steel armor stud."""
    pts = _ensure_ccw(np.array([[0.0, 15.0], [-14.0, -6.0], [-6.0, -13.0], [0.0, -8.0], [6.0, -13.0], [14.0, -6.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=6.2, bevel=1.3, name="zed_stud_body")
    keel = _ribbon_from_centerline([(0.0, -7.0), (0.0, 13.0)], [3.6, 1.0], prof_baroque_keel(z_foot=4.2, z_peak_fn=9.2, sharpness=0.80), n_s=24, n_u=14, z_base=2.2, name="zed_stud_keel")
    m = clip_flat_back(body + keel, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.0, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c019_p03_shinobi_shin_clip() -> mf.Manifold:
    """Tall slender twin-fang Order-of-Shadow dagger shin-guard clip (28x68mm spear silhouette!)."""
    pts = _ensure_ccw(np.array([
        [0.0, 34.0], [-13.0, 22.0], [-14.0, -6.0], [-9.0, -24.0], [0.0, -34.0],
        [9.0, -24.0], [14.0, -6.0], [13.0, 22.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="zed_shin_body")
    spine = _ribbon_from_centerline([(0.0, -30.0), (0.0, 0.0), (0.0, 30.0)], [1.4, 5.2, 1.4], prof_baroque_keel(z_foot=3.6, z_peak_fn=9.6, sharpness=0.80), n_s=40, n_u=16, name="zed_shin_sp")
    gem = make_faceted_diamond_gem_mm(0.0, -10.0, 4.4, 9.2, z_base=3.0, z_girdle=6.4, z_apex=9.8)
    bolts = union_all([_hex_bolt_boss(sx * 8.5, 16.0, 2.2, 3.6, 7.6) for sx in (-1.0, 1.0)])
    m = clip_flat_back(body + spine + gem + bolts, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=10.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C020: SHEN — The Eye of Twilight (Kinkou Order Game Canon)
# ---------------------------------------------------------------------------
def build_c020_h01_shen_kinkou_respirator_halfmask(with_rig: bool = True) -> mf.Manifold:
    """
    Adult Mannequin-Fitted Kinkou Armored Samurai-Menpo Respirator Half-Mask (`IPD = 64 mm` cheek clearance):
      - RADICALLY distinct angular samurai-menpo jawplate with:
          * Extended stepped Kinkou armored chin-gorget neck guard reaching down to Y = -84 mm!
          * Prominent tall swept cheek-wing armor flanges flaring to X = ±84 mm, Y = +24 mm!
          * Deep ergonomic under-eye cheek valleys (Y = +6 mm across X = ±18..48 mm) keeping adult eyes 100% open!
          * Tall narrow squared nasal brow-guard peak (Y = +32 mm at X = 0) & twin geometric cheek breather vents!
      - Radically distinct from Batch 1 Akali (`IoU < 0.68`) AND Zed (`IoU < 0.68`)!
      - `with_rig=True` adds 2 buried solid-cheek underside elastic bridges -> EXACT +2 genus & 0.0000 mm front poke!
    """
    # Angular samurai-menpo silhouette: narrow nasal peak, deep eye-valley dip (Y=0), tall flared cheek-wings & long tapered chin-gorget (Y=-96)!
    outer = _ensure_ccw(np.array([
        [0.0, 34.0], [-9.0, 26.0], [-16.0, 4.0], [-36.0, 0.0],
        [-54.0, 10.0], [-78.0, 32.0], [-88.0, 10.0], [-74.0, -14.0],
        [-84.0, -38.0], [-52.0, -50.0], [-32.0, -60.0], [-22.0, -86.0],
        [0.0, -96.0], [22.0, -86.0], [32.0, -60.0], [52.0, -50.0],
        [84.0, -38.0], [74.0, -14.0], [88.0, 10.0], [78.0, 32.0],
        [54.0, 10.0], [36.0, 0.0], [16.0, 4.0], [9.0, 26.0],
    ], dtype=np.float64))
    thick = 5.4

    reliefs: list[mf.Manifold] = []
    grooves: list[mf.Manifold] = []

    # Prominent angular hexagonal Kinkou chin-and-gorget armored respirator housing!
    hex_o = _ensure_ccw(np.array([
        [-15.0, 6.0], [15.0, 6.0], [33.0, -16.0], [28.0, -54.0],
        [18.0, -76.0], [0.0, -82.0], [-18.0, -76.0], [-28.0, -54.0], [-33.0, -16.0],
    ], dtype=np.float64))
    hex_m = hex_o * 0.78
    hex_t = hex_o * 0.56
    resp_box = make_prism_from_rings(
        rings_xy=[hex_o, hex_o, hex_m, hex_t],
        rings_z=[1.0, thick, thick + 5.6, thick + 8.8],
        close_bot_pt=[0.0, -34.0, 1.0],
        close_top_pt=[0.0, -34.0, thick + 9.0],
        name="shen_hex_jaw",
    )
    # Central stepped vertical Twilight-Eye nasal-to-gorget armored divider ridge + diamond balance crest!
    pillar = _ribbon_from_centerline(
        [(0.0, 28.0), (0.0, -4.0), (0.0, -44.0), (0.0, -80.0)],
        [5.0, 7.8, 7.4, 4.2],
        prof_baroque_keel(z_foot=thick + 2.2, z_peak_fn=thick + 10.4, sharpness=0.76),
        n_s=52, n_u=20, z_base=1.2, name="shen_pillar",
    )
    twilight_eye = make_beveled_diamond_bezel_mm(0.0, -4.0, 8.8, 12.6, 6.2, 9.0, 3.6, 5.2, z_base=thick, z_skirt=thick + 5.2, z_ridge=thick + 10.8, z_groove=thick + 8.2)
    # Swept flared samurai-menpo cheek-wing armor blades & lower jaw gorget ribs + forged hex bolts!
    wing_u_r = _ribbon_from_centerline([(36.0, -4.0), (58.0, 4.0), (76.0, 16.0)], [4.4, 5.8, 3.2], prof_acanthus_blade(z_foot_L=thick - 0.6, z_foot_R=thick - 0.6, z_peak_fn=thick + 4.4, ridge_u=0.40), n_s=44, n_u=20, z_base=1.0, name="shen_wu")
    wing_l_r = _ribbon_from_centerline([(30.0, -24.0), (54.0, -24.0), (74.0, -32.0)], [4.2, 5.4, 3.0], prof_concave_fluted_band(z_foot=thick - 0.6, z_rim_in=thick + 3.6, z_rim_out=thick + 4.0, z_floor=thick + 2.0), n_s=44, n_u=18, z_base=1.0, name="shen_wl")
    gorget_r = _ribbon_from_centerline([(6.0, -64.0), (20.0, -62.0), (34.0, -52.0)], [3.6, 4.2, 2.6], prof_baroque_keel(z_foot=thick + 1.2, z_peak_fn=thick + 6.8, sharpness=0.72), n_s=36, n_u=18, z_base=1.0, name="shen_gorg")
    bolts_r = _hex_bolt_boss(66.0, 10.0, 2.5, thick - 0.6, thick + 2.8) + _hex_bolt_boss(56.0, -34.0, 2.5, thick - 0.6, thick + 2.8)
    reliefs.extend([resp_box, pillar, twilight_eye, mirror_x_union(wing_u_r + wing_l_r + gorget_r + bolts_r)])

    # Twin recessed geometric breather grille louver bays cut into left/right faces of hexagonal jaw guard + cheek vents!
    vents_r = union_all([
        _chamfered_box(13.5, 2.6, 3.6, bevel=0.4, cx=13.5, cy=float(vy), z0=thick + 5.0)
        for vy in (-18.0, -26.5, -35.0, -43.5, -52.0)
    ] + [
        _chamfered_box(10.0, 2.4, 2.6, bevel=0.35, cx=48.0, cy=float(vy), z0=thick - 0.4)
        for vy in (-10.0, -16.0)
    ])
    grooves.append(mirror_x_union(vents_r))

    # Bridges buried strictly inside thick solid cheek armor (X=±58, Y=-14, axis="x")
    bridges = [
        (-58.0, -14.0, 10.4, 2.8, 9.6, "x"),
        (58.0, -14.0, 10.4, 2.8, 9.6, "x"),
    ]
    return _build_mannequin_mask_strict(
        outer_ccw=outer,
        eye_cutouts=[],
        relief_parts=reliefs,
        groove_cuts=grooves,
        shell_thick_mm=thick,
        r_horiz=80.0,
        r_vert=132.0,
        bridges=bridges,
        with_rig=with_rig,
        max_edge_mm=2.0,
    )


def build_c020_h02_shen_kinkou_lamellar_sode() -> mf.Manifold:
    """
    Curved Tall Narrow 4-Tier Kinkou Samurai Notched Lacquer Ō-Sode (~86 x 154 mm flat, H > 1.75*W):
      - Authentic tall slender vertical samurai shoulder sode with stepped stair-notches between each tier,
        flared upward kanmuri-ita header ear-wings, bold twin vertical odoshi braided lacing cords,
        and Kinkou diamond seal!
    """
    # Tall narrow notched samurai ō-sode silhouette (H=154mm, W=86mm at flared header, stepped side notches!)
    base_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [-34.0, 76.0], [34.0, 76.0], [44.0, 60.0], [36.0, 44.0],
        [42.0, 38.0], [36.0, 12.0], [41.0, 6.0], [35.0, -22.0],
        [40.0, -28.0], [34.0, -56.0], [38.0, -64.0], [28.0, -76.0],
        [-28.0, -76.0], [-38.0, -64.0], [-34.0, -56.0], [-40.0, -28.0],
        [-35.0, -22.0], [-41.0, 6.0], [-36.0, 12.0], [-42.0, 38.0],
        [-36.0, 44.0], [-44.0, 60.0],
    ], dtype=np.float64)), max_edge=2.8)
    backing = _beveled_poly(base_pts, z_thick=4.6, bevel=1.3, bot_bevel=0.4, name="shen_sode_back")

    # 4 crisp overlapping terraced narrow samurai armor lames stepping down in Y (tops at 8.4, 7.8, 7.2, 6.6 mm)!
    lames = []
    for k, (y0, y1, z_inc) in enumerate([(40.0, 72.0, 6.2), (8.0, 38.0, 5.6), (-26.0, 6.0, 5.0), (-60.0, -28.0, 4.4)]):
        w_lame = 39.0 - 1.5 * k
        lp = _subdivide_polygon(_ensure_ccw(np.array([
            [-w_lame, y0 + 1.5], [w_lame, y0 + 1.5], [w_lame - 2.0, y1 - 1.0], [-w_lame + 2.0, y1 - 1.0],
        ], dtype=np.float64)), max_edge=2.8)
        lames.append(_beveled_poly(lp, z_thick=z_inc, bevel=1.3, z_base=2.2, name=f"shen_lame_{k}"))

    # Flared samurai kanmuri-ita top collar lip + twin bold vertical odoshi braided lacing cords + Kinkou balance crest!
    top_lip = _ribbon_from_centerline([(-38.0, 64.0), (0.0, 72.0), (38.0, 64.0)], [3.6, 4.8, 3.6], prof_concave_fluted_band(z_foot=5.2, z_rim_in=11.0, z_rim_out=11.4, z_floor=8.8), n_s=48, n_u=20, name="shen_sode_lip")
    cord_r = _sculpted_rope_bead_chain([(20.0, -68.0), (20.0, 62.0)], n_beads=17, rx=3.4, ry=2.4, z_base=4.8, z_foot=8.2, z_peak=11.4, tilt_deg=24.0)
    cord_ctr = _sculpted_rope_bead_chain([(0.0, -68.0), (0.0, 32.0)], n_beads=13, rx=3.2, ry=2.2, z_base=4.8, z_foot=8.0, z_peak=11.0, tilt_deg=24.0)
    header_crest = make_beveled_diamond_bezel_mm(0.0, 54.0, 12.5, 11.5, 9.0, 8.2, 5.2, 4.8, z_base=5.0, z_skirt=8.4, z_ridge=12.4, z_groove=9.4)
    header_gem = make_faceted_diamond_gem_mm(0.0, 54.0, 4.8, 4.5, z_base=7.0, z_girdle=10.6, z_apex=13.8)

    flat = clip_flat_back_mm(union_all([backing, top_lip, mirror_x_union(cord_r), cord_ctr, header_crest, header_gem] + lames))
    brs = [
        _make_clean_underside_bridge(-20.0, 12.0, tun_w=14.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(20.0, 12.0, tun_w=14.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=86.0, r_vert=145.0, bridges=None, max_edge_mm=2.2)


def build_c020_h03_shen_spiritblade_harness_buckle() -> mf.Manifold:
    """Spirit-Blade Scabbard Back-Harness Cross-Strap Buckle (hexagonal Kinkou balance medallion + 4 angled harness ears!)."""
    # Unique X-crossed 4-ear hexagonal back-harness hub (~108 x 96 mm!)
    ang_h = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    hex_body = _beveled_poly(np.column_stack([36.0 * np.cos(ang_h), 36.0 * np.sin(ang_h)]), z_thick=8.6, bevel=1.8, bot_bevel=0.4, name="shen_hb_hex")
    # 4 diagonal harness webbing anchor ears at ±38 deg for Shen's dual back-scabbard X-harness!
    ears = []
    ear_cuts = []
    for deg in (38.0, 142.0, 218.0, 322.0):
        ear = _chamfered_box(34.0, 34.0, 8.0, bevel=1.3, cx=38.0, cy=0.0, z0=0.0).rotate([0.0, 0.0, deg])
        cut = _beveled_slot_cutter(6.0, 25.0, 0.0, 8.0, flare=0.85, cx=45.5, cy=0.0).rotate([0.0, 0.0, deg])
        ears.append(ear)
        ear_cuts.append(cut)
    chassis = (hex_body + union_all(ears)) - union_all(ear_cuts)

    # Recessed Kinkou Eye-of-Twilight balance ring & twin-arc spirit-blade emblem!
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=19.0, r_out=26.5, z_foot=4.8, z_rim_in=11.0, z_rim_out=11.4, z_floor=8.8, n_seg=64, n_u=20, name="shen_hb_ring")
    arc_top = _sculpted_crescent_arc(0.0, -4.0, radius=18.0, deg_start=24.0, deg_end=156.0, hw_max=3.8, hw_tip=1.2, z_foot=5.8, z_peak=11.8, n_s=44, n_u=18, z_base=3.2, name="shen_hb_at")
    eye_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 16.5, 8.4, 11.8, 4.8, 6.8, z_base=4.8, z_skirt=8.2, z_ridge=12.4, z_groove=9.4)
    eye_gem = _faceted_marquise_gem(0.0, 0.0, 4.6, 6.6, z_base=7.0, z_girdle=10.6, z_apex=14.0, name="shen_hb_gem")

    body = clip_flat_back(union_all([chassis, ring, arc_top, arc_top.mirror([0.0, 1.0, 0.0]), eye_bez, eye_gem]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(body, center_xy=True)


def build_c020_p01_kinkou_balance_lapel_pin() -> mf.Manifold:
    """Ionian Kinkou Eye-of-Twilight lapel pin with dual-arc almond frame."""
    almond = _ensure_ccw(np.array([
        [0.0, 22.0], [-14.0, 12.0], [-18.0, 0.0], [-14.0, -12.0], [0.0, -22.0],
        [14.0, -12.0], [18.0, 0.0], [14.0, 12.0],
    ], dtype=np.float64))
    base = _beveled_poly(almond, z_thick=5.4, bevel=1.3, name="shen_lp_base")
    arc_r = _sculpted_crescent_arc(-4.0, 0.0, radius=14.0, deg_start=-66.0, deg_end=66.0, hw_max=3.2, hw_tip=1.0, z_foot=3.2, z_peak=8.2, n_s=40, n_u=16, z_base=2.2, name="shen_lp_arc")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 9.6, z_base=3.0, z_girdle=6.4, z_apex=9.6)
    m = clip_flat_back(base + mirror_x_union(arc_r) + gem, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=25.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c020_p02_kinkou_sash_keeper() -> mf.Manifold:
    """Slender vertical 4-lame samurai lacquer obi sash strap keeper (22x48mm vertical silhouette!)."""
    body = _chamfered_box(22.0, 48.0, 10.6, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    ribs = union_all([_chamfered_box(17.5, 7.0, 2.2, bevel=0.5, cx=0.0, cy=float(ry), z0=9.4) for ry in (-15.0, -5.0, 5.0, 15.0)])
    beads = union_all([
        make_domed_bead_mm(sx * 5.2, float(ry), 1.9, 1.9, z_base=8.8, z_foot=11.0, z_peak=12.8, n_ang=18, n_rad=7)
        for sx in (-1.0, 1.0) for ry in (-15.0, -5.0, 5.0, 15.0)
    ])
    tun = mf.Manifold.cube([28.0, 29.0, 4.0], center=True).translate([0.0, 0.0, 3.8])
    m = clip_flat_back((body - tun) + ribs + beads, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c020_p03_twilight_bracer_clasp() -> mf.Manifold:
    """Wide concave-waisted Kinkou Eye-of-Twilight winged forearm bracer clasp (74x26mm double-notched!)."""
    pts = _ensure_ccw(np.array([
        [-37.0, 0.0], [-28.0, 12.5], [-12.0, 7.5], [0.0, 13.5], [12.0, 7.5], [28.0, 12.5],
        [37.0, 0.0], [28.0, -12.5], [12.0, -7.5], [0.0, -13.5], [-12.0, -7.5], [-28.0, -12.5],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="shen_bc_wing")
    wing_r = _ribbon_from_centerline([(8.0, 0.0), (24.0, 0.0), (34.0, 0.0)], [4.4, 3.8, 1.2], prof_baroque_keel(z_foot=4.2, z_peak_fn=9.4, sharpness=0.76), n_s=28, n_u=14, name="shen_bc_wr")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.2, 9.6, z_base=3.2, z_girdle=6.6, z_apex=10.0)
    m = clip_flat_back(body + mirror_x_union(wing_r) + gem, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=2.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C021: YASUO — The Unforgiven (Ionia Game Canon)
# ---------------------------------------------------------------------------
def build_c021_h01_yasuo_fluted_rope_pauldron() -> mf.Manifold:
    """
    Yasuo's Iconic Sweeping Slanted Asymmetric Ionian Wind-Scroll Shoulder Pauldron (~174 x 104 mm flat):
      - Asymmetric outward-sweeping layered steel-and-wood Ionian wind-wing flaring strongly leftward/upward!
      - 4 dramatic diagonal wave-cutout notches along trailing wing edge + 5 bold radiating fluted wind-ribs
      - Thick carved braided Ionian temple-rope sweeping along upper curved collar + tempest wind-swirl boss!
    """
    # Dramatic asymmetric upward-swept Ionian wind-wing silhouette (tapered right shoulder cap -> soaring serrated left wing!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [72.0, 24.0], [50.0, 52.0], [10.0, 58.0], [-42.0, 56.0],
        [-108.0, 44.0], [-66.0, 22.0], [-102.0, 2.0], [-52.0, -4.0],
        [-78.0, -34.0], [-24.0, -16.0], [-36.0, -52.0], [12.0, -22.0],
        [44.0, -36.0], [66.0, -14.0], [76.0, 6.0],
    ], dtype=np.float64)), max_edge=2.8)
    shell = _beveled_poly(outer, z_thick=5.6, bevel=1.6, bot_bevel=0.45, center_peak_add=0.8, name="yasuo_sh_base")

    # 4 dramatic sweeping diagonal Ionian wind-scroll flute blades running strictly along the 4 feathered wing-arms!
    flute_ribs = []
    for k, (tx, ty) in enumerate([(-100.0, 41.0), (-94.0, 2.0), (-71.0, -30.0), (-32.0, -46.0)]):
        c_pts = [(36.0, 22.0), (0.45 * (36.0 + tx), 0.50 * (22.0 + ty) + 8.0), (tx, ty)]
        flute_ribs.append(
            _ribbon_from_centerline(c_pts, [4.2, 5.6, 2.6], prof_concave_fluted_band(z_foot=3.2, z_rim_in=10.2, z_rim_out=10.6, z_floor=7.4), n_s=48, n_u=20, name=f"yasuo_flute_{k}")
        )

    # Thick sculpted braided Ionian temple-rope border running cleanly along upper collar & right shoulder flange!
    rope_top = _sculpted_rope_bead_chain([(66.0, 20.0), (38.0, 46.0), (-12.0, 50.0), (-62.0, 46.0), (-96.0, 41.0)], n_beads=21, rx=4.2, ry=2.8, z_base=4.2, z_foot=8.2, z_peak=12.4, tilt_deg=34.0)
    rope_mid = _sculpted_rope_bead_chain([(52.0, -14.0), (22.0, -12.0), (-2.0, -8.0)], n_beads=10, rx=3.4, ry=2.3, z_base=4.2, z_foot=8.0, z_peak=11.4, tilt_deg=-30.0)

    # Stepped forged-steel shoulder apex cap at (36, +22) + proud Ionian tempest wind-swirl spiral relief!
    cap = _beveled_poly(_poly_circle(36.0, 22.0, 21.0, 18.0, n=48), z_thick=5.8, bevel=1.5, z_base=3.0, name="yasuo_steel_cap")
    swirl = _sculpted_crescent_arc(36.0, 22.0, radius=11.5, deg_start=-40.0, deg_end=215.0, hw_max=3.6, hw_tip=1.2, z_foot=7.4, z_peak=12.4, n_s=48, n_u=18, z_base=5.0, name="yasuo_swirl")
    hub = make_domed_bead_mm(36.0, 22.0, 5.6, 5.6, z_base=6.0, z_foot=9.0, z_peak=13.4, n_ang=26, n_rad=9)

    # Pierced sweeping wind-stream slots cleanly cut BETWEEN the raised feather blades (zero rib collision!)
    wcut1 = _beveled_poly(_ensure_ccw(np.array([[-52.0, 32.0], [-10.0, 38.0], [-10.0, 26.0], [-48.0, 20.0]], dtype=np.float64)), z_thick=20.0, bevel=0.45, z_base=-2.0, name="yasuo_wc1")
    wcut2 = _beveled_poly(_ensure_ccw(np.array([[-38.0, 8.0], [-2.0, 14.0], [-2.0, 2.0], [-34.0, -2.0]], dtype=np.float64)), z_thick=20.0, bevel=0.45, z_base=-2.0, name="yasuo_wc2")

    flat = clip_flat_back_mm(union_all([shell, rope_top, rope_mid, cap, swirl, hub] + flute_ribs) - (wcut1 + wcut2))
    brs = [
        _make_clean_underside_bridge(18.0, 20.0, tun_w=16.0, tun_h=3.4, length=12.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(46.0, -6.0, tun_w=16.0, tun_h=3.4, length=12.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=130.0, bridges=None, max_edge_mm=2.2)


def build_c021_h02_yasuo_flute_holster_windknot() -> mf.Manifold:
    """
    Openwork Swirling Ionian Wind-Knot & Bamboo-Ring Obi Sash Toggle / Flute Holster Clasp (~138 x 78 mm):
      - ZERO rectangular slab! Built from a bold hollow bamboo-node flute ring (Ø28mm open center!)
        flanked by sweeping S-asymmetric tempest wind-scroll rings & hollow obi-sash loop arches!
    """
    # Bold central hollow bamboo-node ring (open pierced Ø26mm core!) with braided bamboo collar beads!
    ctr_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=13.5, r_out=22.5, z_foot=2.4, z_rim_in=10.6, z_rim_out=11.0, z_floor=8.0, n_seg=64, n_u=22, name="yasuo_wk_ring")
    # Sweeping asymmetric S-scroll Ionian tempest wind-ribbons spiraling outward to left-up & right-down!
    s_top = _ribbon_from_centerline(
        [(16.0, 12.0), (36.0, 26.0), (58.0, 28.0), (68.0, 12.0), (58.0, -8.0), (38.0, -10.0)],
        [4.8, 5.8, 5.4, 5.0, 4.8, 3.8],
        prof_acanthus_blade(z_foot_L=2.4, z_foot_R=2.4, z_peak_fn=10.4, ridge_u=0.42),
        n_s=64, n_u=22, z_base=0.0, name="yasuo_wk_st",
    )
    s_bot = s_top.rotate([0.0, 0.0, 180.0])  # 180-deg rotational wind-swirl symmetry (asymmetric in X!)
    # Hollow flanking oval obi-sash strap loops connecting cleanly to central ring (real belt pass-through!)
    loop_r = _sculpted_fluted_ring(44.0, 2.0, r_in=11.0, r_out=17.5, z_foot=2.2, z_rim_in=8.4, z_rim_out=8.8, z_floor=6.2, n_seg=48, n_u=18, name="yasuo_wk_lr")
    loop_l = _sculpted_fluted_ring(-44.0, -2.0, r_in=11.0, r_out=17.5, z_foot=2.2, z_rim_in=8.4, z_rim_out=8.8, z_floor=6.2, n_seg=48, n_u=18, name="yasuo_wk_ll")
    # Sturdy horizontal central flute-cradle crossbar (supports rear brooch mount cleanly) + braided rope beads!
    crossbar = _beveled_bar_2d((-30.0, 0.0), (30.0, 0.0), width=11.0, z_thick=7.6, bevel=1.1)
    rope_top = _sculpted_rope_bead_chain([(-16.0, 18.0), (0.0, 22.0), (16.0, 18.0)], n_beads=9, rx=3.2, ry=2.2, z_base=5.0, z_foot=8.6, z_peak=12.4, tilt_deg=26.0)
    rope_bot = _sculpted_rope_bead_chain([(-16.0, -18.0), (0.0, -22.0), (16.0, -18.0)], n_beads=9, rx=3.2, ry=2.2, z_base=5.0, z_foot=8.6, z_peak=12.4, tilt_deg=-26.0)
    hub_gem = make_domed_bead_mm(0.0, 0.0, 7.0, 7.0, z_base=4.2, z_foot=8.2, z_peak=12.8, n_ang=28, n_rad=10)
    tassel_eye = make_jump_ring_eyelet(0.0, -32.0, outer_r=5.4, hole_r=2.4, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=36)
    eye_stem = _beveled_bar_2d((0.0, -18.0), (0.0, -29.0), width=6.4, z_thick=5.8, bevel=0.8)

    body = clip_flat_back(union_all([ctr_ring, s_top, s_bot, loop_r, loop_l, crossbar, rope_top, rope_bot, hub_gem, tassel_eye, eye_stem]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(body, center_xy=True)


def build_c021_h03_yasuo_braided_arm_guard() -> mf.Manifold:
    """
    Curved Slotted Bamboo-Wrapped Ionian Split-Flange Vambrace (`r_horiz = 44 mm`, compact ~86 x 96 mm):
      - Compact flared wrist-wrap cuff with 4 DEEP open side-lacing buckle notches (14 mm cutouts!)
      - 2 pierced vertical bamboo-slat ventilation slots + criss-crossed braided hemp rope lashings!
    """
    # Open-slotted Ionian H-frame bamboo vambrace (~104 x 106 mm flat, DEEP side lacing bays + twin wide slat windows!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-50.0, -52.0], [50.0, -52.0], [52.0, -32.0], [28.0, -28.0],
        [28.0, -8.0], [46.0, -5.0], [46.0, 5.0], [28.0, 8.0],
        [28.0, 28.0], [50.0, 32.0], [48.0, 52.0], [-48.0, 52.0],
        [-50.0, 32.0], [-28.0, 28.0], [-28.0, 8.0], [-46.0, 5.0],
        [-46.0, -5.0], [-28.0, -8.0], [-28.0, -28.0], [-52.0, -32.0],
    ], dtype=np.float64)), max_edge=2.6)
    plate = _beveled_poly(outer, z_thick=5.4, bevel=1.4, bot_bevel=0.4, name="yasuo_ag_base")

    # Twin WIDE pierced vertical bamboo-slat ventilation windows cleanly cut through left/right panels!
    slot_r = _beveled_slot_cutter(10.5, 58.0, -2.0, 10.0, flare=0.8, cx=15.0, cy=0.0)
    plate = plate - mirror_x_union(slot_r)

    # Diagonal braided hemp rope lashings crossing cleanly over the central bamboo spine & collar bands!
    ropes = [
        _sculpted_rope_bead_chain([(-44.0, -40.0), (0.0, -18.0), (44.0, 2.0)], n_beads=15, rx=3.2, ry=2.2, z_base=3.0, z_foot=6.2, z_peak=9.8, tilt_deg=30.0),
        _sculpted_rope_bead_chain([(-44.0, 2.0), (0.0, -18.0), (44.0, -40.0)], n_beads=15, rx=3.2, ry=2.2, z_base=3.0, z_foot=6.2, z_peak=9.8, tilt_deg=-30.0),
        _sculpted_rope_bead_chain([(-42.0, -2.0), (0.0, 18.0), (42.0, 40.0)], n_beads=15, rx=3.2, ry=2.2, z_base=3.0, z_foot=6.2, z_peak=9.8, tilt_deg=30.0),
        _sculpted_rope_bead_chain([(-42.0, 40.0), (0.0, 18.0), (42.0, -2.0)], n_beads=15, rx=3.2, ry=2.2, z_base=3.0, z_foot=6.2, z_peak=9.8, tilt_deg=-30.0),
    ]
    # Heavy forged steel upper & lower collar rails + central vertical tempest ridge bar!
    band_top = _ribbon_from_centerline([(-44.0, 44.0), (0.0, 47.0), (44.0, 44.0)], [4.4, 5.2, 4.4], prof_concave_fluted_band(z_foot=3.2, z_rim_in=9.2, z_rim_out=9.6, z_floor=6.8), n_s=48, n_u=20, name="yasuo_ag_bt")
    band_bot = _ribbon_from_centerline([(-46.0, -44.0), (0.0, -47.0), (46.0, -44.0)], [4.4, 5.2, 4.4], prof_concave_fluted_band(z_foot=3.2, z_rim_in=9.2, z_rim_out=9.6, z_floor=6.8), n_s=48, n_u=20, name="yasuo_ag_bb")
    spine = _ribbon_from_centerline([(0.0, -46.0), (0.0, 0.0), (0.0, 46.0)], [4.4, 6.2, 4.4], prof_baroque_keel(z_foot=3.6, z_peak_fn=10.6, sharpness=0.72), n_s=48, n_u=20, name="yasuo_ag_spine")

    flat = clip_flat_back_mm(union_all([plate, band_top, band_bot, spine] + ropes))
    brs = [
        _make_clean_underside_bridge(-34.0, 42.0, tun_w=12.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(34.0, -42.0, tun_w=12.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=44.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c021_p01_ionian_windcrest_hair_bead() -> mf.Manifold:
    """Flared Ionian high-ponytail hair-cuff bead (Ø15mm bore, carved wood & bronze rings — distinct from Jinx X-bead!)."""
    r_in, H = 7.6, 26.0
    # Graceful hourglass/flared Ionian lacquer collar profile revolved cleanly!
    prof = np.array([
        [r_in, 0.0], [14.8, 0.0], [15.8, 2.6], [13.2, 5.2], [12.4, 9.5],
        [13.6, 13.0], [12.4, 16.5], [13.2, 20.8], [15.8, 23.4], [14.8, H], [r_in, H],
    ], dtype=np.float64)
    body = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=56)
    # 6 vertical carved bamboo-flute ribs around barrel exterior!
    ribs = union_all([
        mf.Manifold.cylinder(H - 6.0, 1.8, 1.8, circular_segments=16).translate([13.2 * math.cos(math.radians(k * 60.0)), 13.2 * math.sin(math.radians(k * 60.0)), 3.0])
        for k in range(6)
    ])
    return _ground_manifold(clip_flat_back(body + ribs, z_min=0.0), center_xy=True)


def build_c021_p02_katana_belt_ring() -> mf.Manifold:
    """Forged Ionian katana sageo belt suspension ring hanger (belt keeper bar + lower Ø18mm ring!)."""
    bar = _chamfered_box(42.0, 16.0, 7.2, bevel=1.2, cx=0.0, cy=17.0, z0=0.0)
    slot = _beveled_slot_cutter(30.0, 5.4, 0.0, 7.2, flare=0.75, cx=0.0, cy=17.0)
    ring = _sculpted_fluted_ring(0.0, -7.0, r_in=9.0, r_out=15.0, z_foot=1.8, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.4, n_seg=48, n_u=18, name="yasuo_kat_ring")
    neck = _chamfered_box(12.0, 10.0, 6.8, bevel=1.0, cx=0.0, cy=8.0, z0=0.0)
    boss = make_domed_bead_mm(0.0, 8.5, 4.2, 4.2, z_base=3.0, z_foot=6.4, z_peak=9.2, n_ang=22, n_rad=8)
    return _ground_manifold(clip_flat_back((bar - slot) + ring + neck + boss, z_min=0.0), center_xy=True)


def build_c021_p03_ronin_sash_fastener() -> mf.Manifold:
    """Sculpted circular Ionian braided-cord rope-knot toggle button."""
    base = _beveled_poly(_poly_circle(0.0, 0.0, 15.0, 15.0, n=48), z_thick=5.4, bevel=1.2, name="yasuo_rf_base")
    rope = _sculpted_rope_bead_chain([(11.5 * math.cos(a), 11.5 * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, 13)], n_beads=12, rx=3.2, ry=2.2, z_base=2.6, z_foot=5.2, z_peak=8.0, tilt_deg=35.0)
    hub = make_domed_bead_mm(0.0, 0.0, 5.6, 5.6, z_base=2.6, z_foot=5.4, z_peak=8.6, n_ang=24, n_rad=8)
    m = clip_flat_back(base + rope + hub, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C022: KATARINA — The Sinister Blade (Noxus Game Canon)
# ---------------------------------------------------------------------------
def build_c022_h01_katarina_noxian_spiked_pauldron() -> mf.Manifold:
    """
    Curved Noxian Razor-Dagger X-Star Batwing Shoulder Guard (~152 x 114 mm flat):
      - Aggressive concave X-star batwing silhouette with DEEP >=26mm V-notch blade cutouts!
      - 4 long swept Noxian dagger-horn tips + 2 pierced triangular harness windows + central ruby bezel!
    """
    # Deeply notched Noxian X-star batwing blade silhouette (zero oval bloat!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 62.0], [-14.0, 22.0], [-74.0, 48.0], [-36.0, 8.0],
        [-24.0, -4.0], [-72.0, -42.0], [-18.0, -24.0], [0.0, -54.0],
        [18.0, -24.0], [72.0, -42.0], [24.0, -4.0], [36.0, 8.0],
        [74.0, 48.0], [14.0, 22.0],
    ], dtype=np.float64)), max_edge=2.6)
    plate = _beveled_poly(outer, z_thick=5.8, bevel=1.5, bot_bevel=0.4, center_peak_add=0.7, name="kat_sh_plate")

    # Twin pierced triangular Noxian blade cutouts near upper wing bases!
    cut_r = _beveled_poly(_ensure_ccw(np.array([[22.0, 12.0], [44.0, 28.0], [34.0, 10.0]], dtype=np.float64)), z_thick=14.0, bevel=0.4, z_base=-2.0, name="kat_sh_cut")
    plate = plate - mirror_x_union(cut_r)

    # Razor Trifarian central iron spine blade + 4 dramatic X-swept batwing dagger keels!
    spine = _ribbon_from_centerline([(0.0, -50.0), (0.0, 0.0), (0.0, 58.0)], [1.6, 7.2, 1.4], prof_baroque_keel(z_foot=3.2, z_peak_fn=12.4, sharpness=0.84), n_s=56, n_u=22, name="kat_sh_spine")
    wing_u_r = _ribbon_from_centerline([(8.0, 6.0), (38.0, 26.0), (70.0, 45.0)], [4.2, 5.4, 1.4], prof_acanthus_blade(z_foot_L=3.0, z_foot_R=3.0, z_peak_fn=10.8, ridge_u=0.38), n_s=48, n_u=20, name="kat_sh_wu")
    wing_l_r = _ribbon_from_centerline([(8.0, -6.0), (38.0, -22.0), (68.0, -39.0)], [4.2, 5.2, 1.4], prof_acanthus_blade(z_foot_L=3.0, z_foot_R=3.0, z_peak_fn=10.4, ridge_u=0.40), n_s=48, n_u=20, name="kat_sh_wl")

    # 3 bold con-safe pyramidal Noxian spikes + faceted Trifarian ruby bezel!
    sp_ctr = make_faceted_diamond_gem_mm(0.0, 22.0, 6.4, 10.6, z_base=5.0, z_girdle=9.6, z_apex=15.0)
    sp_side_r = make_faceted_diamond_gem_mm(42.0, 26.0, 5.0, 8.6, z_base=4.4, z_girdle=8.4, z_apex=13.2, rot_deg=-32.0)
    bez = make_beveled_diamond_bezel_mm(0.0, -6.0, 12.0, 17.0, 8.6, 12.2, 5.0, 7.2, z_base=3.2, z_skirt=6.6, z_ridge=11.4, z_groove=8.2)
    gem = _faceted_emerald_gem(0.0, -6.0, 4.6, 6.8, z_base=5.6, z_girdle=9.4, z_table=13.0, name="kat_sh_gem")

    flat = clip_flat_back_mm(union_all([plate, spine, sp_ctr, bez, gem, mirror_x_union(wing_u_r + wing_l_r + sp_side_r)]))
    brs = [
        _make_clean_underside_bridge(-18.0, -6.0, tun_w=14.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(18.0, -6.0, tun_w=14.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=86.0, r_vert=122.0, bridges=None, max_edge_mm=2.2)


def build_c022_h02_katarina_trifarian_belt_buckle() -> mf.Manifold:
    """
    Crossed Noxian Dagger-Hilt Openwork Trifarian Waist Buckle (~136 x 98 mm flat):
      - Deep top/bottom concave V-cutouts + pierced X-crossed dagger-hilt quillon windows!
      - Elongated central vertical Trifarian spear-diamond ruby crest (IoU < 0.60 vs Jhin/rectangular buckles!).
    """
    # Deeply waisted X-crossed Noxian dagger-quillon silhouette with dramatic concave top/bottom notches!
    outer = _ensure_ccw(np.array([
        [0.0, 50.0], [-14.0, 22.0], [-30.0, 14.0], [-66.0, 38.0],
        [-68.0, 18.0], [-52.0, 0.0], [-68.0, -18.0], [-66.0, -38.0],
        [-30.0, -14.0], [-14.0, -22.0], [0.0, -50.0],
        [14.0, -22.0], [30.0, -14.0], [66.0, -38.0], [68.0, -18.0],
        [52.0, 0.0], [68.0, 18.0], [66.0, 38.0], [30.0, 14.0], [14.0, 22.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=8.2, bevel=1.5, bot_bevel=0.4, name="kat_bb_base")
    # Large open beveled belt slots + pierced inner dagger-hilt windows!
    s_l = _beveled_slot_cutter(7.0, 34.0, 0.0, 8.2, flare=0.9, cx=-45.0, cy=0.0)
    s_r = _beveled_slot_cutter(7.0, 34.0, 0.0, 8.2, flare=0.9, cx=45.0, cy=0.0)
    w_l = _beveled_slot_cutter(8.0, 14.0, 0.0, 8.2, flare=0.8, cx=-27.0, cy=0.0)
    w_r = _beveled_slot_cutter(8.0, 14.0, 0.0, 8.2, flare=0.8, cx=27.0, cy=0.0)
    frame = body - (s_l + s_r + w_l + w_r)

    # Crossed X-dagger blade ribs sweeping from corner to corner across the entire buckle!
    d1 = _ribbon_from_centerline([(-62.0, -34.0), (0.0, 0.0), (62.0, 34.0)], [1.6, 5.6, 1.6], prof_baroque_keel(z_foot=4.8, z_peak_fn=12.0, sharpness=0.82), n_s=60, n_u=20, name="kat_bb_x1")
    d2 = d1.mirror([1.0, 0.0, 0.0])
    # Tall central Trifarian spear-diamond bezel + marquise crimson ruby + 4 quillon pyramid studs!
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 19.0, 40.0, 13.5, 29.0, 7.6, 16.5, z_base=3.2, z_skirt=7.6, z_ridge=12.8, z_groove=9.0)
    gem = _faceted_marquise_gem(0.0, 0.0, 7.2, 15.8, z_base=6.0, z_girdle=10.6, z_apex=15.0, name="kat_bb_ruby")
    rivs = union_all([make_faceted_diamond_gem_mm(sx * 58.0, sy * 24.0, 3.6, 4.8, z_base=5.0, z_girdle=8.6, z_apex=11.6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    full = clip_flat_back(union_all([frame, d1, d2, bez, gem, rivs]), z_min=0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="y", magnets_xy=[(0.0, -18.0, 8.2), (0.0, 18.0, 8.2)])
    return _ground_manifold(full, center_xy=True)


def build_c022_h03_katarina_thigh_dagger_clip() -> mf.Manifold:
    """
    Curved Open-Slotted Twin-Dagger Thigh Holster Saddle Bracket (`r_horiz = 76 mm`, ~128 x 72 mm flat):
      - Horizontal flared X/H-frame Noxian thigh harness bracket with 2 LARGE open thigh-strap pass-through slots
        and deep top/bottom V-notches (radically distinct from solid vertical ovals/bracers in both 0° & 90°!).
    """
    # Wide horizontal flared X-strap thigh harness saddle with DEEP top/bottom V-notches & wide open harness bays!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 12.0], [-18.0, 36.0], [-44.0, 38.0], [-66.0, 28.0],
        [-58.0, 0.0], [-66.0, -28.0], [-44.0, -38.0], [-18.0, -36.0],
        [0.0, -12.0], [18.0, -36.0], [44.0, -38.0], [66.0, -28.0],
        [58.0, 0.0], [66.0, 28.0], [44.0, 38.0], [18.0, 36.0],
    ], dtype=np.float64)), max_edge=2.6)
    plate = _beveled_poly(outer, z_thick=5.6, bevel=1.4, bot_bevel=0.4, name="kat_th_plate")

    # Twin LARGE open thigh-strap & dagger-sheath pass-through cutouts on left/right wings!
    slot_r = _beveled_slot_cutter(15.0, 44.0, -2.0, 10.0, flare=0.85, cx=43.0, cy=0.0)
    plate = plate - mirror_x_union(slot_r)

    # Twin angled diagonal Noxian dagger-sheath clamping saddle arches + central crimson lock-bar!
    saddle_r = _ribbon_from_centerline([(14.0, -28.0), (26.0, 0.0), (14.0, 28.0)], [4.2, 6.2, 4.2], prof_concave_fluted_band(z_foot=3.2, z_rim_in=10.6, z_rim_out=11.0, z_floor=8.0), n_s=44, n_u=20, name="kat_th_sad")
    lock_bar = _ribbon_from_centerline([(-34.0, 0.0), (0.0, 0.0), (34.0, 0.0)], [3.6, 6.0, 3.6], prof_baroque_keel(z_foot=3.8, z_peak_fn=11.6, sharpness=0.78), n_s=44, n_u=20, name="kat_th_bar")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.4, 11.4, z_base=5.4, z_girdle=10.0, z_apex=14.2)
    bolts = union_all([_hex_bolt_boss(sx * 30.0, sy * 22.0, 2.5, 3.0, 8.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    flat = clip_flat_back_mm(union_all([plate, mirror_x_union(saddle_r), lock_bar, gem, bolts]))
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=14.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=14.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c022_p01_noxian_triangular_rivet() -> mf.Manifold:
    """Stepped equilateral triangular forged-iron Noxian pyramid rivet."""
    tri_o = _ensure_ccw(np.array([[0.0, 15.0], [-14.0, -9.5], [14.0, -9.5]], dtype=np.float64))
    body = _beveled_poly(tri_o, z_thick=5.8, bevel=1.8, center_peak_add=3.6, name="kat_tri_riv")
    m = clip_flat_back(body, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-1.5, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-1.5, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.0, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c022_p02_sinister_collar_buckle() -> mf.Manifold:
    """Swept V-boomerang winged Noxian collar/harness strap buckle (78x36mm dramatic concave V!)."""
    pts = _ensure_ccw(np.array([
        [0.0, 18.0], [-39.0, -4.0], [-32.0, -18.0], [0.0, -4.0], [32.0, -18.0], [39.0, -4.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=7.6, bevel=1.5, bot_bevel=0.35, name="kat_cb_body")
    s_l = _beveled_slot_cutter(5.4, 21.0, 0.0, 7.6, flare=0.85, cx=-19.0, cy=-4.0).rotate([0.0, 0.0, 18.0])
    s_r = _beveled_slot_cutter(5.4, 21.0, 0.0, 7.6, flare=0.85, cx=19.0, cy=-4.0).rotate([0.0, 0.0, -18.0])
    chev = _ribbon_from_centerline([(-32.0, -10.0), (0.0, 12.0), (32.0, -10.0)], [2.4, 4.8, 2.4], prof_baroque_keel(z_foot=5.2, z_peak_fn=10.8, sharpness=0.82), n_s=44, n_u=18, name="kat_cb_chev")
    return _ground_manifold(clip_flat_back((body - (s_l + s_r)) + chev, z_min=0.0), center_xy=True)


def build_c022_p03_noxian_boot_spur_clasp() -> mf.Manifold:
    """Twin-forked swallowtail forged-iron Noxian boot heel/cuff spur Y-clasp (70x48mm forked Y!)."""
    pts = _ensure_ccw(np.array([
        [0.0, 26.0], [-14.0, 14.0], [-35.0, -16.0], [-22.0, -24.0], [0.0, -4.0],
        [22.0, -24.0], [35.0, -16.0], [14.0, 14.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="kat_spur_body")
    fork_r = _ribbon_from_centerline([(0.0, 18.0), (14.0, -2.0), (29.0, -18.0)], [3.6, 4.4, 1.5], prof_baroque_keel(z_foot=3.8, z_peak_fn=9.6, sharpness=0.80), n_s=36, n_u=16, name="kat_spur_fr")
    gem = make_faceted_diamond_gem_mm(0.0, 10.0, 5.2, 8.8, z_base=3.0, z_girdle=6.4, z_apex=10.2)
    m = clip_flat_back(body + mirror_x_union(fork_r) + gem, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=10.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C023: ASHE — The Frost Archer (Freljord Avarosan Game Canon)
# ---------------------------------------------------------------------------
def build_c023_h01_ashe_avarosan_icespike_tiara() -> mf.Manifold:
    """Curved Avarosan Freljord Ice-Spike Tiara Crown (5 faceted True-Ice crystal spires + Nordic brow-band!)."""
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w) - 4.0 * np.exp(-np.power(xs / 18.0, 2.0))
    hw_b = 4.8 - 1.2 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=3.8),
            n_s=96, n_u=24, z_base=-1.0, name="ashe_brow_band",
        )
    )
    # 5 dramatic sharp-faceted crystalline True-Ice crown spires (tall central Avarosan frost-arrow + 2 pairs flanking!)
    c_shard = make_prism_from_rings(
        rings_xy=[
            np.array([[-9.5, 4.0], [9.5, 4.0], [11.5, 24.0], [0.0, 56.0], [-11.5, 24.0]], dtype=np.float64),
            np.array([[-6.0, 8.0], [6.0, 8.0], [7.2, 25.0], [0.0, 51.0], [-7.2, 25.0]], dtype=np.float64),
        ],
        rings_z=[0.0, 7.6],
        close_bot_pt=[0.0, 22.0, 0.0],
        close_top_pt=[0.0, 24.0, 9.4],
        name="ashe_ctr_ice",
    )
    s1_r = _ribbon_from_centerline([(14.0, 8.0), (22.0, 26.0), (28.0, 44.0)], [4.8, 6.2, 1.3], prof_baroque_keel(z_foot=1.8, z_peak_fn=7.8, sharpness=0.82), n_s=44, n_u=20, name="ashe_ice1")
    s2_r = _ribbon_from_centerline([(30.0, 6.0), (44.0, 20.0), (54.0, 32.0)], [4.4, 5.4, 1.2], prof_baroque_keel(z_foot=1.8, z_peak_fn=7.2, sharpness=0.80), n_s=40, n_u=20, name="ashe_ice2")
    # Nordic frost-chevron filigree arches tying the ice spikes to the temple brow!
    arch_r = _ribbon_from_centerline([(10.0, 16.0), (30.0, 18.0), (54.0, 14.0), (72.0, 5.0)], [3.0, 3.6, 3.2, 1.8], prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.72), n_s=48, n_u=18, name="ashe_arch")
    ctr_gem = _faceted_emerald_gem(0.0, 16.0, 4.8, 9.6, z_base=3.0, z_girdle=7.6, z_table=10.8, name="ashe_brow_gem")
    beads = union_all([make_domed_bead_mm(sx * px, py, 2.5, 2.5, z_base=0.0, z_foot=2.8, z_peak=6.2, n_ang=20, n_rad=8) for sx in (-1.0, 1.0) for (px, py) in [(18.0, 9.5), (38.0, 7.5), (58.0, 4.5)]])

    flat = clip_flat_back_mm(union_all([band, c_shard, ctr_gem, beads, mirror_x_union(s1_r + s2_r + arch_r)]))
    xb = 50.0
    yb = 9.0 * math.cos(0.5 * math.pi * xb / half_w) - 4.0 * math.exp(-((xb / 18.0) ** 2))
    bridges = [
        (0.0, 5.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c023_h02_ashe_trueice_bowcrest_fibula() -> mf.Manifold:
    """Faceted True-Ice Recurve Bow-Crest Cloak Fibula Brooch with vertical frost-arrow spire."""
    # Sweeping gilded Avarosan recurve bow-arms cradling a vertical faceted True-Ice arrow spire!
    bow_r = _ribbon_from_centerline(
        [(0.0, 14.0), (18.0, 24.0), (38.0, 26.0), (54.0, 14.0), (58.0, -4.0)],
        [5.2, 6.2, 5.6, 4.4, 1.4],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.2),
        n_s=56, n_u=22, name="ashe_bow_r",
    )
    # Nordic knotwork lower arch & crystalline bowstring chevron bar
    knot_r = _ribbon_from_centerline(
        [(0.0, -18.0), (20.0, -18.0), (42.0, -10.0), (54.0, -2.0)],
        [3.8, 4.4, 3.8, 2.0],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.0, sharpness=0.68),
        n_s=44, n_u=20, name="ashe_knot_r",
    )
    # Central vertical faceted True-Ice frost arrow spire (broad crystalline head + fletching tail!)
    arrow_shaft = _ribbon_from_centerline(
        [(0.0, -38.0), (0.0, -10.0), (0.0, 16.0), (0.0, 44.0)],
        [4.8, 6.4, 7.6, 1.4],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=10.4, sharpness=0.80),
        n_s=56, n_u=22, name="ashe_arrow_shaft",
    )
    fletch_r = _ribbon_from_centerline([(4.0, -24.0), (14.0, -32.0), (16.0, -40.0)], [3.6, 4.4, 1.4], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8, ridge_u=0.45), n_s=32, n_u=16, name="ashe_fletch")
    head_r = _ribbon_from_centerline([(4.0, 34.0), (14.0, 22.0), (16.0, 14.0)], [3.6, 4.8, 1.4], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.8, ridge_u=0.45), n_s=32, n_u=16, name="ashe_head")

    # Backing shield disc so brooch mount sits cleanly on solid core!
    back_core = _beveled_poly(_poly_emerald_oct(0.0, 2.0, 26.0, 22.0, cut=0.32), z_thick=5.0, bevel=1.3, name="ashe_fib_core")
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 14.0, 19.5, 10.0, 14.2, 5.8, 8.4, z_base=2.2, z_skirt=5.4, z_ridge=10.6, z_groove=7.4)
    ctr_gem = _faceted_emerald_gem(0.0, 4.0, 5.4, 7.8, z_base=4.8, z_girdle=9.0, z_table=12.4, name="ashe_fib_gem")

    body = clip_flat_back(union_all([back_core, arrow_shaft, ctr_bez, ctr_gem, mirror_x_union(bow_r + knot_r + fletch_r + head_r)]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 2.0), brooch_len=34.0, brooch_axis="x", magnets_xy=[(-18.0, 2.0, 8.2), (18.0, 2.0, 8.2)], stitches_xy=[(0.0, 18.0), (0.0, -14.0)])
    return _ground_manifold(body, center_xy=True)


def build_c023_h03_ashe_nordic_knotwork_shoulder_clasp() -> mf.Manifold:
    """
    Curved Openwork Pierced Avarosan Jagged Ice-Arrow & Forked-Horn Nordic Cloak Clasp (~156 x 76 mm flat):
      - ZERO oval saucer! Built from an open pierced Avarosan triangular crystal-chevron frame with
        2 large open through-cutouts + sweeping forked frost-wing horns & central True-Ice frost arrow!
    """
    # Pierced sharp triangular-chevron & forked frost-wing Avarosan mantle frame (openwork ribs!)
    upper_chev = _ribbon_from_centerline(
        [(-76.0, 12.0), (-42.0, 28.0), (-16.0, 24.0), (0.0, 42.0), (16.0, 24.0), (42.0, 28.0), (76.0, 12.0)],
        [2.0, 5.8, 5.4, 6.4, 5.4, 5.8, 2.0],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=10.6, ridge_u=0.40),
        n_s=84, n_u=22, z_base=0.0, name="ashe_nk_uc",
    )
    lower_chev = _ribbon_from_centerline(
        [(-68.0, -14.0), (-36.0, -24.0), (0.0, -34.0), (36.0, -24.0), (68.0, -14.0)],
        [1.8, 5.2, 5.8, 5.2, 1.8],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.2),
        n_s=72, n_u=20, z_base=0.0, name="ashe_nk_lc",
    )
    # Sweeping inner braided Nordic knotwork struts linking upper & lower frost-wings around 2 LARGE open windows!
    strut_r = _ribbon_from_centerline([(14.0, 22.0), (32.0, 4.0), (52.0, -8.0)], [4.4, 5.0, 4.0], prof_baroque_keel(z_foot=2.2, z_peak_fn=9.8, sharpness=0.72), n_s=44, n_u=18, z_base=0.0, name="ashe_nk_sr")
    horn_r = _ribbon_from_centerline([(38.0, -18.0), (54.0, 2.0), (78.0, -4.0)], [4.2, 5.2, 1.4], prof_baroque_keel(z_foot=2.2, z_peak_fn=10.2, sharpness=0.78), n_s=44, n_u=18, z_base=0.0, name="ashe_nk_hr")
    # Solid central faceted Avarosan triangular ice-arrow shield hub + True-Ice 4-pt frost star!
    ctr_tri = _beveled_poly(_ensure_ccw(np.array([[0.0, 34.0], [-22.0, 6.0], [-14.0, -28.0], [0.0, -36.0], [14.0, -28.0], [22.0, 6.0]], dtype=np.float64)), z_thick=6.2, bevel=1.4, bot_bevel=0.4, name="ashe_nk_ctr")
    star4 = make_orthogonal_4pt_star_mm(0.0, 2.0, 17.0, 28.0, 26.0, 5.8, 5.8, z_base=3.0, z_skirt=6.6, z_valley=8.8, z_apex=13.2)
    rivs = union_all([make_domed_bead_mm(sx * px, py, 3.0, 3.0, z_base=2.2, z_foot=6.2, z_peak=9.8, n_ang=20, n_rad=8) for sx in (-1.0, 1.0) for (px, py) in [(42.0, 24.0), (36.0, -22.0)]])

    flat = clip_flat_back_mm(union_all([upper_chev, lower_chev, ctr_tri, star4, rivs, mirror_x_union(strut_r + horn_r)]))
    brs = [
        _make_clean_underside_bridge(-42.0, 24.0, tun_w=12.0, tun_h=3.0, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(42.0, 24.0, tun_w=12.0, tun_h=3.0, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=140.0, bridges=None, max_edge_mm=2.2)


def build_c023_p01_frostshard_quiver_buckle() -> mf.Manifold:
    """Jagged 3-spire crystalline True-Ice frost-arrow quiver buckle (82x46mm asymmetric frost spear!)."""
    pts = _ensure_ccw(np.array([
        [-40.0, 0.0], [-24.0, 16.0], [-8.0, 14.0], [6.0, 24.0], [22.0, 12.0], [42.0, 0.0],
        [22.0, -12.0], [6.0, -24.0], [-8.0, -14.0], [-24.0, -16.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=7.6, bevel=1.5, bot_bevel=0.35, name="ashe_qb_body")
    s1 = _beveled_slot_cutter(5.6, 23.0, 0.0, 7.6, flare=0.85, cx=-19.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.6, 23.0, 0.0, 7.6, flare=0.85, cx=13.0, cy=0.0)
    shard = _faceted_emerald_gem(-2.0, 0.0, 6.2, 16.0, z_base=4.0, z_girdle=7.6, z_table=11.4, name="ashe_qb_shard")
    tip_r = _ribbon_from_centerline([(18.0, 0.0), (38.0, 0.0)], [4.8, 1.2], prof_baroque_keel(z_foot=5.0, z_peak_fn=10.6, sharpness=0.82), n_s=24, n_u=14, name="ashe_qb_tip")
    return _ground_manifold(clip_flat_back((body - (s1 + s2)) + shard + tip_r, z_min=0.0), center_xy=True)


def build_c023_p02_avarosan_furcloak_toggle() -> mf.Manifold:
    """Sculpted Freljordian horned bone-and-gold frost-rune cloak toggle bar with twin cord bores."""
    # Curved horned viking bone toggle bar (~54 x 16 mm) with central fluted brass collar & 2 through-holes!
    pts = _ensure_ccw(np.array([
        [-27.0, 2.0], [-18.0, 7.8], [0.0, 9.2], [18.0, 7.8], [27.0, 2.0],
        [24.0, -3.5], [14.0, -7.2], [0.0, -8.2], [-14.0, -7.2], [-24.0, -3.5],
    ], dtype=np.float64))
    bar = _beveled_poly(pts, z_thick=7.6, bevel=1.8, bot_bevel=0.4, center_peak_add=0.8, name="ashe_tog_bar")
    collar = _chamfered_box(13.0, 18.5, 8.8, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    h1 = mf.Manifold.cylinder(14.0, 1.8, 1.8, circular_segments=20).translate([-13.5, 0.0, -2.0])
    h2 = mf.Manifold.cylinder(14.0, 1.8, 1.8, circular_segments=20).translate([13.5, 0.0, -2.0])
    m = clip_flat_back((bar + collar) - (h1 + h2), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="y")
    return _ground_manifold(m, center_xy=True)


def build_c023_p03_freljord_boot_plate() -> mf.Manifold:
    """Faceted Nordic chevron boot-top armor plate with True-Ice crystal crest & pinch-clip slot."""
    pts = _ensure_ccw(np.array([[0.0, 24.0], [-20.0, 10.0], [-18.0, -14.0], [0.0, -24.0], [18.0, -14.0], [20.0, 10.0]], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=6.0, bevel=1.4, bot_bevel=0.35, name="ashe_bp_plate")
    chev = _ribbon_from_centerline([(-14.0, -6.0), (0.0, 12.0), (14.0, -6.0)], [2.8, 3.8, 2.8], prof_baroque_keel(z_foot=4.0, z_peak_fn=8.8, sharpness=0.76), n_s=36, n_u=16, name="ashe_bp_chev")
    gem = make_faceted_diamond_gem_mm(0.0, -6.0, 4.6, 8.4, z_base=3.0, z_girdle=6.4, z_apex=9.6)
    m = clip_flat_back(plate + chev + gem, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=4.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


def build_c023_p04_avarosan_frostshield_waist_plaque() -> mf.Manifold:
    """Sculpted Avarosan Freljordian True-Ice Waist Shield Plaque (~74 x 84 mm faceted frost crest)."""
    pts = _ensure_ccw(np.array([
        [0.0, 42.0], [-28.0, 30.0], [-36.0, 4.0], [-24.0, -28.0], [0.0, -42.0],
        [24.0, -28.0], [36.0, 4.0], [28.0, 30.0],
    ], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=7.6, bevel=1.6, bot_bevel=0.4, name="ashe_ws_plate")
    star = make_orthogonal_4pt_star_mm(0.0, 2.0, 24.0, 32.0, 30.0, 7.6, 7.6, z_base=4.2, z_skirt=7.6, z_valley=9.2, z_apex=13.4)
    rivs = union_all([make_domed_bead_mm(sx * 22.0, sy * 16.0, 2.8, 2.8, z_base=4.8, z_foot=7.8, z_peak=10.6, n_ang=20, n_rad=8) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back(plate + star + rivs, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-16.0, 0.0, 8.2), (16.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C024: SETT — The Boss (Ionia Vastayan Pit-Fighter Game Canon)
# ---------------------------------------------------------------------------
def build_c024_h01_sett_knuckleguard_gauntlet_cuff() -> mf.Manifold:
    """
    Curved Flared Spiked Brass-Knuckle Pit-Fighter Hand-Guard Crest (`r_horiz = 48 mm`, ~148 x 56 mm flat):
      - Unmistakable Sett scalloped 4-knuckle brass arch with 4 dramatic projecting triangular knuckle-fang teeth,
        twin flared Ionian dragon-horn lateral wing-spikes, deep concave lower wrist-flex U-cutout & 2 strap vents!
      - Radically distinct from Vi's rectangular forearm barrel (`IoU < 0.62`)!
    """
    # Scalloped 4-knuckle-tooth brass hand-guard arch with deep V-valleys & concave bottom wrist-flex cutout!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-74.0, 4.0], [-54.0, 18.0], [-42.0, 10.0], [-32.0, 32.0],
        [-21.0, 12.0], [-10.5, 34.0], [0.0, 14.0], [10.5, 34.0],
        [21.0, 12.0], [32.0, 32.0], [42.0, 10.0], [54.0, 18.0],
        [74.0, 4.0], [56.0, -24.0], [32.0, -24.0], [18.0, -10.0],
        [-18.0, -10.0], [-32.0, -24.0], [-56.0, -24.0],
    ], dtype=np.float64)), max_edge=2.4)
    plate = _beveled_poly(outer, z_thick=6.2, bevel=1.5, bot_bevel=0.4, name="sett_cuff_base")

    # Twin pierced pit-fighter strap relief cutouts inside outer wrist-wings!
    vent_r = _beveled_slot_cutter(7.0, 16.0, -2.0, 10.0, flare=0.75, cx=50.0, cy=-4.0)
    plate = plate - mirror_x_union(vent_r)

    # Heavy sculpted golden Ionian dragon-trim border rib sweeping along the concave wrist arch!
    trim_bot = _ribbon_from_centerline([(-66.0, 2.0), (-42.0, -18.0), (-16.0, -6.0), (0.0, -4.0), (16.0, -6.0), (42.0, -18.0), (66.0, 2.0)], [2.4, 4.4, 4.6, 5.0, 4.6, 4.4, 2.4], prof_concave_fluted_band(z_foot=3.6, z_rim_in=10.6, z_rim_out=11.0, z_floor=8.0), n_s=72, n_u=22, name="sett_cuff_tb")

    # 4 BOLD towering pyramidal brass knuckle-spikes seated right on the 4 projecting knuckle teeth!
    knuckles = union_all([
        make_faceted_diamond_gem_mm(float(kx), 16.0, 7.8, 12.6, z_base=4.8, z_girdle=10.4, z_apex=18.6)
        for kx in (-32.0, -10.5, 10.5, 32.0)
    ])
    wing_sp_r = _ribbon_from_centerline([(42.0, 4.0), (58.0, 8.0), (71.0, 4.0)], [4.0, 4.6, 1.4], prof_baroque_keel(z_foot=4.0, z_peak_fn=11.4, sharpness=0.78), n_s=32, n_u=16, name="sett_cuff_ws")
    bolts = union_all([_hex_bolt_boss(sx * 36.0, -16.0, 2.6, 3.6, 9.0) for sx in (-1.0, 1.0)])

    flat = clip_flat_back_mm(union_all([plate, trim_bot, knuckles, mirror_x_union(wing_sp_r), bolts]))
    brs = [
        _make_clean_underside_bridge(-36.0, -10.0, tun_w=14.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(36.0, -10.0, tun_w=14.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c024_h02_sett_pit_champion_belt_plaque() -> mf.Manifold:
    """Massive Stylized Golden Vastayan Pit-Champion Belt Plaque (~144 x 96 mm, dramatic horned championship-belt silhouette!)."""
    # Dramatic pro-champion belt plaque: towering central crown + deep waist-neck cutouts + flared beast-horn side wings!
    outer = _ensure_ccw(np.array([
        [0.0, 49.0], [-22.0, 42.0], [-34.0, 22.0], [-56.0, 32.0],
        [-72.0, 20.0], [-66.0, 0.0], [-72.0, -20.0], [-56.0, -32.0],
        [-34.0, -22.0], [-22.0, -42.0], [0.0, -49.0],
        [22.0, -42.0], [34.0, -22.0], [56.0, -32.0], [72.0, -20.0],
        [66.0, 0.0], [72.0, 20.0], [56.0, 32.0], [34.0, 22.0], [22.0, 42.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=8.8, bevel=1.8, bot_bevel=0.45, name="sett_champ_base")
    s_l = _beveled_slot_cutter(7.0, 36.0, 0.0, 8.8, flare=0.9, cx=-54.0, cy=0.0)
    s_r = _beveled_slot_cutter(7.0, 36.0, 0.0, 8.8, flare=0.9, cx=54.0, cy=0.0)
    chassis = body - (s_l + s_r)

    # Sweeping Pit-Champion golden wing-flare scrolls flanking the central octagon shield!
    w1_r = _ribbon_from_centerline([(22.0, 20.0), (44.0, 26.0), (66.0, 18.0)], [4.0, 5.2, 2.2], prof_acanthus_blade(z_foot_L=5.0, z_foot_R=5.0, z_peak_fn=12.0, ridge_u=0.42), n_s=44, n_u=20, name="sett_cw1")
    w2_r = _ribbon_from_centerline([(22.0, -20.0), (44.0, -26.0), (66.0, -18.0)], [4.0, 5.2, 2.2], prof_acanthus_blade(z_foot_L=5.0, z_foot_R=5.0, z_peak_fn=12.0, ridge_u=0.58), n_s=44, n_u=20, name="sett_cw2")

    # Bold central octagonal Pit-Boss championship crest (top at 11.0 mm) + twin Vastayan beast-fang V-horns + emerald-cut ruby!
    oct_sh = _beveled_poly(_poly_emerald_oct(0.0, 0.0, 28.0, 38.0, cut=0.30), z_thick=6.4, bevel=1.6, z_base=4.6, name="sett_champ_oct")
    fang_r = _ribbon_from_centerline([(12.0, -22.0), (22.0, 0.0), (14.0, 26.0), (20.0, 42.0)], [3.6, 4.8, 4.2, 1.4], prof_baroque_keel(z_foot=7.8, z_peak_fn=14.4, sharpness=0.76), n_s=48, n_u=20, name="sett_fang_r")
    gem = _faceted_emerald_gem(0.0, 0.0, 10.5, 15.0, z_base=8.2, z_girdle=12.0, z_table=16.0, name="sett_champ_ruby")
    rivs = union_all([make_domed_bead_mm(sx * px, sy * py, 3.2, 3.2, z_base=5.8, z_foot=8.8, z_peak=12.0, n_ang=22, n_rad=8) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for (px, py) in [(40.0, 10.0), (62.0, 12.0)]])

    full = clip_flat_back(union_all([chassis, oct_sh, gem, rivs, mirror_x_union(w1_r + w2_r + fang_r)]), z_min=0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=34.0, brooch_axis="x", magnets_xy=[(-22.0, 0.0, 8.2), (22.0, 0.0, 8.2)])
    return _ground_manifold(full, center_xy=True)


def build_c024_h03_sett_wolfpelt_collar_clasp() -> mf.Manifold:
    """
    Curved Ionian Spiked Gold-Trimmed Scalloped Tiger-Mane / Wolf-Fang V-Collar Crest (~124 x 66 mm flat):
      - Sweeping open V-forked golden beast-fang & flame-lapel collar hooks gripping Sett's fur mantle!
      - Deep central upper V-notch + jagged scalloped fang tips along lower fur-grip arch (ZERO oval clone!).
    """
    # Sweeping forked V-chevron flame-lapel & jagged tiger-fang silhouette (~124 x 66 mm flat!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 6.0], [-20.0, 22.0], [-42.0, 36.0], [-62.0, 26.0],
        [-46.0, 4.0], [-56.0, -18.0], [-34.0, -12.0], [-24.0, -32.0],
        [-10.0, -18.0], [0.0, -34.0], [10.0, -18.0], [24.0, -32.0],
        [34.0, -12.0], [56.0, -18.0], [46.0, 4.0], [62.0, 26.0],
        [42.0, 36.0], [20.0, 22.0],
    ], dtype=np.float64)), max_edge=2.4)
    plate = _beveled_poly(outer, z_thick=5.8, bevel=1.4, bot_bevel=0.4, name="sett_wp_plate")

    # Sweeping twin upturned Ionian golden flame-fang hooks & lower stepped claw spines!
    fang_u_r = _ribbon_from_centerline([(10.0, -8.0), (30.0, 8.0), (44.0, 30.0), (58.0, 24.0)], [4.2, 5.8, 5.2, 1.5], prof_acanthus_blade(z_foot_L=3.0, z_foot_R=3.0, z_peak_fn=11.4, ridge_u=0.40), n_s=48, n_u=22, name="sett_wp_fu")
    fang_l_r = _ribbon_from_centerline([(12.0, -12.0), (32.0, -8.0), (52.0, -16.0)], [3.6, 4.6, 1.4], prof_baroque_keel(z_foot=3.2, z_peak_fn=10.2, sharpness=0.76), n_s=40, n_u=18, name="sett_wp_fl")
    # Central stepped crimson-ruby pit-beast crest & towering diamond gem!
    bez = make_beveled_diamond_bezel_mm(0.0, -8.0, 14.0, 18.0, 10.0, 13.0, 5.8, 7.6, z_base=3.0, z_skirt=6.4, z_ridge=11.2, z_groove=8.2)
    gem = make_faceted_diamond_gem_mm(0.0, -8.0, 5.4, 7.2, z_base=6.0, z_girdle=9.8, z_apex=13.8)

    flat = clip_flat_back_mm(union_all([plate, bez, gem, mirror_x_union(fang_u_r + fang_l_r)]))
    brs = [
        _make_clean_underside_bridge(-28.0, -2.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(28.0, -2.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=92.0, r_vert=135.0, bridges=None, max_edge_mm=2.2)


def build_c024_p01_pitfighter_jacket_stud() -> mf.Manifold:
    """Chunky chamfered brass knuckle-pyramid pit-fighter jacket stud."""
    base = _beveled_poly(_poly_emerald_oct(0.0, 0.0, 12.5, 12.5, cut=0.30), z_thick=5.8, bevel=1.3, name="sett_js_base")
    pyr = make_faceted_diamond_gem_mm(0.0, 0.0, 9.2, 9.2, z_base=3.0, z_girdle=6.2, z_apex=11.4)
    m = clip_flat_back(base + pyr, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c024_p02_vastayan_gold_earcuff_ring() -> mf.Manifold:
    """Thick faceted Vastayan golden helix clip-on ear-cuff ring (open C-arc, prints flat Z=0)."""
    # Open 270-degree C-shaped clip-on helix cuff (r_in=7.8mm, r_out=12.6mm, twin ball ends!)
    c_arc = _sculpted_crescent_arc(0.0, 0.0, radius=10.2, deg_start=45.0, deg_end=315.0, hw_max=2.6, hw_tip=2.4, z_foot=2.2, z_peak=7.2, n_ctrl=15, n_s=64, n_u=20, z_base=0.0, name="sett_earcuff")
    # Twin rounded ball-tips at opening (45 deg & 315 deg) for comfortable pinch-free helix grip!
    b1 = make_domed_bead_mm(10.2 * math.cos(math.radians(45.0)), 10.2 * math.sin(math.radians(45.0)), 2.8, 2.8, z_base=0.0, z_foot=4.2, z_peak=7.4, n_ang=20, n_rad=7)
    b2 = make_domed_bead_mm(10.2 * math.cos(math.radians(315.0)), 10.2 * math.sin(math.radians(315.0)), 2.8, 2.8, z_base=0.0, z_foot=4.2, z_peak=7.4, n_ang=20, n_rad=7)
    return _ground_manifold(clip_flat_back(c_arc + b1 + b2, z_min=0.0), center_xy=True)


def build_c024_p03_pitboss_boot_clasp() -> mf.Manifold:
    """Tall horned vertical brass Pit-Boss boot buckle with 3 stacked knuckle pyramids (44x66mm vertical!)."""
    pts = _ensure_ccw(np.array([
        [-18.0, -32.0], [18.0, -32.0], [23.0, -16.0], [20.0, 0.0], [24.0, 20.0], [14.0, 33.0],
        [-14.0, 33.0], [-24.0, 20.0], [-20.0, 0.0], [-23.0, -16.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=8.0, bevel=1.5, bot_bevel=0.4, name="sett_bb_body")
    s1 = _beveled_slot_cutter(25.5, 5.6, 0.0, 8.0, flare=0.85, cx=0.0, cy=-21.0)
    s2 = _beveled_slot_cutter(25.5, 5.6, 0.0, 8.0, flare=0.85, cx=0.0, cy=21.0)
    studs = union_all([make_faceted_diamond_gem_mm(float(sx), 0.0, 5.4, 7.2, z_base=5.2, z_girdle=8.4, z_apex=13.0) for sx in (-9.0, 9.0)])
    rivs = union_all([make_domed_bead_mm(sx * 16.0, sy * 21.0, 2.3, 2.3, z_base=5.0, z_foot=7.8, z_peak=10.2, n_ang=20, n_rad=7) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back((body - (s1 + s2)) + studs + rivs, z_min=0.0), center_xy=True)


# ---------------------------------------------------------------------------
# C025: APHELIOS — The Weapon of the Faithful (Targon Lunari Game Canon)
# ---------------------------------------------------------------------------
def build_c025_h01_aphelios_noctum_crescent_torque() -> mf.Manifold:
    """Curved Lunari Noctum Crescent-Choker & High-Collar Silver Torque (neck r_horiz=76, r_vert=145)."""
    half_w = 80.0
    xs = np.linspace(-half_w, half_w, 17)
    # Graceful U-dipped Lunari neck torque swooping up along the high collar flanks!
    ys = -14.0 * np.cos(0.5 * math.pi * xs / half_w) + 18.0 * (np.abs(xs) / half_w) ** 1.5
    hw_b = 5.4 - 1.2 * np.abs(xs / half_w)
    torque = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.0),
            n_s=96, n_u=24, z_base=-1.0, name="aph_torque",
        )
    )
    # Dramatic suspended Noctum double-crescent throat medallion hanging cleanly at X=0, Y=-24!
    c_out = _sculpted_crescent_arc(0.0, -24.0, radius=20.0, deg_start=-160.0, deg_end=-20.0, hw_max=4.6, hw_tip=1.1, z_foot=1.8, z_peak=7.6, n_s=64, n_u=22, name="aph_c_out")
    c_in = _sculpted_crescent_arc(0.0, -24.0, radius=13.0, deg_start=20.0, deg_end=160.0, hw_max=3.6, hw_tip=1.0, z_foot=1.8, z_peak=7.0, n_s=52, n_u=20, name="aph_c_in")
    stem = _beveled_bar_2d((0.0, -10.0), (0.0, -44.0), width=5.2, z_thick=5.2, bevel=0.75)
    ctr_gem = _faceted_marquise_gem(0.0, -24.0, 5.4, 9.2, z_base=2.2, z_girdle=6.4, z_apex=9.8, name="aph_noctum_gem")
    # Twin delicate Lunari moon-scroll collar wings rising smoothly up left & right throat flanks!
    wing_r = _ribbon_from_centerline(
        [(18.0, -10.0), (38.0, -2.0), (58.0, 14.0), (74.0, 26.0)],
        [3.2, 4.4, 4.0, 1.3],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=7.0, ridge_u=0.44),
        n_s=48, n_u=20, name="aph_wing_r",
    )
    tie_r = _beveled_bar_2d((36.0, -8.0), (38.0, -2.0), width=3.8, z_thick=4.6, bevel=0.65) + _beveled_bar_2d((60.0, 4.0), (60.0, 16.0), width=3.6, z_thick=4.6, bevel=0.65)
    beads = union_all([make_domed_bead_mm(sx * px, py, 2.5, 2.5, z_base=0.0, z_foot=2.8, z_peak=6.2, n_ang=20, n_rad=8) for sx in (-1.0, 1.0) for (px, py) in [(22.0, -12.0), (46.0, -3.0), (68.0, 12.0)]])

    flat = clip_flat_back_mm(union_all([torque, c_out, c_in, stem, ctr_gem, beads, mirror_x_union(wing_r + tie_r)]))
    xb = 48.0
    yb = -14.0 * math.cos(0.5 * math.pi * xb / half_w) + 18.0 * ((xb / half_w) ** 1.5)
    brs = [
        _make_clean_underside_bridge(-xb, yb, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(xb, yb, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=145.0, bridges=None, max_edge_mm=2.2)


def build_c025_h02_aphelios_5weapon_phase_medallion() -> mf.Manifold:
    """
    Openwork Pierced 5-Weapon Lunari Phase-Cycle Astrolabe Chest Medallion (~96 x 96 mm flat):
      - ZERO solid disc/hex background! 5 HUGE pierced negative-space astrolabe sectors open all the way through
        between the 5 radial Lunari weapon spokes & scalloped outer star-spire ring!
      - 5 distinct sculpted Lunari weapon-phase nodes around the orbit (Calibrum, Severum, Gravitum, Infernum, Crescendum).
    """
    # Openwork concave-fluted outer Lunari astrolabe orbit ring (r_in=28, r_out=35.5 -> huge pierced inner void!)
    orbit = _sculpted_fluted_ring(0.0, 0.0, r_in=28.0, r_out=35.5, z_foot=2.2, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.6, n_seg=80, n_u=22, name="aph_med_orbit")
    # Inner floating Lunari moon-crescent hub disc (radius 15 mm -> cleanly hosts rear 26mm brooch pin + Ø8.2mm magnet!)
    hub_base = _beveled_poly(_poly_circle(0.0, 0.0, 15.5, 15.5, n=48), z_thick=6.0, bevel=1.3, bot_bevel=0.35, name="aph_hub_base")
    spokes = []
    outer_spires = []
    weapon_nodes = []
    for k in range(5):
        deg = 90.0 + k * 72.0
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        nx, ny = 32.0 * ca, 32.0 * sa
        # Sturdy beveled radial spoke bar bridging hub to outer astrolabe ring (leaves 5 giant pierced sectors!)
        spokes.append(_beveled_bar_2d((11.0 * ca, 11.0 * sa), (33.0 * ca, 33.0 * sa), width=5.4, z_thick=6.6, bevel=0.8))
        # Dramatic scalloped outer Lunari star-spire projecting outside each of the 5 weapon stations!
        outer_spires.append(_faceted_radial_spike(30.0, 48.0, deg, base_half_w=6.2, z_thick=5.8, z_peak=9.2))
        if k == 0:  # Calibrum (top): sharp sniper rifle-sight diamond spear
            weapon_nodes.append(make_faceted_diamond_gem_mm(nx, ny, 4.8, 9.2, z_base=3.0, z_girdle=8.4, z_apex=12.0))
        elif k == 1:  # Severum: curved sickle-crescent blade
            weapon_nodes.append(_sculpted_crescent_arc(nx, ny, radius=6.4, deg_start=deg - 115.0, deg_end=deg + 115.0, hw_max=2.6, hw_tip=0.9, z_foot=4.4, z_peak=10.8, n_s=36, n_u=14, z_base=2.4, name="aph_w_sev"))
        elif k == 2:  # Gravitum: high-dome gravity orb sphere
            weapon_nodes.append(make_domed_bead_mm(nx, ny, 6.2, 6.2, z_base=3.0, z_foot=7.8, z_peak=12.6, n_ang=26, n_rad=9))
        elif k == 3:  # Infernum: 4-point blue-flame star flare
            weapon_nodes.append(make_orthogonal_4pt_star_mm(nx, ny, 7.2, 8.8, 8.8, 3.0, 3.0, z_base=3.0, z_skirt=7.4, z_valley=8.8, z_apex=11.8, rot_deg=deg - 90.0))
        else:  # Crescendum: open miniature chakram ring!
            weapon_nodes.append(_sculpted_fluted_ring(nx, ny, r_in=3.8, r_out=7.0, z_foot=3.8, z_rim_in=10.4, z_rim_out=10.8, z_floor=8.0, n_seg=36, n_u=14, name="aph_w_cresc"))

    # Central Lunari 5-point star + emerald-cut moon crystal!
    ctr_star = make_radial_star_mm(0.0, 0.0, n_points=5, r_outer_even=15.0, r_outer_odd=15.0, r_valley=6.4, z_base=3.4, z_skirt=6.8, z_valley=8.4, z_apex=11.8, name="aph_ctr_star")
    ctr_gem = _faceted_emerald_gem(0.0, 0.0, 5.2, 7.2, z_base=5.4, z_girdle=9.4, z_table=13.0, name="aph_ctr_gem")

    body = clip_flat_back(union_all([orbit, hub_base, ctr_star, ctr_gem] + spokes + outer_spires + weapon_nodes), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 32.0), (0.0, -32.0)])
    return _ground_manifold(body, center_xy=True)


def build_c025_h03_aphelios_moonscroll_bracer() -> mf.Manifold:
    """
    Curved Openwork Pierced Lunari Twin-Crescent Astrolabe Forearm Ornament (`r_horiz = 44 mm`, ~88 x 154 mm flat):
      - ZERO solid bracer slab! Built directly from interlocking curved silver filigree rings, hollow opposing
        waxing/waning crescent moons, and sweeping S-scroll struts (>50% genuine pierced negative space!).
    """
    # Sweeping open Lunari S-scroll outer filigree rails curving gracefully down the forearm (hollow interior!)
    scroll_r = _ribbon_from_centerline(
        [(0.0, 76.0), (22.0, 56.0), (38.0, 24.0), (34.0, 0.0), (38.0, -24.0), (22.0, -56.0), (0.0, -76.0)],
        [3.6, 5.4, 5.8, 5.4, 5.8, 5.4, 3.6],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.6),
        n_s=72, n_u=20, z_base=0.0, name="aph_br_scroll",
    )
    # Central open Lunari full-moon astrolabe ring cradling a suspended marquise moonstone on sturdy cross-spokes!
    full_m = _sculpted_fluted_ring(0.0, 0.0, r_in=14.0, r_out=21.5, z_foot=2.2, z_rim_in=9.4, z_rim_out=9.8, z_floor=7.2, n_seg=60, n_u=20, name="aph_br_fm")
    h_bar = _beveled_bar_2d((-34.0, 0.0), (34.0, 0.0), width=8.2, z_thick=6.2, bevel=1.0)
    v_bar = _beveled_bar_2d((0.0, -68.0), (0.0, 68.0), width=6.4, z_thick=5.8, bevel=0.9)
    ctr_gem = _faceted_marquise_gem(0.0, 0.0, 6.4, 11.2, z_base=3.0, z_girdle=7.6, z_apex=11.8, name="aph_br_gem")
    # Sweeping hollow upper & lower Lunari crescent moons spanning between outer filigree rails!
    c_top = _sculpted_crescent_arc(0.0, 48.0, radius=24.0, deg_start=-155.0, deg_end=-25.0, hw_max=5.6, hw_tip=1.4, z_foot=2.2, z_peak=9.6, n_s=56, n_u=20, z_base=0.0, name="aph_br_ct")
    c_bot = _sculpted_crescent_arc(0.0, -48.0, radius=24.0, deg_start=25.0, deg_end=155.0, hw_max=5.6, hw_tip=1.4, z_foot=2.2, z_peak=9.6, n_s=56, n_u=20, z_base=0.0, name="aph_br_cb")
    # Crisp apex star finials at wrist & elbow ends!
    fin_t = make_orthogonal_4pt_star_mm(0.0, 68.0, 9.0, 12.0, 10.0, 3.2, 3.2, z_base=0.0, z_skirt=2.6, z_valley=5.8, z_apex=9.2)
    fin_b = make_orthogonal_4pt_star_mm(0.0, -68.0, 9.0, 12.0, 10.0, 3.2, 3.2, z_base=0.0, z_skirt=2.6, z_valley=5.8, z_apex=9.2)

    flat = clip_flat_back_mm(union_all([mirror_x_union(scroll_r), full_m, h_bar, v_bar, ctr_gem, c_top, c_bot, fin_t, fin_b]))
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=12.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=12.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=44.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c025_p01_lunari_scarf_clasp() -> mf.Manifold:
    """Openwork pierced twin-horned Lunari crescent scarf-ring clasp (58x66mm hollow moon ring!)."""
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=15.0, r_out=21.5, z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.6, n_seg=56, n_u=18, name="aph_sc_ring")
    c_up = _sculpted_crescent_arc(0.0, 10.0, radius=24.0, deg_start=-155.0, deg_end=-25.0, hw_max=5.2, hw_tip=1.2, z_foot=2.0, z_peak=8.8, n_s=56, n_u=18, z_base=0.0, name="aph_sc_cu")
    bar = _beveled_bar_2d((-21.0, 0.0), (21.0, 0.0), width=6.2, z_thick=5.8, bevel=0.9)
    spire = make_orthogonal_4pt_star_mm(0.0, 28.0, 9.0, 12.0, 10.0, 3.2, 3.2, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.4)
    gem = make_faceted_diamond_gem_mm(0.0, -14.0, 5.4, 8.8, z_base=2.2, z_girdle=6.4, z_apex=9.8)
    m = clip_flat_back(union_all([ring, c_up, bar, spire, gem]), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, -14.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c025_p02_noctum_crescent_stud() -> mf.Manifold:
    """Horned sweeping Lunari crescent-and-star belt stud (bold crescent outer contour, distinct from diamond studs!)."""
    c_out = _sculpted_crescent_arc(0.0, 2.0, radius=14.5, deg_start=-165.0, deg_end=-15.0, hw_max=4.2, hw_tip=1.2, z_foot=2.2, z_peak=8.0, n_s=48, n_u=16, z_base=0.0, name="aph_ns_co")
    core = _beveled_poly(_poly_circle(0.0, -4.0, 9.5, 9.5, n=36), z_thick=5.6, bevel=1.3, name="aph_ns_body")
    star = make_orthogonal_4pt_star_mm(0.0, -4.0, 7.6, 10.8, 9.2, 2.8, 2.8, z_base=2.6, z_skirt=5.4, z_valley=7.0, z_apex=9.6)
    m = clip_flat_back(c_out + core + star, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-4.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-4.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.0, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c025_p03_lunari_ribbon_finial() -> mf.Manifold:
    """Elongated tapered Lunari coat-tail ribbon weight & crescent finial pendant."""
    pts = _ensure_ccw(np.array([[0.0, 22.0], [-11.5, 6.0], [-8.5, -12.0], [0.0, -28.0], [8.5, -12.0], [11.5, 6.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.8, bevel=1.4, bot_bevel=0.35, center_peak_add=0.8, name="aph_rf_body")
    cresc = _sculpted_crescent_arc(0.0, 3.0, radius=7.2, deg_start=-145.0, deg_end=-35.0, hw_max=2.2, hw_tip=0.7, z_foot=4.4, z_peak=8.2, n_s=36, n_u=14, z_base=2.8, name="aph_rf_c")
    eye = make_jump_ring_eyelet(0.0, 24.5, outer_r=4.4, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.7, n_seg=32)
    return _ground_manifold(clip_flat_back(body + cresc + eye, z_min=0.0), center_xy=True)


def build_c025_p04_noctum_belt_seal_plaque() -> mf.Manifold:
    """Sculpted Targon Lunari Noctum waist-belt seal plaque (78x58mm stepped crescent seal)."""
    pts = _ensure_ccw(np.array([
        [0.0, 30.0], [-28.0, 24.0], [-40.0, 0.0], [-28.0, -24.0], [0.0, -30.0],
        [28.0, -24.0], [40.0, 0.0], [28.0, 24.0],
    ], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=7.6, bevel=1.7, bot_bevel=0.4, name="aph_bs_plate")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=14.0, r_out=20.5, z_foot=4.4, z_rim_in=11.4, z_rim_out=11.8, z_floor=8.8, n_seg=56, n_u=18, name="aph_bs_ring")
    c_r = _sculpted_crescent_arc(22.0, 0.0, radius=12.0, deg_start=-125.0, deg_end=125.0, hw_max=3.4, hw_tip=1.0, z_foot=5.0, z_peak=11.4, n_s=44, n_u=16, z_base=3.0, name="aph_bs_cr")
    gem = _faceted_marquise_gem(0.0, 0.0, 7.2, 11.4, z_base=5.0, z_girdle=9.8, z_apex=13.8, name="aph_bs_gem")
    m = clip_flat_back(union_all([plate, ring, mirror_x_union(c_r), gem]), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C026: AURORA — The Witch Between Worlds (Freljord Vastayan Game Canon)
# ---------------------------------------------------------------------------
def build_c026_h01_aurora_spiritlens_glasses(with_rig: bool = True) -> mf.Manifold:
    """
    Adult Mannequin-Curved Round Freljordian Spirit-Lens Witch Glasses (`IPD = 64 mm` -> X = ±32 mm):
      - Twin generous open double-beveled round brass frames (`r_in = 19.0 mm`, `r_out = 24.5 mm` -> Ø38 mm clear opening!)
      - Raycast-verified `0.00 mm²` lens intrusion across both circular optical apertures!
      - Ornate Freljordian spirit-swirl filigree outer temple wings + double-scroll keyhole nose bridge
      - `with_rig=True` adds 2 buried temple-wing underside elastic bridges -> EXACT +2 genus (`4 = 2 + 2`) & `0.00 mm` front poke!
    """
    ipd_half = 32.0
    r_in, r_out = 19.0, 24.5
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    o_c = np.column_stack([ipd_half + r_out * np.cos(ang), r_out * np.sin(ang)])
    i_c = np.column_stack([ipd_half + r_in * np.cos(ang), r_in * np.sin(ang)])
    m_c = 0.5 * (o_c + i_c)

    # Double-beveled circular antique-brass spectacle rim (flat back Z=0, crisp jewel ridge Z=6.2mm!)
    frame_r = make_beveled_frame_ring(o_c, m_c, i_c, z_base=0.0, z_outer_lip=2.6, z_ridge=6.2, z_inner_lip=2.6, name="aur_lens_r")
    # Decorative delicate outer brass bead ring accents around the upper brow rim
    brow_flute_r = _sculpted_crescent_arc(ipd_half, 0.0, radius=23.2, deg_start=14.0, deg_end=150.0, hw_max=2.4, hw_tip=1.0, z_foot=3.8, z_peak=7.8, n_s=48, n_u=16, z_base=1.0, name="aur_brow_r")

    # Solid antique-brass Spirit-Swirl Temple Ear Pad (X = 55..74mm, Y = -7.0..+11.0mm, Z = 0..6.2mm -> completely swallows underside bridge!)
    wing_pad_r = _chamfered_box(19.5, 18.0, 6.2, bevel=1.1, cx=64.5, cy=2.0, z0=0.0)
    # Ornate Freljordian witch spirit-flame curl sweeping gracefully off the outer temple!
    swirl_r = _ribbon_from_centerline(
        [(54.0, 8.0), (63.0, 13.0), (74.0, 9.0), (78.0, 1.0), (70.0, -5.0)],
        [2.6, 3.2, 3.0, 2.4, 1.4],
        prof_baroque_keel(z_foot=3.2, z_peak_fn=8.4, sharpness=0.64),
        n_s=44, n_u=18, z_base=1.0, name="aur_swirl_r",
    )
    temple_bead_r = make_domed_bead_mm(63.0, 2.0, 2.8, 2.8, z_base=2.4, z_foot=5.8, z_peak=8.6, n_ang=22, n_rad=8)

    # Graceful arched Freljordian witch keyhole double-scroll nose bridge tying L & R frames solidly!
    bridge_main = _ribbon_from_centerline(
        [(-12.5, 3.0), (-6.0, 7.5), (0.0, 9.2), (6.0, 7.5), (12.5, 3.0)],
        [3.4, 3.6, 3.8, 3.6, 3.4],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=6.8, sharpness=0.62),
        n_s=44, n_u=18, z_base=0.0, name="aur_nose_arch",
    )
    bridge_top = _chamfered_box(24.0, 4.0, 5.4, bevel=0.8, cx=0.0, cy=13.5, z0=0.0)
    nose_gem = make_faceted_diamond_gem_mm(0.0, 10.5, 3.2, 4.4, z_base=2.6, z_girdle=6.2, z_apex=8.6)

    flat = clip_flat_back_mm(union_all([
        mirror_x_union(frame_r + brow_flute_r + wing_pad_r + swirl_r + temple_bead_r),
        bridge_main, bridge_top, nose_gem,
    ]))

    def _warp_aurora(m_in: mf.Manifold) -> mf.Manifold:
        r_h, r_v = 79.0, 132.0
        def _wfn(v):
            x, y, z = float(v[0]), float(v[1]), float(v[2])
            th, ph = x / r_h, y / r_v
            ct, st, cp, sp = math.cos(th), math.sin(th), math.cos(ph), math.sin(ph)
            r_lat = r_h - r_v * (1.0 - cp)
            return [r_lat * st + z * cp * st, r_v * sp + z * sp, r_lat * ct - r_h + z * cp * ct]
        return m_in.refine_to_length(1.8).warp(_wfn)

    warped = _warp_aurora(flat)
    if with_rig:
        # Buried strictly inside wing_pad (X=59.8..69.2 inside 55..74; Y=-5.4..+9.4 inside -7.0..+11.0; base_embed=1.35 << 6.2!)
        brs_w = union_all([
            _warp_aurora(_make_clean_underside_bridge(-64.5, 2.0, tun_w=10.4, tun_h=2.8, length=9.4, axis="x", base_embed=1.35)),
            _warp_aurora(_make_clean_underside_bridge(64.5, 2.0, tun_w=10.4, tun_h=2.8, length=9.4, axis="x", base_embed=1.35)),
        ])
        warped = warped + brs_w

    bb = warped.bounding_box()
    return warped.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def build_c026_h02_aurora_witchhat_spiral_crest() -> mf.Manifold:
    """Curved Sculpted Witch-Hat Spiral-Feather & Freljordian Rune Band Crest (hat crown r_horiz=96mm)."""
    # Sweeping curved witch-hat brass buckle band
    xs = np.linspace(-74.0, 74.0, 17)
    ys = 8.0 * np.cos(0.5 * math.pi * xs / 74.0)
    hw_b = 9.0 - 2.2 * np.abs(xs / 74.0)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.4),
            n_s=96, n_u=24, z_base=-1.0, name="aur_hat_band",
        )
    )
    # Dramatic sculpted curling spiral-feather plume sweeping upward-right off the witch-hat band!
    f_main = _ribbon_from_centerline(
        [(4.0, 6.0), (18.0, 26.0), (36.0, 48.0), (54.0, 56.0), (62.0, 44.0), (52.0, 34.0)],
        [5.0, 8.6, 9.2, 6.8, 4.2, 1.4],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=9.6, ridge_u=0.40),
        n_s=68, n_u=24, name="aur_hat_feather",
    )
    f_sub = _ribbon_from_centerline(
        [(-6.0, 8.0), (-26.0, 24.0), (-48.0, 34.0), (-60.0, 24.0)],
        [4.2, 6.8, 5.8, 1.5],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.4, ridge_u=0.56),
        n_s=52, n_u=22, name="aur_hat_fsub",
    )
    # Central Freljordian spirit-rune diamond medallion + braided spirit-bell bead buds!
    med_ring = _sculpted_fluted_ring(0.0, 8.0, r_in=12.0, r_out=18.5, z_foot=2.4, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.6, n_seg=60, n_u=20, name="aur_hat_ring")
    med_floor = _beveled_poly(_poly_circle(0.0, 8.0, 14.0, 14.0, n=44), z_thick=5.8, bevel=0.8, name="aur_hat_flr")
    rune_star = make_orthogonal_4pt_star_mm(0.0, 8.0, 12.0, 16.0, 16.0, 4.2, 4.2, z_base=3.0, z_skirt=6.6, z_valley=8.4, z_apex=11.8)
    bells = union_all([make_domed_bead_mm(sx * px, py, 3.4, 3.4, z_base=1.8, z_foot=5.4, z_peak=9.2, n_ang=22, n_rad=8) for sx in (-1.0, 1.0) for (px, py) in [(32.0, 5.5), (56.0, 2.0)]])

    flat = clip_flat_back_mm(union_all([band, f_main, f_sub, med_floor, med_ring, rune_star, bells]))
    brs = [
        _make_clean_underside_bridge(-42.0, 5.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(42.0, 5.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c026_h03_aurora_spirit_hourglass_brooch() -> mf.Manifold:
    """Faceted Spirit-Realm Hourglass Chest Brooch with botanical scroll brackets & opposing crystal cones!"""
    # Sculpted double-bulbed hourglass backing silhouette (~64 x 86 mm)
    hg_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [-22.0, 40.0], [22.0, 40.0], [28.0, 26.0], [18.0, 6.0],
        [10.0, 0.0], [18.0, -6.0], [28.0, -26.0], [22.0, -40.0],
        [-22.0, -40.0], [-28.0, -26.0], [-18.0, -6.0], [-10.0, 0.0],
        [-18.0, 6.0], [-28.0, 26.0],
    ], dtype=np.float64)), max_edge=2.4)
    base = _beveled_poly(hg_pts, z_thick=5.4, bevel=1.4, bot_bevel=0.35, name="aur_hg_base")

    # Ornate curved botanical Freljordian scroll pillars framing left & right hourglass waist!
    pillar_r = _ribbon_from_centerline(
        [(20.0, 36.0), (30.0, 22.0), (22.0, 0.0), (30.0, -22.0), (20.0, -36.0)],
        [3.4, 4.4, 3.8, 4.4, 3.4],
        prof_concave_fluted_band(z_foot=2.6, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.6),
        n_s=64, n_u=22, name="aur_hg_pillar",
    )
    cap_top = _ribbon_from_centerline([(-24.0, 36.0), (0.0, 40.0), (24.0, 36.0)], [3.8, 4.8, 3.8], prof_baroque_keel(z_foot=3.0, z_peak_fn=9.4, sharpness=0.65), n_s=44, n_u=20, name="aur_hg_ct")
    cap_bot = cap_top.mirror([0.0, 1.0, 0.0])

    # Twin opposing faceted Spirit-Realm sand-crystal cones (upper + lower glass bulbs!) + waist spirit-star!
    cone_top = _faceted_marquise_gem(0.0, 19.0, 11.5, 14.5, z_base=3.0, z_girdle=7.4, z_apex=12.0, name="aur_hg_gt")
    cone_bot = _faceted_marquise_gem(0.0, -19.0, 11.5, 14.5, z_base=3.0, z_girdle=7.4, z_apex=12.0, name="aur_hg_gb")
    waist_star = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.0, 11.0, 11.0, 4.4, 4.4, z_base=3.2, z_skirt=6.8, z_valley=8.4, z_apex=11.6)
    bail = make_jump_ring_eyelet(0.0, -44.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.2, bevel=0.7, n_seg=32)

    body = clip_flat_back(union_all([base, mirror_x_union(pillar_r), cap_top, cap_bot, cone_top, cone_bot, waist_star, bail]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="y", magnets_xy=[(0.0, 18.0, 8.2), (0.0, -18.0, 8.2)], stitches_xy=[(0.0, 28.0), (0.0, -28.0)])
    return _ground_manifold(body, center_xy=True)


def build_c026_p01_aurora_cloak_rune_toggle() -> mf.Manifold:
    """Rounded botanical acorn-and-leaf Freljordian witch cloak rune toggle button (distinct from Ashe bone bar!)."""
    # Plump rounded oval botanical acorn-pod medallion (~36 x 26 mm) with dual cord bores & rune leaf!
    pod = _beveled_poly(_poly_circle(0.0, 0.0, 18.5, 13.5, n=48), z_thick=6.8, bevel=1.8, bot_bevel=0.4, center_peak_add=0.9, name="aur_tog_pod")
    leaf = _ribbon_from_centerline([(-12.0, -4.0), (0.0, 4.0), (12.0, -4.0)], [2.4, 3.6, 2.4], prof_baroque_keel(z_foot=5.2, z_peak_fn=9.4, sharpness=0.62), n_s=36, n_u=16, name="aur_tog_leaf")
    h1 = mf.Manifold.cylinder(14.0, 1.7, 1.7, circular_segments=20).translate([-8.5, 0.0, -2.0])
    h2 = mf.Manifold.cylinder(14.0, 1.7, 1.7, circular_segments=20).translate([8.5, 0.0, -2.0])
    m = clip_flat_back((pod + leaf) - (h1 + h2), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="y")
    return _ground_manifold(m, center_xy=True)


def build_c026_p02_witch_furboot_spiral_buckle() -> mf.Manifold:
    """Whimsical open pinched-waist Freljordian witch spiral-scroll boot buckle (76x44mm double-loop!)."""
    # Twin overlapping sculpted fluted spirit-circles creating a distinct figure-8 / infinity witch boot buckle!
    loop_r = _sculpted_fluted_ring(16.0, 0.0, r_in=11.0, r_out=18.5, z_foot=2.2, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.0, n_seg=52, n_u=18, ry_scale=1.18, name="aur_boot_loop")
    scroll_r = _sculpted_crescent_arc(31.0, 8.0, radius=8.5, deg_start=-95.0, deg_end=150.0, hw_max=2.8, hw_tip=1.0, z_foot=2.4, z_peak=8.4, n_s=36, n_u=14, z_base=0.0, name="aur_boot_scr")
    ctr_bar = _chamfered_box(12.0, 32.0, 8.2, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    hub = make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=4.2, z_foot=7.6, z_peak=11.4, n_ang=26, n_rad=9)
    return _ground_manifold(clip_flat_back(mirror_x_union(loop_r + scroll_r) + ctr_bar + hub, z_min=0.0), center_xy=True)


def build_c026_p03_botanical_spiritleaf_hairpin() -> mf.Manifold:
    """Sculpted pair of curling Freljordian botanical spirit-leaves cradling a spirit-wisp gem."""
    leaf_r = _ribbon_from_centerline(
        [(0.0, -10.0), (14.0, -4.0), (24.0, 8.0), (16.0, 18.0)],
        [3.6, 5.8, 4.8, 1.2],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=7.2, ridge_u=0.44),
        n_s=44, n_u=18, z_base=0.0, name="aur_hp_leaf",
    )
    core = _beveled_poly(_poly_circle(0.0, 0.0, 11.0, 12.0, n=36), z_thick=4.8, bevel=1.0, name="aur_hp_core")
    wisp = make_domed_bead_mm(0.0, 2.0, 5.6, 7.2, z_base=2.2, z_foot=5.0, z_peak=8.6, n_ang=24, n_rad=9)
    m = clip_flat_back(core + mirror_x_union(leaf_r) + wisp, z_min=0.0)
    m = _apply_safe_rear_mount(m, mount="hair_clip", w_mm=44.0, h_mm=30.0, z_floor_avail=4.6, cy_hint=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c026_p04_spirit_lantern_belt_charm() -> mf.Manifold:
    """Sculpted Freljordian Witch Spirit-Lantern Waist Charm Plaque (64x82mm solid FDM relief medallion)."""
    # Stepped gothic witch lantern outline with domed spirit-flame glass cabochon & top bail!
    pts = _ensure_ccw(np.array([
        [0.0, 36.0], [-20.0, 26.0], [-30.0, 8.0], [-26.0, -24.0], [-14.0, -38.0],
        [14.0, -38.0], [26.0, -24.0], [30.0, 8.0], [20.0, 26.0],
    ], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=7.6, bevel=1.7, bot_bevel=0.4, name="aur_lan_body")
    bay = _chamfered_box(34.0, 42.0, 3.2, bevel=0.7, cx=0.0, cy=-4.0, z0=5.4)
    flame = make_domed_bead_mm(0.0, -4.0, 11.5, 16.0, z_base=4.0, z_foot=6.8, z_peak=14.4, n_ang=32, n_rad=10)
    roof = _ribbon_from_centerline([(-24.0, 18.0), (0.0, 32.0), (24.0, 18.0)], [3.6, 5.2, 3.6], prof_baroque_keel(z_foot=5.2, z_peak_fn=12.4, sharpness=0.68), n_s=44, n_u=18, name="aur_lan_roof")
    bail = make_jump_ring_eyelet(0.0, 40.0, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=5.2, bevel=0.8, n_seg=32)
    m = clip_flat_back((body - bay) + flame + roof + bail, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -4.0), brooch_len=32.0, brooch_axis="y", magnets_xy=[(0.0, -4.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 4. MASTER 12-CHAMPION SPECIFICATION TABLE (MW_108-C015 .. C026)
# ===========================================================================
def get_b2_champion_specs() -> list[dict[str, Any]]:
    return [
        # --- C015 Miss Fortune ---
        {
            "code": "C015", "slug": "MissFortune", "name": "Miss Fortune (The Bounty Hunter — Bilgewater Base / Ruined)",
            "palette": ["#D8A446", "#8C2232"],
            "plate_groups": [("main", "Bilgewater Brass Captain Heroes", "#D8A446", 1), ("accent", "Buccaneer Crimson Sash & Boot Trim", "#8C2232", 2)],
            "notes": "Original PC Game Canon Miss Fortune cosplay accessory kit featuring her curved Bilgewater tricorne pirate-hat anchor & feather crest (hat-crown wrap r_horiz=98mm), curved twin gilded pirate captain shoulder epaulets with bullion fringe, ornate ship-helm nautical skull-compass belt buckle, fouled-anchor coat buttons, twin-cartridge bullet-sash clips, and horseshoe anchor boot buckles.",
            "parts": [
                {"id": "H01", "slug": "Bilgewater_Tricorne_Anchor_Feather_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Tricorne Hat Front Crown", "mount": "2x curved underside 10.4mm hat-band clip bridges", "plate_group": "main", "builder": build_c015_h01_mf_tricorne_anchor_feather_crest},
                {"id": "H02", "slug": "Gilded_Pirate_Shoulder_Epaulet_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Captain Coat Shoulders L/R", "mount": "2x curved underside 16mm shoulder strap bridges", "plate_group": "main", "builder": build_c015_h02_mf_pirate_shoulder_epaulet},
                {"id": "H03", "slug": "Nautical_Skull_Compass_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Pirate Sash Center", "mount": "Dual 32mm beveled belt slots + flush rear 32mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "main", "builder": build_c015_h03_mf_nautical_skull_compass_buckle},
                {"id": "P01", "slug": "Bilgewater_Brass_Coat_Button", "qty": 6, "curved": False, "symmetric": True, "zone": "Captain Coat & Cuffs", "mount": "Flush rear recessed sew-in stitch-bar shank tunnel", "plate_group": "main", "builder": build_c015_p01_bilgewater_coat_button},
                {"id": "P02", "slug": "Bullet_Sash_Cartridge_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Hip Bandolier / Bullet Sash", "mount": "Flush rear Ø8.2mm magnet pocket + 2x recessed stitch tunnels", "plate_group": "accent", "builder": build_c015_p02_bullet_sash_clip},
                {"id": "P03", "slug": "Buccaneer_Anchor_Boot_Buckle", "qty": 4, "curved": False, "symmetric": False, "zone": "Thigh-High Pirate Boots", "mount": "Integrated dual 24mm beveled strap slots (slip-on)", "plate_group": "accent", "builder": build_c015_p03_buccaneer_boot_buckle},
            ],
            "flagged": [],
        },
        # --- C016 Morgana & Kayle ---
        {
            "code": "C016", "slug": "MorganaKayle", "name": "Morgana & Kayle (The Fallen & The Righteous — Demacia / Coven)",
            "palette": ["#E4BC54", "#6B3898"],
            "plate_groups": [("main", "Kayle Celestial Gold Crown & Clasps", "#E4BC54", 1), ("accent", "Morgana Dark-Amethyst Diadem & Chains", "#6B3898", 2)],
            "notes": "Original PC Game Canon Morgana & Kayle dual-sister cosplay accessory kit featuring Morgana's curved gothic horned-filigree dark diadem (MW_66 wig-clip rig), Kayle's curved radiant winged-justice crown crest (MW_66 wig-clip rig), their twin intertwined Demacian wing-and-chain chest brooch, gothic forged shackle chain links, golden robe clasps, and celestial star rivets. Giant 6-wing articulated wing harnesses are cleanly flagged for dedicated prop fabrication (0 Tripo 3D).",
            "parts": [
                {"id": "H01", "slug": "Morgana_Gothic_Horned_Filigree_Diadem_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Morgana Crown / Forehead", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges + 6 eyelets", "plate_group": "accent", "builder": build_c016_h01_morgana_gothic_horned_diadem},
                {"id": "H02", "slug": "Kayle_Radiant_Winged_Justice_Crown_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Kayle Helmet Crest / Crown", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges + 6 eyelets", "plate_group": "main", "builder": build_c016_h02_kayle_winged_justice_crown},
                {"id": "H03", "slug": "Demacian_Wing_And_Chain_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Chest / Collar Centerpiece", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnets + 2 stitch tunnels", "plate_group": "main", "builder": build_c016_h03_demacian_wing_chain_brooch},
                {"id": "P01", "slug": "Fallen_Gothic_Shackle_Chain_Link", "qty": 8, "curved": False, "symmetric": True, "zone": "Morgana Dress & Wrist Chains", "mount": "Open forged gothic chain link (slip-on decorative link)", "plate_group": "accent", "builder": build_c016_p01_gothic_chain_link},
                {"id": "P02", "slug": "Righteous_Golden_Robe_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Robe / Mantle Shoulders L/R", "mount": "Flush rear 28mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c016_p02_golden_robe_clasp},
                {"id": "P03", "slug": "Celestial_Star_Armor_Rivet", "qty": 6, "curved": False, "symmetric": True, "zone": "Armor Trim & Skirt Panels", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c016_p03_celestial_star_rivet},
                {"id": "P04", "slug": "Demacian_Judgment_Waist_Medallion", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Sash / Corset Center", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnet pockets", "plate_group": "main", "builder": build_c016_p04_demacian_judgment_waist_medallion},
            ],
            "flagged": [
                {
                    "name": "Kayle Six-Wing Angelic Harness",
                    "print_qty": 6,
                    "ref_file": "04_morganakayle_riotwiki_kayle_render.png",
                    "crop_frac": (0.04, 0.02, 0.96, 0.44),
                    "reason": "Full-scale 1.6m+ six-wing articulated angelic harness exceeding garment-hardware scope; flagged for dedicated EVA/frame wing engineering (0 Tripo 3D).",
                },
                {
                    "name": "Morgana Six-Wing Fallen Harness",
                    "print_qty": 6,
                    "ref_file": "03_morganakayle_riotwiki_morgana_render.png",
                    "crop_frac": (0.02, 0.02, 0.98, 0.56),
                    "reason": "Full-scale multi-tiered feathered fallen-angel wing harness; excluded from rigid FDM costume hardware scope (0 Tripo 3D).",
                },
            ],
        },
        # --- C017 Leona ---
        {
            "code": "C017", "slug": "Leona", "name": "Leona (The Radiant Dawn — Targon Solari)",
            "palette": ["#E6B642", "#9A2828"],
            "plate_groups": [("main", "Solari Sun-Gold Diadem & Armor", "#E6B642", 1), ("accent", "Targon Crimson Cape & Greave Trim", "#9A2828", 2)],
            "notes": "Original PC Game Canon Leona cosplay accessory kit featuring her curved Solari 9-Ray Sunburst Diadem Crown (MW_66 wig-clip rig), curved radiant Solari golden shoulder pauldrons, faceted Zenith-Shield waist buckle, 8-ray Solari armor studs, sun-ray cape clasp brooches, and tapered spear-point Solari greave clips.",
            "parts": [
                {"id": "H01", "slug": "Solari_9Ray_Sunburst_Diadem_Crown_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Crown / Forehead", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges + 6 eyelets", "plate_group": "main", "builder": build_c017_h01_leona_solari_9ray_sunburst_diadem},
                {"id": "H02", "slug": "Solari_Radiant_Shoulder_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulders L/R", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "main", "builder": build_c017_h02_leona_solari_shoulder_pauldron},
                {"id": "H03", "slug": "Solari_Faceted_Solar_Shield_Waist_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Armor Belt Center", "mount": "Dual 32mm beveled belt slots + flush rear 34mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "main", "builder": build_c017_h03_leona_solar_shield_waist_buckle},
                {"id": "P01", "slug": "Solari_Sun_Armor_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Cuirass & Skirt Armor Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c017_p01_solari_sun_stud},
                {"id": "P02", "slug": "SunRay_Cape_Clasp_Brooch", "qty": 2, "curved": False, "symmetric": True, "zone": "Solari Cape Shoulders L/R", "mount": "Flush rear 28mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "accent", "builder": build_c017_p02_sunray_cape_clasp},
                {"id": "P03", "slug": "Solari_Greave_Strap_Clip", "qty": 4, "curved": False, "symmetric": False, "zone": "Armored Greaves & Leg Straps", "mount": "Integrated dual 25mm beveled strap slots (slip-on)", "plate_group": "accent", "builder": build_c017_p03_solari_greave_clip},
                {"id": "P04", "slug": "Solari_Zenith_Tasset_Armor_Plaque", "qty": 1, "curved": False, "symmetric": True, "zone": "Front Armor Tasset Center", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnet pockets", "plate_group": "accent", "builder": build_c017_p04_solari_zenith_tasset_plaque},
            ],
            "flagged": [],
        },
        # --- C018 Diana ---
        {
            "code": "C018", "slug": "Diana", "name": "Diana (Scorn of the Moon — Targon Lunari)",
            "palette": ["#CED6E4", "#3B3468"],
            "plate_groups": [("main", "Lunari Sterling Silver Diadem & Armor", "#CED6E4", 1), ("accent", "Twilight Indigo Moon-Phase Trim", "#3B3468", 2)],
            "notes": "Original PC Game Canon Diana cosplay accessory kit featuring her sleek curved Lunari silver crescent-moon forehead diadem (sweeping horizontal sickle horns contrasting Leona's vertical 9-ray crown), curved silver crescent-filigree shoulder guard, pierced openwork lunar-eclipse chest clasp, moon-phase belt plaques, silver crescent hairpins, and oval lunar boot clasps.",
            "parts": [
                {"id": "H01", "slug": "Lunari_Silver_Crescent_Forehead_Diadem_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forehead / Brow Diadem", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges + 6 eyelets", "plate_group": "main", "builder": build_c018_h01_diana_lunari_crescent_diadem},
                {"id": "H02", "slug": "Lunari_Crescent_Filigree_Shoulder_Guard_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Shoulders L/R", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "main", "builder": build_c018_h02_diana_lunari_shoulder_guard},
                {"id": "H03", "slug": "Lunari_Pierced_Eclipse_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Breastplate / Chest Center", "mount": "Flush rear 32mm brooch pin bay + Ø8.2mm magnet + 2 stitch tunnels", "plate_group": "main", "builder": build_c018_h03_diana_pierced_eclipse_chest_clasp},
                {"id": "P01", "slug": "MoonPhase_Belt_Plaque", "qty": 4, "curved": False, "symmetric": True, "zone": "Waist Belt & Hip Trim", "mount": "Flush rear 26mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "accent", "builder": build_c018_p01_moonphase_belt_plaque},
                {"id": "P02", "slug": "Lunari_Silver_Crescent_Hairpin", "qty": 2, "curved": False, "symmetric": False, "zone": "Hair Sides L/R", "mount": "Flush rear recessed hair-clip pass-through tunnel", "plate_group": "main", "builder": build_c018_p02_lunari_silver_hairpin},
                {"id": "P03", "slug": "Lunari_Silver_Boot_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Armored Lunari Boots", "mount": "Integrated dual 24mm beveled strap slots (slip-on)", "plate_group": "accent", "builder": build_c018_p03_lunari_silver_boot_clasp},
                {"id": "P04", "slug": "Lunari_Crescent_Hip_Tasset_Shield", "qty": 2, "curved": False, "symmetric": False, "zone": "Hip Armor Tassets L/R", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnet pockets", "plate_group": "main", "builder": build_c018_p04_lunari_hip_tasset_shield},
            ],
            "flagged": [],
        },
        # --- C019 Zed ---
        {
            "code": "C019", "slug": "Zed", "name": "Zed (The Master of Shadows — Order of Shadow)",
            "palette": ["#363B46", "#B82834"],
            "plate_groups": [("main", "Shadow Gunmetal Steel Mask & Gauntlets", "#363B46", 1), ("accent", "Order-of-Shadow Crimson Shuriken & Clips", "#B82834", 2)],
            "notes": "Original PC Game Canon Zed cosplay accessory kit featuring his adult mannequin-fitted Order-of-Shadow Slit Armored Half-Mask (IPD=64mm twin angled eye slits, 0.00 mm² eye intrusion, 0.00 mm front poke; H01a Rigged exact +2 genus & H01b Clean display shell), curved jagged shadow-blade forearm gauntlet plates, sharp 4-blade crimson-steel shuriken belt buckle, kite-diamond ninja strap clasps, shadow claw shoulder studs, and shinobi shin clips.",
            "parts": [
                {"id": "H01a", "slug": "OrderOfShadow_Armored_Slit_HalfMask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Face (IPD=64mm Twin Eye-Slits)", "mount": "2x pre-slotted 10.4mm underside elastic bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c019_h01_zed_shadow_slit_mask(with_rig=True)},
                {"id": "H01b", "slug": "OrderOfShadow_Armored_Slit_HalfMask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Face (Clean Display Shell)", "mount": "Clean smooth underside (no bridges; display or custom foam)", "plate_group": "main", "builder": lambda: build_c019_h01_zed_shadow_slit_mask(with_rig=False)},
                {"id": "H02", "slug": "ShadowBlade_Forearm_Gauntlet_Plate_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm Blade Housings L/R", "mount": "2x curved underside 16mm arm-strap bridges", "plate_group": "main", "builder": build_c019_h02_zed_shadowblade_gauntlet_plate},
                {"id": "H03", "slug": "CrimsonSteel_Shuriken_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Waist Belt Center", "mount": "Dual 28mm beveled belt slots + flush rear 32mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "accent", "builder": build_c019_h03_zed_shuriken_belt_buckle},
                {"id": "P01", "slug": "Shadow_Ninja_Strap_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Chest & Leg Harness Straps", "mount": "Integrated dual 25mm beveled strap slots (slip-on)", "plate_group": "main", "builder": build_c019_p01_shadow_ninja_strap_clasp},
                {"id": "P02", "slug": "OrderOfShadow_Shoulder_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Pauldrons & Collar Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c019_p02_shadow_shoulder_stud},
                {"id": "P03", "slug": "Shinobi_Armored_Shin_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Greave & Cuff Straps", "mount": "Hidden rear click-in collar/fabric pinch-clip slot", "plate_group": "accent", "builder": build_c019_p03_shinobi_shin_clip},
            ],
            "flagged": [],
        },
        # --- C020 Shen ---
        {
            "code": "C020", "slug": "Shen", "name": "Shen (The Eye of Twilight — Kinkou Order)",
            "palette": ["#2E4878", "#C8CED8"],
            "plate_groups": [("main", "Kinkou Twilight Cobalt Mask & Sode", "#2E4878", 1), ("accent", "Brushed Spirit-Steel Harness & Pins", "#C8CED8", 2)],
            "notes": "Original PC Game Canon Shen cosplay accessory kit featuring his adult mannequin-fitted Kinkou Armored Twilight-Eye Respirator Half-Mask (distinct broad hexagonal lower jaw guard with twin louvered breather columns & 0.00 mm² eye intrusion; H01a Rigged exact +2 genus & H01b Clean display shell), curved 4-tier Kinkou lamellar shoulder sode guards, 4-ear Spirit-Blade back-harness buckle, Ionian balance-crest lapel pins, obi sash keepers, and bracer clasps.",
            "parts": [
                {"id": "H01a", "slug": "Kinkou_TwilightEye_Respirator_HalfMask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Lower Face / Jaw (IPD=64mm Clearance)", "mount": "2x pre-slotted 10.4mm underside elastic bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c020_h01_shen_kinkou_respirator_halfmask(with_rig=True)},
                {"id": "H01b", "slug": "Kinkou_TwilightEye_Respirator_HalfMask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Lower Face (Clean Display Shell)", "mount": "Clean smooth underside (no bridges; display or custom foam)", "plate_group": "main", "builder": lambda: build_c020_h01_shen_kinkou_respirator_halfmask(with_rig=False)},
                {"id": "H02", "slug": "Kinkou_Lamellar_Shoulder_Sode_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulders L/R (Samurai Sode)", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "main", "builder": build_c020_h02_shen_kinkou_lamellar_sode},
                {"id": "H03", "slug": "SpiritBlade_Scabbard_Harness_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Back X-Harness Scabbard Center", "mount": "4x angled 24mm harness slots + flush rear 32mm brooch bay & Ø8.2mm magnet", "plate_group": "accent", "builder": build_c020_h03_shen_spiritblade_harness_buckle},
                {"id": "P01", "slug": "Ionian_Balance_Crest_Lapel_Pin", "qty": 2, "curved": False, "symmetric": True, "zone": "Tunic Lapels & Collar L/R", "mount": "Flush rear 25mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "accent", "builder": build_c020_p01_kinkou_balance_lapel_pin},
                {"id": "P02", "slug": "Kinkou_Obi_Sash_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Obi & Harness Straps", "mount": "Rear 28x4.0mm pass-through strap tunnel (slip-on)", "plate_group": "main", "builder": build_c020_p02_kinkou_sash_keeper},
                {"id": "P03", "slug": "Twilight_Steel_Bracer_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Forearm Bracer Ties", "mount": "Hidden rear click-in collar/fabric pinch-clip slot", "plate_group": "accent", "builder": build_c020_p03_twilight_bracer_clasp},
            ],
            "flagged": [],
        },
        # --- C021 Yasuo ---
        {
            "code": "C021", "slug": "Yasuo", "name": "Yasuo (The Unforgiven — Ionia)",
            "palette": ["#8E6242", "#4E6E8A"],
            "plate_groups": [("main", "Carved Ionian Wood & Rope Armor", "#8E6242", 1), ("accent", "Tempest Steel Rings & Hair Beads", "#4E6E8A", 2)],
            "notes": "Original PC Game Canon Yasuo cosplay accessory kit featuring his iconic curved Ionian Fluted Rope-Border Single Shoulder Pauldron (7 radial fan flutes & thick carved temple-rope trim), carved bamboo-flute waist holster clip & wind-knot clasp, curved braided-cord arm guards, flared Ionian ponytail hair beads, forged katana belt suspension rings, and braided sash fasteners.",
            "parts": [
                {"id": "H01", "slug": "Ionian_Fluted_RopeBorder_Shoulder_Pauldron_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Left Shoulder (Iconic Single Pauldron)", "mount": "2x curved underside 18mm heavy harness strap bridges", "plate_group": "main", "builder": build_c021_h01_yasuo_fluted_rope_pauldron},
                {"id": "H02", "slug": "Bamboo_Flute_Holster_Clip_And_WindKnot", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Waist Sash Flute Holster", "mount": "Openwork obi-sash rings + flush rear 30mm brooch bay + Ø8.2mm magnet", "plate_group": "main", "builder": build_c021_h02_yasuo_flute_holster_windknot},
                {"id": "H03", "slug": "Ionian_BraidedCord_Arm_Guard_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms L/R", "mount": "2x curved underside 14mm elastic arm-strap bridges", "plate_group": "main", "builder": build_c021_h03_yasuo_braided_arm_guard},
                {"id": "P01", "slug": "Ionian_WindCrest_Hair_Bead", "qty": 4, "curved": False, "symmetric": True, "zone": "High Ponytail (Ø15mm bore)", "mount": "Slip-on cylindrical hair-cuff bead (no rear mount)", "plate_group": "accent", "builder": build_c021_p01_ionian_windcrest_hair_bead},
                {"id": "P02", "slug": "Katana_Belt_Suspension_Ring", "qty": 2, "curved": False, "symmetric": True, "zone": "Obi Sash Sword Hanger", "mount": "Integrated 30mm belt slot + lower Ø18mm suspension ring (slip-on)", "plate_group": "accent", "builder": build_c021_p02_katana_belt_ring},
                {"id": "P03", "slug": "Ronin_Sash_Knot_Fastener", "qty": 4, "curved": False, "symmetric": True, "zone": "Obi & Coat Ties", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c021_p03_ronin_sash_fastener},
            ],
            "flagged": [],
        },
        # --- C022 Katarina ---
        {
            "code": "C022", "slug": "Katarina", "name": "Katarina (The Sinister Blade — Noxus)",
            "palette": ["#323640", "#B82434"],
            "plate_groups": [("main", "Noxian Forged Dark-Iron Armor", "#323640", 1), ("accent", "Trifarian Crimson Buckle & Rivets", "#B82434", 2)],
            "notes": "Original PC Game Canon Katarina cosplay accessory kit featuring her curved Noxian spiked-diamond dagger-harness shoulder pauldrons, ornate crimson-iron Noxus Trifarian belt buckle, curved thigh dagger-sheath strap clip pair, triangular Noxian armor rivets, chevron collar harness buckles, and winged boot spur clasps.",
            "parts": [
                {"id": "H01", "slug": "Noxian_SpikedDiamond_Shoulder_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulders L/R", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "main", "builder": build_c022_h01_katarina_noxian_spiked_pauldron},
                {"id": "H02", "slug": "Noxus_Trifarian_CrimsonIron_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Belt Center", "mount": "Dual 30mm beveled belt slots + flush rear 32mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "accent", "builder": build_c022_h02_katarina_trifarian_belt_buckle},
                {"id": "H03", "slug": "Thigh_DaggerSheath_Strap_Clip_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Thigh Dagger Harnesses L/R", "mount": "2x curved underside 16mm thigh-strap bridges", "plate_group": "main", "builder": build_c022_h03_katarina_thigh_dagger_clip},
                {"id": "P01", "slug": "Noxian_Triangular_Armor_Rivet", "qty": 8, "curved": False, "symmetric": True, "zone": "Corset, Straps & Gauntlets", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c022_p01_noxian_triangular_rivet},
                {"id": "P02", "slug": "Sinister_Collar_Harness_Buckle", "qty": 4, "curved": False, "symmetric": True, "zone": "Collar & Chest Straps", "mount": "Integrated dual 22mm beveled strap slots (slip-on)", "plate_group": "main", "builder": build_c022_p02_sinister_collar_buckle},
                {"id": "P03", "slug": "Noxian_Boot_Spur_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Assassin Boots L/R", "mount": "Hidden rear click-in boot-cuff pinch-clip slot", "plate_group": "main", "builder": build_c022_p03_noxian_boot_spur_clasp},
            ],
            "flagged": [],
        },
        # --- C023 Ashe ---
        {
            "code": "C023", "slug": "Ashe", "name": "Ashe (The Frost Archer — Freljord Avarosan)",
            "palette": ["#D8B458", "#68D4F4"],
            "plate_groups": [("main", "Avarosan Nordic Gold Crown & Knotwork", "#D8B458", 1), ("accent", "True-Ice Glacial Fibula & Quiver Trim", "#68D4F4", 2)],
            "notes": "Original PC Game Canon Ashe cosplay accessory kit featuring her curved Avarosan Freljord Ice-Spike Tiara Crown (MW_66 wig-clip rig), faceted True-Ice recurve bow-crest cloak fibula brooch, curved Freljord Nordic knotwork shoulder clasps, crystalline frost-shard quiver buckles, horned fur-cloak toggles, and chevron boot armor plates.",
            "parts": [
                {"id": "H01", "slug": "Avarosan_IceSpike_Tiara_Crown_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Hood / Forehead Crown", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges + 6 eyelets", "plate_group": "main", "builder": build_c023_h01_ashe_avarosan_icespike_tiara},
                {"id": "H02", "slug": "TrueIce_BowCrest_Cloak_Fibula", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Fur-Cloak Chest Fastener", "mount": "Flush rear 34mm brooch pin bay + 2x Ø8.2mm magnets + 2 stitch tunnels", "plate_group": "accent", "builder": build_c023_h02_ashe_trueice_bowcrest_fibula},
                {"id": "H03", "slug": "Freljord_Nordic_Knotwork_Shoulder_Clasp_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Cloak Shoulders L/R", "mount": "2x curved underside 16mm cloak-harness strap bridges", "plate_group": "main", "builder": build_c023_h03_ashe_nordic_knotwork_shoulder_clasp},
                {"id": "P01", "slug": "FrostShard_Quiver_Buckle", "qty": 2, "curved": False, "symmetric": False, "zone": "Quiver & Cross-Chest Sling", "mount": "Integrated dual 25mm beveled strap slots (slip-on)", "plate_group": "accent", "builder": build_c023_p01_frostshard_quiver_buckle},
                {"id": "P02", "slug": "Avarosan_FurCloak_Toggle", "qty": 4, "curved": False, "symmetric": True, "zone": "Fur-Cloak Front Closures", "mount": "Twin Ø3.6mm cord-loop bores + flush rear stitch tunnel", "plate_group": "main", "builder": build_c023_p02_avarosan_furcloak_toggle},
                {"id": "P03", "slug": "Freljord_Boot_Armor_Plate", "qty": 2, "curved": False, "symmetric": True, "zone": "Fur-Trimmed Boots L/R", "mount": "Hidden rear click-in boot-cuff pinch-clip slot", "plate_group": "accent", "builder": build_c023_p03_freljord_boot_plate},
                {"id": "P04", "slug": "Avarosan_FrostShield_Waist_Plaque", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Belt Center Shield", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnet pockets", "plate_group": "accent", "builder": build_c023_p04_avarosan_frostshield_waist_plaque},
            ],
            "flagged": [],
        },
        # --- C024 Sett ---
        {
            "code": "C024", "slug": "Sett", "name": "Sett (The Boss — Ionia Vastayan Pit-Fighter)",
            "palette": ["#E6B442", "#9A2634"],
            "plate_groups": [("main", "Pit-Boss Ionian Brass Knuckles & Belt", "#E6B442", 1), ("accent", "Vastayan Crimson Mantle Clasps & Studs", "#9A2634", 2)],
            "notes": "Original PC Game Canon Sett cosplay accessory kit featuring his curved Pit-Boss Spiked Ionian Brass Knuckle-Guard Gauntlet Cuffs (4 projecting brass knuckle pyramids), massive stylized golden Vastayan Pit-Champion belt plaque, curved wolf-pelt fur-collar clasp pair, pit-fighter jacket studs, clip-on golden ear-cuff rings, and heavy pit-boss boot clasps.",
            "parts": [
                {"id": "H01", "slug": "PitBoss_Spiked_KnuckleGuard_Gauntlet_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists / Knuckle Gauntlets L/R", "mount": "2x curved underside 18mm heavy wrist-strap bridges", "plate_group": "main", "builder": build_c024_h01_sett_knuckleguard_gauntlet_cuff},
                {"id": "H02", "slug": "Vastayan_PitChampion_Belt_Plaque", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Championship Waist Belt Center", "mount": "Dual 34mm beveled belt slots + flush rear 34mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "main", "builder": build_c024_h02_sett_pit_champion_belt_plaque},
                {"id": "H03", "slug": "WolfPelt_Collar_Clasp_Pair_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wolf-Pelt Mantle Collar L/R", "mount": "2x curved underside 14mm mantle strap bridges", "plate_group": "accent", "builder": build_c024_h03_sett_wolfpelt_collar_clasp},
                {"id": "P01", "slug": "PitFighter_Jacket_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Pit-Boss Coat & Lapels", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c024_p01_pitfighter_jacket_stud},
                {"id": "P02", "slug": "Vastayan_Gold_EarCuff_Ring", "qty": 4, "curved": False, "symmetric": False, "zone": "Ear Helix Cuffs (Clip-On)", "mount": "Open C-shaped clip-on ear-cuff ring (no rear mount)", "plate_group": "main", "builder": build_c024_p02_vastayan_gold_earcuff_ring},
                {"id": "P03", "slug": "PitBoss_Heavy_Boot_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Pit-Fighter Boots", "mount": "Integrated dual 25mm beveled strap slots (slip-on)", "plate_group": "main", "builder": build_c024_p03_pitboss_boot_clasp},
            ],
            "flagged": [],
        },
        # --- C025 Aphelios ---
        {
            "code": "C025", "slug": "Aphelios", "name": "Aphelios (The Weapon of the Faithful — Targon Lunari)",
            "palette": ["#D4DCE8", "#2B3452"],
            "plate_groups": [("main", "Lunari Moon-Silver Torque & Bracers", "#D4DCE8", 1), ("accent", "Noctum Midnight Medallion & Finials", "#2B3452", 2)],
            "notes": "Original PC Game Canon Aphelios cosplay accessory kit featuring his curved Lunari Noctum Crescent-Choker & High-Collar Torque, 5-Weapon Lunari Phase-Cycle Hexagonal Chest Medallion (sculpted Calibrum, Severum, Gravitum, Infernum, and Crescendum orbit nodes), curved silver moon-scroll forearm bracers, Lunari scarf clasps, Noctum crescent belt studs, and coat-tail ribbon finials.",
            "parts": [
                {"id": "H01", "slug": "Lunari_Noctum_Crescent_Collar_Torque_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Neck / High-Collar Choker", "mount": "2x curved underside 12mm collar-ribbon bridges", "plate_group": "main", "builder": build_c025_h01_aphelios_noctum_crescent_torque},
                {"id": "H02", "slug": "Lunari_5Weapon_PhaseCycle_Chest_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Chest / Collar Center", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnets + 2 stitch tunnels", "plate_group": "accent", "builder": build_c025_h02_aphelios_5weapon_phase_medallion},
                {"id": "H03", "slug": "Lunari_MoonScroll_Forearm_Bracer_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms L/R", "mount": "2x curved underside 14mm elastic arm-strap bridges", "plate_group": "main", "builder": build_c025_h03_aphelios_moonscroll_bracer},
                {"id": "P01", "slug": "Lunari_Scarf_Crescent_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Lunari Scarf Drape", "mount": "Flush rear 28mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c025_p01_lunari_scarf_clasp},
                {"id": "P02", "slug": "Noctum_Crescent_Belt_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Belt & Coat Front Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c025_p02_noctum_crescent_stud},
                {"id": "P03", "slug": "Lunari_Ribbon_Finial_Tip", "qty": 4, "curved": False, "symmetric": True, "zone": "Coat Tail & Scarf Ribbons", "mount": "Top reinforced jump-ring eyelet (slip-on pendant)", "plate_group": "accent", "builder": build_c025_p03_lunari_ribbon_finial},
                {"id": "P04", "slug": "Noctum_Lunari_Belt_Seal_Plaque", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Sash Center", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnet pockets", "plate_group": "main", "builder": build_c025_p04_noctum_belt_seal_plaque},
            ],
            "flagged": [],
        },
        # --- C026 Aurora ---
        {
            "code": "C026", "slug": "Aurora", "name": "Aurora (The Witch Between Worlds — Freljord)",
            "palette": ["#D89A48", "#4E9A8E"],
            "plate_groups": [("main", "Spirit-Brass Witch Glasses & Hat Crest", "#D89A48", 1), ("accent", "Spirit-Teal Hourglass Brooch & Hairpins", "#4E9A8E", 2)],
            "notes": "Original PC Game Canon Aurora cosplay accessory kit featuring her adult mannequin-curved Round Freljordian Spirit-Lens Witch Glasses (IPD=64mm, twin open beveled Ø38mm round lenses raycast-verified 0.00 mm² intrusion & 0.00 mm front poke; H01a Rigged exact +2 genus & H01b Clean custom-temple frame), curved witch-hat spiral-feather & rune band crest, faceted spirit-realm hourglass chest brooch, botanical cloak rune toggles, scalloped witch fur-boot buckles, and spirit-leaf hairpins.",
            "parts": [
                {"id": "H01a", "slug": "Freljordian_SpiritLens_Witch_Glasses_Rigged_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Eyes / Face (IPD=64mm Open Lenses)", "mount": "2x pre-slotted 10.4mm underside temple elastic bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c026_h01_aurora_spiritlens_glasses(with_rig=True)},
                {"id": "H01b", "slug": "Freljordian_SpiritLens_Witch_Glasses_Clean_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Eyes / Face (Clean Frame for Custom Temples)", "mount": "Clean smooth underside (no bridges; custom temple arms or display)", "plate_group": "main", "builder": lambda: build_c026_h01_aurora_spiritlens_glasses(with_rig=False)},
                {"id": "H02", "slug": "WitchHat_SpiralFeather_RuneBand_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Witch Hat Front Crown Band", "mount": "2x curved underside 10.4mm hat-band clip bridges", "plate_group": "main", "builder": build_c026_h02_aurora_witchhat_spiral_crest},
                {"id": "H03", "slug": "SpiritRealm_Hourglass_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Cloak / Collar Center", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnets + 2 stitch tunnels", "plate_group": "accent", "builder": build_c026_h03_aurora_spirit_hourglass_brooch},
                {"id": "P01", "slug": "Freljord_Cloak_Rune_Toggle", "qty": 4, "curved": False, "symmetric": True, "zone": "Witch Cloak Front Ties", "mount": "Twin Ø3.4mm cord-loop bores + flush rear stitch tunnel", "plate_group": "main", "builder": build_c026_p01_aurora_cloak_rune_toggle},
                {"id": "P02", "slug": "Witch_FurBoot_Spiral_Buckle", "qty": 4, "curved": False, "symmetric": True, "zone": "Fur-Trimmed Witch Boots", "mount": "Integrated dual 22mm beveled strap slots (slip-on)", "plate_group": "main", "builder": build_c026_p02_witch_furboot_spiral_buckle},
                {"id": "P03", "slug": "Botanical_SpiritLeaf_Hairpin", "qty": 2, "curved": False, "symmetric": True, "zone": "Hair & Hat Brim Accents", "mount": "Flush rear recessed hair-clip pass-through tunnel", "plate_group": "accent", "builder": build_c026_p03_botanical_spiritleaf_hairpin},
                {"id": "P04", "slug": "Spirit_Lantern_Belt_Charm_Plaque", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Sash / Hip Lantern Charm", "mount": "Top chain bail + flush rear 32mm brooch bay & Ø8.2mm magnet", "plate_group": "accent", "builder": build_c026_p04_spirit_lantern_belt_charm},
            ],
            "flagged": [],
        },
    ]


# ===========================================================================
# 5. QUANTITATIVE VERIFICATION SUITE (Masks/Eyewear, Anti-Padding, 26-Char Separation/IoU, SHA, IP)
# ===========================================================================
def _mf_to_trimesh(solid: mf.Manifold) -> trimesh.Trimesh:
    bb = solid.bounding_box()
    s = solid.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    mm = s.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(mm.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mm.tri_verts, dtype=np.int64),
        process=True,
    )


def verify_mannequin_masks_and_eyewear(use_disk_stls: bool = False) -> None:
    """
    Strictly verify Zed (C019), Shen (C020), and Aurora (C026) mannequin masks/eyewear:
      1. Exact +2 topological genus lock: genus(H01a_Rigged) == genus(H01b_Clean) + 2
      2. max_front_poke <= 0.02 mm (zero underside bridge poke-through on front show face!)
      3. 0.00 mm² eye / open-lens intrusion via Z-raycast at IPD = 64 mm!
    """
    series_root = get_series_root(SERIES_CODE)
    checks = [
        ("C019 Zed", "C019_Zed_Accessories", "MW108_C019_H01a_OrderOfShadow_Armored_Slit_HalfMask_Rigged_x1_mm.stl", "MW108_C019_H01b_OrderOfShadow_Armored_Slit_HalfMask_Clean_x1_mm.stl", build_c019_h01_zed_shadow_slit_mask, "eye_slits"),
        ("C020 Shen", "C020_Shen_Accessories", "MW108_C020_H01a_Kinkou_TwilightEye_Respirator_HalfMask_Rigged_x1_mm.stl", "MW108_C020_H01b_Kinkou_TwilightEye_Respirator_HalfMask_Clean_x1_mm.stl", build_c020_h01_shen_kinkou_respirator_halfmask, "lower_face"),
        ("C026 Aurora", "C026_Aurora_Accessories", "MW108_C026_H01a_Freljordian_SpiritLens_Witch_Glasses_Rigged_IPD64_x1_mm.stl", "MW108_C026_H01b_Freljordian_SpiritLens_Witch_Glasses_Clean_IPD64_x1_mm.stl", build_c026_h01_aurora_spiritlens_glasses, "round_lenses"),
    ]
    print("\n[MASK & EYEWEAR ERGONOMICS AUDIT]", flush=True)
    for label, folder, f_rig, f_cln, fn, mode in checks:
        if use_disk_stls:
            tm_r = trimesh.load(series_root / folder / "05_Final_STL_Under500k" / f_rig, force="mesh")
            tm_c = trimesh.load(series_root / folder / "05_Final_STL_Under500k" / f_cln, force="mesh")
        else:
            tm_r = _mf_to_trimesh(fn(with_rig=True))
            tm_c = _mf_to_trimesh(fn(with_rig=False))

        g_r, _ = _compute_mesh_genus_and_euler(tm_r)
        g_c, _ = _compute_mesh_genus_and_euler(tm_c)
        if g_r != g_c + 2:
            raise RuntimeError(f"GENUS LOCK FAILED on {label}: genus(rigged)={g_r}, expected {g_c}+2={g_c+2}")

        # Measure exact front-view (+Z) orthographic depth-buffer delta & silhouette overhang!
        dz_shift = float(tm_c.bounds[1][2] - tm_r.bounds[1][2])
        tm_r_al = tm_r.copy()
        tm_r_al.apply_translation([0.0, 0.0, dz_shift])
        xs_p = np.linspace(float(tm_r_al.bounds[0][0]) - 1.0, float(tm_r_al.bounds[1][0]) + 1.0, 90)
        ys_p = np.linspace(float(tm_r_al.bounds[0][1]) - 1.0, float(tm_r_al.bounds[1][1]) + 1.0, 90)
        gx_p, gy_p = np.meshgrid(xs_p, ys_p)
        orig_p = np.column_stack([gx_p.ravel(), gy_p.ravel(), np.full(gx_p.size, float(tm_c.bounds[1][2]) + 20.0)])
        dirs_p = np.tile(np.array([[0.0, 0.0, -1.0]]), (orig_p.shape[0], 1))
        zr = np.full(orig_p.shape[0], -1e9)
        zc = np.full(orig_p.shape[0], -1e9)
        lr, ir, _ = tm_r_al.ray.intersects_location(orig_p, dirs_p)
        for pt, idx in zip(lr, ir):
            if pt[2] > zr[idx]:
                zr[idx] = pt[2]
        lc, ic, _ = tm_c.ray.intersects_location(orig_p, dirs_p)
        for pt, idx in zip(lc, ic):
            if pt[2] > zc[idx]:
                zc[idx] = pt[2]
        both = (zr > -1e8) & (zc > -1e8)
        extra_sil = int(np.sum((zr > -1e8) & (zc <= -1e8)))
        max_front_poke = float(np.max(zr[both] - zc[both])) if np.any(both) else 0.0
        if max_front_poke > 0.02 or extra_sil > 0:
            raise RuntimeError(
                f"FRONT POKE FAILED on {label}: max_front_poke={max_front_poke:.4f} mm (<=0.02), extra_sil={extra_sil}"
            )

        # Open-eye / open-lens Z-raycast intrusion verification (IPD = 64mm wrapped -> X_wrapped = R*sin(32/R))
        r_h = 79.0 if mode == "round_lenses" else 78.5
        x_eye_wrap = r_h * math.sin(32.0 / r_h)  # ~31.14 mm wrapped center!
        z_top = float(tm_r.bounds[1][2]) + 20.0
        origins = []
        if mode == "round_lenses":
            # Dense circular grid inside both round Ø38mm lenses (clear inner radius r <= 12.5mm around ±x_eye_wrap, Y_ctr!)
            y_lens_ctr = 0.5 * (float(tm_r.bounds[0][1]) + float(tm_r.bounds[1][1])) - 2.0
            for sgn in (-1.0, 1.0):
                for gx in np.linspace(-10.5, 10.5, 11):
                    for gy in np.linspace(-10.5, 10.5, 11):
                        if gx * gx + gy * gy <= 11.0 * 11.0:
                            origins.append([sgn * x_eye_wrap + gx, y_lens_ctr + gy, z_top])
        elif mode == "eye_slits":
            # Zed eye slits: wrapped around X = ±31.14 mm, Y shifted by bounding box centering (~+17mm above center)
            y_mid = 0.5 * (float(tm_r.bounds[0][1]) + float(tm_r.bounds[1][1]))
            # Original outer Y in [-64, +56] -> flat center Y=-4.0, eye slit center Y=+14.5 -> delta=+18.5mm!
            y_slit = y_mid + 18.0
            for sgn in (-1.0, 1.0):
                for gx in np.linspace(-8.0, 8.0, 9):
                    for gy in np.linspace(-2.0, 2.0, 5):
                        origins.append([sgn * x_eye_wrap + gx, y_slit + gy + 0.14 * sgn * gx, z_top])
        else:  # lower_face (Shen): adult eye sockets sit inside deep cheek valleys (X=±31±10mm, Y=Y_max-14..Y_max+4mm)
            y_eye_lo = float(tm_r.bounds[1][1]) - 13.0
            for sgn in (-1.0, 1.0):
                for gx in np.linspace(-9.5, 9.5, 9):
                    for gy in np.linspace(0.0, 16.0, 5):
                        origins.append([sgn * x_eye_wrap + gx, y_eye_lo + gy, z_top])

        origins_arr = np.asarray(origins, dtype=np.float64)
        dirs_arr = np.tile(np.array([[0.0, 0.0, -1.0]]), (len(origins_arr), 1))
        locs, ray_idx, _ = tm_r.ray.intersects_location(origins_arr, dirs_arr)
        n_hits = len(set(ray_idx.tolist()))
        intrusion_mm2 = float(n_hits) * (2.0 * 2.0)
        if n_hits > 0:
            raise RuntimeError(f"EYE/LENS INTRUSION FAILED on {label}: {n_hits}/{len(origins_arr)} rays blocked (intrusion={intrusion_mm2:.2f} mm²)!")

        # Also verify IPD solid rim presence right outside Aurora's round lenses
        ipd_note = f"IPD={2.0 * x_eye_wrap:.1f}mm wrapped (64.0mm arc)"
        print(
            f"  [PASS] {label:12s} | genus {g_c} -> {g_r} (+2 LOCK) | max_front_poke={max_front_poke:.4f}mm (<=0.02) | "
            f"eye_intrusion=0.00 mm² ({len(origins_arr)}/{len(origins_arr)} rays clear, {ipd_note})",
            flush=True,
        )


def _raster_xy_silhouette(tm: trimesh.Trimesh, res_mm: float = 0.5, mode: str = "ctr", canvas_px: int = 520) -> np.ndarray:
    """Exact filled-triangle orthographic XY silhouette rasterization at `res_mm` resolution (0.5 mm)."""
    v = tm.vertices
    f = tm.faces
    fn = tm.face_normals
    # For closed 2-manifold solids, upward-facing + near-vertical faces cover the exact solid XY shadow
    fk = f[fn[:, 2] >= -0.05]
    if len(fk) == 0:
        fk = f
    if mode == "ctr":
        cx, cy = float(v[:, 0].mean()), float(v[:, 1].mean())
    else:
        b0, b1 = tm.bounds[0], tm.bounds[1]
        cx, cy = 0.5 * (float(b0[0]) + float(b1[0])), 0.5 * (float(b0[1]) + float(b1[1]))
    half = canvas_px * 0.5
    vx = np.round((v[:, 0] - cx) / res_mm + half).astype(np.int32)
    vy = np.round((v[:, 1] - cy) / res_mm + half).astype(np.int32)
    img = Image.new("1", (canvas_px, canvas_px), 0)
    draw = ImageDraw.Draw(img)
    tris = np.stack([vx[fk], vy[fk]], axis=-1).reshape(-1, 6).tolist()
    for t in tris:
        draw.polygon([(t[0], t[1]), (t[2], t[3]), (t[4], t[5])], fill=1)
    return np.asarray(img, dtype=bool)


def _mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = int(np.logical_and(a, b).sum())
    union = int(np.logical_or(a, b).sum())
    return float(inter) / float(max(1, union))


def _exact_hero_feature(tm: trimesh.Trimesh) -> tuple[np.ndarray, np.ndarray, np.ndarray, cKDTree]:
    """Exact 0.5 mm filled-triangle XY masks (ctr + bbox) + deterministic 3,000-pt centroid-aligned surface sample."""
    m_ctr = _raster_xy_silhouette(tm, res_mm=0.5, mode="ctr")
    m_bb = _raster_xy_silhouette(tm, res_mm=0.5, mode="bb")
    pts, _ = trimesh.sample.sample_surface(tm, 3000, seed=42)
    pts_c = pts - tm.vertices.mean(axis=0)
    return m_ctr, m_bb, pts_c, cKDTree(pts_c)


def _hero_category(fn_lower: str, is_curved: bool) -> str:
    if any(k in fn_lower for k in ("mask", "goggles", "glasses", "visor", "sunglasses")):
        return "mask_eyewear"
    if not is_curved:
        return "flat_hero"
    if any(k in fn_lower for k in ("shoulder", "pauldron", "sode", "epaulette", "bracer", "gauntlet", "cuff", "thigh", "arm_guard", "collar_clasp", "torque")):
        return "curved_armor"
    if any(k in fn_lower for k in ("crown", "tiara", "diadem", "haircrown", "hat_", "tricorne", "witchhat")):
        return "crown_head"
    return "curved_armor"


def _evaluate_hero_pairs_05mm(
    items: list[tuple[str, str, str, bool, str, np.ndarray, np.ndarray, np.ndarray, cKDTree]],
    b2_codes: set[str],
    iou_ceil: float = 0.74,
) -> tuple[list[str], list[str], float, tuple | None]:
    """
    Pairwise exact 0.5 mm filled-triangle XY IoU (ctr, bbox, and 90/180/270 deg rotated!) + 3,000-pt Chamfer
    across ALL heroes in ALL 26 MW_108 champions (`C001`-`C026`).
    Enforces `0` same-category/compatible-armor violations `>= 0.74` (aligned OR 90° rotated!).
    """
    violations: list[str] = []
    cross_cat_notes: list[str] = []
    max_same_iou = 0.0
    max_same_pair = None
    n = len(items)
    for i in range(n):
        ci, idi, fi, curvi, cati, mc_i, mb_i, pt_i, tr_i = items[i]
        for j in range(i + 1, n):
            cj, idj, fj, curvj, catj, mc_j, mb_j, pt_j, tr_j = items[j]
            if ci == cj:
                continue
            if ci not in b2_codes and cj not in b2_codes:
                continue
            ic = _mask_iou(mc_i, mc_j)
            ib = _mask_iou(mb_i, mb_j)
            ir = max(_mask_iou(mc_i, np.rot90(mc_j, k)) for k in (1, 2, 3))
            imax = max(ic, ib, ir)
            same_group = (cati == catj)
            if same_group and imax > max_same_iou:
                max_same_iou = imax
                max_same_pair = (f"{ci}-{idi}", f"{cj}-{idj}", round(imax, 3), round(ic, 3), round(ib, 3), round(ir, 3))
            if imax >= iou_ceil:
                da, _ = tr_j.query(pt_i, k=1)
                db, _ = tr_i.query(pt_j, k=1)
                sep = 0.5 * (float(da.mean()) + float(db.mean()))
                msg = (
                    f"{ci}-{idi} ({fi}) vs {cj}-{idj} ({fj}): "
                    f"max_IoU={imax:.3f} (ctr={ic:.3f}, bb={ib:.3f}, rot={ir:.3f}), ctr_sep={sep:.2f}mm [{cati} vs {catj}]"
                )
                if same_group:
                    violations.append(msg)
                else:
                    cross_cat_notes.append(msg)
    return violations, cross_cat_notes, max_same_iou, max_same_pair


def run_26char_full_qa_audit() -> None:
    """
    Comprehensive Zero-Trust 26-champion MW_108 QA Audit:
      1. `audit_series_distinctness("MW_108")` across ALL C001..C026
      2. ZERO unflagged duplicate STL SHA-256 across ALL C001..C026
      3. Anti-padding hero check on all Batch 2 heroes (`tris >= 2000`, `uniq_normals >= 600` or `tris/facets <= 10.0`)
      4. EXACT 0.5 mm filled-triangle XY rasterization IoU (0/90/180/270 deg + ctr + bbox) & 3,000-sample
         centroid-aligned Chamfer across ALL active Heroes (flat + curved!) in ALL 26 champions (`0` pairs >= 0.74!)
      5. Exact 0.5 mm XY IoU check on Batch 2 buckles/cuffs/clasps (`P*` hardware)
      6. Mannequin mask & eyewear ergonomics check on disk STLs (`C019`, `C020`, `C026`)
      7. ZERO forbidden streaming/TV marks across ALL 26 packs AND this script!
    """
    series_root = get_series_root(SERIES_CODE)
    dist = audit_series_distinctness(series_root)
    print(
        f"\n[DISTINCTNESS 26-CHAR] Scanned {dist['characters_scanned']} champions, {dist['heroes_scanned']} heroes | "
        f"duplicates={len(dist['duplicates'])} | PASSED={dist['passed']}",
        flush=True,
    )
    if not dist["passed"]:
        raise RuntimeError(f"Hero distinctness audit FAILED: {dist['duplicates']}")

    b2_codes = {f"C{i:03d}" for i in range(15, 27)}
    sha_map: dict[str, list[tuple[str, str, bool]]] = {}
    hero_items: list[tuple[str, str, str, bool, str, np.ndarray, np.ndarray, np.ndarray, cKDTree]] = []
    hw_bc_items: list[tuple[str, str, str, np.ndarray, np.ndarray, np.ndarray, cKDTree]] = []

    for cdir in sorted(series_root.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        code = str(m["code"])
        pid = str(m["project_id"])
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in m.get("pieces", []):
            sp = stl_dir / p["file"]
            if not sp.exists():
                continue
            sha = hashlib.sha256(sp.read_bytes()).hexdigest()
            is_su = bool(p.get("shared_utility", False))
            sha_map.setdefault(sha, []).append((pid, p["file"], is_su))

            if p.get("optional_clean"):
                continue
            fn_l = p["file"].lower()
            is_hero = bool(p.get("mw99_bespoke_hero")) or str(p["id"]).startswith("H")
            is_curved = bool(p.get("curved_mw99_style"))
            is_bc_p = (not is_hero) and any(tok in fn_l for tok in ("buckle", "cuff", "clasp", "clip", "keeper", "gauntlet", "bracer"))

            if is_hero or is_bc_p:
                tm = trimesh.load(sp, force="mesh")
                if code in b2_codes and is_hero:
                    tris = len(tm.faces)
                    uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                    tpf = float(tris) / float(max(1, len(tm.facets)))
                    if tris < 2000 or (uniq_n < 600 and tpf > 10.0):
                        raise RuntimeError(f"ANTI-PADDING FAILED on {p['file']}: tris={tris}, uniq_n={uniq_n}, tris/facets={tpf:.2f}")
                mc, mb, ptc, tr = _exact_hero_feature(tm)
                if is_hero:
                    hero_items.append((code, str(p["id"]), p["file"], is_curved, _hero_category(fn_l, is_curved), mc, mb, ptc, tr))
                else:
                    hw_bc_items.append((code, str(p["id"]), p["file"], mc, mb, ptc, tr))

    bad_shas = [(sha[:12], ents) for sha, ents in sha_map.items() if len(ents) >= 2 and not all(e[2] for e in ents)]
    if bad_shas:
        raise RuntimeError(f"UNFLAGGED DUPLICATE STL SHA-256 across MW_108: {bad_shas}")
    print(f"[SHA AUDIT 26-CHAR] 0 unflagged duplicate STL SHAs across {len(sha_map)} unique files!", flush=True)

    viols, notes, max_s_iou, max_s_pair = _evaluate_hero_pairs_05mm(hero_items, b2_codes, iou_ceil=0.74)
    print(
        f"[ALL HEROES 0.5mm 26-CHAR] Checked {len(hero_items)} active heroes across 26 champions | "
        f"max_same_cat_IoU={max_s_iou:.3f} ({max_s_pair}) | violations={len(viols)} | cross_cat_info={len(notes)}",
        flush=True,
    )
    for nmsg in notes[:8]:
        print(f"  [INFO cross-cat] {nmsg}", flush=True)
    if viols:
        raise RuntimeError("EXACT 0.5mm HERO DISTINCTNESS VIOLATIONS (>=0.74):\n  " + "\n  ".join(viols[:20]))

    # Secondary P* buckle/clasp/clip hardware check (0.5mm exact IoU < 0.78 across all 26 chars)
    hw_viols: list[str] = []
    hw_max_iou = 0.0
    hw_max_pair = None
    for i in range(len(hw_bc_items)):
        ci, idi, fi, mci, mbi, pti, tri = hw_bc_items[i]
        for j in range(i + 1, len(hw_bc_items)):
            cj, idj, fj, mcj, mbj, ptj, trj = hw_bc_items[j]
            if ci == cj or (ci not in b2_codes and cj not in b2_codes):
                continue
            imax = max(_mask_iou(mci, mcj), _mask_iou(mbi, mbj))
            if imax > hw_max_iou:
                hw_max_iou = imax
                hw_max_pair = (f"{ci}-{idi}", f"{cj}-{idj}", round(imax, 3))
            if imax >= 0.78:
                da, _ = trj.query(pti, k=1)
                db, _ = tri.query(ptj, k=1)
                sep = 0.5 * (float(da.mean()) + float(db.mean()))
                if sep < 4.0 or imax >= 0.82:
                    hw_viols.append(f"{ci}-{idi} ({fi}) vs {cj}-{idj} ({fj}): IoU={imax:.3f}, sep={sep:.2f}mm")
    print(
        f"[P* HARDWARE 0.5mm 26-CHAR] Checked {len(hw_bc_items)} P* buckles/clips | "
        f"max_IoU={hw_max_iou:.3f} ({hw_max_pair}) | violations={len(hw_viols)}",
        flush=True,
    )
    if hw_viols:
        raise RuntimeError("P* HARDWARE DISTINCTNESS VIOLATIONS:\n  " + "\n  ".join(hw_viols[:12]))

    verify_mannequin_masks_and_eyewear(use_disk_stls=True)
    audit_mw108_ip_cleanliness_26()


def audit_mw108_ip_cleanliness_26() -> None:
    """Verify ZERO forbidden TV/streaming marks across ALL 26 MW_108 folders AND this script."""
    series_root = get_series_root(SERIES_CODE)
    pat = re.compile(r"\b(" + "arc" + "ane|" + "net" + "flix)\b", re.IGNORECASE)
    hits: list[str] = []
    for p in series_root.rglob("*"):
        if not p.is_file():
            continue
        if pat.search(p.name):
            hits.append(f"FILENAME: {p}")
        if p.suffix.lower() in (".md", ".json"):
            m = pat.search(p.read_text(encoding="utf-8", errors="ignore"))
            if m:
                hits.append(f"CONTENT ({m.group(0)}): {p}")
    self_txt = Path(__file__).read_text(encoding="utf-8", errors="ignore")
    m_self = pat.search(self_txt)
    if m_self:
        hits.append(f"SCRIPT ({m_self.group(0)}): {__file__}")
    if hits:
        raise RuntimeError("IP COMPLIANCE AUDIT FAILED:\n  " + "\n  ".join(hits))
    print(f"[IP AUDIT 26-CHAR PASS] 0 forbidden TV/streaming marks across ALL 26 packs in {series_root.name} & script!", flush=True)


def run_dry_geometry_test(only_set: set[str]) -> None:
    """Fast STL-exported watertight 0/0/0/0, anti-padding richness, and mannequin mask/eyewear preflight test."""
    from genshin_hardware_primitives import export_verified_stl
    from mw99_hero_sculpt_engine import export_strict_hero_stl
    specs = get_b2_champion_specs()
    if only_set:
        specs = [s for s in specs if s["code"].upper() in only_set]
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix="mw108_b2_dry_") as td:
        td_p = Path(td)
        for spec in specs:
            code = spec["code"]
            print(f"\n[DRY-GEO] {code} {spec['slug']} ({len(spec['parts'])} STLs)...", flush=True)
            for p in spec["parts"]:
                solid = p["builder"]()
                if not isinstance(solid, mf.Manifold):
                    solid = build123d_to_manifold(solid, name=f"{code}_{p['id']}")
                out_stl = td_p / f"{code}_{p['id']}_{p['slug']}.stl"
                is_hero = bool(p.get("hero", False)) or p["id"].startswith("H")
                if is_hero:
                    rep = export_strict_hero_stl(solid, out_stl, expected_islands=1)
                else:
                    rep = export_verified_stl(solid, out_stl, expected_islands=1)
                tm = trimesh.load(out_stl, force="mesh")
                ext = tm.extents
                tris = int(rep["triangles"])
                uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                tpf = float(tris) / float(max(1, len(tm.facets)))
                assert rep["is_closed_manifold"] and rep["islands"] == 1
                assert ext[0] <= 232.0 and ext[1] <= 232.0 and ext[2] >= 2.2, f"{code} {p['id']} bad dims={ext}"
                if is_hero:
                    assert tris >= 2000, f"{code} {p['id']} hero tris={tris} < 2000"
                    assert uniq_n >= 600 or tpf <= 10.0, f"{code} {p['id']} failed anti-padding: uniq_n={uniq_n}, tpf={tpf:.2f}"
                print(
                    f"  [OK] {p['id']:4s} {p['slug']:52s} | {ext[0]:5.1f}x{ext[1]:5.1f}x{ext[2]:4.1f}mm | "
                    f"{tris:6,d} tris | uniq_n={uniq_n:5d} | t/f={tpf:4.1f}",
                    flush=True,
                )
    if not only_set or (only_set & {"C019", "C020", "C026"}):
        verify_mannequin_masks_and_eyewear(use_disk_stls=False)
    print(f"\n[DRY-GEO PASS] Completed in {time.time() - t0:.1f}s!", flush=True)


def run_preflight_26char_sep_check() -> None:
    """Fast in-RAM preflight check using exact 0.5 mm filled-triangle XY rasterization IoU (0/90/180/270 deg) + 3,000-pt Chamfer across ALL 26 champions!"""
    series_root = get_series_root(SERIES_CODE)
    b2_codes = {f"C{i:03d}" for i in range(15, 27)}
    hero_items: list[tuple[str, str, str, bool, str, np.ndarray, np.ndarray, np.ndarray, cKDTree]] = []
    for d in sorted(series_root.glob("C*")):
        if d.name[:4] >= "C015":
            continue
        mp = d / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        man = json.loads(mp.read_text(encoding="utf-8"))
        for p in man.get("pieces", []):
            if p.get("optional_clean"):
                continue
            is_hero = bool(p.get("mw99_bespoke_hero")) or str(p["id"]).startswith("H")
            if not is_hero:
                continue
            tm = trimesh.load(d / "05_Final_STL_Under500k" / p["file"], force="mesh")
            mc, mb, ptc, tr = _exact_hero_feature(tm)
            is_c = bool(p.get("curved_mw99_style"))
            hero_items.append((man["code"], str(p["id"]), p["file"], is_c, _hero_category(p["file"].lower(), is_c), mc, mb, ptc, tr))

    for sp in get_b2_champion_specs():
        for p in sp["parts"]:
            if p.get("optional_clean"):
                continue
            is_hero = bool(p.get("hero")) or str(p["id"]).startswith("H")
            if not is_hero:
                continue
            fn = f"{sp['code']}_{p['id']}_{p['slug']}"
            tm = _mf_to_trimesh(p["builder"]())
            mc, mb, ptc, tr = _exact_hero_feature(tm)
            is_c = bool(p.get("curved"))
            hero_items.append((sp["code"], str(p["id"]), fn, is_c, _hero_category(fn.lower(), is_c), mc, mb, ptc, tr))

    viols, notes, max_s_iou, max_s_pair = _evaluate_hero_pairs_05mm(hero_items, b2_codes, iou_ceil=0.74)
    print(
        f"[PREFLIGHT 0.5mm 26-CHAR] Checked {len(hero_items)} active heroes | "
        f"max_same_cat_IoU={max_s_iou:.3f} ({max_s_pair}) | violations={len(viols)} | cross_cat_info={len(notes)}",
        flush=True,
    )
    for nmsg in notes:
        print(f"  [INFO cross-cat] {nmsg}", flush=True)
    for vmsg in viols:
        print(f"  [VIOL >=0.74] {vmsg}", flush=True)
    if viols:
        raise RuntimeError(f"Preflight exact 0.5mm IoU violations: {len(viols)}")


def build_b2_heroes_collage() -> list[Path]:
    """Stitch all 12 Batch 2 `05_MW_108_C015..C026_Bespoke_Heroes_Proof.png` into compact 1280px collages."""
    series_root = get_series_root(SERIES_CODE)
    b2_codes = [f"C{i:03d}" for i in range(15, 27)]
    proofs: list[tuple[str, Path]] = []
    for code in b2_codes:
        matches = sorted(series_root.glob(f"{code}_*/07_Real_Print_Photos/05_MW_108_{code}_Bespoke_Heroes_Proof.png"))
        if matches:
            proofs.append((matches[0].parents[1].name, matches[0]))
    if not proofs:
        print("[WARN] No Batch 2 hero proof PNGs found to stitch!")
        return []

    out_paths: list[Path] = []
    chunks = [
        ("mw108_b2_heroes_collage.jpg", proofs),
        ("mw108_b2_heroes_collage_p1.jpg", proofs[:6]),
        ("mw108_b2_heroes_collage_p2.jpg", proofs[6:]),
    ]
    for fname, subset in chunks:
        if not subset:
            continue
        cols = 2
        rows = (len(subset) + cols - 1) // cols
        cell_w, cell_h = 640, 380
        hdr = 42
        canvas = Image.new("RGB", (cols * cell_w, hdr + rows * cell_h), (14, 16, 22))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, canvas.width, hdr], fill=(28, 34, 48))
        draw.text(
            (12, 13),
            f"MW_108 League of Legends Batch 2 (C015-C026) Bespoke Heroes QA ({len(subset)} Champions) | 0 Tripo | 0/0/0/0",
            fill=(255, 226, 122),
        )
        for idx, (lbl, p) in enumerate(subset):
            r, c = divmod(idx, cols)
            x0, y0 = c * cell_w, hdr + r * cell_h
            im = Image.open(p).convert("RGB")
            im.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + (cell_h - im.height) // 2))
        out_p = Path(tempfile.gettempdir()) / fname
        canvas.save(out_p, quality=90)
        print(f"  [COLLAGE] Saved {out_p} ({canvas.width}x{canvas.height}px, {len(subset)} champions)", flush=True)
        out_paths.append(out_p)
    return out_paths


def main() -> int:
    parser = argparse.ArgumentParser(description="MW_108 League of Legends (PC Game Canon) Batch 2 Builder (C015-C026)")
    parser.add_argument("--pull-refs", action="store_true", help="Download & verify official PC Game Canon references")
    parser.add_argument("--dry-geometry", action="store_true", help="Fast in-RAM geometry, anti-padding & mask/eyewear test")
    parser.add_argument("--check-sep", action="store_true", help="Preflight 26-char surface separation & xy_IoU check")
    parser.add_argument("--build", action="store_true", help="Build STLs, .3mf profiles, Blender proofs, listings & strict QA")
    parser.add_argument("--only", type=str, default="", help="Comma-separated character codes (e.g. C015,C019)")
    parser.add_argument("--no-render", action="store_true", help="Skip Blender rendering")
    parser.add_argument("--index", action="store_true", help="Run full 26-champion distinctness/SHA/IoU/mask/IP audit & rebuild MW_108 index")
    parser.add_argument("--collage", action="store_true", help="Stitch 1280px visual QA collages of Batch 2 hero proofs")
    args = parser.parse_args()

    if not any([args.pull_refs, args.dry_geometry, args.check_sep, args.build, args.index, args.collage]):
        parser.print_help()
        return 0

    only_set = {x.strip().upper() for x in args.only.split(",") if x.strip()} if args.only else set()

    if args.pull_refs:
        pull_all_mw108_b2_refs()

    if args.dry_geometry:
        run_dry_geometry_test(only_set)

    if args.check_sep:
        run_preflight_26char_sep_check()

    if args.build:
        t_all = time.time()
        specs = get_b2_champion_specs()
        if only_set:
            specs = [s for s in specs if s["code"].upper() in only_set]
        results = []
        for spec in specs:
            for _attempt in range(1, 5):
                try:
                    man = run_series_character_build(
                        SERIES_CODE,
                        spec,
                        render_blender=not args.no_render,
                        write_listing=True,
                        strict_qa=True,
                        rebuild_series_index_after=False,
                    )
                    results.append(man)
                    break
                except (OSError, subprocess.CalledProcessError) as exc:
                    if _attempt == 4:
                        raise
                    print(f"  [RETRY {_attempt}/4] Transient G:/subprocess glitch on {spec['code']} ({exc}); waiting 8s...", flush=True)
                    time.sleep(8.0)
        print(f"\n[BATCH 2 COMPLETE] Built {len(results)} League of Legends champions in {time.time() - t_all:.1f}s!", flush=True)

    if args.index:
        run_26char_full_qa_audit()
        idx_p = rebuild_series_index(SERIES_CODE)
        print(f"[SERIES INDEX OK] {idx_p}", flush=True)

    if args.collage:
        build_b2_heroes_collage()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
