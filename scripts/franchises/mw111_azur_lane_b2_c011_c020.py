#!/usr/bin/env python3
"""
MW_111 — Azur Lane (Default Naval Uniforms ONLY) Batch 2 (`C011`–`C020`, 10 Iconic Shipgirls)
==============================================================================================
Museum-Grade Zero-Tripo Procedural 3D Cosplay Accessory Kits (`@CosplayDad3D`)

STRICT CANONICAL DEFAULT NAVAL UNIFORM POLICY (ZERO EXCEPTIONS):
  - 100% official Default Naval Uniform references ONLY.
  - ZERO swimsuits, bikinis, bunny-girls, Qipao/cheongsam, race queens, maids, party dresses,
    oath-lingerie, hot-spring, or boudoir skins.
  - ZERO DokiDoki size charts; all transparent official PNGs cleanly composited onto `#F2F4F8`
    so zero alpha-glitch stripes ever appear in reference sheets or flagged sculpt crops.
  - ZERO Tripo 3D. ZERO `refine_to_length()` flat-face subdivision padding!
  - Every bespoke Hero STL (`H01`–`H04`) clears `tris >= 2,000`, `uniq_normals >= 600`,
    and `tris/facet <= 10.0` via genuine multi-tiered 3D sculpted geometry.
  - Automated all-pairs 20-shipgirl (`C001`–`C020`) distinctness audit:
      * Exact `0.5 mm` filled-triangle XY IoU across `0°/90°/180°/270°` + 3,000-pt XYZ-centered Chamfer
      * 0 Batch-2 violations (`IoU >= 0.78`, or curved `IoU >= 0.74 & Chamfer < 4.0 mm`), `upward_z0_area == 0.0`
      * 0 unflagged cross-character STL SHA-256 duplicates across all 20 shipgirls!

Batch 2 Roster (`C011`–`C020` — 77 Unique STLs, 40 Bespoke Heroes, 17 Curved Ergonomic STLs):
  - C011 Musashi               (Sakura Empire — Yamato-Class Default Ceremonial Armor)
  - C012 Friedrich der Grosse  (Iron Blood — Flagship Default Uniform)
  - C013 Aegir                 (Iron Blood — Large Cruiser Default Naval Uniform)
  - C014 Graf Zeppelin         (Iron Blood — Aircraft Carrier Default Naval Coat)
  - C015 Hood                  (Royal Navy — Battlecruiser Default Victorian Naval Uniform)
  - C016 Illustrious           (Royal Navy — Armored Carrier Default Gown)
  - C017 Richelieu             (Iris Libre — Cardinal Battleship Default Uniform)
  - C018 Helena                (Eagle Union — Light Cruiser Default Naval Uniform)
  - C019 Cleveland             (Eagle Union — Light Cruiser Default Naval Cape/Uniform)
  - C020 Nagato                (Sakura Empire — Guardian Fox Flagship Default Ceremonial Attire)

Usage:
  python scripts/mw111_azur_lane_b2_c011_c020.py --pull-refs-only
  python scripts/mw111_azur_lane_b2_c011_c020.py --geom-check
  python scripts/mw111_azur_lane_b2_c011_c020.py [--only C011 C012 ...] [--no-render]
  python scripts/mw111_azur_lane_b2_c011_c020.py --distinctness-check
  python scripts/mw111_azur_lane_b2_c011_c020.py --collage-only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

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
    _beveled_polygon_prism,
    _ensure_ccw,
    _faceted_radial_spike,
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
    build_laurel_leaf_blade,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    _check_flat_rear_mount_cavity,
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
    _hex_bolt_boss,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_click_in_clip_slot,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    clip_flat_back,
    export_verified_stl,
    make_beveled_frame_ring,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    manifold_from_verts_tris,
    mirror_x_union,
    union_all,
)
from mw99_hero_sculpt_engine import (
    apply_mw99_dome_wrap,
    build_closed_ring_ribbon_mm,
    build_sculpted_ribbon_mm,
    clip_flat_back_mm,
    export_strict_hero_stl,
    make_beveled_diamond_bezel_mm,
    make_domed_bead_mm,
    make_faceted_diamond_gem_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    mirror_loop_L_to_R,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
    smoothstep,
)

SERIES_CODE = "MW_111"

_STRICT_EXTRA_DENY = [
    "boudoir", "swimsuit", "bikini", "bunny", "bunnysuit", "cheongsam", "qipao",
    "wedding", "bride", "oath", "lingerie", "sheer", "casual", "magical", "maid",
    "party", "dress", "hotspring", "hot spring", "onsen", "race", "race queen",
    "muse", "languid", "moonlight", "beachside", "shining sun", "fleuron", "evergreen",
    "gagaku", "violet moonglow", "sexy", "18+",
]


# ===========================================================================
# 0. Canonical Default Naval Reference Queries (`C011`–`C020`)
# ===========================================================================
def get_mw111_b2_ref_queries() -> list[CharacterRefQuery]:
    """100% Official Default Naval Uniform artwork (ZERO alt-skins, ZERO store size charts)."""
    return [
        CharacterRefQuery(
            code="C011",
            slug="Musashi",
            name="IJN Musashi (Sakura Empire Default Ceremonial Armor)",
            search_terms=["__direct_only_musashi__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/217/Default/image.png"),
                ("official_default_nobg", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/305100/painting_n.png"),
            ],
        ),
        CharacterRefQuery(
            code="C012",
            slug="Friedrich_der_Grosse",
            name="KMS Friedrich der Grosse (Iron Blood Flagship Default)",
            search_terms=["__direct_only_friedrich__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/Plan011/Default/image.png"),
                ("official_default_hd", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/499020/painting.png"),
            ],
        ),
        CharacterRefQuery(
            code="C013",
            slug="Agir",
            name="KMS Aegir (Iron Blood Large Cruiser Default)",
            search_terms=["__direct_only_agir__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/Plan020/Default/image.png"),
                ("official_default_nobg", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/499050/painting_n.png"),
            ],
        ),
        CharacterRefQuery(
            code="C014",
            slug="Graf_Zeppelin",
            name="KMS Graf Zeppelin (Iron Blood Aircraft Carrier Default)",
            search_terms=["__direct_only_graf_zeppelin__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/252/Default/image.png"),
                ("official_default_hd", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/407010/painting.png"),
            ],
        ),
        CharacterRefQuery(
            code="C015",
            slug="Hood",
            name="HMS Hood (Royal Navy Battlecruiser Default)",
            search_terms=["__direct_only_hood__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/129/Default/image.png"),
                ("official_original_art", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/129/Original_Art/image.png"),
            ],
        ),
        CharacterRefQuery(
            code="C016",
            slug="Illustrious",
            name="HMS Illustrious (Royal Navy Armored Carrier Default)",
            search_terms=["__direct_only_illustrious__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/145/Default/image.png"),
                ("official_default_hd", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/207030/painting.png"),
            ],
        ),
        CharacterRefQuery(
            code="C017",
            slug="Richelieu",
            name="FFNF Richelieu (Iris Libre Cardinal Battleship Default)",
            search_terms=["__direct_only_richelieu__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/453/Default/image.png"),
                ("official_default_hd", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/805010/painting.png"),
            ],
        ),
        CharacterRefQuery(
            code="C018",
            slug="Helena",
            name="USS Helena CL-50 (Eagle Union Light Cruiser Default)",
            search_terms=["__direct_only_helena__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/033/Default/image.png"),
                ("official_retrofit_naval", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/033/Retrofit/image.png"),
            ],
        ),
        CharacterRefQuery(
            code="C019",
            slug="Cleveland",
            name="USS Cleveland CL-55 (Eagle Union Light Cruiser Default)",
            search_terms=["__direct_only_cleveland__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/037/Default/image.png"),
                ("official_default_hd", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/102090/painting.png"),
            ],
        ),
        CharacterRefQuery(
            code="C020",
            slug="Nagato",
            name="IJN Nagato (Sakura Empire Guardian Fox Flagship Default)",
            search_terms=["__direct_only_nagato__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/212/Default/image.png"),
                ("official_original_art", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/212/Original_Art/image.png"),
            ],
        ),
    ]


def _composite_clean_rgb(img_path: Path, bg_rgb: tuple[int, int, int] = (242, 244, 248)) -> Image.Image:
    """Safely alpha-composite transparent PNGs onto clean `#F2F4F8` so ZERO alpha-glitch stripes occur."""
    raw_im = Image.open(img_path)
    if raw_im.mode in ("RGBA", "LA", "PA") or "transparency" in raw_im.info:
        rgba = raw_im.convert("RGBA")
        bg = Image.new("RGB", rgba.size, bg_rgb)
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    return raw_im.convert("RGB")


def pull_refs_and_build_clean_proof(only_codes: set[str] | None = None) -> dict[str, dict]:
    """Pull C011-C020 canonical Default Naval Uniform refs, flatten RGBA->#F2F4F8 RGB, and build 1280px proof sheet."""
    queries = get_mw111_b2_ref_queries()
    if only_codes:
        queries = [q for q in queries if q.code in only_codes]

    proof_out = Path(tempfile.gettempdir()) / "mw111_b2_refs_proof.png"
    res = pull_series_references(SERIES_CODE, queries, proof_out=proof_out, max_imgs_per_char=4)
    series_root = get_series_root(SERIES_CODE)

    tiles: list[tuple[str, Path]] = []
    for q in queries:
        r = res.get(q.code, {})
        if r.get("status") != "FOUND":
            continue
        ref_dir = series_root / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos"
        src_json_p = ref_dir / "reference_sources.json"
        src_meta = json.loads(src_json_p.read_text(encoding="utf-8")) if src_json_p.exists() else None

        for sm in r.get("images", []):
            fp = ref_dir / sm["file"]
            if not fp.exists():
                continue
            with Image.open(fp) as im_chk:
                has_alpha = im_chk.mode in ("RGBA", "LA", "PA") or "transparency" in im_chk.info
            if has_alpha:
                clean_im = _composite_clean_rgb(fp)
                clean_im.save(fp, format="PNG", optimize=True)
                new_bytes = fp.read_bytes()
                sm["kb"] = round(len(new_bytes) / 1024.0, 1)
                sm["sha256"] = hashlib.sha256(new_bytes).hexdigest()
                if src_meta:
                    for img_e in src_meta.get("images", []):
                        if img_e.get("file") == sm["file"]:
                            img_e["kb"] = sm["kb"]
                            img_e["sha256"] = sm["sha256"]

        if src_meta is not None:
            atomic_write_text(src_json_p, json.dumps(src_meta, indent=2))

        for sm in r.get("images", [])[:2]:
            tiles.append((f"{q.code} {q.slug} | {sm['w']}x{sm['h']}", ref_dir / sm["file"]))

    if tiles:
        cols, tw, th, hdr = 4, 320, 320, 42
        rows = (len(tiles) + cols - 1) // cols
        canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (22, 24, 30))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(34, 38, 54))
        n_ok = sum(1 for r in res.values() if r["status"] == "FOUND")
        draw.text(
            (12, 12),
            f"MW_111 Azur Lane Batch 2 (C011-C020) Default Naval Uniforms | {n_ok}/{len(queries)} Verified",
            fill=(255, 232, 128),
        )
        for i, (lbl, imp) in enumerate(tiles):
            rr, cc = divmod(i, cols)
            im = _composite_clean_rgb(imp)
            im.thumbnail((tw - 10, th - 26), Image.Resampling.LANCZOS)
            x0, y0 = cc * tw, hdr + rr * th
            draw.rectangle([x0 + 3, y0 + 21, x0 + tw - 4, y0 + th - 4], fill=(242, 244, 248))
            canvas.paste(im, (x0 + (tw - im.width) // 2, y0 + 22 + (th - 26 - im.height) // 2))
            draw.text((x0 + 6, y0 + 4), lbl[:44], fill=(255, 232, 120))
        canvas.save(proof_out, quality=90)
        print(f"  [CLEAN PROOF] 1280px #F2F4F8-composited ref sheet saved: {proof_out}", flush=True)

    return res


# ===========================================================================
# 1. Museum-Grade Faction & Naval Sculpting Primitives (Zero Flat Padding!)
# ===========================================================================
def _ground(m: mf.Manifold) -> mf.Manifold:
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def _enforce_exact_x_symmetry(m: mf.Manifold) -> mf.Manifold:
    """Center a symmetrically-built manifold cleanly at X=0 without introducing an X=0 knife-cut seam."""
    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    return m.translate([-cx, 0.0, 0.0]) if abs(cx) > 1e-4 else m


def _subdivide_fixed(poly: np.ndarray, steps_per_edge: int = 6) -> np.ndarray:
    """Subdivide each polygon edge into exactly `steps_per_edge` segments so inner & outer rings have identical N."""
    arr = np.asarray(poly, dtype=np.float64)
    n = len(arr)
    out = []
    for i in range(n):
        p0, p1 = arr[i], arr[(i + 1) % n]
        for k in range(steps_per_edge):
            t = k / float(steps_per_edge)
            out.append((1.0 - t) * p0 + t * p1)
    return np.asarray(out, dtype=np.float64)


def _wrap_with_safe_bridges(
    m_flat: mf.Manifold,
    r_horiz: float,
    r_vert: float | None,
    bridges: list[tuple[float, float, float, float, float, str]],
    max_edge_mm: float = 2.0,
) -> mf.Manifold:
    """Wrap flat solid onto 1- or 2-axis curvature with clean underside bridges (1.6mm embed -> 0 poke-through!)."""
    brs = [
        _make_clean_underside_bridge(cx, cy, tun_w=tw, tun_h=th, length=ln, axis=ax, base_embed=1.6)
        for (cx, cy, tw, th, ln, ax) in bridges
    ]
    combined = union_all([m_flat] + brs) if brs else m_flat
    return apply_mw99_dome_wrap(combined, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=max_edge_mm)


def _apply_hair_clip_slot(m: mf.Manifold, cx: float = 0.0, cy: float = 0.0, wide: bool = True, axis: str = "x") -> mf.Manifold:
    """Dead-flat Z=0 hidden MW_66 rear hair-clip / alligator-clip pass-through tunnel."""
    return apply_recessed_stitch_tunnel(
        m,
        cx=cx,
        cy=cy,
        bar_width=5.8 if wide else 4.2,
        bar_thick=1.25,
        tunnel_w=9.8 if wide else 7.2,
        tunnel_h=2.05,
        pocket_len=3.2,
        axis=axis,
    )


def _offset_centerline_ribbon(
    mid_pts: np.ndarray,
    hw_arr: np.ndarray | float,
    profile_fn,
    n_s: int = 56,
    n_u: int = 18,
    z_base: float = -0.8,
    name: str = "c_ribbon",
) -> mf.Manifold:
    """Build a continuous C^2 sculpted ribbon from a 2D centerline array + half-width array."""
    pts = np.asarray(mid_pts, dtype=np.float64)
    n = len(pts)
    hws = np.full(n, float(hw_arr)) if np.ndim(hw_arr) == 0 else np.asarray(hw_arr, dtype=np.float64)
    L_pts, R_pts = [], []
    for i in range(n):
        p0 = pts[max(0, i - 1)]
        p1 = pts[min(n - 1, i + 1)]
        d = p1 - p0
        ln = max(float(np.hypot(d[0], d[1])), 1e-6)
        nx, ny = -d[1] / ln, d[0] / ln
        L_pts.append([pts[i, 0] - hws[i] * nx, pts[i, 1] - hws[i] * ny])
        R_pts.append([pts[i, 0] + hws[i] * nx, pts[i, 1] + hws[i] * ny])
    return build_sculpted_ribbon_mm(L_pts, R_pts, profile_fn, n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=0.9, name=name)


def _sculpt_crowned_plaque(
    poly_xy: np.ndarray,
    z_base: float = 0.0,
    z_edge: float = 3.8,
    z_crown: float = 5.2,
    n_rings: int = 6,
    name: str = "crowned_plaque",
) -> mf.Manifold:
    """Gently crowned multi-ring domed backing plaque (zero flat-facet inflation, naturally curved normals!)."""
    poly = _ensure_ccw(np.asarray(poly_xy, dtype=np.float64))
    c = np.mean(poly, axis=0)
    rings_xy = [c + 1.008 * (poly - c), poly]
    rings_z = [z_base, z_edge]
    for k in range(1, n_rings):
        frac = k / float(n_rings)
        sc = 1.0 - 0.88 * frac
        rings_xy.append(c + sc * (poly - c))
        rings_z.append(z_edge + (z_crown - z_edge) * math.sin(frac * math.pi * 0.5))
    return make_prism_from_rings(
        rings_xy, rings_z,
        close_top_pt=[float(c[0]), float(c[1]), z_crown],
        close_bot_pt=[float(c[0]), float(c[1]), z_base],
        name=name,
    )


def _sculpt_oval_ring(
    cx: float, cy: float,
    rx_in: float, ry_in: float,
    rx_out: float, ry_out: float,
    z_foot: float = 2.0, z_rim: float = 8.4, z_floor: float = 5.8,
    n_seg: int = 72, n_u: int = 20, fluted: bool = True,
    rope_waves: int = 0, name: str = "oval_ring",
) -> mf.Manifold:
    """Seamless closed fluted, keeled, or braided-rope oval/circular ring."""
    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    in_pts = np.column_stack([cx + rx_in * np.cos(ang), cy + ry_in * np.sin(ang)])
    out_pts = np.column_stack([cx + rx_out * np.cos(ang), cy + ry_out * np.sin(ang)])
    if rope_waves > 0:
        prof = prof_baroque_keel(
            z_foot=z_foot,
            z_peak_fn=lambda s: z_rim + 0.65 * math.sin(s * rope_waves * 2.0 * math.pi),
            ridge_u=lambda s: 0.50 + 0.16 * math.cos(s * rope_waves * 2.0 * math.pi),
            sharpness=0.35,
        )
    elif fluted:
        prof = prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_rim, z_rim_out=z_rim + 0.25, z_floor=z_floor)
    else:
        prof = prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_rim, sharpness=0.52)
    return clip_flat_back_mm(build_closed_ring_ribbon_mm(in_pts, out_pts, prof, n_u=n_u, z_base=-1.0, name=name))


def _sculpt_chrysanthemum_boss(
    cx: float = 0.0, cy: float = 0.0,
    outer_r: float = 24.0, n_petals: int = 16,
    z_base: float = 2.0, z_peak: float = 10.6,
) -> mf.Manifold:
    """Yamato-Class Imperial 16-Petal Double-Tiered Chrysanthemum (Kikumon) sculpted from C^2 petals."""
    parts: list[mf.Manifold] = []
    sc = outer_r / 24.0
    # Outer ring of 16 rounded concave-fluted chrysanthemum petals
    p_L = np.array([[-1.1 * sc, 4.0 * sc], [-2.2 * sc, 11.5 * sc], [-2.5 * sc, 18.5 * sc], [-1.7 * sc, 23.0 * sc], [-0.45 * sc, 24.4 * sc]])
    p_R = np.column_stack([-p_L[:, 0], p_L[:, 1]])
    outer_petal = build_sculpted_ribbon_mm(
        p_L, p_R,
        prof_baroque_keel(z_foot=z_base + 1.6, z_peak_fn=lambda s: z_peak - 1.4 - 0.8 * (s ** 2), sharpness=0.32),
        n_s=22, n_u=14, z_base=z_base - 0.6, min_tip_w_mm=0.8, name="kiku_outer",
    )
    # Inner offset tier of 16 shorter proud petals
    ip_L = np.array([[-0.9 * sc, 3.0 * sc], [-1.7 * sc, 8.8 * sc], [-1.9 * sc, 13.8 * sc], [-0.45 * sc, 16.2 * sc]])
    ip_R = np.column_stack([-ip_L[:, 0], ip_L[:, 1]])
    inner_petal = build_sculpted_ribbon_mm(
        ip_L, ip_R,
        prof_baroque_keel(z_foot=z_base + 2.2, z_peak_fn=lambda s: z_peak - 0.5 - 0.5 * s, sharpness=0.45),
        n_s=18, n_u=12, z_base=z_base - 0.6, min_tip_w_mm=0.7, name="kiku_inner",
    )
    for k in range(n_petals):
        a0 = k * (360.0 / n_petals)
        a1 = a0 + 180.0 / n_petals
        parts.append(outer_petal.rotate([0.0, 0.0, a0]))
        parts.append(inner_petal.rotate([0.0, 0.0, a1]))
    # Central domed royal seed boss + beaded stamen collar
    parts.append(make_domed_bead_mm(0.0, 0.0, 5.8 * sc, 5.8 * sc, z_base=z_base, z_foot=z_base + 2.4, z_peak=z_peak + 0.6, n_ang=32, n_rad=10))
    return union_all(parts).translate([cx, cy, 0.0])


def _sculpt_sakura_blossom(
    cx: float = 0.0, cy: float = 0.0,
    outer_r: float = 20.0, z_base: float = 1.5, z_peak: float = 9.4,
    rot_deg: float = 0.0,
) -> mf.Manifold:
    """Authentic Sakura Empire 5-petal notched cherry blossom with sculpted twin petal lobes & stamen beads."""
    sc = outer_r / 20.0
    # Build one right-half petal lobe curving out to the characteristic apical sakura cleft, mirror across X=0
    lobe_in = np.array([[0.35 * sc, 2.2 * sc], [1.2 * sc, 7.5 * sc], [1.9 * sc, 13.5 * sc], [0.8 * sc, 17.6 * sc]])
    lobe_out = np.array([[2.6 * sc, 3.0 * sc], [6.6 * sc, 9.2 * sc], [7.8 * sc, 15.8 * sc], [3.6 * sc, 19.8 * sc]])
    lobe_r = build_sculpted_ribbon_mm(
        lobe_in, lobe_out,
        prof_acanthus_blade(z_foot_L=z_base + 1.8, z_foot_R=z_base + 1.5, z_peak_fn=lambda s: z_peak - 0.6 - 1.2 * (s - 0.45) ** 2, ridge_u=0.58),
        n_s=24, n_u=14, z_base=z_base - 0.6, min_tip_w_mm=0.9, name="sakura_lobe",
    )
    petal = mirror_x_union(lobe_r)
    parts = [petal.rotate([0.0, 0.0, rot_deg + k * 72.0]) for k in range(5)]
    parts.append(make_domed_bead_mm(0.0, 0.0, 3.6 * sc, 3.6 * sc, z_base=z_base, z_foot=z_base + 2.5, z_peak=z_peak + 0.9, n_ang=28, n_rad=8))
    for k in range(5):
        ang = math.radians(rot_deg + 36.0 + k * 72.0)
        parts.append(make_domed_bead_mm(5.4 * sc * math.cos(ang), 5.4 * sc * math.sin(ang), 1.55 * sc, 1.55 * sc, z_base=z_base, z_foot=z_base + 2.4, z_peak=z_peak + 0.3, n_ang=18, n_rad=6))
    return union_all(parts).translate([cx, cy, 0.0])


def _sculpt_tudor_rose(
    cx: float = 0.0, cy: float = 0.0,
    outer_r: float = 22.0, z_base: float = 2.0, z_peak: float = 10.6,
) -> mf.Manifold:
    """Royal Navy 10-petal double-tiered Victorian Tudor Rose (5 broad outer + 5 curled inner petals + sepal barbs)."""
    sc = outer_r / 22.0
    parts: list[mf.Manifold] = []
    # Broad cupped outer petal using C^2 ribbon across petal arc
    t = np.linspace(-1.0, 1.0, 9)
    p_in = np.column_stack([8.2 * sc * np.sin(t * 0.55), 8.2 * sc * np.cos(t * 0.55)])
    p_out = np.column_stack([21.6 * sc * np.sin(t * 0.60), (21.4 + 1.2 * np.cos(t * math.pi)) * sc * np.cos(t * 0.55)])
    outer_p = build_sculpted_ribbon_mm(
        p_in, p_out,
        prof_concave_fluted_band(z_foot=z_base + 1.8, z_rim_in=z_peak - 2.6, z_rim_out=z_peak - 1.0, z_floor=z_peak - 3.6),
        n_s=26, n_u=16, z_base=z_base - 0.6, name="tudor_outer",
    )
    # Inner curled Tudor rose petal (offset 36 deg)
    ip_in = np.column_stack([4.2 * sc * np.sin(t * 0.55), 4.2 * sc * np.cos(t * 0.55)])
    ip_out = np.column_stack([13.2 * sc * np.sin(t * 0.58), 13.6 * sc * np.cos(t * 0.52)])
    inner_p = build_sculpted_ribbon_mm(
        ip_in, ip_out,
        prof_concave_fluted_band(z_foot=z_base + 2.2, z_rim_in=z_peak - 1.6, z_rim_out=z_peak + 0.1, z_floor=z_peak - 2.4),
        n_s=22, n_u=14, z_base=z_base - 0.6, name="tudor_inner",
    )
    # Sharp Tudor green sepal barb protruding between outer petals
    sep_L = np.array([[-2.2 * sc, 13.0 * sc], [-1.3 * sc, 18.8 * sc], [-0.35 * sc, 23.8 * sc]])
    sep_R = np.column_stack([-sep_L[:, 0], sep_L[:, 1]])
    sepal = build_sculpted_ribbon_mm(
        sep_L, sep_R, prof_baroque_keel(z_foot=z_base + 1.4, z_peak_fn=z_peak - 2.2, sharpness=0.72),
        n_s=16, n_u=10, z_base=z_base - 0.6, min_tip_w_mm=0.7, name="tudor_sepal",
    )
    for k in range(5):
        parts.append(outer_p.rotate([0.0, 0.0, k * 72.0]))
        parts.append(inner_p.rotate([0.0, 0.0, 36.0 + k * 72.0]))
        parts.append(sepal.rotate([0.0, 0.0, 36.0 + k * 72.0]))
    parts.append(make_domed_bead_mm(0.0, 0.0, 4.8 * sc, 4.8 * sc, z_base=z_base, z_foot=z_base + 2.6, z_peak=z_peak + 0.9, n_ang=28, n_rad=8))
    return union_all(parts).translate([cx, cy, 0.0])


def _sculpt_fleur_de_lis(
    cx: float = 0.0, cy: float = 0.0,
    height_mm: float = 52.0, z_base: float = 0.0, z_peak: float = 10.2,
) -> mf.Manifold:
    """Iris Libre regal French Fleur-de-Lis with tall central lance, curling C^2 side petals & waist band."""
    sc = height_mm / 52.0
    parts: list[mf.Manifold] = []
    # Tall central spearhead petal
    c_L = np.array([
        [-2.8 * sc, -12.0 * sc], [-4.8 * sc, -2.0 * sc], [-6.8 * sc, 10.5 * sc],
        [-5.2 * sc, 21.0 * sc], [-2.2 * sc, 28.5 * sc], [-0.45 * sc, 33.0 * sc],
    ])
    c_R = np.column_stack([-c_L[:, 0], c_L[:, 1]])
    parts.append(
        build_sculpted_ribbon_mm(
            c_L, c_R,
            prof_baroque_keel(z_foot=z_base + 1.8, z_peak_fn=lambda s: z_peak - 0.8 * (s ** 2), sharpness=0.68),
            n_s=44, n_u=18, z_base=z_base - 0.6, min_tip_w_mm=0.9, name="fdl_center",
        )
    )
    # Outwardly curling side petal (right side, mirrored across X=0)
    s_mid = np.array([
        [2.2 * sc, -9.0 * sc], [8.5 * sc, -2.5 * sc], [16.0 * sc, 7.0 * sc],
        [19.2 * sc, 15.0 * sc], [15.8 * sc, 19.5 * sc], [10.8 * sc, 16.8 * sc],
    ])
    s_hw = np.array([2.6, 3.8, 4.4, 3.6, 2.2, 1.1]) * sc
    side_r = _offset_centerline_ribbon(
        s_mid, s_hw,
        prof_acanthus_blade(z_foot_L=z_base + 1.6, z_foot_R=z_base + 1.8, z_peak_fn=z_peak - 0.8, ridge_u=0.45),
        n_s=42, n_u=16, z_base=z_base - 0.6, name="fdl_side",
    )
    # Lower flared tripod root spur (right side, mirrored)
    b_mid = np.array([[1.8 * sc, -9.0 * sc], [6.8 * sc, -14.5 * sc], [11.2 * sc, -19.0 * sc]])
    b_hw = np.array([2.4, 2.8, 1.1]) * sc
    bot_r = _offset_centerline_ribbon(
        b_mid, b_hw, prof_baroque_keel(z_foot=z_base + 1.6, z_peak_fn=z_peak - 1.4, sharpness=0.60),
        n_s=24, n_u=14, z_base=z_base - 0.6, name="fdl_bot",
    )
    parts.append(mirror_x_union(side_r + bot_r))
    # Lower central root drop
    cb_L = np.array([[-3.2 * sc, -9.0 * sc], [-2.5 * sc, -15.5 * sc], [-0.45 * sc, -21.0 * sc]])
    cb_R = np.column_stack([-cb_L[:, 0], cb_L[:, 1]])
    parts.append(
        build_sculpted_ribbon_mm(
            cb_L, cb_R, prof_baroque_keel(z_foot=z_base + 1.6, z_peak_fn=z_peak - 1.2, sharpness=0.65),
            n_s=24, n_u=14, z_base=z_base - 0.6, min_tip_w_mm=0.9, name="fdl_root",
        )
    )
    # Horizontal sculpted tie-band across waist
    t_L = np.array([[-11.5 * sc, -11.2 * sc], [0.0, -11.8 * sc], [11.5 * sc, -11.2 * sc]])
    t_R = np.array([[-11.5 * sc, -6.4 * sc], [0.0, -5.8 * sc], [11.5 * sc, -6.4 * sc]])
    parts.append(
        build_sculpted_ribbon_mm(
            t_L, t_R, prof_concave_fluted_band(z_foot=z_base + 2.0, z_rim_in=z_peak + 0.4, z_rim_out=z_peak + 0.4, z_floor=z_peak - 1.5),
            n_s=32, n_u=16, z_base=z_base - 0.6, name="fdl_tie",
        )
    )
    return clip_flat_back(union_all(parts), z_min=z_base).translate([cx, cy, 0.0])


def _sculpt_iron_cross_pattee(
    cx: float = 0.0, cy: float = 0.0,
    size_mm: float = 52.0, z_base: float = 0.0, z_rim: float = 9.4, z_field: float = 6.2,
    notched_tips: bool = True,
) -> mf.Manifold:
    """Iron Blood concave-flared Gothic Pattée Iron Cross with twin stepped beveled silver border lips."""
    R = 0.5 * float(size_mm)
    s_pts = np.linspace(0.0, 1.0, 8)
    # Concave flare from waist 0.19*R to wide outer cross edge 0.48*R
    hw_out = R * (0.19 + 0.29 * (s_pts ** 1.55))
    y_arm = R * (0.04 + 0.96 * s_pts)
    L_arm = np.column_stack([-hw_out, y_arm])
    R_arm = np.column_stack([hw_out, y_arm])
    arm = build_sculpted_ribbon_mm(
        L_arm, R_arm,
        prof_concave_fluted_band(
            z_foot=z_base + 1.8,
            z_rim_in=z_rim,
            z_rim_out=z_rim,
            z_floor=z_field,
        ),
        n_s=36, n_u=20, z_base=z_base - 0.6, name="pattee_arm",
    )
    # Proud outer lip rim bar at tip of each arm (gives genuine crisp V-groove framing!)
    tip_L = np.array([[-hw_out[-1], R * 0.87], [0.0, R * (0.83 if notched_tips else 0.88)], [hw_out[-1], R * 0.87]])
    tip_R = np.array([[-hw_out[-1] * 1.02, R * 1.01], [0.0, R * (0.94 if notched_tips else 1.02)], [hw_out[-1] * 1.02, R * 1.01]])
    tip_bar = build_sculpted_ribbon_mm(
        tip_L, tip_R, prof_baroque_keel(z_foot=z_base + 1.8, z_peak_fn=z_rim + 0.35, sharpness=0.62),
        n_s=28, n_u=14, z_base=z_base - 0.6, name="pattee_tip",
    )
    arm_full = arm + tip_bar
    parts = [arm_full.rotate([0.0, 0.0, deg]) for deg in (0.0, 90.0, 180.0, 270.0)]
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 0.26 * R, 0.26 * R, 0.20 * R, 0.20 * R, 0.14 * R, 0.14 * R,
                                               z_base=z_base, z_skirt=z_base + 2.5, z_ridge=z_rim + 0.4, z_groove=z_field - 0.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.12 * R, 0.12 * R, z_base=z_field - 0.8, z_girdle=z_rim - 0.4, z_apex=z_rim + 1.6))
    return clip_flat_back(union_all(parts), z_min=z_base).translate([cx, cy, 0.0])


