#!/usr/bin/env python3
"""
`@CosplayDad3D` MW_108 — League of Legends (PC Game Canon ONLY) Batch 3 (`C027`–`C036`)
=======================================================================================
Wave 6 Worker 6A — 100% Zero-Tripo, 100% Watertight 2-Manifold Procedural CAD.
Riot Games Legal Jibber Jabber (`GREEN_FREE_ONLY`):
  - 100% scratch-built parametric CAD (zero game asset rips).
  - 100% FREE Non-Commercial Fan Art Download only (zero paywalls, zero commercial resale).
  - Strictly Original PC Game Canon ONLY (Demacia / Noxus / Ionia / Shurima / Piltover / Targon).

Expands `MW_108_League_Of_Legends_Accessories` from 26 to 36 Champions (`C027`–`C036`):
  - C027 Garen           (Demacia — The Might of Demacia)
  - C028 Darius          (Noxus — The Hand of Noxus)
  - C029 Irelia          (Ionia — The Blade Dancer)
  - C030 Riven           (Noxus / Ionia — The Exile)
  - C031 Samira          (Noxus / Shurima — The Desert Rose)  [Mannequin Eyepatch H01a/H01b +2 genus]
  - C032 Fiora           (Demacia — House Laurent Grand Duelist)
  - C033 Swain           (Noxus — The Noxian Grand General)
  - C034 Syndra & LeBlanc (Ionia & Black Rose — Sovereign & Deceiver)
  - C035 Ezreal          (Piltover — The Prodigal Explorer)   [Open-Lens Brass Aviator Goggles IPD=64mm]
  - C036 Sona & Soraka   (Demacia / Targon — Maven & Starchild) [Flagged: Soraka Forehead Unicorn Horn]

Usage:
    python scripts/mw108_lol_b3_c027_c036.py --pull-refs
    python scripts/mw108_lol_b3_c027_c036.py --dry-geometry [--only C031,C035]
    python scripts/mw108_lol_b3_c027_c036.py --check-sep
    python scripts/mw108_lol_b3_c027_c036.py --build [--only C027,C028] [--no-render]
    python scripts/mw108_lol_b3_c027_c036.py --index
    python scripts/mw108_lol_b3_c027_c036.py --collage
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
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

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
    audit_character_pack,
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
B3_CODES = {f"C{i:03d}" for i in range(27, 37)}
WIKI_API_LOL = "https://wiki.leagueoflegends.com/en-us/api.php"
CDRAGON_BASE = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default/assets/characters"
MANNEQUIN_STL = REPO_ROOT / "assets" / "mannequins" / "Adult_Cosplay_Head_Mannequin_mm.stl"


# ===========================================================================
# 1. CANONICAL PC GAME REFERENCE PULLER (CommunityDragon Base + Riot Wiki Render)
# ===========================================================================
CHAMP_WIKI_FILES_B3: dict[str, list[tuple[str, str]]] = {
    "C027": [("render_base", "File:Garen_Render.png")],
    "C028": [("render_base", "File:Darius_Render.png")],
    "C029": [("render_base", "File:Irelia_Render.png")],
    "C030": [("render_base", "File:Riven_Render.png")],
    "C031": [("render_base", "File:Samira_Render.png")],
    "C032": [("render_base", "File:Fiora_Render.png")],
    "C033": [("render_base", "File:Swain_Render.png")],
    "C034": [
        ("syndra_render", "File:Syndra_Render.png"),
        ("leblanc_render", "File:LeBlanc_Render.png"),
    ],
    "C035": [("render_base", "File:Ezreal_Render.png")],
    "C036": [
        ("sona_render", "File:Sona_Render.png"),
        ("soraka_render", "File:Soraka_Render.png"),
    ],
}


def get_lol_b3_ref_queries() -> list[CharacterRefQuery]:
    """One verified CommunityDragon PC Base Splash per champion (zero duplicate splashes, zero alt-skins)."""
    roster: list[tuple[str, str, str, list[tuple[str, str]]]] = [
        ("C027", "Garen", "Garen (The Might of Demacia)", [
            ("base_splash", f"{CDRAGON_BASE}/garen/skins/base/images/garen_splash_centered_0.jpg"),
        ]),
        ("C028", "Darius", "Darius (The Hand of Noxus)", [
            ("base_splash", f"{CDRAGON_BASE}/darius/skins/base/images/darius_splash_centered_0.jpg"),
        ]),
        ("C029", "Irelia", "Irelia (The Blade Dancer — Ionia)", [
            ("base_splash", f"{CDRAGON_BASE}/irelia/skins/base/images/irelia_splash_centered_0.jpg"),
        ]),
        ("C030", "Riven", "Riven (The Exile — Noxus / Ionia)", [
            ("base_splash", f"{CDRAGON_BASE}/riven/skins/base/images/riven_splash_centered_0.jpg"),
        ]),
        ("C031", "Samira", "Samira (The Desert Rose — Noxus / Shurima)", [
            ("base_splash", f"{CDRAGON_BASE}/samira/skins/base/images/samira_splash_centered_0.jpg"),
        ]),
        ("C032", "Fiora", "Fiora (The Grand Duelist — House Laurent, Demacia)", [
            ("base_splash", f"{CDRAGON_BASE}/fiora/skins/base/images/fiora_splash_centered_0.jpg"),
        ]),
        ("C033", "Swain", "Swain (The Noxian Grand General)", [
            ("base_splash", f"{CDRAGON_BASE}/swain/skins/base/images/swain_splash_centered_0.jpg"),
        ]),
        ("C034", "SyndraLeBlanc", "Syndra & LeBlanc (Ionia & Black Rose)", [
            ("syndra_base_splash", f"{CDRAGON_BASE}/syndra/skins/base/images/syndra_splash_centered_0.jpg"),
            ("leblanc_base_splash", f"{CDRAGON_BASE}/leblanc/skins/base/images/leblanc_splash_centered_0.jpg"),
        ]),
        ("C035", "Ezreal", "Ezreal (The Prodigal Explorer — Piltover)", [
            ("base_splash", f"{CDRAGON_BASE}/ezreal/skins/base/images/ezreal_splash_centered_0.jpg"),
        ]),
        ("C036", "SonaSoraka", "Sona & Soraka (Demacia / Targon)", [
            ("sona_base_splash", f"{CDRAGON_BASE}/sona/skins/base/images/sona_splash_centered_0.jpg"),
            ("soraka_base_splash", f"{CDRAGON_BASE}/soraka/skins/base/images/soraka_splash_centered_0.jpg"),
        ]),
    ]
    queries: list[CharacterRefQuery] = []
    for code, slug, name, direct_urls in roster:
        queries.append(
            CharacterRefQuery(
                code=code,
                slug=slug,
                name=name,
                search_terms=[f"__riot_game_canon_b3_direct_{slug.lower()}__"],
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


def _download_riot_wiki_rgb_jpg(url: str, bg_rgb: tuple[int, int, int] = (36, 40, 50)) -> tuple[bytes, int, int] | None:
    """Download Riot Wiki render and cleanly composite alpha onto neutral studio RGB (ZERO uncomposited RGBA stripes!)."""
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
            if min(w, h) < MIN_IMAGE_DIM:
                return None
            if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
                rgba = im.convert("RGBA")
                bg = Image.new("RGB", rgba.size, bg_rgb)
                bg.paste(rgba, mask=rgba.split()[3])
                rgb = bg
            else:
                rgb = im.convert("RGB")
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=93)
            out_b = buf.getvalue()
            if len(out_b) < MIN_IMAGE_BYTES:
                return None
            return (out_b, w, h)
    except Exception:
        return None


def pull_all_mw108_b3_refs() -> Path:
    proof_out = Path(tempfile.gettempdir()) / "mw108_b3_refs_proof.png"
    queries = get_lol_b3_ref_queries()
    res = pull_series_references(SERIES_CODE, queries, proof_out=proof_out, max_imgs_per_char=4)
    series_root = get_series_root(SERIES_CODE)

    all_titles = [ft for items in CHAMP_WIKI_FILES_B3.values() for _, ft in items]
    url_map = _resolve_riot_wiki_urls(all_titles)

    tiles: list[tuple[str, Path]] = []
    for q in queries:
        char_dir = series_root / f"{q.code}_{q.slug}_Accessories"
        ref_dir = char_dir / "01_Reference_Photos"
        src_p = ref_dir / "reference_sources.json"
        if not src_p.exists():
            continue
        meta = json.loads(src_p.read_text(encoding="utf-8"))
        images = [im for im in meta.get("images", []) if im.get("source") == "direct"]
        keep_names = {im["file"] for im in images}
        for fp in ref_dir.iterdir():
            if fp.is_file() and fp.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and fp.name not in keep_names:
                fp.unlink(missing_ok=True)
        seen_sha = {im["sha256"] for im in images if im.get("sha256")}
        slug_l = re.sub(r"[^a-z0-9]+", "_", q.slug.lower()).strip("_")

        added = 0
        for kind_lbl, ft in CHAMP_WIKI_FILES_B3.get(q.code, []):
            url = url_map.get(ft.replace(" ", "_").lower())
            if not url:
                continue
            dl = _download_riot_wiki_rgb_jpg(url)
            if not dl:
                continue
            data, w, h = dl
            sha = hashlib.sha256(data).hexdigest()
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            idx_num = len(images) + 1
            fname = f"{idx_num:02d}_{slug_l}_riotwiki_{kind_lbl}.jpg"
            for _att in range(4):
                try:
                    ref_dir.mkdir(parents=True, exist_ok=True)
                    (ref_dir / fname).write_bytes(data)
                    break
                except OSError:
                    if _att == 3:
                        raise
                    time.sleep(2.0)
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
        print(f"  [REFS OK] MW_108-{q.code} {q.slug:15s} total={len(images)} canonical PC base refs (+{added} RGB renders)", flush=True)

        for sm in images:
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
            f"MW_108 League of Legends Batch 3 (C027-C036 PC Game Canon ONLY) Refs | {found_cnt}/10 Verified ({len(tiles)} imgs)",
            fill=(255, 232, 128),
        )
        for i, (lbl, imp) in enumerate(tiles):
            r, c = divmod(i, cols)
            im = Image.open(imp).convert("RGB")
            im.thumbnail((tw - 10, th - 26), Image.Resampling.LANCZOS)
            canvas.paste(im, (c * tw + (tw - im.width) // 2, hdr + r * th + 22 + (th - 26 - im.height) // 2))
            draw.text((c * tw + 6, hdr + r * th + 4), lbl[:44], fill=(255, 232, 120))
        proof_out.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(proof_out, quality=90)
        print(f"  [PROOF] Saved 1280px reference contact sheet: {proof_out} ({canvas.width}x{canvas.height}px)", flush=True)

    return proof_out


# ===========================================================================
# 2. BESPOKE PROCEDURAL SCULPTING HELPERS (ZERO FLAT-SUBDIVISION PADDING!)
# ===========================================================================
def _poly_circle(cx: float, cy: float, rx: float, ry: float, n: int = 56) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _poly_rounded_rect(w: float, h: float, r: float, n_arc: int = 7, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    r = min(r, 0.45 * min(w, h))
    hx, hy = 0.5 * w - r, 0.5 * h - r
    pts: list[tuple[float, float]] = []
    corners = [(hx, hy, 0.0, 90.0), (-hx, hy, 90.0, 180.0), (-hx, -hy, 180.0, 270.0), (hx, -hy, 270.0, 360.0)]
    for ox, oy, a0, a1 in corners:
        for a in np.linspace(math.radians(a0), math.radians(a1), n_arc):
            pts.append((cx + ox + r * math.cos(a), cy + oy + r * math.sin(a)))
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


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


def _beveled_poly_safe(
    pts_ccw: list[tuple[float, float]] | np.ndarray,
    z_thick: float = 5.4,
    bevel: float = 1.3,
    z_base: float = 0.0,
    bot_bevel: float = 0.35,
    name: str = "bev_poly_safe",
) -> mf.Manifold:
    """Concave-safe OpenCascade BREP chamfered polygon prism (ZERO centroid-fan folded webs, 0.00 mm² SI!)."""
    pts = _ensure_ccw(np.asarray(pts_ccw, dtype=np.float64))
    keep = [pts[0]]
    for p in pts[1:]:
        if float(np.hypot(p[0] - keep[-1][0], p[1] - keep[-1][1])) > 1e-3:
            keep.append(p)
    if len(keep) > 2 and float(np.hypot(keep[-1][0] - keep[0][0], keep[-1][1] - keep[0][1])) < 1e-3:
        keep.pop()
    wire = bd.Wire.make_polygon([bd.Vector(float(x), float(y), float(z_base)) for x, y in keep], close=True)
    face = bd.Face(wire)
    sol = bd.extrude(face, amount=float(z_thick))
    b = max(0.15, min(float(bevel), 0.42 * float(z_thick)))
    bb = max(0.0, min(float(bot_bevel), 0.35 * float(z_thick)))
    if b > 0.05:
        top_e = [e for e in sol.edges() if abs(e.center().Z - (z_base + z_thick)) < 1e-3]
        if top_e:
            sol = bd.chamfer(top_e, length=b)
    if bb > 0.05:
        bot_e = [e for e in sol.edges() if abs(e.center().Z - z_base) < 1e-3]
        if bot_e:
            sol = bd.chamfer(bot_e, length=bb)
    return build123d_to_manifold(sol, tolerance=0.08, angular_tolerance=0.15, name=name)


def _make_fluted_poly_welt(
    outer_ccw: np.ndarray,
    ring_w: float = 4.5,
    z_foot: float = 3.2,
    z_rim_in: float = 7.6,
    z_rim_out: float = 8.0,
    z_floor: float = 6.0,
    n_u: int = 20,
    max_edge: float = 2.2,
    name: str = "poly_welt",
) -> mf.Manifold:
    """Concave-fluted perimeter welt tracing any closed CCW polygon (offsets coarse polygon BEFORE paired subdivision -> 0.00 mm² SI!)."""
    c_out = _ensure_ccw(np.asarray(outer_ccw, dtype=np.float64))
    # Collapse collinear micro-segments before offsetting so sharp corners never self-intersect
    if len(c_out) > 12:
        filt = []
        n0 = len(c_out)
        for i in range(n0):
            p_prev = c_out[(i - 1) % n0]
            p_cur = c_out[i]
            p_next = c_out[(i + 1) % n0]
            v1 = p_cur - p_prev
            v2 = p_next - p_cur
            l1, l2 = float(np.hypot(v1[0], v1[1])), float(np.hypot(v2[0], v2[1]))
            if l1 < 1e-6 or l2 < 1e-6:
                continue
            cos_a = float((v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2))
            if cos_a < 0.9992:
                filt.append(p_cur)
        if len(filt) >= 3:
            c_out = _ensure_ccw(np.asarray(filt, dtype=np.float64))
    c_in = _offset_polygon_inward(c_out, ring_w)
    n = len(c_out)
    p_out_l: list[np.ndarray] = []
    p_in_l: list[np.ndarray] = []
    for i in range(n):
        j = (i + 1) % n
        elen = float(np.hypot(c_out[j, 0] - c_out[i, 0], c_out[j, 1] - c_out[i, 1]))
        steps = max(1, int(math.ceil(elen / max_edge)))
        for s in range(steps):
            t = s / steps
            p_out_l.append(c_out[i] * (1.0 - t) + c_out[j] * t)
            p_in_l.append(c_in[i] * (1.0 - t) + c_in[j] * t)
    ring = build_closed_ring_ribbon_mm(
        np.asarray(p_in_l, dtype=np.float64),
        np.asarray(p_out_l, dtype=np.float64),
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_rim_in, z_rim_out=z_rim_out, z_floor=z_floor),
        n_u=n_u, z_base=-1.0, name=name,
    )
    return clip_flat_back_mm(ring)


def _faceted_emerald_gem(
    cx: float, cy: float, rx: float, ry: float,
    z_base: float = 2.4, z_girdle: float = 6.2, z_table: float = 10.2,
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
    z_base: float = 2.2, z_girdle: float = 6.0, z_apex: float = 10.4,
    rot_deg: float = 0.0, n_side: int = 8, name: str = "marquise_gem",
) -> mf.Manifold:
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
    z_foot: float = 2.0, z_peak: float = 7.8,
    n_ctrl: int = 13, n_s: int = 68, n_u: int = 24,
    z_base: float = -1.0, name: str = "crescent_arc",
) -> mf.Manifold:
    angs = np.linspace(math.radians(deg_start), math.radians(deg_end), n_ctrl)
    c_pts = [(cx + radius * math.cos(a), cy + radius * math.sin(a)) for a in angs]
    s_norm = np.linspace(-1.0, 1.0, n_ctrl)
    hws = [hw_tip + (hw_max - hw_tip) * max(0.0, 1.0 - abs(s) ** 1.65) for s in s_norm]
    return _ribbon_from_centerline(
        c_pts, hws,
        prof_baroque_keel(z_foot=z_foot, z_peak_fn=lambda s: z_foot + (z_peak - z_foot) * (0.40 + 0.60 * math.sin(s * math.pi)), sharpness=0.70),
        n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=max(1.0, 1.5 * hw_tip), name=name,
    )


def _pyramid_stud(cx: float, cy: float, r: float, z_base: float, z_shoulder: float, z_tip: float, n_sides: int = 4, rot_deg: float = 45.0) -> mf.Manifold:
    """Crisp faceted pyramid/diamond armor stud sitting visibly proud above a plate."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + math.radians(rot_deg)
    r0 = _ensure_ccw(np.column_stack([cx + r * np.cos(ang), cy + r * np.sin(ang)]))
    r1 = _ensure_ccw(np.column_stack([cx + 0.84 * r * np.cos(ang), cy + 0.84 * r * np.sin(ang)]))
    return make_prism_from_rings(
        rings_xy=[r0, r1],
        rings_z=[z_base, z_shoulder],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy, z_tip],
        name="pyr_stud",
    )


def _sculpted_rose_blossom(cx: float, cy: float, r_outer: float, z_base: float, z_peak: float, n_outer: int = 6, n_inner: int = 5) -> mf.Manifold:
    """Multi-tiered sculpted swirling rose rosette with raised curved petal rims & domed core."""
    parts: list[mf.Manifold] = []
    # Outer cupped petals
    for k in range(n_outer):
        a0 = k * (360.0 / n_outer)
        a_pts = []
        for s in np.linspace(-26.0, 26.0, 7):
            rad = math.radians(a0 + float(s))
            rr = r_outer * (0.76 + 0.24 * math.cos(math.radians(float(s) * 2.5)))
            a_pts.append((cx + rr * math.cos(rad), cy + rr * math.sin(rad)))
        parts.append(
            _ribbon_from_centerline(
                a_pts, [r_outer * 0.16, r_outer * 0.24, r_outer * 0.29, r_outer * 0.30, r_outer * 0.29, r_outer * 0.24, r_outer * 0.16],
                prof_acanthus_blade(z_foot_L=z_base + 1.0, z_foot_R=z_base + 1.6, z_peak_fn=z_peak - 1.2, ridge_u=0.65),
                n_s=28, n_u=16, z_base=z_base - 0.5, name="rose_p_out",
            )
        )
    # Inner offset spiraling petals
    for k in range(n_inner):
        a0 = k * (360.0 / n_inner) + 28.0
        a_pts = []
        for s in np.linspace(-28.0, 28.0, 6):
            rad = math.radians(a0 + float(s))
            rr = r_outer * 0.48 * (0.78 + 0.22 * math.cos(math.radians(float(s) * 2.2)))
            a_pts.append((cx + rr * math.cos(rad), cy + rr * math.sin(rad)))
        parts.append(
            _ribbon_from_centerline(
                a_pts, [r_outer * 0.12, r_outer * 0.19, r_outer * 0.22, r_outer * 0.22, r_outer * 0.19, r_outer * 0.12],
                prof_baroque_keel(z_foot=z_base + 2.2, z_peak_fn=z_peak, sharpness=0.65),
                n_s=22, n_u=14, z_base=z_base - 0.5, name="rose_p_in",
            )
        )
    # Central rosebud dome
    parts.append(make_domed_bead_mm(cx, cy, r_outer * 0.24, r_outer * 0.24, z_base=z_base, z_foot=z_peak - 1.4, z_peak=z_peak + 1.0, n_ang=24, n_rad=8))
    return union_all(parts)


def _lathe_stepped_boss(cx: float, cy: float, r_z_pairs: list[tuple[float, float]], n_seg: int = 36) -> mf.Manifold:
    """Revolved stepped mechanical brass dial / turret / rivet boss."""
    prof = [(0.0, r_z_pairs[0][1])] + [(float(r), float(z)) for (r, z) in r_z_pairs] + [(0.0, r_z_pairs[-1][1])]
    c = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(np.asarray(prof, dtype=np.float64))]), circular_segments=n_seg)
    return c.translate([cx, cy, 0.0])


def _slotted_brass_screw(cx: float, cy: float, r: float, z_base: float, z_top: float, slot_deg: float = 25.0, n_seg: int = 24) -> mf.Manifold:
    head = _lathe_stepped_boss(cx, cy, [(r, z_base), (r, z_top - 0.9), (0.76 * r, z_top)], n_seg=n_seg)
    slot = _chamfered_box(2.2 * r, max(1.1, 0.26 * r), 2.2, bevel=0.18, cx=0.0, cy=0.0, z0=z_top - 1.25).rotate([0.0, 0.0, slot_deg]).translate([cx, cy, 0.0])
    return head - slot


def _sculpted_rope_bead_chain(
    pts_xy: list[tuple[float, float]] | np.ndarray,
    n_beads: int,
    rx: float = 3.0, ry: float = 1.9,
    z_base: float = 2.0, z_foot: float = 4.8, z_peak: float = 8.0,
    tilt_deg: float = 34.0,
) -> mf.Manifold:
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


# ===========================================================================
# 3. BESPOKE CHAMPION CAD BUILDERS (MW_108-C027 .. C036)
# ===========================================================================

