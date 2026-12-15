#!/usr/bin/env python3
"""
MW_114 — Hollow Knight & Hollow Knight: Silksong Batch 2 (`C010`–`C015`, 6 More Iconic Kits)
===========================================================================================
Expands `MW_114_Hollow_Knight_Silksong_Accessories` from 9 to 15 iconic Hallownest & Pharloom
cosplay accessory packs (`@CosplayDad3D` — Team Cherry GREEN, Zero Tripo 3D!).

Roster (`C010`–`C015`):
  - C010 Dung Defender (Ogrim) — Five Great Knights (H01a/H01b Rhino-Stag Mask + 3 Heroes + 3 HW)
  - C011 Zote the Mighty — Knight of Great Renown (H01a/H01b Scowling Asymmetric Mask + 3 Heroes + 3 HW)
  - C012 Nailmasters (Oro, Mato & Sheo) — Hallownest Nail Sages (4 Heroes + 4 HW)
  - C013 The Pale King & White Lady — Hallownest Royalty (4 Heroes + 4 HW)
  - C014 The Three Dreamers (Lurien, Monomon & Herrah) — Black Egg Keepers (H01a/H01b Lurien Cyclops Mask + 3 Heroes + 3 HW)
  - C015 Silksong Citadel & Pharloom Cast (Seth, Carmelite & Trobbio) (H01a/H01b Seth Mask + 3 Heroes + 3 HW)

Strict Engineering & Anti-Clone Standards:
  - 100% scratch-built procedural CAD (`manifold3d`, `scipy`, `numpy`), 0 Tripo 3D, 0 flat subdivision padding.
  - Every Hero STL clears `>= 2,000` tris, `uniq_normals >= 600`, `tris/facet <= 10.0`.
  - All 4 new wearable masks (`C010`, `C011`, `C014`, `C015`) fit `Adult_Cosplay_Head_Mannequin_mm.stl`
    (`IPD = 64.0 mm`), use smooth `40–44 pt` oval/almond eye cutouts, achieve exact `+2` genus lock
    (`genus(H01a) == genus(H01b) + 2`), `0.00 mm²` eye intrusion, and `<= 0.008 mm` front poke on 0.5 mm raycast.
  - Exact 0.5 mm filled-triangle XY silhouette IoU (`0°/90°/180°/270°`) < 0.72 across ALL 15 `MW_114` packs
    (`C001`–`C015`, flat + curved) AND 0 unflagged cross-character STL SHA-256 duplicates.
  - Clean official Team Cherry wiki references alpha-composited onto `#F2F4F8` (or `#1A202E` slate for
    pure-white silhouettes like White Lady / King's Brand), 0 HUD shots, 0 alpha stripes.

Usage:
  python scripts/mw114_hollow_knight_b2_c010_c015.py --pull-refs-only
  python scripts/mw114_hollow_knight_b2_c010_c015.py --geom-check
  python scripts/mw114_hollow_knight_b2_c010_c015.py [--only C010 C011 ...] [--no-render]
  python scripts/mw114_hollow_knight_b2_c010_c015.py --audit-all-15
  python scripts/mw114_hollow_knight_b2_c010_c015.py --collage-only
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_halo_and_laurel_primitives import (
    _ensure_ccw,
    _faceted_radial_spike,
    _ground_manifold,
    _make_clean_underside_bridge,
)
from cosplay_series_engine import (
    _check_flat_rear_mount_cavity,
    _compute_mesh_genus_and_euler,
    audit_character_pack,
    audit_series_distinctness,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _chamfered_box,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    clip_flat_back,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    mirror_x_union,
    union_all,
)
from mw99_hero_sculpt_engine import (
    apply_mw99_dome_wrap,
    build_closed_ring_ribbon_mm,
    build_sculpted_ribbon_mm,
    clip_flat_back_mm,
    make_beveled_diamond_bezel_mm,
    make_domed_bead_mm,
    make_faceted_diamond_gem_mm,
    make_radial_star_mm,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_114"
BATCH2_CODES = ("C010", "C011", "C012", "C013", "C014", "C015")


# ===========================================================================
# 0. Canonical Team Cherry Official Reference Sources (`C010`–`C015`)
# ===========================================================================
BATCH2_REF_SOURCES: list[dict[str, Any]] = [
    {
        "code": "C010",
        "slug": "Dung_Defender",
        "name": "Dung Defender (Ogrim)",
        "urls": [
            ("boss_dung_defender", "https://static.wikia.nocookie.net/hollowknight/images/d/d3/Boss_dung_defender.png/revision/latest?cb=20190405191928"),
            ("five_great_knights_sil", "https://static.wikia.nocookie.net/hollowknight/images/5/53/Five_Great_Knights_Silhouettes.png/revision/latest?cb=20190407032110"),
            ("five_knights_statues", "https://static.wikia.nocookie.net/hollowknight/images/3/3a/Five_Great_Knights_Dung_Statues.png/revision/latest?cb=20190407032110"),
        ],
    },
    {
        "code": "C011",
        "slug": "Zote_The_Mighty",
        "name": "Zote the Mighty",
        "urls": [
            ("npc_zote_official", "https://static.wikia.nocookie.net/hollowknight/images/5/5a/Npc_zote.png/revision/latest?cb=20190405191421"),
            ("grey_prince_zote", "https://static.wikia.nocookie.net/hollowknight/images/1/17/B_Grey_Prince_Zote.png/revision/latest?cb=20170803164547"),
            ("zote_statue_gold", "https://static.wikia.nocookie.net/hollowknight/images/1/1d/Zote_Statue_Gold.png/revision/latest?cb=20170803194939"),
        ],
    },
    {
        "code": "C012",
        "slug": "Nailmasters_Oro_Mato_Sheo",
        "name": "Nailmasters (Oro, Mato & Sheo)",
        "urls": [
            ("npc_nailmaster", "https://static.wikia.nocookie.net/hollowknight/images/e/eb/Npc_nailmaster.png/revision/latest?cb=20190405191714"),
            ("oro_and_mato", "https://static.wikia.nocookie.net/hollowknight/images/d/d1/B_Oro_%26_Mato.png/revision/latest?cb=20180921224019"),
            ("paintmaster_sheo", "https://static.wikia.nocookie.net/hollowknight/images/9/96/B_Paintmaster_Sheo.png/revision/latest?cb=20180921224104"),
            ("nailmaster_sheo_sprite", "https://static.wikia.nocookie.net/hollowknight/images/1/1a/NailmasterSheo.png/revision/latest?cb=20180824204656"),
        ],
    },
    {
        "code": "C013",
        "slug": "Pale_King_And_White_Lady",
        "name": "The Pale King & White Lady",
        "urls": [
            ("pale_king_hb", "https://static.wikia.nocookie.net/hollowknight/images/a/ab/Pale_King_HB.png/revision/latest?cb=20190121033246"),
            ("white_lady_full", "https://static.wikia.nocookie.net/hollowknight/images/9/97/White_Lady_Full.png/revision/latest?cb=20180902040644"),
            ("white_lady_hb", "https://static.wikia.nocookie.net/hollowknight/images/9/9c/White_Lady_HB.png/revision/latest?cb=20190121033316"),
            ("kings_brand_official", "https://static.wikia.nocookie.net/hollowknight/images/9/9d/King%27s_Brand.png/revision/latest?cb=20170416123329"),
        ],
    },
    {
        "code": "C014",
        "slug": "The_Three_Dreamers",
        "name": "The Three Dreamers (Lurien, Monomon & Herrah)",
        "urls": [
            ("dreamers_group", "https://static.wikia.nocookie.net/hollowknight/images/5/50/Dreamers_group.png/revision/latest?cb=20200602141818"),
            ("dreamer_shrine_icon", "https://static.wikia.nocookie.net/hollowknight/images/1/1f/Dreamer_shrine_icon.png/revision/latest?cb=20190420200419"),
            ("dreamers_circle", "https://static.wikia.nocookie.net/hollowknight/images/d/da/Dreamers_Circle.png/revision/latest?cb=20180815175042"),
            ("monomon_body", "https://static.wikia.nocookie.net/hollowknight/images/3/38/Monomon_body.png/revision/latest?cb=20200602140641"),
        ],
    },
    {
        "code": "C015",
        "slug": "Silksong_Citadel_Cast",
        "name": "Silksong Citadel & Pharloom Cast (Seth, Carmelite & Trobbio)",
        "urls": [
            ("seth_official", "https://static.wikia.nocookie.net/hollowknight/images/8/8e/Seth.png/revision/latest?cb=20200706224533"),
            ("hunter_queen_carmelita", "https://static.wikia.nocookie.net/hollowknight/images/d/da/Hunter_Queen_Carmelita.png/revision/latest?cb=20190319012929"),
            ("trobbio_official", "https://static.wikia.nocookie.net/hollowknight/images/0/0a/Trobbio.png/revision/latest?cb=20190319011728"),
        ],
    },
]


def _fetch_alpha_clean_png(url: str) -> tuple[bytes, int, int, str]:
    """
    Download an official Team Cherry sprite/art PNG and alpha-composite it cleanly onto `#F2F4F8`
    (or deep `#1A202E` slate when foreground pixels are pure white, e.g. White Lady / King's Brand).
    Zero RGBA stripe artifacts!
    """
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    raw = urllib.request.urlopen(req, timeout=25).read()
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        w, h = im.size
        has_alpha = ("A" in im.getbands()) or ("transparency" in im.info)
        if has_alpha:
            rgba = im.convert("RGBA")
            arr = np.asarray(rgba)
            fg = arr[arr[:, :, 3] > 64][:, :3]
            mean_lum = float(fg.mean()) if len(fg) > 0 else 128.0
            bg_rgb = (26, 32, 46) if mean_lum > 225.0 else (242, 244, 248)
            bg = Image.new("RGBA", rgba.size, (*bg_rgb, 255))
            rgb = Image.alpha_composite(bg, rgba).convert("RGB")
        else:
            rgb = im.convert("RGB")
        buf = io.BytesIO()
        rgb.save(buf, format="PNG", optimize=True)
        return buf.getvalue(), w, h, ".png"


def _gdrive_write_bytes(path: Path, data: bytes, retries: int = 8) -> None:
    """Google Drive for Desktop safe file writer with brief retry for fresh virtual directories."""
    for attempt in range(retries):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return
        except (FileNotFoundError, PermissionError, OSError):
            if attempt == retries - 1:
                raise
            time.sleep(0.3 * (attempt + 1))


def pull_batch2_canonical_references(only_codes: list[str] | None = None) -> Path:
    """Download & cleanly alpha-composite all canonical Batch 2 (`C010`–`C015`) references."""
    series_root = get_series_root(SERIES_CODE)
    want = {c.upper() for c in only_codes} if only_codes else set(BATCH2_CODES)
    targets = [r for r in BATCH2_REF_SOURCES if r["code"] in want]

    for item in targets:
        code = item["code"]
        slug = item["slug"]
        char_dir = series_root / f"{code}_{slug}_Accessories"
        ref_dir = char_dir / "01_Reference_Photos"
        ref_dir.mkdir(parents=True, exist_ok=True)
        for old in list(ref_dir.iterdir()):
            if old.is_file() and old.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                old.unlink()

        saved_meta: list[dict[str, Any]] = []
        seen_sha: set[str] = set()
        idx_num = 0
        for lbl, url in item["urls"]:
            try:
                data, w, h, ext = _fetch_alpha_clean_png(url)
            except Exception as exc:
                print(f"  [REF WARN] {code} {lbl}: {exc}", flush=True)
                continue
            if len(data) < 6 * 1024 or min(w, h) < 280:
                print(f"  [REF SKIP] {code} {lbl}: {w}x{h}, {len(data)//1024} KB", flush=True)
                continue
            sha = hashlib.sha256(data).hexdigest()
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            idx_num += 1
            fname = f"{idx_num:02d}_{slug.lower()}_official_{lbl[:24]}{ext}"
            _gdrive_write_bytes(ref_dir / fname, data)
            saved_meta.append({
                "file": fname,
                "source": "hollow_knight_wiki_official",
                "kind": lbl,
                "w": w,
                "h": h,
                "kb": round(len(data) / 1024.0, 1),
                "sha256": sha,
                "url": url,
            })

        if not saved_meta:
            raise RuntimeError(f"Failed to download verified canonical references for {SERIES_CODE}-{code}")

        payload = {
            "series_code": SERIES_CODE,
            "code": code,
            "slug": slug,
            "name": item["name"],
            "allow_keywords": [],
            "selected_products": [],
            "images": saved_meta,
            "alpha_composited_bg": "#F2F4F8 (auto #1A202E for pure-white sprites)",
        }
        _gdrive_write_bytes(ref_dir / "reference_sources.json", json.dumps(payload, indent=2).encode("utf-8"))
        print(f"  [REFS OK] {SERIES_CODE}-{code} {slug}: {len(saved_meta)} canonical official refs saved", flush=True)

    # Compose compact 1280px verification sheet covering all Batch 2 refs
    proof_p = Path(tempfile.gettempdir()) / "mw114_b2_refs_proof.png"
    tiles: list[tuple[str, Path]] = []
    for item in BATCH2_REF_SOURCES:
        rdir = series_root / f"{item['code']}_{item['slug']}_Accessories" / "01_Reference_Photos"
        if not rdir.exists():
            continue
        imgs = sorted(p for p in rdir.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg"))
        for im_p in imgs:
            tiles.append((f"{item['code']} | {im_p.name[:32]}", im_p))

    cols = 4
    rows = max(1, (len(tiles) + cols - 1) // cols)
    cw, ch, hh = 320, 260, 38
    canvas = Image.new("RGB", (cols * cw, hh + rows * ch), (20, 24, 34))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hh], fill=(30, 38, 54))
    draw.text(
        (12, 10),
        f"MW_114 BATCH 2 (C010-C015) VERIFIED CANONICAL REFERENCES ({len(tiles)} Official Team Cherry Tiles)",
        fill=(255, 226, 130),
    )
    for i, (lbl, p) in enumerate(tiles):
        r, c = divmod(i, cols)
        x0, y0 = c * cw, hh + r * ch
        draw.rectangle([x0 + 3, y0 + 3, x0 + cw - 3, y0 + ch - 3], fill=(242, 244, 248), outline=(72, 84, 106), width=1)
        draw.rectangle([x0 + 3, y0 + 3, x0 + cw - 3, y0 + 24], fill=(28, 34, 48))
        draw.text((x0 + 7, y0 + 6), lbl[:44], fill=(240, 244, 255))
        with Image.open(p) as im:
            im_c = im.convert("RGB")
            im_c.thumbnail((cw - 14, ch - 34), Image.Resampling.LANCZOS)
            canvas.paste(im_c, (x0 + (cw - im_c.width) // 2, y0 + 27 + (ch - 32 - im_c.height) // 2))
    canvas.save(proof_p)
    print(f"[REF PROOF SAVED] {proof_p} ({len(tiles)} tiles)", flush=True)
    return proof_p


# ===========================================================================
# 1. Core Sculpting & Adult-Mannequin Ergonomic Mask CAD Helpers
# ===========================================================================
def _spline_chain(segments: list[tuple[list[tuple[float, float]], int]]) -> np.ndarray:
    """Evaluate piecewise C^2 CubicSpline curves meeting crisply at intentional cusps."""
    all_pts: list[np.ndarray] = []
    for idx, (pts_raw, n_samp) in enumerate(segments):
        arr = np.asarray(pts_raw, dtype=np.float64)
        if len(arr) == 2:
            t = np.linspace(0.0, 1.0, max(3, int(n_samp)))
            seg = (1.0 - t)[:, None] * arr[0] + t[:, None] * arr[1]
        else:
            diffs = np.diff(arr, axis=0)
            s = np.concatenate([[0.0], np.cumsum(np.hypot(diffs[:, 0], diffs[:, 1]))])
            s /= max(s[-1], 1e-9)
            t = np.linspace(0.0, 1.0, max(5, int(n_samp)))
            seg = np.column_stack([
                CubicSpline(s, arr[:, 0], bc_type="natural")(t),
                CubicSpline(s, arr[:, 1], bc_type="natural")(t),
            ])
        if idx > 0 and len(all_pts) > 0:
            seg = seg[1:]
        all_pts.append(seg)
    return np.vstack(all_pts)


def _mirror_right_contour_to_ccw(right_pts: np.ndarray) -> np.ndarray:
    """Mirror a right-half (`X >= 0`, starting & ending on `X=0`) contour into a CCW closed polygon."""
    arr = np.asarray(right_pts, dtype=np.float64).copy()
    arr[np.abs(arr[:, 0]) < 1e-3, 0] = 0.0
    left = []
    for p in arr[::-1]:
        if abs(p[0]) > 1e-3:
            left.append([-p[0], p[1]])
    full = np.vstack([arr, np.asarray(left, dtype=np.float64)]) if left else arr
    cleaned = [full[0]]
    for p in full[1:]:
        if float(np.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1])) > 0.08:
            cleaned.append(p)
    if len(cleaned) > 2 and float(np.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1])) < 0.08:
        cleaned.pop()
    return _ensure_ccw(np.asarray(cleaned, dtype=np.float64))


def _clean_closed_poly_ccw(pts: np.ndarray) -> np.ndarray:
    """Deduplicate consecutive vertices and enforce CCW winding for asymmetric closed contours."""
    arr = np.asarray(pts, dtype=np.float64)
    cleaned = [arr[0]]
    for p in arr[1:]:
        if float(np.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1])) > 0.08:
            cleaned.append(p)
    if len(cleaned) > 2 and float(np.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1])) < 0.08:
        cleaned.pop()
    return _ensure_ccw(np.asarray(cleaned, dtype=np.float64))


def _build_quarter_round_nonconvex_slab(
    outer_ccw: np.ndarray,
    thick: float = 5.4,
    bev_top: float = 1.9,
    bev_bot: float = 0.55,
    n_top_steps: int = 8,
) -> mf.Manifold:
    """Self-intersection-free quarter-round filleted slab for arbitrary non-convex CCW contours."""
    cs_full = mf.CrossSection([_ensure_ccw(outer_ccw)])
    slabs: list[mf.Manifold] = []

    cs_b0 = cs_full.offset(-bev_bot, mf.JoinType.Round)
    cs_b1 = cs_full.offset(-0.42 * bev_bot, mf.JoinType.Round)
    if not cs_b0.is_empty():
        slabs.append(mf.Manifold.extrude(cs_b0, 0.55 * bev_bot + 0.12))
    if not cs_b1.is_empty():
        slabs.append(mf.Manifold.extrude(cs_b1, 0.55 * bev_bot + 0.14).translate([0.0, 0.0, 0.48 * bev_bot]))

    z_core_0 = max(0.35, 0.85 * bev_bot)
    z_core_1 = thick - bev_top + 0.12
    slabs.append(mf.Manifold.extrude(cs_full, max(0.8, z_core_1 - z_core_0)).translate([0.0, 0.0, z_core_0]))

    z_prev = thick - bev_top
    for k in range(1, n_top_steps + 1):
        frac = k / float(n_top_steps)
        ang = frac * 0.46 * math.pi
        inset = bev_top * (1.0 - math.cos(ang))
        z_hi = (thick - bev_top) + bev_top * math.sin(ang)
        cs_k = cs_full.offset(-inset, mf.JoinType.Round)
        if cs_k.is_empty():
            break
        z_lo = max(z_core_0, z_prev - 0.18)
        slabs.append(mf.Manifold.extrude(cs_k, max(0.22, z_hi - z_lo)).translate([0.0, 0.0, z_lo]))
        z_prev = z_hi

    return union_all(slabs)


def _eye_x_for_ipd(r_horiz: float, ipd_mm: float = 64.0) -> float:
    """Exact flat arc X-coordinate yielding `ipd_mm` 3D chord interpupillary distance after cylindrical wrap."""
    return r_horiz * math.asin(min(0.95, 0.5 * ipd_mm / r_horiz))


def _ellipse_poly(cx: float, cy: float, rx: float, ry: float, rot_deg: float = 0.0, n_seg: int = 44) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    x = rx * np.cos(ang)
    y = ry * np.sin(ang)
    if abs(rot_deg) > 1e-6:
        r = math.radians(rot_deg)
        c, s = math.cos(r), math.sin(r)
        x, y = c * x - s * y, s * x + c * y
    return _ensure_ccw(np.column_stack([cx + x, cy + y]))


def _almond_poly(
    cx: float, cy: float, rx: float, ry: float, rot_deg: float = 0.0, pinch: float = 0.30, n_seg: int = 44
) -> np.ndarray:
    """Smooth 44-pt pointed almond / insectoid eye aperture polygon (never chunky 8-pt!)."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    x = rx * np.cos(ang)
    y = ry * np.sin(ang) * (1.0 - pinch * (np.cos(ang) ** 2))
    if abs(rot_deg) > 1e-6:
        r = math.radians(rot_deg)
        c, s = math.cos(r), math.sin(r)
        x, y = c * x - s * y, s * x + c * y
    return _ensure_ccw(np.column_stack([cx + x, cy + y]))


def _scowl_halfmoon_eye_poly(
    cx: float, cy: float, rx: float, ry: float, rot_deg: float = 0.0, n_seg: int = 44
) -> np.ndarray:
    """Smooth 44-pt flat-topped grumpy Zote half-moon D-eye aperture with soft rounded corners."""
    # Upper lid: slightly flattened/scowling arch; lower lid: deep smooth semi-oval!
    n_top = n_seg // 2
    n_bot = n_seg - n_top
    t_top = np.linspace(0.0, math.pi, n_top, endpoint=False)
    x_top = rx * np.cos(t_top)
    y_top = 0.24 * ry * np.sin(t_top) + 0.14 * ry
    t_bot = np.linspace(math.pi, 2.0 * math.pi, n_bot, endpoint=False)
    x_bot = rx * np.cos(t_bot)
    y_bot = ry * np.sin(t_bot) + 0.14 * ry
    x = np.concatenate([x_top, x_bot])
    y = np.concatenate([y_top, y_bot])
    # Slight smooth Gaussian pass to soften the two lid corners smoothly
    x = 0.72 * x + 0.14 * np.roll(x, 1) + 0.14 * np.roll(x, -1)
    y = 0.72 * y + 0.14 * np.roll(y, 1) + 0.14 * np.roll(y, -1)
    if abs(rot_deg) > 1e-6:
        r = math.radians(rot_deg)
        c, s = math.cos(r), math.sin(r)
        x, y = c * x - s * y, s * x + c * y
    return _ensure_ccw(np.column_stack([cx + x, cy + y]))


def _make_single_beveled_eye_cutter(
    eye_poly: np.ndarray,
    thick: float = 5.4,
    front_flare: float = 1.15,
    back_flare: float = 1.07,
) -> mf.Manifold:
    """Single 3-tier flared bevel eye-aperture cutter (supports centered cyclops & asymmetric eyes!)."""
    ep = _ensure_ccw(np.asarray(eye_poly, dtype=np.float64))
    c = ep.mean(axis=0)
    e_back = c + back_flare * (ep - c)
    e_front = c + front_flare * (ep - c)
    return make_prism_from_rings(
        rings_xy=[e_back, ep, ep, e_front, e_front],
        rings_z=[-1.8, 0.65, thick - 1.35, thick + 0.75, thick + 9.5],
        close_bot_pt=[float(c[0]), float(c[1]), -1.8],
        close_top_pt=[float(c[0]), float(c[1]), thick + 9.5],
        name="hk_b2_eye_cut",
    )


def _make_mirrored_beveled_eye_cutter(
    eye_poly_R: np.ndarray,
    thick: float = 5.4,
    front_flare: float = 1.15,
    back_flare: float = 1.07,
) -> mf.Manifold:
    ep = _ensure_ccw(np.asarray(eye_poly_R, dtype=np.float64))
    if float(ep[:, 0].mean()) < 0.0:
        ep[:, 0] = -ep[:, 0]
        ep = _ensure_ccw(ep)
    return mirror_x_union(_make_single_beveled_eye_cutter(ep, thick=thick, front_flare=front_flare, back_flare=back_flare))


def _centerline_ribbon(
    spine_pts: list[tuple[float, float]],
    half_widths: list[float],
    profile_fn,
    n_s: int = 52,
    n_u: int = 22,
    z_base: float = 0.2,
    min_tip_w_mm: float = 0.9,
    name: str = "spine_rib",
) -> mf.Manifold:
    pts = np.asarray(spine_pts, dtype=np.float64)
    hw = np.asarray(half_widths, dtype=np.float64)
    assert len(pts) == len(hw) and len(pts) >= 3
    L_pts = np.zeros_like(pts)
    R_pts = np.zeros_like(pts)
    for i in range(len(pts)):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tl = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / tl, t[0] / tl
        L_pts[i] = [pts[i, 0] + hw[i] * nx, pts[i, 1] + hw[i] * ny]
        R_pts[i] = [pts[i, 0] - hw[i] * nx, pts[i, 1] - hw[i] * ny]
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_pts, R_pts, profile_fn,
            n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=min_tip_w_mm, name=name,
        )
    )


