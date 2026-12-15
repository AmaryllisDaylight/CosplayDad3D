#!/usr/bin/env python3
"""
`@CosplayDad3D` MW_107 — Valorant (`C001`–`C014`) Engineered Cosplay Accessories
================================================================================
Wave 2 Worker 2C — 100% Zero-Tripo, 100% Watertight 2-Manifold Procedural CAD Pipeline.
Riot Games Legal Jibber Jabber (`GREEN_FREE_ONLY`): 100% scratch-built parametric CAD,
100% FREE non-commercial cosplay download only, zero official corporate logos/watermarks.

Builds 14 canonical Valorant agent cosplay accessory packs (`C001`–`C014`):
  - C001 Jett           (Duelist)
  - C002 Sage           (Sentinel)
  - C003 Viper          (Controller)         [Mannequin Respirator H01a/H01b]
  - C004 Killjoy        (Sentinel)           [Curved Round Tech Glasses IPD=64mm]
  - C005 Clove          (Controller)
  - C006 Chamber        (Sentinel)           [Curved Hex Gold Glasses IPD=64mm]
  - C007 Yoru           (Duelist)            [Mannequin Oni-Tech Mask H01a/H01b]
  - C008 Omen           (Controller)         [Mannequin 3-Slit Faceplate H01a/H01b]
  - C009 Neon           (Duelist)
  - C010 Raze           (Duelist)            [Hollowed Tactical Headphone Earcups]
  - C011 Deadlock       (Sentinel)           [Curved Ståhl-Tech Forearm Gauntlet]
  - C012 Fade           (Initiator)
  - C013 Iso & Reyna    (Duelists)
  - C014 Skye & Cypher  (Initiator/Sentinel) [Mannequin Cypher Cyber-Mask H01a/H01b]

Usage:
    python scripts/mw107_valorant_c001_c014.py --pull-refs
    python scripts/mw107_valorant_c001_c014.py --build [--only C001,C003] [--no-render]
    python scripts/mw107_valorant_c001_c014.py --index
    python scripts/mw107_valorant_c001_c014.py --collage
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
    _mirror_left_half_contour_to_closed_ccw,
    build_mannequin_fitted_mask_shell,
)
from cosplay_ref_puller import (
    CharacterRefQuery,
    WIKI_HEADERS as REF_WIKI_HEADERS,
    _download_and_verify_image_ram,
    fetch_shopify_collection_catalog,
    fetch_wiki_canonical_images,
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
    _bd_to_manifold,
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
    make_curved_respirator_or_visor,
    make_dog_tag_or_keychain_fob,
    make_kunai_or_holster_clip,
    make_pocket_watch_or_clock_dial,
    make_tactical_headphone_cup,
    make_tactical_id_card_holder,
    make_tactical_qr_buckle,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_click_in_clip_slot,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    build_click_in_collar_pinch_clip,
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
    build_sculpted_ribbon_mm,
    clip_flat_back_mm,
    make_beveled_diamond_bezel_mm,
    make_domed_bead_mm,
    make_faceted_diamond_gem_mm,
    make_mw99_rear_bridge_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_107"
WIKI_API_VALORANT = "https://valorant.fandom.com/api.php"


# ===========================================================================
# 1. SHARED GEOMETRY MICRO-HELPERS (Zero Flat Padding — 100% Genuine Sculpted CAD)
# ===========================================================================
def _poly_circle(cx: float, cy: float, rx: float, ry: float, n: int = 44) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _poly_hex(cx: float, cy: float, rx: float, ry: float, rot_deg: float = 30.0) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.radians(rot_deg)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _make_blunt_pyramid_spike(
    cx: float,
    cy: float,
    base_rx: float,
    base_ry: float,
    z_base: float,
    z_tip: float,
    n_sides: int = 4,
    rot_deg: float = 45.0,
) -> mf.Manifold:
    """Con-safe faceted armor pyramid spike with >= 1.5 mm flat safety apex."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + math.radians(rot_deg)
    r_bot = np.column_stack([cx + base_rx * np.cos(ang), cy + base_ry * np.sin(ang)])
    r_mid = np.column_stack([cx + 0.90 * base_rx * np.cos(ang), cy + 0.90 * base_ry * np.sin(ang)])
    tip_r = max(0.85, min(1.4, 0.18 * min(base_rx, base_ry)))
    r_top = np.column_stack([cx + tip_r * np.cos(ang), cy + tip_r * np.sin(ang)])
    return make_prism_from_rings(
        rings_xy=[r_bot, r_mid, r_top],
        rings_z=[z_base, z_base + 1.2, z_tip],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy, z_tip + 0.3],
        name="blunt_spike",
    )


def _make_faceted_hex_gem(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    z_base: float = 2.0,
    z_girdle: float = 5.4,
    z_table: float = 9.2,
    rot_deg: float = 90.0,
    name: str = "hex_gem",
) -> mf.Manifold:
    """Emerald-cut faceted hexagonal crystal gem with flat specular crown table."""
    g = _poly_hex(0.0, 0.0, rx, ry, rot_deg=rot_deg)
    t = g * 0.52
    g_out = g * 1.03
    g[:, 0] += cx
    g[:, 1] += cy
    t[:, 0] += cx
    t[:, 1] += cy
    g_out[:, 0] += cx
    g_out[:, 1] += cy
    return make_prism_from_rings(
        rings_xy=[g_out, g, t],
        rings_z=[z_base, z_girdle, z_table],
        close_bot_pt=[cx, cy, z_base],
        close_top_pt=[cx, cy, z_table + 0.25],
        name=name,
    )


def _make_collar_pinch_tip(
    w_mm: float = 30.0,
    h_mm: float = 42.0,
    z_thick: float = 5.6,
    style: str = "aero",
) -> mf.Manifold:
    """Angular cosplay collar-tip armor plaque with hidden rear click-in clip slot & stitch tunnel."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if style == "aero":
        outer = _ensure_ccw(np.array([
            [-hw, hh], [hw, hh], [0.88 * hw, -0.05 * hh], [0.0, -hh], [-0.88 * hw, -0.05 * hh],
        ], dtype=np.float64))
    elif style == "hex_jade":
        outer = _ensure_ccw(np.array([
            [-0.78 * hw, hh], [0.78 * hw, hh], [hw, 0.42 * hh], [0.76 * hw, -0.46 * hh],
            [0.0, -hh], [-0.76 * hw, -0.46 * hh], [-hw, 0.42 * hh],
        ], dtype=np.float64))
    else:  # hazard
        outer = _ensure_ccw(np.array([
            [-hw, hh], [hw, hh], [hw, -0.30 * hh], [0.55 * hw, -hh], [-0.55 * hw, -hh], [-hw, -0.30 * hh],
        ], dtype=np.float64))

    slab = _beveled_poly(outer, z_thick=z_thick, bevel=1.2, bot_bevel=0.30, name=f"collar_{style}")
    # Sculpted top relief V-chevrons / gem / hex bolts
    parts = [slab]
    if style == "aero":
        rib_r = _beveled_bar_2d((0.0, -0.72 * hh), (0.64 * hw, 0.62 * hh), width=3.4, z_thick=z_thick + 1.1, bevel=0.6)
        parts.append(mirror_x_union(rib_r))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.10 * hh, 3.6, 5.4, z_base=2.4, z_girdle=z_thick + 0.3, z_apex=z_thick + 1.8))
        parts.append(mirror_x_union(make_domed_bead_mm(0.58 * hw, 0.68 * hh, 1.9, 1.9, z_base=2.0, z_foot=z_thick - 0.3, z_peak=z_thick + 0.9, n_ang=18, n_rad=6)))
    elif style == "hex_jade":
        inner = _offset_polygon_inward(outer, 4.2)
        bay = _beveled_poly(inner, z_thick=2.0, bevel=0.5, z_base=z_thick - 1.3, bot_bevel=0.0, name="jade_bay")
        parts[0] = slab - bay
        parts.append(_make_faceted_hex_gem(0.0, 0.02 * hh, 5.2, 7.6, z_base=2.2, z_girdle=z_thick - 0.1, z_table=z_thick + 1.4))
        parts.append(mirror_x_union(make_domed_bead_mm(0.56 * hw, 0.56 * hh, 1.8, 1.8, z_base=2.0, z_foot=z_thick - 0.3, z_peak=z_thick + 0.8, n_ang=18, n_rad=6)))
    else:
        for yy in (-0.36 * hh, 0.10 * hh, 0.54 * hh):
            parts.append(_chamfered_box(1.18 * hw, 3.0, 1.6, bevel=0.4, cx=0.0, cy=yy, z0=z_thick - 0.5))
        parts.append(mirror_x_union(_hex_bolt_boss(0.60 * hw, 0.68 * hh, 2.0, z_thick - 1.6, z_thick + 0.5)))
        parts.append(make_domed_bead_mm(0.0, -0.68 * hh, 2.0, 2.0, z_base=2.0, z_foot=z_thick - 0.2, z_peak=z_thick + 0.9, n_ang=18, n_rad=6))

    m = clip_flat_back(union_all(parts), z_min=0.0)
    m = apply_click_in_clip_slot(m, cx=0.0, cy=0.14 * hh, tang_w=5.6, tang_h=2.2, slot_depth_y=12.0, z_floor=1.2, open_dir="+y")
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-0.38 * hh, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def _make_armor_stud_plaque(
    w_mm: float = 24.0,
    h_mm: float = 28.0,
    z_base_h: float = 4.6,
    spike_h: float = 8.4,
    shape: str = "diamond",
) -> mf.Manifold:
    """Compact cosplay jacket/gauntlet armor stud with hidden rear stitch tunnel & Ø6.2mm magnet pocket."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if shape == "diamond":
        outer = _ensure_ccw(np.array([[0.0, hh], [-hw, 0.0], [0.0, -hh], [hw, 0.0]], dtype=np.float64))
    elif shape == "oct":
        ang = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
        outer = _ensure_ccw(np.column_stack([hw * np.cos(ang), hh * np.sin(ang)]))
    else:  # star4
        outer = _ensure_ccw(np.array([
            [0.0, hh], [-0.42 * hw, 0.42 * hh], [-hw, 0.0], [-0.42 * hw, -0.42 * hh],
            [0.0, -hh], [0.42 * hw, -0.42 * hh], [hw, 0.0], [0.42 * hw, 0.42 * hh],
        ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=z_base_h, bevel=1.1, bot_bevel=0.30, name="stud_base")
    bez = make_beveled_diamond_bezel_mm(
        0.0, 0.0, 0.72 * hw, 0.72 * hh, 0.54 * hw, 0.54 * hh, 0.34 * hw, 0.34 * hh,
        z_base=0.0, z_skirt=2.4, z_ridge=z_base_h + 1.0, z_groove=z_base_h - 0.5,
    )
    if spike_h > z_base_h + 2.5:
        top = _make_blunt_pyramid_spike(0.0, 0.0, 0.52 * hw, 0.52 * hh, z_base=z_base_h - 0.8, z_tip=spike_h, n_sides=4, rot_deg=0.0)
    else:
        top = make_faceted_diamond_gem_mm(0.0, 0.0, 0.40 * hw, 0.42 * hh, z_base=z_base_h - 0.8, z_girdle=z_base_h + 0.6, z_apex=spike_h)
    m = clip_flat_back(union_all([base, bez, top]), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.3, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 2. CANONICAL REFERENCE QUERIES (Zero Alt-Skins / Zero Empty Folders)
# ===========================================================================
def get_valorant_ref_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            code="C001", slug="Jett", name="Jett (Duelist)",
            search_terms=["jett"],
            wiki_titles=["Jett"],
        ),
        CharacterRefQuery(
            code="C002", slug="Sage", name="Sage (Sentinel)",
            search_terms=["sage"],
            extra_deny=["new battle suit"],
            wiki_titles=["Sage"],
        ),
        CharacterRefQuery(
            code="C003", slug="Viper", name="Viper (Controller)",
            search_terms=["viper"],
            wiki_titles=["Viper"],
        ),
        CharacterRefQuery(
            code="C004", slug="Killjoy", name="Killjoy (Sentinel)",
            search_terms=["killjoy"],
            wiki_titles=["Killjoy"],
        ),
        CharacterRefQuery(
            code="C005", slug="Clove", name="Clove (Controller)",
            search_terms=["clove"],
            wiki_titles=["Clove"],
        ),
        CharacterRefQuery(
            code="C006", slug="Chamber", name="Chamber (Sentinel)",
            search_terms=["chamber"],
            wiki_titles=["Chamber", "File:Chamber_Artwork_Full.png", "File:Chamber_(Full).png"],
            direct_urls=[
                ("valapi_chamber_full", "https://media.valorant-api.com/agents/22697a3d-45bf-8dd7-4fec-84a9e28c69d7/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C007", slug="Yoru", name="Yoru (Duelist)",
            search_terms=["yoru"],
            allow_keywords=["prop"],
            wiki_titles=["Yoru", "File:Yoru_Artwork_Full.png", "File:Dimensional_Drift.png"],
            direct_urls=[
                ("valapi_yoru_full", "https://media.valorant-api.com/agents/7f94d92c-4234-0a36-9646-3a87eb8b5c89/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C008", slug="Omen", name="Omen (Controller)",
            search_terms=["omen"],
            wiki_titles=["Omen", "File:Omen_Artwork_Full.png"],
        ),
        CharacterRefQuery(
            code="C009", slug="Neon", name="Neon (Duelist)",
            search_terms=["neon"],
            wiki_titles=["Neon"],
        ),
        CharacterRefQuery(
            code="C010", slug="Raze", name="Raze (Duelist)",
            search_terms=["raze"],
            wiki_titles=["Raze"],
        ),
        CharacterRefQuery(
            code="C011", slug="Deadlock", name="Deadlock (Sentinel)",
            search_terms=["deadlock"],
            wiki_titles=["Deadlock"],
        ),
        CharacterRefQuery(
            code="C012", slug="Fade", name="Fade (Initiator)",
            search_terms=["fade"],
            wiki_titles=["Fade"],
        ),
        CharacterRefQuery(
            code="C013", slug="Iso_Reyna", name="Iso & Reyna (Duelists)",
            search_terms=["iso", "reyna"],
            wiki_titles=["Iso", "Reyna"],
        ),
        CharacterRefQuery(
            code="C014", slug="Skye_Cypher", name="Skye & Cypher (Initiator & Sentinel)",
            search_terms=["skye", "cypher"],
            wiki_titles=["Cypher", "Skye"],
        ),
    ]


def _download_non_avif_image_ram(url: str, timeout: int = 25) -> tuple[bytes, int, int, str] | None:
    """Download canonical wiki/API image with non-AVIF Accept headers (decodes PNG/JPG/WebP cleanly in Pillow)."""
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": REF_WIKI_HEADERS["User-Agent"],
            "Accept": "image/png,image/jpeg,image/webp,*/*;q=0.8",
        })
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except Exception:
        return None
    if len(raw) < 6 * 1024:
        return None
    try:
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
            w, h = im.size
            fmt = (im.format or "").upper()
            if min(w, h) < 280:
                return None
            if fmt == "PNG":
                return (raw, w, h, ".png")
            if fmt in ("JPEG", "JPG"):
                return (raw, w, h, ".jpg")
            buf = io.BytesIO()
            im.convert("RGB").save(buf, format="JPEG", quality=92)
            out_bytes = buf.getvalue()
            if len(out_bytes) < 6 * 1024:
                return None
            return (out_bytes, w, h, ".jpg")
    except Exception:
        return None


def _supplement_canonical_refs(
    series_root: Path,
    folder_name: str,
    urls: list[tuple[str, str]],
    tag_slug: str,
    max_add: int = 2,
) -> None:
    """Append verified official wiki/API/Uwowo reference images into 01_Reference_Photos/ & reference_sources.json."""
    ref_dir = series_root / folder_name / "01_Reference_Photos"
    src_json = ref_dir / "reference_sources.json"
    if not ref_dir.exists() or not src_json.exists():
        return
    meta = json.loads(src_json.read_text(encoding="utf-8"))
    images = list(meta.get("images", []))
    seen_sha = {im.get("sha256", "") for im in images}
    seen_url = {im.get("url", "") for im in images}

    added = 0
    for src_tag, url in urls:
        if url in seen_url:
            continue
        res = _download_non_avif_image_ram(url)
        if res is None:
            continue
        data, w, h, ext = res
        sha = hashlib.sha256(data).hexdigest()
        if sha in seen_sha:
            continue
        seen_sha.add(sha)
        seen_url.add(url)
        idx = len(images) + 1
        fname = f"{idx:02d}_{tag_slug}_{src_tag}{ext}"
        (ref_dir / fname).write_bytes(data)
        images.append({
            "file": fname,
            "source": src_tag,
            "kind": f"{src_tag}_{tag_slug}",
            "w": w,
            "h": h,
            "kb": round(len(data) / 1024.0, 1),
            "sha256": sha,
            "url": url,
        })
        added += 1
        if added >= max_add:
            break
    if added > 0:
        meta["images"] = images
        atomic_write_text(src_json, json.dumps(meta, indent=2))
        print(f"  [SUPP] Added {added} canonical ref(s) for '{tag_slug}' in {folder_name}", flush=True)


def pull_all_mw107_refs() -> Path:
    proof_out = Path(tempfile.gettempdir()) / "mw107_valorant_refs_proof.png"
    queries = get_valorant_ref_queries()
    res = pull_series_references(SERIES_CODE, queries, proof_out=proof_out, max_imgs_per_char=6)
    series_root = get_series_root(SERIES_CODE)

    # Remove stale MISSING_REFERENCES_LOG.md if all 14 agents succeeded!
    if all(r.get("status") == "FOUND" for r in res.values()):
        miss_log = series_root / "MISSING_REFERENCES_LOG.md"
        if miss_log.exists():
            miss_log.unlink()

    # Supplement Chamber (wiki full artworks), Yoru (wiki full), Reyna (Uwowo + official portrait), Cypher (official portrait + concept sheet)!
    ch_wiki = [("wiki", u) for _, u in fetch_wiki_canonical_images(WIKI_API_VALORANT, ["Chamber"], max_images=3)]
    _supplement_canonical_refs(series_root, "C006_Chamber_Accessories", ch_wiki, "chamber_wiki", max_add=2)

    yo_urls = [
        ("valapi", "https://media.valorant-api.com/agents/7f94d92c-4234-0a36-9646-3a87eb8b5c89/fullportrait.png"),
    ] + [("wiki", u) for _, u in fetch_wiki_canonical_images(WIKI_API_VALORANT, ["Yoru"], max_images=2)]
    _supplement_canonical_refs(series_root, "C007_Yoru_Accessories", yo_urls, "yoru_agent", max_add=2)

    # Pull Uwowo Reyna costume + official Reyna portrait for C013
    uw_prods = fetch_shopify_collection_catalog("uwowo", "valorant")
    reyna_urls: list[tuple[str, str]] = []
    for p in uw_prods:
        if "reyna" in p.get("title", "").lower() and "costume" in p.get("title", "").lower():
            for u in p.get("gallery_images", [])[:2]:
                reyna_urls.append(("uwowo", u))
    reyna_urls.append(("valapi", "https://media.valorant-api.com/agents/a3bfb853-43b2-7238-a4f1-ad90e9e46bcc/fullportrait.png"))
    _supplement_canonical_refs(series_root, "C013_Iso_Reyna_Accessories", reyna_urls, "reyna_agent", max_add=2)

    # Pull official Cypher portrait + concept sheet for C014
    cyph_urls = [
        ("valapi", "https://media.valorant-api.com/agents/117ed9e3-49f3-6512-3ccf-0cada7e3823b/fullportrait.png"),
    ] + [("wiki", u) for _, u in fetch_wiki_canonical_images(WIKI_API_VALORANT, ["Cypher"], max_images=3)]
    _supplement_canonical_refs(series_root, "C014_Skye_Cypher_Accessories", cyph_urls, "cypher_agent", max_add=2)

    # Rebuild 1280px contact proof sheet including ALL 14 agents & both characters of dual packs!
    tiles: list[tuple[str, Path]] = []
    for q in queries:
        ref_dir = series_root / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos"
        src_p = ref_dir / "reference_sources.json"
        if not src_p.exists():
            continue
        imgs = json.loads(src_p.read_text(encoding="utf-8")).get("images", [])
        if not imgs:
            continue
        picks = [imgs[0]]
        if len(imgs) >= 2:
            picks.append(imgs[-1] if q.code in ("C006", "C007", "C013", "C014") else imgs[1])
        for sm in picks:
            p = ref_dir / sm["file"]
            if p.exists():
                tiles.append((f"{q.code} {q.slug} | {sm['source']} ({sm['w']}x{sm['h']})", p))

    if tiles:
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        tw, th = 320, 320
        hdr = 42
        canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (18, 20, 26))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(32, 36, 52))
        found_cnt = sum(1 for r in res.values() if r.get("status") == "FOUND")
        draw.text((12, 12), f"MW_107 Valorant Canonical Reference Proof | {found_cnt}/14 Agents Verified (0 Alt-Skins)", fill=(255, 232, 128))
        for i, (lbl, imp) in enumerate(tiles):
            r, c = divmod(i, cols)
            im = Image.open(imp).convert("RGB")
            if im.height > im.width * 2.2:
                im = im.crop((0, 0, im.width, min(im.height, int(im.width * 1.4))))
            im.thumbnail((tw - 10, th - 26), Image.Resampling.LANCZOS)
            canvas.paste(im, (c * tw + (tw - im.width) // 2, hdr + r * th + 22 + (th - 26 - im.height) // 2))
            draw.text((c * tw + 6, hdr + r * th + 4), lbl[:44], fill=(255, 232, 120))
        canvas.save(proof_out, quality=88)
        print(f"  [PROOF UPDATED] {proof_out} ({len(tiles)} tiles)", flush=True)
    return proof_out


# ===========================================================================
# 3. BESPOKE MUSEUM-GRADE ZERO-TRIPO CAD BUILDERS (C001 .. C014)
# ===========================================================================

# ---------------------------------------------------------------------------
# C001 — Jett (Duelist)
# ---------------------------------------------------------------------------
def build_c001_h01_blade_storm_kunai() -> mf.Manifold:
    """Con-safe faceted Blade Storm Kunai (192 mm) with twin aero-vent grooves & swept wind-guard wings."""
    base = make_kunai_or_holster_clip("kunai", length_mm=192.0)
    bb = base.bounding_box()
    # Add Jett's signature sleek swept wind-vane crossguard flare + recessed aero-fuller notches
    y_guard = bb[1] + 84.0
    vane_r = _beveled_poly(
        np.array([[7.5, y_guard - 4.0], [21.5, y_guard + 6.5], [17.0, y_guard + 12.5], [5.0, y_guard + 4.0]], dtype=np.float64),
        z_thick=8.2, bevel=1.3, z_base=0.0, center_peak_add=0.8, name="jett_vane",
    )
    # Recessed aerodynamic twin vent notches on upper blade face (rotate locally BEFORE translating!)
    vent_r = _chamfered_box(3.4, 22.0, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=7.2).rotate([0.0, 0.0, -7.0]).translate([5.2, y_guard + 34.0, 0.0])
    # Sculpted cloud-knot collar bevel around pommel neck
    knot = make_beveled_diamond_bezel_mm(
        0.0, bb[1] + 38.0, 7.6, 5.2, 5.4, 3.6, 2.6, 1.8,
        z_base=0.0, z_skirt=3.2, z_ridge=8.6, z_groove=6.6,
    )
    kunai = clip_flat_back((base + mirror_x_union(vane_r) + knot) - mirror_x_union(vent_r), z_min=0.0)
    return _ground_manifold(kunai, center_xy=True)


def build_c001_h02_wind_crest_belt_buckle() -> mf.Manifold:
    """Curved asymmetric wind-crest tactical belt buckle with sculpted C^2 vortex ribbon & faceted core."""
    # Asymmetric swept wind-shield chassis (108 x 54 mm)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-54.0, -14.0], [-42.0, -25.0], [26.0, -27.0], [54.0, -6.0],
        [48.0, 18.0], [18.0, 27.0], [-36.0, 23.0], [-52.0, 8.0],
    ], dtype=np.float64)), max_edge=2.8)
    chassis = _beveled_poly(outer, z_thick=6.2, bevel=1.6, bot_bevel=0.45, name="jett_buckle_base")
    inner_bay = _offset_polygon_inward(outer, 7.2)
    bay_cut = _beveled_poly(inner_bay, z_thick=2.6, bevel=0.65, z_base=4.2, bot_bevel=0.0, name="jett_buckle_bay")

    # Sweeping C^2 CubicSpline dual wind-gust blade ribbons sweeping diagonally from bottom-left to top-right!
    w1_L = [(-44.0, -14.0), (-16.0, -4.0), (14.0, 11.0), (44.0, 16.0)]
    w1_R = [(-38.0, -22.0), (-8.0, -13.0), (22.0, 0.0), (48.0, 6.0)]
    wind1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w1_L, w1_R, prof_acanthus_blade(z_foot_L=3.6, z_foot_R=3.6, z_peak_fn=lambda s: 9.8 - 2.4 * s, ridge_u=0.38),
        n_s=64, n_u=22, z_base=0.5, name="jett_wind1",
    ))
    w2_L = [(-36.0, 15.0), (-8.0, 17.0), (18.0, 21.0), (36.0, 21.0)]
    w2_R = [(-32.0, 7.0), (-4.0, 9.5), (16.0, 14.0), (32.0, 15.0)]
    wind2 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w2_L, w2_R, prof_baroque_keel(z_foot=3.6, z_peak_fn=8.2, sharpness=0.68),
        n_s=52, n_u=20, z_base=0.5, name="jett_wind2",
    ))
    bez = make_beveled_diamond_bezel_mm(-4.0, 0.0, 13.5, 10.5, 9.8, 7.4, 5.8, 4.4, z_base=1.0, z_skirt=4.0, z_ridge=9.6, z_groove=6.8, rot_deg=14.0)
    gem = make_faceted_diamond_gem_mm(-4.0, 0.0, 5.6, 4.2, z_base=4.2, z_girdle=7.6, z_apex=11.4, rot_deg=14.0)
    bolts = union_all([_hex_bolt_boss(bx, by, 2.3, 3.0, 6.8) for (bx, by) in [(-42.0, 12.0), (40.0, -10.0), (-34.0, -17.0)]])

    flat = clip_flat_back_mm(union_all([(chassis - bay_cut), wind1, wind2, bez, gem, bolts]))
    # Twin underside 25mm belt webbing bridges
    brs = [
        _make_clean_underside_bridge(-28.0, 0.0, tun_w=26.5, tun_h=3.4, length=10.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(28.0, 0.0, tun_w=26.5, tun_h=3.4, length=10.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=148.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c001_h03_wind_scroll_hairpin() -> mf.Manifold:
    """Curved asymmetric C^2 wind-scroll hairpin & collar clasp with underside MW_66 hair-clip bridge."""
    # Main sweeping cloud-tail ribbon + nested spiral curl + feather vane
    s1_L = [(-36.0, -8.0), (-14.0, 4.0), (14.0, 12.0), (36.0, 14.0)]
    s1_R = [(-34.0, -15.0), (-10.0, -6.5), (16.0, 1.5), (34.0, 7.5)]
    rib1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        s1_L, s1_R, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=lambda s: 7.4 - 1.8 * s, ridge_u=0.40),
        n_s=64, n_u=22, z_base=-0.6, name="jett_hp_r1",
    ))
    s2_L = [(-26.0, 12.0), (-6.0, 15.0), (16.0, 14.0), (28.0, 4.0)]
    s2_R = [(-24.0, 5.0), (-4.0, 7.5), (12.0, 7.5), (22.0, -1.0)]
    rib2 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        s2_L, s2_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.62),
        n_s=52, n_u=20, z_base=-0.6, name="jett_hp_r2",
    ))
    # Sculpted cloud spiral swirl node on left side + central wind diamond gem
    swirl = make_domed_bead_mm(-20.0, 2.0, 8.8, 7.2, z_base=0.0, z_foot=2.4, z_peak=7.6, n_ang=32, n_rad=10)
    bez = make_beveled_diamond_bezel_mm(2.0, 4.0, 10.5, 7.5, 7.6, 5.4, 4.4, 3.0, z_base=0.0, z_skirt=2.4, z_ridge=7.8, z_groove=5.4, rot_deg=12.0)
    gem = make_faceted_diamond_gem_mm(2.0, 4.0, 4.2, 2.9, z_base=2.5, z_girdle=5.8, z_apex=9.0, rot_deg=12.0)
    # Backing bridge web unifying the ribbons solidly over the hair-clip anchor
    web = _chamfered_box(38.0, 15.0, 3.4, bevel=0.75, cx=-4.0, cy=2.5, z0=0.0)

    flat = clip_flat_back_mm(union_all([web, rib1, rib2, swirl, bez, gem]))
    br = make_mw99_rear_bridge_mm(-4.0, 2.5, tun_w=10.4, tun_h=2.6, length=11.0, axis="y", with_eyelets=True)
    return apply_mw99_dome_wrap(flat + br, r_horiz=82.0, r_vert=135.0, bridges=None, max_edge_mm=2.0)


