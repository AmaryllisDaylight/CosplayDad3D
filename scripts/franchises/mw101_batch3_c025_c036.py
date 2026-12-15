#!/usr/bin/env python3
"""
MW_101 Honkai: Star Rail — Batch 3 (C025–C036, 12 Iconic High-Demand Characters)
===============================================================================
Wave 4 Worker 4D museum-grade zero-Tripo procedural cosplay accessory kits
for `@CosplayDad3D` (`manifold3d` + `build123d` + `scipy` + `numpy`).

Strict Zero-Collision Boundaries:
  - Builds ONLY `C025`–`C036` inside `MW_101_Honkai_Star_Rail_Accessories`.
  - Never touches `C001`–`C024`, `MW_100`, or any `MW_XXAL_*` folder.
  - Zero `refine_to_length()` flat-face subdivision padding on flat heroes;
    every Hero achieves `>= 2,000` genuine tris + `uniq_normals >= 600` (or
    `t/f <= 10.0`) via real C^2 spline ribbons, sculpted bevels, flutes,
    domed beads, faceted gems, revolved barrels, and 2-axis ergonomic curvature.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
import math
import re
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

import build123d as bd
import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_halo_and_laurel_primitives import (
    _beveled_bar_2d,
    _beveled_frame_from_poly,
    _beveled_polygon_prism,
    _ensure_ccw,
    _faceted_radial_spike,
    _ground_manifold,
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
    build_laurel_leaf_blade,
)
from cosplay_ref_puller import (
    MIN_IMAGE_BYTES,
    MIN_IMAGE_DIM,
    WIKI_HEADERS,
    CharacterRefQuery,
    fetch_wiki_canonical_images,
    pull_series_references,
)
from cosplay_series_engine import (
    STAGE_DIRS,
    assert_writable_series_path,
    atomic_write_text,
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_config,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _gear_polygon,
    _hex_bolt_boss,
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
    mirror_loop_L_to_R,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)


# ---------------------------------------------------------------------------
# 0. Shared Local Sculpting Helpers (High-Res Jewelry / Armor / Botanical)
# ---------------------------------------------------------------------------
def _regular_poly(
    n: int, rx: float, ry: float | None = None, phase_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0
) -> np.ndarray:
    ry_v = rx if ry is None else float(ry)
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.radians(phase_deg)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry_v * np.sin(ang)]))


def _ribbon_from_centerline(
    pts_xy: list[tuple[float, float]] | np.ndarray,
    half_widths: list[float] | np.ndarray | float,
    profile_fn,
    n_s: int = 72,
    n_u: int = 24,
    z_base: float = -1.2,
    min_tip_w_mm: float = 0.9,
    name: str = "b3_ribbon",
) -> mf.Manifold:
    """Build a C^2 sculpted ribbon directly from a centerline + per-station half-widths."""
    P = np.asarray(pts_xy, dtype=np.float64)
    N = len(P)
    hw = np.full(N, float(half_widths)) if np.ndim(half_widths) == 0 else np.asarray(half_widths, dtype=np.float64)
    L_pts = np.zeros_like(P)
    R_pts = np.zeros_like(P)
    for i in range(N):
        t = (P[1] - P[0]) if i == 0 else ((P[-1] - P[-2]) if i == N - 1 else (P[i + 1] - P[i - 1]))
        ln = max(float(np.hypot(t[0], t[1])), 1e-9)
        nx, ny = -t[1] / ln, t[0] / ln
        L_pts[i] = [P[i, 0] + hw[i] * nx, P[i, 1] + hw[i] * ny]
        R_pts[i] = [P[i, 0] - hw[i] * nx, P[i, 1] - hw[i] * ny]
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_pts, R_pts, profile_fn,
            n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=min_tip_w_mm, name=name,
        )
    )


def _sculpted_petal(
    length: float,
    width: float,
    z_foot: float = 1.6,
    z_peak: float = 6.2,
    cup_dip: float = 0.14,
    notch_tip: bool = False,
    n_s: int = 44,
    n_u: int = 22,
) -> mf.Manifold:
    """Sculpted lotus / sakura / rose petal pointing along +Y from Y=0 to Y=length."""
    s_c = np.array([0.0, 0.16, 0.38, 0.62, 0.84, 0.96, 1.0])
    wf = (
        np.array([0.24, 0.72, 1.00, 0.96, 0.70, 0.36, 0.16])
        if notch_tip
        else np.array([0.22, 0.72, 1.00, 0.88, 0.56, 0.24, 0.08])
    )
    hw = 0.5 * width
    L_p = np.column_stack([-hw * wf, s_c * length])
    R_p = np.column_stack([hw * wf, s_c * length])

    def _prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        env = (0.78 + 0.22 * math.sin(min(s * 1.1, 1.0) * math.pi * 0.88)) * (1.0 - 0.22 * (s ** 1.7))
        d = np.abs(2.0 * u - 1.0)
        arch = np.power(np.maximum(0.0, 1.0 - d * d), 0.62)
        rim = 0.28 * np.exp(-np.power((d - 0.82) / 0.14, 2.0))
        bowl = -cup_dip * np.exp(-np.power(d / 0.44, 2.0)) * math.sin(s * math.pi)
        keel = (0.34 if cup_dip <= 0.02 else 0.12) * np.exp(-np.power(d / 0.25, 1.8))
        h = np.clip(0.54 * arch + keel + rim + bowl, 0.0, 1.15)
        return z_foot + (z_peak - z_foot) * env * h

    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_p, R_p, _prof, n_s=n_s, n_u=n_u, z_base=-1.0, min_tip_w_mm=1.0, name="petal")
    )


def _wrap_with_clean_bridges(
    m_flat: mf.Manifold,
    r_horiz: float,
    r_vert: float | None,
    bridge_specs: list[tuple[float, float, float, float, float, str]],
    max_edge_mm: float = 1.8,
    base_embed: float = 1.4,
) -> mf.Manifold:
    """Attach sleek zero-breakthrough underside bridges and wrap via MW_99 orthonormal parallel frame."""
    brs = [
        _make_clean_underside_bridge(cx, cy, tw, th, ln, ax, base_embed=base_embed)
        for (cx, cy, tw, th, ln, ax) in bridge_specs
    ]
    combined = union_all([m_flat] + brs)
    return apply_mw99_dome_wrap(combined, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


def _sculpted_cloud_curl(
    cx: float, cy: float, scale: float = 1.0, flip_x: bool = False, z_foot: float = 2.0, z_peak: float = 6.8
) -> mf.Manifold:
    """Classic Xianzhou auspicious ruyi cloud-scroll spiral using a C^2 ribbon + domed spiral eye."""
    pts = [
        (0.0, 0.0), (8.5, 2.5), (15.5, 9.0), (14.0, 17.0), (6.5, 19.5), (1.0, 15.0), (4.5, 10.2),
    ]
    hws = [3.0, 3.3, 3.2, 2.8, 2.5, 2.2, 1.9]
    arr = np.asarray(pts, dtype=np.float64) * scale
    if flip_x:
        arr[:, 0] = -arr[:, 0]
    arr[:, 0] += cx
    arr[:, 1] += cy
    rib = _ribbon_from_centerline(
        arr, [w * scale for w in hws],
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.3, z_floor=z_peak - 1.5),
        n_s=48, n_u=18, name="cloud_curl",
    )
    eye_x = cx + (-5.8 if flip_x else 5.8) * scale
    eye_y = cy + 12.2 * scale
    bead = make_domed_bead_mm(eye_x, eye_y, 2.6 * scale, 2.6 * scale, z_base=0.0, z_foot=z_foot + 1.0, z_peak=z_peak + 0.8, n_ang=20, n_rad=7)
    return rib + bead


def _beveled_ring_ribbon(
    rx_in: float, ry_in: float, rx_out: float, ry_out: float,
    z_foot: float = 2.0, z_rim: float = 6.8, z_floor: float = 5.0, n_seg: int = 72,
    cx: float = 0.0, cy: float = 0.0, name: str = "ring_rib",
) -> mf.Manifold:
    """Seamless high-res closed fluted oval/circular ring ribbon."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    inner = np.column_stack([cx + rx_in * ca, cy + ry_in * sa])
    outer = np.column_stack([cx + rx_out * ca, cy + ry_out * sa])
    return clip_flat_back_mm(
        build_closed_ring_ribbon_mm(
            inner, outer,
            prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_rim, z_rim_out=z_rim + 0.25, z_floor=z_floor),
            n_u=24, z_base=-1.0, name=name,
        )
    )


def _crescent_ribbon(
    cx: float, cy: float, r_mid: float, span_deg: float, rot_deg: float,
    hw_max: float, z_foot: float = 2.0, z_peak_base: float = 5.6, z_peak_add: float = 2.6,
    n_s: int = 64, n_u: int = 24, name: str = "crescent",
) -> mf.Manifold:
    """Sculpted faceted C^2 crescent moon opening along rot_deg + 90 deg."""
    ang = np.linspace(math.radians(-span_deg), math.radians(span_deg), 15)
    pts, hws = [], []
    base_rad = math.radians(rot_deg)
    for a in ang:
        s = abs(a) / math.radians(span_deg)
        th = base_rad + a
        pts.append((cx + r_mid * math.cos(th), cy + r_mid * math.sin(th)))
        hws.append(hw_max * (1.0 - 0.78 * (s ** 1.45)) + 0.95)
    return _ribbon_from_centerline(
        pts, hws,
        prof_baroque_keel(z_foot=z_foot, z_peak_fn=lambda s: z_peak_base + z_peak_add * math.sin(s * math.pi), sharpness=0.68),
        n_s=n_s, n_u=n_u, min_tip_w_mm=1.2, name=name,
    )


# ---------------------------------------------------------------------------
# 1. Canonical Reference Queries (C025–C036)
# ---------------------------------------------------------------------------
REF_QUERIES: list[CharacterRefQuery] = [
    CharacterRefQuery(
        code="C025",
        slug="Jing_Yuan",
        name="Jing Yuan (Xianzhou Luofu General)",
        search_terms=["jing yuan", "jingyuan"],
        allow_keywords=["shoes"],
        extra_deny=[
            "little cat", "casual", "doujin", "antiquity", "magpie", "blade",
            "cosplay shoes", "wig", "hairband",
        ],
        wiki_titles=[
            "File:Character Jing Yuan Splash Art.png",
            "File:Character Jing Yuan Game.png",
            "Jing Yuan",
        ],
    ),
    CharacterRefQuery(
        code="C026",
        slug="Jingliu",
        name="Jingliu (Xianzhou Sword Champion)",
        search_terms=["jingliu", "jing liu"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Jingliu Splash Art.png",
            "File:Character Jingliu Game.png",
            "File:Character Jingliu Introduction.png",
            "Jingliu",
        ],
    ),
    CharacterRefQuery(
        code="C027",
        slug="Silver_Wolf",
        name="Silver Wolf (Stellaron Hunters)",
        search_terms=["silver wolf"],
        extra_deny=[
            "planarcadia", "lv.999", "lv", "sp", "little cat", "kitty",
            "dormitory", "girls", "school", "uniform", "series",
            "prop", "headpiece", "shoes", "wig", "doujin",
        ],
        wiki_titles=[
            "File:Character Silver Wolf Splash Art.png",
            "File:Character Silver Wolf Game.png",
            "Silver Wolf",
        ],
    ),
    CharacterRefQuery(
        code="C028",
        slug="Topaz",
        name="Topaz (IPC — Ten Stonehearts)",
        search_terms=["topaz"],
        extra_deny=["genshin", "shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Topaz and Numby Splash Art.png",
            "File:Character Topaz and Numby Game.png",
            "Topaz and Numby",
        ],
    ),
    CharacterRefQuery(
        code="C029",
        slug="March_7th",
        name="March 7th (Imaginary Hunt & Preservation)",
        search_terms=["march 7th"],
        extra_deny=["evernight", "halloween", "shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character March 7th (The Hunt) Splash Art.png",
            "File:Character March 7th (Preservation) Splash Art.png",
            "March 7th (The Hunt)",
        ],
    ),
    CharacterRefQuery(
        code="C030",
        slug="Mydei",
        name="Mydei (Amphoreus — Kremnos Crown Prince)",
        search_terms=["mydei", "mydeimos"],
        extra_deny=[
            "childhood", "little cat", "kitty", "masquerade", "doujin",
            "halloween", "wig", "shoes", "tattoo",
        ],
        wiki_titles=[
            "File:Character Mydei Splash Art.png",
            "File:Character Mydei Game.png",
            "File:Character Mydei Introduction.png",
            "Mydei",
        ],
    ),
    CharacterRefQuery(
        code="C031",
        slug="Jiaoqiu",
        name="Jiaoqiu (Xianzhou Yaoqing Healer)",
        search_terms=["jiaoqiu", "jiao qiu"],
        extra_deny=["shoes", "wig", "doujin", "little cat"],
        wiki_titles=[
            "File:Character Jiaoqiu Splash Art.png",
            "File:Character Jiaoqiu Game.png",
            "Jiaoqiu",
        ],
    ),
    CharacterRefQuery(
        code="C032",
        slug="Yunli",
        name="Yunli (Xianzhou Zhuming)",
        search_terms=["yunli", "yun li"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Yunli Splash Art.png",
            "File:Character Yunli Game.png",
            "Yunli",
        ],
    ),
    CharacterRefQuery(
        code="C033",
        slug="Fu_Xuan",
        name="Fu Xuan (Divination Commission Master)",
        search_terms=["fu xuan", "fuxuan"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Fu Xuan Splash Art.png",
            "File:Character Fu Xuan Game.png",
            "File:Character Fu Xuan Introduction.png",
            "File:Character Reference Sheet Fu Xuan.jpg",
        ],
    ),
    CharacterRefQuery(
        code="C034",
        slug="Seele_And_Bronya",
        name="Seele & Bronya (Belobog)",
        search_terms=["seele_bronya_canonical_wiki"],
        extra_deny=["shoes", "wig", "weapon", "props", "doujin"],
        wiki_titles=[
            "File:Character Bronya Splash Art.png",
            "File:Character Seele Splash Art.png",
            "File:Character Reference Sheet Bronya.jpg",
            "File:Character Reference Sheet Seele.jpg",
            "File:Character Bronya Game.png",
            "File:Character Seele Game.png",
        ],
    ),
    CharacterRefQuery(
        code="C035",
        slug="Himeko_And_Welt_Yang",
        name="Himeko & Welt Yang (Astral Express)",
        search_terms=["himeko_welt_canonical_wiki"],
        extra_deny=["nova", "sp", "starward", "explorer", "graphia", "shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Himeko Splash Art.png",
            "File:Character Welt Splash Art.png",
            "File:Character Reference Sheet Himeko.jpg",
            "File:Character Reference Sheet Welt.jpg",
            "File:Character Himeko Game.png",
            "File:Character Welt Game.png",
        ],
    ),
    CharacterRefQuery(
        code="C036",
        slug="Lingsha_And_Fugue",
        name="Lingsha & Fugue (Xianzhou Alchemy & Tingyun SP)",
        search_terms=["lingsha_fugue_canonical_wiki"],
        extra_deny=["shoes", "wig", "doujin"],
        wiki_titles=[
            "File:Character Lingsha Splash Art.png",
            "File:Character Fugue Splash Art.png",
            "File:Character Lingsha Game.png",
            "File:Character Fugue Game.png",
            "File:Character Lingsha Introduction.png",
            "File:Character Fugue Introduction.png",
        ],
    ),
]


def _download_wiki_image_ram(url: str, timeout: int = 25) -> tuple[bytes, int, int, str] | None:
    try:
        req = urllib.request.Request(url, headers=WIKI_HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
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
            if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                bg = Image.new("RGB", im.size, (24, 28, 38))
                rgba = im.convert("RGBA")
                bg.paste(rgba, mask=rgba.split()[-1])
                bg.save(buf, format="JPEG", quality=92)
            else:
                im.convert("RGB").save(buf, format="JPEG", quality=92)
            out_bytes = buf.getvalue()
            if len(out_bytes) < MIN_IMAGE_BYTES:
                return None
            return (out_bytes, w, h, ".jpg")
    except Exception:
        return None


def pull_all_b3_references() -> Path:
    cfg = get_series_config("MW_101")
    series_root = get_series_root(cfg)
    assert_writable_series_path(series_root)

    proof_out = Path(tempfile.gettempdir()) / "mw101_b3_refs_proof.png"
    res = pull_series_references(
        "MW_101", REF_QUERIES, proof_out=None, max_imgs_per_char=6, append_missing_log=False
    )

    api_url = cfg.wiki_apis[0]
    for q in REF_QUERIES:
        if res.get(q.code, {}).get("status") == "FOUND":
            continue
        w_imgs = fetch_wiki_canonical_images(api_url, q.wiki_titles, max_images=6, allow_keywords=q.allow_keywords)
        verified_ram = []
        seen_sha = set()
        for fn, u in w_imgs:
            dl = _download_wiki_image_ram(u)
            if dl is None:
                continue
            data, w, h, ext = dl
            sha = hashlib.sha256(data).hexdigest()
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            idx = len(verified_ram) + 1
            slug_l = re.sub(r"[^a-z0-9]+", "_", q.slug.lower()).strip("_")
            kind = re.sub(r"[^a-z0-9_]+", "_", Path(fn).stem.lower())[:28] or "wiki"
            fname = f"{idx:02d}_{slug_l}_wiki_{kind}{ext}"
            verified_ram.append({
                "file": fname, "bytes": data, "source": "wiki", "kind": kind,
                "w": w, "h": h, "kb": round(len(data) / 1024.0, 1), "sha256": sha, "url": u,
            })
        if not verified_ram:
            continue
        char_dir = series_root / f"{q.code}_{q.slug}_Accessories"
        assert_writable_series_path(char_dir)
        for sd in STAGE_DIRS:
            (char_dir / sd).mkdir(parents=True, exist_ok=True)
        ref_dir = char_dir / "01_Reference_Photos"
        saved_meta = []
        for item in verified_ram:
            (ref_dir / item["file"]).write_bytes(item["bytes"])
            saved_meta.append({k: item[k] for k in ("file", "source", "kind", "w", "h", "kb", "sha256", "url")})
        meta_json = {
            "code": f"{cfg.series_code}-{q.code}",
            "series_code": cfg.series_code,
            "game": cfg.game_name,
            "character": q.name,
            "slug": q.slug,
            "allow_keywords": list(q.allow_keywords),
            "product_title": f"Official {cfg.game_name} Wiki Canonical References ({q.name})",
            "product_url": api_url,
            "selected_products": [],
            "fetched_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "images": saved_meta,
        }
        atomic_write_text(ref_dir / "reference_sources.json", json.dumps(meta_json, indent=2))
        res[q.code] = {"status": "FOUND", "code": q.code, "slug": q.slug, "name": q.name, "downloaded": len(saved_meta)}

    n_found = sum(1 for v in res.values() if v.get("status") == "FOUND")
    miss_log = series_root / "MISSING_REFERENCES_LOG.md"
    if n_found == len(REF_QUERIES) and miss_log.exists():
        miss_log.unlink()

    cols, rows = 4, 3
    tile_w, tile_h = 320, 340
    header_h = 44
    canvas = Image.new("RGB", (cols * tile_w, header_h + rows * tile_h), (18, 20, 26))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, header_h], fill=(28, 34, 48))
    draw.text((14, 14), f"MW_101 Honkai: Star Rail Batch 3 (C025-C036) Canonical References ({n_found}/12)", fill=(255, 224, 120))
    for idx, q in enumerate(REF_QUERIES):
        r, c = divmod(idx, cols)
        x0, y0 = c * tile_w, header_h + r * tile_h
        draw.rectangle([x0 + 4, y0 + 4, x0 + tile_w - 4, y0 + tile_h - 4], fill=(24, 28, 38), outline=(58, 66, 86), width=1)
        ref_dir = series_root / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos"
        imgs = sorted(p for p in ref_dir.iterdir() if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")) if ref_dir.exists() else []
        draw.text((x0 + 10, y0 + 10), f"{q.code} {q.slug.replace('_', ' ')} ({len(imgs)})"[:38], fill=(240, 244, 255))
        if len(imgs) >= 2 and q.code in ("C029", "C034", "C035", "C036"):
            for j, ip in enumerate(imgs[:2]):
                im = Image.open(ip).convert("RGB")
                im.thumbnail((148, 290), Image.Resampling.LANCZOS)
                canvas.paste(im, (x0 + 8 + j * 154 + (148 - im.width) // 2, y0 + 34 + (296 - im.height) // 2))
        elif imgs:
            im = Image.open(imgs[0]).convert("RGB")
            im.thumbnail((300, 296), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0 + 10 + (300 - im.width) // 2, y0 + 34 + (296 - im.height) // 2))
    canvas.save(proof_out)
    return proof_out


# ===========================================================================
# C025 — JING YUAN (Xianzhou Luofu General)
# ===========================================================================
def _c025_h01_lion_crest_pauldron() -> mf.Manifold:
    """Jing Yuan's curved Cloud-Knight General Lion-Crest right-shoulder pauldron."""
    # Layered 3-tier Xianzhou imperial lamellar shoulder carapace
    t1 = _beveled_poly(
        _subdivide_polygon(np.array([
            [-58.0, -48.0], [-28.0, -56.0], [0.0, -50.0], [28.0, -56.0], [58.0, -48.0],
            [62.0, -10.0], [56.0, 26.0], [34.0, 48.0], [0.0, 56.0], [-34.0, 48.0],
            [-56.0, 26.0], [-62.0, -10.0],
        ], dtype=np.float64), max_edge=4.0),
        z_thick=5.8, bevel=1.4, bot_bevel=0.3, name="jy_p_t1",
    )
    t2 = _beveled_poly(
        _subdivide_polygon(np.array([
            [-52.0, -24.0], [-24.0, -32.0], [0.0, -26.0], [24.0, -32.0], [52.0, -24.0],
            [56.0, 8.0], [44.0, 36.0], [0.0, 49.0], [-44.0, 36.0], [-56.0, 8.0],
        ], dtype=np.float64), max_edge=4.0),
        z_thick=7.4, bevel=1.5, bot_bevel=0.0, name="jy_p_t2",
    )
    # Fluted gold imperial rim ribbon sweeping around upper & side armor perimeter
    rim_r = _ribbon_from_centerline(
        [(0.0, 52.0), (28.0, 44.0), (50.0, 24.0), (56.0, -10.0), (50.0, -44.0)],
        [4.2, 4.4, 4.4, 4.2, 3.8],
        prof_concave_fluted_band(z_foot=4.4, z_rim_in=8.8, z_rim_out=9.2, z_floor=7.2),
        n_s=64, n_u=22, name="jy_p_rim",
    )
    # Cloud-scroll lower lamellar wing volutes
    cloud_r = _sculpted_cloud_curl(26.0, -42.0, scale=1.05, flip_x=False, z_foot=3.8, z_peak=8.6)
    # Bold sculpted Xianzhou Guardian Lion-Crest boss centered at (0, 8)!
    lion_cy = 8.0
    mane_rays = []
    for k in range(12):
        deg = k * 30.0
        rad = math.radians(deg)
        r_tip = 34.0 if (k % 2 == 0) else 29.0
        mane_rays.append(
            _faceted_radial_spike(13.0, r_tip, deg, base_half_w=5.6, z_thick=9.2, z_peak=11.4, z_base=4.2)
            .translate([0.0, lion_cy, 0.0])
        )
    # Lion cranial dome, sculpted nose-bridge keel, roaring cheek plates & fierce recessed eyes
    cranium = make_domed_bead_mm(0.0, lion_cy + 2.0, 18.5, 19.5, z_base=4.5, z_foot=8.2, z_peak=14.6, n_ang=36, n_rad=12)
    snout = make_domed_bead_mm(0.0, lion_cy - 8.5, 11.5, 9.5, z_base=5.0, z_foot=8.6, z_peak=13.8, n_ang=32, n_rad=10)
    brow_r = _ribbon_from_centerline(
        [(3.0, lion_cy + 5.5), (10.0, lion_cy + 10.0), (17.5, lion_cy + 6.5)],
        [2.6, 3.2, 2.2],
        prof_baroque_keel(z_foot=8.5, z_peak_fn=14.8, sharpness=0.70),
        n_s=28, n_u=14, name="jy_lion_brow",
    )
    eye_r = make_faceted_diamond_gem_mm(7.8, lion_cy + 2.2, 4.2, 2.6, z_base=8.0, z_girdle=11.8, z_apex=13.8, rot_deg=18.0)
    nose_gem = make_faceted_diamond_gem_mm(0.0, lion_cy - 5.5, 4.6, 3.8, z_base=8.5, z_girdle=12.6, z_apex=15.4)
    forehead_gem = make_faceted_diamond_gem_mm(0.0, lion_cy + 13.0, 4.0, 5.8, z_base=8.0, z_girdle=11.6, z_apex=14.6)
    ear_r = _sculpted_petal(11.5, 8.2, z_foot=6.2, z_peak=12.0, cup_dip=0.22, n_s=24, n_u=14).rotate([0.0, 0.0, -34.0]).translate([12.0, lion_cy + 12.0, 0.0])
    # Perimeter domed bronze armor rivets
    rivets_r = union_all([
        make_domed_bead_mm(rx, ry, 2.4, 2.4, z_base=3.0, z_foot=6.0, z_peak=8.6, n_ang=18, n_rad=6)
        for (rx, ry) in [(44.0, 12.0), (46.0, -14.0), (40.0, -38.0), (14.0, -45.0)]
    ])

    flat = clip_flat_back_mm(
        t1 + t2 + mirror_x_union(rim_r + cloud_r + brow_r + eye_r + ear_r + rivets_r)
        + union_all(mane_rays) + cranium + snout + nose_gem + forehead_gem
    )
    bridges = [
        (0.0, 26.0, 22.0, 3.2, 11.0, "y"),
        (-36.0, -14.0, 20.0, 3.2, 11.0, "x"),
        (36.0, -14.0, 20.0, 3.2, 11.0, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=86.0, r_vert=128.0, bridge_specs=bridges, max_edge_mm=2.0)


def _c025_h02_jade_lion_belt_medallion() -> mf.Manifold:
    """Jing Yuan's ornate Xianzhou General octo-lobed jade-lion belt medallion."""
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r_w = 46.0 * (0.94 + 0.06 * np.cos(8.0 * ang))
    r_h = 31.5 * (0.94 + 0.06 * np.cos(8.0 * ang))
    base = _beveled_poly(_ensure_ccw(np.column_stack([r_w * np.cos(ang), r_h * np.sin(ang)])), z_thick=5.8, bevel=1.4, name="jy_belt_base")
    # Recessed dark-lacquer enamel bay
    bay = mf.Manifold.cylinder(2.2, 24.0, 25.0, circular_segments=48).scale([1.45, 0.92, 1.0]).translate([0.0, 0.0, 4.2])
    # Fluted oval border ring ribbon
    ring = _beveled_ring_ribbon(31.0, 21.0, 39.0, 27.0, z_foot=3.0, z_rim=7.8, z_floor=5.8, n_seg=72, name="jy_belt_ring")
    # Symmetrical Xianzhou cloud-scroll volutes flaring left & right
    scroll_r = _ribbon_from_centerline(
        [(14.0, 18.0), (30.0, 21.0), (44.0, 11.0), (45.0, -6.0), (33.0, -19.0), (16.0, -17.0)],
        [3.4, 4.0, 4.2, 4.0, 3.6, 3.0],
        prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=8.8),
        n_s=64, n_u=22, name="jy_belt_scr",
    )
    # Central deep V-groove emerald-jade diamond bezel + lion-mane radial rays
    mane = make_radial_star_mm(0.0, 0.0, 8, 22.0, 16.5, 11.0, z_base=3.0, z_skirt=5.2, z_valley=7.0, z_apex=9.2, phase_deg=22.5)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 16.5, 10.2, 11.8, 6.2, 7.2, z_base=3.0, z_skirt=5.4, z_ridge=9.6, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 7.0, z_base=4.5, z_girdle=7.8, z_apex=11.8)
    beads_r = union_all([
        make_domed_bead_mm(bx, by, 2.5, 2.5, z_base=3.0, z_foot=6.2, z_peak=8.8, n_ang=20, n_rad=7)
        for (bx, by) in [(24.0, 0.0), (35.5, 11.5), (35.5, -11.5)]
    ])
    # Three bottom tassel eyelets (embedded >= 3 mm into lower octo-lobed border)
    eyelets = union_all([
        make_jump_ring_eyelet(ex, -30.5 if ex == 0.0 else -26.2, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
        for ex in (-20.0, 0.0, 20.0)
    ])

    solid = clip_flat_back_mm((base - bay) + ring + mirror_x_union(scroll_r + beads_r) + mane + bez + gem + eyelets)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x",
        magnets_xy=[(-22.0, 0.0, 8.2), (22.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 15.0), (0.0, -15.0)],
    )
    return _ground_manifold(solid)


def _c025_h03_bronze_lamellar_bracer() -> mf.Manifold:
    """Jing Yuan's curved bronze lamellar forearm bracer with cloud cuff crests."""
    # Tapered anatomical forearm armor plate (wrist at -Y, elbow at +Y)
    shell_pts = _subdivide_polygon(np.array([
        [-38.0, -56.0], [0.0, -61.0], [38.0, -56.0],
        [44.0, -18.0], [48.0, 28.0], [34.0, 56.0], [0.0, 62.0],
        [-34.0, 56.0], [-48.0, 28.0], [-44.0, -18.0],
    ], dtype=np.float64), max_edge=4.0)
    shell = _beveled_poly(shell_pts, z_thick=5.4, bevel=1.3, bot_bevel=0.3, name="jy_br_shell")
    # 4 overlapping stepped bronze lamellar bands with recessed shadow grooves
    lames = []
    for i, yc in enumerate((-38.0, -14.0, 10.0, 34.0)):
        hw = 37.0 + i * 2.5
        l_pts = np.array([
            [-hw, yc - 9.5], [0.0, yc - 13.0], [hw, yc - 9.5],
            [hw + 1.5, yc + 8.5], [0.0, yc + 5.5], [-hw - 1.5, yc + 8.5],
        ], dtype=np.float64)
        lames.append(_beveled_poly(l_pts, z_thick=7.2, bevel=1.1, z_base=2.6, bot_bevel=0.0, name=f"jy_lame_{i}"))
    # Central C^2 fluted dorsal bronze spine keel + top/bottom cloud cuff crests
    spine_L = [(0.0, 58.0), (-6.8, 22.0), (-6.2, -22.0), (0.0, -57.0)]
    spine = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            spine_L, [(-x, y) for x, y in spine_L],
            prof_concave_fluted_band(z_foot=4.5, z_rim_in=9.6, z_rim_out=9.6, z_floor=7.4),
            n_s=64, n_u=22, z_base=2.0, min_tip_w_mm=1.6, name="jy_br_spine",
        )
    )
    cuff_top_r = _sculpted_cloud_curl(12.0, 36.0, scale=0.88, flip_x=False, z_foot=4.2, z_peak=9.2)
    cuff_bot_r = _sculpted_cloud_curl(12.0, -52.0, scale=0.82, flip_x=False, z_foot=4.2, z_peak=8.8)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 5.4, 9.2, z_base=6.0, z_girdle=9.6, z_apex=12.4)
    rivets_r = union_all([
        make_domed_bead_mm(33.0 + i * 1.6, yc, 2.2, 2.2, z_base=4.0, z_foot=7.0, z_peak=9.2, n_ang=16, n_rad=6)
        for i, yc in enumerate((-38.0, -14.0, 10.0, 34.0))
    ])

    flat = clip_flat_back_mm(shell + union_all(lames) + spine + mirror_x_union(cuff_top_r + cuff_bot_r + rivets_r) + gem)
    bridges = [
        (0.0, 32.0, 20.0, 3.2, 11.0, "y"),
        (0.0, -32.0, 20.0, 3.2, 11.0, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=54.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c025_p01_cloud_cloak_clasp() -> mf.Manifold:
    """Jing Yuan's swept Xianzhou cloud-scroll cloak clasp with faceted amber gem."""
    c_r = _sculpted_cloud_curl(4.0, -8.0, scale=0.95, flip_x=False, z_foot=2.0, z_peak=6.6)
    pad = _beveled_poly(_regular_poly(8, 16.0, 13.0, phase_deg=22.5), z_thick=5.4, bevel=1.2, name="jy_cl_pad")
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 5.2, 6.8, z_base=3.0, z_girdle=5.8, z_apex=8.4)
    solid = clip_flat_back_mm(pad + mirror_x_union(c_r) + gem)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=2.0)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 9.5, bar_width=3.2, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c025_p02_jade_tassel_drop() -> mf.Manifold:
    """Jing Yuan's carved octagonal Xianzhou jade lantern tassel drop finial."""
    oct_b = _beveled_poly(_regular_poly(8, 11.5, 15.0, phase_deg=22.5), z_thick=5.4, bevel=1.3, name="jy_tas_b")
    cap = _beveled_poly(np.array([[-9.0, 10.5], [9.0, 10.5], [6.5, 16.5], [-6.5, 16.5]], dtype=np.float64), z_thick=6.2, bevel=1.0, name="jy_tas_cap")
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 5.0, 7.2, z_base=3.0, z_girdle=5.8, z_apex=8.2)
    e_top = make_jump_ring_eyelet(0.0, 19.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=32)
    e_bot = make_jump_ring_eyelet(0.0, -17.5, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=28)
    solid = clip_flat_back_mm(oct_b + cap + gem + e_top + e_bot)
    solid = apply_magnet_pocket(solid, 0.0, -1.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c025_p03_boot_guard_plate() -> mf.Manifold:
    """Jing Yuan's curved Cloud-Knight pointed boot cuff guard plate."""
    pts = _subdivide_polygon(np.array([
        [-28.0, -20.0], [0.0, -25.0], [28.0, -20.0],
        [30.0, 6.0], [16.0, 22.0], [0.0, 30.0], [-16.0, 22.0], [-30.0, 6.0],
    ], dtype=np.float64), max_edge=3.5)
    base = _beveled_poly(pts, z_thick=5.2, bevel=1.3, name="jy_boot_b")
    keel_L = [(0.0, 27.0), (-5.2, 2.0), (0.0, -22.0)]
    keel = clip_flat_back_mm(build_sculpted_ribbon_mm(keel_L, [(-x, y) for x, y in keel_L], prof_baroque_keel(z_foot=3.8, z_peak_fn=8.4, sharpness=0.68), n_s=40, n_u=18, z_base=2.0, name="jy_boot_k"))
    wing_r = _sculpted_cloud_curl(7.0, -13.0, scale=0.68, flip_x=False, z_foot=3.2, z_peak=7.4)
    flat = clip_flat_back_mm(base + keel + mirror_x_union(wing_r))
    bridges = [(-14.0, 0.0, 14.0, 2.8, 9.5, "x"), (14.0, 0.0, 14.0, 2.8, 9.5, "x")]
    return _wrap_with_clean_bridges(flat, r_horiz=62.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.0)


def build_c025_spec() -> dict:
    return {
        "code": "C025",
        "slug": "Jing_Yuan",
        "name": "Jing Yuan (Xianzhou Luofu General)",
        "palette": ["#D8AE48", "#2B2D36"],
        "notes": "Canonical Cloud-Knight General kit with curved Lion-Crest right-shoulder pauldron, octo-lobed jade-lion belt medallion, curved bronze lamellar forearm bracer, cloud-scroll cloak clasps, carved jade tassel drops & curved boot guard plates.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Cloud_Knight_Lion_Crest_Pauldron_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Right Shoulder Pauldron", "mount": "3x Hidden 20-22mm underside harness strap bridges", "plate_group": "main",
             "builder": _c025_h01_lion_crest_pauldron},
            {"id": "H02", "slug": "Xianzhou_General_Jade_Lion_Belt_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Front Waist Belt", "mount": "30mm brooch pin bay + 2x Ø8x2mm magnets + 2x stitch tunnels + 3x tassel eyelets", "plate_group": "main",
             "builder": _c025_h02_jade_lion_belt_medallion},
            {"id": "H03", "slug": "Bronze_Lamellar_Forearm_Bracer_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Forearm Guard Bracer", "mount": "2x Hidden 20mm underside forearm strap bridges", "plate_group": "main",
             "builder": _c025_h03_bronze_lamellar_bracer},
            {"id": "P01", "slug": "Cloud_Scroll_Cloak_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Cape Shoulder Fasteners (L/R)", "mount": "Flush Ø8x2mm rear magnet pocket + stitch tunnel", "plate_group": "main",
             "builder": _c025_p01_cloud_cloak_clasp},
            {"id": "P02", "slug": "Jade_Tassel_Drop_Finial", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist & Cloak Tassels", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c025_p02_jade_tassel_drop},
            {"id": "P03", "slug": "Cloud_Knight_Boot_Guard_Plate_Curved", "qty": 2, "hero": False, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Boot Cuff Guards (L/R)", "mount": "2x Hidden 14mm underside elastic strap bridges", "plate_group": "accent",
             "builder": _c025_p03_boot_guard_plate},
        ],
    }