def _beveled_ring_ribbon_circle(
    cx: float, cy: float, r_in: float, r_out: float,
    z_foot: float = 1.8, z_peak: float = 6.2, n_seg: int = 64, n_u: int = 24,
    z_base: float = -0.5, fluted: bool = False, z_floor: float = 4.4, name: str = "ring",
) -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    p_in = np.column_stack([cx + r_in * ca, cy + r_in * sa])
    p_out = np.column_stack([cx + r_out * ca, cy + r_out * sa])
    prof = (
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.2, z_floor=z_floor)
        if fluted
        else prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=0.55)
    )
    return clip_flat_back_mm(build_closed_ring_ribbon_mm(p_in, p_out, prof, n_u=n_u, z_base=z_base, name=name))


def _beveled_oval_ring_ribbon(
    cx: float, cy: float, rx_in: float, ry_in: float, rx_out: float, ry_out: float,
    rot_deg: float = 0.0, z_foot: float = 4.6, z_peak: float = 8.4,
    n_seg: int = 56, n_u: int = 20, z_base: float = 1.0, fluted: bool = False,
    z_floor: float = 6.4, name: str = "oval_ring",
) -> mf.Manifold:
    p_in = _ellipse_poly(cx, cy, rx_in, ry_in, rot_deg=rot_deg, n_seg=n_seg)
    p_out = _ellipse_poly(cx, cy, rx_out, ry_out, rot_deg=rot_deg, n_seg=n_seg)
    prof = (
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.2, z_floor=z_floor)
        if fluted
        else prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=0.55)
    )
    return clip_flat_back_mm(build_closed_ring_ribbon_mm(p_in, p_out, prof, n_u=n_u, z_base=z_base, name=name))


def _apply_standard_charm_back(
    body: mf.Manifold,
    w_mm: float,
    h_mm: float,
    z_floor: float = 4.4,
    brooch_len: float = 28.0,
    mag_dia: float = 8.2,
    cy: float = 0.0,
) -> mf.Manifold:
    max_d = max(1.4, min(2.05, z_floor - 1.35))
    out = body
    if w_mm >= 36.0:
        out = apply_brooch_pin_channel(out, cx=0.0, cy=cy, length=min(brooch_len, 0.62 * w_mm), width=5.4, depth=min(1.75, max_d))
    out = apply_magnet_pocket(out, cx=0.0, cy=cy, dia=mag_dia if min(w_mm, h_mm) >= 30.0 else 6.2, depth=min(2.0, max_d))
    return out


def _build_hk_mask_shell(
    outer_ccw: np.ndarray,
    eye_cutters: list[mf.Manifold],
    relief_parts: list[mf.Manifold],
    bridge_coords: list[tuple[float, float]],
    thick: float = 5.6,
    r_horiz: float = 84.0,
    r_vert: float = 175.0,
    with_rig: bool = True,
    extra_cuts: list[mf.Manifold] | None = None,
    max_edge_mm: float = 2.5,
) -> mf.Manifold:
    """
    Universal Hollow Knight Batch 2 adult-wearable mannequin-fitted mask builder.
    Supports both mirrored symmetric masks and intentionally asymmetric masks (e.g. Zote!)
    and cyclops + binocular masks (e.g. Lurien!).
    Guarantees exact `+2` genus lock, `0.00 mm²` eye intrusion, `<= 0.008 mm` front poke!
    """
    shell = _build_quarter_round_nonconvex_slab(outer_ccw, thick=thick, bev_top=1.9, bev_bot=0.55, n_top_steps=8)
    flat = union_all([shell] + relief_parts) if relief_parts else shell

    all_cuts = list(eye_cutters)
    if extra_cuts:
        all_cuts.extend(extra_cuts)
    if all_cuts:
        flat = flat - union_all(all_cuts)

    flat = clip_flat_back_mm(flat)

    if with_rig:
        brs = [
            _make_clean_underside_bridge(bx, by, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.35)
            for bx, by in bridge_coords
        ]
        flat = union_all([flat] + brs)

    return apply_mw99_dome_wrap(flat, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


# ===========================================================================
# C010 — DUNG DEFENDER (OGRIM) — Five Great Knights
# ===========================================================================
def build_c010_dung_defender_mask(with_rig: bool = True) -> mf.Manifold:
    """H01a/H01b: Ogrim's towering lyre-horned rhinoceros-stag beetle knight half-mask (IPD=64 mm, exact +2 genus!)."""
    r_horiz = 88.0
    x_eye = _eye_x_for_ipd(r_horiz, 64.0)  # 32.75 mm

    # Canonical Boss_dung_defender.png: wide towering LYRE-SHAPED serrated stag-beetle pincer horns with deep open U-bowl
    # cradling Ogrim's central rhinoceros brow spur, broad armored beetle-jowl wings (X=±98mm), compact knight chin!
    right_pts = _spline_chain([
        # Central rhinoceros brow-horn tooth -> wide deep open lyre-U valley -> soaring outward-bowed inner stag-pincer!
        ([(0.0, 56.0), (12.0, 32.0), (36.0, 38.0), (52.0, 74.0), (42.0, 96.0)], 24),
        # Upper inner serration barb sweeping inward to tall stag-pincer apex (Y=+166mm!)
        ([(42.0, 96.0), (54.0, 118.0), (46.0, 148.0), (24.0, 166.0)], 22),
        # Massive bowed outer stag-horn sweeping down into WIDE armored beetle-jowl wings (X=+98mm) & armored chin!
        ([(24.0, 166.0), (68.0, 144.0), (80.0, 96.0), (68.0, 44.0), (96.0, 16.0), (98.0, -24.0), (64.0, -48.0), (0.0, -54.0)], 44),
    ])
    outer = _mirror_right_contour_to_ccw(right_pts)

    # Fierce narrow knightly beetle eyes at exact IPD=64.0 mm (44-pt smooth almond!)
    eye_r = _almond_poly(x_eye, -4.0, rx=13.8, ry=9.8, rot_deg=12.0, pinch=0.30, n_seg=44)
    eye_cuts = [_make_mirrored_beveled_eye_cutter(eye_r, thick=5.8)]

    rhino_spur = _centerline_ribbon(
        [(0.0, 52.0), (0.0, 26.0), (0.0, -4.0), (0.0, -30.0), (0.0, -50.0)],
        [2.6, 8.8, 9.6, 7.2, 3.0],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=lambda s: 10.6 - 1.4 * abs(s - 0.35), sharpness=0.72),
        n_s=48, n_u=22, z_base=0.6, name="ogrim_rhino_keel",
    )
    pincer_keel_r = _centerline_ribbon(
        [(48.0, 40.0), (68.0, 82.0), (64.0, 124.0), (46.0, 150.0), (26.0, 163.0)],
        [10.2, 11.4, 9.8, 6.8, 1.8],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=lambda s: 9.8 - 1.8 * s, sharpness=0.62),
        n_s=54, n_u=22, z_base=0.6, name="ogrim_pincer_keel",
    )
    brow_plate_r = _centerline_ribbon(
        [(4.0, 20.0), (32.0, 24.0), (66.0, 18.0), (88.0, 4.0)],
        [7.6, 8.4, 7.4, 5.2],
        prof_concave_fluted_band(z_foot=4.8, z_rim_in=9.0, z_rim_out=9.4, z_floor=6.8),
        n_s=40, n_u=20, z_base=0.6, name="ogrim_brow_plate",
    )
    jowl_armor_r = _centerline_ribbon(
        [(84.0, 4.0), (88.0, -24.0), (58.0, -42.0), (16.0, -48.0)],
        [7.4, 8.6, 7.2, 4.4],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=8.8, sharpness=0.52),
        n_s=40, n_u=20, z_base=0.6, name="ogrim_jowl",
    )
    v_cut_r = mf.Manifold.extrude(
        mf.CrossSection([_clean_closed_poly_ccw(np.array([
            [52.0, -13.2], [90.0, -11.2], [90.0, -12.8], [52.0, -14.8]
        ]))]),
        6.0,
    ).translate([0.0, 0.0, 4.5])
    reliefs = [rhino_spur, mirror_x_union(pincer_keel_r + brow_plate_r + jowl_armor_r)]
    return _build_hk_mask_shell(
        outer, eye_cuts, reliefs,
        bridge_coords=[(-68.0, -20.0), (68.0, -20.0)],
        thick=5.8, r_horiz=r_horiz, r_vert=175.0, with_rig=with_rig,
        extra_cuts=[mirror_x_union(v_cut_r)],
    )