# ---------------------------------------------------------------------------
# C002 — Sage (Sentinel)
# ---------------------------------------------------------------------------
def build_c002_h01_jade_scroll_hair_crown() -> mf.Manifold:
    """Curved jade-scroll hair-ring crown with C^2 cloud arches, faceted hexagonal jade core & 2 MW_66 bridges."""
    # Swept fluted lower jade arch (-66..+66 mm)
    xs = np.linspace(-66.0, 66.0, 15)
    ys = 12.0 * np.cos(0.5 * math.pi * xs / 66.0)
    hw = 5.4 - 1.5 * np.abs(xs / 66.0)
    arch = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.6, z_rim_out=5.8, z_floor=4.0),
        n_s=88, n_u=24, z_base=-0.8, name="sage_arch",
    ))
    # Upper sweeping Chinese cloud-scroll tendrils rising gracefully L & R from keystone
    c_L = [(6.0, 20.0), (22.0, 29.0), (42.0, 25.0), (54.0, 14.0), (44.0, 8.0)]
    c_R = [(6.0, 13.0), (22.0, 22.0), (38.0, 19.0), (47.0, 11.5), (41.0, 13.0)]
    scroll_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        c_L, c_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.4, sharpness=0.64),
        n_s=56, n_u=20, z_base=-0.8, name="sage_scroll",
    ))
    strut_r = _beveled_bar_2d((22.0, 10.0), (24.0, 25.5), width=4.4, z_thick=4.8, bevel=0.75)
    strut2_r = _beveled_bar_2d((40.0, 6.5), (43.0, 22.0), width=4.0, z_thick=4.6, bevel=0.70)
    pearl_r = union_all([
        make_domed_bead_mm(23.0, 27.0, 3.4, 3.4, z_base=0.0, z_foot=2.4, z_peak=6.8, n_ang=24, n_rad=8),
        make_domed_bead_mm(46.0, 14.0, 3.8, 3.8, z_base=0.0, z_foot=2.4, z_peak=6.6, n_ang=24, n_rad=8),
    ])
    # Central hexagonal Radianite jade keystone medallion
    hex_o = _poly_hex(0.0, 17.5, 16.5, 19.0, rot_deg=90.0)
    hex_m = _poly_hex(0.0, 17.5, 13.0, 15.0, rot_deg=90.0)
    hex_i = _poly_hex(0.0, 17.5, 9.6, 11.2, rot_deg=90.0)
    hex_frame = make_beveled_frame_ring(hex_o, hex_m, hex_i, z_base=0.0, z_outer_lip=2.6, z_ridge=7.6, z_inner_lip=4.2, name="sage_hex_bez")
    hex_back = _beveled_poly(_poly_hex(0.0, 17.5, 14.5, 16.5, rot_deg=90.0), z_thick=4.4, bevel=0.9, z_base=0.0, name="sage_hex_bk")
    jade_gem = _make_faceted_hex_gem(0.0, 17.5, 9.0, 10.6, z_base=2.6, z_girdle=5.8, z_table=9.6, rot_deg=90.0, name="sage_jade_gem")
    crown_spire = make_orthogonal_4pt_star_mm(0.0, 36.5, 6.4, 10.5, 8.0, 2.4, 2.4, z_base=0.0, z_skirt=2.0, z_valley=4.6, z_apex=7.4)

    flat = clip_flat_back_mm(union_all([arch, mirror_x_union(scroll_r + strut_r + strut2_r + pearl_r), hex_back, hex_frame, jade_gem, crown_spire]))
    brs = [
        make_mw99_rear_bridge_mm(-32.0, 8.8, tun_w=10.4, tun_h=2.6, length=9.6, axis="y", with_eyelets=True),
        make_mw99_rear_bridge_mm(32.0, 8.8, tun_w=10.4, tun_h=2.6, length=9.6, axis="y", with_eyelets=True),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=78.0, r_vert=130.0, bridges=None, max_edge_mm=2.0)


def build_c002_h02_radianite_comms_phone() -> mf.Manifold:
    """Sage's tactical waist-mounted Radianite comms handset (64 x 122 x 12 mm) with sculpted screen bezel, knurled PTT, revolved antenna & domed keypad."""
    W, H, Z = 62.0, 108.0, 10.6
    hw, hh = 0.5 * W, 0.5 * H
    c = 9.0
    pts = [
        (-hw + c, -hh), (hw - c, -hh), (hw, -hh + c), (hw, hh - c),
        (hw - c, hh), (-hw + c, hh), (-hw, hh - c), (-hw, -hh + c),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=Z)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - Z) < 0.05), length=1.6)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.55)
        except Exception:
            pass
    body = build123d_to_manifold(bp, name="sage_phone_body")

    # Recessed tactical OLED screen bay (upper 56%) + sculpted C^2 beveled bumper frame rails around display!
    scr_cut = _chamfered_box(W - 14.0, 54.0, 3.2, bevel=0.75, cx=0.0, cy=14.0, z0=Z - 2.2)
    f_L = [(24.5, -13.0), (26.5, 14.0), (24.5, 41.0)]
    f_R = [(20.5, -13.0), (22.0, 14.0), (20.5, 41.0)]
    scr_rail_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        f_L, f_R, prof_concave_fluted_band(z_foot=Z - 1.4, z_rim_in=Z + 1.0, z_rim_out=Z + 1.2, z_floor=Z + 0.1),
        n_s=44, n_u=16, z_base=Z - 3.0, name="sage_scr_rail",
    ))
    # Revolved circular Radianite comms reticle ring + emerald-cut hex crystal + domed core jewel inside screen!
    ret_prof = np.array([
        [10.2, Z - 2.5], [15.4, Z - 2.5], [15.6, Z + 0.1], [13.8, Z + 1.2], [11.6, Z + 1.2], [10.2, Z - 0.1],
    ], dtype=np.float64)
    ret_ring = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(ret_prof)]), circular_segments=44).translate([0.0, 15.0, 0.0])
    sig_gem = _make_faceted_hex_gem(0.0, 15.0, 9.4, 10.8, z_base=Z - 2.6, z_girdle=Z - 0.4, z_table=Z + 1.2)
    sig_dome = make_domed_bead_mm(0.0, 15.0, 4.4, 4.4, z_base=Z - 1.0, z_foot=Z + 0.8, z_peak=Z + 2.4, n_ang=28, n_rad=8)

    # 3 recessed micro speaker grille vents at top + recessed status mic bezel
    spk_cuts = [
        _chamfered_box(24.0 - 2.5 * i, 1.6, 2.2, bevel=0.35, cx=0.0, cy=hh - 5.8 - i * 2.8, z0=Z - 1.5)
        for i in range(3)
    ]
    # Tactical lower 3x3 raised beveled + domed ergonomic keypad buttons!
    keys = []
    for r in range(3):
        for col in (-1, 0, 1):
            kx, ky = col * 14.0, -23.5 - r * 9.2
            keys.append(_chamfered_box(11.0, 6.4, 2.0, bevel=0.45, cx=kx, cy=ky, z0=Z - 1.0))
            keys.append(make_domed_bead_mm(kx, ky, 3.4, 2.0, z_base=Z - 0.4, z_foot=Z + 0.8, z_peak=Z + 1.8, n_ang=18, n_rad=6))

    # Knurled side PTT rocker switch (+X) & dual volume rockers (-X)
    ptt_r = _chamfered_box(5.4, 20.0, 6.0, bevel=0.8, cx=hw + 1.2, cy=14.0, z0=2.0)
    ptt_knurls = union_all([
        _chamfered_box(1.8, 2.2, 6.6, bevel=0.35, cx=hw + 3.6, cy=float(ky), z0=1.8)
        for ky in np.linspace(6.5, 21.5, 5)
    ])
    ptt_l = union_all([
        _chamfered_box(4.8, 9.5, 5.4, bevel=0.70, cx=-hw - 0.9, cy=float(ky), z0=2.2)
        for ky in (14.0, 27.5)
    ])
    # Revolved multi-ring tactical stub antenna mast (+X top) + reinforced lanyard eyelet (-X top)
    ant_prof = np.array([
        [0.0, 0.0], [4.6, 0.0], [4.8, 3.2], [4.0, 4.0], [4.4, 5.4],
        [3.8, 6.2], [4.2, 7.6], [3.5, 8.6], [3.4, 13.5], [2.4, 15.0], [0.0, 15.0],
    ], dtype=np.float64)
    ant = (
        mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(ant_prof)]), circular_segments=32)
        .rotate([-90.0, 0.0, 0.0])
        .translate([16.0, hh - 2.0, 5.2])
    )
    ant_base = _chamfered_box(11.0, 7.0, 8.4, bevel=1.1, cx=16.0, cy=hh - 2.0, z0=0.0)
    bail = make_jump_ring_eyelet(-16.0, hh + 4.5, outer_r=6.4, hole_r=3.0, z_base=0.0, z_top=6.6, bevel=0.9, n_seg=36)
    bolts = union_all([_hex_bolt_boss(sx * (hw - 6.5), sy, 2.3, Z - 2.5, Z + 0.5) for sx in (-1.0, 1.0) for sy in (-hh + 7.5, hh - 7.5)])

    phone = clip_flat_back(
        (body - (scr_cut + union_all(spk_cuts)))
        + mirror_x_union(scr_rail_r)
        + ret_ring + sig_gem + sig_dome
        + union_all(keys) + ptt_r + ptt_knurls + ptt_l + ant + ant_base + bail + bolts,
        z_min=0.0,
    )
    # Hidden rear mounting: twin Ø8.2mm magnet pockets + heavy recessed stitch tunnel!
    phone = apply_magnet_pocket(phone, cx=0.0, cy=22.0, dia=8.2, depth=2.2)
    phone = apply_magnet_pocket(phone, cx=0.0, cy=-22.0, dia=8.2, depth=2.2)
    phone = apply_recessed_stitch_tunnel(phone, cx=0.0, cy=0.0, bar_width=5.0, bar_thick=1.6, tunnel_w=3.2, tunnel_h=1.8, pocket_len=3.2, axis="x")
    return _ground_manifold(phone, center_xy=True)


def build_c002_h03_jade_sash_clasp() -> mf.Manifold:
    """Curved faceted hexagonal jade chest/sash clasp flanked by C^2 cloud-fret scroll wings."""
    hex_o = _poly_hex(0.0, 0.0, 26.0, 30.0, rot_deg=90.0)
    hex_m = _poly_hex(0.0, 0.0, 21.0, 24.5, rot_deg=90.0)
    hex_i = _poly_hex(0.0, 0.0, 16.0, 18.8, rot_deg=90.0)
    back = _beveled_poly(_poly_hex(0.0, 0.0, 25.0, 29.0, rot_deg=90.0), z_thick=5.4, bevel=1.3, z_base=0.0, name="sage_clasp_bk")
    frame = make_beveled_frame_ring(hex_o, hex_m, hex_i, z_base=0.0, z_outer_lip=2.8, z_ridge=8.4, z_inner_lip=4.8, name="sage_clasp_fr")
    gem = _make_faceted_hex_gem(0.0, 0.0, 15.0, 17.6, z_base=3.0, z_girdle=6.4, z_table=10.8, rot_deg=90.0, name="sage_clasp_gem")

    # Sweeping Chinese cloud-fret scroll wings extending left & right to ±42 mm
    w_L = [(20.0, 14.0), (31.0, 16.0), (42.0, 8.0), (38.0, -6.0), (22.0, -14.0)]
    w_R = [(18.0, 7.0), (27.0, 9.0), (35.0, 4.0), (32.0, -4.0), (19.0, -8.0)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w_L, w_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.65),
        n_s=52, n_u=20, z_base=-0.6, name="sage_clasp_wing",
    ))
    wing_pad_r = _chamfered_box(18.0, 22.0, 3.8, bevel=0.8, cx=27.0, cy=0.0, z0=0.0)
    beads_r = union_all([
        make_domed_bead_mm(28.0, sy, 2.4, 2.4, z_base=2.0, z_foot=5.4, z_peak=7.6, n_ang=20, n_rad=7)
        for sy in (-10.0, 0.0, 10.0)
    ])
    flat = clip_flat_back_mm(union_all([back, frame, gem, mirror_x_union(wing_pad_r + wing_r + beads_r)]))
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=145.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c002_p01_jade_belt_orb() -> mf.Manifold:
    """Faceted Radianite jade healing-orb belt medallion with hexagonal lotus cup & hidden rear mount."""
    cup = _beveled_poly(_poly_hex(0.0, 0.0, 16.5, 16.5, rot_deg=30.0), z_thick=4.8, bevel=1.2, bot_bevel=0.35, name="sage_orb_cup")
    orb = make_domed_bead_mm(0.0, 0.0, 11.8, 11.8, z_base=2.0, z_foot=4.6, z_peak=12.6, n_ang=36, n_rad=12, name="sage_orb_dome")
    # Faceted jade girdle ribs wrapping the lower hemisphere
    ribs = union_all([
        _beveled_bar_2d((10.0 * math.cos(a), 10.0 * math.sin(a)), (15.5 * math.cos(a), 15.5 * math.sin(a)), width=2.8, z_thick=6.0, bevel=0.55)
        for a in np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 6.0
    ])
    m = clip_flat_back(union_all([cup, orb, ribs]), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c002_p03_sleeve_clasp() -> mf.Manifold:
    """Geometric hexagonal sleeve & tabard clasp with recessed jade V-groove inlay & stitch tunnels."""
    outer = _poly_hex(0.0, 0.0, 21.0, 14.5, rot_deg=0.0)
    base = _beveled_poly(outer, z_thick=5.2, bevel=1.2, bot_bevel=0.30, name="sage_slv")
    bay = _beveled_poly(_offset_polygon_inward(outer, 4.2), z_thick=1.8, bevel=0.45, z_base=3.9, bot_bevel=0.0, name="sage_slv_bay")
    bar = _chamfered_box(19.0, 4.2, 2.4, bevel=0.5, cx=0.0, cy=0.0, z0=3.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 3.6, z_base=3.0, z_girdle=5.2, z_apex=6.8)
    studs = mirror_x_union(make_domed_bead_mm(14.5, 0.0, 2.0, 2.0, z_base=2.0, z_foot=4.8, z_peak=6.2, n_ang=18, n_rad=6))
    m = clip_flat_back((base - bay) + bar + gem + studs, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=-9.0, cy=0.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.8, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=9.0, cy=0.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.8, axis="y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C003 — Viper (Controller)
# ---------------------------------------------------------------------------
def build_c003_h01_viper_respirator(with_rig: bool = True) -> mf.Manifold:
    """Mannequin-fitted Viper Toxic Respirator Half-Mask w/ fluted side canisters (IPD=64mm, exact +2 genus lock!)."""
    return make_curved_respirator_or_visor(
        style="respirator",
        arc_w_mm=154.0,
        h_mm=66.0,
        r_horiz=79.0,
        r_vert=132.0,
        with_canisters=True,
        with_rig=with_rig,
    )


def build_c003_h02_shoulder_toxin_clasp() -> mf.Manifold:
    """Curved armored shoulder toxin-canister harness clasp with ribbed vial cage & twin strap bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-30.0, -28.0], [30.0, -28.0], [42.0, -10.0], [38.0, 18.0],
        [20.0, 29.0], [-20.0, 29.0], [-38.0, 18.0], [-42.0, -10.0],
    ], dtype=np.float64)), max_edge=2.6)
    plate = _beveled_poly(outer, z_thick=6.0, bevel=1.5, bot_bevel=0.40, name="viper_sh_plate")
    bay = _chamfered_box(42.0, 26.0, 2.8, bevel=0.6, cx=0.0, cy=0.0, z0=4.2)
    # Central ribbed toxin vial cylinder cradle laying horizontally along X!
    vial = mf.Manifold.cylinder(40.0, 8.5, 8.5, circular_segments=32).rotate([0.0, 90.0, 0.0]).translate([-20.0, 0.0, 6.4])
    caps = mirror_x_union(mf.Manifold.cylinder(7.0, 10.2, 9.6, circular_segments=28).rotate([0.0, 90.0, 0.0]).translate([14.5, 0.0, 6.4]))
    bands = union_all([_chamfered_box(3.2, 19.0, 11.2, bevel=0.55, cx=bx, cy=0.0, z0=3.4) for bx in (-7.5, 0.0, 7.5)])
    # Angular viper fang side-louver armor cheeks & 4 socket hex bolts
    fang_r = _beveled_poly(
        np.array([[22.0, 16.0], [35.0, 12.0], [38.0, -10.0], [24.0, -18.0]], dtype=np.float64),
        z_thick=8.6, bevel=1.2, z_base=0.0, name="viper_fang_sh",
    )
    bolts = union_all([_hex_bolt_boss(sx * 29.0, sy, 2.2, 4.0, 9.2) for sx in (-1.0, 1.0) for sy in (-12.0, 10.0)])

    flat = clip_flat_back_mm((plate - bay) + vial + caps + bands + mirror_x_union(fang_r) + bolts)
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=92.0, r_vert=140.0, bridges=None, max_edge_mm=2.2)


def build_c003_h03_viper_fang_belt_buckle() -> mf.Manifold:
    """Curved angular Viper-fang tactical belt buckle with split serpent chevron & bio-core gem."""
    outer_pts = _ensure_ccw(np.array([
        [-52.0, -16.0], [-36.0, -26.0], [0.0, -20.0], [36.0, -26.0], [52.0, -16.0],
        [52.0, 16.0], [32.0, 26.0], [0.0, 18.0], [-32.0, 26.0], [-52.0, 16.0],
    ], dtype=np.float64))
    with bd.BuildPart() as _bp_v:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*[(float(p[0]), float(p[1])) for p in outer_pts], align=None)
        bd.extrude(amount=6.4)
        _te_v = _bp_v.edges().filter_by(lambda e: abs(e.center().Z - 6.4) < 1e-3)
        bd.chamfer(_te_v, length=1.5)
    base = _bd_to_manifold(_bp_v.part, tol=0.04, ang_tol=0.15, name="viper_bk_base")
    # Twin aggressive downward-angled fang armor blades framing a central faceted toxin diamond!
    fang_r = _beveled_poly(
        np.array([[8.0, 16.0], [36.0, 20.0], [44.0, 4.0], [26.0, -18.0], [10.0, -10.0]], dtype=np.float64),
        z_thick=9.2, bevel=1.5, z_base=0.0, center_peak_add=0.6, name="viper_bk_fang",
    )
    slash_r = _chamfered_box(18.0, 2.6, 2.6, bevel=0.4, cx=0.0, cy=0.0, z0=7.6).rotate([0.0, 0.0, -22.0]).translate([24.0, 4.0, 0.0])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 16.0, 8.2, 11.6, 4.6, 6.8, z_base=0.0, z_skirt=3.2, z_ridge=10.2, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.5, 6.6, z_base=4.2, z_girdle=7.8, z_apex=11.6)
    bolts = union_all([_hex_bolt_boss(sx * 43.0, sy, 2.2, 3.6, 7.0) for sx in (-1.0, 1.0) for sy in (-9.0, 9.0)])

    flat = clip_flat_back_mm((base + mirror_x_union(fang_r) - mirror_x_union(slash_r)) + bez + gem + bolts)
    brs = [
        _make_clean_underside_bridge(-30.0, 0.0, tun_w=28.0, tun_h=3.4, length=10.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(30.0, 0.0, tun_w=28.0, tun_h=3.4, length=10.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=150.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c003_p02_suit_conduit_clip() -> mf.Manifold:
    """Bodysuit toxin-hose conduit saddle clip with twin clamp ridges, hex bolt & hidden rear mount."""
    base = _chamfered_box(34.0, 24.0, 4.8, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    saddle_r = _chamfered_box(9.5, 22.0, 8.2, bevel=1.2, cx=9.5, cy=0.0, z0=0.0)
    hose_groove = mf.Manifold.cylinder(28.0, 4.2, 4.2, circular_segments=24).rotate([90.0, 0.0, 0.0]).translate([0.0, 14.0, 8.2])
    bolt = _hex_bolt_boss(0.0, 0.0, 2.4, 2.0, 5.6)
    m = clip_flat_back((base + mirror_x_union(saddle_r) + bolt) - hose_groove, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=-9.5, cy=0.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.0, tunnel_h=1.35, pocket_len=1.8, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=9.5, cy=0.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.0, tunnel_h=1.35, pocket_len=1.8, axis="y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C004 — Killjoy (Sentinel)
# ---------------------------------------------------------------------------
def build_c004_h01_round_tech_glasses() -> mf.Manifold:
    """Curved round Killjoy tech-frame cosplay glasses (IPD = 64 mm) fitted to adult head mannequin."""
    return make_curved_respirator_or_visor(
        style="round_glasses",
        arc_w_mm=152.0,
        h_mm=52.0,
        r_horiz=79.0,
        r_vert=132.0,
        with_rig=True,
    )


def build_c004_h02_nanoswarm_bracelet_cuff() -> mf.Manifold:
    """Curved Nano-Swarm wrist tech controller cuff wrapped to r_horiz=38mm wrist cylinder with 2 elastic bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-44.0, -16.0], [-28.0, -23.0], [28.0, -23.0], [44.0, -16.0],
        [44.0, 16.0], [28.0, 23.0], [-28.0, 23.0], [-44.0, 16.0],
    ], dtype=np.float64)), max_edge=2.4)
    chassis = _beveled_poly(outer, z_thick=7.4, bevel=1.6, bot_bevel=0.40, name="kj_cuff_base")
    # Recessed angled OLED status readout bay + twin side heatsink vents!
    screen_cut = _chamfered_box(34.0, 18.0, 2.8, bevel=0.55, cx=-6.0, cy=3.5, z0=5.6)
    status_bars = union_all([
        _chamfered_box(w, 2.2, 1.4, bevel=0.3, cx=-18.0 + 0.5 * w, cy=float(yy), z0=5.2)
        for (w, yy) in [(22.0, 8.0), (15.0, 3.5), (26.0, -1.0)]
    ])
    # 3 proud tactile dome controller buttons + rotary Nano-Swarm dial on right flank
    btns = union_all([
        make_domed_bead_mm(bx, -13.0, 3.0, 3.0, z_base=4.0, z_foot=7.0, z_peak=9.2, n_ang=22, n_rad=7)
        for bx in (-16.0, -6.0, 4.0)
    ])
    dial_g = _gear_polygon(12, 6.2, 7.6, tooth_frac=0.46)
    dial = _beveled_poly(dial_g, z_thick=3.2, bevel=0.45, z_base=5.8, name="kj_dial").translate([21.0, 2.0, 0.0])
    dial_cap = make_domed_bead_mm(21.0, 2.0, 3.8, 3.8, z_base=7.0, z_foot=8.8, z_peak=10.2, n_ang=22, n_rad=7)
    bolts = union_all([_hex_bolt_boss(sx * 36.0, sy, 2.0, 4.5, 7.8) for sx in (-1.0, 1.0) for sy in (-10.0, 10.0)])

    flat = clip_flat_back_mm((chassis - screen_cut) + status_bars + btns + dial + dial_cap + bolts)
    brs = [
        _make_clean_underside_bridge(-28.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(28.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=38.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c004_h03_beanie_hex_emblem() -> mf.Manifold:
    """Multi-tier sculpted Killjoy beanie hexagon emblem pin ('KJ') with C^2 tech-circuit filigree, turret optic lugs & brooch/magnet back."""
    core = make_chamfered_faction_badge(
        w_mm=58.0, h_mm=58.0, shape="hex", z_thick=6.6, recess_depth=1.8,
        emblem_style="numeral", numeral_text="KJ", mount="brooch_magnet",
    )
    # Multi-tier stepped outer hex filigree collar + sweeping C^2 tech-circuit flanking arcs (L/R)
    arc_L = [(22.0, -17.0), (29.5, -8.5), (31.5, 0.0), (29.5, 8.5), (22.0, 17.0)]
    arc_R = [(18.2, -14.5), (24.5, -7.2), (26.0, 0.0), (24.5, 7.2), (18.2, 14.5)]
    arc_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        arc_L, arc_R, prof_concave_fluted_band(z_foot=2.4, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.6),
        n_s=44, n_u=18, z_base=0.0, name="kj_hex_arc",
    ))
    # Top & bottom clamping tech lugs housing mini revolved Turret optical-sensor bezels & domes!
    ear_up = _chamfered_box(20.0, 9.5, 5.6, bevel=0.95, cx=0.0, cy=29.5, z0=0.0)
    tur_ring_prof = np.array([[2.6, 3.5], [5.4, 3.5], [5.6, 6.2], [4.6, 7.2], [3.2, 7.2], [2.6, 5.8]], dtype=np.float64)
    tur_ring_up = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(tur_ring_prof)]), circular_segments=32).translate([0.0, 29.5, 0.0])
    tur_dome_up = make_domed_bead_mm(0.0, 29.5, 2.5, 2.5, z_base=4.0, z_foot=6.2, z_peak=8.2, n_ang=22, n_rad=7)
    lug_up = ear_up + tur_ring_up + tur_dome_up
    lugs = lug_up + lug_up.mirror([0.0, 1.0, 0.0])
    # 6 domed brass-style micro rivets + 4 flanking hex socket screws
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    rivs = union_all([
        make_domed_bead_mm(25.2 * math.cos(a), 25.2 * math.sin(a), 2.1, 2.1, z_base=2.5, z_foot=6.2, z_peak=8.2, n_ang=20, n_rad=7)
        for a in ang6
    ])
    full = clip_flat_back(core + mirror_x_union(arc_r) + lugs + rivs, z_min=0.0)
    return _ground_manifold(full, center_xy=True)


