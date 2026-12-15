#!/usr/bin/env python3
"""
MW_111 — Azur Lane (Default Naval & Oath Uniforms ONLY) Complete 10-Character Cast (`C001`–`C010`)
==================================================================================================
Museum-Grade Zero-Tripo Procedural 3D Cosplay Accessory Kits (`@CosplayDad3D`)

STRICT CANONICAL NAVAL UNIFORM POLICY:
  - ZERO swimsuits, boudoir, bunny, lingerie, or race-queen skins.
  - All references verified from official Azur Lane Default Naval artwork + clean Default costume listings.
  - ZERO flat-face subdivision padding (`refine_to_length` NEVER used on flat faces).
  - 60 unique watertight 2-manifold STLs (30 bespoke orthographic sculpted Heroes + 30 bespoke Hardware STLs).

Characters:
  - C001 Formidable       (Royal Navy — Default Gothic Carrier Dress)
  - C002 Enterprise       (Eagle Union — Default Naval Admiral Coat)
  - C003 Belfast          (Royal Navy — Default Head Maid Uniform)
  - C004 Prinz Eugen      (Iron Blood — Default Naval Officer Uniform)
  - C005 Cheshire         (Royal Navy — Default Cat-Headband Maid/Carrier Outfit)
  - C006 New Jersey       (Eagle Union — Default Black Dragon Visor Uniform)
  - C007 Taihou & Shinano (Sakura Empire — Default Kimono/Oiran Carrier Outfits)
  - C008 Atago & Takao    (Sakura Empire — Default Naval Officer Uniforms)
  - C009 Bismarck         (Iron Blood — Default Flagship Admiral Uniform / KMS Hindenburg)
  - C010 Unicorn & Laffey (Royal Navy / Eagle Union — Default Ribbon/Star Uniforms)

Run:
  python scripts/mw111_azur_lane_c001_c010.py
  python scripts/mw111_azur_lane_c001_c010.py --only C001 C002
  python scripts/mw111_azur_lane_c001_c010.py --pull-refs-only
"""

from __future__ import annotations

