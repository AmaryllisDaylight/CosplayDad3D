#!/usr/bin/env python3
"""
`@CosplayDad3D` MW_108 — League of Legends (PC Game Canon ONLY) (`C001`–`C014`)
===============================================================================
Wave 3 Worker 3B — 100% Zero-Tripo, 100% Watertight 2-Manifold Procedural CAD.
Riot Games Legal Jibber Jabber (`GREEN_FREE_ONLY`):
  - 100% scratch-built parametric CAD (zero game asset rips).
  - 100% FREE Non-Commercial Download only (zero paywalls, zero resale).
  - Strictly Original PC Game Canon ONLY (Base / Default / Star Guardian /
    Spirit Blossom / K/DA / Coven).

Builds 14 canonical League of Legends champion accessory packs (`C001`–`C014`):
  - C001 Ahri       (Base / Star Guardian / K/DA)       [Flagged: 9 plush tails]
  - C002 Lux        (Base Demacian / Star Guardian)
  - C003 Jinx       (Default PC Game Canon)             [Asym Zaun Aviator Goggles IPD=64mm]
  - C004 Caitlyn    (Default Piltover Sheriff Canon)    [Curved Top-Hat Cog-Goggle Crest]
  - C005 Vi         (Default Piltover Enforcer Canon)   [Wide-Rim Brass Goggles; Flagged: Atlas Gauntlets]
  - C006 Akali      (Base / K/DA ALL OUT)               [Mannequin Half-Mask H01a/H01b +2 genus]
  - C007 Seraphine  (Base / K/DA)                       [Star-Wing Headphone Earcups]
  - C008 Jhin       (The Virtuoso — Default)            [Mannequin Asym Theater Mask H01a/H01b +2 genus]
  - C009 Yone       (Default / Spirit Blossom)          [Mannequin Azakana Half-Mask H01a/H01b +2 genus]
  - C010 Kindred    (Lamb & Wolf — Default)             [Mannequin Lamb Mask H01a/H01b +2 genus]
  - C011 Viego      (The Ruined King — Default)         [Floating 3-Spire Ruined Crown Headband]
  - C012 Kai'Sa     (Base / K/DA)                       [Curved Void-Shell & Cyber Visor IPD=64mm]
  - C013 Evelynn    (K/DA ALL OUT / Coven)              [K/DA Diamond Sunglasses + Coven Thorn Crown]
  - C014 Gwen       (The Hallowed Seamstress — Default) [Scissor-Bow Hair Crowns + Pin-Cushion Brooch]

Usage:
    python scripts/mw108_lol_c001_c014.py --pull-refs
    python scripts/mw108_lol_c001_c014.py --build [--only C001,C008] [--no-render]
    python scripts/mw108_lol_c001_c014.py --index
    python scripts/mw108_lol_c001_c014.py --collage
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import re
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
    make_chamfered_faction_badge,
    make_dog_tag_or_keychain_fob,
    make_kunai_or_holster_clip,
    make_tactical_headphone_cup,
    make_tactical_qr_buckle,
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
    make_mw99_rear_bridge_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    mirror_loop_L_to_R,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_108"
WIKI_API_LOL = "https://wiki.leagueoflegends.com/en-us/api.php"
CDRAGON_BASE = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default/assets/characters"


# ===========================================================================
# 1. CANONICAL PC GAME REFERENCE PULLER (Official Riot Wiki + CommunityDragon)
# ===========================================================================
CHAMP_WIKI_FILES: dict[str, list[tuple[str, str]]] = {
    "C001": [
        ("render_base", "File:Ahri_Render.png"),
        ("star_guardian", "File:Ahri_StarGuardianSkin.jpg"),
        ("kda_all_out", "File:Ahri_KDAALLOUTSkin.jpg"),
    ],
    "C002": [
        ("render_base", "File:Lux_Render.png"),
        ("star_guardian", "File:Lux_StarGuardianSkin.jpg"),
    ],
    "C003": [
        ("render_base", "File:Jinx_Render.png"),
        ("original_splash", "File:Jinx_OriginalSkin.jpg"),
    ],
    "C004": [
        ("render_base", "File:Caitlyn_Render.png"),
        ("original_splash", "File:Caitlyn_OriginalSkin.jpg"),
    ],
    "C005": [
        ("render_base", "File:Vi_Render.png"),
        ("original_splash", "File:Vi_OriginalSkin.jpg"),
    ],
    "C006": [
        ("render_base", "File:Akali_Render.png"),
        ("kda_all_out", "File:Akali_KDAALLOUTSkin.jpg"),
    ],
    "C007": [
        ("render_base", "File:Seraphine_Render.png"),
        ("kda_superstar", "File:Seraphine_KDAALLOUTSuperstarSkin.jpg"),
        ("kda_rising", "File:Seraphine_KDAALLOUTRisingStarSkin.jpg"),
    ],
    "C008": [
        ("render_base", "File:Jhin_Render.png"),
        ("original_splash", "File:Jhin_OriginalSkin.jpg"),
    ],
    "C009": [
        ("render_base", "File:Yone_Render.png"),
        ("spirit_blossom", "File:Yone_SpiritBlossomSkin.jpg"),
    ],
    "C010": [
        ("render_base", "File:Kindred_Render.png"),
        ("original_splash", "File:Kindred_OriginalSkin.jpg"),
    ],
    "C011": [
        ("render_base", "File:Viego_Render.png"),
        ("original_splash", "File:Viego_OriginalSkin.jpg"),
    ],
    "C012": [
        ("render_base", "File:Kai'Sa_Render.png"),
        ("kda_all_out", "File:Kai'Sa_KDAALLOUTSkin.jpg"),
    ],
    "C013": [
        ("render_base", "File:Evelynn_Render.png"),
        ("kda_all_out", "File:Evelynn_KDAALLOUTSkin.jpg"),
        ("coven_skin", "File:Evelynn_CovenSkin.jpg"),
    ],
    "C014": [
        ("render_base", "File:Gwen_Render.png"),
        ("original_splash", "File:Gwen_OriginalSkin.jpg"),
    ],
}


def get_lol_ref_queries() -> list[CharacterRefQuery]:
    roster = [
        ("C001", "Ahri", "Ahri (The Nine-Tailed Fox)", "ahri"),
        ("C002", "Lux", "Lux (The Lady of Luminosity)", "lux"),
        ("C003", "Jinx", "Jinx (The Loose Cannon)", "jinx"),
        ("C004", "Caitlyn", "Caitlyn (The Sheriff of Piltover)", "caitlyn"),
        ("C005", "Vi", "Vi (The Piltover Enforcer)", "vi"),
        ("C006", "Akali", "Akali (The Rogue Assassin)", "akali"),
        ("C007", "Seraphine", "Seraphine (The Starry-Eyed Songstress)", "seraphine"),
        ("C008", "Jhin", "Jhin (The Virtuoso)", "jhin"),
        ("C009", "Yone", "Yone (The Unforgotten)", "yone"),
        ("C010", "Kindred", "Kindred (The Eternal Hunters)", "kindred"),
        ("C011", "Viego", "Viego (The Ruined King)", "viego"),
        ("C012", "KaiSa", "Kai'Sa (Daughter of the Void)", "kaisa"),
        ("C013", "Evelynn", "Evelynn (Agony's Embrace)", "evelynn"),
        ("C014", "Gwen", "Gwen (The Hallowed Seamstress)", "gwen"),
    ]
    queries: list[CharacterRefQuery] = []
    for code, slug, name, cd_key in roster:
        queries.append(
            CharacterRefQuery(
                code=code,
                slug=slug,
                name=name,
                search_terms=[f"__riot_game_canon_direct_{cd_key}__"],
                wiki_titles=[],
                direct_urls=[
                    ("base_centered", f"{CDRAGON_BASE}/{cd_key}/skins/base/images/{cd_key}_splash_centered_0.jpg"),
                    ("base_splash", f"{CDRAGON_BASE}/{cd_key}/skins/base/images/{cd_key}_splash_uncentered_0.jpg"),
                ],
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


def pull_all_mw108_refs() -> Path:
    proof_out = Path(tempfile.gettempdir()) / "mw108_lol_refs_proof.png"
    queries = get_lol_ref_queries()
    res = pull_series_references(SERIES_CODE, queries, proof_out=proof_out, max_imgs_per_char=4)
    series_root = get_series_root(SERIES_CODE)

    if all(r.get("status") == "FOUND" for r in res.values()):
        miss_log = series_root / "MISSING_REFERENCES_LOG.md"
        if miss_log.exists():
            miss_log.unlink()

    all_titles = [ft for items in CHAMP_WIKI_FILES.values() for _, ft in items]
    url_map = _resolve_riot_wiki_urls(all_titles)

    tiles: list[tuple[str, Path]] = []
    for q in queries:
        char_dir = series_root / f"{q.code}_{q.slug}_Accessories"
        ref_dir = char_dir / "01_Reference_Photos"
        src_p = ref_dir / "reference_sources.json"
        if not src_p.exists():
            continue
        meta = json.loads(src_p.read_text(encoding="utf-8"))
        images = list(meta.get("images", []))
        seen_sha = {im["sha256"] for im in images if im.get("sha256")}
        slug_l = re.sub(r"[^a-z0-9]+", "_", q.slug.lower()).strip("_")

        added = 0
        for kind_lbl, ft in CHAMP_WIKI_FILES.get(q.code, []):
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

        if added:
            meta["images"] = images
            atomic_write_text(src_p, json.dumps(meta, indent=2))
            print(f"  [WIKI+OK] MW_108-{q.code} {q.slug:12s} +{added} official Riot Wiki renders/skins (total={len(images)})", flush=True)

        splash_pick = images[0]
        render_pick = next((im for im in images if im.get("kind") == "render_base"), images[-1])
        for sm in (splash_pick, render_pick):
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
            f"MW_108 League of Legends (PC Game Canon ONLY) Reference Proof | {found_cnt}/14 Champions Verified",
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
# 2. SHARED MUSEUM-GRADE SCULPTING HELPERS (ZERO FLAT-SUBDIVISION PADDING!)
# ===========================================================================
def _poly_circle(cx: float, cy: float, rx: float, ry: float, n: int = 56) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _poly_scallop(cx: float, cy: float, r_base: float, amp: float, n_lobes: int, n_pts: int = 96) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    r = r_base + amp * np.cos(n_lobes * ang)
    return _ensure_ccw(np.column_stack([cx + r * np.cos(ang), cy + r * np.sin(ang)]))


def _poly_teardrop(w_half: float, h_top: float, h_bot: float, n: int = 44) -> np.ndarray:
    pts = [(0.0, h_top)]
    for ang in np.linspace(0.08, math.pi - 0.08, n // 2):
        s = ang / math.pi
        rad = w_half * (math.sin(ang) ** 0.85) * (0.35 + 0.88 * (s ** 0.55))
        y = h_top - (h_top + h_bot) * (0.5 * (1.0 - math.cos(ang)))
        pts.append((-rad, y))
    pts.append((0.0, -h_bot))
    for ang in reversed(np.linspace(0.08, math.pi - 0.08, n // 2)):
        s = ang / math.pi
        rad = w_half * (math.sin(ang) ** 0.85) * (0.35 + 0.88 * (s ** 0.55))
        y = h_top - (h_top + h_bot) * (0.5 * (1.0 - math.cos(ang)))
        pts.append((rad, y))
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _poly_emerald_oct(cx: float, cy: float, rx: float, ry: float, cut: float = 0.28) -> np.ndarray:
    dx, dy = rx * (1.0 - cut), ry * (1.0 - cut)
    pts = np.array([
        [cx - dx, cy - ry], [cx + dx, cy - ry],
        [cx + rx, cy - dy], [cx + rx, cy + dy],
        [cx + dx, cy + ry], [cx - dx, cy + ry],
        [cx - rx, cy + dy], [cx - rx, cy - dy],
    ], dtype=np.float64)
    return _ensure_ccw(pts)


def _ribbon_from_centerline(
    center_xy: list[tuple[float, float]] | np.ndarray,
    half_widths: list[float] | np.ndarray,
    profile_fn,
    n_s: int = 64,
    n_u: int = 24,
    z_base: float = -1.2,
    min_tip_w_mm: float = 0.8,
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
    """Seamless closed concave-fluted metallic bezel ring (zero end-seams, rich curved normals)."""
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
    g_out = g * 1.03
    g_mid = g * 0.76
    g_top = g * 0.48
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


def _revolved_cartridge(
    radius: float = 5.4, length: float = 38.0, n_seg: int = 36,
) -> mf.Manifold:
    """Revolved brass cartridge/shell cylinder lying horizontally along +Y, grounded on Z=0."""
    r = float(radius)
    L = float(length)
    # Profile in (R, Z_local): flanged rim -> extractor groove -> straight brass casing -> tapered shoulder -> ogive bullet nose
    prof = np.array([
        [0.0, 0.0],
        [r * 1.08, 0.0],
        [r * 1.08, 2.0],
        [r * 0.84, 2.5],
        [r * 0.84, 4.2],
        [r, 4.8],
        [r, 0.62 * L],
        [r * 0.86, 0.72 * L],
        [r * 0.82, 0.82 * L],
        [r * 0.62, 0.91 * L],
        [r * 0.32, 0.97 * L],
        [0.0, L],
    ], dtype=np.float64)
    cyl = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=n_seg)
    # Orient along +Y centered at Y=0, with centerline at Z = r
    return cyl.rotate([-90.0, 0.0, 0.0]).translate([0.0, -0.5 * L, r])


def _make_wearable_ring(
    inner_dia_mm: float = 20.0,
    band_w_mm: float = 7.5,
    band_thick_mm: float = 3.2,
    crest: mf.Manifold | None = None,
) -> mf.Manifold:
    """Adult wearable cosplay finger ring (prints flat Z=0, beveled comfort band)."""
    r_in = 0.5 * float(inner_dia_mm)
    r_out = r_in + float(band_thick_mm)
    bw = float(band_w_mm)
    b = min(0.85, 0.24 * band_thick_mm, 0.24 * bw)
    prof = np.array([
        [r_in + 0.35, 0.0],
        [r_out - b, 0.0],
        [r_out, b],
        [r_out, bw - b],
        [r_out - b, bw],
        [r_in + 0.35, bw],
        [r_in, bw - 0.55],
        [r_in, 0.55],
    ], dtype=np.float64)
    band = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=56)
    if crest is not None:
        band = band + crest
    return _ground_manifold(clip_flat_back(band, z_min=0.0), center_xy=True)


def _make_ornate_buckle_frame(
    webbing_w_mm: float = 25.0,
    outer_w_mm: float = 52.0,
    outer_h_mm: float = 42.0,
    z_thick: float = 7.4,
    bevel: float = 1.25,
    center_motif: mf.Manifold | None = None,
    corner_beads: bool = True,
) -> mf.Manifold:
    """Reusable sculpted ornate cosplay belt buckle frame with twin beveled webbing slots."""
    hw, hh = 0.5 * outer_w_mm, 0.5 * outer_h_mm
    c = 5.5
    pts = np.array([
        [-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c],
        [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c],
    ], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=z_thick, bevel=bevel, bot_bevel=0.35, name="orn_buckle_body")
    slot_x = 0.52 * hw
    s_l = _beveled_slot_cutter(5.6, webbing_w_mm + 1.4, 0.0, z_thick, flare=0.85, cx=-slot_x, cy=0.0)
    s_r = _beveled_slot_cutter(5.6, webbing_w_mm + 1.4, 0.0, z_thick, flare=0.85, cx=slot_x, cy=0.0)
    parts = [body - (s_l + s_r)]
    # Raised inner border scroll ribs along top/bottom rails
    for sy in (-1.0, 1.0):
        parts.append(_chamfered_box(0.76 * outer_w_mm, 3.2, 1.6, bevel=0.45, cx=0.0, cy=sy * (hh - 3.6), z0=z_thick - 0.6))
    if corner_beads:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                parts.append(
                    make_domed_bead_mm(
                        sx * (hw - 4.4), sy * (hh - 4.4), 2.3, 2.3,
                        z_base=z_thick - 2.0, z_foot=z_thick - 0.3, z_peak=z_thick + 1.25, n_ang=22, n_rad=8,
                    )
                )
    if center_motif is not None:
        parts.append(center_motif)
    return _ground_manifold(clip_flat_back(union_all(parts), z_min=0.0), center_xy=True)


def _make_drop_pendant_charm(
    w_mm: float = 20.0,
    h_mm: float = 34.0,
    z_thick: float = 6.2,
    fluted: bool = True,
) -> mf.Manifold:
    """Sculpted faceted/fluted teardrop pendant bead with reinforced top jump-ring eyelet."""
    hw = 0.5 * w_mm
    ht, hb = 0.55 * h_mm, 0.45 * h_mm
    td = _poly_teardrop(hw, ht, hb, n=44)
    base = _beveled_poly(td, z_thick=z_thick - 0.8, bevel=1.8, bot_bevel=0.35, center_peak_add=0.9, name="drop_body")
    parts = [base]
    if fluted:
        # Swept C^2 medial keel highlight & flanking petal flutes
        spine_xy = [(0.0, -0.78 * hb), (0.0, -0.20 * hb), (0.0, 0.35 * ht), (0.0, 0.82 * ht)]
        spine_hw = [1.4, 3.2, 2.8, 1.1]
        parts.append(
            _ribbon_from_centerline(
                spine_xy, spine_hw,
                prof_baroque_keel(z_foot=z_thick - 2.2, z_peak_fn=z_thick + 1.2, sharpness=0.68),
                n_s=36, n_u=18, z_base=0.4, name="drop_keel",
            )
        )
        bead = make_domed_bead_mm(0.0, -0.14 * hb, 0.36 * hw, 0.42 * hw, z_base=1.6, z_foot=z_thick - 0.8, z_peak=z_thick + 1.6, n_ang=26, n_rad=9)
        parts.append(bead)
    eye = make_jump_ring_eyelet(0.0, ht + 2.4, outer_r=4.2, hole_r=1.9, z_base=0.0, z_top=3.8, bevel=0.65, n_seg=36)
    neck = _chamfered_box(5.0, 5.2, 3.8, bevel=0.55, cx=0.0, cy=ht - 0.8, z0=0.0)
    parts.extend([eye, neck])
    return _ground_manifold(clip_flat_back(union_all(parts), z_min=0.0), center_xy=True)


def _build_custom_mannequin_mask(
    outer_ccw: np.ndarray,
    eye_cutouts: list[np.ndarray],
    relief_parts: list[mf.Manifold],
    groove_cuts: list[mf.Manifold] | None = None,
    shell_thick_mm: float = 5.0,
    r_horiz: float = 78.5,
    r_vert: float = 128.0,
    bridges: list[tuple[float, float, float, float, float, str]] | None = None,
    with_rig: bool = True,
    max_edge_mm: float = 2.0,
) -> mf.Manifold:
    """
    Universal symmetrical OR asymmetrical mannequin-fitted mask builder (`IPD=64mm`,
    `r_horiz=78.5, r_vert=128.0`) with strict +1 topological genus per bridge
    (`genus(rigged) == genus(clean) + len(bridges)`).
    """
    thick = max(4.4, float(shell_thick_mm))
    outer_sub = _subdivide_polygon(_ensure_ccw(outer_ccw), max_edge=2.6)
    bev_top = min(1.8, 0.36 * thick)
    bev_bot = 0.55
    r_bot = _offset_polygon_inward(outer_sub, bev_bot)
    r_top = _offset_polygon_inward(outer_sub, bev_top)
    c_xy = outer_sub.mean(axis=0)
    shell = make_prism_from_rings(
        rings_xy=[r_bot, outer_sub, outer_sub, r_top],
        rings_z=[0.0, bev_bot, thick - bev_top, thick],
        close_bot_pt=[float(c_xy[0]), float(c_xy[1]), 0.0],
        close_top_pt=[float(c_xy[0]), float(c_xy[1]), thick + 0.35],
        name="custom_mask_shell",
    )
    flat = union_all([shell] + relief_parts) if relief_parts else shell

    if groove_cuts:
        flat = flat - union_all(groove_cuts)

    # Cut beveled eye apertures (flared front bevel + smooth inner comfort bevel)
    if eye_cutouts:
        cuts = []
        for idx, raw_eye in enumerate(eye_cutouts):
            ep = _subdivide_polygon(_ensure_ccw(np.asarray(raw_eye, dtype=np.float64)), max_edge=2.0)
            ec = ep.mean(axis=0)
            ep_front = ec + 1.13 * (ep - ec)
            ep_back = ec + 1.06 * (ep - ec)
            cuts.append(
                make_prism_from_rings(
                    rings_xy=[ep_back, ep, ep, ep_front, ep_front],
                    rings_z=[-1.5, 0.65, thick - 1.1, thick + 0.7, thick + 8.0],
                    close_bot_pt=[float(ec[0]), float(ec[1]), -1.5],
                    close_top_pt=[float(ec[0]), float(ec[1]), thick + 8.0],
                    name=f"eye_ap_{idx}",
                )
            )
        flat = flat - union_all(cuts)

    flat = clip_flat_back_mm(flat)

    if with_rig and bridges:
        base_embed = min(1.45, 0.32 * thick)
        br_solids = [
            _make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=base_embed)
            for (cx, cy, tw, th, ln, ax) in bridges
        ]
        flat = union_all([flat] + br_solids)

    return apply_mw99_dome_wrap(flat, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


# ===========================================================================
# 3. BESPOKE CHAMPION CAD BUILDERS (C001 .. C014)
# ===========================================================================

# ---------------------------------------------------------------------------
# C001: AHRI — The Nine-Tailed Fox (Base / Star Guardian / K/DA Game Canon)
# ---------------------------------------------------------------------------
def build_c001_h01_ahri_starguardian_tiara() -> mf.Manifold:
    """Curved Star-Guardian crystal-tiara hairpiece with fox-ear crystal crests & 5-pt star."""
    half_w = 76.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 4.6 - 1.3 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
            n_s=96, n_u=24, z_base=-1.0, name="ahri_tiara_band",
        )
    )
    # Swept fox-ear-inspired twin outer Star-Guardian filigree arches (Right side, mirrored)
    a1_c = [(9.0, 26.0), (22.0, 36.0), (38.0, 31.0), (54.0, 19.0), (68.0, 6.5)]
    a1_hw = [2.8, 3.6, 3.0, 2.5, 2.0]
    arch_r = _ribbon_from_centerline(a1_c, a1_hw, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.2, sharpness=0.65), n_s=64, n_u=22, name="ahri_arch_r")

    # Twin swept crystal ear-fin blades flanking the central star
    fin_c = [(16.0, 11.0), (24.0, 24.0), (30.0, 42.0), (22.0, 49.0)]
    fin_hw = [3.6, 5.2, 3.4, 0.9]
    fin_r = _ribbon_from_centerline(fin_c, fin_hw, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.8, ridge_u=0.45), n_s=48, n_u=22, name="ahri_fin_r")

    # Flanking crystal gems & scroll ties
    tie1 = _beveled_bar_2d((22.0, 8.5), (24.0, 35.0), width=4.2, z_thick=4.8, bevel=0.75)
    tie2 = _beveled_bar_2d((44.0, 6.0), (38.0, 30.0), width=3.8, z_thick=4.6, bevel=0.70)
    gem_side = make_beveled_diamond_bezel_mm(38.0, 22.0, 5.8, 8.2, 4.0, 5.8, 2.2, 3.2, z_base=0.0, z_skirt=2.0, z_ridge=5.8, z_groove=3.8)
    gem_side_c = make_faceted_diamond_gem_mm(38.0, 22.0, 2.2, 3.2, z_base=2.2, z_girdle=4.6, z_apex=6.9)
    pearls_r = union_all([
        make_domed_bead_mm(px, py, 2.5, 2.5, z_base=0.0, z_foot=2.4, z_peak=5.9, n_ang=22, n_rad=8)
        for (px, py) in [(16.0, 8.5), (32.0, 7.0), (50.0, 5.0), (24.0, 36.0), (52.0, 19.5)]
    ])

    # Central Star Guardian 5-point faceted star nestled in a pierced crescent-heart cradle!
    cradle_a = np.linspace(math.radians(-115.0), math.radians(115.0), 13)
    cr_c = [(16.5 * math.cos(-0.5 * math.pi + a), 26.0 + 16.5 * math.sin(-0.5 * math.pi + a)) for a in cradle_a]
    cr_hw = [3.6 * (1.0 - 0.72 * (abs(a) / math.radians(115.0)) ** 1.4) + 0.9 for a in cradle_a]
    cradle = _ribbon_from_centerline(cr_c, cr_hw, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.68), n_s=64, n_u=22, name="ahri_cradle")
    star_ctr = make_radial_star_mm(0.0, 27.5, n_points=5, r_outer_even=15.5, r_outer_odd=15.5, r_valley=6.4, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.8, phase_deg=90.0, name="ahri_sg_star")
    star_stem = _beveled_bar_2d((0.0, 8.0), (0.0, 27.0), width=5.6, z_thick=5.2, bevel=0.8)
    ctr_gem = _faceted_emerald_gem(0.0, 11.5, 4.6, 6.2, z_base=1.8, z_girdle=5.2, z_table=7.8, name="ahri_brow_gem")

    flat = clip_flat_back_mm(union_all([
        band, cradle, star_ctr, star_stem, ctr_gem,
        mirror_x_union(union_all([arch_r, fin_r, tie1, tie2, gem_side, gem_side_c, pearls_r])),
    ]))
    xb = 48.0
    yb = 9.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 9.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c001_h02_ahri_spiritorb_brooch() -> mf.Manifold:
    """Faceted Spirit-Orb 4-point star chest brooch with Ionian scroll frame & cabochon orb."""
    # Concave-fluted circular halo bezel ring framing the high-dome Spirit Orb
    outer_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=19.0, r_out=26.5, z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.0, n_seg=72, n_u=24, name="ahri_orb_ring")
    inner_cup = _beveled_poly(_poly_circle(0.0, 0.0, 21.0, 21.0, n=56), z_thick=4.6, bevel=0.9, name="ahri_orb_floor")
    # High-dome faceted/cabochon Spirit Orb centerpiece with deep V-groove separation!
    orb_dome = make_domed_bead_mm(0.0, 0.0, 15.8, 15.8, z_base=2.8, z_foot=4.8, z_peak=11.4, n_ang=48, n_rad=14, name="ahri_spirit_orb")
    # 4 sweeping cardinal faceted star blades radiating from the Spirit Orb bezel
    star4 = make_orthogonal_4pt_star_mm(0.0, 0.0, rx_arm=34.0, ry_top=38.0, ry_bot=40.0, vx_val=14.0, vy_val=14.0, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.2, name="ahri_4pt_star")
    # Swept Ionian foxfire flame-scrolls embracing left & right flanks (mirrored C^2 ribbons)
    scr_c = [(23.0, -18.0), (31.0, -8.0), (33.0, 7.0), (26.0, 22.0), (14.0, 30.0)]
    scr_hw = [2.4, 3.8, 3.4, 2.8, 1.4]
    scroll_r = _ribbon_from_centerline(scr_c, scr_hw, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.62), n_s=56, n_u=22, name="ahri_brooch_scr")
    # 4 diagonal domed pearl finials + bottom pendant bail
    beads = union_all([
        make_domed_bead_mm(22.5 * math.cos(math.radians(a)), 22.5 * math.sin(math.radians(a)), 3.2, 3.2, z_base=0.0, z_foot=3.2, z_peak=7.8, n_ang=24, n_rad=9)
        for a in (45.0, 135.0, 225.0, 315.0)
    ])
    bail = make_jump_ring_eyelet(0.0, -40.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.2, bevel=0.75, n_seg=36)

    body = clip_flat_back(union_all([inner_cup, outer_ring, star4, orb_dome, mirror_x_union(scroll_r), beads, bail]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 16.0), (0.0, -16.0)])
    return _ground_manifold(body, center_xy=True)


def build_c001_h03_ahri_ionian_waist_plaque() -> mf.Manifold:
    """Ionian filigree ribbon-clasp waist plaque with interlocking C^2 scrolls & multi-gem bezels."""
    # Backing heraldic waist sash plate
    back_pts = _ensure_ccw(np.array([
        [0.0, 26.0], [-22.0, 21.0], [-48.0, 14.0], [-55.0, 0.0],
        [-48.0, -14.0], [-22.0, -21.0], [0.0, -26.0],
        [22.0, -21.0], [48.0, -14.0], [55.0, 0.0], [48.0, 14.0], [22.0, 21.0],
    ], dtype=np.float64))
    plate = _beveled_poly(back_pts, z_thick=4.6, bevel=1.35, bot_bevel=0.35, name="ahri_waist_plate")

    # Continuous mirrored upper & lower C^2 Ionian knot ribbons
    top_L = [(-50.0, 4.0), (-38.0, 15.0), (-20.0, 18.0), (-8.0, 11.0), (0.0, 20.0)]
    top_hw = [2.2, 3.6, 3.8, 3.2, 4.0]
    top_full_c = mirror_loop_L_to_R(top_L)
    top_full_hw = np.concatenate([top_hw, top_hw[:-1][::-1]])
    top_rib = _ribbon_from_centerline(top_full_c, top_full_hw, prof_concave_fluted_band(z_foot=2.4, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.8), n_s=96, n_u=24, name="ahri_waist_top_rib")

    bot_L = [(-50.0, -4.0), (-38.0, -15.0), (-20.0, -18.0), (-8.0, -11.0), (0.0, -20.0)]
    bot_full_c = mirror_loop_L_to_R(bot_L)
    bot_rib = _ribbon_from_centerline(bot_full_c, top_full_hw, prof_concave_fluted_band(z_foot=2.4, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.8), n_s=96, n_u=24, name="ahri_waist_bot_rib")

    # Central deep V-groove diamond bezel & emerald-cut crystal + flanking kite gems & pearls
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 16.5, 22.0, 12.2, 16.5, 7.6, 10.6, z_base=0.0, z_skirt=3.2, z_ridge=8.2, z_groove=5.0)
    ctr_gem = _faceted_emerald_gem(0.0, 0.0, 6.8, 9.6, z_base=3.4, z_girdle=6.4, z_table=10.0, name="ahri_waist_gem")
    side_bez = make_beveled_diamond_bezel_mm(32.0, 0.0, 10.0, 11.5, 7.0, 8.2, 4.2, 5.0, z_base=0.0, z_skirt=3.0, z_ridge=7.6, z_groove=4.8)
    side_gem = make_faceted_diamond_gem_mm(32.0, 0.0, 4.2, 5.0, z_base=3.2, z_girdle=6.0, z_apex=8.8)
    pearls = union_all([
        make_domed_bead_mm(sx * px, sy * py, 2.6, 2.6, z_base=2.2, z_foot=4.6, z_peak=7.8, n_ang=22, n_rad=8)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for (px, py) in [(17.0, 13.0), (45.0, 6.5)]
    ])

    body = clip_flat_back(union_all([plate, top_rib, bot_rib, ctr_bez, ctr_gem, mirror_x_union(side_bez + side_gem), pearls]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=34.0, brooch_axis="x", magnets_xy=[(-28.0, 0.0, 8.2), (28.0, 0.0, 8.2)], stitches_xy=[(-40.0, 0.0), (40.0, 0.0)])
    return _ground_manifold(body, center_xy=True)


def build_c001_p01_fox_charm_hairpin() -> mf.Manifold:
    """Geometric Ionian fox-mask hairpin charm with faceted ears & hidden rear hair-clip tunnel."""
    fox_pts = _ensure_ccw(np.array([
        [0.0, -21.0], [16.5, -3.0], [19.0, 12.0], [12.5, 24.0],
        [4.5, 13.5], [0.0, 15.5], [-4.5, 13.5], [-12.5, 24.0], [-19.0, 12.0], [-16.5, -3.0],
    ], dtype=np.float64))
    body = _beveled_poly(fox_pts, z_thick=5.8, bevel=1.4, bot_bevel=0.35, center_peak_add=0.7, name="ahri_fox_pin")
    ear_in_r = _beveled_poly(np.array([[7.5, 12.0], [14.5, 11.0], [11.8, 19.5]], dtype=np.float64), z_thick=2.2, bevel=0.4, z_base=4.5, bot_bevel=0.0, name="fox_ear_cut")
    brow_star = make_orthogonal_4pt_star_mm(0.0, 4.0, 6.2, 8.0, 8.0, 2.2, 2.2, z_base=3.0, z_skirt=5.2, z_valley=6.4, z_apex=8.2)
    cheek_r = make_domed_bead_mm(9.0, -3.0, 2.4, 2.4, z_base=3.0, z_foot=5.4, z_peak=7.2, n_ang=20, n_rad=7)
    m = clip_flat_back((body - mirror_x_union(ear_in_r)) + brow_star + mirror_x_union(cheek_r), z_min=0.0)
    m = _apply_safe_rear_mount(m, mount="hair_clip", w_mm=38.0, h_mm=44.0, z_floor_avail=4.8, cy_hint=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c001_p02_ionian_belt_buckle() -> mf.Manifold:
    ctr = (
        make_beveled_diamond_bezel_mm(0.0, 0.0, 9.5, 13.5, 6.6, 9.4, 3.6, 5.4, z_base=4.0, z_skirt=6.6, z_ridge=9.0, z_groove=6.8)
        + make_faceted_diamond_gem_mm(0.0, 0.0, 3.5, 5.2, z_base=5.2, z_girdle=7.6, z_apex=9.8)
    )
    return _make_ornate_buckle_frame(webbing_w_mm=25.0, outer_w_mm=56.0, outer_h_mm=42.0, z_thick=7.4, center_motif=ctr)


def build_c001_p04_ionian_sleeve_cuff_clasp() -> mf.Manifold:
    """Ornate Ionian sleeve-ribbon brooch clasp with C^2 scroll frame & faceted foxfire gem."""
    back = _beveled_poly(_poly_emerald_oct(0.0, 0.0, 29.0, 21.0, cut=0.28), z_thick=5.2, bevel=1.35, bot_bevel=0.35, name="ahri_slv_back")
    rib_top = _ribbon_from_centerline([(-24.0, 10.0), (-10.0, 16.0), (10.0, 16.0), (24.0, 10.0)], [2.2, 3.0, 3.0, 2.2], prof_concave_fluted_band(z_foot=3.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.8), n_s=48, n_u=18, z_base=2.0, name="ahri_slv_rib")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 14.5, 8.2, 10.4, 4.8, 6.4, z_base=2.2, z_skirt=5.0, z_ridge=8.6, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 6.2, z_base=3.8, z_girdle=6.8, z_apex=9.6)
    m = clip_flat_back(back + rib_top + rib_top.mirror([0.0, 1.0, 0.0]) + bez + gem, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c001_p05_kda_star_collar_medallion() -> mf.Manifold:
    """Scalloped 8-point Star Guardian & K/DA collar crest medallion."""
    base = _beveled_poly(_poly_scallop(0.0, 0.0, 27.0, 2.6, n_lobes=8, n_pts=72), z_thick=5.4, bevel=1.4, bot_bevel=0.35, name="ahri_med_base")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=15.0, r_out=20.5, z_foot=3.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.8, n_seg=60, n_u=18, name="ahri_med_ring")
    star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=20.5, r_outer_odd=14.0, r_valley=7.0, z_base=2.6, z_skirt=5.4, z_valley=7.2, z_apex=9.8)
    m = clip_flat_back(base + ring + star, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C002: LUX — The Lady of Luminosity (Base Demacian / Star Guardian Game Canon)
# ---------------------------------------------------------------------------
def build_c002_h01_lux_demacian_pauldron() -> mf.Manifold:
    """Curved Demacian winged-light shoulder pauldron with 3-tier swept acanthus wings & sunburst."""
    # Stepped Demacian shoulder armor base plate (high-res smooth oval-shield dome contour)
    base_pts = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 50.0], [-28.0, 44.0], [-56.0, 24.0], [-66.0, -8.0],
        [-50.0, -38.0], [-20.0, -48.0], [0.0, -52.0],
        [20.0, -48.0], [50.0, -38.0], [66.0, -8.0], [56.0, 24.0], [28.0, 44.0],
    ], dtype=np.float64)), max_edge=2.8)
    plate = _beveled_poly(base_pts, z_thick=5.4, bevel=1.8, bot_bevel=0.45, center_peak_add=0.6, name="lux_pauldron_base")

    # Swept 3-feather Demacian wing lamellae radiating outward (Right half mirrored across X=0)
    wings_r: list[mf.Manifold] = []
    feathers = [
        ([(8.0, 22.0), (28.0, 30.0), (50.0, 28.0), (68.0, 14.0)], [5.2, 7.6, 6.4, 1.4], 9.2),
        ([(10.0, 2.0), (30.0, 8.0), (52.0, 3.0), (69.0, -14.0)], [5.0, 7.2, 6.0, 1.4], 8.6),
        ([(8.0, -18.0), (26.0, -14.0), (44.0, -22.0), (56.0, -38.0)], [4.6, 6.4, 5.2, 1.4], 8.0),
    ]
    for idx, (c_xy, hws, zpk) in enumerate(feathers):
        wings_r.append(
            _ribbon_from_centerline(
                c_xy, hws,
                prof_acanthus_blade(z_foot_L=3.0, z_foot_R=3.0, z_peak_fn=zpk, ridge_u=0.42),
                n_s=52, n_u=22, z_base=0.4, name=f"lux_wing_f{idx}",
            )
        )

    # Concave-fluted top collar trim arch + central Demacian 8-point sunburst diamond medallion
    rim_L = [(-56.0, 22.0), (-36.0, 38.0), (-16.0, 44.0), (0.0, 46.0)]
    rim_c = mirror_loop_L_to_R(rim_L)
    rim_hw = np.array([3.0, 4.0, 4.4, 4.8, 4.4, 4.0, 3.0])
    rim_band = _ribbon_from_centerline(rim_c, rim_hw, prof_concave_fluted_band(z_foot=2.6, z_rim_in=8.0, z_rim_out=8.4, z_floor=6.0), n_s=72, n_u=22, name="lux_pauldron_rim")

    sun_star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=24.0, r_outer_odd=16.5, r_valley=9.0, z_base=2.0, z_skirt=5.4, z_valley=7.6, z_apex=10.8, name="lux_pauldron_star")
    ctr_gem = _faceted_emerald_gem(0.0, 0.0, 5.6, 7.4, z_base=4.8, z_girdle=8.4, z_table=11.6, name="lux_pauldron_gem")
    rivets = union_all([
        make_domed_bead_mm(sx * rx, ry, 2.8, 2.8, z_base=2.0, z_foot=5.2, z_peak=8.2, n_ang=22, n_rad=8)
        for sx in (-1.0, 1.0) for (rx, ry) in [(22.0, -34.0), (42.0, -24.0)]
    ])

    flat = clip_flat_back_mm(union_all([plate, rim_band, sun_star, ctr_gem, rivets, mirror_x_union(union_all(wings_r))]))
    brs = [
        _make_clean_underside_bridge(-36.0, 0.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(36.0, 0.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def build_c002_h02_lux_demacian_breastplate_crest() -> mf.Manifold:
    """Faceted 8-point Demacian breastplate diamond crest with winged frame & prismatic gem."""
    shield_pts = _ensure_ccw(np.array([
        [0.0, 47.0], [-20.0, 32.0], [-36.0, 8.0], [-26.0, -24.0], [0.0, -47.0],
        [26.0, -24.0], [36.0, 8.0], [20.0, 32.0],
    ], dtype=np.float64))
    frame_back = _beveled_poly(shield_pts, z_thick=5.2, bevel=1.6, bot_bevel=0.35, name="lux_crest_back")
    # Swept sculpted winged filigree framing the upper breastplate crest
    w1_c = [(10.0, 14.0), (24.0, 24.0), (38.0, 28.0), (43.0, 18.0)]
    w1_hw = [3.4, 5.0, 4.2, 1.2]
    w2_c = [(14.0, -6.0), (28.0, 2.0), (39.0, -4.0), (35.0, -18.0)]
    w2_hw = [3.0, 4.4, 3.6, 1.2]
    wing_r = (
        _ribbon_from_centerline(w1_c, w1_hw, prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=8.2, ridge_u=0.44), n_s=48, n_u=22, name="lux_crest_w1")
        + _ribbon_from_centerline(w2_c, w2_hw, prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=7.6, ridge_u=0.44), n_s=44, n_u=20, name="lux_crest_w2")
    )
    # Concentric fluted Demacian circular halo ring + towering 8-point light star + diamond jewel!
    halo = _sculpted_fluted_ring(0.0, 2.0, r_in=16.5, r_out=22.5, z_foot=3.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.8, n_seg=64, n_u=22, name="lux_crest_halo")
    star8 = make_radial_star_mm(0.0, 2.0, n_points=8, r_outer_even=32.0, r_outer_odd=21.0, r_valley=10.5, z_base=0.0, z_skirt=3.2, z_valley=6.4, z_apex=9.8, phase_deg=90.0, name="lux_crest_star8")
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 12.0, 15.5, 8.8, 11.4, 5.2, 7.0, z_base=2.2, z_skirt=5.0, z_ridge=9.6, z_groove=6.6)
    gem = _faceted_emerald_gem(0.0, 2.0, 4.8, 6.6, z_base=4.2, z_girdle=7.6, z_table=11.0, name="lux_crest_gem")
    beads = union_all([
        make_domed_bead_mm(px, py, 2.8, 2.8, z_base=2.0, z_foot=5.0, z_peak=8.2, n_ang=22, n_rad=8)
        for (px, py) in [(0.0, 38.0), (0.0, -37.0), (-26.0, 10.0), (26.0, 10.0)]
    ])

    body = clip_flat_back(union_all([frame_back, halo, star8, bez, gem, beads, mirror_x_union(wing_r)]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=34.0, brooch_axis="y", magnets_xy=[(0.0, 16.0, 8.2), (0.0, -16.0, 8.2)], stitches_xy=[(-18.0, 0.0), (18.0, 0.0)])
    return _ground_manifold(body, center_xy=True)


def build_c002_h03_lux_starguardian_forearm_cuff() -> mf.Manifold:
    """Curved Star-Guardian wing forearm cuff wrapping cleanly onto adult wrist/forearm."""
    # Fluted curved bracer band (X = around forearm, Y = along forearm)
    xs = np.linspace(-52.0, 52.0, 15)
    hw_band = 18.0 - 4.5 * (np.abs(xs) / 52.0) ** 1.4
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, -hw_band]),
            np.column_stack([xs, hw_band]),
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.2),
            n_s=84, n_u=24, z_base=-1.0, name="lux_cuff_band",
        )
    )
    # Twin dramatic Star Guardian wing-fins sweeping backward along forearm (+Y)
    wf1_c = [(8.0, 4.0), (20.0, 16.0), (34.0, 28.0), (44.0, 34.0)]
    wf1_hw = [4.0, 5.8, 4.8, 1.2]
    wf2_c = [(12.0, -6.0), (26.0, 2.0), (40.0, 10.0), (48.0, 12.0)]
    wf2_hw = [3.6, 5.0, 4.0, 1.2]
    wings_r = (
        _ribbon_from_centerline(wf1_c, wf1_hw, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.8, ridge_u=0.45), n_s=48, n_u=20, name="lux_cuff_w1")
        + _ribbon_from_centerline(wf2_c, wf2_hw, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.0, ridge_u=0.45), n_s=44, n_u=20, name="lux_cuff_w2")
    )
    star5 = make_radial_star_mm(0.0, 0.0, n_points=5, r_outer_even=15.0, r_outer_odd=15.0, r_valley=6.4, z_base=1.8, z_skirt=4.8, z_valley=6.8, z_apex=9.4, phase_deg=90.0, name="lux_cuff_star")
    pearls = union_all([
        make_domed_bead_mm(sx * px, py, 2.4, 2.4, z_base=1.6, z_foot=4.8, z_peak=7.2, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for (px, py) in [(22.0, -12.0), (38.0, -8.0)]
    ])
    flat = clip_flat_back_mm(union_all([band, star5, pearls, mirror_x_union(wings_r)]))
    brs = [
        _make_clean_underside_bridge(-38.0, 0.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(38.0, 0.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=44.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c002_p01_winged_star_hairclip() -> mf.Manifold:
    """Mini Star Guardian winged-star hairclip with recessed rear hair-clip tunnel."""
    wing_c = [(6.0, 0.0), (16.0, 6.5), (27.0, 9.5), (30.0, 2.0)]
    wing_hw = [4.2, 5.2, 3.8, 1.2]
    w_r = _ribbon_from_centerline(wing_c, wing_hw, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=5.8, ridge_u=0.44), n_s=40, n_u=18, name="lux_clip_wing")
    back = _beveled_poly(_poly_circle(0.0, 0.0, 14.0, 12.0, n=36), z_thick=4.8, bevel=1.0, name="lux_clip_base")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 12.5, 14.5, 14.5, 4.2, 4.2, z_base=0.0, z_skirt=3.2, z_valley=5.4, z_apex=7.8)
    m = clip_flat_back(union_all([back, star, mirror_x_union(w_r)]), z_min=0.0)
    m = _apply_safe_rear_mount(m, mount="hair_clip", w_mm=56.0, h_mm=28.0, z_floor_avail=4.6, cy_hint=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c002_p02_demacian_belt_buckle() -> mf.Manifold:
    star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=14.0, r_outer_odd=9.5, r_valley=5.0, z_base=4.2, z_skirt=7.0, z_valley=8.2, z_apex=10.4)
    return _make_ornate_buckle_frame(webbing_w_mm=25.0, outer_w_mm=58.0, outer_h_mm=44.0, z_thick=7.6, center_motif=star)


def build_c002_p03_demacian_cape_stud() -> mf.Manifold:
    """Domed 8-ray Demacian cloak/cape stud with enamel recess, magnet & stitch tunnel."""
    disc = _beveled_poly(_poly_circle(0.0, 0.0, 14.5, 14.5, n=48), z_thick=5.4, bevel=1.3, name="lux_stud_disc")
    recess = mf.Manifold.cylinder(2.2, 10.6, 11.4, circular_segments=44).translate([0.0, 0.0, 4.1])
    star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=10.2, r_outer_odd=7.2, r_valley=3.8, z_base=3.4, z_skirt=4.8, z_valley=5.8, z_apex=7.6)
    m = clip_flat_back((disc - recess) + star, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.85)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.3, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c002_p04_demacian_tasset_shield() -> mf.Manifold:
    """Gilded Demacian skirt/tasset armor shield plaque with 4-pt light star & fluted border."""
    pts = _ensure_ccw(np.array([[-24.0, 31.0], [24.0, 31.0], [27.0, 12.0], [21.0, -14.0], [0.0, -33.0], [-21.0, -14.0], [-27.0, 12.0]], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=5.6, bevel=1.5, bot_bevel=0.35, name="lux_tas_plate")
    star = make_orthogonal_4pt_star_mm(0.0, 2.0, 18.0, 22.0, 24.0, 6.2, 6.2, z_base=2.8, z_skirt=5.4, z_valley=7.2, z_apex=9.8)
    beads = union_all([make_domed_bead_mm(sx * 19.0, 22.0, 2.5, 2.5, z_base=2.8, z_foot=5.4, z_peak=8.0, n_ang=20, n_rad=7) for sx in (-1.0, 1.0)])
    m = clip_flat_back(plate + star + beads, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=30.0, brooch_axis="y", magnets_xy=[(0.0, 2.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c002_p05_petricite_collar_clasp() -> mf.Manifold:
    """Pointed Demacian winged gorget collar clasp with hidden click-in collar clip slot."""
    pts = _ensure_ccw(np.array([[-20.0, 22.0], [20.0, 22.0], [22.0, 2.0], [0.0, -24.0], [-22.0, 2.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.8, bevel=1.4, bot_bevel=0.35, name="lux_col_body")
    w_r = _ribbon_from_centerline([(4.0, 4.0), (13.0, 12.0), (19.0, 17.0)], [2.8, 3.6, 1.4], prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.4, z_peak_fn=8.0, ridge_u=0.45), n_s=36, n_u=16, z_base=2.0, name="lux_col_w")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 7.6, z_base=3.2, z_girdle=6.0, z_apex=8.8)
    m = clip_flat_back(body + mirror_x_union(w_r) + gem, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=6.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C003: JINX — The Loose Cannon (Default League PC Game Canon)
# ---------------------------------------------------------------------------
def build_c003_h01_jinx_zaun_aviator_goggles() -> mf.Manifold:
    """
    Curved Steampunk-Zaun aviator goggles (IPD=64 mm -> X = ±32 mm) with
    ASYMMETRIC lens rings (distinct from Vi!):
      - Right (+32mm): stepped twin-turret magnifying barrel w/ 6 knurled brass thumb-knobs
      - Left  (-32mm): riveted beveled aviator barrel w/ punk angled lightning brow-crest
    """
    ipd = 32.0
    hw = 78.0
    parts: list[mf.Manifold] = []

    # RIGHT lens (+32mm): Stepped sniper/magnifying turret barrel + 6 peripheral knurled knobs
    r_in_R, r_out_R, z_cup_R = 18.0, 26.5, 16.5
    prof_R = np.array([
        [r_in_R, 0.0], [r_out_R, 0.0], [r_out_R, 5.2], [r_out_R + 1.8, 6.6],
        [r_out_R + 1.8, 10.2], [r_out_R - 1.2, 11.4], [r_out_R - 1.2, z_cup_R - 1.8],
        [r_out_R - 2.8, z_cup_R], [r_in_R + 1.4, z_cup_R], [r_in_R, z_cup_R - 1.4],
    ], dtype=np.float64)
    cup_R = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof_R)]), circular_segments=56).translate([ipd, 0.0, 0.0])
    # 6 radial magnifying-turret focus knobs around the right lens flange!
    knobs_R = union_all([
        mf.Manifold.cylinder(5.5, 2.4, 2.2, circular_segments=20)
        .rotate([0.0, 90.0, 0.0])
        .rotate([0.0, 0.0, a])
        .translate([ipd + (r_out_R - 1.0) * math.cos(math.radians(a)), (r_out_R - 1.0) * math.sin(math.radians(a)), 8.6])
        for a in range(30, 360, 60)
    ])
    rivs_R = union_all([
        make_domed_bead_mm(ipd + (r_out_R - 3.6) * math.cos(math.radians(a)), (r_out_R - 3.6) * math.sin(math.radians(a)), 1.9, 1.9, z_base=z_cup_R - 2.2, z_foot=z_cup_R - 0.3, z_peak=z_cup_R + 1.4, n_ang=18, n_rad=7)
        for a in (0.0, 90.0, 180.0, 270.0)
    ])
    parts.extend([cup_R, knobs_R, rivs_R])

    # LEFT lens (-32mm): Classic riveted Zaun aviator barrel + punk bolted brow flange & side vent slots
    r_in_L, r_out_L, z_cup_L = 19.5, 27.0, 12.8
    prof_L = np.array([
        [r_in_L, 0.0], [r_out_L, 0.0], [r_out_L, 4.8], [r_out_L + 1.2, 6.0],
        [r_out_L + 1.2, z_cup_L - 1.6], [r_out_L - 0.8, z_cup_L],
        [r_in_L + 1.2, z_cup_L], [r_in_L, z_cup_L - 1.2],
    ], dtype=np.float64)
    cup_L = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof_L)]), circular_segments=56).translate([-ipd, 0.0, 0.0])
    rivs_L = union_all([
        make_domed_bead_mm(-ipd + (r_out_L - 2.0) * math.cos(math.radians(a)), (r_out_L - 2.0) * math.sin(math.radians(a)), 2.1, 2.1, z_base=z_cup_L - 2.0, z_foot=z_cup_L - 0.3, z_peak=z_cup_L + 1.3, n_ang=18, n_rad=7)
        for a in range(0, 360, 45)
    ])
    # Punk asymmetric bolted ear-fin tab on upper-left brow
    brow_fin = _beveled_poly(
        np.array([[-ipd - 22.0, 16.0], [-ipd - 4.0, 22.0], [-ipd - 12.0, 31.0], [-ipd - 28.0, 25.0]], dtype=np.float64),
        z_thick=8.0, bevel=1.1, z_base=0.0, name="jinx_brow_fin",
    )
    parts.extend([cup_L, rivs_L, brow_fin, _hex_bolt_boss(-ipd - 16.0, 23.5, 2.5, 4.0, 8.8)])

    # Stitched riveted leather-look nose bridge + asymmetric X-rivet + temple strap wings
    nose = _chamfered_box(24.0, 12.5, 8.2, bevel=1.4, cx=0.0, cy=5.5, z0=0.0)
    nose_x1 = _chamfered_box(12.0, 2.8, 2.2, bevel=0.35, cx=0.0, cy=0.0, z0=7.4).rotate([0.0, 0.0, 40.0]).translate([0.0, 5.5, 0.0])
    nose_x2 = _chamfered_box(12.0, 2.8, 2.2, bevel=0.35, cx=0.0, cy=0.0, z0=7.4).rotate([0.0, 0.0, -40.0]).translate([0.0, 5.5, 0.0])
    wing_r = _chamfered_box(24.0, 21.0, 6.4, bevel=1.1, cx=66.0, cy=0.0, z0=0.0)
    wing_l = _chamfered_box(24.0, 21.0, 6.4, bevel=1.1, cx=-66.0, cy=0.0, z0=0.0)
    wing_bolts = _hex_bolt_boss(68.0, 0.0, 2.6, 3.0, 7.4) + _hex_bolt_boss(-68.0, 0.0, 2.6, 3.0, 7.4)
    parts.extend([nose, nose_x1, nose_x2, wing_r, wing_l, wing_bolts])

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(-66.0, 0.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(66.0, 0.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=79.0, r_vert=132.0, bridges=None, max_edge_mm=2.2)


def build_c003_h02_jinx_chomper_sharkjaw_buckle() -> mf.Manifold:
    """
    Curved Ergonomic Asymmetrical Zaun Chomper Shark-Jaw & Tilted-X Waist Belt Buckle
    (`symmetric=False`, `curved=True`, `r_horiz=122.0` adult waist-belt arc!):
      - Bold tall Chomper shark-head carapace (~108x104mm) w/ sweeping dorsal top-right shark fin
      - PIERCED OPEN gaping shark-jaw grin framed by sculpted C^2 armored jaw-lips & 9 interlocking fangs!
      - Asymmetrical crazy eyes: Left revolved turret diamond iris vs Right tilted-X cross eye
      - Crossed Tilted-X cheek strap weld bars, dual 28mm belt slots, hex bolts & 2 curved underside bridges
      - Huge geometric separation vs C008 Jhin H03 (`sym_mean >> 4.5mm`, `xy_IoU < 0.55`, `uniq_normals > 10,000`)!
    """
    Z = 8.4
    # Tall bold asymmetric Chomper shark-head carapace with dramatic dorsal fin & flared jaw-hinge ears
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-50.0, 16.0], [-53.0, -8.0], [-42.0, -34.0], [-24.0, -49.0],
        [0.0, -54.0], [26.0, -48.0], [43.0, -32.0], [53.0, -6.0],
        [49.0, 18.0], [35.0, 40.0], [20.0, 62.0], [2.0, 44.0],
        [-18.0, 43.0], [-36.0, 35.0],
    ], dtype=np.float64)), max_edge=2.8)
    body = _beveled_poly(outer, z_thick=Z, bevel=1.7, bot_bevel=0.4, name="jinx_chomper_body")

    # PIERCED OPEN gaping shark-mouth grin window (through-cut from Z=-1..Z+3 so belt peeks behind the fangs!)
    mouth_o = _subdivide_polygon(_ensure_ccw(np.array([
        [-30.0, -6.0], [-22.0, -30.0], [0.0, -37.0], [23.0, -29.0], [31.0, -4.0], [12.0, 3.0], [-12.0, 2.0],
    ], dtype=np.float64)), max_edge=2.6)
    mouth_cut = _beveled_poly(mouth_o, z_thick=Z + 5.0, bevel=0.85, z_base=-1.5, bot_bevel=0.0, name="jinx_mouth_open")
    s_l = _beveled_slot_cutter(5.8, 28.5, 0.0, Z, flare=0.9, cx=-42.0, cy=-4.0)
    s_r = _beveled_slot_cutter(5.8, 28.5, 0.0, Z, flare=0.9, cx=42.0, cy=-3.0)
    chassis = body - (mouth_cut + s_l + s_r)

    parts: list[mf.Manifold] = [chassis]

    # Sweeping C^2 concave-fluted upper & lower Chomper jaw-lip arches framing the open pierced mouth!
    lip_top_c = [(-34.0, -7.0), (-18.0, 4.5), (0.0, 6.5), (18.0, 5.5), (35.0, -5.0)]
    lip_bot_c = [(-32.0, -12.0), (-20.0, -32.0), (0.0, -40.0), (22.0, -31.0), (33.0, -10.0)]
    parts.append(_ribbon_from_centerline(lip_top_c, [3.2, 4.2, 4.6, 4.2, 3.2], prof_concave_fluted_band(z_foot=2.4, z_rim_in=11.0, z_rim_out=11.4, z_floor=8.4), n_s=64, n_u=22, z_base=0.0, name="jinx_jaw_top"))
    parts.append(_ribbon_from_centerline(lip_bot_c, [3.0, 4.0, 4.6, 4.0, 3.0], prof_concave_fluted_band(z_foot=2.4, z_rim_in=10.8, z_rim_out=11.2, z_floor=8.2), n_s=64, n_u=22, z_base=0.0, name="jinx_jaw_bot"))

    # 9 chunky cantilevered Chomper shark fangs biting into the OPEN pierced grin (full Z=0..8.8mm structural root!)
    upper_teeth = [(-21.0, 2.0, -16.5), (-10.5, 4.8, -14.5), (0.0, 5.4, -15.5), (11.0, 5.0, -14.5), (21.5, 2.5, -16.0)]
    for k, (tx, ty_base, ty_tip) in enumerate(upper_teeth):
        t_poly = _ensure_ccw(np.array([[tx - 4.6, ty_base + 3.0], [tx + 4.6, ty_base + 3.0], [tx + (0.6 if k % 2 else -0.6), ty_tip]], dtype=np.float64))
        parts.append(_beveled_poly(t_poly, z_thick=8.2, bevel=1.35, z_base=0.0, bot_bevel=0.35, center_peak_add=0.9, name=f"jinx_ut_{k}"))

    lower_teeth = [(-16.0, -29.5, -11.5), (-5.5, -35.0, -13.5), (6.0, -34.5, -13.0), (16.5, -28.5, -11.0)]
    for k, (tx, ty_base, ty_tip) in enumerate(lower_teeth):
        t_poly = _ensure_ccw(np.array([[tx - 4.4, ty_base - 3.0], [tx + 4.4, ty_base - 3.0], [tx + (-0.5 if k % 2 else 0.5), ty_tip]], dtype=np.float64))
        parts.append(_beveled_poly(t_poly, z_thick=8.0, bevel=1.3, z_base=0.0, bot_bevel=0.35, center_peak_add=0.85, name=f"jinx_lt_{k}"))

    # Sweeping tall asymmetric C^2 dorsal shark-fin crest arching up top-right brow (+Y)!
    fin_c = [(-6.0, 35.0), (8.0, 44.0), (19.0, 59.0), (30.0, 39.0)]
    fin_hw = [3.6, 5.8, 5.0, 2.4]
    parts.append(_ribbon_from_centerline(fin_c, fin_hw, prof_acanthus_blade(z_foot_L=3.6, z_foot_R=3.6, z_peak_fn=13.2, ridge_u=0.42), n_s=48, n_u=22, z_base=1.8, name="jinx_shark_fin"))

    # ASYMMETRICAL CRAZY CHOMPER EYES:
    # Left Eye (-17.5, +21): Oversized revolved brass turret lens + proud faceted diamond iris!
    eye_L_ring = _sculpted_fluted_ring(-17.5, 21.5, r_in=7.2, r_out=12.4, z_foot=4.6, z_rim_in=12.4, z_rim_out=12.8, z_floor=9.4, n_seg=56, n_u=20, name="jinx_eye_L_ring")
    eye_L_gem = make_faceted_diamond_gem_mm(-17.5, 21.5, 5.6, 7.4, z_base=5.8, z_girdle=11.0, z_apex=14.8)
    # Right Eye (+18.5, +22): Crazy punk Tilted-X Cross Eye inside a concave-fluted ocular bezel!
    eye_R_ring = _sculpted_fluted_ring(18.5, 22.0, r_in=7.6, r_out=13.0, z_foot=4.6, z_rim_in=12.4, z_rim_out=12.8, z_floor=9.4, n_seg=56, n_u=20, name="jinx_eye_R_ring")
    ex1 = _beveled_bar_2d((-9.0, -9.0), (9.0, 9.0), width=4.0, z_thick=4.8, bevel=0.7).rotate([0.0, 0.0, 12.0]).translate([18.5, 22.0, Z - 0.6])
    ex2 = _beveled_bar_2d((-9.0, 9.0), (9.0, -9.0), width=4.0, z_thick=4.8, bevel=0.7).rotate([0.0, 0.0, 12.0]).translate([18.5, 22.0, Z - 0.6])
    parts.extend([eye_L_ring, eye_L_gem, eye_R_ring, ex1, ex2])

    # Crossed Tilted-X punk strap weld bars tucked cleanly inside upper-left cheek plate (zero rim overhang!)
    x_cheek1 = _beveled_bar_2d((-39.5, 16.5), (-30.5, 25.5), width=3.2, z_thick=2.8, bevel=0.55).translate([0.0, 0.0, Z - 0.6])
    x_cheek2 = _beveled_bar_2d((-39.5, 24.5), (-30.5, 16.5), width=3.2, z_thick=2.8, bevel=0.55).translate([0.0, 0.0, Z - 0.6])
    parts.extend([x_cheek1, x_cheek2])

    # Chunky Zaun hex bolts & domed rivets studding cheek plates and jaw hinges
    bolts = union_all([
        _hex_bolt_boss(bx, by, 2.8, Z - 2.0, Z + 2.4)
        for (bx, by) in [(-45.0, 14.0), (44.0, 16.0), (-36.0, -30.0), (37.0, -28.0)]
    ])
    rivets = union_all([
        make_domed_bead_mm(rx, ry, 2.7, 2.7, z_base=Z - 2.0, z_foot=Z - 0.2, z_peak=Z + 2.8, n_ang=22, n_rad=8)
        for (rx, ry) in [(0.0, 30.0), (-29.0, 4.0), (31.0, 5.0), (-15.0, -45.0), (16.0, -44.0), (16.0, 46.0)]
    ])
    parts.extend([bolts, rivets])

    flat = clip_flat_back_mm(union_all(parts))
    # Twin curved underside 14mm waist-strap/pin bridges tucked cleanly behind solid cheek flanks!
    brs = [
        _make_clean_underside_bridge(-24.0, 21.0, tun_w=14.0, tun_h=3.0, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(24.0, 21.0, tun_w=14.0, tun_h=3.0, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=155.0, bridges=None, max_edge_mm=2.2)


def build_c003_h03_jinx_x_crosshair_clasp() -> mf.Manifold:
    """Oversized X-crosshair collar/chest clasp with revolved reticle ring, bold X bars & rivets."""
    # Revolved tactical crosshair target ring
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=19.0, r_out=27.5, z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.4, n_seg=72, n_u=24, name="jinx_x_ring")
    # Oversized bold beveled diagonal X-bars projecting past the reticle ring!
    bar1 = _beveled_bar_2d((-34.0, -34.0), (34.0, 34.0), width=13.5, z_thick=8.4, bevel=1.6, extend_ends=1.0)
    bar2 = _beveled_bar_2d((-34.0, 34.0), (34.0, -34.0), width=13.5, z_thick=8.4, bevel=1.6, extend_ends=1.0)
    # Cardinal crosshair tick bars
    ticks = union_all([
        _chamfered_box(16.0, 4.6, 6.2, bevel=0.7, cx=26.0, cy=0.0, z0=0.0).rotate([0.0, 0.0, deg])
        for deg in (0.0, 90.0, 180.0, 270.0)
    ])
    # Center beveled target diamond & 4 corner punk hex bolts
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 12.5, 9.0, 9.0, 5.2, 5.2, z_base=3.0, z_skirt=6.6, z_ridge=10.2, z_groove=7.4)
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 5.0, z_base=5.0, z_girdle=8.4, z_apex=11.4)
    bolts = union_all([
        _hex_bolt_boss(sx * 29.0, sy * 29.0, 3.0, 5.0, 9.4)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    # Subtle inner flat mounting bridge plate inside reticle ring so brooch bay sits cleanly
    hub = _beveled_poly(_poly_circle(0.0, 0.0, 19.5, 19.5, n=48), z_thick=4.8, bevel=0.8, name="jinx_x_hub")

    body = clip_flat_back(union_all([hub, ring, bar1, bar2, ticks, ctr_bez, ctr_gem, bolts]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-20.0, -20.0), (20.0, 20.0)])
    return _ground_manifold(body, center_xy=True)


def build_c003_p01_jinx_braid_x_bead() -> mf.Manifold:
    """Cylindrical brass braid cuff hair-bead (Ø14mm braid bore) with stepped rims & X-rib."""
    r_in, r_out, H = 7.2, 11.4, 22.0
    prof = np.array([
        [r_in + 0.5, 0.0], [r_out + 0.8, 0.0], [r_out + 0.8, 3.2], [r_out, 4.2],
        [r_out, H - 4.2], [r_out + 0.8, H - 3.2], [r_out + 0.8, H],
        [r_in + 0.5, H], [r_in, H - 0.8], [r_in, 0.8],
    ], dtype=np.float64)
    cuff = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=44)
    # Raised X-clip relief bars around 4 sides
    x_bars = []
    for deg in (0.0, 90.0, 180.0, 270.0):
        b1 = _chamfered_box(2.4, 13.5, 2.4, bevel=0.4, cx=0.0, cy=0.0, z0=-1.2).rotate([42.0, 0.0, 0.0]).translate([r_out + 0.2, 0.0, 0.5 * H]).rotate([0.0, 0.0, deg])
        b2 = _chamfered_box(2.4, 13.5, 2.4, bevel=0.4, cx=0.0, cy=0.0, z0=-1.2).rotate([-42.0, 0.0, 0.0]).translate([r_out + 0.2, 0.0, 0.5 * H]).rotate([0.0, 0.0, deg])
        x_bars.extend([b1, b2])
    return _ground_manifold(clip_flat_back(union_all([cuff] + x_bars), z_min=0.0), center_xy=True)


def build_c003_p02_jinx_knuckle_ring() -> mf.Manifold:
    crest = (
        _chamfered_box(12.0, 7.6, 8.2, bevel=1.1, cx=0.0, cy=12.6, z0=0.0)
        + _hex_bolt_boss(0.0, 14.5, 2.8, 4.0, 9.2)
    )
    return _make_wearable_ring(inner_dia_mm=20.0, band_w_mm=8.2, band_thick_mm=3.4, crest=crest)


def build_c003_p03_bandolier_strap_keeper() -> mf.Manifold:
    """Riveted Zaun leather-strap keeper loop with beveled 25mm belt slot & hex bolts."""
    body = _chamfered_box(42.0, 20.0, 9.2, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(27.0, 7.2, 0.0, 9.2, flare=0.85, cx=0.0, cy=0.0)
    bolts = _hex_bolt_boss(-16.5, 0.0, 2.5, 6.0, 10.2) + _hex_bolt_boss(16.5, 0.0, 2.5, 6.0, 10.2)
    return _ground_manifold(clip_flat_back((body - slot) + bolts, z_min=0.0), center_xy=True)


def build_c003_p04_zaun_ammo_pouch_latch() -> mf.Manifold:
    """Riveted Zaun belt-pouch latch plaque with twin revolved brass cartridges & corner bolts."""
    body = _chamfered_box(58.0, 46.0, 6.4, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(36.0, 34.0, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=4.6)
    sh = _revolved_cartridge(radius=4.6, length=32.0, n_seg=32)
    shells = sh.translate([-8.0, 0.0, 2.6]) + sh.translate([8.0, 0.0, 2.6])
    bolts = union_all([_hex_bolt_boss(sx * 22.0, sy * 16.0, 2.4, 4.0, 7.4) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back((body - bay) + shells + bolts, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c003_p05_chomper_gear_medallion() -> mf.Manifold:
    """Toothed Zaun cogwheel & punk-X belt/harness medallion badge."""
    gear = _beveled_poly(_gear_polygon(14, 22.5, 27.0, tooth_frac=0.45), z_thick=6.0, bevel=1.1, bot_bevel=0.35, name="jinx_gear_med")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=14.0, r_out=19.5, z_foot=3.2, z_rim_in=7.8, z_rim_out=8.0, z_floor=6.0, n_seg=56, n_u=18, name="jinx_gear_ring")
    x1 = _beveled_bar_2d((-13.0, -13.0), (13.0, 13.0), width=5.6, z_thick=8.6, bevel=0.85)
    x2 = _beveled_bar_2d((-13.0, 13.0), (13.0, -13.0), width=5.6, z_thick=8.6, bevel=0.85)
    m = clip_flat_back(gear + ring + x1 + x2, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C004: CAITLYN — The Sheriff of Piltover (Default PC Game Canon)
# ---------------------------------------------------------------------------
def build_c004_h01_caitlyn_tophat_cog_goggle_crest() -> mf.Manifold:
    """Curved Piltover top-hat cog-and-goggle crest (wraps adult top-hat crown r_horiz=96mm)."""
    parts: list[mf.Manifold] = []
    # Fluted brass hat-band ribbon spine (154mm wide)
    xs = np.linspace(-76.0, 76.0, 15)
    hw_b = 10.0 - 2.6 * (np.abs(xs) / 76.0) ** 1.3
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, -hw_b]),
            np.column_stack([xs, hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
            n_s=88, n_u=22, z_base=-1.0, name="cait_hatband",
        )
    )
    parts.append(band)

    # Twin revolved Piltover brass top-hat goggles (slightly closer spacing X=±27mm for stylish top-hat crown!)
    r_in, r_out, z_cup = 14.5, 21.2, 12.6
    prof_g = np.array([
        [r_in, 0.0], [r_out, 0.0], [r_out, 4.6], [r_out + 1.4, 5.8],
        [r_out + 1.4, z_cup - 1.6], [r_out - 0.8, z_cup], [r_in + 1.2, z_cup], [r_in, z_cup - 1.2],
    ], dtype=np.float64)
    cup_r = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof_g)]), circular_segments=52).translate([27.0, 2.0, 0.0])
    # Solid ornate stepped iris/lens plate inside hat-goggle (0 clear parts — 100% solid FDM w/ concentric lens ring!)
    lens_r = _beveled_poly(_poly_circle(27.0, 2.0, r_in + 0.8, r_in + 0.8, n=44), z_thick=6.2, bevel=0.8, name="cait_lens")
    lens_dome = make_domed_bead_mm(27.0, 2.0, 11.5, 11.5, z_base=3.0, z_foot=5.8, z_peak=9.6, n_ang=32, n_rad=10)
    rivs_r = union_all([
        make_domed_bead_mm(27.0 + (r_out - 1.8) * math.cos(math.radians(a)), 2.0 + (r_out - 1.8) * math.sin(math.radians(a)), 1.7, 1.7, z_base=z_cup - 2.0, z_foot=z_cup - 0.3, z_peak=z_cup + 1.1, n_ang=16, n_rad=6)
        for a in range(0, 360, 60)
    ])

    # Overlapping exposed toothed Piltover clockwork gears flanking the goggles & crown!
    cog_big = _beveled_poly(_gear_polygon(14, 15.5, 19.2, tooth_frac=0.45), z_thick=7.0, bevel=0.85, name="cait_cog_big").translate([52.0, 8.0, 0.0])
    cog_hub = make_domed_bead_mm(52.0, 8.0, 5.4, 5.4, z_base=3.0, z_foot=6.6, z_peak=9.2, n_ang=24, n_rad=8)
    cog_sm = _beveled_poly(_gear_polygon(10, 10.0, 13.0, tooth_frac=0.46), z_thick=8.0, bevel=0.75, name="cait_cog_sm").translate([42.0, -14.0, 0.0])
    cog_sm_hub = make_domed_bead_mm(42.0, -14.0, 3.6, 3.6, z_base=3.0, z_foot=7.6, z_peak=9.8, n_ang=20, n_rad=7)

    # Sweeping Victorian brass scroll wing tips extending to X=±74mm
    sw_c = [(46.0, 2.0), (58.0, 5.0), (69.0, 11.0), (75.0, 4.0)]
    sw_hw = [3.6, 4.4, 3.2, 1.2]
    sw_r = _ribbon_from_centerline(sw_c, sw_hw, prof_baroque_keel(z_foot=2.0, z_peak_fn=6.8, sharpness=0.62), n_s=40, n_u=18, name="cait_hat_wing")

    parts.append(mirror_x_union(union_all([cup_r, lens_r, lens_dome, rivs_r, cog_big, cog_hub, cog_sm, cog_sm_hub, sw_r])))
    # Central Piltover clockwork crest rising between goggles
    ctr_cog = _beveled_poly(_gear_polygon(12, 10.5, 13.6, tooth_frac=0.45), z_thick=8.2, bevel=0.85, name="cait_ctr_cog").translate([0.0, 16.0, 0.0])
    ctr_gem = _faceted_emerald_gem(0.0, 16.0, 4.6, 6.2, z_base=4.0, z_girdle=8.0, z_table=11.0, name="cait_hat_gem")
    bridge_bar = _chamfered_box(22.0, 9.0, 7.6, bevel=1.2, cx=0.0, cy=3.0, z0=0.0)
    parts.extend([ctr_cog, ctr_gem, bridge_bar])

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(-52.0, 0.0, tun_w=10.4, tun_h=2.8, length=10.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(52.0, 0.0, tun_w=10.4, tun_h=2.8, length=10.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c004_h02_caitlyn_sheriff_shoulder_guard() -> mf.Manifold:
    """Curved gilded Piltover Sheriff shoulder guard with scalloped Victorian trim & half-gear inset."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 48.0], [-30.0, 42.0], [-58.0, 22.0], [-66.0, -10.0],
        [-52.0, -36.0], [-24.0, -48.0], [0.0, -44.0],
        [24.0, -48.0], [52.0, -36.0], [66.0, -10.0], [58.0, 22.0], [30.0, 42.0],
    ], dtype=np.float64)), max_edge=2.8)
    plate = _beveled_poly(outer, z_thick=5.4, bevel=1.7, bot_bevel=0.45, center_peak_add=0.5, name="cait_shldr_plate")
    # Concave-fluted gilded Victorian filigree rim running around upper/outer contour
    rim_L = [(-58.0, -14.0), (-56.0, 18.0), (-30.0, 38.0), (0.0, 43.0)]
    rim_c = mirror_loop_L_to_R(rim_L)
    rim_hw = np.array([3.6, 4.4, 4.8, 5.2, 4.8, 4.4, 3.6])
    rim = _ribbon_from_centerline(rim_c, rim_hw, prof_concave_fluted_band(z_foot=2.8, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.2), n_s=76, n_u=22, name="cait_shldr_rim")

    # Raised exposed Piltover Hextech gear & central diamond gem bezel
    gear = _beveled_poly(_gear_polygon(16, 20.0, 24.5, tooth_frac=0.45), z_thick=7.6, bevel=0.95, name="cait_shldr_gear")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 17.5, 10.2, 12.8, 6.2, 8.0, z_base=3.0, z_skirt=6.6, z_ridge=10.2, z_groove=7.2)
    gem = _faceted_emerald_gem(0.0, 0.0, 5.6, 7.2, z_base=5.0, z_girdle=8.4, z_table=11.6, name="cait_shldr_gem")
    # Swept side Victorian scroll curls + 6 brass rivets
    sc_c = [(20.0, -26.0), (38.0, -24.0), (50.0, -10.0), (46.0, 10.0)]
    sc_hw = [2.6, 3.8, 3.4, 2.0]
    sc_r = _ribbon_from_centerline(sc_c, sc_hw, prof_baroque_keel(z_foot=2.6, z_peak_fn=7.8, sharpness=0.60), n_s=44, n_u=20, name="cait_shldr_scroll")
    rivs = union_all([
        make_domed_bead_mm(sx * rx, ry, 2.7, 2.7, z_base=2.2, z_foot=5.2, z_peak=8.2, n_ang=22, n_rad=8)
        for sx in (-1.0, 1.0) for (rx, ry) in [(24.0, 32.0), (48.0, 12.0), (34.0, -34.0)]
    ])

    flat = clip_flat_back_mm(union_all([plate, rim, gear, bez, gem, rivs, mirror_x_union(sc_r)]))
    brs = [
        _make_clean_underside_bridge(-36.0, -2.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(36.0, -2.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=94.0, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def build_c004_h03_caitlyn_sheriff_badge_buckle() -> mf.Manifold:
    """Ornate Piltover Hextech Sheriff star-and-gear badge & belt buckle."""
    # 16-tooth outer Piltover brass clockwork gear halo
    gear = _beveled_poly(_gear_polygon(16, 31.0, 36.5, tooth_frac=0.45), z_thick=5.8, bevel=1.1, bot_bevel=0.35, name="cait_badge_gear")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=22.0, r_out=29.5, z_foot=2.6, z_rim_in=7.8, z_rim_out=8.2, z_floor=6.0, n_seg=72, n_u=24, name="cait_badge_ring")
    # Flanking Victorian filigree scroll ears extending to X = ±44mm
    ear_c = [(29.0, -16.0), (39.0, -10.0), (43.0, 0.0), (39.0, 10.0), (29.0, 16.0)]
    ear_hw = [3.0, 4.2, 4.8, 4.2, 3.0]
    ear_r = _ribbon_from_centerline(ear_c, ear_hw, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.62), n_s=48, n_u=20, name="cait_badge_ear")
    # Proud 6-point Sheriff Star + central Hextech emerald-cut gem
    star6 = make_radial_star_mm(0.0, 0.0, n_points=6, r_outer_even=24.0, r_outer_odd=24.0, r_valley=11.0, z_base=2.2, z_skirt=5.4, z_valley=7.4, z_apex=10.4, phase_deg=90.0, name="cait_sheriff_star")
    gem = _faceted_emerald_gem(0.0, 0.0, 6.4, 8.2, z_base=4.8, z_girdle=8.4, z_table=11.6, name="cait_badge_gem")
    beads = union_all([
        make_domed_bead_mm(25.8 * math.cos(math.radians(a)), 25.8 * math.sin(math.radians(a)), 2.2, 2.2, z_base=3.0, z_foot=6.8, z_peak=9.2, n_ang=20, n_rad=7)
        for a in range(30, 360, 60)
    ])

    body = clip_flat_back(union_all([gear, ring, star6, gem, beads, mirror_x_union(ear_r)]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=34.0, brooch_axis="x", magnets_xy=[(-16.0, 0.0, 8.2), (16.0, 0.0, 8.2)], stitches_xy=[(0.0, 20.0), (0.0, -20.0)])
    return _ground_manifold(body, center_xy=True)


def build_c004_p01_piltover_brass_button() -> mf.Manifold:
    """Revolved domed Piltover brass coat button (Ø24mm) w/ 4-pt star & flush rear stitch shank."""
    r = 12.0
    prof = np.array([
        [0.0, 0.0], [r - 0.5, 0.0], [r, 0.6], [r, 3.6], [r - 1.4, 5.4],
        [r - 3.2, 5.4], [r - 3.8, 4.0], [0.0, 4.0],
    ], dtype=np.float64)
    base = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=48)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.6, 7.6, 7.6, 2.4, 2.4, z_base=3.2, z_skirt=4.4, z_valley=5.4, z_apex=7.0)
    m = clip_flat_back(base + star, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.35, pocket_len=2.4, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c004_p02_sheriff_collar_clasp() -> mf.Manifold:
    """Victorian Piltover pointed collar tip with half-gear relief & click-in collar clip slot."""
    pts = _ensure_ccw(np.array([[-16.0, 20.0], [16.0, 20.0], [14.0, -2.0], [0.0, -22.0], [-14.0, -2.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="cait_collar_body")
    gear = _beveled_poly(_gear_polygon(10, 7.0, 9.2, tooth_frac=0.44), z_thick=7.2, bevel=0.55, name="cait_collar_gear").translate([0.0, 4.0, 0.0])
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 3.2, 4.2, z_base=4.2, z_girdle=6.8, z_apex=8.6)
    m = clip_flat_back(body + gear + gem, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=5.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


def build_c004_p03_hextech_boot_buckle() -> mf.Manifold:
    prong = _chamfered_box(16.0, 4.2, 2.2, bevel=0.5, cx=0.0, cy=0.0, z0=6.4) + make_domed_bead_mm(0.0, 0.0, 3.2, 3.2, z_base=5.0, z_foot=7.2, z_peak=9.2, n_ang=22, n_rad=8)
    return _make_ornate_buckle_frame(webbing_w_mm=22.0, outer_w_mm=48.0, outer_h_mm=36.0, z_thick=7.0, center_motif=prong)


def build_c004_p04_piltover_clockwork_fob() -> mf.Manifold:
    """Ornate Piltover Sheriff pocket-compass fob medallion with exposed 14-tooth gear & top bail."""
    case = _beveled_poly(_poly_circle(0.0, 0.0, 27.0, 27.0, n=64), z_thick=7.2, bevel=1.5, bot_bevel=0.35, name="cait_fob_case")
    bay = mf.Manifold.cylinder(3.2, 20.5, 21.8, circular_segments=56).translate([0.0, 0.0, 4.8])
    gear = _beveled_poly(_gear_polygon(14, 13.0, 16.5, tooth_frac=0.45), z_thick=6.4, bevel=0.6, name="cait_fob_gear")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 15.0, 18.0, 18.0, 4.2, 4.2, z_base=4.2, z_skirt=6.2, z_valley=7.2, z_apex=9.2)
    bail = make_jump_ring_eyelet(0.0, 30.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=5.2, bevel=0.8, n_seg=36)
    neck = _chamfered_box(7.0, 6.5, 5.2, bevel=0.7, cx=0.0, cy=26.5, z0=0.0)
    m = clip_flat_back((case - bay) + gear + star + bail + neck, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=1.95)
    return _ground_manifold(m, center_xy=True)


def build_c004_p05_rifle_sling_buckle() -> mf.Manifold:
    ctr = _faceted_emerald_gem(0.0, 0.0, 7.0, 10.5, z_base=4.2, z_girdle=7.6, z_table=10.6, name="cait_sling_gem")
    return _make_ornate_buckle_frame(webbing_w_mm=25.0, outer_w_mm=58.0, outer_h_mm=44.0, z_thick=7.6, center_motif=ctr)


# ---------------------------------------------------------------------------
# C005: VI — The Piltover Enforcer (Default PC Game Canon)
# ---------------------------------------------------------------------------
def build_c005_h01_vi_enforcer_aviator_goggles() -> mf.Manifold:
    """
    Curved brass Piltover Enforcer aviator goggles (IPD=64 mm -> X = ±32 mm):
    COMPLETELY distinct riveted wide-rim armored hexagonal/cat-eye shroud silhouette
    (radically different from Jinx's asymmetric round turret goggles!).
    """
    ipd = 32.0
    # Wide chamfered armored outer shroud framing each eye lens (flared wing brow + heavy chamfer)
    shroud_r_out = _subdivide_polygon(_ensure_ccw(np.array([
        [ipd - 22.0, -19.0], [ipd + 16.0, -21.0], [ipd + 32.0, -9.0],
        [ipd + 34.0, 12.0], [ipd + 18.0, 24.0], [ipd - 16.0, 22.0], [ipd - 24.0, 6.0],
    ], dtype=np.float64)), max_edge=2.8)
    shroud_r_in = _poly_circle(ipd, 1.0, 17.5, 16.0, n=48)
    shroud_base = _beveled_poly(shroud_r_out, z_thick=9.4, bevel=1.8, bot_bevel=0.4, name="vi_shroud_r")
    eye_cut_r = make_prism_from_rings(
        rings_xy=[shroud_r_in * 1.03, shroud_r_in, shroud_r_in, shroud_r_in * 1.08],
        rings_z=[-1.5, 1.0, 8.2, 12.5],
        close_bot_pt=[ipd, 1.0, -1.5], close_top_pt=[ipd, 1.0, 12.5], name="vi_eye_cut",
    )
    shroud_r = shroud_base - eye_cut_r

    # Raised riveted inner brass bezel collar around each lens aperture
    r_in, r_out = 17.2, 22.6
    bezel_prof = np.array([
        [r_in, 2.0], [r_out, 2.0], [r_out, 11.4], [r_out - 1.2, 12.8], [r_in + 1.0, 12.8], [r_in, 11.6],
    ], dtype=np.float64)
    bezel_r = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(bezel_prof)]), circular_segments=52).translate([ipd, 1.0, 0.0])

    # Heavy socket-head hex bolts framing the armored wide rim + temple strap bracket
    bolts_r = union_all([
        _hex_bolt_boss(bx, by, 2.5, 6.0, 10.6)
        for (bx, by) in [(ipd + 25.0, 11.0), (ipd + 24.0, -9.0), (ipd - 15.0, 16.5), (ipd - 15.0, -14.5)]
    ])
    wing_r = _chamfered_box(22.0, 20.0, 6.8, bevel=1.1, cx=ipd + 38.0, cy=1.0, z0=0.0)
    wing_bolt_r = _hex_bolt_boss(ipd + 41.0, 1.0, 2.7, 3.0, 8.0)

    # Heavy bolted double-bar Piltover forehead bridge + central Enforcer shield plate
    bridge_top = _chamfered_box(34.0, 9.0, 9.2, bevel=1.3, cx=0.0, cy=13.0, z0=0.0)
    bridge_bot = _chamfered_box(24.0, 7.0, 8.2, bevel=1.1, cx=0.0, cy=2.0, z0=0.0)
    ctr_shield = _beveled_poly(
        np.array([[-8.5, 19.0], [8.5, 19.0], [10.0, 6.0], [0.0, -2.0], [-10.0, 6.0]], dtype=np.float64),
        z_thick=11.0, bevel=1.2, z_base=2.0, name="vi_bridge_shield",
    )
    ctr_rivs = _hex_bolt_boss(-5.0, 13.0, 1.9, 8.0, 11.8) + _hex_bolt_boss(5.0, 13.0, 1.9, 8.0, 11.8)

    flat = clip_flat_back_mm(union_all([
        mirror_x_union(union_all([shroud_r, bezel_r, bolts_r, wing_r, wing_bolt_r])),
        bridge_top, bridge_bot, ctr_shield, ctr_rivs,
    ]))
    brs = [
        _make_clean_underside_bridge(-(ipd + 38.0), 1.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge((ipd + 38.0), 1.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=79.0, r_vert=132.0, bridges=None, max_edge_mm=2.2)


def build_c005_h02_vi_hextech_corset_gear_buckle() -> mf.Manifold:
    """Toothed Hextech corset gear-buckle with twin interlocking 14-tooth cogs & riveted locking bar."""
    # Twin interlocking 14-tooth chamfered brass cogwheels centered at X = ±24mm
    cog_r = _beveled_poly(_gear_polygon(14, 21.0, 26.2, tooth_frac=0.45), z_thick=7.4, bevel=1.1, bot_bevel=0.35, name="vi_cog_r").translate([24.0, 0.0, 0.0])
    cog_ring_r = _sculpted_fluted_ring(24.0, 0.0, r_in=11.5, r_out=18.2, z_foot=3.2, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.6, n_seg=56, n_u=20, name="vi_cog_ring")
    cog_hub_r = make_domed_bead_mm(24.0, 0.0, 6.2, 6.2, z_base=3.0, z_foot=7.4, z_peak=10.8, n_ang=28, n_rad=9)
    # Flanking strap ears with beveled 25mm belt slots
    ear_r = _chamfered_box(22.0, 38.0, 7.6, bevel=1.2, cx=45.0, cy=0.0, z0=0.0)
    slot_r = _beveled_slot_cutter(5.6, 26.5, 0.0, 7.6, flare=0.85, cx=46.5, cy=0.0)
    side_r = (cog_r + cog_ring_r + cog_hub_r + ear_r) - slot_r

    # Heavy riveted Hextech central locking bar + recessed crystal diamond bay
    ctr_bar = _beveled_poly(
        np.array([[-16.0, -34.0], [16.0, -34.0], [20.0, -14.0], [20.0, 14.0], [16.0, 34.0], [-16.0, 34.0], [-20.0, 14.0], [-20.0, -14.0]], dtype=np.float64),
        z_thick=9.2, bevel=1.5, bot_bevel=0.35, name="vi_ctr_bar",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 18.0, 8.8, 12.8, 5.2, 7.8, z_base=4.0, z_skirt=8.0, z_ridge=11.2, z_groove=8.2)
    gem = _faceted_emerald_gem(0.0, 0.0, 4.8, 7.2, z_base=5.8, z_girdle=9.2, z_table=12.4, name="vi_corset_gem")
    bolts = union_all([
        _hex_bolt_boss(sx * 11.5, sy * 24.0, 2.5, 6.0, 10.2)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])

    body = clip_flat_back(union_all([mirror_x_union(side_r), ctr_bar, bez, gem, bolts]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="y", magnets_xy=[(-24.0, 0.0, 8.2), (24.0, 0.0, 8.2)])
    return _ground_manifold(body, center_xy=True)


def build_c005_h03_vi_forearm_hextech_cuff() -> mf.Manifold:
    """Curved forearm Hextech cuff-collar bracket with piston louver ribs & hex bolts."""
    W, H = 112.0, 68.0
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-hw + 8.0, -hh], [hw - 8.0, -hh], [hw, -hh + 10.0], [hw, hh - 10.0],
        [hw - 8.0, hh], [-hw + 8.0, hh], [-hw, hh - 10.0], [-hw, -hh + 10.0],
    ], dtype=np.float64)), max_edge=2.8)
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.5, bot_bevel=0.4, name="vi_cuff_base")
    # Recessed piston louver channel in center
    bay = _chamfered_box(58.0, 34.0, 2.8, bevel=0.6, cx=0.0, cy=0.0, z0=3.8)
    ribs = union_all([
        _chamfered_box(52.0, 4.2, 3.2, bevel=0.55, cx=0.0, cy=float(ry), z0=3.6)
        for ry in (-11.0, -3.7, 3.7, 11.0)
    ])
    # Twin sculpted C^2 Hextech conduit pipes framing upper & lower cuff collars
    for sy in (-1.0, 1.0):
        pipe_c = [(-50.0, sy * 24.0), (-24.0, sy * 26.5), (0.0, sy * 27.5), (24.0, sy * 26.5), (50.0, sy * 24.0)]
        pipe_hw = [4.0, 4.6, 5.2, 4.6, 4.0]
        ribs = ribs + _ribbon_from_centerline(pipe_c, pipe_hw, prof_concave_fluted_band(z_foot=3.2, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.6), n_s=64, n_u=20, name=f"vi_pipe_{int(sy)}")
    # 6 heavy Enforcer hex bolts + central Hextech diamond knuckle boss
    bolts = union_all([
        _hex_bolt_boss(sx * 42.0, ry, 2.8, 3.0, 7.6)
        for sx in (-1.0, 1.0) for ry in (-16.0, 0.0, 16.0)
    ])
    ctr = _faceted_emerald_gem(0.0, 0.0, 7.2, 9.4, z_base=3.2, z_girdle=7.6, z_table=10.6, name="vi_cuff_gem")

    flat = clip_flat_back_mm((base - bay) + ribs + bolts + ctr)
    brs = [
        _make_clean_underside_bridge(-42.0, 0.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(42.0, 0.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=46.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c005_p01_enforcer_collar_clasp() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[-17.0, 21.0], [17.0, 21.0], [19.0, 2.0], [0.0, -21.0], [-19.0, 2.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="vi_collar_clasp")
    v_cut = _chamfered_box(18.0, 18.0, 2.2, bevel=0.45, cx=0.0, cy=0.0, z0=4.8).rotate([0.0, 0.0, 45.0]).translate([0.0, 4.0, 0.0])
    rivs = union_all([_hex_bolt_boss(rx, ry, 2.3, 4.0, 7.2) for (rx, ry) in [(-11.0, 13.0), (11.0, 13.0), (0.0, -11.0)]])
    m = clip_flat_back((body - v_cut) + rivs, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=5.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


def build_c005_p03_hextech_armor_stud() -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 6.0
    hex_o = np.column_stack([12.0 * np.cos(ang), 12.0 * np.sin(ang)])
    body = _beveled_poly(hex_o, z_thick=6.4, bevel=1.6, bot_bevel=0.35, name="vi_hex_stud")
    bolt = _hex_bolt_boss(0.0, 0.0, 5.4, 3.8, 8.2)
    m = clip_flat_back(body + bolt, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c005_p04_enforcer_shield_badge() -> mf.Manifold:
    return make_chamfered_faction_badge(w_mm=54.0, h_mm=62.0, shape="shield", z_thick=6.4, recess_depth=1.8, emblem_style="gear", mount="brooch_magnet")


def build_c005_p05_corset_lacing_plate() -> mf.Manifold:
    """Riveted armored side-corset lacing plate with 3 brass bolt bosses & beveled lacing slot."""
    body = _chamfered_box(48.0, 62.0, 6.2, bevel=1.4, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(7.0, 42.0, 0.0, 6.2, flare=0.85, cx=-13.0, cy=0.0)
    bolts = union_all([_hex_bolt_boss(11.0, float(ry), 3.4, 3.6, 8.0) for ry in (-18.0, 0.0, 18.0)])
    rib = _chamfered_box(5.2, 48.0, 2.2, bevel=0.5, cx=-1.0, cy=0.0, z0=5.2)
    m = clip_flat_back((body - slot) + bolts + rib, z_min=0.0)
    m = apply_magnet_pocket(m, cx=11.0, cy=0.0, dia=8.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=11.0, cy=18.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C006: AKALI — The Rogue Assassin (Base / K/DA ALL OUT Game Canon)
# ---------------------------------------------------------------------------
def build_c006_h01_akali_cyberninja_halfmask(with_rig: bool = True) -> mf.Manifold:
    """
    Adult mannequin-fitted K/DA / Kinkou Cyber-Ninja Half-Mask (IPD=64mm nasal clearance,
    r_horiz=78.5, r_vert=128.0). `with_rig=True` adds 2 underside elastic bridges -> EXACT +2 genus!
    """
    outer = _ensure_ccw(np.array([
        [0.0, 26.0], [-14.0, 17.0], [-42.0, 22.0], [-74.0, 12.0],
        [-70.0, -18.0], [-46.0, -40.0], [-20.0, -52.0], [0.0, -56.0],
        [20.0, -52.0], [46.0, -40.0], [70.0, -18.0], [74.0, 12.0],
        [42.0, 22.0], [14.0, 17.0],
    ], dtype=np.float64))
    thick = 5.2

    # Sculpted aggressive dorsal nose-bridge armor keel
    nose_c = [(0.0, 22.0), (0.0, 2.0), (0.0, -24.0), (0.0, -50.0)]
    nose_hw = [6.5, 11.5, 10.0, 5.5]
    nose_keel = _ribbon_from_centerline(nose_c, nose_hw, prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 4.4, sharpness=0.72), n_s=48, n_u=22, z_base=0.4, name="akali_nose_keel")

    # Swept K/DA & Kinkou armored cheekbone chevron wings (mirrored)
    chk_c = [(14.0, -4.0), (34.0, 6.0), (58.0, 4.0), (64.0, -12.0)]
    chk_hw = [4.5, 6.4, 5.8, 3.0]
    cheek_r = _ribbon_from_centerline(chk_c, chk_hw, prof_acanthus_blade(z_foot_L=thick - 0.6, z_foot_R=thick - 0.6, z_peak_fn=thick + 3.0, ridge_u=0.45), n_s=44, n_u=20, z_base=0.4, name="akali_cheek_r")

    # Sculpted geometric K/DA neon fang-smile V-fang reliefs across lower jaw!
    fang_r = union_all([
        _beveled_poly(
            np.array([[fx - 4.0, fy + 8.0], [fx + 4.0, fy + 8.0], [fx + 1.0, fy - 6.0]], dtype=np.float64),
            z_thick=thick + 2.4, bevel=0.75, z_base=thick - 1.2, bot_bevel=0.0, name=f"akali_fang_{k}",
        )
        for k, (fx, fy) in enumerate([(12.0, -24.0), (24.0, -21.0), (36.0, -16.0)])
    ])
    # Tactile cyber-breather louver grooves recessed into jaw cheeks (rotate locally BEFORE translating!)
    vents_r = union_all([
        _chamfered_box(16.0, 2.6, 2.2, bevel=0.35, cx=0.0, cy=0.0, z0=thick - 1.4).rotate([0.0, 0.0, -18.0]).translate([46.0, float(vy), 0.0])
        for vy in (-10.0, -17.0, -24.0)
    ])
    studs_r = _hex_bolt_boss(58.0, 10.0, 2.4, thick - 1.0, thick + 1.8) + _hex_bolt_boss(50.0, -26.0, 2.4, thick - 1.0, thick + 1.8)

    bridges = [
        (-56.0, -2.0, 10.4, 2.8, 9.8, "y"),
        (56.0, -2.0, 10.4, 2.8, 9.8, "y"),
    ]
    return _build_custom_mannequin_mask(
        outer_ccw=outer,
        eye_cutouts=[],
        relief_parts=[nose_keel, mirror_x_union(cheek_r + fang_r + studs_r)],
        groove_cuts=[mirror_x_union(vents_r)],
        shell_thick_mm=thick,
        r_horiz=78.5,
        r_vert=128.0,
        bridges=bridges,
        with_rig=with_rig,
        max_edge_mm=2.0,
    )


def build_c006_h02_akali_dragon_clasp_plaque() -> mf.Manifold:
    """Kinkou / K/DA geometric dragon-clasp hairpin & belt plaque with sweeping dragon horns."""
    # Angular Kinkou backing shield
    back = _beveled_poly(
        _ensure_ccw(np.array([
            [0.0, 26.0], [-20.0, 19.0], [-44.0, 10.0], [-46.0, -6.0],
            [-24.0, -22.0], [0.0, -28.0], [24.0, -22.0], [46.0, -6.0], [44.0, 10.0], [20.0, 19.0],
        ], dtype=np.float64)),
        z_thick=4.8, bevel=1.35, bot_bevel=0.35, name="akali_dragon_back",
    )
    # Swept C^2 dragon-wing & horn scroll blades (Right half mirrored)
    w1_c = [(10.0, 4.0), (24.0, 14.0), (40.0, 17.0), (48.0, 6.0)]
    w1_hw = [3.6, 5.2, 4.4, 1.3]
    w2_c = [(10.0, -8.0), (26.0, -6.0), (42.0, -12.0), (40.0, -22.0)]
    w2_hw = [3.2, 4.6, 3.8, 1.2]
    horn_c = [(4.0, 12.0), (10.0, 24.0), (18.0, 32.0)]
    horn_hw = [3.2, 2.8, 1.1]
    dragon_r = (
        _ribbon_from_centerline(w1_c, w1_hw, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=8.4, ridge_u=0.44), n_s=48, n_u=22, name="akali_drg_w1")
        + _ribbon_from_centerline(w2_c, w2_hw, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.8, ridge_u=0.44), n_s=44, n_u=20, name="akali_drg_w2")
        + _ribbon_from_centerline(horn_c, horn_hw, prof_baroque_keel(z_foot=2.4, z_peak_fn=8.0, sharpness=0.70), n_s=36, n_u=18, name="akali_drg_horn")
    )
    # Central hexagonal jade/iridescent diamond prism core + deep V-groove bezel
    bez = make_beveled_diamond_bezel_mm(0.0, -1.0, 15.0, 19.5, 11.0, 14.2, 6.4, 8.6, z_base=1.8, z_skirt=4.8, z_ridge=9.2, z_groove=6.0)
    gem = _faceted_emerald_gem(0.0, -1.0, 5.8, 8.0, z_base=3.8, z_girdle=7.2, z_table=10.6, name="akali_drg_gem")
    beads = union_all([
        make_domed_bead_mm(sx * 31.0, sy * 2.0, 2.4, 2.4, z_base=2.2, z_foot=4.8, z_peak=7.8, n_ang=20, n_rad=8)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])

    body = clip_flat_back(union_all([back, bez, gem, beads, mirror_x_union(dragon_r)]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-22.0, 0.0, 8.2), (22.0, 0.0, 8.2)], hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(body, center_xy=True)


def build_c006_h03_akali_consafe_kunai() -> mf.Manifold:
    """Con-safe Ionian throwing kunai enhanced with Kinkou winged guard crests & fluted pommel."""
    base = make_kunai_or_holster_clip(part="kunai", length_mm=188.0)
    bb = base.bounding_box()
    # Grounded kunai centered in XY; guard sits near Y = -9.0mm relative to bbox center
    yc_guard = bb[1] + 84.0
    wing_c = [(8.0, yc_guard - 2.0), (16.0, yc_guard + 2.0), (22.0, yc_guard + 8.0)]
    wing_hw = [3.6, 4.2, 1.4]
    w_r = _ribbon_from_centerline(wing_c, wing_hw, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=9.8, ridge_u=0.45), n_s=36, n_u=18, name="akali_kunai_wing")
    return _ground_manifold(clip_flat_back(base + mirror_x_union(w_r), z_min=0.0), center_xy=True)


def build_c006_p02_kda_diamond_buckle() -> mf.Manifold:
    base = make_tactical_qr_buckle(25.0, style="hex_clasp", z_thick=8.2, part="frame_onepiece")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.5, 10.5, z_base=5.2, z_girdle=8.2, z_apex=11.0)
    return _ground_manifold(clip_flat_back(base + gem, z_min=0.0), center_xy=True)


def build_c006_p03_kinkou_sleeve_clip() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[-14.0, 20.0], [14.0, 20.0], [16.0, -2.0], [0.0, -22.0], [-16.0, -2.0]], dtype=np.float64))
    body = _beveled_poly(pts, z_thick=5.8, bevel=1.35, bot_bevel=0.35, name="akali_sleeve_clip")
    # Sculpted C^2 Kinkou cyber-chevron rib + corner hex bolts + bottom diamond gem
    chev_c = [(-11.0, -3.0), (-5.5, 4.0), (0.0, 9.5), (5.5, 4.0), (11.0, -3.0)]
    chev_rib = _ribbon_from_centerline(chev_c, [2.2, 2.8, 3.2, 2.8, 2.2], prof_baroque_keel(z_foot=4.2, z_peak_fn=7.8, sharpness=0.72), n_s=44, n_u=18, z_base=2.2, name="akali_clip_rib")
    bolts = _hex_bolt_boss(-9.5, 13.5, 2.2, 3.6, 6.8) + _hex_bolt_boss(9.5, 13.5, 2.2, 3.6, 6.8)
    gem = make_faceted_diamond_gem_mm(0.0, -9.5, 3.6, 5.4, z_base=3.0, z_girdle=5.8, z_apex=8.2)
    m = clip_flat_back(body + chev_rib + bolts + gem, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=4.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.0, z_floor=1.25, open_dir="+y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C007: SERAPHINE — The Starry-Eyed Songstress (Base / K/DA Game Canon)
# ---------------------------------------------------------------------------
def build_c007_h01_seraphine_starwing_headphone() -> mf.Manifold:
    """Star-Wing K/DA Headphone Earcup Pair built from clean revolved cyber_round cup + twin perpendicular C^2 star-wing feathers & 4-pt star."""
    cup = make_tactical_headphone_cup(w_mm=68.0, h_mm=84.0, z_depth=23.0, style="cyber_round", headband_slot_w=14.5)
    bb = cup.bounding_box()
    cx_cup = 0.5 * (bb[0] + bb[3])
    cy_cup = 0.5 * (bb[1] + bb[4]) - 5.0
    # Primary soaring K/DA acoustic star-wing + secondary lower feather wing (strict perpendicular centerline -> 0.00 upZ0 & 0.00 SI!)
    w1_c = [(cx_cup - 22.0, cy_cup + 6.0), (cx_cup - 40.0, cy_cup + 22.0), (cx_cup - 54.0, cy_cup + 42.0)]
    w1_hw = [5.4, 7.2, 1.6]
    wing1 = _ribbon_from_centerline(w1_c, w1_hw, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=15.0, ridge_u=0.45), n_s=44, n_u=20, name="sera_hp_wing1")
    w2_c = [(cx_cup - 26.0, cy_cup - 8.0), (cx_cup - 42.0, cy_cup + 6.0), (cx_cup - 50.0, cy_cup + 24.0)]
    w2_hw = [4.4, 5.6, 1.4]
    wing2 = _ribbon_from_centerline(w2_c, w2_hw, prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=13.0, ridge_u=0.45), n_s=40, n_u=20, name="sera_hp_wing2")
    star_cap = make_orthogonal_4pt_star_mm(cx_cup, cy_cup, 15.0, 17.0, 17.0, 4.8, 4.8, z_base=18.5, z_skirt=21.2, z_valley=22.4, z_apex=25.2, name="sera_hp_star")
    pearls = union_all([
        make_domed_bead_mm(cx_cup + 22.0 * math.cos(math.radians(a)), cy_cup + 22.0 * math.sin(math.radians(a)), 2.2, 2.2, z_base=19.0, z_foot=22.4, z_peak=24.8, n_ang=18, n_rad=7)
        for a in range(0, 360, 45)
    ])
    return _ground_manifold(clip_flat_back(cup + wing1 + wing2 + star_cap + pearls, z_min=0.0), center_xy=True)


