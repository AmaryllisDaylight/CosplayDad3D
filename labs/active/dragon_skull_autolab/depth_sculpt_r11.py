"""
Local RTX 3090 / ONNX Depth-Guided 3D Concept Sculptor (`cosplaydad/cad/parts/depth_sculpt.py`)
===============================================================================================
Converts ANY clean 0° orthographic front studio concept image (skulls, masks,
gargoyles, creature heads, medallions, helmets) into a TRUE full-3D, watertight,
ZBrush-grade sculpted bone/stone/organic mesh — 100% locally with ZERO cloud credits:

  1. Neural 3D Macro Depth (`Depth-Anything-V2-Base` ONNX local inference, ~1.5s):
     Recovers true 3D foreground depth immune to directional studio light bias
     (snout thrusting forward, brows overhanging orbits, cheeks sweeping back).
  2. Symmetrized Cavity Depth & Bilateral High-Pass Micro-Relief:
     - Plunges genuine dark recessed hollows (eye orbits, nostrils, brow hollows,
       sub-zygomatic cheek pockets) cleanly into real 3D shadow bowls.
     - Extracts razor-sharp high-frequency cracks, cranial sutures, osteoderm
       ridges, and bone pores via bilateral high-pass (`L - bilateral(L)`) without
       introducing left/right lighting skew!
  3. Full-3D Volumetric Anatomical Rear Shell (NOT a flat 2.5D relief plaque!):
     Sweeps a real 3D occipital cranium vault + smooth anatomically tapered back
     thickness behind the sculpted front surface, with clean through-cut voids
     for open roaring mouths and cheek slits!
  4. Optional Horn-Region Exclusion Mask:
     Cleanly trims flat 2D concept horns right at their bony skull sockets so true
     360° backward-swept 3D `horn_forge` horns grow seamlessly out of the cranium!
"""

from __future__ import annotations

import glob
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Sequence, Tuple

import cv2
import manifold3d as mf
import numpy as np
from scipy import ndimage

from cosplaydad.labs.autolab.vision_diff import extract_concept_mask


DEFAULT_DA2_ONNX_GLOB = (
    r"C:\Users\TUFGaming\.cache\huggingface\hub\models--onnx-community--depth-anything-v2-base"
    r"\snapshots\*\onnx\model.onnx"
)


def find_depth_anything_v2_onnx(override: Optional[Path] = None) -> Path:
    if override is not None and Path(override).is_file():
        return Path(override)
    hits = sorted(glob.glob(DEFAULT_DA2_ONNX_GLOB))
    if not hits:
        raise FileNotFoundError(
            "Local Depth-Anything-V2 ONNX model not found in HuggingFace cache. "
            "Pass explicit `onnx_path` or download `onnx-community/depth-anything-v2-base`."
        )
    return Path(hits[-1])