def _sculpt_admiralty_anchor(
    cx: float = 0.0, cy: float = 0.0,
    height_mm: float = 48.0, z_base: float = 0.0, z_peak: float = 9.0,
    with_rope: bool = True,
) -> mf.Manifold:
    """Admiralty fouled anchor built from C^2 ribbons, diamond palm flukes, domed stock balls & hawser rope."""
    sc = height_mm / 48.0
    parts: list[mf.Manifold] = []
    # Vertical shank
    sh_L = np.array([[-1.9 * sc, 16.8 * sc], [-2.2 * sc, 4.0 * sc], [-2.8 * sc, -11.0 * sc], [-3.4 * sc, -19.2 * sc], [-0.5 * sc, -23.4 * sc]])
    sh_R = np.column_stack([-sh_L[:, 0], sh_L[:, 1]])
    parts.append(build_sculpted_ribbon_mm(
        sh_L, sh_R, prof_baroque_keel(z_foot=z_base + 1.8, z_peak_fn=z_peak, sharpness=0.62),
        n_s=38, n_u=16, z_base=z_base - 0.6, min_tip_w_mm=1.0, name="adm_shank",
    ))
    # Swept anchor fluke arms + spade tips
    t_arr = np.linspace(0.0, 1.0, 9)
    f_in, f_out = [], []
    for t in t_arr:
        ang = math.radians(-90.0 + t * 124.0)
        rc = (14.4 + 2.0 * math.sin(t * math.pi)) * sc
        hw = (2.9 - 1.2 * t) * sc
        f_in.append([(rc - hw) * math.cos(ang), -5.6 * sc + (rc - hw) * math.sin(ang)])
        f_out.append([(rc + hw) * math.cos(ang), -5.6 * sc + (rc + hw) * math.sin(ang)])
    fl_r = build_sculpted_ribbon_mm(
        f_in, f_out, prof_baroque_keel(z_foot=z_base + 1.8, z_peak_fn=z_peak - 0.3, sharpness=0.62),
        n_s=40, n_u=16, z_base=z_base - 0.6, min_tip_w_mm=1.0, name="adm_fluke",
    )
    tx = 14.4 * sc * math.cos(math.radians(34.0))
    ty = -5.6 * sc + 14.4 * sc * math.sin(math.radians(34.0))
    spade_r = make_faceted_diamond_gem_mm(tx, ty, 4.2 * sc, 6.2 * sc, z_base=z_base, z_girdle=z_peak - 2.0, z_apex=z_peak + 0.8, rot_deg=-26.0)
    parts.append(mirror_x_union(fl_r + spade_r))
    # Crossed horizontal stock bar + brass end balls
    st_L = np.array([[-13.2 * sc, 9.2 * sc], [0.0, 8.6 * sc], [13.2 * sc, 9.2 * sc]])
    st_R = np.array([[-13.2 * sc, 13.2 * sc], [0.0, 13.6 * sc], [13.2 * sc, 13.2 * sc]])
    parts.append(build_sculpted_ribbon_mm(
        st_L, st_R, prof_baroque_keel(z_foot=z_base + 1.8, z_peak_fn=z_peak - 0.4, sharpness=0.52),
        n_s=32, n_u=14, z_base=z_base - 0.6, name="adm_stock",
    ))
    parts.append(mirror_x_union(make_domed_bead_mm(14.2 * sc, 11.2 * sc, 2.7 * sc, 2.7 * sc, z_base=z_base, z_foot=z_base + 2.2, z_peak=z_peak + 0.6, n_ang=22, n_rad=7)))
    parts.append(_sculpt_oval_ring(0.0, 20.2 * sc, 2.5 * sc, 2.5 * sc, 5.4 * sc, 5.4 * sc, z_foot=z_base + 1.6, z_rim=z_peak - 0.3, n_seg=36, n_u=14, fluted=False))
    parts.append(make_domed_bead_mm(0.0, 11.2 * sc, 3.5 * sc, 3.5 * sc, z_base=z_base, z_foot=z_base + 2.2, z_peak=z_peak + 0.9, n_ang=24, n_rad=8))
    parts.append(make_domed_bead_mm(0.0, -18.5 * sc, 4.0 * sc, 4.0 * sc, z_base=z_base, z_foot=z_base + 2.2, z_peak=z_peak + 0.8, n_ang=24, n_rad=8))
    if with_rope:
        rp_mid = np.array([[5.0 * sc, 18.0 * sc], [10.4 * sc, 11.8 * sc], [6.6 * sc, 4.2 * sc], [-6.6 * sc, -1.8 * sc], [-8.4 * sc, -9.8 * sc], [-2.8 * sc, -15.6 * sc]])
        parts.append(_offset_centerline_ribbon(
            rp_mid, 1.65 * sc,
            prof_baroque_keel(z_foot=z_base + 2.0, z_peak_fn=lambda s: z_peak + 0.8 + 0.45 * math.sin(s * 16.0 * math.pi), sharpness=0.25),
            n_s=48, n_u=14, z_base=z_base - 0.6, name="adm_rope",
        ))
    return clip_flat_back(union_all(parts), z_min=z_base).translate([cx, cy, 0.0])


def _sculpt_feather_blade(
    length: float = 46.0, width: float = 12.0, curve_x: float = 9.0,
    z_foot: float = 1.8, z_peak: float = 8.0, n_s: int = 38, n_u: int = 16,
    name: str = "feather",
) -> mf.Manifold:
    """Swept C^2 sculpted wing feather along +Y (root at 0,0); exact X-symmetric when curve_x == 0."""
    s_ctrl = np.array([0.0, 0.16, 0.36, 0.58, 0.78, 0.92, 1.0])
    is_sym = abs(curve_x) < 1e-4
    cx = curve_x * (s_ctrl ** 1.6)
    w_L = width * np.array([0.18, 0.44, 0.56, 0.54, 0.40, 0.20, 0.05])
    w_R = w_L.copy() if is_sym else (width * np.array([0.16, 0.34, 0.44, 0.42, 0.32, 0.16, 0.05]))
    L_pts = np.column_stack([cx - w_L, s_ctrl * length])
    R_pts = np.column_stack([cx + w_R, s_ctrl * length])
    return build_sculpted_ribbon_mm(
        L_pts, R_pts,
        prof_acanthus_blade(
            z_foot_L=z_foot, z_foot_R=z_foot,
            z_peak_fn=lambda s: z_peak - 1.8 * (s ** 1.7),
            ridge_u=0.50 if is_sym else 0.42,
        ),
        n_s=n_s, n_u=n_u, z_base=-0.8, min_tip_w_mm=0.9, name=name,
    )


def _sculpt_shide_pendant(
    cx: float = 0.0, cy: float = 0.0,
    height_mm: float = 28.0, width_mm: float = 10.5,
    z_base: float = 0.0, z_peak: float = 6.2,
) -> mf.Manifold:
    """Crisp traditional Japanese origami zigzag shide paper-lightning pendant (Sakura Empire)."""
    sc_y = height_mm / 28.0
    sc_x = width_mm / 10.5
    mid = np.array([
        [0.0, 0.0], [3.2 * sc_x, -5.5 * sc_y], [-3.2 * sc_x, -11.5 * sc_y],
        [3.4 * sc_x, -18.0 * sc_y], [-2.8 * sc_x, -24.5 * sc_y], [0.5 * sc_x, -28.0 * sc_y],
    ])
    hw = np.array([2.4, 2.7, 2.9, 3.1, 3.0, 1.5]) * sc_x
    m = _offset_centerline_ribbon(
        mid, hw, prof_baroque_keel(z_foot=z_base + 1.5, z_peak_fn=z_peak, sharpness=0.72),
        n_s=36, n_u=14, z_base=z_base - 0.6, name="shide",
    )
    return clip_flat_back(m, z_min=z_base).translate([cx, cy, 0.0])


# ===========================================================================
# 2. C011 — IJN Musashi (Sakura Empire — Yamato-Class Ceremonial Armor)
# ===========================================================================
def build_c011_h01_imperial_chrysanthemum_lightning_crest() -> mf.Manifold:
    """C011 H01: Imperial 16-petal Chrysanthemum flanked by crisp pierced Japanese kumo thunder-clouds & lightning bolts."""
    parts: list[mf.Manifold] = []
    # Central stepped octagonal lacquered backing core (compact so pierced clouds/bolts define wide silhouette)
    ang = np.linspace(math.pi / 8.0, 2.0 * math.pi + math.pi / 8.0, 8, endpoint=False)
    oct_xy = np.column_stack([27.5 * np.cos(ang), 27.5 * np.sin(ang)])
    parts.append(_sculpt_crowned_plaque(oct_xy, z_base=0.0, z_edge=4.2, z_crown=5.8, n_rings=5, name="c011_h01_core"))
    parts.append(_sculpt_oval_ring(0.0, 0.0, 22.8, 22.8, 27.8, 27.8, z_foot=2.4, z_rim=9.4, z_floor=6.6, n_seg=72, n_u=20, fluted=True))
    # Grand 16-petal Yamato Imperial Chrysanthemum boss
    parts.append(_sculpt_chrysanthemum_boss(0.0, 0.0, outer_r=22.4, n_petals=16, z_base=2.2, z_peak=11.0))

    # Sweeping Japanese kumo thunder-cloud arms built from clean wide-radius arches + true pierced volute rings (0 self-folds!)
    cloud_upper = np.array([
        [20.5, 11.0], [33.5, 18.5], [47.5, 20.5], [58.5, 16.5],
    ])
    cu_hw = np.array([4.0, 4.6, 4.3, 3.2])
    c_up_r = _offset_centerline_ribbon(
        cloud_upper, cu_hw,
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.8, z_rim_out=9.4, z_floor=6.2),
        n_s=44, n_u=18, z_base=-0.8, name="c011_kumo_up",
    )
    # Crisp pierced upper kumo spiral ring cleanly overlapping outer end of upper arch (open Ø8.8mm eye!)
    vol_up_r = _sculpt_oval_ring(
        56.0, 11.0, 4.4, 4.4, 9.2, 9.2,
        z_foot=2.0, z_rim=9.4, z_floor=6.4, n_seg=48, n_u=16, fluted=True, name="c011_vol_up",
    )
    # Clean lower kumo counter-arch + pierced lower volute ring + bridging wave strut (generous >= 4mm clearance between rings!)
    cloud_lower = np.array([
        [20.5, -10.5], [33.0, -16.0], [45.0, -14.5], [51.0, -8.5],
    ])
    cl_hw = np.array([3.8, 4.2, 3.8, 3.0])
    c_lo_r = _offset_centerline_ribbon(
        cloud_lower, cl_hw,
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.6, sharpness=0.52),
        n_s=40, n_u=18, z_base=-0.8, name="c011_kumo_lo",
    )
    vol_lo_r = _sculpt_oval_ring(
        45.5, -7.5, 3.6, 3.6, 7.8, 7.8,
        z_foot=2.0, z_rim=8.8, z_floor=6.0, n_seg=44, n_u=16, fluted=False, name="c011_vol_lo",
    )
    cloud_mid = np.array([[21.5, -1.0], [31.0, -1.5], [40.5, -4.5]])
    c_mid_r = _offset_centerline_ribbon(
        cloud_mid, np.array([3.4, 3.0, 2.8]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=8.4, sharpness=0.55),
        n_s=28, n_u=16, z_base=-0.8, name="c011_kumo_mid",
    )
    # Sharp forked Yamato thunder-lightning bolts: twin cleanly-overlapped straight-tapered blades per bolt (0 spline kinks!)
    bt1 = _offset_centerline_ribbon(
        np.array([[18.0, 17.0], [23.5, 23.0], [29.0, 29.0]]),
        np.array([3.4, 3.0, 2.5]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=9.8, sharpness=0.78), n_s=24, n_u=14, z_base=-0.8, name="c011_bt1",
    )
    bt2 = _offset_centerline_ribbon(
        np.array([[25.0, 27.0], [33.0, 33.8], [41.0, 40.2]]),
        np.array([2.8, 2.2, 0.9]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=9.8, sharpness=0.78), n_s=24, n_u=14, z_base=-0.8, name="c011_bt2",
    )
    bb1 = _offset_centerline_ribbon(
        np.array([[20.5, -16.0], [27.0, -20.8], [33.5, -25.2]]),
        np.array([3.2, 2.8, 2.4]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=9.6, sharpness=0.78), n_s=24, n_u=14, z_base=-0.8, name="c011_bb1",
    )
    bb2 = _offset_centerline_ribbon(
        np.array([[29.0, -23.8], [36.8, -29.6], [44.5, -35.5]]),
        np.array([2.6, 2.1, 0.9]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=9.6, sharpness=0.78), n_s=24, n_u=14, z_base=-0.8, name="c011_bb2",
    )
    # Top & bottom crowning imperial lightning finial prongs
    fin_top = _sculpt_feather_blade(length=22.0, width=9.0, curve_x=0.0, z_foot=2.0, z_peak=9.8, n_s=28, n_u=14).translate([0.0, 22.0, 0.0])
    fin_bot = _sculpt_feather_blade(length=18.0, width=8.4, curve_x=0.0, z_foot=2.0, z_peak=9.2, n_s=24, n_u=14).rotate([0.0, 0.0, 180.0]).translate([0.0, -22.0, 0.0])
    # Domed thunder pearl accents seated cleanly on solid cloud arch crests (keeping open volute windows 100% clear!)
    beads_r = union_all([
        make_domed_bead_mm(46.0, 20.2, 3.2, 3.2, z_base=0.0, z_foot=2.4, z_peak=10.2, n_ang=24, n_rad=8),
        make_domed_bead_mm(34.5, -15.8, 2.8, 2.8, z_base=0.0, z_foot=2.4, z_peak=9.6, n_ang=22, n_rad=7),
    ])
    right_wing = union_all([c_up_r, vol_up_r, c_lo_r, vol_lo_r, c_mid_r, bt1, bt2, bb1, bb2, beads_r])
    parts.extend([mirror_x_union(right_wing), fin_top, fin_bot])

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-15.5, cy=0.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=15.5, cy=0.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c011_h02_samurai_naval_shoulder_lame() -> mf.Manifold:
    """C011 H02 (CURVED): Dramatic winged 4-tier pierced Samurai O-Sode with upturned Yan-cloud horns & odoshi lacing slots."""
    parts: list[mf.Manifold] = []
    s_t = np.linspace(-1.0, 1.0, 15)

    # Tier 0 (TOP): Dramatic sweeping upturned Yan-cloud Samurai dragon-wing crown lame (flares high to X=±80, Y=+56!)
    t0_bot = np.column_stack([78.0 * s_t, 28.0 + 14.0 * (s_t ** 2)])
    t0_top = np.column_stack([82.0 * s_t, 41.0 + 15.5 * (s_t ** 2)])
    parts.append(build_sculpted_ribbon_mm(
        t0_bot, t0_top,
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.8, z_rim_out=9.4, z_floor=6.4),
        n_s=52, n_u=18, z_base=-0.6, name="c011_sode_t0",
    ))
    # Upturned Yan-cloud wing-horn barbs curling cleanly off top outer corners
    horn_r = _offset_centerline_ribbon(
        np.array([[66.0, 44.0], [77.0, 50.0], [85.0, 57.5]]),
        np.array([4.4, 3.6, 1.1]),
        prof_baroque_keel(z_foot=2.2, z_peak_fn=10.0, sharpness=0.72),
        n_s=24, n_u=14, z_base=-0.6, name="c011_sode_horn",
    )
    parts.append(mirror_x_union(horn_r))

    # Tier 1 (UPPER WAIST-PINCHED LAME): Deliberately recessed width (X=±52) carving bold hourglass samurai step + pierced slot above/below!
    t1_bot = np.column_stack([52.0 * s_t, 9.0 + 2.5 * (1.0 - s_t ** 2)])
    t1_top = np.column_stack([54.0 * s_t, 20.5 + 3.0 * (1.0 - s_t ** 2)])
    parts.append(build_sculpted_ribbon_mm(
        t1_bot, t1_top,
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.8, z_rim_out=8.4, z_floor=6.4),
        n_s=44, n_u=16, z_base=-0.6, name="c011_sode_t1",
    ))

    # Tier 2 (LOWER MID LAME): Stepped outward (X=±61) leaving crisp 8-9mm pierced horizontal lacing windows above & below!
    t2_bot = np.column_stack([61.0 * s_t, -12.5 + 2.5 * (1.0 - s_t ** 2)])
    t2_top = np.column_stack([58.0 * s_t, -1.0 + 2.5 * (1.0 - s_t ** 2)])
    parts.append(build_sculpted_ribbon_mm(
        t2_bot, t2_top,
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.0, z_rim_out=8.6, z_floor=6.6),
        n_s=46, n_u=16, z_base=-0.6, name="c011_sode_t2",
    ))

    # Tier 3 (BOTTOM FORKED TWIN-FANG KUSAZURI SKIRT): Sweeps outward to X=±76 with dramatic central V-notch cutout!
    v_notch = np.exp(-((s_t) / 0.23) ** 2)
    t3_bot = np.column_stack([76.0 * s_t, -43.0 + 18.0 * v_notch + 9.0 * (s_t ** 2)])
    t3_top = np.column_stack([70.0 * s_t, -25.0 + 6.5 * v_notch + 5.5 * (s_t ** 2)])
    parts.append(build_sculpted_ribbon_mm(
        t3_bot, t3_top,
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.4, z_rim_out=9.0, z_floor=6.8),
        n_s=52, n_u=18, z_base=-0.6, name="c011_sode_t3",
    ))

    # Vertical braided Japanese odoshi silk-lacing straps bridging across all 3 pierced horizontal slots (creating 6 crisp windows!)
    for bx, bw, y_lo, y_hi in [(26.0, 4.4, -35.0, 38.0), (46.0, 3.8, -32.0, 42.0)]:
        strap_r = build_sculpted_ribbon_mm(
            [[bx - bw, y_lo], [bx - bw, 0.5 * (y_lo + y_hi)], [bx - bw, y_hi]],
            [[bx + bw, y_lo], [bx + bw, 0.5 * (y_lo + y_hi)], [bx + bw, y_hi]],
            prof_baroque_keel(
                z_foot=2.4,
                z_peak_fn=lambda s: 9.4 + 0.55 * math.sin(s * 12.0 * math.pi),
                sharpness=0.42,
            ),
            n_s=44, n_u=14, z_base=-0.6, name="c011_odoshi",
        )
        # Domed silk lacing knot bosses on each tier crossing
        knots_r = union_all([
            make_domed_bead_mm(bx, ky, 3.3, 4.4, z_base=1.8, z_foot=5.4, z_peak=10.8, n_ang=22, n_rad=7)
            for ky in (36.0 if bx < 35 else 39.5, 15.5, -6.0, -31.0)
        ])
        parts.append(mirror_x_union(strap_r + knots_r))

    # Bold central raised Yamato lightning-sakura spine beam uniting all 4 tiers & backing lower strap bridge!
    spine_L = np.array([[-9.5, 42.0], [-12.0, 20.0], [-13.0, -2.0], [-10.5, -24.0], [-3.0, -32.0]])
    spine_R = np.column_stack([-spine_L[:, 0], spine_L[:, 1]])
    parts.append(build_sculpted_ribbon_mm(
        spine_L, spine_R,
        prof_concave_fluted_band(z_foot=2.8, z_rim_in=10.6, z_rim_out=10.6, z_floor=7.8),
        n_s=44, n_u=18, z_base=-0.6, min_tip_w_mm=2.4, name="c011_sode_spine",
    ))
    parts.append(_sculpt_sakura_blossom(0.0, 22.0, outer_r=15.0, z_base=4.2, z_peak=12.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, -9.0, 8.2, 13.0, z_base=4.5, z_girdle=9.8, z_apex=13.2))

    # Bridges seated 100% behind solid horizontal top crown lame (X=±28, Y=36) & solid central spine (X=0, Y=-2)!
    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=96.0, r_vert=155.0,
        bridges=[(-28.0, 36.0, 24.0, 3.2, 10.5, "y"), (28.0, 36.0, 24.0, 3.2, 10.5, "y"), (0.0, -2.0, 22.0, 3.0, 10.5, "x")],
        max_edge_mm=2.2,
    )


def build_c011_h03_sakura_triple_tassel_obi_medallion() -> mf.Manifold:
    """C011 H03: Elongated octagonal Musashi obidome medallion with pierced sakura center & triple hanging bell tassels."""
    parts: list[mf.Manifold] = []
    # Main stepped octagonal outer ring (tall vertical proportions with negative-space pierced corners!)
    ang = np.linspace(math.pi / 8.0, 2.0 * math.pi + math.pi / 8.0, 8, endpoint=False)
    oct_in = np.column_stack([24.5 * np.cos(ang), 18.0 + 27.5 * np.sin(ang)])
    oct_out = np.column_stack([36.0 * np.cos(ang), 18.0 + 40.0 * np.sin(ang)])
    # Smoothly interpolate octagonal stations for high-res fluted ring
    oct_in_sub = _subdivide_fixed(oct_in, 8)
    oct_out_sub = _subdivide_fixed(oct_out, 8)
    parts.append(build_closed_ring_ribbon_mm(
        oct_in_sub, oct_out_sub,
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=9.2, z_rim_out=9.8, z_floor=6.6),
        n_u=20, z_base=-0.8, name="c011_obi_oct",
    ))
    # Central crowned backing hub + high-relief sakura blossom
    hub_poly = np.column_stack([25.5 * np.cos(ang), 18.0 + 28.5 * np.sin(ang)])
    parts.append(_sculpt_crowned_plaque(hub_poly, z_base=0.0, z_edge=4.0, z_crown=5.6, n_rings=5))
    parts.append(_sculpt_sakura_blossom(0.0, 18.0, outer_r=22.5, z_base=2.2, z_peak=11.0, rot_deg=180.0))

    # Side braided Japanese kumihimo obi-cord loops flanking the medallion at Y=18
    loop_r = _sculpt_oval_ring(37.0, 18.0, 5.2, 8.8, 10.2, 15.2, z_foot=2.0, z_rim=9.0, n_seg=44, n_u=16, rope_waves=10)
    parts.append(mirror_x_union(loop_r))

    # Triple hanging sculpted ceremonial bell-cap tassels beneath the octagon (center long, L/R shorter!)
    def _tassel_drop(tx: float, y_top: float, length: float, bell_r: float) -> mf.Manifold:
        t_parts: list[mf.Manifold] = []
        # Braided suspension stem joining octagon cleanly
        st_L = np.array([[tx - 2.6, y_top + 6.0], [tx - 2.2, y_top - 4.0], [tx - 3.0, y_top - 10.0]])
        st_R = np.array([[tx + 2.6, y_top + 6.0], [tx + 2.2, y_top - 4.0], [tx + 3.0, y_top - 10.0]])
        t_parts.append(build_sculpted_ribbon_mm(st_L, st_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=8.2, sharpness=0.45), n_s=22, n_u=14, z_base=-0.6))
        # Domed knot bead above bell cap
        t_parts.append(make_domed_bead_mm(tx, y_top - 10.5, 4.4, 4.4, z_base=0.0, z_foot=2.4, z_peak=9.8, n_ang=24, n_rad=8))
        # Fluted silk tassel bell skirt fanning gracefully downward
        sk_L = np.array([
            [tx - 3.6, y_top - 12.0], [tx - bell_r * 0.72, y_top - 12.0 - 0.35 * length],
            [tx - bell_r, y_top - 12.0 - 0.80 * length], [tx - bell_r * 0.85, y_top - 12.0 - length],
        ])
        sk_R = np.column_stack([2.0 * tx - sk_L[:, 0], sk_L[:, 1]])
        t_parts.append(build_sculpted_ribbon_mm(
            sk_L, sk_R,
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=8.8, z_rim_out=8.8, z_floor=6.4),
            n_s=32, n_u=18, z_base=-0.6, name="tassel_skirt",
        ))
        # Vertical tassel silk cord grooves/ribs along the skirt
        for dx_r in (-0.42 * bell_r, 0.0, 0.42 * bell_r):
            rL = np.array([[tx + dx_r - 1.2, y_top - 13.0], [tx + dx_r * 1.25 - 1.0, y_top - 12.0 - 0.96 * length]])
            rR = np.array([[tx + dx_r + 1.2, y_top - 13.0], [tx + dx_r * 1.25 + 1.0, y_top - 12.0 - 0.96 * length]])
            t_parts.append(build_sculpted_ribbon_mm(rL, rR, prof_baroque_keel(z_foot=3.2, z_peak_fn=9.6, sharpness=0.55), n_s=20, n_u=10, z_base=0.0))
        return union_all(t_parts)

    parts.append(_tassel_drop(0.0, -18.0, length=34.0, bell_r=10.5))
    parts.append(mirror_x_union(_tassel_drop(23.5, -13.0, length=26.0, bell_r=8.2)))
    # Top decorative lotus finial crown
    parts.append(make_faceted_diamond_gem_mm(0.0, 56.0, 7.2, 9.5, z_base=0.0, z_girdle=5.2, z_apex=9.8))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=18.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-16.0, cy=18.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=16.0, cy=18.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c011_h04_fluted_lightning_gauntlet_cuff() -> mf.Manifold:
    """C011 H04 (CURVED): Tapered winged Samurai kote forearm gauntlet with wide scalloped elbow wings & narrow wrist cuff."""
    parts: list[mf.Manifold] = []
    # Dramatic V-tapered Samurai kote armor: wide flared scalloped elbow-guard wings at +Y, sleek narrow wrist cuff at -Y!
    poly = np.array([
        [0.0, 56.0], [-28.0, 48.0], [-66.0, 62.0], [-58.0, 26.0], [-42.0, -4.0],
        [-32.0, -34.0], [-28.0, -56.0], [0.0, -64.0],
        [28.0, -56.0], [32.0, -34.0], [42.0, -4.0], [58.0, 26.0], [66.0, 62.0], [28.0, 48.0],
    ])
    parts.append(_sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.2, z_crown=6.6, n_rings=6))
    poly_in = _offset_polygon_inward(poly, 6.2)
    parts.append(build_closed_ring_ribbon_mm(
        _subdivide_fixed(poly_in, 5), _subdivide_fixed(poly, 5),
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.8, z_rim_out=10.4, z_floor=6.6),
        n_u=18, z_base=-0.6, name="c011_kote_rim",
    ))
    # 3 graduated curved samurai forearm flute arches widening gracefully from wrist up to flared elbow guard!
    s_x = np.linspace(-1.0, 1.0, 11)
    for y_rib, hw_r in [(-38.0, 26.0), (-8.0, 36.0), (24.0, 50.0)]:
        rib_mid = np.column_stack([hw_r * s_x, np.full_like(s_x, y_rib) + 5.0 * (1.0 - s_x ** 2)])
        parts.append(_offset_centerline_ribbon(
            rib_mid, 2.8, prof_baroque_keel(z_foot=3.2, z_peak_fn=10.4, sharpness=0.68),
            n_s=36, n_u=14, z_base=0.0, name="c011_kote_rib",
        ))
    # Twin forked Yamato thunderbolts climbing outward from narrow wrist up into the flared elbow wingtips!
    bolt_r = np.array([[4.0, -50.0], [16.0, -20.0], [10.0, -8.0], [30.0, 20.0], [22.0, 28.0], [54.0, 52.0]])
    parts.append(mirror_x_union(_offset_centerline_ribbon(
        bolt_r, np.array([2.4, 3.0, 2.8, 3.2, 2.8, 1.6]),
        prof_baroque_keel(z_foot=3.6, z_peak_fn=11.6, sharpness=0.78),
        n_s=44, n_u=14, z_base=0.0, name="c011_kote_bolt",
    )))
    # Central Yamato diamond bezel + sakura wrist boss + corner armor rivets
    parts.append(make_beveled_diamond_bezel_mm(0.0, 8.0, 14.0, 21.0, 10.4, 15.8, 7.0, 10.8, z_base=1.8, z_skirt=5.6, z_ridge=11.8, z_groove=7.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 8.0, 6.2, 9.6, z_base=6.8, z_girdle=9.8, z_apex=13.2))
    parts.append(_sculpt_sakura_blossom(0.0, -34.0, outer_r=12.0, z_base=3.0, z_peak=11.4))
    for rx_b, ry_b in [(48.0, 44.0), (34.0, 6.0), (22.0, -44.0)]:
        parts.append(mirror_x_union(make_domed_bead_mm(rx_b, ry_b, 3.4, 3.4, z_base=2.0, z_foot=5.4, z_peak=10.8, n_ang=20, n_rad=7)))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=48.0, r_vert=None,
        bridges=[(-22.0, 18.0, 18.0, 3.0, 11.5, "y"), (22.0, 18.0, 18.0, 3.0, 11.5, "y"), (0.0, -32.0, 20.0, 3.0, 11.5, "x")],
        max_edge_mm=2.2,
    )


def build_c011_p01_thunder_cloud_collar_tip() -> mf.Manifold:
    """C011 P01: Sculpted Japanese kumo thunder-cloud collar corner tip with rear click-in collar pinch-clip slot."""
    poly = np.array([[-16.0, -14.0], [16.0, -14.0], [16.0, 12.0], [0.0, 26.0], [-16.0, 12.0]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    curl = np.array([[-12.0, -10.0], [-10.0, 4.0], [-2.0, 16.0], [8.0, 10.0], [9.5, -2.0], [2.0, -6.5], [-3.0, 0.0]])
    scroll = _offset_centerline_ribbon(curl, np.array([3.2, 3.6, 3.4, 3.0, 2.8, 2.4, 1.8]), prof_baroque_keel(z_foot=3.2, z_peak_fn=8.4, sharpness=0.55), n_s=40, n_u=14, z_base=0.0)
    bead = make_domed_bead_mm(2.0, 2.5, 3.2, 3.2, z_base=1.5, z_foot=4.5, z_peak=8.8, n_ang=22, n_rad=7)
    m = clip_flat_back_mm(union_all([base, scroll, bead]))
    m = apply_click_in_clip_slot(m, cx=0.0, cy=-12.0, tang_w=6.4, tang_h=2.2, slot_depth_y=12.0, z_floor=1.25, open_dir="+y")
    return _ground(m)


def build_c011_p02_yamato_sakura_lacing_stud() -> mf.Manifold:
    """C011 P02: Domed 5-petal sakura-chrysanthemum armor lacing stud with flush Z=0 stitch tunnel."""
    ring = _sculpt_oval_ring(0.0, 0.0, 8.2, 8.2, 12.6, 12.6, z_foot=2.0, z_rim=6.6, z_floor=4.8, n_seg=44, n_u=14, fluted=True)
    ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    core = _sculpt_crowned_plaque(np.column_stack([12.2 * np.cos(ang), 12.2 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.6, n_rings=4)
    fl = _sculpt_sakura_blossom(0.0, 0.0, outer_r=10.6, z_base=2.2, z_peak=7.8)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([core, ring, fl])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c011_p03_obi_cord_bell_aglet() -> mf.Manifold:
    """C011 P03: Fluted temple-bell obi cord tassel finial with top jump-ring eyelet & flush rear stitch tunnel."""
    sk_L = np.array([[-4.8, 12.0], [-6.8, 3.0], [-10.8, -9.0], [-9.2, -16.0]])
    sk_R = np.column_stack([-sk_L[:, 0], sk_L[:, 1]])
    bell = build_sculpted_ribbon_mm(sk_L, sk_R, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=7.6, z_floor=5.4), n_s=28, n_u=16, z_base=-0.6)
    cap = make_domed_bead_mm(0.0, 10.5, 5.4, 5.4, z_base=0.0, z_foot=2.4, z_peak=8.2, n_ang=24, n_rad=7)
    eye = make_jump_ring_eyelet(0.0, 18.2, outer_r=4.2, hole_r=1.85, z_base=0.0, z_top=4.6, bevel=0.7)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([bell, cap, eye])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-3.0, bar_width=3.6, bar_thick=1.4, tunnel_w=2.5, tunnel_h=1.6, pocket_len=3.0, axis="x")
    return _ground(m)


def build_c011_p04_kitsune_hairpin_sakura_fork() -> mf.Manifold:
    """C011 P04: Pierced sakura-blossom decorative hair-fork finial with MW_66 rear hair-clip tunnel."""
    fl = _sculpt_sakura_blossom(0.0, 10.0, outer_r=16.5, z_base=1.2, z_peak=8.8)
    ang = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    back = _sculpt_crowned_plaque(np.column_stack([12.5 * np.cos(ang), 10.0 + 12.5 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.4, n_rings=4)
    # Twin elegant tapered kanzashi prongs extending downward
    pr_r = build_sculpted_ribbon_mm(
        [[3.2, 6.0], [3.6, -10.0], [2.4, -26.0]], [[6.4, 6.0], [6.2, -10.0], [3.6, -26.0]],
        prof_baroque_keel(z_foot=1.4, z_peak_fn=5.8, sharpness=0.55), n_s=24, n_u=12, z_base=-0.5, min_tip_w_mm=1.2,
    )
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([back, fl, mirror_x_union(pr_r)])))
    m = _apply_hair_clip_slot(m, cx=0.0, cy=10.0, wide=True)
    return _ground(m)


# ===========================================================================
# 3. C012 — KMS Friedrich der Grosse (Iron Blood — Flagship Default Uniform)
# ===========================================================================
def build_c012_h01_conductor_gothic_iron_cross_crest() -> mf.Manifold:
    """C012 H01 (CURVED): Towering Iron Blood conductor gothic headpiece with tall Pattée Cross & cathedral wings."""
    parts: list[mf.Manifold] = []
    # Sweeping curved gothic headband base arc
    s_b = np.linspace(-1.0, 1.0, 15)
    L_hb = np.column_stack([76.0 * s_b, -28.0 + 12.0 * (1.0 - s_b ** 2)])
    R_hb = np.column_stack([74.0 * s_b, -12.0 + 16.0 * (1.0 - s_b ** 2)])
    parts.append(build_sculpted_ribbon_mm(
        L_hb, R_hb, prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.8, z_rim_out=9.4, z_floor=6.0),
        n_s=64, n_u=20, z_base=-0.6, name="c012_hb",
    ))
    # Towering central Pattée Iron Cross rising proudly above the brow arch
    parts.append(_sculpt_iron_cross_pattee(0.0, 22.0, size_mm=56.0, z_base=0.0, z_rim=10.4, z_field=6.8, notched_tips=True))
    # Gothic pointed cathedral lancet-arch pillars flanking the cross (mirrored L/R)
    arch_r = np.array([
        [14.0, -14.0], [28.0, -4.0], [42.0, 14.0], [56.0, 32.0], [66.0, 42.0],
    ])
    a_r = _offset_centerline_ribbon(
        arch_r, np.array([4.8, 5.2, 4.8, 3.6, 1.4]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=9.8, ridge_u=0.45),
        n_s=44, n_u=16, z_base=-0.6, name="c012_wing_hi",
    )
    # Secondary inner conductor's treble-scroll rib curving gracefully back into headband
    scr_r = np.array([
        [16.0, 6.0], [31.0, 16.0], [44.0, 12.0], [52.0, -2.0], [64.0, -16.0],
    ])
    s_r = _offset_centerline_ribbon(
        scr_r, np.array([3.6, 4.0, 3.8, 3.6, 2.4]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=9.0, sharpness=0.62),
        n_s=42, n_u=16, z_base=-0.6, name="c012_scroll",
    )
    # Sharp gothic lancet spire at X = ±36
    sp_r = _sculpt_feather_blade(length=34.0, width=10.5, curve_x=6.0, z_foot=2.0, z_peak=9.4, n_s=28, n_u=14).rotate([0.0, 0.0, -18.0]).translate([34.0, -6.0, 0.0])
    # Crimson cabochon beads along brow band
    beads_r = union_all([
        make_domed_bead_mm(24.0, -10.0, 3.8, 3.8, z_base=1.0, z_foot=4.4, z_peak=10.4, n_ang=24, n_rad=8),
        make_domed_bead_mm(50.0, -15.5, 3.2, 3.2, z_base=1.0, z_foot=4.2, z_peak=9.6, n_ang=22, n_rad=7),
    ])
    parts.append(mirror_x_union(a_r + s_r + sp_r + beads_r))
    # Lower brow teardrop diamond drop
    parts.append(make_faceted_diamond_gem_mm(0.0, -24.0, 7.5, 12.0, z_base=0.0, z_girdle=5.4, z_apex=10.4))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=92.0, r_vert=210.0,
        bridges=[(-48.0, -18.0, 10.4, 2.6, 11.0, "y"), (0.0, -8.0, 10.4, 2.6, 11.0, "y"), (48.0, -18.0, 10.4, 2.6, 11.0, "y")],
        max_edge_mm=2.2,
    )