def build_c010_defenders_crest_brooch() -> mf.Manifold:
    """H02: Defender's Crest horned pierced-pincer scarab charm brooch (`~54 x 66 mm`, open top U-pincers & side crescents!)."""
    # Compact heraldic Defender's Crest scarab shield with tall sweeping horned pincers & wide open side crescents (genus >= 2!)
    pincer_arc_r = _centerline_ribbon(
        [(0.0, -24.0), (16.0, -18.0), (24.0, 2.0), (22.0, 24.0), (12.0, 36.0), (15.0, 22.0)],
        [4.2, 4.4, 4.6, 4.2, 2.6, 1.8],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.2, z_rim_out=9.4, z_floor=6.6),
        n_s=56, n_u=22, z_base=0.0, name="dc_pincer",
    )
    shield_poly = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 14.0), (10.0, 8.0), (13.5, -6.0), (9.5, -20.0), (0.0, -26.0)], 30),
    ]))
    shield_slab = _build_quarter_round_nonconvex_slab(shield_poly, thick=7.0, bev_top=1.5, bev_bot=0.45, n_top_steps=7)
    side_strut_r = _centerline_ribbon(
        [(10.0, -10.0), (17.0, -9.0), (22.0, -7.0)], [3.2, 3.2, 3.0],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=7.8, sharpness=0.58), n_s=20, n_u=14, z_base=0.0, name="dc_strut",
    )
    elytra_side_r = _centerline_ribbon(
        [(2.5, -20.0), (10.0, -6.0), (11.0, 6.0), (6.0, 12.0)],
        [3.2, 5.2, 4.8, 2.4],
        prof_acanthus_blade(z_foot_L=4.4, z_foot_R=4.4, z_peak_fn=10.2, ridge_u=0.42),
        n_s=40, n_u=20, z_base=2.0, name="dc_elytra",
    )
    center_chevron = _centerline_ribbon(
        [(0.0, 14.0), (0.0, 2.0), (0.0, -12.0), (0.0, -23.0)],
        [4.0, 6.4, 4.8, 2.0],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=10.8, sharpness=0.68),
        n_s=40, n_u=20, z_base=2.0, name="dc_center",
    )
    vgroove_r = _centerline_ribbon(
        [(1.0, -17.0), (5.5, -5.0), (6.5, 7.0)],
        [0.8, 0.9, 0.8],
        prof_baroque_keel(z_foot=5.8, z_peak_fn=12.0, sharpness=0.80),
        n_s=24, n_u=10, z_base=5.8, name="dc_vg",
    )
    studs = mirror_x_union(make_domed_bead_mm(22.5, 16.0, 2.5, 2.5, z_base=2.0, z_foot=6.2, z_peak=9.4, n_ang=22, n_rad=7))
    body = (shield_slab + mirror_x_union(pincer_arc_r + side_strut_r + elytra_side_r) + center_chevron + studs) - mirror_x_union(vgroove_r)
    m = clip_flat_back(body, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-8.0, length=20.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=-8.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c010_beetle_shoulder_pauldron() -> mf.Manifold:
    """H03: Curved Ogrim deep-crescent horned beetle-carapace shoulder guard (`~186 x 122 mm`, sweeping wing-arch!)."""
    # Deep sweeping U-collar crescent beetle carapace shell with dramatic pointed horn-wing tips (`~186 x 122 mm`)
    lame1 = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 26.0), (36.0, 38.0), (76.0, 56.0), (102.0, 28.0), (82.0, 2.0), (42.0, 6.0), (0.0, -2.0)], 40),
    ]))
    lame2 = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 12.0), (46.0, 20.0), (92.0, 12.0), (96.0, -18.0), (56.0, -34.0), (0.0, -24.0)], 40),
    ]))
    lame3 = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, -10.0), (50.0, -12.0), (82.0, -30.0), (66.0, -56.0), (26.0, -48.0), (0.0, -64.0)], 38),
    ]))
    s1 = _build_quarter_round_nonconvex_slab(lame1, thick=7.2, bev_top=1.8, bev_bot=0.45, n_top_steps=7)
    s2 = _build_quarter_round_nonconvex_slab(lame2, thick=6.4, bev_top=1.6, bev_bot=0.45, n_top_steps=6)
    s3 = _build_quarter_round_nonconvex_slab(lame3, thick=5.4, bev_top=1.4, bev_bot=0.45, n_top_steps=6)

    dorsal_keel = _centerline_ribbon(
        [(0.0, 24.0), (0.0, -4.0), (0.0, -32.0), (0.0, -60.0)],
        [7.4, 8.8, 7.6, 3.6],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=10.6, sharpness=0.68),
        n_s=44, n_u=22, z_base=0.5, name="ogrim_p_keel",
    )
    band1_r = _centerline_ribbon(
        [(6.0, 18.0), (42.0, 28.0), (76.0, 44.0), (94.0, 26.0)], [5.2, 5.8, 5.4, 3.4],
        prof_concave_fluted_band(z_foot=5.2, z_rim_in=9.6, z_rim_out=9.8, z_floor=7.2),
        n_s=44, n_u=20, z_base=0.6, name="ogrim_p_b1",
    )
    band2_r = _centerline_ribbon(
        [(6.0, -2.0), (46.0, 4.0), (80.0, -4.0), (88.0, -18.0)], [4.8, 5.4, 4.8, 3.4],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=9.0, sharpness=0.56),
        n_s=44, n_u=20, z_base=0.6, name="ogrim_p_b2",
    )
    band3_r = _centerline_ribbon(
        [(6.0, -28.0), (42.0, -28.0), (66.0, -46.0)], [4.4, 4.8, 3.4],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=8.2, sharpness=0.56),
        n_s=36, n_u=18, z_base=0.6, name="ogrim_p_b3",
    )
    rivets = mirror_x_union(union_all([
        make_domed_bead_mm(66.0, 34.0, 3.8, 3.8, z_base=2.0, z_foot=6.8, z_peak=10.2, n_ang=24, n_rad=8),
        make_domed_bead_mm(74.0, -8.0, 3.4, 3.4, z_base=2.0, z_foot=6.0, z_peak=9.2, n_ang=22, n_rad=8),
        make_domed_bead_mm(54.0, -42.0, 3.0, 3.0, z_base=2.0, z_foot=5.2, z_peak=8.4, n_ang=22, n_rad=7),
    ]))
    flat = clip_flat_back_mm(union_all([s1, s2, s3, dorsal_keel, mirror_x_union(band1_r + band2_r + band3_r), rivets]))
    brs = [
        _make_clean_underside_bridge(0.0, 10.0, tun_w=16.0, tun_h=3.2, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(-62.0, -6.0, tun_w=16.0, tun_h=3.2, length=10.0, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(62.0, -6.0, tun_w=16.0, tun_h=3.2, length=10.0, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=108.0, r_vert=150.0, bridges=None, max_edge_mm=2.5)


def build_c010_chitin_waist_clasp() -> mf.Manifold:
    """H04: Ultra-wide winged beetle-mandible Great Knight waist belt clasp (`~160 x 46 mm`, pierced belt loops!)."""
    # Wide dramatic beetle-mandible frame with open side belt-strap bays (genus >= 2)
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 22.0), (26.0, 20.0), (54.0, 14.0), (78.0, 20.0), (72.0, 0.0), (78.0, -18.0), (50.0, -14.0), (24.0, -21.0), (0.0, -23.0)], 44),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=7.0, bev_top=1.6, bev_bot=0.45, n_top_steps=7)
    slot_r = _clean_closed_poly_ccw(np.array([[42.0, 9.0], [64.0, 11.0], [62.0, -10.0], [42.0, -9.0]]))
    slot_cuts = [_make_mirrored_beveled_eye_cutter(slot_r, thick=7.0, front_flare=1.10, back_flare=1.04)]

    wing_rib_r = _centerline_ribbon(
        [(16.0, 14.0), (46.0, 12.0), (72.0, 15.0)], [4.0, 4.2, 2.2],
        prof_baroque_keel(z_foot=5.4, z_peak_fn=9.6, sharpness=0.68), n_s=40, n_u=18, z_base=2.0, name="og_w1",
    )
    wing_lo_r = _centerline_ribbon(
        [(16.0, -14.0), (46.0, -12.0), (72.0, -14.0)], [4.0, 4.2, 2.2],
        prof_baroque_keel(z_foot=5.4, z_peak_fn=9.4, sharpness=0.68), n_s=40, n_u=18, z_base=2.0, name="og_w2",
    )
    center_ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=12.0, r_out=19.0, z_foot=5.0, z_peak=9.8, n_seg=60, n_u=22, fluted=True, z_floor=7.4, z_base=2.0, name="og_cring")
    center_boss = make_domed_bead_mm(0.0, 0.0, 13.0, 13.0, z_base=2.0, z_foot=5.6, z_peak=10.8, n_ang=36, n_rad=10)
    crest_v = _centerline_ribbon(
        [(-8.0, 5.5), (0.0, -8.0), (8.0, 5.5)], [2.6, 3.4, 2.6],
        prof_baroque_keel(z_foot=8.2, z_peak_fn=12.0, sharpness=0.72), n_s=32, n_u=16, z_base=5.0, name="og_cv",
    )
    studs = mirror_x_union(make_domed_bead_mm(32.0, 0.0, 4.0, 4.0, z_base=2.0, z_foot=6.4, z_peak=9.8, n_ang=24, n_rad=8))
    m = clip_flat_back((slab - union_all(slot_cuts)) + mirror_x_union(wing_rib_r + wing_lo_r) + center_ring + center_boss + crest_v + studs, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=34.0, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-30.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=30.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c010_p01_carapace_armband() -> mf.Manifold:
    """P01: Curved Ogrim segmented forearm/bicep carapace plate."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 22.0), (26.0, 18.0), (38.0, 6.0), (34.0, -14.0), (16.0, -21.0), (0.0, -22.0)], 28),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.4, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    band = _centerline_ribbon(
        [(-30.0, 0.0), (0.0, 6.0), (30.0, 0.0)], [4.4, 5.8, 4.4],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=7.8, sharpness=0.60), n_s=34, n_u=18, z_base=0.6, name="og_armb",
    )
    flat = clip_flat_back_mm(slab + band)
    brs = [
        _make_clean_underside_bridge(-22.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.0, axis="y", base_embed=1.3),
        _make_clean_underside_bridge(22.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.0, axis="y", base_embed=1.3),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=52.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c010_p02_beetle_cape_stud() -> mf.Manifold:
    """P02: Horned scarab-beetle cape button stud with recessed flush stitch tunnel."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 18.0), (13.0, 14.0), (17.0, 0.0), (12.0, -15.0), (0.0, -18.0)], 24),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    dome = make_domed_bead_mm(0.0, -2.0, 10.5, 11.5, z_base=2.0, z_foot=5.0, z_peak=8.8, n_ang=28, n_rad=9)
    horn_r = _centerline_ribbon(
        [(3.0, 6.0), (8.5, 12.0), (4.0, 16.0)], [2.4, 2.2, 1.2],
        prof_baroque_keel(z_foot=5.0, z_peak_fn=8.2, sharpness=0.65), n_s=20, n_u=12, z_base=2.0, name="og_sh",
    )
    m = clip_flat_back(slab + dome + mirror_x_union(horn_r), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c010_p03_five_knights_crest() -> mf.Manifold:
    """P03: Five Great Knights heraldic lapel order shield badge."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 28.0), (19.0, 22.0), (22.0, 2.0), (14.0, -18.0), (0.0, -28.0)], 28),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.2, bev_top=1.4, bev_bot=0.4, n_top_steps=5)
    bay_cs = mf.CrossSection([outer]).offset(-4.2, mf.JoinType.Round)
    bay = mf.Manifold.extrude(bay_cs, 2.5).translate([0.0, 0.0, 4.4])
    star = make_radial_star_mm(0.0, 2.0, n_points=5, r_outer_even=13.5, r_outer_odd=13.5, r_valley=5.6, z_base=3.0, z_skirt=5.2, z_valley=6.4, z_apex=9.2)
    m = clip_flat_back((slab - bay) + star, z_min=0.0)
    m = _apply_standard_charm_back(m, 44.0, 56.0, z_floor=4.3, brooch_len=25.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C011 — ZOTE THE MIGHTY (Knight of Great Renown)
# ===========================================================================
def build_c011_zote_mask(with_rig: bool = True) -> mf.Manifold:
    """H01a/H01b: Scowling curved Zote bug-vessel half-mask with asymmetric grumpy brow & dramatically flared cheek-horns."""
    r_horiz = 82.0
    x_eye = _eye_x_for_ipd(r_horiz, 64.0)  # 32.88 mm

    # Canonical Npc_zote.png upside-down trapezoidal silhouette:
    # Compact narrow upper forehead -> wide open U-gap between asymmetric crooked horns (right forked +118, left bent +98)
    # -> DRAMATICALLY FLARED angular wide Zote cheek-horns jutting out to X=±94mm at the lower jaw!
    full_pts = _spline_chain([
        ([(0.0, 32.0), (20.0, 34.0), (30.0, 62.0), (24.0, 92.0), (14.0, 108.0)], 22),
        ([(14.0, 108.0), (32.0, 96.0), (46.0, 118.0)], 16),
        ([(46.0, 118.0), (56.0, 86.0), (54.0, 40.0), (68.0, 6.0), (96.0, -26.0), (80.0, -54.0), (0.0, -56.0)], 40),
        ([(0.0, -56.0), (-78.0, -54.0), (-94.0, -24.0), (-66.0, 8.0), (-54.0, 40.0), (-62.0, 74.0), (-48.0, 98.0)], 38),
        ([(-48.0, 98.0), (-34.0, 84.0), (-32.0, 58.0), (-20.0, 34.0), (0.0, 32.0)], 22),
    ])
    outer = _clean_closed_poly_ccw(full_pts)

    eye_R = _scowl_halfmoon_eye_poly(x_eye, -2.0, rx=14.0, ry=13.0, rot_deg=14.0, n_seg=44)
    eye_L = _scowl_halfmoon_eye_poly(-x_eye, 0.0, rx=13.8, ry=12.6, rot_deg=-9.0, n_seg=44)
    eye_cuts = [
        _make_single_beveled_eye_cutter(eye_R, thick=5.6),
        _make_single_beveled_eye_cutter(eye_L, thick=5.6),
    ]

    grumpy_brow = _centerline_ribbon(
        [(-50.0, 20.0), (-24.0, 22.0), (0.0, 12.0), (24.0, 18.0), (50.0, 24.0)],
        [6.6, 8.0, 9.0, 8.0, 6.6],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=9.0, sharpness=0.65),
        n_s=52, n_u=22, z_base=0.6, name="zote_brow",
    )
    horn_R_keel = _centerline_ribbon(
        [(36.0, 36.0), (46.0, 66.0), (46.0, 94.0), (44.0, 114.0)],
        [8.4, 9.0, 6.8, 1.8],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=8.8, sharpness=0.58), n_s=40, n_u=20, z_base=0.6, name="zote_hr",
    )
    horn_R_inner = _centerline_ribbon(
        [(34.0, 76.0), (24.0, 94.0), (16.0, 105.0)],
        [6.0, 4.6, 1.6],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=8.2, sharpness=0.58), n_s=26, n_u=16, z_base=0.6, name="zote_hri",
    )
    horn_L_keel = _centerline_ribbon(
        [(-40.0, 36.0), (-50.0, 62.0), (-50.0, 84.0), (-47.0, 95.0)],
        [8.6, 9.0, 6.4, 2.0],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=8.6, sharpness=0.55), n_s=38, n_u=20, z_base=0.6, name="zote_hl",
    )
    cheek_flare_R = _centerline_ribbon(
        [(62.0, 0.0), (84.0, -24.0), (68.0, -46.0), (24.0, -48.0)],
        [6.4, 8.8, 7.2, 4.4],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=8.8, sharpness=0.50), n_s=38, n_u=18, z_base=0.6, name="zote_cfr",
    )
    cheek_flare_L = _centerline_ribbon(
        [(-60.0, 2.0), (-82.0, -22.0), (-66.0, -46.0), (-24.0, -48.0)],
        [6.4, 8.8, 7.2, 4.4],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=8.8, sharpness=0.50), n_s=38, n_u=18, z_base=0.6, name="zote_cfl",
    )
    scowl_lip = _centerline_ribbon(
        [(-24.0, -38.0), (-10.0, -30.0), (2.0, -29.0), (14.0, -32.0), (26.0, -40.0)],
        [4.2, 5.2, 5.6, 5.0, 4.0],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=8.6, sharpness=0.72), n_s=36, n_u=18, z_base=0.6, name="zote_scowl_lip",
    )
    frown_poly = _spline_chain([
        ([(-20.0, -38.5), (-8.0, -31.5), (2.0, -30.5), (12.0, -33.0), (22.0, -40.0)], 22),
        ([(22.0, -40.0), (20.5, -42.2), (11.0, -35.5), (2.0, -33.2), (-8.0, -34.2), (-18.5, -40.8), (-20.0, -38.5)], 24),
    ])
    frown_cut = mf.Manifold.extrude(mf.CrossSection([_clean_closed_poly_ccw(frown_poly)]), 7.0).translate([0.0, 0.0, 4.2])

    reliefs = [grumpy_brow, horn_R_keel, horn_R_inner, horn_L_keel, cheek_flare_R, cheek_flare_L, scowl_lip]
    return _build_hk_mask_shell(
        outer, eye_cuts, reliefs,
        bridge_coords=[(-68.0, -26.0), (68.0, -26.0)],
        thick=5.6, r_horiz=r_horiz, r_vert=158.0, with_rig=with_rig,
        extra_cuts=[frown_cut],
    )


def build_c011_life_ender_brooch() -> mf.Manifold:
    """H02: Life Ender carved shellwood nail charm brooch (`~54 x 118 mm`, hand-hewn crooked wood!)."""
    # Crooked hand-carved wooden nail with battle chips & notched edges (distinct from metallic hilts!)
    blade_pts = _spline_chain([
        ([(0.0, 58.0), (14.0, 38.0), (18.0, 12.0), (12.0, 6.0), (19.0, -4.0), (16.0, -22.0), (24.0, -26.0), (22.0, -34.0)], 38),
        ([(22.0, -34.0), (9.0, -36.0), (10.0, -52.0), (12.0, -58.0), (0.0, -60.0), (-11.0, -57.0), (-9.0, -36.0), (-24.0, -33.0)], 34),
        ([(-24.0, -33.0), (-22.0, -24.0), (-15.0, -22.0), (-18.0, 4.0), (-11.0, 14.0), (-16.0, 22.0), (-12.0, 42.0), (0.0, 58.0)], 38),
    ])
    outer = _clean_closed_poly_ccw(blade_pts)
    slab = _build_quarter_round_nonconvex_slab(outer, thick=7.2, bev_top=1.7, bev_bot=0.45, n_top_steps=7)

    # Raised shellwood blade spine + organic wood-grain bark flutes + wrapped cloth grip + pommel knot!
    spine = _centerline_ribbon(
        [(-1.0, 52.0), (1.0, 20.0), (-1.0, -16.0), (0.0, -54.0)],
        [2.2, 6.8, 7.6, 5.2],
        prof_baroque_keel(z_foot=5.2, z_peak_fn=10.6, sharpness=0.65), n_s=52, n_u=22, z_base=1.5, name="le_spine",
    )
    grain1 = _centerline_ribbon(
        [(-8.0, 36.0), (-11.0, 8.0), (-8.0, -18.0)], [2.6, 3.2, 2.6],
        prof_baroque_keel(z_foot=5.4, z_peak_fn=8.8, sharpness=0.52), n_s=34, n_u=16, z_base=2.0, name="le_g1",
    )
    grain2 = _centerline_ribbon(
        [(9.0, 32.0), (11.5, 4.0), (8.5, -18.0)], [2.6, 3.2, 2.6],
        prof_baroque_keel(z_foot=5.4, z_peak_fn=8.8, sharpness=0.52), n_s=34, n_u=16, z_base=2.0, name="le_g2",
    )
    crossguard = _centerline_ribbon(
        [(-22.0, -29.0), (0.0, -26.0), (22.0, -30.0)], [5.0, 6.2, 5.0],
        prof_concave_fluted_band(z_foot=5.0, z_rim_in=10.4, z_rim_out=10.8, z_floor=7.8),
        n_s=40, n_u=20, z_base=1.5, name="le_guard",
    )
    wraps = union_all([
        _centerline_ribbon([(-10.0, wy - 1.5), (0.0, wy), (10.0, wy + 1.5)], [2.4, 2.8, 2.4],
                           prof_baroque_keel(z_foot=5.0, z_peak_fn=9.8, sharpness=0.45), n_s=22, n_u=14, z_base=1.5, name="le_w")
        for wy in (-39.0, -45.5, -52.0)
    ])
    guard_boss = make_domed_bead_mm(0.0, -28.0, 6.2, 5.4, z_base=3.0, z_foot=7.8, z_peak=11.6, n_ang=28, n_rad=9)
    m = clip_flat_back(slab + spine + grain1 + grain2 + crossguard + wraps + guard_boss, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=4.0, length=24.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=14.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-28.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c011_fiftyseven_precepts_pin() -> mf.Manifold:
    """H03: 57 Precepts T-bar tattered-cloak heraldic scroll banner pin (`~92 x 122 mm`, deep swallowtail tatters!)."""
    # Dramatic T-shaped unfurled precept scroll: wide wood scroll rod at top (X=±46) + narrow unfurled tattered cloth (X=±23) with deep forked tails!
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 60.0), (36.0, 58.0), (46.0, 54.0), (46.0, 40.0), (24.0, 38.0), (22.0, 4.0), (26.0, -24.0), (24.0, -56.0)], 38),
        # Deep jagged tattered swallowtail hem notches!
        ([(24.0, -56.0), (14.0, -30.0), (8.0, -60.0), (2.0, -36.0), (0.0, -42.0)], 24),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.8, bev_top=1.5, bev_bot=0.45, n_top_steps=7)
    bay_cs = mf.CrossSection([outer]).offset(-5.0, mf.JoinType.Round)
    bay = mf.Manifold.extrude(bay_cs, 2.6).translate([0.0, 0.0, 4.6])

    dowel = _centerline_ribbon(
        [(-44.0, 48.0), (0.0, 50.0), (44.0, 48.0)], [5.6, 6.4, 5.6],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=10.6, sharpness=0.45), n_s=48, n_u=20, z_base=2.0, name="pr_dowel",
    )
    caps = mirror_x_union(make_domed_bead_mm(44.0, 48.0, 5.0, 6.2, z_base=2.0, z_foot=6.2, z_peak=11.0, n_ang=26, n_rad=8))
    seal_ring = _beveled_ring_ribbon_circle(0.0, 22.0, r_in=7.4, r_out=12.6, z_foot=4.4, z_peak=9.2, n_seg=48, n_u=18, z_base=2.5, name="pr_seal")
    seal_horns = mirror_x_union(_centerline_ribbon(
        [(2.5, 20.0), (6.5, 26.0), (4.5, 32.0)], [2.0, 1.8, 1.0],
        prof_baroque_keel(z_foot=5.0, z_peak_fn=9.8, sharpness=0.65), n_s=22, n_u=14, z_base=3.0, name="pr_sh",
    ))
    seal_core = make_domed_bead_mm(0.0, 21.0, 8.0, 8.0, z_base=2.5, z_foot=5.0, z_peak=9.4, n_ang=28, n_rad=8)
    lines = union_all([
        _centerline_ribbon([(-w, ly), (0.0, ly - 1.0), (w, ly)], [1.9, 2.1, 1.9],
                           prof_baroque_keel(z_foot=4.4, z_peak_fn=8.4, sharpness=0.65), n_s=28, n_u=14, z_base=2.5, name="pr_ln")
        for w, ly in ((14.0, 3.0), (15.5, -6.0), (13.0, -15.0), (14.5, -24.0))
    ])
    m = clip_flat_back((slab - bay) + dowel + caps + seal_ring + seal_core + seal_horns + lines, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=20.0, length=26.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=20.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-10.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c011_crooked_chitin_buckle() -> mf.Manifold:
    """H04: Zote's wide openwork crooked asymmetric chitin belt buckle (`~128 x 60 mm`, large twin strap windows!)."""
    # Wide angular jagged asymmetric chitin belt frame with HUGE open twin strap bays (~45% open interior!)
    outer = _clean_closed_poly_ccw(_spline_chain([
        ([(-62.0, 22.0), (-28.0, 26.0), (0.0, 32.0), (34.0, 28.0), (64.0, 18.0),
          (58.0, -24.0), (24.0, -30.0), (-6.0, -24.0), (-36.0, -29.0), (-64.0, -16.0), (-62.0, 22.0)], 56),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=8.0, bev_top=1.8, bev_bot=0.45, n_top_steps=8)

    win_L = _clean_closed_poly_ccw(np.array([[-49.0, 13.0], [-11.0, 16.0], [-11.0, -14.0], [-50.0, -10.0]]))
    win_R = _clean_closed_poly_ccw(np.array([[10.0, 17.0], [49.0, 11.0], [46.0, -14.0], [10.0, -16.0]]))
    cuts = [
        _make_single_beveled_eye_cutter(win_L, thick=8.0, front_flare=1.12, back_flare=1.05),
        _make_single_beveled_eye_cutter(win_R, thick=8.0, front_flare=1.12, back_flare=1.05),
    ]
    top_crest = _centerline_ribbon(
        [(-56.0, 18.0), (-20.0, 22.0), (14.0, 26.0), (56.0, 15.0)],
        [4.8, 5.6, 5.8, 4.4],
        prof_concave_fluted_band(z_foot=5.8, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.2),
        n_s=48, n_u=20, z_base=2.5, name="zb_top",
    )
    bot_crest = _centerline_ribbon(
        [(-56.0, -14.0), (-20.0, -22.0), (16.0, -24.0), (52.0, -18.0)],
        [4.6, 5.4, 5.6, 4.4],
        prof_baroque_keel(z_foot=5.8, z_peak_fn=10.4, sharpness=0.65),
        n_s=48, n_u=20, z_base=2.5, name="zb_bot",
    )
    prong = _centerline_ribbon(
        [(-4.0, 0.0), (18.0, 1.0), (48.0, -1.0)], [4.4, 3.8, 2.4],
        prof_baroque_keel(z_foot=5.8, z_peak_fn=11.0, sharpness=0.72), n_s=32, n_u=16, z_base=3.0, name="zb_prong",
    )
    rivets = union_all([
        make_domed_bead_mm(rx, ry, 3.4, 3.4, z_base=3.0, z_foot=7.2, z_peak=10.8, n_ang=22, n_rad=8)
        for rx, ry in ((-56.0, 14.0), (-57.0, -12.0), (57.0, 12.0), (52.0, -16.0), (0.0, 24.0), (0.0, -20.0))
    ])
    m = clip_flat_back((slab - union_all(cuts)) + top_crest + bot_crest + prong + rivets, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=-56.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_magnet_pocket(m, cx=54.0, cy=0.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c011_p01_golden_zote_charm() -> mf.Manifold:
    """P01: Bretta's Golden Zote statue relief charm pendant."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 26.0), (15.0, 22.0), (21.0, 4.0), (16.0, -18.0), (0.0, -26.0)], 28),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.2, bev_top=1.4, bev_bot=0.4, n_top_steps=5)
    bust = make_domed_bead_mm(0.0, -4.0, 12.5, 11.0, z_base=2.0, z_foot=5.2, z_peak=8.8, n_ang=28, n_rad=9)
    head = make_domed_bead_mm(0.0, 10.0, 8.5, 8.5, z_base=2.0, z_foot=5.4, z_peak=9.2, n_ang=26, n_rad=8)
    horns = mirror_x_union(_centerline_ribbon(
        [(4.0, 14.0), (8.0, 20.0), (6.0, 24.0)], [2.2, 2.0, 1.1],
        prof_baroque_keel(z_foot=5.2, z_peak_fn=8.6, sharpness=0.65), n_s=18, n_u=12, z_base=2.0, name="gz_h",
    ))
    eye = make_jump_ring_eyelet(0.0, 29.0, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=5.6, bevel=0.7, n_seg=32)
    m = clip_flat_back(slab + bust + head + horns + eye, z_min=0.0)
    m = _apply_standard_charm_back(m, 42.0, 52.0, z_floor=4.4, brooch_len=24.0)
    return _ground_manifold(m, center_xy=True)


def build_c011_p02_tattered_hem_clasp() -> mf.Manifold:
    """P02: Jagged tattered-cloak hem clasp with flush stitch tunnel."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 20.0), (15.0, 16.0), (18.0, -4.0), (12.0, -18.0), (5.0, -12.0), (0.0, -21.0)], 26),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    rib = _centerline_ribbon(
        [(0.0, 15.0), (0.0, -2.0), (0.0, -16.0)], [4.2, 5.2, 2.2],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=7.8, sharpness=0.65), n_s=24, n_u=14, z_base=2.0, name="th_rib",
    )
    m = clip_flat_back(slab + rib, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=2.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c011_p03_colosseum_fool_stud() -> mf.Manifold:
    """P03: Colosseum of Fools horned arena stud with magnet pocket."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 14.0), (10.0, 16.0), (16.0, 4.0), (13.0, -12.0), (0.0, -16.0)], 24),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 6.0, 8.2, z_base=2.5, z_girdle=6.2, z_apex=8.8)
    m = clip_flat_back(slab + gem, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C012 — NAILMASTERS (ORO, MATO & SHEO) — Hallownest Nail Sages
# ===========================================================================
def build_c012_nailmasters_glory_medallion() -> mf.Manifold:
    """H01: Nailmaster's Glory splayed 7-petal lotus-crown armor relief charm medallion (`~114 x 106 mm`, deep splayed petal silhouette!)."""
    # Dramatic splayed 7-petal star-lotus silhouette (deep V-notches between sweeping armor petals, zero filled-oval blob!)
    parts: list[mf.Manifold] = []
    petal_lo_r = _centerline_ribbon(
        [(0.0, -40.0), (22.0, -34.0), (44.0, -14.0), (56.0, 4.0)],
        [6.8, 10.2, 8.8, 2.2],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=8.8, ridge_u=0.45),
        n_s=48, n_u=22, z_base=0.0, name="ng_p1",
    )
    petal_mid_r = _centerline_ribbon(
        [(0.0, -34.0), (20.0, -16.0), (36.0, 12.0), (40.0, 38.0)],
        [6.6, 10.0, 8.6, 2.2],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=9.8, ridge_u=0.46),
        n_s=48, n_u=22, z_base=0.0, name="ng_p2",
    )
    petal_hi_r = _centerline_ribbon(
        [(0.0, -24.0), (12.0, 2.0), (18.0, 30.0), (16.0, 48.0)],
        [5.8, 8.2, 6.8, 2.0],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=10.8, sharpness=0.68),
        n_s=44, n_u=20, z_base=0.0, name="ng_p3",
    )
    center_nail = _centerline_ribbon(
        [(0.0, -48.0), (0.0, -12.0), (0.0, 24.0), (0.0, 56.0)],
        [4.8, 13.6, 10.6, 2.0],
        prof_baroque_keel(z_foot=2.6, z_peak_fn=12.0, sharpness=0.72),
        n_s=52, n_u=24, z_base=0.0, name="ng_center",
    )
    core_hub = make_domed_bead_mm(0.0, -16.0, 20.0, 20.0, z_base=0.0, z_foot=4.2, z_peak=9.8, n_ang=40, n_rad=10)
    boss = make_faceted_diamond_gem_mm(0.0, -12.0, 6.2, 9.8, z_base=6.0, z_girdle=10.4, z_apex=13.4)
    parts.extend([mirror_x_union(petal_lo_r + petal_mid_r + petal_hi_r), center_nail, core_hub, boss])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-14.0, length=32.0, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=-14.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=14.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c012_martial_shoulder_guard() -> mf.Manifold:
    """H02: Tall slender 5-tier martial dojo lamellar sode curved shoulder-wrap guard (`~64 x 154 mm`, aspect 2.4:1!)."""
    # Slender 5-tier deeply notched rectangular dojo sode (aspect ~2.4:1!)
    def _lame_poly(hw: float, y_top: float, y_bot: float, dip: float = 5.0) -> np.ndarray:
        return _mirror_right_contour_to_ccw(_spline_chain([
            ([(0.0, y_top), (0.76 * hw, y_top), (hw, y_top - 3.0), (0.82 * hw, 0.5 * (y_top + y_bot)),
              (hw, y_bot + 3.0), (0.76 * hw, y_bot), (0.0, y_bot - dip)], 30),
        ]))

    cap = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 82.0), (9.0, 66.0), (24.0, 70.0), (31.0, 58.0), (31.0, 46.0), (0.0, 42.0)], 28),
    ]))
    s0 = _build_quarter_round_nonconvex_slab(cap, thick=7.2, bev_top=1.7, bev_bot=0.45, n_top_steps=7)
    s1 = _build_quarter_round_nonconvex_slab(_lame_poly(32.0, 50.0, 24.0, 5.0), thick=6.6, bev_top=1.6, bev_bot=0.45, n_top_steps=6)
    s2 = _build_quarter_round_nonconvex_slab(_lame_poly(31.5, 28.0, 0.0, 5.0), thick=6.2, bev_top=1.5, bev_bot=0.45, n_top_steps=6)
    s3 = _build_quarter_round_nonconvex_slab(_lame_poly(31.0, 4.0, -24.0, 5.0), thick=5.8, bev_top=1.4, bev_bot=0.45, n_top_steps=6)
    s4 = _build_quarter_round_nonconvex_slab(_lame_poly(30.0, -20.0, -48.0, 5.0), thick=5.4, bev_top=1.3, bev_bot=0.45, n_top_steps=5)
    s5 = _build_quarter_round_nonconvex_slab(_lame_poly(28.5, -44.0, -70.0, 7.0), thick=5.0, bev_top=1.3, bev_bot=0.45, n_top_steps=5)

    cord_r = _centerline_ribbon(
        [(16.5, 60.0), (16.5, 14.0), (16.0, -26.0), (15.0, -64.0)],
        [3.6, 3.8, 3.6, 3.0],
        prof_concave_fluted_band(z_foot=4.6, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.8),
        n_s=56, n_u=20, z_base=0.6, name="nm_cord",
    )
    knots_r = union_all([
        make_domed_bead_mm(16.5, ky, 3.8, 2.8, z_base=2.0, z_foot=6.4, z_peak=9.8, n_ang=22, n_rad=8)
        for ky in (38.0, 14.0, -10.0, -34.0, -56.0)
    ])
    center_emblem = _centerline_ribbon(
        [(0.0, 78.0), (0.0, 28.0), (0.0, -22.0), (0.0, -66.0)],
        [4.4, 5.8, 5.2, 2.8],
        prof_baroque_keel(z_foot=4.8, z_peak_fn=9.8, sharpness=0.70),
        n_s=56, n_u=20, z_base=0.6, name="nm_spine",
    )
    flat = clip_flat_back_mm(union_all([s0, s1, s2, s3, s4, s5, mirror_x_union(cord_r + knots_r), center_emblem]))
    brs = [
        _make_clean_underside_bridge(0.0, 52.0, tun_w=16.0, tun_h=3.2, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(-17.0, -14.0, tun_w=14.0, tun_h=3.0, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(17.0, -14.0, tun_w=14.0, tun_h=3.0, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=78.0, r_vert=175.0, bridges=None, max_edge_mm=2.5)


def build_c012_sheo_palette_brush_brooch() -> mf.Manifold:
    """H03: Paintmaster Sheo sculpted artist's crescent-kidney palette crossed by a dramatic 145mm paintbrush (`~136 x 106 mm`)."""
    # Deeply notched crescent-kidney palette with LARGE open thumb cutout, dramatically pierced by Sheo's long 145mm brush!
    pal_pts = _clean_closed_poly_ccw(_spline_chain([
        ([(-40.0, -2.0), (-34.0, 22.0), (-6.0, 32.0), (24.0, 26.0), (36.0, 8.0), (30.0, -16.0),
          (12.0, -28.0), (-2.0, -10.0), (-12.0, -24.0), (-34.0, -20.0), (-40.0, -2.0)], 64),
    ]))
    pal_slab = _build_quarter_round_nonconvex_slab(pal_pts, thick=6.4, bev_top=1.5, bev_bot=0.45, n_top_steps=7)
    thumb_cut = _make_single_beveled_eye_cutter(_ellipse_poly(-22.0, -8.0, 9.5, 7.6, rot_deg=-15.0, n_seg=44), thick=6.4)
    pal_body = pal_slab - thumb_cut

    dollops = union_all([
        make_domed_bead_mm(px, py, 6.0, 5.0, z_base=2.5, z_foot=5.8, z_peak=10.2, n_ang=28, n_rad=10)
        for px, py in ((-24.0, 12.0), (-10.0, 22.0), (6.0, 21.0), (20.0, 14.0), (24.0, -2.0))
    ])
    # Dramatic long Paintmaster Sheo brush extending WAY beyond the palette on both ends (unmistakable diagonal X-cross silhouette!)
    brush_handle = _centerline_ribbon(
        [(-64.0, -48.0), (-24.0, -16.0), (14.0, 14.0)],
        [3.6, 5.6, 7.0],
        prof_baroque_keel(z_foot=2.6, z_peak_fn=10.6, sharpness=0.46),
        n_s=54, n_u=22, z_base=0.0, name="sheo_handle",
    )
    ferrule = _centerline_ribbon(
        [(10.0, 11.0), (20.0, 19.0), (30.0, 27.0)],
        [7.6, 8.2, 8.6],
        prof_concave_fluted_band(z_foot=2.6, z_rim_in=11.4, z_rim_out=11.6, z_floor=8.8),
        n_s=32, n_u=22, z_base=0.0, name="sheo_ferrule",
    )
    bristles = _centerline_ribbon(
        [(27.0, 24.5), (44.0, 38.0), (58.0, 48.0), (68.0, 56.0)],
        [8.8, 10.6, 6.8, 1.8],
        prof_acanthus_blade(z_foot_L=2.4, z_foot_R=2.4, z_peak_fn=lambda s: 11.6 - 3.8 * s, ridge_u=0.45),
        n_s=44, n_u=22, z_base=0.0, name="sheo_bristle",
    )
    drip = make_domed_bead_mm(22.0, -14.0, 4.8, 6.2, z_base=2.5, z_foot=5.8, z_peak=9.8, n_ang=26, n_rad=9)
    m = clip_flat_back(pal_body + dollops + brush_handle + ferrule + bristles + drip, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=8.0, cy=2.0, length=32.0, width=5.5, depth=1.85)
    m = apply_magnet_pocket(m, cx=8.0, cy=2.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=-38.0, cy=-28.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c012_braided_dojo_buckle() -> mf.Manifold:
    """H04: Pierced braided dojo-sash chitin buckle with bold protruding crossed Great-Nail blades (`~138 x 86 mm`)."""
    # Open braided octagonal-oval sash ring + long protruding crossed Great Nails forming an unmistakable X-on-ring silhouette!
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    p_out = np.column_stack([48.0 * np.cos(ang), 34.0 * np.sin(ang)])
    p_in = np.column_stack([34.0 * np.cos(ang), 21.0 * np.sin(ang)])
    ring = clip_flat_back_mm(build_closed_ring_ribbon_mm(
        p_in, p_out, prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.0, z_rim_out=9.2, z_floor=6.6), n_u=22, z_base=0.0, name="dojo_ring_out",
    ))
    braid_nodes = [
        make_domed_bead_mm(41.0 * math.cos(a), 27.5 * math.sin(a), 4.6, 3.6, z_base=2.0, z_foot=6.8, z_peak=10.2, n_ang=20, n_rad=7)
        for a in np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
    ]
    # Long protruding crossed Nailmaster Great-Nail blades jutting boldly outside the braided ring!
    nail_r = _centerline_ribbon(
        [(-68.0, -40.0), (-30.0, -18.0), (0.0, 0.0), (34.0, 20.0), (68.0, 42.0)],
        [5.2, 6.2, 7.6, 6.0, 1.8],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=10.6, sharpness=0.72), n_s=58, n_u=22, z_base=0.0, name="dojo_nail",
    )
    center_ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=10.0, r_out=16.5, z_foot=2.4, z_peak=10.8, n_seg=52, n_u=20, z_base=0.0, name="dojo_cr")
    center_boss = make_domed_bead_mm(0.0, 0.0, 11.0, 11.0, z_base=0.0, z_foot=5.8, z_peak=12.0, n_ang=32, n_rad=10)
    m = clip_flat_back(ring + union_all(braid_nodes) + mirror_x_union(nail_r) + center_ring + center_boss, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=34.0, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=-41.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_magnet_pocket(m, cx=41.0, cy=0.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c012_p01_sage_cord_toggle() -> mf.Manifold:
    """P01: Horn-carved Nail Sage haori cloak toggle clasp with flush stitch tunnel."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 12.0), (14.0, 10.0), (28.0, 6.0), (28.0, -6.0), (14.0, -10.0), (0.0, -12.0)], 26),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.4, bev_top=1.5, bev_bot=0.4, n_top_steps=5)
    bands = mirror_x_union(_centerline_ribbon(
        [(10.0, -10.0), (10.0, 0.0), (10.0, 10.0)], [2.6, 3.0, 2.6],
        prof_baroque_keel(z_foot=5.2, z_peak_fn=8.2, sharpness=0.55), n_s=20, n_u=14, z_base=2.0, name="tog_b",
    ))
    m = clip_flat_back(slab + bands, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="y")
    return _ground_manifold(m, center_xy=True)


def build_c012_p02_paint_tube_charm() -> mf.Manifold:
    """P02: Sheo sculpted artist pigment-tube belt charm."""
    pts = np.array([
        [-11.0, 18.0], [11.0, 18.0], [13.0, 12.0], [10.0, -12.0],
        [6.0, -14.0], [6.0, -20.0], [-6.0, -20.0], [-6.0, -14.0],
        [-10.0, -12.0], [-13.0, 12.0],
    ], dtype=np.float64)
    slab = _build_quarter_round_nonconvex_slab(_ensure_ccw(pts), thick=6.2, bev_top=1.4, bev_bot=0.4, n_top_steps=5)
    crimp = _centerline_ribbon([(-10.0, 14.0), (0.0, 14.0), (10.0, 14.0)], [2.4, 2.6, 2.4], prof_baroque_keel(z_foot=5.0, z_peak_fn=8.0, sharpness=0.6), n_s=20, n_u=12, z_base=2.0, name="pt_cr")
    dome = make_domed_bead_mm(0.0, -1.0, 7.6, 10.0, z_base=2.0, z_foot=5.0, z_peak=8.6, n_ang=24, n_rad=8)
    eye = make_jump_ring_eyelet(0.0, 21.0, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=5.6, bevel=0.7, n_seg=28)
    m = clip_flat_back(slab + crimp + dome + eye, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c012_p03_dojo_collar_pin() -> mf.Manifold:
    """P03: Oro & Mato martial Nail-Art crest collar pin."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 26.0), (17.0, 14.0), (20.0, -8.0), (12.0, -24.0), (0.0, -26.0)], 26),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.2, bev_top=1.4, bev_bot=0.4, n_top_steps=5)
    blade = _centerline_ribbon([(0.0, -20.0), (0.0, 2.0), (0.0, 22.0)], [4.6, 6.2, 1.8], prof_baroque_keel(z_foot=4.8, z_peak_fn=8.6, sharpness=0.72), n_s=26, n_u=16, z_base=2.0, name="nm_cp")
    m = clip_flat_back(slab + blade, z_min=0.0)
    m = _apply_standard_charm_back(m, 40.0, 52.0, z_floor=4.4, brooch_len=24.0)
    return _ground_manifold(m, center_xy=True)


def build_c012_p04_sash_bead_keeper() -> mf.Manifold:
    """P04: Octagonal fluted dojo sash lacing bead/stud."""
    ang = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    outer = _ensure_ccw(np.column_stack([15.0 * np.cos(ang), 15.0 * np.sin(ang)]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.4, bev_bot=0.4, n_top_steps=5)
    ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=6.2, r_out=10.6, z_foot=4.6, z_peak=7.8, n_seg=40, n_u=16, z_base=2.5, name="sb_r")
    dot = make_domed_bead_mm(0.0, 0.0, 4.4, 4.4, z_base=2.5, z_foot=5.4, z_peak=8.4, n_ang=22, n_rad=7)
    m = clip_flat_back(slab + ring + dot, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C013 — THE PALE KING & WHITE LADY (Hallownest Royalty)
# ===========================================================================
def build_c013_pale_king_wyrm_diadem() -> mf.Manifold:
    """H01: Pale King jagged 7-forked Wyrm-crown curved forehead diadem (`~156 x 122 mm`, curved head-dome wrap!)."""
    # Canonical Pale_King_HB.png 7-forked cathedral Wyrm crown sweeping cleanly around an adult forehead!
    # Sweeping lower royal headband arch + 7 tall jagged cathedral Wyrm-crown tines!
    band = _centerline_ribbon(
        [(-84.0, -24.0), (-54.0, -14.0), (0.0, -8.0), (54.0, -14.0), (84.0, -24.0)],
        [7.4, 9.6, 12.2, 9.6, 7.4],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.4),
        n_s=72, n_u=24, z_base=0.0, name="pk_diadem_band",
    )
    parts: list[mf.Manifold] = [band]
    # 7 tall dramatic forked cathedral Wyrm-crown spires (tallest central fork at Y=+96, stepping gracefully outward!)
    spire_specs = [
        # (x_base, x_mid, x_tip, y_tip, w0, z_peak)
        (0.0, 0.0, 0.0, 96.0, 8.2, 10.8),
        (17.0, 21.0, 24.0, 86.0, 6.8, 10.0),
        (37.0, 46.0, 52.0, 72.0, 6.0, 9.4),
        (58.0, 70.0, 78.0, 50.0, 5.2, 8.6),
    ]
    for xb, xm, xt, yt, w0, zp in spire_specs:
        sp = _centerline_ribbon(
            [(xb, -14.0), (xm, 0.45 * yt), (xt, yt)],
            [w0, 0.72 * w0, 1.5],
            prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s, z=zp: z - 2.6 * s, sharpness=0.76),
            n_s=44, n_u=20, z_base=0.0, name="pk_d_sp",
        )
        # Jagged Wyrm barb notch flare mid-spire on inner 5 spires!
        if xb <= 38.0:
            barb = _centerline_ribbon(
                [(xm, 0.44 * yt), (xm + (6.5 if xb >= 0 else 0.0), 0.54 * yt), (xt, 0.72 * yt)],
                [4.6, 3.6, 1.4],
                prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=zp - 1.4, ridge_u=0.45),
                n_s=24, n_u=16, z_base=0.0, name="pk_barb",
            )
            sp = sp + (mirror_x_union(barb) if xb == 0.0 else barb)
        parts.append(sp if xb == 0.0 else mirror_x_union(sp))

    # Sweeping secondary gothic web arches uniting the base of the 7 Wyrm spires
    web_r = _centerline_ribbon(
        [(0.0, 16.0), (24.0, 12.0), (48.0, 4.0), (68.0, -10.0)],
        [5.6, 5.2, 4.6, 3.8],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.4, sharpness=0.62),
        n_s=40, n_u=18, z_base=0.0, name="pk_web",
    )
    # Central Pale Wyrm faceted diamond bezel on the royal brow
    bez = make_beveled_diamond_bezel_mm(0.0, -4.0, 10.0, 15.0, 7.0, 10.6, 3.8, 5.8, z_base=0.0, z_skirt=4.2, z_ridge=10.6, z_groove=7.2)
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 3.8, 5.8, z_base=4.0, z_girdle=8.4, z_apex=12.0)
    parts.extend([mirror_x_union(web_r), bez, gem])

    flat = clip_flat_back_mm(union_all(parts))
    brs = [
        _make_clean_underside_bridge(0.0, -8.0, tun_w=10.4, tun_h=2.6, length=9.2, axis="y", base_embed=1.35),
        _make_clean_underside_bridge(-52.0, -14.0, tun_w=10.4, tun_h=2.6, length=9.2, axis="y", base_embed=1.35),
        _make_clean_underside_bridge(52.0, -14.0, tun_w=10.4, tun_h=2.6, length=9.2, axis="y", base_embed=1.35),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=82.0, r_vert=190.0, bridges=None, max_edge_mm=2.4)