def build_c007_h02_seraphine_crystal_starwing_crown() -> mf.Manifold:
    """Curved faceted crystal star-wing hair-crown with sweeping songbird wings & MW_66 bridges."""
    half_w = 75.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 9.5 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 4.4 - 1.2 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
            n_s=96, n_u=24, z_base=-1.0, name="sera_crown_band",
        )
    )
    # Twin layered sweeping crystal songbird wings rising symmetrically from brow band
    w1_c = [(10.0, 12.0), (26.0, 26.0), (46.0, 36.0), (66.0, 30.0)]
    w1_hw = [4.0, 6.0, 5.2, 1.4]
    w2_c = [(18.0, 9.0), (38.0, 18.0), (58.0, 19.0), (72.0, 10.0)]
    w2_hw = [3.6, 5.0, 4.2, 1.3]
    wings_r = (
        _ribbon_from_centerline(w1_c, w1_hw, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=7.2, ridge_u=0.44), n_s=52, n_u=22, name="sera_cr_w1")
        + _ribbon_from_centerline(w2_c, w2_hw, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.4, ridge_u=0.44), n_s=48, n_u=20, name="sera_cr_w2")
        + _beveled_bar_2d((28.0, 7.5), (34.0, 29.0), width=4.0, z_thick=4.6, bevel=0.7)
        + _faceted_emerald_gem(36.0, 24.0, 4.2, 6.2, z_base=1.8, z_girdle=5.6, z_table=8.2, rot_deg=-20.0, name="sera_cr_gem_r")
    )
    # Central towering 8-point radiant idol star + faceted emerald prism + acoustic pearls
    star8 = make_radial_star_mm(0.0, 26.0, n_points=8, r_outer_even=20.0, r_outer_odd=13.5, r_valley=7.2, z_base=0.0, z_skirt=2.4, z_valley=5.4, z_apex=8.8, name="sera_cr_star")
    ctr_gem = _faceted_emerald_gem(0.0, 26.0, 5.0, 7.2, z_base=3.0, z_girdle=6.8, z_table=10.2, name="sera_cr_ctr_gem")
    stem = _beveled_bar_2d((0.0, 8.0), (0.0, 26.0), width=6.2, z_thick=5.4, bevel=0.8)
    pearls = union_all([
        make_domed_bead_mm(sx * px, py, 2.4, 2.4, z_base=0.0, z_foot=2.6, z_peak=6.0, n_ang=20, n_rad=8)
        for sx in (-1.0, 1.0) for (px, py) in [(16.0, 9.0), (34.0, 7.2), (52.0, 4.8)]
    ])

    flat = clip_flat_back_mm(union_all([band, star8, ctr_gem, stem, pearls, mirror_x_union(wings_r)]))
    xb = 48.0
    yb = 9.5 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 9.5, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c007_h03_seraphine_acoustic_brooch() -> mf.Manifold:
    """Scalloped 12-lobe acoustic chest brooch with concentric soundwave rings & treble-star gem."""
    shell = _beveled_poly(_poly_scallop(0.0, 0.0, 32.0, 3.6, n_lobes=12, n_pts=96), z_thick=5.4, bevel=1.5, bot_bevel=0.35, name="sera_brooch_shell")
    ring_out = _sculpted_fluted_ring(0.0, 0.0, r_in=21.5, r_out=27.5, z_foot=3.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.8, n_seg=72, n_u=22, name="sera_wave_out")
    ring_in = _sculpted_fluted_ring(0.0, 0.0, r_in=12.5, r_out=17.5, z_foot=3.2, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.4, n_seg=64, n_u=20, name="sera_wave_in")
    star4 = make_orthogonal_4pt_star_mm(0.0, 0.0, 16.0, 20.0, 20.0, 5.4, 5.4, z_base=2.2, z_skirt=5.4, z_valley=7.6, z_apex=10.6, name="sera_brooch_star")
    gem = _faceted_emerald_gem(0.0, 0.0, 5.2, 6.8, z_base=4.8, z_girdle=8.4, z_table=11.6, name="sera_brooch_gem")
    beads = union_all([
        make_domed_bead_mm(31.0 * math.cos(math.radians(k * 30.0)), 31.0 * math.sin(math.radians(k * 30.0)), 2.2, 2.2, z_base=2.4, z_foot=5.0, z_peak=7.6, n_ang=18, n_rad=7)
        for k in range(12)
    ])
    bail = make_jump_ring_eyelet(0.0, -37.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.0, bevel=0.7, n_seg=36)

    body = clip_flat_back(union_all([shell, ring_out, ring_in, star4, gem, beads, bail]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 18.0), (0.0, -18.0)])
    return _ground_manifold(body, center_xy=True)


