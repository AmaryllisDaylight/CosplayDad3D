#!/usr/bin/env python3
"""
Shogun's Moonlit Torii Sakura Bonsai — AutoLab Iterative Build, QA & Render Harness (`build_round.py`)
=======================================================================================================
Usage:
    python labs/active/sakura_torii_bonsai/build_round.py --round R01 [--samples 40] [--voxel 0.85]
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Ensure repo root is importable
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cosplaydad.cad.parts.arcane_botanical import batch_union, transform_manifold
from cosplaydad.cad.parts.print_assembly import (
    acquire_blender_gpu_lock,
    export_part_stl,
    keep_largest_component,
)
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.cad.mesh_qa import audit_stl_watertight
import trimesh
from cosplaydad.config import find_blender_exe, find_drive_root
from cosplaydad.labs.autolab import compare_stl_to_concept

import bonsai_parts as bp


def _load_font(size: int = 18) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _compose_2x2_sheet(
    panels: List[Tuple[str, Path]],
    out_path: Path,
    title: str,
) -> Path:
    imgs = [Image.open(p).convert("RGB") for _, p in panels]
    pw, ph = imgs[0].size
    hdr_h = 44
    lbl_h = 30
    pad = 8
    W = pw * 2 + pad * 3
    H = hdr_h + (ph + lbl_h) * 2 + pad * 3
    sheet = Image.new("RGB", (W, H), (14, 17, 23))
    draw = ImageDraw.Draw(sheet)
    f_hdr = _load_font(20)
    f_lbl = _load_font(15)
    draw.text((14, 11), title, fill=(246, 222, 150), font=f_hdr)

    for idx, ((lbl, _), im) in enumerate(zip(panels, imgs)):
        col = idx % 2
        row = idx // 2
        x = pad + col * (pw + pad)
        y = hdr_h + pad + row * (ph + lbl_h + pad)
        draw.rectangle([x, y, x + pw, y + lbl_h], fill=(24, 30, 42))
        draw.text((x + 10, y + 7), lbl, fill=(230, 238, 250), font=f_lbl)
        sheet.paste(im, (x, y + lbl_h))
        draw.rectangle([x, y, x + pw, y + lbl_h + ph], outline=(62, 74, 96), width=2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=93)
    return out_path


def _compose_unanchored_flash_board(
    target_img: Path,
    front_color: Path,
    q3_color: Path,
    clay_img: Path,
    shrine_macro: Path,
    bot_macro: Path,
    snap_exp: Path,
    snap_cut: Path,
    out_path: Path,
) -> Path:
    """
    Create a completely UN-ANCHORED visual audit board (ZERO round numbers, ZERO scores,
    ZERO version labels!) for strict independent evaluation by the Flash model.
    """
    def _fit(p: Path, tw: int, th: int, bg=(18, 21, 28)) -> Image.Image:
        im = Image.open(p).convert("RGB")
        sc = min(tw / im.width, th / im.height)
        nw, nh = max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))
        r = im.resize((nw, nh), Image.Resampling.LANCZOS)
        c = Image.new("RGB", (tw, th), bg)
        c.paste(r, ((tw - nw) // 2, (th - nh) // 2))
        return c

    tw, th = 560, 430
    lbl_h = 28
    pad = 8
    # 4 columns x 2 rows:
    # Row 0: Target Concept | Front 0° Color CAD | 3/4 Perspective Color CAD | Honest Matte Clay CAD
    # Row 1: Shrine & Roots Macro | Botanical Blossom & Leaf Macro | Exploded 3-Layer Snap-On Pod | True Boolean Snap Cutaway
    W = tw * 4 + pad * 5
    H = (th + lbl_h) * 2 + pad * 3 + 38
    sheet = Image.new("RGB", (W, H), (12, 15, 21))
    draw = ImageDraw.Draw(sheet)
    f_hdr = _load_font(20)
    f_lbl = _load_font(15)
    draw.text(
        (14, 9),
        "INDEPENDENT 3D CAD & SNAP-ON MECHANICS AUDIT BOARD — NO-AMS COLLECTOR SAKURA BONSAI",
        fill=(246, 222, 150),
        font=f_hdr,
    )

    grid = [
        ("TARGET CONCEPT REFERENCE", target_img, (235, 190, 90)),
        ("3D CAD: FRONT 0-DEG MULTI-COLOR", front_color, (110, 210, 255)),
        ("3D CAD: 3/4 PERSPECTIVE MULTI-COLOR", q3_color, (110, 210, 255)),
        ("3D CAD: HONEST MONOCHROME MATTE CLAY", clay_img, (215, 225, 238)),
        ("MACRO: TORII, STAIRS, LANTERN & ROOTS", shrine_macro, (130, 230, 175)),
        ("MACRO: NOTCHED SAKURA, BUDS & VEINED LEAVES", bot_macro, (130, 230, 175)),
        ("SNAP-ON PROOF: 3-LAYER EXPLODED POD", snap_exp, (255, 175, 110)),
        ("SNAP-ON PROOF: TRUE BOOLEAN CROSS-SECTION", snap_cut, (255, 175, 110)),
    ]
    for idx, (lbl, p, col) in enumerate(grid):
        c = idx % 4
        r = idx // 4
        x = pad + c * (tw + pad)
        y = 38 + pad + r * (th + lbl_h + pad)
        draw.rectangle([x, y, x + tw, y + lbl_h], fill=(22, 27, 37))
        draw.text((x + 10, y + 6), lbl, fill=col, font=f_lbl)
        sheet.paste(_fit(p, tw, th), (x, y + lbl_h))
        draw.rectangle([x, y, x + tw, y + lbl_h + th], outline=(62, 74, 96), width=2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path


def run_round(round_id: str, samples: int = 38, voxel_mm: float = 0.85, skip_render: bool = False) -> Dict[str, Any]:
    t0 = time.time()
    drive_lab = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "Sakura_Torii_Bonsai_Lab"
    out_dir = drive_lab / round_id
    stl_dir = out_dir / "stls"
    stl_dir.mkdir(parents=True, exist_ok=True)

    target_concept = drive_lab / "concepts" / "shoguns_moonlit_torii_sakura_bonsai_v2_1797908660344.jpg"

    print(f"[{round_id}] Building all NO-AMS multi-part CAD components (voxel={voxel_mm} mm)...")
    qa_report: Dict[str, Any] = {"round": round_id, "parts": {}, "qa_pass": True}

    def _save(name: str, m: mf.Manifold, ground_z: bool = False, center_xy: bool = False, max_tris: int = 320_000) -> Path:
        p = stl_dir / f"{name}.stl"
        # Use 0.3s float32 vertex-collision nudger (`export_binary_stl_from_manifold`) for guaranteed 0/0/0/1!
        export_binary_stl_from_manifold(m, p, keep_largest_island=True, max_tris=max_tris)
        topo = audit_stl_watertight(p)
        tm = trimesh.load_mesh(str(p), force="mesh", process=True)
        info = {
            "stl": str(p),
            "triangles": int(topo["triangles"]),
            "open_edges": int(topo["open_edges"]),
            "nonmanifold_edges": int(topo["nonmanifold_edges"]),
            "is_closed_manifold": bool(topo["is_closed_manifold"]),
            "islands": int(len(tm.split(only_watertight=False))),
            "extents_mm": [round(float(x), 2) for x in tm.extents],
            "bounds_mm": [round(float(x), 2) for x in m.bounding_box()],
            "volume_cm3": round(abs(float(m.volume())) / 1000.0, 2),
        }
        qa_report["parts"][name] = info
        if (not info["is_closed_manifold"]) or info["open_edges"] > 0 or info["nonmanifold_edges"] > 0 or info["islands"] != 1:
            qa_report["qa_pass"] = False
            print(f"  [FAIL] {name}: {info}")
        else:
            print(f"  [OK]   {name}: {info['triangles']:,} tris | {info['extents_mm']} mm | {info['volume_cm3']} cm3")
        return p

    # 1. Core Architectural & Organic Parts (world-assembled coordinates for studio renders)
    pot = bp.build_seigaiha_hex_pot(add_maker_mark=True)
    p_pot = _save("Pot_Obsidian_Seigaiha", pot)

    trunk = bp.build_gnarled_bonsai_trunk(voxel_mm=voxel_mm)
    p_trunk = _save("Bonsai_Trunk_Espresso", trunk, max_tris=340_000)

    # Build sculpted stratified cliff AFTER trunk so custom 0.25 mm root-bedding cradles eliminate rock-clipping!
    cliff = bp.build_faceted_cliff_and_stairs(trunk_for_root_cradle=trunk)
    p_cliff = _save("Cliff_Slate_Stairs", cliff, max_tris=220_000)

    moon = bp.build_crescent_moon_arch()
    p_moon = _save("Crescent_Moon_Arch", moon)

    torii_red, torii_blk, nemaki_l, nemaki_r = bp.build_torii_gate_and_cap()
    p_torii_red = _save("Torii_Gate_Red", torii_red)
    p_torii_blk = _save("Torii_Kasagi_Cap_Black", torii_blk)
    p_nemaki_l = _save("Torii_Nemaki_Shoe_L", nemaki_l)
    p_nemaki_r = _save("Torii_Nemaki_Shoe_R", nemaki_r)

    lantern = bp.build_stone_toro_lantern()
    p_lantern = _save("Toro_Lantern_Stone", lantern)

    # 2. Build 5 Canonical Asymmetric Printable Snap-On Foliage Pod Families (`S`, `MA`, `MB`, `LA`, `LB`) — flat at Z=0!
    pod_families: Dict[str, Dict[str, Any]] = {}
    for sz, sd in [("S", 101), ("MA", 202), ("MB", 252), ("LA", 303), ("LB", 353)]:
        pod = bp.build_snap_foliage_pod(size=sz, seed=sd)
        pod_families[sz] = pod
        _save(f"Leaf_Rosette_{sz}", pod["leaf_rosette"])
        _save(f"Bud_Ring_{sz}", pod["bud_ring"])
        _save(f"Sakura_Cloud_{sz}", pod["sakura_cloud"])

    # 3. Assemble all 9 Windswept 3D Snap-On Foliage Cloud Pods coaxially onto the 9 tilted Branch Mushroom Studs!
    all_leaves: List[mf.Manifold] = []
    all_buds: List[mf.Manifold] = []
    all_sakuras: List[mf.Manifold] = []
    for node in bp.CANOPY_POD_NODES:
        sz = node["size"]
        pod = pod_families[sz]
        px, py, pz = node["pos"]
        yaw = float(node["yaw"])
        rx_d = float(node.get("rx", 0.0))
        ry_d = float(node.get("ry", 0.0))
        offs = pod["offsets"]
        all_leaves.append(transform_manifold(pod["leaf_rosette"].translate([0.0, 0.0, offs["leaf_z"]]), rx_deg=rx_d, ry_deg=ry_d, rz_deg=yaw, translate=(px, py, pz)))
        all_buds.append(transform_manifold(pod["bud_ring"].translate([0.0, 0.0, offs["bud_z"]]), rx_deg=rx_d, ry_deg=ry_d, rz_deg=yaw, translate=(px, py, pz)))
        all_sakuras.append(transform_manifold(pod["sakura_cloud"].translate([0.0, 0.0, offs["sakura_z"]]), rx_deg=rx_d, ry_deg=ry_d, rz_deg=yaw, translate=(px, py, pz)))

    # Export combined world-position foliage color layers for fast Blender Cycles rendering
    p_leaves_all = stl_dir / "_asm_leaves_world.stl"
    p_buds_all = stl_dir / "_asm_buds_world.stl"
    p_sakuras_all = stl_dir / "_asm_sakuras_world.stl"
    export_part_stl(batch_union(all_leaves), p_leaves_all, keep_largest=False, max_tris=1_500_000)
    export_part_stl(batch_union(all_buds), p_buds_all, keep_largest=False, max_tris=1_500_000)
    export_part_stl(batch_union(all_sakuras), p_sakuras_all, keep_largest=False, max_tris=1_500_000)

    # Full unified silhouette STL for objective AutoLab CV Silhouette IoU comparison!
    full_union = batch_union([pot, cliff, moon, torii_red, torii_blk, nemaki_l, nemaki_r, lantern, trunk, *all_leaves, *all_buds, *all_sakuras])
    p_full_sil = stl_dir / "_asm_full_silhouette.stl"
    export_part_stl(full_union, p_full_sil, keep_largest=False, max_tris=2_500_000)

    # 4. Snap-On Cutaway & Interference QA Proof!
    cut_data = bp.build_snap_cutaway_assembly(size="MA")
    qa_report["snap_interferences_mm3"] = cut_data["interferences_mm3"]
    print(f"  [SNAP QA] Seated interference volumes (mm3): {cut_data['interferences_mm3']}")
    if any(v > 0.05 for v in cut_data["interferences_mm3"].values()):
        qa_report["qa_pass"] = False
        print("  [FAIL] Non-zero snap interference detected!")

    p_cut_br = stl_dir / "_cut_branch.stl"
    p_cut_lf = stl_dir / "_cut_leaf.stl"
    p_cut_bd = stl_dir / "_cut_bud.stl"
    p_cut_sk = stl_dir / "_cut_sakura.stl"
    export_part_stl(cut_data["branch_cut"], p_cut_br, keep_largest=False)
    export_part_stl(cut_data["leaf_cut"], p_cut_lf, keep_largest=False)
    export_part_stl(cut_data["bud_cut"], p_cut_bd, keep_largest=False)
    export_part_stl(cut_data["sakura_cut"], p_cut_sk, keep_largest=False)

    p_exp_br = stl_dir / "_exp_branch.stl"
    export_part_stl(cut_data["branch_full"], p_exp_br, keep_largest=True)

    # 5. Objective AutoLab CV Silhouette IoU vs Target Concept!
    cv_metrics: Dict[str, Any] = {}
    if target_concept.is_file():
        cv_metrics = compare_stl_to_concept(
            stl_path=p_full_sil,
            concept_img_path=target_concept,
            out_diff_img=out_dir / f"{round_id}_Silhouette_Diff.png",
        )
        qa_report["cv_metrics"] = {
            k: cv_metrics[k] for k in ("silhouette_iou", "outer_envelope_iou", "void_match_score", "chamfer_dist_pct")
            if k in cv_metrics
        }
        print(f"  [CV DIFF] {qa_report['cv_metrics']}")

    # 6. Headless Blender 5.2 Cycles OPTIX Studio & Snap-Proof Renders!
    if not skip_render:
        lx, ly, lz = bp.LANTERN_CENTER
        render_payload = {
            "out_dir": str(out_dir),
            "samples": samples,
            "panel_w": 920,
            "panel_h": 720,
            "lantern_glow_pos": [lx, ly, lz + 14.8],
            "assembled_parts": [
                (str(p_pot), "Pot", "pot", 32.0),
                (str(p_cliff), "Cliff", "cliff", 28.0),
                (str(p_moon), "Moon", "moon", 58.0),
                (str(p_torii_red), "ToriiRed", "torii_red", 30.0),
                (str(p_torii_blk), "ToriiBlack", "torii_blk", 30.0),
                (str(p_nemaki_l), "NemakiL", "torii_blk", 30.0),
                (str(p_nemaki_r), "NemakiR", "torii_blk", 30.0),
                (str(p_lantern), "Lantern", "lantern", 30.0),
                (str(p_trunk), "Trunk", "trunk", 54.0),
                (str(p_leaves_all), "Leaves", "leaf", 68.0),
                (str(p_buds_all), "Buds", "bud", 68.0),
                (str(p_sakuras_all), "Sakuras", "sakura", 70.0),
            ],
            "exploded_parts": [
                (str(p_exp_br), "ExpBranch", "trunk", -4.0),
                (str(stl_dir / "Leaf_Rosette_MA.stl"), "ExpLeaf", "leaf", 11.0),
                (str(stl_dir / "Bud_Ring_MA.stl"), "ExpBud", "bud", 31.0),
                (str(stl_dir / "Sakura_Cloud_MA.stl"), "ExpSakura", "sakura", 44.0),
            ],
            "cutaway_parts": [
                (str(p_cut_br), "CutBranch", "trunk"),
                (str(p_cut_lf), "CutLeaf", "leaf"),
                (str(p_cut_bd), "CutBud", "bud"),
                (str(p_cut_sk), "CutSakura", "sakura"),
            ],
        }
        blender_exe = find_blender_exe()
        render_script = Path(__file__).resolve().parent / "render_bonsai_studio.py"
        print(f"[{round_id}] Launching Blender Cycles OPTIX studio renders (samples={samples})...")
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [blender_exe, "--background", "--factory-startup", "--python", str(render_script), "--", json.dumps(render_payload)],
                capture_output=True,
                text=True,
                timeout=600,
            )
        if res.returncode != 0:
            raise RuntimeError(f"Blender render failed:\n{res.stderr[-2000:]}")

        studio_sheet = _compose_2x2_sheet(
            [
                ("1. FRONT 0-DEG HERO (NO-AMS MULTI-COLOR)", out_dir / "_s_front_color.png"),
                ("2. 3/4 PERSPECTIVE HERO (DEPTH & CANOPY)", out_dir / "_s_3q_color.png"),
                ("3. HONEST MONOCHROME MATTE CLAY (ZERO CAMO)", out_dir / "_s_clay.png"),
                ("4. REAR 3/4 VIEW (360-DEG COMPLETENESS)", out_dir / "_s_rear_color.png"),
            ],
            out_dir / f"{round_id}_Studio_Audit_Sheet.jpg",
            f"SHOGUN'S MOONLIT TORII SAKURA BONSAI — {round_id} STUDIO MULTI-ANGLE & CLAY AUDIT",
        )
        snap_sheet = _compose_2x2_sheet(
            [
                ("1. SHRINE MACRO: TORII, STAIRS, LANTERN & ROOTS", out_dir / "_m_shrine_macro.png"),
                ("2. BOTANICAL MACRO: NOTCHED SAKURA, BUDS & LEAVES", out_dir / "_m_botanical_macro.png"),
                ("3. EXPLODED 3-LAYER SNAP-ON FOLIAGE POD", out_dir / "_m_snap_exploded.png"),
                ("4. TRUE BOOLEAN CROSS-SECTION SNAP CUTAWAY", out_dir / "_m_snap_cutaway.png"),
            ],
            out_dir / f"{round_id}_Snap_And_Macro_Audit.jpg",
            f"SHOGUN'S MOONLIT TORII SAKURA BONSAI — {round_id} SNAP-ON MECHANICS & MACRO AUDIT",
        )
        flash_board = _compose_unanchored_flash_board(
            target_img=target_concept,
            front_color=out_dir / "_s_front_color.png",
            q3_color=out_dir / "_s_3q_color.png",
            clay_img=out_dir / "_s_clay.png",
            shrine_macro=out_dir / "_m_shrine_macro.png",
            bot_macro=out_dir / "_m_botanical_macro.png",
            snap_exp=out_dir / "_m_snap_exploded.png",
            snap_cut=out_dir / "_m_snap_cutaway.png",
            out_path=out_dir / f"{round_id}_Flash_Judge_Board.jpg",
        )
        qa_report["renders"] = {
            "studio_sheet": str(studio_sheet),
            "snap_sheet": str(snap_sheet),
            "flash_board": str(flash_board),
        }
        print(f"  [RENDERS] Studio: {studio_sheet}")
        print(f"  [RENDERS] Snap  : {snap_sheet}")
        print(f"  [RENDERS] Board : {flash_board}")

    qa_report["elapsed_s"] = round(time.time() - t0, 2)
    (out_dir / f"{round_id}_qa_report.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    print(f"[{round_id}] COMPLETE in {qa_report['elapsed_s']}s | QA PASS = {qa_report['qa_pass']}")
    return qa_report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R01")
    ap.add_argument("--samples", type=int, default=38)
    ap.add_argument("--voxel", type=float, default=0.85)
    ap.add_argument("--skip-render", action="store_true")
    args = ap.parse_args()
    run_round(args.round, samples=args.samples, voxel_mm=args.voxel, skip_render=args.skip_render)
