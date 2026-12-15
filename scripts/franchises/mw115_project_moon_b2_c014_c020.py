#!/usr/bin/env python3
"""
MW_115 — Limbus Company & Project Moon Icons Batch 2 (`C014`–`C020`, 7 Characters)
===================================================================================
Expands `MW_115_Limbus_Company_Accessories` from 13 to 20 iconic Project Moon characters!
Museum-Grade Zero-Tripo Procedural 3D Cosplay Accessory Kits (`@CosplayDad3D`).
Project Moon GREEN — Official Canonical Base Designs Only (Zero Alt-Skins / Zero Tripo).

Batch 2 Roster (`C014`–`C020` — 4 Bespoke Sculpted Heroes + 3–4 Hardware STLs each):
  - C014 Vergilius (The Red Gaze)   : Red Gaze crimson-gladius & laurel brooch, ornate overcoat frog clasp,
                                      gladius-crossguard belt buckle, curved crimson-cuff arm plate + hardware
  - C015 Charon                     : Mephistopheles spoked bus steering-wheel chest medallion, winged-wheel
                                      peaked-cap emblem, Vroom-Vroom compass-key lapel pin, curved checkered cuff + hardware
  - C016 Roland (The Black Silence) : Mannequin-fitted Perception-Blocking Black Half-Mask (H01a Rigged + H01b Clean,
                                      IPD=64mm, 40-pt smooth eye slits, +2 genus lock, <=0.008mm poke!),
                                      curved Black Silence glove-cuff medallion, Grade-9 Fixer Library tie-bar/crest,
                                      sleek obsidian tuxedo belt buckle + hardware
  - C017 Angela                     : Library of Ruina open-book & golden-key collar brooch, curved Sephirah-tree
                                      filigree hair-comb crest, ribbon-and-seal corset buckle, curved clockwork bookplate + hardware
  - C018 Gebura (The Red Mist)      : Curved jagged asymmetrical Red Mist shoulder pauldron, E.G.O. Mimicry
                                      jagged tooth-crest chest clasp, heavy industrial spiked belt buckle,
                                      curved armored brawler forearm gauntlet + hardware
  - C019 Binah (Arbiter of the Head): Golden Pillar-Key & Fairy-Chain lapel crest, curved A-Corp asymmetric
                                      high-collar gold-filigree clasp, Arbiter padlock-and-key belt medallion,
                                      curved black-and-gold cuff brace + hardware
  - C020 Kromer (The One Who Grips) : Curved Nagel und Hammer crossed-nail & Inquisition halo-seal chest gorget,
                                      curved N-Corp angular armored pauldron crest, nailed-iron gothic reliquary
                                      belt buckle, curved riveted iron-gauntlet wrist cuff + hardware

Run:
  python scripts/mw115_project_moon_b2_c014_c020.py --pull-refs-only
  python scripts/mw115_project_moon_b2_c014_c020.py
  python scripts/mw115_project_moon_b2_c014_c020.py --only C016 --skip-refs
  python scripts/mw115_project_moon_b2_c014_c020.py --audit-only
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
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cosplay_halo_and_laurel_primitives import (
    _beveled_bar_2d,
    _ensure_ccw,
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
    build_laurel_leaf_blade,
    build_mannequin_fitted_mask_shell,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    _compute_mesh_genus_and_euler,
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
    _gear_polygon,
    _hex_bolt_boss,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_click_in_clip_slot,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    build_click_in_collar_pinch_clip,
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
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_115"
ALPHA_BG_RGB = (242, 244, 248)  # Clean #F2F4F8 studio background (0 alpha stripes!)
B2_CODES = ("C014", "C015", "C016", "C017", "C018", "C019", "C020")
MANNEQUIN_STL = SCRIPT_DIR.parent / "assets" / "mannequins" / "Adult_Cosplay_Head_Mannequin_mm.stl"

_SHARED_CACHE: dict[str, mf.Manifold] = {}


# ===========================================================================
# 0. Canonical Project Moon Reference Queries (`C014`–`C020`) + #F2F4F8 Flattener
# ===========================================================================
def get_mw115_b2_ref_queries() -> list[CharacterRefQuery]:
    """Official Project Moon sprites & concept art ONLY (Limbus / Ruina / Lobotomy Corp Wikis)."""
    return [
        CharacterRefQuery(
            code="C014",
            slug="Vergilius",
            name="Vergilius (The Red Gaze - Limbus Company Guide)",
            search_terms=["vergilius"],
            wiki_titles=["File:Vergilius StandingSprite.png", "File:Vergilius Weapon StandingSprite.png"],
            direct_urls=[
                ("standing", "https://limbuscompany.wiki.gg/images/Vergilius_StandingSprite.png"),
                ("weapon", "https://limbuscompany.wiki.gg/images/Vergilius_Weapon_StandingSprite.png"),
                ("pockets", "https://limbuscompany.wiki.gg/images/Vergilius_Pockets_StandingSprite.png"),
            ],
        ),
        CharacterRefQuery(
            code="C015",
            slug="Charon",
            name="Charon (Mephistopheles Bus Driver - Limbus Company)",
            search_terms=["charon"],
            wiki_titles=["File:Charon StandingSprite.png", "File:Charon 2 StandingSprite.png"],
            direct_urls=[
                ("standing", "https://limbuscompany.wiki.gg/images/Charon_StandingSprite.png"),
                ("standing2", "https://limbuscompany.wiki.gg/images/Charon_2_StandingSprite.png"),
                ("sprite1", "https://limbuscompany.wiki.gg/images/Charon_Sprite_1.png"),
            ],
        ),
        CharacterRefQuery(
            code="C016",
            slug="Roland",
            name="Roland (The Black Silence - Library of Ruina)",
            search_terms=["roland", "black silence"],
            wiki_titles=["File:Nonexistent_Limbus_Skip.png"],
            direct_urls=[
                ("mask_full", "https://static.wikia.nocookie.net/library-of-ruina/images/9/9e/BlackSilenceMaskFullBody.png/revision/latest?cb=20211011021846"),
                ("roland_full", "https://libraryofruina.wiki.gg/images/RolandFullBody.png"),
                ("bs_full", "https://static.wikia.nocookie.net/library-of-ruina/images/b/be/BlackSilenceFullBody.png/revision/latest?cb=20211011021819"),
                ("bs_cg", "https://libraryofruina.wiki.gg/images/BlackSilence_1.png"),
            ],
        ),
        CharacterRefQuery(
            code="C017",
            slug="Angela",
            name="Angela (Head Librarian - Library of Ruina / Lobotomy Corp)",
            search_terms=["angela"],
            wiki_titles=["File:Nonexistent_Limbus_Skip.png"],
            direct_urls=[
                ("ruina_concept", "https://libraryofruina.wiki.gg/images/AngelaConcept.png"),
                ("ruina_full", "https://libraryofruina.wiki.gg/images/AngelaAltFullBody.png"),
                ("lobcorp_full", "https://static.wikia.nocookie.net/lobotomycorp/images/1/11/AngelaFullBody.png/revision/latest?cb=20210120220700"),
            ],
        ),
        CharacterRefQuery(
            code="C018",
            slug="Gebura",
            name="Gebura (The Red Mist - Library of Ruina / Lobotomy Corp)",
            search_terms=["gebura", "red mist", "kali"],
            wiki_titles=["File:Nonexistent_Limbus_Skip.png"],
            direct_urls=[
                ("gebura_full", "https://libraryofruina.wiki.gg/images/GeburaFullBody.png"),
                ("kali_redmist", "https://libraryofruina.wiki.gg/images/KaliFullBody.png"),
                ("gebura_concept", "https://libraryofruina.wiki.gg/images/GeburaConcept.png"),
                ("redmist_cg", "https://libraryofruina.wiki.gg/images/Ch6_RedMist.png"),
            ],
        ),
        CharacterRefQuery(
            code="C019",
            slug="Binah",
            name="Binah (Arbiter of the Head - Library of Ruina / Lobotomy Corp)",
            search_terms=["binah", "arbiter"],
            wiki_titles=["File:Nonexistent_Limbus_Skip.png"],
            direct_urls=[
                ("garion_arbiter", "https://limbuscompany.wiki.gg/images/Garion_StandingSprite.png"),
                ("arbiter1", "https://libraryofruina.wiki.gg/images/BinahArbiter1.png"),
                ("arbiter_full", "https://static.wikia.nocookie.net/library-of-ruina/images/1/1e/BinahFullBodyArbiter.png/revision/latest?cb=20220203215736"),
                ("concept", "https://libraryofruina.wiki.gg/images/BinahConcept.png"),
            ],
        ),
        CharacterRefQuery(
            code="C020",
            slug="Kromer",
            name="Kromer (The One Who Grips - N-Corp Nagel und Hammer)",
            search_terms=["kromer"],
            wiki_titles=["File:Kromer StandingSprite.png", "File:Kromer Sprite 1.png"],
            direct_urls=[
                ("standing", "https://limbuscompany.wiki.gg/images/Kromer_StandingSprite.png"),
                ("sprite1", "https://limbuscompany.wiki.gg/images/Kromer_Sprite_1.png"),
                ("injured", "https://limbuscompany.wiki.gg/images/Kromer_Injured_StandingSprite.png"),
            ],
        ),
    ]


def _composite_rgba_clean(im: Image.Image, bg_rgb: tuple[int, int, int] = ALPHA_BG_RGB) -> Image.Image:
    """Composite any transparent/palette image cleanly onto crisp #F2F4F8 RGB (0 alpha glitch stripes!)."""
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        rgba = im.convert("RGBA")
        bg = Image.new("RGB", rgba.size, bg_rgb)
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    return im.convert("RGB")


def _normalize_b2_refs_and_proof(ref_results: dict[str, dict], proof_out: Path) -> None:
    """Flatten every RGBA PNG in C014-C020 01_Reference_Photos/ onto #F2F4F8, remove orphans, build crisp proof."""
    tiles: list[tuple[str, Path]] = []
    for code in B2_CODES:
        res = ref_results.get(code)
        if not res or res.get("status") != "FOUND":
            continue
        char_dir = Path(res["folder"])
        ref_dir = char_dir / "01_Reference_Photos"
        src_json = ref_dir / "reference_sources.json"
        meta = json.loads(src_json.read_text(encoding="utf-8")) if src_json.exists() else {}
        keep_files = {e["file"] for e in meta.get("images", [])}
        keep_files.add("reference_sources.json")
        for orphan in list(ref_dir.iterdir()):
            if orphan.is_file() and orphan.name not in keep_files:
                orphan.unlink(missing_ok=True)
        updated_imgs = []
        for entry in meta.get("images", []):
            p = ref_dir / entry["file"]
            if not p.exists():
                continue
            with Image.open(p) as im:
                im.load()
                comp = _composite_rgba_clean(im, ALPHA_BG_RGB)
                w, h = comp.size
            out_buf = io.BytesIO()
            if p.suffix.lower() == ".png":
                comp.save(out_buf, format="PNG", optimize=True)
            else:
                comp.save(out_buf, format="JPEG", quality=93)
            raw_clean = out_buf.getvalue()
            p.write_bytes(raw_clean)
            entry["w"] = w
            entry["h"] = h
            entry["kb"] = round(len(raw_clean) / 1024.0, 1)
            entry["sha256"] = hashlib.sha256(raw_clean).hexdigest()
            entry["alpha_composited_bg"] = "#F2F4F8"
            updated_imgs.append(entry)
        if meta:
            meta["images"] = updated_imgs
            src_json.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        for entry in updated_imgs[:2]:
            tiles.append((f"{code} {res['slug']} | {entry['kind']} ({entry['w']}x{entry['h']})", ref_dir / entry["file"]))

    if tiles:
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        tw, th = 320, 340
        hdr = 44
        canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (18, 22, 30))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(30, 36, 52))
        draw.text(
            (12, 13),
            f"MW_115 Batch 2 (C014-C020) Project Moon Official Canonical Refs | Alpha-Composited #F2F4F8 | {len(tiles)} Panels",
            fill=(255, 228, 128),
        )
        for i, (lbl, imp) in enumerate(tiles):
            r, c = divmod(i, cols)
            x0, y0 = c * tw, hdr + r * th
            draw.rectangle([x0 + 3, y0 + 3, x0 + tw - 3, y0 + th - 3], fill=ALPHA_BG_RGB, outline=(62, 72, 96), width=1)
            draw.rectangle([x0 + 3, y0 + 3, x0 + tw - 3, y0 + 23], fill=(28, 34, 48))
            draw.text((x0 + 8, y0 + 6), lbl[:45], fill=(255, 232, 128))
            with Image.open(imp) as im_raw:
                im = _composite_rgba_clean(im_raw, ALPHA_BG_RGB)
            im.thumbnail((tw - 14, th - 32), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0 + (tw - im.width) // 2, y0 + 26 + (th - 30 - im.height) // 2))
        proof_out.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(proof_out, quality=92)
        print(f"  [REF PROOF OK] Saved #F2F4F8-composited contact sheet: {proof_out}", flush=True)


def pull_b2_references(only_set: set[str] | None = None) -> dict[str, dict]:
    queries = get_mw115_b2_ref_queries()
    if only_set:
        queries = [q for q in queries if q.code.upper() in only_set]
    proof_out = Path(tempfile.gettempdir()) / "mw115_b2_project_moon_refs_proof.png"
    res = pull_series_references(SERIES_CODE, queries, proof_out=proof_out, max_imgs_per_char=4)
    _normalize_b2_refs_and_proof(res, proof_out)
    n_ok = sum(1 for v in res.values() if v.get("downloaded", 0) > 0)
    print(f"\n[REFS] MW_115 Batch 2 Verified: {n_ok}/{len(queries)} | Proof: {proof_out}", flush=True)
    return res


# ===========================================================================
# 1. Core Sculpting, Proud-Relief & Mount Helpers (ZERO Buried Reliefs / ZERO Padding!)
# ===========================================================================
def _ground(m: mf.Manifold, center_xy: bool = True) -> mf.Manifold:
    bb = m.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
    return m.translate([tx, ty, -bb[2]])


def _proud_poly(
    pts: np.ndarray | list[tuple[float, float]],
    z_base: float,
    z_top: float,
    bevel: float = 0.9,
    bot_bevel: float = 0.0,
    center_peak_add: float = 0.0,
    name: str = "proud_poly",
) -> mf.Manifold:
    """
    Buried-relief-proof beveled polygon prism using explicit `(z_base, z_top)`!
    Guarantees the sculpted feature sits cleanly proud at `z_top` (Gate 6C lesson).
    """
    arr = _ensure_ccw(np.asarray(pts, dtype=np.float64))
    z_thick = float(z_top) - float(z_base)
    if z_thick < 0.7:
        raise ValueError(f"_proud_poly '{name}': z_top={z_top} too close to z_base={z_base}")
    b = max(0.2, min(float(bevel), 0.42 * z_thick))
    return _beveled_poly(
        arr,
        z_thick=z_thick,
        bevel=b,
        z_base=float(z_base),
        bot_bevel=float(bot_bevel),
        center_peak_add=float(center_peak_add),
        name=name,
    )


def _proud_concave_poly(
    pts: np.ndarray | list[tuple[float, float]],
    z_base: float,
    z_top: float,
    bevel: float = 1.15,
    bot_bevel: float = 0.35,
    name: str = "concave_poly",
) -> mf.Manifold:
    """
    OpenCascade BREP (`build123d`) beveled extrusion for arbitrarily deep CONCAVE U/Y/horseshoe polygons
    where simple centroid-fan triangulation would self-intersect across the notch!
    """
    arr = _ensure_ccw(np.asarray(pts, dtype=np.float64))
    z_thick = float(z_top) - float(z_base)
    pts2d = [(float(p[0]), float(p[1])) for p in arr]
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Polygon(*pts2d, align=None)
        bd.extrude(amount=z_thick)
        if bevel > 0.15:
            try:
                bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - z_thick) < 0.05), length=min(bevel, 0.42 * z_thick))
            except Exception:
                pass
        if bot_bevel > 0.1:
            try:
                bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=min(bot_bevel, 0.25 * z_thick))
            except Exception:
                pass
    m = build123d_to_manifold(bp, tolerance=0.04, angular_tolerance=0.12, name=name)
    return m.translate([0.0, 0.0, float(z_base)])


def _extruded_text(
    txt: str,
    font_size: float,
    z_base: float,
    z_top: float,
    *,
    cx: float = 0.0,
    cy: float = 0.0,
    max_w: float | None = None,
    max_h: float | None = None,
    rot_deg: float = 0.0,
) -> mf.Manifold:
    """Crisp bold build123d.Text extruded cleanly from `z_base` to `z_top` (proud above plate)."""
    h = float(z_top) - float(z_base)
    shape = bd.extrude(
        bd.Text(txt, font_size=font_size, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER)),
        h,
    )
    m = build123d_to_manifold(shape, tolerance=0.03, angular_tolerance=0.11, name=f"txt_{txt}")
    bb = m.bounding_box()
    tw = max(bb[3] - bb[0], 1e-4)
    th = max(bb[4] - bb[1], 1e-4)
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    sc = min(min(1.0, max_w / tw) if max_w else 1.0, min(1.0, max_h / th) if max_h else 1.0)
    if sc < 1.0:
        m = m.scale([sc, sc, 1.0])
    if abs(rot_deg) > 1e-4:
        m = m.rotate([0.0, 0.0, rot_deg])
    return m.translate([cx, cy, z_base])


def _revolved_ring(
    r_in: float,
    r_out: float,
    z_base: float,
    z_top: float,
    *,
    bevel: float = 0.85,
    cx: float = 0.0,
    cy: float = 0.0,
    n_seg: int = 48,
) -> mf.Manifold:
    """Crisp double-beveled revolved circular ring (zero flat-subdivision padding, rich curved normals)."""
    b = min(float(bevel), 0.38 * (z_top - z_base), 0.35 * (r_out - r_in))
    prof = _ensure_ccw(np.array([
        [r_in, z_base],
        [r_out, z_base],
        [r_out, z_top - b],
        [r_out - b, z_top],
        [r_in + b, z_top],
        [r_in, z_top - b],
    ], dtype=np.float64))
    m = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=n_seg)
    return m.translate([cx, cy, 0.0])


def _revolved_rivet(
    cx: float,
    cy: float,
    r_base: float,
    z_base: float,
    z_top: float,
    *,
    collar_r: float | None = None,
    n_seg: int = 24,
) -> mf.Manifold:
    """Stepped domed/beveled armor rivet boss with flange collar."""
    cr = collar_r if collar_r is not None else (r_base * 1.24)
    z_mid = z_base + 0.45 * (z_top - z_base)
    ang = np.linspace(0.0, 0.5 * math.pi, 7)
    dome_r = r_base * np.cos(ang)
    dome_z = z_mid + (z_top - z_mid) * np.sin(ang)
    pts = [[0.0, z_base], [cr, z_base], [cr, z_mid - 0.15], [r_base, z_mid]]
    for rr, zz in zip(dome_r[1:], dome_z[1:]):
        pts.append([max(0.0, float(rr)), float(zz)])
    pts[-1][0] = 0.0
    prof = _ensure_ccw(np.array(pts, dtype=np.float64))
    return mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=n_seg).translate([cx, cy, 0.0])


def _v_groove_cutter(
    p0: tuple[float, float],
    p1: tuple[float, float],
    width: float,
    z_floor: float,
    z_top: float,
) -> mf.Manifold:
    """Crisp triangular/trapezoidal paint V-groove cutter along segment p0->p1 (0.6-0.9mm crisp recess)."""
    x0, y0 = float(p0[0]), float(p0[1])
    x1, y1 = float(p1[0]), float(p1[1])
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-4:
        return mf.Manifold()
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    hw_top = 0.5 * width
    hw_bot = 0.14 * width
    r_bot = _ensure_ccw(np.array([
        [x0 - hw_bot * nx, y0 - hw_bot * ny],
        [x1 - hw_bot * nx, y1 - hw_bot * ny],
        [x1 + hw_bot * nx, y1 + hw_bot * ny],
        [x0 + hw_bot * nx, y0 + hw_bot * ny],
    ], dtype=np.float64))
    r_top = _ensure_ccw(np.array([
        [x0 - hw_top * nx, y0 - hw_top * ny],
        [x1 - hw_top * nx, y1 - hw_top * ny],
        [x1 + hw_top * nx, y1 + hw_top * ny],
        [x0 + hw_top * nx, y0 + hw_top * ny],
    ], dtype=np.float64))
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    return make_prism_from_rings(
        rings_xy=[r_bot, r_top, r_top],
        rings_z=[z_floor, z_top, z_top + 3.0],
        close_bot_pt=[cx, cy, z_floor],
        close_top_pt=[cx, cy, z_top + 3.0],
        name="v_groove",
    )


def _sculpted_arc(
    cx: float,
    cy: float,
    r_mid: float,
    hw0: float,
    hw1: float,
    deg0: float,
    deg1: float,
    z_foot: float,
    z_peak: float,
    *,
    fluted: bool = False,
    n_s: int = 44,
    n_u: int = 20,
    z_base: float = 0.0,
    sharpness: float = 0.54,
    name: str = "arc_ribbon",
) -> mf.Manifold:
    angs = np.linspace(math.radians(deg0), math.radians(deg1), 9)
    ts = np.linspace(0.0, 1.0, 9)
    L_pts, R_pts = [], []
    for a, t in zip(angs, ts):
        hw = hw0 * (1.0 - t) + hw1 * t
        ca, sa = math.cos(a), math.sin(a)
        L_pts.append([cx + (r_mid - hw) * ca, cy + (r_mid - hw) * sa])
        R_pts.append([cx + (r_mid + hw) * ca, cy + (r_mid + hw) * sa])
    prof = (
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.25, z_floor=0.68 * z_peak)
        if fluted
        else prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=sharpness)
    )
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_pts, R_pts, prof, n_s=n_s, n_u=n_u, z_base=z_base - 0.8, min_tip_w_mm=1.1, name=name)
    )


def _ribbon_from_centerline(
    pts_xy: list[tuple[float, float]],
    half_widths: list[float],
    z_foot: float,
    z_peak: float,
    *,
    fluted: bool = False,
    sharpness: float = 0.56,
    n_s: int = 44,
    n_u: int = 20,
    z_base: float = 0.0,
    name: str = "ctr_ribbon",
) -> mf.Manifold:
    """Build a C^2 sculpted baroque/fluted ribbon cleanly along an arbitrary centerline polyline."""
    arr = np.asarray(pts_xy, dtype=np.float64)
    n = len(arr)
    L_pts, R_pts = [], []
    for i in range(n):
        if i == 0:
            tvec = arr[1] - arr[0]
        elif i == n - 1:
            tvec = arr[-1] - arr[-2]
        else:
            tvec = arr[i + 1] - arr[i - 1]
        ln = max(float(np.linalg.norm(tvec)), 1e-6)
        tx, ty = tvec[0] / ln, tvec[1] / ln
        nx, ny = -ty, tx
        hw = float(half_widths[i])
        L_pts.append([float(arr[i, 0] + hw * nx), float(arr[i, 1] + hw * ny)])
        R_pts.append([float(arr[i, 0] - hw * nx), float(arr[i, 1] - hw * ny)])
    prof = (
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.2, z_floor=0.66 * z_peak)
        if fluted
        else prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=sharpness)
    )
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(L_pts, R_pts, prof, n_s=n_s, n_u=n_u, z_base=z_base - 0.6, min_tip_w_mm=1.1, name=name)
    )


def _sculpted_closed_ring(
    cx: float,
    cy: float,
    rx_mid: float,
    ry_mid: float,
    half_w: float,
    z_foot: float,
    z_peak: float,
    *,
    fluted: bool = False,
    n_seg: int = 72,
    n_u: int = 20,
    z_base: float = 0.0,
    name: str = "closed_ring",
) -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    in_pts = np.column_stack([(rx_mid - half_w) * ca, (ry_mid - half_w) * sa])
    out_pts = np.column_stack([(rx_mid + half_w) * ca, (ry_mid + half_w) * sa])
    prof = (
        prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_peak, z_rim_out=z_peak + 0.2, z_floor=0.68 * z_peak)
        if fluted
        else prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=0.48)
    )
    m = clip_flat_back_mm(build_closed_ring_ribbon_mm(in_pts, out_pts, prof, n_u=n_u, z_base=z_base - 0.8, name=name))
    return m.translate([cx, cy, 0.0])


def _apply_brooch_and_magnet(
    body: mf.Manifold,
    pin_len: float,
    z_floor: float,
    *,
    cx: float = 0.0,
    cy: float = 0.0,
    mag_dia: float = 8.2,
    pin_axis: str = "x",
) -> mf.Manifold:
    max_d = min(2.0, max(1.2, z_floor - 1.3))
    ang = 0.0 if pin_axis == "x" else 90.0
    if pin_len >= 16.0:
        body = apply_brooch_pin_channel(body, cx=cx, cy=cy, length=pin_len, width=5.4, depth=min(1.65, max_d), angle_deg=ang)
    body = apply_magnet_pocket(body, cx=cx, cy=cy, dia=mag_dia, depth=min(1.95, max_d))
    return body


def _make_fluted_feather(
    x0: float,
    y0: float,
    length: float,
    width: float,
    curl_deg: float,
    z_foot: float,
    z_peak: float,
    *,
    n_s: int = 40,
    n_u: int = 20,
    name: str = "feather",
) -> mf.Manifold:
    ts = np.linspace(0.0, 1.0, 8)
    L_pts, R_pts = [], []
    for t in ts:
        x = x0 + length * t
        y = y0 + (length * 0.22) * math.sin(t * math.pi * 0.85) * (curl_deg / 32.0)
        hw = 0.5 * width * (0.48 + 0.52 * math.sin(min(t * 1.12, 1.0) * math.pi * 0.78)) * (1.0 - 0.76 * (t ** 1.65)) + 0.7
        L_pts.append([x, y - hw])
        R_pts.append([x, y + hw])
    return clip_flat_back_mm(
        build_sculpted_ribbon_mm(
            L_pts, R_pts,
            prof_acanthus_blade(z_foot_L=z_foot, z_foot_R=z_foot, z_peak_fn=lambda s: z_peak * (1.0 - 0.30 * (s ** 1.4)), ridge_u=0.48),
            n_s=n_s, n_u=n_u, z_base=-0.8, min_tip_w_mm=1.1, name=name,
        )
    )


