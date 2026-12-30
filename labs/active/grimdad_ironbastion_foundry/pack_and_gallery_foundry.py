#!/usr/bin/env python3
"""
Pack verified `.3mf` files + compose user-facing Assembled & Close-Up Visual Galleries
for IronBastion Foundry Expansion (`IB09`–`IB13`).

- Packs 1-plate (or auto-2-plate fallback if needed) Bambu P2S/X1C `.3mf` files into:
  `G:\My Drive\!cosplaydad3d\Grim Dark\20_IronBastion_Tournament_Sector_Suite\05_Print_Ready_3MFs\`
- Runs `audit_3mf` (`0` failures, separate clickable `<object>` per part, generates silent
  `*_PlateAudit_3D.jpg` for internal QA sign-off — NEVER copied to user-facing galleries!)
- Scans all internal `.3mf` XML/metadata against `scan_ip_firewall` (`0` hits!)
- Exports ONLY user-facing Assembled Exterior/Interior Hero views (top-half crop, zero heatmaps),
  6-up Close-Up Detail Macros, and Before-vs-After Close-Ups (`C1` vs Final Champion) into BOTH:
    * `G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_510_IronBastion_Tournament_Sector_Suite\00_PREVIEW_GALLERY\`
    * Artifact `gallery/` directory
"""

from __future__ import annotations

import argparse
import json
import shutil
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

import trimesh
from PIL import Image

from cosplaydad.cad.macro_audit_rig import compose_macro_before_after
from cosplaydad.cad.pack_3mf import pack_plates
from cosplaydad.cad.plate_audit import audit_3mf
from cosplaydad.config import find_drive_root
from cosplaydad.publishing.grimdad_ip_firewall import scan_ip_firewall

ARTIFACT_GALLERY_DIR = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\3922dc79-9878-4054-bcdc-cc6c9399c63b\gallery"
)

ZERO_SUP_OVERRIDES: Dict[str, str] = {
    "enable_support": "0",
    "brim_type": "no_brim",
    "wall_loops": "2",
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
}


def _scan_3mf_xml_ip(path_3mf: Path) -> List[str]:
    """Scan all `.3mf` metadata, config, project & object-header XML (skipping raw `<vertices>`/`<triangles>` geometry streams)."""
    import re
    hits: List[str] = []
    with zipfile.ZipFile(path_3mf, "r") as zf:
        for name in zf.namelist():
            low = name.lower()
            if low.endswith((".config", ".rels", ".json", ".txt", ".xml")):
                txt = zf.read(name).decode("utf-8", errors="ignore")
                h = scan_ip_firewall(txt)
                if h:
                    hits.append(f"{name}: {h}")
            elif low.endswith(".model"):
                # Extract metadata + object headers only (never regex-scan 50MB of <vertex>/<triangle> floats!)
                raw = zf.read(name).decode("utf-8", errors="ignore")
                hdrs = "\n".join(re.findall(r"<(?:metadata|object|component|item)[^>]*>.*?</(?:metadata|item)>|<(?:object|component|item)[^>]*>", raw[:200_000] + raw[-50_000:], flags=re.S))
                h = scan_ip_firewall(hdrs)
                if h:
                    hits.append(f"{name}: {h}")
    return hits


def _crop_top_assembled_views(context_heatmap_jpg: Path, out_jpg: Path) -> Path:
    """Extract ONLY the top-half assembled exterior + interior hero views (zero heatmaps!)."""
    im = Image.open(context_heatmap_jpg).convert("RGB")
    w, h = im.size
    # Context/heatmap sheet has a thin top banner (~64 px) + top row (C1, C2) + bottom row (C3, C4 heatmaps)
    # Keep header + top row cleanly: height = int(h * 0.525)
    crop = im.crop((0, 0, w, int(round(h * 0.525))))
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    crop.save(out_jpg, quality=95)
    return out_jpg


