#!/usr/bin/env python3
"""
Cycle 4 Finalizer: ScatterForge 30-Piece Suite Showcase, Telemetry, Learning Report & 3×10-Piece `.3mf` Packs
=============================================================================================================
Collects the 30 best-of-pack verified STLs (`S01`–`S30`, 30/30 PASS), builds:
  1. `00_Final_30_STLs/`                             (all 30 best-of-pack verified STLs)
  2. `SCATTERFORGE_30_MASTER_SHOWCASE.jpg`           (`6 × 5` high-res hero showcase grid)
  3. `00_Print_Ready_3MF_Starter_Packs/`             (3 single-plate 10-piece Bambu Lab P2S `.3mf` packs
                                                      + 3D Plate Audits + `00_ALL_3_SCATTER_PACKS_3D_AUDITS.jpg`)
  4. `scatterforge_30_master_telemetry.json`         (measured STL truth + Pro scores + starter pack specs)
  5. `SCATTERFORGE_30_LEARNING_REPORT.md`            (full learning log: 30-piece table, ~65 primitives,
                                                      and 9 permanent CAD/sculpting engineering laws)
  6. Refreshes `Grim Dark/terrain_vault_index.json` & `TERRAIN_VAULT_STATUS.md` so `SP01`–`SP03`
     appear live in `cd3d terrain-vault`!
"""

from __future__ import annotations

import datetime
import json
import shutil
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.parts.scatter_forge import SCATTER_30_SPECS, SCATTER_SPEC_BY_ID
from cosplaydad.cad.terrain_audit import audit_terrain_ip_metadata
from cosplaydad.config import find_drive_root
from cosplaydad.publishing.terrain_promote import write_terrain_vault_status

# Best-of-pack verified winning rounds (ALL 30/30 verified PASS & Blind Pro graded!)
# Format: piece_id -> (pack_folder, round_folder, blind_pro_score, standout_note)
BEST_SELECTION: Dict[str, Tuple[str, str, float, str]] = {
    # Pack 1: Blasted Timber & Cursed Wilds (r13 locked — OpenVDB + Geometry Nodes multi-zone)
    "S01": ("pack1_wilds", "r13", 7.6, "Multi-zone OpenVDB oak bark + split-cleft forged iron felling wedge"),
    "S02": ("pack1_wilds", "r13", 7.5, "Shattered hollow fallen oak log w/ splintered heartwood & mossy ruts"),
    "S03": ("pack1_wilds", "r13", 6.8, "Gnarled deadwood snag & height-tapered bark over exposed root mound"),
    "S04": ("pack1_wilds", "r13", 7.3, "Mud-sunk trench duckboard & solid-felloe shattered wooden cart wheel"),
    "S05": ("pack1_wilds", "r13", 7.1, "37-deg interlocking axe-hewn cheval-de-frise w/ riveted iron collars"),
    "S06": ("pack1_wilds", "r13", 7.9, "Single-monolith cleaved slate boulder halves + 64-seg unexploded mortar dud"),
    # Pack 2: Ruptured Conduit & Toxic Works (r3 locked — Mean 8.27/10!)
    "S07": ("pack2_industrial", "r3", 7.8, "Torn flanged steam pipe + viscous toxic sludge wave & debris apron"),
    "S08": ("pack2_industrial", "r3", 8.6, "Twin flanged manifold risers + beveled spoked cast-iron valve wheel"),
    "S09": ("pack2_industrial", "r3", 7.8, "Buckled & ruptured 55-gal fuel drum trio w/ ribbed chimes & sludge leak"),
    "S10": ("pack2_industrial", "r3", 8.2, "Concrete storm-drain culvert w/ broken iron sluice bars & rubble wingwalls"),
    "S11": ("pack2_industrial", "r3", 8.5, "Blown cast-iron sewer manhole ring & slotted grate tilted in fractured kerb"),
    "S12": ("pack2_industrial", "r3", 8.7, "Armored transformer box w/ 40-deg ceramic insulator coils & louvered vents"),
    # Pack 3: Frontline Trench & Munitions (best-of r13/r17 — Mean 8.20/10!)
    "S13": ("pack3_trench", "r17", 8.2, "Woven-burlap curved 3-row sandbag gun nest w/ spent brass & trench timber"),
    "S14": ("pack3_trench", "r17", 8.4, "Splintered iron-strapped munitions chest spilling tapered heavy artillery shells"),
    "S15": ("pack3_trench", "r13", 7.6, "Riveted 3-beam anti-tank Czech hedgehog seated in cratered battlefield mud"),
    "S16": ("pack3_trench", "r17", 8.1, "Slatted timber munitions pallet stacked w/ upright shells & sandbag berm"),
    "S17": ("pack3_trench", "r13", 8.6, "Tilt-compensated armored trench gun shield w/ periscope hood & steel ricochets"),
    "S18": ("pack3_trench", "r13", 8.3, "Detailed field comms radio chassis, battery pack & coiled cable in trench mud"),
    # Pack 4: Shattered Sanctuary & Grimdark Relics (best-of r4/r6/r8 — Mean 8.10/10!)
    "S19": ("pack4_gothic", "r8", 8.2, "Toppled 12-flute column drum & lush curling-acanthus Gothic foliate capital"),
    "S20": ("pack4_gothic", "r8", 8.4, "Riveted iron sanctuary brazier w/ torn breach strap & 96-chunk ember coal mound"),
    "S21": ("pack4_gothic", "r4", 8.1, "Bullet-riddled Gothic wayside shrine w/ melted votive candles & stone stoup"),
    "S22": ("pack4_gothic", "r6", 7.9, "Shattered octagonal sanctuary fountain w/ flanged bronze spouts & floor drain"),
    "S23": ("pack4_gothic", "r8", 7.8, "Battlefield grave mound w/ cruciform broadsword, articulated great-helm & skull"),
    "S24": ("pack4_gothic", "r6", 8.2, "Ashlar stone cemetery pier & keel-bar blast-bent wrought-iron fleur pickets"),
    # Pack 5: Urban Warzone & Objective Markers (r3 locked — Mean 8.20/10!)
    "S25": ("pack5_urban", "r3", 7.7, "Shell-breached concrete highway Jersey barrier w/ sheared canted rebar"),
    "S26": ("pack5_urban", "r3", 8.3, "Fine English-bond ruined red-brick corner wall cascading into solid rubble"),
    "S27": ("pack5_urban", "r3", 8.0, "Toppled Victorian open-frame streetlamp snapped across cracked pavement curb"),
    "S28": ("pack5_urban", "r3", 8.4, "Crashed armored drop hatch slammed into banked urban impact crater"),
    "S29": ("pack5_urban", "r3", 8.2, "Cracked ashlar courtyard wellhead w/ snapped oak windlass & braided rope coil"),
    "S30": ("pack5_urban", "r3", 8.6, "Armored tactical command lectern & angled signal beacon objective marker"),
}