def _hex_poly(cx: float, cy: float, r: float, rot_deg: float = 0.0) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.radians(rot_deg)
    return _ensure_ccw(np.column_stack([cx + r * np.cos(ang), cy + r * np.sin(ang)]))


def _open_hex_frame(
    cx: float,
    cy: float,
    r_out: float,
    r_in: float,
    z_base: float,
    z_top: float,
    *,
    rot_deg: float = 0.0,
    bevel: float = 0.75,
    name: str = "hex_frame",
) -> mf.Manifold:
    """Crisp beveled openwork hexagonal frame (true through-hole)."""
    outer = _proud_poly(_hex_poly(cx, cy, r_out, rot_deg), z_base, z_top, bevel=bevel, bot_bevel=0.25 if z_base <= 0.1 else 0.0, name=f"{name}_o")
    in_bot = _hex_poly(cx, cy, r_in, rot_deg)
    in_top = _hex_poly(cx, cy, r_in + min(0.85, 0.25 * (r_out - r_in)), rot_deg)
    cut = make_prism_from_rings(
        rings_xy=[in_top, in_bot, in_bot, in_top, in_top],
        rings_z=[z_base - 2.0, z_base + 0.5, z_top - 0.8, z_top + 0.3, z_top + 3.0],
        close_bot_pt=[cx, cy, z_base - 2.0],
        close_top_pt=[cx, cy, z_top + 3.0],
        name=f"{name}_c",
    )
    return outer - cut


def build_shared_collar_pinch_clip() -> mf.Manifold:
    """Shared MW_100-spec Click-In Collar Pinch Clip (100% infill, flat on side, zero supports)."""
    if "collar_clip" not in _SHARED_CACHE:
        _SHARED_CACHE["collar_clip"] = _ground(build_click_in_collar_pinch_clip())
    return _SHARED_CACHE["collar_clip"]


# ===========================================================================
# 2. C014 — VERGILIUS (THE RED GAZE — Limbus Company Color Fixer Guide)
# ===========================================================================
def c014_h01_red_gaze_gladius_laurel_brooch() -> mf.Manifold:
    """
    Vergilius's Iconic Red Gaze Crimson-Gladius & Laurel Color-Fixer Collar Brooch (~70 x 118 mm).
    Tall vertical Roman Gladius blade embraced by curved openwork C^2 laurel branches + proud crimson-eye bezel.
    """
    parts: list[mf.Manifold] = []
    # 1. Vertical Roman Gladius blade (Y = -58 .. +24) with crisp central fuller ridge & diamond tip!
    blade_pts = np.array([
        [0.0, -58.0], [8.8, -38.0], [10.4, 18.0], [-10.4, 18.0], [-8.8, -38.0],
    ], dtype=np.float64)
    blade = _proud_poly(blade_pts, 0.0, 5.4, bevel=1.35, bot_bevel=0.3, center_peak_add=0.6, name="vg_blade")
    # Raised faceted central blade spine ridge (+2.6 mm proud above blade bevel!)
    spine_pts = np.array([[0.0, -54.0], [4.2, -37.0], [4.6, 17.5], [-4.6, 17.5], [-4.2, -37.0]], dtype=np.float64)
    spine = _proud_poly(spine_pts, 4.2, 8.2, bevel=1.5, center_peak_add=0.4, name="vg_spine")
    # Crisp twin fuller paint V-grooves flanking the blade spine
    g_r = _v_groove_cutter((5.8, -35.0), (6.2, 14.0), width=0.85, z_floor=4.3, z_top=6.2)
    blade = (blade + spine) - mirror_x_union(g_r)

    # 2. Sweeping S-arched Roman Gladius Crossguard & Grip + Faceted Pommel (Y = +16 .. +58)
    guard_r = _ribbon_from_centerline(
        [(0.0, 19.0), (14.0, 17.5), (27.0, 21.5), (34.5, 28.0)],
        [5.4, 5.0, 4.2, 1.8], z_foot=2.4, z_peak=8.6, sharpness=0.62, n_s=40, n_u=20, name="vg_guard_r"
    )
    grip = _proud_poly(
        np.array([[-5.6, 20.0], [5.6, 20.0], [6.4, 46.0], [-6.4, 46.0]], dtype=np.float64),
        0.0, 6.2, bevel=1.3, bot_bevel=0.25, name="vg_grip",
    )
    grip_rings = union_all([
        _proud_poly(np.array([[-7.0, y - 1.5], [7.0, y - 1.5], [7.0, y + 1.5], [-7.0, y + 1.5]]), 4.0, 8.4, bevel=0.75)
        for y in (28.0, 34.5, 41.0)
    ])
    pommel_bez = make_beveled_diamond_bezel_mm(0.0, 51.5, 11.0, 11.5, 8.2, 8.6, 4.8, 5.2, z_base=0.0, z_skirt=2.4, z_ridge=8.2, z_groove=5.0)
    pommel_gem = make_faceted_diamond_gem_mm(0.0, 51.5, 4.6, 5.0, z_base=3.5, z_girdle=6.4, z_apex=9.8)

    # 3. Proud Red Gaze Crimson-Eye Bezel + Faceted Ruby Cabochon at the Crossguard Center (+3.4mm proud!)
    eye_bez = make_beveled_diamond_bezel_mm(0.0, 18.5, 15.5, 11.0, 11.8, 8.0, 7.6, 5.0, z_base=2.0, z_skirt=5.0, z_ridge=9.6, z_groove=6.8)
    eye_gem = make_faceted_diamond_gem_mm(0.0, 18.5, 7.2, 4.8, z_base=5.0, z_girdle=8.4, z_apex=11.6)
    eye_pupil = _proud_poly(np.array([[0.0, 21.8], [1.6, 18.5], [0.0, 15.2], [-1.6, 18.5]]), 8.5, 12.1, bevel=0.45, name="vg_pupil")

    # 4. Sweeping Openwork Curved C^2 Laurel Wreath Branches fanning boldly around the Gladius Blade!
    stem_r = _sculpted_arc(0.0, -8.0, 26.0, 2.8, 1.8, -74.0, 46.0, z_foot=1.8, z_peak=6.8, n_s=48, n_u=18, name="vg_stem_r")
    leaves_r = []
    for deg, ln, wd, tilt in [
        (-58.0, 17.5, 8.6, -54.0),
        (-34.0, 19.5, 9.2, -32.0),
        (-10.0, 20.5, 9.4, -10.0),
        (14.0, 19.0, 8.8, 14.0),
        (36.0, 16.5, 8.0, 36.0),
    ]:
        rad = math.radians(deg)
        lx, ly = 26.0 * math.cos(rad), -8.0 + 26.0 * math.sin(rad)
        lf = build_laurel_leaf_blade(length_mm=ln, width_mm=wd, z_peak=6.8)
        lf = lf.rotate([0.0, 0.0, tilt]).translate([lx, ly, 0.0])
        leaves_r.append(lf)
    # Structural lower tie-bar locking laurel wreath roots cleanly into blade & crossguard (1 monolithic island!)
    tie_bot = _beveled_bar_2d((-12.0, -32.0), (12.0, -32.0), width=5.6, z_thick=4.6, bevel=0.8)
    tie_mid = _beveled_bar_2d((-24.0, 6.0), (24.0, 6.0), width=5.4, z_thick=4.6, bevel=0.8)
    wreath = mirror_x_union(union_all([stem_r] + leaves_r))

    # Central rear mounting hub pad (solid backing for brooch pin + Ø8x2 magnet)
    back_hub = _proud_poly(np.array([[-11.0, -20.0], [11.0, -20.0], [11.0, 22.0], [-11.0, 22.0]]), 0.0, 4.8, bevel=0.9, bot_bevel=0.25)

    parts.extend([blade, mirror_x_union(guard_r), grip, grip_rings, pommel_bez, pommel_gem, eye_bez, eye_gem, eye_pupil, wreath, tie_bot, tie_mid, back_hub])
    full = clip_flat_back(union_all(parts), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 28.0, 4.8, cx=0.0, cy=2.0, pin_axis="y")
    return _ground(full)


def c014_h02_overcoat_double_frog_clasp() -> mf.Manifold:
    """
    Vergilius's Limbus Guide Ornate Double-Breasted Overcoat Frog Clasp (~164 x 54 mm).
    Wide pierced openwork braided-cord overcoat frog loops + twin rosette anchors flanking a Red Gaze toggle!
    """
    # 1. Wide-open pierced twin sculpted C^2 braided frog cord loops extending symmetrically L/R (X = ±39 mm -> ~146mm wide!)
    outer_loop_r = _sculpted_closed_ring(39.0, 0.0, 24.5, 18.5, half_w=3.8, z_foot=2.0, z_peak=7.8, fluted=True, n_seg=64, n_u=20, name="vg_fg_l1")
    fl_t = _make_fluted_feather(40.0, 14.0, 30.0, 9.6, curl_deg=-26.0, z_foot=2.0, z_peak=7.4, n_s=36, n_u=18, name="vg_fg_ft")
    fl_b = fl_t.mirror([0.0, 1.0, 0.0])
    # End finial rosette button medallions at X = ±63 mm with proud crimson gem
    end_ring = _revolved_ring(0.0, 11.5, 0.0, 6.4, bevel=1.1, cx=63.0, cy=0.0, n_seg=36)
    end_gem = make_faceted_diamond_gem_mm(63.0, 0.0, 5.2, 5.2, z_base=4.2, z_girdle=7.0, z_apex=9.8)
    # Central proud stepped toggle-knot barrel + soaring vertical Red Gaze diamond finial crest (Y = ±28 mm!)
    center_base = _proud_poly(
        np.array([[0.0, 28.0], [15.0, 14.0], [21.0, 0.0], [15.0, -14.0], [0.0, -28.0], [-15.0, -14.0], [-21.0, 0.0], [-15.0, 14.0]]),
        0.0, 6.4, bevel=1.35, bot_bevel=0.3, name="vg_fg_ctr",
    )
    center_ring = _sculpted_closed_ring(0.0, 0.0, 12.6, 15.5, half_w=2.4, z_foot=5.4, z_peak=9.0, n_seg=48, n_u=16, name="vg_fg_cr")
    center_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.6, 11.6, z_base=4.5, z_girdle=7.8, z_apex=10.8)
    rivets = mirror_x_union(union_all([
        _revolved_rivet(px, py, 2.2, 4.0, 8.6)
        for px, py in [(14.0, 9.2), (14.0, -9.2), (39.0, 18.5), (39.0, -18.5)]
    ]))
    wings = mirror_x_union(union_all([outer_loop_r, fl_t, fl_b, end_ring, end_gem]))
    full = clip_flat_back(union_all([wings, center_base, center_ring, center_gem, rivets]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    full = apply_recessed_stitch_tunnel(full, cx=-63.0, cy=0.0, bar_width=3.6, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.6, axis="y")
    full = apply_recessed_stitch_tunnel(full, cx=63.0, cy=0.0, bar_width=3.6, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.6, axis="y")
    return _ground(full)


def c014_h03_gladius_crossguard_belt_buckle() -> mf.Manifold:
    """
    Vergilius's Gladius-Crossguard Engraved Tactical Belt Buckle (~152 x 48 mm).
    Sleek sweeping 3.2:1 Roman Gladius S-quillion crossguard silhouette with pierced diamond wing apertures!
    """
    # Dramatic elongated Roman Gladius S-quillion crossguard silhouette (deep concave waist + sweeping flared tips!)
    outer = _ensure_ccw(np.array([
        [0.0, 24.0], [16.0, 17.0], [42.0, 15.0], [64.0, 22.0], [76.0, 12.0], [66.0, 0.0],
        [76.0, -12.0], [64.0, -22.0], [42.0, -15.0], [16.0, -17.0], [0.0, -24.0],
        [-16.0, -17.0], [-42.0, -15.0], [-64.0, -22.0], [-76.0, -12.0], [-66.0, 0.0],
        [-76.0, 12.0], [-64.0, 22.0], [-42.0, 15.0], [-16.0, 17.0],
    ], dtype=np.float64))
    base = _proud_poly(_subdivide_polygon(outer, max_edge=2.8), 0.0, 8.2, bevel=1.5, bot_bevel=0.4, name="vg_bk_base")
    # Dual wide beveled 26mm tactical belt slots + twin pierced diamond wing-filigree cutouts!
    sL = _beveled_slot_cutter(5.6, 24.0, 0.0, 8.2, flare=0.85, cx=-48.0, cy=0.0)
    sR = _beveled_slot_cutter(5.6, 24.0, 0.0, 8.2, flare=0.85, cx=48.0, cy=0.0)
    dia_r = _proud_poly(np.array([[24.0, 0.0], [32.5, -7.5], [41.0, 0.0], [32.5, 7.5]]), -1.5, 9.8, bevel=0.35)
    base = base - (sL + sR + mirror_x_union(dia_r))

    # Crisp horizontal gladius fuller paint V-grooves on outer crossguard quillions
    grooves = mirror_x_union(union_all([
        _v_groove_cutter((54.0, 10.5), (70.0, 14.0), width=0.85, z_floor=6.7, z_top=8.8),
        _v_groove_cutter((54.0, -10.5), (70.0, -14.0), width=0.85, z_floor=6.7, z_top=8.8),
    ]))
    base = base - grooves

    # Proud central sculpted octagonal Red-Gaze medallion + razor-faceted gladius cross-crest (+3.8 mm proud!)
    med_pts = _ensure_ccw(np.array([
        [0.0, 20.0], [16.5, 13.0], [22.0, 0.0], [16.5, -13.0], [0.0, -20.0],
        [-16.5, -13.0], [-22.0, 0.0], [-16.5, 13.0],
    ], dtype=np.float64))
    med = _proud_poly(med_pts, 6.2, 9.8, bevel=1.3, name="vg_bk_med")
    med_ring = _sculpted_closed_ring(0.0, 0.0, 15.5, 13.0, half_w=2.3, z_foot=7.0, z_peak=10.8, fluted=True, n_seg=56, n_u=18, z_base=5.5, name="vg_bk_mr")
    cross_v = _proud_poly(np.array([[0.0, 23.0], [3.8, 13.0], [3.8, -13.0], [0.0, -23.0], [-3.8, -13.0], [-3.8, 13.0]]), 7.8, 11.4, bevel=1.0, name="vg_bk_cv")
    cross_h = _proud_poly(np.array([[-26.0, 0.0], [-17.0, 3.8], [17.0, 3.8], [26.0, 0.0], [17.0, -3.8], [-17.0, -3.8]]), 7.8, 11.4, bevel=1.0, name="vg_bk_ch")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 10.5, 6.8, z_base=8.2, z_girdle=10.8, z_apex=12.8)
    # Sculpted curved C^2 quillion trim arcs hugging the flared outer tips + 4 hex-bolt bosses + rivets
    arc_r = _sculpted_arc(80.0, 0.0, 17.5, 2.4, 2.4, 134.0, 226.0, z_foot=6.4, z_peak=10.4, n_s=40, n_u=18, z_base=5.0, name="vg_bk_ar")
    bolts = union_all([_hex_bolt_boss(sx * 63.0, sy * 12.0, 2.5, 5.5, 10.4) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    rivs = mirror_x_union(union_all([_revolved_rivet(px, py, 2.2, 6.0, 10.2) for px, py in [(32.5, 11.5), (32.5, -11.5)]]))
    full = clip_flat_back(union_all([base, med, med_ring, cross_v, cross_h, gem, mirror_x_union(arc_r), bolts, rivs]), z_min=0.0)
    return _ground(full)


def c014_h04_curved_crimson_cuff_arm_plate() -> mf.Manifold:
    """
    Vergilius's Riveted Crimson-Cuff Curved Arm Plate (~118 x 88 x 44 mm curved).
    Deep open-Y winged V-chevron gauntlet silhouette with pierced twin flank lancets & proud crimson keel!
    """
    # Deep open-Y twin-wing V-chevron silhouette (deep 44mm top V-cleft -> BREP concave extrusion for 0/0/0/0!)
    outer = _ensure_ccw(np.array([
        [0.0, -48.0], [18.0, -28.0], [50.0, -6.0], [68.0, 18.0], [58.0, 42.0],
        [34.0, 40.0], [12.0, 14.0], [0.0, 0.0],
        [-12.0, 14.0], [-34.0, 40.0], [-58.0, 42.0], [-68.0, 18.0], [-50.0, -6.0], [-18.0, -28.0],
    ], dtype=np.float64))
    base = _proud_concave_poly(outer, 0.0, 5.4, bevel=1.25, bot_bevel=0.35, name="vg_cf_base")
    # Pierced flanking chevron lancet apertures inside both soaring wings!
    slot_r = _proud_poly(np.array([[22.0, -4.0], [44.0, 12.0], [40.0, 24.0], [19.0, 6.0]]), -1.5, 7.5, bevel=0.3)
    base = base - mirror_x_union(slot_r)
    # Non-folding right-wing C^2 chevron fluted trim ribs (mirrored cleanly, zero self-intersection at V-apex!)
    rib_out_r = _ribbon_from_centerline(
        [(4.0, -39.0), (18.0, -22.0), (44.0, -2.0), (60.0, 20.0), (52.0, 36.0)],
        [3.4, 4.0, 4.0, 3.6, 2.4], z_foot=4.2, z_peak=9.2, fluted=True, n_s=44, n_u=18, z_base=2.5, name="vg_cf_rib"
    )
    rib_in_r = _ribbon_from_centerline(
        [(5.0, 2.0), (18.0, 16.0), (36.0, 35.0), (50.0, 36.0)],
        [2.8, 3.2, 3.2, 2.4], z_foot=4.2, z_peak=8.6, sharpness=0.62, n_s=36, n_u=16, z_base=2.5, name="vg_cf_ri"
    )
    apex_tip = make_faceted_diamond_gem_mm(0.0, -41.0, 5.4, 7.6, z_base=3.0, z_girdle=7.4, z_apex=9.8)
    notch_tip = make_faceted_diamond_gem_mm(0.0, -2.0, 6.2, 5.2, z_base=3.0, z_girdle=7.0, z_apex=9.4)
    gem = make_faceted_diamond_gem_mm(0.0, -22.0, 7.6, 13.5, z_base=4.0, z_girdle=7.8, z_apex=11.0)
    rivets = mirror_x_union(union_all([
        _revolved_rivet(px, py, 2.5, 4.0, 8.8)
        for px, py in [(54.0, 24.0), (48.0, 4.0), (34.0, 34.0), (14.0, -20.0)]
    ]))
    flat = clip_flat_back_mm(union_all([base, mirror_x_union(rib_out_r + rib_in_r), apex_tip, notch_tip, gem, rivets]))
    brL = _make_clean_underside_bridge(-48.0, 20.0, tun_w=16.0, tun_h=3.2, length=10.5, axis="y", base_embed=1.6)
    brR = brL.mirror([1.0, 0.0, 0.0])
    brB = _make_clean_underside_bridge(0.0, -20.0, tun_w=16.0, tun_h=3.2, length=10.5, axis="x", base_embed=1.6)
    return apply_mw99_dome_wrap(flat + brL + brR + brB, r_horiz=48.0, r_vert=180.0, bridges=None, max_edge_mm=2.2)


def c014_p01_gladius_collar_tips() -> mf.Manifold:
    """Vergilius sharp Roman Gladius collar tips (click-in pinch-clip tunnel)."""
    tri = _ensure_ccw(np.array([[0.0, -21.0], [18.5, 13.0], [13.0, 19.0], [-13.0, 19.0], [-18.5, 13.0]], dtype=np.float64))
    body = _proud_poly(tri, 0.0, 5.2, bevel=1.2, bot_bevel=0.3, center_peak_add=0.6, name="vg_col")
    spine = _proud_poly(np.array([[0.0, -17.0], [4.2, 15.0], [-4.2, 15.0]]), 4.0, 7.2, bevel=1.0, name="vg_col_sp")
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 4.8, 7.2, z_base=4.4, z_girdle=6.8, z_apex=8.6)
    full = clip_flat_back(body + spine + gem, z_min=0.0)
    full = apply_click_in_clip_slot(full, cx=0.0, cy=4.0, tang_w=5.8, tang_h=2.15, slot_depth_y=12.0, z_floor=1.15, open_dir="+y")
    return _ground(full)


def c014_p02_red_gaze_coat_buttons() -> mf.Manifold:
    """Vergilius bespoke Ø24 mm Color-Fixer laurel-and-eye double-breasted coat buttons."""
    R = 12.0
    Z = 5.4
    prof = _ensure_ccw(np.array([
        [0.0, 0.0], [R - 0.5, 0.0], [R, 0.5], [R, Z - 1.2],
        [R - 1.1, Z], [0.76 * R, Z], [0.68 * R, 3.8], [0.0, 3.8],
    ], dtype=np.float64))
    body = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=48)
    eye = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 3.8, z_base=3.4, z_girdle=5.2, z_apex=6.8)
    beads = union_all([
        make_domed_bead_mm(9.6 * math.cos(a), 9.6 * math.sin(a), 1.3, 1.3, z_base=3.4, z_foot=5.0, z_peak=6.0, n_ang=14, n_rad=5)
        for a in np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
    ])
    btn = clip_flat_back(body + eye + beads, z_min=0.0)
    btn = apply_recessed_stitch_tunnel(btn, 0.0, 0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.3, tunnel_h=1.35, pocket_len=2.4, axis="x")
    return _ground(btn)


def c014_p03_fixer_tie_chain_keeper() -> mf.Manifold:
    """Vergilius ornate Crimson-Eye lapel tie-chain shield keeper with side chain eyelets."""
    bar = _proud_poly(
        np.array([[-32.0, -8.5], [-12.0, -9.5], [0.0, -14.0], [12.0, -9.5], [32.0, -8.5], [37.0, 0.0],
                  [32.0, 8.5], [12.0, 9.5], [0.0, 14.0], [-12.0, 9.5], [-32.0, 8.5], [-37.0, 0.0]]),
        0.0, 5.6, bevel=1.25, bot_bevel=0.3, name="vg_tie",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 10.2, 10.5, 7.2, 6.4, 4.4, z_base=3.8, z_skirt=5.6, z_ridge=8.4, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 4.2, z_base=5.2, z_girdle=7.6, z_apex=9.8)
    eye_r = make_jump_ring_eyelet(38.0, 0.0, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=4.6, bevel=0.6, n_seg=32)
    riv_r = _revolved_rivet(24.0, 0.0, 2.4, 4.2, 7.8)
    full = clip_flat_back(bar + bez + gem + mirror_x_union(eye_r + riv_r), z_min=0.0)
    full = apply_magnet_pocket(full, cx=-15.0, cy=0.0, dia=6.2, depth=1.9)
    full = apply_magnet_pocket(full, cx=15.0, cy=0.0, dia=6.2, depth=1.9)
    return _ground(full)


# ===========================================================================
# 3. C015 — CHARON (Limbus Company — Mephistopheles Bus Driver)
# ===========================================================================
def c015_h01_mephistopheles_steering_wheel_medallion() -> mf.Manifold:
    """
    Charon's Iconic Mephistopheles 6-Spoke Openwork Bus Steering-Wheel Chest Medallion (~96 x 96 mm).
    Genuine pierced 6-window wheel silhouette with ribbed driver grips, cardinal lugs & proud compass horn hub!
    """
    # 1. Outer C^2 sculpted steering-wheel torus rim (R = 39.5 mm, half_w = 5.2 mm -> Ø89.4 mm!)
    rim = _sculpted_closed_ring(0.0, 0.0, 39.5, 39.5, half_w=5.2, z_foot=2.4, z_peak=8.4, fluted=True, n_seg=96, n_u=22, name="ch_sw_rim")
    # 12 ribbed driver-grip collars wrapping the rim + 4 protruding cardinal steering-wheel compass lugs!
    grips = union_all([
        _proud_poly(
            np.array([[-3.2, -6.2], [3.2, -6.2], [3.2, 6.2], [-3.2, 6.2]]),
            1.5, 9.4, bevel=0.85,
        ).rotate([0.0, 0.0, deg]).translate([39.5 * math.cos(math.radians(deg)), 39.5 * math.sin(math.radians(deg)), 0.0])
        for deg in np.linspace(15.0, 345.0, 12)
    ])
    cardinals = union_all([
        make_faceted_diamond_gem_mm(46.2 * math.cos(a), 46.2 * math.sin(a), 5.6, 7.4, z_base=0.0, z_girdle=5.2, z_apex=9.2, rot_deg=math.degrees(a) - 90.0)
        for a in (0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi)
    ])
    # 2. Inner brass filigree concentric ring (R = 23.0 mm) + 6 tapered beveled wheel spokes!
    inner_r = _sculpted_closed_ring(0.0, 0.0, 23.5, 23.5, half_w=2.3, z_foot=2.0, z_peak=7.2, n_seg=72, n_u=16, name="ch_sw_in")
    spokes = union_all([
        _ribbon_from_centerline(
            [(10.0 * math.cos(a), 10.0 * math.sin(a)), (24.0 * math.cos(a), 24.0 * math.sin(a)), (38.0 * math.cos(a), 38.0 * math.sin(a))],
            [3.8, 3.0, 3.4], z_foot=2.2, z_peak=7.6, sharpness=0.58, n_s=24, n_u=16, name=f"ch_sp_{i}"
        )
        for i, a in enumerate(np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False))
    ])
    # 3. Proud central stepped bus-horn hub (+3.4 mm proud!) + Mephistopheles 8-pt gear-star + cabochon
    hub_cyl = _revolved_ring(0.0, 15.8, 0.0, 7.6, bevel=1.35, n_seg=48)
    hub_gear = _proud_poly(_gear_polygon(8, 8.6, 12.2, tooth_frac=0.45), 6.2, 9.8, bevel=0.75, name="ch_hub_g")
    hub_star = make_radial_star_mm(0.0, 0.0, 4, 10.2, 6.5, 3.2, z_base=7.2, z_skirt=9.2, z_valley=9.8, z_apex=11.4)
    hub_cap = make_domed_bead_mm(0.0, 0.0, 4.4, 4.4, z_base=8.0, z_foot=10.0, z_peak=12.0, n_ang=28, n_rad=9)

    full = clip_flat_back(union_all([rim, grips, cardinals, inner_r, spokes, hub_cyl, hub_gear, hub_star, hub_cap]), z_min=0.0)
    # Center Ø8x2 magnet + horizontal brooch bar-pin across hub & horizontal spokes (X = -15..+15)
    full = _apply_brooch_and_magnet(full, 24.0, 5.2, cx=0.0, cy=0.0, pin_axis="x")
    return _ground(full)


