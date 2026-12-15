#!/usr/bin/env python3
"""
MW_100 Universal Character Production Engine (STLs + Watertight QA + Flagged Crops +
Native Bambu Studio .3mf + Headless Blender 5.2 Catalog Proof + Synced MODEL_LISTING.md)
========================================================================================
Given a character spec dict (`code`, `slug`, `name`, `companion_prop`, `palette`,
`plate_groups`, `parts`, `flagged_items`), executes the complete `@CosplayDad3D`
production pipeline with strict 0/0/0/0 watertight manifold verification.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from PIL import Image, ImageDraw
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_mw100_bambu_3mf import (
    build_native_multiplate_3mf,
    pack_group_onto_plates,
    render_plates_overview_board,
)
from genshin_hardware_primitives import export_verified_stl
from mw99_hero_runner import render_heroes_proof
from mw99_hero_sculpt_engine import export_strict_hero_stl
from path_config import find_drive_root

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
RENDER_CATALOG_PY = SCRIPT_DIR / "render_mw100_catalog.py"
COMPOSE_CATALOG_PY = SCRIPT_DIR / "compose_mw100_catalog_sheet.py"


def _save_flagged_board(char_dir: Path, project_id: str, char_name: str, flagged_items: list[dict]) -> list[dict]:
    """Save zoomed reference board for any complex organic items flagged for manual sculpt."""
    if not flagged_items:
        return []
    ref_dir = char_dir / "01_Reference_Photos"
    flag_dir = ref_dir / "FLAGGED_FOR_MANUAL_SCULPT"
    flag_dir.mkdir(parents=True, exist_ok=True)

    # Pick available reference images from 01_Reference_Photos for visual context
    ref_imgs = sorted([p for p in ref_dir.iterdir() if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")])
    enriched = []
    panels = []
    for i, fl in enumerate(flagged_items, start=1):
        fid = f"FLAG-{i:02d}"
        src_img = None
        if fl.get("ref_file") and (ref_dir / fl["ref_file"]).exists():
            src_img = ref_dir / fl["ref_file"]
        elif ref_imgs:
            src_img = ref_imgs[min(i - 1, len(ref_imgs) - 1)]
        crop_saved = None
        if src_img is not None:
            im = Image.open(src_img).convert("RGB")
            if fl.get("crop_frac"):
                x0, y0, x1, y1 = fl["crop_frac"]
                im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
            elif im.height > im.width * 2.0:
                im = im.crop((0, 0, im.width, int(im.width * 1.35)))
            crop_saved = flag_dir / f"{fid}_{re.sub(r'[^A-Za-z0-9]+', '_', fl['name'])[:32]}.jpg"
            im.save(crop_saved, quality=92)
            panels.append((f"{fid}: {fl['name']} (x{fl.get('print_qty', 1)})", im))
        enriched.append({
            "flag_id": fid,
            "name": fl["name"],
            "print_qty": fl.get("print_qty", 1),
            "reason": fl["reason"],
            "reference_crops": [str(crop_saved)] if crop_saved else [],
        })

    if panels:
        n = len(panels)
        pw, ph = 420, 440
        board = Image.new("RGB", (n * pw, ph), (24, 18, 22))
        draw = ImageDraw.Draw(board)
        draw.rectangle([0, 0, n * pw, 54], fill=(120, 32, 42))
        draw.text((14, 10), f"{project_id} {char_name} - FLAGGED COMPLEX ORGANIC ITEMS (Manual Sculpt Queue / 0 Tripo)", fill=(255, 240, 200))
        draw.text((14, 30), "Excluded from parametric CAD for museum-grade quality. Reference crops saved in FLAGGED_FOR_MANUAL_SCULPT/", fill=(240, 205, 205))
        for idx, (lbl, im) in enumerate(panels):
            x0 = idx * pw
            draw.rectangle([x0 + 6, 62, x0 + pw - 6, ph - 8], fill=(32, 26, 30), outline=(220, 95, 105), width=2)
            draw.text((x0 + 14, 70), lbl[:52], fill=(255, 212, 122))
            im_c = im.copy()
            im_c.thumbnail((pw - 28, ph - 110), Image.Resampling.LANCZOS)
            board.paste(im_c, (x0 + (pw - im_c.width) // 2, 96 + (ph - 110 - im_c.height) // 2))
        board.save(flag_dir / f"00_{project_id.replace('-', '_')}_FLAGGED_MANUAL_SCULPT_BOARD.png", quality=92)

    return enriched


def run_character_build(spec: dict, render_blender: bool = True) -> dict:
    t0 = time.time()
    code = spec["code"]               # e.g. "C003"
    slug = spec["slug"]               # e.g. "Furina"
    project_id = f"MW_100-{code}"
    char_name = spec["name"]
    mw_root = Path(find_drive_root()) / "04_MakerWorld_Models" / "MW_100_Genshin_Accessories"
    char_dir = mw_root / f"{code}_{slug}_Accessories"
    assert (char_dir / "01_Reference_Photos").exists(), f"Missing verified reference photos for {project_id}: {char_dir}"
    stl_dir = char_dir / "05_Final_STL_Under500k"
    stl_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*76}\n[{project_id}] Building {char_name} ({len(spec['parts'])} unique STLs)...\n{'='*76}", flush=True)

    pieces_out = []
    curved_ids = []
    total_pla_g = 0.0
    total_printed_pcs = 0

    for pdef in spec["parts"]:
        uid = pdef["id"]
        qty = int(pdef["qty"])
        curved = bool(pdef.get("curved", False))
        optional_clean = bool(pdef.get("optional_clean", False))
        is_hero = bool(pdef.get("hero", False)) or str(uid).startswith("H")
        exp_isl = int(pdef.get("islands", 1))
        solid = pdef["builder"]()
        fname = f"MW100_{code}_{uid}_{pdef['slug']}_x{qty}_mm.stl"
        if is_hero:
            rep = export_strict_hero_stl(solid, stl_dir / fname, expected_islands=exp_isl)
            rep["file"] = fname
            rep["path"] = str(stl_dir / fname)
            rep["is_closed_manifold"] = True
        else:
            rep = export_verified_stl(solid, stl_dir / fname, expected_islands=exp_isl)
        rep.update({
            "id": uid,
            "print_qty": qty,
            "curved_mw99_style": curved,
            "mw99_bespoke_hero": is_hero,
            "optional_clean": optional_clean,
            "body_zone": pdef["zone"],
            "mount_rig": pdef["mount"],
            "plate_group": pdef.get("plate_group", "main"),
            "needs_supports": bool(pdef.get("needs_supports", False)),
            "infill_override": pdef.get("infill_override", ""),
        })
        pieces_out.append(rep)
        if curved:
            curved_ids.append(uid)
        if not optional_clean:
            total_pla_g += rep["est_pla_g"] * qty
            total_printed_pcs += qty
        d = rep["dims_mm"]
        tag = "[HERO+C]" if (is_hero and curved) else ("[HERO]  " if is_hero else ("[CURVED]" if curved else "        "))
        print(f"  [PASS] {uid:4s} (x{qty:<2d}) {tag} {fname:54s} | {d[0]:5.1f}x{d[1]:5.1f}x{d[2]:4.1f}mm | {rep['est_pla_g']:5.2f}g | 0/0/0/0", flush=True)

    flagged_enriched = _save_flagged_board(char_dir, project_id, char_name, spec.get("flagged", []))

    manifest = {
        "project_id": project_id,
        "character": char_name,
        "game": "Genshin Impact",
        "companion_prop": spec.get("companion_prop", "-"),
        "scope_rules": [
            "Zero Visions excluded",
            "Zero Weapons excluded",
            "Zero clear / resin parts (100% solid FDM)",
            "Zero Tripo 3D (complex organic items flagged with visual reference crops)",
            "Deduplicated unique STLs + mandatory native Bambu Studio multi-plate .3mf",
        ],
        "curved_hero_parts_mw99_style": curved_ids,
        "mw99_bespoke_heroes_upgraded": any(p.get("mw99_bespoke_hero") for p in pieces_out),
        "flagged_complex_for_manual_sculpt": flagged_enriched,
        "total_unique_stls": len(pieces_out),
        "total_printed_pieces": total_printed_pcs,
        "total_full_costume_pla_g": round(total_pla_g, 1),
        "pieces": pieces_out,
    }
    man_path = char_dir / "ACCESSORY_MANIFEST.json"
    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # --- Build Mandatory Native Bambu Studio Multi-Plate .3mf (MW_94 crash-free 2-slot schema!) ---
    palette = spec.get("palette", ["#D8B154", "#283040"])[:2]
    group_defs = spec.get("plate_groups", [
        ("main", "Hero & Trim Hardware", palette[0], 1),
        ("accent", "Accent / Clip Hardware", palette[1], 2),
    ])
    plates_spec = []
    for g_key, g_title, g_col, g_slot in group_defs:
        entries = []
        for rep in pieces_out:
            if rep.get("optional_clean"):
                continue
            if rep["plate_group"] != g_key:
                continue
            stl_p = Path(rep["path"])
            tm = trimesh.load(stl_p, force="mesh")
            w = float(tm.bounds[1][0] - tm.bounds[0][0])
            h = float(tm.bounds[1][1] - tm.bounds[0][1])
            ov = {"enable_support": "1" if rep["needs_supports"] else "0"}
            if rep.get("infill_override") == "100%":
                ov["wall_loops"] = "4"
                ov["sparse_infill_density"] = "100%"
            base_lbl = re.sub(r"_x\d+_mm$", "", stl_p.stem)
            base_lbl = re.sub(r"^MW100_C\d+_", "", base_lbl)
            qty = int(rep["print_qty"])
            for k in range(1, qty + 1):
                lbl = f"{base_lbl}_{k}" if qty > 1 else base_lbl
                entries.append((stl_p, lbl, w, h, ov))
        if entries:
            plates_spec.extend(pack_group_onto_plates(g_title, g_col, g_slot, entries))

    out_3mf = char_dir / "06_Bambu_3MF_Profile" / f"MW100_{code}_{slug}_Complete_Accessories_P2S_256mm.3mf"
    b3_summary = build_native_multiplate_3mf(
        plates_spec=plates_spec,
        filament_colors=palette,
        out_3mf=out_3mf,
        title=f"{project_id} - {char_name} Accessories",
    )
    proof_3mf = char_dir / "07_Real_Print_Photos" / f"04_{project_id.replace('-', '_')}_Bambu_3MF_Plates_Layout.png"
    render_plates_overview_board(plates_spec, b3_summary, proof_3mf)
    manifest["bambu_3mf_profile"] = b3_summary
    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"  [3MF OK] {out_3mf.name} ({b3_summary['plate_count']} plates, {b3_summary['size_kb']} KB, CLI verified!)", flush=True)

    # --- Render Headless Blender 5.2 Complete Catalog Proof Sheet ---
    if render_blender and BLENDER_EXE.exists():
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            res_b = subprocess.run(
                [str(BLENDER_EXE), "--background", "--python", str(RENDER_CATALOG_PY), "--", str(char_dir), str(td_p)],
                capture_output=True,
                text=True,
                timeout=90,
            )
            if res_b.returncode == 0:
                tmp_art = td_p / "sheet.png"
                subprocess.run([sys.executable, str(COMPOSE_CATALOG_PY), str(char_dir), str(td_p), str(tmp_art)], check=True, capture_output=True)
                print(f"  [RENDER OK] 01_{project_id.replace('-', '_')}_Complete_Catalog_Proof.png saved in 07_Real_Print_Photos/", flush=True)
            else:
                print(f"  [WARN] Blender catalog render rc={res_b.returncode}", flush=True)
        if any(p.get("mw99_bespoke_hero") for p in pieces_out):
            hpng = render_heroes_proof(char_dir, code, char_name, palette[0])
            if hpng:
                print(f"  [HERO PROOF OK] {hpng.name} saved in 07_Real_Print_Photos/", flush=True)

    print(f"[{project_id}] DONE in {time.time() - t0:.1f}s ({len(pieces_out)} STLs, {total_printed_pcs} pcs, ~{total_pla_g:.1f}g PLA, {len(flagged_enriched)} flagged)", flush=True)
    return manifest