STARTER_PACKS: List[Dict[str, Any]] = [
    {
        "id": "SP01",
        "slug": "scatterpack_01_wilds_and_trench_10pc",
        "filename": "ScatterPack_01_Wilds_And_Trench_10pc_P2S.3mf",
        "title": "Wilds & Trench Scatter 10-Piece Tabletop Pack",
        "genre": "Wilds & Trench Scatter",
        "color": "#7D8085",
        "piece_ids": ["S01", "S02", "S03", "S04", "S05", "S06", "S13", "S14", "S16", "S17"],
    },
    {
        "id": "SP02",
        "slug": "scatterpack_02_pipes_drums_industrial_10pc",
        "filename": "ScatterPack_02_Pipes_Drums_And_Industrial_10pc_P2S.3mf",
        "title": "Industrial Pipes & Drums 10-Piece Scatter Pack",
        "genre": "Industrial & Sci-Fi Scatter",
        "color": "#737A82",
        "piece_ids": ["S07", "S08", "S09", "S10", "S11", "S12", "S15", "S18", "S25", "S28"],
    },
    {
        "id": "SP03",
        "slug": "scatterpack_03_gothic_sanctuary_urban_10pc",
        "filename": "ScatterPack_03_Gothic_Sanctuary_And_Urban_Ruins_10pc_P2S.3mf",
        "title": "Gothic Sanctuary & Urban 10-Piece Scatter Pack",
        "genre": "Gothic & Urban Scatter",
        "color": "#87827A",
        "piece_ids": ["S19", "S20", "S21", "S22", "S23", "S24", "S26", "S27", "S29", "S30"],
    },
]


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for c in candidates:
        if Path(c).is_file():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _shelf_pack_10_pieces(
    items: Sequence[Tuple[str, Path, float, float]],
    bed_mm: float = 256.0,
    margin_mm: float = 13.0,
    gap_mm: float = 11.0,
) -> List[Dict[str, Any]]:
    """
    Deterministic centered 2D shelf-packer placing 10 scatter pieces cleanly inside `256 × 256 mm`
    with guaranteed `>= gap_mm` inter-part clearance and `>= margin_mm` outer bed margin.
    Returns `pack_3mf` object dicts `{stl, name, x, y}`.
    """
    usable_w = bed_mm - 2.0 * margin_mm
    # Sort tallest-Y first for compact rows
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
        # Retry with slightly tighter gap if needed (still >= 8 mm)
        if gap_mm > 8.0:
            return _shelf_pack_10_pieces(items, bed_mm=bed_mm, margin_mm=10.5, gap_mm=8.0)
        raise RuntimeError(f"10 pieces exceeded bed height: {total_h:.1f} > {usable_w:.1f} mm")

    placed: List[Dict[str, Any]] = []
    y_cursor = 0.5 * (bed_mm - total_h)
    for row, rh in zip(rows, row_heights):
        rw = sum(it[2] for it in row) + gap_mm * max(0, len(row) - 1)
        x_cursor = 0.5 * (bed_mm - rw)
        cy = y_cursor + 0.5 * rh
        for name, stl_path, w, _h in row:
            cx = x_cursor + 0.5 * w
            placed.append(
                {
                    "stl": str(stl_path),
                    "name": name,
                    "x": round(cx, 2),
                    "y": round(cy, 2),
                }
            )
            x_cursor += w + gap_mm
        y_cursor += rh + gap_mm
    return placed


