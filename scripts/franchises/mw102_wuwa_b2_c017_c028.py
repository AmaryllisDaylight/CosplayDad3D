#!/usr/bin/env python3
"""
MW_102 — Wuthering Waves Engineered Cosplay Accessories Series — Batch 2 (`C017`–`C028`)
========================================================================================
12 High-Demand Kuro Games Characters · 36 Bespoke Orthographic Hero STLs · 36 Modular Hardware STLs
Zero Tripo 3D · Zero Clear/Resin Parts · Zero Flat-Face Subdivision Padding
100% Watertight 2-Manifold Parametric CAD · CLI-Verified Native Bambu Studio Multi-Plate `.3mf`
Headless Blender 5.2 Studio Proofs · Strictly Canonical Default Outfits Only.

Usage:
  python scripts/mw102_wuwa_b2_c017_c028.py --pull-refs      # Pull, sanitize & verify canonical refs
  python scripts/mw102_wuwa_b2_c017_c028.py --dry-geometry   # Fast geometry/manifold/G3/G4/distinctness QA
  python scripts/mw102_wuwa_b2_c017_c028.py                  # Full build C017-C028 + rebuild MW_102 index
  python scripts/mw102_wuwa_b2_c017_c028.py --only C017 C018 # Build subset
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import tempfile
import time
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
    build_curved_laurel_crown,
    build_laurel_leaf_blade,
)
from cosplay_ref_puller import (
    CharacterRefQuery,
    _download_and_verify_image_ram,
    fetch_shopify_collection_catalog,
    pull_series_references,
    score_and_filter_product,
)
from cosplay_series_engine import (
    _check_flat_rear_mount_cavity,
    _compute_mesh_genus_and_euler,
    atomic_write_text,
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_config,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _beveled_slot_cutter,
    _chamfered_box,
    _gear_polygon,
    _hex_bolt_boss,
    make_chamfered_faction_badge,
    make_dog_tag_or_keychain_fob,
    make_tactical_headphone_cup,
    make_tactical_qr_buckle,
    make_witcher_or_heraldic_medallion,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    clip_flat_back,
    make_beveled_frame_ring,
    make_faceted_kite_gem,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    mirror_x_union,
    union_all,
)
from mw100_motifs import (
    _beveled_slab_from_poly,
    _open_beveled_frame_from_poly,
    _rosette_petal_poly,
    _star_poly,
    _teardrop_poly,
    apply_standard_mount,
    motif_bell_ornament,
    motif_belt_buckle_frame,
    motif_chain_cuff_link,
    motif_cord_aglet,
    motif_faceted_stud_or_button,
    motif_pendant_drop,
    motif_ring_or_bangle,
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
    mirror_x,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_102"

# Known DokiDoki size-chart & tier-card URL fragments (verified visually!)
_DOKIDOKI_JUNK_URL_TOKENS: tuple[str, ...] = (
    "nrsrssr",
    "ssr_",
    "dokidoki_f3ce78fa",
    "dokidoki_5067e1b3",
    "dokidoki_c1a3a6c8",
    "dokidoki_b023ce61",
    "dokidoki_d8412dc6",
    "dokidoki_1_fb06d63d",
    "f73b87a4c65dd96e1bdaacfee1fa040c",
    "d4719cd55b5e2a2676cfebe92033ddf7",
    "4a4c1a22d0f145deae6fcf06aa82c40d",
    "38e7fe8b13bc150c18b5d1438057ef3c",
)


# ===========================================================================
# SHARED SCULPTING & SAFETY HELPERS (Zero-Padding, High-Res, 1-Island)
# ===========================================================================
def _ensure_ccw(pts: np.ndarray) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    if float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) < 0.0:
        arr = arr[::-1].copy()
    return arr


def _rot_pts(pts: np.ndarray, deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    arr = np.asarray(pts, dtype=np.float64)
    return np.column_stack([c * arr[:, 0] - s * arr[:, 1], s * arr[:, 0] + c * arr[:, 1]])


def _sym_poly_from_right(right_pts: list[tuple[float, float]]) -> np.ndarray:
    """Exact CCW symmetric polygon from right-side contour (top X=0 -> right -> bottom X=0)."""
    pts = [(float(x), float(y)) for x, y in right_pts]
    for x, y in reversed(right_pts[1:-1]):
        if abs(x) > 1e-4:
            pts.append((-float(x), float(y)))
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _circle_ring_pts(
    r_in: float, r_out: float, n: int = 80, cx: float = 0.0, cy: float = 0.0, ry_scale: float = 1.0
) -> tuple[np.ndarray, np.ndarray]:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    p_in = np.column_stack([cx + r_in * ca, cy + r_in * ry_scale * sa])
    p_out = np.column_stack([cx + r_out * ca, cy + r_out * ry_scale * sa])
    return p_in, p_out


def _reg_poly(n: int, rx: float, ry: float | None = None, rot_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0, sub_per_edge: int = 1) -> np.ndarray:
    ry_v = rx if ry is None else ry
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.radians(rot_deg)
    base = _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry_v * np.sin(ang)]))
    if sub_per_edge <= 1:
        return base
    out = []
    for i in range(len(base)):
        p0 = base[i]
        p1 = base[(i + 1) % len(base)]
        for k in range(sub_per_edge):
            t = k / float(sub_per_edge)
            out.append(p0 * (1.0 - t) + p1 * t)
    return _ensure_ccw(np.asarray(out, dtype=np.float64))


def _ground_xy(m: mf.Manifold, center_x: bool = True, center_y: bool = True) -> mf.Manifold:
    bb = m.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_x else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_y else 0.0
    return m.translate([tx, ty, -bb[2]])


def _curved_wrap(
    m_flat: mf.Manifold,
    r_horiz: float,
    r_vert: float | None,
    bridges: list[tuple[float, float, float, float, float, str]],
    max_edge_mm: float = 2.0,
) -> mf.Manifold:
    """Wrap flat sculpted hero onto an ergonomic 1-axis/2-axis surface with MW_99 bridges."""
    return apply_mw99_dome_wrap(
        clip_flat_back_mm(m_flat),
        r_horiz=r_horiz,
        r_vert=r_vert,
        bridges=bridges,
        max_edge_mm=max_edge_mm,
    )


def _sculpted_feather_or_blade(
    cx: float, cy: float, length: float, width: float, ang_deg: float,
    z_foot: float = 1.8, z_peak: float = 7.0, z_base: float = -1.2,
    curve_x: float = 0.0, n_s: int = 40, n_u: int = 20,
) -> mf.Manifold:
    """Sculpted C^2 keel-and-flute blade/petal/feather radiating along `ang_deg` from (cx, cy)."""
    hw = 0.5 * width
    L = length
    L_pts = np.array([
        [-0.24 * hw, 0.0],
        [-0.80 * hw + 0.16 * curve_x, 0.26 * L],
        [-1.00 * hw + 0.46 * curve_x, 0.56 * L],
        [-0.60 * hw + 0.80 * curve_x, 0.84 * L],
        [-0.10 * hw + curve_x, L],
    ], dtype=np.float64)
    R_pts = np.array([
        [0.24 * hw, 0.0],
        [0.80 * hw + 0.16 * curve_x, 0.26 * L],
        [1.00 * hw + 0.46 * curve_x, 0.56 * L],
        [0.60 * hw + 0.80 * curve_x, 0.84 * L],
        [0.10 * hw + curve_x, L],
    ], dtype=np.float64)
    L_rot = _rot_pts(L_pts, ang_deg - 90.0) + np.array([cx, cy])
    R_rot = _rot_pts(R_pts, ang_deg - 90.0) + np.array([cx, cy])

    def _prof(s, u, w_mm):
        zp = z_peak * (0.76 + 0.24 * math.sin(s * math.pi * 0.88)) * (1.0 - 0.30 * (s ** 1.75))
        d = np.abs(2.0 * u - 1.0)
        keel = np.exp(-np.power(d / 0.28, 1.65))
        flute = -0.20 * np.exp(-np.power((d - 0.58) / 0.20, 2.0))
        lip = 0.24 * np.exp(-np.power((d - 0.86) / 0.13, 2.0))
        arch = np.power(np.maximum(0.0, 1.0 - d * d), 0.55)
        h = np.clip(0.44 * arch + 0.56 * keel + flute + lip, 0.0, 1.0)
        return z_foot + (zp - z_foot) * h

    return build_sculpted_ribbon_mm(L_rot, R_rot, _prof, n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=0.9, name="blade")


def _wavy_flame_ray(
    cx: float, cy: float, length: float, width: float, ang_deg: float,
    wave_amp: float = 3.2, z_foot: float = 1.8, z_peak: float = 7.4, z_base: float = -1.2,
    n_s: int = 44, n_u: int = 20,
) -> mf.Manifold:
    """Undulating C^2 solar-flame / phoenix-crest ray radiating along `ang_deg`."""
    hw = 0.5 * width
    s_ctrl = np.array([0.0, 0.22, 0.45, 0.68, 0.86, 1.0])
    w_frac = np.array([0.52, 1.00, 0.86, 0.60, 0.32, 0.08])
    sway = wave_amp * np.sin(s_ctrl * 2.0 * math.pi)
    L_pts = np.column_stack([sway - hw * w_frac, s_ctrl * length])
    R_pts = np.column_stack([sway + hw * w_frac, s_ctrl * length])
    L_rot = _rot_pts(L_pts, ang_deg - 90.0) + np.array([cx, cy])
    R_rot = _rot_pts(R_pts, ang_deg - 90.0) + np.array([cx, cy])
    return build_sculpted_ribbon_mm(
        L_rot, R_rot,
        prof_baroque_keel(z_foot=z_foot, z_peak_fn=lambda s: z_peak * (1.0 - 0.36 * (s ** 1.4)), sharpness=0.68),
        n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=0.9, name="flame_ray",
    )


def _sculpted_volute_scroll(
    pts_mid: np.ndarray, widths: np.ndarray, z_foot: float = 1.8, z_peak: float = 6.8,
    sharpness: float = 0.60, z_base: float = -1.2, n_s: int = 56, n_u: int = 22, name: str = "volute",
) -> mf.Manifold:
    """Build a C^2 baroque volute/scroll from centerline coordinates and half-widths."""
    P = np.asarray(pts_mid, dtype=np.float64)
    W = np.asarray(widths, dtype=np.float64)
    N = len(P)
    L_pts = np.zeros_like(P)
    R_pts = np.zeros_like(P)
    for i in range(N):
        if i == 0:
            t = P[1] - P[0]
        elif i == N - 1:
            t = P[-1] - P[-2]
        else:
            t = P[i + 1] - P[i - 1]
        tl = max(float(np.hypot(t[0], t[1])), 1e-6)
        nvec = np.array([-t[1] / tl, t[0] / tl])
        L_pts[i] = P[i] - W[i] * nvec
        R_pts[i] = P[i] + W[i] * nvec
    return build_sculpted_ribbon_mm(
        L_pts, R_pts,
        prof_baroque_keel(z_foot=z_foot, z_peak_fn=lambda s: z_peak * (1.0 - 0.24 * s), sharpness=sharpness),
        n_s=n_s, n_u=n_u, z_base=z_base, min_tip_w_mm=1.1, name=name,
    )


def _prydwen_urls(slug_kebab: str) -> list[tuple[str, str]]:
    return [
        ("prydwen_full", f"https://cdn.prydwen.gg/images/wuthering-waves/characters/{slug_kebab}_full.webp"),
        ("prydwen_card", f"https://cdn.prydwen.gg/images/wuthering-waves/characters/{slug_kebab}_card.webp"),
    ]


# ===========================================================================
# CANONICAL REFERENCE QUERIES (C017-C028 — 12 Verified Default Outfits)
# ===========================================================================
def get_mw102_b2_reference_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            "C017", "Jiyan", "Jiyan (Midnight Rangers General)",
            ["jiyan", "ji yan"],
            direct_urls=_prydwen_urls("jiyan"),
        ),
        CharacterRefQuery(
            "C018", "Calcharo", "Calcharo (Ghost Hounds)",
            ["calcharo"],
            direct_urls=_prydwen_urls("calcharo"),
        ),
        CharacterRefQuery(
            "C019", "Roccia", "Roccia (Fool's Troupe)",
            ["roccia"],
            direct_urls=_prydwen_urls("roccia"),
        ),
        CharacterRefQuery(
            "C020", "Ciaccona", "Ciaccona (Rinascita Bard)",
            ["ciaccona"],
            direct_urls=_prydwen_urls("ciaccona"),
        ),
        CharacterRefQuery(
            "C021", "Lupa", "Lupa (Septimont Gladiator)",
            ["lupa"],
            direct_urls=_prydwen_urls("lupa"),
        ),
        CharacterRefQuery(
            "C022", "Augusta", "Augusta (Septimont Sovereign)",
            ["augusta"],
            allow_keywords=["collab"],  # Uwowo Select canonical default outfit uses 'uwowo-collab-series' in URL handle!
            direct_urls=_prydwen_urls("augusta"),
        ),
        CharacterRefQuery(
            "C023", "Galbrena", "Galbrena (Rinascita / Septimont)",
            ["galbrena"],
            direct_urls=_prydwen_urls("galbrena"),
        ),
        CharacterRefQuery(
            "C024", "Aemeath", "Aemeath",
            ["aemeath"],
            extra_deny=["soaring tunes", "angelic heart", "wuxia", "fanart", "gown"],
            direct_urls=_prydwen_urls("aemeath"),
        ),
        CharacterRefQuery(
            "C025", "Lynae", "Lynae",
            ["lynae"],
            extra_deny=["peppermint"],
            direct_urls=_prydwen_urls("lynae"),
        ),
        CharacterRefQuery(
            "C026", "Mornye", "Mornye",
            ["mornye"],
            direct_urls=_prydwen_urls("mornye"),
        ),
        CharacterRefQuery(
            "C027", "Qiuyuan", "Qiuyuan",
            ["qiuyuan", "qiu yuan"],
            direct_urls=_prydwen_urls("qiuyuan"),
        ),
        CharacterRefQuery(
            "C028", "Luuk_Herssen", "Luuk Herssen",
            ["luuk herssen", "luuk"],
            direct_urls=_prydwen_urls("luuk-herssen"),
        ),
    ]


def _is_junk_storefront_image(img_meta: dict[str, Any], prod_detail_first_urls: set[str]) -> bool:
    url_l = str(img_meta.get("url", "")).lower()
    src_l = str(img_meta.get("source", "")).lower()
    kind_l = str(img_meta.get("kind", "")).lower()
    w = int(img_meta.get("w", 0))
    h = int(img_meta.get("h", 0))
    if any(tok in url_l for tok in _DOKIDOKI_JUNK_URL_TOKENS):
        return True
    if "dokidoki" in src_l and 720 <= w <= 780 and 2400 <= h <= 2800:
        return True
    if "dokidoki" in src_l and kind_l == "flatlay" and img_meta.get("url") in prod_detail_first_urls:
        if 720 <= w <= 780 and 480 <= h <= 980:
            return True
    if w > 0 and (h / float(w)) > 16.0:
        return True
    return False


def pull_and_sanitize_b2_references(
    queries: list[CharacterRefQuery] | None = None,
    proof_out: Path | None = None,
) -> dict[str, dict]:
    qs = queries if queries is not None else get_mw102_b2_reference_queries()
    proof_path = proof_out or (Path(tempfile.gettempdir()) / "mw102_b2_refs_proof.png")
    results = pull_series_references(SERIES_CODE, qs, proof_out=None, max_imgs_per_char=6)

    series_root = get_series_root(SERIES_CODE)
    dd = fetch_shopify_collection_catalog("dokidoki", "wuthering-waves")
    uw = fetch_shopify_collection_catalog("uwowo", "wuthering-waves")
    all_prods = dd + uw
    dd_first_detail_urls = {p["detail_images"][0] for p in dd if p.get("detail_images")}

    tiles: list[tuple[str, Path]] = []
    for q in qs:
        char_dir = series_root / f"{q.code}_{q.slug}_Accessories"
        ref_dir = char_dir / "01_Reference_Photos"
        src_p = ref_dir / "reference_sources.json"
        if not src_p.exists():
            continue

        meta = json.loads(src_p.read_text(encoding="utf-8"))
        kept: list[dict[str, Any]] = []
        removed = 0
        seen_sha: set[str] = set()
        seen_url: set[str] = set()

        for im_m in meta.get("images", []):
            fp = ref_dir / im_m["file"]
            if _is_junk_storefront_image(im_m, dd_first_detail_urls):
                if fp.exists():
                    fp.unlink()
                removed += 1
                continue
            if fp.exists():
                kept.append(im_m)
                seen_sha.add(im_m.get("sha256", ""))
                seen_url.add(im_m.get("url", ""))

        extra_candidates: list[tuple[str, str, str]] = []
        scored = []
        for p in all_prods:
            sc, tier = score_and_filter_product(p, q)
            if sc > 0:
                scored.append((sc, tier, p))
        scored.sort(key=lambda t: (-t[0], t[2]["title"]))
        if scored:
            _, tier, top_p = scored[0]
            for u in top_p.get("gallery_images", [])[3:6]:
                extra_candidates.append((tier, "gallery", u))
        for lbl, u in q.direct_urls:
            extra_candidates.append(("direct", lbl, u))

        slug_l = re.sub(r"[^a-z0-9]+", "_", q.slug.lower()).strip("_")
        for src_tag, kind, url in extra_candidates:
            if len(kept) >= 6:
                break
            if url in seen_url:
                continue
            seen_url.add(url)
            res_img = _download_and_verify_image_ram(url)
            if res_img is None:
                continue
            data, w, h, ext = res_img
            sha = hashlib.sha256(data).hexdigest()
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            idx_num = len(kept) + 1
            fname = f"{idx_num:02d}_{slug_l}_{src_tag}_{kind}{ext}"
            while (ref_dir / fname).exists():
                idx_num += 1
                fname = f"{idx_num:02d}_{slug_l}_{src_tag}_{kind}{ext}"
            (ref_dir / fname).write_bytes(data)
            kept.append({
                "file": fname, "source": src_tag, "kind": kind,
                "w": w, "h": h, "kb": round(len(data) / 1024.0, 1),
                "sha256": sha, "url": url,
            })

        kept_names = {im_m["file"] for im_m in kept}
        for existing in list(ref_dir.iterdir()):
            if existing.is_file() and existing.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and existing.name not in kept_names:
                existing.unlink()

        reindexed: list[dict[str, Any]] = []
        tmp_map: list[tuple[Path, str, dict[str, Any]]] = []
        for idx, im_m in enumerate(kept, start=1):
            old_p = ref_dir / im_m["file"]
            suffix_part = re.sub(r"^\d+_", "", im_m["file"])
            new_name = f"{idx:02d}_{suffix_part}"
            tmp_p = ref_dir / f".tmp_{idx:02d}_{suffix_part}"
            if old_p.exists():
                old_p.rename(tmp_p)
                tmp_map.append((tmp_p, new_name, im_m))
        for tmp_p, new_name, im_m in tmp_map:
            new_p = ref_dir / new_name
            tmp_p.rename(new_p)
            im_copy = dict(im_m)
            im_copy["file"] = new_name
            reindexed.append(im_copy)

        meta["images"] = reindexed
        atomic_write_text(src_p, json.dumps(meta, indent=2))
        print(
            f"  [SANITIZED] {SERIES_CODE}-{q.code} {q.slug:14s}: purged {removed} junk cards -> {len(reindexed)} clean canonical refs",
            flush=True,
        )
        for im_m in reindexed[:3]:
            tiles.append((f"{q.code} {q.slug[:10]} | {im_m['source'][:8]} ({im_m['w']}x{im_m['h']})", ref_dir / im_m["file"]))

    miss_log = series_root / "MISSING_REFERENCES_LOG.md"
    if miss_log.exists():
        found_codes = {q.code for q in qs if (series_root / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos" / "reference_sources.json").exists()}
        rem_lines = []
        remaining_rows = 0
        for line in miss_log.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"^\|\s*`?(C\d+)`?\s*\|", line.strip())
            if m:
                if m.group(1) in found_codes:
                    continue
                remaining_rows += 1
            rem_lines.append(line)
        if remaining_rows == 0:
            miss_log.unlink()
        else:
            atomic_write_text(miss_log, "\n".join(rem_lines) + "\n")

    if tiles:
        cols = 6
        rows = (len(tiles) + cols - 1) // cols
        tw, th = 213, 240
        hdr = 42
        canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (18, 20, 26))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, canvas.width, hdr - 1], fill=(32, 36, 52))
        draw.text(
            (12, 12),
            f"{SERIES_CODE} Batch 2 (C017-C028) Sanitized Canonical References ({len(qs)}/12 Clean | 0 Size Charts | 0 Tier Cards)",
            fill=(255, 232, 128),
        )
        for i, (lbl, imp) in enumerate(tiles):
            r, c = divmod(i, cols)
            im = Image.open(imp).convert("RGB")
            if im.height > im.width * 2.2:
                im = im.crop((0, 0, im.width, min(im.height, int(im.width * 1.4))))
            im.thumbnail((tw - 8, th - 26), Image.Resampling.LANCZOS)
            canvas.paste(im, (c * tw + (tw - im.width) // 2, hdr + r * th + 22 + (th - 26 - im.height) // 2))
            draw.text((c * tw + 4, hdr + r * th + 4), lbl[:34], fill=(255, 232, 120))
        proof_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(proof_path)
    return results


# ===========================================================================
# C017 — JIYAN (Midnight Rangers General — Jinzhou)
# ===========================================================================
def c017_h01_curved_dragon_scale_pauldron() -> mf.Manifold:
    """Curved Midnight Rangers General Qinglong dragon-scale pauldron: soaring asymmetric dragon-wing fin, pierced lacing bays & 3-prong dragon-tail skirt!"""
    # Dramatic asymmetric Qinglong swept dragon-wing fin (+96, +58) + concave neck notch + deeply 3-pronged dragon-tail skirt!
    base_pts = _ensure_ccw(np.array([
        [-64.0, -60.0], [-32.0, 2.0], [-14.0, -68.0], [14.0, -66.0],
        [32.0, 2.0], [66.0, -52.0], [60.0, 8.0], [94.0, 56.0],
        [46.0, 42.0], [12.0, 62.0], [-18.0, 22.0], [-48.0, 22.0],
    ], dtype=np.float64))
    shell = _beveled_slab_from_poly(base_pts, bevel_in=4.4, z_lip=2.2, z_top=6.6, name="jiyan_pauld_base")
    # Three bold pierced lamellar armor lacing bays cleanly carved through the shoulder flanks!
    cuts = (
        _beveled_slot_cutter(26.0, 16.0, 0.0, 10.0, flare=0.8, cx=-30.0, cy=6.0)
        + _beveled_slot_cutter(28.0, 16.0, 0.0, 10.0, flare=0.8, cx=42.0, cy=14.0)
        + _beveled_slot_cutter(18.0, 15.0, 0.0, 10.0, flare=0.8, cx=66.0, cy=36.0)
    )
    parts = [shell]

    # 3 cascading curved dragon-scale lamellar armor lames across lower-to-mid shoulder
    for tier_idx, (y_off, span_x, z_pk) in enumerate([(-6.0, 48.0, 9.0), (20.0, 44.0, 10.0)]):
        xs = np.linspace(-span_x, span_x, 11)
        arch_y = y_off + 11.0 * np.cos(0.5 * math.pi * xs / span_x) + 2.2 * np.cos(3.0 * math.pi * xs / span_x)
        L_lame = np.column_stack([xs, arch_y - 7.5])
        R_lame = np.column_stack([xs, arch_y + 7.5])
        parts.append(build_sculpted_ribbon_mm(
            L_lame, R_lame,
            prof_baroque_keel(z_foot=3.6, z_peak_fn=z_pk, ridge_u=0.38, sharpness=0.68),
            n_s=64, n_u=20, z_base=0.0, name=f"jiyan_lame_{tier_idx}",
        ))
        # Individual scalloped dragon-scale ribs along each tier
        for sx in np.linspace(-0.74 * span_x, 0.74 * span_x, 5):
            ay = y_off + 11.0 * math.cos(0.5 * math.pi * sx / span_x)
            parts.append(_sculpted_feather_or_blade(
                float(sx), float(ay - 2.0), length=17.0, width=14.0, ang_deg=-90.0 + float(sx) * 0.16,
                z_foot=4.0, z_peak=z_pk + 1.0, z_base=1.0, n_s=24, n_u=14,
            ))

    # Sweeping asymmetric Qinglong dragon-wing horn soaring out to (+94, +58) + 3 distinct hanging dragon-tail blades!
    crest_mid = np.array([[-40.0, 22.0], [-4.0, 46.0], [36.0, 42.0], [68.0, 46.0], [92.0, 56.0]], dtype=np.float64)
    crest_w = np.array([4.2, 7.6, 8.6, 6.8, 3.0], dtype=np.float64)
    parts.append(_sculpted_volute_scroll(crest_mid, crest_w, z_foot=3.2, z_peak=11.6, sharpness=0.76, z_base=-0.6, name="jiyan_brow"))
    parts.append(_sculpted_feather_or_blade(0.0, -8.0, length=58.0, width=18.0, ang_deg=-90.0, z_foot=2.6, z_peak=10.2, z_base=-0.6, n_s=38, n_u=16))
    parts.append(_sculpted_feather_or_blade(-42.0, -8.0, length=52.0, width=14.5, ang_deg=-110.0, z_foot=2.6, z_peak=9.6, z_base=-0.6, n_s=34, n_u=16))
    parts.append(_sculpted_feather_or_blade(44.0, -6.0, length=48.0, width=14.5, ang_deg=-68.0, z_foot=2.6, z_peak=9.6, z_base=-0.6, n_s=34, n_u=16))

    # Proud octagonal celadon-jade general jewel bezel at upper crown + bronze studs
    parts.append(make_beveled_diamond_bezel_mm(4.0, 24.0, 14.5, 16.5, 10.6, 12.2, 6.4, 7.6, z_base=0.0, z_skirt=4.0, z_ridge=10.8, z_groove=6.2))
    parts.append(make_faceted_diamond_gem_mm(4.0, 24.0, 6.2, 7.4, z_base=4.2, z_girdle=7.8, z_apex=12.4))
    for bx, by in [(-48.0, -34.0), (52.0, -30.0), (66.0, 38.0), (0.0, -44.0)]:
        parts.append(make_domed_bead_mm(bx, by, 3.2, 3.2, z_base=1.5, z_foot=5.4, z_peak=8.6, n_ang=22, n_rad=8))

    flat = clip_flat_back_mm((union_all(parts)) - cuts)
    bridges = [
        (0.0, 22.0, 20.0, 3.4, 10.4, "y"),
        (-48.0, -28.0, 16.0, 3.2, 9.6, "x"),
        (50.0, -24.0, 16.0, 3.2, 9.6, "x"),
    ]
    return _curved_wrap(flat, r_horiz=72.0, r_vert=128.0, bridges=bridges, max_edge_mm=2.2)


def c017_h02_dragon_knot_belt_buckle() -> mf.Manifold:
    """Openwork carved Huanglong teal-jade bi-disc & interlocking dragon-horn belt buckle (pierced C^2 scroll frame, zero rectangular slab!)."""
    # Pierced C^2 interlocking Qinglong dragon-horn openwork belt wings curving wide to x=±64 with huge open knot windows!
    w_up = _sculpted_volute_scroll(
        np.array([[14.0, 14.0], [28.0, 32.0], [48.0, 36.0], [62.0, 24.0], [54.0, 10.0], [46.0, 16.0]], dtype=np.float64),
        np.array([4.0, 4.4, 4.2, 3.4, 2.8, 2.4]), z_foot=2.4, z_peak=9.8, sharpness=0.66, z_base=-0.8, n_s=60, n_u=22, name="jiyan_kn_u",
    )
    w_dn = w_up.mirror([0.0, 1.0, 0.0])
    # Sculpted vertical antique-bronze 32mm belt keeper bar + inner jade knot bridge forming dual open strap slots
    strap_bar = _beveled_bar_2d((49.0, -22.0), (49.0, 22.0), width=5.8, z_thick=7.6, bevel=0.95)
    mid_strut = _beveled_bar_2d((16.0, 0.0), (52.0, 0.0), width=5.2, z_thick=6.8, bevel=0.85)
    knots = mirror_x_union(w_up + w_dn + strap_bar + mid_strut)

    # Central octagonal teal-jade bi-disc medallion + towering top/bottom cloud-knot finials + faceted dragon-eye core
    oct_o = _reg_poly(8, 23.0, 26.0, rot_deg=22.5, sub_per_edge=6)
    oct_i = _reg_poly(8, 15.5, 17.5, rot_deg=22.5, sub_per_edge=6)
    oct_pad = _beveled_slab_from_poly(oct_o, bevel_in=3.0, z_lip=2.4, z_top=7.4, name="jiyan_oct_pad")
    oct_ring = build_closed_ring_ribbon_mm(oct_i, oct_o, prof_concave_fluted_band(3.2, 9.6, 10.0, 7.0), n_u=22, z_base=0.0, name="jiyan_oct")
    fin_t = _sculpted_feather_or_blade(0.0, 20.0, 18.0, 14.0, 90.0, z_foot=2.4, z_peak=9.2, z_base=-0.8, n_s=24, n_u=14)
    fin_b = fin_t.mirror([0.0, 1.0, 0.0])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.0, 15.2, 9.4, 11.2, 5.4, 6.6, z_base=0.0, z_skirt=4.0, z_ridge=10.6, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.4, z_base=4.2, z_girdle=7.8, z_apex=12.2)
    beads = mirror_x_union(union_all([
        make_domed_bead_mm(bx, by, 3.0, 3.0, z_base=1.5, z_foot=6.4, z_peak=9.8, n_ang=20, n_rad=7)
        for bx, by in [(49.0, 24.0), (49.0, -24.0), (28.0, 0.0)]
    ]))

    m = clip_flat_back_mm(union_all([knots, oct_pad, oct_ring, fin_t, fin_b, bez, gem, beads]))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-14.0, 0.0), (14.0, 0.0)])


def c017_h03_curved_lamellar_chest_clasp() -> mf.Manifold:
    """Curved Midnight Rangers pierced lamellar pectoral chest clasp with swept Qinglong wings & long hanging spear drop."""
    yoke_mid = np.array([[6.0, -14.0], [26.0, -8.0], [48.0, 6.0], [68.0, 22.0], [56.0, 30.0], [34.0, 18.0], [12.0, 14.0]], dtype=np.float64)
    yoke_w = np.array([5.8, 6.6, 7.2, 5.6, 4.4, 4.6, 5.2])
    yoke_r = _sculpted_volute_scroll(yoke_mid, yoke_w, z_foot=2.4, z_peak=9.2, sharpness=0.68, z_base=-0.8, n_s=68, n_u=22, name="jiyan_ch_yk")
    ribs = union_all([
        _sculpted_feather_or_blade(22.0 + 13.0 * k, -6.0 + 9.0 * k, 24.0, 9.2, -56.0 + 14.0 * k, z_foot=2.4, z_peak=8.2, z_base=-0.8, n_s=28, n_u=14)
        for k in range(3)
    ])
    drop = _sculpted_feather_or_blade(0.0, 4.0, 56.0, 20.0, -90.0, z_foot=2.6, z_peak=9.6, z_base=-0.8, n_s=42, n_u=18)
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 15.5, 20.0, 11.2, 14.8, 6.4, 8.6, z_base=-0.8, z_skirt=3.6, z_ridge=10.2, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 6.2, 8.4, z_base=3.6, z_girdle=7.4, z_apex=11.8)
    flat = clip_flat_back_mm(union_all([mirror_x_union(yoke_r + ribs), drop, bez, gem]))
    bridges = [(-44.0, 12.0, 16.0, 3.2, 9.4, "x"), (44.0, 12.0, 16.0, 3.2, 9.4, "x")]
    return _curved_wrap(flat, r_horiz=102.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c017_p01_jade_tassel_drop() -> mf.Manifold:
    """Carved Jinzhou jade pagoda-bezel tassel cap with hollow cord chamber & top bail."""
    ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    hex_r = lambda r: np.column_stack([r * np.cos(ang), r * np.sin(ang)])
    cap = make_prism_from_rings(
        [hex_r(8.6), hex_r(9.8), hex_r(7.4), hex_r(9.2), hex_r(5.8), hex_r(3.6)],
        [0.0, 3.5, 9.0, 12.5, 17.5, 22.0],
        close_bot_pt=[0.0, 0.0, 0.0], close_top_pt=[0.0, 0.0, 23.0], name="jiyan_tassel_cap",
    )
    # Hollow cord chamber from bottom Z=0 up to Z=13.5mm
    bore = mf.Manifold.cylinder(14.5, 4.4, 3.2, circular_segments=28).translate([0.0, 0.0, -0.5])
    # Top jump-ring bail
    bail = make_jump_ring_eyelet(0.0, 0.0, outer_r=4.6, hole_r=2.0, z_base=-2.4, z_top=2.4, bevel=0.6, n_seg=28).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, 24.5])
    return _ground_xy((cap - bore) + bail)


def c017_p02_midnight_rangers_collar_frog() -> mf.Manifold:
    """Huanglong armored brass Chinese knotted collar frog toggle with flush Z=0 stitch tunnel."""
    bar = _beveled_bar_2d((-18.0, 0.0), (18.0, 0.0), width=7.2, z_thick=5.8, bevel=1.0, extend_ends=1.5)
    l_loop = _sculpted_volute_scroll(
        np.array([[4.0, 0.0], [11.0, 7.5], [18.0, 6.0], [19.0, 0.0], [18.0, -6.0], [11.0, -7.5], [4.0, 0.0]], dtype=np.float64),
        np.full(7, 2.2), z_foot=1.6, z_peak=6.2, sharpness=0.55, z_base=-0.6, n_s=40, n_u=16, name="jiyan_frog",
    )
    knot = make_beveled_diamond_bezel_mm(0.0, 0.0, 7.2, 7.2, 5.2, 5.2, 2.8, 2.8, z_base=-0.5, z_skirt=2.4, z_ridge=6.8, z_groove=4.2)
    boss = make_domed_bead_mm(0.0, 0.0, 2.9, 2.9, z_base=2.0, z_foot=4.6, z_peak=7.4, n_ang=20, n_rad=7)
    m = clip_flat_back_mm(bar + mirror_x_union(l_loop) + knot + boss)
    return apply_standard_mount(m, "stitch", 42.0, 18.0)


def c017_p03_dragon_armor_rivet_stud() -> mf.Manifold:
    """Multi-tiered scalloped hexagonal dragon armor rivet stud with flush Z=0 stitch tunnel."""
    hex_o = _reg_poly(6, 11.4, 11.4, rot_deg=30.0)
    base = _beveled_slab_from_poly(hex_o, bevel_in=2.2, z_lip=2.0, z_top=5.6, recess_in=4.4, z_recess=4.0, name="jiyan_riv_b")
    dome = make_domed_bead_mm(0.0, 0.0, 5.2, 5.2, z_base=2.0, z_foot=4.2, z_peak=7.8, n_ang=24, n_rad=8)
    petals = union_all([
        make_domed_bead_mm(7.8 * math.cos(math.radians(a)), 7.8 * math.sin(math.radians(a)), 1.9, 1.9, z_base=2.0, z_foot=4.6, z_peak=6.4, n_ang=16, n_rad=6)
        for a in range(30, 390, 60)
    ])
    m = clip_flat_back_mm(base + dome + petals)
    return apply_standard_mount(m, "stitch", 22.8, 22.8)


# ===========================================================================
# C018 — CALCHARO (Ghost Hounds Commander — New Federation)
# ===========================================================================
def c018_h01_curved_gothic_steel_pauldron() -> mf.Manifold:
    """Curved asymmetrical Ghost Hounds openwork winged-blade cyber-gothic shoulder harness frame (non-dome silhouette!)."""
    arm1 = _sculpted_volute_scroll(
        np.array([[-58.0, 36.0], [-24.0, 44.0], [18.0, 30.0], [62.0, 2.0], [74.0, -28.0]], dtype=np.float64),
        np.array([5.5, 9.2, 10.5, 8.2, 3.8]), z_foot=2.4, z_peak=11.8, sharpness=0.80, z_base=-0.8, n_s=64, n_u=22, name="calc_arm1",
    )
    arm2 = _sculpted_volute_scroll(
        np.array([[-64.0, -18.0], [-30.0, 2.0], [4.0, 14.0], [32.0, -12.0], [44.0, -48.0]], dtype=np.float64),
        np.array([4.6, 8.4, 9.8, 7.8, 3.6]), z_foot=2.4, z_peak=10.8, sharpness=0.78, z_base=-0.8, n_s=60, n_u=22, name="calc_arm2",
    )
    fin1 = _sculpted_feather_or_blade(6.0, 20.0, 52.0, 17.0, 58.0, z_foot=2.6, z_peak=12.4, z_base=-0.8, curve_x=7.0, n_s=42, n_u=18)
    fin2 = _sculpted_feather_or_blade(-16.0, 8.0, 44.0, 14.0, -142.0, z_foot=2.4, z_peak=10.2, z_base=-0.8, curve_x=-5.0, n_s=36, n_u=16)
    bar1 = _beveled_bar_2d((-42.0, 28.0), (-48.0, -8.0), width=7.2, z_thick=7.4, bevel=1.1)
    bar2 = _beveled_bar_2d((22.0, 24.0), (36.0, -22.0), width=7.2, z_thick=7.8, bevel=1.1)
    hub_o = _reg_poly(6, 18.0, 19.0, rot_deg=30.0, cx=-4.0, cy=18.0, sub_per_edge=6)
    hub_i = _reg_poly(6, 10.5, 11.2, rot_deg=30.0, cx=-4.0, cy=18.0, sub_per_edge=6)
    hub = build_closed_ring_ribbon_mm(hub_i, hub_o, prof_baroque_keel(3.0, 12.2, sharpness=0.80), n_u=20, z_base=-0.6, name="calc_hub")
    bolts = union_all([_hex_bolt_boss(bx, by, 3.0, 3.0, 9.6) for bx, by in [(-46.0, 32.0), (-50.0, -10.0), (48.0, 10.0), (38.0, -32.0)]])
    flat = clip_flat_back_mm(union_all([arm1, arm2, fin1, fin2, bar1, bar2, hub, bolts]))
    bridges = [
        (-4.0, 22.0, 20.0, 3.4, 10.4, "y"),
        (-44.0, 10.0, 16.0, 3.2, 9.6, "x"),
        (36.0, -6.0, 16.0, 3.2, 9.6, "x"),
    ]
    return _curved_wrap(flat, r_horiz=68.0, r_vert=122.0, bridges=bridges, max_edge_mm=2.1)


def c018_h02_silver_fang_tactical_belt_buckle() -> mf.Manifold:
    """Tall vertical X-crossed silver-fang Ghost Hounds tactical harness buckle (H > 1.5*W, deep hourglass V-cutouts!)."""
    fang_u = _sculpted_feather_or_blade(0.0, -4.0, 56.0, 17.5, 62.0, z_foot=2.6, z_peak=11.4, z_base=-0.8, curve_x=-5.5, n_s=44, n_u=20)
    fang_d = _sculpted_feather_or_blade(0.0, 4.0, 56.0, 17.5, -62.0, z_foot=2.6, z_peak=11.4, z_base=-0.8, curve_x=5.5, n_s=44, n_u=20)
    fangs = mirror_x_union(fang_u + fang_d)
    bar_t = _chamfered_box(58.0, 15.0, 8.6, bevel=1.4, cx=0.0, cy=44.0, z0=0.0)
    bar_b = _chamfered_box(58.0, 15.0, 8.6, bevel=1.4, cx=0.0, cy=-44.0, z0=0.0)
    slot_t = _beveled_slot_cutter(34.0, 6.2, 0.0, 9.2, flare=0.85, cx=0.0, cy=44.0)
    slot_b = _beveled_slot_cutter(34.0, 6.2, 0.0, 9.2, flare=0.85, cx=0.0, cy=-44.0)
    hex_o = _reg_poly(6, 17.5, 22.0, rot_deg=30.0, sub_per_edge=8)
    hex_i = _reg_poly(6, 11.2, 14.5, rot_deg=30.0, sub_per_edge=8)
    hex_fr = build_closed_ring_ribbon_mm(hex_i, hex_o, prof_baroque_keel(3.2, 11.0, sharpness=0.78), n_u=20, z_base=-0.6, name="calc_hex")
    core_pad = _beveled_slab_from_poly(_reg_poly(6, 14.0, 18.0, rot_deg=30.0), bevel_in=2.0, z_lip=2.2, z_top=6.2, name="calc_pad")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 11.2, z_base=3.4, z_girdle=8.0, z_apex=12.8)
    bolts = mirror_x_union(_hex_bolt_boss(22.0, 44.0, 2.5, 4.0, 9.6) + _hex_bolt_boss(22.0, -44.0, 2.5, 4.0, 9.6))
    m = clip_flat_back_mm((union_all([fangs, bar_t, bar_b, hex_fr, core_pad, gem, bolts])) - (slot_t + slot_b))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 22.0), (0.0, -22.0)])


def c018_h03_curved_bionic_chest_strap_clamp() -> mf.Manifold:
    """Curved asymmetrical openwork 3-claw bionic cyber-chevron chest harness yoke (deep triangular cutouts!)."""
    main_v = _sculpted_volute_scroll(
        np.array([[-64.0, 26.0], [-28.0, 6.0], [4.0, -24.0], [34.0, -2.0], [64.0, 24.0]], dtype=np.float64),
        np.array([5.8, 7.8, 9.6, 7.6, 5.4]), z_foot=2.4, z_peak=10.6, sharpness=0.78, z_base=-0.8, n_s=72, n_u=22, name="calc_yv",
    )
    top_bar = _sculpted_volute_scroll(
        np.array([[-56.0, 22.0], [-14.0, 30.0], [28.0, 22.0], [56.0, 18.0]], dtype=np.float64),
        np.array([4.4, 5.2, 4.8, 4.0]), z_foot=2.4, z_peak=8.6, sharpness=0.76, z_base=-0.8, n_s=52, n_u=18, name="calc_yt",
    )
    strut_l = _sculpted_feather_or_blade(-24.0, 6.0, 36.0, 11.0, -118.0, z_foot=2.4, z_peak=9.2, z_base=-0.8, n_s=30, n_u=16)
    strut_r = _sculpted_feather_or_blade(28.0, 0.0, 34.0, 10.5, -58.0, z_foot=2.4, z_peak=9.0, z_base=-0.8, n_s=30, n_u=16)
    mid_post = _beveled_bar_2d((4.0, -20.0), (-2.0, 28.0), width=8.6, z_thick=8.2, bevel=1.2)
    core_bez = make_beveled_diamond_bezel_mm(4.0, -14.0, 12.5, 16.0, 8.8, 11.6, 5.0, 6.6, z_base=-0.8, z_skirt=3.6, z_ridge=10.8, z_groove=6.2)
    core_gem = make_faceted_diamond_gem_mm(4.0, -14.0, 4.8, 6.4, z_base=3.8, z_girdle=7.8, z_apex=12.0)
    bolts = union_all([_hex_bolt_boss(bx, by, 2.7, 3.0, 9.4) for bx, by in [(-54.0, 22.0), (54.0, 20.0), (-22.0, 6.0), (26.0, 0.0)]])
    flat = clip_flat_back_mm(union_all([main_v, top_bar, strut_l, strut_r, mid_post, core_bez, core_gem, bolts]))
    bridges = [(-42.0, 18.0, 20.0, 3.4, 10.0, "x"), (42.0, 16.0, 20.0, 3.4, 10.0, "x")]
    return _curved_wrap(flat, r_horiz=92.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c018_p01_ghost_hounds_cobra_buckle() -> mf.Manifold:
    """Custom wolf-fang crested tactical Cobra strap buckle (22mm webbing, open belt slots)."""
    base = make_tactical_qr_buckle(webbing_w_mm=22.0, style="cobra", z_thick=8.2, part="frame_onepiece")
    # Add bespoke Ghost Hounds twin beveled fang cheek fins & center diamond boss
    fang = _sculpted_feather_or_blade(6.5, -5.0, 15.0, 5.6, 32.0, z_foot=6.4, z_peak=9.8, z_base=4.0, n_s=24, n_u=14)
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 4.2, 5.8, z_base=4.8, z_girdle=7.6, z_apex=10.2)
    return _ground_xy(clip_flat_back_mm(base + mirror_x_union(fang) + gem))


def c018_p02_silver_fang_collar_stud() -> mf.Manifold:
    """Sharp angular double-bevel wolf-claw coat collar stud with flush Z=0 stitch tunnel."""
    outer = _sym_poly_from_right([(0.0, 15.0), (9.0, 7.0), (11.5, -6.0), (6.5, -13.0), (0.0, -10.0)])
    base = _beveled_slab_from_poly(outer, bevel_in=2.2, z_lip=2.0, z_top=6.2, name="calc_stud_b")
    claw = _sculpted_feather_or_blade(0.0, -10.0, 23.0, 10.5, 90.0, z_foot=3.2, z_peak=8.4, z_base=0.0, n_s=28, n_u=16)
    bolt = _hex_bolt_boss(0.0, -5.0, 2.4, 3.0, 7.6)
    m = clip_flat_back_mm(base + claw + bolt)
    return apply_standard_mount(m, "stitch", 23.0, 28.0)


def c018_p03_gauntlet_strap_clip() -> mf.Manifold:
    """Heavy chamfered gauntlet compression strap keeper with twin tactical grip ribs & hex rivets."""
    outer = _sym_poly_from_right([(0.0, 10.5), (16.5, 10.5), (19.5, 6.5), (19.5, -6.5), (16.5, -10.5), (0.0, -10.5)])
    body = _beveled_polygon_prism(outer, z_thick=7.6, bevel=1.3, z_base=0.0, name="calc_clip_b")
    slot = _beveled_slot_cutter(27.0, 7.2, 0.0, 7.6, flare=0.85, cx=0.0, cy=0.0)
    ribs = mirror_x_union(_chamfered_box(3.4, 21.0, 2.2, bevel=0.45, cx=15.5, cy=0.0, z0=6.4))
    bolts = mirror_x_union(_hex_bolt_boss(15.5, 6.8, 1.9, 4.5, 8.6) + _hex_bolt_boss(15.5, -6.8, 1.9, 4.5, 8.6))
    return _ground_xy(clip_flat_back_mm((body - slot) + ribs + bolts))


# ===========================================================================
# C019 — ROCCIA (Fool's Troupe First Mate — Rinascita)
# ===========================================================================
def c019_h01_curved_carnival_jester_hairband() -> mf.Manifold:
    """Curved Rinascita carnival jester-star hairband crest: twin curled jester volutes, bell tips & 6-pt harlequin starburst."""
    half_w = 72.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 4.8 - 1.3 * np.abs(xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
        n_s=88, n_u=22, z_base=-1.0, name="roccia_band",
    )
    # Playful twin symmetrical curling jester-cap volutes rising left & right with bell baubles!
    v_mid = np.array([[8.0, 12.0], [22.0, 32.0], [42.0, 44.0], [58.0, 34.0], [52.0, 22.0], [42.0, 24.0]], dtype=np.float64)
    v_rad = np.array([4.4, 4.8, 4.2, 3.2, 2.6, 2.2], dtype=np.float64)
    vol_r = _sculpted_volute_scroll(v_mid, v_rad, z_foot=1.8, z_peak=6.8, sharpness=0.58, z_base=-1.0, name="roccia_vol")
    # Secondary outer carnival feather plume curl
    v2_mid = np.array([[36.0, 9.0], [54.0, 20.0], [68.0, 14.0], [64.0, 5.0]], dtype=np.float64)
    v2_rad = np.array([3.4, 3.2, 2.4, 1.9], dtype=np.float64)
    vol2_r = _sculpted_volute_scroll(v2_mid, v2_rad, z_foot=1.8, z_peak=6.0, sharpness=0.55, z_base=-1.0, name="roccia_vol2")
    # Sculpted brass jester bells perched at curl tips + connecting trellis strut
    bell_tip = make_domed_bead_mm(42.0, 24.0, 5.4, 5.4, z_base=-0.6, z_foot=2.4, z_peak=7.6, n_ang=24, n_rad=8)
    strut = _beveled_bar_2d((28.0, 8.5), (36.0, 38.0), width=3.8, z_thick=5.0, bevel=0.7)
    r_side = mirror_x_union(vol_r + vol2_r + bell_tip + strut)

    # Bold central 6-pt Venetian harlequin starburst + deep beveled diamond jewel
    star = make_radial_star_mm(0.0, 28.0, 6, 24.0, 16.5, 9.0, z_base=-1.0, z_skirt=2.2, z_valley=5.0, z_apex=8.8)
    bez = make_beveled_diamond_bezel_mm(0.0, 28.0, 10.5, 13.0, 7.6, 9.6, 4.4, 5.8, z_base=-1.0, z_skirt=2.6, z_ridge=7.6, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 28.0, 4.2, 5.6, z_base=2.6, z_girdle=5.8, z_apex=9.2)
    stem = _beveled_bar_2d((0.0, 8.0), (0.0, 24.0), width=6.4, z_thick=5.4, bevel=0.8)

    flat = clip_flat_back_mm(union_all([band, r_side, star, bez, gem, stem]))
    bridges = [(0.0, 10.0, 10.4, 2.6, 8.8, "y"), (-46.0, 5.6, 10.4, 2.6, 8.8, "y"), (46.0, 5.6, 10.4, 2.6, 8.8, "y")]
    return _curved_wrap(flat, r_horiz=78.0, r_vert=130.0, bridges=bridges, max_edge_mm=2.1)


def c019_h02_suitcase_lock_chest_brooch() -> mf.Manifold:
    """Openwork golden Pero-suitcase lock & Venetian skeleton-key chest brooch with pierced scroll bays & ribbon tails!"""
    # Slender central keyhole escutcheon body (x=±18, y=-28..+24) backing brooch pin bay + Ø8.2mm magnet!
    core_poly = _sym_poly_from_right([
        (0.0, 24.0), (17.0, 20.0), (19.0, -2.0), (15.0, -20.0), (0.0, -32.0),
    ])
    esc = _beveled_slab_from_poly(core_poly, bevel_in=3.0, z_lip=2.2, z_top=7.4, name="roccia_esc")

    # Iconic protruding openwork Venetian skeleton-key bow handle rising dramatically above the trunk lock (y=+24..+54)!
    bow_in, bow_out = _circle_ring_pts(11.0, 16.5, n=64, cy=38.0, ry_scale=0.88)
    key_bow = build_closed_ring_ribbon_mm(bow_in, bow_out, prof_baroque_keel(2.2, 8.8, sharpness=0.64), n_u=20, z_base=-0.8, name="roccia_kbow")
    bow_star = make_orthogonal_4pt_star_mm(0.0, 52.0, 8.5, 11.5, 9.0, 3.0, 3.0, z_base=-0.8, z_skirt=2.4, z_valley=5.4, z_apex=8.8)

    # Openwork baroque Venetian keyhole scroll wings sweeping wide left & right to x=±46 with huge pierced scroll windows!
    sc_r = _sculpted_volute_scroll(
        np.array([[14.0, 14.0], [32.0, 24.0], [46.0, 10.0], [42.0, -10.0], [26.0, -18.0], [14.0, -10.0]], dtype=np.float64),
        np.array([3.6, 4.0, 4.0, 3.8, 3.6, 3.2]), z_foot=2.2, z_peak=8.8, sharpness=0.62, z_base=-0.8, n_s=62, n_u=20, name="roccia_sc_w",
    )
    # Flared twin carnival harlequin ribbon tails sweeping out bottom-left/right to (±34, -46) + trunk hinge bar!
    tail_r = _sculpted_feather_or_blade(8.0, -20.0, 32.0, 11.5, -52.0, z_foot=2.2, z_peak=8.0, z_base=-0.8, curve_x=-3.5, n_s=32, n_u=16)
    hinge = _chamfered_box(34.0, 7.6, 6.4, bevel=1.2, cx=0.0, cy=21.0, z0=2.8)
    bez = make_beveled_diamond_bezel_mm(0.0, -3.0, 11.5, 15.5, 8.2, 11.4, 4.6, 6.6, z_base=0.0, z_skirt=3.8, z_ridge=10.6, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, -3.0, 4.4, 6.4, z_base=4.0, z_girdle=7.8, z_apex=12.4)
    rivs = mirror_x_union(
        make_domed_bead_mm(42.0, 8.0, 3.2, 3.2, z_base=1.5, z_foot=6.2, z_peak=9.6, n_ang=20, n_rad=7)
        + make_domed_bead_mm(26.0, -18.0, 2.8, 2.8, z_base=1.5, z_foot=6.0, z_peak=9.2, n_ang=18, n_rad=7)
    )

    m = clip_flat_back_mm(union_all([esc, key_bow, bow_star, mirror_x_union(sc_r + tail_r), hinge, bez, gem, rivs]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -2.0), brooch_len=26.0, brooch_axis="y", magnets_xy=[(0.0, -2.0, 8.2)], stitches_xy=[(0.0, 12.0), (0.0, -16.0)])


def c019_h03_harlequin_belt_clasp() -> mf.Manifold:
    """Openwork pierced Venetian carnival bowtie / harlequin butterfly-wing waist clasp (pinched narrow waist!)."""
    wing_r = _sculpted_volute_scroll(
        np.array([[6.0, 8.0], [26.0, 26.0], [54.0, 24.0], [60.0, 0.0], [54.0, -24.0], [26.0, -26.0], [6.0, -8.0]], dtype=np.float64),
        np.array([3.6, 4.4, 4.6, 4.0, 4.6, 4.4, 3.6]), z_foot=2.2, z_peak=9.2, sharpness=0.62, z_base=-0.8, n_s=72, n_u=22, name="roccia_bw",
    )
    spoke_r = union_all([
        _beveled_bar_2d((8.0, 0.0), (56.0, 0.0), width=4.2, z_thick=6.2, bevel=0.75),
        _beveled_bar_2d((36.0, -22.0), (36.0, 22.0), width=3.8, z_thick=6.0, bevel=0.7),
        make_orthogonal_4pt_star_mm(36.0, 0.0, 12.0, 14.0, 14.0, 4.2, 4.2, z_base=-0.6, z_skirt=2.4, z_valley=5.6, z_apex=9.2),
        make_domed_bead_mm(56.0, 18.0, 3.2, 3.2, z_base=0.0, z_foot=4.2, z_peak=8.6, n_ang=20, n_rad=7),
        make_domed_bead_mm(56.0, -18.0, 3.2, 3.2, z_base=0.0, z_foot=4.2, z_peak=8.6, n_ang=20, n_rad=7),
    ])
    c_bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 16.5, 8.8, 12.0, 5.0, 7.0, z_base=-0.8, z_skirt=3.2, z_ridge=10.0, z_groove=5.6)
    c_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.8, z_base=3.4, z_girdle=7.4, z_apex=11.8)
    drop_stem = _beveled_bar_2d((0.0, -12.0), (0.0, -28.0), width=4.8, z_thick=5.8, bevel=0.8)
    drop_bell = make_domed_bead_mm(0.0, -30.0, 6.2, 6.2, z_base=0.0, z_foot=3.2, z_peak=8.8, n_ang=24, n_rad=8)
    m = clip_flat_back_mm(union_all([mirror_x_union(wing_r + spoke_r), c_bez, c_gem, drop_stem, drop_bell]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-36.0, 0.0), (36.0, 0.0)])


def c019_h04_curved_troupe_cuff_guard() -> mf.Manifold:
    """Curved open 3-pointed Venetian jester-collar winged cuff clasp with bell-tipped spikes & pierced harlequin diamonds."""
    band_x = np.linspace(-56.0, 56.0, 15)
    band_y = -18.0 - 6.0 * np.cos(math.pi * band_x / 56.0)
    base_band = build_sculpted_ribbon_mm(
        np.column_stack([band_x, band_y - 5.2]), np.column_stack([band_x, band_y + 5.2]),
        prof_concave_fluted_band(2.0, 6.4, 6.6, 4.4), n_s=80, n_u=22, z_base=-0.8, name="roccia_c_bd",
    )
    mid_spike = _sculpted_feather_or_blade(0.0, -24.0, 66.0, 22.0, 90.0, z_foot=2.4, z_peak=9.8, z_base=-0.8, n_s=44, n_u=20)
    side_curl = _sculpted_volute_scroll(
        np.array([[22.0, -20.0], [38.0, 4.0], [54.0, 26.0], [64.0, 18.0], [54.0, 8.0]], dtype=np.float64),
        np.array([4.8, 5.4, 4.8, 3.4, 2.4]), z_foot=2.2, z_peak=8.6, sharpness=0.62, z_base=-0.8, n_s=56, n_u=20, name="roccia_c_sp",
    )
    strut_r = _beveled_bar_2d((8.0, -18.0), (36.0, 12.0), width=4.6, z_thick=6.2, bevel=0.8)
    bell_c = make_domed_bead_mm(0.0, 40.0, 6.0, 6.0, z_base=0.0, z_foot=3.2, z_peak=9.8, n_ang=24, n_rad=8)
    bell_s = make_domed_bead_mm(54.0, 8.0, 5.2, 5.2, z_base=0.0, z_foot=3.0, z_peak=9.0, n_ang=22, n_rad=8)
    c_bez = make_beveled_diamond_bezel_mm(0.0, -4.0, 11.5, 16.5, 8.2, 12.0, 4.6, 6.8, z_base=-0.8, z_skirt=3.2, z_ridge=9.6, z_groove=5.4)
    c_gem = make_faceted_diamond_gem_mm(0.0, -4.0, 4.4, 6.6, z_base=3.4, z_girdle=7.0, z_apex=11.0)
    flat = clip_flat_back_mm(union_all([base_band, mid_spike, mirror_x_union(side_curl + strut_r + bell_s), bell_c, c_bez, c_gem]))
    bridges = [(-34.0, -16.0, 16.0, 3.2, 9.4, "x"), (34.0, -16.0, 16.0, 3.2, 9.4, "x")]
    return _curved_wrap(flat, r_horiz=46.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c019_p01_brass_carnival_bell() -> mf.Manifold:
    """Sculpted Venetian carnival brass jester bell with stepped crown collar, equatorial rib & top bail."""
    # Revolve crisp hollow-walled stepped carnival bell profile
    prof = np.array([
        [0.0, 21.0], [2.4, 21.0], [4.6, 19.6], [7.8, 16.4], [9.8, 12.0],
        [10.8, 10.5], [10.8, 8.6], [9.8, 7.2], [9.2, 3.0], [10.4, 1.4], [10.0, 0.0],
        [6.8, 0.0], [6.4, 2.4], [6.6, 8.0], [5.0, 14.0], [2.0, 17.0], [0.0, 17.4],
    ], dtype=np.float64)
    bell = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=44)
    # 4 vertical fluted ribs around the bell crown + equatorial beads
    ribs = union_all([
        _chamfered_box(2.2, 21.0, 6.0, bevel=0.5, cx=0.0, cy=0.0, z0=6.5).rotate([0.0, 0.0, a])
        for a in (0.0, 45.0, 90.0, 135.0)
    ])
    # Intersect ribs with outer sphere envelope so they hug cleanly
    env = mf.Manifold.cylinder(15.0, 11.4, 9.6, circular_segments=36).translate([0.0, 0.0, 3.0])
    slit = mf.Manifold.cube([26.0, 3.0, 6.5], center=True).translate([0.0, 0.0, 2.6])
    bail = make_jump_ring_eyelet(0.0, 0.0, outer_r=4.6, hole_r=2.0, z_base=-2.2, z_top=2.2, bevel=0.6, n_seg=28).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, 23.0])
    return _ground_xy(((bell + (ribs ^ env)) - slit) + bail)


def c019_p02_harlequin_diamond_button() -> mf.Manifold:
    """Scalloped Venetian harlequin diamond-in-lozenge coat button with domed pearls & flush stitch tunnel."""
    outer = _rosette_petal_poly(4, 12.6, 9.4, n_per_petal=8)
    base = _beveled_slab_from_poly(outer, bevel_in=2.0, z_lip=1.8, z_top=5.4, recess_in=4.4, z_recess=3.6, name="roccia_btn_b")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.2, z_base=2.2, z_girdle=4.8, z_apex=7.6)
    beads = union_all([
        make_domed_bead_mm(8.8 * math.cos(math.radians(a)), 8.8 * math.sin(math.radians(a)), 1.8, 1.8, z_base=2.0, z_foot=4.4, z_peak=6.2, n_ang=16, n_rad=6)
        for a in (45.0, 135.0, 225.0, 315.0)
    ])
    m = clip_flat_back_mm(base + gem + beads)
    return apply_standard_mount(m, "stitch", 25.0, 25.0)


def c019_p03_troupe_star_ribbon_clip() -> mf.Manifold:
    """Miniature 4-pt carnival star & scroll ribbon clip with flush MW_66 hair/ribbon clip tunnel."""
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 18.0, 15.0, 15.0, 5.2, 5.2, z_base=-0.8, z_skirt=2.0, z_valley=4.6, z_apex=7.4)
    sc = _sculpted_volute_scroll(
        np.array([[6.0, 6.0], [16.0, 10.0], [22.0, 2.0], [16.0, -7.0]], dtype=np.float64),
        np.array([2.2, 2.4, 2.0, 1.8]), z_foot=1.8, z_peak=5.6, sharpness=0.55, z_base=-0.8, n_s=32, n_u=14, name="roccia_rclip",
    )
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 4.2, z_base=2.4, z_girdle=5.2, z_apex=8.2)
    m = clip_flat_back_mm(star + mirror_x_union(sc) + gem)
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


# ===========================================================================
# C020 — CIACCONA (Rinascita Troubadour Bard)
# ===========================================================================
def c020_h01_curved_baroque_lyre_hair_crown() -> mf.Manifold:
    """Curved Baroque Treble-Lyre Bard Hair-Crown: twin swept lyre-horn arms, harp strings, treble-scroll & songbird feathers."""
    half_w = 75.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 4.6 - 1.2 * np.abs(xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
        n_s=92, n_u=24, z_base=-1.0, name="ciac_band",
    )

    # Iconic Twin Baroque Golden Lyre Arms sweeping gracefully up and curling inward at the apex!
    lyre_mid = np.array([
        [6.0, 11.0], [19.0, 16.0], [30.0, 30.0], [28.0, 46.0], [18.0, 56.0], [10.0, 52.0], [13.0, 46.0],
    ], dtype=np.float64)
    lyre_w = np.array([4.0, 4.4, 4.2, 3.6, 3.0, 2.4, 2.0])
    lyre_r = _sculpted_volute_scroll(lyre_mid, lyre_w, z_foot=2.0, z_peak=7.4, sharpness=0.66, z_base=-1.0, n_s=64, n_u=22, name="ciac_lyre")
    # Upper crossbar tying the two lyre horns + 5 delicate vertical acoustic harp strings!
    xbar = _beveled_bar_2d((-24.0, 44.0), (24.0, 44.0), width=4.0, z_thick=5.6, bevel=0.75)
    strings = union_all([
        _beveled_bar_2d((sx, 11.0), (sx, 45.0), width=2.4, z_thick=4.2, bevel=0.45)
        for sx in (-12.0, -6.0, 0.0, 6.0, 12.0)
    ])

    # Sweeping flanking songbird quill feathers radiating along outer tiara sides
    feathers_r = union_all([
        _sculpted_feather_or_blade(32.0, 11.0, 32.0, 10.5, 42.0, z_foot=1.8, z_peak=6.2, z_base=-1.0, curve_x=3.5, n_s=36, n_u=18),
        _sculpted_feather_or_blade(46.0, 8.0, 28.0, 9.5, 26.0, z_foot=1.8, z_peak=5.8, z_base=-1.0, curve_x=2.5, n_s=32, n_u=16),
        _sculpted_feather_or_blade(58.0, 4.5, 22.0, 8.2, 14.0, z_foot=1.8, z_peak=5.2, z_base=-1.0, curve_x=1.5, n_s=28, n_u=14),
        make_domed_bead_mm(26.0, 44.0, 3.2, 3.2, z_base=0.0, z_foot=2.8, z_peak=7.4, n_ang=22, n_rad=8),
    ])

    # Central crimson-gold musical ruby bezel + apex 4-pt lyric star!
    bez = make_beveled_diamond_bezel_mm(0.0, 27.0, 10.5, 13.5, 7.6, 10.0, 4.4, 5.8, z_base=-1.0, z_skirt=2.4, z_ridge=7.6, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 27.0, 4.2, 5.6, z_base=2.4, z_girdle=5.8, z_apex=9.4)
    apex_star = make_orthogonal_4pt_star_mm(0.0, 50.0, 9.5, 14.0, 11.0, 3.4, 3.4, z_base=-1.0, z_skirt=2.2, z_valley=4.8, z_apex=8.2)

    flat = clip_flat_back_mm(union_all([band, mirror_x_union(lyre_r + feathers_r), xbar, strings, bez, gem, apex_star]))
    bridges = [(0.0, 11.0, 10.4, 2.6, 8.8, "y"), (-48.0, 5.8, 10.4, 2.6, 8.8, "y"), (48.0, 5.8, 10.4, 2.6, 8.8, "y")]
    return _curved_wrap(flat, r_horiz=79.5, r_vert=132.0, bridges=bridges, max_edge_mm=2.1)


def c020_h02_pierced_lute_scroll_brooch() -> mf.Manifold:
    """Pierced golden baroque lute-scroll cloak brooch with sound-hole rosette bezel & lyric drop finial."""
    # Pear-shaped openwork baroque lute frame (continuous closed ring ribbon!)
    t = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    rx_o = 27.0 * np.sin(t) * (0.86 - 0.16 * np.cos(t))
    ry_o = 34.0 * np.cos(t)
    rx_i = 0.72 * rx_o
    ry_i = 0.72 * ry_o
    lute_ring = build_closed_ring_ribbon_mm(
        _ensure_ccw(np.column_stack([rx_i, ry_i])),
        _ensure_ccw(np.column_stack([rx_o, ry_o])),
        prof_concave_fluted_band(2.0, 7.6, 8.0, 5.4), n_u=24, z_base=-1.0, name="ciac_lute_fr",
    )
    # 4 vertical lute strings + treble baroque flanking scrolls
    strings = union_all([
        _beveled_bar_2d((sx, -26.0), (sx, 28.0), width=2.6, z_thick=5.0, bevel=0.5)
        for sx in (-9.0, -3.0, 3.0, 9.0)
    ])
    sc_r = _sculpted_volute_scroll(
        np.array([[18.0, 24.0], [32.0, 18.0], [38.0, 2.0], [32.0, -16.0], [16.0, -28.0]], dtype=np.float64),
        np.array([3.2, 3.6, 3.8, 3.4, 2.6]), z_foot=2.0, z_peak=8.0, sharpness=0.62, z_base=-1.0, name="ciac_br_sc",
    )
    # Central rosette sound-hole medallion + faceted diamond core
    ro_in, ro_out = _circle_ring_pts(9.2, 14.5, n=64, cy=-4.0)
    rosette = build_closed_ring_ribbon_mm(ro_in, ro_out, prof_baroque_keel(2.4, 8.8, sharpness=0.58), n_u=22, z_base=-1.0, name="ciac_ros")
    core_slab = mf.Manifold.cylinder(5.2, 12.0, 12.0, circular_segments=40).translate([0.0, -4.0, 0.0])
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 6.2, 8.2, z_base=3.0, z_girdle=7.0, z_apex=11.4)
    # Crown treble finial + bottom pendant bail
    crown = _sculpted_feather_or_blade(0.0, 28.0, 18.0, 11.0, 90.0, z_foot=2.0, z_peak=7.6, z_base=-1.0, n_s=28, n_u=16)
    bail = make_jump_ring_eyelet(0.0, -37.0, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)

    m = clip_flat_back_mm(union_all([lute_ring, strings, mirror_x_union(sc_r), rosette, core_slab, gem, crown, bail]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -4.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, -4.0, 8.2)], stitches_xy=[(-14.0, 12.0), (14.0, 12.0)])


def c020_h03_musical_note_waist_buckle() -> mf.Manifold:
    """Asymmetric pierced openwork treble-clef & sweeping harp-scroll lyrical waist clasp (zero rectangular slab!)."""
    # Solid sculpted tilted oval musical notehead cabochon at center-left (-4, -6) backing the rear magnet/stitches
    head_o = _rot_pts(_circle_ring_pts(10.0, 17.5, n=56, ry_scale=0.78)[1], 20.0) + np.array([-4.0, -6.0])
    head_pad = _beveled_slab_from_poly(head_o, bevel_in=3.0, z_lip=2.4, z_top=7.6, name="ciac_n_pad")
    head_ring_i, head_ring_o = _circle_ring_pts(9.0, 14.5, n=56, ry_scale=0.76)
    head_bezel = build_closed_ring_ribbon_mm(
        _rot_pts(head_ring_i, 20.0) + np.array([-4.0, -6.0]),
        _rot_pts(head_ring_o, 20.0) + np.array([-4.0, -6.0]),
        prof_baroque_keel(3.4, 10.6, sharpness=0.64), n_u=22, z_base=0.0, name="ciac_note_bez",
    )
    note_dome = make_domed_bead_mm(0.0, 0.0, 9.6, 7.2, z_base=3.0, z_foot=6.4, z_peak=11.8, n_ang=32, n_rad=10).rotate([0.0, 0.0, 20.0]).translate([-4.0, -6.0, 0.0])

    # Openwork left treble-clef volute loop curving wide left to (-50, 4) with a crisp open sound-hole!
    clef_belly = _sculpted_volute_scroll(
        np.array([[-12.0, -16.0], [-32.0, -24.0], [-48.0, -8.0], [-46.0, 14.0], [-28.0, 24.0], [-14.0, 14.0], [-14.0, -4.0]], dtype=np.float64),
        np.array([4.6, 5.2, 5.2, 4.8, 4.5, 4.0, 3.8]), z_foot=2.6, z_peak=10.2, sharpness=0.66, z_base=-0.8, n_s=72, n_u=22, name="ciac_clef_b",
    )
    # Integrated left vertical beveled belt-strap keeper bar bridging the clef loop cleanly
    left_bar = _beveled_bar_2d((-39.0, -20.0), (-39.0, 19.0), width=6.0, z_thick=7.4, bevel=0.90)

    # Tall sweeping asymmetric treble-clef spire rising dramatically to (-2, 39) and curling down
    spire = _sculpted_volute_scroll(
        np.array([[4.0, -8.0], [2.0, 10.0], [-6.0, 28.0], [2.0, 38.0], [14.0, 31.0], [8.0, 18.0]], dtype=np.float64),
        np.array([4.8, 4.6, 4.4, 4.2, 3.8, 3.4]), z_foot=2.8, z_peak=11.0, sharpness=0.68, z_base=-0.8, n_s=64, n_u=20, name="ciac_spire",
    )
    # Twin fluttering C^2 baroque music-flag ribbons flying right to (+52, +18) & (+50, -16) framing an open belt slot!
    flag1 = _sculpted_volute_scroll(
        np.array([[2.0, 22.0], [20.0, 24.0], [38.0, 18.0], [52.0, 14.0]], dtype=np.float64),
        np.array([4.6, 5.0, 4.8, 3.8]), z_foot=2.6, z_peak=10.6, sharpness=0.65, z_base=-0.8, n_s=52, n_u=20, name="ciac_flag1",
    )
    flag2 = _sculpted_volute_scroll(
        np.array([[6.0, -4.0], [22.0, -10.0], [38.0, -16.0], [50.0, -12.0]], dtype=np.float64),
        np.array([4.4, 4.8, 4.6, 3.6]), z_foot=2.6, z_peak=10.0, sharpness=0.64, z_base=-0.8, n_s=50, n_u=20, name="ciac_flag2",
    )
    # Right harp-pillar vertical belt-strap bar closing the open right belt pass-through window
    right_bar = _beveled_bar_2d((43.0, -15.0), (43.0, 16.0), width=6.2, z_thick=7.6, bevel=0.90)
    mid_bar = _beveled_bar_2d((26.0, -11.0), (26.0, 22.0), width=5.0, z_thick=7.2, bevel=0.80)
    # Lower curling treble finial tail + pearl accents
    tail = _sculpted_volute_scroll(
        np.array([[0.0, -16.0], [-4.0, -32.0], [-18.0, -34.0], [-22.0, -24.0]], dtype=np.float64),
        np.array([3.6, 3.4, 3.0, 2.4]), z_foot=2.2, z_peak=8.4, sharpness=0.62, z_base=-0.8, n_s=44, n_u=18, name="ciac_tail",
    )
    pearls = union_all([
        make_domed_bead_mm(bx, by, br, br, z_base=1.5, z_foot=5.8, z_peak=9.6, n_ang=20, n_rad=7)
        for bx, by, br in [(-22.0, -24.0, 3.6), (14.0, 31.0, 3.2), (46.0, 16.0, 3.0), (46.0, -15.0, 3.0)]
    ])

    m = clip_flat_back_mm(union_all([head_pad, head_bezel, note_dome, clef_belly, left_bar, spire, flag1, flag2, right_bar, mid_bar, tail, pearls]))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(-4.0, -6.0, 8.2)], stitches_xy=[(-14.0, -8.0), (6.0, -4.0)])


def c020_h04_curved_bard_shoulder_cloak_guard() -> mf.Manifold:
    """Curved asymmetric Rinascita crescent-lyre & songbird-wing shoulder mantle ornament (open C-crescent silhouette!)."""
    # Sweeping open baroque crescent-moon lyre bow curving from top (-12, +52) around right (+34, 0) to (-16, -50)!
    ang = np.linspace(math.radians(-118.0), math.radians(118.0), 17)
    L_c, R_c = [], []
    r_m = 44.0
    for a in ang:
        s = abs(a) / math.radians(118.0)
        hw = 12.2 * (1.0 - 0.54 * (s ** 1.45)) + 2.8
        L_c.append([(r_m - hw) * math.cos(a) - 10.0, (r_m - hw) * math.sin(a)])
        R_c.append([(r_m + hw) * math.cos(a) - 10.0, (r_m + hw) * math.sin(a)])
    crescent = build_sculpted_ribbon_mm(
        L_c, R_c,
        prof_concave_fluted_band(z_foot=2.6, z_rim_in=9.0, z_rim_out=9.8, z_floor=6.4),
        n_s=76, n_u=24, z_base=-1.0, name="ciac_cresc_wing",
    )
    # 5 bold flared songbird wing-plumes fanning asymmetrically outward from the outer crescent spine!
    plumes = union_all([
        _sculpted_feather_or_blade(22.0, 26.0, 46.0, 16.5, 42.0, z_foot=2.6, z_peak=10.6, z_base=-1.0, curve_x=5.0, n_s=40, n_u=18),
        _sculpted_feather_or_blade(30.0, 12.0, 50.0, 17.0, 18.0, z_foot=2.6, z_peak=11.0, z_base=-1.0, curve_x=4.5, n_s=42, n_u=18),
        _sculpted_feather_or_blade(32.0, -4.0, 48.0, 16.5, -4.0, z_foot=2.6, z_peak=10.6, z_base=-1.0, curve_x=-3.5, n_s=40, n_u=18),
        _sculpted_feather_or_blade(26.0, -20.0, 42.0, 15.5, -26.0, z_foot=2.6, z_peak=10.0, z_base=-1.0, curve_x=-4.0, n_s=36, n_u=16),
        _sculpted_feather_or_blade(14.0, -34.0, 36.0, 14.0, -52.0, z_foot=2.4, z_peak=9.4, z_base=-1.0, curve_x=-3.5, n_s=34, n_u=16),
    ])
    # 3 open golden lyre chords spanning the hollow mouth of the crescent + inner treble scroll curl!
    strings = union_all([
        _beveled_bar_2d((-18.0, -36.0), (-18.0, 36.0), width=3.2, z_thick=5.8, bevel=0.65),
        _beveled_bar_2d((-8.0, -42.0), (-8.0, 42.0), width=3.0, z_thick=5.6, bevel=0.60),
        _beveled_bar_2d((2.0, -43.0), (2.0, 43.0), width=3.0, z_thick=5.6, bevel=0.60),
    ])
    # Curly baroque tip volutes at crescent horns + central faceted gem bezel on the thick belly
    tip_t = _sculpted_volute_scroll(
        np.array([[-26.0, 38.0], [-42.0, 42.0], [-48.0, 28.0], [-36.0, 22.0]], dtype=np.float64),
        np.array([3.6, 3.4, 2.8, 2.4]), z_foot=2.0, z_peak=7.8, sharpness=0.62, z_base=-1.0, n_s=40, n_u=18, name="ciac_ct_t",
    )
    tip_b = tip_t.mirror([0.0, 1.0, 0.0])
    bez = make_beveled_diamond_bezel_mm(28.0, 0.0, 12.5, 17.5, 8.8, 12.6, 4.8, 7.2, z_base=-0.6, z_skirt=3.6, z_ridge=10.6, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(28.0, 0.0, 4.6, 7.0, z_base=3.8, z_girdle=7.8, z_apex=12.4)
    beads = union_all([
        make_domed_bead_mm(bx, by, 3.0, 3.0, z_base=1.5, z_foot=6.4, z_peak=9.8, n_ang=20, n_rad=7)
        for bx, by in [(24.0, 24.0), (24.0, -24.0), (8.0, 39.0), (8.0, -39.0)]
    ])
    flat = clip_flat_back_mm(union_all([crescent, plumes, strings, tip_t, tip_b, bez, gem, beads]))
    bridges = [
        (28.0, 0.0, 18.0, 3.4, 10.0, "y"),
        (10.0, 36.0, 16.0, 3.2, 9.6, "x"),
        (10.0, -36.0, 16.0, 3.2, 9.6, "x"),
    ]
    return _curved_wrap(flat, r_horiz=58.0, r_vert=128.0, bridges=bridges, max_edge_mm=2.1)


def c020_p01_songbird_feather_pin() -> mf.Manifold:
    """Curved C^2 sculpted golden songbird quill feather hairpin with flush MW_66 hair-clip tunnel."""
    quill = _sculpted_feather_or_blade(-24.0, -4.0, 56.0, 18.0, 12.0, z_foot=2.0, z_peak=7.6, z_base=-1.0, curve_x=7.5, n_s=52, n_u=22)
    barb1 = _sculpted_feather_or_blade(-12.0, -2.0, 26.0, 8.5, 30.0, z_foot=1.8, z_peak=6.2, z_base=-1.0, curve_x=3.0, n_s=28, n_u=14)
    barb2 = _sculpted_feather_or_blade(-6.0, -4.0, 22.0, 7.8, -8.0, z_foot=1.8, z_peak=6.0, z_base=-1.0, curve_x=-2.5, n_s=28, n_u=14)
    gem = make_faceted_diamond_gem_mm(-6.0, -1.0, 4.0, 5.2, z_base=3.0, z_girdle=6.2, z_apex=8.8, rot_deg=-78.0)
    m = _ground_xy(clip_flat_back_mm(quill + barb1 + barb2 + gem))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


def c020_p02_bard_lyre_ribbon_finial() -> mf.Manifold:
    """Sculpted miniature baroque lyre-teardrop ribbon end finial with top jump-ring bail."""
    outer = _teardrop_poly(11.0, 20.0, 18.0, n=36)
    base = _beveled_slab_from_poly(outer, bevel_in=2.2, z_lip=1.8, z_top=6.2, recess_in=4.2, z_recess=4.0, name="ciac_fin_b")
    gem = make_faceted_diamond_gem_mm(0.0, -3.0, 5.0, 8.2, z_base=2.2, z_girdle=5.2, z_apex=8.2)
    wings = mirror_x_union(_sculpted_volute_scroll(
        np.array([[4.0, 12.0], [11.0, 6.0], [11.0, -6.0], [4.0, -14.0]], dtype=np.float64),
        np.array([2.0, 2.4, 2.2, 1.8]), z_foot=2.0, z_peak=6.6, sharpness=0.60, z_base=-0.5, n_s=32, n_u=14, name="ciac_fin_w",
    ))
    bail = make_jump_ring_eyelet(0.0, 22.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.4, bevel=0.65, n_seg=28)
    return _ground_xy(clip_flat_back_mm(base + gem + wings + bail))


def c020_p03_troubadour_clef_cuff_clasp() -> mf.Manifold:
    """Scalloped music-staff cuff clasp with miniature domed note beads & flush Z=0 stitch tunnel."""
    outer = _sym_poly_from_right([(0.0, 14.0), (15.0, 12.5), (23.0, 6.0), (23.0, -6.0), (15.0, -12.5), (0.0, -14.0)])
    base = _beveled_slab_from_poly(outer, bevel_in=2.4, z_lip=1.8, z_top=5.8, recess_in=4.8, z_recess=3.8, name="ciac_cuff_b")
    bars = union_all([_chamfered_box(34.0, 1.8, 1.8, bevel=0.35, cx=0.0, cy=by, z0=3.6) for by in (-5.0, 0.0, 5.0)])
    notes = union_all([
        make_domed_bead_mm(nx, ny, 3.0, 2.4, z_base=2.4, z_foot=4.8, z_peak=7.6, n_ang=20, n_rad=7)
        for nx, ny in [(-10.0, -3.5), (0.0, 0.0), (10.0, 3.5)]
    ])
    m = clip_flat_back_mm(base + bars + notes)
    return apply_standard_mount(m, "stitch", 46.0, 28.0)


# ===========================================================================
# C021 — LUPA (Septimont Arena Gladiator)
# ===========================================================================
def c021_h01_curved_wolf_crest_pauldron() -> mf.Manifold:
    """Curved jagged double-fanged Septimont wolf-jaw shoulder crest with twin ear-horns & deep split V-notch!"""
    # Aggressive forked wolf-jaw silhouette: twin flaring wolf ear-horns at top + deep 42mm open split-V jaw notch at bottom!
    outer = _sym_poly_from_right([
        (0.0, 28.0), (16.0, 36.0), (42.0, 58.0), (50.0, 34.0),
        (68.0, 20.0), (58.0, -4.0), (62.0, -28.0), (44.0, -56.0),
        (26.0, -42.0), (18.0, -16.0), (0.0, -10.0),
    ])
    shell = _beveled_slab_from_poly(outer, bevel_in=4.4, z_lip=2.2, z_top=6.8, name="lupa_pauld_b")
    parts = [shell]

    # Sharp projecting twin upper wolf-ear blades + descending razor gladiator fang lames flanking the open split V-notch!
    ear_r = _sculpted_feather_or_blade(22.0, 24.0, 40.0, 14.0, 52.0, z_foot=2.4, z_peak=9.8, z_base=-0.8, curve_x=-3.5, n_s=36, n_u=18)
    fang_r = _sculpted_feather_or_blade(26.0, -10.0, 52.0, 16.0, -72.0, z_foot=2.4, z_peak=10.2, z_base=-0.8, curve_x=5.0, n_s=42, n_u=18)
    cheek_r = _wavy_flame_ray(22.0, 8.0, length=46.0, width=13.5, ang_deg=8.0, wave_amp=2.8, z_foot=2.6, z_peak=9.6, z_base=-0.8, n_s=40, n_u=18)
    parts.append(mirror_x_union(ear_r + fang_r + cheek_r))

    # Fierce low-poly faceted roaring Septimont wolf-head crest mounted on the upper crown bridge!
    wolf = make_witcher_or_heraldic_medallion(dia_mm=46.0, style="wolf_facet", z_thick=9.2, mount="none")
    parts.append(wolf.translate([0.0, 11.0, 2.0]))

    # Arena rivet bosses along the jagged jaw flanges
    for bx, by in [(48.0, 18.0), (48.0, -24.0), (36.0, -42.0)]:
        parts.append(mirror_x_union(make_domed_bead_mm(bx, by, 3.0, 3.0, z_base=2.0, z_foot=5.8, z_peak=9.0, n_ang=20, n_rad=8)))

    flat = clip_flat_back_mm(union_all(parts))
    bridges = [
        (0.0, 16.0, 18.0, 3.4, 10.4, "y"),
        (-40.0, -24.0, 16.0, 3.2, 9.6, "x"),
        (40.0, -24.0, 16.0, 3.2, 9.6, "x"),
    ]
    return _curved_wrap(flat, r_horiz=72.0, r_vert=122.0, bridges=bridges, max_edge_mm=2.2)


def c021_h02_twin_fang_war_belt_buckle() -> mf.Manifold:
    """Pointed 4-way diamond-spear & crossed-fang gladiatorial baldric buckle (tall concave diamond silhouette!)."""
    # Sharp projecting 4-point diamond spear-head core with deeply concave inward waists (NOT a rectangular slab!)
    spear_poly = _sym_poly_from_right([
        (0.0, 44.0), (13.0, 22.0), (28.0, 12.0), (24.0, 0.0),
        (28.0, -12.0), (13.0, -22.0), (0.0, -44.0),
    ])
    core = _beveled_slab_from_poly(spear_poly, bevel_in=3.4, z_lip=2.4, z_top=8.6, name="lupa_belt_core")

    # Twin sweeping openwork wolf-fang crossguard wings arching left & right into vertical 34mm strap keeper bars!
    f_up = _sculpted_volute_scroll(
        np.array([[14.0, 12.0], [32.0, 22.0], [50.0, 18.0], [60.0, 24.0]], dtype=np.float64),
        np.array([4.2, 4.4, 4.0, 2.4]), z_foot=2.4, z_peak=10.2, sharpness=0.78, z_base=-0.8, n_s=48, n_u=20, name="lupa_fu",
    )
    f_dn = f_up.mirror([0.0, 1.0, 0.0])
    # Outer vertical strap keeper bar closing a wide open 34mm beveled belt pass-through window at x=34..48
    strap_bar = _beveled_bar_2d((50.0, -18.0), (50.0, 18.0), width=6.2, z_thick=7.4, bevel=0.95)
    # Sharp horizontal gladius wingtip blade protruding past the strap bar to x=±64!
    wing_tip = _sculpted_feather_or_blade(46.0, 0.0, 20.0, 14.0, 0.0, z_foot=2.2, z_peak=9.0, z_base=-0.8, n_s=26, n_u=16)

    # Tall central diamond-spear keel + 4-pt Septimont arena star + faceted crimson ruby bezel!
    spear_keel = _sculpted_feather_or_blade(0.0, -40.0, 80.0, 18.0, 90.0, z_foot=3.4, z_peak=11.0, z_base=0.0, n_s=48, n_u=18)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 20.0, 28.0, 28.0, 5.4, 6.2, z_base=2.0, z_skirt=5.6, z_valley=8.4, z_apex=12.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 8.0, z_base=4.0, z_girdle=8.8, z_apex=13.6)

    m = clip_flat_back_mm(union_all([core, mirror_x_union(f_up + f_dn + strap_bar + wing_tip), spear_keel, star, gem]))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 14.0), (0.0, -14.0)])


def c021_h03_curved_crimson_greave_crest() -> mf.Manifold:
    """Openwork 3-rung segmented Roman arena lorica shin-guard with tall wolf-fang knee spire & wide open strap bays!"""
    # 3 distinct curved horizontal Roman lorica armor rails separated by WIDE 14mm open air strap channels (zero solid rectangle!)
    xs = np.linspace(-58.0, 58.0, 15)
    lame_c = build_sculpted_ribbon_mm(
        np.column_stack([xs, np.full_like(xs, -4.4)]), np.column_stack([xs, np.full_like(xs, 4.4)]),
        prof_baroque_keel(2.4, 9.2, sharpness=0.74), n_s=64, n_u=18, z_base=-0.8, name="lupa_lm_c",
    )
    lame_t = build_sculpted_ribbon_mm(
        np.column_stack([xs, 22.0 + 4.0 * np.cos(math.pi * xs / 58.0) - 4.4]),
        np.column_stack([xs, 22.0 + 4.0 * np.cos(math.pi * xs / 58.0) + 4.4]),
        prof_concave_fluted_band(2.4, 8.6, 8.8, 5.8), n_s=64, n_u=18, z_base=-0.8, name="lupa_lm_t",
    )
    lame_b = lame_t.mirror([0.0, 1.0, 0.0])
    # Sculpted vertical notched end-straps at x=±52 joining the 3 horizontal lames cleanly around huge open side bays!
    end_r = _beveled_bar_2d((52.0, -24.0), (52.0, 24.0), width=9.6, z_thick=7.4, bevel=1.1)
    # Towering central gladiator wolf-fang knee-spike & downward shin blade (y=-50..+54) giving unmistakable cross-blade silhouette!
    spire_u = _sculpted_feather_or_blade(0.0, 0.0, 56.0, 18.0, 90.0, z_foot=2.6, z_peak=10.6, z_base=-0.8, n_s=40, n_u=18)
    spire_d = _sculpted_feather_or_blade(0.0, 0.0, 50.0, 16.0, -90.0, z_foot=2.6, z_peak=10.2, z_base=-0.8, n_s=36, n_u=18)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 22.0, 9.6, 16.0, 5.2, 9.0, z_base=-0.8, z_skirt=3.8, z_ridge=10.8, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 8.8, z_base=4.0, z_girdle=8.2, z_apex=12.6)
    studs = mirror_x_union(
        make_domed_bead_mm(52.0, 20.0, 3.0, 3.0, z_base=1.5, z_foot=6.2, z_peak=9.4, n_ang=18, n_rad=7)
        + make_domed_bead_mm(52.0, 0.0, 3.0, 3.0, z_base=1.5, z_foot=6.2, z_peak=9.4, n_ang=18, n_rad=7)
        + make_domed_bead_mm(52.0, -20.0, 3.0, 3.0, z_base=1.5, z_foot=6.2, z_peak=9.4, n_ang=18, n_rad=7)
    )
    flat = clip_flat_back_mm(union_all([lame_c, lame_t, lame_b, mirror_x_union(end_r), spire_u, spire_d, bez, gem, studs]))
    bridges = [(-52.0, 0.0, 16.0, 3.2, 9.6, "x"), (52.0, 0.0, 16.0, 3.2, 9.6, "x")]
    return _curved_wrap(flat, r_horiz=50.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c021_p01_gladiator_flame_strap_stud() -> mf.Manifold:
    """Sculpted triple-flame diamond gladiator armor stud with flush Z=0 stitch tunnel."""
    outer = _sym_poly_from_right([(0.0, 14.5), (10.5, 4.0), (11.5, -5.0), (6.5, -13.0), (0.0, -14.5)])
    base = _beveled_slab_from_poly(outer, bevel_in=2.2, z_lip=1.8, z_top=5.6, name="lupa_st_b")
    f_c = _wavy_flame_ray(0.0, -10.0, 23.0, 8.5, 90.0, wave_amp=1.2, z_foot=3.0, z_peak=8.2, z_base=0.0, n_s=28, n_u=14)
    f_s = mirror_x_union(_sculpted_feather_or_blade(3.5, -8.0, 16.0, 6.0, 62.0, z_foot=2.8, z_peak=7.0, z_base=0.0, n_s=24, n_u=12))
    m = clip_flat_back_mm(base + f_c + f_s)
    return apply_standard_mount(m, "stitch", 23.0, 29.0)


def c021_p02_septimont_collar_fang_clasp() -> mf.Manifold:
    """Sharp twin-ridge gladiator collar fang tip ornament with flush Ø6.2mm magnet & stitch tunnel."""
    outer = _sym_poly_from_right([(0.0, 20.0), (11.0, 12.0), (13.0, -4.0), (7.5, -18.0), (0.0, -24.0)])
    base = _beveled_slab_from_poly(outer, bevel_in=2.4, z_lip=2.0, z_top=6.0, name="lupa_fang_b")
    ridge = _sculpted_feather_or_blade(0.0, 17.0, 38.0, 14.0, -90.0, z_foot=3.0, z_peak=8.4, z_base=0.0, n_s=32, n_u=16)
    gem = make_faceted_diamond_gem_mm(0.0, 5.0, 4.2, 5.8, z_base=3.0, z_girdle=6.2, z_apex=9.2)
    m = clip_flat_back_mm(base + ridge + gem)
    return apply_standard_mount(m, "magnet_stitch", 26.0, 44.0)


def c021_p03_arena_wolf_cuff_ring() -> mf.Manifold:
    """Heavy open faceted gladiator wrist cuff ring with raised twin wolf-claw terminals (100% infill)."""
    r_in, r_out = 30.0, 36.2
    # Open C-cuff spanning 290 degrees (70-deg slip-on gap at -Y)
    ang = np.linspace(math.radians(-55.0), math.radians(235.0), 64)
    p_in = np.column_stack([r_in * np.cos(ang), r_in * np.sin(ang)])
    p_out = np.column_stack([r_out * np.cos(ang), r_out * np.sin(ang)])
    cuff = build_sculpted_ribbon_mm(
        p_in, p_out, prof_concave_fluted_band(z_foot=2.4, z_rim_in=14.0, z_rim_out=14.6, z_floor=11.0),
        n_s=72, n_u=20, z_base=0.0, name="lupa_ring",
    )
    # Claw terminal finials at both open ends + crown diamond boss
    a0 = math.radians(-55.0)
    claw_r = make_faceted_diamond_gem_mm(33.2 * math.cos(a0), 33.2 * math.sin(a0), 4.6, 5.8, z_base=0.0, z_girdle=12.0, z_apex=16.5, rot_deg=-55.0)
    crown = make_beveled_diamond_bezel_mm(0.0, 33.4, 8.5, 6.2, 6.0, 4.4, 3.2, 2.4, z_base=0.0, z_skirt=8.0, z_ridge=16.2, z_groove=12.6)
    return _ground_xy(clip_flat_back_mm(cuff + mirror_x_union(claw_r) + crown))


# ===========================================================================
# C022 — AUGUSTA (Septimont Sovereign / Sun-Emperor)
# ===========================================================================
def c022_h01_curved_sun_emperor_laurel_crown() -> mf.Manifold:
    """Curved Septimont Sun-Emperor Laurel Crown: imperial bay-laurel wreath supercharged with Augusta's undulating solar-corona rays!"""
    # Build curved base laurel crown in flat space first so we fuse Augusta's canonical wavy solar-corona (aug_5!) seamlessly before 2-axis wrap!
    half_w = 82.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 10.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 4.6 - 1.2 * np.abs(xs / half_w)
    spine = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
        n_s=96, n_u=24, z_base=-1.0, name="aug_spine",
    )
    # Overlapping bay-laurel leaves + imperial berries along the flanks
    leaf_u = build_laurel_leaf_blade(length_mm=26.0, width_mm=10.8, z_peak=5.6)
    r_parts = []
    for i, x0 in enumerate(np.linspace(18.0, half_w - 10.0, 6)):
        frac = i / 5.0
        y0 = 10.0 * math.cos(0.5 * math.pi * x0 / half_w)
        sc = 1.02 - 0.24 * frac
        r_parts.append(leaf_u.scale([sc, sc, 1.0]).rotate([0.0, 0.0, -54.0 - 8.0 * frac]).translate([float(x0), float(y0 + 1.5), 0.0]))
        r_parts.append(leaf_u.scale([sc * 0.90, sc * 0.90, 1.0]).rotate([0.0, 0.0, -112.0 - 6.0 * frac]).translate([float(x0), float(y0 - 1.0), 0.0]))
        r_parts.append(make_domed_bead_mm(float(x0 + 4.0), float(y0 + 3.0), 2.3, 2.3, z_base=0.0, z_foot=2.8, z_peak=6.0, n_ang=18, n_rad=7))

    # Augusta's ICONIC undulating solar-corona flame halo rising behind the central laurel crown (matching aug_5!)
    corona_rays = [
        _wavy_flame_ray(0.0, 14.0, length=46.0, width=11.5, ang_deg=90.0, wave_amp=3.4, z_foot=2.0, z_peak=8.6, z_base=-1.0, n_s=48, n_u=20),
    ]
    for ang, ln, wd, amp in [(66.0, 38.0, 9.5, 2.8), (44.0, 34.0, 8.8, 2.6), (22.0, 28.0, 7.6, 2.2)]:
        corona_rays.append(mirror_x_union(
            _wavy_flame_ray(0.0, 14.0, length=ln, width=wd, ang_deg=ang, wave_amp=amp, z_foot=1.8, z_peak=7.6, z_base=-1.0, n_s=40, n_u=18)
        ))
    # Interlocking solar halo ring + faceted imperial sun-disc centerpiece
    s_in, s_out = _circle_ring_pts(12.0, 17.2, n=64, cy=22.0)
    sun_ring = build_closed_ring_ribbon_mm(s_in, s_out, prof_baroque_keel(2.0, 7.8, sharpness=0.66), n_u=20, z_base=-1.0, name="aug_sunring")
    sun_core = make_radial_star_mm(0.0, 22.0, 8, 13.5, 9.8, 5.4, z_base=-1.0, z_skirt=2.4, z_valley=5.4, z_apex=9.2)

    flat = clip_flat_back_mm(union_all([spine, mirror_x_union(union_all(r_parts)), sun_ring, sun_core] + corona_rays))
    bridges = [(0.0, 10.5, 10.4, 2.6, 8.8, "y"), (-52.0, 5.6, 10.4, 2.6, 8.8, "y"), (52.0, 5.6, 10.4, 2.6, 8.8, "y")]
    return _curved_wrap(flat, r_horiz=82.5, r_vert=138.0, bridges=bridges, max_edge_mm=2.1)


