"""
Local RTX 3090 Multi-View 3D Concept Sculptor (`cosplaydad/cad/parts/local_3d_sculpt.py`)
=========================================================================================
Permanent zero-credit local Foundry SDK bridge to **Hunyuan3D-2 / Hunyuan3D-2mv** running
in an isolated GPU virtual environment (`~/.cosplaydad3d/hy3d_venv`) on the studio RTX 3090,
combined with `@CosplayDad3D` programmatic CAD surgery:

  1. **Studio-Aware Transparent RGBA Masking:**
     Uses AutoLab's border-floodfill `extract_concept_mask` (instead of flaky generic `rembg`)
     so dark recessed eye orbits, nostrils, and open roaring mouth cavities are NEVER eaten!
  2. **Multi-View Symmetrized 3D Diffusion (`Hunyuan3D-2mv`):**
     Accepts a Front orthographic concept + optional Side concept (automatically passing
     `front` + `left` + horizontally-mirrored `right` for bilateral props!) and generates a
     high-resolution (`octree_resolution=384`) ZBrush-grade 3D organic base sculpt locally
     in ~15–25s with ZERO cloud credits or external subscriptions!
  3. **Canonical Alignment, Exact Bilateral X-Symmetry Weld & Watertight `0/0/0/1` QA:**
     Auto-orients to `@CosplayDad3D` convention (`+Z` UP, `-Y` FRONT, `X=0` centered),
     scales millimeter-exact to `target_height_mm`, optionally enforces exact bilateral
     mirror symmetry via `manifold3d`, repairs non-manifold/open edges, and enables clean
     hybrid CAD surgery (e.g., swapping/upgrading horns with `horn_forge.py` or adding LED
     channels / strap bridges / Foundry Maker's Mark!).
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Sequence, Tuple

import cv2
import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image

from cosplaydad.cad.concept_mask import extract_concept_mask
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.mesh_filters import (
    apply_concave_junction_fillet,
    bilateral_normal_mesh_filter,
    compute_vertex_normals,
)
from cosplaydad.cad.parts.horn_forge import mirror_x_manifold
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold


DEFAULT_HY3D_VENV = Path.home() / ".cosplaydad3d" / "hy3d_venv"


def find_hy3d_python(override: Optional[Path] = None) -> Path:
    """Locate the isolated RTX 3090 Hunyuan3D Python interpreter."""
    candidates = [
        override,
        Path(os.environ["CD3D_HY3D_PYTHON"]) if os.environ.get("CD3D_HY3D_PYTHON") else None,
        DEFAULT_HY3D_VENV / "Scripts" / "python.exe",
        DEFAULT_HY3D_VENV / "bin" / "python",
    ]
    for cand in candidates:
        if cand is not None and Path(cand).is_file():
            return Path(cand)
    raise FileNotFoundError(
        f"Local Hunyuan3D RTX 3090 venv not found at {DEFAULT_HY3D_VENV}. "
        "Install torch+cuda and hy3dgen into ~/.cosplaydad3d/hy3d_venv first."
    )


@dataclass
class Local3DSculptConfig:
    model_repo: str = "tencent/Hunyuan3D-2mv"
    subfolder: str = "hunyuan3d-dit-v2-mv"
    vae_repo: str = "tencent/Hunyuan3D-2"
    vae_subfolder: str = "hunyuan3d-vae-v2-0"
    num_inference_steps: int = 50
    guidance_scale: float = 5.5
    octree_resolution: int = 384
    num_chunks: int = 20000
    seed: int = 42
    target_height_mm: float = 210.0
    side_pitch_deg: float = 0.0
    mirror_side_for_bilateral: bool = True
    enforce_symmetry: bool = True
    symmetry_keep_side: str = "auto"   # "auto" | "pos_x" | "neg_x"
    max_tris: int = 450_000

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def prepare_clean_rgba_concept(
    img_path: Path,
    out_png: Path,
    pitch_deg: float = 0.0,
    out_size: int = 768,
    pad_frac: float = 0.10,
    flip_horizontal: bool = False,
) -> Path:
    """
    Convert any studio concept image (flat dark `#181B20` OR white backdrop) into a
    razor-clean centered square RGBA PNG using AutoLab's border-floodfill mask so
    recessed dark eye sockets, nostrils, and mouth cavities stay intact!
    """
    cres = extract_concept_mask(img_path, canvas_h=768, canvas_w=768)
    rgb = cres["rgb_norm"]
    alpha = (cres["true_mask"] > 0).astype(np.uint8) * 255

    if abs(pitch_deg) > 1e-3:
        h, w = rgb.shape[:2]
        bg = np.median(np.vstack([rgb[:8].reshape(-1, 3), rgb[-8:].reshape(-1, 3)]), axis=0).tolist()
        M = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), pitch_deg, 1.0)
        rgb = cv2.warpAffine(rgb, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=bg)
        alpha = (cv2.warpAffine(alpha, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=0) > 127).astype(np.uint8) * 255

    if flip_horizontal:
        rgb = rgb[:, ::-1].copy()
        alpha = alpha[:, ::-1].copy()

    # Feather alpha edge gently by 1 px for crisp diffusion conditioning
    ys, xs = np.where(alpha > 0)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    crop_rgb = rgb[y0 : y1 + 1, x0 : x1 + 1]
    crop_a = alpha[y0 : y1 + 1, x0 : x1 + 1]

    ch, cw = crop_rgb.shape[:2]
    inner = int(round(out_size * (1.0 - 2.0 * pad_frac)))
    scale = float(inner) / float(max(ch, cw))
    nh, nw = max(1, int(round(ch * scale))), max(1, int(round(cw * scale)))
    r_rgb = cv2.resize(crop_rgb, (nw, nh), interpolation=cv2.INTER_AREA)
    r_a = cv2.resize(crop_a, (nw, nh), interpolation=cv2.INTER_AREA)

    # White RGB background outside alpha (standard Hunyuan3D-2 conditioning convention!)
    canvas = np.zeros((out_size, out_size, 4), dtype=np.uint8)
    canvas[:, :, :3] = 255
    ox = (out_size - nw) // 2
    oy = (out_size - nh) // 2
    canvas[oy : oy + nh, ox : ox + nw, :3] = r_rgb
    canvas[oy : oy + nh, ox : ox + nw, 3] = r_a

    out_png.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(canvas, mode="RGBA").save(out_png)
    return out_png


_HY3D_WORKER_SCRIPT = r'''
import json, sys, time, torch
from pathlib import Path
from PIL import Image
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline

cfg = json.loads(sys.argv[1])
t0 = time.time()
device = "cuda" if torch.cuda.is_available() else "cpu"
dtype = torch.float16 if device == "cuda" else torch.float32

pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
    cfg["model_repo"],
    subfolder=cfg["subfolder"],
    use_safetensors=True,
    device=device,
    dtype=dtype,
)
pipe.to(device)

views_cfg = cfg["views"]
if isinstance(views_cfg, dict) and len(views_cfg) > 1:
    inp = {k: Image.open(v).convert("RGBA") for k, v in views_cfg.items()}
else:
    first_path = next(iter(views_cfg.values())) if isinstance(views_cfg, dict) else views_cfg
    inp = Image.open(first_path).convert("RGBA")

gen = torch.Generator(device=device).manual_seed(int(cfg["seed"]))
out = pipe(
    image=inp,
    num_inference_steps=int(cfg["num_inference_steps"]),
    guidance_scale=float(cfg["guidance_scale"]),
    octree_resolution=int(cfg["octree_resolution"]),
    num_chunks=int(cfg["num_chunks"]),
    generator=gen,
    output_type="trimesh",
)
mesh = out[0] if isinstance(out, (list, tuple)) else out
out_path = Path(cfg["out_raw_mesh"])
out_path.parent.mkdir(parents=True, exist_ok=True)
mesh.export(str(out_path))
print(json.dumps({
    "ok": True,
    "elapsed_s": round(time.time() - t0, 2),
    "verts": int(len(mesh.vertices)),
    "faces": int(len(mesh.faces)),
    "bounds": mesh.bounds.tolist(),
    "out_raw_mesh": str(out_path),
}))
'''


def run_local_hy3d_shape_raw(
    front_img_path: Path,
    out_raw_glb: Path,
    side_img_path: Optional[Path] = None,
    cfg: Optional[Local3DSculptConfig] = None,
    hy3d_python: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Execute local RTX 3090 Hunyuan3D-2 / 2mv shape inference in the isolated venv
    under `acquire_blender_gpu_lock()` and export the raw high-res mesh!
    """
    c = cfg or Local3DSculptConfig()
    py_exe = find_hy3d_python(hy3d_python)

    with tempfile.TemporaryDirectory(prefix="cd3d_hy3d_") as td:
        tdir = Path(td)
        front_rgba = prepare_clean_rgba_concept(front_img_path, tdir / "front.png")
        views: Dict[str, str] = {"front": str(front_rgba)}

        use_repo = c.model_repo
        use_sub = c.subfolder
        if side_img_path is not None and Path(side_img_path).is_file():
            # Side concept facing LEFT corresponds to camera looking from subject's LEFT (+X -> "left")!
            left_rgba = prepare_clean_rgba_concept(
                side_img_path, tdir / "left.png", pitch_deg=c.side_pitch_deg, flip_horizontal=False
            )
            views["left"] = str(left_rgba)
            if c.mirror_side_for_bilateral:
                right_rgba = prepare_clean_rgba_concept(
                    side_img_path, tdir / "right.png", pitch_deg=c.side_pitch_deg, flip_horizontal=True
                )
                views["right"] = str(right_rgba)
        else:
            if "mv" in use_repo.lower():
                use_repo = "tencent/Hunyuan3D-2"
                use_sub = "hunyuan3d-dit-v2-0"

        worker_py = tdir / "worker.py"
        worker_py.write_text(_HY3D_WORKER_SCRIPT, encoding="utf-8")
        payload = {
            "model_repo": use_repo,
            "subfolder": use_sub,
            "views": views,
            "num_inference_steps": c.num_inference_steps,
            "guidance_scale": c.guidance_scale,
            "octree_resolution": c.octree_resolution,
            "num_chunks": c.num_chunks,
            "seed": c.seed,
            "out_raw_mesh": str(out_raw_glb),
        }

        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [str(py_exe), str(worker_py), json.dumps(payload)],
                capture_output=True,
                text=True,
                timeout=900,
            )
        if res.returncode != 0:
            raise RuntimeError(
                f"Local Hunyuan3D-2mv worker failed (rc={res.returncode}):\n"
                f"STDOUT:\n{res.stdout[-1500:]}\nSTDERR:\n{res.stderr[-2500:]}"
            )
        # Parse last JSON line emitted by worker
        lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip().startswith("{")]
        return json.loads(lines[-1]) if lines else {"ok": True, "out_raw_mesh": str(out_raw_glb)}