def build_c013_kings_brand_medallion() -> mf.Manifold:
    """H02: King's Brand sacred openwork carved chest medallion (`~76 x 116 mm`, 100% canonical King's_Brand.png!)."""
    parts: list[mf.Manifold] = []
    # Tall central cathedral lance-spire descending to the iconic pointed diamond-tail base!
    center_lance = _centerline_ribbon(
        [(0.0, -58.0), (0.0, -32.0), (0.0, 2.0), (0.0, 34.0), (0.0, 56.0)],
        [2.4, 11.2, 8.8, 5.6, 1.6],
        prof_baroque_keel(z_foot=2.4, z_peak_fn=10.8, sharpness=0.76),
        n_s=60, n_u=24, z_base=0.0, name="kb_lance",
    )
    # Iconic sweeping JAGGED BARBED outer Wyrm-brand horns rising from diamond base (true open slots -> genus >= 2!)
    outer_horn_r = _centerline_ribbon(
        [(0.0, -36.0), (18.0, -22.0), (34.0, -4.0), (26.0, 10.0), (36.0, 24.0), (26.0, 42.0), (14.0, 50.0)],
        [6.4, 6.2, 6.0, 5.4, 5.2, 4.0, 1.6],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=9.8, ridge_u=0.45),
        n_s=64, n_u=22, z_base=0.0, name="kb_outer_horn",
    )
    # Inner secondary sacred fork-arches framing the central lance (creating crisp openwork gothic cathedral lancets!)
    inner_arch_r = _centerline_ribbon(
        [(6.0, -18.0), (17.0, 2.0), (14.0, 26.0), (5.0, 42.0)],
        [4.8, 4.4, 3.8, 1.6],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=9.4, sharpness=0.72),
        n_s=44, n_u=20, z_base=0.0, name="kb_inner_arch",
    )
    # Horizontal sacred bridge cross-bars linking outer horns cleanly for FDM durability & solid rear mount plate
    cross_lo = _centerline_ribbon(
        [(-28.0, -10.0), (0.0, -16.0), (28.0, -10.0)], [4.6, 7.6, 4.6],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.0, z_rim_out=9.2, z_floor=6.6),
        n_s=44, n_u=20, z_base=0.0, name="kb_xlo",
    )
    cross_hi = _centerline_ribbon(
        [(-24.0, 16.0), (0.0, 12.0), (24.0, 16.0)], [3.6, 5.4, 3.6],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.8, sharpness=0.68),
        n_s=36, n_u=18, z_base=0.0, name="kb_xhi",
    )
    # Sacred faceted diamond centerpiece at the King's Brand convergence heart
    bez = make_beveled_diamond_bezel_mm(0.0, -18.0, 11.0, 16.0, 7.8, 11.4, 4.2, 6.2, z_base=0.0, z_skirt=4.2, z_ridge=10.8, z_groove=7.4)
    gem = make_faceted_diamond_gem_mm(0.0, -18.0, 4.2, 6.2, z_base=4.0, z_girdle=8.6, z_apex=12.4)
    parts.extend([center_lance, mirror_x_union(outer_horn_r + inner_arch_r), cross_lo, cross_hi, bez, gem])

    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-18.0, length=28.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=-18.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=12.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c013_white_lady_root_brooch() -> mf.Manifold:
    """H03: White Lady intertwined organic pale-root tree-crown openwork brooch (`~96 x 94 mm`)."""
    parts: list[mf.Manifold] = []
    # Knotted lower root trunk pedestal + central luminous cocoon-veil openwork oval ring!
    trunk = _centerline_ribbon(
        [(0.0, -44.0), (0.0, -24.0), (0.0, -6.0)],
        [7.4, 11.2, 9.6],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.4),
        n_s=36, n_u=22, z_base=0.0, name="wl_trunk",
    )
    veil_ring = _beveled_oval_ring_ribbon(0.0, 4.0, 12.0, 17.5, 19.0, 24.5, z_foot=2.2, z_peak=9.2, n_seg=60, n_u=22, z_base=0.0, fluted=True, z_floor=6.8, name="wl_veil")
    # 4 pairs of gracefully intertwined branching pale-root boughs fanning out into White Lady's iconic tree-crown!
    bough1_r = _centerline_ribbon(
        [(4.0, -22.0), (22.0, -14.0), (42.0, 4.0), (46.0, 28.0), (30.0, 44.0)],
        [5.6, 5.2, 4.8, 4.0, 1.8],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s: 9.0 - 2.0 * s, sharpness=0.58),
        n_s=52, n_u=20, z_base=0.0, name="wl_b1",
    )
    bough2_r = _centerline_ribbon(
        [(8.0, -10.0), (28.0, 6.0), (34.0, 26.0), (16.0, 44.0), (0.0, 46.0)],
        [5.0, 4.6, 4.2, 3.6, 2.6],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=8.8, ridge_u=0.45),
        n_s=48, n_u=20, z_base=0.0, name="wl_b2",
    )
    bough3_r = _centerline_ribbon(
        [(14.0, 14.0), (24.0, 28.0), (40.0, 38.0)],
        [4.2, 3.6, 1.6],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.2, sharpness=0.60),
        n_s=32, n_u=16, z_base=0.0, name="wl_b3",
    )
    root_foot_r = _centerline_ribbon(
        [(4.0, -28.0), (16.0, -34.0), (28.0, -42.0)],
        [5.4, 4.4, 1.8],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.4, sharpness=0.58),
        n_s=30, n_u=16, z_base=0.0, name="wl_rf",
    )
    # Luminous central pale dewdrop cabochons & delicate crown pearls
    pearls = union_all([
        make_domed_bead_mm(0.0, -22.0, 6.8, 8.2, z_base=1.0, z_foot=6.2, z_peak=10.6, n_ang=30, n_rad=10),
        make_domed_bead_mm(0.0, 28.0, 4.8, 5.6, z_base=1.0, z_foot=5.8, z_peak=9.8, n_ang=26, n_rad=8),
        mirror_x_union(make_domed_bead_mm(36.0, 16.0, 3.8, 3.8, z_base=1.0, z_foot=5.6, z_peak=9.4, n_ang=22, n_rad=8)),
    ])
    parts.extend([trunk, veil_ring, mirror_x_union(bough1_r + bough2_r + bough3_r + root_foot_r), pearls])

    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-22.0, length=24.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=-22.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=25.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c013_royal_palace_cloak_clasp() -> mf.Manifold:
    """H04: White Palace architectural gothic-arch filigree cloak clasp (`~128 x 54 mm`, pierced tracery!)."""
    parts: list[mf.Manifold] = []
    # Sweeping upper & lower pointed palace-arch filigree ribbons enclosing open gothic tracery bays!
    arch_hi_r = _centerline_ribbon(
        [(0.0, 24.0), (22.0, 20.0), (46.0, 16.0), (64.0, 0.0)],
        [5.4, 4.8, 4.4, 2.2],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=8.8, z_floor=6.2),
        n_s=48, n_u=22, z_base=0.0, name="rp_hi",
    )
    arch_lo_r = _centerline_ribbon(
        [(0.0, -24.0), (22.0, -20.0), (46.0, -16.0), (64.0, 0.0)],
        [5.4, 4.8, 4.4, 2.2],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=8.8, z_floor=6.2),
        n_s=48, n_u=22, z_base=0.0, name="rp_lo",
    )
    # Interior pointed palace lancet strut + quatrefoil tracery rings (openwork!)
    lancet_r = _centerline_ribbon(
        [(16.0, 0.0), (34.0, 12.0), (50.0, 0.0), (34.0, -12.0), (16.0, 0.0)],
        [3.6, 3.4, 3.6, 3.4, 3.6],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.4, sharpness=0.68),
        n_s=48, n_u=18, z_base=0.0, name="rp_lan",
    )
    mid_spine_r = _centerline_ribbon(
        [(0.0, 0.0), (32.0, 0.0), (62.0, 0.0)], [6.4, 4.2, 2.2],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.8, sharpness=0.72), n_s=36, n_u=18, z_base=0.0, name="rp_mid",
    )
    ctr_ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=13.0, r_out=21.0, z_foot=2.4, z_peak=9.6, n_seg=60, n_u=22, fluted=True, z_floor=7.0, z_base=0.0, name="rp_ctr")
    ctr_core = make_domed_bead_mm(0.0, 0.0, 14.0, 14.0, z_base=0.0, z_foot=4.2, z_peak=9.2, n_ang=36, n_rad=10)
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 9.8, z_base=4.5, z_girdle=9.0, z_apex=12.4)
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(34.0, 0.0, 4.2, 4.2, z_base=1.0, z_foot=5.8, z_peak=9.6, n_ang=24, n_rad=8),
        make_domed_bead_mm(56.0, 0.0, 3.2, 3.2, z_base=1.0, z_foot=5.2, z_peak=8.6, n_ang=20, n_rad=7),
    ]))
    parts.extend([mirror_x_union(arch_hi_r + arch_lo_r + lancet_r + mid_spine_r), ctr_ring, ctr_core, ctr_gem, pearls])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=34.0, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=-34.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_magnet_pocket(m, cx=34.0, cy=0.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c013_p01_wyrm_collar_tip() -> mf.Manifold:
    """P01: Miniature 3-prong Wyrm-crown royal collar tip with flush stitch tunnel."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 24.0), (5.0, 12.0), (15.0, 20.0), (20.0, 0.0), (12.0, -18.0), (0.0, -24.0)], 28),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.8, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    mid = _centerline_ribbon([(0.0, -18.0), (0.0, 2.0), (0.0, 20.0)], [4.2, 5.0, 1.6], prof_baroque_keel(z_foot=4.6, z_peak_fn=8.0, sharpness=0.72), n_s=24, n_u=14, z_base=2.0, name="wc_m")
    m = clip_flat_back(slab + mid, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-4.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c013_p02_kingsmould_cuff_stud() -> mf.Manifold:
    """P02: Kingsmould fluted ivory-gold circular armor cuff stud."""
    ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=9.5, r_out=16.0, z_foot=1.8, z_peak=6.8, n_seg=48, n_u=20, fluted=True, z_floor=5.0, z_base=0.0, name="km_r")
    core = make_domed_bead_mm(0.0, 0.0, 10.6, 10.6, z_base=0.0, z_foot=3.2, z_peak=7.6, n_ang=32, n_rad=9)
    star = make_radial_star_mm(0.0, 0.0, n_points=4, r_outer_even=9.0, r_outer_odd=6.0, r_valley=3.0, z_base=4.0, z_skirt=6.4, z_valley=7.2, z_apex=9.2)
    m = clip_flat_back(ring + core + star, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c013_p03_paleroot_hairpin() -> mf.Manifold:
    """P03: White Lady braided pale-root hairpin ornament."""
    stem = _centerline_ribbon(
        [(0.0, -32.0), (0.0, 0.0), (0.0, 32.0)], [4.8, 7.6, 2.2],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.60), n_s=36, n_u=18, z_base=0.0, name="pr_h_s",
    )
    twine_r = _centerline_ribbon(
        [(0.0, -24.0), (14.0, -4.0), (16.0, 14.0), (4.0, 28.0)], [3.6, 3.8, 3.2, 1.6],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.4, sharpness=0.58), n_s=34, n_u=16, z_base=0.0, name="pr_h_t",
    )
    pearl = make_domed_bead_mm(0.0, 4.0, 5.2, 6.4, z_base=2.0, z_foot=5.4, z_peak=8.8, n_ang=24, n_rad=8)
    m = clip_flat_back(stem + mirror_x_union(twine_r) + pearl, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-6.0, length=24.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=-6.0, dia=6.2, depth=1.9)
    return _ground_manifold(m, center_xy=True)


def build_c013_p04_royal_mantle_button() -> mf.Manifold:
    """P04: White Palace pointed teardrop mantle button with stitch tunnel."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 18.0), (12.0, 10.0), (15.0, -4.0), (10.0, -15.0), (0.0, -17.0)], 24),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 7.8, z_base=2.5, z_girdle=6.2, z_apex=8.8)
    m = clip_flat_back(slab + gem, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# C014 — THE THREE DREAMERS (LURIEN, MONOMON & HERRAH) — Black Egg Keepers
# ===========================================================================
def build_c014_lurien_cyclops_mask(with_rig: bool = True) -> mf.Manifold:
    """H01a/H01b: Lurien the Watcher curved hornless cyclops elongated-spire half-mask (huge central cyclops + IPD=64mm viewing slits!)."""
    r_horiz = 78.0
    x_eye = _eye_x_for_ipd(r_horiz, 64.0)  # 32.97 mm

    # Canonical Dreamers_group.png Lurien silhouette: sleek compact hornless egg-spire dome (`~114 x 174 mm`),
    # dramatically punctuated by Lurien's HUGE open central vertical-oval Cyclops eye + subtle IPD=64mm viewing slits!
    right_pts = _spline_chain([
        ([(0.0, 118.0), (16.0, 108.0), (34.0, 82.0), (50.0, 48.0), (60.0, 6.0), (54.0, -28.0), (32.0, -50.0), (0.0, -56.0)], 52),
    ])
    outer = _mirror_right_contour_to_ccw(right_pts)

    # 1) Iconic GIANT open central vertical-oval CYCLOPS EYE at (0, +28) — smooth 44-pt oval!
    cyclops_eye = _ellipse_poly(0.0, 28.0, rx=18.0, ry=28.0, rot_deg=0.0, n_seg=44)
    # 2) Twin discreet smooth 44-pt almond binocular viewing slits at exact adult IPD=64.0 mm (X=±32.97, Y=-18)!
    view_eye_r = _almond_poly(x_eye, -18.0, rx=10.5, ry=6.6, rot_deg=10.0, pinch=0.35, n_seg=44)
    eye_cuts = [
        _make_single_beveled_eye_cutter(cyclops_eye, thick=5.4),
        _make_mirrored_beveled_eye_cutter(view_eye_r, thick=5.4),
    ]

    cyclops_bezel = _beveled_oval_ring_ribbon(
        0.0, 28.0, 18.5, 28.5, 25.0, 35.0,
        z_foot=4.4, z_peak=8.8, n_seg=64, n_u=22, z_base=0.6, fluted=True, z_floor=6.6, name="lurien_cyc_bez",
    )
    spire_crest = _centerline_ribbon(
        [(0.0, 114.0), (0.0, 86.0), (0.0, 62.0)],
        [2.2, 8.2, 6.4],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=8.4, sharpness=0.62), n_s=36, n_u=20, z_base=0.6, name="lurien_spire",
    )
    chin_ridge = _centerline_ribbon(
        [(0.0, -4.0), (0.0, -28.0), (0.0, -52.0)],
        [6.2, 6.8, 3.0],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=8.2, sharpness=0.58), n_s=32, n_u=18, z_base=0.6, name="lurien_chin",
    )
    veil_flute_r = _centerline_ribbon(
        [(14.0, 100.0), (36.0, 62.0), (49.0, 14.0), (45.0, -24.0), (22.0, -46.0)],
        [4.0, 5.2, 5.8, 5.2, 3.2],
        prof_concave_fluted_band(z_foot=4.4, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.8),
        n_s=52, n_u=20, z_base=0.6, name="lurien_veil",
    )
    reliefs = [cyclops_bezel, spire_crest, chin_ridge, mirror_x_union(veil_flute_r)]
    # 2 hidden underside temple bridges at (±42.0, +24.0): well clear of central cyclops (|X|<=21) & side slits (Y<=-9)!
    return _build_hk_mask_shell(
        outer, eye_cuts, reliefs,
        bridge_coords=[(-42.0, 24.0), (42.0, 24.0)],
        thick=5.4, r_horiz=r_horiz, r_vert=185.0, with_rig=with_rig,
    )