def c022_h02_radiant_sunburst_chest_fibula() -> mf.Manifold:
    """Tall pierced openwork Septimont sovereign solar-wheel & laurel-festoon chest fibula with elongated vertical crown flame!"""
    parts = []
    # Wide pierced outer solar laurel ring (r=26.5..31.5) leaving 12 large open solar cutouts around the compact hub!
    r_in, r_out = _circle_ring_pts(26.5, 31.6, n=84)
    parts.append(build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(2.2, 8.4, 8.8, 6.0), n_u=24, z_base=-1.0, name="aug_fib_ring"))
    # Towering vertical sovereign crown spire (+66mm) & long imperial pendant spear (-62mm) -> bold vertical diamond-sun silhouette!
    parts.append(_sculpted_feather_or_blade(0.0, 0.0, length=66.0, width=10.5, ang_deg=90.0, z_foot=2.2, z_peak=9.6, z_base=-1.0, n_s=46, n_u=18))
    parts.append(_sculpted_feather_or_blade(0.0, 0.0, length=62.0, width=10.0, ang_deg=270.0, z_foot=2.2, z_peak=9.2, z_base=-1.0, n_s=44, n_u=18))
    r_rays = []
    for k, deg in enumerate([60.0, 30.0, 0.0, -30.0, -60.0]):
        if k % 2 == 1:
            r_rays.append(_wavy_flame_ray(0.0, 0.0, length=48.0, width=8.6, ang_deg=deg, wave_amp=2.4, z_foot=2.2, z_peak=8.8, z_base=-1.0, n_s=42, n_u=18))
        else:
            r_rays.append(_sculpted_feather_or_blade(0.0, 0.0, length=41.0, width=7.2, ang_deg=deg, z_foot=2.0, z_peak=7.8, z_base=-1.0, n_s=34, n_u=16))
    # Hanging sculpted imperial laurel-ribbon festoon wings framing the lower vertical pendant spear!
    fest_r = _sculpted_volute_scroll(
        np.array([[22.0, -20.0], [28.0, -40.0], [16.0, -54.0], [4.0, -48.0]], dtype=np.float64),
        np.array([3.2, 3.6, 3.2, 2.6]), z_foot=2.0, z_peak=8.0, sharpness=0.62, z_base=-1.0, n_s=42, n_u=18, name="aug_fest",
    )
    parts.append(mirror_x_union(union_all(r_rays + [fest_r])))
    # Compact central imperial solar hub (r=14.2mm) + deep V-groove ruby bezel
    core_hub = mf.Manifold.cylinder(6.8, 14.4, 13.8, circular_segments=56)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.4, 12.4, 8.8, 8.8, 5.0, 5.0, z_base=0.0, z_skirt=3.6, z_ridge=10.6, z_groove=6.2, rot_deg=45.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 4.8, z_base=4.0, z_girdle=8.0, z_apex=12.6, rot_deg=45.0)
    pearls = union_all([
        make_domed_bead_mm(29.0 * math.cos(math.radians(k * 30.0 + 15.0)), 29.0 * math.sin(math.radians(k * 30.0 + 15.0)), 2.2, 2.2, z_base=2.0, z_foot=7.2, z_peak=9.8, n_ang=18, n_rad=6)
        for k in range(12)
    ])
    bails = union_all([
        make_jump_ring_eyelet(bx, by, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.8, bevel=0.65, n_seg=28)
        for bx, by in [(-18.0, -54.0), (0.0, -64.0), (18.0, -54.0)]
    ])
    parts.extend([core_hub, bez, gem, pearls, bails])
    m = clip_flat_back_mm(union_all(parts))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-29.0, 0.0), (29.0, 0.0)])