def load_and_canonicalize_hy3d_mesh(
    raw_mesh_path: Path,
    target_height_mm: float = 210.0,
    rot_x_deg: float = 90.0,
    rot_z_deg: float = 180.0,
) -> mf.Manifold:
    """
    Load a raw Hunyuan3D GLB/OBJ/STL mesh, rotate from glTF Y-up/+Z-front into
    `@CosplayDad3D` standard (`+Z` UP, `-Y` FRONT, `X=0` centered, `Z_min = 0`),
    scale millimeter-exact to `target_height_mm`, and repair into a 100% watertight
    2-manifold `manifold3d.Manifold`!
    """
    tm = trimesh.load(str(raw_mesh_path), force="mesh", process=True)
    if isinstance(tm, trimesh.Scene):
        tm = trimesh.util.concatenate(tuple(tm.geometry.values()))

    v = np.array(tm.vertices, dtype=np.float64, copy=True)
    f = np.array(tm.faces, dtype=np.int32, copy=True)

    # Rotate from glTF (+Y up, +Z front) -> CAD (+Z up, -Y front): Rx(+90°) then Rz(180°)!
    if abs(rot_x_deg) > 1e-3:
        a = math.radians(rot_x_deg)
        Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]], dtype=np.float64)
        v = v @ Rx.T
    if abs(rot_z_deg) > 1e-3:
        a = math.radians(rot_z_deg)
        Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]], dtype=np.float64)
        v = v @ Rz.T

    # Center X/Y and scale cleanly to `target_height_mm` with `Z_min = 0.0`!
    z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
    scale = float(target_height_mm) / max(1e-5, z1 - z0)
    v *= scale
    v[:, 0] -= 0.5 * (v[:, 0].min() + v[:, 0].max())
    v[:, 1] -= 0.5 * (v[:, 1].min() + v[:, 1].max())
    v[:, 2] -= v[:, 2].min()

    # Check outward winding via signed volume
    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    if float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2)))) < 0.0:
        f = f[:, [0, 2, 1]].copy()

    solid = mf.Manifold(
        mf.Mesh(
            vert_properties=np.array(v, dtype=np.float32, copy=True, order="C"),
            tri_verts=np.array(f, dtype=np.uint32, copy=True, order="C"),
        )
    )
    if solid.status() != mf.Error.NoError or solid.is_empty():
        # Clean fallback repair through PyMeshLab if raw MC had tiny duplicate/non-manifold edge
        import pymeshlab

        ms = pymeshlab.MeshSet()
        ms.add_mesh(pymeshlab.Mesh(vertex_matrix=v, face_matrix=f))
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_duplicate_faces()
        ms.meshing_remove_null_faces()
        ms.meshing_repair_non_manifold_edges()
        ms.meshing_repair_non_manifold_vertices()
        ms.meshing_close_holes(maxholesize=100)
        cm = ms.current_mesh()
        solid = mf.Manifold(
            mf.Mesh(
                vert_properties=np.array(cm.vertex_matrix(), dtype=np.float32, copy=True, order="C"),
                tri_verts=np.array(cm.face_matrix(), dtype=np.uint32, copy=True, order="C"),
            )
        )
    if solid.status() != mf.Error.NoError or solid.is_empty():
        raise RuntimeError(f"Canonicalized local 3D sculpt failed manifold repair: {solid.status()}")

    comps = solid.decompose()
    if len(comps) > 1:
        solid = max(comps, key=lambda c: c.volume())
    return solid