def build_c007_p01_crystal_star_hairclip() -> mf.Manifold:
    back = _beveled_poly(_poly_scallop(0.0, 0.0, 17.5, 2.2, n_lobes=10, n_pts=60), z_thick=4.8, bevel=1.0, name="sera_hc_back")
    star = make_radial_star_mm(0.0, 0.0, n_points=5, r_outer_even=16.0, r_outer_odd=16.0, r_valley=6.8, z_base=2.4, z_skirt=4.8, z_valley=6.2, z_apex=8.6)
    m = clip_flat_back(back + star, z_min=0.0)
    m = _apply_safe_rear_mount(m, mount="hair_clip", w_mm=36.0, h_mm=36.0, z_floor_avail=4.6, cy_hint=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c007_p02_starlight_belt_buckle() -> mf.Manifold:
    ctr = make_orthogonal_4pt_star_mm(0.0, 0.0, 12.0, 16.0, 16.0, 4.4, 4.4, z_base=4.2, z_skirt=6.8, z_valley=8.4, z_apex=10.8)
    return _make_ornate_buckle_frame(webbing_w_mm=25.0, outer_w_mm=56.0, outer_h_mm=44.0, z_thick=7.4, center_motif=ctr)


def build_c007_p03_acoustic_cuff_ring() -> mf.Manifold:
    star = make_radial_star_mm(0.0, 13.0, n_points=5, r_outer_even=6.8, r_outer_odd=6.8, r_valley=3.0, z_base=0.0, z_skirt=3.6, z_valley=5.6, z_apex=8.4)
    return _make_wearable_ring(inner_dia_mm=20.0, band_w_mm=7.4, band_thick_mm=3.2, crest=star)


def build_c007_p04_stage_star_collar_emblem() -> mf.Manifold:
    base = _beveled_poly(_poly_scallop(0.0, 0.0, 27.0, 2.8, n_lobes=10, n_pts=80), z_thick=5.4, bevel=1.4, bot_bevel=0.35, name="sera_col_base")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=14.5, r_out=20.0, z_foot=3.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.8, n_seg=60, n_u=18, name="sera_col_ring")
    star = make_radial_star_mm(0.0, 0.0, n_points=5, r_outer_even=18.5, r_outer_odd=18.5, r_valley=7.6, z_base=2.8, z_skirt=5.4, z_valley=7.0, z_apex=9.8)
    m = clip_flat_back(base + ring + star, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c007_p05_starlight_boot_wing_clip() -> mf.Manifold:
    base = _beveled_poly(_poly_circle(0.0, 0.0, 16.0, 14.0, n=40), z_thick=5.2, bevel=1.1, name="sera_bw_base")
    w1_r = _ribbon_from_centerline([(6.0, 2.0), (18.0, 9.0), (29.0, 12.0)], [4.2, 5.4, 1.4], prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=7.4, ridge_u=0.45), n_s=40, n_u=18, z_base=0.0, name="sera_bw_1")
    w2_r = _ribbon_from_centerline([(8.0, -5.0), (20.0, -2.0), (27.0, -7.0)], [3.6, 4.4, 1.4], prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=6.8, ridge_u=0.45), n_s=36, n_u=18, z_base=0.0, name="sera_bw_2")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 8.2, z_base=2.8, z_girdle=5.8, z_apex=8.8)
    m = clip_flat_back(base + mirror_x_union(w1_r + w2_r) + gem, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=0.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.0, z_floor=1.25, open_dir="-y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C008: JHIN — The Virtuoso (Default PC Game Canon)
# ---------------------------------------------------------------------------
def build_c008_h01_jhin_virtuoso_theater_mask(with_rig: bool = True) -> mf.Manifold:
    """
    Mannequin-fitted ASYMMETRICAL Baroque Virtuoso Theater Mask (IPD=64mm, r_horiz=78.5, r_vert=128):
      - Single RIGHT-eye beveled aperture (+32mm, Y=+16mm) for clean wearer vision
      - Sealed LEFT porcelain eye (-32mm) with sculpted gilded crescent eyelid & baroque temple filigree
      - Sculpted theatrical asymmetrical smiling crease, high nose keel & golden vertical panel seams
      - `with_rig=True` adds 2 solid-interior underside bridges -> EXACT +2 topological genus!
    """
    # Full classical porcelain oval theater mask outline (~150x190mm)
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    rx = 74.0 * (1.0 - 0.14 * np.maximum(0.0, -np.sin(ang)) ** 1.4)
    ry = 94.0
    outer = _ensure_ccw(np.column_stack([rx * np.cos(ang), ry * np.sin(ang)]))
    thick = 5.4

    # Single RIGHT-eye almond cutout strictly aligned at X = +32mm (IPD=64mm!)
    t_e = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    ex_r = 32.0 + 16.5 * np.cos(t_e)
    ey_r = 16.0 + 9.2 * np.sin(t_e) * (1.0 - 0.18 * np.cos(t_e))
    eye_R = _ensure_ccw(np.column_stack([ex_r, ey_r]))

    reliefs: list[mf.Manifold] = []
    grooves: list[mf.Manifold] = []

    # Sculpted classical theater nose bridge & nasal tip
    nose_c = [(0.0, 32.0), (0.0, 12.0), (0.0, -10.0), (0.0, -24.0)]
    nose_hw = [5.2, 7.6, 9.4, 6.2]
    reliefs.append(_ribbon_from_centerline(nose_c, nose_hw, prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 5.6, sharpness=0.62), n_s=48, n_u=22, z_base=0.4, name="jhin_nose"))

    # Raised baroque rim framing RIGHT open eye
    rim_in = np.column_stack([32.0 + 16.0 * np.cos(t_e), 16.0 + 8.8 * np.sin(t_e)])
    rim_out = np.column_stack([32.0 + 22.0 * np.cos(t_e), 16.0 + 14.5 * np.sin(t_e)])
    reliefs.append(clip_flat_back_mm(build_closed_ring_ribbon_mm(rim_in, rim_out, prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 2.6, sharpness=0.58), n_u=18, z_base=0.4, name="jhin_eye_rim_R")))

    # SEALED LEFT eye (-32mm): sculpted fluted gilded temple filigree scrolls + crescent tear channel!
    f1_c = [(-6.0, 56.0), (-26.0, 50.0), (-48.0, 36.0), (-60.0, 14.0), (-54.0, -10.0)]
    f1_hw = [2.8, 4.4, 4.8, 4.2, 2.4]
    f2_c = [(-14.0, 26.0), (-30.0, 32.0), (-48.0, 24.0), (-42.0, 4.0), (-20.0, 2.0)]
    f2_hw = [2.4, 3.6, 3.8, 3.2, 2.0]
    f3_c = [(-22.0, -4.0), (-34.0, -18.0), (-44.0, -40.0), (-28.0, -64.0)]
    f3_hw = [2.6, 3.4, 3.0, 1.8]
    for nm, cc, hh in [("jhin_fil1", f1_c, f1_hw), ("jhin_fil2", f2_c, f2_hw), ("jhin_fil3", f3_c, f3_hw)]:
        reliefs.append(_ribbon_from_centerline(cc, hh, prof_concave_fluted_band(z_foot=thick - 0.6, z_rim_in=thick + 2.6, z_rim_out=thick + 2.8, z_floor=thick + 1.0), n_s=52, n_u=20, z_base=0.4, name=nm))

    # Gilded forehead crown crest & right-cheek theater fold
    brow_R = [(10.0, 34.0), (30.0, 40.0), (52.0, 32.0), (62.0, 18.0)]
    reliefs.append(_ribbon_from_centerline(brow_R, [2.6, 3.8, 3.4, 2.0], prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 2.4, sharpness=0.60), n_s=40, n_u=18, z_base=0.4, name="jhin_brow_R"))
    reliefs.append(make_faceted_diamond_gem_mm(0.0, 58.0, 6.2, 11.5, z_base=thick - 0.8, z_girdle=thick + 1.4, z_apex=thick + 3.8))

    # Sculpted ASYMMETRICAL Virtuoso Theater Smile (raised sculpted cheeks + deep concave crooked smile crease!)
    lip_top_c = [(-36.0, -34.0), (-16.0, -44.0), (2.0, -46.0), (22.0, -41.0), (40.0, -28.0)]
    lip_bot_c = [(-30.0, -44.0), (-12.0, -54.0), (4.0, -56.0), (20.0, -50.0), (34.0, -38.0)]
    reliefs.append(_ribbon_from_centerline(lip_top_c, [2.2, 3.6, 4.0, 3.6, 2.4], prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 2.4, sharpness=0.52), n_s=48, n_u=18, z_base=0.4, name="jhin_lip_top"))
    reliefs.append(_ribbon_from_centerline(lip_bot_c, [1.8, 3.2, 3.6, 3.2, 2.0], prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 2.0, sharpness=0.50), n_s=44, n_u=18, z_base=0.4, name="jhin_lip_bot"))

    # Deep concave theater smile crease + sealed left-eye slit furrow (stay >= 3.2mm above Z=0!)
    smile_cut = _ribbon_from_centerline(
        [(-34.0, -38.0), (-14.0, -49.0), (3.0, -51.0), (21.0, -45.5), (38.0, -32.0)],
        [1.8, 2.6, 2.8, 2.6, 1.8],
        prof_baroque_keel(z_foot=thick + 4.0, z_peak_fn=thick + 6.0, sharpness=0.3),
        n_s=48, n_u=14, z_base=thick - 2.0, name="jhin_smile_groove",
    )
    eye_L_furrow = _ribbon_from_centerline(
        [(-45.0, 14.0), (-32.0, 18.0), (-19.0, 14.0)],
        [1.4, 2.4, 1.4],
        prof_baroque_keel(z_foot=thick + 4.0, z_peak_fn=thick + 6.0, sharpness=0.3),
        n_s=32, n_u=12, z_base=thick - 2.0, name="jhin_eyeL_furrow",
    )
    grooves.extend([smile_cut, eye_L_furrow])

    # Symmetrical guaranteed-interior temple bridges strictly in solid lower-temple margins (away from eye_R!)
    bridges = [
        (-54.0, -14.0, 10.4, 2.8, 9.8, "y"),
        (54.0, -14.0, 10.4, 2.8, 9.8, "y"),
    ]
    return _build_custom_mannequin_mask(
        outer_ccw=outer,
        eye_cutouts=[eye_R],
        relief_parts=reliefs,
        groove_cuts=grooves,
        shell_thick_mm=thick,
        r_horiz=78.5,
        r_vert=128.0,
        bridges=bridges,
        with_rig=with_rig,
        max_edge_mm=2.0,
    )