# ===========================================================================
# C026 — JINGLIU (Xianzhou Sword Champion)
# ===========================================================================
def _c026_h01_lunar_blindfold_crest() -> mf.Manifold:
    """Jingliu's mannequin-fitted Lunar-Crescent Blindfold Forehead Crest & Curved Eye-Band Trim."""
    # Sculpted wide blindfold cloth-armor band curving gracefully across brow & temples (X = -76..+76)
    xs = np.linspace(-76.0, 76.0, 17)
    y_mid = 4.5 * np.cos(0.5 * math.pi * xs / 76.0) - 2.0 * np.cos(math.pi * xs / 38.0)
    hw_b = 13.5 - 3.0 * np.abs(xs / 76.0) + 3.2 * np.exp(-np.power(xs / 22.0, 2.0))
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, y_mid - hw_b]),
            np.column_stack([xs, y_mid + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=6.0, z_floor=4.0),
            n_s=104, n_u=28, z_base=-1.0, name="jl_bf_band",
        )
    )
    # Sweeping secondary scalloped frost-filigree scroll wings framing upper brow & lower blindfold hem
    scroll_up_r = _ribbon_from_centerline(
        [(14.0, 14.0), (34.0, 20.0), (54.0, 15.0), (70.0, 7.0)],
        [3.4, 3.8, 3.2, 2.2],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.0),
        n_s=52, n_u=18, name="jl_bf_up",
    )
    scroll_lo_r = _ribbon_from_centerline(
        [(16.0, -10.5), (34.0, -17.5), (52.0, -14.5), (66.0, -8.5)],
        [3.0, 3.6, 3.0, 2.0],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=6.6, sharpness=0.65),
        n_s=48, n_u=18, name="jl_bf_lo",
    )
    # Central towering faceted Lunar Crescent Moon + icy 4-point star + teardrop forehead gem!
    crescent = _crescent_ribbon(0.0, 18.5, r_mid=16.5, span_deg=118.0, rot_deg=-90.0, hw_max=4.6, z_foot=2.2, z_peak_base=5.8, z_peak_add=2.8, n_s=64, n_u=22, name="jl_bf_cresc")
    star = make_orthogonal_4pt_star_mm(0.0, 20.0, 8.6, 14.0, 11.5, 3.0, 3.0, z_base=0.0, z_skirt=2.6, z_valley=5.8, z_apex=9.6)
    bez = make_beveled_diamond_bezel_mm(0.0, 1.5, 10.2, 13.0, 7.2, 9.2, 4.0, 5.2, z_base=0.0, z_skirt=2.8, z_ridge=8.0, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 1.5, 3.9, 5.1, z_base=3.2, z_girdle=6.2, z_apex=9.8)
    # Graduated frost-pearl droplets along the blindfold curve
    pearls_r = union_all([
        make_domed_bead_mm(px, py, r_p, r_p, z_base=0.0, z_foot=3.6, z_peak=7.2, n_ang=20, n_rad=7)
        for (px, py, r_p) in [(22.0, 3.0, 2.8), (38.0, 4.5, 2.6), (54.0, 1.5, 2.4), (34.0, -13.0, 2.2)]
    ])

    flat = clip_flat_back_mm(band + mirror_x_union(scroll_up_r + scroll_lo_r + pearls_r) + crescent + star + bez + gem)
    bridges = [
        (0.0, 2.0, 12.0, 2.8, 9.5, "y"),
        (-62.0, 0.0, 14.0, 3.0, 10.0, "y"),
        (62.0, 0.0, 14.0, 3.0, 10.0, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=78.5, r_vert=128.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c026_h02_icy_crescent_chest_brooch() -> mf.Manifold:
    """Jingliu's icy crescent-blade chest brooch with faceted frost crystal & icicle drop."""
    # Twin sweeping vertical ice-crescent sword wings flanking central sternum blade
    wing_r = _ribbon_from_centerline(
        [(6.0, 32.0), (24.0, 26.0), (38.0, 6.0), (34.0, -16.0), (16.0, -28.0)],
        [3.2, 4.4, 5.2, 4.2, 2.4],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.2),
        n_s=64, n_u=24, name="jl_ch_wing",
    )
    inner_r = _ribbon_from_centerline(
        [(8.0, 18.0), (21.0, 12.0), (24.0, -6.0), (12.0, -18.0)],
        [2.6, 3.2, 3.0, 2.2],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.4, z_floor=5.4),
        n_s=48, n_u=20, name="jl_ch_in",
    )
    # Backing frost shield plaque (solid Z=0 mount area)
    pad = _beveled_poly(_regular_poly(8, 22.0, 28.0, phase_deg=22.5), z_thick=5.8, bevel=1.3, name="jl_ch_pad")
    # Vertical sculpted ice-sword blade & deep V-groove frost-diamond centerpiece
    blade_L = [(0.0, 36.0), (-6.2, 10.0), (-5.2, -14.0), (0.0, -34.0)]
    blade = clip_flat_back_mm(build_sculpted_ribbon_mm(blade_L, [(-x, y) for x, y in blade_L], prof_baroque_keel(z_foot=3.2, z_peak_fn=9.6, sharpness=0.76), n_s=52, n_u=20, z_base=0.0, name="jl_ch_blade"))
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 13.5, 19.5, 9.6, 14.0, 5.8, 8.4, z_base=2.0, z_skirt=4.8, z_ridge=9.8, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.6, 8.2, z_base=4.2, z_girdle=7.8, z_apex=12.0)
    beads_r = union_all([
        make_domed_bead_mm(bx, by, 2.6, 2.6, z_base=2.0, z_foot=5.4, z_peak=8.2, n_ang=20, n_rad=7)
        for (bx, by) in [(24.0, 25.5), (37.5, 5.5), (33.0, -15.5)]
    ])
    ties_r = _beveled_bar_2d((16.0, 6.0), (37.5, 6.0), width=4.6, z_thick=5.2, bevel=0.7) + _beveled_bar_2d((14.0, -15.0), (33.5, -15.5), width=4.4, z_thick=5.0, bevel=0.7)
    eye_b = make_jump_ring_eyelet(0.0, -34.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)

    solid = clip_flat_back_mm(pad + mirror_x_union(wing_r + inner_r + beads_r + ties_r) + blade + bez + gem + eye_b)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 2.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 2.0, 8.2)],
        stitches_xy=[(0.0, 18.0), (0.0, -14.0)],
    )
    return _ground_manifold(solid)


def _c026_h03_frost_lotus_hairpin() -> mf.Manifold:
    """Jingliu's curved frost-lotus hairpin crest with twin ice-crescent horns."""
    # Arched fluted spine + 5 overlapping C^2 frost-lotus petals
    spine = _ribbon_from_centerline(
        [(-50.0, -8.0), (-26.0, 4.0), (0.0, 8.0), (26.0, 4.0), (50.0, -8.0)],
        [3.4, 4.6, 5.4, 4.6, 3.4],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.2),
        n_s=72, n_u=22, name="jl_hp_spine",
    )
    petals = []
    for deg, L, W, zp in [(0.0, 32.0, 14.5, 8.4), (-34.0, 29.0, 13.0, 7.6), (34.0, 29.0, 13.0, 7.6), (-68.0, 26.0, 11.5, 6.8), (68.0, 26.0, 11.5, 6.8)]:
        petals.append(_sculpted_petal(L, W, z_foot=2.0, z_peak=zp, cup_dip=0.16, n_s=36, n_u=20).rotate([0.0, 0.0, deg]).translate([0.0, 4.0, 0.0]))
    # Sweeping twin ice-crescent horns framing the lotus
    horn_r = _ribbon_from_centerline(
        [(10.0, 2.0), (30.0, 0.0), (46.0, 12.0), (40.0, 28.0)],
        [3.4, 4.0, 3.4, 1.8],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.72),
        n_s=48, n_u=18, name="jl_hp_horn",
    )
    gem = make_faceted_diamond_gem_mm(0.0, 10.0, 6.4, 9.2, z_base=3.0, z_girdle=7.0, z_apex=10.6)
    dew_r = union_all([
        make_domed_bead_mm(dx, dy, 2.4, 2.4, z_base=1.5, z_foot=4.8, z_peak=7.6, n_ang=18, n_rad=6)
        for (dx, dy) in [(16.0, 16.0), (32.0, 8.0), (42.0, 18.0)]
    ])
    flat = clip_flat_back_mm(spine + union_all(petals) + mirror_x_union(horn_r + dew_r) + gem)
    bridges = [(-26.0, 3.0, 10.4, 2.6, 8.8, "y"), (26.0, 3.0, 10.4, 2.6, 8.8, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=82.0, r_vert=135.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c026_p01_lunar_belt_charm() -> mf.Manifold:
    """Jingliu's miniature crescent-and-star lunar belt drop charm."""
    cresc = _crescent_ribbon(0.0, 0.0, r_mid=13.5, span_deg=124.0, rot_deg=-90.0, hw_max=4.0, z_foot=1.8, z_peak_base=4.8, z_peak_add=2.0, n_s=48, n_u=18, name="jl_p1_cr")
    star = make_orthogonal_4pt_star_mm(0.0, 2.0, 7.6, 10.2, 8.5, 2.5, 2.5, z_base=0.0, z_skirt=2.2, z_valley=4.6, z_apex=7.4)
    tie = _beveled_bar_2d((0.0, -13.5), (0.0, 2.0), width=4.6, z_thick=4.6, bevel=0.7)
    eye = make_jump_ring_eyelet(0.0, 13.8, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=32)
    pad = mf.Manifold.cylinder(4.6, 7.5, 7.0, circular_segments=28).translate([0.0, -6.5, 0.0])
    solid = clip_flat_back_mm(cresc + star + tie + eye + pad)
    solid = apply_magnet_pocket(solid, 0.0, -6.5, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c026_p02_sleeve_ribbon_finial() -> mf.Manifold:
    """Jingliu's tapered frost-icicle sleeve ribbon drop weight."""
    ic_L = [(0.0, 18.0), (-7.8, 4.0), (-5.2, -10.0), (0.0, -24.0)]
    body = clip_flat_back_mm(build_sculpted_ribbon_mm(ic_L, [(-x, y) for x, y in ic_L], prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.76), n_s=44, n_u=18, z_base=-0.5, name="jl_p2_ic"))
    gem = make_faceted_diamond_gem_mm(0.0, 3.0, 3.6, 5.2, z_base=3.0, z_girdle=5.8, z_apex=8.2)
    eye = make_jump_ring_eyelet(0.0, 20.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=32)
    solid = clip_flat_back_mm(body + gem + eye)
    solid = apply_magnet_pocket(solid, 0.0, 1.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c026_p03_frost_crystal_stud() -> mf.Manifold:
    """Jingliu's 6-point faceted frost-rosette armor stud with flush stitch tunnel."""
    base = _beveled_poly(_regular_poly(6, 14.5, phase_deg=30.0), z_thick=4.8, bevel=1.1, name="jl_p3_b")
    star = make_radial_star_mm(0.0, 0.0, 6, 13.5, 11.2, 5.6, z_base=2.0, z_skirt=4.0, z_valley=5.4, z_apex=7.8)
    bead = make_domed_bead_mm(0.0, 0.0, 3.8, 3.8, z_base=3.0, z_foot=5.8, z_peak=8.4, n_ang=22, n_rad=7)
    solid = clip_flat_back_mm(base + star + bead)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c026_h04_lunar_waist_sash_clasp() -> mf.Manifold:
    """Jingliu's curved Xianzhou lunar-ribbon & frost-blade waist sash plaque."""
    arch = _ribbon_from_centerline(
        [(-56.0, -8.0), (-28.0, 6.0), (0.0, 10.0), (28.0, 6.0), (56.0, -8.0)],
        [6.8, 10.2, 12.2, 10.2, 6.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=84, n_u=24, name="jl_w_arch",
    )
    blade_r = _ribbon_from_centerline(
        [(14.0, -6.0), (32.0, -18.0), (52.0, -24.0)],
        [4.0, 4.8, 2.2],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8),
        n_s=48, n_u=18, name="jl_w_bl",
    )
    cresc = _crescent_ribbon(0.0, 8.0, r_mid=18.5, span_deg=118.0, rot_deg=-90.0, hw_max=4.4, z_foot=2.8, z_peak_base=6.6, z_peak_add=2.6, n_s=60, n_u=20, name="jl_w_cr")
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 12.5, 16.5, 8.8, 11.8, 5.0, 6.8, z_base=2.5, z_skirt=5.4, z_ridge=9.6, z_groove=6.4)
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 4.8, 6.6, z_base=4.5, z_girdle=7.8, z_apex=11.4)
    flat = clip_flat_back_mm(arch + mirror_x_union(blade_r) + cresc + bez + gem)
    bridges = [(-30.0, 4.0, 16.0, 3.0, 10.0, "y"), (30.0, 4.0, 16.0, 3.0, 10.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=104.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c026_h05_frost_armor_forearm_cuff() -> mf.Manifold:
    """Jingliu's curved Xianzhou Sword-Champion frost-armor sleeve forearm cuff."""
    shell_pts = _subdivide_polygon(np.array([
        [-38.0, -42.0], [0.0, -48.0], [38.0, -42.0],
        [44.0, 0.0], [38.0, 44.0], [0.0, 52.0], [-38.0, 44.0], [-44.0, 0.0],
    ], dtype=np.float64), max_edge=3.8)
    shell = _beveled_poly(shell_pts, z_thick=5.4, bevel=1.3, bot_bevel=0.3, name="jl_cf_sh")
    sp_L = [(0.0, 48.0), (-7.2, 16.0), (-6.4, -18.0), (0.0, -44.0)]
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(sp_L, [(-x, y) for x, y in sp_L], prof_baroque_keel(z_foot=4.0, z_peak_fn=10.0, sharpness=0.74), n_s=56, n_u=20, z_base=2.0, name="jl_cf_sp"))
    cresc = _crescent_ribbon(0.0, 6.0, r_mid=18.5, span_deg=118.0, rot_deg=-90.0, hw_max=3.8, z_foot=3.8, z_peak_base=7.6, z_peak_add=2.4, n_s=52, n_u=18, name="jl_cf_cr")
    wing_r = _ribbon_from_centerline([(12.0, 30.0), (30.0, 18.0), (36.0, -8.0), (20.0, -32.0)], [3.2, 3.8, 3.4, 2.4], prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.4, z_peak_fn=8.4), n_s=52, n_u=18, name="jl_cf_w")
    gem = make_faceted_diamond_gem_mm(0.0, 8.0, 5.2, 8.4, z_base=5.5, z_girdle=9.2, z_apex=12.4)
    flat = clip_flat_back_mm(shell + spine + cresc + mirror_x_union(wing_r) + gem)
    bridges = [(0.0, 22.0, 16.0, 3.0, 10.0, "y"), (0.0, -22.0, 16.0, 3.0, 10.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=52.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c026_p04_moon_collar_pin() -> mf.Manifold:
    """Jingliu's beveled crescent-blade Xianzhou collar tip pin with pinch-clip slot."""
    sh = _beveled_poly(np.array([[0.0, 20.0], [-15.0, 4.0], [-12.0, -14.0], [0.0, -18.0], [12.0, -14.0], [15.0, 4.0]], dtype=np.float64), z_thick=5.4, bevel=1.2, name="jl_p4_sh")
    cresc = _crescent_ribbon(0.0, 2.0, r_mid=8.5, span_deg=118.0, rot_deg=-90.0, hw_max=2.6, z_foot=3.2, z_peak_base=6.4, z_peak_add=1.8, n_s=40, n_u=16, name="jl_p4_cr")
    solid = clip_flat_back_mm(sh + cresc)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def build_c026_spec() -> dict:
    return {
        "code": "C026",
        "slug": "Jingliu",
        "name": "Jingliu (Xianzhou Sword Champion)",
        "palette": ["#C6D4E8", "#1E2A4A"],
        "notes": "Canonical Xianzhou Sword Champion kit featuring mannequin-fitted 2-axis curved Lunar-Crescent Blindfold Forehead Crest & Eye-Band Trim, icy crescent-blade chest brooch, curved frost-lotus hairpin crest, curved lunar waist sash clasp, lunar belt charms, sleeve icicle finials, frost studs & collar pins.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Lunar_Crescent_Blindfold_Crest_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Forehead & Blindfold Brow Frame", "mount": "3x Hidden 12-14mm underside elastic/blindfold anchor bridges", "plate_group": "main",
             "builder": _c026_h01_lunar_blindfold_crest},
            {"id": "H02", "slug": "Icy_Crescent_Blade_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Sternum / Collar", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + drop eyelet", "plate_group": "main",
             "builder": _c026_h02_icy_crescent_chest_brooch},
            {"id": "H03", "slug": "Frost_Lotus_Hairpin_Crest_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Side/Back Hair Crown", "mount": "2x Hidden MW_66 10.4mm underside hair-clip bridges", "plate_group": "main",
             "builder": _c026_h03_frost_lotus_hairpin},
            {"id": "H04", "slug": "Lunar_Ribbon_Waist_Sash_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Front Waist Sash", "mount": "2x Hidden 16mm underside sash strap bridges", "plate_group": "accent",
             "builder": _c026_h04_lunar_waist_sash_clasp},
            {"id": "H05", "slug": "Frost_Armor_Forearm_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Sleeve Forearm Cuffs (L/R)", "mount": "2x Hidden 16mm underside forearm strap bridges", "plate_group": "main",
             "builder": _c026_h05_frost_armor_forearm_cuff},
            {"id": "P01", "slug": "Lunar_Belt_Charm", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist Ribbon Charms (L/R)", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c026_p01_lunar_belt_charm},
            {"id": "P02", "slug": "Sleeve_Ribbon_Finial", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Trailing Sleeve Ribbons", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c026_p02_sleeve_ribbon_finial},
            {"id": "P03", "slug": "Frost_Crystal_Armor_Stud", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Bodice & Cuff Trim", "mount": "Dead-flat Z=0 recessed sew-in stitch tunnel", "plate_group": "accent",
             "builder": _c026_p03_frost_crystal_stud},
            {"id": "P04", "slug": "Moon_Blade_Collar_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c026_p04_moon_collar_pin},
        ],
    }


# ===========================================================================
# C027 — SILVER WOLF (Stellaron Hunters)
# ===========================================================================
def _c027_h01_pixel_visor_sunglasses() -> mf.Manifold:
    """Silver Wolf's curved retro-cyber pixel-visor sunglasses (IPD=64mm, twin open beveled lenses)."""
    ipd_half = 32.0
    # Stepped 8-bit beveled pixel-polygon right lens frame centered at X = +32 mm!
    o_px = _ensure_ccw(np.array([
        [ipd_half - 24.5, 11.0], [ipd_half - 18.0, 17.5], [ipd_half + 16.5, 17.5],
        [ipd_half + 25.0, 12.0], [ipd_half + 25.0, -6.0], [ipd_half + 18.0, -14.5],
        [ipd_half + 12.0, -14.5], [ipd_half + 8.0, -17.5], [ipd_half - 12.0, -17.5],
        [ipd_half - 18.0, -12.5], [ipd_half - 24.5, -5.0],
    ], dtype=np.float64))
    i_px = _offset_polygon_inward(o_px, 5.4)
    m_px = 0.5 * (o_px + i_px)
    frame_r = make_beveled_frame_ring(o_px, m_px, i_px, z_base=0.0, z_outer_lip=2.4, z_ridge=6.2, z_inner_lip=2.4, name="sw_px_frame")
    # Stepped 8-bit stair-step brow accent pixel blocks + temple hinge wing!
    px_brow_r = union_all([
        _chamfered_box(9.0, 5.2, 7.0, bevel=0.8, cx=ipd_half - 12.0, cy=18.2, z0=0.0),
        _chamfered_box(13.0, 5.8, 7.6, bevel=0.85, cx=ipd_half + 4.0, cy=18.6, z0=0.0),
        _chamfered_box(8.5, 5.0, 7.0, bevel=0.8, cx=ipd_half + 21.0, cy=15.0, z0=0.0),
    ])
    wing_r = _chamfered_box(22.0, 15.0, 5.8, bevel=1.0, cx=64.0, cy=5.5, z0=0.0)
    hinge_r = _hex_bolt_boss(63.0, 5.5, 2.8, 3.0, 7.4) + make_faceted_diamond_gem_mm(55.0, 5.5, 3.0, 4.2, z_base=2.0, z_girdle=5.8, z_apex=7.8)
    # Sculpted double cyber nose bridge tying L & R open frames solidly
    bridge_top = _chamfered_box(24.0, 5.8, 6.2, bevel=0.9, cx=0.0, cy=11.5, z0=0.0)
    bridge_mid = _chamfered_box(18.0, 4.4, 5.4, bevel=0.75, cx=0.0, cy=4.5, z0=0.0)
    nose_gem = make_faceted_diamond_gem_mm(0.0, 11.5, 3.2, 3.8, z_base=3.0, z_girdle=6.0, z_apex=8.2)

    flat = clip_flat_back_mm(mirror_x_union(frame_r + px_brow_r + wing_r + hinge_r) + bridge_top + bridge_mid + nose_gem)
    bridges = [(-65.0, 5.5, 14.0, 3.0, 10.0, "y"), (65.0, 5.5, 14.0, 3.0, 10.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=79.0, r_vert=135.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c027_h02_pixel_tactical_belt_buckle() -> mf.Manifold:
    """Silver Wolf's 8-bit glitch-pixel oversized tactical belt buckle with dual webbing slots."""
    # Chamfered Punklorde stepped-pixel octagonal outer chassis
    outer = np.array([
        [-38.0, -30.0], [38.0, -30.0], [42.0, -24.0], [48.0, -20.0], [48.0, 20.0],
        [42.0, 24.0], [38.0, 30.0], [-38.0, 30.0], [-42.0, 24.0], [-48.0, 20.0],
        [-48.0, -20.0], [-42.0, -24.0],
    ], dtype=np.float64)
    body = _beveled_poly(outer, z_thick=8.2, bevel=1.5, bot_bevel=0.4, name="sw_bk_body")
    # Twin beveled 28mm belt webbing pass-through slots on L & R wings
    slot_r = _beveled_slot_cutter(6.2, 28.0, 0.0, 8.4, flare=0.8, cx=37.0, cy=0.0)
    # Recessed circular punk-tech dial bay + raised beveled fluted target ring + bold cyber X!
    bay = mf.Manifold.cylinder(3.0, 24.5, 25.8, circular_segments=56).translate([0.0, 0.0, 5.8])
    ring = _beveled_ring_ribbon(17.5, 17.5, 24.0, 24.0, z_foot=5.2, z_rim=9.4, z_floor=7.4, n_seg=64, name="sw_bk_ring")
    # Sculpted curved X-bars + center glitch diamond + 8 domed micro-bolts
    x_bar1 = _ribbon_from_centerline([(-14.5, -14.5), (0.0, 0.0), (14.5, 14.5)], [3.2, 4.2, 3.2], prof_baroque_keel(z_foot=5.4, z_peak_fn=10.4, sharpness=0.68), n_s=44, n_u=18, name="sw_bk_x1")
    x_bar2 = _ribbon_from_centerline([(-14.5, 14.5), (0.0, 0.0), (14.5, -14.5)], [3.2, 4.2, 3.2], prof_baroque_keel(z_foot=5.4, z_peak_fn=10.4, sharpness=0.68), n_s=44, n_u=18, name="sw_bk_x2")
    center_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 5.8, z_base=6.0, z_girdle=9.6, z_apex=12.0)
    # Glitch pixel stair-step blocks + tactile corner bolts
    px_r = union_all([
        _chamfered_box(7.5, 7.5, 9.6, bevel=0.8, cx=26.0, cy=21.5, z0=0.0),
        _chamfered_box(7.5, 7.5, 9.6, bevel=0.8, cx=26.0, cy=-21.5, z0=0.0),
        _hex_bolt_boss(42.5, 17.0, 2.4, 5.0, 9.2),
        _hex_bolt_boss(42.5, -17.0, 2.4, 5.0, 9.2),
    ])
    rivets = union_all([
        make_domed_bead_mm(20.8 * math.cos(math.radians(a)), 20.8 * math.sin(math.radians(a)), 2.0, 2.0, z_base=6.0, z_foot=8.6, z_peak=10.4, n_ang=18, n_rad=6)
        for a in range(0, 360, 45)
    ])

    solid = clip_flat_back_mm((body - mirror_x_union(slot_r) - bay) + ring + x_bar1 + x_bar2 + center_gem + mirror_x_union(px_r) + rivets)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 15.0), (0.0, -15.0)])
    return _ground_manifold(solid)


def _c027_h03_punklorde_x_hairclip() -> mf.Manifold:
    """Silver Wolf's oversized chamfered Punklorde X-hairclip with recessed cyber crystal."""
    arm1 = _ribbon_from_centerline(
        [(-28.0, -28.0), (-14.0, -12.0), (0.0, 0.0), (14.0, 12.0), (28.0, 28.0)],
        [6.4, 7.6, 9.5, 7.6, 6.4],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.8, z_rim_out=8.0, z_floor=5.6),
        n_s=68, n_u=24, name="sw_xh_a1",
    )
    arm2 = _ribbon_from_centerline(
        [(-28.0, 28.0), (-14.0, 12.0), (0.0, 0.0), (14.0, -12.0), (28.0, -28.0)],
        [6.4, 7.6, 9.5, 7.6, 6.4],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.8, z_rim_out=8.0, z_floor=5.6),
        n_s=68, n_u=24, name="sw_xh_a2",
    )
    # Stepped 8-bit pixel notch tips + recessed center diamond bezel
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 11.5, 8.2, 8.2, 4.8, 4.8, z_base=2.0, z_skirt=5.2, z_ridge=9.2, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 4.6, z_base=4.2, z_girdle=7.4, z_apex=10.6)
    studs = union_all([
        make_domed_bead_mm(sx * 22.0, sy * 22.0, 2.8, 2.8, z_base=2.0, z_foot=6.2, z_peak=9.0, n_ang=22, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    solid = clip_flat_back_mm(arm1 + arm2 + bez + gem + studs)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 0.0), magnets_xy=[(-14.0, 0.0, 6.2), (14.0, 0.0, 6.2)])
    return _ground_manifold(solid)


def _c027_h04_handheld_console_fob() -> mf.Manifold:
    """Silver Wolf's sculpted retro Punklorde handheld-console belt fob prop."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            pts = [
                (-24.0, -38.0), (16.0, -38.0), (24.0, -29.0), (24.0, 34.0),
                (19.0, 39.0), (-19.0, 39.0), (-24.0, 34.0),
            ]
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=9.2)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - 9.2) < 0.05), length=1.4)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.5)
        except Exception:
            pass
    chassis = build123d_to_manifold(bp, tolerance=0.04, angular_tolerance=0.12, name="sw_con_body")
    # Recessed beveled pixel display screen bay + sculpted 8-bit star icon inside screen!
    scr_cut = _chamfered_box(34.0, 28.0, 2.8, bevel=0.7, cx=0.0, cy=16.0, z0=7.2)
    scr_star = make_orthogonal_4pt_star_mm(0.0, 16.0, 8.2, 9.4, 9.4, 2.8, 2.8, z_base=6.4, z_skirt=7.6, z_valley=8.4, z_apex=9.8)
    # Tactile D-pad cross on lower-left + twin domed A/B action buttons on lower-right!
    dpad_h = _chamfered_box(13.5, 4.4, 2.8, bevel=0.5, cx=-10.5, cy=-13.0, z0=8.2)
    dpad_v = _chamfered_box(4.4, 13.5, 2.8, bevel=0.5, cx=-10.5, cy=-13.0, z0=8.2)
    btn_a = make_domed_bead_mm(13.5, -9.5, 3.8, 3.8, z_base=7.5, z_foot=9.2, z_peak=11.4, n_ang=28, n_rad=9)
    btn_b = make_domed_bead_mm(5.5, -16.5, 3.8, 3.8, z_base=7.5, z_foot=9.2, z_peak=11.4, n_ang=28, n_rad=9)
    # Recessed Start/Select pill buttons + diagonal speaker louver slots + cartridge ridge
    pills = union_all([
        _chamfered_box(5.6, 2.2, 1.4, bevel=0.35, cx=px, cy=-27.5, z0=8.4).rotate([0.0, 0.0, 24.0])
        for px in (-4.5, 3.0)
    ])
    vents = union_all([
        _chamfered_box(9.0, 1.6, 2.0, bevel=0.3, cx=13.0, cy=-26.0 - k * 2.8, z0=8.0).rotate([0.0, 0.0, -32.0])
        for k in range(3)
    ])
    # Top heavy carabiner eyelet bail + side lanyard nubs
    bail = make_jump_ring_eyelet(0.0, 42.5, outer_r=6.8, hole_r=3.4, z_base=0.0, z_top=6.4, bevel=0.9, n_seg=40)
    pwr_led = make_domed_bead_mm(-19.5, 22.0, 1.8, 1.8, z_base=7.0, z_foot=9.0, z_peak=10.4, n_ang=18, n_rad=6)
    bezel_studs = union_all([
        make_domed_bead_mm(sx * 20.5, sy, 1.6, 1.6, z_base=7.2, z_foot=9.0, z_peak=10.2, n_ang=16, n_rad=5)
        for sx in (-1.0, 1.0) for sy in (34.0, -32.0)
    ])

    solid = clip_flat_back_mm((chassis - scr_cut - vents) + scr_star + dpad_h + dpad_v + btn_a + btn_b + pills + bail + pwr_led + bezel_studs)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 12.0, 8.2), (0.0, -16.0, 8.2)], stitches_xy=[(0.0, -2.0)])
    return _ground_manifold(solid)


def _c027_p01_pixel_zip_pull() -> mf.Manifold:
    """Silver Wolf's stepped 8-bit chamfered jacket zipper pull."""
    pts = np.array([
        [-5.0, 16.0], [5.0, 16.0], [8.5, 8.0], [8.5, 2.0], [11.0, 2.0], [11.0, -11.0],
        [7.5, -11.0], [7.5, -17.0], [-7.5, -17.0], [-7.5, -11.0], [-11.0, -11.0],
        [-11.0, 2.0], [-8.5, 2.0], [-8.5, 8.0],
    ], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=4.6, bevel=0.85, name="sw_zip_b")
    gem = make_faceted_diamond_gem_mm(0.0, -4.5, 4.6, 5.8, z_base=2.4, z_girdle=4.8, z_apex=6.8)
    eye = make_jump_ring_eyelet(0.0, 17.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=32)
    return _ground_manifold(clip_flat_back_mm(body + gem + eye))


def _c027_p02_jacket_snap_buckle() -> mf.Manifold:
    """Silver Wolf's compact chamfered cyberpunk collar/jacket strap buckle."""
    body = _chamfered_box(34.0, 24.0, 6.8, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(5.0, 15.0, 0.0, 7.0, flare=0.7, cx=11.0, cy=0.0)
    bolts = _hex_bolt_boss(-10.0, 6.0, 2.1, 4.0, 7.4) + _hex_bolt_boss(-10.0, -6.0, 2.1, 4.0, 7.4)
    ridge = _chamfered_box(6.0, 14.0, 2.0, bevel=0.45, cx=-1.0, cy=0.0, z0=5.8)
    solid = clip_flat_back_mm((body - slot) + bolts + ridge)
    solid = apply_recessed_stitch_tunnel(solid, -6.0, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.5, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c027_p03_cyber_cuff_ring() -> mf.Manifold:
    """Silver Wolf's curved open-beveled cyber cuff bangle with pixel LED strip grooves."""
    band = _ribbon_from_centerline(
        [(-56.0, 0.0), (-28.0, 0.0), (0.0, 0.0), (28.0, 0.0), (56.0, 0.0)],
        [7.5, 9.2, 10.8, 9.2, 7.5],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.6, z_rim_out=5.6, z_floor=3.8),
        n_s=72, n_u=20, name="sw_cuff_b",
    )
    gems = union_all([
        make_faceted_diamond_gem_mm(gx, 0.0, 3.6, 5.2, z_base=2.4, z_girdle=5.4, z_apex=7.4)
        for gx in (-30.0, 0.0, 30.0)
    ])
    flat = clip_flat_back_mm(band + gems)
    return apply_mw99_dome_wrap(flat, r_horiz=36.0, r_vert=None, bridges=None, max_edge_mm=1.8)


def _c027_h05_thigh_data_deck_plaque() -> mf.Manifold:
    """Silver Wolf's curved Punklorde thigh-strap cyber data-deck holster plaque."""
    outer = _subdivide_polygon(np.array([
        [-44.0, -24.0], [-36.0, -30.0], [36.0, -30.0], [44.0, -24.0],
        [46.0, 20.0], [34.0, 30.0], [-34.0, 30.0], [-46.0, 20.0],
    ], dtype=np.float64), max_edge=3.5)
    body = _beveled_poly(outer, z_thick=6.2, bevel=1.4, bot_bevel=0.3, name="sw_td_body")
    bay = _chamfered_box(52.0, 32.0, 2.2, bevel=0.5, cx=0.0, cy=2.0, z0=4.5)
    # Recessed pixel grid bars + raised cyber diamond + hex bolts
    bars = union_all([_chamfered_box(40.0, 3.2, 2.2, bevel=0.4, cx=0.0, cy=yy, z0=4.2) for yy in (-7.0, 2.0, 11.0)])
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 7.2, 9.2, z_base=4.4, z_girdle=7.6, z_apex=10.6)
    bolts = union_all([_hex_bolt_boss(sx * 36.0, sy * 20.0, 2.4, 3.5, 7.6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    flat = clip_flat_back_mm((body - bay) + bars + gem + bolts)
    bridges = [(-22.0, 0.0, 18.0, 3.0, 10.5, "x"), (22.0, 0.0, 18.0, 3.0, 10.5, "x")]
    return _wrap_with_clean_bridges(flat, r_horiz=88.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c027_p04_pixel_collar_tag() -> mf.Manifold:
    """Silver Wolf's stepped 8-bit cyberpunk jacket collar badge."""
    pts = np.array([[-17.0, -14.0], [17.0, -14.0], [19.0, -8.0], [19.0, 8.0], [14.0, 14.0], [-14.0, 14.0], [-19.0, 8.0], [-19.0, -8.0]], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=5.4, bevel=1.1, name="sw_p4_b")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 11.0, 9.0, 9.0, 3.2, 3.2, z_base=2.8, z_skirt=5.2, z_valley=6.4, z_apex=8.4)
    bolts = _hex_bolt_boss(-13.5, 0.0, 2.0, 3.0, 6.4) + _hex_bolt_boss(13.5, 0.0, 2.0, 3.0, 6.4)
    solid = clip_flat_back_mm(body + star + bolts)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def build_c027_spec() -> dict:
    return {
        "code": "C027",
        "slug": "Silver_Wolf",
        "name": "Silver Wolf (Stellaron Hunters)",
        "palette": ["#8E6CE8", "#222634"],
        "notes": "Canonical Punklorde Stellaron Hunter kit with curved Retro-Cyber Pixel-Visor Sunglasses (IPD=64mm, twin open beveled lenses), 8-bit glitch-pixel tactical belt buckle, oversized chamfered X-hairclip, retro handheld-console belt fob, curved thigh data-deck holster plaque, pixelated zip-pulls, jacket snap-buckles, curved cyber cuff rings & collar tags.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Retro_Cyber_Pixel_Visor_Sunglasses_IPD64_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Eyewear (IPD=64mm)", "mount": "2x Hidden 14mm underside temple elastic bridges", "plate_group": "main",
             "builder": _c027_h01_pixel_visor_sunglasses},
            {"id": "H02", "slug": "Glitch_Pixel_Tactical_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Waist Belt", "mount": "Twin beveled 28mm belt webbing slots + flush Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c027_h02_pixel_tactical_belt_buckle},
            {"id": "H03", "slug": "Punklorde_X_Hairclip", "qty": 2, "hero": True, "curved": False, "symmetric": True,
             "zone": "Side Hair Clip", "mount": "Dead-flat Z=0 MW_66 hair-clip tunnel + 2x Ø6x2mm magnet pockets", "plate_group": "main",
             "builder": _c027_h03_punklorde_x_hairclip},
            {"id": "H04", "slug": "Handheld_Console_Belt_Fob", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Hip Belt Pendant Fob", "mount": "Top carabiner bail eyelet + 2x flush Ø8x2mm rear magnets + stitch tunnel", "plate_group": "accent",
             "builder": _c027_h04_handheld_console_fob},
            {"id": "H05", "slug": "Thigh_Data_Deck_Holster_Plaque_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Right Thigh Cyber Strap", "mount": "2x Hidden 18mm underside thigh-strap bridges", "plate_group": "accent",
             "builder": _c027_h05_thigh_data_deck_plaque},
            {"id": "P01", "slug": "Pixelated_Jacket_Zip_Pull", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket & Pocket Zippers", "mount": "Top Ø4.2mm keyring bail eyelet (no rear cavity needed)", "plate_group": "main", "check_rear_mount": False,
             "builder": _c027_p01_pixel_zip_pull},
            {"id": "P02", "slug": "Jacket_Snap_Buckle_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Jacket Collar & Shoulder Straps", "mount": "Beveled 15mm strap slot + flush rear stitch tunnel", "plate_group": "accent",
             "builder": _c027_p02_jacket_snap_buckle},
            {"id": "P03", "slug": "Cyber_Cuff_Ring_Curved", "qty": 2, "hero": False, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Wrist / Glove Cuff Rings", "mount": "Open slip-on curved cuff ring", "plate_group": "main", "check_rear_mount": False,
             "builder": _c027_p03_cyber_cuff_ring},
            {"id": "P04", "slug": "Pixel_Jacket_Collar_Tag", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c027_p04_pixel_collar_tag},
        ],
    }


# ===========================================================================
# C028 — TOPAZ (IPC — Ten Stonehearts)
# ===========================================================================
def _c028_h01_ipc_diamond_brooch() -> mf.Manifold:
    """Topaz's faceted IPC diamond-insignia chest brooch with Art-Deco wings."""
    # Layered stepped diamond outer plaque + swept Art-Deco gold side wing fins
    d_out = np.array([[0.0, 44.0], [-30.0, 0.0], [0.0, -44.0], [30.0, 0.0]], dtype=np.float64)
    base = _beveled_poly(d_out, z_thick=6.2, bevel=1.5, name="tp_br_base")
    bay = _beveled_poly(d_out * 0.72, z_thick=2.4, bevel=0.5, z_base=4.5, bot_bevel=0.0, name="tp_br_bay")
    # Sweeping Art-Deco laurel-wing scroll ribbons flanking left & right
    wing_r = _ribbon_from_centerline(
        [(14.0, 26.0), (28.0, 18.0), (36.0, 2.0), (30.0, -16.0), (14.0, -26.0)],
        [3.4, 4.2, 4.8, 4.0, 3.0],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.0),
        n_s=64, n_u=22, name="tp_br_wing",
    )
    # Four IPC cardinal arrow bars + deep V-groove faceted crimson-topaz center gemstone!
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 24.0, 36.0, 36.0, 8.2, 8.2, z_base=3.0, z_skirt=5.6, z_valley=7.6, z_apex=10.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.5, 21.5, 11.2, 15.5, 6.8, 9.6, z_base=3.0, z_skirt=5.8, z_ridge=10.2, z_groove=6.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.6, 9.4, z_base=4.5, z_girdle=8.2, z_apex=12.6)
    pearls = union_all([
        make_domed_bead_mm(px, py, 2.4, 2.4, z_base=3.0, z_foot=6.2, z_peak=8.8, n_ang=20, n_rad=7)
        for (px, py) in [(0.0, 32.0), (0.0, -32.0), (22.0, 0.0), (-22.0, 0.0), (18.0, 18.0), (-18.0, 18.0), (18.0, -18.0), (-18.0, -18.0)]
    ])
    eye_b = make_jump_ring_eyelet(0.0, -46.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)

    solid = clip_flat_back_mm((base - bay) + mirror_x_union(wing_r) + star + bez + gem + pearls + eye_b)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="y",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 22.0), (0.0, -22.0)],
    )
    return _ground_manifold(solid)