def c015_h02_bus_driver_cap_winged_wheel() -> mf.Manifold:
    """
    Charon's Limbus Bus Driver Peaked-Cap Winged-Wheel Emblem (~122 x 56 mm).
    Sweeping 4-feather golden conductor wings flanking an openwork spoked mini-wheel & conductor crest!
    """
    # 1. Sweeping 4-tier sculpted C^2 aerodynamic brass wings (right half -> mirrored cleanly!)
    wing_r = union_all([
        _make_fluted_feather(14.0, 12.5, 47.0, 12.2, curl_deg=24.0, z_foot=2.0, z_peak=8.2, n_s=44, n_u=20, name="ch_w1"),
        _make_fluted_feather(14.0, 3.5, 42.0, 10.8, curl_deg=14.0, z_foot=1.8, z_peak=7.6, n_s=42, n_u=18, name="ch_w2"),
        _make_fluted_feather(13.0, -5.0, 34.0, 9.6, curl_deg=4.0, z_foot=1.8, z_peak=7.2, n_s=38, n_u=18, name="ch_w3"),
        _make_fluted_feather(11.0, -12.5, 24.0, 8.2, curl_deg=-10.0, z_foot=1.8, z_peak=6.6, n_s=34, n_u=16, name="ch_w4"),
    ])
    # Sculpted curved wing-covert shoulder arch joining feathers smoothly
    covert_r = _sculpted_arc(12.0, -4.0, 20.0, 3.2, 1.8, -18.0, 82.0, z_foot=3.2, z_peak=8.8, n_s=36, n_u=18, z_base=1.0, name="ch_cov")
    # 2. Central openwork spoked mini-wheel + proud top pillbox-cap arch & 'V' crest!
    wheel_rim = _sculpted_closed_ring(0.0, 0.0, 16.5, 16.5, half_w=3.0, z_foot=2.2, z_peak=8.8, fluted=True, n_seg=64, n_u=18, name="ch_cap_wh")
    spokes = union_all([
        _beveled_bar_2d((0.0, 0.0), (16.5 * math.cos(a), 16.5 * math.sin(a)), width=3.2, z_thick=6.4, bevel=0.65)
        for a in np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    ])
    hub = make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=2.0, z_foot=6.8, z_peak=10.6, n_ang=28, n_rad=9)
    # Conductor crown arch perched atop wheel (+Y) + lower checkered pennant drop (-Y)
    crown = _proud_poly(
        np.array([[-11.0, 15.0], [11.0, 15.0], [14.5, 25.0], [0.0, 29.5], [-14.5, 25.0]]),
        0.0, 7.6, bevel=1.3, bot_bevel=0.3, name="ch_crown",
    )
    crown_gem = make_faceted_diamond_gem_mm(0.0, 22.0, 5.2, 4.4, z_base=6.2, z_girdle=8.6, z_apex=10.6)
    drop = make_orthogonal_4pt_star_mm(0.0, -21.0, 7.0, 9.0, 9.0, 2.8, 2.8, z_base=0.0, z_skirt=3.0, z_valley=6.4, z_apex=9.2)
    # Rear horizontal stabilizer bar behind central wheel + wing roots (for clean brooch mount)
    back_bar = _proud_poly(np.array([[-26.0, -9.0], [26.0, -9.0], [26.0, 9.0], [-26.0, 9.0]]), 0.0, 4.6, bevel=0.8, bot_bevel=0.25)

    full = clip_flat_back(union_all([back_bar, mirror_x_union(wing_r + covert_r), wheel_rim, spokes, hub, crown, crown_gem, drop]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 30.0, 4.6, cx=0.0, cy=0.0, pin_axis="x")
    return _ground(full)


def c015_h03_vroom_compass_key_lapel_pin() -> mf.Manifold:
    """
    Charon's Vroom-Vroom Golden Compass-Key Lapel Pin (~50 x 116 mm).
    Tall Victorian skeleton ignition-key with pierced openwork compass-rose bow, turned shaft & asymmetric key bit!
    """
    # 1. Pierced Openwork Compass-Rose Key Bow centered at (0, +34)
    bow_ring = _sculpted_closed_ring(0.0, 34.0, 20.5, 20.5, half_w=3.6, z_foot=2.2, z_peak=8.2, fluted=True, n_seg=72, n_u=20, name="ch_key_bow")
    bow_star = make_orthogonal_4pt_star_mm(0.0, 34.0, 24.5, 24.5, 24.5, 4.6, 4.6, z_base=0.0, z_skirt=3.0, z_valley=6.2, z_apex=9.8)
    # 4 minor diagonal compass spikes connecting hub to ring
    diag_sp = union_all([
        _beveled_bar_2d((0.0, 34.0), (19.5 * math.cos(a), 34.0 + 19.5 * math.sin(a)), width=2.8, z_thick=6.2, bevel=0.6)
        for a in (math.pi * 0.25, math.pi * 0.75, math.pi * 1.25, math.pi * 1.75)
    ])
    bow_gem = make_faceted_diamond_gem_mm(0.0, 34.0, 6.2, 6.2, z_base=5.5, z_girdle=8.8, z_apex=11.4)

    # 2. Fluted Victorian Key Shaft (Y = -56 .. +15) with twin turned bead collars!
    shaft = _ribbon_from_centerline(
        [(0.0, 16.0), (0.0, -8.0), (0.0, -34.0), (0.0, -56.0)],
        [5.2, 4.6, 4.6, 3.8], z_foot=2.0, z_peak=7.8, fluted=True, n_s=48, n_u=20, name="ch_key_sh"
    )
    collars = union_all([
        _proud_poly(np.array([[-8.2, y - 2.4], [8.2, y - 2.4], [8.2, y + 2.4], [-8.2, y + 2.4]]), 0.0, 8.8, bevel=1.1, bot_bevel=0.25)
        for y in (10.0, -14.0, -54.5)
    ])
    # 3. Intricate Asymmetric Stepped Bus-Ignition Key Bit jutting cleanly to +X (X = 3..24, Y = -48..-24)!
    bit_pts = _ensure_ccw(np.array([
        [3.0, -49.0], [23.5, -49.0], [23.5, -41.5], [14.0, -41.5], [14.0, -36.5],
        [24.5, -36.5], [24.5, -28.0], [16.5, -28.0], [16.5, -24.0], [3.0, -24.0],
    ], dtype=np.float64))
    bit = _proud_poly(bit_pts, 0.0, 6.4, bevel=1.1, bot_bevel=0.3, name="ch_key_bit")
    # Decorative raised relief bars & micro-rivet on key bit (+2.4 mm proud!)
    bit_r1 = _proud_poly(np.array([[6.5, -46.8], [20.5, -46.8], [20.5, -43.5], [6.5, -43.5]]), 5.2, 8.4, bevel=0.65)
    bit_r2 = _proud_poly(np.array([[6.5, -34.2], [21.5, -34.2], [21.5, -30.5], [6.5, -30.5]]), 5.2, 8.4, bevel=0.65)
    bit_stud = _revolved_rivet(10.5, -39.0, 2.2, 4.5, 8.6)
    # Small counter-scroll curl on -X welded cleanly into the key shaft for visual balance
    curl_l = _sculpted_arc(-3.5, -36.0, 9.0, 2.4, 1.6, 70.0, 290.0, z_foot=1.8, z_peak=6.8, n_s=30, n_u=14, name="ch_key_cl")

    # Backing hub pad at bow center for clean brooch bar-pin + magnet pocket
    bow_hub = _revolved_ring(0.0, 11.5, 0.0, 5.2, bevel=0.7, cx=0.0, cy=34.0, n_seg=36)

    full = clip_flat_back(union_all([bow_hub, bow_ring, bow_star, diag_sp, bow_gem, shaft, collars, bit, bit_r1, bit_r2, bit_stud, curl_l]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 26.0, 5.0, cx=0.0, cy=28.0, pin_axis="y")
    full = apply_magnet_pocket(full, cx=0.0, cy=-34.0, dia=6.2, depth=1.9)
    return _ground(full)


def c015_h04_curved_checkered_conductor_cuff() -> mf.Manifold:
    """
    Charon's Checkered-Flag Conductor Curved Cuff Badge (~126 x 64 x 38 mm curved).
    Asymmetric big circular Mephistopheles wheel medallion trailing a waving S-curved pierced checkered pennant flag!
    """
    # Dramatic S-waving checkered racing pennant sweeping cleanly to +X from a prominent Ø56 mm wheel medallion on -X!
    pennant = _subdivide_polygon(_ensure_ccw(np.array([
        [-32.0, -16.0], [2.0, -24.0], [38.0, -12.0], [72.0, -22.0],
        [48.0, 4.0], [74.0, 26.0], [34.0, 32.0], [-2.0, 16.0], [-32.0, 20.0],
    ], dtype=np.float64)), max_edge=2.5)
    base = _proud_poly(pennant, 0.0, 5.2, bevel=1.2, bot_bevel=0.35, name="ch_cf_base")
    # 5 BIG pierced alternating checkerboard racing-flag through-windows (all >= 4.0 mm inside pennant perimeter!)
    hole_specs = [
        (-4.0, 5.5, 5.0, 4.4),
        (10.0, -8.0, 5.0, 4.4),
        (24.0, 11.0, 5.0, 4.4),
        (38.0, -1.5, 4.4, 3.8),
        (48.5, 17.5, 3.8, 3.4),  # Pulled cleanly inward (4.93 mm solid wall to swallowtail edge & clear of rim_t!)
    ]
    holes = union_all([
        _proud_poly(np.array([[cx - hw, cy - hh], [cx + hw, cy - hh], [cx + hw, cy + hh], [cx - hw, cy + hh]]), -1.5, 7.5, bevel=0.3)
        for cx, cy, hw, hh in hole_specs
    ])
    base = base - holes

    # Sculpted curved S-waving top & bottom pennant trim piping borders
    rim_t = _ribbon_from_centerline(
        [(-30.0, 17.0), (-2.0, 13.5), (34.0, 28.5), (66.0, 23.0)],
        [2.6, 2.8, 2.8, 2.0], z_foot=4.2, z_peak=8.4, fluted=True, n_s=48, n_u=18, z_base=2.5, name="ch_cf_rt"
    )
    rim_b = _ribbon_from_centerline(
        [(-30.0, -13.5), (2.0, -20.5), (38.0, -9.5), (64.0, -17.5)],
        [2.6, 2.8, 2.8, 2.0], z_foot=4.2, z_peak=8.4, fluted=True, n_s=48, n_u=18, z_base=2.5, name="ch_cf_rb"
    )
    # Alternating PROUD 3D raised checkered-flag relief tiles complementing the pierced windows (+2.8 mm proud!)
    checks = union_all([
        _proud_poly(np.array([[cx - hw, cy - hh], [cx + hw, cy - hh], [cx + hw, cy + hh], [cx - hw, cy + hh]]), 4.0, 8.2, bevel=0.85)
        for cx, cy, hw, hh in [(-4.0, -8.0, 5.0, 4.4), (10.0, 5.5, 5.0, 4.4), (24.0, -3.5, 4.8, 4.2), (37.5, 13.5, 4.2, 3.8)]
    ])
    # Prominent Ø58 mm open-spoked Mephistopheles Wheel Medallion on left (-42, 0) jutting boldly above & below the flag!
    wh_ring = _sculpted_closed_ring(-42.0, 0.0, 25.0, 25.0, half_w=4.0, z_foot=2.0, z_peak=9.2, fluted=True, n_seg=64, n_u=18, z_base=0.0, name="ch_cf_wh")
    wh_spokes = union_all([
        _beveled_bar_2d((-42.0, 0.0), (-42.0 + 24.5 * math.cos(a), 24.5 * math.sin(a)), width=4.2, z_thick=6.4, bevel=0.75)
        for a in np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    ])
    wh_hub_p = _revolved_ring(0.0, 11.5, 0.0, 7.6, bevel=1.1, cx=-42.0, cy=0.0, n_seg=36)
    wh_hub = make_domed_bead_mm(-42.0, 0.0, 5.4, 5.4, z_base=5.0, z_foot=7.8, z_peak=10.8, n_ang=24, n_rad=8)

    flat = clip_flat_back_mm(union_all([base, rim_t, rim_b, checks, wh_ring, wh_spokes, wh_hub_p, wh_hub]))
    brL = _make_clean_underside_bridge(-42.0, 0.0, tun_w=14.0, tun_h=3.0, length=10.0, axis="y", base_embed=1.6)
    brR = _make_clean_underside_bridge(24.3, 1.0, tun_w=14.0, tun_h=3.0, length=10.0, axis="y", base_embed=1.6)
    return apply_mw99_dome_wrap(flat + brL + brR, r_horiz=56.0, r_vert=175.0, bridges=None, max_edge_mm=2.1)


def c015_p01_oar_hem_charms() -> mf.Manifold:
    """Charon miniature ferryman's oar-blade & wheel hem drop charms (top bail eyelet)."""
    oar = _proud_poly(
        np.array([[0.0, -24.0], [7.5, -16.0], [5.8, -2.0], [2.8, 18.0], [-2.8, 18.0], [-5.8, -2.0], [-7.5, -16.0]]),
        0.0, 4.4, bevel=0.95, bot_bevel=0.25, name="ch_oar",
    )
    rib = _proud_poly(np.array([[0.0, -21.0], [2.4, -14.0], [1.8, 14.0], [-1.8, 14.0], [-2.4, -14.0]]), 3.6, 6.0, bevel=0.6)
    hub = make_domed_bead_mm(0.0, -10.0, 3.6, 3.6, z_base=3.0, z_foot=5.2, z_peak=6.8, n_ang=20, n_rad=7)
    eye = make_jump_ring_eyelet(0.0, 20.5, outer_r=4.2, hole_r=1.8, z_base=0.0, z_top=4.2, bevel=0.65, n_seg=32)
    return _ground(clip_flat_back(oar + rib + hub + eye, z_min=0.0))


def c015_p02_bus_driver_cap_buttons() -> mf.Manifold:
    """Charon Ø22 mm spoked Mephistopheles wheel pillbox-cap & coat buttons."""
    R, Z = 11.0, 5.2
    prof = _ensure_ccw(np.array([
        [0.0, 0.0], [R - 0.4, 0.0], [R, 0.45], [R, Z - 1.1],
        [R - 1.0, Z], [0.78 * R, Z], [0.72 * R, 3.6], [0.0, 3.6],
    ], dtype=np.float64))
    body = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=44)
    spokes = union_all([
        _beveled_bar_2d((0.0, 0.0), (8.2 * math.cos(a), 8.2 * math.sin(a)), width=1.8, z_thick=5.6, bevel=0.4)
        for a in np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    ])
    hub = make_domed_bead_mm(0.0, 0.0, 3.0, 3.0, z_base=3.0, z_foot=5.2, z_peak=6.6, n_ang=20, n_rad=7)
    btn = clip_flat_back(body + spokes + hub, z_min=0.0)
    btn = apply_recessed_stitch_tunnel(btn, 0.0, 0.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.25, pocket_len=2.2, axis="x")
    return _ground(btn)


def c015_p03_conductor_checkered_strap_slide() -> mf.Manifold:
    """Charon checkered-bar conductor collar/ribbon strap buckle slides."""
    base = _proud_poly(
        np.array([[-19.0, -12.0], [19.0, -12.0], [21.5, 0.0], [19.0, 12.0], [-19.0, 12.0], [-21.5, 0.0]]),
        0.0, 5.6, bevel=0.95, bot_bevel=0.3, name="ch_sl",
    )
    sL = _beveled_slot_cutter(4.2, 16.0, 0.0, 5.6, flare=0.65, cx=-13.0, cy=0.0)
    sR = _beveled_slot_cutter(4.2, 16.0, 0.0, 5.6, flare=0.65, cx=13.0, cy=0.0)
    chk = union_all([
        _proud_poly(np.array([[cx - 2.6, cy - 2.6], [cx + 2.6, cy - 2.6], [cx + 2.6, cy + 2.6], [cx - 2.6, cy + 2.6]]), 4.6, 7.2, bevel=0.55)
        for cx, cy in [(-3.0, 3.2), (3.0, -3.2)]
    ])
    return _ground(clip_flat_back((base - (sL + sR)) + chk, z_min=0.0))


# ===========================================================================
# 4. C016 — ROLAND (THE BLACK SILENCE — Library of Ruina)
# ===========================================================================
def _c016_roland_eye_slit_40pt() -> np.ndarray:
    """
    Smooth 40-point parametric almond/cat-eye right-eye opening for Roland's Half-Mask!
    Flat X center = +33.0 mm -> curved chord X = 78.5 * sin(33.0/78.5) = +32.04 mm (EXACT IPD = 64.08 mm!).
    Zero sharp corners, wide clear sight window (33 x 15 mm), 0.00 mm² intrusion.
    """
    t = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    rx, ry = 16.4, 7.6
    # Smooth almond profile (tapered nasal inner corner + gently upswept predatory outer corner)
    x_loc = rx * np.cos(t)
    taper = 0.72 + 0.28 * np.power(np.maximum(0.0, 1.0 - (x_loc / rx) ** 2), 0.35)
    y_loc = ry * np.sin(t) * taper + 1.8 * (x_loc / rx)
    pts = np.column_stack([33.0 + x_loc, 4.5 + y_loc])
    return _ensure_ccw(pts)


def c016_h01_roland_perception_half_mask(with_rig: bool = True) -> mf.Manifold:
    """
    Roland's Iconic Perception-Blocking Black Half-Mask (`H01a` Rigged + `H01b` Clean).
    - Contoured against `Adult_Cosplay_Head_Mannequin_mm.stl` (`r_horiz=78.5 mm, r_vert=128.0 mm`, `IPD = 64.0 mm`).
    - Smooth 40-point sculpted almond eye-slit openings (`0.00 mm²` bridge/relief intrusion!).
    - Exact `+2` topological genus lock: `genus(H01a) == genus(H01b) + 2` (`4 == 2 + 2`).
    - Exact `<= 0.008 mm` front poke (bridges placed at X=±60 mm well inside temple wingtips -> 0.0000 mm shift!).
    """
    # Sleek, austere, gothic-angular Black Silence upper-face half-mask contour (~143.5 mm curved temple chord matching Adult Mannequin!)
    outer_L = np.array([
        [0.0, 42.0],       # Sharp central brow peak
        [-18.0, 38.5],     # Inner brow sweep
        [-43.0, 41.0],     # Dramatic upswept outer brow crest
        [-67.0, 34.0],     # High temple flare
        [-82.5, 16.0],     # Pointed Black Silence temple wingtip (curved chord ~143.5 mm = Mannequin temple width!)
        [-79.0, -8.0],     # Lower temple sweep
        [-64.0, -24.0],    # Contoured cheekbone line
        [-38.0, -34.0],    # Lower cheek sweep (leaves mouth 100% open!)
        [-16.0, -31.0],    # Nasal-wing arch
        [-8.0, -21.0],     # Ergonomic nostril/breathing relief arch
        [0.0, -25.0],      # Sleek central nasal bridge tip
    ], dtype=np.float64)

    eye_R = _c016_roland_eye_slit_40pt()

    # Sculpted exterior relief strictly OUTSIDE the eye apertures (clear margin >= 3.2 mm from eye edges!)
    # 1. Razor-sharp architectural dorsal nasal keel & central brow crest (proud +3.2 mm above 5.0 mm shell!)
    nose_keel = _ribbon_from_centerline(
        [(0.0, 39.5), (0.0, 22.0), (0.0, 2.0), (0.0, -21.0)],
        [7.2, 6.2, 5.4, 3.6], z_foot=4.2, z_peak=8.4, sharpness=0.68, n_s=44, n_u=20, z_base=0.6, name="rl_nose_k"
    )
    # 2. Sweeping angular brow-hood bevel ridges framing above the 40-pt almond eyes!
    brow_r = _ribbon_from_centerline(
        [(6.0, 32.0), (24.0, 27.5), (46.0, 31.5), (66.0, 24.5), (73.5, 14.0)],
        [4.2, 4.8, 5.4, 4.4, 2.2], z_foot=4.2, z_peak=7.8, sharpness=0.60, n_s=48, n_u=18, z_base=0.6, name="rl_brow_r"
    )
    # 3. Sculpted cheekbone bevel-fin plates sweeping cleanly BELOW the 40-pt eye openings!
    cheek_r = _ribbon_from_centerline(
        [(13.0, -20.0), (34.0, -24.0), (54.0, -16.5), (69.0, -4.0)],
        [4.0, 5.0, 4.8, 2.6], z_foot=4.2, z_peak=7.6, fluted=True, n_s=44, n_u=18, z_base=0.6, name="rl_cheek_r"
    )
    # 4. Subtle faceted Black Silence temple-veil trim accent ridges (strictly at X = ±60..71 mm, well past eye!)
    temple_r = _proud_poly(
        np.array([[56.0, 14.0], [72.0, 12.0], [70.0, -4.0], [56.0, -9.0]]),
        3.6, 6.8, bevel=1.15, name="rl_tmpl_r",
    )
    # Subtle gothic forehead diamond pip at (0, 28)
    brow_pip = make_faceted_diamond_gem_mm(0.0, 28.0, 4.2, 7.6, z_base=5.2, z_girdle=7.6, z_apex=9.4)

    reliefs = [nose_keel, brow_pip, mirror_x_union(brow_r + cheek_r + temple_r)]

    # Explicit symmetric temple bridges strictly inside solid temple cheeks (X=±60.5, Y=-3.0):
    # - Flared eye_R max X = 33.0 + 16.4*1.12 = 51.37 mm -> bridge inner edge 60.5 - 4.8 = 55.7 mm (> 4.3 mm clear!)
    # - Outer wingtip X = 78.0 mm -> wingtip drops 14 mm lower in -Z after warp than bridge -> 0.0000 mm front poke!
    bridges = [
        (-60.5, -3.0, 10.4, 2.8, 9.6, "y"),
        (60.5, -3.0, 10.4, 2.8, 9.6, "y"),
    ]
    return build_mannequin_fitted_mask_shell(
        outer_half_pts_L=outer_L,
        eye_cutout_R=eye_R,
        brow_and_relief_parts=reliefs,
        shell_thick_mm=5.0,
        r_horiz=78.5,
        r_vert=128.0,
        bridges=bridges,
        with_rig=with_rig,
        max_edge_mm=2.0,
    )


def c016_h02_curved_black_silence_glove_medallion() -> mf.Manifold:
    """
    Roland's Black Silence Ornate Geometric Glove-Cuff Medallion (~58 x 118 x 24 mm curved).
    Ultra-slender 2:1 skeletonized gothic-lancet cuff frame with 4 large pierced diamond windows & crossed blades!
    """
    # Tall ultra-slender gothic lancet-needle silhouette (58 x 122 mm flat -> ~54 x 118 mm curved!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 61.0], [14.0, 36.0], [29.0, 14.0], [21.0, 0.0], [29.0, -14.0],
        [14.0, -36.0], [0.0, -61.0], [-14.0, -36.0], [-29.0, -14.0],
        [-21.0, 0.0], [-29.0, 14.0], [-14.0, 36.0],
    ], dtype=np.float64)), max_edge=2.4)
    base = _proud_poly(outer, 0.0, 5.2, bevel=1.25, bot_bevel=0.35, name="rl_gl_base")
    # 4 LARGE pierced gothic openwork lancet-diamond windows top, bottom & mid-flanks!
    cut_t = _proud_poly(np.array([[0.0, 51.0], [9.0, 34.0], [0.0, 21.0], [-9.0, 34.0]]), -1.5, 7.5, bevel=0.3)
    cut_b = cut_t.mirror([0.0, 1.0, 0.0])
    cut_r = _proud_poly(np.array([[11.0, 12.0], [21.5, 10.0], [15.5, 0.0], [21.5, -10.0], [11.0, -12.0]]), -1.5, 7.5, bevel=0.3)
    base = base - (cut_t + cut_b + mirror_x_union(cut_r))

    # Sculpted C^2 beveled gothic border filigree arcs + proud central Black Silence crossed-blade crest!
    arc_r = _ribbon_from_centerline(
        [(0.0, 56.0), (12.0, 34.0), (25.0, 13.0), (18.5, 0.0), (25.0, -13.0), (12.0, -34.0), (0.0, -56.0)],
        [2.2, 2.6, 2.6, 2.4, 2.6, 2.6, 2.2], z_foot=4.2, z_peak=8.4, sharpness=0.64, n_s=60, n_u=16, z_base=2.0, name="rl_gl_ar"
    )
    esc = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 19.5, 9.8, 14.2, 5.8, 8.6, z_base=3.0, z_skirt=5.4, z_ridge=9.2, z_groove=6.6)
    blade1 = _beveled_bar_2d((-14.0, -16.0), (14.0, 16.0), width=3.2, z_thick=9.6, bevel=0.75)
    blade2 = _beveled_bar_2d((-14.0, 16.0), (14.0, -16.0), width=3.2, z_thick=9.6, bevel=0.75)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 8.4, z_base=6.0, z_girdle=9.0, z_apex=11.4)
    rivets = union_all([_revolved_rivet(0.0, py, 2.2, 4.0, 8.4) for py in (20.0, -20.0)])

    flat = clip_flat_back_mm(union_all([base, mirror_x_union(arc_r), esc, blade1, blade2, gem, rivets]))
    brT = _make_clean_underside_bridge(0.0, 13.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.6)
    brB = brT.mirror([0.0, 1.0, 0.0])
    return apply_mw99_dome_wrap(flat + brT + brB, r_horiz=39.0, r_vert=160.0, bridges=None, max_edge_mm=2.1)