def build_c008_h02_jhin_shoulder_armor_plaque() -> mf.Manifold:
    """Curved gilded right-shoulder mechanical armor plaque with Whisper rotary drum boss & scrolls."""
    # Asymmetrical swept Jhin right-shoulder dome housing silhouette
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-10.0, 54.0], [-46.0, 44.0], [-70.0, 14.0], [-66.0, -24.0],
        [-34.0, -52.0], [12.0, -54.0], [54.0, -34.0], [74.0, 0.0],
        [62.0, 36.0], [28.0, 52.0],
    ], dtype=np.float64)), max_edge=2.8)
    plate = _beveled_poly(outer, z_thick=5.8, bevel=1.8, bot_bevel=0.45, center_peak_add=0.8, name="jhin_shldr_plate")

    # Sweeping baroque gilded concave-fluted border ribs
    r1_c = [(-60.0, -16.0), (-56.0, 22.0), (-26.0, 44.0), (16.0, 46.0), (54.0, 28.0)]
    r1_hw = [3.4, 4.6, 5.2, 4.8, 3.4]
    r2_c = [(-54.0, -30.0), (-20.0, -44.0), (24.0, -42.0), (58.0, -18.0)]
    r2_hw = [3.2, 4.4, 4.4, 3.2]
    rib1 = _ribbon_from_centerline(r1_c, r1_hw, prof_concave_fluted_band(z_foot=3.0, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.6), n_s=72, n_u=22, name="jhin_shldr_r1")
    rib2 = _ribbon_from_centerline(r2_c, r2_hw, prof_concave_fluted_band(z_foot=3.0, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.4), n_s=64, n_u=22, name="jhin_shldr_r2")

    # Mechanical Whisper rotary 4-chamber drum boss protruding asymmetrically at (+10, +4)!
    drum_prof = np.array([
        [0.0, 3.0], [24.0, 3.0], [24.0, 8.2], [25.4, 9.6], [25.4, 12.0],
        [22.5, 14.2], [17.0, 14.2], [15.5, 11.4], [0.0, 11.4],
    ], dtype=np.float64)
    drum = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(drum_prof)]), circular_segments=56).translate([10.0, 4.0, 0.0])
    # 4 recessed chamber sockets around the Whisper drum + domed center hub + 4 ornamental floral studs
    ch_cuts = union_all([
        mf.Manifold.cylinder(4.8, 4.4, 4.8, circular_segments=24).translate([10.0 + 10.2 * math.cos(math.radians(a)), 4.0 + 10.2 * math.sin(math.radians(a)), 9.6])
        for a in (45.0, 135.0, 225.0, 315.0)
    ])
    drum_hub = make_domed_bead_mm(10.0, 4.0, 4.6, 4.6, z_base=8.0, z_foot=11.2, z_peak=14.6, n_ang=26, n_rad=9)
    # 4 floral pearl studs on the left porcelain armor field (Jhin's obsession with 4!)
    studs = union_all([
        make_domed_bead_mm(px, py, 3.8, 3.8, z_base=2.4, z_foot=5.8, z_peak=9.4, n_ang=24, n_rad=9)
        for (px, py) in [(-38.0, 18.0), (-44.0, -4.0), (-26.0, -24.0), (-22.0, 4.0)]
    ])

    flat = clip_flat_back_mm((plate + rib1 + rib2 + drum - ch_cuts) + drum_hub + studs)
    brs = [
        _make_clean_underside_bridge(-36.0, 0.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(36.0, 0.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=126.0, bridges=None, max_edge_mm=2.2)


def build_c008_h03_jhin_4chamber_cartridge_buckle() -> mf.Manifold:
    """Baroque 4-chamber cartridge waist belt buckle with EXACTLY FOUR sculpted golden Whisper shells."""
    W, H, Z = 114.0, 66.0, 8.8
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [-hw + 9.0, -hh], [hw - 9.0, -hh], [hw, -hh + 10.0], [hw, hh - 10.0],
        [hw - 9.0, hh], [-hw + 9.0, hh], [-hw, hh - 10.0], [-hw, -hh + 10.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.4, name="jhin_4ch_body")
    bay = _chamfered_box(66.0, 46.0, 3.6, bevel=0.8, cx=0.0, cy=0.0, z0=Z - 2.6)
    s_l = _beveled_slot_cutter(6.2, 32.0, 0.0, Z, flare=0.9, cx=-44.0, cy=0.0)
    s_r = _beveled_slot_cutter(6.2, 32.0, 0.0, Z, flare=0.9, cx=44.0, cy=0.0)
    frame = body - (bay + s_l + s_r)

    # Baroque fluted upper & lower scroll arches framing the 4-chamber bay
    arch_top_c = [(-38.0, 26.0), (-18.0, 31.0), (0.0, 33.0), (18.0, 31.0), (38.0, 26.0)]
    arch_bot_c = [(-38.0, -26.0), (-18.0, -31.0), (0.0, -33.0), (18.0, -31.0), (38.0, -26.0)]
    arch_hw = [2.6, 3.6, 4.2, 3.6, 2.6]
    arches = (
        _ribbon_from_centerline(arch_top_c, arch_hw, prof_concave_fluted_band(z_foot=5.2, z_rim_in=10.0, z_rim_out=10.4, z_floor=8.0), n_s=64, n_u=20, name="jhin_b_top")
        + _ribbon_from_centerline(arch_bot_c, arch_hw, prof_concave_fluted_band(z_foot=5.2, z_rim_in=10.0, z_rim_out=10.4, z_floor=8.0), n_s=64, n_u=20, name="jhin_b_bot")
    )

    # EXACTLY FOUR golden sculpted Whisper cartridges + baroque retaining cradle band!
    unit_shell = _revolved_cartridge(radius=5.2, length=42.0, n_seg=36)
    shells = [unit_shell.translate([sx, 0.0, Z - 5.0]) for sx in (-21.0, -7.0, 7.0, 21.0)]
    cradle_bar = _chamfered_box(68.0, 9.0, 4.0, bevel=0.8, cx=0.0, cy=0.0, z0=Z - 0.6)
    pearls = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=6.0, z_foot=8.6, z_peak=11.4, n_ang=22, n_rad=8)
        for (px, py) in [(-49.0, 24.0), (49.0, 24.0), (-49.0, -24.0), (49.0, -24.0)]
    ])
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 6.2, z_base=7.8, z_girdle=10.6, z_apex=13.0)

    full = clip_flat_back(union_all([frame, arches, cradle_bar, pearls, ctr_gem] + shells), z_min=0.0)
    full = add_flat_brooch_rig_mm(full, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(full, center_xy=True)


def build_c008_p01_baroque_coat_button() -> mf.Manifold:
    base = _beveled_poly(_poly_scallop(0.0, 0.0, 12.2, 1.2, n_lobes=8, n_pts=64), z_thick=5.4, bevel=1.2, name="jhin_btn")
    recess = mf.Manifold.cylinder(2.0, 8.8, 9.4, circular_segments=44).translate([0.0, 0.0, 4.2])
    ros = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.6, 7.6, 7.6, 3.0, 3.0, z_base=3.2, z_skirt=4.6, z_valley=5.4, z_apex=7.2)
    m = clip_flat_back((base - recess) + ros, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.35, pocket_len=2.4, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c008_p02_golden_cuff_clasp() -> mf.Manifold:
    plate = _beveled_poly(_poly_emerald_oct(0.0, 0.0, 21.0, 13.5, cut=0.28), z_thick=5.4, bevel=1.2, name="jhin_cuff_base")
    s_c = [(-17.0, 6.0), (-6.0, 9.0), (6.0, 9.0), (17.0, 6.0)]
    rib_top = _ribbon_from_centerline(s_c, [2.0, 2.6, 2.6, 2.0], prof_baroque_keel(z_foot=3.2, z_peak_fn=7.2, sharpness=0.62), n_s=40, n_u=16, name="jhin_cuff_rib")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.2, z_base=3.0, z_girdle=5.8, z_apex=8.4)
    m = clip_flat_back(plate + rib_top + rib_top.mirror([0.0, 1.0, 0.0]) + gem, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.85)
    m = apply_recessed_stitch_tunnel(m, cx=-11.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.3, pocket_len=2.0, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=11.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.3, pocket_len=2.0, axis="y")
    return _ground_manifold(m, center_xy=True)


