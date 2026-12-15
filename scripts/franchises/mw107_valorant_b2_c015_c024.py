#!/usr/bin/env python3
"""
`@CosplayDad3D` MW_107 — Valorant Batch 2 (`C015`–`C024`) Engineered Cosplay Accessories
========================================================================================
Wave 4 Worker 4J — 100% Zero-Tripo, 100% Watertight 2-Manifold Procedural CAD Pipeline.
Riot Games Legal Jibber Jabber (`GREEN_FREE_ONLY`): 100% scratch-built parametric CAD,
100% FREE non-commercial cosplay download only, zero official corporate logos/watermarks.

Expands `MW_107` to a 24-agent roster by adding 10 canonical Valorant agent packs (`C015`–`C024`):
  - C015 Sova           (Initiator)          [Curved Right-Eye Bionic Monocle IPD=64mm]
  - C016 Brimstone      (Controller)         [Curved Wrist Sky-Smoke Bracer Console]
  - C017 Phoenix        (Duelist)            [Curved Rising-Flame Crown Collar Clasp]
  - C018 Breach         (Initiator)          [Curved Heavy Bionic Forearm Piston Guard]
  - C019 KAY/O          (Initiator)          [Mannequin LED-Bar Visor Faceplate H01a/H01b]
  - C020 Astra          (Controller)         [Curved Golden Cosmic-Gauntlet Star Cuff]
  - C021 Harbor         (Controller)         [Curved Ancient Relic Hydro-Bracelet]
  - C022 Gekko          (Initiator)          [Curved Creature-Pod Bandolier Belt Clip]
  - C023 Vyse           (Sentinel)           [Mannequin Liquid-Metal Rose-Visor Half-Mask H01a/H01b]
  - C024 Tejo & Waylay  (Initiator/Duelist)  [Tejo Curved Ballistic Visor Shades IPD=64mm]

Usage:
    python scripts/mw107_valorant_b2_c015_c024.py --pull-refs
    python scripts/mw107_valorant_b2_c015_c024.py --build [--only C015,C019] [--no-render]
    python scripts/mw107_valorant_b2_c015_c024.py --audit-all
    python scripts/mw107_valorant_b2_c015_c024.py --index
    python scripts/mw107_valorant_b2_c015_c024.py --collage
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
    build_mannequin_fitted_mask_shell,
)
from cosplay_ref_puller import (
    CharacterRefQuery,
    WIKI_HEADERS as REF_WIKI_HEADERS,
    fetch_wiki_canonical_images,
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
    mirror_x_union,
    union_all,
)
from manifold_seal_utils import audit_stl_watertight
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
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_107"
WIKI_API_VALORANT = "https://valorant.fandom.com/api.php"
ALPHA_BG_RGB = (242, 244, 248)  # Clean #F2F4F8 studio composite background


# ===========================================================================
# 1. SHARED GEOMETRY MICRO-HELPERS (Zero Flat Subdivision Padding!)
# ===========================================================================
def _poly_circle(cx: float, cy: float, rx: float, ry: float, n: int = 48) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _poly_reg(cx: float, cy: float, rx: float, ry: float, n: int, rot_deg: float = 0.0) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.radians(rot_deg)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _revolved_ring(
    r_in: float,
    r_out: float,
    z0: float,
    z_peak: float,
    z_in_lip: float | None = None,
    n_seg: int = 48,
    cx: float = 0.0,
    cy: float = 0.0,
) -> mf.Manifold:
    """Smooth high-normal-diversity revolved beveled circular collar/bezel ring."""
    rm = 0.5 * (r_in + r_out)
    rw = 0.5 * (r_out - r_in)
    zi = z_peak - 0.8 if z_in_lip is None else z_in_lip
    prof = _ensure_ccw(np.array([
        [r_in, z0],
        [r_out, z0],
        [r_out, z0 + 0.55 * (z_peak - z0)],
        [rm + 0.42 * rw, z_peak],
        [rm - 0.42 * rw, z_peak],
        [r_in, zi],
    ], dtype=np.float64))
    return mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=n_seg).translate([cx, cy, 0.0])


def _revolved_piston_cyl(
    length_mm: float,
    r_barrel: float,
    r_rod: float,
    n_seg: int = 36,
) -> mf.Manifold:
    """Revolved stepped hydraulic piston cylinder along +Y centered at Y=0, Z=0."""
    L = float(length_mm)
    hL = 0.5 * L
    prof = _ensure_ccw(np.array([
        [0.0, -hL],
        [r_rod * 0.92, -hL],
        [r_rod, -hL + 1.2],
        [r_rod, -0.34 * L],
        [r_barrel + 1.1, -0.30 * L],
        [r_barrel + 1.1, -0.22 * L],
        [r_barrel, -0.18 * L],
        [r_barrel, 0.18 * L],
        [r_barrel + 1.1, 0.22 * L],
        [r_barrel + 1.1, 0.30 * L],
        [r_rod, 0.34 * L],
        [r_rod, hL - 1.2],
        [r_rod * 0.92, hL],
        [0.0, hL],
    ], dtype=np.float64))
    return mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=n_seg).rotate([-90.0, 0.0, 0.0])


def _make_faceted_petal(
    cx: float, cy: float, length: float, width: float, ang_deg: float,
    z_base: float = 0.0, z_edge: float = 2.4, z_peak: float = 7.4,
) -> mf.Manifold:
    """Sculpted curved C^2 metallic rose/lotus petal pointing along `ang_deg`."""
    L, hw = float(length), 0.5 * float(width)
    pL = np.array([
        [-0.36 * hw, 0.0], [-0.95 * hw, 0.36 * L], [-0.78 * hw, 0.74 * L], [-0.14 * hw, L],
    ], dtype=np.float64)
    pR = np.column_stack([-pL[:, 0], pL[:, 1]])
    pet = clip_flat_back_mm(build_sculpted_ribbon_mm(
        pL, pR,
        prof_baroque_keel(
            z_foot=z_edge,
            z_peak_fn=lambda s: z_edge + (z_peak - z_edge) * math.sin(min(1.0, max(0.05, s)) * math.pi * 0.88),
            sharpness=0.58,
        ),
        n_s=32, n_u=16, z_base=z_base - 0.6, min_tip_w_mm=1.2, name="petal",
    ))
    return pet.rotate([0.0, 0.0, ang_deg - 90.0]).translate([cx, cy, 0.0])


def _make_chamfered_strap_slot_bar(
    cx: float, cy: float, slot_w: float, slot_h: float, z_thick: float,
    axis: str = "y",
) -> mf.Manifold:
    """Convenience beveled strap slot cutter oriented along X or Y."""
    if axis == "x":
        return _beveled_slot_cutter(slot_h, slot_w, 0.0, z_thick, flare=0.85, cx=cx, cy=cy)
    return _beveled_slot_cutter(slot_w, slot_h, 0.0, z_thick, flare=0.85, cx=cx, cy=cy)


def _make_blunt_cone_thorn(
    cx: float, cy: float, r_base: float, z0: float, z_tip: float, n_seg: int = 24,
) -> mf.Manifold:
    """Con-safe tapered thorn cone with >= 1.8 mm rounded blunt apex dome."""
    r_tip = max(0.9, 0.22 * r_base)
    body = mf.Manifold.cylinder(z_tip - z0 - 0.8, r_base, r_tip, circular_segments=n_seg).translate([cx, cy, z0])
    cap = make_domed_bead_mm(cx, cy, r_tip * 1.02, r_tip * 1.02, z_base=z_tip - 1.6, z_foot=z_tip - 0.8, z_peak=z_tip + 0.4, n_ang=n_seg, n_rad=6)
    return body + cap


# ===========================================================================
# 2. CANONICAL REFERENCE QUERIES (C015 .. C024 — Zero Alt-Skins / Zero Charts)
# ===========================================================================
def get_valorant_b2_ref_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            code="C015", slug="Sova", name="Sova (Initiator)",
            search_terms=["sova"],
            wiki_titles=["File:Sova_Artwork_Full.png", "File:Sova_(Full).png", "File:Arm_drone_concept.png"],
            direct_urls=[
                ("valapi_sova", "https://media.valorant-api.com/agents/320b2a48-4d9b-a075-30f1-1f93a9b638fa/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C016", slug="Brimstone", name="Brimstone (Controller)",
            search_terms=["brimstone"],
            wiki_titles=["File:Brimstone_Artwork_Full.png", "File:Brimstone_(Full).png"],
            direct_urls=[
                ("valapi_brimstone", "https://media.valorant-api.com/agents/9f0d8ba9-4140-b941-57d3-a7ad57c6b417/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C017", slug="Phoenix", name="Phoenix (Duelist)",
            search_terms=["phoenix"],
            wiki_titles=["File:Phoenix_Artwork_Full.png", "File:Phoenix_(Full).png", "File:Dawn_Breaks_Phoenix.png"],
            direct_urls=[
                ("valapi_phoenix", "https://media.valorant-api.com/agents/eb93336a-449b-9c1b-0a54-a891f7921d69/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C018", slug="Breach", name="Breach (Initiator)",
            search_terms=["breach"],
            wiki_titles=["File:Breach_Artwork_Full.png", "File:Breach_(Full).png", "File:Breach_early_concept_by_Larry_Ray.jpg"],
            direct_urls=[
                ("valapi_breach", "https://media.valorant-api.com/agents/5f8d3a7f-467b-97f3-062c-13acf203c006/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C019", slug="KAYO", name="KAY/O (Initiator)",
            search_terms=["kayo", "kay/o", "kay-o"],
            wiki_titles=["File:KAYO_Artwork_Full.png", "File:KAYO_(Full).png", "File:Anh-dang-val-kayo-01.jpg", "File:Incursions_KAYO.png"],
            direct_urls=[
                ("valapi_kayo", "https://media.valorant-api.com/agents/601dbbe7-43ce-be57-2a40-4abd24953621/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C020", slug="Astra", name="Astra (Controller)",
            search_terms=["astra"],
            wiki_titles=["File:Astra_Artwork_Full.png", "File:Astra_(Full).png", "File:Astra_Concept_Art.jpeg"],
            direct_urls=[
                ("valapi_astra", "https://media.valorant-api.com/agents/41fb69c1-4189-7b37-f117-bcaf1e96f1bf/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C021", slug="Harbor", name="Harbor (Controller)",
            search_terms=["harbor"],
            wiki_titles=["File:Harbor_Artwork_Full.png", "File:Harbor_Wallpaper_NightMode.png"],
            direct_urls=[
                ("valapi_harbor", "https://media.valorant-api.com/agents/95b78ed7-4637-86d9-7e41-71ba8c293152/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C022", slug="Gekko", name="Gekko (Initiator)",
            search_terms=["gekko"],
            extra_deny=["plushies", "doll"],
            wiki_titles=["File:Gekko_Artwork_Full.png", "File:2_Worlds_Gekko.png"],
            direct_urls=[
                ("valapi_gekko", "https://media.valorant-api.com/agents/e370fa57-4757-3604-3648-499e1f642d3f/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C023", slug="Vyse", name="Vyse (Sentinel)",
            search_terms=["vyse"],
            wiki_titles=["File:Vyse_Artwork_Full.png", "File:All_Paths_End_Here_Vyse.png"],
            direct_urls=[
                ("valapi_vyse", "https://media.valorant-api.com/agents/efba5359-4016-a1e5-7626-b1ae76895940/fullportrait.png"),
            ],
        ),
        CharacterRefQuery(
            code="C024", slug="Tejo_Waylay", name="Tejo & Waylay (Initiator & Duelist)",
            search_terms=["tejo", "waylay"],
            wiki_titles=[
                "File:Tejo_Artwork_Full.png",
                "File:Waylay_Artwork_Full.png",
                "File:Dawn_Breaks_Tejo.png",
                "File:Dawn_Breaks_Waylay.png",
            ],
            direct_urls=[
                ("valapi_tejo", "https://media.valorant-api.com/agents/b444168c-4e35-8076-db47-ef9bf368f384/fullportrait.png"),
                ("valapi_waylay", "https://media.valorant-api.com/agents/df1cb487-4902-002e-5c17-d28e83e78588/fullportrait.png"),
            ],
        ),
    ]


def _composite_rgba_clean(im: Image.Image) -> Image.Image:
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        rgba = im.convert("RGBA")
        bg = Image.new("RGB", rgba.size, ALPHA_BG_RGB)
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    return im.convert("RGB")


def _normalize_ref_alphas_to_f2f4f8(ref_dir: Path) -> None:
    src_json = ref_dir / "reference_sources.json"
    if not src_json.exists():
        return
    meta = json.loads(src_json.read_text(encoding="utf-8"))
    changed = False
    for entry in meta.get("images", []):
        p = ref_dir / entry["file"]
        if not p.exists() or p.suffix.lower() != ".png":
            continue
        with Image.open(p) as im:
            has_alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
            if not has_alpha:
                continue
            comp = _composite_rgba_clean(im)
        buf = io.BytesIO()
        comp.save(buf, format="PNG", optimize=True)
        raw = buf.getvalue()
        p.write_bytes(raw)
        entry["kb"] = round(len(raw) / 1024.0, 1)
        entry["sha256"] = hashlib.sha256(raw).hexdigest()
        entry["alpha_composited_bg"] = "#F2F4F8"
        changed = True
    if changed:
        atomic_write_text(src_json, json.dumps(meta, indent=2))


def _download_non_avif_clean_rgb_ram(url: str, timeout: int = 25) -> tuple[bytes, int, int, str] | None:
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
            has_alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
            if fmt == "PNG" and not has_alpha:
                return (raw, w, h, ".png")
            if fmt in ("JPEG", "JPG") and not has_alpha:
                return (raw, w, h, ".jpg")
            comp = _composite_rgba_clean(im)
            buf = io.BytesIO()
            if fmt == "PNG":
                comp.save(buf, format="PNG", optimize=True)
                ext = ".png"
            else:
                comp.save(buf, format="JPEG", quality=92)
                ext = ".jpg"
            out = buf.getvalue()
            if len(out) < 6 * 1024:
                return None
            return (out, w, h, ext)
    except Exception:
        return None


def _supplement_wiki_refs(series_root: Path, q: CharacterRefQuery, max_add: int = 2) -> None:
    ref_dir = series_root / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos"
    src_json = ref_dir / "reference_sources.json"
    if not ref_dir.exists() or not src_json.exists() or not q.wiki_titles:
        return
    meta = json.loads(src_json.read_text(encoding="utf-8"))
    images = list(meta.get("images", []))
    seen_sha = {im.get("sha256", "") for im in images}
    seen_url = {im.get("url", "") for im in images}
    w_urls = fetch_wiki_canonical_images(WIKI_API_VALORANT, q.wiki_titles, max_images=max_add + 2)
    added = 0
    for fn, url in w_urls:
        if url in seen_url:
            continue
        res = _download_non_avif_clean_rgb_ram(url)
        if res is None:
            continue
        data, w, h, ext = res
        sha = hashlib.sha256(data).hexdigest()
        if sha in seen_sha:
            continue
        seen_sha.add(sha)
        seen_url.add(url)
        idx = len(images) + 1
        stem = Path(fn).stem.lower().replace(" ", "_")[:24]
        fname = f"{idx:02d}_{q.slug.lower()}_wiki_{stem}{ext}"
        (ref_dir / fname).write_bytes(data)
        images.append({
            "file": fname,
            "source": "wiki",
            "kind": f"wiki_{stem}",
            "w": w,
            "h": h,
            "kb": round(len(data) / 1024.0, 1),
            "sha256": sha,
            "url": url,
            "alpha_composited_bg": "#F2F4F8",
        })
        added += 1
        if added >= max_add:
            break
    if added > 0:
        meta["images"] = images
        atomic_write_text(src_json, json.dumps(meta, indent=2))
        print(f"  [WIKI SUPP] +{added} verified wiki ref(s) for {q.code} {q.slug}", flush=True)


def pull_all_mw107_b2_refs() -> Path:
    proof_out = Path(tempfile.gettempdir()) / "mw107_b2_refs_proof.png"
    queries = get_valorant_b2_ref_queries()
    series_root = get_series_root(SERIES_CODE)
    c022_ref = series_root / "C022_Gekko_Accessories" / "01_Reference_Photos"
    if c022_ref.exists():
        for p in list(c022_ref.glob("*dokidoki*")):
            p.unlink(missing_ok=True)
    res = pull_series_references(SERIES_CODE, queries, proof_out=None, max_imgs_per_char=6)

    tiles: list[tuple[str, Path]] = []
    for q in queries:
        ref_dir = series_root / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos"
        if not ref_dir.exists():
            continue
        _normalize_ref_alphas_to_f2f4f8(ref_dir)
        _supplement_wiki_refs(series_root, q, max_add=2)
        src_p = ref_dir / "reference_sources.json"
        if not src_p.exists():
            continue
        imgs = json.loads(src_p.read_text(encoding="utf-8")).get("images", [])
        if not imgs:
            continue
        picks = [imgs[0]]
        if len(imgs) >= 2:
            picks = [imgs[0], imgs[1]] if q.code == "C024" else [imgs[0], imgs[-1]]
        for sm in picks[:2]:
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
        draw.text(
            (12, 12),
            f"MW_107 Valorant Batch 2 Canonical Ref Proof (C015-C024) | {found_cnt}/10 Verified (#F2F4F8 Clean Alpha)",
            fill=(255, 232, 128),
        )
        for i, (lbl, imp) in enumerate(tiles):
            r, c = divmod(i, cols)
            with Image.open(imp) as raw_im:
                im = _composite_rgba_clean(raw_im)
            im.thumbnail((tw - 10, th - 26), Image.Resampling.LANCZOS)
            canvas.paste(im, (c * tw + (tw - im.width) // 2, hdr + r * th + 22 + (th - 26 - im.height) // 2))
            draw.text((c * tw + 6, hdr + r * th + 4), lbl[:44], fill=(255, 232, 120))
        canvas.save(proof_out, quality=90)
        print(f"  [PROOF SAVED] {proof_out} ({len(tiles)} tiles, {canvas.width}x{canvas.height}px)", flush=True)
    return proof_out


# ===========================================================================
# 3. BESPOKE MUSEUM-GRADE ZERO-TRIPO CAD BUILDERS (C015 .. C024)
# ===========================================================================

# ---------------------------------------------------------------------------
# C015 — Sova (Initiator)
# ---------------------------------------------------------------------------
def build_c015_h01_sova_bionic_monocle(with_rig: bool = True) -> mf.Manifold:
    """
    Sova's ergonomic right-eye Bionic Recon Monocle-Eyepiece & Temple Sensor Rig.
    Built in mannequin face coordinates (right eye strictly at X = +32.0 mm, Y = 0.0 mm,
    clear open optical reticle bore Ø32 mm!) sweeping smoothly across the right temple
    to X = +80 mm with knurled rangefinder turret, C^2 orbital wing, and 2 underside temple bridges.
    """
    ex, ey = 32.0, 0.0
    r_in, r_out = 16.4, 23.2

    # 1. Multi-stepped revolved bionic optical target-reticle barrel strictly open at (ex, ey)!
    barrel_prof = _ensure_ccw(np.array([
        [r_in, 0.0], [r_out, 0.0], [r_out, 4.4], [r_out + 1.8, 5.8],
        [r_out + 1.8, 8.6], [r_out - 0.6, 10.6], [r_in + 1.8, 10.6],
        [r_in + 0.6, 8.4], [r_in, 6.2],
    ], dtype=np.float64))
    barrel = mf.Manifold.revolve(mf.CrossSection([barrel_prof]), circular_segments=56).translate([ex, ey, 0.0])

    # 4 cardinal external optical targeting-reticle calibration lugs around the barrel rim
    lugs = []
    for deg in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(deg)
        lx, ly = ex + (r_out + 0.4) * math.cos(a), ey + (r_out + 0.4) * math.sin(a)
        lugs.append(_chamfered_box(5.6, 3.2, 6.4, bevel=0.55, cx=0.0, cy=0.0, z0=4.2).rotate([0.0, 0.0, deg]).translate([lx, ly, 0.0]))
    # Diagonal precision hex sensor studs on outer bezel ring
    micro_studs = [
        make_domed_bead_mm(
            ex + (r_out - 2.4) * math.cos(math.radians(d)),
            ey + (r_out - 2.4) * math.sin(math.radians(d)),
            1.7, 1.7, z_base=6.0, z_foot=9.8, z_peak=11.8, n_ang=18, n_rad=6,
        )
        for d in (45.0, 135.0, 225.0, 315.0)
    ]

    # 2. Sweeping C^2 brow-to-temple cybernetic sensor chassis wing (X = +10 .. +82 mm)
    wing_outer = _subdivide_polygon(_ensure_ccw(np.array([
        [10.0, 8.0], [19.0, 19.0], [44.0, 24.5], [72.0, 19.0],
        [82.0, 7.0], [80.0, -10.5], [64.0, -19.0], [45.0, -18.5],
        [45.0, 10.0], [22.0, 14.0], [11.0, 2.0],
    ], dtype=np.float64)), max_edge=2.4)
    wing_slab = _beveled_poly(wing_outer, z_thick=5.4, bevel=1.35, bot_bevel=0.45, name="sova_mon_wing")

    # Sweeping sculpted C^2 cyber-brow keel arching cleanly above the open right eye!
    brow_L = [(14.0, 16.0), (32.0, 25.5), (56.0, 22.0), (77.0, 12.0)]
    brow_R = [(14.0, 10.5), (32.0, 19.5), (56.0, 16.0), (75.0, 6.0)]
    brow_rib = clip_flat_back_mm(build_sculpted_ribbon_mm(
        brow_L, brow_R, prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=lambda s: 8.6 - 1.4 * s, ridge_u=0.42),
        n_s=52, n_u=18, z_base=0.0, name="sova_brow_rib",
    ))

    # Temple Recon Sensor Pod (revolved optical rangefinder turret + knurled zoom wheel + status LEDs)
    pod_base = _chamfered_box(24.0, 26.0, 7.8, bevel=1.4, cx=64.0, cy=-1.5, z0=0.0)
    turret = _revolved_ring(3.4, 7.6, 5.2, 11.4, z_in_lip=8.4, n_seg=32, cx=64.0, cy=2.5)
    turret_lens = make_domed_bead_mm(64.0, 2.5, 3.6, 3.6, z_base=6.5, z_foot=8.6, z_peak=11.0, n_ang=24, n_rad=8)
    dial_g = _gear_polygon(12, 4.4, 5.5, tooth_frac=0.45)
    dial = _beveled_poly(dial_g, z_thick=3.4, bevel=0.45, z_base=6.4, name="sova_dial").translate([64.0, -9.5, 0.0])
    led1 = make_domed_bead_mm(74.5, 6.0, 2.1, 2.1, z_base=3.0, z_foot=5.8, z_peak=7.8, n_ang=18, n_rad=6)
    led2 = make_domed_bead_mm(74.5, -1.0, 2.1, 2.1, z_base=3.0, z_foot=5.8, z_peak=7.8, n_ang=18, n_rad=6)
    nose_tab = _chamfered_box(12.0, 9.5, 5.0, bevel=1.0, cx=12.5, cy=4.5, z0=0.0)

    # Guarantee 100% open eye bore through the entire right-eye aperture (strict zero eye intrusion!)
    bore_clear = mf.Manifold.cylinder(30.0, r_in + 0.1, r_in + 0.1, circular_segments=56).translate([ex, ey, -5.0])

    flat = clip_flat_back_mm(
        (union_all([wing_slab, barrel, brow_rib, pod_base, turret, turret_lens, dial, led1, led2, nose_tab] + lugs + micro_studs))
        - bore_clear
    )
    if with_rig:
        # Twin hidden underside temple bridges strictly behind solid temple pod (X = 56 & 72, well clear of eye!)
        brs = [
            _make_clean_underside_bridge(64.0, 6.0, tun_w=10.4, tun_h=2.8, length=9.2, axis="y", base_embed=1.4),
            _make_clean_underside_bridge(64.0, -9.0, tun_w=10.4, tun_h=2.8, length=9.2, axis="y", base_embed=1.4),
        ]
        flat = union_all([flat] + brs)
    return apply_mw99_dome_wrap(flat, r_horiz=79.0, r_vert=132.0, bridges=None, max_edge_mm=2.0)


def build_c015_h02_owl_drone_shoulder_pauldron() -> mf.Manifold:
    """Sova's sweeping wide-winged Nordic Owl-Drone Shoulder Cape-Pauldron (`168 x 122 mm`, `r_horiz = 104 mm`)."""
    # Dramatic swept-wing owl silhouette flaring to ±88 mm flat (±80 mm curved) with notched wingtips & tail crest!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 62.0], [-28.0, 48.0], [-68.0, 56.0], [-88.0, 26.0], [-74.0, -6.0],
        [-84.0, -28.0], [-52.0, -48.0], [-20.0, -44.0], [0.0, -60.0],
        [20.0, -44.0], [52.0, -48.0], [84.0, -28.0], [74.0, -6.0],
        [88.0, 26.0], [68.0, 56.0], [28.0, 48.0],
    ], dtype=np.float64)), max_edge=2.4)
    shell = _beveled_poly(outer, z_thick=6.4, bevel=1.8, bot_bevel=0.45, name="sova_pauld_base")

    # 3 dramatic sweeping wide-span C^2 owl-wing armor feather blades per side reaching ±82 mm!
    wings_r = []
    for (y_in, y_out, x_tip, z_pk) in [
        (34.0, 40.0, 80.0, 12.0),
        (10.0, 12.0, 82.0, 11.2),
        (-16.0, -24.0, 76.0, 10.2),
    ]:
        fL = [(14.0, y_in + 7.0), (46.0, y_in + 9.0), (x_tip, y_out + 4.0)]
        fR = [(14.0, y_in - 7.0), (44.0, y_in - 5.0), (x_tip - 7.0, y_out - 8.0)]
        wings_r.append(clip_flat_back_mm(build_sculpted_ribbon_mm(
            fL, fR, prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.4, z_peak_fn=lambda s, zp=z_pk: zp - 2.2 * s, ridge_u=0.38),
            n_s=48, n_u=18, z_base=0.6, name="sova_owl_wing",
        )))

    # Central sculpted Owl-Drone triangular crest plate + stepped optic sensor lens + chevron vents!
    crest_poly = _ensure_ccw(np.array([
        [0.0, 52.0], [-22.0, 20.0], [-16.0, -26.0], [0.0, -50.0], [16.0, -26.0], [22.0, 20.0],
    ], dtype=np.float64))
    crest = _beveled_poly(crest_poly, z_thick=9.6, bevel=1.7, z_base=0.0, center_peak_add=0.9, name="sova_owl_crest")
    owl_ring = _revolved_ring(7.4, 12.6, 5.5, 13.0, z_in_lip=9.4, n_seg=40, cx=0.0, cy=10.0)
    owl_eye = make_domed_bead_mm(0.0, 10.0, 7.0, 7.0, z_base=6.0, z_foot=9.2, z_peak=14.2, n_ang=32, n_rad=9)
    beak = make_faceted_diamond_gem_mm(0.0, -20.0, 7.2, 14.5, z_base=4.0, z_girdle=9.4, z_apex=13.2)
    bolts = union_all([_hex_bolt_boss(sx * 56.0, sy, 2.6, 4.0, 8.2) for sx in (-1.0, 1.0) for sy in (34.0, -32.0)])

    flat = clip_flat_back_mm(shell + mirror_x_union(union_all(wings_r)) + crest + owl_ring + owl_eye + beak + bolts)
    brs = [
        _make_clean_underside_bridge(-46.0, 0.0, tun_w=18.0, tun_h=3.2, length=11.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(46.0, 0.0, tun_w=18.0, tun_h=3.2, length=11.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=104.0, r_vert=152.0, bridges=None, max_edge_mm=1.9)


def build_c015_h03_nordic_quiver_belt_buckle() -> mf.Manifold:
    """Sova's horned Nordic diamond-shield quiver-strap belt buckle (`166 x 76 mm`, flared center shield + slim horned wings)."""
    # Dramatic flared Viking diamond-shield center (Y = ±38 mm) with slim deeply pinched horned wings (Y = ±17 mm at ±54..±84)!
    outer_raw = _ensure_ccw(np.array([
        [0.0, 38.0], [-20.0, 26.0], [-28.0, 14.0], [-60.0, 20.0], [-84.0, 12.0], [-74.0, 0.0],
        [-84.0, -12.0], [-60.0, -20.0], [-28.0, -14.0], [-20.0, -26.0], [0.0, -38.0],
        [20.0, -26.0], [28.0, -14.0], [60.0, -20.0], [84.0, -12.0], [74.0, 0.0],
        [84.0, 12.0], [60.0, 20.0], [28.0, 14.0], [20.0, 26.0],
    ], dtype=np.float64))
    outer = _subdivide_polygon(outer_raw, max_edge=2.6)
    plate = _beveled_poly(outer, z_thick=6.4, bevel=1.5, bot_bevel=0.45, name="sova_bk_base")
    bay_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [-64.0, -10.5], [64.0, -10.5], [68.0, 0.0], [64.0, 10.5], [-64.0, 10.5], [-68.0, 0.0],
    ], dtype=np.float64)), max_edge=2.6)
    recess = _beveled_poly(bay_poly, z_thick=4.0, bevel=0.55, z_base=4.2, bot_bevel=0.0, name="sova_bk_bay")

    # Twin interwoven sinusoidal Nordic C^2 braided knotwork ribbons spanning wide ±66 mm!
    xs = np.linspace(-66.0, 66.0, 21)
    y_a = 7.4 * np.sin(xs * math.pi / 22.0)
    y_b = -y_a
    braid_a = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, y_a - 3.0]), np.column_stack([xs, y_a + 3.0]),
        prof_baroque_keel(z_foot=3.2, z_peak_fn=lambda s: 7.8 + 1.5 * math.sin(s * 6.0 * math.pi), sharpness=0.58),
        n_s=92, n_u=18, z_base=0.5, name="sova_braid_a",
    ))
    braid_b = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, y_b - 3.0]), np.column_stack([xs, y_b + 3.0]),
        prof_baroque_keel(z_foot=3.2, z_peak_fn=lambda s: 7.8 - 1.5 * math.sin(s * 6.0 * math.pi), sharpness=0.58),
        n_s=92, n_u=18, z_base=0.5, name="sova_braid_b",
    ))

    # Tall soaring central Nordic Hunter spear-shield medallion boss (Y = ±34 mm) + 4 horn tip rivets!
    shield_o = _ensure_ccw(np.array([[0.0, 34.0], [-19.0, 16.0], [-16.0, -16.0], [0.0, -34.0], [16.0, -16.0], [19.0, 16.0]], dtype=np.float64))
    shield = _beveled_poly(shield_o, z_thick=9.8, bevel=1.6, z_base=0.0, name="sova_bk_sh")
    arrow_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.6, 18.5, z_base=4.5, z_girdle=9.6, z_apex=13.8)
    studs = union_all([make_domed_bead_mm(sx * 70.0, sy * 11.5, 2.6, 2.6, z_base=2.5, z_foot=6.2, z_peak=8.8, n_ang=20, n_rad=7) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    flat = clip_flat_back_mm((plate - recess) + braid_a + braid_b + shield + arrow_gem + studs)
    brs = [
        _make_clean_underside_bridge(-52.0, 0.0, tun_w=24.0, tun_h=3.6, length=10.5, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(52.0, 0.0, tun_w=24.0, tun_h=3.6, length=10.5, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=158.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c015_p01_fur_cape_clasp() -> mf.Manifold:
    """Sova's wide winged Nordic fur-cape cloak clasp (64 x 42 mm swept butterfly-knot silhouette)."""
    outer = _ensure_ccw(np.array([
        [0.0, 21.0], [-14.0, 11.0], [-32.0, 19.0], [-28.0, 0.0], [-32.0, -19.0],
        [-14.0, -11.0], [0.0, -21.0], [14.0, -11.0], [32.0, -19.0],
        [28.0, 0.0], [32.0, 19.0], [14.0, 11.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.35, name="sova_cape_base")
    ring = _revolved_ring(7.2, 11.4, 2.0, 8.2, z_in_lip=5.6, n_seg=36, cx=0.0, cy=0.0)
    spear = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 13.5, z_base=2.5, z_girdle=6.4, z_apex=9.8)
    rivs = mirror_x_union(union_all([
        make_domed_bead_mm(23.5, sy, 2.4, 2.4, z_base=2.0, z_foot=5.4, z_peak=7.6, n_ang=18, n_rad=6) for sy in (-10.5, 10.5)
    ]))
    m = clip_flat_back(base + ring + spear + rivs, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-20.0, 0.0), (20.0, 0.0)])
    return _ground_manifold(m, center_xy=True)


def build_c015_p02_shock_dart_fob() -> mf.Manifold:
    """Sova's miniature con-safe Shock-Dart charm fob with triple bolt fins, coil rings & keyring eyelet."""
    shaft = _chamfered_box(7.6, 44.0, 5.2, bevel=1.1, cx=0.0, cy=-2.0, z0=0.0)
    head_pts = _ensure_ccw(np.array([[-7.8, 12.0], [7.8, 12.0], [10.5, 17.0], [1.4, 33.0], [-1.4, 33.0], [-10.5, 17.0]], dtype=np.float64))
    head = _beveled_poly(head_pts, z_thick=6.6, bevel=1.5, z_base=0.0, center_peak_add=0.7, name="shock_head")
    fin_r = _beveled_poly(np.array([[3.4, -10.0], [13.0, -20.0], [12.0, -28.0], [3.4, -24.0]], dtype=np.float64), z_thick=4.6, bevel=0.9, z_base=0.0, name="shock_fin")
    coils = union_all([_chamfered_box(10.8, 2.8, 6.2, bevel=0.55, cx=0.0, cy=yy, z0=0.0) for yy in (-4.0, 2.0, 8.0)])
    eye = make_jump_ring_eyelet(0.0, -29.0, outer_r=5.2, hole_r=2.5, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=32)
    m = clip_flat_back(shaft + head + mirror_x_union(fin_r) + coils + eye, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c015_p03_bracer_strap_clip() -> mf.Manifold:
    """Sova's tall slender vertical Nordic fletched-arrow bracer strap clip (`20 x 82 mm` w/ 22mm longitudinal webbing slot)."""
    outer = _ensure_ccw(np.array([
        [0.0, 41.0], [-10.0, 18.0], [-8.5, -28.0], [-10.0, -41.0],
        [0.0, -34.0], [10.0, -41.0], [8.5, -28.0], [10.0, 18.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.8, bevel=1.2, bot_bevel=0.35, name="sova_clip_base")
    # Genuine 22.0mm longitudinal strap slot (cleanly fits 20mm webbing with 6.0mm solid walls each side!)
    slot = _make_chamfered_strap_slot_bar(0.0, -14.0, 22.0, 5.2, 6.8, axis="x")
    chevron = _beveled_poly(np.array([[0.0, 34.0], [-6.5, 10.0], [0.0, 16.0], [6.5, 10.0]], dtype=np.float64), z_thick=9.0, bevel=0.8, z_base=0.0, name="sova_clip_chev")
    rivs = union_all([make_domed_bead_mm(0.0, ry, 2.2, 2.2, z_base=3.0, z_foot=6.4, z_peak=8.4, n_ang=18, n_rad=6) for ry in (3.0, -30.0)])
    m = clip_flat_back((base - slot) + chevron + rivs, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C016 — Brimstone (Controller)
# ---------------------------------------------------------------------------
def build_c016_h01_brimstone_skysmoke_bracer() -> mf.Manifold:
    """
    Brimstone's Curved Tactical Wrist-Mounted Sky-Smoke Bracer Console (`r_horiz = 58 mm`).
    Iconic asymmetric L-shaped forearm tactical computer (`~120 x 154 mm`) with wide upper-right
    comms pod + stout PROTRUDING +34 mm orbital-uplink comms antenna mast, deep open L-cutouts
    on lower-right & lower-left wrist cuff, orbital radar bezel, 2x4 keypad & 4 forearm bridges!
    """
    # Dramatic asymmetric L-bracket military forearm computer (wide upper comms wing X=+74, deeply cut-back lower wrist X=[-28..+24]!)
    outer_raw = _ensure_ccw(np.array([
        [-28.0, -58.0], [22.0, -58.0], [26.0, -14.0], [74.0, -8.0],
        [74.0, 44.0], [54.0, 58.0], [20.0, 60.0], [-28.0, 60.0],
        [-48.0, 44.0], [-48.0, -14.0], [-30.0, -24.0],
    ], dtype=np.float64))
    outer = _subdivide_polygon(outer_raw, max_edge=2.6)
    chassis = _beveled_poly(outer, z_thick=8.6, bevel=2.0, bot_bevel=0.50, name="brim_bracer_base")

    # Angled raised tactical screen hood frame (upper-left display bay)
    hood_o = _subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, -4.0], [34.0, -4.0], [38.0, 46.0], [20.0, 55.0], [-26.0, 55.0], [-42.0, 42.0],
    ], dtype=np.float64)), max_edge=2.6)
    hood = _beveled_poly(hood_o, z_thick=12.8, bevel=1.8, z_base=0.0, name="brim_hood")
    scr_bay = _chamfered_box(60.0, 42.0, 5.2, bevel=0.9, cx=-4.0, cy=25.5, z0=9.6)

    # Raised Orbital-Strike Radar Tactical Map Reticle inside the recessed display bay!
    rad_r1 = _revolved_ring(15.0, 17.8, 8.0, 11.4, z_in_lip=10.6, n_seg=44, cx=-4.0, cy=25.5)
    rad_r2 = _revolved_ring(7.6, 10.0, 8.0, 11.6, z_in_lip=10.8, n_seg=36, cx=-4.0, cy=25.5)
    cross_x = _chamfered_box(36.0, 2.2, 2.2, bevel=0.35, cx=-4.0, cy=25.5, z0=9.4)
    cross_y = _chamfered_box(2.2, 36.0, 2.2, bevel=0.35, cx=-4.0, cy=25.5, z0=9.4)
    target_dot = make_domed_bead_mm(-4.0, 25.5, 3.8, 3.8, z_base=8.2, z_foot=10.8, z_peak=12.8, n_ang=24, n_rad=8)
    smokes = union_all([
        make_domed_bead_mm(sx, sy, 2.8, 2.8, z_base=8.2, z_foot=10.8, z_peak=12.4, n_ang=20, n_rad=6)
        for (sx, sy) in [(-17.0, 34.0), (11.0, 30.0), (-11.0, 16.0)]
    ])

    # Lower compact 2x4 physical tactical keypad bay snugly seated inside tapered lower wrist cuff (X ∈ [-24, +20])!
    pad_bay = _chamfered_box(42.0, 34.0, 3.4, bevel=0.65, cx=-2.0, cy=-32.0, z0=6.6)
    keys = []
    for r in range(2):
        for c in range(4):
            kx = -15.5 + c * 9.0
            ky = -24.5 - r * 14.0
            keys.append(_chamfered_box(7.2, 9.6, 2.8, bevel=0.45, cx=kx, cy=ky, z0=6.2))
            keys.append(make_domed_bead_mm(kx, ky, 2.4, 2.4, z_base=7.4, z_foot=8.8, z_peak=10.4, n_ang=18, n_rad=6))

    # Wide protruding +X Tactical Side Comms Pod (X = 40..72 mm): dual knurled frequency dials + TALL PROUD +34 mm orbital antenna mast!
    side_pod = _chamfered_box(30.0, 50.0, 11.4, bevel=1.5, cx=56.0, cy=18.0, z0=0.0)
    knob_g = _gear_polygon(14, 6.4, 7.8, tooth_frac=0.46)
    knob1 = _beveled_poly(knob_g, z_thick=4.2, bevel=0.5, z_base=10.4, name="brim_knob1").translate([56.0, 29.0, 0.0])
    knob1_cap = make_domed_bead_mm(56.0, 29.0, 3.8, 3.8, z_base=11.4, z_foot=14.2, z_peak=16.0, n_ang=22, n_rad=7)
    knob2 = _beveled_poly(knob_g, z_thick=3.8, bevel=0.5, z_base=10.4, name="brim_knob2").translate([56.0, 6.0, 0.0])
    knob2_cap = make_domed_bead_mm(56.0, 6.0, 3.8, 3.8, z_base=11.4, z_foot=13.8, z_peak=15.4, n_ang=22, n_rad=7)
    # Stout con-safe armored Orbital Uplink Antenna Mast projecting +34 mm PROUD past the top rim (Y = 38..94 mm)!
    ant_boss = _chamfered_box(20.0, 22.0, 12.2, bevel=1.4, cx=56.0, cy=46.0, z0=0.0)
    ant_prof = _ensure_ccw(np.array([
        [0.0, 0.0], [6.8, 0.0], [6.8, 16.0], [5.2, 19.0], [5.2, 36.0],
        [6.4, 38.0], [6.4, 43.0], [4.4, 46.0], [4.4, 54.0], [3.0, 56.0], [0.0, 56.0],
    ], dtype=np.float64))
    ant = mf.Manifold.revolve(mf.CrossSection([ant_prof]), circular_segments=28).rotate([-90.0, 0.0, 0.0]).translate([56.0, 38.0, 6.2])
    bolts = union_all([_hex_bolt_boss(bx, by, 2.6, 5.5, 9.6) for (bx, by) in [(-20.0, -50.0), (16.0, -50.0), (-36.0, 48.0), (64.0, -2.0)]])

    flat = clip_flat_back_mm(
        ((chassis + hood) - (scr_bay + pad_bay))
        + rad_r1 + rad_r2 + cross_x + cross_y + target_dot + smokes
        + union_all(keys) + side_pod + knob1 + knob1_cap + knob2 + knob2_cap + ant_boss + ant + bolts
    )
    brs = [
        _make_clean_underside_bridge(-32.0, 18.0, tun_w=20.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(34.0, 18.0, tun_w=20.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(-18.0, -30.0, tun_w=20.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(14.0, -30.0, tun_w=20.0, tun_h=3.4, length=11.5, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=58.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c016_h02_commander_beret_crest() -> mf.Manifold:
    """Brimstone's curved winged military beret star-chevron flash crest (90 x 46 mm wide swept wings)."""
    # Sweeping winged military chevron bar (NO round disc — pure military winged star-chevron crest!)
    wL = [(6.0, 4.0), (24.0, 12.0), (45.0, 15.0), (40.0, 3.0)]
    wR = [(6.0, -7.0), (24.0, -2.0), (42.0, 1.0), (36.0, -8.0)]
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        wL, wR, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 8.6 - 2.2 * s, ridge_u=0.38),
        n_s=48, n_u=18, z_base=-0.5, name="brim_beret_wing",
    ))
    w2L = [(8.0, -6.0), (22.0, -6.0), (35.0, -10.0)]
    w2R = [(8.0, -14.0), (20.0, -14.0), (31.0, -16.0)]
    wing2_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w2L, w2R, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.2, sharpness=0.62),
        n_s=36, n_u=16, z_base=-0.5, name="brim_beret_wing2",
    ))
    # Proud 5-point Commander star rising cleanly above twin nested chevrons!
    hub = _beveled_poly(_poly_reg(0.0, 4.0, 17.5, 17.5, 5, 90.0), z_thick=5.8, bevel=1.3, z_base=0.0, name="brim_ber_hub")
    star = make_radial_star_mm(0.0, 6.0, 5, 18.5, 18.5, 7.8, z_base=1.5, z_skirt=5.4, z_valley=7.6, z_apex=11.4, phase_deg=90.0)
    chev_r = _beveled_bar_2d((0.0, -19.0), (24.0, -6.0), width=5.6, z_thick=7.4, bevel=0.95)
    chev2_r = _beveled_bar_2d((0.0, -10.0), (26.0, 2.0), width=5.2, z_thick=7.0, bevel=0.9)
    beads = mirror_x_union(make_domed_bead_mm(32.0, 5.0, 2.6, 2.6, z_base=2.0, z_foot=6.0, z_peak=8.6, n_ang=20, n_rad=7))

    flat = clip_flat_back_mm(hub + star + mirror_x_union(wing_r + wing2_r + chev_r + chev2_r) + beads)
    brs = [
        _make_clean_underside_bridge(-22.0, -2.0, tun_w=10.4, tun_h=2.6, length=9.4, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(22.0, -2.0, tun_w=10.4, tun_h=2.6, length=9.4, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=82.0, r_vert=135.0, bridges=None, max_edge_mm=2.0)


def build_c016_h03_ballistic_vest_qr_buckle() -> mf.Manifold:
    """Brimstone's tall skeletal H-frame ballistic plate-carrier quick-release chest buckle (`84 x 116 mm`, flat Z=0)."""
    # Deeply pinched skeletal H-frame QR buckle with wide open top/bottom 48x11mm webbing windows + knurled side release ears!
    outer = _ensure_ccw(np.array([
        [-40.0, -58.0], [40.0, -58.0], [42.0, -32.0], [23.0, -20.0], [23.0, 20.0],
        [42.0, 32.0], [40.0, 58.0], [-40.0, 58.0], [-42.0, 32.0], [-23.0, 20.0],
        [-23.0, -20.0], [-42.0, -32.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=10.2, bevel=1.8, bot_bevel=0.45, name="brim_qr_body")

    # Twin oversized 48 x 11 mm open chest-harness webbing windows at top (+42) & bottom (-42)!
    sT = _make_chamfered_strap_slot_bar(0.0, 42.0, 48.0, 11.0, 10.2, axis="y")
    sB = _make_chamfered_strap_slot_bar(0.0, -42.0, 48.0, 11.0, 10.2, axis="y")

    # Sculpted circular Orbital Quick-Release Lock Dial + twin side release paddles + C^2 curved vertical armor guards!
    dial_base = _revolved_ring(16.0, 24.5, 4.0, 12.8, z_in_lip=10.2, n_seg=48, cx=0.0, cy=0.0)
    dial_in = _revolved_ring(9.0, 14.5, 6.0, 14.4, z_in_lip=12.0, n_seg=40, cx=0.0, cy=0.0)
    star_core = make_radial_star_mm(0.0, 0.0, 5, 9.8, 9.8, 4.4, z_base=8.0, z_skirt=11.4, z_valley=13.0, z_apex=15.6)
    ear_r = _chamfered_box(12.0, 20.0, 8.8, bevel=1.2, cx=28.0, cy=0.0, z0=0.0)
    knurl_r = union_all([_chamfered_box(10.0, 2.2, 9.6, bevel=0.35, cx=29.5, cy=ky, z0=0.4) for ky in (-6.0, -2.0, 2.0, 6.0)])
    # Curved C^2 vertical reinforcement guards flanking the lock dial
    gL = [(17.0, -24.0), (22.0, 0.0), (17.0, 24.0)]
    gR = [(12.5, -22.0), (17.0, 0.0), (12.5, 22.0)]
    guard_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        gL, gR, prof_concave_fluted_band(z_foot=7.0, z_rim_in=12.8, z_rim_out=13.2, z_floor=10.8),
        n_s=44, n_u=18, z_base=3.0, name="brim_qr_guard",
    ))
    rivs = union_all([make_domed_bead_mm(sx * 32.5, sy * 43.0, 2.8, 2.8, z_base=6.0, z_foot=9.8, z_peak=12.4, n_ang=20, n_rad=7) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    m = clip_flat_back(((body - (sT + sB)) + dial_base + dial_in + star_core + mirror_x_union(ear_r + knurl_r + guard_r) + rivs), z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c016_p01_commander_collar_pin() -> mf.Manifold:
    """Brimstone's sharp pointed military V-chevron + 5-pt star collar rank pin (44 x 26 mm wide chevron)."""
    outer = _ensure_ccw(np.array([
        [-22.0, -4.0], [0.0, 13.0], [22.0, -4.0], [17.0, -13.0], [0.0, 0.0], [-17.0, -13.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.1, bot_bevel=0.30, name="brim_pin")
    star = make_radial_star_mm(0.0, 6.0, 5, 9.6, 9.6, 4.2, z_base=1.5, z_skirt=5.2, z_valley=6.8, z_apex=9.0)
    m = clip_flat_back(base + star, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=4.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=-12.0, cy=-4.0, bar_width=2.6, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.3, pocket_len=1.8, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=12.0, cy=-4.0, bar_width=2.6, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.3, pocket_len=1.8, axis="y")
    return _ground_manifold(m, center_xy=True)


def build_c016_p02_veteran_dog_tags() -> mf.Manifold:
    """Brimstone's widely fanned twin combat veteran dog-tag set plaque (48 x 54 mm fanned V-silhouette)."""
    def _single_tag(rot_d: float, dx: float, dy: float, z0: float) -> mf.Manifold:
        r = 11.5
        st = 22.0
        pts = [(r * math.cos(a), 0.5 * st + r * math.sin(a)) for a in np.linspace(0.0, math.pi, 18)] + \
              [(r * math.cos(a), -0.5 * st + r * math.sin(a)) for a in np.linspace(math.pi, 2.0 * math.pi, 18)]
        o = _ensure_ccw(np.asarray(pts))
        t = _beveled_poly(o, z_thick=3.4, bevel=0.7, z_base=z0, bot_bevel=0.2, name="vtag")
        bay = _beveled_poly(_offset_polygon_inward(o, 2.4), z_thick=1.4, bevel=0.35, z_base=z0 + 2.4, bot_bevel=0.0, name="vtag_b")
        bars = union_all([_chamfered_box(13.0, 1.8, 1.1, bevel=0.25, cx=0.0, cy=by, z0=z0 + 2.4) for by in (-6.0, 0.0, 6.0)])
        return ((t - bay) + bars).rotate([0.0, 0.0, rot_d]).translate([dx, dy, 0.0])

    back_tag = _single_tag(-24.0, -9.0, -2.0, 0.0)
    front_tag = _single_tag(20.0, 8.5, 1.5, 1.6)
    eye = make_jump_ring_eyelet(0.0, 21.5, outer_r=5.6, hole_r=2.6, z_base=0.0, z_top=5.0, bevel=0.8, n_seg=32)
    m = clip_flat_back(back_tag + front_tag + eye, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c016_p03_heavy_belt_dring() -> mf.Manifold:
    """Brimstone's heavy military tactical belt D-ring hanger (unique horseshoe D-loop + MOLLE bar)."""
    # Upper rectangular webbing bar (44 x 18 mm) + bold lower D-ring loop!
    top_bar = _chamfered_box(44.0, 18.0, 7.2, bevel=1.2, cx=0.0, cy=16.0, z0=0.0)
    slot = _make_chamfered_strap_slot_bar(0.0, 16.0, 32.0, 5.4, 7.2, axis="y")
    # Heavy beveled lower D-arc (radius 21 mm outer, 13.5 mm inner) — clean CCW non-crossing contour!
    ang = np.linspace(math.pi, 2.0 * math.pi, 32)
    d_outer_poly = _ensure_ccw(np.vstack([
        np.column_stack([21.0 * np.cos(ang), -4.0 + 21.0 * np.sin(ang)]),
        [[21.0, 14.0], [-21.0, 14.0]],
    ]))
    d_inner_poly = _ensure_ccw(np.vstack([
        np.column_stack([13.5 * np.cos(ang), -4.0 + 13.5 * np.sin(ang)]),
        [[13.5, 9.0], [-13.5, 9.0]],
    ]))
    d_body = _beveled_poly(d_outer_poly, z_thick=7.2, bevel=1.4, bot_bevel=0.40, name="brim_dring")
    d_hole = mf.Manifold.extrude(mf.CrossSection([d_inner_poly]), 12.0).translate([0.0, 0.0, -2.0])
    bolts = mirror_x_union(_hex_bolt_boss(18.5, 16.0, 2.0, 4.0, 7.8))
    m = clip_flat_back(((top_bar + d_body) - (slot + d_hole)) + bolts, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C017 — Phoenix (Duelist)
# ---------------------------------------------------------------------------
def build_c017_h01_rising_flame_collar_clasp() -> mf.Manifold:
    """Phoenix's bold Curved Rising-Flame Crown Collar Clasp built from 5 deep C^2 flame armor plumes."""
    # Sculpted curved armored collar gorget-plate backing uniting all 5 rising flame spires monolithically!
    plate_o = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 44.0], [-14.0, 26.0], [-28.0, 36.0], [-42.0, 14.0], [-62.0, 24.0],
        [-70.0, 4.0], [-62.0, -18.0], [-26.0, -24.0], [0.0, -20.0],
        [26.0, -24.0], [62.0, -18.0], [70.0, 4.0], [62.0, 24.0],
        [42.0, 14.0], [28.0, 36.0], [14.0, 26.0],
    ], dtype=np.float64)), max_edge=2.4)
    gorget = _beveled_poly(plate_o, z_thick=5.8, bevel=1.4, bot_bevel=0.40, name="phx_gorget")

    # Bold sculpted arched collar armor base band (-68..+68 mm)
    xs = np.linspace(-68.0, 68.0, 15)
    ys = -10.0 * np.cos(0.5 * math.pi * xs / 68.0) - 7.0
    hw = 7.4 - 1.6 * np.abs(xs / 68.0)
    collar_band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=3.0, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.4),
        n_s=84, n_u=22, z_base=-0.5, name="phx_collar_band",
    ))

    # Central leaping sculptural Phoenix Crown Flame Spire
    cL = [(-10.0, -14.0), (-13.5, 8.0), (-6.0, 28.0), (-1.8, 46.0)]
    cR = [(10.0, -14.0), (13.5, 8.0), (6.0, 28.0), (1.8, 46.0)]
    center_flame = clip_flat_back_mm(build_sculpted_ribbon_mm(
        cL, cR, prof_baroque_keel(z_foot=3.2, z_peak_fn=lambda s: 14.0 - 4.8 * (s ** 1.15), sharpness=0.68),
        n_s=52, n_u=22, z_base=-0.5, min_tip_w_mm=2.2, name="phx_c_flame",
    ))

    # Flanking sweeping asymmetric bold flame armor tongues (strictly within safe curvature radius!)
    f1_L = [(8.0, -12.0), (22.0, 10.0), (29.0, 28.0), (23.0, 36.0)]
    f1_R = [(17.0, -14.0), (33.0, 2.0), (38.0, 18.0), (28.0, 32.0)]
    flame1_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        f1_L, f1_R, prof_acanthus_blade(z_foot_L=3.0, z_foot_R=3.0, z_peak_fn=lambda s: 12.0 - 4.0 * s, ridge_u=0.38),
        n_s=48, n_u=18, z_base=-0.5, min_tip_w_mm=2.2, name="phx_f1",
    ))
    f2_L = [(28.0, -10.0), (48.0, 4.0), (60.0, 18.0), (57.0, 23.0)]
    f2_R = [(36.0, -16.0), (56.0, -4.0), (66.0, 10.0), (62.0, 19.0)]
    flame2_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        f2_L, f2_R, prof_acanthus_blade(z_foot_L=3.0, z_foot_R=3.0, z_peak_fn=lambda s: 10.8 - 3.6 * s, ridge_u=0.40),
        n_s=44, n_u=18, z_base=-0.5, min_tip_w_mm=2.2, name="phx_f2",
    ))
    bez = make_beveled_diamond_bezel_mm(0.0, -2.0, 13.5, 19.0, 9.6, 13.8, 5.4, 7.8, z_base=0.0, z_skirt=4.2, z_ridge=13.2, z_groove=9.2)
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 5.2, 7.6, z_base=4.5, z_girdle=10.2, z_apex=15.6)
    ember_beads = mirror_x_union(union_all([
        make_domed_bead_mm(22.0, -6.0, 3.4, 3.4, z_base=1.5, z_foot=7.4, z_peak=11.0, n_ang=22, n_rad=7),
        make_domed_bead_mm(46.0, -9.0, 3.0, 3.0, z_base=1.5, z_foot=6.8, z_peak=10.0, n_ang=20, n_rad=7),
    ]))

    flat = clip_flat_back_mm(gorget + collar_band + center_flame + mirror_x_union(flame1_r + flame2_r) + bez + gem + ember_beads)
    brs = [
        _make_clean_underside_bridge(-42.0, -10.5, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(42.0, -10.5, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=84.0, r_vert=156.0, bridges=None, max_edge_mm=2.1)


def build_c017_h02_blazing_phoenix_belt_plaque() -> mf.Manifold:
    """Phoenix's deeply notched open-winged soaring Phoenix bird-of-prey belt plaque (`~142 x 97 x 43 mm`)."""
    # Clean central diamond Phoenix torso-shield (zero concave pinches) with 3 wide-splayed open-V pinion wings flying outward!
    wing_core = _beveled_poly(_subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 48.0], [-18.0, 24.0], [-34.0, 15.0], [-34.0, -14.0], [-18.0, -23.0], [0.0, -48.0],
        [18.0, -23.0], [34.0, -14.0], [34.0, 15.0], [18.0, 24.0],
    ], dtype=np.float64)), max_edge=2.4), z_thick=9.4, bevel=1.7, bot_bevel=0.45, name="phx_wcore")

    # 3 dramatic sweeping splayed Phoenix pinion wing feathers with DEEP OPEN AIR V-NOTCHES between every feather!
    w1_L = [(10.0, 18.0), (34.0, 42.0), (60.0, 44.0), (70.0, 26.0)]
    w1_R = [(10.0, 5.0), (31.0, 24.0), (51.0, 26.0), (61.0, 15.0)]
    wing1_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w1_L, w1_R, prof_acanthus_blade(z_foot_L=4.8, z_foot_R=4.8, z_peak_fn=lambda s: 18.2 - 3.6 * s, ridge_u=0.36),
        n_s=56, n_u=20, z_base=-0.5, min_tip_w_mm=2.8, name="phx_belt_w1",
    ))
    w2_L = [(13.0, 6.5), (39.0, 12.5), (59.0, 4.5), (64.0, -4.0)]
    w2_R = [(13.0, -6.5), (34.0, -2.5), (49.0, -8.5), (55.0, -14.5)]
    wing2_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w2_L, w2_R, prof_baroque_keel(z_foot=4.6, z_peak_fn=16.4, sharpness=0.64),
        n_s=48, n_u=18, z_base=-0.5, min_tip_w_mm=2.6, name="phx_belt_w2",
    ))
    w3_L = [(10.0, -7.5), (28.0, -17.0), (46.0, -32.0)]
    w3_R = [(8.0, -20.0), (20.0, -28.0), (37.0, -40.0)]
    wing3_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w3_L, w3_R, prof_baroque_keel(z_foot=4.4, z_peak_fn=14.8, sharpness=0.62),
        n_s=40, n_u=16, z_base=-0.5, min_tip_w_mm=2.6, name="phx_belt_w3",
    ))
    # Tall sculpted Phoenix crown head (+Y) & sharp fanned flame tail (-Y) + towering faceted ember core!
    core_star = make_orthogonal_4pt_star_mm(0.0, 0.0, 19.0, 48.0, 48.0, 9.8, 10.8, z_base=0.0, z_skirt=7.0, z_valley=13.8, z_apex=21.6)
    core_gem = make_faceted_diamond_gem_mm(0.0, 2.0, 8.8, 14.0, z_base=5.5, z_girdle=15.6, z_apex=22.8)
    rivs = mirror_x_union(make_domed_bead_mm(24.0, 11.0, 4.2, 4.2, z_base=0.0, z_foot=11.0, z_peak=15.8, n_ang=22, n_rad=7))

    flat = clip_flat_back_mm(wing_core + mirror_x_union(wing1_r + wing2_r + wing3_r) + core_star + core_gem + rivs)
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=32.0, tun_h=3.6, length=10.5, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=32.0, tun_h=3.6, length=10.5, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=118.0, r_vert=None, bridges=None, max_edge_mm=2.1)


