#!/usr/bin/env python3
"""
MW_99 Bespoke Hero Upgrade Runner for `MW_100_Genshin_Accessories`
==================================================================
For any existing `MW_100-Cxxx` character folder:
  1. Exports every bespoke `MW_99` Hero STL (`H01`, `H02`, ...) with strict `0/0/0/0` 1-island QA.
  2. Archives any superseded generic placeholder STLs (`replaces: [...]`) into
     `04_Blender_Working/_Superseded_Generic_Drafts/` so `05_Final_STL_Under500k/` stays spotless.
  3. Updates `ACCESSORY_MANIFEST.json` with the new bespoke `MW_99` heroes (exact dims, tris, PLA, mounts).
  4. Rebuilds & CLI-verifies the native Bambu Studio `256mm` multi-plate `.3mf` profile (and plate layout board)
     containing the NEW `MW_99` hero pieces!
  5. Renders the dedicated Blender 5.2 studio proof board `05_MW_100_<CODE>_MW99_Heroes_Proof.png` in
     `07_Real_Print_Photos/` (Front Metallic + 3/4 Raking Studio Clay for every bespoke Hero STL).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image, ImageDraw
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_mw100_bambu_3mf import build_native_multiplate_3mf, pack_group_onto_plates, render_plates_overview_board
from mw99_hero_sculpt_engine import export_strict_hero_stl
from path_config import find_drive_root

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
RENDER_HEROES_PY = SCRIPT_DIR / "render_mw99_heroes_board.py"


def render_heroes_proof(char_dir: Path, code: str, char_name: str, hex_color: str) -> Path | None:
    cmd = [str(BLENDER_EXE), "-b", "-P", str(RENDER_HEROES_PY), "--", str(char_dir), hex_color]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    tmp_dir = None
    for line in res.stdout.splitlines():
        if line.startswith("HERO_RENDER_TMP="):
            tmp_dir = Path(line.split("=", 1)[1].strip())
    if not tmp_dir or not (tmp_dir / "manifest.json").exists():
        print(f"  [WARN] Hero render failed for {code}: rc={res.returncode}")
        return None
    items = json.loads((tmp_dir / "manifest.json").read_text(encoding="utf-8"))
    if not items:
        return None

    # Layout: each Hero STL gets a horizontal pair [Front Metallic | 3/4 Raking Clay], 2 heroes per row!
    cols = min(2, len(items))
    rows = (len(items) + cols - 1) // cols
    cell_w, cell_h = 620, 340
    header_h = 46
    canvas = Image.new("RGB", (cols * cell_w, header_h + rows * cell_h), (16, 18, 24))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, header_h], fill=(28, 34, 48))
    draw.text((14, 8), f"MW_100-{code} {char_name} — BESPOKE ORTHOGRAPHIC HEROES ({len(items)} STLs | 0/0/0/0 Watertight)", fill=(255, 224, 120))
    draw.text((14, 26), "Left = Metallic Show-Face (+Z)  |  Right = 3/4 Raking Studio Clay (Bevels / Flutes / Cuts / Curve)  |  0 Tripo 3D", fill=(185, 200, 225))

    for idx, (fname, dims_s, pf, p3) in enumerate(items):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, header_h + r * cell_h
        draw.rectangle([x0 + 4, y0 + 4, x0 + cell_w - 4, y0 + cell_h - 4], fill=(22, 26, 36), outline=(54, 62, 82), width=1)
        short = fname.replace(f"MW100_{code}_", "").replace("_mm.stl", "")
        draw.text((x0 + 12, y0 + 8), f"{short[:56]}  ({dims_s})", fill=(240, 244, 255))
        for j, img_p in enumerate([Path(pf), Path(p3)]):
            if img_p.exists():
                im = Image.open(img_p).convert("RGB")
                im.thumbnail((294, 294), Image.Resampling.LANCZOS)
                px = x0 + 10 + j * 304 + (294 - im.width) // 2
                py = y0 + 34 + (294 - im.height) // 2
                canvas.paste(im, (px, py))

    out_png = char_dir / "07_Real_Print_Photos" / f"05_MW_100_{code}_Bespoke_Heroes_Proof.png"
    canvas.save(out_png)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return out_png


def upgrade_character_heroes(
    code: str,
    heroes: list[dict],
    replaces_ids: list[str] | None = None,
    hero_color: str = "#DCB450",
    rebuild_3mf: bool = True,
    render_proof: bool = True,
) -> dict:
    """
    Upgrade an existing `MW_100-Cxxx` character with bespoke `MW_99` Hero STLs!
    Each entry in `heroes`:
      {
        "id": "H01", "slug": "...", "qty": 1, "curved": False, "needs_supports": False,
        "optional_clean": False, "zone": "...", "mount": "...", "builder": callable -> mf.Manifold,
        "expected_islands": 1, "plate_slot": 1, "plate_color": "#DCB450"
      }
    """
    t0 = time.time()
    mw_root = Path(find_drive_root()) / "04_MakerWorld_Models" / "MW_100_Genshin_Accessories"
    char_dir = next(mw_root.glob(f"{code}_*"))
    stl_dir = char_dir / "05_Final_STL_Under500k"
    sup_dir = char_dir / "04_Blender_Working" / "_Superseded_Generic_Drafts"
    man_path = char_dir / "ACCESSORY_MANIFEST.json"
    manifest = json.loads(man_path.read_text(encoding="utf-8"))
    char_name = manifest["character"]
    slug = char_dir.name.replace(f"{code}_", "").replace("_Accessories", "")

    print(f"\n{'='*78}")
    print(f"[MW_100-{code}] Upgrading {char_name} with {len(heroes)} MW_100 Bespoke Heroes...")
    print(f"{'='*78}")

    # 1. Archive superseded placeholder STLs
    rep_set = set(replaces_ids or [])
    if rep_set:
        sup_dir.mkdir(parents=True, exist_ok=True)
        for p in list(manifest["pieces"]):
            if p["id"] in rep_set:
                old_f = stl_dir / p["file"]
                if old_f.exists():
                    shutil.move(str(old_f), str(sup_dir / old_f.name))
        manifest["pieces"] = [p for p in manifest["pieces"] if p["id"] not in rep_set]

    # Also drop any previous H* records with matching IDs so reruns are idempotent
    new_ids = {h["id"] for h in heroes}
    manifest["pieces"] = [p for p in manifest["pieces"] if p["id"] not in new_ids]

    # 2. Build & strict-QA export every bespoke MW_99 Hero STL
    built_hero_records = []
    for h in heroes:
        fname = f"MW100_{code}_{h['id']}_{h['slug']}_x{h['qty']}_mm.stl"
        solid = h["builder"]()
        rep = export_strict_hero_stl(solid, stl_dir / fname, expected_islands=h.get("expected_islands", 1))
        built_hero_records.append({
            "id": h["id"],
            "file": fname,
            "print_qty": h["qty"],
            "curved_mw99_style": bool(h.get("curved", False)),
            "needs_supports": bool(h.get("needs_supports", False)),
            "optional_clean": bool(h.get("optional_clean", False)),
            "mw99_bespoke_hero": True,
            "body_zone": h["zone"],
            "mount_rig": h["mount"],
            "dims_mm": list(rep["dims_mm"]),
            "triangles": rep["triangles"],
            "est_pla_g": rep["est_pla_g"],
            "is_closed_manifold": True,
        })

    # Prepend bespoke heroes at the top of manifest["pieces"]!
    manifest["pieces"] = built_hero_records + manifest["pieces"]
    active_pcs = [p for p in manifest["pieces"] if not p.get("optional_clean", False)]
    manifest["total_unique_stls"] = len(manifest["pieces"])
    manifest["total_printed_pieces"] = sum(p["print_qty"] for p in active_pcs)
    manifest["total_full_costume_pla_g"] = round(sum(p["est_pla_g"] * p["print_qty"] for p in active_pcs), 1)
    manifest["curved_hero_parts_mw99_style"] = [p["id"] for p in manifest["pieces"] if p.get("curved_mw99_style")]
    manifest["mw99_bespoke_heroes_upgraded"] = True

    # 3. Rebuild CLI-verified Native Bambu Studio .3mf with the NEW MW_99 Hero STLs!
    if rebuild_3mf:
        hero_entries = []
        sec_entries = []
        for p in manifest["pieces"]:
            if p.get("optional_clean", False):
                continue
            sp = stl_dir / p["file"]
            if not sp.exists():
                continue
            tm = trimesh.load(sp, force="mesh")
            ext = tm.extents
            ov = {"enable_support": "1", "support_type": "tree(auto)", "support_on_build_plate_only": "1", "brim_width": "5"} if p.get("needs_supports") else {"enable_support": "0"}
            bucket = hero_entries if (p.get("mw99_bespoke_hero") or p.get("curved_mw99_style")) else sec_entries
            for _ in range(p["print_qty"]):
                bucket.append((sp, p["id"], float(ext[0]), float(ext[1]), ov))

        all_plates = []
        if hero_entries:
            all_plates.extend(pack_group_onto_plates("MW_100 Bespoke Sculpted Heroes & Curved Centerpieces", hero_color, 1, hero_entries))
        if sec_entries:
            all_plates.extend(pack_group_onto_plates("Secondary Trim, Buckles, Studs & Clips (0 Supports)", hero_color, 1, sec_entries))

        tmf_out = char_dir / "06_Bambu_3MF_Profile" / f"MW100_{code}_{slug}_Complete_Accessories_P2S_256mm.3mf"
        pal = [hero_color, "#303648"]
        b3_summary = build_native_multiplate_3mf(
            plates_spec=all_plates,
            filament_colors=pal,
            out_3mf=tmf_out,
            title=f"MW_100-{code} - {char_name} Accessories",
        )
        render_plates_overview_board(
            all_plates,
            b3_summary,
            char_dir / "07_Real_Print_Photos" / f"04_MW_100_{code}_Bambu_3MF_Plates_Layout.png",
        )
        manifest["bambu_3mf_profile"] = b3_summary
        print(f"  [3MF OK] {tmf_out.name} ({b3_summary['plate_count']} plates, {b3_summary['size_kb']} KB, CLI verified!)")

    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # 4. Render Blender 5.2 MW_99 Heroes Studio Proof Board!
    if render_proof:
        png = render_heroes_proof(char_dir, code, char_name, hero_color)
        if png:
            print(f"  [PROOF OK] {png.name} saved in 07_Real_Print_Photos/")

    print(f"[MW_100-{code}] UPGRADE COMPLETE in {time.time() - t0:.1f}s ({len(heroes)} MW_100 Heroes | {manifest['total_unique_stls']} total STLs, {manifest['total_printed_pieces']} pcs, ~{manifest['total_full_costume_pla_g']}g PLA)")
    return manifest