def build_c014_monomon_teacher_seal() -> mf.Manifold:
    """H02: Monomon's dual-dot oval Teacher seal brooch with 3 separated flowing jellyfish tentacles (`~54 x 126 mm`)."""
    # Canonical Monomon_body.png: sleek oval Teacher head-dome above 3 LONG SEPARATED flowing jellyfish tentacles!
    head_poly = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 62.0), (19.0, 58.0), (27.0, 40.0), (25.0, 14.0), (16.0, -4.0), (0.0, -10.0)], 36),
    ]))
    head_slab = _build_quarter_round_nonconvex_slab(head_poly, thick=7.2, bev_top=1.6, bev_bot=0.45, n_top_steps=8)

    # 3 long graceful separated streaming jellyfish tentacles hanging below the Teacher mask!
    tent_mid = _centerline_ribbon(
        [(0.0, -2.0), (0.0, -26.0), (0.0, -50.0), (0.0, -64.0)],
        [5.4, 4.4, 3.4, 1.6],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.8, sharpness=0.58), n_s=44, n_u=18, z_base=0.0, name="mono_tm",
    )
    tent_side_r = _centerline_ribbon(
        [(13.0, 2.0), (20.0, -20.0), (16.0, -44.0), (22.0, -60.0)],
        [4.8, 4.2, 3.2, 1.5],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=8.4, sharpness=0.56), n_s=44, n_u=18, z_base=0.0, name="mono_ts",
    )
    veil_r = _centerline_ribbon(
        [(0.0, 56.0), (16.0, 50.0), (21.0, 28.0), (16.0, 2.0)],
        [3.4, 4.0, 4.2, 3.6],
        prof_baroque_keel(z_foot=5.2, z_peak_fn=9.2, sharpness=0.55), n_s=36, n_u=18, z_base=2.0, name="mono_v",
    )
    eye_lo_bez_r = _beveled_oval_ring_ribbon(10.0, 22.0, 4.6, 7.2, 7.8, 10.6, rot_deg=8.0, z_foot=5.0, z_peak=9.8, n_seg=40, n_u=16, z_base=2.5, name="mono_eb1")
    eye_hi_bez_r = _beveled_ring_ribbon_circle(10.5, 41.0, r_in=3.2, r_out=6.2, z_foot=5.0, z_peak=9.6, n_seg=36, n_u=16, z_base=2.5, name="mono_eb2")
    eye_lo_rec_r = make_prism_from_rings(
        [_ellipse_poly(10.0, 22.0, 4.0, 6.5, 8.0, n_seg=32), _ellipse_poly(10.0, 22.0, 5.0, 7.6, 8.0, n_seg=32)],
        [5.0, 11.5], name="mono_rec1",
    )
    eye_hi_rec_r = make_prism_from_rings(
        [_ellipse_poly(10.5, 41.0, 2.8, 2.8, 0.0, n_seg=28), _ellipse_poly(10.5, 41.0, 3.6, 3.6, 0.0, n_seg=28)],
        [5.0, 11.5], name="mono_rec2",
    )
    body = (head_slab + tent_mid + mirror_x_union(tent_side_r + veil_r + eye_lo_bez_r + eye_hi_bez_r)) - mirror_x_union(eye_lo_rec_r + eye_hi_rec_r)
    m = clip_flat_back(body, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=26.0, length=26.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=26.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=4.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c014_herrah_beast_medallion() -> mf.Manifold:
    """H03: Herrah's six-eyed Deepnest Beast spider-queen horned crest medallion (`~90 x 106 mm`)."""
    # Canonical Dreamers_group.png Herrah silhouette: dramatic tall curved twin spider-crown horns + wide arachnid cheeks + fang-notched chin!
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 20.0), (14.0, 26.0), (24.0, 52.0), (18.0, 58.0)], 18),
        ([(18.0, 58.0), (36.0, 44.0), (45.0, 12.0), (42.0, -22.0), (24.0, -46.0), (14.0, -34.0), (0.0, -48.0)], 40),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=7.4, bev_top=1.7, bev_bot=0.45, n_top_steps=8)

    # Proud horn ridge keels + arachnid radial brow crease + 6 bold sculpted spider-eye bezels (3 pairs!)
    horn_r = _centerline_ribbon(
        [(18.0, 18.0), (32.0, 34.0), (28.0, 48.0), (20.0, 56.0)],
        [6.4, 6.8, 5.0, 1.8],
        prof_baroque_keel(z_foot=5.2, z_peak_fn=10.2, sharpness=0.68), n_s=36, n_u=18, z_base=2.0, name="her_h",
    )
    fang_r = _centerline_ribbon(
        [(32.0, -14.0), (26.0, -32.0), (22.0, -43.0)],
        [5.2, 4.4, 1.8],
        prof_baroque_keel(z_foot=5.2, z_peak_fn=9.8, sharpness=0.72), n_s=28, n_u=16, z_base=2.0, name="her_f",
    )
    # 6 iconic Herrah Deepnest spider-eyes (3 symmetrical pairs stepping outward-upward!)
    eye_specs = [
        (11.5, -14.0, 4.0, 5.2, 12.0),   # Inner-lower pair
        (19.5, 0.0, 5.0, 6.8, 16.0),     # Mid-primary pair
        (28.0, 14.0, 4.2, 5.4, 22.0),    # Outer-upper pair
    ]
    eye_bez_r = []
    eye_rec_r = []
    for ex, ey, rx, ry, rot in eye_specs:
        eye_bez_r.append(_beveled_oval_ring_ribbon(ex, ey, rx, ry, rx + 3.2, ry + 3.2, rot_deg=rot, z_foot=5.2, z_peak=10.2, n_seg=36, n_u=16, z_base=2.5, name="her_eb"))
        eye_rec_r.append(make_prism_from_rings(
            [_ellipse_poly(ex, ey, rx - 0.3, ry - 0.3, rot, n_seg=28), _ellipse_poly(ex, ey, rx + 0.6, ry + 0.6, rot, n_seg=28)],
            [5.0, 11.8], name="her_er",
        ))
    mid_keel = _centerline_ribbon(
        [(0.0, 16.0), (0.0, -14.0), (0.0, -44.0)], [5.2, 6.8, 2.6],
        prof_baroque_keel(z_foot=5.2, z_peak_fn=10.4, sharpness=0.74), n_s=36, n_u=18, z_base=2.0, name="her_mk",
    )
    body = (slab + mirror_x_union(union_all([horn_r, fang_r] + eye_bez_r)) + mid_keel) - mirror_x_union(union_all(eye_rec_r))
    m = clip_flat_back(body, z_min=0.0)
    m = _apply_standard_charm_back(m, 90.0, 106.0, z_floor=4.8, brooch_len=32.0, cy=-6.0)
    return _ground_manifold(m, center_xy=True)


def build_c014_blackegg_dreamnail_clasp() -> mf.Manifold:
    """H04: Black Egg Temple Dreamnail sigil belt clasp (`~118 x 66 mm`, pierced Dreamcatcher mandala!)."""
    parts: list[mf.Manifold] = []
    # Central concentric pierced Dreamnail golden mandala sigil!
    ring_out = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=24.0, r_out=32.5, z_foot=2.2, z_peak=9.6, n_seg=72, n_u=24, fluted=True, z_floor=7.0, z_base=0.0, name="dn_ro")
    ring_in = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=11.0, r_out=17.0, z_foot=2.2, z_peak=9.2, n_seg=56, n_u=20, z_base=0.0, name="dn_ri")
    # 8 sculpted Dreamnail radial petal-loops bridging inner & outer mandala rings!
    petals = []
    for k in range(8):
        a = k * (math.pi / 4.0)
        ca, sa = math.cos(a), math.sin(a)
        petals.append(_centerline_ribbon(
            [(13.0 * ca, 13.0 * sa), (21.0 * ca, 21.0 * sa), (28.5 * ca, 28.5 * sa)],
            [3.2, 4.4, 2.8], prof_baroque_keel(z_foot=2.2, z_peak_fn=9.8, sharpness=0.68), n_s=24, n_u=16, z_base=0.0, name="dn_pt",
        ))
    # Flanking Black Egg Temple obsidian-iron arch wings & 3 Dreamer micro-gems (left/center/right)!
    wing_top_r = _centerline_ribbon(
        [(26.0, 18.0), (44.0, 22.0), (58.0, 6.0), (52.0, -16.0), (26.0, -18.0)],
        [5.0, 5.2, 4.8, 4.6, 5.0],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.8, z_rim_out=9.0, z_floor=6.4),
        n_s=52, n_u=20, z_base=0.0, name="dn_wing",
    )
    wing_bar_r = _centerline_ribbon(
        [(28.0, 0.0), (44.0, 0.0), (56.0, 0.0)], [5.6, 6.4, 4.0],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=9.2, sharpness=0.60), n_s=28, n_u=18, z_base=0.0, name="dn_wbar",
    )
    ctr_core = make_domed_bead_mm(0.0, 0.0, 11.8, 11.8, z_base=0.0, z_foot=4.2, z_peak=9.6, n_ang=32, n_rad=10)
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 8.2, z_base=4.5, z_girdle=9.2, z_apex=12.4)
    side_beads = mirror_x_union(make_domed_bead_mm(44.0, 0.0, 6.2, 8.4, z_base=1.0, z_foot=6.2, z_peak=10.6, n_ang=26, n_rad=9))
    parts.extend([ring_out, ring_in] + petals + [mirror_x_union(wing_top_r + wing_bar_r), ctr_core, ctr_gem, side_beads])

    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=34.0, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-44.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=44.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c014_p01_watcher_spire_charm() -> mf.Manifold:
    """P01: Lurien's Watcher Spire miniature telescope/tower charm pendant."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 24.0), (9.0, 14.0), (14.0, -4.0), (16.0, -22.0), (0.0, -24.0)], 26),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    cyc = _beveled_ring_ribbon_circle(0.0, 2.0, r_in=3.8, r_out=7.6, z_foot=4.8, z_peak=8.2, n_seg=36, n_u=14, z_base=2.5, name="ws_c")
    eye = make_jump_ring_eyelet(0.0, 27.0, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=5.4, bevel=0.7, n_seg=28)
    m = clip_flat_back(slab + cyc + eye, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-6.0, dia=6.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c014_p02_deepnest_web_clasp() -> mf.Manifold:
    """P02: Herrah's Deepnest spider-web gothic cloak clasp with flush stitch tunnel."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 20.0), (16.0, 16.0), (23.0, 0.0), (16.0, -16.0), (0.0, -20.0)], 26),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    spokes = [
        _centerline_ribbon([(0.0, 0.0), (16.0 * math.cos(a), 14.0 * math.sin(a)), (20.0 * math.cos(a), 17.0 * math.sin(a))],
                           [2.0, 2.0, 1.2], prof_baroque_keel(z_foot=4.8, z_peak_fn=7.8, sharpness=0.68), n_s=16, n_u=12, z_base=2.5, name="dw_sp")
        for a in np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    ]
    m = clip_flat_back(union_all([slab] + spokes), z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c014_p03_blackegg_chain_link() -> mf.Manifold:
    """P03: Octagonal-spired Black Egg Dreamer binding chain link."""
    ang = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    # 8-vertex gothic octagonal chain link (distinct from C005 rounded lozenge link!)
    p_out = np.column_stack([15.0 * np.cos(ang), 22.0 * np.sin(ang)])
    p_in = np.column_stack([8.8 * np.cos(ang), 14.5 * np.sin(ang)])
    # Smooth subdivide each octagonal segment so ribbon is crisp & faceted
    def _sub(p, k=6):
        out = []
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            for j in range(k):
                out.append(a * (1.0 - j / k) + b * (j / k))
        return np.asarray(out, dtype=np.float64)
    ring = clip_flat_back_mm(build_closed_ring_ribbon_mm(
        _sub(p_in), _sub(p_out), prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.0, z_rim_out=7.2, z_floor=5.2), n_u=20, z_base=0.0, name="be_lnk",
    ))
    gems = union_all([
        make_domed_bead_mm(0.0, 18.2, 3.0, 3.0, z_base=1.0, z_foot=5.2, z_peak=8.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(0.0, -18.2, 3.0, 3.0, z_base=1.0, z_foot=5.2, z_peak=8.2, n_ang=20, n_rad=7),
    ])
    return _ground_manifold(clip_flat_back(ring + gems, z_min=0.0), center_xy=True)


# ===========================================================================
# C015 — SILKSONG CITADEL & PHARLOOM CAST (SETH, CARMELITE & TROBBIO)
# ===========================================================================
def build_c015_seth_sentinel_mask(with_rig: bool = True) -> mf.Manifold:
    """H01a/H01b: Seth the Shield-Sentinel curved armored bug-knight brow mask (`IPD=64 mm`, wide V-antennae, exact +2 genus!)."""
    r_horiz = 84.0
    x_eye = _eye_x_for_ipd(r_horiz, 64.0)  # 32.86 mm

    # Canonical Seth.png: compact rounded bug-knight visor helmet (`X=±72`, `Y=-46..+44`) topped by
    # LONG SLENDER OUTWARD-V SENTINEL ANTENNAE sweeping wide & high to (X=±104, Y=+134)!
    right_pts = _spline_chain([
        ([(0.0, 42.0), (20.0, 44.0), (42.0, 68.0), (74.0, 102.0), (104.0, 134.0)], 26),
        ([(104.0, 134.0), (102.0, 116.0), (72.0, 80.0), (54.0, 42.0)], 22),
        ([(54.0, 42.0), (72.0, 20.0), (74.0, -8.0), (62.0, -34.0), (42.0, -36.0), (30.0, -48.0), (14.0, -42.0), (0.0, -52.0)], 38),
    ])
    outer = _mirror_right_contour_to_ccw(right_pts)

    eye_r = _almond_poly(x_eye, -6.0, rx=13.5, ry=14.6, rot_deg=6.0, pinch=0.18, n_seg=44)
    eye_cuts = [_make_mirrored_beveled_eye_cutter(eye_r, thick=5.6)]

    ant_keel_r = _centerline_ribbon(
        [(36.0, 40.0), (60.0, 74.0), (84.0, 104.0), (101.0, 129.0)],
        [7.6, 6.8, 5.0, 1.8],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=lambda s: 9.2 - 2.0 * s, sharpness=0.68),
        n_s=48, n_u=20, z_base=0.6, name="seth_ant_k",
    )
    ant_node_r = make_domed_bead_mm(70.0, 88.0, 5.4, 5.4, z_base=2.0, z_foot=6.2, z_peak=10.2, n_ang=26, n_rad=8)
    brow_visor = _centerline_ribbon(
        [(-58.0, 22.0), (-28.0, 32.0), (0.0, 34.0), (28.0, 32.0), (58.0, 22.0)],
        [7.0, 8.4, 9.6, 8.4, 7.0],
        prof_concave_fluted_band(z_foot=4.6, z_rim_in=9.0, z_rim_out=9.4, z_floor=6.8),
        n_s=52, n_u=22, z_base=0.6, name="seth_brow",
    )
    nasal_shield = _centerline_ribbon(
        [(0.0, 38.0), (0.0, 8.0), (0.0, -22.0), (0.0, -48.0)],
        [6.4, 8.6, 7.0, 2.8],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=9.8, sharpness=0.74),
        n_s=44, n_u=20, z_base=0.6, name="seth_nasal",
    )
    cheek_guard_r = _centerline_ribbon(
        [(64.0, 14.0), (64.0, -12.0), (48.0, -34.0), (22.0, -42.0)],
        [5.8, 7.0, 6.0, 3.4],
        prof_baroque_keel(z_foot=4.6, z_peak_fn=8.4, sharpness=0.58),
        n_s=38, n_u=18, z_base=0.6, name="seth_cheek",
    )
    reliefs = [mirror_x_union(ant_keel_r + ant_node_r + cheek_guard_r), brow_visor, nasal_shield]
    return _build_hk_mask_shell(
        outer, eye_cuts, reliefs,
        bridge_coords=[(-57.0, 10.0), (57.0, 10.0)],
        thick=5.6, r_horiz=r_horiz, r_vert=152.0, with_rig=with_rig,
    )