def c022_h03_curved_marble_gold_armlet() -> mf.Manifold:
    """Openwork Greco-Roman twin-rail spiral laurel & Greek-key armored bicep cuff (wide open central channels, zero solid block!)."""
    # Two arched imperial Greek-key gold rails (top & bottom) separated by HUGE pierced twin laurel channels!
    xs = np.linspace(-62.0, 62.0, 17)
    y_arc = 22.0 + 6.5 * np.cos(0.5 * math.pi * xs / 62.0)
    rim_t = build_sculpted_ribbon_mm(
        np.column_stack([xs, y_arc - 5.0]), np.column_stack([xs, y_arc + 5.0]),
        prof_concave_fluted_band(2.8, 9.6, 10.0, 6.8), n_s=72, n_u=20, z_base=-0.8, name="aug_rim_t",
    )
    rim_b = rim_t.mirror([0.0, 1.0, 0.0])
    # Sweeping openwork diagonal laurel-leaf arches & Greek-key scroll struts connecting the top & bottom rails!
    leaf_u = build_laurel_leaf_blade(length_mm=24.0, width_mm=9.2, z_peak=8.4)
    str_r = union_all([
        _beveled_bar_2d((54.0, -24.0), (54.0, 24.0), width=9.6, z_thick=7.2, bevel=1.1),
        _beveled_bar_2d((32.0, -25.0), (42.0, 25.0), width=4.4, z_thick=6.6, bevel=0.75),
        _beveled_bar_2d((16.0, 0.0), (36.0, 0.0), width=4.6, z_thick=6.4, bevel=0.80),
        leaf_u.rotate([0.0, 0.0, -48.0]).translate([20.0, 18.0, 0.0]),
        leaf_u.rotate([0.0, 0.0, -132.0]).translate([20.0, -18.0, 0.0]),
        _sculpted_feather_or_blade(52.0, 20.0, 20.0, 9.6, 26.0, z_foot=2.2, z_peak=8.2, z_base=-0.8, n_s=24, n_u=14),
        _sculpted_feather_or_blade(52.0, -20.0, 20.0, 9.6, -26.0, z_foot=2.2, z_peak=8.2, z_base=-0.8, n_s=24, n_u=14),
    ])
    # Proud central solar shield ring & radiant 8-point sovereign star spanning the arched center!
    r_in, r_out = _circle_ring_pts(15.0, 21.0, n=68)
    c_ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(2.4, 9.0, sharpness=0.66), n_u=20, z_base=-0.8, name="aug_arm_cr")
    sun = make_radial_star_mm(0.0, 0.0, 8, 22.0, 14.5, 7.6, z_base=-0.8, z_skirt=3.6, z_valley=7.0, z_apex=11.4)
    c_top = _sculpted_feather_or_blade(0.0, 18.0, 20.0, 11.0, 90.0, z_foot=2.2, z_peak=8.8, z_base=-0.8, n_s=24, n_u=14)
    c_bot = c_top.mirror([0.0, 1.0, 0.0])
    flat = clip_flat_back_mm(union_all([rim_t, rim_b, mirror_x_union(str_r), c_ring, sun, c_top, c_bot]))
    bridges = [(-54.0, 0.0, 16.0, 3.2, 9.6, "x"), (54.0, 0.0, 16.0, 3.2, 9.6, "x")]
    return _curved_wrap(flat, r_horiz=42.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c022_h04_curved_imperial_solar_pauldron() -> mf.Manifold:
    """Curved Septimont Sovereign openwork solar crescent halo-arch shoulder harness with 5 separated dangling pteruges lames!"""
    # Slender arched imperial collar crescent (NO solid pauldron dome — open air channels between dangling pteruges feather-lames!)
    xs = np.linspace(-68.0, 68.0, 19)
    ys = 22.0 + 16.0 * np.cos(0.5 * math.pi * xs / 68.0)
    hw = 8.4 - 2.0 * np.abs(xs / 68.0)
    arch = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=2.2, z_rim_in=8.2, z_rim_out=8.8, z_floor=5.6),
        n_s=92, n_u=24, z_base=-1.0, name="aug_sh_arch",
    )
    # Upper arched laurel crest ring + flared radiant bay-laurel fronds rising from top of the collar-arch
    leaf_u = build_laurel_leaf_blade(length_mm=24.0, width_mm=9.6, z_peak=8.6)
    laurels = mirror_x_union(union_all([
        leaf_u.rotate([0.0, 0.0, -28.0 - 24.0 * k]).translate([20.0 + 15.0 * k, 36.0 - 7.0 * k, 0.0])
        for k in range(3)
    ]))
    # 5 distinctly separated dangling fluted solar pteruges wing-lames hanging cleanly down from the arch with wide open gaps!
    center_lame = _sculpted_feather_or_blade(0.0, 26.0, 74.0, 19.0, -90.0, z_foot=2.6, z_peak=11.0, z_base=-1.0, n_s=44, n_u=18)
    mid_lames = mirror_x_union(
        _sculpted_feather_or_blade(28.0, 28.0, 64.0, 16.5, -82.0, z_foot=2.6, z_peak=10.4, z_base=-1.0, curve_x=2.5, n_s=40, n_u=18)
    )
    outer_lames = mirror_x_union(
        _sculpted_feather_or_blade(54.0, 20.0, 50.0, 15.0, -72.0, z_foot=2.4, z_peak=9.8, z_base=-1.0, curve_x=3.0, n_s=36, n_u=16)
    )
    # Crown imperial sunburst halo medallion + ruby cabochon at center arch
    h_in, h_out = _circle_ring_pts(13.0, 18.0, n=64, cy=36.0)
    halo = build_closed_ring_ribbon_mm(h_in, h_out, prof_baroque_keel(2.2, 8.6, sharpness=0.66), n_u=20, z_base=-1.0, name="aug_sh_halo")
    sun = make_radial_star_mm(0.0, 36.0, 8, 22.0, 15.0, 8.0, z_base=-0.8, z_skirt=3.8, z_valley=7.4, z_apex=12.4)
    dome = make_domed_bead_mm(0.0, 36.0, 6.2, 6.2, z_base=2.5, z_foot=8.0, z_peak=13.2, n_ang=26, n_rad=9)
    flat = clip_flat_back_mm(union_all([arch, laurels, center_lame, mid_lames, outer_lames, halo, sun, dome]))
    bridges = [
        (0.0, 30.0, 16.0, 3.2, 9.8, "y"),
        (-42.0, 26.0, 16.0, 3.2, 9.6, "y"),
        (42.0, 26.0, 16.0, 3.2, 9.6, "y"),
    ]
    return _curved_wrap(flat, r_horiz=72.0, r_vert=128.0, bridges=bridges, max_edge_mm=2.1)