def build_c004_p04_thigh_harness_tech_disc() -> mf.Manifold:
    """Killjoy's iconic chamfered octagonal thigh-harness tech disc (seen in DokiDoki R ref!) with dual strap slots."""
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    oct_o = _ensure_ccw(np.column_stack([39.0 * np.cos(ang8), 36.0 * np.sin(ang8)]))
    plate = _beveled_poly(oct_o, z_thick=7.6, bevel=1.8, bot_bevel=0.45, name="kj_thigh_disc")
    # Recessed circular mechanical hub bay + raised stepped rotor ring & center bolt boss
    moat = mf.Manifold.cylinder(3.2, 22.0, 23.5, circular_segments=44).translate([0.0, 0.0, 5.2])
    hub = make_domed_bead_mm(0.0, 0.0, 15.0, 15.0, z_base=3.0, z_foot=6.8, z_peak=10.6, n_ang=36, n_rad=10)
    # 3 radial mechanical lock ribs & twin side strap-buckle ears
    ribs = union_all([
        _chamfered_box(12.0, 3.8, 2.4, bevel=0.45, cx=15.0, cy=0.0, z0=5.4).rotate([0.0, 0.0, deg])
        for deg in (0.0, 120.0, 240.0)
    ])
    ear_r = _chamfered_box(12.0, 34.0, 6.4, bevel=1.1, cx=39.0, cy=0.0, z0=0.0)
    slot_r = _beveled_slot_cutter(5.4, 24.0, 0.0, 6.4, flare=0.8, cx=40.5, cy=0.0)
    bolts = union_all([_hex_bolt_boss(sx * 24.0, sy * 22.0, 2.2, 4.5, 8.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back((plate - moat) + hub + ribs + mirror_x_union(ear_r - slot_r) + bolts, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground_manifold(m, center_xy=True)


def build_c004_p05_alarmbot_shoulder_shield() -> mf.Manifold:
    """Killjoy jacket shoulder hex-shield utility patch plaque with flush brooch/magnet back."""
    return make_chamfered_faction_badge(
        w_mm=56.0, h_mm=62.0, shape="shield", z_thick=5.8, recess_depth=1.6,
        emblem_style="gear", mount="brooch_magnet",
    )


def build_c004_p02_turret_mini_badge() -> mf.Manifold:
    """Stylized Killjoy Turret mini keychain/bag badge with dual barrels, sensor optic dome & top bail."""
    outer = _ensure_ccw(np.array([
        [-18.0, -20.0], [18.0, -20.0], [22.0, -6.0], [22.0, 12.0],
        [14.0, 22.0], [-14.0, 22.0], [-22.0, 12.0], [-22.0, -6.0],
    ], dtype=np.float64))
    head = _beveled_poly(outer, z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="kj_turret_hd")
    visor_bay = _chamfered_box(30.0, 14.0, 2.2, bevel=0.5, cx=0.0, cy=4.0, z0=4.4)
    optic = make_domed_bead_mm(0.0, 4.0, 6.2, 6.2, z_base=3.0, z_foot=5.4, z_peak=8.6, n_ang=28, n_rad=9)
    # Twin bottom cannon barrels & flanking sensor ears
    barrel_r = _chamfered_box(5.6, 12.0, 4.6, bevel=0.8, cx=7.2, cy=-21.0, z0=0.0)
    ear_r = _chamfered_box(5.5, 11.0, 4.8, bevel=0.75, cx=22.5, cy=4.0, z0=0.0)
    bail = make_jump_ring_eyelet(0.0, 25.0, outer_r=5.8, hole_r=2.8, z_base=0.0, z_top=4.8, bevel=0.8, n_seg=32)
    bolts = union_all([_hex_bolt_boss(sx * 14.0, -12.0, 2.0, 3.0, 6.2) for sx in (-1.0, 1.0)])
    m = clip_flat_back((head - visor_bay) + optic + mirror_x_union(barrel_r + ear_r) + bail + bolts, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C005 — Clove (Controller)
# ---------------------------------------------------------------------------
def build_c005_h01_butterfly_hairpin() -> mf.Manifold:
    """Curved layered Scottish-gothic butterfly hairpin with C^2 openwork wings, faceted thorax gem & MW_66 clip bridge."""
    # Right forewing sweeping dramatically upward & outward (+X, +Y)
    fw_L = [(3.0, 4.0), (14.0, 20.0), (30.0, 28.0), (40.0, 22.0), (34.0, 7.0), (18.0, 0.0)]
    fw_R = [(3.0, -1.0), (12.0, 11.0), (24.0, 17.5), (32.0, 14.5), (27.0, 5.5), (14.0, -2.5)]
    fore_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        fw_L, fw_R, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=lambda s: 6.8 - 1.2 * s, ridge_u=0.42),
        n_s=56, n_u=20, z_base=-0.6, name="clove_fw",
    ))
    # Inner forewing filigree vein + faceted eyespot diamond
    f_vein = _beveled_bar_2d((5.0, 4.0), (31.0, 18.0), width=3.4, z_thick=5.4, bevel=0.65)
    f_gem = make_faceted_diamond_gem_mm(22.0, 13.5, 4.4, 5.6, z_base=0.0, z_girdle=4.4, z_apex=7.4, rot_deg=-24.0)

    # Right hindwing sweeping gracefully downward (+X, -Y) with gothic scalloped tail
    hw_L = [(3.5, -2.0), (16.0, -4.0), (28.0, -14.0), (24.0, -26.0), (12.0, -23.0), (4.0, -11.0)]
    hw_R = [(3.5, -7.5), (13.0, -9.5), (21.0, -16.0), (19.0, -21.0), (10.0, -18.5), (4.0, -14.0)]
    hind_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        hw_L, hw_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.2, sharpness=0.65),
        n_s=52, n_u=20, z_base=-0.6, name="clove_hw",
    ))
    h_vein = _beveled_bar_2d((4.0, -8.0), (21.0, -17.5), width=3.2, z_thick=5.0, bevel=0.60)
    wing_web_r = _chamfered_box(16.0, 22.0, 3.2, bevel=0.7, cx=12.0, cy=-1.0, z0=0.0)
    ant_r = _beveled_bar_2d((1.5, 11.0), (9.5, 24.5), width=2.4, z_thick=4.2, bevel=0.5)
    ant_tip_r = make_domed_bead_mm(9.5, 24.5, 2.2, 2.2, z_base=0.0, z_foot=2.2, z_peak=5.2, n_ang=18, n_rad=6)

    # Sculpted butterfly thorax body & faceted crown gem at X=0
    thorax = make_beveled_diamond_bezel_mm(0.0, 0.0, 6.4, 16.5, 4.4, 11.8, 2.4, 6.8, z_base=0.0, z_skirt=2.4, z_ridge=7.6, z_groove=5.0)
    core_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 2.5, 6.6, z_base=2.5, z_girdle=5.6, z_apex=8.8)
    head_bead = make_domed_bead_mm(0.0, 12.5, 3.6, 3.6, z_base=0.0, z_foot=2.6, z_peak=6.8, n_ang=22, n_rad=8)

    flat = clip_flat_back_mm(union_all([
        mirror_x_union(wing_web_r + fore_r + f_vein + f_gem + hind_r + h_vein + ant_r + ant_tip_r),
        thorax, core_gem, head_bead,
    ]))
    br = make_mw99_rear_bridge_mm(0.0, -1.0, tun_w=10.4, tun_h=2.6, length=10.5, axis="y", with_eyelets=True)
    return apply_mw99_dome_wrap(flat + br, r_horiz=84.0, r_vert=135.0, bridges=None, max_edge_mm=2.0)


def build_c005_h02_immortality_orb_brooch() -> mf.Manifold:
    """Faceted Clove Immortality-Orb brooch & bezel with 4 swept butterfly-prong claws & brooch/magnet back."""
    R = 31.0
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    # Scalloped Scottish-gothic bezel ring
    r_scal = R * (0.94 + 0.06 * np.cos(8.0 * ang))
    outer = _ensure_ccw(np.column_stack([r_scal * np.cos(ang), r_scal * np.sin(ang)]))
    base = _beveled_poly(outer, z_thick=6.0, bevel=1.5, bot_bevel=0.40, name="clove_orb_base")
    moat = mf.Manifold.cylinder(3.2, 0.72 * R, 0.78 * R, circular_segments=48).translate([0.0, 0.0, 4.0])
    # High-domed immortality orb cabochon + 4 swept prong claws hugging the orb
    orb = make_domed_bead_mm(0.0, 0.0, 16.5, 16.5, z_base=2.4, z_foot=5.4, z_peak=15.6, n_ang=48, n_rad=14, name="clove_orb")
    claws = []
    for deg in (45.0, 135.0, 225.0, 315.0):
        cl = _faceted_radial_spike(29.0, 11.5, deg, base_half_w=4.4, z_thick=7.6, z_peak=12.4, z_base=1.0)
        claws.append(cl)
    stars = [
        make_orthogonal_4pt_star_mm(
            26.5 * math.cos(math.radians(d)), 26.5 * math.sin(math.radians(d)),
            5.6, 5.6, 5.6, 1.8, 1.8, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=8.2, rot_deg=d,
        )
        for d in (0.0, 90.0, 180.0, 270.0)
    ]
    beads = [
        make_domed_bead_mm(25.5 * math.cos(math.radians(d)), 25.5 * math.sin(math.radians(d)), 2.2, 2.2, z_base=2.0, z_foot=5.4, z_peak=7.6, n_ang=18, n_rad=6)
        for d in range(22, 360, 45)
    ]
    m = clip_flat_back((base - moat) + orb + union_all(claws + stars + beads), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-16.0, 0.0), (16.0, 0.0)])
    return _ground_manifold(m, center_xy=True)