def build_c008_p03_virtuoso_cloak_pin() -> mf.Manifold:
    base = _beveled_poly(_poly_scallop(0.0, 0.0, 21.0, 2.4, n_lobes=4, n_pts=64), z_thick=5.8, bevel=1.4, name="jhin_cloak_pin")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=11.0, r_out=15.5, z_foot=3.2, z_rim_in=7.4, z_rim_out=7.6, z_floor=5.8, n_seg=56, n_u=18, name="jhin_cloak_ring")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.2, z_base=3.4, z_girdle=6.4, z_apex=9.2)
    m = clip_flat_back(base + ring + gem, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=25.0, width=5.4, depth=1.65)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c008_p04_virtuoso_4petal_rosette() -> mf.Manifold:
    base = _beveled_poly(_poly_scallop(0.0, 0.0, 28.0, 3.6, n_lobes=4, n_pts=80), z_thick=5.6, bevel=1.5, bot_bevel=0.35, name="jhin_ros_base")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=14.0, r_out=20.0, z_foot=3.0, z_rim_in=7.8, z_rim_out=8.2, z_floor=6.0, n_seg=64, n_u=20, name="jhin_ros_ring")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 12.0, 8.6, 8.6, 5.0, 5.0, z_base=2.8, z_skirt=5.4, z_ridge=8.8, z_groove=6.2)
    pearls = union_all([make_domed_bead_mm(23.0 * math.cos(math.radians(a)), 23.0 * math.sin(math.radians(a)), 2.8, 2.8, z_base=2.6, z_foot=5.4, z_peak=8.4, n_ang=20, n_rad=8) for a in (0.0, 90.0, 180.0, 270.0)])
    m = clip_flat_back(base + ring + bez + pearls, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C009: YONE — The Unforgotten (Default / Spirit Blossom Game Canon)
# ---------------------------------------------------------------------------
def build_c009_h01_yone_azakana_demon_halfmask(with_rig: bool = True) -> mf.Manifold:
    """
    Mannequin-fitted Split Azakana Demon Half-Mask (IPD=64mm, r_horiz=78.5, r_vert=128):
      - Sharp ASYMMETRICAL brow horns (tall swept left Azakana horn + jagged cracked right stub horn)
      - Twin fierce slanted demon eye-slits strictly centered at X = ±32mm (IPD=64mm!)
      - Diagonal jagged Azakana split-fissure groove & angular jagged cheekbone jawline
      - `with_rig=True` adds 2 solid-margin underside bridges -> EXACT +2 topological genus!
    """
    # Sharp asymmetrical angular demon half-mask silhouette
    outer = _ensure_ccw(np.array([
        [0.0, 48.0], [-18.0, 44.0], [-36.0, 74.0], [-48.0, 50.0],
        [-74.0, 24.0], [-72.0, -14.0], [-50.0, -34.0], [-22.0, -24.0],
        [0.0, -40.0], [22.0, -24.0], [50.0, -34.0], [72.0, -14.0],
        [74.0, 24.0], [44.0, 46.0], [32.0, 58.0], [18.0, 42.0],
    ], dtype=np.float64))
    thick = 5.2

    # Twin fierce slanted demon eye-slits centered at X = ±32mm, Y = +8mm
    eye_R = _ensure_ccw(np.array([
        [15.0, 2.0], [33.0, 3.0], [49.0, 14.0], [35.0, 16.5], [17.0, 10.5],
    ], dtype=np.float64))
    eye_L = _ensure_ccw(np.column_stack([-eye_R[:, 0], eye_R[:, 1]]))

    reliefs: list[mf.Manifold] = []
    grooves: list[mf.Manifold] = []

    # Sculpted tall sweeping left Azakana brow horn keel + cracked shorter right horn keel
    # Keep z_base=1.0 strictly inside the 0..5.2mm shell so ZERO coplanar Z=0 wrap slivers form!
    horn_L = _ribbon_from_centerline(
        [(-20.0, 24.0), (-32.0, 44.0), (-36.0, 66.0)],
        [4.6, 5.2, 1.8],
        prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 5.2, sharpness=0.76),
        n_s=44, n_u=20, z_base=1.0, name="yone_horn_L",
    )
    horn_R = _ribbon_from_centerline(
        [(18.0, 24.0), (28.0, 38.0), (32.0, 52.0)],
        [4.4, 4.8, 2.0],
        prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 4.4, sharpness=0.74),
        n_s=36, n_u=20, z_base=1.0, name="yone_horn_R",
    )
    # Fierce furrowed brow-knuckles & central Azakana nose blade ridge
    nose = _ribbon_from_centerline(
        [(0.0, 42.0), (0.0, 12.0), (0.0, -14.0), (0.0, -33.0)],
        [4.8, 8.0, 9.2, 4.0],
        prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 5.0, sharpness=0.74),
        n_s=44, n_u=20, z_base=1.0, name="yone_nose",
    )
    # Angular demon cheekbone armor fangs flanking both lower eyes
    cheek_r = _ribbon_from_centerline(
        [(19.0, -10.0), (40.0, -12.0), (61.0, 2.0), (65.0, 17.0)],
        [3.4, 4.8, 4.4, 2.2],
        prof_acanthus_blade(z_foot_L=thick - 0.6, z_foot_R=thick - 0.6, z_peak_fn=thick + 3.2, ridge_u=0.46),
        n_s=44, n_u=20, z_base=1.0, name="yone_cheek_r",
    )
    reliefs.extend([horn_L, horn_R, nose, mirror_x_union(cheek_r)])

    # Dramatic diagonal Azakana split-fissure crack cutting across upper forehead (clean V-engraving, no through-hole!)
    crack_cut = _ribbon_from_centerline(
        [(-16.0, 40.0), (-5.0, 26.0), (4.0, 14.0), (8.0, -8.0)],
        [1.8, 2.2, 2.0, 1.6],
        prof_baroque_keel(z_foot=thick + 7.0, z_peak_fn=thick + 9.0, sharpness=0.3),
        n_s=40, n_u=12, z_base=thick - 1.5, name="yone_crack_cut",
    )
    grooves.append(crack_cut)

    bridges = [
        (-56.0, -12.0, 10.4, 2.8, 9.8, "y"),
        (56.0, -12.0, 10.4, 2.8, 9.8, "y"),
    ]
    return _build_custom_mannequin_mask(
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


def build_c009_h02_yone_ionian_collar_yoke() -> mf.Manifold:
    """Curved Ionian collar yoke & shoulder crest with overlapping segmented sode lamellae."""
    # Swept curved Ionian collar arc (X = -82..+82mm, Y = -36..+42mm)
    xs = np.linspace(-80.0, 80.0, 17)
    ys = 18.0 * np.cos(0.5 * math.pi * xs / 80.0)
    hw_base = 22.0 - 5.0 * (np.abs(xs) / 80.0) ** 1.4
    base_yoke = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_base]),
            np.column_stack([xs, ys + hw_base]),
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.8, z_rim_out=6.2, z_floor=4.4),
            n_s=96, n_u=24, z_base=-1.0, name="yone_yoke_base",
        )
    )
    # 3 layered overlapping samurai sode-armor blade ribs fanning toward each shoulder!
    lam_r = []
    for k, (x0, x1, y_off, zpk) in enumerate([(18.0, 74.0, 14.0, 9.0), (22.0, 78.0, 2.0, 8.4), (20.0, 70.0, -10.0, 7.8)]):
        c_pts = [(x0, y_off + 6.0), (0.5 * (x0 + x1), y_off + 2.0), (x1, y_off - 8.0)]
        lam_r.append(
            _ribbon_from_centerline(c_pts, [4.6, 5.6, 2.2], prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=zpk, ridge_u=0.45), n_s=44, n_u=20, name=f"yone_lam_{k}")
        )
    # Central Azakana knotted diamond seal & lacquered brass rivets
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 18.0, 14.5, 19.0, 10.5, 14.0, 6.2, 8.6, z_base=1.8, z_skirt=5.0, z_ridge=9.6, z_groove=6.6)
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 18.0, 5.8, 8.2, z_base=4.2, z_girdle=7.6, z_apex=11.0)
    rivs = union_all([
        make_domed_bead_mm(sx * px, py, 2.6, 2.6, z_base=2.2, z_foot=5.4, z_peak=8.2, n_ang=20, n_rad=8)
        for sx in (-1.0, 1.0) for (px, py) in [(28.0, 14.0), (50.0, 6.0), (66.0, -4.0)]
    ])

    flat = clip_flat_back_mm(union_all([base_yoke, ctr_bez, ctr_gem, rivs, mirror_x_union(union_all(lam_r))]))
    brs = [
        _make_clean_underside_bridge(-48.0, 8.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(48.0, 8.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=104.0, r_vert=155.0, bridges=None, max_edge_mm=2.2)


def build_c009_h03_yone_spiritblossom_medallion() -> mf.Manifold:
    """Spirit Blossom 5-petal waist-sash medallion with concave petal ribs & inner fluted halo."""
    # Sculpted 5-petal notched Spirit Blossom base rosette
    pts = []
    for k in range(100):
        th = 2.0 * math.pi * k / 100.0 + math.pi / 2.0
        # Classic sakura notched petal profile
        pet_u = ((k % 20) / 20.0) * 2.0 - 1.0
        lobe = math.cos(0.5 * math.pi * pet_u) ** 0.55
        notch = 1.0 - 0.14 * math.exp(-((pet_u / 0.16) ** 2))
        r = 16.5 + 23.0 * lobe * notch
        pts.append((r * math.cos(th), r * math.sin(th)))
    blossom = _beveled_poly(_ensure_ccw(np.asarray(pts)), z_thick=5.4, bevel=1.6, bot_bevel=0.35, name="yone_sakura_base")

    # 5 sculpted C^2 petal midrib keels radiating cleanly out each sakura petal!
    petal_ribs = []
    for k in range(5):
        ang = math.radians(90.0 + k * 72.0)
        ca, sa = math.cos(ang), math.sin(ang)
        c_pts = [(10.0 * ca, 10.0 * sa), (21.0 * ca, 21.0 * sa), (31.0 * ca, 31.0 * sa)]
        petal_ribs.append(
            _ribbon_from_centerline(c_pts, [3.0, 4.4, 1.4], prof_baroque_keel(z_foot=3.2, z_peak_fn=7.8, sharpness=0.62), n_s=36, n_u=18, name=f"yone_pet_{k}")
        )
    # Inner concave-fluted Ionian halo ring + central Spirit-Blade diamond jewel + 5 stamen pearls
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=12.0, r_out=17.8, z_foot=3.0, z_rim_in=8.0, z_rim_out=8.4, z_floor=6.0, n_seg=64, n_u=22, name="yone_sb_ring")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.2, 11.4, z_base=3.6, z_girdle=7.6, z_apex=11.0)
    stamens = union_all([
        make_domed_bead_mm(15.0 * math.cos(math.radians(90.0 + 36.0 + k * 72.0)), 15.0 * math.sin(math.radians(90.0 + 36.0 + k * 72.0)), 2.5, 2.5, z_base=3.2, z_foot=7.0, z_peak=9.6, n_ang=20, n_rad=8)
        for k in range(5)
    ])

    body = clip_flat_back(union_all([blossom, ring, gem, stamens] + petal_ribs), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 18.0), (0.0, -18.0)])
    return _ground_manifold(body, center_xy=True)


def build_c009_p01_samurai_obi_clasp() -> mf.Manifold:
    body = _chamfered_box(56.0, 34.0, 9.2, bevel=1.5, cx=0.0, cy=0.0, z0=0.0)
    # Rear pass-through sash slot along X (26x3.2mm horizontal tunnel with 45-deg roof)
    hw, z0, th = 13.5, 1.6, 3.2
    prof = [(-hw, z0), (hw, z0), (hw, z0 + th), (hw - 1.5, z0 + th + 1.5), (-hw + 1.5, z0 + th + 1.5), (-hw, z0 + th)]
    tun = mf.Manifold.extrude(mf.CrossSection([prof]), 62.0).translate([0.0, 0.0, -31.0]).rotate([90.0, 0.0, 0.0]).rotate([0.0, 0.0, 90.0])
    # Sculpted Ionian C^2 wave scrolls framing top & bottom + 4 corner brass pearls + central diamond bezel
    w_top = _ribbon_from_centerline([(-23.0, 10.5), (-10.0, 12.5), (0.0, 11.0), (10.0, 12.5), (23.0, 10.5)], [2.0, 2.6, 2.4, 2.6, 2.0], prof_baroque_keel(z_foot=7.6, z_peak_fn=10.6, sharpness=0.65), n_s=48, n_u=18, z_base=5.8, name="yone_obi_wave")
    pearls = union_all([
        make_domed_bead_mm(sx * 21.5, sy * 10.5, 2.4, 2.4, z_base=6.4, z_foot=8.8, z_peak=11.0, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 12.5, 7.6, 9.2, 4.6, 5.8, z_base=6.0, z_skirt=8.6, z_ridge=11.0, z_groove=8.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.6, z_base=7.2, z_girdle=9.8, z_apex=12.4)
    return _ground_manifold(clip_flat_back((body - tun) + w_top + w_top.mirror([0.0, 1.0, 0.0]) + pearls + bez + gem, z_min=0.0), center_xy=True)


def build_c009_p02_azakana_demonfang_sash_clasp() -> mf.Manifold:
    """
    Sculpted Ionian Dual-Tassel Demon-Fang Obi Sash Clasp (~72x56mm):
    Swept horned Azakana crescent frame (totally distinct from rectangular buckles!) with
    twin upward demon-fang horns, dual lower silk-tassel jump-ring eyelets & split-brow gem crest.
    """
    # Swept horned Azakana demon-fang crescent body
    outer = _ensure_ccw(np.array([
        [0.0, -21.0], [-18.0, -18.0], [-33.0, -4.0], [-36.0, 26.0],
        [-22.0, 15.0], [-11.0, 19.0], [0.0, 14.0], [11.0, 19.0],
        [22.0, 15.0], [36.0, 26.0], [33.0, -4.0], [18.0, -18.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.5, bot_bevel=0.35, name="yone_df_body")
    # Twin beveled 24mm sash pass-through slots tucked cleanly inside the crescent flanks
    s_l = _beveled_slot_cutter(5.4, 23.0, 0.0, 7.4, flare=0.85, cx=-22.5, cy=0.5)
    s_r = _beveled_slot_cutter(5.4, 23.0, 0.0, 7.4, flare=0.85, cx=22.5, cy=0.5)
    chassis = body - (s_l + s_r)

    # Sweeping C^2 raised demon-fang horn keels arching up left & right horn tips!
    horn_r = _ribbon_from_centerline(
        [(10.0, -14.0), (26.0, -8.0), (32.0, 6.0), (35.0, 24.0)],
        [2.6, 3.6, 3.2, 1.2],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=10.0, sharpness=0.74),
        n_s=44, n_u=18, z_base=2.0, name="yone_df_horn",
    )
    # Central split-brow Azakana fang-crest & proud crimson faceted diamond core
    brow_r = _ribbon_from_centerline([(2.0, 4.0), (9.0, 13.0), (14.0, 15.0)], [2.4, 2.8, 1.2], prof_baroque_keel(z_foot=4.6, z_peak_fn=9.8, sharpness=0.72), n_s=28, n_u=16, z_base=2.2, name="yone_df_brow")
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 6.2, 10.6, z_base=3.8, z_girdle=7.8, z_apex=11.4)
    # Dual lower hanging silk-tassel jump-ring eyelets (X = ±14mm, Y = -22mm)
    tassel_r = make_jump_ring_eyelet(13.5, -21.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)

    m = clip_flat_back(union_all([chassis, mirror_x_union(horn_r + brow_r + tassel_r), gem]), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-2.0, dia=8.2, depth=1.95)
    return _ground_manifold(m, center_xy=True)


def build_c009_p03_ionian_cord_aglet() -> mf.Manifold:
    """Revolved fluted bamboo-and-lotus sash cord aglet (Ø14x38mm) with internal Ø5.6mm cord socket."""
    prof = np.array([
        [0.0, 0.0], [5.8, 0.0], [7.0, 4.0], [6.4, 12.0], [7.2, 16.0],
        [5.8, 20.0], [6.6, 28.0], [7.2, 34.0], [5.8, 38.0], [2.8, 38.0],
        [2.8, 22.0], [0.0, 20.0],
    ], dtype=np.float64)
    aglet = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=44)
    return _ground_manifold(aglet, center_xy=True)


def build_c009_p04_spiritblossom_tassel_plaque() -> mf.Manifold:
    base = _beveled_poly(_poly_emerald_oct(0.0, 0.0, 25.0, 28.0, cut=0.30), z_thick=5.4, bevel=1.4, bot_bevel=0.35, name="yone_tas_base")
    ring = _sculpted_fluted_ring(0.0, 2.0, r_in=12.0, r_out=17.2, z_foot=3.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.8, n_seg=56, n_u=18, name="yone_tas_ring")
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.2, 9.6, z_base=3.2, z_girdle=6.4, z_apex=9.4)
    bail = make_jump_ring_eyelet(0.0, -31.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.4, bevel=0.7, n_seg=32)
    m = clip_flat_back(base + ring + gem + bail, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 2.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C010: KINDRED — The Eternal Hunters (Lamb & Wolf — Default PC Game Canon)
# ---------------------------------------------------------------------------
def build_c010_h01_kindred_lamb_spiral_mask(with_rig: bool = True) -> mf.Manifold:
    """
    Mannequin-fitted Lamb Sculpted Spiral-Mark Mask (IPD=64mm, r_horiz=78.5, r_vert=128):
      - Smooth curved elongated ovine porcelain face silhouette (~154x192mm)
      - Twin graceful almond eye-slit apertures at X = ±32mm (IPD=64mm!)
      - Signature carved Lamb Spiral-Mark twin C^2 filigree ribbons curling across forehead & cheeks
      - `with_rig=True` adds 2 solid-interior underside bridges -> EXACT +2 topological genus!
    """
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    # Elongated ovine silhouette: broader rounded crown, tapering gently to graceful lamb muzzle at bottom
    rx = 75.0 * (1.0 - 0.24 * np.maximum(0.0, -np.sin(ang)) ** 1.35)
    ry = 95.0
    outer = _ensure_ccw(np.column_stack([rx * np.cos(ang), ry * np.sin(ang)]))
    thick = 5.2

    # Twin expressive almond Lamb eye apertures centered strictly at X = ±32mm, Y = +14mm!
    t_e = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    eye_R = _ensure_ccw(np.column_stack([
        32.0 + 16.0 * np.cos(t_e),
        14.0 + 9.5 * np.sin(t_e) * (1.0 - 0.16 * np.cos(t_e)),
    ]))
    eye_L = _ensure_ccw(np.column_stack([-eye_R[:, 0], eye_R[:, 1]]))

    reliefs: list[mf.Manifold] = []
    # Graceful sculpted ovine snout bridge
    snout = _ribbon_from_centerline(
        [(0.0, 34.0), (0.0, 8.0), (0.0, -28.0), (0.0, -68.0)],
        [5.5, 8.0, 10.5, 7.5],
        prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 5.0, sharpness=0.42),
        n_s=52, n_u=22, z_base=0.4, name="lamb_snout",
    )
    reliefs.append(snout)

    # Signature carved Lamb Spiral-Mark: sweeping mirrored twin C^2 spiral filigree swirls!
    sp_fore_r = _ribbon_from_centerline(
        [(0.0, 74.0), (18.0, 68.0), (36.0, 56.0), (42.0, 40.0), (26.0, 36.0), (14.0, 46.0), (24.0, 54.0)],
        [3.4, 3.8, 3.6, 3.2, 2.8, 2.4, 1.6],
        prof_concave_fluted_band(z_foot=thick - 0.6, z_rim_in=thick + 2.8, z_rim_out=thick + 3.0, z_floor=thick + 1.2),
        n_s=64, n_u=20, z_base=0.4, name="lamb_spiral_fore",
    )
    sp_cheek_r = _ribbon_from_centerline(
        [(46.0, -2.0), (50.0, -24.0), (36.0, -48.0), (18.0, -56.0), (14.0, -38.0), (28.0, -28.0)],
        [3.2, 3.6, 3.4, 2.8, 2.4, 1.6],
        prof_concave_fluted_band(z_foot=thick - 0.6, z_rim_in=thick + 2.6, z_rim_out=thick + 2.8, z_floor=thick + 1.1),
        n_s=56, n_u=20, z_base=0.4, name="lamb_spiral_cheek",
    )
    # Raised smooth orbital rim framing each Lamb eye
    rim_in = np.column_stack([32.0 + 15.8 * np.cos(t_e), 14.0 + 9.2 * np.sin(t_e)])
    rim_out = np.column_stack([32.0 + 21.2 * np.cos(t_e), 14.0 + 14.2 * np.sin(t_e)])
    eye_rim_r = clip_flat_back_mm(build_closed_ring_ribbon_mm(rim_in, rim_out, prof_baroque_keel(z_foot=thick - 0.6, z_peak_fn=thick + 2.4, sharpness=0.52), n_u=18, z_base=0.4, name="lamb_eye_rim"))
    reliefs.append(mirror_x_union(sp_fore_r + sp_cheek_r + eye_rim_r))

    # Central forehead teardrop crystal/mark & lamb chin dimple crest
    reliefs.append(make_faceted_diamond_gem_mm(0.0, 56.0, 5.4, 9.5, z_base=thick - 0.8, z_girdle=thick + 1.2, z_apex=thick + 3.4))

    bridges = [
        (-56.0, -10.0, 10.4, 2.8, 9.8, "y"),
        (56.0, -10.0, 10.4, 2.8, 9.8, "y"),
    ]
    return _build_custom_mannequin_mask(
        outer_ccw=outer,
        eye_cutouts=[eye_L, eye_R],
        relief_parts=reliefs,
        groove_cuts=[],
        shell_thick_mm=thick,
        r_horiz=78.5,
        r_vert=128.0,
        bridges=bridges,
        with_rig=with_rig,
        max_edge_mm=2.0,
    )


def build_c010_h02_kindred_wolf_shoulder_crest() -> mf.Manifold:
    """Wolf Jagged Faceted Companion Mask Plaque / Shoulder Crest (curved r_horiz=94, r_vert=128)."""
    R = 58.0
    Z = 10.4
    # Swept backing mantle shield so Wolf mask sits cleanly on shoulder/cape
    mantle = _beveled_poly(
        _subdivide_polygon(_ensure_ccw(np.array([
            [0.0, 54.0], [-42.0, 38.0], [-62.0, 4.0], [-48.0, -40.0], [0.0, -56.0],
            [48.0, -40.0], [62.0, 4.0], [42.0, 38.0],
        ], dtype=np.float64)), max_edge=2.8),
        z_thick=4.8, bevel=1.5, bot_bevel=0.4, name="wolf_mantle",
    )
    # Snarling angular faceted Wolf cranial shield & muzzle
    snout_pts = _ensure_ccw(np.array([
        [0.0, 34.0], [-28.0, 16.0], [-22.0, -18.0], [-14.0, -48.0], [0.0, -56.0],
        [14.0, -48.0], [22.0, -18.0], [28.0, 16.0],
    ], dtype=np.float64))
    head = make_prism_from_rings(
        rings_xy=[snout_pts, snout_pts * 0.94, snout_pts * 0.50],
        rings_z=[0.0, 6.2, Z + 1.8],
        close_bot_pt=[0.0, -6.0, 0.0], close_top_pt=[0.0, -10.0, Z + 3.2], name="wolf_cranium",
    )
    nose_keel = _ribbon_from_centerline(
        [(0.0, 30.0), (0.0, 4.0), (0.0, -28.0), (0.0, -52.0)],
        [4.0, 8.0, 7.0, 3.0],
        prof_baroque_keel(z_foot=6.0, z_peak_fn=Z + 3.4, sharpness=0.72),
        n_s=44, n_u=20, z_base=0.6, name="wolf_snout_keel",
    )
    # Swept tall jagged Wolf ears + 3 jagged cheek mane ruffs + fierce angled brows + bared fangs!
    ear_r = _beveled_poly(np.array([[10.0, 22.0], [34.0, 18.0], [46.0, 58.0], [18.0, 42.0]], dtype=np.float64), z_thick=Z + 0.8, bevel=1.6, center_peak_add=0.9, name="wolf_ear")
    mane_r = union_all([
        _beveled_poly(np.array([[16.0, y0 + 10.5], [16.0, y0 - 7.5], [xt, y0 - 13.5], [38.0, y0 + 3.5]], dtype=np.float64), z_thick=8.8, bevel=1.3, center_peak_add=0.7, name=f"wolf_mane_{k}")
        for k, (y0, xt) in enumerate([(11.0, 62.0), (-9.0, 65.0), (-29.0, 52.0)])
    ])
    brow_r = _beveled_poly(np.array([[4.0, 8.0], [28.0, 20.0], [30.0, 10.0], [6.0, 0.0]], dtype=np.float64), z_thick=Z + 2.4, bevel=0.9, z_base=5.0, name="wolf_brow")
    fang_r = _beveled_poly(np.array([[7.0, -32.0], [14.0, -30.0], [10.0, -49.0]], dtype=np.float64), z_thick=Z + 1.4, bevel=0.55, z_base=4.2, name="wolf_fang")
    # Glowing recessed eye V-slits + signature Kindred spiral forehead crest (overlaps X=0 cleanly)
    eye_cut_r = _beveled_poly(np.array([[8.0, 2.0], [25.0, 10.0], [22.0, -2.0], [9.0, -6.0]], dtype=np.float64), z_thick=5.2, bevel=0.7, z_base=Z - 1.4, bot_bevel=0.0, name="wolf_eye_cut")
    swirl_r = _ribbon_from_centerline([(-2.0, 24.0), (10.0, 28.0), (16.0, 20.0), (10.0, 14.0)], [2.0, 2.4, 2.0, 1.4], prof_baroque_keel(z_foot=7.0, z_peak_fn=Z + 2.8, sharpness=0.68), n_s=32, n_u=16, z_base=2.0, name="wolf_swirl")

    flat = clip_flat_back_mm((union_all([mantle, head, nose_keel, mirror_x_union(ear_r + mane_r + brow_r + fang_r + swirl_r)]) - mirror_x_union(eye_cut_r)))
    brs = [
        _make_clean_underside_bridge(-34.0, -4.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(34.0, -4.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=94.0, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def build_c010_h03_kindred_yinyang_medallion() -> mf.Manifold:
    """Yin-Yang Lamb-and-Wolf twin spiral chest medallion (asymmetric raised S-curve partition!)."""
    R = 36.0
    # Outer beveled runic ring + solid backing floor
    disc = _beveled_poly(_poly_circle(0.0, 0.0, R, R, n=64), z_thick=5.2, bevel=1.3, bot_bevel=0.35, name="kindred_yy_disc")
    outer_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=26.5, r_out=35.2, z_foot=2.4, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.6, n_seg=72, n_u=24, name="kindred_yy_ring")

    # Sculpted raised LAMB half (Yin-Yang S-curve boundary via clean Boolean CSG circles -> 1 monolithic island, 0 cusp slivers!)
    r_in = 27.5
    c_big = mf.CrossSection.circle(r_in, circular_segments=72)
    c_right_box = mf.CrossSection.square([r_in * 1.1, r_in * 2.2], center=False).translate([0.0, -r_in * 1.1])
    c_top = mf.CrossSection.circle(0.5 * r_in, circular_segments=48).translate([0.0, 0.5 * r_in])
    c_bot = mf.CrossSection.circle(0.5 * r_in, circular_segments=48).translate([0.0, -0.5 * r_in])
    cs_lamb = ((c_big ^ c_right_box) + c_top) - c_bot
    lamb_slices = [cs_lamb.extrude(6.8).translate([0.0, 0.0, 2.0])]
    for _k in range(1, 4):
        _cs_k = cs_lamb.offset(-0.28 * _k, mf.JoinType.Round)
        if float(_cs_k.area()) > 1.0:
            lamb_slices.append(_cs_k.extrude(0.32).translate([0.0, 0.0, 8.65 + 0.28 * (_k - 1)]))
    lamb_half = union_all(lamb_slices)

    # Raised S-curve C^2 filigree divider ribbon tracing the eternal boundary cleanly!
    s_pts = []
    for a in np.linspace(-0.5 * math.pi, 0.5 * math.pi, 12):
        s_pts.append((0.5 * r_in * math.cos(a), -0.5 * r_in + 0.5 * r_in * math.sin(a)))
    for a in np.linspace(1.5 * math.pi, 0.5 * math.pi, 12)[1:]:
        s_pts.append((0.5 * r_in * math.cos(a), 0.5 * r_in + 0.5 * r_in * math.sin(a)))
    s_rib = _ribbon_from_centerline(s_pts, [2.2] * len(s_pts), prof_baroque_keel(z_foot=4.6, z_peak_fn=9.6, sharpness=0.65), n_s=64, n_u=20, z_base=2.2, name="kindred_s_rib")

    # Twin contrasting Yin-Yang spiral eyes: recessed Wolf eye in Lamb half + raised Lamb pearl gem in Wolf half!
    wolf_eye_cut = mf.Manifold.cylinder(4.2, 6.2, 6.8, circular_segments=32).translate([0.0, 0.5 * r_in, 5.4])
    wolf_eye_gem = make_faceted_diamond_gem_mm(0.0, 0.5 * r_in, 3.8, 5.2, z_base=4.2, z_girdle=6.4, z_apex=8.8)
    lamb_eye_pearl = make_domed_bead_mm(0.0, -0.5 * r_in, 6.4, 6.4, z_base=3.4, z_foot=5.4, z_peak=10.2, n_ang=32, n_rad=10)
    # 8 carved runic beads around outer ring + top chain bail
    runes = union_all([
        make_domed_bead_mm(31.0 * math.cos(math.radians(k * 45.0)), 31.0 * math.sin(math.radians(k * 45.0)), 2.1, 2.1, z_base=5.0, z_foot=7.8, z_peak=10.0, n_ang=18, n_rad=7)
        for k in range(8)
    ])
    bail = make_jump_ring_eyelet(0.0, R + 3.2, outer_r=5.4, hole_r=2.5, z_base=0.0, z_top=5.0, bevel=0.8, n_seg=36)

    body = clip_flat_back(((disc + outer_ring + lamb_half + s_rib) - wolf_eye_cut) + wolf_eye_gem + lamb_eye_pearl + runes + bail, z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(body, center_xy=True)


def build_c010_p01_runic_strap_clip() -> mf.Manifold:
    body = _chamfered_box(38.0, 26.0, 7.4, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(23.5, 6.2, 0.0, 7.4, flare=0.8, cx=0.0, cy=-6.0)
    swirl = _ribbon_from_centerline([(-10.0, 5.0), (0.0, 8.5), (10.0, 5.0), (4.0, 2.0)], [1.6, 2.2, 1.8, 1.4], prof_baroque_keel(z_foot=5.4, z_peak_fn=8.8, sharpness=0.65), n_s=32, n_u=14, z_base=3.0, name="kindred_rune")
    m = clip_flat_back((body - slot) + swirl, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=6.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c010_p02_eternal_hunter_charm() -> mf.Manifold:
    m = _make_drop_pendant_charm(w_mm=22.0, h_mm=38.0, z_thick=6.4, fluted=True)
    m = apply_magnet_pocket(m, cx=0.0, cy=-3.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c010_p03_lamb_quiver_clasp() -> mf.Manifold:
    cresc = _ribbon_from_centerline(
        [(0.0, 12.0), (7.5, 6.0), (9.5, 0.0), (7.5, -6.0), (0.0, -12.0)],
        [1.4, 2.8, 3.2, 2.8, 1.4],
        prof_baroque_keel(z_foot=5.0, z_peak_fn=9.4, sharpness=0.68),
        n_s=36, n_u=16, z_base=3.0, name="lamb_quiv_cresc",
    )
    return _make_ornate_buckle_frame(webbing_w_mm=25.0, outer_w_mm=56.0, outer_h_mm=42.0, z_thick=7.4, center_motif=cresc + cresc.mirror([1.0, 0.0, 0.0]))


def build_c010_p04_eternal_spiral_shoulder_disc() -> mf.Manifold:
    disc = _beveled_poly(_poly_circle(0.0, 0.0, 28.0, 28.0, n=60), z_thick=5.4, bevel=1.4, bot_bevel=0.35, name="kindred_sd_disc")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=19.0, r_out=25.5, z_foot=3.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.8, n_seg=60, n_u=18, name="kindred_sd_ring")
    sp_r = _ribbon_from_centerline([(0.0, 16.0), (11.0, 12.0), (14.0, 0.0), (6.0, -8.0), (0.0, -2.0)], [2.2, 2.6, 2.6, 2.2, 1.6], prof_baroque_keel(z_foot=3.4, z_peak_fn=8.2, sharpness=0.65), n_s=44, n_u=16, z_base=2.2, name="kindred_sd_sp")
    m = clip_flat_back(disc + ring + sp_r + sp_r.rotate([0.0, 0.0, 180.0]), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C011: VIEGO — The Ruined King (Default PC Game Canon)
# ---------------------------------------------------------------------------
def build_c011_h01_viego_ruined_king_crown() -> mf.Manifold:
    """
    Floating Jagged 3-Spire Ruined King Crown Headband (curved head-contoured gothic-spire tiara
    with MW_66 rear wig-clip rig!).
    """
    half_w = 82.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 5.4 - 1.6 * (np.abs(xs) / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=5.8, z_floor=4.0),
            n_s=96, n_u=24, z_base=-1.0, name="viego_crown_band",
        )
    )
    # 1. Towering central gothic cathedral spire (~76mm tall) with razor central keel!
    ctr_spire = _ribbon_from_centerline(
        [(0.0, 6.0), (0.0, 32.0), (0.0, 60.0), (0.0, 82.0)],
        [9.5, 7.6, 4.4, 1.3],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 8.6 - 2.6 * s, sharpness=0.80),
        n_s=56, n_u=24, name="viego_ctr_spire",
    )
    # 2. Twin jagged angled outer crown spires rising sharply at X = ±42mm (flared outward like Viego's Ruined Crown!)
    side_spire_r = _ribbon_from_centerline(
        [(30.0, 6.0), (38.0, 28.0), (48.0, 54.0), (54.0, 72.0)],
        [7.6, 6.4, 3.8, 1.3],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 7.8 - 2.2 * s, sharpness=0.78),
        n_s=52, n_u=22, name="viego_side_spire",
    )
    # Secondary jagged outer crown temple-fang spires at X = ±66mm
    fang_r = _ribbon_from_centerline(
        [(56.0, 4.0), (66.0, 22.0), (74.0, 42.0)],
        [5.2, 4.0, 1.2],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.4, sharpness=0.76),
        n_s=36, n_u=18, name="viego_fang_spire",
    )
    # Pierced gothic cathedral lancet cross-ribs linking the 3 towering spires into one rock-solid crown!
    arch_r = _ribbon_from_centerline(
        [(6.0, 36.0), (18.0, 28.0), (34.0, 34.0), (46.0, 22.0), (62.0, 18.0)],
        [3.2, 3.4, 3.6, 3.2, 2.6],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.2, sharpness=0.70),
        n_s=56, n_u=20, name="viego_gothic_rib",
    )
    bar_low_r = _beveled_bar_2d((8.0, 18.0), (34.0, 16.0), width=4.4, z_thick=5.2, bevel=0.8)
    # Faceted Black-Mist emerald diamond jewel embedded at center crown base
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 18.0, 10.5, 16.5, 7.4, 11.8, 4.2, 6.8, z_base=0.0, z_skirt=2.4, z_ridge=8.8, z_groove=5.8)
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 18.0, 4.0, 6.6, z_base=3.2, z_girdle=7.0, z_apex=10.6)
    side_gem_r = make_faceted_diamond_gem_mm(38.0, 26.0, 3.2, 5.6, z_base=2.4, z_girdle=6.2, z_apex=9.0, rot_deg=-15.0)

    flat = clip_flat_back_mm(union_all([
        band, ctr_spire, ctr_bez, ctr_gem,
        mirror_x_union(union_all([side_spire_r, fang_r, arch_r, bar_low_r, side_gem_r])),
    ]))
    xb = 54.0
    yb = 9.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 9.0, 10.4, 2.6, 9.0, "y"),
        (-xb, yb, 10.4, 2.6, 9.0, "y"),
        (xb, yb, 10.4, 2.6, 9.0, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c011_h02_viego_hollowed_heart_chest_frame() -> mf.Manifold:
    """Curved hollowed-heart Black-Mist chest filigree frame with open shattered-heart center window."""
    # Open hollow gothic heart-triangle armor collar formed by continuous sweeping C^2 thorn ribbons!
    # Right half of the hollowed heart frame (mirrored across X=0 -> open center window!)
    heart_c = [(0.0, -68.0), (22.0, -44.0), (50.0, -10.0), (62.0, 26.0), (46.0, 56.0), (16.0, 62.0), (0.0, 44.0)]
    heart_hw = [6.0, 9.0, 10.5, 11.0, 9.5, 8.0, 6.2]
    frame_r = _ribbon_from_centerline(heart_c, heart_hw, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.4, z_floor=5.4), n_s=72, n_u=24, name="viego_heart_r")

    # Sweeping outer gothic Camavor collar-spike shoulder flanges + inward shattered Black-Mist fangs!
    flange_r = _ribbon_from_centerline(
        [(54.0, 12.0), (68.0, 32.0), (64.0, 62.0), (36.0, 72.0)],
        [4.2, 6.2, 5.4, 1.4],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.2, ridge_u=0.45),
        n_s=48, n_u=20, name="viego_heart_flange",
    )
    # Jagged inward mist-fang spikes pointing dramatically into the hollow chest heart!
    fang1_r = _faceted_radial_spike(0.0, 19.0, 210.0, base_half_w=4.4, z_thick=6.8, z_peak=8.8).translate([56.0, 24.0, 0.0])
    fang2_r = _faceted_radial_spike(0.0, 18.0, 155.0, base_half_w=4.2, z_thick=6.6, z_peak=8.4).translate([46.0, -14.0, 0.0])
    # Top sternum 3-spire keystone crest & bottom gothic finial spike
    top_gem = make_faceted_diamond_gem_mm(0.0, 46.0, 6.4, 11.0, z_base=2.0, z_girdle=6.8, z_apex=10.6)
    bot_spike = _faceted_radial_spike(0.0, 20.0, -90.0, base_half_w=7.0, z_thick=7.2, z_peak=9.8).translate([0.0, -64.0, 0.0])
    rivs_r = union_all([
        make_domed_bead_mm(px, py, 2.8, 2.8, z_base=2.2, z_foot=6.2, z_peak=9.2, n_ang=20, n_rad=8)
        for (px, py) in [(48.0, 48.0), (58.0, 10.0), (32.0, -34.0)]
    ])

    flat = clip_flat_back_mm(union_all([
        mirror_x_union(union_all([frame_r, flange_r, fang1_r, fang2_r, rivs_r])),
        top_gem, bot_spike,
    ]))
    brs = [
        _make_clean_underside_bridge(-52.0, 18.0, tun_w=12.0, tun_h=2.8, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(52.0, 18.0, tun_w=12.0, tun_h=2.8, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=145.0, r_vert=240.0, bridges=None, max_edge_mm=2.2)


def build_c011_h03_viego_camavor_sword_buckle() -> mf.Manifold:
    """Camavor gothic sword-belt buckle with Zweihander crossguard & 3-spire crown crest."""
    W, H, Z = 112.0, 64.0, 8.6
    hw, hh = 0.5 * W, 0.5 * H
    outer = _ensure_ccw(np.array([
        [0.0, hh + 5.0], [-hw + 14.0, hh - 4.0], [-hw, 0.0], [-hw + 14.0, -hh + 4.0], [0.0, -hh - 5.0],
        [hw - 14.0, -hh + 4.0], [hw, 0.0], [hw - 14.0, hh - 4.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.4, name="viego_buckle_body")
    s_l = _beveled_slot_cutter(6.2, 34.0, 0.0, Z, flare=0.9, cx=-38.0, cy=0.0)
    s_r = _beveled_slot_cutter(6.2, 34.0, 0.0, Z, flare=0.9, cx=38.0, cy=0.0)
    frame = body - (s_l + s_r)

    # Raised gothic border scrolls framing top & bottom arcs
    arch_c = [(-32.0, 22.0), (-16.0, 27.0), (0.0, 30.0), (16.0, 27.0), (32.0, 22.0)]
    arch_top = _ribbon_from_centerline(arch_c, [2.6, 3.6, 4.2, 3.6, 2.6], prof_concave_fluted_band(z_foot=5.0, z_rim_in=10.2, z_rim_out=10.4, z_floor=8.0), n_s=60, n_u=20, name="viego_b_top")
    # Proud Zweihander sword-crossguard & mini 3-spire Ruined Crown relief in center!
    blade_v = _ribbon_from_centerline([(0.0, -32.0), (0.0, 0.0), (0.0, 32.0)], [2.2, 6.2, 2.2], prof_baroque_keel(z_foot=5.6, z_peak_fn=11.6, sharpness=0.78), n_s=44, n_u=20, name="viego_b_blade")
    guard_h = _ribbon_from_centerline([(-28.0, 8.0), (-12.0, 4.0), (0.0, 2.0), (12.0, 4.0), (28.0, 8.0)], [2.0, 4.4, 5.2, 4.4, 2.0], prof_baroque_keel(z_foot=5.4, z_peak_fn=11.0, sharpness=0.72), n_s=48, n_u=20, name="viego_b_guard")
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.8, 9.0, z_base=6.6, z_girdle=10.4, z_apex=13.4)
    studs = union_all([
        make_domed_bead_mm(sx * 48.0, 0.0, 3.2, 3.2, z_base=4.2, z_foot=8.2, z_peak=11.0, n_ang=22, n_rad=8)
        for sx in (-1.0, 1.0)
    ])

    full = clip_flat_back(union_all([frame, arch_top, arch_top.mirror([0.0, 1.0, 0.0]), blade_v, guard_h, ctr_gem, studs]), z_min=0.0)
    full = add_flat_brooch_rig_mm(full, magnets_xy=[(-16.0, 0.0, 8.2), (16.0, 0.0, 8.2)])
    return _ground_manifold(full, center_xy=True)


def build_c011_p01_gothic_jacket_stud() -> mf.Manifold:
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 15.0, 9.2, 11.4, 6.2, 7.8, z_base=0.0, z_skirt=2.4, z_ridge=5.8, z_groove=4.2)
    pyr = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 7.6, z_base=2.8, z_girdle=5.2, z_apex=10.6)
    m = clip_flat_back(bez + pyr, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c011_p02_triangular_cuff_clasp() -> mf.Manifold:
    tri = _ensure_ccw(np.array([[-16.0, 16.0], [16.0, 16.0], [0.0, -20.0]], dtype=np.float64))
    body = _beveled_poly(tri, z_thick=5.8, bevel=1.5, bot_bevel=0.35, name="viego_cuff_tri")
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.2, 8.2, z_base=3.0, z_girdle=5.8, z_apex=9.2)
    m = clip_flat_back(body + gem, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=4.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=4.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.0, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c011_p03_ruined_collar_pin() -> mf.Manifold:
    crown = _ensure_ccw(np.array([
        [-16.0, -10.0], [16.0, -10.0], [18.0, 14.0], [9.0, 2.0], [0.0, 20.0], [-9.0, 2.0], [-18.0, 14.0],
    ], dtype=np.float64))
    body = _beveled_poly(crown, z_thick=5.8, bevel=1.2, bot_bevel=0.35, name="viego_col_pin")
    # Sculpted C^2 keel ridges up all 3 mini spires + central emerald bezel + flanking studs
    sp_c = _ribbon_from_centerline([(0.0, -8.0), (0.0, 4.0), (0.0, 18.0)], [3.2, 2.8, 1.0], prof_baroque_keel(z_foot=4.2, z_peak_fn=7.8, sharpness=0.76), n_s=32, n_u=16, z_base=2.2, name="viego_cp_mid")
    sp_r = _ribbon_from_centerline([(10.0, -7.0), (14.0, 2.0), (17.0, 12.5)], [2.6, 2.4, 1.0], prof_baroque_keel(z_foot=4.2, z_peak_fn=7.2, sharpness=0.74), n_s=28, n_u=16, z_base=2.2, name="viego_cp_side")
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 4.0, 6.2, z_base=3.2, z_girdle=6.2, z_apex=8.8)
    beads = mirror_x_union(make_domed_bead_mm(11.0, -6.0, 2.0, 2.0, z_base=3.0, z_foot=5.4, z_peak=7.2, n_ang=18, n_rad=7))
    m = clip_flat_back(body + sp_c + mirror_x_union(sp_r) + gem + beads, z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=-1.0, tang_w=6.6, tang_h=2.3, slot_depth_y=11.0, z_floor=1.25, open_dir="-y")
    return _ground_manifold(m, center_xy=True)


def build_c011_p04_camavor_cloak_clasp() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[0.0, 28.0], [-28.0, 12.0], [-24.0, -16.0], [0.0, -28.0], [24.0, -16.0], [28.0, 12.0]], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=5.6, bevel=1.5, bot_bevel=0.35, name="viego_clk_plate")
    sp_r = _ribbon_from_centerline([(10.0, -12.0), (18.0, 4.0), (22.0, 16.0)], [2.6, 3.2, 1.2], prof_baroque_keel(z_foot=3.4, z_peak_fn=8.2, sharpness=0.76), n_s=36, n_u=16, z_base=2.0, name="viego_clk_sp")
    gem = _faceted_emerald_gem(0.0, 0.0, 6.8, 11.2, z_base=3.2, z_girdle=6.8, z_table=10.2, name="viego_clk_gem")
    m = clip_flat_back(plate + mirror_x_union(sp_r) + gem, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c011_p05_blackmist_boot_buckle() -> mf.Manifold:
    ctr = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 12.4, z_base=4.2, z_girdle=7.6, z_apex=10.8)
    return _make_ornate_buckle_frame(webbing_w_mm=25.0, outer_w_mm=56.0, outer_h_mm=44.0, z_thick=7.6, center_motif=ctr)