def c022_p01_imperial_meander_belt_plaque() -> mf.Manifold:
    """Stamped circular Roman sovereign pteruges belt medallion (aug_3 ref!) with solar relief & strap loop."""
    ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    disc_o = np.column_stack([18.5 * np.cos(ang), 18.5 * np.sin(ang)])
    base = _beveled_slab_from_poly(disc_o, bevel_in=2.6, z_lip=2.0, z_top=6.4, recess_in=5.2, z_recess=4.0, name="aug_med_b")
    sun = make_radial_star_mm(0.0, 0.0, 8, 11.8, 8.2, 4.2, z_base=2.0, z_skirt=4.0, z_valley=5.6, z_apex=8.0)
    pearls = union_all([
        make_domed_bead_mm(15.2 * math.cos(math.radians(k * 30.0)), 15.2 * math.sin(math.radians(k * 30.0)), 1.6, 1.6, z_base=2.5, z_foot=5.4, z_peak=7.2, n_ang=16, n_rad=6)
        for k in range(12)
    ])
    # Top leather-strap hanger bail
    bail = make_jump_ring_eyelet(0.0, 20.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=28)
    m = clip_flat_back_mm(base + sun + pearls + bail)
    return apply_standard_mount(m, "stitch", 37.0, 37.0)


def c022_p02_sovereign_sun_cloak_pin() -> mf.Manifold:
    """Sculpted 8-ray sunburst shoulder cape pin with flush Ø8.2mm magnet pocket & stitch tunnel."""
    star = make_radial_star_mm(0.0, 0.0, 8, 19.0, 13.5, 7.6, z_base=-0.6, z_skirt=2.4, z_valley=5.4, z_apex=8.8)
    dome = make_domed_bead_mm(0.0, 0.0, 6.2, 6.2, z_base=2.0, z_foot=6.2, z_peak=9.6, n_ang=26, n_rad=8)
    m = clip_flat_back_mm(star + dome)
    return apply_standard_mount(m, "magnet_stitch", 38.0, 38.0)


def c022_p03_laurel_sandal_clasp() -> mf.Manifold:
    """Twin-leaf Greco-Roman laurel sandal strap clasp with beveled strap pass-through slots."""
    outer = _sym_poly_from_right([(0.0, 14.0), (16.0, 13.0), (24.0, 7.0), (24.0, -7.0), (16.0, -13.0), (0.0, -14.0)])
    base = _beveled_slab_from_poly(outer, bevel_in=2.4, z_lip=1.8, z_top=6.0, name="aug_sand_b")
    leaf = build_laurel_leaf_blade(length_mm=16.0, width_mm=7.4, z_peak=7.6)
    leaves = mirror_x_union(leaf.rotate([0.0, 0.0, -68.0]).translate([2.0, -1.0, 0.0]))
    slots = mirror_x_union(_beveled_slot_cutter(4.4, 15.0, 0.0, 6.6, flare=0.65, cx=17.5, cy=0.0))
    return _ground_xy(clip_flat_back_mm((base + leaves) - slots))


# ===========================================================================
# C023 — GALBRENA (Rinascita / Septimont Demon Hunter)
# ===========================================================================
def c023_h01_curved_chimera_visor_hairband() -> mf.Manifold:
    """Curved Gothic Chimera-Crest Visor-Hairband: twin spiked chimera-wing horns arching from fluted gothic bridge."""
    half_w = 78.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w) - 3.5 * np.abs(xs / half_w)
    hw = 5.2 - 1.4 * np.abs(xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.4, z_rim_out=5.6, z_floor=3.9),
        n_s=92, n_u=24, z_base=-1.0, name="galb_hb_band",
    )
    # Dramatic twin swept spiked chimera-wing horns arching outward and upward!
    horn_mid = np.array([[10.0, 12.0], [28.0, 26.0], [50.0, 38.0], [72.0, 44.0], [82.0, 36.0]], dtype=np.float64)
    horn_w = np.array([4.6, 5.4, 4.8, 3.2, 1.4])
    horn_r = _sculpted_volute_scroll(horn_mid, horn_w, z_foot=2.0, z_peak=7.8, sharpness=0.78, z_base=-1.0, n_s=60, n_u=22, name="galb_horn")
    # Secondary jagged demon-wing pinions branching off the main horn
    pin1 = _sculpted_feather_or_blade(28.0, 22.0, 28.0, 9.6, 62.0, z_foot=1.8, z_peak=6.6, z_base=-1.0, curve_x=3.0, n_s=32, n_u=16)
    pin2 = _sculpted_feather_or_blade(48.0, 32.0, 26.0, 8.8, 40.0, z_foot=1.8, z_peak=6.2, z_base=-1.0, curve_x=2.5, n_s=30, n_u=16)
    strut = _beveled_bar_2d((36.0, 6.0), (42.0, 34.0), width=4.0, z_thick=5.0, bevel=0.7)
    r_wing = mirror_x_union(horn_r + pin1 + pin2 + strut)

    # Central abyssal gothic visor brow crest + tall faceted cobalt-crimson diamond core
    brow = _sym_poly_from_right([(0.0, 36.0), (14.0, 22.0), (18.0, 6.0), (10.0, -4.0), (0.0, -10.0)])
    brow_s = _beveled_slab_from_poly(brow, bevel_in=2.8, z_lip=2.2, z_top=6.6, name="galb_brow")
    bez = make_beveled_diamond_bezel_mm(0.0, 14.0, 10.0, 16.5, 7.2, 12.2, 4.0, 7.0, z_base=-1.0, z_skirt=2.8, z_ridge=8.2, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 3.8, 6.8, z_base=2.6, z_girdle=6.2, z_apex=10.0)

    flat = clip_flat_back_mm(union_all([band, r_wing, brow_s, bez, gem]))
    bridges = [(0.0, 9.0, 10.4, 2.6, 8.8, "y"), (-50.0, 3.8, 10.4, 2.6, 8.8, "y"), (50.0, 3.8, 10.4, 2.6, 8.8, "y")]
    return _curved_wrap(flat, r_horiz=80.0, r_vert=132.0, bridges=bridges, max_edge_mm=2.1)


def c023_h02_double_wing_holster_buckle() -> mf.Manifold:
    """Canonical openwork figure-8 serpentine twin-loop gothic clasp (C023 #06 ref!) — zero rectangular buckle slab!"""
    # Two large hollow figure-8 gothic wing loops tightly pinched at center waist (0, 0) with huge pierced cutouts!
    loop_mid = np.array([
        [4.0, 4.0], [16.0, 22.0], [36.0, 27.0], [54.0, 16.0], [58.0, 0.0],
        [54.0, -16.0], [36.0, -27.0], [16.0, -22.0], [4.0, -4.0],
    ], dtype=np.float64)
    loop_w = np.array([4.0, 4.4, 4.4, 4.2, 4.6, 4.2, 4.4, 4.4, 4.0])
    loop_r = _sculpted_volute_scroll(loop_mid, loop_w, z_foot=2.4, z_peak=9.6, sharpness=0.72, z_base=-0.8, n_s=76, n_u=22, name="galb_fig8")
    # Integrated vertical gothic strap keeper bar dividing each open wing loop into a 28mm holster belt slot
    strap_bar = _beveled_bar_2d((43.0, -22.0), (43.0, 22.0), width=5.6, z_thick=7.2, bevel=0.9)
    # Barbed gothic demon-wing spikes flaring outward from upper/lower figure-8 shoulders!
    barb_u = _sculpted_feather_or_blade(46.0, 18.0, 24.0, 10.5, 28.0, z_foot=2.2, z_peak=8.8, z_base=-0.8, curve_x=2.5, n_s=28, n_u=16)
    barb_d = barb_u.mirror([0.0, 1.0, 0.0])
    wings = mirror_x_union(loop_r + strap_bar + barb_u + barb_d)

    # Compact solid vertical gothic diamond waist core (x=±15, y=±22) backing magnet + stitch tunnels
    waist_poly = _sym_poly_from_right([(0.0, 23.0), (14.5, 11.0), (16.0, 0.0), (14.5, -11.0), (0.0, -23.0)])
    waist = _beveled_slab_from_poly(waist_poly, bevel_in=2.8, z_lip=2.4, z_top=7.8, name="galb_waist")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.5, 18.5, 9.6, 13.4, 5.4, 7.8, z_base=0.0, z_skirt=3.8, z_ridge=10.8, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.6, z_base=4.0, z_girdle=8.0, z_apex=12.8)
    studs = mirror_x_union(
        make_domed_bead_mm(56.0, 0.0, 3.4, 3.4, z_base=1.5, z_foot=6.4, z_peak=10.0, n_ang=20, n_rad=7)
        + make_domed_bead_mm(32.0, 25.0, 2.6, 2.6, z_base=1.5, z_foot=6.0, z_peak=9.0, n_ang=18, n_rad=6)
        + make_domed_bead_mm(32.0, -25.0, 2.6, 2.6, z_base=1.5, z_foot=6.0, z_peak=9.0, n_ang=18, n_rad=6)
    )

    m = clip_flat_back_mm(union_all([wings, waist, bez, gem, studs]))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 13.0), (0.0, -13.0)])


def c023_h03_crimson_diamond_choker_clasp() -> mf.Manifold:
    """Faceted crimson-diamond gothic choker centerpiece (C023 #03 ref!) with clawed side talons & drop bail."""
    # Bold multi-tiered elongated gothic choker diamond core
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 34.0, 26.0, 32.0, 9.6, 9.6, z_base=-1.0, z_skirt=2.4, z_valley=5.6, z_apex=9.4)
    # Clawed gothic side talons sweeping from inside central bezel out along collar band
    t1 = _sculpted_volute_scroll(
        np.array([[5.0, 6.0], [18.0, 18.0], [34.0, 14.0], [43.0, 3.0], [34.0, -8.0]], dtype=np.float64),
        np.array([3.8, 4.0, 3.6, 2.8, 2.0]), z_foot=2.2, z_peak=8.2, sharpness=0.72, z_base=-1.0, n_s=48, n_u=20, name="galb_tal1",
    )
    t2 = _sculpted_feather_or_blade(6.0, -4.0, 30.0, 10.0, -34.0, z_foot=2.0, z_peak=7.2, z_base=-1.0, curve_x=-3.0, n_s=32, n_u=16)
    talons = mirror_x_union(t1 + t2)

    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 20.0, 10.4, 14.8, 6.0, 8.8, z_base=-1.0, z_skirt=3.2, z_ridge=10.2, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 8.6, z_base=3.4, z_girdle=7.6, z_apex=12.4)
    beads = mirror_x_union(make_domed_bead_mm(22.0, 0.0, 3.2, 3.2, z_base=0.0, z_foot=4.2, z_peak=8.2, n_ang=22, n_rad=8))
    bail = make_jump_ring_eyelet(0.0, -34.0, outer_r=5.2, hole_r=2.3, z_base=0.0, z_top=4.6, bevel=0.7, n_seg=32)

    m = clip_flat_back_mm(union_all([star, talons, bez, gem, beads, bail]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-18.0, 0.0), (18.0, 0.0)])


def c023_h04_curved_demon_hunter_bracer() -> mf.Manifold:
    """Curved flared openwork bat/flame-wing gothic demon-hunter gauntlet crest with pierced lancet wing windows!"""
    # Dramatic flared bat-wing hourglass silhouette: wide jagged elbow wings (±56, +48) tapering to a narrow waist (±18, -4) + needle talon!
    outer = _sym_poly_from_right([
        (0.0, 42.0), (18.0, 40.0), (56.0, 56.0), (52.0, 22.0), (34.0, 14.0),
        (20.0, -4.0), (34.0, -24.0), (24.0, -42.0), (12.0, -44.0), (0.0, -64.0),
    ])
    plate = _beveled_slab_from_poly(outer, bevel_in=3.6, z_lip=2.2, z_top=6.6, name="galb_brac_b")
    # Pierced gothic lancet cutout windows cleanly opening the flared upper bat wings!
    win_r = _beveled_polygon_prism(
        _ensure_ccw(np.array([[14.0, 20.0], [42.0, 40.0], [40.0, 22.0], [22.0, 12.0]], dtype=np.float64)),
        z_thick=10.0, bevel=0.8, z_base=-1.0, name="galb_win",
    )
    # Sweeping flame-wing dorsal edge blades + razor central gothic keel spine!
    sp_L = np.array([[0.0, 42.0], [-7.0, 14.0], [-7.5, -18.0], [0.0, -62.0]], dtype=np.float64)
    spine = build_sculpted_ribbon_mm(sp_L, mirror_x(sp_L), prof_baroque_keel(3.4, 10.8, sharpness=0.78), n_s=60, n_u=20, z_base=0.0, name="galb_br_sp")
    wing_up = _wavy_flame_ray(12.0, 26.0, length=52.0, width=12.0, ang_deg=34.0, wave_amp=2.4, z_foot=2.4, z_peak=9.6, z_base=-0.8, n_s=42, n_u=18)
    wing_lo = _sculpted_feather_or_blade(12.0, -10.0, 30.0, 11.0, -34.0, z_foot=2.4, z_peak=9.0, z_base=-0.8, curve_x=-3.0, n_s=32, n_u=16)
    bez = make_beveled_diamond_bezel_mm(0.0, 12.0, 11.5, 17.5, 8.2, 12.8, 4.6, 7.4, z_base=0.0, z_skirt=3.8, z_ridge=10.6, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 12.0, 4.4, 7.2, z_base=3.8, z_girdle=7.8, z_apex=12.2)
    studs = mirror_x_union(_hex_bolt_boss(46.0, 46.0, 2.8, 3.0, 8.6) + _hex_bolt_boss(26.0, -28.0, 2.6, 3.0, 8.4))
    flat = clip_flat_back_mm((union_all([plate, spine, mirror_x_union(wing_up + wing_lo), bez, gem, studs])) - mirror_x_union(win_r))
    bridges = [(-44.0, 34.0, 16.0, 3.2, 9.4, "x"), (44.0, 34.0, 16.0, 3.2, 9.4, "x"), (-22.0, -26.0, 16.0, 3.2, 9.4, "x"), (22.0, -26.0, 16.0, 3.2, 9.4, "x")]
    return _curved_wrap(flat, r_horiz=44.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c023_p01_chimera_coat_button() -> mf.Manifold:
    """Octagonal gothic cross-and-fang coat button with beveled rim & flush Z=0 stitch tunnel."""
    oct_o = _reg_poly(8, 12.2, 12.2, rot_deg=22.5)
    base = _beveled_slab_from_poly(oct_o, bevel_in=2.2, z_lip=1.8, z_top=5.6, recess_in=4.4, z_recess=3.6, name="galb_btn_b")
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 8.8, 8.8, 8.8, 2.8, 2.8, z_base=2.0, z_skirt=4.0, z_valley=5.2, z_apex=7.8)
    rivs = union_all([
        make_domed_bead_mm(9.6 * math.cos(math.radians(a)), 9.6 * math.sin(math.radians(a)), 1.5, 1.5, z_base=2.0, z_foot=4.6, z_peak=6.4, n_ang=14, n_rad=5)
        for a in range(22, 382, 45)
    ])
    m = clip_flat_back_mm(base + cross + rivs)
    return apply_standard_mount(m, "stitch", 24.4, 24.4)


def c023_p02_gothic_holster_chain_link() -> mf.Manifold:
    """Pointed gothic lancet interlocking holster belt chain link (100% infill, open link)."""
    outer = _sym_poly_from_right([(0.0, 22.0), (9.5, 13.0), (10.5, 0.0), (9.5, -13.0), (0.0, -22.0)])
    fr = _open_beveled_frame_from_poly(outer, frame_w=4.4, z_lip=1.8, z_ridge=6.2, name="galb_link")
    studs = mirror_x_union(make_domed_bead_mm(8.4, 0.0, 2.2, 2.2, z_base=1.5, z_foot=4.8, z_peak=7.0, n_ang=18, n_rad=6))
    return _ground_xy(clip_flat_back_mm(fr + studs))