def _c028_h02_trotter_coin_belt_buckle() -> mf.Manifold:
    """Topaz's ornate golden IPC Warp-Trotter currency-coin executive belt buckle."""
    # Oval Art-Deco luxury buckle frame with twin beveled 26mm belt webbing slots
    outer = _regular_poly(56, 48.0, 33.0)
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.6, bot_bevel=0.4, name="tp_bk_body")
    slot_r = _beveled_slot_cutter(5.6, 26.0, 0.0, 7.6, flare=0.75, cx=36.5, cy=0.0)
    # Recessed coin field + beaded sovereign currency rim + sculpted geometric Warp-Trotter crest!
    coin_bay = mf.Manifold.cylinder(2.6, 24.5, 25.5, circular_segments=56).translate([0.0, 0.0, 5.2])
    coin_ring = _beveled_ring_ribbon(21.5, 21.5, 27.5, 27.5, z_foot=4.2, z_rim=9.0, z_floor=6.8, n_seg=72, name="tp_coin_ring")
    beads = union_all([
        make_domed_bead_mm(24.5 * math.cos(k * math.pi / 8.0), 24.5 * math.sin(k * math.pi / 8.0), 1.8, 1.8, z_base=5.5, z_foot=8.2, z_peak=9.8, n_ang=16, n_rad=6)
        for k in range(16)
    ])
    # Sculpted domed Warp-Trotter currency relief (plump oval body, twin crown ears, snout diamond & radiant star!)
    tr_body = make_domed_bead_mm(0.0, -2.5, 14.5, 11.5, z_base=4.2, z_foot=6.2, z_peak=10.6, n_ang=32, n_rad=10)
    tr_ear_r = _sculpted_petal(11.0, 7.4, z_foot=5.2, z_peak=9.8, cup_dip=0.14, n_s=24, n_u=14).rotate([0.0, 0.0, -28.0]).translate([6.5, 6.5, 0.0])
    tr_star = make_orthogonal_4pt_star_mm(0.0, 12.5, 6.0, 7.5, 5.5, 2.2, 2.2, z_base=4.5, z_skirt=6.6, z_valley=8.2, z_apex=10.4)
    tr_gem = make_faceted_diamond_gem_mm(0.0, -2.0, 5.2, 6.4, z_base=6.5, z_girdle=9.8, z_apex=12.0)
    # Flanking Art-Deco laurel trim brackets near strap slots
    dec_r = _ribbon_from_centerline([(25.0, 18.0), (31.0, 12.0), (31.0, -12.0), (25.0, -18.0)], [2.6, 3.0, 3.0, 2.6], prof_baroque_keel(z_foot=4.5, z_peak_fn=8.4, sharpness=0.62), n_s=36, n_u=16, name="tp_bk_dec")

    solid = clip_flat_back_mm((body - mirror_x_union(slot_r) - coin_bay) + coin_ring + beads + tr_body + mirror_x_union(tr_ear_r + dec_r) + tr_star + tr_gem)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 14.0), (0.0, -14.0)])
    return _ground_manifold(solid)


def _c028_h03_ipc_shoulder_cape_clasp() -> mf.Manifold:
    """Topaz's curved IPC executive blazer shoulder-cape mantle clasp."""
    # Swept Art-Deco epaulet arch contour
    arch = _ribbon_from_centerline(
        [(-52.0, -12.0), (-28.0, 4.0), (0.0, 10.0), (28.0, 4.0), (52.0, -12.0)],
        [7.2, 11.5, 14.0, 11.5, 7.2],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.0),
        n_s=84, n_u=26, name="tp_ep_arch",
    )
    # Secondary triple-stepped executive ribbon rays
    ray_r = _ribbon_from_centerline(
        [(12.0, 16.0), (32.0, 14.0), (48.0, 4.0)],
        [3.4, 3.8, 2.6],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8),
        n_s=44, n_u=18, name="tp_ep_ray",
    )
    lo_r = _ribbon_from_centerline(
        [(12.0, -8.0), (28.0, -16.0), (44.0, -20.0)],
        [3.2, 3.6, 2.4],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.66),
        n_s=44, n_u=18, name="tp_ep_lo",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 8.0, 14.0, 18.0, 9.8, 13.0, 5.8, 7.6, z_base=1.8, z_skirt=4.6, z_ridge=9.2, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 8.0, 5.6, 7.4, z_base=3.8, z_girdle=7.4, z_apex=11.4)
    pearls_r = union_all([
        make_domed_bead_mm(px, py, 2.5, 2.5, z_base=2.0, z_foot=5.4, z_peak=8.2, n_ang=20, n_rad=7)
        for (px, py) in [(22.0, 4.0), (36.0, -2.0), (48.0, -10.0)]
    ])
    eye_r = make_jump_ring_eyelet(40.5, -18.5, outer_r=4.4, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.65, n_seg=30)

    flat = clip_flat_back_mm(arch + mirror_x_union(ray_r + lo_r + pearls_r + eye_r) + bez + gem)
    bridges = [(-28.0, 2.0, 14.0, 2.8, 10.0, "y"), (28.0, 2.0, 14.0, 2.8, 10.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=84.0, r_vert=135.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c028_p01_blazer_lapel_pin() -> mf.Manifold:
    """Topaz's faceted IPC diamond-and-wing blazer lapel pin."""
    base = _beveled_poly(np.array([[0.0, 19.0], [-15.0, 3.0], [-10.0, -14.0], [0.0, -19.0], [10.0, -14.0], [15.0, 3.0]], dtype=np.float64), z_thick=5.0, bevel=1.2, name="tp_p1_b")
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 6.2, 9.2, z_base=2.4, z_girdle=5.6, z_apex=8.4)
    wing_r = _beveled_bar_2d((6.0, 2.0), (16.5, 8.0), width=4.0, z_thick=5.4, bevel=0.7)
    solid = clip_flat_back_mm(base + gem + mirror_x_union(wing_r))
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, -8.5, bar_width=3.0, bar_thick=1.3, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.0, axis="x")
    return _ground_manifold(solid)


def _c028_p02_thigh_strap_buckle() -> mf.Manifold:
    """Topaz's chamfered gold executive thigh-strap frame buckle."""
    body = _chamfered_box(36.0, 32.0, 6.4, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    s_l = _beveled_slot_cutter(5.2, 22.0, 0.0, 6.6, flare=0.75, cx=-10.0, cy=0.0)
    s_r = _beveled_slot_cutter(5.2, 22.0, 0.0, 6.6, flare=0.75, cx=10.0, cy=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.4, 7.2, z_base=3.0, z_girdle=6.4, z_apex=8.4)
    beads = union_all([make_domed_bead_mm(sx * 14.5, sy * 12.5, 1.8, 1.8, z_base=3.0, z_foot=6.0, z_peak=7.6, n_ang=16, n_rad=6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back_mm((body - s_l - s_r) + gem + beads))


def _c028_p03_gold_cufflink() -> mf.Manifold:
    """Topaz's beveled hexagonal IPC executive gold cufflink button."""
    hex_b = _beveled_poly(_regular_poly(6, 13.5, 15.0, phase_deg=90.0), z_thick=5.2, bevel=1.2, name="tp_p3_b")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.8, 10.2, 6.2, 7.2, 3.6, 4.4, z_base=2.2, z_skirt=4.6, z_ridge=6.8, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.5, 4.3, z_base=3.4, z_girdle=5.8, z_apex=8.0)
    pearls = union_all([
        make_domed_bead_mm(10.8 * math.cos(math.radians(k * 60.0 + 30.0)), 12.0 * math.sin(math.radians(k * 60.0 + 30.0)), 1.5, 1.5, z_base=2.5, z_foot=4.8, z_peak=6.2, n_ang=16, n_rad=5)
        for k in range(6)
    ])
    solid = clip_flat_back_mm(hex_b + bez + gem + pearls)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c028_h04_ipc_back_coat_clasp() -> mf.Manifold:
    """Topaz's canonical split-coat-tail Art-Deco IPC geometric ledger clasp with pierced Deco windows & paint grooves."""
    # Stepped hexagonal IPC ledger crown + twin flared swallowtail coat-tail tabs separated by a deep open inverted-V arch
    outer = np.array([
        [0.0, 58.0], [28.0, 48.0], [42.0, 26.0], [34.0, 4.0],
        [48.0, -34.0], [44.0, -56.0], [24.0, -58.0], [12.0, -14.0],
        [0.0, -20.0], [-12.0, -14.0], [-24.0, -58.0], [-44.0, -56.0],
        [-48.0, -34.0], [-34.0, 4.0], [-42.0, 26.0], [-28.0, 48.0],
    ], dtype=np.float64)
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.5, bot_bevel=0.4, name="tp_ldg_body")
    # Crisp top sash slot + twin pierced Deco side-windows in the twin swallowtail coat-tail tabs
    slot_t = _beveled_slot_cutter(26.0, 5.6, 0.0, 7.8, flare=0.75, cx=0.0, cy=42.5)
    win_r = _beveled_slot_cutter(8.2, 20.0, 0.0, 7.8, flare=0.65, cx=31.0, cy=-34.0)
    # Recessed enamel V-grooves framing the IPC crown & swallowtail panels
    grv_r = _chamfered_box(2.0, 24.0, 1.9, bevel=0.35, cx=22.0, cy=22.0, z0=5.5)
    grv_top = _chamfered_box(34.0, 2.0, 1.9, bevel=0.35, cx=0.0, cy=35.0, z0=5.5)
    # Sculpted C^2 concave-fluted Art-Deco rails sweeping continuously from upper crown down each coat-tail tab!
    rail_r = _ribbon_from_centerline(
        [(16.0, 47.0), (35.5, 27.0), (29.5, 4.0), (42.5, -34.0), (39.5, -51.5), (26.5, -52.5)],
        [2.6, 3.6, 3.4, 3.8, 3.4, 2.6],
        prof_concave_fluted_band(z_foot=4.2, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.2),
        n_s=80, n_u=22, name="tp_ldg_rail",
    )
    # Stepped architectural IPC sovereign diamond ledger centerpiece (plinth Z=9.2mm -> bezel Z=14.2mm -> gem apex Z=16.8mm!)
    plinth = _beveled_poly(
        np.array([[0.0, 35.0], [19.5, 22.0], [19.5, 2.0], [0.0, -12.0],
                  [-19.5, 2.0], [-19.5, 22.0]], dtype=np.float64),
        z_thick=5.0, bevel=1.3, z_base=4.2, bot_bevel=0.0, name="tp_ldg_pl",
    )
    plinth_grv = _chamfered_box(24.0, 2.2, 2.0, bevel=0.35, cx=0.0, cy=30.5, z0=7.6)
    bez = make_beveled_diamond_bezel_mm(0.0, 12.0, 14.8, 19.2, 10.6, 13.8, 5.8, 7.8, z_base=6.8, z_skirt=9.8, z_ridge=14.2, z_groove=10.4)
    gem = make_faceted_diamond_gem_mm(0.0, 12.0, 5.6, 7.6, z_base=9.2, z_girdle=12.6, z_apex=16.8)
    # Angular gold chevron accents on each swallowtail wing above the pierced Deco cutout (top Z=10.2mm)
    chev_r = _beveled_poly(
        np.array([[18.0, -8.0], [31.5, -14.0], [34.5, -20.0], [20.5, -14.5]], dtype=np.float64),
        z_thick=6.0, bevel=0.65, z_base=4.2, bot_bevel=0.0, name="tp_ldg_ch",
    )
    # 6 domed gold executive ledger rivets seated cleanly on solid body
    rivets = union_all([
        make_domed_bead_mm(sx * rx, ry, 2.3, 2.3, z_base=4.2, z_foot=7.2, z_peak=9.8, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for (rx, ry) in [(29.0, 36.0), (26.0, 8.0), (34.0, -50.0)]
    ])

    solid = clip_flat_back_mm(
        (body - slot_t - grv_top - mirror_x_union(win_r + grv_r))
        + mirror_x_union(rail_r + chev_r) + (plinth - plinth_grv) + bez + gem + rivets
    )
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 14.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(-22.0, 22.0, 8.2), (22.0, 22.0, 8.2)],
        stitches_xy=[(0.0, -6.0)],
    )
    return _ground_manifold(solid)


def _c028_p04_ipc_sleeve_epaulet_bar() -> mf.Manifold:
    """Topaz's Art-Deco beveled gold blazer sleeve epaulet bar."""
    bar = _chamfered_box(44.0, 20.0, 5.4, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 7.6, z_base=2.5, z_girdle=5.8, z_apex=8.4)
    pearls = union_all([make_domed_bead_mm(sx * 14.5, 0.0, 2.4, 2.4, z_base=2.5, z_foot=5.2, z_peak=7.2, n_ang=18, n_rad=6) for sx in (-1.0, 1.0)])
    solid = clip_flat_back_mm(bar + gem + pearls)
    solid = apply_recessed_stitch_tunnel(solid, -10.0, 0.0, bar_width=3.0, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="y")
    solid = apply_recessed_stitch_tunnel(solid, 10.0, 0.0, bar_width=3.0, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="y")
    return _ground_manifold(solid)