def build_c012_h02_imperial_cape_double_chain_clasp() -> mf.Manifold:
    """C012 H02: Slender towering gothic sword-hilt high-collar cape clasp with scrolled chain horns & pierced lancet tail."""
    parts: list[mf.Manifold] = []
    # Slender gothic sword-hilt / cathedral dagger vertical silhouette (56x124mm — ultra distinct tall narrow profile!)
    core = np.array([
        [0.0, 56.0], [-14.0, 36.0], [-19.0, 18.0], [-14.0, -4.0],
        [-11.0, -34.0], [0.0, -64.0], [11.0, -34.0],
        [14.0, -4.0], [19.0, 18.0], [14.0, 36.0],
    ])
    parts.append(_sculpt_crowned_plaque(core, z_base=0.0, z_edge=4.4, z_crown=6.2, n_rings=5))
    # Lower pierced cathedral lancet frame flanking the pointed dagger tail
    tail_r = np.array([[10.0, -4.0], [18.0, -22.0], [13.0, -44.0], [0.0, -64.0]])
    t_r = _offset_centerline_ribbon(tail_r, np.array([3.6, 3.8, 3.2, 1.8]), prof_concave_fluted_band(z_foot=2.0, z_rim_in=9.6, z_rim_out=9.8, z_floor=6.6), n_s=36, n_u=14, z_base=-0.8)
    # Dramatic swept gothic conductor's baton-guard cross-horns flaring out at Y=+22
    horn_r = np.array([[10.0, 20.0], [26.0, 30.0], [34.0, 44.0], [24.0, 50.0]])
    h_r = _offset_centerline_ribbon(horn_r, np.array([4.4, 4.2, 3.2, 1.4]), prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=10.2, ridge_u=0.45), n_s=36, n_u=14, z_base=-0.8)
    # Dual heavy jump-ring chain anchor lugs fused deeply into shield flanks (1 solid island!)
    lug1 = make_jump_ring_eyelet(20.5, 18.0, outer_r=6.8, hole_r=2.8, z_base=0.0, z_top=6.6, bevel=0.9)
    lug2 = make_jump_ring_eyelet(17.5, -18.0, outer_r=6.0, hole_r=2.4, z_base=0.0, z_top=6.2, bevel=0.9)
    parts.append(mirror_x_union(union_all([t_r, h_r, lug1, lug2])))
    # Tall soaring central cathedral spire + elevated Pattée Iron Cross + crimson diamond
    parts.append(_sculpt_feather_blade(length=30.0, width=9.0, curve_x=0.0, z_foot=2.0, z_peak=10.6, n_s=26, n_u=14).translate([0.0, 36.0, 0.0]))
    parts.append(_sculpt_iron_cross_pattee(0.0, 14.0, size_mm=34.0, z_base=2.2, z_rim=11.0, z_field=7.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, -24.0, 6.5, 14.0, z_base=2.4, z_girdle=7.2, z_apex=11.2))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=10.0, length=28.5, width=5.6, depth=1.85, angle_deg=90.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-26.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c012_h03_skeletal_eagle_corset_centerpiece() -> mf.Manifold:
    """C012 H03: Wide pierced openwork skeletal-eagle / gothic rib-cage corset centerpiece with cathedral waist drop."""
    parts: list[mf.Manifold] = []
    # Tall gothic sternum spine column with pierced lancet waist drop
    st_L = np.array([[-5.0, 44.0], [-11.5, 22.0], [-14.0, 0.0], [-10.5, -24.0], [-5.5, -44.0], [-0.8, -58.0]])
    st_R = np.column_stack([-st_L[:, 0], st_L[:, 1]])
    parts.append(build_sculpted_ribbon_mm(
        st_L, st_R, prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.8, z_rim_out=9.8, z_floor=6.6),
        n_s=52, n_u=20, z_base=-0.8, min_tip_w_mm=1.4, name="c012_sternum",
    ))
    # Sweeping skeletal eagle primary wing-arm upper spar (creating bold open negative-space rib cage!)
    spar_r = np.array([[8.0, 20.0], [26.0, 34.0], [48.0, 46.0], [67.0, 50.0]])
    s_up = _offset_centerline_ribbon(
        spar_r, np.array([4.8, 5.2, 4.4, 1.5]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=10.4, ridge_u=0.40),
        n_s=44, n_u=16, z_base=-0.8, name="c012_spar",
    )
    # 4 splayed curved skeletal rib-pinions fanning downward & outward with real openwork gaps between ribs!
    rib_specs = [
        ([(12.0, 22.0), (34.0, 26.0), (54.0, 22.0), (65.0, 12.0)], [3.8, 4.0, 3.2, 1.2]),
        ([(11.0, 10.0), (30.0, 11.0), (47.0, 4.0), (56.0, -7.0)], [3.6, 3.8, 3.0, 1.2]),
        ([(10.0, -3.0), (26.0, -4.0), (39.0, -13.0), (45.0, -24.0)], [3.4, 3.6, 2.8, 1.2]),
        ([(8.0, -16.0), (20.0, -20.0), (29.0, -30.0), (32.0, -41.0)], [3.2, 3.2, 2.4, 1.1]),
    ]
    ribs_r = [
        _offset_centerline_ribbon(np.array(pts), np.array(hws), prof_baroque_keel(z_foot=1.8, z_peak_fn=9.2, sharpness=0.68), n_s=36, n_u=14, z_base=-0.8)
        for pts, hws in rib_specs
    ]
    # Vertical gothic strut tying wing ribs cleanly together into rigid 1-island openwork tracery!
    tie_r = np.array([[28.0, 34.0], [32.0, 14.0], [28.0, -5.0], [18.0, -22.0], [6.0, -36.0]])
    t_bar = _offset_centerline_ribbon(tie_r, np.array([3.2, 3.4, 3.2, 3.0, 2.8]), prof_baroque_keel(z_foot=1.8, z_peak_fn=8.4, sharpness=0.55), n_s=42, n_u=14, z_base=-0.8)
    # Twin skeletal eagle crest horns rising above sternum
    horn_r = np.array([[4.0, 34.0], [12.0, 46.0], [22.0, 54.0]])
    h_bar = _offset_centerline_ribbon(horn_r, np.array([3.4, 2.8, 1.1]), prof_baroque_keel(z_foot=1.8, z_peak_fn=9.8, sharpness=0.72), n_s=24, n_u=14, z_base=-0.8)
    parts.append(mirror_x_union(union_all([s_up, t_bar, h_bar] + ribs_r)))

    # Central elevated Iron Cross sternum medallion + faceted crimson heart diamond
    parts.append(_sculpt_iron_cross_pattee(0.0, 12.0, size_mm=34.0, z_base=2.2, z_rim=11.0, z_field=7.6))
    parts.append(make_beveled_diamond_bezel_mm(0.0, -24.0, 10.0, 15.0, 7.6, 11.4, 5.2, 7.8, z_base=1.8, z_skirt=4.8, z_ridge=10.6, z_groove=6.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, -24.0, 4.5, 7.0, z_base=6.0, z_girdle=8.8, z_apex=11.8))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=12.0, length=32.5, width=5.6, depth=1.85, angle_deg=90.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-24.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=-30.0, cy=12.0, dia=6.2, depth=2.0)
    m = apply_magnet_pocket(m, cx=30.0, cy=12.0, dia=6.2, depth=2.0)
    return _ground(m)


def build_c012_h04_spiked_gothic_wrist_cuff() -> mf.Manifold:
    """C012 H04 (CURVED): Aggressive spiked Iron Blood gothic wrist cuff with 5 shark-fin bevel spikes & lancet arches."""
    parts: list[mf.Manifold] = []
    # Main curved wrist band with twin recessed fluted border rails
    s_x = np.linspace(-1.0, 1.0, 13)
    bot_pts = np.column_stack([48.0 * s_x, -26.0 + 3.5 * (s_x ** 2)])
    top_pts = np.column_stack([48.0 * s_x, 12.0 + 4.5 * (1.0 - s_x ** 2)])
    parts.append(build_sculpted_ribbon_mm(
        bot_pts, top_pts, prof_concave_fluted_band(z_foot=2.4, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.0),
        n_s=48, n_u=22, z_base=-0.6, name="c012_cuff_band",
    ))
    # 5 sharp beveled gothic shark-fin spikes jutting boldly from the top cuff rim!
    spike_cfg = [
        (0.0, 12.0, 34.0, 11.5, 0.0),
        (20.0, 10.0, 26.0, 9.5, -10.0),
        (38.0, 7.0, 21.0, 8.2, -18.0),
    ]
    for sx, sy, slen, sw, srot in spike_cfg:
        sp = _sculpt_feather_blade(length=slen, width=sw, curve_x=0.0 if sx == 0 else 3.2, z_foot=2.2, z_peak=10.6, n_s=26, n_u=14)
        sp = sp.rotate([0.0, 0.0, srot]).translate([sx, sy, 0.0])
        parts.append(sp if sx == 0.0 else mirror_x_union(sp))
    # Gothic pointed arches wrapping across the band face + central Iron Cross rivet boss
    for ax in (0.0, 22.0):
        ar_mid = np.array([[ax - 11.0, -23.0], [ax - 8.5, -6.0], [ax, 7.0], [ax + 8.5, -6.0], [ax + 11.0, -23.0]])
        ar = _offset_centerline_ribbon(ar_mid, 2.4, prof_baroque_keel(z_foot=3.2, z_peak_fn=10.0, sharpness=0.65), n_s=36, n_u=12, z_base=0.0)
        parts.append(ar if ax == 0.0 else mirror_x_union(ar))
    parts.append(_sculpt_iron_cross_pattee(0.0, -8.0, size_mm=24.0, z_base=2.5, z_rim=10.6, z_field=7.6))
    parts.append(mirror_x_union(make_domed_bead_mm(22.0, -10.0, 3.4, 3.4, z_base=2.0, z_foot=5.2, z_peak=10.2, n_ang=22, n_rad=7)))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=44.0, r_vert=None,
        bridges=[(-24.0, -7.0, 18.0, 2.8, 11.0, "y"), (24.0, -7.0, 18.0, 2.8, 11.0, "y")],
        max_edge_mm=2.0,
    )


def build_c012_p01_iron_blood_baton_ribbon_brooch() -> mf.Manifold:
    """C012 P01: Faceted gothic lozenge ribbon pin with mini Pattée Iron Cross relief & Ø8.2mm magnet pocket."""
    poly = np.array([[0.0, 22.0], [-15.0, 8.0], [-15.0, -8.0], [0.0, -22.0], [15.0, -8.0], [15.0, 8.0]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    rim = build_closed_ring_ribbon_mm(_subdivide_fixed(_offset_polygon_inward(poly, 3.4), 5), _subdivide_fixed(poly, 5), prof_baroque_keel(z_foot=2.2, z_peak_fn=7.8, sharpness=0.58), n_u=14, z_base=-0.5)
    cr = _sculpt_iron_cross_pattee(0.0, 0.0, size_mm=22.0, z_base=2.5, z_rim=8.8, z_field=6.2)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base, rim, cr])))
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c012_p02_gothic_cape_chain_link() -> mf.Manifold:
    """C012 P02: Sculpted beveled gothic pointed-oval cape chain link (rigid interlocking cosplay drape chain)."""
    t = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    # Pointed gothic marquise loop (pinched top/bottom tips)
    rx_o, ry_o = 11.5, 22.0
    rx_i, ry_i = 6.2, 16.2
    x_o = rx_o * np.sin(t) * (0.85 + 0.15 * np.abs(np.sin(t)))
    y_o = ry_o * np.cos(t)
    x_i = rx_i * np.sin(t) * (0.85 + 0.15 * np.abs(np.sin(t)))
    y_i = ry_i * np.cos(t)
    # Ensure CCW ordering around center
    outer = _ensure_ccw(np.column_stack([x_o, y_o]))
    inner = _ensure_ccw(np.column_stack([x_i, y_i]))
    ring = build_closed_ring_ribbon_mm(inner, outer, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.62), n_u=16, z_base=-0.5)
    b1 = make_domed_bead_mm(0.0, 19.5, 2.8, 2.8, z_base=0.0, z_foot=2.4, z_peak=7.6, n_ang=20, n_rad=6)
    b2 = make_domed_bead_mm(0.0, -19.5, 2.8, 2.8, z_base=0.0, z_foot=2.4, z_peak=7.6, n_ang=20, n_rad=6)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([ring, b1, b2])))
    return _ground(m)


def build_c012_p03_symphony_corset_eyelet_plate() -> mf.Manifold:
    """C012 P03: Beveled gothic spade corset-lacing stud with sculpted rim, cabochon & flush Z=0 stitch tunnel."""
    poly = np.array([[0.0, 15.5], [-10.5, 5.5], [-12.0, -5.0], [-5.5, -13.0], [5.5, -13.0], [12.0, -5.0], [10.5, 5.5]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    rim = build_closed_ring_ribbon_mm(
        _subdivide_fixed(_offset_polygon_inward(poly, 2.8), 4), _subdivide_fixed(poly, 4),
        prof_baroque_keel(z_foot=2.2, z_peak_fn=7.8, sharpness=0.60), n_u=14, z_base=-0.5,
    )
    gem = make_domed_bead_mm(0.0, 0.5, 5.6, 7.6, z_base=2.6, z_foot=5.4, z_peak=9.2, n_ang=24, n_rad=8)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base, rim, gem])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c012_p04_high_collar_gothic_finial() -> mf.Manifold:
    """C012 P04: Pointed cathedral-arch high-collar lapel corner plate with rear Ø6.2mm magnet pocket."""
    poly = np.array([[-11.0, -16.0], [11.0, -16.0], [13.5, 2.0], [7.0, 14.0], [0.0, 23.0], [-7.0, 14.0], [-13.5, 2.0]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=4)
    rim = build_closed_ring_ribbon_mm(_subdivide_fixed(_offset_polygon_inward(poly, 3.0), 4), _subdivide_fixed(poly, 4), prof_baroque_keel(z_foot=2.0, z_peak_fn=8.0, sharpness=0.62), n_u=14, z_base=-0.5)
    sp = _sculpt_feather_blade(length=22.0, width=7.5, curve_x=0.0, z_foot=3.0, z_peak=8.8, n_s=20, n_u=12).translate([0.0, -8.0, 0.0])
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base, rim, sp])))
    m = apply_magnet_pocket(m, cx=0.0, cy=-3.0, dia=6.2, depth=2.1)
    return _ground(m)


# ===========================================================================
# 4. C013 — KMS Aegir (Iron Blood — Large Cruiser Default Naval Uniform)
# ===========================================================================
def build_c013_h01_twin_serpent_iron_cross_hair_ornament() -> mf.Manifold:
    """C013 H01 (ASYMMETRIC): Coiled sea-serpent & angled Iron-Cross hair ornament with spiked lance finial."""
    parts: list[mf.Manifold] = []
    # Diagonal lance-pin shaft sweeping bottom-left to top-right
    lance_mid = np.array([[-56.0, -24.0], [-22.0, -10.0], [16.0, 6.0], [56.0, 22.0]])
    parts.append(_offset_centerline_ribbon(
        lance_mid, np.array([1.3, 3.8, 4.2, 1.1]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=9.2, sharpness=0.72),
        n_s=52, n_u=16, z_base=-0.8, name="c013_lance",
    ))
    # Serpent A: Upper coiling sea-serpent sweeping over top-left and striking right
    serp_a = np.array([
        [-42.0, 8.0], [-36.0, 26.0], [-14.0, 36.0], [12.0, 30.0],
        [32.0, 14.0], [44.0, 24.0], [52.0, 38.0],
    ])
    parts.append(_offset_centerline_ribbon(
        serp_a, np.array([2.2, 4.6, 5.4, 5.2, 4.6, 3.8, 1.6]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 9.8 + 0.65 * math.sin(s * 20.0 * math.pi), ridge_u=0.45),
        n_s=62, n_u=18, z_base=-0.8, name="c013_serp_a",
    ))
    # Serpent B: Lower counter-coiling sea-serpent wrapping beneath the cross and curling left
    serp_b = np.array([
        [44.0, -14.0], [28.0, -32.0], [2.0, -38.0], [-22.0, -30.0],
        [-36.0, -14.0], [-46.0, -2.0], [-54.0, 16.0],
    ])
    parts.append(_offset_centerline_ribbon(
        serp_b, np.array([2.0, 4.4, 5.2, 5.0, 4.4, 3.6, 1.5]),
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 9.6 + 0.65 * math.sin(s * 18.0 * math.pi), ridge_u=0.55),
        n_s=62, n_u=18, z_base=-0.8, name="c013_serp_b",
    ))
    # Sculpted dorsal dragon-fin spikes along serpent bends
    for fx, fy, frot in [(-18.0, 34.0, 22.0), (4.0, -36.0, 195.0), (46.0, 26.0, -40.0)]:
        parts.append(_sculpt_feather_blade(length=18.0, width=7.2, curve_x=3.5, z_foot=2.0, z_peak=9.8, n_s=20, n_u=12).rotate([0.0, 0.0, frot]).translate([fx, fy, 0.0]))
    # Central tilted Pattée Iron Cross binding both serpents and the lance solidly!
    ang_c = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([22.0 * np.cos(ang_c), 22.0 * np.sin(ang_c)]), z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=4))
    parts.append(_sculpt_iron_cross_pattee(0.0, 0.0, size_mm=44.0, z_base=1.8, z_rim=10.8, z_field=7.2).rotate([0.0, 0.0, -14.0]))

    m = clip_flat_back_mm(union_all(parts))
    m = _apply_hair_clip_slot(m, cx=-10.0, cy=0.0, wide=True)
    m = apply_magnet_pocket(m, cx=12.0, cy=2.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c013_h02_heavy_naval_cape_shoulder_clasp() -> mf.Manifold:
    """C013 H02 (CURVED): Dramatic sweeping curved Iron Blood crescent-mantle cape bar with crossed anchors & chain loop."""
    parts: list[mf.Manifold] = []
    # Wide arched Iron Blood cruiser collar-to-shoulder crescent mantle bar (158x66mm curved crescent wing!)
    s_t = np.linspace(-1.0, 1.0, 17)
    y_lo = -22.0 + 18.0 * (1.0 - s_t ** 2) - 8.0 * np.exp(-((s_t) / 0.25) ** 2)
    y_hi = 14.0 + 16.0 * (1.0 - s_t ** 2) + 8.0 * np.exp(-((s_t) / 0.24) ** 2)
    parts.append(build_sculpted_ribbon_mm(
        np.column_stack([78.0 * s_t, y_lo]), np.column_stack([76.0 * s_t, y_hi]),
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.8, z_rim_out=10.4, z_floor=6.4),
        n_s=64, n_u=20, z_base=-0.6, name="c013_mantle_arc",
    ))
    # Twin sharp dragon-claw wingtip barbs flaring off both ends of the mantle bar (X = ±74..±86)
    barb_r = _sculpt_feather_blade(length=28.0, width=10.5, curve_x=5.0, z_foot=2.0, z_peak=10.4, n_s=24, n_u=14).rotate([0.0, 0.0, -74.0]).translate([60.0, -4.0, 0.0])
    barb2_r = _sculpt_feather_blade(length=24.0, width=9.0, curve_x=-4.0, z_foot=2.0, z_peak=9.8, n_s=22, n_u=12).rotate([0.0, 0.0, -118.0]).translate([58.0, -14.0, 0.0])
    # Raised outer armor studs along the curved crescent wing
    studs_r = union_all([
        make_domed_bead_mm(38.0, 10.0, 4.2, 4.2, z_base=2.2, z_foot=5.8, z_peak=11.4, n_ang=22, n_rad=7),
        make_domed_bead_mm(56.0, 0.0, 3.6, 3.6, z_base=2.2, z_foot=5.4, z_peak=10.8, n_ang=20, n_rad=7),
    ])
    parts.append(mirror_x_union(union_all([barb_r, barb2_r, studs_r])))
    # Crossed Admiralty anchors + central Pattée Cross crowning the crescent center + hanging bottom chain eyelet!
    anc = _sculpt_admiralty_anchor(0.0, 12.0, height_mm=44.0, z_base=2.8, z_peak=11.0, with_rope=False)
    parts.extend([anc.rotate([0.0, 0.0, 36.0]), anc.rotate([0.0, 0.0, -36.0])])
    parts.append(_sculpt_iron_cross_pattee(0.0, 12.0, size_mm=28.0, z_base=4.0, z_rim=12.0, z_field=8.6))
    parts.append(make_jump_ring_eyelet(0.0, -18.0, outer_r=8.6, hole_r=3.8, z_base=0.0, z_top=7.6, bevel=1.0))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=84.0, r_vert=135.0,
        bridges=[(-34.0, 6.0, 20.0, 3.0, 11.5, "y"), (34.0, 6.0, 20.0, 3.0, 11.5, "y")],
        max_edge_mm=2.2,
    )


def build_c013_h03_kite_shield_anchor_corset_buckle() -> mf.Manifold:
    """C013 H03: Tall faceted Iron Blood kite-shield corset buckle cradling a fouled anchor & spiked lower finial."""
    parts: list[mf.Manifold] = []
    # Tall dramatic Norman/Gothic kite shield with flared upper corner horns
    kite = np.array([
        [0.0, 50.0], [-20.0, 45.0], [-40.0, 48.0], [-36.0, 22.0],
        [-30.0, -6.0], [-18.0, -34.0], [0.0, -58.0],
        [18.0, -34.0], [30.0, -6.0], [36.0, 22.0], [40.0, 48.0], [20.0, 45.0],
    ])
    parts.append(_sculpt_crowned_plaque(kite, z_base=0.0, z_edge=4.4, z_crown=6.4, n_rings=6))
    kite_in = _offset_polygon_inward(kite, 6.8)
    parts.append(build_closed_ring_ribbon_mm(
        _subdivide_fixed(kite_in, 5), _subdivide_fixed(kite, 5),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.8, z_rim_out=10.4, z_floor=6.8),
        n_u=20, z_base=-0.8, name="c013_kite_rim",
    ))
    # Inner stepped diamond-bevel paint V-groove rail inside the kite field
    kite_mid = _offset_polygon_inward(kite, 11.5)
    kite_mid2 = _offset_polygon_inward(kite, 14.5)
    parts.append(build_closed_ring_ribbon_mm(
        _subdivide_fixed(kite_mid2, 4), _subdivide_fixed(kite_mid, 4),
        prof_baroque_keel(z_foot=3.2, z_peak_fn=8.8, sharpness=0.68),
        n_u=14, z_base=0.0, name="c013_kite_inrail",
    ))
    # High-relief fouled Admiralty anchor spanning the kite shield core
    parts.append(_sculpt_admiralty_anchor(0.0, 2.0, height_mm=66.0, z_base=3.0, z_peak=11.6, with_rope=True))
    # Upper corner rivet cabochons + lower gothic spear finial
    parts.append(mirror_x_union(make_domed_bead_mm(32.0, 40.0, 4.2, 4.2, z_base=1.5, z_foot=5.4, z_peak=11.4, n_ang=24, n_rad=8)))
    parts.append(make_faceted_diamond_gem_mm(0.0, -48.0, 6.5, 11.5, z_base=2.0, z_girdle=7.0, z_apex=11.4))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=8.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=-18.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=0.0, cy=30.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c013_h04_asymmetric_fluted_gothic_vambrace() -> mf.Manifold:
    """C013 H04 (CURVED, ASYMMETRIC): Aggressive Iron-Blood serrated dragon-jaw spiked vambrace with deep-notched shark-fin blades."""
    parts: list[mf.Manifold] = []
    # Sleek sweeping asymmetric crescent dragon-jaw spine (deep concave -X wrist waist, soaring +X/+Y dragon-snout apex!)
    body_L = np.array([
        [-28.0, -60.0], [-18.0, -30.0], [-14.0, -2.0], [-18.0, 24.0], [-4.0, 50.0], [18.0, 74.0],
    ])
    body_R = np.array([
        [14.0, -56.0], [22.0, -26.0], [26.0, 4.0], [28.0, 32.0], [32.0, 56.0], [30.0, 76.0],
    ])
    parts.append(build_sculpted_ribbon_mm(
        body_L, body_R,
        prof_concave_fluted_band(z_foot=2.8, z_rim_in=10.8, z_rim_out=11.6, z_floor=7.8),
        n_s=58, n_u=20, z_base=-0.6, min_tip_w_mm=4.2, name="c013_vamb_body",
    ))
    # 3 dramatic bold flaring serrated Iron-Blood shark-fin side blades along +X separated by deep ~18mm negative-space V-gullets!
    fin_specs = [
        (np.array([[18.0, 36.0], [45.0, 48.0], [72.0, 66.0]]), np.array([8.4, 6.4, 1.4]), 12.2),
        (np.array([[18.0, 2.0], [46.0, 12.0], [72.0, 26.0]]), np.array([8.2, 6.2, 1.4]), 11.8),
        (np.array([[14.0, -32.0], [40.0, -24.0], [64.0, -10.0]]), np.array([7.8, 5.8, 1.4]), 11.4),
    ]
    for idx, (f_mid, f_hw, zpk) in enumerate(fin_specs):
        parts.append(_offset_centerline_ribbon(
            f_mid, f_hw,
            prof_acanthus_blade(z_foot_L=2.6, z_foot_R=2.4, z_peak_fn=zpk, ridge_u=0.42),
            n_s=36, n_u=16, z_base=-0.6, name=f"c013_sharkfin_{idx}",
        ))
    # Lower dragon-jaw double-fang wrist cuff flare stabbing down-left (-X) & down-right (+X) with deep wrist V-cutout!
    jaw_l = _offset_centerline_ribbon(
        np.array([[-12.0, -40.0], [-28.0, -56.0], [-46.0, -68.0]]),
        np.array([8.0, 5.8, 1.4]),
        prof_baroque_keel(z_foot=2.6, z_peak_fn=11.2, sharpness=0.76), n_s=28, n_u=14, z_base=-0.6,
    )
    jaw_r = _offset_centerline_ribbon(
        np.array([[8.0, -42.0], [22.0, -56.0], [38.0, -66.0]]),
        np.array([7.6, 5.6, 1.4]),
        prof_baroque_keel(z_foot=2.6, z_peak_fn=11.0, sharpness=0.76), n_s=28, n_u=14, z_base=-0.6,
    )
    # Upper opposite (-X) dragon-horn hook spur framing a deep open asymmetric gothic side notch!
    spur_l = _offset_centerline_ribbon(
        np.array([[-8.0, 26.0], [-28.0, 37.0], [-48.0, 52.0]]),
        np.array([7.6, 5.6, 1.4]),
        prof_baroque_keel(z_foot=2.6, z_peak_fn=11.2, sharpness=0.76), n_s=28, n_u=14, z_base=-0.6,
    )
    parts.extend([jaw_l, jaw_r, spur_l])

    # Sweeping raised diagonal dragon-scale armor ribs + proud central armored dragon-crest keel
    for y_off in (-30.0, 2.0, 34.0):
        ch_mid = np.array([[-12.0, y_off - 4.0], [10.0, y_off + 6.0], [34.0, y_off + 16.0]])
        parts.append(_offset_centerline_ribbon(
            ch_mid, np.array([2.8, 3.8, 2.4]),
            prof_baroque_keel(z_foot=3.6, z_peak_fn=12.4, sharpness=0.74),
            n_s=34, n_u=14, z_base=0.0, name="c013_vamb_chev",
        ))
    # Central Iron Blood crimson dragon-eye diamond bezel & gem + spine rivets
    parts.append(make_beveled_diamond_bezel_mm(6.0, 2.0, 11.5, 18.5, 8.4, 13.8, 5.4, 9.0, z_base=2.6, z_skirt=6.0, z_ridge=12.4, z_groove=8.2, rot_deg=-14.0))
    parts.append(make_faceted_diamond_gem_mm(6.0, 2.0, 4.8, 8.2, z_base=7.4, z_girdle=10.4, z_apex=13.6, rot_deg=-14.0))
    for rx, ry in [(15.0, 40.0), (22.0, 60.0), (-4.0, -38.0)]:
        parts.append(make_domed_bead_mm(rx, ry, 3.4, 3.4, z_base=2.2, z_foot=6.2, z_peak=12.0, n_ang=20, n_rad=7))

    # Bridges seated 100% behind thick solid central dragon-jaw body (axis="x" wraps strap horizontally around forearm!)
    flat = clip_flat_back_mm(union_all(parts))
    return _wrap_with_safe_bridges(
        flat, r_horiz=52.0, r_vert=None,
        bridges=[(2.0, -24.0, 20.0, 3.0, 10.5, "x"), (6.0, 22.0, 20.0, 3.0, 10.5, "x")],
        max_edge_mm=2.2,
    )


def build_c013_p01_agir_anchor_cross_collar_pin() -> mf.Manifold:
    """C013 P01: Mini notched Iron Blood cross-over-anchor collar badge with rear Ø6.2mm magnet pocket."""
    ang = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    base = _sculpt_crowned_plaque(np.column_stack([15.5 * np.cos(ang), 18.0 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    anc = _sculpt_admiralty_anchor(0.0, 0.0, height_mm=30.0, z_base=2.0, z_peak=8.4, with_rope=False)
    cr = _sculpt_iron_cross_pattee(0.0, 0.0, size_mm=20.0, z_base=3.0, z_rim=9.4, z_field=6.8)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base, anc, cr])))
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=2.1)
    return _ground(m)


def build_c013_p02_dragon_scale_armor_stud() -> mf.Manifold:
    """C013 P02: Faceted shield-scale hexagonal Iron Blood armor rivet with flush Z=0 stitch tunnel."""
    poly = np.array([[0.0, 14.5], [-11.5, 7.5], [-11.5, -5.5], [0.0, -15.0], [11.5, -5.5], [11.5, 7.5]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=6.4, n_rings=5)
    sp = _sculpt_feather_blade(length=22.0, width=9.0, curve_x=0.0, z_foot=3.2, z_peak=8.6, n_s=18, n_u=12).rotate([0.0, 0.0, 180.0]).translate([0.0, 10.0, 0.0])
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(base + sp))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c013_p03_heavy_cruiser_belt_d_ring_keeper() -> mf.Manifold:
    """C013 P03: Faceted gothic belt keeper bar with integrated lower D-ring hang loop & twin stitch tunnels."""
    bar_L = np.array([[-11.0, -6.0], [0.0, -7.2], [11.0, -6.0]])
    bar_R = np.array([[-11.0, 14.0], [0.0, 16.5], [11.0, 14.0]])
    bar = build_sculpted_ribbon_mm(bar_L, bar_R, prof_concave_fluted_band(z_foot=2.4, z_rim_in=7.6, z_rim_out=7.6, z_floor=5.4), n_s=28, n_u=16, z_base=-0.5)
    dring = _sculpt_oval_ring(0.0, -14.0, 5.2, 5.0, 9.6, 9.2, z_foot=1.8, z_rim=6.6, n_seg=40, n_u=14, fluted=False)
    stud = make_faceted_diamond_gem_mm(0.0, 4.5, 5.4, 7.2, z_base=2.4, z_girdle=6.2, z_apex=8.8)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([bar, dring, stud])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=4.5, bar_width=3.8, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


# ===========================================================================
# 5. C014 — KMS Graf Zeppelin (Iron Blood — Aircraft Carrier Default Coat)
# ===========================================================================
def build_c014_h01_carrier_cap_winged_iron_cross_badge() -> mf.Manifold:
    """C014 H01 (CURVED): Steep V-dihedral swept Iron Blood carrier peaked-cap badge with 5 angular dive-wings & Iron Cross."""
    parts: list[mf.Manifold] = []
    # Lower curved oak/laurel naval half-wreath cradling the central Iron Cross
    wr_t = np.linspace(0.0, 1.0, 10)
    wr_mid = np.column_stack([28.0 * np.sin(wr_t * 1.45), -26.0 + 26.0 * (1.0 - np.cos(wr_t * 1.45))])
    wr_r = _offset_centerline_ribbon(wr_mid, np.array([3.6] * 10), prof_baroque_keel(z_foot=2.0, z_peak_fn=8.8, sharpness=0.52), n_s=40, n_u=14, z_base=-0.6)
    # 5 fierce steep V-dihedral upward-sweeping dive-bomber wings (soaring to Y=+54 -> bold eagle-V silhouette!)
    wing_specs = [
        (78.0, 12.8, 5.0, -52.0, 14.0, 10.0),
        (68.0, 11.5, 4.0, -60.0, 14.0, 1.0),
        (56.0, 10.4, 3.0, -68.0, 13.0, -8.0),
        (44.0, 9.4, 2.0, -76.0, 12.0, -15.0),
        (32.0, 8.2, 1.0, -86.0, 11.0, -21.0),
    ]
    feathers_r = [
        _sculpt_feather_blade(length=ln, width=wd, curve_x=cx, z_foot=1.8, z_peak=9.8 - 0.35 * idx, n_s=34, n_u=14)
        .rotate([0.0, 0.0, rot]).translate([tx, ty, 0.0])
        for idx, (ln, wd, cx, rot, tx, ty) in enumerate(wing_specs)
    ]
    # Swept steep leading-edge armor rail unifying all 5 dive-wing blades solidly
    lead_r = np.array([[10.0, 12.0], [34.0, 29.0], [58.0, 44.0], [78.0, 56.0]])
    l_bar = _offset_centerline_ribbon(lead_r, np.array([4.4, 4.2, 3.6, 1.4]), prof_baroque_keel(z_foot=2.2, z_peak_fn=10.6, sharpness=0.72), n_s=38, n_u=14, z_base=-0.6)
    parts.append(mirror_x_union(union_all([wr_r, l_bar] + feathers_r)))

    # Central stepped circular backing hub + bold Pattée Iron Cross
    ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([22.0 * np.cos(ang), -4.0 + 22.0 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=6.2, n_rings=4))
    parts.append(_sculpt_iron_cross_pattee(0.0, -4.0, size_mm=42.0, z_base=2.2, z_rim=11.0, z_field=7.6))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=94.0, r_vert=185.0,
        bridges=[(-26.0, 4.0, 10.4, 2.6, 11.0, "y"), (26.0, 4.0, 10.4, 2.6, 11.0, "y")],
        max_edge_mm=2.2,
    )