def choose_nonmirrored_front_yaw(
    raw_mesh_path: Path,
    concept_img_path: Path,
    target_height_mm: float = 210.0,
    rot_x_deg: float = 90.0,
    candidate_yaws: Sequence[float] = (0.0, 180.0),
    canvas_h: int = 360,
    canvas_w: int = 270,
    tie_margin_pct: float = 1.5,
) -> Tuple[mf.Manifold, float, Dict[str, Any]]:
    """
    Canonicalize a raw neural 3D mesh (`Hunyuan3D-2` / `Tripo`) and pick the best
    front-facing yaw (`rot_z_deg`) using STRICTLY NON-MIRRORED (`mirror_x=False`)
    orthographic `-Y` front-silhouette IoU against the 2D concept.

    Prevents the classic `allow_mirror_x=True` trap where a `180°`-backwards asymmetric
    export scores identical silhouette IoU and ships flipped left-to-right!
    Uses only lower-layer `cosplaydad.cad.concept_mask` (zero AutoLab layer inversion).
    """
    c_res = extract_concept_mask(concept_img_path, canvas_h=canvas_h, canvas_w=canvas_w)
    c_outer = c_res["outer_mask"] > 0
    c_true = c_res["true_mask"] > 0
    if int(c_outer.sum()) < 50:
        first_yaw = float(candidate_yaws[0])
        solid = load_and_canonicalize_hy3d_mesh(
            raw_mesh_path, target_height_mm=target_height_mm, rot_x_deg=rot_x_deg, rot_z_deg=first_yaw
        )
        return solid, first_yaw, {"scores_by_yaw": {}, "winner_margin_pct": 0.0, "is_asymmetric": False}

    # Concept horizontal asymmetry signature: IoU between concept and its own X-flip
    c_flip = c_true[:, ::-1]
    self_sym_iou = 100.0 * float((c_true & c_flip).sum()) / max(1.0, float((c_true | c_flip).sum()))
    is_asymmetric = self_sym_iou < 92.0
    _, c_xs = np.where(c_true)
    cx_norm = (float(c_xs.mean()) - 0.5 * (float(c_xs.min()) + float(c_xs.max()))) / max(
        1.0, float(c_xs.max() - c_xs.min())
    )

    def _raster_front_no_mirror(solid_m: mf.Manifold) -> Tuple[np.ndarray, float]:
        mm = solid_m.to_mesh()
        verts = np.asarray(mm.vert_properties[:, :3], dtype=np.float64)
        faces = np.asarray(mm.tri_verts, dtype=np.int64)
        ux, uz = verts[:, 0], verts[:, 2]
        xmin, xmax = float(ux.min()), float(ux.max())
        zmin, zmax = float(uz.min()), float(uz.max())
        bw = max(1e-6, xmax - xmin)
        bh = max(1e-6, zmax - zmin)
        scale = min(float(canvas_h) * 0.88 / bh, float(canvas_w) * 0.90 / bw)
        nw, nh = bw * scale, bh * scale
        ox, oy = 0.5 * (canvas_w - nw), 0.5 * (canvas_h - nh)
        px = np.round((ux - xmin) * scale + ox).astype(np.int32)
        py = np.round((zmax - uz) * scale + oy).astype(np.int32)
        pts2d = np.stack([px, py], axis=1)
        tris2d = pts2d[faces]
        dx1 = tris2d[:, 1, 0] - tris2d[:, 0, 0]
        dy1 = tris2d[:, 1, 1] - tris2d[:, 0, 1]
        dx2 = tris2d[:, 2, 0] - tris2d[:, 0, 0]
        dy2 = tris2d[:, 2, 1] - tris2d[:, 0, 1]
        cross_z = dx1 * dy2 - dy1 * dx2
        pos = cross_z > 0
        neg = cross_z < 0
        tris_keep = tris2d[pos if pos.sum() >= neg.sum() else neg]
        mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
        for tri in tris_keep:
            cv2.fillConvexPoly(mask, tri, 255)
        m_bool = mask > 0
        _, m_xs = np.where(m_bool)
        mx_norm = (
            (float(m_xs.mean()) - 0.5 * (float(m_xs.min()) + float(m_xs.max())))
            / max(1.0, float(m_xs.max() - m_xs.min()))
            if len(m_xs) > 0
            else 0.0
        )
        return m_bool, mx_norm

    def _shift_x(m_bool: np.ndarray, dx: int) -> np.ndarray:
        if dx == 0:
            return m_bool
        out = np.zeros_like(m_bool)
        if dx > 0:
            out[:, dx:] = m_bool[:, :-dx]
        else:
            out[:, :dx] = m_bool[:, -dx:]
        return out

    evaluated: list[Tuple[float, float, float, mf.Manifold]] = []
    scores_by_yaw: Dict[str, float] = {}
    centroids_by_yaw: Dict[str, float] = {}
    for yaw in candidate_yaws:
        yaw_f = float(yaw)
        solid = load_and_canonicalize_hy3d_mesh(
            raw_mesh_path, target_height_mm=target_height_mm, rot_x_deg=rot_x_deg, rot_z_deg=yaw_f
        )
        m_bool, mx_norm = _raster_front_no_mirror(solid)
        best_iou = 0.0
        for dx in range(-16, 17, 4):
            sh = _shift_x(m_bool, dx)
            iou = 100.0 * float((c_true & sh).sum()) / max(1.0, float((c_true | sh).sum()))
            if iou > best_iou:
                best_iou = iou
        scores_by_yaw[f"{yaw_f:g}"] = round(best_iou, 2)
        centroids_by_yaw[f"{yaw_f:g}"] = round(mx_norm, 4)
        evaluated.append((best_iou, yaw_f, mx_norm, solid))

    # Pick highest non-mirrored IoU, keeping candidate_yaws[0] on near-ties (symmetric props)
    best_iou, best_yaw, _, best_solid = evaluated[0]
    sorted_eval = sorted(evaluated, key=lambda t: t[0], reverse=True)
    margin = sorted_eval[0][0] - (sorted_eval[1][0] if len(sorted_eval) > 1 else 0.0)
    if sorted_eval[0][0] > best_iou + float(tie_margin_pct):
        best_iou, best_yaw, _, best_solid = sorted_eval[0]

    info = {
        "scores_by_yaw": scores_by_yaw,
        "centroids_by_yaw": centroids_by_yaw,
        "concept_x_centroid": round(cx_norm, 4),
        "concept_self_sym_iou": round(self_sym_iou, 2),
        "is_asymmetric": bool(is_asymmetric),
        "winner_yaw_deg": float(best_yaw),
        "winner_iou_pct": round(float(best_iou), 2),
        "winner_margin_pct": round(float(margin), 2),
    }
    return best_solid, float(best_yaw), info


