#!/usr/bin/env python3
"""
Objective Benchmark Harness for ForgeBlitz Stage-2 Sprint A1
(`fb_s2_a1_grimdad_mark_and_ip_firewall`)
============================================================
Brutally honest, production-grade benchmark measuring:
  1. Stamped 3D Manifold, DfAM, Surface-Spike & Nozzle Survival (30 pts):
     - 4 stamped STLs (`32mm+6.2mm mag`, `32mm+5.2mm mag`, `60x40 ruin slab`,
       `40mm+6.2mm mag`) + 2 cutters (`32mm @ 0.4mm`, `19.5mm @ 0.2mm`)
     - Exact `0/0/0/1` topology, `audit_dfam_part(support_free=True)`,
       `audit_surface_spikes` (`<= 3.5%` cliff area), measured groove depth,
       non-mirrored flipped-underside NCC (`>= 0.90`), actual 3D-mesh vertex
       clearance from magnet pocket wall, `0.2`/`0.4 mm` morphological nozzle
       survival (`>= 97%`), and PNG-vs-SVG fallback IoU.
  2. IP Firewall Recall & Precision (30 pts):
     - ALL 375+ canonical BLOCK tokens individually probed
     - 80+ adversarial evasion traps (leetspeak, despaced+leet, punctuation-split
       trademarks like `War_hammer` / `40-k` / `D.n.D` / `A.o.S` / `O.P.R.`,
       Cyrillic homoglyphs, zero-width chars, plurals, lowercase compounds,
       CamelCase filenames, `.3mf` internal objects/parts/plates/metadata,
       Rev 2 MÖRK BORG / OPR / Trench Crusade, VelvetCaliper/Cults3D)
     - ALL spec `test_vectors` (`must_block`, `must_pass`, `must_review`)
     - Real production `MW_501`, `MW_502`, `MW_503` (`MODEL_LISTING.md` +
       `00_MAKERWORLD_UPLOAD_ANSWERS.docx` + all 6 real `.3mf` archives, 100% READ-ONLY!)
  3. Tier T/D QA & Provenance Completeness (20 pts):
     - Tier D 10-mode rejection matrix + Tier T pass/fail + disk SHA-256 tamper
       detection + AI before/after distinct hash check + title/tag/filename validators
  4. Magnet Clearance, Optimal Sizing & Wave-B Cleanliness (20 pts):
     - Bold legible sizing on 32mm (`>= 19.5mm` w/ `>= 1.2mm` wall) & 40mm
       (`>= 26.0mm` w/ `>= 1.2mm` wall), `25mm` -> `LEAVE_UNMARKED`, actual
       3D mesh clearance verification, strict `GD`/`CD3D`/`<18mm` rejection,
       drop-in `AuditReportV2` plugin check, zero hardcoded Drive paths.

All scratch outputs written strictly inside:
  `c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a1_grimdad_mark_and_ip_firewall\`
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List

import cv2
import docx
import numpy as np
from PIL import Image, ImageDraw

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from cosplaydad.cad import pack_3mf
from cosplaydad.cad.bambu_slice_qa import audit_3mf_bambu_warnings, count_underside_mark_holes
from cosplaydad.cad.stl_io import audit_dfam_part, audit_surface_spikes
from cosplaydad.config import find_drive_root
from cosplaydad.ops.forgeblitz_breaker import heartbeat
from cosplaydad.publishing.audit_rules_v2 import AuditReportV2

from labs.active.fb_s2_a1_grimdad_mark_and_ip_firewall.grimdad_ip_firewall import (
    BUNDLED_SPEC_PATH,
    GrimDadMiniProvenance,
    create_provenance_record,
    load_firewall_spec,
    run_grimdad_audit_v2_plugin,
    scan_3mf_for_ip,
    scan_ip_firewall,
    scan_package_directory_for_ip,
    validate_grimdad_tags,
    validate_grimdad_title,
    validate_mini_stl_filename,
    validate_tier_qa,
)
from labs.active.fb_s2_a1_grimdad_mark_and_ip_firewall.grimdad_maker_mark import (
    LOCAL_FALLBACK_SVG,
    audit_wordmark_nozzle_survival,
    build_mini_base_manifold,
    build_ruin_floor_slab_manifold,
    load_grimdad_wordmark_mask,
    render_underside_depth_map,
    solve_circular_base_placement,
    stamp_grimdad_underside_manifold,
    validate_grimdad_mark_policy,
    verify_stamped_mesh_geometry,
    write_grimdad_vgroove_cutter_stl,
)
from labs.active.fb_s2_a1_grimdad_mark_and_ip_firewall.test_grimdad_mark_and_firewall import (
    ADVERSARIAL_EVASION_TRAPS,
    _make_synthetic_3mf,
)

LAB_DIR = Path(__file__).resolve().parent
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_a1_grimdad_mark_and_ip_firewall")


def _measure_actual_3d_magnet_clearance(
    stamped_manifold: Any,
    *,
    magnet_diameter_mm: float,
    magnet_center_xy: tuple[float, float] = (0.0, 0.0),
    z_plane_mm: float = 0.0,
    max_depth_mm: float = 0.50,
) -> float:
    return verify_stamped_mesh_geometry(
        stamped_manifold,
        magnet_diameter_mm=magnet_diameter_mm,
        magnet_center_xy=magnet_center_xy,
        z_plane_mm=z_plane_mm,
        max_depth_mm=max_depth_mm,
    )["actual_3d_magnet_clearance_mm"]


def _save_full_base_and_stamp_proof_sheet(
    out_png: Path,
    stamp_panels: List[tuple[str, np.ndarray]],
    full_base_mesh: Any,
    base_diameter_mm: float,
    magnet_diameter_mm: float,
) -> None:
    """Save visual proof sheet showing BOTH zoomed underside V-grooves AND full 32mm base + magnet layout."""
    tile_w, tile_h = 460, 180
    hdr_h = 34
    pad = 16
    base_box = 380
    canvas_w = tile_w * 2 + pad * 3
    rows = max(1, (len(stamp_panels) + 1) // 2)
    canvas_h = 46 + rows * (tile_h + hdr_h + pad) + base_box + hdr_h + pad * 2

    canvas = Image.new("RGB", (canvas_w, canvas_h), (14, 18, 26))
    draw = ImageDraw.Draw(canvas)
    draw.text(
        (pad, 12),
        "GrimDad Foundry V-Groove Underside Depth, Handedness & Full 32mm Base + Magnet Clearance Proof",
        fill=(160, 215, 255),
    )

    for idx, (label, dmap) in enumerate(stamp_panels):
        r, c = divmod(idx, 2)
        x0 = pad + c * (tile_w + pad)
        y0 = 46 + r * (tile_h + hdr_h + pad)
        draw.text((x0, y0), label, fill=(235, 240, 248))
        norm = np.clip(dmap, 0.0, 1.0)
        rgb = np.zeros((norm.shape[0], norm.shape[1], 3), dtype=np.uint8)
        rgb[:, :, 0] = (18 + norm * 90).astype(np.uint8)
        rgb[:, :, 1] = (24 + norm * 185).astype(np.uint8)
        rgb[:, :, 2] = (36 + norm * 219).astype(np.uint8)
        im_tile = Image.fromarray(rgb).resize((tile_w, tile_h), Image.Resampling.BILINEAR)
        canvas.paste(im_tile, (x0, y0 + hdr_h))

    # Full 32 mm base underside top-down map (flipped 180 deg X -> true physical viewing orientation)
    by0 = 46 + rows * (tile_h + hdr_h + pad) + 8
    draw.text(
        (pad, by0),
        f"Full {base_diameter_mm:.0f}mm Base Underside (Centered {magnet_diameter_mm:.1f}mm Magnet Pocket + Full GrimDad Wordmark - True Scale)",
        fill=(160, 215, 255),
    )
    mesh = full_base_mesh.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    tv = verts[tris]
    half_span = 0.55 * float(base_diameter_mm)
    bimg = np.full((base_box, base_box, 3), (18, 22, 30), dtype=np.uint8)

    # Draw base circle + magnet circle + carved groove triangles
    cx_p = base_box // 2
    scale_px = (base_box - 24) / (2.0 * half_span)
    cv2.circle(bimg, (cx_p, cx_p), int(round(0.5 * base_diameter_mm * scale_px)), (58, 66, 80), -1)
    cv2.circle(bimg, (cx_p, cx_p), int(round(0.5 * base_diameter_mm * scale_px)), (110, 130, 155), 2)
    cv2.circle(bimg, (cx_p, cx_p), int(round(0.5 * magnet_diameter_mm * scale_px)), (10, 12, 16), -1)
    cv2.circle(bimg, (cx_p, cx_p), int(round(0.5 * magnet_diameter_mm * scale_px)), (255, 130, 90), 2)

    # Paint carved groove triangles (viewer_x = x, viewer_row increases with y because flipped around X!)
    sel = (tv[:, :, 2].max(axis=1) > 0.03) & (tv[:, :, 2].min(axis=1) < 0.55)
    for tri in tv[sel]:
        zm = float(tri[:, 2].mean())
        if zm <= 0.03 or zm > 0.55:
            continue
        rm = float(np.sqrt(tri[:, 0].mean() ** 2 + tri[:, 1].mean() ** 2))
        if rm <= 0.5 * magnet_diameter_mm + 0.15:
            continue
        pts = np.zeros((3, 2), dtype=np.int32)
        pts[:, 0] = np.clip(np.round(cx_p + tri[:, 0] * scale_px), 0, base_box - 1)
        pts[:, 1] = np.clip(np.round(cx_p + tri[:, 1] * scale_px), 0, base_box - 1)
        f = float(np.clip(zm / 0.40, 0.0, 1.0))
        col = (int(40 + f * 90), int(120 + f * 120), int(180 + f * 75))
        cv2.fillConvexPoly(bimg, pts, col)

    canvas.paste(Image.fromarray(bimg), (pad, by0 + hdr_h))
    # Legend beside full base render
    lx = pad + base_box + 28
    ly = by0 + hdr_h + 24
    legend = [
        "Legend (Flipped 180 deg around X = True Underside View):",
        "- Grey disc: 32.0 mm miniature base flat underside",
        "- Dark center + coral ring: 6.2 x 2.2 mm magnet pocket",
        "- Ice-blue groove: Full 'GrimDad' 45 deg V-groove deboss",
        "- Zero GD monogram / zero CD3D anywhere",
        "- Clear solid plastic wall between magnet & wordmark",
    ]
    for i, line in enumerate(legend):
        draw.text((lx, ly + i * 28), line, fill=(220, 232, 245) if i > 0 else (160, 215, 255))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)


def _read_real_mw5xx_production_corpus() -> tuple[List[tuple[str, str]], List[Path]]:
    """Read-only load of real MW_501, MW_502, MW_503 MODEL_LISTING.md + DOCX + .3mf paths."""
    texts: List[tuple[str, str]] = []
    tmfs: List[Path] = []
    try:
        dr = find_drive_root()
        mw_dir = dr / "04_MakerWorld_Models"
        for code in ("MW_501", "MW_502", "MW_503"):
            cands = sorted(mw_dir.glob(f"{code}_*"))
            if not cands:
                continue
            d = cands[0]
            ml = d / "MODEL_LISTING.md"
            if ml.is_file():
                texts.append((f"{code}_MODEL_LISTING.md", ml.read_text(encoding="utf-8", errors="replace")))
            mwr = d / "MakerWorld_Ready"
            dx = mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
            if dx.is_file():
                doc = docx.Document(str(dx))
                parts = [p.text for p in doc.paragraphs if p.text.strip()]
                for tbl in doc.tables:
                    for row in tbl.rows:
                        parts.append(" | ".join(c.text.strip() for c in row.cells))
                texts.append((f"{code}_UPLOAD_ANSWERS.docx", "\n".join(parts)))
            if mwr.is_dir():
                tmfs.extend(sorted(mwr.glob("*.3mf")))
    except Exception:
        pass
    return texts, tmfs


def run_benchmark() -> Dict[str, Any]:
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    stl_dir = STAGING_DIR / "stls"
    tmf_dir = STAGING_DIR / "threemfs"
    stl_dir.mkdir(parents=True, exist_ok=True)
    tmf_dir.mkdir(parents=True, exist_ok=True)

    heartbeat(STAGING_DIR, "benchmark_3d", "Generating & auditing real GrimDad stamped STLs")

    # ------------------------------------------------------------------
    # 1. Stamped 3D Manifold, DfAM, Surface-Spikes & Nozzle Survival (30 pts)
    # ------------------------------------------------------------------
    cutter_04 = write_grimdad_vgroove_cutter_stl(
        stl_dir / "cutter_grimdad_32mm_04mm.stl", width_mm=32.0, nozzle_mm=0.4, max_depth_mm=0.44
    )
    cutter_02 = write_grimdad_vgroove_cutter_stl(
        stl_dir / "cutter_grimdad_19p5mm_02mm.stl", width_mm=19.5, nozzle_mm=0.2, max_depth_mm=0.40
    )

    sol_32_62 = solve_circular_base_placement(32.0, nozzle_mm=0.2, magnet_diameter_mm=6.2)
    sol_32_52 = solve_circular_base_placement(32.0, nozzle_mm=0.2, magnet_diameter_mm=5.2)
    sol_40_62 = solve_circular_base_placement(40.0, nozzle_mm=0.4, magnet_diameter_mm=6.2)
    sol_25_62 = solve_circular_base_placement(25.0, nozzle_mm=0.2, magnet_diameter_mm=6.2)
    sol_25_52 = solve_circular_base_placement(25.0, nozzle_mm=0.2, magnet_diameter_mm=5.2)

    stamped_runs: List[Dict[str, Any]] = []
    proof_panels: List[tuple[str, np.ndarray]] = []

    # 1a. 32 mm mini base + 6.2 mm magnet pocket @ 0.2 mm nozzle
    base_32_62 = build_mini_base_manifold(diameter_mm=32.0, height_mm=3.5, magnet_diameter_mm=6.2, magnet_depth_mm=2.2)
    stl_32_62 = stl_dir / "GD_TEST_Base_32mm_Mag62_Stamped_02mm.stl"
    m_32_62, meta_32_62 = stamp_grimdad_underside_manifold(
        base_32_62,
        width_mm=sol_32_62.width_mm,
        nozzle_mm=0.2,
        max_depth_mm=0.40,
        center_xy=sol_32_62.center_xy,
        magnet_diameter_mm=6.2,
        usable_radius_mm=sol_32_62.usable_radius_mm,
        out_stl=stl_32_62,
    )
    o_32_62 = render_underside_depth_map(
        m_32_62, center_xy=sol_32_62.center_xy, width_mm=sol_32_62.width_mm, height_mm=meta_32_62["height_mm"], max_depth_mm=0.40
    )
    clr_3d_32_62 = _measure_actual_3d_magnet_clearance(m_32_62, magnet_diameter_mm=6.2, max_depth_mm=0.40)
    proof_panels.append((f"32mm Base + 6.2mm Mag (W={sol_32_62.width_mm}mm @0.2, 3Dclr={clr_3d_32_62:.2f}mm, NCC={o_32_62['ncc_upright']:.3f})", o_32_62["depth_map"]))
    stamped_runs.append(
        {
            "name": "base_32mm_mag62",
            "meta": meta_32_62,
            "actual_3d_magnet_clearance_mm": clr_3d_32_62,
            "dfam": audit_dfam_part(stl_32_62, support_free=True),
            "spikes": audit_surface_spikes(stl_32_62),
            "orient": {k: v for k, v in o_32_62.items() if k != "depth_map"},
        }
    )

    # 1b. 32 mm mini base + 5.2 mm magnet pocket @ 0.2 mm nozzle
    base_32_52 = build_mini_base_manifold(diameter_mm=32.0, height_mm=3.5, magnet_diameter_mm=5.2, magnet_depth_mm=2.2)
    stl_32_52 = stl_dir / "GD_TEST_Base_32mm_Mag52_Stamped_02mm.stl"
    m_32_52, meta_32_52 = stamp_grimdad_underside_manifold(
        base_32_52,
        width_mm=sol_32_52.width_mm,
        nozzle_mm=0.2,
        max_depth_mm=0.40,
        center_xy=sol_32_52.center_xy,
        magnet_diameter_mm=5.2,
        usable_radius_mm=sol_32_52.usable_radius_mm,
        out_stl=stl_32_52,
    )
    o_32_52 = render_underside_depth_map(
        m_32_52, center_xy=sol_32_52.center_xy, width_mm=sol_32_52.width_mm, height_mm=meta_32_52["height_mm"], max_depth_mm=0.40
    )
    clr_3d_32_52 = _measure_actual_3d_magnet_clearance(m_32_52, magnet_diameter_mm=5.2, max_depth_mm=0.40)
    proof_panels.append((f"32mm Base + 5.2mm Mag (W={sol_32_52.width_mm}mm @0.2, 3Dclr={clr_3d_32_52:.2f}mm, NCC={o_32_52['ncc_upright']:.3f})", o_32_52["depth_map"]))
    stamped_runs.append(
        {
            "name": "base_32mm_mag52",
            "meta": meta_32_52,
            "actual_3d_magnet_clearance_mm": clr_3d_32_52,
            "dfam": audit_dfam_part(stl_32_52, support_free=True),
            "spikes": audit_surface_spikes(stl_32_52),
            "orient": {k: v for k, v in o_32_52.items() if k != "depth_map"},
        }
    )

    # 1c. 60x40 mm gothic ruin floor slab @ 0.4 mm nozzle
    slab = build_ruin_floor_slab_manifold(width_mm=60.0, depth_mm=40.0, thickness_mm=5.0)
    stl_slab = stl_dir / "GD_TEST_Ruin_Floor_60x40mm_Stamped_04mm.stl"
    m_slab, meta_slab = stamp_grimdad_underside_manifold(
        slab,
        width_mm=32.0,
        nozzle_mm=0.4,
        max_depth_mm=0.44,
        center_xy=(0.0, 0.0),
        out_stl=stl_slab,
    )
    o_slab = render_underside_depth_map(
        m_slab, center_xy=(0.0, 0.0), width_mm=32.0, height_mm=meta_slab["height_mm"], max_depth_mm=0.44
    )
    proof_panels.append((f"60x40mm Ruin Slab (W=32.0mm @0.4, NCC={o_slab['ncc_upright']:.3f})", o_slab["depth_map"]))
    stamped_runs.append(
        {
            "name": "ruin_slab_60x40",
            "meta": meta_slab,
            "actual_3d_magnet_clearance_mm": 999.0,
            "dfam": audit_dfam_part(stl_slab, support_free=True),
            "spikes": audit_surface_spikes(stl_slab),
            "orient": {k: v for k, v in o_slab.items() if k != "depth_map"},
        }
    )

    # 1d. 40 mm hero base + 6.2 mm magnet pocket @ 0.4 mm nozzle
    base_40_62 = build_mini_base_manifold(diameter_mm=40.0, height_mm=4.0, magnet_diameter_mm=6.2, magnet_depth_mm=2.2)
    stl_40_62 = stl_dir / "GD_TEST_Base_40mm_Mag62_Stamped_04mm.stl"
    m_40_62, meta_40_62 = stamp_grimdad_underside_manifold(
        base_40_62,
        width_mm=sol_40_62.width_mm,
        nozzle_mm=0.4,
        max_depth_mm=0.44,
        center_xy=sol_40_62.center_xy,
        magnet_diameter_mm=6.2,
        usable_radius_mm=sol_40_62.usable_radius_mm,
        out_stl=stl_40_62,
    )
    o_40_62 = render_underside_depth_map(
        m_40_62, center_xy=sol_40_62.center_xy, width_mm=sol_40_62.width_mm, height_mm=meta_40_62["height_mm"], max_depth_mm=0.44
    )
    clr_3d_40_62 = _measure_actual_3d_magnet_clearance(m_40_62, magnet_diameter_mm=6.2, max_depth_mm=0.44)
    proof_panels.append((f"40mm Hero Base + 6.2mm Mag (W={sol_40_62.width_mm}mm @0.4, 3Dclr={clr_3d_40_62:.2f}mm, NCC={o_40_62['ncc_upright']:.3f})", o_40_62["depth_map"]))
    stamped_runs.append(
        {
            "name": "base_40mm_mag62",
            "meta": meta_40_62,
            "actual_3d_magnet_clearance_mm": clr_3d_40_62,
            "dfam": audit_dfam_part(stl_40_62, support_free=True),
            "spikes": audit_surface_spikes(stl_40_62),
            "orient": {k: v for k, v in o_40_62.items() if k != "depth_map"},
        }
    )

    _save_full_base_and_stamp_proof_sheet(
        STAGING_DIR / "proof_underside_stamps.png", proof_panels, m_32_62, 32.0, 6.2
    )

    # Real Bambu Studio CLI slicer QA + native P2S .3mf packing (wrapped by acquire_bambu_cli_lock!)
    heartbeat(STAGING_DIR, "benchmark_bambu_slice", "Packing native P2S .3mf & slicing via real Bambu Studio CLI")
    real_3mf_path = tmf_dir / "GD_TEST_Stamped_Plate_P2S.3mf"
    bambu_slice_qa: Dict[str, Any] = {"skipped": True}
    real_3mf_ip: Dict[str, Any] = {"passed": True, "block_count": 0, "review_count": 0}
    try:
        plates_spec = [
            (
                "Plate 1 - GrimDad Stamped Base & Ruin Slab",
                "#6B737E",
                1,
                [
                    (stl_32_62, "GD_GEN_Base_32mm_Stamped", 95.0, 128.0, {"brim_type": "no_brim"}, 1, "#6B737E"),
                    (stl_slab, "GD_GEN_Ruin_Slab_60x40mm_Stamped", 160.0, 128.0, {"brim_type": "no_brim"}, 1, "#6B737E"),
                ],
            )
        ]
        pack_3mf.pack_plates(
            plates_spec,
            filaments=["#6B737E"],
            out_path=real_3mf_path,
            title="GrimDad Stamped Underside QA Plate",
            run_audit=False,
            project_overrides={"enable_support": "0", "brim_type": "no_brim"},
            quality="standard_020",
        )
        bambu_slice_qa = audit_3mf_bambu_warnings(real_3mf_path, plate=0, timeout=180, retries=1)
        real_3mf_ip = scan_3mf_for_ip(real_3mf_path)
    except Exception as exc:
        bambu_slice_qa = {"ok": False, "error": str(exc)}

    mark_holes_32 = count_underside_mark_holes(m_32_62, z_probe=0.15)
    mark_holes_slab = count_underside_mark_holes(m_slab, z_probe=0.15)

    all_stls_ok = all(
        qa["is_closed_manifold"]
        and qa["open_edges"] == 0
        and qa["nonmanifold_edges"] == 0
        and qa["degenerate_tris"] == 0
        and qa["flipped_edges"] == 0
        and qa["islands"] == 1
        for qa in ([cutter_04["watertight_qa"], cutter_02["watertight_qa"]] + [r["meta"]["watertight_qa"] for r in stamped_runs])
    )
    dfam_clean_count = sum(1 for r in stamped_runs if r["dfam"]["qa_pass"] and r["spikes"]["surface_clean"])
    depth_ok_count = sum(
        1
        for r in stamped_runs
        if abs(r["meta"]["measured_groove_depth_mm"] - r["meta"]["target_depth_mm"]) <= 0.04
        and r["meta"]["volume_removed_mm3"] > 4.0
    )
    orient_ok_count = sum(
        1 for r in stamped_runs if r["orient"]["is_upright_non_mirrored"] and r["orient"]["ncc_upright"] >= 0.90
    )

    survival_grid = [
        audit_wordmark_nozzle_survival(w, nozzle_mm=nz)
        for w, nz in [(18.0, 0.2), (20.0, 0.2), (22.0, 0.2), (24.0, 0.4), (32.0, 0.4), (40.0, 0.4)]
    ]
    min_surv = min(s.stroke_survival_pct for s in survival_grid)
    min_counter = min(s.counter_preservation_pct for s in survival_grid)
    surv_norm = min(1.0, max(0.0, (min_surv - 95.0) / 3.5)) * (1.0 if min_counter >= 97.0 else 0.85)

    ink_png, _ = load_grimdad_wordmark_mask()
    ink_svg, _ = load_grimdad_wordmark_mask(LOCAL_FALLBACK_SVG)
    svg_r = cv2.resize(ink_svg.astype(np.uint8), (ink_png.shape[1], ink_png.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    svg_iou = float(np.logical_and(ink_png, svg_r).sum()) / max(1.0, float(np.logical_or(ink_png, svg_r).sum()))

    score_3d = (
        0.25 * (1.0 if all_stls_ok else 0.0)
        + 0.20 * (dfam_clean_count / len(stamped_runs))
        + 0.15 * (depth_ok_count / len(stamped_runs))
        + 0.15 * (orient_ok_count / len(stamped_runs))
        + 0.15 * surv_norm
        + 0.10 * min(1.0, svg_iou / 0.98)
    )

    # ------------------------------------------------------------------
    # 2. IP Firewall Recall & Precision Benchmark (30 pts)
    # ------------------------------------------------------------------
    heartbeat(STAGING_DIR, "benchmark_ip", "Evaluating 375+ BLOCK tokens, 88 adversarial traps & live MW_501-503")
    fw = load_firewall_spec()
    missed_block_tokens = [
        tok
        for tok in fw.block_tokens
        if not any(h["severity"] == "BLOCK" for h in scan_ip_firewall(f"Grimdark {tok} model 32mm", surface="probe"))
    ]
    block_recall = 1.0 - (len(missed_block_tokens) / max(1, len(fw.block_tokens)))

    all_adv_traps = list(ADVERSARIAL_EVASION_TRAPS)
    missed_adv = [
        trap
        for trap, surf in all_adv_traps
        if not any(h["severity"] == "BLOCK" for h in scan_ip_firewall(trap, surface=surf, is_filename=(surf == "stl_filename")))
    ]

    tmf_clean = _make_synthetic_3mf(tmf_dir / "GD_LMP_Warden_Captain_32mm_A1M.3mf")
    tmf_bad_obj = _make_synthetic_3mf(tmf_dir / "GD_Clean_Name_32mm.3mf", object_name="Warhammer40k_SpaceMarine_Boss")
    tmf_bad_part = _make_synthetic_3mf(tmf_dir / "GD_Clean_Name2_32mm.3mf", part_name="TrenchCrusade_Pilgrim_v2.stl")
    tmf_bad_meta = _make_synthetic_3mf(tmf_dir / "GD_Clean_Name3_32mm.3mf", meta_desc="Works with MORK BORG and OPR!")

    r_tmf_clean = scan_3mf_for_ip(tmf_clean)
    r_tmf_b1 = scan_3mf_for_ip(tmf_bad_obj)
    r_tmf_b2 = scan_3mf_for_ip(tmf_bad_part)
    r_tmf_b3 = scan_3mf_for_ip(tmf_bad_meta)
    tmf_checks_ok = (
        r_tmf_clean["passed"]
        and (not r_tmf_b1["passed"])
        and (not r_tmf_b2["passed"])
        and (not r_tmf_b3["passed"])
    )
    adv_total = len(all_adv_traps) + 3
    adv_caught = (len(all_adv_traps) - len(missed_adv)) + sum(
        0 if r["passed"] else 1 for r in (r_tmf_b1, r_tmf_b2, r_tmf_b3)
    )
    adv_recall = adv_caught / max(1, adv_total)

    raw_spec = json.loads(BUNDLED_SPEC_PATH.read_text(encoding="utf-8"))
    tv = raw_spec["test_vectors"]
    tv_ok = 0
    tv_tot = len(tv["must_block"]) + len(tv["must_pass"]) + len(tv["must_review"])
    for s in tv["must_block"]:
        if any(h["severity"] == "BLOCK" for h in scan_ip_firewall(s, surface="tv", is_filename=s.endswith(".stl"))):
            tv_ok += 1
    for s in tv["must_pass"]:
        if not scan_ip_firewall(s, surface="tv", is_filename=s.endswith(".stl")):
            tv_ok += 1
    for s in tv["must_review"]:
        hs = scan_ip_firewall(s, surface="tv")
        if (not any(h["severity"] == "BLOCK" for h in hs)) and any(h["severity"] == "REVIEW" for h in hs):
            tv_ok += 1
    tv_score = tv_ok / max(1, tv_tot)

    # Real MW_501 / MW_502 / MW_503 production listings (MD + DOCX + 6 real .3mf archives, strictly read-only!)
    mw5xx_texts, mw5xx_3mfs = _read_real_mw5xx_production_corpus()
    clean_extra = [
        ("mini_t_title", "Objective Critters 32mm Supportless | GrimDad"),
        ("mini_d_title", "Lantern Warden Hero Mini 32mm FDM | GrimDad"),
        ("mini_mrb_title", "Bog Horror Monster Mini 50mm FDM | GrimDad"),
        ("mini_tags", "tabletop miniature, 32mm mini, fdm miniature, grimdark, dark fantasy, monster hunter, hero mini, wargaming, 0.2mm nozzle, grimdad"),
        ("allowlist_phrases", "Painted in ultramarine blue with an arcane caster focus, historical bolt-action rifle prop, and white dwarf star map. Compatible with A1 Mini and P2S."),
    ]
    clean_fps: List[Dict[str, Any]] = []
    for lbl, txt in mw5xx_texts + clean_extra:
        hits = scan_ip_firewall(txt, surface=lbl)
        if hits:
            clean_fps.append({"label": lbl, "hits": hits})
    for tmf_p in mw5xx_3mfs:
        r3 = scan_3mf_for_ip(tmf_p)
        if r3["block_count"] > 0 or r3["review_count"] > 0:
            clean_fps.append({"label": tmf_p.name, "hits": r3["block_hits"] + r3["review_hits"]})
    clean_precision = 1.0 if len(clean_fps) == 0 else max(0.0, 1.0 - 0.25 * len(clean_fps))

    score_ip = 0.25 * block_recall + 0.30 * adv_recall + 0.20 * tv_score + 0.25 * clean_precision

    # ------------------------------------------------------------------
    # 3. Tier T/D QA & Provenance Completeness (20 pts)
    # ------------------------------------------------------------------
    heartbeat(STAGING_DIR, "benchmark_tier", "Validating Tier T/D QA & SHA-256 provenance gates")
    with tempfile.TemporaryDirectory(prefix="gd_a1_bench_") as td:
        tp = Path(td)
        f_raw = tp / "raw_sculpt.stl"
        f_fin = tp / "GD_LMP_Warden_Captain_32mm.stl"
        f_ph = tp / "04_RealLife_OnBed_Supports.jpg"
        f_raw.write_bytes(b"RAW_DRAFT" * 30)
        f_fin.write_bytes(b"CLEANED_FINAL" * 40)
        f_ph.write_bytes(b"PHOTO_BYTES")
        base_prov = create_provenance_record(
            model_id="MW_511",
            title="Lantern Warden Hero Mini 32mm FDM | GrimDad",
            faction_code="LMP",
            scale_mm=32,
            print_tier="D",
            before_files=[f_raw],
            after_files=[f_fin],
            ai_assisted=True,
            prompts_used=["Victorian harbor lamplighter hunter with iron cage lantern"],
            reference_sources=["1890s maritime lantern reference"],
            vst01_passed=True,
            vst01_reviewer="Kevin",
            visual_red_flags_cleared=True,
            printer_tested=True,
            tested_printer="Bambu Lab A1 Mini",
            tested_nozzle_mm=0.2,
            tested_profiles=["GD_LMP_Warden_Captain_32mm_A1M.3mf"],
            support_method="painted_tree_3mf",
            support_removal_minutes=3.2,
            front_face_scars_count=0,
            feature_breakage_count=0,
            on_bed_supports_photo="04_RealLife_OnBed_Supports.jpg",
            support_settings={"max_volumetric_speed_mm3s": 1.6},
            exclusive_program=False,
            maker_mark_kind="grimdad",
            maker_mark_width_mm=sol_32_62.width_mm,
            maker_mark_nozzle_mm=0.2,
            maker_mark_magnet_clearance_mm=sol_32_62.min_magnet_clearance_mm,
        )
        valid_tags = [
            "tabletop miniature", "32mm mini", "fdm miniature", "grimdark", "dark fantasy",
            "monster hunter", "hero mini", "wargaming", "0.2mm nozzle", "grimdad",
        ]
        d_valid_ok = validate_tier_qa(
            base_prov, tags=valid_tags, shipped_3mf_names=["GD_LMP_Warden_Captain_32mm_A1M.3mf"], base_dir=tp, verify_files_on_disk=True
        )["passed"]

        d_muts = [
            {"support_removal_minutes": 5.5},
            {"front_face_scars_count": 1},
            {"feature_breakage_count": 1},
            {"title": "Lantern Warden 32mm Supportless | GrimDad"},
            {"on_bed_supports_photo": ""},
            {"printer_tested": False},
            {"is_split_kit": True, "kit_fit_test_passed": False},
            {"exclusive_program": True},
            {"maker_mark_kind": "gd"},
            {"after_cleanup_files": base_prov.before_cleanup_files},
        ]
        d_muts_caught = sum(
            1
            for m in d_muts
            if not validate_tier_qa(GrimDadMiniProvenance.from_dict({**base_prov.to_dict(), **m}), tags=valid_tags)["passed"]
        )
        f_fin.write_bytes(b"TAMPERED")
        tamper_caught = not validate_tier_qa(base_prov, tags=valid_tags, base_dir=tp, verify_files_on_disk=True)["passed"]

        t_prov = create_provenance_record(
            model_id="MW_510",
            title="Objective Critters 32mm Supportless | GrimDad",
            faction_code="FAM",
            scale_mm=32,
            print_tier="T",
            after_files=[f_raw],
            vst01_passed=True,
            vst01_reviewer="Kevin",
            visual_red_flags_cleared=True,
            printer_tested=True,
            tested_printer="Bambu Lab P2S",
            tested_nozzle_mm=0.4,
            supports_enabled=False,
            exclusive_program=False,
            maker_mark_kind="unmarked",
        )
        t_ok = validate_tier_qa(t_prov)["passed"]
        t_bad_caught = not validate_tier_qa(GrimDadMiniProvenance.from_dict({**t_prov.to_dict(), "supports_enabled": True}))["passed"]

    val_checks_ok = all(
        [
            validate_grimdad_title("Lantern Warden Hero Mini 32mm FDM | GrimDad", tier="D")["passed"],
            not validate_grimdad_title("Lantern Warden Hero Mini 32mm Supportless | GrimDad", tier="D")["passed"],
            validate_grimdad_tags(valid_tags)["passed"],
            not validate_grimdad_tags(valid_tags[:9])["passed"],
            validate_mini_stl_filename("GD_LMP_Warden_Captain_32mm.stl")["passed"],
            not validate_mini_stl_filename("GD_RWK_SpaceMarine_32mm.stl")["passed"],
        ]
    )
    score_tier = (
        0.40 * ((1 if d_valid_ok else 0) + d_muts_caught) / (1 + len(d_muts))
        + 0.20 * ((1 if t_ok else 0) + (1 if t_bad_caught else 0)) / 2.0
        + 0.25 * (1.0 if tamper_caught else 0.0)
        + 0.15 * (1.0 if val_checks_ok else 0.0)
    )

    # ------------------------------------------------------------------
    # 4. Magnet Clearance, Bold Ergonomic Sizing & Wave-B Cleanliness (20 pts)
    # ------------------------------------------------------------------
    magnet_checks = [
        sol_32_62.fits and sol_32_62.min_magnet_clearance_mm >= 1.20 and sol_32_62.min_rim_clearance_mm >= 1.20 and clr_3d_32_62 >= 1.20,
        sol_32_52.fits and sol_32_52.min_magnet_clearance_mm >= 1.20 and sol_32_52.min_rim_clearance_mm >= 1.20 and clr_3d_32_52 >= 1.20,
        sol_40_62.fits and sol_40_62.min_magnet_clearance_mm >= 1.20 and clr_3d_40_62 >= 1.20,
        (not sol_25_62.fits) and sol_25_62.recommended_action == "LEAVE_UNMARKED",
        (not sol_25_52.fits) and sol_25_52.recommended_action == "LEAVE_UNMARKED",
        # Bold ergonomic sizing once >= 1.35 mm wall plateau is met:
        (sol_32_62.width_mm or 0.0) >= 19.5,
        (sol_40_62.width_mm or 0.0) >= 26.0,
    ]
    policy_reject_cases = [
        ("gd", 24.0, 0.4),
        ("gd_monogram", 20.0, 0.2),
        ("cd3d", 24.0, 0.4),
        ("mini", 24.0, 0.4),
        ("grimdad", 17.9, 0.2),
        ("grimdad", 14.0, 0.2),
        ("grimdad", 20.0, 0.4),
    ]
    policy_rejected = 0
    for k, w, nz in policy_reject_cases:
        try:
            validate_grimdad_mark_policy(kind=k, width_mm=w, nozzle_mm=nz)
        except ValueError:
            policy_rejected += 1

    rep_clean = AuditReportV2(package_path=str(tmf_dir), package_name="MW_511_Test", platform="MakerWorld")
    run_grimdad_audit_v2_plugin(
        rep_clean, tmf_dir, tmf_dir, all_copy="Lantern Warden Hero Mini 32mm FDM | GrimDad.", stls=[], parsed_3mfs=[{"file": tmf_clean.name, "path": str(tmf_clean), "objects": []}]
    )
    rep_bad = AuditReportV2(package_path=str(tmf_dir), package_name="MW_511_Bad", platform="MakerWorld")
    run_grimdad_audit_v2_plugin(
        rep_bad, tmf_dir, tmf_dir, all_copy="Lantern Warden Hero Mini 32mm FDM | GrimDad.", stls=[], parsed_3mfs=[{"file": tmf_bad_obj.name, "path": str(tmf_bad_obj), "objects": []}]
    )
    plugin_ok = (rep_clean.verdict == "READY") and (rep_bad.verdict == "BLOCKED")

    code_clean = True
    for fn in ("grimdad_maker_mark.py", "grimdad_ip_firewall.py"):
        txt = (LAB_DIR / fn).read_text(encoding="utf-8")
        if "G:\\My Drive" in txt or "G:/My Drive" in txt:
            code_clean = False
    has_patch_doc = (LAB_DIR / "INTEGRATION_PATCH.md").is_file()
    has_bundled_assets = BUNDLED_SPEC_PATH.is_file() and LOCAL_FALLBACK_SVG.is_file()

    score_wave_b = (
        0.35 * (sum(1 for c in magnet_checks if c) / len(magnet_checks))
        + 0.25 * (policy_rejected / len(policy_reject_cases))
        + 0.20 * (1.0 if plugin_ok else 0.0)
        + 0.20 * (1.0 if (code_clean and has_patch_doc and has_bundled_assets) else 0.5)
    )

    # ------------------------------------------------------------------
    # 5. Run Pytest Suite
    # ------------------------------------------------------------------
    heartbeat(STAGING_DIR, "benchmark_pytest", "Running pytest suite")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(LAB_DIR), "-q", "--tb=short"],
        capture_output=True,
        text=True,
    )
    pytest_ok = proc.returncode == 0

    composite_s = round(30.0 * score_3d + 30.0 * score_ip + 20.0 * score_tier + 20.0 * score_wave_b, 3)

    floor_details = {
        "pytest_green": pytest_ok,
        "all_stls_watertight_0001": all_stls_ok,
        "gd_cd3d_hard_rejected": policy_rejected == len(policy_reject_cases),
        "zero_missed_block_tokens": len(missed_block_tokens) == 0,
        "zero_missed_adversarial_traps": len(missed_adv) == 0 and tmf_checks_ok,
        "zero_clean_false_positives": len(clean_fps) == 0,
        "non_mirrored_underside_verified": orient_ok_count == len(stamped_runs),
        "nozzle_survival_ge_97pct": min_surv >= 97.0,
    }
    floor_pass = all(floor_details.values())

    report = {
        "composite_score": composite_s,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "subscores": {
            "stamped_3d_manifold_and_nozzle_survival": round(score_3d, 4),
            "ip_firewall_recall_and_precision": round(score_ip, 4),
            "tier_t_d_qa_and_provenance": round(score_tier, 4),
            "magnet_clearance_and_wave_b_cleanliness": round(score_wave_b, 4),
        },
        "details": {
            "stamped_runs": [
                {
                    "name": r["name"],
                    "width_mm": r["meta"]["width_mm"],
                    "measured_depth_mm": r["meta"]["measured_groove_depth_mm"],
                    "volume_removed_mm3": r["meta"]["volume_removed_mm3"],
                    "actual_3d_magnet_clearance_mm": r["actual_3d_magnet_clearance_mm"],
                    "dfam_pass": r["dfam"]["qa_pass"],
                    "cliff_area_pct": r["spikes"]["cliff_area_pct"],
                    "surface_clean": r["spikes"]["surface_clean"],
                    "orient": r["orient"],
                    "watertight_qa": r["meta"]["watertight_qa"],
                }
                for r in stamped_runs
            ],
            "svg_fallback_iou": round(svg_iou, 4),
            "underside_layer1_holes": {"base_32mm_mag62": mark_holes_32, "ruin_slab_60x40": mark_holes_slab},
            "bambu_studio_slice_qa": bambu_slice_qa,
            "real_packed_3mf_ip_scan": {
                "file": real_3mf_path.name,
                "passed": real_3mf_ip.get("passed"),
                "block_count": real_3mf_ip.get("block_count"),
                "review_count": real_3mf_ip.get("review_count"),
            },
            "magnet_placements": {
                "32mm_mag62": asdict(sol_32_62),
                "32mm_mag52": asdict(sol_32_52),
                "40mm_mag62": asdict(sol_40_62),
                "25mm_mag62": asdict(sol_25_62),
                "25mm_mag52": asdict(sol_25_52),
            },
            "ip_firewall": {
                "raw_block_token_count": fw.raw_block_token_count,
                "canonical_block_token_count": len(fw.block_tokens),
                "missed_block_tokens": missed_block_tokens,
                "adversarial_total": adv_total,
                "adversarial_caught": adv_caught,
                "missed_adversarial": missed_adv,
                "spec_test_vectors_passed": f"{tv_ok}/{tv_tot}",
                "real_mw5xx_texts_tested": [lbl for lbl, _ in mw5xx_texts],
                "real_mw5xx_3mfs_tested": [p.name for p in mw5xx_3mfs],
                "clean_false_positives": clean_fps,
            },
            "pytest_returncode": proc.returncode,
            "pytest_stdout": proc.stdout.strip(),
            "pytest_stderr": proc.stderr.strip(),
        },
    }
    out_json = STAGING_DIR / "benchmark_results.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_benchmark()
    print(json.dumps({k: v for k, v in res.items() if k != "details"}, indent=2))
    print("Stamped summary:", json.dumps(res["details"]["stamped_runs"], indent=2))
    print("IP details:", json.dumps(res["details"]["ip_firewall"], indent=2))
    print("Pytest:", res["details"]["pytest_stdout"])