def build_c014_h02_naval_cape_frog_clasp() -> mf.Manifold:
    """C014 H02: Heavy double-breasted naval greatcoat braided frog clasp with twin pierced trefoil loops & toggle bar."""
    parts: list[mf.Manifold] = []
    # Horizontal sculpted naval toggle bar spanning the entire clasp
    tb_L = np.array([[-42.0, -5.8], [-16.0, -4.6], [0.0, -5.6], [16.0, -4.6], [42.0, -5.8]])
    tb_R = np.column_stack([tb_L[:, 0], -tb_L[:, 1]])
    parts.append(build_sculpted_ribbon_mm(
        tb_L, tb_R, prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.4, z_rim_out=9.4, z_floor=6.6),
        n_s=52, n_u=18, z_base=-0.8, name="c014_frog_bar",
    ))
    # Central braided Turk's-head knot ring + diamond toggle boss
    parts.append(_sculpt_oval_ring(0.0, 0.0, 6.8, 9.0, 13.4, 15.8, z_foot=2.0, z_rim=10.2, n_seg=48, n_u=16, rope_waves=12))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 7.2, 9.4, z_base=2.2, z_girdle=7.0, z_apex=10.8))

    # Twin braided trefoil frog loops on +X (mirrored for classic symmetrical greatcoat frog!)
    loop_top = _sculpt_oval_ring(48.0, 12.0, 5.2, 5.2, 10.2, 10.2, z_foot=2.0, z_rim=9.4, n_seg=44, n_u=16, rope_waves=10)
    loop_bot = _sculpt_oval_ring(48.0, -12.0, 5.2, 5.2, 10.2, 10.2, z_foot=2.0, z_rim=9.4, n_seg=44, n_u=16, rope_waves=10)
    loop_out = _sculpt_oval_ring(60.5, 0.0, 5.6, 5.6, 11.0, 11.0, z_foot=2.0, z_rim=9.6, n_seg=44, n_u=16, rope_waves=10)
    # Braided backing collar + faceted toggle end-cap cone binding the 3 trefoil loops solidly to the horizontal bar
    ang_c = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    hub_r = _sculpt_crowned_plaque(np.column_stack([48.0 + 13.5 * np.cos(ang_c), 11.5 * np.sin(ang_c)]), z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=4)
    cap_r = make_domed_bead_mm(46.0, 0.0, 6.8, 6.8, z_base=2.0, z_foot=5.4, z_peak=10.6, n_ang=26, n_rad=8)
    parts.append(mirror_x_union(union_all([loop_top, loop_bot, loop_out, hub_r, cap_r])))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=-46.0, cy=0.0, length=24.0, width=5.6, depth=1.85)
    m = apply_brooch_pin_channel(m, cx=46.0, cy=0.0, length=24.0, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c014_h03_carrier_officer_braided_epaulet() -> mf.Manifold:
    """C014 H03 (CURVED): Bold Iron Blood carrier-officer shoulder epaulet with exact-symmetric triple-braid cord."""
    parts: list[mf.Manifold] = []
    # Start polygon strictly at X=0 (0, -28) so even cosine braid waves are 100.00% X-symmetric!
    poly = np.array([
        [0.0, -28.0], [42.0, -28.0], [74.0, -18.0], [82.0, 0.0], [74.0, 18.0], [42.0, 28.0],
        [0.0, 28.0], [-42.0, 28.0], [-74.0, 18.0], [-82.0, 0.0], [-74.0, -18.0], [-42.0, -28.0],
    ])
    parts.append(_sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.2, z_crown=6.0, n_rings=6))
    poly_in = _offset_polygon_inward(poly, 7.6)
    p_in_s = _subdivide_fixed(poly_in, 7)
    p_out_s = _subdivide_fixed(poly, 7)
    parts.append(build_closed_ring_ribbon_mm(
        p_in_s, p_out_s,
        prof_baroque_keel(
            z_foot=2.2,
            z_peak_fn=lambda s: 9.8 + 0.85 * math.cos(s * 36.0 * 2.0 * math.pi),
            ridge_u=0.50,
            sharpness=0.38,
        ),
        n_u=18, z_base=-0.8, name="c014_ep_braid",
    ))
    # Exact-symmetric inner twin braided stripes (mirrored L/R)
    for y_st in (-12.5, 12.5):
        st_r = np.array([[0.0, y_st * 1.08], [22.0, y_st * 1.08], [46.0, y_st * 1.02], [64.0, y_st]])
        parts.append(mirror_x_union(_offset_centerline_ribbon(
            st_r, 2.8,
            prof_baroque_keel(z_foot=3.2, z_peak_fn=lambda s: 9.2 + 0.55 * math.cos(s * 12.0 * math.pi), sharpness=0.42),
            n_s=28, n_u=14, z_base=0.0, name="c014_ep_stripe",
        )))
    for cx_v in (34.0, 48.0):
        ch_r = np.array([[cx_v - 6.0, -18.0], [cx_v + 5.0, 0.0], [cx_v - 6.0, 18.0]])
        parts.append(mirror_x_union(_offset_centerline_ribbon(ch_r, 3.0, prof_baroque_keel(z_foot=3.4, z_peak_fn=10.2, sharpness=0.70), n_s=28, n_u=14, z_base=0.0)))
    parts.append(_sculpt_iron_cross_pattee(0.0, 0.0, size_mm=34.0, z_base=3.0, z_rim=11.4, z_field=8.2))
    parts.append(mirror_x_union(make_domed_bead_mm(66.0, 0.0, 5.2, 5.2, z_base=2.2, z_foot=5.8, z_peak=11.2, n_ang=24, n_rad=8)))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=78.0, r_vert=140.0,
        bridges=[(-36.0, 0.0, 22.0, 3.0, 11.5, "y"), (36.0, 0.0, 22.0, 3.0, 11.5, "y")],
        max_edge_mm=2.2,
    )


def build_c014_h04_storm_wing_belt_buckle() -> mf.Manifold:
    """C014 H04: Pierced angular storm-wing Iron Blood belt buckle with swept chevron wing blades & webbing channel."""
    parts: list[mf.Manifold] = []
    # Sweeping angular double-chevron open wing frame (distinct dramatic X-winged silhouette, NOT a filled rectangle!)
    top_wing_r = np.array([[10.0, 22.0], [34.0, 34.0], [58.0, 26.0], [44.0, 10.0], [20.0, 10.0]])
    bot_wing_r = np.array([[10.0, -22.0], [34.0, -34.0], [58.0, -26.0], [44.0, -10.0], [20.0, -10.0]])
    w_up = _offset_centerline_ribbon(top_wing_r, np.array([4.6, 5.0, 4.4, 3.6, 3.4]), prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=10.2, ridge_u=0.45), n_s=48, n_u=16, z_base=-0.8)
    w_lo = _offset_centerline_ribbon(bot_wing_r, np.array([4.6, 5.0, 4.4, 3.6, 3.4]), prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=10.2, ridge_u=0.55), n_s=48, n_u=16, z_base=-0.8)
    # Outer vertical angular belt-keeper bar closing the wingtips into crisp pierced storm-wing cutouts!
    bar_r = build_sculpted_ribbon_mm(
        [[46.0, -26.0], [51.0, 0.0], [46.0, 26.0]], [[55.0, -26.0], [60.0, 0.0], [55.0, 26.0]],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.6, z_rim_out=10.0, z_floor=6.6),
        n_s=36, n_u=16, z_base=-0.8, name="c014_bkl_bar",
    )
    parts.append(mirror_x_union(union_all([w_up, w_lo, bar_r])))
    # Solid central hexagonal belt-hub housing Iron Cross boss + rear 38mm belt channel
    hex_c = np.array([[0.0, 27.0], [-25.0, 15.0], [-25.0, -15.0], [0.0, -27.0], [25.0, -15.0], [25.0, 15.0]])
    parts.append(_sculpt_crowned_plaque(hex_c, z_base=0.0, z_edge=4.6, z_crown=6.4, n_rings=5))
    parts.append(_sculpt_iron_cross_pattee(0.0, 0.0, size_mm=44.0, z_base=2.4, z_rim=11.4, z_field=7.8))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=38.0, width=6.0, depth=1.9, angle_deg=90.0)
    m = apply_magnet_pocket(m, cx=-14.0, cy=0.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=14.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c014_p01_carrier_collar_wing_pip() -> mf.Manifold:
    """C014 P01: Angular swept Iron Blood dive-wing collar lapel badge with rear click-in collar pinch-clip slot."""
    poly = np.array([[-15.0, -13.0], [18.0, -13.0], [22.0, 6.0], [8.0, 18.0], [-14.0, 24.0], [-18.0, 4.0]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    w1 = _sculpt_feather_blade(length=28.0, width=8.5, curve_x=-5.0, z_foot=3.0, z_peak=8.6, n_s=24, n_u=12).rotate([0.0, 0.0, 32.0]).translate([8.0, -6.0, 0.0])
    w2 = _sculpt_feather_blade(length=22.0, width=7.5, curve_x=-4.0, z_foot=3.0, z_peak=8.2, n_s=22, n_u=12).rotate([0.0, 0.0, 46.0]).translate([11.0, -8.0, 0.0])
    m = clip_flat_back_mm(union_all([base, w1, w2]))
    m = apply_click_in_clip_slot(m, cx=0.0, cy=-11.0, tang_w=6.4, tang_h=2.2, slot_depth_y=12.0, z_floor=1.25, open_dir="+y")
    return _ground(m)


def build_c014_p02_greatcoat_anchor_cross_button() -> mf.Manifold:
    """C014 P02: Domed double-breasted Iron Blood naval coat button with Pattée cross & rope rim."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    core = _sculpt_crowned_plaque(np.column_stack([12.8 * np.cos(ang), 12.8 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    ring = _sculpt_oval_ring(0.0, 0.0, 9.4, 9.4, 13.2, 13.2, z_foot=2.0, z_rim=7.4, n_seg=48, n_u=14, rope_waves=14)
    cr = _sculpt_iron_cross_pattee(0.0, 0.0, size_mm=17.0, z_base=2.6, z_rim=8.4, z_field=6.0)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([core, ring, cr])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c014_p03_flight_deck_cuff_rank_bar() -> mf.Manifold:
    """C014 P03: Triple-fluted beveled Iron Blood officer sleeve rank stripe plate with twin stitch tunnels."""
    poly = np.array([[-24.0, -8.5], [24.0, -8.5], [28.0, 0.0], [24.0, 8.5], [-24.0, 8.5], [-28.0, 0.0]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    ribs = [
        _offset_centerline_ribbon(np.array([[-23.0, yr], [0.0, yr], [23.0, yr]]), 1.7, prof_baroque_keel(z_foot=3.2, z_peak_fn=8.2, sharpness=0.68), n_s=26, n_u=12, z_base=0.0)
        for yr in (-4.4, 0.0, 4.4)
    ]
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.2, z_base=3.0, z_girdle=6.4, z_apex=9.2)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base, gem] + ribs)))
    m = apply_recessed_stitch_tunnel(m, cx=-11.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    m = apply_recessed_stitch_tunnel(m, cx=11.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c014_p04_cape_chain_anchor_medallion() -> mf.Manifold:
    """C014 P04: Octagonal Iron Blood collar chain anchor button with side jump-ring lug & Ø8.2mm magnet pocket."""
    ang = np.linspace(math.pi / 8.0, 2.0 * math.pi + math.pi / 8.0, 8, endpoint=False)
    oct_xy = np.column_stack([15.0 * np.cos(ang), 15.0 * np.sin(ang)])
    base = _sculpt_crowned_plaque(oct_xy, z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    rim = build_closed_ring_ribbon_mm(_subdivide_fixed(_offset_polygon_inward(oct_xy, 3.2), 4), _subdivide_fixed(oct_xy, 4), prof_baroque_keel(z_foot=2.2, z_peak_fn=8.0, sharpness=0.58), n_u=14, z_base=-0.5)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 10.5, 10.5, 10.5, 3.6, 3.6, z_base=2.5, z_skirt=5.2, z_valley=6.8, z_apex=9.4)
    lug = make_jump_ring_eyelet(0.0, -17.5, outer_r=4.8, hole_r=2.0, z_base=0.0, z_top=5.4, bevel=0.8)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base, rim, star, lug])))
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(m)


# ===========================================================================
# 6. C015 — HMS Hood (Royal Navy — Battlecruiser Victorian Naval Uniform)
# ===========================================================================
def build_c015_h01_fouled_anchor_tudor_rose_hat_brooch() -> mf.Manifold:
    """C015 H01: Wide sweeping Victorian hat-band brooch with central Tudor Rose, Admiralty anchor & streaming ribbon tails."""
    parts: list[mf.Manifold] = []
    # Braided Royal Navy circular hawser rope wreath (compact Ø56mm center so streaming hat-band ribbons dominate silhouette!)
    parts.append(_sculpt_oval_ring(0.0, 2.0, 21.0, 21.0, 28.5, 28.5, z_foot=2.0, z_rim=9.8, n_seg=64, n_u=18, rope_waves=16))
    ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([26.0 * np.cos(ang), 2.0 + 26.0 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=5))
    # Proud Admiralty anchor rising gracefully above the Tudor Rose hat emblem
    parts.append(_sculpt_admiralty_anchor(0.0, 8.0, height_mm=56.0, z_base=2.0, z_peak=10.6, with_rope=False))
    parts.append(_sculpt_tudor_rose(0.0, 0.0, outer_r=18.5, z_base=3.2, z_peak=11.8))
    # Sweeping wide horizontal Victorian hat-band bow loops & double swallowtail ribbon streamers (0 hairpin self-folds!)
    bow_top_r = np.array([[20.0, 8.5], [38.0, 15.0], [56.0, 12.5], [66.5, 4.5]])
    bow_bot_r = np.array([[66.5, 4.5], [56.0, -4.5], [38.0, -5.0], [21.5, -2.5]])
    bt_r = _offset_centerline_ribbon(
        bow_top_r, np.array([4.4, 4.8, 4.4, 3.0]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=9.2, z_rim_out=9.6, z_floor=6.2), n_s=36, n_u=16, z_base=-0.8,
    )
    bb_r = _offset_centerline_ribbon(
        bow_bot_r, np.array([3.0, 4.2, 4.2, 3.8]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=9.0, z_rim_out=9.4, z_floor=6.0), n_s=36, n_u=16, z_base=-0.8,
    )
    bow_fold_r = make_domed_bead_mm(65.5, 4.5, 4.2, 4.2, z_base=0.0, z_foot=2.4, z_peak=9.6, n_ang=24, n_rad=8)
    # Smoothly flowing double-swallowtail ribbon streamers (gentle S-curve, zero >150 deg reversal!)
    tail_hi_r = _offset_centerline_ribbon(
        np.array([[20.0, -6.5], [37.0, -13.5], [54.0, -19.5], [69.0, -22.0]]),
        np.array([4.6, 4.8, 3.8, 1.3]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=9.0, z_rim_out=9.2, z_floor=6.0), n_s=36, n_u=16, z_base=-0.8,
    )
    tail_lo_r = _offset_centerline_ribbon(
        np.array([[34.0, -14.5], [47.5, -23.5], [59.5, -30.5]]),
        np.array([3.4, 2.8, 1.2]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=8.8, sharpness=0.65), n_s=28, n_u=14, z_base=-0.8,
    )
    parts.append(mirror_x_union(union_all([bt_r, bb_r, bow_fold_r, tail_hi_r, tail_lo_r])))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=2.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-14.0, cy=2.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=14.0, cy=2.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c015_h02_victorian_scalloped_cravat_centerpiece() -> mf.Manifold:
    """C015 H02: Refined Victorian jabot/cravat cameo with wide fluted shell-scallop fan collar & hanging pear-drop."""
    parts: list[mf.Manifold] = []
    # Wide upper Victorian shell-scallop fan collar (9 fanning fluted shell ribs across +150 deg -> wide-top V-jabot!)
    for deg in np.linspace(-76.0, 76.0, 9):
        rad = math.radians(deg)
        len_k = 44.0 - 6.0 * (abs(deg) / 76.0) ** 2
        pet = _sculpt_feather_blade(length=len_k, width=14.0, curve_x=0.0, z_foot=1.8, z_peak=8.8, n_s=24, n_u=14)
        parts.append(pet.rotate([0.0, 0.0, deg]).translate([0.0, 14.0, 0.0]))
    # Inner pearl-studded oval cameo bezel + raised royal sapphire faceted diamond centerpiece
    parts.append(_sculpt_oval_ring(0.0, 14.0, 17.5, 22.0, 23.5, 28.5, z_foot=2.4, z_rim=10.2, z_floor=7.2, n_seg=64, n_u=18, fluted=True))
    ang_c = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([22.0 * np.cos(ang_c), 14.0 + 26.5 * np.sin(ang_c)]), z_base=0.0, z_edge=4.4, z_crown=6.4, n_rings=5))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 14.0, 13.5, 19.5, 10.2, 15.0, 7.0, 10.4, z_base=2.2, z_skirt=5.2, z_ridge=10.8, z_groove=6.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 14.0, 6.2, 9.4, z_base=6.2, z_girdle=9.0, z_apex=12.4))
    for k in range(12):
        a = k * (2.0 * math.pi / 12.0)
        parts.append(make_domed_bead_mm(20.5 * math.cos(a), 14.0 + 25.2 * math.sin(a), 2.4, 2.4, z_base=3.0, z_foot=6.8, z_peak=11.0, n_ang=18, n_rad=6))
    # Hanging scalloped Victorian pear-drop pendant suspended below the cameo
    stem = build_sculpted_ribbon_mm([[-3.4, -14.0], [-2.8, -32.0]], [[3.4, -14.0], [2.8, -32.0]], prof_baroque_keel(z_foot=2.0, z_peak_fn=8.6, sharpness=0.55), n_s=18, n_u=12, z_base=-0.6)
    drop_ring = _sculpt_oval_ring(0.0, -42.0, 6.2, 10.0, 11.4, 16.2, z_foot=1.8, z_rim=9.4, z_floor=6.6, n_seg=48, n_u=16, fluted=True)
    drop_gem = make_faceted_diamond_gem_mm(0.0, -42.0, 6.4, 10.2, z_base=0.0, z_girdle=6.4, z_apex=10.6)
    parts.extend([stem, drop_ring, drop_gem])

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=14.0, length=28.5, width=5.6, depth=1.85, angle_deg=90.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-8.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c015_h03_royal_navy_gold_fringe_epaulet() -> mf.Manifold:
    """C015 H03 (CURVED): Royal Navy Battlecruiser Admiral crescent-bullion epaulet with 13 sculpted fringe tassels."""
    parts: list[mf.Manifold] = []
    # Upper tapered admiral shoulder strap leading from collar (Y=+44) down to crescent bullion pad (Y=-4)
    strap_L = np.array([[-17.0, 46.0], [-20.0, 26.0], [-22.0, 4.0]])
    strap_R = np.column_stack([-strap_L[:, 0], strap_L[:, 1]])
    parts.append(build_sculpted_ribbon_mm(
        strap_L, strap_R, prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.8, z_rim_out=9.8, z_floor=6.6),
        n_s=36, n_u=20, z_base=-0.6, name="c015_ep_strap",
    ))
    # Crescent braided gold bullion collar ring framing the wide semicircular tassel fan!
    t_c = np.linspace(math.pi * 0.12, math.pi * 0.88, 17)
    cr_mid = np.column_stack([46.0 * np.cos(t_c), 2.0 - 24.0 * np.sin(t_c)])
    parts.append(_offset_centerline_ribbon(
        cr_mid, np.array([5.8 + 1.8 * math.sin(t) for t in t_c]),
        prof_baroque_keel(
            z_foot=2.4,
            z_peak_fn=lambda s: 10.6 + 0.75 * math.sin(s * 22.0 * math.pi),
            sharpness=0.32,
        ),
        n_s=58, n_u=18, z_base=-0.6, name="c015_crescent",
    ))
    # Solid sculpted royal-blue crescent cushion backing behind the anchor & Tudor rose
    cush_pts = [[0.0, 18.0]]
    for ang_d in np.linspace(18.0, 162.0, 15):
        a = math.radians(ang_d)
        cush_pts.append([46.0 * math.cos(a), 2.0 - 25.0 * math.sin(a)])
    parts.append(_sculpt_crowned_plaque(np.array(cush_pts), z_base=0.0, z_edge=4.4, z_crown=6.8, n_rings=5))

    # 13 individually sculpted drooping gold-bullion fringe tassels fanning out in a grand Royal Navy half-moon!
    for idx, ang_d in enumerate(np.linspace(12.0, 168.0, 13)):
        a = math.radians(ang_d)
        bx = 46.0 * math.cos(a)
        by = 2.0 - 24.0 * math.sin(a)
        # Tassel hangs mostly downward & slightly outward along radial tangent
        out_ang = -90.0 + (90.0 - ang_d) * 0.62
        tx = bx + 2.0 * math.cos(math.radians(out_ang))
        ty = by + 2.0 * math.sin(math.radians(out_ang))
        tlen = 24.0 + 4.5 * math.sin(a)
        tas = _sculpt_feather_blade(length=tlen, width=8.6, curve_x=0.0, z_foot=1.8, z_peak=9.2, n_s=20, n_u=12)
        tas = tas.rotate([0.0, 0.0, out_ang - 90.0]).translate([tx, ty, 0.0])
        knot = make_domed_bead_mm(bx, by, 3.6, 3.6, z_base=2.2, z_foot=5.8, z_peak=11.0, n_ang=18, n_rad=6)
        parts.extend([tas, knot])

    # Embossed Royal Navy fouled anchor + collar Tudor Rose button atop the strap
    parts.append(_sculpt_admiralty_anchor(0.0, -2.0, height_mm=34.0, z_base=3.4, z_peak=11.4, with_rope=False))
    parts.append(_sculpt_tudor_rose(0.0, 34.0, outer_r=11.5, z_base=3.0, z_peak=11.2))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=76.0, r_vert=130.0,
        bridges=[(-24.0, -4.0, 22.0, 3.0, 11.5, "y"), (24.0, -4.0, 22.0, 3.0, 11.5, "y"), (0.0, 26.0, 18.0, 2.8, 11.0, "x")],
        max_edge_mm=2.2,
    )


def build_c015_h04_admirals_compass_rose_belt_clasp() -> mf.Manifold:
    """C015 H04: Dramatic pierced 8-point nautical Admiralty compass-rose waist clasp with elongated R=64mm cardinal needles."""
    parts: list[mf.Manifold] = []
    # Braided Admiralty outer rope ring (leaving generous open negative-space sky between the 8 sharp compass needles!)
    parts.append(_sculpt_oval_ring(0.0, 0.0, 31.0, 31.0, 38.5, 38.5, z_foot=2.0, z_rim=10.0, n_seg=72, n_u=18, rope_waves=24))
    parts.append(_sculpt_oval_ring(0.0, 0.0, 16.5, 16.5, 20.0, 20.0, z_foot=2.2, z_rim=8.4, z_floor=6.0, n_seg=60, n_u=14, fluted=True))
    # Compact central compass dial hub (houses brooch bay & magnet pockets)
    ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([19.5 * np.cos(ang), 19.5 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=4))
    # 4 elongated razor-sharp cardinal compass needles protruding far outside the rope ring (R=66mm -> 132x132mm star!)
    card_sp = _sculpt_feather_blade(length=66.0, width=12.5, curve_x=0.0, z_foot=2.0, z_peak=10.8, n_s=34, n_u=16)
    for deg in (0.0, 90.0, 180.0, 270.0):
        parts.append(card_sp.rotate([0.0, 0.0, deg]))
    # 4 slender ordinal compass needles (NE/NW/SE/SW at R=49mm)
    ord_sp = _sculpt_feather_blade(length=49.0, width=8.6, curve_x=0.0, z_foot=2.0, z_peak=9.6, n_s=28, n_u=14)
    for deg in (45.0, 135.0, 225.0, 315.0):
        parts.append(ord_sp.rotate([0.0, 0.0, deg]))
    # Central faceted royal compass jewel + 8 perimeter cardinal rivet pearls
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 12.0, 8.8, 8.8, 5.8, 5.8, z_base=2.2, z_skirt=5.4, z_ridge=11.0, z_groove=7.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 5.4, z_base=6.2, z_girdle=9.0, z_apex=12.2))
    for k in range(8):
        a = k * (math.pi / 4.0)
        parts.append(make_domed_bead_mm(34.8 * math.cos(a), 34.8 * math.sin(a), 3.4, 3.4, z_base=2.4, z_foot=6.2, z_peak=11.0, n_ang=20, n_rad=7))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-11.0, cy=0.0, dia=6.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=11.0, cy=0.0, dia=6.2, depth=2.1)
    return _ground(m)


def build_c015_p01_tudor_rose_collar_brooch() -> mf.Manifold:
    """C015 P01: Compact double-tiered 10-petal Royal Tudor Rose collar pin with rear Ø6.2mm magnet pocket."""
    ang = np.linspace(0.0, 2.0 * math.pi, 30, endpoint=False)
    core = _sculpt_crowned_plaque(np.column_stack([12.5 * np.cos(ang), 12.5 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.6, n_rings=4)
    rose = _sculpt_tudor_rose(0.0, 0.0, outer_r=15.0, z_base=1.8, z_peak=8.8)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(core + rose))
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=2.1)
    return _ground(m)


def build_c015_p02_royal_naval_crown_button() -> mf.Manifold:
    """C015 P02: Domed Royal Navy coat button with raised fouled anchor & beaded perimeter rim."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    core = _sculpt_crowned_plaque(np.column_stack([13.0 * np.cos(ang), 13.0 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    ring = _sculpt_oval_ring(0.0, 0.0, 9.6, 9.6, 13.5, 13.5, z_foot=2.0, z_rim=7.4, z_floor=5.2, n_seg=48, n_u=14, fluted=True)
    anc = _sculpt_admiralty_anchor(0.0, 0.0, height_mm=17.5, z_base=2.6, z_peak=8.4, with_rope=False)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([core, ring, anc])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c015_p03_victorian_cuff_scallop_clasp() -> mf.Manifold:
    """C015 P03: Shell-scalloped Victorian lace-cuff keeper brooch with twin flush Z=0 stitch tunnels."""
    parts = [
        _sculpt_feather_blade(length=19.0, width=10.5, curve_x=0.0, z_foot=2.0, z_peak=7.6, n_s=20, n_u=12)
        .rotate([0.0, 0.0, deg])
        for deg in (-60.0, -30.0, 0.0, 30.0, 60.0)
    ]
    base = _sculpt_crowned_plaque(np.array([[-17.0, -6.0], [17.0, -6.0], [14.0, 12.0], [0.0, 16.0], [-14.0, 12.0]]), z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    bead = make_domed_bead_mm(0.0, 1.0, 5.2, 5.2, z_base=2.2, z_foot=5.4, z_peak=8.8, n_ang=22, n_rad=7)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base, bead] + parts)))
    m = apply_recessed_stitch_tunnel(m, cx=-8.0, cy=1.0, bar_width=3.4, bar_thick=1.45, tunnel_w=2.5, tunnel_h=1.6, pocket_len=2.8, axis="y")
    m = apply_recessed_stitch_tunnel(m, cx=8.0, cy=1.0, bar_width=3.4, bar_thick=1.45, tunnel_w=2.5, tunnel_h=1.6, pocket_len=2.8, axis="y")
    return _ground(m)


def build_c015_p04_hat_ribbon_anchor_drop() -> mf.Manifold:
    """C015 P04: Sculpted mini Admiralty anchor ribbon-tail drop weight with top jump-ring eyelet & stitch tunnel."""
    anc = _sculpt_admiralty_anchor(0.0, -2.0, height_mm=32.0, z_base=0.0, z_peak=7.6, with_rope=True)
    # Compact solid oval core behind shank so stitch tunnel has full depth
    ang = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    back = _sculpt_crowned_plaque(np.column_stack([7.5 * np.cos(ang), -4.0 + 9.5 * np.sin(ang)]), z_base=0.0, z_edge=4.2, z_crown=5.2, n_rings=3)
    eye = make_jump_ring_eyelet(0.0, 14.5, outer_r=4.2, hole_r=1.85, z_base=0.0, z_top=4.8, bevel=0.7)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([back, anc, eye])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-4.0, bar_width=3.4, bar_thick=1.4, tunnel_w=2.4, tunnel_h=1.55, pocket_len=2.6, axis="y")
    return _ground(m)


# ===========================================================================
# 7. C016 — HMS Illustrious (Royal Navy — Armored Carrier Default Gown)
# ===========================================================================
def build_c016_h01_royal_filigree_half_tiara_crest() -> mf.Manifold:
    """C016 H01 (CURVED): Lacy Royal Navy filigree half-tiara hat crest with 3 pierced trefoil arches & pearl ridge."""
    parts: list[mf.Manifold] = []
    # Delicate sweeping crescent tiara base band
    s_t = np.linspace(-1.0, 1.0, 17)
    L_b = np.column_stack([82.0 * s_t, -24.0 + 11.0 * (1.0 - s_t ** 2)])
    R_b = np.column_stack([79.0 * s_t, -12.0 + 13.0 * (1.0 - s_t ** 2)])
    parts.append(build_sculpted_ribbon_mm(
        L_b, R_b, prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=9.2, z_floor=5.8),
        n_s=64, n_u=18, z_base=-0.6, name="c016_tiara_band",
    ))
    # Central tall openwork Royal trefoil filigree arch rising to Y=+42
    c_arch = np.array([[-16.0, -4.0], [-20.0, 14.0], [-10.0, 30.0], [0.0, 42.0], [10.0, 30.0], [20.0, 14.0], [16.0, -4.0]])
    parts.append(_offset_centerline_ribbon(c_arch, np.array([3.6, 4.0, 3.8, 4.4, 3.8, 4.0, 3.6]), prof_baroque_keel(z_foot=2.0, z_peak_fn=9.8, sharpness=0.52), n_s=58, n_u=16, z_base=-0.6))
    # Twin graduated outer openwork trefoil filigree arches & sweeping baroque S-scroll volutes (mirrored)
    m_arch_r = np.array([[18.0, -6.0], [26.0, 16.0], [38.0, 28.0], [48.0, 16.0], [50.0, -10.0]])
    s_scr_r = np.array([[48.0, -8.0], [58.0, 10.0], [70.0, 12.0], [77.0, -4.0], [74.0, -18.0]])
    ma_r = _offset_centerline_ribbon(m_arch_r, np.array([3.6, 3.8, 4.0, 3.6, 3.4]), prof_baroque_keel(z_foot=2.0, z_peak_fn=9.4, sharpness=0.48), n_s=44, n_u=16, z_base=-0.6)
    ss_r = _offset_centerline_ribbon(s_scr_r, np.array([3.4, 3.6, 3.4, 3.0, 2.6]), prof_baroque_keel(z_foot=2.0, z_peak_fn=8.8, sharpness=0.45), n_s=40, n_u=14, z_base=-0.6)
    # Inner lace scroll curls tying arches into a crisp pierced Victorian tiara!
    in_r = np.array([[10.0, 8.0], [22.0, 12.0], [34.0, 6.0], [40.0, -6.0]])
    ir_r = _offset_centerline_ribbon(in_r, 2.8, prof_baroque_keel(z_foot=1.8, z_peak_fn=8.4, sharpness=0.48), n_s=32, n_u=12, z_base=-0.6)
    # Graduated row of 11 domed Victorian pearls crowning every arch apex & band node!
    pearls_r = union_all([
        make_domed_bead_mm(38.0, 32.0, 4.6, 4.6, z_base=0.0, z_foot=2.8, z_peak=10.6, n_ang=24, n_rad=8),
        make_domed_bead_mm(66.0, 15.0, 3.8, 3.8, z_base=0.0, z_foot=2.6, z_peak=9.8, n_ang=22, n_rad=7),
        make_domed_bead_mm(18.0, 22.0, 3.2, 3.2, z_base=0.0, z_foot=2.6, z_peak=9.6, n_ang=20, n_rad=7),
        make_domed_bead_mm(34.0, -8.0, 3.4, 3.4, z_base=1.0, z_foot=4.8, z_peak=10.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(62.0, -14.0, 3.0, 3.0, z_base=1.0, z_foot=4.6, z_peak=9.6, n_ang=20, n_rad=7),
    ])
    parts.append(mirror_x_union(union_all([ma_r, ss_r, ir_r, pearls_r])))
    # Central pearled cameo bezel + crown pearl pinnacle
    parts.append(make_domed_bead_mm(0.0, 46.5, 5.4, 5.4, z_base=0.0, z_foot=3.0, z_peak=11.4, n_ang=28, n_rad=9))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 14.0, 11.5, 16.5, 8.6, 12.6, 5.8, 8.6, z_base=0.0, z_skirt=3.6, z_ridge=10.4, z_groove=6.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 14.0, 5.2, 7.8, z_base=5.4, z_girdle=8.4, z_apex=11.6))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=96.0, r_vert=210.0,
        bridges=[(-52.0, -14.0, 10.4, 2.6, 11.0, "y"), (0.0, -4.0, 10.4, 2.6, 11.0, "y"), (52.0, -14.0, 10.4, 2.6, 11.0, "y")],
        max_edge_mm=2.2,
    )