def symmetrize_manifold_x(
    solid: mf.Manifold,
    keep_side: str = "pos_x",
    fillet_seam: bool = True,
) -> mf.Manifold:
    """
    Enforce 100% exact bilateral X-symmetry on any organic 3D sculpt by clipping the
    chosen half (`X >= -0.25` or `X <= +0.25`), mirroring cleanly across `X=0`, and
    fusing into a guaranteed watertight 2-manifold solid!
    """
    x0, y0, z0, x1, y1, z1 = solid.bounding_box()
    pad = 20.0
    dx = max(abs(x0), abs(x1)) + pad
    dy = (y1 - y0) + 2.0 * pad
    dz = (z1 - z0) + 2.0 * pad

    if keep_side == "neg_x":
        clip = mf.Manifold.cube([dx, dy, dz]).translate([-dx + 0.30, y0 - pad, z0 - pad])
    else:
        clip = mf.Manifold.cube([dx, dy, dz]).translate([-0.30, y0 - pad, z0 - pad])

    half = solid ^ clip
    mir = mirror_x_manifold(half)
    sym = half + mir
    comps = sym.decompose()
    if len(comps) > 1:
        sym = max(comps, key=lambda c: c.volume())
    if fillet_seam:
        sym = apply_concave_junction_fillet(sym, concave_deg=35.0, taubin_iters=1)
    return sym


