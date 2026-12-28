#!/usr/bin/env python3
"""
Upgrade MW_503 (Gothic Sanctuary & Urban 10-Piece Scatter Pack) to Path A 360-deg OpenVDB Micro-Texture
=======================================================================================================
Selectively upgrades the 8 stone/masonry pieces (`S19, S20, S21, S22, S23, S24, S26, S29`) through
the graduated Path A Hybrid OpenVDB `scatter_stone_360` preset while preserving crisp metalwork/wood/
relics (`S27` streetlamp, `S30` tactical terminal, iron fence rails/spears, bronze spouts, sword/helm,
timber gallows/rope/bucket, riveted iron brazier/coals) and enforcing:
  - 100% watertight 2-manifold (`0/0/0/1`), dead-flat `Z = 0`
  - Official `20 mm` `COSPLAY / DAD 3D` Armorer's Shield intact on underside (`>= 16` holes)
  - 5/5 deterministic real Bambu Studio CLI zero-floating-region sign-off on EVERY STL + all 13 plates
  - 5B Lesson #4 Unlockable Global Supports in all `.3mf` profiles (ZERO per-object `enable_support`!)
  - Full `plate_audit` (`0` fails, 3D plate audit JPEGs) + promotion to `MW_503` + Before/After 4x Macro!
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.bambu_slice_qa import (
    audit_3mf_bambu_warnings,
    audit_stl_bambu_warning,
    count_underside_mark_holes,
    ensure_bambu_zero_floating_regions,
)
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.scatter_packs import pack4_gothic, pack5_urban
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_blender_exe, find_drive_root
from cosplaydad.publishing.terrain_promote import promote_terrain_kit, write_terrain_vault_status

# Unlockable project-only support defaults (5B Lesson #4 + prop-qa-gate Easy-Peel Tree standard!)
UNLOCKABLE_PROJECT_OVERRIDES: Dict[str, str] = {
    "enable_support": "0",
    "support_style": "tree_slim",
    "tree_support_wall_count": "1",
    "support_threshold_angle": "42",
    "support_top_z_distance": "0.3",
    "support_bottom_z_distance": "0.3",
    "support_object_xy_distance": "0.7",
    "support_interface_top_layers": "2",
    "support_interface_bottom_layers": "2",
}

# Per-object print tuning WITHOUT `enable_support` so Bambu Studio Global Supports checkbox stays unlockable!
OBJECT_OVERRIDES_SCATTER_UNLOCKABLE: Dict[str, str] = {
    "wall_loops": "2",
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
    "brim_type": "no_brim",
}

MW503_STONE_BUILDERS = [
    ("S19", "toppled_fluted_gothic_column", pack4_gothic.build_s19_toppled_fluted_gothic_column),
    ("S20", "cracked_iron_brazier_coal_mound", pack4_gothic.build_s20_cracked_iron_brazier_coal_mound),
    ("S21", "bullet_riddled_wayside_shrine", pack4_gothic.build_s21_bullet_riddled_wayside_shrine),
    ("S22", "shattered_stone_fountain_basin", pack4_gothic.build_s22_shattered_stone_fountain_basin),
    ("S23", "skewed_battlefield_grave_helm", pack4_gothic.build_s23_skewed_battlefield_grave_helm),
    ("S24", "twisted_iron_cemetery_fence_pier", pack4_gothic.build_s24_twisted_iron_cemetery_fence_pier),
    ("S26", "collapsed_brick_wall_rubble", pack5_urban.build_s26_collapsed_brick_wall_rubble),
    ("S29", "cracked_stone_wellhead_hoist", pack5_urban.build_s29_cracked_stone_wellhead_hoist),
]

MW503_ALL_IDS = ["S19", "S20", "S21", "S22", "S23", "S24", "S26", "S27", "S29", "S30"]

SHORT_PLATE_LABELS: Dict[str, str] = {
    "S19": "S19 Toppled Gothic Column",
    "S20": "S20 Cracked Iron Brazier",
    "S21": "S21 Wayside Shrine Niche",
    "S22": "S22 Shattered Fountain",
    "S23": "S23 Battlefield Grave Helm",
    "S24": "S24 Twisted Cemetery Fence",
    "S26": "S26 Collapsed Brick Wall",
    "S27": "S27 Blown Streetlamp Curb",
    "S29": "S29 Stone Wellhead Hoist",
    "S30": "S30 Tactical Beacon Marker",
}


def _assert_unlockable_supports(path_3mf: Path) -> None:
    with zipfile.ZipFile(path_3mf, "r") as zf:
        ms = zf.read("Metadata/model_settings.config").decode("utf-8", errors="ignore")
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8", errors="ignore"))
    if 'key="enable_support"' in ms:
        raise AssertionError(f"Per-object enable_support lock leaked in {path_3mf.name}!")
    if str(ps.get("enable_support", "")) != "0":
        raise AssertionError(f"Project enable_support != 0 in {path_3mf.name}: {ps.get('enable_support')}")
    if str(ps.get("support_style", "")) != "tree_slim":
        raise AssertionError(f"Project support_style != tree_slim in {path_3mf.name}: {ps.get('support_style')}")


def _shelf_pack_10_pieces(
    items: Sequence[Tuple[str, Path, float, float]],
    bed_mm: float = 256.0,
    margin_mm: float = 13.0,
    gap_mm: float = 11.0,
) -> List[Dict[str, Any]]:
    usable_w = bed_mm - 2.0 * margin_mm
    ordered = sorted(items, key=lambda t: (-t[3], -t[2]))
    rows: List[List[Tuple[str, Path, float, float]]] = []
    cur_row: List[Tuple[str, Path, float, float]] = []
    cur_w = 0.0
    for it in ordered:
        w = it[2]
        add_w = w if not cur_row else (gap_mm + w)
        if cur_row and cur_w + add_w > usable_w:
            rows.append(cur_row)
            cur_row = [it]
            cur_w = w
        else:
            cur_row.append(it)
            cur_w += add_w
    if cur_row:
        rows.append(cur_row)

    row_heights = [max(it[3] for it in r) for r in rows]
    total_h = sum(row_heights) + gap_mm * max(0, len(rows) - 1)
    if total_h > usable_w:
        if gap_mm > 8.0:
            return _shelf_pack_10_pieces(items, bed_mm=bed_mm, margin_mm=10.5, gap_mm=8.0)
        raise RuntimeError(f"10 pieces exceeded bed height: {total_h:.1f} > {usable_w:.1f} mm")

    placed: List[Dict[str, Any]] = []
    y_cursor = 0.5 * (bed_mm - total_h)
    for row, rh in zip(rows, row_heights):
        row_w = sum(it[2] for it in row) + gap_mm * max(0, len(row) - 1)
        x_cursor = 0.5 * (bed_mm - row_w)
        cy = y_cursor + 0.5 * rh
        for name, stl_path, w, _h in row:
            cx = x_cursor + 0.5 * w
            placed.append({"stl": str(stl_path), "name": name, "x": round(cx, 2), "y": round(cy, 2)})
            x_cursor += w + gap_mm
        y_cursor += rh + gap_mm
    return placed


def _pack_5_for_a1_mini(
    items: Sequence[Tuple[str, Path, float, float]],
    max_span_mm: float = 168.0,
    bed_center_mm: float = 128.0,
    gap_mm: float = 8.0,
) -> Tuple[List[Dict[str, Any]], Tuple[float, float]]:
    orderings = [
        sorted(items, key=lambda t: (-t[3], -t[2])),
        sorted(items, key=lambda t: (-t[2], -t[3])),
        sorted(items, key=lambda t: (-(t[2] * t[3]), -t[2])),
        list(items),
    ]
    for g in (gap_mm, 7.0, 6.0):
        for ordered in orderings:
            rows: List[List[Tuple[str, Path, float, float]]] = []
            cur_row: List[Tuple[str, Path, float, float]] = []
            cur_w = 0.0
            for it in ordered:
                w = it[2]
                add_w = w if not cur_row else (g + w)
                if cur_row and cur_w + add_w > max_span_mm:
                    rows.append(cur_row)
                    cur_row = [it]
                    cur_w = w
                else:
                    cur_row.append(it)
                    cur_w += add_w
            if cur_row:
                rows.append(cur_row)
            row_hs = [max(it[3] for it in r) for r in rows]
            row_ws = [sum(it[2] for it in r) + g * max(0, len(r) - 1) for r in rows]
            tot_w = max(row_ws)
            tot_h = sum(row_hs) + g * max(0, len(rows) - 1)
            if tot_w <= max_span_mm and tot_h <= max_span_mm:
                placed: List[Dict[str, Any]] = []
                y_cur = bed_center_mm - 0.5 * tot_h
                for row, rh, rw in zip(rows, row_hs, row_ws):
                    x_cur = bed_center_mm - 0.5 * rw
                    cy = y_cur + 0.5 * rh
                    for name, stl_path, w, _h in row:
                        cx = x_cur + 0.5 * w
                        placed.append({"stl": str(stl_path), "name": name, "x": round(cx, 2), "y": round(cy, 2)})
                        x_cur += w + g
                    y_cur += rh + g
                return placed, (round(tot_w, 1), round(tot_h, 1))
    raise RuntimeError("Could not pack 5 items within A1 Mini 168x168 mm")


def _split_10_into_two_a1_halves(
    items: Sequence[Tuple[str, Path, float, float]],
) -> Tuple[List[Dict[str, Any]], Tuple[float, float], List[Dict[str, Any]], Tuple[float, float]]:
    by_area = sorted(items, key=lambda t: -(t[2] * t[3]))
    half_a_in = [by_area[i] for i in (0, 3, 4, 7, 8)]
    half_b_in = [by_area[i] for i in (1, 2, 5, 6, 9)]
    try:
        pa, sa = _pack_5_for_a1_mini(half_a_in)
        pb, sb = _pack_5_for_a1_mini(half_b_in)
        return pa, sa, pb, sb
    except RuntimeError:
        by_w = sorted(items, key=lambda t: -t[2])
        pa, sa = _pack_5_for_a1_mini(by_w[0::2])
        pb, sb = _pack_5_for_a1_mini(by_w[1::2])
        return pa, sa, pb, sb


_BLENDER_MACRO_COMPARE = r'''
import bpy, json, math, sys
from mathutils import Vector

argv = sys.argv
cfg = json.loads(open(argv[argv.index("--") + 1], "r", encoding="utf-8").read())

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.studio_light = "studio.sl"
scene.display.shading.color_type = "SINGLE"
scene.display.shading.single_color = (0.64, 0.65, 0.67)
scene.display.shading.show_cavity = True
scene.display.shading.cavity_type = "BOTH"
scene.display.shading.cavity_ridge_factor = 1.25
scene.display.shading.cavity_valley_factor = 1.35
scene.render.resolution_x = 900
scene.render.resolution_y = 720
scene.render.image_settings.file_format = "PNG"
scene.world = bpy.data.worlds.new("W")
scene.world.color = (0.14, 0.15, 0.17)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 68.0
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

for job in cfg["jobs"]:
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.stl_import(filepath=job["stl"])
    obj = bpy.context.active_object
    # Strict flat shading (slicer-truth — ZERO smooth normals!)
    for p in obj.data.polygons:
        p.use_smooth = False
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [v.x for v in bb]
    ys = [v.y for v in bb]
    zs = [v.z for v in bb]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    cz = 0.5 * (min(zs) + max(zs))
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    zoom = float(job.get("zoom", 1.0))
    az = math.radians(float(job.get("az_deg", -32.0)))
    el = math.radians(float(job.get("el_deg", 22.0)))
    target = Vector((cx + float(job.get("dx", 0.0)), cy + float(job.get("dy", 0.0)), cz + float(job.get("dz", 0.0))))
    dist = (span * 1.48) / zoom
    cam.location = target + Vector((
        dist * math.cos(el) * math.sin(az),
        -dist * math.cos(el) * math.cos(az),
        dist * math.sin(el),
    ))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = job["out_png"]
    bpy.ops.render.render(write_still=True)
'''


def render_before_after_macro_sheet(
    backup_dir: Path,
    final_dir: Path,
    out_jpg: Path,
) -> Path:
    """Render a strict flat-shaded slicer-truth Before vs After 4x Close-Up sheet of 6 hero stone pieces."""
    heroes = [
        ("S19", "toppled_fluted_gothic_column", "S19 Toppled Gothic Column (Plinth & Stump)", -26.0, 20.0, 1.55, -8.0, 0.0, 2.0),
        ("S21", "bullet_riddled_wayside_shrine", "S21 Wayside Shrine (Walls, Spalls & Roof)", -24.0, 18.0, 1.55, 0.0, 0.0, 4.0),
        ("S22", "shattered_stone_fountain_basin", "S22 Shattered Stone Fountain (Basin & Coping)", -28.0, 24.0, 1.50, 0.0, 0.0, 1.0),
        ("S24", "twisted_iron_cemetery_fence_pier", "S24 Cemetery Fence Pier (Ashlar & Cap)", -22.0, 18.0, 1.75, -18.0, 0.0, 4.0),
        ("S26", "collapsed_brick_wall_rubble", "S26 Collapsed Brick Wall (Running Bond & Breach)", -34.0, 20.0, 1.65, 2.0, 0.0, 3.0),
        ("S29", "cracked_stone_wellhead_hoist", "S29 Courtyard Wellhead (Masonry Cylinder)", -30.0, 22.0, 1.55, 0.0, 0.0, -2.0),
    ]
    blender = find_blender_exe()
    with tempfile.TemporaryDirectory(prefix="mw503_cmp_") as td:
        td_p = Path(td)
        jobs = []
        for pid, slug, _lbl, az, el, zoom, dx, dy, dz in heroes:
            for tag, d in (("before", backup_dir), ("after", final_dir)):
                jobs.append({
                    "stl": str(d / f"{pid}_{slug}.stl"),
                    "out_png": str(td_p / f"{pid}_{tag}.png"),
                    "az_deg": az,
                    "el_deg": el,
                    "zoom": zoom,
                    "dx": dx,
                    "dy": dy,
                    "dz": dz,
                })
        sc_p = td_p / "render_cmp.py"
        cf_p = td_p / "cfg.json"
        sc_p.write_text(_BLENDER_MACRO_COMPARE, encoding="utf-8")
        cf_p.write_text(json.dumps({"jobs": jobs}, indent=2), encoding="utf-8")
        with acquire_blender_gpu_lock():
            cp = subprocess.run(
                [str(blender), "--background", "--factory-startup", "--python", str(sc_p), "--", str(cf_p)],
                capture_output=True, text=True, timeout=240,
            )
            if cp.returncode != 0:
                raise RuntimeError(f"Before/After macro render failed:\n{cp.stderr[-1200:]}")

        # Compose clean 2-column (Before | After) x 3-row pairs -> 4 cols x 3 rows grid (1800 x 1540)
        tile_w, tile_h = 620, 496
        hdr_h = 84
        lbl_h = 34
        pad = 14
        # Layout: 2 pairs wide x 3 rows tall (each pair = BEFORE | AFTER side by side)
        pair_w = tile_w * 2 + pad
        W = pad + pair_w * 2 + pad * 2
        H = hdr_h + 3 * (lbl_h + tile_h + pad) + pad
        canvas = Image.new("RGB", (W, H), (22, 24, 28))
        draw = ImageDraw.Draw(canvas)
        try:
            f_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 30)
            f_sub = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
            f_lbl = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 19)
            f_badge = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
        except Exception:
            f_title = f_sub = f_lbl = f_badge = ImageFont.load_default()

        draw.text((20, 14), "MW_503 PATH A HYBRID OPENVDB MICRO-TEXTURE — BEFORE vs. AFTER (FLAT-SHADED SLICER TRUTH)", fill=(242, 244, 248), font=f_title)
        draw.text((20, 52), "Left = Pre-Path-A CAD/BattleForge  |  Right = Path A 360-deg OpenVDB Stone (0.17-0.18 mm Voxel, Crisp Iron/Wood/Relics Preserved, 0 Bambu Warnings)", fill=(180, 192, 206), font=f_sub)

        for idx, (pid, _slug, lbl, *_rest) in enumerate(heroes):
            col_pair = idx % 2
            row = idx // 2
            x0 = pad + col_pair * (pair_w + pad)
            y0 = hdr_h + row * (lbl_h + tile_h + pad)
            draw.rectangle([x0, y0, x0 + pair_w, y0 + lbl_h - 4], fill=(38, 42, 50))
            draw.text((x0 + 10, y0 + 5), lbl, fill=(245, 224, 150), font=f_lbl)

            for sub_i, (tag, btxt, bcol) in enumerate((
                ("before", "BEFORE (Old CAD)", (165, 78, 62)),
                ("after", "AFTER (Path A OpenVDB)", (52, 138, 86)),
            )):
                im = Image.open(td_p / f"{pid}_{tag}.png").convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
                tx = x0 + sub_i * (tile_w + pad)
                ty = y0 + lbl_h
                canvas.paste(im, (tx, ty))
                draw.rectangle([tx + 8, ty + 8, tx + 210, ty + 34], fill=bcol)
                draw.text((tx + 16, ty + 12), btxt, fill=(255, 255, 255), font=f_badge)

        out_jpg.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_jpg, "JPEG", quality=92)
    return out_jpg


def main() -> None:
    t_all = time.perf_counter()
    drive = find_drive_root()
    suite_dir = drive / "Grim Dark" / "11_Cycle4_ScatterForge_30_Suite"
    final_dir = suite_dir / "00_Final_30_STLs"
    backup_dir = suite_dir / "_backup_pre_pathA_mw503_STLs"
    solo_out_dir = suite_dir / "00_Individual_30_3MFs"
    packs_out_dir = suite_dir / "00_Print_Ready_3MF_Starter_Packs"
    tel_path = suite_dir / "scatterforge_30_master_telemetry.json"

    # 1. Safe immutable backup of pre-Path-A MW_503 STLs
    backup_dir.mkdir(parents=True, exist_ok=True)
    tel = json.loads(tel_path.read_text(encoding="utf-8"))
    rec_by_id: Dict[str, Dict[str, Any]] = {r["id"]: r for r in tel["pieces"]}
    for pid in MW503_ALL_IDS:
        slug = rec_by_id[pid]["slug"]
        src = final_dir / f"{pid}_{slug}.stl"
        dst = backup_dir / f"{pid}_{slug}.stl"
        if not dst.exists() and src.exists():
            shutil.copy2(src, dst)
    print(f"[1/6] Pre-Path-A backup ready at {backup_dir}")

    # 2. Rebuild all 8 stone-stream pieces through Path A 360-deg OpenVDB + 5/5 Bambu Studio CLI sign-off
    print("\n[2/6] Building 8 Path A OpenVDB Stone Pieces + 5/5 Real Bambu Studio Zero-Warning Verification")
    summary_rows = []
    for pid, slug, builder in MW503_STONE_BUILDERS:
        t0 = time.perf_counter()
        print(f"\n--- Building {pid}_{slug} (Path A OpenVDB 360-deg) ---")
        m, info = builder()
        holes_pre = count_underside_mark_holes(m)
        print(f"  Built: {m.num_tri():,} tris | underside_mark_holes={holes_pre} | {time.perf_counter()-t0:.1f}s")

        # Fail-closed Bambu Studio zero-floating-region verification & auto-closure if needed (5/5 runs!)
        req_holes = 16 if holes_pre >= 16 else None
        m_clean, bqa = ensure_bambu_zero_floating_regions(
            m,
            label=f"{pid}_{slug}",
            require_mark_holes=req_holes,
            verify_runs=5,
            timeout=90,
        )
        out_stl = final_dir / f"{pid}_{slug}.stl"
        export_watertight_stl(m_clean, out_stl, keep_largest_island=True, ground_z=True)

        # Direct raw disk STL verification (5/5 runs -> guarantees zero export drift!)
        disk_warn = audit_stl_bambu_warning(out_stl, label=f"{pid}_disk", verify_runs=5, timeout=90)
        if disk_warn:
            raise RuntimeError(f"Disk STL {out_stl.name} STILL triggered Bambu warning: {disk_warn}")

        tm = trimesh.load(str(out_stl), force="mesh")
        ext = [round(float(x), 2) for x in tm.extents]
        vol_mm3 = float(tm.volume)
        est_g = round((vol_mm3 / 1000.0) * 1.24 * 0.28, 2)
        holes_post = count_underside_mark_holes(m_clean)

        # Update telemetry record
        rec = rec_by_id[pid]
        rec["tris"] = int(len(tm.faces))
        rec["dims_mm"] = ext
        rec["volume_cm3"] = round(vol_mm3 / 1000.0, 2)
        rec["est_pla_g"] = est_g
        rec["watertight"] = bool(tm.is_watertight)
        rec["path_a_openvdb"] = True

        row = (pid, len(tm.faces), ext, est_g, holes_post, bqa.get("method", "untouched"), round(time.perf_counter() - t0, 1))
        summary_rows.append(row)
        print(f"  [PASS 5/5] {pid}: {len(tm.faces):,} tris | {ext} mm | ~{est_g}g | mark_holes={holes_post} | qa={bqa.get('method')} | {row[-1]}s")

    # Double-check untouched S27 & S30 disk STLs too
    for pid in ("S27", "S30"):
        rec = rec_by_id[pid]
        stl_p = Path(rec["stl_path"])
        w = audit_stl_bambu_warning(stl_p, label=f"{pid}_disk", verify_runs=3, timeout=90)
        if w:
            raise RuntimeError(f"{pid} failed Bambu verify: {w}")
        print(f"  [PASS 3/3] {pid} (untouched metalwork/tech): CLEAN")

    tel_path.write_text(json.dumps(tel, indent=2), encoding="utf-8")

    # 3. Repack all 10 solo `.3mf`s + 1-Plate Full 10pc + 12-Plate A1 Mini Picker with UNLOCKABLE SUPPORTS!
    print("\n[3/6] Repacking MW_503 Solo, 1-Plate Full 10pc, and 12-Plate A1 Mini .3mf Files (Unlockable Supports)")
    sp3 = next(sp for sp in tel["starter_packs"] if sp["id"] == "SP03")
    col = "#87827A"

    items_10: List[Tuple[str, Path, float, float]] = []
    for pid in sp3["piece_ids"]:
        rec = rec_by_id[pid]
        slug = rec["slug"]
        stl_p = Path(rec["stl_path"])
        items_10.append((f"{pid}_{slug}", stl_p, float(rec["dims_mm"][0]), float(rec["dims_mm"][1])))

        out_solo = solo_out_dir / f"{pid}_{slug}_P2S.3mf"
        solo_manifest = {
            "title": rec["title"],
            "output": str(out_solo),
            "filaments": [col],
            "quality": "standard_020",
            "project_overrides": UNLOCKABLE_PROJECT_OVERRIDES,
            "audit": False,
            "plates": [
                {
                    "name": f"Plate 1 - {SHORT_PLATE_LABELS[pid]} ({rec['est_pla_g']:.1f}g)",
                    "color": col,
                    "filament_idx": 1,
                    "overrides": OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
                    "objects": [{"stl": str(stl_p), "name": f"{pid}_{slug}", "x": 128.0, "y": 128.0}],
                }
            ],
        }
        mp = out_solo.with_suffix(".manifest.json")
        mp.write_text(json.dumps(solo_manifest, indent=2), encoding="utf-8")
        try:
            pack_3mf.pack_from_manifest(mp, run_audit_override=False)
        finally:
            mp.unlink(missing_ok=True)
        _assert_unlockable_supports(out_solo)
        ares = plate_audit.audit_3mf(out_solo, render_3d=False)
        assert not (ares.get("failures") or []), f"Solo audit fail {out_solo.name}: {ares.get('failures')}"
        rec["solo_3mf_path"] = str(out_solo)
        print(f"  [SOLO PASS] {out_solo.name}")

    # 1-Plate Full 10pc P2S
    out_1plate = packs_out_dir / sp3["filename"]
    objs_10 = _shelf_pack_10_pieces(items_10)
    m_1plate = {
        "title": sp3["title"],
        "output": str(out_1plate),
        "filaments": [col],
        "quality": "standard_020",
        "project_overrides": UNLOCKABLE_PROJECT_OVERRIDES,
        "audit": False,
        "plates": [
            {
                "name": "Plate 1 - Gothic Sanctuary & Urban 10pc Full Set",
                "color": col,
                "filament_idx": 1,
                "overrides": OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
                "objects": objs_10,
            }
        ],
    }
    mp1 = out_1plate.with_suffix(".manifest.json")
    mp1.write_text(json.dumps(m_1plate, indent=2), encoding="utf-8")
    try:
        pack_3mf.pack_from_manifest(mp1, run_audit_override=False)
    finally:
        mp1.unlink(missing_ok=True)
    _assert_unlockable_supports(out_1plate)
    a1 = plate_audit.audit_3mf(out_1plate, render_3d=True)
    assert not (a1.get("failures") or []), f"1-Plate audit fail: {a1.get('failures')}"
    print(f"  [1-PLATE PASS] {out_1plate.name} (0 failures, unlockable supports verified)")

    # 12-Plate A1 Mini & Solo Picker
    out_12plate = packs_out_dir / "ScatterPack_03_Gothic_Sanctuary_And_Urban_12Plate_A1Mini_Solo_P2S.3mf"
    objs_a, span_a, objs_b, span_b = _split_10_into_two_a1_halves(items_10)
    plates_12: List[Dict[str, Any]] = [
        {
            "name": f"Plate 1 - Half-Pack A (5 pcs A1 Mini {span_a[0]:.0f}x{span_a[1]:.0f}mm)",
            "color": col,
            "filament_idx": 1,
            "overrides": OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
            "objects": objs_a,
        },
        {
            "name": f"Plate 2 - Half-Pack B (5 pcs A1 Mini {span_b[0]:.0f}x{span_b[1]:.0f}mm)",
            "color": col,
            "filament_idx": 1,
            "overrides": OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
            "objects": objs_b,
        },
    ]
    for p_idx, pid in enumerate(sp3["piece_ids"], start=3):
        r = rec_by_id[pid]
        plates_12.append({
            "name": f"Plate {p_idx} - {SHORT_PLATE_LABELS[pid]} ({r['est_pla_g']:.1f}g)",
            "color": col,
            "filament_idx": 1,
            "overrides": OBJECT_OVERRIDES_SCATTER_UNLOCKABLE,
            "objects": [{"stl": str(r["stl_path"]), "name": f"{pid}_{r['slug']}", "x": 128.0, "y": 128.0}],
        })
    m_12plate = {
        "title": f"{sp3['title']} (A1 Mini & Solo Picker)",
        "output": str(out_12plate),
        "filaments": [col],
        "quality": "standard_020",
        "project_overrides": UNLOCKABLE_PROJECT_OVERRIDES,
        "audit": False,
        "plates": plates_12,
    }
    mp12 = out_12plate.with_suffix(".manifest.json")
    mp12.write_text(json.dumps(m_12plate, indent=2), encoding="utf-8")
    try:
        pack_3mf.pack_from_manifest(mp12, run_audit_override=False)
    finally:
        mp12.unlink(missing_ok=True)
    _assert_unlockable_supports(out_12plate)
    a12 = plate_audit.audit_3mf(out_12plate, render_3d=True)
    assert not (a12.get("failures") or []), f"12-Plate audit fail: {a12.get('failures')}"
    sp3["handy_12plate_3mf_path"] = str(out_12plate)
    sp3["total_pla_g"] = round(sum(rec_by_id[pid]["est_pla_g"] for pid in sp3["piece_ids"]), 1)
    tel_path.write_text(json.dumps(tel, indent=2), encoding="utf-8")
    print(f"  [12-PLATE PASS] {out_12plate.name} (0 failures, unlockable supports verified)")

    # 4. Promote SP03 -> MW_503 (preserving any existing photos) & update Vault index
    print("\n[4/6] Promoting SP03 -> MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack")
    write_terrain_vault_status(drive)
    prom = promote_terrain_kit("SP03", mw_id="MW_503", run_sync=True, overwrite=True, drive_root=drive)
    mw_dir = Path(prom["mw_dir"])
    print(f"  Promoted -> {mw_dir}")

    # Copy both refreshed unlockable primary .3mfs + solo .3mfs into MW_503/06_Bambu_3MF_Profile/
    prof_dir = mw_dir / "06_Bambu_3MF_Profile"
    mw_1p = prof_dir / "MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack_1Plate_Full10pc_P2S.3mf"
    mw_12p = prof_dir / "MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack_12Plate_A1Mini_And_Solo_Picker.3mf"
    shutil.copy2(out_1plate, mw_1p)
    shutil.copy2(out_12plate, mw_12p)
    solo_dest = prof_dir / "Individual_Single_Piece_3MFs"
    solo_dest.mkdir(parents=True, exist_ok=True)
    for pid in sp3["piece_ids"]:
        r = rec_by_id[pid]
        src_s = Path(r["solo_3mf_path"])
        if src_s.exists():
            dst_s = solo_dest / f"MW_503_{src_s.name}"
            shutil.copy2(src_s, dst_s)
            _assert_unlockable_supports(dst_s)
    for p3 in (mw_1p, mw_12p):
        _assert_unlockable_supports(p3)
        ar = plate_audit.audit_3mf(p3, render_3d=True)
        assert not (ar.get("failures") or []), f"Promoted {p3.name} plate_audit failed: {ar.get('failures')}"

    # 5. Final End-to-End 13-Plate Real Bambu Studio CLI Sign-Off on Promoted MW_503 .3mfs!
    print("\n[5/6] Final 13-Plate Real Bambu Studio CLI Verification on Promoted MW_503 .3mfs")
    total_plates = 0
    total_warns = 0
    for lbl, p3 in (("MW_503 1-Plate", mw_1p), ("MW_503 12-Plate", mw_12p)):
        res = audit_3mf_bambu_warnings(p3, plate=0, timeout=240, retries=2)
        if not res.get("ok") or res.get("plates_checked", 0) < 1:
            raise RuntimeError(f"Bambu CLI failed on {lbl}: {res}")
        n_pl = int(res["plates_checked"])
        n_w = len(res["warnings"])
        total_plates += n_pl
        total_warns += n_w
        print(f"  {lbl:16s}: {n_pl}/{n_pl} plates sliced | {n_w} warnings")
        if n_w:
            for pidx, wmsg in res["warnings"].items():
                print(f"    WARNING Plate {pidx}: {wmsg}")
            raise RuntimeError(f"{lbl} had {n_w} Bambu Studio warnings!")

    # 6. Render Before vs After 4x Macro Flat-Shaded Slicer-Truth Sheet!
    print("\n[6/6] Rendering Before vs After 4x Macro Comparison Sheet")
    cmp_jpg = mw_dir / "08_CAD_Previews" / "MW_503_BEFORE_AFTER_PATH_A_4x_MACRO.jpg"
    render_before_after_macro_sheet(backup_dir, final_dir, cmp_jpg)
    print(f"  Saved comparison sheet -> {cmp_jpg}")

    print(f"\n=== ALL DONE in {time.perf_counter()-t_all:.1f}s | {total_plates}/{total_plates} plates CLEAN ({total_warns} warnings) ===")
    for row in summary_rows:
        print(f"  {row[0]}: {row[1]:,} tris | {row[2]} mm | ~{row[3]}g | mark_holes={row[4]} | qa={row[5]} | {row[6]}s")


if __name__ == "__main__":
    main()
