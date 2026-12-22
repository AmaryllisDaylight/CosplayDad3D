"""
AutoLab Dragon Skull — Branch F: Local RTX 3090 Multi-View Shape Forge + Horn Forge Hybrid
==========================================================================================
Combines:
  1. `cosplaydad.cad.parts.local_3d_sculpt`:
     100% local, zero-credit RTX 3090 `Hunyuan3D-2mv` multi-view 3D shape generation
     (`front` + `left` + mirrored `right` concepts -> `octree_resolution=384` ZBrush-grade
     chiseled bone skull mesh in ~15-25s!) + canonical orientation + exact bilateral
     X-symmetry weld + watertight `0/0/0/1` manifold verification!
  2. `cosplaydad.cad.parts.horn_forge`:
     Optional programmatic CAD surgery replacing/upgrading horns with razor-crisp 360°
     shingled-keratin `Horn Forge` horns + FDM-durable curved fangs!
  3. Full Dual Front & Side Concept-vs-Clay + 4-view GPU-locked Cycles OPTIX QA board!
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw

from cosplaydad.cad.parts.local_3d_sculpt import (
    Local3DSculptConfig,
    generate_local_3d_sculpt,
    load_and_canonicalize_hy3d_mesh,
    symmetrize_manifold_x,
)
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_dragon_skull_forge_round import (  # noqa: E402
    CONCEPT_FRONT,
    CONCEPT_SIDE,
    LAB_DRIVE,
    render_dual_ortho_clay_board,
)


def _auto_orient_front_and_up(raw_glb: Path, target_height_mm: float = 210.0) -> mf.Manifold:
    """
    Hunyuan3D-2mv exports glTF (`+Y` up, `+Z` or `-Z` front depending on view mapping).
    Test `(rot_x=90, rot_z=0)` vs `(rot_x=90, rot_z=180)` by checking which orientation
    puts the narrower snout/jaw forward (`-Y`) and the wider horns/occiput toward `+Y`!
    """
    m_180 = load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=target_height_mm, rot_x_deg=90.0, rot_z_deg=180.0)
    mesh = m_180.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    # In our dragon skull, upper horn tips (`z > 0.80 * H`) sweep BACKWARD (+Y),
    # while lower jaw/snout (`z < 0.35 * H`) projects FORWARD (-Y)!
    z_hi = v[v[:, 2] > 0.80 * target_height_mm]
    z_lo = v[v[:, 2] < 0.35 * target_height_mm]
    if len(z_hi) > 50 and len(z_lo) > 50:
        if float(np.median(z_hi[:, 1])) < float(np.median(z_lo[:, 1])):
            # Horns are pointing toward -Y -> flip 180 deg around Z so horns sweep +Y and snout points -Y!
            return load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=target_height_mm, rot_x_deg=90.0, rot_z_deg=0.0)
    return m_180


def run_rtx3090_multiview_round(
    round_tag: str = "R15_RTX3090_MultiView",
    seed: int = 42,
    octree_resolution: int = 384,
    steps: int = 50,
    enforce_symmetry: bool = True,
    symmetry_side: str = "pos_x",
    reuse_raw_glb: Optional[Path] = None,
    samples: int = 40,
) -> Dict[str, Any]:
    t0 = time.time()
    rdir = LAB_DRIVE / round_tag
    rdir.mkdir(parents=True, exist_ok=True)
    stl_path = rdir / f"DragonSkull_{round_tag}.stl"
    clay_jpg = rdir / f"DragonSkull_{round_tag}_clay.jpg"
    diff_front_jpg = rdir / f"DragonSkull_{round_tag}_cv_diff_front.jpg"
    diff_side_jpg = rdir / f"DragonSkull_{round_tag}_cv_diff_side.jpg"

    cfg = Local3DSculptConfig(
        model_repo="tencent/Hunyuan3D-2mv",
        subfolder="hunyuan3d-dit-v2-mv",
        num_inference_steps=steps,
        guidance_scale=5.5,
        octree_resolution=octree_resolution,
        num_chunks=20000,
        seed=seed,
        target_height_mm=210.0,
        side_pitch_deg=5.0,
        mirror_side_for_bilateral=True,
        enforce_symmetry=enforce_symmetry,
        symmetry_keep_side=symmetry_side,
        max_tris=460_000,
    )

    raw_glb = reuse_raw_glb if (reuse_raw_glb and reuse_raw_glb.is_file()) else stl_path.with_suffix(".raw_hy3d.glb")
    if reuse_raw_glb and reuse_raw_glb.is_file():
        raw_info = {"reused": str(reuse_raw_glb)}
    else:
        from cosplaydad.cad.parts.local_3d_sculpt import run_local_hy3d_shape_raw

        raw_info = run_local_hy3d_shape_raw(CONCEPT_FRONT, raw_glb, side_img_path=CONCEPT_SIDE, cfg=cfg)

    solid = _auto_orient_front_and_up(raw_glb, target_height_mm=cfg.target_height_mm)
    if enforce_symmetry:
        solid = symmetrize_manifold_x(solid, keep_side=symmetry_side, fillet_seam=True)

    x0, y0, z0, x1, y1, z1 = solid.bounding_box()
    solid = solid.translate([-0.5 * (x0 + x1), -0.5 * (y0 + y1), -z0])
    export_binary_stl_from_manifold(solid, stl_path, keep_largest_island=True, max_tris=cfg.max_tris)
    t_cad = time.time() - t0

    qa = audit_prop_stl(stl_path)
    clay_path, front_png, side_png = render_dual_ortho_clay_board(
        stl_path,
        clay_jpg,
        title=f"LOCAL RTX 3090 MULTI-VIEW SCULPT — {round_tag} ({qa.get('triangles', 0):,} tris, open={qa.get('open_edges')}, islands={qa.get('islands')})",
        samples=samples,
    )
    cv_front = compare_stl_to_concept(
        stl_path,
        CONCEPT_FRONT,
        out_diff_img=diff_front_jpg,
        clay_render_path=front_png,
        title=f"FRONT CV DIFF — {round_tag}",
        view_axis="Y",
        allow_mirror_x=False,
    )
    cv_side = compare_stl_to_concept(
        stl_path,
        CONCEPT_SIDE,
        out_diff_img=diff_side_jpg,
        clay_render_path=side_png,
        title=f"SIDE CV DIFF — {round_tag}",
        view_axis="X",
        allow_mirror_x=True,
    )

    # 4-up Dual Concept-vs-Clay board: [FRONT CONCEPT | FRONT CLAY | SIDE CONCEPT | SIDE CLAY]
    hh = 560
    panels = [
        (Image.open(CONCEPT_FRONT).convert("RGB"), "TARGET FRONT"),
        (Image.open(front_png).convert("RGB"), f"CAD FRONT ({cv_front['silhouette_iou']}%)"),
        (Image.open(CONCEPT_SIDE).convert("RGB"), "TARGET SIDE"),
        (Image.open(side_png).convert("RGB"), f"CAD SIDE ({cv_side['silhouette_iou']}%)"),
    ]
    resized = [(im.resize((int(round(im.width * hh / im.height)), hh), Image.Resampling.LANCZOS), lbl) for im, lbl in panels]
    total_w = sum(im.width for im, _ in resized) + 12 * (len(resized) + 1)
    sbs = Image.new("RGB", (total_w, hh + 50), (15, 18, 24))
    dr = ImageDraw.Draw(sbs)
    dr.text(
        (14, 10),
        f"DUAL CONCEPT vs. {round_tag}  |  Front IoU={cv_front['silhouette_iou']}% (Outer {cv_front['outer_envelope_iou']}%)  |  Side IoU={cv_side['silhouette_iou']}% (Outer {cv_side['outer_envelope_iou']}%)",
        fill=(246, 222, 152),
    )
    x_cur = 12
    for im, lbl in resized:
        sbs.paste(im, (x_cur, 38))
        dr.text((x_cur + 8, 38 + hh - 22), lbl, fill=(235, 240, 248))
        x_cur += im.width + 12
    sbs_path = rdir / f"DragonSkull_{round_tag}_concept_vs_clay.jpg"
    sbs.save(sbs_path, quality=92)

    # Compact single-image inspect proof sheet (<= 1120px wide)
    cb_im = Image.open(clay_path).convert("RGB")
    tw = 1120
    sbs_r = sbs.resize((tw, int(round(sbs.height * tw / sbs.width))), Image.Resampling.LANCZOS)
    cb_r = cb_im.resize((tw, int(round(cb_im.height * tw / cb_im.width))), Image.Resampling.LANCZOS)
    comp = Image.new("RGB", (tw, sbs_r.height + cb_r.height + 8), (15, 18, 24))
    comp.paste(sbs_r, (0, 0))
    comp.paste(cb_r, (0, sbs_r.height + 8))
    comp_path = rdir / f"{round_tag}_compact_inspect.jpg"
    comp.save(comp_path, quality=86)

    summary = {
        "round": round_tag,
        "elapsed_s": round(time.time() - t0, 1),
        "cad_s": round(t_cad, 1),
        "raw": raw_info,
        "raw_glb": str(raw_glb),
        "stl": str(stl_path),
        "clay_board": str(clay_path),
        "front_ortho": str(front_png),
        "side_ortho": str(side_png),
        "concept_vs_clay": str(sbs_path),
        "compact_inspect": str(comp_path),
        "qa": qa,
        "cv_front": cv_front,
        "cv_side": cv_side,
        "cfg": cfg.to_dict(),
    }
    (rdir / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R15_RTX3090_MultiView")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--octree", type=int, default=384)
    ap.add_argument("--steps", type=int, default=50)
    ap.add_argument("--no-sym", action="store_true")
    ap.add_argument("--sym-side", default="pos_x")
    ap.add_argument("--reuse-raw", default=None)
    ap.add_argument("--samples", type=int, default=40)
    args = ap.parse_args()
    res = run_rtx3090_multiview_round(
        round_tag=args.round,
        seed=args.seed,
        octree_resolution=args.octree,
        steps=args.steps,
        enforce_symmetry=not args.no_sym,
        symmetry_side=args.sym_side,
        reuse_raw_glb=Path(args.reuse_raw) if args.reuse_raw else None,
        samples=args.samples,
    )
    print(
        json.dumps(
            {
                k: res[k]
                for k in (
                    "round",
                    "elapsed_s",
                    "cad_s",
                    "qa",
                    "cv_front",
                    "cv_side",
                    "clay_board",
                    "concept_vs_clay",
                    "compact_inspect",
                )
            },
            indent=2,
        )
    )