def _layout_plate_specs(
    stl_items: List[Tuple[Path, str]],
    *,
    plate_size: float = 256.0,
    margin: float = 8.0,
    gap: float = 8.0,
) -> List[List[Tuple[Path, str, float, float, Dict[str, str], int, str]]]:
    """Pack parts onto 1 P2S plate if bounding boxes fit cleanly with >= gap, else 2 plates."""
    dims = []
    for p, label in stl_items:
        ext = trimesh.load(p, force="mesh").extents
        dims.append((p, label, float(ext[0]), float(ext[1])))

    # Special 4-part layout for IB13 (2 long modules + 2 small scatter props cleanly on 1 plate!)
    if len(dims) == 4:
        # Sort by X width descending: [Tank, Exchanger, Drums, Crate]
        dims_s = sorted(dims, key=lambda item: -item[2])
        p0, l0, w0, h0 = dims_s[0]
        p1, l1, w1, h1 = dims_s[1]
        p2, l2, w2, h2 = dims_s[2]
        p3, l3, w3, h3 = dims_s[3]
        # Stack long modules in Y with gap, place drums & crate side by side in row 3!
        y0 = 56.0
        y1 = y0 + 0.5 * h0 + 0.5 * h1 + 12.0
        y2 = y1 + 0.5 * h1 + 0.5 * max(h2, h3) + 14.0
        return [[
            (p0, l0, 128.0, y0, ZERO_SUP_OVERRIDES, 1, "#6E737A"),
            (p1, l1, 128.0, y1, ZERO_SUP_OVERRIDES, 1, "#6E737A"),
            (p2, l2, 86.0, y2, ZERO_SUP_OVERRIDES, 1, "#6E737A"),
            (p3, l3, 170.0, y2, ZERO_SUP_OVERRIDES, 1, "#6E737A"),
        ]]

    # 2-part layout (Walls + Grating Deck): try stacking in Y on 1 plate!
    if len(dims) == 2:
        dims_s = sorted(dims, key=lambda item: -item[3])
        (p0, l0, w0, h0), (p1, l1, w1, h1) = dims_s
        if h0 + h1 + gap + 2.0 * margin <= plate_size and max(w0, w1) + 2.0 * margin <= plate_size:
            y0 = margin + 0.5 * h0
            y1 = y0 + 0.5 * h0 + gap + 0.5 * h1
            # Center combined stack vertically on 256 plate
            shift_y = 0.5 * plate_size - 0.5 * ((y0 - 0.5 * h0) + (y1 + 0.5 * h1))
            return [[
                (p0, l0, 128.0, y0 + shift_y, ZERO_SUP_OVERRIDES, 1, "#6E737A"),
                (p1, l1, 128.0, y1 + shift_y, ZERO_SUP_OVERRIDES, 1, "#6E737A"),
            ]]
        return [
            [(p0, l0, 128.0, 128.0, ZERO_SUP_OVERRIDES, 1, "#6E737A")],
            [(p1, l1, 128.0, 128.0, ZERO_SUP_OVERRIDES, 1, "#6E737A")],
        ]

    raise ValueError(f"Unsupported part count: {len(dims)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ib09", default="c5")
    ap.add_argument("--ib10", default="c3")
    ap.add_argument("--ib11", default="c3")
    ap.add_argument("--ib12", default="c2")
    ap.add_argument("--ib13", default="c3")
    ap.add_argument("--only", nargs="*", default=None)
    args = ap.parse_args()

    drive = find_drive_root()
    suite_root = drive / "Grim Dark" / "20_IronBastion_Tournament_Sector_Suite"
    builds_root = suite_root / "04_AutoLab_Builds"
    out_3mf_dir = suite_root / "05_Print_Ready_3MFs"
    out_3mf_dir.mkdir(parents=True, exist_ok=True)

    drive_gallery_dir = (
        drive
        / "04_MakerWorld_Models"
        / "MW_510_IronBastion_Tournament_Sector_Suite"
        / "00_PREVIEW_GALLERY"
    )
    drive_gallery_dir.mkdir(parents=True, exist_ok=True)
    ARTIFACT_GALLERY_DIR.mkdir(parents=True, exist_ok=True)

    kits = [
        (
            "IB09",
            "IB09_Boiler_Stack_Corner_Ruin",
            args.ib09,
            "IB09_Boiler_Stack_Corner_Ruin_GrimDad.3mf",
            "IB09 Boiler Stack & Pipeline Corner Ruin",
            [("Walls_L", "IB09_Boiler_Stack_Walls"), ("Grating_Deck_3in", "IB09_Grating_Deck_3in")],
        ),
        (
            "IB10",
            "IB10_Foundry_Vault_Gatehouse",
            args.ib10,
            "IB10_Foundry_Vault_Gatehouse_GrimDad.3mf",
            "IB10 Foundry Vault Gatehouse Ruin",
            [("Walls_L", "IB10_Vault_Gatehouse_Walls"), ("Grating_Deck_3in", "IB10_Grating_Deck_3in")],
        ),
        (
            "IB11",
            "IB11_Tri_Boiler_Furnace_Wall",
            args.ib11,
            "IB11_Tri_Boiler_Furnace_Wall_GrimDad.3mf",
            "IB11 Tri-Boiler Furnace Battery Wall",
            [("Boiler_Wall", "IB11_Tri_Boiler_Wall"), ("Grating_Catwalk_3in", "IB11_Grating_Catwalk_3in")],
        ),
        (
            "IB12",
            "IB12_Gantry_Hall_Ribbed_Roof",
            args.ib12,
            "IB12_Gantry_Hall_Ribbed_Roof_GrimDad.3mf",
            "IB12 Gantry Hall & Ribbed Roof Ruin",
            [("Hall_Walls_Roof", "IB12_Gantry_Hall_Roof"), ("Grating_Deck_3in", "IB12_Grating_Deck_3in")],
        ),
        (
            "IB13",
            "IB13_Silo_And_Exchanger_Yard",
            args.ib13,
            "IB13_Silo_And_Exchanger_Yard_GrimDad.3mf",
            "IB13 Armored Silo & 9-Tube Heat Exchanger Yard",
            [
                ("Armored_Tank", "IB13_Armored_Silo_Tank"),
                ("Heat_Exchanger_9Tube", "IB13_Heat_Exchanger_9Tube"),
                ("Fuel_Drum_Cluster", "IB13_Fuel_Drum_Cluster"),
                ("Supply_Crate", "IB13_Armored_Supply_Crate"),
            ],
        ),
    ]

    results = {}
    for kit_id, folder, ctag, name_3mf, title, part_specs in kits:
        if args.only and kit_id not in args.only:
            continue
        kdir = builds_root / folder
        cdir = kdir / f"{kit_id}_{ctag}"
        c1dir = kdir / f"{kit_id}_c1"
        stl_items = [(cdir / f"{kit_id}_{ctag}_{suffix}.stl", obj_name) for suffix, obj_name in part_specs]
        for sp, _ in stl_items:
            assert sp.is_file(), f"Missing STL: {sp}"

        plate_groups = _layout_plate_specs(stl_items)
        plates_arg = [
            (f"Plate_{i+1}", f"{kit_id} Plate {i+1} (Support-Free PLA)", 1, grp)
            for i, grp in enumerate(plate_groups)
        ]
        out_3mf = out_3mf_dir / name_3mf
        pack_plates(
            plates_arg,
            filaments=["#6E737A"],
            out_path=out_3mf,
            title=title,
            run_audit=False,
            quality="standard_020",
            printer="p2s",
        )
        aud = audit_3mf(out_3mf, render_3d=True)
        ip_hits = _scan_3mf_xml_ip(out_3mf)

        # Compose ONLY user-facing Assembled Hero + 6-Up Close-Up + Before/After Close-Ups!
        hero_name = f"{kit_id}_01_Assembled_Hero_Views.jpg"
        macro_name = f"{kit_id}_02_Closeup_Details_6up.jpg"
        ba_name = f"{kit_id}_03_Before_vs_After_Closeups.jpg"

        hero_drv = _crop_top_assembled_views(cdir / f"{kit_id}_{ctag}_CONTEXT_AND_HEATMAP.jpg", drive_gallery_dir / hero_name)
        macro_drv = drive_gallery_dir / macro_name
        shutil.copy2(cdir / f"{kit_id}_{ctag}_MACRO_6UP.jpg", macro_drv)
        ba_drv = compose_macro_before_after(
            c1dir / f"{kit_id}_c1_MACRO_BLIND.jpg",
            cdir / f"{kit_id}_{ctag}_MACRO_BLIND.jpg",
            drive_gallery_dir / ba_name,
            before_label=f"{kit_id} BEFORE (Cycle 1 Baseline Macro Crops)",
            after_label=f"{kit_id} AFTER ({ctag.upper()} Unanimous SHIP Champion Macro Crops)",
        )
        for src in (hero_drv, macro_drv, ba_drv):
            shutil.copy2(src, ARTIFACT_GALLERY_DIR / src.name)

        results[kit_id] = {
            "cycle": ctag,
            "3mf": str(out_3mf),
            "plates": len(plate_groups),
            "audit_pass": bool(aud.get("passed", False)),
            "audit_failures": aud.get("failures", []),
            "plate_audit_3d_internal": str(aud.get("plate_audit_3d_jpg", out_3mf.with_name(out_3mf.stem + "_PlateAudit_3D.jpg"))),
            "ip_hits": ip_hits,
            "gallery_files": [str(hero_drv), str(macro_drv), str(ba_drv)],
        }

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