import argparse
import hashlib
import math
import shutil
import sys
import tempfile
import time
from pathlib import Path

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_halo_and_laurel_primitives import (
    _beveled_bar_2d,
    _beveled_polygon_prism,
    _ensure_ccw,
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
    build_laurel_leaf_blade,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    audit_series_distinctness,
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

SERIES_CODE = "MW_111"

_STRICT_EXTRA_DENY = [
    "boudoir", "swimsuit", "bunny", "bunnysuit", "cheongsam", "qipao",
    "wedding", "bride", "oath", "lingerie", "sheer", "casual", "magical",
    "zombine", "fanart", "still illustration", "guardian angel", "languid",
    "dancing", "moonlight", "forbidden", "muse", "race", "sexy", "18+",
]


# ===========================================================================
# 0. Canonical Default Naval Reference Queries (`C001`–`C010`)
# ===========================================================================
def get_mw111_ref_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            code="C001",
            slug="Formidable",
            name="HMS Formidable (Royal Navy Default)",
            search_terms=["formidable"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_art", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/147/Default/image.png"),
                ("ezcosplay_default", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_formidable_cosplay_costume-1_1.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C002",
            slug="Enterprise",
            name="USS Enterprise CV-6 (Eagle Union Default)",
            search_terms=["__direct_only_enterprise__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_art", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/077/Default/image.png"),
                ("ezcosplay_default_front", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_enterprise_cosplay_costume-01.jpg"),
                ("ezcosplay_default_angle", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_enterprise_cosplay_costume-02.jpg"),
                ("ezcosplay_default_back", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_enterprise_cosplay_costume-03.jpg"),
                ("ezcosplay_default_detail", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_enterprise_cosplay_costume-04.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C003",
            slug="Belfast",
            name="HMS Belfast (Royal Navy Head Maid Default)",
            search_terms=["__direct_only_belfast__"],
            allow_keywords=["maid"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_art", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/115/Default/image.png"),
                ("ezcosplay_default_front", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_hms_belfast_cosplay_costume-1.jpg"),
                ("ezcosplay_default_angle", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_hms_belfast_cosplay_costume-2.jpg"),
                ("ezcosplay_default_back", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_hms_belfast_cosplay_costume-3.jpg"),
                ("ezcosplay_default_detail", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_hms_belfast_cosplay_costume-4.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C004",
            slug="Prinz_Eugen",
            name="KMS Prinz Eugen (Iron Blood Officer Default)",
            search_terms=["__direct_only_prinz_eugen__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_art", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/244/Default/image.png"),
                ("ezcosplay_headwear_ref", "https://cdn.ezcosplay.com/media/catalog/product/2/4/2448533_1607892839_1.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C005",
            slug="Cheshire",
            name="HMS Cheshire (Royal Navy Cat-Headband Default)",
            search_terms=["cheshire"],
            allow_keywords=["maid"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_art", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/Plan013/Default/image.png"),
                ("ezcosplay_default", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_hms_cheshire_cosplay_costume_1.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C006",
            slug="New_Jersey",
            name="USS New Jersey BB-62 (Eagle Union Black Dragon Default)",
            search_terms=["__direct_only_new_jersey__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_default_full", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/068/Default/image.png"),
                ("official_default_nobg", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/068/Default/image.nobg.png"),
            ],
        ),
        CharacterRefQuery(
            code="C007",
            slug="Taihou_Shinano",
            name="IJN Taihou & IJN Shinano (Sakura Empire Default)",
            search_terms=["__direct_only_taihou_shinano__"],
            allow_keywords=["kimono"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_taihou_default", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/230/Default/image.png"),
                ("official_shinano_default", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/231/Default/image.png"),
                ("ezcosplay_shinano_default", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_shinano_cosplay_costume_1_1.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C008",
            slug="Atago_Takao",
            name="IJN Atago & IJN Takao (Sakura Naval Officer Default)",
            search_terms=["__direct_only_atago_takao__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_atago_default", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/201/Default/image.png"),
                ("official_takao_default", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/200/Default/image.png"),
                ("ezcosplay_atago_default_1", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur-lane-atago-cosplay-costume-1.jpg"),
                ("ezcosplay_atago_default_2", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur-lane-atago-cosplay-costume-2.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C009",
            slug="Bismarck_Hindenburg",
            name="KMS Bismarck & Hindenburg (Iron Blood Flagship Default)",
            search_terms=["__direct_only_bismarck_hindenburg__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_bismarck_default", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/250/Default/image.png"),
                ("official_hindenburg_default", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/499090/painting.png"),
                ("official_bismarck_zwei_default", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/405050/painting.png"),
                ("ezcosplay_bismarck_default_uniform", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_bismarck_new_edition_cosplay_costume.jpg"),
            ],
        ),
        CharacterRefQuery(
            code="C010",
            slug="Unicorn_Laffey_II",
            name="HMS Unicorn & USS Laffey II (Default Ribbon/Star Uniforms)",
            search_terms=["__direct_only_unicorn_laffey__"],
            extra_deny=_STRICT_EXTRA_DENY,
            direct_urls=[
                ("official_unicorn_default", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/142/Default/image.png"),
                ("official_laffey_ii_default", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/101510/painting.png"),
                ("official_laffey_ii_nobg", "https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/skin/101510/painting_n.png"),
                ("official_unicorn_retrofit", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/142/Retrofit/image.png"),
                ("official_laffey_retrofit", "https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skins/019/Retrofit/image.png"),
                ("ezcosplay_laffey_default", "https://cdn.ezcosplay.com/media/catalog/product/a/z/azur_lane_uss_laffey_cosplay_costume_-1.jpg"),
            ],
        ),
    ]


# ===========================================================================
# 1. Shared Naval & Faction Sculpting Primitives (Zero Flat-Face Padding!)
# ===========================================================================
def _ground(m: mf.Manifold) -> mf.Manifold:
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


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


def _apply_hair_clip_slot(m: mf.Manifold, cx: float = 0.0, cy: float = 0.0, wide: bool = True) -> mf.Manifold:
    """Dead-flat Z=0 hidden rear hair-clip / alligator-clip pass-through tunnel."""
    return apply_recessed_stitch_tunnel(
        m,
        cx=cx,
        cy=cy,
        bar_width=5.8 if wide else 4.2,
        bar_thick=1.25,
        tunnel_w=9.8 if wide else 7.2,
        tunnel_h=2.05,
        pocket_len=3.2,
        axis="x",
    )


def _sculpt_naval_anchor(
    height_mm: float = 48.0,
    z_base: float = 0.0,
    z_peak: float = 8.4,
    with_rope: bool = True,
) -> mf.Manifold:
    """Museum-grade Admiralty fouled anchor built from continuous C^2 ribbons, diamond flukes & domed collar."""
    sc = float(height_mm) / 48.0
    parts: list[mf.Manifold] = []

    # Tapered vertical shank with sculpted keel ridge
    sh_L = [(-2.0 * sc, 16.5 * sc), (-2.3 * sc, 4.0 * sc), (-2.8 * sc, -11.0 * sc), (-3.4 * sc, -19.5 * sc), (0.0, -23.5 * sc)]
    sh_R = [(-x, y) for (x, y) in sh_L]
    parts.append(
        build_sculpted_ribbon_mm(
            sh_L, sh_R,
            prof_baroque_keel(z_foot=z_base + 1.8, z_peak_fn=z_peak, sharpness=0.62),
            n_s=44, n_u=20, z_base=z_base - 0.5, min_tip_w_mm=1.2, name="anchor_shank",
        )
    )

    # Sweeping curved anchor fluke arms (mirrored L/R) with diamond arrow spade tips
    fl_t = np.linspace(0.0, 1.0, 9)
    f_in, f_out = [], []
    for t in fl_t:
        ang = math.radians(-90.0 + t * 124.0)
        rc = (14.5 + 2.2 * math.sin(t * math.pi)) * sc
        hw = (3.0 - 1.3 * t) * sc
        ca, sa = math.cos(ang), math.sin(ang)
        cy = -5.5 * sc
        f_in.append([(rc - hw) * ca, cy + (rc - hw) * sa])
        f_out.append([(rc + hw) * ca, cy + (rc + hw) * sa])
    fluke_r = build_sculpted_ribbon_mm(
        f_in, f_out,
        prof_baroque_keel(z_foot=z_base + 1.8, z_peak_fn=z_peak - 0.3, sharpness=0.65),
        n_s=48, n_u=20, z_base=z_base - 0.5, min_tip_w_mm=1.2, name="anchor_fluke_r",
    )
    # Sharp diamond palm spade at fluke tip
    tip_x = 14.5 * sc * math.cos(math.radians(34.0))
    tip_y = -5.5 * sc + 14.5 * sc * math.sin(math.radians(34.0))
    spade_r = make_faceted_diamond_gem_mm(
        tip_x, tip_y, rx=4.2 * sc, ry=6.0 * sc,
        z_base=z_base, z_girdle=z_peak - 2.0, z_apex=z_peak + 0.8, rot_deg=-26.0, name="anchor_spade",
    )
    parts.append(mirror_x_union(fluke_r + spade_r))

    # Crossed horizontal stock bar with domed brass end-balls
    st_L = [(-13.5 * sc, 9.2 * sc), (0.0, 8.6 * sc), (13.5 * sc, 9.2 * sc)]
    st_R = [(-13.5 * sc, 13.4 * sc), (0.0, 13.8 * sc), (13.5 * sc, 13.4 * sc)]
    parts.append(
        build_sculpted_ribbon_mm(
            st_L, st_R,
            prof_baroque_keel(z_foot=z_base + 1.8, z_peak_fn=z_peak - 0.4, sharpness=0.55),
            n_s=36, n_u=18, z_base=z_base - 0.5, name="anchor_stock",
        )
    )
    ball_r = make_domed_bead_mm(14.5 * sc, 11.3 * sc, 2.8 * sc, 2.8 * sc, z_base=z_base, z_foot=z_base + 2.2, z_peak=z_peak + 0.6, n_ang=24, n_rad=8)
    parts.append(mirror_x_union(ball_r))

    # Top shackle ring + collar bead
    ang_r = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    r_o, r_i = 5.4 * sc, 2.6 * sc
    cy_ring = 20.5 * sc
    ro = np.column_stack([r_o * np.cos(ang_r), cy_ring + r_o * np.sin(ang_r)])
    ri = np.column_stack([r_i * np.cos(ang_r), cy_ring + r_i * np.sin(ang_r)])
    parts.append(
        build_closed_ring_ribbon_mm(
            ri, ro, prof_baroque_keel(z_foot=z_base + 1.6, z_peak_fn=z_peak - 0.4, sharpness=0.42),
            n_u=18, z_base=z_base - 0.5, name="anchor_shackle",
        )
    )
    parts.append(make_domed_bead_mm(0.0, 11.2 * sc, 3.6 * sc, 3.6 * sc, z_base=z_base, z_foot=z_base + 2.2, z_peak=z_peak + 0.9, n_ang=24, n_rad=8))
    parts.append(make_domed_bead_mm(0.0, -18.8 * sc, 4.2 * sc, 4.2 * sc, z_base=z_base, z_foot=z_base + 2.2, z_peak=z_peak + 0.8, n_ang=24, n_rad=8))

    # Optional S-curved fouled hawser rope weaving across shank
    if with_rope:
        rp_mid = np.array([
            [5.0 * sc, 18.0 * sc], [10.5 * sc, 12.0 * sc], [7.0 * sc, 4.5 * sc],
            [-6.5 * sc, -1.5 * sc], [-8.5 * sc, -9.5 * sc], [-3.0 * sc, -15.5 * sc],
        ])
        rp_L, rp_R = [], []
        for i in range(len(rp_mid)):
            p0 = rp_mid[max(0, i - 1)]
            p1 = rp_mid[min(len(rp_mid) - 1, i + 1)]
            d = p1 - p0
            ln = max(float(np.hypot(d[0], d[1])), 1e-6)
            nx, ny = -d[1] / ln, d[0] / ln
            hw = 1.65 * sc
            rp_L.append([rp_mid[i, 0] - hw * nx, rp_mid[i, 1] - hw * ny])
            rp_R.append([rp_mid[i, 0] + hw * nx, rp_mid[i, 1] + hw * ny])
        parts.append(
            build_sculpted_ribbon_mm(
                rp_L, rp_R,
                prof_baroque_keel(
                    z_foot=z_base + 2.0,
                    z_peak_fn=lambda s: z_peak + 0.8 + 0.45 * math.sin(s * 18.0 * math.pi),
                    sharpness=0.25,
                ),
                n_s=56, n_u=16, z_base=z_base - 0.5, name="anchor_rope",
            )
        )

    return clip_flat_back(union_all(parts), z_min=z_base)


def _sculpt_pattee_iron_cross(
    size_mm: float = 54.0,
    z_base: float = 0.0,
    z_rim: float = 8.4,
    z_field: float = 5.6,
    arm_flare: float = 1.0,
) -> mf.Manifold:
    """Authentic Iron Blood concave-flared Pattée Gothic Cross with stepped double silver bevel rims."""
    R = 0.5 * float(size_mm)
    parts: list[mf.Manifold] = []
    # Build one arm along +Y with smooth concave C^2 flare, then copy at 0, 90, 180, 270 deg!
    s_pts = np.linspace(0.0, 1.0, 9)
    # Half-width flares gracefully from narrow waist (0.20*R) to wide notched gothic tip (0.48*R)
    hw_out = R * (0.19 + 0.29 * arm_flare * (s_pts ** 1.55))
    ys = R * (0.12 + 0.88 * s_pts)
    L_arm = np.column_stack([-hw_out, ys])
    R_arm = np.column_stack([hw_out, ys])

    def _cross_arm_prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        # Proud outer silver bevel rims flanking recessed dark iron enamel field + crisp central rib!
        d = np.abs(2.0 * u - 1.0)  # 0 center, 1 outer edge
        edge_rim = np.exp(-np.power((d - 0.80) / 0.14, 2.0))
        end_rim = np.exp(-np.power((s - 0.94) / 0.08, 2.0))
        inner_step = 0.35 * np.exp(-np.power((d - 0.58) / 0.10, 2.0))
        center_spine = 0.22 * np.exp(-np.power(d / 0.14, 2.0)) * (1.0 - 0.4 * s)
        rim_h = np.maximum(edge_rim, end_rim)
        outer_roll = np.power(np.maximum(0.0, 1.0 - np.power(np.clip((d - 0.86) / 0.14, 0.0, 1.0), 2.0)), 0.55)
        h_field = z_field + (z_rim - z_field) * np.clip(rim_h + inner_step + center_spine, 0.0, 1.0)
        return z_base + 1.8 + (h_field - (z_base + 1.8)) * outer_roll

    arm_n = build_sculpted_ribbon_mm(
        L_arm, R_arm, _cross_arm_prof, n_s=44, n_u=28, z_base=z_base - 0.5, name="iron_cross_arm"
    )
    for deg in (0.0, 90.0, 180.0, 270.0):
        parts.append(arm_n.rotate([0.0, 0.0, deg]))

    # Solid octagonal stepped center hub bridging all 4 arms
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    hub_o = np.column_stack([0.28 * R * np.cos(ang8), 0.28 * R * np.sin(ang8)])
    parts.append(_beveled_poly(hub_o, z_thick=z_rim - z_base + 0.4, bevel=1.2, z_base=z_base, bot_bevel=0.0, name="ic_hub"))
    return clip_flat_back(union_all(parts), z_min=z_base)


def _sculpt_sakura_blossom(
    dia_mm: float = 34.0,
    z_base: float = 0.0,
    z_peak: float = 6.6,
    rot_deg: float = 0.0,
) -> mf.Manifold:
    """5-petal notched Sakura blossom with cupped concave petals, central petal veins & 5 stamen beads."""
    R = 0.5 * float(dia_mm)
    parts: list[mf.Manifold] = []

    # Build one sculpted notched sakura petal pointing along +Y
    s_ctrl = np.array([0.0, 0.20, 0.45, 0.72, 0.90, 1.0])
    hw_ctrl = R * np.array([0.14, 0.28, 0.44, 0.48, 0.36, 0.16])
    y_ctrl = R * np.array([0.08, 0.26, 0.52, 0.78, 0.95, 1.00])
    L_p = np.column_stack([-hw_ctrl, y_ctrl])
    R_p = np.column_stack([hw_ctrl, y_ctrl])

    def _sakura_petal_prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        d = np.abs(2.0 * u - 1.0)
        # Cupped outer petal rim, velvety concave trough, and subtle apical Sakura cleft notch at s->1, d->0!
        dome = np.power(np.maximum(0.0, 1.0 - d * d), 0.55)
        cup = 0.28 * np.exp(-np.power((d - 0.65) / 0.22, 2.0))
        vein = -0.18 * np.exp(-np.power(d / 0.16, 2.0)) * math.sin(s * math.pi)
        cleft = -0.35 * (s ** 3.0) * np.exp(-np.power(d / 0.24, 2.0))
        long_env = 0.55 + 0.45 * math.sin(min(s * 1.1, 1.0) * math.pi * 0.85)
        h = np.clip((0.72 * dome + cup + vein + cleft) * long_env, 0.05, 1.05)
        return z_base + 1.5 + (z_peak - (z_base + 1.5)) * h

    petal = build_sculpted_ribbon_mm(
        L_p, R_p, _sakura_petal_prof, n_s=28, n_u=22, z_base=z_base - 0.5, min_tip_w_mm=1.0, name="sakura_petal"
    )
    # V-notch cutter at petal apex for authentic Sakura cleft silhouette!
    notch = mf.Manifold.cylinder(z_peak + 4.0, 0.11 * R, 0.11 * R, circular_segments=16).translate([0.0, 1.03 * R, z_base - 1.0])
    petal = petal - notch

    for k in range(5):
        deg = rot_deg + k * 72.0
        parts.append(petal.rotate([0.0, 0.0, deg]))
        rad = math.radians(deg + 90.0)
        parts.append(
            make_domed_bead_mm(
                0.26 * R * math.cos(rad), 0.26 * R * math.sin(rad),
                0.11 * R, 0.11 * R,
                z_base=z_base, z_foot=z_peak - 1.4, z_peak=z_peak + 0.9, n_ang=18, n_rad=6,
            )
        )
    parts.append(
        make_domed_bead_mm(
            0.0, 0.0, 0.20 * R, 0.20 * R,
            z_base=z_base, z_foot=z_peak - 1.2, z_peak=z_peak + 1.4, n_ang=24, n_rad=8,
        )
    )
    return clip_flat_back(union_all(parts), z_min=z_base)


def _sculpt_chrysanthemum_rosette(
    dia_mm: float = 34.0,
    n_petals: int = 16,
    z_base: float = 0.0,
    z_peak: float = 7.4,
) -> mf.Manifold:
    """Imperial 16-petal Japanese Kikuka chrysanthemum rosette with ridged curved petals & domed core."""
    R = 0.5 * float(dia_mm)
    parts: list[mf.Manifold] = []
    # Single radial petal pointing +Y
    s_c = np.array([0.0, 0.25, 0.55, 0.82, 1.0])
    hw = R * np.array([0.09, 0.13, 0.16, 0.14, 0.06])
    ys = R * np.array([0.16, 0.38, 0.64, 0.88, 1.00])
    pet = build_sculpted_ribbon_mm(
        np.column_stack([-hw, ys]),
        np.column_stack([hw, ys]),
        prof_baroque_keel(
            z_foot=z_base + 1.6,
            z_peak_fn=lambda s: z_peak - 1.2 * (s ** 1.6) + 0.5 * math.sin(s * math.pi),
            sharpness=0.58,
        ),
        n_s=20, n_u=14, z_base=z_base - 0.4, min_tip_w_mm=0.9, name="kiku_petal",
    )
    for k in range(n_petals):
        parts.append(pet.rotate([0.0, 0.0, k * (360.0 / n_petals)]))
    # Solid sculpted center dome & collar ring
    parts.append(make_domed_bead_mm(0.0, 0.0, 0.34 * R, 0.34 * R, z_base=z_base, z_foot=z_peak - 1.4, z_peak=z_peak + 1.4, n_ang=32, n_rad=10))
    return clip_flat_back(union_all(parts), z_min=z_base)


def _sculpt_swept_feather_wing_right(
    span_x: float = 46.0,
    rise_y: float = 22.0,
    n_feathers: int = 5,
    angular: bool = False,
    z_base: float = 0.0,
    z_peak: float = 8.0,
    x_root: float = 8.0,
    y_root: float = 0.0,
) -> mf.Manifold:
    """Swept multi-feather sculpted right wing (+X) built from overlapping C^2 acanthus plumage blades."""
    parts: list[mf.Manifold] = []
    for i in range(n_feathers):
        frac = i / max(n_feathers - 1, 1)
        # Top feather longest & highest; lower feathers tier inward cleanly
        L_f = span_x * (1.0 - 0.42 * frac)
        y0 = y_root + (0.28 - 0.56 * frac) * rise_y
        y_tip = y_root + (1.00 - 1.18 * frac) * rise_y
        w_base = (5.4 - 0.9 * frac) * (span_x / 46.0)
        w_mid = (6.6 - 1.0 * frac) * (span_x / 46.0)
        w_tip = (1.1 if angular else 1.5) * (span_x / 46.0)

        if angular:
            # Crisp swept Iron Blood / cyber blade curvature
            cx = [x_root, x_root + 0.45 * L_f, x_root + 0.80 * L_f, x_root + L_f]
            cy = [y0, y0 + 0.32 * (y_tip - y0) + 2.5, y0 + 0.72 * (y_tip - y0) + 1.5, y_tip]
        else:
            # Graceful arched Eagle / Angel plumage curvature
            cx = [x_root, x_root + 0.38 * L_f, x_root + 0.74 * L_f, x_root + L_f]
            cy = [y0, y0 + 0.55 * (y_tip - y0) + 4.5, y0 + 0.92 * (y_tip - y0) + 2.0, y_tip]

        ws = [w_base, w_mid, 0.76 * w_mid, w_tip]
        L_pts, R_pts = [], []
        for k in range(4):
            dx = cx[min(3, k + 1)] - cx[max(0, k - 1)]
            dy = cy[min(3, k + 1)] - cy[max(0, k - 1)]
            ln = max(math.hypot(dx, dy), 1e-6)
            nx, ny = -dy / ln, dx / ln
            L_pts.append([cx[k] - 0.5 * ws[k] * nx, cy[k] - 0.5 * ws[k] * ny])
            R_pts.append([cx[k] + 0.5 * ws[k] * nx, cy[k] + 0.5 * ws[k] * ny])

        zp_i = z_peak - 0.45 * i
        blade = build_sculpted_ribbon_mm(
            L_pts, R_pts,
            prof_acanthus_blade(
                z_foot_L=z_base + 1.8,
                z_foot_R=z_base + 1.6,
                z_peak_fn=lambda s, zp=zp_i: zp - 1.6 * (s ** 1.4),
                ridge_u=0.38 if angular else 0.44,
            ),
            n_s=36, n_u=18, z_base=z_base - 0.5, min_tip_w_mm=1.1, name=f"wing_f{i}",
        )
        parts.append(blade)

    # Sculpted leading-edge covert collar tying all feather roots cleanly
    cov_L = [(x_root - 2.0, y_root + 0.36 * rise_y), (x_root + 0.34 * span_x, y_root + 0.62 * rise_y), (x_root + 0.66 * span_x, y_root + 0.82 * rise_y)]
    cov_R = [(x_root - 2.0, y_root - 0.24 * rise_y), (x_root + 0.24 * span_x, y_root + 0.10 * rise_y), (x_root + 0.52 * span_x, y_root + 0.48 * rise_y)]
    parts.append(
        build_sculpted_ribbon_mm(
            cov_L, cov_R,
            prof_baroque_keel(z_foot=z_base + 2.0, z_peak_fn=z_peak + 0.9, sharpness=0.58),
            n_s=34, n_u=18, z_base=z_base - 0.5, name="wing_covert",
        )
    )
    return clip_flat_back(union_all(parts), z_min=z_base)


def _sculpt_royal_crown(
    w_mm: float = 32.0,
    h_mm: float = 20.0,
    z_base: float = 0.0,
    z_peak: float = 8.4,
    cy: float = 0.0,
) -> mf.Manifold:
    """Multi-arch Tudor/Royal Navy heraldic crown with beaded circlet, 3 arched ribs & orb-cross finial."""
    hw = 0.5 * float(w_mm)
    H = float(h_mm)
    parts: list[mf.Manifold] = []

    # Curved beaded circlet band
    xs = np.linspace(-hw, hw, 9)
    ys = cy + 0.08 * H * np.cos(0.5 * math.pi * xs / hw)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 0.14 * H]),
        np.column_stack([xs, ys + 0.14 * H]),
        prof_concave_fluted_band(z_foot=z_base + 1.8, z_rim_in=z_peak - 0.6, z_rim_out=z_peak - 0.4, z_floor=z_peak - 1.8),
        n_s=36, n_u=18, z_base=z_base - 0.4, name="crown_band",
    )
    parts.append(band)

    # Outer domed arched crown ribs curving inward to central orb
    arch_r_mid = np.array([
        [0.86 * hw, cy + 0.10 * H],
        [1.04 * hw, cy + 0.48 * H],
        [0.64 * hw, cy + 0.84 * H],
        [0.0, cy + 0.78 * H],
    ])
    a_L, a_R = [], []
    for i in range(len(arch_r_mid)):
        p0 = arch_r_mid[max(0, i - 1)]
        p1 = arch_r_mid[min(len(arch_r_mid) - 1, i + 1)]
        d = p1 - p0
        ln = max(float(np.hypot(d[0], d[1])), 1e-6)
        nx, ny = -d[1] / ln, d[0] / ln
        w_a = (0.14 - 0.03 * i / 3.0) * H
        a_L.append([arch_r_mid[i, 0] - w_a * nx, arch_r_mid[i, 1] - w_a * ny])
        a_R.append([arch_r_mid[i, 0] + w_a * nx, arch_r_mid[i, 1] + w_a * ny])
    arch_r = build_sculpted_ribbon_mm(
        a_L, a_R, prof_baroque_keel(z_foot=z_base + 1.8, z_peak_fn=z_peak, sharpness=0.60),
        n_s=36, n_u=18, z_base=z_base - 0.4, name="crown_arch",
    )
    # Inner velvet-dome backing plate so crown arches stay monolithic & dramatic
    dome_pts = np.array([
        [-0.84 * hw, cy], [0.84 * hw, cy], [0.92 * hw, cy + 0.45 * H],
        [0.54 * hw, cy + 0.74 * H], [0.0, cy + 0.78 * H],
        [-0.54 * hw, cy + 0.74 * H], [-0.92 * hw, cy + 0.45 * H],
    ], dtype=np.float64)
    velvet = _beveled_poly(dome_pts, z_thick=max(3.6, z_peak - 2.2 - z_base), bevel=1.2, z_base=z_base, bot_bevel=0.0, name="crown_dome")
    # Center vertical rib + orb & cross finial
    c_rib = _beveled_bar_2d((0.0, cy), (0.0, cy + 0.86 * H), width=0.18 * H, z_thick=z_peak - z_base, bevel=0.75, z_base=z_base)
    orb = make_domed_bead_mm(0.0, cy + 0.86 * H, 0.14 * H, 0.14 * H, z_base=z_base, z_foot=z_peak - 1.4, z_peak=z_peak + 1.2, n_ang=22, n_rad=8)
    cross_top = make_orthogonal_4pt_star_mm(0.0, cy + 1.06 * H, 0.16 * H, 0.18 * H, 0.14 * H, 0.055 * H, 0.055 * H, z_base=z_base, z_skirt=z_base + 1.8, z_valley=z_peak - 1.2, z_apex=z_peak + 0.8)
    # 5 circlet pearls
    pearls = [
        make_domed_bead_mm(px, cy + 0.08 * H * math.cos(0.5 * math.pi * px / hw), 0.08 * H, 0.08 * H, z_base=z_base, z_foot=z_peak - 1.0, z_peak=z_peak + 0.9, n_ang=18, n_rad=6)
        for px in np.linspace(-0.72 * hw, 0.72 * hw, 5)
    ]
    parts.extend([mirror_x_union(arch_r), velvet, c_rib, orb, cross_top] + pearls)
    return clip_flat_back(union_all(parts), z_min=z_base)


def _sculpt_domed_naval_button(
    dia_mm: float = 24.0,
    z_thick: float = 6.4,
    motif: str = "anchor",
    n_rope_beads: int = 20,
) -> mf.Manifold:
    """Revolved brass naval uniform coat button with beaded rope rim, bespoke embossed motif & flush Z=0 stitch tunnel."""
    R = 0.5 * float(dia_mm)
    Z = float(z_thick)
    z_field = Z - 1.7
    # Turned multi-stepped brass button dish
    prof = np.array([
        [0.0, 0.0], [R - 0.4, 0.0], [R, 0.5], [R, Z - 2.0],
        [R - 1.1, Z - 0.5], [0.80 * R, Z - 0.4], [0.74 * R, z_field], [0.0, z_field],
    ], dtype=np.float64)
    dish = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=56)

    parts: list[mf.Manifold] = [dish]
    # Twisted rope-border beads around rim
    for k in range(n_rope_beads):
        a = k * (2.0 * math.pi / n_rope_beads)
        parts.append(
            make_domed_bead_mm(
                0.88 * R * math.cos(a), 0.88 * R * math.sin(a),
                1.05 * (dia_mm / 24.0), 1.05 * (dia_mm / 24.0),
                z_base=z_field - 0.4, z_foot=Z - 0.9, z_peak=Z + 0.35, n_ang=14, n_rad=5,
            )
        )

    if motif == "anchor":
        parts.append(_sculpt_naval_anchor(height_mm=1.28 * R, z_base=z_field - 0.4, z_peak=Z + 0.6, with_rope=False))
    elif motif == "sakura_anchor":
        parts.append(_sculpt_naval_anchor(height_mm=1.20 * R, z_base=z_field - 0.4, z_peak=Z + 0.35, with_rope=False))
        parts.append(_sculpt_sakura_blossom(dia_mm=0.84 * R, z_base=z_field - 0.3, z_peak=Z + 0.75))
    elif motif == "iron_cross":
        parts.append(_sculpt_pattee_iron_cross(size_mm=1.32 * R, z_base=z_field - 0.4, z_rim=Z + 0.65, z_field=Z - 0.35))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.18 * R, 0.18 * R, z_base=z_field, z_foot=Z - 0.2, z_peak=Z + 0.9, n_ang=18, n_rad=6))
    elif motif == "royal_crown":
        parts.append(_sculpt_royal_crown(w_mm=1.18 * R, h_mm=0.86 * R, z_base=z_field - 0.4, z_peak=Z + 0.65, cy=-0.32 * R))
    elif motif == "sailor_star":
        parts.append(make_radial_star_mm(0.0, 0.0, 5, 0.64 * R, 0.64 * R, 0.27 * R, z_base=z_field - 0.4, z_skirt=z_field + 0.4, z_valley=Z - 0.2, z_apex=Z + 0.85, phase_deg=90.0))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.17 * R, 0.17 * R, z_base=z_field, z_foot=Z, z_peak=Z + 1.0, n_ang=18, n_rad=6))
    elif motif == "gothic_rose":
        # 8-lobe Tudor gothic rose for Formidable dress studs
        for k in range(8):
            a = k * (math.pi / 4.0)
            parts.append(make_domed_bead_mm(0.42 * R * math.cos(a), 0.42 * R * math.sin(a), 0.24 * R, 0.20 * R, z_base=z_field - 0.3, z_foot=Z - 0.4, z_peak=Z + 0.55, n_ang=16, n_rad=6))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.26 * R, 0.26 * R, z_base=z_field - 0.2, z_foot=Z - 0.1, z_peak=Z + 0.95, n_ang=22, n_rad=7))

    btn = clip_flat_back(union_all(parts), z_min=0.0)
    btn = apply_recessed_stitch_tunnel(
        btn, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x"
    )
    return _ground(btn)


def _sculpt_ribbon_bow_loops(
    span_w: float = 68.0,
    h_loop: float = 34.0,
    z_base: float = 0.0,
    z_peak: float = 8.4,
    with_tails: bool = True,
) -> mf.Manifold:
    """Puffed C^2 double-pleated cosplay ribbon bow loops + optional swallowtail tails."""
    hw = 0.5 * float(span_w)
    hl = 0.5 * float(h_loop)
    parts: list[mf.Manifold] = []

    # Upper & lower puffed loop lobes on +X side (mirrored cleanly L/R)
    s_l = np.array([0.0, 0.22, 0.52, 0.80, 1.0])
    cx_u = np.array([0.06, 0.42, 0.78, 0.98, 0.92]) * hw
    cy_u = np.array([0.04, 0.46, 0.76, 0.44, -0.05]) * hl
    hw_u = np.array([0.16, 0.34, 0.44, 0.38, 0.22]) * hl

    L_u, R_u = [], []
    for k in range(5):
        dx = cx_u[min(4, k + 1)] - cx_u[max(0, k - 1)]
        dy = cy_u[min(4, k + 1)] - cy_u[max(0, k - 1)]
        ln = max(math.hypot(dx, dy), 1e-6)
        nx, ny = -dy / ln, dx / ln
        L_u.append([cx_u[k] - hw_u[k] * nx, cy_u[k] - hw_u[k] * ny])
        R_u.append([cx_u[k] + hw_u[k] * nx, cy_u[k] + hw_u[k] * ny])

    # Symmetric solid puffed bow wing on +X spanning Y in [-hl, +hl] with crisp central horizontal pleat!
    bx = np.array([0.0, 0.25, 0.55, 0.85, 1.00]) * hw
    by_top = np.array([0.28, 0.62, 0.94, 1.00, 0.64]) * hl
    by_bot = -by_top
    L_bow = np.column_stack([bx, by_bot])
    R_bow = np.column_stack([bx, by_top])

    def _bow_pleat_prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        # Three smooth ribbon folds (upper puff, deep pinched middle crease, lower puff!)
        puff_env = 0.55 + 0.45 * math.sin(min(s * 1.05, 1.0) * math.pi * 0.90)
        d = np.abs(2.0 * u - 1.0)  # 0 middle crease, 1 outer edge
        outer_arch = np.power(np.maximum(0.0, 1.0 - np.power(d, 2.2)), 0.52)
        crease = -0.34 * np.exp(-np.power(d / 0.18, 2.0)) * (0.35 + 0.65 * s)
        edge_bead = 0.16 * np.exp(-np.power((d - 0.82) / 0.11, 2.0))
        h = np.clip((0.86 * outer_arch + crease + edge_bead) * puff_env, 0.10, 1.05)
        return z_base + 1.8 + (z_peak - (z_base + 1.8)) * h

    wing_r = build_sculpted_ribbon_mm(
        L_bow, R_bow, _bow_pleat_prof, n_s=48, n_u=28, z_base=z_base - 0.5, min_tip_w_mm=2.0, name="bow_wing_r"
    )
    parts.append(mirror_x_union(wing_r))

    if with_tails:
        # Draped swallowtail ribbon streamers descending symmetrically at ±28 deg
        t_L = [(2.0, -0.10 * hl), (0.32 * hw, -0.70 * hl), (0.52 * hw, -1.55 * hl), (0.66 * hw, -2.15 * hl)]
        t_R = [(10.0, -0.05 * hl), (0.56 * hw, -0.58 * hl), (0.82 * hw, -1.35 * hl), (0.98 * hw, -1.92 * hl)]
        tail_r = build_sculpted_ribbon_mm(
            t_L, t_R,
            prof_concave_fluted_band(z_foot=z_base + 1.6, z_rim_in=z_peak - 1.4, z_rim_out=z_peak - 1.2, z_floor=z_peak - 2.6),
            n_s=36, n_u=20, z_base=z_base - 0.5, name="bow_tail_r",
        )
        # Swallowtail V-notch cut at bottom tip
        notch_r = mf.Manifold.cylinder(z_peak + 4.0, 0.14 * hw, 0.14 * hw, circular_segments=16).translate([0.84 * hw, -2.10 * hl, z_base - 1.0])
        parts.append(mirror_x_union(tail_r - notch_r))

    return clip_flat_back(union_all(parts), z_min=z_base)


# ===========================================================================
# 2. C001 — HMS Formidable (Royal Navy — Default Gothic Carrier Dress)
# ===========================================================================
def build_c001_h01_gothic_rose_cross_hairclip() -> mf.Manifold:
    """C001 H01: Sculpted Gothic Rose-Cross Twin Hairclip (Royal Navy Victorian bow-scroll + Tudor rose cross)."""
    parts: list[mf.Manifold] = []
    # Sweeping gothic-lace twin scroll bow wings flanking the cross
    parts.append(_sculpt_ribbon_bow_loops(span_w=76.0, h_loop=36.0, z_base=0.0, z_peak=6.8, with_tails=False))
    # Fluted gothic C^2 filigree arch frame enveloping the bow loops
    xs = np.linspace(12.0, 39.0, 8)
    ys_u = 16.5 * np.sin((xs - 10.0) / 31.0 * math.pi) + 4.0
    scroll_r = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys_u - 2.2]),
        np.column_stack([xs, ys_u + 2.2]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=7.8, sharpness=0.58),
        n_s=36, n_u=18, z_base=-0.5, name="form_scroll_r",
    )
    parts.append(mirror_x_union(scroll_r + scroll_r.mirror([0.0, 1.0, 0.0])))
    # Central flared Royal Gothic Cross
    parts.append(_sculpt_pattee_iron_cross(size_mm=48.0, z_base=0.0, z_rim=8.2, z_field=5.8, arm_flare=0.85))
    # Sculpted 5-petal layered Victorian Tudor rosebud centered on cross!
    for k in range(5):
        a = math.radians(k * 72.0 + 18.0)
        parts.append(make_domed_bead_mm(7.2 * math.cos(a), 7.2 * math.sin(a), 5.6, 4.6, z_base=3.0, z_foot=6.8, z_peak=9.2, n_ang=22, n_rad=7))
        a2 = math.radians(k * 72.0 + 54.0)
        parts.append(make_domed_bead_mm(3.8 * math.cos(a2), 3.8 * math.sin(a2), 3.4, 3.0, z_base=4.0, z_foot=7.8, z_peak=10.2, n_ang=18, n_rad=6))
    parts.append(make_domed_bead_mm(0.0, 0.0, 3.0, 3.0, z_base=4.0, z_foot=8.4, z_peak=10.8, n_ang=22, n_rad=8))
    # Flanking pearl studs at ribbon tips
    for px, py in [(28.0, 8.5), (28.0, -8.5), (34.5, 0.0)]:
        parts.append(mirror_x_union(make_domed_bead_mm(px, py, 2.4, 2.4, z_base=1.0, z_foot=5.8, z_peak=8.2, n_ang=18, n_rad=6)))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = _apply_hair_clip_slot(solid, cx=0.0, cy=0.0, wide=True)
    solid = apply_magnet_pocket(solid, cx=-22.0, cy=0.0, dia=6.2, depth=2.0)
    solid = apply_magnet_pocket(solid, cx=22.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground(solid)


def build_c001_h02_victorian_laced_chest_brooch() -> mf.Manifold:
    """C001 H02: Victorian Royal Navy Laced-Frame Gothic Oval Chest Brooch with Coronet & Faceted Jewel."""
    parts: list[mf.Manifold] = []
    # Scalloped Victorian gothic pointed-oval lace bezel (64 stations -> velvety smooth!)
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    scallop = 1.0 + 0.055 * np.cos(16.0 * ang)
    rx_o, ry_o = 33.5, 39.0
    o_pts = np.column_stack([rx_o * scallop * np.cos(ang), ry_o * scallop * np.sin(ang) * (1.0 + 0.06 * np.abs(np.sin(ang)))])
    i_pts = np.column_stack([0.66 * rx_o * np.cos(ang), 0.68 * ry_o * np.sin(ang)])
    # Recessed dark enamel backing plate inside the oval bezel
    back_o = np.column_stack([0.84 * rx_o * np.cos(ang), 0.85 * ry_o * np.sin(ang)])
    parts.append(_beveled_poly(back_o, z_thick=5.4, bevel=1.0, z_base=0.0, bot_bevel=0.0, name="form_brooch_back"))
    # Fluted scalloped lace outer ribbon frame
    parts.append(
        build_closed_ring_ribbon_mm(
            i_pts, o_pts,
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=8.2, z_rim_out=8.6, z_floor=6.4),
            n_u=24, z_base=-0.5, name="form_brooch_rim",
        )
    )
    # 16 Victorian lace picot pearls marching around outer scalloped edge
    for k in range(16):
        a = k * (2.0 * math.pi / 16.0)
        px = (rx_o + 1.8) * math.cos(a)
        py = (ry_o + 1.8) * math.sin(a) * (1.0 + 0.06 * abs(math.sin(a)))
        parts.append(make_domed_bead_mm(px, py, 2.5, 2.5, z_base=0.0, z_foot=4.2, z_peak=7.6, n_ang=20, n_rad=7))
    # Deep paint V-groove diamond jewel bezel + proud crimson-cut faceted stone!
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 17.5, 22.0, 12.8, 16.2, 8.6, 11.2, z_base=0.0, z_skirt=4.0, z_ridge=8.8, z_groove=5.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 8.2, 10.8, z_base=3.8, z_girdle=7.4, z_apex=11.4))
    # 4 Gothic claw prongs gripping the jewel corners
    for cx, cy in [(0.0, 11.2), (0.0, -11.2), (8.6, 0.0), (-8.6, 0.0)]:
        parts.append(make_domed_bead_mm(cx, cy, 2.2, 2.2, z_base=4.0, z_foot=7.8, z_peak=9.8, n_ang=18, n_rad=6))
    # Royal Naval Coronet crowning the top (+Y) + filigree teardrop charm eyelet at bottom (-Y)
    parts.append(_sculpt_royal_crown(w_mm=28.0, h_mm=16.5, z_base=0.0, z_peak=8.4, cy=36.0))
    parts.append(make_jump_ring_eyelet(0.0, -45.0, outer_r=6.2, hole_r=3.0, z_base=0.0, z_top=6.2, bevel=0.9, n_seg=36))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=2.0, length=32.5, width=5.6, depth=1.85)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-12.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c001_h03_iron_anchor_chain_waist_buckle() -> mf.Manifold:
    """C001 H03: Curved Heavy Royal Iron-Anchor Chain Waist Buckle (waist contour R=165mm, 2 belt bridges)."""
    parts: list[mf.Manifold] = []
    # Arched Victorian rectangular-oval buckle perimeter (solid side bars at x=±37 for 25mm belt bridges!)
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    # Superellipse squircle-arch frame
    ca, sa = np.cos(ang), np.sin(ang)
    sx = np.sign(ca) * (np.abs(ca) ** 0.72)
    sy = np.sign(sa) * (np.abs(sa) ** 0.78)
    o_pts = np.column_stack([46.5 * sx, 31.0 * sy])
    i_pts = np.column_stack([34.0 * sx, 20.5 * sy])
    parts.append(
        build_closed_ring_ribbon_mm(
            i_pts, o_pts,
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.8, z_floor=6.4),
            n_u=24, z_base=-0.5, name="form_buckle_frame",
        )
    )
    # Solid reinforced side bridge bars at x=±37 spanning y in [-22, +22]
    bar_r = _chamfered_box(13.0, 44.0, 6.8, bevel=1.1, cx=38.0, cy=0.0, z0=0.0)
    parts.append(mirror_x_union(bar_r))
    # Molded iron anchor-chain links embossed along left & right buckle flanks!
    for sy_l in (-14.0, 0.0, 14.0):
        lk = make_beveled_diamond_bezel_mm(41.0, sy_l, 5.2, 6.8, 3.6, 5.0, 1.8, 2.8, z_base=3.0, z_skirt=6.0, z_ridge=9.2, z_groove=6.6)
        parts.append(mirror_x_union(lk))
    # Central recessed buckle bridge plate tying central anchor solidly into the outer frame
    parts.append(_chamfered_box(76.0, 14.0, 5.2, bevel=0.9, cx=0.0, cy=0.0, z0=0.0))
    parts.append(_chamfered_box(16.0, 56.0, 5.2, bevel=0.9, cx=0.0, cy=0.0, z0=0.0))
    # Bold central fouled Royal Admiralty Anchor
    parts.append(_sculpt_naval_anchor(height_mm=54.0, z_base=0.0, z_peak=9.8, with_rope=True))
    # 4 corner gothic fleur rivets
    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            parts.append(make_domed_bead_mm(sx_c * 36.5, sy_c * 23.0, 3.2, 3.2, z_base=2.0, z_foot=7.0, z_peak=9.6, n_ang=20, n_rad=7))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-38.0, 0.0, 26.0, 3.5, 10.0, "x"),
        (38.0, 0.0, 26.0, 3.5, 10.0, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=165.0, r_vert=None, bridges=bridges, max_edge_mm=2.2)


def build_c001_p01_gothic_dress_rose_stud() -> mf.Manifold:
    return _sculpt_domed_naval_button(dia_mm=22.0, z_thick=5.8, motif="gothic_rose", n_rope_beads=16)


def build_c001_p02_lace_ribbon_finial() -> mf.Manifold:
    """C001 P02: Victorian Lace Ribbon Aglet Drop Finial with collar ring, faceted teardrop & stitch tunnel."""
    parts: list[mf.Manifold] = []
    # Fluted gothic teardrop blade body
    s_c = np.array([0.0, 0.25, 0.55, 0.82, 1.0])
    hw = np.array([4.8, 7.6, 8.6, 5.8, 1.4])
    ys = np.array([15.0, 8.0, -1.0, -11.0, -18.0])
    parts.append(
        build_sculpted_ribbon_mm(
            np.column_stack([-hw, ys]), np.column_stack([hw, ys]),
            prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.58),
            n_s=32, n_u=18, z_base=-0.4, name="form_finial_body",
        )
    )
    # Stepped collar ring + top ribbon eyelet + central faceted gem
    parts.append(_chamfered_box(12.5, 4.6, 6.2, bevel=0.8, cx=0.0, cy=14.0, z0=0.0))
    parts.append(make_jump_ring_eyelet(0.0, 19.2, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=28))
    parts.append(make_faceted_diamond_gem_mm(0.0, -1.5, 4.2, 6.4, z_base=2.5, z_girdle=5.2, z_apex=7.4))
    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=-1.5, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground(solid)


def build_c001_p03_royal_cuff_filigree_clasp() -> mf.Manifold:
    """C001 P03: Beveled Victorian Oval Cuff Clasp with mini cross-rose relief & flush Ø6.2mm magnet bay."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    o_pts = np.column_stack([15.5 * np.cos(ang), 12.2 * np.sin(ang)])
    i_pts = np.column_stack([11.2 * np.cos(ang), 8.6 * np.sin(ang)])
    parts = [
        _beveled_poly(o_pts, z_thick=5.4, bevel=1.0, z_base=0.0, bot_bevel=0.25, name="cuff_base"),
        build_closed_ring_ribbon_mm(i_pts, o_pts, prof_baroque_keel(z_foot=2.0, z_peak_fn=6.4, sharpness=0.45), n_u=16, z_base=0.0, name="cuff_rim"),
        _sculpt_pattee_iron_cross(size_mm=16.0, z_base=2.2, z_rim=6.8, z_field=5.4, arm_flare=0.75),
        make_domed_bead_mm(0.0, 0.0, 2.6, 2.6, z_base=3.0, z_foot=6.2, z_peak=7.8, n_ang=20, n_rad=6),
    ]
    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground(solid)


# ===========================================================================
# 3. C002 — USS Enterprise CV-6 (Eagle Union — Default Naval Admiral Coat)
# ===========================================================================
def build_c002_h01_eagle_cap_winged_anchor_crest() -> mf.Manifold:
    """C002 H01: Curved Eagle Union Naval Officer Peaked-Cap Winged-Anchor Crest (R=84/145mm, 2 cap bridges)."""
    parts: list[mf.Manifold] = []
    # Sweeping 5-feather Eagle wings (graceful arched USN plumage)
    wing_r = _sculpt_swept_feather_wing_right(span_x=42.0, rise_y=21.0, n_feathers=5, angular=False, z_base=0.0, z_peak=7.6, x_root=7.5, y_root=-1.5)
    parts.append(mirror_x_union(wing_r))
    # Solid curved backing gusset connecting wings & shield for clean underside cap bridges
    parts.append(_chamfered_box(58.0, 16.0, 5.2, bevel=0.9, cx=0.0, cy=-1.5, z0=0.0))
    # Crossed twin Admiralty anchors tilted ±26 deg behind Union shield
    anc = _sculpt_naval_anchor(height_mm=44.0, z_base=0.0, z_peak=7.8, with_rope=False)
    parts.append(anc.rotate([0.0, 0.0, 26.0]))
    parts.append(anc.rotate([0.0, 0.0, -26.0]))
    # Central Eagle Union striped heraldic shield
    sh_pts = np.array([
        [-11.5, 13.5], [11.5, 13.5], [12.8, 7.5], [11.0, -4.5],
        [5.5, -13.0], [0.0, -17.5], [-5.5, -13.0], [-11.0, -4.5], [-12.8, 7.5],
    ], dtype=np.float64)
    parts.append(_beveled_poly(sh_pts, z_thick=8.6, bevel=1.3, z_base=0.0, bot_bevel=0.0, name="ent_shield"))
    # Embossed vertical Union stripes + chief bar on shield
    parts.append(_chamfered_box(20.0, 4.4, 2.2, bevel=0.4, cx=0.0, cy=7.2, z0=7.6))
    for sx in (-6.0, 0.0, 6.0):
        parts.append(_chamfered_box(2.6, 14.5, 1.8, bevel=0.35, cx=sx, cy=-3.8, z0=7.6))
    # Towering 5-point faceted Admiral Star crowning top of crest!
    parts.append(make_radial_star_mm(0.0, 22.5, 5, 11.5, 11.5, 4.8, z_base=0.0, z_skirt=2.2, z_valley=6.4, z_apex=9.8, phase_deg=90.0))
    parts.append(_beveled_bar_2d((0.0, 11.0), (0.0, 21.0), width=6.2, z_thick=6.2, bevel=0.8))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-22.0, -1.5, 10.4, 2.6, 9.0, "y"),
        (22.0, -1.5, 10.4, 2.6, 9.0, "y"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=84.0, r_vert=145.0, bridges=bridges, max_edge_mm=2.0)


def build_c002_h02_gilded_naval_bullion_epaulet() -> mf.Manifold:
    """C002 H02: Curved Gilded Eagle Union Admiral Shoulder Epaulet with Bullion Fringe Scallop (R=96/160mm)."""
    parts: list[mf.Manifold] = []
    # Main Admiral shoulder board polygon: tapered inboard tip (-X) to broad fringed outboard edge (+X)
    board_pts = _subdivide_polygon(np.array([
        [-58.0, 0.0], [-45.0, 19.5], [44.0, 22.0], [52.0, 18.0],
        [52.0, -18.0], [44.0, -22.0], [-45.0, -19.5],
    ], dtype=np.float64), max_edge=4.0)
    parts.append(_beveled_poly(board_pts, z_thick=5.8, bevel=1.2, z_base=0.0, bot_bevel=0.0, name="ent_ep_board"))

    # Raised concave-fluted bullion braid frame around perimeter (inset/outset slightly to avoid coplanar grazing)
    i_board = _offset_polygon_inward(board_pts, 6.4)
    o_board = _offset_polygon_inward(board_pts, -0.35)
    parts.append(
        build_closed_ring_ribbon_mm(
            i_board, o_board,
            prof_concave_fluted_band(z_foot=2.4, z_rim_in=7.8, z_rim_out=8.2, z_floor=6.4),
            n_u=18, z_base=-0.4, name="ent_ep_braid",
        )
    )
    # 3 proud diagonal bullion admiral rank stripes + 5-point admiral star + miniature fouled anchor
    for x_bar in (16.0, 25.0, 34.0):
        parts.append(_chamfered_box(4.8, 32.0, 3.2, bevel=0.55, cx=x_bar, cy=0.0, z0=4.2))
    parts.append(make_radial_star_mm(-4.0, 0.0, 5, 13.5, 13.5, 5.6, z_base=2.2, z_skirt=6.6, z_valley=8.0, z_apex=10.6, phase_deg=90.0))
    # Inboard brass coat-button anchor boss at x=-38
    parts.append(make_domed_bead_mm(-38.0, 0.0, 7.6, 7.6, z_base=2.0, z_foot=6.2, z_peak=9.4, n_ang=28, n_rad=9))
    # Sculpted curved bullion-tassel fringe crescent wrapping the outboard shoulder edge (+X)!
    for k in range(11):
        fy = -19.0 + k * 3.8
        fx = 51.0 + 4.5 * math.cos(math.pi * fy / 42.0)
        parts.append(make_domed_bead_mm(fx, fy, 7.8, 2.3, z_base=0.0, z_foot=4.8, z_peak=8.4, n_ang=18, n_rad=6))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-24.0, 0.0, 20.0, 3.2, 10.0, "x"),
        (24.0, 0.0, 20.0, 3.2, 10.0, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=96.0, r_vert=160.0, bridges=bridges, max_edge_mm=2.2)


def build_c002_h03_eagle_star_belt_buckle() -> mf.Manifold:
    """C002 H03: Curved Faceted Eagle-Star Heavy Officer Belt Buckle with Laurel Wreath (R=165mm, 2 belt bridges)."""
    parts: list[mf.Manifold] = []
    # Chamfered octagonal brass admiral belt plate
    hw, hh, c = 44.0, 28.5, 9.0
    oct_pts = _subdivide_polygon(np.array([
        [-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c],
        [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c],
    ], dtype=np.float64), max_edge=4.0)
    plate = _beveled_poly(oct_pts, z_thick=7.6, bevel=1.6, z_base=0.0, bot_bevel=0.0, name="ent_bkl_plate")
    inner_bay = _offset_polygon_inward(oct_pts, 6.2)
    bay_cut = _beveled_poly(inner_bay, z_thick=2.6, bevel=0.7, z_base=5.8, bot_bevel=0.0, name="ent_bkl_bay")
    parts.append(plate - bay_cut)
    # Recessed beaded inner frame border
    for sx in (-36.0, 36.0):
        for sy in (-19.5, 0.0, 19.5):
            parts.append(make_domed_bead_mm(sx, sy, 2.3, 2.3, z_base=4.5, z_foot=7.2, z_peak=8.8, n_ang=18, n_rad=6))
    # Sculpted curved Greek-naval bay-laurel half-wreaths framing center star!
    leaf_u = build_laurel_leaf_blade(length_mm=14.5, width_mm=6.2, z_peak=3.8)
    wr_r: list[mf.Manifold] = []
    for k in range(5):
        deg = -62.0 + k * 31.0
        rad = math.radians(deg)
        lx, ly = 19.5 * math.cos(rad), 17.5 * math.sin(rad)
        wr_r.append(leaf_u.rotate([0.0, 0.0, deg - 18.0]).translate([lx, ly, 4.8]))
    parts.append(mirror_x_union(union_all(wr_r)))
    # Proud central faceted 5-point Eagle Union Star + circular beaded hub
    parts.append(make_radial_star_mm(0.0, 0.0, 5, 16.5, 16.5, 6.8, z_base=4.6, z_skirt=6.2, z_valley=8.0, z_apex=10.8, phase_deg=90.0))
    parts.append(make_domed_bead_mm(0.0, 0.0, 4.0, 4.0, z_base=5.5, z_foot=8.6, z_peak=10.8, n_ang=24, n_rad=8))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-28.0, 0.0, 33.0, 3.6, 10.0, "x"),
        (28.0, 0.0, 33.0, 3.6, 10.0, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=165.0, r_vert=None, bridges=bridges, max_edge_mm=2.2)


def build_c002_p01_anchor_coat_button() -> mf.Manifold:
    return _sculpt_domed_naval_button(dia_mm=24.0, z_thick=6.4, motif="anchor", n_rope_beads=20)


def build_c002_p02_collar_rank_star() -> mf.Manifold:
    """C002 P02: Eagle Union 5-Point Faceted Collar Rank Star on beveled octagonal backing with Ø6.2mm magnet."""
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    o_pts = np.column_stack([13.2 * np.cos(ang8), 13.2 * np.sin(ang8)])
    parts = [
        _beveled_poly(o_pts, z_thick=4.6, bevel=0.95, z_base=0.0, bot_bevel=0.25, name="ent_cstar_base"),
        make_radial_star_mm(0.0, 0.0, 5, 12.2, 12.2, 5.0, z_base=0.0, z_skirt=3.2, z_valley=5.0, z_apex=7.4, phase_deg=90.0),
    ]
    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground(solid)


def build_c002_p03_admiral_cuff_rank_bar() -> mf.Manifold:
    """C002 P03: Double-Braided Naval Sleeve Bullion Rank Bar with central star boss & twin stitch tunnels."""
    parts = [
        _chamfered_box(58.0, 15.5, 4.8, bevel=0.95, cx=0.0, cy=0.0, z0=0.0),
        _chamfered_box(54.0, 3.8, 1.8, bevel=0.45, cx=0.0, cy=3.6, z0=4.2),
        _chamfered_box(54.0, 3.8, 1.8, bevel=0.45, cx=0.0, cy=-3.6, z0=4.2),
        make_radial_star_mm(0.0, 0.0, 5, 6.2, 6.2, 2.6, z_base=3.0, z_skirt=4.8, z_valley=5.8, z_apex=7.4, phase_deg=90.0),
    ]
    for sx in (-20.0, -12.0, 12.0, 20.0):
        parts.append(make_domed_bead_mm(sx, 0.0, 1.8, 1.8, z_base=3.0, z_foot=4.6, z_peak=6.0, n_ang=16, n_rad=5))
    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=-16.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    solid = apply_recessed_stitch_tunnel(solid, cx=16.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground(solid)


# ===========================================================================
# 4. C003 — HMS Belfast (Royal Navy — Default Head Maid Uniform)
# ===========================================================================
def build_c003_h01_chained_collar_choker() -> mf.Manifold:
    """C003 H01: Curved Royal Navy Head-Maid Chained Collar Choker (neck arc R=66mm, twin tie bridges)."""
    parts: list[mf.Manifold] = []
    # Main sweeping scalloped silver collar band spanning X in [-62, +62]
    xs = np.linspace(-62.0, 62.0, 17)
    ys = 4.0 * np.cos(0.5 * math.pi * xs / 62.0)
    hw = 8.2 - 1.6 * np.abs(xs / 62.0)
    parts.append(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw]),
            np.column_stack([xs, ys + hw]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.6),
            n_s=84, n_u=22, z_base=-0.5, name="bel_choker_band",
        )
    )
    # Beaded pearl trim along upper & lower choker rails
    for bx in np.linspace(-52.0, 52.0, 15):
        by = 4.0 * math.cos(0.5 * math.pi * bx / 62.0)
        parts.append(make_domed_bead_mm(bx, by + 6.8, 1.9, 1.9, z_base=2.0, z_foot=5.2, z_peak=6.8, n_ang=16, n_rad=6))
        parts.append(make_domed_bead_mm(bx, by - 6.8, 1.9, 1.9, z_base=2.0, z_foot=5.2, z_peak=6.8, n_ang=16, n_rad=6))
    # Central Royal padlock-shield centerpiece with Crown + Faceted Diamond Lock Keyhole!
    parts.append(make_beveled_diamond_bezel_mm(0.0, 2.0, 14.5, 16.5, 10.5, 12.2, 6.2, 7.6, z_base=0.0, z_skirt=3.0, z_ridge=8.2, z_groove=5.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 2.0, 6.0, 7.4, z_base=3.6, z_girdle=6.8, z_apex=10.0))
    # Draped sculpted royal chain swags curving down below the choker band (+X mirrored L/R)
    sw_x = np.array([6.0, 18.0, 32.0, 44.0])
    sw_y = np.array([-8.0, -16.5, -14.0, -4.0])
    sw_r = build_sculpted_ribbon_mm(
        np.column_stack([sw_x, sw_y - 2.3]),
        np.column_stack([sw_x, sw_y + 2.3]),
        prof_baroque_keel(
            z_foot=1.8,
            z_peak_fn=lambda s: 6.2 + 0.9 * abs(math.sin(s * 7.0 * math.pi)),
            sharpness=0.40,
        ),
        n_s=44, n_u=16, z_base=-0.5, name="bel_chain_swag",
    )
    # Padlock ring boss at chain anchor x=±44
    anchor_r = make_jump_ring_eyelet(44.0, -3.5, outer_r=5.8, hole_r=2.6, z_base=0.0, z_top=6.6, bevel=0.9, n_seg=32)
    parts.append(mirror_x_union(sw_r + anchor_r))
    # Bottom pendant loop beneath central medallion
    parts.append(make_jump_ring_eyelet(0.0, -16.8, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=6.2, bevel=0.8, n_seg=32))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-48.0, 1.5, 10.4, 2.6, 8.8, "x"),
        (48.0, 1.5, 10.4, 2.6, 8.8, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=66.0, r_vert=None, bridges=bridges, max_edge_mm=1.8)


def build_c003_h02_baroque_crown_rose_cravat_brooch() -> mf.Manifold:
    """C003 H02: Baroque Royal Crown & Sapphire Cartouche Maid Cravat Brooch (flat Z=0, brooch + magnet)."""
    parts: list[mf.Manifold] = []
    # Ornate baroque cartouche S-scroll wings flanking central oval bezel (mirrored L/R)
    sc_mid = np.array([[10.0, 22.0], [26.0, 16.0], [31.0, 0.0], [24.0, -16.0], [9.0, -25.0]])
    sL, sR = [], []
    for i in range(len(sc_mid)):
        p0, p1 = sc_mid[max(0, i - 1)], sc_mid[min(4, i + 1)]
        d = p1 - p0
        ln = max(float(np.hypot(d[0], d[1])), 1e-6)
        nx, ny = -d[1] / ln, d[0] / ln
        w = 4.6 if i == 2 else 3.6
        sL.append([sc_mid[i, 0] - w * nx, sc_mid[i, 1] - w * ny])
        sR.append([sc_mid[i, 0] + w * nx, sc_mid[i, 1] + w * ny])
    scroll_r = build_sculpted_ribbon_mm(
        sL, sR, prof_concave_fluted_band(z_foot=1.8, z_rim_in=7.8, z_rim_out=8.2, z_floor=6.0),
        n_s=52, n_u=22, z_base=-0.5, name="bel_scroll_r",
    )
    # Flanking Tudor mini-roses at side volutes
    rose_r = make_domed_bead_mm(27.5, 0.0, 5.2, 5.2, z_base=1.0, z_foot=6.2, z_peak=9.2, n_ang=24, n_rad=8)
    leaf_r = build_laurel_leaf_blade(length_mm=18.0, width_mm=7.4, z_peak=6.8).rotate([0.0, 0.0, -42.0]).translate([18.0, -12.0, 0.0])
    parts.append(mirror_x_union(scroll_r + rose_r + leaf_r))

    # Central solid cartouche backplate + deep beveled sapphire bezel & faceted stone
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    back = np.column_stack([22.0 * np.cos(ang), 26.0 * np.sin(ang)])
    parts.append(_beveled_poly(back, z_thick=5.8, bevel=1.2, z_base=0.0, bot_bevel=0.0, name="bel_brooch_back"))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 16.5, 21.0, 12.2, 15.8, 8.2, 10.8, z_base=0.0, z_skirt=3.8, z_ridge=8.8, z_groove=5.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 7.8, 10.4, z_base=3.8, z_girdle=7.6, z_apex=11.4))
    # Sculpted Tudor Royal Crown finial crowning +Y
    parts.append(_sculpt_royal_crown(w_mm=34.0, h_mm=20.0, z_base=0.0, z_peak=9.0, cy=22.0))
    # Sculpted fleur-de-lis hanging drop at bottom (-Y)
    parts.append(make_orthogonal_4pt_star_mm(0.0, -30.5, 8.5, 9.5, 14.0, 3.2, 3.2, z_base=0.0, z_skirt=2.2, z_valley=5.6, z_apex=8.4))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=28.5, width=5.6, depth=1.85)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c003_h03_royal_filigree_headband_crest() -> mf.Manifold:
    """C003 H03: Curved Royal Filigree Lace-Headband Crown (head dome R=80.5/135mm, 3 MW_66 wig bridges)."""
    parts: list[mf.Manifold] = []
    half_w = 72.0
    xs = np.linspace(-half_w, half_w, 17)
    ys1 = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw1 = 6.2 - 1.4 * np.abs(xs / half_w)
    # Lower concave-fluted brow headband
    parts.append(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys1 - hw1]),
            np.column_stack([xs, ys1 + hw1]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.6),
            n_s=96, n_u=22, z_base=-0.5, name="bel_hb_base",
        )
    )
    # Upper pierced baroque lace-arch scroll tier (mirrored L/R)
    x2 = np.array([9.0, 23.0, 39.0, 54.0, 66.0])
    y2 = np.array([33.5, 35.0, 28.5, 19.0, 7.0])
    hw2 = np.array([3.6, 3.4, 3.2, 2.8, 2.4])
    arch_r = build_sculpted_ribbon_mm(
        np.column_stack([x2, y2 - hw2]),
        np.column_stack([x2, y2 + hw2]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.2, sharpness=0.58),
        n_s=52, n_u=18, z_base=-0.5, name="bel_hb_arch",
    )
    lace_r: list[mf.Manifold] = [arch_r]
    for sx, y_lo, y_hi in [(20.0, 9.5, 34.5), (36.0, 7.5, 29.0), (52.0, 5.0, 19.5)]:
        lace_r.append(_beveled_bar_2d((sx, y_lo), (sx - 3.5, y_hi), width=4.2, z_thick=5.2, bevel=0.75))
        lace_r.append(_beveled_bar_2d((sx, y_lo), (sx + 4.5, y_hi - 3.0), width=3.8, z_thick=4.8, bevel=0.70))
        lace_r.append(make_domed_bead_mm(sx - 1.8, y_hi + 3.4, 3.4, 3.4, z_base=0.0, z_foot=2.4, z_peak=6.4, n_ang=20, n_rad=7))
        lace_r.append(make_faceted_diamond_gem_mm(sx, 0.5 * (y_lo + y_hi), 3.8, 5.0, z_base=0.0, z_girdle=4.6, z_apex=6.8))
    parts.append(mirror_x_union(union_all(lace_r)))

    # Central miniature Royal Navy Cross & Coronet Peak
    parts.append(_sculpt_royal_crown(w_mm=30.0, h_mm=19.5, z_base=0.0, z_peak=7.2, cy=15.5))
    parts.append(_beveled_bar_2d((0.0, 8.0), (0.0, 24.0), width=7.0, z_thick=5.6, bevel=0.8))
    # 13 silver pearl beads marching along lower brow rim
    for px in np.linspace(-62.0, 62.0, 13):
        py = 10.0 * math.cos(0.5 * math.pi * px / half_w) - 3.4
        parts.append(make_domed_bead_mm(px, py, 2.3, 2.3, z_base=0.0, z_foot=3.2, z_peak=6.2, n_ang=18, n_rad=6))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    xb = 46.0
    yb = 10.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 10.0, 10.4, 2.6, 8.4, "y"),
        (-xb, yb, 10.4, 2.6, 8.4, "y"),
        (xb, yb, 10.4, 2.6, 8.4, "y"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c003_h04_maid_apron_belt_plaque() -> mf.Manifold:
    """C003 H04: Tall Vertical Royal Navy Crown-and-Chains Apron Ribbon Medallion (66x120mm vertical silhouette)."""
    parts: list[mf.Manifold] = []
    # Towering Tudor Royal Crown finial crowning the vertical apron drop (+Y: y=+32..+56)
    parts.append(_sculpt_royal_crown(w_mm=38.0, h_mm=22.0, z_base=0.0, z_peak=9.8, cy=32.0))
    # Tall gothic pointed heraldic shield frame (pierced side filigree windows + solid core for brooch/magnet!)
    sh_pts = _subdivide_polygon(np.array([
        [0.0, 36.0], [23.0, 24.0], [26.0, 2.0], [18.0, -20.0], [0.0, -34.0],
        [-18.0, -20.0], [-26.0, 2.0], [-23.0, 24.0],
    ], dtype=np.float64), max_edge=3.5)
    parts.append(_beveled_poly(sh_pts, z_thick=5.6, bevel=1.3, z_base=0.0, bot_bevel=0.0, name="bel_vmed_base"))
    sh_in = _offset_polygon_inward(sh_pts, 5.4)
    parts.append(build_closed_ring_ribbon_mm(sh_in, _offset_polygon_inward(sh_pts, -0.35), prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.6, z_rim_out=9.0, z_floor=6.8), n_u=18, z_base=-0.4, name="bel_vmed_rim"))
    # Central deep V-groove oval sapphire bezel & faceted stone + twin dramatic cascading silver chain loops!
    parts.append(make_beveled_diamond_bezel_mm(0.0, 4.0, 14.5, 19.5, 10.6, 14.4, 6.8, 9.4, z_base=0.0, z_skirt=3.4, z_ridge=9.6, z_groove=6.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 4.0, 6.2, 8.8, z_base=2.2, z_girdle=8.4, z_apex=12.0))
    # Twin dramatic draped C^2 chain swags looping from crown flanks down to lower apron anchor pendant!
    ch_mid = np.array([[18.0, 32.0], [33.0, 16.0], [32.0, -8.0], [20.0, -32.0], [4.0, -44.0]])
    cL, cR = [], []
    for i in range(len(ch_mid)):
        p0, p1 = ch_mid[max(0, i - 1)], ch_mid[min(4, i + 1)]
        d = p1 - p0
        ln = max(float(np.hypot(d[0], d[1])), 1e-6)
        nx, ny = -d[1] / ln, d[0] / ln
        w = 3.0
        cL.append([ch_mid[i, 0] - w * nx, ch_mid[i, 1] - w * ny])
        cR.append([ch_mid[i, 0] + w * nx, ch_mid[i, 1] + w * ny])
    chain_r = build_sculpted_ribbon_mm(
        cL, cR,
        prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 6.6 + 1.1 * abs(math.sin(s * 10.0 * math.pi)), sharpness=0.38),
        n_s=56, n_u=16, z_base=-0.4, name="bel_vmed_chain",
    )
    clasp_r = make_domed_bead_mm(32.5, 4.0, 4.2, 4.2, z_base=0.0, z_foot=5.4, z_peak=8.6, n_ang=20, n_rad=7)
    parts.append(mirror_x_union(chain_r + clasp_r))
    # Vertical Royal Anchor-Fleur teardrop drop descending cleanly to y=-62mm!
    parts.append(_beveled_bar_2d((0.0, -28.0), (0.0, -46.0), width=7.0, z_thick=6.4, bevel=0.9))
    parts.append(_sculpt_naval_anchor(height_mm=28.0, z_base=0.0, z_peak=8.4, with_rope=False).translate([0.0, -48.0, 0.0]))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=6.0, length=28.5, width=5.6, depth=1.85)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-14.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c003_p01_royal_anchor_hairpin() -> mf.Manifold:
    """C003 P01: Sculpted Royal Navy Anchor & Scroll Hairpin Bar with hidden hair-clip tunnel."""
    xs = np.linspace(-25.0, 25.0, 9)
    hw = 5.5 + 2.5 * np.exp(-np.power(xs / 11.0, 2.0))
    bar = build_sculpted_ribbon_mm(
        np.column_stack([xs, -hw]), np.column_stack([xs, hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.2, z_floor=4.0),
        n_s=44, n_u=18, z_base=-0.4, name="bel_pin_bar",
    )
    anc = _sculpt_naval_anchor(height_mm=22.0, z_base=1.8, z_peak=6.8, with_rope=False).rotate([0.0, 0.0, -90.0])
    end_r = make_domed_bead_mm(22.0, 0.0, 3.0, 3.0, z_base=0.0, z_foot=4.2, z_peak=6.4, n_ang=18, n_rad=6)
    solid = clip_flat_back(bar + anc + mirror_x_union(end_r), z_min=0.0)
    solid = _apply_hair_clip_slot(solid, cx=0.0, cy=0.0, wide=True)
    return _ground(solid)


def build_c003_p02_head_maid_crown_cufflink() -> mf.Manifold:
    return _sculpt_domed_naval_button(dia_mm=23.0, z_thick=6.2, motif="royal_crown", n_rope_beads=18)


def build_c003_p03_apron_bow_filigree_clasp() -> mf.Manifold:
    """C003 P03: Baroque Silver Apron Bow Scroll Clasp with central sapphire diamond & Ø8.2mm magnet."""
    xs = np.linspace(-21.0, 21.0, 11)
    hw = 7.5 + 5.5 * np.cos(0.5 * math.pi * xs / 21.0)
    body = build_sculpted_ribbon_mm(
        np.column_stack([xs, -hw]), np.column_stack([xs, hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=5.8, z_floor=4.6),
        n_s=44, n_u=20, z_base=-0.4, name="bel_apron_clasp",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 12.0, 7.6, 8.8, 4.4, 5.2, z_base=0.0, z_skirt=3.6, z_ridge=7.2, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 5.0, z_base=3.0, z_girdle=6.2, z_apex=8.4)
    pearl_r = make_domed_bead_mm(15.5, 0.0, 3.0, 3.0, z_base=1.0, z_foot=5.0, z_peak=7.2, n_ang=18, n_rad=6)
    solid = clip_flat_back(body + bez + gem + mirror_x_union(pearl_r), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def build_c003_p04_collar_lace_bow_pin() -> mf.Manifold:
    """C003 P04: Sculpted Royal Maid Lace Collar Bow & Sapphire Pin with flush Ø8.2mm magnet pocket."""
    bow = _sculpt_ribbon_bow_loops(span_w=48.0, h_loop=26.0, z_base=0.0, z_peak=6.6, with_tails=False)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.5, 11.5, 6.8, 8.2, 4.0, 5.0, z_base=0.0, z_skirt=3.6, z_ridge=8.0, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 4.8, z_base=3.0, z_girdle=6.8, z_apex=9.2)
    solid = clip_flat_back(bow + bez + gem, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def build_c003_p05_bustier_lace_shield_clasp() -> mf.Manifold:
    """C003 P05: Royal Navy Bustier Corset Scalloped Shield Clasp with embossed anchor & Ø8.2mm magnet."""
    pts = np.array([
        [-22.0, 18.0], [22.0, 18.0], [26.0, 6.0], [20.0, -14.0], [0.0, -24.0], [-20.0, -14.0], [-26.0, 6.0],
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=6.2, bevel=1.3, z_base=0.0, bot_bevel=0.25, name="bel_bust_base")
    anc = _sculpt_naval_anchor(height_mm=30.0, z_base=2.6, z_peak=8.8, with_rope=False).translate([0.0, -1.0, 0.0])
    pearls = union_all([make_domed_bead_mm(sx * 18.0, 11.0, 2.4, 2.4, z_base=3.0, z_foot=5.8, z_peak=8.0, n_ang=16, n_rad=5) for sx in (-1.0, 1.0)])
    solid = clip_flat_back(base + anc + pearls, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


# ===========================================================================
# 5. C004 — KMS Prinz Eugen (Iron Blood — Default Naval Officer Uniform)
# ===========================================================================
def build_c004_h01_knights_gothic_cross_medal() -> mf.Manifold:
    """C004 H01: Faceted Iron Blood Knight's Gothic Cross Chest Medal with Oak-Leaf Crown & Crimson Gem."""
    parts: list[mf.Manifold] = []
    # Main deep-beveled Iron Blood Knight's Pattée Cross (72x72 mm)
    parts.append(_sculpt_pattee_iron_cross(size_mm=70.0, z_base=0.0, z_rim=9.4, z_field=6.2, arm_flare=1.08))
    # Crossed miniature gothic sword-dagger blades peeking cleanly between the 4 cross arms (±45 deg)!
    for deg in (45.0, -45.0):
        bl = _beveled_bar_2d((0.0, -34.0), (0.0, 34.0), width=5.6, z_thick=6.2, bevel=1.1, z_base=0.0).rotate([0.0, 0.0, deg])
        parts.append(bl)
        # Faceted spear-tips at both ends of crossed diagonal bars
        for sgn in (-1.0, 1.0):
            rad = math.radians(deg + 90.0)
            parts.append(make_faceted_diamond_gem_mm(sgn * 31.0 * math.cos(rad), sgn * 31.0 * math.sin(rad), 4.2, 6.2, z_base=0.0, z_girdle=4.6, z_apex=7.2, rot_deg=deg))
    # Central octagonal beveled jewel bezel + proud crimson diamond stone
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 14.0, 10.2, 10.2, 6.2, 6.2, z_base=0.0, z_skirt=4.5, z_ridge=10.2, z_groove=6.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 6.0, z_base=4.2, z_girdle=8.6, z_apex=12.4))
    # Twin sculpted oak-leaf sprigs & heavy suspension ribbon-loop bar crowning top (+Y)!
    oak_u = build_laurel_leaf_blade(length_mm=15.0, width_mm=6.6, z_peak=6.6)
    parts.append(mirror_x_union(oak_u.rotate([0.0, 0.0, -52.0]).translate([3.0, 33.0, 0.0])))
    parts.append(make_jump_ring_eyelet(0.0, 41.0, outer_r=7.2, hole_r=3.6, z_base=0.0, z_top=6.6, bevel=1.0, n_seg=36))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=28.5, width=5.6, depth=1.85)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c004_h02_iron_blood_armored_cap_badge() -> mf.Manifold:
    """C004 H02: Curved Iron Blood Armored Officer Cap/Hairplate Badge (angular hawk wings + hex Iron Cross)."""
    parts: list[mf.Manifold] = []
    # Sharp angular 4-blade Iron Blood metallic wings flaring outward
    wing_r = _sculpt_swept_feather_wing_right(span_x=38.0, rise_y=18.5, n_feathers=4, angular=True, z_base=0.0, z_peak=7.8, x_root=10.0, y_root=0.0)
    parts.append(mirror_x_union(wing_r))
    # Reinforced armored backing bar for hidden cap-clip bridges
    parts.append(_chamfered_box(54.0, 17.0, 5.4, bevel=1.0, cx=0.0, cy=0.0, z0=0.0))
    # Angular faceted hexagonal Iron Blood centerpiece shield + inner Pattée Cross!
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    hex_o_raw = np.column_stack([21.0 * np.cos(ang6), 23.0 * np.sin(ang6)])
    hex_i_raw = np.column_stack([15.8 * np.cos(ang6), 17.5 * np.sin(ang6)])
    hex_o = _subdivide_polygon(hex_o_raw, max_edge=4.0)
    hex_i = _subdivide_polygon(hex_i_raw, max_edge=3.0)
    # Match exact vertex count (4 subdivisions per hex edge = 24 pts)
    def _sub_n(poly, n_per_edge=4):
        out = []
        N = len(poly)
        for i in range(N):
            p0, p1 = poly[i], poly[(i + 1) % N]
            for k in range(n_per_edge):
                t = k / float(n_per_edge)
                out.append(p0 * (1.0 - t) + p1 * t)
        return np.asarray(out, dtype=np.float64)
    hex_o = _sub_n(hex_o_raw, 4)
    hex_i = _sub_n(hex_i_raw, 4)
    parts.append(_beveled_poly(hex_o_raw, z_thick=6.2, bevel=1.2, z_base=0.0, bot_bevel=0.0, name="eug_hex_base"))
    parts.append(build_closed_ring_ribbon_mm(hex_i, hex_o * 1.015, prof_baroque_keel(z_foot=2.4, z_peak_fn=8.8, sharpness=0.68), n_u=16, z_base=-0.4, name="eug_hex_rim"))
    parts.append(_sculpt_pattee_iron_cross(size_mm=28.0, z_base=2.4, z_rim=9.4, z_field=7.2, arm_flare=0.95))
    # Sharp upward dorsal spike + flanking armor hex bolts
    parts.append(make_faceted_diamond_gem_mm(0.0, 26.0, 4.8, 9.5, z_base=0.0, z_girdle=5.8, z_apex=8.8))
    parts.append(mirror_x_union(_hex_bolt_boss(23.0, 0.0, 2.6, 3.0, 8.2)))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-21.0, 0.0, 10.4, 2.6, 9.0, "y"),
        (21.0, 0.0, 10.4, 2.6, 9.0, "y"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=82.0, r_vert=140.0, bridges=bridges, max_edge_mm=2.0)


def build_c004_h03_gothic_double_clasp_corset_buckle() -> mf.Manifold:
    """C004 H03: Curved Gothic Double-Clasp Corset Buckle (pointed twin-arch armor buckle, R=158mm)."""
    parts: list[mf.Manifold] = []
    # Twin mirrored pointed-arch gothic buckle frames flanking a split-shield central locking clasp!
    wing_pts = np.array([
        [8.0, -24.0], [42.0, -22.5], [52.0, -10.5], [52.0, 10.5], [42.0, 22.5], [8.0, 24.0],
    ], dtype=np.float64)
    wing_in = np.array([
        [16.0, -14.5], [32.0, -14.0], [32.0, 14.0], [16.0, 14.5],
    ], dtype=np.float64)
    w_frame_r = _beveled_poly(_subdivide_polygon(wing_pts, 4.0), z_thick=7.4, bevel=1.4, z_base=0.0, bot_bevel=0.0, name="eug_bkl_wing") - _beveled_slot_cutter(15.0, 26.0, 0.0, 7.6, flare=0.8, cx=24.0, cy=0.0)
    # Sculpted angular gothic bevel flange teeth along outer buckle rims
    tooth_r = union_all([
        make_faceted_diamond_gem_mm(46.0, sy, 4.5, 4.2, z_base=1.0, z_girdle=6.4, z_apex=9.2)
        for sy in (-13.0, 0.0, 13.0)
    ])
    rivs_r = union_all([_hex_bolt_boss(38.0, sy, 2.4, 4.0, 8.2) for sy in (-17.5, 17.5)])
    parts.append(mirror_x_union(w_frame_r + tooth_r + rivs_r))

    # Central raised interlocking gothic locking shield with recessed seam & Iron Cross stud
    lock_pts = np.array([
        [0.0, 28.0], [-14.5, 18.0], [-16.5, 0.0], [-14.5, -18.0], [0.0, -28.0],
        [14.5, -18.0], [16.5, 0.0], [14.5, 18.0],
    ], dtype=np.float64)
    parts.append(_beveled_poly(lock_pts, z_thick=9.2, bevel=1.6, z_base=0.0, bot_bevel=0.0, name="eug_lock_shield"))
    parts.append(_sculpt_pattee_iron_cross(size_mm=24.0, z_base=5.0, z_rim=10.6, z_field=8.6, arm_flare=0.95))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 3.8, z_base=6.0, z_girdle=9.8, z_apex=12.0))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-40.0, 0.0, 26.0, 3.4, 10.0, "x"),
        (40.0, 0.0, 26.0, 3.4, 10.0, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=158.0, r_vert=None, bridges=bridges, max_edge_mm=2.2)