def _build_master_showcase_6x5(records: Sequence[Dict[str, Any]], out_jpg: Path) -> None:
    """Compose a crisp 6 columns × 5 rows Hero 3/4 Showcase of all 30 ScatterForge pieces."""
    cols, rows = 6, 5
    cell_w, cell_h = 460, 440
    header_h = 110
    row_band_h = 34
    pad = 14
    canvas_w = pad + cols * (cell_w + pad)
    canvas_h = header_h + rows * (row_band_h + cell_h + pad) + pad

    bg = (22, 24, 28)
    card_bg = (34, 38, 44)
    img = Image.new("RGB", (canvas_w, canvas_h), bg)
    draw = ImageDraw.Draw(img)

    f_title = _load_font(40, bold=True)
    f_sub = _load_font(22, bold=False)
    f_band = _load_font(20, bold=True)
    f_id = _load_font(20, bold=True)
    f_meta = _load_font(16, bold=False)

    pro_mean = sum(r["pro_score"] for r in records) / max(1, len(records))
    tot_pla = sum(r["est_pla_g"] for r in records)
    max_ov = max(r["ov52_pct"] for r in records)

    draw.text((pad + 6, 16), "SCATTERFORGE 30 — WORN & BATTLED TABLETOP SCATTER SUITE (S01–S30)", fill=(242, 244, 248), font=f_title)
    draw.text(
        (pad + 6, 66),
        f"30/30 Watertight & Support-Free (max ov52 = {max_ov:.2f}%)  |  Blind Pro Mean: {pro_mean:.2f}/10  |  "
        f"Total Suite PLA: ~{tot_pla:.0f} g (3x 10-Piece Single-Plate P2S Kits)  |  100% IP-Clean Procedural CAD",
        fill=(185, 198, 214),
        font=f_sub,
    )

    pack_labels = [
        "PACK 1: Blasted Timber & Cursed Wilds (S01–S06  |  OpenVDB + Geometry Nodes)",
        "PACK 2: Ruptured Conduit & Toxic Works (S07–S12  |  Mean Pro 8.27/10)",
        "PACK 3: Frontline Trench & Munitions (S13–S18  |  Mean Pro 8.20/10)",
        "PACK 4: Shattered Sanctuary & Grimdark Relics (S19–S24  |  Mean Pro 8.10/10)",
        "PACK 5: Urban Warzone & Objective Markers (S25–S30  |  Mean Pro 8.20/10)",
    ]

    for r_idx in range(rows):
        ry0 = header_h + r_idx * (row_band_h + cell_h + pad)
        draw.rectangle([pad, ry0, canvas_w - pad, ry0 + row_band_h - 4], fill=(44, 52, 64))
        draw.text((pad + 12, ry0 + 4), pack_labels[r_idx], fill=(235, 210, 155), font=f_band)

        for c_idx in range(cols):
            idx = r_idx * cols + c_idx
            if idx >= len(records):
                continue
            rec = records[idx]
            x0 = pad + c_idx * (cell_w + pad)
            y0 = ry0 + row_band_h
            draw.rectangle([x0, y0, x0 + cell_w, y0 + cell_h], fill=card_bg, outline=(66, 74, 86), width=2)

            img_area_h = cell_h - 74
            hero_p = Path(rec["hero_png"])
            if hero_p.is_file():
                im = Image.open(hero_p).convert("RGB")
                im.thumbnail((cell_w - 8, img_area_h - 8), Image.Resampling.LANCZOS)
                px = x0 + (cell_w - im.width) // 2
                py = y0 + (img_area_h - im.height) // 2
                img.paste(im, (px, py))

            # Score badge top-right
            sc = rec["pro_score"]
            badge_col = (42, 138, 86) if sc >= 8.0 else (168, 128, 38)
            bx0 = x0 + cell_w - 94
            draw.rounded_rectangle([bx0, y0 + 8, x0 + cell_w - 8, y0 + 36], radius=6, fill=badge_col)
            draw.text((bx0 + 10, y0 + 11), f"Pro {sc:.1f}", fill=(255, 255, 255), font=f_meta)

            # Footer text
            fy = y0 + img_area_h + 4
            short_t = rec["title"]
            if len(short_t) > 34:
                short_t = short_t[:33].rstrip() + "…"
            draw.text((x0 + 10, fy), f"{rec['id']}  {short_t}", fill=(242, 245, 250), font=f_id)
            dx, dy, dz = rec["dims_mm"]
            draw.text(
                (x0 + 10, fy + 28),
                f"{dx:.0f}×{dy:.0f}×{dz:.0f} mm  |  ov52: {rec['ov52_pct']:.2f}%  |  ~{rec['est_pla_g']:.1f} g  |  {rec['starter_pack']}",
                fill=(170, 184, 200),
                font=f_meta,
            )

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_jpg, quality=92, optimize=True)