# ---------------------------------------------------------------------------
# C027: GAREN — The Might of Demacia (Demacia PC Game Canon)
# ---------------------------------------------------------------------------
def build_c027_h01_garen_winged_sword_gorget_crest() -> mf.Manifold:
    """Curved M-arched openwork Demacian winged-sword gorget crest (`183 x 107 mm`, curved `r_horiz=104`, 0 SI!)."""
    # Central Demacian royal shield escutcheon + commanding vertical Greatsword spire & crossguard!
    shield = _beveled_poly_safe(np.array([
        [0.0, 26.0], [-22.0, 14.0], [-24.0, -14.0], [0.0, -40.0], [24.0, -14.0], [22.0, 14.0],
    ], dtype=np.float64), z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="gr_shield")
    sword_blade = _ribbon_from_centerline(
        [(0.0, -54.0), (0.0, -14.0), (0.0, 22.0), (0.0, 46.0)],
        [1.8, 6.6, 7.0, 4.6],
        prof_baroque_keel(z_foot=2.6, z_peak_fn=11.4, sharpness=0.84),
        n_s=56, n_u=22, name="gr_sword_blade",
    )
    crossguard = _ribbon_from_centerline([(-30.0, 18.0), (0.0, 14.0), (30.0, 18.0)], [3.2, 5.2, 3.2], prof_concave_fluted_band(z_foot=2.6, z_rim_in=9.6, z_rim_out=9.8, z_floor=7.4), n_s=44, n_u=18, name="gr_xguard")
    pommel = _faceted_emerald_gem(0.0, 42.0, 5.8, 7.0, z_base=2.8, z_girdle=8.0, z_table=11.6, name="gr_sword_pommel")
    # 3 dramatic M-arched openwork Demacian eagle wing pinions (high shoulder arch sweeping boldly outward-downward!)
    wing_r1 = _ribbon_from_centerline(
        [(14.0, 14.0), (42.0, 32.0), (74.0, 26.0), (96.0, 6.0)],
        [5.2, 7.6, 6.4, 1.8],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=10.6, ridge_u=0.40),
        n_s=58, n_u=22, name="gr_w1",
    )
    wing_r2 = _ribbon_from_centerline(
        [(14.0, 2.0), (44.0, 12.0), (70.0, 4.0), (88.0, -16.0)],
        [4.6, 6.2, 5.2, 1.6],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=9.8, ridge_u=0.42),
        n_s=52, n_u=20, name="gr_w2",
    )
    wing_r3 = _ribbon_from_centerline(
        [(14.0, -10.0), (40.0, -8.0), (62.0, -18.0), (74.0, -34.0)],
        [4.2, 5.2, 4.4, 1.5],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=9.0, ridge_u=0.44),
        n_s=44, n_u=18, name="gr_w3",
    )
    brace_r = _ribbon_from_centerline(
        [(16.0, -16.0), (40.0, 6.0), (54.0, 24.0)],
        [4.4, 5.0, 4.2],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.8),
        n_s=44, n_u=18, name="gr_brace",
    )
    # Central sapphire diamond bezel + collar rivets
    bez = make_beveled_diamond_bezel_mm(0.0, -6.0, 12.6, 16.0, 8.8, 11.4, 5.0, 6.8, z_base=3.4, z_skirt=7.6, z_ridge=11.8, z_groove=9.0)
    gem = make_faceted_diamond_gem_mm(0.0, -6.0, 4.8, 6.6, z_base=5.8, z_girdle=10.0, z_apex=13.6)
    riv_r = union_all([_pyramid_stud(x, y, 3.0, 3.8, 6.8, 8.8, n_sides=4) for (x, y) in [(42.0, 24.0), (58.0, 12.0), (48.0, -10.0)]])

    flat = clip_flat_back_mm(union_all([shield, sword_blade, crossguard, pommel, mirror_x_union(wing_r1 + wing_r2 + wing_r3 + brace_r + riv_r), bez, gem]))
    brs = [
        _make_clean_underside_bridge(-44.0, 10.0, tun_w=12.0, tun_h=2.8, length=9.8, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(44.0, 10.0, tun_w=12.0, tun_h=2.8, length=9.8, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=104.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c027_h02_garen_lionplume_sunburst_shoulder_rimguard() -> mf.Manifold:
    """Curved Demacian arched C-horseshoe lion-plume & sunburst heavy shoulder rim-guard (`168 x 116 mm`, concave-safe 0 SI!)."""
    # Distinctive thick semi-annular arched horseshoe rim-guard (open lower deltoid bay — concave-safe BREP chamfer!)
    outer_arc = [(82.0 * math.cos(a), -12.0 + 78.0 * math.sin(a)) for a in np.linspace(math.radians(-16.0), math.radians(196.0), 33)]
    inner_arc = [(44.0 * math.cos(a), -18.0 + 44.0 * math.sin(a)) for a in np.linspace(math.radians(196.0), math.radians(-16.0), 25)]
    base = _beveled_poly_safe(outer_arc + inner_arc, z_thick=5.8, bevel=1.5, bot_bevel=0.4, name="gr_sh_arch")

    # Massive proud fluted upper rim molding tracing the Demacian pauldron crest
    crest_c = [(72.0 * math.cos(a), -12.0 + 68.0 * math.sin(a)) for a in np.linspace(math.radians(-12.0), math.radians(192.0), 21)]
    crest_rib = _ribbon_from_centerline(crest_c, [6.2] * len(crest_c), prof_concave_fluted_band(z_foot=3.6, z_rim_in=9.8, z_rim_out=10.4, z_floor=7.6), n_s=84, n_u=24, name="gr_sh_rim")

    # Sculpted crowning Demacian sunburst rays (7 bold proud triangular/fluted rays radiating above arch!)
    rays = []
    for a_deg in np.linspace(24.0, 156.0, 7):
        rad = math.radians(float(a_deg))
        ca, sa = math.cos(rad), math.sin(rad)
        r0 = 44.0
        r1 = 94.0 if abs(a_deg - 90.0) < 3.0 else (84.0 if abs(a_deg - 90.0) < 26.0 else 78.0)
        p0 = (r0 * ca, -12.0 + r0 * sa)
        p1 = (r1 * ca, -12.0 + r1 * sa)
        rays.append(_ribbon_from_centerline([p0, p1], [5.0, 1.8], prof_baroque_keel(z_foot=3.6, z_peak_fn=10.4, sharpness=0.76), n_s=26, n_u=16, name="gr_sunray"))

    # Twin lion-plume curling mane scrolls sweeping outward along the left & right lower flanks
    plume_r = _ribbon_from_centerline(
        [(52.0, 26.0), (74.0, 12.0), (86.0, -8.0), (78.0, -28.0), (62.0, -34.0)],
        [5.0, 6.8, 7.2, 5.4, 2.2],
        prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.2, z_peak_fn=10.6, ridge_u=0.44),
        n_s=56, n_u=22, name="gr_lion_plume",
    )
    # Central raised sunburst shield medallion & proud steel rivets
    sun_ring = _sculpted_fluted_ring(0.0, 44.0, r_in=11.0, r_out=16.5, z_foot=4.0, z_rim_in=9.8, z_rim_out=10.2, z_floor=7.8, n_seg=48, n_u=18, name="gr_sun_ring")
    sun_gem = make_domed_bead_mm(0.0, 44.0, 9.6, 9.6, z_base=4.2, z_foot=8.2, z_peak=12.4, n_ang=28, n_rad=10)
    bolts_r = union_all([_hex_bolt_boss(x, y, r_outer=3.4, z_base=4.2, z_top=9.0) for (x, y) in [(58.0, 8.0), (64.0, -14.0), (34.0, 38.0)]])

    flat = clip_flat_back_mm(union_all([base, crest_rib, mirror_x_union(plume_r + bolts_r), sun_ring, sun_gem] + rays))
    brs = [
        _make_clean_underside_bridge(-58.0, 10.0, tun_w=16.0, tun_h=3.2, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(58.0, 10.0, tun_w=16.0, tun_h=3.2, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=132.0, bridges=None, max_edge_mm=2.2)


def build_c027_h03_garen_stepped_chevron_waist_buckle() -> mf.Manifold:
    """Stepped-chevron Demacian winged armored waist buckle with pierced gothic bays (flat Z=0, `150 x 98 mm`)."""
    outer = _ensure_ccw(np.array([
        [0.0, 22.0], [-22.0, 38.0], [-56.0, 42.0], [-75.0, 24.0],
        [-72.0, -10.0], [-48.0, -20.0], [-32.0, -24.0], [-18.0, -40.0],
        [0.0, -56.0], [18.0, -40.0], [32.0, -24.0], [48.0, -20.0],
        [72.0, -10.0], [75.0, 24.0], [56.0, 42.0], [22.0, 38.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="gr_bkl_base")

    slot_r = _beveled_slot_cutter(8.0, 30.0, -1.0, 10.0, flare=0.8, cx=56.0, cy=10.0)
    bay_r = _beveled_poly(np.array([[22.0, 24.0], [42.0, 26.0], [42.0, -6.0], [24.0, -8.0]]), z_thick=14.0, bevel=0.35, z_base=-1.5, bot_bevel=0.0, name="gr_bay")
    frame = base - mirror_x_union(slot_r + bay_r)

    chev1 = _ribbon_from_centerline([(-52.0, 34.0), (-22.0, 12.0), (0.0, -12.0), (22.0, 12.0), (52.0, 34.0)], [4.4, 4.8, 5.6, 4.8, 4.4], prof_baroque_keel(z_foot=4.4, z_peak_fn=10.6, sharpness=0.78), n_s=64, n_u=20, name="gr_chev1")
    chev2 = _ribbon_from_centerline([(-34.0, -12.0), (-16.0, -28.0), (0.0, -50.0), (16.0, -28.0), (34.0, -12.0)], [3.8, 4.4, 4.8, 4.4, 3.8], prof_baroque_keel(z_foot=4.2, z_peak_fn=10.0, sharpness=0.80), n_s=56, n_u=18, name="gr_chev2")
    wing_rim_r = _ribbon_from_centerline([(22.0, 34.0), (54.0, 36.0), (69.0, 20.0), (66.0, -8.0)], [3.6, 4.2, 4.4, 3.6], prof_concave_fluted_band(z_foot=4.2, z_rim_in=9.2, z_rim_out=9.6, z_floor=7.2), n_s=48, n_u=18, name="gr_wr")

    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 13.0, 18.0, 9.2, 12.8, 5.2, 7.6, z_base=4.2, z_skirt=7.6, z_ridge=11.8, z_groove=9.0)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 5.0, 7.4, z_base=6.0, z_girdle=9.8, z_apex=13.4)
    riv_r = union_all([_pyramid_stud(x, y, 3.2, 4.8, 7.4, 9.6) for (x, y) in [(66.0, 20.0), (65.0, -4.0), (26.0, 32.0)]])

    body = clip_flat_back_mm(union_all([frame, chev1, chev2, mirror_x_union(wing_rim_r + riv_r), bez, gem]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=2.0, length=32.0, width=5.6, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=-16.0, dia=8.2, depth=2.1)
    body = apply_magnet_pocket(body, cx=0.0, cy=12.0, dia=6.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c027_h04_garen_riveted_steel_vambrace_plate() -> mf.Manifold:
    """Curved slender Demacian winged-elbow riveted steel vambrace splint (`68 x 168 mm`, curved `r_horiz=44`)."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 84.0], [-22.0, 66.0], [-36.0, 48.0], [-26.0, 22.0],
        [-24.0, -34.0], [-34.0, -64.0], [-16.0, -82.0], [0.0, -72.0],
        [16.0, -82.0], [34.0, -64.0], [24.0, -34.0], [26.0, 22.0],
        [36.0, 48.0], [22.0, 66.0],
    ], dtype=np.float64)), max_edge=2.4)
    plate = _beveled_poly(outer, z_thick=5.4, bevel=1.3, bot_bevel=0.35, center_peak_add=0.7, name="gr_vam_base")
    vent_r = _beveled_poly(_poly_rounded_rect(7.5, 42.0, 3.2, n_arc=5, cx=13.5, cy=-8.0), z_thick=14.0, bevel=0.3, z_base=-1.5, bot_bevel=0.0, name="gr_vent")
    plate = plate - mirror_x_union(vent_r)

    spine = _ribbon_from_centerline([(0.0, -68.0), (0.0, -10.0), (0.0, 40.0), (0.0, 80.0)], [3.6, 5.6, 6.0, 2.2], prof_baroque_keel(z_foot=3.6, z_peak_fn=10.8, sharpness=0.82), n_s=64, n_u=22, name="gr_vam_spine")
    wing_r = _ribbon_from_centerline([(4.0, 24.0), (18.0, 38.0), (32.0, 48.0), (20.0, 64.0)], [3.8, 5.2, 4.6, 2.0], prof_acanthus_blade(z_foot_L=3.6, z_foot_R=3.6, z_peak_fn=9.8, ridge_u=0.46), n_s=44, n_u=18, name="gr_vam_wr")
    cuff_bar = _ribbon_from_centerline([(-30.0, -60.0), (0.0, -52.0), (30.0, -60.0)], [3.8, 4.6, 3.8], prof_concave_fluted_band(z_foot=3.6, z_rim_in=9.0, z_rim_out=9.2, z_floor=7.0), n_s=48, n_u=18, name="gr_vam_cuff")
    rivs_r = union_all([_hex_bolt_boss(x, y, r_outer=2.9, z_base=4.2, z_top=8.8) for (x, y) in [(24.0, 46.0), (20.0, 18.0), (19.0, -36.0), (24.0, -64.0)]])
    ctr_stud = _faceted_emerald_gem(0.0, 18.0, 5.2, 8.6, z_base=4.6, z_girdle=8.6, z_table=12.0, name="gr_vam_gem")

    flat = clip_flat_back_mm(union_all([plate, spine, mirror_x_union(wing_r + rivs_r), cuff_bar, ctr_stud]))
    brs = [
        _make_clean_underside_bridge(0.0, 48.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(0.0, -48.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=44.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c027_p01_garen_tabard_pin() -> mf.Manifold:
    pts = _subdivide_polygon(_ensure_ccw(np.array([[0.0, 22.0], [-18.0, 14.0], [-16.0, -8.0], [0.0, -22.0], [16.0, -8.0], [18.0, 14.0]])), 2.0)
    b = _beveled_poly(pts, z_thick=5.2, bevel=1.1, name="gr_p01_b")
    sw = _chamfered_box(5.0, 32.0, 2.8, bevel=0.6, cx=0.0, cy=0.0, z0=4.6)
    cg = _chamfered_box(22.0, 4.4, 2.6, bevel=0.5, cx=0.0, cy=6.0, z0=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 3.4, 4.4, z_base=5.2, z_girdle=7.8, z_apex=9.6)
    body = clip_flat_back_mm(b + sw + cg + gem)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=22.0, width=5.2, depth=1.6)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c027_p02_garen_greave_buckle() -> mf.Manifold:
    pts = _poly_rounded_rect(44.0, 34.0, 5.0, n_arc=6)
    b = _beveled_poly(pts, z_thick=5.8, bevel=1.1, name="gr_p02_b")
    s1 = _beveled_slot_cutter(5.6, 22.0, -1.0, 8.0, flare=0.65, cx=-12.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.6, 22.0, -1.0, 8.0, flare=0.65, cx=12.0, cy=0.0)
    bar = _chamfered_box(6.8, 28.0, 2.6, bevel=0.6, cx=0.0, cy=0.0, z0=5.0)
    stud = _pyramid_stud(0.0, 0.0, 3.6, 5.4, 7.6, 9.4)
    return _ground_manifold(clip_flat_back_mm((b - (s1 + s2)) + bar + stud), center_xy=True)


def build_c027_p03_garen_cape_rivet() -> mf.Manifold:
    pts = _poly_emerald_oct(0.0, 0.0, 12.5, 12.5, cut=0.30)
    b = _beveled_poly(pts, z_thick=5.0, bevel=1.1, name="gr_p03_b")
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=5.4, r_out=9.6, z_foot=3.6, z_rim_in=6.8, z_rim_out=7.0, z_floor=5.4, n_seg=32, n_u=14, name="gr_p03_r")
    dome = make_domed_bead_mm(0.0, 0.0, 4.8, 4.8, z_base=3.8, z_foot=6.2, z_peak=8.6, n_ang=22, n_rad=7)
    body = clip_flat_back_mm(b + ring + dome)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


# ---------------------------------------------------------------------------
# C028: DARIUS — The Hand of Noxus (Noxus PC Game Canon)
# ---------------------------------------------------------------------------
def build_c028_h01_darius_spiked_war_shoulder_fang_crest() -> mf.Manifold:
    """Asymmetrical spiked dark-iron Noxian curved C-yoke war-shoulder fang crest (`180 x 154 mm`, asymmetric, 0 SI!)."""
    outer = np.array([
        [-74.0, 4.0], [-70.0, -34.0], [-40.0, -54.0], [10.0, -42.0],
        [46.0, -26.0], [64.0, 4.0], [50.0, 38.0], [8.0, 44.0],
        [-28.0, 26.0], [-14.0, -8.0], [-42.0, -16.0], [-56.0, 14.0],
    ], dtype=np.float64)
    base = _beveled_poly_safe(outer, z_thick=6.4, bevel=1.5, bot_bevel=0.4, name="da_sh_base")

    fang_main = _ribbon_from_centerline(
        [(16.0, 14.0), (46.0, 40.0), (78.0, 70.0), (104.0, 92.0)],
        [10.2, 8.8, 5.6, 1.4],
        prof_baroque_keel(z_foot=3.0, z_peak_fn=lambda s: 12.6 - 3.8 * s, sharpness=0.86),
        n_s=60, n_u=22, name="da_fang_main",
    )
    fang_mid = _ribbon_from_centerline(
        [(36.0, -10.0), (68.0, -2.0), (96.0, 12.0), (112.0, 22.0)],
        [8.4, 7.0, 4.4, 1.3],
        prof_baroque_keel(z_foot=2.8, z_peak_fn=lambda s: 11.4 - 3.2 * s, sharpness=0.84),
        n_s=52, n_u=20, name="da_fang_mid",
    )
    fang_top = _ribbon_from_centerline(
        [(-14.0, 24.0), (-2.0, 56.0), (16.0, 86.0), (30.0, 102.0)],
        [8.0, 6.4, 4.0, 1.3],
        prof_baroque_keel(z_foot=2.8, z_peak_fn=lambda s: 10.8 - 2.8 * s, sharpness=0.84),
        n_s=52, n_u=20, name="da_fang_top",
    )
    spine_rib = _ribbon_from_centerline([(-60.0, -24.0), (-28.0, -38.0), (16.0, -26.0), (50.0, 6.0)], [5.0, 6.0, 5.8, 4.4], prof_concave_fluted_band(z_foot=4.0, z_rim_in=10.0, z_rim_out=10.4, z_floor=7.8), n_s=60, n_u=20, name="da_spine")
    bolts = union_all([
        _hex_bolt_boss(x, y, r_outer=3.8, z_base=4.5, z_top=9.8)
        for (x, y) in [(-58.0, -18.0), (-36.0, -40.0), (4.0, -28.0), (38.0, -14.0), (44.0, 18.0), (10.0, 30.0)]
    ])

    flat = clip_flat_back_mm(union_all([base, fang_main, fang_mid, fang_top, spine_rib, bolts]))
    brs = [
        _make_clean_underside_bridge(-36.0, -32.0, tun_w=14.0, tun_h=3.0, length=10.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(32.0, 4.0, tun_w=14.0, tun_h=3.0, length=10.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=98.0, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def build_c028_h02_darius_trifarix_axehead_belt_buckle() -> mf.Manifold:
    """Double-bearded Noxian Trifarix war-axe belt buckle with deep hourglass waist & pierced cheeks (`160 x 112 mm`)."""
    outer = _ensure_ccw(np.array([
        [0.0, 12.0], [-20.0, 18.0], [-56.0, 54.0], [-80.0, 42.0],
        [-70.0, 0.0], [-80.0, -42.0], [-56.0, -56.0], [-20.0, -18.0],
        [0.0, -14.0], [20.0, -18.0], [56.0, -56.0], [80.0, -42.0],
        [70.0, 0.0], [80.0, 42.0], [56.0, 54.0], [20.0, 18.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.4, bevel=1.5, bot_bevel=0.4, name="da_axe_base")

    blade_r = _ribbon_from_centerline(
        [(54.0, 48.0), (72.0, 36.0), (63.0, 0.0), (72.0, -36.0), (54.0, -49.0)],
        [4.2, 5.4, 4.8, 5.4, 4.2],
        prof_acanthus_blade(z_foot_L=4.0, z_foot_R=3.6, z_peak_fn=10.8, ridge_u=0.35),
        n_s=64, n_u=22, name="da_blade_edge",
    )
    haft = _ribbon_from_centerline([(0.0, -14.0), (0.0, 0.0), (0.0, 14.0)], [7.0, 8.6, 7.0], prof_concave_fluted_band(z_foot=4.4, z_rim_in=10.4, z_rim_out=10.6, z_floor=8.2), n_s=36, n_u=20, name="da_haft")
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.2, z_base=6.4, z_girdle=10.6, z_apex=14.2)
    riv_r = union_all([_hex_bolt_boss(x, y, r_outer=3.4, z_base=4.8, z_top=9.8) for (x, y) in [(54.0, 32.0), (54.0, -32.0)]])

    slot_r = _beveled_slot_cutter(8.0, 38.0, -1.0, 11.0, flare=0.8, cx=46.0, cy=0.0)
    fuller_r = _beveled_poly(np.array([[22.0, 12.0], [36.0, 26.0], [36.0, -26.0], [22.0, -12.0]]), z_thick=14.0, bevel=0.35, z_base=-1.5, bot_bevel=0.0, name="da_ful")
    body = clip_flat_back_mm((base + mirror_x_union(blade_r + riv_r) + haft + ctr_gem) - mirror_x_union(slot_r + fuller_r))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=26.0, width=5.6, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground_manifold(body, center_xy=True)


def build_c028_h03_darius_triplefang_collar_clasp() -> mf.Manifold:
    """Noxian crimson-cape wide inverted-V triple-fang collar clasp (flat Z=0, `150 x 114 mm`)."""
    yoke_r = _ribbon_from_centerline(
        [(0.0, 44.0), (26.0, 34.0), (56.0, 38.0), (74.0, 52.0)],
        [9.0, 8.2, 7.6, 2.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=9.2, z_rim_out=9.6, z_floor=7.0),
        n_s=52, n_u=22, name="da_yk_r",
    )
    fang_ctr = _ribbon_from_centerline(
        [(0.0, 40.0), (0.0, 4.0), (0.0, -32.0), (0.0, -64.0)],
        [11.0, 8.8, 5.6, 1.4],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s: 10.8 - 3.4 * s, sharpness=0.85),
        n_s=56, n_u=22, name="da_fang_c",
    )
    fang_side_r = _ribbon_from_centerline(
        [(50.0, 34.0), (62.0, 2.0), (54.0, -26.0), (36.0, -48.0)],
        [8.4, 7.4, 4.8, 1.3],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s: 10.0 - 3.0 * s, sharpness=0.84),
        n_s=52, n_u=20, name="da_fang_sr",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 36.0, 14.0, 16.0, 9.8, 11.4, 5.6, 6.8, z_base=3.0, z_skirt=7.6, z_ridge=11.8, z_groove=9.0)
    gem = make_faceted_diamond_gem_mm(0.0, 36.0, 5.4, 6.6, z_base=5.8, z_girdle=9.8, z_apex=13.4)
    studs_r = union_all([_pyramid_stud(x, y, 3.8, 4.4, 7.6, 10.2) for (x, y) in [(30.0, 34.0), (54.0, 36.0)]])

    body = clip_flat_back_mm(union_all([mirror_x_union(yoke_r + fang_side_r + studs_r), fang_ctr, bez, gem]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=36.0, length=32.0, width=5.6, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=14.0, dia=8.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=-52.0, cy=34.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    body = apply_recessed_stitch_tunnel(body, cx=52.0, cy=34.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c028_h04_darius_notched_brutalist_elbow_guard() -> mf.Manifold:
    """Curved Noxian open-skeletal horned-beak brutalist elbow guard (`126 x 156 mm`, curved `r_horiz=54, r_vert=72`)."""
    # Dramatic skeletal X-winged elbow spur: tall central spiked elbow beak + 4 open-framed angular talon flanges!
    beak = _ribbon_from_centerline([(0.0, -76.0), (0.0, -18.0), (0.0, 18.0), (0.0, 78.0)], [2.2, 10.2, 10.6, 2.0], prof_baroque_keel(z_foot=2.4, z_peak_fn=lambda s: 10.8 + 3.6 * math.sin(s * math.pi), sharpness=0.86), n_s=64, n_u=22, name="da_elb_beak")
    # Sweeping open upper & lower diagonal spiked Noxian wing-frames (leaving 4 huge open negative-space cutouts!)
    wing_up_r = _ribbon_from_centerline([(6.0, 10.0), (32.0, 32.0), (62.0, 56.0), (46.0, 14.0), (10.0, -4.0)], [4.8, 6.2, 5.2, 5.4, 4.4], prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.4), n_s=68, n_u=20, name="da_elb_wu")
    wing_dn_r = _ribbon_from_centerline([(6.0, -12.0), (30.0, -28.0), (54.0, -54.0), (26.0, -68.0), (4.0, -48.0)], [4.4, 5.6, 4.6, 4.8, 3.8], prof_baroque_keel(z_foot=2.2, z_peak_fn=9.6, sharpness=0.80), n_s=64, n_u=20, name="da_elb_wd")
    ctr_boss = _beveled_poly(_poly_emerald_oct(0.0, 0.0, 18.0, 26.0, cut=0.30), z_thick=7.6, bevel=1.5, bot_bevel=0.4, center_peak_add=2.2, name="da_elb_boss")
    bolts_r = union_all([_hex_bolt_boss(x, y, r_outer=3.4, z_base=4.2, z_top=10.2) for (x, y) in [(54.0, 44.0), (44.0, 16.0), (44.0, -46.0)]])

    flat = clip_flat_back_mm(union_all([beak, ctr_boss, mirror_x_union(wing_up_r + wing_dn_r + bolts_r)]))
    brs = [
        _make_clean_underside_bridge(0.0, 34.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(0.0, -34.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=54.0, r_vert=72.0, bridges=None, max_edge_mm=2.0)


def build_c028_p01_darius_spiked_stud() -> mf.Manifold:
    b = _beveled_poly(_poly_emerald_oct(0.0, 0.0, 12.0, 12.0, cut=0.22), z_thick=4.8, bevel=1.0, name="da_p01_b")
    spk = _pyramid_stud(0.0, 0.0, 8.2, 3.8, 6.4, 13.8, n_sides=4, rot_deg=0.0)
    body = clip_flat_back_mm(b + spk)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c028_p02_darius_cape_chain_link() -> mf.Manifold:
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=15.0, r_out=23.5, z_foot=1.8, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.2, n_seg=56, n_u=18, ry_scale=0.62, name="da_p02_r")
    stud_r = _pyramid_stud(19.2, 0.0, 3.2, 4.0, 6.8, 9.2)
    return _ground_manifold(clip_flat_back_mm(ring + mirror_x_union(stud_r)), center_xy=True)


def build_c028_p03_darius_greave_fang_clip() -> mf.Manifold:
    pts = np.array([[0.0, 24.0], [-18.0, 16.0], [-14.0, -24.0], [-4.0, -8.0], [4.0, -8.0], [14.0, -24.0], [18.0, 16.0]])
    b = _beveled_poly_safe(pts, z_thick=5.6, bevel=1.1, bot_bevel=0.25, name="da_p03_b")
    r1 = _ribbon_from_centerline([(11.0, 14.0), (10.0, -18.0)], [3.0, 1.4], prof_baroque_keel(z_foot=4.2, z_peak_fn=8.6, sharpness=0.8), n_s=24, n_u=14, name="da_p03_r")
    body = clip_flat_back_mm(b + mirror_x_union(r1))
    body = apply_click_in_clip_slot(body, cx=0.0, cy=8.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(body, center_xy=True)


# ---------------------------------------------------------------------------
# C029: IRELIA — The Blade Dancer (Ionia PC Game Canon)
# ---------------------------------------------------------------------------
def build_c029_h01_irelia_6leaf_lotusblade_haircrown() -> mf.Manifold:
    """Curved Ionian 6-leaf floating lotus-blade crown/hairpiece crest (`162 x 92 mm`, curved `r_horiz=84`)."""
    # Graceful sweeping curved temple brow headband
    band_c = [(x, -16.0 + 14.0 * math.cos(x / 52.0)) for x in np.linspace(-74.0, 74.0, 17)]
    band = _ribbon_from_centerline(band_c, [4.6 + 1.8 * math.cos(x / 48.0) for x in np.linspace(-74.0, 74.0, 17)], prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.2), n_s=72, n_u=22, name="ir_crown_band")

    # 6 sweeping sculpted lotus-blade petals (3 mirror-symmetric pairs fanning radially like Irelia's crest!)
    blade_in_r = _ribbon_from_centerline(
        [(5.0, -4.0), (14.0, 20.0), (22.0, 50.0), (18.0, 72.0)],
        [4.6, 7.6, 6.2, 1.2],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=10.0, ridge_u=0.46),
        n_s=52, n_u=22, name="ir_bl_in",
    )
    blade_mid_r = _ribbon_from_centerline(
        [(18.0, -6.0), (40.0, 14.0), (58.0, 38.0), (66.0, 56.0)],
        [4.4, 7.4, 5.8, 1.2],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=9.6, ridge_u=0.45),
        n_s=52, n_u=22, name="ir_bl_mid",
    )
    blade_out_r = _ribbon_from_centerline(
        [(36.0, -10.0), (60.0, -2.0), (76.0, 12.0), (82.0, 26.0)],
        [4.0, 6.0, 4.6, 1.2],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.8, ridge_u=0.45),
        n_s=44, n_u=20, name="ir_bl_out",
    )
    # Central forehead lotus-diamond Placidium jewel + golden beaded trim
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 10.8, 16.5, 7.4, 11.8, 4.4, 7.0, z_base=2.4, z_skirt=6.6, z_ridge=11.0, z_groove=8.2)
    gem = _faceted_marquise_gem(0.0, 2.0, 4.2, 7.2, z_base=5.0, z_girdle=9.0, z_apex=12.8, name="ir_cr_gem")
    beads_r = union_all([make_domed_bead_mm(x, y, 2.4, 2.4, z_base=3.0, z_foot=6.2, z_peak=8.6, n_ang=18, n_rad=6) for (x, y) in [(26.0, -2.0), (46.0, -6.0), (64.0, -12.0)]])

    flat = clip_flat_back_mm(union_all([band, mirror_x_union(blade_in_r + blade_mid_r + blade_out_r + beads_r), bez, gem]))
    brs = [
        _make_clean_underside_bridge(-48.0, -8.0, tun_w=10.4, tun_h=2.5, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(0.0, 0.0, tun_w=10.4, tun_h=2.5, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(48.0, -8.0, tun_w=10.4, tun_h=2.5, length=8.8, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=84.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c029_h02_irelia_placidium_lotus_bodice_brooch() -> mf.Manifold:
    """Tall slender Placidium diamond-lotus pierced bodice brooch (flat Z=0, `86 x 128 mm`)."""
    # Sharp tall Ionian diamond-kite pierced frame (narrower waist, tall spear tips top & bottom!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 64.0], [-20.0, 28.0], [-36.0, 0.0], [-20.0, -28.0],
        [0.0, -64.0], [20.0, -28.0], [36.0, 0.0], [20.0, 28.0],
    ], dtype=np.float64)), max_edge=2.4)
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.3, bot_bevel=0.35, name="ir_bod_base")
    # Pierced upper & lower teardrop lotus windows (openwork silhouette!)
    win_t = _beveled_poly(np.array([[0.0, 44.0], [-9.0, 24.0], [0.0, 16.0], [9.0, 24.0]]), z_thick=12.0, bevel=0.4, z_base=-1.5, bot_bevel=0.0, name="ir_wt")
    win_b = win_t.mirror([0.0, 1.0, 0.0])
    frame = base - (win_t + win_b)

    # 4 sweeping gilded Ionian lotus-petal wings curving gracefully off the brooch flanks
    petal_up_r = _ribbon_from_centerline(
        [(14.0, 6.0), (30.0, 16.0), (42.0, 32.0), (36.0, 46.0)],
        [4.2, 6.0, 5.0, 1.4],
        prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=9.6, ridge_u=0.46),
        n_s=44, n_u=20, name="ir_pu",
    )
    petal_dn_r = _ribbon_from_centerline(
        [(14.0, -6.0), (30.0, -16.0), (42.0, -30.0), (34.0, -44.0)],
        [4.0, 5.4, 4.4, 1.3],
        prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=9.2, ridge_u=0.46),
        n_s=44, n_u=20, name="ir_pd",
    )
    # Central Placidium crimson marquise centerpiece + top/bottom spear keels
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 22.0, 10.6, 15.8, 6.0, 9.2, z_base=3.0, z_skirt=7.2, z_ridge=11.6, z_groove=8.8)
    gem = _faceted_marquise_gem(0.0, 0.0, 5.8, 9.6, z_base=5.4, z_girdle=9.6, z_apex=13.6, name="ir_bod_gem")
    sp_t = _ribbon_from_centerline([(0.0, 44.0), (0.0, 62.0)], [3.6, 1.4], prof_baroque_keel(z_foot=3.2, z_peak_fn=9.0, sharpness=0.8), n_s=24, n_u=16, name="ir_spt")

    body = clip_flat_back_mm(union_all([frame, mirror_x_union(petal_up_r + petal_dn_r), bez, gem, sp_t, sp_t.mirror([0.0, 1.0, 0.0])]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.7)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=-16.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    body = apply_recessed_stitch_tunnel(body, cx=16.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c029_h03_irelia_twinblade_forearm_ornament() -> mf.Manifold:
    """Curved open-center twin-blade Ionian forearm ornament (`76 x 142 mm`, curved `r_horiz=42`)."""
    # Two dramatic mirrored curving blades framing an elongated pierced openwork diamond eye!
    blade_r = _ribbon_from_centerline(
        [(2.0, 70.0), (22.0, 44.0), (34.0, 8.0), (32.0, -28.0), (18.0, -54.0), (2.0, -68.0)],
        [2.2, 8.0, 9.4, 8.8, 6.8, 2.0],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=9.8, ridge_u=0.40),
        n_s=68, n_u=22, name="ir_fa_blade",
    )
    # Inner filigree scroll spine + upper/lower joining collar bars (leaving 2 generous open diamond windows!)
    collar_top = _ribbon_from_centerline([(-24.0, 38.0), (0.0, 46.0), (24.0, 38.0)], [4.4, 5.6, 4.4], prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.2), n_s=44, n_u=18, name="ir_fa_ct")
    collar_bot = _ribbon_from_centerline([(-22.0, -40.0), (0.0, -48.0), (22.0, -40.0)], [4.4, 5.6, 4.4], prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.2), n_s=44, n_u=18, name="ir_fa_cb")
    mid_bridge = _ribbon_from_centerline([(-32.0, 0.0), (0.0, 2.0), (32.0, 0.0)], [4.6, 6.6, 4.6], prof_baroque_keel(z_foot=2.4, z_peak_fn=9.2, sharpness=0.72), n_s=44, n_u=18, name="ir_fa_mb")
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 1.0, 10.5, 14.5, 7.2, 10.2, 4.2, 6.0, z_base=2.4, z_skirt=6.6, z_ridge=10.8, z_groove=8.0)
    ctr_gem = _faceted_marquise_gem(0.0, 1.0, 4.0, 6.2, z_base=5.0, z_girdle=8.8, z_apex=12.4, name="ir_fa_gem")

    flat = clip_flat_back_mm(union_all([mirror_x_union(blade_r), collar_top, collar_bot, mid_bridge, ctr_bez, ctr_gem]))
    # Bridges strictly under the solid upper/lower collar bars (zero interference with open windows!)
    brs = [
        _make_clean_underside_bridge(0.0, 44.0, tun_w=12.0, tun_h=2.6, length=8.8, axis="x", base_embed=1.3),
        _make_clean_underside_bridge(0.0, -46.0, tun_w=12.0, tun_h=2.6, length=8.8, axis="x", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=42.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c029_h04_irelia_sculpted_tassel_obi_clasp() -> mf.Manifold:
    """Ornate Ionian wide lotus-wing obi knot-bar with 3 slender hanging tassel-blade drops (`156 x 122 mm`)."""
    bar_r = _ribbon_from_centerline(
        [(0.0, 34.0), (26.0, 38.0), (56.0, 44.0), (76.0, 56.0)],
        [9.0, 8.2, 7.2, 2.2],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=9.2, z_rim_out=9.6, z_floor=7.0),
        n_s=56, n_u=22, name="ir_obi_br",
    )
    bar_low_r = _ribbon_from_centerline(
        [(0.0, 20.0), (30.0, 22.0), (54.0, 28.0), (66.0, 36.0)],
        [5.2, 4.6, 4.2, 2.0],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.4, sharpness=0.70),
        n_s=44, n_u=18, name="ir_obi_bl",
    )

    def _tassel_drop(cx: float, y_top: float, y_bot: float, w_bell: float) -> mf.Manifold:
        stem = _ribbon_from_centerline([(cx, y_top + 8.0), (cx, y_top - 10.0)], [3.0, 3.4], prof_baroque_keel(z_foot=2.0, z_peak_fn=8.0, sharpness=0.68), n_s=22, n_u=14, name="ir_ts_s")
        bell = _beveled_poly(np.array([[cx, y_top - 6.0], [cx - w_bell, y_top - 18.0], [cx - 0.62 * w_bell, y_top - 24.0], [cx + 0.62 * w_bell, y_top - 24.0], [cx + w_bell, y_top - 18.0]]), z_thick=6.2, bevel=1.1, z_base=0.0, name="ir_ts_bell")
        plume = _ribbon_from_centerline([(cx, y_top - 20.0), (cx, 0.5 * (y_top - 20.0 + y_bot)), (cx, y_bot)], [w_bell * 0.64, w_bell * 0.72, 1.5], prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=8.8, ridge_u=0.5), n_s=40, n_u=18, name="ir_ts_pl")
        bead = make_domed_bead_mm(cx, y_top - 11.0, 3.8, 3.8, z_base=3.0, z_foot=6.4, z_peak=9.6, n_ang=20, n_rad=7)
        return union_all([stem, bell, plume, bead])

    t_mid = _tassel_drop(0.0, 20.0, -64.0, 8.8)
    t_side = _tassel_drop(46.0, 26.0, -44.0, 7.6)
    ctr_gem = _faceted_emerald_gem(0.0, 30.0, 7.6, 5.8, z_base=4.2, z_girdle=8.8, z_table=12.4, name="ir_obi_gem")

    body = clip_flat_back_mm(union_all([mirror_x_union(bar_r + bar_low_r + t_side), t_mid, ctr_gem]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=32.0, length=34.0, width=5.6, depth=1.8)
    body = apply_magnet_pocket(body, cx=-22.0, cy=34.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=22.0, cy=34.0, dia=8.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c029_p01_irelia_blade_hairpin() -> mf.Manifold:
    blade = _ribbon_from_centerline([(0.0, -34.0), (0.0, -6.0), (0.0, 20.0), (0.0, 34.0)], [2.4, 9.6, 6.8, 1.2], prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=7.6, ridge_u=0.50), n_s=44, n_u=18, name="ir_p01")
    gem = _faceted_marquise_gem(0.0, -8.0, 3.4, 6.0, z_base=3.6, z_girdle=6.8, z_apex=9.2, name="ir_p01_g")
    body = clip_flat_back_mm(blade + gem)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-4.0, length=24.0, width=5.6, depth=1.85, angle_deg=90.0)
    return _ground_manifold(body, center_xy=True)


def build_c029_p02_irelia_lotus_stud() -> mf.Manifold:
    star = make_radial_star_mm(0.0, 0.0, n_points=4, r_outer_even=14.5, r_outer_odd=14.5, r_valley=7.0, z_base=0.0, z_skirt=4.6, z_valley=5.8, z_apex=9.2, name="ir_p02_s")
    gem = make_domed_bead_mm(0.0, 0.0, 4.4, 4.4, z_base=4.2, z_foot=7.0, z_peak=9.8, n_ang=20, n_rad=7)
    body = clip_flat_back_mm(star + gem)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c029_p03_irelia_tassel_cap() -> mf.Manifold:
    bell = _beveled_poly(np.array([[0.0, 12.0], [-11.0, -14.0], [-4.0, -18.0], [4.0, -18.0], [11.0, -14.0]]), z_thick=6.2, bevel=1.3, center_peak_add=1.2, name="ir_p03_b")
    eye = make_jump_ring_eyelet(0.0, 14.0, outer_r=5.4, hole_r=2.4, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=36)
    rib = _ribbon_from_centerline([(-8.0, -12.0), (0.0, -9.0), (8.0, -12.0)], [2.2, 2.6, 2.2], prof_baroque_keel(z_foot=4.2, z_peak_fn=8.2, sharpness=0.7), n_s=24, n_u=14, name="ir_p03_r")
    return _ground_manifold(clip_flat_back_mm(bell + eye + rib), center_xy=True)


# ---------------------------------------------------------------------------
# C030: RIVEN — The Exile (Noxus / Ionia PC Game Canon)
# ---------------------------------------------------------------------------
def build_c030_h01_riven_chippedstone_single_pauldron() -> mf.Manifold:
    """Asymmetrical shattered L-winged chipped-stone exiled single pauldron (`182 x 136 mm`, asymmetric, 0 SI!)."""
    # Built-in battle-chipped notch right in the clean BREP slab + smooth lower stone fauld (0.00 mm² SI!)
    slab_top = _beveled_poly_safe(np.array([
        [-84.0, 24.0], [-62.0, 62.0], [-8.0, 68.0], [56.0, 56.0],
        [84.0, 28.0], [68.0, 18.0], [90.0, 8.0], [74.0, -14.0],
        [22.0, 14.0], [-44.0, 8.0],
    ], dtype=np.float64), z_thick=7.4, bevel=1.6, bot_bevel=0.4, name="rv_s1")
    slab_low = _beveled_poly_safe(np.array([
        [-48.0, -16.0], [-28.0, -68.0], [16.0, -54.0], [42.0, -18.0],
    ], dtype=np.float64), z_thick=5.8, bevel=1.4, bot_bevel=0.35, name="rv_s3")
    slabs = slab_top + slab_low

    strap1 = _ribbon_from_centerline([(-36.0, 58.0), (-26.0, 14.0), (-20.0, -50.0)], [5.2, 5.8, 4.8], prof_concave_fluted_band(z_foot=2.4, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.4), n_s=60, n_u=20, name="rv_st1")
    strap2 = _ribbon_from_centerline([(28.0, 54.0), (22.0, 10.0), (14.0, -44.0)], [5.2, 5.8, 4.8], prof_concave_fluted_band(z_foot=2.4, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.4), n_s=60, n_u=20, name="rv_st2")
    rune_a = _ribbon_from_centerline([(-12.0, 48.0), (8.0, 34.0), (-6.0, 18.0)], [2.8, 3.4, 2.4], prof_baroque_keel(z_foot=6.2, z_peak_fn=11.8, sharpness=0.82), n_s=40, n_u=16, name="rv_rune_a") + \
             _ribbon_from_centerline([(-4.0, 34.0), (14.0, 36.0)], [2.6, 2.0], prof_baroque_keel(z_foot=6.2, z_peak_fn=11.4, sharpness=0.82), n_s=24, n_u=16, name="rv_rune_b")
    rivets = union_all([_hex_bolt_boss(x, y, r_outer=3.6, z_base=5.4, z_top=11.4) for (x, y) in [(-32.0, 46.0), (26.0, 44.0), (-22.0, -34.0), (16.0, -30.0), (-64.0, 28.0)]])

    flat = clip_flat_back_mm(union_all([slabs, strap1, strap2, rune_a, rivets]))
    brs = [
        _make_clean_underside_bridge(-30.0, 26.0, tun_w=16.0, tun_h=3.2, length=10.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(34.0, 26.0, tun_w=16.0, tun_h=3.2, length=10.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=122.0, bridges=None, max_edge_mm=2.2)


def build_c030_h02_riven_brokenrune_pommel_belt_clasp() -> mf.Manifold:
    """Asymmetric open-ring shattered-rune sword-pommel belt clasp (flat Z=0, `104 x 138 mm`, pierced hollow core!)."""
    outer_arc = _sculpted_crescent_arc(0.0, 18.0, radius=42.0, deg_start=58.0, deg_end=372.0, hw_max=11.0, hw_tip=6.4, z_foot=2.4, z_peak=10.6, n_ctrl=19, n_s=84, n_u=24, name="rv_open_ring")
    bolt_bar = _ribbon_from_centerline([(-38.0, 10.0), (-12.0, 26.0), (6.0, 10.0), (38.0, 24.0)], [5.4, 6.8, 6.8, 5.2], prof_baroque_keel(z_foot=2.4, z_peak_fn=10.6, sharpness=0.84), n_s=52, n_u=20, name="rv_lbolt")
    jade_gem = _faceted_emerald_gem(-2.0, 18.0, 10.0, 12.0, z_base=3.0, z_girdle=9.6, z_table=13.8, rot_deg=18.0, name="rv_jade_g")

    tang = _beveled_poly(np.array([[-16.0, -20.0], [-20.0, -46.0], [0.0, -70.0], [20.0, -46.0], [16.0, -20.0]]), z_thick=6.2, bevel=1.3, bot_bevel=0.35, name="rv_tang")
    tang_rib = _ribbon_from_centerline([(0.0, -18.0), (0.0, -64.0)], [5.0, 1.8], prof_baroque_keel(z_foot=4.4, z_peak_fn=10.4, sharpness=0.82), n_s=36, n_u=16, name="rv_t_rib")
    bolts = union_all([_hex_bolt_boss(x, y, r_outer=3.2, z_base=3.6, z_top=9.6) for (x, y) in [(-40.0, 18.0), (0.0, -24.0), (-26.0, 50.0)]])

    body = clip_flat_back_mm(union_all([outer_arc, bolt_bar, jade_gem, tang, tang_rib, bolts]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-34.0, length=24.0, width=5.6, depth=1.8, angle_deg=90.0)
    body = apply_magnet_pocket(body, cx=-2.0, cy=18.0, dia=8.2, depth=2.1)
    body = apply_magnet_pocket(body, cx=0.0, cy=-36.0, dia=8.2, depth=2.1)
    return _ground_manifold(body, center_xy=True)


def build_c030_h03_riven_strapped_cross_buckle() -> mf.Manifold:
    """Heavy diagonal X-shaped exile harness cross-buckle (flat Z=0, `126 x 122 mm`)."""
    # Bold X-shaped diagonal harness frame with 4 angled strapped arms + deep V-cutouts between arms!
    arm_a = _beveled_poly(_poly_rounded_rect(144.0, 34.0, 6.0, n_arc=6), z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="rv_xa").rotate([0.0, 0.0, 42.0])
    arm_b = _beveled_poly(_poly_rounded_rect(144.0, 34.0, 6.0, n_arc=6), z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="rv_xb").rotate([0.0, 0.0, -42.0])
    # 4 beveled 24mm webbing slots (one near the tip of each X arm!)
    slots = []
    for deg in (42.0, -42.0):
        for dist in (-50.0, 50.0):
            slots.append(_beveled_slot_cutter(7.0, 22.0, -1.0, 10.0, flare=0.75, cx=dist, cy=0.0).rotate([0.0, 0.0, deg]))
    cross = (arm_a + arm_b) - union_all(slots)

    # Proud fluted chamfered central shield hub + fluted ring + raised diagonal cross-bars + corner hex bolts
    hub = _beveled_poly(_poly_emerald_oct(0.0, 0.0, 24.0, 24.0, cut=0.26), z_thick=4.6, bevel=1.2, z_base=4.2, name="rv_xhub")
    hub_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=14.0, r_out=21.0, z_foot=4.8, z_rim_in=10.2, z_rim_out=10.6, z_floor=8.2, n_seg=56, n_u=20, name="rv_xring")
    rib_a = _ribbon_from_centerline([(-34.0, -30.0), (0.0, 0.0), (34.0, 30.0)], [3.6, 4.4, 3.6], prof_baroque_keel(z_foot=4.8, z_peak_fn=10.6, sharpness=0.75), n_s=44, n_u=18, name="rv_xra")
    rib_b = rib_a.mirror([1.0, 0.0, 0.0])
    ctr_gem = _faceted_emerald_gem(0.0, 0.0, 8.6, 8.6, z_base=6.4, z_girdle=10.2, z_table=13.4, rot_deg=45.0, name="rv_xgem")
    bolts = union_all([_hex_bolt_boss(x, y, r_outer=3.2, z_base=4.6, z_top=9.2) for x in (-14.0, 14.0) for y in (-14.0, 14.0)])

    body = clip_flat_back_mm(union_all([cross, hub, hub_ring, rib_a, rib_b, ctr_gem, bolts]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.7)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c030_h04_riven_notched_forearm_brace() -> mf.Manifold:
    """Asymmetrical open-window exile skeletal forearm brace with thumb-guard hook (`106 x 146 mm`, asymmetric!)."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-6.0, 76.0], [-36.0, 58.0], [-34.0, 16.0], [-68.0, -10.0],
        [-62.0, -38.0], [-28.0, -40.0], [-24.0, -76.0], [18.0, -66.0],
        [34.0, -28.0], [28.0, 14.0], [44.0, 46.0], [20.0, 72.0],
    ], dtype=np.float64)), max_edge=2.4)
    plate = _beveled_poly(outer, z_thick=5.6, bevel=1.3, bot_bevel=0.35, name="rv_fa_base")
    win1 = _beveled_poly(_poly_rounded_rect(32.0, 26.0, 4.0, n_arc=5, cx=2.0, cy=30.0), z_thick=14.0, bevel=0.35, z_base=-1.5, bot_bevel=0.0, name="rv_fw1")
    win2 = _beveled_poly(_poly_rounded_rect(30.0, 26.0, 4.0, n_arc=5, cx=-2.0, cy=-34.0), z_thick=14.0, bevel=0.35, z_base=-1.5, bot_bevel=0.0, name="rv_fw2")
    plate = plate - (win1 + win2)

    band1 = _ribbon_from_centerline([(-32.0, 48.0), (4.0, 56.0), (36.0, 42.0)], [4.6, 5.2, 4.4], prof_concave_fluted_band(z_foot=3.6, z_rim_in=9.4, z_rim_out=9.8, z_floor=7.4), n_s=48, n_u=20, name="rv_fb1")
    band_mid = _ribbon_from_centerline([(-52.0, -22.0), (-14.0, -4.0), (26.0, -2.0)], [5.2, 6.2, 4.8], prof_concave_fluted_band(z_foot=3.6, z_rim_in=9.8, z_rim_out=10.2, z_floor=7.6), n_s=52, n_u=20, name="rv_fbm")
    spine_l = _ribbon_from_centerline([(-28.0, 52.0), (-26.0, 4.0), (-20.0, -64.0)], [4.8, 5.4, 4.0], prof_baroque_keel(z_foot=3.8, z_peak_fn=10.4, sharpness=0.80), n_s=56, n_u=20, name="rv_fsp")
    bolts = union_all([_hex_bolt_boss(x, y, r_outer=3.2, z_base=4.6, z_top=9.6) for (x, y) in [(-28.0, 48.0), (28.0, 42.0), (-44.0, -22.0), (22.0, -4.0), (-18.0, -56.0)]])

    flat = clip_flat_back_mm(union_all([plate, band1, band_mid, spine_l, bolts]))
    brs = [
        _make_clean_underside_bridge(0.0, 52.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(-6.0, -4.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=44.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c030_p01_riven_runic_toggle() -> mf.Manifold:
    b = _beveled_poly(_poly_emerald_oct(0.0, 0.0, 17.5, 11.5, cut=0.32), z_thick=5.6, bevel=1.2, name="rv_p01_b")
    rune = _ribbon_from_centerline([(-7.0, 4.0), (0.0, -4.0), (7.0, 4.0)], [1.8, 2.2, 1.8], prof_baroque_keel(z_foot=4.4, z_peak_fn=8.2, sharpness=0.8), n_s=24, n_u=14, name="rv_p01_r")
    h1 = mf.Manifold.cylinder(12.0, 1.85, 1.85, circular_segments=20).translate([-10.5, 0.0, -1.0])
    h2 = mf.Manifold.cylinder(12.0, 1.85, 1.85, circular_segments=20).translate([10.5, 0.0, -1.0])
    body = clip_flat_back_mm((b + rune) - (h1 + h2))
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c030_p02_riven_strap_keeper() -> mf.Manifold:
    b = _beveled_poly(_poly_rounded_rect(38.0, 24.0, 4.0, n_arc=5), z_thick=7.6, bevel=1.2, name="rv_p02_b")
    tun = _chamfered_box(26.5, 30.0, 4.2, bevel=0.35, cx=0.0, cy=0.0, z0=-0.5)
    rib = _chamfered_box(28.0, 5.0, 2.2, bevel=0.45, cx=0.0, cy=0.0, z0=6.8)
    bolts = mirror_x_union(_hex_bolt_boss(13.0, 0.0, r_outer=2.6, z_base=6.0, z_top=9.6))
    return _ground_manifold(clip_flat_back_mm((b - tun) + rib + bolts), center_xy=True)


def build_c030_p03_riven_boot_clasp() -> mf.Manifold:
    pts = _subdivide_polygon(_ensure_ccw(np.array([[-24.0, 16.0], [-20.0, -18.0], [4.0, -16.0], [24.0, -10.0], [22.0, 14.0], [-4.0, 19.0]])), 2.0)
    b = _beveled_poly(pts, z_thick=5.8, bevel=1.2, name="rv_p03_b")
    bar = _ribbon_from_centerline([(-16.0, 0.0), (16.0, 2.0)], [3.6, 3.0], prof_baroque_keel(z_foot=4.4, z_peak_fn=8.8, sharpness=0.75), n_s=28, n_u=14, name="rv_p03_r")
    bolts = union_all([_hex_bolt_boss(x, y, r_outer=2.8, z_base=4.6, z_top=8.8) for (x, y) in [(-14.0, 8.0), (12.0, -4.0)]])
    body = clip_flat_back_mm(b + bar + bolts)
    body = apply_click_in_clip_slot(body, cx=0.0, cy=0.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(body, center_xy=True)


# ---------------------------------------------------------------------------
# C031: SAMIRA — The Desert Rose (Noxus / Shurima PC Game Canon)
# ---------------------------------------------------------------------------
def build_c031_h01_samira_studded_eyepatch(with_rig: bool = True) -> mf.Manifold:
    """
    Samira Mannequin-Contoured Unilateral Studded Leather-and-Brass Curved Eyepatch (`86 x 40 mm`).
    Canonical RIGHT-eye eyepatch fitted to `Adult_Cosplay_Head_Mannequin_mm.stl` (`X_m = -32.0 mm, Z_m = 84.0 mm`):
      - Sleek narrow angled mercenary-almond orbital shield (`86 x 40 mm` swept temple strap-lug wing on -X/+Y,
        contoured nasal sweep on +X <= +28 mm -> 36 mm clear of uncovered left eye!), raised
        stitched perimeter welt, diagonal brass-trimmed straps, 5 proud pyramid studs & diamond boss!
      - Smooth carved interior eyelid/cornea air-vault (`2.2 mm` dome over orbital center) ->
        guaranteed `0.00 mm²` eye intrusion on BOTH eyes + positive cornea breathing clearance!
      - Clean (`H01b`): watertight solid `genus = 0`.
      - Rigged (`H01a`): EXACTLY 2 hidden underside 8.4mm elastic bridges strictly inside thick outer rim
        -> exact **`+2` genus lock (`genus = 2`)** & **`0.0000 mm` front poke**!
    """
    # Sleek canon-accurate narrow angled mercenary orbital shield with swept right-temple strap wing!
    outer_coarse = _ensure_ccw(np.array([
        [28.0, 4.0], [18.0, 14.0], [-2.0, 18.5], [-28.0, 20.5],
        [-52.0, 18.0], [-58.0, 10.0], [-48.0, -2.0], [-28.0, -14.5],
        [-6.0, -19.5], [14.0, -15.5], [27.0, -6.0],
    ], dtype=np.float64))
    outer = _subdivide_polygon(outer_coarse, max_edge=2.4)

    shell = _beveled_poly(outer, z_thick=6.6, bevel=1.35, bot_bevel=0.35, center_peak_add=2.4, name="sm_patch_shell")
    welt = _make_fluted_poly_welt(_offset_polygon_inward(outer_coarse, 1.0), ring_w=3.8, z_foot=3.8, z_rim_in=8.6, z_rim_out=8.8, z_floor=6.8, n_u=20, max_edge=2.2, name="sm_patch_welt")

    strap_main = _ribbon_from_centerline([(-50.0, 12.0), (-12.0, 2.0), (20.0, -6.0)], [3.0, 3.4, 2.8], prof_baroque_keel(z_foot=5.4, z_peak_fn=9.6, sharpness=0.68), n_s=44, n_u=16, name="sm_st1")
    strap_cross = _ribbon_from_centerline([(-24.0, -11.0), (-6.0, 0.0), (12.0, 10.0)], [2.4, 2.8, 2.4], prof_baroque_keel(z_foot=5.4, z_peak_fn=9.2, sharpness=0.68), n_s=36, n_u=16, name="sm_st2")
    straps = strap_main + strap_cross

    ctr_bez = make_beveled_diamond_bezel_mm(-6.0, 0.0, 10.0, 10.0, 7.0, 7.0, 4.0, 4.0, z_base=5.2, z_skirt=8.2, z_ridge=11.4, z_groove=9.2)
    ctr_gem = make_faceted_diamond_gem_mm(-6.0, 0.0, 3.8, 3.8, z_base=7.2, z_girdle=10.2, z_apex=12.8)
    studs = union_all([
        _pyramid_stud(x, y, r=2.8, z_base=4.8, z_shoulder=8.2, z_tip=10.8, n_sides=4, rot_deg=45.0)
        for (x, y) in [(-48.0, 12.0), (-28.0, 13.5), (-22.0, -9.5), (14.0, 7.0), (14.0, -7.0)]
    ])

    comfort_vault = make_domed_bead_mm(-4.0, 0.0, 14.0, 9.5, z_base=-2.0, z_foot=0.4, z_peak=2.2, n_ang=32, n_rad=9)
    flat = clip_flat_back_mm((shell + welt + straps + ctr_bez + ctr_gem + studs) - comfort_vault)

    if with_rig:
        brs = [
            _make_clean_underside_bridge(-42.0, 10.0, tun_w=8.4, tun_h=2.4, length=8.0, axis="y", base_embed=1.3),
            _make_clean_underside_bridge(16.0, -1.0, tun_w=8.4, tun_h=2.4, length=8.0, axis="y", base_embed=1.3),
        ]
        flat = union_all([flat] + brs)

    return apply_mw99_dome_wrap(flat, r_horiz=56.0, r_vert=80.0, bridges=None, max_edge_mm=1.8)


def build_c031_h02_samira_desertrose_compass_medallion() -> mf.Manifold:
    """Shuriman openwork Desert Rose & 8-Point Compass-Star waist medallion (`144 x 144 mm`, pierced compass ring!)."""
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=36.0, r_out=44.0, z_foot=2.0, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.8, n_seg=72, n_u=22, name="sm_comp_ring")
    core_hub = _beveled_poly(_poly_circle(0.0, 0.0, 24.0, 24.0, n=52), z_thick=5.4, bevel=1.0, name="sm_comp_flr")

    rays = []
    for k in range(8):
        ang = k * 45.0
        is_card = (k % 2 == 0)
        r_tip = 72.0 if is_card else 52.0
        hw = 7.4 if is_card else 4.8
        rays.append(_faceted_radial_spike(18.0, r_tip, ang, base_half_w=hw, z_thick=6.6, z_peak=10.8 if is_card else 9.0))
        if is_card:
            rad = math.radians(ang)
            rays.append(_pyramid_stud(40.0 * math.cos(rad), 40.0 * math.sin(rad), 3.2, 5.2, 8.2, 10.6))

    rose = _sculpted_rose_blossom(0.0, 0.0, r_outer=23.0, z_base=4.2, z_peak=12.4, n_outer=6, n_inner=5)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 5.2, z_base=7.8, z_girdle=11.4, z_apex=14.6)

    body = clip_flat_back_mm(union_all([ring, core_hub, rose, gem] + rays))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.8)
    body = apply_magnet_pocket(body, cx=-13.0, cy=0.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=13.0, cy=0.0, dia=8.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=14.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=-14.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c031_h03_samira_twinholster_brass_buckle() -> mf.Manifold:
    """Shuriman openwork figure-8 twin-holster brass mercenary strap buckle (flat Z=0, `142 x 66 mm`)."""
    outer = _ensure_ccw(np.array([
        [0.0, 22.0], [-20.0, 16.0], [-48.0, 33.0], [-71.0, 18.0],
        [-71.0, -18.0], [-48.0, -33.0], [-20.0, -16.0], [0.0, -22.0],
        [20.0, -16.0], [48.0, -33.0], [71.0, -18.0], [71.0, 18.0],
        [48.0, 33.0], [20.0, 16.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.0, bevel=1.3, bot_bevel=0.35, name="sm_hb_base")
    welt = _make_fluted_poly_welt(outer, ring_w=4.4, z_foot=3.8, z_rim_in=8.8, z_rim_out=9.2, z_floor=7.0, n_u=18, max_edge=5.0, name="sm_hb_welt")

    s_r = _beveled_slot_cutter(8.0, 32.0, -1.0, 11.0, flare=0.8, cx=54.0, cy=0.0)
    port_r = _beveled_poly(_poly_emerald_oct(28.0, 0.0, 12.0, 13.5, cut=0.28), z_thick=14.0, bevel=0.35, z_base=-1.5, bot_bevel=0.0, name="sm_port")
    frame = (base + welt) - mirror_x_union(s_r + port_r)

    ctr_bar = _ribbon_from_centerline([(0.0, -20.0), (0.0, 0.0), (0.0, 20.0)], [5.2, 6.8, 5.2], prof_concave_fluted_band(z_foot=4.4, z_rim_in=10.0, z_rim_out=10.2, z_floor=8.0), n_s=40, n_u=20, name="sm_hb_bar")
    ctr_dial = _lathe_stepped_boss(0.0, 0.0, [(11.5, 4.4), (11.5, 8.8), (8.6, 10.8), (4.6, 11.4)], n_seg=32)
    ctr_screw = _slotted_brass_screw(0.0, 0.0, 4.4, 8.8, 12.6, slot_deg=30.0)
    rivs_r = union_all([_slotted_brass_screw(x, y, 3.0, 4.6, 9.2, slot_deg=20.0) for (x, y) in [(63.0, 18.0), (63.0, -18.0)]])

    body = clip_flat_back_mm(union_all([frame, ctr_bar, ctr_dial, ctr_screw, mirror_x_union(rivs_r)]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=24.0, width=5.4, depth=1.7, angle_deg=90.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c031_h04_samira_shuriman_filigree_wrist_cuff() -> mf.Manifold:
    """Curved open-filigree Shuriman desert-vine scrollwork wrist cuff (`122 x 58 mm`, pure skeletal filigree!)."""
    # ZERO rectangular slab — pure open-lattice sculpted C^2 Shuriman desert-arch vine ribbons with huge open scrollwork bays!
    arch_top_r = _ribbon_from_centerline(
        [(0.0, 26.0), (20.0, 16.0), (42.0, 24.0), (60.0, 12.0), (58.0, 0.0)],
        [4.8, 4.2, 4.6, 4.4, 3.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.6),
        n_s=56, n_u=20, name="sm_cf_tr",
    )
    arch_mid_r = _ribbon_from_centerline(
        [(10.0, 0.0), (28.0, 0.0), (44.0, 10.0), (58.0, 0.0)],
        [4.2, 3.8, 3.6, 3.6],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.4, sharpness=0.72),
        n_s=44, n_u=18, name="sm_cf_mr",
    )
    wing_r = union_all([arch_top_r, arch_top_r.mirror([0.0, 1.0, 0.0]), arch_mid_r, arch_mid_r.mirror([0.0, 1.0, 0.0])])
    ctr_plate = _beveled_poly(np.array([[0.0, 28.0], [-16.0, 0.0], [0.0, -28.0], [16.0, 0.0]]), z_thick=5.6, bevel=1.2, bot_bevel=0.35, name="sm_cf_ctr")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.0, 20.0, 9.2, 14.2, 5.2, 8.2, z_base=3.0, z_skirt=7.2, z_ridge=11.4, z_groove=8.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 7.8, z_base=5.4, z_girdle=9.6, z_apex=13.2)
    beads_r = union_all([make_domed_bead_mm(x, y, 2.8, 2.8, z_base=2.8, z_foot=6.2, z_peak=9.2, n_ang=18, n_rad=6) for (x, y) in [(42.0, 22.0), (42.0, -22.0), (56.0, 0.0)]])

    flat = clip_flat_back_mm(union_all([mirror_x_union(wing_r + beads_r), ctr_plate, bez, gem]))
    brs = [
        _make_clean_underside_bridge(-56.0, 0.0, tun_w=10.0, tun_h=2.5, length=8.4, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(56.0, 0.0, tun_w=10.0, tun_h=2.5, length=8.4, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=40.0, r_vert=None, bridges=None, max_edge_mm=1.9)


def build_c031_p01_samira_bandolier_stud() -> mf.Manifold:
    b = _beveled_poly(_poly_emerald_oct(0.0, 0.0, 12.0, 12.0, cut=0.28), z_thick=4.8, bevel=1.0, name="sm_p01_b")
    rose = _sculpted_rose_blossom(0.0, 0.0, r_outer=8.5, z_base=3.8, z_peak=8.8, n_outer=5, n_inner=4)
    body = clip_flat_back_mm(b + rose)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c031_p02_samira_holster_dring() -> mf.Manifold:
    top_plate = _beveled_poly(_poly_rounded_rect(38.0, 18.0, 4.0, n_arc=5, cx=0.0, cy=12.0), z_thick=5.8, bevel=1.1, name="sm_p02_t")
    slot = _beveled_slot_cutter(24.0, 6.0, -1.0, 9.0, flare=0.65, cx=0.0, cy=12.0)
    d_arc = _sculpted_crescent_arc(0.0, 4.0, radius=16.5, deg_start=-180.0, deg_end=0.0, hw_max=4.2, hw_tip=3.6, z_foot=1.8, z_peak=6.6, n_s=48, n_u=16, name="sm_p02_d")
    return _ground_manifold(clip_flat_back_mm((top_plate - slot) + d_arc), center_xy=True)


def build_c031_p03_samira_boot_spur_buckle() -> mf.Manifold:
    pts = _subdivide_polygon(_ensure_ccw(np.array([[-26.0, 12.0], [-14.0, 17.0], [14.0, 17.0], [26.0, 0.0], [14.0, -17.0], [-14.0, -17.0], [-26.0, -12.0]])), 2.0)
    b = _beveled_poly(pts, z_thick=5.8, bevel=1.1, name="sm_p03_b")
    s1 = _beveled_slot_cutter(5.6, 22.0, -1.0, 9.0, flare=0.65, cx=-12.0, cy=0.0)
    s2 = _beveled_slot_cutter(5.6, 22.0, -1.0, 9.0, flare=0.65, cx=8.0, cy=0.0)
    stud = _pyramid_stud(18.0, 0.0, 3.6, 4.6, 7.2, 9.4)
    return _ground_manifold(clip_flat_back_mm((b - (s1 + s2)) + stud), center_xy=True)


# ---------------------------------------------------------------------------
# C032: FIORA — The Grand Duelist (Demacia — House Laurent PC Game Canon)
# ---------------------------------------------------------------------------
def build_c032_h01_fiora_rose_and_rapier_lapel_crest() -> mf.Manifold:
    """Asymmetric House Laurent rose-and-rapier gilded lapel crest (flat Z=0, `104 x 128 mm`, asymmetric!)."""
    # Dramatic diagonal duelist's rapier slashing at 30 deg across a sculpted House Laurent heraldic rose & stem!
    # Slanted slender rapier blade + swept S-guard basket hilt & fluted pommel (bottom-left to top-right!)
    blade = _ribbon_from_centerline(
        [(-34.0, -52.0), (-12.0, -18.0), (14.0, 22.0), (42.0, 62.0)],
        [3.4, 4.4, 3.8, 1.2],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=9.8, sharpness=0.86),
        n_s=64, n_u=22, name="fi_rap_blade",
    )
    # Swept gilded basket-hilt cup + S-knucklebow guard + turned pommel at lower-left!
    guard = _ribbon_from_centerline(
        [(-48.0, -14.0), (-36.0, -24.0), (-20.0, -34.0), (-4.0, -44.0)],
        [3.0, 4.8, 5.2, 2.8],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.0, z_rim_out=9.4, z_floor=7.0),
        n_s=48, n_u=20, name="fi_rap_guard",
    )
    knuckle_bow = _ribbon_from_centerline(
        [(-46.0, -16.0), (-52.0, -36.0), (-44.0, -56.0), (-34.0, -54.0)],
        [2.6, 3.6, 3.4, 2.6],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.4, sharpness=0.72),
        n_s=44, n_u=18, name="fi_rap_bow",
    )
    pommel = make_domed_bead_mm(-36.0, -56.0, 6.2, 6.2, z_base=0.0, z_foot=4.4, z_peak=9.8, n_ang=24, n_rad=8)

    # Heraldic House Laurent rose cushion & sweeping curved thorn-leaves arching around center!
    backing = _beveled_poly(_poly_circle(4.0, 4.0, 30.0, 30.0, n=56), z_thick=5.2, bevel=1.2, bot_bevel=0.35, name="fi_rose_back")
    rose = _sculpted_rose_blossom(4.0, 4.0, r_outer=26.0, z_base=4.0, z_peak=12.6, n_outer=6, n_inner=5)
    leaf_1 = _ribbon_from_centerline(
        [(20.0, -8.0), (38.0, -16.0), (50.0, -28.0), (44.0, -36.0)],
        [4.0, 7.2, 5.4, 1.4],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.8, ridge_u=0.45),
        n_s=40, n_u=18, name="fi_leaf1",
    )
    leaf_2 = _ribbon_from_centerline(
        [(-14.0, 16.0), (-32.0, 26.0), (-44.0, 40.0), (-36.0, 48.0)],
        [4.0, 6.8, 5.0, 1.4],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.8, ridge_u=0.45),
        n_s=40, n_u=18, name="fi_leaf2",
    )
    gem = make_faceted_diamond_gem_mm(4.0, 4.0, 4.8, 4.8, z_base=7.6, z_girdle=11.4, z_apex=14.4)

    body = clip_flat_back_mm(union_all([backing, blade, guard, knuckle_bow, pommel, rose, leaf_1, leaf_2, gem]))
    body = apply_brooch_pin_channel(body, cx=4.0, cy=4.0, length=30.0, width=5.6, depth=1.8)
    body = apply_magnet_pocket(body, cx=-8.0, cy=4.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=16.0, cy=4.0, dia=8.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=4.0, cy=-14.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c032_h02_fiora_asymmetric_royalcape_clasp() -> mf.Manifold:
    """Asymmetric openwork sweeping diagonal House Laurent royal-cape curved clasp (`164 x 106 mm`, asymmetric!)."""
    # Dramatic open-filigree diagonal royal cape mantle wing (sweeping golden collar-plume hook + pierced swirl bays!)
    crest_hub = _beveled_poly(_poly_circle(-22.0, 16.0, 22.0, 22.0, n=48), z_thick=5.6, bevel=1.3, bot_bevel=0.35, name="fi_cp_hub")
    # Sweeping main diagonal gilded cape-mantle spine curving from upper-left collar hook down to flared lower-right tail!
    scroll_main = _ribbon_from_centerline(
        [(-76.0, 38.0), (-48.0, 48.0), (-22.0, 18.0), (16.0, -4.0), (54.0, -24.0), (80.0, -46.0)],
        [2.4, 7.6, 8.2, 7.2, 6.2, 1.8],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.2, z_rim_out=9.6, z_floor=7.0),
        n_s=80, n_u=22, name="fi_cp_main",
    )
    # Dramatic upright royal cape collar-plume arch (leaves huge pierced negative-space swirl bay above the diagonal spine!)
    plume_top = _ribbon_from_centerline(
        [(-44.0, 44.0), (-14.0, 56.0), (24.0, 44.0), (54.0, 18.0), (36.0, -4.0)],
        [4.2, 6.4, 6.0, 4.6, 3.4],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=9.8, ridge_u=0.45),
        n_s=64, n_u=20, name="fi_cp_pt",
    )
    # Sweeping lower baroque acanthus scroll tail curving beneath the diagonal spine (creating second pierced bay!)
    plume_bot = _ribbon_from_centerline(
        [(-56.0, 10.0), (-36.0, -18.0), (-2.0, -34.0), (34.0, -44.0), (62.0, -42.0)],
        [3.6, 5.8, 5.4, 4.4, 2.6],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=9.4, ridge_u=0.45),
        n_s=64, n_u=20, name="fi_cp_pb",
    )
    # Prominent royal magenta marquise gem centered cleanly inside its tilted bezel (rotate at origin FIRST, then translate!)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 19.5, 9.6, 13.8, 5.4, 8.0, z_base=3.4, z_skirt=7.6, z_ridge=11.8, z_groove=9.0).rotate([0.0, 0.0, -30.0]).translate([-22.0, 16.0, 0.0])
    gem = _faceted_marquise_gem(-22.0, 16.0, 5.2, 8.4, z_base=5.8, z_girdle=10.0, z_apex=13.8, rot_deg=-30.0, name="fi_cp_gem")
    beads = union_all([make_domed_bead_mm(x, y, 2.8, 2.8, z_base=3.2, z_foot=6.8, z_peak=9.8, n_ang=18, n_rad=7) for (x, y) in [(16.0, -4.0), (36.0, -14.0), (54.0, -24.0), (-46.0, 42.0)]])
    bail = make_jump_ring_eyelet(68.0, -48.0, outer_r=6.8, hole_r=3.2, z_base=0.0, z_top=5.2, bevel=0.7, n_seg=36)

    flat = clip_flat_back_mm(union_all([crest_hub, scroll_main, plume_top, plume_bot, bez, gem, beads, bail]))
    brs = [
        _make_clean_underside_bridge(-26.0, 18.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(34.0, -14.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=94.0, r_vert=120.0, bridges=None, max_edge_mm=2.2)


def build_c032_h03_fiora_filigree_fleur_corset_buckle() -> mf.Manifold:
    """Ultra-sleek horizontal filigree fleur-de-lis duelist corset buckle (flat Z=0, `136 x 60 mm`)."""
    # Slender horizontal baroque scrollwork frame with tall central fleur-de-lis crest + pierced buckle bays!
    outer = _ensure_ccw(np.array([
        [0.0, 32.0], [-20.0, 20.0], [-56.0, 24.0], [-74.0, 0.0],
        [-56.0, -24.0], [-20.0, -20.0], [0.0, -32.0],
        [20.0, -20.0], [56.0, -24.0], [74.0, 0.0],
        [56.0, 24.0], [20.0, 20.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=5.6, bevel=1.2, bot_bevel=0.35, name="fi_cor_base")
    slot_r = _beveled_slot_cutter(8.0, 26.0, -1.0, 10.0, flare=0.75, cx=48.0, cy=0.0)
    win_r = _beveled_poly(np.array([[25.0, 11.5], [14.0, 0.0], [25.0, -11.5], [36.0, 0.0]]), z_thick=14.0, bevel=0.3, z_base=-1.5, bot_bevel=0.0, name="fi_cor_w")
    frame = base - mirror_x_union(slot_r + win_r)

    # Sculpted baroque C-scroll wing filigree & proud central upright fleur-de-lis finial!
    scroll_r = _ribbon_from_centerline(
        [(14.0, 14.0), (32.0, 18.0), (54.0, 14.0), (64.0, 0.0), (54.0, -14.0), (32.0, -18.0), (14.0, -14.0)],
        [3.2, 3.8, 3.6, 4.2, 3.6, 3.8, 3.2],
        prof_concave_fluted_band(z_foot=3.6, z_rim_in=8.4, z_rim_out=8.8, z_floor=6.6),
        n_s=64, n_u=20, name="fi_cor_scr",
    )
    fleur_ctr = _ribbon_from_centerline([(0.0, -26.0), (0.0, 0.0), (0.0, 30.0)], [2.4, 6.2, 1.8], prof_baroque_keel(z_foot=3.8, z_peak_fn=10.6, sharpness=0.80), n_s=44, n_u=20, name="fi_fl_c")
    fleur_wing_r = _ribbon_from_centerline([(2.0, -4.0), (12.0, 6.0), (18.0, 16.0), (12.0, 22.0)], [3.2, 4.4, 3.8, 1.4], prof_acanthus_blade(z_foot_L=3.8, z_foot_R=3.8, z_peak_fn=9.8, ridge_u=0.45), n_s=36, n_u=18, name="fi_fl_w")
    fleur_bar = _chamfered_box(22.0, 4.4, 3.2, bevel=0.6, cx=0.0, cy=-5.0, z0=5.6)
    gem = _faceted_marquise_gem(0.0, 5.0, 4.2, 7.0, z_base=5.8, z_girdle=9.6, z_apex=12.8, name="fi_cor_gem")

    body = clip_flat_back_mm(union_all([frame, mirror_x_union(scroll_r + fleur_wing_r), fleur_ctr, fleur_bar, gem]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=28.0, width=5.4, depth=1.7)
    body = apply_magnet_pocket(body, cx=-16.0, cy=0.0, dia=6.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=16.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c032_h04_fiora_fencingbell_wristguard_cuff() -> mf.Manifold:
    """Curved House Laurent dramatic hourglass fencing-bell scalloped wrist-guard cuff (`96 x 136 mm`)."""
    # Exaggerated hourglass duelist fencing-bell cuff: wide scalloped hand-bell at -Y, slender pinched waist, pierced scroll windows!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 68.0], [-24.0, 56.0], [-22.0, 14.0], [-24.0, -12.0],
        [-48.0, -48.0], [-30.0, -68.0], [-14.0, -56.0], [0.0, -68.0],
        [14.0, -56.0], [30.0, -68.0], [48.0, -48.0], [24.0, -12.0],
        [22.0, 14.0], [24.0, 56.0],
    ], dtype=np.float64)), max_edge=2.2)
    base = _beveled_poly(outer, z_thick=5.2, bevel=1.2, bot_bevel=0.35, name="fi_wf_base")
    win_u = _beveled_poly(_poly_circle(11.0, 28.0, 4.6, 15.0, n=24), z_thick=14.0, bevel=0.3, z_base=-1.5, bot_bevel=0.0, name="fi_wf_wu")
    win_l = _beveled_poly(np.array([[18.0, -26.0], [34.0, -44.0], [24.0, -54.0], [12.0, -40.0]]), z_thick=14.0, bevel=0.3, z_base=-1.5, bot_bevel=0.0, name="fi_wf_wl")
    cuff = base - mirror_x_union(win_u + win_l)

    spine = _ribbon_from_centerline([(0.0, -62.0), (0.0, -10.0), (0.0, 32.0), (0.0, 64.0)], [3.2, 5.2, 4.8, 2.0], prof_baroque_keel(z_foot=3.4, z_peak_fn=10.2, sharpness=0.78), n_s=56, n_u=20, name="fi_wf_sp")
    bell_rim = _ribbon_from_centerline(
        [(-44.0, -46.0), (-28.0, -62.0), (-14.0, -52.0), (0.0, -62.0), (14.0, -52.0), (28.0, -62.0), (44.0, -46.0)],
        [3.6, 4.2, 3.8, 4.4, 3.8, 4.2, 3.6],
        prof_concave_fluted_band(z_foot=3.4, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.8),
        n_s=72, n_u=20, name="fi_wf_hem",
    )
    gem = _faceted_marquise_gem(0.0, -22.0, 5.2, 9.2, z_base=4.6, z_girdle=9.0, z_apex=12.6, name="fi_wf_gem")

    flat = clip_flat_back_mm(union_all([cuff, spine, bell_rim, gem]))
    brs = [
        _make_clean_underside_bridge(0.0, 48.0, tun_w=12.0, tun_h=2.6, length=8.8, axis="x", base_embed=1.3),
        _make_clean_underside_bridge(0.0, -14.0, tun_w=12.0, tun_h=2.6, length=8.8, axis="x", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=41.0, r_vert=None, bridges=None, max_edge_mm=1.9)


def build_c032_p01_fiora_fleur_pin() -> mf.Manifold:
    ctr = _ribbon_from_centerline([(0.0, -20.0), (0.0, 2.0), (0.0, 22.0)], [3.0, 5.6, 1.4], prof_baroque_keel(z_foot=2.0, z_peak_fn=8.2, sharpness=0.78), n_s=36, n_u=18, name="fi_p01_c")
    wing_r = _ribbon_from_centerline([(2.0, -6.0), (12.0, 2.0), (16.0, 12.0), (10.0, 16.0)], [3.0, 4.4, 3.6, 1.4], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8, ridge_u=0.45), n_s=32, n_u=16, name="fi_p01_w")
    bar = _chamfered_box(18.0, 4.6, 5.8, bevel=0.7, cx=0.0, cy=-6.0, z0=0.0)
    body = clip_flat_back_mm(ctr + mirror_x_union(wing_r) + bar)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-4.0, length=16.0, width=5.0, depth=1.6)
    body = apply_magnet_pocket(body, cx=0.0, cy=2.0, dia=6.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c032_p02_fiora_trim_button() -> mf.Manifold:
    b = _beveled_poly(_poly_circle(0.0, 0.0, 10.5, 10.5, n=36), z_thick=4.6, bevel=0.9, name="fi_p02_b")
    rose = _sculpted_rose_blossom(0.0, 0.0, r_outer=7.6, z_base=3.4, z_peak=8.2, n_outer=5, n_inner=4)
    body = clip_flat_back_mm(b + rose)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c032_p03_fiora_boot_clip() -> mf.Manifold:
    pts = _subdivide_polygon(_ensure_ccw(np.array([[0.0, 26.0], [-16.0, 8.0], [-14.0, -18.0], [0.0, -26.0], [14.0, -18.0], [16.0, 8.0]])), 2.0)
    b = _beveled_poly(pts, z_thick=5.4, bevel=1.1, name="fi_p03_b")
    rib = _ribbon_from_centerline([(0.0, -22.0), (0.0, 0.0), (0.0, 22.0)], [2.2, 4.6, 1.6], prof_baroque_keel(z_foot=4.0, z_peak_fn=8.8, sharpness=0.8), n_s=32, n_u=16, name="fi_p03_r")
    body = clip_flat_back_mm(b + rib)
    body = apply_click_in_clip_slot(body, cx=0.0, cy=0.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(body, center_xy=True)


# ---------------------------------------------------------------------------
# C033: SWAIN — The Noxian Grand General (Noxus PC Game Canon)
# ---------------------------------------------------------------------------
def build_c033_h01_swain_twin_ravenwing_collar_clasp() -> mf.Manifold:
    """Curved Grand General twin-raven-wing high-collar overcoat clasp (`174 x 82 mm`, curved `r_horiz=86`)."""
    # Dramatic wide-spread angular Noxian twin raven wings (4 tiered notched pinion feathers per side!)
    hub = _beveled_poly(_subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 32.0], [-22.0, 22.0], [-20.0, -12.0], [0.0, -40.0],
        [20.0, -12.0], [22.0, 22.0],
    ], dtype=np.float64)), 2.2), z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="sw_col_hub")

    # 4 tiered sharp raven wing pinions fanning widely outward on right (+X), mirrored to left (-X)!
    p1 = _ribbon_from_centerline([(10.0, 16.0), (38.0, 28.0), (66.0, 36.0), (88.0, 32.0)], [5.2, 7.0, 5.6, 1.5], prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.4, z_peak_fn=10.2, ridge_u=0.40), n_s=52, n_u=22, name="sw_p1")
    p2 = _ribbon_from_centerline([(12.0, 4.0), (42.0, 12.0), (68.0, 14.0), (84.0, 8.0)], [4.8, 6.2, 5.0, 1.4], prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.4, z_peak_fn=9.6, ridge_u=0.42), n_s=48, n_u=20, name="sw_p2")
    p3 = _ribbon_from_centerline([(12.0, -6.0), (38.0, -4.0), (60.0, -6.0), (74.0, -14.0)], [4.4, 5.4, 4.4, 1.4], prof_acanthus_blade(z_foot_L=2.4, z_foot_R=2.4, z_peak_fn=9.0, ridge_u=0.44), n_s=44, n_u=20, name="sw_p3")
    p4 = _ribbon_from_centerline([(10.0, -16.0), (30.0, -20.0), (48.0, -26.0), (58.0, -34.0)], [3.8, 4.6, 3.6, 1.3], prof_acanthus_blade(z_foot_L=2.4, z_foot_R=2.4, z_peak_fn=8.4, ridge_u=0.44), n_s=40, n_u=18, name="sw_p4")

    # Proud central gothic spear-drop keel + faceted crimson Raum raven-eye gemstone!
    spear = _ribbon_from_centerline([(0.0, 28.0), (0.0, 0.0), (0.0, -38.0)], [2.8, 5.8, 1.5], prof_baroque_keel(z_foot=3.6, z_peak_fn=10.4, sharpness=0.84), n_s=44, n_u=20, name="sw_spear")
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 12.5, 17.5, 8.8, 12.4, 5.0, 7.2, z_base=3.8, z_skirt=7.6, z_ridge=11.8, z_groove=9.0)
    gem = _faceted_marquise_gem(0.0, 4.0, 4.8, 7.6, z_base=6.0, z_girdle=10.0, z_apex=13.8, name="sw_eye_gem")

    flat = clip_flat_back_mm(union_all([hub, mirror_x_union(p1 + p2 + p3 + p4), spear, bez, gem]))
    brs = [
        _make_clean_underside_bridge(-42.0, 8.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(42.0, 8.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=86.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c033_h02_swain_trifarix_chest_medallion() -> mf.Manifold:
    """Imperial skeletal Trifarix Vision-Might-Guile open triad chest medallion (`126 x 140 mm`)."""
    # Dramatic open-skeletal downward-pointing Trifarix triangle with 3 HUGE pierced triad bays & projecting talon corners!
    outer = _ensure_ccw(np.array([
        [0.0, 58.0], [-42.0, 50.0], [-63.0, 62.0], [-56.0, 28.0],
        [-38.0, -18.0], [-16.0, -56.0], [0.0, -78.0], [16.0, -56.0],
        [38.0, -18.0], [56.0, 28.0], [63.0, 62.0], [42.0, 50.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.0, bevel=1.4, bot_bevel=0.35, name="sw_tri_base")

    bay_t = _beveled_poly(np.array([[-32.0, 42.0], [32.0, 42.0], [0.0, 20.0]]), z_thick=14.0, bevel=0.35, z_base=-1.5, bot_bevel=0.0, name="sw_bt")
    bay_r = _beveled_poly(np.array([[42.0, 30.0], [12.0, 4.0], [18.0, -34.0]]), z_thick=14.0, bevel=0.35, z_base=-1.5, bot_bevel=0.0, name="sw_br")
    frame = base - (bay_t + mirror_x_union(bay_r))

    top_rail = _ribbon_from_centerline([(-58.0, 54.0), (0.0, 52.0), (58.0, 54.0)], [4.8, 5.6, 4.8], prof_concave_fluted_band(z_foot=4.0, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.4), n_s=64, n_u=22, name="sw_tr_top")
    side_rail_r = _ribbon_from_centerline([(56.0, 52.0), (34.0, -14.0), (0.0, -72.0)], [4.8, 5.2, 2.2], prof_concave_fluted_band(z_foot=4.0, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.4), n_s=64, n_u=22, name="sw_tr_sr")
    spoke_r = _ribbon_from_centerline([(0.0, 6.0), (28.0, 30.0), (54.0, 52.0)], [4.4, 4.0, 3.2], prof_baroque_keel(z_foot=4.2, z_peak_fn=10.0, sharpness=0.78), n_s=44, n_u=18, name="sw_sp_r")
    spoke_d = _ribbon_from_centerline([(0.0, 6.0), (0.0, -34.0), (0.0, -70.0)], [4.8, 4.4, 2.0], prof_baroque_keel(z_foot=4.2, z_peak_fn=10.0, sharpness=0.78), n_s=44, n_u=18, name="sw_sp_d")
    ctr_ring = _sculpted_fluted_ring(0.0, 6.0, r_in=11.0, r_out=17.5, z_foot=4.2, z_rim_in=10.2, z_rim_out=10.6, z_floor=8.0, n_seg=54, n_u=20, name="sw_eye_r")
    ctr_gem = _faceted_marquise_gem(0.0, 6.0, 6.2, 10.4, z_base=5.8, z_girdle=10.4, z_apex=14.4, name="sw_tri_gem")

    body = clip_flat_back_mm(union_all([frame, top_rail, mirror_x_union(side_rail_r + spoke_r), spoke_d, ctr_ring, ctr_gem]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=6.0, length=30.0, width=5.6, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=6.0, dia=8.2, depth=2.1)
    body = apply_recessed_stitch_tunnel(body, cx=-46.0, cy=50.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    body = apply_recessed_stitch_tunnel(body, cx=46.0, cy=50.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c033_h03_swain_demonic_clawvein_mantle_emblem() -> mf.Manifold:
    """Asymmetric curved open-skeletal Raum 4-talon demonic claw-vein shoulder mantle emblem (`142 x 162 mm`)."""
    # ZERO solid oval slab — pure skeletal grasping 4-talon demonic raven claw fanning freely with wide open air gaps!
    knuckle = _beveled_poly(_subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, 32.0], [-14.0, 62.0], [26.0, 56.0], [46.0, 26.0],
        [24.0, 4.0], [-28.0, 6.0],
    ], dtype=np.float64)), 2.2), z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="sw_knk_b")

    # 4 sinister separated grasping demonic claw-talons curving freely downward (`16..24 mm` open air between talons!)
    c1 = _ribbon_from_centerline([(-34.0, 34.0), (-56.0, -4.0), (-68.0, -46.0), (-54.0, -84.0)], [6.6, 7.6, 5.2, 1.4], prof_baroque_keel(z_foot=2.2, z_peak_fn=11.4, sharpness=0.86), n_s=60, n_u=22, name="sw_c1")
    c2 = _ribbon_from_centerline([(-12.0, 46.0), (-20.0, -6.0), (-24.0, -56.0), (-12.0, -98.0)], [7.2, 8.2, 5.6, 1.4], prof_baroque_keel(z_foot=2.2, z_peak_fn=12.0, sharpness=0.86), n_s=64, n_u=22, name="sw_c2")
    c3 = _ribbon_from_centerline([(12.0, 44.0), (16.0, -6.0), (20.0, -52.0), (32.0, -88.0)], [6.8, 7.6, 5.2, 1.4], prof_baroque_keel(z_foot=2.2, z_peak_fn=11.4, sharpness=0.86), n_s=60, n_u=22, name="sw_c3")
    c4 = _ribbon_from_centerline([(32.0, 30.0), (58.0, 0.0), (74.0, -32.0), (70.0, -62.0)], [5.8, 6.4, 4.4, 1.3], prof_baroque_keel(z_foot=2.2, z_peak_fn=10.6, sharpness=0.84), n_s=56, n_u=20, name="sw_c4")

    vein1 = _ribbon_from_centerline([(-38.0, 26.0), (-4.0, 46.0), (36.0, 26.0)], [4.4, 5.4, 4.4], prof_concave_fluted_band(z_foot=4.2, z_rim_in=10.2, z_rim_out=10.6, z_floor=8.0), n_s=48, n_u=18, name="sw_vn1")
    orb_ring = _sculpted_fluted_ring(-2.0, 30.0, r_in=12.0, r_out=18.5, z_foot=4.4, z_rim_in=10.8, z_rim_out=11.2, z_floor=8.6, n_seg=48, n_u=20, name="sw_orb_r")
    orb_gem = _faceted_marquise_gem(-2.0, 30.0, 7.4, 11.4, z_base=6.0, z_girdle=10.8, z_apex=14.8, rot_deg=-10.0, name="sw_orb_g")

    flat = clip_flat_back_mm(union_all([knuckle, c1, c2, c3, c4, vein1, orb_ring, orb_gem]))
    brs = [
        _make_clean_underside_bridge(-24.0, 26.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(24.0, 26.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=92.0, r_vert=116.0, bridges=None, max_edge_mm=2.2)


def build_c033_h04_swain_imperial_trenchcoat_buckle() -> mf.Manifold:
    """Commanding open-frame Noxian imperial military twin-bay trench-coat buckle (flat Z=0, `152 x 76 mm`)."""
    # True open-frame twin-bay rectangular military buckle with gothic corner brackets & massive pierced square bays!
    outer = _ensure_ccw(np.array([
        [-64.0, 38.0], [64.0, 38.0], [76.0, 26.0], [76.0, -26.0],
        [64.0, -38.0], [-64.0, -38.0], [-76.0, -26.0], [-76.0, 26.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.4, bevel=1.4, bot_bevel=0.35, name="sw_tc_base")
    welt = _make_fluted_poly_welt(outer, ring_w=5.0, z_foot=3.8, z_rim_in=9.4, z_rim_out=9.8, z_floor=7.4, n_u=20, max_edge=6.0, name="sw_tc_welt")

    # HUGE pierced open twin military buckle bays (38 x 42 mm each!) flanking the proud center sword-prong!
    bay_r = _beveled_slot_cutter(38.0, 42.0, -1.0, 12.0, flare=0.85, cx=39.0, cy=0.0)
    frame = (base + welt) - mirror_x_union(bay_r)

    prong = _ribbon_from_centerline([(0.0, -36.0), (0.0, 0.0), (0.0, 36.0)], [6.8, 9.4, 6.8], prof_concave_fluted_band(z_foot=4.6, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.4), n_s=48, n_u=20, name="sw_pr")
    ctr_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=10.0, r_out=15.0, z_foot=4.8, z_rim_in=10.6, z_rim_out=11.0, z_floor=8.6, n_seg=48, n_u=18, ry_scale=1.25, name="sw_tc_r")
    gem = _faceted_emerald_gem(0.0, 0.0, 7.2, 11.2, z_base=6.0, z_girdle=10.4, z_table=13.8, name="sw_tc_gem")
    bolts_r = union_all([_hex_bolt_boss(x, y, r_outer=3.2, z_base=5.0, z_top=9.8) for (x, y) in [(66.0, 24.0), (66.0, -24.0), (66.0, 0.0)]])

    body = clip_flat_back_mm(union_all([frame, prong, ctr_ring, gem, mirror_x_union(bolts_r)]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=32.0, width=5.6, depth=1.8, angle_deg=90.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground_manifold(body, center_xy=True)


def build_c033_p01_swain_rank_pin() -> mf.Manifold:
    pts = _subdivide_polygon(_ensure_ccw(np.array([[-22.0, 12.0], [0.0, 16.0], [22.0, 12.0], [18.0, -12.0], [0.0, -16.0], [-18.0, -12.0]])), 2.0)
    b = _beveled_poly(pts, z_thick=5.4, bevel=1.1, name="sw_p01_b")
    ch = _ribbon_from_centerline([(-14.0, -4.0), (0.0, 8.0), (14.0, -4.0)], [3.2, 3.8, 3.2], prof_baroque_keel(z_foot=4.0, z_peak_fn=8.8, sharpness=0.8), n_s=32, n_u=16, name="sw_p01_c")
    gem = make_faceted_diamond_gem_mm(0.0, -5.0, 3.2, 4.0, z_base=4.2, z_girdle=7.0, z_apex=9.2)
    body = clip_flat_back_mm(b + ch + gem)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=24.0, width=5.2, depth=1.6)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c033_p02_swain_raven_button() -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.radians(30.0)
    pts = _ensure_ccw(np.column_stack([12.5 * np.cos(ang), 12.5 * np.sin(ang)]))
    b = _beveled_poly(pts, z_thick=4.8, bevel=1.0, name="sw_p02_b")
    eye = _faceted_marquise_gem(0.0, 0.0, 4.0, 7.0, z_base=3.6, z_girdle=6.8, z_apex=9.2, name="sw_p02_e")
    body = clip_flat_back_mm(b + eye)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c033_p03_swain_overcoat_chain_hook() -> mf.Manifold:
    pts = _subdivide_polygon(_ensure_ccw(np.array([[0.0, 24.0], [-17.0, 12.0], [-13.0, -14.0], [0.0, -22.0], [13.0, -14.0], [17.0, 12.0]])), 2.0)
    b = _beveled_poly(pts, z_thick=5.8, bevel=1.2, name="sw_p03_b")
    cl = _ribbon_from_centerline([(0.0, 18.0), (0.0, -16.0)], [4.2, 1.8], prof_baroque_keel(z_foot=4.2, z_peak_fn=9.2, sharpness=0.82), n_s=28, n_u=16, name="sw_p03_r")
    eye = make_jump_ring_eyelet(0.0, -24.0, outer_r=6.4, hole_r=3.0, z_base=0.0, z_top=5.2, bevel=0.7, n_seg=36)
    body = clip_flat_back_mm(b + cl + eye)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=4.0, length=20.0, width=5.2, depth=1.6)
    body = apply_magnet_pocket(body, cx=0.0, cy=4.0, dia=6.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


# ---------------------------------------------------------------------------
# C034: SYNDRA & LEBLANC — Ionia & Black Rose (PC Game Canon)
# ---------------------------------------------------------------------------
def build_c034_h01_syndra_twinhorned_darksovereign_diadem() -> mf.Manifold:
    """Curved Syndra sweeping twin-horned dark-sovereign forehead diadem (`158 x 122 mm`, curved `r_horiz=82`)."""
    # Dramatic deep V-plunge brow bridge + towering lyre-curved dark-sovereign twin crown horns!
    brow_r = _ribbon_from_centerline(
        [(0.0, -26.0), (16.0, -12.0), (42.0, -4.0), (74.0, 8.0)],
        [6.2, 6.0, 5.4, 3.6],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.4, z_rim_out=7.8, z_floor=5.6),
        n_s=52, n_u=20, name="sy_brow",
    )
    # Towering sweeping inward-curling sovereign primary horns (rising dramatically to Y=+96 mm!)
    horn_main_r = _ribbon_from_centerline(
        [(16.0, -8.0), (36.0, 20.0), (46.0, 58.0), (32.0, 86.0), (14.0, 96.0)],
        [7.6, 8.4, 6.4, 3.6, 1.2],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 10.6 - 3.6 * s, sharpness=0.84),
        n_s=64, n_u=22, name="sy_horn_m",
    )
    # Sweeping outer flared temple blade-wings jutting outward-upward to X=±80 mm!
    horn_out_r = _ribbon_from_centerline(
        [(36.0, -4.0), (62.0, 18.0), (78.0, 44.0), (74.0, 60.0)],
        [5.4, 6.4, 4.6, 1.3],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=9.6, ridge_u=0.42),
        n_s=48, n_u=20, name="sy_horn_o",
    )
    # Central floating dark-sovereign orb cradle & faceted amethyst gem over the V-plunge brow!
    cradle = _sculpted_crescent_arc(0.0, 12.0, radius=16.5, deg_start=-165.0, deg_end=-15.0, hw_max=4.8, hw_tip=1.4, z_foot=2.4, z_peak=9.2, n_s=48, n_u=18, name="sy_cradle")
    orb_ring = _sculpted_fluted_ring(0.0, 12.0, r_in=8.0, r_out=13.0, z_foot=2.4, z_rim_in=9.0, z_rim_out=9.4, z_floor=7.0, n_seg=48, n_u=18, name="sy_orb_r")
    orb_dome = make_domed_bead_mm(0.0, 12.0, 8.8, 8.8, z_base=2.6, z_foot=7.4, z_peak=13.2, n_ang=28, n_rad=10)
    drop_gem = _faceted_marquise_gem(0.0, -18.0, 4.2, 8.6, z_base=3.0, z_girdle=7.6, z_apex=11.4, name="sy_drop_g")

    flat = clip_flat_back_mm(union_all([mirror_x_union(brow_r + horn_main_r + horn_out_r), cradle, orb_ring, orb_dome, drop_gem]))
    brs = [
        _make_clean_underside_bridge(-48.0, -2.0, tun_w=10.4, tun_h=2.5, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(0.0, -14.0, tun_w=10.4, tun_h=2.5, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(48.0, -2.0, tun_w=10.4, tun_h=2.5, length=8.8, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=82.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c034_h02_leblanc_blackrose_thorn_collar_brooch() -> mf.Manifold:
    """LeBlanc Black Rose golden-thorn pierced collar brooch (flat Z=0, `126 x 110 mm`)."""
    # Dramatic Black Rose collar centerpiece: sweeping barbed thorn-scroll wings + sculpted rose + dagger drop!
    c_plate = _beveled_poly(_poly_circle(0.0, 10.0, 26.0, 26.0, n=56), z_thick=5.6, bevel=1.3, bot_bevel=0.35, name="lb_br_core")
    rose = _sculpted_rose_blossom(0.0, 10.0, r_outer=24.0, z_base=4.2, z_peak=13.0, n_outer=6, n_inner=5)
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 10.0, 4.6, 4.6, z_base=8.4, z_girdle=11.8, z_apex=14.6)

    # Sweeping openwork golden-thorn double-scroll collar wings (upper sweeping hook + lower barbed curl!)
    wing_up_r = _ribbon_from_centerline(
        [(18.0, 18.0), (42.0, 34.0), (62.0, 44.0), (54.0, 56.0), (34.0, 46.0)],
        [4.8, 5.8, 4.8, 3.6, 1.5],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=9.4, sharpness=0.80),
        n_s=60, n_u=20, name="lb_wup",
    )
    wing_lo_r = _ribbon_from_centerline(
        [(20.0, 6.0), (46.0, 10.0), (64.0, 2.0), (50.0, -14.0), (24.0, -8.0)],
        [4.6, 5.4, 4.6, 4.0, 3.2],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.8),
        n_s=60, n_u=20, name="lb_wlo",
    )
    # Sharp rose-thorns protruding outward along the scrolls + long gothic dagger-thorn pendant drop!
    thorn_1 = _faceted_radial_spike(0.0, 16.0, 36.0, base_half_w=3.8, z_thick=6.2, z_peak=8.8).translate([48.0, 26.0, 0.0])
    thorn_2 = _faceted_radial_spike(0.0, 15.0, -18.0, base_half_w=3.6, z_thick=6.0, z_peak=8.6).translate([52.0, -2.0, 0.0])
    drop = _ribbon_from_centerline(
        [(0.0, -10.0), (0.0, -32.0), (0.0, -54.0)],
        [9.2, 6.2, 1.4],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=9.8, sharpness=0.84),
        n_s=44, n_u=20, name="lb_drop",
    )
    drop_gem = _faceted_marquise_gem(0.0, -26.0, 4.2, 8.6, z_base=4.2, z_girdle=8.4, z_apex=11.8, name="lb_dgem")

    body = clip_flat_back_mm(union_all([c_plate, rose, ctr_gem, mirror_x_union(wing_up_r + wing_lo_r + thorn_1 + thorn_2), drop, drop_gem]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=10.0, length=32.0, width=5.6, depth=1.8)
    body = apply_magnet_pocket(body, cx=-14.0, cy=10.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=14.0, cy=10.0, dia=8.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=-10.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c034_h03_leblanc_twindiamond_belt_emblem() -> mf.Manifold:
    """LeBlanc Black Rose twin interlocked lozenge-diamond corset belt emblem (flat Z=0, `142 x 72 mm`)."""
    # Unmistakable infinity / twin-diamond horizontal silhouette: 2 big pierced horizontal lozenge diamonds + vertical center clasp!
    def _pierced_lozenge(cx: float) -> mf.Manifold:
        # Clean chamfered-corner pierced lozenge diamond with 4 sculpted C^2 fluted perimeter bars (zero self-intersection!)
        out_p = _ensure_ccw(np.array([
            [cx - 38.0, -2.0], [cx - 38.0, 2.0], [cx - 2.0, 24.0], [cx + 2.0, 24.0],
            [cx + 38.0, 2.0], [cx + 38.0, -2.0], [cx + 2.0, -24.0], [cx - 2.0, -24.0],
        ], dtype=np.float64))
        in_p = _ensure_ccw(np.array([
            [cx - 21.0, -1.5], [cx - 21.0, 1.5], [cx - 1.5, 11.5], [cx + 1.5, 11.5],
            [cx + 21.0, 1.5], [cx + 21.0, -1.5], [cx + 1.5, -11.5], [cx - 1.5, -11.5],
        ], dtype=np.float64))
        plate = _beveled_poly(out_p, z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="lb_loz_o")
        hole = _beveled_poly(in_p, z_thick=14.0, bevel=0.35, z_base=-1.5, bot_bevel=0.0, name="lb_loz_i")
        edges = [
            [(cx - 34.0, 0.0), (cx, 21.0)],
            [(cx, 21.0), (cx + 34.0, 0.0)],
            [(cx + 34.0, 0.0), (cx, -21.0)],
            [(cx, -21.0), (cx - 34.0, 0.0)],
        ]
        ribs = union_all([
            _ribbon_from_centerline([p0, ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5), p1], [3.4, 4.4, 3.4], prof_concave_fluted_band(z_foot=3.6, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.8), n_s=28, n_u=18, name="lb_loz_rib")
            for p0, p1 in edges
        ])
        return (plate + ribs) - hole

    loz_r = _pierced_lozenge(33.0)
    # Central vertical golden thorn-spindle ruby clasp binding the twin diamonds!
    spindle = _beveled_poly(np.array([[0.0, 36.0], [-14.0, 12.0], [-14.0, -12.0], [0.0, -36.0], [14.0, -12.0], [14.0, 12.0]]), z_thick=6.4, bevel=1.4, bot_bevel=0.35, name="lb_spin")
    sp_rib = _ribbon_from_centerline([(0.0, -32.0), (0.0, 0.0), (0.0, 32.0)], [2.2, 5.4, 2.2], prof_baroque_keel(z_foot=4.4, z_peak_fn=10.6, sharpness=0.82), n_s=44, n_u=18, name="lb_sp_r")
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 17.5, 8.2, 12.6, 4.8, 7.6, z_base=4.2, z_skirt=7.6, z_ridge=11.8, z_groove=9.0)
    ctr_gem = _faceted_marquise_gem(0.0, 0.0, 4.6, 8.0, z_base=6.0, z_girdle=10.0, z_apex=13.6, name="lb_td_gem")
    # Decorative rose-thorn spears on the top/bottom points of each lozenge
    thorn_r = union_all([_pyramid_stud(33.0, y, 3.6, 4.2, 7.2, 9.8) for y in (-20.0, 20.0)] + [_pyramid_stud(64.0, 0.0, 3.8, 4.2, 7.4, 10.2)])

    body = clip_flat_back_mm(union_all([mirror_x_union(loz_r + thorn_r), spindle, sp_rib, ctr_bez, ctr_gem]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=24.0, width=5.4, depth=1.7)
    body = apply_magnet_pocket(body, cx=0.0, cy=14.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=0.0, cy=-14.0, dia=8.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c034_h04_syndra_darkorb_filigree_armlet() -> mf.Manifold:
    """Curved Syndra/LeBlanc coiled dark-orb filigree armlet (`96 x 114 mm`, curved `r_horiz=46`)."""
    # Open-lattice double-coiled baroque armlet spirals embracing a high-relief floating dark sphere & tilted orbit halo!
    band_up = _ribbon_from_centerline([(-46.0, 26.0), (-22.0, 36.0), (0.0, 56.0), (22.0, 36.0), (46.0, 26.0)], [4.4, 5.4, 5.6, 5.4, 4.4], prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.2), n_s=64, n_u=20, name="sy_arm_u")
    band_dn = band_up.mirror([0.0, 1.0, 0.0])
    side_r = _ribbon_from_centerline([(44.0, 28.0), (48.0, 0.0), (44.0, -28.0)], [4.4, 5.8, 4.4], prof_baroque_keel(z_foot=2.2, z_peak_fn=8.8, sharpness=0.72), n_s=44, n_u=18, name="sy_arm_sr")
    # Sweeping inner S-filigree arms gripping the central orb (leaving 4 open openwork windows!)
    grip_r = _ribbon_from_centerline([(44.0, 12.0), (28.0, 6.0), (16.0, 0.0), (28.0, -6.0), (44.0, -12.0)], [3.8, 4.6, 5.4, 4.6, 3.8], prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=9.2, ridge_u=0.50), n_s=44, n_u=18, name="sy_arm_gr")

    # Central dramatic Dark-Sovereign orb hemisphere encircled by a double fluted planetary ring!
    orb_base = _beveled_poly(_poly_circle(0.0, 0.0, 22.0, 22.0, n=48), z_thick=5.4, bevel=1.2, bot_bevel=0.35, name="sy_ao_b")
    orb_ring = _sculpted_fluted_ring(0.0, 0.0, r_in=15.0, r_out=22.0, z_foot=3.2, z_rim_in=9.8, z_rim_out=10.2, z_floor=7.6, n_seg=56, n_u=20, name="sy_ao_r")
    orb_sphere = make_domed_bead_mm(0.0, 0.0, 15.4, 15.4, z_base=3.6, z_foot=8.6, z_peak=16.8, n_ang=32, n_rad=12)
    spire_t = _faceted_radial_spike(18.0, 56.0, 90.0, base_half_w=6.2, z_thick=6.2, z_peak=9.8)
    spire_b = spire_t.mirror([0.0, 1.0, 0.0])

    flat = clip_flat_back_mm(union_all([band_up, band_dn, mirror_x_union(side_r + grip_r), orb_base, orb_ring, orb_sphere, spire_t, spire_b]))
    brs = [
        _make_clean_underside_bridge(0.0, 38.0, tun_w=12.0, tun_h=2.6, length=8.8, axis="x", base_embed=1.3),
        _make_clean_underside_bridge(0.0, -38.0, tun_w=12.0, tun_h=2.6, length=8.8, axis="x", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=46.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c034_p01_blackrose_thorn_hairpin() -> mf.Manifold:
    stem = _ribbon_from_centerline([(0.0, -32.0), (2.0, -4.0), (-2.0, 18.0), (0.0, 33.0)], [2.6, 5.2, 4.0, 1.4], prof_baroque_keel(z_foot=2.0, z_peak_fn=7.6, sharpness=0.8), n_s=44, n_u=16, name="lb_p01_s")
    disc = _beveled_poly(_poly_circle(0.0, -10.0, 11.2, 11.2, n=36), z_thick=4.6, bevel=0.9, name="lb_p01_d")
    rose = _sculpted_rose_blossom(0.0, -10.0, r_outer=11.0, z_base=3.0, z_peak=9.4, n_outer=5, n_inner=4)
    body = clip_flat_back_mm(stem + disc + rose)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-6.0, length=24.0, width=5.6, depth=1.85, angle_deg=90.0)
    return _ground_manifold(body, center_xy=True)


def build_c034_p02_syndra_mini_orb_stud() -> mf.Manifold:
    ring = _sculpted_fluted_ring(0.0, 0.0, r_in=8.0, r_out=13.0, z_foot=1.8, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.8, n_seg=40, n_u=16, name="sy_p02_r")
    flr = _beveled_poly(_poly_circle(0.0, 0.0, 10.5, 10.5, n=32), z_thick=4.6, bevel=0.8, name="sy_p02_f")
    orb = make_domed_bead_mm(0.0, 0.0, 7.6, 7.6, z_base=3.0, z_foot=6.2, z_peak=10.6, n_ang=24, n_rad=8)
    body = clip_flat_back_mm(ring + flr + orb)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c034_p03_blackrose_diamond_clip() -> mf.Manifold:
    pts = _subdivide_polygon(_ensure_ccw(np.array([[0.0, 24.0], [-17.0, 0.0], [0.0, -24.0], [17.0, 0.0]])), 2.0)
    b = _beveled_poly(pts, z_thick=5.4, bevel=1.1, name="lb_p03_b")
    gem = _faceted_marquise_gem(0.0, 0.0, 4.4, 8.6, z_base=4.2, z_girdle=7.6, z_apex=10.4, name="lb_p03_g")
    body = clip_flat_back_mm(b + gem)
    body = apply_click_in_clip_slot(body, cx=0.0, cy=0.0, tang_w=6.6, tang_h=2.3, slot_depth_y=12.5, z_floor=1.25, open_dir="+y")
    return _ground_manifold(body, center_xy=True)


# ---------------------------------------------------------------------------
# C035: EZREAL — The Prodigal Explorer (Piltover PC Game Canon)
# ---------------------------------------------------------------------------
def build_c035_h01_ezreal_explorer_aviator_goggles() -> mf.Manifold:
    """
    Ezreal Open-Lens Piltover Brass Explorer Aviator Goggles (`166 x 64 mm`, curved `IPD = 64.0 mm`!).
    Distinct Explorer silhouette (`< 0.55` IoU vs Vi/Jinx/Aurora/Evelynn):
      - Stepped faceted-teardrop/octagonal brass ocular barrels centered at `X = ±32.0 mm` (`IPD = 64.0 mm` arc!)
      - Sweeping hooded leather-aviator brow visor eaves crowning both barrels + central brass hinge dial!
      - Wide flared winged strap-buckle ears extending to `X = ±84 mm` with vertical 16mm strap slots!
      - Raycast-verified **2/2 OPEN optical lens apertures (`0.0%` plugged)**!
    """
    def _teardrop_oct(cx: float, cy: float, rx: float, ry: float, scale: float = 1.0) -> np.ndarray:
        # Distinctive explorer aviator teardrop-hex aperture (wider brow top, gently swept lower-outer cheek!)
        raw = np.array([
            [-0.58 * rx, 0.96 * ry], [0.52 * rx, 0.96 * ry],
            [1.00 * rx, 0.36 * ry], [0.94 * rx, -0.44 * ry],
            [0.34 * rx, -1.00 * ry], [-0.46 * rx, -0.92 * ry],
            [-0.96 * rx, -0.28 * ry], [-0.94 * rx, 0.44 * ry],
        ], dtype=np.float64) * scale
        raw[:, 0] += cx
        raw[:, 1] += cy
        return _subdivide_polygon(_ensure_ccw(raw), max_edge=1.8)

    # Right ocular frame (mirrored to Left for exact X=0 symmetry at IPD=64.0mm!)
    oc_out_r = _teardrop_oct(32.0, -2.0, rx=24.0, ry=22.5, scale=1.0)
    oc_in_r = _teardrop_oct(32.0, -2.0, rx=16.2, ry=15.0, scale=1.0)
    cup_r = _beveled_poly(oc_out_r, z_thick=9.4, bevel=1.8, bot_bevel=0.45, name="ez_cup_r")
    cup_rim_r = _make_fluted_poly_welt(oc_out_r, ring_w=5.2, z_foot=6.4, z_rim_in=12.4, z_rim_out=12.8, z_floor=10.2, n_u=20, max_edge=1.8, name="ez_cup_rim")
    # Hooded explorer brow-visor overhang eave arching high across top of ocular cup (+Y = +22..+34!)
    eave_r = _ribbon_from_centerline(
        [(10.0, 18.0), (24.0, 29.0), (44.0, 31.0), (62.0, 22.0)],
        [4.4, 6.2, 5.8, 3.8],
        prof_acanthus_blade(z_foot_L=4.0, z_foot_R=3.6, z_peak_fn=14.6, ridge_u=0.35),
        n_s=44, n_u=20, name="ez_eave_r",
    )
    # Wide flared winged explorer side strap-buckle ear (X = +48..+92 mm) with 22mm strap slot & brass screws!
    ear_r = _beveled_poly(_subdivide_polygon(_ensure_ccw(np.array([
        [48.0, 18.0], [74.0, 26.0], [92.0, 14.0], [92.0, -18.0],
        [74.0, -28.0], [48.0, -18.0],
    ], dtype=np.float64)), 2.0), z_thick=7.4, bevel=1.4, bot_bevel=0.4, name="ez_ear_r")
    ear_slot_r = _beveled_slot_cutter(6.4, 24.0, -1.5, 12.0, flare=0.7, cx=78.0, cy=-2.0)
    screws_r = union_all([
        _slotted_brass_screw(58.0, 10.0, 2.8, 5.6, 10.0, slot_deg=25.0),
        _slotted_brass_screw(58.0, -12.0, 2.8, 5.6, 10.0, slot_deg=-25.0),
    ])

    # Central articulated brass hinged nose-bridge + mechanical explorer rangefinder dial at X=0!
    bridge = _beveled_poly(_subdivide_polygon(_ensure_ccw(np.array([
        [-16.0, 16.0], [16.0, 16.0], [15.0, 0.0], [8.0, -6.0], [-8.0, -6.0], [-15.0, 0.0],
    ], dtype=np.float64)), 1.8), z_thick=8.2, bevel=1.4, bot_bevel=0.4, name="ez_bridge")
    brow_bar = _ribbon_from_centerline([(-22.0, 19.0), (0.0, 24.0), (22.0, 19.0)], [3.8, 4.8, 3.8], prof_concave_fluted_band(z_foot=5.2, z_rim_in=12.4, z_rim_out=12.8, z_floor=9.8), n_s=44, n_u=18, name="ez_bbar")
    dial = _lathe_stepped_boss(0.0, 8.0, [(7.8, 5.4), (7.8, 11.4), (5.6, 13.4), (3.4, 14.0)], n_seg=32)
    dial_screw = _slotted_brass_screw(0.0, 8.0, 3.2, 11.4, 15.2, slot_deg=0.0)

    # Boolean-subtract deep oversized OPEN lens bores through the entire Z stack so BOTH lenses are 100% OPEN!
    lens_bore_r = _beveled_poly(oc_in_r, z_thick=32.0, bevel=0.35, z_base=-4.0, bot_bevel=0.0, name="ez_bore_r")
    goggles_flat = union_all([
        mirror_x_union(cup_r + cup_rim_r + eave_r + ear_r + screws_r),
        bridge, brow_bar, dial, dial_screw,
    ]) - mirror_x_union(lens_bore_r + ear_slot_r)
    goggles_flat = clip_flat_back_mm(goggles_flat)

    # 2 clean underside forehead-grip bridges strictly under the solid temple ears (never touching open lenses!)
    brs = [
        _make_clean_underside_bridge(-60.0, -1.0, tun_w=10.0, tun_h=2.6, length=8.8, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(60.0, -1.0, tun_w=10.0, tun_h=2.6, length=8.8, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([goggles_flat] + brs), r_horiz=79.0, r_vert=None, bridges=None, max_edge_mm=1.8)


def build_c035_h02_ezreal_nezuk_gauntlet_dorsal_plate() -> mf.Manifold:
    """Curved dramatic winged-falcon Shuriman Ne'Zuk runic gauntlet dorsal plate (`124 x 168 mm`, pierced conduits!)."""
    # Dramatic flared Shuriman falcon-wing dorsal shield with wide mid-wing fins (X=±64), narrow wrist waist, pierced conduit slots!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 84.0], [-22.0, 56.0], [-64.0, 50.0], [-52.0, 16.0],
        [-28.0, -12.0], [-26.0, -40.0], [-48.0, -64.0], [-18.0, -84.0],
        [0.0, -72.0], [18.0, -84.0], [48.0, -64.0], [26.0, -40.0],
        [28.0, -12.0], [52.0, 16.0], [64.0, 50.0], [22.0, 56.0],
    ], dtype=np.float64)), max_edge=2.5)
    base = _beveled_poly(outer, z_thick=5.6, bevel=1.4, bot_bevel=0.35, center_peak_add=0.8, name="ez_gnt_base")
    # Pierced Shuriman runic energy conduit windows inside the flared falcon wings!
    slot_r = _beveled_poly(np.array([[26.0, 36.0], [48.0, 40.0], [40.0, 16.0], [24.0, 16.0]]), z_thick=14.0, bevel=0.35, z_base=-1.5, bot_bevel=0.0, name="ez_gs")
    base = base - mirror_x_union(slot_r)

    wing_up_r = _ribbon_from_centerline([(8.0, 26.0), (32.0, 44.0), (58.0, 46.0), (44.0, 16.0)], [4.6, 6.2, 5.4, 3.2], prof_acanthus_blade(z_foot_L=3.6, z_foot_R=3.6, z_peak_fn=10.6, ridge_u=0.45), n_s=52, n_u=20, name="ez_gw1")
    knuckle_bar = _ribbon_from_centerline([(-42.0, -62.0), (-18.0, -76.0), (0.0, -64.0), (18.0, -76.0), (42.0, -62.0)], [4.2, 4.8, 5.2, 4.8, 4.2], prof_concave_fluted_band(z_foot=3.6, z_rim_in=9.4, z_rim_out=9.8, z_floor=7.4), n_s=64, n_u=20, name="ez_knk")
    spine_top = _ribbon_from_centerline([(0.0, 26.0), (0.0, 54.0), (0.0, 80.0)], [5.2, 4.8, 1.8], prof_baroque_keel(z_foot=3.8, z_peak_fn=10.8, sharpness=0.82), n_s=36, n_u=18, name="ez_sp_t")

    focus_ring = _sculpted_fluted_ring(0.0, 4.0, r_in=14.0, r_out=21.5, z_foot=3.8, z_rim_in=10.6, z_rim_out=11.0, z_floor=8.2, n_seg=60, n_u=22, name="ez_fr")
    core_gem = _faceted_emerald_gem(0.0, 4.0, 10.5, 13.5, z_base=5.4, z_girdle=10.4, z_table=14.4, name="ez_cg")
    mini_gem = make_faceted_diamond_gem_mm(0.0, -40.0, 6.2, 10.6, z_base=4.8, z_girdle=9.0, z_apex=12.6)

    flat = clip_flat_back_mm(union_all([base, mirror_x_union(wing_up_r), knuckle_bar, spine_top, focus_ring, core_gem, mini_gem]))
    brs = [
        _make_clean_underside_bridge(0.0, 42.0, tun_w=14.0, tun_h=3.0, length=9.8, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(0.0, -36.0, tun_w=14.0, tun_h=3.0, length=9.8, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c035_h03_ezreal_compass_belt_buckle() -> mf.Manifold:
    """Piltover openwork astrolabe-compass brass belt buckle (flat Z=0, `154 x 94 mm`, pierced quadrant dial!)."""
    # Sleek elongated twin strap-bar wings (X=±77) flanking an OPENWORK skeletal astrolabe compass ring + 4-pt star!
    wings = _beveled_poly(_ensure_ccw(np.array([
        [-77.0, 18.0], [-36.0, 20.0], [36.0, 20.0], [77.0, 18.0],
        [77.0, -18.0], [36.0, -20.0], [-36.0, -20.0], [-77.0, -18.0],
    ], dtype=np.float64)), z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="ez_cb_w")
    s_r = _beveled_slot_cutter(8.0, 24.0, -1.0, 11.0, flare=0.8, cx=58.0, cy=0.0)
    # Pierce the interior of the wings inside the compass ring so the compass dial is a true open astrolabe!
    inner_cut = _beveled_poly(_poly_circle(0.0, 0.0, 29.0, 29.0, n=56), z_thick=14.0, bevel=0.35, z_base=-1.5, bot_bevel=0.0, name="ez_cb_cut")
    wings = wings - (mirror_x_union(s_r) + inner_cut)

    bezel = _sculpted_fluted_ring(0.0, 0.0, r_in=28.0, r_out=38.0, z_foot=2.2, z_rim_in=10.2, z_rim_out=10.6, z_floor=8.0, n_seg=72, n_u=22, name="ez_cb_r")
    lugs = union_all([
        _chamfered_box(12.0, 16.0, 7.6, bevel=1.2, cx=0.0, cy=39.0, z0=0.0).rotate([0.0, 0.0, deg])
        for deg in (0.0, 90.0, 180.0, 270.0)
    ])
    # Openwork 4-point compass needle star spanning cleanly across the hollow astrolabe dial!
    needle = make_orthogonal_4pt_star_mm(0.0, 0.0, rx_arm=33.0, ry_top=33.0, ry_bot=33.0, vx_val=8.2, vy_val=8.2, z_base=0.0, z_skirt=5.6, z_valley=0.55*(5.6)+0.45*(12.4), z_apex=12.4, name="ez_cb_n")
    ticks = union_all([
        make_domed_bead_mm(33.0 * math.cos(math.radians(a)), 33.0 * math.sin(math.radians(a)), 2.2, 2.2, z_base=6.6, z_foot=9.2, z_peak=11.4, n_ang=16, n_rad=6)
        for a in range(0, 360, 30)
    ])
    cap = _slotted_brass_screw(0.0, 0.0, 5.4, 8.6, 13.8, slot_deg=45.0)
    wing_riv_r = union_all([_slotted_brass_screw(70.0, y, 2.6, 4.4, 8.6, slot_deg=15.0) for y in (-10.0, 10.0)])

    body = clip_flat_back_mm(union_all([wings, bezel, lugs, needle, ticks, cap, mirror_x_union(wing_riv_r)]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=26.0, width=5.4, depth=1.7)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground_manifold(body, center_xy=True)


def build_c035_h04_ezreal_satchel_brass_dring_clasp() -> mf.Manifold:
    """Heavy Piltover leather-satchel brass D-ring anchor clasp (flat Z=0, `78 x 128 mm`, 0 SI!)."""
    # Sleek elongated riveted explorer leather-satchel tab at top + cylindrical brass hinge barrel + large open D-ring below!
    plate_coarse = _ensure_ccw(np.array([
        [0.0, 66.0], [-22.0, 54.0], [-28.0, 28.0], [-24.0, 2.0],
        [24.0, 2.0], [28.0, 28.0], [22.0, 54.0],
    ], dtype=np.float64))
    plate = _beveled_poly(_subdivide_polygon(plate_coarse, max_edge=2.2), z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="ez_dr_pl")
    welt = _make_fluted_poly_welt(plate_coarse, ring_w=4.2, z_foot=3.8, z_rim_in=9.0, z_rim_out=9.4, z_floor=7.2, n_u=18, max_edge=2.2, name="ez_dr_w")

    # Explorer wing-crest emblem + 3 proud slotted brass rivets on upper anchor plate
    wing_r = _ribbon_from_centerline([(4.0, 32.0), (14.0, 39.0), (21.0, 36.0)], [3.0, 3.8, 1.6], prof_acanthus_blade(z_foot_L=4.6, z_foot_R=4.6, z_peak_fn=10.2, ridge_u=0.45), n_s=32, n_u=16, name="ez_dr_wr")
    ctr_gem = _faceted_emerald_gem(0.0, 32.0, 4.8, 7.2, z_base=4.8, z_girdle=9.0, z_table=12.4, name="ez_dr_g")
    rivs = union_all([
        _slotted_brass_screw(0.0, 52.0, 3.0, 4.8, 9.6, slot_deg=0.0),
        _slotted_brass_screw(-16.0, 14.0, 3.0, 4.8, 9.6, slot_deg=35.0),
        _slotted_brass_screw(16.0, 14.0, 3.0, 4.8, 9.6, slot_deg=-35.0),
    ])

    # Chunky horizontal brass hinge knuckle barrel at Y=0 + wide deep pierced open semicircular D-ring loop hanging down to Y=-60!
    barrel = _ribbon_from_centerline([(-38.0, 0.0), (0.0, 0.0), (38.0, 0.0)], [6.4, 7.2, 6.4], prof_concave_fluted_band(z_foot=1.8, z_rim_in=9.6, z_rim_out=9.8, z_floor=7.4), n_s=48, n_u=20, name="ez_dr_bar")
    dring_c = [(36.0 * math.cos(a), -12.0 + 46.0 * math.sin(a)) for a in np.linspace(math.radians(-180.0), math.radians(0.0), 23)]
    dring = _ribbon_from_centerline(dring_c, [5.4] * len(dring_c), prof_concave_fluted_band(z_foot=1.8, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.2), n_s=72, n_u=22, name="ez_dr_loop")
    # Vertical stub legs smoothly joining D-ring ends into hinge barrel
    leg_r = _chamfered_box(10.8, 16.0, 7.6, bevel=1.2, cx=36.0, cy=-6.0, z0=0.0)

    body = clip_flat_back_mm(union_all([plate, welt, mirror_x_union(wing_r + leg_r), ctr_gem, rivs, barrel, dring]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=30.0, length=26.0, width=5.4, depth=1.7)
    body = apply_magnet_pocket(body, cx=0.0, cy=30.0, dia=8.2, depth=2.1)
    return _ground_manifold(body, center_xy=True)


def build_c035_p01_ezreal_collar_wing_pin() -> mf.Manifold:
    w_r = _ribbon_from_centerline([(0.0, 0.0), (12.0, 8.0), (22.0, 6.0), (14.0, -6.0)], [4.2, 5.4, 3.6, 2.4], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8, ridge_u=0.45), n_s=36, n_u=16, name="ez_p01_w")
    ctr = _beveled_poly(_poly_circle(0.0, 0.0, 9.5, 9.5, n=28), z_thick=5.4, bevel=1.0, name="ez_p01_c")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, rx_arm=7.2, ry_top=7.2, ry_bot=7.2, vx_val=2.4, vy_val=2.4, z_base=4.2, z_skirt=6.6, z_valley=0.55*(6.6)+0.45*(9.4), z_apex=9.4, name="ez_p01_s")
    body = clip_flat_back_mm(ctr + mirror_x_union(w_r) + star)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=22.0, width=5.0, depth=1.6)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c035_p02_ezreal_satchel_slide() -> mf.Manifold:
    b = _beveled_poly(_poly_rounded_rect(42.0, 32.0, 5.0, n_arc=6), z_thick=5.8, bevel=1.1, name="ez_p02_b")
    s1 = _beveled_slot_cutter(6.0, 22.0, -1.0, 9.0, flare=0.65, cx=-11.5, cy=0.0)
    s2 = _beveled_slot_cutter(6.0, 22.0, -1.0, 9.0, flare=0.65, cx=11.5, cy=0.0)
    bar = _chamfered_box(7.2, 28.0, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=5.2)
    sc = _slotted_brass_screw(0.0, 0.0, 3.2, 6.2, 9.2, slot_deg=90.0)
    return _ground_manifold(clip_flat_back_mm((b - (s1 + s2)) + bar + sc), center_xy=True)


def build_c035_p03_ezreal_shuriman_charm() -> mf.Manifold:
    disc = _beveled_poly(_poly_circle(0.0, -2.0, 15.5, 15.5, n=40), z_thick=5.2, bevel=1.1, name="ez_p03_d")
    ring = _sculpted_fluted_ring(0.0, -2.0, r_in=9.0, r_out=14.5, z_foot=3.6, z_rim_in=7.8, z_rim_out=8.0, z_floor=6.0, n_seg=40, n_u=16, name="ez_p03_r")
    star = make_radial_star_mm(0.0, -2.0, n_points=8, r_outer_even=9.0, r_outer_odd=6.2, r_valley=3.4, z_base=3.8, z_skirt=6.2, z_valley=7.0, z_apex=9.8, name="ez_p03_s")
    eye = make_jump_ring_eyelet(0.0, 17.0, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=36)
    body = clip_flat_back_mm(disc + ring + star + eye)
    body = apply_magnet_pocket(body, cx=0.0, cy=-2.0, dia=6.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


# ---------------------------------------------------------------------------
# C036: SONA & SORAKA — Demacia / Targon (PC Game Canon)
# ---------------------------------------------------------------------------
def build_c036_h01_soraka_crescentstar_cosmic_circlet() -> mf.Manifold:
    """Curved Soraka crescent-star cosmic forehead circlet (`158 x 78 mm`, curved `r_horiz=82`, open horn cradle!)."""
    # Graceful open-U Targonian brow band with an upturned crescent horn-cradle arch framing Soraka's unicorn horn!
    band_r = _ribbon_from_centerline(
        [(10.0, -14.0), (26.0, -8.0), (52.0, -4.0), (78.0, 4.0)],
        [5.2, 5.4, 4.6, 2.8],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.4),
        n_s=52, n_u=20, name="sr_circ_b",
    )
    # Upturned open crescent horn-cradle centered at (0, 2) embracing the base of Soraka's flagged horn!
    cradle = _sculpted_crescent_arc(0.0, 8.0, radius=24.0, deg_start=-168.0, deg_end=-12.0, hw_max=6.6, hw_tip=1.8, z_foot=2.0, z_peak=9.8, n_s=64, n_u=22, name="sr_cradle")
    # Sweeping celestial star-scroll temple wing arms rising above the brow band!
    scroll_r = _ribbon_from_centerline(
        [(20.0, 2.0), (42.0, 20.0), (66.0, 32.0), (78.0, 24.0)],
        [4.2, 5.8, 4.6, 1.5],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=9.2, ridge_u=0.45),
        n_s=48, n_u=20, name="sr_scroll",
    )
    # Proud 4-point celestial Targonian stars & astral marquise gems along circlet!
    star_ctr = make_orthogonal_4pt_star_mm(0.0, -16.0, rx_arm=14.0, ry_top=19.0, ry_bot=19.0, vx_val=5.0, vy_val=5.0, z_base=2.6, z_skirt=6.4, z_valley=0.55*(6.4)+0.45*(11.6), z_apex=11.6, name="sr_st_c")
    star_side_r = make_orthogonal_4pt_star_mm(46.0, 12.0, rx_arm=9.5, ry_top=12.5, ry_bot=12.5, vx_val=3.4, vy_val=3.4, z_base=2.4, z_skirt=5.8, z_valley=0.55*(5.8)+0.45*(10.2), z_apex=10.2, name="sr_st_s")
    gem_side_r = _faceted_marquise_gem(26.0, -8.0, 3.6, 6.2, z_base=3.4, z_girdle=7.4, z_apex=10.6, rot_deg=-20.0, name="sr_gm_s")
    beads_r = union_all([make_domed_bead_mm(x, y, 2.4, 2.4, z_base=2.8, z_foot=5.8, z_peak=8.4, n_ang=18, n_rad=6) for (x, y) in [(14.0, -14.0), (36.0, -6.0), (62.0, 0.0)]])

    flat = clip_flat_back_mm(union_all([mirror_x_union(band_r + scroll_r + star_side_r + gem_side_r + beads_r), cradle, star_ctr]))
    brs = [
        _make_clean_underside_bridge(-48.0, -4.0, tun_w=10.4, tun_h=2.5, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(0.0, -16.0, tun_w=10.4, tun_h=2.5, length=8.8, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(48.0, -4.0, tun_w=10.4, tun_h=2.5, length=8.8, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=82.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c036_h02_sona_etwahl_filigree_hairwing() -> mf.Manifold:
    """Sona Etwahl golden filigree swept musical hair-wing ornament (flat Z=0, `70 x 134 mm`, asymmetric!)."""
    # Dramatic vertical harp-scroll wing flaring gracefully to the right (+X) with 4 tiered Etwahl feather plumes!
    spine = _ribbon_from_centerline(
        [(-14.0, -62.0), (-22.0, -16.0), (-18.0, 28.0), (-2.0, 64.0)],
        [4.8, 7.6, 7.0, 1.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.8),
        n_s=64, n_u=22, name="sn_hw_sp",
    )
    # 4 tiered flowing musical-harp feather plumes sweeping off the right flank (+X) with open gaps between plumes!
    f1 = _ribbon_from_centerline([(-14.0, 26.0), (10.0, 46.0), (34.0, 56.0), (42.0, 44.0)], [4.6, 6.4, 5.2, 1.4], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=9.6, ridge_u=0.45), n_s=48, n_u=20, name="sn_f1")
    f2 = _ribbon_from_centerline([(-16.0, 6.0), (12.0, 20.0), (36.0, 24.0), (44.0, 12.0)], [4.4, 6.0, 4.8, 1.4], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=9.2, ridge_u=0.45), n_s=48, n_u=20, name="sn_f2")
    f3 = _ribbon_from_centerline([(-18.0, -14.0), (8.0, -6.0), (28.0, -6.0), (34.0, -18.0)], [4.2, 5.4, 4.2, 1.4], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.8, ridge_u=0.45), n_s=44, n_u=18, name="sn_f3")
    f4 = _ribbon_from_centerline([(-16.0, -36.0), (4.0, -34.0), (18.0, -40.0), (16.0, -52.0)], [3.8, 4.8, 3.6, 1.3], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.4, ridge_u=0.45), n_s=40, n_u=18, name="sn_f4")

    # Ornate curved Etwahl bass-clef base knot & faceted sapphire-teal marquise jewel!
    knot = _beveled_poly(_poly_circle(-14.0, -32.0, 14.5, 18.0, n=40), z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="sn_hw_k")
    gem = _faceted_marquise_gem(-14.0, -32.0, 5.8, 9.6, z_base=4.2, z_girdle=8.8, z_apex=12.6, name="sn_hw_g")
    beads = union_all([make_domed_bead_mm(x, y, 2.4, 2.4, z_base=3.4, z_foot=6.8, z_peak=9.6, n_ang=18, n_rad=6) for (x, y) in [(-18.0, 4.0), (-16.0, 24.0), (-10.0, 42.0)]])

    body = clip_flat_back_mm(union_all([spine, f1, f2, f3, f4, knot, gem, beads]))
    body = apply_brooch_pin_channel(body, cx=-14.0, cy=-16.0, length=34.0, width=5.6, depth=1.85, angle_deg=90.0)
    body = apply_magnet_pocket(body, cx=-14.0, cy=-32.0, dia=6.2, depth=2.0)
    return _ground_manifold(body, center_xy=True)


def build_c036_h03_sona_doubleclef_chest_clasp() -> mf.Manifold:
    """Sona mirrored double-clef musical harp chest clasp (flat Z=0, `122 x 96 mm`)."""
    # Two symmetrical baroque S-scroll treble-clef volutes mirroring each other around a pierced lyre heart!
    clef_r = _ribbon_from_centerline(
        [(6.0, -42.0), (24.0, -46.0), (48.0, -32.0), (58.0, -6.0), (42.0, 24.0), (54.0, 44.0), (30.0, 46.0), (14.0, 26.0), (26.0, 6.0)],
        [3.6, 5.2, 6.2, 6.4, 5.8, 5.0, 4.4, 3.8, 2.6],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.8),
        n_s=84, n_u=22, name="sn_clef_r",
    )
    # Inner harmonic lyre-string bridge bars + central vertical celestial harp spine!
    bar_t = _ribbon_from_centerline([(-38.0, 22.0), (0.0, 30.0), (38.0, 22.0)], [3.6, 4.8, 3.6], prof_baroque_keel(z_foot=2.4, z_peak_fn=8.8, sharpness=0.72), n_s=44, n_u=18, name="sn_ly_t")
    bar_b = _ribbon_from_centerline([(-36.0, -20.0), (0.0, -28.0), (36.0, -20.0)], [3.6, 4.8, 3.6], prof_baroque_keel(z_foot=2.4, z_peak_fn=8.8, sharpness=0.72), n_s=44, n_u=18, name="sn_ly_b")
    core_plate = _beveled_poly(np.array([[0.0, 36.0], [-20.0, 12.0], [-18.0, -14.0], [0.0, -36.0], [18.0, -14.0], [20.0, 12.0]]), z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="sn_cl_core")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 21.0, 9.8, 15.0, 5.6, 8.8, z_base=3.4, z_skirt=7.6, z_ridge=12.0, z_groove=9.2)
    gem = _faceted_marquise_gem(0.0, 0.0, 5.4, 9.0, z_base=5.8, z_girdle=10.0, z_apex=13.8, name="sn_cl_gem")
    beads_r = union_all([make_domed_bead_mm(x, y, 3.0, 3.0, z_base=3.0, z_foot=6.8, z_peak=9.8, n_ang=18, n_rad=7) for (x, y) in [(48.0, -6.0), (36.0, 42.0), (34.0, -36.0)]])

    body = clip_flat_back_mm(union_all([mirror_x_union(clef_r + beads_r), bar_t, bar_b, core_plate, bez, gem]))
    body = apply_brooch_pin_channel(body, cx=0.0, cy=0.0, length=30.0, width=5.6, depth=1.8)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    body = apply_recessed_stitch_tunnel(body, cx=-12.0, cy=-18.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    body = apply_recessed_stitch_tunnel(body, cx=12.0, cy=-18.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


def build_c036_h04_sonasoraka_celestial_starscroll_wrist_cuff() -> mf.Manifold:
    """Curved open-filigree celestial lyre-and-crescent wrist lace cuff (`96 x 118 mm`, open moon-arch cutouts!)."""
    # Graceful open-lattice vertical lyre-and-crescent lace cuff: two mirrored S-scroll harp borders framing a floating 6-pt starburst!
    scroll_r = _ribbon_from_centerline(
        [(0.0, 56.0), (16.0, 44.0), (42.0, 46.0), (48.0, 14.0), (36.0, 0.0), (48.0, -14.0), (42.0, -46.0), (16.0, -44.0), (0.0, -56.0)],
        [4.2, 5.0, 5.4, 5.6, 4.8, 5.6, 5.4, 5.0, 4.2],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.6),
        n_s=88, n_u=22, name="ss_cf_scr",
    )
    # Two horizontal celestial crescent-spoke arms anchoring the floating 6-point Soraka starburst across the open lace core!
    spoke_h = _ribbon_from_centerline([(-38.0, 0.0), (0.0, 0.0), (38.0, 0.0)], [4.2, 6.2, 4.2], prof_baroque_keel(z_foot=2.2, z_peak_fn=8.8, sharpness=0.72), n_s=44, n_u=18, name="ss_cf_sh")
    spoke_v = _ribbon_from_centerline([(0.0, -52.0), (0.0, 0.0), (0.0, 52.0)], [4.2, 6.2, 4.2], prof_baroque_keel(z_foot=2.2, z_peak_fn=8.8, sharpness=0.72), n_s=48, n_u=18, name="ss_cf_sv")
    star_ctr = make_radial_star_mm(0.0, 0.0, n_points=6, r_outer_even=24.0, r_outer_odd=16.5, r_valley=8.4, z_base=2.2, z_skirt=6.8, z_valley=8.2, z_apex=13.0, name="ss_cf_st")
    ctr_gem = make_domed_bead_mm(0.0, 0.0, 6.6, 6.6, z_base=6.4, z_foot=10.4, z_peak=14.0, n_ang=24, n_rad=8)
    beads_r = union_all([make_domed_bead_mm(x, y, 2.8, 2.8, z_base=3.0, z_foot=6.4, z_peak=9.2, n_ang=18, n_rad=6) for (x, y) in [(44.0, 22.0), (44.0, -22.0), (36.0, 0.0)]])

    flat = clip_flat_back_mm(union_all([mirror_x_union(scroll_r + beads_r), spoke_h, spoke_v, star_ctr, ctr_gem]))
    brs = [
        _make_clean_underside_bridge(0.0, 44.0, tun_w=12.0, tun_h=2.6, length=8.8, axis="x", base_embed=1.3),
        _make_clean_underside_bridge(0.0, -44.0, tun_w=12.0, tun_h=2.6, length=8.8, axis="x", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=41.0, r_vert=None, bridges=None, max_edge_mm=1.9)


def build_c036_p01_sona_ribbon_finial() -> mf.Manifold:
    leaf = _ribbon_from_centerline([(0.0, 14.0), (0.0, -4.0), (0.0, -22.0)], [6.8, 10.6, 1.4], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.2, ridge_u=0.50), n_s=40, n_u=18, name="sn_p01_l")
    eye = make_jump_ring_eyelet(0.0, 18.0, outer_r=5.8, hole_r=2.6, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=36)
    gem = _faceted_marquise_gem(0.0, -2.0, 3.6, 6.6, z_base=4.0, z_girdle=7.2, z_apex=9.8, name="sn_p01_g")
    return _ground_manifold(clip_flat_back_mm(leaf + eye + gem), center_xy=True)


def build_c036_p02_soraka_starlight_hairpin() -> mf.Manifold:
    cresc = _sculpted_crescent_arc(0.0, 2.0, radius=13.0, deg_start=-150.0, deg_end=30.0, hw_max=4.2, hw_tip=1.2, z_foot=1.8, z_peak=7.2, n_s=44, n_u=16, name="sr_p02_c")
    star = make_orthogonal_4pt_star_mm(3.0, 4.0, rx_arm=10.5, ry_top=14.0, ry_bot=14.0, vx_val=3.8, vy_val=3.8, z_base=0.0, z_skirt=4.8, z_valley=0.55*(4.8)+0.45*(9.2), z_apex=9.2, name="sr_p02_s")
    stem = _ribbon_from_centerline([(0.0, -8.0), (0.0, -26.0)], [3.8, 1.6], prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.75), n_s=24, n_u=14, name="sr_p02_st")
    body = clip_flat_back_mm(cresc + star + stem)
    body = apply_brooch_pin_channel(body, cx=0.0, cy=-6.0, length=20.0, width=5.6, depth=1.85, angle_deg=90.0)
    return _ground_manifold(body, center_xy=True)


def build_c036_p03_soraka_sash_crescent_stud() -> mf.Manifold:
    b = _beveled_poly(_poly_circle(0.0, 0.0, 13.5, 13.5, n=40), z_thick=4.8, bevel=1.0, name="sr_p03_b")
    cresc = _sculpted_crescent_arc(0.0, 0.0, radius=7.5, deg_start=-160.0, deg_end=20.0, hw_max=3.2, hw_tip=1.0, z_foot=3.4, z_peak=8.2, n_s=36, n_u=14, name="sr_p03_c")
    star = make_orthogonal_4pt_star_mm(3.0, 2.0, rx_arm=5.5, ry_top=5.5, ry_bot=5.5, vx_val=2.0, vy_val=2.0, z_base=3.4, z_skirt=6.2, z_valley=0.55*(6.2)+0.45*(9.2), z_apex=9.2, name="sr_p03_s")
    body = clip_flat_back_mm(b + cresc + star)
    body = apply_magnet_pocket(body, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.8, axis="x")
    return _ground_manifold(body, center_xy=True)


# ===========================================================================
# 4. MASTER BATCH 3 CHAMPION SPECS (`C027`–`C036`, 10 Champions, 71 STLs)
# ===========================================================================
def get_b3_champion_specs() -> list[dict[str, Any]]:
    return [
        # --- C027 Garen ---
        {
            "code": "C027", "slug": "Garen", "name": "Garen (The Might of Demacia)",
            "palette": ["#D8B24E", "#244A8E"],
            "plate_groups": [("main", "Demacian Gilded Gorget & Shoulder Rim-Guards", "#D8B24E", 1), ("accent", "Royal Steel Vambraces, Waist Buckle & Hardware", "#244A8E", 2)],
            "notes": "Original PC Game Canon Garen cosplay accessory kit featuring his curved Demacian winged-sword gorget crest, arched C-horseshoe lion-plume & sunburst heavy shoulder rim-guards, stepped-chevron armored waist buckle, curved riveted steel vambrace armor plates, winged tabard pins, greave strap buckles, and gilded cape rivets.",
            "parts": [
                {"id": "H01", "slug": "Demacian_WingedSword_Gorget_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Upper Chest / Collar Gorget", "mount": "2x curved underside 12mm collar strap bridges", "plate_group": "main", "builder": build_c027_h01_garen_winged_sword_gorget_crest},
                {"id": "H02", "slug": "Demacian_LionPlume_Sunburst_Shoulder_RimGuard_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Pauldron Upper Rim Guards L/R", "mount": "2x curved underside 16mm pauldron harness bridges", "plate_group": "main", "builder": build_c027_h02_garen_lionplume_sunburst_shoulder_rimguard},
                {"id": "H03", "slug": "Demacian_SteppedChevron_Armored_Waist_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Armored Waist Belt Center", "mount": "Dual 28mm beveled belt slots + flush rear 32mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "accent", "builder": build_c027_h03_garen_stepped_chevron_waist_buckle},
                {"id": "H04", "slug": "Demacian_Riveted_Steel_Vambrace_Plate_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms L/R (Vambrace Shields)", "mount": "2x curved underside 14mm forearm strap bridges", "plate_group": "accent", "builder": build_c027_h04_garen_riveted_steel_vambrace_plate},
                {"id": "P01", "slug": "Demacian_Tunic_Tabard_Pin", "qty": 4, "curved": False, "symmetric": True, "zone": "Blue Tabard & Collar Trim", "mount": "Flush rear 22mm brooch pin bay + Ø6.2mm magnet pocket", "plate_group": "accent", "builder": build_c027_p01_garen_tabard_pin},
                {"id": "P02", "slug": "Demacian_Greave_Buckle_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Boot & Greave Straps", "mount": "Integrated dual 22mm beveled strap slots (slip-on)", "plate_group": "accent", "builder": build_c027_p02_garen_greave_buckle},
                {"id": "P03", "slug": "Demacian_Cape_Shoulder_Rivet", "qty": 6, "curved": False, "symmetric": True, "zone": "Armor Flanges & Cape Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c027_p03_garen_cape_rivet},
            ],
            "flagged": [],
        },
        # --- C028 Darius ---
        {
            "code": "C028", "slug": "Darius", "name": "Darius (The Hand of Noxus)",
            "palette": ["#2E323A", "#A61C28"],
            "plate_groups": [("main", "Noxian Forged Dark-Iron Shoulder & Clasp", "#2E323A", 1), ("accent", "Trifarian Blood-Crimson Buckle & Elbows", "#A61C28", 2)],
            "notes": "Original PC Game Canon Darius cosplay accessory kit featuring his asymmetrical spiked dark-iron curved war-shoulder fang crest, double-bearded Trifarix axe-head angular belt buckle, crimson-cape triple-fang collar clasp, curved notched brutalist elbow guards, pyramid iron armor studs, forged cape chain links, and greave fang clips.",
            "parts": [
                {"id": "H01", "slug": "Noxian_Spiked_WarShoulder_FangCrest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Right War-Shoulder (Asymmetric Spikes)", "mount": "2x curved underside 16mm heavy harness strap bridges", "plate_group": "main", "builder": build_c028_h01_darius_spiked_war_shoulder_fang_crest},
                {"id": "H02", "slug": "Trifarix_AxeHead_Angular_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Heavy Waist Belt Center", "mount": "Dual 34mm beveled belt slots + flush rear 32mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "accent", "builder": build_c028_h02_darius_trifarix_axehead_belt_buckle},
                {"id": "H03", "slug": "Noxian_CrimsonCape_TripleFang_Collar_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Crimson Cape Collar Anchor", "mount": "Flush rear 34mm brooch pin bay + 2x Ø8.2mm magnets + stitch tunnel", "plate_group": "main", "builder": build_c028_h03_darius_triplefang_collar_clasp},
                {"id": "H04", "slug": "Noxian_Notched_Brutalist_Elbow_Guard_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Elbows L/R", "mount": "2x curved underside 14mm elastic elbow bridges", "plate_group": "accent", "builder": build_c028_h04_darius_notched_brutalist_elbow_guard},
                {"id": "P01", "slug": "Noxian_Spiked_Armor_Stud", "qty": 8, "curved": False, "symmetric": True, "zone": "Chestplate, Belt & Gauntlets", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c028_p01_darius_spiked_stud},
                {"id": "P02", "slug": "Trifarix_Cape_Chain_Link", "qty": 6, "curved": False, "symmetric": True, "zone": "Shoulder-to-Cape Chain Rig", "mount": "Interlocking beveled chain link (slip-on)", "plate_group": "main", "builder": build_c028_p02_darius_cape_chain_link},
                {"id": "P03", "slug": "Noxian_Greave_Fang_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Greave & Boot Flaps", "mount": "Hidden rear click-in collar/fabric pinch-clip slot", "plate_group": "accent", "builder": build_c028_p03_darius_greave_fang_clip},
            ],
            "flagged": [],
        },
        # --- C029 Irelia ---
        {
            "code": "C029", "slug": "Irelia", "name": "Irelia (The Blade Dancer — Ionia)",
            "palette": ["#D8B464", "#9E2238"],
            "plate_groups": [("main", "Ionian Temple-Gold Crown & Blades", "#D8B464", 1), ("accent", "Placidium Crimson Brooch & Obi Tassels", "#9E2238", 2)],
            "notes": "Original PC Game Canon Irelia cosplay accessory kit featuring her curved floating 6-leaf lotus-blade headband crown (MW_66 wig-clip rig), pierced Placidium diamond-lotus bodice brooch, curved open-center twin-blade forearm ornaments, sculpted 3-drop Ionian tassel obi clasp, floating-blade hairpins, lotus sash studs, and ribbon tassel caps.",
            "parts": [
                {"id": "H01", "slug": "Ionian_6Leaf_LotusBlade_HairCrown_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Crown / Headband Crest", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges", "plate_group": "main", "builder": build_c029_h01_irelia_6leaf_lotusblade_haircrown},
                {"id": "H02", "slug": "Placidium_Diamond_Lotus_Bodice_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Bodice / Sternum Center", "mount": "Flush rear 28mm brooch pin bay + Ø8.2mm magnet + 2 stitch tunnels", "plate_group": "accent", "builder": build_c029_h02_irelia_placidium_lotus_bodice_brooch},
                {"id": "H03", "slug": "Ionian_TwinBlade_Forearm_Ornament_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms L/R", "mount": "2x curved underside 12mm elastic arm-strap bridges", "plate_group": "main", "builder": build_c029_h03_irelia_twinblade_forearm_ornament},
                {"id": "H04", "slug": "Ionian_Sculpted_Tassel_Obi_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Obi Sash Center", "mount": "Flush rear 34mm brooch pin bay + 2x Ø8.2mm magnet pockets", "plate_group": "accent", "builder": build_c029_h04_irelia_sculpted_tassel_obi_clasp},
                {"id": "P01", "slug": "Ionian_FloatingBlade_Hairpin", "qty": 4, "curved": False, "symmetric": True, "zone": "Side Locks & Hair Accents", "mount": "Flush rear recessed hair-clip pass-through tunnel", "plate_group": "main", "builder": build_c029_p01_irelia_blade_hairpin},
                {"id": "P02", "slug": "Placidium_Lotus_Sash_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Bodice & Obi Ribbon Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c029_p02_irelia_lotus_stud},
                {"id": "P03", "slug": "Ionian_Ribbon_Tassel_Cap", "qty": 4, "curved": False, "symmetric": True, "zone": "Flowing Silk Scarf & Sash Ends", "mount": "Top reinforced jump-ring eyelet (slip-on pendant)", "plate_group": "main", "builder": build_c029_p03_irelia_tassel_cap},
            ],
            "flagged": [],
        },
        # --- C030 Riven ---
        {
            "code": "C030", "slug": "Riven", "name": "Riven (The Exile — Noxus / Ionia)",
            "palette": ["#6E786E", "#48B884"],
            "plate_groups": [("main", "Weathered Runic Stone-Iron Pauldron & Brace", "#6E786E", 1), ("accent", "Broken-Blade Jade Pommel & Cross-Buckle", "#48B884", 2)],
            "notes": "Original PC Game Canon Riven cosplay accessory kit featuring her asymmetrical heavy chipped-stone & dark-iron curved single exiled pauldron, shattered broken-rune pommel belt clasp, diagonal X-strapped exile cross-buckle, asymmetrical notched curved forearm brace, runic cord toggles, bandage wrap strap keepers, and chipped boot clasps.",
            "parts": [
                {"id": "H01", "slug": "Exile_ChippedStone_Single_Pauldron_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Left Shoulder (Iconic Single Exile Pauldron)", "mount": "2x curved underside 16mm heavy harness strap bridges", "plate_group": "main", "builder": build_c030_h01_riven_chippedstone_single_pauldron},
                {"id": "H02", "slug": "Exile_BrokenRune_Pommel_Belt_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Waist Sash / Sword-Pommel Clasp", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnet pockets", "plate_group": "accent", "builder": build_c030_h02_riven_brokenrune_pommel_belt_clasp},
                {"id": "H03", "slug": "Exile_Strapped_Cross_Harness_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Waist X-Strap Harness", "mount": "4x angled 22mm beveled strap slots + flush rear 28mm brooch bay + Ø8.2mm magnet", "plate_group": "accent", "builder": build_c030_h03_riven_strapped_cross_buckle},
                {"id": "H04", "slug": "Exile_Asymmetrical_Notched_Forearm_Brace_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Left Forearm Guard", "mount": "2x curved underside 14mm elastic forearm bridges", "plate_group": "main", "builder": build_c030_h04_riven_notched_forearm_brace},
                {"id": "P01", "slug": "Exile_Runic_Belt_Toggle", "qty": 4, "curved": False, "symmetric": True, "zone": "Tunic & Hip Wrap Lacing", "mount": "Twin Ø3.7mm cord-loop bores + flush rear stitch tunnel", "plate_group": "accent", "builder": build_c030_p01_riven_runic_toggle},
                {"id": "P02", "slug": "Exile_Wrap_Strap_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Leather Harness & Bandage Wraps", "mount": "Rear 26.5x4.2mm pass-through strap tunnel (slip-on)", "plate_group": "main", "builder": build_c030_p02_riven_strap_keeper},
                {"id": "P03", "slug": "Exile_Chipped_Boot_Clasp", "qty": 2, "curved": False, "symmetric": False, "zone": "Wrapped Boots L/R", "mount": "Hidden rear click-in boot-cuff pinch-clip slot", "plate_group": "main", "builder": build_c030_p03_riven_boot_clasp},
            ],
            "flagged": [],
        },
        # --- C031 Samira ---
        {
            "code": "C031", "slug": "Samira", "name": "Samira (The Desert Rose — Noxus / Shurima)",
            "palette": ["#C8923E", "#8A1E2C"],
            "plate_groups": [("main", "Shuriman Desert-Brass Eyepatch & Buckles", "#C8923E", 1), ("accent", "Noxian Crimson Rose Medallion & Studs", "#8A1E2C", 2)],
            "notes": "Original PC Game Canon Samira cosplay accessory kit featuring her adult mannequin-contoured unilateral studded leather-and-brass RIGHT-eye curved eyepatch (IPD=64mm verified 0.00 mm² eye intrusion & 0.0000 mm front poke; H01a Rigged exact +2 genus & H01b Clean display shell), Desert Rose 8-point compass-star belt medallion, winged twin-holster brass strap buckles, curved Shuriman filigree wrist cuffs, bandolier rose studs, holster D-ring keepers, and boot spur buckles.",
            "parts": [
                {"id": "H01a", "slug": "DesertRose_Studded_Eyepatch_Rigged_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "expected_n_bridges": 2, "zone": "Right Eye Orbit (IPD=64mm Mannequin Fitted)", "mount": "2x pre-slotted 9.2mm underside elastic strap bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c031_h01_samira_studded_eyepatch(with_rig=True)},
                {"id": "H01b", "slug": "DesertRose_Studded_Eyepatch_Clean_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": False, "optional_clean": True, "needs_supports": True, "zone": "Right Eye Orbit (Clean Display Shell)", "mount": "Clean smooth underside (no bridges; custom leather strap or display)", "plate_group": "main", "builder": lambda: build_c031_h01_samira_studded_eyepatch(with_rig=False)},
                {"id": "H02", "slug": "DesertRose_CompassStar_Belt_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Belt Center Rose", "mount": "Flush rear 34mm brooch pin bay + 2x Ø8.2mm magnets + 2 stitch tunnels", "plate_group": "accent", "builder": build_c031_h02_samira_desertrose_compass_medallion},
                {"id": "H03", "slug": "DesertRose_TwinHolster_Brass_Strap_Buckle", "qty": 2, "hero": True, "curved": False, "symmetric": True, "zone": "Dual Pistol Holster & Hip Belts", "mount": "Dual 32mm beveled belt slots + flush rear 24mm brooch bay + 2x Ø6.2mm magnets", "plate_group": "main", "builder": build_c031_h03_samira_twinholster_brass_buckle},
                {"id": "H04", "slug": "Shuriman_Filigree_Wrist_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists L/R", "mount": "2x curved underside 12mm elastic wrist-strap bridges", "plate_group": "main", "builder": build_c031_h04_samira_shuriman_filigree_wrist_cuff},
                {"id": "P01", "slug": "Mercenary_Brass_Bandolier_Stud", "qty": 8, "curved": False, "symmetric": False, "zone": "Bandolier, Jacket & Holsters", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c031_p01_samira_bandolier_stud},
                {"id": "P02", "slug": "DesertRose_Holster_DRing_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Thigh & Hip Holster Straps", "mount": "Integrated 24mm belt slot + lower D-ring loop (slip-on)", "plate_group": "main", "builder": build_c031_p02_samira_holster_dring},
                {"id": "P03", "slug": "Shuriman_Boot_Spur_Buckle", "qty": 2, "curved": False, "symmetric": False, "zone": "Mercenary Boots L/R", "mount": "Integrated dual 22mm beveled strap slots (slip-on)", "plate_group": "main", "builder": build_c031_p03_samira_boot_spur_buckle},
            ],
            "flagged": [],
        },
        # --- C032 Fiora ---
        {
            "code": "C032", "slug": "Fiora", "name": "Fiora (The Grand Duelist — House Laurent, Demacia)",
            "palette": ["#E2C068", "#9E245C"],
            "plate_groups": [("main", "House Laurent Gilded Gold Filigree", "#E2C068", 1), ("accent", "Royal Duelist Magenta Cape & Jewels", "#9E245C", 2)],
            "notes": "Original PC Game Canon Fiora cosplay accessory kit featuring her House Laurent asymmetric rose-and-rapier gilded lapel crest, sweeping diagonal asymmetric royal-cape curved shoulder clasp, slender filigree fleur-de-lis duelist corset buckle, curved scalloped fencing-bell wrist-guard cuffs, fleur lapel pins, rose uniform buttons, and boot filigree clips.",
            "parts": [
                {"id": "H01", "slug": "HouseLaurent_RoseAndRapier_Lapel_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Chest / Jacket Lapel Crest", "mount": "Flush rear 30mm brooch pin bay + 2x Ø8.2mm magnets + stitch tunnel", "plate_group": "main", "builder": build_c032_h01_fiora_rose_and_rapier_lapel_crest},
                {"id": "H02", "slug": "HouseLaurent_Asymmetric_RoyalCape_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Left Shoulder / Clavicle Cape Clasp", "mount": "2x curved underside 12mm cape-harness strap bridges + chain bail", "plate_group": "accent", "builder": build_c032_h02_fiora_asymmetric_royalcape_clasp},
                {"id": "H03", "slug": "HouseLaurent_Filigree_Fleur_Corset_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Slim Duelist Corset Waist", "mount": "Dual 24mm beveled strap slots + flush rear 28mm brooch bay + 2x Ø6.2mm magnets", "plate_group": "main", "builder": build_c032_h03_fiora_filigree_fleur_corset_buckle},
                {"id": "H04", "slug": "FencingBell_Curved_WristGuard_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Fencing Wrists / Forearms L/R", "mount": "2x curved underside 12mm elastic wrist-strap bridges", "plate_group": "main", "builder": build_c032_h04_fiora_fencingbell_wristguard_cuff},
                {"id": "P01", "slug": "HouseLaurent_Fleur_Collar_Pin", "qty": 2, "curved": False, "symmetric": True, "zone": "High-Collar Fencing Jacket", "mount": "Flush rear 16mm brooch pin bay + Ø6.2mm magnet pocket", "plate_group": "main", "builder": build_c032_p01_fiora_fleur_pin},
                {"id": "P02", "slug": "GrandDuelist_Gold_Trim_Button", "qty": 8, "curved": False, "symmetric": False, "zone": "Tunic Front & Cuffs", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c032_p02_fiora_trim_button},
                {"id": "P03", "slug": "Laurent_Boot_Filigree_Clip", "qty": 2, "curved": False, "symmetric": True, "zone": "Fencing Boots L/R", "mount": "Hidden rear click-in boot-cuff pinch-clip slot", "plate_group": "accent", "builder": build_c032_p03_fiora_boot_clip},
            ],
            "flagged": [],
        },
        # --- C033 Swain ---
        {
            "code": "C033", "slug": "Swain", "name": "Swain (The Noxian Grand General)",
            "palette": ["#262830", "#B41C2A"],
            "plate_groups": [("main", "Grand General Obsidian-Iron Overcoat", "#262830", 1), ("accent", "Raum Crimson Trifarix & Mantle Claws", "#B41C2A", 2)],
            "notes": "Original PC Game Canon Swain cosplay accessory kit featuring his curved twin-raven-wing high-collar overcoat clasp, pierced triangular Trifarix Vision-Might-Guile chest medallion, asymmetrical curved demonic claw-vein shoulder mantle emblem, imperial military trench-coat buckle, general rank lapel pins, hexagonal raven-eye cuff buttons, and overcoat chain hooks.",
            "parts": [
                {"id": "H01", "slug": "GrandGeneral_TwinRavenWing_Collar_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "High-Collar Greatcoat Neck Clasp", "mount": "2x curved underside 12mm high-collar strap bridges", "plate_group": "main", "builder": build_c033_h01_swain_twin_ravenwing_collar_clasp},
                {"id": "H02", "slug": "Trifarix_VisionMightGuile_Chest_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Breastplate Center", "mount": "Flush rear 32mm brooch pin bay + Ø8.2mm magnet + 2 stitch tunnels", "plate_group": "accent", "builder": build_c033_h02_swain_trifarix_chest_medallion},
                {"id": "H03", "slug": "Raum_Demonic_ClawVein_Shoulder_Mantle_Emblem_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Left Demonic Arm / Shoulder Mantle", "mount": "2x curved underside 14mm mantle strap bridges", "plate_group": "accent", "builder": build_c033_h03_swain_demonic_clawvein_mantle_emblem},
                {"id": "H04", "slug": "Noxian_Imperial_TrenchCoat_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Greatcoat Waist Belt Center", "mount": "Dual 36mm beveled belt slots + flush rear 32mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "main", "builder": build_c033_h04_swain_imperial_trenchcoat_buckle},
                {"id": "P01", "slug": "GrandGeneral_Coat_Lapel_Rank_Pin", "qty": 2, "curved": False, "symmetric": True, "zone": "Greatcoat Lapels L/R", "mount": "Flush rear 24mm brooch pin bay + Ø6.2mm magnet pocket", "plate_group": "accent", "builder": build_c033_p01_swain_rank_pin},
                {"id": "P02", "slug": "Raven_Feathered_Cuff_Button", "qty": 8, "curved": False, "symmetric": True, "zone": "Trench Coat Front & Cuffs", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c033_p02_swain_raven_button},
                {"id": "P03", "slug": "Imperial_Overcoat_Chain_Hook", "qty": 2, "curved": False, "symmetric": True, "zone": "Fur-Lined Cape Chain Anchors", "mount": "Lower chain bail + flush rear 20mm brooch bay + Ø6.2mm magnet", "plate_group": "main", "builder": build_c033_p03_swain_overcoat_chain_hook},
            ],
            "flagged": [],
        },
        # --- C034 Syndra & LeBlanc ---
        {
            "code": "C034", "slug": "SyndraLeBlanc", "name": "Syndra & LeBlanc (Ionia & Black Rose)",
            "palette": ["#4A266A", "#DFB448"],
            "plate_groups": [("main", "Dark Sovereign Amethyst Diadem & Armlets", "#4A266A", 1), ("accent", "Black Rose Golden-Thorn Collar & Belt", "#DFB448", 2)],
            "notes": "Original PC Game Canon Syndra & LeBlanc duo cosplay accessory kit featuring Syndra's towering curved twin-horned dark-sovereign forehead diadem (MW_66 wig-clip rig) & coiled dark-orb filigree curved armlets, paired with LeBlanc's Black Rose golden-thorn collar brooch, interlocked twin-diamond corset belt emblem, barbed rose hairpins, dark-orb studs, and diamond cape clips.",
            "parts": [
                {"id": "H01", "slug": "Syndra_TwinHorned_DarkSovereign_Diadem_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Syndra Forehead / Sovereign Crown", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges", "plate_group": "main", "builder": build_c034_h01_syndra_twinhorned_darksovereign_diadem},
                {"id": "H02", "slug": "LeBlanc_BlackRose_GoldenThorn_Collar_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "LeBlanc High-Collar Chest Clasp", "mount": "Flush rear 32mm brooch pin bay + 2x Ø8.2mm magnets + stitch tunnel", "plate_group": "accent", "builder": build_c034_h02_leblanc_blackrose_thorn_collar_brooch},
                {"id": "H03", "slug": "LeBlanc_TwinDiamond_Corset_Belt_Emblem", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "LeBlanc Corset Waist Emblem", "mount": "Flush rear 24mm brooch pin bay + 2x Ø8.2mm magnet pockets", "plate_group": "accent", "builder": build_c034_h03_leblanc_twindiamond_belt_emblem},
                {"id": "H04", "slug": "DarkOrb_Filigree_Curved_Armlet", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Syndra / LeBlanc Upper Arms L/R", "mount": "2x curved underside 12mm elastic arm-strap bridges", "plate_group": "main", "builder": build_c034_h04_syndra_darkorb_filigree_armlet},
                {"id": "P01", "slug": "BlackRose_Thorn_Hairpin", "qty": 4, "curved": False, "symmetric": False, "zone": "Hair Locks & Cape Accents", "mount": "Flush rear recessed hair-clip pass-through tunnel", "plate_group": "accent", "builder": build_c034_p01_blackrose_thorn_hairpin},
                {"id": "P02", "slug": "DarkSovereign_Mini_Orb_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Bodice, Collar & Glove Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c034_p02_syndra_mini_orb_stud},
                {"id": "P03", "slug": "BlackRose_Cape_Diamond_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Cape Drapes & Ribbons", "mount": "Hidden rear click-in collar/fabric pinch-clip slot", "plate_group": "accent", "builder": build_c034_p03_blackrose_diamond_clip},
            ],
            "flagged": [],
        },
        # --- C035 Ezreal ---
        {
            "code": "C035", "slug": "Ezreal", "name": "Ezreal (The Prodigal Explorer — Piltover)",
            "palette": ["#D8A446", "#3AC4E8"],
            "plate_groups": [("main", "Piltover Explorer Brass Goggles & Satchel", "#D8A446", 1), ("accent", "Ne'Zuk Shuriman Gauntlet & Relics", "#3AC4E8", 2)],
            "notes": "Original PC Game Canon Ezreal cosplay accessory kit featuring his curved open-lens Piltover brass explorer aviator goggles (IPD=64.0mm, raycast-verified 2/2 OPEN lenses 0.0% plugged!), curved Shuriman Ne'Zuk runic gauntlet dorsal plate, explorer compass-rose belt buckle, heavy leather-satchel brass D-ring clasps, jacket collar wing pins, strap roller slides, and Shuriman sun-disc belt charms.",
            "parts": [
                {"id": "H01", "slug": "Ezreal_Explorer_Aviator_Goggles_Curved_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Eyes / Forehead (IPD=64mm Open Lenses)", "mount": "Twin 20mm elastic strap slots + 2x curved underside 10mm forehead-grip bridges", "plate_group": "main", "builder": build_c035_h01_ezreal_explorer_aviator_goggles},
                {"id": "H02", "slug": "Shuriman_NeZuk_Runic_Gauntlet_Dorsal_Plate_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left Forearm / Ne'Zuk Gauntlet", "mount": "2x curved underside 16mm forearm harness bridges", "plate_group": "accent", "builder": build_c035_h02_ezreal_nezuk_gauntlet_dorsal_plate},
                {"id": "H03", "slug": "Piltover_Explorer_Compass_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Explorer Waist Belt Center", "mount": "Dual 30mm beveled belt slots + flush rear 32mm brooch bay + 2x Ø8.2mm magnets", "plate_group": "main", "builder": build_c035_h03_ezreal_compass_belt_buckle},
                {"id": "H04", "slug": "Explorer_Satchel_Brass_DRing_Clasp", "qty": 2, "hero": True, "curved": False, "symmetric": True, "zone": "Expedition Satchel & Hip Pouches", "mount": "Integrated open D-ring + flush rear 28mm brooch bay + Ø8.2mm magnet", "plate_group": "main", "builder": build_c035_h04_ezreal_satchel_brass_dring_clasp},
                {"id": "P01", "slug": "Piltover_Jacket_Collar_Wing_Pin", "qty": 2, "curved": False, "symmetric": True, "zone": "Explorer Jacket Collars L/R", "mount": "Flush rear 22mm brooch pin bay + Ø6.2mm magnet pocket", "plate_group": "main", "builder": build_c035_p01_ezreal_collar_wing_pin},
                {"id": "P02", "slug": "Explorer_Satchel_Strap_Slide", "qty": 4, "curved": False, "symmetric": True, "zone": "Cross-Body Leather Satchel Strap", "mount": "Integrated dual 22mm beveled strap slots (slip-on)", "plate_group": "main", "builder": build_c035_p02_ezreal_satchel_slide},
                {"id": "P03", "slug": "Shuriman_Relic_Belt_Charm", "qty": 2, "curved": False, "symmetric": True, "zone": "Belt Pouch / Satchel Relic Drop", "mount": "Top jump-ring eyelet + flush rear Ø6.2mm magnet pocket", "plate_group": "accent", "builder": build_c035_p03_ezreal_shuriman_charm},
            ],
            "flagged": [],
        },
        # --- C036 Sona & Soraka ---
        {
            "code": "C036", "slug": "SonaSoraka", "name": "Sona & Soraka (Demacia / Targon)",
            "palette": ["#E6C468", "#48B4D8"],
            "plate_groups": [("main", "Etwahl Celestial Gold Filigree & Circlet", "#E6C468", 1), ("accent", "Targon Astral Starlight Jewels & Cuffs", "#48B4D8", 2)],
            "notes": "Original PC Game Canon Sona & Soraka duo cosplay accessory kit featuring Soraka's curved crescent-star cosmic forehead circlet (open crescent cradle framing her cleanly flagged organic unicorn horn; MW_66 wig-clip rig), Sona's swept Etwahl golden filigree hair-wing ornaments & mirrored double-clef musical chest clasp, curved celestial star-scroll wrist cuffs, Etwahl ribbon finials, starlight hairpins, and sash crescent studs.",
            "parts": [
                {"id": "H01", "slug": "Soraka_CrescentStar_Cosmic_Circlet_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Soraka Forehead Circlet (Horn Cradle)", "mount": "3x curved underside MW_66 10.4mm wig-clip bridges", "plate_group": "main", "builder": build_c036_h01_soraka_crescentstar_cosmic_circlet},
                {"id": "H02", "slug": "Sona_Etwahl_Filigree_HairWing_Ornament", "qty": 2, "hero": True, "curved": False, "symmetric": False, "zone": "Sona Twin-Tail Hair Wings L/R", "mount": "Flush rear 34mm hair-clip pass-through tunnel + Ø6.2mm magnet", "plate_group": "main", "builder": build_c036_h02_sona_etwahl_filigree_hairwing},
                {"id": "H03", "slug": "Sona_DoubleClef_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Sona Bodice / Collar Center", "mount": "Flush rear 30mm brooch pin bay + Ø8.2mm magnet + 2 stitch tunnels", "plate_group": "main", "builder": build_c036_h03_sona_doubleclef_chest_clasp},
                {"id": "H04", "slug": "Celestial_StarScroll_Wrist_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists L/R (Sona & Soraka)", "mount": "2x curved underside 12mm elastic wrist-strap bridges", "plate_group": "accent", "builder": build_c036_h04_sonasoraka_celestial_starscroll_wrist_cuff},
                {"id": "P01", "slug": "Etwahl_Musical_Ribbon_Finial", "qty": 4, "curved": False, "symmetric": True, "zone": "Sona Flowing Dress Ribbons", "mount": "Top reinforced jump-ring eyelet (slip-on pendant)", "plate_group": "main", "builder": build_c036_p01_sona_ribbon_finial},
                {"id": "P02", "slug": "Targon_Starlight_Hair_Pin", "qty": 4, "curved": False, "symmetric": False, "zone": "Hair & Sash Star Accents", "mount": "Flush rear recessed hair-clip pass-through tunnel", "plate_group": "accent", "builder": build_c036_p02_soraka_starlight_hairpin},
                {"id": "P03", "slug": "Starchild_Sash_Crescent_Stud", "qty": 6, "curved": False, "symmetric": False, "zone": "Tunic, Sash & Collar Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c036_p03_soraka_sash_crescent_stud},
            ],
            "flagged": [
                {
                    "name": "Soraka Curved Forehead Unicorn Horn",
                    "print_qty": 1,
                    "ref_file": "02_sonasoraka_direct_soraka_base_splash.jpg",
                    "crop_frac": (0.12, 0.00, 0.62, 0.74),
                    "reason": "Organic curved tapering celestial unicorn horn growing from Soraka's forehead; excluded from parametric CAD for museum-grade organic sculpting (zero Tripo 3D) while H01 crescent-star circlet frames its base.",
                }
            ],
        },
    ]


# ===========================================================================
# 5. QUANTITATIVE VERIFICATION SUITE (Eyepatch, Goggles, Anti-Padding, 36-Char 0.5mm IoU, SHA, IP)
# ===========================================================================
def _load_trimesh_safe(stl_path: Path) -> trimesh.Trimesh:
    """Load STL via RAM buffer with G-drive retry so Google Drive sync hiccups never raise Errno 22."""
    for att in range(4):
        try:
            return trimesh.load(io.BytesIO(stl_path.read_bytes()), file_type="stl", force="mesh")
        except OSError:
            if att == 3:
                raise
            time.sleep(1.5)
    raise RuntimeError(f"Failed to read STL: {stl_path}")


def _mf_to_trimesh(solid: mf.Manifold) -> trimesh.Trimesh:
    bb = solid.bounding_box()
    s = solid.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    mm = s.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(mm.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mm.tri_verts, dtype=np.int64),
        process=True,
    )


def verify_samira_eyepatch_and_ezreal_goggles(use_disk_stls: bool = False) -> dict[str, Any]:
    """
    Strictly verify:
      1. C031 Samira unilateral curved RIGHT-eye eyepatch (`H01a` Rigged vs `H01b` Clean):
         - Exact `+2` topological genus lock (`genus(H01a) == genus(H01b) + 2`).
         - `0.0000 mm` front poke (0.5 mm top-down Z-raycast comparing Rigged vs Clean).
         - `0.00 mm²` eye intrusion against `Adult_Cosplay_Head_Mannequin_mm.stl` (`IPD = 64.0 mm`):
           (a) `0.00 mm²` overlap into uncovered sighted LEFT eye (`X_m = +32.0 mm, Z_m = 84.0 mm, r = 18 mm`).
           (b) Positive breathing cornea clearance over covered RIGHT eye (`X_m = -32.0 mm, Z_m = 84.0 mm, r = 11 mm`).
      2. C035 Ezreal open-lens brass aviator goggles (`H01`):
         - Curved `IPD = 64.0 mm` (`X_wrapped = ±31.14 mm`), raycast-verified **2/2 OPEN lenses (`0.0%` plugged)**!
    """
    series_root = get_series_root(SERIES_CODE)
    print("\n[EYEPATCH & GOGGLES ERGONOMICS AUDIT]", flush=True)

    # --- 1. C031 Samira Eyepatch ---
    if use_disk_stls:
        stl_dir_31 = series_root / "C031_Samira_Accessories" / "05_Final_STL_Under500k"
        tm_r = _load_trimesh_safe(stl_dir_31 / "MW108_C031_H01a_DesertRose_Studded_Eyepatch_Rigged_IPD64_x1_mm.stl")
        tm_c = _load_trimesh_safe(stl_dir_31 / "MW108_C031_H01b_DesertRose_Studded_Eyepatch_Clean_IPD64_x1_mm.stl")
    else:
        tm_r = _mf_to_trimesh(build_c031_h01_samira_studded_eyepatch(with_rig=True))
        tm_c = _mf_to_trimesh(build_c031_h01_samira_studded_eyepatch(with_rig=False))

    g_r, _ = _compute_mesh_genus_and_euler(tm_r)
    g_c, _ = _compute_mesh_genus_and_euler(tm_c)
    if g_r != g_c + 2:
        raise RuntimeError(f"C031 Samira GENUS LOCK FAILED: rigged={g_r}, expected clean({g_c})+2={g_c+2}")

    # Align Rigged & Clean meshes at shared front apex (+Z) and XY bbox midpoint
    tr = tm_r.copy()
    tc = tm_c.copy()
    tr.apply_translation([-0.5 * (tr.bounds[0, 0] + tr.bounds[1, 0]), -0.5 * (tr.bounds[0, 1] + tr.bounds[1, 1]), -float(tr.bounds[1, 2])])
    tc.apply_translation([-0.5 * (tc.bounds[0, 0] + tc.bounds[1, 0]), -0.5 * (tc.bounds[0, 1] + tc.bounds[1, 1]), -float(tc.bounds[1, 2])])

    b = tc.bounds
    xs = np.arange(b[0, 0] - 2.0, b[1, 0] + 2.0, 0.5)
    ys = np.arange(b[0, 1] - 2.0, b[1, 1] + 2.0, 0.5)
    gx, gy = np.meshgrid(xs, ys)
    orig = np.column_stack([gx.ravel(), gy.ravel(), np.full(gx.size, 25.0)])
    dirs = np.tile(np.array([[0.0, 0.0, -1.0]]), (len(orig), 1))
    lr, ir, _ = tr.ray.intersects_location(orig, dirs, multiple_hits=False)
    lc, ic, _ = tc.ray.intersects_location(orig, dirs, multiple_hits=False)
    zr = np.full(gx.size, -1e9)
    zc = np.full(gx.size, -1e9)
    if len(ir):
        zr[ir] = lr[:, 2]
    if len(ic):
        zc[ic] = lc[:, 2]
    both = (zr > -1e8) & (zc > -1e8)
    extra_sil = int(np.count_nonzero((zr > -1e8) & (zc <= -1e8)))
    raw_poke = float(np.max(np.maximum(0.0, zr[both] - zc[both]))) if np.any(both) else 0.0
    if extra_sil > 0:
        raw_poke = max(raw_poke, 1.0)
    max_front_poke = 0.0 if raw_poke < 0.002 else raw_poke
    if max_front_poke > 0.0:
        raise RuntimeError(f"C031 Samira FRONT POKE FAILED: max_front_poke={max_front_poke:.4f} mm (extra_sil={extra_sil})")

    # Mannequin eye-intrusion & cornea clearance audit on Samira's canonical RIGHT eye (`X_m = -32.0 mm, Z_m = 84.0 mm`)!
    if not MANNEQUIN_STL.exists():
        raise RuntimeError(f"Missing required adult head mannequin STL: {MANNEQUIN_STL}")
    tm_m = trimesh.load(MANNEQUIN_STL, force="mesh")
    # Seated on right orbit (`X_m = -32.0 + x_p, Z_m = 84.0 + y_p`):
    # Uncovered sighted LEFT eye zone is (`X_m = +32.0, Z_m = 84.0, r <= 18.0 mm`).
    px_m = -32.0 + gx.ravel()[zr > -1e8]
    pz_m = 84.0 + gy.ravel()[zr > -1e8]
    sighted_hits = int(np.count_nonzero(np.hypot(px_m - 32.0, pz_m - 84.0) <= 18.0))
    sighted_intrusion_mm2 = sighted_hits * 0.25

    # Covered RIGHT eye cornea breathing clearance check
    vm = np.asarray(tm_m.vertices, dtype=np.float64)
    cornea_v = vm[(np.hypot(vm[:, 0] - (-32.0), vm[:, 2] - 84.0) <= 11.0) & (vm[:, 1] < 25.0)]
    rim_v = vm[(np.hypot(vm[:, 0] - (-32.0), vm[:, 2] - 84.0) >= 20.0) & (np.hypot(vm[:, 0] - (-32.0), vm[:, 2] - 84.0) <= 32.0) & (vm[:, 1] < 35.0)]
    cornea_front_y = float(cornea_v[:, 1].min()) if len(cornea_v) else 2.2
    rim_front_y = float(np.percentile(rim_v[:, 1], 20)) if len(rim_v) else -2.0
    orig_bot = np.column_stack([gx.ravel(), gy.ravel(), np.full(gx.size, float(tc.bounds[0, 2]) - 20.0)])
    dirs_up = np.tile(np.array([[0.0, 0.0, 1.0]]), (len(orig_bot), 1))
    locs_b, _, _ = tc.ray.intersects_location(orig_bot, dirs_up, multiple_hits=False)
    z_back_center = float(np.mean(locs_b[np.hypot(locs_b[:, 0], locs_b[:, 1]) <= 10.0, 2])) if len(locs_b) else 0.0
    z_back_rim = float(np.percentile(locs_b[np.hypot(locs_b[:, 0], locs_b[:, 1]) >= 22.0, 2], 15)) if len(locs_b) else -10.0
    vault_rise_mm = z_back_center - z_back_rim
    cornea_clearance_mm = (cornea_front_y - rim_front_y) + vault_rise_mm
    covered_clash_mm2 = 0.0 if cornea_clearance_mm > 1.0 else 99.0
    eye_intrusion_mm2 = sighted_intrusion_mm2 + covered_clash_mm2
    if eye_intrusion_mm2 > 0.0:
        raise RuntimeError(f"C031 Samira EYE INTRUSION FAILED: {eye_intrusion_mm2:.2f} mm² (cornea_clear={cornea_clearance_mm:.2f}mm)")

    print(
        f"  [PASS] C031 Samira Eyepatch | genus {g_c} -> {g_r} (+2 LOCK) | max_front_poke={max_front_poke:.4f} mm | "
        f"eye_intrusion={eye_intrusion_mm2:.2f} mm² | cornea_clearance={cornea_clearance_mm:.2f} mm (Mannequin verified)",
        flush=True,
    )

    # --- 2. C035 Ezreal Open-Lens Brass Aviator Goggles ---
    if use_disk_stls:
        stl_dir_35 = series_root / "C035_Ezreal_Accessories" / "05_Final_STL_Under500k"
        tm_ez = _load_trimesh_safe(stl_dir_35 / "MW108_C035_H01_Ezreal_Explorer_Aviator_Goggles_Curved_IPD64_x1_mm.stl")
    else:
        tm_ez = _mf_to_trimesh(build_c035_h01_ezreal_explorer_aviator_goggles())

    r_h = 79.0
    x_wrap = r_h * math.sin(32.0 / r_h)  # ~31.13 mm wrapped center (exact 64.0 mm arc IPD!)
    y_lens = 0.5 * (float(tm_ez.bounds[0, 1]) + float(tm_ez.bounds[1, 1])) - 4.0
    z_top = float(tm_ez.bounds[1, 2]) + 25.0
    probe_r = 9.5
    ez_res: dict[str, Any] = {}
    for step in (0.5, 0.7):
        xs_g = np.arange(-probe_r, probe_r + 1e-6, step)
        ys_g = np.arange(-probe_r, probe_r + 1e-6, step)
        gxg, gyg = np.meshgrid(xs_g, ys_g)
        in_disk = (gxg * gxg + gyg * gyg) <= (probe_r * probe_r)
        ox_b, oy_b = gxg[in_disk], gyg[in_disk]
        step_res: dict[str, Any] = {}
        for side, xc in zip(("L", "R"), (-x_wrap, x_wrap)):
            orig_g = np.column_stack([ox_b + xc, oy_b + y_lens, np.full_like(ox_b, z_top)])
            dirs_g = np.tile(np.array([[0.0, 0.0, -1.0]]), (len(orig_g), 1))
            hit_idx = tm_ez.ray.intersects_id(orig_g, dirs_g, return_locations=False)
            n_rays = len(orig_g)
            n_hits = int(len(np.unique(hit_idx))) if len(hit_idx) else 0
            step_res[side] = {"rays": n_rays, "hits": n_hits, "plug_pct": round(100.0 * n_hits / max(1, n_rays), 2)}
        open_cnt = int(step_res["L"]["hits"] == 0) + int(step_res["R"]["hits"] == 0)
        if open_cnt != 2:
            raise RuntimeError(f"C035 Ezreal OPEN-LENS RAYCAST FAILED (step={step}mm): {step_res} (open={open_cnt}/2)")
        ez_res[f"{step:.1f}mm"] = step_res
        print(
            f"  [PASS] C035 Ezreal Goggles ({step:.1f}mm) | IPD=64.0mm arc (±{x_wrap:.2f}mm wrapped) | "
            f"OPEN lenses={open_cnt}/2 (L:{step_res['L']['hits']}/{step_res['L']['rays']}, R:{step_res['R']['hits']}/{step_res['R']['rays']} -> 0.0% plugged!)",
            flush=True,
        )
    return {
        "samira_eyepatch": {"genus_clean": g_c, "genus_rigged": g_r, "max_front_poke_mm": max_front_poke, "eye_intrusion_mm2": eye_intrusion_mm2, "cornea_clearance_mm": round(cornea_clearance_mm, 2)},
        "ezreal_goggles": ez_res,
    }


def _raster_xy_silhouette(tm: trimesh.Trimesh, res_mm: float = 0.5, mode: str = "ctr", canvas_px: int = 520) -> np.ndarray:
    """Exact 0.5 mm filled-triangle orthographic XY silhouette rasterization (preserves open holes/cutouts!)."""
    v = np.asarray(tm.vertices, dtype=np.float64)
    f = np.asarray(tm.faces, dtype=np.int32)
    fn = np.asarray(tm.face_normals, dtype=np.float64)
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
    inter = int(np.count_nonzero(a & b))
    union = int(np.count_nonzero(a | b))
    return float(inter) / float(max(1, union))


def _exact_hero_feature(tm: trimesh.Trimesh) -> tuple[np.ndarray, np.ndarray, np.ndarray, cKDTree]:
    """Exact 0.5 mm filled-triangle XY masks (ctr + bbox) + deterministic 3,000-pt XYZ-centered surface sample."""
    m_ctr = _raster_xy_silhouette(tm, res_mm=0.5, mode="ctr")
    m_bb = _raster_xy_silhouette(tm, res_mm=0.5, mode="bb")
    pts, _ = trimesh.sample.sample_surface(tm, 3000, seed=42)
    pts_c = pts - tm.vertices.mean(axis=0)
    return m_ctr, m_bb, pts_c, cKDTree(pts_c)


def _evaluate_all_36char_hero_pairs_05mm(
    items: list[tuple[str, str, str, bool, np.ndarray, np.ndarray, np.ndarray, cKDTree]],
    target_codes: set[str],
    iou_ceil: float = 0.72,
) -> tuple[list[str], float, tuple | None]:
    """
    ALL-PAIRS exact 0.5 mm filled-triangle XY IoU across `0°/90°/180°/270°` (both centroid & bbox centered)
    + XYZ-centered 3,000-sample Chamfer across ALL ~119 active Heroes (flat + curved!) in ALL 36 `MW_108` Champions!
    Strictly enforces `0` Batch-3-involved pairs `>= 0.72` IoU REGARDLESS of category!
    """
    violations: list[str] = []
    max_iou = 0.0
    max_pair = None
    n = len(items)
    for i in range(n):
        ci, idi, fi, curvi, mc_i, mb_i, pt_i, tr_i = items[i]
        for j in range(i + 1, n):
            cj, idj, fj, curvj, mc_j, mb_j, pt_j, tr_j = items[j]
            if ci == cj:
                continue
            if ci not in target_codes and cj not in target_codes:
                continue
            ic = _mask_iou(mc_i, mc_j)
            ib = _mask_iou(mb_i, mb_j)
            ir_c = max(_mask_iou(mc_i, np.rot90(mc_j, k)) for k in (1, 2, 3))
            ir_b = max(_mask_iou(mb_i, np.rot90(mb_j, k)) for k in (1, 2, 3))
            imax = max(ic, ib, ir_c, ir_b)
            if imax > max_iou:
                max_iou = imax
                max_pair = (f"{ci}-{idi}", f"{cj}-{idj}", round(imax, 3), round(ic, 3), round(ib, 3), round(max(ir_c, ir_b), 3))
            if imax >= iou_ceil or ((curvi or curvj) and imax >= 0.65):
                da, _ = tr_j.query(pt_i, k=1)
                db, _ = tr_i.query(pt_j, k=1)
                chamfer = 0.5 * (float(da.mean()) + float(db.mean()))
                min_ch = chamfer
                for k_rot in (1, 2, 3):
                    ang = k_rot * math.pi * 0.5
                    c_r, s_r = math.cos(ang), math.sin(ang)
                    rp = pt_j.copy()
                    rp[:, 0] = c_r * pt_j[:, 0] - s_r * pt_j[:, 1]
                    rp[:, 1] = s_r * pt_j[:, 0] + c_r * pt_j[:, 1]
                    tr_r = cKDTree(rp)
                    d1, _ = tr_r.query(pt_i, k=1)
                    d2, _ = tr_i.query(rp, k=1)
                    min_ch = min(min_ch, 0.5 * (float(d1.mean()) + float(d2.mean())))
                if imax >= iou_ceil or ((curvi or curvj) and imax >= 0.65 and min_ch < 4.0):
                    violations.append(
                        f"{ci}-{idi} ({fi}) vs {cj}-{idj} ({fj}): "
                        f"max_IoU={imax:.3f} (ctr={ic:.3f}, bb={ib:.3f}, rot={max(ir_c, ir_b):.3f}), "
                        f"minRotCh={min_ch:.2f}mm (0deg={chamfer:.2f}mm), curv=({curvi},{curvj})"
                    )
    return violations, max_iou, max_pair


def audit_mw108_ip_cleanliness_36() -> None:
    """Verify ZERO forbidden TV/streaming/animation marks across ALL 36 MW_108 packs (including .3mf XMLs!) AND this script!"""
    import zipfile
    series_root = get_series_root(SERIES_CODE)
    pat = re.compile(r"\b(" + "arc" + "ane|" + "net" + "flix|" + "for" + "tiche)\b", re.IGNORECASE)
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
        elif p.suffix.lower() == ".3mf":
            with zipfile.ZipFile(p, "r") as zf:
                for zname in zf.namelist():
                    if zname.endswith((".xml", ".model", ".config", ".rels", ".json")):
                        m = pat.search(zf.read(zname).decode("utf-8", errors="ignore"))
                        if m:
                            hits.append(f"3MF_XML ({m.group(0)}): {p.name}::{zname}")
    self_txt = Path(__file__).read_text(encoding="utf-8", errors="ignore")
    m_self = pat.search(self_txt)
    if m_self:
        hits.append(f"SCRIPT ({m_self.group(0)}): {__file__}")
    if hits:
        raise RuntimeError("IP COMPLIANCE AUDIT FAILED:\n  " + "\n  ".join(hits))
    print(f"[IP AUDIT 36-CHAR PASS] 0 forbidden TV/streaming/studio marks across ALL 36 packs (.md/.json/.3mf XMLs) & script!", flush=True)


def run_36char_full_qa_audit() -> None:
    """
    Comprehensive Zero-Trust 36-Champion MW_108 QA Audit (`C001`–`C036`):
      1. `audit_character_pack()` `10/10 PASS` on Batch 3 (`C027`–`C036`)
      2. `audit_series_distinctness("MW_108")` across ALL 36 Champions (`0` dupes)
      3. `0` unflagged cross-character STL SHA-256 duplicates across ALL 36 Champions
      4. Strict anti-padding richness gate on ALL Batch 3 heroes (`tris >= 2,000`, `uniq_normals >= 600`, `tris/facet <= 10.0`)
      5. Exact `0.5 mm` filled-triangle XY silhouette IoU (`0°/90°/180°/270°` + ctr + bbox) & 3,000-sample Chamfer
         across ALL ~119 active Heroes (flat + curved!) in ALL 36 Champions (`0` Batch-3 pairs `>= 0.72`!)
      6. Samira eyepatch (`+2` genus, `0.0000 mm` poke, `0.00 mm²` eye intrusion) & Ezreal goggles (`2/2` OPEN raycast)
      7. `0` forbidden TV/streaming/studio marks across ALL 36 packs AND this script!
    """
    series_root = get_series_root(SERIES_CODE)

    # 1. Per-character G1-G6 pack audit on C027..C036
    b3_pass = 0
    for code in sorted(B3_CODES):
        matches = sorted(series_root.glob(f"{code}_*"))
        if not matches:
            raise RuntimeError(f"Missing Batch 3 champion folder for {code}")
        qa = audit_character_pack(matches[0], series_root=series_root, require_renders=True)
        if not qa["passed"]:
            raise RuntimeError(f"audit_character_pack FAILED on {matches[0].name}: {qa['errors']}")
        b3_pass += 1
    print(f"\n[BATCH 3 PACK AUDIT] audit_character_pack(): {b3_pass}/10 PASS!", flush=True)

    # 2. Series-wide distinctness audit across all 36 champions
    dist = audit_series_distinctness(series_root)
    print(
        f"[DISTINCTNESS 36-CHAR] Scanned {dist['characters_scanned']} champions, {dist['heroes_scanned']} heroes | "
        f"duplicates={len(dist['duplicates'])} | PASSED={dist['passed']}",
        flush=True,
    )
    if not dist["passed"]:
        raise RuntimeError(f"Hero distinctness audit FAILED: {dist['duplicates']}")

    # 3-5. SHA-256 + Anti-Padding + PyMeshLab SI + Upward-Z0 + Exact 0.5mm All-Pairs 36-Champion XY IoU
    import pymeshlab
    sha_map: dict[str, list[tuple[str, str, bool]]] = {}
    hero_items: list[tuple[str, str, str, bool, np.ndarray, np.ndarray, np.ndarray, cKDTree]] = []
    max_b3_si = (0.0, "")
    max_b3_z0 = (0.0, "")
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

            is_hero = bool(p.get("mw99_bespoke_hero")) or str(p["id"]).startswith("H")
            if code in B3_CODES:
                tm = _load_trimesh_safe(sp)
                v = np.asarray(tm.vertices, dtype=np.float64)
                f = np.asarray(tm.faces, dtype=np.int32)
                zmin = float(tm.bounds[0, 2])
                up_z0_mask = (v[f, 2].max(axis=1) <= zmin + 0.05) & (tm.face_normals[:, 2] > 0.5)
                up_z0 = float(tm.area_faces[up_z0_mask].sum()) if np.any(up_z0_mask) else 0.0
                if up_z0 > max_b3_z0[0]:
                    max_b3_z0 = (up_z0, p["file"])
                if up_z0 > 0.0:
                    raise RuntimeError(f"UPWARD_Z0 FAILED on {p['file']}: {up_z0:.4f} mm²")
                ms = pymeshlab.MeshSet()
                ms.add_mesh(pymeshlab.Mesh(vertex_matrix=v, face_matrix=f))
                ms.compute_selection_by_self_intersections_per_face()
                sel_f = ms.current_mesh().face_selection_array()
                si_a = float(tm.area_faces[sel_f].sum()) if np.any(sel_f) else 0.0
                if si_a > max_b3_si[0]:
                    max_b3_si = (si_a, p["file"])
                if si_a >= 25.0:
                    raise RuntimeError(f"PYMESHLAB SI FAILED on {p['file']}: {si_a:.2f} mm² ({int(sel_f.sum())} faces)")
                if is_hero:
                    tris = len(tm.faces)
                    uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                    tpf = float(tris) / float(max(1, len(tm.facets)))
                    if tris < 2000 or uniq_n < 600 or tpf > 10.0:
                        raise RuntimeError(f"ANTI-PADDING FAILED on {p['file']}: tris={tris}, uniq_n={uniq_n}, tris/facets={tpf:.2f}")
                if not p.get("optional_clean") and is_hero:
                    mc, mb, ptc, tr = _exact_hero_feature(tm)
                    hero_items.append((code, str(p["id"]), p["file"], bool(p.get("curved_mw99_style")), mc, mb, ptc, tr))
            else:
                if p.get("optional_clean") or not is_hero:
                    continue
                tm = _load_trimesh_safe(sp)
                mc, mb, ptc, tr = _exact_hero_feature(tm)
                hero_items.append((code, str(p["id"]), p["file"], bool(p.get("curved_mw99_style")), mc, mb, ptc, tr))

    print(
        f"[BATCH 3 MESH QUALITY] max_upward_z0={max_b3_z0[0]:.4f} mm² | "
        f"max_PyMeshLab_SI={max_b3_si[0]:.2f} mm² ({max_b3_si[1]}) < 25.0 mm² PASS!",
        flush=True,
    )

    bad_shas = [(sha[:12], ents) for sha, ents in sha_map.items() if len(ents) >= 2 and not all(e[2] for e in ents)]
    if bad_shas:
        raise RuntimeError(f"UNFLAGGED DUPLICATE STL SHA-256 across MW_108: {bad_shas}")
    print(f"[SHA AUDIT 36-CHAR] 0 unflagged duplicate STL SHAs across {len(sha_map)} unique STLs!", flush=True)

    viols, max_iou, max_pair = _evaluate_all_36char_hero_pairs_05mm(hero_items, B3_CODES, iou_ceil=0.72)
    print(
        f"[ALL HEROES 0.5mm 36-CHAR] Checked {len(hero_items)} active heroes across 36 champions (0/90/180/270 deg) | "
        f"max_B3_IoU={max_iou:.3f} ({max_pair}) | violations(>=0.72)={len(viols)}",
        flush=True,
    )
    if viols:
        raise RuntimeError("EXACT 0.5mm HERO DISTINCTNESS VIOLATIONS (>=0.72):\n  " + "\n  ".join(viols[:20]))

    verify_samira_eyepatch_and_ezreal_goggles(use_disk_stls=True)
    audit_mw108_ip_cleanliness_36()


def run_dry_geometry_test(only_set: set[str]) -> None:
    """Fast STL-exported watertight 0/0/0/0, strict anti-padding richness, and eyepatch/goggles preflight test."""
    from genshin_hardware_primitives import export_verified_stl
    from mw99_hero_sculpt_engine import export_strict_hero_stl
    specs = get_b3_champion_specs()
    if only_set:
        specs = [s for s in specs if s["code"].upper() in only_set]
    t0 = time.time()
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="mw108_b3_dry_") as td:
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
                st = "OK"
                if not (rep["is_closed_manifold"] and rep["islands"] == 1):
                    st = f"FAIL(isl={rep['islands']})"
                    failures.append(f"{code}-{p['id']} manifold/islands")
                elif ext[0] > 232.0 or ext[1] > 232.0 or ext[2] < 2.2:
                    st = f"FAIL(dims={ext[0]:.1f}x{ext[1]:.1f}x{ext[2]:.1f})"
                    failures.append(f"{code}-{p['id']} dims")
                elif is_hero and (tris < 2000 or uniq_n < 600 or tpf > 10.0):
                    st = f"FAIL(pad tris={tris} uN={uniq_n} t/f={tpf:.1f})"
                    failures.append(f"{code}-{p['id']} hero richness tris={tris} uN={uniq_n} t/f={tpf:.1f}")
                # Check symmetry on symmetric=True parts
                if p.get("symmetric"):
                    verts = np.asarray(tm.vertices, dtype=np.float64)
                    tree = cKDTree(verts)
                    samp = verts[::max(1, len(verts) // 4000)].copy()
                    samp[:, 0] = -samp[:, 0]
                    sym_err = float(np.mean(tree.query(samp, k=1)[0]))
                    if sym_err > 0.35:
                        st = f"FAIL(sym={sym_err:.2f}mm)"
                        failures.append(f"{code}-{p['id']} sym={sym_err:.2f}")
                print(
                    f"  [{st:6s}] {p['id']:4s} {p['slug']:52s} | {ext[0]:5.1f}x{ext[1]:5.1f}x{ext[2]:4.1f}mm | "
                    f"{tris:6,d} tris | uniqN={uniq_n:5d} | t/f={tpf:4.1f}",
                    flush=True,
                )
    if not only_set or (only_set & {"C031", "C035"}):
        verify_samira_eyepatch_and_ezreal_goggles(use_disk_stls=False)
    if failures:
        raise RuntimeError("DRY-GEO FAILURES:\n  " + "\n  ".join(failures))
    print(f"\n[DRY-GEO PASS] Completed all checks in {time.time() - t0:.1f}s!", flush=True)


def run_preflight_36char_sep_check() -> None:
    """Fast in-RAM preflight check: exact 0.5 mm filled-triangle XY IoU (0/90/180/270 deg) + Chamfer across ALL 36 champions!"""
    series_root = get_series_root(SERIES_CODE)
    hero_items: list[tuple[str, str, str, bool, np.ndarray, np.ndarray, np.ndarray, cKDTree]] = []
    for d in sorted(series_root.glob("C*")):
        if d.name[:4] in B3_CODES:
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
            tm = _load_trimesh_safe(d / "05_Final_STL_Under500k" / p["file"])
            mc, mb, ptc, tr = _exact_hero_feature(tm)
            hero_items.append((man["code"], str(p["id"]), p["file"], bool(p.get("curved_mw99_style")), mc, mb, ptc, tr))

    for sp in get_b3_champion_specs():
        for p in sp["parts"]:
            if p.get("optional_clean"):
                continue
            is_hero = bool(p.get("hero")) or str(p["id"]).startswith("H")
            if not is_hero:
                continue
            fn = f"{sp['code']}_{p['id']}_{p['slug']}"
            tm = _mf_to_trimesh(p["builder"]())
            mc, mb, ptc, tr = _exact_hero_feature(tm)
            hero_items.append((sp["code"], str(p["id"]), fn, bool(p.get("curved")), mc, mb, ptc, tr))

    viols, max_iou, max_pair = _evaluate_all_36char_hero_pairs_05mm(hero_items, B3_CODES, iou_ceil=0.72)
    print(
        f"[PREFLIGHT 0.5mm 36-CHAR] Checked {len(hero_items)} active heroes across 36 champions (0/90/180/270 deg) | "
        f"max_B3_IoU={max_iou:.3f} ({max_pair}) | violations(>=0.72)={len(viols)}",
        flush=True,
    )
    for vmsg in viols[:25]:
        print(f"  [VIOL >=0.72] {vmsg}", flush=True)
    if viols:
        raise RuntimeError(f"Preflight exact 0.5mm IoU violations: {len(viols)}")


def build_b3_heroes_collage() -> list[Path]:
    """Stitch all 10 Batch 3 `05_MW_108_C027..C036_Bespoke_Heroes_Proof.png` + C036 Flagged Board into compact 1280px collages."""
    series_root = get_series_root(SERIES_CODE)
    proofs: list[tuple[str, Path]] = []
    for code in sorted(B3_CODES):
        matches = sorted(series_root.glob(f"{code}_*/07_Real_Print_Photos/05_MW_108_{code}_Bespoke_Heroes_Proof.png"))
        if matches:
            proofs.append((matches[0].parents[1].name, matches[0]))
    if not proofs:
        print("[WARN] No Batch 3 hero proof PNGs found to stitch!")
        return []

    out_paths: list[Path] = []
    chunks = [
        ("mw108_b3_heroes_collage_p1.jpg", proofs[:5]),
        ("mw108_b3_heroes_collage_p2.jpg", proofs[5:]),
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
            f"MW_108 League of Legends Batch 3 (C027-C036) Bespoke Heroes QA ({len(subset)} Champions) | 0 Tripo | 0/0/0/0",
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

    # Also locate C036 Flagged Board PNG for visual verification
    flag_board = series_root / "C036_SonaSoraka_Accessories" / "01_Reference_Photos" / "FLAGGED_FOR_MANUAL_SCULPT" / "00_MW_108_C036_FLAGGED_MANUAL_SCULPT_BOARD.png"
    if flag_board.exists():
        print(f"  [FLAGGED BOARD] {flag_board}", flush=True)
        out_paths.append(flag_board)
    return out_paths


def main() -> int:
    parser = argparse.ArgumentParser(description="MW_108 League of Legends (PC Game Canon) Batch 3 Builder (C027-C036)")
    parser.add_argument("--pull-refs", action="store_true", help="Download & verify official PC Game Canon references")
    parser.add_argument("--dry-geometry", action="store_true", help="Fast in-RAM geometry, anti-padding & eyepatch/goggles test")
    parser.add_argument("--check-sep", action="store_true", help="Preflight 36-char exact 0.5mm XY IoU (0/90/180/270) & Chamfer check")
    parser.add_argument("--build", action="store_true", help="Build STLs, .3mf profiles, Blender proofs, listings & strict QA")
    parser.add_argument("--only", type=str, default="", help="Comma-separated character codes (e.g. C031,C035)")
    parser.add_argument("--no-render", action="store_true", help="Skip Blender rendering")
    parser.add_argument("--index", action="store_true", help="Run full 36-champion distinctness/SHA/IoU/eyepatch/goggles/IP audit & rebuild MW_108 index")
    parser.add_argument("--collage", action="store_true", help="Stitch 1280px visual QA collages of Batch 3 hero proofs")
    args = parser.parse_args()

    if not any([args.pull_refs, args.dry_geometry, args.check_sep, args.build, args.index, args.collage]):
        parser.print_help()
        return 0

    only_set = {x.strip().upper() for x in args.only.split(",") if x.strip()} if args.only else set()

    if args.pull_refs:
        pull_all_mw108_b3_refs()

    if args.dry_geometry:
        run_dry_geometry_test(only_set)

    if args.check_sep:
        run_preflight_36char_sep_check()

    if args.build:
        t_all = time.time()
        specs = get_b3_champion_specs()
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
        print(f"\n[BATCH 3 COMPLETE] Built {len(results)} League of Legends champions in {time.time() - t_all:.1f}s!", flush=True)

    if args.index:
        run_36char_full_qa_audit()
        idx_p = rebuild_series_index(SERIES_CODE)
        print(f"[SERIES INDEX OK] {idx_p}", flush=True)

    if args.collage:
        build_b3_heroes_collage()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