def build_c004_p01_iron_cross_collar_pin() -> mf.Manifold:
    """C004 P01: Concave-Flared Iron Blood Collar Cross Pin with domed center rivet & Ø6.2mm magnet."""
    solid = _sculpt_pattee_iron_cross(size_mm=28.0, z_base=0.0, z_rim=6.0, z_field=4.2, arm_flare=1.0)
    solid = solid + make_domed_bead_mm(0.0, 0.0, 3.0, 3.0, z_base=2.0, z_foot=5.4, z_peak=7.0, n_ang=20, n_rad=6)
    solid = apply_magnet_pocket(clip_flat_back(solid, z_min=0.0), cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground(solid)


def build_c004_p02_shoulder_cloak_clip() -> mf.Manifold:
    """C004 P02: Triangular Iron Blood Cloak Retention Clasp with integrated chain eyelet & Ø8.2mm magnet."""
    pts = np.array([[0.0, 20.0], [-20.0, -14.0], [-14.0, -19.0], [14.0, -19.0], [20.0, -14.0]], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=6.4, bevel=1.3, z_base=0.0, bot_bevel=0.25, name="eug_cloak_base")
    cross = _sculpt_pattee_iron_cross(size_mm=20.0, z_base=3.0, z_rim=7.8, z_field=6.0, arm_flare=0.90).translate([0.0, -3.0, 0.0])
    eye = make_jump_ring_eyelet(0.0, -23.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=5.6, bevel=0.8, n_seg=32)
    rivs = union_all([make_domed_bead_mm(x, y, 2.0, 2.0, z_base=3.0, z_foot=5.8, z_peak=7.4, n_ang=16, n_rad=5) for x, y in [(0.0, 12.5), (-12.5, -13.0), (12.5, -13.0)]])
    solid = clip_flat_back(base + cross + eye + rivs, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-3.0, dia=8.2, depth=2.0)
    return _ground(solid)


def build_c004_p03_armored_boot_strap_buckle() -> mf.Manifold:
    """C004 P03: Chamfered Hexagonal Iron Blood Boot-Strap Buckle with twin beveled webbing slots."""
    pts = np.array([[-19.0, -11.0], [-12.0, -15.0], [12.0, -15.0], [19.0, -11.0], [19.0, 11.0], [12.0, 15.0], [-12.0, 15.0], [-19.0, 11.0]], dtype=np.float64)
    body = _beveled_poly(pts, z_thick=6.6, bevel=1.2, z_base=0.0, bot_bevel=0.35, name="eug_boot_bkl")
    s1 = _beveled_slot_cutter(5.2, 20.5, 0.0, 6.8, flare=0.75, cx=-9.2, cy=0.0)
    s2 = _beveled_slot_cutter(5.2, 20.5, 0.0, 6.8, flare=0.75, cx=9.2, cy=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 5.4, z_base=3.0, z_girdle=6.2, z_apex=8.2)
    rivs = mirror_x_union(_hex_bolt_boss(15.2, 0.0, 1.9, 3.0, 7.2))
    return _ground(clip_flat_back((body - s1 - s2) + gem + rivs, z_min=0.0))


# ===========================================================================
# 6. C005 — HMS Cheshire (Royal Navy — Default Cat-Headband Maid/Carrier Outfit)
# ===========================================================================
def build_c005_h01_armored_cat_ear_headband_frame() -> mf.Manifold:
    """C005 H01: Curved Geometric Openwork Gothic Cat-Ear Headband Frame (R=80.5/135mm, 3 MW_66 bridges)."""
    parts: list[mf.Manifold] = []
    half_w = 76.0
    xs = np.linspace(-half_w, half_w, 19)
    ys_b = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 6.6 - 1.4 * np.abs(xs / half_w)
    # Scalloped Royal lace arched brow headband
    parts.append(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys_b - hw_b]),
            np.column_stack([xs, ys_b + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.6),
            n_s=96, n_u=22, z_base=-0.5, name="chesh_hb_band",
        )
    )
    # Sculpted openwork Gothic Cat-Ear Frame on +X side (mirrored cleanly L/R!)
    # Sweeping curved triangular feline ear outer arch rising from x=18..64 up to pointed cat apex at (44, 62)!
    ear_mid = np.array([
        [18.0, 11.5],
        [23.5, 34.0],
        [34.5, 54.0],
        [44.5, 63.5],  # crisp cat-ear apex
        [54.5, 49.0],
        [61.5, 29.0],
        [64.5, 7.5],
    ])
    e_L, e_R = [], []
    for i in range(len(ear_mid)):
        p0, p1 = ear_mid[max(0, i - 1)], ear_mid[min(len(ear_mid) - 1, i + 1)]
        d = p1 - p0
        ln = max(float(np.hypot(d[0], d[1])), 1e-6)
        nx, ny = -d[1] / ln, d[0] / ln
        w = 4.6 if i in (0, 6) else (3.6 if i == 3 else 4.2)
        e_L.append([ear_mid[i, 0] - w * nx, ear_mid[i, 1] - w * ny])
        e_R.append([ear_mid[i, 0] + w * nx, ear_mid[i, 1] + w * ny])
    ear_arch_r = build_sculpted_ribbon_mm(
        e_L, e_R,
        prof_baroque_keel(z_foot=1.8, z_peak_fn=6.6, sharpness=0.62),
        n_s=64, n_u=20, z_base=-0.5, min_tip_w_mm=1.6, name="chesh_ear_r",
    )
    # Inner pierced gothic lace tracery arch & bow accents inside the cat ear window!
    in_mid = np.array([
        [27.5, 11.0],
        [33.5, 31.0],
        [43.5, 44.5],
        [51.5, 30.0],
        [55.0, 8.5],
    ])
    i_L, i_R = [], []
    for i in range(len(in_mid)):
        p0, p1 = in_mid[max(0, i - 1)], in_mid[min(len(in_mid) - 1, i + 1)]
        d = p1 - p0
        ln = max(float(np.hypot(d[0], d[1])), 1e-6)
        nx, ny = -d[1] / ln, d[0] / ln
        w = 2.4
        i_L.append([in_mid[i, 0] - w * nx, in_mid[i, 1] - w * ny])
        i_R.append([in_mid[i, 0] + w * nx, in_mid[i, 1] + w * ny])
    inner_r = build_sculpted_ribbon_mm(
        i_L, i_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=5.4, sharpness=0.55),
        n_s=40, n_u=16, z_base=-0.5, name="chesh_ear_in",
    )
    # Trefoil struts + cute ribbon bow & pearl beads anchoring the ear root
    ear_struts_r = union_all([
        _beveled_bar_2d((43.5, 43.0), (44.5, 62.0), width=4.0, z_thick=5.2, bevel=0.75),
        _beveled_bar_2d((26.0, 32.0), (35.0, 31.0), width=3.4, z_thick=4.8, bevel=0.65),
        _beveled_bar_2d((50.0, 30.0), (59.5, 30.0), width=3.4, z_thick=4.8, bevel=0.65),
        _sculpt_ribbon_bow_loops(span_w=24.0, h_loop=13.0, z_base=0.0, z_peak=7.0, with_tails=False).rotate([0.0, 0.0, -24.0]).translate([62.0, 12.0, 0.0]),
        make_faceted_diamond_gem_mm(43.5, 44.5, 4.2, 5.4, z_base=0.0, z_girdle=5.0, z_apex=7.4),
        make_domed_bead_mm(62.0, 12.0, 3.2, 3.2, z_base=2.0, z_foot=5.8, z_peak=8.2, n_ang=18, n_rad=6),
    ])
    parts.append(mirror_x_union(ear_arch_r + inner_r + ear_struts_r))
    # Central scalloped lace rosette & graduated pearls along center headband brow
    parts.append(make_beveled_diamond_bezel_mm(0.0, 11.5, 9.5, 11.5, 6.8, 8.2, 3.8, 4.8, z_base=0.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 11.5, 3.6, 4.6, z_base=2.4, z_girdle=5.8, z_apex=8.2))
    for px in (-12.0, 12.0, -36.0, 36.0, -68.0, 68.0):
        py = 10.0 * math.cos(0.5 * math.pi * px / half_w)
        parts.append(make_domed_bead_mm(px, py - 3.6, 2.3, 2.3, z_base=0.0, z_foot=3.2, z_peak=6.2, n_ang=18, n_rad=6))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    xb = 48.0
    yb = 10.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 10.0, 10.4, 2.6, 8.6, "y"),
        (-xb, yb, 10.4, 2.6, 8.6, "y"),
        (xb, yb, 10.4, 2.6, 8.6, "y"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c005_h02_royal_collar_bell_bow_pendant() -> mf.Manifold:
    """C005 H02: Semi-Domed Ribbed Royal Collar Bell & Sculpted Ribbon Bow Pendant (flat Z=0, magnet + bail)."""
    parts: list[mf.Manifold] = []
    # Top puffed royal ribbon bow suspending the gold bell
    parts.append(_sculpt_ribbon_bow_loops(span_w=64.0, h_loop=26.0, z_base=0.0, z_peak=7.6, with_tails=False).translate([0.0, 18.0, 0.0]))
    parts.append(make_domed_bead_mm(0.0, 18.0, 6.2, 5.4, z_base=0.0, z_foot=5.8, z_peak=9.2, n_ang=24, n_rad=8))
    # Reinforced collar-cord bail fused cleanly above bow knot
    parts.append(_chamfered_box(8.6, 8.0, 6.2, bevel=0.8, cx=0.0, cy=21.5, z0=0.0))
    parts.append(make_jump_ring_eyelet(0.0, 26.2, outer_r=5.8, hole_r=2.8, z_base=0.0, z_top=6.2, bevel=0.85, n_seg=32))
    # Heavy sculpted semi-domed Victorian gold jingle bell centered at (0, -10)!
    r_bell = 19.5
    bell_dome = make_domed_bead_mm(0.0, -10.0, r_bell, r_bell, z_base=0.0, z_foot=3.2, z_peak=14.0, n_ang=48, n_rad=14, name="chesh_bell")
    # Elliptical sculpted equatorial molding collar band hugging the bell dome (+0.9mm proud!)
    eq_ring = (
        mf.Manifold.cylinder(3.4, r_bell + 1.0, r_bell + 1.0, circular_segments=48)
        .rotate([90.0, 0.0, 0.0])
        .scale([1.0, 1.0, 11.4 / (r_bell + 1.0)])
        .translate([0.0, -8.3, 3.2])
    )
    eq_ring = clip_flat_back(eq_ring, z_min=0.0)
    # Cut deep recessed keyhole acoustic slot on lower bell face for crisp 3D shadow realism!
    slit_bar = mf.Manifold.cube([19.0, 3.2, 5.2], center=True).translate([0.0, -18.0, 9.2])
    slit_l = mf.Manifold.cylinder(5.5, 2.8, 2.8, circular_segments=20).translate([-9.2, -18.0, 6.5])
    slit_r = mf.Manifold.cylinder(5.5, 2.8, 2.8, circular_segments=20).translate([9.2, -18.0, 6.5])
    bell = (bell_dome + eq_ring) - (slit_bar + slit_l + slit_r)
    # Embossed cute royal star-crown crest on upper bell dome + bell neck collar
    neck = _chamfered_box(13.0, 12.0, 7.2, bevel=1.0, cx=0.0, cy=9.0, z0=0.0)
    bell_star = make_orthogonal_4pt_star_mm(0.0, -4.0, 6.0, 6.8, 6.0, 2.2, 2.2, z_base=6.0, z_skirt=12.4, z_valley=13.5, z_apex=15.0)
    parts.extend([bell, neck, bell_star])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-10.0, dia=8.2, depth=2.1)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=18.0, bar_width=3.6, bar_thick=1.35, tunnel_w=2.6, tunnel_h=1.55, pocket_len=2.6, axis="x")
    return _ground(solid)