def build_c028_spec() -> dict:
    return {
        "code": "C028",
        "slug": "Topaz",
        "name": "Topaz (IPC — Ten Stonehearts)",
        "palette": ["#D9AF4A", "#9E242E"],
        "notes": "Canonical IPC Ten Stonehearts executive kit featuring faceted IPC diamond-insignia chest brooch, ornate golden Warp-Trotter currency-coin belt buckle, curved IPC executive shoulder-cape clasp, stepped Art-Deco IPC geometric ledger coat-tail buckle, blazer lapel pins, thigh-strap buckle, gold executive cufflinks & sleeve epaulet bars.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "IPC_Diamond_Insignia_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Blazer Chest / Lapel", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + drop eyelet", "plate_group": "main",
             "builder": _c028_h01_ipc_diamond_brooch},
            {"id": "H02", "slug": "Golden_Trotter_Coin_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Waist Belt", "mount": "Twin beveled 26mm belt slots + flush Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c028_h02_trotter_coin_belt_buckle},
            {"id": "H03", "slug": "IPC_Executive_Shoulder_Cape_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Right Shoulder Cape Mantle", "mount": "2x Hidden 14mm underside shoulder strap bridges + chain eyelets", "plate_group": "main",
             "builder": _c028_h03_ipc_shoulder_cape_clasp},
            {"id": "H04", "slug": "IPC_Geometric_Ledger_Coat_Tail_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Back Waist Coat Tail", "mount": "Twin beveled 26mm strap slots + 28mm brooch bay + 2x Ø8x2mm magnets + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c028_h04_ipc_back_coat_clasp},
            {"id": "P01", "slug": "IPC_Blazer_Lapel_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Blazer Collar Lapels (L/R)", "mount": "Flush Ø6x2mm rear magnet pocket + stitch tunnel", "plate_group": "accent",
             "builder": _c028_p01_blazer_lapel_pin},
            {"id": "P02", "slug": "Thigh_Strap_Executive_Buckle", "qty": 1, "hero": False, "curved": False, "symmetric": True,
             "zone": "Thigh Garter Strap", "mount": "Twin beveled 22mm strap pass-through slots (no rear cavity needed)", "plate_group": "main", "check_rear_mount": False,
             "builder": _c028_p02_thigh_strap_buckle},
            {"id": "P03", "slug": "Gold_Executive_Cufflink", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sleeve Cuffs (L/R)", "mount": "Dead-flat Z=0 recessed sew-in stitch tunnel", "plate_group": "accent",
             "builder": _c028_p03_gold_cufflink},
            {"id": "P04", "slug": "IPC_Sleeve_Epaulet_Bar", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket Sleeve Trim (L/R)", "mount": "Twin dead-flat Z=0 recessed sew-in stitch tunnels", "plate_group": "main",
             "builder": _c028_p04_ipc_sleeve_epaulet_bar},
        ],
    }


# ===========================================================================
# C029 — MARCH 7TH (Imaginary Hunt & Preservation)
# ===========================================================================
def _c029_h01_astral_retro_camera() -> mf.Manifold:
    """March 7th's sculpted retro-futuristic Astral Camera cosplay belt/neck prop housing."""
    # Main rounded-chamfered rangefinder camera body built cleanly via build123d!
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.RectangleRounded(104.0, 62.0, radius=9.0)
        bd.extrude(amount=22.0)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - 22.0) < 0.05), length=1.8)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.7)
        except Exception:
            pass
    chassis = build123d_to_manifold(bp, tolerance=0.05, angular_tolerance=0.14, name="m7_cam_body")

    # Raised top rangefinder pentaprism & pastel top deck ridge (Z = 0..22, Y = +20..+36)
    prism_pts = np.array([
        [-44.0, 22.0], [44.0, 22.0], [40.0, 33.0], [18.0, 33.0],
        [14.0, 37.5], [-16.0, 37.5], [-20.0, 33.0], [-40.0, 33.0],
    ], dtype=np.float64)
    top_deck = _beveled_poly(prism_pts, z_thick=21.2, bevel=1.5, bot_bevel=0.5, name="m7_cam_deck")

    # Multi-stepped revolved telescoping lens barrel centered at (-4.0, -2.0) rising to Z = 38.0 mm!
    lx, ly = -4.0, -2.0
    lens_prof = np.array([
        [0.0, 16.0], [24.0, 16.0], [24.0, 23.0], [22.2, 24.5], [22.2, 29.0],
        [20.0, 30.8], [20.0, 34.8], [18.4, 36.6], [15.0, 36.6], [13.6, 33.0],
        [0.0, 33.0],
    ], dtype=np.float64)
    barrel = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(lens_prof)]), circular_segments=64).translate([lx, ly, 0.0])
    # Tactile knurled focus-ring ribs around the barrel + domed convex optical front glass element!
    knurls = union_all([
        _chamfered_box(2.2, 4.2, 5.2, bevel=0.35, cx=22.4, cy=0.0, z0=24.2).rotate([0.0, 0.0, k * 15.0]).translate([lx, ly, 0.0])
        for k in range(24)
    ])
    glass_dome = make_domed_bead_mm(lx, ly, 13.4, 13.4, z_base=31.0, z_foot=33.2, z_peak=37.6, n_ang=48, n_rad=12)

    # Top-right shutter release dial + rotary mode dial (extruded upward along +Y on top deck!)
    shutter = mf.Manifold.cylinder(6.5, 5.6, 5.0, circular_segments=32).rotate([-90.0, 0.0, 0.0]).translate([31.0, 31.0, 11.5])
    shutter_btn = make_domed_bead_mm(0.0, 0.0, 3.6, 3.6, z_base=0.0, z_foot=1.2, z_peak=3.0, n_ang=22, n_rad=7).rotate([-90.0, 0.0, 0.0]).translate([31.0, 37.2, 11.5])
    mode_dial = mf.Manifold.cylinder(5.0, 6.2, 6.2, circular_segments=24).rotate([-90.0, 0.0, 0.0]).translate([-30.0, 31.0, 11.5])

    # Recessed front viewfinder glass window + louvered flash panel + cute Astral 4-pt star grip emblem!
    vf_cut = _chamfered_box(16.0, 10.5, 3.0, bevel=0.6, cx=-2.0, cy=28.0, z0=19.2)
    flash_cut = _chamfered_box(18.0, 9.5, 2.8, bevel=0.5, cx=31.0, cy=18.5, z0=20.2)
    flash_fins = union_all([
        _chamfered_box(1.6, 8.6, 2.2, bevel=0.3, cx=24.0 + k * 3.5, cy=18.5, z0=19.8) for k in range(5)
    ])
    grip_flutes = union_all([
        _chamfered_box(24.0, 2.0, 1.8, bevel=0.35, cx=35.5, cy=-19.0 + k * 4.5, z0=21.2) for k in range(5)
    ])
    star_em = make_orthogonal_4pt_star_mm(35.5, 3.5, 8.2, 10.0, 10.0, 2.8, 2.8, z_base=19.0, z_skirt=21.6, z_valley=22.8, z_apex=25.0)

    # Twin reinforced top-corner lanyard strap lugs (Ø4.5 mm holes!)
    lug_l = make_jump_ring_eyelet(-53.5, 22.0, outer_r=6.8, hole_r=2.4, z_base=6.0, z_top=14.0, bevel=1.0, n_seg=32)
    lug_r = make_jump_ring_eyelet(53.5, 22.0, outer_r=6.8, hole_r=2.4, z_base=6.0, z_top=14.0, bevel=1.0, n_seg=32)
    gus_l = _chamfered_box(8.0, 11.0, 8.0, bevel=0.9, cx=-49.5, cy=22.0, z0=6.0)
    gus_r = _chamfered_box(8.0, 11.0, 8.0, bevel=0.9, cx=49.5, cy=22.0, z0=6.0)

    solid = clip_flat_back_mm(
        (chassis + top_deck - vf_cut - flash_cut)
        + barrel + knurls + glass_dome + shutter + shutter_btn + mode_dial
        + flash_fins + grip_flutes + star_em + lug_l + lug_r + gus_l + gus_r
    )
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(-26.0, 0.0, 8.2), (26.0, 0.0, 8.2)], stitches_xy=[(0.0, -18.0)])
    return _ground_manifold(solid)


def _c029_h02_hunt_blossom_sword_hairpin() -> mf.Manifold:
    """March 7th's curved Xianzhou Hunt pink-blossom & miniature sword hairpin crest."""
    # Diagonal sculpted Xianzhou sword-pin spine piercing through twin 5-petal sakura blossoms!
    blade = _ribbon_from_centerline(
        [(-50.0, -10.0), (-18.0, -2.0), (16.0, 6.0), (48.0, 14.0)],
        [2.2, 4.4, 4.0, 1.4],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=6.8, sharpness=0.72),
        n_s=64, n_u=20, name="m7_hp_sword",
    )
    # Cloud crossguard + faceted pommel gem on left (-X) hilt
    guard = _beveled_poly(
        np.array([[-32.0, -14.0], [-24.0, -12.0], [-20.0, 6.0], [-28.0, 8.0]], dtype=np.float64),
        z_thick=6.6, bevel=1.0, name="m7_hp_guard",
    )
    pommel = make_faceted_diamond_gem_mm(-50.0, -10.0, 4.8, 5.6, z_base=0.0, z_girdle=5.2, z_apex=7.8, rot_deg=14.0)
    # Primary large 5-petal notched cherry blossom centered at (-4.0, 4.0) + secondary blossom at (22.0, -6.0)
    fl1 = union_all([
        _sculpted_petal(24.0, 15.0, z_foot=2.0, z_peak=7.6, cup_dip=0.16, notch_tip=True, n_s=34, n_u=20)
        .rotate([0.0, 0.0, k * 72.0 + 18.0]).translate([-4.0, 4.0, 0.0])
        for k in range(5)
    ])
    st1 = make_domed_bead_mm(-4.0, 4.0, 5.2, 5.2, z_base=2.0, z_foot=6.2, z_peak=9.6, n_ang=28, n_rad=9)
    fl2 = union_all([
        _sculpted_petal(16.5, 11.2, z_foot=2.0, z_peak=6.8, cup_dip=0.14, notch_tip=True, n_s=28, n_u=16)
        .rotate([0.0, 0.0, k * 72.0 - 12.0]).translate([21.0, -4.0, 0.0])
        for k in range(5)
    ])
    st2 = make_domed_bead_mm(21.0, -4.0, 3.8, 3.8, z_base=2.0, z_foot=5.6, z_peak=8.4, n_ang=24, n_rad=8)
    # Sweeping fluted sash ribbon loops trailing behind the blossoms
    rib1 = _ribbon_from_centerline(
        [(-14.0, 14.0), (4.0, 24.0), (26.0, 20.0), (42.0, 4.0)],
        [3.2, 4.0, 3.4, 2.2],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.2),
        n_s=52, n_u=18, name="m7_hp_r1",
    )
    rib2 = _ribbon_from_centerline(
        [(-22.0, -10.0), (-4.0, -22.0), (16.0, -24.0), (34.0, -16.0)],
        [2.8, 3.6, 3.2, 2.2],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
        n_s=48, n_u=18, name="m7_hp_r2",
    )
    flat = clip_flat_back_mm(blade + guard + pommel + fl1 + st1 + fl2 + st2 + rib1 + rib2)
    bridges = [(-12.0, 2.0, 10.4, 2.6, 8.8, "y"), (20.0, -3.0, 10.4, 2.6, 8.8, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=82.0, r_vert=135.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c029_h03_astral_star_ribbon_waist_clasp() -> mf.Manifold:
    """March 7th's curved Astral Express star-ribbon waist bow clasp."""
    # Sweeping C^2 double bow loops + trailing ribbon tails (mirrored L/R)
    bow_top_r = _ribbon_from_centerline(
        [(6.0, 4.0), (28.0, 19.0), (52.0, 16.0), (56.0, 2.0), (44.0, -8.0), (14.0, -4.0)],
        [4.2, 5.4, 5.6, 5.2, 4.6, 3.8],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=4.8),
        n_s=64, n_u=22, name="m7_w_bow",
    )
    tail_r = _ribbon_from_centerline(
        [(10.0, -8.0), (24.0, -19.0), (42.0, -26.0)],
        [4.6, 5.2, 3.6],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=6.8),
        n_s=44, n_u=18, name="m7_w_tail",
    )
    # Center Astral Express faceted 8-point starburst medallion with deep V-groove bezel
    disc = _beveled_poly(_regular_poly(40, 21.0), z_thick=6.2, bevel=1.3, name="m7_w_disc")
    star = make_radial_star_mm(0.0, 0.0, 8, 19.5, 13.5, 7.6, z_base=3.0, z_skirt=5.4, z_valley=7.2, z_apex=10.6)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.2, 10.2, 7.2, 7.2, 4.0, 4.0, z_base=3.5, z_skirt=6.0, z_ridge=9.6, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.9, 3.9, z_base=5.0, z_girdle=8.0, z_apex=11.4)
    pearls_r = union_all([
        make_domed_bead_mm(px, py, 2.4, 2.4, z_base=2.0, z_foot=5.4, z_peak=8.0, n_ang=20, n_rad=7)
        for (px, py) in [(32.0, 12.0), (46.0, 4.0), (28.0, -20.0)]
    ])
    flat = clip_flat_back_mm(mirror_x_union(bow_top_r + tail_r + pearls_r) + disc + star + bez + gem)
    bridges = [(-32.0, 2.0, 16.0, 3.0, 10.0, "y"), (32.0, 2.0, 16.0, 3.0, 10.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=105.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c029_p01_sakura_hairpin_clip() -> mf.Manifold:
    """March 7th's 5-petal sculpted sakura hairpin clip with rear MW_66 clip tunnel."""
    petals = union_all([
        _sculpted_petal(18.5, 12.5, z_foot=2.0, z_peak=6.6, cup_dip=0.14, notch_tip=True, n_s=28, n_u=16).rotate([0.0, 0.0, k * 72.0])
        for k in range(5)
    ])
    pad = mf.Manifold.cylinder(4.8, 10.5, 10.0, circular_segments=32)
    ctr = make_domed_bead_mm(0.0, 0.0, 4.4, 4.4, z_base=2.4, z_foot=5.6, z_peak=8.4, n_ang=24, n_rad=8)
    solid = clip_flat_back_mm(petals + pad + ctr)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(solid)


def _c029_p02_ribbon_drop_finial() -> mf.Manifold:
    """March 7th's Six-Phased Ice crystal teardrop sash finial."""
    pts = np.array([[0.0, 16.0], [-9.5, 2.0], [-7.2, -10.0], [0.0, -18.5], [7.2, -10.0], [9.5, 2.0]], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=5.2, bevel=1.2, name="m7_p2_b")
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 5.8, 10.2, z_base=2.4, z_girdle=5.6, z_apex=8.6)
    eye = make_jump_ring_eyelet(0.0, 18.2, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=32)
    solid = clip_flat_back_mm(base + gem + eye)
    solid = apply_magnet_pocket(solid, 0.0, -1.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c029_p03_express_collar_badge() -> mf.Manifold:
    """March 7th's beveled Astral Express golden-ticket star collar badge."""
    pts = np.array([
        [-16.0, -21.0], [16.0, -21.0], [19.0, -16.0], [19.0, -4.0], [15.5, 0.0], [19.0, 4.0],
        [19.0, 16.0], [16.0, 21.0], [-16.0, 21.0], [-19.0, 16.0], [-19.0, 4.0],
        [-15.5, 0.0], [-19.0, -4.0], [-19.0, -16.0],
    ], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=5.6, bevel=1.2, name="m7_p3_b")
    bay = _chamfered_box(27.0, 31.0, 2.0, bevel=0.45, cx=0.0, cy=0.0, z0=4.2)
    star = make_orthogonal_4pt_star_mm(0.0, 2.0, 10.5, 13.0, 13.0, 3.6, 3.6, z_base=3.4, z_skirt=5.0, z_valley=6.2, z_apex=8.2)
    bar = _chamfered_box(20.0, 2.4, 1.8, bevel=0.35, cx=0.0, cy=-12.5, z0=3.8)
    solid = clip_flat_back_mm((body - bay) + star + bar)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, -13.0, bar_width=3.0, bar_thick=1.3, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.0, axis="x")
    return _ground_manifold(solid)


def _c029_h04_six_phased_ice_chest_brooch() -> mf.Manifold:
    """March 7th's Preservation Six-Phased Ice crystal & ribbon chest brooch."""
    pad = _beveled_poly(_regular_poly(6, 26.0, 29.0, phase_deg=90.0), z_thick=5.8, bevel=1.3, name="m7_ice_pad")
    loop_r = _ribbon_from_centerline(
        [(10.0, 14.0), (28.0, 22.0), (42.0, 8.0), (36.0, -14.0), (14.0, -20.0)],
        [3.4, 4.4, 4.6, 3.8, 3.0],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.6),
        n_s=64, n_u=22, name="m7_ice_lp",
    )
    star = make_radial_star_mm(0.0, 0.0, 6, 28.0, 21.0, 10.0, z_base=2.5, z_skirt=5.2, z_valley=7.2, z_apex=10.6, phase_deg=90.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 16.0, 8.8, 11.4, 5.0, 6.6, z_base=3.0, z_skirt=5.8, z_ridge=9.8, z_groove=6.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.4, z_base=4.8, z_girdle=8.2, z_apex=12.0)
    eye_b = make_jump_ring_eyelet(0.0, -29.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
    solid = clip_flat_back_mm(pad + mirror_x_union(loop_r) + star + bez + gem + eye_b)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 16.0), (0.0, -16.0)])
    return _ground_manifold(solid)


def _c029_p04_boot_star_buckle() -> mf.Manifold:
    """March 7th's beveled Astral Express star boot-strap buckle."""
    body = _chamfered_box(42.0, 30.0, 6.2, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    s_l = _beveled_slot_cutter(5.0, 20.0, 0.0, 6.4, flare=0.7, cx=-12.5, cy=0.0)
    s_r = _beveled_slot_cutter(5.0, 20.0, 0.0, 6.4, flare=0.7, cx=12.5, cy=0.0)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 8.8, 10.2, 10.2, 3.0, 3.0, z_base=3.0, z_skirt=6.0, z_valley=7.2, z_apex=9.2)
    rivets = union_all([make_domed_bead_mm(sx * 17.5, sy * 11.0, 1.8, 1.8, z_base=3.0, z_foot=6.0, z_peak=7.6, n_ang=16, n_rad=5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back_mm((body - s_l - s_r) + star + rivets))


def build_c029_spec() -> dict:
    return {
        "code": "C029",
        "slug": "March_7th",
        "name": "March 7th (Imaginary Hunt & Preservation)",
        "palette": ["#F09BB8", "#5EC2E6"],
        "notes": "Canonical dual-path March 7th kit combining her iconic retro-futuristic Astral Camera belt/neck prop housing (stepped lens barrel, viewfinder, dials & dual strap lugs) with her Xianzhou Hunt pink-blossom & sword hairpin crest, curved Astral Express star-ribbon waist clasp, Six-Phased Ice chest brooch, sakura hairpins, crystal finials, Express collar badge & star boot buckles.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Astral_Retro_Camera_Prop_Housing", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Neck Lanyard / Hip Camera Prop", "mount": "Twin top-corner Ø4.8mm strap lugs + 2x flush Ø8x2mm rear belt magnets + stitch tunnel", "plate_group": "accent",
             "builder": _c029_h01_astral_retro_camera},
            {"id": "H02", "slug": "Hunt_Blossom_Sword_Hairpin_Crest_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False,
             "zone": "Side Hair Crest (Hunt Path)", "mount": "2x Hidden MW_66 10.4mm underside hair-clip bridges", "plate_group": "main",
             "builder": _c029_h02_hunt_blossom_sword_hairpin},
            {"id": "H03", "slug": "Astral_Express_Star_Ribbon_Waist_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Front Waist Sash Clasp", "mount": "2x Hidden 16mm underside belt/sash bridges", "plate_group": "main",
             "builder": _c029_h03_astral_star_ribbon_waist_clasp},
            {"id": "H04", "slug": "Six_Phased_Ice_Crystal_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Chest Bow (Preservation Path)", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + drop eyelet", "plate_group": "accent",
             "builder": _c029_h04_six_phased_ice_chest_brooch},
            {"id": "P01", "slug": "Sakura_Hairpin_Clip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Twin Hair Clips", "mount": "Dead-flat Z=0 MW_66 hair-clip tunnel", "plate_group": "main",
             "builder": _c029_p01_sakura_hairpin_clip},
            {"id": "P02", "slug": "Six_Phased_Ice_Ribbon_Finial", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Ribbon & Sash Tails", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c029_p02_ribbon_drop_finial},
            {"id": "P03", "slug": "Astral_Express_Collar_Badge", "qty": 1, "hero": False, "curved": False, "symmetric": True,
             "zone": "Jacket Collar / Lapel", "mount": "Flush Ø8x2mm rear magnet pocket + stitch tunnel", "plate_group": "main",
             "builder": _c029_p03_express_collar_badge},
            {"id": "P04", "slug": "Astral_Star_Boot_Strap_Buckle", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Boot Ankle Straps (L/R)", "mount": "Twin beveled 20mm strap pass-through slots (no rear cavity needed)", "plate_group": "accent", "check_rear_mount": False,
             "builder": _c029_p04_boot_star_buckle},
        ],
    }


# ===========================================================================
# C030 — MYDEI (Amphoreus — Kremnos Crown Prince)
# ===========================================================================
def _c030_h01_kremnos_spiked_lion_pauldron() -> mf.Manifold:
    """Mydei's curved Kremnos gladiator spiked lion-crest shoulder pauldron."""
    # Bold angular Amphoreus gladiator carapace shell with 5 flared upper spearhead crown spikes!
    shell_pts = _subdivide_polygon(np.array([
        [-58.0, -48.0], [-22.0, -56.0], [0.0, -60.0], [22.0, -56.0], [58.0, -48.0],
        [64.0, -6.0], [56.0, 32.0], [28.0, 50.0], [0.0, 54.0], [-28.0, 50.0],
        [-56.0, 32.0], [-64.0, -6.0],
    ], dtype=np.float64), max_edge=4.0)
    shell = _beveled_poly(shell_pts, z_thick=6.2, bevel=1.5, bot_bevel=0.3, name="my_p_shell")
    # 5 towering faceted gladiator crown spikes radiating from upper shoulder ridge!
    spikes = []
    for deg, r_tip, hw in [(90.0, 74.0, 8.0), (54.0, 72.0, 7.2), (126.0, 72.0, 7.2), (22.0, 70.0, 6.4), (158.0, 70.0, 6.4)]:
        spikes.append(_faceted_radial_spike(38.0, r_tip, deg, base_half_w=hw, z_thick=8.2, z_peak=11.6, z_base=0.0))
    # Overlapping lower gladiator lame with Amphoreus Greek-key meander border bars
    lame = _beveled_poly(
        np.array([[-52.0, -34.0], [0.0, -46.0], [52.0, -34.0], [56.0, -10.0], [0.0, -18.0], [-56.0, -10.0]], dtype=np.float64),
        z_thick=8.0, bevel=1.3, z_base=2.2, bot_bevel=0.0, name="my_p_lame",
    )
    meander_r = union_all([
        _chamfered_box(10.0, 3.2, 2.4, bevel=0.45, cx=12.0 + k * 14.0, cy=-34.0 + k * 2.5, z0=7.2).rotate([0.0, 0.0, 12.0])
        for k in range(3)
    ])
    # Sculpted angular Kremnos War-Lion shield boss (distinct geometric Spartan lion!)
    cy_l = 8.0
    lion_shield = _beveled_poly(_regular_poly(6, 30.0, 32.0, phase_deg=90.0, cx=0.0, cy=cy_l), z_thick=9.8, bevel=1.8, z_base=3.4, bot_bevel=0.0, name="my_lion_sh")
    mane_r = _ribbon_from_centerline(
        [(10.0, cy_l + 26.0), (28.0, cy_l + 18.0), (34.0, cy_l - 2.0), (26.0, cy_l - 22.0), (8.0, cy_l - 30.0)],
        [4.2, 5.0, 5.2, 4.6, 3.6],
        prof_acanthus_blade(z_foot_L=5.2, z_foot_R=5.2, z_peak_fn=12.4),
        n_s=56, n_u=22, name="my_lion_mane",
    )
    # Angular faceted lion brow, dorsal nasal keel, twin bared cheek fangs & crimson crown ruby
    nose_L = [(0.0, cy_l + 18.0), (-7.5, cy_l + 4.0), (-6.2, cy_l - 12.0), (0.0, cy_l - 22.0)]
    nose = clip_flat_back_mm(build_sculpted_ribbon_mm(nose_L, [(-x, y) for x, y in nose_L], prof_baroque_keel(z_foot=8.2, z_peak_fn=15.6, sharpness=0.76), n_s=44, n_u=18, z_base=5.0, name="my_lion_nose"))
    brow_r = _ribbon_from_centerline([(3.0, cy_l + 8.0), (13.0, cy_l + 14.0), (22.0, cy_l + 8.0)], [3.0, 3.8, 2.4], prof_baroque_keel(z_foot=8.8, z_peak_fn=14.8, sharpness=0.74), n_s=32, n_u=14, name="my_lion_brow")
    ruby = make_faceted_diamond_gem_mm(0.0, cy_l + 14.0, 5.4, 8.2, z_base=9.0, z_girdle=13.4, z_apex=16.8)
    fang_r = make_faceted_diamond_gem_mm(9.5, cy_l - 15.0, 3.2, 6.2, z_base=8.0, z_girdle=11.6, z_apex=14.0, rot_deg=-10.0)
    rivets_r = union_all([make_domed_bead_mm(rx, ry, 2.6, 2.6, z_base=4.0, z_foot=7.4, z_peak=10.2, n_ang=18, n_rad=6) for (rx, ry) in [(48.0, 16.0), (50.0, -8.0), (44.0, -30.0)]])

    flat = clip_flat_back_mm(shell + union_all(spikes) + lame + lion_shield + nose + ruby + mirror_x_union(mane_r + brow_r + fang_r + meander_r + rivets_r))
    bridges = [
        (0.0, 26.0, 22.0, 3.2, 11.5, "y"),
        (-38.0, -16.0, 20.0, 3.2, 11.0, "x"),
        (38.0, -16.0, 20.0, 3.2, 11.0, "x"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=84.0, r_vert=122.0, bridge_specs=bridges, max_edge_mm=2.0)


def _c030_h02_crimson_gold_gauntlet_bracer() -> mf.Manifold:
    """Mydei's curved crimson-gold Kremnos gauntleted forearm bracer."""
    shell_pts = _subdivide_polygon(np.array([
        [-40.0, -60.0], [0.0, -66.0], [40.0, -60.0], [46.0, -14.0],
        [50.0, 36.0], [32.0, 58.0], [0.0, 72.0], [-32.0, 58.0], [-50.0, 36.0], [-46.0, -14.0],
    ], dtype=np.float64), max_edge=4.0)
    shell = _beveled_poly(shell_pts, z_thick=5.8, bevel=1.4, bot_bevel=0.3, name="my_br_shell")
    # Towering central spearhead spine ridge peaking toward elbow (+Y)
    sp_L = [(0.0, 68.0), (-11.0, 28.0), (-9.0, -24.0), (0.0, -62.0)]
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(sp_L, [(-x, y) for x, y in sp_L], prof_baroque_keel(z_foot=4.2, z_peak_fn=11.6, sharpness=0.78), n_s=68, n_u=24, z_base=2.0, name="my_br_spine"))
    # Diagonal beveled crimson-gold gladiator chevron ribs flanking spine
    chev_r = union_all([
        _ribbon_from_centerline(
            [(10.0, yc + 12.0), (26.0, yc + 2.0), (42.0, yc - 12.0)],
            [3.8, 4.4, 3.6],
            prof_concave_fluted_band(z_foot=4.0, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.6),
            n_s=44, n_u=18, name=f"my_chev_{k}",
        )
        for k, yc in enumerate((-32.0, 0.0, 32.0))
    ])
    # Embedded crimson crystal diamond bezels down centerline + wrist knuckle beads
    gems = union_all([
        make_faceted_diamond_gem_mm(0.0, gy, 5.2, 8.8, z_base=6.0, z_girdle=10.6, z_apex=13.6)
        for gy in (-26.0, 14.0)
    ])
    studs_r = union_all([make_domed_bead_mm(sx, -54.0, 2.8, 2.8, z_base=3.0, z_foot=6.2, z_peak=9.2, n_ang=18, n_rad=6) for sx in (14.0, 28.0)])
    flat = clip_flat_back_mm(shell + spine + mirror_x_union(chev_r + studs_r) + gems)
    bridges = [(0.0, 30.0, 20.0, 3.2, 11.0, "y"), (0.0, -34.0, 20.0, 3.2, 11.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=55.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c030_h03_kremnos_war_belt_buckle() -> mf.Manifold:
    """Mydei's faceted Kremnos geometric hexagonal-shield war-belt buckle."""
    outer = np.array([
        [-42.0, -32.0], [0.0, -38.0], [42.0, -32.0], [54.0, -14.0],
        [54.0, 14.0], [42.0, 32.0], [0.0, 38.0], [-42.0, 32.0],
        [-54.0, 14.0], [-54.0, -14.0],
    ], dtype=np.float64)
    body = _beveled_poly(outer, z_thick=8.6, bevel=1.8, bot_bevel=0.45, name="my_wb_body")
    slot_r = _beveled_slot_cutter(6.4, 30.0, 0.0, 8.8, flare=0.85, cx=42.5, cy=0.0)
    bay = _beveled_poly(outer * 0.68, z_thick=2.8, bevel=0.6, z_base=6.4, bot_bevel=0.0, name="my_wb_bay")
    # Sculpted Greek spear-cross star + recessed hexagonal bezel + bold crimson crystal!
    rim = _beveled_ring_ribbon(22.0, 22.0, 29.0, 29.0, z_foot=5.2, z_rim=10.2, z_floor=7.8, n_seg=64, name="my_wb_ring")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 28.0, 32.0, 32.0, 8.5, 8.5, z_base=5.0, z_skirt=7.6, z_valley=9.2, z_apex=12.4)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 18.0, 10.2, 12.8, 6.0, 7.6, z_base=5.2, z_skirt=8.0, z_ridge=11.8, z_groove=8.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 7.4, z_base=6.8, z_girdle=10.2, z_apex=13.8)
    # Corner gladiator pyramid studs + fluted wing braces
    brace_r = _ribbon_from_centerline([(24.0, 22.0), (33.0, 14.0), (33.0, -14.0), (24.0, -22.0)], [3.2, 3.8, 3.8, 3.2], prof_baroque_keel(z_foot=5.8, z_peak_fn=10.2, sharpness=0.72), n_s=44, n_u=18, name="my_wb_br")
    studs_r = union_all([make_domed_bead_mm(sx, sy, 2.8, 2.8, z_base=5.0, z_foot=8.2, z_peak=10.8, n_ang=20, n_rad=7) for (sx, sy) in [(30.0, 24.0), (30.0, -24.0), (48.0, 0.0)]])

    solid = clip_flat_back_mm((body - mirror_x_union(slot_r) - bay) + rim + star + bez + gem + mirror_x_union(brace_r + studs_r))
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)], stitches_xy=[(0.0, 16.0), (0.0, -16.0)])
    return _ground_manifold(solid)