# ---------------------------------------------------------------------------
# C012: KAI'SA — Daughter of the Void (Base / K/DA Game Canon)
# ---------------------------------------------------------------------------
def build_c012_h01_kaisa_voidshell_shoulder_bracket() -> mf.Manifold:
    """Curved Void-Shell Shoulder Pod Accent Bracket with chitinous V-chevron plates & emitter crystal."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 46.0], [-36.0, 34.0], [-68.0, 8.0], [-56.0, -28.0],
        [-22.0, -44.0], [0.0, -34.0], [22.0, -44.0], [56.0, -28.0],
        [68.0, 8.0], [36.0, 34.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=5.6, bevel=1.7, bot_bevel=0.4, name="kaisa_pod_base")

    # Overlapping swept chitinous Void-armor V-chevron dorsal ribs!
    r1_c = [(0.0, 34.0), (24.0, 24.0), (48.0, 10.0), (62.0, -6.0)]
    r2_c = [(0.0, 12.0), (22.0, 2.0), (46.0, -12.0), (54.0, -28.0)]
    r3_c = [(0.0, -10.0), (20.0, -22.0), (38.0, -34.0)]
    ribs_r = (
        _ribbon_from_centerline(r1_c, [5.6, 6.8, 5.8, 2.0], prof_acanthus_blade(z_foot_L=3.0, z_foot_R=3.0, z_peak_fn=9.8, ridge_u=0.42), n_s=48, n_u=22, name="kaisa_v1")
        + _ribbon_from_centerline(r2_c, [5.0, 6.2, 5.2, 2.0], prof_acanthus_blade(z_foot_L=3.0, z_foot_R=3.0, z_peak_fn=9.0, ridge_u=0.42), n_s=48, n_u=22, name="kaisa_v2")
        + _ribbon_from_centerline(r3_c, [4.6, 5.4, 2.2], prof_acanthus_blade(z_foot_L=3.0, z_foot_R=3.0, z_peak_fn=8.2, ridge_u=0.42), n_s=40, n_u=20, name="kaisa_v3")
    )
    # Central glowing Void-crystal emitter bezel & faceted emerald-cut diamond!
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 14.5, 22.0, 10.5, 16.0, 6.0, 9.6, z_base=2.4, z_skirt=5.6, z_ridge=10.6, z_groove=7.2)
    gem = _faceted_emerald_gem(0.0, 6.0, 5.4, 8.8, z_base=4.8, z_girdle=8.6, z_table=12.4, name="kaisa_pod_gem")
    # Recessed energy slit channels flanking central emitter
    slit_r = _chamfered_box(24.0, 3.0, 2.4, bevel=0.4, cx=0.0, cy=0.0, z0=5.2).rotate([0.0, 0.0, -24.0]).translate([28.0, 12.0, 0.0])

    flat = clip_flat_back_mm(((base + mirror_x_union(ribs_r)) - mirror_x_union(slit_r)) + bez + gem)
    brs = [
        _make_clean_underside_bridge(-34.0, -4.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(34.0, -4.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=92.0, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def build_c012_h02_kaisa_kda_diamond_buckle() -> mf.Manifold:
    """K/DA faceted diamond chest & belt buckle with multi-tiered crystal prism cluster & 28mm slots."""
    # Sleek angular K/DA metallic wing-bracket chassis
    outer = _ensure_ccw(np.array([
        [0.0, 35.0], [-24.0, 25.0], [-48.0, 14.0], [-48.0, -14.0], [-24.0, -25.0], [0.0, -35.0],
        [24.0, -25.0], [48.0, -14.0], [48.0, 14.0], [24.0, 25.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.7, bot_bevel=0.4, name="kaisa_kda_body")
    s_l = _beveled_slot_cutter(5.8, 29.0, 0.0, 7.4, flare=0.85, cx=-37.0, cy=0.0)
    s_r = _beveled_slot_cutter(5.8, 29.0, 0.0, 7.4, flare=0.85, cx=37.0, cy=0.0)
    chassis = body - (s_l + s_r)

    # Multi-tiered K/DA iridescent prism diamond cluster + sweeping metallic bevel wing ribs!
    wing_c = [(12.0, 16.0), (26.0, 18.0), (42.0, 10.0)]
    wing_r = _ribbon_from_centerline(wing_c, [2.8, 3.6, 2.2], prof_baroque_keel(z_foot=4.8, z_peak_fn=9.2, sharpness=0.72), n_s=44, n_u=20, name="kaisa_kda_w")
    wing_all = mirror_x_union(wing_r + wing_r.mirror([0.0, 1.0, 0.0]))

    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 20.0, 29.0, 14.5, 21.5, 8.8, 13.4, z_base=2.4, z_skirt=5.8, z_ridge=10.6, z_groove=7.2)
    ctr_gem = _faceted_emerald_gem(0.0, 0.0, 8.0, 12.2, z_base=5.0, z_girdle=8.8, z_table=12.8, name="kaisa_kda_gem")
    side_gem_r = make_faceted_diamond_gem_mm(22.0, 0.0, 7.2, 11.2, z_base=4.0, z_girdle=7.8, z_apex=11.0)
    beads = union_all([
        make_domed_bead_mm(sx * px, sy * py, 2.4, 2.4, z_base=4.0, z_foot=7.2, z_peak=9.8, n_ang=20, n_rad=8)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for (px, py) in [(22.0, 16.0), (44.0, 10.0)]
    ])

    full = clip_flat_back(union_all([chassis, wing_all, ctr_bez, ctr_gem, mirror_x_union(side_gem_r), beads]), z_min=0.0)
    full = add_flat_brooch_rig_mm(full, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-16.0, 0.0, 8.2), (16.0, 0.0, 8.2)])
    return _ground_manifold(full, center_xy=True)


def build_c012_h03_kaisa_void_cyber_visor() -> mf.Manifold:
    """Curved angular Void cyber-visor rim (IPD=64mm -> X = ±32mm) with predatory V-brow & temple fins."""
    ipd = 32.0
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 22.0], [-28.0, 26.0], [-62.0, 28.0], [-78.0, 10.0],
        [-72.0, -14.0], [-42.0, -24.0], [-14.0, -18.0], [0.0, -8.0],
        [14.0, -18.0], [42.0, -24.0], [72.0, -14.0], [78.0, 10.0],
        [62.0, 28.0], [28.0, 26.0],
    ], dtype=np.float64)), max_edge=2.4)
    shell = _beveled_poly(outer, z_thick=6.2, bevel=1.6, bot_bevel=0.45, name="kaisa_visor_shell")

    # Twin angular open optical chevron eye-windows centered strictly at X = ±32mm!
    eye_R = _ensure_ccw(np.array([
        [15.0, -7.0], [48.0, -11.0], [54.0, 6.0], [44.0, 14.0], [17.0, 7.0],
    ], dtype=np.float64))
    ec = eye_R.mean(axis=0)
    cut_R = make_prism_from_rings(
        rings_xy=[ec + 1.06 * (eye_R - ec), eye_R, eye_R, ec + 1.12 * (eye_R - ec)],
        rings_z=[-1.5, 0.7, 5.2, 8.5],
        close_bot_pt=[float(ec[0]), float(ec[1]), -1.5], close_top_pt=[float(ec[0]), float(ec[1]), 8.5], name="kaisa_vis_eye",
    )
    # Sculpted Void V-brow ridge + predatory temple energy fins
    brow_c = [(0.0, 14.0), (22.0, 22.0), (50.0, 22.0), (72.0, 12.0)]
    brow_r = _ribbon_from_centerline(brow_c, [3.2, 4.4, 4.6, 2.2], prof_baroque_keel(z_foot=4.2, z_peak_fn=9.2, sharpness=0.74), n_s=48, n_u=20, name="kaisa_vis_brow")
    fin_r = _ribbon_from_centerline([(58.0, -4.0), (70.0, -8.0), (80.0, 6.0)], [3.6, 4.2, 1.4], prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=8.4, ridge_u=0.45), n_s=36, n_u=18, name="kaisa_vis_fin")
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 12.0, 4.4, 7.6, z_base=4.2, z_girdle=7.6, z_apex=10.6)

    flat = clip_flat_back_mm((shell - mirror_x_union(cut_R)) + mirror_x_union(brow_r + fin_r) + ctr_gem)
    brs = [
        _make_clean_underside_bridge(-64.0, -2.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(64.0, -2.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=79.0, r_vert=132.0, bridges=None, max_edge_mm=2.1)


def build_c012_p01_void_diamond_stud() -> mf.Manifold:
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 17.5, 9.0, 12.8, 5.4, 7.8, z_base=0.0, z_skirt=2.4, z_ridge=6.4, z_groove=4.2)
    gem = _faceted_emerald_gem(0.0, 0.0, 5.0, 7.2, z_base=2.8, z_girdle=5.8, z_table=8.8, name="kaisa_stud_gem")
    m = clip_flat_back(bez + gem, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c012_p02_kda_tech_earring() -> mf.Manifold:
    top_d = make_faceted_diamond_gem_mm(0.0, 11.0, 6.2, 9.2, z_base=0.0, z_girdle=3.4, z_apex=6.4)
    bot_d = _faceted_emerald_gem(0.0, -10.0, 8.8, 13.5, z_base=0.0, z_girdle=3.6, z_table=6.8, name="kaisa_ear_bot")
    link = _chamfered_box(4.8, 12.0, 4.2, bevel=0.6, cx=0.0, cy=1.5, z0=0.0)
    eye = make_jump_ring_eyelet(0.0, 21.8, outer_r=3.8, hole_r=1.75, z_base=0.0, z_top=3.4, bevel=0.6, n_seg=32)
    return _ground_manifold(clip_flat_back(union_all([top_d, bot_d, link, eye]), z_min=0.0), center_xy=True)


def build_c012_p03_void_harness_clip() -> mf.Manifold:
    base = make_tactical_qr_buckle(25.0, style="hex_clasp", z_thick=8.0, part="frame_onepiece")
    gem = _faceted_emerald_gem(0.0, 0.0, 6.0, 9.0, z_base=5.0, z_girdle=8.0, z_table=10.6, name="kaisa_clip_gem")
    return _ground_manifold(clip_flat_back(base + gem, z_min=0.0), center_xy=True)


def build_c012_p04_void_forearm_emitter() -> mf.Manifold:
    pts = _ensure_ccw(np.array([[0.0, 24.0], [-28.0, 12.0], [-32.0, -8.0], [-14.0, -24.0], [14.0, -24.0], [32.0, -8.0], [28.0, 12.0]], dtype=np.float64))
    plate = _beveled_poly(pts, z_thick=5.6, bevel=1.5, bot_bevel=0.35, name="kaisa_em_plate")
    fin_r = _ribbon_from_centerline([(8.0, 10.0), (22.0, 4.0), (28.0, -10.0)], [3.0, 3.8, 1.4], prof_acanthus_blade(z_foot_L=3.2, z_foot_R=3.2, z_peak_fn=8.2, ridge_u=0.45), n_s=36, n_u=16, z_base=2.0, name="kaisa_em_fin")
    gem = _faceted_emerald_gem(0.0, 0.0, 7.6, 11.4, z_base=3.2, z_girdle=7.0, z_table=10.4, name="kaisa_em_gem")
    m = clip_flat_back(plate + mirror_x_union(fin_r) + gem, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c012_p05_kda_shoulder_wing_brooch() -> mf.Manifold:
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 28.0, 22.0, 20.0, 16.0, 11.5, 9.2, z_base=0.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 11.0, 8.8, z_base=2.8, z_girdle=6.2, z_apex=9.8)
    m = clip_flat_back(bez + gem, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C013: EVELYNN — Agony's Embrace (K/DA ALL OUT / Coven Game Canon)
# ---------------------------------------------------------------------------
def build_c013_h01_evelynn_kda_diamond_sunglasses() -> mf.Manifold:
    """Curved K/DA Faceted Diamond Sunglasses (IPD=64mm -> X = ±32mm) w/ upswept cat-eye diva wings."""
    ipd = 32.0
    # Dramatic sharp faceted cat-eye diamond lens frame centered strictly at X = +32mm!
    outer_r = _ensure_ccw(np.array([
        [ipd - 22.0, 6.0], [ipd - 14.0, -15.0], [ipd + 6.0, -19.0],
        [ipd + 26.0, -6.0], [ipd + 38.0, 18.0], [ipd + 12.0, 21.0], [ipd - 12.0, 16.0],
    ], dtype=np.float64))
    inner_r = _offset_polygon_inward(outer_r, 6.2)
    mid_r = 0.5 * (outer_r + inner_r)
    frame_r = make_beveled_frame_ring(outer_r, mid_r, inner_r, z_base=0.0, z_outer_lip=2.4, z_ridge=6.8, z_inner_lip=2.4, name="eve_frame_r")

    # Sculpted diva wing-tip diamond gem & temple strap bracket
    wing_r = _chamfered_box(18.0, 15.0, 5.6, bevel=1.0, cx=ipd + 39.0, cy=12.0, z0=0.0)
    wing_gem = make_faceted_diamond_gem_mm(ipd + 31.0, 15.0, 4.2, 6.2, z_base=2.2, z_girdle=6.4, z_apex=9.2, rot_deg=-24.0)
    brow_rib = _ribbon_from_centerline(
        [(ipd - 16.0, 14.0), (ipd + 10.0, 19.0), (ipd + 36.0, 17.0)],
        [2.2, 2.8, 2.2],
        prof_baroque_keel(z_foot=4.0, z_peak_fn=8.2, sharpness=0.72),
        n_s=40, n_u=18, z_base=1.0, name="eve_brow_rib",
    )

    # Sleek double brow-bar nose bridge + central K/DA diamond crystal
    br_top = _chamfered_box(36.0, 4.8, 5.8, bevel=0.85, cx=0.0, cy=14.0, z0=0.0)
    br_bot = _chamfered_box(24.0, 3.8, 5.2, bevel=0.75, cx=0.0, cy=6.5, z0=0.0)
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 14.0, 3.6, 5.4, z_base=2.6, z_girdle=5.8, z_apex=8.4)

    flat = clip_flat_back_mm(union_all([
        mirror_x_union(frame_r + wing_r + wing_gem + brow_rib),
        br_top, br_bot, ctr_gem,
    ]))
    brs = [
        _make_clean_underside_bridge(-(ipd + 38.0), 12.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge((ipd + 38.0), 12.0, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=79.0, r_vert=132.0, bridges=None, max_edge_mm=2.1)


def build_c013_h02_evelynn_coven_thorn_crown() -> mf.Manifold:
    """Curved Coven gothic thorn-diadem crown with intertwined briar arches, eclipse gem & MW_66 bridges."""
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 4.6 - 1.3 * np.abs(xs / half_w)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw_b]),
            np.column_stack([xs, ys + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
            n_s=96, n_u=24, z_base=-1.0, name="eve_coven_band",
        )
    )
    # Sweeping Coven intertwined thorny horn-boughs cradling the central dark-eclipse medallion!
    bough1_r = _ribbon_from_centerline(
        [(10.0, 12.0), (24.0, 28.0), (20.0, 48.0), (8.0, 62.0)],
        [3.6, 4.6, 3.8, 1.3],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=7.2, sharpness=0.72),
        n_s=48, n_u=20, name="eve_bough1",
    )
    bough2_r = _ribbon_from_centerline(
        [(20.0, 10.0), (40.0, 26.0), (58.0, 32.0), (72.0, 16.0)],
        [3.4, 4.4, 3.6, 1.3],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.6, sharpness=0.70),
        n_s=48, n_u=20, name="eve_bough2",
    )
    # Sharp gothic briar thorns jutting cleanly from the Coven arches + structural tie struts
    thorns_r = union_all([
        _faceted_radial_spike(0.0, 18.0, 68.0, base_half_w=3.8, z_thick=5.4, z_peak=7.2).translate([28.0, 24.0, 0.0]),
        _faceted_radial_spike(0.0, 16.0, 52.0, base_half_w=3.6, z_thick=5.2, z_peak=6.8).translate([48.0, 26.0, 0.0]),
        _beveled_bar_2d((36.0, 7.0), (42.0, 26.0), width=3.8, z_thick=4.6, bevel=0.7),
        _beveled_bar_2d((58.0, 4.5), (56.0, 30.0), width=3.6, z_thick=4.6, bevel=0.65),
    ])
    # Central Coven dark-eclipse diamond medallion + obsidian pearls
    eclipse = _sculpted_fluted_ring(0.0, 36.0, r_in=9.5, r_out=15.0, z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.0, n_seg=56, n_u=20, name="eve_eclipse")
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 36.0, 6.8, 12.0, z_base=0.0, z_girdle=5.8, z_apex=9.4)
    stem = _beveled_bar_2d((0.0, 8.0), (0.0, 34.0), width=5.6, z_thick=5.4, bevel=0.8)
    beads = union_all([
        make_domed_bead_mm(sx * px, py, 2.5, 2.5, z_base=0.0, z_foot=2.8, z_peak=6.2, n_ang=20, n_rad=8)
        for sx in (-1.0, 1.0) for (px, py) in [(18.0, 9.0), (38.0, 6.8), (58.0, 4.2)]
    ])

    flat = clip_flat_back_mm(union_all([band, eclipse, ctr_gem, stem, beads, mirror_x_union(bough1_r + bough2_r + thorns_r)]))
    xb = 50.0
    yb = 9.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 9.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return apply_mw99_dome_wrap(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c013_h03_evelynn_spiked_corset_clasp() -> mf.Manifold:
    """Baroque spiked corset clasp with mirrored gothic thorn-scroll ribbons & lacing eyelets."""
    back = _beveled_poly(
        _ensure_ccw(np.array([
            [0.0, 31.0], [-22.0, 22.0], [-46.0, 14.0], [-48.0, 0.0],
            [-46.0, -14.0], [-22.0, -22.0], [0.0, -31.0],
            [22.0, -22.0], [46.0, -14.0], [48.0, 0.0], [46.0, 14.0], [22.0, 22.0],
        ], dtype=np.float64)),
        z_thick=4.8, bevel=1.4, bot_bevel=0.35, name="eve_corset_back",
    )
    # Mirrored gothic thorn-scroll upper/lower filigree arches
    scr_c = [(8.0, 16.0), (24.0, 22.0), (40.0, 14.0), (46.0, 0.0), (40.0, -14.0), (24.0, -22.0), (8.0, -16.0)]
    scr_hw = [2.8, 4.0, 3.8, 4.2, 3.8, 4.0, 2.8]
    scr_r = _ribbon_from_centerline(scr_c, scr_hw, prof_concave_fluted_band(z_foot=2.4, z_rim_in=7.8, z_rim_out=8.2, z_floor=5.8), n_s=64, n_u=22, name="eve_corset_scr")
    sp_r = _faceted_radial_spike(0.0, 18.0, 0.0, base_half_w=4.8, z_thick=6.8, z_peak=8.8).translate([42.0, 0.0, 0.0])
    # Twin gothic bodice-lacing eyelet loops projecting cleanly past outer wing tips!
    eye_r = make_jump_ring_eyelet(49.0, 15.0, outer_r=4.8, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32) + make_jump_ring_eyelet(49.0, -15.0, outer_r=4.8, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)

    # Central spiked diamond bezel & proud faceted gem + 4 gothic thorn spikes
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 16.0, 23.0, 11.6, 17.0, 6.8, 10.2, z_base=1.8, z_skirt=4.8, z_ridge=9.2, z_groove=6.2)
    gem = _faceted_emerald_gem(0.0, 0.0, 6.2, 9.4, z_base=4.0, z_girdle=7.6, z_table=11.4, name="eve_corset_gem")
    beads = union_all([
        make_domed_bead_mm(sx * 24.0, sy * 12.0, 2.6, 2.6, z_base=2.4, z_foot=5.4, z_peak=8.4, n_ang=20, n_rad=8)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])

    body = clip_flat_back(union_all([back, bez, gem, beads, mirror_x_union(scr_r + sp_r + eye_r)]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(-22.0, 0.0, 8.2), (22.0, 0.0, 8.2)])
    return _ground_manifold(body, center_xy=True)


def build_c013_h04_evelynn_coven_shoulder_epaulette() -> mf.Manifold:
    """Curved Coven gothic briar-rose & dark-eclipse shoulder epaulette (r_horiz=94, r_vert=128)."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 44.0], [-28.0, 36.0], [-56.0, 16.0], [-60.0, -14.0],
        [-38.0, -38.0], [0.0, -44.0], [38.0, -38.0], [60.0, -14.0],
        [56.0, 16.0], [28.0, 36.0],
    ], dtype=np.float64)), max_edge=2.8)
    plate = _beveled_poly(outer, z_thick=5.4, bevel=1.7, bot_bevel=0.45, center_peak_add=0.6, name="eve_ep_plate")
    rim_L = [(-54.0, -14.0), (-48.0, 14.0), (-24.0, 34.0), (0.0, 39.0)]
    rim_c = mirror_loop_L_to_R(rim_L)
    rim_hw = np.array([3.4, 4.4, 4.8, 5.2, 4.8, 4.4, 3.4])
    rim = _ribbon_from_centerline(rim_c, rim_hw, prof_concave_fluted_band(z_foot=2.8, z_rim_in=8.4, z_rim_out=8.8, z_floor=6.2), n_s=72, n_u=22, name="eve_ep_rim")
    thorn_r = _ribbon_from_centerline([(14.0, -24.0), (36.0, -22.0), (52.0, -4.0), (42.0, 16.0)], [2.8, 4.2, 3.8, 1.6], prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=8.2, ridge_u=0.45), n_s=44, n_u=20, name="eve_ep_thorn")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=14.0, r_out=20.0, z_foot=3.0, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.2, n_seg=60, n_u=20, name="eve_ep_ring")
    gem = _faceted_emerald_gem(0.0, 0.0, 6.8, 10.4, z_base=3.8, z_girdle=8.0, z_table=11.6, name="eve_ep_gem")
    beads = union_all([make_domed_bead_mm(sx * rx, ry, 2.7, 2.7, z_base=2.4, z_foot=5.4, z_peak=8.4, n_ang=20, n_rad=8) for sx in (-1.0, 1.0) for (rx, ry) in [(24.0, 26.0), (44.0, -18.0)]])
    flat = clip_flat_back_mm(union_all([plate, rim, ring, gem, beads, mirror_x_union(thorn_r)]))
    brs = [
        _make_clean_underside_bridge(-34.0, -2.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(34.0, -2.0, tun_w=16.0, tun_h=3.2, length=12.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=94.0, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def build_c013_p01_articulated_claw_ring() -> mf.Manifold:
    """Wearable gothic articulated claw finger-ring (Ø20mm bore, tapered con-safe >=2.2mm claw tip!)."""
    claw = _ribbon_from_centerline(
        [(0.0, 9.5), (0.0, 20.0), (0.0, 32.0), (0.0, 42.0)],
        [7.6, 6.2, 3.8, 1.3],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 8.2 - 3.6 * s, sharpness=0.76),
        n_s=44, n_u=20, z_base=0.0, min_tip_w_mm=2.2, name="eve_claw_blade",
    )
    return _make_wearable_ring(inner_dia_mm=20.0, band_w_mm=8.4, band_thick_mm=3.4, crest=claw)


def build_c013_p02_kda_diamond_belt_stud() -> mf.Manifold:
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 16.0, 8.6, 11.6, 5.0, 7.0, z_base=0.0, z_skirt=2.4, z_ridge=6.2, z_groove=4.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.8, z_base=2.8, z_girdle=5.6, z_apex=9.0)
    m = clip_flat_back(bez + gem, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c013_p03_coven_thorn_strap_keeper() -> mf.Manifold:
    body = _chamfered_box(42.0, 22.0, 8.4, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(26.5, 6.8, 0.0, 8.4, flare=0.85, cx=0.0, cy=0.0)
    sp_l = _faceted_radial_spike(0.0, 10.0, 180.0, base_half_w=4.4, z_thick=7.6, z_peak=9.4).translate([-18.0, 0.0, 0.0])
    sp_r = sp_l.mirror([1.0, 0.0, 0.0])
    return _ground_manifold(clip_flat_back((body - slot) + sp_l + sp_r, z_min=0.0), center_xy=True)


def build_c013_p04_coven_eclipse_choker_medallion() -> mf.Manifold:
    base = _beveled_poly(_poly_circle(0.0, 0.0, 27.0, 27.0, n=60), z_thick=5.4, bevel=1.4, bot_bevel=0.35, name="eve_chkr_base")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=15.0, r_out=21.5, z_foot=3.0, z_rim_in=7.8, z_rim_out=8.0, z_floor=6.0, n_seg=60, n_u=18, name="eve_chkr_ring")
    gem = _faceted_emerald_gem(0.0, 0.0, 6.8, 10.8, z_base=3.2, z_girdle=6.8, z_table=10.4, name="eve_chkr_gem")
    bail = make_jump_ring_eyelet(0.0, 30.2, outer_r=5.0, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.75, n_seg=36)
    m = clip_flat_back(base + ring + gem + bail, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c013_p05_kda_diva_chain_buckle() -> mf.Manifold:
    ctr = _faceted_emerald_gem(0.0, 0.0, 7.2, 11.2, z_base=4.2, z_girdle=7.8, z_table=11.0, name="eve_ch_gem")
    b = _make_ornate_buckle_frame(webbing_w_mm=25.0, outer_w_mm=56.0, outer_h_mm=44.0, z_thick=7.6, center_motif=ctr)
    eye = make_jump_ring_eyelet(0.0, -25.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    return _ground_manifold(clip_flat_back(b + eye, z_min=0.0), center_xy=True)


# ---------------------------------------------------------------------------
# C014: GWEN — The Hallowed Seamstress (Default PC Game Canon)
# ---------------------------------------------------------------------------
def build_c014_h01_gwen_scissorbow_haircrown() -> mf.Manifold:
    """
    Baroque Scissor-Bow Filigree Hair-Crown Pair (curved r_horiz=84, r_vert=135):
    Ornate C^2 baroque-keel ribbon bow loops fused with crossed golden tailor-scissor
    handle-ring filigree, faceted hallowed-mist knot & trailing scalloped ribbon tails!
    """
    # Sweeping baroque bow loops (Right loop mirrored across X=0!)
    loop_top_c = [(6.0, 6.0), (24.0, 28.0), (48.0, 24.0), (56.0, 2.0), (42.0, -16.0), (14.0, -6.0)]
    loop_hw = [3.6, 5.2, 5.8, 5.4, 4.6, 3.4]
    bow_r = _ribbon_from_centerline(loop_top_c, loop_hw, prof_concave_fluted_band(z_foot=1.8, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2), n_s=72, n_u=22, name="gwen_bow_loop")

    # Iconic crossed golden tailor-scissor handle oval ring nestled inside each bow loop!
    scis_ring_r = _sculpted_fluted_ring(30.0, 6.0, r_in=9.5, r_out=14.8, z_foot=1.8, z_rim_in=6.8, z_rim_out=7.0, z_floor=4.8, n_seg=56, n_u=20, ry_scale=0.82, name="gwen_scis_ring")
    # Trailing scalloped ribbon tail sweeping gracefully downward & outward
    tail_c = [(8.0, -8.0), (22.0, -22.0), (36.0, -34.0), (44.0, -42.0)]
    tail_hw = [4.2, 5.2, 4.4, 1.4]
    tail_r = _ribbon_from_centerline(tail_c, tail_hw, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=6.8, ridge_u=0.45), n_s=44, n_u=20, name="gwen_bow_tail")
    # Structural tie-bar linking scissor ring to bow knot + pearls
    tie_r = _beveled_bar_2d((6.0, 2.0), (18.0, 6.0), width=4.6, z_thick=5.4, bevel=0.75)
    pearls_r = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=0.0, z_foot=3.2, z_peak=7.4, n_ang=20, n_rad=8)
        for (px, py) in [(48.0, 22.0), (54.0, -2.0), (28.0, -26.0)]
    ])

    # Central Hallowed-Mist 4-point star knot & faceted diamond brooch core!
    knot_base = _beveled_poly(_poly_circle(0.0, 0.0, 14.5, 14.5, n=44), z_thick=5.8, bevel=1.2, name="gwen_knot")
    star4 = make_orthogonal_4pt_star_mm(0.0, 0.0, 14.5, 18.5, 18.5, 5.2, 5.2, z_base=2.2, z_skirt=5.4, z_valley=7.4, z_apex=10.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 7.6, z_base=4.8, z_girdle=8.4, z_apex=11.4)

    flat = clip_flat_back_mm(union_all([
        knot_base, star4, gem,
        mirror_x_union(union_all([bow_r, scis_ring_r, tail_r, tie_r, pearls_r])),
    ]))
    brs = [
        _make_clean_underside_bridge(-24.0, -6.0, tun_w=10.4, tun_h=2.6, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(24.0, -6.0, tun_w=10.4, tun_h=2.6, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=84.0, r_vert=135.0, bridges=None, max_edge_mm=2.2)


def build_c014_h02_gwen_pincushion_needle_brooch() -> mf.Manifold:
    """Gothic pin-cushion & crossed-needle chest brooch with tufted dome & twin pearl-head needles!"""
    # Pierced scalloped golden baroque frame + high-domed tufted pin-cushion cabochon
    scallop = _beveled_poly(_poly_scallop(0.0, 0.0, 31.0, 3.6, n_lobes=12, n_pts=96), z_thick=5.6, bevel=1.5, bot_bevel=0.35, name="gwen_pc_base")
    bezel = _sculpted_fluted_ring(0.0, 0.0, r_in=19.5, r_out=26.5, z_foot=2.6, z_rim_in=8.0, z_rim_out=8.4, z_floor=6.0, n_seg=72, n_u=24, name="gwen_pc_bezel")
    cushion = make_domed_bead_mm(0.0, 0.0, 19.8, 19.8, z_base=2.8, z_foot=5.4, z_peak=12.6, n_ang=48, n_rad=14, name="gwen_cushion")

    # Tufted diamond quilting ribs across the dome + central jewel button
    q1 = _beveled_bar_2d((-14.0, -14.0), (14.0, 14.0), width=2.4, z_thick=11.4, bevel=0.45)
    q2 = _beveled_bar_2d((-14.0, 14.0), (14.0, -14.0), width=2.4, z_thick=11.4, bevel=0.45)
    btn_ctr = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 5.2, z_base=7.0, z_girdle=11.8, z_apex=14.4)

    # TWIN CROSSED BEVELED TAILOR NEEDLES emerging diagonally across the crest w/ domed pearl pinheads!
    needle_r_shaft = _beveled_bar_2d((-33.0, -33.0), (31.0, 31.0), width=4.6, z_thick=7.6, bevel=0.95)
    needle_r_head = make_domed_bead_mm(33.0, 33.0, 6.2, 6.2, z_base=0.0, z_foot=4.2, z_peak=10.6, n_ang=28, n_rad=10)
    needle_r_col = make_domed_bead_mm(27.0, 27.0, 3.6, 3.6, z_base=0.0, z_foot=4.0, z_peak=8.6, n_ang=20, n_rad=8)
    needles = mirror_x_union(needle_r_shaft + needle_r_head + needle_r_col)

    # Scallop rim pearls + bottom charm bail
    rim_beads = union_all([
        make_domed_bead_mm(29.8 * math.cos(math.radians(k * 30.0)), 29.8 * math.sin(math.radians(k * 30.0)), 2.2, 2.2, z_base=2.2, z_foot=5.2, z_peak=7.8, n_ang=18, n_rad=7)
        for k in range(12)
    ])
    bail = make_jump_ring_eyelet(0.0, -36.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.75, n_seg=36)

    body = clip_flat_back(union_all([scallop, bezel, cushion, q1, q2, btn_ctr, needles, rim_beads, bail]), z_min=0.0)
    body = add_flat_brooch_rig_mm(body, brooch_xy=(0.0, 0.0), brooch_len=32.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 18.0), (0.0, -18.0)])
    return _ground_manifold(body, center_xy=True)