def build_c016_h02_tudor_rose_carrier_wing_cameo_brooch() -> mf.Manifold:
    """C016 H02: Oval Tudor-Rose cameo brooch framed by graceful spread Royal Navy carrier-angel feathered wings."""
    parts: list[mf.Manifold] = []
    # Graceful 4-feather angelic carrier wings fanning upward & outward from oval cameo (mirrored L/R)
    wing_cfg = [
        (56.0, 13.0, -12.0, -64.0, 16.0, 12.0),
        (50.0, 12.0, -9.0, -76.0, 18.0, 3.0),
        (42.0, 11.0, -6.0, -90.0, 17.0, -6.0),
        (32.0, 9.8, -4.0, -106.0, 15.0, -14.0),
    ]
    feathers_r = [
        _sculpt_feather_blade(length=ln, width=wd, curve_x=cx, z_foot=1.8, z_peak=9.6 - 0.35 * idx, n_s=34, n_u=16)
        .rotate([0.0, 0.0, rot]).translate([tx, ty, 0.0])
        for idx, (ln, wd, cx, rot, tx, ty) in enumerate(wing_cfg)
    ]
    # Sweeping inner covert feather scroll tying wing base into cameo bezel
    cov_r = _offset_centerline_ribbon(
        np.array([[18.0, 14.0], [34.0, 22.0], [48.0, 18.0]]), np.array([4.4, 4.0, 2.4]),
        prof_baroque_keel(z_foot=2.2, z_peak_fn=10.2, sharpness=0.52), n_s=30, n_u=14, z_base=-0.6,
    )
    parts.append(mirror_x_union(union_all([cov_r] + feathers_r)))

    # Oval pearl-studded Victorian cameo frame + high-relief Tudor Rose
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([26.0 * np.cos(ang), 32.0 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=5))
    parts.append(_sculpt_oval_ring(0.0, 0.0, 21.0, 26.5, 27.5, 33.5, z_foot=2.2, z_rim=10.2, z_floor=7.0, n_seg=68, n_u=18, fluted=True))
    for k in range(16):
        a = k * (2.0 * math.pi / 16.0)
        parts.append(make_domed_bead_mm(24.4 * math.cos(a), 30.0 * math.sin(a), 2.5, 2.5, z_base=3.0, z_foot=6.6, z_peak=11.0, n_ang=18, n_rad=6))
    parts.append(_sculpt_tudor_rose(0.0, 0.0, outer_r=19.5, z_base=3.0, z_peak=11.6))
    # Lower filigree drop pearl & upper royal crown pearl
    parts.append(make_domed_bead_mm(0.0, 36.5, 4.6, 4.6, z_base=0.0, z_foot=2.8, z_peak=10.4, n_ang=22, n_rad=7))
    parts.append(make_faceted_diamond_gem_mm(0.0, -39.0, 6.2, 9.8, z_base=0.0, z_girdle=5.8, z_apex=10.4))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-15.0, cy=0.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=15.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c016_h03_scalloped_ribbon_bow_filigree_clasp() -> mf.Manifold:
    """C016 H03: Flowing pierced baroque double-looped ribbon bow clasp with lace-scalloped trailing streamers."""
    parts: list[mf.Manifold] = []
    # Openwork upper & lower silk ribbon bow loops on +X (mirrored for dramatic airy 4-window bow silhouette!)
    bow_top_r = np.array([
        [6.0, 6.0], [24.0, 24.0], [48.0, 30.0], [64.0, 18.0],
        [60.0, 2.0], [40.0, -2.0], [10.0, 0.0],
    ])
    bt_r = _offset_centerline_ribbon(
        bow_top_r, np.array([4.4, 5.2, 5.6, 5.2, 4.8, 4.2, 4.0]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=9.6, z_rim_out=10.2, z_floor=6.4),
        n_s=58, n_u=18, z_base=-0.8, name="c016_bow_loop",
    )
    # Trailing scalloped Victorian ribbon streamer cascading down & outward to Y=-42
    tail_r = np.array([
        [7.0, -4.0], [18.0, -16.0], [32.0, -26.0], [44.0, -38.0], [34.0, -46.0],
    ])
    tl_r = _offset_centerline_ribbon(
        tail_r, np.array([4.6, 5.6, 6.4, 6.0, 2.2]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=9.0, z_rim_out=9.4, z_floor=6.0),
        n_s=44, n_u=18, z_base=-0.8, name="c016_bow_tail",
    )
    # Delicate pearl lace-scallop edge beads along outer bow loop & streamer edge
    scallops_r = union_all([
        make_domed_bead_mm(px, py, 3.2, 3.2, z_base=0.0, z_foot=2.6, z_peak=9.4, n_ang=20, n_rad=7)
        for (px, py) in [(36.0, 30.0), (55.0, 26.0), (65.0, 11.0), (38.0, -24.0), (45.0, -35.0)]
    ])
    parts.append(mirror_x_union(union_all([bt_r, tl_r, scallops_r])))

    # Central faceted silk ribbon knot cushion + pearled brooch bezel
    knot_xy = np.array([[0.0, 17.0], [-18.0, 11.0], [-18.0, -11.0], [0.0, -17.0], [18.0, -11.0], [18.0, 11.0]])
    parts.append(_sculpt_crowned_plaque(knot_xy, z_base=0.0, z_edge=4.6, z_crown=6.8, n_rings=5))
    parts.append(_sculpt_oval_ring(0.0, 0.0, 11.0, 11.0, 16.5, 16.5, z_foot=2.6, z_rim=10.6, z_floor=7.4, n_seg=48, n_u=16, fluted=True))
    parts.append(make_domed_bead_mm(0.0, 0.0, 8.8, 8.8, z_base=3.0, z_foot=6.4, z_peak=12.0, n_ang=32, n_rad=10))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-10.5, cy=0.0, dia=6.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=10.5, cy=0.0, dia=6.2, depth=2.1)
    return _ground(m)


def build_c016_h04_victorian_pearled_sleeve_medallion() -> mf.Manifold:
    """C016 H04 (CURVED): Arched Victorian pearled lace-cuff sleeve medallion with sweeping openwork drop-lace loops."""
    parts: list[mf.Manifold] = []
    # Arched Victorian butterfly-lace filigree wings curving UP over the sleeve & sweeping DOWN into twin drop-pearl loops!
    wing_up = np.array([[16.0, 20.0], [34.0, 32.0], [56.0, 24.0], [68.0, 4.0], [58.0, -14.0], [36.0, -6.0], [18.0, 2.0]])
    w_r = _offset_centerline_ribbon(wing_up, np.array([4.0, 4.4, 4.2, 4.6, 4.0, 3.6, 3.8]), prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.4, z_rim_out=9.8, z_floor=6.4), n_s=58, n_u=16, z_base=-0.6)
    # Graceful pierced lower teardrop lace swag cascading down to Y=-38 on each flank!
    swag_r = np.array([[16.0, -8.0], [34.0, -24.0], [46.0, -40.0], [28.0, -36.0], [14.0, -18.0]])
    sw_r = _offset_centerline_ribbon(swag_r, np.array([3.6, 3.8, 3.2, 3.2, 3.4]), prof_baroque_keel(z_foot=2.0, z_peak_fn=9.0, sharpness=0.48), n_s=44, n_u=14, z_base=-0.6)
    bar_r = build_sculpted_ribbon_mm([[16.0, 4.0], [58.0, 0.0]], [[16.0, 14.0], [58.0, 10.0]], prof_baroque_keel(z_foot=2.4, z_peak_fn=8.8, sharpness=0.45), n_s=28, n_u=14, z_base=-0.6)
    pearls_r = union_all([
        make_domed_bead_mm(px, py, pr, pr, z_base=1.5, z_foot=5.2, z_peak=10.6, n_ang=20, n_rad=7)
        for (px, py, pr) in [(36.0, 32.0, 3.8), (58.0, 22.0, 3.4), (68.0, 4.0, 4.2), (46.0, -42.0, 4.4), (40.0, 8.0, 4.2)]
    ])
    parts.append(mirror_x_union(union_all([w_r, sw_r, bar_r, pearls_r])))
    # Central oval 14-pearl Victorian cameo medallion crowning the arched lace cuff!
    ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([22.0 * np.cos(ang), 8.0 + 26.0 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=6.4, n_rings=5))
    parts.append(_sculpt_oval_ring(0.0, 8.0, 16.5, 20.5, 22.5, 27.0, z_foot=2.4, z_rim=10.4, z_floor=7.2, n_seg=60, n_u=16, fluted=True))
    for k in range(14):
        a = k * (2.0 * math.pi / 14.0)
        parts.append(make_domed_bead_mm(19.5 * math.cos(a), 8.0 + 23.8 * math.sin(a), 2.5, 2.5, z_base=3.0, z_foot=6.8, z_peak=11.0, n_ang=18, n_rad=6))
    parts.append(make_domed_bead_mm(0.0, 8.0, 11.0, 14.0, z_base=3.0, z_foot=6.4, z_peak=12.4, n_ang=32, n_rad=10))
    # Central hanging pearl drop at bottom of cameo
    parts.append(make_domed_bead_mm(0.0, -24.0, 5.4, 7.6, z_base=0.0, z_foot=3.2, z_peak=10.6, n_ang=24, n_rad=8))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=50.0, r_vert=None,
        bridges=[(-34.0, 8.0, 18.0, 2.8, 11.0, "y"), (34.0, 8.0, 18.0, 2.8, 11.0, "y")],
        max_edge_mm=2.0,
    )


def build_c016_p01_pearl_trefoil_hair_comb_accent() -> mf.Manifold:
    """C016 P01: Pierced 3-pearl Victorian trefoil hair ornament with MW_66 rear hair-clip tunnel."""
    parts = [
        _sculpt_oval_ring(0.0, 7.0, 6.2, 6.2, 11.2, 11.2, z_foot=2.0, z_rim=7.6, n_seg=36, n_u=14, fluted=True),
        mirror_x_union(_sculpt_oval_ring(10.5, -5.0, 5.4, 5.4, 9.8, 9.8, z_foot=2.0, z_rim=7.4, n_seg=36, n_u=14, fluted=True)),
        _sculpt_crowned_plaque(np.array([[-13.0, -9.0], [13.0, -9.0], [11.0, 9.0], [0.0, 14.0], [-11.0, 9.0]]), z_base=0.0, z_edge=4.4, z_crown=5.6, n_rings=4),
        make_domed_bead_mm(0.0, 7.0, 4.6, 4.6, z_base=2.4, z_foot=5.4, z_peak=9.4, n_ang=24, n_rad=7),
        mirror_x_union(make_domed_bead_mm(10.5, -5.0, 4.0, 4.0, z_base=2.4, z_foot=5.2, z_peak=8.8, n_ang=22, n_rad=7)),
    ]
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = _apply_hair_clip_slot(m, cx=0.0, cy=-1.0, wide=True)
    return _ground(m)


def build_c016_p02_gown_lace_pearl_button() -> mf.Manifold:
    """C016 P02: Scalloped daisy-pearl Victorian bodice button with flush Z=0 stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    core = _sculpt_crowned_plaque(np.column_stack([12.0 * np.cos(ang), 12.0 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    pearls = [
        make_domed_bead_mm(10.5 * math.cos(k * math.pi / 4.0), 10.5 * math.sin(k * math.pi / 4.0), 3.4, 3.4, z_base=0.0, z_foot=3.2, z_peak=7.6, n_ang=18, n_rad=6)
        for k in range(8)
    ]
    ctr = make_domed_bead_mm(0.0, 0.0, 5.8, 5.8, z_base=2.4, z_foot=5.4, z_peak=9.2, n_ang=28, n_rad=8)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([core, ctr] + pearls)))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c016_p03_scalloped_sash_drop_charm() -> mf.Manifold:
    """C016 P03: Teardrop openwork filigree gown sash pendant with top jump-ring eyelet & flush stitch tunnel."""
    t = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    # Teardrop contour
    x_o = 13.0 * np.sin(t) * (0.72 - 0.28 * np.cos(t))
    y_o = 18.0 * np.cos(t)
    outer = _ensure_ccw(np.column_stack([x_o, y_o]))
    inner = _ensure_ccw(np.column_stack([x_o * 0.56, y_o * 0.62]))
    ring = build_closed_ring_ribbon_mm(inner, outer, prof_concave_fluted_band(z_foot=1.8, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.4), n_u=14, z_base=-0.5)
    core = _sculpt_crowned_plaque(np.column_stack([x_o * 0.72, y_o * 0.74]), z_base=0.0, z_edge=4.2, z_crown=5.2, n_rings=4)
    gem = make_domed_bead_mm(0.0, -3.5, 5.8, 7.6, z_base=2.4, z_foot=5.2, z_peak=9.2, n_ang=24, n_rad=8)
    eye = make_jump_ring_eyelet(0.0, 20.5, outer_r=4.2, hole_r=1.85, z_base=0.0, z_top=4.8, bevel=0.7)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([core, ring, gem, eye])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-3.0, bar_width=3.4, bar_thick=1.4, tunnel_w=2.5, tunnel_h=1.55, pocket_len=2.8, axis="y")
    return _ground(m)


# ===========================================================================
# 8. C017 — FFNF Richelieu (Iris Libre — Cardinal Battleship Default)
# ===========================================================================
def build_c017_h01_iris_fleur_sun_cross_diadem() -> mf.Manifold:
    """C017 H01 (CURVED): Soaring Iris Libre tall fleur-de-lis & 10-ray radiant sunburst-cross cardinal diadem."""
    parts: list[mf.Manifold] = []
    # Curved cardinal brow diadem arch band
    s_b = np.linspace(-1.0, 1.0, 17)
    L_hb = np.column_stack([80.0 * s_b, -34.0 + 14.0 * (1.0 - s_b ** 2)])
    R_hb = np.column_stack([78.0 * s_b, -18.0 + 18.0 * (1.0 - s_b ** 2)])
    parts.append(build_sculpted_ribbon_mm(
        L_hb, R_hb, prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.0, z_rim_out=9.6, z_floor=6.2),
        n_s=64, n_u=18, z_base=-0.6, name="c017_diadem_band",
    ))
    # Grand soaring central Iris Libre Fleur-de-Lis spire rising proudly to Y=+72!
    parts.append(_sculpt_fleur_de_lis(0.0, 32.0, height_mm=66.0, z_base=0.0, z_peak=11.4))
    # 10 alternating long & short radiant ecclesiastical sunburst spikes fanning across a 150-degree arc!
    ray_specs = [
        (16.0, 62.0, 9.4), (30.0, 44.0, 7.6), (44.0, 56.0, 8.8), (58.0, 40.0, 7.2), (72.0, 48.0, 8.0),
    ]
    rays_r = [
        _sculpt_feather_blade(length=rlen, width=rw, curve_x=0.0, z_foot=2.0, z_peak=10.2, n_s=28, n_u=14)
        .rotate([0.0, 0.0, -ang_d]).translate([14.0 * math.sin(math.radians(ang_d)), -4.0 + 10.0 * math.cos(math.radians(ang_d)), 0.0])
        for ang_d, rlen, rw in ray_specs
    ]
    # Pierced gothic halo arc uniting the sunburst rays cleanly into one rigid cathedral diadem!
    arc_t = np.linspace(-1.18, 1.18, 19)
    arc_mid = np.column_stack([46.0 * np.sin(arc_t), -16.0 + 46.0 * np.cos(arc_t)])
    parts.append(_offset_centerline_ribbon(arc_mid, 3.6, prof_baroque_keel(z_foot=2.0, z_peak_fn=9.4, sharpness=0.58), n_s=58, n_u=16, z_base=-0.6))
    parts.append(mirror_x_union(union_all(rays_r)))
    # Central Cardinal crimson diamond bezel + side fleur-de-lis brow studs
    parts.append(make_beveled_diamond_bezel_mm(0.0, -8.0, 12.0, 16.0, 9.0, 12.2, 6.0, 8.4, z_base=1.5, z_skirt=5.0, z_ridge=11.0, z_groove=6.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, -8.0, 5.2, 7.4, z_base=6.0, z_girdle=9.0, z_apex=12.4))
    parts.append(mirror_x_union(make_domed_bead_mm(46.0, -18.0, 4.0, 4.0, z_base=1.5, z_foot=5.0, z_peak=10.4, n_ang=22, n_rad=7)))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=88.0, r_vert=190.0,
        bridges=[(-48.0, -22.0, 10.4, 2.6, 11.0, "y"), (0.0, -10.0, 10.4, 2.6, 11.0, "y"), (48.0, -22.0, 10.4, 2.6, 11.0, "y")],
        max_edge_mm=2.2,
    )


def build_c017_h02_cardinals_triple_cross_mantle_clasp() -> mf.Manifold:
    """C017 H02: Cardinal Richelieu's triple-cross ecclesiastical cloak clasp with Lorraine double-cross & twin fleurs."""
    parts: list[mf.Manifold] = []
    # Central towering Cardinal Lorraine double-barred cross (tall stem + upper short bar + main wide bar)
    stem_L = np.array([[-5.8, -42.0], [-4.8, 0.0], [-5.2, 34.0], [-0.8, 44.0]])
    stem_R = np.column_stack([-stem_L[:, 0], stem_L[:, 1]])
    parts.append(build_sculpted_ribbon_mm(stem_L, stem_R, prof_concave_fluted_band(z_foot=2.2, z_rim_in=10.2, z_rim_out=10.2, z_floor=7.0), n_s=44, n_u=18, z_base=-0.8, min_tip_w_mm=1.4))
    # Upper short Lorraine crossbar (Y=+22) & main wide crossbeam (Y=+2)
    b1_L = np.array([[-20.0, 17.5], [0.0, 18.5], [20.0, 17.5]])
    b1_R = np.array([[-20.0, 26.5], [0.0, 25.5], [20.0, 26.5]])
    b2_L = np.array([[-32.0, -4.5], [0.0, -3.5], [32.0, -4.5]])
    b2_R = np.array([[-32.0, 7.5], [0.0, 6.5], [32.0, 7.5]])
    parts.append(build_sculpted_ribbon_mm(b1_L, b1_R, prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.8, z_rim_out=9.8, z_floor=6.8), n_s=36, n_u=16, z_base=-0.8))
    parts.append(build_sculpted_ribbon_mm(b2_L, b2_R, prof_concave_fluted_band(z_foot=2.2, z_rim_in=10.2, z_rim_out=10.2, z_floor=7.0), n_s=44, n_u=16, z_base=-0.8))
    # 4 diagonal sunburst rays bursting behind the central cross intersection
    for deg in (45.0, 135.0, 225.0, 315.0):
        parts.append(_sculpt_feather_blade(length=28.0, width=8.4, curve_x=0.0, z_foot=1.8, z_peak=9.0, n_s=22, n_u=12).rotate([0.0, 0.0, deg]).translate([0.0, 2.0, 0.0]))
    # Twin gothic arched filigree cloak-bridge loops connecting left & right Fleur-de-Lis mantle clasps!
    br_up = np.array([[22.0, 6.0], [36.0, 16.0], [50.0, 8.0]])
    br_lo = np.array([[22.0, -4.0], [36.0, -14.0], [50.0, -6.0]])
    bu_r = _offset_centerline_ribbon(br_up, 3.6, prof_baroque_keel(z_foot=2.0, z_peak_fn=9.0, sharpness=0.52), n_s=30, n_u=14, z_base=-0.6)
    bl_r = _offset_centerline_ribbon(br_lo, 3.6, prof_baroque_keel(z_foot=2.0, z_peak_fn=9.0, sharpness=0.52), n_s=30, n_u=14, z_base=-0.6)
    # Flanking oval Fleur-de-Lis side cloak medallions at X = ±54
    side_ring = _sculpt_oval_ring(54.0, 1.0, 12.0, 16.0, 17.5, 22.0, z_foot=2.0, z_rim=9.8, z_floor=6.8, n_seg=48, n_u=16, fluted=True)
    ang_s = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    side_core = _sculpt_crowned_plaque(np.column_stack([54.0 + 15.5 * np.cos(ang_s), 1.0 + 19.5 * np.sin(ang_s)]), z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    side_fdl = _sculpt_fleur_de_lis(54.0, 1.0, height_mm=32.0, z_base=2.6, z_peak=10.8)
    parts.append(mirror_x_union(union_all([bu_r, bl_r, side_ring, side_core, side_fdl])))
    # Central sunburst diamond jewel at cross heart
    parts.append(make_faceted_diamond_gem_mm(0.0, 2.0, 8.2, 10.8, z_base=3.0, z_girdle=8.0, z_apex=12.0))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=2.0, length=32.5, width=5.6, depth=1.85, angle_deg=90.0)
    m = apply_magnet_pocket(m, cx=-54.0, cy=1.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=54.0, cy=1.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c017_h03_rose_window_gothic_corset_crest() -> mf.Manifold:
    """C017 H03: Notre-Dame inspired pierced Gothic rose-window & lancet-arch corset crest with fleur-de-lis waist drop."""
    parts: list[mf.Manifold] = []
    # Main circular pierced cathedral rose-window outer rim (at Y=+16, R=44mm -> dramatic radial openwork!)
    cy_rw = 16.0
    parts.append(_sculpt_oval_ring(0.0, cy_rw, 36.5, 36.5, 44.5, 44.5, z_foot=2.0, z_rim=10.0, z_floor=6.8, n_seg=80, n_u=18, fluted=True))
    parts.append(_sculpt_oval_ring(0.0, cy_rw, 16.0, 16.0, 21.0, 21.0, z_foot=2.2, z_rim=9.4, z_floor=6.6, n_seg=60, n_u=16, fluted=True))
    # 8 radial Gothic tracery spoke mullions + 8 pierced trefoil cusped lancet arches inside the rose window!
    for k in range(8):
        a = k * (math.pi / 4.0)
        ca, sa = math.cos(a), math.sin(a)
        sp_mid = np.array([[16.0 * ca, cy_rw + 16.0 * sa], [28.0 * ca, cy_rw + 28.0 * sa], [41.0 * ca, cy_rw + 41.0 * sa]])
        parts.append(_offset_centerline_ribbon(sp_mid, np.array([2.8, 3.0, 3.4]), prof_baroque_keel(z_foot=2.0, z_peak_fn=9.6, sharpness=0.65), n_s=24, n_u=12, z_base=-0.6))
        # Outer gothic cusp trefoil finial bud every 45 deg
        a_mid = a + math.pi / 8.0
        parts.append(make_domed_bead_mm(44.5 * math.cos(a_mid), cy_rw + 44.5 * math.sin(a_mid), 3.4, 3.4, z_base=0.0, z_foot=2.6, z_peak=9.8, n_ang=20, n_rad=7))
        # Pointed trefoil lancet arch spanning between adjacent spokes
        ar_t = np.linspace(0.0, 1.0, 7)
        a_s = a + ar_t * (math.pi / 4.0)
        r_arch = 26.5 + 8.5 * np.sin(ar_t * math.pi)
        arch_pts = np.column_stack([r_arch * np.cos(a_s), cy_rw + r_arch * np.sin(a_s)])
        parts.append(_offset_centerline_ribbon(arch_pts, 2.4, prof_baroque_keel(z_foot=1.8, z_peak_fn=8.8, sharpness=0.60), n_s=22, n_u=12, z_base=-0.6))

    # Central solid rose-window medallion hub (houses rear brooch bay) + sunburst 8-pt star
    ang_c = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([20.0 * np.cos(ang_c), cy_rw + 20.0 * np.sin(ang_c)]), z_base=0.0, z_edge=4.4, z_crown=6.2, n_rings=4))
    parts.append(make_radial_star_mm(0.0, cy_rw, 8, 17.5, 13.0, 7.2, z_base=2.2, z_skirt=5.4, z_valley=7.2, z_apex=11.8))

    # Pointed Gothic lancet-arch lower apron framing a hanging Iris Libre Fleur-de-Lis waist drop down to Y=-64!
    ap_r = np.array([[34.0, -8.0], [26.0, -32.0], [12.0, -50.0], [0.0, -64.0]])
    parts.append(mirror_x_union(_offset_centerline_ribbon(ap_r, np.array([4.4, 4.2, 3.6, 2.0]), prof_concave_fluted_band(z_foot=2.0, z_rim_in=9.6, z_rim_out=9.8, z_floor=6.6), n_s=38, n_u=16, z_base=-0.8)))
    parts.append(_sculpt_fleur_de_lis(0.0, -34.0, height_mm=44.0, z_base=0.0, z_peak=10.8))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=cy_rw, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=-32.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=0.0, cy=cy_rw, dia=8.2, depth=2.1)
    return _ground(m)


def build_c017_h04_gold_trimmed_gauntlet_plate() -> mf.Manifold:
    """C017 H04 (CURVED): Sleek narrow pierced Gothic cathedral-lancet & Fleur-de-Lis Iris Paladin gauntlet plate."""
    parts: list[mf.Manifold] = []
    # Slender narrow tapered Gothic cathedral-spire forearm frame (~74x140mm flat -> ~68x140mm wrapped, 4 pierced lancet windows!)
    outer = np.array([
        [0.0, 70.0], [-18.0, 48.0], [-30.0, 16.0], [-32.0, -18.0],
        [-38.0, -48.0], [-20.0, -60.0], [0.0, -68.0],
        [20.0, -60.0], [38.0, -48.0], [32.0, -18.0], [30.0, 16.0], [18.0, 48.0],
    ])
    inner = _offset_polygon_inward(outer, 7.6)
    parts.append(build_closed_ring_ribbon_mm(
        _subdivide_fixed(inner, 6), _subdivide_fixed(outer, 6),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.8, z_rim_out=10.6, z_floor=6.8),
        n_u=18, z_base=-0.8, name="c017_gnt_rim",
    ))
    # Bold solid central Paladin cathedral spine beam (X=±9.5mm -> backs rear strap bridges 100% flush!)
    sp_L = np.array([[-3.0, -66.0], [-9.5, -48.0], [-10.0, 0.0], [-9.5, 42.0], [-2.0, 68.0]])
    sp_R = np.column_stack([-sp_L[:, 0], sp_L[:, 1]])
    parts.append(build_sculpted_ribbon_mm(
        sp_L, sp_R,
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=10.2, z_rim_out=10.2, z_floor=7.4),
        n_s=52, n_u=18, z_base=-0.6, min_tip_w_mm=2.0, name="c017_gnt_spine",
    ))
    # Twin horizontal Gothic cathedral transom bars dividing the open flank into 4 crisp pierced lancet stained-glass windows!
    for yt, hwt in [(18.0, 27.0), (-22.0, 31.0)]:
        parts.append(build_sculpted_ribbon_mm(
            [[-hwt, yt - 4.4], [0.0, yt - 5.2], [hwt, yt - 4.4]],
            [[-hwt, yt + 4.4], [0.0, yt + 5.2], [hwt, yt + 4.4]],
            prof_baroque_keel(z_foot=2.2, z_peak_fn=9.8, sharpness=0.65),
            n_s=32, n_u=14, z_base=-0.6, name="c017_gnt_transom",
        ))
    # Gothic trefoil arch cusps protruding delicately from outer rim into the upper & lower lancet windows
    cusp_r = union_all([
        make_domed_bead_mm(27.0, 18.0, 3.4, 3.4, z_base=1.5, z_foot=5.4, z_peak=11.0, n_ang=20, n_rad=7),
        make_domed_bead_mm(31.0, -22.0, 3.4, 3.4, z_base=1.5, z_foot=5.4, z_peak=11.0, n_ang=20, n_rad=7),
        make_domed_bead_mm(34.5, -48.0, 3.6, 3.6, z_base=1.5, z_foot=5.4, z_peak=11.2, n_ang=20, n_rad=7),
    ])
    parts.append(mirror_x_union(cusp_r))
    # Central high-relief French Fleur-de-Lis armor crest + knuckle & wrist cathedral star finials
    parts.append(_sculpt_fleur_de_lis(0.0, -2.0, height_mm=46.0, z_base=3.2, z_peak=12.4))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 44.0, 11.0, 7.5, 11.0, 2.8, 2.8, z_base=3.0, z_skirt=6.6, z_valley=8.4, z_apex=11.8))
    parts.append(make_orthogonal_4pt_star_mm(0.0, -44.0, 11.0, 7.5, 11.0, 2.8, 2.8, z_base=3.0, z_skirt=6.6, z_valley=8.4, z_apex=11.8))

    # Twin curved forearm strap bridges seated 100% behind solid central Paladin spine (zero overhang into pierced lancets!)
    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=42.0, r_vert=None,
        bridges=[(0.0, 22.0, 22.0, 3.0, 10.5, "x"), (0.0, -24.0, 22.0, 3.0, 10.5, "x")],
        max_edge_mm=2.2,
    )


def build_c017_p01_iris_fleur_de_lis_collar_pin() -> mf.Manifold:
    """C017 P01: Crisp 3-petal sculpted Iris Libre French fleur-de-lis lapel pin with rear Ø6.2mm magnet pocket."""
    fdl = _sculpt_fleur_de_lis(0.0, 0.0, height_mm=34.0, z_base=0.0, z_peak=8.6)
    ang = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    back = _sculpt_crowned_plaque(np.column_stack([9.5 * np.cos(ang), -3.0 + 11.0 * np.sin(ang)]), z_base=0.0, z_edge=4.2, z_crown=5.2, n_rings=3)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(back + fdl))
    m = apply_magnet_pocket(m, cx=0.0, cy=-3.0, dia=6.2, depth=2.1)
    return _ground(m)


def build_c017_p02_cathedral_cross_coat_button() -> mf.Manifold:
    """C017 P02: Domed Cardinal tunic button with recessed sun-cross & beaded perimeter ring."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    core = _sculpt_crowned_plaque(np.column_stack([13.2 * np.cos(ang), 13.2 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    ring = _sculpt_oval_ring(0.0, 0.0, 9.8, 9.8, 13.6, 13.6, z_foot=2.0, z_rim=7.6, z_floor=5.4, n_seg=48, n_u=14, fluted=True)
    star = make_radial_star_mm(0.0, 0.0, 4, 9.5, 9.5, 3.2, z_base=2.8, z_skirt=5.4, z_valley=6.8, z_apex=9.2)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([core, ring, star])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c017_p03_mantle_ribbon_sun_medallion() -> mf.Manifold:
    """C017 P03: Radiating 8-ray Iris Libre mini sun-burst sash medallion with flush Z=0 stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
    core = _sculpt_crowned_plaque(np.column_stack([12.5 * np.cos(ang), 12.5 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.6, n_rings=4)
    sun = make_radial_star_mm(0.0, 0.0, 8, 18.5, 13.5, 7.6, z_base=0.0, z_skirt=3.6, z_valley=5.8, z_apex=9.2)
    bead = make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=3.0, z_foot=6.2, z_peak=9.8, n_ang=24, n_rad=7)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([core, sun, bead])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c017_p04_iris_banner_tassel_finial() -> mf.Manifold:
    """C017 P04: Fleur-de-lis bell finial cap for Cardinal cape cords with top jump-ring eyelet & stitch tunnel."""
    fdl = _sculpt_fleur_de_lis(0.0, -4.0, height_mm=30.0, z_base=0.0, z_peak=8.2)
    ang = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    core = _sculpt_crowned_plaque(np.column_stack([9.0 * np.cos(ang), -4.0 + 10.0 * np.sin(ang)]), z_base=0.0, z_edge=4.2, z_crown=5.2, n_rings=3)
    eye = make_jump_ring_eyelet(0.0, 15.5, outer_r=4.2, hole_r=1.85, z_base=0.0, z_top=4.8, bevel=0.7)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([core, fdl, eye])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-4.0, bar_width=3.4, bar_thick=1.4, tunnel_w=2.5, tunnel_h=1.55, pocket_len=2.8, axis="y")
    return _ground(m)


# ===========================================================================
# 9. C018 — USS Helena CL-50 (Eagle Union — Light Cruiser Default Uniform)
# ===========================================================================
def build_c018_h01_sg_radar_scope_dial_hair_clip() -> mf.Manifold:
    """C018 H01 (ASYMMETRIC): Pierced openwork SG-Radar circular scope hair clip with long angled antenna mast & parabolic dish."""
    parts: list[mf.Manifold] = []
    # Openwork circular SG-Radar scope rings centered at (-14, -6) with TRUE pierced negative-space quadrants!
    cx, cy = -14.0, -6.0
    parts.append(_sculpt_oval_ring(cx, cy, 24.5, 24.5, 31.5, 31.5, z_foot=2.0, z_rim=10.2, z_floor=6.8, n_seg=68, n_u=18, fluted=True))
    parts.append(_sculpt_oval_ring(cx, cy, 13.5, 13.5, 16.8, 16.8, z_foot=2.2, z_rim=8.6, z_floor=6.2, n_seg=56, n_u=14, fluted=True))
    # Compact solid central radar rotor hub (houses MW_66 hair-clip slot!)
    ang = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([cx + 14.5 * np.cos(ang), cy + 14.5 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=4))
    # Openwork crosshair reticle struts + 4 telemetry lug brackets
    for deg in (0.0, 90.0):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(_offset_centerline_ribbon(np.array([[cx - 29.0 * ca, cy - 29.0 * sa], [cx + 29.0 * ca, cy + 29.0 * sa]]), 2.2, prof_baroque_keel(z_foot=2.2, z_peak_fn=9.2, sharpness=0.62), n_s=30, n_u=12, z_base=-0.6))
    for deg in (0.0, 90.0, 180.0, 270.0):
        a = math.radians(deg)
        parts.append(make_domed_bead_mm(cx + 32.5 * math.cos(a), cy + 32.5 * math.sin(a), 3.8, 3.8, z_base=0.0, z_foot=2.8, z_peak=9.8, n_ang=20, n_rad=7))

    # Dramatic long ASYMMETRIC SG-Radar mast & wide curved parabolic dipole antenna dish extending far to +X/+Y!
    sw_a = math.radians(24.0)
    ca, sa = math.cos(sw_a), math.sin(sw_a)
    sw_mid = np.array([[cx - 10.0 * ca, cy - 10.0 * sa], [cx + 28.0 * ca, cy + 28.0 * sa], [cx + 68.0 * ca, cy + 68.0 * sa]])
    parts.append(_offset_centerline_ribbon(sw_mid, np.array([2.4, 3.2, 2.2]), prof_baroque_keel(z_foot=2.2, z_peak_fn=11.4, sharpness=0.72), n_s=44, n_u=14, z_base=-0.6))
    # Parabolic SG-Radar open lattice dish + twin side transmitter horns!
    nx, ny = -sa, ca
    dish_mid = np.array([
        [cx + 56.0 * ca - 24.0 * nx, cy + 56.0 * sa - 24.0 * ny],
        [cx + 64.0 * ca - 12.0 * nx, cy + 64.0 * sa - 12.0 * ny],
        [cx + 68.0 * ca, cy + 68.0 * sa],
        [cx + 64.0 * ca + 12.0 * nx, cy + 64.0 * sa + 12.0 * ny],
        [cx + 56.0 * ca + 24.0 * nx, cy + 56.0 * sa + 24.0 * ny],
    ])
    parts.append(_offset_centerline_ribbon(dish_mid, np.array([2.4, 3.2, 3.8, 3.2, 2.4]), prof_concave_fluted_band(z_foot=2.0, z_rim_in=10.6, z_rim_out=10.6, z_floor=7.4), n_s=42, n_u=16, z_base=-0.6))
    # Support guy-struts triangulating the radar dish back onto the scope ring cleanly
    for sgn in (-1.0, 1.0):
        st_m = np.array([[cx + 26.0 * ca + sgn * 14.0 * nx, cy + 26.0 * sa + sgn * 14.0 * ny], [cx + 60.0 * ca + sgn * 16.0 * nx, cy + 60.0 * sa + sgn * 16.0 * ny]])
        parts.append(_offset_centerline_ribbon(st_m, 2.0, prof_baroque_keel(z_foot=2.0, z_peak_fn=9.2, sharpness=0.58), n_s=24, n_u=12, z_base=-0.6))
    # Central dial hub + glowing radar blip cabochons
    parts.append(make_domed_bead_mm(cx, cy, 6.2, 6.2, z_base=3.0, z_foot=6.4, z_peak=12.0, n_ang=26, n_rad=8))
    parts.append(make_domed_bead_mm(cx + 15.0, cy + 12.0, 3.0, 3.0, z_base=2.2, z_foot=5.4, z_peak=10.4, n_ang=18, n_rad=6))
    parts.append(make_domed_bead_mm(cx - 15.0, cy + 11.0, 2.6, 2.6, z_base=2.2, z_foot=5.2, z_peak=10.0, n_ang=18, n_rad=6))

    m = clip_flat_back_mm(union_all(parts))
    m = _apply_hair_clip_slot(m, cx=cx, cy=cy, wide=True)
    m = apply_magnet_pocket(m, cx=cx + 26.0 * ca, cy=cy + 26.0 * sa, dia=6.2, depth=2.1)
    return _ground(m)


