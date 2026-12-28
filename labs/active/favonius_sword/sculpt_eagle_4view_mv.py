#!/usr/bin/env python3
"""
Local RTX 3090 4-View Hunyuan3D-2mv Sculptor for the Favonius Eagle Head Pommel (`$0`, ZERO Tripo!)
====================================================================================================
Feeds ALL FOUR matched orthogonal views into `tencent/Hunyuan3D-2mv` (`hunyuan3d-dit-v2-mv`):
  - `front` : dead-on beak face (`concept_05_eagle_beak_front.jpg`)
  - `left`  : eagle's left profile, beak pointing left (flipped `concept_03_eagle_head_clean.png`)
  - `back`  : dead-on smooth sculpted nape (`concept_06_eagle_nape_back.jpg`)
  - `right` : eagle's right profile, beak pointing right (`concept_03_eagle_head_clean.png`)

Then canonicalizes into `@CosplayDad3D` sword coordinates (`+X` beak, `+Z` up, `Y=0` symmetry plane),
enforces exact bilateral `Y=0` symmetry, decimates cleanly to 120k closed manifold tris, applies gentle
bilateral normal polish, docks onto our pure-CAD lathe bolster, and renders the unobstructed 6-angle
360° brutal macro matte-clay inspection sheet!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, Tuple

import cv2
import manifold3d as mf
import numpy as np
import pymeshlab
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_favonius_sword as bfs

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.mesh_filters import bilateral_normal_mesh_filter
from cosplaydad.cad.parts.local_3d_sculpt import (
    _HY3D_WORKER_SCRIPT,
    find_hy3d_python,
    load_and_canonicalize_hy3d_mesh,
    prepare_clean_rgba_concept,
)
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root

DRIVE = find_drive_root()
LAB_DIR = DRIVE / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Favonius_Sword"
CONCEPT_DIR = LAB_DIR / "concepts"
ORGANIC_DIR = LAB_DIR / "organic_parts"
AUDIT_DIR = LAB_DIR / "full_sword" / "mechanical_audit"
ORGANIC_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)


def mirror_y_manifold(m: mf.Manifold) -> mf.Manifold:
    mesh = m.to_mesh()
    v = np.array(mesh.vert_properties[:, :3], dtype=np.float32, copy=True)
    f = np.array(mesh.tri_verts, dtype=np.uint32, copy=True)
    v[:, 1] = -v[:, 1]
    f = f[:, [0, 2, 1]].copy()
    return mf.Manifold(mf.Mesh(vert_properties=np.ascontiguousarray(v), tri_verts=np.ascontiguousarray(f)))


def symmetrize_y(m: mf.Manifold) -> mf.Manifold:
    bb = m.bounding_box()
    pad = 120.0
    dx = (bb[3] - bb[0]) + 2 * pad
    dy = (bb[4] - bb[1]) + 2 * pad
    dz = (bb[5] - bb[2]) + 2 * pad
    half_box = mf.Manifold.cube([dx, dy, dz]).translate([bb[0] - pad, -dy + 0.05, bb[2] - pad])
    half = m ^ half_box
    welded = half + mirror_y_manifold(half)
    parts = welded.decompose()
    if len(parts) > 1:
        parts.sort(key=lambda p: p.volume(), reverse=True)
        welded = parts[0]
    return welded


def _raster_iou(m: mf.Manifold, concept_png: Path, plane: str = "xz") -> float:
    bg = np.array([24, 27, 32], dtype=np.int16)
    im = np.asarray(open_rgb(concept_png))
    c_mask = (np.abs(im.astype(np.int16) - bg).max(axis=2) > 12).astype(np.uint8)
    cy, cx = np.where(c_mask > 0)
    c_crop = c_mask[cy.min() : cy.max() + 1, cx.min() : cx.max() + 1]
    c_norm = cv2.resize(c_crop, (256, 256), interpolation=cv2.INTER_NEAREST) > 0

    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float32)
    f = np.asarray(mesh.tri_verts, dtype=np.int32)
    u = v[:, 0] if plane == "xz" else v[:, 1]
    w = v[:, 2]
    u0, u1 = float(u.min()), float(u.max())
    w0, w1 = float(w.min()), float(w.max())
    pu = np.clip(((u - u0) / max(1e-5, u1 - u0) * 255.0).round().astype(np.int32), 0, 255)
    pw = np.clip(((w1 - w) / max(1e-5, w1 - w0) * 255.0).round().astype(np.int32), 0, 255)
    canvas = np.zeros((256, 256), dtype=np.uint8)
    tris = np.stack([pu[f], pw[f]], axis=-1)
    for tri in tris:
        cv2.fillConvexPoly(canvas, tri, 1)
    m_bin = canvas > 0
    return float(np.logical_and(c_norm, m_bin).sum()) / max(1.0, float(np.logical_or(c_norm, m_bin).sum()))


def run_4view_hy3d(raw_glb: Path, seed: int = 42) -> Dict:
    py_exe = find_hy3d_python()
    front_src = CONCEPT_DIR / "concept_05_eagle_beak_front.jpg"
    back_src = CONCEPT_DIR / "concept_06_eagle_nape_back.jpg"
    side_src = CONCEPT_DIR / "concept_03_eagle_head_clean.png"

    with tempfile.TemporaryDirectory(prefix="cd3d_hy3d4v_") as td:
        tdir = Path(td)
        v_front = prepare_clean_rgba_concept(front_src, tdir / "front.png", flip_horizontal=False)
        v_back = prepare_clean_rgba_concept(back_src, tdir / "back.png", flip_horizontal=False)
        # In MVImageProcessorV2: right = beak pointing RIGHT (unflipped side_src); left = beak pointing LEFT (flipped!)
        v_right = prepare_clean_rgba_concept(side_src, tdir / "right.png", flip_horizontal=False)
        v_left = prepare_clean_rgba_concept(side_src, tdir / "left.png", flip_horizontal=True)

        # Save 2x2 verification of exact RGBA inputs fed to Hunyuan3D-2mv
        compose_grid_sheet(
            [
                ("FRONT (0° Beak)", open_rgb(v_front)),
                ("RIGHT (Beak -> Right)", open_rgb(v_right)),
                ("BACK (180° Smooth Nape)", open_rgb(v_back)),
                ("LEFT (Beak -> Left)", open_rgb(v_left)),
            ],
            ORGANIC_DIR / "eagle_4view_inputs_check.jpg",
            cols=2,
            tile_size=(480, 480),
            title="Hunyuan3D-2mv 4-View Conditioning Inputs (Favonius Eagle Pommel)",
        )

        worker_py = tdir / "worker.py"
        worker_py.write_text(_HY3D_WORKER_SCRIPT, encoding="utf-8")
        payload = {
            "model_repo": "tencent/Hunyuan3D-2mv",
            "subfolder": "hunyuan3d-dit-v2-mv",
            "views": {
                "front": str(v_front),
                "left": str(v_left),
                "back": str(v_back),
                "right": str(v_right),
            },
            "num_inference_steps": 55,
            "guidance_scale": 5.8,
            "octree_resolution": 384,
            "num_chunks": 20000,
            "seed": seed,
            "out_raw_mesh": str(raw_glb),
        }
        print("[RTX 3090 Hunyuan3D-2mv] Running 4-view (front+left+back+right) at octree=384...")
        with acquire_blender_gpu_lock():
            res = subprocess.run([str(py_exe), str(worker_py), json.dumps(payload)], capture_output=True, text=True, timeout=900)
        if res.returncode != 0:
            raise RuntimeError(f"Hunyuan3D-2mv failed (rc={res.returncode}):\nSTDOUT:\n{res.stdout[-1500:]}\nSTDERR:\n{res.stderr[-2500:]}")
        lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip().startswith("{")]
        return json.loads(lines[-1]) if lines else {"ok": True}


def main() -> None:
    raw_glb = ORGANIC_DIR / "eagle_head_4view_mv_raw.glb"
    out_stl = ORGANIC_DIR / "eagle_head_4view_mv_clean.stl"

    if not raw_glb.is_file():
        t0 = time.time()
        res = run_4view_hy3d(raw_glb, seed=42)
        print(f"  Generated {raw_glb.name} in {time.time()-t0:.1f}s -> {res}")
    else:
        print(f"  Reusing cached {raw_glb.name}")

    # Pick exact yaw so beak points +X (matching concept_03_eagle_head_clean.png in XZ plane AND concept_05 in YZ plane!)
    side_png = CONCEPT_DIR / "concept_03_eagle_head_clean.png"
    front_png = CONCEPT_DIR / "concept_05_eagle_beak_front.jpg"
    best_m, best_yaw, best_score = None, 0.0, -1.0
    for yaw in (0.0, 90.0, 180.0, 270.0):
        m = load_and_canonicalize_hy3d_mesh(raw_glb, target_height_mm=60.0, rot_x_deg=90.0, rot_z_deg=yaw)
        iou_side = _raster_iou(m, side_png, plane="xz")
        iou_front = _raster_iou(m, front_png, plane="yz")
        # Also verify beak (+X side) extends farther right than back crown at mid-height? Side IoU distinguishes +X vs -X cleanly!
        score = 0.65 * iou_side + 0.35 * iou_front
        print(f"    yaw={yaw:5.1f} deg -> Side(XZ) IoU={iou_side:.4f} | Front(YZ) IoU={iou_front:.4f} | Comb={score:.4f}")
        if score > best_score:
            best_score, best_yaw, best_m = score, yaw, m

    print(f"  Locked 4-view eagle yaw={best_yaw:.1f} deg (Combined IoU={best_score:.4f})")
    m = symmetrize_y(best_m)

    # Clean topology-preserving decimation to 120k tris + gentle bilateral polish (NO spiky sharpening!)
    if m.num_tri() > 120_000:
        mesh = m.to_mesh()
        ms = pymeshlab.MeshSet()
        ms.add_mesh(pymeshlab.Mesh(np.asarray(mesh.vert_properties[:, :3], dtype=np.float64), np.asarray(mesh.tri_verts, dtype=np.int32)), "src")
        ms.meshing_decimation_quadric_edge_collapse(targetfacenum=120_000, preservenormal=True, preservetopology=True, planarquadric=True, qualitythr=0.5)
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_duplicate_faces()
        ms.meshing_remove_null_faces()
        ms.meshing_repair_non_manifold_edges()
        ms.meshing_repair_non_manifold_vertices()
        cm = ms.current_mesh()
        m_dec = mf.Manifold(mf.Mesh(vert_properties=np.ascontiguousarray(cm.vertex_matrix(), dtype=np.float32), tri_verts=np.ascontiguousarray(cm.face_matrix(), dtype=np.uint32)))
        if m_dec.status() == mf.Error.NoError and not m_dec.is_empty():
            m = m_dec

    # Gentle bilateral normal fairing (silky smooth clay, preserves sharp brow/beak/scallops!)
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.int32)
    v_f = bilateral_normal_mesh_filter(v, f, np.ones(len(v), dtype=np.float32), normal_iters=2, vertex_iters=4, sigma_s_mm=0.95, sigma_n=0.22)
    m_f = mf.Manifold(mf.Mesh(vert_properties=np.ascontiguousarray(v_f, dtype=np.float32), tri_verts=np.ascontiguousarray(f, dtype=np.uint32)))
    if m_f.status() == mf.Error.NoError and not m_f.is_empty():
        m = m_f

    export_binary_stl_from_manifold(m, out_stl)
    qa = audit_prop_stl(out_stl)
    bb = m.bounding_box()
    sz = [round(float(bb[3]-bb[0]), 2), round(float(bb[4]-bb[1]), 2), round(float(bb[5]-bb[2]), 2)]
    print(f"  Exported {out_stl.name}: size={sz} mm, tris={qa['triangles']:,}, closed={qa['is_closed_manifold']}, isl={qa['islands']}")

    # Dock onto pure-CAD bolster (Z_hilt >= 270) and render UNOBSTRUCTED 6-ANGLE BRUTAL MACRO AUDIT!
    # Center the bottom cylindrical neck (lowest 25% of eagle Z) precisely on X=0, Y=0 so it mates flush onto Ø45.6 chalice!
    mv = m.to_mesh()
    pts = np.asarray(mv.vert_properties[:, :3], dtype=np.float64)
    z0, z1 = float(pts[:, 2].min()), float(pts[:, 2].max())
    neck_pts = pts[pts[:, 2] <= z0 + 0.22 * (z1 - z0)]
    neck_cx = 0.5 * (float(neck_pts[:, 0].min()) + float(neck_pts[:, 0].max()))
    neck_rx = 0.5 * (float(neck_pts[:, 0].max()) - float(neck_pts[:, 0].min()))
    neck_ry = 0.5 * (float(neck_pts[:, 1].max()) - float(neck_pts[:, 1].min()))
    print(f"  Measured eagle neck base: cx={neck_cx:.2f}, rx={neck_rx:.2f} mm, ry={neck_ry:.2f} mm (bolster chalice R=23.0 mm)")

    # Scale gently if needed so neck base mates flush onto bolster chalice (R=22.5..23.5 mm!)
    sc_y = 22.8 / max(10.0, neck_ry)
    sc_xz = 60.5 / max(10.0, z1 - z0)
    # Keep proportional or very mild Y calibration (clamped within [0.88, 1.12] so zero distortion!)
    sc_y = float(np.clip(sc_y, sc_xz * 0.88, sc_xz * 1.12))
    eagle_docked = m.translate([-neck_cx, 0.0, -z0]).scale([sc_xz, sc_y, sc_xz]).translate([0.0, 0.0, 331.0])

    cfg = bfs.get_config("R05")
    bolster = bfs.build_grip_and_bolster(cfg)
    eb = eagle_docked + bolster
    bbe = eb.bounding_box()
    clip = mf.Manifold.cube([bbe[3]-bbe[0]+40, bbe[4]-bbe[1]+40, bbe[5]-270.0+20]).translate([bbe[0]-20, bbe[1]-20, 270.0])
    eb_clip = eb ^ clip
    eb_stl = AUDIT_DIR / "eagle_4view_mv_bolster_audit.stl"
    export_binary_stl_from_manifold(eb_clip, eb_stl)

    views = [
        ("1. FRONT PROFILE 0° (Raking)",     0.0,   6.0),
        ("2. FRONT-BEAK 3/4 (45°)",         45.0,  12.0),
        ("3. DEAD-ON BEAK FACE (90°)",      90.0,   6.0),
        ("4. REAR-NAPE 3/4 (-135°)",      -135.0,  14.0),
        ("5. DEAD-BACK NAPE (-90°)",       -90.0,   8.0),
        ("6. TOP-DOWN CROWN (45°, El=62°)", 45.0,  62.0),
    ]
    tiles = []
    with acquire_blender_gpu_lock():
        for idx, (lbl, az, el) in enumerate(views):
            out_p = AUDIT_DIR / f"eagle_4v_macro_{idx:02d}.png"
            render_stl(eb_stl, out_p, preset="weapon_clay", width=800, height=800, samples=36, azim_deg=az, elev_deg=el)
            tiles.append((lbl, open_rgb(out_p)))

    sheet_p = AUDIT_DIR / "Eagle_Pommel_4View_MV_Audit_6view.jpg"
    compose_grid_sheet(
        tiles,
        sheet_p,
        cols=3,
        tile_size=(580, 580),
        title="BRUTAL 360° AUDIT — Local RTX 3090 4-View Hunyuan3D-2mv Eagle Pommel ($0, Zero Tripo)",
    )
    meta = {
        "out_stl": str(out_stl),
        "yaw_deg": best_yaw,
        "size_mm": sz,
        "neck_cx_mm": round(neck_cx, 2),
        "neck_rx_mm": round(neck_rx, 2),
        "neck_ry_mm": round(neck_ry, 2),
        "dock_scale_xz": round(sc_xz, 4),
        "dock_scale_y": round(sc_y, 4),
        "audit_sheet": str(sheet_p),
    }
    (ORGANIC_DIR / "eagle_4view_mv_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("\nSaved 4-View Brutal 6-Angle Audit:", sheet_p)


if __name__ == "__main__":
    main()