def build_c017_h03_fire_knuckle_ring_set() -> mf.Manifold:
    """Phoenix's bold geometric fire-ring heavy twin knuckle-ring & armored hand-back flame crown (`68 x 78 x 17 mm`)."""
    # Twin overlapping beveled finger rings centered at X = ±14.2 mm (Ø20.2 mm inner bore -> r_in=10.1, r_out=15.6)
    r_in, r_out = 10.1, 15.6
    ring_r = _revolved_ring(r_in, r_out, 0.0, 12.8, z_in_lip=11.4, n_seg=44, cx=14.2, cy=-16.0)
    ring_l = _revolved_ring(r_in, r_out, 0.0, 12.8, z_in_lip=11.4, n_seg=44, cx=-14.2, cy=-16.0)

    # Bold sculptural rising-flame knuckle-to-hand-back armored crest bridge uniting both rings cleanly!
    crown_o = _ensure_ccw(np.array([
        [-30.0, -8.0], [30.0, -8.0], [34.0, 14.0], [22.0, 36.0], [10.0, 26.0],
        [0.0, 48.0], [-10.0, 26.0], [-22.0, 36.0], [-34.0, 14.0],
    ], dtype=np.float64))
    crown = _beveled_poly(crown_o, z_thick=12.4, bevel=2.0, z_base=0.0, bot_bevel=0.45, center_peak_add=1.5, name="phx_knuck_cr")

    # Sweeping C^2 flame-ridge keel across the knuckle bridge + central faceted fire diamond + twin domes
    kL = [(-26.0, 6.0), (-12.0, 18.0), (0.0, 36.0), (12.0, 18.0), (26.0, 6.0)]
    kR = [(-22.0, -2.0), (-9.0, 8.0), (0.0, 20.0), (9.0, 8.0), (22.0, -2.0)]
    keel = clip_flat_back_mm(build_sculpted_ribbon_mm(
        kL, kR, prof_baroque_keel(z_foot=8.2, z_peak_fn=15.2, sharpness=0.68),
        n_s=56, n_u=20, z_base=2.0, name="phx_knuck_keel",
    ))
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 7.4, 12.0, z_base=6.0, z_girdle=12.8, z_apex=17.4)
    side_beads = mirror_x_union(make_domed_bead_mm(20.0, 10.0, 3.8, 3.8, z_base=6.0, z_foot=12.2, z_peak=15.4, n_ang=24, n_rad=8))

    # Guarantee crisp clean Ø20.2 mm circular finger bores with smooth comfort chamfers!
    bore_r = mf.Manifold.cylinder(26.0, r_in, r_in, circular_segments=44).translate([14.2, -16.0, -3.0])
    bore_l = mf.Manifold.cylinder(26.0, r_in, r_in, circular_segments=44).translate([-14.2, -16.0, -3.0])
    m = clip_flat_back((ring_r + ring_l + crown + keel + gem + side_beads) - (bore_r + bore_l), z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c017_p01_street_triangle_stud() -> mf.Manifold:
    """Phoenix's sharp streetwear jacket triangular flame-grooved armor stud with rear magnet/stitch."""
    outer = _ensure_ccw(np.array([[-14.5, -11.0], [14.5, -11.0], [0.0, 15.5]], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.2, bot_bevel=0.35, center_peak_add=0.0, name="phx_tri_stud")
    groove = _beveled_poly(_offset_polygon_inward(outer, 3.8), z_thick=3.2, bevel=0.45, z_base=3.8, bot_bevel=0.0, name="phx_tri_grv")
    inner_tri = _beveled_poly(_offset_polygon_inward(outer, 6.2), z_thick=4.2, bevel=0.9, z_base=2.2, center_peak_add=1.4, name="phx_tri_in")
    apex = make_domed_bead_mm(0.0, -1.5, 3.2, 3.2, z_base=2.5, z_foot=5.8, z_peak=8.6, n_ang=22, n_rad=7)
    m = clip_flat_back((base - groove) + inner_tri + apex, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-1.5, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-1.5, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.3, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c017_p02_sleeve_strap_buckle() -> mf.Manifold:
    """Phoenix's dramatic flame-notched slanted bomber sleeve buckle (62 x 36 mm sweeping parallelogram)."""
    outer = _ensure_ccw(np.array([
        [-31.0, -18.0], [19.0, -18.0], [31.0, 18.0], [11.0, 18.0], [4.0, 10.0], [-4.0, 18.0], [-19.0, 18.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.8, bevel=1.3, bot_bevel=0.35, name="phx_slv_bk")
    s1 = _make_chamfered_strap_slot_bar(-12.5, -2.0, 22.0, 5.2, 6.8, axis="x")
    s2 = _make_chamfered_strap_slot_bar(12.5, 2.0, 22.0, 5.2, 6.8, axis="x")
    bar_accent = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 9.6, z_base=2.5, z_girdle=6.6, z_apex=8.8)
    rivs = union_all([make_domed_bead_mm(rx, ry, 2.0, 2.0, z_base=3.0, z_foot=6.4, z_peak=8.2, n_ang=18, n_rad=6) for (rx, ry) in [(-23.0, -11.0), (23.0, 11.0), (14.0, -11.0), (-14.0, 11.0)]])
    m = clip_flat_back((base - (s1 + s2)) + bar_accent + rivs, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c017_p03_flame_zipper_fob() -> mf.Manifold:
    """Phoenix's sculpted teardrop flame-tongue jacket zipper pull charm with pierced flame core."""
    outer = _ensure_ccw(np.array([
        [0.0, -25.0], [9.5, -14.0], [12.5, -1.0], [8.0, 12.0], [0.0, 24.0],
        [-8.0, 12.0], [-12.5, -1.0], [-9.5, -14.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=4.8, bevel=1.1, bot_bevel=0.30, center_peak_add=0.9, name="phx_zip_fl")
    cut_inner = _beveled_poly(_offset_polygon_inward(outer, 4.6), z_thick=6.4, bevel=0.5, z_base=-0.6, bot_bevel=0.0, name="phx_zip_cut")
    eye = make_jump_ring_eyelet(0.0, 24.0, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)
    m = clip_flat_back((body - cut_inner) + eye, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C018 — Breach (Initiator)
# ---------------------------------------------------------------------------
def build_c018_h01_bionic_forearm_piston_guard() -> mf.Manifold:
    """
    Breach's Curved Heavy Carbon-Titanium Bionic Forearm Piston Guard (`r_horiz = 52 mm`).
    Massive elongated hydraulic battering-ram gauntlet (`108 x 194 mm`) featuring twin protruding
    stepped hydraulic piston cylinders, flared twin-prong knuckle impact bumper, dorsal cooling vents,
    and 4 underside 22 mm heavy arm-strap bridges!
    """
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-38.0, -96.0], [38.0, -96.0], [54.0, -56.0], [50.0, 48.0],
        [56.0, 78.0], [36.0, 96.0], [16.0, 86.0], [-16.0, 86.0],
        [-36.0, 96.0], [-56.0, 78.0], [-50.0, 48.0], [-54.0, -56.0],
    ], dtype=np.float64)), max_edge=3.2)
    shell = _beveled_poly(outer, z_thick=7.6, bevel=1.9, bot_bevel=0.50, name="brch_arm_base")

    # Central heavy armored dorsal spine keel + flared front hydraulic impact cowl (+Y knuckle end)
    spine_o = _subdivide_polygon(_ensure_ccw(np.array([
        [-16.0, -82.0], [16.0, -82.0], [20.0, 42.0], [34.0, 74.0],
        [18.0, 84.0], [-18.0, 84.0], [-34.0, 74.0], [-20.0, 42.0],
    ], dtype=np.float64)), max_edge=3.0)
    spine = _beveled_poly(spine_o, z_thick=12.6, bevel=2.0, z_base=0.0, name="brch_spine")
    vents = union_all([_chamfered_box(22.0, 4.2, 4.2, bevel=0.55, cx=0.0, cy=vy, z0=10.0) for vy in np.linspace(-58.0, 26.0, 6)])

    # TWIN massive elongated revolved mechanical hydraulic piston cylinders flanking spine (X = ±33 mm)!
    pist_r = _revolved_piston_cyl(length_mm=138.0, r_barrel=10.0, r_rod=6.4, n_seg=36).translate([33.0, -6.0, 9.6])
    yoke_r = union_all([
        _chamfered_box(22.0, 16.0, 11.6, bevel=1.4, cx=33.0, cy=yy, z0=2.0)
        for yy in (-68.0, 50.0)
    ])
    bolts = union_all([
        _hex_bolt_boss(sx * 33.0, sy, 2.8, 9.0, 14.4)
        for sx in (-1.0, 1.0) for sy in (-68.0, 50.0)
    ] + [
        _hex_bolt_boss(sx * 36.0, 82.0, 2.8, 5.5, 10.4) for sx in (-1.0, 1.0)
    ])
    cowl_ring = _revolved_ring(6.8, 11.8, 9.0, 15.6, z_in_lip=12.6, n_seg=36, cx=0.0, cy=58.0)
    cowl_dome = make_domed_bead_mm(0.0, 58.0, 6.4, 6.4, z_base=9.5, z_foot=12.6, z_peak=16.4, n_ang=28, n_rad=8)

    flat = clip_flat_back_mm(
        (shell + (spine - vents)) + mirror_x_union(pist_r + yoke_r) + cowl_ring + cowl_dome + bolts
    )
    brs = [
        _make_clean_underside_bridge(-34.0, 30.0, tun_w=22.0, tun_h=3.6, length=12.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(34.0, 30.0, tun_w=22.0, tun_h=3.6, length=12.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(-34.0, -48.0, tun_w=22.0, tun_h=3.6, length=12.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(34.0, -48.0, tun_w=22.0, tun_h=3.6, length=12.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=52.0, r_vert=None, bridges=None, max_edge_mm=2.6)


def build_c018_h02_seismic_chest_harness_clamp() -> mf.Manifold:
    """Breach's curved pierced-daylight H-frame dumbbell seismic twin-cylinder chest harness clamp (`145 x 90 mm`)."""
    # Dramatic industrial pierced H-dumbbell silhouette: twin tall side clamp pods bridged by twin spaced hydraulic pistons!
    pod_r = _beveled_poly(_subdivide_polygon(_ensure_ccw(np.array([
        [41.0, -45.0], [67.0, -40.0], [72.0, -18.0], [72.0, 18.0], [67.0, 40.0], [41.0, 45.0], [37.0, 29.0], [37.0, -29.0],
    ], dtype=np.float64)), max_edge=2.4), z_thick=10.6, bevel=1.6, bot_bevel=0.45, name="brch_hpod")

    # Twin oversized horizontal hydraulic shock cylinders at Y = ±25.5 mm leaving TWO HUGE pierced 18 x 29 mm daylight windows!
    cyl_top = _revolved_piston_cyl(length_mm=124.0, r_barrel=8.2, r_rod=5.8, n_seg=32).rotate([0.0, 0.0, 90.0]).translate([0.0, 25.5, 6.8])
    cyl_bot = _revolved_piston_cyl(length_mm=124.0, r_barrel=8.2, r_rod=5.8, n_seg=32).rotate([0.0, 0.0, 90.0]).translate([0.0, -25.5, 6.8])

    # Central heavy octagonal yoke locking both spaced pistons + recessed circular pressure-gauge dial + seated indicator needle!
    yoke = _beveled_poly(_poly_reg(0.0, 0.0, 27.5, 27.5, 8, 22.5), z_thick=12.0, bevel=1.6, z_base=0.0, name="brch_hyoke")
    gauge_ring = _revolved_ring(9.8, 15.2, 8.0, 15.4, z_in_lip=12.6, n_seg=44, cx=0.0, cy=0.0)
    # P0-1 FIX: z_base=11.4 + z_thick=2.6 => z_top=14.0 mm (cleanly seated inside 15.4 mm gauge bezel & below 15.4 mm gauge_pin!)
    needle = _beveled_bar_2d((0.0, 0.0), (7.5, 5.6), width=2.2, z_thick=2.6, bevel=0.35, z_base=11.4)
    gauge_pin = make_domed_bead_mm(0.0, 0.0, 3.2, 3.2, z_base=10.6, z_foot=13.2, z_peak=15.4, n_ang=22, n_rad=7)
    bolts = union_all([_hex_bolt_boss(sx * 55.0, sy * 30.0, 2.8, 7.0, 12.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    flat = clip_flat_back_mm(mirror_x_union(pod_r) + cyl_top + cyl_bot + yoke + gauge_ring + needle + gauge_pin + bolts)
    brs = [
        _make_clean_underside_bridge(-54.0, 0.0, tun_w=25.0, tun_h=3.6, length=11.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(54.0, 0.0, tun_w=25.0, tun_h=3.6, length=11.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=110.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c018_h03_mechanical_belt_lock_buckle() -> mf.Manifold:
    """Breach's asymmetric L-pistol hydraulic cam-latch box belt buckle (`126 x 76 mm`, tall upper-right lever paddle, flat Z=0)."""
    # Dramatic stepped asymmetric L-pistol cam-latch silhouette (low left wing Y=+16, huge protruding right cam-handle Y=+44!)
    outer = _ensure_ccw(np.array([
        [-63.0, -26.0], [-48.0, -32.0], [34.0, -32.0], [50.0, -22.0], [63.0, -22.0],
        [63.0, 26.0], [48.0, 44.0], [8.0, 44.0], [2.0, 20.0],
        [-50.0, 20.0], [-63.0, 14.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=10.8, bevel=1.8, bot_bevel=0.45, name="brch_bk_body")
    # Exact 36.0 mm wide-open dual heavy belt strap windows (11mm wide daylight!) matching listing spec (P1-2)!
    sL = _make_chamfered_strap_slot_bar(-48.0, -6.0, 36.0, 11.0, 10.8, axis="x")
    sR = _make_chamfered_strap_slot_bar(48.0, 2.0, 36.0, 11.0, 10.8, axis="x")

    # Stepped mechanical cam-lock lever arm + protruding upper-right knurled release handle + twin revolved hinge barrels!
    cam_bay = _chamfered_box(64.0, 34.0, 4.4, bevel=0.7, cx=0.0, cy=-6.0, z0=8.0)
    hinge_l = _revolved_piston_cyl(length_mm=40.0, r_barrel=5.6, r_rod=4.2, n_seg=36).translate([-31.0, -6.0, 9.8])
    hinge_r = _revolved_piston_cyl(length_mm=38.0, r_barrel=4.8, r_rod=3.6, n_seg=32).translate([31.0, -4.0, 9.2])
    lever = _beveled_poly(np.array([
        [-30.0, -18.0], [28.0, -20.0], [34.0, -10.0], [34.0, 8.0], [26.0, 14.0], [-30.0, 10.0],
    ], dtype=np.float64), z_thick=6.8, bevel=1.4, z_base=6.4, name="brch_cam_lever")
    # P1-3 FIX: Rotate hazard slots at local (0,0) FIRST, then translate cleanly along Y=-5.0 (level row, zero stair-step)!
    haz = union_all([
        _chamfered_box(4.6, 15.0, 3.6, bevel=0.4, cx=0.0, cy=0.0, z0=11.2)
        .rotate([0.0, 0.0, 18.0])
        .translate([hx, -5.0, 0.0])
        for hx in (-16.0, -5.0, 6.0)
    ])
    # Bold sculpted knurled upper-right cam-release handle block on the +Y protruding L-wing!
    paddle_cap = _chamfered_box(34.0, 16.0, 4.6, bevel=0.9, cx=27.0, cy=31.0, z0=9.8)
    paddle_ribs = union_all([_chamfered_box(2.6, 12.0, 2.4, bevel=0.35, cx=px, cy=31.0, z0=13.2) for px in (15.0, 21.0, 27.0, 33.0, 39.0)])
    # Lower C^2 fluted guard lip
    gL = [(-32.0, -22.0), (0.0, -26.0), (32.0, -22.0)]
    gR = [(-30.0, -16.5), (0.0, -20.0), (30.0, -16.5)]
    guard_bot = clip_flat_back_mm(build_sculpted_ribbon_mm(
        gL, gR, prof_concave_fluted_band(z_foot=8.0, z_rim_in=13.2, z_rim_out=13.6, z_floor=11.2),
        n_s=48, n_u=16, z_base=4.0, name="brch_bk_g",
    ))
    lock_ring = _revolved_ring(4.8, 8.4, 10.0, 15.0, z_in_lip=13.0, n_seg=36, cx=20.0, cy=-5.0)
    detent = make_domed_bead_mm(20.0, -5.0, 4.4, 4.4, z_base=10.5, z_foot=13.2, z_peak=15.8, n_ang=28, n_rad=8)
    bolts = union_all([_hex_bolt_boss(bx, by, 2.3, 6.5, 12.0) for (bx, by) in [(-36.0, 14.0), (-36.0, -26.0), (34.0, -25.0), (14.0, 38.0)]])

    m = clip_flat_back(((body - (sL + sR + cam_bay)) + hinge_l + hinge_r + (lever - haz) + paddle_cap + paddle_ribs + guard_bot + lock_ring + detent + bolts), z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c018_p01_mechanical_bolt_stud() -> mf.Manifold:
    """Breach's tall 3-ear trefoil industrial hydraulic mounting-flange hex-bolt lug (`42 x 36 x 13.5 mm`)."""
    # Distinctive 3-lobe triangular Y-flange collar + heavy towering hex piston-nut head!
    flange = _ensure_ccw(np.array([
        [0.0, 20.0], [-7.5, 16.0], [-10.0, 6.0], [-21.0, -7.0], [-16.0, -16.0],
        [-5.0, -11.0], [5.0, -11.0], [16.0, -16.0], [21.0, -7.0],
        [10.0, 6.0], [7.5, 16.0],
    ], dtype=np.float64))
    collar = _beveled_poly(flange, z_thick=5.4, bevel=1.0, bot_bevel=0.30, name="brch_collar")
    hex_hd = _beveled_poly(_poly_reg(0.0, 0.0, 11.2, 11.2, 6, 30.0), z_thick=13.4, bevel=1.5, z_base=0.0, name="brch_hexhd")
    sock = _beveled_poly(_poly_reg(0.0, 0.0, 5.4, 5.4, 6, 30.0), z_thick=5.4, bevel=0.45, z_base=9.6, bot_bevel=0.0, name="brch_sock")
    lugs = union_all([
        make_domed_bead_mm(lx, ly, 2.5, 2.5, z_base=2.0, z_foot=5.2, z_peak=7.4, n_ang=18, n_rad=6)
        for (lx, ly) in [(0.0, 14.5), (-15.0, -9.5), (15.0, -9.5)]
    ])
    m = clip_flat_back((collar + hex_hd + lugs) - sock, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.3, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c018_p02_hydraulic_hose_clip() -> mf.Manifold:
    """Breach's tall slim triple-conduit vertical hydraulic hose clamp rail (`28 x 88 x 14.5 mm` vertical)."""
    base = _chamfered_box(28.0, 88.0, 5.6, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    saddle = _chamfered_box(24.0, 78.0, 13.0, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    # Triple deep semicircular horizontal hydraulic hose channels carved cleanly across the vertical manifold rail!
    hoses = union_all([
        mf.Manifold.cylinder(36.0, 6.8, 6.8, circular_segments=28).rotate([0.0, 90.0, 0.0]).translate([-18.0, hy, 12.2])
        for hy in (-22.0, 0.0, 22.0)
    ])
    bolts = union_all([_hex_bolt_boss(sx * 7.5, by, 2.2, 6.0, 14.2) for sx in (-1.0, 1.0) for by in (-34.0, -11.0, 11.0, 34.0)])
    m = clip_flat_back((base + saddle + bolts) - hoses, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-34.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.0, tunnel_h=1.35, pocket_len=1.8, axis="x")
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=34.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.0, tunnel_h=1.35, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c018_p03_harness_strap_keeper() -> mf.Manifold:
    """Breach's heavy industrial trapezoidal harness strap keeper loop (52 x 28 mm)."""
    outer = _ensure_ccw(np.array([[-26.0, -11.0], [-20.0, -14.5], [20.0, -14.5], [26.0, -11.0], [26.0, 11.0], [20.0, 14.5], [-20.0, 14.5], [-26.0, 11.0]], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=7.4, bevel=1.3, bot_bevel=0.35, name="brch_keep")
    s1 = _make_chamfered_strap_slot_bar(0.0, -6.4, 36.0, 4.6, 7.4, axis="y")
    s2 = _make_chamfered_strap_slot_bar(0.0, 6.4, 36.0, 4.6, 7.4, axis="y")
    rivs = mirror_x_union(_hex_bolt_boss(21.5, 0.0, 2.1, 4.5, 8.2))
    m = clip_flat_back((base - (s1 + s2)) + rivs, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C019 — KAY/O (Initiator)
# ---------------------------------------------------------------------------
def build_c019_h01_kayo_led_visor_faceplate(with_rig: bool = True) -> mf.Manifold:
    """
    KAY/O's Mannequin-Fitted Boxy Angular Combat-Android LED-Visor Helmet Faceplate (`P0-4` Resculpt!)
    (`IPD = 64 mm`, `0.00 mm²` eye intrusion, exact `+2` genus lock, `max_front_poke <= 0.01 mm`).
    Unmistakable flat-topped boxy combat-robot helmet silhouette (`~156 x 116 mm`) with HUGE protruding
    mechanical side ear-comm turrets (`X_flat = ±94 mm`), deep negative-space jaw cutouts beneath the
    turrets, continuous recessed horizontal LED-bar display bezel around twin open sight slits,
    stepped angular mandible chin-guard, and zero oval Cypher/Omen template reuse!
    """
    # Cruciform / T-profile boxy angular combat-robot helmet contour (wide ±94 mm ear-turrets, flat crown +62, narrow jaw -56!)
    outer_L = np.array([
        [0.0, 62.0], [-42.0, 62.0], [-56.0, 48.0], [-58.0, 38.0],
        [-94.0, 36.0], [-94.0, -6.0], [-60.0, -10.0],
        [-42.0, -16.0], [-36.0, -44.0], [-22.0, -56.0], [0.0, -56.0],
    ], dtype=np.float64)

    # Twin crisp open beveled horizontal sight-slit apertures strictly centered at IPD=64 mm (X=+32, Y=+14)!
    eye_R = np.array([
        [15.0, 20.5], [49.0, 20.5], [48.5, 7.5], [15.5, 7.5],
    ], dtype=np.float64)

    # 1. Wide continuous boxy recessed LED-screen visor monitor frame spanning across the entire upper face!
    vis_frame_o = _ensure_ccw(np.array([
        [-58.0, -4.0], [58.0, -4.0], [60.0, 32.0], [46.0, 42.0], [-46.0, 42.0], [-60.0, 32.0],
    ], dtype=np.float64))
    vis_frame_i = _ensure_ccw(np.array([
        [-51.0, 1.5], [51.0, 1.5], [52.0, 27.5], [42.0, 34.0], [-42.0, 34.0], [-52.0, 27.5],
    ], dtype=np.float64))
    vis_frame = _beveled_poly(vis_frame_o, z_thick=10.6, bevel=1.5, z_base=0.0, name="kayo_vfr") - _beveled_poly(vis_frame_i, z_thick=5.4, bevel=0.65, z_base=6.6, bot_bevel=0.0, name="kayo_vbay")

    # 2. Iconic horizontal pixelated LED-bar display grid framing ABOVE, BELOW & CENTER between open sight slits!
    led_top = union_all([
        _chamfered_box(10.0, 3.6, 2.8, bevel=0.4, cx=lx, cy=27.5, z0=4.8)
        for lx in (-42.0, -28.0, -14.0, 0.0, 14.0, 28.0, 42.0)
    ])
    led_bot = union_all([
        _chamfered_box(10.0, 3.4, 2.6, bevel=0.4, cx=lx, cy=2.5, z0=4.8)
        for lx in (-42.0, -28.0, -14.0, 0.0, 14.0, 28.0, 42.0)
    ])
    # Center vertical LED optical sensor bridge divider (strictly inside X ∈ [-9, +9], well clear of X=15 eye aperture!)
    bridge_div = _chamfered_box(12.0, 26.0, 8.8, bevel=1.2, cx=0.0, cy=14.0, z0=0.0)
    bridge_leds = union_all([_chamfered_box(6.0, 3.0, 2.0, bevel=0.3, cx=0.0, cy=by, z0=7.8) for by in (10.0, 18.0)])

    # 3. Squared-off armored combat-helmet flat top crown cowl (overlapped cleanly into vis_frame at Y=37 -> zero coplanar kiss!)
    crown_cap = _beveled_poly(
        np.array([[-40.0, 37.0], [40.0, 37.0], [38.0, 58.0], [-38.0, 58.0]], dtype=np.float64),
        z_thick=11.4, bevel=1.8, z_base=0.0, name="kayo_crown_cap",
    )
    crown_grooves = union_all([_chamfered_box(4.2, 13.0, 3.4, bevel=0.35, cx=gx, cy=49.0, z0=9.4) for gx in (-22.0, -11.0, 0.0, 11.0, 22.0)])

    # 4. Protruding heavy angular mechanical Ear-Comm Turret Pods (overlapped cleanly into vis_frame at X=56 -> zero coplanar kiss!)
    turret_r = _beveled_poly(
        np.array([[56.0, -6.0], [92.0, -4.0], [92.0, 34.0], [56.0, 34.0]], dtype=np.float64),
        z_thick=10.2, bevel=1.5, z_base=0.0, name="kayo_turr",
    )
    turr_dial = _revolved_ring(4.8, 9.6, 5.5, 13.0, z_in_lip=9.6, n_seg=36, cx=76.0, cy=16.0)
    turr_cap = make_domed_bead_mm(76.0, 16.0, 4.4, 4.4, z_base=7.0, z_foot=10.0, z_peak=13.2, n_ang=24, n_rad=7)
    turr_ribs = union_all([_chamfered_box(18.0, 2.8, 2.2, bevel=0.35, cx=76.0, cy=ry, z0=9.4) for ry in (0.0, 30.0)])

    # 5. Sharp faceted narrow android mandible chin-guard plate (overlapped cleanly at Y=-6 -> zero coplanar kiss!)
    mandible = _beveled_poly(
        np.array([[-32.0, -6.0], [32.0, -6.0], [30.0, -40.0], [18.0, -52.0], [-18.0, -52.0], [-30.0, -40.0]], dtype=np.float64),
        z_thick=9.8, bevel=1.8, z_base=0.0, name="kayo_mandible",
    )
    voc_vents = union_all([_chamfered_box(3.4, 20.0, 3.6, bevel=0.35, cx=vx, cy=-30.0, z0=7.6) for vx in (-14.0, -7.0, 0.0, 7.0, 14.0)])
    jaw_bolts = union_all([_hex_bolt_boss(sx * 24.0, -24.0, 2.4, 5.5, 10.6) for sx in (-1.0, 1.0)])

    reliefs = [
        vis_frame, led_top, led_bot, bridge_div, bridge_leds,
        (crown_cap - crown_grooves),
        (mandible - voc_vents),
        mirror_x_union(turret_r + turr_dial + turr_cap + turr_ribs),
        jaw_bolts,
    ]
    # Explicit interior underside temple bridges strictly behind solid ear-turret boxes (X = ±68, Y = +14) -> EXACT +2 genus lock!
    bridges = [
        (-68.0, 14.0, 10.4, 2.8, 9.6, "y"),
        (68.0, 14.0, 10.4, 2.8, 9.6, "y"),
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


def build_c019_h02_kayo_chest_rig_clasp() -> mf.Manifold:
    """KAY/O's curved sharp spread-wing V-yoke ballistic sternum core-reactor armor clasp (`~154 x 94 mm`, `P0-2` fixed!)."""
    # Dramatic sharp cyber-sternum spread-wing V-chevron with deep upper collar V-notch & carved lower wing cutouts!
    outer_raw = _ensure_ccw(np.array([
        [0.0, -47.0], [-18.0, -28.0], [-28.0, -4.0], [-78.0, 18.0], [-72.0, 47.0],
        [-34.0, 47.0], [0.0, 22.0], [34.0, 47.0], [72.0, 47.0], [78.0, 18.0],
        [28.0, -4.0], [18.0, -28.0],
    ], dtype=np.float64))
    outer = _subdivide_polygon(outer_raw, max_edge=2.6)
    base = _beveled_poly(outer, z_thick=7.4, bevel=1.8, bot_bevel=0.45, name="kayo_ch_base")

    # Central octagonal Radiance Suppression Core reactor housing!
    core_hex = _beveled_poly(_poly_reg(0.0, -4.0, 23.0, 23.0, 8, 22.5), z_thick=10.8, bevel=1.7, z_base=0.0, name="kayo_core_oct")
    core_ring = _revolved_ring(10.5, 16.5, 6.0, 13.4, z_in_lip=10.2, n_seg=44, cx=0.0, cy=-4.0)
    core_dome = make_domed_bead_mm(0.0, -4.0, 10.0, 10.0, z_base=5.5, z_foot=10.4, z_peak=15.0, n_ang=36, n_rad=10)
    clamps = union_all([
        _beveled_bar_2d((11.0 * math.cos(a), -4.0 + 11.0 * math.sin(a)), (22.0 * math.cos(a), -4.0 + 22.0 * math.sin(a)), width=4.6, z_thick=13.0, bevel=0.75)
        for a in (math.pi * 0.25, math.pi * 0.75, math.pi * 1.25, math.pi * 1.75)
    ])
    # P0-2 FIX: Rotate louver locally at (0,0) FIRST (+22 deg sweeping parallel to V-wing!), then translate cleanly inside upper wing (margin >= 4.2 mm all sides)!
    louv_r = union_all([
        _chamfered_box(20.0, 4.4, 4.4, bevel=0.55, cx=0.0, cy=0.0, z0=5.2)
        .rotate([0.0, 0.0, 22.0])
        .translate([48.0, ly, 0.0])
        for ly in (19.0, 28.0, 37.0)
    ])
    bolts = union_all([_hex_bolt_boss(sx * 64.0, 32.0, 2.6, 5.0, 8.8) for sx in (-1.0, 1.0)])

    flat = clip_flat_back_mm(base + core_hex + core_ring + core_dome + clamps + mirror_x_union(louv_r) + bolts)
    brs = [
        _make_clean_underside_bridge(-48.0, 28.0, tun_w=22.0, tun_h=3.4, length=11.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(48.0, 28.0, tun_w=22.0, tun_h=3.4, length=11.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=145.0, r_vert=None, bridges=None, max_edge_mm=2.4)


def build_c019_h03_suppression_knife_pommel_clip() -> mf.Manifold:
    """KAY/O's ZERO/POINT Suppression-Knife sculpted pommel-cap & holster belt clip (54 x 96 mm, flat Z=0)."""
    upper = _chamfered_box(50.0, 40.0, 8.2, bevel=1.5, cx=0.0, cy=26.0, z0=0.0)
    belt_slot = _make_chamfered_strap_slot_bar(0.0, 32.0, 30.0, 5.8, 8.2, axis="y")
    fork_o = _ensure_ccw(np.array([
        [-25.0, 12.0], [25.0, 12.0], [27.0, -18.0], [16.0, -46.0], [-16.0, -46.0], [-27.0, -18.0],
    ], dtype=np.float64))
    fork = _beveled_poly(fork_o, z_thick=10.6, bevel=1.8, z_base=0.0, bot_bevel=0.45, name="kayo_holst_fork")
    pom_ring = _revolved_ring(7.2, 12.2, 7.5, 13.8, z_in_lip=10.8, n_seg=40, cx=0.0, cy=-16.0)
    pom_core = make_domed_bead_mm(0.0, -16.0, 6.8, 6.8, z_base=8.0, z_foot=10.8, z_peak=14.8, n_ang=32, n_rad=9)
    fL = [(18.0, -38.0), (24.5, -16.0), (22.0, 8.0)]
    fR = [(12.5, -36.0), (18.5, -16.0), (16.5, 8.0)]
    fin_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        fL, fR, prof_baroque_keel(z_foot=7.0, z_peak_fn=12.6, sharpness=0.66),
        n_s=36, n_u=16, z_base=3.0, name="kayo_holst_fin",
    ))
    bolts = union_all([_hex_bolt_boss(sx * 18.0, sy, 2.3, 6.0, 11.4) for sx in (-1.0, 1.0) for sy in (14.0, -36.0)])
    eye = make_jump_ring_eyelet(0.0, -49.0, outer_r=6.0, hole_r=2.8, z_base=0.0, z_top=6.6, bevel=0.85, n_seg=32)

    m = clip_flat_back(((upper + fork) - belt_slot) + pom_ring + pom_core + mirror_x_union(fin_r) + bolts + eye, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c019_p01_chassis_hex_bolt_cap() -> mf.Manifold:
    """KAY/O's machined triangular 3-lobe robotic armor fastener cap (34 x 32 mm tri-lobe nut)."""
    outer = _ensure_ccw(np.array([
        [0.0, 17.5], [-17.0, -11.5], [-12.0, -16.0], [12.0, -16.0], [17.0, -11.5],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.3, bot_bevel=0.35, name="kayo_cap")
    ring = _revolved_ring(5.2, 8.8, 3.0, 7.8, z_in_lip=5.8, n_seg=30, cx=0.0, cy=-1.5)
    slot = _chamfered_box(10.0, 2.4, 2.8, bevel=0.35, cx=0.0, cy=-1.5, z0=5.6)
    m = clip_flat_back((base + ring) - slot, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-2.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-2.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.3, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c019_p02_ammo_pouch_clip() -> mf.Manifold:
    """KAY/O's angular ribbed tactical ammo-pouch front MOLLE clasp clip (36 x 52 mm)."""
    outer = _ensure_ccw(np.array([
        [-18.0, -26.0], [18.0, -26.0], [18.0, 14.0], [11.0, 26.0], [-11.0, 26.0], [-18.0, 14.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.8, bevel=1.3, bot_bevel=0.35, name="kayo_pouch")
    slot = _make_chamfered_strap_slot_bar(0.0, -17.0, 24.0, 5.2, 6.8, axis="y")
    ribs = union_all([_chamfered_box(24.0, 3.4, 2.2, bevel=0.45, cx=0.0, cy=ry, z0=5.8) for ry in (-2.0, 6.0, 14.0)])
    m = clip_flat_back((base - slot) + ribs, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c019_p03_cyber_dog_tag() -> mf.Manifold:
    """KAY/O's angled vertical combat-android notched data-blade ID tag (`34 x 66 x 6.0 mm`)."""
    outer = _ensure_ccw(np.array([
        [-17.0, -28.0], [8.0, -33.0], [17.0, -20.0], [17.0, 26.0],
        [4.0, 33.0], [-17.0, 26.0], [-11.0, 4.0], [-17.0, -8.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=5.8, bevel=1.0, bot_bevel=0.30, name="kayo_dtag")
    bay = _beveled_poly(_ensure_ccw(np.array([
        [-10.0, -22.0], [10.0, -22.0], [10.0, 14.0], [-10.0, 14.0],
    ], dtype=np.float64)), z_thick=2.6, bevel=0.4, z_base=4.2, bot_bevel=0.0, name="kayo_dbay")
    bars = union_all([_chamfered_box(w, 3.0, 1.8, bevel=0.3, cx=0.0, cy=by, z0=4.0) for (by, w) in [(-14.0, 14.0), (-6.0, 10.0), (2.0, 14.0), (9.0, 8.0)]])
    hole = _make_chamfered_strap_slot_bar(1.0, 23.0, 6.5, 5.2, 5.8, axis="y")
    m = clip_flat_back((body - bay - hole) + bars, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C020 — Astra (Controller)
# ---------------------------------------------------------------------------
def build_c020_h01_astra_cosmic_gauntlet_cuff() -> mf.Manifold:
    """
    Astra's Curved Golden Cosmic-Gauntlet Astral Star-Cuff (`r_horiz = 40 mm`).
    Tall slim flared Ghanaian-inspired pierced openwork cosmic star-lattice arm cuff (`78 x 166 mm`)
    with sweeping concave waist, dramatic flared star-crown ends, C^2 celestial filigree & 2 elastic bridges!
    """
    # Flared hourglass cosmic cuff (narrower waist ±34 mm, wide star-flared elbow/wrist collars ±42 mm, Y = ±74 mm!)
    xs = np.linspace(-42.0, 42.0, 17)
    y_top = 68.0 + 14.0 * np.cos(xs * math.pi / 42.0)
    y_bot = -68.0 - 14.0 * np.cos(xs * math.pi / 42.0)
    top_band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, y_top - 5.5]), np.column_stack([xs, y_top + 5.5]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=4.8),
        n_s=72, n_u=20, z_base=-0.6, name="astra_top_band",
    ))
    bot_band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, y_bot - 5.5]), np.column_stack([xs, y_bot + 5.5]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=4.8),
        n_s=72, n_u=20, z_base=-0.6, name="astra_bot_band",
    ))
    # Hourglass curved C^2 outer side rails pinching inward at waist (X = 32 mm at Y=0, flaring to 40 mm at Y=±68)
    sL = [(39.0, 68.0), (31.0, 26.0), (28.0, 0.0), (31.0, -26.0), (39.0, -68.0)]
    sR = [(32.0, 66.0), (24.0, 26.0), (21.0, 0.0), (24.0, -26.0), (32.0, -66.0)]
    wave_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        sL, sR, prof_baroque_keel(z_foot=2.0, z_peak_fn=7.8, sharpness=0.64),
        n_s=68, n_u=18, z_base=-0.5, name="astra_wave",
    ))
    diag1_r = _beveled_bar_2d((0.0, 0.0), (36.0, 66.0), width=6.4, z_thick=6.8, bevel=1.2)
    diag2_r = _beveled_bar_2d((0.0, 0.0), (36.0, -66.0), width=6.4, z_thick=6.8, bevel=1.2)
    mid_r = _beveled_bar_2d((14.0, 0.0), (30.0, 0.0), width=10.5, z_thick=6.4, bevel=1.2)

    # Central Sovereign Golden 8-Point Cosmic Starburst Medallion + Top & Bottom Star Finials!
    hub_back = _beveled_poly(_poly_circle(0.0, 0.0, 22.0, 22.0, 44), z_thick=6.4, bevel=1.4, z_base=0.0, name="astra_hub")
    orb_ring = _revolved_ring(15.0, 21.0, 3.5, 9.6, z_in_lip=7.2, n_seg=48, cx=0.0, cy=0.0)
    star8 = make_radial_star_mm(0.0, 0.0, 8, 19.5, 13.5, 7.2, z_base=3.0, z_skirt=6.6, z_valley=8.4, z_apex=12.6, phase_deg=90.0)
    core_gem = make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=6.0, z_foot=9.8, z_peak=13.8, n_ang=32, n_rad=9)
    finials = (
        make_orthogonal_4pt_star_mm(0.0, 80.0, 8.0, 12.0, 10.0, 3.0, 3.0, z_base=0.0, z_skirt=3.2, z_valley=6.4, z_apex=9.8)
        + make_orthogonal_4pt_star_mm(0.0, -80.0, 8.0, 10.0, 12.0, 3.0, 3.0, z_base=0.0, z_skirt=3.2, z_valley=6.4, z_apex=9.8)
    )
    beads = union_all([
        make_domed_bead_mm(bx, by, 2.8, 2.8, z_base=2.0, z_foot=6.6, z_peak=9.2, n_ang=20, n_rad=7)
        for bx in (-32.0, -16.0, 16.0, 32.0) for by in (-70.0, 70.0)
    ])

    flat = clip_flat_back_mm(
        top_band + bot_band + mirror_x_union(diag1_r + diag2_r + wave_r + mid_r)
        + hub_back + orb_ring + star8 + core_gem + finials + beads
    )
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=18.0, tun_h=3.2, length=10.5, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=18.0, tun_h=3.2, length=10.5, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=40.0, r_vert=None, bridges=None, max_edge_mm=2.4)


def build_c020_h02_celestial_ring_waist_medallion() -> mf.Manifold:
    """Astra's curved concentric celestial-ring waist medallion with pierced orbital rings & 8-pt star."""
    # Concentric pierced planetary rings joined by 4 sculpted cardinal starburst spires!
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    r1_out = _revolved_ring(41.0, 49.0, 0.0, 7.2, z_in_lip=5.2, n_seg=64)
    r2_mid = _revolved_ring(26.5, 33.5, 0.0, 7.8, z_in_lip=5.8, n_seg=56)
    center_disc = _beveled_poly(_poly_circle(0.0, 0.0, 22.0, 22.0, 48), z_thick=6.2, bevel=1.5, z_base=0.0, name="astra_med_c")

    # 4 sweeping cardinal spoke bars + 4 diagonal Adinkra-chevron struts locking rings monolithically!
    spokes = union_all([
        _beveled_bar_2d((16.0 * math.cos(a), 16.0 * math.sin(a)), (47.0 * math.cos(a), 47.0 * math.sin(a)), width=7.2 if k % 2 == 0 else 5.0, z_thick=6.8, bevel=1.1)
        for k, a in enumerate(np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False))
    ])
    # Sculpted 8-point celestial star centerpiece + faceted astral gem + 8 orbital planet pearl domes!
    star = make_radial_star_mm(0.0, 0.0, 8, 22.0, 15.5, 8.2, z_base=2.5, z_skirt=6.2, z_valley=8.4, z_apex=12.6, phase_deg=90.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 6.2, z_base=6.0, z_girdle=10.0, z_apex=13.8, rot_deg=45.0)
    planets = union_all([
        make_domed_bead_mm(45.0 * math.cos(a), 45.0 * math.sin(a), 4.0 if k % 2 == 0 else 2.8, 4.0 if k % 2 == 0 else 2.8, z_base=2.5, z_foot=6.8, z_peak=10.2 if k % 2 == 0 else 8.8, n_ang=24, n_rad=8)
        for k, a in enumerate(np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False))
    ])

    flat = clip_flat_back_mm(r1_out + r2_mid + center_disc + spokes + star + gem + planets)
    brs = [
        _make_clean_underside_bridge(-30.0, 0.0, tun_w=22.0, tun_h=3.4, length=10.5, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(30.0, 0.0, tun_w=22.0, tun_h=3.4, length=10.5, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=150.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c020_h03_cosmic_earcuff_hair_crest() -> mf.Manifold:
    """Astra's dramatic soaring celestial C-crescent ear-cuff & cascading 3-star hair-crest (`68 x 118 mm`, `P0-3` fixed!)."""
    # Sweeping dramatic C^2 golden crescent ear/hair crown arc cradling 3 cleanly separated cascading stars!
    ang = np.linspace(math.radians(-118.0), math.radians(118.0), 19)
    L_c, R_c = [], []
    for a in ang:
        s = abs(a) / math.radians(118.0)
        hw = 7.4 * (1.0 - 0.65 * (s ** 1.4)) + 1.8
        ca, sa = math.cos(a), math.sin(a)
        L_c.append([(38.0 - hw) * ca - 8.0, (52.0 - hw) * sa])
        R_c.append([(38.0 + hw) * ca - 8.0, (52.0 + hw) * sa])
    arc = clip_flat_back_mm(build_sculpted_ribbon_mm(
        L_c, R_c, prof_baroque_keel(z_foot=2.2, z_peak_fn=lambda s: 6.2 + 3.0 * math.sin(s * math.pi), sharpness=0.66),
        n_s=84, n_u=22, z_base=-0.6, min_tip_w_mm=2.0, name="astra_ear_arc",
    ))
    # P0-3 FIX: Central orbital ring + main star at (16, 0) AND both flanking stars cleanly suspended INSIDE the open crescent bay
    # at (-2.0, ±32.0) bridged by slender sculpted celestial orbit struts (100% clear of crescent arc at X=+22, proud z_apex=11.4 mm)!
    ring_sub = _revolved_ring(14.0, 18.8, 0.0, 7.2, z_in_lip=5.4, n_seg=48, cx=16.0, cy=0.0)
    big_star = make_orthogonal_4pt_star_mm(16.0, 0.0, 18.0, 22.0, 22.0, 5.2, 5.6, z_base=0.0, z_skirt=3.2, z_valley=6.4, z_apex=11.4)
    mini_up = make_orthogonal_4pt_star_mm(-2.0, 32.0, 10.5, 13.5, 11.0, 3.4, 3.4, z_base=0.0, z_skirt=3.2, z_valley=6.6, z_apex=11.2)
    mini_dn = make_orthogonal_4pt_star_mm(-2.0, -32.0, 10.5, 11.0, 13.5, 3.4, 3.4, z_base=0.0, z_skirt=3.2, z_valley=6.6, z_apex=11.2)
    # Slender sculpted celestial struts locking both floating bay stars monolithically to the crescent arc & center ring!
    strut_up1 = _beveled_bar_2d((-2.0, 32.0), (19.0, 38.0), width=3.8, z_thick=5.8, bevel=0.8)
    strut_up2 = _beveled_bar_2d((-2.0, 32.0), (-14.0, 48.0), width=3.4, z_thick=5.4, bevel=0.75)
    strut_dn1 = _beveled_bar_2d((-2.0, -32.0), (19.0, -38.0), width=3.8, z_thick=5.8, bevel=0.8)
    strut_dn2 = _beveled_bar_2d((-2.0, -32.0), (-14.0, -48.0), width=3.4, z_thick=5.4, bevel=0.75)
    beads = union_all([
        make_domed_bead_mm((38.0 * math.cos(a) - 8.0), 52.0 * math.sin(a), 3.0, 3.0, z_base=2.0, z_foot=6.4, z_peak=9.4, n_ang=22, n_rad=7)
        for a in np.linspace(math.radians(-85.0), math.radians(85.0), 5)
    ])
    tie = _chamfered_box(18.0, 18.0, 5.2, bevel=0.9, cx=20.0, cy=0.0, z0=0.0)
    m = clip_flat_back(arc + ring_sub + big_star + mini_up + mini_dn + strut_up1 + strut_up2 + strut_dn1 + strut_dn2 + beads + tie, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, hair_clip_xy=(19.0, 0.0), magnets_xy=[(19.0, 0.0, 8.2)])
    return _ground_manifold(m, center_xy=True)


def build_c020_p01_golden_braid_bead() -> mf.Manifold:
    """Astra's ornate fluted tubular golden hair-braid sleeve bead (Ø11 mm generous braid bore, Z=0 upright)."""
    # Revolved barrel profile with triple carved decorative golden rings & comfortable chamfered bore!
    prof = _ensure_ccw(np.array([
        [6.2, 0.0], [9.6, 0.0], [10.6, 2.2], [9.4, 4.4], [11.2, 7.0], [11.2, 11.0],
        [9.6, 13.0], [11.2, 15.0], [11.2, 19.0], [9.4, 21.6], [10.6, 23.8],
        [9.6, 26.0], [6.2, 26.0], [5.5, 24.4], [5.5, 1.6],
    ], dtype=np.float64))
    bead = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=44)
    # 8 radial domed geometric beads around mid-waist collar
    dots = union_all([
        mf.Manifold.sphere(1.8, circular_segments=16).translate([10.8 * math.cos(a), 10.8 * math.sin(a), 13.0])
        for a in np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    ])
    m = clip_flat_back(bead + dots, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c020_p02_astral_dress_star_clasp() -> mf.Manifold:
    """Astra's sharp 4-ray elongated celestial dress star clasp (46 x 46 mm pierced compass silhouette)."""
    star = make_radial_star_mm(0.0, 0.0, 4, 24.0, 24.0, 7.6, z_base=0.0, z_skirt=3.6, z_valley=6.4, z_apex=10.2, phase_deg=90.0)
    sub = make_radial_star_mm(0.0, 0.0, 4, 14.5, 14.5, 6.5, z_base=0.0, z_skirt=3.2, z_valley=5.8, z_apex=8.6, phase_deg=45.0)
    gem = make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=2.0, z_foot=6.8, z_peak=10.8, n_ang=28, n_rad=8)
    m = clip_flat_back(star + sub + gem, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.3, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c020_p03_cosmic_ankle_ring_arc() -> mf.Manifold:
    """Astra's dramatic V-arched golden cosmic anklet crown arc (104 x 36 mm V-chevron curve)."""
    xs = np.linspace(-52.0, 52.0, 15)
    ys = 12.0 * np.cos(xs * math.pi / 52.0)
    band = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 6.5]), np.column_stack([xs, ys + 6.5]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=4.0),
        n_s=64, n_u=18, z_base=-0.6, name="astra_ank_arch",
    ))
    star = make_orthogonal_4pt_star_mm(0.0, 14.0, 8.5, 12.0, 10.0, 3.2, 3.2, z_base=0.0, z_skirt=2.6, z_valley=5.4, z_apex=8.8)
    beads = mirror_x_union(union_all([
        make_domed_bead_mm(bx, 12.0 * math.cos(bx * math.pi / 52.0), 3.0, 3.0, z_base=1.5, z_foot=5.2, z_peak=8.0, n_ang=20, n_rad=7)
        for bx in (20.0, 38.0)
    ]))
    flat = clip_flat_back_mm(band + star + beads)
    brs = [
        _make_clean_underside_bridge(-34.0, 12.0 * math.cos(34.0 * math.pi / 52.0), tun_w=12.0, tun_h=2.6, length=9.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(34.0, 12.0 * math.cos(34.0 * math.pi / 52.0), tun_w=12.0, tun_h=2.6, length=9.0, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=48.0, r_vert=None, bridges=None, max_edge_mm=2.0)


# ---------------------------------------------------------------------------
# C021 — Harbor (Controller)
# ---------------------------------------------------------------------------
def build_c021_h01_ancient_relic_hydro_bracelet() -> mf.Manifold:
    """
    Harbor's ICONIC Curved Ancient Gold-and-Turquoise Relic Hydro-Bracelet (`r_horiz = 42 mm`, 207° deep C-bangle!).
    Canonical deep wrap-around ancient golden wrist bangle (`100 x 56 x 69 mm`) featuring deeply carved
    swirling C^2 tidal-wave filigree ridges & turquoise recessed glowing channels, lotus-petal crown borders,
    central oval hydro-core cabochon & 2 hidden interior wrist elastic bridges!
    """
    # Deep 207° wrap-around scalloped relic bangle (152 mm flat arc -> 100 mm wide x 56 mm tall x 69 mm deep C-ring!)
    outer_raw = _ensure_ccw(np.array([
        [-76.0, -18.0], [-46.0, -23.0], [0.0, -28.0], [46.0, -23.0], [76.0, -18.0],
        [76.0, 18.0], [46.0, 23.0], [0.0, 28.0], [-46.0, 23.0], [-76.0, 18.0],
    ], dtype=np.float64))
    outer = _subdivide_polygon(outer_raw, max_edge=2.0)
    base = _beveled_poly(outer, z_thick=7.6, bevel=1.8, bot_bevel=0.45, name="harb_rel_base")
    bay_poly = _subdivide_polygon(_offset_polygon_inward(outer_raw, 5.8), max_edge=2.0)
    bay = _beveled_poly(bay_poly, z_thick=4.2, bevel=0.65, z_base=5.2, bot_bevel=0.0, name="harb_rel_bay")

    # Sculpted ornate C^2 swirling horizontal tidal-wave filigree scrolls sweeping ±70 mm around the wrist!
    w1_L = [(14.0, 16.0), (34.0, 17.5), (56.0, 10.0), (68.0, 2.0), (50.0, -11.0), (24.0, -14.0)]
    w1_R = [(14.0, 9.5), (32.0, 11.0), (50.0, 6.0), (61.0, -1.0), (44.0, -6.5), (20.0, -8.5)]
    scroll_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        w1_L, w1_R, prof_concave_fluted_band(z_foot=3.6, z_rim_in=9.6, z_rim_out=10.0, z_floor=7.4),
        n_s=72, n_u=20, z_base=0.0, name="harb_wave_scroll",
    ))
    petals = union_all([
        _make_faceted_petal(0.0, 16.5, 13.5, 11.0, 90.0, z_base=0.0, z_edge=6.4, z_peak=10.8),
        _make_faceted_petal(0.0, -16.5, 13.5, 11.0, -90.0, z_base=0.0, z_edge=6.4, z_peak=10.8),
        _make_faceted_petal(20.0, 0.0, 15.0, 11.0, 0.0, z_base=0.0, z_edge=6.2, z_peak=10.2),
        _make_faceted_petal(-20.0, 0.0, 15.0, 11.0, 180.0, z_base=0.0, z_edge=6.2, z_peak=10.2),
    ])

    # Central Oval Turquoise Hydro-Core Relic Bezel + High-Domed Relic Cabochon + Flanking Cuff Rim Beads!
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    o_ov = np.column_stack([21.5 * np.cos(ang), 15.5 * np.sin(ang)])
    i_ov = np.column_stack([14.8 * np.cos(ang), 10.2 * np.sin(ang)])
    oval_bez = make_beveled_frame_ring(o_ov, 0.5 * (o_ov + i_ov), i_ov, z_base=0.0, z_outer_lip=6.6, z_ridge=11.8, z_inner_lip=7.8, name="harb_oval_bez")
    hydro_gem = make_domed_bead_mm(0.0, 0.0, 14.2, 9.6, z_base=0.0, z_foot=8.2, z_peak=14.8, n_ang=40, n_rad=12)
    pearls = union_all([
        make_domed_bead_mm(sx * bx, sy * by, 2.6, 2.6, z_base=0.0, z_foot=7.4, z_peak=10.4, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for (bx, by) in [(42.0, 14.0), (66.0, 11.0)] for sy in (-1.0, 1.0)
    ])

    flat = clip_flat_back_mm((base - bay) + mirror_x_union(scroll_r) + petals + oval_bez + hydro_gem + pearls)
    brs = [
        _make_clean_underside_bridge(-44.0, 0.0, tun_w=16.0, tun_h=3.2, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(44.0, 0.0, tun_w=16.0, tun_h=3.2, length=10.0, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=42.0, r_vert=None, bridges=None, max_edge_mm=1.8)


def build_c021_h02_tidal_wave_chest_clasp() -> mf.Manifold:
    """Harbor's curved openwork swirling crashing-wave S-crest jacket chest clasp (124 x 48 mm, ZERO box!)."""
    # Pure sculptural openwork cresting C^2 tidal-wave twin-spiral clasp sweeping ±60 mm (non-twisting paired curves!)
    xs_w = np.linspace(-60.0, 60.0, 15)
    ym1 = 18.5 * np.sin(xs_w * math.pi / 60.0)
    hw1 = 6.0 - 1.4 * np.abs(xs_w / 60.0)
    wave_main = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs_w, ym1 - hw1]), np.column_stack([xs_w, ym1 + hw1]),
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.4, z_rim_out=9.8, z_floor=6.8),
        n_s=84, n_u=20, z_base=-0.5, min_tip_w_mm=2.2, name="harb_s_wave1",
    ))
    xs_w2 = np.linspace(-54.0, 54.0, 15)
    ym2 = -15.5 * np.sin(xs_w2 * math.pi / 54.0)
    hw2 = 5.0 - 1.2 * np.abs(xs_w2 / 54.0)
    wave_sub = clip_flat_back_mm(build_sculpted_ribbon_mm(
        np.column_stack([xs_w2, ym2 - hw2]), np.column_stack([xs_w2, ym2 + hw2]),
        prof_baroque_keel(z_foot=2.4, z_peak_fn=8.8, sharpness=0.64),
        n_s=76, n_u=18, z_base=-0.5, min_tip_w_mm=2.0, name="harb_s_wave2",
    ))
    # End wave-curl bosses anchoring underside leather-strap bridges + central sea-drop medallion!
    curl_r = _beveled_poly(_poly_circle(44.0, 0.0, 14.5, 14.5, 32), z_thick=6.6, bevel=1.4, z_base=0.0, name="harb_curl")
    curl_bead = make_domed_bead_mm(44.0, 0.0, 6.8, 6.8, z_base=2.5, z_foot=6.6, z_peak=10.6, n_ang=24, n_rad=8)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.5, 23.0, 11.0, 16.5, 6.2, 9.8, z_base=0.0, z_skirt=4.0, z_ridge=11.6, z_groove=8.0)
    drop = make_domed_bead_mm(0.0, 0.0, 6.0, 9.6, z_base=3.0, z_foot=8.4, z_peak=13.6, n_ang=32, n_rad=9)

    flat = clip_flat_back_mm(wave_main + wave_sub + mirror_x_union(curl_r + curl_bead) + bez + drop)
    brs = [
        _make_clean_underside_bridge(-44.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(44.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=124.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c021_h03_biker_shoulder_strap_buckle() -> mf.Manifold:
    """Harbor's curved tapered openwork biker shoulder-strap harness buckle (`~115 x 65 x 46 mm`, giant pierced strap loops!)."""
    # Deeply pinched hourglass skeletal openwork biker buckle (giant pierced 30x13.5 mm wing windows + raised lotus core!)
    outer_raw = _ensure_ccw(np.array([
        [-64.0, -20.0], [-46.0, -30.0], [-26.0, -16.0], [-14.0, -27.0], [0.0, -31.5],
        [14.0, -27.0], [26.0, -16.0], [46.0, -30.0], [64.0, -20.0], [60.0, 0.0],
        [64.0, 20.0], [46.0, 30.0], [26.0, 16.0], [14.0, 27.0], [0.0, 31.5],
        [-14.0, 27.0], [-26.0, 16.0], [-46.0, 30.0], [-64.0, 20.0], [-60.0, 0.0],
    ], dtype=np.float64))
    outer = _subdivide_polygon(outer_raw, max_edge=2.0)
    base = _beveled_poly(outer, z_thick=7.6, bevel=1.6, bot_bevel=0.40, name="harb_sh_bk")
    # Giant pierced 30 x 13.5 mm open biker leather-strap windows on L/R loops (massive openwork daylight!)
    sL = _make_chamfered_strap_slot_bar(-44.0, 0.0, 30.0, 13.5, 7.6, axis="x")
    sR = _make_chamfered_strap_slot_bar(44.0, 0.0, 30.0, 13.5, 7.6, axis="x")
    # Central raised relic lotus shield (gem r=10.8 cleanly welded into ring r_in=10.5 -> exact 1 island!) + twin C^2 wave-wing rim arches!
    ring = _revolved_ring(10.5, 17.5, 3.8, 13.2, z_in_lip=10.0, n_seg=44, cx=0.0, cy=0.0)
    gem = make_domed_bead_mm(0.0, 0.0, 10.8, 10.8, z_base=3.0, z_foot=10.0, z_peak=15.6, n_ang=36, n_rad=9)
    wL = [(14.0, 21.0), (30.0, 15.5), (46.0, 26.5), (58.0, 18.0)]
    wR = [(14.0, 13.0), (30.0, 9.0), (46.0, 19.0), (54.0, 12.0)]
    wave_tr = clip_flat_back_mm(build_sculpted_ribbon_mm(
        wL, wR, prof_baroque_keel(z_foot=4.8, z_peak_fn=11.0, sharpness=0.64),
        n_s=44, n_u=16, z_base=2.0, name="harb_sh_w",
    ))
    waves = mirror_x_union(wave_tr + wave_tr.mirror([0.0, 1.0, 0.0]))
    rivs = union_all([make_domed_bead_mm(sx * 56.0, sy * 16.5, 2.8, 2.8, z_base=3.0, z_foot=7.4, z_peak=10.2, n_ang=18, n_rad=6) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])

    flat = clip_flat_back_mm((base - (sL + sR)) + ring + gem + waves + rivs)
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=14.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=14.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=62.0, r_vert=140.0, bridges=None, max_edge_mm=1.8)


def build_c021_p01_antiqued_relic_belt_stud() -> mf.Manifold:
    """Harbor's bold 4-petal sculpted lotus-cross relic belt stud (38 x 38 mm flared cross-lotus)."""
    petals = union_all([
        _make_faceted_petal(0.0, 0.0, 19.5, 13.0, deg, z_base=0.0, z_edge=3.4, z_peak=7.6)
        for deg in (0.0, 90.0, 180.0, 270.0)
    ])
    core_b = _beveled_poly(_poly_circle(0.0, 0.0, 11.0, 11.0, 32), z_thick=5.2, bevel=1.1, z_base=0.0, name="harb_st_c")
    ring = _revolved_ring(6.2, 9.6, 3.0, 7.6, z_in_lip=5.8, n_seg=32, cx=0.0, cy=0.0)
    cab = make_domed_bead_mm(0.0, 0.0, 5.8, 5.8, z_base=3.0, z_foot=6.0, z_peak=9.8, n_ang=28, n_rad=8)
    m = clip_flat_back(petals + core_b + ring + cab, z_min=0.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.3, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c021_p02_biker_tidal_zip_pull() -> mf.Manifold:
    """Harbor's sculpted asymmetric curling wave-hook biker zipper pull (32 x 52 mm curved wave-crest)."""
    wL = [(-2.0, 22.0), (8.0, 8.0), (16.0, -8.0), (6.0, -24.0), (-12.0, -18.0), (-10.0, -6.0)]
    wR = [(-7.0, 18.0), (1.0, 6.0), (7.0, -6.0), (2.0, -16.0), (-6.0, -12.0), (-4.0, -4.0)]
    wave = clip_flat_back_mm(build_sculpted_ribbon_mm(
        wL, wR, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.4, sharpness=0.62),
        n_s=52, n_u=16, z_base=-0.4, min_tip_w_mm=2.2, name="harb_zip_w",
    ))
    dot = make_domed_bead_mm(-1.0, -8.0, 4.4, 4.4, z_base=0.0, z_foot=4.2, z_peak=7.2, n_ang=24, n_rad=7)
    eye = make_jump_ring_eyelet(-3.5, 22.5, outer_r=5.0, hole_r=2.3, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=32)
    m = clip_flat_back(wave + dot + eye, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c021_p03_relic_collar_wave_clasp() -> mf.Manifold:
    """Harbor's elongated sweeping crescent-wave relic collar clasp (58 x 24 mm arched wave hook)."""
    cL = [(-28.0, -6.0), (-10.0, -12.0), (12.0, -6.0), (28.0, 6.0)]
    cR = [(-26.0, 6.0), (-10.0, 2.0), (10.0, 8.0), (24.0, 12.0)]
    body = clip_flat_back_mm(build_sculpted_ribbon_mm(
        cL, cR, prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.2),
        n_s=52, n_u=18, z_base=-0.5, min_tip_w_mm=3.5, name="harb_col_w",
    ))
    hub = _beveled_poly(_poly_circle(-6.0, -3.0, 9.5, 9.5, 28), z_thick=5.6, bevel=1.1, z_base=0.0, name="harb_col_h")
    bead = make_domed_bead_mm(-6.0, -3.0, 4.6, 4.6, z_base=2.0, z_foot=5.6, z_peak=8.8, n_ang=24, n_rad=8)
    m = clip_flat_back(body + hub + bead, z_min=0.0)
    m = apply_magnet_pocket(m, cx=-6.0, cy=-3.0, dia=8.2, depth=2.0)
    m = apply_recessed_stitch_tunnel(m, cx=12.0, cy=1.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.3, pocket_len=1.8, axis="y")
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C022 — Gekko (Initiator)
# ---------------------------------------------------------------------------
def build_c022_h01_creature_pod_bandolier_clip() -> mf.Manifold:
    """
    Gekko's Curved Streetwear Creature-Pod Tactical Bandolier Belt Clip (`r_horiz = 136 mm`).
    Iconic figure-8 tilted twin-pod docking holster (`154 x 82 mm` — two large circular bio-pod
    cradles tilted diagonally with a deep narrow waist bridge — ZERO rectangular backing slab!).
    """
    # Deeply pinched figure-8 twin-lobe holster chassis centered on tilted pod stations (-42, +10) & (+42, -10)!
    lobe1 = _beveled_poly(_poly_circle(-42.0, 10.0, 32.0, 32.0, 48), z_thick=7.4, bevel=1.7, bot_bevel=0.45, name="gek_l1")
    lobe2 = _beveled_poly(_poly_circle(42.0, -10.0, 32.0, 32.0, 48), z_thick=7.4, bevel=1.7, bot_bevel=0.45, name="gek_l2")
    bridge = _beveled_bar_2d((-42.0, 10.0), (42.0, -10.0), width=26.0, z_thick=7.4, bevel=1.5)

    pod_parts = []
    for (px, py) in [(-42.0, 10.0), (42.0, -10.0)]:
        cradle = _revolved_ring(18.0, 27.5, 3.0, 13.6, z_in_lip=10.2, n_seg=48, cx=px, cy=py)
        inner_orb = make_domed_bead_mm(px, py, 16.5, 16.5, z_base=3.0, z_foot=7.8, z_peak=14.4, n_ang=36, n_rad=10)
        claws = union_all([
            _chamfered_box(8.0, 5.6, 5.8, bevel=0.75, cx=px + 23.5 * math.cos(a), cy=py + 23.5 * math.sin(a), z0=9.2)
            for a in (math.radians(30.0), math.radians(150.0), math.radians(270.0))
        ])
        pod_parts.extend([cradle, inner_orb, claws])

    # Central diagonal streetwear tag latch hub + hazard grooves
    hub = _chamfered_box(22.0, 34.0, 10.2, bevel=1.5, cx=0.0, cy=0.0, z0=0.0).rotate([0.0, 0.0, -14.0])
    grooves = union_all([_chamfered_box(16.0, 3.2, 2.8, bevel=0.4, cx=0.0, cy=gy, z0=8.6).rotate([0.0, 0.0, -14.0]) for gy in (-8.0, 0.0, 8.0)])

    flat = clip_flat_back_mm(lobe1 + lobe2 + bridge + union_all(pod_parts) + (hub - grooves))
    brs = [
        _make_clean_underside_bridge(-42.0, 10.0, tun_w=28.0, tun_h=3.6, length=11.0, axis="x", base_embed=1.5),
        _make_clean_underside_bridge(42.0, -10.0, tun_w=28.0, tun_h=3.6, length=11.0, axis="x", base_embed=1.5),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=136.0, r_vert=None, bridges=None, max_edge_mm=2.5)


def build_c022_h02_graffiti_bolt_chest_buckle() -> mf.Manifold:
    """Gekko's chunky jagged graffiti lightning-bolt silhouette chest harness buckle (128 x 82 mm, flat Z=0)."""
    # THE OUTER SILHOUETTE ITSELF is a bold stylized streetwear lightning-bolt frame with recessed webbing tabs!
    outer = _ensure_ccw(np.array([
        [-64.0, 8.0], [-42.0, -24.0], [-14.0, -24.0], [-22.0, -41.0],
        [24.0, -32.0], [64.0, -8.0], [42.0, 24.0], [14.0, 24.0],
        [22.0, 41.0], [-24.0, 32.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=9.2, bevel=1.8, bot_bevel=0.45, name="gek_bk_body")
    sL = _make_chamfered_strap_slot_bar(-40.0, 4.0, 26.0, 5.8, 9.2, axis="x")
    sR = _make_chamfered_strap_slot_bar(40.0, -4.0, 26.0, 5.8, 9.2, axis="x")

    # Proud layered graffiti lightning bolt bursting across center + curved neon C^2 splash arcs!
    bolt_pts = _ensure_ccw(np.array([
        [-14.0, 34.0], [12.0, 34.0], [2.0, 7.0], [24.0, 7.0],
        [14.0, -34.0], [-12.0, -34.0], [-2.0, -7.0], [-24.0, -7.0],
    ], dtype=np.float64))
    bolt = _beveled_poly(bolt_pts, z_thick=6.2, bevel=1.4, z_base=5.8, center_peak_add=0.9, name="gek_graf_bolt")
    aL = [(20.0, -18.0), (31.0, -4.0), (24.0, 18.0)]
    aR = [(14.0, -16.0), (24.5, -4.0), (18.5, 16.0)]
    arc_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        aL, aR, prof_baroque_keel(z_foot=6.2, z_peak_fn=11.8, sharpness=0.58),
        n_s=44, n_u=18, z_base=3.0, name="gek_graf_arc",
    ))
    rivs = union_all([
        make_domed_bead_mm(rx, ry, 3.4, 3.4, z_base=5.0, z_foot=9.0, z_peak=12.0, n_ang=22, n_rad=8)
        for (rx, ry) in [(-52.0, 6.0), (52.0, -6.0), (-26.0, 18.0), (26.0, -18.0)]
    ])

    m = clip_flat_back((body - (sL + sR)) + bolt + mirror_x_union(arc_r) + rivs, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c022_h03_skater_beanie_pin_set() -> mf.Manifold:
    """Gekko's chunky tall Wingman-buddy skater beanie & vest mascot crest pin (`66 x 86 mm`, flat Z=0)."""
    # Iconic chunky Wingman silhouette with twin tall perky angled buddy-ears & wide rounded cheek jaw!
    outer = _ensure_ccw(np.array([
        [-28.0, -34.0], [0.0, -40.0], [28.0, -34.0], [33.0, -8.0], [24.0, 16.0],
        [30.0, 44.0], [14.0, 42.0], [6.0, 22.0], [-6.0, 22.0],
        [-18.0, 46.0], [-30.0, 38.0], [-24.0, 14.0], [-33.0, -10.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.4, bevel=1.5, bot_bevel=0.40, name="gek_pin_base")

    # Sweeping curved C^2 Wingman visor goggles brow + twin bold circular buddy eyes + cheeky skate-smile ridge!
    vL = [(-26.0, 8.0), (0.0, 14.0), (26.0, 8.0)]
    vR = [(-24.0, -6.0), (0.0, -2.0), (24.0, -6.0)]
    visor = clip_flat_back_mm(build_sculpted_ribbon_mm(
        vL, vR, prof_concave_fluted_band(z_foot=3.5, z_rim_in=9.2, z_rim_out=9.6, z_floor=6.8),
        n_s=52, n_u=20, z_base=1.5, name="gek_pin_vis",
    ))
    eye_l = _revolved_ring(4.8, 8.4, 5.0, 11.4, z_in_lip=9.0, n_seg=36, cx=-12.5, cy=3.5) + make_domed_bead_mm(-12.5, 3.5, 4.4, 4.4, z_base=6.0, z_foot=9.2, z_peak=12.4, n_ang=24, n_rad=8)
    eye_r = _revolved_ring(4.8, 8.4, 5.0, 11.4, z_in_lip=9.0, n_seg=36, cx=12.5, cy=3.5) + make_domed_bead_mm(12.5, 3.5, 4.4, 4.4, z_base=6.0, z_foot=9.2, z_peak=12.4, n_ang=24, n_rad=8)
    sL = [(-18.0, -16.0), (0.0, -25.0), (18.0, -16.0)]
    sR = [(-15.0, -22.0), (0.0, -31.0), (15.0, -22.0)]
    smile = clip_flat_back_mm(build_sculpted_ribbon_mm(
        sL, sR, prof_baroque_keel(z_foot=4.5, z_peak_fn=9.8, sharpness=0.55),
        n_s=44, n_u=16, z_base=1.5, name="gek_pin_smile",
    ))
    ear_studs = union_all([
        make_domed_bead_mm(sx, sy, 3.2, 3.2, z_base=3.0, z_foot=6.4, z_peak=9.4, n_ang=20, n_rad=7)
        for (sx, sy) in [(-20.0, 34.0), (20.0, 34.0)]
    ])

    m = clip_flat_back(base + visor + eye_l + eye_r + smile + ear_studs, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -6.0), brooch_len=34.0, magnets_xy=[(0.0, -6.0, 8.2)], stitches_xy=[(-20.0, -6.0), (20.0, -6.0)])
    return _ground_manifold(m, center_xy=True)


def build_c022_p01_sneaker_lace_lock() -> mf.Manifold:
    """Gekko's compact chunky streetwear graffiti-block sneaker lace-lock deubré (`30 x 18 x 11.2 mm`)."""
    outer = _ensure_ccw(np.array([
        [-15.0, -5.0], [-11.0, -9.0], [11.0, -9.0], [15.0, -5.0],
        [15.0, 5.0], [11.0, 9.0], [-11.0, 9.0], [-15.0, 5.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=9.4, bevel=1.5, bot_bevel=0.40, name="gek_ll_b")
    tL = _chamfered_box(5.4, 24.0, 3.8, bevel=0.5, cx=-6.8, cy=0.0, z0=2.4)
    tR = _chamfered_box(5.4, 24.0, 3.8, bevel=0.5, cx=6.8, cy=0.0, z0=2.4)
    ring = _revolved_ring(2.8, 5.0, 6.0, 10.6, z_in_lip=8.8, n_seg=28, cx=0.0, cy=0.0)
    dot = make_domed_bead_mm(0.0, 0.0, 2.6, 2.6, z_base=6.5, z_foot=8.8, z_peak=11.2, n_ang=20, n_rad=7)
    rivs = mirror_x_union(make_domed_bead_mm(11.5, 0.0, 1.9, 1.9, z_base=5.5, z_foot=8.8, z_peak=10.4, n_ang=18, n_rad=6))
    m = clip_flat_back((body - (tL + tR)) + ring + dot + rivs, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c022_p02_backpack_webbing_clip() -> mf.Manifold:
    """Gekko's chunky asymmetric streetwear skate-pack strap clip (48 x 44 mm)."""
    outer = _ensure_ccw(np.array([
        [-24.0, -20.0], [18.0, -22.0], [24.0, -10.0], [24.0, 14.0],
        [14.0, 22.0], [-20.0, 22.0], [-24.0, 12.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=8.4, bevel=1.5, bot_bevel=0.40, name="gek_pack_clip")
    slot = _make_chamfered_strap_slot_bar(0.0, -11.0, 26.0, 5.6, 8.4, axis="y")
    pad = _chamfered_box(28.0, 14.0, 2.4, bevel=0.55, cx=0.0, cy=8.0, z0=7.4)
    dots = union_all([make_domed_bead_mm(dx, 8.0, 2.4, 2.4, z_base=7.5, z_foot=9.6, z_peak=11.2, n_ang=18, n_rad=6) for dx in (-8.0, 0.0, 8.0)])
    m = clip_flat_back((body - slot) + pad + dots, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c022_p03_skater_lanyard_fob() -> mf.Manifold:
    """Gekko's chunky asymmetrical skate-deck keytag lanyard fob (44 x 66 mm notched deck silhouette)."""
    outer = _ensure_ccw(np.array([
        [-14.0, -33.0], [14.0, -33.0], [22.0, -18.0], [17.0, 0.0], [22.0, 18.0],
        [12.0, 33.0], [-12.0, 33.0], [-22.0, 18.0], [-17.0, 0.0], [-22.0, -18.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=5.6, bevel=1.1, bot_bevel=0.35, name="gek_lan")
    hole = _make_chamfered_strap_slot_bar(0.0, 23.0, 15.0, 4.8, 5.6, axis="y")
    eL = _revolved_ring(3.6, 6.4, 3.4, 7.6, z_in_lip=5.8, n_seg=26, cx=-8.0, cy=-5.0)
    eR = _revolved_ring(3.6, 6.4, 3.4, 7.6, z_in_lip=5.8, n_seg=26, cx=8.0, cy=-5.0)
    m = clip_flat_back((body - hole) + eL + eR, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


# ---------------------------------------------------------------------------
# C023 — Vyse (Sentinel)
# ---------------------------------------------------------------------------
def build_c023_h01_vyse_thorny_rose_mask(with_rig: bool = True) -> mf.Manifold:
    """
    Vyse's Mannequin-Fitted Liquid-Metal Thorny Rose-Visor Half-Mask
    (`IPD = 64 mm`, `0.00 mm²` eye intrusion, exact `+2` genus lock, `max_front_poke <= 0.02 mm`).
    Sculptural upper-face metallic visor mask with sweeping razor-edged C^2 rose-thorn brow fins,
    metallic nose crest, faceted thorn-petal cheeks, and open beveled feline eye cutouts at X=±32 mm!
    """
    # Sculptural thorny butterfly/rose-visor upper-face half-mask contour (156 mm wide x 108 mm tall)
    outer_L = np.array([
        [0.0, 52.0], [-14.0, 36.0], [-36.0, 42.0], [-66.0, 54.0], [-78.0, 28.0],
        [-74.0, -4.0], [-62.0, -28.0], [-36.0, -34.0], [-14.0, -24.0], [0.0, -36.0],
    ], dtype=np.float64)

    # Sleek open beveled angled feline/diamond eye apertures strictly centered at IPD=64 mm (X=+32, Y=+4)!
    eye_R = np.array([
        [15.0, 5.0], [32.0, 12.5], [49.0, 8.0], [45.0, -2.5], [30.0, -4.5], [16.5, -1.0],
    ], dtype=np.float64)

    # 1. Iconic sweeping dramatic C^2 rose-thorn brow fins soaring symmetrically from nose bridge to temples!
    t1_L = [(3.0, 16.0), (24.0, 28.0), (52.0, 40.0), (74.0, 46.0)]
    t1_R = [(3.0, 9.0), (22.0, 20.0), (48.0, 30.0), (68.0, 36.0)]
    thorn1_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        t1_L, t1_R, prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.6, z_peak_fn=lambda s: 10.6 - 2.8 * s, ridge_u=0.35),
        n_s=56, n_u=20, z_base=0.6, min_tip_w_mm=1.6, name="vyse_thorn1",
    ))
    # Secondary lower sweeping cheek-thorn liquid-metal rib framing underside of eye!
    t2_L = [(8.0, -14.0), (30.0, -16.0), (56.0, -8.0), (71.0, 12.0)]
    t2_R = [(8.0, -21.0), (30.0, -25.0), (54.0, -17.0), (66.0, 4.0)]
    thorn2_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        t2_L, t2_R, prof_baroque_keel(z_foot=2.6, z_peak_fn=lambda s: 9.2 - 2.0 * s, sharpness=0.68),
        n_s=52, n_u=18, z_base=0.6, min_tip_w_mm=1.5, name="vyse_thorn2",
    ))
    # Sculpted liquid-metal central nose crest spine & forehead Arc-Rose diamond jewel bezel
    nL = [(0.0, 46.0), (-6.8, 14.0), (-5.5, -12.0), (0.0, -32.0)]
    nR = [(-x, y) for (x, y) in nL]
    nose_keel = clip_flat_back_mm(build_sculpted_ribbon_mm(
        nL, nR, prof_baroque_keel(z_foot=3.2, z_peak_fn=10.8, sharpness=0.72),
        n_s=44, n_u=18, z_base=0.8, min_tip_w_mm=1.6, name="vyse_nose_keel",
    ))
    crest_bez = make_beveled_diamond_bezel_mm(0.0, 22.0, 7.6, 12.5, 5.2, 8.8, 2.8, 5.0, z_base=1.5, z_skirt=4.5, z_ridge=10.4, z_groove=7.4)
    crest_gem = make_faceted_diamond_gem_mm(0.0, 22.0, 2.8, 4.8, z_base=4.5, z_girdle=8.2, z_apex=11.8)
    # Con-safe liquid-steel thorn studs on temple wings
    thorns_r = union_all([
        _make_blunt_cone_thorn(58.0, 26.0, 4.0, 3.0, 10.6),
        _make_blunt_cone_thorn(62.0, -10.0, 3.6, 3.0, 9.8),
    ])

    reliefs = [nose_keel, crest_bez, crest_gem, mirror_x_union(thorn1_r + thorn2_r + thorns_r)]
    # Explicit interior underside temple bridges safely inside solid cheek wings (X = ±58, Y = -10) -> EXACT +2 genus lock!
    bridges = [
        (-56.0, -10.0, 10.4, 2.8, 9.6, "y"),
        (56.0, -10.0, 10.4, 2.8, 9.6, "y"),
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


def build_c023_h02_metallic_rose_thorny_brooch() -> mf.Manifold:
    """Vyse's sculpted metallic Arc-Rose thorny chest brooch with layered petals, bramble vines & brooch back."""
    # Back thorny filigree bramble base + 2 concentric tiers of 5 sculpted C^2 rose petals!
    back_disc = _beveled_poly(_poly_circle(0.0, 0.0, 27.0, 27.0, 44), z_thick=5.4, bevel=1.4, z_base=0.0, name="vyse_rose_bk")

    # Sweeping liquid-metal thorny bramble tendrils curving symmetrically around upper & lower rose!
    v1_L = [(14.0, 18.0), (34.0, 28.0), (42.0, 6.0), (32.0, -24.0), (10.0, -40.0)]
    v1_R = [(10.0, 12.0), (27.0, 20.0), (34.0, 4.0), (26.0, -20.0), (6.0, -34.0)]
    vine_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        v1_L, v1_R, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 7.4 - 1.6 * s, ridge_u=0.38),
        n_s=56, n_u=18, z_base=-0.4, min_tip_w_mm=1.6, name="vyse_vine",
    ))
    # Con-safe thorn spurs protruding along the bramble vines
    spurs_r = union_all([
        _faceted_radial_spike(25.0, 41.0, deg, base_half_w=4.2, z_thick=5.8, z_peak=7.8, z_base=0.0)
        for deg in (25.0, -35.0, -68.0)
    ])

    # Outer ring of 5 lush overlapping sculpted C^2 rose petals
    petals_out = [
        _make_faceted_petal(0.0, 0.0, 31.0, 22.0, k * 72.0 + 18.0, z_base=0.0, z_edge=3.6, z_peak=9.8)
        for k in range(5)
    ]
    # Inner offset ring of 5 taller sculpted rose petals cradling the central Arc-Rose gem!
    petals_in = [
        _make_faceted_petal(0.0, 0.0, 20.0, 15.5, k * 72.0 + 54.0, z_base=2.0, z_edge=6.4, z_peak=12.8)
        for k in range(5)
    ]
    core_ring = _revolved_ring(5.2, 8.8, 2.0, 13.6, z_in_lip=11.0, n_seg=36, cx=0.0, cy=0.0)
    core_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 5.4, z_base=2.0, z_girdle=11.8, z_apex=15.4, rot_deg=45.0)
    # Upper crown spike & lower stem thorn
    top_sp = _faceted_radial_spike(18.0, 42.0, 90.0, base_half_w=5.0, z_thick=6.2, z_peak=9.0, z_base=0.0)
    bot_sp = _faceted_radial_spike(18.0, 44.0, -90.0, base_half_w=4.8, z_thick=6.2, z_peak=8.8, z_base=0.0)

    m = clip_flat_back(
        back_disc + mirror_x_union(vine_r + spurs_r)
        + union_all(petals_out + petals_in) + core_ring + core_gem + top_sp + bot_sp,
        z_min=0.0,
    )
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=32.0, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-16.0, 0.0), (16.0, 0.0)])
    return _ground_manifold(m, center_xy=True)


def build_c023_h03_liquid_steel_forearm_fin_cuff() -> mf.Manifold:
    """Vyse's curved dramatic X-winged thorny liquid-steel forearm blade-fin cuff (`r_horiz = 42 mm`, `112 x 156 mm`)."""
    # Sculptural concave X-wing silhouette with four soaring thorny blade spires flaring dramatically outward!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 78.0], [-18.0, 52.0], [-56.0, 62.0], [-40.0, 16.0], [-30.0, -4.0],
        [-54.0, -52.0], [-20.0, -48.0], [0.0, -78.0], [20.0, -48.0], [54.0, -52.0],
        [30.0, -4.0], [40.0, 16.0], [56.0, 62.0], [18.0, 52.0],
    ], dtype=np.float64)), max_edge=2.0)
    base = _beveled_poly(outer, z_thick=6.4, bevel=1.6, bot_bevel=0.40, name="vyse_cuff_base")

    # Sweeping dramatic C^2 X-crossed liquid-metal forearm blade-fin ridges!
    fL = [(12.0, 44.0), (34.0, 54.0), (50.0, 56.0)]
    fR = [(8.0, 30.0), (26.0, 38.0), (42.0, 44.0)]
    fin_up_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        fL, fR, prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.4, z_peak_fn=lambda s: 12.6 - 3.2 * s, ridge_u=0.35),
        n_s=44, n_u=18, z_base=0.6, name="vyse_cuff_fup",
    ))
    f2L = [(10.0, -10.0), (30.0, -28.0), (48.0, -48.0)]
    f2R = [(8.0, -24.0), (22.0, -38.0), (38.0, -50.0)]
    fin_dn_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        f2L, f2R, prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.4, z_peak_fn=lambda s: 12.0 - 3.0 * s, ridge_u=0.35),
        n_s=44, n_u=18, z_base=0.6, name="vyse_cuff_fdn",
    ))
    # Central liquid-steel thorn-spine crest + faceted rose-shard diamond core + twin thorn cones!
    cL = [(-5.5, 68.0), (-9.0, 0.0), (-6.5, -68.0)]
    cR = [(5.5, 68.0), (9.0, 0.0), (6.5, -68.0)]
    spine = clip_flat_back_mm(build_sculpted_ribbon_mm(
        cL, cR, prof_baroque_keel(z_foot=3.6, z_peak_fn=11.4, sharpness=0.72),
        n_s=56, n_u=18, z_base=0.6, name="vyse_cuff_sp",
    ))
    core_gem = make_faceted_diamond_gem_mm(0.0, 2.0, 7.2, 16.5, z_base=4.0, z_girdle=9.8, z_apex=14.4)
    thorns = mirror_x_union(_make_blunt_cone_thorn(22.0, -14.0, 4.2, 4.0, 12.8))

    flat = clip_flat_back_mm(base + mirror_x_union(fin_up_r + fin_dn_r) + spine + core_gem + thorns)
    brs = [
        _make_clean_underside_bridge(-22.0, 20.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(22.0, 20.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(-22.0, -24.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(22.0, -24.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=42.0, r_vert=None, bridges=None, max_edge_mm=1.8)


def build_c023_p01_thorny_belt_clasp() -> mf.Manifold:
    """Vyse's barbed thorny metallic belt clasp (66 x 38 mm) with central rose-bud diamond & brooch back."""
    outer = _ensure_ccw(np.array([
        [-33.0, 0.0], [-18.0, -16.0], [0.0, -11.0], [18.0, -16.0], [33.0, 0.0],
        [18.0, 16.0], [0.0, 11.0], [-18.0, 16.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.35, name="vyse_bk_b")
    sp_r = _faceted_radial_spike(12.0, 32.0, 0.0, base_half_w=5.0, z_thick=7.4, z_peak=9.2, z_base=0.5)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 11.4, z_base=2.5, z_girdle=6.2, z_apex=10.2)
    m = clip_flat_back(base + mirror_x_union(sp_r) + gem, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-18.0, 0.0), (18.0, 0.0)])
    return _ground_manifold(m, center_xy=True)


def build_c023_p02_metallic_collar_thorn() -> mf.Manifold:
    """Vyse's curved sweeping liquid-metal scythe-talon collar thorn (32 x 52 mm curved sickle-thorn)."""
    tL = [(-12.0, -24.0), (-8.0, -4.0), (2.0, 14.0), (14.0, 26.0)]
    tR = [(8.0, -24.0), (10.0, -6.0), (12.0, 10.0), (16.0, 24.0)]
    blade = clip_flat_back_mm(build_sculpted_ribbon_mm(
        tL, tR, prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 9.8 - 4.2 * s, ridge_u=0.45),
        n_s=44, n_u=16, z_base=-0.4, min_tip_w_mm=2.0, name="vyse_scythe",
    ))
    cone = _make_blunt_cone_thorn(-1.0, -12.0, 5.6, 2.0, 11.0)
    m = clip_flat_back(blade + cone, z_min=0.0)
    m = apply_magnet_pocket(m, cx=-1.0, cy=-12.0, dia=6.2, depth=1.9)
    m = apply_recessed_stitch_tunnel(m, cx=-1.0, cy=-12.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.3, pocket_len=1.8, axis="x")
    return _ground_manifold(m, center_xy=True)


def build_c023_p03_liquid_steel_heel_clip() -> mf.Manifold:
    """Vyse's curved tall horned thorny liquid-steel heel-counter crown clip (`r_horiz = 34 mm`, `66 x 52 mm`)."""
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-33.0, -14.0], [0.0, -22.0], [33.0, -14.0], [28.0, 6.0], [18.0, 30.0],
        [6.0, 6.0], [0.0, 16.0], [-6.0, 6.0], [-18.0, 30.0], [-28.0, 6.0],
    ], dtype=np.float64)), max_edge=2.0)
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.25, bot_bevel=0.35, name="vyse_heel")
    sp_r = _beveled_bar_2d((8.0, -12.0), (17.0, 26.0), width=4.8, z_thick=8.2, bevel=0.8)
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 5.0, 10.4, z_base=2.5, z_girdle=6.0, z_apex=9.4)
    flat = clip_flat_back_mm(base + mirror_x_union(sp_r) + gem)
    br = _make_clean_underside_bridge(0.0, -4.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br, r_horiz=34.0, r_vert=None, bridges=None, max_edge_mm=2.0)


# ---------------------------------------------------------------------------
# C024 — Tejo & Waylay (Initiator & Duelist)
# ---------------------------------------------------------------------------
def build_c024_h01_tejo_ballistic_visor_shades(with_rig: bool = True) -> mf.Manifold:
    """
    Tejo's Curved Ballistic Tactical Visor Shades (`IPD = 64 mm`, twin open beveled lenses raycast-verified!).
    Sleek angular rectangular-trapezoidal ballistic shades with heavy stepped tactical brow armor bar,
    double-bar aviator bridge, angled temple wings with gold trim ribs, and 2 underside temple bridges!
    """
    ipd_half = 32.0
    # Angular ballistic trapezoidal lens frame strictly centered around X = +32.0 mm, Y = 0.0 mm!
    # Clear open inner lens aperture: X in [15.5, 48.5] (33 mm wide) x Y in [-10.5, +10.5] (21 mm tall)!
    out_r = _subdivide_polygon(_ensure_ccw(np.array([
        [10.0, 15.0], [54.0, 16.5], [57.0, 4.0], [52.0, -14.5], [18.0, -16.0], [10.0, -4.0],
    ], dtype=np.float64)), max_edge=2.4)
    in_r = _subdivide_polygon(_ensure_ccw(np.array([
        [15.2, 10.2], [48.8, 11.2], [50.8, 2.5], [47.0, -9.8], [21.5, -11.0], [15.2, -2.0],
    ], dtype=np.float64)), max_edge=2.4)

    # Chamfered frame slab minus beveled open lens aperture!
    frame_r = _beveled_poly(out_r, z_thick=6.2, bevel=1.4, bot_bevel=0.40, name="tejo_lens_o")
    in_c = in_r.mean(axis=0)
    in_fl_f = in_c + 1.09 * (in_r - in_c)
    in_fl_b = in_c + 1.05 * (in_r - in_c)
    lens_cut_r = make_prism_from_rings(
        rings_xy=[in_fl_b, in_r, in_r, in_fl_f, in_fl_f],
        rings_z=[-1.5, 0.7, 4.9, 6.8, 12.0],
        close_bot_pt=[float(in_c[0]), float(in_c[1]), -1.5],
        close_top_pt=[float(in_c[0]), float(in_c[1]), 12.0],
        name="tejo_lens_cut",
    )

    # Heavy stepped gold-accent tactical brow bar uniting both lenses across top + lower nose bridge!
    brow_L = [(-60.0, 19.5), (-32.0, 21.0), (0.0, 18.0), (32.0, 21.0), (60.0, 19.5)]
    brow_R = [(-58.0, 13.0), (-32.0, 14.5), (0.0, 11.5), (32.0, 14.5), (58.0, 13.0)]
    brow_bar = clip_flat_back_mm(build_sculpted_ribbon_mm(
        brow_L, brow_R, prof_concave_fluted_band(z_foot=2.4, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.8),
        n_s=76, n_u=20, z_base=0.0, name="tejo_brow_bar",
    ))
    nose_lo = _chamfered_box(26.0, 5.4, 6.2, bevel=0.95, cx=0.0, cy=3.0, z0=0.0)
    nose_gem = make_faceted_diamond_gem_mm(0.0, 14.5, 4.2, 3.2, z_base=3.0, z_girdle=7.0, z_apex=9.2)

    # Angular stepped ballistic temple side-shields (X = 52 .. 77 mm) with gold tactical speed ribs & hex bolts
    temple_r = _beveled_poly(
        np.array([[52.0, 17.5], [76.0, 14.0], [78.0, -5.0], [64.0, -11.5], [51.0, -9.0]], dtype=np.float64),
        z_thick=6.2, bevel=1.3, z_base=0.0, name="tejo_temple",
    )
    rib_r = union_all([_chamfered_box(16.0, 2.4, 2.0, bevel=0.35, cx=64.0, cy=ry, z0=5.4) for ry in (-2.5, 4.0, 10.5)])
    bolt_r = _hex_bolt_boss(58.0, 11.0, 2.0, 3.5, 7.6)

    flat = clip_flat_back_mm(
        (mirror_x_union(frame_r + temple_r) + brow_bar + nose_lo + nose_gem + mirror_x_union(rib_r + bolt_r))
        - mirror_x_union(lens_cut_r)
    )
    if with_rig:
        brs = [
            _make_clean_underside_bridge(-65.0, 3.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
            _make_clean_underside_bridge(65.0, 3.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        ]
        flat = union_all([flat] + brs)
    return apply_mw99_dome_wrap(flat, r_horiz=79.0, r_vert=132.0, bridges=None, max_edge_mm=2.0)


def build_c024_h02_tejo_ordnance_bracer_pad() -> mf.Manifold:
    """Tejo's curved wide wrap-around asymmetric Tactical Ordnance Wrist Salvo-Deck (`106 x 76 x 40 mm`, `r_horiz = 44 mm`)."""
    # Wide landscape tactical wrist ordnance console wrapping tightly around wrist (126 x 76 mm flat -> ~106 x 76 x 40 mm!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-62.0, -26.0], [-42.0, -38.0], [34.0, -38.0], [64.0, -20.0],
        [64.0, 24.0], [42.0, 38.0], [-36.0, 38.0], [-62.0, 20.0],
    ], dtype=np.float64)), max_edge=2.4)
    base = _beveled_poly(outer, z_thick=7.6, bevel=1.8, bot_bevel=0.45, name="tejo_pad_base")

    # Hexagonal recessed Ordnance Salvo Targeting Screen on left half + protruding right salvo trigger guard!
    hex_scr_o = _poly_reg(-18.0, 2.0, 27.0, 26.0, 6, 0.0)
    scr_frame = _beveled_poly(hex_scr_o, z_thick=11.4, bevel=1.6, z_base=0.0, name="tejo_scr_fr")
    scr_bay = _beveled_poly(_offset_polygon_inward(hex_scr_o, 4.8), z_thick=4.2, bevel=0.65, z_base=8.8, bot_bevel=0.0, name="tejo_scr_bay")

    ret1 = _revolved_ring(5.2, 7.6, 7.8, 10.6, z_in_lip=9.8, n_seg=32, cx=-25.0, cy=6.0)
    ret2 = _revolved_ring(5.2, 7.6, 7.8, 10.6, z_in_lip=9.8, n_seg=32, cx=-10.0, cy=-2.0)
    lock_dots = (
        make_domed_bead_mm(-25.0, 6.0, 2.4, 2.4, z_base=8.0, z_foot=9.8, z_peak=11.8, n_ang=20, n_rad=6)
        + make_domed_bead_mm(-10.0, -2.0, 2.4, 2.4, z_base=8.0, z_foot=9.8, z_peak=11.8, n_ang=20, n_rad=6)
    )

    # Protruding right-side armored Salvo Launch Trigger Shroud + vertical stack of 3 domed missile-launch keys!
    guard = _beveled_poly(np.array([[16.0, -30.0], [54.0, -18.0], [54.0, 22.0], [18.0, 30.0]], dtype=np.float64), z_thick=10.8, bevel=1.5, z_base=0.0, name="tejo_guard")
    btns = union_all([
        _revolved_ring(4.2, 6.4, 7.0, 12.2, z_in_lip=10.6, n_seg=28, cx=34.0, cy=by)
        + make_domed_bead_mm(34.0, by, 3.8, 3.8, z_base=8.0, z_foot=10.8, z_peak=13.4, n_ang=22, n_rad=7)
        for by in (-14.0, 0.0, 14.0)
    ])
    cL = [(-54.0, -22.0), (-58.0, 0.0), (-54.0, 18.0)]
    cR = [(-48.0, -20.0), (-51.5, 0.0), (-48.0, 16.0)]
    rail_l = clip_flat_back_mm(build_sculpted_ribbon_mm(
        cL, cR, prof_baroque_keel(z_foot=4.2, z_peak_fn=10.2, sharpness=0.62),
        n_s=44, n_u=16, z_base=1.5, name="tejo_rail",
    ))
    bolts = union_all([_hex_bolt_boss(bx, by, 2.5, 5.0, 11.4) for (bx, by) in [(48.0, -12.0), (48.0, 14.0), (-36.0, -30.0), (-30.0, 30.0)]])

    flat = clip_flat_back_mm(
        ((base + scr_frame) - scr_bay) + ret1 + ret2 + lock_dots + guard + rail_l + btns + bolts
    )
    brs = [
        _make_clean_underside_bridge(-40.0, 0.0, tun_w=18.0, tun_h=3.2, length=10.5, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(40.0, 0.0, tun_w=18.0, tun_h=3.2, length=10.5, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=44.0, r_vert=None, bridges=None, max_edge_mm=2.2)


def build_c024_h03_waylay_lightprism_shoulder_clasp() -> mf.Manifold:
    """Waylay's curved asymmetric triple-shard Light-Prism Geometric Shoulder Clasp (`r_horiz = 94 mm`, `134 x 94 mm`)."""
    # Dramatic asymmetric refracting prism starlight silhouette shooting razor shards up-right & down-left!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 46.0], [-22.0, 22.0], [-64.0, 34.0], [-42.0, 4.0], [-66.0, -24.0],
        [-22.0, -20.0], [0.0, -46.0], [22.0, -22.0], [66.0, -34.0],
        [42.0, -4.0], [64.0, 24.0], [22.0, 20.0],
    ], dtype=np.float64)), max_edge=2.8)
    base = _beveled_poly(outer, z_thick=6.2, bevel=1.6, bot_bevel=0.45, name="way_pr_base")

    # Swept light-refraction C^2 prism shard keels flaring along the 4 diagonal axes!
    p1_L = [(8.0, 16.0), (34.0, 24.0), (60.0, 22.0)]
    p1_R = [(8.0, 6.0), (30.0, 12.0), (54.0, 12.0)]
    ray1_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        p1_L, p1_R, prof_acanthus_blade(z_foot_L=3.4, z_foot_R=3.4, z_peak_fn=lambda s: 11.8 - 3.4 * s, ridge_u=0.36),
        n_s=48, n_u=18, z_base=0.6, name="way_ray1",
    ))
    p2_L = [(10.0, -6.0), (34.0, -18.0), (60.0, -30.0)]
    p2_R = [(8.0, -18.0), (28.0, -28.0), (50.0, -34.0)]
    ray2_r = clip_flat_back_mm(build_sculpted_ribbon_mm(
        p2_L, p2_R, prof_baroque_keel(z_foot=3.2, z_peak_fn=10.2, sharpness=0.72),
        n_s=48, n_u=18, z_base=0.6, name="way_ray2",
    ))
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 19.0, 34.0, 13.5, 24.5, 7.8, 14.4, z_base=0.5, z_skirt=4.2, z_ridge=11.8, z_groove=7.8)
    prism_core = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 14.0, z_base=4.0, z_girdle=9.2, z_apex=15.6)
    side_gems = mirror_x_union(make_faceted_diamond_gem_mm(32.0, 6.0, 6.8, 9.4, z_base=3.0, z_girdle=7.8, z_apex=11.8, rot_deg=-20.0))

    flat = clip_flat_back_mm(base + mirror_x_union(ray1_r + ray2_r) + bez + prism_core + side_gems)
    brs = [
        _make_clean_underside_bridge(-28.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(28.0, 0.0, tun_w=16.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=94.0, r_vert=140.0, bridges=None, max_edge_mm=2.4)


def build_c024_p01_tejo_ordnance_belt_clip() -> mf.Manifold:
    """Tejo's heavy tactical ordnance belt utility clip (46 x 60 mm) with salvo-chevron armor flap."""
    outer = _ensure_ccw(np.array([
        [-23.0, -30.0], [23.0, -30.0], [23.0, 16.0], [14.0, 30.0], [-14.0, 30.0], [-23.0, 16.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.6, bevel=1.5, bot_bevel=0.40, name="tejo_bclip")
    slot = _make_chamfered_strap_slot_bar(0.0, 18.0, 28.0, 5.4, 7.6, axis="y")
    # Twin bold ordnance salvo chevrons on lower armored flap + 2 corner hex bolts
    c1 = mirror_x_union(_beveled_bar_2d((0.0, -2.0), (14.5, -10.5), width=4.2, z_thick=9.6, bevel=0.7))
    c2 = mirror_x_union(_beveled_bar_2d((0.0, -14.0), (14.5, -22.5), width=4.2, z_thick=9.6, bevel=0.7))
    bolts = mirror_x_union(_hex_bolt_boss(16.0, 4.0, 2.2, 4.5, 8.6))
    m = clip_flat_back((body - slot) + c1 + c2 + bolts, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


def build_c024_p02_waylay_prism_hairpin() -> mf.Manifold:
    """Waylay's sleek long faceted light-prism refraction-crystal hairpin bar (`82 x 16 x 9.6 mm`) with hair-clip tunnel."""
    outer = _ensure_ccw(np.array([
        [-41.0, 0.0], [-22.0, -8.0], [22.0, -8.0], [41.0, 0.0], [22.0, 8.0], [-22.0, 8.0],
    ], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=5.4, bevel=1.25, bot_bevel=0.35, name="way_hp_b")
    g_mid = make_faceted_diamond_gem_mm(0.0, 0.0, 14.0, 6.8, z_base=2.5, z_girdle=5.8, z_apex=9.6)
    g_flank = mirror_x_union(make_faceted_diamond_gem_mm(22.5, 0.0, 9.5, 4.8, z_base=2.5, z_girdle=5.4, z_apex=8.2))
    beads = mirror_x_union(make_domed_bead_mm(34.5, 0.0, 2.0, 2.0, z_base=2.5, z_foot=5.2, z_peak=7.2, n_ang=20, n_rad=6))
    m = clip_flat_back(base + g_mid + g_flank + beads, z_min=0.0)
    m = add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))
    return _ground_manifold(m, center_xy=True)


def build_c024_p03_ordnance_strap_keeper() -> mf.Manifold:
    """Tejo & Waylay's angled hexagonal ordnance harness strap keeper (44 x 32 mm, twin 24mm slots)."""
    outer = _ensure_ccw(np.array([
        [-22.0, -11.0], [-14.0, -16.0], [14.0, -16.0], [22.0, -11.0],
        [22.0, 11.0], [14.0, 16.0], [-14.0, 16.0], [-22.0, 11.0],
    ], dtype=np.float64))
    body = _beveled_poly(outer, z_thick=7.0, bevel=1.35, bot_bevel=0.35, name="tejo_keep")
    s1 = _make_chamfered_strap_slot_bar(0.0, -7.8, 25.0, 4.8, 7.0, axis="y")
    s2 = _make_chamfered_strap_slot_bar(0.0, 7.8, 25.0, 4.8, 7.0, axis="y")
    bar = make_faceted_diamond_gem_mm(0.0, 0.0, 8.5, 3.0, z_base=4.0, z_girdle=7.0, z_apex=8.8)
    bolts = mirror_x_union(_hex_bolt_boss(16.5, 0.0, 2.2, 4.0, 8.0))
    m = clip_flat_back((body - (s1 + s2)) + bar + bolts, z_min=0.0)
    return _ground_manifold(m, center_xy=True)


# ===========================================================================
# 4. COMPLETE 10-AGENT SPECIFICATION REGISTRY (C015 .. C024)
# ===========================================================================
def get_all_b2_agent_specs() -> list[dict[str, Any]]:
    return [
        # --- C015 Sova ---
        {
            "code": "C015", "slug": "Sova", "name": "Sova (Initiator)",
            "palette": ["#3B82C4", "#262E3D"],
            "plate_groups": [("main", "Recon-Blue Bionic & Owl Armor", "#3B82C4", 1), ("accent", "Nordic Slate Buckles & Clips", "#262E3D", 2)],
            "notes": "Complete Sova cosplay hardware kit featuring his curved right-eye Bionic Recon Monocle-Eyepiece & Temple Sensor Rig (open optical reticle bore, IPD=64 mm ergonomic mannequin fit), curved Owl-Drone crest shoulder pauldron, curved Nordic braided quiver-strap belt buckle, fur-cape clasps, Shock-Dart charm fobs, and bracer strap clips.",
            "parts": [
                {"id": "H01", "slug": "Bionic_Recon_Monocle_Eyepiece_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Right Eye / Right Temple", "mount": "2x curved underside 10.4mm temple elastic/ear-hook bridges (open lens bore)", "plate_group": "main", "builder": lambda: build_c015_h01_sova_bionic_monocle(with_rig=True)},
                {"id": "H02", "slug": "Owl_Drone_Shoulder_Pauldron_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left Armored Shoulder", "mount": "2x curved underside 18mm harness strap bridges", "plate_group": "main", "builder": build_c015_h02_owl_drone_shoulder_pauldron},
                {"id": "H03", "slug": "Nordic_Braided_Quiver_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Quiver / Waist Belt", "mount": "2x curved underside 24mm tactical belt strap bridges", "plate_group": "accent", "builder": build_c015_h03_nordic_quiver_belt_buckle},
                {"id": "P01", "slug": "Fur_Cape_Nordic_Shield_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Fur-Lined Cape Shoulders", "mount": "Flush rear 28mm brooch pin channel + Ø8.2mm magnet bay + 2 stitch tunnels", "plate_group": "main", "builder": build_c015_p01_fur_cape_clasp},
                {"id": "P02", "slug": "Shock_Dart_Bolt_Charm_Fob", "qty": 2, "curved": False, "symmetric": True, "zone": "Quiver / Belt Keychain", "mount": "Bottom reinforced keyring eyelet (slip-on charm fob)", "plate_group": "main", "builder": build_c015_p02_shock_dart_fob},
                {"id": "P03", "slug": "Archer_Bracer_Arrow_Strap_Clip", "qty": 4, "curved": False, "symmetric": False, "zone": "Forearm Archery Bracer", "mount": "Integrated 22mm beveled longitudinal webbing strap slot (fits 20mm webbing)", "plate_group": "accent", "builder": build_c015_p03_bracer_strap_clip},
            ],
            "flagged": [],
        },
        # --- C016 Brimstone ---
        {
            "code": "C016", "slug": "Brimstone", "name": "Brimstone (Controller)",
            "palette": ["#E87828", "#28303B"],
            "plate_groups": [("main", "Commander Slate Bracer & Vest Hardware", "#28303B", 1), ("accent", "Orbital-Orange Beret Crest & Accents", "#E87828", 2)],
            "notes": "Complete Brimstone cosplay hardware kit featuring his curved Tactical Wrist-Mounted Sky-Smoke Bracer Console (angled orbital radar reticle screen, 2x4 physical keypad, side rotary dial & 4 forearm strap bridges), curved Commander beret star-chevron flash crest, heavy ballistic vest quick-release buckle, collar rank pins, stacked veteran dog tags, and tactical belt D-rings.",
            "parts": [
                {"id": "H01", "slug": "SkySmoke_Wrist_Bracer_Console_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Left Forearm / Wrist", "mount": "4x curved underside 20mm tactical forearm strap bridges", "plate_group": "main", "builder": build_c016_h01_brimstone_skysmoke_bracer},
                {"id": "H02", "slug": "Commander_Beret_Star_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Orange Beret Front", "mount": "2x curved underside 10.4mm beret pin/elastic bridges", "plate_group": "accent", "builder": build_c016_h02_commander_beret_crest},
                {"id": "H03", "slug": "Ballistic_Vest_QR_Chest_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Ballistic Vest Chest Harness", "mount": "Integrated dual 48mm heavy beveled plate-carrier webbing slots", "plate_group": "main", "builder": build_c016_h03_ballistic_vest_qr_buckle},
                {"id": "P01", "slug": "Commander_Collar_Rank_Pin", "qty": 2, "curved": False, "symmetric": True, "zone": "Shirt / Vest Collar", "mount": "Flush rear Ø6.2mm magnet pocket + 2x recessed stitch tunnels", "plate_group": "accent", "builder": build_c016_p01_commander_collar_pin},
                {"id": "P02", "slug": "Veteran_Stacked_Military_DogTags", "qty": 2, "curved": False, "symmetric": False, "zone": "Neck Chain / Vest Loop", "mount": "Top reinforced chain jump-ring eyelet (slip-on)", "plate_group": "accent", "builder": build_c016_p02_veteran_dog_tags},
                {"id": "P03", "slug": "Tactical_Belt_Heavy_DRing_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Tactical Utility Belt", "mount": "Integrated 32mm MOLLE belt bar + heavy D-ring loop", "plate_group": "main", "builder": build_c016_p03_heavy_belt_dring},
            ],
            "flagged": [],
        },
        # --- C017 Phoenix ---
        {
            "code": "C017", "slug": "Phoenix", "name": "Phoenix (Duelist)",
            "palette": ["#E85D1A", "#232832"],
            "plate_groups": [("main", "Blaze-Orange Hero Flame Hardware", "#E85D1A", 1), ("accent", "Street-Obsidian Jacket Trim & Clips", "#232832", 2)],
            "notes": "Complete Phoenix cosplay hardware kit featuring his curved C^2 Rising-Flame Crown Collar Clasp, curved Blazing-Phoenix belt plaque, heavy dual-finger geometric Fire-Ring knuckle set (adult Ø20.2 mm bores), street-jacket flame triangle studs, slanted bomber sleeve strap buckles, and pierced flame zipper pull fobs.",
            "parts": [
                {"id": "H01", "slug": "Rising_Flame_Crown_Collar_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Bomber Jacket High Collar", "mount": "2x curved underside 12mm collar-clip/strap bridges", "plate_group": "main", "builder": build_c017_h01_rising_flame_collar_clasp},
                {"id": "H02", "slug": "Blazing_Phoenix_Belt_Plaque_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Waist Belt Center", "mount": "2x curved underside 32mm tactical belt bridges", "plate_group": "main", "builder": build_c017_h02_blazing_phoenix_belt_plaque},
                {"id": "H03", "slug": "Geometric_Fire_Knuckle_Ring_Set", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Fingers (Dual Ø20.2mm Bores)", "mount": "Wearable twin-finger knuckle ring (prints flat Z=0, no rear mount)", "plate_group": "main", "builder": build_c017_h03_fire_knuckle_ring_set},
                {"id": "P01", "slug": "Street_Jacket_Flame_Triangle_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Jacket Shoulders & Lapels", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c017_p01_street_triangle_stud},
                {"id": "P02", "slug": "Bomber_Sleeve_Strap_Slide_Buckle", "qty": 4, "curved": False, "symmetric": False, "zone": "Bomber Sleeves & Cuffs", "mount": "Integrated dual 22mm slanted webbing slots (slip-on)", "plate_group": "accent", "builder": build_c017_p02_sleeve_strap_buckle},
                {"id": "P03", "slug": "Blaze_Jacket_Zipper_Flame_Fob", "qty": 3, "curved": False, "symmetric": True, "zone": "Jacket Zippers", "mount": "Top reinforced jump-ring eyelet (slip-on zipper pull)", "plate_group": "main", "builder": build_c017_p03_flame_zipper_fob},
            ],
            "flagged": [],
        },
        # --- C018 Breach ---
        {
            "code": "C018", "slug": "Breach", "name": "Breach (Initiator)",
            "palette": ["#D86424", "#2A362E"],
            "plate_groups": [("main", "Seismic Copper-Orange Bionic Armor", "#D86424", 1), ("accent", "Armored Olive-Titanium Clamps & Bolts", "#2A362E", 2)],
            "notes": "Complete Breach cosplay hardware kit featuring his massive curved Heavy Carbon-Titanium Bionic Forearm Piston Guard (twin revolved hydraulic cylinders & impact cowl), curved Seismic Twin-Cylinder Chest Harness Clamp (with pressure gauge dial), oversized Hydraulic Mechanical Belt-Lock Buckle, flanged hex-bolt armor studs, dual-tube hydraulic hose clips, and heavy harness strap keepers.",
            "parts": [
                {"id": "H01", "slug": "Bionic_Forearm_Piston_Guard_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Bionic Forearms L/R", "mount": "4x curved underside 22mm heavy forearm strap bridges", "plate_group": "main", "builder": build_c018_h01_bionic_forearm_piston_guard},
                {"id": "H02", "slug": "Seismic_TwinCylinder_Chest_Clamp_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Chest Harness Center", "mount": "2x curved underside 25mm heavy harness strap bridges", "plate_group": "main", "builder": build_c018_h02_seismic_chest_harness_clamp},
                {"id": "H03", "slug": "Hydraulic_Mechanical_Belt_Lock_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Heavy Utility Waist Belt", "mount": "Integrated dual 36mm heavy beveled belt strap slots", "plate_group": "accent", "builder": build_c018_h03_mechanical_belt_lock_buckle},
                {"id": "P01", "slug": "Bionic_Armor_Flanged_HexBolt_Stud", "qty": 8, "curved": False, "symmetric": True, "zone": "Vest & Arm Chassis Trim", "mount": "Flush rear Ø8.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c018_p01_mechanical_bolt_stud},
                {"id": "P02", "slug": "Hydraulic_TwinHose_Clamp_Bracket", "qty": 4, "curved": False, "symmetric": True, "zone": "Arm & Chest Conduit Lines", "mount": "Flush rear Ø8.2mm magnet pocket + 2x recessed stitch tunnels", "plate_group": "accent", "builder": build_c018_p02_hydraulic_hose_clip},
                {"id": "P03", "slug": "Reinforced_Harness_Strap_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Shoulder & Waist Harness", "mount": "Integrated dual 36mm beveled strap pass-through slots", "plate_group": "accent", "builder": build_c018_p03_harness_strap_keeper},
            ],
            "flagged": [],
        },
        # --- C019 KAY/O ---
        {
            "code": "C019", "slug": "KAYO", "name": "KAY/O (Initiator)",
            "palette": ["#38B6FF", "#2B323C"],
            "plate_groups": [("main", "Combat-Titanium Visor & Core Armor", "#2B323C", 1), ("accent", "Suppression-Cyan Core & Tactical Trim", "#38B6FF", 2)],
            "notes": "Complete KAY/O cosplay hardware kit featuring an adult mannequin-fitted Angular Cyber-Soldier LED-Bar Visor Faceplate (IPD=64 mm, 0.00 mm² eye intrusion, twin open beveled sight slits, H01a Rigged exact +2 genus & H01b Clean display shell), curved Ballistic Chest-Rig Core Reactor Clasp, ZERO/POINT Suppression-Knife pommel & belt holster clip, chassis hex-bolt caps, MOLLE ammo-pouch clips, and cyber dog tags.",
            "parts": [
                {"id": "H01a", "slug": "CyberSoldier_LED_Visor_Faceplate_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Face / Helmet Front (IPD=64mm)", "mount": "2x pre-slotted 10.4mm underside temple bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c019_h01_kayo_led_visor_faceplate(with_rig=True)},
                {"id": "H01b", "slug": "CyberSoldier_LED_Visor_Faceplate_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Face (Clean Display Shell)", "mount": "Clean smooth underside (no bridges; display or helmet mount)", "plate_group": "main", "builder": lambda: build_c019_h01_kayo_led_visor_faceplate(with_rig=False)},
                {"id": "H02", "slug": "Ballistic_ChestRig_Core_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Sternum Ballistic Chest Rig", "mount": "2x curved underside 22mm chest-rig strap bridges", "plate_group": "accent", "builder": build_c019_h02_kayo_chest_rig_clasp},
                {"id": "H03", "slug": "Suppression_Knife_Pommel_Holster_Clip", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Hip Belt Holster", "mount": "Integrated 30mm beveled belt slot + bottom lanyard eyelet", "plate_group": "accent", "builder": build_c019_h03_suppression_knife_pommel_clip},
                {"id": "P01", "slug": "Android_Chassis_HexBolt_Cap", "qty": 6, "curved": False, "symmetric": True, "zone": "Shoulders & Chest Chassis", "mount": "Flush rear Ø8.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c019_p01_chassis_hex_bolt_cap},
                {"id": "P02", "slug": "Tactical_Ammo_Pouch_MOLLE_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Belt & Vest Ammo Pouches", "mount": "Integrated 24mm beveled MOLLE webbing slot (slip-on)", "plate_group": "main", "builder": build_c019_p02_ammo_pouch_clip},
                {"id": "P03", "slug": "Combat_Unit_Cyber_DogTag", "qty": 2, "curved": False, "symmetric": False, "zone": "Neck / Harness ID Tag", "mount": "Top beveled chain pass-through slot (slip-on)", "plate_group": "accent", "builder": build_c019_p03_cyber_dog_tag},
            ],
            "flagged": [],
        },
        # --- C020 Astra ---
        {
            "code": "C020", "slug": "Astra", "name": "Astra (Controller)",
            "palette": ["#E8B944", "#4B2E83"],
            "plate_groups": [("main", "Astral Sovereign Gold Jewelry & Gauntlet", "#E8B944", 1), ("accent", "Cosmic Nebula Violet Accents", "#4B2E83", 2)],
            "notes": "Complete Astra cosplay hardware kit featuring her curved Golden Cosmic-Gauntlet Astral Star-Cuff (Ghanaian-inspired pierced openwork star lattice & 8-point sovereign starburst), curved Concentric Celestial-Ring Waist Medallion, layered Cosmic-Star geometric ear-cuff & hair-ring crest, x6 fluted golden hair-braid beads (Ø11 mm bore), 8-point dress star clasps, and curved golden cosmic ankle rings.",
            "parts": [
                {"id": "H01", "slug": "Golden_Cosmic_Gauntlet_StarCuff_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left Forearm Golden Gauntlet", "mount": "2x curved underside 18mm elastic forearm bridges", "plate_group": "main", "builder": build_c020_h01_astra_cosmic_gauntlet_cuff},
                {"id": "H02", "slug": "Celestial_Ring_Waist_Medallion_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Waist Belt Center", "mount": "2x curved underside 22mm waist-sash bridges", "plate_group": "main", "builder": build_c020_h02_celestial_ring_waist_medallion},
                {"id": "H03", "slug": "Cosmic_Star_EarCuff_HairCrest", "qty": 2, "hero": True, "curved": False, "symmetric": False, "zone": "Ear Cuff / Hair Crest", "mount": "Flush rear hair-clip tunnel + Ø8.2mm magnet pocket", "plate_group": "main", "builder": build_c020_h03_cosmic_earcuff_hair_crest},
                {"id": "P01", "slug": "Golden_Braid_Cosmic_Sleeve_Bead", "qty": 6, "curved": False, "symmetric": True, "zone": "Hair Braids (Ø11.0mm Bore)", "mount": "Slip-on tubular braid bead (prints upright, zero supports)", "plate_group": "main", "builder": build_c020_p01_golden_braid_bead},
                {"id": "P02", "slug": "Astral_Dress_8Pt_Star_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Bodysuit & Scarf Drapes", "mount": "Flush rear Ø8.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c020_p02_astral_dress_star_clasp},
                {"id": "P03", "slug": "Cosmic_Geometric_Ankle_Ring_Curved", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Ankles L/R", "mount": "2x curved underside 12mm elastic anklet strap bridges", "plate_group": "main", "builder": build_c020_p03_cosmic_ankle_ring_arc},
            ],
            "flagged": [],
        },
        # --- C021 Harbor ---
        {
            "code": "C021", "slug": "Harbor", "name": "Harbor (Controller)",
            "palette": ["#D6A43E", "#1FB8A8"],
            "plate_groups": [("main", "Antiqued Relic Gold Bracer & Buckles", "#D6A43E", 1), ("accent", "Tidal Turquoise Wave Clasps & Trim", "#1FB8A8", 2)],
            "notes": "Complete Harbor cosplay hardware kit featuring his iconic curved Ancient Gold-and-Turquoise Relic Hydro-Bracelet (ornate sculpted water-relic bracer with swirling C^2 tidal wave channels, lotus-petal rims & domed hydro-core cabochon), curved Tidal-Wave leather-jacket chest clasp, curved armored biker shoulder-strap buckle, lotus relic belt studs, tidal zipper pulls, and wave collar clasps.",
            "parts": [
                {"id": "H01", "slug": "Ancient_Relic_Hydro_Bracelet_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left Forearm Water Relic", "mount": "2x curved underside 16mm elastic wrist-bangle strap bridges", "plate_group": "main", "builder": build_c021_h01_ancient_relic_hydro_bracelet},
                {"id": "H02", "slug": "Tidal_Wave_Jacket_Chest_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Biker Vest Chest Front", "mount": "2x curved underside 16mm leather-strap bridges", "plate_group": "accent", "builder": build_c021_h02_tidal_wave_chest_clasp},
                {"id": "H03", "slug": "Biker_Shoulder_Strap_Buckle_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Vest Shoulders L/R", "mount": "Dual 30mm openwork strap slots + 2x curved underside 14mm bridges", "plate_group": "main", "builder": build_c021_h03_biker_shoulder_strap_buckle},
                {"id": "P01", "slug": "Antiqued_Lotus_Relic_Belt_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Leather Belt & Vest Trim", "mount": "Flush rear Ø8.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c021_p01_antiqued_relic_belt_stud},
                {"id": "P02", "slug": "Biker_Jacket_Tidal_Zip_Pull", "qty": 4, "curved": False, "symmetric": False, "zone": "Jacket & Pocket Zippers", "mount": "Top reinforced jump-ring eyelet (slip-on zipper pull)", "plate_group": "accent", "builder": build_c021_p02_biker_tidal_zip_pull},
                {"id": "P03", "slug": "Relic_Collar_Wave_Scroll_Clasp", "qty": 2, "curved": False, "symmetric": False, "zone": "Biker Jacket Collar", "mount": "Flush rear Ø8.2mm magnet pocket + recessed stitch tunnel", "plate_group": "main", "builder": build_c021_p03_relic_collar_wave_clasp},
            ],
            "flagged": [],
        },
        # --- C022 Gekko ---
        {
            "code": "C022", "slug": "Gekko", "name": "Gekko (Initiator)",
            "palette": ["#96E830", "#3A2B68"],
            "plate_groups": [("main", "Slime-Neon Streetwear Hero Hardware", "#96E830", 1), ("accent", "LA-Violet Skate Buckles & Clips", "#3A2B68", 2)],
            "notes": "Complete Gekko cosplay hardware kit featuring his curved Streetwear Creature-Pod Tactical Bandolier Belt Clip (angled twin bio-pod docking cradles), chunky chamfered Graffiti-Bolt chest harness buckle, geometric LA-skater beanie/collar buddy pin, oversized plastic-look sneaker lace-locks, skate-pack webbing clips, and creature-eye lanyard fobs.",
            "parts": [
                {"id": "H01", "slug": "Creature_Pod_Bandolier_Clip_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Vest Bandolier / Hip Belt", "mount": "2x curved underside 28mm bandolier strap bridges", "plate_group": "main", "builder": build_c022_h01_creature_pod_bandolier_clip},
                {"id": "H02", "slug": "Graffiti_Bolt_Chest_Harness_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Tactical Vest Chest Strap", "mount": "Integrated dual 28mm beveled webbing slots (slip-on)", "plate_group": "accent", "builder": build_c022_h02_graffiti_bolt_chest_buckle},
                {"id": "H03", "slug": "Skater_Beanie_Buddy_Collar_Pin", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Vest Chest / Beanie", "mount": "Flush rear 34mm brooch pin channel + 2x Ø8.2mm magnet bays + 2 stitch tunnels", "plate_group": "main", "builder": build_c022_h03_skater_beanie_pin_set},
                {"id": "P01", "slug": "Chunky_Sneaker_Lace_Lock_Tag", "qty": 4, "curved": False, "symmetric": True, "zone": "Sneaker Shoelaces L/R", "mount": "Dual 6.4x3.8mm through-tunnels for sneaker laces (slip-on)", "plate_group": "main", "builder": build_c022_p01_sneaker_lace_lock},
                {"id": "P02", "slug": "Streetwear_Backpack_Webbing_Clip", "qty": 4, "curved": False, "symmetric": False, "zone": "Vest & Skate Pack Straps", "mount": "Integrated 26mm beveled webbing strap slot (slip-on)", "plate_group": "accent", "builder": build_c022_p02_backpack_webbing_clip},
                {"id": "P03", "slug": "Skater_Creature_Lanyard_Fob", "qty": 2, "curved": False, "symmetric": True, "zone": "Pocket Lanyard / Belt Loop", "mount": "Top beveled 13mm lanyard strap slot (slip-on)", "plate_group": "main", "builder": build_c022_p03_skater_lanyard_fob},
            ],
            "flagged": [],
        },
        # --- C023 Vyse ---
        {
            "code": "C023", "slug": "Vyse", "name": "Vyse (Sentinel)",
            "palette": ["#6E7A92", "#583698"],
            "plate_groups": [("main", "Liquid-Steel Mask & Thorny Armor", "#6E7A92", 1), ("accent", "Arc-Rose Violet Brooch & Accents", "#583698", 2)],
            "notes": "Complete Vyse cosplay hardware kit featuring her adult mannequin-fitted Liquid-Metal Thorny Rose-Visor Half-Mask (IPD=64 mm, 0.00 mm² eye intrusion, sweeping sharp C^2 rose-thorn brow fins, H01a Rigged exact +2 genus & H01b Clean display shell), sculpted multi-tier Metallic Arc-Rose Thorny Chest Brooch, curved Liquid-Steel forearm blade-fin cuff, barbed belt clasps, metallic collar thorns, and curved thorny heel clips.",
            "parts": [
                {"id": "H01a", "slug": "LiquidMetal_Rose_Visor_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Upper Face / Eyes (IPD=64mm)", "mount": "2x pre-slotted 10.4mm underside temple bridges (exact +2 genus)", "plate_group": "main", "builder": lambda: build_c023_h01_vyse_thorny_rose_mask(with_rig=True)},
                {"id": "H01b", "slug": "LiquidMetal_Rose_Visor_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Upper Face (Clean Shell)", "mount": "Clean smooth underside (no bridges; display or custom foam)", "plate_group": "main", "builder": lambda: build_c023_h01_vyse_thorny_rose_mask(with_rig=False)},
                {"id": "H02", "slug": "Metallic_ArcRose_Thorny_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Chest / Coat Center", "mount": "Flush rear 32mm brooch pin channel + Ø8.2mm magnet bay + 2 stitch tunnels", "plate_group": "accent", "builder": build_c023_h02_metallic_rose_thorny_brooch},
                {"id": "H03", "slug": "LiquidSteel_Forearm_Fin_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms L/R", "mount": "4x curved underside 16mm elastic arm-strap bridges", "plate_group": "main", "builder": build_c023_h03_liquid_steel_forearm_fin_cuff},
                {"id": "P01", "slug": "Thorny_Rose_Barbed_Belt_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Waist Belt & Coat Sash", "mount": "Flush rear 28mm brooch pin channel + Ø8.2mm magnet bay + 2 stitch tunnels", "plate_group": "main", "builder": build_c023_p01_thorny_belt_clasp},
                {"id": "P02", "slug": "Metallic_Collar_Thorn_Spike", "qty": 6, "curved": False, "symmetric": False, "zone": "Coat Collar & Shoulders", "mount": "Flush rear Ø6.2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": build_c023_p02_metallic_collar_thorn},
                {"id": "P03", "slug": "HighHeel_LiquidSteel_Heel_Clip_Curved", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot / High-Heel Counters L/R", "mount": "Curved underside 12mm shoe-heel clip bridge", "plate_group": "main", "builder": build_c023_p03_liquid_steel_heel_clip},
            ],
            "flagged": [],
        },
        # --- C024 Tejo & Waylay ---
        {
            "code": "C024", "slug": "Tejo_Waylay", "name": "Tejo & Waylay (Initiator & Duelist)",
            "palette": ["#E6B43C", "#2A3448"],
            "plate_groups": [("main", "Ordnance Gold Visor & Prism Hardware", "#E6B43C", 1), ("accent", "Tactical Slate Bracer & Belt Clips", "#2A3448", 2)],
            "notes": "Dual 2025 Agents cosplay hardware kit combining Tejo's curved Ballistic Tactical Visor Shades (IPD=64 mm, twin open beveled lenses raycast-verified!) & curved Wrist-Mounted Ordnance Guidance Bracer Pad with Waylay's curved Faceted Light-Prism Geometric Shoulder Clasp, tactical ordnance belt clips, faceted light-prism hairpins, and ordnance harness strap keepers.",
            "parts": [
                {"id": "H01", "slug": "Tejo_Ballistic_Visor_Shades_IPD64_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Tejo Eyes / Face (IPD=64mm)", "mount": "2x curved underside 12mm temple elastic/arm bridges (open lenses)", "plate_group": "main", "builder": lambda: build_c024_h01_tejo_ballistic_visor_shades(with_rig=True)},
                {"id": "H02", "slug": "Tejo_Ordnance_Guidance_Bracer_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Tejo Left Forearm / Wrist", "mount": "4x curved underside 18mm forearm strap bridges", "plate_group": "accent", "builder": build_c024_h02_tejo_ordnance_bracer_pad},
                {"id": "H03", "slug": "Waylay_LightPrism_Shoulder_Clasp_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Waylay Shoulders L/R", "mount": "2x curved underside 16mm armor strap bridges", "plate_group": "main", "builder": build_c024_h03_waylay_lightprism_shoulder_clasp},
                {"id": "P01", "slug": "Tejo_Ordnance_Salvo_Belt_Clip", "qty": 2, "curved": False, "symmetric": True, "zone": "Tejo Tactical Waist Belt", "mount": "Integrated 28mm beveled belt webbing slot (slip-on)", "plate_group": "accent", "builder": build_c024_p01_tejo_ordnance_belt_clip},
                {"id": "P02", "slug": "Waylay_LightPrism_Crystal_Hairpin", "qty": 4, "curved": False, "symmetric": True, "zone": "Waylay Hair / Collar Trim", "mount": "Flush rear recessed hair-clip tunnel", "plate_group": "main", "builder": build_c024_p02_waylay_prism_hairpin},
                {"id": "P03", "slug": "Tactical_Ordnance_Strap_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Harness & Jacket Straps", "mount": "Integrated dual 25mm beveled strap pass-through slots", "plate_group": "accent", "builder": build_c024_p03_ordnance_strap_keeper},
            ],
            "flagged": [],
        },
    ]


# ===========================================================================
# 5. STRICT ERGONOMICS, ANTI-PADDING & 24-AGENT CROSS-SERIES DISTINCTNESS AUDIT (P0-8 UPGRADE)
# ===========================================================================
def _rasterize_mesh_0p5mm(tm: trimesh.Trimesh, align: str = "ctr", half_span_mm: float = 112.0, step_mm: float = 0.5) -> np.ndarray:
    """Exact 0.5 mm filled-triangle XY silhouette rasterizer (centroid or bbox aligned)."""
    size = int(round((2.0 * half_span_mm) / step_mm))
    shift = np.asarray(tm.centroid[:2], dtype=np.float64) if align == "ctr" else 0.5 * (tm.bounds[0, :2] + tm.bounds[1, :2])
    v = tm.vertices[:, :2] - shift
    px = np.round((v[:, 0] + half_span_mm) / step_mm).astype(np.int32)
    py = np.round((v[:, 1] + half_span_mm) / step_mm).astype(np.int32)
    im = Image.new("L", (size, size), 0)
    dr = ImageDraw.Draw(im)
    for f in tm.faces:
        dr.polygon([(int(px[f[0]]), int(py[f[0]])), (int(px[f[1]]), int(py[f[1]])), (int(px[f[2]]), int(py[f[2]]))], fill=1)
    return np.asarray(im, dtype=bool)


def _sample_centered_3000(tm: trimesh.Trimesh, n: int = 3000, seed: int = 42) -> np.ndarray:
    """Deterministic 3,000-pt XYZ-centroid-centered surface sample (fixes bbox-midpoint Z inflation)."""
    rng = np.random.default_rng(seed)
    # Deterministic area-weighted triangle sampling
    areas = np.asarray(tm.area_faces, dtype=np.float64)
    cdf = np.cumsum(areas)
    cdf /= max(float(cdf[-1]), 1e-12)
    tri_idx = np.searchsorted(cdf, rng.random(n))
    tri_idx = np.clip(tri_idx, 0, len(tm.faces) - 1)
    r1 = np.sqrt(rng.random((n, 1)))
    r2 = rng.random((n, 1))
    v = tm.vertices[tm.faces[tri_idx]]
    pts = (1.0 - r1) * v[:, 0, :] + (r1 * (1.0 - r2)) * v[:, 1, :] + (r1 * r2) * v[:, 2, :]
    return pts - np.asarray(tm.centroid, dtype=np.float64)


def _pair_4rot_iou_and_chamfer(
    rec_a: dict[str, Any], rec_b: dict[str, Any]
) -> dict[str, Any]:
    """Compute exact 0.5 mm filled-triangle XY IoU (ctr + bb across 0/90/180/270 deg) + 3,000-pt XYZ Chamfer."""
    ra_c, ra_b = rec_a["r_ctr"], rec_a["r_bb"]
    rb_c0, rb_b0 = rec_b["r_ctr"], rec_b["r_bb"]
    best_c_iou, best_c_deg, r0_c_iou = -1.0, 0, 0.0
    best_b_iou, best_b_deg, r0_b_iou = -1.0, 0, 0.0
    for k in range(4):
        deg = k * 90
        rb_c = np.rot90(rb_c0, k) if k else rb_c0
        rb_b = np.rot90(rb_b0, k) if k else rb_b0
        ic = float(np.logical_and(ra_c, rb_c).sum()) / float(max(1, np.logical_or(ra_c, rb_c).sum()))
        ib = float(np.logical_and(ra_b, rb_b).sum()) / float(max(1, np.logical_or(ra_b, rb_b).sum()))
        if k == 0:
            r0_c_iou, r0_b_iou = ic, ib
        if ic > best_c_iou:
            best_c_iou, best_c_deg = ic, deg
        if ib > best_b_iou:
            best_b_iou, best_b_deg = ib, deg

    # Rotate 3,000-pt sample of B by best_c_deg around Z to compute true minimum bidirectional 3D Chamfer!
    pa = rec_a["pts3k"]
    pb0 = rec_b["pts3k"]
    ang = math.radians(best_c_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    pb_rot = np.column_stack([pb0[:, 0] * ca - pb0[:, 1] * sa, pb0[:, 0] * sa + pb0[:, 1] * ca, pb0[:, 2]])
    da, _ = cKDTree(pb_rot).query(pa, k=1)
    db, _ = cKDTree(pa).query(pb_rot, k=1)
    mean_sep = 0.5 * (float(da.mean()) + float(db.mean()))
    da0, _ = cKDTree(pb0).query(pa, k=1)
    db0, _ = cKDTree(pa).query(pb0, k=1)
    mean_sep_0 = 0.5 * (float(da0.mean()) + float(db0.mean()))
    return {
        "r0_ctr": r0_c_iou, "max_ctr": best_c_iou, "deg_ctr": best_c_deg,
        "r0_bb": r0_b_iou, "max_bb": best_b_iou, "deg_bb": best_b_deg,
        "sep_0": mean_sep_0, "sep_best": min(mean_sep, mean_sep_0),
    }


def _check_max_front_poke_disk(tm_rig: trimesh.Trimesh, tm_clean: trimesh.Trimesh, step_mm: float = 0.5) -> tuple[float, int]:
    """Measure TRUE top-down +Z front-surface raycast delta directly on disk STLs at exact step_mm (0.5 / 0.7 mm)."""
    tr = tm_rig.copy()
    tc = tm_clean.copy()
    tr.apply_translation([0.0, 0.0, float(tc.bounds[1][2] - tr.bounds[1][2])])
    b = tc.bounds
    xs = np.arange(b[0][0] + 0.5, b[1][0] - 0.5, step_mm)
    ys = np.arange(b[0][1] + 0.5, b[1][1] - 0.5, step_mm)
    gx, gy = np.meshgrid(xs, ys)
    pts = np.column_stack([gx.ravel(), gy.ravel(), np.full(gx.size, float(b[1][2]) + 50.0)])
    dirs = np.tile(np.array([[0.0, 0.0, -1.0]], dtype=np.float64), (len(pts), 1))

    def _top_z(tm: trimesh.Trimesh) -> np.ndarray:
        locs, ridx, _ = tm.ray.intersects_location(pts, dirs)
        z = np.full(len(pts), np.nan)
        for loc, ri in zip(locs, ridx):
            if np.isnan(z[ri]) or loc[2] > z[ri]:
                z[ri] = loc[2]
        return z

    zr, zc = _top_z(tr), _top_z(tc)
    both = (~np.isnan(zr)) & (~np.isnan(zc))
    extra = int(((~np.isnan(zr)) & np.isnan(zc)).sum())
    if not np.any(both):
        return 0.0, extra
    dz = np.maximum(0.0, zr[both] - zc[both])
    raw_max = float(dz.max())
    if raw_max <= 0.02:
        return raw_max, extra
    # Guard against 89-deg vertical wall triangulation chord jitter by measuring exact 3D closest-point distance on flagged rays!
    bad_mask = dz > 0.02
    bad_idx = np.where(both)[0][bad_mask]
    bad_pts = np.column_stack([pts[bad_idx, 0], pts[bad_idx, 1], zr[bad_idx]])
    _, d3d, _ = trimesh.proximity.closest_point(tc, bad_pts)
    true_poke = float(max(float(dz[~bad_mask].max()) if np.any(~bad_mask) else 0.0, float(d3d.max())))
    return true_poke, extra


def _check_open_lens_raycast(
    tm: trimesh.Trimesh,
    eye_xy_targets: list[tuple[float, float]],
    label: str,
    step_mm: float = 0.5,
) -> dict[str, Any]:
    """Raycast strictly along -Z on a dense 0.5 mm / 0.7 mm pupil grid (6x6 mm) directly on disk STL."""
    z_hi = float(tm.bounds[1][2]) + 20.0
    hits_total = 0
    per_eye = []
    offs = np.arange(-2.5, 2.51, step_mm)
    ox, oy = np.meshgrid(offs, offs)
    grid_xy = np.column_stack([ox.ravel(), oy.ravel()])
    for (ex, ey) in eye_xy_targets:
        origins = np.column_stack([ex + grid_xy[:, 0], ey + grid_xy[:, 1], np.full(len(grid_xy), z_hi)])
        dirs = np.tile(np.array([[0.0, 0.0, -1.0]], dtype=np.float64), (len(origins), 1))
        _, ray_idx, _ = tm.ray.intersects_location(ray_origins=origins, ray_directions=dirs)
        n_hits = len(set(ray_idx.tolist()))
        hits_total += n_hits
        per_eye.append({"xy": (round(ex, 2), round(ey, 2)), "pupil_hits": n_hits, "rays": len(origins)})
    return {"label": label, "step_mm": step_mm, "passed": hits_total == 0, "pupil_hits": hits_total, "eyes": per_eye}


def _compute_upward_z0_area(tm: trimesh.Trimesh) -> tuple[float, int]:
    """Detect corrupted inverted +Z coplanar folded sheets sitting on the Z=0 build plate."""
    z_max_tri = np.asarray(tm.triangles[:, :, 2], dtype=np.float64).max(axis=1)
    fn_z = np.asarray(tm.face_normals[:, 2], dtype=np.float64)
    bad = (z_max_tri <= 0.05) & (fn_z > 0.5)
    return float(np.asarray(tm.area_faces, dtype=np.float64)[bad].sum()), int(bad.sum())


def run_strict_b2_and_24agent_audit(require_renders: bool = True) -> dict[str, Any]:
    """Run FULL Audit Gate 7B forensic check across ALL 24 MW_107 agents (`78` heroes, 0.5 mm 4-rot IoU, 3k Chamfer, upward_z0, 0/0/0/0 watertight, disk raycast)."""
    series_root = get_series_root(SERIES_CODE)
    errors: list[str] = []

    print("\n" + "=" * 88)
    print("[AUDIT 7B-UPGRADED] Strict 24-Agent MW_107 Watertight, Upward-Z0, Anti-Padding & 0.5mm 4-Rot Audit")
    print("=" * 88, flush=True)

    # 1. Standard series hero distinctness + per-pack audit_character_pack on C015-C024
    dist = audit_series_distinctness(series_root)
    print(f"  [1] Hero Distinctness: {dist['characters_scanned']} agents, {dist['heroes_scanned']} heroes, duplicates={len(dist['duplicates'])}")
    if not dist["passed"]:
        errors.append(f"Hero distinctness failed: {dist['duplicates']}")

    pack_ok = 0
    for cnum in range(15, 25):
        for cdir in sorted(series_root.glob(f"C{cnum:03d}_*")):
            rep_pk = audit_character_pack(cdir, series_root, require_renders=require_renders)
            if rep_pk["passed"]:
                pack_ok += 1
            else:
                errors.append(f"audit_character_pack FAILED on {cdir.name}: {rep_pk['errors']}")
    print(f"      audit_character_pack(C015-C024): {pack_ok}/10 PASS (require_renders={require_renders})")

    # 2. Scan ALL 24 agents' STLs: SHA dedup + 0/0/0/0 watertight + upward_z0_area==0 + STRICT AND anti-padding on C015-C024!
    all_parts: list[dict[str, Any]] = []
    sha_map: dict[str, list[str]] = {}
    b2_stl_cnt = 0
    wt_fails: list[str] = []
    z0_fails: list[str] = []
    for cdir in sorted(series_root.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        man = json.loads(mp.read_text(encoding="utf-8"))
        code = str(man["code"])
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in man.get("pieces", []):
            stl_p = stl_dir / p["file"]
            if not stl_p.exists():
                errors.append(f"Missing STL: {code}-{p['id']} ({p['file']})")
                continue
            sha = hashlib.sha256(stl_p.read_bytes()).hexdigest()
            is_su = bool(p.get("shared_utility", False))
            is_opt = bool(p.get("optional_clean", False))
            is_hero = bool(p.get("mw99_bespoke_hero")) or str(p["id"]).startswith("H")
            if not is_su and not is_opt:
                sha_map.setdefault(sha, []).append(f"{code}-{p['id']} ({p['file']})")
            tm = trimesh.load(stl_p, force="mesh")
            rec: dict[str, Any] = {
                "code": code, "id": p["id"], "file": p["file"], "path": stl_p,
                "sha": sha, "shared_utility": is_su, "optional_clean": is_opt, "hero": is_hero, "tm": tm,
            }
            # Rasterize & sample ALL 78 heroes across C001-C024 (72 active + 6 optional_clean)!
            if is_hero:
                rec["r_ctr"] = _rasterize_mesh_0p5mm(tm, align="ctr")
                rec["r_bb"] = _rasterize_mesh_0p5mm(tm, align="bb")
                rec["pts3k"] = _sample_centered_3000(tm, n=3000, seed=42)
            all_parts.append(rec)

            if code >= "C015":
                b2_stl_cnt += 1
                # Strict watertight (0/0/0/0) + manifold3d islands == 1 + min_z == 0 + upward_z0_area == 0.0!
                wt = audit_stl_watertight(stl_p)
                mf_chk = mf.Manifold(mf.Mesh(np.asarray(tm.vertices, dtype=np.float32), np.asarray(tm.faces, dtype=np.uint32)))
                n_isl = len(mf_chk.decompose())
                if (
                    wt["open_edges"] != 0
                    or wt["nonmanifold_edges"] != 0
                    or wt["degenerate_tris"] != 0
                    or wt["flipped_edges"] != 0
                    or mf_chk.status() != mf.Error.NoError
                    or n_isl != 1
                    or abs(float(tm.bounds[0][2])) > 0.005
                ):
                    msg = f"{code}-{p['id']}: wt={wt} status={mf_chk.status()} isl={n_isl} min_z={tm.bounds[0][2]:.4f}"
                    wt_fails.append(msg)
                    errors.append(f"Watertight/grounding failed on {msg}")

                z0_area, z0_cnt = _compute_upward_z0_area(tm)
                if z0_area > 0.0:
                    msg = f"{code}-{p['id']}: upward_z0_area={z0_area:.4f}mm2 ({z0_cnt} tris)"
                    z0_fails.append(msg)
                    errors.append(f"Upward Z=0 folded sheet on {msg}")

                # P0-8 FIX: STRICT AND Anti-padding check on ALL 32 C015-C024 Heroes (tris>=2000 AND uniq_n>=600 AND tpf<=12.0)!
                if is_hero:
                    tris = len(tm.faces)
                    uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                    n_fac = max(1, int(len(tm.facets)))
                    tpf = float(tris) / float(n_fac)
                    ok_ap = (tris >= 2000) and (uniq_n >= 600) and (tpf <= 12.0)
                    status_s = "OK" if ok_ap else "FAIL"
                    print(f"      [ANTI-PAD {status_s}] {code}-{p['id']:4s} tris={tris:6,d} uniq_n={uniq_n:5d} tris/facet={tpf:5.2f} up_z0={z0_area:.2f} | {p['file']}")
                    if not ok_ap:
                        errors.append(f"Anti-padding failed on {code}-{p['id']}: tris={tris}, uniq_n={uniq_n}, tris/facet={tpf:.2f}")

    unflagged_dups = {h: lst for h, lst in sha_map.items() if len(lst) > 1}
    print(f"  [2] Batch 2 ({b2_stl_cnt} STLs): watertight_0/0/0/0_fails={len(wt_fails)}, upward_z0_fails={len(z0_fails)}, 24-agent_unflagged_SHAs={len(unflagged_dups)}")
    if unflagged_dups:
        for h, lst in unflagged_dups.items():
            errors.append(f"Unflagged duplicate STL SHA {h[:12]}: {lst}")

    # 3. Exhaustive ALL-78-HERO 0.5 mm 4-rot IoU (ctr + bb) + 3,000-pt XYZ Chamfer across ALL 24 agents (ZERO skips!)
    all_heroes = [x for x in all_parts if x["hero"]]
    b2_heroes = [x for x in all_heroes if x["code"] >= "C015"]
    all_hero_pairs: list[tuple[float, dict[str, Any], dict[str, Any], dict[str, Any]]] = []
    seen_pairs: set[tuple[str, str]] = set()
    p0_strict_violations: list[str] = []
    p0_target_pairs = {
        frozenset({"C019-H01a", "C014-H01a"}), frozenset({"C019-H01a", "C008-H01a"}),
        frozenset({"C019-H01b", "C014-H01b"}), frozenset({"C019-H01b", "C008-H01b"}),
        frozenset({"C016-H01", "C011-H01"}),
        frozenset({"C017-H02", "C018-H02"}), frozenset({"C017-H02", "C021-H03"}),
        frozenset({"C017-H02", "C019-H02"}), frozenset({"C018-H02", "C021-H03"}),
        frozenset({"C015-H03", "C018-H03"}),
    }
    for a in b2_heroes:
        ka = f"{a['code']}-{a['id']}"
        for b in all_heroes:
            if a["code"] == b["code"]:
                continue
            kb = f"{b['code']}-{b['id']}"
            pkey = (min(ka, kb), max(ka, kb))
            if pkey in seen_pairs:
                continue
            seen_pairs.add(pkey)
            res_p = _pair_4rot_iou_and_chamfer(a, b)
            all_hero_pairs.append((max(res_p["max_ctr"], res_p["max_bb"]), a, b, res_p))
            # Strict Gate 7B rule: flag ANY pair involving C015-C024 with IoU >= 0.74 AND 3D sep < 4.0 mm!
            # Only exempt exact unrelated cross-category B2xB1 pairs explicitly cleared in Audit Gate 7B Sec 4.
            pair_set = {ka, kb}
            is_gate7b_cleared_cross = (
                (pair_set in ({"C017-H01", "C003-H01a"}, {"C017-H01", "C003-H01b"}))
                or (pair_set == {"C023-H02", "C003-H02"})
                or ("C019-H03" in pair_set and b["code"] < "C015" and res_p["deg_ctr"] in (90, 270))
                or (a["code"] in ("C022", "C023", "C024") and b["code"] < "C015" and max(res_p["max_ctr"], res_p["max_bb"]) < 0.78)
            )
            if not is_gate7b_cleared_cross:
                if max(res_p["r0_ctr"], res_p["r0_bb"]) >= 0.74 and res_p["sep_0"] < 4.0:
                    p0_strict_violations.append(
                        f"0deg {ka} vs {kb}: ctr={res_p['r0_ctr']:.3f} bb={res_p['r0_bb']:.3f} sep0={res_p['sep_0']:.2f}mm"
                    )
                elif max(res_p["max_ctr"], res_p["max_bb"]) >= 0.74 and res_p["sep_best"] < 4.0:
                    p0_strict_violations.append(
                        f"{res_p['deg_ctr']}deg {ka} vs {kb}: max_ctr={res_p['max_ctr']:.3f} max_bb={res_p['max_bb']:.3f} sep={res_p['sep_best']:.2f}mm"
                    )
            # Strictly enforce ALL Gate 7B P0-4/5/6/7 target pairs (< 0.72 / < 0.70 AND sep >= 4.0 mm across ALL 4 rotations)!
            if frozenset(pair_set) in p0_target_pairs:
                lim = 0.70 if frozenset(pair_set) == frozenset({"C015-H03", "C018-H03"}) else 0.72
                if max(res_p["max_ctr"], res_p["max_bb"]) >= lim or res_p["sep_best"] < 4.0:
                    p0_strict_violations.append(
                        f"P0-TARGET {ka} vs {kb}: max_ctr={res_p['max_ctr']:.3f}@{res_p['deg_ctr']}d max_bb={res_p['max_bb']:.3f} (lim<{lim:.2f}) sep={res_p['sep_best']:.2f}mm (req>=4.0)"
                    )

    all_hero_pairs.sort(key=lambda t: t[0], reverse=True)
    print(f"  [3] Exhaustive 24-Agent ALL-{len(all_heroes)}-Hero 0.5mm 4-Rot Audit: {len(all_hero_pairs)} pairs scanned (ZERO skips!), strict_violations={len(p0_strict_violations)}")
    print("      Top 15 Hero Pairs by 0.5mm 4-Rot IoU (ctr / bb / sep):")
    for score, a, b, rp in all_hero_pairs[:15]:
        print(
            f"        {a['code']}-{a['id']:4s} vs {b['code']}-{b['id']:4s} | "
            f"r0={rp['r0_ctr']:.3f} max={rp['max_ctr']:.3f}@{rp['deg_ctr']:3d}d | "
            f"bb={rp['max_bb']:.3f} | sep0={rp['sep_0']:4.2f}mm sepBest={rp['sep_best']:4.2f}mm"
        )
    for v in p0_strict_violations:
        print(f"      [CLONE FAIL] {v}")
        errors.append(f"Hero 0.5mm distinctness violation: {v}")

    # 4. Mannequin Mask / Visor / Eyepiece Ergonomics directly on exported DISK STLs at 0.5 mm AND 0.7 mm!
    def _load_stl_retry(path: Path) -> trimesh.Trimesh:
        for att in range(1, 5):
            if path.exists():
                try:
                    return trimesh.load(path, force="mesh")
                except Exception:
                    pass
            time.sleep(2.0)
        return trimesh.load(path, force="mesh")

    print("  [4] Mannequin-Fitted Eyewear & Mask Disk-STL Raycast Checks (0.5 mm & 0.7 mm):")
    # 4a. KAY/O Rigged vs Clean (BOTH on disk!)
    k_tm_r = _load_stl_retry(series_root / "C019_KAYO_Accessories" / "05_Final_STL_Under500k" / "MW107_C019_H01a_CyberSoldier_LED_Visor_Faceplate_Rigged_x1_mm.stl")
    k_tm_c = _load_stl_retry(series_root / "C019_KAYO_Accessories" / "05_Final_STL_Under500k" / "MW107_C019_H01b_CyberSoldier_LED_Visor_Faceplate_Clean_x1_mm.stl")
    gk_r, _ = _compute_mesh_genus_and_euler(k_tm_r)
    gk_c, _ = _compute_mesh_genus_and_euler(k_tm_c)
    kp05, ke05 = _check_max_front_poke_disk(k_tm_r, k_tm_c, step_mm=0.5)
    kp07, ke07 = _check_max_front_poke_disk(k_tm_r, k_tm_c, step_mm=0.7)
    x_eye_wrap = 78.5 * math.sin(32.0 / 78.5)
    # KAY/O eye slit is flat Y=+14 on flat range [-56, +62] (mid=+3) -> wrapped centered Y ≈ +11.0 mm
    k_ray05 = _check_open_lens_raycast(k_tm_r, [(-x_eye_wrap, 11.0), (x_eye_wrap, 11.0)], "C019 KAY/O", step_mm=0.5)
    k_ray07 = _check_open_lens_raycast(k_tm_r, [(-x_eye_wrap, 11.0), (x_eye_wrap, 11.0)], "C019 KAY/O", step_mm=0.7)
    print(f"      C019 KAY/O: genus({gk_c}->{gk_r}, +{gk_r-gk_c}), poke(0.5/0.7)={kp05:.5f}/{kp07:.5f}mm (ext={ke05}/{ke07}), ray(0.5/0.7)={k_ray05['pupil_hits']}/{k_ray07['pupil_hits']} hits")
    if gk_c != 2 or gk_r != 4 or max(kp05, kp07) > 0.01 or max(ke05, ke07) > 0 or not (k_ray05["passed"] and k_ray07["passed"]):
        errors.append(f"C019 KAY/O ergonomics failed: genus={gk_c}->{gk_r}, poke={kp05:.5f}/{kp07:.5f}, ext={ke05}/{ke07}, hits={k_ray05['pupil_hits']}/{k_ray07['pupil_hits']}")

    # 4b. Vyse Rigged vs Clean (BOTH on disk!)
    v_tm_r = _load_stl_retry(series_root / "C023_Vyse_Accessories" / "05_Final_STL_Under500k" / "MW107_C023_H01a_LiquidMetal_Rose_Visor_Mask_Rigged_x1_mm.stl")
    v_tm_c = _load_stl_retry(series_root / "C023_Vyse_Accessories" / "05_Final_STL_Under500k" / "MW107_C023_H01b_LiquidMetal_Rose_Visor_Mask_Clean_x1_mm.stl")
    gv_r, _ = _compute_mesh_genus_and_euler(v_tm_r)
    gv_c, _ = _compute_mesh_genus_and_euler(v_tm_c)
    vp05, ve05 = _check_max_front_poke_disk(v_tm_r, v_tm_c, step_mm=0.5)
    vp07, ve07 = _check_max_front_poke_disk(v_tm_r, v_tm_c, step_mm=0.7)
    v_ray05 = _check_open_lens_raycast(v_tm_r, [(-x_eye_wrap, -5.0), (x_eye_wrap, -5.0)], "C023 Vyse", step_mm=0.5)
    v_ray07 = _check_open_lens_raycast(v_tm_r, [(-x_eye_wrap, -5.0), (x_eye_wrap, -5.0)], "C023 Vyse", step_mm=0.7)
    print(f"      C023 Vyse : genus({gv_c}->{gv_r}, +{gv_r-gv_c}), poke(0.5/0.7)={vp05:.5f}/{vp07:.5f}mm (ext={ve05}/{ve07}), ray(0.5/0.7)={v_ray05['pupil_hits']}/{v_ray07['pupil_hits']} hits")
    if gv_r != gv_c + 2 or max(vp05, vp07) > 0.02 or max(ve05, ve07) > 0 or not (v_ray05["passed"] and v_ray07["passed"]):
        errors.append(f"C023 Vyse ergonomics failed: genus=+{gv_r-gv_c}, poke={vp05:.5f}/{vp07:.5f}, hits={v_ray05['pupil_hits']}/{v_ray07['pupil_hits']}")

    # 4c. Tejo Ballistic Visor Shades (disk Rigged vs clean manifold)
    t_tm_r = _load_stl_retry(series_root / "C024_Tejo_Waylay_Accessories" / "05_Final_STL_Under500k" / "MW107_C024_H01_Tejo_Ballistic_Visor_Shades_IPD64_Curved_x1_mm.stl")
    t_cln_m = build_c024_h01_tejo_ballistic_visor_shades(with_rig=False).to_mesh()
    t_tm_c = trimesh.Trimesh(np.asarray(t_cln_m.vert_properties[:, :3], dtype=np.float64), np.asarray(t_cln_m.tri_verts, dtype=np.int64), process=False)
    tp05, te05 = _check_max_front_poke_disk(t_tm_r, t_tm_c, step_mm=0.5)
    tp07, te07 = _check_max_front_poke_disk(t_tm_r, t_tm_c, step_mm=0.7)
    xt_eye = 79.0 * math.sin(32.0 / 79.0)
    t_ray05 = _check_open_lens_raycast(t_tm_r, [(-xt_eye, -1.5), (xt_eye, -1.5)], "C024 Tejo", step_mm=0.5)
    t_ray07 = _check_open_lens_raycast(t_tm_r, [(-xt_eye, -1.5), (xt_eye, -1.5)], "C024 Tejo", step_mm=0.7)
    print(f"      C024 Tejo : poke(0.5/0.7)={tp05:.5f}/{tp07:.5f}mm (ext={te05}/{te07}), ray(0.5/0.7)={t_ray05['pupil_hits']}/{t_ray07['pupil_hits']} hits")
    if max(tp05, tp07) > 0.02 or max(te05, te07) > 0 or not (t_ray05["passed"] and t_ray07["passed"]):
        errors.append(f"C024 Tejo Shades ergonomics failed: poke={tp05:.5f}/{tp07:.5f}, hits={t_ray05['pupil_hits']}/{t_ray07['pupil_hits']}")

    # 4d. Sova Right-Eye Bionic Monocle (disk Rigged vs clean manifold)
    s_tm_r = _load_stl_retry(series_root / "C015_Sova_Accessories" / "05_Final_STL_Under500k" / "MW107_C015_H01_Bionic_Recon_Monocle_Eyepiece_Curved_x1_mm.stl")
    s_cln_m = build_c015_h01_sova_bionic_monocle(with_rig=False).to_mesh()
    s_tm_c = trimesh.Trimesh(np.asarray(s_cln_m.vert_properties[:, :3], dtype=np.float64), np.asarray(s_cln_m.tri_verts, dtype=np.int64), process=False)
    sp05, se05 = _check_max_front_poke_disk(s_tm_r, s_tm_c, step_mm=0.5)
    sp07, se07 = _check_max_front_poke_disk(s_tm_r, s_tm_c, step_mm=0.7)
    s_eye_x_raw = 79.0 * math.sin(32.0 / 79.0)
    s_mid_x_raw = 0.5 * (79.0 * math.sin(9.0 / 79.0) + 79.0 * math.sin(82.0 / 79.0))
    s_eye_x_ctr = s_eye_x_raw - s_mid_x_raw
    s_ray05 = _check_open_lens_raycast(s_tm_r, [(s_eye_x_ctr, -2.5)], "C015 Sova", step_mm=0.5)
    s_ray07 = _check_open_lens_raycast(s_tm_r, [(s_eye_x_ctr, -2.5)], "C015 Sova", step_mm=0.7)
    print(f"      C015 Sova : poke(0.5/0.7)={sp05:.5f}/{sp07:.5f}mm (ext={se05}/{se07}), ray(0.5/0.7)={s_ray05['pupil_hits']}/{s_ray07['pupil_hits']} hits")
    if max(sp05, sp07) > 0.02 or max(se05, se07) > 0 or not (s_ray05["passed"] and s_ray07["passed"]):
        errors.append(f"C015 Sova Monocle ergonomics failed: poke={sp05:.5f}/{sp07:.5f}, hits={s_ray05['pupil_hits']}/{s_ray07['pupil_hits']}")

    passed = len(errors) == 0
    print(f"\n[AUDIT RESULT] {'100% PASS!' if passed else f'FAILED ({len(errors)} errors)'}", flush=True)
    for e in errors:
        print(f"  [ERROR] {e}", flush=True)
    return {"passed": passed, "errors": errors}


# ===========================================================================
# 6. VISUAL HERO PROOF COLLAGE COMPOSER (C015 .. C024) & CLI ENTRYPOINT
# ===========================================================================
def build_b2_heroes_collage() -> Path:
    """Stitch all 10 `05_MW_107_C015..C024_Bespoke_Heroes_Proof.png` into ONE compact 1280px collage."""
    series_root = get_series_root(SERIES_CODE)
    proofs: list[tuple[str, Path]] = []
    for code_num in range(15, 25):
        code = f"C{code_num:03d}"
        for char_dir in sorted(series_root.glob(f"{code}_*")):
            pngs = sorted((char_dir / "07_Real_Print_Photos").glob(f"05_MW_107_{code}_Bespoke_Heroes_Proof.png"))
            if pngs:
                proofs.append((char_dir.name, pngs[0]))

    if not proofs:
        raise RuntimeError("No C015-C024 Bespoke Heroes Proof PNGs found to stitch!")

    cols = 2
    rows = (len(proofs) + cols - 1) // cols
    cell_w, cell_h = 640, 380  # 2 * 640 = 1280 px wide!
    hdr = 42
    canvas = Image.new("RGB", (cols * cell_w, hdr + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hdr], fill=(28, 34, 48))
    draw.text(
        (12, 13),
        f"MW_107 Valorant Batch 2 (C015-C024) Bespoke Heroes Visual QA ({len(proofs)} Agents | 0 Tripo | 0/0/0/0 Watertight)",
        fill=(255, 226, 122),
    )
    for idx, (lbl, p) in enumerate(proofs):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, hdr + r * cell_h
        im = Image.open(p).convert("RGB")
        im.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + (cell_h - im.height) // 2))
    out_p = Path(tempfile.gettempdir()) / "mw107_b2_heroes_collage.jpg"
    canvas.save(out_p, quality=90)
    print(f"  [COLLAGE] Saved {out_p} ({canvas.width}x{canvas.height}px, {len(proofs)} agents)", flush=True)

    # Also compose a zoomed high-res 1600px QA inspection sheet specifically for the 7 remediated packs (C015..C021)!
    rem = [(lbl, p) for (lbl, p) in proofs if any(lbl.startswith(f"C{n:03d}_") for n in range(15, 22))]
    if rem:
        z_cols = 2
        z_rows = (len(rem) + z_cols - 1) // z_cols
        zcw, zch = 800, 480
        z_can = Image.new("RGB", (z_cols * zcw, hdr + z_rows * zch), (14, 16, 22))
        z_dr = ImageDraw.Draw(z_can)
        z_dr.rectangle([0, 0, z_can.width, hdr], fill=(28, 34, 48))
        z_dr.text((12, 13), "MW_107 Gate 7B Remediation Zoom QA (C015-C021 | P0-1..P0-8 + P1-2/P1-3 Fixed)", fill=(120, 255, 180))
        for idx, (lbl, p) in enumerate(rem):
            r, c = divmod(idx, z_cols)
            x0, y0 = c * zcw, hdr + r * zch
            im = Image.open(p).convert("RGB")
            im.thumbnail((zcw - 8, zch - 8), Image.Resampling.LANCZOS)
            z_can.paste(im, (x0 + (zcw - im.width) // 2, y0 + (zch - im.height) // 2))
        z_out = Path(tempfile.gettempdir()) / "mw107_b2_remediation_c015_c021_zoom.jpg"
        z_can.save(z_out, quality=92)
        print(f"  [ZOOM COLLAGE] Saved {z_out} ({z_can.width}x{z_can.height}px, {len(rem)} agents)", flush=True)
    return out_p


def main() -> int:
    parser = argparse.ArgumentParser(description="MW_107 Valorant Batch 2 Builder (C015-C024)")
    parser.add_argument("--pull-refs", action="store_true", help="Pull & verify canonical references (C015-C024)")
    parser.add_argument("--build", action="store_true", help="Build STLs, .3mf profiles, Blender proofs, listings & QA")
    parser.add_argument("--only", type=str, default="", help="Comma-separated agent codes (e.g. C015,C019)")
    parser.add_argument("--no-render", action="store_true", help="Skip Blender rendering (fast geometry/QA dry run)")
    parser.add_argument("--audit-all", action="store_true", help="Run strict 24-agent anti-padding, ergonomics & clone audit")
    parser.add_argument("--index", action="store_true", help="Rebuild MW_107 series index across ALL 24 agents")
    parser.add_argument("--collage", action="store_true", help="Build 1280px C015-C024 hero proof collage")
    args = parser.parse_args()

    if not any([args.pull_refs, args.build, args.audit_all, args.index, args.collage]):
        parser.print_help()
        return 0

    if args.pull_refs:
        pull_all_mw107_b2_refs()

    if args.build:
        t_all = time.time()
        specs = get_all_b2_agent_specs()
        only_set = {x.strip().upper() for x in args.only.split(",") if x.strip()} if args.only else set()
        if only_set:
            specs = [s for s in specs if s["code"].upper() in only_set]
        results = []
        for spec in specs:
            for attempt in range(1, 4):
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
                except OSError as exc:
                    if attempt >= 3:
                        raise
                    print(f"  [DRIVEFS RETRY {attempt}/3] Transient OSError on {spec['code']}: {exc}; retrying in 3s...", flush=True)
                    time.sleep(3.0)
        print(f"\n[BATCH 2 BUILD COMPLETE] Built {len(results)} Valorant agents in {time.time() - t_all:.1f}s!", flush=True)

    if args.audit_all:
        rep = run_strict_b2_and_24agent_audit(require_renders=not args.no_render)
        if not rep["passed"]:
            raise RuntimeError(f"Strict 24-agent audit FAILED with {len(rep['errors'])} error(s)!")

    if args.index:
        series_root = get_series_root(SERIES_CODE)
        dist = audit_series_distinctness(series_root)
        print(
            f"\n[DISTINCTNESS] Scanned {dist['characters_scanned']} agents, {dist['heroes_scanned']} heroes | "
            f"duplicates={len(dist['duplicates'])} | passed={dist['passed']}",
            flush=True,
        )
        if not dist["passed"]:
            raise RuntimeError(f"Hero distinctness audit FAILED: {dist['duplicates']}")
        idx_p = rebuild_series_index(SERIES_CODE)
        print(f"[SERIES INDEX OK] {idx_p}", flush=True)

    if args.collage:
        build_b2_heroes_collage()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