def build_c018_h02_sailor_star_anchor_tie_clasp() -> mf.Manifold:
    """C018 H02: Slender Eagle Union sailor neckerchief slide clasp (48x98mm) with twin lanyard rings, anchor & 5-pt star."""
    parts: list[mf.Manifold] = []
    # Sleek slender vertical sailor scarf-slide profile (exact X-symmetric!)
    poly = np.array([
        [0.0, 38.0], [-14.0, 48.0], [-23.0, 36.0], [-21.0, -8.0],
        [-16.0, -34.0], [0.0, -50.0], [16.0, -34.0],
        [21.0, -8.0], [23.0, 36.0], [14.0, 48.0],
    ])
    parts.append(_sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=6.2, n_rings=5))
    poly_in = _offset_polygon_inward(poly, 5.2)
    parts.append(build_closed_ring_ribbon_mm(
        _subdivide_fixed(poly_in, 5), _subdivide_fixed(poly, 5),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.8, z_rim_out=10.2, z_floor=6.8),
        n_u=16, z_base=-0.8, name="c018_tie_rim",
    ))
    # Symmetrical Admiralty anchor + proud 5-point Eagle Union star + twin lower neckerchief lanyard rings!
    parts.append(_sculpt_admiralty_anchor(0.0, -4.0, height_mm=54.0, z_base=2.8, z_peak=10.6, with_rope=False))
    parts.append(make_radial_star_mm(0.0, 8.0, 5, 17.5, 17.5, 7.0, z_base=3.8, z_skirt=7.2, z_valley=9.0, z_apex=12.4, phase_deg=90.0))
    parts.append(mirror_x_union(make_domed_bead_mm(15.0, 38.0, 3.2, 3.2, z_base=2.0, z_foot=5.4, z_peak=10.6, n_ang=20, n_rad=7)))
    parts.append(make_jump_ring_eyelet(0.0, -52.5, outer_r=6.4, hole_r=2.8, z_base=0.0, z_top=6.6, bevel=0.9))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=28.5, width=5.6, depth=1.85, angle_deg=90.0)
    m = apply_magnet_pocket(m, cx=0.0, cy=-24.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c018_h03_cl50_cruiser_pennant_lapel_crest() -> mf.Manifold:
    """C018 H03 (ASYMMETRIC): Swallowtail CL-50 commission pennant lapel crest with star canton & integrated radar wave arcs."""
    parts: list[mf.Manifold] = []
    s_x = np.linspace(0.0, 1.0, 13)
    x_arr = -50.0 + 96.0 * s_x
    wave = 4.2 * np.sin(s_x * 2.2 * math.pi)
    y_bot = -21.0 + 6.5 * s_x + wave
    y_top = 21.0 - 6.5 * s_x + wave
    pen_main = build_sculpted_ribbon_mm(
        np.column_stack([x_arr[:10], y_bot[:10]]), np.column_stack([x_arr[:10], y_top[:10]]),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.0, z_rim_out=9.0, z_floor=5.8),
        n_s=44, n_u=20, z_base=-0.6, name="c018_pennant_body",
    )
    fork_up = _offset_centerline_ribbon(
        np.array([[18.0, 9.0], [34.0, 13.5], [52.0, 16.5]]), np.array([5.8, 4.6, 2.0]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=9.2, sharpness=0.62), n_s=28, n_u=14, z_base=-0.6,
    )
    fork_lo = _offset_centerline_ribbon(
        np.array([[18.0, -7.0], [34.0, -12.0], [50.0, -16.5]]), np.array([5.8, 4.6, 2.0]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=9.2, sharpness=0.62), n_s=28, n_u=14, z_base=-0.6,
    )
    # Horizontal sculpted radar telemetry ray spear bridging pennant cleft cleanly through both radar emission arcs (1 island!)
    pulse_ray = _offset_centerline_ribbon(
        np.array([[18.0, 1.0], [38.0, 0.5], [60.0, 0.0]]), np.array([3.6, 2.8, 1.4]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=9.8, sharpness=0.72), n_s=26, n_u=12, z_base=-0.6,
    )
    parts.extend([pen_main, fork_up, fork_lo, pulse_ray])

    hoist_L = np.array([[-54.0, -34.0], [-54.0, 34.0]])
    hoist_R = np.array([[-46.5, -34.0], [-46.5, 34.0]])
    parts.append(build_sculpted_ribbon_mm(hoist_L, hoist_R, prof_baroque_keel(z_foot=2.2, z_peak_fn=10.2, sharpness=0.42), n_s=34, n_u=16, z_base=-0.6))
    parts.append(make_faceted_diamond_gem_mm(-50.2, 41.0, 5.8, 11.5, z_base=0.0, z_girdle=5.8, z_apex=10.8))
    parts.append(make_domed_bead_mm(-50.2, -36.5, 4.8, 4.8, z_base=0.0, z_foot=2.8, z_peak=10.4, n_ang=22, n_rad=7))

    parts.append(make_radial_star_mm(-31.0, 2.0, 5, 14.0, 14.0, 5.6, z_base=3.0, z_skirt=6.6, z_valley=8.4, z_apex=11.6, phase_deg=90.0))
    for dy_s in (-7.0, 0.0, 7.0):
        st_x = np.linspace(-12.0, 28.0, 9)
        st_y = dy_s + 3.8 * np.sin(((st_x + 50.0) / 96.0) * 2.2 * math.pi)
        parts.append(_offset_centerline_ribbon(np.column_stack([st_x, st_y]), 1.6, prof_baroque_keel(z_foot=3.2, z_peak_fn=9.8, sharpness=0.68), n_s=28, n_u=12, z_base=0.0))
    # Twin curved SG-Radar emission arcs anchored cleanly across pulse_ray & fork tips!
    for rad_r in (15.0, 23.0):
        at = np.linspace(-0.72, 0.72, 11)
        arc_p = np.column_stack([31.0 + rad_r * np.cos(at), rad_r * np.sin(at)])
        parts.append(_offset_centerline_ribbon(arc_p, 2.2, prof_baroque_keel(z_foot=2.0, z_peak_fn=9.0, sharpness=0.58), n_s=26, n_u=12, z_base=-0.6))

    m = clip_flat_back_mm(union_all(parts))
    m = apply_brooch_pin_channel(m, cx=-18.0, cy=0.0, length=28.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=8.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c018_h04_pleated_naval_skirt_diamond_buckle() -> mf.Manifold:
    """C018 H04: Sleek wide 136x62mm stretched double-diamond openwork lattice skirt buckle with Union star."""
    parts: list[mf.Manifold] = []
    # Stretched 2.2:1 horizontal faceted diamond frame with large crisp pierced lattice windows!
    dia_out = np.array([[0.0, 31.0], [-68.0, 0.0], [0.0, -31.0], [68.0, 0.0]])
    dia_in = np.array([[0.0, 21.0], [-49.0, 0.0], [0.0, -21.0], [49.0, 0.0]])
    parts.append(build_closed_ring_ribbon_mm(
        _subdivide_fixed(dia_in, 12), _subdivide_fixed(dia_out, 12),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.8, z_rim_out=10.4, z_floor=6.8),
        n_u=20, z_base=-0.8, name="c018_dia_outer",
    ))
    # Twin flanking inner nested mini-diamonds at X = ±28 creating a bold triple-diamond naval lattice!
    for sgn in (-1.0, 1.0):
        cx_d = sgn * 28.0
        dm_o = np.array([[cx_d, 15.0], [cx_d - 22.0, 0.0], [cx_d, -15.0], [cx_d + 22.0, 0.0]])
        dm_i = np.array([[cx_d, 9.5], [cx_d - 14.0, 0.0], [cx_d, -9.5], [cx_d + 14.0, 0.0]])
        parts.append(build_closed_ring_ribbon_mm(_subdivide_fixed(dm_i, 6), _subdivide_fixed(dm_o, 6), prof_baroque_keel(z_foot=2.0, z_peak_fn=9.2, sharpness=0.62), n_u=14, z_base=-0.6))
    parts.append(build_sculpted_ribbon_mm([[-60.0, -4.0], [60.0, -4.0]], [[-60.0, 4.0], [60.0, 4.0]], prof_baroque_keel(z_foot=2.2, z_peak_fn=9.4, sharpness=0.58), n_s=44, n_u=16, z_base=-0.6))
    ang_c = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([18.5 * np.cos(ang_c), 15.0 * np.sin(ang_c)]), z_base=0.0, z_edge=4.6, z_crown=6.4, n_rings=4))
    parts.append(make_radial_star_mm(0.0, 0.0, 5, 16.5, 16.5, 6.6, z_base=2.8, z_skirt=6.8, z_valley=8.6, z_apex=12.0, phase_deg=90.0))
    for px, py in [(0.0, 26.5), (0.0, -26.5), (58.0, 0.0), (-58.0, 0.0)]:
        parts.append(make_domed_bead_mm(px, py, 3.6, 3.6, z_base=2.0, z_foot=5.8, z_peak=11.0, n_ang=20, n_rad=7))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-10.5, cy=0.0, dia=6.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=10.5, cy=0.0, dia=6.2, depth=2.1)
    return _ground(m)


def build_c018_p01_sg_radar_blip_hairpin() -> mf.Manifold:
    """C018 P01: Compact hexagonal SG-Radar reticle side hairpin with MW_66 rear hair-clip tunnel."""
    ang = np.linspace(math.pi / 6.0, 2.0 * math.pi + math.pi / 6.0, 6, endpoint=False)
    hx = np.column_stack([16.0 * np.cos(ang), 16.0 * np.sin(ang)])
    base = _sculpt_crowned_plaque(hx, z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    ring = _sculpt_oval_ring(0.0, 0.0, 9.2, 9.2, 13.0, 13.0, z_foot=2.2, z_rim=8.2, n_seg=44, n_u=14, fluted=True)
    cross1 = build_sculpted_ribbon_mm([[-13.0, -1.4], [13.0, -1.4]], [[-13.0, 1.4], [13.0, 1.4]], prof_baroque_keel(z_foot=3.2, z_peak_fn=8.6, sharpness=0.65), n_s=18, n_u=10, z_base=0.0)
    cross2 = cross1.rotate([0.0, 0.0, 90.0])
    ctr = make_domed_bead_mm(0.0, 0.0, 4.0, 4.0, z_base=2.8, z_foot=5.8, z_peak=9.4, n_ang=22, n_rad=7)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base, ring, cross1, cross2, ctr])))
    m = _apply_hair_clip_slot(m, cx=0.0, cy=0.0, wide=True)
    return _ground(m)