def build_c005_h03_collar_ring_clasp() -> mf.Manifold:
    """Curved Clove gothic collar ring clasp with bold beveled center O-ring & diamond wing flanges."""
    # Flanking sculpted gothic collar flanges (-36..+36 mm)
    wing_r = _beveled_poly(
        np.array([[10.0, -12.0], [36.0, -9.0], [40.0, 0.0], [36.0, 9.0], [10.0, 12.0]], dtype=np.float64),
        z_thick=5.6, bevel=1.3, z_base=0.0, name="clove_col_wing",
    )
    studs_r = union_all([
        make_faceted_diamond_gem_mm(24.0, 0.0, 5.2, 4.2, z_base=2.4, z_girdle=5.4, z_apex=7.8),
        make_domed_bead_mm(33.5, 0.0, 2.2, 2.2, z_base=2.0, z_foot=5.2, z_peak=7.0, n_ang=18, n_rad=6),
    ])
    # Bold beveled central collar O-ring (outer R=18.5, inner R=10.5)
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ro = np.column_stack([18.5 * np.cos(ang), 18.5 * np.sin(ang)])
    ri = np.column_stack([10.5 * np.cos(ang), 10.5 * np.sin(ang)])
    o_ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.6, z_ridge=8.2, z_inner_lip=2.6, name="clove_oring")
    collar_bar = _chamfered_box(32.0, 9.0, 4.4, bevel=0.8, cx=0.0, cy=0.0, z0=0.0) - mf.Manifold.cylinder(8.0, 10.2, 10.2, circular_segments=40).translate([0.0, 0.0, -1.0])

    flat = clip_flat_back_mm(union_all([mirror_x_union(wing_r + studs_r), o_ring, collar_bar]))
    brs = [
        _make_clean_underside_bridge(-25.0, 0.0, tun_w=12.0, tun_h=2.8, length=9.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(25.0, 0.0, tun_w=12.0, tun_h=2.8, length=9.0, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=140.0, bridges=None, max_edge_mm=2.0)


def build_c005_p03_orb_holder_clip() -> mf.Manifold:
    """Hip Meddle-Orb holder belt clip with 25mm webbing slot & beveled butterfly-ear cradle ring."""
    plate = _chamfered_box(42.0, 24.0, 6.4, bevel=1.2, cx=0.0, cy=18.0, z0=0.0)
    slot = _beveled_slot_cutter(27.0, 5.4, 0.0, 6.4, flare=0.8, cx=0.0, cy=18.0)
    ang = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
    ro = np.column_stack([19.0 * np.cos(ang), -6.0 + 19.0 * np.sin(ang)])
    ri = np.column_stack([12.0 * np.cos(ang), -6.0 + 12.0 * np.sin(ang)])
    cradle = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.4, z_ridge=6.8, z_inner_lip=2.4, name="clove_cradle")
    neck = _chamfered_box(14.0, 12.0, 5.6, bevel=0.9, cx=0.0, cy=8.0, z0=0.0)
    ear_r = _beveled_poly(np.array([[16.5, -2.0], [27.0, 4.0], [25.0, -10.0], [16.5, -10.0]], dtype=np.float64), z_thick=5.4, bevel=0.9, z_base=0.0, name="clove_ear")
    m = clip_flat_back((plate - slot) + cradle + neck + mirror_x_union(ear_r), z_min=0.0)
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C006 — Chamber (Sentinel)
# ---------------------------------------------------------------------------
def build_c006_h01_hex_gold_glasses() -> mf.Manifold:
    """Curved hexagonal gold-rim Chamber cosplay glasses (IPD = 64 mm) fitted to adult head mannequin."""
    return make_curved_respirator_or_visor(
        style="hex_glasses",
        arc_w_mm=152.0,
        h_mm=48.0,
        r_horiz=79.0,
        r_vert=132.0,
        with_rig=True,
    )


def build_c006_h02_tour_de_force_tiebar() -> mf.Manifold:
    """Luxury geometric Art-Deco gold Tour-de-Force tie-bar & lapel crest with C^2 fluted filigree wings, revolved bezel & diamond inlays."""
    outer = _ensure_ccw(np.array([
        [-45.0, -9.5], [-36.0, -14.5], [36.0, -14.5], [45.0, -9.5],
        [45.0, 9.5], [36.0, 14.5], [-36.0, 14.5], [-45.0, 9.5],
    ], dtype=np.float64))
    bar = _beveled_poly(outer, z_thick=6.2, bevel=1.4, bot_bevel=0.35, name="ch_tiebar")
    # Recessed Art-Deco horizontal circuit V-grooves flanking central jewel crest
    grv_r = union_all([
        _chamfered_box(22.0, 2.0, 2.2, bevel=0.35, cx=26.0, cy=sy, z0=4.8)
        for sy in (-5.6, 0.0, 5.6)
    ])
    # Sculpted C^2 CubicSpline fluted Parisian Art-Deco wing ribbons sweeping out from central bezel (L/R)!
    w_L = [(12.0, 12.0), (24.0, 11.5), (35.0, 7.5), (41.0, 2.5)]
    w_R = [(12.0, 5.5), (23.0, 5.5), (32.0, 3.0), (37.5, -0.5)]
    wing_up = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w_L, w_R, prof_concave_fluted_band(z_foot=4.4, z_rim_in=8.2, z_rim_out=8.4, z_floor=6.6),
        n_s=44, n_u=18, z_base=1.5, name="ch_tie_wing",
    ))
    wing_r = wing_up + wing_up.mirror([0.0, 1.0, 0.0])
    # Revolved stepped Parisian circular crown bezel cradling a high-domed faceted diamond centerpiece!
    ring_prof = np.array([
        [7.4, 3.0], [13.2, 3.0], [13.6, 7.2], [11.4, 9.2], [8.8, 9.2], [7.4, 6.8],
    ], dtype=np.float64)
    center_ring = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(ring_prof)]), circular_segments=48)
    center_dome = make_domed_bead_mm(0.0, 0.0, 7.2, 7.2, z_base=3.5, z_foot=6.8, z_peak=10.6, n_ang=36, n_rad=10)
    center_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 6.8, z_base=6.0, z_girdle=9.2, z_apex=12.0)
    # Flanking miniature faceted diamond inlays + domed gold Art-Deco clasp studs!
    side_gem_r = make_faceted_diamond_gem_mm(25.0, 0.0, 4.2, 3.2, z_base=3.0, z_girdle=6.4, z_apex=8.6)
    end_studs_r = union_all([
        make_domed_bead_mm(39.0, sy, 2.3, 2.3, z_base=2.5, z_foot=5.8, z_peak=8.2, n_ang=22, n_rad=7)
        for sy in (-4.8, 4.8)
    ])

    m = clip_flat_back(
        (bar - mirror_x_union(grv_r))
        + mirror_x_union(wing_r + side_gem_r + end_studs_r)
        + center_ring + center_dome + center_gem,
        z_min=0.0,
    )
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=36.0, magnets_xy=[(-22.0, 0.0, 8.2), (22.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c006_h03_chrono_watch_cuff() -> mf.Manifold:
    """Curved luxury Chamber chrono-tech wrist watch cuff wrapped onto wrist cylinder with 2 strap bridges."""
    watch = make_pocket_watch_or_clock_dial(
        dia_mm=46.0, z_thick=8.4, style="chrono_tech",
        include_hands=True, with_top_bail=False, mount="none",
    )
    # Integrate Art-Deco fluted gold cuff lugs extending along ±X (-42..+42 mm)
    lug_r = _beveled_poly(
        np.array([[18.0, -14.0], [42.0, -11.0], [44.0, 0.0], [42.0, 11.0], [18.0, 14.0]], dtype=np.float64),
        z_thick=5.8, bevel=1.2, z_base=0.0, name="ch_lug",
    )
    rib_r = union_all([
        _chamfered_box(16.0, 2.4, 2.0, bevel=0.35, cx=31.0, cy=sy, z0=4.6)
        for sy in (-5.5, 0.0, 5.5)
    ])
    flat = clip_flat_back_mm(watch + mirror_x_union(lug_r + rib_r))
    brs = [
        _make_clean_underside_bridge(-31.0, 0.0, tun_w=16.0, tun_h=3.0, length=9.5, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(31.0, 0.0, tun_w=16.0, tun_h=3.0, length=9.5, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=38.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c006_p01_calling_card_holder() -> mf.Manifold:
    """Engraved luxury Rendezvous calling-card holder with beveled Parisian crest frame."""
    return make_tactical_id_card_holder(card_w_mm=54.0, card_h_mm=86.0, orientation="vertical", bevel_style="corporate_clean")


def build_c006_p02_hex_cufflinks() -> mf.Manifold:
    """Art-Deco hexagonal gold cufflink with stepped chevron & flush rear stitch-bar shank."""
    outer = _poly_hex(0.0, 0.0, 12.5, 12.5, rot_deg=30.0)
    body = _beveled_poly(outer, z_thick=5.4, bevel=1.1, bot_bevel=0.30, name="ch_cufflink")
    bay = _beveled_poly(_offset_polygon_inward(outer, 3.2), z_thick=1.6, bevel=0.4, z_base=4.2, bot_bevel=0.0, name="ch_cl_bay")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.4, z_base=3.0, z_girdle=5.2, z_apex=7.2)
    studs = mirror_x_union(make_domed_bead_mm(7.8, 0.0, 1.5, 1.5, z_base=2.0, z_foot=4.8, z_peak=6.0, n_ang=16, n_rad=5))
    m = clip_flat_back((body - bay) + gem + studs, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c006_p03_waistcoat_chain_clasp() -> mf.Manifold:
    """Parisian Art-Deco waistcoat pocket-chain medallion with twin jump-ring eyelets & rear magnet."""
    outer = _poly_hex(0.0, 0.0, 18.0, 15.0, rot_deg=0.0)
    body = _beveled_poly(outer, z_thick=5.2, bevel=1.1, bot_bevel=0.30, name="ch_chain_med")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 4.6, z_base=2.2, z_girdle=5.0, z_apex=7.4)
    eye_r = make_jump_ring_eyelet(20.5, 0.0, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.6, bevel=0.75, n_seg=32)
    m = clip_flat_back(body + gem + mirror_x_union(eye_r), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(m, center_xy=True)


def build_c006_p04_rendezvous_anchor_medallion() -> mf.Manifold:
    """Chamber's octagonal Parisian Rendezvous teleport-anchor belt/prop medallion with stepped compass ring."""
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    oct_o = _subdivide_polygon(_ensure_ccw(np.column_stack([36.0 * np.cos(ang8), 36.0 * np.sin(ang8)])), max_edge=4.0)
    base = _beveled_poly(oct_o, z_thick=6.8, bevel=1.8, bot_bevel=0.45, name="ch_rdv_base")
    moat = mf.Manifold.cylinder(3.0, 24.0, 25.5, circular_segments=56).translate([0.0, 0.0, 4.6])
    star = make_radial_star_mm(0.0, 0.0, 8, 22.0, 15.0, 8.5, z_base=2.8, z_skirt=5.0, z_valley=6.4, z_apex=9.2, phase_deg=90.0)
    core = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 6.4, z_base=4.5, z_girdle=7.6, z_apex=10.4)
    rivs = union_all([
        make_domed_bead_mm(30.0 * math.cos(a), 30.0 * math.sin(a), 2.1, 2.1, z_base=3.0, z_foot=6.2, z_peak=8.2, n_ang=18, n_rad=6)
        for a in ang8
    ])
    m = clip_flat_back((base - moat) + star + core + rivs, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(0.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C007 — Yoru (Duelist)
# ---------------------------------------------------------------------------
def build_c007_h01_yoru_oni_mask(with_rig: bool = True) -> mf.Manifold:
    """Mannequin-fitted Yoru Oni-Tech Dimensional Drift Half-Mask (IPD=64mm under-eye scallops, exact +2 genus lock!)."""
    # Canonical Yoru Dimensional Drift mempo half-mask silhouette (166 mm wide x 96 mm tall):
    # High nose bridge crest at X=0, sculpted under-eye orbital scallops centered at X=±32mm (IPD=64mm),
    # dramatic upswept Oni cheekbone horn-wings at temples, and pointed samurai chin armor!
    outer_L = np.array([
        [0.0, 38.0], [-14.0, 31.0], [-28.0, 17.0], [-44.0, 19.0],
        [-64.0, 34.0], [-83.0, 44.0], [-80.0, 14.0], [-72.0, -10.0],
        [-52.0, -32.0], [-28.0, -45.0], [0.0, -52.0],
    ], dtype=np.float64)

    # Sculpted canonical Oni-Tech reliefs matching DokiDoki reference:
    # 1. Swept upper cheekbone wing armor rim flaring out to the temple horns
    wing_L = [(14.0, 16.0), (36.0, 12.0), (62.0, 26.0), (78.0, 36.0)]
    wing_R = [(14.0, 7.0), (38.0, 3.0), (64.0, 14.0), (76.0, 22.0)]
    cheek_wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        wing_L, wing_R, prof_baroque_keel(z_foot=4.2, z_peak_fn=lambda s: 9.8 + 1.8 * math.sin(s * math.pi), sharpness=0.72),
        n_s=48, n_u=18, z_base=0.8, name="yoru_cheek_wing",
    ))
    # 2. Prominent sculpted samurai Oni nose ridge & flaring nostril armor plates
    ns_L = [(0.0, 35.0), (-8.5, 16.0), (-11.0, 0.0), (0.0, -6.0)]
    ns_R = [(-x, y) for (x, y) in ns_L]
    nose = clip_flat_back_mm(build_sculpted_ribbon_mm(
        ns_L, ns_R, prof_baroque_keel(z_foot=4.4, z_peak_fn=13.2, sharpness=0.74),
        n_s=40, n_u=18, z_base=0.8, name="yoru_nose",
    ))
    # 3. Bold Oni cheek-armor jaw flares flanking the snarling mouth bay!
    jaw_cheek_r = _beveled_poly(
        np.array([[28.0, 4.0], [72.0, 8.0], [66.0, -14.0], [44.0, -30.0], [26.0, -18.0]], dtype=np.float64),
        z_thick=9.2, bevel=1.8, z_base=0.8, center_peak_add=0.8, name="yoru_jaw_cheek",
    )
    # 4. Iconic bared Oni tusks/fangs (tall curved lower canine fangs + upper fang points + 2 central incisors!)
    lower_fang_r = _beveled_poly(
        np.array([[15.0, -34.0], [25.0, -28.0], [29.0, -4.0], [18.0, -14.0]], dtype=np.float64),
        z_thick=11.6, bevel=1.4, z_base=1.0, center_peak_add=0.9, name="yoru_lo_fang",
    )
    upper_fang_r = _beveled_poly(
        np.array([[12.0, -8.0], [20.0, -8.0], [18.0, -22.0], [11.0, -18.0]], dtype=np.float64),
        z_thick=10.2, bevel=1.1, z_base=1.0, name="yoru_up_fang",
    )
    incisor_r = _beveled_poly(
        np.array([[2.2, -32.0], [10.8, -32.0], [10.0, -17.0], [2.5, -17.0]], dtype=np.float64),
        z_thick=9.8, bevel=1.0, z_base=1.0, name="yoru_incisor",
    )
    # Pointed beveled Oni chin guard & temple hex bolt accents
    chin = _beveled_poly(
        np.array([[-26.0, -36.0], [26.0, -36.0], [18.0, -48.0], [0.0, -51.0], [-18.0, -48.0]], dtype=np.float64),
        z_thick=8.8, bevel=1.5, z_base=0.8, name="yoru_chin",
    )
    bolts = union_all([_hex_bolt_boss(sx * 56.0, -6.0, 2.4, 5.0, 10.2) for sx in (-1.0, 1.0)])
    reliefs = [
        mirror_x_union(cheek_wing_r + jaw_cheek_r + lower_fang_r + upper_fang_r + incisor_r),
        nose, chin, bolts,
    ]

    # Build clean build123d chamfered mask shell (0.00 mm² SI on concave brow scallops!) + exact +2 genus bridges
    right_pts = [(-float(x), float(y)) for (x, y) in reversed(outer_L[1:-1])]
    mask_poly = _ensure_ccw(np.vstack([outer_L, np.array(right_pts, dtype=np.float64)]))
    with bd.BuildPart() as _bp_ym:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*[(float(p[0]), float(p[1])) for p in mask_poly], align=None)
        bd.extrude(amount=4.8)
        _te_ym = _bp_ym.edges().filter_by(lambda e: abs(e.center().Z - 4.8) < 1e-3)
        bd.chamfer(_te_ym, length=1.1)
    shell_m = _bd_to_manifold(_bp_ym.part, tol=0.04, ang_tol=0.15, name="yoru_shell")
    flat = clip_flat_back_mm(union_all([shell_m] + reliefs))
    if with_rig:
        brs = [
            _make_clean_underside_bridge(-56.0, 2.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
            _make_clean_underside_bridge(56.0, 2.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        ]
        flat = union_all([flat] + brs)
    return apply_mw99_dome_wrap(flat, r_horiz=78.5, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def build_c007_h02_shoulder_spike_plaque() -> mf.Manifold:
    """Curved Yoru streetwear jacket shoulder-spike plaque with 3 con-safe pyramid spikes & 2 underside bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-46.0, -18.0], [-28.0, -29.0], [28.0, -29.0], [46.0, -18.0],
        [42.0, 16.0], [22.0, 29.0], [-22.0, 29.0], [-42.0, 16.0],
    ], dtype=np.float64)), max_edge=2.6)
    plate = _beveled_poly(outer, z_thick=6.2, bevel=1.6, bot_bevel=0.40, name="yoru_sh_plate")
    # Diagonal dimensional rift slash grooves (rotate locally BEFORE translating!)
    slash_r = _chamfered_box(16.0, 2.6, 2.4, bevel=0.4, cx=0.0, cy=0.0, z0=4.8).rotate([0.0, 0.0, -32.0]).translate([26.0, 14.0, 0.0])
    # 3 graduated con-safe faceted armor pyramid spikes running across shoulder ridge!
    sp_c = _make_blunt_pyramid_spike(0.0, 0.0, 10.5, 11.5, z_base=3.0, z_tip=17.5, n_sides=4, rot_deg=45.0)
    sp_s = _make_blunt_pyramid_spike(25.0, -3.0, 8.2, 8.8, z_base=3.0, z_tip=14.2, n_sides=4, rot_deg=45.0)
    bolts = union_all([_hex_bolt_boss(sx * 34.0, -15.0, 2.2, 3.0, 6.8) for sx in (-1.0, 1.0)])
    flat = clip_flat_back_mm((plate - mirror_x_union(slash_r)) + sp_c + mirror_x_union(sp_s) + bolts)
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=14.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=14.0, tun_h=2.8, length=10.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=90.0, r_vert=138.0, bridges=None, max_edge_mm=2.2)


def build_c007_h03_folding_comb_sheath() -> mf.Manifold:
    """Yoru's sleek closed balisong folding-comb sheath prop (142 x 29 x 11.4 mm) with C^2 fluted spine scales, knurled grip, beveled tooth guard & Oni hinge cap."""
    L, W, Z = 138.0, 28.0, 9.2
    hl, hw = 0.5 * L, 0.5 * W
    pts = [
        (-hw + 4.0, -hl), (hw - 4.0, -hl), (hw, -hl + 5.0), (hw, hl - 6.0),
        (hw - 4.5, hl), (-hw + 4.5, hl), (-hw, hl - 6.0), (-hw, -hl + 5.0),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=Z)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - Z) < 0.05), length=1.5)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.45)
        except Exception:
            pass
    body = build123d_to_manifold(bp, name="yoru_comb_body")

    # Sculpted C^2 CubicSpline fluted spine scales crowning left & right closed balisong handles!
    sp_L = [(11.8, -58.0), (12.4, -18.0), (12.4, 18.0), (11.2, 54.0)]
    sp_R = [(3.4, -58.0), (3.2, -18.0), (3.2, 18.0), (3.4, 54.0)]
    scale_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        sp_L, sp_R, prof_concave_fluted_band(z_foot=7.2, z_rim_in=10.6, z_rim_out=10.8, z_floor=9.0),
        n_s=52, n_u=18, z_base=5.0, name="yoru_comb_scale",
    ))

    # Center beveled comb-tooth guard channel + 5 skeletal lightening ports per scale + knurled side grip grooves!
    seam = _chamfered_box(2.4, L - 20.0, 3.4, bevel=0.45, cx=0.0, cy=-2.0, z0=Z - 2.4)
    cuts = [seam]
    for ky in np.linspace(-36.0, 36.0, 5):
        for sx in (-1.0, 1.0):
            cuts.append(mf.Manifold.cylinder(4.8, 2.7, 3.4, circular_segments=24).translate([sx * 7.6, float(ky), Z - 2.0]))
    for ky in np.linspace(-48.0, -14.0, 7):
        for sx in (-1.0, 1.0):
            cuts.append(_chamfered_box(3.4, 1.8, Z + 2.0, bevel=0.35, cx=sx * hw, cy=float(ky), z0=-1.0))

    # Stylized Oni-fang sculpted hinge cap at top (+Y) + twin revolved domed pivot pin caps + comb-tooth ridge studs!
    oni_cap_L = [(0.0, hl - 4.0), (8.0, hl - 8.0), (13.2, hl - 18.0)]
    oni_cap_R = [(0.0, hl - 14.0), (5.5, hl - 17.0), (9.5, hl - 25.0)]
    oni_cap_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        oni_cap_L, oni_cap_R, prof_baroque_keel(z_foot=8.2, z_peak_fn=11.8, sharpness=0.70),
        n_s=32, n_u=16, z_base=5.0, name="yoru_comb_oni_cap",
    ))
    piv_ring_prof = np.array([[1.8, 7.0], [4.2, 7.0], [4.4, 10.6], [3.4, 11.4], [2.2, 11.4], [1.8, 10.2]], dtype=np.float64)
    piv_r = (
        mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(piv_ring_prof)]), circular_segments=28)
        + make_domed_bead_mm(0.0, 0.0, 2.0, 2.0, z_base=8.0, z_foot=10.6, z_peak=12.0, n_ang=20, n_rad=6)
    ).translate([7.6, hl - 11.5, 0.0])
    gem_cap = make_faceted_diamond_gem_mm(0.0, hl - 22.0, 3.8, 7.2, z_base=Z - 2.0, z_girdle=Z + 0.6, z_apex=Z + 2.4)
    studs_r = union_all([
        make_domed_bead_mm(7.6, float(ky), 1.8, 1.8, z_base=7.5, z_foot=9.8, z_peak=11.0, n_ang=16, n_rad=5)
        for ky in (-50.0, 50.0)
    ])
    latch = make_jump_ring_eyelet(0.0, -hl - 3.5, outer_r=6.8, hole_r=3.2, z_base=0.0, z_top=6.2, bevel=0.9, n_seg=36)

    comb = clip_flat_back(
        ((body + mirror_x_union(scale_r)) - union_all(cuts))
        + mirror_x_union(oni_cap_r + piv_r + studs_r)
        + gem_cap + latch,
        z_min=0.0,
    )
    comb = apply_magnet_pocket(comb, cx=0.0, cy=28.0, dia=8.2, depth=2.1)
    comb = apply_magnet_pocket(comb, cx=0.0, cy=-28.0, dia=8.2, depth=2.1)
    return _ground_manifold(comb, center_xy=True)


def build_c007_p02_hip_chain_carabiner() -> mf.Manifold:
    """Streetwear hip-chain tactical carabiner anchor with beveled belt loop & lower chain ring."""
    top_plate = _chamfered_box(34.0, 22.0, 6.2, bevel=1.1, cx=0.0, cy=14.0, z0=0.0)
    slot = _beveled_slot_cutter(22.0, 5.2, 0.0, 6.2, flare=0.75, cx=0.0, cy=14.0)
    ang = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    ro = np.column_stack([14.5 * np.cos(ang), -10.0 + 14.5 * np.sin(ang)])
    ri = np.column_stack([8.2 * np.cos(ang), -10.0 + 8.2 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.2, z_ridge=6.4, z_inner_lip=2.2, name="yoru_carab")
    neck = _chamfered_box(12.0, 12.0, 5.4, bevel=0.8, cx=0.0, cy=4.0, z0=0.0)
    bolts = mirror_x_union(_hex_bolt_boss(13.0, 14.0, 2.0, 3.0, 6.6))
    return _ground_manifold(clip_flat_back((top_plate - slot) + ring + neck + bolts, z_min=0.0), center_xy=True)


def build_c007_p03_belt_keeper() -> mf.Manifold:
    """Rift-tech 35mm belt keeper slide with recessed diagonal slash & corner hex bolts."""
    base = _chamfered_box(46.0, 22.0, 6.6, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    s1 = _beveled_slot_cutter(35.0, 5.2, 0.0, 6.6, flare=0.75, cx=0.0, cy=5.2)
    s2 = _beveled_slot_cutter(35.0, 5.2, 0.0, 6.6, flare=0.75, cx=0.0, cy=-5.2)
    bolts = mirror_x_union(_hex_bolt_boss(19.5, 0.0, 2.1, 3.0, 7.0))
    return _ground_manifold(clip_flat_back((base - (s1 + s2)) + bolts, z_min=0.0), center_xy=True)


# ---------------------------------------------------------------------------
# C008 — Omen (Controller)
# ---------------------------------------------------------------------------
def build_c008_h01_omen_shadow_faceplate(with_rig: bool = True) -> mf.Manifold:
    """Mannequin-fitted Omen 3-Slit Shadow Hood Faceplate (IPD=64mm, deep central 3rd vertical canyon, exact +2 genus lock: Clean=2, Rigged=4!)."""
    # Gothic phantom hooded faceplate contour (left half X <= 0, 152 mm wide x 154 mm tall)
    outer_L = np.array([
        [0.0, 77.0], [-28.0, 73.0], [-56.0, 58.0], [-74.0, 32.0], [-76.0, 2.0],
        [-70.0, -30.0], [-54.0, -56.0], [-28.0, -72.0], [0.0, -77.0],
    ], dtype=np.float64)
    thick = 5.4
    outer_full = _mirror_left_half_contour_to_closed_ccw(outer_L)
    outer_sub = _subdivide_polygon(outer_full, max_edge=2.6)
    r_bot = _offset_polygon_inward(outer_sub, 0.55)
    r_top = _offset_polygon_inward(outer_sub, 1.9)
    c_xy = outer_sub.mean(axis=0)
    shell = make_prism_from_rings(
        rings_xy=[r_bot, outer_sub, outer_sub, r_top],
        rings_z=[0.0, 0.55, thick - 1.9, thick],
        close_bot_pt=[float(c_xy[0]), float(c_xy[1]), 0.0],
        close_top_pt=[float(c_xy[0]), float(c_xy[1]), thick + 0.35],
        name="omen_mask_shell",
    )

    # Tall sculpted twin vertical C^2 shadow-cowl pillars flanking the central 3rd vertical slit (X = ±6.4..±16.5 mm -> Z=12.4 mm)!
    p_L = [(6.4, 44.0), (6.4, 10.0), (6.4, -22.0), (5.8, -38.0)]
    p_R = [(16.5, 38.0), (17.5, 10.0), (16.5, -20.0), (12.0, -44.0)]
    center_pillar_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        p_L, p_R, prof_baroque_keel(z_foot=4.8, z_peak_fn=lambda s: 12.4 - 2.6 * (s ** 1.4), sharpness=0.72),
        n_s=48, n_u=20, z_base=1.0, name="omen_center_pillar",
    ))
    # Hooded Gothic brow crown flange arching continuously over all 3 vertical slits!
    brow_L = [(0.0, 50.0), (-26.0, 52.0), (-56.0, 40.0), (-66.0, 20.0)]
    brow_R = [(0.0, 62.0), (-28.0, 63.0), (-60.0, 49.0), (-70.0, 27.0)]
    brow_l = clip_flat_back_mm(build_sculpted_ribbon_mm(
        brow_L, brow_R, prof_baroque_keel(z_foot=4.8, z_peak_fn=11.4, sharpness=0.70),
        n_s=48, n_u=18, z_base=1.0, name="omen_brow",
    ))
    # Sleek tapered shadow-cowl cheek plates flowing smoothly toward chin point (softened — NO harsh horizontal jaw shelf!)
    cheek_r = _beveled_poly(
        np.array([[44.0, 26.0], [66.0, 14.0], [62.0, -28.0], [34.0, -56.0], [22.0, -46.0], [38.0, -22.0]], dtype=np.float64),
        z_thick=8.8, bevel=1.8, z_base=1.0, name="omen_cheek",
    )
    # Subtle soft lower vertical chin keel melting organically into lower cowl
    chin_L = [(0.0, -34.0), (-8.5, -52.0), (0.0, -70.0)]
    chin_R = [(0.0, -34.0), (8.5, -52.0), (0.0, -70.0)]
    chin_keel = clip_flat_back_mm(build_sculpted_ribbon_mm(
        chin_L, chin_R, prof_baroque_keel(z_foot=4.8, z_peak_fn=7.8, sharpness=0.55),
        n_s=32, n_u=16, z_base=1.0, name="omen_chin_soft",
    ))
    flat = union_all([shell, mirror_x_union(center_pillar_r + brow_l + cheek_r), chin_keel])

    # Cut 2 beveled through-eye vertical slits strictly centered at IPD = 64 mm (X = ±32 mm, Y = -14..+35 mm) -> Clean genus == 2!
    eye_poly_r = _subdivide_polygon(_ensure_ccw(np.array([
        [25.5, 35.0], [38.5, 31.0], [36.5, -15.0], [26.5, -11.0],
    ], dtype=np.float64)), max_edge=2.0)
    eye_c = eye_poly_r.mean(axis=0)
    eye_flared = eye_c + 1.14 * (eye_poly_r - eye_c)
    eye_back_flared = eye_c + 1.06 * (eye_poly_r - eye_c)
    cut_eye_r = make_prism_from_rings(
        rings_xy=[eye_back_flared, eye_poly_r, eye_poly_r, eye_flared, eye_flared],
        rings_z=[-1.5, 0.65, thick - 1.1, thick + 0.6, thick + 10.0],
        close_bot_pt=[float(eye_c[0]), float(eye_c[1]), -1.5],
        close_top_pt=[float(eye_c[0]), float(eye_c[1]), thick + 10.0],
        name="omen_eye_cut",
    )

    # Cut DEEP high-contrast central 3rd vertical shadow-slit canyon (X = -6.0..+6.0, Y = -24..+39, floor at Z = 2.4mm -> 10.0mm deep chasm, solid backwall so genus stays EXACTLY 2!)
    c_slit_bot = _subdivide_polygon(_ensure_ccw(np.array([
        [-5.6, 39.0], [5.6, 39.0], [4.6, -24.0], [-4.6, -24.0],
    ], dtype=np.float64)), max_edge=2.4)
    c_slit_top = _offset_polygon_inward(c_slit_bot, -1.8)
    cut_center_slit = make_prism_from_rings(
        rings_xy=[c_slit_bot, c_slit_bot, c_slit_top, c_slit_top],
        rings_z=[2.4, 8.8, 12.0, 18.0],
        close_bot_pt=[0.0, 8.0, 2.4],
        close_top_pt=[0.0, 8.0, 18.0],
        name="omen_center_slit_trench",
    )
    flat = clip_flat_back_mm(flat - (mirror_x_union(cut_eye_r) + cut_center_slit))

    # Explicit symmetric temple bridges well outside eye slits -> EXACT +2 genus lock (Clean=2, Rigged=4)!
    if with_rig:
        brs = [
            _make_clean_underside_bridge(-56.0, -4.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.5),
            _make_clean_underside_bridge(56.0, -4.0, tun_w=10.4, tun_h=2.8, length=9.6, axis="y", base_embed=1.5),
        ]
        flat = union_all([flat] + brs)

    return apply_mw99_dome_wrap(flat, r_horiz=78.5, r_vert=128.0, bridges=None, max_edge_mm=2.0)