def build_c005_h03_scalloped_gothic_ribbon_chest_brooch() -> mf.Manifold:
    """C005 H03: Scalloped 24-Pleat Rosette Gothic Ribbon Chest Brooch with Royal Anchor Drop."""
    parts: list[mf.Manifold] = []
    # Multi-tiered 24-lobe sinusoidal pleated ruffle oval rosette!
    ang = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    pleat = 1.0 + 0.065 * np.cos(24.0 * ang)
    rx_r, ry_r = 34.0, 25.5
    o_r = np.column_stack([rx_r * pleat * np.cos(ang), ry_r * pleat * np.sin(ang)])
    i_r = np.column_stack([0.52 * rx_r * np.cos(ang), 0.52 * ry_r * np.sin(ang)])
    parts.append(_beveled_poly(o_r, z_thick=5.4, bevel=1.1, z_base=0.0, bot_bevel=0.0, name="chesh_rosette_base"))
    parts.append(
        build_closed_ring_ribbon_mm(
            i_r, o_r,
            prof_baroque_keel(
                z_foot=1.8,
                z_peak_fn=lambda s: 6.4 + 0.85 * math.cos(s * 24.0 * 2.0 * math.pi),
                sharpness=0.45,
            ),
            n_u=20, z_base=0.0, name="chesh_pleats",
        )
    )
    # Overlaid sculpted satin bow-loops + faceted royal diamond centerpiece!
    parts.append(_sculpt_ribbon_bow_loops(span_w=76.0, h_loop=28.0, z_base=0.0, z_peak=7.6, with_tails=False))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 14.5, 10.6, 10.6, 6.4, 6.4, z_base=2.0, z_skirt=5.4, z_ridge=9.6, z_groove=6.6))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 6.2, z_base=4.5, z_girdle=8.4, z_apex=11.4))
    # Mini Royal Anchor pendant drop hanging from bottom rim (-Y)
    parts.append(_sculpt_naval_anchor(height_mm=20.0, z_base=0.0, z_peak=6.8, with_rope=False).translate([0.0, -29.0, 0.0]))
    parts.append(_beveled_bar_2d((0.0, -18.0), (0.0, -24.0), width=5.4, z_thick=5.6, bevel=0.8))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=28.5, width=5.6, depth=1.85)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c005_h04_cheshire_carrier_waist_buckle() -> mf.Manifold:
    """C005 H04: Wide Pierced Cat-Face Silhouette & Whisker-Bow Waist Buckle (138x78mm pierced feline frame)."""
    parts: list[mf.Manifold] = []
    # Openwork hollow cat-head outer ring (offset BEFORE matched subdivision so sharp cat-ear tips never pinch!)
    cat_o_raw = np.array([
        [0.0, 20.0], [11.0, 21.0], [26.0, 41.0], [34.0, 20.0],
        [37.0, 2.0], [29.0, -19.0], [14.0, -30.0], [0.0, -33.0],
        [-14.0, -30.0], [-29.0, -19.0], [-37.0, 2.0], [-34.0, 20.0],
        [-26.0, 41.0], [-11.0, 21.0],
    ], dtype=np.float64)
    cat_i_raw = np.array([
        [0.0, 12.6], [10.0, 13.4], [23.8, 28.5], [27.0, 14.0],
        [29.5, 1.5], [22.5, -14.0], [11.0, -23.0], [0.0, -25.4],
        [-11.0, -23.0], [-22.5, -14.0], [-29.5, 1.5], [-27.0, 14.0],
        [-23.8, 28.5], [-10.0, 13.4],
    ], dtype=np.float64)
    def _sub_matched(poly, n_sub=4):
        out = []
        N = len(poly)
        for i in range(N):
            p0, p1 = poly[i], poly[(i + 1) % N]
            for k in range(n_sub):
                t = k / float(n_sub)
                out.append(p0 * (1.0 - t) + p1 * t)
        return np.asarray(out, dtype=np.float64)
    cat_o = _sub_matched(cat_o_raw, 4)
    cat_i = _sub_matched(cat_i_raw, 4)
    parts.append(
        build_closed_ring_ribbon_mm(
            cat_i, cat_o,
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.8, z_floor=6.6),
            n_u=20, z_base=-0.4, name="chesh_cat_ring",
        )
    )
    # 3 dramatic sweeping sculpted gothic cat-whisker blades flaring outward to x=±69mm (mirrored L/R!)
    whiskers_r: list[mf.Manifold] = []
    for y0, y_tip, x_tip, w0 in [(10.0, 21.0, 68.0, 4.6), (0.0, 2.0, 71.0, 5.2), (-10.0, -20.0, 66.0, 4.6)]:
        wL = [(30.0, y0 + 0.5 * w0), (50.0, 0.5 * (y0 + y_tip) + 0.4 * w0 + 1.5), (x_tip, y_tip + 0.9)]
        wR = [(30.0, y0 - 0.5 * w0), (50.0, 0.5 * (y0 + y_tip) - 0.4 * w0 + 1.5), (x_tip, y_tip - 0.9)]
        whiskers_r.append(
            build_sculpted_ribbon_mm(
                wL, wR, prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 7.8 - 2.0 * s, sharpness=0.65),
                n_s=34, n_u=16, z_base=-0.4, min_tip_w_mm=1.4, name="chesh_whisker",
            )
        )
    # Vertical solid cheek strap-anchor bar tying the 3 whiskers cleanly for 25mm belt bridge!
    whiskers_r.append(_chamfered_box(12.0, 34.0, 6.6, bevel=1.0, cx=39.0, cy=0.0, z0=0.0))
    # Cute ear-root bow & cheek pearl studs
    whiskers_r.append(_sculpt_ribbon_bow_loops(span_w=24.0, h_loop=13.0, z_base=1.5, z_peak=9.2, with_tails=False).rotate([0.0, 0.0, -32.0]).translate([28.0, 24.0, 0.0]))
    whiskers_r.append(make_domed_bead_mm(39.0, 0.0, 3.6, 3.6, z_base=3.0, z_foot=6.8, z_peak=9.6, n_ang=20, n_rad=7))
    parts.append(mirror_x_union(union_all(whiskers_r)))

    # Inside the pierced cat face: cute smiling anchor-cross nose & chin ribbon bow tying cleanly to frame!
    parts.append(_beveled_bar_2d((-33.0, -4.0), (33.0, -4.0), width=5.6, z_thick=6.2, bevel=0.8))
    parts.append(_beveled_bar_2d((0.0, 18.0), (0.0, -30.0), width=5.6, z_thick=6.2, bevel=0.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, -2.0, 6.8, 5.4, z_base=2.5, z_girdle=7.6, z_apex=10.8))
    parts.append(_sculpt_ribbon_bow_loops(span_w=42.0, h_loop=18.0, z_base=0.0, z_peak=8.8, with_tails=False).translate([0.0, -29.0, 0.0]))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-39.0, 0.0, 26.0, 3.5, 10.0, "x"),
        (39.0, 0.0, 26.0, 3.5, 10.0, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=158.0, r_vert=None, bridges=bridges, max_edge_mm=2.2)