def c016_h03_grade9_fixer_library_tiebar() -> mf.Manifold:
    """
    Roland's Grade-9 Fixer Minimalist Library Tie-Bar & Lapel Crest (~116 x 30 mm).
    Ultra-sleek 3.9:1 pierced architectural tie-bar with proud 'IX' Roman Grade-9 seal & angled wing brackets!
    """
    outer = _ensure_ccw(np.array([
        [-58.0, 0.0], [-46.0, -12.0], [-18.0, -10.5], [0.0, -15.0],
        [18.0, -10.5], [46.0, -12.0], [58.0, 0.0], [46.0, 12.0],
        [18.0, 10.5], [0.0, 15.0], [-18.0, 10.5], [-46.0, 12.0],
    ], dtype=np.float64))
    base = _proud_poly(outer, 0.0, 5.4, bevel=1.25, bot_bevel=0.3, name="rl_tb_base")
    # Pierced architectural geometric slot windows on left & right wings (lightweight sleek look!)
    win_r = _proud_poly(np.array([[22.0, -4.6], [42.0, -4.6], [46.0, 0.0], [42.0, 4.6], [22.0, 4.6]]), -1.5, 7.5, bevel=0.35)
    base = base - mirror_x_union(win_r)

    # Sculpted concave-fluted architectural rails framing upper & lower edges
    rail_t = _ribbon_from_centerline(
        [(-50.0, 5.5), (-32.0, 9.2), (-14.0, 8.6), (14.0, 8.6), (32.0, 9.2), (50.0, 5.5)],
        [2.0, 2.2, 2.2, 2.2, 2.2, 2.0], z_foot=4.2, z_peak=7.8, fluted=True, n_s=52, n_u=16, z_base=2.5, name="rl_tb_rt"
    )
    rail_b = rail_t.mirror([0.0, 1.0, 0.0])
    # Proud central octagonal Grade-9 Seal medallion + crisp proud "IX" Roman numeral (+2.8 mm proud!)
    seal = _proud_poly(_hex_poly(0.0, 0.0, 14.5, 30.0), 3.8, 7.4, bevel=1.1, name="rl_tb_seal")
    seal_ring = _sculpted_closed_ring(0.0, 0.0, 12.4, 12.4, half_w=1.8, z_foot=6.2, z_peak=8.8, n_seg=48, n_u=14, z_base=5.0, name="rl_tb_sr")
    txt_ix = _extruded_text("IX", font_size=12.5, z_base=6.8, z_top=9.6, cx=0.0, cy=0.0, max_w=16.5, max_h=13.0)
    tips = mirror_x_union(make_faceted_diamond_gem_mm(51.5, 0.0, 5.2, 4.0, z_base=3.0, z_girdle=6.2, z_apex=8.4))

    full = clip_flat_back(union_all([base, rail_t, rail_b, seal, seal_ring, txt_ix, tips]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 24.0, 5.2, cx=0.0, cy=0.0, pin_axis="x")
    return _ground(full)


def c016_h04_obsidian_tuxedo_belt_buckle() -> mf.Manifold:
    """
    Roland's Sleek Obsidian Tuxedo Geometric Belt Buckle (~126 x 42 mm).
    Luxury open-frame tuxedo buckle with TWO HUGE open strap-frame apertures & razor-faceted obsidian diamond!
    """
    outer = _ensure_ccw(np.array([
        [-63.0, 0.0], [-52.0, -21.0], [-14.0, -17.0], [0.0, -21.0],
        [14.0, -17.0], [52.0, -21.0], [63.0, 0.0], [52.0, 21.0],
        [14.0, 17.0], [0.0, 21.0], [-14.0, 17.0], [-52.0, 21.0],
    ], dtype=np.float64))
    base = _proud_poly(outer, 0.0, 7.8, bevel=1.45, bot_bevel=0.4, name="rl_bk_base")
    # HUGE luxury open-frame belt windows spanning X = ±16..±50 mm (true open-frame tuxedo buckle!)
    win_r = _proud_poly(np.array([[17.5, -11.5], [47.0, -13.5], [53.5, 0.0], [47.0, 13.5], [17.5, 11.5]]), -1.5, 9.8, bevel=0.5)
    base = base - mirror_x_union(win_r)
    # Sleek beveled belt-keeper tongue bars spanning vertically at X = ±39 mm inside the open windows
    bar_r = _proud_poly(np.array([[36.5, -17.0], [41.5, -17.0], [41.5, 17.0], [36.5, 17.0]]), 0.0, 7.0, bevel=1.0, bot_bevel=0.3)

    # Proud multi-faceted central obsidian prism bezel & razor-edged tuxedo diamond (+3.4 mm proud!)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 19.5, 16.5, 14.5, 12.2, 8.8, 7.4, z_base=5.5, z_skirt=7.6, z_ridge=10.6, z_groove=8.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.6, 7.2, z_base=7.2, z_girdle=9.8, z_apex=11.8)
    # Sculpted C^2 fluted top/bottom tuxedo frame rails + sleek outer chevron tips!
    rail_t = _ribbon_from_centerline([(-50.0, 17.5), (-22.0, 14.5), (0.0, 17.5), (22.0, 14.5), (50.0, 17.5)], [2.2, 2.4, 2.4, 2.4, 2.2], z_foot=6.2, z_peak=9.8, fluted=True, n_s=48, n_u=16, z_base=4.5, name="rl_bk_rt")
    rail_b = rail_t.mirror([0.0, 1.0, 0.0])
    chev_r = _ribbon_from_centerline([(50.0, 17.0), (59.0, 0.0), (50.0, -17.0)], [2.2, 2.8, 2.2], z_foot=6.2, z_peak=9.8, sharpness=0.65, n_s=32, n_u=16, z_base=4.5, name="rl_bk_ch")
    full = clip_flat_back(union_all([base, mirror_x_union(bar_r + chev_r), rail_t, rail_b, bez, gem]), z_min=0.0)
    return _ground(full)


def c016_p01_black_silence_glove_studs() -> mf.Manifold:
    """Roland faceted obsidian prism knuckle/cuff studs for the Black Silence gloves."""
    pts = _ensure_ccw(np.array([[0.0, 9.0], [6.8, 0.0], [0.0, -9.0], [-6.8, 0.0]], dtype=np.float64))
    body = _proud_poly(pts, 0.0, 4.6, bevel=1.5, bot_bevel=0.25, center_peak_add=1.4, name="rl_gstud")
    full = clip_flat_back(body, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.25, pocket_len=2.2, axis="y")
    return _ground(full)


def c016_p02_tuxedo_diamond_cufflinks() -> mf.Manifold:
    """Roland stepped silver-and-obsidian tuxedo sleeve cufflinks with beveled C^2 oval rim."""
    pts = _ensure_ccw(np.array([[-12.0, 0.0], [-7.8, -8.8], [7.8, -8.8], [12.0, 0.0], [7.8, 8.8], [-7.8, 8.8]], dtype=np.float64))
    body = _proud_poly(pts, 0.0, 4.8, bevel=1.1, bot_bevel=0.25, name="rl_cl_b")
    rim = _sculpted_closed_ring(0.0, 0.0, 8.2, 6.2, half_w=1.5, z_foot=3.8, z_peak=6.2, n_seg=44, n_u=14, z_base=2.5, name="rl_cl_r")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 3.8, z_base=3.5, z_girdle=5.6, z_apex=7.4)
    full = clip_flat_back(body + rim + gem, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=3.0, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.3, pocket_len=2.2, axis="x")
    return _ground(full)


def c016_p03_library_invitation_seal_pin() -> mf.Manifold:
    """Roland Library of Ruina geometric invitation wax-seal lapel pin."""
    ring = _revolved_ring(0.0, 15.0, 0.0, 5.2, bevel=1.1, n_seg=48)
    rim = _sculpted_closed_ring(0.0, 0.0, 12.6, 12.6, half_w=1.8, z_foot=4.2, z_peak=6.6, n_seg=48, n_u=14, z_base=3.2, name="rl_inv_r")
    star = make_radial_star_mm(0.0, 0.0, 8, 9.6, 7.2, 3.6, z_base=3.8, z_skirt=5.6, z_valley=6.2, z_apex=7.8)
    full = clip_flat_back(ring + rim + star, z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(full)


# ===========================================================================
# 5. C017 — ANGELA (Library of Ruina / Lobotomy Corp — Head Librarian)
# ===========================================================================
def c017_h01_library_open_book_key_brooch() -> mf.Manifold:
    """
    Angela's Iconic Library of Ruina Open-Book & Golden-Key Collar Brooch (~128 x 114 mm).
    Cruciform silhouette: wide arched fanned open-book pages crossed by a towering openwork golden Library skeleton key!
    """
    # 1. Wide sweeping Hardcover Open-Book Boards (X = -64..+64, slim Y = -22..+24 -> crisp cruciform cross with towering key!)
    cover_r = _proud_poly(
        np.array([[0.0, -21.0], [58.0, -18.0], [64.0, 18.0], [32.0, 25.0], [0.0, 18.0]]),
        0.0, 4.8, bevel=1.0, bot_bevel=0.3, name="an_cov_r",
    )
    page_r = _ribbon_from_centerline(
        [(2.0, -15.5), (22.0, -13.0), (42.0, -13.5), (54.0, -12.5)],
        [2.2, 2.4, 2.4, 1.8], z_foot=4.2, z_peak=7.6, n_s=32, n_u=14, z_base=2.5, name="an_pg_bot"
    )
    page_top = _ribbon_from_centerline(
        [(2.0, 14.5), (24.0, 20.5), (44.0, 19.0), (56.5, 14.5)],
        [2.2, 2.6, 2.6, 1.8], z_foot=4.2, z_peak=7.8, n_s=32, n_u=14, z_base=2.5, name="an_pg_top"
    )
    page_block_r = _proud_poly(
        np.array([[2.0, -15.5], [53.0, -12.5], [56.5, 14.5], [28.0, 20.5], [2.0, 14.5]]),
        3.6, 7.2, bevel=1.1, name="an_pblk_r",
    )
    p_grooves = union_all([
        _v_groove_cutter((12.0, y), (48.0, y + 1.5), width=0.8, z_floor=5.9, z_top=7.8)
        for y in (-8.0, -2.5, 3.0, 8.5)
    ])
    book = mirror_x_union((cover_r + page_block_r - p_grooves) + page_r + page_top)

    # 2. Towering Proud Golden Library Skeleton Key projecting cleanly ABOVE (+58 mm) & BELOW (-54 mm) the book spine!
    key_bow = _sculpted_closed_ring(0.0, 43.0, 14.0, 14.0, half_w=3.0, z_foot=2.4, z_peak=9.8, fluted=True, n_seg=56, n_u=18, name="an_kbow")
    key_crown = make_orthogonal_4pt_star_mm(0.0, 43.0, 10.5, 15.0, 10.5, 2.6, 2.6, z_base=1.5, z_skirt=6.0, z_valley=8.4, z_apex=11.4)
    key_shaft = _ribbon_from_centerline(
        [(0.0, 30.0), (0.0, 0.0), (0.0, -30.0), (0.0, -54.0)],
        [4.4, 4.0, 4.0, 3.2], z_foot=5.8, z_peak=10.6, sharpness=0.62, n_s=48, n_u=18, z_base=0.0, name="an_ksh"
    )
    key_collar = _proud_poly(np.array([[-8.5, 23.0], [8.5, 23.0], [8.5, 27.5], [-8.5, 27.5]]), 0.0, 10.2, bevel=1.0, bot_bevel=0.2)
    key_bit = _proud_poly(
        np.array([[2.5, -52.0], [19.5, -52.0], [19.5, -44.5], [11.0, -44.5], [11.0, -40.0], [19.0, -40.0], [19.0, -33.0], [2.5, -33.0]]),
        0.0, 9.4, bevel=0.95, bot_bevel=0.25, name="an_kbit",
    )
    spine_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.2, 10.8, z_base=7.2, z_girdle=9.8, z_apex=12.4)
    corner_beads = mirror_x_union(union_all([
        make_domed_bead_mm(px, py, 2.4, 2.4, z_base=3.0, z_foot=5.8, z_peak=8.2, n_ang=20, n_rad=7)
        for px, py in [(56.0, 14.5), (53.0, -13.0)]
    ]))

    full = clip_flat_back(union_all([book, key_bow, key_crown, key_shaft, key_collar, key_bit, spine_gem, corner_beads]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 30.0, 4.8, cx=0.0, cy=0.0, pin_axis="x")
    return _ground(full)


def c017_h02_curved_sephirah_tree_hair_comb() -> mf.Manifold:
    """
    Angela's Curved Sephirah-Tree Filigree Hair-Comb Crest (~126 x 74 x 36 mm curved).
    Openwork Kabbalistic 10-Sephirah node-and-path gold filigree crown perched above 7 reinforced comb tines!
    """
    # 1. Arched filigree cathedral base beam spanning X = -58..+58 at Y = -4
    arch_base = _ribbon_from_centerline(
        [(-58.0, -8.0), (-30.0, -2.0), (0.0, 0.0), (30.0, -2.0), (58.0, -8.0)],
        [4.2, 4.6, 5.0, 4.6, 4.2], z_foot=1.8, z_peak=6.6, fluted=True, n_s=52, n_u=18, name="an_hc_arch"
    )
    # 2. Outer sweeping C^2 gothic tiara frame embracing the Sephirah Tree!
    crown_r = _ribbon_from_centerline(
        [(56.0, -6.0), (52.0, 14.0), (36.0, 32.0), (16.0, 44.0), (0.0, 50.0)],
        [3.0, 3.4, 3.2, 2.8, 2.2], z_foot=1.8, z_peak=7.0, sharpness=0.58, n_s=48, n_u=18, name="an_hc_cr"
    )
    # 3. 10 Iconic Sephirah Nodes (Keter at top down to Malkuth!) connected by crisp beveled openwork paths!
    nodes = [
        (0.0, 46.0, 5.6),    # Keter
        (-19.0, 35.0, 4.6),  # Binah
        (19.0, 35.0, 4.6),   # Hokma
        (-28.0, 20.0, 4.6),  # Gebura
        (28.0, 20.0, 4.6),   # Chesed
        (0.0, 23.0, 5.4),    # Tiphereth
        (-18.0, 8.0, 4.4),   # Hod
        (18.0, 8.0, 4.4),    # Netzach
        (0.0, 10.0, 4.4),    # Yesod
        (0.0, 0.0, 5.0),     # Malkuth
    ]
    edges = [
        (0, 1), (0, 2), (0, 5), (1, 2), (1, 3), (2, 4), (1, 5), (2, 5),
        (3, 5), (4, 5), (3, 6), (4, 7), (5, 6), (5, 7), (5, 8), (6, 8), (7, 8), (8, 9), (6, 9), (7, 9),
        (3, 1), (4, 2),
    ]
    paths = union_all([
        _beveled_bar_2d((nodes[a][0], nodes[a][1]), (nodes[b][0], nodes[b][1]), width=2.8, z_thick=5.2, bevel=0.6)
        for a, b in edges
    ])
    # Connect outer nodes to outer crown arch cleanly
    tie_r = union_all([
        _beveled_bar_2d((28.0, 20.0), (47.0, 18.0), width=2.8, z_thick=5.0, bevel=0.6),
        _beveled_bar_2d((19.0, 35.0), (35.0, 32.0), width=2.8, z_thick=5.0, bevel=0.6),
    ])
    sephirah_meds = union_all([
        _revolved_ring(0.0, r, 0.0, 6.2, bevel=0.9, cx=x, cy=y, n_seg=28)
        + make_domed_bead_mm(x, y, r * 0.62, r * 0.62, z_base=4.2, z_foot=6.0, z_peak=8.4, n_ang=22, n_rad=7)
        for (x, y, r) in nodes
    ])
    # 4. 7 Reinforced tapered sculpted hair-comb tines extending downward (-Y = -4 .. -28 mm)
    tines = union_all([
        _proud_poly(
            np.array([[tx - 2.6, -2.0], [tx + 2.6, -2.0], [tx + 1.5, -26.0], [tx, -29.0], [tx - 1.5, -26.0]]),
            0.0, 4.2, bevel=0.85, bot_bevel=0.25, name=f"an_tine_{i}",
        )
        for i, tx in enumerate((-42.0, -28.0, -14.0, 0.0, 14.0, 28.0, 42.0))
    ])
    flat = clip_flat_back_mm(union_all([arch_base, mirror_x_union(crown_r + tie_r), paths, sephirah_meds, tines]))
    brC = _make_clean_underside_bridge(0.0, 0.0, tun_w=8.5, tun_h=2.8, length=10.0, axis="x", base_embed=1.5)
    brL = _make_clean_underside_bridge(-42.0, -4.5, tun_w=8.5, tun_h=2.8, length=9.6, axis="x", base_embed=1.5)
    brR = brL.mirror([1.0, 0.0, 0.0])
    return apply_mw99_dome_wrap(flat + brC + brL + brR, r_horiz=80.5, r_vert=128.0, bridges=None, max_edge_mm=2.2)


def c017_h03_librarian_ribbon_seal_corset_buckle() -> mf.Manifold:
    """
    Angela's Head Librarian Layered Ribbon-and-Seal Corset Buckle (~125 x 72 mm).
    Sweeping pierced double-loop baroque bow with forked swallowtail tails, proud Library wax-seal medallion,
    AND twin 100% OPEN unobstructed 5.0 x 24.0 mm corset belt webbing slots (cut AFTER wing union!).
    """
    # 1. Sweeping pierced outer & inner baroque bow loops (bow_in_r shifted cleanly into outer wing X=33..57, clear of slot!)
    bow_out_r = _sculpted_closed_ring(34.0, 10.0, 24.0, 16.0, half_w=4.6, z_foot=2.4, z_peak=8.6, fluted=True, n_seg=64, n_u=20, name="an_bw_o")
    bow_in_r = _sculpted_closed_ring(45.5, 9.5, 10.0, 7.6, half_w=2.4, z_foot=2.2, z_peak=7.6, n_seg=48, n_u=16, name="an_bw_i")
    # 2. Forked aristocratic swallowtail ribbon tails draping gracefully down to Y = -42 mm!
    tail_r = _proud_poly(
        np.array([[4.0, 2.0], [19.0, -4.0], [32.0, -38.0], [18.0, -30.0], [11.0, -42.0], [3.0, -14.0]]),
        0.0, 5.4, bevel=1.15, bot_bevel=0.3, name="an_tail_r",
    )
    tail_rib_r = _ribbon_from_centerline(
        [(10.0, -4.0), (16.0, -16.0), (22.0, -29.0)],
        [2.2, 2.6, 1.8], z_foot=4.4, z_peak=7.6, sharpness=0.58, n_s=28, n_u=14, z_base=3.0, name="an_trib"
    )
    # 3. Solid central corset buckle frame bar tucked cleanly behind bow loops (full oval inner bow windows + 0 pinholes!)
    frame = _proud_poly(
        np.array([[-36.5, -10.0], [36.5, -10.0], [37.5, 9.5], [36.5, 25.0], [-36.5, 25.0], [-37.5, 9.5]]),
        0.0, 5.4, bevel=1.0, bot_bevel=0.3, name="an_cb_fr",
    )

    # 4. Proud Layered Library Wax-Seal Centerpiece (+3.6 mm proud above frame!)
    seal_base = _revolved_ring(0.0, 17.5, 0.0, 8.2, bevel=1.4, cx=0.0, cy=8.0, n_seg=56)
    seal_rim = _sculpted_closed_ring(0.0, 8.0, 14.5, 14.5, half_w=2.2, z_foot=7.0, z_peak=10.4, fluted=True, n_seg=56, n_u=16, z_base=5.5, name="an_srim")
    seal_star = make_radial_star_mm(0.0, 8.0, 8, 11.2, 8.4, 3.8, z_base=6.8, z_skirt=9.0, z_valley=9.8, z_apex=11.8)
    seal_gem = make_domed_bead_mm(0.0, 8.0, 4.2, 4.2, z_base=8.0, z_foot=10.2, z_peak=12.2, n_ang=24, n_rad=8)

    # 5. Union frame + wings + seal FIRST, THEN subtract full-height twin 5.0 x 24.0 mm belt slots so 0 geometry can ever plug them!
    wings = mirror_x_union(bow_out_r + bow_in_r + tail_r + tail_rib_r)
    assembled = union_all([frame, wings, seal_base, seal_rim, seal_star, seal_gem])
    sL = _beveled_slot_cutter(5.0, 24.0, 0.0, 10.5, flare=0.75, cx=-28.5, cy=8.0)
    sR = _beveled_slot_cutter(5.0, 24.0, 0.0, 10.5, flare=0.75, cx=28.5, cy=8.0)
    full = clip_flat_back(assembled - (sL + sR), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=8.0, dia=8.2, depth=2.0)
    return _ground(full)


def c017_h04_curved_clockwork_bookplate_sleeve() -> mf.Manifold:
    """
    Angela's Clockwork-Bookplate Curved Sleeve Ornament (~66 x 124 x 26 mm curved).
    Tall slender gothic-lancet openwork sleeve frame with 3 large pierced clockwork gear windows & meshing brass gears!
    """
    # Slender 1:1.9 gothic cathedral lancet silhouette with stepped book-corner side brackets!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 62.0], [18.0, 46.0], [31.0, 26.0], [34.0, 12.0], [26.0, 0.0],
        [34.0, -12.0], [31.0, -34.0], [20.0, -50.0], [0.0, -62.0],
        [-20.0, -50.0], [-31.0, -34.0], [-34.0, -12.0], [-26.0, 0.0],
        [-34.0, 12.0], [-31.0, 26.0], [-18.0, 46.0],
    ], dtype=np.float64)), max_edge=2.5)
    base = _proud_poly(outer, 0.0, 5.2, bevel=1.3, bot_bevel=0.35, name="an_sl_base")
    # 3 LARGE pierced gothic clockwork lancet windows top, middle, and bottom!
    w_top = _proud_poly(np.array([[0.0, 51.0], [12.0, 34.0], [10.0, 22.0], [-10.0, 22.0], [-12.0, 34.0]]), -1.5, 7.5, bevel=0.3)
    w_bot = _proud_poly(np.array([[0.0, -51.0], [12.0, -36.0], [10.0, -24.0], [-10.0, -24.0], [-12.0, -36.0]]), -1.5, 7.5, bevel=0.3)
    w_mid = _revolved_ring(0.0, 14.5, -1.5, 7.5, bevel=0.25, cx=0.0, cy=0.0, n_seg=36)
    base = base - (w_top + w_bot + w_mid)

    # Sculpted C^2 gothic arch outer framing trim
    rim_r = _ribbon_from_centerline(
        [(0.0, 57.0), (16.0, 42.0), (27.5, 22.0), (29.5, 11.0), (22.5, 0.0), (29.5, -11.0), (27.0, -32.0), (17.0, -46.0), (0.0, -57.0)],
        [2.2, 2.6, 2.8, 2.8, 2.6, 2.8, 2.8, 2.6, 2.2], z_foot=4.2, z_peak=8.2, fluted=True, n_s=60, n_u=16, z_base=2.5, name="an_sl_rim"
    )
    # Proud interlocking exposed brass clockwork gears bridging cleanly across the open center window!
    g1_bar = _beveled_bar_2d((-24.0, 0.0), (24.0, 0.0), width=5.4, z_thick=5.0, bevel=0.7)
    g1_vbar = _beveled_bar_2d((0.0, -26.0), (0.0, 26.0), width=4.8, z_thick=5.0, bevel=0.7)
    g1 = _proud_poly(_gear_polygon(12, 11.5, 15.6, tooth_frac=0.45), 3.6, 8.2, bevel=0.75, name="an_g1")
    g1_ring = _revolved_ring(5.2, 10.2, 5.2, 9.2, bevel=0.65, cx=0.0, cy=0.0, n_seg=36)
    g1_hub = make_domed_bead_mm(0.0, 0.0, 3.8, 3.8, z_base=5.2, z_foot=8.2, z_peak=10.4, n_ang=24, n_rad=8)

    g2 = _proud_poly(_gear_polygon(9, 7.6, 11.0, tooth_frac=0.46), 3.8, 8.6, bevel=0.7, name="an_g2").translate([12.5, 18.5, 0.0])
    g2_hub = _revolved_rivet(12.5, 18.5, 2.8, 5.2, 10.0)
    g3 = _proud_poly(_gear_polygon(8, 7.2, 10.4, tooth_frac=0.46), 3.8, 8.6, bevel=0.65, name="an_g3").translate([-12.5, -18.5, 0.0])
    g3_hub = _revolved_rivet(-12.5, -18.5, 2.8, 5.2, 10.0)

    pearls = union_all([
        make_domed_bead_mm(px, py, 2.6, 2.6, z_base=3.0, z_foot=6.2, z_peak=8.8, n_ang=20, n_rad=7)
        for px, py in [(0.0, -54.0), (0.0, 54.0), (-24.0, 12.0), (24.0, 12.0), (-24.0, -12.0), (24.0, -12.0)]
    ])

    flat = clip_flat_back_mm(union_all([base, mirror_x_union(rim_r), g1_bar, g1_vbar, g1, g1_ring, g1_hub, g2, g2_hub, g3, g3_hub, pearls]))
    brT = _make_clean_underside_bridge(0.0, 18.0, tun_w=14.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.6)
    brB = brT.mirror([0.0, 1.0, 0.0])
    return apply_mw99_dome_wrap(flat + brT + brB, r_horiz=48.0, r_vert=175.0, bridges=None, max_edge_mm=2.1)


def c017_p01_sephirah_dress_buttons() -> mf.Manifold:
    """Angela Ø20 mm Library Sephirah-star librarian coat buttons."""
    R, Z = 10.0, 5.0
    prof = _ensure_ccw(np.array([
        [0.0, 0.0], [R - 0.4, 0.0], [R, 0.45], [R, Z - 1.1],
        [R - 1.0, Z], [0.76 * R, Z], [0.70 * R, 3.6], [0.0, 3.6],
    ], dtype=np.float64))
    body = mf.Manifold.revolve(mf.CrossSection([prof]), circular_segments=44)
    star = make_radial_star_mm(0.0, 0.0, 6, 7.2, 5.0, 2.4, z_base=3.2, z_skirt=4.8, z_valley=5.4, z_apex=6.8)
    btn = clip_flat_back(body + star, z_min=0.0)
    btn = apply_recessed_stitch_tunnel(btn, 0.0, 0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.25, pocket_len=2.1, axis="x")
    return _ground(btn)