def build_c015_citadel_bell_spire_brooch() -> mf.Manifold:
    """H02: Pharloom Citadel Golden-Bell Spire gothic cloak brooch (`~62 x 122 mm`, tall pierced spire tower!)."""
    # Tall gothic needle-spire silhouette (narrow & pierced — radically distinct from C007 Sherma round bell!)
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        # Towering slender Pharloom Citadel cathedral spire -> stepped belfry shoulders -> arched base plinth!
        ([(0.0, 61.0), (6.0, 38.0), (14.0, 20.0), (26.0, 12.0), (22.0, -6.0), (31.0, -28.0), (26.0, -46.0), (14.0, -50.0), (0.0, -60.0)], 46),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=7.2, bev_top=1.6, bev_bot=0.45, n_top_steps=8)

    # Twin pierced gothic belfry resonance arch windows flanking the hanging golden bell! (genus >= 2!)
    arch_win_r = _clean_closed_poly_ccw(_spline_chain([
        ([(9.5, 4.0), (16.5, -2.0), (18.5, -22.0), (10.0, -24.0), (9.5, 4.0)], 24),
    ]))
    win_cuts = [_make_mirrored_beveled_eye_cutter(arch_win_r, thick=7.2, front_flare=1.10, back_flare=1.04)]

    # Sculpted spire finial needle + central hanging Citadel golden chime-bell + gothic buttress scrolls!
    spire_finial = _centerline_ribbon(
        [(0.0, 58.0), (0.0, 26.0), (0.0, 8.0)], [1.8, 6.4, 8.8],
        prof_baroque_keel(z_foot=5.0, z_peak_fn=10.6, sharpness=0.76), n_s=40, n_u=20, z_base=2.0, name="cb_spire",
    )
    bell_dome = make_domed_bead_mm(0.0, -14.0, 10.5, 16.5, z_base=2.0, z_foot=5.6, z_peak=11.4, n_ang=36, n_rad=10)
    bell_rim = _centerline_ribbon(
        [(-14.0, -27.0), (0.0, -31.0), (14.0, -27.0)], [3.6, 4.4, 3.6],
        prof_concave_fluted_band(z_foot=5.2, z_rim_in=10.4, z_rim_out=10.8, z_floor=8.0),
        n_s=32, n_u=18, z_base=2.0, name="cb_rim",
    )
    buttress_r = _centerline_ribbon(
        [(6.0, 18.0), (22.0, 8.0), (24.0, -26.0), (18.0, -44.0)],
        [3.6, 4.2, 4.4, 3.0],
        prof_baroque_keel(z_foot=5.2, z_peak_fn=9.8, sharpness=0.66), n_s=44, n_u=18, z_base=2.0, name="cb_but",
    )
    clapper = make_domed_bead_mm(0.0, -42.0, 5.4, 7.6, z_base=2.0, z_foot=5.6, z_peak=10.4, n_ang=26, n_rad=8)
    m = clip_flat_back((slab - union_all(win_cuts)) + spire_finial + bell_dome + bell_rim + mirror_x_union(buttress_r) + clapper, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-34.0, length=26.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=-14.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=14.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c015_trobbio_butterfly_clasp() -> mf.Manifold:
    """H03: Trobbio flamboyant theatrical butterfly-plume & curled-antennae stage clasp (`~140 x 90 mm`)."""
    parts: list[mf.Manifold] = []
    # Canonical Trobbio.png sweeping dramatic upswept butterfly-wing upper lobe:
    # Exact Clipper2 quarter-round slab + pierced teardrop wing-filigree cutout + 3 clean monotonic non-reversing
    # sculpted feather plumes (eliminating any hairpin ribbon fold -> 0.0000 mm^2 upward Z=0, 0 SI faces, open Ø8.2mm pockets!).
    wing_lobe_poly_r = _clean_closed_poly_ccw(_spline_chain([
        ([(6.0, 9.0), (28.0, 24.0), (54.0, 41.0), (69.0, 31.0), (67.0, 14.0), (50.0, -3.0), (26.0, -10.0), (8.0, -9.0), (6.0, 9.0)], 56),
    ]))
    wing_lobe_r = _build_quarter_round_nonconvex_slab(wing_lobe_poly_r, thick=5.4, bev_top=1.5, bev_bot=0.45, n_top_steps=7)
    wing_eye_poly_r = _clean_closed_poly_ccw(_spline_chain([
        ([(42.0, 11.0), (54.0, 13.0), (57.0, 6.0), (47.0, 1.5), (41.0, 5.5), (42.0, 11.0)], 28),
    ]))
    wing_eye_cut_r = _make_single_beveled_eye_cutter(wing_eye_poly_r, thick=5.4, front_flare=1.10, back_flare=1.04)
    wing_hi_top_r = _centerline_ribbon(
        [(5.0, 2.0), (26.0, 16.0), (48.0, 31.0), (63.5, 27.5)],
        [5.6, 7.6, 7.6, 4.4],
        prof_concave_fluted_band(z_foot=4.2, z_rim_in=9.4, z_rim_out=9.8, z_floor=6.5),
        n_s=52, n_u=22, z_base=0.0, name="trob_wtop",
    )
    wing_hi_ret_r = _centerline_ribbon(
        [(63.0, 22.0), (57.0, 8.0), (41.0, -1.5), (15.0, -6.5)],
        [4.2, 5.6, 5.8, 5.2],
        prof_concave_fluted_band(z_foot=4.2, z_rim_in=9.0, z_rim_out=9.4, z_floor=6.3),
        n_s=48, n_u=22, z_base=0.0, name="trob_wret",
    )
    wing_hi_vein_r = _centerline_ribbon(
        [(10.0, 0.5), (29.0, 10.5), (47.0, 19.5)],
        [4.2, 5.4, 4.4],
        prof_acanthus_blade(z_foot_L=4.2, z_foot_R=4.2, z_peak_fn=9.2, ridge_u=0.48),
        n_s=36, n_u=18, z_base=0.0, name="trob_wvein",
    )
    wing_hi_r = (wing_lobe_r + wing_hi_top_r + wing_hi_ret_r + wing_hi_vein_r) - wing_eye_cut_r

    wing_lo_r = _centerline_ribbon(
        [(6.0, -6.0), (30.0, -10.0), (50.0, -24.0), (34.0, -34.0), (12.0, -24.0)],
        [5.8, 7.6, 6.8, 5.4, 4.8],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=8.8, ridge_u=0.44),
        n_s=48, n_u=22, z_base=0.0, name="trob_wlo",
    )
    # Iconic Trobbio curled spiral theatrical antennae sweeping gracefully above center!
    ant_curl_r = _centerline_ribbon(
        [(2.0, 10.0), (10.0, 28.0), (24.0, 40.0), (34.0, 34.0), (28.0, 24.0), (20.0, 28.0)],
        [3.6, 3.4, 3.0, 2.6, 2.2, 1.5],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.6, sharpness=0.62),
        n_s=48, n_u=18, z_base=0.0, name="trob_ant",
    )
    # Ruffled theatrical collar plume fan at bottom + dramatic faceted stage-star centerpiece!
    collar = _centerline_ribbon(
        [(-24.0, -20.0), (-12.0, -34.0), (0.0, -40.0), (12.0, -34.0), (24.0, -20.0)],
        [5.0, 6.6, 7.4, 6.6, 5.0],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=9.2, sharpness=0.60),
        n_s=44, n_u=20, z_base=0.0, name="trob_col",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, -2.0, 12.5, 17.5, 8.8, 12.6, 4.8, 7.0, z_base=0.0, z_skirt=4.2, z_ridge=10.8, z_groove=7.4)
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 4.8, 7.0, z_base=4.2, z_girdle=8.8, z_apex=12.6)
    plume_pearls = mirror_x_union(union_all([
        make_domed_bead_mm(48.0, 20.0, 4.4, 4.4, z_base=0.0, z_foot=6.4, z_peak=10.8, n_ang=24, n_rad=8),
        make_domed_bead_mm(36.0, -18.0, 3.6, 3.6, z_base=0.0, z_foot=5.8, z_peak=9.6, n_ang=22, n_rad=8),
    ]))
    parts.extend([mirror_x_union(wing_hi_r + wing_lo_r + ant_curl_r), collar, bez, gem, plume_pearls])
    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-2.0, length=34.0, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-30.0, cy=8.0, dia=8.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=30.0, cy=8.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c015_pharloom_forearm_brace() -> mf.Manifold:
    """H04: Pharloom gilded-silk curved forearm brace (`~86 x 124 mm`, Carmelita dancer filigree, 2-axis limb wrap!)."""
    # Pointed twin-petal gauntlet contour wrapping cleanly around an adult forearm (`r_horiz=46.0 mm`)!
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 62.0), (22.0, 48.0), (42.0, 34.0), (46.0, 0.0), (40.0, -36.0), (20.0, -50.0), (0.0, -62.0)], 44),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=5.6, bev_top=1.5, bev_bot=0.45, n_top_steps=7)

    # Twin pierced gothic silk-diamond filigree openings upper & lower along the centerline! (genus >= 2!)
    vent_hi = _clean_closed_poly_ccw(np.array([[0.0, 42.0], [11.0, 28.0], [0.0, 14.0], [-11.0, 28.0]]))
    vent_lo = _clean_closed_poly_ccw(np.array([[0.0, -14.0], [11.0, -28.0], [0.0, -42.0], [-11.0, -28.0]]))
    cuts = [
        _make_single_beveled_eye_cutter(vent_hi, thick=5.6, front_flare=1.10, back_flare=1.04),
        _make_single_beveled_eye_cutter(vent_lo, thick=5.6, front_flare=1.10, back_flare=1.04),
    ]
    # Sweeping criss-cross Carmelita gilded-silk ribbon flutes wrapping diagonally across the forearm brace!
    silk_a_r = _centerline_ribbon(
        [(0.0, 56.0), (24.0, 32.0), (36.0, 0.0), (24.0, -32.0), (0.0, -56.0)],
        [4.8, 5.4, 5.6, 5.4, 4.8],
        prof_concave_fluted_band(z_foot=4.4, z_rim_in=8.6, z_rim_out=8.8, z_floor=6.4),
        n_s=54, n_u=20, z_base=0.6, name="ph_sa",
    )
    silk_b_r = _centerline_ribbon(
        [(0.0, 10.0), (18.0, 18.0), (34.0, 26.0)], [4.2, 4.4, 3.2],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=8.4, sharpness=0.65), n_s=28, n_u=16, z_base=0.6, name="ph_sb",
    )
    silk_c_r = _centerline_ribbon(
        [(0.0, -10.0), (18.0, -18.0), (34.0, -26.0)], [4.2, 4.4, 3.2],
        prof_baroque_keel(z_foot=4.4, z_peak_fn=8.4, sharpness=0.65), n_s=28, n_u=16, z_base=0.6, name="ph_sc",
    )
    ctr_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.0, 13.5, 7.0, 9.6, 3.8, 5.2, z_base=1.0, z_skirt=4.8, z_ridge=9.6, z_groove=6.8)
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 5.2, z_base=4.5, z_girdle=8.0, z_apex=10.8)

    flat = clip_flat_back_mm((slab - union_all(cuts)) + mirror_x_union(silk_a_r + silk_b_r + silk_c_r) + ctr_bez + ctr_gem)
    # 2 hidden underside elastic wrist/forearm strap bridges cleanly behind solid outer margins (X=±30, Y=0)!
    brs = [
        _make_clean_underside_bridge(-30.0, 0.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.35),
        _make_clean_underside_bridge(30.0, 0.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.35),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=46.0, r_vert=220.0, bridges=None, max_edge_mm=2.2)


def build_c015_p01_seth_shield_pin() -> mf.Manifold:
    """P01: Seth's iconic round bronze Sentinel buckler shield lapel pin."""
    ring = _beveled_ring_ribbon_circle(0.0, 0.0, r_in=16.5, r_out=24.0, z_foot=2.0, z_peak=7.6, n_seg=60, n_u=22, fluted=True, z_floor=5.4, z_base=0.0, name="ss_rim")
    core = make_domed_bead_mm(0.0, 0.0, 18.0, 18.0, z_base=0.0, z_foot=4.0, z_peak=9.2, n_ang=40, n_rad=10)
    boss = make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=4.0, z_foot=8.2, z_peak=11.0, n_ang=26, n_rad=8)
    rivets = union_all([
        make_domed_bead_mm(20.2 * math.cos(a), 20.2 * math.sin(a), 2.2, 2.2, z_base=3.0, z_foot=6.8, z_peak=8.8, n_ang=18, n_rad=6)
        for a in np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    ])
    m = clip_flat_back(ring + core + boss + rivets, z_min=0.0)
    m = _apply_standard_charm_back(m, 48.0, 48.0, z_floor=4.6, brooch_len=28.0)
    return _ground_manifold(m, center_xy=True)