def estimate_depth_anything_v2(
    rgb_img: np.ndarray,
    onnx_path: Optional[Path] = None,
    input_size: int = 518,
) -> np.ndarray:
    """
    Run local `Depth-Anything-V2-Base` ONNX inference on an RGB uint8 image and
    return a smooth `(H, W)` float32 relative-depth array (larger = closer to camera!).
    """
    import onnxruntime as ort

    mpath = find_depth_anything_v2_onnx(onnx_path)
    h0, w0 = rgb_img.shape[:2]
    im_r = cv2.resize(rgb_img, (input_size, input_size), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    inp = ((im_r - mean) / std).transpose(2, 0, 1)[None, ...]

    sess = ort.InferenceSession(str(mpath), providers=["CPUExecutionProvider"])
    out = sess.run(None, {sess.get_inputs()[0].name: inp})[0]
    depth = np.squeeze(out).astype(np.float32)
    return cv2.resize(depth, (w0, h0), interpolation=cv2.INTER_CUBIC)


@dataclass
class DepthSculptConfig:
    target_height_mm: float = 210.0
    grid_w: int = 240
    grid_h: int = 310

    # Front sculptural relief budget (mm toward -Y camera)
    macro_depth_mm: float = 68.0        # Neural Depth-Anything-V2 3D macro relief
    cavity_depth_mm: float = 24.0       # Deep dark eye orbits, nostrils, cheek hollows
    micro_relief_mm: float = 5.5        # Bilateral high-pass sutures, cracks, bone ridges
    dome_curvature_mm: float = 18.0     # Natural cylindrical 3D wrap so cheeks sweep back cleanly!

    # Rear 3D volumetric cranium vault (mm toward +Y back of skull!)
    min_wall_mm: float = 6.5            # Sturdy minimum FDM wall on thin spikes/jaw rim
    back_swell_mm: float = 42.0         # Distance-field smooth back-dome thickness
    occipital_dome_mm: float = 46.0     # Deep real 3D occipital braincase vault behind forehead!
    occipital_z_center: float = 0.56    # Normalized Z center of rear braincase vault
    occipital_z_radius: float = 0.26
    occipital_x_radius: float = 0.26

    # Symmetry & smoothing
    symmetrize_macro: float = 0.90      # 0..1 symmetry blend on macro depth (kills studio key-light skew!)
    symmetrize_micro: float = 0.25      # Keep subtle organic crack/suture asymmetry!
    macro_smooth_sigma: float = 2.2
    edge_bevel_px: float = 4.5          # Crisp organic rounding along outer bone silhouette edges

    # Optional cleanup: exclude external horn zones so true 3D Horn Forge horns replace them!
    keep_mask_fn: Optional[Callable[[np.ndarray, np.ndarray], np.ndarray]] = None


def extract_sculpt_fields(
    concept_img_path: Path,
    cfg: Optional[DepthSculptConfig] = None,
    onnx_path: Optional[Path] = None,
) -> dict:
    """
    Extract aligned `(grid_h, grid_w)` coordinate grids, foreground solid mask,
    neural macro depth, cavity bowl depth, micro-sculpt relief, and back-shell depth
    directly from any 0° orthographic front concept image!
    """
    c = cfg or DepthSculptConfig()
    # Extract ultra-clean foreground silhouette + true open voids via AutoLab's vision engine!
    cres = extract_concept_mask(concept_img_path, canvas_h=720, canvas_w=540)
    rgb_norm = cres["rgb_norm"]          # (720, 540, 3) uint8
    true_mask = cres["true_mask"] > 0    # Foreground EXCLUDING true open mouth/cheek voids!
    outer_mask = cres["outer_mask"] > 0

    # Tightly crop to the foreground object bounding box in the normalized canvas
    ys, xs = np.where(outer_mask)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    pad = 8
    y0p, y1p = max(0, y0 - pad), min(rgb_norm.shape[0] - 1, y1 + pad)
    x0p, x1p = max(0, x0 - pad), min(rgb_norm.shape[1] - 1, x1 + pad)

    crop_rgb = rgb_norm[y0p : y1p + 1, x0p : x1p + 1]
    crop_mask = true_mask[y0p : y1p + 1, x0p : x1p + 1].astype(np.uint8) * 255

    # Exact physical mm dimensions matching concept aspect ratio
    bh_px = max(1, y1 - y0)
    bw_px = max(1, x1 - x0)
    mm_per_px = float(c.target_height_mm) / float(bh_px)
    full_h_mm = (y1p - y0p) * mm_per_px
    full_w_mm = (x1p - x0p) * mm_per_px

    # 1. Run local Depth-Anything-V2 neural depth estimator on cropped concept!
    raw_depth = estimate_depth_anything_v2(crop_rgb, onnx_path=onnx_path)

    # Resize rgb, mask, and depth cleanly to sculpt grid `(grid_h, grid_w)`
    gw, gh = int(c.grid_w), int(c.grid_h)
    rgb_g = cv2.resize(crop_rgb, (gw, gh), interpolation=cv2.INTER_AREA)
    mask_g = cv2.resize(crop_mask, (gw, gh), interpolation=cv2.INTER_LINEAR) > 127
    depth_g = cv2.resize(raw_depth, (gw, gh), interpolation=cv2.INTER_CUBIC).astype(np.float64)

    # Coordinate grids in physical mm: X centered [-W/2..+W/2], Z bottom-to-top [0..H]
    x_lin = np.linspace(-0.5 * full_w_mm, 0.5 * full_w_mm, gw, dtype=np.float64)
    z_lin = np.linspace(full_h_mm, 0.0, gh, dtype=np.float64)  # row 0 = top!
    XX, ZZ = np.meshgrid(x_lin, z_lin)
    # Shift Z so actual foreground bottom = 0.0 mm
    if np.any(mask_g):
        z_bot = float(ZZ[mask_g].min())
        ZZ = ZZ - z_bot

    # Apply optional user keep_mask_fn (e.g., trim off flat 2D concept horns so 3D Horn Forge replaces them!)
    if c.keep_mask_fn is not None:
        keep_region = np.asarray(c.keep_mask_fn(XX, ZZ), dtype=bool)
        mask_g = mask_g & keep_region

    # Fill tiny isolated 1-2px noise holes & remove tiny dust specks
    mask_u8 = mask_g.astype(np.uint8)
    n_cc, cc_lbl, cc_stats, _ = cv2.connectedComponentsWithStats(mask_u8, connectivity=8)
    if n_cc > 2:
        areas = cc_stats[1:, cv2.CC_STAT_AREA]
        max_a = int(areas.max())
        clean_m = np.zeros_like(mask_g)
        for lbl in range(1, n_cc):
            if cc_stats[lbl, cv2.CC_STAT_AREA] >= max(25, int(0.015 * max_a)):
                clean_m |= (cc_lbl == lbl)
        mask_g = clean_m

    # 2. Normalize neural macro depth strictly inside foreground mask
    fg_d = depth_g[mask_g]
    d_lo, d_hi = float(np.percentile(fg_d, 4)), float(np.percentile(fg_d, 98))
    d_norm = np.clip((depth_g - d_lo) / max(1e-5, d_hi - d_lo), 0.0, 1.0)
    # Fill background smoothly via nearest foreground before Gaussian smoothing so edges don't droop
    _, nn_idx = ndimage.distance_transform_edt(~mask_g, return_indices=True)
    d_filled = d_norm[nn_idx[0], nn_idx[1]]
    if c.macro_smooth_sigma > 0.2:
        d_filled = ndimage.gaussian_filter(d_filled, sigma=c.macro_smooth_sigma)
    if c.symmetrize_macro > 0.0:
        d_filled = (1.0 - 0.5 * c.symmetrize_macro) * d_filled + (0.5 * c.symmetrize_macro) * d_filled[:, ::-1]

    # 3. Shading-Invariant Luminance Analysis (Cavity Bowls + Bilateral High-Pass Micro-Relief!)
    lab = cv2.cvtColor(rgb_g, cv2.COLOR_RGB2LAB).astype(np.float64)
    lum = lab[:, :, 0] / 255.0  # [0..1] perceptual brightness
    # Symmetrize broad lighting field FIRST so left-side studio key light never tilts right cheek!
    lum_fg = lum[nn_idx[0], nn_idx[1]]
    lum_sym = 0.5 * (lum_fg + lum_fg[:, ::-1])

    # A. Cavity Depth: recessed dark orbits, nostrils, cheek pockets & brow hollows!
    #    Compare symmetrized luminance against local bright bone ceiling (dilated smooth bone ref)
    bone_ref = ndimage.maximum_filter(ndimage.gaussian_filter(lum_sym, sigma=2.5), size=35)
    bone_ref = ndimage.gaussian_filter(bone_ref, sigma=7.0)
    darkness = np.clip((bone_ref - lum_sym) / np.maximum(0.22, bone_ref), 0.0, 1.0)
    # Nonlinear curve: light mid-tone shadows stay gentle, DEEP dark eye sockets & nostrils plunge deeply!
    cavity_01 = np.clip((darkness - 0.26) / 0.74, 0.0, 1.0) ** 1.45
    cavity_01 = ndimage.gaussian_filter(cavity_01, sigma=1.1)

    # B. Micro-Sculpt Relief: bilateral high-pass isolates EVERY crisp bone crack, suture & ridge!
    lum_u8 = np.clip(lum_fg * 255.0, 0, 255).astype(np.uint8)
    lum_base = cv2.bilateralFilter(lum_u8, d=11, sigmaColor=28, sigmaSpace=14).astype(np.float64) / 255.0
    lum_fine = lum_fg - lum_base  # Positive = bright crisp bone ridges, Negative = sharp dark suture cracks!
    # Boost fine-scale ridges + sharp cracks (2nd multi-scale pass for medium osteoderm bosses!)
    lum_med = lum_sym - ndimage.gaussian_filter(lum_sym, sigma=5.5)
    micro_raw = 0.65 * lum_fine + 0.35 * lum_med
    if c.symmetrize_micro > 0.0:
        micro_raw = (1.0 - 0.5 * c.symmetrize_micro) * micro_raw + (0.5 * c.symmetrize_micro) * micro_raw[:, ::-1]
    p_m = max(1e-4, float(np.percentile(np.abs(micro_raw[mask_g]), 96)))
    micro_s = np.clip(micro_raw / p_m, -1.25, 1.25)

    # 4. Crisp Organic Silhouette Edge Rounding + Cylindrical 3D Wrap + Real Volumetric Rear Skull Vault!
    dist_in = ndimage.distance_transform_edt(mask_g)
    edge_bevel = np.clip(dist_in / max(1.0, c.edge_bevel_px), 0.0, 1.0)
    edge_dome = np.sqrt(np.clip(1.0 - (1.0 - edge_bevel) ** 2, 0.0, 1.0))  # Quarter-circle smooth bone rim!

    # Natural cylindrical curvature wrapping lateral cheekbones backward in +Y!
    half_w_fg = max(10.0, float(np.max(np.abs(XX[mask_g]))))
    x_norm = np.clip(XX / half_w_fg, -1.0, 1.0)
    cyl_wrap = c.dome_curvature_mm * (1.0 - x_norm ** 2)

    # FRONT SURFACE Y (-Y = closer to viewer; compute height H_front >= 0 pointing toward -Y!)
    h_front = (
        c.macro_depth_mm * d_filled
        + cyl_wrap
        - c.cavity_depth_mm * cavity_01
        + c.micro_relief_mm * micro_s
    )
    # Shift so median rim sits cleanly near base plane, then apply smooth silhouette edge rounding
    rim_vals = h_front[(dist_in >= 1.0) & (dist_in <= 4.0)]
    h_ref = float(np.percentile(rim_vals, 25)) if len(rim_vals) > 20 else 0.0
    h_front = np.maximum(2.0, (h_front - h_ref) + 8.0) * (0.28 + 0.72 * edge_dome)

    # BACK SURFACE Y (+Y = behind skull!):
    # Smooth distance-field thickness + FULL 3D VOLUMETRIC OCCIPITAL BRAINCASE VAULT!
    max_d = max(1.0, float(dist_in.max()))
    back_dist = c.min_wall_mm + c.back_swell_mm * ((dist_in / max_d) ** 0.65)
    z_norm = ZZ / max(1.0, c.target_height_mm)
    occ_r2 = ((x_norm / max(0.05, c.occipital_x_radius)) ** 2) + (
        ((z_norm - c.occipital_z_center) / max(0.05, c.occipital_z_radius)) ** 2
    )
    occ_vault = c.occipital_dome_mm * np.maximum(0.0, 1.0 - occ_r2) ** 1.35
    h_back = (back_dist + occ_vault) * (0.35 + 0.65 * edge_dome)

    # Y coordinates: Front surface at y_front = -h_front, Back surface at y_back = +h_back
    return {
        "XX": XX,
        "ZZ": ZZ,
        "mask": mask_g,
        "y_front": -h_front,
        "y_back": h_back,
        "d_filled": d_filled,
        "cavity_01": cavity_01,
        "micro_s": micro_s,
    }


def build_volumetric_depth_mesh(
    concept_img_path: Path,
    cfg: Optional[DepthSculptConfig] = None,
    onnx_path: Optional[Path] = None,
) -> Tuple[mf.Manifold, dict]:
    """
    Construct a 100% closed, watertight, 2-manifold full-3D volumetric sculpted solid
    from `extract_sculpt_fields`:
      - Front face (`-Y`): high-res neural-depth + cavity + micro-sculpt bone geometry
      - Back face (`+Y`): full 3D volumetric occipital cranium dome & anatomical backing
      - Perimeter & Open-Void Rim Walls: cleanly stitched around EVERY exterior boundary
        AND EVERY internal open void (such as the roaring mouth cavern & cheek slits!)
    """
    fields = extract_sculpt_fields(concept_img_path, cfg=cfg, onnx_path=onnx_path)
    XX = fields["XX"]
    ZZ = fields["ZZ"]
    mask = fields["mask"]
    y_front = fields["y_front"]
    y_back = fields["y_back"]
    gh, gw = mask.shape

    # Ensure strictly positive thickness everywhere inside active mask (>= 2.0 mm)
    y_mid = 0.5 * (y_front + y_back)
    half_t = np.maximum(1.2, 0.5 * (y_back - y_front))
    yf = y_mid - half_t
    yb = y_mid + half_t

    # Build active quad cells where all 4 corners lie inside mask (clean non-pinched topology!)
    quad_ok = mask[:-1, :-1] & mask[:-1, 1:] & mask[1:, :-1] & mask[1:, 1:]
    # Remove single-quad diagonal pinch artifacts (checkerboard vertex sharing)
    # Two diagonally touching quads without orthogonal neighbors create non-manifold edges!
    for _ in range(3):
        p1 = quad_ok[:-1, :-1] & quad_ok[1:, 1:] & (~quad_ok[:-1, 1:]) & (~quad_ok[1:, :-1])
        p2 = quad_ok[:-1, 1:] & quad_ok[1:, :-1] & (~quad_ok[:-1, :-1]) & (~quad_ok[1:, 1:])
        if not (np.any(p1) or np.any(p2)):
            break
        # Fill one diagonal neighbor cleanly to resolve pinch without shrinking silhouette
        quad_ok[:-1, 1:] |= p1
        quad_ok[:-1, :-1] |= p2

    # Keep only the largest 4-connected quad component so zero stray fragments exist
    q_u8 = quad_ok.astype(np.uint8)
    n_q, q_lbl, q_st, _ = cv2.connectedComponentsWithStats(q_u8, connectivity=4)
    if n_q > 2:
        best_lbl = 1 + int(np.argmax(q_st[1:, cv2.CC_STAT_AREA]))
        quad_ok = (q_lbl == best_lbl)

    # Re-resolve any checkerboard pinches created by component selection
    for _ in range(3):
        p1 = quad_ok[:-1, :-1] & quad_ok[1:, 1:] & (~quad_ok[:-1, 1:]) & (~quad_ok[1:, :-1])
        p2 = quad_ok[:-1, 1:] & quad_ok[1:, :-1] & (~quad_ok[:-1, :-1]) & (~quad_ok[1:, 1:])
        if not (np.any(p1) or np.any(p2)):
            break
        quad_ok[:-1, 1:] |= p1
        quad_ok[:-1, :-1] |= p2

    # Index active grid vertices cleanly
    vert_used = np.zeros((gh, gw), dtype=bool)
    vert_used[:-1, :-1] |= quad_ok
    vert_used[:-1, 1:] |= quad_ok
    vert_used[1:, :-1] |= quad_ok
    vert_used[1:, 1:] |= quad_ok

    vid = np.full((gh, gw), -1, dtype=np.int64)
    used_rc = np.argwhere(vert_used)
    n_v = len(used_rc)
    vid[used_rc[:, 0], used_rc[:, 1]] = np.arange(n_v, dtype=np.int64)

    # Front vertices [0..n_v-1], Back vertices [n_v..2*n_v-1]
    ur, uc = used_rc[:, 0], used_rc[:, 1]
    v_front = np.column_stack([XX[ur, uc], yf[ur, uc], ZZ[ur, uc]])
    v_back = np.column_stack([XX[ur, uc], yb[ur, uc], ZZ[ur, uc]])
    v_all = np.vstack([v_front, v_back])

    # Build front (-Y outward normal) & back (+Y outward normal) triangles cleanly vectorized!
    qr, qc = np.nonzero(quad_ok)
    a = vid[qr, qc]          # top-left  (x0, z_hi)
    b = vid[qr, qc + 1]      # top-right (x1, z_hi)
    c_i = vid[qr + 1, qc]    # bot-left  (x0, z_lo)
    d = vid[qr + 1, qc + 1]  # bot-right (x1, z_lo)

    # Check orientation: (b - a) = (+X, 0, 0), (c - a) = (0, 0, -Z)
    # Cross((b - a), (c - a)) = (+X) x (-Z) = +Y!
    # So FRONT (-Y normal!) is (a, c, d) and (a, d, b)!
    f_front1 = np.column_stack([a, c_i, d])
    f_front2 = np.column_stack([a, d, b])
    # BACK (+Y normal!) is reversed: (a+nv, d+nv, c+nv) and (a+nv, b+nv, d+nv)
    f_back1 = np.column_stack([a + n_v, d + n_v, c_i + n_v])
    f_back2 = np.column_stack([a + n_v, b + n_v, d + n_v])

    # Extract EVERY directed boundary half-edge on front surface (outer rim + ALL internal void rims!)
    f_front = np.vstack([f_front1, f_front2])
    e0 = f_front[:, [0, 1]]
    e1 = f_front[:, [1, 2]]
    e2 = f_front[:, [2, 0]]
    directed = np.vstack([e0, e1, e2])
    undir = np.sort(directed, axis=1)
    max_v = int(n_v) + 1
    keys = undir[:, 0].astype(np.int64) * max_v + undir[:, 1].astype(np.int64)
    _, inv, counts = np.unique(keys, return_inverse=True, return_counts=True)
    bnd = directed[counts[inv] == 1]

    # Stitch closed side-rim ribbon connecting every front boundary edge (u -> v) to back (u+nv, v+nv)!
    # Outward normal across front edge (u -> v) -> back is (u, v + nv, v) and (u, u + nv, v + nv)!
    bu, bv = bnd[:, 0], bnd[:, 1]
    rim1 = np.column_stack([bu, bv + n_v, bv])
    rim2 = np.column_stack([bu, bu + n_v, bv + n_v])

    f_all = np.vstack([f_front, f_back1, f_back2, rim1, rim2])

    solid = mf.Manifold(
        mf.Mesh(
            vert_properties=np.array(v_all, dtype=np.float32, copy=True, order="C"),
            tri_verts=np.array(f_all, dtype=np.uint32, copy=True, order="C"),
        )
    )
    if solid.status() != mf.Error.NoError or solid.is_empty():
        raise RuntimeError(f"Depth-sculpt mesh failed manifold validation: {solid.status()}")

    return solid, fields