def build_c005_p01_star_cuff_clasp() -> mf.Manifold:
    """C005 P01: Beaded Royal Circle & 4-Point Celestial Star Cuff Clasp with flush stitch tunnel."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    o_c = np.column_stack([14.0 * np.cos(ang), 14.0 * np.sin(ang)])
    i_c = np.column_stack([9.8 * np.cos(ang), 9.8 * np.sin(ang)])
    parts = [
        _beveled_poly(o_c, z_thick=4.8, bevel=0.9, z_base=0.0, bot_bevel=0.2, name="chesh_cuff_base"),
        build_closed_ring_ribbon_mm(i_c, o_c, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.0, sharpness=0.42), n_u=16, z_base=0.0, name="chesh_cuff_ring"),
        make_orthogonal_4pt_star_mm(0.0, 0.0, 12.2, 12.2, 12.2, 4.0, 4.0, z_base=0.0, z_skirt=3.2, z_valley=5.4, z_apex=7.8),
    ]
    for k in range(8):
        a = k * (math.pi / 4.0) + math.pi / 8.0
        parts.append(make_domed_bead_mm(11.8 * math.cos(a), 11.8 * math.sin(a), 1.6, 1.6, z_base=2.5, z_foot=5.2, z_peak=6.6, n_ang=14, n_rad=5))
    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground(solid)


def build_c005_p02_dress_bow_stud() -> mf.Manifold:
    """C005 P02: Sculpted Mini Gothic Ribbon-Bow Hardware Stud with central pearl & flush stitch tunnel."""
    bow = _sculpt_ribbon_bow_loops(span_w=34.0, h_loop=19.0, z_base=0.0, z_peak=6.0, with_tails=False)
    pearl = make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=0.0, z_foot=4.8, z_peak=7.2, n_ang=22, n_rad=7)
    solid = clip_flat_back(bow + pearl, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground(solid)


def build_c005_p03_ankle_ribbon_bell() -> mf.Manifold:
    """C005 P03: Half-Domed Victorian Ankle Ribbon Jingle Bell Charm with equatorial rim & top jump-ring."""
    r = 10.5
    dome = make_domed_bead_mm(0.0, -2.0, r, r, z_base=0.0, z_foot=2.4, z_peak=9.8, n_ang=36, n_rad=10)
    rim = clip_flat_back(
        mf.Manifold.cylinder(2.2, r + 0.9, r + 0.9, circular_segments=36)
        .rotate([90.0, 0.0, 0.0])
        .scale([1.0, 1.0, 7.8 / (r + 0.9)])
        .translate([0.0, -1.0, 2.4]),
        z_min=0.0,
    )
    slit = mf.Manifold.cube([11.0, 2.2, 4.2], center=True).translate([0.0, -6.5, 6.8])
    eye = make_jump_ring_eyelet(0.0, 10.2, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.8, bevel=0.7, n_seg=28)
    neck = _chamfered_box(6.4, 5.5, 5.2, bevel=0.7, cx=0.0, cy=6.8, z0=0.0)
    solid = clip_flat_back(((dome + rim) - slit) + neck + eye, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=-2.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.45, pocket_len=2.0, axis="x")
    return _ground(solid)


def build_c005_p04_royal_corset_lace_clasp() -> mf.Manifold:
    """C005 P04: Scalloped Royal Navy Corset Lace Clasp Plaque with faceted gem & Ø8.2mm magnet pocket."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    sc = 1.0 + 0.06 * np.cos(12.0 * ang)
    o_p = np.column_stack([23.0 * sc * np.cos(ang), 16.5 * sc * np.sin(ang)])
    i_p = np.column_stack([16.5 * np.cos(ang), 11.5 * np.sin(ang)])
    parts = [
        _beveled_poly(o_p, z_thick=5.4, bevel=1.0, z_base=0.0, bot_bevel=0.2, name="chesh_cl_base"),
        build_closed_ring_ribbon_mm(i_p, o_p * 1.01, prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.2, z_floor=5.6), n_u=16, z_base=-0.4, name="chesh_cl_rim"),
        make_faceted_diamond_gem_mm(0.0, 0.0, 7.5, 6.2, z_base=3.0, z_girdle=6.4, z_apex=9.2),
    ]
    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def build_c005_p05_cat_paw_royal_medallion() -> mf.Manifold:
    """C005 P05: HMS Cheshire Scalloped Cat-Paw & Crown Medallion with Ø8.2mm rear magnet pocket."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    o_p = np.column_stack([24.0 * np.cos(ang), 24.0 * np.sin(ang)])
    i_p = np.column_stack([18.5 * np.cos(ang), 18.5 * np.sin(ang)])
    parts = [
        _beveled_poly(o_p, z_thick=5.8, bevel=1.2, z_base=0.0, bot_bevel=0.25, name="chesh_paw_base"),
        build_closed_ring_ribbon_mm(i_p, o_p * 1.01, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=6.2), n_u=16, z_base=-0.4, name="chesh_paw_rim"),
        # Sculpted stylized cat-paw center pad + 4 toe beans in crisp relief!
        make_domed_bead_mm(0.0, -4.2, 7.6, 6.2, z_base=3.0, z_foot=6.2, z_peak=9.2, n_ang=24, n_rad=8),
        make_domed_bead_mm(-8.6, 4.0, 3.3, 4.2, z_base=3.0, z_foot=6.2, z_peak=8.8, n_ang=18, n_rad=6),
        make_domed_bead_mm(8.6, 4.0, 3.3, 4.2, z_base=3.0, z_foot=6.2, z_peak=8.8, n_ang=18, n_rad=6),
        make_domed_bead_mm(-3.4, 8.8, 3.4, 4.4, z_base=3.0, z_foot=6.2, z_peak=9.0, n_ang=18, n_rad=6),
        make_domed_bead_mm(3.4, 8.8, 3.4, 4.4, z_base=3.0, z_foot=6.2, z_peak=9.0, n_ang=18, n_rad=6),
    ]
    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def build_c005_p06_royal_crown_hair_bow_pin() -> mf.Manifold:
    """C005 P06: HMS Cheshire Royal Navy Crown & Puffed Satin Ribbon Hairpin with MW_66 hair-clip slot."""
    bow = _sculpt_ribbon_bow_loops(span_w=54.0, h_loop=26.0, z_base=0.0, z_peak=7.0, with_tails=False)
    crown = _sculpt_royal_crown(w_mm=24.0, h_mm=15.0, z_base=2.2, z_peak=9.2, cy=-5.5)
    solid = clip_flat_back(bow + crown, z_min=0.0)
    solid = _apply_hair_clip_slot(solid, cx=0.0, cy=0.0, wide=True)
    return _ground(solid)


# ===========================================================================
# 7. C006 — USS New Jersey BB-62 (Eagle Union — Black Dragon Visor Default)
# ===========================================================================
def build_c006_h01_futuristic_star_visor_hairband() -> mf.Manifold:
    """C006 H01: Curved Futuristic Black-Dragon Star-Visor Tech Hairband Crest (R=80.5/135mm, 3 MW_66 bridges)."""
    parts: list[mf.Manifold] = []
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 19)
    ys = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 6.8 - 1.4 * np.abs(xs / half_w)
    # Sleek armored twin-rail sci-fi brow band
    parts.append(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw]),
            np.column_stack([xs, ys + hw]),
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.8),
            n_s=96, n_u=22, z_base=-0.5, name="nj_visor_band",
        )
    )
    # Central forward-angled sci-fi translucent-look painted forehead visor shield!
    vis_pts = _subdivide_polygon(np.array([
        [0.0, 26.5], [24.0, 22.0], [31.0, 10.0], [19.0, -3.5], [0.0, -8.5],
        [-19.0, -3.5], [-31.0, 10.0], [-24.0, 22.0],
    ], dtype=np.float64), max_edge=3.0)
    vis_base = _beveled_poly(vis_pts, z_thick=7.4, bevel=1.5, z_base=0.0, bot_bevel=0.0, name="nj_visor_shield")
    vis_in = _offset_polygon_inward(vis_pts, 4.4)
    vis_bay = _beveled_poly(vis_in, z_thick=2.2, bevel=0.5, z_base=5.8, bot_bevel=0.0, name="nj_visor_bay")
    parts.append(vis_base - vis_bay)
    # Raised neon-style chevron HUD bar + center faceted cyber star inside visor shield
    parts.append(make_radial_star_mm(0.0, 9.5, 5, 10.5, 10.5, 4.4, z_base=4.8, z_skirt=6.2, z_valley=7.6, z_apex=9.8, phase_deg=90.0))

    # Dramatic twin swept angular cyber-dragon wing antennae fins flaring up & outward (+X mirrored L/R)!
    fin1_L = [(24.0, 12.0), (44.0, 32.0), (64.0, 54.0), (79.0, 64.0)]
    fin1_R = [(36.0, 6.0), (56.0, 22.0), (74.0, 42.0), (83.0, 56.0)]
    fin1_r = build_sculpted_ribbon_mm(
        fin1_L, fin1_R,
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=1.8, z_peak_fn=lambda s: 7.4 - 2.2 * s, ridge_u=0.35),
        n_s=48, n_u=20, z_base=-0.5, min_tip_w_mm=1.6, name="nj_fin1_r",
    )
    # Secondary lower swept aero-fin blade
    fin2_L = [(46.0, 7.0), (65.0, 19.0), (82.0, 30.0)]
    fin2_R = [(54.0, 0.0), (72.0, 10.0), (86.0, 22.0)]
    fin2_r = build_sculpted_ribbon_mm(
        fin2_L, fin2_R,
        prof_acanthus_blade(z_foot_L=1.8, z_foot_R=1.8, z_peak_fn=lambda s: 6.4 - 1.8 * s, ridge_u=0.38),
        n_s=36, n_u=16, z_base=-0.5, min_tip_w_mm=1.5, name="nj_fin2_r",
    )
    # Flanking Union Star emitter pods + hex bolts at wing roots
    pod_r = make_radial_star_mm(44.0, 13.0, 5, 11.0, 11.0, 4.6, z_base=0.0, z_skirt=3.2, z_valley=6.4, z_apex=9.2, phase_deg=90.0)
    bolt_r = _hex_bolt_boss(62.0, 6.5, 2.8, 2.0, 7.6)
    parts.append(mirror_x_union(fin1_r + fin2_r + pod_r + bolt_r))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    xb = 49.0
    yb = 10.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 10.0, 10.4, 2.6, 8.8, "y"),
        (-xb, yb, 10.4, 2.6, 8.8, "y"),
        (xb, yb, 10.4, 2.6, 8.8, "y"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c006_h02_union_star_wing_chest_clasp() -> mf.Manifold:
    """C006 H02: Eagle Union 5-Point Star-Wing Mecha Chest Clasp (flat Z=0, brooch + twin magnets)."""
    parts: list[mf.Manifold] = []
    # Sleek angular swept mecha-wing armor blades (+X mirrored L/R)
    wing_r = _sculpt_swept_feather_wing_right(span_x=41.0, rise_y=21.0, n_feathers=4, angular=True, z_base=0.0, z_peak=8.0, x_root=11.0, y_root=0.0)
    # Recessed panel armor gusset & hex bolts on wings
    gus_r = _chamfered_box(34.0, 18.0, 5.4, bevel=1.0, cx=24.0, cy=0.0, z0=0.0)
    bolts_r = _hex_bolt_boss(28.0, 5.5, 2.4, 3.0, 8.4) + _hex_bolt_boss(28.0, -5.5, 2.4, 3.0, 8.4)
    parts.append(mirror_x_union(wing_r + gus_r + bolts_r))

    # Chamfered hexagonal battleship reactor hub + proud 5-point Union Star centerpiece
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    hx = np.column_stack([24.5 * np.cos(ang6), 25.5 * np.sin(ang6)])
    parts.append(_beveled_poly(hx, z_thick=7.4, bevel=1.5, z_base=0.0, bot_bevel=0.0, name="nj_chest_hex"))
    # Recessed glowing-paint star halo moat
    moat = mf.Manifold.cylinder(2.4, 17.5, 18.5, circular_segments=48).translate([0.0, 0.0, 5.8])
    parts[-1] = parts[-1] - moat
    parts.append(make_radial_star_mm(0.0, 0.0, 5, 22.0, 22.0, 9.2, z_base=4.2, z_skirt=6.0, z_valley=8.4, z_apex=11.6, phase_deg=90.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 4.6, z_base=6.0, z_girdle=9.8, z_apex=12.4))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85)
    solid = apply_magnet_pocket(solid, cx=-22.0, cy=0.0, dia=8.2, depth=2.1)
    solid = apply_magnet_pocket(solid, cx=22.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c006_h03_scifi_naval_hip_belt_buckle() -> mf.Manifold:
    """C006 H03: Curved Swept Black-Dragon Gull-Wing Star Waist Clasp (146x70mm stealth mecha wing silhouette)."""
    parts: list[mf.Manifold] = []
    # Dramatic stealth-fighter gull-wing cyber-dragon waist blades sweeping sharply up & outward to x=±78mm!
    w1_L = [(14.0, 14.0), (44.0, 30.0), (78.0, 44.0)]
    w1_R = [(14.0, -4.0), (46.0, 9.0), (72.0, 30.0)]
    wing1_r = build_sculpted_ribbon_mm(
        w1_L, w1_R,
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.0, z_peak_fn=lambda s: 8.8 - 2.6 * s, ridge_u=0.36),
        n_s=44, n_u=20, z_base=-0.4, min_tip_w_mm=1.8, name="nj_wb_wing1",
    )
    # Lower counter-swept cyber stabilizer blade
    w2_L = [(16.0, -4.0), (44.0, -8.0), (68.0, -18.0)]
    w2_R = [(14.0, -16.0), (38.0, -22.0), (60.0, -30.0)]
    wing2_r = build_sculpted_ribbon_mm(
        w2_L, w2_R,
        prof_acanthus_blade(z_foot_L=2.0, z_foot_R=2.0, z_peak_fn=lambda s: 7.6 - 2.2 * s, ridge_u=0.40),
        n_s=36, n_u=18, z_base=-0.4, min_tip_w_mm=1.8, name="nj_wb_wing2",
    )
    # Reinforced angular wing-root armor block (supports 32mm strap bridge cleanly!) + recessed glow groove + hex bolts
    root_r = _chamfered_box(18.0, 38.0, 7.2, bevel=1.2, cx=32.0, cy=0.0, z0=0.0)
    groove_r = _chamfered_box(22.0, 3.8, 2.2, bevel=0.4, cx=0.0, cy=0.0, z0=6.2).rotate([0.0, 0.0, 22.0]).translate([44.0, 14.0, 0.0])
    bolts_r = _hex_bolt_boss(34.0, 12.0, 2.4, 4.0, 9.2) + _hex_bolt_boss(34.0, -12.0, 2.4, 4.0, 9.2)
    parts.append(mirror_x_union(((wing1_r + wing2_r + root_r) - groove_r) + bolts_r))

    # Central stepped octagonal sci-fi reactor bezel + downward dorsal tail-fin spear (y=-34..+26) + proud 5-pt Star!
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    o_c = np.column_stack([22.0 * np.cos(ang8), 22.0 * np.sin(ang8)])
    i_c = np.column_stack([15.5 * np.cos(ang8), 15.5 * np.sin(ang8)])
    def _sub_oct(poly, n_sub=4):
        out = []
        for i in range(len(poly)):
            p0, p1 = poly[i], poly[(i + 1) % len(poly)]
            for k in range(n_sub):
                t = k / float(n_sub)
                out.append(p0 * (1.0 - t) + p1 * t)
        return np.asarray(out, dtype=np.float64)
    parts.append(_beveled_poly(o_c, z_thick=7.6, bevel=1.5, z_base=0.0, bot_bevel=0.0, name="nj_wb_core"))
    parts.append(build_closed_ring_ribbon_mm(_sub_oct(i_c, 4), _sub_oct(o_c * 1.015, 4), prof_concave_fluted_band(z_foot=2.4, z_rim_in=9.2, z_rim_out=9.6, z_floor=7.6), n_u=16, z_base=-0.4, name="nj_wb_core_rim"))
    # Sharp downward cyber dragon tail-spear finial
    parts.append(make_faceted_diamond_gem_mm(0.0, -24.0, 8.5, 14.0, z_base=0.0, z_girdle=6.4, z_apex=9.8))
    parts.append(make_radial_star_mm(0.0, 0.0, 5, 17.5, 17.5, 7.2, z_base=4.2, z_skirt=7.2, z_valley=9.0, z_apex=12.0, phase_deg=90.0))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-32.0, 0.0, 33.0, 3.6, 10.0, "x"),
        (32.0, 0.0, 33.0, 3.6, 10.0, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=138.0, r_vert=None, bridges=bridges, max_edge_mm=2.2)


def build_c006_h04_black_dragon_cyber_armband_crest() -> mf.Manifold:
    """C006 H04: Deep Dual-Ring Futuristic Forearm Thruster Cuff (open split twin rings, tight R=46mm wrap!)."""
    parts: list[mf.Manifold] = []
    # Twin parallel swept armored cyber-cuff bands separated by a wide 26mm pierced open window!
    xs = np.linspace(-58.0, 58.0, 17)
    hw_ring = 8.4 - 1.6 * np.abs(xs / 58.0)
    for y_ring in (-23.0, 23.0):
        y_arch = y_ring + (3.0 if y_ring > 0 else -3.0) * np.cos(0.5 * math.pi * xs / 58.0)
        parts.append(
            build_sculpted_ribbon_mm(
                np.column_stack([xs, y_arch - hw_ring]),
                np.column_stack([xs, y_arch + hw_ring]),
                prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.6),
                n_s=64, n_u=20, z_base=-0.4, name=f"nj_cuff_ring_{int(y_ring)}",
            )
        )
    # Angled side thruster intake struts tying upper & lower cuff rings at x=±34 & x=±52!
    strut_r = union_all([
        _beveled_bar_2d((34.0, -25.0), (40.0, 25.0), width=7.4, z_thick=6.8, bevel=1.1),
        _beveled_bar_2d((53.0, -22.0), (53.0, 22.0), width=7.2, z_thick=6.4, bevel=1.0),
        _hex_bolt_boss(37.0, 0.0, 2.8, 3.0, 8.2),
        _hex_bolt_boss(53.0, 23.0, 2.4, 3.0, 8.4),
        _hex_bolt_boss(53.0, -23.0, 2.4, 3.0, 8.4),
    ])
    parts.append(mirror_x_union(strut_r))

    # Central elevated sci-fi glowing-core thruster pylon bridging both rings vertically + proud 5-pt Union Star!
    pylon_pts = np.array([
        [0.0, 36.0], [16.5, 28.0], [20.0, 0.0], [16.5, -28.0], [0.0, -36.0],
        [-16.5, -28.0], [-20.0, 0.0], [-16.5, 28.0],
    ], dtype=np.float64)
    pylon = _beveled_poly(_subdivide_polygon(pylon_pts, 3.5), z_thick=8.6, bevel=1.6, z_base=0.0, bot_bevel=0.0, name="nj_cuff_pylon")
    vent_t = _chamfered_box(16.0, 4.2, 2.4, bevel=0.45, cx=0.0, cy=21.5, z0=6.8)
    vent_b = _chamfered_box(16.0, 4.2, 2.4, bevel=0.45, cx=0.0, cy=-21.5, z0=6.8)
    parts.append(pylon - vent_t - vent_b)
    parts.append(make_radial_star_mm(0.0, 0.0, 5, 15.5, 15.5, 6.4, z_base=4.5, z_skirt=7.8, z_valley=9.6, z_apex=12.4, phase_deg=90.0))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    # Tight ergonomic forearm cylinder wrap (r_horiz=46mm -> dramatic deep semi-cylindrical cuff!)
    bridges = [
        (-53.0, 0.0, 22.0, 3.2, 9.0, "x"),
        (53.0, 0.0, 22.0, 3.2, 9.0, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=46.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def build_c006_p01_union_star_coat_pin() -> mf.Manifold:
    """C006 P01: Hexagonal Tech-Bezel Union Star Coat Pin with paint moat & Ø6.2mm magnet."""
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    hx = np.column_stack([15.5 * np.cos(ang6), 15.5 * np.sin(ang6)])
    base = _beveled_poly(hx, z_thick=5.8, bevel=1.2, z_base=0.0, bot_bevel=0.25, name="nj_pin_base")
    cut = mf.Manifold.cylinder(2.0, 11.2, 11.8, circular_segments=36).translate([0.0, 0.0, 4.4])
    star = make_radial_star_mm(0.0, 0.0, 5, 11.0, 11.0, 4.5, z_base=3.2, z_skirt=4.6, z_valley=5.8, z_apex=7.6, phase_deg=90.0)
    solid = clip_flat_back((base - cut) + star, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground(solid)


def build_c006_p02_suit_conduit_clip() -> mf.Manifold:
    """C006 P02: Angled Bodysuit Neon-Channel Conduit Trim Clip with hex rivets & twin stitch tunnels."""
    pts = np.array([[-19.0, -6.5], [-14.0, -9.0], [14.0, -9.0], [19.0, -6.5], [19.0, 6.5], [14.0, 9.0], [-14.0, 9.0], [-19.0, 6.5]], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=5.4, bevel=1.0, z_base=0.0, bot_bevel=0.2, name="nj_clip_base")
    chan = _chamfered_box(24.0, 4.2, 2.0, bevel=0.45, cx=0.0, cy=0.0, z0=4.2)
    bolts = mirror_x_union(_hex_bolt_boss(14.5, 0.0, 2.0, 3.0, 6.0))
    solid = clip_flat_back((base - chan) + bolts, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=-10.0, cy=0.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    solid = apply_recessed_stitch_tunnel(solid, cx=10.0, cy=0.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground(solid)


def build_c006_p03_boot_heel_fin_stabilizer() -> mf.Manifold:
    """C006 P03: Swept Cyber-Dragon Boot Heel Aero-Fin Stabilizer with thruster louvers & magnet bay."""
    # Asymmetric swept aero-fin silhouette (base edge on -X, swept wingtip pointing +X/+Y)
    L_f = [(-18.0, -24.0), (-8.0, -14.0), (8.0, 4.0), (20.0, 24.0)]
    R_f = [(-18.0, 14.0), (-2.0, 20.0), (14.0, 26.0), (22.0, 30.0)]
    fin = build_sculpted_ribbon_mm(
        L_f, R_f,
        prof_acanthus_blade(z_foot_L=2.2, z_foot_R=2.0, z_peak_fn=lambda s: 8.6 - 3.0 * s, ridge_u=0.35),
        n_s=44, n_u=22, z_base=-0.5, min_tip_w_mm=1.8, name="nj_heel_fin",
    )
    # Recessed aerodynamic vents + mounting flange hex bolts (rotate locally BEFORE translating!)
    vents = union_all([_chamfered_box(12.0, 2.6, 2.6, bevel=0.4, cx=0.0, cy=0.0, z0=5.6).rotate([0.0, 0.0, 34.0]).translate([-4.0 + 3.5 * i, -8.0 + 8.0 * i, 0.0]) for i in range(3)])
    bolts = _hex_bolt_boss(-12.5, -10.0, 2.4, 3.0, 8.2) + _hex_bolt_boss(-12.5, 6.0, 2.4, 3.0, 8.2)
    solid = clip_flat_back((fin - vents) + bolts, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=-10.0, cy=-2.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c006_p04_battleship_collar_tech_buckle() -> mf.Manifold:
    """C006 P04: Chamfered Hexagonal Collar Tech Strap Clasp with recessed star bar & Ø8.2mm magnet."""
    pts = np.array([[-24.0, -10.5], [-17.0, -15.0], [17.0, -15.0], [24.0, -10.5], [24.0, 10.5], [17.0, 15.0], [-17.0, 15.0], [-24.0, 10.5]], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=6.2, bevel=1.2, z_base=0.0, bot_bevel=0.25, name="nj_col_bkl")
    bay = _chamfered_box(32.0, 16.0, 2.2, bevel=0.5, cx=0.0, cy=0.0, z0=4.8)
    star = make_radial_star_mm(0.0, 0.0, 5, 8.8, 8.8, 3.8, z_base=3.0, z_skirt=5.0, z_valley=6.4, z_apex=8.2, phase_deg=90.0)
    bolts = mirror_x_union(_hex_bolt_boss(18.5, 0.0, 2.2, 3.0, 7.0))
    solid = clip_flat_back((base - bay) + star + bolts, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def build_c006_p05_black_dragon_rank_shield() -> mf.Manifold:
    """C006 P05: Angular Cyber Black-Dragon Shoulder Rank Shield Patch with 5-pt Union Star & Ø8.2mm magnet."""
    pts = np.array([
        [0.0, 26.0], [26.0, 18.0], [28.0, -4.0], [18.0, -22.0], [0.0, -28.0],
        [-18.0, -22.0], [-28.0, -4.0], [-26.0, 18.0],
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=6.4, bevel=1.4, z_base=0.0, bot_bevel=0.25, name="nj_rsh_base")
    star = make_radial_star_mm(0.0, 0.0, 5, 16.0, 16.0, 6.6, z_base=3.0, z_skirt=6.2, z_valley=8.0, z_apex=10.6, phase_deg=90.0)
    bolts = union_all([_hex_bolt_boss(sx * 19.0, 12.0, 2.2, 3.5, 7.6) for sx in (-1.0, 1.0)])
    solid = clip_flat_back(base + star + bolts, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def build_c006_p06_union_coat_epaulet_bar() -> mf.Manifold:
    """C006 P06: Chamfered Eagle Union Coat Epaulet Twin-Star Tech Bar with Ø8.2mm magnet pocket."""
    pts = np.array([[-28.0, -10.0], [-22.0, -14.5], [22.0, -14.5], [28.0, -10.0], [28.0, 10.0], [22.0, 14.5], [-22.0, 14.5], [-28.0, 10.0]], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=6.0, bevel=1.2, z_base=0.0, bot_bevel=0.25, name="nj_epbar_base")
    s1 = make_radial_star_mm(-11.5, 0.0, 5, 8.8, 8.8, 3.8, z_base=3.0, z_skirt=5.6, z_valley=7.0, z_apex=8.8, phase_deg=90.0)
    s2 = make_radial_star_mm(11.5, 0.0, 5, 8.8, 8.8, 3.8, z_base=3.0, z_skirt=5.6, z_valley=7.0, z_apex=8.8, phase_deg=90.0)
    bar = _chamfered_box(6.0, 20.0, 2.2, bevel=0.4, cx=0.0, cy=0.0, z0=5.2)
    solid = clip_flat_back(base + s1 + s2 + bar, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


# ===========================================================================
# 8. C007 — IJN Taihou & IJN Shinano (Sakura Empire — Default Kimono/Oiran)
# ===========================================================================
def build_c007_h01_grand_gold_folding_fan_hairpin() -> mf.Manifold:
    """C007 H01: Curved Sakura Empire Grand Gold Pleated Folding-Fan Hairpin (R=88/150mm, 2 MW_66 bridges)."""
    parts: list[mf.Manifold] = []
    # 11 sculpted radial accordion-pleated fan ribs fanning from -62 deg to +62 deg around bottom pivot (0, -24)!
    r_in, r_out = 18.0, 74.0
    cy_piv = -22.0
    n_ribs = 11
    angs = np.linspace(math.radians(28.0), math.radians(152.0), n_ribs)
    # Solid sculpted pleated fan web spanning 28..152 deg with dramatic undulating accordion Z-pleats!
    arc_n = 72
    th_arr = np.linspace(math.radians(28.0), math.radians(152.0), arc_n)
    fan_L = np.column_stack([r_in * np.cos(th_arr), cy_piv + r_in * np.sin(th_arr)])
    fan_R = np.column_stack([r_out * np.cos(th_arr), cy_piv + r_out * np.sin(th_arr)])

    def _fan_pleat_prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
        # 10 crisp radial accordion fan pleats along s + raised gilt outer rim lip near u->1!
        pleat_wave = 0.5 + 0.5 * math.cos(s * 10.0 * 2.0 * math.pi)
        rim_lip = 1.6 * np.exp(-np.power((u - 0.94) / 0.06, 2.0))
        inner_collar = 1.2 * np.exp(-np.power(u / 0.14, 2.0))
        h_pleat = 4.2 + 2.4 * pleat_wave * (0.35 + 0.65 * u)
        return np.maximum(2.0, h_pleat + rim_lip + inner_collar)

    parts.append(
        build_sculpted_ribbon_mm(
            fan_L, fan_R, _fan_pleat_prof, n_s=88, n_u=24, z_base=-0.5, name="tai_fan_pleats"
        )
    )
    # Guard sticks flanking outer left & right fan borders + pivot collar boss
    for deg in (28.0, 152.0):
        rad = math.radians(deg)
        parts.append(_beveled_bar_2d((0.0, cy_piv), (r_out * math.cos(rad), cy_piv + r_out * math.sin(rad)), width=6.4, z_thick=7.4, bevel=1.1))
    parts.append(make_domed_bead_mm(0.0, cy_piv + 4.0, 11.5, 11.5, z_base=0.0, z_foot=4.5, z_peak=9.2, n_ang=32, n_rad=10))
    # 3 lush sculpted 5-petal Sakura blossoms cascading across the unfolded golden fan!
    parts.append(_sculpt_sakura_blossom(dia_mm=28.0, z_base=3.0, z_peak=9.6, rot_deg=12.0).translate([0.0, 26.0, 0.0]))
    parts.append(_sculpt_sakura_blossom(dia_mm=21.0, z_base=3.0, z_peak=9.0, rot_deg=-18.0).translate([-26.0, 18.0, 0.0]))
    parts.append(_sculpt_sakura_blossom(dia_mm=21.0, z_base=3.0, z_peak=9.0, rot_deg=24.0).translate([26.0, 18.0, 0.0]))
    # Gilt pearl beads along scalloped upper fan edge
    for th in np.linspace(math.radians(34.0), math.radians(146.0), 11):
        parts.append(make_domed_bead_mm((r_out + 1.5) * math.cos(th), cy_piv + (r_out + 1.5) * math.sin(th), 2.8, 2.8, z_base=0.0, z_foot=4.6, z_peak=8.0, n_ang=18, n_rad=6))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-24.0, 20.0, 10.4, 2.6, 9.0, "y"),
        (24.0, 20.0, 10.4, 2.6, 9.0, "y"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=88.0, r_vert=150.0, bridges=bridges, max_edge_mm=2.2)


def build_c007_h02_shinano_moon_butterfly_obi_medallion() -> mf.Manifold:
    """C007 H02: Shinano Crescent-Moon & Sculpted Swallowtail Butterfly Obi Medallion (brooch + magnet)."""
    parts: list[mf.Manifold] = []
    # Sweeping faceted golden crescent moon cradling the butterfly from below & right/left!
    ang_m = np.linspace(math.radians(-128.0), math.radians(128.0), 15)
    r_m = 36.5
    L_m, R_m = [], []
    for a in ang_m:
        s = abs(a) / math.radians(128.0)
        hw = 7.4 * (1.0 - 0.80 * (s ** 1.45)) + 1.1
        th = -0.5 * math.pi + a
        ca, sa = math.cos(th), math.sin(th)
        L_m.append([(r_m - hw) * ca, (r_m - hw) * sa])
        R_m.append([(r_m + hw) * ca, (r_m + hw) * sa])
    parts.append(
        build_sculpted_ribbon_mm(
            L_m, R_m,
            prof_baroque_keel(z_foot=2.0, z_peak_fn=lambda s: 6.4 + 3.2 * math.sin(s * math.pi), sharpness=0.68),
            n_s=72, n_u=24, z_base=-0.5, min_tip_w_mm=1.4, name="shin_crescent",
        )
    )
    # Sculpted symmetrical Dream-Carrier Sakura Butterfly (forewing + swallowtail hindwing on +X, mirrored L/R!)
    fw_L = [(1.5, 4.0), (14.0, 22.0), (30.0, 28.0), (36.0, 14.0)]
    fw_R = [(2.5, -2.0), (16.0, 2.0), (28.0, 4.0), (34.0, 4.0)]
    fw_r = build_sculpted_ribbon_mm(
        fw_L, fw_R,
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=8.2, z_rim_out=8.8, z_floor=6.0),
        n_s=44, n_u=22, z_base=-0.5, name="shin_bf_fw",
    )
    hw_L = [(2.0, -3.0), (14.0, -6.0), (24.0, -16.0), (20.0, -30.0)]
    hw_R = [(1.5, -14.0), (8.0, -22.0), (14.0, -30.0), (14.0, -35.0)]
    hw_r = build_sculpted_ribbon_mm(
        hw_L, hw_R,
        prof_baroque_keel(z_foot=1.8, z_peak_fn=7.8, sharpness=0.52),
        n_s=40, n_u=20, z_base=-0.5, name="shin_bf_hw",
    )
    # Wing-eye faceted jewels & cloud-scroll bridge tying butterfly to crescent moon!
    eye_r = make_faceted_diamond_gem_mm(22.0, 13.5, 4.4, 5.6, z_base=4.0, z_girdle=7.8, z_apex=10.4, rot_deg=-25.0)
    tie_r = _beveled_bar_2d((22.0, -18.0), (30.0, -22.0), width=5.0, z_thick=5.6, bevel=0.8)
    parts.append(mirror_x_union(fw_r + hw_r + eye_r + tie_r))

    # Central sculpted butterfly thorax body + sapphire cabochon + bottom silk-tassel eyelet
    parts.append(make_domed_bead_mm(0.0, 4.0, 4.6, 13.5, z_base=0.0, z_foot=5.8, z_peak=10.6, n_ang=28, n_rad=10))
    parts.append(make_domed_bead_mm(0.0, 19.5, 3.6, 3.6, z_base=0.0, z_foot=5.2, z_peak=9.2, n_ang=20, n_rad=7))
    parts.append(_beveled_bar_2d((0.0, -6.0), (0.0, -35.0), width=6.4, z_thick=6.0, bevel=0.85))
    parts.append(make_jump_ring_eyelet(0.0, -43.5, outer_r=6.2, hole_r=3.0, z_base=0.0, z_top=6.0, bevel=0.9, n_seg=36))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=2.0, length=32.5, width=5.6, depth=1.85)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-12.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c007_h03_taihou_phoenix_kanzashi_comb() -> mf.Manifold:
    """C007 H03: Curved Taihou Imperial Phoenix-Crest Ornate Kanzashi Comb (R=84/145mm, 2 hair bridges)."""
    parts: list[mf.Manifold] = []
    # Arched lacquer kushi comb spine spanning X in [-56, +56]
    xs = np.linspace(-56.0, 56.0, 15)
    ys = 12.0 * np.cos(0.5 * math.pi * xs / 56.0)
    hw = 8.2 - 1.6 * np.abs(xs / 56.0)
    parts.append(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw]),
            np.column_stack([xs, ys + hw]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.8),
            n_s=72, n_u=22, z_base=-0.5, name="tai_comb_arch",
        )
    )
    # 7 smooth rounded sturdy hair-comb teeth descending downward (-Y)
    for tx in np.linspace(-36.0, 36.0, 7):
        y_top = 12.0 * math.cos(0.5 * math.pi * tx / 56.0) - 4.0
        parts.append(
            build_sculpted_ribbon_mm(
                [(tx - 2.3, y_top), (tx - 1.9, y_top - 16.0), (tx - 1.1, y_top - 29.0)],
                [(tx + 2.3, y_top), (tx + 1.9, y_top - 16.0), (tx + 1.1, y_top - 29.0)],
                prof_baroque_keel(z_foot=1.6, z_peak_fn=4.8, sharpness=0.32),
                n_s=20, n_u=14, z_base=-0.4, min_tip_w_mm=1.8, name="tai_tooth",
            )
        )
    # Dramatic symmetrical Ho-o Phoenix Flame-Plume Crest rising proudly above comb arch!
    phx_wing_r = _sculpt_swept_feather_wing_right(span_x=48.0, rise_y=28.0, n_feathers=5, angular=False, z_base=0.0, z_peak=8.2, x_root=6.0, y_root=18.0)
    # Side birabira dangling charm eyelets at comb corners
    eye_r = make_jump_ring_eyelet(56.0, -2.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=5.4, bevel=0.8, n_seg=28)
    parts.append(mirror_x_union(phx_wing_r + eye_r))
    # Central Imperial Phoenix Sunburst Jewel Medallion!
    parts.append(make_radial_star_mm(0.0, 26.0, 8, 16.5, 11.5, 6.2, z_base=0.0, z_skirt=2.4, z_valley=6.4, z_apex=9.8))
    parts.append(make_faceted_diamond_gem_mm(0.0, 26.0, 5.4, 7.2, z_base=4.2, z_girdle=8.2, z_apex=11.4))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-28.0, 10.0, 10.4, 2.6, 8.6, "y"),
        (28.0, 10.0, 10.4, 2.6, 8.6, "y"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=84.0, r_vert=145.0, bridges=bridges, max_edge_mm=2.2)


def build_c007_p01_sakura_blossom_hairpin() -> mf.Manifold:
    """C007 P01: Sculpted 5-Petal Notched Sakura Blossom Hairpin with flush MW_66 hair-clip slot."""
    solid = _sculpt_sakura_blossom(dia_mm=38.0, z_base=0.0, z_peak=7.0, rot_deg=0.0)
    solid = _apply_hair_clip_slot(solid, cx=0.0, cy=0.0, wide=False)
    return _ground(solid)


def build_c007_p02_silk_tassel_clasp() -> mf.Manifold:
    """C007 P02: Fluted Imperial Suzugane Tassel Cap Clasp with top & bottom jump-ring eyelets."""
    s_c = np.array([0.0, 0.30, 0.65, 1.0])
    hw = np.array([5.5, 9.2, 11.2, 12.0])
    ys = np.array([12.0, 4.0, -4.0, -12.0])
    cap = build_sculpted_ribbon_mm(
        np.column_stack([-hw, ys]), np.column_stack([hw, ys]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 6.4 + 0.5 * math.sin(s * 6.0 * math.pi), sharpness=0.40),
        n_s=36, n_u=20, z_base=-0.4, name="tai_tassel_cap",
    )
    e_top = make_jump_ring_eyelet(0.0, 15.8, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=5.2, bevel=0.75, n_seg=28)
    e_bot = make_jump_ring_eyelet(0.0, -15.8, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=5.2, bevel=0.75, n_seg=28)
    blos = _sculpt_sakura_blossom(dia_mm=16.0, z_base=3.0, z_peak=7.6).translate([0.0, -1.0, 0.0])
    solid = clip_flat_back(cap + e_top + e_bot + blos, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=-1.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground(solid)


def build_c007_p03_obi_cord_ring() -> mf.Manifold:
    """C007 P03: Sculpted Oval Obidome Sash Cord Ring with twin carved Sakura bosses."""
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    o_r = np.column_stack([18.5 * np.cos(ang), 14.0 * np.sin(ang)])
    i_r = np.column_stack([11.2 * np.cos(ang), 7.6 * np.sin(ang)])
    ring = build_closed_ring_ribbon_mm(
        i_r, o_r, prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.2, z_rim_out=7.6, z_floor=5.8),
        n_u=20, z_base=-0.4, name="shin_obi_ring",
    )
    fl_r = _sculpt_sakura_blossom(dia_mm=13.5, z_base=2.5, z_peak=8.6).translate([14.8, 0.0, 0.0])
    return _ground(clip_flat_back(ring + mirror_x_union(fl_r), z_min=0.0))


# ===========================================================================
# 9. C008 — IJN Atago & IJN Takao (Sakura Empire — Default Naval Officer)
# ===========================================================================
def build_c008_h01_sakura_cap_chrysanthemum_anchor_crest() -> mf.Manifold:
    """C008 H01: Curved Sakura Naval Officer Cap Chrysanthemum-Anchor Crest with Sakura Wreath (R=84/142mm)."""
    parts: list[mf.Manifold] = []
    # Curved circular-oval Sakura-leaf & blossom naval officer wreath (mirrored L/R)
    th_w = np.linspace(math.radians(-78.0), math.radians(78.0), 11)
    w_in, w_out = [], []
    for th in th_w:
        rx, ry = 35.5, 25.5
        hw = 4.6 - 1.2 * (abs(th) / math.radians(78.0))
        ca, sa = math.cos(th), math.sin(th)
        w_in.append([(rx - hw) * ca, (ry - hw) * sa])
        w_out.append([(rx + hw) * ca, (ry + hw) * sa])
    wreath_r = build_sculpted_ribbon_mm(
        w_in, w_out, prof_baroque_keel(z_foot=1.8, z_peak_fn=6.8, sharpness=0.52),
        n_s=48, n_u=18, z_base=-0.5, name="ata_wreath_r",
    )
    leaf_u = build_laurel_leaf_blade(length_mm=15.0, width_mm=6.6, z_peak=5.6)
    wr_dec: list[mf.Manifold] = [wreath_r]
    for deg in (-55.0, -18.0, 20.0, 56.0):
        rad = math.radians(deg)
        lx, ly = 35.5 * math.cos(rad), 25.5 * math.sin(rad)
        wr_dec.append(leaf_u.rotate([0.0, 0.0, deg - 22.0]).translate([lx, ly, 1.5]))
    # Sculpted Sakura blossoms tucked into left & right wreath flanks
    wr_dec.append(_sculpt_sakura_blossom(dia_mm=18.5, z_base=1.8, z_peak=8.2).translate([35.0, 0.0, 0.0]))
    parts.append(mirror_x_union(union_all(wr_dec)))

    # Solid oval dark-navy backing field bridging wreath & central emblem for hidden bridges
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    back = np.column_stack([32.0 * np.cos(ang), 23.0 * np.sin(ang)])
    parts.append(_beveled_poly(back, z_thick=5.2, bevel=1.0, z_base=0.0, bot_bevel=0.0, name="ata_cap_back"))
    # Bold fouled Sakura Admiralty Anchor + 16-petal Imperial Chrysanthemum Rosette centerpiece!
    parts.append(_sculpt_naval_anchor(height_mm=56.0, z_base=0.0, z_peak=8.0, with_rope=True))
    parts.append(_sculpt_chrysanthemum_rosette(dia_mm=28.0, n_petals=16, z_base=3.0, z_peak=9.8))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-22.0, 0.0, 10.4, 2.6, 9.0, "y"),
        (22.0, 0.0, 10.4, 2.6, 9.0, "y"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=84.0, r_vert=142.0, bridges=bridges, max_edge_mm=2.0)


def build_c008_h02_sakura_officer_shoulder_epaulet() -> mf.Manifold:
    """C008 H02: Swept Curved Sakura-Blossom & Katana-Tassel Tapered Naval Shoulder Board (notched petal tip!)."""
    parts: list[mf.Manifold] = []
    # Dramatic swept crescent-arched Sakura officer collar strap (curves +16mm upward in Y-planform, tapers sharply at notched petal tip!)
    xs = np.linspace(-62.0, 56.0, 15)
    # Graceful S-arch curvature along Y so planform is totally distinct from Enterprise's straight rectangular board!
    yc = 15.0 * np.cos(0.5 * math.pi * (xs + 4.0) / 64.0) - 4.0
    # Tapers from notched petal collar tip at x=-62 up to wide sculpted shoulder-mantle flare at x=+56!
    hw = 9.5 + 11.5 * ((xs + 62.0) / 118.0) ** 1.15
    strap_L = np.column_stack([xs, yc - hw])
    strap_R = np.column_stack([xs, yc + hw])
    strap = build_sculpted_ribbon_mm(
        strap_L, strap_R,
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.8),
        n_s=72, n_u=24, z_base=-0.4, name="ata_swept_strap",
    )
    # Notched Sakura-petal V-cleft carved cleanly into the tapered inboard collar tip (x=-62)!
    cleft_cut = mf.Manifold.cylinder(14.0, 5.2, 5.2, circular_segments=20).translate([-63.5, float(yc[0]), -1.0])
    parts.append(strap - cleft_cut)

    # Sweeping outboard katana-cord tassel wings curving gracefully down (-Y to -34mm!) from shoulder edge (+X)!
    for dx_off, y_drop, ang_t in [(36.0, -28.0, -14.0), (50.0, -32.0, -26.0)]:
        tL = [(dx_off - 4.5, -8.0), (dx_off - 2.0, -19.0), (dx_off + 2.0, y_drop)]
        tR = [(dx_off + 4.5, -8.0), (dx_off + 6.5, -18.0), (dx_off + 9.0, y_drop + 3.0)]
        parts.append(
            build_sculpted_ribbon_mm(
                tL, tR,
                prof_baroque_keel(z_foot=1.8, z_peak_fn=lambda s: 6.8 + 0.6 * math.sin(s * 8.0 * math.pi), sharpness=0.45),
                n_s=32, n_u=16, z_base=-0.4, min_tip_w_mm=1.8, name="ata_tassel",
            )
        )
    # Suspended gold tassel bell-bead tips + outboard knot collar
    parts.append(make_domed_bead_mm(41.5, -27.5, 4.2, 5.4, z_base=0.0, z_foot=4.2, z_peak=7.8, n_ang=20, n_rad=7))
    parts.append(make_domed_bead_mm(55.5, -30.5, 4.4, 5.6, z_base=0.0, z_foot=4.2, z_peak=7.8, n_ang=20, n_rad=7))

    # 3 proud sculpted 5-petal Sakura rank blossoms curving along the arched spine + outboard Imperial Chrysanthemum!
    for idx_b, xb in enumerate((-28.0, -4.0, 20.0)):
        yb = 15.0 * math.cos(0.5 * math.pi * (xb + 4.0) / 64.0) - 4.0
        parts.append(_sculpt_sakura_blossom(dia_mm=17.5 + 1.5 * idx_b, z_base=2.2, z_peak=9.6, rot_deg=idx_b * 18.0).translate([xb, yb, 0.0]))
    parts.append(_sculpt_chrysanthemum_rosette(dia_mm=24.0, n_petals=16, z_base=2.2, z_peak=10.2).translate([46.0, -2.0, 0.0]))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-22.0, 9.0, 14.0, 3.0, 9.5, "x"),
        (26.0, 7.0, 18.0, 3.2, 10.0, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=124.0, r_vert=180.0, bridges=bridges, max_edge_mm=2.2)


def build_c008_h03_katana_belt_hook_tsuba_medallion() -> mf.Manifold:
    """C008 H03: Quatrefoil Mokko-Gata Katana Tsuba Guard Medallion & Belt-Hanger Loop (belt slot + magnet)."""
    parts: list[mf.Manifold] = []
    # Quatrefoil Mokko-gata 4-lobed iron Japanese sword tsuba outline!
    ang = np.linspace(0.0, 2.0 * math.pi, 80, endpoint=False)
    lobe = 1.0 - 0.11 * np.cos(4.0 * ang)
    rx, ry = 35.5, 39.0
    o_t = np.column_stack([rx * lobe * np.cos(ang), ry * lobe * np.sin(ang)])
    i_t = np.column_stack([0.78 * rx * lobe * np.cos(ang), 0.78 * ry * lobe * np.sin(ang)])
    # Tsuba disc + proud beaded rim
    tsuba_body = _beveled_poly(o_t, z_thick=6.4, bevel=1.3, z_base=0.0, bot_bevel=0.0, name="tak_tsuba_disc")
    tsuba_rim = build_closed_ring_ribbon_mm(i_t, o_t, prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.8, z_floor=6.6), n_u=20, z_base=0.0, name="tak_tsuba_rim")
    # Pierce authentic twin crescent hitsu-ana (kogai/kozuka) openings flanking the central seppa-dai!
    hitsu_r = mf.Manifold.cylinder(12.0, 6.2, 10.5, circular_segments=28).scale([0.72, 1.45, 1.0]).translate([18.5, 0.0, -1.0])
    tsuba = (tsuba_body + tsuba_rim) - mirror_x_union(hitsu_r)
    parts.append(tsuba)

    # Central raised oval seppa-dai hilt collar & stylized diamond blade tang boss
    ang_s = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
    sep = np.column_stack([11.5 * np.cos(ang_s), 18.5 * np.sin(ang_s)])
    parts.append(_beveled_poly(sep, z_thick=8.6, bevel=1.3, z_base=0.0, bot_bevel=0.0, name="tak_seppadai"))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 11.5, z_base=5.0, z_girdle=8.4, z_apex=11.0))
    # Embossed Sakura blossoms at top & bottom tsuba quadrants
    parts.append(_sculpt_sakura_blossom(dia_mm=16.0, z_base=2.4, z_peak=9.2).translate([0.0, 24.0, 0.0]))
    parts.append(_sculpt_sakura_blossom(dia_mm=16.0, z_base=2.4, z_peak=9.2).translate([0.0, -24.0, 0.0]))
    # Top heavy chamfered belt-loop suspension hanger (28x6mm belt slot) + bottom sageo cord eyelet fused into Mokko rim!
    hanger = _chamfered_box(38.0, 16.5, 7.6, bevel=1.2, cx=0.0, cy=39.5, z0=0.0) - _beveled_slot_cutter(28.0, 6.2, 0.0, 7.8, flare=0.85, cx=0.0, cy=40.5)
    sageo_neck = _chamfered_box(10.0, 9.0, 6.6, bevel=0.9, cx=0.0, cy=-35.0, z0=0.0)
    sageo = make_jump_ring_eyelet(0.0, -40.0, outer_r=6.4, hole_r=3.2, z_base=0.0, z_top=6.6, bevel=0.95, n_seg=36)
    parts.extend([hanger, sageo_neck, sageo])

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c008_p01_sakura_coat_button() -> mf.Manifold:
    return _sculpt_domed_naval_button(dia_mm=22.0, z_thick=6.0, motif="sakura_anchor", n_rope_beads=18)


def build_c008_p02_officer_collar_rank_tab() -> mf.Manifold:
    """C008 P02: Chamfered Parallelogram Sakura Officer Collar Rank Tab with twin chevrons & Ø6.2mm magnet."""
    pts = np.array([[-21.0, -10.5], [16.0, -10.5], [21.0, 10.5], [-16.0, 10.5]], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=5.4, bevel=1.1, z_base=0.0, bot_bevel=0.25, name="ata_tab_base")
    bars = union_all([_chamfered_box(3.4, 15.0, 1.8, bevel=0.4, cx=0.0, cy=0.0, z0=4.6).rotate([0.0, 0.0, -14.0]).translate([xb, 0.0, 0.0]) for xb in (-10.0, -3.5)])
    sak = _sculpt_sakura_blossom(dia_mm=13.5, z_base=3.0, z_peak=6.8).translate([8.0, 0.0, 0.0])
    solid = clip_flat_back(base + bars + sak, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground(solid)


def build_c008_p03_naval_belt_keeper() -> mf.Manifold:
    """C008 P03: Fluted Brass Officer Belt-Keeper Plaque with central Sakura stud & twin stitch tunnels."""
    base = _chamfered_box(22.0, 42.0, 6.2, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    ribs = union_all([_chamfered_box(3.2, 36.0, 1.8, bevel=0.4, cx=rx, cy=0.0, z0=5.4) for rx in (-6.5, 6.5)])
    sak = _sculpt_sakura_blossom(dia_mm=14.0, z_base=3.5, z_peak=8.2)
    solid = clip_flat_back(base + ribs + sak, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=11.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=-11.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground(solid)


# ===========================================================================
# 10. C009 — KMS Bismarck & Hindenburg (Iron Blood Flagship Admiral Default)
# ===========================================================================
def build_c009_h01_flagship_eagle_cross_hat_crest() -> mf.Manifold:
    """C009 H01: Curved Iron Blood Grand Flagship 7-Feather Eagle-Cross Admiral Hat Crest (R=84/142mm)."""
    parts: list[mf.Manifold] = []
    # Towering 7-feather swept Iron Blood Flagship Eagle wings (dramatic 110mm wingspan!)
    wing_r = _sculpt_swept_feather_wing_right(span_x=48.0, rise_y=28.0, n_feathers=7, angular=True, z_base=0.0, z_peak=8.6, x_root=10.0, y_root=4.0)
    parts.append(mirror_x_union(wing_r))
    # Solid sculpted dorsal chest/wing bridge backing for hidden underside hat-clip bridges
    parts.append(_chamfered_box(64.0, 20.0, 5.8, bevel=1.1, cx=0.0, cy=2.0, z0=0.0))
    # Sculpted geometric heraldic eagle head/neck crest crowning top (+Y, deeply fused down to y=6.0!)
    head_pts = np.array([
        [-8.5, 6.0], [8.5, 6.0], [10.0, 25.0], [5.5, 34.0], [-2.0, 36.5], [-11.5, 32.0], [-7.0, 26.5]
    ], dtype=np.float64)
    parts.append(_beveled_poly(head_pts, z_thick=8.8, bevel=1.4, z_base=0.0, bot_bevel=0.0, center_peak_add=0.7, name="bis_eagle_head"))
    # Circular oak-leaf wreathed cockade ring gripping the Grand Flagship Iron Cross below!
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    o_c = np.column_stack([21.5 * np.cos(ang), -12.0 + 21.5 * np.sin(ang)])
    i_c = np.column_stack([15.2 * np.cos(ang), -12.0 + 15.2 * np.sin(ang)])
    parts.append(_beveled_poly(o_c, z_thick=6.0, bevel=1.1, z_base=0.0, bot_bevel=0.0, name="bis_cockade_base"))
    parts.append(build_closed_ring_ribbon_mm(i_c, o_c, prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.8, z_floor=6.6), n_u=18, z_base=0.0, name="bis_cockade_ring"))
    parts.append(_sculpt_pattee_iron_cross(size_mm=29.0, z_base=2.5, z_rim=9.8, z_field=7.2, arm_flare=1.05).translate([0.0, -12.0, 0.0]))
    parts.append(make_faceted_diamond_gem_mm(0.0, -12.0, 4.2, 4.2, z_base=5.5, z_girdle=9.2, z_apex=11.6))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-25.0, 2.0, 10.4, 2.6, 9.2, "y"),
        (25.0, 2.0, 10.4, 2.6, 9.2, "y"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=84.0, r_vert=142.0, bridges=bridges, max_edge_mm=2.2)


def build_c009_h02_gothic_flagship_shoulder_pauldron() -> mf.Manifold:
    """C009 H02: Curved Sharp-Angled 3-Lame Gothic Flagship Shoulder Pauldron (R=94/135mm, 2 25mm bridges)."""
    parts: list[mf.Manifold] = []
    # Main angular 3-tier stepped gothic admiral armor shell (142 x 92 mm)
    lame1 = _subdivide_polygon(np.array([
        [0.0, 44.0], [50.0, 34.0], [70.0, 8.0], [60.0, -34.0], [28.0, -45.0],
        [-28.0, -45.0], [-60.0, -34.0], [-70.0, 8.0], [-50.0, 34.0],
    ], dtype=np.float64), max_edge=4.5)
    parts.append(_beveled_poly(lame1, z_thick=6.6, bevel=1.6, z_base=0.0, bot_bevel=0.0, name="bis_pauld_l1"))

    # Second overlapping mid gothic armor lame (stepped proud +2.2mm!)
    lame2 = _subdivide_polygon(np.array([
        [0.0, 38.0], [42.0, 28.0], [56.0, 6.0], [46.0, -20.0], [0.0, -28.0],
        [-46.0, -20.0], [-56.0, 6.0], [-42.0, 28.0],
    ], dtype=np.float64), max_edge=4.0)
    parts.append(_beveled_poly(lame2, z_thick=8.6, bevel=1.8, z_base=2.0, bot_bevel=0.0, name="bis_pauld_l2"))

    # Sweeping gilded gothic border trim rim + central dorsal armor spine keel!
    o_l1 = _offset_polygon_inward(lame1, -0.35)
    in_l1 = _offset_polygon_inward(lame1, 6.6)
    parts.append(build_closed_ring_ribbon_mm(in_l1, o_l1, prof_baroque_keel(z_foot=2.4, z_peak_fn=8.4, sharpness=0.68), n_u=16, z_base=-0.4, name="bis_pauld_trim"))
    sp_L = [(-5.5, 42.0), (-7.0, 12.0), (-5.5, -24.0), (0.0, -42.0)]
    sp_R = [(-x, y) for (x, y) in sp_L]
    parts.append(build_sculpted_ribbon_mm(sp_L, sp_R, prof_baroque_keel(z_foot=5.0, z_peak_fn=11.6, sharpness=0.72), n_s=44, n_u=18, z_base=2.0, name="bis_pauld_keel"))

    # Recessed central flagship heraldic crest shield + raised Iron Cross & 6 armor rivets!
    parts.append(_sculpt_pattee_iron_cross(size_mm=34.0, z_base=4.2, z_rim=11.8, z_field=9.4, arm_flare=1.05).translate([0.0, 4.0, 0.0]))
    for sx in (-1.0, 1.0):
        for rx, ry in [(44.0, 22.0), (54.0, 4.0), (44.0, -26.0)]:
            parts.append(make_domed_bead_mm(sx * rx, ry, 3.2, 3.2, z_base=4.0, z_foot=7.2, z_peak=9.8, n_ang=18, n_rad=6))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-36.0, 0.0, 26.0, 3.6, 11.0, "x"),
        (36.0, 0.0, 26.0, 3.6, 11.0, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=94.0, r_vert=135.0, bridges=bridges, max_edge_mm=2.4)


def build_c009_h03_baroque_iron_cross_cape_chain_clasp() -> mf.Manifold:
    """C009 H03: Ornate Baroque Iron-Cross Admiral Cape Chain Clasp (brooch + magnet + side chain eyelet)."""
    parts: list[mf.Manifold] = []
    # Baroque pointed gothic heraldic shield backplate (un-subdivided convex hull for offset -> zero bow-tie SI!)
    sh_raw = _ensure_ccw(np.array([
        [0.0, 34.0], [22.0, 26.0], [28.0, 4.0], [20.0, -22.0], [0.0, -34.0],
        [-20.0, -22.0], [-28.0, 4.0], [-22.0, 26.0],
    ], dtype=np.float64))
    parts.append(_beveled_poly(sh_raw, z_thick=6.2, bevel=1.4, z_base=0.0, bot_bevel=0.0, name="bis_clasp_shield"))
    sh_in = _offset_polygon_inward(sh_raw, 5.4)
    parts.append(make_beveled_frame_ring(sh_raw, 0.5 * (sh_raw + sh_in), sh_in, z_base=0.0, z_outer_lip=2.4, z_ridge=8.6, z_inner_lip=4.8, name="bis_clasp_rim"))
    # Sweeping gothic C^2 side scroll ears flanking shield
    sc_L = [(22.0, 24.0), (33.0, 14.0), (32.0, -6.0), (20.0, -20.0)]
    sc_R = [(18.0, 20.0), (26.0, 12.0), (25.0, -4.0), (16.0, -16.0)]
    sc_r = build_sculpted_ribbon_mm(sc_L, sc_R, prof_baroque_keel(z_foot=1.8, z_peak_fn=8.2, sharpness=0.60), n_s=40, n_u=18, z_base=-0.5, name="bis_scroll_r")
    parts.append(mirror_x_union(sc_r))
    # Deep stepped Iron Blood Cross + faceted crimson center gem + gothic trefoil top finial
    parts.append(_sculpt_pattee_iron_cross(size_mm=38.0, z_base=3.0, z_rim=9.8, z_field=7.2, arm_flare=1.02))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 5.2, z_base=5.5, z_girdle=9.2, z_apex=12.0))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 35.5, 8.0, 10.5, 7.0, 3.0, 3.0, z_base=0.0, z_skirt=2.4, z_valley=5.8, z_apex=8.4))
    # Heavy reinforced bottom/side jump-ring loop for Bismarck's admiral cape chains!
    parts.append(make_jump_ring_eyelet(0.0, -39.5, outer_r=7.0, hole_r=3.5, z_base=0.0, z_top=6.8, bevel=1.0, n_seg=36))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=2.0, length=28.5, width=5.6, depth=1.85)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=-10.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c009_p01_flagship_collar_cross() -> mf.Manifold:
    """C009 P01: Stepped Flagship Collar Iron Cross inside chamfered diamond frame with Ø6.2mm magnet."""
    dia = np.array([[0.0, 17.5], [-17.5, 0.0], [0.0, -17.5], [17.5, 0.0]], dtype=np.float64)
    base = _beveled_poly(dia, z_thick=5.2, bevel=1.1, z_base=0.0, bot_bevel=0.25, name="bis_col_base")
    cross = _sculpt_pattee_iron_cross(size_mm=24.0, z_base=2.2, z_rim=6.8, z_field=5.0, arm_flare=0.95)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.0, 3.0, z_base=4.0, z_girdle=6.4, z_apex=8.0)
    solid = clip_flat_back(base + cross + gem, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=6.2, depth=2.0)
    return _ground(solid)


def build_c009_p02_admiral_cuff_medallion() -> mf.Manifold:
    """C009 P02: Angular Octagonal Gothic Admiral Sleeve Medallion with mini winged-cross & stitch tunnel."""
    hw, hh, c = 17.5, 12.2, 4.5
    pts = np.array([[-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c], [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c]], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=5.4, bevel=1.1, z_base=0.0, bot_bevel=0.2, name="bis_cuff_base")
    cross = _sculpt_pattee_iron_cross(size_mm=16.5, z_base=2.5, z_rim=7.0, z_field=5.4, arm_flare=0.90)
    bolts = union_all([_hex_bolt_boss(sx * 12.2, sy * 6.8, 1.8, 3.0, 6.2) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)])
    solid = clip_flat_back(base + cross + bolts, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return _ground(solid)


def build_c009_p03_heavy_admiral_coat_button() -> mf.Manifold:
    return _sculpt_domed_naval_button(dia_mm=26.0, z_thick=6.8, motif="iron_cross", n_rope_beads=22)


# ===========================================================================
# 11. C010 — HMS Unicorn & USS Laffey II (Default Ribbon/Star Uniforms)
# ===========================================================================
def build_c010_h01_star_ribbon_bunny_tech_hairband() -> mf.Manifold:
    """C010 H01: Curved Tall Star-Ribbon Bunny-Tech Hairband Frame (R=80.5/135mm, 3 MW_66 wig bridges)."""
    parts: list[mf.Manifold] = []
    half_w = 71.0
    xs = np.linspace(-half_w, half_w, 19)
    ys_b = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw_b = 6.4 - 1.2 * np.abs(xs / half_w)
    # Sleek twin-ribbed star-studded headband arch
    parts.append(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys_b - hw_b]),
            np.column_stack([xs, ys_b + hw_b]),
            prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.8, z_rim_out=6.0, z_floor=4.6),
            n_s=96, n_u=22, z_base=-0.5, name="laf_hb_band",
        )
    )
    # Tall sculpted origami-ribbon mechanical bunny-ear frame on +X (distinct +76mm tall narrow loop vs Cheshire's wide low cat ears!)
    ear_mid = np.array([
        [24.0, 10.0],
        [26.0, 38.0],
        [33.5, 68.0],
        [43.5, 86.0],   # tall angled bunny-ribbon apex
        [52.5, 76.0],
        [49.0, 48.0],
        [43.0, 10.5],
    ])
    eL, eR = [], []
    for i in range(len(ear_mid)):
        p0, p1 = ear_mid[max(0, i - 1)], ear_mid[min(len(ear_mid) - 1, i + 1)]
        d = p1 - p0
        ln = max(float(np.hypot(d[0], d[1])), 1e-6)
        nx, ny = -d[1] / ln, d[0] / ln
        w = 4.4 if i in (0, 6) else (3.6 if i in (3, 4) else 4.2)
        eL.append([ear_mid[i, 0] - w * nx, ear_mid[i, 1] - w * ny])
        eR.append([ear_mid[i, 0] + w * nx, ear_mid[i, 1] + w * ny])
    ear_r = build_sculpted_ribbon_mm(
        eL, eR, prof_concave_fluted_band(z_foot=1.8, z_rim_in=6.2, z_rim_out=6.4, z_floor=4.8),
        n_s=68, n_u=20, z_base=-0.5, min_tip_w_mm=1.6, name="laf_ear_r",
    )
    # Crisp tech-ribbon cross-struts + vertical center spine + faceted 5-point Union Star ear-root medallion + side mini aero-fin!
    struts_r = union_all([
        _beveled_bar_2d((27.0, 38.0), (48.0, 44.0), width=4.4, z_thick=5.2, bevel=0.75),
        _beveled_bar_2d((32.0, 62.0), (50.0, 66.0), width=4.0, z_thick=5.0, bevel=0.70),
        _beveled_bar_2d((36.0, 14.0), (42.5, 84.0), width=3.6, z_thick=4.8, bevel=0.65),
        make_radial_star_mm(34.0, 14.0, 5, 11.8, 11.8, 4.9, z_base=0.0, z_skirt=3.2, z_valley=6.2, z_apex=9.0, phase_deg=90.0),
        make_faceted_diamond_gem_mm(40.0, 54.0, 4.0, 6.4, z_base=0.0, z_girdle=5.0, z_apex=7.4, rot_deg=-8.0),
        # Cute side mechanical ribbon wing-clip tab properly rotated about local origin THEN translated onto temple!
        _chamfered_box(16.0, 9.5, 5.4, bevel=1.0, cx=0.0, cy=0.0, z0=0.0).rotate([0.0, 0.0, -18.0]).translate([55.0, 4.5, 0.0]),
    ])
    parts.append(mirror_x_union(ear_r + struts_r))

    # Central celestial star emblem & side star pips along headband front
    parts.append(make_orthogonal_4pt_star_mm(0.0, 11.5, 10.5, 12.5, 10.5, 3.6, 3.6, z_base=0.0, z_skirt=2.6, z_valley=5.8, z_apex=8.4))
    for px in (-16.0, 16.0, -60.0, 60.0):
        py = 10.0 * math.cos(0.5 * math.pi * px / half_w)
        parts.append(make_domed_bead_mm(px, py, 2.5, 2.5, z_base=0.0, z_foot=3.6, z_peak=6.6, n_ang=18, n_rad=6))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    xb = 46.0
    yb = 10.0 * math.cos(0.5 * math.pi * xb / half_w)
    bridges = [
        (0.0, 10.0, 10.4, 2.6, 8.4, "y"),
        (-xb, yb, 10.4, 2.6, 8.4, "y"),
        (xb, yb, 10.4, 2.6, 8.4, "y"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=80.5, r_vert=135.0, bridges=bridges, max_edge_mm=2.2)


def build_c010_h02_unicorn_winged_crest_brooch() -> mf.Manifold:
    """C010 H02: Sculpted Royal Unicorn Angel-Winged Crest Chest Brooch with Spiral Horn Finial & Gem."""
    parts: list[mf.Manifold] = []
    # Soft arched 4-feather angel/pegasus wings fanning gracefully left & right
    wing_r = _sculpt_swept_feather_wing_right(span_x=38.0, rise_y=22.0, n_feathers=4, angular=False, z_base=0.0, z_peak=7.8, x_root=10.0, y_root=-2.0)
    parts.append(mirror_x_union(wing_r))
    # Sculpted heart-shield central bezel + deep V-groove faceted pastel jewel!
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 16.5, 19.5, 12.0, 14.4, 7.8, 9.6, z_base=0.0, z_skirt=3.6, z_ridge=8.8, z_groove=5.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 7.5, 9.2, z_base=3.8, z_girdle=7.4, z_apex=11.0))
    # Delicate spiral-fluted miniature Unicorn Horn rising from a 3-point Royal Tiara crest (+Y)!
    h_L = [(-4.2, 16.0), (-3.0, 24.5), (-1.8, 33.0), (-0.7, 40.0)]
    h_R = [(-x, y) for (x, y) in h_L]
    horn = build_sculpted_ribbon_mm(
        h_L, h_R,
        prof_baroque_keel(
            z_foot=2.0,
            z_peak_fn=lambda s: 7.4 - 2.6 * s + 0.75 * math.sin(s * 10.0 * math.pi),
            sharpness=0.55,
        ),
        n_s=44, n_u=18, z_base=-0.4, min_tip_w_mm=1.2, name="uni_horn",
    )
    tiara_r = _beveled_bar_2d((4.0, 16.0), (12.0, 24.0), width=4.4, z_thick=6.4, bevel=0.8)
    parts.extend([horn, mirror_x_union(tiara_r)])
    # Twin lower ribbon-drop jump-ring eyelets (with solid stem connectors into bezel/wings!) & central celestial star drop
    drop_r = (
        _beveled_bar_2d((7.5, -8.5), (12.0, -16.5), width=4.2, z_thick=5.4, bevel=0.7)
        + make_jump_ring_eyelet(13.0, -18.5, outer_r=4.8, hole_r=2.2, z_base=0.0, z_top=5.4, bevel=0.75, n_seg=28)
    )
    parts.append(mirror_x_union(drop_r))
    parts.append(make_orthogonal_4pt_star_mm(0.0, -23.0, 7.0, 8.0, 10.5, 2.8, 2.8, z_base=0.0, z_skirt=2.2, z_valley=5.4, z_apex=7.8))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=28.5, width=5.6, depth=1.85)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c010_h03_twin_star_bow_waist_clasp() -> mf.Manifold:
    """C010 H03: Eagle Union Twin-Star Pleated Sailor Bow Waist Clasp (flat Z=0, brooch + twin magnets)."""
    parts: list[mf.Manifold] = []
    # Wide double-layered pleated sailor-uniform ribbon bow with swallowtail streamers!
    parts.append(_sculpt_ribbon_bow_loops(span_w=92.0, h_loop=36.0, z_base=0.0, z_peak=8.0, with_tails=True))
    # Beaded nautical oval buckle ring at bow knot
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    o_r = np.column_stack([18.5 * np.cos(ang), 16.0 * np.sin(ang)])
    i_r = np.column_stack([12.8 * np.cos(ang), 10.8 * np.sin(ang)])
    parts.append(_beveled_poly(o_r, z_thick=6.8, bevel=1.2, z_base=0.0, bot_bevel=0.0, name="laf_bow_knot"))
    parts.append(build_closed_ring_ribbon_mm(i_r, o_r, prof_baroque_keel(z_foot=3.0, z_peak_fn=9.2, sharpness=0.45), n_u=18, z_base=0.0, name="laf_bow_ring"))
    # Interlocking Twin 5-Point Union Stars (large + offset secondary mini star) + pearls!
    parts.append(make_radial_star_mm(-3.0, 1.5, 5, 12.2, 12.2, 5.0, z_base=4.2, z_skirt=6.6, z_valley=8.4, z_apex=11.0, phase_deg=90.0))
    parts.append(make_radial_star_mm(7.5, -5.0, 5, 7.2, 7.2, 3.0, z_base=4.2, z_skirt=6.6, z_valley=8.0, z_apex=10.2, phase_deg=72.0))
    for px in (-32.0, 32.0):
        parts.append(make_domed_bead_mm(px, 0.0, 3.2, 3.2, z_base=2.5, z_foot=6.8, z_peak=9.0, n_ang=20, n_rad=7))

    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_brooch_pin_channel(solid, cx=0.0, cy=0.0, length=32.5, width=5.6, depth=1.85)
    solid = apply_magnet_pocket(solid, cx=-24.0, cy=0.0, dia=8.2, depth=2.1)
    solid = apply_magnet_pocket(solid, cx=24.0, cy=0.0, dia=8.2, depth=2.1)
    return _ground(solid)


def build_c010_h04_sailor_ribbon_armband_crest() -> mf.Manifold:
    """C010 H04: Curved Royal Unicorn & Laffey Sailor Ribbon Armband Crest (arm wrap R=58mm, 2 bridges)."""
    parts: list[mf.Manifold] = []
    # Sweeping double-ribbon celestial armband scroll spanning X in [-48, +48]
    xs = np.linspace(-48.0, 48.0, 15)
    ys = 5.0 * np.cos(0.5 * math.pi * xs / 48.0)
    hw = 15.5 - 3.5 * np.abs(xs / 48.0)
    parts.append(
        build_sculpted_ribbon_mm(
            np.column_stack([xs, ys - hw]),
            np.column_stack([xs, ys + hw]),
            prof_concave_fluted_band(z_foot=2.0, z_rim_in=6.8, z_rim_out=7.0, z_floor=5.4),
            n_s=64, n_u=22, z_base=-0.4, name="uni_arm_band",
        )
    )
    # Mini sculpted angel-wing flourishes & central twin-star heraldic crest shield!
    w_r = _sculpt_swept_feather_wing_right(span_x=30.0, rise_y=15.0, n_feathers=3, angular=False, z_base=2.2, z_peak=8.4, x_root=11.0, y_root=2.0)
    parts.append(mirror_x_union(w_r))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 4.0, 15.0, 17.5, 10.8, 12.6, 6.6, 8.0, z_base=2.0, z_skirt=5.4, z_ridge=9.2, z_groove=6.4))
    parts.append(make_radial_star_mm(0.0, 4.0, 5, 9.5, 9.5, 4.0, z_base=4.2, z_skirt=6.8, z_valley=8.4, z_apex=10.8, phase_deg=90.0))
    for px in (-34.0, 34.0):
        parts.append(make_domed_bead_mm(px, 2.5, 3.2, 3.2, z_base=3.0, z_foot=6.2, z_peak=8.8, n_ang=18, n_rad=6))

    flat = clip_flat_back(union_all(parts), z_min=0.0)
    bridges = [
        (-26.0, 3.0, 20.0, 3.2, 9.5, "x"),
        (26.0, 3.0, 20.0, 3.2, 9.5, "x"),
    ]
    return _wrap_with_safe_bridges(flat, r_horiz=58.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def build_c010_p01_twin_star_hairclip() -> mf.Manifold:
    """C010 P01: Overlapping Large + Small 5-Point Star Hairclip with flush MW_66 hair-clip slot."""
    bar = _chamfered_box(42.0, 12.0, 4.8, bevel=0.95, cx=0.0, cy=0.0, z0=0.0)
    s1 = make_radial_star_mm(-7.0, 0.5, 5, 13.5, 13.5, 5.6, z_base=0.0, z_skirt=3.2, z_valley=5.4, z_apex=7.8, phase_deg=90.0)
    s2 = make_radial_star_mm(12.5, -1.5, 5, 9.5, 9.5, 4.0, z_base=0.0, z_skirt=3.0, z_valley=5.0, z_apex=7.2, phase_deg=72.0)
    solid = clip_flat_back(bar + s1 + s2, z_min=0.0)
    solid = _apply_hair_clip_slot(solid, cx=0.0, cy=0.0, wide=True)
    return _ground(solid)


def build_c010_p02_sailor_collar_button() -> mf.Manifold:
    return _sculpt_domed_naval_button(dia_mm=20.0, z_thick=5.6, motif="sailor_star", n_rope_beads=16)


def build_c010_p03_ribbon_star_drop_finial() -> mf.Manifold:
    """C010 P03: Faceted 4-Point Celestial Star inside Crescent-Drop Frame with top jump-ring eyelet."""
    ang = np.linspace(math.radians(-130.0), math.radians(130.0), 13)
    r_c = 10.5
    L_c, R_c = [], []
    for a in ang:
        s = abs(a) / math.radians(130.0)
        hw = 2.6 * (1.0 - 0.65 * s) + 0.6
        th = -0.5 * math.pi + a
        L_c.append([(r_c - hw) * math.cos(th), (r_c - hw) * math.sin(th)])
        R_c.append([(r_c + hw) * math.cos(th), (r_c + hw) * math.sin(th)])
    cresc = build_sculpted_ribbon_mm(L_c, R_c, prof_baroque_keel(z_foot=1.6, z_peak_fn=5.4, sharpness=0.58), n_s=44, n_u=16, z_base=-0.4, name="uni_drop_cresc")
    star = make_orthogonal_4pt_star_mm(0.0, 1.5, 7.6, 9.6, 8.6, 2.8, 2.8, z_base=0.0, z_skirt=2.4, z_valley=4.6, z_apex=6.8)
    stem = _beveled_bar_2d((0.0, -10.0), (0.0, 12.5), width=3.8, z_thick=4.6, bevel=0.65)
    eye = make_jump_ring_eyelet(0.0, 15.5, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=28)
    solid = clip_flat_back(cresc + star + stem + eye, z_min=0.0)
    solid = apply_recessed_stitch_tunnel(solid, cx=0.0, cy=1.0, bar_width=3.0, bar_thick=1.25, tunnel_w=2.2, tunnel_h=1.45, pocket_len=2.0, axis="x")
    return _ground(solid)


def build_c010_p04_unicorn_cuff_bow_clasp() -> mf.Manifold:
    """C010 P04: Royal Unicorn Ribbon Cuff Bow Clasp with 4-point celestial star & Ø8.2mm magnet."""
    bow = _sculpt_ribbon_bow_loops(span_w=46.0, h_loop=24.0, z_base=0.0, z_peak=6.4, with_tails=False)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.2, 11.0, 11.0, 3.2, 3.2, z_base=0.0, z_skirt=4.0, z_valley=6.4, z_apex=8.8)
    solid = clip_flat_back(bow + star, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def build_c010_p05_sailor_collar_star_shield() -> mf.Manifold:
    """C010 P05: Sailor Uniform Scalloped Star-Anchor Shoulder Shield Patch with Ø8.2mm magnet pocket."""
    pts = np.array([
        [-24.0, 20.0], [24.0, 20.0], [27.0, 6.0], [21.0, -15.0], [0.0, -25.0], [-21.0, -15.0], [-27.0, 6.0],
    ], dtype=np.float64)
    base = _beveled_poly(pts, z_thick=6.2, bevel=1.4, z_base=0.0, bot_bevel=0.25, name="uni_sh_base")
    star = make_radial_star_mm(0.0, 1.0, 5, 14.5, 14.5, 6.0, z_base=3.0, z_skirt=6.0, z_valley=7.6, z_apex=9.8, phase_deg=90.0)
    beads = union_all([make_domed_bead_mm(sx * 18.0, 13.5, 2.4, 2.4, z_base=3.0, z_foot=5.8, z_peak=8.0, n_ang=16, n_rad=5) for sx in (-1.0, 1.0)])
    solid = clip_flat_back(base + star + beads, z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


def build_c010_p06_laffey_hat_star_medallion() -> mf.Manifold:
    """C010 P06: USS Laffey II Scalloped Sailor Beret Star-Anchor Medallion with Ø8.2mm magnet pocket."""
    ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    sc = 1.0 + 0.05 * np.cos(16.0 * ang)
    o_p = np.column_stack([25.0 * sc * np.cos(ang), 25.0 * sc * np.sin(ang)])
    i_p = np.column_stack([18.5 * np.cos(ang), 18.5 * np.sin(ang)])
    parts = [
        _beveled_poly(o_p, z_thick=6.2, bevel=1.3, z_base=0.0, bot_bevel=0.25, name="laf_med_base"),
        build_closed_ring_ribbon_mm(i_p, o_p * 1.01, prof_concave_fluted_band(z_foot=2.2, z_rim_in=7.8, z_rim_out=8.2, z_floor=6.4), n_u=18, z_base=-0.4, name="laf_med_rim"),
        _sculpt_naval_anchor(height_mm=28.0, z_base=2.8, z_peak=8.4, with_rope=False),
        make_radial_star_mm(0.0, 1.0, 5, 11.5, 11.5, 4.8, z_base=4.0, z_skirt=7.2, z_valley=8.6, z_apex=10.6, phase_deg=90.0),
    ]
    solid = clip_flat_back(union_all(parts), z_min=0.0)
    solid = apply_magnet_pocket(solid, cx=0.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground(solid)


# ===========================================================================
# 12. Complete Character Build Specifications (`C001`–`C010`)
# ===========================================================================
def get_mw111_character_specs() -> list[dict]:
    return [
        {
            "code": "C001",
            "slug": "Formidable",
            "name": "HMS Formidable (Royal Navy Default)",
            "palette": ["#C6CDD8", "#252334"],
            "notes": (
                "Canonical Royal Navy Default Gothic Carrier Dress hardware kit. Features sculpted Victorian Tudor "
                "rose-cross twin hairclips, laced pointed-oval chest brooch with Royal Naval coronet, waist-contoured "
                "fouled-anchor chain buckle, and matching rose dress studs, ribbon aglets, and oval cuff clasps."
            ),
            "plate_groups": [
                ("main", "Royal Silver Hero & Trim Hardware", "#C6CDD8", 1),
                ("accent", "Gothic Slate Accent Hardware", "#252334", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Gothic_Rose_Cross_Hairclip", "qty": 2, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Twin-Tail Hair", "mount": "Recessed MW_66 Hair-Clip Tunnel + Twin Ø6.2mm Magnet Bays",
                 "plate_group": "main", "builder": build_c001_h01_gothic_rose_cross_hairclip},
                {"id": "H02", "slug": "Victorian_Laced_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Chest / Bodice Center", "mount": "Recessed 32mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "main", "builder": build_c001_h02_victorian_laced_chest_brooch},
                {"id": "H03", "slug": "Iron_Anchor_Chain_Waist_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False,
                 "zone": "Waist Corset Belt", "mount": "Twin 25mm Curved Underside Belt-Strap Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c001_h03_iron_anchor_chain_waist_buckle},
                {"id": "P01", "slug": "Gothic_Dress_Rose_Stud", "qty": 8, "curved": False, "symmetric": True,
                 "zone": "Corset Bodice & Skirt Trim", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                 "plate_group": "main", "builder": build_c001_p01_gothic_dress_rose_stud},
                {"id": "P02", "slug": "Lace_Ribbon_Finial_Aglet", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Ribbon Tails & Bow Drops", "mount": "Top Jump-Ring Eyelet + Flush Rear Stitch Tunnel",
                 "plate_group": "main", "builder": build_c001_p02_lace_ribbon_finial},
                {"id": "P03", "slug": "Royal_Cuff_Filigree_Clasp", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Sleeve Cuffs & Choker Flanks", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "accent", "builder": build_c001_p03_royal_cuff_filigree_clasp},
            ],
            "flagged": [
                {"name": "HMS Formidable Carrier Rigging Wings & Mechanical Arms", "print_qty": 2,
                 "ref_file": "05_formidable_direct_official_default_art.png", "crop_frac": (0.0, 0.20, 1.0, 0.88),
                 "reason": "Oversized multi-meter ship rigging prop excluded from garment accessory kit (0 giant props rule)."},
            ],
        },
        {
            "code": "C002",
            "slug": "Enterprise",
            "name": "USS Enterprise CV-6 (Eagle Union Default)",
            "palette": ["#DFB44D", "#1F2B44"],
            "notes": (
                "Canonical Eagle Union Default Naval Admiral Uniform hardware kit. Includes head-curved USN winged-anchor "
                "peaked-cap crest, shoulder-contoured bullion fringed admiral epaulets, waist-curved laurel & Eagle-star "
                "dress belt buckle, embossed anchor coat buttons, collar rank stars, and sleeve bullion rank bars."
            ),
            "plate_groups": [
                ("main", "Admiral Brass Gold Hardware", "#DFB44D", 1),
                ("accent", "Eagle Union Navy Hardware", "#1F2B44", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Eagle_Cap_Winged_Anchor_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Naval Peaked Cap Crown", "mount": "Twin MW_66 Curved Underside Cap-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c002_h01_eagle_cap_winged_anchor_crest},
                {"id": "H02", "slug": "Gilded_Naval_Bullion_Epaulet_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": False,
                 "zone": "Admiral Coat Shoulders", "mount": "Twin 20mm Curved Underside Shoulder-Strap Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c002_h02_gilded_naval_bullion_epaulet},
                {"id": "H03", "slug": "Eagle_Star_Laurel_Belt_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Officer Dress Waist Belt", "mount": "Twin 32mm Curved Underside Belt-Strap Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c002_h03_eagle_star_belt_buckle},
                {"id": "P01", "slug": "Embossed_Anchor_Coat_Button", "qty": 10, "curved": False, "symmetric": True,
                 "zone": "Admiral Coat & Shirt Front", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c002_p01_anchor_coat_button},
                {"id": "P02", "slug": "Eagle_Union_Collar_Rank_Star", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Admiral Coat Lapels & Collar", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c002_p02_collar_rank_star},
                {"id": "P03", "slug": "Admiral_Cuff_Rank_Bar", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Coat Sleeve Cuffs", "mount": "Twin Flush Z=0 Recessed Stitch Tunnels",
                 "plate_group": "accent", "builder": build_c002_p03_admiral_cuff_rank_bar},
            ],
            "flagged": [
                {"name": "USS Enterprise Carrier Flight-Deck Bow & Eagle Companion", "print_qty": 1,
                 "ref_file": "01_enterprise_direct_official_default_art.png", "crop_frac": (0.05, 0.08, 0.95, 0.94),
                 "reason": "Oversized weapon/organic eagle sculpt excluded from garment accessory kit (0 giant weapons / 0 Tripo rule)."},
            ],
        },
        {
            "code": "C003",
            "slug": "Belfast",
            "name": "HMS Belfast (Royal Navy Head Maid Default)",
            "palette": ["#D2D7E0", "#1E3356"],
            "notes": (
                "Canonical Royal Navy Head Maid Uniform hardware kit. Highlights Belfast's iconic neck-contoured chained "
                "collar choker, baroque Tudor crown & sapphire cravat brooch, head-contoured Royal filigree lace headband "
                "crown, anchor hairpins, crown cufflinks, and baroque apron clasps."
            ),
            "plate_groups": [
                ("main", "Royal Sterling Silver Hardware", "#D2D7E0", 1),
                ("accent", "Royal Navy Blue Accent Hardware", "#1E3356", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Chained_Royal_Collar_Choker_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Neck Collar Choker", "mount": "Twin Curved Underside Ribbon-Tie Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c003_h01_chained_collar_choker},
                {"id": "H02", "slug": "Baroque_Crown_Rose_Cravat_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Chest Cravat / Necktie", "mount": "Recessed 28mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "accent", "builder": build_c003_h02_baroque_crown_rose_cravat_brooch},
                {"id": "H03", "slug": "Royal_Filigree_Headband_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Head / Maid Headdress", "mount": "3x MW_66 Curved Underside Wig-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c003_h03_royal_filigree_headband_crest},
                {"id": "H04", "slug": "Royal_Crown_Chains_Apron_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Waist Apron Vertical Ribbon Drop", "mount": "Recessed 28mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "accent", "builder": build_c003_h04_maid_apron_belt_plaque},
                {"id": "P01", "slug": "Royal_Anchor_Hairpin", "qty": 4, "curved": False, "symmetric": False,
                 "zone": "Side Hair / Braid Trim", "mount": "Recessed MW_66 Rear Hair-Clip Tunnel",
                 "plate_group": "main", "builder": build_c003_p01_royal_anchor_hairpin},
                {"id": "P02", "slug": "Head_Maid_Crown_Cufflink", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Sleeve Cuffs & Bodice", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c003_p02_head_maid_crown_cufflink},
                {"id": "P03", "slug": "Apron_Bow_Filigree_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Waist Apron Ribbon", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "accent", "builder": build_c003_p03_apron_bow_filigree_clasp},
                {"id": "P04", "slug": "Collar_Lace_Bow_Sapphire_Pin", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Maid Collar / Shoulder Lace", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "accent", "builder": build_c003_p04_collar_lace_bow_pin},
                {"id": "P05", "slug": "Bustier_Lace_Anchor_Shield_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Corset Bustier Side Tabs", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c003_p05_bustier_lace_shield_clasp},
            ],
            "flagged": [
                {"name": "HMS Belfast Triple Naval Turret Rigging", "print_qty": 2,
                 "ref_file": "01_belfast_direct_official_default_art.png", "crop_frac": (0.0, 0.18, 1.0, 0.78),
                 "reason": "Oversized non-garment naval turret rigging excluded from costume hardware pack."},
            ],
        },
        {
            "code": "C004",
            "slug": "Prinz_Eugen",
            "name": "KMS Prinz Eugen (Iron Blood Officer Default)",
            "palette": ["#D6B056", "#9E222A"],
            "notes": (
                "Canonical Iron Blood Default Naval Officer Uniform hardware kit. Features deep-beveled concave-flared "
                "Knight's Gothic Cross chest medal, curved angular Iron Blood officer cap/hairplate badge, waist-contoured "
                "double-clasp gothic corset buckle, collar cross pins, cloak chain clasps, and hexagonal boot buckles."
            ),
            "plate_groups": [
                ("main", "Iron Blood Gilt Silver/Gold Hardware", "#D6B056", 1),
                ("accent", "Iron Crimson Trim Hardware", "#9E222A", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Knights_Gothic_Cross_Chest_Medal", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Chest / Collar Medal", "mount": "Recessed 28mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "main", "builder": build_c004_h01_knights_gothic_cross_medal},
                {"id": "H02", "slug": "Iron_Blood_Armored_Cap_Badge_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Officer Cap / Hairplate Crown", "mount": "Twin MW_66 Curved Underside Clip Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c004_h02_iron_blood_armored_cap_badge},
                {"id": "H03", "slug": "Gothic_Double_Clasp_Corset_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Waist Corset / Harness", "mount": "Twin 25mm Curved Underside Strap Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c004_h03_gothic_double_clasp_corset_buckle},
                {"id": "P01", "slug": "Iron_Cross_Collar_Pin", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Officer Collar & Lapels", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c004_p01_iron_cross_collar_pin},
                {"id": "P02", "slug": "Shoulder_Cloak_Retention_Clip", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Shoulder Cape / Cloak", "mount": "Bottom Chain Eyelet + Flush Ø8.2mm Magnet Pocket",
                 "plate_group": "accent", "builder": build_c004_p02_shoulder_cloak_clip},
                {"id": "P03", "slug": "Armored_Boot_Strap_Buckle", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Thigh-High Boot Straps", "mount": "Twin Beveled Strap Pass-Through Slots (Slip-On)",
                 "plate_group": "main", "builder": build_c004_p03_armored_boot_strap_buckle},
            ],
            "flagged": [
                {"name": "KMS Prinz Eugen Shark-Jaw Iron Blood Rigging Hulls", "print_qty": 2,
                 "ref_file": "01_prinz_eugen_direct_official_default_art.png", "crop_frac": (0.0, 0.35, 1.0, 0.98),
                 "reason": "Oversized mechanical dragon-shark ship rigging excluded from garment accessory kit (0 Tripo / 0 giant props)."},
            ],
        },
        {
            "code": "C005",
            "slug": "Cheshire",
            "name": "HMS Cheshire (Royal Navy Cat-Headband Default)",
            "palette": ["#DFB654", "#232B42"],
            "notes": (
                "Canonical Royal Navy Default Cat-Headband Carrier/Maid Outfit hardware kit. Features anatomically "
                "dome-wrapped openwork gothic cat-ear headband frame with hidden MW_66 wig bridges, semi-domed Victorian "
                "royal collar bell & bow pendant, 24-pleat scalloped rosette chest brooch, star cuffs, bow studs, and ankle bells."
            ),
            "plate_groups": [
                ("main", "Royal Gold Trim Hardware", "#DFB654", 1),
                ("accent", "Cheshire Midnight Navy Hardware", "#232B42", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Armored_Cat_Ear_Headband_Frame_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Head / Cat-Ear Headdress", "mount": "3x MW_66 Curved Underside Wig-Clip Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c005_h01_armored_cat_ear_headband_frame},
                {"id": "H02", "slug": "Royal_Collar_Bell_Bow_Pendant", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Neck Collar / Throat", "mount": "Top Cord Bail + Ø8.2mm Magnet + Stitch Tunnel",
                 "plate_group": "main", "builder": build_c005_h02_royal_collar_bell_bow_pendant},
                {"id": "H03", "slug": "Scalloped_Gothic_Ribbon_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Chest / Bodice Ribbon", "mount": "Recessed 28mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "main", "builder": build_c005_h03_scalloped_gothic_ribbon_chest_brooch},
                {"id": "H04", "slug": "Pierced_Cat_Face_Whisker_Buckle_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Corset Waist Belt", "mount": "Twin 25mm Curved Underside Belt-Strap Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c005_h04_cheshire_carrier_waist_buckle},
                {"id": "P01", "slug": "Royal_Star_Cuff_Clasp", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Lace Sleeve Cuffs", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                 "plate_group": "main", "builder": build_c005_p01_star_cuff_clasp},
                {"id": "P02", "slug": "Dress_Bow_Knot_Stud", "qty": 6, "curved": False, "symmetric": True,
                 "zone": "Skirt Hem & Corset Trim", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                 "plate_group": "accent", "builder": build_c005_p02_dress_bow_stud},
                {"id": "P03", "slug": "Ankle_Ribbon_Bell_Charm", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Ankle & Wrist Ribbons", "mount": "Top Jump-Ring Bail + Flush Rear Stitch Tunnel",
                 "plate_group": "main", "builder": build_c005_p03_ankle_ribbon_bell},
                {"id": "P04", "slug": "Royal_Corset_Lace_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Corset Side Ribbon Ties", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "accent", "builder": build_c005_p04_royal_corset_lace_clasp},
                {"id": "P05", "slug": "Cheshire_Cat_Paw_Royal_Medallion", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Skirt Ribbon / Cape Clasp", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c005_p05_cat_paw_royal_medallion},
                {"id": "P06", "slug": "Royal_Crown_Ribbon_Hair_Bow_Pin", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Side Hair / Apron Ribbon Trim", "mount": "Recessed MW_66 Rear Hair-Clip Tunnel",
                 "plate_group": "main", "builder": build_c005_p06_royal_crown_hair_bow_pin},
            ],
            "flagged": [
                {"name": "HMS Cheshire Twin Heavy Cruiser Turret Rigging", "print_qty": 2,
                 "ref_file": "05_cheshire_direct_official_default_art.png", "crop_frac": (0.0, 0.16, 1.0, 0.84),
                 "reason": "Oversized naval turret rigging excluded from wearable garment accessory kit."},
            ],
        },
        {
            "code": "C006",
            "slug": "New_Jersey",
            "name": "USS New Jersey BB-62 (Eagle Union Black Dragon Default)",
            "palette": ["#B8D4EE", "#222634"],
            "notes": (
                "Canonical Eagle Union Black Dragon Default Visor Uniform hardware kit. Features curved futuristic "
                "star-visor tech hairband crest with swept cyber-wing antennae, Eagle Union 5-point star-wing mecha "
                "chest clasp, waist-contoured hexagonal sci-fi hip buckle, union star coat pins, conduit clips, and heel fins."
            ),
            "plate_groups": [
                ("main", "Cyber Union Silver-Cyan Hardware", "#B8D4EE", 1),
                ("accent", "Black Dragon Carbon Hardware", "#222634", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Futuristic_Star_Visor_Hairband_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Head / Cyber Brow Visor", "mount": "3x MW_66 Curved Underside Wig-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c006_h01_futuristic_star_visor_hairband},
                {"id": "H02", "slug": "Union_Star_Wing_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Chest / Collar Clasp", "mount": "Recessed 32mm Brooch Pin Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "main", "builder": build_c006_h02_union_star_wing_chest_clasp},
                {"id": "H03", "slug": "Black_Dragon_Winged_Star_Waist_Clasp_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Tactical Waist Hip-Belt", "mount": "Twin 32mm Curved Underside Webbing Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c006_h03_scifi_naval_hip_belt_buckle},
                {"id": "H04", "slug": "Dual_Ring_Forearm_Thruster_Cuff_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Forearm / Sleeve Thruster Cuffs", "mount": "Twin 22mm Curved Underside Elastic Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c006_h04_black_dragon_cyber_armband_crest},
                {"id": "P01", "slug": "Union_Star_Coat_Pin", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Officer Coat Collar & Lapels", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c006_p01_union_star_coat_pin},
                {"id": "P02", "slug": "Suit_Glowing_Conduit_Clip", "qty": 6, "curved": False, "symmetric": True,
                 "zone": "Bodysuit Seam Trim", "mount": "Twin Flush Z=0 Recessed Stitch Tunnels",
                 "plate_group": "accent", "builder": build_c006_p02_suit_conduit_clip},
                {"id": "P03", "slug": "Boot_Heel_Fin_Stabilizer", "qty": 2, "curved": False, "symmetric": False,
                 "zone": "Boot Ankle / Heel Outer Flanks", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "accent", "builder": build_c006_p03_boot_heel_fin_stabilizer},
                {"id": "P04", "slug": "Battleship_Collar_Tech_Buckle", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Coat Collar / Epaulet Strap", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c006_p04_battleship_collar_tech_buckle},
                {"id": "P05", "slug": "Black_Dragon_Rank_Shield_Patch", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Coat Shoulder / Sleeve Crest", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c006_p05_black_dragon_rank_shield},
                {"id": "P06", "slug": "Union_Coat_Epaulet_Twin_Star_Bar", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Coat Shoulder Tab Trim", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "accent", "builder": build_c006_p06_union_coat_epaulet_bar},
            ],
            "flagged": [
                {"name": "USS New Jersey Orbital Ring & Triple 16-Inch Turrets", "print_qty": 1,
                 "ref_file": "01_new_jersey_direct_official_default_full.png", "crop_frac": (0.04, 0.06, 0.96, 0.90),
                 "reason": "Oversized sci-fi battleship rigging halo excluded from wearable uniform hardware kit."},
            ],
        },
        {
            "code": "C007",
            "slug": "Taihou_Shinano",
            "name": "IJN Taihou & IJN Shinano (Sakura Empire Default)",
            "palette": ["#E0B44A", "#9C2434"],
            "notes": (
                "Canonical Sakura Empire Default Kimono/Oiran Carrier Outfits duo kit. Features Taihou's curved grand "
                "pleated gold folding-fan hairpin, Shinano's crescent-moon & sculpted swallowtail butterfly obi medallion, "
                "Taihou's curved phoenix-crest ornate kanzashi comb, plus 5-petal sakura hairpins, tassel clasps, and obi rings."
            ),
            "plate_groups": [
                ("main", "Imperial Lacquer Gold Hardware", "#E0B44A", 1),
                ("accent", "Sakura Crimson Accent Hardware", "#9C2434", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Grand_Gold_Folding_Fan_Hairpin_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Hair Updo / Kanzashi Fan", "mount": "Twin MW_66 Curved Underside Hair-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c007_h01_grand_gold_folding_fan_hairpin},
                {"id": "H02", "slug": "Shinano_Moon_Butterfly_Obi_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Obi Sash Centerpiece", "mount": "Recessed 32mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "main", "builder": build_c007_h02_shinano_moon_butterfly_obi_medallion},
                {"id": "H03", "slug": "Taihou_Phoenix_Kanzashi_Comb_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Hair Crown / Oiran Comb", "mount": "Twin MW_66 Curved Underside Hair-Clip Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c007_h03_taihou_phoenix_kanzashi_comb},
                {"id": "P01", "slug": "Sakura_Blossom_Hairpin", "qty": 6, "curved": False, "symmetric": False,
                 "zone": "Hair Cluster & Obi Trim", "mount": "Recessed MW_66 Rear Hair-Clip Tunnel",
                 "plate_group": "accent", "builder": build_c007_p01_sakura_blossom_hairpin},
                {"id": "P02", "slug": "Silk_Tassel_Suzugane_Clasp", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Obi Cords & Kanzashi Drops", "mount": "Top & Bottom Jump-Ring Eyelets + Rear Stitch Tunnel",
                 "plate_group": "main", "builder": build_c007_p02_silk_tassel_clasp},
                {"id": "P03", "slug": "Obidome_Sakura_Cord_Ring", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Kimono Obi Sash Cords", "mount": "Hollow Beveled Sash-Cord Pass-Through Ring (Slip-On)",
                 "plate_group": "main", "builder": build_c007_p03_obi_cord_ring},
            ],
            "flagged": [
                {"name": "IJN Shinano Nine-Tailed Kitsune Tails & Carrier Rigging", "print_qty": 1,
                 "ref_file": "02_taihou_shinano_direct_official_shinano_default.png", "crop_frac": (0.02, 0.10, 0.98, 0.94),
                 "reason": "Soft fur tails & oversized carrier deck rigging excluded from rigid garment hardware kit."},
            ],
        },
        {
            "code": "C008",
            "slug": "Atago_Takao",
            "name": "IJN Atago & IJN Takao (Sakura Naval Officer Default)",
            "palette": ["#DBB04C", "#263044"],
            "notes": (
                "Canonical Sakura Empire Default Naval Officer Uniforms duo kit. Includes head-curved 16-petal Imperial "
                "Chrysanthemum & fouled-anchor cap crest with Sakura wreath, shoulder-contoured pentagonal Sakura cruiser "
                "epaulets (distinct from USN fringed boards), pierced Mokko-gata katana tsuba belt-hook medallion, and officer trim."
            ),
            "plate_groups": [
                ("main", "Sakura Brass Gold Hardware", "#DBB04C", 1),
                ("accent", "Imperial Navy Accent Hardware", "#263044", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Sakura_Cap_Chrysanthemum_Anchor_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False,
                 "zone": "Officer Peaked Cap Front", "mount": "Twin MW_66 Curved Underside Cap-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c008_h01_sakura_cap_chrysanthemum_anchor_crest},
                {"id": "H02", "slug": "Swept_Sakura_Tassel_Shoulder_Board_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": False,
                 "zone": "White Uniform Shoulders", "mount": "Twin Curved Underside Shoulder-Strap Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c008_h02_sakura_officer_shoulder_epaulet},
                {"id": "H03", "slug": "Katana_Belt_Hook_Tsuba_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Hip Belt / Katana Suspension", "mount": "28mm Belt Pass-Through Slot + Ø8.2mm Magnet Pocket",
                 "plate_group": "accent", "builder": build_c008_h03_katana_belt_hook_tsuba_medallion},
                {"id": "P01", "slug": "Sakura_Naval_Coat_Button", "qty": 10, "curved": False, "symmetric": True,
                 "zone": "White Officer Tunic Front", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c008_p01_sakura_coat_button},
                {"id": "P02", "slug": "Officer_Collar_Rank_Tab", "qty": 4, "curved": False, "symmetric": False,
                 "zone": "High Mandarin Collar Tabs", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "accent", "builder": build_c008_p02_officer_collar_rank_tab},
                {"id": "P03", "slug": "Naval_Belt_Keeper_Plaque", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Officer Waist Belt Keepers", "mount": "Twin Flush Z=0 Recessed Stitch Tunnels",
                 "plate_group": "main", "builder": build_c008_p03_naval_belt_keeper},
            ],
            "flagged": [
                {"name": "IJN Takao & Atago Katana Blade & Heavy Cruiser Rigging", "print_qty": 1,
                 "ref_file": "02_atago_takao_direct_official_takao_default.png", "crop_frac": (0.0, 0.18, 1.0, 0.88),
                 "reason": "Full-length katana weapon & oversized ship rigging excluded (0 giant weapons rule)."},
            ],
        },
        {
            "code": "C009",
            "slug": "Bismarck_Hindenburg",
            "name": "KMS Bismarck & Hindenburg (Iron Blood Flagship Default)",
            "palette": ["#D8AE48", "#1E2028"],
            "notes": (
                "Canonical Iron Blood Default Flagship Admiral Uniform hardware kit. Features curved 7-feather Grand "
                "Flagship Eagle-Cross admiral hat crest, shoulder-contoured 3-lame sharp-angled gothic admiral pauldrons, "
                "ornate baroque Iron-Cross cape chain clasps, flagship collar crosses, cuff medallions, and heavy coat buttons."
            ),
            "plate_groups": [
                ("main", "Imperial Iron Gold Hardware", "#D8AE48", 1),
                ("accent", "Obsidian Flagship Armor Hardware", "#1E2028", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Flagship_Eagle_Cross_Hat_Crest_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": False,
                 "zone": "Admiral Peaked Cap Front", "mount": "Twin MW_66 Curved Underside Hat-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c009_h01_flagship_eagle_cross_hat_crest},
                {"id": "H02", "slug": "Gothic_Flagship_Shoulder_Pauldron_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Admiral Coat Shoulders", "mount": "Twin 25mm Curved Underside Armor-Strap Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c009_h02_gothic_flagship_shoulder_pauldron},
                {"id": "H03", "slug": "Baroque_Iron_Cross_Cape_Chain_Clasp", "qty": 2, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Greatcoat Cape / Collar Chains", "mount": "Recessed 28mm Brooch Bay + Ø8.2mm Magnet + Chain Loop",
                 "plate_group": "main", "builder": build_c009_h03_baroque_iron_cross_cape_chain_clasp},
                {"id": "P01", "slug": "Flagship_Collar_Cross_Insignia", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Admiral Greatcoat Collar", "mount": "Flush Ø6.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c009_p01_flagship_collar_cross},
                {"id": "P02", "slug": "Admiral_Cuff_Shield_Medallion", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Greatcoat Sleeve Cuffs", "mount": "Flush Z=0 Recessed Sew-In Stitch Tunnel",
                 "plate_group": "accent", "builder": build_c009_p02_admiral_cuff_medallion},
                {"id": "P03", "slug": "Heavy_Admiral_Coat_Button", "qty": 10, "curved": False, "symmetric": True,
                 "zone": "Double-Breasted Greatcoat Front", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "main", "builder": build_c009_p03_heavy_admiral_coat_button},
            ],
            "flagged": [
                {"name": "KMS Bismarck Flagship Banner Lance & Dragon Rigging", "print_qty": 1,
                 "ref_file": "01_bismarck_hindenburg_direct_official_bismarck_defaul.png", "crop_frac": (0.0, 0.16, 1.0, 0.88),
                 "reason": "2m banner polearm & giant battleship rigging excluded from wearable uniform hardware kit."},
            ],
        },
        {
            "code": "C010",
            "slug": "Unicorn_Laffey_II",
            "name": "HMS Unicorn & USS Laffey II (Default Ribbon/Star Uniforms)",
            "palette": ["#E2E6F2", "#E2BE5C"],
            "notes": (
                "Canonical Royal Navy / Eagle Union Default Ribbon & Star Uniforms duo kit. Features Laffey's curved "
                "tall origami-ribbon bunny-tech hairband frame, Unicorn's sculpted angel-winged spiral-horn chest brooch, "
                "Eagle Union twin-star pleated sailor bow waist clasp, plus twin-star hairclips, sailor buttons, and star drops."
            ),
            "plate_groups": [
                ("main", "Pastel Pearl Silver Hardware", "#E2E6F2", 1),
                ("accent", "Royal Star Gold Hardware", "#E2BE5C", 2),
            ],
            "parts": [
                {"id": "H01", "slug": "Star_Ribbon_Bunny_Tech_Hairband_Curved", "qty": 1, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Head / Tech-Ribbon Hairband", "mount": "3x MW_66 Curved Underside Wig-Clip Bridges",
                 "plate_group": "main", "needs_supports": True, "builder": build_c010_h01_star_ribbon_bunny_tech_hairband},
                {"id": "H02", "slug": "Unicorn_Winged_Crest_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True,
                 "zone": "Chest / Sailor Ribbon Center", "mount": "Recessed 28mm Brooch Pin Bay + Ø8.2mm Magnet Pocket",
                 "plate_group": "accent", "builder": build_c010_h02_unicorn_winged_crest_brooch},
                {"id": "H03", "slug": "Twin_Star_Sailor_Bow_Waist_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": False,
                 "zone": "Waist Sailor Bow Centerpiece", "mount": "Recessed 32mm Brooch Pin Bay + Twin Ø8.2mm Magnets",
                 "plate_group": "main", "builder": build_c010_h03_twin_star_bow_waist_clasp},
                {"id": "H04", "slug": "Sailor_Ribbon_Armband_Crest_Curved", "qty": 2, "hero": True, "curved": True, "symmetric": True,
                 "zone": "Sailor Sleeve Armbands", "mount": "Twin 20mm Curved Underside Elastic Bridges",
                 "plate_group": "accent", "needs_supports": True, "builder": build_c010_h04_sailor_ribbon_armband_crest},
                {"id": "P01", "slug": "Twin_Star_Hairclip", "qty": 4, "curved": False, "symmetric": False,
                 "zone": "Side Hair & Ribbon Clips", "mount": "Recessed MW_66 Rear Hair-Clip Tunnel",
                 "plate_group": "accent", "builder": build_c010_p01_twin_star_hairclip},
                {"id": "P02", "slug": "Sailor_Collar_Star_Button", "qty": 8, "curved": False, "symmetric": True,
                 "zone": "Sailor Collar & Skirt Trim", "mount": "Flush Z=0 Recessed Shank Stitch Tunnel",
                 "plate_group": "accent", "builder": build_c010_p02_sailor_collar_button},
                {"id": "P03", "slug": "Ribbon_Star_Drop_Finial", "qty": 4, "curved": False, "symmetric": True,
                 "zone": "Bow Tails & Cuff Drops", "mount": "Top Jump-Ring Eyelet + Flush Rear Stitch Tunnel",
                 "plate_group": "main", "builder": build_c010_p03_ribbon_star_drop_finial},
                {"id": "P04", "slug": "Unicorn_Cuff_Bow_Star_Clasp", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Sailor Sleeve Cuffs", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c010_p04_unicorn_cuff_bow_clasp},
                {"id": "P05", "slug": "Sailor_Collar_Star_Shield_Patch", "qty": 2, "curved": False, "symmetric": True,
                 "zone": "Sailor Sleeve / Back Collar Patch", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "accent", "builder": build_c010_p05_sailor_collar_star_shield},
                {"id": "P06", "slug": "Laffey_Sailor_Beret_Star_Medallion", "qty": 1, "curved": False, "symmetric": True,
                 "zone": "Sailor Cap / Ribbon Sash Center", "mount": "Flush Ø8.2mm Rear Magnet Pocket",
                 "plate_group": "main", "builder": build_c010_p06_laffey_hat_star_medallion},
            ],
            "flagged": [
                {"name": "HMS Unicorn Plush Yuni & USS Laffey II Destroyer Rigging", "print_qty": 1,
                 "ref_file": "01_unicorn_laffey_ii_direct_official_unicorn_default.png", "crop_frac": (0.08, 0.25, 0.92, 0.92),
                 "reason": "Soft plush companion & oversized destroyer rigging excluded from rigid garment accessory kit."},
            ],
        },
    ]


# ===========================================================================
# 13. Visual Proof Collage Builder & Cross-Part SHA Deduplication Check
# ===========================================================================
def build_heroes_collage(series_root: Path, out_jpg: Path) -> Path | None:
    """Stitch all 10 `05_MW_111_C*_Bespoke_Heroes_Proof.png` boards into ONE compact 1280px visual review sheet."""
    boards = sorted(series_root.glob("C*/07_Real_Print_Photos/05_MW_111_C*_Bespoke_Heroes_Proof.png"))
    if not boards:
        return None
    cols = 2
    rows = (len(boards) + cols - 1) // cols
    tw = 640
    # Preserve natural 2x2 hero board aspect (~1240x726 -> 640x375)
    th = 380
    hdr = 44
    canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hdr], fill=(26, 32, 48))
    draw.text(
        (14, 13),
        f"MW_111 AZUR LANE (DEFAULT NAVAL) - COMPLETE HEROES VISUAL QA COLLAGE ({len(boards)} Characters)",
        fill=(255, 226, 128),
    )
    for i, bp in enumerate(boards):
        r, c = divmod(i, cols)
        im = Image.open(bp).convert("RGB")
        im.thumbnail((tw - 8, th - 8), Image.Resampling.LANCZOS)
        x0 = c * tw + (tw - im.width) // 2
        y0 = hdr + r * th + (th - im.height) // 2
        canvas.paste(im, (x0, y0))
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, quality=88)
    return out_jpg


def audit_p_part_sha_uniqueness(series_root: Path) -> list[tuple[str, list[str]]]:
    """Verify zero unflagged duplicate P* STL files exist across all characters in MW_111."""
    sha_map: dict[str, list[str]] = {}
    for stl in sorted(series_root.glob("C*/05_Final_STL_Under500k/*_P*_*.stl")):
        h = hashlib.sha256(stl.read_bytes()).hexdigest()
        sha_map.setdefault(h, []).append(f"{stl.parents[1].name}/{stl.name}")
    return [(h, files) for h, files in sha_map.items() if len(files) >= 2]


def clean_stale_mw111_assets(series_root: Path, codes: set[str] | None = None, clean_refs_codes: set[str] | None = None) -> None:
    """Clean superseded STLs, stale flagged crops, and purged alt-skin/placeholder refs prior to rebuild."""
    stale_stl_tokens = (
        "Maid_Apron_Baroque_Belt_Plaque",
        "Cheshire_Carrier_Waist_Buckle",
        "SciFi_Naval_Hip_Belt_Buckle",
        "Black_Dragon_Cyber_Armband",
        "Sakura_Officer_Shoulder_Epaulet",
    )
    for cdir in sorted(series_root.glob("C*")):
        c_code = cdir.name.split("_", 1)[0].upper()
        if codes and c_code not in codes:
            continue
        # Clean stale flagged crops so renamed/re-cropped boards never leave orphan files
        fdir = cdir / "01_Reference_Photos" / "FLAGGED_FOR_MANUAL_SCULPT"
        if fdir.exists():
            for fp in list(fdir.iterdir()):
                if fp.is_file():
                    fp.unlink(missing_ok=True)
        # Clean superseded renamed hero STLs so 05_Final_STL_Under500k/ has zero orphans
        sdir = cdir / "05_Final_STL_Under500k"
        if sdir.exists():
            for sp in list(sdir.iterdir()):
                if sp.is_file() and any(tok in sp.name for tok in stale_stl_tokens):
                    sp.unlink(missing_ok=True)
        # Clean reference directory completely for characters whose ref list was purged/updated
        if clean_refs_codes and c_code in clean_refs_codes:
            rdir = cdir / "01_Reference_Photos"
            if rdir.exists():
                for rp in list(rdir.iterdir()):
                    if rp.is_file():
                        rp.unlink(missing_ok=True)


# ===========================================================================
# 14. Main CLI Orchestrator
# ===========================================================================
def main() -> None:
    t_start = time.time()
    ap = argparse.ArgumentParser(description="MW_111 Azur Lane (Default Naval) C001-C010 Complete Pipeline")
    ap.add_argument("--pull-refs-only", action="store_true", help="Only pull canonical references & proof sheet")
    ap.add_argument("--skip-refs", action="store_true", help="Skip pulling references if already present")
    ap.add_argument("--no-render", action="store_true", help="Skip Blender 5.2 renders for fast CAD QA")
    ap.add_argument("--only", nargs="*", help="Build only specific character codes (e.g. C001 C005)")
    args = ap.parse_args()

    series_root = get_series_root(SERIES_CODE)
    only_set = {c.strip().upper() for c in (args.only or []) if c.strip()}

    # Step 1: Canonical Reference Pull (zero alt-skins!)
    if not args.skip_refs:
        clean_stale_mw111_assets(
            series_root,
            codes=only_set or None,
            clean_refs_codes=(only_set if only_set else {"C007", "C008", "C009", "C010"}),
        )
        queries = get_mw111_ref_queries()
        if only_set:
            queries = [q for q in queries if q.code in only_set]
        proof = Path(tempfile.gettempdir()) / "mw111_azurlane_refs_proof.png"
        res = pull_series_references(SERIES_CODE, queries, proof_out=proof, max_imgs_per_char=6)
        found = sum(1 for r in res.values() if r["status"] == "FOUND")
        print(f"\n[REFS DONE] {found}/{len(res)} canonical characters verified. Proof: {proof}", flush=True)
        if args.pull_refs_only:
            return
    else:
        clean_stale_mw111_assets(series_root, codes=only_set or None, clean_refs_codes=None)

    # Step 2: Build Character Kits (`strict_qa=True`)
    specs = get_mw111_character_specs()
    if only_set:
        specs = [s for s in specs if s["code"] in only_set]

    summaries: list[dict] = []
    for spec in specs:
        man = run_series_character_build(
            SERIES_CODE,
            spec,
            render_blender=not args.no_render,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,
        )
        summaries.append(man)

    # Step 3: Rebuild MW_111 Series Index & Run Distinctness + SHA Uniqueness Audits
    idx_md = rebuild_series_index(SERIES_CODE)
    dist = audit_series_distinctness(series_root)
    p_dups = audit_p_part_sha_uniqueness(series_root)

    print(f"\n{'='*78}", flush=True)
    print(f"[SERIES INDEX] Rebuilt: {idx_md}", flush=True)
    print(
        f"[DISTINCTNESS] Passed={dist['passed']} | Chars={dist['characters_scanned']} | "
        f"Heroes={dist['heroes_scanned']} | Duplicates={len(dist['duplicates'])}",
        flush=True,
    )
    if dist["duplicates"]:
        for dup in dist["duplicates"]:
            print(f"  [DUP HERO!] {dup}", flush=True)
    print(f"[P-PART SHA UNIQUENESS] Duplicate P* groups: {len(p_dups)}", flush=True)
    if p_dups:
        for h, flist in p_dups:
            print(f"  [DUP P*!] {h[:12]}: {flist}", flush=True)

    # Step 4: Stitch Compact 1280px Heroes Collage for Visual Inspection
    if not args.no_render:
        collage_p = Path(tempfile.gettempdir()) / "mw111_heroes_collage.jpg"
        built_c = build_heroes_collage(series_root, collage_p)
        if built_c:
            print(f"[COLLAGE] Saved 1280px Heroes QA Collage: {built_c}", flush=True)

    print(f"[ALL DONE] MW_111 completed {len(summaries)} characters in {time.time() - t_start:.1f}s!", flush=True)
    if not dist["passed"] or p_dups:
        sys.exit(1)


if __name__ == "__main__":
    main()