def _c030_p01_amphoreus_meander_plate() -> mf.Manifold:
    """Mydei's beveled Amphoreus Greek-key meander harness strap plate."""
    body = _chamfered_box(42.0, 22.0, 5.6, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    bay = _chamfered_box(34.0, 14.0, 1.8, bevel=0.4, cx=0.0, cy=0.0, z0=4.2)
    # Raised geometric Greek meander step bars inside bay
    key_bars = union_all([
        _chamfered_box(30.0, 2.4, 1.8, bevel=0.35, cx=0.0, cy=3.5, z0=3.8),
        _chamfered_box(30.0, 2.4, 1.8, bevel=0.35, cx=0.0, cy=-3.5, z0=3.8),
        _chamfered_box(2.6, 9.0, 1.8, bevel=0.35, cx=-10.0, cy=0.0, z0=3.8),
        _chamfered_box(2.6, 9.0, 1.8, bevel=0.35, cx=0.0, cy=0.0, z0=3.8),
        _chamfered_box(2.6, 9.0, 1.8, bevel=0.35, cx=10.0, cy=0.0, z0=3.8),
    ])
    rivets = union_all([make_domed_bead_mm(sx * 18.2, sy * 8.0, 1.5, 1.5, z_base=3.0, z_foot=5.2, z_peak=6.6, n_ang=16, n_rad=5) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    solid = clip_flat_back_mm((body - bay) + key_bars + rivets)
    solid = apply_recessed_stitch_tunnel(solid, -10.0, 0.0, bar_width=3.0, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="y")
    solid = apply_recessed_stitch_tunnel(solid, 10.0, 0.0, bar_width=3.0, bar_thick=1.3, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="y")
    return _ground_manifold(solid)


def _c030_p02_lion_fang_pendant() -> mf.Manifold:
    """Mydei's sculpted gladiator lion-fang charm with ribbed gold collar cap."""
    fang = _ribbon_from_centerline(
        [(0.0, 14.0), (1.0, 2.0), (0.0, -10.0), (-2.5, -22.0)],
        [7.2, 6.2, 4.0, 1.2],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=7.6, sharpness=0.68),
        n_s=48, n_u=20, name="my_fang",
    )
    cap = _chamfered_box(16.0, 7.2, 8.2, bevel=1.0, cx=0.0, cy=14.0, z0=0.0)
    eye = make_jump_ring_eyelet(0.0, 19.5, outer_r=4.4, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    solid = clip_flat_back_mm(fang + cap + eye)
    solid = apply_magnet_pocket(solid, 0.0, 6.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c030_p03_greave_clip() -> mf.Manifold:
    """Mydei's curved Amphoreus gladiator shin/greave armor crest clip."""
    pts = _subdivide_polygon(np.array([
        [-28.0, -24.0], [0.0, -30.0], [28.0, -24.0], [32.0, 4.0],
        [18.0, 24.0], [0.0, 34.0], [-18.0, 24.0], [-32.0, 4.0],
    ], dtype=np.float64), max_edge=3.5)
    base = _beveled_poly(pts, z_thick=5.4, bevel=1.3, name="my_gr_b")
    sp_L = [(0.0, 31.0), (-6.5, 4.0), (0.0, -27.0)]
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(sp_L, [(-x, y) for x, y in sp_L], prof_baroque_keel(z_foot=3.8, z_peak_fn=9.2, sharpness=0.74), n_s=44, n_u=18, z_base=2.0, name="my_gr_sp"))
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 4.6, 7.6, z_base=5.0, z_girdle=8.4, z_apex=10.8)
    flat = clip_flat_back_mm(base + spine + gem)
    bridges = [(-14.0, 0.0, 14.0, 2.8, 9.5, "x"), (14.0, 0.0, 14.0, 2.8, 9.5, "x")]
    return _wrap_with_clean_bridges(flat, r_horiz=66.0, r_vert=None, bridge_specs=bridges, max_edge_mm=2.0)


def _c030_h04_amphoreus_mantle_clasp() -> mf.Manifold:
    """Mydei's curved crimson-mantle Spartan spearhead shoulder fibula clasp."""
    arch = _ribbon_from_centerline(
        [(-52.0, -10.0), (-26.0, 6.0), (0.0, 12.0), (26.0, 6.0), (52.0, -10.0)],
        [7.0, 11.2, 13.5, 11.2, 7.0],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.4),
        n_s=80, n_u=24, name="my_mn_arch",
    )
    sp_r = _faceted_radial_spike(18.0, 56.0, 16.0, base_half_w=6.2, z_thick=7.6, z_peak=10.2, z_base=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 8.0, 15.5, 20.5, 11.0, 14.5, 6.2, 8.4, z_base=2.2, z_skirt=5.4, z_ridge=10.4, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 8.0, 6.0, 8.2, z_base=4.5, z_girdle=8.4, z_apex=12.4)
    studs_r = union_all([make_domed_bead_mm(px, py, 2.6, 2.6, z_base=2.5, z_foot=6.2, z_peak=8.8, n_ang=18, n_rad=6) for (px, py) in [(26.0, 6.0), (42.0, -4.0)]])
    flat = clip_flat_back_mm(arch + mirror_x_union(sp_r + studs_r) + bez + gem)
    bridges = [(-26.0, 5.0, 16.0, 3.0, 10.5, "y"), (26.0, 5.0, 16.0, 3.0, 10.5, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=90.0, r_vert=135.0, bridge_specs=bridges, max_edge_mm=1.8)


def build_c030_spec() -> dict:
    return {
        "code": "C030",
        "slug": "Mydei",
        "name": "Mydei (Amphoreus — Kremnos Crown Prince)",
        "palette": ["#D9A842", "#9A1F28"],
        "notes": "Canonical Amphoreus Kremnos gladiator kit featuring curved Spiked Lion-Crest Shoulder Pauldron, curved crimson-gold gauntleted forearm bracer, faceted Kremnos geometric war-belt buckle, curved Spartan mantle fibula clasp, Amphoreus meander strap plates, lion-fang pendants & curved greave clips.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Kremnos_Spiked_Lion_Shoulder_Pauldron_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Gladiator Shoulder Pauldron", "mount": "3x Hidden 20-22mm underside harness strap bridges", "plate_group": "main",
             "builder": _c030_h01_kremnos_spiked_lion_pauldron},
            {"id": "H02", "slug": "Crimson_Gold_Gauntlet_Forearm_Bracer_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Forearm Gauntlet Bracers (L/R)", "mount": "2x Hidden 20mm underside forearm strap bridges", "plate_group": "main",
             "builder": _c030_h02_crimson_gold_gauntlet_bracer},
            {"id": "H03", "slug": "Kremnos_Geometric_War_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Gladiator War Belt", "mount": "Twin beveled 30mm belt slots + 2x flush Ø8x2mm magnets + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c030_h03_kremnos_war_belt_buckle},
            {"id": "H04", "slug": "Amphoreus_Mantle_Spearhead_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Crimson Cape Shoulder Clasp", "mount": "2x Hidden 16mm underside cape strap bridges", "plate_group": "main",
             "builder": _c030_h04_amphoreus_mantle_clasp},
            {"id": "P01", "slug": "Amphoreus_Meander_Strap_Plate", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Chest & Waist Harness Straps", "mount": "Twin dead-flat Z=0 recessed sew-in stitch tunnels", "plate_group": "main",
             "builder": _c030_p01_amphoreus_meander_plate},
            {"id": "P02", "slug": "Kremnos_Lion_Fang_Pendant", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Necklace / Belt Trophy Drops", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c030_p02_lion_fang_pendant},
            {"id": "P03", "slug": "Gladiator_Greave_Clip_Curved", "qty": 2, "hero": False, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Shin Greave Guards (L/R)", "mount": "2x Hidden 14mm underside elastic strap bridges", "plate_group": "accent",
             "builder": _c030_p03_greave_clip},
        ],
    }


# ===========================================================================
# C031 — JIAOQIU (Xianzhou Yaoqing Healer)
# ===========================================================================
def _c031_h01_folding_fan_pivot_crest() -> mf.Manifold:
    """Jiaoqiu's ornate Yaoqing open folding-fan pivot clasp & jade tassel crest."""
    # 7 radial sculpted folding-fan blades fanning gracefully from -60 to +60 deg above pivot (0, -14)
    cy_p = -14.0
    ribs = []
    for k, deg in enumerate(np.linspace(-60.0, 60.0, 7)):
        L = 50.0 - 3.5 * abs(k - 3)
        rib = _sculpted_petal(L, 12.2, z_foot=2.0, z_peak=7.0 if k % 2 == 0 else 6.2, cup_dip=0.18, n_s=34, n_u=18)
        ribs.append(rib.rotate([0.0, 0.0, float(deg)]).translate([0.0, cy_p, 0.0]))
    # Sweeping C^2 concave-fluted cloud arch connecting the outer fan blade tips seamlessly
    ang_a = np.linspace(math.radians(30.0), math.radians(150.0), 13)
    arch_pts = [(42.5 * math.cos(a), cy_p + 42.5 * math.sin(a)) for a in ang_a]
    arch = _ribbon_from_centerline(
        arch_pts, [3.6] * len(arch_pts),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.6),
        n_s=72, n_u=22, name="jq_fan_arch",
    )
    # Central carved Yaoqing Bi-disc jade ring bezel + faceted medicinal-flame gem over pivot
    pad = _beveled_poly(_regular_poly(32, 22.0, 19.0, cx=0.0, cy=cy_p + 12.0), z_thick=5.8, bevel=1.2, name="jq_fan_pad")
    ring = _beveled_ring_ribbon(10.0, 10.0, 16.5, 16.5, z_foot=3.2, z_rim=8.6, z_floor=6.2, n_seg=60, cx=0.0, cy=cy_p + 13.0, name="jq_fan_ring")
    gem = make_faceted_diamond_gem_mm(0.0, cy_p + 13.0, 6.2, 8.4, z_base=4.0, z_girdle=7.8, z_apex=11.4)
    # Lower pivot bolster + 3 hanging jade-tassel eyelets
    eyelets = union_all([
        make_jump_ring_eyelet(ex, cy_p - 6.0 + (2.5 if ex != 0.0 else 0.0), outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
        for ex in (-14.0, 0.0, 14.0)
    ])
    beads = union_all([
        make_domed_bead_mm(42.5 * math.cos(math.radians(d)), cy_p + 42.5 * math.sin(math.radians(d)), 2.5, 2.5, z_base=3.0, z_foot=6.8, z_peak=9.2, n_ang=18, n_rad=6)
        for d in (40.0, 65.0, 90.0, 115.0, 140.0)
    ])

    solid = clip_flat_back_mm(union_all(ribs) + arch + pad + ring + gem + eyelets + beads)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, cy_p + 14.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, cy_p + 14.0, 8.2)],
        stitches_xy=[(-14.0, cy_p + 28.0), (14.0, cy_p + 28.0)],
    )
    return _ground_manifold(solid)


def _c031_h02_medicinal_gourd_lapel_brooch() -> mf.Manifold:
    """Jiaoqiu's carved Xianzhou medicinal-gourd (hulu) & auspicious cloud lapel brooch."""
    # Smoothly sculpted double-bulb hulu medicinal gourd lobes
    bot_bulb = make_domed_bead_mm(0.0, -14.0, 21.5, 22.5, z_base=0.0, z_foot=3.2, z_peak=11.2, n_ang=48, n_rad=14)
    top_bulb = make_domed_bead_mm(0.0, 15.5, 14.5, 15.5, z_base=0.0, z_foot=3.2, z_peak=10.2, n_ang=40, n_rad=12)
    neck_cap = _beveled_poly(
        np.array([[-7.5, 28.0], [7.5, 28.0], [9.0, 35.0], [-9.0, 35.0]], dtype=np.float64),
        z_thick=7.2, bevel=1.2, name="jq_grd_cap",
    )
    # Fluted golden sash cinching the gourd waist + twin sweeping auspicious cloud curls!
    waist = _ribbon_from_centerline(
        [(-28.0, 6.0), (-14.0, 2.0), (0.0, 1.5), (14.0, 2.0), (28.0, 6.0)],
        [3.6, 4.4, 4.8, 4.4, 3.6],
        prof_concave_fluted_band(z_foot=3.2, z_rim_in=10.8, z_rim_out=11.0, z_floor=8.4),
        n_s=64, n_u=22, name="jq_grd_waist",
    )
    cloud_r = _sculpted_cloud_curl(16.0, -16.0, scale=1.05, flip_x=False, z_foot=2.0, z_peak=7.6)
    # Deep V-groove jade herbal medallion bezel on lower gourd belly
    bez = make_beveled_diamond_bezel_mm(0.0, -14.0, 12.0, 13.5, 8.6, 9.8, 5.0, 5.8, z_base=5.0, z_skirt=8.0, z_ridge=12.4, z_groove=9.0)
    gem = make_faceted_diamond_gem_mm(0.0, -14.0, 4.8, 5.6, z_base=7.2, z_girdle=10.4, z_apex=13.6)
    top_star = make_orthogonal_4pt_star_mm(0.0, 15.5, 7.2, 8.6, 8.6, 2.4, 2.4, z_base=5.5, z_skirt=8.0, z_valley=9.6, z_apex=12.0)
    e_top = make_jump_ring_eyelet(0.0, 38.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)
    e_bot = make_jump_ring_eyelet(0.0, -39.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)

    solid = clip_flat_back_mm(bot_bulb + top_bulb + neck_cap + waist + mirror_x_union(cloud_r) + bez + gem + top_star + e_top + e_bot)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, -12.0), brooch_len=26.0, brooch_axis="x",
        magnets_xy=[(0.0, -12.0, 8.2), (0.0, 15.0, 6.2)],
        stitches_xy=[(0.0, 2.0)],
    )
    return _ground_manifold(solid)


def _c031_h03_curved_silk_robe_waist_medallion() -> mf.Manifold:
    """Jiaoqiu's curved Xianzhou silk-robe waist medallion with herbal 4-petal crest."""
    # Contoured interlocking cloud-scroll sash arch
    band = _ribbon_from_centerline(
        [(-56.0, -6.0), (-30.0, 8.0), (0.0, 12.0), (30.0, 8.0), (56.0, -6.0)],
        [6.5, 9.5, 11.5, 9.5, 6.5],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=4.8),
        n_s=84, n_u=24, name="jq_w_band",
    )
    cloud_r = _sculpted_cloud_curl(26.0, -16.0, scale=1.08, flip_x=False, z_foot=2.0, z_peak=7.2)
    # Central octagonal jade apothecary plaque + 4 sculpted herbal blossom petals!
    oct_p = _beveled_poly(_regular_poly(8, 24.0, 24.0, phase_deg=22.5), z_thick=6.4, bevel=1.4, name="jq_w_oct")
    petals = union_all([
        _sculpted_petal(18.5, 11.5, z_foot=3.6, z_peak=8.8, cup_dip=0.16, n_s=28, n_u=16).rotate([0.0, 0.0, k * 90.0 + 45.0])
        for k in range(4)
    ])
    ctr = make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=3.8, z_foot=7.2, z_peak=10.6, n_ang=28, n_rad=9)
    ring_r = make_jump_ring_eyelet(48.0, -14.0, outer_r=6.4, hole_r=3.2, z_base=0.0, z_top=5.2, bevel=0.8, n_seg=36)
    flat = clip_flat_back_mm(band + mirror_x_union(cloud_r + ring_r) + oct_p + petals + ctr)
    bridges = [(-30.0, 6.0, 16.0, 3.0, 10.0, "y"), (30.0, 6.0, 16.0, 3.0, 10.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=110.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c031_p01_cloud_collar_frog() -> mf.Manifold:
    """Jiaoqiu's Xianzhou auspicious cloud-knot collar frog clasp with pinch-clip slot."""
    c_r = _sculpted_cloud_curl(2.0, -8.0, scale=0.85, flip_x=False, z_foot=2.0, z_peak=6.2)
    pad = _beveled_poly(_regular_poly(6, 15.0, 12.0, phase_deg=0.0), z_thick=5.2, bevel=1.1, name="jq_p1_pad")
    bead = make_domed_bead_mm(0.0, 1.0, 4.4, 4.4, z_base=2.5, z_foot=5.2, z_peak=7.6, n_ang=24, n_rad=8)
    solid = clip_flat_back_mm(pad + mirror_x_union(c_r) + bead)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c031_p02_brass_spice_bell() -> mf.Manifold:
    """Jiaoqiu's fluted octagonal apothecary brass spice-bell tassel drop."""
    dome = make_domed_bead_mm(0.0, 1.0, 11.2, 12.5, z_base=0.0, z_foot=2.6, z_peak=7.2, n_ang=32, n_rad=10)
    flange = _beveled_poly(_regular_poly(8, 12.5, 11.0, phase_deg=22.5, cy=-4.0), z_thick=5.2, bevel=1.1, name="jq_p2_fl")
    e_top = make_jump_ring_eyelet(0.0, 15.8, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=30)
    e_bot = make_jump_ring_eyelet(0.0, -16.8, outer_r=3.6, hole_r=1.7, z_base=0.0, z_top=3.8, bevel=0.55, n_seg=28)
    solid = clip_flat_back_mm(dome + flange + e_top + e_bot)
    solid = apply_magnet_pocket(solid, 0.0, -1.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c031_p03_yaoqing_sleeve_pin() -> mf.Manifold:
    """Jiaoqiu's 4-petal Yaoqing herbal-blossom sleeve cuff clasp."""
    petals = union_all([
        _sculpted_petal(15.5, 10.5, z_foot=2.0, z_peak=6.0, cup_dip=0.14, n_s=26, n_u=16).rotate([0.0, 0.0, k * 90.0 + 45.0])
        for k in range(4)
    ])
    pad = mf.Manifold.cylinder(4.8, 9.8, 9.4, circular_segments=28)
    ctr = make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=2.5, z_foot=5.2, z_peak=7.8, n_ang=22, n_rad=7)
    solid = clip_flat_back_mm(petals + pad + ctr)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c031_h04_yaoqing_back_sash_knot() -> mf.Manifold:
    """Jiaoqiu's Yaoqing apothecary jade-knot & floral cloud back-sash clasp."""
    pad = _beveled_poly(_regular_poly(6, 26.0, 23.0, phase_deg=0.0), z_thick=5.8, bevel=1.3, name="jq_bk_pad")
    cloud_r = _sculpted_cloud_curl(18.0, -14.0, scale=1.15, flip_x=False, z_foot=2.0, z_peak=7.6)
    knot_ring = _beveled_ring_ribbon(12.0, 12.0, 19.0, 19.0, z_foot=3.2, z_rim=8.4, z_floor=6.0, n_seg=64, name="jq_bk_ring")
    petals = union_all([_sculpted_petal(16.0, 10.2, z_foot=3.5, z_peak=8.8, cup_dip=0.14, n_s=26, n_u=16).rotate([0.0, 0.0, k * 90.0]) for k in range(4)])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.2, z_base=4.5, z_girdle=8.0, z_apex=11.4)
    solid = clip_flat_back_mm(pad + mirror_x_union(cloud_r) + knot_ring + petals + gem)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 15.0), (0.0, -15.0)])
    return _ground_manifold(solid)


def _c031_p04_yaoqing_coat_hem_plaque() -> mf.Manifold:
    """Jiaoqiu's octagonal Yaoqing carved jade coat-hem weight plaque."""
    base = _beveled_poly(_regular_poly(8, 21.0, 23.0, phase_deg=22.5), z_thick=5.4, bevel=1.2, name="jq_p4_b")
    ring = _beveled_ring_ribbon(10.0, 10.0, 15.0, 15.0, z_foot=3.2, z_rim=7.4, z_floor=5.4, n_seg=48, name="jq_p4_r")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.8, z_base=3.4, z_girdle=6.4, z_apex=9.2)
    solid = clip_flat_back_mm(base + ring + gem)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c031_spec() -> dict:
    return {
        "code": "C031",
        "slug": "Jiaoqiu",
        "name": "Jiaoqiu (Xianzhou Yaoqing Healer)",
        "palette": ["#D8AC52", "#2C6B74"],
        "notes": "Canonical Xianzhou Yaoqing Healer kit with open folding-fan pivot clasp & jade tassel crest, carved double-bulb medicinal-gourd lapel brooch, curved Xianzhou silk-robe waist medallion, back-sash jade knot clasp, cloud collar frogs, brass spice-bell drops, herbal sleeve pins & jade coat-hem plaques. Organic plush Foxian ears & tail cleanly flagged for soft-craft.",
        "flagged": [
            {
                "name": "Fluffy Pink Foxian Ears & Tail (Soft-Craft Plush)",
                "print_qty": 1,
                "ref_file": "01_jiaoqiu_dokidoki_sr_gallery.jpg",
                "reason": "Organic plush faux-fur Foxian ears and fluffy pink-gradient tail — excluded from rigid parametric CAD for authentic cosplay realism (0 Tripo).",
                "crop_frac": (0.28, 0.04, 0.72, 0.52),
            }
        ],
        "parts": [
            {"id": "H01", "slug": "Yaoqing_Folding_Fan_Pivot_Tassel_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Waist / Fan Sash Pendant", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + 3x tassel eyelets", "plate_group": "main",
             "builder": _c031_h01_folding_fan_pivot_crest},
            {"id": "H02", "slug": "Medicinal_Gourd_Cloud_Lapel_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Robe Chest / Lapel Clasp", "mount": "26mm brooch pin bay + Ø8x2mm & Ø6x2mm magnets + stitch tunnel + top/bottom eyelets", "plate_group": "accent",
             "builder": _c031_h02_medicinal_gourd_lapel_brooch},
            {"id": "H03", "slug": "Xianzhou_Silk_Robe_Waist_Medallion_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Front Waist Sash", "mount": "2x Hidden 16mm underside sash bridges + flanking brass chain rings", "plate_group": "main",
             "builder": _c031_h03_curved_silk_robe_waist_medallion},
            {"id": "H04", "slug": "Yaoqing_Back_Sash_Jade_Knot_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Back Waist Sash Bridge", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c031_h04_yaoqing_back_sash_knot},
            {"id": "P01", "slug": "Cloud_Collar_Frog_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Robe Collar Lapels (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c031_p01_cloud_collar_frog},
            {"id": "P02", "slug": "Brass_Spice_Bell_Drop", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Fan & Sash Tassels", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c031_p02_brass_spice_bell},
            {"id": "P03", "slug": "Yaoqing_Herbal_Sleeve_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Wide Robe Cuffs (L/R)", "mount": "Dead-flat Z=0 recessed sew-in stitch tunnel", "plate_group": "accent",
             "builder": _c031_p03_yaoqing_sleeve_pin},
            {"id": "P04", "slug": "Yaoqing_Jade_Coat_Hem_Plaque", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Robe Skirt Hem Weights (L/R)", "mount": "Flush Ø8x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c031_p04_yaoqing_coat_hem_plaque},
        ],
    }


# ===========================================================================
# C032 — YUNLI (Xianzhou Zhuming)
# ===========================================================================
def _c032_h01_floral_cloud_hairband_crest() -> mf.Manifold:
    """Yunli's curved Zhuming Forgemaster floral-cloud hairband crown crest."""
    xs = np.linspace(-74.0, 74.0, 17)
    ys = 12.0 * np.cos(0.5 * math.pi * xs / 74.0)
    hw = 5.2 - 1.5 * np.abs(xs / 74.0)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw]),
            np.column_stack([xs, ys + hw]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=5.8, z_floor=4.0),
            n_s=96, n_u=24, z_base=-1.0, name="yl_hb_band",
        )
    )
    # Central blooming 6-petal Zhuming camellia/lotus crest at (0, 22)
    cy_f = 22.0
    blossom = union_all([
        _sculpted_petal(20.5, 13.0, z_foot=2.0, z_peak=7.8, cup_dip=0.18, n_s=30, n_u=18)
        .rotate([0.0, 0.0, k * 60.0]).translate([0.0, cy_f, 0.0])
        for k in range(6)
    ])
    stamen = make_domed_bead_mm(0.0, cy_f, 5.8, 5.8, z_base=2.5, z_foot=6.4, z_peak=9.8, n_ang=28, n_rad=9)
    # Flanking auspicious forge-cloud scrolls + upward-swept gold feather-leaf blades!
    cloud_r = _sculpted_cloud_curl(18.0, 8.0, scale=1.08, flip_x=False, z_foot=2.0, z_peak=7.2)
    blade_r = _ribbon_from_centerline(
        [(30.0, 10.0), (48.0, 16.0), (66.0, 26.0)],
        [4.2, 3.8, 1.4],
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=7.0),
        n_s=44, n_u=18, name="yl_hb_blade",
    )
    stem = _beveled_bar_2d((0.0, 10.0), (0.0, cy_f), width=6.2, z_thick=5.8, bevel=0.8)
    dew_r = union_all([make_domed_bead_mm(px, py, 2.5, 2.5, z_base=1.5, z_foot=4.8, z_peak=7.6, n_ang=18, n_rad=6) for (px, py) in [(24.0, 11.0), (46.0, 8.0), (62.0, 4.0)]])

    flat = clip_flat_back_mm(band + blossom + stamen + stem + mirror_x_union(cloud_r + blade_r + dew_r))
    bridges = [
        (0.0, 12.0, 10.4, 2.6, 8.8, "y"),
        (-48.0, 6.2, 10.4, 2.6, 8.8, "y"),
        (48.0, 6.2, 10.4, 2.6, 8.8, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=80.5, r_vert=132.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c032_h02_sword_bell_waist_medallion() -> mf.Manifold:
    """Yunli's sculpted Zhuming sword-bell waist tassel medallion."""
    # Ornate Jian-sword crossguard silhouette cradling a resonant bronze temple-bell centerpiece!
    guard = _ribbon_from_centerline(
        [(-40.0, 16.0), (-22.0, 12.0), (0.0, 18.0), (22.0, 12.0), (40.0, 16.0)],
        [3.6, 5.4, 6.8, 5.4, 3.6],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.0),
        n_s=72, n_u=22, name="yl_sb_guard",
    )
    # Sweeping lower sash-scroll wings cradling the bell body
    wing_r = _ribbon_from_centerline(
        [(16.0, 12.0), (34.0, -4.0), (28.0, -24.0), (12.0, -32.0)],
        [3.2, 4.0, 3.6, 2.4],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.6),
        n_s=56, n_u=20, name="yl_sb_wing",
    )
    # Sculpted domed Zhuming bronze temple-bell body with horizontal decorative sound ribs!
    bell_pts = _subdivide_polygon(np.array([
        [-16.0, 14.0], [16.0, 14.0], [22.0, -14.0], [26.0, -28.0],
        [12.0, -33.0], [0.0, -29.0], [-12.0, -33.0], [-26.0, -28.0], [-22.0, -14.0],
    ], dtype=np.float64), max_edge=3.0)
    bell = _beveled_poly(bell_pts, z_thick=8.2, bevel=1.8, center_peak_add=1.2, name="yl_sb_bell")
    ribs = union_all([
        _chamfered_box(34.0 + k * 4.5, 2.8, 2.4, bevel=0.45, cx=0.0, cy=3.0 - k * 11.0, z0=7.6) for k in range(3)
    ])
    # Sword-hilt finial at top (+Y) + V-groove teal forge gem + 3 bottom tassel eyelets
    hilt = _beveled_poly(np.array([[-5.5, 16.0], [5.5, 16.0], [7.2, 34.0], [0.0, 42.0], [-7.2, 34.0]], dtype=np.float64), z_thick=7.4, bevel=1.3, name="yl_sb_hilt")
    bez = make_beveled_diamond_bezel_mm(0.0, -8.0, 11.5, 14.0, 8.2, 10.0, 4.6, 5.8, z_base=4.5, z_skirt=7.6, z_ridge=11.4, z_groove=8.2)
    gem = make_faceted_diamond_gem_mm(0.0, -8.0, 4.4, 5.6, z_base=6.5, z_girdle=9.4, z_apex=12.6)
    eyelets = union_all([
        make_jump_ring_eyelet(ex, -35.5 + (3.0 if ex == 0.0 else 0.0), outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
        for ex in (-16.0, 0.0, 16.0)
    ])
    e_top = make_jump_ring_eyelet(0.0, 45.0, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=32)

    solid = clip_flat_back_mm(guard + mirror_x_union(wing_r) + bell + ribs + hilt + bez + gem + eyelets + e_top)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, -8.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, -8.0, 8.2)],
        stitches_xy=[(0.0, 10.0), (0.0, -24.0)],
    )
    return _ground_manifold(solid)


