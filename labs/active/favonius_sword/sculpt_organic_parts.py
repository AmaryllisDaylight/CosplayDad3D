#!/usr/bin/env python3
"""
Generate local RTX 3090 Hunyuan3D-2 organic hero sculpts for the Favonius Sword:
  1. Eagle Head Pommel (`eagle_hy3d_raw.glb` -> bilaterally Y-symmetrized watertight STL)
  2. 3D Sculpted Falcon Wing Cup (`wing_hy3d_raw.glb` -> canonicalized watertight STL)

Also extracts the canonical `AutoLabSession` blueprint for `concept_02_hilt_ortho_front.png`.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Dict

import cv2
import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.mesh_filters import bilateral_normal_mesh_filter
from cosplaydad.cad.parts.local_3d_sculpt import (
    Local3DSculptConfig,
    load_and_canonicalize_hy3d_mesh,
    run_local_hy3d_shape_raw,
)
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

DRIVE = find_drive_root()
LAB_DIR = DRIVE / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Favonius_Sword"
CONCEPT_DIR = LAB_DIR / "concepts"
ORGANIC_DIR = LAB_DIR / "organic_parts"
ORGANIC_DIR.mkdir(parents=True, exist_ok=True)
HILT_SESSION_DIR = LAB_DIR / "hilt_session"


def mirror_y_manifold(m: mf.Manifold) -> mf.Manifold:
    """Exact reflection across Y=0 plane preserving outward triangle winding."""
    mesh = m.to_mesh()
    v = np.array(mesh.vert_properties[:, :3], dtype=np.float32, copy=True)
    f = np.array(mesh.tri_verts, dtype=np.uint32, copy=True)
    v[:, 1] = -v[:, 1]
    f = f[:, [0, 2, 1]].copy()
    return mf.Manifold(mf.Mesh(vert_properties=np.ascontiguousarray(v), tri_verts=np.ascontiguousarray(f)))


def symmetrize_manifold_y(m: mf.Manifold, keep_side: str = "neg_y") -> mf.Manifold:
    """
    Enforce exact bilateral symmetry across the sword blade plane `Y = 0`!
    Because our front ortho concept shows the `-Y` face directly to the camera,
    `keep_side="neg_y"` keeps the camera-verified front sculpt (`Y <= 0`) and
    mirrors it identically to the back (`Y >= 0`) with zero seam!
    """
    bb = m.bounding_box()
    pad = 120.0
    dx = (bb[3] - bb[0]) + 2 * pad
    dy = (bb[4] - bb[1]) + 2 * pad
    dz = (bb[5] - bb[2]) + 2 * pad
    if keep_side == "neg_y":
        # Clip to Y <= +0.05 mm overlap so union welds cleanly without coplanar slivers
        half_box = mf.Manifold.cube([dx, dy, dz]).translate([bb[0] - pad, -dy + 0.05, bb[2] - pad])
    else:
        half_box = mf.Manifold.cube([dx, dy, dz]).translate([bb[0] - pad, -0.05, bb[2] - pad])
    half = m ^ half_box
    mir = mirror_y_manifold(half)
    welded = half + mir
    # Keep largest island in case tiny sliver detached at Y=0
    parts = welded.decompose()
    if len(parts) > 1:
        parts.sort(key=lambda p: p.volume(), reverse=True)
        welded = parts[0]
    return welded


def pick_best_front_yaw(raw_glb: Path, concept_png: Path, target_h: float) -> Tuple_res:
    """
    Compare silhouette IoU of `rot_z = 0°` vs `180°` (and ±90° just in case) against
    the 0-deg concept mask so the sculpted eagle/wing ALWAYS faces the exact right way (+X)!
    """
    bg = np.array([24, 27, 32], dtype=np.int16)
    im = np.asarray(open_rgb(concept_png))
    c_mask = (np.abs(im.astype(np.int16) - bg).max(axis=2) > 10).astype(np.uint8)
    cy, cx = np.where(c_mask > 0)
    c_crop = c_mask[cy.min() : cy.max() + 1, cx.min() : cx.max() + 1]
    c_norm = cv2.resize(c_crop, (256, 256), interpolation=cv2.INTER_NEAREST) > 0

    best_yaw = 180.0
    best_iou = -1.0
    best_m = None
    for yaw in (0.0, 90.0, 180.0, 270.0):
        m = load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=target_h, rot_x_deg=90.0, rot_z_deg=yaw)
        mesh = m.to_mesh()
        v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float32)
        f = np.asarray(mesh.tri_verts, dtype=np.int32)
        # Rasterize X-Z silhouette (+Z up, +X right)
        x0, x1 = float(v[:, 0].min()), float(v[:, 0].max())
        z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
        px = np.clip(((v[:, 0] - x0) / max(1e-5, x1 - x0) * 255.0).round().astype(np.int32), 0, 255)
        pz = np.clip(((z1 - v[:, 2]) / max(1e-5, z1 - z0) * 255.0).round().astype(np.int32), 0, 255)
        canvas = np.zeros((256, 256), dtype=np.uint8)
        tris = np.stack([px[f], pz[f]], axis=-1)
        for tri in tris:
            cv2.fillConvexPoly(canvas, tri, 1)
        m_bin = canvas > 0
        inter = float(np.logical_and(c_norm, m_bin).sum())
        union = float(np.logical_or(c_norm, m_bin).sum())
        iou = inter / max(1.0, union)
        print(f"    yaw={yaw:5.1f} deg -> XZ Silhouette IoU={iou:.4f}")
        if iou > best_iou:
            best_iou = iou
            best_yaw = yaw
            best_m = m
    return best_m, best_yaw, best_iou


def sculpt_part(name: str, concept_png: Path, target_h_mm: float, sym_y: bool = True, seed: int = 42) -> Dict:
    raw_glb = ORGANIC_DIR / f"{name}_hy3d_raw.glb"
    out_stl = ORGANIC_DIR / f"{name}_hy3d_clean.stl"

    if not raw_glb.is_file():
        print(f"\n[RTX 3090 Hunyuan3D-2] Sculpting {name} at octree=384 ...")
        cfg = Local3DSculptConfig(
            model_repo="tencent/Hunyuan3D-2",
            subfolder="hunyuan3d-dit-v2-0",
            num_inference_steps=50,
            guidance_scale=5.8,
            octree_resolution=384,
            num_chunks=20000,
            seed=seed,
            target_height_mm=target_h_mm,
        )
        t0 = time.time()
        res = run_local_hy3d_shape_raw(concept_png, raw_glb, side_img_path=None, cfg=cfg)
        print(f"  Generated {raw_glb.name} in {time.time() - t0:.1f}s -> {res}")
    else:
        print(f"\n[Cache] Reusing existing {raw_glb.name}")

    m, yaw, iou = pick_best_front_yaw(raw_glb, concept_png, target_h_mm)
    print(f"  Locked {name} yaw={yaw:.1f} deg (XZ IoU={iou:.4f})")

    if sym_y:
        m = symmetrize_manifold_y(m, keep_side="neg_y")
        print(f"  Applied exact bilateral Y=0 symmetry weld (tris={m.num_tri():,})")

    # Topology-preserving QEM decimation so assembled sword stays crisp & fast (<= 140k per hero organ!)
    max_tris = 120_000 if "eagle" in name else 150_000
    if m.num_tri() > max_tris:
        import pymeshlab

        mesh = m.to_mesh()
        ms = pymeshlab.MeshSet()
        ms.add_mesh(pymeshlab.Mesh(np.asarray(mesh.vert_properties[:, :3], dtype=np.float64), np.asarray(mesh.tri_verts, dtype=np.int32)), "src")
        ms.meshing_decimation_quadric_edge_collapse(
            targetfacenum=max_tris,
            preservenormal=True,
            preservetopology=True,
            planarquadric=True,
            qualitythr=0.5,
        )
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_duplicate_faces()
        ms.meshing_remove_null_faces()
        ms.meshing_repair_non_manifold_edges()
        ms.meshing_repair_non_manifold_vertices()
        cm = ms.current_mesh()
        m_dec = mf.Manifold(
            mf.Mesh(
                vert_properties=np.ascontiguousarray(cm.vertex_matrix(), dtype=np.float32),
                tri_verts=np.ascontiguousarray(cm.face_matrix(), dtype=np.uint32),
            )
        )
        if m_dec.status() == mf.Error.NoError and not m_dec.is_empty():
            m = m_dec
            print(f"  Decimated cleanly to {m.num_tri():,} tris (closed manifold)")

    # Gentle SIGGRAPH bilateral face-normal fairing to polish MC staircase while sharpening beak/feathers!
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.int32)
    w_mask = np.ones(len(v), dtype=np.float32)
    v_fair = bilateral_normal_mesh_filter(v, f, w_mask, normal_iters=2, vertex_iters=4, sigma_s_mm=0.85, sigma_n=0.22)
    m_fair = mf.Manifold(
        mf.Mesh(
            vert_properties=np.ascontiguousarray(v_fair, dtype=np.float32),
            tri_verts=np.ascontiguousarray(f, dtype=np.uint32),
        )
    )
    if m_fair.status() == mf.Error.NoError and not m_fair.is_empty():
        m = m_fair

    export_binary_stl_from_manifold(m, out_stl)
    qa = audit_prop_stl(out_stl)
    bb_m = m.bounding_box()
    sz = [round(float(bb_m[3] - bb_m[0]), 2), round(float(bb_m[4] - bb_m[1]), 2), round(float(bb_m[5] - bb_m[2]), 2)]
    print(f"  Exported {out_stl.name}: tris={qa['triangles']:,}, closed={qa['is_closed_manifold']}, islands={qa['islands']}, size={sz}")
    return {"name": name, "stl": str(out_stl), "raw_glb": str(raw_glb), "yaw_deg": yaw, "xz_iou": round(iou, 4), "size_mm": sz, "qa": qa}


def main() -> None:
    # 1. Initialize AutoLabSession blueprint for Hilt + Upper Ricasso (H = 390 mm real adult cosplay scale!)
    sess = AutoLabSession(
        session_dir=HILT_SESSION_DIR,
        asset_id="Favonius_Sword_Hilt",
        concept_img=CONCEPT_DIR / "concept_02_hilt_ortho_front.png",
        domain="organic",  # 2x2 full 360-deg clay audit (Front 0° | 3/4 Raking | Side 90° | Rear 3/4)
        target_height_mm=390.0,
    )
    bp = sess.extract_blueprint()
    print(f"Extracted Hilt Blueprint: H={bp.get('target_height_mm')} mm, aspect={bp.get('aspect_w_over_h')}")

    # 2. Sculpt Eagle Head Pommel (real-world height ~60 mm from scalloped base to crown tufts!)
    eagle_info = sculpt_part(
        "eagle_head",
        CONCEPT_DIR / "concept_03_eagle_head_clean.png",
        target_h_mm=60.0,
        sym_y=True,
        seed=42,
    )

    # 3. Sculpt 3D Falcon Wing Cup (real-world height ~152 mm from collar base to tallest feather tip!)
    wing_info = sculpt_part(
        "wing_cup",
        CONCEPT_DIR / "concept_04_wing_cup_clean.png",
        target_h_mm=152.0,
        sym_y=True,
        seed=77,
    )

    # 4. Render 2x2 studio matte-clay inspection sheet of BOTH organic components
    p_e_front = ORGANIC_DIR / "eagle_00_front.png"
    p_e_34 = ORGANIC_DIR / "eagle_01_34.png"
    p_w_front = ORGANIC_DIR / "wing_00_front.png"
    p_w_34 = ORGANIC_DIR / "wing_01_34.png"
    with acquire_blender_gpu_lock():
        render_stl(Path(eagle_info["stl"]), p_e_front, preset="weapon_clay", width=768, height=768, samples=32, azim_deg=0.0, elev_deg=0.0)
        render_stl(Path(eagle_info["stl"]), p_e_34, preset="weapon_clay", width=768, height=768, samples=32, azim_deg=42.0, elev_deg=14.0)
        render_stl(Path(wing_info["stl"]), p_w_front, preset="weapon_clay", width=768, height=768, samples=32, azim_deg=0.0, elev_deg=0.0)
        render_stl(Path(wing_info["stl"]), p_w_34, preset="weapon_clay", width=768, height=768, samples=32, azim_deg=38.0, elev_deg=16.0)

    sheet_p = ORGANIC_DIR / "organic_parts_audit_2x2.jpg"
    compose_grid_sheet(
        [
            (f"1. EAGLE HEAD 0° (IoU={eagle_info['xz_iou']:.3f})", open_rgb(p_e_front)),
            ("2. EAGLE HEAD 3/4 RAKING CLAY", open_rgb(p_e_34)),
            (f"3. FALCON WING 0° (IoU={wing_info['xz_iou']:.3f})", open_rgb(p_w_front)),
            ("4. FALCON WING 3/4 RAKING CLAY", open_rgb(p_w_34)),
        ],
        sheet_p,
        cols=2,
        tile_size=(620, 620),
        title="Favonius Sword — RTX 3090 Hunyuan3D-2 Organic Sculpt Audit (Y-Symmetrized)",
    )
    (ORGANIC_DIR / "organic_parts_meta.json").write_text(json.dumps({"eagle": eagle_info, "wing": wing_info}, indent=2), encoding="utf-8")
    print("\nSaved organic audit sheet:", sheet_p)


if __name__ == "__main__":
    main()