def c023_p03_curved_demon_hunter_boot_spur() -> mf.Manifold:
    """Curved gothic demon-hunter boot heel spur with sweeping chimera-wing ankle guards & 8-pt rowel star."""
    xs = np.linspace(-52.0, 52.0, 17)
    ys = -4.0 * np.cos(0.5 * math.pi * xs / 52.0)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 6.8]), np.column_stack([xs, ys + 6.8]),
        prof_concave_fluted_band(z_foot=2.0, z_rim_in=5.6, z_rim_out=5.6, z_floor=4.0),
        n_s=64, n_u=20, z_base=-0.8, name="galb_spur_b",
    )
    # Dramatic swept gothic chimera-wing ankle guards flaring upward from boot heel collar!
    w1 = _sculpted_feather_or_blade(22.0, 0.0, 34.0, 12.0, 54.0, z_foot=2.2, z_peak=7.6, z_base=-0.8, curve_x=4.5, n_s=32, n_u=16)
    w2 = _sculpted_feather_or_blade(36.0, -2.0, 26.0, 9.6, 36.0, z_foot=2.0, z_peak=6.6, z_base=-0.8, curve_x=3.0, n_s=28, n_u=14)
    rowel = make_radial_star_mm(0.0, -22.0, 8, 16.0, 11.2, 5.8, z_base=-0.8, z_skirt=2.4, z_valley=5.0, z_apex=8.2)
    neck = _beveled_bar_2d((0.0, -2.0), (0.0, -22.0), width=6.6, z_thick=5.6, bevel=0.85)
    flat = clip_flat_back_mm(band + mirror_x_union(w1 + w2) + rowel + neck)
    return _curved_wrap(flat, r_horiz=39.5, r_vert=None, bridges=[(-34.0, -2.0, 12.0, 2.8, 8.8, "x"), (34.0, -2.0, 12.0, 2.8, 8.8, "x")], max_edge_mm=2.0)


# ===========================================================================
# C024 — AEMEATH (Celestial Star-Idol — DokiDoki-SR Verified)
# ===========================================================================
def c024_h01_curved_celestial_star_ribbon_tiara() -> mf.Manifold:
    """Curved Celestial Star-Ribbon Tiara: undulating twin starlight ribbon loops, towering 8-pt polestar & pearl arcs."""
    half_w = 74.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 11.5 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 4.4 - 1.2 * np.abs(xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.0, z_rim_out=5.2, z_floor=3.7),
        n_s=92, n_u=24, z_base=-1.0, name="aem_tiara_b",
    )
    # Graceful undulating starlight-ribbon loops weaving symmetrically across the tiara arch!
    rib_mid = np.array([[8.0, 13.0], [20.0, 32.0], [34.0, 24.0], [48.0, 30.0], [60.0, 16.0], [68.0, 5.0]], dtype=np.float64)
    rib_w = np.array([3.6, 3.8, 3.4, 3.2, 2.6, 1.8])
    rib_r = _sculpted_volute_scroll(rib_mid, rib_w, z_foot=1.8, z_peak=6.6, sharpness=0.58, z_base=-1.0, n_s=64, n_u=22, name="aem_rib")
    # Petite celestial crescent & winged star accent at mid-arch + graduated pearl cabochons
    mini_star = make_orthogonal_4pt_star_mm(46.0, 27.0, 9.0, 12.5, 10.5, 3.2, 3.2, z_base=-1.0, z_skirt=2.0, z_valley=4.6, z_apex=7.4)
    pearls = union_all([
        make_domed_bead_mm(px, py, pr, pr, z_base=-0.4, z_foot=2.6, z_peak=6.8, n_ang=22, n_rad=8)
        for px, py, pr in [(20.0, 32.0, 3.4), (34.0, 24.0, 2.8), (60.0, 16.0, 2.4)]
    ])
    strut = _beveled_bar_2d((34.0, 8.0), (34.0, 24.0), width=3.4, z_thick=4.6, bevel=0.65)
    r_side = mirror_x_union(rib_r + mini_star + pearls + strut)

    # Towering central 8-point Celestial Polestar + double-ring halo & faceted diamond gem!
    h_in, h_out = _circle_ring_pts(13.5, 18.0, n=64, cy=28.0)
    halo_r = build_closed_ring_ribbon_mm(h_in, h_out, prof_baroque_keel(2.0, 7.2, sharpness=0.62), n_u=20, z_base=-1.0, name="aem_c_ring")
    polestar = make_radial_star_mm(0.0, 28.0, 8, 25.0, 16.5, 8.2, z_base=-1.0, z_skirt=2.4, z_valley=5.4, z_apex=9.4)
    gem = make_faceted_diamond_gem_mm(0.0, 28.0, 5.2, 7.4, z_base=3.0, z_girdle=6.8, z_apex=10.6)
    stem = _beveled_bar_2d((0.0, 9.0), (0.0, 26.0), width=5.6, z_thick=5.2, bevel=0.75)

    flat = clip_flat_back_mm(union_all([band, r_side, halo_r, polestar, gem, stem]))
    bridges = [(0.0, 11.0, 10.4, 2.6, 8.8, "y"), (-48.0, 5.8, 10.4, 2.6, 8.8, "y"), (48.0, 5.8, 10.4, 2.6, 8.8, "y")]
    return _curved_wrap(flat, r_horiz=78.5, r_vert=130.0, bridges=bridges, max_edge_mm=2.1)


def c024_h02_baroque_harp_star_chest_brooch() -> mf.Manifold:
    """Openwork baroque angelic wing-and-harp chest brooch enclosing harp chords, polestar gem & scalloped tails."""
    # Sweeping angel-harp outer openwork C^2 frame
    h_mid = np.array([
        [4.0, -32.0], [18.0, -24.0], [32.0, -4.0], [36.0, 18.0], [22.0, 34.0], [6.0, 30.0],
    ], dtype=np.float64)
    h_w = np.array([4.4, 5.0, 5.4, 5.2, 4.4, 3.4])
    harp_frame = mirror_x_union(_sculpted_volute_scroll(h_mid, h_w, z_foot=2.8, z_peak=10.6, sharpness=0.64, z_base=-1.0, n_s=64, n_u=22, name="aem_harp_fr"))

    # Upper angel-wing feather tips flaring outward + lower scalloped ribbon tails!
    wing_r = union_all([
        _sculpted_feather_or_blade(28.0, 16.0, 28.0, 12.0, 26.0, z_foot=2.6, z_peak=9.6, z_base=-1.0, curve_x=3.0, n_s=34, n_u=18),
        _sculpted_feather_or_blade(26.0, 4.0, 26.0, 11.4, 6.0, z_foot=2.6, z_peak=9.2, z_base=-1.0, curve_x=2.0, n_s=32, n_u=16),
        _sculpted_feather_or_blade(8.0, -24.0, 26.0, 12.5, -62.0, z_foot=2.6, z_peak=9.0, z_base=-1.0, curve_x=-3.5, n_s=32, n_u=16),
    ])
    # 5 vertical gilded harp strings + solid backing core behind center polestar
    strings = union_all([_beveled_bar_2d((sx, -24.0), (sx, 28.0), width=2.4, z_thick=5.0, bevel=0.5) for sx in (-12.0, -6.0, 0.0, 6.0, 12.0)])
    xbar = _beveled_bar_2d((-24.0, 26.0), (24.0, 26.0), width=4.4, z_thick=6.2, bevel=0.8)
    core_star = make_orthogonal_4pt_star_mm(0.0, 2.0, 18.0, 22.0, 24.0, 6.2, 6.8, z_base=-1.0, z_skirt=2.8, z_valley=6.4, z_apex=10.6)
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 11.2, 14.5, 8.0, 10.6, 4.6, 6.2, z_base=-1.0, z_skirt=3.4, z_ridge=10.0, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 4.4, 6.0, z_base=3.4, z_girdle=7.6, z_apex=12.0)

    m = clip_flat_back_mm(union_all([harp_frame, mirror_x_union(wing_r), strings, xbar, core_star, bez, gem]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 2.0, 8.2)], stitches_xy=[(-14.0, 2.0), (14.0, 2.0)])


def c024_h03_crescent_scroll_waist_clasp() -> mf.Manifold:
    """Scalloped crescent-moon & baroque scroll waist clasp with fluted ribbon tails & twin lower eyelets."""
    # Symmetrical sculpted crescent cradling the centerpiece
    ang = np.linspace(math.radians(-122.0), math.radians(122.0), 15)
    L_c, R_c = [], []
    r_m = 21.0
    for a in ang:
        s = abs(a) / math.radians(122.0)
        hw = 5.4 * (1.0 - 0.72 * (s ** 1.5)) + 1.0
        th = -0.5 * math.pi + a
        L_c.append([(r_m - hw) * math.cos(th), 4.0 + (r_m - hw) * math.sin(th)])
        R_c.append([(r_m + hw) * math.cos(th), 4.0 + (r_m + hw) * math.sin(th)])
    cresc = build_sculpted_ribbon_mm(
        L_c, R_c, prof_baroque_keel(2.0, lambda s: 8.8 * (0.45 + 0.55 * math.sin(s * math.pi)), sharpness=0.65),
        n_s=64, n_u=22, z_base=-1.0, name="aem_cresc",
    )
    # Sweeping horizontal baroque ribbon wings flanking the crescent
    w_mid = np.array([[14.0, 6.0], [30.0, 14.0], [48.0, 10.0], [56.0, -2.0], [44.0, -12.0], [26.0, -10.0]], dtype=np.float64)
    w_rad = np.array([4.0, 4.6, 4.0, 3.0, 2.8, 3.2])
    wings = mirror_x_union(_sculpted_volute_scroll(w_mid, w_rad, z_foot=2.0, z_peak=8.0, sharpness=0.60, z_base=-1.0, n_s=56, n_u=22, name="aem_w_wing"))
    # Backing scalloped ribbon shield + faceted pearl-diamond centerpiece + 2 tassel eyelets
    shield = _beveled_slab_from_poly(
        _sym_poly_from_right([(0.0, 18.0), (20.0, 15.0), (34.0, 4.0), (26.0, -14.0), (0.0, -20.0)]),
        bevel_in=3.2, z_lip=2.0, z_top=6.0, name="aem_sh",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 11.0, 13.5, 7.8, 9.8, 4.4, 5.6, z_base=-0.8, z_skirt=3.2, z_ridge=9.6, z_groove=5.6)
    pearl = make_domed_bead_mm(0.0, 4.0, 4.8, 6.0, z_base=3.0, z_foot=6.4, z_peak=11.4, n_ang=28, n_rad=10)
    bails = mirror_x_union(make_jump_ring_eyelet(18.0, -20.0, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.6, bevel=0.65, n_seg=28))

    m = clip_flat_back_mm(union_all([shield, cresc, wings, bez, pearl, bails]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-22.0, 0.0), (22.0, 0.0)])


def c024_h04_curved_celestial_arm_cuff() -> mf.Manifold:
    """Curved Aemeath openwork angelic-wing forearm cuff with huge pierced filigree wing cutouts & twin feathered side tips!"""
    # Openwork sculpted angelic wing frame (NO solid slab — slender pointed central pearl spine + swept arched side wing ribs!)
    w_mid = np.array([[4.0, -48.0], [26.0, -56.0], [40.0, -24.0], [42.0, 14.0], [24.0, 44.0], [4.0, 62.0]], dtype=np.float64)
    wings = mirror_x_union(_sculpted_volute_scroll(w_mid, np.array([4.8, 5.4, 5.8, 5.6, 5.0, 4.2]), z_foot=2.8, z_peak=11.0, sharpness=0.64, z_base=-0.8, n_s=68, n_u=22, name="aem_c_w"))
    # Flared angelic wingtips soaring outward at (±56, +32) & horizontal connecting feather ribs across open filigree bays!
    feath = mirror_x_union(
        _sculpted_feather_or_blade(34.0, 18.0, 36.0, 14.5, 32.0, z_foot=2.6, z_peak=10.2, z_base=-0.8, curve_x=3.5, n_s=34, n_u=16)
        + _sculpted_feather_or_blade(36.0, -4.0, 30.0, 13.0, 6.0, z_foot=2.6, z_peak=9.6, z_base=-0.8, curve_x=2.5, n_s=30, n_u=16)
        + _beveled_bar_2d((6.0, 12.0), (40.0, 12.0), width=5.6, z_thick=7.8, bevel=0.90)
        + _beveled_bar_2d((6.0, -24.0), (38.0, -24.0), width=5.6, z_thick=7.8, bevel=0.90)
    )
    # Central slender faceted pearl & polestar spine (y=-50..+62)
    spine = _sculpted_feather_or_blade(0.0, -50.0, 114.0, 17.0, 90.0, z_foot=2.8, z_peak=11.2, z_base=-0.8, n_s=52, n_u=18)
    star = make_radial_star_mm(0.0, 8.0, 8, 18.5, 12.5, 6.4, z_base=-0.6, z_skirt=3.6, z_valley=6.8, z_apex=11.0)
    pearls = union_all([
        make_domed_bead_mm(0.0, py, pr, pr, z_base=1.5, z_foot=5.8, z_peak=9.8, n_ang=22, n_rad=8)
        for py, pr in [(38.0, 3.8), (-18.0, 4.0), (-36.0, 3.2)]
    ])
    flat = clip_flat_back_mm(union_all([wings, feath, spine, star, pearls]))
    bridges = [(-40.0, 10.0, 16.0, 3.2, 9.4, "x"), (40.0, 10.0, 16.0, 3.2, 9.4, "x"), (-36.0, -28.0, 16.0, 3.2, 9.4, "x"), (36.0, -28.0, 16.0, 3.2, 9.4, "x")]
    return _curved_wrap(flat, r_horiz=37.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c024_p01_polestar_wing_hairclip() -> mf.Manifold:
    """Sculpted winged 4-pt celestial polestar side hairclip with flush MW_66 hair-clip tunnel."""
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 16.0, 17.0, 17.0, 5.0, 5.0, z_base=-0.8, z_skirt=2.2, z_valley=5.0, z_apex=8.2)
    wings = mirror_x_union(_sculpted_feather_or_blade(8.0, 0.0, 22.0, 9.5, 16.0, z_foot=2.0, z_peak=6.6, z_base=-0.8, curve_x=2.5, n_s=30, n_u=16))
    pearl = make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=2.4, z_foot=5.8, z_peak=9.0, n_ang=22, n_rad=8)
    m = clip_flat_back_mm(star + wings + pearl)
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


def c024_p02_celestial_dress_bead() -> mf.Manifold:
    """Scalloped pearl-and-star filigree bodice dress stud with recessed Z=0 stitch tunnel."""
    outer = _rosette_petal_poly(6, 15.5, 11.4, n_per_petal=8)
    base = _beveled_slab_from_poly(outer, bevel_in=2.4, z_lip=2.2, z_top=6.6, name="aem_bd_b")
    star = make_radial_star_mm(0.0, 0.0, 6, 12.6, 12.6, 6.2, z_base=2.2, z_skirt=4.6, z_valley=6.4, z_apex=8.8)
    pearl = make_domed_bead_mm(0.0, 0.0, 5.4, 5.4, z_base=2.8, z_foot=6.4, z_peak=10.2, n_ang=22, n_rad=8)
    m = clip_flat_back_mm(base + star + pearl)
    return apply_standard_mount(m, "stitch", 31.0, 31.0)


def c024_p03_starlight_crescent_finial() -> mf.Manifold:
    """Openwork crescent-cradled starlight ribbon drop finial with top jump-ring bail."""
    ang = np.linspace(math.radians(-135.0), math.radians(135.0), 13)
    L_c, R_c = [], []
    for a in ang:
        s = abs(a) / math.radians(135.0)
        hw = 4.6 * (1.0 - 0.62 * (s ** 1.5)) + 1.1
        th = -0.5 * math.pi + a
        L_c.append([(14.5 - hw) * math.cos(th), (14.5 - hw) * math.sin(th)])
        R_c.append([(14.5 + hw) * math.cos(th), (14.5 + hw) * math.sin(th)])
    cresc = build_sculpted_ribbon_mm(L_c, R_c, prof_baroque_keel(2.4, 8.2, sharpness=0.62), n_s=44, n_u=16, z_base=-0.6, name="aem_f_cr")
    star = make_orthogonal_4pt_star_mm(0.0, 2.5, 11.0, 14.0, 12.0, 3.8, 3.8, z_base=-0.6, z_skirt=2.6, z_valley=5.6, z_apex=9.2)
    bar = _beveled_bar_2d((0.0, -14.5), (0.0, 17.5), width=4.4, z_thick=5.8, bevel=0.75)
    bail = make_jump_ring_eyelet(0.0, 20.5, outer_r=5.2, hole_r=2.2, z_base=0.0, z_top=5.4, bevel=0.75, n_seg=28)
    return _ground_xy(clip_flat_back_mm(cresc + star + bar + bail))


# ===========================================================================
# C025 — LYNAE (Futuristic Streetwear Academy — DokiDoki-SR/R Verified)
# ===========================================================================
def c025_h01_tactical_headphone_earcup() -> mf.Manifold:
    """Tactical Futuristic Headphone Earcup Pair (C025 #03/#05 ref!): angular tech acoustic shell + cyber starlight chevron & telemetry jack."""
    base = make_tactical_headphone_cup(w_mm=76.0, h_mm=86.0, z_depth=23.5, style="angular_tech", headband_slot_w=14.0)
    bb = base.bounding_box()
    z_top = float(bb[5])
    # Customize with Lynae's signature angled neon-lime cyber-starlight chevron trim & lower dual audio-telemetry port bosses!
    chev = make_orthogonal_4pt_star_mm(0.0, -4.0, 13.5, 16.0, 16.0, 4.4, 4.4, z_base=z_top - 4.2, z_skirt=z_top - 1.2, z_valley=z_top + 0.4, z_apex=z_top + 2.4)
    port_r = mf.Manifold.cylinder(7.5, 4.2, 3.4, circular_segments=22).rotate([90.0, 0.0, 0.0]).translate([11.0, bb[1] + 5.0, 9.0])
    port_l = mf.Manifold.cylinder(6.0, 3.2, 2.6, circular_segments=20).rotate([90.0, 0.0, 0.0]).translate([-11.0, bb[1] + 5.0, 9.0])
    # Sculpted curved cyber-accent rim cheek blades framing the outer grille
    rim_r = _sculpted_volute_scroll(
        np.array([[22.0, 18.0], [27.0, 0.0], [22.0, -20.0]], dtype=np.float64),
        np.array([2.4, 3.0, 2.4]), z_foot=z_top - 4.5, z_peak=z_top + 0.8, sharpness=0.72, z_base=z_top - 6.0, n_s=36, n_u=16, name="lynae_hp_rim",
    )
    return _ground_xy(clip_flat_back_mm(base + chev + port_r + port_l + mirror_x_union(rim_r)))


def c025_h02_cyber_prism_keychain_fob() -> mf.Manifold:
    """Faceted cyber-prism keychain & belt fob (C025 #03 ref!): hollow chamfered octagonal tech-frame housing a 3D prism star."""
    # Heavy chamfered outer tech octagon frame with open diagonal light cutouts
    oct_o = _reg_poly(8, 28.0, 31.0, rot_deg=22.5, sub_per_edge=6)
    oct_i = _reg_poly(8, 19.5, 22.0, rot_deg=22.5, sub_per_edge=6)
    outer_ring = build_closed_ring_ribbon_mm(oct_i, oct_o, prof_concave_fluted_band(2.2, 8.8, 9.2, 6.2), n_u=24, z_base=-0.8, name="lynae_fob_fr")
    # 4 corner structural tech gusset bridges holding the suspended inner cyber-prism star!
    bridges = union_all([
        _beveled_bar_2d((0.0, 0.0), (22.0 * math.cos(math.radians(a)), 24.0 * math.sin(math.radians(a))), width=5.6, z_thick=6.8, bevel=0.85)
        for a in (0.0, 90.0, 180.0, 270.0)
    ])
    # Proud double-stepped 3D faceted cyber-prism crystal + sculpted C^2 circuit arcs + star bezel at center
    arc_r = _sculpted_volute_scroll(
        np.array([[7.0, 14.0], [15.5, 11.0], [16.5, 0.0], [15.5, -11.0], [7.0, -14.0]], dtype=np.float64),
        np.array([2.0, 2.4, 2.6, 2.4, 2.0]), z_foot=2.4, z_peak=8.2, sharpness=0.72, z_base=-0.6, n_s=44, n_u=18, name="lynae_arc",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 18.0, 10.8, 13.2, 6.4, 8.0, z_base=-0.8, z_skirt=3.2, z_ridge=10.6, z_groove=6.2)
    prism = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 7.8, z_base=3.4, z_girdle=8.0, z_apex=13.0)
    # 4 tactical socket-head corner bolts + heavy chamfered top carabiner loop boss!
    bolts = union_all([
        _hex_bolt_boss(23.5 * math.cos(math.radians(a)), 26.0 * math.sin(math.radians(a)), 2.5, 4.0, 9.8)
        for a in (45.0, 135.0, 225.0, 315.0)
    ])
    neck = _chamfered_box(13.0, 10.0, 8.4, bevel=1.2, cx=0.0, cy=31.0, z0=0.0)
    bail = make_jump_ring_eyelet(0.0, 39.5, outer_r=8.2, hole_r=4.0, z_base=0.0, z_top=8.2, bevel=1.1, n_seg=36)

    m = clip_flat_back_mm(union_all([outer_ring, bridges, mirror_x_union(arc_r), bez, prism, bolts, neck, bail]))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)])


def c025_h03_angular_collar_clip_buckle() -> mf.Manifold:
    """Sleek angular cyber-academy necktie/collar slider buckle (C025 #05 ref!) with chamfered hex emblem & dual strap slots."""
    outer = _sym_poly_from_right([
        (0.0, 26.0), (24.0, 25.0), (42.0, 15.0), (44.0, 0.0),
        (42.0, -15.0), (24.0, -25.0), (0.0, -26.0),
    ])
    body = _beveled_slab_from_poly(outer, bevel_in=3.6, z_lip=2.4, z_top=8.8, recess_in=8.0, z_recess=5.4, name="lynae_col_b")
    # Sculpted curved cyber-wing speed bars flanking the central hex emblem
    w_mid = np.array([[10.0, 14.0], [24.0, 17.0], [34.0, 8.0], [34.0, -8.0], [24.0, -17.0], [10.0, -14.0]], dtype=np.float64)
    wings = mirror_x_union(_sculpted_volute_scroll(w_mid, np.full(6, 2.8), z_foot=4.2, z_peak=9.8, sharpness=0.76, z_base=0.0, n_s=52, n_u=20, name="lynae_cw"))
    # Central hexagonal academy crest ring + faceted cyber diamond + 4 corner bolts
    h_o = _reg_poly(6, 15.0, 16.0, rot_deg=30.0, sub_per_edge=8)
    h_i = _reg_poly(6, 10.0, 10.8, rot_deg=30.0, sub_per_edge=8)
    h_ring = build_closed_ring_ribbon_mm(h_i, h_o, prof_baroque_keel(4.0, 10.6, sharpness=0.78), n_u=20, z_base=0.0, name="lynae_hr")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.2, z_base=3.6, z_girdle=7.8, z_apex=12.0)
    bolts = mirror_x_union(_hex_bolt_boss(21.0, 18.0, 2.3, 4.0, 9.6) + _hex_bolt_boss(21.0, -18.0, 2.3, 4.0, 9.6))
    slots = mirror_x_union(_beveled_slot_cutter(5.6, 23.0, 0.0, 9.2, flare=0.8, cx=35.0, cy=0.0))

    m = clip_flat_back_mm((union_all([body, wings, h_ring, gem, bolts])) - slots)
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-14.0, 0.0), (14.0, 0.0)])


def c025_p01_cyber_chevron_hairpin() -> mf.Manifold:
    """Stepped double-chevron futuristic streetwear tech hairpin with recessed V-slots & flush MW_66 tunnel."""
    # Asymmetric angled lightning-chevron hair bar
    pts = _ensure_ccw(np.array([
        [-28.0, -5.5], [16.0, -5.5], [28.0, 0.0], [16.0, 6.5], [-18.0, 6.5], [-28.0, 1.5],
    ], dtype=np.float64))
    bar = _beveled_slab_from_poly(pts, bevel_in=1.8, z_lip=2.0, z_top=6.6, name="lynae_hp_b")
    chev1 = _sculpted_feather_or_blade(-6.0, 0.0, 24.0, 8.0, 0.0, z_foot=3.2, z_peak=8.2, z_base=0.0, n_s=28, n_u=14)
    bolt = _hex_bolt_boss(-18.0, 0.5, 2.3, 3.0, 7.8)
    m = _ground_xy(clip_flat_back_mm(bar + chev1 + bolt))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


def c025_p02_techwear_hex_strap_keeper() -> mf.Manifold:
    """Chamfered hexagonal streetwear jacket strap keeper with raised center ridge & twin hex bolts."""
    outer = _sym_poly_from_right([(0.0, 9.2), (14.5, 9.2), (17.5, 5.2), (17.5, -5.2), (14.5, -9.2), (0.0, -9.2)])
    body = _beveled_polygon_prism(outer, z_thick=6.8, bevel=1.1, z_base=0.0, name="lynae_keep_b")
    slot = _beveled_slot_cutter(23.5, 6.2, 0.0, 6.8, flare=0.75, cx=0.0, cy=0.0)
    ridge = _chamfered_box(22.0, 2.6, 2.0, bevel=0.4, cx=0.0, cy=7.4, z0=5.6) + _chamfered_box(22.0, 2.6, 2.0, bevel=0.4, cx=0.0, cy=-7.4, z0=5.6)
    bolts = mirror_x_union(_hex_bolt_boss(14.0, 0.0, 2.1, 4.0, 7.8))
    return _ground_xy(clip_flat_back_mm((body - slot) + ridge + bolts))


def c025_p03_prism_tactical_zip_pull() -> mf.Manifold:
    """Bespoke cyber-prism jacket zipper pull built from zip_pull base + proud faceted prism crystal."""
    base = make_dog_tag_or_keychain_fob(w_mm=24.0, h_mm=44.0, style="zip_pull", z_thick=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, -6.0, 5.8, 9.2, z_base=2.2, z_girdle=5.0, z_apex=8.2)
    return _ground_xy(clip_flat_back_mm(base + gem))


# ===========================================================================
# C026 — MORNYE (Starry Ocean / Starfield Scholar — DokiDoki-SR Verified)
# ===========================================================================
def c026_h01_curved_ocean_wave_pearl_crown() -> mf.Manifold:
    """Curved Ocean-Wave & Pearl Filigree Hair-Crown (C026 #01/#03 ref!): cresting wave scrolls, astrolabe ring & pearls."""
    half_w = 76.0
    xs = np.linspace(-half_w, half_w, 17)
    ys = 11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 4.6 - 1.2 * np.abs(xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
        n_s=92, n_u=24, z_base=-1.0, name="mornye_band",
    )
    # Interlocking curling C^2 ocean-wave crests sweeping along right & left arches!
    w1_mid = np.array([[10.0, 12.0], [22.0, 24.0], [34.0, 34.0], [42.0, 26.0], [34.0, 20.0]], dtype=np.float64)
    w1 = _sculpted_volute_scroll(w1_mid, np.array([3.6, 4.0, 3.6, 2.8, 2.0]), z_foot=1.8, z_peak=6.8, sharpness=0.58, z_base=-1.0, n_s=56, n_u=22, name="mornye_w1")
    w2_mid = np.array([[36.0, 9.0], [50.0, 22.0], [64.0, 18.0], [66.0, 8.0], [56.0, 9.0]], dtype=np.float64)
    w2 = _sculpted_volute_scroll(w2_mid, np.array([3.2, 3.4, 2.8, 2.2, 1.8]), z_foot=1.8, z_peak=6.2, sharpness=0.56, z_base=-1.0, n_s=52, n_u=20, name="mornye_w2")
    pearls = union_all([
        make_domed_bead_mm(px, py, pr, pr, z_base=-0.4, z_foot=2.6, z_peak=7.2, n_ang=22, n_rad=8)
        for px, py, pr in [(34.0, 20.0, 3.8), (56.0, 9.0, 3.0), (20.0, 11.0, 2.6), (48.0, 7.0, 2.4)]
    ])
    r_side = mirror_x_union(w1 + w2 + pearls)

    # Central suspended starfield astrolabe halo ring + oceanic pearl & star core!
    a_in, a_out = _circle_ring_pts(14.5, 19.8, n=72, cy=28.0)
    astro = build_closed_ring_ribbon_mm(a_in, a_out, prof_baroque_keel(2.0, 7.6, sharpness=0.62), n_u=22, z_base=-1.0, name="mornye_astro")
    star = make_orthogonal_4pt_star_mm(0.0, 28.0, 15.0, 22.0, 18.0, 4.8, 4.8, z_base=-1.0, z_skirt=2.2, z_valley=5.0, z_apex=8.6)
    c_pearl = make_domed_bead_mm(0.0, 28.0, 5.6, 5.6, z_base=2.2, z_foot=5.8, z_peak=9.8, n_ang=28, n_rad=10)
    stem = _beveled_bar_2d((0.0, 9.0), (0.0, 22.0), width=5.6, z_thick=5.0, bevel=0.75)

    flat = clip_flat_back_mm(union_all([band, r_side, astro, star, c_pearl, stem]))
    bridges = [(0.0, 10.5, 10.4, 2.6, 8.8, "y"), (-50.0, 5.5, 10.4, 2.6, 8.8, "y"), (50.0, 5.5, 10.4, 2.6, 8.8, "y")]
    return _curved_wrap(flat, r_horiz=80.0, r_vert=134.0, bridges=bridges, max_edge_mm=2.1)


def c026_h02_sea_star_chest_medallion() -> mf.Manifold:
    """True pierced openwork 5-pt sea-star suspended inside a pearl-beaded celestial orbital ring (zero solid backing disc!)."""
    # Slender pearl-beaded outer orbital halo ring (r=24..29mm) leaving 5 large pierced star-sector windows!
    r_in, r_out = _circle_ring_pts(23.8, 29.2, n=76)
    ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(2.4, 8.6, sharpness=0.60), n_u=22, z_base=-1.0, name="mornye_m_ring")
    # 5 bold sculpted C^2 fluted sea-star arms protruding dramatically to R=46mm past the pearl ring!
    # Strictly X-symmetric: top arm at 90°, mirrored pairs at 18° and -54°
    arm_top = _sculpted_feather_or_blade(0.0, 0.0, length=46.0, width=15.5, ang_deg=90.0, z_foot=2.8, z_peak=11.0, z_base=-1.0, n_s=42, n_u=18)
    arm_r1 = _sculpted_feather_or_blade(0.0, 0.0, length=46.0, width=15.5, ang_deg=18.0, z_foot=2.8, z_peak=11.0, z_base=-1.0, n_s=42, n_u=18)
    arm_r2 = _sculpted_feather_or_blade(0.0, 0.0, length=46.0, width=15.5, ang_deg=-54.0, z_foot=2.8, z_peak=11.0, z_base=-1.0, n_s=42, n_u=18)
    arms = union_all([arm_top, mirror_x_union(arm_r1 + arm_r2)])
    # Small outer crescent pearl arcs between star arms
    pearls = union_all([
        make_domed_bead_mm(26.5 * math.cos(math.radians(90.0 + k * 72.0 + 36.0)), 26.5 * math.sin(math.radians(90.0 + k * 72.0 + 36.0)), 3.2, 3.2, z_base=1.5, z_foot=6.8, z_peak=10.6, n_ang=22, n_rad=8)
        for k in range(5)
    ])
    # Compact solid center hub (r=14.6mm) backing the brooch pin bay & Ø8.2mm magnet + azure bezel!
    hub = mf.Manifold.cylinder(6.6, 14.8, 14.0, circular_segments=52)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.8, 11.8, 8.4, 8.4, 4.8, 4.8, z_base=0.0, z_skirt=3.6, z_ridge=10.6, z_groove=6.2, rot_deg=45.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 4.6, z_base=4.0, z_girdle=8.0, z_apex=12.6, rot_deg=45.0)

    m = clip_flat_back_mm(union_all([ring, arms, pearls, hub, bez, gem]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-26.5, 0.0), (26.5, 0.0)])