def _c032_h03_curved_arm_ring_clasp() -> mf.Manifold:
    """Yunli's curved golden upper-arm ring & ribbon blossom clasp."""
    band = _ribbon_from_centerline(
        [(-44.0, 0.0), (-22.0, 0.0), (0.0, 0.0), (22.0, 0.0), (44.0, 0.0)],
        [7.0, 9.2, 11.5, 9.2, 7.0],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.4),
        n_s=72, n_u=22, name="yl_arm_b",
    )
    cloud_r = _sculpted_cloud_curl(12.0, -10.0, scale=0.88, flip_x=False, z_foot=2.0, z_peak=6.8)
    petals = union_all([
        _sculpted_petal(16.0, 10.0, z_foot=3.0, z_peak=7.8, cup_dip=0.14, n_s=26, n_u=16).rotate([0.0, 0.0, k * 90.0])
        for k in range(4)
    ])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.8, z_base=4.2, z_girdle=7.6, z_apex=10.4)
    eye_r = make_jump_ring_eyelet(34.0, -12.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=28)
    flat = clip_flat_back_mm(band + mirror_x_union(cloud_r + eye_r) + petals + gem)
    bridges = [(-22.0, 0.0, 14.0, 2.8, 9.5, "y"), (22.0, 0.0, 14.0, 2.8, 9.5, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=48.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c032_p01_cloud_flower_hairclip() -> mf.Manifold:
    """Yunli's 5-petal Zhuming cloud-flower hairpin with MW_66 hair-clip tunnel."""
    petals = union_all([
        _sculpted_petal(17.5, 11.5, z_foot=2.0, z_peak=6.6, cup_dip=0.16, n_s=26, n_u=16).rotate([0.0, 0.0, k * 72.0])
        for k in range(5)
    ])
    pad = mf.Manifold.cylinder(4.8, 10.5, 10.0, circular_segments=32)
    ctr = make_domed_bead_mm(0.0, 0.0, 4.6, 4.6, z_base=2.5, z_foot=5.8, z_peak=8.6, n_ang=24, n_rad=8)
    solid = clip_flat_back_mm(petals + pad + ctr)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(solid)


def _c032_p02_ankle_bell_drop() -> mf.Manifold:
    """Yunli's ribbed spherical-domed bronze barefoot/anklet bell drop."""
    dome = make_domed_bead_mm(0.0, 0.0, 12.2, 12.2, z_base=0.0, z_foot=2.8, z_peak=8.2, n_ang=36, n_rad=12)
    band = _chamfered_box(24.8, 3.2, 4.2, bevel=0.5, cx=0.0, cy=0.0, z0=4.2)
    slit = _chamfered_box(14.0, 2.2, 2.4, bevel=0.35, cx=0.0, cy=-5.5, z0=5.8)
    eye = make_jump_ring_eyelet(0.0, 14.2, outer_r=4.4, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=32)
    solid = clip_flat_back_mm((dome + band - slit) + eye)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c032_p03_forge_sash_stud() -> mf.Manifold:
    """Yunli's diamond-cloud hammered bronze sash stud with flush stitch tunnel."""
    base = _beveled_poly(np.array([[0.0, 16.0], [-14.0, 0.0], [0.0, -16.0], [14.0, 0.0]], dtype=np.float64), z_thick=5.0, bevel=1.2, name="yl_p3_b")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 11.8, 7.2, 8.2, 4.0, 4.6, z_base=2.0, z_skirt=4.6, z_ridge=7.2, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 4.4, z_base=3.2, z_girdle=5.8, z_apex=8.2)
    rivets = union_all([
        make_domed_bead_mm(px, py, 1.8, 1.8, z_base=2.0, z_foot=4.8, z_peak=6.6, n_ang=16, n_rad=5)
        for (px, py) in [(0.0, 12.2), (0.0, -12.2), (10.6, 0.0), (-10.6, 0.0)]
    ])
    solid = clip_flat_back_mm(base + bez + gem + rivets)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c032_h04_zhuming_chest_collar_clasp() -> mf.Manifold:
    """Yunli's Zhuming forged-cloud & floral chest halter clasp."""
    pad = _beveled_poly(_regular_poly(8, 25.0, 22.0, phase_deg=22.5), z_thick=5.8, bevel=1.3, name="yl_ch_pad")
    cloud_r = _sculpted_cloud_curl(18.0, -14.0, scale=1.12, flip_x=False, z_foot=2.0, z_peak=7.6)
    blossom = union_all([_sculpted_petal(20.0, 12.2, z_foot=3.2, z_peak=8.6, cup_dip=0.16, n_s=28, n_u=16).rotate([0.0, 0.0, k * 72.0]) for k in range(5)])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.2, z_base=4.5, z_girdle=8.2, z_apex=11.6)
    eye_b = make_jump_ring_eyelet(0.0, -23.5, outer_r=4.4, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
    solid = clip_flat_back_mm(pad + mirror_x_union(cloud_r) + blossom + gem + eye_b)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 14.0), (0.0, -14.0)])
    return _ground_manifold(solid)


def _c032_h05_zhuming_waist_guard_plate() -> mf.Manifold:
    """Yunli's curved Zhuming forged-bronze side waist tasset guard plate."""
    shell = _beveled_poly(
        _subdivide_polygon(np.array([
            [-50.0, -28.0], [-22.0, -38.0], [0.0, -44.0], [22.0, -38.0], [50.0, -28.0],
            [54.0, 14.0], [34.0, 32.0], [0.0, 38.0], [-34.0, 32.0], [-54.0, 14.0],
        ], dtype=np.float64), max_edge=3.8),
        z_thick=5.8, bevel=1.4, bot_bevel=0.3, name="yl_wg_sh",
    )
    cloud_r = _sculpted_cloud_curl(20.0, -18.0, scale=1.05, flip_x=False, z_foot=3.2, z_peak=8.4)
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 16.5, 21.0, 11.5, 14.8, 6.4, 8.4, z_base=2.6, z_skirt=5.4, z_ridge=10.0, z_groove=6.6)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.2, 8.2, z_base=4.5, z_girdle=8.0, z_apex=11.8)
    flat = clip_flat_back_mm(shell + mirror_x_union(cloud_r) + bez + gem)
    bridges = [(-26.0, 0.0, 16.0, 3.0, 10.5, "y"), (26.0, 0.0, 16.0, 3.0, 10.5, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=102.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c032_p04_zhuming_ribbon_ring() -> mf.Manifold:
    """Yunli's fluted golden Zhuming hair-ribbon cinch ring."""
    ring = _beveled_ring_ribbon(10.0, 10.0, 17.5, 17.5, z_foot=2.0, z_rim=6.8, z_floor=4.8, n_seg=48, name="yl_p4_r")
    petals = union_all([_sculpted_petal(11.0, 7.2, z_foot=2.5, z_peak=7.2, cup_dip=0.14, n_s=20, n_u=14).rotate([0.0, 0.0, deg]).translate([0.0, 14.0, 0.0]) for deg in (-32.0, 0.0, 32.0)])
    return _ground_manifold(clip_flat_back_mm(ring + petals))


def _c032_p05_zhuming_skirt_hem_plaque() -> mf.Manifold:
    """Yunli's carved Zhuming forge-cloud skirt hem weight plaque."""
    base = _beveled_poly(_regular_poly(6, 23.0, 25.0, phase_deg=90.0), z_thick=5.4, bevel=1.3, name="yl_p5_b")
    petals = union_all([_sculpted_petal(17.5, 10.5, z_foot=3.0, z_peak=7.8, cup_dip=0.14, n_s=24, n_u=14).rotate([0.0, 0.0, k * 60.0]) for k in range(6)])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.0, z_base=3.8, z_girdle=7.0, z_apex=9.8)
    solid = clip_flat_back_mm(base + petals + gem)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c032_spec() -> dict:
    return {
        "code": "C032",
        "slug": "Yunli",
        "name": "Yunli (Xianzhou Zhuming)",
        "palette": ["#E0B654", "#1F8278"],
        "notes": "Canonical Xianzhou Zhuming Forgemaster kit featuring curved Floral-Cloud Hairband Crest, sculpted Sword-Bell Waist Tassel Medallion, curved golden arm-ring & ribbon clasps, forged-cloud chest collar clasp, curved waist tasset plate, cloud-flower hairclips, ankle bell drops, forge-gold sash studs & ribbon cinch rings.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Zhuming_Floral_Cloud_Hairband_Crest_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Crown / Forehead Hairband", "mount": "3x Hidden MW_66 10.4mm underside hair-clip bridges", "plate_group": "main",
             "builder": _c032_h01_floral_cloud_hairband_crest},
            {"id": "H02", "slug": "Sword_Bell_Waist_Tassel_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Front Waist Sash", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + 4x tassel/belt eyelets", "plate_group": "main",
             "builder": _c032_h02_sword_bell_waist_medallion},
            {"id": "H03", "slug": "Golden_Arm_Ring_Ribbon_Clasp_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Upper Arm / Wrist Rings (L/R)", "mount": "2x Hidden 14mm underside elastic bridges + ribbon eyelets", "plate_group": "main",
             "builder": _c032_h03_curved_arm_ring_clasp},
            {"id": "H04", "slug": "Zhuming_Forged_Cloud_Chest_Collar_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Center Halter Neckline", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + tassel eyelet", "plate_group": "accent",
             "builder": _c032_h04_zhuming_chest_collar_clasp},
            {"id": "H05", "slug": "Zhuming_Waist_Tasset_Guard_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Side Hip Skirt Tassets (L/R)", "mount": "2x Hidden 16mm underside waist strap bridges", "plate_group": "main",
             "builder": _c032_h05_zhuming_waist_guard_plate},
            {"id": "P01", "slug": "Cloud_Flower_Hairclip", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Side Hair Clips", "mount": "Dead-flat Z=0 MW_66 hair-clip tunnel", "plate_group": "accent",
             "builder": _c032_p01_cloud_flower_hairclip},
            {"id": "P02", "slug": "Zhuming_Ankle_Bell_Drop", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Ankle & Ribbon Bells", "mount": "Top eyelet + flush Ø6x2mm rear magnet pocket", "plate_group": "main",
             "builder": _c032_p02_ankle_bell_drop},
            {"id": "P03", "slug": "Forge_Gold_Sash_Stud", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sash & Tunic Trim", "mount": "Dead-flat Z=0 recessed sew-in stitch tunnel", "plate_group": "accent",
             "builder": _c032_p03_forge_sash_stud},
            {"id": "P04", "slug": "Zhuming_Ribbon_Cinch_Ring", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Sleeve & Hair Ribbon Cinches", "mount": "Open pass-through ribbon cinch ring", "plate_group": "main", "check_rear_mount": False,
             "builder": _c032_p04_zhuming_ribbon_ring},
            {"id": "P05", "slug": "Zhuming_Skirt_Hem_Weight_Plaque", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Skirt Hem Trim Weights (L/R)", "mount": "Flush Ø8x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c032_p05_zhuming_skirt_hem_plaque},
        ],
    }


# ===========================================================================
# C033 — FU XUAN (Divination Commission Master)
# ===========================================================================
def _c033_h01_omniscia_third_eye_crest() -> mf.Manifold:
    """Fu Xuan's ergonomic brow-contoured Omniscia Third-Eye Forehead Jewel Crest."""
    # Delicate golden lotus-scroll filigree brow wings cradling the iconic Third Eye!
    wing_up_r = _ribbon_from_centerline(
        [(10.0, 12.0), (24.0, 16.0), (38.0, 10.0), (44.0, 2.0)],
        [3.0, 3.4, 2.8, 1.8],
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.2),
        n_s=52, n_u=18, name="fx_eye_up",
    )
    wing_lo_r = _ribbon_from_centerline(
        [(10.0, -8.0), (24.0, -13.0), (38.0, -7.0), (44.0, 0.0)],
        [2.8, 3.2, 2.6, 1.8],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.66),
        n_s=48, n_u=18, name="fx_eye_lo",
    )
    # Iconic Omniscia Almond Third-Eye bezel with stepped radiating eyelash spikes & proud diamond gem!
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ex_o = 22.0 * np.cos(ang)
    ey_o = 13.5 * np.sin(ang) * (0.76 + 0.24 * np.abs(np.sin(ang)))
    ex_i = 14.5 * np.cos(ang)
    ey_i = 8.4 * np.sin(ang) * (0.76 + 0.24 * np.abs(np.sin(ang)))
    eye_o = _ensure_ccw(np.column_stack([ex_o, ey_o]))
    eye_i = _ensure_ccw(np.column_stack([ex_i, ey_i]))
    eye_pad = _beveled_poly(eye_o, z_thick=4.8, bevel=1.0, name="fx_eye_pad")
    eye_ring = make_beveled_frame_ring(eye_o, 0.5 * (eye_o + eye_i), eye_i, z_base=2.0, z_outer_lip=4.8, z_ridge=8.2, z_inner_lip=4.6, name="fx_eye_ring")
    iris = make_domed_bead_mm(0.0, 0.0, 12.0, 7.6, z_base=2.5, z_foot=4.6, z_peak=7.6, n_ang=32, n_rad=9)
    pupil = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 7.8, z_base=4.2, z_girdle=7.4, z_apex=10.8)
    # Radiating upper & lower divination crown spikes (5 above, 3 below)
    rays = []
    for deg, r_tip, hw in [(90.0, 26.5, 4.2), (62.0, 24.0, 3.2), (118.0, 24.0, 3.2), (270.0, 24.0, 4.0), (242.0, 21.0, 3.0), (298.0, 21.0, 3.0)]:
        rays.append(_faceted_radial_spike(11.0, r_tip, deg, base_half_w=hw, z_thick=5.8, z_peak=7.8, z_base=0.0))
    pearls_r = union_all([make_domed_bead_mm(px, py, 2.2, 2.2, z_base=1.0, z_foot=4.4, z_peak=6.8, n_ang=18, n_rad=6) for (px, py) in [(26.0, 1.0), (35.0, 1.0)]])

    flat = clip_flat_back_mm(eye_pad + eye_ring + iris + pupil + union_all(rays) + mirror_x_union(wing_up_r + wing_lo_r + pearls_r))
    bridges = [(-28.0, 1.0, 10.4, 2.6, 8.2, "y"), (28.0, 1.0, 10.4, 2.6, 8.2, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=77.0, r_vert=120.0, bridge_specs=bridges, max_edge_mm=1.6)


def _c033_h02_bagua_divination_brooch() -> mf.Manifold:
    """Fu Xuan's octagonal Bagua Divination-Matrix chest brooch with all 8 trigrams."""
    oct_o = _regular_poly(8, 43.0, phase_deg=22.5)
    body = _beveled_poly(oct_o, z_thick=6.2, bevel=1.5, name="fx_bg_body")
    bay = _beveled_poly(_regular_poly(8, 35.5, phase_deg=22.5), z_thick=2.2, bevel=0.5, z_base=4.5, bot_bevel=0.0, name="fx_bg_bay")
    # Inner rotating-look celestial compass ring ribbon
    inner_ring = _beveled_ring_ribbon(18.5, 18.5, 24.5, 24.5, z_foot=3.6, z_rim=8.2, z_floor=6.0, n_seg=64, name="fx_bg_ring")
    # Authentic 8 Bagua trigrams (3 stacked solid Yang or broken Yin bars on each of the 8 faces!)
    trigrams_bits = [
        (1, 1, 1), (0, 1, 1), (1, 0, 1), (0, 0, 1),
        (1, 1, 0), (0, 1, 0), (1, 0, 0), (0, 0, 0),
    ]
    trig_parts = []
    for k, bits in enumerate(trigrams_bits):
        deg = k * 45.0
        for row_i, is_solid in enumerate(bits):
            r_bar = 27.6 + row_i * 3.1
            if is_solid:
                b = _chamfered_box(13.5, 1.8, 2.4, bevel=0.32, cx=0.0, cy=r_bar, z0=4.2).rotate([0.0, 0.0, deg])
                trig_parts.append(b)
            else:
                b_l = _chamfered_box(5.6, 1.8, 2.4, bevel=0.32, cx=-4.0, cy=r_bar, z0=4.2).rotate([0.0, 0.0, deg])
                b_r = _chamfered_box(5.6, 1.8, 2.4, bevel=0.32, cx=4.0, cy=r_bar, z0=4.2).rotate([0.0, 0.0, deg])
                trig_parts.extend([b_l, b_r])
    # 8 domed celestial star pearls around the inner compass ring
    pearls = union_all([
        make_domed_bead_mm(21.5 * math.cos(math.radians(k * 45.0 + 22.5)), 21.5 * math.sin(math.radians(k * 45.0 + 22.5)), 2.1, 2.1, z_base=4.5, z_foot=7.4, z_peak=9.4, n_ang=18, n_rad=6)
        for k in range(8)
    ])
    # Central Taiji / Matrix swirling S-curve C^2 crest + twin faceted star gems!
    taiji_s = _ribbon_from_centerline(
        [(0.0, 16.5), (8.2, 8.5), (0.0, 0.0), (-8.2, -8.5), (0.0, -16.5)],
        [2.6, 3.2, 3.4, 3.2, 2.6],
        prof_baroque_keel(z_foot=4.2, z_peak_fn=9.8, sharpness=0.68),
        n_s=64, n_u=20, name="fx_taiji_s",
    )
    gem_hi = make_faceted_diamond_gem_mm(0.0, 8.2, 4.4, 4.4, z_base=4.2, z_girdle=7.8, z_apex=10.8)
    gem_lo = make_faceted_diamond_gem_mm(0.0, -8.2, 4.4, 4.4, z_base=4.2, z_girdle=7.8, z_apex=10.8)
    eye_b = make_jump_ring_eyelet(0.0, -41.5, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)

    solid = clip_flat_back_mm((body - bay) + inner_ring + union_all(trig_parts) + pearls + taiji_s + gem_hi + gem_lo + eye_b)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 18.0), (0.0, -18.0)],
    )
    return _ground_manifold(solid)


def _c033_h03_twin_bun_lotus_hair_ring() -> mf.Manifold:
    """Fu Xuan's curved twin-bun lotus-scroll filigree hair-ring ornament."""
    # Arched hair-bun-hugging concave-fluted double ribbon cage
    arc_lo = _ribbon_from_centerline(
        [(-46.0, -10.0), (-24.0, 2.0), (0.0, 6.0), (24.0, 2.0), (46.0, -10.0)],
        [4.5, 5.4, 6.0, 5.4, 4.5],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.4),
        n_s=80, n_u=22, name="fx_bun_lo",
    )
    arc_hi = _ribbon_from_centerline(
        [(-38.0, 2.0), (-18.0, 18.0), (0.0, 24.0), (18.0, 18.0), (38.0, 2.0)],
        [3.0, 3.8, 4.2, 3.8, 3.0],
        prof_baroque_keel(z_foot=2.0, z_peak_fn=6.8, sharpness=0.64),
        n_s=72, n_u=20, name="fx_bun_hi",
    )
    # Twin blooming C^2 lotus petal fans + central faceted celestial star + cloud finials!
    petals = union_all([
        _sculpted_petal(21.0, 12.0, z_foot=2.0, z_peak=7.8, cup_dip=0.16, n_s=30, n_u=16)
        .rotate([0.0, 0.0, deg]).translate([0.0, 8.0, 0.0])
        for deg in (-50.0, -25.0, 0.0, 25.0, 50.0)
    ])
    cloud_r = _sculpted_cloud_curl(24.0, -12.0, scale=0.88, flip_x=False, z_foot=2.0, z_peak=6.6)
    star = make_orthogonal_4pt_star_mm(0.0, 13.0, 8.0, 11.5, 9.0, 2.8, 2.8, z_base=3.0, z_skirt=5.8, z_valley=7.6, z_apex=10.6)
    pearls_r = union_all([make_domed_bead_mm(px, py, 2.5, 2.5, z_base=2.0, z_foot=5.2, z_peak=8.0, n_ang=18, n_rad=6) for (px, py) in [(20.0, 16.0), (34.0, 6.0)]])
    flat = clip_flat_back_mm(arc_lo + arc_hi + petals + mirror_x_union(cloud_r + pearls_r) + star)
    bridges = [(-22.0, 3.0, 10.4, 2.6, 8.8, "y"), (22.0, 3.0, 10.4, 2.6, 8.8, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=56.0, r_vert=92.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c033_p01_celestial_star_clasp() -> mf.Manifold:
    """Fu Xuan's 8-point celestial divination starburst dress clasp."""
    star = make_radial_star_mm(0.0, 0.0, 8, 21.0, 14.5, 8.8, z_base=0.0, z_skirt=2.4, z_valley=4.8, z_apex=7.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 4.8, z_base=3.2, z_girdle=6.4, z_apex=9.2)
    solid = clip_flat_back_mm(star + gem)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 9.0, bar_width=2.8, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.0, axis="x")
    return _ground_manifold(solid)


def _c033_p02_jade_tassel_drop() -> mf.Manifold:
    """Fu Xuan's fluted Xianzhou hexagram-lantern jade tassel drop."""
    body = _beveled_poly(_regular_poly(6, 11.0, 15.5, phase_deg=90.0), z_thick=5.4, bevel=1.3, name="fx_p2_b")
    bars = union_all([_chamfered_box(11.0, 1.8, 1.8, bevel=0.3, cx=0.0, cy=yy, z0=4.8) for yy in (-4.5, 0.0, 4.5)])
    e_top = make_jump_ring_eyelet(0.0, 18.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=32)
    e_bot = make_jump_ring_eyelet(0.0, -18.0, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=28)
    solid = clip_flat_back_mm(body + bars + e_top + e_bot)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c033_p03_diviner_cuff_ring() -> mf.Manifold:
    """Fu Xuan's curved lotus-band diviner wrist cuff ornament."""
    band = _ribbon_from_centerline([(-36.0, 0.0), (0.0, 0.0), (36.0, 0.0)], [6.2, 8.8, 6.2], prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.8, z_rim_out=5.8, z_floor=4.0), n_s=56, n_u=18, name="fx_p3_b")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 8.8, 10.5, 10.5, 3.0, 3.0, z_base=2.2, z_skirt=4.8, z_valley=6.4, z_apex=8.6)
    flat = clip_flat_back_mm(band + star)
    bridges = [(-18.0, 0.0, 12.0, 2.6, 8.5, "y"), (18.0, 0.0, 12.0, 2.6, 8.5, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=36.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c033_h04_divination_back_bow_plaque() -> mf.Manifold:
    """Fu Xuan's curved Divination Commission celestial back-waist bow plaque."""
    arch = _ribbon_from_centerline(
        [(-52.0, -8.0), (-26.0, 8.0), (0.0, 12.0), (26.0, 8.0), (52.0, -8.0)],
        [6.5, 9.6, 11.4, 9.6, 6.5],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.0, z_rim_out=7.4, z_floor=5.0),
        n_s=80, n_u=24, name="fx_bk_arch",
    )
    ring = _beveled_ring_ribbon(14.0, 14.0, 21.0, 21.0, z_foot=2.6, z_rim=8.2, z_floor=5.8, n_seg=60, cx=0.0, cy=8.0, name="fx_bk_ring")
    star = make_radial_star_mm(0.0, 8.0, 8, 17.5, 12.0, 6.2, z_base=2.5, z_skirt=5.4, z_valley=7.0, z_apex=10.6)
    cloud_r = _sculpted_cloud_curl(24.0, -14.0, scale=0.95, flip_x=False, z_foot=2.0, z_peak=7.0)
    flat = clip_flat_back_mm(arch + ring + star + mirror_x_union(cloud_r))
    bridges = [(-28.0, 5.0, 16.0, 3.0, 10.0, "y"), (28.0, 5.0, 16.0, 3.0, 10.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=106.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c033_p04_diviner_collar_lotus_pin() -> mf.Manifold:
    """Fu Xuan's sculpted 3-petal lotus diviner collar tip clasp."""
    pad = _beveled_poly(_regular_poly(6, 17.0, 15.0, phase_deg=0.0), z_thick=5.2, bevel=1.1, name="fx_p4_p")
    petals = union_all([_sculpted_petal(16.0, 9.8, z_foot=2.8, z_peak=7.2, cup_dip=0.14, n_s=24, n_u=14).rotate([0.0, 0.0, deg]).translate([0.0, -2.0, 0.0]) for deg in (-42.0, 0.0, 42.0)])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 5.6, z_base=3.2, z_girdle=6.2, z_apex=8.6)
    solid = clip_flat_back_mm(pad + petals + gem)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def build_c033_spec() -> dict:
    return {
        "code": "C033",
        "slug": "Fu_Xuan",
        "name": "Fu Xuan (Divination Commission Master)",
        "palette": ["#D8B258", "#7A46A8"],
        "notes": "Canonical Master Diviner kit featuring ergonomic brow-contoured Omniscia Third-Eye Forehead Jewel Crest, authentic 8-trigram Octagonal Bagua Divination-Matrix Chest Brooch, curved twin-bun lotus-scroll hair-ring pair, curved back-waist celestial bow plaque, celestial star clasps, jade hexagram tassel drops, curved cuff rings & lotus collar pins.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Omniscia_Third_Eye_Forehead_Crest_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Center Forehead (Omniscia)", "mount": "2x Hidden 10.4mm underside temple-elastic/thread bridges", "plate_group": "main",
             "builder": _c033_h01_omniscia_third_eye_crest},
            {"id": "H02", "slug": "Octagonal_Bagua_Divination_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Center Chest / Collar", "mount": "30mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + tassel eyelet", "plate_group": "main",
             "builder": _c033_h02_bagua_divination_brooch},
            {"id": "H03", "slug": "Twin_Bun_Lotus_Scroll_Hair_Ring_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Twin Hair Bun Rings (L/R)", "mount": "2x Hidden MW_66 10.4mm underside hair-clip bridges", "plate_group": "main",
             "builder": _c033_h03_twin_bun_lotus_hair_ring},
            {"id": "H04", "slug": "Divination_Back_Bow_Matrix_Plaque_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Back Waist Bow Centerpiece", "mount": "2x Hidden 16mm underside waist sash bridges", "plate_group": "accent",
             "builder": _c033_h04_divination_back_bow_plaque},
            {"id": "P01", "slug": "Celestial_Star_Dress_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Dress Collar & Waist Clasp", "mount": "Flush Ø8x2mm rear magnet pocket + stitch tunnel", "plate_group": "accent",
             "builder": _c033_p01_celestial_star_clasp},
            {"id": "P02", "slug": "Hexagram_Jade_Tassel_Drop", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist & Sleeve Tassels", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c033_p02_jade_tassel_drop},
            {"id": "P03", "slug": "Diviner_Wrist_Cuff_Ring_Curved", "qty": 2, "hero": False, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Wrist Cuffs (L/R)", "mount": "2x Hidden 12mm underside elastic bridges", "plate_group": "main",
             "builder": _c033_p03_diviner_cuff_ring},
            {"id": "P04", "slug": "Diviner_Collar_Lotus_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c033_p04_diviner_collar_lotus_pin},
        ],
    }


# ===========================================================================
# C034 — SEELE & BRONYA (Belobog)
# ===========================================================================
def _c034_h01_bronya_silvermane_epaulet() -> mf.Manifold:
    """Bronya's Silvermane Guard Supreme Guardian curved military shoulder epaulet."""
    # Contoured noble epaulet base pad + sculpted bullion cord perimeter border
    base_pts = _subdivide_polygon(np.array([
        [-50.0, -24.0], [-18.0, -30.0], [18.0, -30.0], [50.0, -24.0],
        [54.0, 2.0], [44.0, 26.0], [18.0, 32.0], [0.0, 36.0],
        [-18.0, 32.0], [-44.0, 26.0], [-54.0, 2.0],
    ], dtype=np.float64), max_edge=4.0)
    pad = _beveled_poly(base_pts, z_thick=5.8, bevel=1.4, bot_bevel=0.3, name="br_ep_pad")
    # Heavy braided C^2 bullion rim border + twin Silvermane heraldic wings!
    rim_r = _ribbon_from_centerline(
        [(0.0, 32.0), (24.0, 27.0), (46.0, 18.0), (50.0, -4.0), (44.0, -22.0)],
        [3.6, 4.0, 4.0, 3.8, 3.4],
        prof_concave_fluted_band(z_foot=3.2, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.4),
        n_s=64, n_u=20, name="br_ep_rim",
    )
    wing_r = _ribbon_from_centerline(
        [(10.0, 6.0), (26.0, 14.0), (42.0, 8.0), (36.0, -8.0), (16.0, -14.0)],
        [3.6, 4.6, 4.2, 3.4, 2.6],
        prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.4, z_peak_fn=9.2),
        n_s=56, n_u=20, name="br_ep_wing",
    )
    # Central Supreme Guardian faceted sapphire shield keystone + 7 bullion fringe tassels along lower edge!
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 14.0, 18.5, 9.8, 13.0, 5.6, 7.6, z_base=3.0, z_skirt=5.8, z_ridge=10.2, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 5.4, 7.4, z_base=5.0, z_girdle=8.4, z_apex=12.2)
    fringes = union_all([
        _sculpted_petal(18.0, 6.4, z_foot=2.4, z_peak=6.8, cup_dip=0.0, n_s=22, n_u=14).rotate([0.0, 0.0, 180.0]).translate([fx, -22.0, 0.0])
        for fx in np.linspace(-36.0, 36.0, 7)
    ])
    pearls_r = union_all([make_domed_bead_mm(px, py, 2.4, 2.4, z_base=3.5, z_foot=7.0, z_peak=9.4, n_ang=18, n_rad=6) for (px, py) in [(22.0, 22.0), (38.0, 14.0), (42.0, -14.0)]])

    flat = clip_flat_back_mm(pad + mirror_x_union(rim_r + wing_r + pearls_r) + bez + gem + fringes)
    bridges = [(-26.0, 2.0, 16.0, 3.0, 10.5, "y"), (26.0, 2.0, 16.0, 3.0, 10.5, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=86.0, r_vert=130.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c034_h02_belobog_gear_shield_medal() -> mf.Manifold:
    """Bronya's Belobog Architects' 14-tooth cogwheel & Silvermane royal shield chest medal."""
    # Precision 14-tooth Belobog Architects' gear halo + ribbed suspension header bar at top!
    gear = _beveled_poly(_gear_polygon(14, 30.5, 36.5, tooth_frac=0.45), z_thick=5.8, bevel=1.2, name="br_med_gear")
    ring = _beveled_ring_ribbon(22.5, 22.5, 29.0, 29.0, z_foot=3.2, z_rim=8.2, z_floor=6.0, n_seg=64, name="br_med_ring")
    # Sculpted Silvermane heraldic shield crest overlapping center + 4-point Belobog frost star!
    sh_pts = np.array([
        [-19.5, 21.0], [19.5, 21.0], [22.0, 10.0], [18.5, -10.0], [10.0, -24.0],
        [0.0, -32.0], [-10.0, -24.0], [-18.5, -10.0], [-22.0, 10.0],
    ], dtype=np.float64)
    shield = _beveled_poly(sh_pts, z_thick=8.2, bevel=1.6, z_base=1.8, bot_bevel=0.0, name="br_med_sh")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 15.5, 21.0, 23.0, 5.2, 5.2, z_base=5.0, z_skirt=7.6, z_valley=9.2, z_apex=12.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.4, z_base=6.8, z_girdle=10.0, z_apex=13.2)
    # Top military medal ribbon bar + crown rivets
    bar = _chamfered_box(32.0, 10.0, 6.6, bevel=1.1, cx=0.0, cy=40.0, z0=0.0)
    bar_slot = _beveled_slot_cutter(22.0, 3.6, 0.0, 6.8, flare=0.6, cx=0.0, cy=40.0)
    neck = _chamfered_box(10.0, 9.0, 5.6, bevel=0.8, cx=0.0, cy=34.0, z0=0.0)
    rivets = union_all([make_domed_bead_mm(25.8 * math.cos(k * math.pi / 4.0), 25.8 * math.sin(k * math.pi / 4.0), 2.0, 2.0, z_base=4.0, z_foot=7.4, z_peak=9.2, n_ang=16, n_rad=6) for k in range(8)])

    solid = clip_flat_back_mm(gear + ring + shield + star + gem + (bar - bar_slot) + neck + rivets)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 16.0), (0.0, -16.0)],
    )
    return _ground_manifold(solid)


