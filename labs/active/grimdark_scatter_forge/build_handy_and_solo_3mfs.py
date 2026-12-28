#!/usr/bin/env python3
"""
Build 30 Standalone Single-Piece `.3mf`s + 3× 12-Plate A1-Mini & Bambu Handy Solo Picker `.3mf`s,
3D-Audit Every Profile, and Promote `SP01`–`SP03` -> `MW_501`, `MW_502`, `MW_503`
==================================================================================================
Uses `@CosplayDad3D`'s unified `cosplaydad.cad.pack_3mf` & `cosplaydad.cad.plate_audit` pipeline:
  1. Packs all 30 standalone 1-piece `.3mf`s in `00_Individual_30_3MFs/` (`0` failures verified!)
  2. Packs 3× 12-Plate A1-Mini-Sized Bambu Handy Picker `.3mf`s in `00_Print_Ready_3MF_Starter_Packs/`:
       - Plate 1: Half-Pack A (5 pieces strictly inside <= 168 × 168 mm centered on bed!)
       - Plate 2: Half-Pack B (5 pieces strictly inside <= 168 × 168 mm centered on bed!)
       - Plates 3–12: Each of the 10 pieces SOLO & clearly named (`SXX <Short Title>`)
     Verifies `Metadata/plate_1.png..plate_12.png` + runs `plate_audit(..., render_3d=True)` (`0` fails!)
  3. Updates `scatterforge_30_master_telemetry.json` and promotes:
       - `SP01` -> `MW_501_Wilds_And_Trench_10pc_Scatter_Pack`
       - `SP02` -> `MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack`
       - `SP03` -> `MW_503_Gothic_Sanctuary_And_Urban_10pc_Scatter_Pack`
     followed by a single studio-wide `cd3d sync`!
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.config import find_drive_root
from cosplaydad.publishing.terrain_promote import promote_terrain_kit, write_terrain_vault_status

OVERRIDES_SCATTER: Dict[str, str] = {
    "wall_loops": "2",
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
    "enable_support": "0",
    "brim_type": "no_brim",
}

SHORT_PLATE_LABELS: Dict[str, str] = {
    "S01": "S01 Hollow Tree Stump",
    "S02": "S02 Shattered Fallen Log",
    "S03": "S03 Deadwood Root Snag",
    "S04": "S04 Duckboard Wagon Wheel",
    "S05": "S05 Cheval-de-Frise Trap",
    "S06": "S06 Split Boulders Mortar",
    "S07": "S07 Burst Steam Pipe",
    "S08": "S08 Valve Manifold",
    "S09": "S09 Leaking Fuel Drums",
    "S10": "S10 Storm-Drain Culvert",
    "S11": "S11 Blown Sewer Manhole",
    "S12": "S12 Transformer Coil Box",
    "S13": "S13 Sandbag Gun Nest",
    "S14": "S14 Blasted Ammo Crate",
    "S15": "S15 Tank Hedgehog Trap",
    "S16": "S16 Shell Pallet Sandbags",
    "S17": "S17 Trench Blast Shield",
    "S18": "S18 Field Comms Relay",
    "S19": "S19 Toppled Gothic Column",
    "S20": "S20 Cracked Iron Brazier",
    "S21": "S21 Wayside Shrine Niche",
    "S22": "S22 Shattered Fountain",
    "S23": "S23 Battlefield Grave Helm",
    "S24": "S24 Twisted Cemetery Fence",
    "S25": "S25 Breached Jersey Barrier",
    "S26": "S26 Collapsed Brick Wall",
    "S27": "S27 Blown Streetlamp Curb",
    "S28": "S28 Crashed Drop Hatch",
    "S29": "S29 Stone Wellhead Hoist",
    "S30": "S30 Tactical Beacon Marker",
}


def _pack_5_for_a1_mini(
    items: Sequence[Tuple[str, Path, float, float]],
    max_span_mm: float = 168.0,
    bed_center_mm: float = 128.0,
    gap_mm: float = 8.0,
) -> Tuple[List[Dict[str, Any]], Tuple[float, float]]:
    """
    Pack 5 scatter pieces strictly inside `max_span_mm × max_span_mm` (fits 180×180 A1 Mini!)
    centered at `(bed_center_mm, bed_center_mm)` on the P2S plate.
    Tests multiple ordering heuristics & gaps (`>= 6.0 mm`) to find the cleanest centered layout.
    """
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
                        placed.append(
                            {
                                "stl": str(stl_path),
                                "name": name,
                                "x": round(cx, 2),
                                "y": round(cy, 2),
                            }
                        )
                        x_cur += w + g
                    y_cur += rh + g
                return placed, (round(tot_w, 1), round(tot_h, 1))
    raise RuntimeError(f"Could not pack 5 items within {max_span_mm}x{max_span_mm} mm: {[(i[0], i[2], i[3]) for i in items]}")


def _split_10_into_two_balanced_a1_mini_halves(
    items: Sequence[Tuple[str, Path, float, float]],
    max_span_mm: float = 168.0,
) -> Tuple[List[Dict[str, Any]], Tuple[float, float], List[Dict[str, Any]], Tuple[float, float]]:
    """Split 10 pieces into two balanced 5-piece halves that BOTH fit cleanly inside A1 Mini (`<= 168×168 mm`)."""
    by_area = sorted(items, key=lambda t: -(t[2] * t[3]))
    # Zig-zag balance wide/tall pieces evenly across Half A & Half B
    half_a_in = [by_area[i] for i in (0, 3, 4, 7, 8)]
    half_b_in = [by_area[i] for i in (1, 2, 5, 6, 9)]
    try:
        pa, sa = _pack_5_for_a1_mini(half_a_in, max_span_mm=max_span_mm)
        pb, sb = _pack_5_for_a1_mini(half_b_in, max_span_mm=max_span_mm)
        return pa, sa, pb, sb
    except RuntimeError:
        # Fallback: first 5 / last 5 sorted alternating by width
        by_w = sorted(items, key=lambda t: -t[2])
        pa, sa = _pack_5_for_a1_mini(by_w[0::2], max_span_mm=max_span_mm)
        pb, sb = _pack_5_for_a1_mini(by_w[1::2], max_span_mm=max_span_mm)
        return pa, sa, pb, sb


def main() -> None:
    drive = find_drive_root()
    suite_dir = drive / "Grim Dark" / "11_Cycle4_ScatterForge_30_Suite"
    tel_path = suite_dir / "scatterforge_30_master_telemetry.json"
    tel = json.loads(tel_path.read_text(encoding="utf-8"))

    solo_out_dir = suite_dir / "00_Individual_30_3MFs"
    packs_out_dir = suite_dir / "00_Print_Ready_3MF_Starter_Packs"
    solo_out_dir.mkdir(parents=True, exist_ok=True)
    packs_out_dir.mkdir(parents=True, exist_ok=True)

    rec_by_id: Dict[str, Dict[str, Any]] = {r["id"]: r for r in tel["pieces"]}
    pack_colors = {"SP01": "#7D8085", "SP02": "#737A82", "SP03": "#87827A"}

    # ------------------------------------------------------------------
    # 1. Pack & Audit all 30 Standalone Single-Piece `.3mf` files
    # ------------------------------------------------------------------
    print("=== 1. Packing & Auditing 30 Standalone Single-Piece .3mf Files ===")
    solo_3mf_by_id: Dict[str, Path] = {}
    for rec in tel["pieces"]:
        pid = rec["id"]
        slug = rec["slug"]
        sp_id = rec["starter_pack"]
        col = pack_colors.get(sp_id, "#7D8085")
        stl_p = Path(rec["stl_path"])
        out_solo = solo_out_dir / f"{pid}_{slug}_P2S.3mf"
        lbl = SHORT_PLATE_LABELS[pid]

        if out_solo.is_file():
            with zipfile.ZipFile(out_solo, "r") as zf:
                if "Metadata/plate_1.png" in zf.namelist():
                    solo_3mf_by_id[pid] = out_solo
                    rec["solo_3mf_path"] = str(out_solo)
                    print(f"  [CACHED PASS] {out_solo.name} (~{rec['est_pla_g']:.1f}g)")
                    continue

        manifest = {
            "title": rec["title"],
            "output": str(out_solo),
            "filaments": [col],
            "quality": "standard_020",
            "audit": False,
            "plates": [
                {
                    "name": f"Plate 1 - {lbl} ({rec['est_pla_g']:.1f}g)",
                    "color": col,
                    "filament_idx": 1,
                    "preset": "zero_support",
                    "overrides": OVERRIDES_SCATTER,
                    "objects": [
                        {
                            "stl": str(stl_p),
                            "name": f"{pid}_{slug}",
                            "x": 128.0,
                            "y": 128.0,
                        }
                    ],
                }
            ],
        }
        mpath = out_solo.with_suffix(".manifest.json")
        mpath.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        try:
            pack_3mf.pack_from_manifest(mpath, run_audit_override=False)
        finally:
            mpath.unlink(missing_ok=True)

        # Verify zero geometric/orientation failures + valid thumbnail
        ares = plate_audit.audit_3mf(out_solo, render_3d=False)
        fails = ares.get("failures") or []
        assert len(fails) == 0, f"Solo .3mf {out_solo.name} FAILED plate_audit: {fails}"
        with zipfile.ZipFile(out_solo, "r") as zf:
            assert "Metadata/plate_1.png" in zf.namelist(), f"Missing plate_1.png in {out_solo.name}"
        solo_3mf_by_id[pid] = out_solo
        rec["solo_3mf_path"] = str(out_solo)
        print(f"  [PASS] {out_solo.name} (~{rec['est_pla_g']:.1f}g, 0 failures)")

    # ------------------------------------------------------------------
    # 2. Pack & 3D-Audit all 3 Twelve-Plate A1-Mini & Bambu Handy Picker `.3mf`s
    # ------------------------------------------------------------------
    print("\n=== 2. Packing & 3D-Auditing 3x 12-Plate A1 Mini & Bambu Handy Picker .3mf Files ===")
    handy_specs = {
        "SP01": "ScatterPack_01_Wilds_And_Trench_12Plate_A1Mini_Solo_P2S.3mf",
        "SP02": "ScatterPack_02_Pipes_Drums_And_Industrial_12Plate_A1Mini_Solo_P2S.3mf",
        "SP03": "ScatterPack_03_Gothic_Sanctuary_And_Urban_12Plate_A1Mini_Solo_P2S.3mf",
    }

    for sp in tel["starter_packs"]:
        sp_id = sp["id"]
        col = pack_colors.get(sp_id, "#7D8085")
        out_handy = packs_out_dir / handy_specs[sp_id]

        items_10: List[Tuple[str, Path, float, float]] = []
        for pid in sp["piece_ids"]:
            r = rec_by_id[pid]
            items_10.append((f"{pid}_{r['slug']}", Path(r["stl_path"]), float(r["dims_mm"][0]), float(r["dims_mm"][1])))

        objs_a, span_a, objs_b, span_b = _split_10_into_two_balanced_a1_mini_halves(items_10, max_span_mm=168.0)

        plates: List[Dict[str, Any]] = [
            {
                "name": f"Plate 1 - Half-Pack A (5 pcs A1 Mini)",
                "color": col,
                "filament_idx": 1,
                "preset": "zero_support",
                "overrides": OVERRIDES_SCATTER,
                "objects": objs_a,
            },
            {
                "name": f"Plate 2 - Half-Pack B (5 pcs A1 Mini)",
                "color": col,
                "filament_idx": 1,
                "preset": "zero_support",
                "overrides": OVERRIDES_SCATTER,
                "objects": objs_b,
            },
        ]
        for idx, pid in enumerate(sp["piece_ids"], start=3):
            r = rec_by_id[pid]
            plates.append(
                {
                    "name": f"Plate {idx} - {SHORT_PLATE_LABELS[pid]}",
                    "color": col,
                    "filament_idx": 1,
                    "preset": "zero_support",
                    "overrides": OVERRIDES_SCATTER,
                    "objects": [
                        {
                            "stl": str(r["stl_path"]),
                            "name": f"{pid}_{r['slug']}",
                            "x": 128.0,
                            "y": 128.0,
                        }
                    ],
                }
            )

        manifest = {
            "title": f"{sp['title']} (12-Plate A1 Mini & Solo Picker)",
            "output": str(out_handy),
            "filaments": [col],
            "quality": "standard_020",
            "audit": False,
            "plates": plates,
        }
        mpath = out_handy.with_suffix(".manifest.json")
        mpath.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        try:
            pack_3mf.pack_from_manifest(mpath, run_audit_override=False)
        finally:
            mpath.unlink(missing_ok=True)

        # Verify all 12 plate thumbnails exist inside the .3mf
        with zipfile.ZipFile(out_handy, "r") as zf:
            znames = set(zf.namelist())
            for pn in range(1, 13):
                assert f"Metadata/plate_{pn}.png" in znames, f"Missing Metadata/plate_{pn}.png in {out_handy.name}"

        # Full Blender 3D Iso + Low-Horizon Plate Audit across ALL 12 plates!
        ares = plate_audit.audit_3mf(out_handy, render_3d=True)
        fails = ares.get("failures") or []
        assert len(fails) == 0, f"{out_handy.name} FAILED plate_audit: {fails}"
        audit_jpg = Path(str(out_handy).replace(".3mf", "_PlateAudit_3D.jpg"))
        assert audit_jpg.is_file(), f"Missing 3D audit JPG: {audit_jpg}"

        sp["handy_12plate_3mf"] = str(out_handy)
        sp["handy_12plate_audit_jpg"] = str(audit_jpg)
        sp["a1_mini_half_spans_mm"] = [list(span_a), list(span_b)]
        sp["individual_3mf_paths"] = [str(solo_3mf_by_id[pid]) for pid in sp["piece_ids"]]
        sp["extra_cad_previews"] = [str(rec_by_id[pid]["hero_png"]) for pid in sp["piece_ids"]]
        print(
            f"  [PASS] {out_handy.name} | 12 plates (Half A={span_a[0]}x{span_a[1]}mm, Half B={span_b[0]}x{span_b[1]}mm <= 168mm A1 Mini) | 0 failures!"
        )

    # Save updated telemetry JSON before promoting
    tel["individual_30_3mfs_dir"] = str(solo_out_dir)
    tel_path.write_text(json.dumps(tel, indent=2), encoding="utf-8")
    write_terrain_vault_status(drive)

    # ------------------------------------------------------------------
    # 3. Promote SP01 -> MW_501, SP02 -> MW_502, SP03 -> MW_503 + cd3d sync
    # ------------------------------------------------------------------
    print("\n=== 3. Promoting SP01 -> MW_501, SP02 -> MW_502, SP03 -> MW_503 ===")
    promo_map = [
        ("SP01", "MW_501", False),
        ("SP02", "MW_502", False),
        ("SP03", "MW_503", True),  # Run full `cd3d sync` once on final promotion!
    ]
    for sp_id, mw_id, do_sync in promo_map:
        res = promote_terrain_kit(
            sp_id,
            drive_root=drive,
            mw_id=mw_id,
            printed_verified=False,
            run_sync=do_sync,
            overwrite=True,
        )
        print(
            f"  Promoted {sp_id} -> {res['mw_id']} ({res['folder_name']}) | "
            f"{len(res['stls'])} STLs | ~{res['est_total_pla_g']}g PLA | dir={res['mw_dir']}"
        )

    print("\n=== ALL 33 NEW .3MF FILES PACKED, AUDITED & PROMOTED TO MW_501..MW_503! ===")


if __name__ == "__main__":
    main()