def build_c008_h02_gothic_shoulder_pauldron() -> mf.Manifold:
    """Curved armored Omen Gothic 3-tier lamellar shoulder pauldron with C^2 spine crest & 2 harness bridges."""
    # Main contoured dark-knight shoulder carapace (130 x 106 mm)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 53.0], [-42.0, 46.0], [-65.0, 18.0], [-60.0, -28.0],
        [-34.0, -50.0], [0.0, -53.0], [34.0, -50.0], [60.0, -28.0],
        [65.0, 18.0], [42.0, 46.0],
    ], dtype=np.float64)), max_edge=3.0)
    shell = _beveled_poly(outer, z_thick=6.2, bevel=1.8, bot_bevel=0.45, name="omen_pauld_shell")

    # 3 stepped overlapping lamellar chevron armor plates + central Gothic spine ridge
    tiers = []
    for i, (yy, ww, hh, zz) in enumerate([(22.0, 96.0, 26.0, 8.6), (-4.0, 108.0, 26.0, 8.2), (-28.0, 86.0, 24.0, 7.8)]):
        t_poly = _subdivide_polygon(_ensure_ccw(np.array([
            [0.0, yy + 0.55 * hh], [-0.5 * ww, yy + 0.15 * hh], [-0.46 * ww, yy - 0.55 * hh],
            [0.0, yy - 0.25 * hh], [0.46 * ww, yy - 0.55 * hh], [0.5 * ww, yy + 0.15 * hh],
        ], dtype=np.float64)), max_edge=3.2)
        tiers.append(_beveled_poly(t_poly, z_thick=zz, bevel=1.4, z_base=0.5, name=f"omen_tier_{i}"))

    # Central sculpted spine keel running top-to-bottom
    sp_L = [(0.0, 48.0), (-8.5, 16.0), (-7.5, -18.0), (0.0, -48.0)]
    sp_R = [(-x, y) for (x, y) in sp_L]
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(
        sp_L, sp_R, prof_baroque_keel(z_foot=5.4, z_peak_fn=12.4, sharpness=0.72),
        n_s=52, n_u=20, z_base=0.8, name="omen_pauld_spine",
    ))
    rivets = union_all([
        _hex_bolt_boss(sx * rx, ry, 2.4, 4.5, 9.2)
        for sx in (-1.0, 1.0) for (rx, ry) in [(36.0, 20.0), (42.0, -6.0), (32.0, -30.0)]
    ])

    flat = clip_flat_back_mm(union_all([shell] + tiers + [spine, rivets]))
    brs = [
        _make_clean_underside_bridge(-34.0, 4.0, tun_w=16.0, tun_h=3.2, length=11.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(34.0, 4.0, tun_w=16.0, tun_h=3.2, length=11.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=96.0, r_vert=132.0, bridges=None, max_edge_mm=2.0)


def build_c008_h03_forearm_bandage_cuff() -> mf.Manifold:
    """Curved segmented Omen forearm armor bandage-clasp cuff wrapped to r_horiz=40mm with 2 elastic bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-54.0, -28.0], [54.0, -28.0], [50.0, 28.0], [-50.0, 28.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.4, bot_bevel=0.35, name="omen_cuff_base")
    # 4 segmented overlapping forearm armor band plates + twin vertical locking spine straps!
    bands = [
        _chamfered_box(100.0, 10.5, 2.8, bevel=0.75, cx=0.0, cy=float(yy), z0=4.6)
        for yy in (-19.5, -6.5, 6.5, 19.5)
    ]
    rails = mirror_x_union(_chamfered_box(10.0, 52.0, 4.4, bevel=0.85, cx=22.0, cy=0.0, z0=4.4))
    slit_center = union_all([
        _chamfered_box(2.6, 36.0, 3.0, bevel=0.45, cx=sx, cy=0.0, z0=6.2)
        for sx in (-6.5, 0.0, 6.5)
    ])
    bolts = union_all([_hex_bolt_boss(sx * 22.0, sy, 2.1, 5.0, 9.2) for sx in (-1.0, 1.0) for sy in (-19.5, 0.0, 19.5)])

    flat = clip_flat_back_mm(union_all([base] + bands + [rails, slit_center, bolts]))
    brs = [
        _make_clean_underside_bridge(-36.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(36.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=40.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c008_p01_shadow_cloak_clasp() -> mf.Manifold:
    """Pointed Gothic shield cloak clasp with Omen's signature triple shadow-slit grooves & brooch/magnet back."""
    outer = _ensure_ccw(np.array([
        [-20.0, 26.0], [20.0, 26.0], [24.0, 12.0], [18.0, -10.0], [0.0, -28.0], [-18.0, -10.0], [-24.0, 12.0],
    ], dtype=np.float64))
    shield = _beveled_poly(outer, z_thick=6.2, bevel=1.5, bot_bevel=0.35, name="omen_clasp")
    slits = union_all([
        _chamfered_box(3.4, h, 2.8, bevel=0.45, cx=sx, cy=2.0, z0=4.4)
        for (sx, h) in [(-9.5, 24.0), (0.0, 32.0), (9.5, 24.0)]
    ])
    rivs = union_all([_hex_bolt_boss(sx * 16.0, 19.0, 2.0, 3.0, 6.6) for sx in (-1.0, 1.0)])
    stud_b = make_domed_bead_mm(0.0, -18.5, 2.4, 2.4, z_base=2.5, z_foot=5.8, z_peak=7.6, n_ang=20, n_rad=7)
    m = clip_flat_back((shield - slits) + rivs + stud_b, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 4.0), brooch_len=26.0, magnets_xy=[(0.0, 2.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c008_p03_knuckle_plate() -> mf.Manifold:
    """Armored phantom gauntlet 4-knuckle bar plate with twin hidden rear stitch tunnels."""
    base = _chamfered_box(72.0, 20.0, 5.2, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    knuckles = union_all([
        _make_blunt_pyramid_spike(kx, 0.0, 6.8, 6.8, z_base=3.0, z_tip=9.2, n_sides=4, rot_deg=45.0)
        for kx in (-24.0, -8.0, 8.0, 24.0)
    ])
    studs = union_all([
        make_domed_bead_mm(sx, 0.0, 2.0, 2.0, z_base=2.0, z_foot=4.8, z_peak=6.4, n_ang=16, n_rad=5)
        for sx in (-32.5, -16.0, 0.0, 16.0, 32.5)
    ])
    m = clip_flat_back(base + knuckles + studs, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=-20.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=20.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C009 — Neon (Duelist)
# ---------------------------------------------------------------------------
def build_c009_h01_collar_power_yoke() -> mf.Manifold:
    """Curved Neon lightning-bolt collar power-pack yoke with Surge-Core hex reactor & 2 harness bridges."""
    # Swept V-chevron athletic power-collar chassis (146 x 64 mm, build123d true chamfer -> 0 SI after dome wrap!)
    yoke_pts = _ensure_ccw(np.array([
        [0.0, -24.0], [-30.0, -14.0], [-73.0, 12.0], [-66.0, 30.0],
        [-22.0, 10.0], [0.0, 16.0], [22.0, 10.0], [66.0, 30.0],
        [73.0, 12.0], [30.0, -14.0],
    ], dtype=np.float64))
    with bd.BuildPart() as _bp_n:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*[(float(p[0]), float(p[1])) for p in yoke_pts], align=None)
        bd.extrude(amount=6.2)
        _te_n = _bp_n.edges().filter_by(lambda e: abs(e.center().Z - 6.2) < 1e-3)
        bd.chamfer(_te_n, length=1.45)
    yoke = _bd_to_manifold(_bp_n.part, tol=0.04, ang_tol=0.15, name="neon_yoke")

    # Twin sculpted jagged lightning-bolt energy conduit ribbons sweeping along V-arms!
    b_L = [(14.0, 2.0), (32.0, 6.0), (36.0, -2.0), (54.0, 12.0), (66.0, 20.0)]
    b_R = [(14.0, -5.0), (30.0, -2.0), (34.0, -8.5), (52.0, 4.0), (64.0, 14.0)]
    bolt_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        b_L, b_R, prof_baroque_keel(z_foot=4.2, z_peak_fn=9.8, sharpness=0.72),
        n_s=52, n_u=18, z_base=0.8, name="neon_yoke_bolt",
    ))
    # Central hexagonal Surge-Core reactor housing + faceted crystal core + cooling slats
    core_o = _poly_hex(0.0, -2.0, 17.0, 17.0, rot_deg=30.0)
    core_m = _poly_hex(0.0, -2.0, 13.5, 13.5, rot_deg=30.0)
    core_i = _poly_hex(0.0, -2.0, 9.8, 9.8, rot_deg=30.0)
    core_ring = make_beveled_frame_ring(core_o, core_m, core_i, z_base=1.0, z_outer_lip=4.2, z_ridge=9.6, z_inner_lip=6.0, name="neon_core_fr")
    core_gem = _make_faceted_hex_gem(0.0, -2.0, 9.2, 9.2, z_base=3.0, z_girdle=7.0, z_table=11.4, rot_deg=30.0, name="neon_core_gem")
    bolts = union_all([_hex_bolt_boss(sx * 58.0, 18.0, 2.2, 3.6, 7.2) for sx in (-1.0, 1.0)])

    flat = clip_flat_back_mm(union_all([yoke, mirror_x_union(bolt_r), core_ring, core_gem, bolts]))
    brs = [
        _make_clean_underside_bridge(-42.0, 6.0, tun_w=14.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(42.0, 6.0, tun_w=14.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=150.0, bridges=None, max_edge_mm=2.2)


def build_c009_h02_forearm_conduit_fins() -> mf.Manifold:
    """Curved Neon forearm electric-conduit fin armor plate wrapped to r_horiz=39mm with 2 elastic bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-34.0, -56.0], [34.0, -56.0], [38.0, 16.0], [20.0, 58.0], [-20.0, 58.0], [-38.0, 16.0],
    ], dtype=np.float64)), max_edge=2.6)
    plate = _beveled_poly(outer, z_thick=5.4, bevel=1.4, bot_bevel=0.35, name="neon_arm_plate")
    # Twin tall swept aerodynamic lightning conduit fins running longitudinally along forearm!
    f_L = [(10.0, -48.0), (14.0, -10.0), (16.0, 24.0), (9.0, 50.0)]
    f_R = [(19.0, -48.0), (24.0, -10.0), (25.0, 24.0), (14.0, 48.0)]
    fin_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        f_L, f_R, prof_acanthus_blade(z_foot_L=4.0, z_foot_R=4.0, z_peak_fn=lambda s: 11.4 - 2.6 * abs(s - 0.5), ridge_u=0.42),
        n_s=56, n_u=20, z_base=0.8, name="neon_arm_fin",
    ))
    # Central 4 stepped voltage charge indicator bars + speed diamond cap
    bars = union_all([
        _chamfered_box(12.0, 6.2, 2.4, bevel=0.45, cx=0.0, cy=float(yy), z0=4.6)
        for yy in (-28.0, -12.0, 4.0, 20.0)
    ])
    cap = make_faceted_diamond_gem_mm(0.0, 38.0, 5.2, 9.2, z_base=3.0, z_girdle=6.2, z_apex=9.2)
    flat = clip_flat_back_mm(plate + mirror_x_union(fin_r) + bars + cap)
    brs = [
        _make_clean_underside_bridge(0.0, -30.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(0.0, 28.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=39.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c009_h03_sneaker_heel_wing() -> mf.Manifold:
    """Curved angled Neon sneaker heel-wing clip with triple swept aero-bolt blades & heel clip bridge."""
    # Swept triple aerodynamic speed-wing feathers pointing toward rear (+X, +Y)
    w1_L = [(-42.0, -10.0), (-14.0, -6.0), (18.0, 4.0), (46.0, 18.0)]
    w1_R = [(-40.0, -18.0), (-10.0, -15.0), (16.0, -5.0), (42.0, 11.0)]
    w1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w1_L, w1_R, prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=lambda s: 7.4 - 1.6 * s, ridge_u=0.38),
        n_s=56, n_u=20, z_base=-0.6, name="neon_wing1",
    ))
    w2_L = [(-32.0, 2.0), (-4.0, 7.0), (22.0, 17.0), (38.0, 24.0)]
    w2_R = [(-30.0, -6.0), (-2.0, -1.0), (20.0, 9.0), (34.0, 18.0)]
    w2 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w2_L, w2_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.66),
        n_s=48, n_u=18, z_base=-0.6, name="neon_wing2",
    ))
    w3_L = [(-34.0, -16.0), (-6.0, -16.0), (18.0, -12.0), (30.0, -6.0)]
    w3_R = [(-32.0, -22.0), (-4.0, -22.0), (14.0, -18.0), (26.0, -11.0)]
    w3 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w3_L, w3_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.62),
        n_s=44, n_u=18, z_base=-0.6, name="neon_wing3",
    ))
    root = _chamfered_box(34.0, 22.0, 4.4, bevel=0.9, cx=-22.0, cy=-8.0, z0=0.0)
    bolt = _hex_bolt_boss(-28.0, -8.0, 2.6, 2.0, 6.2)
    flat = clip_flat_back_mm(union_all([root, w1, w2, w3, bolt]))
    br = _make_clean_underside_bridge(-22.0, -8.0, tun_w=14.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5)
    return apply_mw99_dome_wrap(flat + br, r_horiz=68.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c009_p01_lightning_chest_clip() -> mf.Manifold:
    """Faceted Neon zigzag lightning-bolt chest plaque with domed core stud & hidden rear magnet + stitch tunnel."""
    bolt_pts = _ensure_ccw(np.array([
        [4.0, 24.0], [-14.0, 2.0], [-2.0, 2.0], [-10.0, -24.0],
        [14.0, -2.0], [2.0, -2.0], [12.0, 24.0],
    ], dtype=np.float64))
    plate = _beveled_poly(bolt_pts, z_thick=5.8, bevel=1.3, bot_bevel=0.35, center_peak_add=0.8, name="neon_bolt_plq")
    core = make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=3.0, z_foot=5.8, z_peak=7.8, n_ang=22, n_rad=7)
    m = clip_flat_back(plate + core, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.0, tunnel_h=1.35, pocket_len=1.8, axis="y")
    return _ground_manifold(m, center_xy=True)


def build_c009_p03_lightning_hairpin() -> mf.Manifold:
    """Sleek electric-bolt hairpin bar with solid beveled speed-bezel base, domed rivets & recessed rear bobby-pin tunnel."""
    base = _chamfered_box(54.0, 14.0, 4.2, bevel=1.0, cx=0.0, cy=0.0, z0=0.0)
    bolt_pts = _ensure_ccw(np.array([
        [-29.0, -4.5], [-3.0, -8.0], [-6.5, -1.5], [29.0, 4.5],
        [3.0, 8.0], [6.5, 1.5],
    ], dtype=np.float64))
    bolt = _beveled_poly(bolt_pts, z_thick=6.2, bevel=1.1, z_base=0.0, bot_bevel=0.25, center_peak_add=0.6, name="neon_hp")
    rivs = union_all([
        make_domed_bead_mm(sx * 21.0, sy * 3.8, 1.8, 1.8, z_base=2.0, z_foot=4.0, z_peak=5.4, n_ang=16, n_rad=5)
        for sx, sy in [(-1.0, 1.0), (1.0, -1.0)]
    ])
    m = clip_flat_back(base + bolt + rivs, z_min=0.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=4.0, bar_thick=1.25, tunnel_w=3.2, tunnel_h=1.55, pocket_len=2.6, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c009_p04_hip_surge_pack_plaque() -> mf.Manifold:
    """Neon's angular hip bio-electric surge-pack battery plate with cooling louvers, charge LEDs & rear brooch/magnet rig."""
    outer = _ensure_ccw(np.array([
        [-38.0, -22.0], [-28.0, -28.0], [28.0, -28.0], [38.0, -22.0],
        [38.0, 22.0], [28.0, 28.0], [-28.0, 28.0], [-38.0, 22.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.6, bot_bevel=0.45, name="neon_surge_pack")
    bay = _chamfered_box(50.0, 34.0, 2.8, bevel=0.6, cx=0.0, cy=0.0, z0=5.4)
    bars = union_all([_chamfered_box(42.0, 4.2, 2.4, bevel=0.45, cx=0.0, cy=float(yy), z0=5.2) for yy in (-9.5, 0.0, 9.5)])
    leds = union_all([make_domed_bead_mm(sx * 29.0, 0.0, 2.6, 2.6, z_base=4.5, z_foot=7.0, z_peak=8.8, n_ang=20, n_rad=7) for sx in (-1.0, 1.0)])
    bolts = union_all([_hex_bolt_boss(sx * 30.0, sy * 19.0, 2.2, 4.5, 8.0) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    m = clip_flat_back((body - bay) + bars + leds + bolts, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=34.0, magnets_xy=[(-18.0, 0.0, 8.2), (18.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C010 — Raze (Duelist)
# ---------------------------------------------------------------------------
def build_c010_h01_raze_headphone_cup() -> mf.Manifold:
    """Hollowed ergonomic Raze tactical angled headphone earcup with top 15mm headband slot & rotary volume wheel."""
    return make_tactical_headphone_cup(
        w_mm=68.0, h_mm=84.0, z_depth=23.0, style="angular_tech", headband_slot_w=15.0,
    )


def build_c010_h02_boombot_badge() -> mf.Manifold:
    """Sculpted Raze Boom-Bot mini chest/belt badge with twin optics, toothed blast grin & brooch/magnet back."""
    outer = _ensure_ccw(np.array([
        [-22.0, -28.0], [22.0, -28.0], [34.0, -14.0], [34.0, 14.0],
        [20.0, 28.0], [-20.0, 28.0], [-34.0, 14.0], [-34.0, -14.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.4, bevel=1.8, bot_bevel=0.45, name="raze_bb_body")
    # Recessed visor band + twin glowing circular Boom-Bot sensor optics!
    visor_cut = _chamfered_box(50.0, 16.0, 2.6, bevel=0.55, cx=0.0, cy=7.0, z0=5.6)
    eye_r = make_domed_bead_mm(13.0, 7.0, 6.2, 6.2, z_base=3.8, z_foot=6.2, z_peak=9.8, n_ang=28, n_rad=9)
    # Recessed toothed hazard jaw grille at bottom
    mouth_cut = _chamfered_box(40.0, 11.0, 2.6, bevel=0.5, cx=0.0, cy=-12.5, z0=5.6)
    teeth = union_all([
        _chamfered_box(3.4, 10.0, 2.2, bevel=0.35, cx=float(tx), cy=-12.5, z0=5.4)
        for tx in (-13.5, -4.5, 4.5, 13.5)
    ])
    # Top twin angled blast-bot antennae & corner hex bolts
    ant_r = _beveled_bar_2d((12.0, 24.0), (19.0, 35.0), width=4.6, z_thick=5.8, bevel=0.8)
    ant_tip_r = make_domed_bead_mm(19.0, 35.0, 3.0, 3.0, z_base=0.0, z_foot=4.2, z_peak=7.0, n_ang=20, n_rad=7)
    bolts = union_all([_hex_bolt_boss(sx * 26.0, sy, 2.2, 4.5, 8.0) for sx in (-1.0, 1.0) for sy in (-16.0, 16.0)])

    m = clip_flat_back((body - (visor_cut + mouth_cut)) + mirror_x_union(eye_r + ant_r + ant_tip_r) + teeth + bolts, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-18.0, 0.0), (18.0, 0.0)])
    return _ground_manifold(m, center_xy=True)


def build_c010_h03_paint_can_hip_holster() -> mf.Manifold:
    """Curved Raze spray-paint / blast-canister hip-holster clip wrapped to r_horiz=54mm with 2 belt bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-50.0, -24.0], [-36.0, -32.0], [36.0, -32.0], [50.0, -24.0],
        [52.0, 14.0], [36.0, 30.0], [-36.0, 30.0], [-52.0, 14.0],
    ], dtype=np.float64)), max_edge=2.6)
    cradle = _beveled_poly(outer, z_thick=6.4, bevel=1.5, bot_bevel=0.45, name="raze_holst")
    # Heavy tactical lightening window + hazard blast chevron ribs + retaining flange lips!
    win_cut = _chamfered_box(38.0, 16.0, 2.8, bevel=0.6, cx=0.0, cy=0.0, z0=4.6)
    # Crisp symmetric hazard blast V-chevron ribs inside tactical window!
    rib_r = union_all([
        _beveled_bar_2d((0.0, float(ry) + 3.5), (17.0, float(ry) - 3.5), width=3.4, z_thick=6.8, bevel=0.55)
        for ry in (-4.5, 4.5)
    ])
    bumper_r = _chamfered_box(12.0, 48.0, 9.2, bevel=1.5, cx=36.0, cy=-1.0, z0=0.0)
    bolts = union_all([_hex_bolt_boss(sx * 36.0, sy, 2.3, 6.0, 9.8) for sx in (-1.0, 1.0) for sy in (-16.0, 14.0)])

    flat = clip_flat_back_mm((cradle - win_cut) + mirror_x_union(rib_r + bumper_r) + bolts)
    brs = [
        _make_clean_underside_bridge(-26.0, 0.0, tun_w=28.0, tun_h=3.4, length=10.5, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(26.0, 0.0, tun_w=28.0, tun_h=3.4, length=10.5, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=54.0, r_vert=None, bridges=None, max_edge_mm=2.0)


# ---------------------------------------------------------------------------
# C011 — Deadlock (Sentinel)
# ---------------------------------------------------------------------------
def build_c011_h01_stahltech_prosthetic_gauntlet() -> mf.Manifold:
    """Curved mechanical Ståhl-Tech prosthetic forearm gauntlet wrapped to r_horiz=43mm with 2 elastic bridges."""
    # Armored Nordic forearm carapace (122 mm wide arc x 136 mm long)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-48.0, -68.0], [48.0, -68.0], [60.0, -18.0], [56.0, 44.0],
        [36.0, 68.0], [-36.0, 68.0], [-56.0, 44.0], [-60.0, -18.0],
    ], dtype=np.float64)), max_edge=2.8)
    base = _beveled_poly(outer, z_thick=6.2, bevel=1.6, bot_bevel=0.45, name="dl_gauntlet_base")

    # Twin longitudinal hydraulic nanowire actuator pistons flanking central Ståhl-Tech hex core!
    rail_r = _chamfered_box(13.0, 114.0, 9.4, bevel=1.5, cx=28.0, cy=0.0, z0=0.8)
    # Recessed twin heat-sink cooling vent bays on outer forearm flanks
    vent_bay_r = _chamfered_box(14.0, 44.0, 2.8, bevel=0.5, cx=44.0, cy=6.0, z0=4.4)
    fins_r = union_all([
        _chamfered_box(12.0, 3.0, 2.4, bevel=0.35, cx=44.0, cy=float(fy), z0=4.2)
        for fy in np.linspace(-12.0, 24.0, 6)
    ])
    # Central raised Ståhl-Tech octagonal locking drum hub + 3 articulated wrist cuff plates!
    hub_o = _poly_hex(0.0, 10.0, 21.0, 21.0, rot_deg=30.0)
    hub = _beveled_poly(hub_o, z_thick=10.6, bevel=1.8, z_base=0.8, name="dl_hub")
    hub_core = make_domed_bead_mm(0.0, 10.0, 8.6, 8.6, z_base=6.0, z_foot=10.2, z_peak=13.0, n_ang=32, n_rad=9)
    wrist_plates = union_all([
        _chamfered_box(42.0, 13.0, 3.6, bevel=0.85, cx=0.0, cy=float(wy), z0=5.4)
        for wy in (-54.0, -37.0, -20.0)
    ])
    bolts = union_all([
        _hex_bolt_boss(sx * 28.0, sy, 2.4, 6.0, 10.2)
        for sx in (-1.0, 1.0) for sy in (-46.0, -14.0, 20.0, 48.0)
    ])

    flat = clip_flat_back_mm((base - mirror_x_union(vent_bay_r)) + mirror_x_union(rail_r + fins_r) + hub + hub_core + wrist_plates + bolts)
    brs = [
        _make_clean_underside_bridge(0.0, -40.0, tun_w=16.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(0.0, 38.0, tun_w=16.0, tun_h=3.2, length=11.0, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=43.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c011_h02_nanowire_collar_clasp() -> mf.Manifold:
    """Curved Deadlock nanowire shoulder collar clasp with circular spool drum & 2 harness bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-44.0, -18.0], [-28.0, -27.0], [28.0, -27.0], [44.0, -18.0],
        [44.0, 18.0], [28.0, 27.0], [-28.0, 27.0], [-44.0, 18.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=6.2, bevel=1.5, bot_bevel=0.40, name="dl_col_base")
    # Recessed circular nanowire spool reel housing
    ang = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    ro = np.column_stack([18.5 * np.cos(ang), 18.5 * np.sin(ang)])
    ri = np.column_stack([11.5 * np.cos(ang), 11.5 * np.sin(ang)])
    spool_ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=2.0, z_outer_lip=5.4, z_ridge=9.6, z_inner_lip=6.0, name="dl_spool")
    spool_hub = make_domed_bead_mm(0.0, 0.0, 7.2, 7.2, z_base=2.5, z_foot=6.2, z_peak=9.8, n_ang=28, n_rad=8)
    # Flanking diagonal cable-clamp blocks + hex bolts
    clamp_r = _chamfered_box(16.0, 32.0, 8.2, bevel=1.3, cx=29.0, cy=0.0, z0=0.0)
    bolts = union_all([_hex_bolt_boss(sx * 29.0, sy, 2.2, 5.0, 8.8) for sx in (-1.0, 1.0) for sy in (-9.5, 9.5)])
    flat = clip_flat_back_mm(base + spool_ring + spool_hub + mirror_x_union(clamp_r) + bolts)
    brs = [
        _make_clean_underside_bridge(-26.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(26.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=88.0, r_vert=136.0, bridges=None, max_edge_mm=2.2)


def build_c011_h03_nordic_chest_buckle() -> mf.Manifold:
    """Heavy industrial Deadlock Nordic tactical chest harness buckle with revolved Ståhl-Tech lock dial & C^2 cable arches."""
    W, H, Z = 92.0, 66.0, 9.8
    hw, hh = 0.5 * W, 0.5 * H
    pts = [
        (-hw + 12.0, -hh), (hw - 12.0, -hh), (hw, -hh + 14.0), (hw, hh - 14.0),
        (hw - 12.0, hh), (-hw + 12.0, hh), (-hw, hh - 14.0), (-hw, -hh + 14.0),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=Z)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - Z) < 0.05), length=1.8)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.55)
        except Exception:
            pass
    body = build123d_to_manifold(bp, name="dl_chest_bk")
    # Twin vertical 25mm beveled harness strap slots on left & right wings
    s_l = _beveled_slot_cutter(6.0, 27.0, 0.0, Z, flare=0.95, cx=-34.0, cy=0.0)
    s_r = _beveled_slot_cutter(6.0, 27.0, 0.0, Z, flare=0.95, cx=34.0, cy=0.0)
    # Recessed circular lock bay + revolved multi-step Ståhl-Tech rotary lock bezel + domed polar core!
    bay_cyl = mf.Manifold.cylinder(3.4, 21.0, 22.4, circular_segments=48).translate([0.0, 0.0, Z - 2.4])
    ring_prof = np.array([
        [11.0, Z - 2.8], [19.8, Z - 2.8], [20.2, Z + 0.6], [18.4, Z + 2.6],
        [13.8, Z + 2.6], [11.8, Z + 0.4],
    ], dtype=np.float64)
    lock_ring = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(ring_prof)]), circular_segments=56)
    core_dome = make_domed_bead_mm(0.0, 0.0, 10.6, 10.6, z_base=Z - 2.8, z_foot=Z - 0.2, z_peak=Z + 3.4, n_ang=44, n_rad=12)
    tri_pts = _ensure_ccw(np.array([[-7.5, -5.5], [7.5, -5.5], [0.0, 8.2]], dtype=np.float64))
    latch = _beveled_poly(tri_pts, z_thick=2.2, bevel=0.6, z_base=Z + 1.8, center_peak_add=0.6, name="dl_latch")
    # Twin sculpted C^2 CubicSpline Nordic cable-guard arches framing the rotary lock dial!
    arch_L = [(20.0, -24.0), (26.0, -10.0), (26.0, 10.0), (20.0, 24.0)]
    arch_R = [(15.5, -22.0), (20.5, -9.0), (20.5, 9.0), (15.5, 22.0)]
    arch_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        arch_L, arch_R, prof_baroque_keel(z_foot=Z - 1.2, z_peak_fn=Z + 2.2, sharpness=0.66),
        n_s=44, n_u=18, z_base=Z - 3.0, name="dl_arch",
    ))
    rivs = union_all([
        make_domed_bead_mm(16.2 * math.cos(math.radians(a)), 16.2 * math.sin(math.radians(a)), 1.9, 1.9, z_base=Z - 1.0, z_foot=Z + 1.8, z_peak=Z + 3.2, n_ang=18, n_rad=6)
        for a in range(30, 360, 60)
    ])
    bolts = union_all([_hex_bolt_boss(sx * 24.0, sy, 2.4, Z - 2.5, Z + 0.8) for sx in (-1.0, 1.0) for sy in (-23.0, 23.0)])
    m = clip_flat_back((body - (s_l + s_r + bay_cyl)) + lock_ring + core_dome + latch + mirror_x_union(arch_r) + rivs + bolts, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c011_p03_boot_strap_clamp() -> mf.Manifold:
    """Polar boot-strap clamp plaque with twin grip bars & hidden rear stitch tunnel + magnet pocket."""
    base = _chamfered_box(38.0, 24.0, 5.4, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    bars = union_all([_chamfered_box(30.0, 3.4, 2.0, bevel=0.4, cx=0.0, cy=sy, z0=4.6) for sy in (-5.0, 5.0)])
    bolts = mirror_x_union(_hex_bolt_boss(13.5, 0.0, 2.1, 3.0, 6.2))
    m = clip_flat_back(base + bars + bolts, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=-10.0, cy=0.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.8, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=10.0, cy=0.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.35, pocket_len=1.8, axis="y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C012 — Fade (Initiator)
# ---------------------------------------------------------------------------
def build_c012_h01_crescent_eye_brooch() -> mf.Manifold:
    """Curved Fade crescent-eye Turkish filigree chest brooch with C^2 horns, Nazar eye & 2 bridges."""
    # Sweeping Anatolian crescent moon cradling Fade's all-seeing Nightmare Eye!
    ang = np.linspace(math.radians(-124.0), math.radians(124.0), 15)
    r_mid = 34.0
    L_c, R_c = [], []
    for a in ang:
        s = abs(a) / math.radians(124.0)
        hw = 7.8 * (1.0 - 0.80 * (s ** 1.4)) + 1.1
        th = -0.5 * math.pi + a
        ca, sa = math.cos(th), math.sin(th)
        L_c.append([(r_mid - hw) * ca, (r_mid - hw) * sa])
        R_c.append([(r_mid + hw) * ca, (r_mid + hw) * sa])
    crescent = clip_flat_back_mm(build_sculpted_ribbon_mm(
        L_c, R_c, prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 5.4 + 3.4 * math.sin(s * math.pi), sharpness=0.72),
        n_s=72, n_u=24, z_base=-0.8, min_tip_w_mm=1.4, name="fade_crescent",
    ))
    # Almond-shaped Turkish Nazar / Nightmare Eye frame nested inside crescent!
    t_e = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
    ex_o = 23.0 * np.cos(t_e)
    ey_o = 13.5 * np.sin(t_e) * (0.78 + 0.22 * np.abs(np.sin(t_e)))
    eye_o = _ensure_ccw(np.column_stack([ex_o, ey_o + 4.0]))
    eye_i = _offset_polygon_inward(eye_o, 4.6)
    eye_m = 0.5 * (eye_o + eye_i)
    eye_frame = make_beveled_frame_ring(eye_o, eye_m, eye_i, z_base=0.0, z_outer_lip=2.6, z_ridge=8.2, z_inner_lip=4.2, name="fade_eye_fr")
    eye_back = _beveled_poly(_offset_polygon_inward(eye_o, 1.5), z_thick=4.6, bevel=0.8, z_base=0.0, name="fade_eye_bk")
    iris = make_domed_bead_mm(0.0, 4.0, 9.2, 9.2, z_base=2.4, z_foot=5.0, z_peak=8.6, n_ang=32, n_rad=10)
    pupil = make_faceted_diamond_gem_mm(0.0, 4.0, 3.0, 7.6, z_base=4.5, z_girdle=7.8, z_apex=10.8)
    # Filigree connector struts tying eye solidly to crescent belly & horns + hanging filigree star!
    ties = union_all([
        _beveled_bar_2d((0.0, -34.0), (0.0, -6.0), width=5.6, z_thick=5.8, bevel=0.8),
        mirror_x_union(_beveled_bar_2d((19.0, 4.0), (33.5, 2.0), width=4.8, z_thick=5.4, bevel=0.75)),
        mirror_x_union(_beveled_bar_2d((14.0, -4.0), (26.0, -21.0), width=4.2, z_thick=5.0, bevel=0.70)),
    ])
    star = make_orthogonal_4pt_star_mm(0.0, -34.0, 8.5, 9.5, 13.5, 3.0, 3.0, z_base=0.0, z_skirt=2.4, z_valley=5.6, z_apex=8.8)
    beads = mirror_x_union(union_all([
        make_domed_bead_mm(26.0, -22.0, 2.8, 2.8, z_base=0.0, z_foot=4.2, z_peak=7.6, n_ang=20, n_rad=7),
        make_domed_bead_mm(34.0, 2.0, 2.8, 2.8, z_base=0.0, z_foot=4.2, z_peak=7.4, n_ang=20, n_rad=7),
    ]))

    flat = clip_flat_back_mm(union_all([crescent, eye_back, eye_frame, iris, pupil, ties, star, beads]))
    brs = [
        _make_clean_underside_bridge(-20.0, -14.0, tun_w=12.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.5),
        _make_clean_underside_bridge(20.0, -14.0, tun_w=12.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=145.0, r_vert=200.0, bridges=None, max_edge_mm=2.0)


def build_c012_h02_haunt_eye_medallion() -> mf.Manifold:
    """Sculpted Fade Haunt-Eye geometric belt medallion with C^2 nightmare eyelids, radial flares & brooch/magnet back."""
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    oct_o = _ensure_ccw(np.column_stack([36.0 * np.cos(ang8), 30.0 * np.sin(ang8)]))
    plaque = _beveled_poly(oct_o, z_thick=6.4, bevel=1.8, bot_bevel=0.45, name="fade_haunt_base")
    bay = _beveled_poly(_offset_polygon_inward(oct_o, 6.2), z_thick=2.4, bevel=0.6, z_base=4.6, bot_bevel=0.0, name="fade_haunt_bay")
    # 8 jagged radial nightmare flare spikes bursting outward from the medallion rim!
    flares = [
        _faceted_radial_spike(25.0, 41.0 if (k % 2 == 0) else 36.0, k * 45.0, base_half_w=5.2, z_thick=6.0, z_peak=8.2, z_base=0.0)
        for k in range(8)
    ]
    # Sculpted C^2 CubicSpline upper & lower Haunt watcher eyelids arching dramatically around the iris!
    lid_L = [(-24.0, 0.0), (-12.0, 13.0), (0.0, 16.5), (12.0, 13.0), (24.0, 0.0)]
    lid_R = [(-19.0, 0.0), (-9.5, 8.8), (0.0, 11.2), (9.5, 8.8), (19.0, 0.0)]
    lid_up = clip_flat_back_mm(build_sculpted_ribbon_mm(
        lid_L, lid_R, prof_baroque_keel(z_foot=4.4, z_peak_fn=lambda s: 9.8 - 1.8 * abs(2.0 * s - 1.0), sharpness=0.70),
        n_s=52, n_u=20, z_base=1.8, name="fade_haunt_lid",
    ))
    lid_lo = lid_up.mirror([0.0, 1.0, 0.0])
    # Raised central Haunt watcher eye with high-res domed iris, faceted pupil & 8 rim pearl studs!
    iris = make_domed_bead_mm(0.0, 0.0, 9.6, 9.6, z_base=3.0, z_foot=5.8, z_peak=10.6, n_ang=44, n_rad=12)
    pupil = make_faceted_diamond_gem_mm(0.0, 0.0, 3.0, 7.6, z_base=5.5, z_girdle=9.2, z_apex=12.4)
    pearls = union_all([
        make_domed_bead_mm(30.0 * math.cos(a), 24.8 * math.sin(a), 2.3, 2.3, z_base=3.0, z_foot=6.0, z_peak=8.4, n_ang=20, n_rad=7)
        for a in ang8
    ])

    m = clip_flat_back((plaque - bay) + union_all(flares) + lid_up + lid_lo + iris + pupil + pearls, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=34.0, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-20.0, 0.0), (20.0, 0.0)])
    return _ground_manifold(m, center_xy=True)


def build_c012_h03_forearm_harness_cuff() -> mf.Manifold:
    """Curved Fade forearm harness cuff with diagonal brass strap ribs, crescent-eye stud & 2 elastic bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-54.0, -24.0], [-36.0, -29.0], [36.0, -29.0], [54.0, -24.0],
        [54.0, 24.0], [36.0, 29.0], [-36.0, 29.0], [-54.0, 24.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.4, bot_bevel=0.35, name="fade_cuff_base")
    # Twin diagonal crisscrossing harness strap bands + central crescent-eye boss
    strap_r = _beveled_bar_2d((-42.0, -20.0), (42.0, 20.0), width=8.5, z_thick=7.6, bevel=1.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 11.5, 10.5, 8.2, 6.2, 4.8, z_base=2.0, z_skirt=5.2, z_ridge=9.6, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 4.6, z_base=4.5, z_girdle=7.8, z_apex=10.8)
    studs = union_all([make_domed_bead_mm(sx * 38.0, sy, 2.6, 2.6, z_base=2.0, z_foot=5.2, z_peak=7.4, n_ang=20, n_rad=7) for sx in (-1.0, 1.0) for sy in (-16.0, 16.0)])

    flat = clip_flat_back_mm(base + mirror_x_union(strap_r) + bez + gem + studs)
    brs = [
        _make_clean_underside_bridge(-36.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(36.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=38.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c012_p01_crescent_knuckle_ring() -> mf.Manifold:
    """Wearable adult faceted crescent knuckle ring (Ø20.0mm inner bore, flat Z=0 print)."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    ro = np.column_stack([13.2 * np.cos(ang), 13.2 * np.sin(ang)])
    ri = np.column_stack([10.0 * np.cos(ang), 10.0 * np.sin(ang)])
    band = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.2, z_ridge=6.4, z_inner_lip=2.2, name="fade_ring")
    # Faceted crescent & diamond signet crown crowning the top (+Y) of the ring
    crest = make_faceted_diamond_gem_mm(0.0, 13.2, 5.2, 4.6, z_base=0.0, z_girdle=5.2, z_apex=7.6)
    flank_r = _beveled_bar_2d((3.0, 12.2), (9.5, 9.8), width=3.2, z_thick=5.6, bevel=0.6)
    return _ground_manifold(clip_flat_back(band + crest + mirror_x_union(flank_r), z_min=0.0), center_xy=True)


def build_c012_p02_chain_anchor_clip() -> mf.Manifold:
    """Fade jacket chain & tassel teardrop-eye anchor plaque with bottom jump-ring eyelet & hidden rear mount."""
    outer = _ensure_ccw(np.array([
        [0.0, 20.0], [-14.0, 6.0], [-10.0, -14.0], [0.0, -20.0], [10.0, -14.0], [14.0, 6.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=5.4, bevel=1.2, bot_bevel=0.35, name="fade_anchor")
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 5.6, 8.2, z_base=2.2, z_girdle=5.4, z_apex=7.8)
    eye = make_jump_ring_eyelet(0.0, -22.5, outer_r=5.8, hole_r=2.8, z_base=0.0, z_top=4.6, bevel=0.75, n_seg=32)
    m = clip_flat_back(body + gem + eye, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=2.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=2.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.0, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C013 — Iso & Reyna (Duelists)
# ---------------------------------------------------------------------------
def build_c013_h01_iso_hourglass_buckle() -> mf.Manifold:
    """Iso's angular Double-Tap hourglass chest-shield buckle with sculpted C^2 energy arcs, revolved core & brooch/magnet back."""
    # Bold angular hexagonal-hourglass tactical shield (86 x 78 mm)
    outer = _ensure_ccw(np.array([
        [-38.0, 39.0], [38.0, 39.0], [43.0, 24.0], [26.0, 0.0],
        [43.0, -24.0], [38.0, -39.0], [-38.0, -39.0], [-43.0, -24.0],
        [-26.0, 0.0], [-43.0, 24.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.2, bevel=1.7, bot_bevel=0.45, name="iso_hg_body")
    # Upper & lower recessed triangular hourglass energy prism bays!
    up_bay = _beveled_poly(np.array([[-26.0, 30.0], [26.0, 30.0], [0.0, 6.0]], dtype=np.float64), z_thick=3.0, bevel=0.6, z_base=5.0, bot_bevel=0.0, name="iso_up_bay")
    lo_bay = up_bay.mirror([0.0, 1.0, 0.0])
    # Raised faceted violet energy crystals nested cleanly inside upper & lower bays
    up_gem = _beveled_poly(np.array([[-17.0, 25.0], [17.0, 25.0], [0.0, 11.0]], dtype=np.float64), z_thick=4.2, bevel=1.2, z_base=4.2, center_peak_add=1.2, name="iso_up_gem")
    lo_gem = up_gem.mirror([0.0, 1.0, 0.0])
    # Sculpted C^2 CubicSpline Double-Tap energy-shield cheek arcs framing the pinched hourglass waist!
    arc_L = [(36.0, -30.0), (24.0, -10.0), (21.5, 0.0), (24.0, 10.0), (36.0, 30.0)]
    arc_R = [(30.0, -28.0), (18.5, -9.0), (16.0, 0.0), (18.5, 9.0), (30.0, 28.0)]
    arc_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        arc_L, arc_R, prof_baroque_keel(z_foot=5.4, z_peak_fn=9.8, sharpness=0.70),
        n_s=48, n_u=20, z_base=2.0, name="iso_arc",
    ))
    # Central revolved Double-Tap nexus ring + domed violet pearl node + 4 corner hex bolts
    ring_prof = np.array([[6.8, 3.5], [12.4, 3.5], [12.8, 7.6], [10.6, 9.6], [8.2, 9.6], [6.8, 7.2]], dtype=np.float64)
    nexus_ring = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(ring_prof)]), circular_segments=48)
    nexus_dome = make_domed_bead_mm(0.0, 0.0, 6.4, 6.4, z_base=4.5, z_foot=7.4, z_peak=11.4, n_ang=36, n_rad=10)
    bolts = union_all([_hex_bolt_boss(sx * 33.0, sy * 29.0, 2.4, 4.0, 8.0) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    m = clip_flat_back((body - (up_bay + lo_bay)) + up_gem + lo_gem + mirror_x_union(arc_r) + nexus_ring + nexus_dome + bolts, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=34.0, magnets_xy=[(0.0, 20.0, 8.2), (0.0, -20.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c013_h02_reyna_soul_harvest_pendant() -> mf.Manifold:
    """Reyna's faceted Soul-Harvest diamond earring & hairpin with pierced kite frame, C^2 prongs & domed pearls."""
    # Elongated Gothic kite-diamond filigree outer frame (38 x 74 mm + top bail)
    kite_o = _ensure_ccw(np.array([
        [0.0, 37.0], [-19.0, 6.0], [0.0, -37.0], [19.0, 6.0],
    ], dtype=np.float64))
    kite_i = _offset_polygon_inward(kite_o, 4.8)
    kite_m = 0.5 * (kite_o + kite_i)
    frame = make_beveled_frame_ring(kite_o, kite_m, kite_i, z_base=0.0, z_outer_lip=2.2, z_ridge=6.8, z_inner_lip=2.6, name="reyna_kite")
    # Sweeping C^2 side soul-flame tendrils flanking upper & lower diamond cheeks!
    w_L = [(14.0, 18.0), (23.0, 6.0), (17.0, -10.0), (7.0, -24.0)]
    w_R = [(9.5, 13.0), (16.5, 4.0), (11.5, -8.5), (4.5, -19.0)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w_L, w_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=7.0, sharpness=0.68),
        n_s=52, n_u=20, z_base=-0.6, name="reyna_wing",
    ))
    # Towering faceted Soul-Harvest purple crystal nested inside pierced kite frame + cardinal cross-bars!
    web = union_all([
        _beveled_bar_2d((-16.0, 6.0), (16.0, 6.0), width=4.4, z_thick=4.6, bevel=0.7),
        _beveled_bar_2d((0.0, -33.0), (0.0, 33.0), width=4.6, z_thick=4.6, bevel=0.7),
    ])
    core_bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 11.5, 19.0, 8.2, 13.8, 4.8, 8.2, z_base=0.0, z_skirt=2.4, z_ridge=7.8, z_groove=5.0)
    core_gem = make_faceted_diamond_gem_mm(0.0, 4.0, 4.8, 8.4, z_base=2.6, z_girdle=5.8, z_apex=9.8)
    pearls = union_all([
        make_domed_bead_mm(0.0, 32.0, 3.0, 3.0, z_base=0.0, z_foot=4.2, z_peak=7.8, n_ang=24, n_rad=8),
        make_domed_bead_mm(0.0, -31.0, 3.2, 3.2, z_base=0.0, z_foot=4.2, z_peak=8.0, n_ang=24, n_rad=8),
        mirror_x_union(make_domed_bead_mm(16.8, 6.0, 2.8, 2.8, z_base=0.0, z_foot=4.4, z_peak=7.8, n_ang=24, n_rad=8)),
    ])
    bail = make_jump_ring_eyelet(0.0, 40.5, outer_r=5.4, hole_r=2.5, z_base=0.0, z_top=4.6, bevel=0.75, n_seg=36)

    m = clip_flat_back(union_all([frame, mirror_x_union(wing_r), web, core_bez, core_gem, pearls, bail]), z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=4.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=4.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c013_h03_techwear_collar_yoke() -> mf.Manifold:
    """Curved Iso/Reyna techwear collar & sleeve armor clip yoke with violet diamond core & 2 clip bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-44.0, -14.0], [-22.0, -24.0], [22.0, -24.0], [44.0, -14.0],
        [40.0, 18.0], [18.0, 24.0], [-18.0, 24.0], [-40.0, 18.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.5, bot_bevel=0.40, name="isor_yoke")
    wing_r = _beveled_poly(
        np.array([[14.0, 16.0], [36.0, 12.0], [38.0, -10.0], [16.0, -16.0]], dtype=np.float64),
        z_thick=8.0, bevel=1.3, z_base=0.0, name="isor_wing",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.5, 16.5, 8.2, 11.8, 4.6, 6.8, z_base=1.0, z_skirt=3.6, z_ridge=9.0, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.5, 6.6, z_base=3.5, z_girdle=7.0, z_apex=10.4)
    bolts = union_all([_hex_bolt_boss(sx * 28.0, sy, 2.1, 4.5, 8.6) for sx in (-1.0, 1.0) for sy in (-8.0, 8.0)])
    flat = clip_flat_back_mm(base + mirror_x_union(wing_r) + bez + gem + bolts)
    brs = [
        _make_clean_underside_bridge(-26.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.6, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(26.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.6, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=78.0, r_vert=145.0, bridges=None, max_edge_mm=2.2)


def build_c013_p02_duelist_wrist_cuff() -> mf.Manifold:
    """Curved faceted techwear duelist wrist cuff plate wrapped to r_horiz=37mm with 2 elastic bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, -13.0], [-24.0, -17.0], [24.0, -17.0], [42.0, -13.0],
        [42.0, 13.0], [24.0, 17.0], [-24.0, 17.0], [-42.0, 13.0],
    ], dtype=np.float64)), max_edge=2.4)
    base = _beveled_poly(outer, z_thick=5.2, bevel=1.3, bot_bevel=0.35, name="isor_cuff")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.5, 6.2, z_base=2.2, z_girdle=5.2, z_apex=8.2)
    ribs = mirror_x_union(_chamfered_box(16.0, 3.4, 2.2, bevel=0.45, cx=24.0, cy=0.0, z0=4.4))
    flat = clip_flat_back_mm(base + gem + ribs)
    brs = [
        _make_clean_underside_bridge(-28.0, 0.0, tun_w=14.0, tun_h=2.8, length=9.5, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(28.0, 0.0, tun_w=14.0, tun_h=2.8, length=9.5, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=37.0, r_vert=None, bridges=None, max_edge_mm=2.0)


# ---------------------------------------------------------------------------
# C014 — Skye & Cypher (Initiator & Sentinel)
# ---------------------------------------------------------------------------
def build_c014_h01_cypher_cyber_mask(with_rig: bool = True) -> mf.Manifold:
    """Cypher's mannequin-fitted glowing-slit Cyber-Mask (IPD=64mm, exact +2 genus lock!)."""
    # Sleek minimalist espionage full-face porcelain-white contour (154 mm wide x 154 mm tall)
    outer_L = np.array([
        [0.0, 77.0], [-30.0, 74.0], [-58.0, 58.0], [-74.0, 32.0], [-77.0, 2.0],
        [-70.0, -30.0], [-52.0, -58.0], [-26.0, -74.0], [0.0, -77.0],
    ], dtype=np.float64)
    # Cypher's iconic sleek glowing horizontal visor slit apertures strictly centered at IPD=64mm (X = +32 mm, Y = +16 mm)!
    eye_R = np.array([
        [15.0, 21.5], [49.0, 23.0], [47.0, 10.5], [16.5, 11.5],
    ], dtype=np.float64)

    # Bespoke Cypher cyber-espionage reliefs: stepped brow visor hood, recessed telemetry nasal rib, chin breather vents, temple sensor pods!
    brow_hood = _beveled_poly(
        np.array([[-58.0, 28.0], [58.0, 28.0], [50.0, 44.0], [0.0, 48.0], [-50.0, 44.0]], dtype=np.float64),
        z_thick=8.2, bevel=1.8, z_base=1.0, name="cyph_brow_hood",
    )
    # Sleek vertical center bridge connecting upper visor brow down to angular respirator chin
    nose_bar = _beveled_poly(
        np.array([[-9.0, 32.0], [9.0, 32.0], [7.0, -26.0], [-7.0, -26.0]], dtype=np.float64),
        z_thick=8.8, bevel=1.6, z_base=1.0, name="cyph_nose_bar",
    )
    # Lower geometric espionage voice-modulator chin grille with 3 crisp horizontal breather slats!
    chin_box = _beveled_poly(
        np.array([[-32.0, -28.0], [32.0, -28.0], [22.0, -64.0], [-22.0, -64.0]], dtype=np.float64),
        z_thick=8.4, bevel=1.8, z_base=1.0, name="cyph_chin",
    )
    chin_vents = union_all([
        _chamfered_box(32.0 - 4.0 * i, 3.0, 3.2, bevel=0.45, cx=0.0, cy=-36.0 - 8.5 * i, z0=6.4)
        for i in range(3)
    ])
    # Cheek telemetry contour rails & temple sensor pods
    cheek_r = _beveled_poly(
        np.array([[36.0, -4.0], [64.0, -2.0], [58.0, -32.0], [32.0, -44.0]], dtype=np.float64),
        z_thick=7.4, bevel=1.5, z_base=1.0, name="cyph_cheek",
    )
    pod_r = make_domed_bead_mm(54.0, 32.0, 5.2, 5.2, z_base=2.5, z_foot=6.2, z_peak=9.2, n_ang=24, n_rad=8)
    reliefs = [brow_hood, nose_bar, (chin_box - chin_vents), mirror_x_union(cheek_r + pod_r)]

    # Explicit interior bridges safely below eye slits & inside cheek contour -> EXACT +2 genus lock!
    bridges = [
        (-54.0, -10.0, 10.4, 2.8, 9.6, "y"),
        (54.0, -10.0, 10.4, 2.8, 9.6, "y"),
    ]
    return build_mannequin_fitted_mask_shell(
        outer_half_pts_L=outer_L,
        eye_cutout_R=eye_R,
        brow_and_relief_parts=reliefs,
        shell_thick_mm=4.8,
        r_horiz=78.5,
        r_vert=128.0,
        bridges=bridges,
        with_rig=with_rig,
        max_edge_mm=2.2,
    )


def build_c014_h02_cypher_fedora_camera_crest() -> mf.Manifold:
    """Curved Cypher fedora hat-band Spycam camera-eye crest wrapped to r_horiz=86mm with 2 hat-band clip bridges."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-46.0, -14.0], [-28.0, -18.0], [28.0, -18.0], [46.0, -14.0],
        [46.0, 14.0], [28.0, 18.0], [-28.0, 18.0], [-46.0, 14.0],
    ], dtype=np.float64)), max_edge=2.4)
    band = _beveled_poly(outer, z_thick=5.4, bevel=1.3, bot_bevel=0.35, name="cyph_hat_band")
    # Raised stepped circular Spycam aperture lens barrel with concentric iris ring & domed optic!
    lens_prof = np.array([
        [0.0, 2.0], [16.5, 2.0], [16.5, 6.2], [17.8, 7.6], [17.8, 10.0],
        [15.6, 12.2], [11.5, 12.2], [10.2, 9.2], [0.0, 9.2],
    ], dtype=np.float64)
    barrel = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(lens_prof)]), circular_segments=48)
    optic = make_domed_bead_mm(0.0, 0.0, 9.6, 9.6, z_base=7.0, z_foot=9.2, z_peak=13.2, n_ang=36, n_rad=10)
    # Flanking telemetry indicator LEDs & horizontal brushed-metal speed ribs!
    rib_r = union_all([_chamfered_box(22.0, 2.6, 1.8, bevel=0.35, cx=29.0, cy=sy, z0=4.4) for sy in (-5.5, 5.5)])
    led_r = make_domed_bead_mm(25.0, 0.0, 3.0, 3.0, z_base=2.5, z_foot=5.4, z_peak=7.8, n_ang=20, n_rad=7)
    bolts = mirror_x_union(_hex_bolt_boss(39.0, 0.0, 2.1, 3.0, 6.2))

    flat = clip_flat_back_mm(band + barrel + optic + mirror_x_union(rib_r + led_r) + bolts)
    brs = [
        _make_clean_underside_bridge(-28.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(28.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=86.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def build_c014_h03_skye_hawk_trinket_clasp() -> mf.Manifold:
    """Skye's carved geometric Guiding Light soaring hawk-trinket chest clasp with upswept raptor wings & brooch/magnet back."""
    # Bold unified carved raptor wing-shoulder plate sweeping proudly UPWARD & OUTWARD (+X, +Y)!
    wing_plate_r = _beveled_poly(
        np.array([
            [5.0, 14.0], [20.0, 22.0], [45.0, 32.0], [48.0, 26.0],
            [40.0, 16.0], [44.0, 14.0], [34.0, 4.0], [37.0, 2.0],
            [26.0, -7.0], [10.0, -10.0],
        ], dtype=np.float64),
        z_thick=6.4, bevel=1.5, z_base=0.0, bot_bevel=0.35, center_peak_add=0.6, name="skye_wing_plate",
    )
    # 3 dramatic overlapping C^2 upswept primary pinion feather keels carved proudly on top of the wing plate!
    f1_L = [(8.0, 13.0), (24.0, 21.0), (44.0, 30.0)]
    f1_R = [(8.0, 6.0), (23.0, 13.5), (42.0, 23.0)]
    f1 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        f1_L, f1_R, prof_acanthus_blade(z_foot_L=3.6, z_foot_R=3.6, z_peak_fn=lambda s: 9.2 - 1.6 * s, ridge_u=0.38),
        n_s=48, n_u=18, z_base=1.0, name="skye_pinion1",
    ))
    f2_L = [(9.0, 5.5), (24.0, 11.5), (41.0, 15.0)]
    f2_R = [(9.0, -1.0), (22.0, 4.5), (37.0, 9.0)]
    f2 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        f2_L, f2_R, prof_baroque_keel(z_foot=3.4, z_peak_fn=8.2, sharpness=0.68),
        n_s=44, n_u=18, z_base=1.0, name="skye_pinion2",
    ))
    f3_L = [(8.0, -1.5), (20.0, 2.0), (34.0, 3.0)]
    f3_R = [(8.0, -7.5), (18.0, -4.5), (29.0, -3.5)]
    f3 = clip_flat_back_mm(build_sculpted_ribbon_mm(
        f3_L, f3_R, prof_baroque_keel(z_foot=3.2, z_peak_fn=7.4, sharpness=0.65),
        n_s=40, n_u=18, z_base=1.0, name="skye_pinion3",
    ))
    # Sculpted geometric soaring hawk body, proud crested raptor head (+Y), and fanned wedge tail (-Y)!
    body_pts = _ensure_ccw(np.array([
        [0.0, 32.0], [-7.5, 22.0], [-11.0, 12.0], [-13.5, -2.0],
        [-9.5, -16.0], [-17.5, -30.0], [0.0, -25.0], [17.5, -30.0],
        [9.5, -16.0], [13.5, -2.0], [11.0, 12.0], [7.5, 22.0],
    ], dtype=np.float64))
    torso = _beveled_poly(body_pts, z_thick=7.6, bevel=1.8, bot_bevel=0.40, center_peak_add=0.8, name="skye_hawk_body")
    # Carved tail feather flutes + emerald Guiding Light heart bezel & core gem!
    tail_rib = mirror_x_union(_beveled_bar_2d((0.0, -16.0), (13.0, -27.5), width=3.4, z_thick=8.2, bevel=0.65))
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 9.5, 14.0, 6.8, 10.2, 3.8, 5.8, z_base=2.0, z_skirt=5.2, z_ridge=10.0, z_groove=7.0)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 3.7, 5.6, z_base=4.2, z_girdle=7.8, z_apex=11.4)
    crown_stud = make_domed_bead_mm(0.0, 22.0, 3.2, 3.2, z_base=3.0, z_foot=6.8, z_peak=9.6, n_ang=22, n_rad=8)

    m = clip_flat_back(union_all([mirror_x_union(wing_plate_r + f1 + f2 + f3), torso, tail_rib, bez, gem, crown_stud]), z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=32.0, magnets_xy=[(0.0, 2.0, 8.2)], stitches_xy=[(-18.0, 8.0), (18.0, 8.0)])
    return _ground_manifold(m, center_xy=True)