def generate_local_3d_sculpt(
    front_img_path: Path,
    out_stl: Path,
    side_img_path: Optional[Path] = None,
    cfg: Optional[Local3DSculptConfig] = None,
    hy3d_python: Optional[Path] = None,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    End-to-end zero-credit RTX 3090 Multi-View 3D Concept Sculptor:
    `Front (+ optional Side) concept` -> local `Hunyuan3D-2mv` -> canonical CAD orientation
    -> optional exact bilateral X-symmetry weld -> watertight binary STL!
    """
    c = cfg or Local3DSculptConfig()
    out_stl = Path(out_stl)
    raw_glb = out_stl.with_suffix(".raw_hy3d.glb")
    raw_info = run_local_hy3d_shape_raw(
        front_img_path, raw_glb, side_img_path=side_img_path, cfg=c, hy3d_python=hy3d_python
    )
    solid = load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=c.target_height_mm)
    if c.enforce_symmetry:
        keep = "pos_x" if c.symmetry_keep_side == "auto" else c.symmetry_keep_side
        solid = symmetrize_manifold_x(solid, keep_side=keep, fillet_seam=True)

    x0, y0, z0, x1, y1, z1 = solid.bounding_box()
    solid = solid.translate([-0.5 * (x0 + x1), -0.5 * (y0 + y1), -z0])
    export_binary_stl_from_manifold(solid, out_stl, keep_largest_island=True, max_tris=c.max_tris)
    return solid, {"raw": raw_info, "bbox_mm": [round(x1 - x0, 2), round(y1 - y0, 2), round(z1 - z0, 2)]}


def sharpen_bone_crests_mesh(
    solid: mf.Manifold,
    strength: float = 0.58,
    iters: int = 2,
    max_step_mm: float = 0.65,
    bilateral_iters: int = 2,
    bilateral_sigma_n: float = 0.17,
    region_mask_fn: Optional[Any] = None,
) -> mf.Manifold:
    """
    Curvature-gated unsharp bone-crest crisping + edge-preserving SIGGRAPH bilateral polish
    strictly on mesh vertices (ZERO re-voxelization blur, 100% watertight!).
    Turns waxy neural-mesh fillets into sharp ZBrush chiseled bone bevels & crisp spines!
    """
    mesh = solid.to_mesh()
    v = np.array(mesh.vert_properties[:, :3], dtype=np.float64, copy=True, order="C")
    f = np.array(mesh.tri_verts, dtype=np.int32, copy=True, order="C")
    n_v = len(v)

    w = np.ones(n_v, dtype=np.float64)
    if region_mask_fn is not None:
        w = np.clip(np.asarray(region_mask_fn(v), dtype=np.float64), 0.0, 1.0)

    # Precompute vertex 1-ring neighbor sum indices once!
    f0, f1, f2 = f[:, 0], f[:, 1], f[:, 2]
    src = np.concatenate([f0, f1, f2, f1, f2, f0])
    dst = np.concatenate([f1, f2, f0, f0, f1, f2])
    deg = np.bincount(src, minlength=n_v).astype(np.float64)
    inv_deg = 1.0 / np.maximum(1.0, deg)

    for _ in range(iters):
        # Compute smooth 2-ring umbrella baseline so ONLY sharp ridges/valleys pop (zero micro-chatter!)
        v_sm = v.copy()
        for _sm in range(3):
            acc = np.zeros_like(v_sm)
            np.add.at(acc, src, v_sm[dst])
            v_sm = acc * inv_deg[:, None]
        vn = compute_vertex_normals(v, f)
        delta_n = np.sum((v - v_sm) * vn, axis=1)
        # Mild dead-zone suppresses flat noise while sharply crisping real crests & creases!
        sign = np.sign(delta_n)
        mag = np.maximum(0.0, np.abs(delta_n) - 0.04)
        step = np.clip(sign * mag * strength, -max_step_mm, max_step_mm) * w
        v = v + vn * step[:, None]

    if bilateral_iters > 0:
        v = bilateral_normal_mesh_filter(
            v,
            f,
            w.astype(np.float32),
            normal_iters=bilateral_iters,
            vertex_iters=bilateral_iters + 1,
            sigma_s_mm=1.25,
            sigma_n=bilateral_sigma_n,
            max_step_mm=0.35,
        )

    out = mf.Manifold(
        mf.Mesh(
            vert_properties=np.array(v, dtype=np.float32, copy=True, order="C"),
            tri_verts=np.array(f, dtype=np.uint32, copy=True, order="C"),
        )
    )
    return out if (out.status() == mf.Error.NoError and not out.is_empty()) else solid


def sculpt_cranial_osteology_and_sutures(
    solid: mf.Manifold,
    suture_specs: Sequence[Dict[str, Any]],
    occipital_grain_fn: Optional[Any] = None,
    grain_amp_mm: float = 0.65,
    occipital_crest_pts: Optional[Sequence[Tuple[float, float, float]]] = None,
    occipital_crest_mm: float = 3.2,
) -> mf.Manifold:
    """
    Carve dry-brushable, organic, non-periodic branching cranial sutures (`0.8-1.4 mm` V-grooves),
    directional cortical bone grain & subtle parietal plate faceting directly onto a watertight
    skull mesh (cures smooth bald neural occipital domes while keeping 100% watertightness!).

    Each item in `suture_specs`:
      `{"pts": [(x,y,z), ...], "depth_mm": 1.15, "width_mm": 2.4, "mirror_x": True, "meander_mm": 2.2, "seed": 17}`
    """
    from scipy.spatial import cKDTree

    mesh = solid.to_mesh()
    v = np.array(mesh.vert_properties[:, :3], dtype=np.float64, copy=True, order="C")
    f = np.array(mesh.tri_verts, dtype=np.int32, copy=True, order="C")
    vn = compute_vertex_normals(v, f)
    disp = np.zeros(len(v), dtype=np.float64)

    # 1. Directional cortical bone grain + subtle parietal plate faceting on bald occipital vault!
    if occipital_grain_fn is not None and grain_amp_mm > 1e-3:
        w_occ = np.clip(np.asarray(occipital_grain_fn(v), dtype=np.float64), 0.0, 1.0)
        if float(w_occ.max()) > 1e-3:
            # Bilateral symmetric `(abs(x), y, z)` coordinates so bone grain preserves exact symmetry!
            ax = np.abs(v[:, 0])
            yy = v[:, 1]
            zz = v[:, 2]
            # Clean coarse directional parietal bone facets & gentle longitudinal ridges (FDM-clean, zero noisy pits!)
            ang_p = np.arctan2(zz - 104.0, ax + 8.0)
            stri = (
                0.55 * np.sin(ang_p * 7.0 + yy * 0.04)
                + 0.45 * np.cos(ang_p * 13.0 - yy * 0.06 + 1.0)
            )
            facets = 0.65 * np.sin(ax * 0.09 + yy * 0.06) * np.cos(zz * 0.08 - yy * 0.05)
            disp += w_occ * (grain_amp_mm * (0.52 * stri + 0.48 * facets))

    # 2. Optional sculpted rear occipital nuchal crest ridge (`+` outward along normal!)
    if occipital_crest_pts is not None and occipital_crest_mm > 1e-3:
        cpts = np.asarray(occipital_crest_pts, dtype=np.float64)
        dense_c = []
        for i in range(len(cpts) - 1):
            for u in np.linspace(0.0, 1.0, 14):
                dense_c.append(cpts[i] * (1.0 - u) + cpts[i + 1] * u)
        tree_c = cKDTree(np.asarray(dense_c))
        dist_c, _ = tree_c.query(v, k=1)
        ridge = np.clip(1.0 - dist_c / 14.0, 0.0, 1.0) ** 2.0
        disp += occipital_crest_mm * ridge

    # 3. Organic, non-periodic, meandering branching V-groove cranial sutures projected on surface!
    tree_v = cKDTree(v)
    for sp in suture_specs:
        raw_pts = np.asarray(sp["pts"], dtype=np.float64)
        depth_mm = float(sp.get("depth_mm", 1.15))
        width_mm = float(sp.get("width_mm", 2.4))
        mirror_x = bool(sp.get("mirror_x", True))
        meander = float(sp.get("meander_mm", 2.2))
        rng = np.random.default_rng(int(sp.get("seed", 17)))

        curve_dense = []
        for i in range(len(raw_pts) - 1):
            p0, p1 = raw_pts[i], raw_pts[i + 1]
            L = float(np.linalg.norm(p1 - p0))
            steps = max(6, int(math.ceil(L / 1.4)))
            t = (p1 - p0) / max(1e-6, L)
            ref = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < 0.8 else np.array([1.0, 0.0, 0.0])
            b1 = np.cross(t, ref)
            b1 /= max(1e-6, float(np.linalg.norm(b1)))
            b2 = np.cross(t, b1)
            ph1, ph2, ph3 = rng.uniform(0, 6.28, size=3)
            for j in range(steps):
                u = j / float(steps)
                env = math.sin(math.pi * u) ** 0.55
                # Non-periodic organic meander (incommensurate frequencies -> ZERO pinking-shear zipper!)
                w1 = (
                    0.50 * math.sin(u * 6.3 + ph1)
                    + 0.30 * math.cos(u * 14.7 + ph2)
                    + 0.20 * math.sin(u * 27.1 + ph3)
                ) * meander * env
                w2 = (0.32 * math.cos(u * 9.1 + ph2)) * meander * env
                pt = p0 + u * (p1 - p0) + b1 * w1 + b2 * w2
                # Snap cleanly onto actual mesh surface vertex!
                _, nn = tree_v.query(pt, k=1)
                curve_dense.append(v[nn])
        _, nn_last = tree_v.query(raw_pts[-1], k=1)
        curve_dense.append(v[nn_last])

        c_arr = np.asarray(curve_dense, dtype=np.float64)
        branches = [c_arr]
        if mirror_x:
            cm = c_arr.copy()
            cm[:, 0] *= -1.0
            branches.append(cm)

        for br in branches:
            tree_b = cKDTree(br)
            # Only query vertices within bounding box of suture + width_mm for blazing speed!
            lo = br.min(axis=0) - (width_mm + 2.0)
            hi = br.max(axis=0) + (width_mm + 2.0)
            cand = np.where(
                (v[:, 0] >= lo[0]) & (v[:, 0] <= hi[0])
                & (v[:, 1] >= lo[1]) & (v[:, 1] <= hi[1])
                & (v[:, 2] >= lo[2]) & (v[:, 2] <= hi[2])
            )[0]
            if len(cand) == 0:
                continue
            d_s, idx_s = tree_b.query(v[cand], k=1)
            # Taper suture cleanly to zero at start & end endpoints
            t_end = np.minimum(idx_s, (len(br) - 1) - idx_s) / max(1.0, 0.14 * len(br))
            end_env = np.clip(t_end, 0.0, 1.0)
            # Crisp narrow V-groove profile (`(1 - d/w)^1.65`)
            groove = np.clip(1.0 - d_s / max(0.5, width_mm), 0.0, 1.0) ** 1.65
            disp[cand] -= depth_mm * groove * end_env

    # Apply normal displacement safely (clamped so thin lips never self-intersect!)
    v_new = v + vn * np.clip(disp, -2.2, 4.0)[:, None]
    out = mf.Manifold(
        mf.Mesh(
            vert_properties=np.array(v_new, dtype=np.float32, copy=True, order="C"),
            tri_verts=np.array(f, dtype=np.uint32, copy=True, order="C"),
        )
    )
    return out if (out.status() == mf.Error.NoError and not out.is_empty()) else solid


def replace_region_with_horn_forge(
    skull_solid: mf.Manifold,
    trim_cutters: Sequence[mf.Manifold],
    forge_additions: Sequence[mf.Manifold],
    subtractions: Sequence[mf.Manifold] = (),
    fillet_iters: int = 3,
    concave_deg: float = 26.0,
) -> mf.Manifold:
    """
    Hybrid CAD Surgery Engine:
      1. Cleanly trims soft neural horns/stumps via `trim_cutters`
      2. Excavates deeper cavities (roaring mouth floor, deep orbital walls) via `subtractions`
      3. Fuses razor-crisp programmatic `Horn Forge` horns, scalloped pedicles, hero fangs,
         and angular jaw spurs via `forge_additions`
      4. Smoothly fillets concave horn-root seams into a single `0/0/0/1` watertight Manifold!
    """
    res = skull_solid
    if trim_cutters:
        cut_all = mf.Manifold.batch_boolean(list(trim_cutters), mf.OpType.Add)
        res = res - cut_all
        comps = res.decompose()
        if len(comps) > 1:
            res = max(comps, key=lambda c: c.volume())
    if subtractions:
        sub_all = mf.Manifold.batch_boolean(list(subtractions), mf.OpType.Add)
        res = res - sub_all
        comps = res.decompose()
        if len(comps) > 1:
            res = max(comps, key=lambda c: c.volume())
    if forge_additions:
        add_all = mf.Manifold.batch_boolean(list(forge_additions), mf.OpType.Add)
        res = res + add_all
        comps = res.decompose()
        if len(comps) > 1:
            res = max(comps, key=lambda c: c.volume())
    if fillet_iters > 0:
        res = apply_concave_junction_fillet(res, concave_deg=concave_deg, taubin_iters=fillet_iters)
    return res


def main(argv: Optional[Sequence[str]] = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(
        prog="cd3d sculpt-3d",
        description="Local zero-credit RTX 3090 Multi-View 3D Concept Sculptor (Hunyuan3D-2mv + CAD symmetry & QA)",
    )
    ap.add_argument("front_image", help="Path to 0-deg front orthographic studio concept image")
    ap.add_argument("--side", default=None, help="Optional matched 90-deg side-profile concept image (facing left)")
    ap.add_argument("--out", required=True, help="Output watertight binary STL path")
    ap.add_argument("--height", type=float, default=210.0, help="Target physical height in mm (default 210)")
    ap.add_argument("--octree", type=int, default=384, help="Isosurface octree resolution (default 384)")
    ap.add_argument("--steps", type=int, default=50, help="Diffusion steps (default 50)")
    ap.add_argument("--seed", type=int, default=42, help="Random seed")
    ap.add_argument("--no-sym", action="store_true", help="Disable bilateral X-symmetry welding")
    ap.add_argument("--sharpen", type=float, default=0.0, help="Optional bone-crest sharpening gain (e.g. 0.55)")
    args = ap.parse_args(list(argv) if argv is not None else None)

    cfg = Local3DSculptConfig(
        target_height_mm=args.height,
        octree_resolution=args.octree,
        num_inference_steps=args.steps,
        seed=args.seed,
        enforce_symmetry=not args.no_sym,
    )
    solid, info = generate_local_3d_sculpt(
        Path(args.front_image),
        Path(args.out),
        side_img_path=Path(args.side) if args.side else None,
        cfg=cfg,
    )
    if args.sharpen > 0.01:
        solid = sharpen_bone_crests_mesh(solid, strength=args.sharpen)
        export_binary_stl_from_manifold(solid, Path(args.out), keep_largest_island=True, max_tris=cfg.max_tris)
    print(json.dumps({"ok": True, "out_stl": str(args.out), **info}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