def build_c014_h03_gwen_hallowed_corset_buckle() -> mf.Manifold:
    """Curved Hallowed-Mist corset buckle with Victorian C^2 scroll frames & ribbon-sash pass-through loops."""
    W, H, Z = 116.0, 64.0, 7.6
    hw, hh = 0.5 * W, 0.5 * H
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, hh], [-24.0, 26.0], [-52.0, 18.0], [-hw, 0.0],
        [-52.0, -18.0], [-24.0, -26.0], [0.0, -hh],
        [24.0, -26.0], [52.0, -18.0], [hw, 0.0], [52.0, 18.0], [24.0, 26.0],
    ], dtype=np.float64)), max_edge=2.8)
    body = _beveled_poly(outer, z_thick=Z, bevel=1.6, bot_bevel=0.4, name="gwen_corset_base")
    s_l = _beveled_slot_cutter(5.6, 25.5, 0.0, Z, flare=0.85, cx=-43.0, cy=0.0)
    s_r = _beveled_slot_cutter(5.6, 25.5, 0.0, Z, flare=0.85, cx=43.0, cy=0.0)
    chassis = body - (s_l + s_r)

    # Ornate Victorian baroque C^2 filigree scroll borders framing top & bottom arcs
    sc_top = [(-38.0, 18.0), (-20.0, 26.0), (0.0, 29.0), (20.0, 26.0), (38.0, 18.0)]
    rib_top = _ribbon_from_centerline(sc_top, [2.6, 3.8, 4.4, 3.8, 2.6], prof_concave_fluted_band(z_foot=4.6, z_rim_in=9.8, z_rim_out=10.2, z_floor=7.6), n_s=64, n_u=22, name="gwen_c_top")
    # Central Hallowed-Mist 4-point star + scalloped ring + faceted jewel + pearls
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=13.5, r_out=19.5, z_foot=4.2, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.6, n_seg=60, n_u=20, name="gwen_c_ring")
    star4 = make_orthogonal_4pt_star_mm(0.0, 0.0, 17.5, 22.0, 22.0, 6.0, 6.0, z_base=4.2, z_skirt=7.6, z_valley=9.2, z_apex=12.0)
    gem = _faceted_emerald_gem(0.0, 0.0, 5.2, 7.2, z_base=6.0, z_girdle=9.8, z_table=13.0, name="gwen_c_gem")
    beads = union_all([
        make_domed_bead_mm(sx * px, sy * py, 2.5, 2.5, z_base=4.2, z_foot=7.4, z_peak=10.2, n_ang=20, n_rad=8)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for (px, py) in [(26.0, 14.0), (52.0, 8.0)]
    ])

    flat = clip_flat_back_mm(union_all([chassis, rib_top, rib_top.mirror([0.0, 1.0, 0.0]), ring, star4, gem, beads]))
    brs = [
        _make_clean_underside_bridge(-28.0, 0.0, tun_w=14.0, tun_h=3.0, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(28.0, 0.0, tun_w=14.0, tun_h=3.0, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=142.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c014_p01_golden_dress_clasp() -> mf.Manifold:
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 17.0, 22.0, 12.2, 16.0, 7.2, 9.6, z_base=0.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 9.2, z_base=2.8, z_girdle=6.2, z_apex=9.4)
    pearls = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=0.0, z_foot=3.2, z_peak=6.8, n_ang=20, n_rad=8)
        for (px, py) in [(0.0, 21.5), (0.0, -21.5), (-16.5, 0.0), (16.5, 0.0)]
    ])
    m = clip_flat_back(bez + gem + pearls, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.4, tunnel_h=1.35, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c014_p02_gothic_boot_buckle() -> mf.Manifold:
    needle = _beveled_bar_2d((-11.0, 0.0), (11.0, 0.0), width=3.4, z_thick=8.8, bevel=0.65) + make_domed_bead_mm(-11.0, 0.0, 3.0, 3.0, z_base=5.0, z_foot=7.4, z_peak=9.8, n_ang=20, n_rad=7)
    return _make_ornate_buckle_frame(webbing_w_mm=22.0, outer_w_mm=50.0, outer_h_mm=38.0, z_thick=7.2, center_motif=needle)


def build_c014_p03_hallowed_ribbon_drop() -> mf.Manifold:
    drop = _make_drop_pendant_charm(w_mm=22.0, h_mm=38.0, z_thick=6.2, fluted=True)
    star = make_orthogonal_4pt_star_mm(0.0, -3.5, 7.6, 9.5, 9.5, 2.6, 2.6, z_base=3.0, z_skirt=5.4, z_valley=6.4, z_apex=8.6)
    return _ground_manifold(clip_flat_back(drop + star, z_min=0.0), center_xy=True)


def build_c014_p04_seamstress_scissor_brooch() -> mf.Manifold:
    base = _beveled_poly(_poly_scallop(0.0, 0.0, 28.0, 2.8, n_lobes=8, n_pts=72), z_thick=5.4, bevel=1.4, bot_bevel=0.35, name="gwen_sb_base")
    b1 = _beveled_bar_2d((-18.0, -18.0), (18.0, 18.0), width=4.6, z_thick=8.0, bevel=0.8)
    b2 = _beveled_bar_2d((-18.0, 18.0), (18.0, -18.0), width=4.6, z_thick=8.0, bevel=0.8)
    ring_r = _sculpted_fluted_ring(13.0, -13.0, r_in=4.5, r_out=7.6, z_foot=3.6, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.4, n_seg=36, n_u=14, name="gwen_sb_r")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 11.0, 13.5, 13.5, 4.0, 4.0, z_base=4.0, z_skirt=6.8, z_valley=8.0, z_apex=10.4)
    m = clip_flat_back(base + b1 + b2 + mirror_x_union(ring_r) + star, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c014_p05_hallowed_cuff_lace_clasp() -> mf.Manifold:
    ctr = make_orthogonal_4pt_star_mm(0.0, 0.0, 10.0, 13.5, 13.5, 3.8, 3.8, z_base=4.2, z_skirt=6.8, z_valley=8.2, z_apex=10.6)
    return _make_ornate_buckle_frame(webbing_w_mm=22.0, outer_w_mm=56.0, outer_h_mm=42.0, z_thick=7.4, center_motif=ctr)


# ===========================================================================
# 4. MASTER 14-CHAMPION SPECIFICATION TABLE (MW_108-C001 .. C014)
# ===========================================================================
def get_all_champion_specs() -> list[dict[str, Any]]:
    return [
        # --- C001 Ahri ---
        {
            "code": "C001", "slug": "Ahri", "name": "Ahri (The Nine-Tailed Fox — Base / Star Guardian / K/DA)",
            "palette": ["#E6B84C", "#C8344B"],
            "plate_groups": [("main", "Ionian Gold & Star Guardian Heroes", "#E6B84C", 1), ("accent", "Foxfire Crimson Accent Trim", "#C8344B", 2)],
            "notes": "PC Game Canon Ahri cosplay accessory kit combining her curved Star-Guardian crystal-tiara hairpiece (MW_66 wig-clip bridges), faceted Spirit-Orb 4-point star chest brooch, Ionian filigree ribbon-clasp waist plaque, fox-charm hairpins, gold belt buckles, and spirit drop beads. Plush faux-fur nine-tail harness is flagged for dedicated soft-goods fabrication (0 Tripo 3D).",
            "parts": [
                {"id": "H01", "slug": "StarGuardian_Crystal_Tiara_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Crown / Headband", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges + 6 eyelets", "plate_group": "main", "builder": build_c001_h01_ahri_starguardian_tiara},
                {"id": "H02", "slug": "SpiritOrb_4Pt_Star_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Collar Center", "mount": "Flush rear 32mm brooch pin bay + Ø8.2mm magnet + 2 stitch tunnels", "plate_group": "main", "builder": build_c001_h02_ahri_spiritorb_brooch},
                {"id": "H03", "slug": "Ionian_Filigree_Waist_Plaque", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Obi / Ribbon Clasp", "mount": "Flush rear 34mm brooch pin bay + 2x Ø8.2mm magnets + 2 stitch tunnels", "plate_group": "main", "builder": build_c001_h03_ahri_ionian_waist_plaque},
                {"id": "P01", "slug": "Fox_Charm_Hairpin", "qty": 2, "curved": False, "symmetric": True, "zone": "Hair Sides L/R", "mount": "Flush rear recessed hair-clip pass-through tunnel", "plate_group": "accent", "builder": build_c001_p01_fox_charm_hairpin},
                {"id": "P02", "slug": "Ionian_Gold_Belt_Buckle", "qty": 2, "curved": False, "symmetric": True, "zone": "Waist / Sash Straps", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "main", "builder": build_c001_p02_ionian_belt_buckle},
                {"id": "P03", "slug": "Spirit_Drop_Bead_Charm", "qty": 4, "curved": False, "symmetric": True, "zone": "Sash & Sleeve Tassels", "mount": "Top reinforced jump-ring eyelet (slip-on pendant)", "plate_group": "accent", "builder": lambda: _make_drop_pendant_charm(20.0, 34.0, 6.2, fluted=True)},
                {"id": "P04", "slug": "Ionian_Sleeve_Ribbon_Cuff_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Sleeve Cuffs L/R", "mount": "Flush rear 28mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c001_p04_ionian_sleeve_cuff_clasp},
                {"id": "P05", "slug": "KDA_Star_Collar_Medallion", "qty": 1, "curved": False, "symmetric": True, "zone": "Collar / Choker Center", "mount": "Flush rear 28mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c001_p05_kda_star_collar_medallion},
            ],
            "flagged": [
                {"name": "Nine Plush Faux-Fur Articulated Fox Tails", "print_qty": 9, "reason": "Full soft-goods faux-fur tail assembly with flexible wire-core harness; excluded from rigid parametric FDM CAD (0 Tripo 3D)."},
            ],
        },
        # --- C002 Lux ---
        {
            "code": "C002", "slug": "Lux", "name": "Lux (The Lady of Luminosity — Base Demacian / Star Guardian)",
            "palette": ["#E4BC56", "#DCE4F0"],
            "plate_groups": [("main", "Demacian Radiant Gold Armor", "#E4BC56", 1), ("accent", "Petricite Ivory Clips & Studs", "#DCE4F0", 2)],
            "notes": "PC Game Canon Lux cosplay accessory kit featuring curved Demacian winged-light shoulder pauldrons, her faceted 8-point Demacian breastplate diamond crest, curved Star-Guardian wing forearm cuffs, winged star hairclips, gilded belt buckles, and Demacian sunburst cape studs.",
            "parts": [
                {"id": "H01", "slug": "Demacian_Winged_Shoulder_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulders L/R", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "main", "builder": build_c002_h01_lux_demacian_pauldron},
                {"id": "H02", "slug": "Demacian_8Pt_Breastplate_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Breastplate Center", "mount": "Flush rear 34mm brooch pin bay + 2x Ø8.2mm magnets + 2 stitch tunnels", "plate_group": "main", "builder": build_c002_h02_lux_demacian_breastplate_crest},
                {"id": "H03", "slug": "StarGuardian_Wing_Forearm_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms / Wrists L/R", "mount": "2x curved underside 14mm elastic cuff bridges", "plate_group": "main", "builder": build_c002_h03_lux_starguardian_forearm_cuff},
                {"id": "P01", "slug": "Winged_Star_Hairclip", "qty": 2, "curved": False, "symmetric": True, "zone": "Hair Sides L/R", "mount": "Flush rear recessed hair-clip tunnel", "plate_group": "accent", "builder": build_c002_p01_winged_star_hairclip},
                {"id": "P02", "slug": "Demacian_Gilded_Belt_Buckle", "qty": 2, "curved": False, "symmetric": True, "zone": "Waist Belt", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "main", "builder": build_c002_p02_demacian_belt_buckle},
                {"id": "P03", "slug": "Demacian_Cape_Sunburst_Stud", "qty": 4, "curved": False, "symmetric": True, "zone": "Cloak / Collar Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c002_p03_demacian_cape_stud},
                {"id": "P04", "slug": "Demacian_Tasset_Hip_Shield_Plaque", "qty": 2, "curved": False, "symmetric": True, "zone": "Skirt Tassets L/R", "mount": "Flush rear 30mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c002_p04_demacian_tasset_shield},
                {"id": "P05", "slug": "Petricite_Collar_Clasp_Pin", "qty": 2, "curved": False, "symmetric": True, "zone": "Gorget Collar L/R", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "accent", "builder": build_c002_p05_petricite_collar_clasp},
            ],
            "flagged": [],
        },
        # --- C003 Jinx ---
        {
            "code": "C003", "slug": "Jinx", "name": "Jinx (The Loose Cannon — Default PC Game Canon)",
            "palette": ["#C8923E", "#D93878"],
            "plate_groups": [("main", "Zaun Brass Goggles & Hardware", "#C8923E", 1), ("accent", "Punk Magenta Crosshair & Rings", "#D93878", 2)],
            "notes": "Original PC Game Canon Jinx cosplay accessory kit featuring custom mannequin-curved Steampunk-Zaun aviator goggles (IPD=64mm with asymmetric magnifying-turret right lens & riveted brow-fin left lens), asymmetrical Zaun Chomper shark-jaw & tilted-X strap belt buckle, oversized X-crosshair collar/chest clasp, braid X-clip hair beads (x6), knuckle rings, strap keepers, ammo pouch latches, and Chomper gear medallions.",
            "parts": [
                {"id": "H01", "slug": "Zaun_Aviator_Goggles_Asym_Curved_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Forehead / Eyes (IPD=64mm)", "mount": "2x curved underside 14mm elastic strap bridges", "plate_group": "main", "builder": build_c003_h01_jinx_zaun_aviator_goggles},
                {"id": "H02", "slug": "Zaun_Chomper_SharkJaw_Belt_Buckle", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Waist / Bandolier Center", "mount": "Dual 28mm beveled belt slots + 2x curved underside 14mm waist strap bridges", "plate_group": "main", "builder": build_c003_h02_jinx_chomper_sharkjaw_buckle},
                {"id": "H03", "slug": "Oversized_X_Crosshair_Collar_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Collar Harness", "mount": "Flush rear 32mm brooch pin bay + Ø8.2mm magnet + 2 stitch tunnels", "plate_group": "accent", "builder": build_c003_h03_jinx_x_crosshair_clasp},
                {"id": "P01", "slug": "Braid_X_Clip_Hair_Bead", "qty": 6, "curved": False, "symmetric": True, "zone": "Twin Blue Braids (Ø14mm bore)", "mount": "Slip-on cylindrical braid cuff bead (no rear mount)", "plate_group": "main", "builder": build_c003_p01_jinx_braid_x_bead},
                {"id": "P02", "slug": "Zaun_Punk_Knuckle_Ring", "qty": 4, "curved": False, "symmetric": True, "zone": "Fingers (Ø20mm Adult)", "mount": "Wearable finger ring band (prints flat Z=0)", "plate_group": "accent", "builder": build_c003_p02_jinx_knuckle_ring},
                {"id": "P03", "slug": "Bandolier_Strap_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Bandolier / Belt Straps", "mount": "Beveled 25mm belt pass-through slot (slip-on)", "plate_group": "main", "builder": build_c003_p03_bandolier_strap_keeper},
                {"id": "P04", "slug": "Zaun_Hex_Ammo_Pouch_Latch", "qty": 2, "curved": False, "symmetric": True, "zone": "Hip Ammo Pouches L/R", "mount": "Flush rear 30mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c003_p04_zaun_ammo_pouch_latch},
                {"id": "P05", "slug": "Chomper_Gear_Belt_Medallion", "qty": 2, "curved": False, "symmetric": True, "zone": "Belt / Harness Sides", "mount": "Flush rear 28mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "accent", "builder": build_c003_p05_chomper_gear_medallion},
            ],
            "flagged": [],
        },
        # --- C004 Caitlyn ---
        {
            "code": "C004", "slug": "Caitlyn", "name": "Caitlyn (The Sheriff of Piltover — Default PC Game Canon)",
            "palette": ["#D8A648", "#2B3258"],
            "plate_groups": [("main", "Piltover Clockwork Brass Heroes", "#D8A648", 1), ("accent", "Sheriff Navy Accent Trim", "#2B3258", 2)],
            "notes": "Original PC Game Canon Caitlyn cosplay accessory kit featuring her curved Piltover top-hat cog-and-goggle crest (cylinder-wrapped to r_horiz=96mm hat crown), curved gilded Sheriff shoulder guard, ornate Piltover Hextech Sheriff badge & belt buckle, brass coat buttons, collar gear clasps, and Victorian boot buckles.",
            "parts": [
                {"id": "H01", "slug": "Piltover_TopHat_Cog_Goggle_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Top-Hat Front Crown", "mount": "2x curved underside 10.4mm hat-band clip bridges", "plate_group": "main", "builder": build_c004_h01_caitlyn_tophat_cog_goggle_crest},
                {"id": "H02", "slug": "Piltover_Sheriff_Shoulder_Guard_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Right Shoulder", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "main", "builder": build_c004_h02_caitlyn_sheriff_shoulder_guard},
                {"id": "H03", "slug": "Piltover_Hextech_Sheriff_Badge_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Waist Belt Center", "mount": "Flush rear 34mm brooch pin bay + 2x Ø8.2mm magnets + 2 stitch tunnels", "plate_group": "main", "builder": build_c004_h03_caitlyn_sheriff_badge_buckle},
                {"id": "P01", "slug": "Piltover_Brass_Coat_Button", "qty": 6, "curved": False, "symmetric": True, "zone": "Sheriff Coat Front", "mount": "Flush rear recessed sew-in stitch-bar shank tunnel", "plate_group": "main", "builder": build_c004_p01_piltover_brass_button},
                {"id": "P02", "slug": "Sheriff_Collar_Gear_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Coat Collar Points L/R", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "accent", "builder": build_c004_p02_sheriff_collar_clasp},
                {"id": "P03", "slug": "Hextech_Boot_Buckle", "qty": 4, "curved": False, "symmetric": True, "zone": "Victorian Sheriff Boots", "mount": "Integrated dual 22mm beveled strap slots (slip-on)", "plate_group": "main", "builder": build_c004_p03_hextech_boot_buckle},
                {"id": "P04", "slug": "Piltover_Clockwork_Belt_Fob", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Chain / Belt Fob", "mount": "Top chain bail eyelet + flush rear Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c004_p04_piltover_clockwork_fob},
                {"id": "P05", "slug": "Hextech_Rifle_Sling_Strap_Buckle", "qty": 2, "curved": False, "symmetric": True, "zone": "Cross-Chest Bandolier Sling", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": build_c004_p05_rifle_sling_buckle},
            ],
            "flagged": [],
        },
        # --- C005 Vi ---
        {
            "code": "C005", "slug": "Vi", "name": "Vi (The Piltover Enforcer — Default PC Game Canon)",
            "palette": ["#D49A42", "#4A3A58"],
            "plate_groups": [("main", "Enforcer Riveted Brass Heroes", "#D49A42", 1), ("accent", "Hextech Iron-Plum Harness", "#4A3A58", 2)],
            "notes": "Original PC Game Canon Vi cosplay accessory kit featuring her curved wide-rim riveted Piltover Enforcer brass aviator goggles (IPD=64mm, distinct armored shroud silhouette), toothed twin-cog Hextech corset gear-buckle, curved forearm Hextech cuff-collar brackets, heavy riveted collar clasps, harness buckles, and hex studs. Oversized 40cm mechanical Atlas Gauntlets are flagged out of garment-hardware scope (0 Tripo 3D).",
            "parts": [
                {"id": "H01", "slug": "Piltover_Enforcer_Aviator_Goggles_Curved_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forehead / Eyes (IPD=64mm)", "mount": "2x curved underside 14mm elastic strap bridges", "plate_group": "main", "builder": build_c005_h01_vi_enforcer_aviator_goggles},
                {"id": "H02", "slug": "Toothed_Hextech_Corset_Gear_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Corset / Waist Belt Center", "mount": "Dual 25mm belt slots + flush rear 32mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "main", "builder": build_c005_h02_vi_hextech_corset_gear_buckle},
                {"id": "H03", "slug": "Forearm_Hextech_Cuff_Collar_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm Gauntlet Cuffs L/R", "mount": "2x curved underside 16mm elastic arm-strap bridges", "plate_group": "accent", "builder": build_c005_h03_vi_forearm_hextech_cuff},
                {"id": "P01", "slug": "Enforcer_Riveted_Collar_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Jacket Collar Points L/R", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main", "builder": build_c005_p01_enforcer_collar_clasp},
                {"id": "P02", "slug": "Piltover_Harness_Cobra_Buckle", "qty": 2, "curved": False, "symmetric": True, "zone": "Chest / Waist Harness", "mount": "Integrated dual 28mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(28.0, style="cobra", z_thick=8.4, part="frame_onepiece")},
                {"id": "P03", "slug": "Hextech_Armor_Hex_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Corset & Shoulder Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c005_p03_hextech_armor_stud},
                {"id": "P04", "slug": "Piltover_Enforcer_Shield_Badge", "qty": 1, "curved": False, "symmetric": True, "zone": "Chest / Shoulder Crest", "mount": "Flush rear 28mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c005_p04_enforcer_shield_badge},
                {"id": "P05", "slug": "Corset_Side_Lacing_Plate", "qty": 2, "curved": False, "symmetric": False, "zone": "Corset Side Panels L/R", "mount": "Beveled lacing slot + flush rear Ø8.2mm magnet & stitch tunnel", "plate_group": "accent", "builder": build_c005_p05_corset_lacing_plate},
            ],
            "flagged": [
                {"name": "Oversized 40cm Mechanical Atlas Gauntlets", "print_qty": 2, "reason": "Full-scale ~40cm articulated mechanical prop gauntlets exceeding garment-accessory scope; flagged for dedicated multi-plate prop engineering (0 Tripo 3D)."},
            ],
        },
        # --- C006 Akali ---
        {
            "code": "C006", "slug": "Akali", "name": "Akali (The Rogue Assassin — Base / K/DA ALL OUT)",
            "palette": ["#242836", "#58E0D4"],
            "plate_groups": [("main", "Kinkou Obsidian Mask & Kunai", "#242836", 1), ("accent", "K/DA Iridescent Cyan Trim", "#58E0D4", 2)],
            "notes": "PC Game Canon Akali cosplay accessory kit featuring her adult mannequin-fitted K/DA / Kinkou Cyber-Ninja Half-Mask (IPD=64mm clearance, H01a Rigged exact +2 genus & H01b Clean display shell), sculpted dragon-clasp geometric hairpin & belt plaque, con-safe Ionian throwing kunai & webbing holster, K/DA diamond belt buckles, sleeve clips, and zip-pulls.",
            "parts": [
                {"id": "H01a", "slug": "KDA_Kinkou_CyberNinja_HalfMask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Lower Face (IPD=64mm clearance)", "mount": "2x pre-slotted 10.4mm underside elastic bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c006_h01_akali_cyberninja_halfmask(with_rig=True)},
                {"id": "H01b", "slug": "KDA_Kinkou_CyberNinja_HalfMask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Lower Face (Clean Display Shell)", "mount": "Clean smooth underside (no bridges; display or custom foam)", "plate_group": "main", "builder": lambda: build_c006_h01_akali_cyberninja_halfmask(with_rig=False)},
                {"id": "H02", "slug": "Dragon_Clasp_Geometric_Hairpin_Plaque", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Hair Bun / Sash Belt", "mount": "Flush rear 32mm brooch bay + 2x Ø8.2mm magnets + hair-clip tunnel", "plate_group": "accent", "builder": build_c006_h02_akali_dragon_clasp_plaque},
                {"id": "H03", "slug": "ConSafe_Ionian_Kunai_Prop", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Thigh Holster / Hand Prop (Blunt Tip)", "mount": "Con-safe blunt >=2.5mm blade + pommel finger ring (no rear mount)", "plate_group": "main", "builder": build_c006_h03_akali_consafe_kunai},
                {"id": "P01", "slug": "ConSafe_Kunai_Webbing_Holster", "qty": 1, "curved": False, "symmetric": False, "zone": "Thigh / Belt Webbing", "mount": "Integrated 25mm beveled webbing slot (slip-on holster)", "plate_group": "main", "builder": lambda: make_kunai_or_holster_clip(part="holster_clip", webbing_w_mm=25.0)},
                {"id": "P02", "slug": "KDA_Diamond_Belt_Buckle", "qty": 2, "curved": False, "symmetric": True, "zone": "Waist / Thigh Straps", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": build_c006_p02_kda_diamond_buckle},
                {"id": "P03", "slug": "Kinkou_Tactical_Sleeve_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Jacket Sleeves & Straps", "mount": "Hidden rear click-in collar/fabric clip slot", "plate_group": "accent", "builder": build_c006_p03_kinkou_sleeve_clip},
                {"id": "P04", "slug": "KDA_Iridescent_Zip_Pull", "qty": 4, "curved": False, "symmetric": True, "zone": "Jacket Zippers", "mount": "Top reinforced keyring eyelet (slip-on pull fob)", "plate_group": "accent", "builder": lambda: make_dog_tag_or_keychain_fob(24.0, 44.0, style="zip_pull", z_thick=4.2)},
            ],
            "flagged": [],
        },
        # --- C007 Seraphine ---
        {
            "code": "C007", "slug": "Seraphine", "name": "Seraphine (The Starry-Eyed Songstress — Base / K/DA)",
            "palette": ["#E892C8", "#DCE6F8"],
            "plate_groups": [("main", "Starlight Rose-Pink Headphones & Heroes", "#E892C8", 1), ("accent", "Iridescent Pearl Clips & Rings", "#DCE6F8", 2)],
            "notes": "PC Game Canon Seraphine cosplay accessory kit featuring her hollowed Star-Wing K/DA Headphone Earcup Pair (with integrated 14.5mm headband channel), curved faceted crystal star-wing hair-crown, scalloped acoustic chest brooch, crystal star hairclips, stage belt buckle, and acoustic wing cuff rings.",
            "parts": [
                {"id": "H01", "slug": "StarWing_KDA_Headphone_Earcup", "qty": 2, "hero": True, "curved": False, "symmetric": False, "zone": "Headphones L/R", "mount": "Top integrated 14.5x4.2mm headband channel + hollow ear cavity", "plate_group": "main", "builder": build_c007_h01_seraphine_starwing_headphone},
                {"id": "H02", "slug": "Crystal_StarWing_HairCrown_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Headband / Crown", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges + 6 eyelets", "plate_group": "main", "builder": build_c007_h02_seraphine_crystal_starwing_crown},
                {"id": "H03", "slug": "Scalloped_Acoustic_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Collar Center", "mount": "Flush rear 32mm brooch pin bay + Ø8.2mm magnet + 2 stitch tunnels", "plate_group": "accent", "builder": build_c007_h03_seraphine_acoustic_brooch},
                {"id": "P01", "slug": "Crystal_Star_Hairclip", "qty": 4, "curved": False, "symmetric": True, "zone": "Hair Locks", "mount": "Flush rear recessed hair-clip pass-through tunnel", "plate_group": "accent", "builder": build_c007_p01_crystal_star_hairclip},
                {"id": "P02", "slug": "Starlight_Stage_Belt_Buckle", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Belt", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "main", "builder": build_c007_p02_starlight_belt_buckle},
                {"id": "P03", "slug": "Acoustic_Wing_Cuff_Ring", "qty": 4, "curved": False, "symmetric": True, "zone": "Fingers (Ø20mm Adult)", "mount": "Wearable finger ring band (prints flat Z=0)", "plate_group": "accent", "builder": build_c007_p03_acoustic_cuff_ring},
                {"id": "P04", "slug": "Stage_Star_Collar_Emblem", "qty": 1, "curved": False, "symmetric": True, "zone": "Neckline / Ribbon Center", "mount": "Flush rear 28mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c007_p04_stage_star_collar_emblem},
                {"id": "P05", "slug": "Starlight_Boot_Wing_Clip", "qty": 2, "curved": False, "symmetric": True, "zone": "Stage Boots / Ankles L/R", "mount": "Hidden rear click-in boot/collar pinch-clip slot", "plate_group": "accent", "builder": build_c007_p05_starlight_boot_wing_clip},
            ],
            "flagged": [],
        },
        # --- C008 Jhin ---
        {
            "code": "C008", "slug": "Jhin", "name": "Jhin (The Virtuoso — Default PC Game Canon)",
            "palette": ["#ECE8DC", "#D4A846"],
            "plate_groups": [("main", "Porcelain Theater Mask & Ivory", "#ECE8DC", 1), ("accent", "Virtuoso Baroque Gold Hardware", "#D4A846", 2)],
            "notes": "Original PC Game Canon Jhin cosplay accessory kit featuring his adult mannequin-fitted Asymmetrical Baroque Virtuoso Theater Mask (IPD=64mm, single beveled right-eye aperture, sealed left fluted temple filigree & sculpted crooked theater smile; H01a Rigged exact +2 genus & H01b Clean display shell), curved gilded right-shoulder mechanical armor plaque, 4-chamber cartridge waist belt buckle, baroque coat buttons, golden cuff clasps, and cloak pins.",
            "parts": [
                {"id": "H01a", "slug": "Virtuoso_Baroque_Theater_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "expected_n_bridges": 2, "zone": "Face (IPD=64mm, Single Right Eye)", "mount": "2x pre-slotted 10.4mm underside elastic bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c008_h01_jhin_virtuoso_theater_mask(with_rig=True)},
                {"id": "H01b", "slug": "Virtuoso_Baroque_Theater_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": False, "optional_clean": True, "needs_supports": True, "zone": "Face (Clean Display Shell)", "mount": "Clean smooth underside (no bridges; display or custom foam)", "plate_group": "main", "builder": lambda: build_c008_h01_jhin_virtuoso_theater_mask(with_rig=False)},
                {"id": "H02", "slug": "Virtuoso_Right_Shoulder_Armor_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Right Shoulder Housing", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "accent", "builder": build_c008_h02_jhin_shoulder_armor_plaque},
                {"id": "H03", "slug": "Four_Chamber_Cartridge_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Belt Center", "mount": "Dual 30mm beveled belt slots + 2x flush rear Ø8.2mm magnets", "plate_group": "accent", "builder": build_c008_h03_jhin_4chamber_cartridge_buckle},
                {"id": "P01", "slug": "Baroque_Coat_Button", "qty": 6, "curved": False, "symmetric": True, "zone": "Virtuoso Coat Front", "mount": "Flush rear recessed sew-in stitch-bar shank tunnel", "plate_group": "accent", "builder": build_c008_p01_baroque_coat_button},
                {"id": "P02", "slug": "Golden_Cuff_Filigree_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Sleeve Cuffs L/R", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c008_p02_golden_cuff_clasp},
                {"id": "P03", "slug": "Virtuoso_Cloak_Pin_Medallion", "qty": 2, "curved": False, "symmetric": True, "zone": "Cape / Cloak Shoulders", "mount": "Flush rear 25mm brooch pin channel + Ø8.2mm magnet bay", "plate_group": "accent", "builder": build_c008_p03_virtuoso_cloak_pin},
                {"id": "P04", "slug": "Virtuoso_FourPetal_Belt_Rosette", "qty": 2, "curved": False, "symmetric": True, "zone": "Hip Sash & Coat Tails", "mount": "Flush rear 30mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "accent", "builder": build_c008_p04_virtuoso_4petal_rosette},
            ],
            "flagged": [],
        },
        # --- C009 Yone ---
        {
            "code": "C009", "slug": "Yone", "name": "Yone (The Unforgotten — Default / Spirit Blossom)",
            "palette": ["#C82E3A", "#EAE4DA"],
            "plate_groups": [("main", "Azakana Crimson Demon Mask & Armor", "#C82E3A", 1), ("accent", "Spirit Blossom Ivory Medallion & Trim", "#EAE4DA", 2)],
            "notes": "PC Game Canon Yone cosplay accessory kit featuring his adult mannequin-fitted Split Azakana Demon Half-Mask (IPD=64mm twin slanted eye-slits, sharp asymmetrical brow horns & forehead split fissure; H01a Rigged exact +2 genus & H01b Clean display shell), curved Ionian collar yoke & shoulder crest, Spirit Blossom petal waist-sash medallion, samurai obi clasps, belt buckles, and fluted cord aglets.",
            "parts": [
                {"id": "H01a", "slug": "Azakana_Split_Demon_HalfMask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "expected_n_bridges": 2, "zone": "Face (IPD=64mm Twin Eye-Slits)", "mount": "2x pre-slotted 10.4mm underside elastic bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c009_h01_yone_azakana_demon_halfmask(with_rig=True)},
                {"id": "H01b", "slug": "Azakana_Split_Demon_HalfMask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": False, "optional_clean": True, "needs_supports": True, "zone": "Face (Clean Display Shell)", "mount": "Clean smooth underside (no bridges; display or custom foam)", "plate_group": "main", "builder": lambda: build_c009_h01_yone_azakana_demon_halfmask(with_rig=False)},
                {"id": "H02", "slug": "Ionian_Collar_Yoke_Shoulder_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Collar / Upper Shoulders", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "main", "builder": build_c009_h02_yone_ionian_collar_yoke},
                {"id": "H03", "slug": "SpiritBlossom_Petal_Waist_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Obi Sash Center", "mount": "Flush rear 32mm brooch pin bay + Ø8.2mm magnet + 2 stitch tunnels", "plate_group": "accent", "builder": build_c009_h03_yone_spiritblossom_medallion},
                {"id": "P01", "slug": "Samurai_Obi_Sash_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Obi Sash Cord", "mount": "Rear 26x3.2mm pass-through obi cord tunnel (slip-on)", "plate_group": "accent", "builder": build_c009_p01_samurai_obi_clasp},
                {"id": "P02", "slug": "Ionian_DemonFang_Obi_Sash_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Waist / Sword Obi Sash", "mount": "Dual 24mm sash slots + dual tassel eyelets + flush rear Ø8.2mm magnet", "plate_group": "main", "builder": build_c009_p02_azakana_demonfang_sash_clasp},
                {"id": "P03", "slug": "Ionian_Cord_Aglet", "qty": 4, "curved": False, "symmetric": True, "zone": "Sash Cord Ends", "mount": "Internal Ø5.6mm cord end-cap socket (slip-on aglet)", "plate_group": "accent", "builder": build_c009_p03_ionian_cord_aglet},
                {"id": "P04", "slug": "SpiritBlossom_Sash_Tassel_Plaque", "qty": 2, "curved": False, "symmetric": True, "zone": "Hip Obi Tassels L/R", "mount": "Bottom tassel eyelet + flush rear 28mm brooch bay & Ø8.2mm magnet", "plate_group": "accent", "builder": build_c009_p04_spiritblossom_tassel_plaque},
            ],
            "flagged": [],
        },
        # --- C010 Kindred ---
        {
            "code": "C010", "slug": "Kindred", "name": "Kindred (Lamb & Wolf — Default PC Game Canon)",
            "palette": ["#ECECE6", "#252834"],
            "plate_groups": [("main", "Lamb Ivory Porcelain Mask & Trim", "#ECECE6", 1), ("accent", "Wolf Shadow Crest & Runic Hardware", "#252834", 2)],
            "notes": "Original PC Game Canon Kindred cosplay accessory kit featuring the adult mannequin-fitted Lamb Sculpted Spiral-Mark Mask (IPD=64mm twin almond eye-slits & carved forehead/cheek spirals; H01a Rigged exact +2 genus & H01b Clean display shell), curved Wolf Jagged Faceted Companion Shoulder Crest, Yin-Yang Lamb-and-Wolf twin spiral chest medallion, carved runic strap clips, belt charms, and bow-quiver clasps.",
            "parts": [
                {"id": "H01a", "slug": "Lamb_SpiralMark_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Face (IPD=64mm Twin Almond Eyes)", "mount": "2x pre-slotted 10.4mm underside elastic bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c010_h01_kindred_lamb_spiral_mask(with_rig=True)},
                {"id": "H01b", "slug": "Lamb_SpiralMark_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Face (Clean Display Shell)", "mount": "Clean smooth underside (no bridges; display or custom foam)", "plate_group": "main", "builder": lambda: build_c010_h01_kindred_lamb_spiral_mask(with_rig=False)},
                {"id": "H02", "slug": "Wolf_Faceted_Shoulder_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulder / Companion Mantle", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "accent", "builder": build_c010_h02_kindred_wolf_shoulder_crest},
                {"id": "H03", "slug": "YinYang_LambWolf_Spiral_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Chest / Necklace Pendant", "mount": "Top chain bail + flush rear 32mm brooch bay + Ø8.2mm magnet", "plate_group": "main", "builder": build_c010_h03_kindred_yinyang_medallion},
                {"id": "P01", "slug": "Runic_Strap_Clip", "qty": 4, "curved": False, "symmetric": False, "zone": "Harness / Cloak Straps", "mount": "Beveled 22mm strap slot + flush rear stitch tunnel", "plate_group": "accent", "builder": build_c010_p01_runic_strap_clip},
                {"id": "P02", "slug": "Eternal_Hunter_Belt_Charm", "qty": 4, "curved": False, "symmetric": True, "zone": "Belt / Sash Charms", "mount": "Top jump-ring eyelet + flush rear Ø6.2mm magnet pocket", "plate_group": "main", "builder": build_c010_p02_eternal_hunter_charm},
                {"id": "P03", "slug": "Lamb_Bow_Quiver_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Quiver & Waist Strap", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": build_c010_p03_lamb_quiver_clasp},
                {"id": "P04", "slug": "Eternal_Hunters_Spiral_Shoulder_Disc", "qty": 2, "curved": False, "symmetric": False, "zone": "Mantle / Cloak Fasteners", "mount": "Flush rear 30mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c010_p04_eternal_spiral_shoulder_disc},
            ],
            "flagged": [],
        },
        # --- C011 Viego ---
        {
            "code": "C011", "slug": "Viego", "name": "Viego (The Ruined King — Default PC Game Canon)",
            "palette": ["#2EE0B8", "#222630"],
            "plate_groups": [("main", "Black-Mist Spectral Emerald Crown & Heart", "#2EE0B8", 1), ("accent", "Camavor Obsidian-Steel Hardware", "#222630", 2)],
            "notes": "Original PC Game Canon Viego cosplay accessory kit featuring his floating jagged 3-spire Ruined King crown headband (curved head-contoured gothic tiara w/ MW_66 wig-clip rig), curved hollowed-heart Black-Mist chest filigree frame, Camavor gothic sword-belt buckle, gothic jacket pyramid studs, triangular cuff clasps, and broken-crown collar pins.",
            "parts": [
                {"id": "H01", "slug": "RuinedKing_3Spire_Crown_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Crown / Headband", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges + 6 eyelets", "plate_group": "main", "builder": build_c011_h01_viego_ruined_king_crown},
                {"id": "H02", "slug": "HollowedHeart_BlackMist_Chest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Chest / Sternum Cutout", "mount": "2x curved underside 12mm elastic/pin strap bridges", "plate_group": "main", "builder": build_c011_h02_viego_hollowed_heart_chest_frame},
                {"id": "H03", "slug": "Camavor_Gothic_Sword_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Belt Center", "mount": "Dual 32mm beveled belt slots + 2x flush rear Ø8.2mm magnets", "plate_group": "accent", "builder": build_c011_h03_viego_camavor_sword_buckle},
                {"id": "P01", "slug": "Camavor_Gothic_Jacket_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Jacket Lapels & Shoulders", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c011_p01_gothic_jacket_stud},
                {"id": "P02", "slug": "Triangular_Cuff_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Jacket Sleeve Cuffs", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c011_p02_triangular_cuff_clasp},
                {"id": "P03", "slug": "Ruined_Collar_Pin", "qty": 2, "curved": False, "symmetric": True, "zone": "Jacket Collar Points L/R", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main", "builder": build_c011_p03_ruined_collar_pin},
                {"id": "P04", "slug": "Camavor_Royal_Crest_Cloak_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Cloak / Jacket Shoulders L/R", "mount": "Flush rear 30mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "accent", "builder": build_c011_p04_camavor_cloak_clasp},
                {"id": "P05", "slug": "BlackMist_Boot_Spur_Buckle", "qty": 2, "curved": False, "symmetric": True, "zone": "Gothic Boots L/R", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": build_c011_p05_blackmist_boot_buckle},
            ],
            "flagged": [],
        },
        # --- C012 Kai'Sa ---
        {
            "code": "C012", "slug": "KaiSa", "name": "Kai'Sa (Daughter of the Void — Base / K/DA)",
            "palette": ["#7C46D8", "#E6B8E8"],
            "plate_groups": [("main", "Void Amethyst Armor & Visor", "#7C46D8", 1), ("accent", "K/DA Prism Lilac Gems & Clips", "#E6B8E8", 2)],
            "notes": "PC Game Canon Kai'Sa cosplay accessory kit featuring her curved Void-Shell shoulder pod accent brackets, K/DA faceted diamond chest & belt buckle, curved angular Void cyber-visor rim (IPD=64mm), Void-diamond bodysuit armor studs, K/DA tech drop earrings, and hexagonal harness clips.",
            "parts": [
                {"id": "H01", "slug": "VoidShell_Shoulder_Pod_Bracket_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulders L/R", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "main", "builder": build_c012_h01_kaisa_voidshell_shoulder_bracket},
                {"id": "H02", "slug": "KDA_Faceted_Diamond_Chest_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Waist Center", "mount": "Dual 28mm belt slots + flush rear 32mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "accent", "builder": build_c012_h02_kaisa_kda_diamond_buckle},
                {"id": "H03", "slug": "Void_Cyber_Visor_Rim_Curved_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Eyes / Face (IPD=64mm)", "mount": "2x curved underside 14mm elastic strap bridges", "plate_group": "main", "builder": build_c012_h03_kaisa_void_cyber_visor},
                {"id": "P01", "slug": "Void_Diamond_Armor_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Bodysuit & Forearm Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c012_p01_void_diamond_stud},
                {"id": "P02", "slug": "KDA_Tech_Drop_Earring", "qty": 2, "curved": False, "symmetric": True, "zone": "Ears L/R", "mount": "Top reinforced earring jump-ring bail (slip-on earring)", "plate_group": "accent", "builder": build_c012_p02_kda_tech_earring},
                {"id": "P03", "slug": "Void_Harness_Hex_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Harness & Leg Straps", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "main", "builder": build_c012_p03_void_harness_clip},
                {"id": "P04", "slug": "Void_Forearm_Emitter_Plaque", "qty": 2, "curved": False, "symmetric": True, "zone": "Forearm Blasters L/R", "mount": "Flush rear 32mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c012_p04_void_forearm_emitter},
                {"id": "P05", "slug": "KDA_Shoulder_Wing_Brooch", "qty": 2, "curved": False, "symmetric": True, "zone": "Shoulder Straps L/R", "mount": "Flush rear 28mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "accent", "builder": build_c012_p05_kda_shoulder_wing_brooch},
            ],
            "flagged": [],
        },
        # --- C013 Evelynn ---
        {
            "code": "C013", "slug": "Evelynn", "name": "Evelynn (Agony's Embrace — K/DA ALL OUT / Coven)",
            "palette": ["#B83C8A", "#D8B458"],
            "plate_groups": [("main", "K/DA Velvet Magenta Eyewear & Claws", "#B83C8A", 1), ("accent", "Coven Gilded Gold Crown & Clasp", "#D8B458", 2)],
            "notes": "PC Game Canon Evelynn cosplay accessory kit featuring her curved K/DA faceted cat-eye diamond sunglasses (IPD=64mm), curved Coven gothic thorn-diadem crown (MW_66 wig-clip rig), baroque spiked corset clasp, wearable articulated claw finger-rings (x6), K/DA diamond belt studs, and Coven thorn strap keepers.",
            "parts": [
                {"id": "H01", "slug": "KDA_Faceted_Diamond_Sunglasses_Curved_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Eyes / Face (IPD=64mm)", "mount": "2x curved underside 14mm temple-arm/elastic bridges", "plate_group": "main", "builder": build_c013_h01_evelynn_kda_diamond_sunglasses},
                {"id": "H02", "slug": "Coven_Gothic_Thorn_Diadem_Crown_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Crown / Headband", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges + 6 eyelets", "plate_group": "accent", "builder": build_c013_h02_evelynn_coven_thorn_crown},
                {"id": "H03", "slug": "Baroque_Spiked_Corset_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Corset / Bodice Center", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnets + lacing eyelets", "plate_group": "accent", "builder": build_c013_h03_evelynn_spiked_corset_clasp},
                {"id": "H04", "slug": "Coven_Gothic_Shoulder_Epaulette_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Coven Shoulders L/R", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "accent", "builder": build_c013_h04_evelynn_coven_shoulder_epaulette},
                {"id": "P01", "slug": "Articulated_Claw_Finger_Ring", "qty": 6, "curved": False, "symmetric": True, "zone": "Fingers (Ø20mm Adult, Blunt Tip)", "mount": "Wearable claw finger-ring band (prints flat Z=0)", "plate_group": "main", "builder": build_c013_p01_articulated_claw_ring},
                {"id": "P02", "slug": "KDA_Diamond_Belt_Stud", "qty": 4, "curved": False, "symmetric": True, "zone": "Belt & Skirt Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c013_p02_kda_diamond_belt_stud},
                {"id": "P03", "slug": "Coven_Thorn_Strap_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Corset / Harness Straps", "mount": "Beveled 25mm belt pass-through slot (slip-on)", "plate_group": "accent", "builder": build_c013_p03_coven_thorn_strap_keeper},
                {"id": "P04", "slug": "Coven_Eclipse_Choker_Medallion", "qty": 1, "curved": False, "symmetric": True, "zone": "Choker / Neckline Center", "mount": "Top chain bail + flush rear 28mm brooch bay & Ø8.2mm magnet", "plate_group": "accent", "builder": build_c013_p04_coven_eclipse_choker_medallion},
                {"id": "P05", "slug": "KDA_Diva_Belt_Chain_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Waist Belt & Chain Anchor", "mount": "Dual 25mm beveled strap slots + bottom chain eyelet", "plate_group": "main", "builder": build_c013_p05_kda_diva_chain_buckle},
            ],
            "flagged": [],
        },
        # --- C014 Gwen ---
        {
            "code": "C014", "slug": "Gwen", "name": "Gwen (The Hallowed Seamstress — Default PC Game Canon)",
            "palette": ["#5AC4E8", "#E2BC5A"],
            "plate_groups": [("main", "Hallowed-Mist Azure Brooch & Drops", "#5AC4E8", 1), ("accent", "Seamstress Baroque Gold Bows & Buckles", "#E2BC5A", 2)],
            "notes": "Original PC Game Canon Gwen cosplay accessory kit featuring her curved baroque scissor-bow filigree hair-crown pair (MW_66 hair-clip bridges), gothic tufted pin-cushion & crossed-needle chest brooch, curved Hallowed-Mist corset buckle, golden dress diamond clasps, gothic Victorian boot buckles, and Hallowed ribbon drop charms.",
            "parts": [
                {"id": "H01", "slug": "Baroque_ScissorBow_HairCrown_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Twin Hair-Drill Crowns L/R", "mount": "2x curved underside MW_66 10.4mm hair-clip bridges", "plate_group": "accent", "builder": build_c014_h01_gwen_scissorbow_haircrown},
                {"id": "H02", "slug": "Gothic_PinCushion_Needle_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Collar Center", "mount": "Flush rear 32mm brooch pin bay + Ø8.2mm magnet + 2 stitch tunnels", "plate_group": "main", "builder": build_c014_h02_gwen_pincushion_needle_brooch},
                {"id": "H03", "slug": "HallowedMist_Corset_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Waist Corset Center", "mount": "Dual 24mm ribbon-sash slots + 2x curved underside 14mm corset bridges", "plate_group": "accent", "builder": build_c014_h03_gwen_hallowed_corset_buckle},
                {"id": "P01", "slug": "Golden_Dress_Diamond_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Bodice & Skirt Panels", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c014_p01_golden_dress_clasp},
                {"id": "P02", "slug": "Gothic_Seamstress_Boot_Buckle", "qty": 4, "curved": False, "symmetric": False, "zone": "Victorian Dress Boots", "mount": "Integrated dual 22mm beveled strap slots (slip-on)", "plate_group": "accent", "builder": build_c014_p02_gothic_boot_buckle},
                {"id": "P03", "slug": "Hallowed_Ribbon_Drop_Charm", "qty": 4, "curved": False, "symmetric": True, "zone": "Dress Bows & Hair Ribbons", "mount": "Top reinforced jump-ring eyelet (slip-on pendant)", "plate_group": "main", "builder": build_c014_p03_hallowed_ribbon_drop},
                {"id": "P04", "slug": "Seamstress_Scissor_Emblem_Brooch", "qty": 2, "curved": False, "symmetric": True, "zone": "Skirt Bows L/R", "mount": "Flush rear 30mm brooch pin bay + Ø8.2mm magnet pocket", "plate_group": "accent", "builder": build_c014_p04_seamstress_scissor_brooch},
                {"id": "P05", "slug": "Hallowed_Cuff_Lace_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Corset & Sleeve Ribbons", "mount": "Integrated dual 22mm beveled ribbon slots (slip-on)", "plate_group": "accent", "builder": build_c014_p05_hallowed_cuff_lace_clasp},
            ],
            "flagged": [],
        },
    ]


# ===========================================================================
# 5. VISUAL HERO PROOF COLLAGE COMPOSER, IP COMPLIANCE AUDIT & CLI
# ===========================================================================
def audit_mw108_ip_cleanliness() -> None:
    """Verify ZERO forbidden streaming/TV terms exist across all MW_108 manifests, listings & refs."""
    series_root = get_series_root(SERIES_CODE)
    # Construct regex cleanly without embedding forbidden literals in user-facing listings
    pat = re.compile(r"\b(" + "arc" + "ane|" + "net" + "flix)\b", re.IGNORECASE)
    hits: list[str] = []
    for p in series_root.rglob("*"):
        if not p.is_file():
            continue
        if pat.search(p.name):
            hits.append(f"FILENAME: {p}")
        if p.suffix.lower() in (".md", ".json"):
            txt = p.read_text(encoding="utf-8", errors="ignore")
            m = pat.search(txt)
            if m:
                hits.append(f"CONTENT ({m.group(0)}): {p}")
    if hits:
        raise RuntimeError("IP COMPLIANCE AUDIT FAILED:\n  " + "\n  ".join(hits))
    print(f"[IP AUDIT PASS] 0 forbidden TV/streaming marks across all files in {series_root.name}!", flush=True)


def build_heroes_collage() -> list[Path]:
    """Stitch all 14 `05_MW_108_C*_Bespoke_Heroes_Proof.png` boards into compact 1280px collages."""
    series_root = get_series_root(SERIES_CODE)
    proofs: list[tuple[str, Path]] = []
    for char_dir in sorted(series_root.glob("C*")):
        pngs = sorted((char_dir / "07_Real_Print_Photos").glob("05_MW_108_C*_Bespoke_Heroes_Proof.png"))
        if pngs:
            proofs.append((char_dir.name, pngs[0]))
    if not proofs:
        print("[WARN] No MW_108 hero proof PNGs found to stitch!")
        return []

    out_paths: list[Path] = []
    chunks = [
        ("mw108_heroes_collage.jpg", proofs),
        ("mw108_heroes_collage_p1.jpg", proofs[:7]),
        ("mw108_heroes_collage_p2.jpg", proofs[7:]),
    ]
    for fname, subset in chunks:
        if not subset:
            continue
        cols = 2
        rows = (len(subset) + cols - 1) // cols
        cell_w, cell_h = 640, 380
        hdr = 40
        canvas = Image.new("RGB", (cols * cell_w, hdr + rows * cell_h), (14, 16, 22))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, canvas.width, hdr], fill=(28, 34, 48))
        draw.text((12, 12), f"MW_108 League of Legends (PC Game Canon) Bespoke Heroes QA ({len(subset)} Champions) | 0 Tripo | 0/0/0/0", fill=(255, 226, 122))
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
    parser = argparse.ArgumentParser(description="MW_108 League of Legends (PC Game Canon) Cosplay Accessories Builder (C001-C014)")
    parser.add_argument("--pull-refs", action="store_true", help="Download & verify official PC Game Canon references")
    parser.add_argument("--build", action="store_true", help="Build STLs, .3mf profiles, Blender proofs, listings & strict QA")
    parser.add_argument("--only", type=str, default="", help="Comma-separated character codes (e.g. C001,C008)")
    parser.add_argument("--no-render", action="store_true", help="Skip Blender rendering (fast geometry/QA dry run)")
    parser.add_argument("--index", action="store_true", help="Rebuild MW_108 series index, distinctness & IP cleanliness audit")
    parser.add_argument("--collage", action="store_true", help="Build 1280px visual QA collages of all 14 hero proofs")
    args = parser.parse_args()

    if not any([args.pull_refs, args.build, args.index, args.collage]):
        parser.print_help()
        return 0

    if args.pull_refs:
        pull_all_mw108_refs()

    if args.build:
        t_all = time.time()
        specs = get_all_champion_specs()
        only_set = {x.strip().upper() for x in args.only.split(",") if x.strip()} if args.only else set()
        if only_set:
            specs = [s for s in specs if s["code"].upper() in only_set]
        results = []
        for spec in specs:
            man = run_series_character_build(
                SERIES_CODE,
                spec,
                render_blender=not args.no_render,
                write_listing=True,
                strict_qa=True,
                rebuild_series_index_after=False,
            )
            results.append(man)
        print(f"\n[BATCH COMPLETE] Built {len(results)} League of Legends champions in {time.time() - t_all:.1f}s!", flush=True)

    if args.index:
        series_root = get_series_root(SERIES_CODE)
        dist = audit_series_distinctness(series_root)
        print(
            f"\n[DISTINCTNESS] Scanned {dist['characters_scanned']} champions, {dist['heroes_scanned']} heroes | "
            f"duplicates={len(dist['duplicates'])} | passed={dist['passed']}",
            flush=True,
        )
        if not dist["passed"]:
            for dup in dist["duplicates"]:
                print(f"  [DUP HERO] {dup}", flush=True)
            raise RuntimeError(f"Hero distinctness audit FAILED with {len(dist['duplicates'])} duplicates!")
        idx_p = rebuild_series_index(SERIES_CODE)
        print(f"[SERIES INDEX OK] {idx_p}", flush=True)
        audit_mw108_ip_cleanliness()

    if args.collage:
        build_heroes_collage()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