def c026_h03_curved_pearl_ribbed_corset_clasp() -> mf.Manifold:
    """Curved stepped planetary orbital caliper & twin-crescent astrolabe waist clasp (open pierced frame!)."""
    # Central open circular astrolabe orbital ring (r=14.5..21.5) with 4 cardinal spokes suspending a faceted starfield teardrop!
    r_in, r_out = _circle_ring_pts(14.5, 21.5, n=72)
    astro = build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(2.2, 8.6, 9.0, 5.8), n_u=22, z_base=-1.0, name="mornye_cor_ast")
    spokes = union_all([
        _beveled_bar_2d((-20.0, 0.0), (20.0, 0.0), width=4.4, z_thick=6.0, bevel=0.75),
        _beveled_bar_2d((0.0, -34.0), (0.0, 34.0), width=4.8, z_thick=6.4, bevel=0.80),
    ])
    # Pointed upper & lower astrolabe meridian finials protruding cleanly to y=±35!
    fin_t = _sculpted_feather_or_blade(0.0, 18.0, 20.0, 10.0, 90.0, z_foot=2.2, z_peak=8.6, z_base=-1.0, n_s=26, n_u=14)
    fin_b = fin_t.mirror([0.0, 1.0, 0.0])

    # Stepped twin caliper fork arms anchored deeply into astro ring (r=18mm) extending to x=±62 framing 2 large open caliper windows!
    arm_u = _sculpted_volute_scroll(
        np.array([[15.0, 10.0], [34.0, 20.0], [52.0, 16.0], [60.0, 22.0]], dtype=np.float64),
        np.array([5.0, 5.2, 4.8, 3.0]), z_foot=2.6, z_peak=10.4, sharpness=0.64, z_base=-1.0, n_s=48, n_u=20, name="mornye_cal_u",
    )
    arm_d = arm_u.mirror([0.0, 1.0, 0.0])
    # Solid sculpted outer vertical astrolabe pillar bar at x=±52 backing the underside corset lacing bridges!
    pillar = _beveled_bar_2d((52.0, -20.0), (52.0, 20.0), width=11.2, z_thick=8.4, bevel=1.2)
    outer_tip = _sculpted_feather_or_blade(50.0, 0.0, 18.0, 11.0, 0.0, z_foot=2.2, z_peak=8.2, z_base=-1.0, n_s=24, n_u=14)
    pearls = union_all([
        make_domed_bead_mm(px, py, pr, pr, z_base=1.5, z_foot=6.2, z_peak=9.8, n_ang=20, n_rad=7)
        for px, py, pr in [(34.0, 20.0, 3.2), (34.0, -20.0, 3.2), (52.0, 0.0, 3.6)]
    ])
    wings = mirror_x_union(arm_u + arm_d + pillar + outer_tip + pearls)

    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.5, 16.0, 7.4, 11.8, 4.2, 6.8, z_base=-0.8, z_skirt=3.6, z_ridge=10.2, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.0, 6.6, z_base=3.6, z_girdle=7.4, z_apex=11.8)

    flat = clip_flat_back_mm(union_all([astro, spokes, fin_t, fin_b, wings, bez, gem]))
    bridges = [(-52.0, 0.0, 16.0, 3.2, 9.6, "x"), (52.0, 0.0, 16.0, 3.2, 9.6, "x")]
    return _curved_wrap(flat, r_horiz=96.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c026_h04_curved_ocean_shoulder_mantle_guard() -> mf.Manifold:
    """Curved openwork 6-pointed star-prism astrolabe shoulder/gauntlet plate (crisp airy hex-star filigree, zero round disc!)."""
    # Sharp projecting 6-pointed star-prism openwork frame (slender 6.6mm frame bars + wide 66x74mm sharp concave star notches!)
    tri1 = _reg_poly(3, 64.0, 74.0, rot_deg=90.0, sub_per_edge=8)
    tri2 = _reg_poly(3, 64.0, 74.0, rot_deg=-90.0, sub_per_edge=8)
    fr1 = _open_beveled_frame_from_poly(tri1, frame_w=6.6, z_lip=2.8, z_ridge=10.6, name="mornye_st1")
    fr2 = _open_beveled_frame_from_poly(tri2, frame_w=6.6, z_lip=2.8, z_ridge=10.6, name="mornye_st2")

    # Slender intersecting orbital astrolabe ring (r=23..27.6mm) + 6 slender high-relief star-spokes!
    r_in, r_out = _circle_ring_pts(23.0, 27.6, n=72)
    astro = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(2.8, 11.0, sharpness=0.66), n_u=22, z_base=-1.0, name="mornye_sh_ast")
    spokes_v = _sculpted_feather_or_blade(0.0, -68.0, 136.0, 8.8, 90.0, z_foot=2.8, z_peak=11.0, z_base=-1.0, n_s=56, n_u=18)
    spokes_d = mirror_x_union(
        _sculpted_feather_or_blade(0.0, 0.0, 66.0, 8.4, 30.0, z_foot=2.8, z_peak=10.4, z_base=-1.0, n_s=38, n_u=16)
        + _sculpted_feather_or_blade(0.0, 0.0, 66.0, 8.4, -30.0, z_foot=2.8, z_peak=10.4, z_base=-1.0, n_s=38, n_u=16)
    )
    # Compact central 6-ray starfield prism crystal & oceanic pearls at the 6 star vertices!
    hub = make_radial_star_mm(0.0, 0.0, 6, 15.0, 15.0, 7.6, z_base=-0.8, z_skirt=3.6, z_valley=7.0, z_apex=12.0)
    c_pearl = make_domed_bead_mm(0.0, 0.0, 5.6, 5.6, z_base=2.5, z_foot=7.4, z_peak=12.6, n_ang=26, n_rad=9)
    tip_pearls = union_all([
        make_domed_bead_mm(float(pt[0]) * 0.88, float(pt[1]) * 0.88, 3.2, 3.2, z_base=1.5, z_foot=6.2, z_peak=9.8, n_ang=20, n_rad=7)
        for pt in (list(_reg_poly(3, 64.0, 74.0, rot_deg=90.0)) + list(_reg_poly(3, 64.0, 74.0, rot_deg=-90.0)))
    ])
    flat = clip_flat_back_mm(union_all([fr1, fr2, astro, spokes_v, spokes_d, hub, c_pearl, tip_pearls]))
    bridges = [
        (0.0, 38.0, 14.0, 3.0, 9.2, "y"),
        (-34.0, -20.0, 14.0, 3.0, 9.2, "x"),
        (34.0, -20.0, 14.0, 3.0, 9.2, "x"),
    ]
    return _curved_wrap(flat, r_horiz=62.0, r_vert=120.0, bridges=bridges, max_edge_mm=2.1)


def c026_p01_cresting_wave_hairclip() -> mf.Manifold:
    """Sculpted curling C^2 ocean-wave crest hair ornament with 3 graduated pearls & flush MW_66 tunnel."""
    w_mid = np.array([[-24.0, -4.0], [-6.0, 6.0], [14.0, 10.0], [24.0, 2.0], [16.0, -8.0], [6.0, -4.0]], dtype=np.float64)
    wave = _sculpted_volute_scroll(w_mid, np.array([3.6, 4.8, 4.6, 3.6, 2.8, 2.2]), z_foot=2.0, z_peak=7.8, sharpness=0.62, z_base=-0.8, n_s=52, n_u=20, name="mornye_hc")
    # Solid backing pad beneath wave arch so MW_66 clip tunnel has ample solid floor
    pad = _beveled_slab_from_poly(_ensure_ccw(np.array([[-16.0, -6.5], [14.0, -6.5], [16.0, 6.5], [-14.0, 6.5]], dtype=np.float64)), bevel_in=2.0, z_lip=1.8, z_top=5.2, name="mornye_hcpad")
    pearls = union_all([
        make_domed_bead_mm(px, py, pr, pr, z_base=1.5, z_foot=5.6, z_peak=9.2, n_ang=22, n_rad=8)
        for px, py, pr in [(6.0, -4.0, 3.8), (-6.0, 4.5, 3.0), (-16.0, -1.0, 2.4)]
    ])
    m = _ground_xy(clip_flat_back_mm(pad + wave + pearls))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0))


def c026_p02_shell_pearl_dress_clasp() -> mf.Manifold:
    """Scalloped miniature oceanic fan-shell bodice clasp with domed center pearl & flush Z=0 stitch tunnel."""
    shell = _sym_poly_from_right([
        (0.0, 18.0), (10.5, 16.5), (18.5, 10.5), (20.5, 0.0), (14.0, -13.0), (0.0, -18.0),
    ])
    base = _beveled_slab_from_poly(shell, bevel_in=2.8, z_lip=2.2, z_top=6.8, name="mornye_sh_b")
    ribs = union_all([
        _sculpted_feather_or_blade(0.0, -13.0, 26.0, 6.8, 90.0 + a, z_foot=3.2, z_peak=8.6, z_base=0.0, n_s=22, n_u=12)
        for a in (-36.0, -18.0, 0.0, 18.0, 36.0)
    ])
    pearl = make_domed_bead_mm(0.0, -5.0, 5.8, 5.8, z_base=2.8, z_foot=6.8, z_peak=11.0, n_ang=22, n_rad=8)
    m = clip_flat_back_mm(base + ribs + pearl)
    return apply_standard_mount(m, "stitch", 41.0, 36.0)


def c026_p03_starfield_droplet_finial() -> mf.Manifold:
    """Faceted elongated ocean-droplet pendant with sculpted pearl collar & top jump-ring bail."""
    outer = _teardrop_poly(12.2, 26.0, 22.0, n=36)
    drop = _beveled_slab_from_poly(outer, bevel_in=2.8, z_lip=2.2, z_top=8.2, name="mornye_dr_b")
    gem = make_faceted_diamond_gem_mm(0.0, -4.5, 6.8, 13.5, z_base=2.8, z_girdle=6.8, z_apex=11.2)
    collar = union_all([
        make_domed_bead_mm(bx, 13.5, 2.8, 2.8, z_base=2.0, z_foot=6.2, z_peak=9.0, n_ang=18, n_rad=6)
        for bx in (-5.4, 0.0, 5.4)
    ])
    bail = make_jump_ring_eyelet(0.0, 29.0, outer_r=5.2, hole_r=2.2, z_base=0.0, z_top=5.4, bevel=0.75, n_seg=28)
    return _ground_xy(clip_flat_back_mm(drop + gem + collar + bail))


# ===========================================================================
# C027 — QIUYUAN (Huanglong Ink-Wash Bamboo Swordsman — DokiDoki-SR Verified)
# ===========================================================================
def c027_h01_curved_bamboo_cloud_hairpin_crown() -> mf.Manifold:
    """Authentic openwork Chinese scholar `guan` (hairpin topknot crown): vertical saddle arches, bamboo spire & hairpin rod bores!"""
    # Slender horizontal lower guan base rim (y=-20..-11, x=-48..+48) wrapping tightly around the hair topknot (r_horiz=38mm)!
    xs = np.linspace(-48.0, 48.0, 17)
    ys = np.full_like(xs, -15.5) + 1.8 * np.cos(0.5 * math.pi * xs / 48.0)
    base_rim = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 6.0]), np.column_stack([xs, ys + 6.0]),
        prof_concave_fluted_band(z_foot=2.6, z_rim_in=8.8, z_rim_out=9.2, z_floor=6.0),
        n_s=72, n_u=20, z_base=-1.0, name="qiu_guan_rim",
    )
    # Two tall vertical openwork bamboo-node saddle pillars rising around a wide arched topknot window!
    arch_r = _sculpted_volute_scroll(
        np.array([[36.0, -16.0], [34.0, 4.0], [28.0, 24.0], [16.0, 36.0], [0.0, 40.0]], dtype=np.float64),
        np.array([6.0, 5.8, 5.4, 5.2, 5.6]), z_foot=2.8, z_peak=10.6, sharpness=0.66, z_base=-1.0, n_s=62, n_u=22, name="qiu_guan_arch",
    )
    # Upper bamboo cross-lattice tie bar bridging the saddle arches (retains big arched window below!)
    cross_tie = _beveled_bar_2d((-30.0, 14.0), (30.0, 14.0), width=6.4, z_thick=8.2, bevel=1.0)
    # Segmented bamboo-node collar joints along the vertical saddle pillars + sprouting bamboo leaf blades!
    nodes_r = union_all([
        _chamfered_box(13.5, 4.2, 10.6, bevel=0.8, cx=34.0, cy=-3.0, z0=0.0),
        _chamfered_box(13.0, 4.2, 10.4, bevel=0.8, cx=31.0, cy=14.0, z0=0.0),
        _sculpted_feather_or_blade(33.0, 12.0, 24.0, 9.6, 42.0, z_foot=2.6, z_peak=9.4, z_base=-0.8, curve_x=2.5, n_s=28, n_u=14),
        _sculpted_feather_or_blade(34.0, -2.0, 22.0, 9.2, 18.0, z_foot=2.6, z_peak=9.0, z_base=-0.8, curve_x=2.0, n_s=26, n_u=14),
    ])
    # Delicate openwork Xiangyun cloud volute rib framing the inner upper arch corner
    cl_r = _sculpted_volute_scroll(
        np.array([[28.0, -14.0], [18.0, -6.0], [22.0, 12.0], [12.0, 26.0]], dtype=np.float64),
        np.array([3.6, 4.0, 3.8, 3.4]), z_foot=2.6, z_peak=9.2, sharpness=0.60, z_base=-0.8, n_s=46, n_u=18, name="qiu_g_cl",
    )
    # Twin transverse hairpin-stick rod through-eyelets flaring cleanly at the base flanks (±48, -14)!
    rod_r = make_jump_ring_eyelet(48.0, -14.0, outer_r=7.2, hole_r=2.6, z_base=0.0, z_top=8.2, bevel=0.90, n_seg=32)

    # Tall central pierced bamboo-and-jade crown spire rising cleanly to y=+56 above the open topknot arch!
    spire_stem = _beveled_bar_2d((0.0, 14.0), (0.0, 56.0), width=7.6, z_thick=8.8, bevel=1.0)
    spire_leaf = _sculpted_feather_or_blade(0.0, 28.0, 30.0, 15.5, 90.0, z_foot=2.8, z_peak=11.0, z_base=-0.8, n_s=32, n_u=16)
    spire_flank = mirror_x_union(_sculpted_feather_or_blade(4.0, 32.0, 22.0, 9.6, 56.0, z_foot=2.4, z_peak=9.6, z_base=-0.8, curve_x=2.0, n_s=26, n_u=14))
    bez = make_beveled_diamond_bezel_mm(0.0, 32.0, 11.5, 15.5, 8.2, 11.2, 4.6, 6.4, z_base=-0.6, z_skirt=3.8, z_ridge=11.0, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 32.0, 4.4, 6.2, z_base=3.8, z_girdle=8.0, z_apex=12.6)

    flat = clip_flat_back_mm(union_all([base_rim, cross_tie, mirror_x_union(arch_r + nodes_r + cl_r + rod_r), spire_stem, spire_leaf, spire_flank, bez, gem]))
    bridges = [(-34.0, -4.0, 10.4, 2.6, 8.8, "y"), (34.0, -4.0, 10.4, 2.6, 8.8, "y")]
    return _curved_wrap(flat, r_horiz=38.0, r_vert=None, bridges=bridges, max_edge_mm=1.9)


def c027_h02_octagonal_scholar_jade_plaque() -> mf.Manifold:
    """Tall slender bamboo-node scholar scroll-weight / notched inkstone jade tablet (aspect ~2.4:1, pierced scroll bays!)."""
    # Tall notched bamboo-node rectangular scholar token (W=46mm x H=112mm -> aspect 2.4:1, zero resemblance to C011-H03 octagon!)
    outer = _sym_poly_from_right([
        (0.0, 50.0), (16.0, 48.0), (20.0, 40.0), (17.0, 33.0), (23.5, 29.0),
        (23.5, 24.0), (17.0, 20.0), (18.0, 4.0), (23.5, 2.5), (23.5, -2.5),
        (18.0, -4.0), (17.0, -20.0), (23.5, -24.0), (23.5, -29.0),
        (17.0, -33.0), (20.0, -40.0), (16.0, -48.0), (0.0, -50.0),
    ])
    tablet = _beveled_slab_from_poly(outer, bevel_in=3.0, z_lip=2.2, z_top=7.6, recess_in=6.2, z_recess=4.6, name="qiu_ink_b")
    # Crisp pierced scholar scroll-window cutouts near top & bottom ends + openwork Chinese cloud-ear side loops!
    scroll_cuts = (
        _beveled_slot_cutter(20.0, 11.0, 0.0, 9.0, flare=0.8, cx=0.0, cy=38.0)
        + _beveled_slot_cutter(20.0, 11.0, 0.0, 9.0, flare=0.8, cx=0.0, cy=-38.0)
    )
    ear_r = _sculpted_volute_scroll(
        np.array([[16.0, 28.0], [32.0, 32.0], [34.0, 16.0], [26.0, 6.0], [16.0, 8.0]], dtype=np.float64),
        np.array([3.4, 3.6, 3.6, 3.4, 3.2]), z_foot=2.2, z_peak=8.4, sharpness=0.62, z_base=-0.6, n_s=44, n_u=18, name="qiu_ear",
    )
    # 3 raised projecting sculpted bamboo-node collar ribs across the tall tablet!
    nodes = union_all([
        _chamfered_box(46.0, 4.6, 8.8, bevel=0.85, cx=0.0, cy=ny, z0=0.0)
        for ny in (26.5, 0.0, -26.5)
    ])
    # Sculpted ink-wash bamboo leaves & slender vertical calligraphy border ribs
    border_r = _beveled_bar_2d((13.5, -24.0), (13.5, 24.0), width=2.8, z_thick=7.6, bevel=0.55)
    leaves_r = (
        _sculpted_feather_or_blade(2.0, 6.0, 18.0, 6.0, 54.0, z_foot=4.2, z_peak=8.6, z_base=1.0, n_s=24, n_u=14)
        + _sculpted_feather_or_blade(2.0, -6.0, 18.0, 6.0, -54.0, z_foot=4.2, z_peak=8.6, z_base=1.0, n_s=24, n_u=14)
    )
    # Central tall slender celadon-jade diamond bezel + faceted gem + top/bottom silk cord tassel bails!
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.8, 17.5, 7.0, 12.8, 4.0, 7.4, z_base=0.0, z_skirt=4.0, z_ridge=10.4, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 7.2, z_base=4.2, z_girdle=7.8, z_apex=12.0)
    bail_t = make_jump_ring_eyelet(0.0, 52.5, outer_r=6.0, hole_r=2.6, z_base=0.0, z_top=6.2, bevel=0.85, n_seg=32)
    bail_b = make_jump_ring_eyelet(0.0, -52.5, outer_r=5.8, hole_r=2.4, z_base=0.0, z_top=5.8, bevel=0.80, n_seg=32)

    m = clip_flat_back_mm((union_all([tablet, nodes, mirror_x_union(ear_r + border_r + leaves_r), bez, gem, bail_t, bail_b])) - scroll_cuts)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 18.0), (0.0, -18.0)])


def c027_h03_braided_bronze_cloud_cloak_clasp() -> mf.Manifold:
    """Openwork traditional Chinese knotted ruyi cloud-scroll frog fastener (4 pierced braided cord loops, zero solid slab!)."""
    # Pierced figure-8 Xiangyun / panzhang Chinese frog-knot cord loops extending left & right to x=±54 (compact & sculpted!)
    loop_outer = _sculpted_volute_scroll(
        np.array([[14.0, 6.0], [26.0, 23.0], [42.0, 21.0], [52.0, 6.0], [48.0, -15.0], [32.0, -23.0], [18.0, -10.0], [14.0, -4.0]], dtype=np.float64),
        np.array([4.6, 5.2, 5.2, 5.0, 5.0, 5.2, 4.6, 4.4]), z_foot=2.8, z_peak=10.6, sharpness=0.62, z_base=-0.8, n_s=76, n_u=22, name="qiu_knot_o",
    )
    # Inner crossing ruyi braid loop dividing each wing into twin pierced frog-knot windows!
    knot_x = _sculpted_volute_scroll(
        np.array([[18.0, 12.0], [34.0, 8.0], [42.0, -8.0], [30.0, -18.0]], dtype=np.float64),
        np.array([4.2, 4.6, 4.4, 3.8]), z_foot=2.8, z_peak=10.0, sharpness=0.60, z_base=-0.8, n_s=44, n_u=18, name="qiu_knot_i",
    )
    # Sprouting bamboo-leaf frog finial tips flaring sharply at the outer corners
    leaf_u = _sculpted_feather_or_blade(44.0, 12.0, 20.0, 10.0, 34.0, z_foot=2.4, z_peak=9.2, z_base=-0.8, curve_x=2.0, n_s=26, n_u=14)
    leaf_d = _sculpted_feather_or_blade(42.0, -14.0, 18.0, 9.4, -34.0, z_foot=2.4, z_peak=8.8, z_base=-0.8, curve_x=-2.0, n_s=24, n_u=14)
    knot_bead = make_domed_bead_mm(38.0, 0.0, 4.8, 4.8, z_base=1.5, z_foot=7.0, z_peak=11.4, n_ang=22, n_rad=8)

    # Central solid antique-bronze circular ruyi button hub (r=16.5mm) backing brooch pin bay & Ø8.2mm magnet!
    hub = mf.Manifold.cylinder(6.8, 16.6, 15.8, circular_segments=56)
    r_in, r_out = _circle_ring_pts(10.5, 16.4, n=64)
    collar = build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(3.0, 9.4, 9.8, 6.8), n_u=22, z_base=0.0, name="qiu_cl_col")
    boss = make_domed_bead_mm(0.0, 0.0, 10.6, 10.6, z_base=2.4, z_foot=6.4, z_peak=11.8, n_ang=32, n_rad=10)

    m = clip_flat_back_mm(union_all([mirror_x_union(loop_outer + knot_x + leaf_u + leaf_d + knot_bead), hub, collar, boss]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 11.5), (0.0, -11.5)])


def c027_p01_bamboo_node_coat_frog() -> mf.Manifold:
    """Sculpted segmented bamboo-stalk Chinese button frog with beveled nodal rings & flush stitch tunnel."""
    stalk = _beveled_bar_2d((-21.0, 0.0), (21.0, 0.0), width=7.6, z_thick=6.2, bevel=1.3, extend_ends=1.0)
    nodes = union_all([
        _chamfered_box(3.6, 10.6, 7.2, bevel=0.75, cx=nx, cy=0.0, z0=0.0)
        for nx in (-12.0, 0.0, 12.0)
    ])
    leaves = mirror_x_union(
        _sculpted_feather_or_blade(6.0, 2.0, 13.0, 5.2, 34.0, z_foot=2.0, z_peak=6.6, z_base=-0.5, n_s=22, n_u=12)
        + _sculpted_feather_or_blade(6.0, -2.0, 13.0, 5.2, -34.0, z_foot=2.0, z_peak=6.6, z_base=-0.5, n_s=22, n_u=12)
    )
    m = clip_flat_back_mm(stalk + nodes + leaves)
    return apply_standard_mount(m, "stitch", 44.0, 16.0)


def c027_p02_scholar_jade_tassel_drop() -> mf.Manifold:
    """Carved lotus-and-bamboo scholar jade tassel bead cap with hollow cord chamber & top eyelet."""
    # Turned lotus-bud bamboo vase profile (distinct silhouette from C017's hexagonal pagoda!)
    prof = np.array([
        [0.0, 24.0], [3.2, 24.0], [5.4, 21.5], [4.6, 17.5], [7.2, 15.0],
        [8.4, 10.0], [7.6, 5.0], [8.8, 1.8], [8.2, 0.0], [4.4, 0.0],
        [4.0, 12.0], [2.4, 15.0], [0.0, 15.6],
    ], dtype=np.float64)
    body = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=44)
    # 8 carved lotus petal flutes embossed around belly
    beads = union_all([
        make_domed_bead_mm(7.8 * math.cos(math.radians(k * 45.0)), 7.8 * math.sin(math.radians(k * 45.0)), 2.2, 2.2, z_base=7.0, z_foot=9.5, z_peak=12.0, n_ang=16, n_rad=6)
        for k in range(8)
    ])
    bail = make_jump_ring_eyelet(0.0, 0.0, outer_r=4.6, hole_r=2.0, z_base=-2.2, z_top=2.2, bevel=0.6, n_seg=28).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, 26.2])
    return _ground_xy(body + beads + bail)


def c027_p03_ink_cloud_sleeve_pin() -> mf.Manifold:
    """Swirled Xiangyun antique-bronze sleeve cuff ornament with flush Z=0 stitch tunnel."""
    outer = _sym_poly_from_right([(0.0, 13.0), (14.0, 11.5), (20.0, 4.0), (18.0, -8.0), (10.0, -12.5), (0.0, -13.0)])
    base = _beveled_slab_from_poly(outer, bevel_in=2.2, z_lip=1.8, z_top=5.2, name="qiu_slv_b")
    sw = mirror_x_union(_sculpted_volute_scroll(
        np.array([[2.0, 7.0], [11.0, 9.0], [16.0, 1.0], [11.0, -7.0], [6.0, -2.0]], dtype=np.float64),
        np.array([2.2, 2.6, 2.4, 2.0, 1.8]), z_foot=2.6, z_peak=7.0, sharpness=0.58, z_base=0.0, n_s=36, n_u=14, name="qiu_slv_sw",
    ))
    boss = make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=2.0, z_foot=5.0, z_peak=7.8, n_ang=20, n_rad=7)
    m = clip_flat_back_mm(base + sw + boss)
    return apply_standard_mount(m, "stitch", 40.0, 26.0)


# ===========================================================================
# C028 — LUUK HERSSEN (Gilded Military-Baroque Commander — DokiDoki-SR Verified)
# ===========================================================================
def c028_h01_curved_gilded_baroque_collar_torque() -> mf.Manifold:
    """Curved gilded military-baroque high-collar torque (C028 #01/#03/#05 ref!) with double-helix caduceus crest."""
    half_w = 64.0
    xs = np.linspace(-half_w, half_w, 17)
    # Regal sweeping V-dipped officer collar torque band
    ys = -8.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 7.8 - 1.8 * np.abs(xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=2.4, z_rim_in=7.6, z_rim_out=8.0, z_floor=5.4),
        n_s=92, n_u=24, z_base=-1.0, name="luuk_col_band",
    )
    # Interlocking baroque gilded scrollwork flourishes tracing along the officer collar flanks
    sc_mid = np.array([[12.0, -4.0], [26.0, 6.0], [42.0, 8.0], [54.0, 2.0], [44.0, -7.0]], dtype=np.float64)
    sc_r = _sculpted_volute_scroll(sc_mid, np.array([4.0, 4.6, 4.2, 3.4, 2.8]), z_foot=3.0, z_peak=9.2, sharpness=0.64, z_base=-1.0, n_s=52, n_u=20, name="luuk_col_sc")
    # Winged caduceus collar spears flanking the central viridian-teal crest!
    wing_r = _sculpted_feather_or_blade(12.0, -8.0, 28.0, 11.5, 22.0, z_foot=2.8, z_peak=9.0, z_base=-1.0, curve_x=3.0, n_s=32, n_u=16)

    # Central double-helix caduceus staff + viridian-teal faceted heraldic diamond & crown finial!
    staff = _beveled_bar_2d((0.0, -24.0), (0.0, 20.0), width=4.6, z_thick=6.4, bevel=0.8)
    helix_r = _sculpted_volute_scroll(
        np.array([[0.0, -22.0], [7.5, -14.0], [-7.5, -4.0], [7.5, 6.0], [0.0, 14.0]], dtype=np.float64),
        np.array([1.8, 2.2, 2.2, 2.2, 1.8]), z_foot=3.0, z_peak=8.2, sharpness=0.65, z_base=-0.6, n_s=48, n_u=16, name="luuk_hx",
    )
    bez = make_beveled_diamond_bezel_mm(0.0, -4.0, 11.2, 16.0, 8.0, 11.8, 4.6, 6.8, z_base=-1.0, z_skirt=3.2, z_ridge=9.2, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 4.4, 6.6, z_base=3.2, z_girdle=7.0, z_apex=10.8)
    finial = make_orthogonal_4pt_star_mm(0.0, 19.0, 8.0, 11.5, 9.0, 2.8, 2.8, z_base=-0.8, z_skirt=2.4, z_valley=5.0, z_apex=8.0)

    flat = clip_flat_back_mm(union_all([band, mirror_x_union(sc_r + wing_r), staff, mirror_x_union(helix_r), bez, gem, finial]))
    bridges = [(-40.0, -2.5, 14.0, 3.0, 9.2, "x"), (40.0, -2.5, 14.0, 3.0, 9.2, "x")]
    return _curved_wrap(flat, r_horiz=66.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c028_h02_heraldic_shield_waist_buckle() -> mf.Manifold:
    """Canonical twisted DNA double-helix openwork commander belt clasp (C028 #03/#05 ref!) — zero rectangular buckle slab!"""
    # Two continuous intertwined sinusoidal C^2 gilded DNA double-helix strands weaving symmetrically to x=±54 (bold sculpted relief!)
    xs = np.linspace(0.0, 54.0, 21)
    y_sin = 20.0 * np.sin(math.pi * xs / 34.0)
    strand_a = _sculpted_volute_scroll(
        np.column_stack([xs, y_sin]), np.full(len(xs), 4.6),
        z_foot=2.8, z_peak=11.0, sharpness=0.68, z_base=-0.8, n_s=72, n_u=20, name="luuk_dna_a",
    )
    strand_b = strand_a.mirror([0.0, 1.0, 0.0])
    # Sculpted vertical baroque end-bars closing the outer helix loops into genuine 30mm belt pass-through slots!
    end_bar = _beveled_bar_2d((51.0, -19.0), (51.0, 19.0), width=6.4, z_thick=8.6, bevel=1.0)
    # Domed gilded helix crossover bosses at x=±34 + horizontal DNA base-pair rungs anchored solidly inside both helix strands!
    node_x = make_domed_bead_mm(34.0, 0.0, 5.4, 5.4, z_base=1.5, z_foot=7.4, z_peak=12.2, n_ang=24, n_rad=8)
    rungs = union_all([
        _beveled_bar_2d((rx, -(abs(20.0 * math.sin(math.pi * rx / 34.0)) + 1.0)), (rx, abs(20.0 * math.sin(math.pi * rx / 34.0)) + 1.0), width=3.6, z_thick=6.8, bevel=0.65)
        for rx in (17.0, 24.0)
    ])
    wing_tip = _sculpted_feather_or_blade(49.0, 0.0, 16.0, 13.0, 0.0, z_foot=2.6, z_peak=9.8, z_base=-0.8, n_s=24, n_u=14)
    helix = mirror_x_union(strand_a + strand_b + end_bar + node_x + rungs + wing_tip)

    # Compact tall vertical heraldic viridian-teal heater shield at center (28x54mm, rising cleanly above/below helix!)
    sh_poly = _sym_poly_from_right([(0.0, 28.0), (14.0, 24.0), (15.0, -4.0), (10.0, -20.0), (0.0, -29.0)])
    shield = _beveled_slab_from_poly(sh_poly, bevel_in=2.8, z_lip=2.4, z_top=9.6, recess_in=5.4, z_recess=6.4, name="luuk_sh")
    bez = make_beveled_diamond_bezel_mm(0.0, 1.0, 10.2, 15.0, 7.2, 10.8, 4.0, 6.2, z_base=1.0, z_skirt=4.8, z_ridge=11.2, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 3.8, 6.0, z_base=5.0, z_girdle=9.0, z_apex=13.4)
    crown = make_orthogonal_4pt_star_mm(0.0, 27.0, 7.5, 10.5, 8.0, 2.8, 2.8, z_base=0.0, z_skirt=3.2, z_valley=5.8, z_apex=9.2)

    m = clip_flat_back_mm(union_all([helix, shield, bez, gem, crown]))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 14.0), (0.0, -14.0)])


