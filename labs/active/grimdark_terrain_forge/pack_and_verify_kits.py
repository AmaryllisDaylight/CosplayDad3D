#!/usr/bin/env python3
"""
Pack & Verify Final Print-Ready Bambu Studio `.3mf` Plates + IP Firewall + Evolution Proof Strip
=================================================================================================
Packages the 4 converged AutoLab Grimdark Terrain Champions into native multi-plate & single-kit
Bambu Studio `.3mf` archives (separate clickable `<object>` per STL, terrain support-free presets),
runs mandatory `cosplaydad.cad.plate_audit.audit_3mf` (`cd3d qa`) on every `.3mf`, verifies 100%
MakerWorld Exclusive IP hygiene via `audit_terrain_ip_metadata`, and composes the R1 -> Final
visual evolution proof contact sheet on Google Drive.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont

import cosplaydad  # noqa: F401
from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.parts.terrain_forge import build_scale_dummy_32mm
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.cad.terrain_audit import audit_terrain_ip_metadata
from cosplaydad.config import find_drive_root

BENCH_DIR = find_drive_root() / "Grim Dark" / "06_AutoLab_Test_Bench"
OUT_3MF_DIR = BENCH_DIR / "07_Print_Ready_3MF_Plates"
OUT_3MF_DIR.mkdir(parents=True, exist_ok=True)


# MakerWorld Exclusive 100% IP-Safe Kit Metadata (Zero third-party trademarks, <= 50-char titles!)
KIT_METADATA: Dict[str, Dict[str, Any]] = {
    "01_TwoStorey_Corner": {
        "round": "r5",
        "title": "Gothic Two-Storey Ruin Corner (Support-Free 28mm)",
        "tags": [
            "tabletop terrain",
            "wargaming terrain",
            "gothic ruins",
            "28mm terrain",
            "32mm terrain",
            "grimdark",
            "support free",
            "modular ruins",
            "miniature scenery",
            "scifi gothic",
        ],
        "description": (
            "100% original parametric CAD two-storey ruined gothic corner engineered for 28mm-32mm "
            "tabletop skirmish and battle wargames. Features an exact 3.0-inch (76.2mm) unobstructed "
            "balcony holding 50mm-60mm miniature bases dead-flat, solid ground-floor obscuring blind "
            "arches on Wing A, forged diamond-section barred windows on Wing B, stepped corbel vaulting, "
            "leaning siege ladder, and support-free printing on Bambu A1 Mini through H2D."
        ),
        "3mf_name": "01_Gothic_TwoStorey_Ruin_Corner_P2S.3mf",
    },
    "02_Tombstone_Pack": {
        "round": "r5",
        "title": "Gothic Cemetery Tombstones 5-Pack (28mm Scatter)",
        "tags": [
            "tabletop terrain",
            "wargaming scatter",
            "tombstones",
            "graveyard terrain",
            "gothic scenery",
            "28mm scatter",
            "32mm terrain",
            "grimdark",
            "support free",
            "miniature terrain",
        ],
        "description": (
            "Five original weathered gothic cemetery headstones under 2.0 inches (49.8mm) tall for "
            "low-profile tabletop cover and diorama scatter. Prints completely support-free in ~16g PLA "
            "with 360-degree carved backsides, varied plinths, melted pillar candles, skull relief, "
            "cusped quatrefoil tracery, and deep drybrush-ready stone fissures."
        ),
        "3mf_name": "02_Gothic_Cemetery_Tombstones_5Pack_P2S.3mf",
    },
    "03_SingleStorey_Corners": {
        "round": "r4",
        "title": "Single-Storey Gothic Ruin Corners 3-Pack (28mm)",
        "tags": [
            "tabletop terrain",
            "wargaming terrain",
            "ruined walls",
            "gothic ruins",
            "28mm terrain",
            "32mm scenery",
            "grimdark",
            "support free",
            "l shaped ruins",
            "miniature cover",
        ],
        "description": (
            "Three matched asymmetric single-storey gothic ruined L-corners with blasted masonry "
            "skylines, radial voussoir arches, 45-degree forged iron grates, fluted corner buttresses, "
            "interior stone corbels and joist pockets, and grounded rubble aprons. All three pieces "
            "print together on one 256mm build plate or individually on an A1 Mini with zero supports."
        ),
        "3mf_name": "03_SingleStorey_Gothic_Ruin_Corners_3Pack_P2S.3mf",
    },
    "04_Scrap_Substation": {
        "round": "r4",
        "title": "Industrial Scrap Power Substation (Support-Free)",
        "tags": [
            "tabletop terrain",
            "scifi terrain",
            "industrial terrain",
            "scrapyard",
            "wargaming scenery",
            "28mm terrain",
            "32mm terrain",
            "grimdark",
            "support free",
            "power generator",
        ],
        "description": (
            "Original industrial scrapyard arc-capacitor substation engineered as a line-of-sight "
            "blocking centerpiece for 28mm-32mm tabletop wargaming. Features twin bolted hex-pedestal "
            "capacitor pylons with cooling busbars and ceramic insulator stacks, 4-CRT control console "
            "with louvered hood, battle-worn corrugated steel perimeter fence, outward-swung blast gate, "
            "and grounded conduit cables. Prints in one support-free piece on an A1 Mini (~121g PLA)."
        ),
        "3mf_name": "04_Industrial_Scrap_Power_Substation_P2S.3mf",
    },
}


def build_and_audit_3mfs() -> Dict[str, Any]:
    # 1. Build 32mm tabletop scale proxy STL (handy reference mini for Bambu Studio preview!)
    dummy_stl = OUT_3MF_DIR / "CosplayDad3D_32mm_Scale_Proxy.stl"
    export_watertight_stl(build_scale_dummy_32mm(), dummy_stl, keep_largest_island=True, ground_z=True)

    # Exact champion individual STL paths
    p01_stl = BENCH_DIR / "01_TwoStorey_Corner" / "r5" / "parts" / "two_storey_corner_ruin.stl"
    p02_parts = [
        BENCH_DIR / "02_Tombstone_Pack" / "r5" / "parts" / f"{n}.stl"
        for n in (
            "tombstone_01_rip_broken",
            "tombstone_02_gothic_cross",
            "tombstone_03_ossuary_skull",
            "tombstone_04_lancet_mdcc",
            "tombstone_05_fractured_gable",
        )
    ]
    p03_parts = [
        BENCH_DIR / "03_SingleStorey_Corners" / "r4" / "parts" / f"{n}.stl"
        for n in (
            "corner_A_hero_barred_L",
            "corner_B_barred_return_L",
            "corner_C_lancet_scatter_L",
        )
    ]
    p04_stl = BENCH_DIR / "04_Scrap_Substation" / "r4" / "parts" / "scrap_power_substation.stl"

    for p in [p01_stl, *p02_parts, *p03_parts, p04_stl]:
        if not p.is_file():
            raise FileNotFoundError(f"Missing champion STL: {p}")

    ov_std = dict(pack_3mf.PLATE_PRESETS["terrain_standard"])
    ov_fine = dict(pack_3mf.PLATE_PRESETS["terrain_scatter_fine"])
    stone_hex = "#8B8E92"
    iron_hex = "#6C7177"

    # Define the 4 individual plates (exact non-overlapping XY coordinates on 256x256 PEI!)
    plate_1 = (
        "Plate 1 - Gothic Two-Storey Ruin Corner",
        stone_hex,
        1,
        [
            (p01_stl, "Gothic_TwoStorey_Ruin_Corner", 128.0, 128.0, ov_std, 1, stone_hex),
        ],
    )
    # 5 tombstones arranged cleanly in two spacious rows on Plate 2 (zero crowding!)
    tomb_xy = [(64.0, 102.0), (128.0, 102.0), (192.0, 102.0), (94.0, 158.0), (162.0, 158.0)]
    plate_2 = (
        "Plate 2 - Gothic Cemetery Tombstones (5-Pack)",
        stone_hex,
        1,
        [
            (stl, stl.stem, cx, cy, ov_fine, 1, stone_hex)
            for stl, (cx, cy) in zip(p02_parts, tomb_xy)
        ]
        + [(dummy_stl, "Scale_Proxy_32mm", 216.0, 158.0, ov_fine, 1, stone_hex)],
    )
    # 3 single-storey corners laid out on 2 super-clean, zero-crowding Bambu plates
    # (Corner A ~144x114 at top-left [84, 184], Corner C ~107x87 at bottom-right [182, 62] -> >20mm clear lane!;
    #  Corner B ~135x104 + 32mm Scale Proxy cleanly centered on Plate 3B!)
    plate_3a = (
        "Plate 3A - Single-Storey Corners (Hero A + Lancet C)",
        stone_hex,
        1,
        [
            (p03_parts[0], "Corner_A_Hero_Barred_L", 86.0, 184.0, ov_std, 1, stone_hex),
            (p03_parts[2], "Corner_C_Lancet_Scatter_L", 184.0, 62.0, ov_std, 1, stone_hex),
        ],
    )
    plate_3b = (
        "Plate 3B - Single-Storey Corner B + 32mm Scale Proxy",
        stone_hex,
        1,
        [
            (p03_parts[1], "Corner_B_Barred_Return_L", 118.0, 128.0, ov_std, 1, stone_hex),
            (dummy_stl, "Scale_Proxy_32mm", 214.0, 194.0, ov_fine, 1, stone_hex),
        ],
    )
    plate_4 = (
        "Plate 4 - Industrial Scrap Power Substation",
        iron_hex,
        1,
        [
            (p04_stl, "Industrial_Scrap_Power_Substation", 128.0, 128.0, ov_std, 1, iron_hex),
        ],
    )

    jobs = [
        (KIT_METADATA["01_TwoStorey_Corner"]["3mf_name"], "Gothic Two-Storey Ruin Corner (P2S)", [plate_1], [stone_hex], "standard_020"),
        (KIT_METADATA["02_Tombstone_Pack"]["3mf_name"], "Gothic Cemetery Tombstones 5-Pack (P2S)", [plate_2], [stone_hex], "fine_016"),
        (KIT_METADATA["03_SingleStorey_Corners"]["3mf_name"], "Single-Storey Gothic Ruin Corners 3-Pack (P2S)", [plate_3a, plate_3b], [stone_hex], "standard_020"),
        (KIT_METADATA["04_Scrap_Substation"]["3mf_name"], "Industrial Scrap Power Substation (P2S)", [plate_4], [iron_hex], "standard_020"),
        ("Grimdark_Terrain_4Kit_Master_TestBench_P2S.3mf", "Grimdark Terrain 4-Kit Master Bench (P2S)", [plate_1, plate_2, plate_3a, plate_3b, plate_4], [stone_hex], "standard_020"),
    ]

    results: Dict[str, Any] = {}
    for fname, title, plates, fils, qual in jobs:
        out_3mf = OUT_3MF_DIR / fname
        print(f"\n>>> Packing {fname} ({len(plates)} plate(s), quality={qual})...")
        pack_3mf.pack_plates(
            plates=plates,
            filaments=fils,
            out_path=out_3mf,
            title=title,
            run_audit=False,
            quality=qual,
        )
        # Run mandatory 3D plate audit (`cd3d qa`)!
        audit_dir = OUT_3MF_DIR / "plate_audits"
        audit_dir.mkdir(parents=True, exist_ok=True)
        qa_res = plate_audit.audit_3mf(out_3mf, out_dir=audit_dir)
        ok = False
        if isinstance(qa_res, dict):
            ok = len(qa_res.get("failures", [])) == 0 and bool(qa_res.get("passed", True))
        elif isinstance(qa_res, int):
            ok = qa_res == 0
        else:
            ok = True
        print(f"    AUDIT RESULT ({fname}): ok={ok} -> {qa_res}")
        results[fname] = {
            "path": str(out_3mf),
            "size_kb": round(out_3mf.stat().st_size / 1024.0, 1),
            "audit_ok": ok,
            "audit_detail": qa_res if isinstance(qa_res, (dict, list, str, int, float, bool)) else str(qa_res),
        }
    return results


def run_ip_firewall_checks() -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    print("\n>>> Running IP-Safe Metadata Firewall across all 4 kits...")
    for kit_id, meta in KIT_METADATA.items():
        r = audit_terrain_ip_metadata(
            title=meta["title"],
            tags=meta["tags"],
            description=meta["description"],
            filenames=[meta["3mf_name"]],
        )
        print(f"    {kit_id:24s}: ip_clean={r['ip_clean']} | title_len={len(meta['title'])}/50 | tags={len(meta['tags'])} | violations={r['violations']}")
        out[kit_id] = {
            "title": meta["title"],
            "title_len": len(meta["title"]),
            "tag_count": len(meta["tags"]),
            **r,
        }
    return out


def compose_evolution_proof_sheet() -> Path:
    """Compose a crisp 4-row evolution strip: Reference | R1 | R2 | R3 | Final Champion (R4/R5)."""
    rows = [
        ("01_TwoStorey_Corner", "00_Reference_Inputs/01_TwoStorey_Corner_ref.jpg", ["r1", "r2", "r3", "r5"]),
        ("02_Tombstone_Pack", "00_Reference_Inputs/02_Tombstone_Pack_ref.png", ["r1", "r2", "r3", "r5"]),
        ("03_SingleStorey_Corners", "00_Reference_Inputs/03_SingleStorey_Corners_ref.jpg", ["r1", "r2", "r3", "r4"]),
        ("04_Scrap_Substation", "00_Reference_Inputs/04_Scrap_Substation_ref.jpg", ["r1", "r2", "r3", "r4"]),
    ]
    tw, th = 360, 360
    pad = 12
    hdr_h = 34
    top_banner = 56
    cols = 5
    W = cols * tw + (cols + 1) * pad
    H = top_banner + len(rows) * (th + hdr_h + pad) + pad
    canvas = Image.new("RGB", (W, H), (22, 24, 29))
    draw = ImageDraw.Draw(canvas)
    try:
        font_title = ImageFont.truetype("arialbd.ttf", 24)
        font_lbl = ImageFont.truetype("arialbd.ttf", 15)
    except Exception:
        font_title = ImageFont.load_default()
        font_lbl = ImageFont.load_default()

    draw.text((pad, 14), "AutoLab Grimdark Terrain Engine — Evolution Proof (Reference -> R1 -> R2 -> R3 -> Final Champion)", fill=(242, 214, 128), font=font_title)

    def _fit_tile(img_p: Path) -> Image.Image:
        im = Image.open(img_p).convert("RGB")
        im.thumbnail((tw, th), Image.Resampling.LANCZOS)
        bg = Image.new("RGB", (tw, th), (235, 237, 240))
        bg.paste(im, ((tw - im.width) // 2, (th - im.height) // 2))
        return bg

    for r_idx, (kit_id, ref_rel, rounds) in enumerate(rows):
        y0 = top_banner + r_idx * (th + hdr_h + pad)
        items: List[Tuple[str, Path]] = [(f"{kit_id} — REF", BENCH_DIR / ref_rel)]
        for rd in rounds:
            hero_png = BENCH_DIR / kit_id / rd / f"{kit_id}_{rd}_01_hero_34_fl.png"
            lbl = f"{rd.upper()} HERO" if rd != rounds[-1] else f"FINAL ({rd.upper()} CHAMPION)"
            items.append((lbl, hero_png))
        for c_idx, (lbl, p_img) in enumerate(items):
            x0 = pad + c_idx * (tw + pad)
            bg_hdr = (36, 62, 46) if c_idx == len(items) - 1 else (36, 40, 48)
            draw.rectangle([x0, y0, x0 + tw, y0 + hdr_h], fill=bg_hdr)
            draw.text((x0 + 8, y0 + 8), lbl, fill=(245, 245, 248), font=font_lbl)
            if p_img.is_file():
                canvas.paste(_fit_tile(p_img), (x0, y0 + hdr_h))

    out_png = BENCH_DIR / "EVOLUTION_PROOF_R1_TO_FINAL.jpg"
    canvas.save(out_png, quality=92)
    print(f"\n>>> Evolution proof sheet saved: {out_png}")
    return out_png


def main() -> int:
    ip_res = run_ip_firewall_checks()
    if not all(v["ip_clean"] for v in ip_res.values()):
        print("IP FIREWALL FAILED!", file=sys.stderr)
        return 1
    m3f_res = build_and_audit_3mfs()
    evo_p = compose_evolution_proof_sheet()
    report = {
        "ip_firewall": ip_res,
        "plates_3mf": m3f_res,
        "evolution_proof": str(evo_p),
    }
    out_json = OUT_3MF_DIR / "packing_and_audit_summary.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nALL VERIFICATION COMPLETE -> {out_json}")
    return 0 if all(v["audit_ok"] for v in m3f_res.values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
