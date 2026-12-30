#!/usr/bin/env python3
"""
GrimDad Iron Bastion Tournament Sector Suite — Verified `.3mf` Packer & IP/QA Audit Gate
========================================================================================
Packs each converged AutoLab winner (plus the missing 2026 A1-Mini Tournament Footprints)
into native Bambu Studio `.3mf` files using `cosplaydad.cad.pack_3mf`:
  - `printer="p2s"` (default; `printer="a1m"` for dedicated A1 Mini footprints):
      * Plates fitting `<= 168 x 168 x 174 mm` can use **Bambu Lab A1 mini** (`--printer a1m`)
        (`0.20mm Standard @BBL A1M` -> ALL 16 MakerWorld printers!).
      * Standard `256 x 256 mm` plates author natively on **Bambu Lab P2S**
        (`0.20mm Standard @BBL P2S` -> 15 MakerWorld printers incl. P2S/P1S/X1C/A1/H2*!).
  - NEVER places `"enable_support": "0"` in per-object overrides (sets it strictly in
    `project_overrides` alongside Studio Easy-Peel Tree defaults so Global Supports stays
    1-click unlockable in Bambu Studio!).
  - Runs `plate_audit.audit_3mf(..., render_3d=True)` (`0` failures required!) and sweeps
    ALL generated filenames, titles, tags, and docs through `scan_ip_firewall` (`0` hits!).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import trimesh

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.terrain_audit import audit_terrain_ip_metadata
from cosplaydad.config import find_drive_root
from cosplaydad.publishing.grimdad_ip_firewall import scan_ip_firewall


def _layout_plate_objects(
    stl_entries: List[Tuple[str, Path]],
    *,
    bed_mm: float = 256.0,
    gap: float = 10.0,
    margin: float = 10.0,
) -> List[Dict[str, Any]]:
    """Deterministic shelf-packer centering STL objects cleanly inside a Bambu bed without overlap."""
    measured = []
    for name, sp in stl_entries:
        m = trimesh.load(str(sp), force="mesh")
        sx, sy, sz = float(m.extents[0]), float(m.extents[1]), float(m.extents[2])
        measured.append((name, sp, sx, sy, sz))

    # Sort tallest Y first for compact 2-row shelf packing
    measured.sort(key=lambda r: (-r[3], -r[2]))
    rows: List[List[Tuple[str, Path, float, float, float]]] = []
    usable = bed_mm - 2.0 * margin
    for item in measured:
        placed_flag = False
        for row in rows:
            rw = sum(r[2] for r in row) + gap * len(row)
            if rw + item[2] <= usable:
                row.append(item)
                placed_flag = True
                break
        if not placed_flag:
            rows.append([item])

    total_h = sum(max(r[3] for r in row) for row in rows) + gap * max(0, len(rows) - 1)
    cur_y = (bed_mm - total_h) * 0.5
    out_objs: List[Dict[str, Any]] = []
    for row in rows:
        rh = max(r[3] for r in row)
        rw = sum(r[2] for r in row) + gap * max(0, len(row) - 1)
        cur_x = (bed_mm - rw) * 0.5
        for name, sp, sx, sy, sz in row:
            out_objs.append({
                "stl": str(sp),
                "name": name,
                "x": round(cur_x + sx * 0.5, 2),
                "y": round(cur_y + rh * 0.5, 2),
            })
            cur_x += sx + gap
        cur_y += rh + gap
    return out_objs


def pack_kit_3mf(
    *,
    kit_id: str,
    title: str,
    out_3mf: Path,
    plates_spec: List[Dict[str, Any]],
    printer: str = "auto",
) -> Dict[str, Any]:
    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    plates_manifest = []
    for pspec in plates_spec:
        bed_mm = float(pspec.get("bed_mm", 256.0))
        objs = pspec.get("explicit_objects") or _layout_plate_objects(pspec["stls"], bed_mm=bed_mm, gap=float(pspec.get("gap", 10.0)))
        plates_manifest.append({
            "name": pspec["name"],
            "color": "#7D8085",
            "filament_idx": 1,
            "preset": "zero_support",
            "overrides": {
                "wall_loops": "3",
                "sparse_infill_density": "10%",
                "sparse_infill_pattern": "gyroid",
                "brim_type": "no_brim",
            },
            "objects": objs,
        })

    manifest = {
        "title": title,
        "output": str(out_3mf),
        "printer": printer,
        "filaments": ["#7D8085"],
        "quality": "standard_020",
        "audit": False,
        "project_overrides": {
            "enable_support": "0",
            "support_style": "tree_slim",
            "tree_support_wall_count": "1",
            "support_top_z_distance": "0.3",
        },
        "plates": plates_manifest,
    }
    mp = out_3mf.with_suffix(".manifest.json")
    mp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    try:
        pack_3mf.pack_from_manifest(mp, run_audit_override=False)
    finally:
        mp.unlink(missing_ok=True)

    aud = plate_audit.audit_3mf(out_3mf, render_3d=True)
    audit_jpg = Path(str(out_3mf).replace(".3mf", "_PlateAudit_3D.jpg"))
    return {
        "kit_id": kit_id,
        "title": title,
        "tmf": str(out_3mf),
        "audit_3d_jpg": str(audit_jpg),
        "failures": aud.get("failures", []),
        "warnings": aud.get("warnings", []),
        "pass": len(aud.get("failures", [])) == 0,
    }


def pack_all_champions(champions: Dict[str, str]) -> Dict[str, Any]:
    """
    `champions` maps kit_id -> winning round tag, e.g.:
        {"IB08": "r2", "IB02": "r2", "IB03": "r2", "IB04": "r2"}
    """
    drive = find_drive_root()
    suite_dir = drive / "Grim Dark" / "20_IronBastion_Tournament_Sector_Suite"
    out_3mf_dir = suite_dir / "05_Print_Ready_3MFs"
    out_3mf_dir.mkdir(parents=True, exist_ok=True)
    builds_dir = suite_dir / "04_AutoLab_Builds"
    fp_dir = suite_dir / "03_Footprints_Missing_Shapes"

    results: Dict[str, Any] = {}

    # 1. IB08 Obsidian Stepped Obelisk L-Ruin (1-plate X1C/P2S: Walls + Deck side by side, or 2 clean plates)
    r8 = champions["IB08"]
    b8 = builds_dir / "IB08_Obsidian_Stepped_Obelisk_Ruin" / r8
    # Walls is ~220x136, Deck is ~137x85 -> fits nicely on 2 clean plates OR let's check single plate:
    # Actually 136 + 10 + 85 = 231 mm <= 236 mm! Let's pack Plate 1 Walls + Plate 2 Deck? Wait — 1-plate X1C fits BOTH!
    results["IB08"] = pack_kit_3mf(
        kit_id="IB08",
        title="Obsidian Stepped Obelisk Ruin 28mm | GrimDad",
        out_3mf=out_3mf_dir / "IB08_Obsidian_Stepped_Obelisk_Ruin_GrimDad.3mf",
        printer="p2s",
        plates_spec=[
            {
                "name": "Plate 1 - IB08 Complete Ruin & 3in Deck",
                "bed_mm": 256.0,
                "gap": 8.0,
                "stls": [
                    ("IB08_Obsidian_Walls_L", b8 / f"IB08_{r8}_Walls_L.stl"),
                    ("IB08_Obsidian_Deck_3in", b8 / f"IB08_{r8}_Deck_3in.stl"),
                ],
            }
        ],
    )

    # 2. IB04 Armored Linear Defense Wall (1-plate A1 Mini native! Both halves <= 135x64 -> 135x138 total!)
    r4 = champions["IB04"]
    b4 = builds_dir / "IB04_Armored_Linear_Defense_Wall" / r4
    results["IB04"] = pack_kit_3mf(
        kit_id="IB04",
        title="Armored Defense Line 10x2.5in 28mm | GrimDad",
        out_3mf=out_3mf_dir / "IB04_Armored_Linear_Defense_Wall_10x2p5_A1Mini_GrimDad.3mf",
        printer="a1m",
        plates_spec=[
            {
                "name": "Plate 1 - IB04 Complete 10in Wall (A1 Mini)",
                "bed_mm": 180.0,
                "gap": 10.0,
                "stls": [
                    ("IB04_Defense_Wall_Left", b4 / f"IB04_{r4}_Left_Half.stl"),
                    ("IB04_Defense_Wall_Right", b4 / f"IB04_{r4}_Right_Half.stl"),
                ],
            }
        ],
    )

    # 3. IB03 U-Shaped Foundry Fortress (2-plate X1C: Plate 1 Rear Bulkhead + Catwalk Deck; Plate 2 Left & Right Wings)
    r3 = champions["IB03"]
    b3 = builds_dir / "IB03_UShaped_Foundry_Fortress" / r3
    results["IB03"] = pack_kit_3mf(
        kit_id="IB03",
        title="U-Shaped Foundry Ruin 28mm | GrimDad",
        out_3mf=out_3mf_dir / "IB03_UShaped_Foundry_Fortress_GrimDad.3mf",
        printer="p2s",
        plates_spec=[
            {
                "name": "Plate 1 - Rear Bulkhead & 3in Checkerplate Catwalk",
                "bed_mm": 256.0,
                "gap": 12.0,
                "stls": [
                    ("IB03_Rear_Bulkhead_Wall", b3 / f"IB03_{r3}_Rear_Bulkhead.stl"),
                    ("IB03_Catwalk_Deck_3in", b3 / f"IB03_{r3}_Catwalk_Deck_3in.stl"),
                ],
            },
            {
                "name": "Plate 2 - Left & Right Flanking Wings",
                "bed_mm": 256.0,
                "gap": 14.0,
                "stls": [
                    ("IB03_Left_Wing", b3 / f"IB03_{r3}_Left_Wing.stl"),
                    ("IB03_Right_Wing", b3 / f"IB03_{r3}_Right_Wing.stl"),
                ],
            },
        ],
    )

    # 4. IB02 Stackable 3-Story Grand Gothic L-Ruin (2-plate X1C: Plate 1 Ground L + Floor 2; Plate 2 Upper Stack L + Floor 3)
    r2 = champions["IB02"]
    b2 = builds_dir / "IB02_Stackable_3Story_Gothic_Ruin" / r2
    results["IB02"] = pack_kit_3mf(
        kit_id="IB02",
        title="Stackable 3-Story Gothic Ruin 28mm | GrimDad",
        out_3mf=out_3mf_dir / "IB02_Stackable_3Story_Gothic_Ruin_GrimDad.3mf",
        printer="p2s",
        plates_spec=[
            {
                "name": "Plate 1 - Ground Story L-Walls & 3in Floor 2 Deck",
                "bed_mm": 256.0,
                "gap": 8.0,
                "stls": [
                    ("IB02_Ground_L_Walls", b2 / f"IB02_{r2}_Ground_L_Walls.stl"),
                    ("IB02_Floor2_Deck_3in", b2 / f"IB02_{r2}_Floor2_Deck_3in.stl"),
                ],
            },
            {
                "name": "Plate 2 - Upper Stack Walls & 6in Floor 3 Deck",
                "bed_mm": 256.0,
                "gap": 8.0,
                "stls": [
                    ("IB02_Upper_Stack_Walls", b2 / f"IB02_{r2}_Upper_Stack_Walls.stl"),
                    ("IB02_Floor3_Deck_6in", b2 / f"IB02_{r2}_Floor3_Deck_6in.stl"),
                ],
            },
        ],
    )

    # 5. Missing 2026 Tournament Area Footprints (A1 Mini native 4-plate set, every plate <= 165x165 mm!)
    results["FP_2026"] = pack_kit_3mf(
        kit_id="FP_2026",
        title="Modular Tournament Footprints 28mm | GrimDad",
        out_3mf=out_3mf_dir / "IB_Footprints_Triangle_And_Lines_A1Mini_GrimDad.3mf",
        printer="a1m",
        plates_spec=[
            {
                "name": "Plate 1 - 11.5x8 Triangle Corner + 6x2 Short Line",
                "bed_mm": 180.0,
                "gap": 6.0,
                "stls": [
                    ("FP_Tri_L_A_Corner", fp_dir / "FP_11p5x8_Triangle_L" / "FP_11p5x8_Tri_L_A_Corner.stl"),
                    ("FP_6x2_ShortLine", fp_dir / "FP_6x2_ShortLine" / "FP_6x2_ShortLine.stl"),
                ],
            },
            {
                "name": "Plate 2 - 11.5x8 Triangle North Wing + 10x2.5 Left",
                "bed_mm": 180.0,
                "gap": 6.0,
                "stls": [
                    ("FP_Tri_L_B_North", fp_dir / "FP_11p5x8_Triangle_L" / "FP_11p5x8_Tri_L_B_NorthWing.stl"),
                    ("FP_10x2p5_Left", fp_dir / "FP_10x2p5_LongLine" / "FP_10x2p5_Left.stl"),
                ],
            },
            {
                "name": "Plate 3 - 11.5x8 Triangle East Apex + 10x2.5 Right",
                "bed_mm": 180.0,
                "gap": 6.0,
                "stls": [
                    ("FP_Tri_L_C_East", fp_dir / "FP_11p5x8_Triangle_L" / "FP_11p5x8_Tri_L_C_EastApex.stl"),
                    ("FP_10x2p5_Right", fp_dir / "FP_10x2p5_LongLine" / "FP_10x2p5_Right.stl"),
                ],
            },
        ],
    )

    # Full IP Firewall sweep across ALL titles, filenames, and markdown docs in the entire suite!
    ip_violations = []
    for p in suite_dir.rglob("*"):
        if p.is_file():
            fn_hits = scan_ip_firewall(p.name, surface="filename")
            if fn_hits:
                ip_violations.append({"file": str(p), "surface": "filename", "hits": fn_hits})
            if p.suffix.lower() in (".md", ".json", ".txt"):
                txt = p.read_text(encoding="utf-8", errors="replace")
                tx_hits = scan_ip_firewall(txt, surface="document")
                if tx_hits:
                    ip_violations.append({"file": str(p), "surface": "document", "hits": tx_hits})
    for k, res in results.items():
        tchk = audit_terrain_ip_metadata(title=res["title"], filenames=[Path(res["tmf"]).name])
        if not tchk["ip_clean"]:
            ip_violations.append({"kit": k, "surface": "title", "hits": tchk["violations"]})

    summary = {
        "champions": champions,
        "all_3mfs_pass": all(r["pass"] for r in results.values()),
        "ip_firewall_clean": len(ip_violations) == 0,
        "ip_violations": ip_violations,
        "kits": results,
    }
    (out_3mf_dir / "suite_3mf_and_ip_audit.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    raw = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"IB08": "r1", "IB04": "r1", "IB03": "r1", "IB02": "r1"}
    pack_all_champions(raw)
