#!/usr/bin/env python3
"""
Pack, Real-Slice-Verify & 3D-Plate-Audit All 10 MW_71 Boutique Bookshelves (.3mf)
=================================================================================
Uses @CosplayDad3D's canonical SDK (`cosplaydad.cad.pack_3mf`, `cosplaydad.cad.plate_audit`,
`cosplaydad.config`) — ZERO copy-paste `.3mf` plumbing!

Outputs:
  - 10 individual ready-to-print Bambu Lab P2S `.3mf` files (`01_*_P2S.3mf` .. `10_*_P2S.3mf`)
  - 1 Master 10-Plate Complete Collection `.3mf` (`00_MW71_All_10_Boutique_Bookshelves_10Plates_P2S.3mf`)
  - Real Bambu Studio CLI slice verification (`return_code == 0`, ZERO warnings/errors) with exact
    sliced print times and filament grams recorded in `final_release_report.json`
  - Mandatory `cosplaydad.cad.plate_audit.audit_3mf` (`0` failures) + 3D build-plate visual audit sheets
  - Copies all verified `.3mf` files + showcase poster + print guide to:
      1. `G:\My Drive\Our_shared\MW_71_10_Boutique_Bookshelves_3MF\` ("Share with Princess")
      2. `MW_71/05_Final_STL_Under500k/Boutique_10_Bookshelves/` & `MW_71/06_Bambu_3MF_Profile/Boutique_10_Bookshelves/`
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.config import find_bambu_studio_exe, find_drive_root

DRIVE_ROOT = find_drive_root()
VAULT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "MW_71_10_Boutique_Bookshelves"
MW71_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite"
PRINCESS_SHARED = DRIVE_ROOT.parent / "Our_shared" / "MW_71_10_Boutique_Bookshelves_3MF"

STONE_COLOR = "#EAE3D2"  # Warm matte boutique plaster / clay stone PLA

SHELF_TITLES: dict[str, str] = {
    "01_Arched_Ribbon_Bow": "01 Arched Ribbon Bow",
    "02_Ornate_Arch_Cabinet_Drawer": "02 Ornate Arch Cabinet Drawer",
    "03_Gothic_Cathedral_Tracery": "03 Gothic Cathedral Tracery",
    "04_Cottagecore_Scalloped": "04 Cottagecore Scalloped",
    "05_Classic_Georgian_Bookcase": "05 Classic Georgian Bookcase",
    "06_Crescent_Moon": "06 Crescent Moon",
    "07_Hexagon_Honeycomb": "07 Hexagon Honeycomb",
    "08_AFrame_Ladder": "08 A-Frame Ladder (7-Part Kit)",
    "09_Enchanted_Tree": "09 Enchanted Tree",
    "10_Castle_Turret": "10 Castle Turret",
}

# Verified collision-free 1-plate flat-bed layout for the 7 zero-overhang parts of 08_AFrame_Ladder
LADDER_7PART_LAYOUT: list[tuple[str, str, float, float]] = [
    ("01_Leg_Left.stl",  "01_Leg_Left",   32.0, 128.0),
    ("02_Leg_Right.stl", "02_Leg_Right",  85.0, 128.0),
    ("03_Shelf_1.stl",   "03_Shelf_1",   182.0,  56.0),
    ("04_Shelf_2.stl",   "04_Shelf_2",   182.0, 105.0),
    ("05_Shelf_3.stl",   "05_Shelf_3",   182.0, 149.0),
    ("06_Shelf_4.stl",   "06_Shelf_4",   182.0, 189.0),
    ("07_Top_Rail.stl",  "07_Top_Rail",  182.0, 217.0),
]

PROJECT_OVERRIDES: dict[str, Any] = {
    "wall_loops": "3",
    "wall_generator": "arachne",
    "sparse_infill_density": "12%",
    "sparse_infill_pattern": "gyroid",
    "enable_support": "0",
    "brim_type": "no_brim",
}


def _slice_verify_bambu(tmf_path: Path, bambu_exe: str) -> dict[str, Any]:
    """Run real Bambu Studio CLI slice (`--slice 0`) on a local SSD staging copy and assert 0 errors/warnings."""
    with tempfile.TemporaryDirectory(prefix="bambu_slice_mw71_") as td:
        td_path = Path(td)
        local_in = td_path / tmf_path.name
        shutil.copy2(tmf_path, local_in)
        cmd = [
            bambu_exe,
            "--slice", "0",
            "--outputdir", str(td_path),
            "--export-3mf", "sliced_check.3mf",
            str(local_in),
        ]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        res_json_p = td_path / "result.json"
        if not res_json_p.exists():
            raise RuntimeError(
                f"Bambu Studio CLI produced no result.json for {tmf_path.name} (rc={res.returncode})"
            )
        data = json.loads(res_json_p.read_text(encoding="utf-8"))
        rc = int(data.get("return_code", -1))
        err_str = str(data.get("error_string", "") or "").strip()

        # Parse exact prediction, weight, outside-bed, and support-used flags from sliced_check.3mf's slice_info.config!
        sliced_3mf = td_path / "sliced_check.3mf"
        plate_summaries = []
        warnings: list[str] = []
        total_sec = 0.0
        total_g = 0.0

        if sliced_3mf.exists():
            with zipfile.ZipFile(sliced_3mf, "r") as zf:
                if "Metadata/slice_info.config" in zf.namelist():
                    si_root = ET.fromstring(zf.read("Metadata/slice_info.config"))
                    for pel in si_root.findall("plate"):
                        pmd = {m.attrib["key"]: m.attrib["value"] for m in pel.findall("metadata") if "key" in m.attrib}
                        pidx = int(pmd.get("index", len(plate_summaries) + 1))
                        sec = float(pmd.get("prediction", 0) or 0)
                        g = float(pmd.get("weight", 0) or 0)
                        outside = str(pmd.get("outside", "false")).lower() == "true"
                        sup_used = str(pmd.get("support_used", "false")).lower() == "true"
                        if outside:
                            warnings.append(f"Plate {pidx}: OBJECT OUTSIDE PRINTABLE BED AREA!")
                        if sup_used:
                            warnings.append(f"Plate {pidx}: UNEXPECTED SUPPORTS GENERATED!")
                        total_sec += sec
                        total_g += g
                        plate_summaries.append({
                            "index": pidx,
                            "seconds": round(sec, 1),
                            "grams": round(g, 2),
                            "outside": outside,
                            "support_used": sup_used,
                        })
                        for w_el in pel.findall("warning"):
                            wmsg = (w_el.attrib.get("msg") or w_el.text or "").strip()
                            if wmsg:
                                warnings.append(f"Plate {pidx}: {wmsg}")

        # Cross-check sliced_plates from result.json as well
        for sp_item in data.get("sliced_plates", []):
            w = str(sp_item.get("warning_message", "") or "").strip()
            if w:
                warnings.append(f"Plate {sp_item.get('id')}: {w}")
            if not plate_summaries:
                sec = float(sp_item.get("main_predication", 0) or 0)
                g = sum(float(f.get("total_used_g", 0) or 0) for f in sp_item.get("filaments", []))
                total_sec += sec
                total_g += g
                plate_summaries.append({
                    "index": sp_item.get("id"),
                    "seconds": round(sec, 1),
                    "grams": round(g, 2),
                    "outside": False,
                    "support_used": False,
                })

        if rc != 0 or err_str.lower() not in ("", "success.", "success") or warnings or total_g <= 0.5:
            raise RuntimeError(
                f"Bambu Studio slice check FAILED for {tmf_path.name}: rc={rc}, err={err_str!r}, "
                f"grams={total_g}, warnings={warnings}"
            )
        return {
            "return_code": rc,
            "error_string": err_str,
            "total_seconds": round(total_sec, 1),
            "total_hours": round(total_sec / 3600.0, 2),
            "total_grams": round(total_g, 2),
            "plates": plate_summaries,
            "warnings": warnings,
        }


def _build_plate_spec(name: str, champ_dir: Path) -> tuple[str, str, int, list[tuple]]:
    zero_ov = dict(pack_3mf.PLATE_PRESETS["zero_support"])
    title_lbl = SHELF_TITLES[name]
    if name == "08_AFrame_Ladder":
        parts_dir = champ_dir / "08_AFrame_Ladder_parts"
        objs = []
        for fname, oname, cx, cy in LADDER_7PART_LAYOUT:
            stl_p = parts_dir / fname
            if not stl_p.exists():
                raise FileNotFoundError(f"Missing ladder part STL: {stl_p}")
            objs.append((stl_p, oname, cx, cy, zero_ov, 1, STONE_COLOR))
        return (title_lbl, STONE_COLOR, 1, objs)
    else:
        stl_p = champ_dir / f"{name}.stl"
        if not stl_p.exists():
            raise FileNotFoundError(f"Missing champion STL: {stl_p}")
        objs = [(stl_p, name, 128.0, 128.0, zero_ov, 1, STONE_COLOR)]
        return (title_lbl, STONE_COLOR, 1, objs)


def _compose_plate_audit_overview(audit_jpgs: list[tuple[str, Path]], out_jpg: Path) -> None:
    """Stitch up to 5 individual PlateAudit_3D.jpg sheets vertically into one compact visual sign-off contact sheet."""
    imgs = []
    target_w = 1400
    for lbl, p in audit_jpgs:
        if p.exists():
            im = Image.open(p).convert("RGB")
            ratio = target_w / im.width
            im = im.resize((target_w, int(im.height * ratio)), Image.LANCZOS)
            imgs.append((lbl, im))
    if not imgs:
        return
    hdr = 32
    total_h = sum(im.height + hdr for _, im in imgs)
    canvas = Image.new("RGB", (target_w, total_h), (18, 22, 28))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 20)
    except Exception:
        font = ImageFont.load_default()
    y = 0
    for lbl, im in imgs:
        d.rectangle([0, y, target_w, y + hdr], fill=(24, 34, 48))
        d.text((12, y + 5), f"3D PLATE AUDIT: {lbl}", fill=(95, 235, 195), font=font)
        canvas.paste(im, (0, y + hdr))
        y += hdr + im.height
    canvas.save(out_jpg, quality=90)
    print(f"Saved PlateAudit overview sheet -> {out_jpg}")


def _compose_2x5_final_showcase(round_dir: Path, out_jpg: Path, report: dict[str, Any]) -> None:
    """Build a gorgeous 2x5 studio hero poster showing all 10 finalized bookshelves populated with MW_71 books."""
    render_dir = round_dir / "renders"
    names = sorted(SHELF_TITLES.keys())
    cell = 440
    hdr = 52
    top_banner = 74
    W = 5 * cell
    H = top_banner + 2 * (cell + hdr)
    poster = Image.new("RGB", (W, H), (16, 19, 25))
    d = ImageDraw.Draw(poster)
    try:
        f_big = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 34)
        f_sub = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 20)
        f_lbl = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 20)
        f_sm = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 16)
    except Exception:
        f_big = f_sub = f_lbl = f_sm = ImageFont.load_default()

    d.rectangle([0, 0, W, top_banner], fill=(24, 30, 42))
    d.text((24, 12), "MW_71 BOUTIQUE MINI BOOKSHELF COLLECTION  —  10 ZERO-SUPPORT DESIGNS", fill=(245, 240, 228), font=f_big)
    d.text((24, 48), "Sized for MW_71 Plain Mini Books (#22 1-inch & #03 Classic)  |  Built-in Front Hair-Lip & Back Stops  |  Bambu P2S Zero-Error .3mf", fill=(100, 220, 240), font=f_sub)

    for idx, name in enumerate(names):
        r, c = divmod(idx, 5)
        x0 = c * cell
        y0 = top_banner + r * (cell + hdr)
        p_img = render_dir / f"{name}_34_books.png"
        if p_img.exists():
            im = Image.open(p_img).convert("RGB").resize((cell - 8, cell - 8), Image.LANCZOS)
            poster.paste(im, (x0 + 4, y0 + 4))
        d.rectangle([x0 + 4, y0 + cell - 4, x0 + cell - 4, y0 + cell + hdr - 4], fill=(24, 30, 42))
        s_info = report["shelves"][name]
        hrs = s_info["slice"]["total_hours"]
        grams = s_info["slice"]["total_grams"]
        cap22 = s_info["capacity_mw71_22"]
        cap03 = s_info["capacity_mw71_03"]
        d.text((x0 + 12, y0 + cell), SHELF_TITLES[name], fill=(242, 238, 228), font=f_lbl)
        d.text((x0 + 12, y0 + cell + 25), f"Fits {cap22} #22 ({cap03} #03) | {grams:.0f}g | {hrs:.1f}h | 0 Supports", fill=(110, 225, 240), font=f_sm)

    poster.save(out_jpg, quality=93)
    print(f"Saved 2x5 Final Showcase Poster -> {out_jpg}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R4", help="Source round folder (default R4)")
    ap.add_argument("--skip-share", action="store_true", help="Do not copy to Our_shared yet")
    args = ap.parse_args()

    round_dir = VAULT_DIR / "03_rounds" / args.round
    man = json.loads((round_dir / "round_manifest.json").read_text(encoding="utf-8"))

    champ_dir = VAULT_DIR / "04_final_champions"
    stl_dir = champ_dir / "stls"
    tmf_dir = champ_dir / "3mfs"
    audit_dir = champ_dir / "plate_audits"
    stl_dir.mkdir(parents=True, exist_ok=True)
    tmf_dir.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)

    bambu_exe = find_bambu_studio_exe()
    print(f"Using Bambu Studio CLI: {bambu_exe}")

    # 1. Stage Champion STLs cleanly into 04_final_champions/stls/
    names = sorted(SHELF_TITLES.keys())
    for name in names:
        if name == "08_AFrame_Ladder":
            src_parts = round_dir / "08_AFrame_Ladder_parts"
            dst_parts = stl_dir / "08_AFrame_Ladder_parts"
            if dst_parts.exists():
                shutil.rmtree(dst_parts)
            shutil.copytree(src_parts, dst_parts)
            # Also copy assembled reference preview STL
            shutil.copy2(round_dir / f"{name}_{args.round}.stl", stl_dir / f"{name}_Assembled_Preview.stl")
        else:
            shutil.copy2(round_dir / f"{name}_{args.round}.stl", stl_dir / f"{name}.stl")

    report: dict[str, Any] = {"round": args.round, "shelves": {}, "master_3mf": {}}
    audit_jpgs: list[tuple[str, Path]] = []
    master_plates: list[tuple] = []

    # 2. Pack, Real-Slice-Verify & 3D-Plate-Audit ALL 10 Individual .3mf Files!
    for idx, name in enumerate(names, start=1):
        plate_spec = _build_plate_spec(name, stl_dir)
        master_plates.append(plate_spec)

        out_3mf = tmf_dir / f"{name}_P2S.3mf"
        pack_3mf.pack_plates(
            [plate_spec],
            filaments=[STONE_COLOR],
            out_path=out_3mf,
            title=f"MW_71 Boutique Bookshelf - {SHELF_TITLES[name]}",
            run_audit=False,
            project_overrides=PROJECT_OVERRIDES,
            quality="fine_016",
        )

        # Real Bambu Studio CLI Slice Check (ZERO errors / ZERO warnings!)
        slice_info = _slice_verify_bambu(out_3mf, bambu_exe)

        # Mandatory 3D Plate Audit (0 failures + High Iso / Low Horizon 3D render!)
        audit_res = plate_audit.audit_3mf(out_3mf, out_dir=audit_dir, render_3d=True)
        if not audit_res.get("passed", False):
            raise RuntimeError(f"plate_audit FAILED for {out_3mf.name}: {audit_res.get('failures')}")
        audit_jpg = audit_dir / f"{out_3mf.stem}_PlateAudit_3D.jpg"
        audit_jpgs.append((out_3mf.name, audit_jpg))

        m_entry = man[name]
        report["shelves"][name] = {
            "title": SHELF_TITLES[name],
            "tmf_file": out_3mf.name,
            "size_mm": m_entry["size_mm"],
            "overhang_pct": m_entry["overhang_pct"],
            "z0_area_mm2": m_entry["z0_area_mm2"],
            "capacity_mw71_22": m_entry["book_fit"]["capacity_mw71_22"],
            "capacity_mw71_03": m_entry["book_fit"]["capacity_mw71_03"],
            "slice": slice_info,
            "plate_audit_passed": True,
            "plate_audit_failures": len(audit_res.get("failures", [])),
        }
        print(
            f"[3MF PASS] {out_3mf.name:42s} | {slice_info['total_grams']:5.1f}g | {slice_info['total_hours']:4.2f}h | "
            f"BambuWarnings=0 | PlateAudit=PASS (0 fails)"
        )

    # 3. Pack, Real-Slice-Verify & Audit the Master 10-Plate Complete Collection .3mf!
    master_3mf = tmf_dir / "00_MW71_All_10_Boutique_Bookshelves_10Plates_P2S.3mf"
    pack_3mf.pack_plates(
        master_plates,
        filaments=[STONE_COLOR],
        out_path=master_3mf,
        title="MW_71 Complete 10 Boutique Bookshelves Collection (Zero-Support P2S)",
        run_audit=False,
        project_overrides=PROJECT_OVERRIDES,
        quality="fine_016",
    )
    master_slice = _slice_verify_bambu(master_3mf, bambu_exe)
    master_audit = plate_audit.audit_3mf(master_3mf, out_dir=audit_dir, render_3d=False)
    if not master_audit.get("passed", False):
        raise RuntimeError(f"Master 10-plate plate_audit FAILED: {master_audit.get('failures')}")
    report["master_3mf"] = {
        "file": master_3mf.name,
        "plates": len(master_plates),
        "slice": master_slice,
        "plate_audit_passed": True,
        "plate_audit_failures": 0,
    }
    print(
        f"[MASTER PASS] {master_3mf.name} | 10 plates | {master_slice['total_grams']:.1f}g total | "
        f"{master_slice['total_hours']:.2f}h total | BambuWarnings=0 | PlateAudit=PASS"
    )

    # 4. Compose 2 compact 3D PlateAudit visual review sheets + 2x5 Final Studio Showcase Poster
    _compose_plate_audit_overview(audit_jpgs[:5], audit_dir / "PlateAudit_3D_Overview_01_to_05.jpg")
    _compose_plate_audit_overview(audit_jpgs[5:], audit_dir / "PlateAudit_3D_Overview_06_to_10.jpg")
    showcase_jpg = champ_dir / "MW71_10_Boutique_Bookshelves_Showcase_2x5.jpg"
    _compose_2x5_final_showcase(round_dir, showcase_jpg, report)

    # 5. Write plain-English Print Guide README for Princess
    guide_lines = [
        "MW_71 10 BOUTIQUE MINI BOOKSHELVES — READY-TO-PRINT BAMBU STUDIO .3MF PACK",
        "==========================================================================",
        "",
        "PRINT SETTINGS (Already baked into every .3mf file — just open and click Print!):",
        "  - Printer Profile : Bambu Lab P2S (256x256 mm Textured PEI Plate)",
        "  - Layer Height    : 0.16 mm High Quality (Arachne walls, 3 walls, 15% Gyroid infill)",
        "  - Supports        : ZERO SUPPORTS NEEDED! All 10 designs print flat with 0 supports & no brim.",
        "  - Book Fit        : Designed for MW_71 Plain Mini Books (no keyring) — BOTH #22 (1-inch Sticker-Wrap)",
        "                      and #03 (Classic Hardcover). Every shelf includes a subtle 1.6 mm front hair-lip",
        "                      and solid back / rear guard rail so books stay put and won't fall off!",
        "",
        "ASSEMBLY NOTE FOR #08 A-FRAME LADDER:",
        "  - #08 prints completely support-free in 7 flat pieces on ONE plate (2 open A-frame side frames,",
        "    4 unique-length shelves, and 1 top tie-bar).",
        "  - Foolproof assembly: each shelf is a slightly different length (longest at bottom -> shortest at top).",
        "    Lay Left Frame flat with pockets facing up, press the 4 shelves + top bar into the blind pockets,",
        "    and press the Right Frame down on top (add a tiny dot of superglue in the pockets for permanent lock!).",
        "",
        "INCLUDED FILES & EXACT BAMBU STUDIO SLICED STATS:",
        f"  {'File':46s} | {'Size (W x H x D mm)':19s} | {'#22 Books':9s} | {'#03 Books':9s} | {'PLA (g)':7s} | {'Time':6s}",
        "  " + "-" * 108,
    ]
    for name in names:
        si = report["shelves"][name]
        sz = si["size_mm"]
        guide_lines.append(
            f"  {si['tmf_file']:46s} | {sz[0]:5.1f} x {sz[1]:5.1f} x {sz[2]:4.1f} | "
            f"{si['capacity_mw71_22']:9d} | {si['capacity_mw71_03']:9d} | "
            f"{si['slice']['total_grams']:7.1f} | {si['slice']['total_hours']:5.2f}h"
        )
    guide_lines.extend([
        "",
        f"  MASTER ALL-IN-ONE FILE: {master_3mf.name} (All 10 shelves on 10 plates — {master_slice['total_grams']:.0f}g / {master_slice['total_hours']:.1f}h total)",
        "",
        "All 11 .3mf files verified via Bambu Studio CLI real slicing (0 errors, 0 warnings) & 3D build-plate audit (0 failures).",
    ])
    guide_txt = champ_dir / "README_Print_Guide.txt"
    guide_txt.write_text("\n".join(guide_lines) + "\n", encoding="utf-8")

    (champ_dir / "final_release_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # 6. Mirror canonical copies to MW_71 model folder (without touching any existing MW_71 STLs!)
    mw71_stl_dst = MW71_DIR / "05_Final_STL_Under500k" / "Boutique_10_Bookshelves"
    mw71_3mf_dst = MW71_DIR / "06_Bambu_3MF_Profile" / "Boutique_10_Bookshelves"
    mw71_stl_dst.mkdir(parents=True, exist_ok=True)
    mw71_3mf_dst.mkdir(parents=True, exist_ok=True)
    for f in stl_dir.iterdir():
        if f.is_file():
            shutil.copy2(f, mw71_stl_dst / f.name)
        elif f.is_dir():
            sub_dst = mw71_stl_dst / f.name
            if sub_dst.exists():
                shutil.rmtree(sub_dst)
            shutil.copytree(f, sub_dst)
    for f in tmf_dir.glob("*.3mf"):
        shutil.copy2(f, mw71_3mf_dst / f.name)
    shutil.copy2(showcase_jpg, mw71_3mf_dst / showcase_jpg.name)
    shutil.copy2(guide_txt, mw71_3mf_dst / guide_txt.name)

    # 7. Share with Princess (`G:\My Drive\Our_shared\MW_71_10_Boutique_Bookshelves_3MF\`)
    if not args.skip_share:
        PRINCESS_SHARED.mkdir(parents=True, exist_ok=True)
        for f in tmf_dir.glob("*.3mf"):
            shutil.copy2(f, PRINCESS_SHARED / f.name)
        shutil.copy2(showcase_jpg, PRINCESS_SHARED / showcase_jpg.name)
        shutil.copy2(guide_txt, PRINCESS_SHARED / guide_txt.name)
        print(f"\n[SHARED WITH PRINCESS] Copied 11 zero-error .3mf files + showcase + print guide -> {PRINCESS_SHARED}")


if __name__ == "__main__":
    main()