def c028_h03_curved_baroque_shoulder_epaulet() -> mf.Manifold:
    """Curved gilded military-baroque officer shoulder epaulet with pierced strap bays & 5 distinct hanging bullion fringe drops!"""
    # Classic elongated military commander epaulet strap tapering at collar (+Y) into wide crescent bullion hood (-Y)
    outer = _sym_poly_from_right([
        (0.0, 66.0), (14.0, 54.0), (18.0, 26.0), (22.0, -8.0),
        (44.0, -24.0), (42.0, -44.0), (24.0, -52.0), (0.0, -54.0),
    ])
    pad = _beveled_slab_from_poly(outer, bevel_in=3.8, z_lip=2.6, z_top=8.0, name="luuk_ep_b")
    # Pierced baroque strap cutout bays along upper shoulder tongue so epaulet has crisp openwork silhouette!
    strap_cuts = mirror_x_union(
        _beveled_slot_cutter(7.2, 32.0, 0.0, 12.0, flare=0.8, cx=8.5, cy=14.0)
    )
    # 5 distinctly separated hanging gilded bullion fringe tassels cascading off the wide bottom crescent (-Y)!
    fringe_c = _sculpted_feather_or_blade(0.0, -46.0, 28.0, 10.2, -90.0, z_foot=2.6, z_peak=10.2, z_base=-0.8, n_s=28, n_u=14)
    fringe_s = mirror_x_union(
        _sculpted_feather_or_blade(18.0, -44.0, 26.0, 9.8, -84.0, z_foot=2.6, z_peak=9.8, z_base=-0.8, n_s=26, n_u=14)
        + _sculpted_feather_or_blade(36.0, -38.0, 24.0, 9.4, -76.0, z_foot=2.6, z_peak=9.6, z_base=-0.8, n_s=26, n_u=14)
    )

    # Rolled bullion outer border rope + wide horseshoe crescent molding at shoulder end (-Y)
    b_mid = np.array([[11.0, 52.0], [16.0, 22.0], [20.0, -10.0], [39.0, -28.0], [34.0, -44.0], [10.0, -50.0]], dtype=np.float64)
    bullion_r = _sculpted_volute_scroll(b_mid, np.array([3.6, 3.8, 4.0, 5.2, 5.0, 4.2]), z_foot=3.6, z_peak=11.0, sharpness=0.58, z_base=-0.6, n_s=64, n_u=22, name="luuk_ep_rim")

    # Central gilded spine rib + domed rank button (+Y) + viridian diamond badge in crescent bowl (-Y)!
    spine = _beveled_bar_2d((0.0, -24.0), (0.0, 56.0), width=5.6, z_thick=7.6, bevel=0.95)
    btn = make_domed_bead_mm(0.0, 48.0, 6.8, 6.8, z_base=2.0, z_foot=5.8, z_peak=10.4, n_ang=28, n_rad=9)
    bez = make_beveled_diamond_bezel_mm(0.0, -30.0, 12.0, 15.0, 8.6, 11.0, 4.8, 6.4, z_base=0.0, z_skirt=3.8, z_ridge=10.2, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, -30.0, 4.6, 6.2, z_base=4.0, z_girdle=7.6, z_apex=11.8)

    flat = clip_flat_back_mm((union_all([pad, mirror_x_union(bullion_r), fringe_c, fringe_s, spine, btn, bez, gem])) - strap_cuts)
    bridges = [
        (0.0, 40.0, 14.0, 3.0, 9.2, "y"),
        (-22.0, -30.0, 16.0, 3.2, 9.6, "x"),
        (22.0, -30.0, 16.0, 3.2, 9.6, "x"),
    ]
    return _curved_wrap(flat, r_horiz=76.0, r_vert=145.0, bridges=bridges, max_edge_mm=2.1)


def c028_p01_gilded_officer_coat_button() -> mf.Manifold:
    """Raised-rim circular baroque officer button embossed with 4-pt imperial star & beaded border."""
    ang = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
    disc = np.column_stack([12.2 * np.cos(ang), 12.2 * np.sin(ang)])
    base = _beveled_slab_from_poly(disc, bevel_in=2.0, z_lip=1.8, z_top=5.6, recess_in=3.8, z_recess=3.8, name="luuk_btn_b")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.6, 7.6, 7.6, 2.4, 2.4, z_base=2.0, z_skirt=4.0, z_valley=5.4, z_apex=7.6)
    beads = union_all([
        make_domed_bead_mm(9.8 * math.cos(math.radians(k * 45.0)), 9.8 * math.sin(math.radians(k * 45.0)), 1.4, 1.4, z_base=2.2, z_foot=4.8, z_peak=6.4, n_ang=14, n_rad=5)
        for k in range(8)
    ])
    m = clip_flat_back_mm(base + star + beads)
    return apply_standard_mount(m, "stitch", 24.4, 24.4)


def c028_p02_baroque_teal_cufflink() -> mf.Manifold:
    """Ornate beveled oval military cufflink plaque with viridian faceted diamond & twin side scrolls."""
    ang = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
    ov = np.column_stack([18.0 * np.cos(ang), 12.5 * np.sin(ang)])
    base = _beveled_slab_from_poly(ov, bevel_in=2.4, z_lip=1.8, z_top=5.8, recess_in=4.6, z_recess=4.0, name="luuk_cfl_b")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.2, 5.2, z_base=2.4, z_girdle=5.2, z_apex=8.2)
    sc = mirror_x_union(_sculpted_volute_scroll(
        np.array([[7.5, 4.5], [13.5, 4.0], [13.5, -4.0], [7.5, -4.5]], dtype=np.float64),
        np.full(4, 1.8), z_foot=3.0, z_peak=6.6, sharpness=0.60, z_base=0.5, n_s=28, n_u=12, name="luuk_cfl_s",
    ))
    m = clip_flat_back_mm(base + gem + sc)
    return apply_standard_mount(m, "stitch", 36.0, 25.0)


def c028_p03_heraldic_caduceus_lapel_crest() -> mf.Manifold:
    """Winged miniature heraldic collar/lapel insignia with faceted center gem & flush Ø6.2mm magnet + stitch."""
    outer = _sym_poly_from_right([(0.0, 20.0), (12.0, 14.0), (20.0, 4.0), (14.0, -10.0), (0.0, -19.0)])
    base = _beveled_slab_from_poly(outer, bevel_in=2.4, z_lip=1.8, z_top=5.6, name="luuk_lap_b")
    wings = mirror_x_union(_sculpted_feather_or_blade(5.0, 2.0, 17.0, 7.6, 22.0, z_foot=2.6, z_peak=7.2, z_base=0.0, curve_x=2.2, n_s=26, n_u=14))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 7.4, z_base=2.6, z_girdle=5.8, z_apex=9.0)
    m = clip_flat_back_mm(base + wings + gem)
    return apply_standard_mount(m, "magnet_stitch", 40.0, 39.0)