def build_c015_p02_carmelita_hair_crest() -> mf.Manifold:
    """P02: Hunter Queen Carmelita twin-plume crimson-gold hair comb crest."""
    plume_r = _centerline_ribbon(
        [(0.0, -6.0), (14.0, 4.0), (28.0, 16.0), (35.0, 12.0), (22.0, -4.0), (6.0, -14.0)],
        [5.2, 6.0, 5.4, 3.2, 4.4, 4.6],
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=8.4, ridge_u=0.45),
        n_s=44, n_u=20, z_base=0.0, name="carm_pl",
    )
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 5.8, 9.6, z_base=2.5, z_girdle=7.6, z_apex=10.6)
    m = clip_flat_back(mirror_x_union(plume_r) + gem, z_min=0.0)
    m = apply_brooch_pin_channel(m, cx=0.0, cy=-4.0, length=28.0, width=5.4, depth=1.8)
    m = apply_magnet_pocket(m, cx=0.0, cy=-4.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c015_p03_citadel_bell_button() -> mf.Manifold:
    """P03: Pharloom Citadel miniature pointed bell-arch cloak button."""
    outer = _mirror_right_contour_to_ccw(_spline_chain([
        ([(0.0, 17.0), (11.0, 10.0), (15.0, -8.0), (12.0, -15.0), (0.0, -17.0)], 24),
    ]))
    slab = _build_quarter_round_nonconvex_slab(outer, thick=6.0, bev_top=1.3, bev_bot=0.4, n_top_steps=5)
    dome = make_domed_bead_mm(0.0, 0.0, 9.5, 11.0, z_base=2.0, z_foot=5.0, z_peak=8.8, n_ang=26, n_rad=8)
    m = clip_flat_back(slab + dome, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.8, axis="x")
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 2. Complete Batch 2 Character Specifications (`C010`–`C015`)
# ===========================================================================
def build_batch2_character_specs() -> list[dict[str, Any]]:
    return [
        # --- C010: Dung Defender (Ogrim) ---
        {
            "code": "C010",
            "slug": "Dung_Defender",
            "name": "Dung Defender (Ogrim)",
            "palette": ["#8C3144", "#242D4A"],
            "plate_groups": [
                ("main", "Ogrim Rhinoceros-Beetle Mask & Carapace Armor", "#8C3144", 1),
                ("accent", "Defender's Crest, Waist Clasp & Chitin Hardware", "#242D4A", 2),
            ],
            "notes": (
                "Five Great Knights museum-grade cosplay kit featuring Ogrim's curved adult-mannequin-fitted "
                "rhinoceros-stag beetle knight half-mask (`IPD=64 mm`, smooth 44-pt eye apertures, exact `+2` genus "
                "Rigged/Clean pair, `0.00 mm²` eye intrusion), sculpted Defender's Crest heraldic relief charm brooch, "
                "tall curved segmented scarab-beetle shoulder pauldron, horned chitin waist clasp, and matching Great Knight hardware."
            ),
            "parts": [
                {"id": "H01a", "slug": "DungDefender_RhinoBeetle_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Face / Head (Adult Mannequin IPD=64mm)", "mount": "2x hidden underside cheek elastic bridges (exact +2 genus)",
                 "builder": lambda: build_c010_dung_defender_mask(with_rig=True)},
                {"id": "H01b", "slug": "DungDefender_RhinoBeetle_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Face / Head (Optional Clean Display Shell)", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c010_dung_defender_mask(with_rig=False)},
                {"id": "H02", "slug": "Defenders_Crest_Heraldic_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Chest / Charm Brooch", "mount": "Flush 32mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c010_defenders_crest_brooch},
                {"id": "H03", "slug": "BeetleShell_Segmented_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Left & Right Shoulders (2-Axis Wrap)", "mount": "3x hidden underside 25mm strap bridges",
                 "builder": build_c010_beetle_shoulder_pauldron},
                {"id": "H04", "slug": "Chitinous_GreatKnight_Waist_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Waist / Armored Belt Centerpiece", "mount": "Flush 34mm brooch bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c010_chitin_waist_clasp},
                {"id": "P01", "slug": "GreatKnight_Carapace_Armband_Plate", "qty": 2, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Upper Arms / Forearms", "mount": "2x hidden underside elastic strap bridges",
                 "builder": build_c010_p01_carapace_armband},
                {"id": "P02", "slug": "RoyalWaterways_Beetle_Cape_Stud", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Cape / Tunic Trim", "mount": "Flush Z=0 recessed stitch-bar tunnel",
                 "builder": build_c010_p02_beetle_cape_stud},
                {"id": "P03", "slug": "Ogrim_FiveKnights_Lapel_Crest", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Lapel / Order Shield Pin", "mount": "Flush 25mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c010_p03_five_knights_crest},
            ],
        },
        # --- C011: Zote the Mighty ---
        {
            "code": "C011",
            "slug": "Zote_The_Mighty",
            "name": "Zote the Mighty",
            "palette": ["#ECEAE4", "#3E434F"],
            "plate_groups": [
                ("main", "Zote Scowling Vessel Mask & Shellwood Life Ender", "#ECEAE4", 1),
                ("accent", "57 Precepts Pin, Chitin Belt Buckle & Cloak Hardware", "#3E434F", 2),
            ],
            "notes": (
                "Knight of Great Renown cosplay suite featuring Zote's unmistakably grumpy asymmetric curved "
                "bug-vessel half-mask (crooked forked horn, flared angular cheek-horns, flat-topped 44-pt scowling "
                "half-moon eyes at `IPD=64 mm`, carved frown mouth, exact `+2` genus Rigged/Clean pair!), carved "
                "shellwood Life Ender charm brooch, 57 Precepts tattered-cloak banner pin, and crooked chitin belt buckle."
            ),
            "parts": [
                {"id": "H01a", "slug": "Zote_Scowling_Vessel_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": False,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Face / Head (Adult Mannequin IPD=64mm)", "mount": "2x hidden underside cheek-horn elastic bridges (exact +2 genus)",
                 "builder": lambda: build_c011_zote_mask(with_rig=True)},
                {"id": "H01b", "slug": "Zote_Scowling_Vessel_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": False,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Face / Head (Optional Clean Display Shell)", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c011_zote_mask(with_rig=False)},
                {"id": "H02", "slug": "LifeEnder_Shellwood_Charm_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": False,
                 "plate_group": "main", "zone": "Chest / Cloak Shellwood Charm", "mount": "Flush 24mm brooch-pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c011_life_ender_brooch},
                {"id": "H03", "slug": "FiftySeven_Precepts_Cloak_Pin", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Cloak / Precept Scroll Pin", "mount": "Flush 32mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c011_fiftyseven_precepts_pin},
                {"id": "H04", "slug": "Crooked_Chitin_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": False,
                 "plate_group": "accent", "zone": "Waist / Crooked Belt Buckle", "mount": "Twin 32mm belt strap windows + 3x magnet pockets (Ø8 + 2xØ6)",
                 "builder": build_c011_crooked_chitin_buckle},
                {"id": "P01", "slug": "Bretta_Golden_Zote_Charm_Pendant", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Lanyard / Belt Charm", "mount": "Top jump-ring eyelet + 24mm brooch bay & Ø8x2mm magnet",
                 "builder": build_c011_p01_golden_zote_charm},
                {"id": "P02", "slug": "Tattered_Cloak_Notched_Hem_Clasp", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Cloak Tattered Hem", "mount": "Flush Z=0 recessed stitch-bar tunnel",
                 "builder": build_c011_p02_tattered_hem_clasp},
                {"id": "P03", "slug": "Colosseum_Fool_Rivet_Stud", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Collar / Belt Trim", "mount": "Flush Ø6x2mm magnet pocket",
                 "builder": build_c011_p03_colosseum_fool_stud},
            ],
        },
        # --- C012: Nailmasters (Oro, Mato & Sheo) ---
        {
            "code": "C012",
            "slug": "Nailmasters_Oro_Mato_Sheo",
            "name": "Nailmasters (Oro, Mato & Sheo)",
            "palette": ["#7E3A54", "#C8B8A2"],
            "plate_groups": [
                ("main", "Nailmaster's Glory, Martial Shoulder Guard & Dojo Buckle", "#7E3A54", 1),
                ("accent", "Paintmaster Sheo Palette Brooch & Dojo Cloak Hardware", "#C8B8A2", 2),
            ],
            "notes": (
                "Hallownest Nail Sages tri-brother cosplay kit uniting Nailmaster's Glory 7-petal layered armor-lotus "
                "relief charm medallion, tall 4-tier curved martial lamellar sode shoulder guards, Paintmaster Sheo's "
                "sculpted kidney-palette & paintbrush cloak brooch, braided dojo-sash chitin buckle, and dojo trim hardware."
            ),
            "parts": [
                {"id": "H01", "slug": "Nailmasters_Glory_Relief_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Chest / Charm Medallion", "mount": "Flush 32mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c012_nailmasters_glory_medallion},
                {"id": "H02", "slug": "Martial_Lamellar_Shoulder_Guard_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Left & Right Shoulders (2-Axis Sode Wrap)", "mount": "3x hidden underside 25mm strap bridges",
                 "builder": build_c012_martial_shoulder_guard},
                {"id": "H03", "slug": "Paintmaster_Sheo_Palette_Brush_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": False,
                 "plate_group": "accent", "zone": "Apron / Cloak Sculpted Brooch", "mount": "Flush 32mm brooch-pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c012_sheo_palette_brush_brooch},
                {"id": "H04", "slug": "Braided_Dojo_Sash_Chitin_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Waist / Martial Obi-Sash Buckle", "mount": "Flush 34mm brooch bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c012_braided_dojo_buckle},
                {"id": "P01", "slug": "GreatNail_Sage_Cord_Toggle", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Haori / Martial Cloak Closure", "mount": "Flush Z=0 recessed stitch-bar tunnel",
                 "builder": build_c012_p01_sage_cord_toggle},
                {"id": "P02", "slug": "Sheo_PaintTube_Belt_Charm", "qty": 3, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Artist Apron / Belt Charms", "mount": "Top jump-ring eyelet + Ø6x2mm magnet pocket",
                 "builder": build_c012_p02_paint_tube_charm},
                {"id": "P03", "slug": "OroMato_Dojo_Scroll_Collar_Pin", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Collar / Lapel Pins", "mount": "Flush 24mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c012_p03_dojo_collar_pin},
                {"id": "P04", "slug": "Sash_Lacing_Bead_Keeper", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Dojo Sash / Cord Trim", "mount": "Flush Z=0 recessed stitch-bar tunnel",
                 "builder": build_c012_p04_sash_bead_keeper},
            ],
        },
        # --- C013: The Pale King & White Lady ---
        {
            "code": "C013",
            "slug": "Pale_King_And_White_Lady",
            "name": "The Pale King & White Lady",
            "palette": ["#F0F1EE", "#D4B66A"],
            "plate_groups": [
                ("main", "Pale King 7-Forked Wyrm Diadem & King's Brand", "#F0F1EE", 1),
                ("accent", "White Lady Root-Crown Brooch & Royal Palace Filigree", "#D4B66A", 2),
            ],
            "notes": (
                "Hallownest Royalty dual-monarch cosplay kit featuring the Pale King's curved jagged 7-forked Wyrm-crown "
                "forehead diadem (3 hidden wig/elastic bridges), the sacred pierced King's Brand chest medallion, the White "
                "Lady's intertwined pale-root tree-crown openwork brooch, Royal Palace gothic filigree cloak clasp, and palatial trim."
            ),
            "parts": [
                {"id": "H01", "slug": "PaleKing_7Forked_Wyrm_Diadem_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Forehead / Royal Crown Diadem", "mount": "3x hidden underside wig/elastic bridges",
                 "builder": build_c013_pale_king_wyrm_diadem},
                {"id": "H02", "slug": "Kings_Brand_Sacred_Chest_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Chest / Sacred Royal Medallion", "mount": "Flush 28mm brooch-pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c013_kings_brand_medallion},
                {"id": "H03", "slug": "WhiteLady_RootCrown_Openwork_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Chest / Mantle Openwork Brooch", "mount": "Flush 24mm brooch-pin bay + 2x magnet pockets (Ø8 + Ø6)",
                 "builder": build_c013_white_lady_root_brooch},
                {"id": "H04", "slug": "RoyalPalace_Filigree_Cloak_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Collar / Royal Mantle Clasp", "mount": "Flush 34mm brooch bay + 3x magnet pockets (Ø8 + 2xØ6)",
                 "builder": build_c013_royal_palace_cloak_clasp},
                {"id": "P01", "slug": "WhitePalace_Crown_Collar_Tip", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Collar Tips", "mount": "Flush Z=0 recessed stitch-bar tunnel",
                 "builder": build_c013_p01_wyrm_collar_tip},
                {"id": "P02", "slug": "Kingsmould_Armor_Cuff_Stud", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Cuffs / Sleeve Trim", "mount": "Flush Ø8x2mm magnet pocket",
                 "builder": build_c013_p02_kingsmould_cuff_stud},
                {"id": "P03", "slug": "PaleRoot_Hairpin_Ornament", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Wig / Hair Accents", "mount": "Flush 24mm hair-clip/brooch pin bay + Ø6x2mm magnet pocket",
                 "builder": build_c013_p03_paleroot_hairpin},
                {"id": "P04", "slug": "Royal_Seal_Mantle_Button", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Royal Mantle Front", "mount": "Flush Z=0 recessed stitch-bar tunnel",
                 "builder": build_c013_p04_royal_mantle_button},
            ],
        },
        # --- C014: The Three Dreamers (Lurien, Monomon & Herrah) ---
        {
            "code": "C014",
            "slug": "The_Three_Dreamers",
            "name": "The Three Dreamers (Lurien, Monomon & Herrah)",
            "palette": ["#EAECEF", "#3A4460"],
            "plate_groups": [
                ("main", "Lurien Cyclops Spire Mask & Monomon/Herrah Seals", "#EAECEF", 1),
                ("accent", "Black Egg Dreamnail Belt Clasp & Temple Hardware", "#3A4460", 2),
            ],
            "notes": (
                "Keepers of the Black Egg tri-Dreamer cosplay pack starring Lurien the Watcher's hornless curved "
                "elongated-spire cyclops half-mask (giant sculpted central cyclops aperture + discreet adult `IPD=64 mm` "
                "44-pt viewing slits, exact `+2` genus Rigged/Clean pair!), Monomon's dual-dot oval Teacher seal brooch, "
                "Herrah's six-eyed Deepnest Beast crest medallion, and Black Egg Temple Dreamnail mandala belt clasp."
            ),
            "parts": [
                {"id": "H01a", "slug": "Lurien_Cyclops_Spire_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Face / Head (Adult Mannequin IPD=64mm)", "mount": "2x hidden underside temple elastic bridges (exact +2 genus)",
                 "builder": lambda: build_c014_lurien_cyclops_mask(with_rig=True)},
                {"id": "H01b", "slug": "Lurien_Cyclops_Spire_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Face / Head (Optional Clean Display Shell)", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c014_lurien_cyclops_mask(with_rig=False)},
                {"id": "H02", "slug": "Monomon_DualDot_Teacher_Seal_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Chest / Teacher Robe Seal", "mount": "Flush 30mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c014_monomon_teacher_seal},
                {"id": "H03", "slug": "Herrah_SixEyed_Beast_Crest_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Chest / Deepnest Queen Medallion", "mount": "Flush 32mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c014_herrah_beast_medallion},
                {"id": "H04", "slug": "BlackEgg_Dreamnail_Sigil_Belt_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Waist / Black Egg Belt Clasp", "mount": "Flush 34mm brooch bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c014_blackegg_dreamnail_clasp},
                {"id": "P01", "slug": "Watcher_Telescope_Lanyard_Charm", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Belt / Spire Lanyard Charm", "mount": "Top jump-ring eyelet + Ø6x2mm magnet pocket",
                 "builder": build_c014_p01_watcher_spire_charm},
                {"id": "P02", "slug": "Deepnest_SilkWeb_Cloak_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Cloak / Veil Fastener", "mount": "Flush Z=0 recessed stitch-bar tunnel",
                 "builder": build_c014_p02_deepnest_web_clasp},
                {"id": "P03", "slug": "BlackEgg_ChainSeal_Link", "qty": 6, "curved": False, "symmetric": True,
                 "check_rear_mount": False, "plate_group": "accent", "zone": "Black Egg Temple Binding Chain", "mount": "Interlocking gothic chain link",
                 "builder": build_c014_p03_blackegg_chain_link},
            ],
        },
        # --- C015: Silksong Citadel & Pharloom Cast (Seth, Carmelite & Trobbio) ---
        {
            "code": "C015",
            "slug": "Silksong_Citadel_Cast",
            "name": "Silksong Citadel & Pharloom Cast (Seth, Carmelite & Trobbio)",
            "palette": ["#D8B154", "#8B2C42"],
            "plate_groups": [
                ("main", "Seth Armored Brow Mask, Citadel Bell Spire & Forearm Brace", "#D8B154", 1),
                ("accent", "Trobbio Butterfly-Plume Clasp & Pharloom Cast Hardware", "#8B2C42", 2),
            ],
            "notes": (
                "Hollow Knight: Silksong Citadel & Pharloom ensemble kit uniting Seth the Shield-Sentinel's curved "
                "armored bug-knight brow mask (`IPD=64 mm`, twin outward-V sentinel antennae, 44-pt eye cutouts, exact "
                "`+2` genus Rigged/Clean pair!), Citadel Golden-Bell spire cloak brooch, Trobbio's flamboyant theatrical "
                "butterfly-plume stage clasp, Pharloom gilded-silk curved forearm brace (Carmelita filigree), and cast pins."
            ),
            "parts": [
                {"id": "H01a", "slug": "Seth_ShieldSentinel_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "expected_n_bridges": 2, "plate_group": "main",
                 "zone": "Face / Head (Adult Mannequin IPD=64mm)", "mount": "2x hidden underside temple elastic bridges (exact +2 genus)",
                 "builder": lambda: build_c015_seth_sentinel_mask(with_rig=True)},
                {"id": "H01b", "slug": "Seth_ShieldSentinel_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "optional_clean": True, "needs_supports": True, "plate_group": "main",
                 "zone": "Face / Head (Optional Clean Display Shell)", "mount": "Clean inner shell (no bridges)",
                 "builder": lambda: build_c015_seth_sentinel_mask(with_rig=False)},
                {"id": "H02", "slug": "Citadel_GoldenBell_Spire_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Chest / Citadel Cathedral Brooch", "mount": "Flush 26mm brooch-pin bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c015_citadel_bell_spire_brooch},
                {"id": "H03", "slug": "Trobbio_ButterflyPlume_Stage_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Collar / Theatrical Stage Clasp", "mount": "Flush 34mm brooch bay + 2x Ø8x2mm magnet pockets",
                 "builder": build_c015_trobbio_butterfly_clasp},
                {"id": "H04", "slug": "Pharloom_GildedSilk_Forearm_Brace_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "needs_supports": True, "plate_group": "main", "zone": "Left & Right Forearms (2-Axis Limb Wrap)", "mount": "2x hidden underside elastic arm-strap bridges",
                 "builder": build_c015_pharloom_forearm_brace},
                {"id": "P01", "slug": "Seth_Round_Sentinel_Shield_Pin", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "main", "zone": "Lapel / Sentinel Buckler Pin", "mount": "Flush 28mm brooch-pin bay + Ø8x2mm magnet pocket",
                 "builder": build_c015_p01_seth_shield_pin},
                {"id": "P02", "slug": "Carmelita_Crimson_Hair_Comb_Crest", "qty": 1, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Hair / Crown Dancer Crest", "mount": "Flush 28mm hair-clip/brooch bay + Ø8x2mm magnet pocket",
                 "builder": build_c015_p02_carmelita_hair_crest},
                {"id": "P03", "slug": "Citadel_Choir_Bell_Robe_Button", "qty": 4, "curved": False, "symmetric": True,
                 "plate_group": "accent", "zone": "Citadel Robe Front", "mount": "Flush Z=0 recessed stitch-bar tunnel",
                 "builder": build_c015_p03_citadel_bell_button},
            ],
        },
    ]


# ===========================================================================
# 3. Quantitative Pre-Flight, 0.5mm Raycast & ALL-15 Filled-Triangle XY IoU
# ===========================================================================
def _solid_to_trimesh(solid: mf.Manifold) -> trimesh.Trimesh:
    bb = solid.bounding_box()
    s = solid.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    mm = s.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(mm.vert_properties[:, :3], dtype=np.float64),
        faces=np.asarray(mm.tri_verts, dtype=np.int64),
        process=True,
    )


def _audit_mask_rig_eye_and_front_poke(
    tm_rig: trimesh.Trimesh,
    tm_clean: trimesh.Trimesh,
    step_mm: float = 0.5,
) -> tuple[float, float, int]:
    """
    0.5 mm orthographic +Z -> -Z raycast audit comparing Rigged (`H01a`) vs Clean (`H01b`):
      - `eye_intrusion_mm2` must be exact `0.00 mm²` (`0` px)
      - `max_front_poke_mm` must be `<= 0.008 mm`!
    """
    bb_c = tm_clean.bounds
    bb_r = tm_rig.bounds
    dz_align = float(bb_c[1][2] - bb_r[1][2])
    tm_r_al = tm_rig.copy()
    if abs(dz_align) > 1e-6:
        tm_r_al.apply_translation([0.0, 0.0, dz_align])

    xs = np.arange(float(bb_c[0][0]) - 1.0, float(bb_c[1][0]) + 1.0, step_mm)
    ys = np.arange(float(bb_c[0][1]) - 1.0, float(bb_c[1][1]) + 1.0, step_mm)
    gx, gy = np.meshgrid(xs, ys)
    n_pts = gx.size
    z_top = float(max(bb_c[1][2], bb_r[1][2] + dz_align)) + 20.0
    origins = np.column_stack([gx.ravel(), gy.ravel(), np.full(n_pts, z_top)])
    dirs = np.tile(np.array([[0.0, 0.0, -1.0]]), (n_pts, 1))

    loc_c, idx_c, _ = tm_clean.ray.intersects_location(origins, dirs, multiple_hits=False)
    loc_r, idx_r, _ = tm_r_al.ray.intersects_location(origins, dirs, multiple_hits=False)

    z_c = np.full(n_pts, np.nan, dtype=np.float64)
    z_r = np.full(n_pts, np.nan, dtype=np.float64)
    if len(idx_c):
        z_c[idx_c] = loc_c[:, 2]
    if len(idx_r):
        z_r[idx_r] = loc_r[:, 2]

    intruded_px = int(np.sum(np.isnan(z_c) & (~np.isnan(z_r))))
    eye_intrusion_mm2 = intruded_px * (step_mm * step_mm)
    both = (~np.isnan(z_c)) & (~np.isnan(z_r))
    max_front_poke = float(np.max(z_r[both] - z_c[both])) if np.any(both) else 0.0
    return eye_intrusion_mm2, max(0.0, max_front_poke), intruded_px


def _rasterize_filled_triangles_xy(tm: trimesh.Trimesh, pitch_mm: float = 0.5, pad_mm: float = 2.0) -> np.ndarray:
    """
    Exact 0.5 mm filled-triangle XY silhouette rasterizer (centered at bounding-box XY center).
    Every triangle is rasterized as a solid filled 2D polygon onto a binary boolean mask!
    """
    v = np.asarray(tm.vertices, dtype=np.float64)
    f = np.asarray(tm.faces, dtype=np.int64)
    cx = 0.5 * float(v[:, 0].min() + v[:, 0].max())
    cy = 0.5 * float(v[:, 1].min() + v[:, 1].max())
    vx = v[:, 0] - cx
    vy = v[:, 1] - cy
    half_span = max(float(np.abs(vx).max()), float(np.abs(vy).max())) + pad_mm
    side = int(math.ceil((2.0 * half_span) / pitch_mm))
    if side % 2 == 1:
        side += 1
    half_px = 0.5 * side

    px = vx / pitch_mm + half_px
    py = vy / pitch_mm + half_px

    img = Image.new("L", (side, side), 0)
    draw = ImageDraw.Draw(img)
    tris_x = px[f]
    tris_y = py[f]
    # Rasterize all non-degenerate XY triangles
    area2 = np.abs(
        (tris_x[:, 1] - tris_x[:, 0]) * (tris_y[:, 2] - tris_y[:, 0])
        - (tris_x[:, 2] - tris_x[:, 0]) * (tris_y[:, 1] - tris_y[:, 0])
    )
    keep = area2 > 1e-4
    tx = tris_x[keep]
    ty = tris_y[keep]
    for i in range(len(tx)):
        draw.polygon(
            [(float(tx[i, 0]), float(ty[i, 0])), (float(tx[i, 1]), float(ty[i, 1])), (float(tx[i, 2]), float(ty[i, 2]))],
            fill=255,
        )
    return np.asarray(img, dtype=np.uint8) > 0


def _xy_silhouette_max_rot_iou(mask_a: np.ndarray, mask_b: np.ndarray) -> tuple[float, int]:
    """Compute max exact filled-triangle XY IoU across 0°/90°/180°/270° rotations (centered!)."""
    s = max(mask_a.shape[0], mask_b.shape[0])
    def _pad_center(m: np.ndarray, target: int) -> np.ndarray:
        if m.shape[0] == target:
            return m
        out = np.zeros((target, target), dtype=bool)
        off = (target - m.shape[0]) // 2
        out[off:off + m.shape[0], off:off + m.shape[1]] = m
        return out

    a = _pad_center(mask_a, s)
    b0 = _pad_center(mask_b, s)
    best_iou = 0.0
    best_deg = 0
    for k in range(4):
        bk = np.rot90(b0, k)
        inter = int(np.count_nonzero(a & bk))
        union = int(np.count_nonzero(a | bk))
        iou = float(inter) / float(max(1, union))
        if iou > best_iou:
            best_iou = iou
            best_deg = k * 90
    return best_iou, best_deg


def _xyz_centered_chamfer(tm_a: trimesh.Trimesh, tm_b: trimesh.Trimesh, n_samples: int = 3000) -> float:
    """XYZ-centered 3,000-sample mean symmetric Chamfer distance (mm)."""
    def _pts(tm: trimesh.Trimesh) -> np.ndarray:
        pts, _ = trimesh.sample.sample_surface(tm, n_samples)
        c = 0.5 * (tm.bounds[0] + tm.bounds[1])
        return pts - c
    pa = _pts(tm_a)
    pb = _pts(tm_b)
    d_ab = float(np.mean(cKDTree(pb).query(pa, k=1)[0]))
    d_ba = float(np.mean(cKDTree(pa).query(pb, k=1)[0]))
    return 0.5 * (d_ab + d_ba)


def run_all15_anti_clone_and_sha_audit(
    in_memory_b2_heroes: dict[str, tuple[str, trimesh.Trimesh]] | None = None,
    iou_ceiling: float = 0.72,
) -> dict[str, Any]:
    """
    Exact 0.5 mm filled-triangle XY silhouette IoU (`0°/90°/180°/270°`) + XYZ-centered 3,000-sample Chamfer
    across ALL Heroes (flat + curved!) in ALL 15 `MW_114` packs (`C001`–`C015`), PLUS full STL SHA-256
    cross-character duplicate check (0 unflagged duplicates allowed!).
    """
    series_root = get_series_root(SERIES_CODE)
    heroes: list[tuple[str, str, trimesh.Trimesh]] = []  # (key, char_code, tm)

    # 1. Load existing Hero STLs from disk (`C001`–`C015`, skipping optional_clean duplicates of same mask)
    b2_mem_codes = {v[0] for v in in_memory_b2_heroes.values()} if in_memory_b2_heroes else set()
    for cdir in sorted(series_root.glob("C*")):
        man_p = cdir / "ACCESSORY_MANIFEST.json"
        if not man_p.exists():
            continue
        man = json.loads(man_p.read_text(encoding="utf-8"))
        ccode = str(man.get("code", cdir.name[:4]))
        if ccode in b2_mem_codes:
            continue
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in man.get("pieces", []):
            uid = str(p["id"])
            if not (bool(p.get("mw99_bespoke_hero")) or uid.startswith("H")):
                continue
            if p.get("optional_clean") or p.get("shared_utility"):
                continue
            stl_p = stl_dir / p["file"]
            if not stl_p.exists():
                continue
            tm = trimesh.load(stl_p, force="mesh")
            heroes.append((f"{ccode}_{uid}_{p['file'].replace('MW114_', '').replace('_mm.stl', '')[:36]}", ccode, tm))

    # 2. Append any in-memory Batch 2 heroes (during --geom-check preflight)
    if in_memory_b2_heroes:
        for key, (ccode, tm) in sorted(in_memory_b2_heroes.items()):
            heroes.append((key, ccode, tm))

    print(f"\n=== ALL-15 MW_114 EXACT 0.5mm FILLED-TRIANGLE XY SILHOUETTE ANTI-CLONE GATE ({len(heroes)} Heroes) ===", flush=True)
    masks: dict[str, np.ndarray] = {}
    t_r = time.time()
    for key, _, tm in heroes:
        masks[key] = _rasterize_filled_triangles_xy(tm, pitch_mm=0.5)
    print(f"  Rasterized {len(heroes)} hero meshes at exact 0.5mm pitch in {time.time() - t_r:.1f}s", flush=True)

    b2_set = set(BATCH2_CODES)
    b2_pairs: list[tuple[float, int, float, str, str]] = []
    b2_violations: list[str] = []

    for i in range(len(heroes)):
        ki, ci, tmi = heroes[i]
        for j in range(i + 1, len(heroes)):
            kj, cj, tmj = heroes[j]
            if ci == cj:
                continue  # Cross-character pairs only!
            if (ci not in b2_set) and (cj not in b2_set):
                continue  # Focus violation gate on ALL Batch-2-involved cross-character pairs across C001..C015!
            iou, deg = _xy_silhouette_max_rot_iou(masks[ki], masks[kj])
            if iou >= 0.55:
                cham = _xyz_centered_chamfer(tmi, tmj, n_samples=3000)
            else:
                cham = -1.0
            b2_pairs.append((iou, deg, cham, ki, kj))
            if iou >= iou_ceiling:
                b2_violations.append(f"{ki} vs {kj}: IoU={iou:.4f} (@{deg}°) >= {iou_ceiling} (Chamfer={cham:.2f}mm)")

    b2_pairs.sort(key=lambda x: x[0], reverse=True)
    print(f"  Evaluated {len(b2_pairs)} cross-character Batch-2-involved hero pairs (C001-C015):", flush=True)
    print("  Top-12 Highest XY Silhouette IoU Pairs (Batch 2 vs All 15 Packs):", flush=True)
    for iou, deg, cham, ki, kj in b2_pairs[:12]:
        if cham < 0.0:
            tmi = next(t for k, _, t in heroes if k == ki)
            tmj = next(t for k, _, t in heroes if k == kj)
            cham = _xyz_centered_chamfer(tmi, tmj, n_samples=3000)
        st = "FAIL" if iou >= iou_ceiling else "PASS"
        print(f"    [{st}] IoU={iou:.4f} (@{deg:3d}°) | Chamfer={cham:5.2f}mm | {ki:38s} vs {kj}", flush=True)

    # 3. Full cross-character STL SHA-256 check across ALL STLs on disk in MW_114!
    sha_map: dict[str, list[dict[str, Any]]] = {}
    for cdir in sorted(series_root.glob("C*")):
        man_p = cdir / "ACCESSORY_MANIFEST.json"
        if not man_p.exists():
            continue
        man = json.loads(man_p.read_text(encoding="utf-8"))
        ccode = str(man.get("code", cdir.name[:4]))
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in man.get("pieces", []):
            stl_p = stl_dir / p["file"]
            if not stl_p.exists():
                continue
            sha = hashlib.sha256(stl_p.read_bytes()).hexdigest()
            sha_map.setdefault(sha, []).append({
                "code": ccode,
                "id": p["id"],
                "file": p["file"],
                "shared_utility": bool(p.get("shared_utility", False)),
            })

    unflagged_sha_dupes: list[dict[str, Any]] = []
    for sha, entries in sha_map.items():
        codes = {e["code"] for e in entries}
        if len(codes) >= 2:
            if not all(e["shared_utility"] for e in entries):
                unflagged_sha_dupes.append({"sha256": sha[:16], "entries": entries})

    print(
        f"  [ANTI-CLONE SUMMARY] Batch-2-involved IoU>={iou_ceiling} violations={len(b2_violations)} | "
        f"max_b2_IoU={(b2_pairs[0][0] if b2_pairs else 0.0):.4f} | unflagged_SHA256_dupes={len(unflagged_sha_dupes)}",
        flush=True,
    )
    return {
        "passed": (len(b2_violations) == 0) and (len(unflagged_sha_dupes) == 0),
        "heroes_scanned": len(heroes),
        "b2_pairs_checked": len(b2_pairs),
        "max_b2_iou": b2_pairs[0][0] if b2_pairs else 0.0,
        "b2_violations": b2_violations,
        "unflagged_sha_dupes": unflagged_sha_dupes,
    }


def run_geom_preflight(only_codes: list[str] | None = None) -> None:
    specs = build_batch2_character_specs()
    if only_codes:
        want = {c.upper() for c in only_codes}
        specs = [s for s in specs if s["code"] in want]

    errors: list[str] = []
    in_mem_heroes: dict[str, tuple[str, trimesh.Trimesh]] = {}
    t0 = time.time()

    for spec in specs:
        code = spec["code"]
        print(f"\n=== GEOM CHECK: {SERIES_CODE}-{code} {spec['name']} ===", flush=True)
        genus_map: dict[str, int] = {}
        tm_map: dict[str, trimesh.Trimesh] = {}

        for p in spec["parts"]:
            uid = p["id"]
            is_hero = bool(p.get("hero", False)) or uid.startswith("H")
            is_curved = bool(p.get("curved", False))
            solid = p["builder"]()
            if solid.status() != mf.Error.NoError:
                errors.append(f"{code}-{uid}: Manifold status={solid.status()}")
                continue
            decs = solid.decompose()
            if len(decs) != int(p.get("islands", 1)):
                errors.append(f"{code}-{uid}: islands={len(decs)} != expected {p.get('islands', 1)}")

            tm = _solid_to_trimesh(solid)
            tm_map[uid] = tm
            dims = tm.bounds[1] - tm.bounds[0]
            tris = len(tm.faces)
            uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
            n_fac = max(1, int(len(tm.facets)))
            tpf = tris / float(n_fac)
            genus, _ = _compute_mesh_genus_and_euler(tm)
            genus_map[uid] = genus

            if dims[0] > 224.0 or dims[1] > 224.0 or dims[2] > 240.0:
                errors.append(f"{code}-{uid}: Exceeds 224mm XY ceiling: {dims[0]:.1f}x{dims[1]:.1f}x{dims[2]:.1f}mm")

            # Strict Batch 2 Anti-Padding & Richness Floor (`tris >= 2000`, `uniq_normals >= 600`, `tpf <= 10.0`)
            if is_hero:
                if tris < 2000:
                    errors.append(f"{code}-{uid}: Hero tris={tris} < 2000")
                if uniq_n < 600:
                    errors.append(f"{code}-{uid}: Hero uniq_normals={uniq_n} < 600")
                if tpf > 10.0:
                    errors.append(f"{code}-{uid}: Hero tris/facet={tpf:.2f} > 10.0")
                if not p.get("optional_clean"):
                    in_mem_heroes[f"{code}_{uid}_{p['slug'][:30]}"] = (code, tm)
            else:
                min_t = 60 if p.get("shared_utility") else 250
                if tris < min_t:
                    errors.append(f"{code}-{uid}: Part tris={tris} < {min_t}")

            # X-Symmetry check
            sym_err = 0.0
            if p.get("symmetric"):
                vs = np.asarray(tm.vertices, dtype=np.float64)
                tree = cKDTree(vs)
                step = max(1, len(vs) // 3000)
                samp = vs[::step].copy()
                samp[:, 0] = -samp[:, 0]
                sym_err = float(np.mean(tree.query(samp, k=1)[0]))
                if sym_err > 0.35:
                    errors.append(f"{code}-{uid}: Symmetry err={sym_err:.3f}mm > 0.35mm")

            # Rear mount check
            if p.get("check_rear_mount", True) and not p.get("optional_clean") and not p.get("shared_utility"):
                ml = p["mount"].lower()
                if (not is_curved) and any(k in ml for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot")):
                    if not _check_flat_rear_mount_cavity(tm, float(dims[2])):
                        errors.append(f"{code}-{uid}: Flat rear mount cavity NOT detected!")
                elif is_curved and any(k in ml for k in ("bridge", "eyelet", "rig", "strap", "elastic")):
                    if genus < 1:
                        errors.append(f"{code}-{uid}: Curved rigged genus={genus} < 1")

            print(
                f"  [OK] {uid:4s} | {dims[0]:5.1f}x{dims[1]:5.1f}x{dims[2]:4.1f}mm | "
                f"{tris:6,d} tris | un={uniq_n:5d} | tpf={tpf:4.2f} | g={genus} | sym={sym_err:.3f}",
                flush=True,
            )

        # Strict Mask Ergonomics Gold Standard: exact +2 genus lock + 0.00 mm^2 eye intrusion + <= 0.008 mm front poke!
        if "H01a" in genus_map and "H01b" in genus_map:
            g_rig, g_cln = genus_map["H01a"], genus_map["H01b"]
            if g_rig != g_cln + 2:
                errors.append(f"{code}: Mask genus lock FAILED! genus(H01a)={g_rig} != genus(H01b)={g_cln} + 2")
            else:
                print(f"  [GENUS LOCK PASS] {code} H01a (g={g_rig}) == H01b (g={g_cln}) + 2!", flush=True)

            intr_mm2, poke_mm, intr_px = _audit_mask_rig_eye_and_front_poke(tm_map["H01a"], tm_map["H01b"], step_mm=0.5)
            if intr_px > 0 or poke_mm > 0.008:
                errors.append(
                    f"{code}: 0.5mm raycast FAILED! eye_intrusion={intr_mm2:.2f}mm^2 ({intr_px} px), "
                    f"max_front_poke={poke_mm:.5f}mm (>0.008mm)"
                )
            else:
                print(
                    f"  [0.5mm RAYCAST PASS] {code}: eye_intrusion={intr_mm2:.2f}mm^2 ({intr_px} px) | "
                    f"max_front_poke={poke_mm:.5f}mm (<=0.008mm)!",
                    flush=True,
                )

    # Run full All-15 XY silhouette anti-clone gate right in preflight!
    ac = run_all15_anti_clone_and_sha_audit(in_memory_b2_heroes=in_mem_heroes, iou_ceiling=0.72)
    errors.extend(ac["b2_violations"])

    print(f"\nBatch 2 Geom pre-flight finished in {time.time() - t0:.1f}s | errors={len(errors)}", flush=True)
    if errors:
        print("ERRORS:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("ALL BATCH 2 GEOMETRY, MASK ERGONOMICS & ALL-15 ANTI-CLONE CHECKS PASSED 100%!", flush=True)


# ===========================================================================
# 4. Compact 1280px Batch 2 Blender Hero Proof Collage Builder
# ===========================================================================
def build_batch2_heroes_collage(out_jpg: Path) -> Path:
    series_root = get_series_root(SERIES_CODE)
    proofs = []
    for code in BATCH2_CODES:
        hits = sorted(series_root.glob(f"{code}_*/07_Real_Print_Photos/05_MW_114_{code}_Bespoke_Heroes_Proof.png"))
        if hits:
            proofs.append((hits[0].parent.parent.name, hits[0]))

    if not proofs:
        raise FileNotFoundError(f"No Batch 2 Bespoke_Heroes_Proof PNGs found in {series_root}")

    cols = 3
    rows = (len(proofs) + cols - 1) // cols
    cell_w, cell_h, header_h = 426, 390, 44
    canvas = Image.new("RGB", (cols * cell_w, header_h + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, header_h], fill=(26, 32, 46))
    draw.text(
        (14, 12),
        f"MW_114 HOLLOW KNIGHT & SILKSONG BATCH 2 (C010-C015) — ALL {len(proofs)} BLENDER HERO BOARDS",
        fill=(255, 226, 130),
    )

    for idx, (folder_nm, png_p) in enumerate(proofs):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, header_h + r * cell_h
        draw.rectangle([x0 + 3, y0 + 3, x0 + cell_w - 3, y0 + cell_h - 3], fill=(20, 24, 34), outline=(60, 72, 96), width=1)
        draw.text((x0 + 10, y0 + 6), folder_nm[:46], fill=(235, 240, 255))
        with Image.open(png_p) as im:
            im_rgb = im.convert("RGB")
            im_rgb.thumbnail((cell_w - 14, cell_h - 32), Image.Resampling.LANCZOS)
            px = x0 + (cell_w - im_rgb.width) // 2
            py = y0 + 26 + (cell_h - 30 - im_rgb.height) // 2
            canvas.paste(im_rgb, (px, py))

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=92)
    print(f"[COLLAGE OK] Saved {out_jpg} ({canvas.width}x{canvas.height}px, {len(proofs)} boards)", flush=True)
    return out_jpg


# ===========================================================================
# 5. Full All-15 Post-Build Quantitative Audit (`--audit-all-15`)
# ===========================================================================
def run_full_postbuild_audit() -> None:
    series_root = get_series_root(SERIES_CODE)
    print("\n" + "=" * 88)
    print("FULL POST-BUILD QUANTITATIVE AUDIT — MW_114 BATCH 2 (C010-C015) & ALL 15 PACKS")
    print("=" * 88, flush=True)
    failures: list[str] = []

    # 1. audit_character_pack() on all 6 Batch 2 packs (`6/6 PASS`)
    for code in BATCH2_CODES:
        dirs = sorted(series_root.glob(f"{code}_*"))
        if not dirs:
            failures.append(f"Missing folder for {code}")
            continue
        cdir = dirs[0]
        qa = audit_character_pack(cdir, series_root=series_root, require_renders=True)
        print(f"  [QA {'PASS' if qa['passed'] else 'FAIL'}] {cdir.name:44s} | errors={len(qa['errors'])} | warns={len(qa['warnings'])}", flush=True)
        if not qa["passed"]:
            for e in qa["errors"]:
                print(f"    ERR: {e}", flush=True)
                failures.append(f"{code}: {e}")

        # Verify Hero richness + exact +2 genus + 0.5mm raycast on exported disk STLs!
        man = json.loads((cdir / "ACCESSORY_MANIFEST.json").read_text(encoding="utf-8"))
        stl_dir = cdir / "05_Final_STL_Under500k"
        tms: dict[str, trimesh.Trimesh] = {}
        for p in man["pieces"]:
            uid = p["id"]
            tm = trimesh.load(stl_dir / p["file"], force="mesh")
            zf = tm.vertices[tm.faces, 2]
            up_z0 = (zf.max(axis=1) <= 0.05) & (tm.face_normals[:, 2] > 0.5)
            up_z0_area = float(tm.area_faces[up_z0].sum())
            if up_z0_area > 0.0:
                failures.append(f"{code}-{uid} upward_z0_area={up_z0_area:.4f}mm^2 ({int(up_z0.sum())} faces) > 0")
            if uid.startswith("H"):
                tms[uid] = tm
                tris = len(tm.faces)
                un = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                tpf = tris / float(max(1, len(tm.facets)))
                if tris < 2000 or un < 600 or tpf > 10.0:
                    failures.append(f"{code}-{uid} disk richness FAIL: tris={tris}, un={un}, tpf={tpf:.2f}")
        if "H01a" in tms and "H01b" in tms:
            g_rig, _ = _compute_mesh_genus_and_euler(tms["H01a"])
            g_cln, _ = _compute_mesh_genus_and_euler(tms["H01b"])
            intr_mm2, poke_mm, intr_px = _audit_mask_rig_eye_and_front_poke(tms["H01a"], tms["H01b"], step_mm=0.5)
            ok_m = (g_rig == g_cln + 2) and (intr_px == 0) and (poke_mm <= 0.008)
            print(
                f"    [MASK {'PASS' if ok_m else 'FAIL'}] {code}: g_rig={g_rig} (g_clean={g_cln}+2) | "
                f"eye_intrusion={intr_mm2:.2f}mm^2 ({intr_px}px) | front_poke={poke_mm:.5f}mm",
                flush=True,
            )
            if not ok_m:
                failures.append(f"{code} mask ergonomics FAIL: g={g_rig}/{g_cln}, intr={intr_px}, poke={poke_mm:.5f}")

    # 2. audit_series_distinctness("MW_114") across ALL 15 packs
    dist = audit_series_distinctness(series_root)
    print(
        f"\n  [DISTINCTNESS {'PASS' if dist['passed'] else 'FAIL'}] chars={dist['characters_scanned']} | "
        f"heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}",
        flush=True,
    )
    if not dist["passed"]:
        failures.append(f"audit_series_distinctness FAILED: {dist['duplicates']}")

    # 3. Exact 0.5mm filled-triangle XY silhouette IoU (<0.72) + 0 unflagged SHA-256 dupes across ALL 15 packs!
    ac = run_all15_anti_clone_and_sha_audit(in_memory_b2_heroes=None, iou_ceiling=0.72)
    if not ac["passed"]:
        failures.extend(ac["b2_violations"])
        for d in ac["unflagged_sha_dupes"]:
            failures.append(f"Unflagged SHA-256 duplicate: {d}")

    if failures:
        print("\nAUDIT FAILURES:")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print("\nALL 15 MW_114 QUANTITATIVE, MASK ERGONOMICS, ANTI-CLONE & SHA-256 AUDITS PASSED 100%!", flush=True)


# ===========================================================================
# 6. CLI Entrypoint
# ===========================================================================
def main() -> None:
    ap = argparse.ArgumentParser(description="MW_114 Hollow Knight & Silksong Batch 2 (C010-C015) Cosplay CAD Builder")
    ap.add_argument("--pull-refs-only", action="store_true", help="Pull canonical Team Cherry wiki references & proof sheet only")
    ap.add_argument("--geom-check", action="store_true", help="Run pure-Python geometry, mask raycast & all-15 anti-clone preflight")
    ap.add_argument("--audit-all-15", action="store_true", help="Run full post-build quantitative & anti-clone audit across all 15 packs")
    ap.add_argument("--only", nargs="+", default=None, help="Target specific Batch 2 pack codes (e.g. C010 C011)")
    ap.add_argument("--no-render", action="store_true", help="Skip Blender renders")
    ap.add_argument("--collage-only", action="store_true", help="Compose 1280px Batch 2 Blender hero proof collage")
    args = ap.parse_args()

    if args.pull_refs_only:
        pull_batch2_canonical_references(only_codes=args.only)
        return
    if args.geom_check:
        run_geom_preflight(only_codes=args.only)
        return
    if args.audit_all_15:
        run_full_postbuild_audit()
        return
    if args.collage_only:
        build_batch2_heroes_collage(Path(tempfile.gettempdir()) / "mw114_b2_heroes_collage.jpg")
        return

    # Full Batch 2 Production Pipeline!
    specs = build_batch2_character_specs()
    if args.only:
        want = {c.upper() for c in args.only}
        specs = [s for s in specs if s["code"] in want]

    # Ensure clean canonical references exist for all targeted Batch 2 packs
    series_root = get_series_root(SERIES_CODE)
    missing_refs = [
        s["code"] for s in specs
        if not (series_root / f"{s['code']}_{s['slug']}_Accessories" / "01_Reference_Photos" / "reference_sources.json").exists()
    ]
    if missing_refs:
        pull_batch2_canonical_references(only_codes=missing_refs)

    # Pre-materialize stage directories on Google Drive for Desktop before subprocesses write into them
    stage_dirs = (
        "01_Reference_Photos", "02_Paint_And_Finish_Concepts", "04_Blender_Working",
        "05_Final_STL_Under500k", "06_Bambu_3MF_Profile", "07_Real_Print_Photos",
    )
    for spec in specs:
        cdir = series_root / f"{spec['code']}_{spec['slug']}_Accessories"
        for sd in stage_dirs:
            (cdir / sd).mkdir(parents=True, exist_ok=True)
    time.sleep(0.6)

    manifests: list[dict[str, Any]] = []
    for spec in specs:
        m = None
        for attempt in range(1, 4):
            try:
                m = run_series_character_build(
                    SERIES_CODE,
                    spec,
                    render_blender=not args.no_render,
                    write_listing=True,
                    strict_qa=True,
                    rebuild_series_index_after=False,
                )
                break
            except (OSError, Exception) as exc:
                if attempt == 3 or "QA GATE FAILED" in str(exc):
                    raise
                print(f"  [RETRY {attempt}/3] Transient error on {SERIES_CODE}-{spec['code']}: {exc}", flush=True)
                time.sleep(3.0 * attempt)
        assert m is not None
        manifests.append(m)

    idx_path = rebuild_series_index(SERIES_CODE)
    print(f"\n[SERIES INDEX OK — ALL 15 PACKS] {idx_path}", flush=True)

    if not args.no_render:
        build_batch2_heroes_collage(Path(tempfile.gettempdir()) / "mw114_b2_heroes_collage.jpg")

    run_full_postbuild_audit()

    print("\n" + "=" * 92)
    print(f"{'Code':6s} | {'Character':46s} | {'STLs':4s} | {'Pcs':3s} | {'PLA(g)':7s} | {'3MF':6s} | {'QA'}")
    print("-" * 92)
    for m in manifests:
        b3 = m.get("bambu_3mf_profile") or {}
        print(
            f"{m['code']:6s} | {m['character'][:46]:46s} | {m['total_unique_stls']:4d} | "
            f"{m['total_printed_pieces']:3d} | {m['total_full_costume_pla_g']:7.1f} | "
            f"{str(b3.get('plate_count', '?')) + 'p':6s} | {'PASS' if m.get('qa_audit', {}).get('passed') else 'FAIL'}"
        )
    print("=" * 92, flush=True)


if __name__ == "__main__":
    main()