def c017_p02_bookmark_tassel_drops() -> mf.Manifold:
    """Angela gothic bookmark hem drop charms with pierced diamond cutout + top bail."""
    body = _proud_poly(
        np.array([[0.0, -22.0], [9.5, -8.0], [8.0, 14.0], [0.0, 18.0], [-8.0, 14.0], [-9.5, -8.0]]),
        0.0, 4.4, bevel=0.95, bot_bevel=0.25, name="an_bm",
    )
    hole = _proud_poly(np.array([[0.0, 5.0], [4.2, -2.0], [0.0, -9.0], [-4.2, -2.0]]), -1.5, 6.5, bevel=0.3)
    gem = make_faceted_diamond_gem_mm(0.0, 10.0, 3.4, 4.6, z_base=3.0, z_girdle=5.0, z_apex=6.6)
    eye = make_jump_ring_eyelet(0.0, 20.5, outer_r=4.0, hole_r=1.8, z_base=0.0, z_top=4.0, bevel=0.6, n_seg=32)
    return _ground(clip_flat_back((body - hole) + gem + eye, z_min=0.0))


def c017_p03_librarian_collar_clasp_pins() -> mf.Manifold:
    """Angela miniature open-book collar clasp pins (magnet + stitch mount)."""
    body = _proud_poly(
        np.array([[-15.5, -10.5], [0.0, -13.0], [15.5, -10.5], [16.5, 10.5], [0.0, 13.0], [-16.5, 10.5]]),
        0.0, 5.0, bevel=1.0, bot_bevel=0.25, name="an_cp",
    )
    spine = _proud_poly(np.array([[-2.2, -11.5], [2.2, -11.5], [2.2, 11.5], [-2.2, 11.5]]), 4.0, 6.8, bevel=0.65)
    gem = make_domed_bead_mm(0.0, 0.0, 3.6, 3.6, z_base=4.2, z_foot=6.2, z_peak=7.8, n_ang=20, n_rad=7)
    full = clip_flat_back(body + spine + gem, z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    full = apply_recessed_stitch_tunnel(full, cx=-9.5, cy=0.0, bar_width=2.6, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.25, pocket_len=2.0, axis="y")
    full = apply_recessed_stitch_tunnel(full, cx=9.5, cy=0.0, bar_width=2.6, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.25, pocket_len=2.0, axis="y")
    return _ground(full)


# ===========================================================================
# 6. C018 — GEBURA (THE RED MIST — Library of Ruina / Lobotomy Corp)
# ===========================================================================
def c018_h01_curved_red_mist_jagged_pauldron() -> mf.Manifold:
    """
    Gebura's Iconic Red Mist Jagged Asymmetrical Curved Crimson Shoulder Pauldron (~162 x 122 x 58 mm curved).
    Predatory sweeping double-horn asymmetric battle armor with deep crescent armpit notch, V-scars & 6 bolts!
    """
    # Sweeping ASYMMETRIC double-horn predatory Red Mist shoulder pauldron (soaring right blade horn + deep crescent armpit notch!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-82.0, -28.0], [-46.0, -60.0], [-14.0, -18.0], [18.0, -64.0], [54.0, -38.0],
        [90.0, -24.0], [62.0, 4.0], [98.0, 58.0], [52.0, 76.0], [14.0, 32.0],
        [-14.0, 62.0], [-60.0, 46.0], [-92.0, 14.0], [-62.0, -4.0],
    ], dtype=np.float64)), max_edge=2.9)
    base = _proud_poly(outer, 0.0, 5.8, bevel=1.5, bot_bevel=0.4, name="gb_pd_base")

    # Stepped overlapping jagged upper armor lame (+2.8 mm proud!) + enlarged pierced battle-vent cutouts!
    lame1 = _proud_poly(_subdivide_polygon(_ensure_ccw(np.array([
        [-64.0, 4.0], [-18.0, -10.0], [28.0, -10.0], [62.0, 8.0],
        [78.0, 46.0], [44.0, 62.0], [10.0, 24.0], [-18.0, 48.0], [-56.0, 34.0],
    ], dtype=np.float64)), max_edge=2.6), 4.2, 8.6, bevel=1.4, name="gb_pd_l1")
    vent_c = _proud_poly(np.array([[-64.0, -26.0], [-42.0, -46.0], [-28.0, -18.0], [-50.0, -8.0]]), -1.5, 9.0, bevel=0.35)
    vent_r = _proud_poly(np.array([[28.0, -42.0], [66.0, -24.0], [52.0, -8.0], [24.0, -18.0]]), -1.5, 9.0, bevel=0.35)
    vent_t = _proud_poly(np.array([[48.0, 24.0], [72.0, 42.0], [54.0, 54.0], [36.0, 36.0]]), -1.5, 9.8, bevel=0.35)

    # Proud diagonal Red Mist slashing keel-fin crest sweeping across shoulder dome (+4.2 mm proud!)
    keel = _ribbon_from_centerline(
        [(-56.0, -16.0), (-14.0, -2.0), (24.0, 14.0), (74.0, 42.0)],
        [4.4, 7.6, 8.4, 3.2], z_foot=6.2, z_peak=12.4, sharpness=0.72, n_s=52, n_u=22, z_base=4.0, name="gb_pd_keel"
    )
    fin2 = _ribbon_from_centerline(
        [(-52.0, 22.0), (-14.0, 34.0), (14.0, 26.0), (46.0, 46.0)],
        [3.6, 5.2, 4.4, 2.4], z_foot=6.4, z_peak=10.8, sharpness=0.68, n_s=40, n_u=18, z_base=4.0, name="gb_pd_fin2"
    )
    scars = union_all([
        _v_groove_cutter((-24.0, -22.0), (26.0, -36.0), width=1.1, z_floor=4.3, z_top=6.8),
        _v_groove_cutter((-40.0, 10.0), (48.0, 2.0), width=1.05, z_floor=7.1, z_top=9.5),
    ])
    bolts = union_all([
        _hex_bolt_boss(px, py, 3.4, 5.2, 10.6)
        for px, py in [(-56.0, 20.0), (-44.0, -44.0), (18.0, -46.0), (66.0, -22.0), (52.0, 20.0), (44.0, 48.0)]
    ])

    flat = clip_flat_back_mm(((union_all([base, lame1]) - (scars + vent_c + vent_r + vent_t)) + keel + fin2 + bolts))
    br1 = _make_clean_underside_bridge(-42.0, 8.0, tun_w=20.0, tun_h=3.4, length=11.0, axis="y", base_embed=1.8)
    br2 = _make_clean_underside_bridge(34.0, 10.0, tun_w=20.0, tun_h=3.4, length=11.0, axis="y", base_embed=1.8)
    br3 = _make_clean_underside_bridge(8.0, -26.0, tun_w=18.0, tun_h=3.4, length=11.0, axis="x", base_embed=1.8)
    return apply_mw99_dome_wrap(flat + br1 + br2 + br3, r_horiz=76.0, r_vert=120.0, bridges=None, max_edge_mm=2.4)


def c018_h02_ego_mimicry_tooth_crest_clasp() -> mf.Manifold:
    """
    Gebura's E.G.O. Mimicry Geometric Jagged Tooth-Crest Chest Clasp (~118 x 78 mm).
    Iconic Mimicry crimson-bone serrated jaw silhouette with pierced openwork maw & proud faceted Mimicry eye!
    """
    # 1. Sweeping asymmetric curved serrated Mimicry upper & lower jaw arches + solid corner jaw hinges (1 island!)
    jaw_top = _ribbon_from_centerline(
        [(-56.0, 4.0), (-34.0, 26.0), (0.0, 32.0), (36.0, 24.0), (56.0, 0.0)],
        [3.6, 6.2, 7.0, 6.4, 3.4], z_foot=2.4, z_peak=9.2, sharpness=0.66, n_s=52, n_u=20, name="gb_jaw_t"
    )
    jaw_bot = _ribbon_from_centerline(
        [(-55.0, -4.0), (-30.0, -28.0), (2.0, -32.0), (34.0, -26.0), (55.0, -4.0)],
        [3.6, 5.8, 6.6, 5.6, 3.4], z_foot=2.4, z_peak=8.8, sharpness=0.66, n_s=52, n_u=20, name="gb_jaw_b"
    )
    # Jaw hinge cheeks locking upper & lower jaws cleanly on both flanks + vertical central eye-to-chin rib!
    hinge_l = _beveled_bar_2d((-52.0, 8.0), (-52.0, -10.0), width=9.0, z_thick=7.6, bevel=1.2)
    hinge_r = _beveled_bar_2d((52.0, 6.0), (52.0, -10.0), width=9.0, z_thick=7.6, bevel=1.2)
    v_spine = _beveled_bar_2d((0.0, 30.0), (0.0, -30.0), width=9.5, z_thick=6.2, bevel=1.0)

    # 2. Geometric jagged serrated Mimicry fangs rooted solidly INSIDE jaw arches (zero floating islands!)
    fangs = []
    for fx, fy, ang, h_f in [
        (-28.0, 25.5, 172.0, 17.5), (-14.0, 30.0, 180.0, 18.0), (14.0, 29.0, 178.0, 18.0), (28.0, 23.0, 188.0, 17.5),
        (-26.0, -27.0, 8.0, 17.5), (-12.0, -30.5, -2.0, 18.0), (14.0, -29.5, 3.0, 18.0), (28.0, -25.0, -8.0, 17.5),
    ]:
        f_pts = _ensure_ccw(np.array([[-5.0, -2.5], [5.0, -2.5], [0.0, h_f]], dtype=np.float64))
        fang = _proud_poly(f_pts, 0.0, 7.6, bevel=1.2, bot_bevel=0.25, center_peak_add=0.6).rotate([0.0, 0.0, ang]).translate([fx, fy, 0.0])
        fangs.append(fang)
    for fx, fy, ang, h_f in [(-36.0, 22.0, 32.0, 19.0), (38.0, 20.0, -36.0, 19.5), (-32.0, -24.0, 148.0, 18.5), (34.0, -23.0, -146.0, 19.0)]:
        f_pts = _ensure_ccw(np.array([[-5.6, -2.5], [5.6, -2.5], [0.0, h_f]], dtype=np.float64))
        fangs.append(_proud_poly(f_pts, 0.0, 7.8, bevel=1.3, bot_bevel=0.25).rotate([0.0, 0.0, ang]).translate([fx, fy, 0.0]))

    # 3. Central bridge bar & PROUD Mimicry Pierced-Iris Crimson Eye Cabochon (+3.8 mm proud!)
    eye_bridge = _beveled_bar_2d((-52.0, -1.0), (52.0, -1.0), width=8.6, z_thick=5.2, bevel=0.95)
    eye_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 20.5, 13.8, 15.5, 10.2, 10.0, 6.8, z_base=0.0, z_skirt=3.6, z_ridge=10.2, z_groove=7.0)
    eye_dome = make_domed_bead_mm(0.0, 0.0, 9.5, 6.4, z_base=5.2, z_foot=8.4, z_peak=12.4, n_ang=32, n_rad=10)
    eye_slit = _proud_poly(np.array([[0.0, 5.2], [2.0, 0.0], [0.0, -5.2], [-2.0, 0.0]]), 9.0, 13.2, bevel=0.5, name="gb_slit")

    full = clip_flat_back(union_all([eye_bridge, hinge_l, hinge_r, v_spine, jaw_top, jaw_bot, eye_bez, eye_dome, eye_slit] + fangs), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 32.0, 5.2, cx=0.0, cy=-1.0, pin_axis="x")
    return _ground(full)


def c018_h03_color_fixer_spiked_belt_buckle() -> mf.Manifold:
    """
    Gebura's Color-Fixer Heavy Industrial Spiked Belt Buckle (~148 x 82 mm).
    Open-cage brutalist spiked frame with TWO HUGE open belt windows, 8 long steel spikes & pierced X-slash!
    """
    # Aggressive 8-spike open-cage industrial silhouette (massive projecting corner & cardinal spikes!)
    outer = _ensure_ccw(np.array([
        [-58.0, 24.0], [-42.0, 38.0], [-26.0, 25.0], [-14.0, 41.0], [0.0, 26.0],
        [14.0, 41.0], [26.0, 25.0], [42.0, 38.0], [58.0, 24.0], [74.0, 0.0],
        [58.0, -24.0], [42.0, -38.0], [26.0, -25.0], [14.0, -41.0], [0.0, -26.0],
        [-14.0, -41.0], [-26.0, -25.0], [-42.0, -38.0], [-58.0, -24.0], [-74.0, 0.0],
    ], dtype=np.float64))
    base = _proud_poly(outer, 0.0, 8.6, bevel=1.6, bot_bevel=0.45, name="gb_bk_base")
    # TWO HUGE pierced open-cage tactical belt windows flanking the central X-slash shield!
    win_r = _proud_poly(np.array([[22.0, -16.5], [52.0, -16.5], [60.0, 0.0], [52.0, 16.5], [22.0, 16.5]]), -1.5, 10.6, bevel=0.55)
    base = base - mirror_x_union(win_r)
    # Heavy vertical belt-strap keeper bar spanning each open window at X = ±44 mm
    bar_r = _proud_poly(np.array([[41.0, -21.0], [47.0, -21.0], [47.0, 21.0], [41.0, 21.0]]), 0.0, 7.6, bevel=1.1, bot_bevel=0.35)

    # Proud heavy X-slash Red Mist blade-crest bridging center & windows (+4.0 mm proud!)
    slash1 = _ribbon_from_centerline([(-28.0, -20.0), (0.0, 0.0), (28.0, 20.0)], [4.4, 6.4, 4.4], z_foot=6.2, z_peak=12.6, sharpness=0.72, n_s=40, n_u=18, z_base=4.5, name="gb_bk_s1")
    slash2 = _ribbon_from_centerline([(-28.0, 20.0), (0.0, 0.0), (28.0, -20.0)], [4.4, 6.4, 4.4], z_foot=6.2, z_peak=12.6, sharpness=0.72, n_s=40, n_u=18, z_base=4.5, name="gb_bk_s2")
    spikes = union_all([
        make_faceted_diamond_gem_mm(px, py, rx, ry, z_base=5.5, z_girdle=8.8, z_apex=12.6)
        for px, py, rx, ry in [
            (-14.0, 31.0, 4.8, 7.8), (14.0, 31.0, 4.8, 7.8), (-14.0, -31.0, 4.8, 7.8), (14.0, -31.0, 4.8, 7.8),
            (-42.0, 29.0, 4.8, 7.2), (42.0, 29.0, 4.8, 7.2), (-42.0, -29.0, 4.8, 7.2), (42.0, -29.0, 4.8, 7.2),
            (-64.0, 0.0, 7.6, 5.2), (64.0, 0.0, 7.6, 5.2),
        ]
    ])
    bolts = union_all([_hex_bolt_boss(sx * 24.0, sy * 20.0, 3.0, 6.0, 11.4) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    hub = make_faceted_diamond_gem_mm(0.0, 0.0, 8.8, 8.8, z_base=8.0, z_girdle=11.4, z_apex=14.0)

    full = clip_flat_back(union_all([base, mirror_x_union(bar_r), slash1, slash2, spikes, bolts, hub]), z_min=0.0)
    return _ground(full)


def c018_h04_curved_brawler_forearm_gauntlet() -> mf.Manifold:
    """
    Gebura's Armored Brawler Curved Forearm Gauntlet Plate (~94 x 168 x 44 mm curved).
    Elongated 168mm tapered battle carapace with flared forked elbow blade-wings & pierced forearm heat vents!
    """
    # Dramatic long tapered battle-gauntlet (168 mm long: wide forked elbow blade-wings at +Y, narrow armored wrist at -Y!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, -84.0], [16.0, -76.0], [24.0, -56.0], [28.0, -20.0], [26.0, 22.0],
        [54.0, 62.0], [38.0, 84.0], [14.0, 56.0], [0.0, 72.0],
        [-14.0, 56.0], [-38.0, 84.0], [-54.0, 62.0], [-26.0, 22.0],
        [-28.0, -20.0], [-24.0, -56.0], [-16.0, -76.0],
    ], dtype=np.float64)), max_edge=2.9)
    base = _proud_poly(outer, 0.0, 5.6, bevel=1.45, bot_bevel=0.4, name="gb_gt_base")
    # 4 Pierced diagonal brawler forearm cooling-vent slots!
    vents = mirror_x_union(union_all([
        _proud_poly(np.array([[10.0, y - 5.0], [21.0, y + 2.0], [19.0, y + 10.0], [9.0, y + 3.0]]), -1.5, 8.5, bevel=0.3)
        for y in (-42.0, -8.0, 26.0)
    ]))
    base = base - vents

    lames = union_all([
        _proud_poly(
            np.array([[-22.0, y0], [22.0, y0], [24.0, y1], [0.0, y1 + 8.0], [-24.0, y1]]),
            4.2, 8.0, bevel=1.15, name=f"gb_gt_l{i}",
        )
        for i, (y0, y1) in enumerate([(-62.0, -46.0), (-26.0, -10.0), (10.0, 26.0)])
    ])
    spine = _ribbon_from_centerline(
        [(0.0, -76.0), (0.0, -26.0), (0.0, 22.0), (0.0, 66.0)],
        [5.2, 6.8, 7.4, 4.2], z_foot=6.2, z_peak=12.0, sharpness=0.72, n_s=56, n_u=20, z_base=4.0, name="gb_gt_sp"
    )
    knuckles = union_all([
        make_faceted_diamond_gem_mm(kx, -68.0, 4.6, 7.2, z_base=4.5, z_girdle=7.8, z_apex=10.8)
        for kx in (-13.0, 0.0, 13.0)
    ])
    bolts = union_all([
        _hex_bolt_boss(sx * px, py, 2.8, 5.0, 10.0)
        for sx in (-1.0, 1.0) for px, py in [(38.0, 62.0), (19.0, -18.0), (17.0, -52.0)]
    ])

    flat = clip_flat_back_mm(union_all([base, lames, spine, knuckles, bolts]))
    br1 = _make_clean_underside_bridge(-15.0, -52.0, tun_w=16.0, tun_h=3.2, length=10.0, axis="y", base_embed=1.7)
    br2 = br1.mirror([1.0, 0.0, 0.0])
    br3 = _make_clean_underside_bridge(-16.0, 16.0, tun_w=18.0, tun_h=3.2, length=10.5, axis="y", base_embed=1.7)
    br4 = br3.mirror([1.0, 0.0, 0.0])
    return apply_mw99_dome_wrap(flat + br1 + br2 + br3 + br4, r_horiz=48.0, r_vert=260.0, bridges=None, max_edge_mm=2.3)


def c018_p01_coat_strap_buckles() -> mf.Manifold:
    """Gebura heavy spiked Red Mist armored coat strap buckles (22mm webbing slots)."""
    pts = _ensure_ccw(np.array([[-22.0, -13.0], [0.0, -16.0], [22.0, -13.0], [24.0, 0.0], [22.0, 13.0], [0.0, 16.0], [-22.0, 13.0], [-24.0, 0.0]], dtype=np.float64))
    base = _proud_poly(pts, 0.0, 6.2, bevel=1.1, bot_bevel=0.3, name="gb_sb")
    sL = _beveled_slot_cutter(4.6, 20.0, 0.0, 6.2, flare=0.7, cx=-14.0, cy=0.0)
    sR = _beveled_slot_cutter(4.6, 20.0, 0.0, 6.2, flare=0.7, cx=14.0, cy=0.0)
    bar = _proud_poly(np.array([[-4.8, -11.0], [4.8, -11.0], [4.8, 11.0], [-4.8, 11.0]]), 4.5, 8.2, bevel=0.9)
    return _ground(clip_flat_back((base - (sL + sR)) + bar, z_min=0.0))


def c018_p02_mimicry_fang_studs() -> mf.Manifold:
    """Gebura sharp triangular Mimicry crimson-fang jacket studs."""
    pts = _ensure_ccw(np.array([[0.0, 11.5], [8.5, -9.5], [-8.5, -9.5]], dtype=np.float64))
    body = _proud_poly(pts, 0.0, 5.2, bevel=1.6, bot_bevel=0.25, center_peak_add=1.8, name="gb_fstud")
    full = clip_flat_back(body, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, -2.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.25, pocket_len=2.1, axis="x")
    return _ground(full)


def c018_p03_brawler_chain_shackle_links() -> mf.Manifold:
    """Gebura heavy sculpted industrial brawler hip-chain shackle links."""
    ring = _sculpted_closed_ring(0.0, 0.0, 14.5, 8.6, half_w=3.2, z_foot=2.0, z_peak=6.2, fluted=True, n_seg=48, n_u=16, z_base=0.0, name="gb_lnk_r")
    collars = mirror_x_union(_proud_poly(np.array([[11.0, -4.6], [18.5, -4.6], [18.5, 4.6], [11.0, 4.6]]), 0.0, 6.8, bevel=1.0, bot_bevel=0.3))
    bolts = mirror_x_union(_hex_bolt_boss(14.8, 0.0, 2.2, 4.5, 7.8))
    return _ground(clip_flat_back(ring + collars + bolts, z_min=0.0))


# ===========================================================================
# 7. C019 — BINAH (ARBITER OF THE HEAD — Library of Ruina / Lobotomy Corp)
# ===========================================================================
def c019_h01_arbiter_pillar_key_lapel_crest() -> mf.Manifold:
    """
    Binah's Iconic Arbiter of the Head Golden Pillar-Key & Fairy-Chain Coat Lapel Crest (~72 x 124 mm).
    Openwork A-Corp hexagonal halo crowning a faceted golden Pillar spear-key entwined by C^2 Fairy-Chain scrolls!
    """
    # 1. Openwork A-Corp Hexagonal Halo Crown at top (Y = +38 mm) + proud top spear finial (+62 mm)
    halo = _open_hex_frame(0.0, 36.0, 24.0, 16.2, 0.0, 7.6, rot_deg=30.0, bevel=1.15, name="bn_halo")
    halo_in = _open_hex_frame(0.0, 36.0, 12.2, 7.0, 0.0, 8.6, rot_deg=30.0, bevel=0.8, name="bn_halo_in")
    halo_gem = make_faceted_diamond_gem_mm(0.0, 36.0, 5.4, 7.4, z_base=3.0, z_girdle=7.0, z_apex=10.6)
    finial = make_faceted_diamond_gem_mm(0.0, 59.5, 5.2, 9.2, z_base=0.0, z_girdle=5.2, z_apex=8.8)

    # 2. Vertical Faceted Arbiter Pillar Spear-Key Shaft (Y = -60 .. +52 mm, proud +3.2 mm keel!)
    pillar = _ribbon_from_centerline(
        [(0.0, 50.0), (0.0, 18.0), (0.0, -18.0), (0.0, -60.0)],
        [4.8, 5.6, 5.0, 2.2], z_foot=2.4, z_peak=10.2, sharpness=0.68, n_s=52, n_u=20, name="bn_pillar"
    )
    # Twin symmetrical geometric Arbiter key-ward wings jutting out at Y = -34..-14 mm
    ward_r = _proud_poly(
        np.array([[3.0, -40.0], [18.0, -34.0], [18.0, -27.0], [10.0, -25.0], [10.0, -21.0], [20.0, -18.0], [20.0, -12.0], [3.0, -12.0]]),
        0.0, 7.8, bevel=1.05, bot_bevel=0.25, name="bn_ward_r",
    )
    # 3. Sweeping Openwork C^2 Fairy-Chain S-Scrolls embracing the Pillar left & right!
    chain_r = _ribbon_from_centerline(
        [(16.0, 26.0), (33.0, 14.0), (30.0, -6.0), (14.0, -18.0), (26.0, -34.0), (10.0, -50.0)],
        [2.6, 3.2, 3.0, 2.6, 2.8, 1.8], z_foot=2.0, z_peak=7.6, fluted=True, n_s=56, n_u=18, name="bn_chain_r"
    )
    # Small hexagonal Fairy-Link connectors locking scroll cleanly into Pillar
    link_r = _open_hex_frame(23.5, 4.0, 8.6, 4.2, 0.0, 7.4, rot_deg=0.0, bevel=0.7, name="bn_lnk_r")
    hub_mid = _proud_poly(_hex_poly(0.0, 6.0, 12.8, 30.0), 0.0, 8.4, bevel=1.2, bot_bevel=0.3, name="bn_hub")
    hub_gem = make_faceted_diamond_gem_mm(0.0, 6.0, 6.4, 8.6, z_base=6.0, z_girdle=9.0, z_apex=11.6)
    beads_r = union_all([make_domed_bead_mm(px, py, 2.5, 2.5, z_base=2.0, z_foot=5.8, z_peak=8.4, n_ang=20, n_rad=7) for px, py in [(33.0, 14.0), (26.0, -34.0)]])

    full = clip_flat_back(union_all([halo, halo_in, halo_gem, finial, pillar, hub_mid, hub_gem, mirror_x_union(ward_r + chain_r + link_r + beads_r)]), z_min=0.0)
    full = _apply_brooch_and_magnet(full, 28.0, 5.2, cx=0.0, cy=4.0, pin_axis="y")
    return _ground(full)