def build_c014_p03_camera_tripwire_fob() -> mf.Manifold:
    """Cypher camera-tripwire tactical fob based on dog-tag chassis with raised Spycam optic dome."""
    tag = make_dog_tag_or_keychain_fob(w_mm=28.0, h_mm=48.0, style="dog_tag", z_thick=4.2)
    lens_ring = make_domed_bead_mm(0.0, -4.0, 7.6, 7.6, z_base=2.0, z_foot=4.0, z_peak=6.6, n_ang=28, n_rad=8)
    m = clip_flat_back(tag + lens_ring, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 4. COMPLETE 14-AGENT SPECIFICATION REGISTRY (C001 .. C014)
# ===========================================================================
def get_all_agent_specs() -> list[dict[str, Any]]:
    return [
        # --- C001 Jett ---
        {
            "code": "C001", "slug": "Jett", "name": "Jett (Duelist)",
            "palette": ["#5AC8E8", "#E6ECF4"],
            "plate_groups": [("main", "Wind-Cyan Hero & Kunai Hardware", "#5AC8E8", 1), ("accent", "Silver-White Trim & Holsters", "#E6ECF4", 2)],
            "notes": "Complete Jett cosplay hardware kit featuring x5 con-safe faceted Blade Storm Kunai (>= 2.6 mm blunt tip) with matching x5 webbing holster clips, curved asymmetric wind-crest belt buckle, C^2 wind-scroll hairpin, and click-in cropped-jacket collar tips.",
            "parts": [
                {"id": "H01", "slug": "Blade_Storm_Kunai_ConSafe", "qty": 5, "hero": True, "curved": False, "symmetric": True, "zone": "Hands / Hip Holsters", "mount": "Handheld / slides into P01 Kunai Holster Clip (no rear mount)", "plate_group": "main", "builder": build_c001_h01_blade_storm_kunai},
                {"id": "H02", "slug": "Wind_Crest_Belt_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Waist Belt Center", "mount": "2x underside 25mm webbing strap bridges", "plate_group": "main", "builder": build_c001_h02_wind_crest_belt_buckle},
                {"id": "H03", "slug": "Wind_Scroll_Hairpin_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Hair / Collar Clasp", "mount": "Curved underside MW_66 10.4mm hair-clip bridge + 2 eyelets", "plate_group": "accent", "builder": build_c001_h03_wind_scroll_hairpin},
                {"id": "P01", "slug": "Kunai_Webbing_Holster_Clip", "qty": 5, "curved": False, "symmetric": False, "zone": "Hip / Thigh Webbing", "mount": "Integrated 25mm beveled webbing belt slot clip", "plate_group": "accent", "builder": lambda: make_kunai_or_holster_clip("holster_clip", webbing_w_mm=25.0)},
                {"id": "P02", "slug": "Jacket_Collar_Pinch_Tip", "qty": 2, "curved": False, "symmetric": True, "zone": "Cropped Jacket Collar", "mount": "Hidden rear click-in collar clip slot + recessed stitch tunnel", "plate_group": "accent", "builder": lambda: _make_collar_pinch_tip(30.0, 42.0, 5.6, style="aero")},
                {"id": "P03", "slug": "Collar_Pinch_Spring_Clip", "qty": 2, "curved": False, "symmetric": False, "shared_utility": True, "infill_override": "100%", "zone": "Collar Backing Clip", "mount": "Click-in spring U-clip (prints flat on side, 100% infill)", "plate_group": "accent", "builder": build_click_in_collar_pinch_clip},
                {"id": "P04", "slug": "Vest_Cuff_Hex_Strap_Buckle", "qty": 4, "curved": False, "symmetric": True, "zone": "Vest / Cuff Straps", "mount": "Integrated dual 20mm beveled webbing strap slots (slip-on)", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(20.0, "hex_clasp", z_thick=7.6, part="frame_onepiece")},
            ],
            "flagged": [],
        },
        # --- C002 Sage ---
        {
            "code": "C002", "slug": "Sage", "name": "Sage (Sentinel)",
            "palette": ["#2FB896", "#E8EEF2"],
            "plate_groups": [("main", "Radianite Jade Hero Hardware", "#2FB896", 1), ("accent", "Ivory-Silver Trim & Clasps", "#E8EEF2", 2)],
            "notes": "Complete Sage cosplay hardware kit featuring her curved C^2 jade-scroll hair crown, waist-mounted Radianite tactical comms-phone housing, curved hexagonal jade sash clasp, x6 faceted belt healing-orb medallions, and Mandarin collar hex tips.",
            "parts": [
                {"id": "H01", "slug": "Jade_Scroll_Hair_Crown_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Crown / Hair Bun", "mount": "2x curved underside MW_66 10.4mm hair-clip bridges + 4 eyelets", "plate_group": "main", "builder": build_c002_h01_jade_scroll_hair_crown},
                {"id": "H02", "slug": "Radianite_Waist_Comms_Phone", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Waist Belt Holster", "mount": "2x flush rear Ø8.2mm magnet pockets + center recessed stitch tunnel", "plate_group": "accent", "builder": build_c002_h02_radianite_comms_phone},
                {"id": "H03", "slug": "Hex_Jade_Chest_Sash_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Chest / Waist Sash", "mount": "2x curved underside 16mm sash-ribbon bridges", "plate_group": "main", "builder": build_c002_h03_jade_sash_clasp},
                {"id": "P01", "slug": "Jade_Belt_Orb_Medallion", "qty": 6, "curved": False, "symmetric": True, "zone": "Waist Sash Belt", "mount": "Flush rear Ø8.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c002_p01_jade_belt_orb},
                {"id": "P02", "slug": "Mandarin_Collar_Jade_Tip", "qty": 2, "curved": False, "symmetric": True, "zone": "High Mandarin Collar", "mount": "Hidden rear click-in clip slot + recessed stitch tunnel", "plate_group": "accent", "builder": lambda: _make_collar_pinch_tip(28.0, 42.0, 5.6, style="hex_jade")},
                {"id": "P03", "slug": "Geometric_Sleeve_Tabard_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Sleeves / Tabard", "mount": "2x recessed rear flush stitch tunnels", "plate_group": "accent", "builder": build_c002_p03_sleeve_clasp},
            ],
            "flagged": [],
        },
        # --- C003 Viper ---
        {
            "code": "C003", "slug": "Viper", "name": "Viper (Controller)",
            "palette": ["#2AD86E", "#1E2226"],
            "plate_groups": [("main", "Obsidian Armor & Respirator", "#1E2226", 1), ("accent", "Toxin-Green Accent Hardware", "#2AD86E", 2)],
            "notes": "Complete Viper cosplay hardware kit featuring an adult mannequin-fitted Toxic Respirator Half-Mask with fluted twin canisters (H01a Rigged exact +2 genus & H01b Clean display shell), curved shoulder toxin-canister clasps, Viper-fang belt buckle, cobra harness buckles, and bodysuit conduit clips.",
            "parts": [
                {"id": "H01a", "slug": "Toxic_Respirator_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Lower Face / Chin", "mount": "2x pre-slotted 14mm underside elastic bridges (IPD=64mm mannequin fit)", "plate_group": "main", "builder": lambda: build_c003_h01_viper_respirator(with_rig=True)},
                {"id": "H01b", "slug": "Toxic_Respirator_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Lower Face (Clean Shell)", "mount": "Clean smooth underside (no bridges; display or custom foam rig)", "plate_group": "main", "builder": lambda: build_c003_h01_viper_respirator(with_rig=False)},
                {"id": "H02", "slug": "Shoulder_Toxin_Canister_Clasp_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulders L/R", "mount": "2x curved underside 16mm harness webbing bridges", "plate_group": "accent", "builder": build_c003_h02_shoulder_toxin_clasp},
                {"id": "H03", "slug": "Viper_Fang_Belt_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Waist Belt Center", "mount": "2x curved underside 28mm tactical belt bridges", "plate_group": "accent", "builder": build_c003_h03_viper_fang_belt_buckle},
                {"id": "P01", "slug": "Cobra_Harness_Webbing_Buckle", "qty": 2, "curved": False, "symmetric": True, "shared_utility": True, "zone": "Chest / Leg Harness", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "main", "builder": lambda: make_tactical_qr_buckle(25.0, "cobra", part="frame_onepiece")},
                {"id": "P02", "slug": "Suit_Conduit_Hose_Clip", "qty": 6, "curved": False, "symmetric": True, "zone": "Bodysuit Tubing Lines", "mount": "Flush rear Ø6.2mm magnet pocket + 2x recessed stitch tunnels", "plate_group": "accent", "builder": build_c003_p02_suit_conduit_clip},
                {"id": "P03", "slug": "Gauntlet_Venom_Stud_Plaque", "qty": 4, "curved": False, "symmetric": True, "zone": "Gloves / Gauntlets", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": lambda: _make_armor_stud_plaque(24.0, 28.0, 4.8, 7.6, shape="diamond")},
            ],
            "flagged": [],
        },
        # --- C004 Killjoy ---
        {
            "code": "C004", "slug": "Killjoy", "name": "Killjoy (Sentinel)",
            "palette": ["#F2C430", "#2A2E38"],
            "plate_groups": [("main", "Killjoy Yellow Hero Hardware", "#F2C430", 1), ("accent", "Graphite Tech Glasses & Buckles", "#2A2E38", 2)],
            "notes": "Complete Killjoy cosplay hardware kit featuring adult mannequin-curved round tech-frame glasses (IPD = 64 mm), curved Nano-Swarm wrist controller cuff, chamfered 'KJ' beanie hexagon emblem pin, puffer-jacket side-release buckles, Turret mini keychain badge, and tactile zip-pulls.",
            "parts": [
                {"id": "H01", "slug": "Round_Tech_Glasses_Curved_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Eyes / Face (IPD=64mm)", "mount": "2x curved underside 14mm temple elastic/arm bridges", "plate_group": "accent", "builder": build_c004_h01_round_tech_glasses},
                {"id": "H02", "slug": "NanoSwarm_Tech_Bracelet_Cuff_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Wrist / Forearm", "mount": "2x curved underside 16mm elastic wrist-strap bridges", "plate_group": "main", "builder": build_c004_h02_nanoswarm_bracelet_cuff},
                {"id": "H03", "slug": "Beanie_Hex_KJ_Emblem_Pin", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Beanie / Jacket Chest", "mount": "Flush rear 28mm brooch pin channel + Ø8.2mm magnet bay", "plate_group": "main", "builder": build_c004_h03_beanie_hex_emblem},
                {"id": "P01", "slug": "Jacket_Side_Release_Buckle", "qty": 4, "curved": False, "symmetric": True, "shared_utility": True, "zone": "Puffer Jacket Straps", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, "side_release", part="frame_onepiece")},
                {"id": "P02", "slug": "Turret_Mini_Keychain_Badge", "qty": 1, "curved": False, "symmetric": True, "zone": "Belt / Bag Keychain", "mount": "Top reinforced keyring eyelet + flush rear Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c004_p02_turret_mini_badge},
                {"id": "P03", "slug": "Tactical_Jacket_Zip_Pull", "qty": 4, "curved": False, "symmetric": True, "zone": "Jacket Zippers", "mount": "Top reinforced jump-ring eyelet (slip-on zipper pull)", "plate_group": "accent", "builder": lambda: make_dog_tag_or_keychain_fob(22.0, 40.0, style="zip_pull", z_thick=4.0)},
                {"id": "P04", "slug": "Thigh_Harness_Tech_Disc_Plate", "qty": 1, "curved": False, "symmetric": True, "zone": "Left Thigh Harness Strap", "mount": "Dual 24mm thigh-strap webbing slots + flush rear Ø8.2mm magnet pocket", "plate_group": "accent", "builder": build_c004_p04_thigh_harness_tech_disc},
                {"id": "P05", "slug": "Alarmbot_Shoulder_Gear_Shield", "qty": 1, "curved": False, "symmetric": True, "zone": "Jacket Sleeve / Shoulder", "mount": "Flush rear 28mm brooch pin channel + Ø8.2mm magnet bay", "plate_group": "main", "builder": build_c004_p05_alarmbot_shoulder_shield},
            ],
            "flagged": [],
        },
        # --- C005 Clove ---
        {
            "code": "C005", "slug": "Clove", "name": "Clove (Controller)",
            "palette": ["#E064B8", "#302848"],
            "plate_groups": [("main", "Moth-Pink Hero Jewelry", "#E064B8", 1), ("accent", "Highland Plum Buckles & Clips", "#302848", 2)],
            "notes": "Complete Clove cosplay hardware kit featuring layered Scottish-gothic C^2 openwork butterfly hairpins, faceted Immortality-Orb brooch & bezel, curved gothic collar O-ring clasp, jacket cobra buckles, diamond studs, and hip Meddle-Orb holder clips.",
            "parts": [
                {"id": "H01", "slug": "Gothic_Butterfly_Hairpin_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Hair Sides L/R", "mount": "Curved underside MW_66 10.4mm hair-clip bridge + 2 eyelets", "plate_group": "main", "builder": build_c005_h01_butterfly_hairpin},
                {"id": "H02", "slug": "Immortality_Orb_Brooch_Bezel", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Collar Center", "mount": "Flush rear 32mm brooch pin channel + Ø8.2mm magnet bay + 2 stitch tunnels", "plate_group": "main", "builder": build_c005_h02_immortality_orb_brooch},
                {"id": "H03", "slug": "Gothic_Collar_Ring_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Choker / Collar Front", "mount": "2x curved underside 12mm collar-strap bridges", "plate_group": "accent", "builder": build_c005_h03_collar_ring_clasp},
                {"id": "P01", "slug": "Jacket_Cobra_Belt_Buckle", "qty": 2, "curved": False, "symmetric": True, "shared_utility": True, "zone": "Waist / Jacket Belt", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, "cobra", part="frame_onepiece")},
                {"id": "P02", "slug": "Jacket_Diamond_Stud_Plaque", "qty": 6, "curved": False, "symmetric": True, "zone": "Cropped Jacket Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": lambda: _make_armor_stud_plaque(22.0, 26.0, 4.6, 7.8, shape="diamond")},
                {"id": "P03", "slug": "Hip_Orb_Holder_Belt_Clip", "qty": 2, "curved": False, "symmetric": True, "zone": "Hip Belt Loop", "mount": "Integrated 25mm beveled belt webbing slot clip", "plate_group": "accent", "builder": build_c005_p03_orb_holder_clip},
            ],
            "flagged": [],
        },
        # --- C006 Chamber ---
        {
            "code": "C006", "slug": "Chamber", "name": "Chamber (Sentinel)",
            "palette": ["#E2BA58", "#1E263B"],
            "plate_groups": [("main", "Tour-de-Force Champagne Gold", "#E2BA58", 1), ("accent", "Parisian Navy Card Case & Trim", "#1E263B", 2)],
            "notes": "Complete Chamber cosplay hardware kit featuring adult mannequin-curved hexagonal gold-rim glasses (IPD = 64 mm), Art-Deco Tour-de-Force tie-bar & lapel crest, curved chrono-tech luxury wrist watch cuff, engraved calling-card holder, hex cufflinks, and waistcoat chain clasps.",
            "parts": [
                {"id": "H01", "slug": "Hex_Gold_Glasses_Curved_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Eyes / Face (IPD=64mm)", "mount": "2x curved underside 14mm temple elastic/arm bridges", "plate_group": "main", "builder": build_c006_h01_hex_gold_glasses},
                {"id": "H02", "slug": "Tour_De_Force_TieBar_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Tie / Suit Lapel", "mount": "Flush rear 36mm brooch pin channel + 2x Ø8.2mm magnet pockets", "plate_group": "main", "builder": build_c006_h02_tour_de_force_tiebar},
                {"id": "H03", "slug": "Chrono_Tech_Watch_Cuff_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Left Wrist", "mount": "2x curved underside 16mm watch-strap bridges", "plate_group": "main", "builder": build_c006_h03_chrono_watch_cuff},
                {"id": "P01", "slug": "Rendezvous_Calling_Card_Holder", "qty": 1, "curved": False, "symmetric": True, "shared_utility": True, "zone": "Vest Pocket / Lanyard", "mount": "Top reinforced lanyard slot + CR80 card bay (no rear mount)", "plate_group": "accent", "builder": build_c006_p01_calling_card_holder},
                {"id": "P02", "slug": "ArtDeco_Hex_Gold_Cufflink", "qty": 2, "curved": False, "symmetric": True, "zone": "Shirt Cuffs L/R", "mount": "Flush rear recessed stitch-bar cufflink shank tunnel", "plate_group": "main", "builder": build_c006_p02_hex_cufflinks},
                {"id": "P03", "slug": "Waistcoat_Chain_Medallion_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Waistcoat Chain Anchor", "mount": "Dual jump-ring chain eyelets + flush rear Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c006_p03_waistcoat_chain_clasp},
                {"id": "P04", "slug": "Rendezvous_Anchor_Medallion", "qty": 2, "curved": False, "symmetric": True, "zone": "Belt / Prop Teleport Anchor", "mount": "Flush rear 32mm brooch pin channel + Ø8.2mm magnet bay", "plate_group": "main", "builder": build_c006_p04_rendezvous_anchor_medallion},
            ],
            "flagged": [],
        },
        # --- C007 Yoru ---
        {
            "code": "C007", "slug": "Yoru", "name": "Yoru (Duelist)",
            "palette": ["#3268E6", "#1C202E"],
            "plate_groups": [("main", "Rift-Cobalt Mask & Hero Hardware", "#3268E6", 1), ("accent", "Midnight Streetwear Studs & Clips", "#1C202E", 2)],
            "notes": "Complete Yoru cosplay hardware kit featuring an adult mannequin-fitted Oni-Tech Dimensional Drift Half-Mask (IPD=64 mm, H01a Rigged exact +2 genus & H01b Clean display shell), curved shoulder-spike plaques, con-safe closed folding-comb sheath prop, spiked collar studs, hip-chain carabiners, and belt keepers.",
            "parts": [
                {"id": "H01a", "slug": "Oni_Tech_Drift_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Face (IPD=64mm)", "mount": "2x pre-slotted 10.4mm underside elastic bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c007_h01_yoru_oni_mask(with_rig=True)},
                {"id": "H01b", "slug": "Oni_Tech_Drift_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Face (Clean Display Shell)", "mount": "Clean smooth underside (no bridges; display or custom foam)", "plate_group": "main", "builder": lambda: build_c007_h01_yoru_oni_mask(with_rig=False)},
                {"id": "H02", "slug": "Jacket_Shoulder_Spike_Plaque_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Jacket Shoulders L/R", "mount": "2x curved underside 14mm mounting strap bridges", "plate_group": "main", "builder": build_c007_h02_shoulder_spike_plaque},
                {"id": "H03", "slug": "Folding_Comb_Sheath_Prop", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Pocket / Belt Display", "mount": "2x flush rear Ø8.2mm magnet pockets + bottom latch ring", "plate_group": "accent", "builder": build_c007_h03_folding_comb_sheath},
                {"id": "P01", "slug": "Spiked_Collar_Pyramid_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Jacket Collar & Lapels", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": lambda: _make_armor_stud_plaque(22.0, 22.0, 4.6, 10.6, shape="oct")},
                {"id": "P02", "slug": "Hip_Chain_Tactical_Carabiner", "qty": 2, "curved": False, "symmetric": True, "zone": "Hip Belt Chain", "mount": "Integrated 22mm belt webbing slot + lower chain ring (slip-on)", "plate_group": "accent", "builder": build_c007_p02_hip_chain_carabiner},
                {"id": "P03", "slug": "Rift_Tech_Belt_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Waist Belt", "mount": "Dual 35mm beveled belt pass-through slots (slip-on)", "plate_group": "accent", "builder": build_c007_p03_belt_keeper},
            ],
            "flagged": [],
        },
        # --- C008 Omen ---
        {
            "code": "C008", "slug": "Omen", "name": "Omen (Controller)",
            "palette": ["#5C64B8", "#181B26"],
            "plate_groups": [("main", "Shadow-Charcoal Armor & Mask", "#181B26", 1), ("accent", "Phantom-Indigo Clasps & Trim", "#5C64B8", 2)],
            "notes": "Complete Omen cosplay hardware kit featuring an adult mannequin-fitted 3-Slit Shadow Hood Faceplate (IPD=64 mm, H01a Rigged exact +2 genus & H01b Clean shell), curved 3-tier Gothic shoulder pauldrons, curved segmented forearm bandage cuffs, triple-slit cloak clasps, heavy belt buckles, and gauntlet knuckle plates.",
            "parts": [
                {"id": "H01a", "slug": "Shadow_3Slit_Faceplate_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Face Inside Hood (IPD=64mm)", "mount": "2x pre-slotted 10.4mm underside elastic bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c008_h01_omen_shadow_faceplate(with_rig=True)},
                {"id": "H01b", "slug": "Shadow_3Slit_Faceplate_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Face (Clean Display Shell)", "mount": "Clean smooth underside (no bridges; display or hood mount)", "plate_group": "main", "builder": lambda: build_c008_h01_omen_shadow_faceplate(with_rig=False)},
                {"id": "H02", "slug": "Gothic_Shoulder_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulders L/R", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "main", "builder": build_c008_h02_gothic_shoulder_pauldron},
                {"id": "H03", "slug": "Forearm_Bandage_Clasp_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms L/R", "mount": "2x curved underside 16mm elastic cuff bridges", "plate_group": "main", "builder": build_c008_h03_forearm_bandage_cuff},
                {"id": "P01", "slug": "Shadow_Cloak_Hood_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Hood / Cloak Collar", "mount": "Flush rear 26mm brooch pin channel + Ø8.2mm magnet pocket", "plate_group": "accent", "builder": build_c008_p01_shadow_cloak_clasp},
                {"id": "P02", "slug": "Phantom_Tactical_Belt_Buckle", "qty": 2, "curved": False, "symmetric": True, "shared_utility": True, "zone": "Waist / Chest Belt", "mount": "Integrated dual 32mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(32.0, "cobra", part="frame_onepiece")},
                {"id": "P03", "slug": "Armored_Gauntlet_Knuckle_Plate", "qty": 4, "curved": False, "symmetric": True, "zone": "Glove Knuckles L/R", "mount": "2x recessed rear flush sew-in stitch tunnels", "plate_group": "accent", "builder": build_c008_p03_knuckle_plate},
            ],
            "flagged": [],
        },
        # --- C009 Neon ---
        {
            "code": "C009", "slug": "Neon", "name": "Neon (Duelist)",
            "palette": ["#28B8FF", "#FFE038"],
            "plate_groups": [("main", "High-Voltage Cyan Armor", "#28B8FF", 1), ("accent", "Lightning-Yellow Bolts & Clips", "#FFE038", 2)],
            "notes": "Complete Neon cosplay hardware kit featuring her curved lightning-bolt collar power-pack yoke, curved forearm electric-conduit fin plates, angled sneaker heel-wing clip pair, lightning chest plaques, sprint-harness buckle, and electric-bolt hairpins.",
            "parts": [
                {"id": "H01", "slug": "Lightning_Collar_Power_Yoke_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Collar / Upper Chest", "mount": "2x curved underside 14mm harness strap bridges", "plate_group": "main", "builder": build_c009_h01_collar_power_yoke},
                {"id": "H02", "slug": "Forearm_Conduit_Fin_Plate_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms L/R", "mount": "2x curved underside 16mm elastic sleeve bridges", "plate_group": "main", "builder": build_c009_h02_forearm_conduit_fins},
                {"id": "H03", "slug": "Sneaker_Heel_Wing_Clip_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Sneaker Heels L/R", "mount": "Curved underside 14mm sneaker heel-collar clip bridge", "plate_group": "accent", "builder": build_c009_h03_sneaker_heel_wing},
                {"id": "P01", "slug": "Lightning_Bolt_Chest_Plaque", "qty": 4, "curved": False, "symmetric": False, "zone": "Chest / Harness Trim", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c009_p01_lightning_chest_clip},
                {"id": "P02", "slug": "Sprint_Harness_Belt_Buckle", "qty": 1, "curved": False, "symmetric": True, "shared_utility": True, "zone": "Waist Utility Belt", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "main", "builder": lambda: make_tactical_qr_buckle(25.0, "side_release", part="frame_onepiece")},
                {"id": "P03", "slug": "Electric_Bolt_Hairpin_Bar", "qty": 4, "curved": False, "symmetric": False, "zone": "Twin Hair Buns", "mount": "Flush rear recessed bobby-pin / stitch hair-clip tunnel", "plate_group": "accent", "builder": build_c009_p03_lightning_hairpin},
                {"id": "P04", "slug": "Hip_Surge_Pack_Battery_Plaque", "qty": 2, "curved": False, "symmetric": True, "zone": "Hip Utility Harness L/R", "mount": "Flush rear 34mm brooch pin channel + 2x Ø8.2mm magnet pockets", "plate_group": "main", "builder": build_c009_p04_hip_surge_pack_plaque},
            ],
            "flagged": [],
        },
        # --- C010 Raze ---
        {
            "code": "C010", "slug": "Raze", "name": "Raze (Duelist)",
            "palette": ["#FF8A24", "#2B3E36"],
            "plate_groups": [("main", "Blast-Tangerine Headphones & Hero", "#FF8A24", 1), ("accent", "Tactical-Olive Buckles & Fobs", "#2B3E36", 2)],
            "notes": "Complete Raze cosplay hardware kit featuring hollowed ergonomic tactical headphone earcups (with integrated 15mm headband channel), sculpted Boom-Bot mini chest/belt badge, curved paint-can hip-holster clips, heavy cargo cobra buckles, grenade-pin pull fobs, and collar utility clips.",
            "parts": [
                {"id": "H01", "slug": "Tactical_Headphone_Earcup", "qty": 2, "hero": True, "curved": False, "symmetric": False, "zone": "Headphones L/R", "mount": "Top integrated 15x4.2mm headband channel + hollow ear cavity", "plate_group": "main", "builder": build_c010_h01_raze_headphone_cup},
                {"id": "H02", "slug": "BoomBot_Mini_Chest_Badge", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Belt Center", "mount": "Flush rear 32mm brooch pin channel + Ø8.2mm magnet bay + 2 stitch tunnels", "plate_group": "main", "builder": build_c010_h02_boombot_badge},
                {"id": "H03", "slug": "Paint_Can_Hip_Holster_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Hip Belt Holsters L/R", "mount": "2x curved underside 28mm belt strap bridges", "plate_group": "accent", "builder": build_c010_h03_paint_can_hip_holster},
                {"id": "P01", "slug": "Cargo_Belt_Cobra_Buckle", "qty": 2, "curved": False, "symmetric": True, "shared_utility": True, "zone": "Utility Cargo Belt", "mount": "Integrated dual 32mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(32.0, "cobra", part="frame_onepiece")},
                {"id": "P02", "slug": "Blast_Pack_Grenade_Pin_Fob", "qty": 4, "curved": False, "symmetric": True, "zone": "Zippers / Pouches", "mount": "Integrated bevel pull-ring fob (slip-on)", "plate_group": "main", "builder": lambda: make_dog_tag_or_keychain_fob(30.0, 52.0, style="grenade_pin", z_thick=4.6)},
                {"id": "P03", "slug": "Hazard_Collar_Utility_Clip", "qty": 2, "curved": False, "symmetric": True, "zone": "Collar / Strap Tabs", "mount": "Hidden rear click-in clip slot + recessed stitch tunnel", "plate_group": "accent", "builder": lambda: _make_collar_pinch_tip(30.0, 40.0, 5.6, style="hazard")},
            ],
            "flagged": [],
        },
        # --- C011 Deadlock ---
        {
            "code": "C011", "slug": "Deadlock", "name": "Deadlock (Sentinel)",
            "palette": ["#8CA2B8", "#2B323C"],
            "plate_groups": [("main", "Nordic Steel Prosthetic & Hero", "#8CA2B8", 1), ("accent", "Polar Slate Harness Hardware", "#2B323C", 2)],
            "notes": "Complete Deadlock cosplay hardware kit featuring her curved mechanical Ståhl-Tech prosthetic forearm gauntlet, curved nanowire shoulder collar clasps, heavy Nordic tactical chest harness buckle, Ståhl-Tech hex faction badges, webbing hex clasps, and polar boot-strap clamps.",
            "parts": [
                {"id": "H01", "slug": "StahlTech_Forearm_Gauntlet_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left Forearm Prosthetic", "mount": "2x curved underside 16mm elastic arm-strap bridges", "plate_group": "main", "builder": build_c011_h01_stahltech_prosthetic_gauntlet},
                {"id": "H02", "slug": "Nanowire_Shoulder_Collar_Clasp_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulders L/R", "mount": "2x curved underside 16mm harness strap bridges", "plate_group": "main", "builder": build_c011_h02_nanowire_collar_clasp},
                {"id": "H03", "slug": "Nordic_Chest_Harness_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest Harness Center", "mount": "Integrated dual 25mm beveled harness strap slots (slip-on)", "plate_group": "accent", "builder": build_c011_h03_nordic_chest_buckle},
                {"id": "P01", "slug": "StahlTech_Hex_Faction_Badge", "qty": 2, "curved": False, "symmetric": False, "zone": "Jacket Shoulders / Chest", "mount": "Flush rear 28mm brooch pin channel + Ø8.2mm magnet bay", "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(48.0, 48.0, shape="hex", z_thick=5.8, emblem_style="bars", mount="brooch_magnet")},
                {"id": "P02", "slug": "Nordic_Webbing_Hex_Clasp", "qty": 4, "curved": False, "symmetric": True, "shared_utility": True, "zone": "Harness / Thigh Straps", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, "hex_clasp", part="frame_onepiece")},
                {"id": "P03", "slug": "Polar_Boot_Strap_Clamp", "qty": 4, "curved": False, "symmetric": True, "zone": "Winter Tactical Boots", "mount": "Flush rear Ø8.2mm magnet pocket + 2x recessed stitch tunnels", "plate_group": "accent", "builder": build_c011_p03_boot_strap_clamp},
            ],
            "flagged": [],
        },
        # --- C012 Fade ---
        {
            "code": "C012", "slug": "Fade", "name": "Fade (Initiator)",
            "palette": ["#A68C58", "#201C28"],
            "plate_groups": [("main", "Antiqued Brass Filigree Hero", "#A68C58", 1), ("accent", "Nightmare Obsidian Cuffs & Rings", "#201C28", 2)],
            "notes": "Complete Fade cosplay hardware kit featuring her curved Anatolian crescent-eye Turkish filigree chest brooch, sculpted Haunt-Eye geometric belt medallion, curved forearm harness cuffs, wearable faceted crescent knuckle rings, jacket chain anchor clips, and Turkish star collar studs.",
            "parts": [
                {"id": "H01", "slug": "Crescent_Eye_Filigree_Brooch_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Chest / Coat Front", "mount": "2x curved underside 12mm strap/pin bridges", "plate_group": "main", "builder": build_c012_h01_crescent_eye_brooch},
                {"id": "H02", "slug": "Haunt_Eye_Belt_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Belt Center", "mount": "Flush rear 34mm brooch pin channel + Ø8.2mm magnet bay + 2 stitch tunnels", "plate_group": "main", "builder": build_c012_h02_haunt_eye_medallion},
                {"id": "H03", "slug": "Forearm_Harness_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms L/R", "mount": "2x curved underside 16mm elastic strap bridges", "plate_group": "accent", "builder": build_c012_h03_forearm_harness_cuff},
                {"id": "P01", "slug": "Faceted_Crescent_Knuckle_Ring", "qty": 4, "curved": False, "symmetric": True, "zone": "Fingers (Ø20.0mm Adult)", "mount": "Wearable ring band (prints flat Z=0, no rear mount)", "plate_group": "main", "builder": build_c012_p01_crescent_knuckle_ring},
                {"id": "P02", "slug": "Jacket_Chain_Anchor_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Coat Chain Drapes", "mount": "Bottom chain eyelet + flush rear Ø6.2mm magnet & stitch tunnel", "plate_group": "main", "builder": build_c012_p02_chain_anchor_clip},
                {"id": "P03", "slug": "Bounty_Coat_Star_Collar_Stud", "qty": 4, "curved": False, "symmetric": True, "zone": "Coat Collar & Lapels", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": lambda: _make_armor_stud_plaque(24.0, 24.0, 4.6, 8.2, shape="star4")},
            ],
            "flagged": [],
        },
        # --- C013 Iso & Reyna ---
        {
            "code": "C013", "slug": "Iso_Reyna", "name": "Iso & Reyna (Duelists)",
            "palette": ["#9A56F0", "#221E32"],
            "plate_groups": [("main", "Radianite-Violet Hero Crystals", "#9A56F0", 1), ("accent", "Tech-Obsidian Buckles & Cuffs", "#221E32", 2)],
            "notes": "Dual Radianite-Violet Duelist cosplay hardware kit combining Iso's angular Double-Tap hourglass chest-shield buckle & techwear collar clip yokes with Reyna's pierced faceted Soul-Harvest diamond earring/hairpin pendants, geometric belt plaques, curved wrist cuffs, and webbing keepers.",
            "parts": [
                {"id": "H01", "slug": "Iso_Hourglass_Chest_Shield_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Iso Chest / Waist Center", "mount": "Flush rear 34mm brooch pin channel + 2x Ø8.2mm magnet pockets", "plate_group": "main", "builder": build_c013_h01_iso_hourglass_buckle},
                {"id": "H02", "slug": "Reyna_Soul_Harvest_Diamond_Pendant", "qty": 2, "hero": True, "curved": False, "symmetric": True, "zone": "Reyna Earrings / Hairpins", "mount": "Top earring bail + flush rear Ø6.2mm magnet & hairpin stitch tunnel", "plate_group": "main", "builder": build_c013_h02_reyna_soul_harvest_pendant},
                {"id": "H03", "slug": "Techwear_Collar_Sleeve_Yoke_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Jacket Collar / Sleeves", "mount": "2x curved underside 10.4mm fabric-clip bridges", "plate_group": "accent", "builder": build_c013_h03_techwear_collar_yoke},
                {"id": "P01", "slug": "Geometric_Violet_Belt_Plaque", "qty": 2, "curved": False, "symmetric": True, "zone": "Belt / Hip Armor", "mount": "Flush rear 28mm brooch pin channel + Ø8.2mm magnet bay", "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(52.0, 38.0, shape="rect_chamfer", z_thick=5.6, emblem_style="chevron", mount="brooch_magnet")},
                {"id": "P02", "slug": "Duelist_Wrist_Cuff_Band_Curved", "qty": 2, "curved": False if False else True, "symmetric": True, "needs_supports": True, "zone": "Wrists L/R", "mount": "2x curved underside 14mm elastic wrist bridges", "plate_group": "accent", "builder": build_c013_p02_duelist_wrist_cuff},
                {"id": "P03", "slug": "Techwear_Webbing_Hex_Keeper", "qty": 4, "curved": False, "symmetric": True, "shared_utility": True, "zone": "Jacket / Leg Straps", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, "hex_clasp", part="frame_onepiece")},
            ],
            "flagged": [],
        },
        # --- C014 Skye & Cypher ---
        {
            "code": "C014", "slug": "Skye_Cypher", "name": "Skye & Cypher (Initiator & Sentinel)",
            "palette": ["#D8DCE6", "#3E6B48"],
            "plate_groups": [("main", "Cypher Porcelain Mask & Espionage", "#D8DCE6", 1), ("accent", "Skye Emerald Totem & Harness", "#3E6B48", 2)],
            "notes": "Dual Recon & Espionage cosplay hardware kit featuring Cypher's adult mannequin-fitted glowing-slit Cyber-Mask (IPD=64 mm, H01a Rigged exact +2 genus & H01b Clean shell), curved fedora hat-band Spycam camera-eye crest, Skye's carved geometric Guiding Light hawk-trinket chest clasp, trench-coat collar pins, tactical webbing buckles, and camera-tripwire fobs.",
            "parts": [
                {"id": "H01a", "slug": "Cypher_GlowingSlit_CyberMask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Cypher Face (IPD=64mm)", "mount": "2x pre-slotted 10.4mm underside elastic bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c014_h01_cypher_cyber_mask(with_rig=True)},
                {"id": "H01b", "slug": "Cypher_GlowingSlit_CyberMask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Cypher Face (Clean Shell)", "mount": "Clean smooth underside (no bridges; display or hood mount)", "plate_group": "main", "builder": lambda: build_c014_h01_cypher_cyber_mask(with_rig=False)},
                {"id": "H02", "slug": "Cypher_Fedora_Camera_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Cypher Fedora Hat-Band", "mount": "2x curved underside 10.4mm hat-band clip bridges", "plate_group": "main", "builder": build_c014_h02_cypher_fedora_camera_crest},
                {"id": "H03", "slug": "Skye_Hawk_Trinket_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Skye Chest / Strap Center", "mount": "Flush rear 32mm brooch pin channel + Ø8.2mm magnet bay + 2 stitch tunnels", "plate_group": "accent", "builder": build_c014_h03_skye_hawk_trinket_clasp},
                {"id": "P01", "slug": "Trench_Coat_Collar_Shield_Pin", "qty": 2, "curved": False, "symmetric": True, "zone": "Cypher Trench-Coat Collar", "mount": "Flush rear 22mm brooch pin channel + Ø8.2mm magnet bay", "plate_group": "main", "builder": lambda: make_chamfered_faction_badge(36.0, 42.0, shape="shield", z_thick=5.4, emblem_style="cross", mount="brooch_magnet")},
                {"id": "P02", "slug": "Field_Harness_Cobra_Buckle", "qty": 2, "curved": False, "symmetric": True, "shared_utility": True, "zone": "Skye Field Harness", "mount": "Integrated dual 25mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": lambda: make_tactical_qr_buckle(25.0, "cobra", part="frame_onepiece")},
                {"id": "P03", "slug": "Camera_Tripwire_Tactical_Fob", "qty": 2, "curved": False, "symmetric": True, "zone": "Belt / Pouch Keychain", "mount": "Top reinforced keyring eyelet (slip-on fob)", "plate_group": "main", "builder": build_c014_p03_camera_tripwire_fob},
            ],
            "flagged": [],
        },
    ]


# ===========================================================================
# 5. VISUAL HERO PROOF COLLAGE COMPOSER & CLI ENTRYPOINT
# ===========================================================================
def build_heroes_collage() -> list[Path]:
    """Stitch all 14 `05_MW_107_C*_Bespoke_Heroes_Proof.png` boards into compact 1280px collages for visual QA."""
    series_root = get_series_root(SERIES_CODE)
    proofs: list[tuple[str, Path]] = []
    for char_dir in sorted(series_root.glob("C*")):
        pngs = sorted((char_dir / "07_Real_Print_Photos").glob("05_MW_107_C*_Bespoke_Heroes_Proof.png"))
        if pngs:
            proofs.append((char_dir.name, pngs[0]))

    if not proofs:
        print("[WARN] No hero proof PNGs found to stitch!")
        return []

    out_paths: list[Path] = []
    # Split into 2 crisp high-legibility 1280px sheets (7 agents per sheet -> 2 cols x 4 rows) + 1 combined overview
    chunks = [
        ("mw107_heroes_collage.jpg", proofs),
        ("mw107_heroes_collage_p1.jpg", proofs[:7]),
        ("mw107_heroes_collage_p2.jpg", proofs[7:]),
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
        draw.text((12, 12), f"MW_107 Valorant Bespoke Heroes Visual QA ({len(subset)} Agents) | 0 Tripo | Watertight 0/0/0/0", fill=(255, 226, 122))
        for idx, (lbl, p) in enumerate(subset):
            r, c = divmod(idx, cols)
            x0, y0 = c * cell_w, hdr + r * cell_h
            im = Image.open(p).convert("RGB")
            im.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + (cell_h - im.height) // 2))
        out_p = Path(tempfile.gettempdir()) / fname
        canvas.save(out_p, quality=90)
        print(f"  [COLLAGE] Saved {out_p} ({canvas.width}x{canvas.height}px, {len(subset)} agents)", flush=True)
        out_paths.append(out_p)
    return out_paths


def main() -> int:
    parser = argparse.ArgumentParser(description="MW_107 Valorant Cosplay Accessories Builder (C001-C014)")
    parser.add_argument("--pull-refs", action="store_true", help="Download & verify canonical references into 01_Reference_Photos/")
    parser.add_argument("--build", action="store_true", help="Build STLs, .3mf profiles, Blender proofs, listings & QA audit")
    parser.add_argument("--only", type=str, default="", help="Comma-separated character codes to build (e.g. C001,C003)")
    parser.add_argument("--no-render", action="store_true", help="Skip Blender rendering (fast geometry/QA dry run)")
    parser.add_argument("--index", action="store_true", help="Rebuild MW_107 series index & check hero distinctness")
    parser.add_argument("--collage", action="store_true", help="Build 1280px visual QA collages of all hero proofs")
    args = parser.parse_args()

    if not any([args.pull_refs, args.build, args.index, args.collage]):
        parser.print_help()
        return 0

    if args.pull_refs:
        pull_all_mw107_refs()

    if args.build:
        t_all = time.time()
        specs = get_all_agent_specs()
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
        print(f"\n[BATCH COMPLETE] Built {len(results)} Valorant agents in {time.time() - t_all:.1f}s!", flush=True)

    if args.index:
        series_root = get_series_root(SERIES_CODE)
        dist = audit_series_distinctness(series_root)
        print(
            f"\n[DISTINCTNESS] Scanned {dist['characters_scanned']} agents, {dist['heroes_scanned']} heroes | "
            f"duplicates={len(dist['duplicates'])} | passed={dist['passed']}",
            flush=True,
        )
        if not dist["passed"]:
            for dup in dist["duplicates"]:
                print(f"  [DUP HERO] {dup}", flush=True)
            raise RuntimeError(f"Hero distinctness audit FAILED with {len(dist['duplicates'])} duplicates!")
        idx_p = rebuild_series_index(SERIES_CODE)
        print(f"[SERIES INDEX OK] {idx_p}", flush=True)

    if args.collage:
        build_heroes_collage()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