def build_c018_p02_union_star_sailor_button() -> mf.Manifold:
    """C018 P02: Crisp 5-point faceted Eagle Union star naval tunic button with rope border & stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    core = _sculpt_crowned_plaque(np.column_stack([12.6 * np.cos(ang), 12.6 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    ring = _sculpt_oval_ring(0.0, 0.0, 9.2, 9.2, 13.0, 13.0, z_foot=2.0, z_rim=7.6, n_seg=48, n_u=14, rope_waves=14)
    st = make_radial_star_mm(0.0, 0.0, 5, 9.2, 9.2, 3.7, z_base=2.8, z_skirt=5.6, z_valley=7.0, z_apex=9.2, phase_deg=90.0)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([core, ring, st])))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c018_p03_cruiser_sleeve_chevron_tab() -> mf.Manifold:
    """C018 P03: Triple-chevron Eagle Union petty-officer sleeve rank bar with rear Ø6.2mm magnet pocket."""
    poly = np.array([[-19.0, -17.0], [0.0, -26.0], [19.0, -17.0], [19.0, 17.0], [0.0, 8.0], [-19.0, 17.0]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=4)
    chevs = [
        _offset_centerline_ribbon(np.array([[-16.5, yc + 6.5], [0.0, yc - 3.0], [16.5, yc + 6.5]]), 2.2, prof_baroque_keel(z_foot=3.2, z_peak_fn=8.8, sharpness=0.72), n_s=24, n_u=12, z_base=0.0)
        for yc in (-10.0, -1.0, 8.0)
    ]
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base] + chevs)))
    m = apply_magnet_pocket(m, cx=0.0, cy=-4.0, dia=6.2, depth=2.1)
    return _ground(m)


def build_c018_p04_cruiser_sailor_cuff_anchor_clasp() -> mf.Manifold:
    """C018 P04: Eagle Union CL-50 pleated sailor-cuff anchor & star strap clasp with twin flush Z=0 stitch tunnels."""
    poly = np.array([[-24.0, -11.0], [24.0, -11.0], [29.0, 0.0], [24.0, 11.0], [-24.0, 11.0], [-29.0, 0.0]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=6.2, n_rings=5)
    rim = build_closed_ring_ribbon_mm(
        _subdivide_fixed(_offset_polygon_inward(poly, 3.6), 5), _subdivide_fixed(poly, 5),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=9.0, z_floor=5.8), n_u=14, z_base=-0.5,
    )
    st = make_radial_star_mm(0.0, 0.0, 5, 9.8, 9.8, 4.0, z_base=3.0, z_skirt=6.4, z_valley=7.8, z_apex=10.2, phase_deg=90.0)
    b_r = make_domed_bead_mm(17.5, 0.0, 3.4, 3.4, z_base=2.2, z_foot=5.4, z_peak=9.2, n_ang=20, n_rad=7)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base, rim, st, mirror_x_union(b_r)])))
    m = apply_recessed_stitch_tunnel(m, cx=-11.5, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    m = apply_recessed_stitch_tunnel(m, cx=11.5, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


# ===========================================================================
# 10. C019 — USS Cleveland CL-55 (Eagle Union — Light Cruiser Cape/Uniform)
# ===========================================================================
def build_c019_h01_eagle_wing_cape_shoulder_clasp() -> mf.Manifold:
    """C019 H01 (CURVED, ASYMMETRIC): Sweeping golden eagle-wing curved cape shoulder clasp (5 swept flight feathers)."""
    parts: list[mf.Manifold] = []
    # Proud circular cape-pin medallion hub on the inboard collar side (X = -46)
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([-46.0 + 22.0 * np.cos(ang), 22.0 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=6.4, n_rings=5))
    parts.append(_sculpt_oval_ring(-46.0, 0.0, 17.5, 17.5, 23.5, 23.5, z_foot=2.2, z_rim=10.2, n_seg=56, n_u=16, rope_waves=16))
    parts.append(make_radial_star_mm(-46.0, 0.0, 5, 16.5, 16.5, 6.6, z_base=3.0, z_skirt=6.8, z_valley=8.6, z_apex=12.4, phase_deg=90.0))

    # 5 dramatic graduated C^2 golden eagle flight feathers sweeping boldly backward (+X) across the cape shoulder!
    feather_specs = [
        (114.0, 14.5, -12.0, -78.0, -34.0, 16.0),
        (102.0, 13.5, -10.0, -86.0, -32.0, 6.0),
        (88.0, 12.5, -8.0, -94.0, -32.0, -4.0),
        (72.0, 11.4, -6.0, -103.0, -34.0, -13.0),
        (54.0, 10.2, -4.0, -112.0, -38.0, -20.0),
    ]
    for idx, (ln, wd, cx, rot, tx, ty) in enumerate(feather_specs):
        f = _sculpt_feather_blade(length=ln, width=wd, curve_x=cx, z_foot=2.0, z_peak=10.4 - 0.35 * idx, n_s=44, n_u=16)
        parts.append(f.rotate([0.0, 0.0, rot]).translate([tx, ty, 0.0]))
    # Swept sculpted leading-edge golden shoulder covert molding tying all 5 wing blades into one bulletproof solid!
    lead = np.array([[-36.0, 18.0], [-4.0, 27.0], [34.0, 32.0], [72.0, 30.0]])
    parts.append(_offset_centerline_ribbon(lead, np.array([5.2, 4.8, 4.0, 1.8]), prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.2, z_peak_fn=11.0, ridge_u=0.42), n_s=44, n_u=16, z_base=-0.6))
    # Inner covert feathers overlapping wing root
    cov = np.array([[-26.0, 8.0], [4.0, 14.0], [30.0, 12.0], [48.0, 4.0]])
    parts.append(_offset_centerline_ribbon(cov, np.array([4.4, 4.2, 3.6, 1.8]), prof_baroque_keel(z_foot=2.4, z_peak_fn=10.8, sharpness=0.58), n_s=36, n_u=14, z_base=-0.6))

    flat = clip_flat_back_mm(union_all(parts))
    return _wrap_with_safe_bridges(
        flat, r_horiz=80.0, r_vert=135.0,
        bridges=[(-44.0, 0.0, 20.0, 3.0, 11.5, "y"), (6.0, 6.0, 20.0, 3.0, 11.5, "y")],
        max_edge_mm=2.2,
    )


def build_c019_h02_twin_chevron_collar_star_badge() -> mf.Manifold:
    """C019 H02: Bold wide pierced V-winged Eagle Union twin-chevron collar star badge (112x54mm)."""
    parts: list[mf.Manifold] = []
    # Wide open pierced military V-wings (112x54mm swept naval chevron silhouette -> zero overlap with tall brooches!)
    ch1 = np.array([[-54.0, 12.0], [-26.0, -4.0], [0.0, -16.0], [26.0, -4.0], [54.0, 12.0]])
    ch2 = np.array([[-48.0, -4.0], [-22.0, -16.0], [0.0, -28.0], [22.0, -16.0], [48.0, -4.0]])
    parts.append(_offset_centerline_ribbon(ch1, np.array([3.6, 4.6, 5.2, 4.6, 3.6]), prof_concave_fluted_band(z_foot=2.2, z_rim_in=10.0, z_rim_out=10.0, z_floor=6.8), n_s=52, n_u=18, z_base=-0.8))
    parts.append(_offset_centerline_ribbon(ch2, np.array([3.4, 4.4, 5.0, 4.4, 3.4]), prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.8, z_rim_out=9.8, z_floor=6.6), n_s=52, n_u=18, z_base=-0.8))
    # Outer slanted tip tie-bars closing the wide V-wings cleanly into crisp twin pierced chevron vents!
    st_r = _offset_centerline_ribbon(np.array([[47.0, 8.0], [43.0, -6.0]]), 3.6, prof_baroque_keel(z_foot=2.0, z_peak_fn=9.2, sharpness=0.58), n_s=18, n_u=12, z_base=-0.6)
    c_sp = build_sculpted_ribbon_mm([[-7.0, -26.0], [-8.0, 12.0]], [[7.0, -26.0], [8.0, 12.0]], prof_baroque_keel(z_foot=2.2, z_peak_fn=9.0, sharpness=0.45), n_s=28, n_u=14, z_base=-0.6)
    parts.extend([mirror_x_union(st_r), c_sp])
    # Crowning central 5-point Union star perched neatly inside the upper V-cleft!
    ang_c = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([15.5 * np.cos(ang_c), 8.0 + 15.5 * np.sin(ang_c)]), z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=4))
    parts.append(_sculpt_oval_ring(0.0, 8.0, 13.0, 13.0, 18.0, 18.0, z_foot=2.0, z_rim=9.8, n_seg=48, n_u=14, rope_waves=14))
    parts.append(make_radial_star_mm(0.0, 8.0, 5, 19.5, 19.5, 7.8, z_base=2.4, z_skirt=6.6, z_valley=8.6, z_apex=12.2, phase_deg=90.0))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=6.0, length=25.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=-16.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c019_h03_cl55_knight_sea_heraldic_shield_brooch() -> mf.Manifold:
    """C019 H03: CL-55 'Knight of the Sea' heater-shield brooch with protruding crossed naval lances & helm crown."""
    parts: list[mf.Manifold] = []
    # Compact crisp Knight's Heater Shield body (60x88mm) pierced behind by dramatic crossed Knight's Jousting Lances!
    shield = np.array([
        [-28.0, 28.0], [-30.0, 4.0], [-25.0, -18.0], [-14.0, -34.0], [0.0, -46.0],
        [14.0, -34.0], [25.0, -18.0], [30.0, 4.0], [28.0, 28.0],
        [17.0, 28.0], [13.0, 39.0], [6.0, 39.0], [4.0, 31.0],
        [0.0, 46.0], [-4.0, 31.0], [-6.0, 39.0], [-13.0, 39.0], [-17.0, 28.0],
    ])
    parts.append(_sculpt_crowned_plaque(shield, z_base=0.0, z_edge=4.4, z_crown=6.4, n_rings=6))
    heater_core = np.array([
        [-28.0, 28.0], [-30.0, 4.0], [-25.0, -18.0], [-14.0, -34.0], [0.0, -46.0],
        [14.0, -34.0], [25.0, -18.0], [30.0, 4.0], [28.0, 28.0],
    ])
    hc_in = _offset_polygon_inward(heater_core, 5.6)
    parts.append(build_closed_ring_ribbon_mm(
        _subdivide_fixed(hc_in, 6), _subdivide_fixed(heater_core, 6),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.8, z_rim_out=10.4, z_floor=6.8),
        n_u=18, z_base=-0.8, name="c019_shield_rim",
    ))
    # Protruding crossed diagonal Knight-of-the-Sea jousting lances jutting 28mm beyond shield corners (116x118mm dramatic X!)
    lance_r = _offset_centerline_ribbon(
        np.array([[-52.0, -52.0], [-24.0, -24.0], [24.0, 24.0], [58.0, 58.0]]),
        np.array([2.2, 3.8, 4.2, 1.2]),
        prof_baroque_keel(z_foot=2.0, z_peak_fn=10.2, sharpness=0.72), n_s=48, n_u=14, z_base=-0.8,
    )
    tip_r = make_faceted_diamond_gem_mm(49.0, 49.0, 6.2, 12.5, z_base=0.0, z_girdle=5.8, z_apex=10.4, rot_deg=-45.0)
    pom_r = make_domed_bead_mm(-52.0, -52.0, 5.2, 5.2, z_base=0.0, z_foot=3.0, z_peak=9.8, n_ang=22, n_rad=7)
    parts.append(mirror_x_union(union_all([lance_r, tip_r, pom_r])))
    parts.append(make_radial_star_mm(0.0, 0.0, 5, 18.5, 18.5, 7.4, z_base=3.2, z_skirt=7.2, z_valley=9.0, z_apex=12.4, phase_deg=90.0))
    parts.append(mirror_x_union(make_domed_bead_mm(20.0, 20.0, 3.4, 3.4, z_base=2.2, z_foot=5.8, z_peak=11.0, n_ang=20, n_rad=7)))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=2.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=0.0, cy=-22.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=0.0, cy=22.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c019_h04_notched_utility_waist_belt_buckle() -> mf.Manifold:
    """C019 H04: Rugged chamfered-notch open-frame naval utility belt buckle with corner hex-bolts & beveled prong."""
    parts: list[mf.Manifold] = []
    outer = np.array([
        [-48.0, 34.0], [-58.0, 22.0], [-58.0, -22.0], [-48.0, -34.0],
        [48.0, -34.0], [58.0, -22.0], [58.0, 22.0], [48.0, 34.0],
    ])
    inner = np.array([
        [-36.0, 21.0], [-44.0, 14.0], [-44.0, -14.0], [-36.0, -21.0],
        [36.0, -21.0], [44.0, -14.0], [44.0, 14.0], [36.0, 21.0],
    ])
    parts.append(build_closed_ring_ribbon_mm(
        _subdivide_fixed(inner, 8), _subdivide_fixed(outer, 8),
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=10.2, z_rim_out=10.8, z_floor=7.0),
        n_u=20, z_base=-0.8, name="c019_bkl_frame",
    ))
    parts.append(build_sculpted_ribbon_mm([[-7.5, -31.0], [-7.5, 31.0]], [[7.5, -31.0], [7.5, 31.0]], prof_concave_fluted_band(z_foot=2.4, z_rim_in=10.4, z_rim_out=10.4, z_floor=7.2), n_s=36, n_u=16, z_base=-0.6))
    parts.append(build_sculpted_ribbon_mm([[-48.0, -4.5], [0.0, -5.8], [48.0, -4.5]], [[-48.0, 4.5], [0.0, 5.8], [48.0, 4.5]], prof_baroque_keel(z_foot=2.2, z_peak_fn=10.2, sharpness=0.68), n_s=44, n_u=16, z_base=-0.6))
    for hx, hy in [(45.0, 24.0), (45.0, -24.0)]:
        hb = _hex_bolt_boss(hx, hy, r_outer=6.4, z_base=0.0, z_top=11.4)
        parts.append(mirror_x_union(hb))
    grip = build_sculpted_ribbon_mm([[-18.0, 25.0], [18.0, 25.0]], [[-14.0, 38.0], [14.0, 38.0]], prof_baroque_keel(z_foot=2.4, z_peak_fn=10.6, sharpness=0.62), n_s=24, n_u=14, z_base=-0.6)
    parts.extend([grip, grip.mirror([0.0, 1.0, 0.0])])
    ang_c = np.linspace(math.pi / 8.0, 2.0 * math.pi + math.pi / 8.0, 8, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([15.5 * np.cos(ang_c), 18.0 * np.sin(ang_c)]), z_base=0.0, z_edge=4.6, z_crown=6.4, n_rings=4))
    parts.append(make_radial_star_mm(0.0, 0.0, 5, 13.5, 13.5, 5.4, z_base=3.0, z_skirt=7.2, z_valley=9.0, z_apex=12.4, phase_deg=90.0))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85, angle_deg=90.0)
    m = apply_magnet_pocket(m, cx=-45.0, cy=0.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=45.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c019_p01_cape_pin_star_toggle() -> mf.Manifold:
    """C019 P01: Beveled octagonal Eagle Union star cloak toggle stud with rear Ø8.2mm magnet pocket."""
    ang = np.linspace(math.pi / 8.0, 2.0 * math.pi + math.pi / 8.0, 8, endpoint=False)
    oct_xy = np.column_stack([16.5 * np.cos(ang), 16.5 * np.sin(ang)])
    base = _sculpt_crowned_plaque(oct_xy, z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=4)
    rim = build_closed_ring_ribbon_mm(_subdivide_fixed(_offset_polygon_inward(oct_xy, 3.6), 4), _subdivide_fixed(oct_xy, 4), prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.4, z_rim_out=8.8, z_floor=5.8), n_u=14, z_base=-0.5)
    st = make_radial_star_mm(0.0, 0.0, 5, 11.2, 11.2, 4.5, z_base=2.8, z_skirt=6.0, z_valley=7.4, z_apex=9.8, phase_deg=90.0)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base, rim, st])))
    m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c019_p02_knight_of_sea_coat_button() -> mf.Manifold:
    """C019 P02: Domed heater-shield-and-star Cleveland tunic button with flush Z=0 stitch tunnel."""
    poly = np.array([[-11.5, 11.5], [-12.0, -2.0], [-7.5, -11.5], [0.0, -15.5], [7.5, -11.5], [12.0, -2.0], [11.5, 11.5]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=4)
    st = make_radial_star_mm(0.0, 0.0, 5, 8.8, 8.8, 3.5, z_base=2.8, z_skirt=5.8, z_valley=7.2, z_apex=9.4, phase_deg=90.0)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(base + st))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c019_p03_naval_utility_belt_keeper() -> mf.Manifold:
    """C019 P03: Heavy notched naval utility strap keeper bar with beveled ribs & twin flush stitch tunnels."""
    poly = np.array([[-11.0, -20.0], [11.0, -20.0], [13.5, -13.0], [13.5, 13.0], [11.0, 20.0], [-11.0, 20.0], [-13.5, 13.0], [-13.5, -13.0]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=6.0, n_rings=4)
    ribs = [
        _offset_centerline_ribbon(np.array([[-10.5, yr], [0.0, yr], [10.5, yr]]), 1.8, prof_baroque_keel(z_foot=3.2, z_peak_fn=8.6, sharpness=0.68), n_s=20, n_u=12, z_base=0.0)
        for yr in (-10.0, 0.0, 10.0)
    ]
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([base] + ribs)))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-9.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=9.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


def build_c019_p04_collar_chevron_corner_tip() -> mf.Manifold:
    """C019 P04: Angled Knight-of-the-Sea chevron shirt-collar corner guard with rear click-in collar pinch-clip slot."""
    poly = np.array([[-14.0, -14.0], [16.0, -14.0], [20.0, 8.0], [4.0, 24.0], [-16.0, 12.0]])
    base = _sculpt_crowned_plaque(poly, z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    ch = _offset_centerline_ribbon(np.array([[-12.0, -4.0], [4.0, 16.0], [16.0, -4.0]]), 2.4, prof_baroque_keel(z_foot=3.2, z_peak_fn=8.8, sharpness=0.72), n_s=28, n_u=12, z_base=0.0)
    st = make_radial_star_mm(2.0, -2.0, 5, 7.2, 7.2, 3.0, z_base=3.0, z_skirt=5.8, z_valley=7.0, z_apex=9.2, phase_deg=90.0)
    m = clip_flat_back_mm(union_all([base, ch, st]))
    m = apply_click_in_clip_slot(m, cx=0.0, cy=-12.0, tang_w=6.4, tang_h=2.2, slot_depth_y=12.0, z_floor=1.25, open_dir="+y")
    return _ground(m)


# ===========================================================================
# 11. C020 — IJN Nagato (Sakura Empire — Guardian Fox Flagship Ceremonial)
# ===========================================================================
def build_c020_h01_torii_arch_cherry_blossom_headdress() -> mf.Manifold:
    """C020 H01 (CURVED): Iconic Nagato imperial torii shrine-arch & golden cherry-blossom curved headdress crest."""
    parts: list[mf.Manifold] = []
    # Lower curved ceremonial headband base bar (Y = -28..-16)
    s_b = np.linspace(-1.0, 1.0, 15)
    L_hb = np.column_stack([76.0 * s_b, -32.0 + 9.0 * (1.0 - s_b ** 2)])
    R_hb = np.column_stack([74.0 * s_b, -20.0 + 11.0 * (1.0 - s_b ** 2)])
    parts.append(build_sculpted_ribbon_mm(L_hb, R_hb, prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.0), n_s=58, n_u=18, z_base=-0.6))

    # Sweeping upturned Japanese TORII top lintel beam (kasagi — iconic flared winged roof curve at Y=+36..+54!)
    s_t = np.linspace(-1.0, 1.0, 17)
    y_kas_bot = 32.0 + 16.0 * (s_t ** 2)
    y_kas_top = 44.0 + 20.0 * (s_t ** 2)
    parts.append(build_sculpted_ribbon_mm(
        np.column_stack([80.0 * s_t, y_kas_bot]), np.column_stack([84.0 * s_t, y_kas_top]),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.8, z_rim_out=10.6, z_floor=6.8),
        n_s=64, n_u=18, z_base=-0.6, name="c020_kasagi",
    ))
    # Secondary lower horizontal torii tie-beam (nuki) protruding slightly beyond pillars at Y=+16
    parts.append(build_sculpted_ribbon_mm(
        [[-66.0, 11.0], [0.0, 10.0], [66.0, 11.0]], [[-66.0, 21.0], [0.0, 20.0], [66.0, 21.0]],
        prof_baroque_keel(z_foot=2.2, z_peak_fn=9.4, sharpness=0.52), n_s=48, n_u=16, z_base=-0.6,
    ))
    # Twin slightly battered vertical torii pillars (hashira) connecting kasagi, nuki, and headband with pierced shrine portal!
    pil_r = build_sculpted_ribbon_mm(
        [[36.0, -24.0], [33.0, 14.0], [30.0, 40.0]], [[47.0, -24.0], [44.0, 14.0], [41.0, 40.0]],
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=9.6, z_rim_out=9.6, z_floor=6.6),
        n_s=42, n_u=16, z_base=-0.6, name="c020_pillar",
    )
    # Central sacred shrine name-tablet strut (gakuzuka) spanning between nuki & kasagi
    gaku = build_sculpted_ribbon_mm([[-9.5, 13.0], [-9.5, 40.0]], [[9.5, 13.0], [9.5, 40.0]], prof_concave_fluted_band(z_foot=2.4, z_rim_in=10.6, z_rim_out=10.6, z_floor=7.4), n_s=28, n_u=16, z_base=-0.6)
    # Golden 5-petal sakura blossom clusters perched on both torii pillar knees + drooping shide zigzag charms!
    sak_r = _sculpt_sakura_blossom(42.0, 16.0, outer_r=17.5, z_base=2.2, z_peak=11.4, rot_deg=18.0)
    shide_r = _sculpt_shide_pendant(58.0, 12.0, height_mm=28.0, width_mm=10.0, z_base=0.0, z_peak=8.6)
    parts.extend([gaku, _sculpt_sakura_blossom(0.0, 26.0, outer_r=14.0, z_base=3.0, z_peak=11.8), mirror_x_union(pil_r + sak_r + shide_r)])

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=90.0, r_vert=200.0,
        bridges=[(-40.0, -22.0, 10.4, 2.6, 11.0, "y"), (0.0, -18.0, 10.4, 2.6, 11.0, "y"), (40.0, -22.0, 10.4, 2.6, 11.0, "y")],
        max_edge_mm=2.2,
    )


def build_c020_h02_sacred_shimenawa_knot_brooch() -> mf.Manifold:
    """C020 H02: Thick twisted sacred shimenawa rope wreath bow with 3 zigzag shide pendants & central sakura boss."""
    parts: list[mf.Manifold] = []
    # Thick C^2 sculpted twisted sacred shimenawa rope looping gracefully across top & sweeping into twin bow ears!
    rope_top = np.array([
        [-58.0, 8.0], [-42.0, 24.0], [-18.0, 28.0], [0.0, 20.0],
        [18.0, 28.0], [42.0, 24.0], [58.0, 8.0],
    ])
    parts.append(_offset_centerline_ribbon(
        rope_top, np.array([5.4, 7.6, 8.8, 7.4, 8.8, 7.6, 5.4]),
        prof_baroque_keel(
            z_foot=2.2,
            z_peak_fn=lambda s: 10.6 + 1.15 * math.sin(s * 24.0 * math.pi),
            ridge_u=lambda s: 0.50 + 0.18 * math.cos(s * 24.0 * math.pi),
            sharpness=0.30,
        ),
        n_s=72, n_u=20, z_base=-0.8, name="c020_shim_top",
    ))
    # Lower twisted rope bow loops returning smoothly into center knot (creating two crisp pierced rope loops!)
    rope_lo_r = np.array([[58.0, 8.0], [50.0, -8.0], [30.0, -10.0], [10.0, 2.0]])
    rl_r = _offset_centerline_ribbon(
        rope_lo_r, np.array([5.4, 6.6, 6.2, 5.4]),
        prof_baroque_keel(
            z_foot=2.2,
            z_peak_fn=lambda s: 9.8 + 0.95 * math.sin(s * 14.0 * math.pi),
            sharpness=0.32,
        ),
        n_s=44, n_u=18, z_base=-0.8, name="c020_shim_lo",
    )
    # 3 traditional origami zigzag shide lightning charms dangling beneath the shimenawa rope!
    sh_c = _sculpt_shide_pendant(0.0, -10.0, height_mm=38.0, width_mm=13.0, z_base=0.0, z_peak=9.4)
    sh_side = _sculpt_shide_pendant(34.0, -6.0, height_mm=30.0, width_mm=11.0, z_base=0.0, z_peak=8.8)
    parts.extend([sh_c, mirror_x_union(rl_r + sh_side)])
    # Central knot backing cushion + proud golden 5-petal Sakura blossom boss
    ang_c = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    parts.append(_sculpt_crowned_plaque(np.column_stack([21.0 * np.cos(ang_c), 8.0 + 18.0 * np.sin(ang_c)]), z_base=0.0, z_edge=4.6, z_crown=6.4, n_rings=4))
    parts.append(_sculpt_sakura_blossom(0.0, 8.0, outer_r=19.0, z_base=3.0, z_peak=12.0))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=8.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-34.0, cy=14.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=34.0, cy=14.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c020_h03_ceremonial_diamond_lacquer_obi_plate() -> mf.Manifold:
    """C020 H03: Authentic 2.3:1 elongated horizontal Japanese hishi diamond lacquer obi plate with side kumihimo loops."""
    parts: list[mf.Manifold] = []
    # Authentic stretched Japanese Hishi diamond (152x68mm horizontal ceremonial lozenge with notched corner steps!)
    hishi = np.array([
        [0.0, 34.0], [-22.0, 24.0], [-30.0, 26.0], [-52.0, 14.0], [-68.0, 0.0],
        [-52.0, -14.0], [-30.0, -26.0], [-22.0, -24.0], [0.0, -34.0],
        [22.0, -24.0], [30.0, -26.0], [52.0, -14.0], [68.0, 0.0],
        [52.0, 14.0], [30.0, 26.0], [22.0, 24.0],
    ])
    parts.append(_sculpt_crowned_plaque(hishi, z_base=0.0, z_edge=4.4, z_crown=6.4, n_rings=6))
    d1_out = np.array([[0.0, 32.0], [-66.0, 0.0], [0.0, -32.0], [66.0, 0.0]])
    d1_in = np.array([[0.0, 25.0], [-54.0, 0.0], [0.0, -25.0], [54.0, 0.0]])
    d2_out = np.array([[0.0, 21.0], [-44.0, 0.0], [0.0, -21.0], [44.0, 0.0]])
    d2_in = np.array([[0.0, 16.0], [-34.0, 0.0], [0.0, -16.0], [34.0, 0.0]])
    parts.append(build_closed_ring_ribbon_mm(_subdivide_fixed(d1_in, 10), _subdivide_fixed(d1_out, 10), prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.8, z_rim_out=10.4, z_floor=6.8), n_u=18, z_base=-0.6))
    parts.append(build_closed_ring_ribbon_mm(_subdivide_fixed(d2_in, 8), _subdivide_fixed(d2_out, 8), prof_baroque_keel(z_foot=3.2, z_peak_fn=10.2, sharpness=0.68), n_u=14, z_base=0.0))
    # Pierced side kumihimo obi-cord loops extending cleanly from both horizontal diamond points (X = ±72!)
    loop_r = _sculpt_oval_ring(70.0, 0.0, 5.2, 8.2, 10.2, 14.2, z_foot=2.0, z_rim=9.4, n_seg=44, n_u=14, rope_waves=10)
    parts.append(mirror_x_union(loop_r))
    # Embossed central golden 5-petal Nagato Sakura crest + tomoe pearl bosses
    parts.append(_sculpt_sakura_blossom(0.0, 0.0, outer_r=19.5, z_base=3.0, z_peak=11.8))
    for px, py in [(0.0, 34.0), (0.0, -34.0)]:
        parts.append(make_domed_bead_mm(px, py, 4.8, 4.8, z_base=0.0, z_foot=3.2, z_peak=10.8, n_ang=22, n_rad=8))
    parts.append(mirror_x_union(union_all([
        make_domed_bead_mm(30.0, 23.0, 3.4, 3.4, z_base=1.5, z_foot=4.8, z_peak=10.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(30.0, -23.0, 3.4, 3.4, z_base=1.5, z_foot=4.8, z_peak=10.2, n_ang=20, n_rad=7),
    ])))

    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    m = apply_brooch_pin_channel(m, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85)
    m = apply_magnet_pocket(m, cx=-24.0, cy=0.0, dia=8.2, depth=2.1)
    m = apply_magnet_pocket(m, cx=24.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(m)


def build_c020_h04_scalloped_wave_crest_sleeve_clasp() -> mf.Manifold:
    """C020 H04 (CURVED): Tall arched seigaiha tidal-wave fan sleeve ornament with soaring triple crest & twin hanging shide."""
    parts: list[mf.Manifold] = []
    # Dramatic tall 3-tier Japanese seigaiha tidal-wave crescent fan rising to Y=+50 + twin hanging shide wave-tails to Y=-38!
    wave_centers = [
        (0.0, 12.0, 34.0),       # High central soaring wave crest (reaches Y=+46!)
        (-28.0, -4.0, 28.0),     # Mid-left wave crest
        (28.0, -4.0, 28.0),      # Mid-right wave crest
        (-44.0, -18.0, 20.0),    # Outer-left lower wave roll
        (44.0, -18.0, 20.0),     # Outer-right lower wave roll
    ]
    for cx_w, cy_w, r_w in wave_centers:
        a_ccw = np.linspace(0.0, math.pi, 17)
        fan_pts = [[cx_w + r_w * math.cos(a), cy_w + r_w * math.sin(a)] for a in a_ccw] + [[cx_w - r_w, cy_w - 4.0], [cx_w + r_w, cy_w - 4.0]]
        parts.append(_sculpt_crowned_plaque(np.array(fan_pts), z_base=0.0, z_edge=4.2, z_crown=5.8, n_rings=4))
        for rf, zpk in [(1.0, 9.8), (0.72, 9.2), (0.44, 8.6)]:
            arc_p = np.column_stack([cx_w + (r_w * rf) * np.cos(a_ccw), cy_w + (r_w * rf) * np.sin(a_ccw)])
            parts.append(_offset_centerline_ribbon(arc_p, 2.4, prof_baroque_keel(z_foot=2.6, z_peak_fn=zpk, sharpness=0.62), n_s=34, n_u=14, z_base=-0.4))
    # Twin ceremonial shide paper-lightning tails hanging from outer wave flanks (creates bold arched U-cutout underneath!)
    sh_r = _sculpt_shide_pendant(44.0, -16.0, height_mm=30.0, width_mm=11.0, z_base=0.0, z_peak=8.8)
    parts.append(mirror_x_union(sh_r))
    for px, py in [(0.0, 46.5), (28.0, 24.5), (-28.0, 24.5), (52.0, 2.0), (-52.0, 2.0)]:
        parts.append(make_domed_bead_mm(px, py, 3.8, 3.8, z_base=1.5, z_foot=5.2, z_peak=10.8, n_ang=20, n_rad=7))
    parts.append(_sculpt_sakura_blossom(0.0, 14.0, outer_r=18.5, z_base=3.4, z_peak=12.4))

    flat = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all(parts)))
    return _wrap_with_safe_bridges(
        flat, r_horiz=58.0, r_vert=None,
        bridges=[(-24.0, 6.0, 20.0, 3.0, 11.5, "y"), (24.0, 6.0, 20.0, 3.0, 11.5, "y")],
        max_edge_mm=2.2,
    )


def build_c020_p01_sacred_shide_zigzag_charm() -> mf.Manifold:
    """C020 P01: Crisp stepped origami zigzag shide shrine pendant with top jump-ring eyelet & flush stitch tunnel."""
    sh = _sculpt_shide_pendant(0.0, 14.0, height_mm=34.0, width_mm=13.5, z_base=0.0, z_peak=7.8)
    # Compact solid spine plate behind middle zigzag folds so stitch tunnel sits cleanly
    back = _sculpt_crowned_plaque(np.array([[-7.0, -10.0], [7.0, -10.0], [7.0, 8.0], [-7.0, 8.0]]), z_base=0.0, z_edge=4.2, z_crown=5.0, n_rings=3)
    eye = make_jump_ring_eyelet(0.0, 17.5, outer_r=4.2, hole_r=1.85, z_base=0.0, z_top=4.8, bevel=0.7)
    m = clip_flat_back_mm(union_all([back, sh, eye]))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=-1.0, bar_width=3.4, bar_thick=1.4, tunnel_w=2.4, tunnel_h=1.55, pocket_len=2.6, axis="y")
    return _ground(m)


def build_c020_p02_golden_sakura_kanzashi_pin() -> mf.Manifold:
    """C020 P02: Sculpted 5-petal Nagato golden cherry-blossom hairpin with stamen pearls & MW_66 hair-clip tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    back = _sculpt_crowned_plaque(np.column_stack([13.0 * np.cos(ang), 13.0 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.4, n_rings=4)
    fl = _sculpt_sakura_blossom(0.0, 0.0, outer_r=18.5, z_base=1.5, z_peak=9.2)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(back + fl))
    m = _apply_hair_clip_slot(m, cx=0.0, cy=0.0, wide=True)
    return _ground(m)


def build_c020_p03_shrine_naval_cord_button() -> mf.Manifold:
    """C020 P03: Domed tomoe-border ceremonial shrine frog button with flush Z=0 stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    core = _sculpt_crowned_plaque(np.column_stack([12.8 * np.cos(ang), 12.8 * np.sin(ang)]), z_base=0.0, z_edge=4.4, z_crown=5.8, n_rings=4)
    ring = _sculpt_oval_ring(0.0, 0.0, 9.2, 9.2, 13.4, 13.4, z_foot=2.0, z_rim=7.6, n_seg=48, n_u=14, rope_waves=12)
    # 3 radial tomoe comma pearls orbiting a raised shrine dome
    tomoes = [
        make_domed_bead_mm(5.6 * math.cos(k * 2.0 * math.pi / 3.0 + math.pi / 6.0), 5.6 * math.sin(k * 2.0 * math.pi / 3.0 + math.pi / 6.0), 3.0, 3.0, z_base=2.8, z_foot=5.8, z_peak=9.0, n_ang=20, n_rad=6)
        for k in range(3)
    ]
    ctr = make_domed_bead_mm(0.0, 0.0, 3.4, 3.4, z_base=3.0, z_foot=6.2, z_peak=9.4, n_ang=20, n_rad=6)
    m = _enforce_exact_x_symmetry(clip_flat_back_mm(union_all([core, ring, ctr] + tomoes)))
    m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.6, bar_thick=1.45, tunnel_w=2.6, tunnel_h=1.65, pocket_len=3.2, axis="x")
    return _ground(m)


# ===========================================================================
# 12. Complete Batch 2 Character Specifications (`C011`–`C020`)
# ===========================================================================
def get_all_character_specs() -> list[dict[str, Any]]:
    return [
        {
            "code": "C011",
            "slug": "Musashi",
            "name": "IJN Musashi (Sakura Empire Default Ceremonial Armor)",
            "palette": ["#D8B254", "#32224A"],
            "notes": (
                "Canonical Sakura Empire Yamato-Class Default Ceremonial Armor kit. Features a 16-petal Imperial "
                "Chrysanthemum & Japanese kumo thunder-cloud crest, 4-tier curved samurai shoulder lame armor plates, "
                "elongated octagonal triple-tassel obidome medallion, curved fluted lightning vambrace cuffs, thunder-cloud "
                "collar tips, sakura lacing studs, obi bell aglets, and kitsune hair-fork pins. Organic fox ears and "
                "nine volumetric kitsune tails are cleanly flagged in `FLAGGED_FOR_MANUAL_SCULPT/`."
            ),
            "plate_groups": [
                ("main", "Imperial Yamato Gold Hardware", "#D8B254", 1),
                ("accent", "Thunder Violet Lacquer Hardware", "#32224A", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Imperial_Chrysanthemum_Lightning_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Hairline / Ceremonial Chest Crest", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "main", "builder": build_c011_h01_imperial_chrysanthemum_lightning_crest},
                {"id": "H02", "slug": "Samurai_Naval_Shoulder_Lame_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Ceremonial Armor Shoulders", "mount": "3x Curved Underside 25mm Armor-Strap Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c011_h02_samurai_naval_shoulder_lame},
                {"id": "H03", "slug": "Sakura_Triple_Tassel_Obi_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Waist Ceremonial Obi Centerpiece", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "main", "builder": build_c011_h03_sakura_triple_tassel_obi_medallion},
                {"id": "H04", "slug": "Fluted_Lightning_Gauntlet_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Forearm Samurai-Naval Vambrace Cuffs", "mount": "Twin 20mm Curved Underside Elastic Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c011_h04_fluted_lightning_gauntlet_cuff},
                {"id": "P01", "slug": "Thunder_Cloud_Collar_Tip", "qty": 2, "curved": False, "symmetric": False,
                 "zone": "Ceremonial Collar Corners", "mount": "Recessed Rear Click-In Collar Pinch-Clip Slot",
                 "plate_group": "main", "builder": build_c011_p01_thunder_cloud_collar_tip},
                {"id": "P02", "slug": "Yamato_Sakura_Lacing_Stud", "qty": 8, "curved": False, "symmetric": True,
                 "zone": "Robe & Armor Lacing Trim", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c011_p02_yamato_sakura_lacing_stud},
                {"id": "P03", "slug": "Obi_Cord_Bell_Aglet", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Obi & Sleeve Cord Tassels", "mount": "Top Jump-Ring Eyelet + Flush Rear Stitch Tunnel",
                 "plate_group": "main", "builder": build_c011_p03_obi_cord_bell_aglet},
                {"id": "P04", "slug": "Kitsune_Hairpin_Sakura_Fork", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Side Hair / Fox-Ear Base Accent", "mount": "Recessed MW_66 Rear Hair-Clip Tunnel",
                 "plate_group": "accent", "builder": build_c011_p04_kitsune_hairpin_sakura_fork},
            ],
            "flagged": [
                {"name": "Musashi Kitsune Fox Ears", "print_qty": 2,
                 "ref_file": "02_musashi_direct_official_default_nobg.png", "crop_frac": (0.32, 0.01, 0.52, 0.25),
                 "reason": "Complex organic furred fox ears best crafted with faux fur / manual organic sculpt (0 Tripo)."},
                {"name": "Musashi Nine Kitsune Tails", "print_qty": 9,
                 "ref_file": "02_musashi_direct_official_default_nobg.png", "crop_frac": (0.26, 0.36, 0.98, 0.99),
                 "reason": "Complex organic volumetric nine-tail fur array best built as soft faux-fur/wire harness (0 Tripo)."},
            ],
        },
        {
            "code": "C012",
            "slug": "Friedrich_der_Grosse",
            "name": "KMS Friedrich der Grosse (Iron Blood Flagship Default)",
            "palette": ["#D4AE4E", "#1A1920"],
            "notes": (
                "Canonical Iron Blood Flagship Default Uniform kit. Features a curved towering conductor gothic "
                "Iron-Cross headpiece crest, high-collar baroque cape double-chain clasps, wide pierced skeletal-eagle "
                "corset centerpiece, spiked curved gothic wrist cuffs, baton ribbon brooches, rigid interlocking cape "
                "chain links, corset lace studs, and high-collar finials. Swept gothic dragon horns cleanly flagged."
            ),
            "plate_groups": [
                ("main", "Symphonic Brass Gold Hardware", "#D4AE4E", 1),
                ("accent", "Obsidian Iron Blood Hardware", "#1A1920", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Conductor_Gothic_Iron_Cross_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Head / Gothic Conductor Crest", "mount": "3x MW_66 Curved Underside Wig-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c012_h01_conductor_gothic_iron_cross_crest},
                {"id": "H02", "slug": "Imperial_Cape_Double_Chain_Clasp", "qty": 2, "hero": True, "curved": False, "symmetric": True,
                 "zone": "High-Collar Imperial Cape Clasps", "mount": "Recessed 28mm Brooch Bay + Ø8.2mm Magnet + Dual Chain Lugs",
                 "plate_group": "main", "builder": build_c012_h02_imperial_cape_double_chain_clasp},
                {"id": "H03", "slug": "Skeletal_Eagle_Corset_Centerpiece", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Corset / Bodice Openwork Center", "mount": "Recessed 32mm Brooch Bay + 3x Rear Magnet Pockets",
                 "plate_group": "accent", "builder": build_c012_h03_skeletal_eagle_corset_centerpiece},
                {"id": "H04", "slug": "Spiked_Gothic_Wrist_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Forearm / Wrist Spiked Cuffs", "mount": "Twin 18mm Curved Underside Elastic Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c012_h04_spiked_gothic_wrist_cuff},
                {"id": "P01", "slug": "Iron_Blood_Baton_Ribbon_Brooch", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Collar / Ribbon Trim Pins", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c012_p01_iron_blood_baton_ribbon_brooch},
                {"id": "P02", "slug": "Gothic_Cape_Chain_Link", "qty": 8, "curved": False, "symmetric": True,
                 "zone": "Cape Drape Chain Links", "mount": "Interlocking Open Gothic Chain Ring (No Rear Mount)",
                 "plate_group": "main", "builder": build_c012_p02_gothic_cape_chain_link},
                {"id": "P03", "slug": "Symphony_Corset_Eyelet_Plate", "qty": 6, "curved": False, "symmetric": True,
                 "zone": "Corset Front Lacing Studs", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "accent", "builder": build_c012_p03_symphony_corset_eyelet_plate},
                {"id": "P04", "slug": "High_Collar_Gothic_Finial", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "High-Collar Lapel Corners", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c012_p04_high_collar_gothic_finial},
            ],
            "flagged": [
                {"name": "Friedrich Swept Dragon Horns", "print_qty": 2,
                 "ref_file": "01_friedrich_der_grosse_direct_official_default_full.png", "crop_frac": (0.40, 0.26, 0.60, 0.48),
                 "reason": "Complex organic swept ribbed dragon horns queued for manual organic ZBrush/Blender sculpt (0 Tripo)."},
            ],
        },
        {
            "code": "C013",
            "slug": "Agir",
            "name": "KMS Aegir (Iron Blood Large Cruiser Default)",
            "palette": ["#DFB552", "#261A24"],
            "notes": (
                "Canonical Iron Blood Large Cruiser Default Naval Uniform kit. Features an asymmetric coiled twin-serpent "
                "& Iron-Cross hair ornament, heavy curved crossed-anchor cape shoulder clasps, tall faceted kite-shield "
                "& anchor corset buckle, asymmetric curved gothic forearm vambraces, anchor-cross collar pins, dragon-scale "
                "armor studs, and D-ring belt keepers. Curved crimson-tipped dragon horns cleanly flagged."
            ),
            "plate_groups": [
                ("main", "Gilded Amber Gold Hardware", "#DFB552", 1),
                ("accent", "Iron Blood Obsidian Hardware", "#261A24", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Twin_Serpent_Iron_Cross_Hair_Ornament", "qty": 1, "hero": True, "curved": False, "symmetric": False,
                 "zone": "Side Hair / Horn Base Ornament", "mount": "Recessed MW_66 Hair-Clip Tunnel + Ø8.2mm Magnet",
                 "plate_group": "main", "builder": build_c013_h01_twin_serpent_iron_cross_hair_ornament},
                {"id": "H02", "slug": "Heavy_Naval_Cape_Shoulder_Clasp_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Naval Cape Shoulder Mantle", "mount": "Twin 22mm Curved Underside Shoulder-Strap Bridges + Chain Loop",
                 "plate_group": "main", "needs_supports": True, "builder": build_c013_h02_heavy_naval_cape_shoulder_clasp},
                {"id": "H03", "slug": "Kite_Shield_Anchor_Corset_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Corset / Waist Center Shield", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "accent", "builder": build_c013_h03_kite_shield_anchor_corset_buckle},
                {"id": "H04", "slug": "Asymmetric_Fluted_Gothic_Vambrace_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": False,
                 "zone": "Forearm Asymmetric Gothic Vambraces", "mount": "Twin 22mm Curved Underside Elastic Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c013_h04_asymmetric_fluted_gothic_vambrace},
                {"id": "P01", "slug": "Agir_Anchor_Cross_Collar_Pin", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Naval Uniform Collar Pins", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c013_p01_agir_anchor_cross_collar_pin},
                {"id": "P02", "slug": "Dragon_Scale_Armor_Stud", "qty": 8, "curved": False, "symmetric": True,
                 "zone": "Dress & Cape Trim Rivets", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "accent", "builder": build_c013_p02_dragon_scale_armor_stud},
                {"id": "P03", "slug": "Heavy_Cruiser_Belt_D_Ring_Keeper", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Waist Belt Chain Hangers", "mount": "Integrated D-Ring Loop + Flush Rear Stitch Tunnel",
                 "plate_group": "main", "builder": build_c013_p03_heavy_cruiser_belt_d_ring_keeper},
            ],
            "flagged": [
                {"name": "Aegir Curved Dragon Horns", "print_qty": 2,
                 "ref_file": "02_agir_direct_official_default_nobg.png", "crop_frac": (0.28, 0.28, 0.48, 0.50),
                 "reason": "Complex organic curved ribbed dragon horns queued for manual organic sculpt (0 Tripo)."},
            ],
        },
        {
            "code": "C014",
            "slug": "Graf_Zeppelin",
            "name": "KMS Graf Zeppelin (Iron Blood Aircraft Carrier Default)",
            "palette": ["#D6B254", "#1F222A"],
            "notes": (
                "Canonical Iron Blood Aircraft Carrier Default Naval Coat kit. Features a curved swept 5-feather "
                "peaked-cap winged Iron-Cross badge, heavy double-breasted naval cape braided frog clasp, curved "
                "triple-braid carrier-officer shoulder epaulets, pierced angular storm-wing belt buckle, dive-wing "
                "collar pips, anchor-cross coat buttons, triple-fluted cuff rank bars, and cape chain medallions."
            ),
            "plate_groups": [
                ("main", "Carrier Admiral Gold Hardware", "#D6B254", 1),
                ("accent", "Charcoal Naval Trim Hardware", "#1F222A", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Carrier_Cap_Winged_Iron_Cross_Badge_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "White Peaked Naval Cap Front", "mount": "Twin MW_66 Curved Underside Hat-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c014_h01_carrier_cap_winged_iron_cross_badge},
                {"id": "H02", "slug": "Naval_Cape_Frog_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Double-Breasted Naval Coat Front", "mount": "Twin 24mm Recessed Brooch Bays + Center Ø8.2mm Magnet",
                 "plate_group": "main", "builder": build_c014_h02_naval_cape_frog_clasp},
                {"id": "H03", "slug": "Carrier_Officer_Braided_Epaulet_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Naval Greatcoat Shoulders", "mount": "Twin 22mm Curved Underside Shoulder-Strap Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c014_h03_carrier_officer_braided_epaulet},
                {"id": "H04", "slug": "Storm_Wing_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Waist Naval Officer Belt", "mount": "Recessed 38mm Belt Channel + Twin Ø8.2mm Magnets",
                 "plate_group": "accent", "builder": build_c014_h04_storm_wing_belt_buckle},
                {"id": "P01", "slug": "Carrier_Collar_Wing_Pip", "qty": 2, "curved": False, "symmetric": False,
                 "zone": "Coat Collar Lapel Points", "mount": "Recessed Rear Click-In Collar Pinch-Clip Slot",
                 "plate_group": "main", "builder": build_c014_p01_carrier_collar_wing_pip},
                {"id": "P02", "slug": "Greatcoat_Anchor_Cross_Button", "qty": 10, "curved": False, "symmetric": True,
                 "zone": "Double-Breasted Greatcoat Front", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c014_p02_greatcoat_anchor_cross_button},
                {"id": "P03", "slug": "Flight_Deck_Cuff_Rank_Bar", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Greatcoat Sleeve Cuffs", "mount": "Twin Flush Z=0 Recessed Stitch Tunnels",
                 "plate_group": "accent", "builder": build_c014_p03_flight_deck_cuff_rank_bar},
                {"id": "P04", "slug": "Cape_Chain_Anchor_Medallion", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Collar Cape Chain Anchors", "mount": "Bottom Jump-Ring Lug + Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c014_p04_cape_chain_anchor_medallion},
            ],
            "flagged": [],
        },
        {
            "code": "C015",
            "slug": "Hood",
            "name": "HMS Hood (Royal Navy Battlecruiser Default)",
            "palette": ["#E2BD5A", "#1C2E52"],
            "notes": (
                "Canonical Royal Navy Battlecruiser Default Victorian Naval Uniform kit. Features a gilded fouled-anchor "
                "& 10-petal Tudor-rose hat brooch, Victorian fluted shell-scallop cravat cameo centerpiece, curved Royal "
                "Navy admiral crescent-bullion gold-fringe epaulets (13 sculpted tassels), pierced 8-point Admiralty "
                "compass-rose belt clasp, Tudor-rose collar pins, naval crown buttons, scalloped cuff clasps, and anchor drops."
            ),
            "plate_groups": [
                ("main", "Admiralty Sovereign Gold Hardware", "#E2BD5A", 1),
                ("accent", "Royal Navy Blue Enamel Hardware", "#1C2E52", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Fouled_Anchor_Tudor_Rose_Hat_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Victorian Naval Hat / Beret Front", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "main", "builder": build_c015_h01_fouled_anchor_tudor_rose_hat_brooch},
                {"id": "H02", "slug": "Victorian_Scalloped_Cravat_Centerpiece", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "White Victorian Jabot / Cravat Center", "mount": "Recessed 28mm Brooch Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "accent", "builder": build_c015_h02_victorian_scalloped_cravat_centerpiece},
                {"id": "H03", "slug": "Royal_Navy_Gold_Fringe_Epaulet_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Naval Coat Shoulders (13-Tassel Fringe)", "mount": "3x Curved Underside Shoulder-Strap Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c015_h03_royal_navy_gold_fringe_epaulet},
                {"id": "H04", "slug": "Admirals_Compass_Rose_Belt_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Waist Naval Belt / Sash Clasp", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "main", "builder": build_c015_h04_admirals_compass_rose_belt_clasp},
                {"id": "P01", "slug": "Tudor_Rose_Collar_Brooch", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Collar / Cape Lapel Accents", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c015_p01_tudor_rose_collar_brooch},
                {"id": "P02", "slug": "Royal_Naval_Crown_Button", "qty": 8, "curved": False, "symmetric": True,
                 "zone": "Royal Blue Naval Coat Front", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c015_p02_royal_naval_crown_button},
                {"id": "P03", "slug": "Victorian_Cuff_Scallop_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Lace Sleeve Cuffs", "mount": "Twin Flush Z=0 Recessed Stitch Tunnels",
                 "plate_group": "accent", "builder": build_c015_p03_victorian_cuff_scallop_clasp},
                {"id": "P04", "slug": "Hat_Ribbon_Anchor_Drop", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Hat Ribbon Tail Weights", "mount": "Top Jump-Ring Eyelet + Flush Rear Stitch Tunnel",
                 "plate_group": "main", "builder": build_c015_p04_hat_ribbon_anchor_drop},
            ],
            "flagged": [],
        },
        {
            "code": "C016",
            "slug": "Illustrious",
            "name": "HMS Illustrious (Royal Navy Armored Carrier Default)",
            "palette": ["#EAD082", "#E8ECF5"],
            "notes": (
                "Canonical Royal Navy Armored Carrier Default Gown kit. Features a curved pierced Royal Navy filigree "
                "half-tiara hat crest with 11 pearls, Tudor-rose & carrier-angel wing cameo chest brooch, openwork "
                "baroque scalloped ribbon-bow filigree clasp, curved Victorian 16-pearl quatrefoil sleeve-cuff medallions, "
                "pearl trefoil hair accents, lace-pearl gown buttons, and scalloped sash drop charms."
            ),
            "plate_groups": [
                ("main", "Champagne Pearl Gold Hardware", "#EAD082", 1),
                ("accent", "Ivory Lace Pearl Trim Hardware", "#E8ECF5", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Royal_Filigree_Half_Tiara_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Sunhat Crown / Head Filigree Tiara", "mount": "3x MW_66 Curved Underside Hat/Wig-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c016_h01_royal_filigree_half_tiara_crest},
                {"id": "H02", "slug": "Tudor_Rose_Carrier_Wing_Cameo_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Gown Chest / Collar Centerpiece", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "main", "builder": build_c016_h02_tudor_rose_carrier_wing_cameo_brooch},
                {"id": "H03", "slug": "Scalloped_Ribbon_Bow_Filigree_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Waist / Back Gown Sash Bow Clasp", "mount": "Recessed 32mm Brooch Bay + Twin Ø6.2mm Magnets",
                 "plate_group": "accent", "builder": build_c016_h03_scalloped_ribbon_bow_filigree_clasp},
                {"id": "H04", "slug": "Victorian_Pearled_Sleeve_Medallion_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Victorian Gown Sleeve Cuffs", "mount": "Twin 18mm Curved Underside Elastic Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c016_h04_victorian_pearled_sleeve_medallion},
                {"id": "P01", "slug": "Pearl_Trefoil_Hair_Comb_Accent", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Side Hair / Sunhat Brim Accents", "mount": "Recessed MW_66 Rear Hair-Clip Tunnel",
                 "plate_group": "main", "builder": build_c016_p01_pearl_trefoil_hair_comb_accent},
                {"id": "P02", "slug": "Gown_Lace_Pearl_Button", "qty": 8, "curved": False, "symmetric": True,
                 "zone": "White Gown Bodice Trim", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "accent", "builder": build_c016_p02_gown_lace_pearl_button},
                {"id": "P03", "slug": "Scalloped_Sash_Drop_Charm", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Flight-Deck Sash & Ribbon Ends", "mount": "Top Jump-Ring Eyelet + Flush Rear Stitch Tunnel",
                 "plate_group": "main", "builder": build_c016_p03_scalloped_sash_drop_charm},
            ],
            "flagged": [],
        },
        {
            "code": "C017",
            "slug": "Richelieu",
            "name": "FFNF Richelieu (Iris Libre Cardinal Battleship Default)",
            "palette": ["#E6BE52", "#9A2032"],
            "notes": (
                "Canonical Iris Libre Cardinal Battleship Default Uniform kit. Features a soaring curved tall "
                "fleur-de-lis & 10-ray sunburst diadem, Cardinal's triple-cross ecclesiastical mantle clasp, pierced "
                "Notre-Dame Gothic rose-window & fleur-de-lis corset crest, curved gold-trimmed paladin gauntlet plates, "
                "fleur-de-lis collar pins, cathedral cross buttons, sunburst sash medallions, and banner tassel finials."
            ),
            "plate_groups": [
                ("main", "Iris Cathedral Gold Hardware", "#E6BE52", 1),
                ("accent", "Cardinal Crimson Enamel Hardware", "#9A2032", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Iris_Fleur_Sun_Cross_Diadem_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Head / Cardinal Sunburst Diadem", "mount": "3x MW_66 Curved Underside Wig-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c017_h01_iris_fleur_sun_cross_diadem},
                {"id": "H02", "slug": "Cardinals_Triple_Cross_Mantle_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Cardinal Cloak / Mantle Center Clasp", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Side Magnets",
                 "plate_group": "main", "builder": build_c017_h02_cardinals_triple_cross_mantle_clasp},
                {"id": "H03", "slug": "Rose_Window_Gothic_Corset_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Corset / Waist Gothic Filigree Crest", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "accent", "builder": build_c017_h03_rose_window_gothic_corset_crest},
                {"id": "H04", "slug": "Gold_Trimmed_Gauntlet_Plate_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Forearm Cardinal Paladin Gauntlets", "mount": "Twin 22mm Curved Underside Armor-Strap Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c017_h04_gold_trimmed_gauntlet_plate},
                {"id": "P01", "slug": "Iris_Fleur_De_Lis_Collar_Pin", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Cardinal Collar Lapel Pins", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c017_p01_iris_fleur_de_lis_collar_pin},
                {"id": "P02", "slug": "Cathedral_Cross_Coat_Button", "qty": 8, "curved": False, "symmetric": True,
                 "zone": "White Cardinal Tunic Front", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c017_p02_cathedral_cross_coat_button},
                {"id": "P03", "slug": "Mantle_Ribbon_Sun_Medallion", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Crimson Mantle Sash Trim", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c017_p03_mantle_ribbon_sun_medallion},
                {"id": "P04", "slug": "Iris_Banner_Tassel_Finial", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Cape & Sash Cord Tassel Ends", "mount": "Top Jump-Ring Eyelet + Flush Rear Stitch Tunnel",
                 "plate_group": "accent", "builder": build_c017_p04_iris_banner_tassel_finial},
            ],
            "flagged": [],
        },
        {
            "code": "C018",
            "slug": "Helena",
            "name": "USS Helena CL-50 (Eagle Union Light Cruiser Default)",
            "palette": ["#E4C058", "#2B4678"],
            "notes": (
                "Canonical Eagle Union CL-50 Light Cruiser Default Naval Uniform kit. Features Helena's iconic "
                "asymmetric SG-Radar rotating circular scope-dial hair clip with dipole antenna mast, sailor-collar "
                "star & anchor tie clasp, waving swallowtail CL-50 cruiser pennant lapel crest, pierced faceted "
                "diamond naval skirt buckle, radar-reticle side hairpins, Union star buttons, and chevron rank tabs."
            ),
            "plate_groups": [
                ("main", "Eagle Union Gold Hardware", "#E4C058", 1),
                ("accent", "SG-Radar Cobalt Trim Hardware", "#2B4678", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "SG_Radar_Scope_Dial_Hair_Clip", "qty": 1, "hero": True, "curved": False, "symmetric": False,
                 "zone": "Side Hair SG-Radar Ornament", "mount": "Recessed MW_66 Hair-Clip Tunnel + Ø8.2mm Magnet",
                 "plate_group": "accent", "builder": build_c018_h01_sg_radar_scope_dial_hair_clip},
                {"id": "H02", "slug": "Sailor_Star_Anchor_Tie_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Sailor Collar Neckerchief Slide", "mount": "Recessed 28mm Brooch Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "main", "builder": build_c018_h02_sailor_star_anchor_tie_clasp},
                {"id": "H03", "slug": "CL50_Cruiser_Pennant_Lapel_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": False,
                 "zone": "Chest / Collar Commission Pennant", "mount": "Recessed 28mm Brooch Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "main", "builder": build_c018_h03_cl50_cruiser_pennant_lapel_crest},
                {"id": "H04", "slug": "Pleated_Naval_Skirt_Diamond_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Pleated Naval Skirt Waist Buckle", "mount": "Recessed 32mm Brooch Bay + Twin Ø6.2mm Magnets",
                 "plate_group": "accent", "builder": build_c018_h04_pleated_naval_skirt_diamond_buckle},
                {"id": "P01", "slug": "SG_Radar_Blip_Hairpin", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Side Hair Telemetry Clips", "mount": "Recessed MW_66 Rear Hair-Clip Tunnel",
                 "plate_group": "accent", "builder": build_c018_p01_sg_radar_blip_hairpin},
                {"id": "P02", "slug": "Union_Star_Sailor_Button", "qty": 8, "curved": False, "symmetric": True,
                 "zone": "Sailor Tunic & Skirt Trim", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c018_p02_union_star_sailor_button},
                {"id": "P03", "slug": "Cruiser_Sleeve_Chevron_Tab", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Cruiser Uniform Sleeves", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c018_p03_cruiser_sleeve_chevron_tab},
                {"id": "P04", "slug": "Cruiser_Sailor_Cuff_Anchor_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Sailor Sleeve Cuffs", "mount": "Twin Flush Z=0 Recessed Stitch Tunnels",
                 "plate_group": "accent", "builder": build_c018_p04_cruiser_sailor_cuff_anchor_clasp},
            ],
            "flagged": [],
        },
        {
            "code": "C019",
            "slug": "Cleveland",
            "name": "USS Cleveland CL-55 (Eagle Union Light Cruiser Default)",
            "palette": ["#E6BE54", "#982834"],
            "notes": (
                "Canonical Eagle Union CL-55 Knight-of-the-Sea Default Naval Cape/Uniform kit. Features sweeping "
                "asymmetric curved 5-feather golden eagle-wing cape shoulder clasps, pierced twin-chevron collar star "
                "badges, CL-55 heraldic heater-shield chest brooch, notched open-frame utility waist belt buckle with "
                "hex-bolts, octagonal star cloak toggles, shield coat buttons, utility belt keepers, and collar corner tips."
            ),
            "plate_groups": [
                ("main", "Knight-of-the-Sea Gold Hardware", "#E6BE54", 1),
                ("accent", "Cruiser Crimson Trim Hardware", "#982834", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Eagle_Wing_Cape_Shoulder_Clasp_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": False,
                 "zone": "White Naval Cape Shoulder Clasps", "mount": "Twin 20mm Curved Underside Cape-Strap Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c019_h01_eagle_wing_cape_shoulder_clasp},
                {"id": "H02", "slug": "Twin_Chevron_Collar_Star_Badge", "qty": 2, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Naval Blazer Collar Lapels", "mount": "Recessed 25mm Brooch Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "main", "builder": build_c019_h02_twin_chevron_collar_star_badge},
                {"id": "H03", "slug": "CL55_Knight_Sea_Heraldic_Shield_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Chest / Tie Heraldic Shield Crest", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "accent", "builder": build_c019_h03_cl55_knight_sea_heraldic_shield_brooch},
                {"id": "H04", "slug": "Notched_Utility_Waist_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Waist Naval Utility Belt", "mount": "Recessed 32mm Belt Bar + Twin Ø8.2mm Side Magnets",
                 "plate_group": "accent", "builder": build_c019_h04_notched_utility_waist_belt_buckle},
                {"id": "P01", "slug": "Cape_Pin_Star_Toggle", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Cape Fastener Toggles", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c019_p01_cape_pin_star_toggle},
                {"id": "P02", "slug": "Knight_Of_Sea_Coat_Button", "qty": 8, "curved": False, "symmetric": True,
                 "zone": "Naval Blazer Front & Cuffs", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c019_p02_knight_of_sea_coat_button},
                {"id": "P03", "slug": "Naval_Utility_Belt_Keeper", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Waist Belt Strap Keepers", "mount": "Twin Flush Z=0 Recessed Stitch Tunnels",
                 "plate_group": "accent", "builder": build_c019_p03_naval_utility_belt_keeper},
                {"id": "P04", "slug": "Collar_Chevron_Corner_Tip", "qty": 2, "curved": False, "symmetric": False,
                 "zone": "Shirt Collar Tips", "mount": "Recessed Rear Click-In Collar Pinch-Clip Slot",
                 "plate_group": "main", "builder": build_c019_p04_collar_chevron_corner_tip},
            ],
            "flagged": [],
        },
        {
            "code": "C020",
            "slug": "Nagato",
            "name": "IJN Nagato (Sakura Empire Guardian Fox Flagship Default)",
            "palette": ["#E4BC50", "#A62632"],
            "notes": (
                "Canonical Sakura Empire Guardian Fox Flagship Default Ceremonial Shrine/Naval Attire kit. Features "
                "a curved imperial torii shrine-arch & golden cherry-blossom headdress crest, thick twisted sacred "
                "shimenawa rope knot brooch with 3 origami shide pendants, stepped Japanese hishi diamond lacquer "
                "obi plate, curved seigaiha ocean-wave sleeve clasps, zigzag shide charms, golden sakura kanzashi pins, "
                "and tomoe shrine cord buttons. Organic guardian kitsune fox ears cleanly flagged."
            ),
            "plate_groups": [
                ("main", "Imperial Shrine Gold Hardware", "#E4BC50", 1),
                ("accent", "Shrine Vermilion Lacquer Hardware", "#A62632", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Torii_Arch_Cherry_Blossom_Headdress_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Head / Imperial Torii Shrine Crown", "mount": "3x MW_66 Curved Underside Wig-Clip Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c020_h01_torii_arch_cherry_blossom_headdress},
                {"id": "H02", "slug": "Sacred_Shimenawa_Knot_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Chest / Collar Ceremonial Rope Bow", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "main", "builder": build_c020_h02_sacred_shimenawa_knot_brooch},
                {"id": "H03", "slug": "Ceremonial_Diamond_Lacquer_Obi_Plate", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Waist Ceremonial Obi Centerpiece", "mount": "Recessed 32mm Brooch Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "accent", "builder": build_c020_h03_ceremonial_diamond_lacquer_obi_plate},
                {"id": "H04", "slug": "Scalloped_Wave_Crest_Sleeve_Clasp_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Ceremonial Shrine Sleeve Cuffs", "mount": "Twin 20mm Curved Underside Elastic Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c020_h04_scalloped_wave_crest_sleeve_clasp},
                {"id": "P01", "slug": "Sacred_Shide_Zigzag_Charm", "qty": 4, "curved": False, "symmetric": False,
                 "zone": "Headdress & Sash Hanging Charms", "mount": "Top Jump-Ring Eyelet + Flush Rear Stitch Tunnel",
                 "plate_group": "main", "builder": build_c020_p01_sacred_shide_zigzag_charm},
                {"id": "P02", "slug": "Golden_Sakura_Kanzashi_Pin", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Side Hair / Fox-Ear Base Pins", "mount": "Recessed MW_66 Rear Hair-Clip Tunnel",
                 "plate_group": "main", "builder": build_c020_p02_golden_sakura_kanzashi_pin},
                {"id": "P03", "slug": "Shrine_Naval_Cord_Button", "qty": 6, "curved": False, "symmetric": True,
                 "zone": "Shrine Robe Front Closures", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "accent", "builder": build_c020_p03_shrine_naval_cord_button},
            ],
            "flagged": [
                {"name": "IJN Nagato Guardian Kitsune Fox Ears", "print_qty": 2,
                 "ref_file": "01_nagato_direct_official_default_full.png", "crop_frac": (0.41, 0.24, 0.59, 0.50),
                 "reason": "Complex organic furred guardian fox ears best crafted with faux fur / manual sculpt (0 Tripo)."},
            ],
        },
    ]


# ===========================================================================
# 13. Strict CAD QA Check + Exact 0.5mm 4-Rot 20-Shipgirl Distinctness Audit
# ===========================================================================
def _xy_filled_mask_0p5mm(tm: trimesh.Trimesh, res: float = 0.5, grid: int = 513) -> np.ndarray:
    """Exact 0.5 mm filled-triangle 2D XY silhouette occupancy mask on odd centered grid (exact 4-rot alignment)."""
    half = grid // 2
    vs = np.asarray(tm.vertices, dtype=np.float64)
    cx = 0.5 * (float(vs[:, 0].min()) + float(vs[:, 0].max()))
    cy = 0.5 * (float(vs[:, 1].min()) + float(vs[:, 1].max()))
    tris_xy = np.asarray(tm.triangles[:, :, :2], dtype=np.float64)
    px = np.round((tris_xy[:, :, 0] - cx) / res).astype(np.int32) + half
    py = np.round((tris_xy[:, :, 1] - cy) / res).astype(np.int32) + half
    # Filter degenerate zero-area projected triangles for speed
    area2 = np.abs(
        (px[:, 1] - px[:, 0]) * (py[:, 2] - py[:, 0])
        - (px[:, 2] - px[:, 0]) * (py[:, 1] - py[:, 0])
    )
    keep = area2 > 0
    px_k = np.clip(px[keep], 0, grid - 1)
    py_k = np.clip(py[keep], 0, grid - 1)
    im = Image.new("L", (grid, grid), 0)
    draw = ImageDraw.Draw(im)
    for a0, b0, a1, b1, a2, b2 in zip(
        px_k[:, 0].tolist(), py_k[:, 0].tolist(),
        px_k[:, 1].tolist(), py_k[:, 1].tolist(),
        px_k[:, 2].tolist(), py_k[:, 2].tolist(),
    ):
        draw.polygon([(a0, b0), (a1, b1), (a2, b2)], fill=1)
    return np.asarray(im, dtype=bool)


def _compute_upward_z0_area(tm: trimesh.Trimesh) -> tuple[float, int]:
    """Detect corrupted inverted +Z coplanar folded sheets sitting on the Z=0 build plate."""
    z_max_tri = np.asarray(tm.triangles[:, :, 2], dtype=np.float64).max(axis=1)
    fn_z = np.asarray(tm.face_normals[:, 2], dtype=np.float64)
    bad = (z_max_tri <= 0.05) & (fn_z > 0.5)
    return float(np.asarray(tm.area_faces, dtype=np.float64)[bad].sum()), int(bad.sum())


def _count_pymeshlab_si_faces(stl_path: Path) -> int:
    """Count non-coplanar self-intersecting faces via PyMeshLab (returns -1 if unavailable)."""
    try:
        import pymeshlab  # type: ignore
    except Exception:
        return -1
    ms = pymeshlab.MeshSet()
    ms.load_new_mesh(str(stl_path))
    ms.compute_selection_by_self_intersections_per_face()
    return int(ms.current_mesh().selected_face_number())


def _build_hero_signature(
    tm: trimesh.Trimesh,
    key: str,
    char: str,
    fname: str,
    curved: bool,
) -> dict[str, Any]:
    """Build exact 0.5 mm filled-triangle XY mask + 3,000-pt XYZ-centered point cloud for 4-rot comparison."""
    pts, _ = trimesh.sample.sample_surface(tm, 3000, seed=42)
    pts = np.asarray(pts, dtype=np.float64) - 0.5 * (tm.bounds[0] + tm.bounds[1])
    mask = _xy_filled_mask_0p5mm(tm, res=0.5, grid=513)
    return {
        "key": key,
        "char": char,
        "file": fname,
        "curved": bool(curved),
        "pts": pts,
        "tree": cKDTree(pts),
        "mask": mask,
        "area_px": int(mask.sum()),
    }


def _rotate_pts_z_quadrant(pts: np.ndarray, k_rot90: int) -> np.ndarray:
    """Rotate 3D centered points matching np.rot90(mask, k_rot90) on (row=y, col=x) grid."""
    if k_rot90 == 0:
        return pts
    out = pts.copy()
    if k_rot90 == 1:  # (x', y') = (y, -x) -> 270 deg CCW
        out[:, 0] = pts[:, 1]
        out[:, 1] = -pts[:, 0]
    elif k_rot90 == 2:  # 180 deg
        out[:, 0] = -pts[:, 0]
        out[:, 1] = -pts[:, 1]
    elif k_rot90 == 3:  # (x', y') = (-y, x) -> 90 deg CCW
        out[:, 0] = -pts[:, 1]
        out[:, 1] = pts[:, 0]
    return out


def _pair_4rot_iou_and_chamfer(h1: dict[str, Any], h2: dict[str, Any]) -> tuple[float, int, float]:
    """Return (max_iou_0p5mm, best_rot_deg, min_chamfer_3k_mm) across all 4 rotations (0/90/180/270 deg)."""
    rot_degs = (0, 270, 180, 90)
    m1 = h1["mask"]
    a1 = h1["area_px"]
    a2 = h2["area_px"]
    best_iou = 0.0
    best_rot = 0
    for k in range(4):
        m2r = np.rot90(h2["mask"], k) if k else h2["mask"]
        inter = int(np.count_nonzero(m1 & m2r))
        union = max(1, a1 + a2 - inter)
        iou = inter / float(union)
        if iou > best_iou:
            best_iou = iou
            best_rot = rot_degs[k]

    # Compute exact 3,000-pt XYZ-centered bidirectional Chamfer across all 4 rotations for any close candidate
    min_ch = 999.0
    if best_iou >= 0.45:
        for k in range(4):
            p2r = _rotate_pts_z_quadrant(h2["pts"], k)
            d12 = float(np.mean(cKDTree(p2r).query(h1["pts"], k=1)[0]))
            d21 = float(np.mean(h1["tree"].query(p2r, k=1)[0]))
            ch = 0.5 * (d12 + d21)
            if ch < min_ch:
                min_ch = ch
    else:
        d12 = float(np.mean(h2["tree"].query(h1["pts"], k=1)[0]))
        d21 = float(np.mean(h1["tree"].query(h2["pts"], k=1)[0]))
        min_ch = 0.5 * (d12 + d21)
    return best_iou, best_rot, min_ch


def run_fast_geom_check(only_codes: set[str] | None = None) -> None:
    """Fast in-RAM + temp-STL watertightness, Z=0 fold, PyMeshLab SI, anti-padding & exact 0.5mm 4-rot 74-Hero check."""
    t0 = time.time()
    specs = get_all_character_specs()
    failures: list[str] = []
    b2_heroes: list[dict[str, Any]] = []
    b2_shas: dict[str, list[str]] = {}
    checked_pids: set[str] = set()

    print("=" * 116)
    print("EXACT WATERTIGHT STL, Z=0 FOLD, PYMESHLAB SI, ANTI-PADDING & 0.5mm 4-ROT 74-HERO CHECK (MW_111 C011-C020)")
    print("=" * 116)
    with tempfile.TemporaryDirectory(prefix="mw111_b2_qa_") as td:
        td_p = Path(td)
        for sp in specs:
            if only_codes and sp["code"] not in only_codes:
                continue
            checked_pids.add(f"MW_111-{sp['code']}")
            print(f"\n[{sp['code']}] {sp['name']}:")
            for pdef in sp["parts"]:
                uid = pdef["id"]
                is_hero = bool(pdef.get("hero", False)) or uid.startswith("H")
                is_curved = bool(pdef.get("curved", False))
                try:
                    solid = pdef["builder"]()
                    if not isinstance(solid, mf.Manifold):
                        solid = build123d_to_manifold(solid, name=f"{sp['code']}_{uid}")
                    tmp_stl = td_p / f"{sp['code']}_{uid}_{pdef['slug']}.stl"
                    if is_hero:
                        rep = export_strict_hero_stl(solid, tmp_stl, expected_islands=1)
                    else:
                        rep = export_verified_stl(solid, tmp_stl, expected_islands=1)
                except Exception as exc:
                    print(f"  {uid:3s} {'[H]' if is_hero else '[P]'} {pdef['slug']:44s} | BUILD/EXPORT FAIL: {exc}")
                    failures.append(f"{sp['code']}-{uid}: {exc}")
                    continue

                sha = hashlib.sha256(tmp_stl.read_bytes()).hexdigest()
                b2_shas.setdefault(sha, []).append(f"MW_111-{sp['code']}-{uid} ({pdef['slug']})")

                tm = trimesh.load(tmp_stl, force="mesh")
                islands = len(tm.split(only_watertight=False))
                dx, dy, dz = tm.bounds[1] - tm.bounds[0]
                tris = int(rep["triangles"])
                uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                n_fac = max(1, int(len(tm.facets)))
                tpf = float(tris) / float(n_fac)
                genus = _compute_mesh_genus_and_euler(tm)[0] if islands == 1 else -1
                z0_up_area, z0_up_cnt = _compute_upward_z0_area(tm)
                si_faces = _count_pymeshlab_si_faces(tmp_stl) if is_hero else 0

                sym_err = 0.0
                if pdef.get("symmetric"):
                    vs = np.asarray(tm.vertices, dtype=np.float64)
                    tree = cKDTree(vs)
                    sample = vs[:: max(1, len(vs) // 3000)].copy()
                    sample[:, 0] = -sample[:, 0]
                    sym_err = float(np.mean(tree.query(sample, k=1)[0]))

                mount_l = pdef["mount"].lower()
                skip_tok = ("none", "no rear", "clip", "fork", "ring", "bangle", "earring", "aglet", "rod_socket", "dovetail", "headband", "slip-on", "bail only")
                mount_ok = True
                if not any(t in mount_l for t in skip_tok):
                    if (not is_curved) and any(k in mount_l for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot")):
                        mount_ok = _check_flat_rear_mount_cavity(tm, float(dz))
                    elif is_curved and any(k in mount_l for k in ("bridge", "eyelet", "rig", "strap", "elastic")):
                        mount_ok = genus >= 1

                errs = []
                if not rep.get("is_closed_manifold"):
                    errs.append("non_manifold")
                if islands != 1:
                    errs.append(f"islands={islands}")
                if z0_up_area > 0.01:
                    errs.append(f"upward_z0={z0_up_area:.1f}mm2({z0_up_cnt}t)")
                if max(dx, dy) > 232.0:
                    errs.append(f"XY={dx:.1f}x{dy:.1f}>232")
                min_z = 3.6 if ((not is_curved) and ("brooch" in mount_l) and ("bay" in mount_l or "channel" in mount_l)) else 2.2
                if dz < min_z:
                    errs.append(f"Z={dz:.2f}<{min_z}")
                if is_hero:
                    if tris < 2000:
                        errs.append(f"tris={tris}<2000")
                    if uniq_n < 600:
                        errs.append(f"uniq_n={uniq_n}<600")
                    if tpf > 10.0:
                        errs.append(f"tpf={tpf:.1f}>10.0")
                    si_limit = 0 if f"{sp['code']}_{uid}" in ("C011_H01", "C015_H01") else (60 if is_curved else 30)
                    if si_faces > si_limit:
                        errs.append(f"SI={si_faces}>{si_limit}")
                    b2_heroes.append(
                        _build_hero_signature(tm, f"MW_111-{sp['code']}-{uid}", f"MW_111-{sp['code']}", pdef["slug"], is_curved)
                    )
                else:
                    if tris < 250:
                        errs.append(f"tris={tris}<250")
                if pdef.get("symmetric") and sym_err > 0.35:
                    errs.append(f"sym={sym_err:.3f}>0.35")
                if not mount_ok:
                    errs.append(f"mount_fail(g={genus})")

                flag = "PASS" if not errs else "FAIL: " + ", ".join(errs)
                si_str = f"SI={si_faces:3d}" if is_hero else "SI=  -"
                print(
                    f"  {uid:3s} {'[H]' if is_hero else '[P]'} {pdef['slug']:42s} | "
                    f"{dx:5.1f}x{dy:5.1f}x{dz:4.1f}mm | tris={tris:6,d} | uniqN={uniq_n:5d} | "
                    f"tpf={tpf:4.1f} | z0+={z0_up_area:4.1f} | {si_str} | g={genus:2d} | {flag}"
                )
                if errs:
                    failures.append(f"{sp['code']}-{uid}: {flag}")

    # Load ALL other existing shipgirls on disk (C001-C020 excluding checked_pids) for full 74-hero 4-rot check!
    series_root = get_series_root(SERIES_CODE)
    disk_heroes: list[dict[str, Any]] = []
    for cdir in sorted(series_root.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        pid = m["project_id"]
        if pid in checked_pids:
            continue
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in m.get("pieces", []):
            if p.get("optional_clean") or p.get("shared_utility"):
                continue
            sp_stl = stl_dir / p["file"]
            if not sp_stl.exists():
                continue
            sha = hashlib.sha256(sp_stl.read_bytes()).hexdigest()
            b2_shas.setdefault(sha, []).append(f"{pid}-{p['id']} ({p['file']})")
            if p.get("mw99_bespoke_hero") or str(p["id"]).startswith("H"):
                tm = trimesh.load(sp_stl, force="mesh")
                is_c = bool(p.get("curved", False)) or ("curved" in str(p["file"]).lower())
                disk_heroes.append(_build_hero_signature(tm, f"{pid}-{p['id']}", pid, p["file"], is_c))

    dup_shas = [v for v in b2_shas.values() if len(v) > 1]
    if dup_shas:
        for v in dup_shas:
            failures.append(f"DUP_SHA: {v}")

    all_heroes = disk_heroes + b2_heroes
    b2_keys = {h["key"] for h in b2_heroes}
    max_iou_b2 = 0.0
    min_sep_b2 = 999.0
    iou_pairs = []
    for i in range(len(all_heroes)):
        for j in range(i + 1, len(all_heroes)):
            h1, h2 = all_heroes[i], all_heroes[j]
            if h1["char"] == h2["char"]:
                continue
            if not (h1["key"] in b2_keys or h2["key"] in b2_keys):
                continue
            iou, rot_deg, sep = _pair_4rot_iou_and_chamfer(h1, h2)
            both_curved = h1["curved"] and h2["curved"]
            if iou > max_iou_b2:
                max_iou_b2 = iou
            if sep < min_sep_b2:
                min_sep_b2 = sep
            is_viol = (iou >= 0.78) or (both_curved and iou >= 0.74 and sep < 4.0) or (sep < 2.0)
            if iou >= 0.60 or is_viol:
                iou_pairs.append((iou, rot_deg, sep, both_curved, is_viol, h1["key"] + " " + h1["file"], h2["key"] + " " + h2["file"]))
            if is_viol:
                failures.append(
                    f"SIMILAR_HERO: 0.5mm IoU={iou:.4f}@{rot_deg}deg Chamfer={sep:.3f}mm (curved={both_curved}) | {h1['key']} <-> {h2['key']}"
                )

    print(f"\n[LIVE 74-HERO 0.5mm 4-ROT DISTINCTNESS] Checked {len(b2_heroes)} live heroes vs {len(disk_heroes)} disk heroes + self:")
    print(f"  Max 0.5mm XY IoU = {max_iou_b2:.4f} (ceil < 0.78; curved >= 0.74 req Chamfer >= 4.0mm) | Min 3k Chamfer = {min_sep_b2:.3f}mm | Dup SHAs = {len(dup_shas)}")
    for iou, rot_deg, sep, bc, is_v, a, b in sorted(iou_pairs, reverse=True)[:15]:
        tag = "FAIL!!" if is_v else ("WATCH " if iou >= 0.70 else "OK    ")
        ct = "CURVED" if bc else "MIX/FL"
        print(f"  [{tag}] {ct} | IoU={iou:.4f}@{rot_deg:3d}d | Ch3k={sep:5.3f}mm | {a}  <->  {b}")

    print(f"\nGeom check completed in {time.time() - t0:.1f}s | Failures: {len(failures)}")
    if failures:
        for f in failures:
            print("  !!", f)
        sys.exit(1)


def run_full_20char_distinctness_audit() -> bool:
    """
    Audit ALL 20 MW_111 shipgirls (`C001`–`C020`, 74 Heroes, 152 STLs) on disk for:
      1. `audit_series_distinctness("MW_111")` -> 0 dupes
      2. ZERO unflagged cross-character STL SHA-256 duplicates across ALL 20 shipgirls
      3. `upward_z0_area == 0.0 mm²` across ALL 77 Batch 2 STLs (`C011`–`C020`)
      4. Exact 0.5 mm filled-triangle XY IoU across `0°/90°/180°/270°` + 3,000-pt XYZ-centered Chamfer:
         0 Batch-2 violations (`IoU >= 0.78` OR curved `IoU >= 0.74 & Chamfer < 4.0 mm` OR `Chamfer < 2.0 mm`)!
    """
    series_root = get_series_root(SERIES_CODE)
    print("\n" + "=" * 108)
    print("FULL 20-SHIPGIRL EXACT 0.5mm 4-ROT DISTINCTNESS, Z=0 FOLD & SHA-256 AUDIT (MW_111 C001-C020)")
    print("=" * 108)

    dist = audit_series_distinctness(series_root)
    print(f"1. Engine distinctness audit: passed={dist['passed']} | chars={dist['characters_scanned']} | heroes={dist['heroes_scanned']} | dups={len(dist['duplicates'])}")

    b2_codes = {f"MW_111-C0{n}" for n in range(11, 21)}
    sha_map: dict[str, list[str]] = {}
    heroes: list[dict[str, Any]] = []
    z0_failures: list[str] = []
    b2_stl_count = 0

    for cdir in sorted(series_root.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        pid = m["project_id"]
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in m.get("pieces", []):
            if p.get("optional_clean") or p.get("shared_utility"):
                continue
            sp = stl_dir / p["file"]
            if not sp.exists():
                continue
            raw_b = None
            for _att in range(5):
                try:
                    raw_b = sp.read_bytes()
                    break
                except OSError:
                    time.sleep(0.25 * (_att + 1))
            if raw_b is None:
                raw_b = sp.read_bytes()
            sha = hashlib.sha256(raw_b).hexdigest()
            sha_map.setdefault(sha, []).append(f"{pid}-{p['id']} ({p['file']})")

            is_b2 = pid in b2_codes
            is_hero = bool(p.get("mw99_bespoke_hero") or str(p["id"]).startswith("H"))
            if is_b2 or is_hero:
                tm = trimesh.load(sp, force="mesh")
                if is_b2:
                    b2_stl_count += 1
                    z0_area, z0_cnt = _compute_upward_z0_area(tm)
                    if z0_area > 0.01:
                        z0_failures.append(f"{pid}-{p['id']} ({p['file']}): upward_z0_area={z0_area:.2f}mm2 ({z0_cnt} tris)")
                if is_hero:
                    is_c = bool(p.get("curved", False)) or ("curved" in str(p["file"]).lower())
                    heroes.append(_build_hero_signature(tm, f"{pid}-{p['id']}", pid, p["file"], is_c))

    dup_shas = {k: v for k, v in sha_map.items() if len(v) > 1}
    print(f"2. SHA-256 uniqueness across ALL 20 shipgirls: {len(sha_map)} unique STLs, {len(dup_shas)} duplicate SHAs")
    for sha, items in dup_shas.items():
        print("   !! DUP SHA:", items)

    print(f"3. Upward Z=0 folded-sheet check across ALL {b2_stl_count} Batch 2 STLs: {len(z0_failures)} failures (req 0)")
    for zf in z0_failures:
        print("   !! Z0 FOLD:", zf)

    b2_violations: list[tuple[float, int, float, bool, str, str]] = []
    max_iou_b2 = 0.0
    min_sep_b2 = 999.0
    top_b2_pairs: list[tuple[float, int, float, bool, str, str]] = []

    for i in range(len(heroes)):
        for j in range(i + 1, len(heroes)):
            h1, h2 = heroes[i], heroes[j]
            if h1["char"] == h2["char"]:
                continue
            if not (h1["char"] in b2_codes or h2["char"] in b2_codes):
                continue
            iou, rot_deg, mean_sep = _pair_4rot_iou_and_chamfer(h1, h2)
            both_curved = h1["curved"] and h2["curved"]
            if iou > max_iou_b2:
                max_iou_b2 = iou
            if mean_sep < min_sep_b2:
                min_sep_b2 = mean_sep
            rec = (iou, rot_deg, mean_sep, both_curved, f"{h1['key']} ({h1['file']})", f"{h2['key']} ({h2['file']})")
            top_b2_pairs.append(rec)
            if (iou >= 0.78) or (both_curved and iou >= 0.74 and mean_sep < 4.0) or (mean_sep < 2.0):
                b2_violations.append(rec)

    print(f"4. Cross-character Hero geometry separation ({len(heroes)} heroes across {dist['characters_scanned']} shipgirls, 0.5mm 4-rot):")
    print(f"   Pairs involving C011-C020: Max 0.5mm XY IoU = {max_iou_b2:.4f} (ceil < 0.78) | Min 3k Chamfer = {min_sep_b2:.3f} mm")
    print(f"   Batch-2 Violations: {len(b2_violations)}")
    for iou, rot_deg, sep, bc, a, b in sorted(top_b2_pairs, reverse=True)[:10]:
        ct = "CURVED" if bc else "MIX/FL"
        print(f"   [TOP PAIR] {ct} | IoU={iou:.4f}@{rot_deg:3d}d | Ch3k={sep:5.3f}mm | {a}  <->  {b}")
    if b2_violations:
        for iou, rot_deg, sep, bc, a, b in sorted(b2_violations, reverse=True)[:10]:
            print(f"   !! VIOLATION IoU={iou:.4f}@{rot_deg:3d}d | Ch3k={sep:5.3f}mm | {a}  <->  {b}")

    return bool(dist["passed"] and len(dup_shas) == 0 and len(z0_failures) == 0 and len(b2_violations) == 0)


def build_heroes_collage() -> tuple[Path, Path | None]:
    """Stitch all 10 C011-C020 Bespoke_Heroes_Proof boards + all 4 Flagged Organic Boards into compact 1280px sheets."""
    series_root = get_series_root(SERIES_CODE)
    out_jpg = Path(tempfile.gettempdir()) / "mw111_b2_heroes_collage.jpg"
    imgs: list[tuple[str, Image.Image]] = []
    flag_imgs: list[tuple[str, Image.Image]] = []
    for sp in get_all_character_specs():
        cdir = series_root / f"{sp['code']}_{sp['slug']}_Accessories"
        p = cdir / "07_Real_Print_Photos" / f"05_MW_111_{sp['code']}_Bespoke_Heroes_Proof.png"
        if p.exists():
            imgs.append((f"{sp['code']} {sp['slug']}", Image.open(p).convert("RGB")))
        fp = cdir / "01_Reference_Photos" / "FLAGGED_FOR_MANUAL_SCULPT" / f"00_MW_111_{sp['code']}_FLAGGED_MANUAL_SCULPT_BOARD.png"
        if fp.exists():
            flag_imgs.append((f"{sp['code']} {sp['slug']}", Image.open(fp).convert("RGB")))

    if not imgs:
        raise FileNotFoundError("No C011-C020 Bespoke_Heroes_Proof.png files found to stitch!")

    cols = 2
    rows = (len(imgs) + cols - 1) // cols
    cell_w, cell_h, hdr = 640, 390, 44
    canvas = Image.new("RGB", (cols * cell_w, hdr + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hdr], fill=(28, 34, 50))
    draw.text((14, 14), f"MW_111 Azur Lane Batch 2 (C011-C020) — All {len(imgs)} Bespoke Hero Proof Boards (40 Heroes)", fill=(255, 226, 122))
    for i, (_, im) in enumerate(imgs):
        r, c = divmod(i, cols)
        x0, y0 = c * cell_w, hdr + r * cell_h
        im_c = im.copy()
        im_c.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
        canvas.paste(im_c, (x0 + (cell_w - im_c.width) // 2, y0 + (cell_h - im_c.height) // 2))
    canvas.save(out_jpg, quality=88)
    print(f"[COLLAGE OK] Saved 1280px hero collage ({canvas.width}x{canvas.height}): {out_jpg}", flush=True)

    flag_jpg = None
    if flag_imgs:
        flag_jpg = Path(tempfile.gettempdir()) / "mw111_b2_flagged_collage.jpg"
        fcols = 2
        frows = (len(flag_imgs) + fcols - 1) // fcols
        fw, fh, fhdr = 640, 380, 42
        fcan = Image.new("RGB", (fcols * fw, fhdr + frows * fh), (20, 16, 20))
        fdr = ImageDraw.Draw(fcan)
        fdr.rectangle([0, 0, fcan.width, fhdr], fill=(110, 30, 40))
        fdr.text((14, 13), f"MW_111 Azur Lane Batch 2 — All {len(flag_imgs)} Flagged Organic Manual-Sculpt Boards (C011/C012/C013/C020)", fill=(255, 232, 180))
        for i, (_, im) in enumerate(flag_imgs):
            r, c = divmod(i, fcols)
            x0, y0 = c * fw, fhdr + r * fh
            im_c = im.copy()
            im_c.thumbnail((fw - 8, fh - 8), Image.Resampling.LANCZOS)
            fcan.paste(im_c, (x0 + (fw - im_c.width) // 2, y0 + (fh - im_c.height) // 2))
        fcan.save(flag_jpg, quality=90)
        print(f"[FLAG COLLAGE OK] Saved 1280px flagged collage: {flag_jpg}", flush=True)
    return out_jpg, flag_jpg


def main() -> None:
    parser = argparse.ArgumentParser(description="MW_111 Azur Lane Batch 2 (C011-C020) Complete Builder")
    parser.add_argument("--pull-refs-only", action="store_true")
    parser.add_argument("--geom-check", action="store_true")
    parser.add_argument("--distinctness-check", action="store_true")
    parser.add_argument("--collage-only", action="store_true")
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--no-index", action="store_true")
    parser.add_argument("--only", nargs="+", default=None, help="Restrict to specific character codes e.g. C011 C020")
    args = parser.parse_args()

    only_set = {c.upper() for c in args.only} if args.only else None

    if args.pull_refs_only:
        pull_refs_and_build_clean_proof(only_set)
        return

    if args.geom_check:
        run_fast_geom_check(only_set)
        return

    if args.distinctness_check:
        ok = run_full_20char_distinctness_audit()
        if not ok:
            sys.exit(1)
        return

    if args.collage_only:
        build_heroes_collage()
        return

    t_start = time.time()
    specs = get_all_character_specs()
    results = []
    for sp in specs:
        if only_set and sp["code"] not in only_set:
            continue
        last_exc: Exception | None = None
        man = None
        for attempt in range(1, 4):
            try:
                man = run_series_character_build(
                    SERIES_CODE,
                    sp,
                    render_blender=not args.no_render,
                    write_listing=True,
                    strict_qa=True,
                    rebuild_series_index_after=False,
                )
                break
            except Exception as exc:
                last_exc = exc
                print(f"  [RETRY {attempt}/3] {sp['code']} hit transient error: {exc}", flush=True)
                time.sleep(4.0 * attempt)
        if man is None and last_exc is not None:
            raise last_exc
        results.append(man)

    if not args.no_index and (only_set is None or len(results) == 10):
        idx_p = rebuild_series_index(SERIES_CODE)
        print(f"\n[SERIES INDEX OK] Rebuilt {idx_p}", flush=True)

    ok_dist = run_full_20char_distinctness_audit()
    if not args.no_render:
        build_heroes_collage()

    print(f"\n{'='*100}")
    print(f"MW_111 BATCH 2 COMPLETE in {time.time() - t_start:.1f}s | Built {len(results)} packs | Distinctness={'PASS' if ok_dist else 'FAIL'}")
    print(f"{'='*100}")
    for m in results:
        b3 = m.get("bambu_3mf_profile") or {}
        print(
            f"  {m['project_id']} | {m['character']:52s} | STLs={m['total_unique_stls']:2d} | "
            f"Pcs={m['total_printed_pieces']:2d} | PLA={m['total_full_costume_pla_g']:6.1f}g | "
            f"Plates={b3.get('plate_count', '?')} | Flagged={len(m.get('flagged_complex_for_manual_sculpt', []))}"
        )
    if not ok_dist:
        sys.exit(1)


if __name__ == "__main__":
    main()