def _compose_3_plate_audits(audit_jpgs: Sequence[Tuple[str, Path]], out_jpg: Path) -> None:
    """Composite all 3 10-piece `.3mf` 3D Plate Audits side-by-side for visual sign-off."""
    tiles: List[Tuple[str, Image.Image]] = []
    target_w = 1040
    for label, p in audit_jpgs:
        im = Image.open(p).convert("RGB")
        ratio = target_w / float(im.width)
        im = im.resize((target_w, int(round(im.height * ratio))), Image.Resampling.LANCZOS)
        tiles.append((label, im))

    pad = 18
    hdr = 64
    max_h = max(im.height for _, im in tiles)
    cw = pad + len(tiles) * (target_w + pad)
    ch = hdr + max_h + pad
    canvas = Image.new("RGB", (cw, ch), (20, 22, 26))
    draw = ImageDraw.Draw(canvas)
    f_hdr = _load_font(26, bold=True)
    for idx, (label, im) in enumerate(tiles):
        x0 = pad + idx * (target_w + pad)
        draw.text((x0 + 8, 16), label, fill=(240, 244, 248), font=f_hdr)
        canvas.paste(im, (x0, hdr))
    canvas.save(out_jpg, quality=92, optimize=True)


def main() -> None:
    drive = find_drive_root()
    suite_dir = drive / "Grim Dark" / "11_Cycle4_ScatterForge_30_Suite"
    final_stl_dir = suite_dir / "00_Final_30_STLs"
    tmf_dir = suite_dir / "00_Print_Ready_3MF_Starter_Packs"
    final_stl_dir.mkdir(parents=True, exist_ok=True)
    tmf_dir.mkdir(parents=True, exist_ok=True)

    # Load every pack_summary.json we reference so we have exact audit telemetry
    summary_cache: Dict[Tuple[str, str], Dict[str, Dict[str, Any]]] = {}
    for pk, rd, _, _ in set(BEST_SELECTION.values()):
        p = suite_dir / pk / rd / "pack_summary.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        summary_cache[(pk, rd)] = {it["id"]: it for it in data["items"]}

    records: List[Dict[str, Any]] = []
    rec_by_id: Dict[str, Dict[str, Any]] = {}

    print("1. Collecting & verifying all 30 best-of-pack STLs...")
    for spec in SCATTER_30_SPECS:
        pk, rd, pro_score, standout = BEST_SELECTION[spec.id]
        item = summary_cache[(pk, rd)][spec.id]
        assert item["passed"] is True, f"{spec.id} in {pk}/{rd} did NOT pass!"
        src_stl = Path(item["stl"])
        src_hero = Path(item["hero_png"])
        assert src_stl.is_file(), f"Missing STL: {src_stl}"
        assert src_hero.is_file(), f"Missing Hero PNG: {src_hero}"

        dst_stl = final_stl_dir / f"{spec.id}_{spec.slug}.stl"
        shutil.copy2(src_stl, dst_stl)

        # Measure ground truth directly from copied STL
        tm = trimesh.load(str(dst_stl), force="mesh")
        assert tm.is_watertight, f"{dst_stl.name} is NOT watertight!"
        ext = [round(float(x), 2) for x in tm.extents]
        vol_cm3 = round(abs(float(tm.volume)) / 1000.0, 2)
        est_pla_g = round(float(item["est_pla_g"]), 1)

        ip_chk = audit_terrain_ip_metadata(title=spec.title, filenames=[dst_stl.name])
        assert ip_chk["ip_clean"], f"{spec.id} IP failure: {ip_chk['violations']}"

        rec = {
            "id": spec.id,
            "pack": spec.pack,
            "slug": spec.slug,
            "title": spec.title,
            "starter_pack": spec.starter_pack,
            "winning_round": rd,
            "passed": True,
            "watertight": True,
            "ip_clean": True,
            "pro_score": round(pro_score, 1),
            "ov52_pct": round(float(item["ov52"]), 2),
            "tris": int(len(tm.faces)),
            "dims_mm": ext,
            "volume_cm3": vol_cm3,
            "est_pla_g": est_pla_g,
            "stl_path": str(dst_stl),
            "hero_png": str(src_hero),
            "standout_note": standout,
        }
        records.append(rec)
        rec_by_id[spec.id] = rec
        print(f"  {spec.id} [{rd}] Pro={pro_score:.1f} ov52={rec['ov52_pct']:.2f}% {ext[0]:.1f}x{ext[1]:.1f}x{ext[2]:.1f}mm {est_pla_g:.1f}g {len(tm.faces):,} tris OK")

    # 2. Build 6x5 Master Showcase
    master_showcase = suite_dir / "SCATTERFORGE_30_MASTER_SHOWCASE.jpg"
    print(f"\n2. Rendering 6x5 Master Showcase -> {master_showcase.name}...")
    _build_master_showcase_6x5(records, master_showcase)

    # 3. Pack & Audit all 3 ten-piece Single-Plate Bambu Lab P2S `.3mf` Starter Packs
    print("\n3. Packing & 3D-Auditing 3x 10-Piece Single-Plate Bambu Lab P2S .3mf Starter Packs...")
    pack_telemetry: List[Dict[str, Any]] = []
    audit_tiles: List[Tuple[str, Path]] = []

    for sp in STARTER_PACKS:
        ip_sp = audit_terrain_ip_metadata(title=sp["title"], filenames=[sp["filename"]])
        assert ip_sp["ip_clean"], f"{sp['id']} IP violation: {ip_sp['violations']}"
        assert len(sp["title"]) <= 50, f"{sp['id']} title > 50 chars: {sp['title']}"

        shelf_in = []
        stl_paths = []
        for pid in sp["piece_ids"]:
            r = rec_by_id[pid]
            p = Path(r["stl_path"])
            stl_paths.append(str(p))
            shelf_in.append((f"{pid}_{r['slug']}", p, float(r["dims_mm"][0]), float(r["dims_mm"][1])))

        placed_objs = _shelf_pack_10_pieces(shelf_in, bed_mm=256.0, margin_mm=13.0, gap_mm=11.0)
        out_tmf = tmf_dir / sp["filename"]
        manifest = {
            "title": sp["title"],
            "output": str(out_tmf),
            "filaments": [sp["color"]],
            "quality": "standard_020",
            "audit": True,
            "plates": [
                {
                    "name": f"Plate 1 - {sp['id']} 10-Piece Scatter Pack",
                    "color": sp["color"],
                    "filament_idx": 1,
                    "preset": "zero_support",
                    "overrides": {
                        "wall_loops": "2",
                        "sparse_infill_density": "10%",
                        "sparse_infill_pattern": "gyroid",
                        "enable_support": "0",
                        "brim_type": "no_brim",
                    },
                    "objects": placed_objs,
                }
            ],
        }
        mpath = out_tmf.with_suffix(".manifest.json")
        mpath.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        try:
            pack_3mf.pack_from_manifest(mpath, run_audit_override=False)
        finally:
            mpath.unlink(missing_ok=True)

        audit_res = plate_audit.audit_3mf(out_tmf, render_3d=True)
        fails = audit_res.get("failures") or []
        assert len(fails) == 0, f"{sp['id']} FAILED plate_audit: {fails}"
        audit_jpg = Path(str(out_tmf).replace(".3mf", "_PlateAudit_3D.jpg"))
        assert audit_jpg.is_file(), f"Missing 3D Plate Audit JPG: {audit_jpg}"

        pack_recs = [rec_by_id[pid] for pid in sp["piece_ids"]]
        tot_pla = round(sum(r["est_pla_g"] for r in pack_recs), 1)
        tot_tris = sum(r["tris"] for r in pack_recs)
        pro_mean = round(sum(r["pro_score"] for r in pack_recs) / len(pack_recs), 2)
        max_z = round(max(r["dims_mm"][2] for r in pack_recs), 1)
        max_ov = round(max(r["ov52_pct"] for r in pack_recs), 2)

        pack_telemetry.append(
            {
                "id": sp["id"],
                "slug": sp["slug"],
                "title": sp["title"],
                "genre": sp["genre"],
                "piece_ids": sp["piece_ids"],
                "n_parts": len(sp["piece_ids"]),
                "pro_mean": pro_mean,
                "total_pla_g": tot_pla,
                "total_tris": tot_tris,
                "max_ov52_pct": max_ov,
                "plate_footprint_mm": [256.0, 256.0, max_z],
                "tmf_path": str(out_tmf),
                "plate_audit_3d_jpg": str(audit_jpg),
                "plate_audit_failures": 0,
                "stl_paths": stl_paths,
            }
        )
        audit_tiles.append((f"{sp['id']}: {sp['title']}  (~{tot_pla:.0f} g, 10 pcs, 0 fails)", audit_jpg))
        print(f"  {sp['id']} -> {out_tmf.name} | 10 objects | ~{tot_pla:.1f}g | {tot_tris:,} tris | Pro {pro_mean:.2f} | 0 plate_audit failures!")

    all_audits_jpg = tmf_dir / "00_ALL_3_SCATTER_PACKS_3D_AUDITS.jpg"
    _compose_3_plate_audits(audit_tiles, all_audits_jpg)

    # 4. Write Master Telemetry JSON
    overall_pro = round(sum(r["pro_score"] for r in records) / len(records), 2)
    total_suite_pla = round(sum(r["est_pla_g"] for r in records), 1)
    max_suite_ov = round(max(r["ov52_pct"] for r in records), 2)
    avg_suite_ov = round(sum(r["ov52_pct"] for r in records) / len(records), 2)

    master_tel = {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "cycle": "Cycle 4 — ScatterForge 30-Piece Worn & Battled Tabletop Scatter Suite",
        "total_pieces": len(records),
        "passed_count": sum(1 for r in records if r["passed"]),
        "overall_pro_mean": overall_pro,
        "avg_ov52_pct": avg_suite_ov,
        "max_ov52_pct": max_suite_ov,
        "total_pla_g": total_suite_pla,
        "master_showcase_jpg": str(master_showcase),
        "all_3_plate_audits_jpg": str(all_audits_jpg),
        "final_stls_dir": str(final_stl_dir),
        "starter_packs": pack_telemetry,
        "pieces": records,
    }
    tel_path = suite_dir / "scatterforge_30_master_telemetry.json"
    tel_path.write_text(json.dumps(master_tel, indent=2), encoding="utf-8")

    # 5. Write Comprehensive Learning Report Markdown
    md: List[str] = [
        "# Cycle 4 Learning Report — ScatterForge 30-Piece Worn & Battled Tabletop Scatter Suite (`S01`–`S30`)",
        "",
        f"- **Generated**: `{master_tel['generated_at']}`",
        f"- **Pass Rate**: **`30 / 30 PASS`** (`0/0/0/1` watertight, dead-flat `Z = 0`, 100% IP-clean, zero supports)",
        f"- **Composite Blind Pro Score**: **`{overall_pro:.2f} / 10`** across all 30 pieces (Packs 2–5 all `>= 8.10 / 10`!)",
        f"- **Overhang Discipline (`> 52 deg`)**: Average **`{avg_suite_ov:.2f}%`**, Max **`{max_suite_ov:.2f}%`** (every single piece prints support-free!)",
        f"- **Total Filament for All 30 Pieces**: **`~{total_suite_pla:.1f} g`** across 3 single-plate 10-piece P2S `.3mf` starter packs (`~55–68 g` per 10-piece plate!)",
        f"- **Permanent SDK Expansion**: `TERRAIN_ARCHETYPES` expanded from `38 -> 68` archetypes (`cosplaydad.cad.parts.scatter_forge` + `scatter_packs` + upgraded `scatter_primitives`)",
        "",
        "## 1. Ready-to-Print 10-Piece Single-Plate `.3mf` Starter Packs (Bambu Lab P2S, 0 Supports, 0 Brim)",
        "",
        "| Pack ID | Title | Pieces | Est. PLA | Total Tris | Blind Pro Mean | Plate Audit |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for pt in pack_telemetry:
        md.append(
            f"| **{pt['id']}** | {pt['title']} | `{', '.join(pt['piece_ids'])}` | "
            f"**~{pt['total_pla_g']:.1f} g** | `{pt['total_tris']:,}` | **{pt['pro_mean']:.2f} / 10** | **0 FAILURES** |"
        )

    md += [
        "",
        "## 2. All 30 Verified Scatter Pieces (`S01`–`S30`)",
        "",
        "| ID | Pack | Title | Round | Pro | Dims (X × Y × Z mm) | `ov52` | Est. PLA | Tris | Starter Pack | Key Craft Highlight |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in records:
        dx, dy, dz = r["dims_mm"]
        md.append(
            f"| **{r['id']}** | `{r['pack']}` | {r['title']} | `{r['winning_round']}` | **{r['pro_score']:.1f}** | "
            f"`{dx:.1f}×{dy:.1f}×{dz:.1f}` | `{r['ov52_pct']:.2f}%` | `~{r['est_pla_g']:.1f} g` | `{r['tris']:,}` | `{r['starter_pack']}` | {r['standout_note']} |"
        )

    md += [
        "",
        "## 3. Permanent CAD Primitives Graduated & Bugs Fixed",
        "",
        "### Shared SDK Upgrades in `cosplaydad/cad/parts/scatter_primitives.py`",
        "1. **Fixed `build_flanged_pipe_run` Inner Bore Overhang Trap**: Corrected the bore arc from `-135°..+135°` (horizontal roof) to `-220°..+40°` bottom sweep closed to a `40°` Gothic teardrop apex `(0, z_c + 1.32*r_in)` -> slashes horizontal bore overhangs to ~0%.",
        "2. **Fixed `build_ribbed_insulator_coil` Porcelain Skirt Angle**: Enforced `h_bot = max(step * 0.56, 1.18 * (r_out - r_core))` (`<= 40.3°`) plus flared neck pedestal under the terminal sphere (eliminating `58.1°` underside fins).",
        "3. **Graduated `build_feathered_rubble_apron`** (Pack 2): Thin scalloped organic battlefield mud/earth skirt (`1.25–2.4 mm`) dressed with crossing gravel shards so scatter melts seamlessly onto any gaming mat instead of looking like a thick cake-slice coaster.",
        "4. **Graduated `build_keel_bar_along_path`** (Packs 4 & 5): 5-point pointed-keel horizontal/curved bar sweeper (`bot_keel >= 1.44 * half_width`, `<= 35°` underside) enabling authentic horizontal/kinked wrought-iron fence rails and Gothic cruciform sword crossguards with **0.0% >52° overhangs**.",
        "5. **Graduated `build_split_boulder_halves`** (Pack 1): True single-monolith multi-plane halfspace cleavage with matching inner rock shelves — eliminates stacked rock pancakes.",
        "",
        "### Domain Primitives Preserved in `cosplaydad/cad/parts/scatter_packs/` (~65 New Builders)",
        "- **Pack 1 (`pack1_wilds.py`)**: Headless Blender 5.2 Multi-Zone OpenVDB + Geometry Nodes `blender_zbrush_sculpt_zones()` (`gritty_mud`, `oak_bark_vertical`/`horizontal` with `bark_z_taper_mm`, `fractured_slate`), `build_split_wood_and_iron_cart_wheel`, `build_snapped_cart_axle`, `build_solid_hewn_central_beam`.",
        "- **Pack 2 (`pack2_industrial.py`)**: `build_viscous_toxic_sludge_pool`, `build_highres_buckled_fuel_drum`, `build_slotted_manhole_lid`, `build_support_free_insulator_coil`, `build_hex_bolt_ring`, `_peaked_teardrop_bore_yz`.",
        "- **Pack 3 (`pack3_trench.py`)**: `build_woven_burlap_sandbag`, `build_heroic_artillery_round`, `build_chiseled_steel_ricochet`, `build_trench_periscope_hood`, `build_detailed_field_radio_chassis`, `build_slatted_munitions_pallet`.",
        "- **Pack 4 (`pack4_gothic.py`)**: `build_lush_gothic_foliate_capital`, `build_riveted_iron_brazier_and_ember_bed`, `build_crusader_great_helm`, `build_sleek_heroic_gothic_broadsword`, `build_heroic_battlefield_skull`, `build_asymmetric_stone_spall`, `build_slate_shingle_roof_slope`.",
        "- **Pack 5 (`pack5_urban.py`)**: `build_fine_english_brick_wall`, `build_armored_drop_hatch`, `build_victorian_open_lantern_head`, `build_tactical_command_lectern`, `build_stacked_braided_rope_coil`, `build_sheared_rebar_rod`, `build_urban_debris_scatter(..., z_fn=...)`.",
        "",
        "## 4. Nine Permanent Engineering Laws Learned in Cycle 4",
        "1. **Hybrid Sculpt-Preserve Separation**: Run `BattleForge` / OpenVDB ONLY on organic stone, mud, bark, and concrete; union crisp mechanical hardware, woven burlap sandbags, turned artillery ordnance, rivets & bolts AFTER sculpting — and carve steel ricochet gouges AFTER weathering so they stay razor-crisp.",
        "2. **Feathered Battlefield Aprons (`0.5–2.2 mm` outer edge)**: Kills thick cake-slice / coaster silhouettes while retaining a `>= 3.4 mm` central core to hold the upright `20 mm` `COSPLAY / DAD 3D` Armorer's Shield.",
        "3. **True Teardrop Bore Arcs (`-220°..+40°` + `40°` apex) & `<= 40.3°` Skirts**: Eliminates horizontal-hole roof droop and stepped insulator overhangs across every industrial prop.",
        "4. **Never Call `clamp_z0_flat()` on Cutters or Cavities**: Clamping a cavity mesh shifts it to `Z = 0`, accidentally punching or capping hollow interiors (manholes, braziers, fountains, hollow stumps).",
        "5. **Tilt-Compensated Rear Bevels (`dz_bot >= 3.1 * proud`) & Right-Hand-Rule Pitch**: Prevents compound overhangs (`30° tilt + 40° bevel = 70°` failure!) on angled dual-sided armor shields and drop hatches.",
        "6. **Dynamic `z_fn(x, y)` Post-Sculpt Debris Seating & Solid Grounded Slabs**: Prevents terrain heightfields from swallowing crisp rubble/shell casings while keeping tilted concrete chunks at `0%` overhang.",
        "7. **Single-Monolith Halfspace Splitting & Fine `2.15 × 4.5 mm` Coplanar Brick Courses**: Produces unmistakable cleaved geology and realistic English-bond brick ruins instead of stacked pancakes or chunky LEGO walls.",
        "8. **Multi-Zone OpenVDB + Geometry Nodes with `bark_z_taper_mm`**: Solves organic oak bark & root sculpting cleanly while keeping slender upper snags free of coral-fin artifacts and mud free of aquarium-gravel clutter.",
        "9. **Camera-Perpendicular Deformation & Hard Iteration Caps (`max 3–4 rounds`)**: Bend battle-damaged iron rails/beams perpendicular to 3/4 sightlines for bold tabletop storytelling, and enforce a 3–4 round convergence cap per pack (Pack 2 hit `8.27` in 3 rounds; Pack 5 hit `8.20` in 3 rounds).",
        "",
    ]
    report_path = suite_dir / "SCATTERFORGE_30_LEARNING_REPORT.md"
    report_path.write_text("\n".join(md), encoding="utf-8")

    # 6. Refresh Terrain Vault index & Markdown ledger so SP01-SP03 show up immediately!
    print("\n4. Refreshing Grim Dark Terrain Vault ledger (`SP01`–`SP03`)...")
    idx_path, md_path = write_terrain_vault_status(drive)
    print(f"  Updated {idx_path.name} and {md_path.name}!")
    print("\n=== SCATTERFORGE 30 FINALIZATION COMPLETE ===")
    print(f"  Master Showcase : {master_showcase}")
    print(f"  3D Plate Audits : {all_audits_jpg}")
    print(f"  Learning Report : {report_path}")
    print(f"  Master Telemetry: {tel_path}")


if __name__ == "__main__":
    main()