def _c034_h03_seele_butterfly_hairpin() -> mf.Manifold:
    """Seele's curved Wildfire asymmetric Quantum butterfly-wing openwork hairpin."""
    # Sweeping asymmetric sculpted butterfly thorax + large upper forewing + scalloped lower hindwing!
    thorax = _ribbon_from_centerline([(-8.0, 18.0), (-4.0, 2.0), (-2.0, -18.0)], [3.2, 4.2, 2.4], prof_baroque_keel(z_foot=2.0, z_peak_fn=7.8, sharpness=0.68), n_s=44, n_u=18, name="se_bf_thx")
    # Sweeping forewing outer frame (pierced openwork wing cells!)
    fw_top = _ribbon_from_centerline([(-4.0, 8.0), (16.0, 26.0), (42.0, 32.0), (48.0, 14.0), (30.0, 0.0), (-2.0, -2.0)], [3.6, 4.8, 4.4, 3.8, 3.4, 3.0], prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.0), n_s=72, n_u=22, name="se_fw_rim")
    fw_vein1 = _ribbon_from_centerline([(-2.0, 4.0), (18.0, 14.0), (42.0, 22.0)], [2.8, 3.2, 2.2], prof_baroque_keel(z_foot=2.0, z_peak_fn=6.8, sharpness=0.68), n_s=40, n_u=16, name="se_fw_v1")
    fw_vein2 = _ribbon_from_centerline([(-2.0, 0.0), (18.0, 6.0), (38.0, 8.0)], [2.6, 2.8, 2.0], prof_baroque_keel(z_foot=2.0, z_peak_fn=6.4, sharpness=0.66), n_s=36, n_u=16, name="se_fw_v2")
    # Scalloped hindwing with curled swallowtail tip (-Y/+X)
    hw_rim = _ribbon_from_centerline([(-2.0, -2.0), (24.0, -6.0), (32.0, -22.0), (14.0, -32.0), (-2.0, -18.0)], [3.2, 3.8, 3.6, 3.2, 2.8], prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.0, z_floor=4.8), n_s=64, n_u=20, name="se_hw_rim")
    # Secondary counter-wing on -X side for dramatic asymmetric flair
    lw_rim = _ribbon_from_centerline([(-6.0, 6.0), (-26.0, 18.0), (-40.0, 6.0), (-30.0, -14.0), (-4.0, -10.0)], [3.2, 3.8, 3.6, 3.2, 2.8], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.0), n_s=60, n_u=20, name="se_lw_rim")
    # Faceted Quantum butterfly eyespot gems + antenna curl
    gem_fw = make_faceted_diamond_gem_mm(26.0, 15.5, 5.2, 6.6, z_base=2.2, z_girdle=6.4, z_apex=9.8, rot_deg=-25.0)
    gem_hw = make_faceted_diamond_gem_mm(14.0, -16.0, 4.0, 5.0, z_base=2.2, z_girdle=6.0, z_apex=8.8, rot_deg=20.0)
    gem_lw = make_faceted_diamond_gem_mm(-22.0, 4.0, 4.2, 5.4, z_base=2.2, z_girdle=6.0, z_apex=9.0, rot_deg=22.0)
    # Solid backing bridge web behind veins for structural rock-solidness & hair-clip mount
    web_r = _beveled_bar_2d((-24.0, 2.0), (28.0, 10.0), width=7.5, z_thick=4.6, bevel=0.8)
    web_h = _beveled_bar_2d((0.0, -8.0), (18.0, -18.0), width=6.5, z_thick=4.6, bevel=0.8)
    ant = _ribbon_from_centerline([(-8.0, 17.0), (-16.0, 28.0), (-10.0, 34.0)], [2.2, 2.0, 1.5], prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.65), n_s=28, n_u=14, name="se_ant")

    flat = clip_flat_back_mm(thorax + fw_top + fw_vein1 + fw_vein2 + hw_rim + lw_rim + gem_fw + gem_hw + gem_lw + web_r + web_h + ant)
    bridges = [(-16.0, 3.0, 10.4, 2.6, 8.8, "y"), (18.0, 8.0, 10.4, 2.6, 8.8, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=82.0, r_vert=135.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c034_h04_seele_scythe_belt_buckle() -> mf.Manifold:
    """Seele's asymmetric Wildfire scythe-blade & angular shield belt buckle."""
    # Angular Belobog Underworld shield frame + twin 26mm belt slots
    outer = np.array([
        [-42.0, -26.0], [42.0, -26.0], [50.0, -14.0], [50.0, 14.0],
        [42.0, 26.0], [-42.0, 26.0], [-50.0, 14.0], [-50.0, -14.0],
    ], dtype=np.float64)
    body = _beveled_poly(outer, z_thick=7.6, bevel=1.5, bot_bevel=0.4, name="se_bk_b")
    slot_l = _beveled_slot_cutter(5.6, 26.0, 0.0, 7.8, flare=0.75, cx=-38.0, cy=0.0)
    slot_r = _beveled_slot_cutter(5.6, 26.0, 0.0, 7.8, flare=0.75, cx=38.0, cy=0.0)
    bay = _chamfered_box(58.0, 36.0, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=5.6)
    # Sweeping curved Wildfire scythe-blade crescent slashing boldly across the buckle!
    scythe = _ribbon_from_centerline(
        [(-34.0, -22.0), (-18.0, 12.0), (8.0, 24.0), (34.0, 16.0), (42.0, 2.0)],
        [2.6, 5.2, 6.2, 4.4, 1.6],
        prof_acanthus_blade(z_foot_L=4.6, z_foot_R=4.6, z_peak_fn=10.8),
        n_s=72, n_u=24, name="se_bk_scythe",
    )
    shaft = _ribbon_from_centerline([(-34.0, -22.0), (-6.0, -10.0), (26.0, 4.0)], [3.0, 3.2, 2.8], prof_baroque_keel(z_foot=4.6, z_peak_fn=9.2, sharpness=0.70), n_s=48, n_u=18, name="se_bk_shaft")
    # Faceted Quantum diamond-butterfly core + 4 industrial Belobog hex bolts!
    bez = make_beveled_diamond_bezel_mm(2.0, -4.0, 12.5, 14.5, 8.8, 10.2, 5.0, 6.0, z_base=4.5, z_skirt=7.2, z_ridge=10.6, z_groove=7.4)
    gem = make_faceted_diamond_gem_mm(2.0, -4.0, 4.8, 5.8, z_base=6.0, z_girdle=9.0, z_apex=12.4)
    bolts = union_all([_hex_bolt_boss(sx * 30.0, sy * 18.0, 2.4, 4.5, 8.8) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    solid = clip_flat_back_mm((body - slot_l - slot_r - bay) + scythe + shaft + bez + gem + bolts)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-16.0, 0.0), (16.0, 0.0)])
    return _ground_manifold(solid)


def _c034_p01_silvermane_coat_button() -> mf.Manifold:
    """Bronya's high-relief Belobog Architects' cog-and-star Silvermane coat button."""
    gear = _beveled_poly(_gear_polygon(12, 11.2, 13.4, tooth_frac=0.45), z_thick=5.2, bevel=0.85, name="br_btn_g")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 8.2, 9.2, 9.2, 2.8, 2.8, z_base=2.6, z_skirt=4.8, z_valley=6.0, z_apex=8.2)
    solid = clip_flat_back_mm(gear + star)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c034_p02_wildfire_scarf_clasp() -> mf.Manifold:
    """Seele's angular faceted butterfly-diamond Wildfire scarf pin."""
    wing_r = _beveled_poly(np.array([[2.0, 4.0], [18.0, 15.0], [21.0, 2.0], [15.0, -12.0], [2.0, -6.0]], dtype=np.float64), z_thick=5.2, bevel=1.1, name="se_p2_w")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 11.2, z_base=0.0, z_girdle=5.4, z_apex=8.4)
    solid = clip_flat_back_mm(mirror_x_union(wing_r) + gem)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 8.0, bar_width=2.8, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground_manifold(solid)


def _c034_p03_belobog_collar_pin() -> mf.Manifold:
    """Belobog Silvermane shield-chevron collar rank pin with click-in pinch-clip slot."""
    sh = _beveled_poly(np.array([[-13.0, 15.0], [13.0, 15.0], [15.0, 4.0], [10.0, -10.0], [0.0, -17.0], [-10.0, -10.0], [-15.0, 4.0]], dtype=np.float64), z_thick=5.2, bevel=1.1, name="br_p3_sh")
    chev = _beveled_poly(np.array([[0.0, 9.0], [-9.0, 1.0], [-9.0, -4.0], [0.0, 4.0], [9.0, -4.0], [9.0, 1.0]], dtype=np.float64), z_thick=7.2, bevel=0.65, z_base=2.8, bot_bevel=0.0, name="br_p3_ch")
    star = make_orthogonal_4pt_star_mm(0.0, -6.5, 5.2, 6.2, 6.2, 1.8, 1.8, z_base=3.0, z_skirt=5.2, z_valley=6.4, z_apex=8.2)
    studs = union_all([make_domed_bead_mm(px, py, 1.8, 1.8, z_base=3.0, z_foot=5.0, z_peak=6.6, n_ang=16, n_rad=5) for (px, py) in [(-8.5, 11.0), (0.0, 11.5), (8.5, 11.0)]])
    solid = clip_flat_back_mm(sh + chev + star + studs)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c034_p04_seele_boot_buckle() -> mf.Manifold:
    """Seele's angular Wildfire Belobog boot-strap buckle with hex bolts."""
    body = _chamfered_box(46.0, 32.0, 6.4, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    s_l = _beveled_slot_cutter(5.2, 22.0, 0.0, 6.6, flare=0.75, cx=-14.0, cy=0.0)
    s_r = _beveled_slot_cutter(5.2, 22.0, 0.0, 6.6, flare=0.75, cx=14.0, cy=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 8.8, z_base=3.0, z_girdle=6.4, z_apex=9.2)
    bolts = union_all([_hex_bolt_boss(sx * 19.5, sy * 11.5, 2.0, 3.0, 7.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    return _ground_manifold(clip_flat_back_mm((body - s_l - s_r) + gem + bolts))


def build_c034_spec() -> dict:
    return {
        "code": "C034",
        "slug": "Seele_And_Bronya",
        "name": "Seele & Bronya (Belobog)",
        "palette": ["#C8D2E0", "#583E9E"],
        "notes": "Canonical Belobog Duo Pack combining Bronya's Silvermane Guard Supreme Guardian curved epaulet & Belobog 14-tooth Gear-Shield chest medal with Seele's Wildfire curved asymmetric butterfly-wing hairpin & scythe-belt buckle, plus Silvermane coat buttons, Wildfire scarf clasps, Belobog collar rank pins & Wildfire boot buckles.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Bronya_Silvermane_Guardian_Epaulet_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Bronya Shoulders (L/R Epaulets)", "mount": "2x Hidden 16mm underside shoulder strap bridges", "plate_group": "main",
             "builder": _c034_h01_bronya_silvermane_epaulet},
            {"id": "H02", "slug": "Bronya_Belobog_Gear_Shield_Chest_Medal", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Bronya Chest Order Medal", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + ribbon slot", "plate_group": "main",
             "builder": _c034_h02_belobog_gear_shield_medal},
            {"id": "H03", "slug": "Seele_Wildfire_Butterfly_Hairpin_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": False,
             "zone": "Seele Side Hair Crest", "mount": "2x Hidden MW_66 10.4mm underside hair-clip bridges", "plate_group": "accent",
             "builder": _c034_h03_seele_butterfly_hairpin},
            {"id": "H04", "slug": "Seele_Wildfire_Scythe_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": False,
             "zone": "Seele Front Waist Belt", "mount": "Twin beveled 26mm belt slots + flush Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "accent",
             "builder": _c034_h04_seele_scythe_belt_buckle},
            {"id": "P01", "slug": "Silvermane_Coat_Button", "qty": 6, "hero": False, "curved": False, "symmetric": True,
             "zone": "Bronya Greatcoat Front", "mount": "Dead-flat Z=0 recessed sew-in stitch tunnel", "plate_group": "main",
             "builder": _c034_p01_silvermane_coat_button},
            {"id": "P02", "slug": "Wildfire_Scarf_Clasp", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Seele Neck Scarf / Collar", "mount": "Flush Ø8x2mm rear magnet pocket + stitch tunnel", "plate_group": "accent",
             "builder": _c034_p02_wildfire_scarf_clasp},
            {"id": "P03", "slug": "Belobog_Collar_Rank_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Bronya Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c034_p03_belobog_collar_pin},
            {"id": "P04", "slug": "Seele_Wildfire_Boot_Buckle", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Seele Boot Straps (L/R)", "mount": "Twin beveled 22mm strap pass-through slots (no rear cavity needed)", "plate_group": "accent", "check_rear_mount": False,
             "builder": _c034_p04_seele_boot_buckle},
        ],
    }


# ===========================================================================
# C035 — HIMEKO & WELT YANG (Astral Express)
# ===========================================================================
def _c035_h01_himeko_golden_rose_brooch() -> mf.Manifold:
    """Himeko's gilded Astral Navigator Golden Rose-Filigree Shoulder Cloak Brooch."""
    # Sweeping Baroque acanthus filigree leaves & Astral compass rays framing a 3-tier sculpted Golden Rose!
    pad = _beveled_poly(_regular_poly(32, 34.0), z_thick=5.8, bevel=1.4, name="hm_rs_pad")
    leaves_r = union_all([
        _ribbon_from_centerline(
            [(14.0, 22.0), (30.0, 32.0), (42.0, 18.0), (36.0, -4.0)],
            [3.4, 4.4, 3.8, 2.2],
            prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.2),
            n_s=52, n_u=20, name="hm_lf_up",
        ),
        _ribbon_from_centerline(
            [(14.0, -18.0), (32.0, -28.0), (42.0, -12.0)],
            [3.2, 4.0, 2.4],
            prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.8),
            n_s=44, n_u=18, name="hm_lf_lo",
        ),
    ])
    # 3 concentric staggered whorls of cupped C^2 sculpted golden rose petals (strictly X=0 symmetric!)
    outer_whorl = union_all([
        _sculpted_petal(27.0, 18.5, z_foot=3.2, z_peak=9.2, cup_dip=0.22, n_s=30, n_u=18).rotate([0.0, 0.0, k * 72.0])
        for k in range(5)
    ])
    mid_whorl = union_all([
        _sculpted_petal(19.5, 14.2, z_foot=4.6, z_peak=11.0, cup_dip=0.24, n_s=28, n_u=16).rotate([0.0, 0.0, k * 72.0 + 36.0])
        for k in range(5)
    ])
    inner_whorl = union_all([
        _sculpted_petal(12.2, 9.6, z_foot=6.2, z_peak=12.4, cup_dip=0.22, n_s=24, n_u=14).rotate([0.0, 0.0, k * 72.0])
        for k in range(5)
    ])
    core_bud = make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=6.0, z_foot=9.8, z_peak=13.4, n_ang=28, n_rad=9)
    # Cardinal Astral compass spikes + twin cape-chain side eyelets
    rays = make_orthogonal_4pt_star_mm(0.0, 0.0, 42.0, 43.0, 43.0, 8.0, 8.0, z_base=0.0, z_skirt=2.4, z_valley=5.0, z_apex=7.6)
    eye_r = make_jump_ring_eyelet(34.0, -24.0, outer_r=4.6, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)

    solid = clip_flat_back_mm(pad + rays + mirror_x_union(leaves_r + eye_r) + outer_whorl + mid_whorl + inner_whorl + core_bud)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 20.0), (0.0, -20.0)],
    )
    return _ground_manifold(solid)


def _c035_h02_himeko_laurel_hair_comb() -> mf.Manifold:
    """Himeko's curved gold laurel hair-comb with miniature rose-bud & beveled tines."""
    # Arched fluted golden comb spine + 7 rounded hair-comb tines pointing downward (-Y)
    xs = np.linspace(-54.0, 54.0, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / 54.0)
    hw = 4.6 - 1.2 * np.abs(xs / 54.0)
    spine = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw]),
            np.column_stack([xs, ys + hw]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=5.8, z_floor=4.0),
            n_s=84, n_u=22, z_base=-1.0, name="hm_cb_spine",
        )
    )
    # Sculpted Greek laurel leaf pairs sweeping gracefully outward from center rose-bud!
    base_leaf = build_laurel_leaf_blade(length_mm=24.0, width_mm=9.8, z_peak=6.0)
    foliage_r = []
    for i, x0 in enumerate((14.0, 28.0, 42.0)):
        y0 = 9.0 * math.cos(0.5 * math.pi * x0 / 54.0)
        sc = 1.0 - 0.14 * i
        foliage_r.append(base_leaf.scale([sc, sc, 1.0]).rotate([0.0, 0.0, -56.0 - 5.0 * i]).translate([x0, y0 + 2.0, 0.0]))
        foliage_r.append(base_leaf.scale([sc * 0.85, sc * 0.85, 0.94]).rotate([0.0, 0.0, -108.0]).translate([x0 + 2.0, y0 - 1.0, 0.0]))
        foliage_r.append(make_domed_bead_mm(x0 + 4.0, y0 + 1.5, 2.3, 2.3, z_base=1.5, z_foot=4.6, z_peak=7.2, n_ang=18, n_rad=6))
    # Central miniature sculpted rose-bud + ruby star gem
    rose_c = union_all([
        _sculpted_petal(15.0, 10.2, z_foot=2.2, z_peak=7.6, cup_dip=0.20, n_s=24, n_u=14).rotate([0.0, 0.0, k * 72.0]).translate([0.0, 12.0, 0.0])
        for k in range(5)
    ])
    bud_gem = make_faceted_diamond_gem_mm(0.0, 12.0, 4.4, 5.8, z_base=3.8, z_girdle=7.0, z_apex=10.2)
    # 7 sturdy beveled rounded hair-comb tines descending gracefully below the spine!
    tines = union_all([
        _ribbon_from_centerline(
            [(tx, 9.0 * math.cos(0.5 * math.pi * tx / 54.0) - 2.0), (tx, -24.0 + 0.08 * abs(tx))],
            [2.4, 1.3],
            prof_baroque_keel(z_foot=1.4, z_peak_fn=4.2, sharpness=0.42),
            n_s=24, n_u=14, name=f"hm_tine_{k}",
        )
        for k, tx in enumerate(np.linspace(-36.0, 36.0, 7))
    ])

    flat = clip_flat_back_mm(spine + mirror_x_union(union_all(foliage_r)) + rose_c + bud_gem + tines)
    bridges = [(-28.0, 6.0, 10.4, 2.6, 8.6, "y"), (28.0, 6.0, 10.4, 2.6, 8.6, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=80.5, r_vert=132.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c035_h03_welt_square_glasses() -> mf.Manifold:
    """Welt Yang's curved intellectual square-rim glasses (IPD=64mm, twin open beveled lenses)."""
    ipd_half = 32.0
    # Crisp refined intellectual rectangular-square right lens frame centered at X = +32 mm!
    o_sq = _subdivide_polygon(_ensure_ccw(np.array([
        [ipd_half - 24.0, 13.5], [ipd_half - 20.5, 16.5], [ipd_half + 20.5, 16.5],
        [ipd_half + 24.5, 13.5], [ipd_half + 24.5, -10.5], [ipd_half + 19.0, -16.0],
        [ipd_half - 18.0, -16.0], [ipd_half - 24.0, -10.0],
    ], dtype=np.float64)), max_edge=3.0)
    i_sq = _offset_polygon_inward(o_sq, 4.8)
    m_sq = 0.5 * (o_sq + i_sq)
    frame_r = make_beveled_frame_ring(o_sq, m_sq, i_sq, z_base=0.0, z_outer_lip=2.2, z_ridge=5.8, z_inner_lip=2.2, name="wt_sq_fr")
    # Architectural double-beveled scholarly browline bar + refined temple endpiece + star rivets
    brow_r = _ribbon_from_centerline(
        [(ipd_half - 22.0, 15.2), (ipd_half, 16.2), (ipd_half + 22.0, 15.2)],
        [2.6, 3.0, 2.6],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=6.4, z_rim_out=6.6, z_floor=4.8),
        n_s=44, n_u=18, name="wt_brow",
    )
    wing_r = _chamfered_box(19.0, 12.5, 5.2, bevel=0.9, cx=63.0, cy=7.5, z0=0.0)
    riv_r = make_domed_bead_mm(61.5, 7.5, 2.2, 2.2, z_base=2.5, z_foot=5.0, z_peak=6.8, n_ang=20, n_rad=7) + make_domed_bead_mm(56.5, 7.5, 1.8, 1.8, z_base=2.5, z_foot=5.0, z_peak=6.6, n_ang=18, n_rad=6)
    # Sculpted arched keyhole nose bridge
    nose = _ribbon_from_centerline([(-10.5, 7.5), (0.0, 10.5), (10.5, 7.5)], [3.2, 3.6, 3.2], prof_baroque_keel(z_foot=2.0, z_peak_fn=5.8, sharpness=0.52), n_s=36, n_u=18, name="wt_nose")
    flat = clip_flat_back_mm(mirror_x_union(frame_r + brow_r + wing_r + riv_r) + nose)
    bridges = [(-63.5, 7.5, 14.0, 3.0, 9.5, "y"), (63.5, 7.5, 14.0, 3.0, 9.5, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=79.5, r_vert=135.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c035_p01_express_golden_cufflink() -> mf.Manifold:
    """Astral Express winged-rail oval golden cufflink with star relief."""
    base = _beveled_poly(_regular_poly(36, 16.5, 12.0), z_thick=5.0, bevel=1.1, name="ae_cuf_b")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.5, 7.8, 7.8, 2.6, 2.6, z_base=2.5, z_skirt=4.8, z_valley=5.8, z_apex=7.8)
    solid = clip_flat_back_mm(base + star)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 0.0, bar_width=3.2, bar_thick=1.35, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(solid)


def _c035_p02_welt_cane_star_ring() -> mf.Manifold:
    """Welt's Star-of-Eden 8-point celestial gravity cane-collar ring (Ø24mm shaft bore)."""
    # Heavy revolved collar ring (inner R=12.2mm -> Ø24.4mm bore for standard 24mm cosplay cane!)
    prof = np.array([
        [12.2, 0.0], [17.8, 0.0], [18.8, 1.4], [18.8, 4.2], [17.4, 5.2], [17.4, 8.8],
        [18.8, 9.8], [18.8, 12.6], [17.8, 14.0], [12.2, 14.0],
    ], dtype=np.float64)
    ring = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=56)
    # 8 faceted gravity-star studs orbiting the cane collar!
    studs = union_all([
        make_faceted_diamond_gem_mm(0.0, 0.0, 3.0, 4.6, z_base=-1.5, z_girdle=1.0, z_apex=3.2)
        .rotate([0.0, 90.0, 0.0]).translate([17.5, 0.0, 7.0]).rotate([0.0, 0.0, k * 45.0])
        for k in range(8)
    ])
    return _ground_manifold(clip_flat_back_mm(ring + studs))


def _c035_p03_himeko_dress_hem_clasp() -> mf.Manifold:
    """Himeko's floral-gold dress hem weight clasp with faceted ruby diamond."""
    petals = union_all([
        _sculpted_petal(16.0, 10.8, z_foot=2.0, z_peak=6.2, cup_dip=0.16, n_s=24, n_u=14).rotate([0.0, 0.0, k * 90.0 + 45.0])
        for k in range(4)
    ])
    pad = _beveled_poly(_regular_poly(8, 13.5, phase_deg=22.5), z_thick=5.0, bevel=1.1, name="hm_p3_p")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.8, z_base=3.0, z_girdle=5.8, z_apex=8.6)
    solid = clip_flat_back_mm(pad + petals + gem)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    solid = apply_recessed_stitch_tunnel(solid, 0.0, 9.0, bar_width=2.8, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground_manifold(solid)


def _c035_h04_welt_gravity_compass_medallion() -> mf.Manifold:
    """Welt Yang's Star-of-Eden Astral Express coat-lapel gravity compass medallion."""
    disc = _beveled_poly(_regular_poly(48, 34.0), z_thick=6.2, bevel=1.5, name="wt_md_disc")
    bay = mf.Manifold.cylinder(2.2, 26.5, 27.6, circular_segments=48).translate([0.0, 0.0, 4.4])
    ring1 = _beveled_ring_ribbon(22.0, 22.0, 29.0, 29.0, z_foot=3.2, z_rim=8.6, z_floor=6.2, n_seg=72, name="wt_md_r1")
    ring2 = _beveled_ring_ribbon(10.5, 10.5, 16.5, 16.5, z_foot=3.4, z_rim=8.8, z_floor=6.4, n_seg=56, name="wt_md_r2")
    star = make_radial_star_mm(0.0, 0.0, 8, 25.0, 17.5, 7.5, z_base=3.4, z_skirt=5.8, z_valley=7.6, z_apex=11.4, phase_deg=90.0)
    orb = make_domed_bead_mm(0.0, 0.0, 7.6, 7.6, z_base=5.0, z_foot=8.4, z_peak=12.6, n_ang=32, n_rad=10)
    e_top = make_jump_ring_eyelet(0.0, 36.8, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=32)
    solid = clip_flat_back_mm((disc - bay) + ring1 + ring2 + star + orb + e_top)
    solid = add_flat_brooch_rig_mm(solid, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 18.0), (0.0, -18.0)])
    return _ground_manifold(solid)