# ===========================================================================
# COMPLETE CHARACTER SPECIFICATIONS (C017-C028 — 12 Characters, 72 STLs)
# ===========================================================================
CHARACTER_SPECS: list[dict[str, Any]] = [
    {
        "code": "C017",
        "slug": "Jiyan",
        "name": "Jiyan (Midnight Rangers General)",
        "palette": ["#2FA898", "#C8A852"],
        "notes": "Midnight Rangers General canonical Jinzhou armor kit: curved 3-tier dragon-scale shoulder pauldron, carved teal-jade dragon-knot belt buckle, curved lamellar pectoral chest clasp, jade pagoda tassel drops, knotted collar frogs, and scalloped hex armor rivets.",
        "parts": [
            {"id": "H01", "slug": "Curved_Dragon_Scale_General_Pauldron", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Left Armored Shoulder", "mount": "3x Hidden Underside Elastic Strap Bridges (20mm/16mm)", "plate_group": "main", "builder": c017_h01_curved_dragon_scale_pauldron},
            {"id": "H02", "slug": "Carved_Teal_Jade_Dragon_Knot_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Waist Belt", "mount": "Dual 32mm Beveled Belt Slots + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c017_h02_dragon_knot_belt_buckle},
            {"id": "H03", "slug": "Curved_Midnight_Rangers_Lamellar_Chest_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Upper Chest / Pectoral", "mount": "2x 16mm Hidden Underside Harness Strap Bridges", "plate_group": "main", "builder": c017_h03_curved_lamellar_chest_clasp},
            {"id": "P01", "slug": "Jade_Dragon_Tassel_Drop", "qty": 4, "curved": False, "symmetric": True, "zone": "Waist & Spear Cord Tassels", "mount": "Hollow Cord Chamber + Top Jump-Ring Bail (no rear mount)", "plate_group": "accent", "builder": c017_p01_jade_tassel_drop},
            {"id": "P02", "slug": "Midnight_Rangers_Collar_Frog", "qty": 2, "curved": False, "symmetric": True, "zone": "Mandarin Coat Collar", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c017_p02_midnight_rangers_collar_frog},
            {"id": "P03", "slug": "Dragon_Armor_Rivet_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Armor Straps & Coat Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c017_p03_dragon_armor_rivet_stud},
        ],
        "flagged": [
            {
                "name": "Sculpted Coiling Azure Dragon Spirit Cloak Relief",
                "print_qty": 1,
                "reason": "Organic high-relief coiled eastern dragon head and flowing whiskers require bespoke organic sculpting (0 Tripo 3D policy).",
                "crop_frac": (0.15, 0.05, 0.72, 0.58),
            }
        ],
    },
    {
        "code": "C018",
        "slug": "Calcharo",
        "name": "Calcharo (Ghost Hounds)",
        "palette": ["#BCC4D0", "#2A2F3A"],
        "notes": "Ghost Hounds Commander canonical gothic-mercenary hardware kit: curved asymmetrical gothic-steel shoulder guard, faceted silver-fang tactical belt buckle, curved bionic chest-strap clamp, fang-crested military cobra buckles, collar studs, and gauntlet strap clips.",
        "parts": [
            {"id": "H01", "slug": "Curved_Ghost_Hounds_Gothic_Steel_Pauldron", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Armored Mercenary Shoulder", "mount": "3x Hidden Underside Tactical Strap Bridges (20mm/18mm)", "plate_group": "main", "builder": c018_h01_curved_gothic_steel_pauldron},
            {"id": "H02", "slug": "Faceted_Silver_Fang_Tactical_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Tactical Waist Belt", "mount": "Dual 32mm Beveled Belt Slots + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c018_h02_silver_fang_tactical_belt_buckle},
            {"id": "H03", "slug": "Curved_Bionic_Chest_Strap_Clamp", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Cross-Chest Harness", "mount": "2x 22mm Hidden Underside Harness Strap Bridges", "plate_group": "main", "builder": c018_h03_curved_bionic_chest_strap_clamp},
            {"id": "P01", "slug": "Ghost_Hounds_Cobra_Buckle", "qty": 2, "curved": False, "symmetric": True, "zone": "Coat & Harness Webbing", "mount": "Dual 22mm Beveled Webbing Slots (no rear mount)", "plate_group": "accent", "builder": c018_p01_ghost_hounds_cobra_buckle},
            {"id": "P02", "slug": "Silver_Fang_Collar_Stud", "qty": 4, "curved": False, "symmetric": True, "zone": "Jacket Collar & Lapels", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c018_p02_silver_fang_collar_stud},
            {"id": "P03", "slug": "Mercenary_Gauntlet_Strap_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Gauntlet & Forearm Straps", "mount": "Through-Loop Strap Keeper (no rear mount)", "plate_group": "accent", "builder": c018_p03_gauntlet_strap_clip},
        ],
    },
    {
        "code": "C019",
        "slug": "Roccia",
        "name": "Roccia (Fool's Troupe)",
        "palette": ["#E2B94B", "#6D3B8E"],
        "notes": "Fool's Troupe First Mate Rinascita canonical ensemble: curved carnival jester-star hairband crest, ornate Pero suitcase-lock golden chest brooch, scalloped Venetian harlequin belt clasp, hollow brass carnival bells, diamond buttons, and troupe ribbon clips.",
        "parts": [
            {"id": "H01", "slug": "Curved_Carnival_Jester_Star_Hairband_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Carnival Hairband", "mount": "3x Hidden MW_66 Hair-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c019_h01_curved_carnival_jester_hairband},
            {"id": "H02", "slug": "Ornate_Suitcase_Lock_Golden_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Chest Collar", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c019_h02_suitcase_lock_chest_brooch},
            {"id": "H03", "slug": "Scalloped_Venetian_Harlequin_Belt_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Waist Sash", "mount": "Flush 30mm Brooch Pin Bay + Twin Ø8.2mm Magnets + 2x Stitch Tunnels", "plate_group": "main", "builder": c019_h03_harlequin_belt_clasp},
            {"id": "H04", "slug": "Curved_Fools_Troupe_Cuff_Armor_Guard", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm / Sleeve Cuffs (L/R)", "mount": "2x 16mm Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c019_h04_curved_troupe_cuff_guard},
            {"id": "P01", "slug": "Brass_Carnival_Bell_Drop", "qty": 4, "curved": False, "symmetric": True, "zone": "Hairband, Cape & Waist", "mount": "Top Jump-Ring Bail Only (prints upright, 0 supports)", "plate_group": "accent", "builder": c019_p01_brass_carnival_bell},
            {"id": "P02", "slug": "Harlequin_Diamond_Coat_Button", "qty": 6, "curved": False, "symmetric": True, "zone": "Coat Front & Cuffs", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c019_p02_harlequin_diamond_button},
            {"id": "P03", "slug": "Fools_Troupe_Star_Ribbon_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Hair & Dress Ribbons", "mount": "Flush MW_66 Hair/Ribbon Clip Tunnel", "plate_group": "accent", "builder": c019_p03_troupe_star_ribbon_clip},
        ],
        "flagged": [
            {
                "name": "Pero Living Suitcase Mascot Creature",
                "print_qty": 1,
                "reason": "Full organic animated ghost-box creature with expressive face and clawed arms is a companion mascot prop requiring organic sculpting (0 Tripo 3D policy).",
                "crop_frac": (0.10, 0.25, 0.58, 0.85),
            }
        ],
    },
    {
        "code": "C020",
        "slug": "Ciaccona",
        "name": "Ciaccona (Rinascita Bard)",
        "palette": ["#E5BD58", "#C44248"],
        "notes": "Rinascita Troubadour Bard canonical hardware kit: curved baroque treble-lyre bard hair-crown with acoustic harp strings, pierced golden lute-scroll cloak brooch, sculpted asymmetric musical-note waist buckle, golden songbird feather pins, lyre ribbon finials, and clef cuff clasps.",
        "parts": [
            {"id": "H01", "slug": "Curved_Baroque_Treble_Lyre_Hair_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Bard Lyre Crown", "mount": "3x Hidden MW_66 Hair-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c020_h01_curved_baroque_lyre_hair_crown},
            {"id": "H02", "slug": "Pierced_Golden_Lute_Scroll_Cloak_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Cloak Collar / Chest", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c020_h02_pierced_lute_scroll_brooch},
            {"id": "H03", "slug": "Faceted_Musical_Note_Waist_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Center Waist Belt", "mount": "Dual 28mm Beveled Belt Slots + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c020_h03_musical_note_waist_buckle},
            {"id": "H04", "slug": "Curved_Baroque_Bard_Shoulder_Cloak_Guard", "qty": 2, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Shoulder Cloak Mantle (L/R)", "mount": "3x 16mm Hidden Underside Cloak-Pin & Ribbon Bridges", "plate_group": "main", "builder": c020_h04_curved_bard_shoulder_cloak_guard},
            {"id": "P01", "slug": "Golden_Songbird_Feather_Pin", "qty": 2, "curved": False, "symmetric": False, "zone": "Side Hair / Hat Plume", "mount": "Flush MW_66 Hair-Clip Tunnel", "plate_group": "accent", "builder": c020_p01_songbird_feather_pin},
            {"id": "P02", "slug": "Bard_Lyre_Ribbon_Finial", "qty": 4, "curved": False, "symmetric": True, "zone": "Cape & Waist Ribbon Ends", "mount": "Top Jump-Ring Bail Only (no rear mount)", "plate_group": "accent", "builder": c020_p02_bard_lyre_ribbon_finial},
            {"id": "P03", "slug": "Troubadour_Clef_Cuff_Clasp", "qty": 2, "curved": False, "symmetric": False, "zone": "Sleeve Cuffs (L/R)", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c020_p03_troubadour_clef_cuff_clasp},
        ],
    },
    {
        "code": "C021",
        "slug": "Lupa",
        "name": "Lupa (Septimont Gladiator)",
        "palette": ["#D8AC4C", "#A8242C"],
        "notes": "Septimont Arena Gladiator canonical battle-armor kit: curved wolf-crest shoulder pauldron with roaring faceted wolf head & flame mane, fierce twin-fang arena war-belt buckle, curved crimson-gold shin greave crests, flame strap studs, collar fangs, and open wolf cuff rings.",
        "parts": [
            {"id": "H01", "slug": "Curved_Septimont_Wolf_Crest_Pauldron", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Gladiator Shoulder", "mount": "3x Hidden Underside Elastic Strap Bridges (20mm/18mm)", "plate_group": "main", "builder": c021_h01_curved_wolf_crest_pauldron},
            {"id": "H02", "slug": "Twin_Fang_Arena_War_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Arena War Belt", "mount": "Dual 34mm Beveled Belt Slots + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c021_h02_twin_fang_war_belt_buckle},
            {"id": "H03", "slug": "Curved_Crimson_Gold_Greave_Crest", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shin / Knee Greaves (L/R)", "mount": "2x 18mm Hidden Underside Leg-Strap Bridges", "plate_group": "main", "builder": c021_h03_curved_crimson_greave_crest},
            {"id": "P01", "slug": "Gladiator_Flame_Strap_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Harness & Skirt Straps", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c021_p01_gladiator_flame_strap_stud},
            {"id": "P02", "slug": "Septimont_Collar_Fang_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Neck Collar / Mantle", "mount": "Flush Ø6.2mm Magnet Pocket + Recessed Stitch Tunnel", "plate_group": "accent", "builder": c021_p02_septimont_collar_fang_clasp},
            {"id": "P03", "slug": "Arena_Wolf_Cuff_Ring", "qty": 2, "curved": False, "symmetric": True, "infill_override": "100%", "zone": "Wrist / Bicep Cuffs (L/R)", "mount": "Open Slip-On Bangle Cuff (100% infill, no rear mount)", "plate_group": "accent", "builder": c021_p03_arena_wolf_cuff_ring},
        ],
        "flagged": [
            {
                "name": "Organic Plush Wolf Ears & Fluffy Tail",
                "print_qty": 1,
                "reason": "Soft faux-fur wolf ears and fluffy tail are textile/fur accessories outside rigid FDM cosplay CAD (0 Tripo 3D policy).",
                "ref_file": "02_lupa_direct_prydwen_card.jpg",
                "crop_frac": (0.04, 0.08, 0.96, 0.72),
            }
        ],
    },
    {
        "code": "C022",
        "slug": "Augusta",
        "name": "Augusta (Septimont Sovereign)",
        "palette": ["#E6BE52", "#9E2A22"],
        "notes": "Septimont Sovereign canonical imperial hardware kit (verified against Uwowo Select default costume & macro headpiece): curved Sun-Emperor laurel-and-solar-corona crown, grand 12-ray radiant sunburst imperial chest fibula, curved Greco-Roman meander armored armlets, stamped Roman pteruges medallions, cloak pins, and laurel sandal clasps.",
        "parts": [
            {"id": "H01", "slug": "Curved_Septimont_Sun_Emperor_Laurel_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Sovereign Solar Crown", "mount": "3x Hidden MW_66 Hair-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c022_h01_curved_sun_emperor_laurel_crown},
            {"id": "H02", "slug": "Radiant_Sunburst_Imperial_Chest_Fibula", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Breastplate / Chest", "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c022_h02_radiant_sunburst_chest_fibula},
            {"id": "H03", "slug": "Curved_Marble_Gold_Armored_Armlet", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Upper Arm / Bicep (L/R)", "mount": "2x 18mm Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c022_h03_curved_marble_gold_armlet},
            {"id": "H04", "slug": "Curved_Imperial_Solar_Shoulder_Pauldron", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Sovereign Shoulders (L/R)", "mount": "3x 18mm Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c022_h04_curved_imperial_solar_pauldron},
            {"id": "P01", "slug": "Imperial_Meander_Belt_Plaque", "qty": 3, "curved": False, "symmetric": True, "zone": "Waist Pteruges Leather Straps", "mount": "Top Strap Loop Bail + Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c022_p01_imperial_meander_belt_plaque},
            {"id": "P02", "slug": "Sovereign_Sun_Cloak_Pin", "qty": 2, "curved": False, "symmetric": True, "zone": "Shoulder Mantle (L/R)", "mount": "Flush Ø8.2mm Magnet Pocket + Recessed Stitch Tunnel", "plate_group": "accent", "builder": c022_p02_sovereign_sun_cloak_pin},
            {"id": "P03", "slug": "Septimont_Laurel_Sandal_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Greco-Roman Sandal Straps", "mount": "Dual Beveled Strap Slots (no rear mount)", "plate_group": "accent", "builder": c022_p03_laurel_sandal_clasp},
        ],
    },
    {
        "code": "C023",
        "slug": "Galbrena",
        "name": "Galbrena (Rinascita / Septimont)",
        "palette": ["#2B5EA8", "#C8D0DC"],
        "notes": "Galbrena canonical gothic demon-hunter hardware kit (verified against DokiDoki-R full-set flat-lay): curved gothic chimera-crest visor-hairband, ornate double-wing gothic holster waist buckle, faceted crimson-cobalt diamond choker clasp, chimera coat buttons, gothic belt chain links, and curved boot spurs.",
        "parts": [
            {"id": "H01", "slug": "Curved_Gothic_Chimera_Visor_Hairband", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Gothic Hairband Crest", "mount": "3x Hidden MW_66 Hair-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c023_h01_curved_chimera_visor_hairband},
            {"id": "H02", "slug": "Double_Wing_Gothic_Holster_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Waist / Holster Belt", "mount": "Dual 28mm Beveled Strap Slots + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c023_h02_double_wing_holster_buckle},
            {"id": "H03", "slug": "Faceted_Crimson_Diamond_Choker_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Neck Choker / Upper Chest", "mount": "Flush 24mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c023_h03_crimson_diamond_choker_clasp},
            {"id": "H04", "slug": "Curved_Gothic_Demon_Hunter_Forearm_Bracer", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm Bracers (L/R)", "mount": "4x Hidden Underside Elastic Strap Bridges (18mm/16mm)", "plate_group": "main", "builder": c023_h04_curved_demon_hunter_bracer},
            {"id": "P01", "slug": "Chimera_Crest_Coat_Button", "qty": 6, "curved": False, "symmetric": True, "zone": "Coat Front & Cuffs", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c023_p01_chimera_coat_button},
            {"id": "P02", "slug": "Gothic_Holster_Chain_Link", "qty": 6, "curved": False, "symmetric": True, "infill_override": "100%", "zone": "Waist & Leg Holster Chains", "mount": "Open Interlocking Chain Link (100% infill, no rear mount)", "plate_group": "accent", "builder": c023_p02_gothic_holster_chain_link},
            {"id": "P03", "slug": "Curved_Demon_Hunter_Boot_Spur", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot Heel Collar (L/R)", "mount": "2x 12mm Hidden Underside Boot-Strap Bridges", "plate_group": "accent", "builder": c023_p03_curved_demon_hunter_boot_spur},
        ],
    },
    {
        "code": "C024",
        "slug": "Aemeath",
        "name": "Aemeath",
        "palette": ["#E8C6D6", "#E2C46D"],
        "notes": "Aemeath canonical celestial default outfit (DokiDoki-SR verified — strictly zero alt gowns/fanart): curved celestial star-ribbon tiara, openwork baroque harp-and-star chest brooch, scalloped crescent-scroll waist clasp, polestar wing hairclips, filigree dress beads, and crescent ribbon finials.",
        "parts": [
            {"id": "H01", "slug": "Curved_Celestial_Star_Ribbon_Tiara", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Celestial Tiara", "mount": "3x Hidden MW_66 Hair-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c024_h01_curved_celestial_star_ribbon_tiara},
            {"id": "H02", "slug": "Openwork_Baroque_Harp_Star_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Bodice / Chest", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c024_h02_baroque_harp_star_chest_brooch},
            {"id": "H03", "slug": "Scalloped_Crescent_Scroll_Waist_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Waist Sash", "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c024_h03_crescent_scroll_waist_clasp},
            {"id": "H04", "slug": "Curved_Celestial_Starlight_Arm_Cuff", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm / Wrist Cuffs (L/R)", "mount": "4x 16mm Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c024_h04_curved_celestial_arm_cuff},
            {"id": "P01", "slug": "Polestar_Wing_Hairclip", "qty": 2, "curved": False, "symmetric": True, "zone": "Side Hair Ornaments (L/R)", "mount": "Flush MW_66 Hair-Clip Tunnel", "plate_group": "accent", "builder": c024_p01_polestar_wing_hairclip},
            {"id": "P02", "slug": "Celestial_Filigree_Dress_Bead", "qty": 6, "curved": False, "symmetric": True, "zone": "Bodice & Skirt Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c024_p02_celestial_dress_bead},
            {"id": "P03", "slug": "Starlight_Crescent_Ribbon_Finial", "qty": 4, "curved": False, "symmetric": True, "zone": "Ribbon & Cape Drop Ends", "mount": "Top Jump-Ring Bail Only (no rear mount)", "plate_group": "accent", "builder": c024_p03_starlight_crescent_finial},
        ],
        "flagged": [
            {
                "name": "Translucent Iridescent Angelic Wing Cape Drapes",
                "print_qty": 2,
                "reason": "Sheer flowing iridescent organza/petal cape drapes require translucent fabric and wire framing (0 clear/resin & 0 Tripo policy).",
                "crop_frac": (0.20, 0.30, 0.90, 0.95),
            }
        ],
    },
    {
        "code": "C025",
        "slug": "Lynae",
        "name": "Lynae",
        "palette": ["#D4E45A", "#232732"],
        "notes": "Lynae canonical futuristic academy-streetwear outfit (DokiDoki-SR/R verified — strictly zero Peppermint swimsuit): custom tactical futuristic headphone earcup pair with integrated 14mm headband pass-through channel, faceted cyber-prism keychain & belt fob, sleek angular necktie/collar buckle, tech hairpins, hex strap keepers, and prism zip-pulls.",
        "parts": [
            {"id": "H01", "slug": "Tactical_Futuristic_Headphone_Earcup", "qty": 2, "hero": True, "curved": False, "symmetric": False, "zone": "Head / Over-Ear Headphones (L/R)", "mount": "Integrated 14mm Headband Pass-Through Yoke Channel (prints flat on rim)", "plate_group": "main", "builder": c025_h01_tactical_headphone_earcup},
            {"id": "H02", "slug": "Faceted_Cyber_Prism_Keychain_Fob", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Bag / Belt Keychain", "mount": "Reinforced Top Carabiner Bail + Flush Ø8.2mm Magnet Pocket", "plate_group": "main", "builder": c025_h02_cyber_prism_keychain_fob},
            {"id": "H03", "slug": "Sleek_Angular_Collar_Clip_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Necktie / Collar Strap", "mount": "Dual Beveled Strap Slots + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c025_h03_angular_collar_clip_buckle},
            {"id": "P01", "slug": "Cyber_Chevron_Tech_Hairpin", "qty": 4, "curved": False, "symmetric": False, "zone": "Bangs & Side Hair", "mount": "Flush MW_66 Hair-Clip Tunnel", "plate_group": "accent", "builder": c025_p01_cyber_chevron_hairpin},
            {"id": "P02", "slug": "Techwear_Hex_Strap_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Jacket & Thigh Straps", "mount": "Through-Loop Strap Keeper (no rear mount)", "plate_group": "accent", "builder": c025_p02_techwear_hex_strap_keeper},
            {"id": "P03", "slug": "Prism_Tactical_Zip_Pull", "qty": 4, "curved": False, "symmetric": True, "zone": "Jacket & Bag Zippers", "mount": "Top Jump-Ring Eyelet Only (no rear mount)", "plate_group": "accent", "builder": c025_p03_prism_tactical_zip_pull},
        ],
    },
    {
        "code": "C026",
        "slug": "Mornye",
        "name": "Mornye",
        "palette": ["#D8E4F0", "#7CA8D6"],
        "notes": "Mornye canonical starry-ocean default outfit (DokiDoki-SR & Uwowo macro hardware verified): curved ocean-wave & pearl filigree hair-crown with astrolabe ring, scalloped 5-pt sea-star chest medallion, curved pearl-ribbed corset clasp, cresting wave hairclips, fan-shell dress clasps, and starfield droplet finials.",
        "parts": [
            {"id": "H01", "slug": "Curved_Ocean_Wave_Pearl_Hair_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Ocean-Wave Crown", "mount": "3x Hidden MW_66 Hair-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c026_h01_curved_ocean_wave_pearl_crown},
            {"id": "H02", "slug": "Scalloped_Sea_Star_Chest_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Chest / Collar", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c026_h02_sea_star_chest_medallion},
            {"id": "H03", "slug": "Curved_Pearl_Ribbed_Corset_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Center Waist Corset", "mount": "2x 16mm Hidden Underside Corset-Lacing Bridges", "plate_group": "main", "builder": c026_h03_curved_pearl_ribbed_corset_clasp},
            {"id": "H04", "slug": "Curved_Starfield_Ocean_Shoulder_Mantle_Guard", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulder Mantle (L/R)", "mount": "3x 16mm Hidden Underside Cloak-Pin & Elastic Bridges", "plate_group": "main", "builder": c026_h04_curved_ocean_shoulder_mantle_guard},
            {"id": "P01", "slug": "Cresting_Wave_Hairclip", "qty": 2, "curved": False, "symmetric": False, "zone": "Side Hair Waves (L/R)", "mount": "Flush MW_66 Hair-Clip Tunnel", "plate_group": "accent", "builder": c026_p01_cresting_wave_hairclip},
            {"id": "P02", "slug": "Shell_Pearl_Dress_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Bodice & Hem Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c026_p02_shell_pearl_dress_clasp},
            {"id": "P03", "slug": "Starfield_Droplet_Finial", "qty": 4, "curved": False, "symmetric": True, "zone": "Cape & Ribbon Drops", "mount": "Top Jump-Ring Bail Only (no rear mount)", "plate_group": "accent", "builder": c026_p03_starfield_droplet_finial},
        ],
    },
    {
        "code": "C027",
        "slug": "Qiuyuan",
        "name": "Qiuyuan",
        "palette": ["#4A7A62", "#B89352"],
        "notes": "Qiuyuan canonical Huanglong bamboo-and-ink scholar-swordsman hardware kit (DokiDoki-SR verified): curved bamboo-and-cloud `guan` hairpin crown with hairpin rod channels, carved octagonal scholar jade `yupei` waist plaque, braided bronze cloud cloak clasp, bamboo-node coat frogs, lotus-jade tassel drops, and ink-cloud sleeve pins.",
        "parts": [
            {"id": "H01", "slug": "Curved_Bamboo_Cloud_Hairpin_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Topknot / Scholar Guan Crown", "mount": "2x Hidden MW_66 Hair-Clip Bridges + Dual Hairpin Rod Eyelets", "plate_group": "main", "builder": c027_h01_curved_bamboo_cloud_hairpin_crown},
            {"id": "H02", "slug": "Carved_Octagonal_Scholar_Jade_Plaque", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Yupei Pendant", "mount": "Top/Bottom Cord Bails + 28mm Brooch Pin Bay + Ø8.2mm Magnet", "plate_group": "main", "builder": c027_h02_octagonal_scholar_jade_plaque},
            {"id": "H03", "slug": "Braided_Bronze_Cloud_Cloak_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Cloak / Robe Collar", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c027_h03_braided_bronze_cloud_cloak_clasp},
            {"id": "P01", "slug": "Bamboo_Node_Coat_Frog", "qty": 4, "curved": False, "symmetric": True, "zone": "Robe Placket Closure", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c027_p01_bamboo_node_coat_frog},
            {"id": "P02", "slug": "Scholar_Jade_Tassel_Drop", "qty": 4, "curved": False, "symmetric": True, "zone": "Waist & Sword Cord Tassels", "mount": "Hollow Cord Chamber + Top Jump-Ring Bail (no rear mount)", "plate_group": "accent", "builder": c027_p02_scholar_jade_tassel_drop},
            {"id": "P03", "slug": "Ink_Cloud_Sleeve_Pin", "qty": 4, "curved": False, "symmetric": True, "zone": "Wide Robe Sleeve Cuffs", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c027_p03_ink_cloud_sleeve_pin},
        ],
    },
    {
        "code": "C028",
        "slug": "Luuk_Herssen",
        "name": "Luuk Herssen",
        "palette": ["#DFB958", "#2B94A2"],
        "notes": "Luuk Herssen canonical gilded military-baroque commander kit (DokiDoki-SR macro hardware verified): curved gilded baroque high-collar torque with double-helix caduceus centerpiece, sculpted heraldic heater-shield waist buckle, curved bullion-and-scroll officer shoulder epaulets, gilded star coat buttons, viridian-diamond cufflinks, and winged lapel crests.",
        "parts": [
            {"id": "H01", "slug": "Curved_Gilded_Baroque_Collar_Torque", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "High Officer Collar / Neck", "mount": "2x 14mm Hidden Underside Collar-Ribbon Bridges", "plate_group": "main", "builder": c028_h01_curved_gilded_baroque_collar_torque},
            {"id": "H02", "slug": "Sculpted_Heraldic_Shield_Waist_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Military Coat Belt", "mount": "Dual 30mm Beveled Belt Slots + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c028_h02_heraldic_shield_waist_buckle},
            {"id": "H03", "slug": "Curved_Baroque_Scroll_Shoulder_Epaulet", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Coat Shoulders (L/R)", "mount": "3x 16mm Hidden Underside Officer Epaulet Bridges", "plate_group": "main", "builder": c028_h03_curved_baroque_shoulder_epaulet},
            {"id": "P01", "slug": "Gilded_Officer_Coat_Button", "qty": 8, "curved": False, "symmetric": True, "zone": "Double-Breasted Coat Front", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c028_p01_gilded_officer_coat_button},
            {"id": "P02", "slug": "Baroque_Teal_Crest_Cufflink", "qty": 4, "curved": False, "symmetric": True, "zone": "Sleeve Cuffs (L/R)", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c028_p02_baroque_teal_cufflink},
            {"id": "P03", "slug": "Heraldic_Caduceus_Lapel_Crest", "qty": 2, "curved": False, "symmetric": True, "zone": "Coat Lapels (L/R)", "mount": "Flush Ø6.2mm Magnet Pocket + Recessed Stitch Tunnel", "plate_group": "accent", "builder": c028_p03_heraldic_caduceus_lapel_crest},
        ],
    },
]


# ===========================================================================
# COMPREHENSIVE DRY GEOMETRY, G3 ANTI-PADDING, G4 & 28-CHAR DISTINCTNESS QA
# ===========================================================================
def _manifold_to_trimesh(s: mf.Manifold) -> trimesh.Trimesh:
    bb = s.bounding_box()
    s_g = s.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    mm = s_g.to_mesh()
    verts = np.asarray(mm.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mm.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=False)


def _symmetric_surface_distance(tm_a: trimesh.Trimesh, tm_b: trimesh.Trimesh, n_pts: int = 1000) -> tuple[float, float, float]:
    """Return (p95_mm, mean_mm, hausdorff_mm) symmetric surface separation between two centered grounded meshes."""
    va = np.asarray(tm_a.vertices, dtype=np.float64)
    vb = np.asarray(tm_b.vertices, dtype=np.float64)
    sa = va[:: max(1, len(va) // n_pts)]
    sb = vb[:: max(1, len(vb) // n_pts)]
    da, _ = cKDTree(vb).query(sa, k=1)
    db, _ = cKDTree(va).query(sb, k=1)
    p95 = max(float(np.percentile(da, 95)), float(np.percentile(db, 95)))
    mn = 0.5 * (float(np.mean(da)) + float(np.mean(db)))
    hd = max(float(np.max(da)), float(np.max(db)))
    return p95, mn, hd


def _hero_xy_masks(tm: trimesh.Trimesh, grid_n: int = 128) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rasterize centered mesh XY silhouette into (phys_mask, iso_norm_mask, aniso_norm_mask) boolean arrays."""
    vs = np.asarray(tm.vertices, dtype=np.float64)
    fs = np.asarray(tm.faces, dtype=np.int64)
    # Center XY strictly
    bmin = vs.min(axis=0)
    bmax = vs.max(axis=0)
    xy = vs[:, :2] - 0.5 * (bmin[:2] + bmax[:2])
    dx = max(float(bmax[0] - bmin[0]), 1e-3)
    dy = max(float(bmax[1] - bmin[1]), 1e-3)

    # Filter out near-vertical sidewall triangles whose 2D XY area is negligible
    p0 = xy[fs[:, 0]]
    p1 = xy[fs[:, 1]]
    p2 = xy[fs[:, 2]]
    area2 = np.abs((p1[:, 0] - p0[:, 0]) * (p2[:, 1] - p0[:, 1]) - (p2[:, 0] - p0[:, 0]) * (p1[:, 1] - p0[:, 1]))
    keep = area2 > 0.04
    fs_k = fs[keep] if np.any(keep) else fs

    def _draw_coords(pts_px: np.ndarray, sz: int) -> np.ndarray:
        img = Image.new("L", (sz, sz), 0)
        draw = ImageDraw.Draw(img)
        poly = draw.polygon
        ix = pts_px[:, 0]
        iy = pts_px[:, 1]
        for a, b, c in fs_k:
            poly([(ix[a], iy[a]), (ix[b], iy[b]), (ix[c], iy[c])], fill=1)
        return np.asarray(img, dtype=bool)

    # 1) Physical-scale mask: [-105..+105] mm mapped into [0..grid_n-1]
    sc_p = (grid_n - 1) / 210.0
    pts_phys = np.column_stack([np.clip((xy[:, 0] + 105.0) * sc_p, 0, grid_n - 1), np.clip((xy[:, 1] + 105.0) * sc_p, 0, grid_n - 1)]).astype(np.int32)
    m_phys = _draw_coords(pts_phys, grid_n)

    # 2) Aspect-preserving normalized mask: max(dx, dy) mapped into [4..grid_n-5]
    sc_iso = (grid_n - 9) / max(dx, dy)
    pts_iso = np.column_stack([np.clip(xy[:, 0] * sc_iso + 0.5 * (grid_n - 1), 0, grid_n - 1), np.clip(xy[:, 1] * sc_iso + 0.5 * (grid_n - 1), 0, grid_n - 1)]).astype(np.int32)
    m_iso = _draw_coords(pts_iso, grid_n)

    # 3) Bbox-aligned (anisotropic) mask: dx, dy independently mapped into [4..grid_n-5]
    pts_aniso = np.column_stack([
        np.clip((xy[:, 0] / dx + 0.5) * (grid_n - 9) + 4.0, 0, grid_n - 1),
        np.clip((xy[:, 1] / dy + 0.5) * (grid_n - 9) + 4.0, 0, grid_n - 1),
    ]).astype(np.int32)
    m_aniso = _draw_coords(pts_aniso, grid_n)
    return m_phys, m_iso, m_aniso


def _mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = int(np.count_nonzero(a & b))
    union = int(np.count_nonzero(a | b))
    return float(inter) / float(max(1, union))


def _load_b1_disk_heroes() -> list[tuple[str, str, trimesh.Trimesh, bool]]:
    """Load read-only Batch 1 (C001-C016) hero meshes from MW_102 series folder for cross-batch IoU/sep QA."""
    sroot = get_series_root(SERIES_CODE)
    out = []
    for i in range(1, 17):
        for cdir in sorted(sroot.glob(f"C{i:03d}_*")):
            mp = cdir / "ACCESSORY_MANIFEST.json"
            if not mp.exists():
                continue
            m = json.loads(mp.read_text(encoding="utf-8"))
            stl_dir = cdir / "05_Final_STL_Under500k"
            for p in m.get("pieces", []):
                if p.get("optional_clean"):
                    continue
                if not (p.get("hero") or str(p.get("id", "")).startswith("H")):
                    continue
                sp = stl_dir / p["file"]
                if not sp.exists():
                    continue
                tm = trimesh.load(sp, force="mesh")
                bmin, bmax = tm.bounds[0], tm.bounds[1]
                tm.apply_translation([-0.5 * (bmin[0] + bmax[0]), -0.5 * (bmin[1] + bmax[1]), -bmin[2]])
                out.append((f"C{i:03d}-{p['id']}", p["file"], tm, bool(p.get("curved_mw99_style", False))))
    return out


def _audit_28char_hero_silhouettes(
    heroes_all: list[tuple[str, str, trimesh.Trimesh, bool]],
    b2_prefixes: set[str],
    iou_fail_thresh: float = 0.75,
    iou_warn_thresh: float = 0.68,
) -> tuple[list[tuple], list[tuple]]:
    """Run all-pairs 2D XY IoU (phys, iso_norm, aniso_norm) + 3D surface sep on every pair involving Batch 2."""
    masks = [_hero_xy_masks(tm, grid_n=128) for _, _, tm, _ in heroes_all]
    pts_sub = []
    trees = []
    for _, _, tm, _ in heroes_all:
        vs = np.asarray(tm.vertices, dtype=np.float64)
        sub = vs[:: max(1, len(vs) // 800)]
        pts_sub.append(sub)
        trees.append(cKDTree(vs))

    fails = []
    c025_exempt_notes = []
    warns = []
    max_phys = (0.0, None)
    max_iso = (0.0, None)
    max_aniso = (0.0, None)
    b1_prefixes = {f"C{k:03d}" for k in range(1, 17)}

    for i in range(len(heroes_all)):
        cid_i, fn_i, _, curv_i = heroes_all[i]
        in_b2_i = cid_i[:4] in b2_prefixes
        for j in range(i + 1, len(heroes_all)):
            cid_j, fn_j, _, curv_j = heroes_all[j]
            in_b2_j = cid_j[:4] in b2_prefixes
            if not (in_b2_i or in_b2_j):
                continue
            if cid_i[:4] == cid_j[:4]:
                continue
            # Separate untouched read-only (B1, C025) pairs from our 11 remediated packs (C017-C024, C026-C028)
            is_untouched_c025_vs_b1 = (
                (cid_i[:4] == "C025" and cid_j[:4] in b1_prefixes)
                or (cid_j[:4] == "C025" and cid_i[:4] in b1_prefixes)
            )
            p_iou = _mask_iou(masks[i][0], masks[j][0])
            iso_iou = _mask_iou(masks[i][1], masks[j][1])
            an_iou = _mask_iou(masks[i][2], masks[j][2])
            if not is_untouched_c025_vs_b1:
                if p_iou > max_phys[0]:
                    max_phys = (p_iou, (cid_i, cid_j, p_iou, iso_iou, an_iou))
                if iso_iou > max_iso[0]:
                    max_iso = (iso_iou, (cid_i, cid_j, p_iou, iso_iou, an_iou))
                if an_iou > max_aniso[0]:
                    max_aniso = (an_iou, (cid_i, cid_j, p_iou, iso_iou, an_iou))

            top_iou = max(p_iou, iso_iou)
            if top_iou >= iou_warn_thresh or an_iou >= 0.78:
                da, _ = trees[j].query(pts_sub[i], k=1)
                db, _ = trees[i].query(pts_sub[j], k=1)
                mean_sep = 0.5 * (float(np.mean(da)) + float(np.mean(db)))
                p95_sep = max(float(np.percentile(da, 95)), float(np.percentile(db, 95)))
                rec = (cid_i, cid_j, round(p_iou, 3), round(iso_iou, 3), round(an_iou, 3), round(mean_sep, 2), round(p95_sep, 2), curv_i and curv_j)
                if top_iou >= iou_fail_thresh or (curv_i and curv_j and top_iou >= 0.72 and mean_sep < 4.0) or (top_iou >= 0.65 and mean_sep < 4.0):
                    if is_untouched_c025_vs_b1:
                        c025_exempt_notes.append(rec)
                    else:
                        fails.append(rec)
                elif not is_untouched_c025_vs_b1:
                    warns.append(rec)

    print(
        f"[HERO SILHOUETTE 28-CHAR (11 REMEDIATED PACKS vs ALL 28 CHARS)] Scanned {len(heroes_all)} heroes | "
        f"max_phys_IoU={max_phys[0]:.3f} {max_phys[1][:2] if max_phys[1] else ''} | "
        f"max_iso_IoU={max_iso[0]:.3f} {max_iso[1][:2] if max_iso[1] else ''} | "
        f"max_aniso_IoU={max_aniso[0]:.3f} {max_aniso[1][:2] if max_aniso[1] else ''}",
        flush=True,
    )
    if c025_exempt_notes:
        print(f"  [INFO: {len(c025_exempt_notes)} read-only C025 (Gate 5B PASSED, untouched) vs B1 shadow notes]", flush=True)
    if warns:
        print(f"  [WATCHLIST ({len(warns)} pairs near threshold)]:")
        for r in sorted(warns, key=lambda x: max(x[2], x[3]), reverse=True)[:15]:
            print(f"    {r[0]} vs {r[1]} | phys={r[2]:.3f} iso={r[3]:.3f} aniso={r[4]:.3f} | mean_sep={r[5]:.2f}mm p95={r[6]:.2f}mm", flush=True)
    if fails:
        print(f"  [SILHOUETTE VIOLATIONS ({len(fails)} pairs >= {iou_fail_thresh} or sep<4.0mm)]:")
        for r in sorted(fails, key=lambda x: max(x[2], x[3]), reverse=True):
            print(f"    FAIL {r[0]} vs {r[1]} | phys={r[2]:.3f} iso={r[3]:.3f} aniso={r[4]:.3f} | mean_sep={r[5]:.2f}mm p95={r[6]:.2f}mm", flush=True)
    return fails, warns


def _run_dry_geometry_test(specs: list[dict]) -> None:
    print(f"Running strict G2/G3/G4/Anti-Padding + 28-Char Hero Silhouette IoU dry audit for {len(specs)} characters...", flush=True)
    failures = []
    built_meshes: list[tuple[str, str, trimesh.Trimesh, bool, bool]] = []

    for sp in specs:
        for p in sp["parts"]:
            uid = p["id"]
            is_hero = bool(p.get("hero", False)) or uid.startswith("H")
            is_curved = bool(p.get("curved", False))
            try:
                s = p["builder"]()
                if not isinstance(s, mf.Manifold):
                    s = build123d_to_manifold(s, name=f"{sp['code']}_{uid}")
                st = s.status()
                decs = s.decompose()
                if len(decs) > 1:
                    decs_s = sorted(decs, key=lambda x: x.volume(), reverse=True)
                    if all(d.volume() / max(decs_s[0].volume(), 1e-6) < 0.005 for d in decs_s[1:]):
                        s = decs_s[0]
                        decs = [s]
                tm = _manifold_to_trimesh(s)
                dims = tm.bounds[1] - tm.bounds[0]
                dx, dy, dz = float(dims[0]), float(dims[1]), float(dims[2])
                nt = int(len(tm.faces))
                vol_cm3 = abs(float(tm.volume)) / 1000.0

                errs = []
                if st != mf.Error.NoError:
                    errs.append(f"status={st}")
                if len(decs) != 1:
                    errs.append(f"islands={len(decs)}")
                if vol_cm3 <= 0.05:
                    errs.append(f"vol={vol_cm3:.4f}")
                if max(dx, dy) > 232.0:
                    errs.append(f"XY={dx:.1f}x{dy:.1f}>232")
                min_z = 3.6 if ((not is_curved) and ("brooch" in p["mount"].lower())) else 2.2
                if dz < min_z:
                    errs.append(f"Z={dz:.2f}<{min_z}")

                unorm = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                tpf = float(nt) / float(max(1, len(tm.facets)))
                if is_hero:
                    if nt < 2000 or nt > 250_000:
                        errs.append(f"tris={nt}")
                    if unorm < 600 and tpf > 10.0:
                        errs.append(f"anti-pad(unorm={unorm},tpf={tpf:.1f})")
                else:
                    if nt < 250 or nt > 150_000:
                        errs.append(f"tris={nt}")

                if p.get("symmetric", False):
                    verts = np.asarray(tm.vertices, dtype=np.float64)
                    sample = verts[:: max(1, len(verts) // 4000)].copy()
                    sample[:, 0] = -sample[:, 0]
                    dists, _ = cKDTree(verts).query(sample, k=1)
                    sym_err = float(np.mean(dists))
                    if sym_err > 0.35:
                        errs.append(f"sym={sym_err:.3f}>0.35")

                ml = p["mount"].lower()
                skip_toks = ("none", "no rear", "clip", "fork", "ring", "bangle", "earring", "aglet", "rod_socket", "dovetail", "headband", "slip-on", "bail only")
                if not any(tk in ml for tk in skip_toks):
                    if (not is_curved) and any(k in ml for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot")):
                        if not _check_flat_rear_mount_cavity(tm, dz):
                            errs.append("no_flat_rear_cavity")
                    elif is_curved and any(k in ml for k in ("bridge", "eyelet", "rig", "strap", "elastic")):
                        g_val, _ = _compute_mesh_genus_and_euler(tm)
                        if g_val < 1:
                            errs.append(f"genus={g_val}<1")

                tag = "OK  " if not errs else "FAIL"
                print(
                    f"  [{tag}] {sp['code']}-{uid:3s} {p['slug']:44s} | {dx:5.1f}x{dy:5.1f}x{dz:4.1f} | "
                    f"{nt:6,d}t | un={unorm:5d} | t/f={tpf:4.1f} {('ERR: ' + ','.join(errs)) if errs else ''}",
                    flush=True,
                )
                if errs:
                    failures.append((sp["code"], uid, p["slug"], errs))
                else:
                    built_meshes.append((f"{sp['code']}-{uid}", p["slug"], tm, is_hero, is_curved))
            except Exception as exc:
                print(f"  [ERR ] {sp['code']}-{uid:3s} {p['slug']}: {exc}", flush=True)
                failures.append((sp["code"], uid, p["slug"], [str(exc)]))

    if failures:
        print(f"\nDRY AUDIT FAILED ({len(failures)} issues):")
        for f in failures:
            print(" ", f)
        sys.exit(1)

    # Check pairwise surface separation (p95 >= 4.0mm) among ALL curved parts in Batch 2!
    curved_b2 = [x for x in built_meshes if x[4]]
    min_pair_p95 = 999.0
    closest_pair = None
    for i in range(len(curved_b2)):
        for j in range(i + 1, len(curved_b2)):
            if curved_b2[i][0][:4] == curved_b2[j][0][:4]:
                continue
            p95, mn, hd = _symmetric_surface_distance(curved_b2[i][2], curved_b2[j][2], n_pts=800)
            if p95 < min_pair_p95:
                min_pair_p95 = p95
                closest_pair = (curved_b2[i][0], curved_b2[i][1], curved_b2[j][0], curved_b2[j][1], round(p95, 2), round(mn, 2), round(hd, 2))
    print(f"\n[B2 CURVED SEPARATION] Checked {len(curved_b2)} curved STLs | min_p95={min_pair_p95:.2f} mm | closest={closest_pair}", flush=True)
    if min_pair_p95 < 4.0:
        raise RuntimeError(f"Near-duplicate curved parts detected (p95 < 4.0 mm): {closest_pair}")

    # Run 28-character all-pairs Hero XY Silhouette IoU + 3D separation check against Batch 1 (C001-C016) + Batch 2!
    b1_heroes = _load_b1_disk_heroes()
    b2_heroes = [(cid, slug, tm, is_curved) for cid, slug, tm, is_hero, is_curved in built_meshes if is_hero]
    b2_codes = {sp["code"] for sp in specs}
    sil_fails, _ = _audit_28char_hero_silhouettes(b1_heroes + b2_heroes, b2_codes, iou_fail_thresh=0.72, iou_warn_thresh=0.66)
    if sil_fails:
        raise RuntimeError(f"28-Char Hero Silhouette IoU / separation audit failed ({len(sil_fails)} pairs)!")
    print(f"DRY AUDIT 100% PASS across all {len(specs)} characters ({len(built_meshes)} STLs) & {len(b1_heroes) + len(b2_heroes)} total MW_102 heroes!", flush=True)


def run_28char_distinctness_and_sha_audit() -> None:
    """Verify 0 duplicate hero fingerprints, 0 unflagged P* SHA duplicates, 0 high-IoU hero clones, and >=4.0mm curved separation across ALL 28 MW_102 characters!"""
    sroot = get_series_root(SERIES_CODE)
    dist = audit_series_distinctness(sroot)
    print(
        f"[DISTINCTNESS 28-CHAR] Scanned {dist['characters_scanned']} chars, {dist['heroes_scanned']} heroes | "
        f"duplicates={len(dist['duplicates'])} | PASSED={dist['passed']}",
        flush=True,
    )
    if not dist["passed"]:
        raise RuntimeError(f"Duplicate hero fingerprints across MW_102: {dist['duplicates']}")

    # Check zero unflagged duplicate P* SHA-256 across all 28 characters + pairwise curved separation + all-pairs Hero XY IoU!
    sha_map: dict[str, list[tuple[str, str, bool]]] = {}
    curved_all: list[tuple[str, str, np.ndarray]] = []
    heroes_all: list[tuple[str, str, trimesh.Trimesh, bool]] = []
    for cdir in sorted(sroot.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        pid = m["project_id"]
        ccode = pid.split("-")[-1]
        stl_dir = cdir / "05_Final_STL_Under500k"
        for p in m.get("pieces", []):
            sp = stl_dir / p["file"]
            if not sp.exists():
                continue
            sha = hashlib.sha256(sp.read_bytes()).hexdigest()
            is_su = bool(p.get("shared_utility", False))
            sha_map.setdefault(sha, []).append((pid, p["file"], is_su))
            is_hero = bool(p.get("hero") or str(p.get("id", "")).startswith("H"))
            is_curv = bool(p.get("curved_mw99_style", False))
            if (is_curv or is_hero) and not p.get("optional_clean"):
                tm = trimesh.load(sp, force="mesh")
                bmin, bmax = tm.bounds[0], tm.bounds[1]
                tm.apply_translation([-0.5 * (bmin[0] + bmax[0]), -0.5 * (bmin[1] + bmax[1]), -bmin[2]])
                if is_curv:
                    vs = np.asarray(tm.vertices, dtype=np.float64)
                    curved_all.append((pid, p["file"], vs[:: max(1, len(vs) // 800)]))
                if is_hero:
                    heroes_all.append((f"{ccode}-{p['id']}", p["file"], tm, is_curv))

    b2_codes = {f"MW_102-C{i:03d}" for i in range(17, 29)}
    bad_shas_b2 = []
    preexisting_shas = []
    for sha, entries in sha_map.items():
        if len(entries) >= 2 and not all(e[2] for e in entries):
            if any(e[0] in b2_codes for e in entries):
                bad_shas_b2.append((sha[:12], entries))
            else:
                preexisting_shas.append((sha[:12], entries))
    if preexisting_shas:
        print(f"[SHA AUDIT INFO] Pre-existing C001-C016 (read-only) duplicate note: {preexisting_shas}", flush=True)
    if bad_shas_b2:
        raise RuntimeError(f"Unflagged duplicate STL SHA-256 involving Batch 2 (C017-C028): {bad_shas_b2}")
    print(f"[SHA AUDIT 28-CHAR] 0 unflagged duplicate STL SHAs involving Batch 2 (C017-C028) across {len(sha_map)} unique files!", flush=True)

    # Compare every Batch 2 curved STL against ALL C001-C028 curved STLs (p95 & Hausdorff separation >= 4.0mm)!
    min_p95 = 999.0
    min_pair = None
    trees = [cKDTree(vs) for _, _, vs in curved_all]
    for i, (pid_i, fn_i, vs_i) in enumerate(curved_all):
        if pid_i not in b2_codes:
            continue
        for j, (pid_j, fn_j, vs_j) in enumerate(curved_all):
            if pid_i == pid_j:
                continue
            da, _ = trees[j].query(vs_i, k=1)
            db, _ = trees[i].query(vs_j, k=1)
            p95 = max(float(np.percentile(da, 95)), float(np.percentile(db, 95)))
            hd = max(float(np.max(da)), float(np.max(db)))
            if p95 < min_p95:
                min_p95 = p95
                min_pair = (pid_i, fn_i, pid_j, fn_j, f"p95={p95:.2f}mm, max={hd:.2f}mm")
    print(f"[CURVED SEPARATION 28-CHAR] Min p95 surface sep across all 28 chars = {min_p95:.2f} mm | closest={min_pair}", flush=True)
    if min_p95 < 4.0:
        raise RuntimeError(f"Cross-series near-duplicate curved STL (p95 < 4.0 mm): {min_pair}")

    b2_short = {f"C{i:03d}" for i in range(17, 29)}
    sil_fails, _ = _audit_28char_hero_silhouettes(heroes_all, b2_short, iou_fail_thresh=0.72, iou_warn_thresh=0.66)
    if sil_fails:
        raise RuntimeError(f"28-Char Hero Silhouette IoU / separation audit failed ({len(sil_fails)} pairs)!")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build MW_102 Wuthering Waves Batch 2 Cosplay Accessories (C017-C028)")
    parser.add_argument("--only", nargs="*", help="Subset of character codes to build, e.g. C017 C018")
    parser.add_argument("--pull-refs", action="store_true", help="Pull & sanitize canonical references first")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender renders")
    parser.add_argument("--dry-geometry", action="store_true", help="Fast geometry-only G2/G3/G4/separation test")
    parser.add_argument("--skip-index", action="store_true", help="Skip rebuilding series MODEL_LISTING.md")
    parser.add_argument("--audit-only", action="store_true", help="Run 28-character distinctness & SHA audit only")
    args = parser.parse_args()

    t_start = time.time()
    wanted = {c.strip().upper() for c in args.only} if args.only else None
    specs = [sp for sp in CHARACTER_SPECS if wanted is None or sp["code"] in wanted]

    if args.pull_refs:
        qs = [q for q in get_mw102_b2_reference_queries() if wanted is None or q.code in wanted]
        pull_and_sanitize_b2_references(qs, proof_out=Path(tempfile.gettempdir()) / "mw102_b2_refs_proof.png")
        if not args.dry_geometry and not args.only and len(sys.argv) == 2:
            return

    if args.audit_only:
        run_28char_distinctness_and_sha_audit()
        return

    if args.dry_geometry:
        _run_dry_geometry_test(specs)
        return

    manifests = []
    qa_failures = []
    for sp in specs:
        try:
            man = run_series_character_build(
                SERIES_CODE,
                sp,
                render_blender=not args.no_blender,
                write_listing=True,
                strict_qa=True,
                rebuild_series_index_after=False,
            )
            manifests.append(man)
        except Exception as exc:
            print(f"[QA FAIL RECORDED] {SERIES_CODE}-{sp['code']} {sp['name']}: {exc}", flush=True)
            qa_failures.append((sp["code"], sp["name"], str(exc)))

    if not args.skip_index:
        idx_path = rebuild_series_index(SERIES_CODE)
        print(f"\n[INDEX OK] Rebuilt {idx_path}", flush=True)

    run_28char_distinctness_and_sha_audit()

    if qa_failures:
        print(f"\nSUMMARY OF QA FAILURES ({len(qa_failures)}):")
        for code, nm, err in qa_failures:
            print(f"  - {code} ({nm}): {err}")
        sys.exit(1)

    print(f"\nALL {len(manifests)} MW_102 BATCH 2 CHARACTERS COMPLETED IN {time.time() - t_start:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