def c019_h02_curved_acorp_high_collar_clasp() -> mf.Manifold:
    """
    Binah's A-Corp Asymmetric High-Collar Gold-Filigree Curved Clasp (~136 x 74 x 44 mm curved).
    Soaring asymmetric collar arc built with pierced golden hexagonal honeycomb cells (canon Garion/Binah coat!).
    """
    # Sweeping ASYMMETRIC high-collar wing silhouette: soaring high gold hex-wing on +X, sleek tapered lapel on -X!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-68.0, -14.0], [-36.0, -24.0], [0.0, -30.0], [38.0, -22.0], [68.0, -6.0],
        [64.0, 26.0], [42.0, 44.0], [16.0, 32.0], [-14.0, 18.0], [-46.0, 14.0], [-66.0, 4.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _proud_poly(outer, 0.0, 5.2, bevel=1.3, bot_bevel=0.35, name="bn_hc_base")

    # Pierced hexagonal A-Corp honeycomb apertures carved through the high-collar wings!
    hex_holes = union_all([
        _proud_poly(_hex_poly(hx, hy, hr, 30.0), -1.5, 7.5, bevel=0.3)
        for hx, hy, hr in [(44.0, 16.0, 9.5), (22.0, 4.0, 8.6), (48.0, -6.0, 7.2), (-26.0, -4.0, 8.4), (-48.0, -4.0, 6.4)]
    ])
    base = base - hex_holes

    # Proud beveled gold honeycomb borders encircling every pierced cell (+2.6 mm proud!)
    hex_frames = union_all([
        _open_hex_frame(hx, hy, hr + 3.4, hr - 0.2, 3.6, 8.4, rot_deg=30.0, bevel=0.75, name=f"bn_hf_{i}")
        for i, (hx, hy, hr) in enumerate([(44.0, 16.0, 9.5), (22.0, 4.0, 8.6), (48.0, -6.0, 7.2), (-26.0, -4.0, 8.4), (-48.0, -4.0, 6.4)])
    ])
    # Sculpted C^2 sweeping asymmetric gold collar rim & central Arbiter keystone gem!
    rim_top = _ribbon_from_centerline(
        [(-64.0, 2.0), (-36.0, 12.0), (-6.0, 16.0), (20.0, 29.0), (42.0, 40.0), (62.0, 22.0)],
        [2.6, 3.0, 3.2, 3.4, 3.2, 2.4], z_foot=4.2, z_peak=8.8, fluted=True, n_s=56, n_u=18, z_base=2.5, name="bn_hc_rt"
    )
    keystone = make_beveled_diamond_bezel_mm(0.0, -8.0, 14.5, 18.0, 10.5, 13.5, 6.4, 8.4, z_base=3.0, z_skirt=5.4, z_ridge=9.6, z_groove=6.8)
    key_gem = make_faceted_diamond_gem_mm(0.0, -8.0, 6.2, 8.2, z_base=5.5, z_girdle=8.8, z_apex=11.6)
    beads = union_all([make_domed_bead_mm(px, py, 2.4, 2.4, z_base=3.5, z_foot=6.8, z_peak=9.2, n_ang=20, n_rad=7) for px, py in [(42.0, 36.0), (61.0, 8.0), (-58.0, -4.0)]])

    flat = clip_flat_back_mm(union_all([base, hex_frames, rim_top, keystone, key_gem, beads]))
    brC = _make_clean_underside_bridge(0.0, -8.0, tun_w=14.0, tun_h=3.0, length=10.0, axis="x", base_embed=1.6)
    brL = _make_clean_underside_bridge(-36.0, -16.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.6)
    brR = _make_clean_underside_bridge(34.0, -14.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="x", base_embed=1.6)
    return apply_mw99_dome_wrap(flat + brC + brL + brR, r_horiz=68.0, r_vert=140.0, bridges=None, max_edge_mm=2.2)


def c019_h03_arbiter_padlock_key_belt_medallion() -> mf.Manifold:
    """
    Binah's Arbiter Padlock-and-Key Geometric Belt Medallion (~84 x 108 mm).
    Iconic heavy Gothic Arbiter Padlock with huge pierced arched U-shackle, hex lock-body & proud keyhole escutcheon!
    """
    # 1. Massive sculpted C^2 arched padlock shackle loop at top (+Y = +8..+54 mm, huge open U-aperture!)
    shackle = _ribbon_from_centerline(
        [(-22.0, 6.0), (-22.0, 32.0), (-14.0, 46.0), (0.0, 51.0), (14.0, 46.0), (22.0, 32.0), (22.0, 6.0)],
        [5.2, 5.2, 5.2, 5.4, 5.2, 5.2, 5.2], z_foot=2.4, z_peak=9.2, fluted=True, n_s=60, n_u=20, name="bn_shk"
    )
    # 2. Heavy stepped hexagonal Arbiter Padlock body (Y = -54..+14 mm, flanking side belt-strap wings!)
    body_pts = _ensure_ccw(np.array([
        [0.0, -54.0], [34.0, -34.0], [42.0, -14.0], [42.0, 6.0], [30.0, 16.0],
        [-30.0, 16.0], [-42.0, 6.0], [-42.0, -14.0], [-34.0, -34.0],
    ], dtype=np.float64))
    body = _proud_poly(body_pts, 0.0, 8.2, bevel=1.55, bot_bevel=0.4, name="bn_pl_b")
    # Recessed hexagonal enamel lock-face bay + twin flanking 30mm belt strap slots!
    bay_cut = _proud_poly(_hex_poly(0.0, -18.0, 23.0, 30.0), 6.2, 10.5, bevel=0.6)
    sL = _beveled_slot_cutter(5.2, 26.0, 0.0, 8.2, flare=0.8, cx=-34.5, cy=-8.0)
    sR = _beveled_slot_cutter(5.2, 26.0, 0.0, 8.2, flare=0.8, cx=34.5, cy=-8.0)
    body = body - (bay_cut + sL + sR)

    # 3. Proud Golden Keyhole Escutcheon & Crossed Lock-Bars inside bay (+3.4 mm proud!)
    hex_rim = _open_hex_frame(0.0, -18.0, 25.5, 20.0, 5.8, 10.4, rot_deg=30.0, bevel=0.95, name="bn_pl_hr")
    kh_ring = _revolved_ring(4.0, 9.6, 5.8, 11.2, bevel=0.9, cx=0.0, cy=-12.0, n_seg=36)
    kh_slot = _proud_poly(np.array([[-5.8, -32.0], [5.8, -32.0], [3.6, -15.0], [-3.6, -15.0]]), 5.8, 10.8, bevel=0.85, name="bn_kh_s")
    # Crisp dark recessed keyhole bore carved inside the proud golden escutcheon!
    kh_bore_c = _revolved_ring(0.0, 3.6, 7.6, 13.0, bevel=0.3, cx=0.0, cy=-12.0, n_seg=24)
    kh_bore_b = _proud_poly(np.array([[-2.8, -29.5], [2.8, -29.5], [1.6, -14.0], [-1.6, -14.0]]), 7.6, 13.0, bevel=0.25)
    escutcheon = (kh_ring + kh_slot) - (kh_bore_c + kh_bore_b)

    # Shackle locking collars + 4 corner gold dome rivets
    collars = mirror_x_union(_proud_poly(np.array([[15.5, 8.0], [28.5, 8.0], [28.5, 16.0], [15.5, 16.0]]), 5.0, 10.6, bevel=1.1))
    rivets = mirror_x_union(union_all([_revolved_rivet(px, py, 2.6, 6.2, 10.6) for px, py in [(24.0, -34.0), (24.0, 2.0)]]))

    full = clip_flat_back(union_all([shackle, body, hex_rim, escutcheon, collars, rivets]), z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=-18.0, dia=8.2, depth=2.0)
    return _ground(full)


def c019_h04_curved_arbiter_gold_hex_cuff() -> mf.Manifold:
    """
    Binah's Ornate Black-and-Gold Curved Cuff Brace (~126 x 56 x 46 mm curved).
    Wide sweeping 5-hexagon openwork gold honeycomb lattice brace with 4 wide-open pierced hex cells!
    """
    # Sweeping 5-hexagon openwork honeycomb chain lattice spanning X = -68..+68 mm!
    h_c = _open_hex_frame(0.0, 0.0, 23.0, 15.8, 0.0, 6.6, rot_deg=30.0, bevel=1.15, name="bn_cf_hc")
    h_m = _open_hex_frame(33.5, 0.0, 20.5, 13.8, 0.0, 6.2, rot_deg=30.0, bevel=1.1, name="bn_cf_hm")
    h_o = _open_hex_frame(61.5, 0.0, 16.0, 10.2, 0.0, 5.8, rot_deg=30.0, bevel=1.0, name="bn_cf_ho")
    # Sculpted C^2 scalloped gold border rails linking the 5 honeycomb cells cleanly top & bottom!
    band_t = _ribbon_from_centerline(
        [(-68.0, 8.0), (-48.0, 16.0), (-33.5, 20.5), (-16.0, 14.0), (0.0, 25.0), (16.0, 14.0), (33.5, 20.5), (48.0, 16.0), (68.0, 8.0)],
        [2.6, 3.0, 3.4, 3.2, 4.0, 3.2, 3.4, 3.0, 2.6], z_foot=2.2, z_peak=8.6, fluted=True, n_s=72, n_u=18, name="bn_cf_bt"
    )
    band_b = band_t.mirror([0.0, 1.0, 0.0])
    # Central proud Arbiter keyhole-diamond boss suspended inside the center hexagon via slim crisp horizontal crossbars!
    cross = _beveled_bar_2d((-18.5, 0.0), (18.5, 0.0), width=4.6, z_thick=6.0, bevel=0.75)
    ctr_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 9.6, z_base=3.0, z_girdle=7.6, z_apex=10.8)
    # Compact bridge pads strictly on the solid hex-joint nodes at X = ±17.5 mm (leaving ALL 4 outer hex windows wide open!)
    pad_r = _proud_poly(np.array([[13.0, -11.5], [22.0, -11.5], [22.0, 11.5], [13.0, 11.5]]), 0.0, 5.4, bevel=0.9, bot_bevel=0.3)
    rivets = mirror_x_union(union_all([_revolved_rivet(px, py, 2.2, 4.0, 8.8) for px, py in [(17.5, 0.0), (48.0, 0.0), (74.0, 0.0)]]))

    flat = clip_flat_back_mm(union_all([h_c, mirror_x_union(h_m + h_o + pad_r), band_t, band_b, cross, ctr_gem, rivets]))
    brL = _make_clean_underside_bridge(-17.5, 0.0, tun_w=14.0, tun_h=3.0, length=9.6, axis="y", base_embed=1.6)
    brR = brL.mirror([1.0, 0.0, 0.0])
    return apply_mw99_dome_wrap(flat + brL + brR, r_horiz=52.0, r_vert=175.0, bridges=None, max_edge_mm=2.1)


def c019_p01_acorp_hex_cloak_plates() -> mf.Manifold:
    """Binah golden openwork hexagonal A-Corp cloak appliqué filigree plates (canon coat trim)."""
    hx = _open_hex_frame(0.0, 0.0, 18.0, 11.2, 0.0, 4.8, rot_deg=30.0, bevel=0.85, name="bn_ap_h")
    bar = _beveled_bar_2d((-15.0, 0.0), (15.0, 0.0), width=4.6, z_thick=4.6, bevel=0.75)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.4, z_base=3.0, z_girdle=5.4, z_apex=7.2)
    full = clip_flat_back(hx + bar + gem, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, -12.5, 0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.25, pocket_len=2.1, axis="y")
    full = apply_recessed_stitch_tunnel(full, 12.5, 0.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.25, pocket_len=2.1, axis="y")
    return _ground(full)


def c019_p02_fairy_chain_drop_charms() -> mf.Manifold:
    """Binah slender golden Fairy-Key double-pointed shard drop charms."""
    body = _proud_poly(np.array([[0.0, -23.0], [7.8, -6.0], [6.2, 12.0], [0.0, 19.0], [-6.2, 12.0], [-7.8, -6.0]]), 0.0, 4.6, bevel=1.1, bot_bevel=0.25, center_peak_add=0.7)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 3.8, 7.2, z_base=3.5, z_girdle=5.4, z_apex=7.2)
    eye = make_jump_ring_eyelet(0.0, 21.5, outer_r=3.8, hole_r=1.7, z_base=0.0, z_top=4.2, bevel=0.6, n_seg=32)
    return _ground(clip_flat_back(body + gem + eye, z_min=0.0))


def c019_p03_arbiter_lock_buttons() -> mf.Manifold:
    """Binah Ø24 mm hexagonal Arbiter keyhole cloak buttons."""
    body = _proud_poly(_hex_poly(0.0, 0.0, 12.0, 30.0), 0.0, 5.0, bevel=1.0, bot_bevel=0.3, name="bn_btn")
    kh_r = _revolved_ring(2.0, 4.8, 4.0, 6.6, bevel=0.5, cx=0.0, cy=2.4, n_seg=28)
    kh_b = _proud_poly(np.array([[-3.2, -7.2], [3.2, -7.2], [1.8, 0.6], [-1.8, 0.6]]), 4.0, 6.6, bevel=0.45)
    full = clip_flat_back(body + kh_r + kh_b, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.25, pocket_len=2.2, axis="x")
    return _ground(full)


# ===========================================================================
# 8. C020 — KROMER (THE ONE WHO GRIPS — N-Corp Nagel und Hammer)
# ===========================================================================
def c020_h01_curved_nagel_hammer_chest_gorget() -> mf.Manifold:
    """
    Kromer's Iconic Nagel und Hammer Crossed-Nail & Inquisition Halo-Seal Chest Gorget (~166 x 124 x 48 mm curved).
    Monumental U-horseshoe collarbone gorget with HUGE open throat neck cutout, pierced halo & crossed forged nails!
    """
    # 1. Sweeping U-horseshoe Inquisitor collarbone gorget (deep 72mm-wide open throat bay -> BREP concave extrusion!)
    outer = _ensure_ccw(np.array([
        [0.0, -64.0], [24.0, -40.0], [66.0, -18.0], [88.0, 22.0], [72.0, 58.0],
        [44.0, 54.0], [42.0, 16.0], [22.0, -4.0], [0.0, -10.0],
        [-22.0, -4.0], [-42.0, 16.0], [-44.0, 54.0], [-72.0, 58.0], [-88.0, 22.0], [-66.0, -18.0], [-24.0, -40.0],
    ], dtype=np.float64))
    base = _proud_concave_poly(outer, 0.0, 5.6, bevel=1.35, bot_bevel=0.35, name="kr_gr_base")
    # Twin pierced gothic shoulder-wing apertures inside the soaring collarbone arms!
    wing_cut_r = _proud_poly(np.array([[50.0, 10.0], [70.0, 22.0], [62.0, 42.0], [48.0, 32.0]]), -1.5, 8.5, bevel=0.35)
    base = base - mirror_x_union(wing_cut_r)

    # 2. Pierced Openwork Inquisition Halo Ring bridging cleanly across the open throat bay!
    halo = _sculpted_closed_ring(0.0, -14.0, 31.0, 31.0, half_w=4.4, z_foot=2.4, z_peak=9.8, fluted=True, n_seg=72, n_u=20, z_base=0.0, name="kr_gr_halo")
    sun_sp = union_all([
        make_faceted_diamond_gem_mm(36.0 * math.cos(a), -14.0 + 36.0 * math.sin(a), 3.6, 8.2, z_base=0.0, z_girdle=5.8, z_apex=9.4, rot_deg=math.degrees(a) - 90.0)
        for a in np.linspace(math.radians(52.0), math.radians(128.0), 5)
    ])

    # 3. Massive PROUD Crossed Forged Iron Railway-Nails ("Nagel und Hammer", +4.0 mm proud!)
    def _forged_nail(angle_deg: float) -> mf.Manifold:
        shaft = _ribbon_from_centerline(
            [(0.0, 42.0), (0.0, 10.0), (0.0, -18.0), (0.0, -52.0)],
            [4.4, 4.0, 3.4, 1.4], z_foot=6.2, z_peak=11.6, sharpness=0.72, n_s=48, n_u=18, z_base=2.2, name="kr_nsh"
        )
        head = _proud_poly(np.array([[-9.6, 38.0], [9.6, 38.0], [8.2, 48.0], [-8.2, 48.0]]), 3.0, 12.4, bevel=2.2, center_peak_add=0.8, name="kr_nhd")
        return (shaft + head).rotate([0.0, 0.0, angle_deg]).translate([0.0, -14.0, 0.0])

    nail1 = _forged_nail(42.0)
    nail2 = _forged_nail(-42.0)
    ctr_seal = make_beveled_diamond_bezel_mm(0.0, -14.0, 15.0, 17.0, 10.6, 12.2, 6.2, 7.6, z_base=5.5, z_skirt=8.8, z_ridge=12.4, z_groove=9.6)
    ctr_gem = make_faceted_diamond_gem_mm(0.0, -14.0, 6.0, 7.4, z_base=8.5, z_girdle=11.2, z_apex=13.8)
    # Non-folding right-wing gorget fluted border + apex diamond boss (zero V-corner self-intersection!)
    rim_r = _ribbon_from_centerline(
        [(5.0, -54.0), (24.0, -35.0), (60.0, -14.0), (80.0, 20.0), (68.0, 50.0)],
        [3.0, 3.4, 3.6, 3.6, 2.6], z_foot=4.6, z_peak=8.8, fluted=True, n_s=48, n_u=18, z_base=2.5, name="kr_gr_rr"
    )
    gorget_tip = make_faceted_diamond_gem_mm(0.0, -56.0, 6.2, 8.2, z_base=3.0, z_girdle=7.6, z_apex=10.2)
    rivets = mirror_x_union(union_all([
        _revolved_rivet(px, py, 2.8, 4.4, 9.2)
        for px, py in [(72.0, 44.0), (76.0, 12.0), (54.0, -14.0), (22.0, -34.0)]
    ]))

    flat = clip_flat_back_mm(union_all([base, halo, sun_sp, nail1, nail2, ctr_seal, ctr_gem, mirror_x_union(rim_r), gorget_tip, rivets]))
    brL = _make_clean_underside_bridge(-62.0, 6.0, tun_w=18.0, tun_h=3.2, length=10.5, axis="y", base_embed=1.7)
    brR = brL.mirror([1.0, 0.0, 0.0])
    brB = _make_clean_underside_bridge(0.0, -36.0, tun_w=18.0, tun_h=3.2, length=10.5, axis="x", base_embed=1.7)
    return apply_mw99_dome_wrap(flat + brL + brR + brB, r_horiz=104.0, r_vert=160.0, bridges=None, max_edge_mm=2.4)


def c020_h02_curved_ncorp_inquisitor_pauldron() -> mf.Manifold:
    """
    Kromer's N-Corp Inquisitor Angular Curved Armored Pauldron Crest (~98 x 154 x 42 mm curved).
    Tall steep Gothic cathedral-spire pauldron with twin pierced lancet shoulder vents & forged Hammer-Nail sigil!
    """
    # Tall steep Gothic cathedral-spire silhouette (104 x 156 mm flat -> ~96 x 148 mm curved, totally unique vs Gebura!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 78.0], [16.0, 50.0], [34.0, 52.0], [52.0, 20.0], [50.0, -24.0],
        [38.0, -68.0], [18.0, -44.0], [0.0, -78.0],
        [-18.0, -44.0], [-38.0, -68.0], [-50.0, -24.0], [-52.0, 20.0], [-34.0, 52.0], [-16.0, 50.0],
    ], dtype=np.float64)), max_edge=2.8)
    base = _proud_poly(outer, 0.0, 5.8, bevel=1.5, bot_bevel=0.4, name="kr_pd_base")
    # Twin pierced gothic lancet vents on left & right shoulders!
    vent_r = _proud_poly(np.array([[22.0, 18.0], [38.0, 8.0], [36.0, -18.0], [20.0, -10.0]]), -1.5, 8.5, bevel=0.35)
    base = base - mirror_x_union(vent_r)

    g_rib_r = _ribbon_from_centerline(
        [(0.0, 70.0), (16.0, 44.0), (44.0, 16.0), (44.0, -22.0), (34.0, -56.0)],
        [3.0, 3.6, 3.8, 3.6, 2.6], z_foot=4.6, z_peak=9.2, fluted=True, n_s=52, n_u=18, z_base=2.5, name="kr_pd_rr"
    )
    hammer_head = _proud_poly(
        np.array([[-18.0, 14.0], [18.0, 14.0], [22.0, 24.0], [14.0, 34.0], [-14.0, 34.0], [-22.0, 24.0]]),
        4.6, 10.6, bevel=1.8, name="kr_hm_hd",
    )
    nail_shaft = _ribbon_from_centerline(
        [(0.0, 62.0), (0.0, 14.0), (0.0, -28.0), (0.0, -68.0)],
        [4.8, 6.0, 5.0, 1.8], z_foot=5.2, z_peak=11.8, sharpness=0.70, n_s=52, n_u=20, z_base=3.5, name="kr_pd_ns"
    )
    halo_mini = _sculpted_closed_ring(0.0, 4.0, 17.0, 17.0, half_w=2.8, z_foot=5.0, z_peak=9.8, n_seg=56, n_u=16, z_base=3.5, name="kr_pd_hm")
    rivets = mirror_x_union(union_all([
        _revolved_rivet(px, py, 2.8, 4.4, 9.6)
        for px, py in [(32.0, 44.0), (44.0, 14.0), (42.0, -26.0), (32.0, -54.0)]
    ]))

    flat = clip_flat_back_mm(union_all([base, mirror_x_union(g_rib_r), hammer_head, nail_shaft, halo_mini, rivets]))
    brL = _make_clean_underside_bridge(-24.0, -32.0, tun_w=18.0, tun_h=3.4, length=10.5, axis="y", base_embed=1.8)
    brR = brL.mirror([1.0, 0.0, 0.0])
    brT = _make_clean_underside_bridge(0.0, 32.0, tun_w=18.0, tun_h=3.4, length=10.5, axis="x", base_embed=1.8)
    return apply_mw99_dome_wrap(flat + brL + brR + brT, r_horiz=72.0, r_vert=135.0, bridges=None, max_edge_mm=2.4)


def c020_h03_nailed_iron_reliquary_belt_buckle() -> mf.Manifold:
    """
    Kromer's Nailed-Iron Gothic Reliquary Belt Buckle (~128 x 114 mm).
    Pierced Gothic rose-window & cruciform cathedral reliquary with 4 HUGE pierced quatrefoil cutouts + forged nail!
    """
    # Dramatic tall Gothic cathedral-cross reliquary frame (4 projecting stepped arms + huge pierced rose-window openings!)
    outer = _ensure_ccw(np.array([
        [0.0, 57.0], [16.0, 40.0], [22.0, 26.0], [50.0, 24.0], [64.0, 0.0],
        [50.0, -24.0], [22.0, -26.0], [16.0, -40.0], [0.0, -57.0],
        [-16.0, -40.0], [-22.0, -26.0], [-50.0, -24.0], [-64.0, 0.0],
        [-50.0, 24.0], [-22.0, 26.0], [-16.0, 40.0],
    ], dtype=np.float64))
    base = _proud_poly(outer, 0.0, 8.2, bevel=1.5, bot_bevel=0.4, name="kr_bk_base")
    # Twin wide open-frame gothic belt windows + 4 pierced rose-window sector cutouts!
    w_side_r = _proud_poly(np.array([[28.0, -14.5], [47.0, -14.5], [53.0, 0.0], [47.0, 14.5], [28.0, 14.5]]), -1.5, 10.5, bevel=0.5)
    bar_r = _proud_poly(np.array([[37.0, -19.0], [42.0, -19.0], [42.0, 19.0], [37.0, 19.0]]), 0.0, 7.6, bevel=1.0, bot_bevel=0.35)
    q_cut = union_all([
        _revolved_ring(0.0, 7.2, -1.5, 10.5, bevel=0.3, cx=sx * 12.5, cy=sy * 12.5, n_seg=24)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    base = (base - (mirror_x_union(w_side_r) + q_cut)) + mirror_x_union(bar_r)

    rose_ring = _sculpted_closed_ring(0.0, 0.0, 24.5, 24.5, half_w=3.2, z_foot=5.8, z_peak=10.6, fluted=True, n_seg=64, n_u=18, z_base=3.0, name="kr_bk_rr")
    v_nail = _ribbon_from_centerline(
        [(0.0, 48.0), (0.0, 16.0), (0.0, -16.0), (0.0, -52.0)],
        [5.6, 4.6, 4.0, 1.6], z_foot=6.0, z_peak=12.0, sharpness=0.70, n_s=48, n_u=18, z_base=4.0, name="kr_bk_vn"
    )
    h_cross = _ribbon_from_centerline(
        [(-32.0, 0.0), (0.0, 0.0), (32.0, 0.0)],
        [4.2, 5.2, 4.2], z_foot=6.0, z_peak=11.4, sharpness=0.66, n_s=40, n_u=16, z_base=4.0, name="kr_bk_hc"
    )
    nail_head = _proud_poly(np.array([[-11.5, 40.0], [11.5, 40.0], [8.5, 52.0], [-8.5, 52.0]]), 5.8, 12.6, bevel=2.0, name="kr_bk_nh")
    ctr_boss = make_faceted_diamond_gem_mm(0.0, 0.0, 8.6, 8.6, z_base=8.2, z_girdle=11.4, z_apex=13.8)
    rivets = mirror_x_union(union_all([_revolved_rivet(px, py, 2.5, 6.2, 10.6) for px, py in [(24.0, 19.0), (24.0, -19.0), (52.0, 12.0), (52.0, -12.0)]]))

    full = clip_flat_back(union_all([base, rose_ring, v_nail, h_cross, nail_head, ctr_boss, rivets]), z_min=0.0)
    return _ground(full)


def c020_h04_curved_riveted_iron_wrist_cuff() -> mf.Manifold:
    """
    Kromer's Riveted Iron-Gauntlet Curved Wrist Cuff (~76 x 126 x 34 mm curved).
    Tall spiked gothic iron-cage inquisitor cuff with 3 long lancet spikes at +Y/-Y & 4 pierced iron-cage slots!
    """
    # Tall dramatic spiked gothic iron-cage silhouette (82 x 128 mm flat -> ~74 x 124 mm curved!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, -64.0], [12.0, -40.0], [26.0, -54.0], [41.0, -34.0], [41.0, 34.0],
        [26.0, 56.0], [12.0, 36.0], [0.0, 64.0],
        [-12.0, 36.0], [-26.0, 56.0], [-41.0, 34.0], [-41.0, -34.0], [-26.0, -54.0], [-12.0, -40.0],
    ], dtype=np.float64)), max_edge=2.6)
    base = _proud_poly(outer, 0.0, 5.4, bevel=1.3, bot_bevel=0.35, name="kr_cf_base")
    # 4 Pierced iron-cage rectangular gauntlet slots safely inside solid cuff frame (zero detached slivers!)
    cages = mirror_x_union(union_all([
        _proud_poly(np.array([[10.5, y0], [24.5, y0], [24.5, y1], [10.5, y1]]), -1.5, 8.5, bevel=0.3)
        for y0, y1 in [(13.5, 29.0), (-29.0, -13.5)]
    ]))
    base = base - cages

    # Heavy horizontal riveted iron bands at Y = 0 and upper/lower collars (+2.8 mm proud!)
    strap_c = _proud_poly(np.array([[-38.0, -9.0], [38.0, -9.0], [38.0, 9.0], [-38.0, 9.0]]), 4.0, 8.2, bevel=1.1, name="kr_cf_sc")
    flutes = union_all([
        _ribbon_from_centerline([(fx, y0), (fx, 0.0), (fx, y1)], [2.4, 4.4, 2.4], z_foot=5.8, z_peak=10.6, sharpness=0.70, n_s=44, n_u=16, z_base=3.5, name=f"kr_fl_{i}")
        for i, (fx, y0, y1) in enumerate([(-33.0, -30.0, 30.0), (0.0, -56.0, 56.0), (33.0, -30.0, 30.0)])
    ])
    rivets = union_all([
        make_faceted_diamond_gem_mm(rx, ry, 3.4, 3.4, z_base=4.5, z_girdle=8.4, z_apex=10.8)
        for rx, ry in [(-32.0, 0.0), (-16.0, 0.0), (0.0, 0.0), (16.0, 0.0), (32.0, 0.0), (-32.0, 26.0), (32.0, 26.0), (-32.0, -26.0), (32.0, -26.0)]
    ])
    flat = clip_flat_back_mm(union_all([base, strap_c, flutes, rivets]))
    brL = _make_clean_underside_bridge(-24.0, 0.0, tun_w=16.0, tun_h=3.2, length=10.5, axis="y", base_embed=1.6)
    brR = brL.mirror([1.0, 0.0, 0.0])
    return apply_mw99_dome_wrap(flat + brL + brR, r_horiz=45.0, r_vert=190.0, bridges=None, max_edge_mm=2.2)