def _c035_h05_himeko_navigator_arm_band() -> mf.Manifold:
    """Himeko's curved gilded Astral Navigator upper-arm rose & laurel cuff band."""
    shell = _beveled_poly(
        _subdivide_polygon(np.array([
            [-46.0, -16.0], [0.0, -24.0], [46.0, -16.0], [48.0, 16.0], [0.0, 26.0], [-48.0, 16.0],
        ], dtype=np.float64), max_edge=3.8),
        z_thick=5.4, bevel=1.2, bot_bevel=0.3, name="hm_arm_sh",
    )
    band = _ribbon_from_centerline([(-46.0, 0.0), (-22.0, 2.0), (0.0, 4.0), (22.0, 2.0), (46.0, 0.0)], [7.5, 9.8, 12.0, 9.8, 7.5], prof_concave_fluted_band(z_foot=3.0, z_rim_in=7.6, z_rim_out=7.8, z_floor=5.6), n_s=76, n_u=22, name="hm_arm_b")
    petals = union_all([_sculpted_petal(20.0, 13.0, z_foot=3.6, z_peak=9.2, cup_dip=0.20, n_s=26, n_u=16).rotate([0.0, 0.0, k * 72.0]).translate([0.0, 2.0, 0.0]) for k in range(5)])
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.2, 6.6, z_base=5.0, z_girdle=8.6, z_apex=11.8)
    flat = clip_flat_back_mm(shell + band + petals + gem)
    bridges = [(-24.0, 2.0, 14.0, 2.8, 9.5, "y"), (24.0, 2.0, 14.0, 2.8, 9.5, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=54.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c035_p04_welt_lapel_compass_pin() -> mf.Manifold:
    """Welt's beveled Astral Express octagonal lapel compass pin."""
    base = _beveled_poly(_regular_poly(8, 18.0, phase_deg=22.5), z_thick=5.4, bevel=1.2, name="wt_p4_b")
    star = make_radial_star_mm(0.0, 0.0, 8, 15.0, 10.5, 5.2, z_base=2.8, z_skirt=5.2, z_valley=6.6, z_apex=8.8)
    solid = clip_flat_back_mm(base + star)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c035_spec() -> dict:
    return {
        "code": "C035",
        "slug": "Himeko_And_Welt_Yang",
        "name": "Himeko & Welt Yang (Astral Express)",
        "palette": ["#DFB553", "#2A303E"],
        "notes": "Canonical Astral Express Navigator & Veteran Duo Pack combining Himeko's 3-tier sculpted Golden Rose-Filigree shoulder cloak brooch, curved gold laurel hair-comb & curved rose arm band with Welt's curved intellectual square-rim glasses (IPD=64mm, twin open beveled lenses) & Star-of-Eden gravity compass coat medallion, plus Astral Express golden cufflinks, Welt's Ø24mm cane-collar ring, lapel compass pins & Himeko's dress hem clasps.",
        "flagged": [],
        "parts": [
            {"id": "H01", "slug": "Himeko_Golden_Rose_Filigree_Cloak_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Himeko Shoulder Cloak Clasp", "mount": "30mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + side chain eyelets", "plate_group": "main",
             "builder": _c035_h01_himeko_golden_rose_brooch},
            {"id": "H02", "slug": "Himeko_Gold_Laurel_Hair_Comb_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Himeko Side Hair Comb", "mount": "7x Curved beveled comb tines + 2x hidden MW_66 10.4mm hair-clip bridges", "plate_group": "main",
             "builder": _c035_h02_himeko_laurel_hair_comb},
            {"id": "H03", "slug": "Welt_Intellectual_Square_Glasses_IPD64_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Welt Eyewear (IPD=64mm)", "mount": "2x Hidden 14mm underside temple elastic bridges", "plate_group": "accent",
             "builder": _c035_h03_welt_square_glasses},
            {"id": "H04", "slug": "Welt_Star_Of_Eden_Gravity_Coat_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Welt Trenchcoat Lapel / Pocket Fob", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + fob eyelet", "plate_group": "accent",
             "builder": _c035_h04_welt_gravity_compass_medallion},
            {"id": "H05", "slug": "Himeko_Navigator_Rose_Arm_Band_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Himeko Upper Arm / Gown Armlet", "mount": "2x Hidden 14mm underside elastic bridges", "plate_group": "main",
             "builder": _c035_h05_himeko_navigator_arm_band},
            {"id": "P01", "slug": "Astral_Express_Golden_Cufflink", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Welt & Himeko Sleeve Cuffs", "mount": "Dead-flat Z=0 recessed sew-in stitch tunnel", "plate_group": "main",
             "builder": _c035_p01_express_golden_cufflink},
            {"id": "P02", "slug": "Welt_Cane_Collar_Star_Ring", "qty": 1, "hero": False, "curved": False, "symmetric": True,
             "zone": "Welt Star-of-Eden Cane Collar (Ø24mm)", "mount": "Slip-on Ø24.4mm cylindrical cane shaft collar ring", "plate_group": "accent", "check_rear_mount": False,
             "builder": _c035_p02_welt_cane_star_ring},
            {"id": "P03", "slug": "Himeko_Dress_Hem_Rose_Clasp", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Himeko Gown Hem & Cloak Trim", "mount": "Flush Ø8x2mm rear magnet pocket + stitch tunnel", "plate_group": "main",
             "builder": _c035_p03_himeko_dress_hem_clasp},
            {"id": "P04", "slug": "Welt_Lapel_Compass_Pin", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Welt Coat Collar Lapels", "mount": "Flush Ø8x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c035_p04_welt_lapel_compass_pin},
        ],
    }


# ===========================================================================
# C036 — LINGSHA & FUGUE (Xianzhou Alchemy & Tingyun SP)
# ===========================================================================
def _c036_h01_incense_censer_hair_crown() -> mf.Manifold:
    """Lingsha's curved Xianzhou incense-censer filigree hair crown with rising smoke wisps."""
    xs = np.linspace(-70.0, 70.0, 17)
    ys = 11.0 * np.cos(0.5 * math.pi * xs / 70.0)
    hw = 5.0 - 1.4 * np.abs(xs / 70.0)
    band = clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw]),
            np.column_stack([xs, ys + hw]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=5.8, z_floor=4.0),
            n_s=96, n_u=24, z_base=-1.0, name="lf_cr_band",
        )
    )
    # Central pierced Xianzhou tripod incense-censer bowl + domed filigree lid + curling smoke wisps!
    censer_bowl = make_domed_bead_mm(0.0, 22.0, 15.5, 11.5, z_base=0.0, z_foot=3.2, z_peak=8.6, n_ang=36, n_rad=10)
    censer_rim = _chamfered_box(34.0, 4.4, 7.0, bevel=0.8, cx=0.0, cy=25.5, z0=0.0)
    # Rising symmetrical C^2 incense-smoke wisp scrolls soaring upward from the censer!
    smoke_r = _ribbon_from_centerline(
        [(4.0, 26.0), (14.0, 36.0), (8.0, 48.0), (18.0, 56.0)],
        [3.2, 3.0, 2.6, 1.5],
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.66),
        n_s=52, n_u=18, name="lf_smoke",
    )
    # Flanking blooming vermilion-lotus petals + cloud volutes + red-jade beads
    lotus_r = union_all([
        _sculpted_petal(20.0, 11.5, z_foot=2.0, z_peak=7.2, cup_dip=0.16, n_s=28, n_u=16).rotate([0.0, 0.0, -38.0]).translate([18.0, 11.0, 0.0]),
        _sculpted_petal(18.0, 10.5, z_foot=2.0, z_peak=6.8, cup_dip=0.16, n_s=26, n_u=16).rotate([0.0, 0.0, -68.0]).translate([34.0, 8.0, 0.0]),
        _sculpted_cloud_curl(42.0, 2.0, scale=0.85, flip_x=False, z_foot=1.8, z_peak=6.4),
    ])
    center_gem = make_faceted_diamond_gem_mm(0.0, 22.0, 5.2, 7.4, z_base=4.5, z_girdle=8.0, z_apex=11.4)
    legs = _beveled_bar_2d((-9.0, 10.0), (-9.0, 20.0), width=4.6, z_thick=5.6, bevel=0.7) + _beveled_bar_2d((9.0, 10.0), (9.0, 20.0), width=4.6, z_thick=5.6, bevel=0.7)
    beads_r = union_all([make_domed_bead_mm(px, py, 2.5, 2.5, z_base=1.5, z_foot=4.8, z_peak=7.6, n_ang=18, n_rad=6) for (px, py) in [(24.0, 11.0), (44.0, 6.0), (14.0, 38.0)]])

    flat = clip_flat_back_mm(band + censer_bowl + censer_rim + legs + center_gem + mirror_x_union(smoke_r + lotus_r + beads_r))
    bridges = [
        (0.0, 11.0, 10.4, 2.6, 8.8, "y"),
        (-46.0, 5.8, 10.4, 2.6, 8.8, "y"),
        (46.0, 5.8, 10.4, 2.6, 8.8, "y"),
    ]
    return _wrap_with_clean_bridges(flat, r_horiz=80.5, r_vert=132.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c036_h02_twin_flame_nine_tail_lotus_medallion() -> mf.Manifold:
    """Fugue's sculpted Twin-Flame Nine-Tail Lotus sternum chest medallion."""
    # Layered 9-petal radiant fan-lotus crest symbolizing Tingyun SP / Fugue's Nine Tails!
    pad = _beveled_poly(_regular_poly(36, 26.0, 24.0), z_thick=5.8, bevel=1.3, name="fg_ch_pad")
    petals = []
    for k, deg in enumerate(np.linspace(-100.0, 100.0, 9)):
        L = 36.0 - 2.2 * abs(k - 4)
        petals.append(_sculpted_petal(L, 11.2, z_foot=2.2, z_peak=8.2 if k % 2 == 0 else 7.2, cup_dip=0.18, n_s=30, n_u=16).rotate([0.0, 0.0, float(deg)]).translate([0.0, -4.0, 0.0]))
    # Sweeping twin ascending C^2 fox-fire flame ribbons flanking left & right!
    flame_r = _ribbon_from_centerline(
        [(14.0, -24.0), (36.0, -14.0), (44.0, 8.0), (34.0, 30.0), (20.0, 42.0)],
        [3.6, 4.8, 5.0, 3.8, 1.6],
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=9.0),
        n_s=68, n_u=22, name="fg_ch_flm",
    )
    # Deep V-groove faceted vermilion Nihility-flame gemstone heart + lower cloud tie + 3 tassel eyelets
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 18.0, 9.8, 13.0, 5.6, 7.6, z_base=3.0, z_skirt=6.0, z_ridge=10.4, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.4, z_base=5.0, z_girdle=8.6, z_apex=12.6)
    cloud_lo_r = _sculpted_cloud_curl(10.0, -30.0, scale=0.88, flip_x=False, z_foot=2.0, z_peak=7.0)
    bot_tie = _beveled_bar_2d((0.0, -18.0), (0.0, -30.0), width=7.0, z_thick=5.6, bevel=0.8)
    eyelets = union_all([
        make_jump_ring_eyelet(ex, -30.5 if ex == 0.0 else -27.5, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
        for ex in (-16.0, 0.0, 16.0)
    ])

    solid = clip_flat_back_mm(pad + union_all(petals) + mirror_x_union(flame_r + cloud_lo_r) + bez + gem + bot_tie + eyelets)
    solid = add_flat_brooch_rig_mm(
        solid,
        brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x",
        magnets_xy=[(0.0, 0.0, 8.2)],
        stitches_xy=[(0.0, 16.0), (0.0, -16.0)],
    )
    return _ground_manifold(solid)


def _c036_h03_openwork_jade_censer_pendant() -> mf.Manifold:
    """Lingsha's pierced openwork circular jade censer waist pendant."""
    # High-res closed concave-fluted jade Bi-disc outer lattice ring!
    outer_ring = _beveled_ring_ribbon(28.0, 28.0, 36.0, 36.0, z_foot=2.0, z_rim=7.6, z_floor=5.4, n_seg=72, name="ls_pd_out")
    inner_ring = _beveled_ring_ribbon(14.5, 14.5, 20.0, 20.0, z_foot=2.2, z_rim=7.8, z_floor=5.8, n_seg=60, name="ls_pd_in")
    # 8 pierced filigree radial lattice spokes connecting inner & outer rings cleanly (genuine openwork!)
    spokes = union_all([
        _beveled_bar_2d((16.5 * math.cos(k * math.pi / 4.0), 16.5 * math.sin(k * math.pi / 4.0)),
                        (33.5 * math.cos(k * math.pi / 4.0), 33.5 * math.sin(k * math.pi / 4.0)),
                        width=4.6, z_thick=6.2, bevel=0.8)
        for k in range(8)
    ])
    # Central solid incense-burner jade boss with faceted vermilion flame gem!
    ctr_disc = _beveled_poly(_regular_poly(32, 16.5), z_thick=6.4, bevel=1.3, name="ls_pd_ctr")
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 9.2, z_base=3.8, z_girdle=7.4, z_apex=11.0)
    # Sculpted cloud-arch top suspension crown + oversized belt eyelet + 3 bottom tassel eyelets
    crown_r = _sculpted_cloud_curl(6.0, 30.0, scale=0.95, flip_x=False, z_foot=2.0, z_peak=7.2)
    e_top = make_jump_ring_eyelet(0.0, 50.0, outer_r=6.8, hole_r=3.4, z_base=0.0, z_top=5.2, bevel=0.8, n_seg=36)
    top_tie = _beveled_bar_2d((0.0, 33.0), (0.0, 46.0), width=7.2, z_thick=5.8, bevel=0.8)
    eyelets = union_all([
        make_jump_ring_eyelet(ex, -39.5 + (4.5 if ex != 0.0 else 0.0), outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
        for ex in (-16.0, 0.0, 16.0)
    ])
    beads = union_all([
        make_domed_bead_mm(32.0 * math.cos(k * math.pi / 4.0), 32.0 * math.sin(k * math.pi / 4.0), 2.5, 2.5, z_base=3.0, z_foot=6.8, z_peak=9.2, n_ang=18, n_rad=6)
        for k in range(8)
    ])

    solid = clip_flat_back_mm(outer_ring + inner_ring + spokes + ctr_disc + ctr_gem + mirror_x_union(crown_r) + e_top + top_tie + eyelets + beads)
    solid = add_flat_brooch_rig_mm(solid, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 11.0), (0.0, -11.0)])
    return _ground_manifold(solid)


def _c036_p01_cloud_flame_hairpin() -> mf.Manifold:
    """Lingsha & Fugue swept curling Xianzhou fox-fire & cloud hairpin with MW_66 tunnel."""
    flm = _ribbon_from_centerline([(-22.0, -6.0), (-8.0, 2.0), (8.0, 4.0), (22.0, 12.0)], [3.0, 4.8, 4.6, 1.8], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=7.2), n_s=48, n_u=18, name="lf_p1_f")
    pad = _beveled_poly(_regular_poly(24, 11.5, 9.0), z_thick=5.0, bevel=1.0, name="lf_p1_p")
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 4.8, 6.2, z_base=2.8, z_girdle=5.8, z_apex=8.6)
    solid = clip_flat_back_mm(flm + pad + gem)
    solid = add_flat_brooch_rig_mm(solid, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(solid)


def _c036_p02_red_jade_tassel_finial() -> mf.Manifold:
    """Lingsha & Fugue carved vermilion-jade lotus-lantern tassel drop finial."""
    petals = union_all([
        _sculpted_petal(13.5, 9.2, z_foot=2.0, z_peak=6.2, cup_dip=0.14, n_s=22, n_u=14).rotate([0.0, 0.0, deg])
        for deg in (-32.0, 0.0, 32.0, 148.0, 180.0, 212.0)
    ])
    core = make_domed_bead_mm(0.0, 0.0, 8.5, 11.0, z_base=0.0, z_foot=3.0, z_peak=7.4, n_ang=28, n_rad=9)
    e_top = make_jump_ring_eyelet(0.0, 15.8, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=30)
    e_bot = make_jump_ring_eyelet(0.0, -15.8, outer_r=3.8, hole_r=1.8, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=28)
    solid = clip_flat_back_mm(petals + core + e_top + e_bot)
    solid = apply_magnet_pocket(solid, 0.0, 0.0, dia=6.2, depth=1.9)
    return _ground_manifold(solid)


def _c036_p03_alchemy_collar_frog() -> mf.Manifold:
    """Lingsha & Fugue sculpted auspicious-cloud & flame collar frog clasp."""
    c_r = _sculpted_cloud_curl(3.0, -9.0, scale=0.88, flip_x=False, z_foot=2.0, z_peak=6.6)
    pad = _beveled_poly(_regular_poly(8, 15.5, 13.0, phase_deg=22.5), z_thick=5.2, bevel=1.1, name="lf_p3_p")
    gem = make_faceted_diamond_gem_mm(0.0, 1.5, 4.4, 6.2, z_base=2.8, z_girdle=5.8, z_apex=8.4)
    solid = clip_flat_back_mm(pad + mirror_x_union(c_r) + gem)
    solid = apply_click_in_clip_slot(solid, 0.0, 0.0, tang_w=6.4, tang_h=2.2, slot_depth_y=11.0, z_floor=1.2, open_dir="-y")
    return _ground_manifold(solid)


def _c036_h04_fugue_foxfire_shoulder_clasp() -> mf.Manifold:
    """Fugue's curved Fox-Fire & lotus-flame silk-shawl shoulder clasp."""
    arch = _ribbon_from_centerline(
        [(-52.0, -8.0), (-26.0, 8.0), (0.0, 12.0), (26.0, 8.0), (52.0, -8.0)],
        [6.6, 9.8, 11.6, 9.8, 6.6],
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.2),
        n_s=80, n_u=24, name="fg_sh_arch",
    )
    flame_r = _ribbon_from_centerline([(14.0, 14.0), (34.0, 22.0), (50.0, 14.0)], [3.4, 4.0, 1.8], prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=8.2), n_s=44, n_u=18, name="fg_sh_fl")
    petals = union_all([_sculpted_petal(18.0, 11.0, z_foot=2.8, z_peak=8.4, cup_dip=0.16, n_s=26, n_u=16).rotate([0.0, 0.0, deg]).translate([0.0, 6.0, 0.0]) for deg in (-48.0, 0.0, 48.0)])
    gem = make_faceted_diamond_gem_mm(0.0, 10.0, 5.4, 7.6, z_base=4.2, z_girdle=8.0, z_apex=11.8)
    flat = clip_flat_back_mm(arch + mirror_x_union(flame_r) + petals + gem)
    bridges = [(-26.0, 5.0, 14.0, 2.8, 10.0, "y"), (26.0, 5.0, 14.0, 2.8, 10.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=92.0, r_vert=135.0, bridge_specs=bridges, max_edge_mm=1.8)


def _c036_h05_lingsha_alchemy_sleeve_cuff() -> mf.Manifold:
    """Lingsha's curved Xianzhou Alchemy Commission lotus-cloud forearm cuff."""
    shell = _beveled_poly(
        _subdivide_polygon(np.array([
            [-38.0, -34.0], [0.0, -40.0], [38.0, -34.0], [42.0, 0.0],
            [38.0, 34.0], [0.0, 42.0], [-38.0, 34.0], [-42.0, 0.0],
        ], dtype=np.float64), max_edge=3.8),
        z_thick=5.4, bevel=1.3, bot_bevel=0.3, name="ls_cf_sh",
    )
    petals = union_all([_sculpted_petal(20.0, 12.0, z_foot=3.2, z_peak=8.6, cup_dip=0.16, n_s=26, n_u=16).rotate([0.0, 0.0, k * 60.0]) for k in range(6)])
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.6, z_base=5.0, z_girdle=8.6, z_apex=11.8)
    cloud_r = _sculpted_cloud_curl(18.0, -18.0, scale=0.82, flip_x=False, z_foot=3.2, z_peak=7.8)
    flat = clip_flat_back_mm(shell + petals + gem + mirror_x_union(cloud_r))
    bridges = [(0.0, 18.0, 16.0, 3.0, 10.0, "y"), (0.0, -18.0, 16.0, 3.0, 10.0, "y")]
    return _wrap_with_clean_bridges(flat, r_horiz=50.0, r_vert=None, bridge_specs=bridges, max_edge_mm=1.8)


def _c036_p04_fugue_waist_charm_plaque() -> mf.Manifold:
    """Fugue's carved vermilion-jade nine-tail waist sash charm plaque."""
    base = _beveled_poly(_regular_poly(6, 20.0, 24.0, phase_deg=90.0), z_thick=5.4, bevel=1.2, name="fg_p4_b")
    petals = union_all([_sculpted_petal(16.0, 9.5, z_foot=3.0, z_peak=7.6, cup_dip=0.14, n_s=24, n_u=14).rotate([0.0, 0.0, deg]).translate([0.0, -4.0, 0.0]) for deg in (-48.0, 0.0, 48.0)])
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 4.8, 6.8, z_base=4.0, z_girdle=7.0, z_apex=9.8)
    e_top = make_jump_ring_eyelet(0.0, 26.0, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=30)
    solid = clip_flat_back_mm(base + petals + gem + e_top)
    solid = apply_magnet_pocket(solid, 0.0, -2.0, dia=8.2, depth=1.95)
    return _ground_manifold(solid)


def build_c036_spec() -> dict:
    return {
        "code": "C036",
        "slug": "Lingsha_And_Fugue",
        "name": "Lingsha & Fugue (Xianzhou Alchemy & Tingyun SP)",
        "palette": ["#DFB04C", "#A82430"],
        "notes": "Canonical Xianzhou Alchemy & Tingyun SP Duo Pack combining Lingsha's curved Incense-Censer filigree hair crown, openwork circular jade censer waist pendant & curved Alchemy forearm cuff with Fugue's sculpted Twin-Flame Nine-Tail Lotus sternum chest medallion & curved Fox-Fire shoulder-shawl clasp, plus cloud-flame hairpins, red-jade tassel finials, Alchemy Commission collar frogs & Fugue waist charm plaques. Fugue's soft cascading plush Nine-Tail Foxian harness is cleanly flagged for soft-craft rather than rigid FDM.",
        "flagged": [
            {
                "name": "Fugue Nine-Tail Plush Fox Tails",
                "print_qty": 1,
                "ref_file": "02_lingsha_and_fugue_wiki_character_fugue_splash_art.jpg",
                "reason": "Soft cascading multi-tail plush faux-fur Foxian nine-tail harness with gradient vermilion-cream tips — genuinely organic soft-craft fur assembly cleanly flagged rather than approximated in rigid FDM (0 Tripo).",
                "crop_frac": (0.04, 0.18, 0.96, 0.96),
            }
        ],
        "parts": [
            {"id": "H01", "slug": "Lingsha_Incense_Censer_Filigree_Hair_Crown_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Lingsha Crown / Hair Ornament", "mount": "3x Hidden MW_66 10.4mm underside hair-clip bridges", "plate_group": "main",
             "builder": _c036_h01_incense_censer_hair_crown},
            {"id": "H02", "slug": "Fugue_Twin_Flame_Nine_Tail_Lotus_Chest_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Fugue Center Chest / Sternum", "mount": "28mm brooch pin bay + Ø8x2mm magnet + 2x stitch tunnels + 3x tassel eyelets", "plate_group": "accent",
             "builder": _c036_h02_twin_flame_nine_tail_lotus_medallion},
            {"id": "H03", "slug": "Lingsha_Openwork_Jade_Censer_Waist_Pendant", "qty": 1, "hero": True, "curved": False, "symmetric": True,
             "zone": "Lingsha Front Waist Pendant", "mount": "Oversized belt eyelet + 3x tassel eyelets + flush Ø8x2mm magnet + 2x stitch tunnels", "plate_group": "main",
             "builder": _c036_h03_openwork_jade_censer_pendant},
            {"id": "H04", "slug": "Fugue_Foxfire_Shoulder_Shawl_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Fugue Silk Shawl Shoulder Clasp", "mount": "2x Hidden 14mm underside shawl strap bridges", "plate_group": "accent",
             "builder": _c036_h04_fugue_foxfire_shoulder_clasp},
            {"id": "H05", "slug": "Lingsha_Alchemy_Forearm_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "symmetric": True,
             "zone": "Lingsha Forearm Sleeve Cuffs (L/R)", "mount": "2x Hidden 16mm underside forearm strap bridges", "plate_group": "main",
             "builder": _c036_h05_lingsha_alchemy_sleeve_cuff},
            {"id": "P01", "slug": "Cloud_Flame_Hairpin", "qty": 2, "hero": False, "curved": False, "symmetric": False,
             "zone": "Lingsha & Fugue Side Hair Clips", "mount": "Dead-flat Z=0 MW_66 hair-clip tunnel", "plate_group": "main",
             "builder": _c036_p01_cloud_flame_hairpin},
            {"id": "P02", "slug": "Red_Jade_Tassel_Finial", "qty": 4, "hero": False, "curved": False, "symmetric": True,
             "zone": "Waist & Sleeve Silk Tassels", "mount": "Top/bottom eyelets + flush Ø6x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c036_p02_red_jade_tassel_finial},
            {"id": "P03", "slug": "Alchemy_Commission_Collar_Frog", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Robe Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main",
             "builder": _c036_p03_alchemy_collar_frog},
            {"id": "P04", "slug": "Fugue_Nine_Tail_Waist_Charm_Plaque", "qty": 2, "hero": False, "curved": False, "symmetric": True,
             "zone": "Fugue Hip Sash Charms (L/R)", "mount": "Top eyelet + flush Ø8x2mm rear magnet pocket", "plate_group": "accent",
             "builder": _c036_p04_fugue_waist_charm_plaque},
        ],
    }


# ---------------------------------------------------------------------------
# 2. Spec Registry, Fast Geometry Pre-Audit, Full Runner & Hero Collage
# ---------------------------------------------------------------------------
SPEC_BUILDERS = {
    "C025": build_c025_spec,
    "C026": build_c026_spec,
    "C027": build_c027_spec,
    "C028": build_c028_spec,
    "C029": build_c029_spec,
    "C030": build_c030_spec,
    "C031": build_c031_spec,
    "C032": build_c032_spec,
    "C033": build_c033_spec,
    "C034": build_c034_spec,
    "C035": build_c035_spec,
    "C036": build_c036_spec,
}


def run_geometry_preflight(codes: list[str]) -> bool:
    """Fast local geometry/richness/symmetry/genus/manifold preflight BEFORE .3mf & Blender."""
    from scipy.spatial import cKDTree
    from cosplay_series_engine import _check_flat_rear_mount_cavity, _compute_mesh_genus_and_euler
    from mw99_hero_sculpt_engine import export_strict_hero_stl
    from genshin_hardware_primitives import export_verified_stl

    ok_all = True
    with tempfile.TemporaryDirectory(prefix="mw101_b3_pre_") as td:
        td_p = Path(td)
        for code in codes:
            spec = SPEC_BUILDERS[code]()
            print(f"\n=== PREFLIGHT {code} ({spec['slug']}) ===", flush=True)
            for pdef in spec["parts"]:
                uid = pdef["id"]
                is_hero = bool(pdef.get("hero", False)) or uid.startswith("H")
                is_curved = bool(pdef.get("curved", False))
                stl_p = td_p / f"{code}_{uid}.stl"
                try:
                    sol = pdef["builder"]()
                    if not isinstance(sol, mf.Manifold):
                        sol = build123d_to_manifold(sol, name=f"{code}_{uid}")
                    rep = export_strict_hero_stl(sol, stl_p, 1) if is_hero else export_verified_stl(sol, stl_p, 1)
                    tm = trimesh.load(stl_p, force="mesh")
                    tris = int(rep["triangles"])
                    bb = tm.bounds
                    dx, dy, dz = bb[1] - bb[0]
                    uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                    n_fac = max(1, int(len(tm.facets)))
                    tpf = float(tris) / float(n_fac)
                    errs = []
                    if is_hero:
                        if tris < 2000:
                            errs.append(f"tris={tris}<2000")
                        if uniq_n < 600 and tpf > 10.0:
                            errs.append(f"uniq_n={uniq_n}<600 & t/f={tpf:.1f}>10")
                    else:
                        if tris < 250:
                            errs.append(f"tris={tris}<250")
                    if dx > 230.0 or dy > 230.0 or dz < 2.2:
                        errs.append(f"dims={dx:.1f}x{dy:.1f}x{dz:.1f}")
                    if pdef.get("symmetric"):
                        verts = np.asarray(tm.vertices, dtype=np.float64)
                        tree = cKDTree(verts)
                        step = max(1, len(verts) // 3000)
                        s = verts[::step].copy()
                        s[:, 0] = -s[:, 0]
                        dists, _ = tree.query(s, k=1)
                        if float(np.mean(dists)) > 0.35:
                            errs.append(f"sym={float(np.mean(dists)):.3f}>0.35")
                    ml = pdef["mount"].lower()
                    if pdef.get("check_rear_mount", True):
                        if (not is_curved) and any(k in ml for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot")):
                            if not _check_flat_rear_mount_cavity(tm, dz):
                                errs.append("NO_REAR_CAVITY")
                        elif is_curved and any(k in ml for k in ("bridge", "eyelet", "rig", "strap", "elastic")):
                            g, _ = _compute_mesh_genus_and_euler(tm)
                            if g < 1:
                                errs.append(f"GENUS={g}<1")
                    status = "OK" if not errs else f"FAIL({'; '.join(errs)})"
                    if errs:
                        ok_all = False
                    print(
                        f"  [{status:4s}] {uid:4s} {pdef['slug']:46s} | {dx:5.1f}x{dy:5.1f}x{dz:4.1f} | "
                        f"tris={tris:6,d} | uniq_n={uniq_n:5,d} | t/f={tpf:4.1f}",
                        flush=True,
                    )
                except Exception as exc:
                    ok_all = False
                    print(f"  [ERR ] {uid:4s} {pdef['slug']}: {exc}", flush=True)
    return ok_all


def audit_all_36_p_shas_and_heroes() -> dict:
    """Verify audit_series_distinctness across ALL 36 MW_101 characters + zero unflagged duplicate P* SHAs."""
    root = get_series_root("MW_101")
    dist = audit_series_distinctness(root)
    p_sha_map: dict[str, list[str]] = {}
    for cdir in sorted(root.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        for p in m.get("pieces", []):
            uid = str(p["id"])
            if uid.startswith("H") or p.get("mw99_bespoke_hero") or p.get("shared_utility") or p.get("optional_clean"):
                continue
            stl_p = cdir / "05_Final_STL_Under500k" / p["file"]
            if stl_p.exists():
                sha = hashlib.sha256(stl_p.read_bytes()).hexdigest()
                p_sha_map.setdefault(sha, []).append(f"{m['code']}:{uid}:{p['file']}")
    dup_p = {k: v for k, v in p_sha_map.items() if len(v) >= 2}
    print(f"\n[DISTINCTNESS 36-CHAR AUDIT] chars={dist['characters_scanned']}, heroes={dist['heroes_scanned']}, dup_heroes={len(dist['duplicates'])}, dup_unflagged_P_shas={len(dup_p)}", flush=True)
    if dist["duplicates"]:
        print("  DUP HEROES:", dist["duplicates"])
    if dup_p:
        print("  DUP P SHAS:", dup_p)
    return {"distinctness": dist, "dup_p_shas": dup_p}


def compose_heroes_collage(codes: list[str]) -> Path:
    """Stitch all 12 Bespoke Heroes Proof PNGs into a crisp 1280px visual inspection collage."""
    root = get_series_root("MW_101")
    out_jpg = Path(tempfile.gettempdir()) / "mw101_b3_heroes_collage.jpg"
    imgs: list[tuple[str, Path]] = []
    for code in codes:
        spec = SPEC_BUILDERS[code]()
        p = root / f"{code}_{spec['slug']}_Accessories" / "07_Real_Print_Photos" / f"05_MW_101_{code}_Bespoke_Heroes_Proof.png"
        if p.exists():
            imgs.append((f"{code} {spec['slug']}", p))
    if not imgs:
        raise RuntimeError("No bespoke hero proof PNGs found to stitch!")

    cols = 2
    rows = (len(imgs) + cols - 1) // cols
    cell_w, cell_h = 640, 380
    header_h = 40
    canvas = Image.new("RGB", (cols * cell_w, header_h + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, header_h], fill=(28, 34, 48))
    draw.text((14, 12), f"MW_101 Batch 3 (C025-C036) Bespoke Orthographic Heroes Visual QA Collage ({len(imgs)}/12)", fill=(255, 224, 120))
    for idx, (lbl, ip) in enumerate(imgs):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, header_h + r * cell_h
        im = Image.open(ip).convert("RGB")
        im.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + (cell_h - im.height) // 2))
    canvas.save(out_jpg, quality=90)
    print(f"[COLLAGE] Saved {canvas.width}x{canvas.height} hero QA collage -> {out_jpg}", flush=True)
    return out_jpg


def main() -> None:
    ap = argparse.ArgumentParser(description="MW_101 Honkai: Star Rail Batch 3 (C025-C036)")
    ap.add_argument("--pull-refs", action="store_true", help="Pull canonical references & proof sheet")
    ap.add_argument("--test-geometry", action="store_true", help="Fast geometry/richness/manifold preflight")
    ap.add_argument("--codes", nargs="*", default=None, help="Subset of codes e.g. C025 C026")
    ap.add_argument("--no-blender", action="store_true", help="Skip Blender renders (debug only)")
    ap.add_argument("--rebuild-index", action="store_true", help="Rebuild MW_101 root MODEL_LISTING.md & verify 36-char distinctness")
    ap.add_argument("--collage", action="store_true", help="Compose 1280px hero QA collage")
    args = ap.parse_args()

    codes = [c.upper() for c in args.codes] if args.codes else sorted(SPEC_BUILDERS.keys())

    if args.pull_refs:
        pull_all_b3_references()
        return

    if args.test_geometry:
        ok = run_geometry_preflight(codes)
        sys.exit(0 if ok else 1)

    if args.collage and not args.rebuild_index and args.codes is None:
        compose_heroes_collage(codes)
        return

    manifests = []
    for code in codes:
        spec = SPEC_BUILDERS[code]()
        m = run_series_character_build(
            "MW_101",
            spec,
            render_blender=not args.no_blender,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        manifests.append(m)

    if args.rebuild_index or len(codes) == len(SPEC_BUILDERS):
        idx_p = rebuild_series_index("MW_101")
        print(f"\n[INDEX REBUILT] {idx_p}", flush=True)
        aud = audit_all_36_p_shas_and_heroes()
        if not aud["distinctness"]["passed"] or aud["dup_p_shas"]:
            raise RuntimeError("36-character distinctness or P-SHA audit FAILED!")

    if not args.no_blender:
        compose_heroes_collage(sorted(SPEC_BUILDERS.keys()) if args.rebuild_index else codes)


if __name__ == "__main__":
    main()