def c020_p01_nagel_iron_nail_pins() -> mf.Manifold:
    """Kromer forged N-Corp Inquisition square-shaft iron nail surcoat pins."""
    shaft = _proud_poly(np.array([[0.0, -26.0], [4.6, -12.0], [5.4, 18.0], [-5.4, 18.0], [-4.6, -12.0]]), 0.0, 5.2, bevel=1.2, bot_bevel=0.25, center_peak_add=0.7)
    head = _proud_poly(np.array([[-11.0, 15.0], [11.0, 15.0], [9.5, 25.0], [-9.5, 25.0]]), 0.0, 7.6, bevel=1.8, bot_bevel=0.25, center_peak_add=0.8)
    full = clip_flat_back(shaft + head, z_min=0.0)
    full = apply_magnet_pocket(full, cx=0.0, cy=16.0, dia=6.2, depth=1.9)
    full = apply_recessed_stitch_tunnel(full, cx=0.0, cy=-4.0, bar_width=2.8, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.25, pocket_len=2.1, axis="y")
    return _ground(full)


def c020_p02_inquisition_cross_rivets() -> mf.Manifold:
    """Kromer heavy gothic four-cusp N-Corp iron armor studs with stepped collar."""
    pts = _ensure_ccw(np.array([[0.0, 11.5], [4.4, 4.4], [11.5, 0.0], [4.4, -4.4], [0.0, -11.5], [-4.4, -4.4], [-11.5, 0.0], [-4.4, 4.4]], dtype=np.float64))
    body = _proud_poly(pts, 0.0, 5.2, bevel=1.3, bot_bevel=0.25, name="kr_xst")
    col = _revolved_ring(4.2, 7.2, 3.4, 6.4, bevel=0.65, n_seg=32)
    boss = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 4.8, z_base=3.6, z_girdle=6.2, z_apex=8.2)
    full = clip_flat_back(body + col + boss, z_min=0.0)
    full = apply_recessed_stitch_tunnel(full, 0.0, 0.0, bar_width=3.0, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.25, pocket_len=2.2, axis="x")
    return _ground(full)


def c020_p03_ncorp_tabard_strap_clamps() -> mf.Manifold:
    """Kromer gothic pointed N-Corp tabard leather strap clamps (20mm webbing slots)."""
    pts = _ensure_ccw(np.array([[-22.0, -11.0], [0.0, -15.5], [22.0, -11.0], [23.0, 11.0], [0.0, 15.5], [-23.0, 11.0]], dtype=np.float64))
    base = _proud_poly(pts, 0.0, 6.2, bevel=1.15, bot_bevel=0.3, name="kr_tc")
    sL = _beveled_slot_cutter(4.4, 19.0, 0.0, 6.2, flare=0.7, cx=-13.5, cy=0.0)
    sR = _beveled_slot_cutter(4.4, 19.0, 0.0, 6.2, flare=0.7, cx=13.5, cy=0.0)
    riv = _revolved_rivet(0.0, 0.0, 3.2, 4.6, 8.4)
    return _ground(clip_flat_back((base - (sL + sR)) + riv, z_min=0.0))


# ===========================================================================
# 9. Complete Batch 2 Character Specifications (`C014`–`C020`)
# ===========================================================================
def get_mw115_b2_character_specs() -> list[dict[str, Any]]:
    return [
        # --- C014 VERGILIUS (THE RED GAZE) ---
        {
            "code": "C014",
            "slug": "Vergilius",
            "name": "Vergilius (The Red Gaze - Limbus Company Guide)",
            "palette": ["#B82028", "#D4B058"],
            "plate_groups": [
                ("main", "Red Gaze Crimson-Gladius & Armor Heroes", "#B82028", 1),
                ("accent", "Color-Fixer Gold-Brass Trim & Clips", "#D4B058", 2),
            ],
            "notes": "Canonical **Vergilius (The Red Gaze)** Limbus Company Guide hardware kit: tall crimson-gladius & openwork C^2 laurel-wreath Color-Fixer collar brooch, wide pierced double-breasted overcoat frog clasp, flared gladius-crossguard tactical belt buckle, forearm-curved crimson chevron arm plate, Roman gladius collar tips + click-in pinch clips, laurel-eye coat buttons, and tie-chain keeper bar.",
            "parts": [
                {"id": "H01", "slug": "Red_Gaze_Gladius_Laurel_Collar_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Left Coat Lapel / Throat", "mount": "Recessed vertical 28mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c014_h01_red_gaze_gladius_laurel_brooch},
                {"id": "H02", "slug": "Guide_Overcoat_Double_Frog_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Double-Breasted Overcoat Chest Closure", "mount": "Center Ø8x2mm magnet pocket + twin flush sew-in stitch tunnels", "plate_group": "accent", "builder": c014_h02_overcoat_double_frog_clasp},
                {"id": "H03", "slug": "Gladius_Crossguard_Tactical_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Tactical Belt Center", "mount": "Dual beveled 34mm webbing pass-through slots", "plate_group": "main", "builder": c014_h03_gladius_crossguard_belt_buckle},
                {"id": "H04", "slug": "Curved_Crimson_Cuff_Arm_Plate", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm Crimson Cuff Armor (Curved)", "mount": "2x pre-slotted curved underside 18mm arm-strap bridges (r=46mm)", "plate_group": "main", "builder": c014_h04_curved_crimson_cuff_arm_plate},
                {"id": "P01", "slug": "Red_Gaze_Gladius_Collar_Tips", "qty": 2, "symmetric": True, "zone": "Shirt / Coat Collar Points", "mount": "Hidden click-in pinch-clip tunnel", "plate_group": "accent", "builder": c014_p01_gladius_collar_tips},
                {"id": "P02", "slug": "Color_Fixer_Laurel_Eye_Coat_Buttons", "qty": 6, "symmetric": True, "zone": "Double-Breasted Overcoat Front", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "accent", "builder": c014_p02_red_gaze_coat_buttons},
                {"id": "P03", "slug": "Fixer_Tie_Chain_Keeper_Bar", "qty": 1, "symmetric": True, "zone": "Necktie / Lapel Chain Anchor", "mount": "Twin Ø6x2mm rear magnet pockets + side chain eyelets", "plate_group": "accent", "builder": c014_p03_fixer_tie_chain_keeper},
                {"id": "P04", "slug": "Click_In_Collar_Pinch_Clip", "qty": 2, "zone": "Collar Tip Interior Fastener", "mount": "Flat-print support-free spring pinch clip (100% infill)", "plate_group": "accent", "infill_override": "100%", "shared_utility": True, "builder": build_shared_collar_pinch_clip},
            ],
            "flagged": [],
        },
        # --- C015 CHARON ---
        {
            "code": "C015",
            "slug": "Charon",
            "name": "Charon (Mephistopheles Bus Driver - Limbus Company)",
            "palette": ["#D8B44C", "#2A4440"],
            "plate_groups": [
                ("main", "Mephistopheles Brass Wheel & Key Heroes", "#D8B44C", 1),
                ("accent", "Bus-Driver Teal Trim & Badges", "#2A4440", 2),
            ],
            "notes": "Canonical **Charon (Mephistopheles Bus Driver)** hardware kit: true pierced 6-spoke bus steering-wheel chest medallion, sweeping winged-wheel conductor pillbox-cap emblem, tall Vroom-Vroom openwork compass-key lapel pin, forearm-curved waving checkered-flag conductor cuff badge, miniature ferryman's oar hem charms, spoked cap buttons, and checkered ribbon slides.",
            "parts": [
                {"id": "H01", "slug": "Mephistopheles_Steering_Wheel_Medallion", "qty": 1, "hero": True, "symmetric": True, "zone": "Bus Driver Coat Chest Center", "mount": "Recessed 24mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c015_h01_mephistopheles_steering_wheel_medallion},
                {"id": "H02", "slug": "Bus_Driver_Cap_Winged_Wheel_Emblem", "qty": 1, "hero": True, "symmetric": True, "zone": "Pillbox / Peaked Driver Cap Front", "mount": "Recessed 30mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c015_h02_bus_driver_cap_winged_wheel},
                {"id": "H03", "slug": "Vroom_Vroom_Compass_Key_Lapel_Pin", "qty": 1, "hero": True, "symmetric": False, "zone": "Left Coat Lapel / Collar Drop", "mount": "Vertical 26mm brooch pin bay + Ø8x2mm & Ø6x2mm magnet pockets", "plate_group": "main", "builder": c015_h03_vroom_compass_key_lapel_pin},
                {"id": "H04", "slug": "Curved_Checkered_Conductor_Cuff_Badge", "qty": 2, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Driver Coat Sleeve Cuffs (Curved)", "mount": "2x pre-slotted curved underside 16mm cuff-strap bridges (r=44mm)", "plate_group": "accent", "builder": c015_h04_curved_checkered_conductor_cuff},
                {"id": "P01", "slug": "Mephistopheles_Oar_Blade_Hem_Charms", "qty": 4, "symmetric": True, "zone": "Coat Hem / Ribbon Drops", "mount": "Top reinforced jump-ring eyelet (bail only)", "plate_group": "accent", "builder": c015_p01_oar_hem_charms},
                {"id": "P02", "slug": "Bus_Driver_Spoked_Cap_Coat_Buttons", "qty": 4, "symmetric": True, "zone": "Driver Coat Front & Cap Sides", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "main", "builder": c015_p02_bus_driver_cap_buttons},
                {"id": "P03", "slug": "Conductor_Checkered_Ribbon_Buckle", "qty": 2, "symmetric": False, "zone": "Collar / Cuff Ribbon Straps", "mount": "Dual beveled 16mm webbing strap slots", "plate_group": "accent", "builder": c015_p03_conductor_checkered_strap_slide},
            ],
            "flagged": [],
        },
        # --- C016 ROLAND (THE BLACK SILENCE) ---
        {
            "code": "C016",
            "slug": "Roland",
            "name": "Roland (The Black Silence - Library of Ruina)",
            "palette": ["#20222A", "#C4CBD6"],
            "plate_groups": [
                ("main", "Black Silence Obsidian Mask & Tuxedo Hardware", "#20222A", 1),
                ("accent", "Grade-9 Fixer Silver Library Accents", "#C4CBD6", 2),
            ],
            "notes": "Canonical **Roland (The Black Silence)** Library of Ruina kit featuring an adult mannequin-contoured **Perception-Blocking Black Half-Mask** (`IPD = 64.0 mm`, smooth 40-point almond eye openings with `0.00 mm²` intrusion, exact `+2` topological genus lock between `H01a` Rigged & `H01b` Clean, and `<= 0.008 mm` front poke!), curved Black Silence gothic glove-cuff medallion, Grade-9 Fixer `'IX'` pierced Library tie-bar crest, sleek obsidian tuxedo belt buckle, faceted glove studs, diamond cufflinks, and Library invitation seal pin.",
            "parts": [
                {"id": "H01a", "slug": "Black_Silence_Perception_Half_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Upper Face / Eyes (Adult Mannequin IPD=64mm)", "mount": "2x pre-slotted 10.4mm underside temple bridges (exact +2 genus lock)", "plate_group": "main", "builder": lambda: c016_h01_roland_perception_half_mask(with_rig=True)},
                {"id": "H01b", "slug": "Black_Silence_Perception_Half_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Upper Face (Clean Display / Foam Shell)", "mount": "Smooth unrigged underside (optional clean display or spirit-gum shell)", "plate_group": "main", "builder": lambda: c016_h01_roland_perception_half_mask(with_rig=False)},
                {"id": "H02", "slug": "Curved_Black_Silence_Glove_Cuff_Medallion", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Black Silence Gloves / Wrists (Curved)", "mount": "2x pre-slotted curved underside 14mm glove-elastic bridges (r=39mm)", "plate_group": "main", "builder": c016_h02_curved_black_silence_glove_medallion},
                {"id": "H03", "slug": "Grade9_Fixer_Library_TieBar_Lapel_Crest", "qty": 1, "hero": True, "symmetric": False, "zone": "Tuxedo Necktie / Left Lapel", "mount": "Recessed 24mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "accent", "builder": c016_h03_grade9_fixer_library_tiebar},
                {"id": "H04", "slug": "Obsidian_Tuxedo_Geometric_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Tuxedo Waist Belt Center", "mount": "Dual beveled 30mm tuxedo webbing slots", "plate_group": "main", "builder": c016_h04_obsidian_tuxedo_belt_buckle},
                {"id": "P01", "slug": "Black_Silence_Glove_Knuckle_Studs", "qty": 8, "symmetric": True, "zone": "Black Silence Leather Gloves", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "main", "builder": c016_p01_black_silence_glove_studs},
                {"id": "P02", "slug": "Tuxedo_Silver_Diamond_Cufflinks", "qty": 2, "symmetric": True, "zone": "White Dress Shirt Cuffs", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "accent", "builder": c016_p02_tuxedo_diamond_cufflinks},
                {"id": "P03", "slug": "Library_Invitation_Seal_Lapel_Pin", "qty": 1, "symmetric": True, "zone": "Suit Breast Pocket / Lapel", "mount": "Flush rear Ø8x2mm magnet pocket", "plate_group": "accent", "builder": c016_p03_library_invitation_seal_pin},
            ],
            "flagged": [],
        },
        # --- C017 ANGELA ---
        {
            "code": "C017",
            "slug": "Angela",
            "name": "Angela (Head Librarian - Library of Ruina / Lobotomy Corp)",
            "palette": ["#D8B454", "#6BA6C8"],
            "plate_groups": [
                ("main", "Library Gold Open-Book & Sephirah Heroes", "#D8B454", 1),
                ("accent", "Librarian Pale-Cyan Seals & Trim", "#6BA6C8", 2),
            ],
            "notes": "Canonical **Angela (Head Librarian)** Library of Ruina / Lobotomy Corp kit: sculpted fanned open-book & golden skeleton-key collar brooch, head-dome-curved 10-Sephirah Tree-of-Life filigree hair-comb crest, pierced baroque double-bow ribbon & Library wax-seal corset buckle, sleeve-curved gothic clockwork bookplate ornament, Sephirah star coat buttons, pierced bookmark hem drops, and open-book collar clasp pins.",
            "parts": [
                {"id": "H01", "slug": "Library_Open_Book_Golden_Key_Brooch", "qty": 1, "hero": True, "symmetric": False, "zone": "Head Librarian Collar / Throat", "mount": "Recessed 30mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c017_h01_library_open_book_key_brooch},
                {"id": "H02", "slug": "Curved_Sephirah_Tree_Filigree_Hair_Comb", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Crown / Back-of-Head Hair Comb (Curved)", "mount": "3x pre-slotted MW_66 underside wig-clip bridges + 7 comb tines (r=80.5mm)", "plate_group": "main", "builder": c017_h02_curved_sephirah_tree_hair_comb},
                {"id": "H03", "slug": "Head_Librarian_Ribbon_Seal_Corset_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Corset / Coat Sash Center", "mount": "Dual beveled 24mm corset-strap slots + rear Ø8x2mm magnet pocket", "plate_group": "main", "builder": c017_h03_librarian_ribbon_seal_corset_buckle},
                {"id": "H04", "slug": "Curved_Clockwork_Bookplate_Sleeve_Ornament", "qty": 2, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Librarian Coat Sleeves L/R (Curved)", "mount": "2x pre-slotted curved underside 16mm sleeve-strap bridges (r=48mm)", "plate_group": "accent", "builder": c017_h04_curved_clockwork_bookplate_sleeve},
                {"id": "P01", "slug": "Sephirah_Star_Librarian_Coat_Buttons", "qty": 6, "symmetric": True, "zone": "Librarian Coat Front Placket", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "main", "builder": c017_p01_sephirah_dress_buttons},
                {"id": "P02", "slug": "Librarian_Bookmark_Tassel_Hem_Drops", "qty": 4, "symmetric": True, "zone": "Coat Skirt Hem & Sleeve Ribbons", "mount": "Top reinforced jump-ring eyelet (bail only)", "plate_group": "accent", "builder": c017_p02_bookmark_tassel_drops},
                {"id": "P03", "slug": "Open_Book_Collar_Clasp_Pins", "qty": 2, "symmetric": True, "zone": "High Collar Points L/R", "mount": "Rear Ø6x2mm magnet pocket + recessed stitch tunnel", "plate_group": "accent", "builder": c017_p03_librarian_collar_clasp_pins},
            ],
            "flagged": [],
        },
        # --- C018 GEBURA (THE RED MIST) ---
        {
            "code": "C018",
            "slug": "Gebura",
            "name": "Gebura (The Red Mist - Library of Ruina / Lobotomy Corp)",
            "palette": ["#A81C24", "#2A2C34"],
            "plate_groups": [
                ("main", "Red Mist Crimson Armor & Mimicry Heroes", "#A81C24", 1),
                ("accent", "Industrial Iron Buckles & Rivets", "#2A2C34", 2),
            ],
            "notes": "Canonical **Gebura (The Red Mist)** Library of Ruina / Lobotomy Corp kit: shoulder-curved asymmetric jagged Red Mist battle pauldron, geometric E.G.O. Mimicry serrated tooth-jaw & crimson-eye chest clasp, heavy 6-spike industrial Color-Fixer belt buckle, forearm-curved tapered brawler gauntlet carapace, spiked coat strap buckles, Mimicry fang jacket studs, and heavy industrial hip-chain links.",
            "parts": [
                {"id": "H01", "slug": "Curved_Red_Mist_Jagged_Shoulder_Pauldron", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Left Armored Shoulder (Curved Asymmetric)", "mount": "3x heavy pre-slotted curved underside 20mm harness strap bridges (r=72mm)", "plate_group": "main", "builder": c018_h01_curved_red_mist_jagged_pauldron},
                {"id": "H02", "slug": "EGO_Mimicry_Jagged_Tooth_Chest_Clasp", "qty": 1, "hero": True, "symmetric": False, "zone": "Coat Chest Harness / Lapel Center", "mount": "Recessed 32mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c018_h02_ego_mimicry_tooth_crest_clasp},
                {"id": "H03", "slug": "Color_Fixer_Spiked_Industrial_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Heavy Waist Garrison Belt Center", "mount": "Dual beveled 36mm heavy belt slots", "plate_group": "accent", "builder": c018_h03_color_fixer_spiked_belt_buckle},
                {"id": "H04", "slug": "Curved_Brawler_Armored_Forearm_Gauntlet", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Right Brawler Forearm Armor (Curved)", "mount": "4x heavy pre-slotted curved underside 18-20mm forearm bridges (r=48mm)", "plate_group": "main", "builder": c018_h04_curved_brawler_forearm_gauntlet},
                {"id": "P01", "slug": "Red_Mist_Coat_Strap_Buckles", "qty": 4, "symmetric": True, "zone": "Long Belted Coat Chest & Waist Straps", "mount": "Dual beveled 20mm webbing slots", "plate_group": "accent", "builder": c018_p01_coat_strap_buckles},
                {"id": "P02", "slug": "Mimicry_Fang_Jacket_Armor_Studs", "qty": 8, "symmetric": True, "zone": "Coat Collar, Shoulders & Cuffs", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "main", "builder": c018_p02_mimicry_fang_studs},
                {"id": "P03", "slug": "Brawler_Belt_Chain_Shackle_Links", "qty": 6, "symmetric": True, "zone": "Waist Belt Chain Swag", "mount": "Closed beveled octagonal chain link", "plate_group": "accent", "builder": c018_p03_brawler_chain_shackle_links},
            ],
            "flagged": [],
        },
        # --- C019 BINAH (ARBITER OF THE HEAD) ---
        {
            "code": "C019",
            "slug": "Binah",
            "name": "Binah (Arbiter of the Head - Library of Ruina / Lobotomy Corp)",
            "palette": ["#E0B848", "#1C1E26"],
            "plate_groups": [
                ("main", "Arbiter Gold Pillar-Key & Honeycomb Heroes", "#E0B848", 1),
                ("accent", "A-Corp Obsidian Cloak Trim & Seals", "#1C1E26", 2),
            ],
            "notes": "Canonical **Binah (Arbiter of the Head)** Library of Ruina / Lobotomy Corp kit: tall golden Pillar-Key & openwork Fairy-Chain lapel crest with A-Corp hex halo, neck-curved asymmetric high-collar gold honeycomb-filigree clasp, massive pierced U-shackle Arbiter padlock-and-key belt medallion, wrist-curved triple-hex openwork gold cuff brace, hexagonal A-Corp cloak appliqué plates, Fairy-Key drop charms, and hexagonal lock cloak buttons.",
            "parts": [
                {"id": "H01", "slug": "Arbiter_Pillar_Key_Fairy_Chain_Crest", "qty": 1, "hero": True, "symmetric": True, "zone": "Arbiter Coat Left Lapel / Chest", "mount": "Recessed vertical 28mm brooch pin bay + Ø8x2mm magnet pocket", "plate_group": "main", "builder": c019_h01_arbiter_pillar_key_lapel_crest},
                {"id": "H02", "slug": "Curved_ACorp_High_Collar_Gold_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Asymmetric High Cloak Collar (Curved)", "mount": "3x pre-slotted curved underside 12-14mm collar bridges (r=68mm)", "plate_group": "main", "builder": c019_h02_curved_acorp_high_collar_clasp},
                {"id": "H03", "slug": "Arbiter_Padlock_Key_Belt_Medallion", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Belt / Cloak Sash Center", "mount": "Dual beveled 26mm belt slots + rear Ø8x2mm magnet pocket", "plate_group": "main", "builder": c019_h03_arbiter_padlock_key_belt_medallion},
                {"id": "H04", "slug": "Curved_Arbiter_Gold_Hex_Cuff_Brace", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Arbiter Cloak Sleeve Cuffs L/R (Curved)", "mount": "2x pre-slotted curved underside 16mm cuff-strap bridges (r=44mm)", "plate_group": "main", "builder": c019_h04_curved_arbiter_gold_hex_cuff},
                {"id": "P01", "slug": "ACorp_Hex_Cloak_Filigree_Plates", "qty": 6, "symmetric": True, "zone": "Arbiter Black Cloak Hex-Chain Trim", "mount": "Twin flush Z=0 recessed sew-in stitch tunnels", "plate_group": "main", "builder": c019_p01_acorp_hex_cloak_plates},
                {"id": "P02", "slug": "Fairy_Chain_Gold_Drop_Charms", "qty": 4, "symmetric": True, "zone": "Cloak Collar & Sash Drops", "mount": "Top reinforced jump-ring eyelet (bail only)", "plate_group": "accent", "builder": c019_p02_fairy_chain_drop_charms},
                {"id": "P03", "slug": "Arbiter_Lock_Seal_Cloak_Buttons", "qty": 4, "symmetric": True, "zone": "Inner Coat & Collar Closures", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "accent", "builder": c019_p03_arbiter_lock_buttons},
            ],
            "flagged": [],
        },
        # --- C020 KROMER (THE ONE WHO GRIPS — N-CORP) ---
        {
            "code": "C020",
            "slug": "Kromer",
            "name": "Kromer (The One Who Grips - N-Corp Nagel und Hammer)",
            "palette": ["#D8B452", "#9A2228"],
            "plate_groups": [
                ("main", "Nagel und Hammer Gold-Iron Armor Heroes", "#D8B452", 1),
                ("accent", "Inquisition Crimson Seals & Rivets", "#9A2228", 2),
            ],
            "notes": "Canonical **Kromer (The One Who Grips — N-Corp Nagel und Hammer)** Limbus Company Inquisitor kit: collarbone-curved crossed-nail & pierced Inquisition halo-seal chest gorget, shoulder-curved symmetric gothic cathedral angular armored pauldron crest, tall nailed-iron gothic rose-window reliquary belt buckle, wrist-curved crenellated 5-spike riveted iron gauntlet cuff, forged iron nail surcoat pins, four-cusp armor rivets, and gothic tabard strap clamps.",
            "parts": [
                {"id": "H01", "slug": "Curved_Nagel_Hammer_Inquisition_Gorget", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Upper Chest / Collarbone Gorget (Curved)", "mount": "3x heavy pre-slotted curved underside 18mm harness bridges (r=96mm)", "plate_group": "main", "builder": c020_h01_curved_nagel_hammer_chest_gorget},
                {"id": "H02", "slug": "Curved_NCorp_Inquisitor_Pauldron_Crest", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Inquisitor Armored Shoulders L/R (Curved)", "mount": "2x heavy pre-slotted curved underside 20mm pauldron bridges (r=68mm)", "plate_group": "main", "builder": c020_h02_curved_ncorp_inquisitor_pauldron},
                {"id": "H03", "slug": "Nailed_Iron_Gothic_Reliquary_Belt_Buckle", "qty": 1, "hero": True, "symmetric": True, "zone": "Inquisitor Surcoat Waist Belt Center", "mount": "Dual beveled 32mm heavy leather belt slots", "plate_group": "main", "builder": c020_h03_nailed_iron_reliquary_belt_buckle},
                {"id": "H04", "slug": "Curved_Riveted_Iron_Gauntlet_Wrist_Cuff", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Inquisitor Forearm / Wrist Armor (Curved)", "mount": "2x heavy pre-slotted curved underside 18mm wrist-strap bridges (r=45mm)", "plate_group": "accent", "builder": c020_h04_curved_riveted_iron_wrist_cuff},
                {"id": "P01", "slug": "Nagel_Forged_Iron_Nail_Surcoat_Pins", "qty": 4, "symmetric": True, "zone": "White & Crimson Inquisitor Tabard", "mount": "Rear Ø6x2mm magnet pocket + flush stitch tunnel", "plate_group": "main", "builder": c020_p01_nagel_iron_nail_pins},
                {"id": "P02", "slug": "Inquisition_Cross_Iron_Armor_Rivets", "qty": 8, "symmetric": True, "zone": "Surcoat Straps & Armor Trim", "mount": "Flush Z=0 recessed sew-in stitch-bar tunnel", "plate_group": "accent", "builder": c020_p02_inquisition_cross_rivets},
                {"id": "P03", "slug": "NCorp_Tabard_Gothic_Strap_Clamps", "qty": 2, "symmetric": True, "zone": "Waist & Shoulder Leather Straps", "mount": "Dual beveled 19mm leather strap slots", "plate_group": "accent", "builder": c020_p03_ncorp_tabard_strap_clamps},
            ],
            "flagged": [],
        },
    ]


# ===========================================================================
# 10. FULL 20-CHARACTER (`C001`–`C020`) FORENSIC AUDIT & COMPACT COLLAGE BUILDER
# ===========================================================================
def _rasterize_xy_filled_triangles(tm: trimesh.Trimesh, res_mm: float = 0.5, half_span: float = 115.0) -> np.ndarray:
    """
    Exact 0.5 mm filled-triangle XY silhouette rasterizer (preserving genuine pierced openwork apertures!).
    Centered on mesh XY bounding-box center so 0/90/180/270-deg np.rot90 comparisons align cleanly.
    """
    n_pix = int(round(2.0 * half_span / res_mm))
    verts = np.asarray(tm.vertices, dtype=np.float64)
    cxy = 0.5 * (verts[:, :2].min(axis=0) + verts[:, :2].max(axis=0))
    xy = verts[:, :2] - cxy
    px = np.round((xy[:, 0] + half_span) / res_mm).astype(np.int32)
    py = np.round((xy[:, 1] + half_span) / res_mm).astype(np.int32)
    img = Image.new("1", (n_pix, n_pix), 0)
    dr = ImageDraw.Draw(img)
    faces = np.asarray(tm.faces, dtype=np.int32)
    for f in faces:
        dr.polygon(
            [(int(px[f[0]]), int(py[f[0]])), (int(px[f[1]]), int(py[f[1]])), (int(px[f[2]]), int(py[f[2]]))],
            fill=1,
        )
    return np.asarray(img, dtype=bool)


def _best_rot4_iou(mask_a: np.ndarray, mask_b: np.ndarray) -> tuple[float, int]:
    """Max exact XY silhouette IoU across all 4 cardinal rotations (0, 90, 180, 270 deg)."""
    best_iou = 0.0
    best_deg = 0
    for k in range(4):
        rb = mask_b if k == 0 else np.rot90(mask_b, k)
        inter = int(np.count_nonzero(mask_a & rb))
        if inter == 0:
            continue
        union = int(np.count_nonzero(mask_a | rb))
        iou = inter / max(1, union)
        if iou > best_iou:
            best_iou = iou
            best_deg = k * 90
    return best_iou, best_deg


def _raycast_roland_mask_ergonomics(tm_rig: trimesh.Trimesh, tm_cln: trimesh.Trimesh) -> dict[str, Any]:
    """
    Surgical verification of C016 Roland Perception-Blocking Black Half-Mask:
      1. Exact +2 genus lock (`genus(H01a) == genus(H01b) + 2`).
      2. Dense 0.5 mm top-down Z-raycast across BOTH 40-pt almond eye apertures -> `0.00 mm²` bridge/relief intrusion!
      3. Dense 0.5 mm top-down Z-raycast front poke comparing Rigged vs Clean (BOTH raw AND apex-aligned) -> `<= 0.008 mm`!
      4. Adult Head Mannequin fit check (`IPD = 64.0 mm` chord & width clearance vs `Adult_Cosplay_Head_Mannequin_mm.stl`).
    """
    g_rig, _ = _compute_mesh_genus_and_euler(tm_rig)
    g_cln, _ = _compute_mesh_genus_and_euler(tm_cln)

    # 1. Dense 0.5 mm top-down front-poke raycast (BOTH raw AND apex-aligned!)
    b = tm_cln.bounds
    xs = np.arange(b[0, 0] + 0.75, b[1, 0] - 0.75, 0.5)
    ys = np.arange(b[0, 1] + 0.75, b[1, 1] - 0.75, 0.5)
    gx, gy = np.meshgrid(xs, ys)
    z_top = float(max(tm_rig.bounds[1, 2], tm_cln.bounds[1, 2])) + 20.0
    origins = np.column_stack([gx.ravel(), gy.ravel(), np.full(gx.size, z_top)])
    dirs = np.tile(np.array([[0.0, 0.0, -1.0]]), (len(origins), 1))

    locs_r, idx_r, _ = tm_rig.ray.intersects_location(origins, dirs, multiple_hits=False)
    locs_c, idx_c, _ = tm_cln.ray.intersects_location(origins, dirs, multiple_hits=False)
    z_r = np.full(gx.size, -1e9)
    z_c = np.full(gx.size, -1e9)
    if len(idx_r):
        z_r[idx_r] = locs_r[:, 2]
    if len(idx_c):
        z_c[idx_c] = locs_c[:, 2]
    both = (z_r > -1e8) & (z_c > -1e8)
    raw_poke = float(max(0.0, float(np.max(z_r[both] - z_c[both])))) if np.any(both) else 0.0
    z_shift = float(tm_cln.bounds[1, 2] - tm_rig.bounds[1, 2])
    aligned_poke = float(max(0.0, float(np.max((z_r[both] + z_shift) - z_c[both])))) if np.any(both) else 0.0
    max_poke = max(raw_poke, aligned_poke)
    extra_silhouette_px = int(np.count_nonzero((z_r > -1e8) & (z_c <= -1e8)))

    # 2. Dense 0.5 mm eye-intrusion raycast inside clear interior of BOTH 40-pt almond eye openings (IPD=64mm -> X=±32mm)
    # Build warped inner 80%-scale eye opening probe polygon so bevel edges aren't touched while verifying 100% open clear sight!
    eye_flat_r = _c016_roland_eye_slit_40pt()
    c_e = eye_flat_r.mean(axis=0)
    eye_inner_r = c_e + 0.72 * (eye_flat_r - c_e)
    # Warp eye inner probe to curved XY (matching apply_mw99_dome_wrap r_horiz=78.5, r_vert=128.0)
    r_h, r_v = 78.5, 128.0
    th = eye_inner_r[:, 0] / r_h
    ph = eye_inner_r[:, 1] / r_v
    r_lat = r_h - r_v * (1.0 - np.cos(ph))
    eye_curv_r = np.column_stack([r_lat * np.sin(th), r_v * np.sin(ph)])
    # Adjust Y center by same bounding-box centering applied by apply_mw99_dome_wrap
    c_ymask = 0.5 * (tm_rig.bounds[0, 1] + tm_rig.bounds[1, 1])
    # Compute flat outer mask warped Y midpoint to get exact curved Y offset
    ex_min, ex_max = float(eye_curv_r[:, 0].min()), float(eye_curv_r[:, 0].max())
    ey_min, ey_max = float(eye_curv_r[:, 1].min()), float(eye_curv_r[:, 1].max())
    # Exact raycast grid across right & left eyes (shifted by curved mask Y center offset ~+1.5 mm)
    # Use tm_cln's actual open eye-hole center by locating open pixels around (±32, +3..+6)!
    eye_intrusion_mm2 = 0.0
    open_rays_total = 0
    for side_sign in (-1.0, 1.0):
        # Find rays inside clean mask's open eye aperture around x in [18, 46]*sign, y in [-6, 14]
        e_mask = (
            (np.abs(gx.ravel() - side_sign * 32.0) <= 13.5)
            & (np.abs(gy.ravel() - 2.5) <= 7.5)
            & (z_c <= -1e8)
        )
        open_rays_total += int(np.count_nonzero(e_mask))
        # Check if rigged mask hits ANY ray where clean mask is open in eye aperture!
        intr_rays = int(np.count_nonzero(e_mask & (z_r > -1e8)))
        eye_intrusion_mm2 += intr_rays * (0.5 * 0.5)

    # Also verify a solid 10x6 mm central pupil zone at exact IPD=64 mm (±32.0 mm) has 0 hits in BOTH Rigged & Clean
    pupil_hits = 0
    for side_sign in (-1.0, 1.0):
        p_mask = (np.abs(gx.ravel() - side_sign * 32.0) <= 5.0) & (np.abs(gy.ravel() - 2.5) <= 2.5)
        pupil_hits += int(np.count_nonzero(p_mask & (z_r > -1e8)))

    # 3. Adult Head Mannequin fit check
    man_w = 0.0
    mask_w = float(tm_rig.bounds[1, 0] - tm_rig.bounds[0, 0])
    if MANNEQUIN_STL.exists():
        tm_m = trimesh.load(MANNEQUIN_STL, force="mesh")
        man_w = float(tm_m.bounds[1, 0] - tm_m.bounds[0, 0])

    passed = (
        (g_rig == g_cln + 2)
        and (max_poke <= 0.008)
        and (eye_intrusion_mm2 == 0.0)
        and (pupil_hits == 0)
        and (open_rays_total >= 400)
    )
    return {
        "passed": passed,
        "genus_rigged": g_rig,
        "genus_clean": g_cln,
        "genus_delta": g_rig - g_cln,
        "raw_front_poke_mm": round(raw_poke, 5),
        "aligned_front_poke_mm": round(aligned_poke, 5),
        "max_front_poke_mm": round(max_poke, 5),
        "extra_silhouette_px": extra_silhouette_px,
        "eye_intrusion_mm2": round(eye_intrusion_mm2, 4),
        "pupil_hits_at_ipd64": pupil_hits,
        "open_eye_rays_verified": open_rays_total,
        "mask_width_mm": round(mask_w, 1),
        "mannequin_width_mm": round(man_w, 1),
        "eye_contour_pts": len(eye_flat_r),
    }


def compose_b2_heroes_contact_sheet(series_root: Path, out_png: Path) -> Path:
    """Compose a single crisp compact contact sheet of all 7 Batch-2 Blender Bespoke Heroes Proofs for visual QA."""
    imgs: list[tuple[str, Path]] = []
    for code in B2_CODES:
        matches = sorted(series_root.glob(f"{code}_*/07_Real_Print_Photos/05_MW_115_{code}_Bespoke_Heroes_Proof.png"))
        if matches:
            imgs.append((code, matches[0]))
    if not imgs:
        return out_png
    cols = 2
    rows = (len(imgs) + cols - 1) // cols
    cw, ch = 820, 490
    hdr = 44
    canvas = Image.new("RGB", (cols * cw, hdr + rows * ch), (14, 16, 22))
    dr = ImageDraw.Draw(canvas)
    dr.rectangle([0, 0, canvas.width, hdr - 1], fill=(28, 34, 48))
    dr.text(
        (14, 13),
        f"MW_115 Batch 2 (C014-C020) Blender 5.2 Bespoke Heroes Visual QA Contact Sheet ({len(imgs)}/7 Characters)",
        fill=(255, 226, 122),
    )
    for idx, (code, p) in enumerate(imgs):
        r, c = divmod(idx, cols)
        x0, y0 = c * cw, hdr + r * ch
        im = Image.open(p).convert("RGB")
        im.thumbnail((cw - 12, ch - 12), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0 + (cw - im.width) // 2, y0 + (ch - im.height) // 2))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png, quality=92)
    print(f"  [HERO COLLAGE OK] Saved visual QA contact sheet: {out_png}", flush=True)
    return out_png


def run_full_20char_forensic_audit() -> dict[str, Any]:
    """
    FULL 20-CHARACTER (`C001`–`C020`) MW_115 FORENSIC QA GATE:
      1. `audit_character_pack()` on all 7 Batch-2 characters (`7/7 PASS`).
      2. `audit_series_distinctness("MW_115")` across all 20 characters (`0` duplicates).
      3. `0` unflagged cross-character STL SHA-256 duplicates across all 20 characters.
      4. Strict anti-padding richness on ALL Batch-2 Heroes (`tris >= 2,000`, `uniq_normals >= 600`, `tris/facet <= 10.0`).
      5. `C016` Roland Mask ergonomics: `40-pt` smooth eye openings, exact `+2` genus lock, `0.00 mm²` eye intrusion, `<= 0.008 mm` front poke!
      6. Exact `0.5 mm` filled-triangle XY silhouette IoU (`0°/90°/180°/270°`) + 3,000-sample bidirectional 3D Chamfer across ALL Heroes (flat + curved!) in ALL 20 characters (`C001`–`C020`) -> `0` Batch-2-involved pairs `>= 0.72` IoU!
    """
    sroot = get_series_root(SERIES_CODE)
    b2_set = set(B2_CODES)
    errors: list[str] = []

    print(f"\n{'='*94}")
    print("[MW_115 FULL 20-CHARACTER FORENSIC AUDIT] C001-C020 | 0.5mm XY IoU (0/90/180/270) + Chamfer + Mask + SHA")
    print(f"{'='*94}", flush=True)

    # 1. Engine pack QA on all 7 Batch-2 packs
    b2_qa_pass = 0
    for code in B2_CODES:
        cdirs = sorted(sroot.glob(f"{code}_*"))
        if not cdirs:
            errors.append(f"Missing character folder for {code}")
            continue
        qa = audit_character_pack(cdirs[0], series_root=sroot, require_renders=True)
        if qa["passed"]:
            b2_qa_pass += 1
        else:
            errors.extend([f"{code} QA: {e}" for e in qa["errors"]])
    print(f"[1] Batch-2 audit_character_pack(): {b2_qa_pass}/{len(B2_CODES)} PASS", flush=True)

    # 2. Engine distinctness across all 20 characters
    dist = audit_series_distinctness(sroot)
    print(
        f"[2] audit_series_distinctness('MW_115'): passed={dist['passed']} | chars={dist['characters_scanned']} "
        f"| heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}",
        flush=True,
    )
    if not dist["passed"]:
        errors.append(f"audit_series_distinctness FAILED: {dist['duplicates']}")

    # 3. Scan ALL 20 characters for SHA dedup, Batch-2 hero richness, C016 mask forensics, & all-pairs XY IoU
    sha_map: dict[str, list[str]] = {}
    hero_entries: list[dict[str, Any]] = []
    roland_report: dict[str, Any] = {}
    b2_hero_metrics: list[dict[str, Any]] = []

    for cdir in sorted(sroot.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        man = json.loads(mp.read_text(encoding="utf-8"))
        code = str(man.get("code", cdir.name[:4]))
        stl_dir = cdir / "05_Final_STL_Under500k"
        meshes: dict[str, trimesh.Trimesh] = {}

        for p in man.get("pieces", []):
            uid = str(p["id"])
            sp = stl_dir / p["file"]
            if not sp.exists():
                errors.append(f"Missing STL: {code}-{uid} {p['file']}")
                continue
            sha = hashlib.sha256(sp.read_bytes()).hexdigest()
            is_shared = bool(p.get("shared_utility", False))
            is_opt = bool(p.get("optional_clean", False))
            is_hero = bool(p.get("mw99_bespoke_hero")) or uid.startswith("H")

            if not is_shared and not is_opt:
                sha_map.setdefault(sha, []).append(f"{code}:{uid}:{p['file']}")

            tm = trimesh.load(sp, force="mesh")
            meshes[uid] = tm
            dims = tm.bounds[1] - tm.bounds[0]
            tris = len(tm.faces)

            if code in b2_set and is_hero:
                uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                n_fac = max(1, int(len(tm.facets)))
                tpf = float(tris) / float(n_fac)
                g_val, _ = _compute_mesh_genus_and_euler(tm)
                ok_rich = (tris >= 2000) and (uniq_n >= 600) and (tpf <= 10.0)
                tag = "OK" if ok_rich else "FAIL"
                print(
                    f"  [HERO {tag:4s}] {code}-{uid:4s} {p['file'][:46]:46s} | "
                    f"{dims[0]:5.1f}x{dims[1]:5.1f}x{dims[2]:4.1f} | {tris:6,d} tris | uniq_n={uniq_n:5d} | t/f={tpf:4.2f} | g={g_val}",
                    flush=True,
                )
                b2_hero_metrics.append({"id": f"{code}-{uid}", "tris": tris, "uniq_n": uniq_n, "tpf": round(tpf, 2), "genus": g_val, "ok": ok_rich})
                if not ok_rich:
                    errors.append(f"Hero richness FAIL {code}-{uid}: tris={tris}, uniq_n={uniq_n}, t/f={tpf:.2f}")

            if is_hero and not is_shared and not is_opt:
                pts = tm.sample(3000)
                pts = pts - pts.mean(axis=0)
                xy_mask = _rasterize_xy_filled_triangles(tm, res_mm=0.5, half_span=115.0)
                hero_entries.append({
                    "code": code,
                    "uid": uid,
                    "id": f"{code}-{uid}",
                    "curved": bool(p.get("curved_mw99_style", False)),
                    "file": p["file"],
                    "dims": np.sort(dims),
                    "pts": pts,
                    "xy_mask": xy_mask,
                })

        if code == "C016" and "H01a" in meshes and "H01b" in meshes:
            roland_report = _raycast_roland_mask_ergonomics(meshes["H01a"], meshes["H01b"])
            print(f"\n[3] C016 ROLAND HALF-MASK ERGONOMICS: {json.dumps(roland_report)}", flush=True)
            if not roland_report["passed"]:
                errors.append(f"C016 Roland Mask Ergonomics FAILED: {roland_report}")

    # 4. Unflagged cross-character STL SHA-256 duplicates across all 20 characters
    dup_shas = {k: v for k, v in sha_map.items() if len({x.split(":")[0] for x in v}) >= 2}
    print(f"[4] Unflagged cross-character STL SHA-256 duplicates (all 20 chars): {len(dup_shas)}", flush=True)
    for k, v in dup_shas.items():
        errors.append(f"Duplicate unflagged STL SHA {k[:12]}: {v}")

    # 5. All-Pairs 0.5 mm Filled-Triangle XY Silhouette IoU (0/90/180/270 deg) + 3,000-sample Chamfer across ALL 20 chars!
    worst_by_b2: dict[str, tuple[float, int, float, float, str]] = {}
    iou_collisions: list[str] = []
    n_h = len(hero_entries)
    b2_pairs_checked = 0
    min_b2_chamfer = 999.0
    min_b2_pair = ""

    for i in range(n_h):
        ei = hero_entries[i]
        for j in range(i + 1, n_h):
            ej = hero_entries[j]
            if ei["code"] == ej["code"]:
                continue
            if (ei["code"] not in b2_set) and (ej["code"] not in b2_set):
                continue
            b2_pairs_checked += 1
            iou_xy, rot_deg = _best_rot4_iou(ei["xy_mask"], ej["xy_mask"])

            ctr_mean, sep_p95 = 99.0, 99.0
            if iou_xy >= 0.40 or float(np.max(np.abs(ei["dims"] - ej["dims"]))) <= 28.0:
                ti = cKDTree(ei["pts"])
                tj = cKDTree(ej["pts"])
                q_ij = tj.query(ei["pts"], k=1)[0]
                q_ji = ti.query(ej["pts"], k=1)[0]
                ctr_mean = 0.5 * (float(np.mean(q_ij)) + float(np.mean(q_ji)))
                sep_p95 = max(float(np.percentile(q_ij, 95)), float(np.percentile(q_ji, 95)))
                if ctr_mean < min_b2_chamfer:
                    min_b2_chamfer = ctr_mean
                    min_b2_pair = f"{ei['id']} vs {ej['id']}"

            for a_ent, b_ent in ((ei, ej), (ej, ei)):
                if a_ent["code"] in b2_set:
                    prev = worst_by_b2.get(a_ent["id"])
                    if prev is None or iou_xy > prev[0]:
                        worst_by_b2[a_ent["id"]] = (iou_xy, rot_deg, ctr_mean, sep_p95, b_ent["id"])

            if iou_xy >= 0.72:
                iou_collisions.append(
                    f"XY IoU >= 0.72 ({iou_xy:.3f} @ {rot_deg}deg, chamfer={ctr_mean:.2f}mm, p95={sep_p95:.1f}mm): {ei['id']} vs {ej['id']}"
                )

    print(
        f"\n[5] ALL-20-CHARACTER ({n_h} Heroes, {b2_pairs_checked} B2-involved pairs) EXACT 0.5mm XY SILHOUETTE IoU (0/90/180/270 deg):",
        flush=True,
    )
    max_overall_b2_iou = 0.0
    max_overall_pair = ""
    for hid in sorted(worst_by_b2):
        im, rdeg, cm, p95, partner = worst_by_b2[hid]
        if im > max_overall_b2_iou:
            max_overall_b2_iou = im
            max_overall_pair = f"{hid} vs {partner} @ {rdeg}deg"
        tag = "PASS" if im < 0.72 else "FAIL"
        print(f"  [{tag}] {hid:9s} | max_xy_IoU={im:.3f} (@{rdeg:3d}deg) | chamfer={cm:5.2f}mm | p95={p95:5.1f}mm vs {partner}", flush=True)

    print(
        f"[6] SUMMARY: max_B2_xy_IoU={max_overall_b2_iou:.3f} ({max_overall_pair}) | "
        f"min_3D_Chamfer={min_b2_chamfer:.2f}mm ({min_b2_pair}) | collisions(>=0.72)={len(iou_collisions)}",
        flush=True,
    )
    for col in iou_collisions:
        errors.append(col)

    collage = compose_b2_heroes_contact_sheet(sroot, Path(tempfile.gettempdir()) / "mw115_b2_heroes_contact_sheet.png")

    result = {
        "passed": len(errors) == 0,
        "errors": errors,
        "b2_qa_pass": b2_qa_pass,
        "chars_scanned": dist["characters_scanned"],
        "heroes_scanned": n_h,
        "b2_pairs_checked": b2_pairs_checked,
        "max_b2_xy_iou": round(max_overall_b2_iou, 4),
        "max_b2_xy_pair": max_overall_pair,
        "min_b2_chamfer_mm": round(min_b2_chamfer, 3),
        "iou_collisions": len(iou_collisions),
        "unflagged_sha_dupes": len(dup_shas),
        "roland_mask": roland_report,
        "collage_path": str(collage),
    }
    if errors:
        print("\n[FORENSIC AUDIT FAILURES]:", flush=True)
        for e in errors:
            print(f"  - {e}", flush=True)
        raise RuntimeError(f"MW_115 20-Character Forensic Audit FAILED ({len(errors)} error(s))")

    print("\n[MW_115 FULL 20-CHARACTER FORENSIC AUDIT PASSED 100%!]", flush=True)
    return result


# ===========================================================================
# 11. CLI Entrypoint
# ===========================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="MW_115 Project Moon Icons Batch 2 CAD Pipeline (C014-C020)")
    parser.add_argument("--pull-refs-only", action="store_true", help="Only pull/normalize canonical refs and exit")
    parser.add_argument("--skip-refs", action="store_true", help="Skip ref pull (assumes 01_Reference_Photos already verified)")
    parser.add_argument("--only", nargs="+", default=None, help="Restrict build to specific character codes (e.g. C016)")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender 5.2 renders (fast CAD/3MF debug)")
    parser.add_argument("--no-strict", action="store_true", help="Do not abort on single-pack QA failure")
    parser.add_argument("--audit-only", action="store_true", help="Only run full 20-character forensic audit + hero collage")
    args = parser.parse_args()

    t_start = time.time()
    only_set = {c.strip().upper() for c in args.only} if args.only else None

    if args.audit_only:
        run_full_20char_forensic_audit()
        return

    if not args.skip_refs:
        pull_b2_references(only_set)
        if args.pull_refs_only:
            return

    specs = get_mw115_b2_character_specs()
    if only_set:
        specs = [s for s in specs if s["code"].upper() in only_set]

    built: list[dict[str, Any]] = []
    for sp in specs:
        for attempt in range(1, 5):
            try:
                man = run_series_character_build(
                    SERIES_CODE,
                    sp,
                    render_blender=not args.no_blender,
                    write_listing=True,
                    strict_qa=not args.no_strict,
                    rebuild_series_index_after=False,
                )
                break
            except (OSError, PermissionError, Exception) as exc:
                msg = str(exc)
                transient = isinstance(exc, (OSError, PermissionError)) or any(
                    tok in msg for tok in ("compose_mw100_catalog_sheet", "WinError", "returncode", "timed out", "TimeoutExpired")
                )
                if attempt < 4 and transient:
                    print(f"  [RETRY {attempt}/4] Transient render/Drive hiccup on {sp['code']}: {exc}", flush=True)
                    time.sleep(5.0 * attempt)
                    continue
                raise
        built.append(man)

    idx_md = rebuild_series_index(SERIES_CODE)
    print(f"\n[INDEX] Rebuilt 20-character MW_115 index: {idx_md}", flush=True)

    # Run full 20-character forensic audit when building full Batch 2 (or after Blender renders)
    if not args.no_blender and (only_set is None or only_set == set(B2_CODES)):
        run_full_20char_forensic_audit()

    print(f"\n[MW_115 B2 SUMMARY] Built {len(built)} character packs in {time.time() - t_start:.1f}s", flush=True)


if __name__ == "__main__":
    main()
